#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Timber Storage Chest (SM_FF_TimberStorageChest),
replacing vanilla Storage Container (Build_StorageContainerMk1_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,0,0), rot=(0,0,0)):
  - UE Local = Actor = (+100*bx, -100*by, +100*bz) cm
  - Input0:    Actor (0, -400, 100)  -> Blender (0.00, +4.00, 1.00)
  - Output1:   Actor (0, +400, 100)  -> Blender (0.00, -4.00, 1.00)
  - Ladder1..4:Actor (+-250, +-370, 235) -> Blender (+-2.50, -+3.70, 2.35)

Leg Sockets (mLegSocketNames = ["Foot_01", "Foot_02", "Foot_03", "Foot_04"]):
  - Foot_01: UE Local (+142, +441, +100) -> Blender (+1.42, -4.41, 1.00)
  - Foot_02: UE Local (-142, +441, +100) -> Blender (-1.42, -4.41, 1.00)
  - Foot_03: UE Local (-142, -441, +100) -> Blender (-1.42, +4.41, 1.00)
  - Foot_04: UE Local (+142, -441, +100) -> Blender (+1.42, +4.41, 1.00)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_storage_chest.py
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
    / "StorageContainerMk1"
    / "Mesh"
    / "StorageContainerMk1_static.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TimberStorageChest.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TimberStorageChest.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_TimberStorageChest_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_TimberStorageChest_512.png"


def _add_chest_port_hood(
    prefix: str,
    y_sign: float,
    mat_oak: bpy.types.Material,
    mat_stone: bpy.types.Material,
    mat_iron: bpy.types.Material,
    mat_brass: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
    is_output: bool = False,
) -> None:
    """1.88m clear conveyor port hood extending 12cm past Y=+-4.00 (outer face at +-4.12m) (Input=Iron, Output=Brass)."""
    ym = y_sign * 3.72
    depth = 0.80  # spans |Y| in [3.32, 4.12]
    frame_mat = mat_brass if is_output else mat_iron
    parts.append(mp.create_part(f"{prefix}_Plinth", mp.bm_box((0.0, ym, 0.40), (2.68, depth, 0.78)), mat_stone, col, 0.025))
    parts.append(mp.create_part(f"{prefix}_Sill", mp.bm_box((0.0, ym, 0.80), (2.60, depth + 0.04, 0.14)), frame_mat, col, 0.01))
    mp.add_port_void_plane(parts, f"{prefix}_Throat", (0.0, y_sign * 3.60, 1.365), 1.86, 0.96, "+Y" if y_sign > 0 else "-Y", col, thickness=0.06)
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"{prefix}_Cheek_{sx}", mp.bm_box((sx * 1.15, ym, 1.46), (0.42, depth, 1.36)), frame_mat, col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"{prefix}_CornerStrap_{sx}", mp.bm_box((sx * 1.36, y_sign * 3.92, 1.46), (0.08, 0.36, 1.24)), frame_mat, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_Lintel", mp.bm_box((0.0, ym, 1.98), (2.74, depth + 0.04, 0.24)), frame_mat, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_Cap", mp.bm_box((0.0, ym, 2.26), (2.78, depth + 0.06, 0.34)), mat_oak, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_ClaspBadge", mp.bm_box((0.0, y_sign * 4.11, 2.05), (0.58, 0.10, 0.30)), frame_mat, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_ClaspHasps", mp.bm_box((0.0, y_sign * 4.15, 1.92), (0.20, 0.08, 0.34)), frame_mat, col, 0.0))


