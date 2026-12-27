#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 8 Items, Sulfur MAM Munitions,
Fluids/Decanters, and Phase 4 Spire Payloads (26 solid/packaged .fbx + 4 icon decanters).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t8_items_pack.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier08" / "items"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.0)), 62.0, 1.4),
    ("Studio_Fill_Light", Vector((-2.4, -2.0, 1.8)), 28.0, 1.8),
    ("Studio_Rim_Light", Vector((-1.6, 2.8, 2.6)), 38.0, 1.4),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.004,
    smooth: bool = True,
    sharp_deg: float = 42.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _poke_ngons(bm: bmesh.types.BMesh) -> bmesh.types.BMesh:
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.poke(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _finalize_t8_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.60,
    max_tris: int = 3800,
    ground: bool = True,
) -> None:
    if ground:
        mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})")
    if tris > max_tris:
        raise RuntimeError(f"{name} exceeded tri budget: {tris} > {max_tris}")

    pts: list[Vector] = []
    for o in parts:
        for v in o.data.vertices:
            pts.append(o.matrix_world @ v.co)
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    size = mx - mn
    ucx_boxes = [(f"UCX_{name}_01", (center.x, center.y, center.z), (max(size.x, 0.06), max(size.y, 0.06), max(size.z, 0.06)))]

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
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
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _export_icon_only(
    name: str,
    icon_name: str,
    parts: list[bpy.types.Object],
    cam_loc: tuple[float, float, float],
    target_z: float,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    for o in parts:
        mp.apply_box_uv(o.data, 1.5, True)
        mp.apply_weighted_normals(o)
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector(cam_loc)
        cam.data.lens = 52.0
        toolkit._point_at(cam, Vector((0.0, 0.0, target_z)))
    for lname, loc, energy, lsize in ITEM_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, Vector((0.0, 0.0, target_z)))
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    sb = SCRATCH_BLEND_DIR / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(sb))
    toolkit.cmd_render_icon(sb, ICON_DIR / f"{icon_name}_256.png", ICON_DIR / f"{icon_name}_512.png")
    mp.render_qa_sheet(sb, QA_DIR / f"QA_{icon_name}.png", Vector(cam_loc), Vector((0.0, 0.0, target_z)), cam_lens=52.0)


# ---------------------------------------------------------------------------
# Uranium & Plutonium Mana Chains
# ---------------------------------------------------------------------------

def build_void_shard_ore() -> None:
    """Dark basalt geode matrix bristling with emerald glowing Void-Shard crystals."""
    col, m = _setup_scene()
    basalt, stone, emerald, brass = m["M_FF_DarkBasalt"], m["M_FF_RoughStone"], m["MI_FF_EmeraldRuneGlow"], m["M_FF_Brass"]
    parts = [
        _p("VSO_BaseRock", _poke_ngons(mp.bm_faceted_rock((0.0, 0.0, 0.08), (0.34, 0.28, 0.16), (4.0, -6.0, 12.0), 801, 0.24)), basalt, col, bevel=0.0),
        _p("VSO_SubRock", _poke_ngons(mp.bm_faceted_rock((-0.07, 0.05, 0.11), (0.20, 0.18, 0.13), (-8.0, 10.0, -18.0), 802, 0.22)), stone, col, bevel=0.0),
        _p("VSO_CrystMain", mp.bm_octa_crystal((0.02, -0.01, 0.22), 0.075, 0.24), emerald, col, bevel=0.0, smooth=False),
        _p("VSO_CrystA", mp.bm_octa_crystal((-0.08, -0.05, 0.18), 0.050, 0.17), emerald, col, bevel=0.0, smooth=False),
        _p("VSO_CrystB", mp.bm_octa_crystal((0.09, 0.06, 0.17), 0.045, 0.15), emerald, col, bevel=0.0, smooth=False),
        _p("VSO_CrystC", mp.bm_octa_crystal((-0.02, 0.07, 0.17), 0.036, 0.13), emerald, col, bevel=0.0, smooth=False),
        _p("VSO_TagRing", mp.bm_tube_ring((0.02, -0.01, 0.12), 0.105, 0.075, 0.024, 12, "Z"), brass, col, bevel=0.002),
    ]
    scale = 2.80
    mp.scale_parts_uniform(parts, scale)
    _finalize_t8_item(
        "SM_FF_VoidShardOre",
        parts,
        col,
        basalt,
        "T_Icon_VoidShardOre",
        (0.72 * scale, -0.78 * scale, 0.56 * scale),
        0.15 * scale,
        texels_per_meter=0.95,
    )


def build_runed_void_cell() -> None:
    """Hexagonal brass-and-basalt rune capsule containing an emerald shard inside clear glass."""
    col, m = _setup_scene()
    basalt, copper, brass, emerald, glass = (
        m["M_FF_DarkBasalt"], m["M_FF_Copper"], m["M_FF_Brass"], m["MI_FF_EmeraldRuneGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("RVC_Bot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.04), 0.135, 0.08, 6, "Z")), basalt, col, bevel=0.005),
        _p("RVC_Top", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.34), 0.135, 0.08, 6, "Z")), copper, col, bevel=0.005),
        _p("RVC_Core", mp.bm_octa_crystal((0.0, 0.0, 0.19), 0.072, 0.21), emerald, col, bevel=0.0, smooth=False),
        _p("RVC_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.19), 0.112, 0.22, 14), glass, col, bevel=0.0, recalc_normals=False),
    ]
    for k in range(3):
        th = math.radians(k * 120.0)
        parts.append(_p(f"RVC_Rib_{k}", mp.bm_box((0.122 * math.cos(th), 0.122 * math.sin(th), 0.19), (0.026, 0.026, 0.24)), brass, col, bevel=0.002))
    _finalize_t8_item("SM_FF_RunedVoidCell", parts, col, brass, "T_Icon_RunedVoidCell", (0.70, -0.76, 0.54), 0.19)


