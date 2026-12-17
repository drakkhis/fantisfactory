#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 Conveyor Items & UI Icons:
  - SM_FF_AnthraciteCoal      (Desc_Coal)
  - SM_FF_IronGear            (Desc_Rotor)
  - SM_FF_ReinforcedTimber    (Desc_IronPlateReinforced)
  - SM_FF_DressedStoneFrame   (Desc_ModularFrame)
  - SM_FF_CopperSheet         (Desc_CopperSheet)
  - SM_FF_KilnCharcoal        (Desc_Biofuel)
  - SM_FF_ClockworkFraming    (Desc_SpaceElevatorPart_1)
  - SM_FF_PressedKindling     (Desc_GenericBiomass)

All items are XY-centered at (0,0), grounded cleanly at Z=0.00m for Satisfactory
belt sockets, <= 3,000 tris each, reuse shared M_FF_* materials (0 new ShaderMaps),
and export .blend + .fbx + 256/512 icons + 3-angle QA strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_items_pack.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier02" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 175.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    return export_col, mats


def _finalize_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.55,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector((0.0, 0.0, target_z)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=mp.QA_T2_DIR / f"QA_{name}.png",
    )


def _bm_octa_shard(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
) -> bmesh.types.BMesh:
    """Create a glossy sharp-cleaved anthracite / charcoal fracture prism."""
    bm = bmesh.new()
    rx, ry, rz = radii
    top = [
        bm.verts.new((-rx * 0.65, -ry * 0.60, rz * 0.85)),
        bm.verts.new((rx * 0.72, -ry * 0.52, rz)),
        bm.verts.new((rx * 0.58, ry * 0.70, rz * 0.80)),
        bm.verts.new((-rx * 0.75, ry * 0.58, rz * 0.92)),
    ]
    mid = [
        bm.verts.new((-rx, -ry * 0.85, 0.0)),
        bm.verts.new((rx * 0.95, -ry * 0.78, 0.05 * rz)),
        bm.verts.new((rx * 0.92, ry * 0.90, -0.04 * rz)),
        bm.verts.new((-rx * 0.88, ry * 0.85, 0.02 * rz)),
    ]
    bot = [
        bm.verts.new((-rx * 0.70, -ry * 0.62, -rz * 0.65)),
        bm.verts.new((rx * 0.68, -ry * 0.60, -rz * 0.65)),
        bm.verts.new((rx * 0.65, ry * 0.65, -rz * 0.65)),
        bm.verts.new((-rx * 0.68, ry * 0.62, -rz * 0.65)),
    ]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(4):
        inext = (i + 1) % 4
        bm.faces.new((mid[i], mid[inext], top[inext], top[i]))
        bm.faces.new((bot[i], bot[inext], mid[inext], mid[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def build_anthracite_coal() -> None:
    col, mats = _setup_item_scene()
    basalt, ember = mats["M_FF_DarkBasalt"], mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    chunks = [
        ((0.00, 0.00, 0.14), (0.36, 0.30, 0.20), (4.0, -5.0, 12.0), 401),
        ((-0.14, 0.09, 0.18), (0.24, 0.20, 0.16), (12.0, 8.0, 48.0), 402),
        ((0.15, -0.07, 0.15), (0.22, 0.19, 0.14), (-8.0, 10.0, -25.0), 403),
        ((0.03, 0.16, 0.12), (0.18, 0.16, 0.11), (6.0, -9.0, 68.0), 404),
    ]
    for idx, (c, sc, r, seed) in enumerate(chunks):
        parts.append(mp.create_part(f"Coal_Rock_{idx}", mp.bm_faceted_rock(c, sc, r, seed, 0.24), basalt, col, 0.007, bevel_segments=1))

    # Crisp fractured anthracite facet plates + subtle warm coal seam veins
    shards = [
        ((-0.04, -0.10, 0.19), (0.16, 0.11, 0.12), (-14.0, 16.0, 28.0)),
        ((0.10, 0.08, 0.21), (0.14, 0.10, 0.11), (18.0, -12.0, -40.0)),
    ]
    for idx, (c, rad, r) in enumerate(shards):
        parts.append(mp.create_part(f"Coal_Shard_{idx}", _bm_octa_shard(c, rad, r), basalt, col, 0.005, bevel_segments=1))

    for idx, (c, sz, r) in enumerate([
        ((0.02, 0.01, 0.19), (0.22, 0.035, 0.04), (8.0, -4.0, 32.0)),
        ((-0.07, -0.02, 0.16), (0.16, 0.030, 0.035), (-10.0, 14.0, -48.0)),
    ]):
        parts.append(mp.create_part(f"Coal_Seam_{idx}", mp.bm_box(c, sz, r), ember, col, 0.004, bevel_segments=1))

    scale = 2.20
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_AnthraciteCoal",
        parts,
        col,
        basalt,
        "T_Icon_AnthraciteCoal",
        (1.28 * scale, -1.28 * scale, 0.92 * scale),
        0.14 * scale,
        texels_per_meter=0.95,
    )


def build_iron_gear() -> None:
    col, mats = _setup_item_scene()
    iron, steel = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"]
    parts: list[bpy.types.Object] = []

    # Heavy 12-tooth chamfered outer spur rim + recessed central web + raised machined collar (<= 3k tris)
    parts.append(
        mp.create_part(
            "Gear_ToothedRim",
            mp.bm_spur_gear((0.0, 0.0, 0.06), outer_r=0.31, root_r=0.235, bore_r=0.19, thickness=0.105, n_teeth=12, axis="Z"),
            iron,
            col,
            0.004,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "Gear_RecessedWeb",
            mp.bm_tube_ring((0.0, 0.0, 0.055), r_outer=0.205, r_inner=0.105, depth=0.058, segments=16, axis="Z"),
            iron,
            col,
            0.0,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "Gear_HubCollar",
            mp.bm_tube_ring((0.0, 0.0, 0.070), r_outer=0.118, r_inner=0.054, depth=0.125, segments=16, axis="Z"),
            iron,
            col,
            0.005,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "Gear_BoreLiner",
            mp.bm_tube_ring((0.0, 0.0, 0.072), r_outer=0.066, r_inner=0.044, depth=0.136, segments=6, axis="Z"),
            steel,
            col,
            0.004,
            bevel_segments=1,
        )
    )
    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        parts.append(
            mp.create_part(
                f"Gear_WebRivet_{k}",
                mp.bm_cylinder((0.155 * math.cos(th), 0.155 * math.sin(th), 0.088), 0.015, 0.022, 8, "Z", radius2=0.011),
                steel,
                col,
                0.0,
                bevel_segments=1,
            )
        )
    for k in range(6):
        th_deg = k * 60.0
        parts.append(
            mp.create_part(
                f"Gear_Spoke_{k}",
                mp.bm_box((0.152 * math.cos(math.radians(th_deg)), 0.152 * math.sin(math.radians(th_deg)), 0.072), (0.095, 0.028, 0.044), (0.0, 0.0, th_deg)),
                iron,
                col,
                0.0,
                bevel_segments=1,
            )
        )

    _finalize_item("SM_FF_IronGear", parts, col, iron, "T_Icon_IronGear", (1.02, -1.06, 0.88), 0.07)


def build_reinforced_timber() -> None:
    col, mats = _setup_item_scene()
    oak, planks, iron = mats["M_FF_WarmOak"], mats["M_FF_TimberPlanks"], mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # 4 heavy oak slab planks arranged edge-to-edge matching T2_03 concept sheet
    for i, oy in enumerate((-0.21, -0.07, 0.07, 0.21)):
        mat_use = oak if (i % 2 == 0) else planks
        parts.append(mp.create_part(f"Reinf_Plank_{i}", mp.bm_box((0.0, oy, 0.048), (0.60, 0.132, 0.068)), mat_use, col, 0.007, bevel_segments=1))

    # 2 heavy riveted iron wrap-around cross-straps with dome rivet bosses
    for sx in (-0.18, 0.18):
        parts.append(mp.create_part(f"Reinf_Strap_{sx}", mp.bm_box((sx, 0.0, 0.048), (0.078, 0.588, 0.096)), iron, col, 0.006, bevel_segments=1))
        for ry in (-0.21, -0.07, 0.07, 0.21):
            parts.append(
                mp.create_part(
                    f"Reinf_Rivet_{sx}_{ry:.2f}",
                    mp.bm_cylinder((sx, ry, 0.098), 0.016, 0.018, 8, "Z", radius2=0.011),
                    iron,
                    col,
                    0.002,
                    bevel_segments=1,
                )
            )
    # 4 corner L-gussets tying plank corners cleanly
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"Reinf_Corner_{sx}_{sy}",
                    mp.bm_box((sx * 0.275, sy * 0.258, 0.050), (0.070, 0.070, 0.088)),
                    iron,
                    col,
                    0.005,
                    bevel_segments=1,
                )
            )

    _finalize_item("SM_FF_ReinforcedTimber", parts, col, iron, "T_Icon_ReinforcedTimber", (1.12, -1.12, 0.92), 0.05)