def _add_stack_ladder_mk1(
    parts: list[bpy.types.Object],
    prefix: str,
    sx: float,
    sy: float,
    mat_iron: bpy.types.Material,
    mat_rung: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Stack-aligned ladder at exact BP_LadderComponent (X=+-2.52, Y=+-3.70, Z=0.00..4.00 m)."""
    rx = sx * 2.52
    cy = sy * 3.70
    # Unbeveled full-height rails [0.00 .. 4.00 m] align flush with Mk.1/Mk.2 stacked containers above/below
    for ry_off in (-0.28, +0.28):
        parts.append(mp.create_part(f"{prefix}_Rail_{ry_off:+.2f}", mp.bm_box((rx, cy + ry_off, 2.00), (0.08, 0.08, 4.00)), mat_iron, col, 0.0))
    # 10 rungs on a strict 0.40m period starting at 0.20m -> continuous 0.40m spacing across stack seams
    for k in range(10):
        rz = 0.20 + k * 0.40
        parts.append(mp.create_part(f"{prefix}_Rung_{k}", mp.bm_cylinder((rx, cy, rz), 0.036, 0.56, 8, "Y"), mat_rung, col, 0.0, False))
    # Horizontal wrought-iron mounting straps bolted back into container frame/base/lid skirt
    for bz in (0.45, 2.00, 3.55):
        parts.append(mp.create_part(f"{prefix}_Bracket_{bz:.2f}", mp.bm_box((sx * 2.34, cy - sy * 0.06, bz), (0.36, 0.72, 0.08)), mat_iron, col, 0.008, bevel_segments=1))


def build_timber_storage_chest() -> int:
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

    # 1. Stepped Rough-Stone Foundation Base (4.80 x 9.60 m, cleanly inside +-2.52m ladder rails)
    parts.append(mp.create_part("StoneBaseLower", mp.bm_frustum(0.0, 0.42, 2.40, 4.82, 2.34, 4.72), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("StoneBaseUpper", mp.bm_frustum(0.42, 0.78, 2.28, 4.46, 2.22, 4.30), mat_stone, export_col, 0.025))

    # 2. Recessed Main Plank Vault Body (X in [-2.18, +2.18], Y in [-3.55, +3.55], Z = 0.80..3.46 m)
    parts.append(mp.create_part("ChestCore", mp.bm_box((0.0, 0.0, 2.13), (4.36, 7.10, 2.66)), mat_planks, export_col, 0.03))

    # Heavy external warm-oak ribs, side posts (flush at X = +-2.43m, clear inside +-2.48m rails), and iron bands
    post_ys = (-3.45, -1.72, 0.0, 1.72, 3.45)
    for pi, py in enumerate(post_ys):
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"SideRibPost_{pi}_{sx}", mp.bm_box((sx * 2.24, py, 2.18), (0.38, 0.36, 2.86)), mat_oak, export_col, 0.02, bevel_segments=1))
            for iz in (1.10, 2.18, 3.22):
                parts.append(mp.create_part(f"SideIronPlate_{pi}_{sx}_{iz}", mp.bm_box((sx * 2.43, py, iz), (0.04, 0.42, 0.24)), mat_iron, export_col, 0.0))

    # Side horizontal timber rails, staggered diagonal X-braces, and 4 Stack-Aligned Ladders (X=+-2.52, Y=+-3.70, Z=0..4m)
    for sx in (-1.0, 1.0):
        for rz in (0.98, 3.35):
            parts.append(mp.create_part(f"SideRail_{sx}_{rz}", mp.bm_box((sx * 2.24, 0.0, rz), (0.34, 7.20, 0.34)), mat_oak, export_col, 0.018, bevel_segments=1))
        for sy_l in (-1.0, 1.0):
            _add_stack_ladder_mk1(parts, f"ChestLad_{sx:+.0f}_{sy_l:+.0f}", sx, sy_l, mat_iron, mat_oak, export_col)
        for bay in range(4):
            y0, y1 = post_ys[bay], post_ys[bay + 1]
            parts.append(mp.create_part(f"SideDiagA_{sx}_{bay}", mp.bm_beam((sx * 2.23, y0, 1.05), (sx * 2.23, y1, 3.25), 0.14, 0.20), mat_oak, export_col, 0.01, bevel_segments=1))
            parts.append(mp.create_part(f"SideDiagB_{sx}_{bay}", mp.bm_beam((sx * 2.21, y1, 1.05), (sx * 2.21, y0, 3.25), 0.14, 0.20), mat_oak, export_col, 0.01, bevel_segments=1))

    # 3. Arched Barrel-Vaulted Oak Chest Lid with 5 Riveted Wrought-Iron Straps (Z = 3.45 .. 4.46 m)
    parts.append(mp.create_part("LidSkirt", mp.bm_box((0.0, 0.0, 3.55), (4.68, 7.60, 0.28)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("LidTier1", mp.bm_box((0.0, 0.0, 3.88), (4.10, 7.45, 0.36)), mat_planks, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("LidTier2", mp.bm_box((0.0, 0.0, 4.18), (3.15, 7.36, 0.34)), mat_oak, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("LidCrown", mp.bm_box((0.0, 0.0, 4.38), (1.85, 7.28, 0.22)), mat_planks, export_col, 0.02, bevel_segments=1))
    for pi, py in enumerate(post_ys):
        parts.append(mp.create_part(f"LidIronBandLower_{pi}", mp.bm_box((0.0, py, 3.74), (4.78, 0.30, 0.42)), mat_iron, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"LidIronBandMid_{pi}", mp.bm_box((0.0, py, 4.08), (3.65, 0.27, 0.40)), mat_iron, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"LidIronBandTop_{pi}", mp.bm_box((0.0, py, 4.39), (2.15, 0.24, 0.26)), mat_iron, export_col, 0.01, bevel_segments=1))
        for rx in (-0.75, 0.0, 0.75):
            parts.append(mp.create_part(f"LidBandRivet_{pi}_{rx:.2f}", mp.bm_cylinder((rx, py, 4.53), 0.042, 0.024, 8, "Z"), mat_iron, export_col, 0.0))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"CopperClasp_{pi}_{sx}", mp.bm_box((sx * 2.40, py, 3.54), (0.14, 0.34, 0.32)), mat_copper, export_col, 0.0))

    # End gable timber headers above the input & output hoods
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"EndWall_{sy}", mp.bm_box((0.0, sy * 3.52, 2.75), (4.20, 0.38, 1.55)), mat_planks, export_col, 0.02))

    # 4. Standard Input0 (+Y = +4.00) & Output1 (-Y = -4.00) Port Hoods
    _add_chest_port_hood("InputHood", +1.0, mat_oak, mat_stone, mat_iron, mat_brass, export_col, parts, is_output=False)
    _add_chest_port_hood("OutputHood", -1.0, mat_oak, mat_stone, mat_iron, mat_brass, export_col, parts, is_output=True)

    ucx_boxes = [
        ("UCX_SM_FF_TimberStorageChest_01", (0.0, 0.0, 2.22), (4.85, 7.60, 4.44)),
        ("UCX_SM_FF_TimberStorageChest_02", (0.0, 0.0, 1.25), (2.80, 8.24, 2.50)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-12.5, -13.5, 13.5)), 4800.0, 7.5),
        ("Studio_Fill_Light", Vector((12.0, -9.5, 9.5)), 2100.0, 9.0),
        ("Studio_Rim_Light", Vector((9.5, 13.5, 12.0)), 2600.0, 7.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberStorageChest",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-12.2, -13.6, 8.4)),
        target=Vector((0.0, 0.0, 2.15)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=40.0,
        texels_per_meter=0.40,
        sockets=[
            ("Foot_01", (1.42, -4.41, 1.00)),
            ("Foot_02", (-1.42, -4.41, 1.00)),
            ("Foot_03", (-1.42, 4.41, 1.00)),
            ("Foot_04", (1.42, 4.41, 1.00)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_storage_chest())
