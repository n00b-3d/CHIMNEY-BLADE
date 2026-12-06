# 3D OpenFOAM v1912 Conjugate Thermal CFD Report (`CHIMNEY-BLADE`)

All thermal simulations were executed in true 3D (`blockMesh` → `snappyHexMesh` → `checkMesh` → `buoyantSimpleFoam`, steady compressible RANS `k-ω SST` with Boussinesq buoyancy, `T_amb = 24.0 °C`), coupled with:
- **Cybenetics lab-measured Noctua NF-A12x25 5V P–Q curve** (`56.62 CFM` free air, `20.30 Pa` static shutoff pressure at `1900 RPM`).
- **Closed-loop internal blower firmware RPM curves** for Apple Mac mini M4/M5/M6 (`65 W` sustained: `52 W` exhaust + `13 W` aluminum shell), Intel Hades Canyon NUC (`100 W`: `85 W` exhaust + `15 W` shell), and Lenovo ThinkCentre Tiny (`65 W`: `55 W` exhaust + `10 W` shell), plus passive dissipation for the 40 Gbps NVMe (`12 W`) and Netgear GS308 (`6 W`).

---

## 1. Flagship V4 (`flagship_mac_hades_switch`, 183 W Total Load, 158 mm Depth)

- **Mesh:** `272,160 – 272,161` cells (`snappyHexMesh` level 1–2 surface refinement on full perforated honeycomb enclosure).
- **Geometry Verified:** Mac mini V2 re-opened `+X` honeycomb + Hades Canyon `2.6 mm` inner roof recess + Netgear GS308 full-height rear slide-in doorway.

| Operating Mode | Fan Flow (`CFM`) | Fan ΔP (`Pa`) | Plinth Plenum (`Pa`) | Chimney Peak (`m/s`) | Mac mini Intake / Die / Shell | Hades Intake / Die / Shell | NVMe Shell | GS308 Switch Shell |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mode 1: Passive (No Fan)** | `3.3` | `0.00` | `+2.07` | `1.89` | `34.6 / 96.7 / 53.0 °C` (`3803 RPM`) | `32.5 / 85.3 / 55.8 °C` (`3832 RPM`) | `74.6 °C` | `55.3 °C` |
| **Mode 2: Fan Installed (OFF)** | `2.4` | `0.00` | `+1.80` | `1.90` | `34.6 / 96.7 / 51.9 °C` (`3806 RPM`) | `32.9 / 85.5 / 62.7 °C` (`3854 RPM`) | `74.3 °C` | `60.0 °C` |
| **Mode 3: Noctua NF-A12x25 5V ON** | **`12.0`** | **`15.42`** | **`+11.73`** | **`3.37`** | **`32.3 / 95.7 / 48.4 °C`** (`3620 RPM`) | **`31.8 / 84.9 / 56.0 °C`** (`3792 RPM`) | `74.7 °C` | **`55.0 °C`** |

### Key Flagship Findings
1. **GS308 Full Rear Doorway Cooling Win:** Opening the GS308 rear doorway + full side honeycombs dropped Switch shell temp from legacy `~73 °C` down to **`55.0–60.0 °C`** across all 3 modes.
2. **Active Noctua 5V Benefit:** Pressurizing the plenum to `+11.73 Pa` boosts chimney peak velocity from `1.89` to `3.37 m/s`, dropping Mac mini shell by **`-4.6 °C`** (`53.0 → 48.4 °C`) and intake by **`-2.3 °C`**, while reducing blower RPM (`3803 → 3620 RPM`).
3. **Why Thermal-Safe PETG Is Mandatory:** Even under active cooling, the 40 Gbps NVMe reaches `~74.7 °C` and Hades Canyon / GS308 shells run at `55–63 °C`, exceeding PLA's `~55 °C` HDT.

