// ============================================================================
// CHIMNEY-BLADE // Parametric Vertical Rack System (MakerWorld PMM Edition)
// License: CC BY-NC-SA 4.0 (Non-Commercial, Attribution, Share-Alike)
// Material: Thermal-Safe PETG ONLY (75-80C PEI bed, 250C nozzle). Do NOT use PLA.
// Pure OpenSCAD 2021.01 — Zero external libraries required.
// ============================================================================

/* [1. Start Here - What to Print] */
// Pick an immediately printable part/kit on Z=0, or Preview Only to inspect the assembled rack
export_mode = "Print: Single Blade (Pick Bay #)"; // [Print: Single Blade (Pick Bay #), Print: Single Plinth (Pick Plinth #), Print: All Blades Flat on Bed (Split in Slicer), Print: All Plinths Flat on Bed (Split in Slicer), Print: Complete Kit Flat on Bed (Split in Slicer), Print: PETG Calibration Coupon (CAL-02), Preview Only: Assembled Rack (DO NOT PRINT)]
// Bay # to export when Mode = Print: Single Blade (1 = left-most bay in your stack)
bay_to_print = 1; // [1:1:6]
// Plinth # to export when Mode = Print: Single Plinth (auto-grouped to fit your bed)
plinth_to_print = 1; // [1:1:6]
// Add detachable 10x0.4mm corner anti-warp mouse ears on the print bed (recommended for PETG)
anti_warp_mouse_ears = true;

/* [2. Build Your Hardware Stack (1-6 Bays & Fans)] */
// Load a tested preset stack, or keep "Custom" to pick Bay 1-6 manually below
quick_combo = "Custom (Use Bay 1-6 Below)"; // [Custom (Use Bay 1-6 Below), Flagship: Mac mini + Hades Canyon + GS308 Switch, All-Pi 5 Cluster: 5x Pi 5 + Dual NVMe (1 Fan), All-Mac mini LLM Cluster: 4x Mac mini + 4x NVMe (2 Fans), Proxmox Tiny: Mac mini + 2x Lenovo Tiny (198mm), Apple Creator: Mac mini + CalDigit TS4 + Dual Pi 5, 5-Bay Homelab: Mac + Beelink + NUC14 + TS4 + GS308 (2 Fans)]

// Bay 1 (Left) hardware
bay_1_preset = "Apple Mac mini M4/M5/M6"; // [Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Bay 2 hardware (set None for 1-bay)
bay_2_preset = "Intel Hades Canyon NUC"; // [None, Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Bay 3 hardware (set None if not needed)
bay_3_preset = "Netgear GS308 / GS108 Switch"; // [None, Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Bay 4 hardware (optional for N-bay racks)
bay_4_preset = "None"; // [None, Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Bay 5 hardware (optional for N-bay racks)
bay_5_preset = "None"; // [None, Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Bay 6 hardware (optional for N-bay racks)
bay_6_preset = "None"; // [None, Apple Mac mini M4/M5/M6, Intel Hades Canyon NUC, Netgear GS308 / GS108 Switch, Beelink SER8 / SER9, ASUS NUC 14 Pro (Tall), ASUS NUC 14 Pro (Slim), CalDigit TS4 Dock, Dual Raspberry Pi 5 (Flirc), Raspberry Pi 5 + Dual NVMe Bay, Apple TV 4K (3rd Gen), UniFi Flex 2.5G-8 Switch, Lenovo ThinkCentre Tiny (M920q/M720q), Minisforum MS-01 Workstation, Custom Hardware]

// Target 120mm Noctua fan drawers K (-1 = Auto fill, 0 = Passive only, 1..6 = Exact K fans)
target_fans = -1; // [-1:1:6]
// Printer bed X width limit for auto-splitting plinth modules (mm)
max_bed_width_mm = 220; // [180:10:400]

/* [3. Custom Hardware Size (if any Bay = Custom Hardware)] */
// Device width INCLUDING rubber feet/protrusions (mm)
custom_width_mm = 45.0; // [15.0:0.5:90.0]
// Device front-to-back depth (mm)
custom_depth_mm = 130.0; // [50.0:1.0:195.0]
// Device vertical height (mm)
custom_height_mm = 130.0; // [40.0:1.0:222.0]
// Left airflow plenum width (-X side, mm)
custom_left_plenum_mm = 6.0; // [0.5:0.5:18.0]
// Right airflow plenum width (+X side, mm)
custom_right_plenum_mm = 4.0; // [0.5:0.5:18.0]
// Open bottom throat (true for >208mm tall devices that load from bottom onto plinth ledges)
custom_open_bottom_throat = false;
// Include upper accessory/NVMe expansion shelf above device
custom_upper_deck = true;
// Overall front-to-back rack depth override (0 = Auto, 158=Compact, 198=Lenovo Tiny, 206=MS-01)
rack_depth_override_mm = 0; // [0:2:214]

/* [4. PETG Fit, Shrinkage & Anti-Ovalization (Advanced)] */
// PETG thermal shrinkage compensation applied to parametric cavities (%)
petg_shrinkage_pct = 0.35; // [0.0:0.05:1.0]
// Extra device insertion clearance on top of nominal sliding slack (mm)
extra_device_clearance_mm = 0.8; // [0.0:0.2:3.0]
// LEGO snap-clutch socket tightness preset
clutch_fit = "Nominal PETG (0.33mm)"; // [Tight (0.15mm), Nominal PETG (0.33mm), Loose (0.50mm)]
// Clipped 45-deg teardrop roof relief on horizontal sockets to prevent sag binding (mm)
teardrop_crown_relief_mm = 0.30; // [0.0:0.05:0.50]
// Top/bottom D-flat shaved off horizontal snap-studs to prevent ovalization jam (mm)
stud_dflat_relief_mm = 0.25; // [0.0:0.05:0.45]
// Blade side LEGO interlock override (Auto matches neighboring bays cleanly)
side_interlock_mode = "Auto"; // [Auto, Both Sides, Left Sockets Only, Right Studs Only, None (Flush)]

/* [5. Cooling & Honeycomb Details (Advanced)] */
// Enable 120x120x25mm Noctua NF-A12x25 updraft fan drawer when plinth width >= 128mm
enable_fan_drawer = true;
// Include Mac mini M4/M5/M6 V2 retracted print-in-place power button trigger
enable_mac_power_trigger = true;
// Hexagonal lattice pitch (mm)
hex_pitch_mm = 14.0; // [10.0:0.5:20.0]
// Hexagonal cutout radius (mm, auto-clamped to keep >= 1.8mm PETG struts)
hex_radius_mm = 6.0; // [3.5:0.2:8.5]
// Orient single exports flat for support-free printing (true recommended)
orient_for_printing = true;

