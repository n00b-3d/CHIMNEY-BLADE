"""
OrcaSlicer Recommended Thermal-Safe PETG Profiles & 3MF Project/Model Metadata Builders.

Embeds print-tested PETG parameters (250 C nozzle, 75 C Textured PEI, 4 arachne wall
loops, 25% gyroid infill, 5 mm outer brim / mouse ears, and per-role support rules)
into every generated `.3mf` and exports standalone OrcaSlicer JSON presets.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

PartRole = Literal["blade", "plinth_fan", "plinth_passive", "calibration", "assembly"]

ORCA_RECOMMENDED_SUMMARY = (
    "Material: Thermal-Safe PETG ONLY (NEVER PLA). "
    "Nozzle: 250 C | Textured PEI Bed: 75-80 C | Layers: 0.20 mm (0.24 mm 1st) | "
    "Walls: 4 loops (Arachne) | Infill: 25% Gyroid | Cooling: 20-35% (95% overhangs, fan OFF first 4 layers) | "
    "Small perimeters: 35 mm/s | Supports: OFF for blades/passive plinths/CAL-02, Tree(auto) 0.22 mm Z-gap for fan plinths."
)

ORCA_PROCESS_PROFILE: dict[str, object] = {
    "type": "process",
    "name": "CHIMNEY-BLADE 0.20mm Structural PETG",
    "from": "User",
    "instantiation": "true",
    "layer_height": "0.2",
    "initial_layer_print_height": "0.24",
    "line_width": "0.42",
    "outer_wall_line_width": "0.42",
    "inner_wall_line_width": "0.45",
    "initial_layer_line_width": "0.50",
    "sparse_infill_line_width": "0.45",
    "top_surface_line_width": "0.42",
    "wall_loops": "4",
    "wall_generator": "arachne",
    "detect_thin_wall": "1",
    "wall_infill_order": "inner wall/outer wall/infill",
    "sparse_infill_density": "25%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "top_shell_thickness": "1",
    "bottom_shell_layers": "5",
    "bottom_shell_thickness": "0",
    "top_surface_pattern": "monotonicline",
    "bottom_surface_pattern": "monotonic",
    "outer_wall_speed": "120",
    "inner_wall_speed": "160",
    "small_perimeter_speed": "35",
    "initial_layer_speed": "45",
    "initial_layer_infill_speed": "65",
    "sparse_infill_speed": "180",
    "internal_solid_infill_speed": "180",
    "top_surface_speed": "110",
    "bridge_speed": "25",
    "internal_bridge_speed": "40",
    "bridge_flow": "0.98",
    "internal_bridge_flow": "0.98",
    "detect_overhang_wall": "1",
    "overhang_1_4_speed": "0",
    "overhang_2_4_speed": "40",
    "overhang_3_4_speed": "20",
    "overhang_4_4_speed": "10",
    "slowdown_for_curled_perimeters": "1",
    "reduce_crossing_wall": "1",
    "elefant_foot_compensation": "0.1",
    "brim_type": "outer_only",
    "brim_width": "5",
    "brim_object_gap": "0.12",
    "seam_position": "aligned",
    "seam_slope_inner_walls": "1",
    "curr_bed_type": "Textured PEI Plate",
    "enable_support": "0",
    "support_type": "tree(auto)",
    "support_threshold_angle": "30",
    "support_top_z_distance": "0.22",
    "support_bottom_z_distance": "0.22",
    "support_interface_top_layers": "2",
    "support_interface_bottom_layers": "2",
    "support_interface_spacing": "0.2",
    "support_object_xy_distance": "0.35",
    "print_settings_id": "CHIMNEY-BLADE 0.20mm Structural PETG",
}

ORCA_FILAMENT_PROFILE: dict[str, object] = {
    "type": "filament",
    "name": "CHIMNEY-BLADE Thermal-Safe PETG (250C / 75C PEI)",
    "from": "User",
    "instantiation": "true",
    "filament_type": ["PETG"],
    "filament_settings_id": ["CHIMNEY-BLADE Thermal-Safe PETG"],
    "nozzle_temperature": ["250"],
    "nozzle_temperature_initial_layer": ["250"],
    "textured_plate_temp": ["75"],
    "textured_plate_temp_initial_layer": ["75"],
    "hot_plate_temp": ["75"],
    "hot_plate_temp_initial_layer": ["75"],
    "temperature_vitrification": ["80"],
    "fan_min_speed": ["20"],
    "fan_max_speed": ["35"],
    "overhang_fan_speed": ["95"],
    "close_fan_the_first_x_layers": ["4"],
    "slow_down_layers": ["2"],
    "filament_density": ["1.27"],
    "filament_flow_ratio": ["0.98"],
    "filament_colour": ["#CFD5DD"],
    "filament_notes": [
        "Thermal-Safe PETG ONLY (never PLA). Sustained 180W-250W mini-PC rack duty."
    ],
}


def build_3mf_project_settings(part_role: PartRole = "blade") -> dict[str, object]:
    """Builds OrcaSlicer `Metadata/project_settings.config` JSON for a `.3mf` archive."""
    cfg: dict[str, object] = {}
    for k, v in ORCA_PROCESS_PROFILE.items():
        if k not in {"type", "name", "from", "instantiation"}:
            cfg[k] = v

    # Two-slot PETG setup: Extruder 1 = Space Grey Plinth, Extruder 2 = Metallic Silver Blade
    cfg.update(
        {
            "filament_type": ["PETG", "PETG"],
            "filament_settings_id": [
                "CHIMNEY-BLADE Thermal-Safe PETG - Space Grey",
                "CHIMNEY-BLADE Thermal-Safe PETG - Metallic Silver",
            ],
            "filament_colour": ["#4B525C", "#CFD5DD"],
            "nozzle_temperature": ["250", "250"],
            "nozzle_temperature_initial_layer": ["250", "250"],
            "textured_plate_temp": ["75", "75"],
            "textured_plate_temp_initial_layer": ["75", "75"],
            "hot_plate_temp": ["75", "75"],
            "hot_plate_temp_initial_layer": ["75", "75"],
            "temperature_vitrification": ["80", "80"],
            "fan_min_speed": ["20", "20"],
            "fan_max_speed": ["35", "35"],
            "overhang_fan_speed": ["95", "95"],
            "close_fan_the_first_x_layers": ["4", "4"],
            "slow_down_layers": ["2", "2"],
            "filament_density": ["1.27", "1.27"],
            "filament_flow_ratio": ["0.98", "0.98"],
        }
    )

    if part_role == "plinth_fan":
        cfg["enable_support"] = "1"
        cfg["support_type"] = "tree(auto)"
        cfg["support_on_build_plate_only"] = "1"
    else:
        cfg["enable_support"] = "0"

    return cfg


def build_3mf_model_settings(
    objects: list[tuple[int, str, int, PartRole]],
) -> str:
    """
    Builds OrcaSlicer `Metadata/model_settings.config` XML specifying per-object
    extruder filament slot, role support rule, and plate placement.
    `objects`: list of (object_id, name, extruder_1based, part_role).
    """
    obj_blocks = []
    inst_blocks = []
    for obj_id, name, extruder, role in objects:
        sup = "1" if role == "plinth_fan" else "0"
        obj_blocks.append(
            f'  <object id="{obj_id}">\n'
            f'    <metadata key="name" value="{name}"/>\n'
            f'    <metadata key="extruder" value="{extruder}"/>\n'
            f'    <metadata key="enable_support" value="{sup}"/>\n'
            f'    <part id="1" subtype="normal_part">\n'
            f'      <metadata key="name" value="{name}"/>\n'
            f'      <metadata key="extruder" value="{extruder}"/>\n'
            f'      <metadata key="source_object_id" value="0"/>\n'
            f'      <metadata key="source_volume_id" value="0"/>\n'
            f'    </part>\n'
            f'  </object>'
        )
        inst_blocks.append(
            f'    <model_instance>\n'
            f'      <metadata key="object_id" value="{obj_id}"/>\n'
            f'      <metadata key="instance_id" value="0"/>\n'
            f'      <metadata key="identify_id" value="{obj_id}"/>\n'
            f'    </model_instance>'
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        + "\n".join(obj_blocks)
        + '\n  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value="CHIMNEY-BLADE PETG Plate"/>\n'
        '    <metadata key="locked" value="false"/>\n'
        '    <metadata key="filament_maps" value="1 2"/>\n'
        + "\n".join(inst_blocks)
        + '\n  </plate>\n'
        '  <assemble>\n'
        '  </assemble>\n'
        '</config>\n'
    )


def export_orcaslicer_profiles(out_dir: Path) -> list[Path]:
    """Writes standalone importable OrcaSlicer process and filament PETG JSON profiles."""
    out_dir.mkdir(parents=True, exist_ok=True)
    proc_path = out_dir / "OrcaSlicer_CHIMNEY_BLADE_0.20mm_PETG_process.json"
    fil_path = out_dir / "OrcaSlicer_CHIMNEY_BLADE_ThermalSafe_PETG_filament.json"
    proc_path.write_text(json.dumps(ORCA_PROCESS_PROFILE, indent=2), encoding="utf-8")
    fil_path.write_text(json.dumps(ORCA_FILAMENT_PROFILE, indent=2), encoding="utf-8")
    return [proc_path, fil_path]