def build_enriched_mana_rod() -> None:
    """Tri-bundled brass/mithril rune staves with blazing emerald crystal tips & Sun-Gold collars."""
    col, m = _setup_scene()
    mithril, brass, gold, emerald = m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"], m["MI_FF_EmeraldRuneGlow"]
    parts = [
        _p("EMR_BasePlate", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.022), 0.145, 0.044, 6, "Z")), brass, col, bevel=0.004),
        _p("EMR_CollarMid", mp.bm_tube_ring((0.0, 0.0, 0.20), 0.140, 0.090, 0.036, 14, "Z"), gold, col, bevel=0.003),
        _p("EMR_CollarTop", mp.bm_tube_ring((0.0, 0.0, 0.36), 0.132, 0.085, 0.036, 14, "Z"), gold, col, bevel=0.003),
    ]
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        rx, ry = 0.068 * math.cos(th), 0.068 * math.sin(th)
        parts.append(_p(f"EMR_Rod_{k}", _poke_ngons(mp.bm_cylinder((rx, ry, 0.22), 0.030, 0.36, 10, "Z")), emerald, col, bevel=0.002))
        parts.append(_p(f"EMR_Cap_{k}", mp.bm_cylinder((rx, ry, 0.425), 0.036, 0.055, 8, "Z", radius2=0.015), mithril, col, bevel=0.002))
    _finalize_t8_item("SM_FF_EnrichedManaRod", parts, col, brass, "T_Icon_EnrichedManaRod", (0.70, -0.74, 0.56), 0.22)


def build_spent_void_ash() -> None:
    """Iron-strapped slag vat brimming with dark void cinder & faint green ash crystals."""
    col, m = _setup_scene()
    iron, basalt, emerald, copper = m["M_FF_WroughtIron"], m["M_FF_DarkBasalt"], m["MI_FF_EmeraldRuneGlow"], m["M_FF_Copper"]
    parts = [
        _p("SVA_Drum", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.14), 0.155, 0.28, 12, "Z")), iron, col, bevel=0.005),
        _p("SVA_BandA", mp.bm_tube_ring((0.0, 0.0, 0.08), 0.168, 0.145, 0.028, 12, "Z"), copper, col, bevel=0.002),
        _p("SVA_BandB", mp.bm_tube_ring((0.0, 0.0, 0.22), 0.168, 0.145, 0.028, 12, "Z"), copper, col, bevel=0.002),
        _p("SVA_AshHeap", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.295), 0.135, 0.075, 10, "Z", radius2=0.045)), basalt, col, bevel=0.006),
        _p("SVA_ShardA", mp.bm_octa_crystal((0.03, -0.02, 0.34), 0.032, 0.095), emerald, col, bevel=0.0, smooth=False),
        _p("SVA_ShardB", mp.bm_octa_crystal((-0.05, 0.04, 0.32), 0.024, 0.075), emerald, col, bevel=0.0, smooth=False),
    ]
    _finalize_t8_item("SM_FF_SpentVoidAsh", parts, col, iron, "T_Icon_SpentVoidAsh", (0.68, -0.72, 0.54), 0.18)


def build_purified_void_dust() -> None:
    """Carved stone mortar dish piled with shimmering emerald-violet purified void powder."""
    col, m = _setup_scene()
    stone, brass, violet, emerald = m["M_FF_DressedStone"], m["M_FF_Brass"], m["MI_FF_AstralVioletGlow"], m["MI_FF_EmeraldRuneGlow"]
    parts = [
        _p("PVD_Bowl", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.085), 0.185, 0.17, 14, "Z", radius2=0.22)), stone, col, bevel=0.006),
        _p("PVD_Rim", mp.bm_tube_ring((0.0, 0.0, 0.175), 0.23, 0.175, 0.032, 14, "Z"), brass, col, bevel=0.003),
        _p("PVD_Mound", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.205), 0.175, 0.09, 12, "Z", radius2=0.04)), emerald, col, bevel=0.005),
        _p("PVD_Spark", mp.bm_octa_crystal((0.0, 0.0, 0.25), 0.042, 0.095), violet, col, bevel=0.0, smooth=False),
    ]
    _finalize_t8_item("SM_FF_PurifiedVoidDust", parts, col, brass, "T_Icon_PurifiedVoidDust", (0.68, -0.72, 0.52), 0.13)


def build_astral_slag_pellet() -> None:
    """Basalt forge tray presenting a pyramid of faceted astral-violet fusion pellets."""
    col, m = _setup_scene()
    basalt, gold, violet, mithril = m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["MI_FF_AstralVioletGlow"], m["M_FF_MithrilSteel"]
    parts = [
        _p("ASP_Tray", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.025), 0.20, 0.05, 8, "Z")), basalt, col, bevel=0.005),
        _p("ASP_Trim", mp.bm_tube_ring((0.0, 0.0, 0.052), 0.205, 0.175, 0.022, 16, "Z"), gold, col, bevel=0.002),
    ]
    for k in range(3):
        th = math.radians(k * 120.0)
        parts.append(_p(f"ASP_Orb_{k}", mp.bm_octa_crystal((0.08 * math.cos(th), 0.08 * math.sin(th), 0.115), 0.068, 0.115), violet, col, bevel=0.0, smooth=False))
        parts.append(_p(f"ASP_Band_{k}", mp.bm_tube_ring((0.08 * math.cos(th), 0.08 * math.sin(th), 0.115), 0.072, 0.056, 0.018, 12, "Z"), mithril, col, bevel=0.0))
    parts.append(_p("ASP_TopOrb", mp.bm_octa_crystal((0.0, 0.0, 0.225), 0.068, 0.125), violet, col, bevel=0.0, smooth=False))
    _finalize_t8_item("SM_FF_AstralSlagPellet", parts, col, basalt, "T_Icon_AstralSlagPellet", (0.68, -0.72, 0.52), 0.14)