/* [Hidden] */
$fn = 40;
EPS = 0.03;
WALL_T = 3.6;
FLOOR_T = 4.5;
DECK_T = 4.0;
BEVEL = 4.0;
RACK_H = 216.0;
MID_Z = 138.0;
LEG_H = 18.0;
LEG_D = 28.0;
PLINTH_H = 56.0;
FAN_SIZE = 120.0;
FAN_THK = 25.0;
FAN_HOLE_PITCH = 105.0;
FAN_HOLE_DIA = 4.3;

SIDE_STUD_OD = 9.6;
SIDE_STUD_ID = 4.6;
SIDE_STUD_LEN = 2.6;
SIDE_SLOT_W = 1.6;
TOP_STUD_OD = 6.4;
TOP_STUD_ID = 3.0;
TOP_STUD_H = 3.0;
TOP_EDGE_INSET = 4.4;

clutch_delta = (clutch_fit == "Tight (0.15mm)") ? 0.15 : ((clutch_fit == "Loose (0.50mm)") ? 0.50 : 0.33);
SIDE_SOCKET_ID = SIDE_STUD_OD + clutch_delta;
TOP_SOCKET_ID = TOP_STUD_OD + clutch_delta;

// Preset lookup helper:
// [id_code, w_mm, d_mm, h_mm, left_plenum, right_plenum, rib_l, rib_r, fixed_bw, rack_d, open_throat, roof_rec, upper_deck, pip_trig, interlock_mode]
// interlock_mode: 0=both, 1=none
function get_preset(name) =
    (name == "Apple Mac mini M4/M5/M6") ? [1, 50.8, 127.0, 127.0, 4.5, 9.5, 3.5, 8.5, 72.5, 158.0, 0, 0.0, 1, 1, 1] :
    (name == "Intel Hades Canyon NUC") ? [2, 43.5, 142.0, 221.0, 11.5, 3.5, 7.2, 4.0, 62.4, 158.0, 1, 2.2, 0, 0, 0] :
    (name == "Netgear GS308 / GS108 Switch") ? [3, 29.0, 105.0, 158.0, 0.6, 0.6, 0.0, 0.0, 36.4, 158.0, 0, 0.0, 0, 0, 0] :
    (name == "Beelink SER8 / SER9") ? [4, 44.7, 135.0, 135.0, 8.0, 4.5, 6.8, 3.3, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "ASUS NUC 14 Pro (Tall)") ? [5, 54.0, 112.0, 117.0, 8.0, 4.0, 6.8, 2.8, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "ASUS NUC 14 Pro (Slim)") ? [6, 37.0, 112.0, 117.0, 7.0, 4.0, 5.8, 2.8, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "CalDigit TS4 Dock") ? [7, 42.0, 113.0, 141.0, 5.0, 5.0, 3.8, 3.8, 0.0, 158.0, 0, 0.0, 0, 0, 0] :
    (name == "Dual Raspberry Pi 5 (Flirc)") ? [8, 28.5, 67.0, 94.0, 4.0, 4.0, 2.8, 2.8, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "Raspberry Pi 5 + Dual NVMe Bay") ? [13, 28.5, 67.0, 94.0, 4.0, 4.0, 2.8, 2.8, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "Apple TV 4K (3rd Gen)") ? [9, 31.0, 93.0, 93.0, 4.0, 4.0, 2.8, 2.8, 0.0, 158.0, 0, 0.0, 1, 0, 0] :
    (name == "UniFi Flex 2.5G-8 Switch") ? [10, 33.5, 99.4, 212.9, 4.0, 4.0, 2.8, 2.8, 0.0, 158.0, 1, 0.0, 0, 0, 0] :
    (name == "Lenovo ThinkCentre Tiny (M920q/M720q)") ? [11, 37.0, 179.0, 183.0, 8.0, 4.0, 6.8, 2.8, 0.0, 198.0, 0, 0.0, 0, 0, 0] :
    (name == "Minisforum MS-01 Workstation") ? [12, 48.0, 189.0, 196.0, 9.0, 4.5, 7.8, 3.3, 0.0, 206.0, 0, 0.0, 0, 0, 0] :
    [99, custom_width_mm, custom_depth_mm, custom_height_mm, custom_left_plenum_mm, custom_right_plenum_mm,
     max(0.0, custom_left_plenum_mm - 1.2), max(0.0, custom_right_plenum_mm - 1.2),
     0.0, max(158.0, custom_depth_mm + 16.0), custom_open_bottom_throat ? 1 : 0, 0.0,
     custom_upper_deck ? 1 : 0, 0, 0];

function blade_in_w(p) =
    (p[8] > 0) ? (
        (p[0] == 3) ? max(p[8] - 2 * WALL_T, p[1] + 1.4) : (p[8] - 2 * WALL_T)
    ) : (
        let(sw = p[1] * (petg_shrinkage_pct / 100.0),
            clear_w = p[1] + 1.2 + extra_device_clearance_mm + sw)
        round((clear_w + p[4] + p[5]) * 100) / 100
    );

function blade_w(p) =
    (p[8] > 0) ? p[8] : round((blade_in_w(p) + 2 * WALL_T) * 100) / 100;

function resolved_depth(p) =
    (rack_depth_override_mm > 0) ? rack_depth_override_mm : max(p[9], p[2] + 16.0);

function stud_x_offset(bw) = round(bw * 0.26 * 100) / 100;

function sum_blade_widths(plist, i = 0) =
    (i >= len(plist)) ? 0.0 : (blade_w(plist[i]) + sum_blade_widths(plist, i + 1));

function sum_up_to(plist, count, i = 0) =
    (i >= count || i >= len(plist)) ? 0.0 : (blade_w(plist[i]) + sum_up_to(plist, count, i + 1));

function sum_list(v, i = 0) =
    (i >= len(v)) ? 0.0 : (v[i] + sum_list(v, i + 1));

function sum_list_up_to(vals, count, i = 0) =
    (i >= count || i >= len(vals)) ? 0.0 : (vals[i] + sum_list_up_to(vals, count, i + 1));

function max_resolved_depth(plist, i = 0) =
    (i >= len(plist)) ? 158.0 :
    (i == len(plist) - 1) ? resolved_depth(plist[i]) :
    max(resolved_depth(plist[i]), max_resolved_depth(plist, i + 1));

