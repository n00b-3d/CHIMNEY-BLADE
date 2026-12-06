"""
Configuration dataclasses and catalog loaders for CHIMNEY-BLADE parametric rack generation.
All dimensions are in millimeters (mm) unless noted otherwise.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

_PKG_DIR = Path(__file__).resolve().parent


@dataclass
class PrintTolerances:
    """PETG-tuned manufacturing, shrinkage, and anti-ovalization parameters."""

    material: str = "PETG"
    wall_thickness: float = 3.6
    floor_thickness: float = 4.5
    deck_thickness: float = 4.0
    bevel_size: float = 4.0

    # Device fit & PETG shrinkage compensation
    sliding_clearance: float = 1.2          # Nominal insertion slack (0.6 mm/side)
    shrinkage_comp_pct: float = 0.35        # Applied to parametric cavity & width sizing (%)
    extra_width_clearance_mm: float = 0.8   # Extra guard against bowing/feet variation

    # LEGO-style slotted snap-clutch stud & anti-stud socket geometry
    side_stud_od: float = 9.6
    side_stud_id: float = 4.6
    side_stud_len: float = 2.6
    side_socket_id: float = 9.93            # +0.33 mm diametral (+0.165 mm radial) for PETG layer lines
    side_slot_w: float = 1.6

    top_stud_od: float = 6.4
    top_stud_id: float = 3.0
    top_stud_h: float = 3.0
    top_socket_id: float = 6.73             # +0.33 mm diametral for PETG layer lines
    top_stud_edge_inset: float = 4.4        # Y = +/-(rack_depth/2 - 4.4) = +/-74.6 mm at 158 mm depth

    # Anti-ovalization & bridge/overhang compensation for horizontally printed round features
    horizontal_crown_relief_mm: float = 0.30   # Clipped 45-deg teardrop roof apex relief (+Z_print)
    horizontal_stud_flat_mm: float = 0.25      # Top/bottom D-flat shaved off horizontal studs (±Z_print)
    stud_lead_in_chamfer_mm: float = 0.50      # 45-deg lead-in chamfer on stud tips

    # Print bed limits & anti-warp helpers
    bed_max_x: float = 220.0
    bed_max_y: float = 220.0
    bed_max_z: float = 220.0
    anti_warp_mouse_ears: bool = False         # Detachable 10x0.4 mm bed-corner discs on print plates
    mouse_ear_dia: float = 10.0
    mouse_ear_height: float = 0.40


@dataclass
class UpperDeckSpec:
    enabled: bool = False
    name: str = "Upper Expansion Deck"
    width_mm: float = 16.0
    depth_mm: float = 105.0
    height_mm: float = 52.0
    tdp_watts: float = 0.0
    exhaust_shield: bool = False
    mid_shelf_z_mm: float | None = None


@dataclass
class DeviceSpec:
    """Hardware profile for one vertical compute, dock, or network blade."""

    id: str
    name: str
    width_mm: float                         # Caliper width INCLUDING rubber feet/protrusions
    depth_mm: float
    height_mm: float
    category: str = "compute"
    nominal_width_mm: float | None = None
    foot_diameter_mm: float = 0.0
    tdp_watts: float = 35.0
    left_plenum_mm: float = 6.0             # -X airflow plenum
    right_plenum_mm: float = 4.0            # +X airflow plenum
    rib_left_mm: float | None = None
    rib_right_mm: float | None = None
    fixed_blade_width_mm: float | None = None
    rack_depth_mm: float = 158.0
    load_direction: Literal["rear_slide_in", "bottom_load"] = "rear_slide_in"
    open_bottom_throat: bool = False
    roof_recess_mm: float = 0.0
    upper_deck: UpperDeckSpec = field(default_factory=UpperDeckSpec)
    pip_power_trigger: bool = False
    power_button_local_coords_mm: tuple[float, float, float] | None = None
    side_interlocks: Literal["both", "left_only", "right_only", "none"] = "both"
    rear_retention_detents: bool = False
    airflow_notes: str = ""
    notes: str = ""

    def resolved_blade_dimensions(self, tol: PrintTolerances) -> tuple[float, float, float, float]:
        """
        Returns (blade_width, internal_width, rib_left, rib_right) in mm.
        Preserves exact Flagship outer widths when `fixed_blade_width_mm` is set so
        blades remain 100% compatible with existing printed plinths.
        """
        if self.fixed_blade_width_mm is not None:
            blade_w = float(self.fixed_blade_width_mm)
            in_w = round(blade_w - 2.0 * tol.wall_thickness, 3)
            # For fixed switch bay (e.g. 36.4 mm with 29.0 mm GS308), ensure internal cavity
            # clears width_mm + 1.4 mm by locally tapering inner wall if needed
            if self.id == "netgear_gs308":
                in_w = max(in_w, round(self.width_mm + 1.4, 3))
            rib_l = float(self.rib_left_mm if self.rib_left_mm is not None else max(0.0, self.left_plenum_mm - 1.0))
            rib_r = float(self.rib_right_mm if self.rib_right_mm is not None else max(0.0, self.right_plenum_mm - 1.0))
            return blade_w, in_w, rib_l, rib_r

        shrink_w = self.width_mm * (tol.shrinkage_comp_pct / 100.0)
        clear_slot = self.width_mm + tol.sliding_clearance + tol.extra_width_clearance_mm + shrink_w
        in_w = round(clear_slot + self.left_plenum_mm + self.right_plenum_mm, 2)
        blade_w = round(in_w + 2.0 * tol.wall_thickness, 2)
        rib_l = round(self.rib_left_mm if self.rib_left_mm is not None else max(0.0, self.left_plenum_mm - 1.2), 2)
        rib_r = round(self.rib_right_mm if self.rib_right_mm is not None else max(0.0, self.right_plenum_mm - 1.2), 2)
        return blade_w, in_w, rib_l, rib_r

    def resolved_rack_depth(self, tol: PrintTolerances, rack_depth_override: float | None = None) -> float:
        if rack_depth_override is not None:
            return float(rack_depth_override)
        min_needed = self.depth_mm + 16.0
        return max(float(self.rack_depth_mm), round(min_needed, 1))

    @classmethod
    def from_dict(cls, data: dict) -> "DeviceSpec":
        ud_raw = data.get("upper_deck") or {}
        ud = UpperDeckSpec(
            enabled=bool(ud_raw.get("enabled", False)),
            name=str(ud_raw.get("name", "Upper Expansion Deck")),
            width_mm=float(ud_raw.get("width_mm", 16.0)),
            depth_mm=float(ud_raw.get("depth_mm", 105.0)),
            height_mm=float(ud_raw.get("height_mm", 52.0)),
            tdp_watts=float(ud_raw.get("tdp_watts", 0.0)),
            exhaust_shield=bool(ud_raw.get("exhaust_shield", False)),
            mid_shelf_z_mm=float(ud_raw["mid_shelf_z_mm"]) if ud_raw.get("mid_shelf_z_mm") is not None else None,
        )
        pbtn = data.get("power_button_local_coords_mm")
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            category=str(data.get("category", "compute")),
            width_mm=float(data["width_mm"]),
            nominal_width_mm=float(data["nominal_width_mm"]) if data.get("nominal_width_mm") is not None else None,
            depth_mm=float(data["depth_mm"]),
            height_mm=float(data["height_mm"]),
            foot_diameter_mm=float(data.get("foot_diameter_mm", 0.0)),
            tdp_watts=float(data.get("tdp_watts", 35.0)),
            left_plenum_mm=float(data.get("left_plenum_mm", 6.0)),
            right_plenum_mm=float(data.get("right_plenum_mm", 4.0)),
            rib_left_mm=float(data["rib_left_mm"]) if data.get("rib_left_mm") is not None else None,
            rib_right_mm=float(data["rib_right_mm"]) if data.get("rib_right_mm") is not None else None,
            fixed_blade_width_mm=float(data["fixed_blade_width_mm"]) if data.get("fixed_blade_width_mm") is not None else None,
            rack_depth_mm=float(data.get("rack_depth_mm", 158.0)),
            load_direction=str(data.get("load_direction", "rear_slide_in")),  # type: ignore[arg-type]
            open_bottom_throat=bool(data.get("open_bottom_throat", False)),
            roof_recess_mm=float(data.get("roof_recess_mm", 0.0)),
            upper_deck=ud,
            pip_power_trigger=bool(data.get("pip_power_trigger", False)),
            power_button_local_coords_mm=(float(pbtn[0]), float(pbtn[1]), float(pbtn[2])) if pbtn else None,
            side_interlocks=str(data.get("side_interlocks", "both")),  # type: ignore[arg-type]
            rear_retention_detents=bool(data.get("rear_retention_detents", False)),
            airflow_notes=str(data.get("airflow_notes", "")),
            notes=str(data.get("notes", "")),
        )


@dataclass
class RackConfig:
    rack_depth_mm: float = 158.0
    rack_height_mm: float = 216.0
    mid_shelf_z_mm: float = 138.0
    leg_height_mm: float = 18.0
    leg_depth_mm: float = 28.0
    plinth_body_height_mm: float = 38.0
    fan_size_mm: float = 120.0
    fan_thickness_mm: float = 25.0
    fan_hole_spacing_mm: float = 105.0
    fan_hole_dia_mm: float = 4.3

    @property
    def plinth_height_mm(self) -> float:
        return self.leg_height_mm + self.plinth_body_height_mm


@dataclass
class ComboSpec:
    id: str
    title: str
    description: str
    rack_depth_mm: float
    devices: list[str]
    plinth_groups: list[list[str]] | None = None
    target_fans: int | None = None


def load_hardware_catalog(path: Path | None = None) -> dict[str, DeviceSpec]:
    cfg_path = path or (_PKG_DIR / "hardware_catalog.json")
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    return {k: DeviceSpec.from_dict(v) for k, v in raw["devices"].items()}


def load_combos(path: Path | None = None) -> dict[str, ComboSpec]:
    cfg_path = path or (_PKG_DIR / "combos.json")
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    out: dict[str, ComboSpec] = {}
    for k, v in raw["combos"].items():
        tf = v.get("target_fans")
        out[k] = ComboSpec(
            id=str(v["id"]),
            title=str(v["title"]),
            description=str(v["description"]),
            rack_depth_mm=float(v["rack_depth_mm"]),
            devices=[str(d) for d in v["devices"]],
            plinth_groups=v.get("plinth_groups"),
            target_fans=int(tf) if tf is not None else None,
        )
    return out
