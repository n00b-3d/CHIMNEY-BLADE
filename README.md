# CHIMNEY-BLADE // Parametric Vertical Blades Rack

**A 100% 3D-printed, tool-less, modular vertical chimney rack system for mini PCs, Thunderbolt docks, and desktop switches — engineered for PETG, MakerWorld Parametric Model Maker, and validated with 3D OpenFOAM v1912 CFD.**

> **THERMAL WARNING — USE THERMAL-SAFE PETG (NEVER PLA):**  
> Continuous 3D OpenFOAM v1912 CFD under 183–207 W sustained load shows device shells operate at **48–63 °C** and Thunderbolt NVMe drives reach **~74 °C**. PLA (`HDT ~55 °C`) will creep and deform. Print exclusively in **PETG**, **PETG-CF**, or **ASA**.

| Flagship Two-Tone Front View | Rear Doorways & Mac V2 Trigger | 5-Bay × 2-Fan Homelab Cluster (`N=5, K=2`) |
| :---: | :---: | :---: |
| ![Flagship Front Iso](assets/renders/flagship_mac_hades_switch_front_iso.png) | ![Flagship Rear Iso](assets/renders/flagship_mac_hades_switch_rear_iso.png) | ![5-Bay 2-Fan Homelab Iso](assets/renders/homelab_cluster_5bay_2fan_front_iso.png) |

### Real Printed Build Photos (PETG, EXIF-Stripped)

| Live Front Desk Build (Mac mini + Hades Canyon) | Rear Full-Height I/O Doorways & Snap-Studs | Top Updraft Chimney Hex Mesh |
| :---: | :---: | :---: |
| ![Real Front Desk Build](assets/photos/real_print_01_front_desk.jpg) | ![Real Rear I/O Cabling](assets/photos/real_print_02_rear_io_cabling.jpg) | ![Real Top Chimney Hex Mesh](assets/photos/real_print_03_top_chimney_mesh.jpg) |

| Metallic Silver PETG Blades on PEI Plate (No Internal Supports) | Space Grey PETG Plinths Mid-Print (`Tree` Supports) | Clean Side Hex Truss & Plinth Profile |
| :---: | :---: | :---: |
| ![Real Blades on PEI Bed](assets/photos/real_print_04_blades_on_bed.jpg) | ![Real Plinths Printing with Tree Supports](assets/photos/real_print_05_plinth_tree_supports.jpg) | ![Real Side Hex Truss View](assets/photos/real_print_06_side_hex_truss.jpg) |

---

## Key Features

- **Arbitrary `N` Devices × `K` Fans (`12` Built-In Presets + Custom JSON + Browser Customizer):**
  - Generate **any `N` blades (`1..N`)** paired with **any `K` Noctua `120 × 120 × 25 mm` updraft fans (`0..K_max`)** via Python (`--devices ... --fans K`) **or** directly in the browser via MakerWorld **Parametric Model Maker** (`openscad/vertical_blades_parametric.scad`, 6 configurable bays + `target_fans` + `plinth_module_index`, pure OpenSCAD 2021.01 with zero external libraries).
  - Automatic 1D dynamic-programming plinth partitioner groups any hardware sequence into `220 × 220 × 220 mm` bed-fitting modules (`<= 204 mm` span, or multi-fan wide plinths on `300+ mm` beds), prioritizing the highest-TDP bay groups when `K < K_max`.
- **100% 3D-Printed LEGO-Style Snap-Clutch Interlocks (Zero Metal Hardware):**
  - 12-point blade-to-blade horizontal slotted hollow snap-studs (`Ø9.6 mm`) + 6-point plinth-to-plinth horizontal studs + 4-point plinth-to-blade top studs (`Ø6.4 mm`).
- **Engineered Against FDM PETG Warping, Shrinkage & Ovalization:**
  - **Anti-Ovalization:** Horizontal sockets use **clipped 45° teardrop crown relief (`+0.30 mm` at `+Z_print`)** and horizontal snap-studs use **`±0.25 mm` D-flats + `0.50 mm` 45° tip lead-ins** so horizontal layer sag never binds snap fits.
  - **PETG Shrinkage Guard:** Built-in `0.35%` thermal shrinkage compensation + generous insertion margins + optional `10 × 0.4 mm` detachable corner mouse ears (`--mouse-ears`).
  - **CAL-02 Calibration Coupon:** ~50-minute test print verifying Tight/Nominal/Loose teardrop sockets, D-flat studs, shrinkage calipers (`60×35×28 mm`), bridging, and the 1:1 Mac mini V2 power trigger flexure.