function partition_groups(plist, max_span, idx = 0, cur = [], cur_w = 0.0) =
    (idx >= len(plist))
        ? ((len(cur) > 0) ? [cur] : [])
        : let(bw = blade_w(plist[idx]))
          (len(cur) > 0 && cur_w + bw > max_span)
              ? concat([cur], partition_groups(plist, max_span, idx, [], 0.0))
              : partition_groups(plist, max_span, idx + 1, concat(cur, [plist[idx]]), cur_w + bw);

function group_fan_cap(grp) =
    (!enable_fan_drawer || sum_blade_widths(grp) < FAN_SIZE + 8.0)
        ? 0
        : floor(sum_blade_widths(grp) / (FAN_SIZE + 8.0));

function prior_fan_caps(groups, g_idx, i = 0) =
    (i >= g_idx || i >= len(groups)) ? 0 : (group_fan_cap(groups[i]) + prior_fan_caps(groups, g_idx, i + 1));

function group_fan_count(groups, g_idx) =
    let(cap = group_fan_cap(groups[g_idx]))
    (target_fans < 0) ? cap :
    (target_fans == 0) ? 0 :
    max(0, min(cap, target_fans - prior_fan_caps(groups, g_idx)));

// 2D chamfered rectangle polygon centered at (0,0)
module chamfered_rect_2d(w, d, bev) {
    hw = w / 2;
    hd = d / 2;
    b = min(bev, min(hw, hd) * 0.45);
    polygon([
        [-hw + b, -hd], [hw - b, -hd],
        [hw, -hd + b], [hw, hd - b],
        [hw - b, hd], [-hw + b, hd],
        [-hw, hd - b], [-hw, -hd + b]
    ]);
}

// Clipped 45-deg teardrop 2D profile (axis Z, crown pointing toward +Y or -Y)
module teardrop_2d(diam, relief, dir_sign) {
    r = diam / 2;
    if (relief <= 0.001) {
        circle(r = r);
    } else {
        s = r / sqrt(2);
        roof_h = min(r + relief, r * sqrt(2) - 0.05);
        fw = max(0.05, r * sqrt(2) - roof_h);
        union() {
            circle(r = r);
            polygon([
                [-s, dir_sign * s],
                [-fw, dir_sign * roof_h],
                [fw, dir_sign * roof_h],
                [s, dir_sign * s],
                [0, 0]
            ]);
        }
    }
}

// Horizontal slotted hollow LEGO snap-stud along +X with 45-deg tip lead-in + D-flat relief
module horizontal_slotted_stud(od, id_h, len, slot_w, dflat, flat_axis) {
    r_o = od / 2;
    r_i = id_h / 2;
    ch = min(0.50, len * 0.35);
    body_l = max(0.4, len - ch);
    keep_half = r_o - dflat;

    intersection() {
        rotate([0, 90, 0]) {
            difference() {
                union() {
                    cylinder(r = r_o, h = body_l);
                    translate([0, 0, body_l])
                        cylinder(r1 = r_o, r2 = max(r_i + 0.35, r_o - ch), h = ch);
                }
                translate([0, 0, -0.5]) cylinder(r = r_i, h = len + 1.0);
                translate([-(od + 2)/2, -slot_w/2, -0.5]) cube([od + 2, slot_w, len + 1.0]);
            }
        }
        if (dflat > 0.001) {
            if (flat_axis == "Y") {
                translate([len/2, 0, 0]) cube([len + 2, 2 * keep_half, od + 2], center = true);
            } else {
                translate([len/2, 0, 0]) cube([len + 2, od + 2, 2 * keep_half], center = true);
            }
        }
    }
}

// Hexagonal honeycomb lattice cutter in XY plane extruded along Z
module hex_grid_cutter(span_x, span_y, depth_z, pitch, rad) {
    max_ap = max(1.5, (pitch - 1.8) / 2);
    safe_r = min(rad, max_ap / 0.8660254);
    dx = pitch * 0.8660254;
    dy = pitch;
    nx = max(1, floor(span_x / dx) + 1);
    ny = max(1, floor(span_y / dy) + 1);

    intersection() {
        translate([-span_x/2, -span_y/2, -depth_z/2])
            cube([span_x, span_y, depth_z]);
        linear_extrude(height = depth_z, center = true) {
            for (ix = [-nx : nx]) {
                for (iy = [-ny : ny]) {
                    px = ix * dx;
                    py = iy * dy + ((abs(ix) % 2 == 1) ? dy/2 : 0);
                    if (abs(px) <= span_x/2 + safe_r && abs(py) <= span_y/2 + safe_r) {
                        translate([px, py]) circle(r = safe_r, $fn = 6);
                    }
                }
            }
        }
    }
}

// Side-wall honeycomb cutter (YZ span extruded along X)
module side_wall_hex_cutter(y_span, z_span, x_depth, pitch, rad) {
    rotate([0, 90, 0])
        hex_grid_cutter(z_span, y_span, x_depth, pitch, rad);
}

// 45-deg front arch taper inside front wall
module front_arch_taper(in_w, arch_d, z_min, z_max) {
    hw = in_w / 2;
    hw_top = max(0.5, hw - arch_d);
    translate([0, 0, z_min])
        linear_extrude(height = z_max - z_min)
            polygon([[-hw, 0], [hw, 0], [hw_top, -arch_d], [-hw_top, -arch_d]]);
}

// Mac mini M4/M5/M6 V2 retracted PiP trigger
module mac_pip_trigger(in_w) {
    z_c = 21.12;
    trig_h = 6.0;
    wall_x = in_w / 2;
    x0 = 27.80; y0 = 67.50;
    x1 = wall_x + 1.20; y1 = 56.50;
    dx = x1 - x0; dy = y1 - y0;
    slen = sqrt(dx*dx + dy*dy);
    nx = (-dy / slen) * 0.45;
    ny = (dx / slen) * 0.45;

    translate([0, 0, z_c - trig_h/2])
        linear_extrude(height = trig_h) {
            polygon([
                [24.80, 79.00], [26.80, 79.00], [26.80, 69.50], [28.80, 67.50],
                [28.80, 41.60], [24.20, 41.60], [24.20, 45.00], [26.80, 47.60],
                [26.80, 65.50], [24.80, 67.50]
            ]);
            polygon([
                [x0 - nx, y0 - ny], [x1 - nx, y1 - ny],
                [x1 + nx, y1 + ny], [x0 + nx, y0 + ny]
            ]);
        }
}