def build_cased_astral_cell() -> None:
    """Reinforced mithril & Sun-Gold containment capsule cradling an astral-violet core."""
    col, m = _setup_scene()
    iron, mithril, gold, violet = m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_AstralVioletGlow"]
    parts = [
        _p("CAC_Bot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.045), 0.145, 0.09, 6, "Z")), iron, col, bevel=0.005),
        _p("CAC_Top", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.345), 0.145, 0.09, 6, "Z")), gold, col, bevel=0.005),
        _p("CAC_Core", mp.bm_octa_crystal((0.0, 0.0, 0.195), 0.085, 0.22), violet, col, bevel=0.0, smooth=False),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"CAC_Strut_{k}", mp.bm_box((0.122 * math.cos(th), 0.122 * math.sin(th), 0.195), (0.030, 0.030, 0.24)), mithril, col, bevel=0.003))
    _finalize_t8_item("SM_FF_CasedAstralCell", parts, col, mithril, "T_Icon_CasedAstralCell", (0.70, -0.74, 0.54), 0.19)


def build_astral_mana_rod() -> None:
    """Twin gilded astral-violet scepter rods locked in a mithril yoke."""
    col, m = _setup_scene()
    mithril, gold, violet, basalt = m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_AstralVioletGlow"], m["M_FF_DarkBasalt"]
    parts = [
        _p("AMR_Foot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.025), 0.14, 0.05, 8, "Z")), basalt, col, bevel=0.004),
        _p("AMR_Halo", mp.bm_torus_tilted((0.0, 0.0, 0.24), 0.115, 0.014, (75.0, 0.0, 20.0), 20, 6), gold, col, bevel=0.0),
    ]
    for sx in (-0.068, 0.068):
        parts.append(_p(f"AMR_Rod_{sx:.3f}", _poke_ngons(mp.bm_cylinder((sx, 0.0, 0.23), 0.036, 0.36, 10, "Z")), violet, col, bevel=0.002))
        parts.append(_p(f"AMR_Collar_{sx:.3f}", mp.bm_tube_ring((sx, 0.0, 0.39), 0.044, 0.028, 0.04, 10, "Z"), mithril, col, bevel=0.002))
    _finalize_t8_item("SM_FF_AstralManaRod", parts, col, gold, "T_Icon_AstralManaRod", (0.70, -0.74, 0.56), 0.22)


def build_astral_ash_cinder() -> None:
    """Riveted iron & gold hazard coffer filled with smoldering astral-violet cinder shards."""
    col, m = _setup_scene()
    basalt, iron, gold, violet = m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_SunGold"], m["MI_FF_AstralVioletGlow"]
    parts = [
        _p("AAC_Vat", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.135), 0.155, 0.27, 8, "Z")), iron, col, bevel=0.005),
        _p("AAC_Band", mp.bm_tube_ring((0.0, 0.0, 0.14), 0.168, 0.145, 0.036, 14, "Z"), gold, col, bevel=0.002),
        _p("AAC_Cinder", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.285), 0.13, 0.065, 8, "Z", radius2=0.05)), basalt, col, bevel=0.005),
        _p("AAC_Shard", mp.bm_octa_crystal((0.0, 0.0, 0.33), 0.042, 0.115), violet, col, bevel=0.0, smooth=False),
    ]
    _finalize_t8_item("SM_FF_AstralAshCinder", parts, col, iron, "T_Icon_AstralAshCinder", (0.68, -0.72, 0.54), 0.18)


# ---------------------------------------------------------------------------
# Nitrogen, Cooling, Turbomachinery & Phase 4 Components
# ---------------------------------------------------------------------------

def build_aetheric_control_rod() -> None:
    """Copper induction helix around a mithril core crowned with Sun-Gold caps and cyan crystal."""
    col, m = _setup_scene()
    mithril, copper, gold, cyan = m["M_FF_MithrilSteel"], m["M_FF_Copper"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("ACR_Core", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.21), 0.042, 0.38, 12, "Z")), mithril, col, bevel=0.003),
        _p("ACR_CapB", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.032), 0.115, 0.064, 12, "Z")), gold, col, bevel=0.004),
        _p("ACR_CapT", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.385), 0.115, 0.064, 12, "Z")), gold, col, bevel=0.004),
        _p("ACR_Tip", mp.bm_octa_crystal((0.0, 0.0, 0.455), 0.038, 0.095), cyan, col, bevel=0.0, smooth=False),
    ]
    for cz in (0.11, 0.175, 0.24, 0.305):
        parts.append(_p(f"ACR_Coil_{cz:.3f}", mp.bm_tube_ring((0.0, 0.0, cz), 0.105, 0.048, 0.038, 16, "Z"), copper, col, bevel=0.002))
    _finalize_t8_item("SM_FF_AethericControlRod", parts, col, gold, "T_Icon_AethericControlRod", (0.72, -0.76, 0.58), 0.24)


