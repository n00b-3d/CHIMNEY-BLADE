"""
Shared Parametric Rack Frame, Legged Modular Plinth, and Anti-Ovalized LEGO-Style
Snap-Clutch Locking Connectors for CHIMNEY-BLADE.

Print-orientation awareness:
- Vertical blades print Rear-Face-Down (`Rotation(-90, 0, 0)`):
  Rack (X, Y, Z) -> Print (X, Z, -Y), so Print +Z (sagging overhang roof) is Rack -Y.
- Modular plinths print Upright:
  Rack (X, Y, Z) -> Print (X, Y, Z), so Print +Z (sagging overhang roof) is Rack +Z.

Horizontal sockets incorporate clipped 45-deg teardrop crown relief along +Z_print,
and horizontal slotted snap-studs incorporate +/-Z_print D-flats plus a 45-deg
lead-in taper so PETG layer ovalization never binds snap-clutch assembly.
"""
from __future__ import annotations

import math
import build123d as bd

from vertical_blades.config import PrintTolerances, RackConfig


def blade_top_stud_x_offsets(width: float) -> list[float]:
    dx = round(width * 0.26, 2)
    return [-dx, dx]


def side_stud_y_positions(rack_depth: float) -> list[float]:
    outer_y = rack_depth / 2.0 - 15.0  # +/-64.0 mm at 158.0 mm depth
    return [-outer_y, -22.0, 22.0, outer_y]