def build_dressed_stone_frame() -> None:
    col, mats = _setup_item_scene()
    stone, iron, steel = mats["M_FF_DressedStoneWall"], mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"]
    parts: list[bpy.types.Object] = []

    # Precision-cut dressed limestone core block with stepped chamfered faces
    parts.append(mp.create_part("Frame_StoneCore", mp.bm_box((0.0, 0.0, 0.21), (0.38, 0.38, 0.38)), stone, col, 0.018, bevel_segments=2))

    # Full open-edge riveted wrought-iron structural cage wrapping the stone block
    w, h = 0.21, 0.42
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Frame_Post_{sx}_{sy}", mp.bm_box((sx * w, sy * w, h * 0.5), (0.065, 0.065, h)), iron, col, 0.006, bevel_segments=1))
    for bz in (0.032, h - 0.032):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Frame_RailX_{bz:.2f}_{sy}", mp.bm_box((0.0, sy * w, bz), (w * 2.0 + 0.04, 0.055, 0.055)), iron, col, 0.005, bevel_segments=1))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"Frame_RailY_{bz:.2f}_{sx}", mp.bm_box((sx * w, 0.0, bz), (0.055, w * 2.0 + 0.04, 0.055)), iron, col, 0.005, bevel_segments=1))

    # Diagonal iron cramp straps & top steel lifting eye-ring
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Frame_DiagX_{sx}", mp.bm_beam((sx * w, -w + 0.02, 0.04), (sx * w, w - 0.02, h - 0.04), 0.038, 0.028), iron, col, 0.004, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Frame_DiagY_{sy}", mp.bm_beam((-w + 0.02, sy * w, 0.04), (w - 0.02, sy * w, h - 0.04), 0.038, 0.028), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Frame_EyeBoss", mp.bm_cylinder((0.0, 0.0, h - 0.01), 0.055, 0.04, 14, "Z"), steel, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Frame_EyeRing", mp.bm_tube_ring((0.0, 0.0, h + 0.045), 0.048, 0.028, 0.022, 16, "Y"), steel, col, 0.003, bevel_segments=1))

    _finalize_item("SM_FF_DressedStoneFrame", parts, col, iron, "T_Icon_DressedStoneFrame", (1.16, -1.16, 0.90), 0.22)


