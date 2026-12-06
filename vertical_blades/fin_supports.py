"""
Parametric Zero-Mid-Air Wall-Anchored Breakaway Fin + Option-B Sacrificial Interface Generator
for Rear-Face-Down PETG Printing (OrcaSlicer / Bambu Studio 3-Part .3mf).

Every blade with internal guide ribs or front foot arches can optionally export:
  1. Main Blade (permanent body, zero support scars)
  2. Wall-Anchored Breakaway Fin Body (wall_loops=2, 0% infill, 0 top shells)
  3. Option-B Sacrificial Interface Ribbon (0.40 mm = 2 layers, wall_loops=1, 70% aligned rectilinear)
"""
from __future__ import annotations

import build123d as bd

from vertical_blades.config import DeviceSpec, PrintTolerances, RackConfig

AIR_GAP_Z = 0.22
IFACE_THICK = 0.40
WALL_SLIT = 0.45
EMBED_DEPTH = 0.55
FOOT_HEIGHT = 1.20
TOOTH_THICK = 0.85
RUNNER_THICK = 0.85
TOOTH_PITCH = 6.5


def _find_solid_wall_z_anchors(
    blade: bd.Solid,
    x_wall: float,
    is_left: bool,
    y_band_lo: float,
    y_band_hi: float,
    z_min: float,
    z_max: float,
    min_spacing: float = 9.0,
) -> list[float]:
    x_probe = x_wall - 0.50 if is_left else x_wall + 0.50
    band_h = max(0.6, abs(y_band_hi - y_band_lo))
    probe = bd.Pos(x_probe, 0.5 * (y_band_lo + y_band_hi), 0.5 * (z_min + z_max)) * bd.Box(
        0.7, band_h, max(1.0, z_max - z_min)
    )
    hit = blade & probe
    solids = list(hit.solids()) if hasattr(hit, "solids") else []
    raw_zs: list[float] = []
    for s in solids:
        bb = s.bounding_box()
        if (bb.max.Z - bb.min.Z) >= 1.0 and (bb.max.Y - bb.min.Y) >= band_h * 0.80:
            z0 = bb.min.Z + 0.55
            z1 = bb.max.Z - 0.55
            if z1 - z0 <= min_spacing:
                raw_zs.append(0.5 * (bb.min.Z + bb.max.Z))
            else:
                z = z0
                while z <= z1 + 1e-3:
                    raw_zs.append(z)
                    z += min_spacing
                if z1 - raw_zs[-1] > 3.0:
                    raw_zs.append(z1)

    raw_zs.sort()
    selected: list[float] = []
    for zc in raw_zs:
        if not selected or (zc - selected[-1]) >= min_spacing * 0.60:
            selected.append(zc)
    if raw_zs and selected and (raw_zs[-1] - selected[-1]) > min_spacing * 0.50:
        selected.append(raw_zs[-1])
    return selected


