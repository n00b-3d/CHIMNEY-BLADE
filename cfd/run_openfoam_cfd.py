#!/usr/bin/env python3
"""
3D OpenFOAM v1912 Conjugate Thermal CFD Runner (snappyHexMesh + buoyantSimpleFoam)
for CHIMNEY-BLADE parametric assemblies.
Uses Cybenetics lab-measured Noctua NF-A12x25 5V P-Q curve (56.62 CFM / 20.30 Pa)
and coupled device internal blower firmware RPM curves.

Run inside Ubuntu/WSL with OpenFOAM v1912 installed:
  python3 run_openfoam_cfd.py --surfaces ./surfaces/flagship --out ./results/flagship \
      --modes mode1_no_fan mode2_fan_off mode3_fan_on_a12x25_5v
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

A12X25_5V_PQ = [
    (0.00, 20.30),
    (7.75, 17.25),
    (14.73, 14.46),
    (23.19, 14.01),
    (31.80, 12.22),
    (40.44, 9.25),
    (47.60, 5.21),
    (56.62, 0.00),
]
FAN_THICK_M = 0.0254
R_FAN_HUB = 0.02225
R_FAN_BORE = 0.0575
RHO_REF = 1.15
CP_AIR = 1005.0
T_AMB_C = 24.0
CFM_TO_M3S = 0.00047194745

if "WM_PROJECT_DIR" not in os.environ and Path("/usr/share/openfoam").exists():
    os.environ["WM_PROJECT_DIR"] = "/usr/share/openfoam"
    os.environ["FOAM_ETC"] = "/usr/share/openfoam/etc"


def interp_a12x25_5v_dp(q_cfm: float) -> float:
    if q_cfm <= A12X25_5V_PQ[0][0]:
        return A12X25_5V_PQ[0][1]
    if q_cfm >= A12X25_5V_PQ[-1][0]:
        return 0.0
    for (q0, p0), (q1, p1) in zip(A12X25_5V_PQ[:-1], A12X25_5V_PQ[1:]):
        if q0 <= q_cfm <= q1:
            t = (q_cfm - q0) / (q1 - q0)
            return p0 + t * (p1 - p0)
    return 0.0


def solve_blower_state(model: str, t_intake_c: float, q_total_w: float, q_air_w: float) -> dict:
    if model == "mac_m4":
        rpm = 2800.0
        for _ in range(25):
            r_th = 0.88 + 0.38 * max(0.0, (4500.0 - rpm) / 3500.0)
            t_die = t_intake_c + q_total_w * r_th
            if t_die <= 60.0:
                rpm_tgt = 1000.0
            elif t_die <= 95.0:
                rpm_tgt = 1000.0 + (t_die - 60.0) / 35.0 * 2500.0
            else:
                rpm_tgt = min(4900.0, 3500.0 + (t_die - 95.0) / 8.0 * 1400.0)
            rpm = 0.5 * rpm + 0.5 * rpm_tgt
        q_cfm = 2.0 + (rpm - 1000.0) / 3900.0 * 6.0
    elif model == "hades_nuc":
        rpm = 3400.0
        for _ in range(25):
            r_th = 0.48 + 0.18 * max(0.0, (4500.0 - rpm) / 2500.0)
            t_die = t_intake_c + q_total_w * r_th
            if t_die <= 60.0:
                rpm_tgt = 2000.0
            elif t_die <= 85.0:
                rpm_tgt = 2000.0 + (t_die - 60.0) / 25.0 * 1800.0
            else:
                rpm_tgt = min(4600.0, 3800.0 + (t_die - 85.0) / 8.0 * 800.0)
            rpm = 0.5 * rpm + 0.5 * rpm_tgt
        q_cfm = 6.5 + (rpm - 2000.0) / 2600.0 * 8.0
    else:
        # Lenovo Tiny / SFF 65W single centrifugal blower curve
        rpm = 2600.0
        for _ in range(25):
            r_th = 0.72 + 0.28 * max(0.0, (4200.0 - rpm) / 2800.0)
            t_die = t_intake_c + q_total_w * r_th
            if t_die <= 55.0:
                rpm_tgt = 1400.0
            elif t_die <= 85.0:
                rpm_tgt = 1400.0 + (t_die - 55.0) / 30.0 * 1800.0
            else:
                rpm_tgt = min(4200.0, 3200.0 + (t_die - 85.0) / 10.0 * 1000.0)
            rpm = 0.5 * rpm + 0.5 * rpm_tgt
        q_cfm = 4.2 + (rpm - 1400.0) / 2800.0 * 6.5

    q_m3s = q_cfm * CFM_TO_M3S
    dt_air = q_air_w / (RHO_REF * q_m3s * CP_AIR)
    return {
        "rpm": round(rpm),
        "q_cfm": round(q_cfm, 2),
        "q_m3s": q_m3s,
        "t_intake_c": round(t_intake_c, 1),
        "t_exhaust_c": round(t_intake_c + dt_air, 1),
        "t_die_c": round(t_die, 1),
    }


def run_cmd(cmd: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    print(f"  $ {cmd}", flush=True)
    res = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True)
    if res.returncode != 0 and check:
        print("STDOUT tail:\n", res.stdout[-2000:], flush=True)
        print("STDERR tail:\n", res.stderr[-2000:], flush=True)
        raise RuntimeError(f"Command failed ({res.returncode}): {cmd}")
    return res


def wfile(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.lstrip("\n"), encoding="utf-8")


def write_fv_options(case_dir: Path, mode: str, dp_fan_pa: float):
    if mode == "mode1_no_fan":
        body = ""
    elif mode == "mode2_fan_off":
        body = """