def build_copper_sheet() -> None:
    col, mats = _setup_item_scene()
    copper, patina, iron = mats["M_FF_Copper"], mats["M_FF_PatinaCopper"], mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # Stack of 4 staggered hammered copper sheets + verdigris corner trims & central iron strap
    offsets = [(0.00, 0.00, 0.015), (0.012, -0.010, 0.044), (-0.010, 0.008, 0.073), (0.004, -0.004, 0.102)]
    for i, (ox, oy, oz) in enumerate(offsets):
        parts.append(
            mp.create_part(
                f"CopperSheet_{i}",
                mp.bm_box((ox, oy, oz), (0.58, 0.44, 0.026)),
                patina if i == 1 else copper,
                col,
                0.005,
                bevel_segments=1,
            )
        )
    parts.append(mp.create_part("CopperSheet_Strap", mp.bm_box((0.0, 0.0, 0.062), (0.085, 0.478, 0.132)), iron, col, 0.005, bevel_segments=1))
    for sy in (-0.16, 0.16):
        parts.append(mp.create_part(f"CopperSheet_Rivet_{sy:.2f}", mp.bm_cylinder((0.0, sy, 0.132), 0.014, 0.016, 8, "Z", radius2=0.010), iron, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_CopperSheet", parts, col, copper, "T_Icon_CopperSheet", (1.10, -1.10, 0.88), 0.06)


def build_kiln_charcoal() -> None:
    col, mats = _setup_item_scene()
    basalt, ember = mats["M_FF_DarkBasalt"], mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 5 charred wood-billet logs stacked closely with ember glow fissures matching T2_03
    billets = [
        ((-0.12, -0.10, 0.075), 0.072, 0.56, (88.0, 6.0, 12.0)),
        ((0.12, -0.08, 0.075), 0.068, 0.54, (92.0, -8.0, -10.0)),
        ((0.00, 0.09, 0.082), 0.070, 0.58, (86.0, 10.0, 4.0)),
        ((-0.05, 0.00, 0.185), 0.066, 0.52, (94.0, -5.0, 18.0)),
        ((0.11, 0.06, 0.165), 0.056, 0.44, (84.0, 12.0, -16.0)),
    ]
    for i, (pos, rad, ln, rot) in enumerate(billets):
        bm = mp.bm_cylinder((0.0, 0.0, 0.0), rad, ln, 8, "Z", radius2=rad * 0.92)
        rot_m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(pos)) @ rot_m, verts=bm.verts)
        parts.append(mp.create_part(f"Charcoal_Billet_{i}", bm, basalt, col, 0.006, bevel_segments=1))

    # Glowing charcoal ember crevices nestled cleanly inside stacked billets
    for i, (c, sz, rot) in enumerate([
        ((-0.06, -0.04, 0.135), (0.045, 0.34, 0.040), (4.0, 0.0, 10.0)),
        ((0.05, 0.04, 0.125), (0.040, 0.30, 0.036), (-6.0, 0.0, -12.0)),
    ]):
        parts.append(mp.create_part(f"Charcoal_Ember_{i}", mp.bm_box(c, sz, rot), ember, col, 0.004, bevel_segments=1))

    _finalize_item("SM_FF_KilnCharcoal", parts, col, basalt, "T_Icon_KilnCharcoal", (1.16, -1.16, 0.88), 0.12)


