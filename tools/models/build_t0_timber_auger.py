#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 Timber-Frame Auger (SM_FF_TimberAuger_Mk1),
replacing vanilla Miner Mk.1 (Build_MinerMk1_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,0,0), rot=(0,0,0)):
  - UE Local = Actor = (+100*bx, -100*by, +100*bz) cm
  - Ore Borehole Center:   Actor (0, 0, z)                 -> Blender (0.00, 0.00, z/100)
  - Output0:               Actor (0, +800, 100)            -> Blender (0.00, -8.00, 1.00)
  - PowerInput:            Actor (+126.2, +15.8, 1799.8)   -> Blender (+1.262, -0.158, 17.998)
  - ProductionIndicator:   Actor (0, +766, 282.1)          -> Blender (0.00, -7.66, 2.821)
  - Ladder_1:              Actor (+250, +305, 450)         -> Blender (+2.50, -3.05, 4.50)

Leg Sockets (mLegSocketNames = ["foot_01", "foot_02", "foot_04", "foot_05"]):
  - foot_01: UE Local (+225, +485, +100)  -> Blender (+2.25, -4.85, 1.00)
  - foot_02: UE Local (+222,   0, +100)   -> Blender (+2.22,  0.00, 1.00)
  - foot_04: UE Local (-224, +484, +100)  -> Blender (-2.24, -4.84, 1.00)
  - foot_05: UE Local (-223,   0, +100)   -> Blender (-2.23,  0.00, 1.00)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_auger.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

REF_STATIC_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "MinerMK1"
    / "Mesh"
    / "MinerMk1_static.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TimberAuger_Mk1.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TimberAuger_Mk1.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_TimberAuger_Mk1_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_TimberAuger_Mk1_512.png"


