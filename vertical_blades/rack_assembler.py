"""
Parametric Modular Rack Assembler, Bed-Partitioner, Print-Plate Exporter & BOM Generator.
"""
from __future__ import annotations

import json
import zipfile
from dataclasses import asdict
from pathlib import Path

import build123d as bd

from vertical_blades.blade_generator import build_blade, compute_device_slot_center_x
from vertical_blades.calibration_coupon import build_calibration_coupon
from vertical_blades.config import (
    DeviceSpec,
    PrintTolerances,
    RackConfig,
    load_combos,
    load_hardware_catalog,
)
from vertical_blades.connectors import attach_anti_warp_mouse_ears
from vertical_blades.fin_supports import make_blade_fin_supports
from vertical_blades.plinth_generator import build_plinth, compute_blade_x_centers
from vertical_blades.slicer_profile import (
    ORCA_RECOMMENDED_SUMMARY,
    PartRole,
    build_3mf_model_settings,
    build_3mf_project_settings,
)


def orient_rear_face_down(shape: bd.Solid) -> bd.Solid:
    """Rotates -90 deg around X so Rear Face (+Y) sits flat at Z=0, centered in XY."""
    rot = bd.Rotation(-90, 0, 0) * shape
    bb = rot.bounding_box()
    cx = 0.5 * (bb.min.X + bb.max.X)
    cy = 0.5 * (bb.min.Y + bb.max.Y)
    return bd.Pos(-cx, -cy, -bb.min.Z) * rot


def orient_upright_on_bed(shape: bd.Solid) -> bd.Solid:
    """Centers an upright plinth in XY with bottom feet flush at Z=0."""
    bb = shape.bounding_box()
    cx = 0.5 * (bb.min.X + bb.max.X)
    cy = 0.5 * (bb.min.Y + bb.max.Y)
    return bd.Pos(-cx, -cy, -bb.min.Z) * shape


def orient_triplet_rear_face_down(
    blade: bd.Solid, fin: bd.Solid, iface: bd.Solid
) -> tuple[bd.Solid, bd.Solid, bd.Solid]:
    """Rotates blade, fin_body, and sacrificial_interface together keeping exact registration."""
    rb = bd.Rotation(-90, 0, 0) * blade
    rf = bd.Rotation(-90, 0, 0) * fin
    ri = bd.Rotation(-90, 0, 0) * iface
    bb = rb.bounding_box()
    xf = bd.Pos(-0.5 * (bb.min.X + bb.max.X), -0.5 * (bb.min.Y + bb.max.Y), -bb.min.Z)
    return xf * rb, xf * rf, xf * ri


def _device_tdp(d: DeviceSpec) -> float:
    return d.tdp_watts + (d.upper_deck.tdp_watts if d.upper_deck.enabled else 0.0)


def partition_plinth_groups(
    devices: list[DeviceSpec],
    tol: PrintTolerances,
    max_plinth_span_mm: float = 204.0,
) -> list[list[DeviceSpec]]:
    """
    Greedily partitions an ordered list of N devices into bed-fitting plinth modules
    with no hardcoded bay-count limit.
    """
    groups: list[list[DeviceSpec]] = []
    cur: list[DeviceSpec] = []
    cur_w = 0.0
    for d in devices:
        bw = d.resolved_blade_dimensions(tol)[0]
        if cur and cur_w + bw > max_plinth_span_mm:
            groups.append(cur)
            cur = [d]
            cur_w = bw
        else:
            cur.append(d)
            cur_w += bw
    if cur:
        groups.append(cur)
    return groups