def _make_local_wall_comb_fin_pair(
    blade: bd.Solid,
    x_wall: float,
    rib_w: float,
    is_left: bool,
    y_overhang: float,
    z_ranges: list[tuple[float, float]],
    pitch: float = TOOTH_PITCH,
    air_gap: float = AIR_GAP_Z,
    max_y_bot: float | None = None,
) -> tuple[bd.Solid, bd.Solid] | None:
    sgn = 1.0 if is_left else -1.0
    x_embed = x_wall - sgn * EMBED_DEPTH
    x_slit = x_wall + sgn * WALL_SLIT
    x_run_out = x_wall + sgn * (WALL_SLIT + RUNNER_THICK)
    x_tip = x_wall + sgn * max(0.8, rib_w - 0.15)
    if sgn * (x_tip - x_run_out) < 0.8:
        x_tip = x_run_out + sgn * 0.9

    y_iface_top = y_overhang + air_gap
    y_iface_bot = y_iface_top + IFACE_THICK
    tip_h = 1.2
    span_x = max(1.0, abs(x_tip - x_run_out))
    y_ramp_top = y_iface_bot + tip_h
    y_ramp_bot = y_ramp_top + span_x
    y_tie_bot = y_ramp_bot + 0.6
    y_foot_bot = y_tie_bot + FOOT_HEIGHT

    if max_y_bot is not None and y_foot_bot > max_y_bot:
        y_foot_bot = max_y_bot
        y_tie_bot = y_foot_bot - FOOT_HEIGHT
        y_ramp_bot = min(y_ramp_bot, y_tie_bot - 0.2)
        y_ramp_top = min(y_ramp_top, y_iface_bot + 0.6)

    foot_prof = [
        (x_embed, y_foot_bot),
        (x_wall + sgn * 0.35, y_foot_bot),
        (x_run_out, y_tie_bot),
        (x_slit, y_tie_bot),
        (x_embed, y_tie_bot + 0.2),
    ]
    with bd.BuildPart() as fbp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*foot_prof, align=None)
        bd.extrude(amount=TOOTH_THICK)
    foot_proto = fbp.part

    tooth_prof = [
        (x_slit, y_tie_bot),
        (x_run_out, y_tie_bot),
        (x_run_out, y_ramp_bot),
        (x_tip, y_ramp_top),
        (x_tip, y_iface_bot),
        (x_slit, y_iface_bot),
    ]
    with bd.BuildPart() as tbp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*tooth_prof, align=None)
        bd.extrude(amount=TOOTH_THICK)
    tooth_proto = tbp.part

    fin_parts: list[bd.Solid] = []
    iface_parts: list[bd.Solid] = []
    for z0, z1 in z_ranges:
        if (z1 - z0) < 1.8:
            continue
        anchor_zs = _find_solid_wall_z_anchors(
            blade, x_wall, is_left, y_tie_bot + 0.1, y_foot_bot, z0 + 0.5, z1 - 0.5, min_spacing=9.0
        )
        if not anchor_zs:
            anchor_zs = _find_solid_wall_z_anchors(
                blade, x_wall, is_left, y_tie_bot - 0.5, y_foot_bot + 0.5, z0 + 0.4, z1 - 0.4, min_spacing=8.0
            )
        if not anchor_zs:
            anchor_zs = [0.5 * (z0 + z1)]

        for zc in anchor_zs:
            iface_parts.append(bd.Pos(0, 0, zc - TOOTH_THICK / 2.0) * foot_proto)

        z_tie_lo = max(z0, anchor_zs[0] - TOOTH_THICK / 2.0)
        z_tie_hi = min(z1, anchor_zs[-1] + TOOTH_THICK / 2.0)
        if (z_tie_hi - z_tie_lo) >= 1.5:
            tie_bar = bd.Pos(
                0.5 * (x_slit + x_run_out),
                0.5 * (y_iface_bot + y_tie_bot),
                0.5 * (z_tie_lo + z_tie_hi),
            ) * bd.Box(RUNNER_THICK, y_tie_bot - y_iface_bot, z_tie_hi - z_tie_lo)
            fin_parts.append(tie_bar)

        z_teeth: list[float] = []
        z = z_tie_lo + TOOTH_THICK / 2.0
        while z <= z_tie_hi - TOOTH_THICK / 2.0 + 1e-3:
            z_teeth.append(z)
            z += pitch
        if z_teeth and (z_tie_hi - TOOTH_THICK / 2.0 - z_teeth[-1]) > 2.2:
            z_teeth.append(z_tie_hi - TOOTH_THICK / 2.0)
        for zc in z_teeth:
            fin_parts.append(bd.Pos(0, 0, zc - TOOTH_THICK / 2.0) * tooth_proto)

        iface_strip = bd.Pos(
            0.5 * (x_slit + x_tip),
            0.5 * (y_iface_top + y_iface_bot),
            0.5 * (z_tie_lo + z_tie_hi),
        ) * bd.Box(abs(x_tip - x_slit), IFACE_THICK, z_tie_hi - z_tie_lo)
        iface_parts.append(iface_strip)

    if not fin_parts or not iface_parts:
        return None
    fin_out = fin_parts[0]
    for p in fin_parts[1:]:
        fin_out = fin_out + p
    iface_out = iface_parts[0]
    for p in iface_parts[1:]:
        iface_out = iface_out + p
    return fin_out, iface_out