def make_teardrop_cylinder(
    diameter: float,
    length: float,
    crown_relief: float,
    crown_dir: str = "-Y",
) -> bd.Solid:
    """
    Creates a cylindrical socket cutter with a clipped 45-deg teardrop crown relief
    pointing along `crown_dir` ('-Y' or '+Z') to counteract horizontal-bore sag.
    The cylinder axis is initially along +Z if crown_dir in ('-Y', '+Y'), or +X if '+Z'.
    """
    r = diameter / 2.0
    if crown_relief <= 1e-4:
        if crown_dir in ("-Y", "+Y"):
            return bd.Cylinder(
                radius=r,
                height=length,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        cyl = bd.Cylinder(
            radius=r,
            height=length,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        return bd.Rotation(0, 90, 0) * cyl

    s = r / math.sqrt(2.0)
    roof_h = min(r + crown_relief, r * math.sqrt(2.0) - 0.05)
    flat_half_w = max(0.05, r * math.sqrt(2.0) - roof_h)

    if crown_dir in ("-Y", "+Y"):
        sgn = -1.0 if crown_dir == "-Y" else 1.0
        cyl = bd.Cylinder(
            radius=r,
            height=length,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        pts = [
            (-s, sgn * s),
            (-flat_half_w, sgn * roof_h),
            (flat_half_w, sgn * roof_h),
            (s, sgn * s),
            (0.0, 0.0),
        ]
        with bd.BuildPart() as bp:
            with bd.BuildSketch(bd.Plane.XY):
                bd.Polygon(*pts, align=None)
            bd.extrude(amount=length)
        return cyl + bp.part

    # Axis along +X, crown pointing toward +Z (for upright-printed plinth sockets)
    cyl = bd.Rotation(0, 90, 0) * bd.Cylinder(
        radius=r,
        height=length,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    pts_yz = [
        (-s, s),
        (-flat_half_w, roof_h),
        (flat_half_w, roof_h),
        (s, s),
        (0.0, 0.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ):
            bd.Polygon(*pts_yz, align=None)
        bd.extrude(amount=length)
    return cyl + bp.part


def make_horizontal_slotted_stud(
    od: float,
    id_hole: float,
    length: float,
    slot_w: float,
    dflat_relief: float,
    lead_in_chamfer: float,
    flat_axis: str = "Y",
) -> bd.Solid:
    """
    Creates a horizontal slotted hollow LEGO snap-stud oriented along +X with:
    - 45-deg tip lead-in taper over `lead_in_chamfer`
    - D-flat shaved off top/bottom in print Z (`flat_axis='Y'` for Rear-Face-Down blades,
      `flat_axis='Z'` for Upright plinths) to prevent PETG layer ovalization binding.
    """
    r_outer = od / 2.0
    r_inner = id_hole / 2.0
    ch = min(lead_in_chamfer, length * 0.35)
    body_len = max(0.4, length - ch)

    cyl_body = bd.Cylinder(
        radius=r_outer,
        height=body_len,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    tip_cone = bd.Cone(
        bottom_radius=r_outer,
        top_radius=max(r_inner + 0.35, r_outer - ch),
        height=ch,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    outer = cyl_body + (bd.Pos(0, 0, body_len) * tip_cone)

    inner = bd.Cylinder(
        radius=r_inner,
        height=length + 1.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    slot = bd.Box(
        od + 2.0,
        slot_w,
        length + 1.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    stud = (outer - inner) - slot
    stud = bd.Rotation(0, 90, 0) * stud  # Now stud axis is +X

    if dflat_relief > 1e-4:
        keep_half = r_outer - dflat_relief
        if flat_axis == "Y":
            clamp = bd.Box(
                length + 2.0,
                2.0 * keep_half,
                od + 2.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
            )
            clamp = bd.Pos(length / 2.0, 0.0, 0.0) * clamp
        else:
            clamp = bd.Box(
                length + 2.0,
                od + 2.0,
                2.0 * keep_half,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
            )
            clamp = bd.Pos(length / 2.0, 0.0, 0.0) * clamp
        stud = stud & clamp

    return stud


def make_base_blade_hull(
    width: float,
    rack_depth: float,
    rack_height: float,
    tol: PrintTolerances,
    crown_relief_override: float | None = None,
) -> bd.Solid:
    """
    Creates the unified vertical blade hull with 45-deg front/rear corner bevels
    and 4x Bottom LEGO Anti-Stud Sockets with anti-ovalization crown relief.
    """
    hull = bd.Box(
        width,
        rack_depth,
        rack_height,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    hull = bd.chamfer(hull.edges().filter_by(bd.Axis.Z), length=tol.bevel_size)

    top_stud_y = rack_depth / 2.0 - tol.top_stud_edge_inset
    crown_rel = (
        tol.horizontal_crown_relief_mm
        if crown_relief_override is None
        else crown_relief_override
    )
    sock = make_teardrop_cylinder(
        diameter=tol.top_socket_id,
        length=tol.top_stud_h + 0.5,
        crown_relief=crown_rel,
        crown_dir="-Y",  # Print +Z under Rotation(-90, 0, 0)
    )
    for x_off in blade_top_stud_x_offsets(width):
        for y_pos in (-top_stud_y, top_stud_y):
            hull = hull - (bd.Pos(x_off, y_pos, -0.1) * sock)

    return hull


def apply_blade_side_interlocks(
    body: bd.Solid,
    width: float,
    rack_depth: float,
    rack_height: float,
    mid_shelf_z: float,
    tol: PrintTolerances,
    has_left_female: bool = True,
    has_right_male: bool = True,
) -> bd.Solid:
    """
    Applies the 12-Point Anti-Ovalized LEGO Snap-Stud & Teardrop Anti-Stud Socket Array
    along Bottom, Mid-Shelf, and Top Rails.
    """
    if not has_left_female and not has_right_male:
        return body

    y_positions = side_stud_y_positions(rack_depth)
    z_positions = [7.5, mid_shelf_z + 2.0, rack_height - 7.5]

    if has_right_male:
        stud_unit = make_horizontal_slotted_stud(
            od=tol.side_stud_od,
            id_hole=tol.side_stud_id,
            length=tol.side_stud_len,
            slot_w=tol.side_slot_w,
            dflat_relief=tol.horizontal_stud_flat_mm,
            lead_in_chamfer=tol.stud_lead_in_chamfer_mm,
            flat_axis="Y",  # Print Z under Rotation(-90, 0, 0)
        )
        studs = [
            bd.Pos(width / 2.0, y_p, z_p) * stud_unit
            for y_p in y_positions
            for z_p in z_positions
        ]
        body = body + bd.Compound(children=studs)

    if has_left_female:
        # Teardrop socket aligned along +X, rotated so crown points toward -Y_rack (+Z_print)
        sock_z = make_teardrop_cylinder(
            diameter=tol.side_socket_id,
            length=tol.side_stud_len + 0.4,
            crown_relief=tol.horizontal_crown_relief_mm,
            crown_dir="-Y",
        )
        # Rotate +Z axis -> +X axis while keeping -Y fixed: Rotation(0, 90, 0) maps (X,Y,Z)->(Z,Y,-X)!
        sock_unit = bd.Pos(-0.1, 0.0, 0.0) * (bd.Rotation(0, 90, 0) * sock_z)
        socks = [
            bd.Pos(-width / 2.0, y_p, z_p) * sock_unit
            for y_p in y_positions
            for z_p in z_positions
        ]
        body = body - bd.Compound(children=socks)

    return body


def make_legged_plinth_hull(
    width: float,
    rack_depth: float,
    rack_cfg: RackConfig,
    tol: PrintTolerances,
    leg_x_width: float = 18.0,
    top_stud_x_positions: list[float] | None = None,
) -> bd.Solid:
    """
    Creates a modular legged plinth hull (Z = 0 to plinth_height_mm) with 4 sculpted corner legs,
    360-deg under-chassis airflow arches, and Top Hollow Slotted LEGO Studs.
    """
    plinth_h = rack_cfg.plinth_height_mm
    leg_h = rack_cfg.leg_height_mm
    leg_d = rack_cfg.leg_depth_mm

    hull = bd.Box(
        width,
        rack_depth,
        plinth_h,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    hull = bd.chamfer(hull.edges().filter_by(bd.Axis.Z), length=tol.bevel_size)

    # 1. Side-to-Side Under-Chassis Arch Cut (along X, between front and rear legs)
    y_span = rack_depth - 2.0 * leg_d
    y_arch_pts = [
        (-y_span / 2.0, 0.0),
        (-y_span / 2.0 + 8.0, leg_h),
        (y_span / 2.0 - 8.0, leg_h),
        (y_span / 2.0, 0.0),
    ]
    with bd.BuildSketch(bd.Plane.YZ) as y_sk:
        bd.Polygon(y_arch_pts)
    hull = hull - bd.extrude(y_sk.sketch, amount=width + 10.0, both=True)

    # 2. Front-to-Back Under-Chassis Arch Cut (along Y, between left and right legs)
    x_span = width - 2.0 * leg_x_width
    if x_span > 8.0:
        haunch = min(6.0, x_span / 3.0)
        x_arch_pts = [
            (-x_span / 2.0, 0.0),
            (-x_span / 2.0 + haunch, leg_h),
            (x_span / 2.0 - haunch, leg_h),
            (x_span / 2.0, 0.0),
        ]
        with bd.BuildSketch(bd.Plane.XZ) as x_sk:
            bd.Polygon(x_arch_pts)
        hull = hull - bd.extrude(x_sk.sketch, amount=rack_depth + 10.0, both=True)

    # 3. Top Hollow Slotted LEGO Studs (upright-printed -> true circular + 45-deg tip lead-in)
    if top_stud_x_positions is None:
        top_stud_x_positions = blade_top_stud_x_offsets(width)

    r_out = tol.top_stud_od / 2.0
    r_in = tol.top_stud_id / 2.0
    ch = min(0.45, tol.top_stud_h * 0.30)
    body_h = tol.top_stud_h - ch
    t_cyl = bd.Cylinder(
        radius=r_out,
        height=body_h,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    t_tip = bd.Cone(
        bottom_radius=r_out,
        top_radius=max(r_in + 0.30, r_out - ch),
        height=ch,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    t_outer = t_cyl + (bd.Pos(0, 0, body_h) * t_tip)
    t_inner = bd.Cylinder(
        radius=r_in,
        height=tol.top_stud_h + 1.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    t_slot = bd.Box(
        tol.top_stud_od + 2.0,
        tol.side_slot_w,
        tol.top_stud_h + 1.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    top_stud = (t_outer - t_inner) - t_slot

    top_stud_y = rack_depth / 2.0 - tol.top_stud_edge_inset
    for x_p in top_stud_x_positions:
        for y_p in (-top_stud_y, top_stud_y):
            hull = hull + (bd.Pos(x_p, y_p, plinth_h) * top_stud)

    return hull


def apply_plinth_interlocks(
    body: bd.Solid,
    width: float,
    rack_depth: float,
    rack_cfg: RackConfig,
    tol: PrintTolerances,
    has_left_female: bool = False,
    has_right_male: bool = True,
) -> bd.Solid:
    """
    Applies a 6-Point Anti-Ovalized LEGO Snap-Stud & Teardrop Socket Array
    between modular plinths (plinths print upright -> crown relief in +Z).
    """
    if not has_left_female and not has_right_male:
        return body

    outer_y = rack_depth / 2.0 - 15.0
    lower_y = [-outer_y, -22.0, 22.0, outer_y]
    upper_y = [-outer_y, outer_y]
    z_low = rack_cfg.leg_height_mm + 5.5
    z_high = rack_cfg.plinth_height_mm - 6.0

    if has_right_male:
        stud_unit = make_horizontal_slotted_stud(
            od=tol.side_stud_od,
            id_hole=tol.side_stud_id,
            length=tol.side_stud_len,
            slot_w=tol.side_slot_w,
            dflat_relief=tol.horizontal_stud_flat_mm,
            lead_in_chamfer=tol.stud_lead_in_chamfer_mm,
            flat_axis="Z",
        )
        studs = [bd.Pos(width / 2.0, y_p, z_low) * stud_unit for y_p in lower_y] + [
            bd.Pos(width / 2.0, y_p, z_high) * stud_unit for y_p in upper_y
        ]
        body = body + bd.Compound(children=studs)

    if has_left_female:
        sock_unit = bd.Pos(-0.1, 0.0, 0.0) * make_teardrop_cylinder(
            diameter=tol.side_socket_id,
            length=tol.side_stud_len + 0.4,
            crown_relief=tol.horizontal_crown_relief_mm,
            crown_dir="+Z",
        )
        socks = [bd.Pos(-width / 2.0, y_p, z_low) * sock_unit for y_p in lower_y] + [
            bd.Pos(-width / 2.0, y_p, z_high) * sock_unit for y_p in upper_y
        ]
        body = body - bd.Compound(children=socks)

    return body


def make_front_arch_taper(
    in_w: float, arch_d: float, z_min: float, z_max: float
) -> bd.Solid:
    """
    45-deg tapered cavity extension into the front wall (-Y direction from Y=0 to Y=-arch_d)
    so front windows print Rear-Face-Down with zero 90-deg side-lip overhangs.
    """
    hw = in_w / 2.0
    hw_top = max(0.5, hw - arch_d)
    pts = [(-hw, 0.0), (hw, 0.0), (hw_top, -arch_d), (-hw_top, -arch_d)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(z_min)):
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=z_max - z_min)
    return bp.part


def attach_anti_warp_mouse_ears(
    plate_shape: bd.Solid,
    ear_dia: float = 10.0,
    ear_height: float = 0.40,
) -> bd.Solid:
    """
    Attaches 4 thin detachable anti-warp brim discs (mouse ears) at the 4 bed corners
    (Z = 0..ear_height), inset 4.0 mm so total footprint never exceeds 220 mm.
    """
    bb = plate_shape.bounding_box()
    r = ear_dia / 2.0
    ear = bd.Cylinder(
        radius=r,
        height=ear_height,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    corners = [
        (bb.min.X + 4.0, bb.min.Y + 4.0),
        (bb.max.X - 4.0, bb.min.Y + 4.0),
        (bb.min.X + 4.0, bb.max.Y - 4.0),
        (bb.max.X - 4.0, bb.max.Y - 4.0),
    ]
    out = plate_shape
    for cx, cy in corners:
        out = out + (bd.Pos(cx, cy, bb.min.Z) * ear)
    return out