def build_empty_aether_vessel() -> None:
    """Empty riveted copper & brass pressure cylinder with open top bung valve."""
    col, m = _setup_scene()
    copper, brass, iron, void = m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_WroughtIron"], m["M_FF_PortVoid"]
    parts = [
        _p("EAV_Base", mp.bm_tube_ring((0.0, 0.0, 0.025), 0.135, 0.095, 0.05, 16, "Z"), iron, col, bevel=0.003),
        _p("EAV_Shell", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.18), 0.132, 0.28, 16, "Z")), copper, col, bevel=0.006),
        _p("EAV_Band", mp.bm_tube_ring((0.0, 0.0, 0.18), 0.142, 0.125, 0.032, 16, "Z"), brass, col, bevel=0.002),
        _p("EAV_Crown", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.34), 0.128, 0.055, 14, "Z", radius2=0.072)), brass, col, bevel=0.004),
        _p("EAV_Collar", mp.bm_tube_ring((0.0, 0.0, 0.385), 0.074, 0.046, 0.045, 12, "Z"), iron, col, bevel=0.002),
        _p("EAV_Void", mp.bm_cylinder((0.0, 0.0, 0.39), 0.044, 0.025, 10, "Z"), void, col, bevel=0.0, smooth=False),
    ]
    _finalize_t8_item("SM_FF_EmptyAetherVessel", parts, col, brass, "T_Icon_EmptyAetherVessel", (0.70, -0.74, 0.56), 0.21)


def build_pressurized_aether_vessel() -> None:
    """Sealed mithril & Sun-Gold pressure vessel displaying swirling glowing aether mist inside glass."""
    col, m = _setup_scene()
    mithril, gold, brass, cyan, glass = (
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("PAV_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.045), 0.14, 0.09, 14, "Z")), mithril, col, bevel=0.005),
        _p("PAV_MistCore", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.195), 0.105, 0.22, 14, "Z")), cyan, col, bevel=0.005),
        _p("PAV_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.195), 0.132, 0.22, 16), glass, col, bevel=0.0, recalc_normals=False),
        _p("PAV_Cap", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.34), 0.142, 0.075, 14, "Z", radius2=0.07)), gold, col, bevel=0.005),
        _p("PAV_Valve", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.405), 0.052, 0.06, 10, "Z")), brass, col, bevel=0.003),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"PAV_Bar_{k}", mp.bm_box((0.136 * math.cos(th), 0.136 * math.sin(th), 0.195), (0.022, 0.022, 0.24)), mithril, col, bevel=0.002))
    _finalize_t8_item("SM_FF_PressurizedAetherVessel", parts, col, gold, "T_Icon_PressurizedAetherVessel", (0.70, -0.74, 0.56), 0.22)


def build_copper_heat_vane() -> None:
    """Curved hammered copper radiator fins brazed to twin brass manifold headers with dial gauge."""
    col, m = _setup_scene()
    copper, brass, basalt, gold, iron = (
        m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_WroughtIron"],
    )
    parts = [
        _p("CHV_Base", mp.bm_box((0.0, 0.0, 0.028), (0.40, 0.32, 0.056)), basalt, col, bevel=0.006),
        _p("CHV_PipeL", mp.bm_cylinder((-0.11, 0.0, 0.19), 0.032, 0.30, 12, "Y"), brass, col, bevel=0.002),
        _p("CHV_PipeR", mp.bm_cylinder((0.11, 0.0, 0.19), 0.032, 0.30, 12, "Y"), brass, col, bevel=0.002),
        _p("CHV_Header", mp.bm_curved_pipe([(-0.11, -0.14, 0.19), (-0.06, -0.17, 0.30), (0.06, -0.17, 0.30), (0.11, -0.14, 0.19)], 0.022, segs=8, collar_indices=[0, 3]), gold, col, bevel=0.0),
    ]
    for i in range(7):
        py = -0.11 + i * 0.036
        parts.append(_p(f"CHV_Fin_{i}", mp.bm_box((0.0, py, 0.16), (0.37, 0.012, 0.22)), copper, col, bevel=0.002))
        parts.append(_p(f"CHV_FinCollarL_{i}", mp.bm_tube_ring((-0.11, py, 0.19), 0.042, 0.028, 0.016, 10, "Y"), gold, col, bevel=0.0))
    mp.add_pressure_gauge(parts, "CHV_Gauge", (0.0, -0.18, 0.26), "-Y", 0.042, brass, gold, iron, col)
    _finalize_t8_item("SM_FF_CopperHeatVane", parts, col, brass, "T_Icon_CopperHeatVane", (0.72, -0.76, 0.54), 0.16)