lockedRotorPorosity
{
    type            explicitPorositySource;
    active          yes;
    explicitPorositySourceCoeffs
    {
        selectionMode   cellZone;
        cellZone        fanRotor;
        type            DarcyForchheimer;
        d               (1e4 1e4 2.2e4);
        f               (160 160 425);
        coordinateSystem
        {
            type    cartesian;
            origin  (0 0 0);
            coordinateRotation { type axesRotation; e1 (1 0 0); e2 (0 1 0); }
        }
    }
}
"""
    else:
        sz = dp_fan_pa / FAN_THICK_M
        body = f"""
noctuaA12x25Thrust
{{
    type            vectorSemiImplicitSource;
    active          yes;
    vectorSemiImplicitSourceCoeffs
    {{
        selectionMode   cellZone;
        cellZone        fanRotor;
        volumeMode      specific;
        injectionRateSuSp
        {{
            U           ((0 0 {sz:.3f}) 0);
        }}
    }}
}}
"""
    body += """
limitT
{
    type            limitTemperature;
    active          yes;
    selectionMode   all;
    min             285;
    max             480;
}
"""
    wfile(case_dir / "constant" / "fvOptions", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object fvOptions; }}
{body}
""")


def write_control_dict(case_dir: Path, manifest: dict, end_time: int):
    fn_lines = []
    for d in manifest["devices"]:
        p = d["patch"]
        fn_lines.append(
            f'    temp_{p} {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); writeControl writeTime; writeFields false; regionType patch; name {p}; operation areaAverage; fields (T); }}'
        )
        if d.get("has_blower"):
            inp = d["intake_patch"]
            fn_lines.append(
                f'    temp_{inp} {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); writeControl writeTime; writeFields false; regionType patch; name {inp}; operation areaAverage; fields (T); }}'
            )

    rbb = manifest["rack_bbox_mm"]
    xc_m = 0.5 * (rbb[0] + rbb[1]) * 1e-3
    wfile(case_dir / "system" / "controlDict", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object controlDict; }}
application     buoyantSimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_time};
purgeWrite      2;
writeFormat     ascii;
writePrecision  10;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;