// Single Vertical Blade in upright rack coords (bottom at Z=0, front at -Y, rear at +Y)
module build_blade(p, rack_d, has_left_fem, has_right_male) {
    bw = blade_w(p);
    in_w = blade_in_w(p);
    rib_l = p[6];
    rib_r = p[7];
    open_throat = (p[10] == 1);
    roof_rec = p[11];
    has_upper = (p[12] == 1);
    has_trig = (p[13] == 1) && enable_mac_power_trigger;
    mid_z = (p[0] == 8 || p[0] == 13) ? 108.0 : MID_Z;

    shrink_d = p[2] * (petg_shrinkage_pct / 100.0);
    cav_d = (p[0] == 1) ? (p[2] + 4.0) :
            (p[0] == 2) ? (p[2] + 1.6) :
            (p[0] == 3) ? (rack_d - 16.0) :
            min(rack_d - 14.0, max(p[2] + 4.5 + shrink_d, rack_d - 22.0));

    slot_cx = ((-in_w/2 + rib_l) + (in_w/2 - rib_r)) / 2;
    clear_slot_w = (in_w/2 - rib_r) - (-in_w/2 + rib_l);
    top_stud_y = rack_d/2 - TOP_EDGE_INSET;
    bot_crown_rel = open_throat ? 0.10 : teardrop_crown_relief_mm;
    dx_stud = stud_x_offset(bw);
    cav_z_max = RACK_H - FLOOR_T + roof_rec;
    arch_d = max(0.0, (rack_d - cav_d)/2 - 2.0);
    y_hex_span = min(cav_d - 12.0, rack_d - 32.0);

    union() {
        difference() {
            // Outer chamfered hull
            linear_extrude(height = RACK_H)
                chamfered_rect_2d(bw, rack_d, BEVEL);

            // 4x Bottom LEGO Anti-Stud Sockets (teardrop crown points -Y = +Z_print)
            for (sx = [-dx_stud, dx_stud]) {
                for (sy = [-top_stud_y, top_stud_y]) {
                    translate([sx, sy, -0.1])
                        linear_extrude(height = TOP_STUD_H + 0.5)
                            teardrop_2d(TOP_SOCKET_ID, bot_crown_rel, -1);
                }
            }

            if (has_upper) {
                lower_h = mid_z - FLOOR_T;
                // Lower cavity
                translate([-in_w/2, -cav_d/2, FLOOR_T])
                    cube([in_w, cav_d, lower_h]);
                // Front retention bezel window
                fw = min(in_w - 4.0, max(16.0, clear_slot_w - 4.0));
                translate([-fw/2 + ((fw < in_w - 4.5) ? slot_cx : 0), -rack_d/2 - 2, FLOOR_T + 5.0])
                    cube([fw, rack_d/2 + 4, max(20.0, lower_h - 10.0)]);
                // FULL-HEIGHT rear insertion doorway
                rw = (p[0] == 1) ? (in_w - 4.0) : max(in_w - 4.0, clear_slot_w);
                rx = (rw <= in_w - 3.9) ? 0.0 : slot_cx;
                translate([-rw/2 + rx, 0, FLOOR_T])
                    cube([rw, rack_d/2 + 4, lower_h]);
                if (arch_d >= 1.5)
                    translate([0, -cav_d/2, 0]) front_arch_taper(in_w, arch_d, FLOOR_T, mid_z);

                // Side honeycombs lower
                if (p[0] == 1) {
                    difference() {
                        translate([bw/4 + 2.5, 0, FLOOR_T + lower_h/2])
                            side_wall_hex_cutter(cav_d - 6.0, lower_h - 10.0, bw/2 + 5.0, hex_pitch_mm, hex_radius_mm);
                        translate([bw/2, 56.5, 21.12]) cube([12, 12, 12], center = true);
                    }
                    translate([-(bw/4 + 2.5), 0, FLOOR_T + lower_h/2 + 12.5])
                        side_wall_hex_cutter(cav_d - 6.0, max(24.0, lower_h - 35.0), bw/2 + 5.0, hex_pitch_mm, hex_radius_mm);
                    // Mac floor plenum updraft slot
                    translate([in_w/2 - rib_r/2, 0, FLOOR_T/2])
                        cube([rib_r + 2.0, cav_d - 18.0, FLOOR_T * 3], center = true);
                } else {
                    translate([0, 0, FLOOR_T + lower_h/2])
                        side_wall_hex_cutter(y_hex_span, max(24.0, lower_h - 12.0), bw + 10.0, hex_pitch_mm, hex_radius_mm);
                }

                // Floor honeycomb
                translate([0, 0, FLOOR_T/2])
                    hex_grid_cutter(max(12.0, in_w - 4.0), cav_d - 12.0, FLOOR_T * 3, min(hex_pitch_mm, 13.5), min(hex_radius_mm, 5.8));

                // Upper deck
                uz_min = mid_z + DECK_T;
                uh = (RACK_H - FLOOR_T) - uz_min;
                translate([-in_w/2, -cav_d/2, uz_min])
                    cube([in_w, cav_d, uh]);
                ufw = min(in_w - 4.0, max(16.0, clear_slot_w - 3.0));
                translate([-ufw/2, -rack_d/2 - 2, uz_min + 5.0])
                    cube([ufw, rack_d/2 + 4, max(16.0, uh - 10.0)]);
                urw = max(in_w - 4.0, clear_slot_w);
                translate([-urw/2, 0, uz_min])
                    cube([urw, rack_d/2 + 4, uh]);
                if (arch_d >= 1.5)
                    translate([0, -cav_d/2, 0]) front_arch_taper(in_w, arch_d, uz_min, RACK_H - FLOOR_T);
                translate([0, 0, uz_min + uh/2])
                    side_wall_hex_cutter(y_hex_span, max(18.0, uh - 10.0), bw + 10.0, min(hex_pitch_mm, 13.5), min(hex_radius_mm, 5.8));

                // Mid-shelf honeycomb (+ Mac rear-right NVMe exhaust shield)
                difference() {
                    translate([0, 0, mid_z + DECK_T/2])
                        hex_grid_cutter(max(12.0, in_w - 4.0), cav_d - 12.0, 12.0, min(hex_pitch_mm, 13.5), min(hex_radius_mm, 5.8));
                    if (p[0] == 1)
                        translate([in_w/2 - 12.0, cav_d/4, mid_z + DECK_T/2]) cube([26.0, cav_d/2, 16.0], center = true);
                }
                // Top roof honeycomb
                translate([0, 0, RACK_H - FLOOR_T/2])
                    hex_grid_cutter(max(12.0, in_w - 4.0), cav_d - 12.0, FLOOR_T * 3, min(hex_pitch_mm, 13.5), min(hex_radius_mm, 5.8));
            } else {
                // Full-height single-bay blade
                translate([-in_w/2, -cav_d/2, FLOOR_T])
                    cube([in_w, cav_d, cav_z_max - FLOOR_T]);

                if (open_throat) {
                    throat_d = min(p[2] + 2.5, rack_d - 2 * TOP_EDGE_INSET - 6.95);
                    translate([-in_w/2, -throat_d/2, -2.0])
                        cube([in_w, throat_d, FLOOR_T + 2.0 + EPS]);
                    io_w = max(14.0, in_w - 4.0);
                    translate([-io_w/2, -(rack_d + 10)/2, 9.5])
                        cube([io_w, rack_d + 10, MID_Z - 12.0]);
                    uz_min = MID_Z + DECK_T;
                    uh = (RACK_H - FLOOR_T) - uz_min;
                    translate([-io_w/2, -(rack_d + 10)/2, uz_min + 5.0])
                        cube([io_w, rack_d + 10, max(16.0, uh - 10.0)]);
                } else {
                    fw = min(in_w - 3.0, max(16.0, clear_slot_w - 3.0));
                    fh = min(RACK_H - 2 * FLOOR_T - 10.0, max(p[3] - 6.0, 120.0));
                    translate([-fw/2 + ((fw < in_w - 3.5) ? slot_cx : 0), -rack_d/2 - 2, FLOOR_T + 5.0])
                        cube([fw, rack_d/2 + 4, fh]);

                    rw = min(in_w, (rib_l == 0 && rib_r == 0) ? max(in_w - 2.0, clear_slot_w) : max(in_w - 4.0, clear_slot_w));
                    rh = min(RACK_H - 2 * FLOOR_T, max(p[3] + 6.0, RACK_H - 2 * FLOOR_T - 4.0));
                    rx = (rw >= in_w - 0.5) ? 0.0 : slot_cx;
                    translate([-rw/2 + rx, 0, FLOOR_T])
                        cube([rw, rack_d/2 + 4, rh]);
                }

                // Side honeycombs
                lh = MID_Z - FLOOR_T;
                translate([0, 0, FLOOR_T + lh/2])
                    side_wall_hex_cutter(y_hex_span, max(24.0, lh - 10.0), bw + 10.0, hex_pitch_mm, hex_radius_mm);
                uz_min = MID_Z + DECK_T;
                uh = (RACK_H - FLOOR_T) - uz_min;
                translate([0, 0, uz_min + uh/2])
                    side_wall_hex_cutter(y_hex_span, max(18.0, uh - 10.0), bw + 10.0, min(hex_pitch_mm, 13.5), min(hex_radius_mm, 5.8));

                if (!open_throat) {
                    translate([0, 0, FLOOR_T/2])
                        hex_grid_cutter(max(10.0, in_w - 4.0), max(24.0, cav_d - 16.0), FLOOR_T * 3, 12.5, 5.2);
                }
                translate([0, 0, RACK_H - FLOOR_T/2])
                    hex_grid_cutter(max(10.0, in_w - 4.0), max(24.0, cav_d - 14.0), FLOOR_T * 3.5, (in_w >= 40) ? 13.5 : 12.0, (in_w >= 40) ? 5.8 : 5.0);

                if (arch_d >= 1.5)
                    translate([0, -cav_d/2, 0]) front_arch_taper(in_w, min(arch_d, 6.2), FLOOR_T, RACK_H - FLOOR_T);
            }

            // Left-side 12x Anti-Ovalized Teardrop Sockets (-X face, crown points -Y)
            if (has_left_fem) {
                outer_y = rack_d/2 - 15.0;
                for (yp = [-outer_y, -22.0, 22.0, outer_y]) {
                    for (zp = [7.5, MID_Z + 2.0, RACK_H - 7.5]) {
                        translate([-bw/2 - 0.1, yp, zp])
                            rotate([0, 90, 0])
                                linear_extrude(height = SIDE_STUD_LEN + 0.4)
                                    teardrop_2d(SIDE_SOCKET_ID, teardrop_crown_relief_mm, -1);
                    }
                }
            }
        }

