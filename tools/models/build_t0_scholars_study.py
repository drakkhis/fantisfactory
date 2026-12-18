#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 1 Scholar's Study / Alchemist's Desk (SM_FF_ScholarsStudy),
replacing vanilla MAM (Build_Mam_C).

Verified Coordinate Transform (MainMesh_static rot=(0,-90,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Vanilla MAM specimen props sit on top of desk at Blender X in [-1.80,+2.95], Y in [-1.05,-0.20], Z = +1.32m!
  - Desk surface built strictly flush at Z = +1.30m (X in [-3.75,+3.75], Y in [-1.55,+0.18]) with clean clearance
    over the trophy band so vanilla specimen trophies never clip!
  - foot_01: UE Local (-381.9,   0.0, 77.0) -> Blender (-3.819,  0.000, 0.77)
  - foot_02: UE Local (-200.3, 177.1, 77.0) -> Blender (-2.003, -1.771, 0.77)
  - foot_03: UE Local (+200.3, 177.1, 77.0) -> Blender (+2.003, -1.771, 0.77)
  - foot_04: UE Local (+381.9,  -0.1, 77.0) -> Blender (+3.819,  0.001, 0.77)
  - Vanilla bounds (Blender): X [-4.17,+4.17], Y [-2.58,+2.03], Z [0.06,+4.67] m

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_scholars_study.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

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
    / "MAM"
    / "Mesh"
    / "SM_Mam_02.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_ScholarsStudy.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_ScholarsStudy.fbx"
ICON_256 = ICON_DIR / "T_Icon_ScholarsStudy_256.png"
ICON_512 = ICON_DIR / "T_Icon_ScholarsStudy_512.png"


def build_scholars_study() -> int:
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
    mat_brass = mats["M_FF_Brass"]
    mat_leather = mats["M_FF_Leather"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Carved Stone Scholar's Dais (Z = 0.0..0.30m)
    parts.append(mp.create_part("DaisLower", mp.bm_frustum(0.0, 0.16, 4.10, 2.02, 3.98, 1.94, cy=-0.10), mat_stone, export_col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("DaisUpper", mp.bm_box((0.0, -0.04, 0.24), (7.68, 3.60, 0.16)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("FrontStoneStep", mp.bm_box((0.0, -2.18, 0.09), (4.60, 0.56, 0.18)), mat_stone, export_col, 0.02, bevel_segments=1))

    # 2. Monumental Carved Stone Desk Piers & Heavy Oak Desk Flush at Z = +1.30m
    for sx in (-1.0, 1.0):
        px = sx * 3.12
        parts.append(mp.create_part(f"DeskStoneLegBase_{sx}", mp.bm_frustum(0.30, 0.52, 0.62, 0.78, 0.48, 0.64, cx=px, cy=-0.68), mat_stone, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"DeskStoneShaft_{sx}", mp.bm_box((px, -0.68, 0.78), (0.76, 1.08, 0.54)), mat_stone, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"DeskStoneCap_{sx}", mp.bm_frustum(1.02, 1.14, 0.46, 0.62, 0.56, 0.72, cx=px, cy=-0.68), mat_stone, export_col, 0.02, bevel_segments=1))

    # Lower oak scroll stretcher shelf
    parts.append(mp.create_part("DeskScrollShelf", mp.bm_box((0.0, -0.68, 0.54), (5.50, 0.96, 0.10)), mat_oak, export_col, 0.015, bevel_segments=1))
    # Desk apron & oak top planks (TOP strictly at Z = +1.30m!)
    parts.append(mp.create_part("DeskApron", mp.bm_box((0.0, -0.68, 1.15), (7.05, 1.56, 0.12)), mat_oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("DeskTabletop", mp.bm_box((0.0, -0.68, 1.24), (7.50, 1.72, 0.12)), mat_planks, export_col, 0.012, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"DeskBrassCorner_{sx}_{sy}", mp.bm_box((sx * 3.68, -0.68 + sy * 0.80, 1.24), (0.24, 0.22, 0.14)), mat_brass, export_col, 0.008, bevel_segments=1))

    # 3. Left & Right Desk Corner Props (outside trophy zone X in [-1.85, +3.00])
    # Left end (X = -3.28m): Twin Brass Candelabra & Stacked Leather Tome Folio
    for side in (-1.0, 1.0):
        cx = side * 3.35
        cy = -1.10 if side < 0 else -0.35
        parts.append(mp.create_part(f"CandelabraBase_{side}", mp.bm_frustum(1.30, 1.40, 0.16, 0.16, 0.09, 0.09, cx=cx, cy=cy), mat_brass, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"CandelabraStem_{side}", mp.bm_cylinder((cx, cy, 1.62), 0.04, 0.48, 16, "Z"), mat_brass, export_col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"CandelabraCross_{side}", mp.bm_box((cx, cy, 1.82), (0.34, 0.06, 0.06)), mat_brass, export_col, 0.004, bevel_segments=1))
        for off in (-0.14, 0.0, 0.14):
            h = 0.20 if off == 0.0 else 0.15
            parts.append(mp.create_part(f"Candle_{side}_{off:.2f}", mp.bm_cylinder((cx + off, cy, 1.86 + h * 0.5), 0.032, h, 14, "Z"), mat_leather, export_col, 0.003, bevel_segments=1))
            parts.append(mp.create_part(f"Flame_{side}_{off:.2f}", mp.bm_cylinder((cx + off, cy, 1.89 + h), 0.022, 0.07, 12, "Z", radius2=0.004), mat_ember, export_col, 0.0, bevel_segments=1))

    # Leather bound books at X = -2.65m, Y = -0.30m (clear of specimens)
    book_mats = (mat_leather, mat_copper, mat_oak)
    for idx, bm_mat in enumerate(book_mats):
        parts.append(mp.create_part(f"DeskFolio_{idx}", mp.bm_box((-2.68 + idx * 0.03, -0.30, 1.35 + idx * 0.085), (0.42, 0.32, 0.078), (0.0, 0.0, -8.0 + idx * 9.0)), bm_mat, export_col, 0.006, bevel_segments=1))

    # Stone Mortar & Pestle at X = +3.32m, Y = -1.05m
    parts.append(mp.create_part("Mortar", mp.bm_cylinder((3.32, -1.05, 1.41), 0.16, 0.22, 24, "Z", radius2=0.22), mat_stone, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("MortarRim", mp.bm_tube_ring((3.32, -1.05, 1.51), 0.225, 0.165, 0.04, 24, "Z"), mat_brass, export_col, 0.004, bevel_segments=1))
    bm_pestle = mp.bm_cylinder((0.0, 0.0, 0.0), 0.035, 0.28, 14, "Z", radius2=0.048)
    bmesh.ops.transform(bm_pestle, matrix=Matrix.Translation((3.36, -1.05, 1.54)) @ Euler((math.radians(18.0), math.radians(12.0), 0.0)).to_matrix().to_4x4(), verts=bm_pestle.verts)
    parts.append(mp.create_part("Pestle", bm_pestle, mat_stone, export_col, 0.004, bevel_segments=1))

    # 4. Open-Air Scholar's Library Pavilion & Bookcase Alcove Behind Desk (Y = +0.42..+1.78m)
    for sx in (-1.0, 1.0):
        px = sx * 3.55
        for sy, py in ((-1.0, 0.42), (1.0, 1.68)):
            parts.append(mp.create_part(f"CanopyPost_{sx}_{sy}", mp.bm_box((px, py, 1.72), (0.30, 0.30, 2.86)), mat_oak, export_col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"SideEave_{sx}", mp.bm_box((px, 1.05, 3.16), (0.32, 1.62, 0.22)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"StudyGableFill_{sx}", mp.bm_frustum(3.16, 4.22, 0.09, 1.38, 0.09, 0.12, cx=px, cy=1.05), mat_planks, export_col, 0.015, bevel_segments=1))

    # Back Bookcase Wall & Oak Shelves (Y = +1.42..1.72m)
    parts.append(mp.create_part("LibraryBackPanel", mp.bm_box((0.0, 1.70, 1.74), (7.10, 0.20, 2.88)), mat_planks, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("LibraryHeader", mp.bm_box((0.0, 1.62, 3.16), (7.38, 0.34, 0.26)), mat_oak, export_col, 0.015, bevel_segments=1))
    for sz in (0.95, 1.62, 2.28):
        parts.append(mp.create_part(f"BookShelf_{sz:.2f}", mp.bm_box((0.0, 1.48, sz), (6.72, 0.46, 0.09)), mat_oak, export_col, 0.01, bevel_segments=1))
        for b in range(14):
            bx = -3.05 + b * 0.47
            bh = 0.34 + ((b * 7 + int(sz * 10)) % 3) * 0.06
            bmat = book_mats[(b + int(sz)) % 3]
            lean = (-6.0 if (b + int(sz)) % 2 == 0 else 6.0) if b % 5 == 0 else 0.0
            parts.append(mp.create_part(f"ShelfBook_{sz:.2f}_{b}", mp.bm_box((bx, 1.48, sz + 0.05 + bh * 0.5), (0.16, 0.28, bh), (0.0, lean, 0.0)), bmat, export_col, 0.006, bevel_segments=1))

    # Gabled Study Roof over Library Alcove (Z = 3.16..4.50m; +34 deg on -Y front slope tilts UP to ridge!)
    for sy, ang in ((-1.0, 34.0), (1.0, -34.0)):
        parts.append(mp.create_part(f"StudyRoof_{sy}", mp.bm_box((0.0, 1.05 + sy * 0.68, 3.74), (7.86, 1.72, 0.14), (ang, 0.0, 0.0)), mat_planks, export_col, 0.02, bevel_segments=1))
    mp.add_gable_roof_details(parts, "StudyRoof", (0.0, 1.05), 3.16, 4.26, 2.86, 7.86, "X", mat_oak, mat_iron, export_col, n_rafters=5, beam_t=0.14)

    # Hanging Brass Astrolabe / Orrery at Upper Cornice Center (Y = +0.50m, Z = 2.68m)
    parts.append(mp.create_part("OrreryMount", mp.bm_box((0.0, 0.92, 3.04), (0.24, 0.98, 0.14)), mat_oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("OrreryRingOuter", mp.bm_tube_ring((0.0, 0.48, 2.52), 0.46, 0.40, 0.07, 24, "Y"), mat_brass, export_col, 0.005, bevel_segments=1))
    bm_diag = mp.bm_tube_ring((0.0, 0.0, 0.0), 0.39, 0.34, 0.05, 24, "Z")
    bmesh.ops.transform(bm_diag, matrix=Matrix.Translation((0.0, 0.48, 2.52)) @ Euler((math.radians(35.0), math.radians(25.0), 0.0)).to_matrix().to_4x4(), verts=bm_diag.verts)
    parts.append(mp.create_part("OrreryRingDiag", bm_diag, mat_brass, export_col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("OrreryRingInner", mp.bm_tube_ring((0.0, 0.48, 2.52), 0.32, 0.26, 0.06, 24, "X"), mat_copper, export_col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("OrreryCore", mp.bm_cylinder((0.0, 0.48, 2.52), 0.11, 0.18, 18, "Z"), mat_ember, export_col, 0.01, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_ScholarsStudy_Dais", (0.0, -0.06, 0.16), (7.70, 3.65, 0.32)),
        ("UCX_SM_FF_ScholarsStudy_Desk", (0.0, -0.68, 0.80), (7.48, 1.70, 1.00)),
        ("UCX_SM_FF_ScholarsStudy_BackWall", (0.0, 1.54, 1.73), (7.38, 0.56, 2.86)),
        ("UCX_SM_FF_ScholarsStudy_PostL", (-3.55, 0.42, 1.73), (0.32, 0.32, 2.86)),
        ("UCX_SM_FF_ScholarsStudy_PostR", (3.55, 0.42, 1.73), (0.32, 0.32, 2.86)),
    ]
    # Exact sloped roof convex hulls covering BOTH front and rear pitched roof halves (Y in [-0.39, +2.49])
    ucx_bmeshes = [
        ("UCX_SM_FF_ScholarsStudy_RoofFront", mp.bm_box((0.0, 0.36, 3.74), (7.92, 1.82, 0.24), (34.0, 0.0, 0.0))),
        ("UCX_SM_FF_ScholarsStudy_RoofRear", mp.bm_box((0.0, 1.74, 3.74), (7.92, 1.82, 0.24), (-34.0, 0.0, 0.0))),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-10.5, -11.5, 11.5)), 3800.0, 7.0),
        ("Studio_Fill_Light", Vector((10.5, -8.5, 8.0)), 1600.0, 8.5),
        ("Studio_Rim_Light", Vector((7.5, 11.5, 10.5)), 2100.0, 7.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ScholarsStudy",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ucx_bmeshes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-9.2, -10.8, 6.8)),
        target=Vector((0.0, -0.10, 1.95)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=None if "--skip-icons" in sys.argv else ICON_256,
        icon_512=None if "--skip-icons" in sys.argv else ICON_512,
        qa_out=EXPORT_DIR / "qa" / "QA_SM_FF_ScholarsStudy.png",
        cam_lens=38.0,
        texels_per_meter=0.42,
        sockets=[
            ("foot_01", (-3.819, 0.0, 0.77)),
            ("foot_02", (-2.003, -1.771, 0.77)),
            ("foot_03", (2.003, -1.771, 0.77)),
            ("foot_04", (3.819, 0.001, 0.77)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_scholars_study())
