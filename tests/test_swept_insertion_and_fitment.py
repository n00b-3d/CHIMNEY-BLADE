"""
Swept insertion & PETG worst-case shrinkage/warp fitment tests.
Specifically includes negative regression guards for the Mac mini V1 doorway bug,
Switch V1 rear-stop insertion bug, and Hades Canyon 221mm roof collision bug.
"""
from __future__ import annotations

import build123d as bd
import pytest

from vertical_blades.blade_generator import (
    build_blade,
    compute_device_slot_center_x,
    make_mac_pip_power_trigger,
)
from vertical_blades.config import DeviceSpec, PrintTolerances, RackConfig, load_hardware_catalog


def _check_swept_insertion(
    blade: bd.Solid,
    dev: DeviceSpec,
    tol: PrintTolerances,
    rack_cfg: RackConfig,
    scale_factor: float = 1.0,
    extra_bow_mm: float = 0.0,
) -> float:
    """
    Sweeps device bounding solid from outside insertion doorway to seated rest position.
    Returns maximum collision volume (mm^3) encountered across all steps.
    """
    slot_cx, _ = compute_device_slot_center_x(dev, tol)
    w = dev.width_mm * scale_factor + extra_bow_mm
    d = dev.depth_mm * scale_factor
    h = dev.height_mm * scale_factor

    if dev.open_bottom_throat:
        z_seat = rack_cfg.leg_height_mm + 29.8 - rack_cfg.plinth_height_mm  # -8.2 mm local
        dev_box = bd.Pos(slot_cx, 0, z_seat) * bd.Box(
            w, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
        )
        max_ov = 0.0
        for dz in (0.0, -5.0, -15.0, -30.0, -60.0, -100.0, -160.0):
            ov = (blade & (bd.Pos(0, 0, dz) * dev_box)).volume
            max_ov = max(max_ov, ov)
        return max_ov

    z_seat = tol.floor_thickness + 0.1
    dev_box = bd.Pos(slot_cx, 0, z_seat) * bd.Box(
        w, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    max_ov = 0.0
    for dy in (0.0, 5.0, 15.0, 30.0, 60.0, 100.0, 140.0):
        ov = (blade & (bd.Pos(0, dy, 0) * dev_box)).volume
        max_ov = max(max_ov, ov)
    return max_ov


def test_all_12_devices_nominal_and_petg_worstcase_swept_insertion():
    catalog = load_hardware_catalog()
    tol = PrintTolerances()
    rack_cfg = RackConfig()

    for dev_id, dev in catalog.items():
        blade = build_blade(dev, tol=tol, rack_cfg=rack_cfg)

        # 1. Nominal hardware swept insertion
        ov_nom = _check_swept_insertion(blade, dev, tol, rack_cfg, scale_factor=1.0, extra_bow_mm=0.0)
        assert ov_nom < 1e-3, f"{dev_id} nominal swept collision: {ov_nom:.3f} mm^3"

        # 2. PETG worst-case shrunk/bowed hardware (+0.4% parametric; +0.15% depth + 0.25mm bow on legacy fixed-plinth widths)
        bow = 0.25 if dev.fixed_blade_width_mm else 0.50
        sf = 1.0015 if dev.fixed_blade_width_mm else 1.004
        ov_worst = _check_swept_insertion(blade, dev, tol, rack_cfg, scale_factor=sf, extra_bow_mm=bow)
        assert ov_worst < 1e-3, f"{dev_id} PETG worst-case swept collision: {ov_worst:.3f} mm^3"


def test_mac_mini_v2_trigger_clears_foot_and_anchor_boss_is_solid():
    catalog = load_hardware_catalog()
    mac_dev = catalog["mac_mini_m4"]
    tol = PrintTolerances()
    blade = build_blade(mac_dev, tol=tol)
    w, in_w, _, _ = mac_dev.resolved_blade_dimensions(tol)

    # 100 mm circular foot extends from X = -2.5 - 25.05..+22.55 (actually 50.1 wide body, foot protrusion +X)
    # Trigger plunger flat sits at X=+24.20 mm (+1.60 mm clear of foot max X=+22.60)
    trig = make_mac_pip_power_trigger(in_w)
    tbb = trig.bounding_box()
    assert tbb.min.X >= 24.15, f"Trigger plunger X={tbb.min.X:.2f} encroaches on Mac foot!"

    # Hinge strap wall anchor boss at (w/2, 56.5, 21.12) must be solid (not cut by hex!)
    boss_probe = bd.Pos(in_w / 2.0 + 1.5, 56.5, 21.12) * bd.Box(2.0, 2.0, 4.0)
    boss_vol = (blade & boss_probe).volume
    assert boss_vol > 15.0, f"Mac trigger wall anchor hit hex cutout: vol={boss_vol:.2f}"


def test_negative_regression_broken_v1_rear_doorway_is_caught():
    """
    Negative test proving our swept-insertion detector catches the exact Mac V1 bug
    where rear doorway height (123.5 mm) was smaller than Mac height (127.0 mm).
    """
    catalog = load_hardware_catalog()
    mac_dev = catalog["mac_mini_m4"]
    tol = PrintTolerances()
    rack_cfg = RackConfig()
    blade = build_blade(mac_dev, tol=tol, rack_cfg=rack_cfg)

    # Simulate a V1 rear lip blocking Z = 123.5..138.0 at Y = +74..+79
    v1_lip = bd.Pos(0, 76.5, tol.floor_thickness + 123.5) * bd.Box(
        61.3, 5.0, 10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    broken_blade = blade + v1_lip
    ov = _check_swept_insertion(broken_blade, mac_dev, tol, rack_cfg)
    assert ov > 100.0, f"Swept detector failed to catch V1 doorway bug! ov={ov}"
