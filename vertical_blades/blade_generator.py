"""
Parametric Vertical Blade Generator for CHIMNEY-BLADE.
Generates any hardware module from `DeviceSpec` with:
- Full-height, full-width rear insertion doorway (prevents slide-in obstruction bugs)
- Asymmetric front bezel retention window with 45-deg self-supporting arch tapers
- High-porosity hexagonal honeycomb side, floor, mid-shelf, and chimney roof grilles
- Asymmetric intake/exhaust cooling plenums + aerodynamic guide ribs
- Optional Print-in-Place Mac Mini M4/M5/M6 V2 retracted power button trigger
- Anti-ovalized LEGO-style snap-clutch side interlocks and bottom plinth sockets
"""
from __future__ import annotations

import math
import build123d as bd

from vertical_blades.config import DeviceSpec, PrintTolerances, RackConfig
from vertical_blades.connectors import (
    apply_blade_side_interlocks,
    make_base_blade_hull,
    make_front_arch_taper,
)
from vertical_blades.lattice import make_honeycomb_cutter, make_side_wall_honeycomb


def make_mac_pip_power_trigger(
    in_w: float,
    pwr_btn_z: float = 21.12,
) -> bd.Solid:
    """
    Forward-Strap Class-1 Compliant Pinch-Seesaw Mac Mini Power Button Trigger (V2).
    - Plunger rests at X=+24.20 mm (+1.60 mm clear of 100 mm circular foot max X=+22.60 mm).
    - Pinching rear paddle (+X toward right wall at Y=+79.0) pivots rigid arm around
      forward hinge strap (anchored at Y=+56.5), driving plunger -X onto the power button.
    - 100% self-supporting Rear-Face-Down (+Y at Z_print=0, max overhang 45 deg).
    """
    z_c = pwr_btn_z
    trig_h = 6.0
    wall_x = in_w / 2.0

    lever_pts = [
        (24.80, 79.00),
        (26.80, 79.00),
        (26.80, 69.50),
        (28.80, 67.50),
        (28.80, 41.60),
        (24.20, 41.60),
        (24.20, 45.00),
        (26.80, 47.60),
        (26.80, 65.50),
        (24.80, 67.50),
    ]

    x0, y0 = 27.80, 67.50
    x1, y1 = wall_x + 1.20, 56.50
    dx, dy = x1 - x0, y1 - y0
    seg_len = math.hypot(dx, dy)
    nx, ny = (-dy / seg_len) * 0.45, (dx / seg_len) * 0.45
    strap_pts = [
        (x0 - nx, y0 - ny),
        (x1 - nx, y1 - ny),
        (x1 + nx, y1 + ny),
        (x0 + nx, y0 + ny),
    ]

    with bd.BuildPart() as trig_bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z_c - trig_h / 2.0)):
            bd.Polygon(*lever_pts, align=None)
            bd.Polygon(*strap_pts, align=None)
        bd.extrude(amount=trig_h)

    return trig_bp.part


def compute_device_slot_center_x(
    device: DeviceSpec, tol: PrintTolerances
) -> tuple[float, float]:
    """
    Returns (slot_center_x, clear_slot_width) in local blade coordinates.
    """
    _, in_w, rib_l, rib_r = device.resolved_blade_dimensions(tol)
    x_left_lim = -in_w / 2.0 + rib_l
    x_right_lim = in_w / 2.0 - rib_r
    return 0.5 * (x_left_lim + x_right_lim), (x_right_lim - x_left_lim)


