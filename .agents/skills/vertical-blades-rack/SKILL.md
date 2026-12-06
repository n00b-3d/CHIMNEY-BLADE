---
name: vertical-blades-rack
description: Measure hardware, design custom vertical chimney blades and legged updraft plinths, apply PETG shrinkage & anti-ovalization tolerances, validate swept insertion, and optionally run 3D OpenFOAM thermal CFD for CHIMNEY-BLADE modular racks.
---

# CHIMNEY-BLADE // Parametric Vertical Blades Rack Skill

Use this skill whenever a user wants to add new hardware (mini PC, NAS, Thunderbolt dock, network switch, Raspberry Pi cluster, SBC, UPS, etc.) to the **CHIMNEY-BLADE** vertical rack system, customize fit tolerances for **PETG** printing, or verify airflow and collision-free assembly.

## 1. Mandatory Hardware Measurement Checklist
Before writing a `DeviceSpec`, obtain caliper or official datasheet dimensions **in millimeters (mm)**, checking EVERY item below:
1. **Width (`width_mm`)**: Measure **including rubber feet, protruding screws, or bumper guards** (e.g., Intel Hades Canyon NUC is `39.0 mm` chassis, **`43.5 mm` with feet**; Mac mini M4/M5/M6 is `50.1 mm` chassis, **`50.8 mm` nominal 2.0 in**).
2. **Depth (`depth_mm`)**: Front-to-back dimension excluding pluggable cables, plus verify whether `rack_depth_mm` needs `158.0 mm` (Compact), `198.0 mm` (Lenovo Tiny), or `206.0 mm` (Minisforum MS-01).
3. **Height (`height_mm`)**: Vertical height when standing upright on its side edge.
   - If `height_mm <= 207.0 mm`: use `open_bottom_throat = false`, `load_direction = "rear_slide_in"`.
   - If `207.0 < height_mm <= 222.0 mm`: use `open_bottom_throat = true`, `load_direction = "bottom_load"`, and set `roof_recess_mm` if needed so `plinth_ledge_z + height_mm < plinth_h + rack_h - floor_t + roof_recess_mm`.
4. **Airflow Direction & TDP (`tdp_watts`, `left_plenum_mm`, `right_plenum_mm`)**:
   - Identify intake side (`-X` or `+X`) and exhaust side (`rear` or `top`).
   - Give the primary intake/blower side **`7.0 - 11.5 mm`** of unobstructed plenum (`left_plenum_mm` or `right_plenum_mm`), and the opposite side **`3.5 - 5.0 mm`**.
5. **Upper Expansion Deck (`upper_deck`)**:
   - If `height_mm <= 135.0 mm`, enable `upper_deck` to stack an NVMe enclosure, GaN brick, or second SBC cleanly above the mid-shelf (`Z = 138 mm` or custom `mid_shelf_z_mm`).

## 2. PETG Thermal, Shrinkage & Anti-Ovalization Rules
- **Always recommend PETG (HDT ~70–80 °C)** or PETG-CF / ASA. Never PLA (softens at ~55 °C near 65–100 W mini PC exhaust).
- **Shrinkage & Bowing**: Default `shrinkage_comp_pct = 0.35%` + `extra_width_clearance_mm = 0.8 mm` + `sliding_clearance = 1.2 mm`.
- **Anti-Ovalization**: Blades print Rear-Face-Down (`Rotation(-90, 0, 0)`), while plinths print Upright. Horizontal cylindrical sockets automatically receive `horizontal_crown_relief_mm = 0.30 mm` clipped 45° teardrop roofs in `+Z_print`, and horizontal snap-studs receive `horizontal_stud_flat_mm = 0.25 mm` D-flats + `0.50 mm` lead-in tapers.
- **Anti-Warping**: Use `--mouse-ears` (12×0.4 mm corner discs) or a 4–5 mm outer brim on 75–80 °C Textured PEI.

## 3. Workflow to Add Hardware & Generate Print Files

### Option A: Custom JSON (Quickest)
Create `my_device.json`:
```json
{
  "id": "custom_mini_nas",
  "name": "Custom 2-Bay Mini NAS",
  "category": "storage",
  "width_mm": 64.0,
  "depth_mm": 140.0,
  "height_mm": 165.0,
  "tdp_watts": 45.0,
  "left_plenum_mm": 8.0,
  "right_plenum_mm": 5.0,
  "rack_depth_mm": 158.0,
  "load_direction": "rear_slide_in",
  "open_bottom_throat": false,
  "upper_deck": { "enabled": false },
  "side_interlocks": "both"
}
```
Run:
```bash
vertical-blades build --custom-json my_device.json --mouse-ears --out ./out/custom_mini_nas
```

### Option B: Mix & Match Arbitrary N Devices × K Fans
```bash
vertical-blades list
vertical-blades build --devices mac_mini_m4 beelink_ser8 asus_nuc14_tall caldigit_ts4 netgear_gs308 --fans 2 --mouse-ears --out ./out/homelab_5bay
```
- Pass `--fans 0` for pure passive updraft plinths, `--fans K` for exact `K` 120 mm fans (DP planner prioritizes the highest-TDP bay groups and raises a clear `ValueError` if `K` exceeds what fits the bed), or omit `--fans` to auto-fill all fan-capable plinth modules (`>= 128 mm`).
- Generated `.3mf` archives embed OrcaSlicer `Metadata/project_settings.config` & `Metadata/model_settings.config` with pre-tuned Thermal-Safe PETG profiles (`250 °C` nozzle, `75 °C` Textured PEI, 4 Arachne walls, 25% Gyroid, two-tone Space Grey / Metallic Silver extruders, per-role support toggles).

### Option C: Browser Customization (MakerWorld Parametric Model Maker)
Open `openscad/vertical_blades_parametric.scad` in OpenSCAD 2021.01 or MakerWorld Parametric Model Maker, select a **`quick_combo`** or configure Bay 1–6 + `target_fans`, pick **`export_mode`** (`Print: Single Blade`, `Print: Single Plinth`, `Print: All Blades Flat on Bed`, `Print: Complete Kit Flat on Bed`, or `Preview Only`), and export print-ready Z=0 STLs.

## 4. Mandatory Pre-Print Verification
Run the automated verification suite before slicing or publishing any new hardware:
```bash
pytest -v
```
Confirm:
1. Every STL is **watertight**, consistent winding, and fits within `220 x 220 x 220 mm`.
2. **Swept insertion collision volume == `0.000 mm^3`** for both nominal AND PETG worst-case (`+0.4%` + bow) hardware envelopes along the true insertion doorway.
3. Zero plinth-to-blade or blade-to-blade solid overlap.
4. For high-TDP (>60 W) new hardware, optionally run the 3D OpenFOAM pipeline in `cfd/` to verify intake air temperature and thermal margin below PETG HDT (`75 °C`).