def build_frost_rune_condenser() -> None:
    """Mithril triple-coil frost radiator casing anchored around an icy cyan rune prism."""
    col, m = _setup_scene()
    mithril, copper, gold, cyan, basalt = (
        m["M_FF_MithrilSteel"], m["M_FF_Copper"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_DarkBasalt"],
    )
    parts = [
        _p("FRC_Base", mp.bm_box((0.0, 0.0, 0.032), (0.40, 0.36, 0.064)), basalt, col, bevel=0.006),
        _p("FRC_FrostGem", mp.bm_octa_crystal((0.0, 0.0, 0.20), 0.072, 0.22), cyan, col, bevel=0.0, smooth=False),
        _p("FRC_Cap", mp.bm_box((0.0, 0.0, 0.34), (0.36, 0.32, 0.042)), mithril, col, bevel=0.005),
    ]
    for sx in (-0.15, 0.15):
        for sy in (-0.13, 0.13):
            parts.append(_p(f"FRC_Post_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.19), (0.042, 0.042, 0.28)), gold, col, bevel=0.004))
    for cz in (0.12, 0.195, 0.27):
        parts.append(_p(f"FRC_Coil_{cz:.3f}", mp.bm_tube_ring((0.0, 0.0, cz), 0.145, 0.110, 0.028, 16, "Z"), copper, col, bevel=0.002))
    _finalize_t8_item("SM_FF_FrostRuneCondenser", parts, col, mithril, "T_Icon_FrostRuneCondenser", (0.74, -0.78, 0.56), 0.19)


def build_sky_silver_lattice_frame() -> None:
    """Heavy gilded Sky-Silver & mithril structural octa-truss frame cube with corner gussets & rune core."""
    col, m = _setup_scene()
    mithril, gold, brass, cyan = m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"], m["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []
    h = 0.175
    corners = [(sx * h, sy * h, 0.21 + sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for idx, c in enumerate(corners):
        parts.append(_p(f"SSLF_Node_{idx}", mp.bm_box(c, (0.078, 0.078, 0.078)), gold, col, bevel=0.006))
    edges = [
        (0, 1), (2, 3), (4, 5), (6, 7),
        (0, 2), (1, 3), (4, 6), (5, 7),
        (0, 4), (1, 5), (2, 6), (3, 7),
        (0, 7), (1, 6), (2, 5), (3, 4),
    ]
    for ei, (a, b) in enumerate(edges):
        mat = brass if ei >= 12 else mithril
        parts.append(_p(f"SSLF_Strut_{ei}", mp.bm_beam(corners[a], corners[b], 0.036, 0.036), mat, col, bevel=0.004))
    parts.append(_p("SSLF_HubRing", mp.bm_torus_tilted((0.0, 0.0, 0.21), 0.095, 0.015, (55.0, 35.0, 0.0), 18, 6), gold, col, bevel=0.0))
    parts.append(_p("SSLF_HubGem", mp.bm_octa_crystal((0.0, 0.0, 0.21), 0.056, 0.12), cyan, col, bevel=0.0, smooth=False))
    _finalize_t8_item("SM_FF_SkySilverLatticeFrame", parts, col, mithril, "T_Icon_SkySilverLatticeFrame", (0.76, -0.80, 0.58), 0.21)


def build_aether_vortex_turbine() -> None:
    """10-blade twisted brass vortex impeller inside a flanged mithril-and-copper stator shroud."""
    col, m = _setup_scene()
    mithril, brass, copper, gold, cyan = (
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_Copper"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("AVT_Plinth", mp.bm_box((0.0, 0.0, 0.025), (0.36, 0.26, 0.05)), m["M_FF_DarkBasalt"], col, bevel=0.005),
        _p("AVT_Shroud", mp.bm_tube_ring((0.0, 0.0, 0.22), 0.21, 0.158, 0.12, 20, "Y"), copper, col, bevel=0.004),
        _p("AVT_FlangeFront", mp.bm_tube_ring((0.0, -0.058, 0.22), 0.222, 0.165, 0.022, 20, "Y"), mithril, col, bevel=0.003),
        _p("AVT_GearRim", mp.bm_spur_gear((0.0, 0.055, 0.22), 0.225, 0.195, 0.155, 0.024, 16, "Y"), gold, col, bevel=0.0),
        _p("AVT_Hub", mp.bm_cylinder((0.0, 0.0, 0.22), 0.058, 0.15, 12, "Y"), mithril, col, bevel=0.003),
        _p("AVT_Jewel", mp.bm_octa_crystal((0.0, -0.082, 0.22), 0.036, 0.075), cyan, col, bevel=0.0, smooth=False),
    ]
    for k in range(8):
        ang = math.radians(k * 45.0)
        parts.append(_p(f"AVT_Blade_{k}", mp.bm_box((0.106 * math.cos(ang), 0.0, 0.22 + 0.106 * math.sin(ang)), (0.098, 0.052, 0.018), (0.0, k * 45.0 + 32.0, 0.0)), brass, col, bevel=0.002))
    _finalize_t8_item("SM_FF_AetherVortexTurbine", parts, col, copper, "T_Icon_AetherVortexTurbine", (0.70, -0.76, 0.54), 0.21)


def build_conductive_copper_dust() -> None:
    """Mahogany foundry boat filled with sparkling hammered-copper & Sun-Gold powder mound."""
    col, m = _setup_scene()
    mahog, copper, gold, brass = m["M_FF_Mahogany"], m["M_FF_Copper"], m["M_FF_SunGold"], m["M_FF_Brass"]
    parts = [
        _p("CCD_Trough", mp.bm_box((0.0, 0.0, 0.075), (0.40, 0.28, 0.13)), mahog, col, bevel=0.008),
        _p("CCD_Trim", mp.bm_box((0.0, 0.0, 0.142), (0.42, 0.30, 0.025)), brass, col, bevel=0.004),
        _p("CCD_HeapMain", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.175), 0.135, 0.09, 12, "Z", radius2=0.03)), copper, col, bevel=0.005),
        _p("CCD_Spark", mp.bm_octa_crystal((0.0, 0.0, 0.225), 0.038, 0.08), gold, col, bevel=0.0, smooth=False),
    ]
    _finalize_t8_item("SM_FF_ConductiveCopperDust", parts, col, brass, "T_Icon_ConductiveCopperDust", (0.68, -0.74, 0.52), 0.12)


def build_arcane_containment_cube() -> None:
    """Dark basalt & Sun-Gold filigree fortress relic cube with clear glass cage & astral-violet crystal core."""
    col, m = _setup_scene()
    basalt, gold, mithril, violet, glass = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_AstralVioletGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("ACCube_Bot", mp.bm_box((0.0, 0.0, 0.045), (0.39, 0.39, 0.085)), basalt, col, bevel=0.006),
        _p("ACCube_Top", mp.bm_box((0.0, 0.0, 0.355), (0.39, 0.39, 0.085)), basalt, col, bevel=0.006),
        _p("ACCube_BotTrim", mp.bm_box((0.0, 0.0, 0.092), (0.35, 0.35, 0.020)), gold, col, bevel=0.003),
        _p("ACCube_TopTrim", mp.bm_box((0.0, 0.0, 0.308), (0.35, 0.35, 0.020)), gold, col, bevel=0.003),
        _p("ACCube_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.20), 0.145, 0.21, 16, "Z"), glass, col, bevel=0.0, recalc_normals=False),
        _p("ACCube_RingOut", mp.bm_torus_tilted((0.0, 0.0, 0.20), 0.122, 0.014, (65.0, 30.0, 0.0), 20, 6), gold, col, bevel=0.0),
        _p("ACCube_RingIn", mp.bm_torus_tilted((0.0, 0.0, 0.20), 0.095, 0.011, (-45.0, 50.0, 15.0), 18, 6), mithril, col, bevel=0.0),
        _p("ACCube_Gem", mp.bm_octa_crystal((0.0, 0.0, 0.20), 0.068, 0.16), violet, col, bevel=0.0, smooth=False),
    ]
    for sx in (-0.155, 0.155):
        for sy in (-0.155, 0.155):
            parts.append(_p(f"ACCube_Pier_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.20), (0.065, 0.065, 0.26)), mithril, col, bevel=0.005))
            parts.append(_p(f"ACCube_Cap_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.375), (0.072, 0.072, 0.055)), gold, col, bevel=0.004))
    _finalize_t8_item("SM_FF_ArcaneContainmentCube", parts, col, gold, "T_Icon_ArcaneContainmentCube", (0.76, -0.80, 0.58), 0.20)


# ---------------------------------------------------------------------------
# Phase 4 Spire Payloads (Parts 6, 8, 9)
# ---------------------------------------------------------------------------

def build_aether_flux_core() -> None:
    """Oversized triple copper induction coil stack + helical brass conductor framing cyan-emerald core (Part 6)."""
    col, m = _setup_scene()
    basalt, copper, mithril, gold, brass, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_Copper"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("AFC_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.038), 0.23, 0.076, 8, "Z")), basalt, col, bevel=0.006),
        _p("AFC_Crown", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.42), 0.19, 0.055, 8, "Z")), mithril, col, bevel=0.005),
        _p("AFC_CrownGear", mp.bm_spur_gear((0.0, 0.0, 0.452), 0.16, 0.125, 0.05, 0.024, 12, "Z"), gold, col, bevel=0.0),
        _p("AFC_Crystal", mp.bm_octa_crystal((0.0, 0.0, 0.23), 0.088, 0.30), cyan, col, bevel=0.0, smooth=False),
        _p("AFC_Helix", mp.bm_coil_spring((0.0, 0.0, 0.23), 0.125, 0.013, 0.28, turns=4.0, steps_per_turn=14, wire_sides=6, axis="Z"), brass, col, bevel=0.0),
    ]
    for cz in (0.13, 0.23, 0.33):
        parts.append(_p(f"AFC_Coil_{cz:.2f}", mp.bm_tube_ring((0.0, 0.0, cz), 0.185, 0.132, 0.044, 18, "Z"), copper, col, bevel=0.003))
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        parts.append(_p(f"AFC_Stanchion_{k}", mp.bm_box((0.195 * math.cos(th), 0.195 * math.sin(th), 0.23), (0.045, 0.045, 0.36)), gold, col, bevel=0.004))
    _finalize_t8_item("SM_FF_AetherFluxCore", parts, col, gold, "T_Icon_AetherFluxCore", (0.80, -0.84, 0.60), 0.23)


