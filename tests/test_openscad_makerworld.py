"""
Tests for MakerWorld Parametric Model Maker OpenSCAD compliance and compilation.
Checks:
  1. Single-file pure OpenSCAD (zero external `include`/`use` directives)
  2. Numbered intuitive MakerWorld Customizer tabs & quick_combo / export_mode present
  3. OpenSCAD 2021.01 compiles printable Single Blade, Single Plinth, CAL-02, and Complete Kit
     Flat on Bed presets cleanly to watertight STLs sitting strictly at Z=0
"""
from __future__ import annotations

import platform
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import trimesh

SCAD_PATH = Path(__file__).resolve().parent.parent / "openscad" / "vertical_blades_parametric.scad"


def _run_openscad(args: list[str], out_stl: Path) -> subprocess.CompletedProcess:
    """Runs OpenSCAD natively or via WSL Ubuntu-22.04 when on Windows."""
    if shutil.which("openscad"):
        cmd = ["openscad", "-o", str(out_stl), *args, str(SCAD_PATH)]
        return subprocess.run(cmd, capture_output=True, text=True)

    if platform.system() == "Windows" and shutil.which("wsl"):
        def _to_wsl(p: Path) -> str:
            s = str(p.resolve()).replace("\\", "/")
            if len(s) >= 2 and s[1] == ":":
                return f"/mnt/{s[0].lower()}{s[2:]}"
            return s

        wsl_args = []
        for a in args:
            wsl_args.append(f"'{a}'" if any(c in a for c in ' "():+') else a)
        bash_cmd = f"openscad -o '{_to_wsl(out_stl)}' {' '.join(wsl_args)} '{_to_wsl(SCAD_PATH)}'"
        return subprocess.run(
            ["wsl", "-d", "Ubuntu-22.04", "--", "bash", "-c", bash_cmd],
            capture_output=True,
            text=True,
        )

    pytest.skip("OpenSCAD CLI not installed locally or in WSL")


def test_openscad_makerworld_pmm_syntax_compliance():
    text = SCAD_PATH.read_text(encoding="utf-8")
    assert not re.search(r"^\s*(include|use)\s*<", text, re.MULTILINE), (
        "MakerWorld PMM forbids external local include/use directives"
    )
    for tab in (
        "/* [1. Start Here - What to Print] */",
        "/* [2. Build Your Hardware Stack (1-6 Bays & Fans)] */",
        "/* [3. Custom Hardware Size (if any Bay = Custom Hardware)] */",
        "/* [4. PETG Fit, Shrinkage & Anti-Ovalization (Advanced)] */",
        "/* [5. Cooling & Honeycomb Details (Advanced)] */",
    ):
        assert tab in text, f"Missing Customizer tab: {tab}"


@pytest.mark.parametrize(
    "label,defines,max_bed,expected_bodies",
    [
        (
            "default_bay1_mac_mini",
            [],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "default_bay2_hades",
            ["export_mode=\"Print: Single Blade (Pick Bay #)\"", "bay_to_print=2"],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "default_bay3_switch",
            ["export_mode=\"Print: Single Blade (Pick Bay #)\"", "bay_to_print=3"],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "proxmox_lenovo_tiny_bay2",
            [
                "export_mode=\"Print: Single Blade (Pick Bay #)\"",
                "quick_combo=\"Proxmox Tiny: Mac mini + 2x Lenovo Tiny (198mm)\"",
                "bay_to_print=2",
            ],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "rpi5_nvme_bay3",
            [
                "export_mode=\"Print: Single Blade (Pick Bay #)\"",
                "quick_combo=\"All-Pi 5 Cluster: 5x Pi 5 + Dual NVMe (1 Fan)\"",
                "bay_to_print=3",
            ],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "core_plinth",
            ["export_mode=\"Print: Single Plinth (Pick Plinth #)\"", "plinth_to_print=1"],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "five_bay_2fan_plinth_m2",
            [
                "export_mode=\"Print: Single Plinth (Pick Plinth #)\"",
                "quick_combo=\"5-Bay Homelab: Mac + Beelink + NUC14 + TS4 + GS308 (2 Fans)\"",
                "target_fans=2",
                "plinth_to_print=2",
            ],
            (220.0, 220.0, 220.0),
            1,
        ),
        (
            "rpi5_cluster_complete_flat_kit",
            [
                "export_mode=\"Print: Complete Kit Flat on Bed (Split in Slicer)\"",
                "quick_combo=\"All-Pi 5 Cluster: 5x Pi 5 + Dual NVMe (1 Fan)\"",
                "target_fans=1",
            ],
            (400.0, 400.0, 220.0),
            4,
        ),
        (
            "cal02_coupon",
            ["export_mode=\"Print: PETG Calibration Coupon (CAL-02)\""],
            (220.0, 220.0, 220.0),
            1,
        ),
    ],
)
def test_openscad_2021_compiles_watertight_stls(
    tmp_path: Path,
    label: str,
    defines: list[str],
    max_bed: tuple[float, float, float],
    expected_bodies: int,
):
    out_stl = tmp_path / f"{label}.stl"
    args = []
    for d in defines:
        args.extend(["-D", d])
    res = _run_openscad(args, out_stl)
    assert res.returncode == 0, f"OpenSCAD failed for {label}:\n{res.stderr}\n{res.stdout}"
    assert "ERROR:" not in res.stderr, f"OpenSCAD CSG error in {label}:\n{res.stderr}"
    assert "WARNING: Ignoring unknown" not in res.stderr, f"OpenSCAD warning in {label}:\n{res.stderr}"
    assert out_stl.exists() and out_stl.stat().st_size > 1000

    mesh = trimesh.load_mesh(str(out_stl), force="mesh")
    assert mesh.is_watertight, f"OpenSCAD STL {label} is not watertight"
    assert mesh.volume > 100.0
    assert abs(mesh.bounds[0][2]) <= 0.05, f"OpenSCAD STL {label} not flush at Z=0: min_z={mesh.bounds[0][2]}"
    ext = mesh.bounds[1] - mesh.bounds[0]
    assert ext[0] <= max_bed[0] + 0.1 and ext[1] <= max_bed[1] + 0.1 and ext[2] <= max_bed[2] + 0.1
    if expected_bodies > 1:
        bodies = mesh.split(only_watertight=False)
        assert len(bodies) == expected_bodies, (
            f"{label}: expected {expected_bodies} separate printable bodies, got {len(bodies)}"
        )