functions
{{
{chr(10).join(fn_lines)}
    slicePlanes
    {{
        type surfaces;
        libs ("libsampling.so");
        writeControl writeTime;
        surfaceFormat raw;
        fields (T U p_rgh);
        interpolationScheme cellPoint;
        surfaces
        (
            xz_mid    {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ basePoint ({xc_m:.4f} 0.0 0.140); normalVector (0 1 0); }} interpolate true; }}
            fan_plane {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ basePoint (0.0 0.0 0.034); normalVector (0 0 1); }} interpolate true; }}
            top_plane {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ basePoint ({xc_m:.4f} 0.0 0.270); normalVector (0 0 1); }} interpolate true; }}
        );
    }}
}}
""")


def write_base_case(case_dir: Path, surf_src: Path, manifest: dict, include_fan_hw: bool, mode: str, nprocs: int):
    if case_dir.exists():
        shutil.rmtree(case_dir)
    (case_dir / "constant" / "triSurface").mkdir(parents=True)
    (case_dir / "system").mkdir(parents=True)
    (case_dir / "0").mkdir(parents=True)

    stl_names = ["rack_enclosure.stl"]
    if include_fan_hw:
        stl_names.append("fan_frame_hub.stl")
    for d in manifest["devices"]:
        stl_names.append(f"{d['patch']}.stl")
        if d.get("has_blower"):
            stl_names.append(f"{d['intake_patch']}.stl")
            stl_names.append(f"{d['exhaust_patch']}.stl")
    for s in stl_names:
        shutil.copy2(surf_src / s, case_dir / "constant" / "triSurface" / s)

    rbb = manifest["rack_bbox_mm"]
    xmin = min(-0.14, rbb[0] * 1e-3 - 0.065)
    xmax = max(0.18, rbb[1] * 1e-3 + 0.065)
    ymin = min(-0.15, rbb[2] * 1e-3 - 0.065)
    ymax = max(0.15, rbb[3] * 1e-3 + 0.065)
    zmax = 0.380
    nx = max(30, int(round((xmax - xmin) / 0.010)))
    ny = max(28, int(round((ymax - ymin) / 0.010)))
    nz = 38

    wfile(case_dir / "system" / "blockMeshDict", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object blockMeshDict; }}
scale 1;
vertices
(
    ({xmin:.4f} {ymin:.4f} 0.000)
    ({xmax:.4f} {ymin:.4f} 0.000)
    ({xmax:.4f} {ymax:.4f} 0.000)
    ({xmin:.4f} {ymax:.4f} 0.000)
    ({xmin:.4f} {ymin:.4f} {zmax:.3f})
    ({xmax:.4f} {ymin:.4f} {zmax:.3f})
    ({xmax:.4f} {ymax:.4f} {zmax:.3f})
    ({xmin:.4f} {ymax:.4f} {zmax:.3f})
);
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
boundary
(
    desk         {{ type wall;  faces ((0 3 2 1)); }}
    ambientTop   {{ type patch; faces ((4 5 6 7)); }}
    ambientSides {{ type patch; faces ((0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); }}
);
""")

    geom_entries = ['    rack_enclosure.stl { type triSurfaceMesh; name rack_enclosure; }']
    ref_entries = ['        rack_enclosure { level (1 2); patchInfo { type wall; } }']
    if include_fan_hw:
        geom_entries.append('    fan_frame_hub.stl { type triSurfaceMesh; name fan_frame_hub; }')
        ref_entries.append('        fan_frame_hub { level (2 2); patchInfo { type wall; } }')
    for d in manifest["devices"]:
        p = d["patch"]
        geom_entries.append(f'    {p}.stl {{ type triSurfaceMesh; name {p}; }}')
        ref_entries.append(f'        {p} {{ level (2 2); patchInfo {{ type wall; }} }}')
        if d.get("has_blower"):
            for vp in (d["intake_patch"], d["exhaust_patch"]):
                geom_entries.append(f'    {vp}.stl {{ type triSurfaceMesh; name {vp}; }}')
                ref_entries.append(f'        {vp} {{ level (2 2); patchInfo {{ type patch; }} }}')

    rxmin = rbb[0] * 1e-3 - 0.010
    rxmax = rbb[1] * 1e-3 + 0.010
    rymin = rbb[2] * 1e-3 - 0.012
    rymax = rbb[3] * 1e-3 + 0.012
    wfile(case_dir / "system" / "snappyHexMeshDict", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }}
