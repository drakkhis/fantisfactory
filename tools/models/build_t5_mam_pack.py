#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 5 MAM Companion Items, Weapons & Buildings (AAA Pass):
  Items (grounded Z=0, centered XY, <= 3,500 tris, 0 degens):
    1. SM_FF_SwiftWeaveConduit   (Desc_HighSpeedConnector_C -> T_Icon_SwiftWeaveConduit_{256,512})
    2. SM_FF_SmokelessPowder     (Desc_GunpowderMK2_C -> T_Icon_SmokelessPowder_{256,512})
    3. SM_FF_RunicShot           (Desc_CartridgeStandard_C -> T_Icon_RunicShot_{256,512})
    4. SM_FF_SeekerShot          (Desc_CartridgeSmartProjectile_C -> T_Icon_SeekerShot_{256,512})
    5. SM_FF_BlastingIronBolt    (Desc_RebarExplosive_C -> T_Icon_BlastingIronBolt_{256,512})
    6. SM_FF_ClusterNobelisk     (Desc_NobeliskCluster_C -> T_Icon_ClusterNobelisk_{256,512})

  Arcane Arquebus (Equip_Rifle_C):
    7. SM_FF_ArcaneArquebus      (held, origin=handle(0,0,0), -Y=muzzle, NEVER grounded!)
       SM_FF_ArcaneArquebus_Item (grounded Z=0, T_Icon_ArcaneArquebus_{256,512})

  Tier 5 MAM Buildings:
    8. SM_FF_PriorityCutOffDial  (Build_PriorityPowerSwitch_C BeepBoopPanel / SM_SmartPowerSwitch_01)
       + composite T_Icon_PriorityCutOffLever_{256,512}
    9. SM_FF_GeothermalVentTap   (Build_GeneratorGeoThermal_C / SM_GeneratorGeoThermal_01, Foot_01..04)
       + T_Icon_GeothermalVentTap_{256,512}

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t5_mam_pack.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import build_t5_items_pack as t5_items  # noqa: E402
import build_t5_machines_pack as t5_mach  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

ITEM_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "items"
EQUIP_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "equipment"
MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier05" / "mam"
TEX_ARQUEBUS_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "tier05" / "arcane_arquebus"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ARQUEBUS_BAKE_RES = 1024
ARQUEBUS_BAKE_MARGIN = 6

ARQUEBUS_PBR_SOURCES = {
    "mahogany": REPO_ROOT / "assets" / "textures" / "custom" / "mahogany" / "T_FF_Mahogany_BaseColor.png",
    "oak": REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt" / "T_FF_WarmOak_BC.png",
    "leather": REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_leather" / "T_brown_leather_BaseColor.png",
    "brass": REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_BaseColor.png",
    "sungold": REPO_ROOT / "assets" / "textures" / "custom" / "sungold" / "T_FF_SunGold_BaseColor.png",
    "mithril": REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A" / "T_Metal055A_BaseColor.png",
    "iron": REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png",
}

ITEM_LIGHTS = t5_items.ITEM_LIGHTS
MACHINE_LIGHTS = t5_mach.MACHINE_LIGHTS


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 42.0,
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
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _finalize_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))
    _check_budget(name, parts, 3500)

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
        fbx_out=ITEM_EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens,
        texels_per_meter=1.7,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


# ---------------------------------------------------------------------------
# 1-6. Tier 5 MAM Items & Munitions (AAA Pass)
# ---------------------------------------------------------------------------

def build_swift_weave_conduit() -> None:
    """Braided 3-strand copper/gold wire spool on an iron frame with loose arcane connector prongs."""
    col, m = _setup_scene()
    mahog, gold, brass, copper, mithril, iron, cyan = (
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["M_FF_Brass"],
        m["M_FF_Copper"],
        m["M_FF_MithrilSteel"],
        m["M_FF_WroughtIron"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        # Spool Iron Stand Cradle + Axle
        _p("SWC_StandBase", mp.bm_box((0.0, 0.0, 0.018), (0.28, 0.22, 0.032)), iron, col, bevel=0.004),
        _p("SWC_SpoolCore", mp.bm_cylinder((0.0, 0.0, 0.145), 0.068, 0.145, 14, "X"), iron, col, 0.0),
    ]
    for sx in (-0.085, 0.085):
        parts.append(_p(f"SWC_SpoolFlange_{sx:.2f}", mp.bm_spoked_wheel((sx, 0.0, 0.145), "X", 0.135, 0.022, 0.042, spoke_count=6, spoke_r=0.014, segs=16), mahog, col, 0.0))
        parts.append(_p(f"SWC_SpoolRim_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.145), 0.138, 0.118, 0.024, 16, "X"), brass, col, 0.0))
        parts.append(_p(f"SWC_Stanchion_{sx:.2f}", mp.bm_beam((sx * 1.25, 0.0, 0.032), (sx * 1.15, 0.0, 0.155), 0.024, 0.024), iron, col, 0.0, smooth=False))
    # Braided Copper & Gold Coil Windings on Spool
    parts.append(_p("SWC_WindCopper", mp.bm_coil_spring((0.0, 0.0, 0.145), 0.095, 0.014, 0.125, turns=4.5, steps_per_turn=12, wire_sides=6, axis="X"), copper, col, 0.0))
    parts.append(_p("SWC_WindGold", mp.bm_coil_spring((0.012, 0.0, 0.145), 0.098, 0.010, 0.110, turns=4.0, steps_per_turn=12, wire_sides=6, axis="X"), gold, col, 0.0))
    # Loose Extended Runic Plug Block + 3 Gleaming Mithril Prongs forward along -Y
    lead_pts = mp.sample_cubic_bezier((0.0, -0.095, 0.11), (0.04, -0.15, 0.08), (0.08, -0.16, 0.045), (0.14, -0.10, 0.045), steps=5)
    parts.append(_p("SWC_LeadCable", mp.bm_curved_pipe(lead_pts, 0.016, segs=8), copper, col, 0.0))
    parts.append(_p("SWC_PlugHead", mp.bm_box((0.18, -0.09, 0.045), (0.075, 0.095, 0.052)), brass, col, bevel=0.004))
    parts.append(_p("SWC_PlugCore", mp.bm_box((0.18, -0.09, 0.072), (0.042, 0.056, 0.014)), cyan, col, 0.0))
    for py in (-0.118, -0.09, -0.062):
        parts.append(_p(f"SWC_Prong_{py:.3f}", mp.bm_cylinder((0.24, py, 0.045), 0.010, 0.065, 8, "X", radius2=0.005), mithril, col, 0.0))
    _finalize_item("SM_FF_SwiftWeaveConduit", parts, col, brass, "T_Icon_SwiftWeaveConduit", (0.76, -0.82, 0.58), 0.13, cam_lens=54.0)


def build_smokeless_powder() -> None:
    """Staved mahogany & brass-hooped powder keg filled with dark charcoal smokeless propellant grains, brass scoop, and neatly leaned lid."""
    import bmesh
    from mathutils import Matrix, Vector

    col, m = _setup_scene()
    iron = m["M_FF_WroughtIron"]
    mithril = m["M_FF_MithrilSteel"]
    brass = m["M_FF_Brass"]
    oak = m["M_FF_Mahogany"]
    basalt = m["M_FF_DarkBasalt"]
    brim = m["M_FF_Brimstone"]
    copper = m["M_FF_Copper"]

    def _xform_bm(bm: bmesh.types.BMesh, rot_deg: tuple[float, float, float], loc: tuple[float, float, float]) -> bmesh.types.BMesh:
        mat = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc)) @ mat, verts=bm.verts)
        return bm

    parts = [
        # Bulged staved mahogany keg barrel seated flush at Z = 0; top face tucked under steel top rim so hollow top reveals powder
        mp.create_part("SP_BarrelLower", mp.bm_cylinder((0.0, 0.0, 0.080), 0.134, 0.152, 16, "Z", radius2=0.154), oak, col, bevel_width=0.002, bevel_segments=1),
        mp.create_part("SP_BarrelUpper", mp.bm_cylinder((0.0, 0.0, 0.212), 0.154, 0.124, 16, "Z", radius2=0.138), oak, col, bevel_width=0.002, bevel_segments=1),
        mp.create_part("SP_BotRim", mp.bm_tube_ring((0.0, 0.0, 0.014), 0.148, 0.124, 0.028, 16, "Z"), iron, col, bevel_width=0.002, bevel_segments=1),
        mp.create_part("SP_MidBelt", mp.bm_tube_ring((0.0, 0.0, 0.152), 0.162, 0.144, 0.026, 16, "Z"), brass, col, bevel_width=0.002, bevel_segments=1),
        mp.create_part("SP_TopRim", mp.bm_tube_ring((0.0, 0.0, 0.285), 0.148, 0.118, 0.028, 16, "Z"), mithril, col, bevel_width=0.002, bevel_segments=1),
        # Deep recessed dark charcoal propellant fill bed inside open barrel top (proud of wood cap, nestled below steel rim)
        _p("SP_PowderBed", mp.bm_cylinder((0.0, 0.0, 0.283), 0.124, 0.016, 16, "Z", radius2=0.120), basalt, col, 0.0),
        _p("SP_PowderMound", mp.bm_cylinder((0.0, 0.0, 0.293), 0.108, 0.012, 14, "Z", radius2=0.056), basalt, col, 0.0),
    ]

    # Extruded charcoal/gunmetal smokeless propellant pellets & cordite cylinders (strictly inside inner rim r < 0.11)
    pellets = [
        ((0.000, 0.005, 0.300), 0.014, 0.032, (78.0, 12.0, 22.0), basalt),
        ((0.036, -0.022, 0.297), 0.013, 0.028, (82.0, -18.0, -35.0), iron),
        ((-0.028, 0.038, 0.298), 0.013, 0.030, (74.0, 24.0, 58.0), basalt),
        ((0.052, 0.028, 0.295), 0.012, 0.026, (86.0, -8.0, 110.0), iron),
        ((0.008, -0.052, 0.295), 0.012, 0.026, (80.0, 15.0, -72.0), basalt),
        ((-0.058, -0.016, 0.293), 0.011, 0.024, (85.0, -22.0, 40.0), iron),
        ((0.018, 0.064, 0.293), 0.011, 0.024, (76.0, 10.0, -15.0), basalt),
        ((0.072, -0.012, 0.292), 0.010, 0.022, (84.0, 14.0, 65.0), basalt),
        ((-0.038, -0.064, 0.292), 0.010, 0.022, (81.0, -12.0, -52.0), iron),
        ((-0.010, -0.018, 0.304), 0.012, 0.026, (64.0, 20.0, -25.0), iron),
        ((0.028, 0.012, 0.305), 0.011, 0.024, (68.0, -14.0, 48.0), basalt),
        ((0.044, -0.052, 0.292), 0.010, 0.020, (88.0, 6.0, 18.0), basalt),
    ]
    for idx, (pos, rad, ht, rot, mat) in enumerate(pellets):
        bm_pellet = mp.bm_cylinder((0.0, 0.0, 0.0), rad, ht, 8, "Z")
        _xform_bm(bm_pellet, rot, pos)
        parts.append(_p(f"SP_Pellet_{idx}", bm_pellet, mat, col, 0.0))

    # Stamped wrought-iron & copper guild hazard medallion flush against front camera-facing curve of brass mid-belt
    bm_seal = _xform_bm(mp.bm_cylinder((0.0, 0.0, 0.0), 0.036, 0.012, 10, "Z"), (0.0, 90.0, -47.0), (0.111, -0.119, 0.152))
    bm_seal_in = _xform_bm(mp.bm_cylinder((0.0, 0.0, 0.005), 0.024, 0.008, 10, "Z"), (0.0, 90.0, -47.0), (0.111, -0.119, 0.152))
    parts.append(_p("SP_SealPlaque", bm_seal, iron, col, 0.0))
    parts.append(_p("SP_SealEmblem", bm_seal_in, copper, col, 0.0))

    # Oak lid with brass grip resting on ground Z = 0 and leaning gently against right-rear keg curve (zero clipping)
    lid_rot = (0.0, 72.0, 26.0)
    lid_loc = (0.175, 0.085, 0.119)
    bm_lid = _xform_bm(mp.bm_cylinder((0.0, 0.0, 0.0), 0.122, 0.020, 14, "Z"), lid_rot, lid_loc)
    bm_lid_boss = _xform_bm(mp.bm_cylinder((0.0, 0.0, 0.014), 0.030, 0.012, 10, "Z"), lid_rot, lid_loc)
    bm_lid_ring = _xform_bm(mp.bm_tube_ring((0.0, 0.0, 0.024), 0.022, 0.014, 0.008, 10, "Z"), lid_rot, lid_loc)
    parts.append(mp.create_part("SP_Lid", bm_lid, oak, col, bevel_width=0.002, bevel_segments=1, sharp_angle_deg=45.0))
    parts.append(_p("SP_LidBoss", bm_lid_boss, brass, col, 0.0))
    parts.append(_p("SP_LidGrip", bm_lid_ring, iron, col, 0.0))

    # Brass/copper measuring scoop resting in the powder bed and braced over the left rim
    bm_cup = _xform_bm(mp.bm_cylinder((0.0, 0.0, 0.0), 0.024, 0.056, 10, "X", radius2=0.017), (0.0, -14.0, 12.0), (-0.068, -0.026, 0.312))
    bm_neck = _xform_bm(mp.bm_cylinder((0.048, 0.0, 0.006), 0.007, 0.068, 8, "X"), (0.0, -14.0, 12.0), (-0.068, -0.026, 0.312))
    bm_pommel = _xform_bm(mp.bm_cylinder((0.082, 0.0, 0.006), 0.011, 0.014, 8, "X"), (0.0, -14.0, 12.0), (-0.068, -0.026, 0.312))
    parts.append(_p("SP_ScoopCup", bm_cup, copper, col, 0.0))
    parts.append(_p("SP_ScoopHandle", bm_neck, brass, col, 0.0))
    parts.append(_p("SP_ScoopPommel", bm_pommel, brass, col, 0.0))

    _finalize_item("SM_FF_SmokelessPowder", parts, col, brass, "T_Icon_SmokelessPowder", (0.80, -0.86, 0.62), 0.16, cam_lens=54.0)


