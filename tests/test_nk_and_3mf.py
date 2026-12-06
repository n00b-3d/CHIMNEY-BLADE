"""
Tests for arbitrary N-device x K-fan planning/assembly and OrcaSlicer .3mf metadata embedding.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import build123d as bd
import pytest
import trimesh

from vertical_blades.config import PrintTolerances, RackConfig, load_combos, load_hardware_catalog
from vertical_blades.plinth_generator import build_plinth
from vertical_blades.rack_assembler import (
    assemble_rack,
    export_standard_3mf,
    orient_upright_on_bed,
    plan_plinths_and_fans,
)


def test_arbitrary_n_devices_k_fans_planning_and_zero_clash(tmp_path: Path):
    cat = load_hardware_catalog()
    rc = RackConfig()
    tol = PrintTolerances()
    devs = [
        cat["mac_mini_m4"],
        cat["beelink_ser8"],
        cat["asus_nuc14_tall"],
        cat["caldigit_ts4"],
        cat["netgear_gs308"],
    ]

    # Planner verification across K=0, 1, 2 (instantaneous)
    p0 = plan_plinths_and_fans(devs, tol, rc, target_fans=0)
    p1 = plan_plinths_and_fans(devs, tol, rc, target_fans=1)
    p2 = plan_plinths_and_fans(devs, tol, rc, target_fans=2)
    assert sum(fc for _, fc in p0) == 0
    assert sum(fc for _, fc in p1) == 1
    assert sum(fc for _, fc in p2) == 2

    # Full 3D assembly verification for N=5, K=2
    asm2 = assemble_rack(devices=devs, tol=tol, rack_cfg=rc, target_fans=2)
    assert asm2["device_count"] == 5
    assert asm2["fan_count"] == 2
    for _, p_solid, _, _, _ in asm2["plinths"]:
        bb = p_solid.bounding_box()
        assert bb.size.X <= tol.bed_max_x + 0.05
        assert bb.size.Y <= tol.bed_max_y + 0.05

    placed_solids = [
        bd.Pos(cx, 0, 0) * p for _, p, _, cx, _ in asm2["plinths"]
    ] + [
        bd.Pos(bx, 0, rc.plinth_height_mm) * b for _, b, _, bx in asm2["blades"]
    ]
    for i in range(len(placed_solids)):
        ba = placed_solids[i].bounding_box()
        for j in range(i + 1, len(placed_solids)):
            bb = placed_solids[j].bounding_box()
            if (
                ba.max.X + 0.25 < bb.min.X or bb.max.X + 0.25 < ba.min.X
                or ba.max.Y + 0.25 < bb.min.Y or bb.max.Y + 0.25 < ba.min.Y
                or ba.max.Z + 0.25 < bb.min.Z or bb.max.Z + 0.25 < ba.min.Z
            ):
                continue
            ov = (placed_solids[i] & placed_solids[j]).volume
            assert ov < 0.15, f"Solid overlap between part {i} and {j}: {ov:.4f} mm^3"

    # Passive (K=0) 2-bay plinth geometry check
    p_passive = build_plinth([cat["mac_mini_m4"], cat["beelink_ser8"]], tol=tol, rack_cfg=rc, fan_count=0)
    assert p_passive.volume > 10000.0

    # Impossible K=3 on 220 mm bed raises clear ValueError
    with pytest.raises(ValueError, match="Requested K=3"):
        plan_plinths_and_fans(devs, tol, rc, target_fans=3)


def test_wide_bed_single_plinth_dual_fan_watertight(tmp_path: Path):
    cat = load_hardware_catalog()
    rc = RackConfig()
    tol = PrintTolerances()
    plinth = orient_upright_on_bed(
        build_plinth(
            [cat["mac_mini_m4"], cat["beelink_ser8"], cat["asus_nuc14_tall"], cat["caldigit_ts4"]],
            tol=tol,
            rack_cfg=rc,
            fan_count=2,
        )
    )
    out = tmp_path / "dual_fan_single_plinth.stl"
    bd.export_stl(plinth, str(out))
    mesh = trimesh.load_mesh(str(out), force="mesh")
    assert mesh.is_watertight
    assert mesh.volume > 100.0


def test_orcaslicer_3mf_embeds_petg_settings(tmp_path: Path):
    cat = load_hardware_catalog()
    tol = PrintTolerances()
    plinth = orient_upright_on_bed(
        build_plinth([cat["mac_mini_m4"], cat["hades_canyon"]], tol=tol, fan_count=1)
    )
    stl_p = tmp_path / "core_plinth.stl"
    bd.export_stl(plinth, str(stl_p))

    out_fan_3mf = tmp_path / "core_plinth.3mf"
    export_standard_3mf([stl_p], out_fan_3mf, part_role="plinth_fan", extruder=1)

    with zipfile.ZipFile(out_fan_3mf, "r") as zf:
        names = set(zf.namelist())
        assert {"3D/3dmodel.model", "Metadata/project_settings.config", "Metadata/model_settings.config"} <= names
        model_xml = zf.read("3D/3dmodel.model").decode("utf-8")
        assert '<metadata name="Application">OrcaSlicer</metadata>' in model_xml
        proj = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert proj["nozzle_temperature"] == ["250", "250"]
        assert proj["textured_plate_temp"] == ["75", "75"]
        assert proj["wall_loops"] == "4"
        assert proj["wall_generator"] == "arachne"
        assert proj["sparse_infill_density"] == "25%"
        assert proj["sparse_infill_pattern"] == "gyroid"
        assert proj["enable_support"] == "1"
        assert proj["support_type"] == "tree(auto)"

    out_blade_3mf = tmp_path / "blade_sample.3mf"
    export_standard_3mf([stl_p], out_blade_3mf, part_role="blade", extruder=2)
    with zipfile.ZipFile(out_blade_3mf, "r") as zf:
        proj_b = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert proj_b["enable_support"] == "0"
        m_xml = zf.read("Metadata/model_settings.config").decode("utf-8")
        assert '<metadata key="extruder" value="2"/>' in m_xml