castellatedMesh true;
snap            true;
addLayers       false;
geometry
{{
{chr(10).join(geom_entries)}
    rack_box
    {{
        type searchableBox;
        min ({rxmin:.4f} {rymin:.4f} 0.000);
        max ({rxmax:.4f} {rymax:.4f} 0.285);
    }}
}};
castellatedMeshControls
{{
    maxLocalCells       600000;
    maxGlobalCells      2500000;
    minRefinementCells  10;
    maxLoadUnbalance    0.10;
    nCellsBetweenLevels 2;
    features ();
    refinementSurfaces
    {{
{chr(10).join(ref_entries)}
    }}
    resolveFeatureAngle 35;
    refinementRegions
    {{
        rack_box {{ mode inside; levels ((1E15 1)); }}
    }}
    locationInMesh (0.000 0.000 0.350);
    allowFreeStandingZoneFaces true;
}}
snapControls
{{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 30;
    nRelaxIter 5;
}}
addLayersControls {{}}
meshQualityControls
{{
    maxNonOrtho 65;
    maxBoundarySkewness 20;
    maxInternalSkewness 4;
    maxConcave 80;
    minVol 1e-13;
    minTetQuality -1e30;
    minArea -1;
    minTwist 0.02;
    minDeterminant 0.001;
    minFaceWeight 0.02;
    minVolRatio 0.01;
    minTriangleTwist -1;
    nSmoothScale 4;
    errorReduction 0.75;
}}
mergeTolerance 1e-6;
""")

    fan_xs_mm = manifest.get("fan_x_centers_mm", [0.0])
    topo_actions = []
    for fi, fx_mm in enumerate(fan_xs_mm):
        fx_m = fx_mm * 1e-3
        topo_actions.append(
            f"""    {{
        name    fanRotorSet;
        type    cellSet;
        action  {"new" if fi == 0 else "add"};
        source  cylinderToCell;
        sourceInfo
        {{
            p1      ({fx_m:.4f} 0.0 0.0212);
            p2      ({fx_m:.4f} 0.0 0.0466);
            radius  {R_FAN_BORE};
        }}
    }}"""
        )

    wfile(case_dir / "system" / "topoSetDict", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object topoSetDict; }}
actions
(
{chr(10).join(topo_actions)}
    {{
        name    fanRotor;
        type    cellZoneSet;
        action  new;
        source  setToCellZone;
        sourceInfo {{ set fanRotorSet; }}
    }}
);
""")

    nxp, nyp = (3, 2) if nprocs == 6 else (2, 2)
    wfile(case_dir / "system" / "decomposeParDict", f"""
FoamFile {{ version 2.0; format ascii; class dictionary; object decomposeParDict; }}
numberOfSubdomains {nprocs};
method hierarchical;
hierarchicalCoeffs {{ n ({nxp} {nyp} 1); delta 0.001; order xyz; }}
""")

    wfile(case_dir / "constant" / "g", """
FoamFile { version 2.0; format ascii; class uniformDimensionedVectorField; object g; }
dimensions [0 1 -2 0 0 0 0];
value (0 0 -9.81);
""")

    wfile(case_dir / "constant" / "thermophysicalProperties", """
FoamFile { version 2.0; format ascii; class dictionary; object thermophysicalProperties; }
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState perfectGas;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie          { molWeight 28.96; }
    thermodynamics  { Cp 1005.0; Hf 0; }
    transport       { mu 1.85e-05; Pr 0.71; }
}
""")

    wfile(case_dir / "constant" / "turbulenceProperties", """
FoamFile { version 2.0; format ascii; class dictionary; object turbulenceProperties; }
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }
""")

    blower_states = {}
    for d in manifest["devices"]:
        if d.get("has_blower"):
            blower_states[d["patch"]] = solve_blower_state(
                d["blower_model"], 30.0, d["tdp_watts"], d["q_air_w"]
            )

    write_fv_options(case_dir, mode, 0.0)
    write_fields(case_dir / "0", manifest, include_fan_hw, blower_states)
    wfile(case_dir / "system" / "fvSchemes", """
FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }
ddtSchemes { default steadyState; }
gradSchemes { default cellLimited Gauss linear 1; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss upwind;
    div(phi,K)      bounded Gauss upwind;
    div(phi,h)      bounded Gauss upwind;
    div(phi,k)      bounded Gauss upwind;
    div(phi,omega)  bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited 0.5; }
wallDist { method meshWave; }
""")
    wfile(case_dir / "system" / "fvSolution", """
FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }
solvers
{
    p_rgh
    {
        solver           GAMG;
        tolerance        1e-7;
        relTol           0.01;
        smoother         DICGaussSeidel;
    }
    "(U|h|k|omega)"
    {
        solver          PBiCGStab;
        preconditioner  DILU;
        tolerance       1e-7;
        relTol          0.01;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    residualControl { p_rgh 1e-4; U 1e-4; h 1e-4; "(k|omega)" 1e-3; }
}
relaxationFactors
{
    fields    { rho 0.5; p_rgh 0.3; }
    equations { U 0.5; h 0.5; k 0.5; omega 0.5; }
}
""")
    write_control_dict(case_dir, manifest, 160)