def plan_plinths_and_fans(
    devices: list[DeviceSpec],
    tol: PrintTolerances,
    rack_cfg: RackConfig,
    target_fans: int | None = None,
    plinth_group_ids: list[list[str]] | None = None,
) -> list[tuple[list[tuple[int, DeviceSpec]], int]]:
    """
    Partitions arbitrary `N` devices across bed-fitting plinths and allocates `K`
    (`0..K_max`) 120mm updraft fans, prioritizing highest-TDP bay groups when `K < K_max`.
    """
    if not devices:
        raise ValueError("assemble_rack requires at least 1 DeviceSpec")
    if target_fans is not None and target_fans < 0:
        raise ValueError(f"target_fans must be >= 0, got {target_fans}")

    n = len(devices)
    bws = [d.resolved_blade_dimensions(tol)[0] for d in devices]
    tdps = [_device_tdp(d) for d in devices]
    max_span = max(tol.bed_max_x - 16.0, max(bws))
    min_fan_span = rack_cfg.fan_size_mm + 8.0

    groups: list[list[tuple[int, DeviceSpec]]]
    if plinth_group_ids:
        by_id_queue: list[tuple[int, DeviceSpec]] = list(enumerate(devices))
        groups = []
        used: set[int] = set()
        for gid_list in plinth_group_ids:
            grp = []
            for gid in gid_list:
                for idx, dev in by_id_queue:
                    if idx not in used and dev.id == gid:
                        grp.append((idx, dev))
                        used.add(idx)
                        break
            if grp:
                groups.append(grp)
        leftover = [(idx, dev) for idx, dev in by_id_queue if idx not in used]
        if leftover:
            groups.append(leftover)
    elif target_fans is None or target_fans == 0:
        raw_groups = partition_plinth_groups(devices, tol, max_plinth_span_mm=max_span)
        groups = []
        cursor = 0
        for rg in raw_groups:
            groups.append([(cursor + i, rg[i]) for i in range(len(rg))])
            cursor += len(rg)
    else:
        dp: list[tuple[int, int, float, int] | None] = [None] * (n + 1)
        dp[0] = (0, 0, 0.0, -1)
        for i in range(n):
            if dp[i] is None:
                continue
            base_fans, base_neg_cnt, base_tdp, _ = dp[i]
            cur_w = 0.0
            cur_tdp = 0.0
            for j in range(i, n):
                cur_w += bws[j]
                cur_tdp += tdps[j]
                if j > i and cur_w > max_span:
                    break
                cap = int(cur_w // min_fan_span) if cur_w >= min_fan_span else 0
                cand = (
                    base_fans + cap,
                    base_neg_cnt - 1,
                    base_tdp + (cur_tdp if cap > 0 else 0.0),
                    i,
                )
                prev = dp[j + 1]
                if prev is None or cand[:3] > prev[:3]:
                    dp[j + 1] = cand

        spans: list[tuple[int, int]] = []
        cur = n
        while cur > 0:
            prev_i = dp[cur][3]  # type: ignore[index]
            spans.append((prev_i, cur))
            cur = prev_i
        spans.reverse()
        groups = [[(k, devices[k]) for k in range(a, b)] for a, b in spans]

    group_caps: list[int] = []
    group_tdps: list[float] = []
    for grp in groups:
        gw = sum(bws[idx] for idx, _ in grp)
        cap = int(gw // min_fan_span) if gw >= min_fan_span else 0
        group_caps.append(cap)
        group_tdps.append(sum(tdps[idx] for idx, _ in grp))

    max_cap = sum(group_caps)
    if target_fans is None:
        assigned = list(group_caps)
    elif target_fans == 0:
        assigned = [0] * len(groups)
    else:
        if target_fans > max_cap:
            total_w = sum(bws)
            raise ValueError(
                f"Requested K={target_fans} fans, but N={n} devices (total width {total_w:.1f} mm) "
                f"fit at most {max_cap}x {rack_cfg.fan_size_mm:.0f}mm fans on a {tol.bed_max_x:.0f}mm bed."
            )
        assigned = [0] * len(groups)
        slots = [
            (group_tdps[gi], -gi, gi)
            for gi, cap in enumerate(group_caps)
            for _ in range(cap)
        ]
        slots.sort(reverse=True)
        for _, _, gi in slots[:target_fans]:
            assigned[gi] += 1

    return [(grp, fc) for grp, fc in zip(groups, assigned)]


def make_mock_device_envelope(
    device: DeviceSpec,
    tol: PrintTolerances,
    rack_cfg: RackConfig,
    rack_depth: float,
) -> bd.Compound:
    """Creates a lightweight envelope box (+ optional upper deck device) for assembly visualization."""
    slot_cx, _ = compute_device_slot_center_x(device, tol)
    if device.open_bottom_throat:
        z0 = rack_cfg.leg_height_mm + 29.8
    else:
        z0 = rack_cfg.plinth_height_mm + tol.floor_thickness

    dev_box = bd.Pos(slot_cx, 0, z0) * bd.Box(
        device.width_mm,
        device.depth_mm,
        device.height_mm,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    dev_box.label = f"device_{device.id}"
    dev_box.color = "#94A3B8" if device.id == "mac_mini_m4" else "#334155"
    items = [dev_box]

    if device.upper_deck.enabled:
        mid_z = (
            float(device.upper_deck.mid_shelf_z_mm)
            if device.upper_deck.mid_shelf_z_mm is not None
            else (
                rack_cfg.mid_shelf_z_mm
                if device.id == "mac_mini_m4"
                else min(
                    max(rack_cfg.mid_shelf_z_mm, tol.floor_thickness + device.height_mm + 6.0),
                    rack_cfg.rack_height_mm - tol.floor_thickness - tol.deck_thickness - 40.0,
                )
            )
        )
        uz0 = rack_cfg.plinth_height_mm + mid_z + tol.deck_thickness
        up_box = bd.Pos(0, 0, uz0) * bd.Box(
            device.upper_deck.width_mm,
            device.upper_deck.depth_mm,
            device.upper_deck.height_mm,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        up_box.label = f"upper_{device.id}"
        up_box.color = "#CBD5E1"
        items.append(up_box)

    return bd.Compound(children=items)


def assemble_rack(
    devices: list[DeviceSpec],
    tol: PrintTolerances | None = None,
    rack_cfg: RackConfig | None = None,
    rack_depth_override: float | None = None,
    plinth_group_ids: list[list[str]] | None = None,
    target_fans: int | None = None,
    include_mock_devices: bool = False,
) -> dict:
    """
    Assembles all plinths and vertical blades for arbitrary `N` `devices` and `K` `target_fans`.
    Returns a dict with:
      - `plinths`: list of (name, bd.Solid, list[DeviceSpec], x_center, fan_count)
      - `blades`: list of (name, bd.Solid, DeviceSpec, x_center)
      - `assembly`: bd.Compound
      - `rack_depth_mm`: float
      - `total_width_mm`: float
      - `device_count`: int
      - `fan_count`: int
    """
    tol = tol or PrintTolerances()
    rack_cfg = rack_cfg or RackConfig()

    rack_d = max(d.resolved_rack_depth(tol, rack_depth_override) for d in devices)
    total_w, blade_xs = compute_blade_x_centers(devices, tol)

    planned = plan_plinths_and_fans(
        devices=devices,
        tol=tol,
        rack_cfg=rack_cfg,
        target_fans=target_fans,
        plinth_group_ids=plinth_group_ids,
    )

    plinth_entries = []
    blade_entries = []
    all_children = []
    total_fans = 0

    for g_idx, (grp, n_fans) in enumerate(planned):
        grp_devs = [d for _, d in grp]
        grp_indices = [i for i, _ in grp]
        first_idx = grp_indices[0]
        last_idx = grp_indices[-1]
        # Center X of this plinth group in global rack coords
        first_bw = devices[first_idx].resolved_blade_dimensions(tol)[0]
        last_bw = devices[last_idx].resolved_blade_dimensions(tol)[0]
        x_min_g = blade_xs[first_idx] - first_bw / 2.0
        x_max_g = blade_xs[last_idx] + last_bw / 2.0
        grp_cx = round(0.5 * (x_min_g + x_max_g), 4)

        plinth_solid = build_plinth(
            blades=grp_devs,
            tol=tol,
            rack_cfg=rack_cfg,
            rack_depth_override=rack_d,
            fan_count=n_fans,
            has_left_female=(g_idx > 0),
            has_right_male=True,
        )
        p_name = f"plinth_{g_idx + 1:02d}_{'_'.join(d.id for d in grp_devs)}"
        placed_p = bd.Pos(grp_cx, 0, 0) * plinth_solid
        placed_p.label = p_name
        placed_p.color = "#4B525C" if g_idx % 2 == 0 else "#5A6270"
        all_children.append(placed_p)
        plinth_entries.append((p_name, plinth_solid, grp_devs, grp_cx, n_fans))
        total_fans += n_fans

    for b_idx, (dev, bx) in enumerate(zip(devices, blade_xs)):
        # Respect device side_interlocks while keeping left-most edge female-free if desired
        if dev.side_interlocks == "none":
            has_l, has_r = False, False
        else:
            has_l = (b_idx > 0) and (devices[b_idx - 1].side_interlocks != "none")
            has_r = True
            if dev.side_interlocks == "left_only":
                has_r = False
            elif dev.side_interlocks == "right_only":
                has_l = False

        blade_solid = build_blade(
            device=dev,
            tol=tol,
            rack_cfg=rack_cfg,
            rack_depth_override=rack_d,
            has_left_female=has_l,
            has_right_male=has_r,
        )
        b_name = f"blade_{b_idx + 1:02d}_{dev.id}"
        placed_b = bd.Pos(bx, 0, rack_cfg.plinth_height_mm) * blade_solid
        placed_b.label = b_name
        placed_b.color = "#C8CED6"
        all_children.append(placed_b)
        blade_entries.append((b_name, blade_solid, dev, bx))

        if include_mock_devices:
            mock = make_mock_device_envelope(dev, tol, rack_cfg, rack_d)
            placed_m = bd.Pos(bx, 0, 0) * mock
            all_children.append(placed_m)

    assembly = bd.Compound(children=all_children, label="chimney_blade_assembly")
    return {
        "plinths": plinth_entries,
        "blades": blade_entries,
        "assembly": assembly,
        "rack_depth_mm": rack_d,
        "total_width_mm": total_w,
        "device_count": len(devices),
        "fan_count": total_fans,
    }


def export_standard_3mf(
    stl_files: list[Path],
    out_3mf: Path,
    part_role: PartRole = "blade",
    extruder: int = 2,
) -> Path:
    """
    Packages one or more STL files into a clean 3MF Core 1.2.3 archive with embedded
    OrcaSlicer recommended Thermal-Safe PETG process/filament metadata
    (`Metadata/project_settings.config` & `Metadata/model_settings.config`).
    """
    import trimesh

    objects_xml = []
    build_items_xml = []
    model_cfg_specs: list[tuple[int, str, int, PartRole]] = []
    offset_x = 0.0

    for idx, stl_p in enumerate(stl_files, start=1):
        mesh = trimesh.load_mesh(str(stl_p), force="mesh")
        verts = mesh.vertices
        faces = mesh.faces
        xs, ys, zs = verts[:, 0], verts[:, 1], verts[:, 2]
        w = float(xs.max() - xs.min())
        cx = float(0.5 * (xs.max() + xs.min()))
        cy = float(0.5 * (ys.max() + ys.min()))
        zmin = float(zs.min())

        v_lines = "\n".join(
            f'          <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>'
            for x, y, z in verts
        )
        t_lines = "\n".join(
            f'          <triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>'
            for a, b, c in faces
        )
        objects_xml.append(
            f'    <object id="{idx}" name="{stl_p.stem}" type="model">\n'
            f'      <mesh>\n'
            f'        <vertices>\n{v_lines}\n        </vertices>\n'
            f'        <triangles>\n{t_lines}\n        </triangles>\n'
            f'      </mesh>\n'
            f'    </object>'
        )
        tx = (110.0 - cx) if len(stl_files) == 1 else (110.0 - cx + offset_x)
        ty = 110.0 - cy
        tz = -zmin
        build_items_xml.append(
            f'    <item objectid="{idx}" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} {tz:.4f}"/>'
        )
        model_cfg_specs.append((idx, stl_p.stem, extruder, part_role))
        offset_x += w + 10.0

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '  <metadata name="Application">OrcaSlicer</metadata>\n'
        '  <metadata name="Title">CHIMNEY-BLADE Parametric Rack</metadata>\n'
        f'  <metadata name="Description">{ORCA_RECOMMENDED_SUMMARY}</metadata>\n'
        '  <metadata name="License">CC BY-NC-SA 4.0</metadata>\n'
        '  <resources>\n'
        + "\n".join(objects_xml)
        + "\n  </resources>\n  <build>\n"
        + "\n".join(build_items_xml)
        + "\n  </build>\n</model>\n"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '  <Default Extension="config" ContentType="text/plain"/>\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    project_cfg_json = json.dumps(build_3mf_project_settings(part_role), indent=2)
    model_cfg_xml = build_3mf_model_settings(model_cfg_specs)

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_3mf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr("Metadata/project_settings.config", project_cfg_json)
        zf.writestr("Metadata/model_settings.config", model_cfg_xml)
    return out_3mf


def export_combo_bundle(
    combo_id: str,
    devices: list[DeviceSpec],
    out_dir: Path,
    tol: PrintTolerances | None = None,
    rack_cfg: RackConfig | None = None,
    rack_depth_override: float | None = None,
    plinth_group_ids: list[list[str]] | None = None,
    target_fans: int | None = None,
    export_step: bool = True,
    export_fins: bool = True,
    export_3mf: bool = True,
) -> dict:
    """Exports complete STEP, upright STL, Rear-Face-Down print-plate STLs, 3MF, and BOM."""
    tol = tol or PrintTolerances()
    rack_cfg = rack_cfg or RackConfig()

    out_dir.mkdir(parents=True, exist_ok=True)
    asm_dir = out_dir / "assembly"
    plates_dir = out_dir / "print_plates_stl"
    step_dir = out_dir / "step"
    fins_dir = plates_dir / "fin_supports"
    for d in (asm_dir, plates_dir):
        d.mkdir(parents=True, exist_ok=True)
    if export_step:
        step_dir.mkdir(parents=True, exist_ok=True)
    if export_fins:
        fins_dir.mkdir(parents=True, exist_ok=True)

    res_hw_free = assemble_rack(
        devices=devices,
        tol=tol,
        rack_cfg=rack_cfg,
        rack_depth_override=rack_depth_override,
        plinth_group_ids=plinth_group_ids,
        target_fans=target_fans,
        include_mock_devices=False,
    )
    # Export rack_only BEFORE wrapping children into a new Compound (build123d Compound reparents anytree nodes!)
    bd.export_stl(res_hw_free["assembly"], str(asm_dir / f"{combo_id}_rack_only.stl"))
    if export_step:
        bd.export_step(res_hw_free["assembly"], str(asm_dir / f"{combo_id}_rack_only.step"))

    mock_children = list(res_hw_free["assembly"].children)
    for _, _, dev, bx in res_hw_free["blades"]:
        mock = make_mock_device_envelope(dev, tol, rack_cfg, res_hw_free["rack_depth_mm"])
        mock_children.append(bd.Pos(bx, 0, 0) * mock)
    res_with_devices_asm = bd.Compound(children=mock_children, label="chimney_blade_assembly")
    res = res_hw_free

    bd.export_stl(res_with_devices_asm, str(asm_dir / f"{combo_id}_with_devices.stl"))
    if export_step:
        bd.export_step(res_with_devices_asm, str(asm_dir / f"{combo_id}_with_devices.step"))

    plate_stls: list[Path] = []
    plinth_plate_specs: list[tuple[Path, PartRole]] = []
    blade_plate_stls: list[Path] = []
    part_metrics = []
    petg_density_g_cm3 = 1.27

    for p_name, p_solid, grp_devs, _, n_fans in res_hw_free["plinths"]:
        if export_step:
            bd.export_step(p_solid, str(step_dir / f"{p_name}.step"))
        p_plate = orient_upright_on_bed(p_solid)
        if tol.anti_warp_mouse_ears:
            p_plate = attach_anti_warp_mouse_ears(p_plate, tol.mouse_ear_dia, tol.mouse_ear_height)
        p_path = plates_dir / f"{p_name}_PETG_GREY.stl"
        bd.export_stl(p_plate, str(p_path))
        plate_stls.append(p_path)
        plinth_role: PartRole = "plinth_fan" if n_fans >= 1 else "plinth_passive"
        plinth_plate_specs.append((p_path, plinth_role))
        bb = p_plate.bounding_box()
        vol_cm3 = p_solid.volume / 1000.0
        part_metrics.append({
            "name": p_name,
            "role": "plinth",
            "material": "PETG (Space Grey recommended)",
            "print_orientation": "upright",
            "print_bbox_mm": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
            "solid_volume_cm3": round(vol_cm3, 2),
            "approx_weight_g_45pct_solid_equiv": round(vol_cm3 * petg_density_g_cm3 * 0.55, 1),
            "fan_count": n_fans,
            "has_120mm_fan_drawer": n_fans >= 1,
        })

    for b_name, b_solid, dev, _ in res_hw_free["blades"]:
        if export_step:
            bd.export_step(b_solid, str(step_dir / f"{b_name}.step"))
        b_plate = orient_rear_face_down(b_solid)
        if tol.anti_warp_mouse_ears:
            b_plate = attach_anti_warp_mouse_ears(b_plate, tol.mouse_ear_dia, tol.mouse_ear_height)
        b_path = plates_dir / f"{b_name}_PETG_SILVER.stl"
        bd.export_stl(b_plate, str(b_path))
        plate_stls.append(b_path)
        blade_plate_stls.append(b_path)
        bb = b_plate.bounding_box()
        vol_cm3 = b_solid.volume / 1000.0

        fin_files = []
        if export_fins:
            fins = make_blade_fin_supports(b_solid, dev, tol, rack_cfg, rack_depth_override=res["rack_depth_mm"])
            if fins is not None:
                fin_body, sac_iface = fins
                _, pf, pi = orient_triplet_rear_face_down(b_solid, fin_body, sac_iface)
                fb_path = fins_dir / f"{b_name}_fin_body.stl"
                si_path = fins_dir / f"{b_name}_sacrificial_interface.stl"
                bd.export_stl(pf, str(fb_path))
                bd.export_stl(pi, str(si_path))
                fin_files = [fb_path.name, si_path.name]

        part_metrics.append({
            "name": b_name,
            "role": "blade",
            "device_id": dev.id,
            "device_name": dev.name,
            "material": "PETG (Metallic Silver recommended)",
            "print_orientation": "rear_face_down",
            "print_bbox_mm": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
            "solid_volume_cm3": round(vol_cm3, 2),
            "approx_weight_g_55pct_equiv": round(vol_cm3 * petg_density_g_cm3 * 0.55, 1),
            "fin_support_files": fin_files,
        })

    if export_3mf:
        for p_path, p_role in plinth_plate_specs:
            export_standard_3mf(
                [p_path],
                out_dir / "3mf" / f"{p_path.stem}.3mf",
                part_role=p_role,
                extruder=1,
            )
        for b_path in blade_plate_stls:
            export_standard_3mf(
                [b_path],
                out_dir / "3mf" / f"{b_path.stem}.3mf",
                part_role="blade",
                extruder=2,
            )

    fan_count = res_hw_free["fan_count"]
    total_tdp = sum(d.tdp_watts + (d.upper_deck.tdp_watts if d.upper_deck.enabled else 0.0) for d in devices)
    bom = {
        "combo_id": combo_id,
        "recommended_material": "PETG (HDT ~70-80 C, 250 C nozzle, 75-80 C Textured PEI). Do NOT use PLA.",
        "device_count": len(devices),
        "fan_count": fan_count,
        "rack_depth_mm": res["rack_depth_mm"],
        "total_width_mm": round(res["total_width_mm"], 2),
        "total_height_mm": rack_cfg.plinth_height_mm + rack_cfg.rack_height_mm,
        "total_system_tdp_watts": total_tdp,
        "hardware_bom": {
            "noctua_nf_a12x25_5v_fans": fan_count,
            "metal_pins_or_screws_required": 0,
            "devices": [d.name for d in devices],
        },
        "tolerances": asdict(tol),
        "parts": part_metrics,
    }
    (out_dir / "bom.json").write_text(json.dumps(bom, indent=2), encoding="utf-8")
    return bom
