"""
Parametric Modular Legged Updraft Plinth Generator for CHIMNEY-BLADE.
Builds 1-bay, 2-bay, or multi-bay legged plinths matching any ordered list of blades,
automatically placing 4x Top LEGO Studs directly beneath each blade's footprint and
optionally embedding a hot-swap 120x120x25mm Noctua NF-A12x25 updraft fan drawer.
"""
from __future__ import annotations

import build123d as bd

from vertical_blades.config import DeviceSpec, PrintTolerances, RackConfig
from vertical_blades.connectors import (
    apply_plinth_interlocks,
    blade_top_stud_x_offsets,
    make_legged_plinth_hull,
)
from vertical_blades.lattice import make_honeycomb_cutter, make_side_wall_honeycomb


def compute_blade_x_centers(
    blades: list[DeviceSpec], tol: PrintTolerances
) -> tuple[float, list[float]]:
    """Returns (total_width, [center_x_per_blade]) centered around X=0."""
    widths = [b.resolved_blade_dimensions(tol)[0] for b in blades]
    total_w = round(sum(widths), 4)
    centers: list[float] = []
    cur = -total_w / 2.0
    for bw in widths:
        centers.append(round(cur + bw / 2.0, 4))
        cur += bw
    return total_w, centers


def build_plinth(
    blades: list[DeviceSpec],
    tol: PrintTolerances | None = None,
    rack_cfg: RackConfig | None = None,
    rack_depth_override: float | None = None,
    include_fan_drawer: bool | None = None,
    fan_count: int | None = None,
    has_left_female: bool = False,
    has_right_male: bool = True,
) -> bd.Solid:
    """
    Builds a modular legged plinth Solid supporting arbitrary `blades` in side-by-side order.
    Supports `fan_count = 0` (passive updraft), `1` (single 120mm fan drawer), or `K >= 2`
    evenly spaced 120mm fan drawers when `total_w >= K * (fan_size_mm + 8.0)`.
    """
    if not blades:
        raise ValueError("build_plinth requires at least 1 DeviceSpec")

    tol = tol or PrintTolerances()
    rack_cfg = rack_cfg or RackConfig()

    total_w, blade_xs = compute_blade_x_centers(blades, tol)
    rack_d = max(b.resolved_rack_depth(tol, rack_depth_override) for b in blades)
    leg_h = rack_cfg.leg_height_mm
    plinth_h = rack_cfg.plinth_height_mm
    fan_sz = rack_cfg.fan_size_mm
    fan_thk = rack_cfg.fan_thickness_mm
    min_fan_span = fan_sz + 8.0
    max_possible_fans = int(total_w // min_fan_span) if total_w >= min_fan_span else 0

    if fan_count is not None:
        if fan_count < 0:
            raise ValueError(f"fan_count must be >= 0, got {fan_count}")
        if fan_count > max_possible_fans:
            raise ValueError(
                f"Plinth width {total_w:.2f} mm fits at most {max_possible_fans}x {fan_sz:.0f}mm fans "
                f"(requested {fan_count})"
            )
        n_fans = int(fan_count)
    elif include_fan_drawer is not None:
        if include_fan_drawer and max_possible_fans < 1:
            raise ValueError(
                f"Plinth width {total_w:.2f} mm < {min_fan_span:.1f} mm needed for a {fan_sz:.0f}mm fan"
            )
        n_fans = max(1, max_possible_fans) if include_fan_drawer else 0
    else:
        n_fans = max_possible_fans

    # Top LEGO stud X positions aligned directly to every mounted blade's footprint
    top_stud_xs: list[float] = []
    for bx, b in zip(blade_xs, blades):
        bw = b.resolved_blade_dimensions(tol)[0]
        for dx in blade_top_stud_x_offsets(bw):
            top_stud_xs.append(round(bx + dx, 4))

    leg_x_w = 20.0 if total_w >= 80.0 else max(7.5, min(14.0, total_w * 0.23))
    body = make_legged_plinth_hull(
        width=total_w,
        rack_depth=rack_d,
        rack_cfg=rack_cfg,
        tol=tol,
        leg_x_width=leg_x_w,
        top_stud_x_positions=top_stud_xs,
    )

    slot_h = fan_thk + 0.8  # 25.8 mm

    if n_fans >= 1:
        if n_fans == 1:
            fan_x_centers = [0.0]
        else:
            step = total_w / n_fans
            fan_x_centers = [round(-total_w / 2.0 + step * (i + 0.5), 4) for i in range(n_fans)]

        slot_w = fan_sz + 1.6  # 121.6 mm
        slot_y_max = fan_sz / 2.0 + 1.0  # +61.0 mm
        slot_len = (rack_d / 2.0) + slot_y_max + 5.0
        hp = rack_cfg.fan_hole_spacing_mm / 2.0

        side_hex = bd.Pos(0, 0, leg_h + 21.5) * make_side_wall_honeycomb(
            y_depth_span=rack_d - 22.0,
            z_height_span=21.0,
            x_cut_depth=total_w + 10.0,
            pitch=11.0,
            cell_radius=4.6,
        )
        upper_plenum = bd.Pos(0, 0, leg_h + 28.8) * bd.Box(
            total_w - 10.0,
            rack_d - 18.0,
            12.0,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        body = body - side_hex - upper_plenum

        for fx in fan_x_centers:
            fan_drawer = bd.Pos(fx, -rack_d / 2.0 - 4.0, leg_h + 3.0) * bd.Box(
                slot_w,
                slot_len,
                slot_h,
                align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN),
            )
            rear_arch = bd.Pos(fx, rack_d / 2.0, leg_h + 3.5) * bd.Box(
                slot_w - 6.0,
                max(40.0, rack_d / 2.0 - fan_sz / 2.0 + 16.0),
                slot_h - 1.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            bottom_bore = bd.Pos(fx, 0, leg_h + 1.5) * bd.Cylinder(
                radius=57.0,
                height=10.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
            )
            bottom_hex = bd.Pos(fx, 0, leg_h + 1.5) * make_honeycomb_cutter(
                width=116.0,
                height=116.0,
                depth=10.0,
                pitch=13.5,
                cell_radius=5.8,
            )
            bottom_intake = bottom_bore & bottom_hex
            body = body - fan_drawer - rear_arch - bottom_intake

            # 4x 105x105 mm Noctua mounting bores per fan
            for dx in (-hp, hp):
                for dy in (-hp, hp):
                    fh = bd.Pos(fx + dx, dy, plinth_h / 2.0) * bd.Cylinder(
                        radius=rack_cfg.fan_hole_dia_mm / 2.0,
                        height=plinth_h + 10.0,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
                    )
                    body = body - fh

        # Internal boundary support pads between adjacent blades
        if len(blades) >= 2:
            cur_x = -total_w / 2.0
            for b in blades[:-1]:
                cur_x += b.resolved_blade_dimensions(tol)[0]
                for y_pos in (-rack_d / 2.0 + 12.0, rack_d / 2.0 - 12.0):
                    pad = bd.Pos(cur_x, y_pos, leg_h + 28.8) * bd.Box(
                        10.0,
                        22.0,
                        9.2,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                    body = body + pad
    else:
        # Passive updraft / cable expansion plinth (0 fans)
        tunnel = bd.Pos(0, 0, leg_h + 3.0) * bd.Box(
            max(10.0, total_w - 8.0),
            rack_d + 10.0,
            slot_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        side_hex = bd.Pos(0, 0, leg_h + 21.5) * make_side_wall_honeycomb(
            y_depth_span=rack_d - 22.0,
            z_height_span=21.0,
            x_cut_depth=total_w + 10.0,
            pitch=11.0,
            cell_radius=4.6,
        )
        top_hex = bd.Pos(0, 0, plinth_h - 4.0) * make_honeycomb_cutter(
            width=max(8.0, total_w - 8.0),
            height=rack_d - 36.0,
            depth=16.0,
            pitch=11.5,
            cell_radius=4.8,
        )
        bot_hex = bd.Pos(0, 0, leg_h + 2.0) * make_honeycomb_cutter(
            width=max(8.0, total_w - 8.0),
            height=rack_d - 58.0,
            depth=12.0,
            pitch=11.5,
            cell_radius=4.8,
        )
        body = body - tunnel - side_hex - top_hex - bot_hex

    # Seating ledges inside plinth for any open-bottom-throat blade (e.g. Hades Canyon / UniFi Flex)
    for bx, b in zip(blade_xs, blades):
        if b.open_bottom_throat:
            bw = b.resolved_blade_dimensions(tol)[0]
            ledge_y = min(rack_d / 2.0 - 16.0, b.depth_mm / 2.0 - 8.0)
            for y_pos in (-ledge_y, ledge_y):
                ledge = bd.Pos(bx, y_pos, leg_h + 28.8) * bd.Box(
                    max(12.0, bw - 8.0),
                    8.0,
                    1.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
                body = body + ledge

    body = apply_plinth_interlocks(
        body,
        width=total_w,
        rack_depth=rack_d,
        rack_cfg=rack_cfg,
        tol=tol,
        has_left_female=has_left_female,
        has_right_male=has_right_male,
    )

    body.label = "plinth_" + "_".join(b.id for b in blades)
    body.color = "#6E7681"
    return body
