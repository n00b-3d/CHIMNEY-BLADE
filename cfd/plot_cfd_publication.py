"""
Generates 300 DPI publication-grade CFD thermal & airflow comparison charts from
OpenFOAM v1912 `openfoam_metrics.json` and slice `.raw` outputs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np


def _load_raw_scalar(path: Path):
    pts, vals = [], []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        p = line.split()
        pts.append((float(p[0]) * 1e3, float(p[2]) * 1e3))
        vals.append(float(p[3]))
    return np.array(pts), np.array(vals)


def _load_raw_vector(path: Path):
    pts, us, ws = [], [], []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        p = line.split()
        pts.append((float(p[0]) * 1e3, float(p[2]) * 1e3))
        us.append(float(p[3]))
        ws.append(float(p[5]))
    return np.array(pts), np.array(us), np.array(ws)


def plot_thermal_panels(manifest_path: Path, results_dir: Path, out_png: Path, title_suptitle: str):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    metrics = json.loads((results_dir / "openfoam_metrics.json").read_text(encoding="utf-8"))
    mode_keys = list(metrics["modes"].keys())

    rbb = manifest["rack_bbox_mm"]
    x_min = rbb[0] - 8.0
    x_max = rbb[1] + 8.0
    z_min, z_max = 0.0, 285.0
    gx, gz = np.meshgrid(np.linspace(x_min, x_max, 240), np.linspace(z_min, z_max, 340))

    mode_titles = {
        "mode1_no_fan": "Mode 1: Passive (No Fan)\n(Empty Plinth Drawer + Internal Blowers)",
        "mode2_fan_off": "Mode 2: NF-A12x25 Installed, OFF\n(0 RPM Locked Rotor + 4-Way Hex Bypass)",
        "mode3_fan_on_a12x25_5v": "Mode 3: Noctua NF-A12x25 5V ON\n(Cybenetics 56.6 CFM / 20.3 Pa P-Q Curve)",
    }

    n_panels = len(mode_keys)
    fig, axes = plt.subplots(1, n_panels, figsize=(6.5 * n_panels, 8.2), dpi=300, constrained_layout=True)
    if n_panels == 1:
        axes = [axes]
    fig.patch.set_facecolor("#0F141C")

    im = None
    for ax, mkey in zip(axes, mode_keys):
        m = metrics["modes"][mkey]
        mdir = results_dir / mkey
        pts_t, t_k = _load_raw_scalar(mdir / "T_xz_mid.raw")
        pts_u, ux, uz = _load_raw_vector(mdir / "U_xz_mid.raw")

        tri_t = mtri.Triangulation(pts_t[:, 0], pts_t[:, 1])
        t_grid = np.ma.filled(mtri.LinearTriInterpolator(tri_t, t_k - 273.15)(gx, gz), 24.0)
        tri_u = mtri.Triangulation(pts_u[:, 0], pts_u[:, 1])
        u_grid = np.ma.filled(mtri.LinearTriInterpolator(tri_u, ux)(gx, gz), 0.0)
        w_grid = np.ma.filled(mtri.LinearTriInterpolator(tri_u, uz)(gx, gz), 0.0)

        for d in manifest["devices"]:
            x0, x1, _, _, z0, z1 = d["bbox_mm"]
            mask = (gx >= x0) & (gx <= x1) & (gz >= z0) & (gz <= z1)
            u_grid[mask] = 0.0
            w_grid[mask] = 0.0

        ax.set_facecolor("#131924")
        im = ax.contourf(gx, gz, t_grid, levels=np.linspace(24.0, 75.0, 45), cmap="inferno", extend="both")

        speed = np.hypot(u_grid, w_grid)
        lw = 0.65 + 1.45 * (speed / max(float(np.max(speed)), 0.3))
        ax.streamplot(gx[0, :], gz[:, 0], u_grid, w_grid, color="#7CE8FF", linewidth=lw, density=1.25, arrowsize=0.95)

        for d in manifest["devices"]:
            p = d["patch"]
            dm = m["devices"][p]
            x0, x1, _, _, z0, z1 = d["bbox_mm"]
            bw, bh = x1 - x0, z1 - z0
            if d.get("has_blower"):
                lbl = (
                    f"{d['id']}\n({d['tdp_watts']:.0f}W)\n"
                    f"In {dm['t_intake_c']}°C | Exh {dm['t_exhaust_c']}°C\n"
                    f"Die {dm['t_die_c']}°C @ {dm['rpm']} RPM\n"
                    f"Shell {dm['shell_c']}°C"
                )
                col = "#E2E8F0"
            else:
                lbl = f"{d['id']}\n({d['tdp_watts']:.0f}W)\n{dm['shell_c']}°C"
                col = "#94A3B8"
            ax.add_patch(patches.Rectangle((x0, z0), bw, bh, linewidth=1.6, edgecolor=col, facecolor=(0.10, 0.13, 0.18, 0.78)))
            ax.text(
                x0 + bw / 2.0, z0 + bh / 2.0, lbl,
                color="white", fontsize=7.0, fontweight="bold", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="#0F172A", alpha=0.88, edgecolor=col),
            )

        fan_style = "--" if mkey == "mode1_no_fan" else "-"
        fan_col = "#22C55E" if "fan_on" in mkey else "#F59E0B"
        fan_xs = manifest.get("fan_x_centers_mm", [0.0])
        per_fan = m.get("q_per_fan_cfm", [m["q_fan_cfm"]])
        for fi, fx in enumerate(fan_xs):
            ax.add_patch(patches.Rectangle((fx - 60.0, 21.0), 120.0, 25.8, linewidth=1.6, linestyle=fan_style, edgecolor=fan_col, facecolor="none"))
            q_i = per_fan[fi] if fi < len(per_fan) else m["q_fan_cfm"]
            fan_lbl = (
                f"Empty Drawer ({q_i:.1f} CFM)"
                if mkey == "mode1_no_fan"
                else (
                    f"NF-A12x25 OFF ({q_i:.1f} CFM)"
                    if mkey == "mode2_fan_off"
                    else f"NF-A12x25 #{fi+1} ON: {q_i:.1f} CFM"
                )
            )
            ax.text(
                fx, 33.9, fan_lbl,
                color=fan_col, fontsize=7.0 if len(fan_xs) == 1 else 6.3, fontweight="bold", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.2", facecolor="#0F172A", alpha=0.90, edgecolor=fan_col),
            )
        ax.text(
            0.5 * (x_min + x_max), 274.5,
            f"Chimney Peak: {m['v_chimney_peak_ms']:.2f} m/s | Plenum +{m['p_plenum_pa']:.2f} Pa",
            color="#7CE8FF", fontsize=8.0, fontweight="bold", ha="center", va="bottom",
        )

        ax.set_title(mode_titles.get(mkey, mkey), color="white", fontsize=10.5, fontweight="bold", pad=16)
        ax.set_xlabel("Rack Width X (mm) [Y=0 Midplane Slice]", color="#CBD5E1", fontsize=8.5)
        if ax == axes[0]:
            ax.set_ylabel("Elevation Z (mm) [0..18 Legs | 18..56 Plinth | 56..272 Blades]", color="#CBD5E1", fontsize=8.8)
        ax.tick_params(colors="#94A3B8", labelsize=8.2)
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(z_min, z_max)
        for sp in ax.spines.values():
            sp.set_color("#334155")

    cbar = fig.colorbar(im, ax=list(axes), shrink=0.88, pad=0.015)
    cbar.set_label("3D OpenFOAM Air Temperature (°C) [Ambient = 24.0°C]", color="white", fontsize=9.5, fontweight="bold")
    cbar.ax.tick_params(colors="#CBD5E1", labelsize=8.5)
    fig.suptitle(title_suptitle, color="white", fontsize=12.5, fontweight="bold")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)


def plot_thermal_margins(results_dir: Path, out_png: Path):
    metrics = json.loads((results_dir / "openfoam_metrics.json").read_text(encoding="utf-8"))
    modes = ["mode1_no_fan", "mode2_fan_off", "mode3_fan_on_a12x25_5v"]
    labels = ["Mode 1\nNo Fan", "Mode 2\nFan OFF", "Mode 3\nNoctua 5V ON"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=300, constrained_layout=True)
    fig.patch.set_facecolor("#0F141C")

    # Left: Component & Intake Temperatures vs PLA HDT (55 C) & PETG HDT (75 C)
    x = np.arange(len(modes))
    width = 0.18
    devs = list(metrics["modes"][modes[0]]["devices"].keys())
    colors = ["#38BDF8", "#F97316", "#A78BFA", "#34D399", "#FBBF24"]
    ax1.set_facecolor("#131924")
    for i, p in enumerate(devs):
        vals = [metrics["modes"][m]["devices"][p]["shell_c"] for m in modes]
        ax1.bar(x + (i - (len(devs) - 1) / 2.0) * width, vals, width, label=p, color=colors[i % len(colors)])
    ax1.axhline(55.0, color="#EF4444", linestyle="--", linewidth=1.6, label="PLA HDT (~55°C — DO NOT USE)")
    ax1.axhline(75.0, color="#22C55E", linestyle="-.", linewidth=1.6, label="PETG Safe Limit (~75°C)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, color="white", fontsize=9)
    ax1.set_ylabel("Steady Chassis Surface Temp (°C)", color="#CBD5E1", fontsize=9.5)
    ax1.set_title("Hardware Surface Temps vs Filament HDT", color="white", fontsize=11, fontweight="bold")
    ax1.set_ylim(20, 85)
    ax1.tick_params(colors="#94A3B8")
    ax1.legend(facecolor="#0F172A", edgecolor="#334155", labelcolor="white", fontsize=7.5, loc="upper right")

    # Right: Plenum Static Pressure (Pa) & Fan Flow (CFM)
    ax2.set_facecolor("#131924")
    ps = [metrics["modes"][m]["p_plenum_pa"] for m in modes]
    qs = [metrics["modes"][m]["q_fan_cfm"] for m in modes]
    ax2.bar(x - 0.18, ps, 0.35, label="Plenum Pressure (Pa)", color="#60A5FA")
    ax2.bar(x + 0.18, qs, 0.35, label="Updraft Flow (CFM)", color="#22C55E")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, color="white", fontsize=9)
    ax2.set_ylabel("Pa / CFM", color="#CBD5E1", fontsize=9.5)
    ax2.set_title("Plenum Static Pressure & Active Updraft Flow", color="white", fontsize=11, fontweight="bold")
    ax2.tick_params(colors="#94A3B8")
    ax2.legend(facecolor="#0F172A", edgecolor="#334155", labelcolor="white", fontsize=8.5)

    for ax in (ax1, ax2):
        for sp in ax.spines.values():
            sp.set_color("#334155")

    fig.suptitle("CHIMNEY-BLADE — Why Thermal-Safe PETG Is Mandatory (3D OpenFOAM v1912)", color="white", fontsize=12.5, fontweight="bold")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out-panels", type=Path, required=True)
    parser.add_argument("--out-margins", type=Path, default=None)
    parser.add_argument("--title", default="CHIMNEY-BLADE — 3D OpenFOAM v1912 Conjugate Thermal CFD")
    args = parser.parse_args()
    plot_thermal_panels(args.manifest, args.results, args.out_panels, args.title)
    if args.out_margins is not None:
        plot_thermal_margins(args.results, args.out_margins)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