def build_starfire_propulsion_engine() -> None:
    """Triple-bell brass & copper astronavigation thruster nozzle cluster with manifold piping & ember heart (Part 8)."""
    col, m = _setup_scene()
    basalt, mithril, brass, copper, gold, ember = (
        m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_Copper"], m["M_FF_SunGold"], m["M_FF_EmberGlow"],
    )
    parts = [
        _p("SPE_Frame", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.36), 0.22, 0.11, 8, "Z")), mithril, col, bevel=0.006),
        _p("SPE_Cap", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.445), 0.145, 0.06, 8, "Z", radius2=0.08)), brass, col, bevel=0.004),
        _p("SPE_CollarTop", mp.bm_tube_ring((0.0, 0.0, 0.36), 0.235, 0.185, 0.032, 16, "Z"), gold, col, bevel=0.002),
        _p("SPE_Plinth", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.025), 0.22, 0.05, 8, "Z")), basalt, col, bevel=0.005),
    ]
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        nx, ny = 0.115 * math.cos(th), 0.115 * math.sin(th)
        parts.append(_p(f"SPE_Bell_{k}", _poke_ngons(mp.bm_cylinder((nx, ny, 0.19), 0.095, 0.28, 12, "Z", radius2=0.045)), copper, col, bevel=0.003))
        parts.append(_p(f"SPE_BellRing_{k}", mp.bm_tube_ring((nx, ny, 0.08), 0.098, 0.072, 0.024, 12, "Z"), gold, col, bevel=0.002))
        parts.append(_p(f"SPE_Core_{k}", mp.bm_octa_crystal((nx, ny, 0.11), 0.046, 0.11), ember, col, bevel=0.0, smooth=False))
    _finalize_t8_item("SM_FF_StarfirePropulsionEngine", parts, col, brass, "T_Icon_StarfirePropulsionEngine", (0.80, -0.84, 0.60), 0.24)