def build_clockwork_framing() -> None:
    col, mats = _setup_item_scene()
    oak, iron, brass = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Open oak & wrought-iron cube cage matching T2_03 bottom-right study
    h = 0.21
    z_mid = h + 0.03
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Clock_Post_{sx}_{sy}", mp.bm_box((sx * h, sy * h, z_mid), (0.068, 0.068, h * 2.0 + 0.04)), oak, col, 0.007, bevel_segments=1))
    for sz in (-1.0, 1.0):
        zz = z_mid + sz * h
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Clock_RailX_{sz}_{sy}", mp.bm_box((0.0, sy * h, zz), (h * 2.0 + 0.04, 0.066, 0.066)), oak, col, 0.006, bevel_segments=1))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"Clock_RailY_{sz}_{sx}", mp.bm_box((sx * h, 0.0, zz), (0.066, h * 2.0 + 0.04, 0.066)), oak, col, 0.006, bevel_segments=1))

    # 8 riveted iron corner brackets + internal oak cross-bracing
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                parts.append(
                    mp.create_part(
                        f"Clock_Corner_{sx}_{sy}_{sz}",
                        mp.bm_box((sx * h, sy * h, z_mid + sz * h), (0.095, 0.095, 0.095)),
                        iron,
                        col,
                        0.006,
                        bevel_segments=1,
                    )
                )
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Clock_DiagY_{sy}", mp.bm_beam((-h + 0.02, sy * h, 0.05), (h - 0.02, sy * h, h * 2.0), 0.042, 0.042), oak, col, 0.005, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Clock_DiagX_{sx}", mp.bm_beam((sx * h, -h + 0.02, 0.05), (sx * h, h - 0.02, h * 2.0), 0.042, 0.042), oak, col, 0.005, bevel_segments=1))

    # Meshed interior brass + iron clockwork gears & drive shafts (sharp silhouette within <=3k tris)
    parts.append(mp.create_part("Clock_ShaftMain", mp.bm_cylinder((0.0, 0.0, z_mid), 0.024, h * 2.1, 10, "Y"), iron, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Clock_MainGear", mp.bm_spur_gear((0.0, 0.0, z_mid), 0.145, 0.105, 0.024, 0.055, n_teeth=10, axis="Y"), brass, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Clock_Pinion", mp.bm_spur_gear((0.105, 0.06, z_mid - 0.085), 0.085, 0.060, 0.020, 0.055, n_teeth=8, axis="Y"), iron, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Clock_CrownGear", mp.bm_spur_gear((-0.075, -0.05, z_mid + 0.075), 0.095, 0.068, 0.020, 0.048, n_teeth=8, axis="X"), brass, col, 0.0, bevel_segments=1))

    _finalize_item("SM_FF_ClockworkFraming", parts, col, iron, "T_Icon_ClockworkFraming", (1.24, -1.24, 0.96), 0.24)


def build_pressed_kindling() -> None:
    col, mats = _setup_item_scene()
    straw, planks, leather = mats["M_FF_GoldenStraw"], mats["M_FF_TimberPlanks"], mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Tightly pressed golden straw bale + neatly nested kindling billets cinched cleanly by twin leather straps
    parts.append(mp.create_part("Kindling_StrawCore", mp.bm_box((0.0, 0.0, 0.115), (0.56, 0.36, 0.21)), straw, col, 0.04, bevel_segments=2))
    for i, (pos, rad, rot) in enumerate([
        ((0.00, -0.09, 0.235), 0.028, (0.0, 90.0, 4.0)),
        ((0.00, 0.00, 0.245), 0.032, (0.0, 90.0, -3.0)),
        ((0.00, 0.09, 0.235), 0.027, (0.0, 90.0, 6.0)),
    ]):
        bm = mp.bm_cylinder((0.0, 0.0, 0.0), rad, 0.54, 8, "Z")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(pos)) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4(), verts=bm.verts)
        parts.append(mp.create_part(f"Kindling_Twig_{i}", bm, planks, col, 0.003, bevel_segments=1))

    for sx in (-0.15, 0.15):
        parts.append(mp.create_part(f"Kindling_Strap_{sx}", mp.bm_box((sx, 0.0, 0.145), (0.048, 0.395, 0.295)), leather, col, 0.008, bevel_segments=1))

    _finalize_item("SM_FF_PressedKindling", parts, col, leather, "T_Icon_PressedKindling", (1.14, -1.16, 0.90), 0.13)