        // Mac floor divider wall
        if (p[0] == 1) {
            translate([in_w/2 - rib_r - 1.0 - 1.0, -(cav_d - 12)/2, 0])
                cube([2.0, cav_d - 12.0, FLOOR_T]);
        }

        // Internal guide ribs
        if (rib_l > 0.2 || rib_r > 0.2) {
            rib_d = 8.0;
            rib_z0 = has_upper ? (FLOOR_T + 6.0) : (open_throat ? 8.0 : (FLOOR_T + 4.0));
            rib_h = has_upper ? ((mid_z - FLOOR_T) - 12.0) : ((RACK_H - FLOOR_T) - rib_z0 - 6.0);
            rib_y = has_upper ? min(cav_d/2 - 11.0, 54.0) : min(cav_d/2 - 12.0, (rack_d <= 165) ? 54.0 : (rack_d/2 - 24.0));
            for (yp = [-rib_y, rib_y]) {
                if (rib_l > 0.2)
                    translate([-in_w/2 - 0.4, yp - rib_d/2, rib_z0]) cube([rib_l + 0.4, rib_d, rib_h]);
                if (rib_r > 0.2) {
                    difference() {
                        translate([in_w/2 - rib_r, yp - rib_d/2, rib_z0]) cube([rib_r + 0.4, rib_d, rib_h]);
                        if (has_trig && yp > 0)
                            translate([in_w/2 - rib_r/2, yp, 21.12]) cube([rib_r + 2.0, rib_d + 4.0, 13.0], center = true);
                    }
                }
            }
        }

        if (has_trig) mac_pip_trigger(in_w);

        // Right-side 12x D-flat Slotted Horizontal LEGO Studs (+X face)
        if (has_right_male) {
            outer_y = rack_d/2 - 15.0;
            for (yp = [-outer_y, -22.0, 22.0, outer_y]) {
                for (zp = [7.5, MID_Z + 2.0, RACK_H - 7.5]) {
                    translate([bw/2 - EPS, yp, zp])
                        horizontal_slotted_stud(SIDE_STUD_OD, SIDE_STUD_ID, SIDE_STUD_LEN + EPS, SIDE_SLOT_W, stud_dflat_relief_mm, "Y");
                }
            }
        }
    }
}

// Modular Legged Updraft Plinth (supports arbitrary N presets and K fans side-by-side)
module build_plinth(presets_list, rack_d, has_left_fem, has_right_male, req_fans = -1) {
    n = len(presets_list);
    total_w = sum_blade_widths(presets_list);

