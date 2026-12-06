"""
Mesh integrity & bed-envelope tests for generated STL/3MF assets.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pytest
import trimesh

from vertical_blades.config import PrintTolerances, load_hardware_catalog
from vertical_blades.rack_assembler import orient_rear_face_down, orient_upright_on_bed
from vertical_blades.blade_generator import build_blade
from vertical_blades.plinth_generator import build_plinth
from vertical_blades.calibration_coupon import build_calibration_coupon
import build123d as bd


def _assert_mesh_ok(stl_path: Path, max_bed=(220.0, 220.0, 220.0), check_bed_z0: bool = True):
    mesh = trimesh.load_mesh(str(stl_path), force="mesh")
    assert isinstance(mesh, trimesh.Trimesh)
    assert len(mesh.vertices) > 0
    assert len(mesh.faces) > 0
    assert np.all(np.isfinite(mesh.vertices))
    assert mesh.is_watertight, f"{stl_path.name} is not watertight!"
    assert mesh.is_winding_consistent, f"{stl_path.name} has inconsistent winding!"
    assert mesh.volume > 100.0, f"{stl_path.name} has suspicious volume {mesh.volume}"
    ext = mesh.bounds[1] - mesh.bounds[0]
    assert ext[0] <= max_bed[0] + 0.05, f"{stl_path.name} X={ext[0]:.2f} > {max_bed[0]}"
    assert ext[1] <= max_bed[1] + 0.05, f"{stl_path.name} Y={ext[1]:.2f} > {max_bed[1]}"
    assert ext[2] <= max_bed[2] + 0.05, f"{stl_path.name} Z={ext[2]:.2f} > {max_bed[2]}"
    if check_bed_z0:
        assert abs(mesh.bounds[0][2]) <= 0.05, f"{stl_path.name} min.Z={mesh.bounds[0][2]:.3f} != 0"


def test_all_catalog_blades_watertight_and_fit_220_bed(tmp_path: Path):
    catalog = load_hardware_catalog()
    tol = PrintTolerances(anti_warp_mouse_ears=True)
    for dev_id, dev in catalog.items():
        blade = build_blade(dev, tol=tol)
        plate = orient_rear_face_down(blade)
        out = tmp_path / f"{dev_id}_blade.stl"
        bd.export_stl(plate, str(out))
        _assert_mesh_ok(out, max_bed=(220.0, 220.0, 220.0), check_bed_z0=True)


def test_plinth_and_calibration_watertight(tmp_path: Path):
    catalog = load_hardware_catalog()
    tol = PrintTolerances()
    plinth = orient_upright_on_bed(
        build_plinth([catalog["mac_mini_m4"], catalog["hades_canyon"]], tol=tol)
    )
    p_stl = tmp_path / "core_plinth.stl"
    bd.export_stl(plinth, str(p_stl))
    _assert_mesh_ok(p_stl, max_bed=(220.0, 220.0, 220.0), check_bed_z0=True)

    cal = build_calibration_coupon(tol=tol)
    c_stl = tmp_path / "cal02.stl"
    bd.export_stl(cal, str(c_stl))
    _assert_mesh_ok(c_stl, max_bed=(220.0, 220.0, 220.0), check_bed_z0=True)
