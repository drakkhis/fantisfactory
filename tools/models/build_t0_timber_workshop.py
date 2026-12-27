#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Timber Workshop (SM_FF_TimberWorkshop),
replacing vanilla Equipment Workshop (Build_Workshop_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(40,0,5), rot=(0,-90,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Actor (ax, ay, az) -> Blender (-(ay)/100, -(ax - 40)/100, (az - 5)/100)
  - foot_01: UE Local (-459.9, -21.5, 77.9) -> Blender (-4.599, +0.215, 0.779)
  - foot_02: UE Local (+457.8, -21.5, 77.9) -> Blender (+4.578, +0.215, 0.779)
  - Ladder:  Actor (271.8, 307.2, 297.6)   -> Blender (-3.072, -2.318, 2.926)
  - Vanilla bounds (Blender): X [-4.93,+4.93], Y [-2.50,+2.93], Z [0.05,+5.41] m

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_workshop.py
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

REF_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "Workshop"
    / "Mesh"
    / "SM_WorkShop.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TimberWorkshop.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TimberWorkshop.fbx"
ICON_256 = ICON_DIR / "T_Icon_TimberWorkshop_256.png"
ICON_512 = ICON_DIR / "T_Icon_TimberWorkshop_512.png"


def build_timber_workshop() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(REF_GLB, ref_col)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats.get("M_FF_Brass") or mat_copper
    mat_leather = mats["M_FF_Leather"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Stone Foundation Plinth (Z = 0.0..0.38m)
    parts.append(mp.create_part("PlinthLower", mp.bm_box((0.0, 0.20, 0.14), (9.65, 5.10, 0.28)), mat_stone, export_col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("PlinthDeck", mp.bm_box((0.0, 0.20, 0.34), (9.20, 4.70, 0.14)), mat_planks, export_col, 0.02, bevel_segments=1))
    # Front approach threshold step on -Y
    parts.append(mp.create_part("FrontStep", mp.bm_box((-0.65, -2.42, 0.12), (5.20, 0.50, 0.22)), mat_stone, export_col, 0.025, bevel_segments=1))

    # 2. Heavy Oak Timber Framing (6 Posts + Perimeter Eaves Beams)
    col_xs = (-4.38, -0.25, 4.38)
    col_ys = (-1.98, 2.42)
    for cx in col_xs:
        for cy in col_ys:
            if cx == -0.25 and cy == -1.98:
                continue  # Leave wide open front workshop bay!
            parts.append(mp.create_part(f"StonePad_{cx:.1f}_{cy:.1f}", mp.bm_frustum(0.00, 0.62, 0.34, 0.34, 0.28, 0.28, cx=cx, cy=cy), mat_stone, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"OakPost_{cx:.1f}_{cy:.1f}", mp.bm_box((cx, cy, 2.02), (0.34, 0.34, 2.95)), mat_oak, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"PostIronCollar_{cx:.1f}_{cy:.1f}", mp.bm_box((cx, cy, 0.72), (0.38, 0.38, 0.12)), mat_iron, export_col, 0.008, bevel_segments=1))

    for sy, py in ((-1.0, -1.98), (1.0, 2.42)):
        parts.append(mp.create_part(f"EaveBeam_{sy}", mp.bm_box((0.0, py, 3.42), (9.32, 0.30, 0.28)), mat_oak, export_col, 0.02, bevel_segments=1))
    for sx, px in ((-1.0, -4.38), (1.0, 4.38)):
        parts.append(mp.create_part(f"SidePlate_{sx}", mp.bm_box((px, 0.22, 3.42), (0.30, 4.16, 0.22)), mat_oak, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"SideWainscot_{sx}", mp.bm_box((px, 0.22, 0.88), (0.10, 4.10, 1.02)), mat_planks, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"SideBrace_{sx}", mp.bm_beam((px, -1.70, 1.38), (px, 2.15, 3.30), 0.22, 0.22), mat_oak, export_col, 0.012, bevel_segments=1))

    # Back Plank Wall with Cross-Timber Framing
    parts.append(mp.create_part("BackWall", mp.bm_box((0.0, 2.45, 1.88), (8.62, 0.14, 3.00)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("BackMidRail", mp.bm_box((0.0, 2.45, 1.48), (8.72, 0.22, 0.22)), mat_oak, export_col, 0.015, bevel_segments=1))
    for x0, x1 in ((-4.32, -0.30), (-0.20, 4.32)):
        parts.append(mp.create_part(f"BackDiagA_{x0:.1f}", mp.bm_beam((x0, 2.36, 1.54), (x1, 2.36, 3.32), 0.10, 0.10), mat_oak, export_col, 0.012, bevel_segments=1))

    # 3. Steep Gabled Timber Roof (Z = 3.42..5.40m) with continuous rear slope + chimney flashing collar (>=4cm above rafters)
    roof_pitch_deg = 36.0
    slope_z = 4.41
    parts.append(mp.create_part("RoofFront", mp.bm_box((0.0, -0.98, slope_z), (9.65, 2.86, 0.16), (roof_pitch_deg, 0.0, 0.0)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("RoofRear", mp.bm_box((0.0, 1.42, slope_z), (9.65, 2.86, 0.16), (-roof_pitch_deg, 0.0, 0.0)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("ChimneyRoofFlashing", mp.bm_box((2.95, 1.24, 4.61), (1.24, 1.14, 0.10), (-roof_pitch_deg, 0.0, 0.0)), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("RoofRidge", mp.bm_box((0.0, 0.22, 5.26), (9.78, 0.30, 0.26)), mat_oak, export_col, 0.015, bevel_segments=1))
    # Gable End Triangles (seated into SidePlate at Z=3.48 so zero crack, recessed inside kingposts at X=+-4.38)
    for sx in (-1.0, 1.0):
        px = sx * 4.38
        parts.append(mp.create_part(f"GableFill_{sx}", mp.bm_frustum(3.48, 5.10, 0.05, 2.08, 0.05, 0.12, cx=px, cy=0.22), mat_planks, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"GableKingPost_{sx}", mp.bm_box((px, 0.22, 4.35), (0.18, 0.22, 1.56)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"RoofPeakClamp_{sx}", mp.bm_box((sx * 4.40, 0.22, 5.26), (0.32, 0.36, 0.32)), mat_iron, export_col, 0.01, bevel_segments=1))
    for rx in (-4.56, -2.10, 0.25, 4.56):
        is_barge = abs(rx) > 4.0
        bw = 0.14 if is_barge else 0.12
        z_top = 5.18 if is_barge else 5.10
        z_bot = 3.44 if is_barge else 3.36
        parts.append(mp.create_part(f"RoofRafterF_{rx:.2f}", mp.bm_beam((rx, 0.15, z_top), (rx, -2.10, z_bot), bw, bw), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"RoofRafterR_{rx:.2f}", mp.bm_beam((rx, 0.29, z_top), (rx, 2.54, z_bot), bw, bw), mat_oak, export_col, 0.01, bevel_segments=1))

    # 4. Blacksmith Forge & Castle-Brick Chimney on Right Side (X = +2.95m, Y = +1.05m)
    parts.append(mp.create_part("ForgeHearthBase", mp.bm_box((2.95, 1.08, 0.78), (2.25, 1.95, 0.92)), mat_stone, export_col, 0.025))
    parts.append(mp.create_part("ForgeCoalBed", mp.bm_box((2.95, 0.98, 1.28), (1.42, 1.18, 0.18)), mat_ember, export_col, 0.02))
    parts.append(mp.create_part("ForgeGrateBars", mp.bm_box((2.95, 0.42, 1.32), (1.48, 0.12, 0.14)), mat_iron, export_col, 0.008))
    # Brick Hood & Tapered Chimney Stack rising clearly above roof up to Z = 5.75m
    parts.append(mp.create_part("ForgeBrickHood", mp.bm_frustum(1.65, 3.15, 1.12, 0.92, 0.62, 0.56, cx=2.95, cy=1.18), mat_brick, export_col, 0.025))
    parts.append(mp.create_part("ForgeFlueStack", mp.bm_box((2.95, 1.18, 4.42), (1.06, 0.96, 2.52)), mat_brick, export_col, 0.025))
    parts.append(mp.create_part("ForgeChimneyCap", mp.bm_frustum(5.64, 5.82, 0.64, 0.58, 0.58, 0.52, cx=2.95, cy=1.18), mat_stone, export_col, 0.02))
    for tz in (2.35, 3.65, 4.95):
        parts.append(mp.create_part(f"ChimneyStrap_{tz:.1f}", mp.bm_box((2.95, 1.18, tz), (1.18, 1.06, 0.10)), mat_iron, export_col, 0.006))

    # Leather Bellows beside Forge (X = +1.55m, Y = +1.10m, Z = 1.18m)
    parts.append(mp.create_part("BellowsStand", mp.bm_box((1.45, 1.12, 0.72), (0.68, 0.78, 0.72)), mat_oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("BellowsLeather", mp.bm_box((1.45, 1.12, 1.24), (0.76, 0.96, 0.34), (0.0, 12.0, 0.0)), mat_leather, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("BellowsTopPaddle", mp.bm_box((1.38, 1.12, 1.44), (0.86, 1.02, 0.08), (0.0, 16.0, 0.0)), mat_oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("BellowsNozzle", mp.bm_cylinder((2.05, 1.10, 1.18), 0.10, 0.68, 16, "X"), mat_copper, export_col, 0.008, bevel_segments=1))

    # 5. Main Armorer Craft Counter, Anvil Stump & Water Quench Barrel (Left/Center)
    parts.append(mp.create_part("CraftCounterBody", mp.bm_box((-2.25, 1.38, 0.74), (3.45, 1.15, 0.74)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("CraftCounterTop", mp.bm_box((-2.25, 1.34, 1.16), (3.65, 1.32, 0.12)), mat_planks, export_col, 0.012, bevel_segments=1))
    # Copper Shield with Brass Rim & Sword Rack on Back Wall
    parts.append(mp.create_part("WallShieldDisk", mp.bm_cylinder((-1.75, 2.28, 2.22), 0.56, 0.08, 24, "Y"), mat_copper, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("WallShieldRim", mp.bm_tube_ring((-1.75, 2.24, 2.22), 0.58, 0.51, 0.10, 24, "Y"), mat_brass, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("WallShieldBoss", mp.bm_cylinder((-1.75, 2.18, 2.22), 0.16, 0.10, 18, "Y"), mat_iron, export_col, 0.008, bevel_segments=1))
    # Heavy Oak Stump & Sculpted Blacksmith Anvil (X = +0.55m, Y = -0.55m)
    parts.append(mp.create_part("AnvilStump", mp.bm_cylinder((0.55, -0.55, 0.68), 0.42, 0.62, 20, "Z"), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("AnvilStumpHoop", mp.bm_tube_ring((0.55, -0.55, 0.86), 0.445, 0.41, 0.08, 20, "Z"), mat_iron, export_col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("StumpAnvilBase", mp.bm_frustum(0.98, 1.10, 0.28, 0.22, 0.22, 0.15, cx=0.55, cy=-0.55), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("StumpAnvilWaist", mp.bm_frustum(1.10, 1.22, 0.20, 0.14, 0.14, 0.10, cx=0.55, cy=-0.55), mat_iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("StumpAnvilFace", mp.bm_box((0.55, -0.55, 1.26), (0.56, 0.28, 0.16)), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("StumpAnvilHorn", mp.bm_cylinder((0.16, -0.55, 1.26), 0.035, 0.36, 16, "X", radius2=0.105), mat_iron, export_col, 0.008, bevel_segments=1))
    # Water Quench Barrel (X = +1.55m, Y = -0.85m)
    parts.append(mp.create_part("QuenchBarrel", mp.bm_cylinder((1.55, -0.85, 0.78), 0.42, 0.82, 24, "Z"), mat_oak, export_col, 0.015, bevel_segments=1))
    for hz in (0.52, 1.04):
        parts.append(mp.create_part(f"QuenchHoop_{hz:.2f}", mp.bm_tube_ring((1.55, -0.85, hz), 0.45, 0.40, 0.07, 24, "Z"), mat_iron, export_col, 0.004, bevel_segments=1))

    # 6. Exterior Wooden Roof Ladder Aligned to BP_LadderComponent Blender (-3.072, -2.318, 2.926)
    lx, ly = -3.072, -2.26
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"LadderRail_{sx}", mp.bm_box((lx + sx * 0.30, ly, 1.88), (0.09, 0.12, 3.65)), mat_oak, export_col, 0.008, bevel_segments=1))
    for r in range(10):
        parts.append(mp.create_part(f"LadderRung_{r}", mp.bm_cylinder((lx, ly, 0.38 + r * 0.34), 0.04, 0.62, 12, "X"), mat_oak, export_col, 0.004, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_TimberWorkshop_Plinth", (0.0, 0.20, 0.20), (9.40, 4.90, 0.40)),
        ("UCX_SM_FF_TimberWorkshop_Back", (0.0, 2.35, 1.90), (8.90, 0.48, 3.05)),
        ("UCX_SM_FF_TimberWorkshop_SideL", (-4.38, 0.22, 1.92), (0.42, 4.74, 3.08)),
        ("UCX_SM_FF_TimberWorkshop_SideR", (4.38, 0.22, 1.92), (0.42, 4.74, 3.08)),
        ("UCX_SM_FF_TimberWorkshop_Forge", (2.95, 1.08, 2.65), (2.35, 2.00, 4.65)),
        ("UCX_SM_FF_TimberWorkshop_Counter", (-2.25, 1.34, 0.78), (3.65, 1.32, 0.84)),
        ("UCX_SM_FF_TimberWorkshop_Anvil", (0.55, -0.55, 0.85), (0.86, 0.86, 0.90)),
        ("UCX_SM_FF_TimberWorkshop_Barrel", (1.55, -0.85, 0.78), (0.86, 0.86, 0.82)),
        ("UCX_SM_FF_TimberWorkshop_Roof", (0.0, 0.22, 4.30), (9.50, 4.90, 1.85)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-11.5, -12.5, 14.0)), 5200.0, 8.0),
        ("Studio_Fill_Light", Vector((11.5, -9.5, 9.5)), 2200.0, 9.5),
        ("Studio_Rim_Light", Vector((8.5, 13.0, 12.5)), 2800.0, 8.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberWorkshop",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-11.0, -12.6, 8.2)),
        target=Vector((0.0, 0.20, 2.40)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=38.0,
        texels_per_meter=0.40,
        sockets=[
            ("foot_01", (-4.599, 0.215, 0.779)),
            ("foot_02", (4.578, 0.215, 0.779)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_workshop())