def write_fields(tdir: Path, manifest: dict, include_fan_hw: bool, blower_states: dict):
    wall_patches = ["desk", "rack_enclosure"] + [d["patch"] for d in manifest["devices"]]
    if include_fan_hw:
        wall_patches.append("fan_frame_hub")
    wall_regex = '"(' + "|".join(wall_patches) + ')"'

    vent_names = []
    vent_u_blocks = []
    vent_t_blocks = []
    vent_k_blocks = []
    vent_o_blocks = []
    dev_t_blocks = []

    for d in manifest["devices"]:
        p = d["patch"]
        q_sh = float(d.get("q_shell_w", d["tdp_watts"]))
        dev_t_blocks.append(f"""    {p}
    {{
        type            externalWallHeatFluxTemperature;
        mode            power;
        Q               {q_sh:.2f};
        kappaMethod     fluidThermo;
        value           uniform 305.0;
    }}""")
        if d.get("has_blower"):
            st = blower_states[p]
            inp, exp_p = d["intake_patch"], d["exhaust_patch"]
            vent_names.extend([inp, exp_p])
            vent_u_blocks.append(f"    {inp} {{ type flowRateOutletVelocity; volumetricFlowRate constant {st['q_m3s']:.7f}; value uniform (0 0 0); }}")
            vent_u_blocks.append(f"    {exp_p} {{ type flowRateInletVelocity; volumetricFlowRate constant {st['q_m3s']:.7f}; value uniform (0 0 0); }}")
            vent_t_blocks.append(f"    {inp} {{ type zeroGradient; }}")
            vent_t_blocks.append(f"    {exp_p} {{ type fixedValue; value uniform {st['t_exhaust_c'] + 273.15:.2f}; }}")
            vent_k_blocks.append(f"    {inp} {{ type zeroGradient; }}")
            vent_k_blocks.append(f"    {exp_p} {{ type fixedValue; value uniform 0.06; }}")
            vent_o_blocks.append(f"    {inp} {{ type zeroGradient; }}")
            vent_o_blocks.append(f"    {exp_p} {{ type fixedValue; value uniform 45.0; }}")

    all_vents_regex = '"(' + "|".join(vent_names) + ')"' if vent_names else ""
    vent_p_rgh = f"\n    {all_vents_regex} {{ type fixedFluxPressure; value uniform 101325; }}" if vent_names else ""
    vent_calc = f"\n    {all_vents_regex} {{ type calculated; value uniform 0; }}" if vent_names else ""
    fan_t = "    fan_frame_hub { type zeroGradient; }\n" if include_fan_hw else ""

    wfile(tdir / "U", f"""
FoamFile {{ version 2.0; format ascii; class volVectorField; object U; }}
dimensions [0 1 -1 0 0 0 0];
internalField uniform (0 0 0.05);
boundaryField
{{
    ambientSides {{ type pressureInletOutletVelocity; value uniform (0 0 0); }}
    ambientTop   {{ type pressureInletOutletVelocity; value uniform (0 0 0); }}
    {wall_regex} {{ type noSlip; }}
{chr(10).join(vent_u_blocks)}
}}
""")
    wfile(tdir / "p_rgh", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object p_rgh; }}
