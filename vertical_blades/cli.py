"""
CLI entry point for CHIMNEY-BLADE parametric vertical rack generation.

Examples:
  vertical-blades list
  vertical-blades build --combo flagship_mac_hades_switch --out ./dist/flagship
  vertical-blades build --devices mac_mini_m4 caldigit_ts4 rpi5_dual --out ./dist/my_desk
  vertical-blades build --custom-json my_nas.json --out ./dist/my_nas
  vertical-blades calibration --out ./dist/calibration
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import build123d as bd

from vertical_blades.calibration_coupon import build_calibration_coupon
from vertical_blades.config import (
    DeviceSpec,
    PrintTolerances,
    RackConfig,
    load_combos,
    load_hardware_catalog,
)
from vertical_blades.rack_assembler import export_combo_bundle, export_standard_3mf


def _parse_bed(bed_str: str) -> tuple[float, float, float]:
    parts = [float(x) for x in bed_str.lower().split("x")]
    if len(parts) != 3:
        raise ValueError(f"Expected WxDxH bed size, got {bed_str!r}")
    return parts[0], parts[1], parts[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vertical-blades",
        description="Generate parametric PETG vertical blades, modular plinths, and BOMs.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List built-in hardware devices and community combos.")

    p_build = sub.add_parser("build", help="Generate a rack combo or custom device list.")
    p_build.add_argument("--combo", help="Curated combo preset ID from combos.json.")
    p_build.add_argument("--devices", nargs="+", help="Ordered list of device IDs from hardware_catalog.json.")
    p_build.add_argument("--custom-json", type=Path, help="Path to JSON file containing one DeviceSpec or a list of DeviceSpecs.")
    p_build.add_argument("--out", type=Path, required=True, help="Output directory.")
    p_build.add_argument("--rack-depth", type=float, default=None, help="Override rack depth (mm).")
    p_build.add_argument("--fans", type=int, default=None, help="Exact number of 120mm updraft fans K (0=passive, 1..K=active, omit=auto).")
    p_build.add_argument("--bed", default="220x220x220", help="Printer bed volume WxDxH (mm).")
    p_build.add_argument("--shrinkage-pct", type=float, default=0.35, help="PETG shrinkage compensation (%%).")
    p_build.add_argument("--crown-relief", type=float, default=0.30, help="Horizontal socket teardrop crown relief (mm).")
    p_build.add_argument("--stud-dflat", type=float, default=0.25, help="Horizontal stud D-flat relief (mm).")
    p_build.add_argument("--mouse-ears", action="store_true", help="Attach 12x0.4mm detachable anti-warp corner discs.")
    p_build.add_argument("--no-step", action="store_true", help="Skip STEP exports.")
    p_build.add_argument("--no-fins", action="store_true", help="Skip Option-B fin support exports.")
    p_build.add_argument("--no-3mf", action="store_true", help="Skip 3MF exports.")

    p_cal = sub.add_parser("calibration", help="Export CAL-02 PETG shrinkage & ovalization calibration coupon.")
    p_cal.add_argument("--out", type=Path, required=True, help="Output directory.")

    args = parser.parse_args(argv)
    catalog = load_hardware_catalog()
    combos = load_combos()

    if args.cmd == "list":
        print("=== Devices ===")
        for k, d in catalog.items():
            print(f"  {k:20s} | {d.width_mm:5.1f}x{d.depth_mm:5.1f}x{d.height_mm:5.1f} mm | {d.tdp_watts:5.1f}W | {d.name}")
        print("\n=== Curated Combos ===")
        for k, c in combos.items():
            print(f"  {k:26s} | depth={c.rack_depth_mm:5.1f}mm | devices={', '.join(c.devices)}")
        return 0

    if args.cmd == "calibration":
        args.out.mkdir(parents=True, exist_ok=True)
        cal = build_calibration_coupon()
        stl_p = args.out / "CAL02_petg_calibration_coupon.stl"
        step_p = args.out / "CAL02_petg_calibration_coupon.step"
        bd.export_stl(cal, str(stl_p))
        bd.export_step(cal, str(step_p))
        export_standard_3mf(
            [stl_p],
            args.out / "CAL02_petg_calibration_coupon.3mf",
            part_role="calibration",
            extruder=2,
        )
        print(f"Exported CAL-02 calibration coupon to {args.out}")
        return 0

    bx, by, bz = _parse_bed(args.bed)
    tol = PrintTolerances(
        bed_max_x=bx,
        bed_max_y=by,
        bed_max_z=bz,
        shrinkage_comp_pct=args.shrinkage_pct,
        horizontal_crown_relief_mm=args.crown_relief,
        horizontal_stud_flat_mm=args.stud_dflat,
        anti_warp_mouse_ears=args.mouse_ears,
    )

    devices: list[DeviceSpec] = []
    plinth_groups = None
    target_fans = args.fans
    combo_id = "custom_rack"
    rack_depth = args.rack_depth

    if args.combo:
        if args.combo not in combos:
            raise SystemExit(f"Unknown combo {args.combo!r}. Available: {list(combos)}")
        c = combos[args.combo]
        combo_id = c.id
        devices = [catalog[did] for did in c.devices]
        plinth_groups = c.plinth_groups
        if target_fans is None:
            target_fans = c.target_fans
        if rack_depth is None:
            rack_depth = c.rack_depth_mm
    elif args.devices:
        combo_id = "_".join(args.devices)
        for did in args.devices:
            if did not in catalog:
                raise SystemExit(f"Unknown device {did!r}. Available: {list(catalog)}")
            devices.append(catalog[did])
    elif args.custom_json:
        raw = json.loads(args.custom_json.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else [raw]
        devices = [DeviceSpec.from_dict(item) for item in items]
        combo_id = args.custom_json.stem
    else:
        raise SystemExit("Provide --combo, --devices, or --custom-json")

    bom = export_combo_bundle(
        combo_id=combo_id,
        devices=devices,
        out_dir=args.out,
        tol=tol,
        rack_cfg=RackConfig(),
        rack_depth_override=rack_depth,
        plinth_group_ids=plinth_groups,
        target_fans=target_fans,
        export_step=not args.no_step,
        export_fins=not args.no_fins,
        export_3mf=not args.no_3mf,
    )
    print(
        f"Generated {combo_id} -> {args.out} "
        f"({bom['device_count']} devices, {bom['fan_count']} fans, "
        f"{len(bom['parts'])} printed parts, {bom['total_width_mm']} mm wide)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
