# Contributing to CHIMNEY-BLADE

Thank you for helping grow **CHIMNEY-BLADE** into an open hardware catalog for vertical mini PCs, Raspberry Pi / ARM clusters, Thunderbolt docks, and homelab switches!

---

## 1. Quick Contribution Ideas
- **Add a new device preset** to `vertical_blades/hardware_catalog.json` (and matching tuple in `openscad/vertical_blades_parametric.scad`).
- **Add a new curated N-device × K-fan combo** to `vertical_blades/combos.json` (e.g., Kubernetes SBC clusters, NAS + switch stacks, audio/video creator racks).
- **Contribute 3D OpenFOAM v1912 CFD profiles** or real thermistor print measurements in PETG / PETG-CF / ASA.
- **Submit real print tolerances & fit reports** using `CAL-02` (`CAL02_petg_calibration_coupon.3mf`).

---

## 2. Mandatory Hardware Measurement Checklist
Before opening a PR for a new `DeviceSpec` in `vertical_blades/hardware_catalog.json`, measure physical calipers or verify official mechanical drawings **in millimeters (`mm`)**:

1. **`width_mm` (Include Protrusions!):** Always measure the widest span *including* rubber feet, standoffs, chamfer bosses, or screw heads (e.g., Intel Hades Canyon NUC chassis is `39.0 mm`, **`43.5 mm` with feet**).
2. **`depth_mm` & `rack_depth_mm`:** Measure body depth excluding pluggable rear cables. Choose:
   - `158.0 mm` (Compact desk series, fits any `220 × 220 mm` bed)
   - `198.0 mm` (Deep Homelab, e.g., Lenovo ThinkCentre Tiny)
   - `206.0 mm` (Workstation Homelab, e.g., Minisforum MS-01)
3. **`height_mm` & Loading Mode:**
   - If `height_mm <= 207.0 mm`: set `"load_direction": "rear_slide_in"` and `"open_bottom_throat": false`.
   - If `207.0 < height_mm <= 222.0 mm`: set `"load_direction": "bottom_load"`, `"open_bottom_throat": true`, and set `"roof_recess_mm"` so `plinth_ledge_z + height_mm < 272 - floor_t + roof_recess_mm`.
4. **Airflow Plenums (`left_plenum_mm`, `right_plenum_mm`):**
   - Put **`7.0–11.5 mm`** on the primary chassis intake/blower side (`rib_left_mm` / `rib_right_mm` ~`1.2 mm` narrower).
   - Put **`3.5–5.0 mm`** on the secondary side.
5. **Upper Expansion Deck (`upper_deck`):**
   - If `height_mm <= 135.0 mm`, enable `upper_deck` to hold an NVMe enclosure, GaN power brick, or second SBC above `mid_shelf_z_mm` (`138.0 mm` default, `108.0 mm` for compact Pi 5 stacks).

---

## 3. MakerWorld OpenSCAD & PETG Design Rules
- **Pure OpenSCAD 2021.01 Only:** `openscad/vertical_blades_parametric.scad` MUST stay a single self-contained file with **zero** `include <...>` or `use <...>` directives so MakerWorld Parametric Model Maker compiles it natively in the browser.
- **Keep Existing Preset Order & Names:** When adding a preset to `get_preset(name)` and `device_preset` / `bay_1_preset`..`bay_6_preset`, keep existing names unchanged for backward compatibility.
- **Thermal-Safe PETG First:** Never tune default tolerances around PLA (`HDT ~55 °C`). Preserve the `0.35%` thermal shrinkage compensation, `+0.30 mm` clipped 45° teardrop crown reliefs on horizontal sockets, and `±0.25 mm` D-flat stud reliefs.
- **Zero PII in Repo:** Never commit local usernames, local filesystem paths, LAN IP addresses, or printer serial numbers anywhere in code, tests, `.3mf` profiles, or fixtures.

---

## 4. Development & Verification Workflow
```bash
# Install editable package + dev dependencies (requires Python >= 3.11)
pip install -e ".[dev]"

# List devices & combos
vertical-blades list

# Test building your hardware / combo with OrcaSlicer .3mf + mouse ears
vertical-blades build --combo <your_combo_id> --mouse-ears --out ./dist_test

# Run the complete verification suite (all checks MUST pass!)
pytest -v
```

### Pull Request Checklist
1. `test_all_catalog_blades_watertight_and_fit_220_bed` passes (`is_watertight`, `<= 220 × 220 × 220 mm`).
2. `test_all_12_devices_nominal_and_petg_worstcase_swept_insertion` (`0.000 mm³` collision along rear/bottom insertion path) passes for your device.
3. `test_openscad_makerworld.py` confirms pure OpenSCAD 2021.01 syntax compliance and watertight compilation.
4. `test_privacy_and_licensing.py` passes with zero PII leaks.
5. For high-TDP hardware (`>= 45 W`) or new cluster layouts, consider running the 3D OpenFOAM v1912 pipeline in [`cfd/`](cfd/) and adding your summary to [`cfd/CFD_REPORT.md`](cfd/CFD_REPORT.md).

---

## 5. Licensing Agreement for Contributions
This project is free and community-first under a dual noncommercial license ([`LICENSE`](LICENSE) / [`LICENSING.md`](LICENSING.md)):
- **3D Models, `.scad`, `.stl`, `.step`, `.3mf`, Renders & Docs:** [**CC BY-NC-SA 4.0**](LICENSE-MODELS)
- **Python Generator Code, Tests, CFD Scripts & Agent Skill:** [**PolyForm Noncommercial 1.0.0**](LICENSE-CODE)

By submitting a Pull Request, you agree to license your contributions under these same project terms so the hardware ecosystem stays open-source and noncommercial for everyone in the community.