def build_riveted_iron_plate() -> None:
    col, mats = _setup_item_scene()
    iron, steel, brass = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Thick, heavy bolted armor plate with bold raised perimeter frame, diagonal X-straps,
    # and 12 large domed warm-brass rivets + chunky central brass hex bolt (unmistakably
    # reinforced & riveted vs plain Wrought Iron Plate even at 48px inventory slot size).
    parts.append(mp.create_part("RivPlate_Base", mp.bm_box((0.0, 0.0, 0.030), (0.64, 0.52, 0.058)), iron, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("RivPlate_Deck", mp.bm_box((0.0, 0.0, 0.064), (0.48, 0.36, 0.018)), steel, col, 0.004, bevel_segments=1))

    # Raised heavy perimeter armor frame bars
    for sy in (-0.222, 0.222):
        parts.append(mp.create_part(f"RivPlate_FrameY_{sy:.3f}", mp.bm_box((0.0, sy, 0.072), (0.62, 0.076, 0.030)), iron, col, 0.006, bevel_segments=1))
    for sx in (-0.282, 0.282):
        parts.append(mp.create_part(f"RivPlate_FrameX_{sx:.3f}", mp.bm_box((sx, 0.0, 0.072), (0.076, 0.38, 0.030)), iron, col, 0.006, bevel_segments=1))

    # Bold diagonal X-reinforcement iron straps with clean 2 mm Z offset (zero coplanar overlap)
    for idx, (ang, z_off) in enumerate(((38.0, 0.079), (-38.0, 0.081))):
        parts.append(
            mp.create_part(
                f"RivPlate_DiagStrap_{idx}",
                mp.bm_box((0.0, 0.0, z_off), (0.58, 0.074, 0.020), rot_deg=(0.0, 0.0, ang)),
                steel,
                col,
                0.005,
                bevel_segments=1,
            )
        )

    # Heavy central octagonal collar + large prominent warm-brass hex lock bolt
    parts.append(mp.create_part("RivPlate_CenterCollar", mp.bm_cylinder((0.0, 0.0, 0.104), 0.095, 0.026, 8, "Z", radius2=0.082), iron, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("RivPlate_CenterBrassWasher", mp.bm_cylinder((0.0, 0.0, 0.120), 0.068, 0.014, 12, "Z", radius2=0.064), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("RivPlate_CenterBolt", mp.bm_cylinder((0.0, 0.0, 0.136), 0.044, 0.026, 6, "Z"), brass, col, 0.004, bevel_segments=1))

    # 4 beefy corner armor gusset blocks + large domed brass rivets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"RivPlate_Corner_{sx}_{sy}",
                    mp.bm_box((sx * 0.268, sy * 0.208, 0.056), (0.128, 0.128, 0.082)),
                    iron,
                    col,
                    0.007,
                    bevel_segments=1,
                )
            )
            parts.append(
                mp.create_part(
                    f"RivPlate_CornerRivet_{sx}_{sy}",
                    mp.bm_cylinder((sx * 0.266, sy * 0.206, 0.106), 0.032, 0.026, 10, "Z", radius2=0.020),
                    brass,
                    col,
                    0.005,
                    bevel_segments=1,
                )
            )

    # 4 prominent perimeter mid-edge brass rivets
    for rx, ry in ((0.0, -0.222), (0.0, 0.222), (-0.282, 0.0), (0.282, 0.0)):
        parts.append(
            mp.create_part(
                f"RivPlate_EdgeRivet_{rx:.3f}_{ry:.3f}",
                mp.bm_cylinder((rx, ry, 0.098), 0.028, 0.024, 10, "Z", radius2=0.017),
                brass,
                col,
                0.004,
                bevel_segments=1,
            )
        )

    # 4 inner diagonal-strap brass rivets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"RivPlate_DiagRivet_{sx}_{sy}",
                    mp.bm_cylinder((sx * 0.155, sy * 0.120, 0.104), 0.024, 0.020, 10, "Z", radius2=0.015),
                    brass,
                    col,
                    0.004,
                    bevel_segments=1,
                )
            )

    _finalize_item("SM_FF_RivetedIronPlate", parts, col, iron, "T_Icon_RivetedIronPlate", (0.86, -0.94, 1.08), 0.06)