def _make_local_wall_arch_fin_pair(
    blade: bd.Solid,
    x_left_wall: float,
    x_right_wall: float,
    y_overhang: float,
    z_lo: float,
    z_hi: float,
    pitch_z: float = 4.0,
    air_gap: float = AIR_GAP_Z,
) -> tuple[bd.Solid, bd.Solid] | None:
    x_l_slit = x_left_wall + WALL_SLIT
    x_r_slit = x_right_wall - WALL_SLIT
    x_mid = 0.5 * (x_l_slit + x_r_slit)
    half_span = 0.5 * (x_r_slit - x_l_slit)

    y_iface_top = y_overhang + air_gap
    y_iface_bot = y_iface_top + IFACE_THICK
    crown_h = 1.4
    y_crown_bot = y_iface_bot + crown_h
    y_arch_base = y_crown_bot + half_span + 0.6
    y_foot_bot = y_arch_base + FOOT_HEIGHT

    arch_rib = 2.2
    arch_thick = TOOTH_THICK

    outer_poly = [
        (x_l_slit, y_arch_base),
        (x_l_slit + arch_rib, y_arch_base),
        (x_mid, y_crown_bot + arch_rib),
        (x_r_slit - arch_rib, y_arch_base),
        (x_r_slit, y_arch_base),
        (x_r_slit, y_iface_bot),
        (x_l_slit, y_iface_bot),
    ]
    with bd.BuildPart() as abp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*outer_poly, align=None)
        bd.extrude(amount=arch_thick)
    arch_slice = abp.part

    xc = x_l_slit + 3.5
    while xc < x_r_slit - 3.5:
        dist_from_wall = min(xc - x_l_slit, x_r_slit - xc)
        y_arch_here = y_arch_base - dist_from_wall - arch_rib
        slot_h = y_arch_here - (y_iface_bot - 0.5)
        if slot_h > 1.8:
            arch_slice = arch_slice - (
                bd.Pos(xc, 0.5 * (y_iface_bot - 0.5 + y_arch_here), arch_thick / 2.0)
                * bd.Box(4.2, slot_h, arch_thick + 2.0)
            )
        xc += 5.6

    l_foot_poly = [
        (x_left_wall - EMBED_DEPTH, y_foot_bot),
        (x_left_wall + 0.35, y_foot_bot),
        (x_l_slit + arch_rib, y_arch_base),
        (x_l_slit, y_arch_base),
        (x_left_wall - EMBED_DEPTH, y_arch_base + 0.2),
    ]
    r_foot_poly = [
        (x_right_wall + EMBED_DEPTH, y_foot_bot),
        (x_right_wall - 0.35, y_foot_bot),
        (x_r_slit - arch_rib, y_arch_base),
        (x_r_slit, y_arch_base),
        (x_right_wall + EMBED_DEPTH, y_arch_base + 0.2),
    ]
    with bd.BuildPart() as lf_bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*l_foot_poly, align=None)
        bd.extrude(amount=arch_thick)
    with bd.BuildPart() as rf_bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*r_foot_poly, align=None)
        bd.extrude(amount=arch_thick)
    feet_slice = lf_bp.part + rf_bp.part

    z_span = z_hi - z_lo
    cand_zs = [z_lo + 0.6, z_hi - 0.6] if z_span <= 4.5 else []
    if not cand_zs:
        z = z_lo + 0.6
        while z <= z_hi - 0.6 + 1e-3:
            cand_zs.append(z)
            z += pitch_z
        if z_hi - 0.6 - cand_zs[-1] > 1.5:
            cand_zs.append(z_hi - 0.6)

    valid_zs: list[float] = []
    for zc in cand_zs:
        ok_both = True
        for is_l, xw in ((True, x_left_wall), (False, x_right_wall)):
            xp = xw - 0.50 if is_l else xw + 0.50
            pr = bd.Pos(xp, 0.5 * (y_arch_base + y_foot_bot), zc) * bd.Box(0.6, FOOT_HEIGHT, arch_thick)
            if (blade & pr).volume < 0.35 * (0.6 * FOOT_HEIGHT * arch_thick):
                ok_both = False
                break
        if ok_both:
            valid_zs.append(zc)

    if not valid_zs:
        return None

    fin_parts = [bd.Pos(0, 0, zc - arch_thick / 2.0) * arch_slice for zc in valid_zs]
    fin_out = fin_parts[0]
    for p in fin_parts[1:]:
        fin_out = fin_out + p

    z_if_lo = min(valid_zs) - arch_thick / 2.0
    z_if_hi = max(valid_zs) + arch_thick / 2.0
    iface_out = bd.Pos(
        x_mid, 0.5 * (y_iface_top + y_iface_bot), 0.5 * (z_if_lo + z_if_hi)
    ) * bd.Box(x_r_slit - x_l_slit, IFACE_THICK, z_if_hi - z_if_lo)
    for zc in valid_zs:
        iface_out = iface_out + (bd.Pos(0, 0, zc - arch_thick / 2.0) * feet_slice)

    return fin_out, iface_out