def build_condensed_star_core() -> None:
    """Massive triple-ringed Sun-Gold & dark basalt armillary vault crushing an astral star gem (Part 9)."""
    col, m = _setup_scene()
    basalt, gold, mithril, copper, violet = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Copper"], m["MI_FF_AstralVioletGlow"],
    )
    parts = [
        _p("CSC_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.038), 0.24, 0.076, 8, "Z")), basalt, col, bevel=0.006),
        _p("CSC_BaseGear", mp.bm_spur_gear((0.0, 0.0, 0.088), 0.19, 0.155, 0.08, 0.026, 12, "Z"), gold, col, bevel=0.0),
        _p("CSC_RingOut", mp.bm_torus_tilted((0.0, 0.0, 0.26), 0.20, 0.022, (88.0, 0.0, 20.0), 24, 8), gold, col, bevel=0.0),
        _p("CSC_RingMid", mp.bm_torus_tilted((0.0, 0.0, 0.26), 0.16, 0.018, (-52.0, 42.0, 0.0), 22, 6), mithril, col, bevel=0.0),
        _p("CSC_RingIn", mp.bm_torus_tilted((0.0, 0.0, 0.26), 0.12, 0.015, (40.0, -64.0, 35.0), 20, 6), copper, col, bevel=0.0),
        _p("CSC_StarGem", mp.bm_octa_crystal((0.0, 0.0, 0.26), 0.092, 0.185), violet, col, bevel=0.0, smooth=False),
    ]
    for k in range(4):
        th = math.radians(k * 90.0)
        parts.append(_p(f"CSC_Node_{k}", mp.bm_octa_crystal((0.20 * math.cos(th), 0.07 * math.sin(th), 0.26 + 0.19 * math.sin(th)), 0.024, 0.050), violet, col, bevel=0.0, smooth=False))
    for sx in (-0.215, 0.215):
        parts.append(_p(f"CSC_Strut_{sx:.3f}", mp.bm_box((sx, 0.0, 0.17), (0.042, 0.055, 0.26)), mithril, col, bevel=0.004))
    _finalize_t8_item("SM_FF_CondensedStarCore", parts, col, gold, "T_Icon_CondensedStarCore", (0.82, -0.86, 0.62), 0.24)


# ---------------------------------------------------------------------------
# Sulfur MAM Late-Game Fuels, Munitions & Fluids
# ---------------------------------------------------------------------------

def _build_flask_or_liquid(
    name: str,
    icon_name: str,
    core_mat_key: str,
    trim_mat_key: str,
    band_mat_key: str,
    spout: bool,
    export_fbx: bool,
) -> None:
    col, m = _setup_scene()
    core_mat, trim_mat, band_mat = m[core_mat_key], m[trim_mat_key], m[band_mat_key]
    basalt, oak, glass = m["M_FF_DarkBasalt"], m["M_FF_WarmOak"], m["M_FF_ClearCisternGlass"]
    parts = [
        _p("Fl_Foot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.028), 0.138, 0.056, 12, "Z")), basalt, col, bevel=0.004),
        _p("Fl_Fluid", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.175), 0.118, 0.21, 14, "Z")), core_mat, col, bevel=0.008),
        _p("Fl_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.185), 0.142, 0.23, 18), glass, col, bevel=0.0, smooth=True, recalc_normals=False),
        _p("Fl_Waist", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.156, 0.138, 0.032, 18, "Z"), trim_mat, col, bevel=0.003),
        _p("Fl_Shoulder", mp.bm_tube_ring((0.0, 0.0, 0.305), 0.148, 0.072, 0.028, 16, "Z"), band_mat, col, bevel=0.003),
        _p("Fl_Neck", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.345), 0.068, 0.075, 14, "Z")), trim_mat, col, bevel=0.003),
        _p("Fl_Cork", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.405), 0.052, 0.055, 10, "Z")), oak, col, bevel=0.003),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"Fl_Rib_{k}", mp.bm_box((0.144 * math.cos(th), 0.144 * math.sin(th), 0.185), (0.018, 0.018, 0.23)), trim_mat, col, bevel=0.002))
    if spout:
        pts = mp.sample_cubic_bezier((0.07, 0.0, 0.34), (0.14, 0.0, 0.35), (0.19, 0.0, 0.30), (0.22, 0.0, 0.26), steps=4)
        parts.append(_p("Fl_Spout", mp.bm_curved_pipe(pts, 0.018, segs=8, collar_indices=[0, 4]), band_mat, col, bevel=0.0))

    if export_fbx:
        _finalize_t8_item(name, parts, col, trim_mat, icon_name, (0.74, -0.78, 0.56), 0.21, max_tris=3800)
    else:
        _export_icon_only(name, icon_name, parts, (0.74, -0.78, 0.56), 0.21)