def build_runic_shot() -> None:
    """Brass-rimmed 6-round bandolier cartridge tray holding flanged runic brass shells."""
    col, m = _setup_scene()
    leather, brass, gold, iron, sun, mithril = (
        m["M_FF_Leather"],
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["M_FF_WroughtIron"],
        m["MI_FF_SunGoldGlow"],
        m["M_FF_MithrilSteel"],
    )
    parts = [
        _p("RS_ClipBase", mp.bm_box((0.0, 0.0, 0.036), (0.36, 0.145, 0.052)), leather, col, bevel=0.005),
        _p("RS_ClipRim", mp.bm_box((0.0, 0.0, 0.064), (0.37, 0.155, 0.020)), iron, col, bevel=0.003),
    ]
    for k in range(6):
        cx = -0.140 + k * 0.056
        parts.append(_p(f"RS_Rim_{k}", mp.bm_cylinder((cx, 0.0, 0.076), 0.024, 0.012, 10, "Z"), gold, col, 0.0))
        parts.append(_p(f"RS_Casing_{k}", mp.bm_cylinder((cx, 0.0, 0.145), 0.020, 0.132, 10, "Z"), brass, col, 0.0))
        parts.append(_p(f"RS_RuneRing_{k}", mp.bm_tube_ring((cx, 0.0, 0.188), 0.023, 0.018, 0.016, 10, "Z"), sun, col, 0.0))
        parts.append(_p(f"RS_Slug_{k}", mp.bm_cylinder((cx, 0.0, 0.236), 0.018, 0.062, 10, "Z", radius2=0.004), mithril, col, 0.0))
    _finalize_item("SM_FF_RunicShot", parts, col, brass, "T_Icon_RunicShot", (0.76, -0.80, 0.56), 0.13, cam_lens=54.0)