![Flagship V4 3-Mode OpenFOAM Thermal Analysis](../assets/cfd/cfd_flagship_v4_3mode_thermal.png)
![Flagship V4 Filament Thermal Margins](../assets/cfd/cfd_flagship_v4_thermal_margins.png)

---

## 2. Proxmox Tiny Homelab (`proxmox_tiny_stack`, 207 W Total Load, 198 mm Depth)

- **Mesh:** `369,197 – 369,971` cells (`Mac mini M4/M5/M6` + `NVMe` + `2× Lenovo ThinkCentre Tiny M920q`).

| Operating Mode | Fan Flow (`CFM`) | Fan ΔP (`Pa`) | Plinth Plenum (`Pa`) | Chimney Peak (`m/s`) | Mac mini Intake / Die / Shell | Tiny #1 Intake / Die / Shell | Tiny #2 Intake / Die / Shell | NVMe Shell |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mode 1: Passive (No Fan)** | `0.9` | `0.00` | `+2.23` | `2.73` | `47.8 / 105.0 / 61.9 °C` (`4900 RPM`) | `24.6 / 79.9 / 44.7 °C` (`2892 RPM`) | `24.4 / 79.7 / 38.6 °C` (`2884 RPM`) | `73.4 °C` |
| **Mode 3: Noctua NF-A12x25 5V ON** | **`13.8`** | **`14.79`** | **`+11.80`** | **`3.46`** | **`34.8 / 96.8 / 60.6 °C`** (`3819 RPM`) | `26.3 / 81.1 / 40.9 °C` (`2967 RPM`) | `24.4 / 79.7 / 38.0 °C` (`2885 RPM`) | `73.9 °C` |

### Key Proxmox Tiny Finding
When pairing a Mac mini (`+X` circular foot intake) alongside closed-side enterprise Lenovo ThinkCentre Tiny chassis in a 198 mm rack, **active Noctua NF-A12x25 5V updraft is strongly recommended**: it cuts Mac mini intake air by **`-13.0 °C`** (`47.8 → 34.8 °C`), drops Mac die temperature by **`-8.2 °C`** (`105.0 → 96.8 °C`), and cuts Mac blower speed by **`-1,081 RPM`** (`4900 → 3819 RPM`), preventing thermal throttling under 24/7 cluster load.

![Proxmox Tiny 2-Mode OpenFOAM Thermal Analysis](../assets/cfd/cfd_proxmox_tiny_2mode_thermal.png)

---

## 3. 5-Bay × 2-Fan Homelab Cluster (`homelab_cluster_5bay_2fan`, 259 W Load, 158 mm Depth)

- **Mesh:** `473,303 – 475,438` cells (`N=5` bays: `Mac mini M4/M5/M6 (+NVMe)` + `Beelink SER8 (+Deck)` + `ASUS NUC 14 Pro Tall (+Pocket)` + `CalDigit TS4` + `Netgear GS308`, `K=2` Noctua NF-A12x25 5V fans at `X = 0.0 mm` & `X = +137.9 mm`).

| Operating Mode | Total Fan Flow (`CFM`) | Per-Fan Flow (`CFM`) | Plinth Plenum (`Pa`) | Chimney Peak (`m/s`) | Mac mini Shell / Die | Beelink Shell / Die | NUC 14 Shell / Die | CalDigit TS4 / NVMe | GS308 Shell |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mode 1: Passive (No Fan)** | `4.0` | `2.96 / 1.06` | `+1.97` | `2.63` | `55.3 / 96.5 °C` | `48.1 / 86.3 °C` | `70.5 / 83.0 °C` | `74.8 / 76.1 °C` | `52.3 °C` |
| **Mode 3: 2× Noctua 5V ON** | **`23.0`** | **`12.80 / 10.21`** | **`+12.76`** | **`4.82`** | **`49.6 / 95.7 °C`** | **`46.6 / 85.4 °C`** | **`67.1 / 82.2 °C`** | **`73.1 / 75.9 °C`** | **`51.7 °C`** |