def _bm_sack_torso() -> bmesh.types.BMesh:
    """Create a smooth, plump, pinched-neck burlap sack body grounded at Z=0."""
    bm = bmesh.new()
    segs = 22
    profile = [
        (0.000, 0.115),
        (0.025, 0.178),
        (0.085, 0.218),
        (0.155, 0.206),
        (0.215, 0.146),
        (0.245, 0.158),
        (0.285, 0.184),
        (0.285, 0.142),
        (0.230, 0.125),
    ]
    rings = []
    for z_val, rad in profile:
        ring = []
        for i in range(segs):
            th = 2.0 * math.pi * i / segs
            # Subtle organic cloth ripple in radial bulge
            wobble = 1.0 + (0.045 * math.sin(th * 5.0) if 0.04 < z_val < 0.27 else 0.0)
            ring.append(bm.verts.new((rad * wobble * math.cos(th), rad * wobble * math.sin(th), z_val)))
        rings.append(ring)

    # Bottom cap
    bot_center = bm.verts.new((0.0, 0.0, 0.0))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((bot_center, rings[0][inext], rings[0][i]))
    # Body quads
    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
    # Inner bottom floor
    inner_center = bm.verts.new((0.0, 0.0, 0.220))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((inner_center, rings[-1][i], rings[-1][inext]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_mulched_biomass() -> None:
    col, mats = _setup_item_scene()
    canvas = mats["M_FF_SailCanvas"]
    leather = mats["M_FF_Leather"]
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    straw = mats["M_FF_GoldenStraw"]
    parts: list[bpy.types.Object] = []

    # Smooth plump lathed burlap sack grounded cleanly at Z=0
    parts.append(mp.create_part("Mulch_SackBody", _bm_sack_torso(), canvas, col, 0.0, sharp_angle_deg=180.0))

    # Tightly knotted leather drawstring collar & trailing tie tails
    parts.append(mp.create_part("Mulch_Drawstring", mp.bm_tube_ring((0.0, 0.0, 0.218), 0.160, 0.136, 0.024, 20, "Z"), leather, col, 0.004, bevel_segments=1, sharp_angle_deg=180.0))
    parts.append(mp.create_part("Mulch_Knot", mp.bm_box((0.0, -0.156, 0.218), (0.044, 0.036, 0.036), (12.0, 8.0, 0.0)), leather, col, 0.008, bevel_segments=1))
    for sx in (-0.018, 0.018):
        parts.append(mp.create_part(f"Mulch_Tail_{sx:.3f}", mp.bm_beam((sx, -0.160, 0.210), (sx * 2.1, -0.194, 0.140), 0.016, 0.012), leather, col, 0.003, bevel_segments=1))

    # Brimming organic mulch mound (matte loam, shredded oak chips, sawdust, and golden straw — zero metal)
    parts.append(mp.create_part("Mulch_MoundCore", mp.bm_cylinder((0.0, 0.0, 0.246), 0.138, 0.090, 16, "Z", radius2=0.074), straw, col, 0.014, bevel_segments=1, sharp_angle_deg=180.0))
    chips = [
        ((-0.045, -0.035, 0.292), (0.115, 0.040, 0.022), (18.0, -24.0, 32.0), oak),
        ((0.050, 0.020, 0.300), (0.105, 0.036, 0.020), (-22.0, 18.0, -40.0), planks),
        ((0.005, -0.055, 0.284), (0.095, 0.036, 0.020), (30.0, 12.0, 75.0), oak),
        ((-0.020, 0.050, 0.288), (0.100, 0.038, 0.020), (-15.0, -28.0, 15.0), leather),
        ((0.002, 0.004, 0.320), (0.085, 0.038, 0.022), (14.0, -18.0, 58.0), oak),
        ((-0.042, 0.024, 0.304), (0.072, 0.034, 0.018), (22.0, 14.0, -25.0), leather),
    ]
    for i, (c, sz, rot, mat_use) in enumerate(chips):
        parts.append(mp.create_part(f"Mulch_Chip_{i}", mp.bm_box(c, sz, rot), mat_use, col, 0.005, bevel_segments=1))

    _finalize_item("SM_FF_MulchedBiomass", parts, col, canvas, "T_Icon_MulchedBiomass", (0.98, -1.02, 0.84), 0.17)


def build_guild_writ() -> None:
    col, mats = _setup_item_scene()
    canvas = mats["M_FF_SailCanvas"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Partially unfurled royal guild charter scroll: thick parchment sheet + twin scroll rolls
    parts.append(mp.create_part("Writ_ParchmentSheet", mp.bm_box((0.0, 0.0, 0.030), (0.44, 0.34, 0.018)), canvas, col, 0.005, bevel_segments=1))
    for sx in (-0.215, 0.215):
        parts.append(mp.create_part(f"Writ_ScrollRoll_{sx:.3f}", mp.bm_cylinder((sx, 0.0, 0.056), 0.054, 0.36, 18, "Y"), canvas, col, 0.005, bevel_segments=1, sharp_angle_deg=180.0))
        parts.append(mp.create_part(f"Writ_Dowel_{sx:.3f}", mp.bm_cylinder((sx, 0.0, 0.056), 0.022, 0.44, 12, "Y"), oak, col, 0.003, bevel_segments=1, sharp_angle_deg=180.0))
        for sy in (-0.228, 0.228):
            parts.append(mp.create_part(f"Writ_Finial_{sx:.3f}_{sy:.3f}", mp.bm_cylinder((sx, sy, 0.056), 0.032, 0.032, 12, "Y", radius2=0.022), brass, col, 0.004, bevel_segments=1, sharp_angle_deg=180.0))

    # Crossed leather binding strap & crisp warm burnished-copper/brass guild signet seal
    parts.append(mp.create_part("Writ_Strap", mp.bm_box((0.0, -0.02, 0.044), (0.38, 0.055, 0.014)), leather, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Writ_RibbonA", mp.bm_box((0.055, -0.115, 0.043), (0.042, 0.145, 0.012), (0.0, 0.0, -22.0)), leather, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Writ_RibbonB", mp.bm_box((-0.045, -0.115, 0.043), (0.042, 0.135, 0.012), (0.0, 0.0, 26.0)), leather, col, 0.002, bevel_segments=1))

    parts.append(mp.create_part("Writ_SealDisc", mp.bm_cylinder((0.01, -0.035, 0.060), 0.092, 0.024, 18, "Z", radius2=0.086), copper, col, 0.006, bevel_segments=1, sharp_angle_deg=180.0))
    parts.append(mp.create_part("Writ_SealRim", mp.bm_tube_ring((0.01, -0.035, 0.072), 0.088, 0.068, 0.016, 18, "Z"), copper, col, 0.004, bevel_segments=1, sharp_angle_deg=180.0))
    parts.append(mp.create_part("Writ_CrestRing", mp.bm_tube_ring((0.01, -0.035, 0.076), 0.054, 0.034, 0.012, 16, "Z"), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Writ_CrestBoss", mp.bm_cylinder((0.01, -0.035, 0.078), 0.022, 0.014, 6, "Z"), brass, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_GuildWrit", parts, col, canvas, "T_Icon_GuildWrit", (0.94, -0.96, 0.82), 0.06)


def main() -> int:
    build_anthracite_coal()
    build_iron_gear()
    build_reinforced_timber()
    build_riveted_iron_plate()
    build_dressed_stone_frame()
    build_copper_sheet()
    build_kiln_charcoal()
    build_clockwork_framing()
    build_pressed_kindling()
    build_mulched_biomass()
    build_guild_writ()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
