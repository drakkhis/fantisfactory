#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Resources & Items + UI Icons:
  - SM_FF_BrimstoneOre       (T_Icon_BrimstoneOre_{256,512} -> Desc_Sulfur_C)
  - SM_FF_SunGoldOre         (T_Icon_SunGoldOre_{256,512} -> Desc_OreGold_C)
  - SM_FF_SunGoldIngot       (T_Icon_SunGoldIngot_{256,512} -> Desc_GoldIngot_C)
  - SM_FF_SunGoldWire        (T_Icon_SunGoldWire_{256,512} -> Desc_HighSpeedWire_C)
  - SM_FF_BlastingPowder     (T_Icon_BlastingPowder_{256,512} -> Desc_Gunpowder_C)
  - SM_FF_MortaredSteelBeam  (T_Icon_MortaredSteelBeam_{256,512} -> Desc_SteelPlateReinforced_C)
  - SM_FF_MainspringDrum     (T_Icon_MainspringDrum_{256,512} -> Desc_Stator_C)
  - SM_FF_ClockworkEscapement(T_Icon_ClockworkEscapement_{256,512} -> Desc_Motor_C)
  - SM_FF_ClockworkCogitator (T_Icon_ClockworkCogitator_{256,512} -> Desc_CircuitBoard_C)
  - SM_FF_GuildTrussing        (T_Icon_GuildTrussing_{256,512} -> Desc_SpaceElevatorPart_2_C / Truss option)
  - SM_FF_AstralAstrolabe    (T_Icon_AstralAstrolabe_{256,512} -> Desc_SpaceElevatorPart_3_C)
  - SM_FF_ConjuredTimber     (T_Icon_ConjuredTimber_{256,512} -> Recipe_ConjuredTimber)

All models are XY-centered at (0,0), grounded cleanly at Z=0.00m, <= 5,000 tris each,
reuse shared M_FF_* materials + M_FF_EmberGlow MI_FF_* variants (0 new ShaderMaps),
and export .blend + .fbx + 256/512 UI icons + 3-angle QA strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_items_pack.py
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
import build_t3_items_pack as t3_items  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_T4_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 245.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 120.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 185.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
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

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    if tris > 5000:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds 5,000 budget!")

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
        qa_out=QA_T4_DIR / f"QA_{name}.png",
    )