dimensions [1 -1 -2 0 0 0 0];
internalField uniform 101325;
boundaryField
{{
    ambientSides {{ type prghTotalPressure; p0 uniform 101325; value uniform 101325; }}
    ambientTop   {{ type prghTotalPressure; p0 uniform 101325; value uniform 101325; }}
    {wall_regex} {{ type fixedFluxPressure; value uniform 101325; }}{vent_p_rgh}
}}
""")
    wfile(tdir / "p", """
FoamFile { version 2.0; format ascii; class volScalarField; object p; }
dimensions [1 -1 -2 0 0 0 0];
internalField uniform 101325;
boundaryField { ".*" { type calculated; value uniform 101325; } }
""")
    wfile(tdir / "T", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object T; }}
dimensions [0 0 0 1 0 0 0];
internalField uniform 297.15;
boundaryField
{{
    ambientSides   {{ type inletOutlet; inletValue uniform 297.15; value uniform 297.15; }}
    ambientTop     {{ type inletOutlet; inletValue uniform 297.15; value uniform 297.15; }}
    desk           {{ type zeroGradient; }}
    rack_enclosure {{ type zeroGradient; }}
{fan_t}{chr(10).join(vent_t_blocks)}
{chr(10).join(dev_t_blocks)}
}}
""")
    wfile(tdir / "k", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object k; }}
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0.01;
boundaryField
{{
    ambientSides {{ type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }}
    ambientTop   {{ type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }}
    {wall_regex} {{ type kqRWallFunction; value uniform 0.01; }}
{chr(10).join(vent_k_blocks)}
}}
""")
    wfile(tdir / "omega", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object omega; }}
dimensions [0 0 -1 0 0 0 0];
internalField uniform 5.0;
boundaryField
{{
    ambientSides {{ type inletOutlet; inletValue uniform 5.0; value uniform 5.0; }}
    ambientTop   {{ type inletOutlet; inletValue uniform 5.0; value uniform 5.0; }}
    {wall_regex} {{ type omegaWallFunction; value uniform 5.0; }}
{chr(10).join(vent_o_blocks)}
}}
""")
    wfile(tdir / "nut", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object nut; }}
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{{
    ambientSides {{ type calculated; value uniform 0; }}
    ambientTop   {{ type calculated; value uniform 0; }}
    {wall_regex} {{ type nutkWallFunction; value uniform 0; }}{vent_calc}
}}
""")
    wfile(tdir / "alphat", f"""