def build_blade(
    device: DeviceSpec,
    tol: PrintTolerances | None = None,
    rack_cfg: RackConfig | None = None,
    rack_depth_override: float | None = None,
    has_left_female: bool | None = None,
    has_right_male: bool | None = None,
) -> bd.Solid:
    """Builds a parametric vertical blade Solid for `device` in upright rack coordinates."""
    tol = tol or PrintTolerances()
    rack_cfg = rack_cfg or RackConfig()

    w, in_w, rib_l, rib_r = device.resolved_blade_dimensions(tol)
    rack_d = device.resolved_rack_depth(tol, rack_depth_override)
    rack_h = rack_cfg.rack_height_mm
    floor_t = tol.floor_thickness
    deck_t = tol.deck_thickness

    # Resolve side interlock flags
    if has_left_female is None or has_right_male is None:
        if device.side_interlocks == "none":
            auto_l, auto_r = False, False
        elif device.side_interlocks == "left_only":
            auto_l, auto_r = True, False
        elif device.side_interlocks == "right_only":
            auto_l, auto_r = False, True
        else:
            auto_l, auto_r = True, True
        if has_left_female is None:
            has_left_female = auto_l
        if has_right_male is None:
            has_right_male = auto_r

    # Protect bottom sockets on open-bottom-throat blades (throat edge at Y=+/-71.12 mm)
    crown_override = 0.08 if device.open_bottom_throat else None
    body = make_base_blade_hull(
        width=w,
        rack_depth=rack_d,
        rack_height=rack_h,
        tol=tol,
        crown_relief_override=crown_override,
    )

    # Mid-shelf datum (customizable for Dual RPi5 etc.)
    if device.upper_deck.enabled:
        if device.upper_deck.mid_shelf_z_mm is not None:
            mid_z = float(device.upper_deck.mid_shelf_z_mm)
        elif device.id == "mac_mini_m4":
            mid_z = rack_cfg.mid_shelf_z_mm
        else:
            min_lower_h = device.height_mm + 6.0
            mid_z = max(rack_cfg.mid_shelf_z_mm, floor_t + min_lower_h)
            mid_z = min(mid_z, rack_h - floor_t - deck_t - 40.0)
    else:
        mid_z = rack_cfg.mid_shelf_z_mm

    # Cavity depth (front-to-back)
    shrink_d = device.depth_mm * (tol.shrinkage_comp_pct / 100.0)
    if device.id == "mac_mini_m4":
        cav_d = device.depth_mm + 4.0  # 131.0 mm
    elif device.id == "hades_canyon":
        cav_d = device.depth_mm + 1.6  # 143.6 mm
    elif device.id == "netgear_gs308":
        cav_d = rack_d - 16.0          # 142.0 mm
    else:
        cav_d = min(rack_d - 14.0, max(device.depth_mm + 4.5 + shrink_d, rack_d - 22.0))

    # Build internal cavities + front/rear I/O & insertion doorways
    slot_cx, clear_slot_w = compute_device_slot_center_x(device, tol)
    half_win_d = rack_d / 2.0 + 5.0
    cav_z_max = rack_h - floor_t + device.roof_recess_mm

    if device.upper_deck.enabled:
        # Lower device bay + Upper expansion deck
        lower_cav_h = mid_z - floor_t
        lower_cavity = bd.Pos(0, 0, floor_t) * bd.Box(
            in_w,
            cav_d,
            lower_cav_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )

        # Front retention window keeps 5 mm top & bottom lips + >= 2 mm side bezel lips
        front_win_w = min(in_w - 4.0, max(16.0, clear_slot_w - 4.0))
        front_win_h = max(20.0, lower_cav_h - 10.0)
        front_io_win = bd.Pos(slot_cx if front_win_w < in_w - 4.5 else 0.0, -half_win_d / 2.0, floor_t + 5.0) * bd.Box(
            front_win_w,
            half_win_d,
            front_win_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )

        # FULL-HEIGHT, FULL-CLEAR-WIDTH rear insertion doorway (eliminates Mac V1 insertion bug!)
        rear_win_w = in_w - 4.0 if device.id == "mac_mini_m4" else max(in_w - 4.0, clear_slot_w)
        rear_win_cx = 0.0 if rear_win_w <= in_w - 3.9 else slot_cx
        rear_io_win = bd.Pos(rear_win_cx, half_win_d / 2.0, floor_t) * bd.Box(
            rear_win_w,
            half_win_d,
            lower_cav_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )

        # Front 45-deg arch taper
        arch_d = max(0.0, (rack_d - cav_d) / 2.0 - 2.0)
        front_arch_lower = (
            bd.Pos(0, -cav_d / 2.0, 0)
            * make_front_arch_taper(in_w, arch_d, floor_t, mid_z)
            if arch_d >= 1.5
            else None
        )

        # Side honeycombs for lower bay
        hex_lower_center_z = floor_t + lower_cav_h / 2.0
        if device.id == "mac_mini_m4":
            hex_lower_inner = bd.Pos(w / 4.0 + 2.5, 0.0, hex_lower_center_z) * make_side_wall_honeycomb(
                y_depth_span=cav_d - 6.0,
                z_height_span=lower_cav_h - 10.0,
                x_cut_depth=w / 2.0 + 5.0,
                pitch=14.0,
                cell_radius=6.0,
            )
            pwr_z = device.power_button_local_coords_mm[2] if device.power_button_local_coords_mm else 21.12
            hinge_anchor_boss = bd.Pos(w / 2.0, 56.5, pwr_z) * bd.Box(12.0, 12.0, 12.0)
            hex_lower_inner = hex_lower_inner - hinge_anchor_boss
            hex_lower_outer = bd.Pos(-(w / 4.0 + 2.5), 0.0, hex_lower_center_z + 12.5) * make_side_wall_honeycomb(
                y_depth_span=cav_d - 6.0,
                z_height_span=max(24.0, lower_cav_h - 35.0),
                x_cut_depth=w / 2.0 + 5.0,
                pitch=14.0,
                cell_radius=6.0,
            )
            hex_lower = hex_lower_inner + hex_lower_outer
        else:
            hex_lower = bd.Pos(0, 0, hex_lower_center_z) * make_side_wall_honeycomb(
                y_depth_span=min(cav_d - 8.0, rack_d - 30.0),
                z_height_span=max(24.0, lower_cav_h - 12.0),
                x_cut_depth=w + 10.0,
                pitch=14.0,
                cell_radius=6.0,
            )

        # Floor honeycomb + Mac right plenum updraft slot
        hex_floor = bd.Pos(0, 0, floor_t / 2.0) * make_honeycomb_cutter(
            width=max(12.0, in_w - 4.0),
            height=cav_d - 12.0,
            depth=floor_t * 3.0,
            pitch=13.5,
            cell_radius=5.8,
        )

        # Upper expansion deck
        upper_z_min = mid_z + deck_t
        upper_z_max = rack_h - floor_t
        upper_h = upper_z_max - upper_z_min
        upper_d = cav_d
        upper_cavity = bd.Pos(0, 0, upper_z_min) * bd.Box(
            in_w,
            upper_d,
            upper_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        upper_front_w = min(in_w - 4.0, max(16.0, clear_slot_w - 3.0))
        upper_front_io = bd.Pos(0, -half_win_d / 2.0, upper_z_min + 5.0) * bd.Box(
            upper_front_w,
            half_win_d,
            max(16.0, upper_h - 10.0),
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        upper_rear_io = bd.Pos(0, half_win_d / 2.0, upper_z_min) * bd.Box(
            max(in_w - 4.0, clear_slot_w),
            half_win_d,
            upper_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        front_arch_upper = (
            bd.Pos(0, -upper_d / 2.0, 0)
            * make_front_arch_taper(in_w, arch_d, upper_z_min, upper_z_max)
            if arch_d >= 1.5
            else None
        )
        hex_upper = bd.Pos(0, 0, upper_z_min + upper_h / 2.0) * make_side_wall_honeycomb(
            y_depth_span=min(upper_d - 6.0, rack_d - 30.0),
            z_height_span=max(18.0, upper_h - 10.0),
            x_cut_depth=w + 10.0,
            pitch=13.5,
            cell_radius=5.8,
        )
        hex_mid_shelf = bd.Pos(0, 0, mid_z + deck_t / 2.0) * make_honeycomb_cutter(
            width=max(12.0, in_w - 4.0),
            height=cav_d - 12.0,
            depth=12.0,
            pitch=13.5,
            cell_radius=5.8,
        )
        if device.upper_deck.exhaust_shield:
            nvme_exh_shield = bd.Pos(
                in_w / 2.0 - 12.0, cav_d / 4.0, mid_z + deck_t / 2.0
            ) * bd.Box(26.0, cav_d / 2.0, 16.0)
            hex_mid_shelf = hex_mid_shelf - nvme_exh_shield

        hex_top_roof = bd.Pos(0, 0, rack_h - floor_t / 2.0) * make_honeycomb_cutter(
            width=max(12.0, in_w - 4.0),
            height=cav_d - 12.0,
            depth=floor_t * 3.0,
            pitch=13.5,
            cell_radius=5.8,
        )

        body = (
            body
            - lower_cavity
            - front_io_win
            - rear_io_win
            - hex_lower
            - hex_floor
            - upper_cavity
            - upper_front_io
            - upper_rear_io
            - hex_upper
            - hex_mid_shelf
            - hex_top_roof
        )
        if front_arch_lower is not None:
            body = body - front_arch_lower
        if front_arch_upper is not None:
            body = body - front_arch_upper

        if device.id == "mac_mini_m4":
            plenum_updraft_slot = bd.Pos(
                in_w / 2.0 - rib_r / 2.0, 0, floor_t / 2.0
            ) * bd.Box(
                rib_r + 2.0,
                cav_d - 18.0,
                floor_t * 3.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
            )
            body = body - plenum_updraft_slot
            slot_edge_x = in_w / 2.0 - rib_r - 1.0
            slot_divider_wall = bd.Pos(slot_edge_x, 0, 0) * bd.Box(
                2.0,
                cav_d - 12.0,
                floor_t,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            body = body + slot_divider_wall

        # Lower bay internal aerodynamic standoff guide ribs
        if rib_l > 0.2 or rib_r > 0.2:
            rib_d = 8.0
            rib_h = lower_cav_h - 12.0
            rib_y_off = min(cav_d / 2.0 - 11.0, 54.0)
            pwr_z = device.power_button_local_coords_mm[2] if device.power_button_local_coords_mm else 21.12
            for y_pos in (-rib_y_off, rib_y_off):
                if rib_l > 0.2:
                    left_rib = bd.Pos(
                        -in_w / 2.0 + rib_l / 2.0, y_pos, floor_t + 6.0
                    ) * bd.Box(
                        rib_l,
                        rib_d,
                        rib_h,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                    body = body + left_rib
                if rib_r > 0.2:
                    right_rib = bd.Pos(
                        in_w / 2.0 - rib_r / 2.0, y_pos, floor_t + 6.0
                    ) * bd.Box(
                        rib_r,
                        rib_d,
                        rib_h,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                    if device.pip_power_trigger and y_pos > 0:
                        trig_clear = bd.Pos(
                            in_w / 2.0 - rib_r / 2.0, y_pos, pwr_z
                        ) * bd.Box(
                            rib_r + 2.0,
                            rib_d + 4.0,
                            13.0,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
                        )
                        right_rib = right_rib - trig_clear
                    body = body + right_rib

        if device.pip_power_trigger:
            pwr_z = device.power_button_local_coords_mm[2] if device.power_button_local_coords_mm else 21.12
            body = body + make_mac_pip_power_trigger(in_w, pwr_btn_z=pwr_z)

    else:
        # Full-height single-bay blade (Hades Canyon, Switch, Lenovo Tiny, MS-01, CalDigit TS4, UniFi Flex)
        cav_z_min = floor_t
        cavity_upper = bd.Pos(0, 0, cav_z_min) * bd.Box(
            in_w,
            cav_d,
            cav_z_max - cav_z_min,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        body = body - cavity_upper

        if device.open_bottom_throat:
            # Keep bottom throat narrow enough in Y to protect +/-top_stud_y LEGO sockets
            throat_d = min(device.depth_mm + 2.5 + shrink_d, rack_d - 2.0 * tol.top_stud_edge_inset - 6.95)
            throat_lower = bd.Pos(0, 0, -2.0) * bd.Box(
                in_w,
                throat_d,
                floor_t + 2.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            body = body - throat_lower

        # Front window (with retention lips) & FULL-WIDTH/FULL-HEIGHT rear insertion doorway
        if device.open_bottom_throat:
            # Bottom-load devices (Hades Canyon / UniFi Flex) can keep split upper/lower I/O windows
            io_win_w = max(14.0, in_w - 4.0)
            lower_win_h = mid_z - 12.0
            lower_win = bd.Pos(0, 0, 9.5) * bd.Box(
                io_win_w,
                rack_d + 10.0,
                lower_win_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            upper_z_min = mid_z + deck_t
            upper_h = (rack_h - floor_t) - upper_z_min
            upper_win = bd.Pos(0, 0, upper_z_min + 5.0) * bd.Box(
                io_win_w,
                rack_d + 10.0,
                max(16.0, upper_h - 10.0),
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            body = body - lower_win - upper_win
        else:
            # Rear-slide full-height devices: front retention bezel + FULL rear insertion doorway!
            front_win_w = min(in_w - 3.0, max(16.0, clear_slot_w - 3.0))
            front_win_h = min(rack_h - 2.0 * floor_t - 10.0, max(device.height_mm - 6.0, 120.0))
            front_win = bd.Pos(slot_cx if front_win_w < in_w - 3.5 else 0.0, -half_win_d / 2.0, floor_t + 5.0) * bd.Box(
                front_win_w,
                half_win_d,
                front_win_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

            # Full rear insertion doorway clears device height + 6 mm and clear_slot_w (or full in_w)!
            rear_win_w = max(in_w - 2.0, clear_slot_w) if rib_l == 0.0 and rib_r == 0.0 else max(in_w - 4.0, clear_slot_w)
            rear_win_w = min(rear_win_w, in_w)
            rear_win_h = min(rack_h - 2.0 * floor_t, max(device.height_mm + 6.0, rack_h - 2.0 * floor_t - 4.0))
            rear_win_cx = 0.0 if rear_win_w >= in_w - 0.5 else slot_cx
            rear_win = bd.Pos(rear_win_cx, half_win_d / 2.0, floor_t) * bd.Box(
                rear_win_w,
                half_win_d,
                rear_win_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            body = body - front_win - rear_win

        # Side honeycomb lattices (lower & upper tiers)
        lower_cav_h = mid_z - floor_t
        y_hex_span = min(cav_d - 14.0, rack_d - 32.0)
        hex_lower = bd.Pos(0, 0, floor_t + lower_cav_h / 2.0) * make_side_wall_honeycomb(
            y_depth_span=y_hex_span,
            z_height_span=max(24.0, lower_cav_h - 10.0),
            x_cut_depth=w + 10.0,
            pitch=14.0,
            cell_radius=6.0,
        )
        upper_z_min = mid_z + deck_t
        upper_h = (rack_h - floor_t) - upper_z_min
        hex_upper = bd.Pos(0, 0, upper_z_min + upper_h / 2.0) * make_side_wall_honeycomb(
            y_depth_span=y_hex_span,
            z_height_span=max(18.0, upper_h - 10.0),
            x_cut_depth=w + 10.0,
            pitch=13.5,
            cell_radius=5.8,
        )
        body = body - hex_lower - hex_upper

        # Floor honeycomb (only if closed bottom floor)
        if not device.open_bottom_throat:
            hex_floor = bd.Pos(0, 0, floor_t / 2.0) * make_honeycomb_cutter(
                width=max(10.0, in_w - 4.0),
                height=max(24.0, cav_d - 16.0),
                depth=floor_t * 3.0,
                pitch=12.5,
                cell_radius=5.2,
            )
            body = body - hex_floor

        # Top roof honeycomb chimney grille
        roof_pitch = 13.5 if in_w >= 40.0 else 12.0
        roof_rad = 5.8 if in_w >= 40.0 else 5.0
        hex_top_roof = bd.Pos(0, 0, rack_h - floor_t / 2.0) * make_honeycomb_cutter(
            width=max(10.0, in_w - 4.0),
            height=max(24.0, cav_d - 14.0),
            depth=floor_t * 3.5,
            pitch=roof_pitch,
            cell_radius=roof_rad,
        )
        body = body - hex_top_roof

        # Front 45-deg arch taper
        arch_d = max(0.0, (rack_d - cav_d) / 2.0 - 1.8)
        if arch_d >= 1.5:
            front_arch = bd.Pos(0, -cav_d / 2.0, 0) * make_front_arch_taper(
                in_w, min(arch_d, 6.2), floor_t, rack_h - floor_t
            )
            body = body - front_arch

        # Internal aerodynamic standoff guide ribs
        if rib_l > 0.2 or rib_r > 0.2:
            rib_d = 8.0
            rib_z0 = 8.0 if device.open_bottom_throat else floor_t + 4.0
            rib_h = (rack_h - floor_t) - rib_z0 - 6.0
            rib_y_off = min(cav_d / 2.0 - 12.0, 54.0 if rack_d <= 165.0 else rack_d / 2.0 - 24.0)
            for y_pos in (-rib_y_off, rib_y_off):
                if rib_l > 0.2:
                    body = body + (
                        bd.Pos(-in_w / 2.0 + rib_l / 2.0, y_pos, rib_z0)
                        * bd.Box(
                            rib_l,
                            rib_d,
                            rib_h,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )
                    )
                if rib_r > 0.2:
                    body = body + (
                        bd.Pos(in_w / 2.0 - rib_r / 2.0, y_pos, rib_z0)
                        * bd.Box(
                            rib_r,
                            rib_d,
                            rib_h,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )
                    )

    # Apply 12-point anti-ovalized side LEGO interlocks
    body = apply_blade_side_interlocks(
        body,
        width=w,
        rack_depth=rack_d,
        rack_height=rack_h,
        mid_shelf_z=rack_cfg.mid_shelf_z_mm,
        tol=tol,
        has_left_female=bool(has_left_female),
        has_right_male=bool(has_right_male),
    )

    body.label = f"blade_{device.id}"
    body.color = "#BCC2CC"
    return body
