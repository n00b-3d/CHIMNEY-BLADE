"""
Tests for LEGO snap-clutch mating alignment, anti-ovalization teardrop/D-flat reliefs,
and zero interference between blades, plinths, and breakaway fin supports.
"""
from __future__ import annotations

import build123d as bd

from vertical_blades.blade_generator import build_blade, make_mac_pip_power_trigger
from vertical_blades.config import PrintTolerances, RackConfig, load_combos, load_hardware_catalog
from vertical_blades.fin_supports import make_blade_fin_supports
from vertical_blades.rack_assembler import assemble_rack


def _boxes_touch(a: bd.Shape, b: bd.Shape, eps: float = 0.25) -> bool:
    ba, bb = a.bounding_box(), b.bounding_box()
    return not (
        ba.max.X + eps < bb.min.X or bb.max.X + eps < ba.min.X
        or ba.max.Y + eps < bb.min.Y or bb.max.Y + eps < ba.min.Y
        or ba.max.Z + eps < bb.min.Z or bb.max.Z + eps < ba.min.Z
    )


def test_plinth_and_blade_mating_zero_solid_clash():
    catalog = load_hardware_catalog()
    combos = load_combos()
    tol = PrintTolerances()
    rack_cfg = RackConfig()

    for cid, combo in combos.items():
        devs = [catalog[d] for d in combo.devices]
        res = assemble_rack(
            devices=devs,
            tol=tol,
            rack_cfg=rack_cfg,
            rack_depth_override=combo.rack_depth_mm,
            plinth_group_ids=combo.plinth_groups,
            target_fans=combo.target_fans,
            include_mock_devices=False,
        )
        placed_plinths = [
            bd.Pos(cx, 0, 0) * p_sol for _, p_sol, _, cx, _ in res["plinths"]
        ]
        placed_blades = [
            bd.Pos(cx, 0, rack_cfg.plinth_height_mm) * b_sol for _, b_sol, _, cx in res["blades"]
        ]

        # Every blade bottom socket must clear its plinth top studs cleanly (< 0.05 mm^3)
        for p_sol in placed_plinths:
            for b_sol in placed_blades:
                if _boxes_touch(p_sol, b_sol):
                    overlap = (p_sol & b_sol).volume
                    assert overlap < 0.05, f"{cid}: plinth<->blade clash {overlap:.4f} mm^3"

        # Adjacent blades must mate with zero rigid overlap (< 0.05 mm^3)
        for i in range(len(placed_blades) - 1):
            if _boxes_touch(placed_blades[i], placed_blades[i + 1]):
                ov = (placed_blades[i] & placed_blades[i + 1]).volume
                assert ov < 0.05, f"{cid}: blade {i}<->{i+1} clash {ov:.4f} mm^3"


def test_teardrop_crown_relief_on_horizontal_sockets():
    """
    Verifies clipped 45-deg teardrop apex exists at -Y (which is +Z_print under Rotation(-90,0,0))
    on horizontal blade sockets, extending >= 0.20 mm beyond circular radius.
    """
    catalog = load_hardware_catalog()
    tol = PrintTolerances(horizontal_crown_relief_mm=0.30)
    hades = build_blade(catalog["hades_canyon"], tol=tol)

    # Probe just outside circular radius R = 9.93/2 = 4.965 at -Y apex of side socket at Y=-64, Z=140
    r = tol.side_socket_id / 2.0
    apex_probe = bd.Pos(-62.4 / 2.0 + 1.0, -64.0 - r - 0.12, 140.0) * bd.Box(1.5, 0.18, 0.4)
    hit_vol = (hades & apex_probe).volume
    assert hit_vol < 1e-3, f"Teardrop crown relief missing at -Y apex! remaining solid={hit_vol:.4f}"


def test_breakaway_fin_supports_zero_interference():
    catalog = load_hardware_catalog()
    tol = PrintTolerances()
    rack_cfg = RackConfig()

    for dev_id in ("mac_mini_m4", "hades_canyon", "beelink_ser8", "lenovo_tiny_m920q"):
        dev = catalog[dev_id]
        blade = build_blade(dev, tol=tol, rack_cfg=rack_cfg)
        fins = make_blade_fin_supports(blade, dev, tol=tol, rack_cfg=rack_cfg)
        assert fins is not None, f"Expected fin supports for {dev_id}"
        fin_body, sac_iface = fins
        assert (blade & fin_body).volume < 1e-3, f"{dev_id}: fin_body overlaps blade"
        if dev.pip_power_trigger:
            _, in_w, _, _ = dev.resolved_blade_dimensions(tol)
            trig = make_mac_pip_power_trigger(in_w)
            assert (trig & fin_body).volume < 1e-3, "Mac trigger hits fin_body"
            assert (trig & sac_iface).volume < 1e-3, "Mac trigger hits sac_iface"
