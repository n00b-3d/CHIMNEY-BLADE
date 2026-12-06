"""
Exports watertight meter-scaled STL surfaces and a `cfd_manifest.json` from any
parametric CHIMNEY-BLADE combo for 3D OpenFOAM v1912 Conjugate Thermal CFD
(snappyHexMesh + buoyantSimpleFoam).
"""
from __future__ import annotations

import argparse
import json
import math
import struct
from pathlib import Path

import build123d as bd

from vertical_blades.blade_generator import compute_device_slot_center_x
from vertical_blades.config import (
    DeviceSpec,
    PrintTolerances,
    RackConfig,
    load_combos,
    load_hardware_catalog,
)
from vertical_blades.rack_assembler import assemble_rack


def export_stl_meters(
    shape: bd.Shape,
    path: Path,
    tolerance: float = 0.15,
    angular_tolerance: float = 0.25,
) -> float:
    """Exports `shape` to binary STL scaled from mm to meters, returning surface area in m^2."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".mm.stl")
    bd.export_stl(shape, str(tmp), tolerance=tolerance, angular_tolerance=angular_tolerance)
    data = bytearray(tmp.read_bytes())
    n = struct.unpack_from("<I", data, 80)[0]
    off = 84
    area_m2 = 0.0
    for _ in range(n):
        nx, ny, nz, x1, y1, z1, x2, y2, z2, x3, y3, z3 = struct.unpack_from("<12f", data, off)
        x1 *= 1e-3; y1 *= 1e-3; z1 *= 1e-3
        x2 *= 1e-3; y2 *= 1e-3; z2 *= 1e-3
        x3 *= 1e-3; y3 *= 1e-3; z3 *= 1e-3
        struct.pack_into("<12f", data, off, nx, ny, nz, x1, y1, z1, x2, y2, z2, x3, y3, z3)
        ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
        vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        area_m2 += 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
        off += 50
    path.write_bytes(data)
    tmp.unlink(missing_ok=True)
    return area_m2


def export_combo_cfd_surfaces(combo_id: str, out_dir: Path) -> Path:
    catalog = load_hardware_catalog()
    combos = load_combos()
    combo = combos[combo_id]
    devices = [catalog[d] for d in combo.devices]

    tol = PrintTolerances()
    rack_cfg = RackConfig()
    res = assemble_rack(
        devices=devices,
        tol=tol,
        rack_cfg=rack_cfg,
        rack_depth_override=combo.rack_depth_mm,
        plinth_group_ids=combo.plinth_groups,
        target_fans=combo.target_fans,
        include_mock_devices=False,
    )

    # Shift global X so the primary fan plinth sits centered at (X=0, Y=0)
    core_plinth_cx = res["plinths"][0][3]
    rack_children = []
    fan_x_centers_mm: list[float] = []
    fan_solids: list[bd.Shape] = []
    fan_frame = bd.Box(120.0, 120.0, 25.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    fan_bore = bd.Cylinder(radius=57.5, height=28.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    fan_hub = bd.Cylinder(radius=22.25, height=23.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    fan_proto = (fan_frame - (bd.Pos(0, 0, -1.0) * fan_bore)) + (bd.Pos(0, 0, 1.4) * fan_hub)

    for _, p_sol, grp_devs, px, n_fans in res["plinths"]:
        shifted_px = px - core_plinth_cx
        rack_children.append(bd.Pos(shifted_px, 0, 0) * p_sol)
        if n_fans >= 1:
            grp_w = sum(d.resolved_blade_dimensions(tol)[0] for d in grp_devs)
            if n_fans == 1:
                fxs = [shifted_px]
            else:
                step = grp_w / n_fans
                fxs = [shifted_px - grp_w / 2.0 + step * (fi + 0.5) for fi in range(n_fans)]
            for fx in fxs:
                fan_x_centers_mm.append(round(fx, 2))
                fan_solids.append(bd.Pos(fx, 0, rack_cfg.leg_height_mm + 3.0) * fan_proto)

    for _, b_sol, _, bx in res["blades"]:
        rack_children.append(bd.Pos(bx - core_plinth_cx, 0, rack_cfg.plinth_height_mm) * b_sol)

    rack_compound = bd.Compound(children=rack_children)
    rack_bb = rack_compound.bounding_box()
    if not fan_solids:
        fan_x_centers_mm = [0.0]
        fan_solids = [bd.Pos(0.0, 0, rack_cfg.leg_height_mm + 3.0) * fan_proto]
    noctua_compound = bd.Compound(children=fan_solids)

    out_dir.mkdir(parents=True, exist_ok=True)
    areas: dict[str, float] = {}
    areas["rack_enclosure"] = export_stl_meters(rack_compound, out_dir / "rack_enclosure.stl", 0.22, 0.30)
    areas["fan_frame_hub"] = export_stl_meters(noctua_compound, out_dir / "fan_frame_hub.stl", 0.12, 0.20)

    device_entries = []
    for idx, (_, _, dev, bx_raw) in enumerate(res["blades"]):
        bx = bx_raw - core_plinth_cx
        slot_cx, _ = compute_device_slot_center_x(dev, tol)
        cx = bx + slot_cx
        z0 = (rack_cfg.leg_height_mm + 29.8) if dev.open_bottom_throat else (rack_cfg.plinth_height_mm + tol.floor_thickness)
        zc = z0 + dev.height_mm / 2.0

        # Use nominal chassis width for Mac mini (50.1 mm) for exact aluminum body heat flux
        w_body = dev.nominal_width_mm if (dev.id == "mac_mini_m4" and dev.nominal_width_mm) else dev.width_mm
        shell = bd.Pos(cx, 0, z0) * bd.Box(
            w_body, dev.depth_mm, dev.height_mm,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )

        patch_name = f"dev{idx}_{dev.id}"
        entry: dict = {
            "index": idx,
            "id": dev.id,
            "name": dev.name,
            "patch": patch_name,
            "tdp_watts": dev.tdp_watts,
            "bbox_mm": [
                round(cx - w_body / 2.0, 2),
                round(cx + w_body / 2.0, 2),
                round(-dev.depth_mm / 2.0, 2),
                round(dev.depth_mm / 2.0, 2),
                round(z0, 2),
                round(z0 + dev.height_mm, 2),
            ],
            "has_blower": False,
        }

        if dev.id == "mac_mini_m4":
            foot_x = cx + w_body / 2.0  # +X circular foot facing chimney
            in_pad = bd.Pos(foot_x - 0.6, -24.0, zc) * bd.Box(2.0, 38.0, 74.0)
            ex_pad = bd.Pos(foot_x - 0.6, +24.0, zc) * bd.Box(2.0, 38.0, 74.0)
            shell = shell - (bd.Pos(foot_x - 0.4, -24.0, zc) * bd.Box(1.8, 37.0, 73.0)) - (bd.Pos(foot_x - 0.4, +24.0, zc) * bd.Box(1.8, 37.0, 73.0))
            in_p = f"{patch_name}_intake"
            ex_p = f"{patch_name}_exhaust"
            areas[in_p] = export_stl_meters(in_pad, out_dir / f"{in_p}.stl", 0.12, 0.2)
            areas[ex_p] = export_stl_meters(ex_pad, out_dir / f"{ex_p}.stl", 0.12, 0.2)
            entry.update({
                "has_blower": True,
                "blower_model": "mac_m4",
                "q_shell_w": 13.0,
                "q_air_w": 52.0,
                "intake_patch": in_p,
                "exhaust_patch": ex_p,
            })
        elif dev.id == "hades_canyon":
            x_min = cx - w_body / 2.0
            in_pad = bd.Pos(x_min + 0.6, 0.0, zc) * bd.Box(2.0, 96.0, 146.0)
            ex_pad = bd.Pos(cx, dev.depth_mm / 2.0 - 0.6, zc) * bd.Box(30.0, 2.0, 160.0)
            shell = shell - (bd.Pos(x_min + 0.4, 0.0, zc) * bd.Box(1.8, 95.0, 145.0)) - (bd.Pos(cx, dev.depth_mm / 2.0 - 0.4, zc) * bd.Box(29.0, 1.8, 159.0))
            in_p = f"{patch_name}_intake"
            ex_p = f"{patch_name}_exhaust"
            areas[in_p] = export_stl_meters(in_pad, out_dir / f"{in_p}.stl", 0.12, 0.2)
            areas[ex_p] = export_stl_meters(ex_pad, out_dir / f"{ex_p}.stl", 0.12, 0.2)
            entry.update({
                "has_blower": True,
                "blower_model": "hades_nuc",
                "q_shell_w": 15.0,
                "q_air_w": 85.0,
                "intake_patch": in_p,
                "exhaust_patch": ex_p,
            })
        elif dev.id == "lenovo_tiny_m920q":
            y_front = -dev.depth_mm / 2.0
            y_rear = dev.depth_mm / 2.0
            in_pad = bd.Pos(cx, y_front + 0.6, zc) * bd.Box(26.0, 2.0, 110.0)
            ex_pad = bd.Pos(cx, y_rear - 0.6, zc) * bd.Box(26.0, 2.0, 110.0)
            shell = shell - (bd.Pos(cx, y_front + 0.4, zc) * bd.Box(25.0, 1.8, 109.0)) - (bd.Pos(cx, y_rear - 0.4, zc) * bd.Box(25.0, 1.8, 109.0))
            in_p = f"{patch_name}_intake"
            ex_p = f"{patch_name}_exhaust"
            areas[in_p] = export_stl_meters(in_pad, out_dir / f"{in_p}.stl", 0.12, 0.2)
            areas[ex_p] = export_stl_meters(ex_pad, out_dir / f"{ex_p}.stl", 0.12, 0.2)
            entry.update({
                "has_blower": True,
                "blower_model": "tiny_65w",
                "q_shell_w": 10.0,
                "q_air_w": 55.0,
                "intake_patch": in_p,
                "exhaust_patch": ex_p,
            })
        elif dev.id in {"beelink_ser8", "asus_nuc14_tall"}:
            x_min = cx - w_body / 2.0
            span_yz = min(88.0, dev.depth_mm - 20.0)
            span_z = min(88.0, dev.height_mm - 22.0)
            in_pad = bd.Pos(x_min + 0.6, 0.0, zc) * bd.Box(2.0, span_yz, span_z)
            ex_pad = bd.Pos(cx, dev.depth_mm / 2.0 - 0.6, zc) * bd.Box(min(30.0, w_body - 10.0), 2.0, span_z)
            shell = (
                shell
                - (bd.Pos(x_min + 0.4, 0.0, zc) * bd.Box(1.8, span_yz - 1.0, span_z - 1.0))
                - (bd.Pos(cx, dev.depth_mm / 2.0 - 0.4, zc) * bd.Box(min(29.0, w_body - 11.0), 1.8, span_z - 1.0))
            )
            in_p = f"{patch_name}_intake"
            ex_p = f"{patch_name}_exhaust"
            areas[in_p] = export_stl_meters(in_pad, out_dir / f"{in_p}.stl", 0.12, 0.2)
            areas[ex_p] = export_stl_meters(ex_pad, out_dir / f"{ex_p}.stl", 0.12, 0.2)
            entry.update({
                "has_blower": True,
                "blower_model": "tiny_65w",
                "q_shell_w": 12.0,
                "q_air_w": 53.0,
                "intake_patch": in_p,
                "exhaust_patch": ex_p,
            })
        else:
            entry["q_shell_w"] = float(dev.tdp_watts)

        areas[patch_name] = export_stl_meters(shell, out_dir / f"{patch_name}.stl", 0.15, 0.25)
        device_entries.append(entry)

        if dev.upper_deck.enabled:
            mid_z = (
                float(dev.upper_deck.mid_shelf_z_mm)
                if dev.upper_deck.mid_shelf_z_mm is not None
                else rack_cfg.mid_shelf_z_mm
            )
            uz0 = rack_cfg.plinth_height_mm + mid_z + tol.deck_thickness
            up_box = bd.Pos(bx, 0, uz0) * bd.Box(
                dev.upper_deck.width_mm,
                dev.upper_deck.depth_mm,
                dev.upper_deck.height_mm,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            up_name = f"dev{idx}_upper_{dev.id}"
            areas[up_name] = export_stl_meters(up_box, out_dir / f"{up_name}.stl", 0.12, 0.2)
            device_entries.append({
                "index": idx,
                "id": f"upper_{dev.id}",
                "name": dev.upper_deck.name,
                "patch": up_name,
                "tdp_watts": dev.upper_deck.tdp_watts,
                "q_shell_w": dev.upper_deck.tdp_watts,
                "bbox_mm": [
                    round(bx - dev.upper_deck.width_mm / 2.0, 2),
                    round(bx + dev.upper_deck.width_mm / 2.0, 2),
                    round(-dev.upper_deck.depth_mm / 2.0, 2),
                    round(dev.upper_deck.depth_mm / 2.0, 2),
                    round(uz0, 2),
                    round(uz0 + dev.upper_deck.height_mm, 2),
                ],
                "has_blower": False,
            })

    manifest = {
        "combo_id": combo_id,
        "rack_depth_mm": res["rack_depth_mm"],
        "fan_x_centers_mm": fan_x_centers_mm,
        "rack_bbox_mm": [
            round(rack_bb.min.X, 2), round(rack_bb.max.X, 2),
            round(rack_bb.min.Y, 2), round(rack_bb.max.Y, 2),
            round(rack_bb.min.Z, 2), round(rack_bb.max.Z, 2),
        ],
        "areas_m2": areas,
        "devices": device_entries,
    }
    manifest_path = out_dir / "cfd_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Exported OpenFOAM surfaces for {combo_id} -> {out_dir} ({len(areas)} STLs)")
    return manifest_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Export watertight OpenFOAM STL surfaces for a combo.")
    parser.add_argument("--combo", required=True, help="Combo ID from combos.json")
    parser.add_argument("--out", type=Path, required=True, help="Output surface directory")
    args = parser.parse_args()
    export_combo_cfd_surfaces(args.combo, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