- **Swept-Insertion Collision Tested (`0.000 mm³`):**
  - Every bay uses full-height, unobstructed rear doorways (or open bottom throats with roof recesses for >208 mm hardware like Hades Canyon NUC), verified by automated 3D swept-insertion regression tests under both nominal and worst-case PETG shrinkage/bow envelopes.
- **OrcaSlicer-Ready `.3mf` Archives:**
  - Every exported `.3mf` embeds `Metadata/project_settings.config` and `Metadata/model_settings.config` with pre-tuned Thermal-Safe PETG settings (250 °C nozzle, 75 °C Textured PEI, 4 Arachne wall loops, 25% Gyroid infill, two-tone extruders, and per-role support rules), plus standalone importable JSON presets in [`slicer_profiles/`](slicer_profiles/).

---

## Supported Hardware Catalog (`13` Presets, Mix & Match)

| Preset ID | Hardware | Dimensions (`W × D × H` mm) | TDP | Rack Depth | Key Design Notes |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `mac_mini_m4` | **Apple Mac mini (M4 / M5 / M6, 2024–2026)** | `50.8 × 127.0 × 127.0` | `65 W` | `158 mm` | + Upper 40 Gbps NVMe deck, exhaust shield & V2 retracted compliant power button trigger |
| `hades_canyon` | **Intel Hades Canyon NUC (NUC8i7HVK / HNK)** | `43.5 × 142.0 × 221.0` | `100 W` | `158 mm` | Caliper-verified with feet, `11.5 mm` blower plenum, open bottom throat + `2.6 mm` roof recess |
| `netgear_gs308` | **Netgear GS308 / GS108 / TP-Link TL-SG108** | `29.0 × 105.0 × 158.0` | `6 W` | `158 mm` | Full-height unobstructed rear slide-in doorway + front RJ45 bezel window |
| `beelink_ser8` | **Beelink SER8 / SER9 Ryzen Mini PC** | `44.7 × 135.0 × 135.0` | `65 W` | `158 mm` | `8.0 mm` left plenum + upper accessory shelf |
| `asus_nuc14_tall` | **ASUS / Intel NUC 14 Pro (Tall)** | `54.0 × 112.0 × 117.0` | `65 W` | `158 mm` | `8.0 mm` left plenum + upper NVMe/PSU pocket |
| `asus_nuc14_slim` | **ASUS / Intel NUC 14 Pro (Slim)** | `37.0 × 112.0 × 117.0` | `45 W` | `158 mm` | Compact slim chassis + upper shelf |
| `caldigit_ts4` | **CalDigit TS4 Thunderbolt 4 Dock** | `42.0 × 113.0 × 141.0` | `20 W` | `158 mm` | Symmetric `5.0 mm` cooling channels |
| `rpi5_dual` | **Dual Raspberry Pi 5 (Flirc / Official Case)** | `28.5 × 67.0 × 94.0` (×2) | `24 W` | `158 mm` | Vertically stacked lower + upper Pi 5 nodes (`mid_shelf_z = 108 mm`) |
| `rpi5_nvme_bay` | **Raspberry Pi 5 + Dual High-Speed NVMe Bay** | `28.5 × 67.0 × 94.0` + NVMe | `36 W` | `158 mm` | 5th Pi 5 below `108 mm` mid-shelf + 2× 40 Gbps M.2 NVMe drives above |
| `apple_tv_4k` | **Apple TV 4K (3rd Gen)** | `31.0 × 93.0 × 93.0` | `6 W` | `158 mm` | Upper media/remote pocket |
| `unifi_flex_25g` | **Ubiquiti UniFi Flex 2.5G-8 (`USW-Flex-2.5G-8`)** | `33.5 × 99.4 × 212.9` | `14 W` | `158 mm` | Open bottom throat (fits PoE & non-PoE variants) |
| `lenovo_tiny_m920q` | **Lenovo ThinkCentre Tiny (`M720q`/`M920q`/`M70q`/`M90q`)** | `37.0 × 179.0 × 183.0` | `65 W` | `198 mm` | Deep-Homelab series (fits `220×220×220 mm` bed!) |
| `minisforum_ms01` | **Minisforum MS-01 10G Workstation** | `48.0 × 189.0 × 196.0` | `85 W` | `206 mm` | Deep-Homelab series with front SFP+/USB4 access |

---

## Featured Community & Homelab Clusters (`8` Curated Combos)

