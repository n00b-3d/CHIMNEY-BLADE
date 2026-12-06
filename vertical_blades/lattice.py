"""
Hexagonal Honeycomb Truss & Convection Grille Cutters for CHIMNEY-BLADE.
Enforces minimum PETG strut thickness (>= 1.8 mm) so 4-loop perimeters form
continuous closed structural paths.
"""
from __future__ import annotations

import build123d as bd


def make_honeycomb_cutter(
    width: float,
    height: float,
    depth: float,
    pitch: float = 14.0,
    cell_radius: float = 5.6,
    min_strut_mm: float = 1.8,
) -> bd.Solid:
    """
    Creates an XY-plane hexagonal honeycomb lattice cutter extruded along Z.
    - width: span along X
    - height: span along Y
    - depth: extrusion thickness along Z
    """
    max_apothem = max(1.5, (pitch - min_strut_mm) / 2.0)
    max_radius = max_apothem / 0.8660254
    safe_radius = min(cell_radius, max_radius)

    x_count = max(2, int(width / (pitch * 0.866)))
    y_count = max(2, int(height / pitch))

    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.HexLocations(radius=pitch / 2.0, x_count=x_count, y_count=y_count):
            bd.RegularPolygon(radius=safe_radius, side_count=6)

    return bd.extrude(sk.sketch, amount=depth / 2.0, both=True)


def make_side_wall_honeycomb(
    y_depth_span: float,
    z_height_span: float,
    x_cut_depth: float,
    pitch: float = 14.0,
    cell_radius: float = 6.0,
    min_strut_mm: float = 1.8,
) -> bd.Solid:
    """
    Creates a YZ-plane hexagonal honeycomb cutter extruded along X (for blade/plinth side walls).
    """
    cutter_xy = make_honeycomb_cutter(
        width=z_height_span,
        height=y_depth_span,
        depth=x_cut_depth,
        pitch=pitch,
        cell_radius=cell_radius,
        min_strut_mm=min_strut_mm,
    )
    return bd.Rotation(0, 90, 0) * cutter_xy