    max_cap = (!enable_fan_drawer || total_w < FAN_SIZE + 8.0) ? 0 : floor(total_w / (FAN_SIZE + 8.0));
    n_fans = (req_fans < 0) ? max_cap : min(req_fans, max_cap);
    leg_x_w = (total_w >= 80.0) ? 20.0 : max(7.5, min(14.0, total_w * 0.23));
    top_stud_y = rack_d/2 - TOP_EDGE_INSET;
    slot_h = FAN_THK + 0.8;

    union() {
        difference() {
            linear_extrude(height = PLINTH_H)
                chamfered_rect_2d(total_w, rack_d, BEVEL);

            // Side-to-side under-chassis arch
            y_span = rack_d - 2 * LEG_D;
            translate([-(total_w + 10)/2, 0, 0])
                rotate([90, 0, 90])
                    linear_extrude(height = total_w + 10)
                        polygon([[-y_span/2, -0.5], [-y_span/2 + 8, LEG_H], [y_span/2 - 8, LEG_H], [y_span/2, -0.5]]);

            // Front-to-back under-chassis arch
            x_span = total_w - 2 * leg_x_w;
            if (x_span > 8.0) {
                haunch = min(6.0, x_span / 3);
                translate([0, (rack_d + 10)/2, 0])
                    rotate([90, 0, 0])
                        linear_extrude(height = rack_d + 10)
                            polygon([[-x_span/2, -0.5], [-x_span/2 + haunch, LEG_H], [x_span/2 - haunch, LEG_H], [x_span/2, -0.5]]);
            }

            if (n_fans >= 1) {
                slot_w = FAN_SIZE + 1.6;
                slot_len = rack_d/2 + FAN_SIZE/2 + 1.0 + 5.0;
                hp = FAN_HOLE_PITCH / 2;
                translate([0, 0, LEG_H + 21.5])
                    side_wall_hex_cutter(rack_d - 22.0, 21.0, total_w + 10.0, 11.0, 4.6);
                translate([-(total_w - 10)/2, -(rack_d - 18)/2, LEG_H + 28.8])
                    cube([total_w - 10.0, rack_d - 18.0, 12.0]);

                for (fi = [0 : n_fans - 1]) {
                    fx = (n_fans == 1) ? 0.0 : (-total_w/2 + (total_w / n_fans) * (fi + 0.5));
                    translate([fx - slot_w/2, -rack_d/2 - 4.0, LEG_H + 3.0])
                        cube([slot_w, slot_len, slot_h]);
                    translate([fx - (slot_w - 6)/2, rack_d/2 - 20.0, LEG_H + 3.5])
                        cube([slot_w - 6, max(40.0, rack_d/2 - FAN_SIZE/2 + 16), slot_h - 1.0]);
                    // Elevated fan intake bore + hex
                    intersection() {
                        translate([fx, 0, LEG_H - 2]) cylinder(r = 57.0, h = 10.0);
                        translate([fx, 0, LEG_H + 1.5]) hex_grid_cutter(116.0, 116.0, 10.0, 13.5, 5.8);
                    }
                    // 4x Noctua 105x105mm mounting bores
                    for (dx = [-hp, hp]) for (dy = [-hp, hp])
                        translate([fx + dx, dy, -2]) cylinder(r = FAN_HOLE_DIA/2, h = PLINTH_H + 6);
                }
            } else {
                tw = max(10.0, total_w - 8.0);
                translate([-tw/2, -(rack_d + 10)/2, LEG_H + 3.0])
                    cube([tw, rack_d + 10.0, slot_h]);
                translate([0, 0, LEG_H + 21.5])
                    side_wall_hex_cutter(rack_d - 22.0, 21.0, total_w + 10.0, 11.0, 4.6);
                translate([0, 0, PLINTH_H - 4.0])
                    hex_grid_cutter(max(8.0, total_w - 8.0), rack_d - 36.0, 16.0, 11.5, 4.8);
                translate([0, 0, LEG_H + 2.0])
                    hex_grid_cutter(max(8.0, total_w - 8.0), rack_d - 58.0, 12.0, 11.5, 4.8);
            }

            // Left female teardrop sockets (+Z crown)
            if (has_left_fem) {
                outer_y = rack_d/2 - 15.0;
                for (yp = [-outer_y, -22.0, 22.0, outer_y]) {
                    translate([-total_w/2 - 0.1, yp, LEG_H + 5.5])
                        rotate([90, 0, 90])
                            linear_extrude(height = SIDE_STUD_LEN + 0.4)
                                teardrop_2d(SIDE_SOCKET_ID, teardrop_crown_relief_mm, 1);
                }
                for (yp = [-outer_y, outer_y]) {
                    translate([-total_w/2 - 0.1, yp, PLINTH_H - 6.0])
                        rotate([90, 0, 90])
                            linear_extrude(height = SIDE_STUD_LEN + 0.4)
                                teardrop_2d(SIDE_SOCKET_ID, teardrop_crown_relief_mm, 1);
                }
            }
        }

        // Top LEGO studs aligned to each mounted blade
        for (idx = [0 : n - 1]) {
            p_i = presets_list[idx];
            bw_i = blade_w(p_i);
            cx_i = -total_w/2 + sum_up_to(presets_list, idx) + bw_i/2;
            dx_i = stud_x_offset(bw_i);
            for (sx = [cx_i - dx_i, cx_i + dx_i]) {
                for (sy = [-top_stud_y, top_stud_y]) {
                    translate([sx, sy, PLINTH_H - EPS])
                        difference() {
                            union() {
                                cylinder(r = TOP_STUD_OD/2, h = TOP_STUD_H - 0.45 + EPS);
                                translate([0, 0, TOP_STUD_H - 0.45 + EPS])
                                    cylinder(r1 = TOP_STUD_OD/2, r2 = max(TOP_STUD_ID/2 + 0.3, TOP_STUD_OD/2 - 0.45), h = 0.45);
                            }
                            translate([0, 0, -0.5]) cylinder(r = TOP_STUD_ID/2, h = TOP_STUD_H + 1.5);
                            translate([-(TOP_STUD_OD+2)/2, -SIDE_SLOT_W/2, -0.5]) cube([TOP_STUD_OD+2, SIDE_SLOT_W, TOP_STUD_H + 1.5]);
                        }
                }
            }
            // Seating ledges for open-bottom-throat blades
            if (p_i[10] == 1) {
                ly = min(rack_d/2 - 16.0, p_i[2]/2 - 8.0);
                lw = max(12.0, bw_i - 8.0);
                for (yp = [-ly, ly])
                    translate([cx_i - lw/2, yp - 4.0, LEG_H + 28.8]) cube([lw, 8.0, 1.0]);
            }
        }