def build_seeker_shot() -> None:
    """5-round rack of sleek fin-stabilized mithril seeker darts with violet crystal tips in gold claws."""
    col, m = _setup_scene()
    basalt, mithril, gold, brass, violet = (
        m["M_FF_DarkBasalt"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_Brass"],
        m["MI_FF_AstralVioletGlow"],
    )
    parts = [
        _p("SS_Tray", mp.bm_box((0.0, 0.0, 0.036), (0.35, 0.135, 0.052)), basalt, col, bevel=0.005),
        _p("SS_ClipRim", mp.bm_box((0.0, 0.0, 0.064), (0.36, 0.145, 0.020)), brass, col, bevel=0.003),
    ]
    for k in range(5):
        cx = -0.12 + k * 0.06
        parts.append(_p(f"SS_Body_{k}", mp.bm_cylinder((cx, 0.0, 0.145), 0.021, 0.132, 10, "Z"), mithril, col, 0.0))
        parts.append(_p(f"SS_Collar_{k}", mp.bm_tube_ring((cx, 0.0, 0.205), 0.024, 0.018, 0.014, 10, "Z"), gold, col, 0.0))
        parts.append(_p(f"SS_Tip_{k}", mp.bm_cylinder((cx, 0.0, 0.242), 0.018, 0.068, 6, "Z", radius2=0.003), violet, col, 0.0))
        parts.append(_p(f"SS_FinX_{k}", mp.bm_box((cx, 0.0, 0.115), (0.048, 0.006, 0.045)), gold, col, 0.0, smooth=False))
        parts.append(_p(f"SS_FinY_{k}", mp.bm_box((cx, 0.0, 0.115), (0.006, 0.048, 0.045)), gold, col, 0.0, smooth=False))
    _finalize_item("SM_FF_SeekerShot", parts, col, gold, "T_Icon_SeekerShot", (0.76, -0.80, 0.56), 0.13, cam_lens=54.0)


def build_blasting_iron_bolt() -> None:
    """Pair of heavy forged iron siege quarrels with leather vanes and brass-caged spherical blasting warheads."""
    col, m = _setup_scene()
    iron, copper, brass, leather, ember, brim = (
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Leather"],
        m["MI_FF_RubyBerryGlow"],
        m["M_FF_Brimstone"],
    )
    parts = []
    for k, (oy, yaw) in enumerate(((-0.052, -7.0), (0.052, 7.0))):
        rot = (0.0, 0.0, yaw)
        parts.append(_p(f"BIB_Shaft_{k}", mp.bm_cylinder((0.0, oy, 0.058), 0.016, 0.34, 10, "X"), iron, col, 0.0))
        parts.append(_p(f"BIB_FletchA_{k}", mp.bm_box((-0.14, oy, 0.058), (0.068, 0.046, 0.007), rot), leather, col, 0.0, smooth=False))
        parts.append(_p(f"BIB_FletchB_{k}", mp.bm_box((-0.14, oy, 0.058), (0.068, 0.007, 0.046), rot), leather, col, 0.0, smooth=False))
        # Spherical slotted ember core inside a sturdy brass cage + pointed steel nose
        parts.append(_p(f"BIB_ChargeOrb_{k}", t5_items._bm_sphere((0.14, oy, 0.058), 0.036, 1.12, 1.0, 1.0, subdiv=1), ember, col, 0.0, sharp_deg=180.0))
        parts.append(_p(f"BIB_CageA_{k}", mp.bm_tube_ring((0.14, oy, 0.058), 0.042, 0.035, 0.016, 10, "X"), brass, col, 0.0))
        parts.append(_p(f"BIB_CageB_{k}", mp.bm_tube_ring((0.14, oy, 0.058), 0.042, 0.035, 0.012, 10, "Z"), iron, col, 0.0))
        parts.append(_p(f"BIB_Point_{k}", mp.bm_cylinder((0.198, oy, 0.058), 0.022, 0.052, 6, "X", radius2=0.004), brim, col, 0.0))
    parts.append(_p("BIB_BindStrap", mp.bm_box((0.0, 0.0, 0.058), (0.046, 0.165, 0.056)), copper, col, bevel=0.003))
    _finalize_item("SM_FF_BlastingIronBolt", parts, col, brass, "T_Icon_BlastingIronBolt", (0.68, -0.72, 0.50), 0.06, cam_lens=54.0)


def build_cluster_nobelisk() -> None:
    """5-chamber riveted brass & iron sphere-cluster bomb bound around a clockwork fuse timer + pull ring."""
    col, m = _setup_scene()
    iron, brass, brim, ruby, gold = (
        m["M_FF_WroughtIron"],
        m["M_FF_Brass"],
        m["M_FF_Brimstone"],
        m["MI_FF_RubyBerryGlow"],
        m["M_FF_SunGold"],
    )
    parts = [
        _p("CN_CenterBody", mp.bm_cylinder((0.0, 0.0, 0.115), 0.062, 0.19, 12, "Z"), brass, col, 0.0),
        _p("CN_TopClock", mp.bm_cylinder((0.0, 0.0, 0.228), 0.054, 0.042, 12, "Z"), gold, col, 0.0),
        _p("CN_FuseCore", mp.bm_cylinder((0.0, 0.0, 0.252), 0.036, 0.018, 10, "Z"), ruby, col, 0.0),
        _p("CN_PullRing", mp.bm_tube_ring((0.0, 0.0, 0.292), 0.034, 0.024, 0.010, 12, "Y"), brass, col, 0.0),
        _p("CN_Belt", mp.bm_tube_ring((0.0, 0.0, 0.112), 0.156, 0.130, 0.032, 16, "Z"), gold, col, 0.0),
    ]
    for k in range(5):
        th = 2.0 * math.pi * k / 5.0
        px, py = 0.098 * math.cos(th), 0.098 * math.sin(th)
        parts.append(_p(f"CN_SubOrb_{k}", t5_items._bm_sphere((px, py, 0.105), 0.054, 1.0, 1.0, 1.25, subdiv=1), iron, col, 0.0, sharp_deg=60.0))
        parts.append(_p(f"CN_SubBelt_{k}", mp.bm_tube_ring((px, py, 0.105), 0.058, 0.050, 0.016, 10, "Z"), brim, col, 0.0))
        parts.append(_p(f"CN_Primer_{k}", mp.bm_cylinder((px, py, 0.175), 0.022, 0.014, 8, "Z"), ruby, col, 0.0))
    _finalize_item("SM_FF_ClusterNobelisk", parts, col, brass, "T_Icon_ClusterNobelisk", (0.76, -0.82, 0.58), 0.13, cam_lens=54.0)


# ---------------------------------------------------------------------------
# 7. Arcane Arquebus (Equip_Rifle_C / SK_Rifle_01) — Hand-Aligned + 1P Panini
# ---------------------------------------------------------------------------

def _add_arquebus_box_tex_chain(
    nt: bpy.types.NodeTree,
    img_path: Path,
    scale: float,
    x_pos: float,
    y_pos: float,
) -> bpy.types.Node:
    tex_coord = nt.nodes.get("FF_TexCoord") or nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.name = "FF_TexCoord"
    tex_coord.location = (-1250, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (x_pos - 260, y_pos)
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.colorspace_settings.name = "sRGB"

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (x_pos, y_pos)
    tex.image = img
    tex.projection = "BOX"
    tex.projection_blend = 0.25
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _build_arquebus_zone_material(
    name: str,
    bc_path: Path | None,
    box_scale: float,
    tint_rgba: tuple[float, float, float, float],
    metallic: float,
    rough_range: tuple[float, float],
    bump_strength: float = 0.14,
    bump_scale: float = 140.0,
    emissive: float = 0.0,
    solid_color: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    a_metal = nt.nodes.new("ShaderNodeValue")
    a_metal.name = "FF_BakeMetallic"
    a_metal.outputs[0].default_value = metallic
    a_metal.location = (-200, -520)

    a_emit = nt.nodes.new("ShaderNodeValue")
    a_emit.name = "FF_BakeEmissive"
    a_emit.outputs[0].default_value = emissive
    a_emit.location = (-200, -640)

    if bc_path is not None:
        tex_bc = _add_arquebus_box_tex_chain(nt, bc_path, box_scale, -740, 260)
        vm_tint = nt.nodes.new("ShaderNodeVectorMath")
        vm_tint.operation = "MULTIPLY"
        vm_tint.inputs[1].default_value = tint_rgba[:3]
        vm_tint.location = (-360, 260)
        nt.links.new(tex_bc.outputs["Color"], vm_tint.inputs[0])
        nt.links.new(vm_tint.outputs["Vector"], bsdf.inputs["Base Color"])

        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        rgb2bw.location = (-440, 20)
        nt.links.new(tex_bc.outputs["Color"], rgb2bw.inputs["Color"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-740, -180)
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.6
        tex_coord = nt.nodes.get("FF_TexCoord")
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "FLOAT"
        mix_h.inputs["Factor"].default_value = 0.35
        mix_h.location = (-240, -40)
        nt.links.new(rgb2bw.outputs["Val"], mix_h.inputs["A"])
        nt.links.new(noise.outputs["Fac"], mix_h.inputs["B"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.location = (-30, 60)
        map_r.inputs["From Min"].default_value = 0.15
        map_r.inputs["From Max"].default_value = 0.85
        map_r.inputs["To Min"].default_value = rough_range[0]
        map_r.inputs["To Max"].default_value = rough_range[1]
        nt.links.new(mix_h.outputs["Result"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-30, -180)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0012
        nt.links.new(mix_h.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = solid_color or tint_rgba
        bsdf.inputs["Roughness"].default_value = 0.5 * (rough_range[0] + rough_range[1])

    return mat


def _build_arquebus_bake_zone_materials() -> dict[str, bpy.types.Material]:
    return {
        "M_FF_Mahogany": _build_arquebus_zone_material(
            "ArqZone_Mahogany", ARQUEBUS_PBR_SOURCES["mahogany"], 4.5,
            (0.88, 0.78, 0.74, 1.0), 0.0, (0.44, 0.64), 0.18, 120.0,
        ),
        "M_FF_WarmOak": _build_arquebus_zone_material(
            "ArqZone_Oak", ARQUEBUS_PBR_SOURCES["oak"], 4.5,
            (0.95, 0.88, 0.80, 1.0), 0.0, (0.48, 0.68), 0.16, 120.0,
        ),
        "M_FF_Leather": _build_arquebus_zone_material(
            "ArqZone_Leather", ARQUEBUS_PBR_SOURCES["leather"], 8.0,
            (0.92, 0.82, 0.74, 1.0), 0.0, (0.56, 0.76), 0.22, 200.0,
        ),
        "M_FF_Brass": _build_arquebus_zone_material(
            "ArqZone_Brass", ARQUEBUS_PBR_SOURCES["brass"], 6.0,
            (1.0, 0.94, 0.82, 1.0), 1.0, (0.24, 0.42), 0.10, 180.0,
        ),
        "M_FF_SunGold": _build_arquebus_zone_material(
            "ArqZone_SunGold", ARQUEBUS_PBR_SOURCES["sungold"], 7.0,
            (1.0, 0.94, 0.80, 1.0), 1.0, (0.20, 0.36), 0.08, 180.0,
        ),
        "M_FF_MithrilSteel": _build_arquebus_zone_material(
            "ArqZone_Mithril", ARQUEBUS_PBR_SOURCES["mithril"], 6.0,
            (0.92, 0.96, 1.0, 1.0), 1.0, (0.22, 0.38), 0.10, 180.0,
        ),
        "M_FF_WroughtIron": _build_arquebus_zone_material(
            "ArqZone_Iron", ARQUEBUS_PBR_SOURCES["iron"], 5.5,
            (0.84, 0.86, 0.90, 1.0), 1.0, (0.40, 0.62), 0.16, 160.0,
        ),
        "MI_FF_ArcaneCyanGlow": _build_arquebus_zone_material(
            "ArqZone_Cyan", None, 1.0,
            (0.14, 0.84, 1.0, 1.0), 0.0, (0.18, 0.28), 0.0, 100.0,
            emissive=1.0, solid_color=(0.14, 0.84, 1.0, 1.0),
        ),
        "M_FF_PortVoid": _build_arquebus_zone_material(
            "ArqZone_Void", None, 1.0,
            (0.015, 0.015, 0.018, 1.0), 0.0, (0.90, 0.96), 0.0, 100.0,
            emissive=0.0, solid_color=(0.015, 0.015, 0.018, 1.0),
        ),
    }


def _make_arq_bake_image(name: str, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.new(name, width=ARQUEBUS_BAKE_RES, height=ARQUEBUS_BAKE_RES, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    return img


def _set_arq_bake_targets(zone_mats: dict[str, bpy.types.Material], img: bpy.types.Image) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        node = nt.nodes.get("FF_BakeImageTarget")
        if node is None:
            node = nt.nodes.new("ShaderNodeTexImage")
            node.name = "FF_BakeImageTarget"
            node.location = (520, -320)
        node.image = img
        for n in nt.nodes:
            n.select = False
        node.select = True
        nt.nodes.active = node


def _wire_arq_scalar_to_emit(zone_mats: dict[str, bpy.types.Material], val_node_name: str) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        emit = nt.nodes.get("FF_BakeEmitShader") or nt.nodes.new("ShaderNodeEmission")
        emit.name = "FF_BakeEmitShader"
        emit.location = (220, -480)
        val = nt.nodes.get(val_node_name)
        for lk in list(emit.inputs["Color"].links):
            nt.links.remove(lk)
        emit.inputs["Color"].default_value = (val.outputs[0].default_value,) * 3 + (1.0,)
        emit.inputs["Strength"].default_value = 1.0
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _restore_arq_bsdf_surface(zone_mats: dict[str, bpy.types.Material]) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _arq_img_to_u8(img: bpy.types.Image) -> np.ndarray:
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((ARQUEBUS_BAKE_RES, ARQUEBUS_BAKE_RES, 4))
    return np.clip(arr[::-1, :, :] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


def _bake_arcane_arquebus_textures(
    hero_obj: bpy.types.Object,
    zone_mats: dict[str, bpy.types.Material],
) -> dict[str, Path]:
    TEX_ARQUEBUS_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.margin = ARQUEBUS_BAKE_MARGIN
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    prev_hide = {o: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = o != hero_obj

    bpy.ops.object.select_all(action="DESELECT")
    hero_obj.select_set(True)
    bpy.context.view_layer.objects.active = hero_obj
    hero_obj.data.uv_layers.active_index = 0
    hero_obj.data.uv_layers[0].active_render = True

    try:
        for mat in zone_mats.values():
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Metallic"].default_value = 0.0
        img_bc = _make_arq_bake_image("Arq_Bake_BC", "sRGB")
        _set_arq_bake_targets(zone_mats, img_bc)
        scene.cycles.samples = 16
        scene.render.bake.use_pass_direct = False
        scene.render.bake.use_pass_indirect = False
        scene.render.bake.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        for mat in zone_mats.values():
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Metallic"].default_value = mat.node_tree.nodes["FF_BakeMetallic"].outputs[0].default_value
        bc_arr = _arq_img_to_u8(img_bc)
        bc_rgb = bc_arr[..., :3].copy()
        bc_rgb[bc_arr[..., 3] < 128] = (46, 30, 22)
        bc_path = TEX_ARQUEBUS_DIR / "T_FF_ArcaneArquebus_BC.png"
        Image.fromarray(bc_rgb, mode="RGB").save(bc_path)

        img_n = _make_arq_bake_image("Arq_Bake_N", "Non-Color")
        _set_arq_bake_targets(zone_mats, img_n)
        scene.cycles.samples = 8
        scene.render.bake.normal_space = "TANGENT"
        scene.render.bake.normal_r = "POS_X"
        scene.render.bake.normal_g = "NEG_Y"
        scene.render.bake.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        n_arr = _arq_img_to_u8(img_n)
        n_rgb = n_arr[..., :3].copy()
        n_rgb[n_arr[..., 3] < 128] = (128, 128, 255)
        n_path = TEX_ARQUEBUS_DIR / "T_FF_ArcaneArquebus_N.png"
        Image.fromarray(n_rgb, mode="RGB").save(n_path)

        img_ao = _make_arq_bake_image("Arq_Bake_AO", "Non-Color")
        _set_arq_bake_targets(zone_mats, img_ao)
        scene.cycles.samples = 64
        bpy.ops.object.bake(type="AO")
        ao_arr = _arq_img_to_u8(img_ao)
        ao_r = ao_arr[..., 0].astype(np.float32) / 255.0
        ao_r = np.clip(82.0 + (255.0 - 82.0) * ao_r + 0.5, 82.0, 255.0).astype(np.uint8)
        ao_r[ao_arr[..., 3] < 128] = 255
        zero_u8 = np.zeros_like(ao_r)
        ao_path = TEX_ARQUEBUS_DIR / "T_FF_ArcaneArquebus_AOMasks.png"
        Image.fromarray(np.dstack([ao_r, zero_u8, zero_u8]), mode="RGB").save(ao_path)

        img_rough = _make_arq_bake_image("Arq_Bake_Rough", "Non-Color")
        _set_arq_bake_targets(zone_mats, img_rough)
        scene.cycles.samples = 8
        bpy.ops.object.bake(type="ROUGHNESS")
        rough_arr = _arq_img_to_u8(img_rough)
        rough_g = np.clip(rough_arr[..., 0], 56, 224).astype(np.uint8)
        rough_g[rough_arr[..., 3] < 128] = 140

        _wire_arq_scalar_to_emit(zone_mats, "FF_BakeMetallic")
        img_metal = _make_arq_bake_image("Arq_Bake_Metal", "Non-Color")
        _set_arq_bake_targets(zone_mats, img_metal)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        metal_arr = _arq_img_to_u8(img_metal)
        metal_r = metal_arr[..., 0].copy()
        metal_r[metal_arr[..., 3] < 128] = 0

        _wire_arq_scalar_to_emit(zone_mats, "FF_BakeEmissive")
        img_em = _make_arq_bake_image("Arq_Bake_Emit", "Non-Color")
        _set_arq_bake_targets(zone_mats, img_em)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        em_arr = _arq_img_to_u8(img_em)
        em_b = np.where((em_arr[..., 3] >= 128) & (em_arr[..., 0] >= 128), np.uint8(255), np.uint8(0))
        _restore_arq_bsdf_surface(zone_mats)

        refl_path = TEX_ARQUEBUS_DIR / "T_FF_ArcaneArquebus_Refl.png"
        Image.fromarray(np.dstack([metal_r, rough_g, em_b]), mode="RGB").save(refl_path)
    finally:
        for o, was_hidden in prev_hide.items():
            o.hide_render = was_hidden

    print(f"[OK] Baked {ARQUEBUS_BAKE_RES}x{ARQUEBUS_BAKE_RES} ArcaneArquebus textures into {TEX_ARQUEBUS_DIR}", flush=True)
    return {"bc": bc_path, "n": n_path, "aomasks": ao_path, "refl": refl_path}


def _build_arquebus_baked_preview_material(tex_paths: dict[str, Path]) -> bpy.types.Material:
    mat = bpy.data.materials.get("M_FF_ArcaneArquebus_1P") or bpy.data.materials.new("M_FF_ArcaneArquebus_1P")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-860, 0)

    def _load(p: Path, cs: str) -> bpy.types.Image:
        im = bpy.data.images.load(str(p), check_existing=False)
        im.colorspace_settings.name = cs
        return im

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 300)
    tex_bc.image = _load(tex_paths["bc"], "sRGB")
    nt.links.new(tex_coord.outputs["UV"], tex_bc.inputs["Vector"])

    tex_ao = nt.nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-560, 40)
    tex_ao.image = _load(tex_paths["aomasks"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_ao.inputs["Vector"])
    sep_ao = nt.nodes.new("ShaderNodeSeparateColor")
    sep_ao.location = (-280, 40)
    nt.links.new(tex_ao.outputs["Color"], sep_ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.80
    mix_ao.location = (40, 240)
    nt.links.new(tex_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(sep_ao.outputs["Red"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    tex_refl = nt.nodes.new("ShaderNodeTexImage")
    tex_refl.location = (-560, -220)
    tex_refl.image = _load(tex_paths["refl"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_refl.inputs["Vector"])
    sep_refl = nt.nodes.new("ShaderNodeSeparateColor")
    sep_refl.location = (-280, -220)
    nt.links.new(tex_refl.outputs["Color"], sep_refl.inputs["Color"])
    nt.links.new(sep_refl.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_refl.outputs["Green"], bsdf.inputs["Roughness"])

    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.14, 0.82, 1.0, 1.0)
    if "Emission Strength" in bsdf.inputs:
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = 4.0
        em_mul.location = (40, -140)
        nt.links.new(sep_refl.outputs["Blue"], em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.location = (-560, -480)
    tex_n.image = _load(tex_paths["n"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_n.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -480)
    nt.links.new(tex_n.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-120, -500)
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -480)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (180, -340)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _assemble_arcane_arquebus(col: bpy.types.Collection, m: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """
    Hand-Aligned Alchemical Wheel-Lock Arquebus in SK_Rifle_01 local coordinates:
      - Origin = handle bone (0,0,0), -Y = muzzle (-0.69), +Y = buttstock (+0.289).
      - Pistol grip angled ~38 deg backward through (0,+0.012,-0.004)->(0,+0.084,-0.094), open thumb web above.
      - Under-barrel foregrip swell & continuous leather/mahogany rail at Z=-0.093..-0.059 (Y=-0.16..-0.665).
    """
    mahog = m["M_FF_Mahogany"]
    oak = m["M_FF_WarmOak"]
    leather = m.get("M_FF_Leather", mahog)
    brass = m["M_FF_Brass"]
    iron = m["M_FF_WroughtIron"]
    mithril = m["M_FF_MithrilSteel"]
    gold = m["M_FF_SunGold"]
    cyan = m["MI_FF_ArcaneCyanGlow"]
    void = m["M_FF_PortVoid"]

    parts = [
        # Right-hand Pistol Grip matching SK_Rifle_01 handle trajectory & pommel cap (clear thumb web above Z=0!)
        _p("AA_Grip", mp.bm_beam((0.0, -0.004, 0.018), (0.0, 0.084, -0.094), 0.034, 0.042), mahog, col, bevel=0.004),
        _p("AA_GripLeather", mp.bm_beam((0.0, 0.022, -0.016), (0.0, 0.072, -0.079), 0.037, 0.045), leather, col, bevel=0.003),
        _p("AA_GripCap", mp.bm_box((0.0, 0.086, -0.095), (0.038, 0.046, 0.016), (-38.0, 0.0, 0.0)), brass, col, 0.002),
        # Lower trigger housing & brass tang anchoring trigger bow + grip into receiver (zero floating gaps)
        _p("AA_LowerReceiver", mp.bm_box((0.0, -0.068, 0.022), (0.046, 0.180, 0.042)), iron, col, bevel=0.004),
        _p("AA_TrigTang", mp.bm_box((0.0, -0.038, 0.004), (0.022, 0.110, 0.016)), brass, col, bevel=0.002),
        # Trigger Bow & Curved Golden Trigger aligned to bone trigger=(0,-0.0423,+0.0133)
        _p("AA_TrigGuard", mp.bm_tube_ring((0.0, -0.042, -0.024), 0.035, 0.026, 0.014, 12, "X"), brass, col, 0.0),
        _p("AA_Trigger", mp.bm_box((0.0, -0.042, -0.016), (0.008, 0.011, 0.040), (-18.0, 0.0, 0.0)), gold, col, 0.0, smooth=False),
        # High arched stock neck clearing right thumb-web -> continuous contoured shoulder buttstock
        _p("AA_StockNeck", mp.bm_beam((0.0, -0.005, 0.048), (0.0, 0.275, 0.034), 0.038, 0.034), mahog, col, bevel=0.003),
        _p("AA_WristCollar", mp.bm_box((0.0, 0.140, 0.036), (0.042, 0.022, 0.042), (-6.0, 0.0, 0.0)), brass, col, 0.002),
        _p("AA_ButtBody", mp.bm_box((0.0, 0.214, -0.018), (0.042, 0.132, 0.134), (-6.0, 0.0, 0.0)), mahog, col, bevel=0.004),
        _p("AA_GripHeelStrut", mp.bm_beam((0.0, 0.080, -0.088), (0.0, 0.272, -0.082), 0.026, 0.020), brass, col, bevel=0.002),
        _p("AA_ButtPlate", mp.bm_box((0.0, 0.280, -0.020), (0.046, 0.018, 0.150), (-2.0, 0.0, 0.0)), brass, col, 0.002),
        # Left-hand Foregrip Swell + Stitched Leather Wrap + Continuous Under-Barrel Rail (Z=-0.093..-0.059)
        _p("AA_ForegripSwell", mp.bm_box((0.0, -0.238, -0.026), (0.044, 0.185, 0.130)), mahog, col, bevel=0.004),
        _p("AA_ForegripLeather", mp.bm_box((0.0, -0.250, -0.052), (0.048, 0.120, 0.076)), leather, col, bevel=0.003),
        _p("AA_UnderRail", mp.bm_beam((0.0, -0.155, -0.076), (0.0, -0.665, -0.076), 0.040, 0.034), mahog, col, bevel=0.003),
        _p("AA_UnderRailLeather", mp.bm_beam((0.0, -0.390, -0.076), (0.0, -0.585, -0.076), 0.044, 0.038), leather, col, bevel=0.003),
        _p("AA_MidCradle", mp.bm_box((0.0, -0.425, -0.018), (0.036, 0.028, 0.130)), brass, col, bevel=0.002),
        _p("AA_FrontCradle", mp.bm_box((0.0, -0.655, -0.002), (0.042, 0.032, 0.172)), iron, col, bevel=0.003),
        _p("AA_FrontRailCap", mp.bm_box((0.0, -0.660, -0.076), (0.046, 0.040, 0.042)), brass, col, bevel=0.002),
        # Upper Oak Forestock Bed & Brass Ramrod
        _p("AA_Forestock", mp.bm_box((0.0, -0.335, 0.038), (0.044, 0.370, 0.042)), oak, col, bevel=0.004),
        _p("AA_Ramrod", mp.bm_cylinder((0.0, -0.435, 0.014), 0.009, 0.45, 8, "Y"), brass, col, 0.0),
        # Chamfered Wheel-Lock Receiver, Lockplate, Serpentine Striker & Aperture Sight
        _p("AA_Receiver", mp.bm_box((0.0, -0.085, 0.062), (0.054, 0.19, 0.068)), iron, col, bevel=0.005),
        _p("AA_LockPlate", mp.bm_box((0.030, -0.075, 0.062), (0.012, 0.145, 0.048)), brass, col, 0.0, smooth=False),
        _p("AA_LockWheel", mp.bm_spur_gear((0.037, -0.078, 0.062), 0.030, 0.022, 0.008, 0.010, 8, "X"), gold, col, 0.0),
        _p("AA_Hammer", mp.bm_beam((0.034, -0.035, 0.062), (0.034, -0.062, 0.104), 0.012, 0.014), brass, col, 0.0, smooth=False),
        _p("AA_HammerShard", mp.bm_cylinder((0.034, -0.066, 0.106), 0.010, 0.020, 6, "Y"), cyan, col, 0.0),
        _p("AA_RearSight", mp.bm_tube_ring((0.0, -0.045, 0.114), 0.020, 0.013, 0.022, 10, "Y"), brass, col, 0.0),
        # Recessed 6-Chamber Fluted Rotary Brass Drum Cradle (aligned on receiver bore line!)
        _p("AA_DrumCradle", mp.bm_box((0.0, -0.220, 0.062), (0.064, 0.095, 0.072)), iron, col, 0.0, smooth=False),
        _p("AA_DrumCore", mp.bm_cylinder((0.0, -0.220, 0.052), 0.030, 0.072, 10, "Y"), cyan, col, 0.0),
        _p("AA_DrumCap", mp.bm_tube_ring((0.0, -0.220, 0.052), 0.046, 0.030, 0.068, 12, "Y"), brass, col, 0.0),
        # Octagonal Tapered Wrought-Iron Barrel extending to Y=-0.68 + Flared Trumpet Muzzle Bell & Bore
        _p("AA_Barrel", mp.bm_cylinder((0.0, -0.445, 0.080), 0.023, 0.43, 8, "Y", radius2=0.019), iron, col, 0.0),
        _p("AA_UpperRib", mp.bm_box((0.0, -0.440, 0.102), (0.016, 0.41, 0.012)), mithril, col, 0.0, smooth=False),
        _p("AA_ForeSight", mp.bm_box((0.0, -0.605, 0.114), (0.008, 0.018, 0.018)), gold, col, 0.0, smooth=False),
        _p("AA_MuzzleBell", mp.bm_cylinder((0.0, -0.662, 0.080), 0.038, 0.070, 12, "Y", radius2=0.024), brass, col, 0.0),
        _p("AA_MuzzleBore", mp.bm_cylinder((0.0, -0.696, 0.080), 0.020, 0.006, 10, "Y"), void, col, 0.0),
    ]
    for by in (-0.285, -0.425, -0.555):
        parts.append(_p(f"AA_Band_{by:.2f}", mp.bm_tube_ring((0.0, by, 0.076), 0.030, 0.020, 0.022, 10, "Y"), gold, col, 0.0))
    for ry in (-0.185, -0.355, -0.590):
        parts.append(_p(f"AA_RailBand_{ry:.2f}", mp.bm_box((0.0, ry, -0.076), (0.046, 0.016, 0.040)), gold, col, 0.0015))
    return parts


def build_arcane_arquebus() -> None:
    # 1. Held Mesh (Origin = handle(0,0,0), NEVER grounded! Cycles-baked single-slot M_FF_ArcaneArquebus_1P)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    zone_mats = _build_arquebus_bake_zone_materials()
    hparts = _assemble_arcane_arquebus(col, zone_mats)
    _check_budget("SM_FF_ArcaneArquebus", hparts, 4400)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in hparts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = hparts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = "SM_FF_ArcaneArquebus"
    hero.data.name = "SM_FF_ArcaneArquebus"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"

    bpy.ops.object.mode_set(mode="EDIT")
    hero.data.uv_layers.active_index = 0
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.012, scale_to_bounds=True)
    hero.data.uv_layers.active_index = 1
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0
    hero.data.uv_layers[0].active_render = True

    mp.apply_weighted_normals(hero)
    tex_paths = _bake_arcane_arquebus_textures(hero, zone_mats)

    preview_mat = _build_arquebus_baked_preview_material(tex_paths)
    hero.data.materials.clear()
    hero.data.materials.append(preview_mat)
    for poly in hero.data.polygons:
        poly.material_index = 0

    tris_h = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    degen_h = sum(1 for p in hero.data.polygons if p.area <= 1e-8)
    print(f"[SM_FF_ArcaneArquebus] final tris={tris_h}, mats={len(hero.data.materials)}, degens={degen_h}", flush=True)
    if tris_h > 4400 or len(hero.data.materials) != 1 or degen_h != 0:
        raise RuntimeError(f"SM_FF_ArcaneArquebus invalid budget/slots/degens: tris={tris_h}, mats={len(hero.data.materials)}, degen={degen_h}")

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    cam_loc = Vector((0.88, -0.50, 0.36))
    target = Vector((0.0, -0.22, 0.02))
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 45.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((1.2, -1.0, 1.4)), 150.0, 1.0),
        ("Studio_Fill_Light", Vector((-1.2, -0.6, 0.8)), 75.0, 1.4),
        ("Studio_Rim_Light", Vector((-0.6, 1.0, 1.2)), 110.0, 1.0),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    blend_held = BLEND_DIR / "SM_FF_ArcaneArquebus.blend"
    fbx_held = EQUIP_EXPORT_DIR / "SM_FF_ArcaneArquebus.fbx"
    blend_held.parent.mkdir(parents=True, exist_ok=True)
    fbx_held.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_held))
    toolkit.cmd_validate_export(blend_held, fbx_held)
    mp.render_qa_sheet(blend_held, QA_DIR / "QA_SM_FF_ArcaneArquebus_Held.png", cam_loc, target, cam_lens=45.0)

    # 2. Grounded Conveyor/Icon Mesh (multi-slot M_FF_* materials + normalized square icons)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_i = toolkit._get_or_create_collection("Export_Model")
    mi = sc.ensure_shop_materials()
    iparts = _assemble_arcane_arquebus(col_i, mi)
    rot_m = Euler([0.0, math.radians(-10.0), math.radians(-58.0)], "XYZ").to_matrix().to_4x4()
    for o in iparts:
        o.matrix_world = rot_m @ o.matrix_world
    _finalize_item("SM_FF_ArcaneArquebus_Item", iparts, col_i, mi["M_FF_Brass"], "T_Icon_ArcaneArquebus", (1.12, -1.00, 0.62), 0.11, cam_lens=52.0)


# ---------------------------------------------------------------------------
# 8. Priority Cut-Off Dial (Build_PriorityPowerSwitch_C / SM_SmartPowerSwitch_01)
# ---------------------------------------------------------------------------

def build_priority_cutoff_dial() -> None:
    """
    Stepped Bronze Astrolabe Relay Crown replacing BeepBoopPanel_GEN_VARIABLE
    (SM_SmartPowerSwitch_01 at loc=(0,0,0)), arching cleanly above Z=2.12m clearing Handle & Status Light.
    """
    col, m = _setup_scene()
    iron = m["M_FF_WroughtIron"]

    def _dial_parts(c: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
        b, g, ir, cy, vi, gl, co, bs = (
            mats["M_FF_Brass"],
            mats["M_FF_SunGold"],
            mats["M_FF_WroughtIron"],
            mats["MI_FF_ArcaneCyanGlow"],
            mats["MI_FF_AstralVioletGlow"],
            mats["MI_FF_PneumaticTube_Glass"],
            mats["M_FF_Copper"],
            mats["M_FF_DarkBasalt"],
        )
        out = [
            # Arched scrolled iron bracket legs clearing Z=2.12 center
            _p("PCD_SidePillarL", mp.bm_box((-0.42, 0.0, 2.02), (0.14, 0.42, 0.56)), ir, c, bevel=0.008),
            _p("PCD_SidePillarR", mp.bm_box((+0.42, 0.0, 2.02), (0.14, 0.42, 0.56)), ir, c, bevel=0.008),
            _p("PCD_BaseBeam", mp.bm_box((0.0, 0.0, 2.24), (1.06, 0.46, 0.16)), bs, c, bevel=0.010),
            # Stepped Astrolabe Clockwork Dial Cabinet
            _p("PCD_Cabinet", mp.bm_frustum(2.30, 2.74, 0.52, 0.25, 0.44, 0.22, cx=0.0, cy=0.0), b, c, bevel=0.012),
            # Recessed Clockwork Dial Front & Rear (machined brass bezel + bronze cabinet contrast)
            _p("PCD_DialBezel", mp.bm_tube_ring((0.0, -0.24, 2.52), 0.22, 0.15, 0.06, 16, "Y"), b, c, 0.0),
            _p("PCD_DialFace", mp.bm_cylinder((0.0, -0.23, 2.52), 0.16, 0.03, 14, "Y"), cy, c, 0.0),
            _p("PCD_DialNeedle", mp.bm_box((0.0, -0.26, 2.52), (0.14, 0.02, 0.02), (0.0, 38.0, 0.0)), g, c, 0.0, smooth=False),
            _p("PCD_RearRune", mp.bm_cylinder((0.0, +0.23, 2.52), 0.14, 0.04, 12, "Y"), vi, c, 0.0),
            # Top Crown Bell Dome + Finial
            _p("PCD_BellPedestal", mp.bm_cylinder((0.0, 0.0, 2.82), 0.20, 0.12, 12, "Z"), ir, c, 0.0),
            _p("PCD_AlarmBell", mp.bm_cylinder((0.0, 0.0, 2.94), 0.24, 0.16, 14, "Z", radius2=0.10), b, c, 0.0),
            _p("PCD_AlarmFinial", mp.bm_cylinder((0.0, 0.0, 3.04), 0.04, 0.08, 8, "Z", radius2=0.015), g, c, 0.0),
        ]
        # Twin vertical caged glass relay tubes flanking the cabinet + curved copper jumpers
        for sx in (-0.54, 0.54):
            out.append(_p(f"PCD_TubeCapB_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.26), 0.065, 0.06, 10, "Z"), b, c, 0.0))
            out.append(_p(f"PCD_TubeCapT_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.66), 0.065, 0.06, 10, "Z"), b, c, 0.0))
            out.append(_p(f"PCD_TubeGlass_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.46), 0.052, 0.34, 10, "Z"), gl, c, 0.0))
            out.append(_p(f"PCD_TubeCore_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.46), 0.028, 0.32, 8, "Z"), vi, c, 0.0))
            j_pts = mp.sample_cubic_bezier((sx, 0.0, 2.68), (sx, 0.0, 2.82), (sx * 0.65, 0.0, 2.82), (sx * 0.55, 0.0, 2.72), steps=4)
            out.append(_p(f"PCD_Jumper_{sx:.2f}", mp.bm_curved_pipe(j_pts, 0.022, segs=8), co, c, 0.0))
        return out

    dparts = _dial_parts(col, m)
    _check_budget("SM_FF_PriorityCutOffDial", dparts, 2800)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_PriorityCutOffDial",
        parts=dparts,
        ucx_boxes=[("UCX_SM_FF_PriorityCutOffDial_01", (0.0, 0.0, 2.52), (1.16, 0.52, 0.64))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((2.2, -2.5, 2.6)),
        target=Vector((0.0, 0.0, 2.40)),
        lights=[
            ("Studio_Key_Light", Vector((3.5, -4.0, 5.0)), 650.0, 2.5),
            ("Studio_Fill_Light", Vector((-3.5, -2.5, 3.0)), 320.0, 3.5),
            ("Studio_Rim_Light", Vector((-2.0, 3.5, 4.5)), 480.0, 2.5),
        ],
        blend_out=BLEND_DIR / "SM_FF_PriorityCutOffDial.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_PriorityCutOffDial.fbx",
        texels_per_meter=0.9,
        qa_out=QA_DIR / "QA_SM_FF_PriorityCutOffDial.png",
    )

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_c = toolkit._get_or_create_collection("Export_Model")
    mc = sc.ensure_shop_materials()
    ped_blend = REPO_ROOT / "assets" / "blender" / "mam" / "meshes" / "SM_FF_ConduitCutOffPedestal.blend"
    hdl_blend = REPO_ROOT / "assets" / "blender" / "mam" / "meshes" / "SM_FF_ConduitCutOffHandle.blend"
    for bpath, offset in ((ped_blend, (0.0, 0.0, -0.05)), (hdl_blend, (0.0, -0.472, 1.512))):
        with bpy.data.libraries.load(str(bpath), link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if not n.startswith("UCX_") and not n.startswith("SOCKET_") and bpy.data.objects.get(n) is None]
        for o in data_to.objects:
            if o is not None and o.type == "MESH" and not o.name.startswith("UCX_"):
                toolkit._link_exclusively(o, col_c)
                o.location = (o.location.x + offset[0], o.location.y + offset[1], o.location.z + offset[2])
    _dial_parts(col_c, mc)

    cam_loc = Vector((4.6, -5.2, 3.8))
    target = Vector((0.0, 0.0, 1.65))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 45.0
        toolkit._point_at(cam, target)
    comp_lights = [
        ("Studio_Key_Light", Vector((5.5, -6.5, 6.5)), 1400.0, 3.5),
        ("Studio_Fill_Light", Vector((-5.5, -4.0, 4.0)), 650.0, 4.5),
        ("Studio_Rim_Light", Vector((-3.0, 6.0, 6.0)), 950.0, 3.5),
    ]
    for lname, loc, energy, lsize in comp_lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_PriorityCutOffLever.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_PriorityCutOffLever_256.png", ICON_DIR / "T_Icon_PriorityCutOffLever_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_PriorityCutOffLever.png", cam_loc, target, cam_lens=45.0)


# ---------------------------------------------------------------------------
# 9. Geothermal Vent Tap (Build_GeneratorGeoThermal_C / SM_GeneratorGeoThermal_01)
# ---------------------------------------------------------------------------

def build_geothermal_vent_tap() -> None:
    """
    Monumental 4-Arch Masonry Buttress Citadel & Arcane Geothermal Condenser Spire (Build_GeneratorGeoThermal_C).
    Identity Proxy -> Blender=(ax/100, -ay/100, az/100).
      - Geyser vent center: X=+1.85, Y=0.0
      - Power:     (-2.70, -4.85, 10.40)
      - Indicator: (-6.508, 0.0, 11.795)
      - Foot_01..Foot_04
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, ember, cyan, glass, patina, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["M_FF_EmberGlow"],
        m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_PneumaticTube_Glass"],
        m["M_FF_PatinaCopper"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []
    vx, vy = 1.85, 0.0

    # 1. Monumental 4-Corner Masonry Buttress Citadel Base (over Foot_01..04) w/ Romanesque Arches + Capture Bell
    foot_xy = [(-1.65, -4.40), (5.35, -4.40), (5.35, 4.40), (-1.65, 4.40)]
    for i, (fx, fy) in enumerate(foot_xy):
        parts.append(_p(f"GVT_FootPlinth_{i}", mp.bm_frustum(0.0, 1.80, 1.65, 1.65, 1.38, 1.38, cx=fx, cy=fy), basalt, col, bevel=0.025))
        parts.append(_p(f"GVT_PierLower_{i}", mp.bm_box((fx, fy, 4.25), (1.75, 1.75, 5.10)), stone, col, bevel=0.025))
        parts.append(_p(f"GVT_PierButtress_{i}", mp.bm_beam((fx, fy, 1.80), (vx + (fx - vx) * 0.56, fy * 0.56, 8.85), 0.92, 0.92), stone, col, bevel=0.015))
        parts.append(_p(f"GVT_PierCollar_{i}", mp.bm_box((fx, fy, 6.75), (1.92, 1.92, 0.42)), basalt, col, bevel=0.015))
    # Romanesque Masonry Arches spanning all 4 faces around the geyser mouth
    for a_tag, c_pos, w_arch, ax_a in (
        ("S", (vx, -4.40, 4.40), 4.80, "-Y"),
        ("N", (vx, +4.40, 4.40), 4.80, "+Y"),
        ("W", (-1.65, 0.0, 4.40), 6.60, "-X"),
        ("E", (5.35, 0.0, 4.40), 6.60, "+X"),
    ):
        parts.append(_p(f"GVT_Arch_{a_tag}", mp.bm_arched_alcove_frame(c_pos, w_arch, 4.60, 0.95, 0.48, facing_axis=ax_a, segs=8), stone, col, 0.0))

    # Ribbed Copper Capture Bell + Ember Geothermal Vent Throat at (1.85, 0.0)
    parts.append(_p("GVT_CaptureBell", mp.bm_cylinder((vx, vy, 5.15), 3.35, 3.65, 16, "Z", radius2=2.05), copper, col, 0.0))
    parts.append(_p("GVT_BellRim", mp.bm_tube_ring((vx, vy, 3.35), 3.52, 2.85, 0.42, 16, "Z"), brass, col, 0.0))
    parts.append(_p("GVT_VentGlow", mp.bm_cylinder((vx, vy, 3.45), 2.55, 0.25, 14, "Z"), ember, col, 0.0))

    # 2. Octagonal Railed Turbine Gallery (Z=7.8m) + 4 Curved Copper Steam Risers + Twin Brass Governor Flywheels
    parts.append(_p("GVT_GalleryBase", mp.bm_frustum(7.05, 8.20, 4.85, 4.85, 5.15, 5.15, cx=vx, cy=vy), basalt, col, 0.025))
    parts.append(_p("GVT_GalleryDeck", mp.bm_frustum(8.20, 8.48, 5.25, 5.25, 5.25, 5.25, cx=vx, cy=vy), mahog, col, 0.02))
    # Octagonal gallery handrails with exact 4.08m catwalk boarding gates on all 4 cardinal sides (+X, -X, +Y, -Y)
    gh, gch, gg = 5.05, 5.05 * 0.24, 2.04
    gvt_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    for ctag, cpts in (
        ("SW", [(vx - gg, vy - gh, 8.48), (vx - gh + gch, vy - gh, 8.48), (vx - gh, vy - gh + gch, 8.48), (vx - gh, vy - gg, 8.48)]),
        ("NW", [(vx - gh, vy + gg, 8.48), (vx - gh, vy + gh - gch, 8.48), (vx - gh + gch, vy + gh, 8.48), (vx - gg, vy + gh, 8.48)]),
        ("SE", [(vx + gg, vy - gh, 8.48), (vx + gh - gch, vy - gh, 8.48), (vx + gh, vy - gh + gch, 8.48), (vx + gh, vy - gg, 8.48)]),
        ("NE", [(vx + gh, vy + gg, 8.48), (vx + gh, vy + gh - gch, 8.48), (vx + gh - gch, vy + gh, 8.48), (vx + gg, vy + gh, 8.48)]),
    ):
        mp.add_catwalk_railing(
            parts, f"GVT_GalleryRail_{ctag}", cpts, iron, col, height=0.98, closed=False,
            ucx_out=gvt_ucx_bmeshes, ucx_mesh_name="SM_FF_GeothermalVentTap",
        )
    t5_mach._add_ladder_run(parts, "GVT_AccessLadder", (5.65, -4.40, 1.75), 6.80, "+X", iron, col)

    # 4 Swept Copper Steam Risers feeding Turbine Drum
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        cx, cy = math.cos(th), math.sin(th)
        r_pts = mp.sample_cubic_bezier(
            (vx + cx * 2.15, vy + cy * 2.15, 6.40),
            (vx + cx * 3.85, vy + cy * 3.85, 7.60),
            (vx + cx * 3.65, vy + cy * 3.65, 10.60),
            (vx + cx * 2.45, vy + cy * 2.45, 11.40),
            steps=5,
        )
        parts.append(_p(f"GVT_SteamRiser_{k}", mp.bm_curved_pipe(r_pts, 0.32, segs=10, collar_indices=[0, 5]), copper, col, 0.0))

    # Central Ribbed Turbine Drum, Helical Condenser Coil & Twin Spoked Governor Flywheels
    parts.append(_p("GVT_TurbineDrum", mp.bm_cylinder((vx, vy, 12.60), 2.75, 7.80, 18, "Z", radius2=2.05), patina, col, 0.0))
    parts.append(_p("GVT_CondenserCoil", mp.bm_coil_spring((vx, vy, 12.90), 3.00, 0.22, 6.20, turns=3.0, steps_per_turn=12, wire_sides=6, axis="Z"), brass, col, 0.0))
    for hz in (10.4, 13.4, 16.4):
        parts.append(_p(f"GVT_TurbineHoop_{hz:.1f}", mp.bm_tube_ring((vx, vy, hz), 2.95, 2.20, 0.28, 16, "Z"), iron, col, 0.0))
    # Twin Flywheel Axle Collar (moving governor flywheels split to SM_FF_GeothermalVentTap_Flywheels!)
    parts.append(_p("GVT_FlywheelBoss", mp.bm_cylinder((vx, vy, 11.60), 0.44, 6.20, 12, "Y"), iron, col, 0.0))
    mp.add_handwheel_valve(parts, "GVT_SteamValve", (vx + 2.85, vy, 9.65), "+X", 0.38, brass, iron, col)

    # 3. Fluted Arcane Spire, Lightning Rings & 6-Mullioned Arcane Lantern Chamber (Z=16.6..32.5m)
    parts.append(_p("GVT_SpireShaft", mp.bm_cylinder((vx, vy, 23.20), 1.85, 13.40, 16, "Z", radius2=1.08), iron, col, 0.0))
    for r_z, r_rad in ((19.2, 2.25), (22.4, 1.98), (29.2, 1.72)):
        parts.append(_p(f"GVT_LightningRing_{r_z:.0f}", mp.bm_tube_ring((vx, vy, r_z), r_rad, r_rad - 0.16, 0.22, 16, "Z"), brass, col, 0.0))
    # 6-Mullioned Glowing Arcane Lantern Chamber (glass + slender cyan core + 6 iron mullions!)
    parts.append(_p("GVT_LanternBase", mp.bm_tube_ring((vx, vy, 25.00), 1.72, 1.15, 0.32, 14, "Z"), brass, col, 0.0))
    parts.append(_p("GVT_LanternTop", mp.bm_tube_ring((vx, vy, 27.60), 1.72, 1.15, 0.32, 14, "Z"), brass, col, 0.0))
    parts.append(_p("GVT_LanternGlass", mp.bm_tube_ring((vx, vy, 26.30), 1.56, 1.44, 2.40, 14, "Z"), glass, col, 0.0))
    parts.append(_p("GVT_LanternCore", mp.bm_cylinder((vx, vy, 26.30), 0.92, 2.30, 12, "Z"), cyan, col, 0.0))
    for k in range(6):
        th = math.radians(k * 60.0)
        mx, my = vx + 1.62 * math.cos(th), vy + 1.62 * math.sin(th)
        parts.append(_p(f"GVT_LanternBar_{k}", mp.bm_box((mx, my, 26.30), (0.14, 0.14, 2.65), (0.0, 0.0, k * 60.0)), iron, col, 0.0, smooth=False))
    parts.append(_p("GVT_SpireCrown", mp.bm_cylinder((vx, vy, 30.80), 1.38, 2.15, 14, "Z", radius2=0.40), gold, col, 0.0))
    parts.append(_p("GVT_SpireNeedle", mp.bm_cylinder((vx, vy, 32.15), 0.22, 1.05, 8, "Z", radius2=0.04), brass, col, 0.0))

    # 4. Arched Masonry Turbine Power Annex (Replaces blank monolith!) at (-2.70, -4.85) -> Power (-2.70, -4.85, 10.40)
    parts.append(_p("GVT_PowerBase", mp.bm_frustum(0.0, 1.55, 1.75, 1.75, 1.55, 1.55, cx=-2.70, cy=-4.85), basalt, col, 0.02))
    parts.append(_p("GVT_PowerHall", mp.bm_box((-2.70, -4.85, 4.95), (2.75, 2.75, 6.80)), stone, col, 0.02))
    parts.append(_p("GVT_PowerCornice", mp.bm_box((-2.70, -4.85, 8.45), (3.05, 3.05, 0.34)), mahog, col, 0.015))
    parts.append(_p("GVT_PowerCupola", mp.bm_cylinder((-2.70, -4.85, 9.05), 1.25, 0.92, 12, "Z", radius2=0.45), copper, col, 0.0))
    mp.add_mullioned_window(parts, "GVT_PowerWinS", (-2.70, -6.28, 5.20), 1.10, 1.45, 0.20, "-Y", mahog, iron, ember, col)
    mp.add_mullioned_window(parts, "GVT_PowerWinW", (-4.12, -4.85, 5.20), 1.10, 1.45, 0.20, "-X", mahog, iron, ember, col)
    parts.append(_p("GVT_PowerBridge", mp.bm_beam((-2.70, -4.85, 8.35), (vx, vy, 8.35), 0.64, 0.64), iron, col, 0.015))
    t5_mach._add_power_truss(parts, "GVT_Power", (-2.70, -4.85, 10.40), 9.40, (vx, vy, 8.85), iron, copper, brass, col)

    # 5. Cross-Braced Indicator Lattice Tower -> (-6.508, 0.0, 11.795)
    parts.append(_p("GVT_IndBase", mp.bm_frustum(0.0, 1.45, 1.25, 1.25, 0.95, 0.95, cx=-5.40, cy=0.0), basalt, col, 0.02))
    ind_bm = bmesh.new()
    for sx_i in (-0.42, 0.42):
        for sy_i in (-0.42, 0.42):
            mp._append_bm(ind_bm, mp.bm_beam((-5.40 + sx_i, sy_i, 1.40), (-5.40 + sx_i * 0.72, sy_i * 0.72, 11.60), 0.16, 0.16))
    for bz in (1.40, 4.80, 8.20):
        mp._append_bm(ind_bm, mp.bm_beam((-5.80, -0.40, bz), (-5.00, +0.40, bz + 3.40), 0.10, 0.10))
        mp._append_bm(ind_bm, mp.bm_beam((-5.00, +0.40, bz), (-5.80, -0.40, bz + 3.40), 0.10, 0.10))
    bmesh.ops.recalc_face_normals(ind_bm, faces=ind_bm.faces)
    parts.append(_p("GVT_IndTower", ind_bm, iron, col, bevel=0.0, smooth=False))
    parts.append(_p("GVT_IndBridge", mp.bm_beam((-5.40, 0.0, 8.35), (vx, vy, 8.35), 0.56, 0.56), mahog, col, 0.015))
    parts.append(_p("GVT_IndArm", mp.bm_beam((-6.508, 0.0, 11.74), (-5.40, 0.0, 11.50), 0.22, 0.22), iron, col, 0.0))
    parts.append(_p("GVT_IndPad", mp.bm_cylinder((-6.508, 0.0, 11.72), 0.24, 0.14, 10, "Z"), gold, col, 0.0))

    sockets = [
        ("Foot_01", (-1.65, -4.40, 0.75)),
        ("Foot_02", (5.35, -4.40, 0.75)),
        ("Foot_03", (5.35, 4.40, 0.75)),
        ("Foot_04", (-1.65, 4.40, 0.75)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_GeothermalVentTap_Deck", (1.85, 0.0, 8.34), (10.50, 10.50, 0.28)),
        ("UCX_SM_FF_GeothermalVentTap_BellLow", (1.85, 0.0, 4.10), (7.00, 7.00, 8.20)),
        ("UCX_SM_FF_GeothermalVentTap_SpireHigh", (1.85, 0.0, 20.50), (5.60, 5.60, 24.00)),
        ("UCX_SM_FF_GeothermalVentTap_PowerAnnex", (-2.70, -4.85, 4.25), (2.90, 2.90, 8.50)),
    ]
    _check_budget("SM_FF_GeothermalVentTap", parts, 12000)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GeothermalVentTap",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=gvt_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((34.5, -37.5, 26.5)),
        target=Vector((1.2, 0.0, 15.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GeothermalVentTap.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_GeothermalVentTap.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_GeothermalVentTap_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_GeothermalVentTap_512.png",
        cam_lens=44.0,
        texels_per_meter=0.28,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_GeothermalVentTap.png",
    )


def build_geothermal_vent_tap_flywheels() -> None:
    """Animated Twin Spoked Governor Flywheels for SM_FF_GeothermalVentTap (pivot=(1.85, 0.0, 11.60), spins around Y)."""
    col, m = _setup_scene()
    brass, iron = m["M_FF_Brass"], m["M_FF_WroughtIron"]
    parts = [
        _p("GVTF_WheelS", mp.bm_spoked_wheel((0.0, -3.25, 0.0), "Y", 1.85, 0.36, 0.42, spoke_count=6, spoke_r=0.08, segs=16), brass, col, 0.0),
        _p("GVTF_WheelN", mp.bm_spoked_wheel((0.0, +3.25, 0.0), "Y", 1.85, 0.36, 0.42, spoke_count=6, spoke_r=0.08, segs=16), brass, col, 0.0),
        _p("GVTF_Axle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.24, 6.95, 10, "Y"), iron, col, 0.0),
    ]
    _check_budget("SM_FF_GeothermalVentTap_Flywheels", parts, limit=2500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GeothermalVentTap_Flywheels",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((7.5, -7.5, 4.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GeothermalVentTap_Flywheels.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_GeothermalVentTap_Flywheels.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_GeothermalVentTap_Flywheels.png",
    )


def main() -> int:
    import sys

    for d in (ITEM_EXPORT_DIR, EQUIP_EXPORT_DIR, MESH_EXPORT_DIR, ICON_DIR, QA_DIR, BLEND_DIR):
        d.mkdir(parents=True, exist_ok=True)
    builders = {
        "swift_weave_conduit": build_swift_weave_conduit,
        "smokeless_powder": build_smokeless_powder,
        "runic_shot": build_runic_shot,
        "seeker_shot": build_seeker_shot,
        "blasting_iron_bolt": build_blasting_iron_bolt,
        "cluster_nobelisk": build_cluster_nobelisk,
        "arcane_arquebus": build_arcane_arquebus,
        "priority_cutoff_dial": build_priority_cutoff_dial,
        "geothermal_vent_tap": build_geothermal_vent_tap,
        "geothermal_vent_tap_flywheels": build_geothermal_vent_tap_flywheels,
    }
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only_targets: set[str] = set()
    if "--only" in argv:
        idx = argv.index("--only")
        only_targets = {t.strip() for t in argv[idx + 1 :] if not t.startswith("--")}
    for key, fn in builders.items():
        if not only_targets or key in only_targets:
            fn()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
