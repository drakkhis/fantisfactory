#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 7 Items, Packaged Flasks, Equipment & UI Icons (AAA Pass):
  Items (grounded Z=0, centered XY, <= 4,000 tris, 0 n-gons):
    1. SM_FF_SkySilverOre            (Desc_OreBauxite_C)
    2. SM_FF_SkySilverShards         (Desc_AluminumScrap_C)
    3. SM_FF_SkySilverIngot          (Desc_AluminumIngot_C)
    4. SM_FF_GildedSkySilverPlate    (Desc_AluminumPlate_C)
    5. SM_FF_RunedSkySilverCasing    (Desc_AluminumCasing_C)
    6. SM_FF_AetherLeyCell           (Desc_Battery_C)
    7. SM_FF_AstralResonator         (Desc_ModularFrameLightweight_C)
    8. SM_FF_ArchmageGrimoire        (Desc_ComputerSuper_C)
    9. SM_FF_AstralChronometerCore   (Desc_SpaceElevatorPart_7_C)
   10. SM_FF_VoidWardFilter          (Desc_HazmatFilter_C)
   11. SM_FF_FlaskSkySilverSlurry    (Desc_PackagedAlumina_C)
   12. SM_FF_FlaskVitriolElixir      (Desc_PackagedSulfuricAcid_C)
   13. SM_FF_ArcaneWardingVestments  (BP_EquipmentDescriptorHazmatSuit_C)
   14. SM_FF_ArcaneHoverCloak        (Equip_HoverPack_C back-mount mesh)
   15. SM_FF_ArcaneHoverCloak_Item   (BP_EquipmentDescriptorHoverPack_C conveyor mesh + icon)

  Icon-Only Fluid Decanters (build/icon_scenes/, no FBX export):
   16. T_Icon_SkySilverSlurry_{256,512} (Desc_AluminaSolution_C)
   17. T_Icon_VitriolElixir_{256,512}   (Desc_SulfuricAcid_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t7_items_equipment.py
"""

from __future__ import annotations

import argparse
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
import build_t6_items_pack as t6_items  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_ITEM_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "items"
EXPORT_EQUIP_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "equipment"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "items"
EQUIP_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "equipment"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ITEM_LIGHTS = t6_items.ITEM_LIGHTS
_p = t6_items._p
_poke_ngons = t6_items._poke_ngons
_bm_octa_crystal = t6_items._bm_octa_crystal
_bm_torus_tilted = t6_items._bm_torus_tilted


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _finalize_t7_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str | None,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.60,
    max_tris: int = 4000,
    ground: bool = True,
    blend_dir: Path = BLEND_DIR,
    export_dir: Path = EXPORT_ITEM_DIR,
    target: tuple[float, float, float] | None = None,
) -> None:
    if ground:
        mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})", flush=True)
    if tris > max_tris:
        raise RuntimeError(f"{name} exceeded tri budget: {tris} > {max_tris}")

    blend_dir.mkdir(parents=True, exist_ok=True)
    export_dir.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    look_target = Vector(target) if target is not None else Vector((0.0, 0.0, target_z))
    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=look_target,
        lights=ITEM_LIGHTS,
        blend_out=blend_dir / f"{name}.blend",
        fbx_out=export_dir / f"{name}.fbx",
        icon_256=(ICON_DIR / f"{icon_name}_256.png") if icon_name else None,
        icon_512=(ICON_DIR / f"{icon_name}_512.png") if icon_name else None,
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def build_sky_silver_ore() -> None:
    """Mineral cluster of dark basalt cradling jagged gleaming Sky-Silver & cyan crystal ore spikes."""
    col, m = _setup_scene()
    basalt, mithril, cyan, gold = m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    rocks = [
        ((0.0, 0.0, 0.08), (0.28, 0.24, 0.14), (4.0, -6.0, 15.0), 701, basalt),
        ((-0.11, 0.05, 0.07), (0.18, 0.16, 0.12), (-12.0, 14.0, 50.0), 702, basalt),
        ((0.12, -0.04, 0.07), (0.17, 0.15, 0.11), (10.0, 16.0, -35.0), 703, basalt),
    ]
    for i, (pos, scl, rot, seed, mat) in enumerate(rocks):
        parts.append(_p(f"SSO_Rock_{i}", _poke_ngons(mp.bm_faceted_rock(pos, scl, rot, seed, 0.22)), mat, col, bevel=0.0))

    spikes = [
        ((-0.02, 0.02, 0.18), 0.058, 0.24, (10.0, -8.0, 12.0), mithril),
        ((-0.10, -0.05, 0.15), 0.045, 0.19, (24.0, 18.0, 35.0), mithril),
        ((0.09, 0.06, 0.16), 0.048, 0.20, (-18.0, -22.0, -25.0), mithril),
        ((0.04, -0.07, 0.14), 0.036, 0.15, (28.0, -14.0, 55.0), cyan),
        ((-0.05, 0.08, 0.15), 0.032, 0.14, (-22.0, 16.0, 80.0), gold),
        ((0.01, -0.02, 0.16), 0.028, 0.13, (-14.0, 26.0, 115.0), cyan),
    ]
    for i, (pos, r, h, rot, mat) in enumerate(spikes):
        bm = _bm_octa_crystal((0.0, 0.0, 0.0), r, h)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(pos)) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4(), verts=bm.verts)
        parts.append(_p(f"SSO_Crystal_{i}", bm, mat, col, bevel=0.0, smooth=False))

    scale = 2.75
    mp.scale_parts_uniform(parts, scale)
    _finalize_t7_item(
        "SM_FF_SkySilverOre",
        parts,
        col,
        basalt,
        "T_Icon_SkySilverOre",
        (0.70 * scale, -0.76 * scale, 0.56 * scale),
        0.14 * scale,
        texels_per_meter=0.95,
        max_tris=3200,
    )


def build_sky_silver_shards() -> None:
    """Iron smelting pan filled with angular refined Sky-Silver crystal shards."""
    col, m = _setup_scene()
    iron, mithril, brass, cyan = m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("SSS_Pan", _poke_ngons(mp.bm_frustum(0.0, 0.055, 0.22, 0.18, 0.25, 0.21)), iron, col, bevel=0.005))
    parts.append(_p("SSS_PanRim", mp.bm_box((0.0, 0.0, 0.060), (0.50, 0.42, 0.018)), brass, col, bevel=0.003))
    for i in range(9):
        ang = i * (2.0 * math.pi / 9.0) + 0.3
        rad = 0.045 + (i % 3) * 0.045
        px, py = rad * math.cos(ang), rad * math.sin(ang)
        mat = cyan if i in (1, 5) else mithril
        rot = ((i * 23.0) % 35.0 - 17.0, (i * 31.0) % 35.0 - 17.0, i * 40.0)
        bm = _bm_octa_crystal((0.0, 0.0, 0.0), 0.042 - (i % 2) * 0.008, 0.13 + (i % 3) * 0.03)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((px, py, 0.095)) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4(), verts=bm.verts)
        parts.append(_p(f"SSS_Shard_{i}", bm, mat, col, bevel=0.0, smooth=False))

    scale = 1.90
    mp.scale_parts_uniform(parts, scale)
    _finalize_t7_item(
        "SM_FF_SkySilverShards",
        parts,
        col,
        iron,
        "T_Icon_SkySilverShards",
        (0.74 * scale, -0.78 * scale, 0.56 * scale),
        0.10 * scale,
        texels_per_meter=0.95,
        max_tris=3200,
    )


def build_sky_silver_ingot() -> None:
    """Stacked trapezoidal gleaming Sky-Silver ingots belted by an engraved Sun-Gold guild strap."""
    col, m = _setup_scene()
    mithril, gold, brass = m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    for i, (dx, dy, dz, yaw) in enumerate(((0.0, 0.0, 0.0, 0.0), (0.01, -0.01, 0.088, 12.0))):
        bm = _poke_ngons(mp.bm_frustum(0.0, 0.085, 0.10, 0.22, 0.078, 0.18))
        bmesh.ops.transform(bm, matrix=Matrix.Translation((dx, dy, dz)) @ Euler((0.0, 0.0, math.radians(yaw)), "XYZ").to_matrix().to_4x4(), verts=bm.verts)
        parts.append(_p(f"SSI_Bar_{i}", bm, mithril, col, bevel=0.005))
    parts.append(_p("SSI_GoldStrap", mp.bm_box((0.0, 0.0, 0.090), (0.20, 0.08, 0.18)), gold, col, bevel=0.004))
    parts.append(_p("SSI_Seal", mp.bm_cylinder((0.0, -0.045, 0.090), 0.035, 0.02, 8, "Y"), brass, col, bevel=0.002))

    _finalize_t7_item("SM_FF_SkySilverIngot", parts, col, brass, "T_Icon_SkySilverIngot", (0.64, -0.70, 0.48), 0.085, max_tris=2400)


def build_gilded_sky_silver_plate() -> None:
    """Twin stacked Sky-Silver guild armor plates with filigree Sun-Gold border, embossed boss & cyan inlay."""
    col, m = _setup_scene()
    mithril, gold, brass, iron, cyan = (
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_WroughtIron"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    for i, (cx, cy, cz, yaw) in enumerate(((0.0, 0.0, 0.022, 0.0), (0.015, -0.012, 0.064, 12.0))):
        parts.append(_p(f"GSP_Plate_{i}", mp.bm_box((cx, cy, cz), (0.42, 0.34, 0.036), (0.0, 0.0, yaw)), mithril, col, bevel=0.006))
        parts.append(_p(f"GSP_RimL_{i}", mp.bm_box((cx - 0.175 * math.cos(math.radians(yaw)), cy - 0.175 * math.sin(math.radians(yaw)), cz + 0.016), (0.045, 0.32, 0.016), (0.0, 0.0, yaw)), gold, col, bevel=0.002))
        parts.append(_p(f"GSP_RimR_{i}", mp.bm_box((cx + 0.175 * math.cos(math.radians(yaw)), cy + 0.175 * math.sin(math.radians(yaw)), cz + 0.016), (0.045, 0.32, 0.016), (0.0, 0.0, yaw)), gold, col, bevel=0.002))
    parts.append(_p("GSP_BossRing", mp.bm_tube_ring((0.015, -0.012, 0.088), 0.095, 0.062, 0.018, 16, "Z"), gold, col, bevel=0.002))
    parts.append(_p("GSP_BossGem", _bm_octa_crystal((0.015, -0.012, 0.092), 0.042, 0.055), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("GSP_Strap", mp.bm_box((0.015, -0.012, 0.086), (0.36, 0.042, 0.014), (0.0, 0.0, 12.0)), brass, col, bevel=0.002))
    for sx in (-0.17, 0.17):
        for sy in (-0.13, 0.13):
            parts.append(_p(f"GSP_Rivet_{sx:.2f}_{sy:.2f}", _poke_ngons(mp.bm_cylinder((sx, sy, 0.044), 0.016, 0.018, 8, "Z")), iron, col, bevel=0.0))

    _finalize_t7_item("SM_FF_GildedSkySilverPlate", parts, col, gold, "T_Icon_GildedSkySilverPlate", (0.72, -0.76, 0.56), 0.055, max_tris=2800)


def build_runed_sky_silver_casing() -> None:
    """Machined octagonal Sky-Silver arcane pressure casing with gold flange rings and rune studs."""
    col, m = _setup_scene()
    mithril, gold, basalt, cyan = m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_DarkBasalt"], m["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("RSC_Foot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.022), 0.18, 0.044, 8, "Z")), basalt, col, bevel=0.004))
    parts.append(_p("RSC_Shell", mp.bm_tube_ring((0.0, 0.0, 0.16), 0.165, 0.125, 0.24, 16, "Z"), mithril, col, bevel=0.004))
    parts.append(_p("RSC_RimTop", mp.bm_tube_ring((0.0, 0.0, 0.275), 0.182, 0.118, 0.032, 16, "Z"), gold, col, bevel=0.003))
    parts.append(_p("RSC_RimMid", mp.bm_tube_ring((0.0, 0.0, 0.16), 0.176, 0.158, 0.024, 16, "Z"), gold, col, bevel=0.002))
    parts.append(_p("RSC_CoreGlow", mp.bm_cylinder((0.0, 0.0, 0.16), 0.055, 0.20, 12, "Z"), cyan, col, bevel=0.0, smooth=False))
    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        parts.append(_p(f"RSC_Rib_{k}", mp.bm_box((0.168 * math.cos(th), 0.168 * math.sin(th), 0.16), (0.022, 0.022, 0.21), (0.0, 0.0, math.degrees(th))), gold, col, bevel=0.002))

    _finalize_t7_item("SM_FF_RunedSkySilverCasing", parts, col, mithril, "T_Icon_RunedSkySilverCasing", (0.64, -0.68, 0.52), 0.15, max_tris=2800)


def build_aether_ley_cell() -> None:
    """Brass & Sky-Silver ley-line capacitor cell with single-walled clear glass and glowing cyan core."""
    col, m = _setup_scene()
    brass, gold, mithril, copper, cyan, glass = (
        m["M_FF_Brass"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Copper"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("ALC_BotCap", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.04), 0.125, 0.08, 12, "Z")), brass, col, bevel=0.005))
    parts.append(_p("ALC_TopCap", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.36), 0.125, 0.08, 12, "Z")), brass, col, bevel=0.005))
    parts.append(_p("ALC_Terminal", mp.bm_cylinder((0.0, 0.0, 0.42), 0.045, 0.055, 10, "Z"), copper, col, bevel=0.003))
    parts.append(_p("ALC_CoreRod", mp.bm_cylinder((0.0, 0.0, 0.20), 0.068, 0.25, 14, "Z"), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("ALC_Coil", _bm_torus_tilted((0.0, 0.0, 0.20), 0.085, 0.012, (0.0, 0.0, 0.0), 16, 6), gold, col, bevel=0.0))
    parts.append(_p("ALC_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.20), 0.112, 0.25, 16), glass, col, bevel=0.0, smooth=True, recalc_normals=False))
    for k in range(3):
        th = 2.0 * math.pi * k / 3.0
        parts.append(_p(f"ALC_Strut_{k}", mp.bm_box((0.120 * math.cos(th), 0.120 * math.sin(th), 0.20), (0.018, 0.018, 0.30)), mithril, col, bevel=0.002))

    _finalize_t7_item("SM_FF_AetherLeyCell", parts, col, brass, "T_Icon_AetherLeyCell", (0.66, -0.70, 0.50), 0.21, max_tris=2800)


def build_astral_resonator() -> None:
    """Floating crystal, nested astrolabe gimbal rings & copper harmonic coils in Sky-Silver cage (Radio Control Unit)."""
    col, m = _setup_scene()
    mithril, copper, gold, cyan, basalt = (
        m["M_FF_MithrilSteel"], m["M_FF_Copper"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("AR_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.03), 0.23, 0.06, 8, "Z")), basalt, col, bevel=0.005))
    parts.append(_p("AR_BaseRim", mp.bm_tube_ring((0.0, 0.0, 0.062), 0.22, 0.17, 0.022, 16, "Z"), gold, col, bevel=0.002))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        sx, sy = 0.17 * math.cos(th), 0.17 * math.sin(th)
        parts.append(_p(f"AR_Post_{k}", mp.bm_beam((sx, sy, 0.06), (sx * 0.88, sy * 0.88, 0.34), 0.034, 0.034), mithril, col, bevel=0.003))
        parts.append(_p(f"AR_Finial_{k}", _bm_octa_crystal((sx * 0.88, sy * 0.88, 0.37), 0.018, 0.055), gold, col, bevel=0.0, smooth=False))
    parts.append(_p("AR_TopRing", mp.bm_tube_ring((0.0, 0.0, 0.34), 0.18, 0.135, 0.028, 16, "Z"), gold, col, bevel=0.003))
    parts.append(_p("AR_CoilA", mp.bm_tube_ring((0.0, 0.0, 0.13), 0.122, 0.082, 0.042, 16, "Z"), copper, col, bevel=0.002))
    parts.append(_p("AR_CoilB", mp.bm_tube_ring((0.0, 0.0, 0.25), 0.122, 0.082, 0.042, 16, "Z"), copper, col, bevel=0.002))
    parts.append(_p("AR_Gimbal", _bm_torus_tilted((0.0, 0.0, 0.19), 0.115, 0.010, (55.0, 28.0, 0.0), 20, 6), gold, col, bevel=0.0))
    parts.append(_p("AR_Crystal", _bm_octa_crystal((0.0, 0.0, 0.19), 0.064, 0.17), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("AR_CrownTip", _bm_octa_crystal((0.0, 0.0, 0.39), 0.034, 0.095), cyan, col, bevel=0.0, smooth=False))

    _finalize_t7_item("SM_FF_AstralResonator", parts, col, mithril, "T_Icon_AstralResonator", (0.72, -0.76, 0.56), 0.19, max_tris=3200)


def build_archmage_grimoire() -> None:
    """Bound mahogany & sun-gold Archmage spell-tome with sculpted filigree clasps & levitating astrolabe."""
    col, m = _setup_scene()
    mahog, gold, brass, vellum, cyan, iron = (
        m["M_FF_Mahogany"], m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_SailCanvas"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_WroughtIron"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("AG_Cradle", mp.bm_box((0.0, 0.0, 0.025), (0.46, 0.34, 0.048)), iron, col, bevel=0.005))
    parts.append(_p("AG_SpineHub", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.056), 0.032, 0.31, 10, "Y")), brass, col, bevel=0.003))
    parts.append(_p("AG_CoverL", mp.bm_box((-0.115, 0.0, 0.075), (0.23, 0.30, 0.022), (0.0, -14.0, 0.0)), mahog, col, bevel=0.004))
    parts.append(_p("AG_CoverR", mp.bm_box((0.115, 0.0, 0.075), (0.23, 0.30, 0.022), (0.0, 14.0, 0.0)), mahog, col, bevel=0.004))
    parts.append(_p("AG_PagesL", mp.bm_box((-0.108, 0.0, 0.098), (0.20, 0.27, 0.034), (0.0, -13.0, 0.0)), vellum, col, bevel=0.004))
    parts.append(_p("AG_PagesR", mp.bm_box((0.108, 0.0, 0.098), (0.20, 0.27, 0.034), (0.0, 13.0, 0.0)), vellum, col, bevel=0.004))
    parts.append(_p("AG_Bookmark", mp.bm_box((0.055, -0.09, 0.075), (0.025, 0.14, 0.008), (-18.0, 0.0, 10.0)), cyan, col, bevel=0.0, smooth=False))
    for sx in (-0.22, 0.22):
        for sy in (-0.135, 0.135):
            parts.append(_p(f"AG_Clasp_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.088), (0.042, 0.042, 0.032)), gold, col, bevel=0.003))
    for sy in (-0.10, 0.0, 0.10):
        parts.append(_p(f"AG_SpineRib_{sy:.2f}", mp.bm_tube_ring((0.0, sy, 0.056), 0.038, 0.024, 0.018, 10, "Y"), gold, col, bevel=0.002))

    parts.append(_p("AG_HoverCrystal", _bm_octa_crystal((0.0, 0.0, 0.25), 0.064, 0.15), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("AG_HaloA", _bm_torus_tilted((0.0, 0.0, 0.25), 0.140, 0.012, (62.0, 15.0, 0.0), 22, 6), gold, col, bevel=0.0))
    parts.append(_p("AG_HaloB", _bm_torus_tilted((0.0, 0.0, 0.25), 0.112, 0.010, (-58.0, 28.0, 22.0), 20, 6), brass, col, bevel=0.0))
    for k in range(4):
        th = math.radians(k * 90.0)
        parts.append(_p(f"AG_HaloOrb_{k}", _bm_octa_crystal((0.14 * math.cos(th), 0.07 * math.sin(th), 0.25 + 0.11 * math.sin(th)), 0.018, 0.042), cyan, col, bevel=0.0, smooth=False))

    _finalize_t7_item("SM_FF_ArchmageGrimoire", parts, col, iron, "T_Icon_ArchmageGrimoire", (0.70, -0.78, 0.56), 0.16, max_tris=3400)


def build_astral_chronometer_core() -> None:
    """Intricate interlocking Sun-Gold astrolabe clockwork spheres around an emerald celestial heart."""
    col, m = _setup_scene()
    basalt, gold, mithril, brass, emerald = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["MI_FF_EmeraldRuneGlow"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("ACC_Plinth", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.035), 0.22, 0.07, 8, "Z")), basalt, col, bevel=0.006))
    parts.append(_p("ACC_YokeL", mp.bm_box((-0.20, 0.0, 0.18), (0.04, 0.055, 0.24)), brass, col, bevel=0.004))
    parts.append(_p("ACC_YokeR", mp.bm_box((0.20, 0.0, 0.18), (0.04, 0.055, 0.24)), brass, col, bevel=0.004))
    parts.append(_p("ACC_GearBase", mp.bm_spur_gear((0.0, 0.0, 0.085), 0.16, 0.125, 0.024, 0.025, 12, "Z"), gold, col, bevel=0.0))
    parts.append(_p("ACC_RingOuter", _bm_torus_tilted((0.0, 0.0, 0.25), 0.175, 0.015, (86.0, 0.0, 15.0), 24, 8), gold, col, bevel=0.0))
    parts.append(_p("ACC_RingMid", _bm_torus_tilted((0.0, 0.0, 0.25), 0.138, 0.013, (-55.0, 38.0, 0.0), 22, 6), mithril, col, bevel=0.0))
    parts.append(_p("ACC_RingInner", _bm_torus_tilted((0.0, 0.0, 0.25), 0.100, 0.011, (38.0, -62.0, 30.0), 20, 6), brass, col, bevel=0.0))
    parts.append(_p("ACC_Heart", _bm_octa_crystal((0.0, 0.0, 0.25), 0.068, 0.14), emerald, col, bevel=0.0, smooth=False))

    _finalize_t7_item("SM_FF_AstralChronometerCore", parts, col, brass, "T_Icon_AstralChronometerCore", (0.72, -0.78, 0.56), 0.21, max_tris=3600)


def build_void_ward_filter() -> None:
    """Brass & dark charcoal hexagonal filter canister sealed with an emerald ward gem."""
    col, m = _setup_scene()
    brass, basalt, copper, emerald = m["M_FF_Brass"], m["M_FF_DarkBasalt"], m["M_FF_Copper"], m["MI_FF_EmeraldRuneGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("VWF_Can", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.12), 0.145, 0.24, 6, "Z")), brass, col, bevel=0.005))
    parts.append(_p("VWF_CarbonBand", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.12), 0.152, 0.11, 6, "Z")), basalt, col, bevel=0.003))
    parts.append(_p("VWF_Sieve", mp.bm_tube_ring((0.0, 0.0, 0.245), 0.135, 0.095, 0.028, 12, "Z"), copper, col, bevel=0.002))
    parts.append(_p("VWF_SealGem", _bm_octa_crystal((0.0, 0.0, 0.26), 0.048, 0.085), emerald, col, bevel=0.0, smooth=False))

    _finalize_t7_item("SM_FF_VoidWardFilter", parts, col, brass, "T_Icon_VoidWardFilter", (0.64, -0.68, 0.52), 0.14, max_tris=2000)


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
    core_mat = m[core_mat_key]
    trim_mat = m[trim_mat_key]
    band_mat = m[band_mat_key]
    basalt = m["M_FF_DarkBasalt"]
    oak = m["M_FF_WarmOak"]
    glass = m["M_FF_ClearCisternGlass"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Fl_Foot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.028), 0.138, 0.056, 12, "Z")), basalt, col, bevel=0.004))
    parts.append(_p("Fl_Fluid", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.175), 0.118, 0.21, 14, "Z")), core_mat, col, bevel=0.008))
    parts.append(_p("Fl_Glass", mp.bm_open_cylinder((0.0, 0.0, 0.185), 0.142, 0.23, 18), glass, col, bevel=0.0, smooth=True, recalc_normals=False))
    parts.append(_p("Fl_Waist", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.156, 0.138, 0.032, 18, "Z"), trim_mat, col, bevel=0.003))
    parts.append(_p("Fl_Shoulder", mp.bm_tube_ring((0.0, 0.0, 0.305), 0.148, 0.072, 0.028, 16, "Z"), band_mat, col, bevel=0.003))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"Fl_Rib_{k}", mp.bm_box((0.144 * math.cos(th), 0.144 * math.sin(th), 0.185), (0.018, 0.018, 0.23)), trim_mat, col, bevel=0.002))
    parts.append(_p("Fl_Neck", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.345), 0.068, 0.075, 14, "Z")), trim_mat, col, bevel=0.003))
    parts.append(_p("Fl_Cork", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.405), 0.052, 0.055, 10, "Z")), oak, col, bevel=0.003))
    if spout:
        pts = mp.sample_cubic_bezier((0.07, 0.0, 0.34), (0.14, 0.0, 0.35), (0.19, 0.0, 0.30), (0.22, 0.0, 0.26), steps=4)
        parts.append(_p("Fl_Spout", mp.bm_curved_pipe(pts, 0.018, segs=8, collar_indices=[0, 4]), band_mat, col, bevel=0.0))

    if export_fbx:
        _finalize_t7_item(name, parts, col, trim_mat, icon_name, (0.74, -0.78, 0.56), 0.21, max_tris=3600)
    else:
        mp.center_xy_and_ground_z0(parts)
        for o in parts:
            mp.apply_box_uv(o.data, 1.4, True)
            mp.apply_weighted_normals(o)
        cam = bpy.data.objects.get("Studio_Icon_Camera")
        if cam is not None:
            cam.location = Vector((0.74, -0.78, 0.56))
            cam.data.lens = 52.0
            toolkit._point_at(cam, Vector((0.0, 0.0, 0.21)))
        for lname, loc, energy, lsize in ITEM_LIGHTS:
            lo = bpy.data.objects.get(lname)
            if lo is not None:
                lo.location = loc
                lo.data.energy = energy
                lo.data.size = lsize
                toolkit._point_at(lo, Vector((0.0, 0.0, 0.21)))
        SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
        sb = SCRATCH_BLEND_DIR / f"{name}.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(sb))
        toolkit.cmd_render_icon(sb, ICON_DIR / f"{icon_name}_256.png", ICON_DIR / f"{icon_name}_512.png")
        mp.render_qa_sheet(sb, QA_DIR / f"QA_{icon_name}.png", Vector((0.74, -0.78, 0.56)), Vector((0.0, 0.0, 0.21)), cam_lens=52.0)


def build_arcane_warding_vestments() -> None:
    """Layered Alchemist Arch-Warden cuirass & pauldrons with brass belt vials and emerald octagram sigil."""
    col, m = _setup_scene()
    leather, mahog, gold, brass, mithril, emerald = (
        m["M_FF_Leather"], m["M_FF_Mahogany"], m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["MI_FF_EmeraldRuneGlow"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("AWV_Torso", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.24), 0.185, 0.42, 10, "Z", radius2=0.195)), leather, col, bevel=0.012))
    parts.append(_p("AWV_ChestPlate", mp.bm_box((0.0, -0.145, 0.29), (0.26, 0.065, 0.22)), mahog, col, bevel=0.008))
    parts.append(_p("AWV_Gorget", mp.bm_tube_ring((0.0, 0.0, 0.43), 0.155, 0.105, 0.045, 14, "Z"), gold, col, bevel=0.003))
    parts.append(_p("AWV_CrestRing", mp.bm_tube_ring((0.0, -0.175, 0.30), 0.072, 0.048, 0.022, 12, "Y"), gold, col, bevel=0.002))
    parts.append(_p("AWV_WardGem", _bm_octa_crystal((0.0, -0.185, 0.30), 0.040, 0.078), emerald, col, bevel=0.0, smooth=False))
    parts.append(_p("AWV_Belt", mp.bm_tube_ring((0.0, 0.0, 0.12), 0.215, 0.175, 0.062, 14, "Z"), brass, col, bevel=0.004))
    parts.append(_p("AWV_BeltBuckle", mp.bm_box((0.0, -0.215, 0.12), (0.085, 0.032, 0.072)), gold, col, bevel=0.003))
    for sx in (-1.0, 1.0):
        # Double-layered sculpted shoulder pauldrons + chest rib straps + belt reagent vials
        parts.append(_p(f"AWV_PauldronA_{sx:.0f}", mp.bm_box((sx * 0.22, 0.0, 0.39), (0.15, 0.24, 0.12), (0.0, sx * -32.0, 0.0)), mithril, col, bevel=0.008))
        parts.append(_p(f"AWV_PauldronB_{sx:.0f}", mp.bm_box((sx * 0.25, 0.0, 0.31), (0.12, 0.20, 0.08), (0.0, sx * -48.0, 0.0)), gold, col, bevel=0.006))
        parts.append(_p(f"AWV_Strap_{sx:.0f}", mp.bm_beam((sx * 0.08, -0.16, 0.15), (sx * 0.18, -0.06, 0.42), 0.032, 0.020), brass, col, bevel=0.003))
        parts.append(_p(f"AWV_Vial_{sx:.0f}", _poke_ngons(mp.bm_cylinder((sx * 0.11, -0.205, 0.12), 0.022, 0.090, 10, "Z")), emerald, col, bevel=0.0, smooth=False))
        parts.append(_p(f"AWV_VialCap_{sx:.0f}", _poke_ngons(mp.bm_cylinder((sx * 0.11, -0.205, 0.168), 0.025, 0.022, 10, "Z")), gold, col, bevel=0.002))

    _finalize_t7_item("SM_FF_ArcaneWardingVestments", parts, col, brass, "T_Icon_ArcaneWardingVestments", (0.78, -0.82, 0.62), 0.24, max_tris=3200)


def _bm_tapered_feather(
    p0: tuple[float, float, float] | Vector,
    p1: tuple[float, float, float] | Vector,
    root_chord: float,
    tip_chord: float,
    thickness: float,
) -> bmesh.types.BMesh:
    """Build a 3-station tapered diamond-profile wing feather from p0 to pointed tip p1 (0 n-gons)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    span = v1 - v0
    u_hat = span.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(u_hat.dot(Vector((0.0, 0.0, 1.0)))) < 0.96 else Vector((1.0, 0.0, 0.0))
    c_hat = (ref - ref.dot(u_hat) * u_hat).normalized()
    n_hat = u_hat.cross(c_hat).normalized()

    mid_chord = max(root_chord, tip_chord) * 1.18
    stations = [
        (0.00, root_chord, thickness),
        (0.55, mid_chord, thickness * 1.05),
        (0.90, tip_chord, thickness * 0.42),
    ]

    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for t, chord, thick in stations:
        center = v0.lerp(v1, t)
        hc = chord * 0.5
        ht = thick * 0.5
        ring = [
            bm.verts.new(center + c_hat * hc),
            bm.verts.new(center + n_hat * ht),
            bm.verts.new(center - c_hat * hc),
            bm.verts.new(center - n_hat * ht),
        ]
        rings.append(ring)

    # Cap root face (quad, 0 n-gons)
    bm.faces.new([rings[0][3], rings[0][2], rings[0][1], rings[0][0]])
    # Bridge successive stations with quads
    for s_idx in range(len(rings) - 1):
        r0 = rings[s_idx]
        r1 = rings[s_idx + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])

    # Pointed feather tip apex at t = 1.0
    apex = bm.verts.new(v1)
    tip_ring = rings[-1]
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new([tip_ring[k], tip_ring[kn], apex])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _create_hover_cloak_parts(col: bpy.types.Collection, m: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    mahog, leather, gold, mithril, brass, cyan = (
        m["M_FF_Mahogany"], m["M_FF_Leather"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Sleek leather-and-mahogany arched dorsal pack + mithril spine plate + brass trim rings
    parts.append(_p("AHC_Carapace", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.0), 0.132, 0.38, 12, "Z", radius2=0.110)), mahog, col, bevel=0.008))
    parts.append(_p("AHC_LeatherPack", mp.bm_box((0.0, 0.035, -0.02), (0.24, 0.14, 0.31)), leather, col, bevel=0.012))
    parts.append(_p("AHC_TopTrimRing", mp.bm_tube_ring((0.0, 0.0, 0.175), 0.124, 0.094, 0.030, 12, "Z"), brass, col, bevel=0.0))
    parts.append(_p("AHC_BotTrimRing", mp.bm_tube_ring((0.0, 0.0, -0.175), 0.146, 0.114, 0.032, 12, "Z"), brass, col, bevel=0.0))
    parts.append(_p("AHC_GorgetPlate", mp.bm_box((0.0, -0.110, 0.03), (0.16, 0.045, 0.30)), mithril, col, bevel=0.005))

    # Astrolabe halo & core crystal seated cleanly proud on the gorget plate (zero floating gap or carapace clipping)
    parts.append(_p("AHC_GoldChestRim", mp.bm_tube_ring((0.0, -0.136, 0.03), 0.096, 0.072, 0.024, 12, "Y"), gold, col, bevel=0.0))
    parts.append(_p("AHC_CoreCrystal", _bm_octa_crystal((0.0, -0.142, 0.03), 0.046, 0.115), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("AHC_HaloOuter", _bm_torus_tilted((0.0, -0.140, 0.03), 0.138, 0.012, (90.0, 0.0, 0.0), 18, 5), gold, col, bevel=0.0))
    parts.append(_p("AHC_HaloInner", _bm_torus_tilted((0.0, -0.142, 0.03), 0.112, 0.009, (78.0, 22.0, 0.0), 16, 5), mithril, col, bevel=0.0))
    for k in range(4):
        th = math.radians(k * 90.0)
        parts.append(_p(f"AHC_HaloNode_{k}", _bm_octa_crystal((0.138 * math.cos(th), -0.140, 0.03 + 0.138 * math.sin(th)), 0.016, 0.036), cyan, col, bevel=0.0, smooth=False))

    for sx in (-1.0, 1.0):
        # Shoulder brass spur gear joined cleanly to dorsal pack + swept golden leading spar + brass rib
        parts.append(_p(f"AHC_WingGear_{sx:.0f}", mp.bm_spur_gear((sx * 0.16, 0.03, 0.13), 0.078, 0.056, 0.024, 0.028, 8, "Y"), brass, col, bevel=0.0))
        spar_p0 = Vector((sx * 0.15, 0.03, 0.14))
        spar_p1 = Vector((sx * 0.66, 0.15, 0.36))
        parts.append(_p(f"AHC_UpperSpar_{sx:.0f}", mp.bm_beam(tuple(spar_p0), tuple(spar_p1), 0.034, 0.026), gold, col, bevel=0.003))
        parts.append(_p(f"AHC_SecondaryRib_{sx:.0f}", mp.bm_beam((sx * 0.15, 0.04, 0.07), (sx * 0.44, 0.14, 0.12), 0.024, 0.018), brass, col, bevel=0.002))

        # 5 layered tapered pinion feathers fanning outward & slightly back (+Y), immune to Euler sign bugs
        feather_specs = [
            ((sx * 0.16, 0.04, 0.14), (sx * 0.70, 0.17, 0.36), 0.078, 0.014, 0.022, gold),
            ((sx * 0.16, 0.05, 0.11), (sx * 0.62, 0.18, 0.22), 0.080, 0.015, 0.020, mithril),
            ((sx * 0.15, 0.06, 0.07), (sx * 0.54, 0.19, 0.08), 0.076, 0.015, 0.020, gold),
            ((sx * 0.14, 0.07, 0.02), (sx * 0.44, 0.18, -0.05), 0.070, 0.014, 0.018, leather),
            ((sx * 0.13, 0.08, -0.03), (sx * 0.35, 0.17, -0.17), 0.062, 0.014, 0.018, leather),
        ]
        for vi, (fp0, fp1, rc, tc, thk, fmat) in enumerate(feather_specs):
            parts.append(_p(f"AHC_Feather_{sx:.0f}_{vi}", _bm_tapered_feather(fp0, fp1, rc, tc, thk), fmat, col, bevel=0.0))

        # Small cyan crystal gem embedded tightly onto the upper gold wing spar at t = 0.80 (zero floating gap)
        gem_pos = spar_p0.lerp(spar_p1, 0.80) + Vector((0.0, -0.004, 0.002))
        parts.append(_p(f"AHC_FeatherGem_{sx:.0f}", _bm_octa_crystal(gem_pos, 0.022, 0.052), cyan, col, bevel=0.0, smooth=False))

        # Dual mithril/gold ducted aether thruster nacelles with horizontal brass mounting struts & recessed cyan crystals
        parts.append(_p(f"AHC_ThrusterStrut_{sx:.0f}", mp.bm_beam((sx * 0.10, -0.01, -0.05), (sx * 0.25, -0.01, -0.08), 0.032, 0.028), brass, col, bevel=0.002))
        parts.append(_p(f"AHC_ThrusterShroud_{sx:.0f}", mp.bm_tube_ring((sx * 0.25, -0.01, -0.08), 0.078, 0.056, 0.16, 12, "Z"), mithril, col, bevel=0.0))
        parts.append(_p(f"AHC_ThrusterRing_{sx:.0f}", mp.bm_tube_ring((sx * 0.25, -0.01, -0.15), 0.084, 0.058, 0.028, 12, "Z"), gold, col, bevel=0.0))
        parts.append(_p(f"AHC_ThrusterOrb_{sx:.0f}", _bm_octa_crystal((sx * 0.25, -0.01, -0.17), 0.044, 0.076), cyan, col, bevel=0.0, smooth=False))
    return parts


def build_arcane_hover_cloak() -> None:
    """Export both SK_3pHoverPack_01-aligned SM_FF_ArcaneHoverCloak (equipment) and grounded SM_FF_ArcaneHoverCloak_Item + icon."""
    col, m = _setup_scene()
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    ref_glb = REPO_ROOT / "assets" / "reference_models" / "by_category" / "equipment" / "HoverPack" / "Mesh" / "SK_3pHoverPack_01.glb"
    if ref_glb.exists():
        before_objs = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(ref_glb))
        imported_objs = [o for o in bpy.data.objects if o not in before_objs]
        for o in imported_objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            ref_col.objects.link(o)
            o.hide_render = True
            o.hide_viewport = False
        print(f"[SM_FF_ArcaneHoverCloak] Imported {len(imported_objs)} reference objects from {ref_glb.name} into Reference_NonExport", flush=True)

    parts = _create_hover_cloak_parts(col, m)
    # Orient into SK_3pHoverPack_01 component space:
    # +Y = BACK outward behind pioneer (astrolabe face), -Y = FRONT toward pioneer's chest (leather pad),
    # dorsal center at (0.0, +0.26, +1.28) m above feet Z=0.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
        obj.location = Vector((0.0, 0.26, 1.28))
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()

    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    print(
        f"[SM_FF_ArcaneHoverCloak] Component-space bounds: "
        f"X=[{mn[0]:.3f}, {mx[0]:.3f}], Y=[{mn[1]:.3f}, {mx[1]:.3f}], Z=[{mn[2]:.3f}, {mx[2]:.3f}]",
        flush=True,
    )
    if mn[2] <= 0.85 or mn[1] <= 0.03:
        raise RuntimeError(
            f"SM_FF_ArcaneHoverCloak alignment check failed: min_z={mn[2]:.3f} (need > 0.85), min_y={mn[1]:.3f} (need > 0.03)"
        )

    _finalize_t7_item(
        "SM_FF_ArcaneHoverCloak",
        parts,
        col,
        m["M_FF_SunGold"],
        icon_name=None,
        cam_loc=(1.15, 1.45, 1.65),
        target_z=1.28,
        target=(0.0, 0.26, 1.28),
        max_tris=4600,
        ground=False,
        blend_dir=EQUIP_BLEND_DIR,
        export_dir=EXPORT_EQUIP_DIR,
    )

    col, m = _setup_scene()
    parts = _create_hover_cloak_parts(col, m)
    _finalize_t7_item(
        "SM_FF_ArcaneHoverCloak_Item",
        parts,
        col,
        m["M_FF_SunGold"],
        icon_name="T_Icon_ArcaneHoverCloak",
        cam_loc=(1.15, -1.25, 0.85),
        target_z=0.28,
        max_tris=4600,
        ground=True,
        blend_dir=BLEND_DIR,
        export_dir=EXPORT_ITEM_DIR,
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Tier 7 items and equipment")
    parser.add_argument("--only-hovercloak", action="store_true", help="Build only SM_FF_ArcaneHoverCloak and SM_FF_ArcaneHoverCloak_Item")
    args = parser.parse_args(argv)

    if args.only_hovercloak:
        build_arcane_hover_cloak()
        return 0
    build_sky_silver_ore()
    build_sky_silver_shards()
    build_sky_silver_ingot()
    build_gilded_sky_silver_plate()
    build_runed_sky_silver_casing()
    build_aether_ley_cell()
    build_astral_resonator()
    build_archmage_grimoire()
    build_astral_chronometer_core()
    build_void_ward_filter()
    _build_flask_or_liquid("SM_FF_FlaskSkySilverSlurry", "T_Icon_FlaskSkySilverSlurry", "MI_FF_ArcaneCyanGlow", "M_FF_MithrilSteel", "M_FF_Brass", spout=False, export_fbx=True)
    _build_flask_or_liquid("SM_FF_FlaskVitriolElixir", "T_Icon_FlaskVitriolElixir", "MI_FF_SunGoldGlow", "M_FF_Brass", "M_FF_Brimstone", spout=True, export_fbx=True)
    _build_flask_or_liquid("Icon_SkySilverSlurry", "T_Icon_SkySilverSlurry", "MI_FF_ArcaneCyanGlow", "M_FF_MithrilSteel", "M_FF_SunGold", spout=True, export_fbx=False)
    _build_flask_or_liquid("Icon_VitriolElixir", "T_Icon_VitriolElixir", "MI_FF_EmeraldRuneGlow", "M_FF_Brass", "M_FF_Brimstone", spout=True, export_fbx=False)
    build_arcane_warding_vestments()
    build_arcane_hover_cloak()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
