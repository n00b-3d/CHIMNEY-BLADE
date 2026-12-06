"""
Module CAL-02: PETG Shrinkage, Anti-Ovalization & Breakaway Fin Calibration Coupon.
Prints in ~50 min with zero slicer supports and verifies:
1. 3x Side-to-Side Anti-Ovalized Teardrop Sockets (Tight 9.75 / Nominal 9.93 / Loose 10.10 mm)
2. 3x Plinth-to-Blade Anti-Ovalized Foot Sockets (Tight 6.55 / Nominal 6.73 / Loose 6.90 mm)
3. Detachable Mating Key Bar with D-Flat Horizontal Stud (9.6 mm) + Vertical Stud (6.4 mm)
4. 1:1 Retracted Mac mini M4/M5/M6 V2 Compliant Power Trigger Test Stage
5. 60.0 x 35.0 x 28.0 mm Shrinkage & Caliper Verification Block + Bridge/Stringing Matrix
"""
from __future__ import annotations

import build123d as bd

from vertical_blades.config import PrintTolerances
from vertical_blades.connectors import (
    make_horizontal_slotted_stud,
    make_teardrop_cylinder,
)


def build_calibration_coupon(tol: PrintTolerances | None = None) -> bd.Compound:
    tol = tol or PrintTolerances()

    w, d, h = 60.0, 35.0, 28.0
    wall_t = tol.wall_thickness
    floor_t = tol.floor_thickness

    # 1. Left Calibration Box (X: -30.0 to +2.0 mm)
    left_box = bd.Pos(-w / 2.0, 0, 0) * bd.Box(
        32.0, d, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)
    )
    left_z_edges = [e for e in left_box.edges().filter_by(bd.Axis.Z) if e.center().X < -29.0]
    left_box = bd.chamfer(left_z_edges, length=2.0)

    left_cav = bd.Pos(-w / 2.0 + wall_t, 0, floor_t) * bd.Box(
        32.0 - 2.0 * wall_t,
        d - 2.0 * floor_t,
        h + 2.0,
        align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN),
    )
    body = left_box - left_cav

    # 2. Right Open-Stage Frame
    right_base = bd.Pos(2.0, 0, 0) * bd.Box(
        28.0, 20.0, floor_t, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)
    )
    paddle_win = bd.Pos(3.2, 0, -1.0) * bd.Box(
        21.8, 12.6, floor_t + 2.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)
    )
    right_base = right_base - paddle_win
    right_wall = bd.Pos(w / 2.0, 0, 0) * bd.Box(
        wall_t, 20.0, h, align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.MIN)
    )
    body = body + right_base + right_wall

    # 3. Side-to-Side Teardrop Anti-Stud Sockets in Left Wall (X=-30.0, crown +Z_print)
    side_specs = [
        (-10.8, tol.side_socket_id - 0.18, 1),
        (0.0, tol.side_socket_id, 2),
        (10.8, tol.side_socket_id + 0.17, 3),
    ]
    for y_pos, sock_d, n_notches in side_specs:
        sock = bd.Pos(-w / 2.0 - 0.1, y_pos, 16.5) * make_teardrop_cylinder(
            diameter=sock_d,
            length=tol.side_stud_len + 0.35,
            crown_relief=tol.horizontal_crown_relief_mm,
            crown_dir="+Z",
        )
        body = body - sock
        for i in range(n_notches):
            ny = y_pos + (i - (n_notches - 1) / 2.0) * 1.8
            notch = bd.Pos(-w / 2.0 + wall_t / 2.0, ny, h + 0.1) * bd.Box(
                wall_t + 0.4, 0.9, 1.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)
            )
            body = body - notch

    # 4. Plinth-to-Blade Teardrop Foot Sockets in Front Wall (Y=-17.5, crown +Z_print)
    top_specs = [
        (-22.5, tol.top_socket_id - 0.18, 1),
        (-14.0, tol.top_socket_id, 2),
        (-5.5, tol.top_socket_id + 0.17, 3),
    ]
    for x_pos, sock_d, n_notches in top_specs:
        sock_z = make_teardrop_cylinder(
            diameter=sock_d,
            length=tol.top_stud_h + 0.4,
            crown_relief=tol.horizontal_crown_relief_mm,
            crown_dir="+Y",
        )
        sock = bd.Pos(x_pos, -d / 2.0 - 0.1, 16.5) * (bd.Rotation(-90, 0, 0) * sock_z)
        body = body - sock
        for i in range(n_notches):
            nx = x_pos + (i - (n_notches - 1) / 2.0) * 1.5
            notch = bd.Pos(nx, -d / 2.0 + floor_t / 2.0, h + 0.1) * bd.Box(
                0.8, floor_t + 0.4, 1.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)
            )
            body = body - notch

    # 5. Rear Hex Lattice & Floor Hex Check
    for hx, hz in ((-20.0, 10.5), (-8.5, 10.5), (-14.25, 19.8)):
        with bd.BuildPart() as hex_bp:
            with bd.BuildSketch(bd.Plane.XZ.offset(-d / 2.0 - 1.0)):
                with bd.Locations((hx, hz)):
                    bd.RegularPolygon(radius=4.8, side_count=6, rotation=30)
            bd.extrude(amount=floor_t + 2.0)
        body = body - hex_bp.part

    with bd.BuildPart() as fhex_bp:
        with bd.BuildSketch(bd.Plane.XY.offset(-0.5)):
            with bd.Locations((-14.0, 0.0)):
                bd.RegularPolygon(radius=4.2, side_count=6)
        bd.extrude(amount=floor_t + 1.0)
    body = body - fhex_bp.part

    # 6. Stringing Cones + 13mm Bridge Torture Matrix
    for cx in (-20.5, -7.5):
        body = body + (
            bd.Pos(cx, -6.8, floor_t)
            * bd.Cone(
                bottom_radius=2.8,
                top_radius=0.5,
                height=h - floor_t,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
        body = body + (
            bd.Pos(cx, 6.8, floor_t)
            * bd.Cylinder(
                radius=1.9,
                height=h - floor_t,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
    body = body + (
        bd.Pos(-14.0, 6.8, h)
        * bd.Box(16.8, 2.6, 1.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    )

    # 7. Compliant Leaf-Spring Trigger Test Stage
    wall_x = w / 2.0 - wall_t
    trig_y_span = 9.0
    spine_pts = [
        (15.8, 0.0), (21.5, 0.0), (21.5, 3.5), (20.4, 3.5),
        (20.4, 27.5), (17.4, 27.5), (10.0, 26.8), (10.0, 23.4),
        (17.4, 16.0), (17.4, 3.5), (15.8, 3.5),
    ]
    with bd.BuildPart() as trig_bp:
        with bd.BuildSketch(bd.Plane.XZ.offset(-trig_y_span / 2.0)):
            bd.Polygon(*spine_pts, align=None)
            bd.Polygon((wall_x + 1.0, 0.4), (wall_x + 1.0, 2.6), (19.6, 10.2), (19.6, 8.0), align=None)
            bd.Polygon((wall_x + 1.0, 11.4), (wall_x + 1.0, 13.6), (19.6, 21.2), (19.6, 19.0), align=None)
        bd.extrude(amount=trig_y_span)

    target_stop = bd.Pos(2.0, 0.0, 25.1) * bd.Box(
        6.2, trig_y_span, 5.5, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.CENTER)
    )
    body = body + trig_bp.part + target_stop
    body.label = "cal02_main_block"
    body.color = "#BCC2CC"

    # 8. Mating Key Bar with D-Flat Horizontal Stud + Vertical Top Stud
    bar_w, bar_d, bar_h = 34.0, 12.5, 11.0
    bar = bd.Box(bar_w, bar_d, bar_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    h_stud = bd.Pos(bar_w / 2.0, 0.0, bar_h / 2.0) * make_horizontal_slotted_stud(
        od=tol.side_stud_od,
        id_hole=tol.side_stud_id,
        length=tol.side_stud_len,
        slot_w=tol.side_slot_w,
        dflat_relief=tol.horizontal_stud_flat_mm,
        lead_in_chamfer=tol.stud_lead_in_chamfer_mm,
        flat_axis="Z",
    )
    t_outer = bd.Cylinder(radius=tol.top_stud_od / 2.0, height=tol.top_stud_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    t_inner = bd.Cylinder(radius=tol.top_stud_id / 2.0, height=tol.top_stud_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    t_slot = bd.Box(1.4, tol.top_stud_od + 2.0, tol.top_stud_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    t_stud = bd.Pos(-8.5, 0.0, bar_h) * ((t_outer - t_inner) - t_slot)

    key_bar = bd.Pos(-5.0, -27.5, 0.0) * (bar + h_stud + t_stud)
    key_bar.label = "cal02_mating_key_bar"
    key_bar.color = "#6E7681"

    comp = bd.Compound(children=[body, key_bar])
    comp.label = "cal02_petg_calibration_coupon"
    return comp
