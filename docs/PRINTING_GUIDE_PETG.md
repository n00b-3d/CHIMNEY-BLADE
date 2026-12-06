# PETG Printing, Warping & Tolerance Guide (`CHIMNEY-BLADE`)

## 1. Material Requirement: Thermal-Safe PETG (Never PLA!)
- **Recommended:** **PETG** (HDT ~70–80 °C), **PETG-CF**, or **ASA** for enclosed high-wattage systems.
- **Why NOT PLA:** Our 3D OpenFOAM v1912 thermal CFD under sustained 183 W combined load shows air inside the chassis exhaust boundary layer reaches **43–55 °C** and aluminum device shells reach **53–63 °C** (`54.7 °C` Mac mini / `63.4 °C` Hades Canyon passive). PLA (HDT ~55 °C) will creep and sag over 24/7 operation; PETG retains full structural stiffness and snap-clutch spring tension.
- **Dry Your PETG:** Always dry PETG at **60–65 °C for 4–6 hours** before printing tall 158 mm blades (wet PETG strings heavily across hexagonal honeycomb trusses).

---

## 2. Target Slicer: OrcaSlicer Profile (`0.4 mm` Nozzle, `0.20 mm` Layers)

> **Built-In `.3mf` Settings & JSON Presets:** Every generated `.3mf` file embeds OrcaSlicer `Metadata/project_settings.config` and `Metadata/model_settings.config` automatically. You can also import [`../slicer_profiles/OrcaSlicer_CHIMNEY_BLADE_0.20mm_PETG_process.json`](../slicer_profiles/OrcaSlicer_CHIMNEY_BLADE_0.20mm_PETG_process.json) and [`../slicer_profiles/OrcaSlicer_CHIMNEY_BLADE_ThermalSafe_PETG_filament.json`](../slicer_profiles/OrcaSlicer_CHIMNEY_BLADE_ThermalSafe_PETG_filament.json) via **File → Import → Import Configs** in **OrcaSlicer** (also compatible with Bambu Studio / PrusaSlicer).

| Parameter | Recommended PETG Value | Why |
| :--- | :---: | :--- |
| **Nozzle Temp** | **250 °C** (`245–255 °C`) | Maximizes inter-layer chain diffusion for snap-clutch studs & compliant triggers |
| **Bed Temp (Textured PEI)** | **75–80 °C** | High PEI tack prevents tall-blade corner lifting/warping; let cool < 35 °C before flex-releasing |
| **Wall Loops** | **4 loops (`arachne`)** | Makes 3.1 mm hex truss struts & Ø9.6 mm hollow snap-studs solid perimeter hoops |
| **Sparse Infill** | **25% Gyroid** | Isotropic strength without directional shear planes |
| **Brim / Anti-Warp** | **5 mm `outer_only` brim** (`0.12 mm` gap) + `--mouse-ears` | Anchors front/rear blade corners against tall-Z thermal shrinkage curl |
| **Cooling Fan** | **20–35% normal, 95% overhangs**, OFF first 4 layers | Preserves layer adhesion while keeping 60° hex arches & bridges crisp |
| **Small Perimeter / Bridge** | **35 mm/s / 25 mm/s (`0.98` bridge flow)** | Keeps Ø6.4 / Ø9.6 mm hollow LEGO studs dimensionally accurate |
| **Supports (`enable_support`)** | **0 (OFF)** for blades & `CAL-02`; **Tree (auto)** (`0.22 mm` top/bot Z gap) on fan-drawer plinths | Avoids welding supports inside hexagonal lattices |

---

## 3. Print Orientation & Anti-Ovalization Engineering
- **Vertical Blades:** Print **Rear-Face-Down** (`+Y` face flat on bed, `Z_print = 158 mm` for Compact or `198 mm` for Lenovo Tiny). All floor, mid-shelf, and chimney roof hexes stand **vertically** instead of bridging horizontally.
- **Modular Plinths:** Print **Upright** on their 4 legs (`Z_print = 56 mm + 3 mm top studs`).
- **Why Horizontal Round Holes Become Ovals (and how we fixed it):**
  - On FDM printers, horizontal cylindrical bores sag at their `+Z_print` roof and horizontal snap-studs flatten slightly in `Z_print`, turning round snaps into tight ovals that bind.
  - Every horizontal socket in this project includes a **clipped 45° teardrop crown relief (`+0.30 mm` at `+Z_print`)**, and every horizontal snap-stud includes **`±0.25 mm` top/bottom D-flats + `0.50 mm` 45° tip lead-in chamfers** so snap-clutch engagement remains crisp without filing.

---

## 4. Calibrate First with `CAL-02` (~50 min, ~25 g PETG)
Print `CAL02_petg_calibration_coupon.stl` **before** committing 800 g+ of filament:
1. Test the **Mating Key Bar** against the 3 side-to-side sockets (1-notch Tight `9.75 mm`, 2-notch Nominal `9.93 mm`, 3-notch Loose `10.10 mm`) and 3 foot sockets (`6.55 / 6.73 / 6.90 mm`).
2. Measure the `60.0 x 35.0 x 28.0 mm` block with calipers. If your PETG shrinks more than `0.35%`, re-generate with `--shrinkage-pct 0.5` or pick `Loose (0.50mm)` in the MakerWorld OpenSCAD customizer.
3. Flex the **1:1 Print-in-Place Mac mini trigger** stage to verify clean leaf-spring actuation across the 1.8 mm stroke gap.