def make_blade_fin_supports(
    blade: bd.Solid,
    device: DeviceSpec,
    tol: PrintTolerances | None = None,
    rack_cfg: RackConfig | None = None,
    rack_depth_override: float | None = None,
) -> tuple[bd.Compound, bd.Compound] | None:
    """
    Generates wall-anchored breakaway fin + sacrificial interface pair for any blade
    with internal ribs or open bottom throat. Returns None if no rib/arch fins are needed.
    """
    tol = tol or PrintTolerances()
    rack_cfg = rack_cfg or RackConfig()

    _, in_w, rib_l, rib_r = device.resolved_blade_dimensions(tol)
    rack_d = device.resolved_rack_depth(tol, rack_depth_override)
    rack_h = rack_cfg.rack_height_mm
    floor_t = tol.floor_thickness

    shrink_d = device.depth_mm * (tol.shrinkage_comp_pct / 100.0)
    if device.upper_deck.enabled:
        mid_z = (
            float(device.upper_deck.mid_shelf_z_mm)
            if device.upper_deck.mid_shelf_z_mm is not None
            else (
                rack_cfg.mid_shelf_z_mm
                if device.id == "mac_mini_m4"
                else min(max(rack_cfg.mid_shelf_z_mm, floor_t + device.height_mm + 6.0), rack_h - floor_t - tol.deck_thickness - 40.0)
            )
        )
        cav_d = device.depth_mm + 4.0 if device.id == "mac_mini_m4" else min(rack_d - 14.0, max(device.depth_mm + 4.5 + shrink_d, rack_d - 22.0))
        z_lo = floor_t + 6.0
        z_hi = z_lo + (mid_z - floor_t - 12.0)
        rib_y_off = min(cav_d / 2.0 - 11.0, 54.0)
        max_y_bot = cav_d / 2.0 - 0.25 if device.id == "mac_mini_m4" else None
    else:
        cav_d = device.depth_mm + 1.6 if device.id == "hades_canyon" else min(rack_d - 14.0, max(device.depth_mm + 4.5 + shrink_d, rack_d - 22.0))
        z_lo = 8.0 if device.open_bottom_throat else floor_t + 4.0
        z_hi = (rack_h - floor_t) - 6.0
        rib_y_off = min(cav_d / 2.0 - 12.0, 54.0 if rack_d <= 165.0 else rack_d / 2.0 - 24.0)
        max_y_bot = None

    pairs: list[tuple[bd.Solid, bd.Solid]] = []
    y_rear_under = rib_y_off + 4.0
    y_front_under = -rib_y_off + 4.0

    if rib_l > 0.2:
        for y_u, m_bot in ((y_rear_under, max_y_bot), (y_front_under, None)):
            p = _make_local_wall_comb_fin_pair(
                blade, -in_w / 2.0, rib_l, True, y_u, [(z_lo, z_hi)], max_y_bot=m_bot
            )
            if p:
                pairs.append(p)

    if rib_r > 0.2:
        if device.pip_power_trigger:
            pwr_z = device.power_button_local_coords_mm[2] if device.power_button_local_coords_mm else 21.12
            z_ranges_r = [(z_lo, pwr_z - 6.9), (pwr_z + 6.9, z_hi)]
        else:
            z_ranges_r = [(z_lo, z_hi)]

        for y_u, zr, m_bot in ((y_rear_under, z_ranges_r, max_y_bot), (y_front_under, [(z_lo, z_hi)], None)):
            p = _make_local_wall_comb_fin_pair(
                blade, in_w / 2.0, rib_r, False, y_u, zr, max_y_bot=m_bot
            )
            if p:
                pairs.append(p)

    if device.open_bottom_throat:
        throat_d = min(device.depth_mm + 2.5, rack_d - 2.0 * tol.top_stud_edge_inset - 6.95)
        arch_pair = _make_local_wall_arch_fin_pair(
            blade, -in_w / 2.0, in_w / 2.0, -throat_d / 2.0, z_lo=0.3, z_hi=floor_t - 0.3, pitch_z=3.0
        )
        if arch_pair:
            pairs.append(arch_pair)

    if not pairs:
        return None

    return (
        bd.Compound(children=[p[0] for p in pairs]),
        bd.Compound(children=[p[1] for p in pairs]),
    )