def build_void_burst_satchel() -> None:
    """Alchemist's iron-bound leather dread-charge pack with strapped brass fuse canisters & emerald void core."""
    col, m = _setup_scene()
    leather, iron, brass, gold, emerald = (
        m["M_FF_Leather"], m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_SunGold"], m["MI_FF_EmeraldRuneGlow"],
    )
    parts = [
        _p("VBS_Pouch", mp.bm_box((0.0, 0.0, 0.13), (0.30, 0.22, 0.24)), leather, col, bevel=0.020),
        _p("VBS_BandH", mp.bm_box((0.0, 0.0, 0.13), (0.33, 0.25, 0.048)), iron, col, bevel=0.005),
        _p("VBS_BandV", mp.bm_box((0.0, 0.0, 0.135), (0.058, 0.255, 0.26)), brass, col, bevel=0.004),
        _p("VBS_CoreBezel", mp.bm_tube_ring((0.0, -0.125, 0.13), 0.068, 0.045, 0.026, 12, "Y"), gold, col, bevel=0.002),
        _p("VBS_CoreOrb", mp.bm_octa_crystal((0.0, -0.135, 0.13), 0.048, 0.115), emerald, col, bevel=0.0, smooth=False),
        _p("VBS_FuseCoil", mp.bm_coil_spring((0.0, 0.0, 0.275), 0.062, 0.012, 0.065, turns=2.5, steps_per_turn=12, wire_sides=6, axis="Z"), gold, col, bevel=0.0),
        _p("VBS_Crown", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.29), 0.052, 0.055, 8, "Z")), brass, col, bevel=0.003),
    ]
    for sx in (-0.175, 0.175):
        parts.append(_p(f"VBS_SideCan_{sx:.2f}", _poke_ngons(mp.bm_cylinder((sx, 0.0, 0.13), 0.036, 0.18, 10, "Z")), brass, col, bevel=0.003))
        parts.append(_p(f"VBS_SideCap_{sx:.2f}", _poke_ngons(mp.bm_cylinder((sx, 0.0, 0.225), 0.024, 0.035, 8, "Z")), emerald, col, bevel=0.0, smooth=False))
    _finalize_t8_item("SM_FF_VoidBurstSatchel", parts, col, iron, "T_Icon_VoidBurstSatchel", (0.68, -0.72, 0.54), 0.15)


def build_runic_volley_shot() -> None:
    """Brass rotary drum clip holding 6 gilded astral-violet enchanted rifle rounds."""
    col, m = _setup_scene()
    brass, mithril, violet, mahog = m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["MI_FF_AstralVioletGlow"], m["M_FF_Mahogany"]
    parts = [
        _p("RVS_Tray", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.03), 0.185, 0.06, 12, "Z")), mahog, col, bevel=0.005),
        _p("RVS_Spindle", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.12), 0.045, 0.16, 10, "Z")), brass, col, bevel=0.003),
        _p("RVS_Ring", mp.bm_tube_ring((0.0, 0.0, 0.14), 0.185, 0.155, 0.032, 16, "Z"), mithril, col, bevel=0.003),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        cx, cy = 0.115 * math.cos(th), 0.115 * math.sin(th)
        parts.append(_p(f"RVS_Case_{k}", _poke_ngons(mp.bm_cylinder((cx, cy, 0.14), 0.026, 0.17, 10, "Z")), brass, col, bevel=0.002))
        parts.append(_p(f"RVS_Tip_{k}", mp.bm_octa_crystal((cx, cy, 0.245), 0.022, 0.065), violet, col, bevel=0.0, smooth=False))
    _finalize_t8_item("SM_FF_RunicVolleyShot", parts, col, brass, "T_Icon_RunicVolleyShot", (0.68, -0.74, 0.54), 0.14)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    build_void_shard_ore()
    build_runed_void_cell()
    build_enriched_mana_rod()
    build_spent_void_ash()
    build_purified_void_dust()
    build_astral_slag_pellet()
    build_cased_astral_cell()
    build_astral_mana_rod()
    build_astral_ash_cinder()
    build_aetheric_control_rod()
    build_empty_aether_vessel()
    build_pressurized_aether_vessel()
    build_copper_heat_vane()
    build_frost_rune_condenser()
    build_sky_silver_lattice_frame()
    build_aether_vortex_turbine()
    build_conductive_copper_dust()
    build_arcane_containment_cube()
    build_aether_flux_core()
    build_starfire_propulsion_engine()
    build_condensed_star_core()
    _build_flask_or_liquid("SM_FF_FlaskStarlightAquaRegia", "T_Icon_FlaskStarlightAquaRegia", "MI_FF_SunGoldGlow", "M_FF_Brass", "M_FF_Brimstone", spout=False, export_fbx=True)
    _build_flask_or_liquid("SM_FF_FlaskStarfireElixir", "T_Icon_FlaskStarfireElixir", "MI_FF_RubyBerryGlow", "M_FF_Brass", "M_FF_Copper", spout=False, export_fbx=True)
    _build_flask_or_liquid("SM_FF_FlaskCelestialPlasma", "T_Icon_FlaskCelestialPlasma", "MI_FF_AstralVioletGlow", "M_FF_MithrilSteel", "M_FF_SunGold", spout=False, export_fbx=True)
    _build_flask_or_liquid("Icon_AetherMist", "T_Icon_AetherMist", "MI_FF_ArcaneCyanGlow", "M_FF_MithrilSteel", "M_FF_SunGold", spout=True, export_fbx=False)
    _build_flask_or_liquid("Icon_StarlightAquaRegia", "T_Icon_StarlightAquaRegia", "MI_FF_SunGoldGlow", "M_FF_Brass", "M_FF_Brimstone", spout=True, export_fbx=False)
    _build_flask_or_liquid("Icon_StarfireElixir", "T_Icon_StarfireElixir", "MI_FF_RubyBerryGlow", "M_FF_Brass", "M_FF_Copper", spout=True, export_fbx=False)
    _build_flask_or_liquid("Icon_CelestialPlasma", "T_Icon_CelestialPlasma", "MI_FF_AstralVioletGlow", "M_FF_MithrilSteel", "M_FF_SunGold", spout=True, export_fbx=False)
    build_void_burst_satchel()
    build_runic_volley_shot()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