| All-Pi 5 Homelab Cluster (`5× Pi 5 + Dual NVMe`, `K=1`) | 4× Mac mini LLM Cluster (`308 W`, `K=2`) | 4× Mac mini LLM Cluster (Loaded Hardware) |
| :---: | :---: | :---: |
| ![All-Pi 5 Cluster](assets/renders/rpi5_cluster_5pi_nvme_front_iso.png) | ![4x Mac mini LLM Iso](assets/renders/mac_mini_llm_cluster_4x_front_iso.png) | ![4x Mac mini LLM Loaded](assets/renders/mac_mini_llm_cluster_4x_with_devices_iso.png) |

---

## 3D OpenFOAM v1912 Thermal CFD Results

![Flagship V4 3-Mode OpenFOAM CFD](assets/cfd/cfd_flagship_v4_3mode_thermal.png)
![5-Bay 2-Fan Homelab OpenFOAM CFD](assets/cfd/cfd_homelab_5bay_2fan_thermal.png)

- **Flagship V4 (`183 W` Load, `272,161` cells):** Adding a **Noctua NF-A12x25 5V** fan (`12.0 CFM @ 15.42 Pa`, `+11.73 Pa` plenum) boosts chimney velocity to `3.37 m/s`, cuts Mac mini shell temp to **`48.4 °C`** (`-4.6 °C` vs passive), and keeps the Netgear GS308 at **`55.0 °C`**.
- **Proxmox Tiny Stack (`207 W` Load, `369,971` cells):** Active Noctua 5V updraft (`13.8 CFM @ +11.80 Pa` plenum) cuts Mac mini intake air by **`-13.0 °C`** (`47.8 → 34.8 °C`), drops Mac die temp by **`-8.2 °C`** (`105.0 → 96.8 °C`), and reduces blower speed by **`-1,081 RPM`**.
- **5-Bay × 2-Fan Homelab (`259 W` Load, `475,438` cells):** Dual Noctua 5V fans (`12.8 + 10.2 = 23.0 CFM`, `+12.76 Pa` plenum, `4.82 m/s` chimney peak) cut Mac mini shell by **`-5.7 °C`** (`55.3 → 49.6 °C`) and ASUS NUC 14 Pro by **`-3.4 °C`** (`70.5 → 67.1 °C`).
- **All-Pi 5 + Dual NVMe Cluster (`84 W` Load, `271,402` cells):** Single Noctua 5V fan (`13.7 CFM`, `+12.45 Pa`) slashes center passive Flirc Pi 5 shell temp by **`-27.1 °C`** (`105.3 → 78.2 °C`) and outer Pi 5s by **`-9.0 °C`** (and confirms upper `24 W` NVMe drives require finned aluminum heatsinks + PETG).

See [`cfd/CFD_REPORT.md`](cfd/CFD_REPORT.md) for all 4 solver tables, mesh statistics, and reproduction commands.

---

## Quick Start (Python CLI)

```bash
pip install -e ".[dev]"

# List all 13 hardware presets & 8 curated combos
vertical-blades list

# Export CAL-02 PETG calibration coupon first (with embedded OrcaSlicer .3mf profile)
vertical-blades calibration --out ./dist/calibration

# Build any of the 8 curated combos (e.g., 5x Pi 5 + NVMe or 4x Mac mini LLM cluster)
vertical-blades build --combo rpi5_cluster_5pi_nvme --mouse-ears --out ./dist/rpi5_cluster
vertical-blades build --combo mac_mini_llm_cluster_4x --mouse-ears --out ./dist/mac_llm_cluster
vertical-blades build --combo homelab_cluster_5bay_2fan --mouse-ears --out ./dist/homelab_5bay

# Mix & match ANY N devices with K Noctua fans (0=passive, 1..K=active, omit=auto)
vertical-blades build --devices mac_mini_m4 caldigit_ts4 rpi5_dual netgear_gs308 --fans 1 --mouse-ears --out ./dist/creator_desk

# Build from custom hardware JSON
vertical-blades build --custom-json my_device.json --fans 0 --mouse-ears --out ./dist/custom
```

---

## Recommended OrcaSlicer PETG Print Settings

Every `.3mf` generated by CHIMNEY-BLADE embeds these **OrcaSlicer** settings directly (`Metadata/project_settings.config` & `Metadata/model_settings.config`), and standalone importable JSON profiles are included in [`slicer_profiles/`](slicer_profiles/) (`OrcaSlicer_CHIMNEY_BLADE_0.20mm_PETG_process.json` & `OrcaSlicer_CHIMNEY_BLADE_ThermalSafe_PETG_filament.json`).