### Key 5-Bay Dual-Fan Findings
1. **Dual-Plinth Synchronized Updraft:** Both Noctua NF-A12x25 5V drawers deliver `12.80 + 10.21 = 23.0 CFM` combined updraft (`+12.76 Pa` plenum, `4.82 m/s` chimney peak), dropping the Mac mini shell by **`-5.7 °C`**, ASUS NUC 14 Pro shell by **`-3.4 °C`**, and CalDigit TS4 by **`-1.7 °C`**.
2. **PLA Thermal Failure Zone Confirmed:** Passive shell hotspots (`70.5 °C` NUC 14 Pro, `74.8 °C` CalDigit TS4, `76.1 °C` NVMe) far exceed PLA's `~55 °C` HDT; **PETG / PETG-CF / ASA** remain mandatory.

![5-Bay 2-Fan Homelab OpenFOAM CFD](../assets/cfd/cfd_homelab_5bay_2fan_thermal.png)

---

## 4. All-Pi 5 + Dual High-Speed NVMe Cluster (`rpi5_cluster_5pi_nvme`, 84 W Load, 158 mm Depth)

- **Mesh:** `270,024 – 271,402` cells (`5× Raspberry Pi 5` passive Flirc cases at `12 W` each + `2× High-Speed M.2 NVMe` upper-bay pack at `24 W`, `K=1` Noctua NF-A12x25 5V fan).

| Operating Mode | Fan Flow (`CFM`) | Plinth Plenum (`Pa`) | Center Pi 5 Lower (`#3`) | Outer Pi 5 Lower (`#1 / #5`) | Upper Pi 5 (`#2 / #4`) | Upper Dual NVMe (`24 W` un-finned block*) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mode 1: Passive (No Fan)** | `0.3` | `+2.12` | `105.3 °C` | `94.7 / 94.5 °C` | `79.8 / 82.9 °C` | `172.7 °C*` |
| **Mode 3: Noctua 5V ON** | **`13.7`** | **`+12.45`** | **`78.2 °C (-27.1 °C)`** | **`85.7 / 86.6 °C (-9.0 °C)`** | **`74.8 / 81.9 °C`** | `172.0 °C*` |

*\*Engineering Note on Upper `24 W` Dual NVMe Block:* In Mode 3, active Noctua 5V updraft slashes the center enclosed Pi 5 shell temperature by **`-27.1 °C`** (`105.3 → 78.2 °C`) and outer Pi 5 shells by **`-9.0 °C`**. The smooth un-finned upper-deck `24 W` block models a worst-case bare `0.021 m²` box without aluminum fin area, showing that dual high-wattage Gen4/USB4 NVMe drives inside the upper bay MUST use **ribbed finned aluminum NVMe heatsinks** (and keep sustained combined upper draw `<= 12–16 W` or add a small top exhaust fan) alongside **PETG / ASA**.

![All-Pi 5 Dual-NVMe OpenFOAM CFD](../assets/cfd/cfd_rpi5_cluster_5pi_nvme_thermal.png)

---

## 5. Reproducing Locally
```bash
# 1. Export meter-scaled watertight surfaces from the Python CAD engine:
python -m cfd.export_cfd_surfaces --combo flagship_mac_hades_switch --out cfd/surfaces/flagship_v4

# 2. Run OpenFOAM v1912 (inside Ubuntu / WSL):
python3 cfd/run_openfoam_cfd.py \
  --surfaces cfd/surfaces/flagship_v4 \
  --work /tmp/openfoam_flagship \
  --out cfd/results/flagship_v4 \
  --nprocs 4

# 3. Render 300 DPI figures:
python cfd/plot_cfd_publication.py \
  --manifest cfd/surfaces/flagship_v4/cfd_manifest.json \
  --results cfd/results/flagship_v4 \
  --out-panels assets/cfd/cfd_flagship_v4_3mode_thermal.png \
  --out-margins assets/cfd/cfd_flagship_v4_thermal_margins.png
```