        // Internal boundary pads for 2+ bay fan plinth
        if (n_fans >= 1 && n >= 2) {
            for (idx = [0 : n - 2]) {
                bx_bound = -total_w/2 + sum_up_to(presets_list, idx + 1);
                for (yp = [-rack_d/2 + 12.0, rack_d/2 - 12.0]) {
                    translate([bx_bound - 5.0, yp - 11.0, LEG_H + 28.8]) cube([10.0, 22.0, 9.2]);
                }
            }
        }

        // Right male D-flat studs (+X face, upright Z flat)
        if (has_right_male) {
            outer_y = rack_d/2 - 15.0;
            for (yp = [-outer_y, -22.0, 22.0, outer_y])
                translate([total_w/2 - EPS, yp, LEG_H + 5.5])
                    horizontal_slotted_stud(SIDE_STUD_OD, SIDE_STUD_ID, SIDE_STUD_LEN + EPS, SIDE_SLOT_W, stud_dflat_relief_mm, "Z");
            for (yp = [-outer_y, outer_y])
                translate([total_w/2 - EPS, yp, PLINTH_H - 6.0])
                    horizontal_slotted_stud(SIDE_STUD_OD, SIDE_STUD_ID, SIDE_STUD_LEN + EPS, SIDE_SLOT_W, stud_dflat_relief_mm, "Z");
        }
    }
}

// CAL-02 Calibration & Ovalization Coupon
module build_cal02_coupon() {
    w = 60.0; d = 35.0; h = 28.0;
    union() {
        difference() {
            union() {
                translate([-w/2, -d/2, 0]) cube([32.0, d, h]);
                translate([2.0, -10.0, 0]) cube([28.0, 20.0, FLOOR_T]);
                translate([w/2 - WALL_T, -10.0, 0]) cube([WALL_T, 20.0, h]);
            }
            translate([-w/2 + WALL_T, -(d - 2*FLOOR_T)/2, FLOOR_T])
                cube([32.0 - 2*WALL_T, d - 2*FLOOR_T, h + 2]);
            translate([3.2, -6.3, -1.0]) cube([21.8, 12.6, FLOOR_T + 2]);
            // 3 side teardrop sockets (tight/nominal/loose)
            for (spec = [[-10.8, SIDE_STUD_OD + 0.15], [0.0, SIDE_STUD_OD + 0.33], [10.8, SIDE_STUD_OD + 0.50]]) {
                translate([-w/2 - 0.1, spec[0], 16.5])
                    rotate([90, 0, 90])
                        linear_extrude(height = SIDE_STUD_LEN + 0.35)
                            teardrop_2d(spec[1], teardrop_crown_relief_mm, 1);
            }
            // 3 foot teardrop sockets
            for (spec = [[-22.5, TOP_STUD_OD + 0.15], [-14.0, TOP_STUD_OD + 0.33], [-5.5, TOP_STUD_OD + 0.50]]) {
                translate([spec[0], -d/2 - 0.1, 16.5])
                    rotate([-90, 0, 0])
                        linear_extrude(height = TOP_STUD_H + 0.4)
                            teardrop_2d(spec[1], teardrop_crown_relief_mm, -1);
            }
        }
        // Cones & bridge torture test
        for (cx = [-20.5, -7.5]) {
            translate([cx, -6.8, FLOOR_T]) cylinder(r1 = 2.8, r2 = 0.5, h = h - FLOOR_T);
            translate([cx, 6.8, FLOOR_T]) cylinder(r = 1.9, h = h - FLOOR_T);
        }
        translate([-14.0, 6.8, h - 0.9]) cube([16.8, 2.6, 1.8], center = true);
        // Mating key bar with D-flat horizontal stud + vertical stud (bottom flush at Z=0)
        translate([-5.0, -27.5, 0]) {
            translate([0, 0, 5.5]) cube([34.0, 12.5, 11.0], center = true);
            translate([17.0 - EPS, 0, 5.5])
                horizontal_slotted_stud(SIDE_STUD_OD, SIDE_STUD_ID, SIDE_STUD_LEN + EPS, SIDE_SLOT_W, stud_dflat_relief_mm, "Z");
            translate([-8.5, 0, 11.0 - EPS])
                difference() {
                    cylinder(r = TOP_STUD_OD/2, h = TOP_STUD_H);
                    translate([0, 0, -0.5]) cylinder(r = TOP_STUD_ID/2, h = TOP_STUD_H + 1);
                    translate([-0.7, -(TOP_STUD_OD+2)/2, -0.5]) cube([1.4, TOP_STUD_OD+2, TOP_STUD_H + 1]);
                }
        }
    }
}

module add_mouse_ears(bx, by) {
    for (sx = [-bx/2 + 4.0, bx/2 - 4.0])
        for (sy = [-by/2 + 4.0, by/2 - 4.0])
            translate([sx, sy, 0]) cylinder(r = 5.0, h = 0.40);
}

function combo_bay_names(name) =
    (name == "Flagship: Mac mini + Hades Canyon + GS308 Switch")
        ? ["Apple Mac mini M4/M5/M6", "Intel Hades Canyon NUC", "Netgear GS308 / GS108 Switch"] :
    (name == "All-Pi 5 Cluster: 5x Pi 5 + Dual NVMe (1 Fan)")
        ? ["Dual Raspberry Pi 5 (Flirc)", "Dual Raspberry Pi 5 (Flirc)", "Raspberry Pi 5 + Dual NVMe Bay"] :
    (name == "All-Mac mini LLM Cluster: 4x Mac mini + 4x NVMe (2 Fans)")
        ? ["Apple Mac mini M4/M5/M6", "Apple Mac mini M4/M5/M6", "Apple Mac mini M4/M5/M6", "Apple Mac mini M4/M5/M6"] :
    (name == "Proxmox Tiny: Mac mini + 2x Lenovo Tiny (198mm)")
        ? ["Apple Mac mini M4/M5/M6", "Lenovo ThinkCentre Tiny (M920q/M720q)", "Lenovo ThinkCentre Tiny (M920q/M720q)"] :
    (name == "Apple Creator: Mac mini + CalDigit TS4 + Dual Pi 5")
        ? ["Apple Mac mini M4/M5/M6", "CalDigit TS4 Dock", "Dual Raspberry Pi 5 (Flirc)"] :
    (name == "5-Bay Homelab: Mac + Beelink + NUC14 + TS4 + GS308 (2 Fans)")
        ? ["Apple Mac mini M4/M5/M6", "Beelink SER8 / SER9", "ASUS NUC 14 Pro (Tall)", "CalDigit TS4 Dock", "Netgear GS308 / GS108 Switch"] :
    [for (b = [bay_1_preset, bay_2_preset, bay_3_preset, bay_4_preset, bay_5_preset, bay_6_preset]) if (b != "None") b];

