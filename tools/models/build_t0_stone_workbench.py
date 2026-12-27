#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Stone Workbench (SM_FF_StoneWorkbench),
replacing vanilla Craft Bench (Build_WorkBench_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy rot=(0,-90,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Foot_01: UE Local (+255.0, -12.5, +100.0) -> Blender (+2.55, +0.125, +1.00)
  - Foot_02: UE Local (-255.0, -12.5, +100.0) -> Blender (-2.55, +0.125, +1.00)
  - Vanilla bounds (Blender): X [-3.05,+3.05], Y [-1.87,+1.87], Z [-0.00,+3.02] m
  - Front open working edge: -Y | Rear canopy & tool rack: +Y

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_stone_workbench.py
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
    / "WorkBench"
    / "Mesh"
    / "Workbench_static.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_StoneWorkbench.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_StoneWorkbench.fbx"
ICON_256 = ICON_DIR / "T_Icon_StoneWorkbench_256.png"
ICON_512 = ICON_DIR / "T_Icon_StoneWorkbench_512.png"


def build_stone_workbench() -> int:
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
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats.get("M_FF_Brass") or mat_copper
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Twin Dressed-Stone Pillar Piers & Base Plinths (X = +-1.95m, Y = -0.05m, Z = 0..0.92m)
    for sx in (-1.0, 1.0):
        px = sx * 1.95
        parts.append(mp.create_part(f"PierPlinth_{sx}", mp.bm_frustum(0.0, 0.22, 0.62, 1.02, 0.56, 0.94, cx=px, cy=-0.05), mat_stone, export_col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"PierCourse1_{sx}", mp.bm_box((px, -0.05, 0.40), (0.86, 1.62, 0.36)), mat_stone, export_col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"PierCourse2_{sx}", mp.bm_box((px, -0.05, 0.72), (0.94, 1.72, 0.28)), mat_stone, export_col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"PierIronCollar_{sx}", mp.bm_box((px, -0.05, 0.58), (1.00, 1.78, 0.10)), mat_iron, export_col, 0.008, bevel_segments=1))
        mp.add_riveted_iron_strap(parts, f"PierFrontStrap_{sx}", (px, -0.965, 0.58), (0.86, 0.05, 0.05), mat_iron, export_col, rivet_count=3, rivet_axis="X", rivet_face="-Y", bevel=0.005)

    # 2. Lower Oak Stretcher Beams & Timber Plank Floor Shelf (Z = 0.28..0.44m)
    parts.append(mp.create_part("LowerStretcher_Front", mp.bm_box((0.0, -0.58, 0.36), (3.30, 0.22, 0.18)), mat_oak, export_col, 0.015))
    parts.append(mp.create_part("LowerStretcher_Rear", mp.bm_box((0.0, 0.48, 0.36), (3.30, 0.22, 0.18)), mat_oak, export_col, 0.015))
    for i in range(4):
        py = -0.40 + i * 0.26
        parts.append(mp.create_part(f"LowerShelfPlank_{i}", mp.bm_box((0.0, py, 0.47), (3.10, 0.22, 0.08)), mat_planks, export_col, 0.01))

    # Spare stacked timber lumber beside the left stone pier (X = -2.65m)
    for layer in range(3):
        parts.append(mp.create_part(
            f"SpareTimber_{layer}",
            mp.bm_box((-2.58, -0.45 + (layer % 2) * 0.10, 0.09 + layer * 0.14), (0.64, 1.48, 0.12), (0.0, 0.0, -5.0 + layer * 4.0)),
            mat_planks,
            export_col,
            0.012,
        ))

    # 3. Heavy Oak Plank Tabletop (Z = 0.88..1.12m, 5.75m x 2.25m) + Iron Corner Brackets
    parts.append(mp.create_part("BenchSubframe", mp.bm_box((0.0, -0.05, 0.88), (5.30, 1.88, 0.16)), mat_oak, export_col, 0.02))
    for i in range(5):
        py = -0.90 + i * 0.42
        parts.append(mp.create_part(f"TablePlank_{i}", mp.bm_box((0.0, py, 1.03), (5.76, 0.39, 0.14)), mat_planks, export_col, 0.012))
    # Front/back oak edge bands & corner wrought-iron straps
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TableEdgeRail_{sy}", mp.bm_box((0.0, -0.05 + sy * 1.12, 1.02), (5.84, 0.12, 0.16)), mat_oak, export_col, 0.012))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"CornerBracket_{sx}_{sy}", mp.bm_box((sx * 2.86, -0.05 + sy * 1.12, 1.02), (0.28, 0.18, 0.22)), mat_iron, export_col, 0.008))

    # 4. Blacksmith Wrought-Iron Anvil on Right Side (X = +1.78m, Y = -0.22m, Z = 1.07..1.72m)
    parts.append(mp.create_part("Anvil_Base", mp.bm_frustum(1.07, 1.24, 0.44, 0.30, 0.32, 0.22, cx=1.78, cy=-0.22), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Anvil_Waist", mp.bm_frustum(1.24, 1.44, 0.24, 0.16, 0.28, 0.18, cx=1.78, cy=-0.22), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Anvil_Face", mp.bm_box((1.68, -0.22, 1.54), (0.78, 0.34, 0.22)), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Anvil_Horn", mp.bm_cylinder((2.28, -0.22, 1.55), 0.14, 0.46, 20, "X", radius2=0.04), mat_iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Anvil_Heel", mp.bm_box((1.22, -0.22, 1.61), (0.24, 0.28, 0.14)), mat_iron, export_col, 0.01, bevel_segments=1))

    # 5. Woodworking Vise Clamped to Front Edge (X = -1.15m, Y = -1.275m, Z = 0.95m -> clear of Z=1.10 tabletop)
    parts.append(mp.create_part("Vise_JawInner", mp.bm_box((-1.15, -1.275, 0.95), (0.48, 0.09, 0.24)), mat_iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Vise_JawOuter", mp.bm_box((-1.15, -1.46, 0.95), (0.48, 0.09, 0.24)), mat_iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Vise_Screw", mp.bm_cylinder((-1.15, -1.39, 0.93), 0.04, 0.40, 16, "Y"), mat_copper, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Vise_TommyBar", mp.bm_cylinder((-1.15, -1.56, 0.93), 0.025, 0.38, 12, "Z"), mat_iron, export_col, 0.003, bevel_segments=1))

    # 6. Hand Tools on Bench Surface (mallet, 3 wood chisels)
    parts.append(mp.create_part("Mallet_Handle", mp.bm_cylinder((-1.85, -0.42, 1.14), 0.035, 0.42, 14, "X"), mat_oak, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Mallet_Head", mp.bm_box((-1.62, -0.42, 1.17), (0.16, 0.24, 0.14)), mat_oak, export_col, 0.01, bevel_segments=1))
    for i in range(3):
        cx = -0.35 + i * 0.26
        parts.append(mp.create_part(f"Chisel_Handle_{i}", mp.bm_cylinder((cx, -0.58, 1.13), 0.026, 0.22, 12, "Y"), mat_oak, export_col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"Chisel_Blade_{i}", mp.bm_box((cx, -0.34, 1.125), (0.045, 0.22, 0.02)), mat_iron, export_col, 0.002, bevel_segments=1))

    # 7. Rear Timber Backboard, Tool Rack & Overhead Lantern Canopy (Y = +0.94m, Z = 1.12..3.12m)
    for sx in (-1.0, 1.0):
        px = sx * 2.55
        parts.append(mp.create_part(f"RackPost_{sx}", mp.bm_box((px, 0.92, 1.88), (0.22, 0.22, 1.62)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"CanopyArm_{sx}", mp.bm_beam((px, 0.78, 2.72), (px, -0.78, 2.72), 0.18, 0.18), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"CanopyKneeBrace_{sx}", mp.bm_beam((px, 0.86, 2.15), (px, 0.18, 2.68), 0.14, 0.14), mat_oak, export_col, 0.01, bevel_segments=1))

    parts.append(mp.create_part("BackToolBoard", mp.bm_box((0.0, 0.96, 1.56), (4.86, 0.14, 0.72)), mat_planks, export_col, 0.015, bevel_segments=1))
    # Hanging forged-iron framing square on right side of BackToolBoard
    parts.append(mp.create_part("BackSquareVert", mp.bm_box((1.24, 0.87, 1.525), (0.08, 0.03, 0.37)), mat_iron, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BackSquareArm", mp.bm_box((1.38, 0.87, 1.745), (0.36, 0.03, 0.07)), mat_iron, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("TopCrossLintels", mp.bm_box((0.0, 0.92, 2.76), (5.44, 0.28, 0.24)), mat_oak, export_col, 0.015, bevel_segments=1))
    # Gabled timber canopy hood over rear edge (+20 deg on -Y front slope tilts UP to +Y ridge), >=4cm above rafters
    for sy, ang in ((-1.0, 20.0), (1.0, -20.0)):
        parts.append(mp.create_part(
            f"CanopyRoof_{sy}",
            mp.bm_box((0.0, 0.10 + sy * 0.50, 2.93), (5.68, 0.96, 0.10), (ang, 0.0, 0.0)),
            mat_planks,
            export_col,
            0.012,
            bevel_segments=1,
        ))
    parts.append(mp.create_part("CanopyRoof_Ridge", mp.bm_box((0.0, 0.10, 3.06), (5.74, 0.14, 0.16)), mat_oak, export_col, 0.012, bevel_segments=1))
    for end_s in (-1.0, 1.0):
        parts.append(mp.create_part(f"CanopyRoof_PeakClamp_{end_s}", mp.bm_box((end_s * 2.82, 0.10, 3.06), (0.18, 0.20, 0.22)), mat_iron, export_col, 0.008, bevel_segments=1))
    for idx, rx in enumerate([-2.74, -1.305, 0.0, 1.305, 2.74]):
        is_end = idx in (0, 4)
        bw = 0.11 if is_end else 0.09
        for side in (-1.0, 1.0):
            parts.append(mp.create_part(
                f"CanopyRoof_Rafter_{idx}_{side}",
                mp.bm_beam((rx, 0.10 + side * 0.98, 2.61), (rx, 0.10, 2.97), bw, bw),
                mat_oak,
                export_col,
                0.008,
                bevel_segments=1,
            ))

    # Hanging Copper Craft Lantern on Left Canopy Arm (X = -2.35m, Y = -0.62m, Z = 2.18m)
    parts.append(mp.create_part("LanternChain", mp.bm_cylinder((-2.35, -0.62, 2.52), 0.03, 0.36, 12, "Z"), mat_iron, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("LanternGlow", mp.bm_box((-2.35, -0.62, 2.24), (0.20, 0.20, 0.26)), mat_ember, export_col, 0.01, bevel_segments=1))
    for kx in (-1.0, 1.0):
        for ky in (-1.0, 1.0):
            parts.append(mp.create_part(f"LanternCageBar_{kx}_{ky}", mp.bm_box((-2.35 + kx * 0.105, -0.62 + ky * 0.105, 2.24), (0.022, 0.022, 0.27)), mat_iron, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("LanternCap", mp.bm_frustum(2.36, 2.48, 0.18, 0.18, 0.06, 0.06, cx=-2.35, cy=-0.62), mat_copper, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("LanternFinial", mp.bm_cylinder((-2.35, -0.62, 2.51), 0.04, 0.06, 12, "Z", radius2=0.015), mat_brass, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("LanternBase", mp.bm_box((-2.35, -0.62, 2.09), (0.28, 0.28, 0.06)), mat_iron, export_col, 0.006, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_StoneWorkbench_01", (0.0, -0.05, 0.56), (5.84, 2.30, 1.12)),
        ("UCX_SM_FF_StoneWorkbench_02", (0.0, 0.92, 1.98), (5.60, 0.46, 1.72)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-7.5, -8.5, 9.0)), 2200.0, 5.5),
        ("Studio_Fill_Light", Vector((7.5, -6.5, 6.0)), 950.0, 6.5),
        ("Studio_Rim_Light", Vector((5.0, 8.5, 8.5)), 1200.0, 5.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneWorkbench",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-6.6, -7.2, 4.9)),
        target=Vector((0.0, 0.0, 1.40)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=40.0,
        texels_per_meter=0.45,
        sockets=[
            ("Foot_01", (2.55, 0.125, 1.00)),
            ("Foot_02", (-2.55, 0.125, 1.00)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_stone_workbench())