FoamFile {{ version 2.0; format ascii; class volScalarField; object alphat; }}
dimensions [1 -1 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{{
    ambientSides {{ type calculated; value uniform 0; }}
    ambientTop   {{ type calculated; value uniform 0; }}
    {wall_regex} {{ type compressible::alphatJayatillekeWallFunction; Prt 0.85; value uniform 0; }}{vent_calc}
}}
""")


def update_vent_bcs(time_dir: Path, manifest: dict, blower_states: dict):
    u_path = time_dir / "U"
    t_path = time_dir / "T"
    u_txt = u_path.read_text(encoding="utf-8")
    t_txt = t_path.read_text(encoding="utf-8")
    for d in manifest["devices"]:
        if not d.get("has_blower"):
            continue
        st = blower_states[d["patch"]]
        for vp in (d["intake_patch"], d["exhaust_patch"]):
            u_txt = re.sub(
                rf"({vp}\s*\{{[^}}]*?volumetricFlowRate\s+constant\s+)[0-9eE.\-+]+",
                rf"\g<1>{st['q_m3s']:.7f}",
                u_txt,
                flags=re.DOTALL,
            )
        t_txt = re.sub(
            rf"({d['exhaust_patch']}\s*\{{[^}}]*?value\s+uniform\s+)[0-9eE.\-+]+",
            rf"\g<1>{st['t_exhaust_c'] + 273.15:.2f}",
            t_txt,
            flags=re.DOTALL,
        )
    u_path.write_text(u_txt, encoding="utf-8")
    t_path.write_text(t_txt, encoding="utf-8")


def latest_time_dir(case_dir: Path) -> Path:
    tdirs = [d for d in case_dir.iterdir() if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)]
    return sorted(tdirs, key=lambda d: float(d.name))[-1]


def read_last_val(case_dir: Path, fn_name: str) -> float:
    cands = sorted((case_dir / "postProcessing" / fn_name).glob("*/surfaceFieldValue.dat"), key=lambda p: float(p.parent.name))
    lines = [l.strip() for l in cands[-1].read_text().splitlines() if l.strip() and not l.startswith("#")]
    return float(lines[-1].split()[-1])


def compute_fan_flow_cfm(case_dir: Path, fan_xs_mm: list[float] | None = None) -> tuple[float, list[float]]:
    fan_xs = fan_xs_mm or [0.0]
    surf_dir = case_dir / "postProcessing" / "slicePlanes"
    latest = sorted([d for d in surf_dir.iterdir() if d.is_dir()], key=lambda p: float(p.name))[-1]
    bins: list[list[float]] = [[] for _ in fan_xs]
    for line in (latest / "U_fan_plane.raw").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        x, y, z, ux, uy, uz = map(float, line.split()[:6])
        for idx, fx_mm in enumerate(fan_xs):
            fx_m = fx_mm * 1e-3
            if R_FAN_HUB <= math.hypot(x - fx_m, y) <= R_FAN_BORE:
                bins[idx].append(uz)
    a_ann = math.pi * (R_FAN_BORE**2 - R_FAN_HUB**2)
    per_fan = [
        round(max(0.0, (sum(vals) / len(vals)) * a_ann) / CFM_TO_M3S, 2) if vals else 0.0
        for vals in bins
    ]
    return sum(per_fan), per_fan


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 3D OpenFOAM v1912 thermal CFD on CHIMNEY-BLADE.")
    parser.add_argument("--surfaces", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--nprocs", type=int, default=4)
    parser.add_argument(
        "--modes",
        nargs="+",
        default=["mode1_no_fan", "mode2_fan_off", "mode3_fan_on_a12x25_5v"],
    )
    args = parser.parse_args()

    manifest = json.loads((args.surfaces / "cfd_manifest.json").read_text(encoding="utf-8"))
    fan_xs_mm = manifest.get("fan_x_centers_mm", [0.0])
    rbb = manifest["rack_bbox_mm"]
    args.out.mkdir(parents=True, exist_ok=True)
    all_metrics: dict = {"combo_id": manifest["combo_id"], "fan_count": len(fan_xs_mm), "modes": {}}

    for mode in args.modes:
        include_fan_hw = (mode != "mode1_no_fan")
        case_dir = args.work / mode
        write_base_case(case_dir, args.surfaces, manifest, include_fan_hw, mode, args.nprocs)

        print(f"\n=== Meshing {manifest['combo_id']} / {mode} ===", flush=True)
        run_cmd("blockMesh", case_dir)
        run_cmd("decomposePar -force", case_dir)
        run_cmd(f"mpirun --allow-run-as-root -np {args.nprocs} snappyHexMesh -parallel -overwrite", case_dir)
        run_cmd("reconstructParMesh -constant -mergeTol 1e-5", case_dir)
        run_cmd("rm -rf processor*", case_dir)
        if include_fan_hw:
            run_cmd("topoSet", case_dir)
        chk = run_cmd("checkMesh -constant", case_dir, check=False)
        mesh_stats = {}
        for line in chk.stdout.splitlines():
            s = line.strip()
            if "cells:" in s:
                mesh_stats["cells_line"] = s
            elif "Max non-orthogonality" in s or "max non-orthogonality" in s.lower():
                mesh_stats["non_ortho"] = s
            elif "Max skewness" in s:
                mesh_stats["skewness"] = s
            elif "Mesh OK" in s:
                mesh_stats["status"] = "Mesh OK"

        dp = 14.2 if "fan_on" in mode else 0.0
        blower_states = {}
        for d in manifest["devices"]:
            if d.get("has_blower"):
                blower_states[d["patch"]] = solve_blower_state(d["blower_model"], 30.0, d["tdp_watts"], d["q_air_w"])

        last_res = ""
        for stage, t_end in [(1, 160), (2, 320), (3, 450)]:
            write_fv_options(case_dir, mode, dp)
            write_control_dict(case_dir, manifest, t_end)
            if stage == 1:
                run_cmd("decomposePar -force", case_dir)
            else:
                update_vent_bcs(latest_time_dir(case_dir), manifest, blower_states)
                run_cmd("decomposePar -latestTime -force", case_dir)
            sol = run_cmd(f"mpirun --allow-run-as-root -np {args.nprocs} buoyantSimpleFoam -parallel", case_dir)
            last_res = sol.stdout[-1500:]
            run_cmd("reconstructPar -latestTime", case_dir)
            run_cmd("rm -rf processor*", case_dir)

            for d in manifest["devices"]:
                if d.get("has_blower"):
                    t_in = read_last_val(case_dir, f"temp_{d['intake_patch']}") - 273.15
                    blower_states[d["patch"]] = solve_blower_state(
                        d["blower_model"], t_in, d["tdp_watts"], d["q_air_w"]
                    )
            if "fan_on" in mode:
                q_total_cfm, q_per_fan = compute_fan_flow_cfm(case_dir, fan_xs_mm)
                q_avg = q_total_cfm / max(1, len(q_per_fan))
                dp_pq = interp_a12x25_5v_dp(q_avg)
                dp = 0.5 * dp + 0.5 * dp_pq
                print(f"  [Stage {stage}] Q_total={q_total_cfm:.2f} CFM (avg {q_avg:.2f}) | dP_op={dp:.2f} Pa", flush=True)

        # Extract slice planes & plenum/chimney metrics
        surf_dir = case_dir / "postProcessing" / "slicePlanes"
        latest_surf = sorted([d for d in surf_dir.iterdir() if d.is_dir()], key=lambda p: float(p.name))[-1]
        dst_mode = args.out / mode
        dst_mode.mkdir(parents=True, exist_ok=True)
        for fn in ("T_xz_mid.raw", "U_xz_mid.raw", "p_rgh_xz_mid.raw", "U_top_plane.raw", "U_fan_plane.raw"):
            src_f = latest_surf / fn
            if src_f.exists():
                shutil.copy2(src_f, dst_mode / fn)

        p_plenum = []
        v_chim_max = 0.0
        for line in (latest_surf / "p_rgh_xz_mid.raw").read_text().splitlines():
            if not line or line.startswith("#"):
                continue
            x, y, z, prgh = map(float, line.split()[:4])
            if 0.047 <= z <= 0.058 and any((fx * 1e-3 - 0.055) <= x <= (fx * 1e-3 + 0.055) for fx in fan_xs_mm):
                p_plenum.append(prgh - 101325.0)
        for line in (latest_surf / "U_xz_mid.raw").read_text().splitlines():
            if not line or line.startswith("#"):
                continue
            x, y, z, ux, uy, uz = map(float, line.split()[:6])
            if (rbb[0] * 1e-3) <= x <= (rbb[1] * 1e-3) and 0.056 <= z <= 0.250:
                v_chim_max = max(v_chim_max, math.sqrt(ux*ux + uy*uy + uz*uz))

        dev_metrics = {}
        for d in manifest["devices"]:
            p = d["patch"]
            t_shell = round(read_last_val(case_dir, f"temp_{p}") - 273.15, 1)
            dm = {"shell_c": t_shell, "name": d["name"]}
            if d.get("has_blower"):
                dm.update({k: v for k, v in blower_states[p].items() if k != "q_m3s"})
            dev_metrics[p] = dm

        q_total_final, q_per_fan_final = compute_fan_flow_cfm(case_dir, fan_xs_mm)
        m_res = {
            "mesh": mesh_stats,
            "q_fan_cfm": round(q_total_final, 1),
            "q_per_fan_cfm": q_per_fan_final,
            "dp_fan_used_pa": round(dp, 2),
            "p_plenum_pa": round(sum(p_plenum) / max(1, len(p_plenum)), 2),
            "v_chimney_peak_ms": round(v_chim_max, 2),
            "devices": dev_metrics,
        }
        all_metrics["modes"][mode] = m_res
        print(f"DONE {mode}: {json.dumps(m_res)}", flush=True)

    (args.out / "openfoam_metrics.json").write_text(json.dumps(all_metrics, indent=2), encoding="utf-8")
    print(f"Saved {args.out / 'openfoam_metrics.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