| OrcaSlicer Parameter | Recommended Value | Notes / Purpose |
| :--- | :---: | :--- |
| **Material** | **PETG / PETG-CF / ASA** | Dried `60–65 °C` for `4–6 h`. **Never PLA** (creeps near 50–74 °C shells/NVMe). |
| **Two-Tone Filament Slots** | Slot 1: Space Grey `#4B525C` (Plinths)<br>Slot 2: Metallic Silver `#CFD5DD` (Blades) | Matches studio & MakerWorld color separation automatically via `.3mf` extruder IDs. |
| **Nozzle / Textured PEI Bed** | **`250 °C`** / **`75–80 °C`** | Maximizes Z-layer fusion on snap-studs while locking tall corners onto PEI. |
| **Layer Height / Perimeters** | `0.20 mm` (`0.24 mm` 1st) / **`4 wall loops (Arachne)`** | Turns hex truss struts (`3.1 mm`) & hollow snap-studs into solid perimeter hoops. |
| **Sparse Infill / Shells** | **`25% Gyroid`** / `5 top, 5 bottom` | Isotropic shear resistance; prevents warping pull across tall blades. |
| **Small Perimeters / Bridges** | `35 mm/s` / `25 mm/s` (`0.98` bridge flow) | Keeps `Ø6.4 / Ø9.6 mm` LEGO snap-studs round and crisp. |
| **Cooling Fan (PETG)** | `20–35%` (`95%` overhangs, **OFF first 4 layers**) | Strong inter-layer adhesion without drooping 60° hex arches. |
| **Anti-Warp Bed Adhesion** | `5 mm outer_only` brim (`0.12 mm` gap) + `--mouse-ears` | Eliminates tall-Z corner curl on `158–206 mm` blades. |
| **Supports (`enable_support`)** | **`OFF` for Blades & `CAL-02`**<br>**`Tree (auto)` (`0.22 mm` Z-gap)** for fan plinth drawers | Prevents welded supports inside hex lattices (optional Option-B fin sub-parts included). |

See [`docs/PRINTING_GUIDE_PETG.md`](docs/PRINTING_GUIDE_PETG.md) for orientation diagrams and calibration steps.

---

## Browser Customizer (MakerWorld Parametric Model Maker)

Upload [`openscad/vertical_blades_parametric.scad`](openscad/vertical_blades_parametric.scad) directly to MakerWorld **Parametric Model Maker** (100% pure OpenSCAD 2021.01, zero external `include`/`use` dependencies):
1. **Pick or Build Your Stack (`2. Build Your Hardware Stack`):** Select a 1-click **`quick_combo`** (Flagship, All-Pi 5 Cluster, 4× Mac mini LLM Cluster, Proxmox Tiny, Apple Creator, or 5-Bay Homelab) or configure `bay_1_preset`..`bay_6_preset` + exact `target_fans` (`-1` auto, `0` passive, `1..6`).
2. **Download Immediately Printable STLs (`1. Start Here - What to Print`):** Export any bay/plinth directly on `Z=0` (`Print: Single Blade`, `Print: Single Plinth`, `Print: All Blades Flat on Bed`, `Print: All Plinths Flat on Bed`, `Print: Complete Kit Flat on Bed` -> *Split to Objects* in OrcaSlicer, or `CAL-02`), or switch to `Preview Only: Assembled Rack` to inspect the 3D stack before slicing.

---

## AI Agent Skill Included

This repository ships an AI coding/CAD agent skill at [`.agents/skills/vertical-blades-rack/SKILL.md`](.agents/skills/vertical-blades-rack/SKILL.md) so AI assistants can measure new hardware, append `DeviceSpec` definitions, enforce PETG tolerances, run 3D swept-insertion verification, and generate print-ready STEP/STL/3MF packages automatically.

---

## Verification & Testing

```bash
pytest -v
```

Automated tests verify:
- Watertight, consistent-winding meshes fitting within `220 × 220 × 220 mm` beds for all 13 Python blades, plinths, and `CAL-02`.
- 3D swept-insertion collision volume `== 0.000 mm³` across all hardware devices (nominal and worst-case PETG shrinkage/bow), plus negative regression detection for rear-doorway obstructions.
- Zero plinth-to-blade/blade-to-blade clash, teardrop crown relief on horizontal sockets, breakaway fin clearance, and OrcaSlicer `.3mf` profile embedding.
- Pure OpenSCAD 2021.01 compilation of MakerWorld presets (including 5-bay 2-fan and Pi5+NVMe) to watertight STLs.
- Dual-layer noncommercial licensing & zero-PII hygiene.