function blade_has_left(plist, bi) =
    let(p_b = plist[bi], auto_l = (p_b[14] == 1) ? false : ((bi > 0) && (plist[bi - 1][14] == 0)))
    (side_interlock_mode == "Auto") ? auto_l : ((side_interlock_mode == "Both Sides" || side_interlock_mode == "Left Sockets Only"));

function blade_has_right(plist, bi) =
    let(p_b = plist[bi], auto_r = (p_b[14] == 1) ? false : true)
    (side_interlock_mode == "Auto") ? auto_r : ((side_interlock_mode == "Both Sides" || side_interlock_mode == "Right Studs Only"));

module place_blade_printable(p_b, rd, hl, hr) {
    bw = blade_w(p_b);
    color("#CFD5DD") {
        translate([0, -RACK_H/2, rd/2])
            rotate([-90, 0, 0])
                build_blade(p_b, rd, hl, hr);
        if (anti_warp_mouse_ears) add_mouse_ears(bw, RACK_H);
    }
}

module place_plinth_printable(grp, rd, has_l, has_r, req_f) {
    gw = sum_blade_widths(grp);
    color("#4B525C") {
        build_plinth(grp, rd, has_l, has_r, req_f);
        if (anti_warp_mouse_ears) add_mouse_ears(gw, rd);
    }
}

// ============================= TOP-LEVEL DISPATCH ===========================
_selected_names = combo_bay_names(quick_combo);
_plist_raw = [for (b = _selected_names) get_preset(b)];
plist = (len(_plist_raw) > 0) ? _plist_raw : [get_preset("Apple Mac mini M4/M5/M6")];
rd = max_resolved_depth(plist);
groups = partition_groups(plist, max(120.0, max_bed_width_mm - 16.0));
grp_widths = [for (g = groups) sum_blade_widths(g)];
total_w = sum_blade_widths(plist);
total_fans = sum_list([for (gi = [0 : len(groups) - 1]) group_fan_count(groups, gi)]);

echo(str("CHIMNEY-BLADE Stack: ", len(plist), " Bays | ", len(groups), " Plinth Modules | ", total_fans, "x 120mm Fans | Depth ", rd, "mm | Width ", total_w, "mm | Print PETG 250C/75C"));

if (export_mode == "Print: Single Blade (Pick Bay #)") {
    bi = min(max(0, bay_to_print - 1), len(plist) - 1);
    p_b = plist[bi];
    hl = blade_has_left(plist, bi);
    hr = blade_has_right(plist, bi);
    if (orient_for_printing) {
        place_blade_printable(p_b, rd, hl, hr);
    } else {
        color("#CFD5DD") build_blade(p_b, rd, hl, hr);
    }
} else if (export_mode == "Print: Single Plinth (Pick Plinth #)") {
    g_idx = min(max(0, plinth_to_print - 1), len(groups) - 1);
    place_plinth_printable(groups[g_idx], rd, (g_idx > 0), true, group_fan_count(groups, g_idx));
} else if (export_mode == "Print: All Blades Flat on Bed (Split in Slicer)") {
    gap = 15.0;
    row_w = total_w + gap * max(0, len(plist) - 1);
    for (bi = [0 : len(plist) - 1]) {
        p_b = plist[bi];
        bw = blade_w(p_b);
        bx = -row_w/2 + sum_up_to(plist, bi) + bi * gap + bw/2;
        translate([bx, 0, 0])
            place_blade_printable(p_b, rd, blade_has_left(plist, bi), blade_has_right(plist, bi));
    }
} else if (export_mode == "Print: All Plinths Flat on Bed (Split in Slicer)") {
    gap = 16.0;
    row_w = total_w + gap * max(0, len(groups) - 1);
    for (gi = [0 : len(groups) - 1]) {
        gw = grp_widths[gi];
        gx = -row_w/2 + sum_list_up_to(grp_widths, gi) + gi * gap + gw/2;
        translate([gx, 0, 0])
            place_plinth_printable(groups[gi], rd, (gi > 0), true, group_fan_count(groups, gi));
    }
} else if (export_mode == "Print: Complete Kit Flat on Bed (Split in Slicer)") {
    b_gap = 15.0;
    b_row_w = total_w + b_gap * max(0, len(plist) - 1);
    y_blades = RACK_H/2 + 12.0;
    for (bi = [0 : len(plist) - 1]) {
        p_b = plist[bi];
        bw = blade_w(p_b);
        bx = -b_row_w/2 + sum_up_to(plist, bi) + bi * b_gap + bw/2;
        translate([bx, y_blades, 0])
            place_blade_printable(p_b, rd, blade_has_left(plist, bi), blade_has_right(plist, bi));
    }
    p_gap = 16.0;
    p_row_w = total_w + p_gap * max(0, len(groups) - 1);
    y_plinths = -rd/2 - 12.0;
    for (gi = [0 : len(groups) - 1]) {
        gw = grp_widths[gi];
        gx = -p_row_w/2 + sum_list_up_to(grp_widths, gi) + gi * p_gap + gw/2;
        translate([gx, y_plinths, 0])
            place_plinth_printable(groups[gi], rd, (gi > 0), true, group_fan_count(groups, gi));
    }
} else if (export_mode == "Print: PETG Calibration Coupon (CAL-02)") {
    color("#CFD5DD") build_cal02_coupon();
} else {
    // Preview Only: Assembled Rack (DO NOT PRINT)
    for (gi = [0 : len(groups) - 1]) {
        gw = grp_widths[gi];
        gx = -total_w/2 + sum_list_up_to(grp_widths, gi) + gw/2;
        color((gi % 2 == 0) ? "#4B525C" : "#5A6270")
            translate([gx, 0, 0])
                build_plinth(groups[gi], rd, (gi > 0), true, group_fan_count(groups, gi));
    }
    for (bi = [0 : len(plist) - 1]) {
        p_b = plist[bi];
        bw = blade_w(p_b);
        bx = -total_w/2 + sum_up_to(plist, bi) + bw/2;
        color("#CFD5DD")
            translate([bx, 0, PLINTH_H])
                build_blade(p_b, rd, blade_has_left(plist, bi), blade_has_right(plist, bi));
    }
}