def build_timber_auger() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []

    # 1. Octagonal Rough-Stone Borehole Collar & 4 Heavy Corner Footings aligned to foot_01/02/04/05
    parts.append(mp.create_part("BoreCollar_Lower", mp.bm_frustum(0.0, 0.52, 2.35, 2.35, 2.15, 2.15), mat_stone, export_col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("BoreCollar_Upper", mp.bm_frustum(0.52, 1.05, 1.95, 1.95, 1.72, 1.72), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("BoreIronRing", mp.bm_tube_ring((0.0, 0.0, 1.08), 1.32, 0.85, 0.22, segments=24, axis="Z"), mat_iron, export_col, 0.015, bevel_segments=1))

    for sx in (-1.0, 1.0):
        # Twin stone piers at Y=0 (foot_02/05) and Y=-4.85 (foot_01/04), connected by heavy longitudinal stone sill extending to Y=+2.65
        parts.append(mp.create_part(f"SideSill_{sx}", mp.bm_box((sx * 2.24, -1.50, 0.26), (0.86, 8.30, 0.52)), mat_stone, export_col, 0.03))
        for label, fy in (("Rear", 0.0), ("Front", -4.85)):
            parts.append(mp.create_part(f"FootPier_{sx}_{label}", mp.bm_frustum(0.0, 0.65, 0.62, 0.62, 0.48, 0.48, cx=sx * 2.24, cy=fy), mat_stone, export_col, 0.025, bevel_segments=1))
            parts.append(mp.create_part(f"FootIronCap_{sx}_{label}", mp.bm_box((sx * 2.24, fy, 0.72), (0.58, 0.58, 0.20)), mat_iron, export_col, 0.015, bevel_segments=1))

    # Rear rough-stone cross-sill & 4 dedicated chamfered derrick corner piers directly under all 4 derrick leg bases (+-2.05, +-2.05)
    parts.append(mp.create_part("RearCrossSill", mp.bm_box((0.0, 2.10, 0.26), (5.30, 0.96, 0.52)), mat_stone, export_col, 0.03, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            dx, dy = sx * 2.05, sy * 2.05
            parts.append(mp.create_part(f"DerrickPier_{sx}_{sy}", mp.bm_frustum(0.0, 0.78, 0.72, 0.72, 0.54, 0.54, cx=dx, cy=dy), mat_stone, export_col, 0.025, bevel_segments=1))
            parts.append(mp.create_part(f"DerrickShoe_{sx}_{sy}", mp.bm_box((dx, dy, 0.80), (0.62, 0.62, 0.18)), mat_iron, export_col, 0.015, bevel_segments=1))

    # 2. Central Helical Wrought-Iron & Copper Auger Bit split to SM_FF_TimberAuger_Mk1_Bit (spins & plunges!)
    # Keep stationary upper bronze bushing collar at Z=4.45m framing the rotating drill shaft
    parts.append(mp.create_part("GearGuideCollar", mp.bm_tube_ring((0.0, 0.0, 4.45), 1.56, 1.44, 0.24, segments=20, axis="Z"), mat_iron, export_col, 0.01, bevel_segments=1))

    # 3. Massive 4-Post Tapered Timber Derrick Tower over Borehole (Z = 0.58 .. 17.20 m)
    base_half = 2.05
    top_half = 0.92
    z_bot = 0.58
    z_top = 16.95
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p0 = (sx * base_half, sy * base_half, z_bot)
            p1 = (sx * top_half, sy * top_half, z_top)
            parts.append(mp.create_part(f"DerrickLeg_{sx}_{sy}", mp.bm_beam(p0, p1, 0.42, 0.42), mat_oak, export_col, 0.02, bevel_segments=1))

    # 4 tiered horizontal collars + X-braces up the derrick
    tier_zs = (2.80, 6.20, 10.10, 14.00, 16.85)
    for ti, tz in enumerate(tier_zs):
        t = (tz - z_bot) / (z_top - z_bot)
        hw = base_half + (top_half - base_half) * t
        for side in (-1.0, 1.0):
            parts.append(mp.create_part(f"GirtX_{ti}_{side}", mp.bm_box((0.0, side * hw, tz), (hw * 2.12, 0.28, 0.28)), mat_oak, export_col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"GirtY_{ti}_{side}", mp.bm_box((side * hw, 0.0, tz), (0.28, hw * 2.12, 0.28)), mat_oak, export_col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"CornerBraceStrap_{ti}_{side}", mp.bm_box((side * hw, side * hw, tz), (0.48, 0.48, 0.34)), mat_iron, export_col, 0.012, bevel_segments=1))
        if ti < len(tier_zs) - 1:
            tz_next = tier_zs[ti + 1]
            t_next = (tz_next - z_bot) / (z_top - z_bot)
            hw_next = base_half + (top_half - base_half) * t_next
            for side in (-1.0, 1.0):
                parts.append(mp.create_part(f"XBraceA_{ti}_{side}", mp.bm_beam((-hw, side * hw, tz), (hw_next, side * hw_next, tz_next), 0.16, 0.16), mat_planks, export_col, 0.01, bevel_segments=1))
                parts.append(mp.create_part(f"XBraceB_{ti}_{side}", mp.bm_beam((hw, side * hw, tz), (-hw_next, side * hw_next, tz_next), 0.16, 0.16), mat_planks, export_col, 0.01, bevel_segments=1))
                parts.append(mp.create_part(f"YBraceA_{ti}_{side}", mp.bm_beam((side * hw, -hw, tz), (side * hw_next, hw_next, tz_next), 0.16, 0.16), mat_planks, export_col, 0.01, bevel_segments=1))
                parts.append(mp.create_part(f"YBraceB_{ti}_{side}", mp.bm_beam((side * hw, hw, tz), (side * hw_next, -hw_next, tz_next), 0.16, 0.16), mat_planks, export_col, 0.01, bevel_segments=1))

    # Top pulley sheave wheel & timber gallows cap (Z = 16.95 .. 17.75 m)
    parts.append(mp.create_part("CrownCap", mp.bm_box((0.0, 0.0, 17.05), (2.28, 2.28, 0.36)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("CrownIronCap", mp.bm_box((0.0, 0.0, 17.28), (2.36, 2.36, 0.14)), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("SheaveWheel", mp.bm_tube_ring((0.0, 0.0, 17.55), 0.72, 0.50, 0.24, segments=24, axis="X"), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("SheaveHub", mp.bm_cylinder((0.0, 0.0, 17.55), 0.22, 0.60, 16, "X"), mat_copper, export_col, 0.01, bevel_segments=1))

    # 4. Exact Power Mast at PowerInput = Actor (+126.2, +15.8, 1799.8) -> Blender (+1.262, -0.158, 17.998)
    pm_x, pm_y, pm_z = 1.262, -0.158, 17.998
    parts.append(mp.create_part("PowerMast_ArmLower", mp.bm_beam((0.88, -0.158, 16.20), (pm_x, pm_y, pm_z - 0.18), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_ArmTop", mp.bm_beam((0.0, -0.158, 17.15), (pm_x, pm_y, pm_z - 0.12), 0.22, 0.22), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Ring", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.28, 0.19, 0.18, segments=24, axis="Z"), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_CopperCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.12, 0.30, 16, "Z"), mat_copper, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Finial", mp.bm_box((pm_x, pm_y, pm_z + 0.19), (0.20, 0.20, 0.14)), mat_iron, export_col, 0.01, bevel_segments=1))

    # 5. Forward Timber Ore-Sorting Bunker & Ladder-Aligned Side Wall (Y = -1.6 .. -6.1 m, X = +-2.24 m)
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"BunkerWall_{sx}", mp.bm_box((sx * 2.18, -3.55, 2.35), (0.48, 3.30, 3.65)), mat_planks, export_col, 0.025, bevel_segments=1))
        for py in (-2.05, -3.05, -4.85):
            parts.append(mp.create_part(f"BunkerPost_{sx}_{py}", mp.bm_box((sx * 2.24, py, 2.55), (0.42, 0.42, 3.90)), mat_oak, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"BunkerIronBand_{sx}_{py}", mp.bm_box((sx * 2.24, py, 4.35), (0.48, 0.48, 0.24)), mat_iron, export_col, 0.012, bevel_segments=1))

    # Hopper core & solid watertight pitched plank gable roof over forward bunker (Z = 4.25 .. 5.25 m)
    parts.append(mp.create_part("BunkerCore", mp.bm_box((0.0, -3.55, 2.30), (3.95, 3.55, 3.55)), mat_planks, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("BunkerRoofBase", mp.bm_box((0.0, -3.55, 4.28), (4.65, 3.85, 0.36)), mat_oak, export_col, 0.02, bevel_segments=1))
    for gy_end in (-5.36, -1.74):
        parts.append(mp.create_part(f"BunkerGableTymp_{gy_end:.2f}", mp.bm_frustum(4.42, 5.18, 2.22, 0.14, 0.18, 0.10, cx=0.0, cy=gy_end), mat_planks, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"BunkerGableKing_{gy_end:.2f}", mp.bm_box((0.0, gy_end, 4.82), (0.24, 0.22, 0.72)), mat_oak, export_col, 0.01, bevel_segments=1))
    for side in (-1.0, 1.0):
        parts.append(mp.create_part(f"BunkerRoofSlope_{side}", mp.bm_box((side * 1.18, -3.55, 4.82), (2.58, 3.98, 0.22), (0.0, side * 18.0, 0.0)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("BunkerRidge", mp.bm_box((0.0, -3.55, 5.25), (0.36, 4.08, 0.30)), mat_oak, export_col, 0.015, bevel_segments=1))
    # Service walkway landing & sculpted ladder cleanly terminating at bunker roof eaves (Z = 0.50..4.95m)
    parts.append(mp.create_part("LadderWalkway", mp.bm_box((2.20, -3.05, 4.46), (0.72, 1.25, 0.18)), mat_oak, export_col, 0.015))
    lad_x, lad_y = 2.50, -3.05
    lad_z0, lad_z1 = 0.50, 4.95
    for sy_r in (-0.26, 0.26):
        parts.append(mp.create_part(f"Auger_LadRail_{sy_r:.2f}", mp.bm_box((lad_x, lad_y + sy_r, 0.5 * (lad_z0 + lad_z1)), (0.09, 0.09, lad_z1 - lad_z0)), mat_oak, export_col, 0.008))
    for ri in range(11):
        rz = lad_z0 + 0.22 + ri * 0.42
        parts.append(mp.create_part(f"Auger_LadRung_{ri}", mp.bm_cylinder((lad_x, lad_y, rz), 0.032, 0.52, 8, "Y"), mat_iron, export_col, 0.0))
    for bz, tx, ty in ((1.20, 2.15, -3.05), (2.80, 2.15, -3.05), (4.46, 2.15, -3.05)):
        for sy_r in (-0.26, 0.26):
            parts.append(mp.create_part(f"Auger_LadStrut_{bz:.1f}_{sy_r:.2f}", mp.bm_beam((lad_x - 0.04, lad_y + sy_r, bz), (tx, ty + sy_r * 0.5, bz), 0.09, 0.09), mat_iron, export_col, 0.006))

    # 6. Output0 Ore Discharge Hood overlapping 12cm past Y = -8.00 -> outer face Y = -8.12 m (Output = M_FF_Brass)
    # Clear opening: 1.88m wide (X in [-0.94, +0.94]), sill Z=0.80m, lintel Z=1.98m
    parts.append(mp.create_part("OutHoodBase", mp.bm_box((0.0, -6.70, 0.40), (2.78, 2.84, 0.80)), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("OutHoodSill", mp.bm_box((0.0, -6.70, 0.80), (2.68, 2.86, 0.14)), mat_brass, export_col, 0.01, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"OutHoodCheek_{sx}", mp.bm_box((sx * 1.15, -6.70, 1.46), (0.42, 2.84, 1.36)), mat_brass, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"OutHoodIronStrap_{sx}", mp.bm_box((sx * 1.38, -7.85, 1.46), (0.08, 0.42, 1.22)), mat_brass, export_col, 0.008, bevel_segments=1))
    mp.add_port_void_plane(parts, "OutHoodThroat", (0.0, -6.00, 1.365), 1.86, 0.96, "-Y", export_col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])
    parts.append(mp.create_part("OutHoodLintel", mp.bm_box((0.0, -6.70, 1.98), (2.76, 2.86, 0.24)), mat_brass, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("OutHoodCap", mp.bm_box((0.0, -6.68, 2.42), (2.82, 2.84, 0.68)), mat_planks, export_col, 0.025, bevel_segments=1))

    # 7. Mounting Bracket for BP_ProductionIndicatorInstanced = Blender (0.00, -7.66, 2.821)
    parts.append(mp.create_part("IndicatorPedestal", mp.bm_box((0.0, -7.66, 2.74), (0.64, 0.64, 0.22)), mat_iron, export_col, 0.015))
    parts.append(mp.create_part("IndicatorPlate", mp.bm_box((0.0, -7.66, 2.82), (0.44, 0.44, 0.12)), mat_copper, export_col, 0.01))

    ucx_boxes = [
        ("UCX_SM_FF_TimberAuger_Mk1_01", (0.0, 0.0, 8.80), (4.50, 4.50, 17.60)),
        ("UCX_SM_FF_TimberAuger_Mk1_02", (0.0, -3.55, 2.50), (4.65, 3.90, 5.00)),
        ("UCX_SM_FF_TimberAuger_Mk1_03", (0.0, -6.70, 1.40), (2.80, 2.88, 2.80)),
        ("UCX_SM_FF_TimberAuger_Mk1_04", (pm_x, pm_y, 17.20), (0.80, 0.80, 2.00)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-22.0, -24.0, 26.0)), 14000.0, 12.0),
        ("Studio_Fill_Light", Vector((20.0, -18.0, 16.0)), 6500.0, 14.0),
        ("Studio_Rim_Light", Vector((16.0, 22.0, 24.0)), 8000.0, 12.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberAuger_Mk1",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-20.0, -21.8, 15.0)),
        target=Vector((0.0, -2.30, 7.80)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=40.0,
        texels_per_meter=0.36,
        sockets=[
            ("foot_01", (2.25, -4.85, 1.00)),
            ("foot_02", (2.22, 0.00, 1.00)),
            ("foot_04", (-2.24, -4.84, 1.00)),
            ("foot_05", (-2.23, 0.00, 1.00)),
        ],
    )

    # Export animated rotating/plunging auger bit sub-mesh (origin=(0,0,0), spins around Z & plunges along Z)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_b = toolkit._get_or_create_collection("Export_Model")
    mb = mp.ensure_t0_materials()
    bparts = [
        mp.create_part("AugerBit_ShaftCore", mp.bm_cylinder((0.0, 0.0, 7.20), 0.30, 17.60, 16, "Z", radius2=0.22), mb["M_FF_WroughtIron"], col_b, 0.0),
        mp.create_part("AugerBit_Cone", mp.bm_cylinder((0.0, 0.0, -0.78), 0.08, 1.64, 16, "Z", radius2=0.72), mb["M_FF_WroughtIron"], col_b, 0.0),
        mp.create_part("AugerBit_GearDrum", mp.bm_tube_ring((0.0, 0.0, 4.45), 1.42, 0.90, 0.42, segments=20, axis="Z"), mb["M_FF_WroughtIron"], col_b, 0.01),
        mp.create_part("AugerBit_GearCollar", mp.bm_cylinder((0.0, 0.0, 4.45), 0.62, 0.64, 16, "Z"), mb["M_FF_Copper"], col_b, 0.01),
    ]
    for i in range(14):
        z_f = -1.10 + i * 0.34
        ang = i * 38.0
        bparts.append(
            mp.create_part(
                f"AugerBit_Flute_{i}",
                mp.bm_box((0.0, 0.0, z_f), (1.38 - i * 0.03, 0.36, 0.14), (12.0, 0.0, ang)),
                mb["M_FF_WroughtIron"] if i % 3 else mb["M_FF_Copper"],
                col_b,
                0.01,
                bevel_segments=1,
            )
        )
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberAuger_Mk1_Bit",
        parts=bparts,
        ucx_boxes=[],
        export_col=col_b,
        mat_ucx=mb["M_FF_WroughtIron"],
        cam_loc=Vector((-10.0, -11.0, 8.0)),
        target=Vector((0.0, 0.0, 5.0)),
        lights=lights,
        blend_out=BLEND_OUT.parent / "SM_FF_TimberAuger_Mk1_Bit.blend",
        fbx_out=FBX_OUT.parent / "SM_FF_TimberAuger_Mk1_Bit.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=mp.QA_DIR / "QA_SM_FF_TimberAuger_Mk1_Bit.png",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_auger())