See [`docs/PRINTING_GUIDE_PETG.md`](docs/PRINTING_GUIDE_PETG.md) for complete slicer settings and [`CONTRIBUTING.md`](CONTRIBUTING.md) to add your hardware or homelab cluster to the catalog!

---

## Acknowledgements, Libraries & Attributions

**CHIMNEY-BLADE** stands on the shoulders of extraordinary open-source CAD, CFD, slicing, and homelab engineering projects:

- **CAD & Computational Geometry:**
  - [**build123d**](https://github.com/gumyr/build123d) & [**Open CASCADE Technology (OCCT)**](https://dev.opencascade.org/) — B-rep Python parametric CAD kernel powering exact interlocking sockets, swept-insertion collision checks, and STEP/STL generation.
  - [**OpenSCAD**](https://openscad.org/) (`2021.01`) — Constructive solid geometry engine powering our single-file browser customizer for MakerWorld Parametric Model Maker.
  - [**trimesh**](https://trimesh.org/), [**NumPy**](https://numpy.org/), and [**SciPy**](https://scipy.org/) — Mesh watertightness, winding verification, 3MF Core packaging, and geometry analytics.
- **3D Thermal CFD & Scientific Visualization:**
  - [**OpenFOAM (`v1912`)**](https://www.openfoam.com/) — `snappyHexMesh` + `buoyantSimpleFoam` (`k-ω SST` Boussinesq RANS) conjugate thermal airflow solver.
  - [**Cybenetics Labs**](https://www.cybenetics.com/) — Independent lab-measured **Noctua NF-A12x25 5V** aerodynamic P–Q fan performance curve (`56.62 CFM` / `20.30 Pa`) used as the active actuator source term.
  - [**Matplotlib**](https://matplotlib.org/), [**PyVista**](https://pyvista.org/) / [**VTK**](https://vtk.org/), and [**Pillow**](https://python-pillow.org/) — 300 DPI thermal streamplots and smooth crease-shaded two-tone studio renders.
- **Slicing, Testing & Community Ecosystem:**
  - [**OrcaSlicer**](https://github.com/SoftFever/OrcaSlicer) (built on **Bambu Studio** & **PrusaSlicer** `.3mf` standards) — Target PETG slicing ecosystem and embedded `.3mf` profile schema (`Metadata/project_settings.config` & `model_settings.config`).
  - [**MakerWorld**](https://makerworld.com/) (Parametric Model Maker), [**Printables**](https://www.printables.com/), and [**pytest**](https://pytest.org/) — Community distribution and automated verification.
- **Engineering Inspirations & Trademark Notice:**
  - Inspired by modular interlocking brick clutch tolerances, vertical chimney-effect workstation blades, 3D-printed sacrificial breakaway fin techniques, and the **SFF / Mini-PC / Raspberry Pi / Local LLM Homelab** open hardware communities.
  - *Trademark Notice:* All product names (`Mac mini`, `Apple TV`, `Hades Canyon NUC`, `ASUS NUC`, `ThinkCentre Tiny`, `Beelink SER8/SER9`, `Minisforum MS-01`, `CalDigit TS4`, `Netgear GS308/GS108`, `TP-Link TL-SG108`, `UniFi Flex 2.5G-8`, `Raspberry Pi 5`, `Noctua NF-A12x25`, `LEGO`) are trademarks of their respective owners and are referenced solely to document physical chassis fitment and thermal compatibility, with zero affiliation or endorsement.

---

## Contributing & Licensing

Contributions are welcome! Read [`CONTRIBUTING.md`](CONTRIBUTING.md) for caliper measurement guidelines, OpenSCAD customizer rules, and PR verification checks.

This project uses dual-layer community-friendly noncommercial licensing ([`LICENSE`](LICENSE) / [`LICENSING.md`](LICENSING.md)):
- **3D Models, `.scad`, `.stl`, `.step`, `.3mf`, CFD Visuals & Docs:** [**CC BY-NC-SA 4.0**](LICENSE-MODELS) (free to use, remix, and share non-commercially under Share-Alike).
- **Python Generator Code, Tests, CFD Scripts & Agent Skill:** [**PolyForm Noncommercial 1.0.0**](LICENSE-CODE).