def _bm_crystal_prism(
    center: tuple[float, float, float],
    radius: float,
    height: float,
    sides: int = 6,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    """Create a pointed hexagonal/polygonal mineral crystal spire with flat base and pyramid cap."""
    bm = bmesh.new()
    base_h = height * 0.66
    base_ring: list[bmesh.types.BMVert] = []
    mid_ring: list[bmesh.types.BMVert] = []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        base_ring.append(bm.verts.new((radius * c, radius * s, 0.0)))
        mid_ring.append(bm.verts.new((radius * 0.90 * c, radius * 0.90 * s, base_h)))
    apex = bm.verts.new((0.0, 0.0, height))

    bm.faces.new(list(reversed(base_ring)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((base_ring[k], base_ring[kn], mid_ring[kn], mid_ring[k]))
        bm.faces.new((mid_ring[k], mid_ring[kn], apex))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_tilted_ring(
    center: tuple[float, float, float],
    r_outer: float,
    r_inner: float,
    depth: float,
    rot_deg: tuple[float, float, float],
    segments: int = 24,
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer, r_inner, depth, segments, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def build_brimstone_ore() -> None:
    """Dark volcanic basalt clump studded with vibrant yellow-amber crystalline sulfur prisms."""
    col, mats = _setup_item_scene()
    basalt = mats["M_FF_DarkBasalt"]
    sulfur = mats["M_FF_Brimstone"]
    parts: list[bpy.types.Object] = []

    rocks = [
        ((0.0, 0.0, 0.13), (0.34, 0.30, 0.19), (4.0, -5.0, 14.0), 4011),
        ((-0.12, 0.08, 0.15), (0.21, 0.18, 0.14), (9.0, 7.0, 52.0), 4012),
        ((0.14, -0.06, 0.12), (0.19, 0.17, 0.12), (-7.0, 9.0, -30.0), 4013),
    ]
    for idx, (c, sc, r, seed) in enumerate(rocks):
        parts.append(mp.create_part(f"Brim_Basalt_{idx}", mp.bm_faceted_rock(c, sc, r, seed, 0.22), basalt, col, 0.006, bevel_segments=1))

    crystals = [
        ((0.01, -0.02, 0.16), 0.076, 0.26, 6, (10.0, -14.0, 22.0)),
        ((-0.09, -0.08, 0.14), 0.058, 0.20, 6, (-22.0, -24.0, -18.0)),
        ((0.11, 0.06, 0.15), 0.056, 0.19, 6, (20.0, 26.0, 40.0)),
        ((-0.06, 0.11, 0.15), 0.050, 0.17, 5, (-28.0, 14.0, 75.0)),
        ((0.07, -0.11, 0.13), 0.046, 0.16, 6, (26.0, -16.0, -55.0)),
        ((0.00, 0.04, 0.18), 0.044, 0.17, 6, (-8.0, 12.0, 5.0)),
    ]
    for idx, (c, rad, h, sides, rot) in enumerate(crystals):
        parts.append(mp.create_part(f"Brim_Crystal_{idx}", _bm_crystal_prism(c, rad, h, sides, rot), sulfur, col, 0.003, bevel_segments=1))

    scale = 2.45
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_BrimstoneOre",
        parts,
        col,
        basalt,
        "T_Icon_BrimstoneOre",
        (0.82 * scale, -0.84 * scale, 0.64 * scale),
        0.16 * scale,
        texels_per_meter=0.95,
    )


def build_sungold_ore() -> None:
    """Cleaved dark stone ore mass laced with hammered royal Sun-Gold metallic veins & nuggets."""
    col, mats = _setup_item_scene()
    rock = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_RoughStone"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    rocks = [
        ((0.0, 0.0, 0.14), (0.35, 0.30, 0.20), (3.0, -4.0, 18.0), 4021),
        ((-0.11, 0.09, 0.16), (0.22, 0.19, 0.15), (10.0, 8.0, -42.0), 4022),
        ((0.12, -0.08, 0.13), (0.20, 0.17, 0.13), (-8.0, 11.0, 35.0), 4023),
    ]
    for idx, (c, sc, r, seed) in enumerate(rocks):
        mat = rock if idx < 2 else stone
        parts.append(mp.create_part(f"SunOre_Rock_{idx}", mp.bm_faceted_rock(c, sc, r, seed, 0.22), mat, col, 0.007, bevel_segments=1))

    veins = [
        ((0.02, -0.03, 0.18), (0.078, 0.064, 0.23), (18.0, -22.0, 15.0)),
        ((-0.10, -0.04, 0.16), (0.064, 0.054, 0.18), (-26.0, -18.0, 50.0)),
        ((0.10, 0.07, 0.17), (0.060, 0.050, 0.17), (24.0, 20.0, -25.0)),
        ((-0.02, 0.06, 0.19), (0.052, 0.046, 0.16), (8.0, 14.0, -12.0)),
    ]
    for idx, (c, sc, r) in enumerate(veins):
        parts.append(mp.create_part(f"SunOre_Vein_{idx}", mp.bm_faceted_rock(c, sc, r, 4025 + idx, 0.18), gold, col, 0.004, bevel_segments=1))

    parts.append(mp.create_part("SunOre_RibA", mp.bm_beam((-0.14, -0.06, 0.17), (0.14, 0.05, 0.22), 0.036, 0.030), gold, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("SunOre_RibB", mp.bm_beam((-0.05, 0.11, 0.15), (0.08, -0.10, 0.19), 0.030, 0.026), gold, col, 0.004, bevel_segments=1))

    # Clean rock n-gons and degenerate zero-area faces for AAA Stage 1 hygiene
    for obj in parts:
        bm_clean = bmesh.new()
        bm_clean.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(bm_clean, dist=1e-4, edges=bm_clean.edges)
        ngons = [f for f in bm_clean.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm_clean, faces=ngons)
        bmesh.ops.recalc_face_normals(bm_clean, faces=bm_clean.faces)
        bm_clean.to_mesh(obj.data)
        bm_clean.free()

    scale = 2.60
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_SunGoldOre",
        parts,
        col,
        rock,
        "T_Icon_SunGoldOre",
        (0.76 * scale, -0.78 * scale, 0.56 * scale),
        0.15 * scale,
        texels_per_meter=0.95,
    )


def build_sungold_ingot() -> None:
    """Royal bullion bar of cast Sun-Gold with chamfered brass cradle ribs & sunburst boss."""
    col, mats = _setup_item_scene()
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    glow = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("SunIngot_Body", t3_items._bm_ingot_bar(0.52, 0.23, 0.42, 0.155, 0.13, 0.0), gold, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("SunIngot_BaseLip", mp.bm_box((0.0, 0.0, 0.014), (0.54, 0.25, 0.028)), brass, col, 0.004, bevel_segments=1))

    for sx in (-0.145, 0.145):
        parts.append(mp.create_part(f"SunIngot_Band_{sx:.2f}", mp.bm_box((sx, 0.0, 0.128), (0.030, 0.155, 0.020)), brass, col, 0.003, bevel_segments=1))

    parts.append(mp.create_part("SunIngot_SunSeal", mp.bm_cylinder((0.0, 0.0, 0.138), 0.055, 0.018, 12, "Z"), gold, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("SunIngot_Jewel", mp.bm_cylinder((0.0, 0.0, 0.148), 0.024, 0.012, 8, "Z"), glow, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_SunGoldIngot", parts, col, gold, "T_Icon_SunGoldIngot", (0.94, -0.98, 0.78), 0.07)


def build_sungold_wire() -> None:
    """Varnished mahogany & brass flanged spool densely wound with Sun-Gold filigree wire."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Spool_BotFlange", mp.bm_cylinder((0.0, 0.0, 0.022), 0.20, 0.036, 20, "Z"), mahogany, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_BotBrass", mp.bm_tube_ring((0.0, 0.0, 0.022), 0.206, 0.185, 0.024, 20, "Z"), brass, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_TopFlange", mp.bm_cylinder((0.0, 0.0, 0.308), 0.20, 0.036, 20, "Z"), mahogany, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_TopBrass", mp.bm_tube_ring((0.0, 0.0, 0.308), 0.206, 0.185, 0.024, 20, "Z"), brass, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_HubCore", mp.bm_cylinder((0.0, 0.0, 0.165), 0.068, 0.295, 14, "Z"), iron, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_AxleCap", mp.bm_cylinder((0.0, 0.0, 0.328), 0.045, 0.020, 12, "Z"), brass, col, 0.003, bevel_segments=1))

    # Multi-turn wire coil drum + outer filigree helical coil
    parts.append(mp.create_part("Spool_WireCore", mp.bm_cylinder((0.0, 0.0, 0.165), 0.145, 0.242, 20, "Z"), gold, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Spool_CoilOuter", mp.bm_coil_spring((0.0, 0.0, 0.165), 0.152, 0.014, 0.228, turns=7.0, steps_per_turn=14, wire_sides=6, axis="Z"), gold, col, 0.0, bevel_segments=1, sharp_angle_deg=180.0))

    for k in range(4):
        th = math.radians(45.0 + 90.0 * k)
        parts.append(mp.create_part(f"Spool_TopBolt_{k}", mp.bm_cylinder((0.145 * math.cos(th), 0.145 * math.sin(th), 0.328), 0.013, 0.012, 6, "Z"), brass, col, 0.0))

    # Smooth 9-point drawn Sun-Gold filigree tail resting neatly along the lower flange
    lead_pts = [
        (0.14 * math.cos(th), 0.14 * math.sin(th), 0.055 - 0.028 * (i / 8.0))
        if False else (
            (0.145 + 0.045 * math.sin(i * 0.35)) * math.cos(-0.2 - i * 0.22),
            (0.145 + 0.045 * math.sin(i * 0.35)) * math.sin(-0.2 - i * 0.22),
            0.052 if i == 0 else max(0.022, 0.052 - 0.014 * i),
        )
        for i in range(9)
    ]
    parts.append(mp.create_part("Spool_WireLead", t3_items._bm_curved_handle(lead_pts, rad_y=0.010, rad_r=0.010), gold, col, 0.0, sharp_angle_deg=180.0))

    _finalize_item("SM_FF_SunGoldWire", parts, col, mahogany, "T_Icon_SunGoldWire", (0.98, -0.98, 0.78), 0.16)


def build_blasting_powder() -> None:
    """Banded oak powder keg with brimstone warning seal boss & coiled ember fuse."""
    col, mats = _setup_item_scene()
    oak = mats["M_FF_WarmOak"]
    mahogany = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    sulfur = mats["M_FF_Brimstone"]
    leather = mats["M_FF_Leather"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Coopered barrel torso (lower, bulge, upper + recessed oak heads)
    parts.append(mp.create_part("Keg_Lower", mp.bm_cylinder((0.0, 0.0, 0.105), 0.155, 0.21, 16, "Z", radius2=0.198), oak, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Keg_Upper", mp.bm_cylinder((0.0, 0.0, 0.305), 0.198, 0.20, 16, "Z", radius2=0.155), oak, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Keg_TopHead", mp.bm_cylinder((0.0, 0.0, 0.392), 0.148, 0.024, 16, "Z"), mahogany, col, 0.003, bevel_segments=1))

    for hz, rad in ((0.035, 0.166), (0.145, 0.194), (0.265, 0.194), (0.375, 0.166)):
        parts.append(mp.create_part(f"Keg_Hoop_{hz:.2f}", mp.bm_tube_ring((0.0, 0.0, hz), rad + 0.011, rad - 0.006, 0.026, 16, "Z"), iron, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))

    # Front brimstone hazard medallion + top brass bung & smooth braided hemp fuse
    parts.append(mp.create_part("Keg_FrontRing", mp.bm_cylinder((0.0, -0.196, 0.205), 0.058, 0.024, 12, "Y"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Keg_FrontSulfur", mp.bm_cylinder((0.0, -0.205, 0.205), 0.040, 0.016, 6, "Y"), sulfur, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Keg_TopBung", mp.bm_cylinder((0.04, -0.02, 0.408), 0.032, 0.026, 10, "Z"), brass, col, 0.003, bevel_segments=1))

    fuse_pts = [
        (0.04 + 0.055 * (1.0 - math.cos(t)), -0.02 - 0.02 * math.sin(t), 0.42 + 0.075 * math.sin(t * 0.72))
        for t in [math.pi * i / 8.0 for i in range(9)]
    ]
    parts.append(mp.create_part("Keg_Fuse", t3_items._bm_curved_handle(fuse_pts, rad_y=0.009, rad_r=0.009), leather, col, 0.0, sharp_angle_deg=180.0))
    parts.append(mp.create_part("Keg_FuseEmber", t3_items._bm_sphere(fuse_pts[-1], 0.013, 8, 6), ember, col, 0.0, sharp_angle_deg=180.0))

    _finalize_item("SM_FF_BlastingPowder", parts, col, oak, "T_Icon_BlastingPowder", (0.98, -0.98, 0.80), 0.21)


def build_mortared_steel_beam() -> None:
    """Heavy Crucible Steel I-beam encased inside dressed stone masonry & brass tension clamps."""
    col, mats = _setup_item_scene()
    iron = mats["M_FF_WroughtIron"]
    steel = mats["M_FF_MithrilSteel"]
    stone = mats["M_FF_DressedStoneWall"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("MBeam_BotFlange", mp.bm_box((0.0, 0.0, 0.024), (0.64, 0.21, 0.040)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("MBeam_TopFlange", mp.bm_box((0.0, 0.0, 0.196), (0.64, 0.21, 0.040)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("MBeam_CoreWeb", mp.bm_box((0.0, 0.0, 0.110), (0.60, 0.040, 0.155)), steel, col, 0.003, bevel_segments=1))

    # Dressed-stone mortared encasement sleeves clamping the central beam span
    for sx in (-0.11, 0.11):
        parts.append(mp.create_part(f"MBeam_StoneBlock_{sx:.2f}", mp.bm_box((sx, 0.0, 0.112), (0.19, 0.255, 0.228)), stone, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("MBeam_BrassBinder", mp.bm_box((0.0, 0.0, 0.112), (0.042, 0.272, 0.244)), brass, col, 0.005, bevel_segments=1))
    for ex in (-0.29, 0.29):
        parts.append(mp.create_part(f"MBeam_EndCap_{ex:.2f}", mp.bm_box((ex, 0.0, 0.110), (0.036, 0.235, 0.220)), brass, col, 0.004, bevel_segments=1))

    for rx in (-0.23, 0.0, 0.23):
        rz = 0.236 if abs(rx) < 0.05 else 0.218
        for ry in (-0.075, 0.075):
            parts.append(mp.create_part(f"MBeam_Rivet_{rx:.2f}_{ry:.2f}", mp.bm_cylinder((rx, ry, rz), 0.013, 0.014, 6, "Z"), brass, col, 0.0))

    _finalize_item("SM_FF_MortaredSteelBeam", parts, col, steel, "T_Icon_MortaredSteelBeam", (1.08, -1.08, 0.86), 0.11)


def build_mainspring_drum() -> None:
    """Open-faced brass clockwork stator drum revealing coiled steel mainspring & Sun-Gold coils."""
    col, mats = _setup_item_scene()
    brass = mats["M_FF_Brass"]
    steel = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Drum_Plinth", mp.bm_box((0.0, 0.0, 0.022), (0.44, 0.34, 0.044)), iron, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Drum_OuterCase", mp.bm_tube_ring((0.0, 0.0, 0.22), 0.215, 0.172, 0.18, 18, "Y"), brass, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Drum_BackPlate", mp.bm_cylinder((0.0, 0.078, 0.22), 0.205, 0.028, 18, "Y"), iron, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Drum_CenterAxle", mp.bm_cylinder((0.0, -0.02, 0.22), 0.044, 0.22, 12, "Y"), steel, col, 0.003, bevel_segments=1))

    # Visible spiral mainspring ribbon rings + 6 Sun-Gold stator pole coils around inner perimeter
    for idx, r_ring in enumerate((0.072, 0.100, 0.128)):
        parts.append(mp.create_part(f"Drum_Spring_{idx}", mp.bm_tube_ring((0.0, -0.01, 0.22), r_ring + 0.009, r_ring, 0.11, 16, "Y"), steel, col, 0.0, sharp_angle_deg=50.0))

    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        px, pz = 0.155 * math.cos(th), 0.22 + 0.155 * math.sin(th)
        parts.append(mp.create_part(f"Drum_GoldPole_{k}", mp.bm_cylinder((px, -0.015, pz), 0.024, 0.12, 8, "Y"), gold, col, 0.0, sharp_angle_deg=50.0))
        lx, lz = 0.224 * math.cos(th), 0.22 + 0.224 * math.sin(th)
        parts.append(mp.create_part(f"Drum_BoltLug_{k}", mp.bm_cylinder((lx, -0.02, lz), 0.016, 0.14, 6, "Y"), steel, col, 0.0, sharp_angle_deg=50.0))

    # Outer driven ratchet gear ring
    parts.append(mp.create_part("Drum_CrownGear", mp.bm_spur_gear((0.0, 0.048, 0.22), 0.236, 0.205, 0.165, 0.032, n_teeth=12, axis="Y"), gold, col, 0.0))

    _finalize_item("SM_FF_MainspringDrum", parts, col, brass, "T_Icon_MainspringDrum", (0.98, -1.04, 0.80), 0.21)


def build_clockwork_escapement() -> None:
    """Precision horological gear-train motor with brass frame bridges, meshing gears & cyan jewel."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Esc_Base", mp.bm_box((0.0, 0.0, 0.026), (0.50, 0.34, 0.052)), mahogany, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Esc_BackPlate", mp.bm_box((0.0, 0.095, 0.215), (0.44, 0.032, 0.34)), brass, col, 0.005, bevel_segments=1))
    # Open brass H-bridge securing all 4 corner pillars while leaving the gear train openly visible
    for sx in (-0.17, 0.17):
        parts.append(mp.create_part(f"Esc_FrontStile_{sx:.2f}", mp.bm_box((sx, -0.095, 0.20), (0.044, 0.026, 0.25)), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Esc_FrontCross", mp.bm_box((0.0, -0.095, 0.20), (0.38, 0.024, 0.056)), brass, col, 0.004, bevel_segments=1))

    for px, pz in ((-0.17, 0.10), (0.17, 0.10), (-0.17, 0.30), (0.17, 0.30)):
        parts.append(mp.create_part(f"Esc_Pillar_{px}_{pz}", mp.bm_cylinder((px, 0.0, pz), 0.018, 0.19, 10, "Y"), steel, col, 0.002))

    # Three meshing spur gears at distinct Y planes + arbors
    parts.append(mp.create_part("Esc_MainGear", mp.bm_spur_gear((-0.08, 0.015, 0.20), 0.135, 0.108, 0.036, 0.032, n_teeth=12, axis="Y"), gold, col, 0.0))
    parts.append(mp.create_part("Esc_PinionGear", mp.bm_spur_gear((0.10, 0.015, 0.16), 0.075, 0.056, 0.022, 0.032, n_teeth=8, axis="Y"), steel, col, 0.0))
    parts.append(mp.create_part("Esc_EscWheel", mp.bm_spur_gear((0.07, -0.035, 0.29), 0.082, 0.062, 0.024, 0.026, n_teeth=10, axis="Y"), brass, col, 0.0))

    for gx, gy, gz, m in ((-0.08, -0.01, 0.20, steel), (0.10, -0.01, 0.16, brass), (0.07, -0.02, 0.29, steel)):
        parts.append(mp.create_part(f"Esc_Axle_{gx:.2f}_{gz:.2f}", mp.bm_cylinder((gx, gy, gz), 0.020, 0.21, 10, "Y"), m, col, 0.002))

    # Glowing cyan arcane ruby jewel bearing + anchor pallet fork
    parts.append(mp.create_part("Esc_JewelCap", mp.bm_cylinder((-0.08, -0.115, 0.20), 0.026, 0.018, 12, "Y"), cyan, col, 0.002))
    parts.append(mp.create_part("Esc_PalletArmL", mp.bm_beam((0.07, -0.055, 0.37), (-0.01, -0.055, 0.31), 0.020, 0.016), gold, col, 0.002))
    parts.append(mp.create_part("Esc_PalletArmR", mp.bm_beam((0.07, -0.055, 0.37), (0.15, -0.055, 0.31), 0.020, 0.016), gold, col, 0.002))

    _finalize_item("SM_FF_ClockworkEscapement", parts, col, brass, "T_Icon_ClockworkEscapement", (1.02, -1.06, 0.82), 0.20)


def build_clockwork_cogitator() -> None:
    """Mahogany & brass mechanical computing plate with interlocking Sun-Gold dials & cyan studs."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Thick chamfered mahogany & brass-edged computing board resting slightly tilted for icon readability
    parts.append(mp.create_part("Cog_Board", mp.bm_box((0.0, 0.0, 0.036), (0.56, 0.44, 0.044)), mahogany, col, 0.006, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Cog_Corner_{sx}_{sy}", mp.bm_box((sx * 0.245, sy * 0.185, 0.042), (0.095, 0.095, 0.058)), brass, col, 0.004, bevel_segments=1))

    # Raised brass & Sun-Gold gear array + counter dial drums + trace rails
    parts.append(mp.create_part("Cog_GearBig", mp.bm_spur_gear((-0.10, -0.03, 0.074), 0.115, 0.092, 0.028, 0.026, n_teeth=12, axis="Z"), gold, col, 0.0))
    parts.append(mp.create_part("Cog_GearMid", mp.bm_spur_gear((0.09, -0.05, 0.074), 0.082, 0.064, 0.022, 0.026, n_teeth=10, axis="Z"), steel, col, 0.0))
    parts.append(mp.create_part("Cog_GearTop", mp.bm_spur_gear((0.06, 0.10, 0.074), 0.068, 0.052, 0.018, 0.026, n_teeth=10, axis="Z"), brass, col, 0.0))

    parts.append(mp.create_part("Cog_TraceRail", mp.bm_box((0.0, 0.135, 0.064), (0.40, 0.024, 0.016)), gold, col, 0.002))
    parts.append(mp.create_part("Cog_TraceCross", mp.bm_box((-0.18, -0.02, 0.064), (0.024, 0.30, 0.016)), gold, col, 0.002))

    # Three glowing arcane cyan logic crystals clear of gear teeth + brass/steel center gear arbors
    for idx, cx in enumerate((-0.155, -0.075, 0.005)):
        parts.append(mp.create_part(f"Cog_CrystalBase_{idx}", mp.bm_cylinder((cx, -0.172, 0.066), 0.022, 0.016, 8, "Z"), brass, col, 0.002))
        parts.append(mp.create_part(f"Cog_Crystal_{idx}", mp.bm_cylinder((cx, -0.172, 0.082), 0.015, 0.018, 8, "Z"), cyan, col, 0.002))
    parts.append(mp.create_part("Cog_CenterHub", mp.bm_cylinder((-0.10, -0.03, 0.092), 0.024, 0.018, 10, "Z"), cyan, col, 0.002))
    parts.append(mp.create_part("Cog_ArborMid", mp.bm_cylinder((0.09, -0.05, 0.082), 0.020, 0.024, 10, "Z"), gold, col, 0.002))
    parts.append(mp.create_part("Cog_ArborTop", mp.bm_cylinder((0.06, 0.10, 0.082), 0.016, 0.024, 10, "Z"), steel, col, 0.002))

    _finalize_item("SM_FF_ClockworkCogitator", parts, col, mahogany, "T_Icon_ClockworkCogitator", (0.98, -1.04, 0.88), 0.06)


def build_guild_trussing() -> None:
    """Open gothic Crucible Steel & Brass triangular lattice truss with stone corner bosses."""
    col, mats = _setup_item_scene()
    steel = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    stone = mats["M_FF_DressedStoneWall"]
    parts: list[bpy.types.Object] = []

    rx, ry = 0.22, 0.20
    z0, z1 = 0.032, 0.44
    pts_bot = [(-rx, -ry, z0), (rx, -ry, z0), (0.0, ry, z0)]
    pts_top = [(-rx, -ry, z1), (rx, -ry, z1), (0.0, ry, z1)]

    # Three heavy corner chords + triangular bottom & top frames + dressed stone base keystones
    for idx in range(3):
        inext = (idx + 1) % 3
        parts.append(mp.create_part(f"GTruss_Vert_{idx}", mp.bm_beam(pts_bot[idx], pts_top[idx], 0.056, 0.056), steel, col, 0.005, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_Bot_{idx}", mp.bm_beam(pts_bot[idx], pts_bot[inext], 0.052, 0.052), iron, col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_Top_{idx}", mp.bm_beam(pts_top[idx], pts_top[inext], 0.052, 0.052), iron, col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_DiagA_{idx}", mp.bm_beam(pts_bot[idx], pts_top[inext], 0.032, 0.032), brass, col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_DiagB_{idx}", mp.bm_beam(pts_top[idx], pts_bot[inext], 0.032, 0.032), brass, col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_FootStone_{idx}", mp.bm_box(pts_bot[idx], (0.095, 0.095, 0.064)), stone, col, 0.006, bevel_segments=1))
        parts.append(mp.create_part(f"GTruss_TopCap_{idx}", mp.bm_box(pts_top[idx], (0.090, 0.090, 0.056)), brass, col, 0.005, bevel_segments=1))

    # Central horizontal guild seal ring + radial spoke struts + X-crossing gusset collars (zero Z-fighting!)
    z_mid = (z0 + z1) * 0.5
    boss_pt = (0.0, -0.02, z_mid)
    parts.append(mp.create_part("GTruss_CenterRing", mp.bm_tube_ring(boss_pt, 0.135, 0.100, 0.038, 16, "Z"), gold, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("GTruss_CenterBoss", mp.bm_cylinder(boss_pt, 0.048, 0.085, 10, "Z"), brass, col, 0.003, bevel_segments=1))
    for idx in range(3):
        inext = (idx + 1) % 3
        p_a, p_b = pts_bot[idx], pts_bot[inext]
        cross_pt = ((p_a[0] + p_b[0]) * 0.5, (p_a[1] + p_b[1]) * 0.5, z_mid)
        parts.append(mp.create_part(f"GTruss_XGusset_{idx}", mp.bm_box(cross_pt, (0.056, 0.056, 0.064)), iron, col, 0.005, bevel_segments=1))
        chord_pt = (pts_bot[idx][0], pts_bot[idx][1], z_mid)
        parts.append(mp.create_part(f"GTruss_Spoke_{idx}", mp.bm_beam(boss_pt, chord_pt, 0.028, 0.028), brass, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_GuildTrussing", parts, col, steel, "T_Icon_GuildTrussing", (1.22, -1.24, 0.96), z_mid)


def build_astral_astrolabe() -> None:
    """Ornate nested Sun-Gold & Brass armillary sphere cradling a luminous cyan crystal core."""
    col, mats = _setup_item_scene()
    basalt = mats["M_FF_DarkBasalt"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Octagonal dark basalt & brass meridian pedestal
    parts.append(mp.create_part("Astro_Plinth", mp.bm_cylinder((0.0, 0.0, 0.028), 0.21, 0.056, 8, "Z", radius2=0.18), basalt, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Astro_BrassRim", mp.bm_cylinder((0.0, 0.0, 0.062), 0.175, 0.022, 16, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Astro_Stem", mp.bm_cylinder((0.0, 0.0, 0.105), 0.050, 0.080, 12, "Z", radius2=0.036), gold, col, 0.004, bevel_segments=1))

    cz = 0.305
    # Four nested celestial rings: outer meridian, horizon equator, tilted ecliptic, inner colure
    parts.append(mp.create_part("Astro_Meridian", _bm_tilted_ring((0.0, 0.0, cz), 0.225, 0.194, 0.028, (90.0, 0.0, 12.0), 18), brass, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Astro_Equator", _bm_tilted_ring((0.0, 0.0, cz), 0.205, 0.178, 0.026, (20.0, -18.0, 0.0), 18), gold, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Astro_Ecliptic", _bm_tilted_ring((0.0, 0.0, cz), 0.175, 0.150, 0.024, (65.0, 35.0, -25.0), 16), gold, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Astro_InnerRing", _bm_tilted_ring((0.0, 0.0, cz), 0.132, 0.110, 0.020, (-52.0, 42.0, 20.0), 16), brass, col, 0.0, sharp_angle_deg=50.0))

    # Polar axis spire & faceted luminous arcane crystal core
    parts.append(mp.create_part("Astro_AxisRod", mp.bm_cylinder((0.0, 0.0, cz), 0.012, 0.45, 8, "Z"), brass, col, 0.001))
    parts.append(mp.create_part("Astro_Finial", _bm_crystal_prism((0.0, 0.0, cz + 0.21), 0.024, 0.075, 6), gold, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Astro_CoreTop", _bm_crystal_prism((0.0, 0.0, cz), 0.056, 0.095, 6), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Astro_CoreBot", _bm_crystal_prism((0.0, 0.0, cz), 0.056, 0.095, 6, (180.0, 0.0, 0.0)), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Astro_CoreBezel", mp.bm_cylinder((0.0, 0.0, cz), 0.066, 0.024, 12, "Z"), brass, col, 0.003, bevel_segments=1))

    _finalize_item("SM_FF_AstralAstrolabe", parts, col, brass, "T_Icon_AstralAstrolabe", (1.12, -1.16, 0.92), cz)


def build_conjured_timber() -> None:
    """Stacked timber log bundle bound by engraved brass straps and glowing emerald botanical runes."""
    col, mats = _setup_item_scene()
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    brass = mats["M_FF_Brass"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    parts: list[bpy.types.Object] = []

    # 3 base logs + 2 upper logs stacked in a neat triangular cordwood bundle along X
    log_positions = [
        (0.0, -0.13, 0.068, oak),
        (0.0, 0.00, 0.068, planks),
        (0.0, 0.13, 0.068, oak),
        (0.0, -0.065, 0.175, planks),
        (0.0, 0.065, 0.175, oak),
    ]
    for idx, (lx, ly, lz, m) in enumerate(log_positions):
        parts.append(mp.create_part(f"CTimber_Log_{idx}", mp.bm_cylinder((lx, ly, lz), 0.064, 0.56, 12, "X"), m, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))

    # Fitted brass cradle sled + snug individual brass/emerald binding rings around logs (zero floating corners)
    parts.append(mp.create_part("CTimber_Cradle", mp.bm_box((0.0, 0.0, 0.016), (0.38, 0.39, 0.032)), brass, col, 0.004, bevel_segments=1))
    for bx in (-0.15, 0.15):
        for idx, (lx, ly, lz, _m) in enumerate(log_positions):
            parts.append(mp.create_part(f"CTimber_LogCollar_{bx:.2f}_{idx}", mp.bm_tube_ring((bx, ly, lz), 0.072, 0.058, 0.036, 12, "X"), brass, col, 0.0))
            parts.append(mp.create_part(f"CTimber_LogRune_{bx:.2f}_{idx}", mp.bm_tube_ring((bx, ly, lz), 0.075, 0.060, 0.014, 12, "X"), emerald, col, 0.0))

    # Front brass transmutation clasp + glowing emerald seed stone
    parts.append(mp.create_part("CTimber_Clasp", mp.bm_box((0.0, -0.195, 0.056), (0.11, 0.028, 0.075)), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("CTimber_RuneGem", _bm_crystal_prism((0.0, -0.208, 0.048), 0.026, 0.055, 6, (90.0, 0.0, 0.0)), emerald, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_ConjuredTimber", parts, col, oak, "T_Icon_ConjuredTimber", (1.06, -1.08, 0.84), 0.12)


def main() -> int:
    build_brimstone_ore()
    build_sungold_ore()
    build_sungold_ingot()
    build_sungold_wire()
    build_blasting_powder()
    build_mortared_steel_beam()
    build_mainspring_drum()
    build_clockwork_escapement()
    build_clockwork_cogitator()
    build_guild_trussing()
    build_astral_astrolabe()
    build_conjured_timber()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
