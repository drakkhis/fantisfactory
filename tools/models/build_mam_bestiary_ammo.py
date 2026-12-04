#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Wave 2 MAM Bestiary Remains, Alchemy & Munitions + Icons:
  1. SM_FF_HogRemains       (T_Icon_HogRemains_{256,512}       -> Desc_HogParts_C)
  2. SM_FF_SpitterRemains   (T_Icon_SpitterRemains_{256,512}   -> Desc_SpitterParts_C)
  3. SM_FF_StingerRemains   (T_Icon_StingerRemains_{256,512}   -> Desc_StingerParts_C)
  4. SM_FF_HatcherRemains   (T_Icon_HatcherRemains_{256,512}   -> Desc_HatcherParts_C)
  5. SM_FF_BeastProtein     (T_Icon_BeastProtein_{256,512}     -> Desc_AlienProtein_C)
  6. SM_FF_BeastEssencePhial(T_Icon_BeastEssencePhial_{256,512}-> Desc_AlienDNACapsule_C)
  7. SM_FF_IronBolt         (T_Icon_IronBolt_{256,512}         -> Desc_SpikedRebar_C)
  8. SM_FF_ShockWardBolt    (T_Icon_ShockWardBolt_{256,512}    -> Desc_Rebar_Stunshot_C)
  9. SM_FF_ShatterBolt      (T_Icon_ShatterBolt_{256,512}      -> Desc_Rebar_Spreadshot_C)
 10. SM_FF_NoxiousSporeFlask(T_Icon_NoxiousSporeFlask_{256,512}-> Desc_NobeliskGas_C)
 11. SM_FF_PulseNobelisk    (T_Icon_PulseNobelisk_{256,512}    -> Desc_NobeliskShockwave_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_bestiary_ammo.py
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
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.60, -1.90, 2.30)), 255.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.85, -1.30, 1.35)), 135.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.90, 1.80, 1.90)), 195.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _bm_taper_horn(p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 10) -> bmesh.types.BMesh:
    v0, v1 = Vector(p0), Vector(p1)
    delta = v1 - v0
    length = max(delta.length, 1e-4)
    mid = (v0 + v1) * 0.5
    quat = delta.normalized().to_track_quat("Z", "X")
    bm = mp.bm_cylinder((0.0, 0.0, 0.0), r0, length, segs, "Z", radius2=r1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def _bm_crystal_prism(center, radius, height, sides=6, rot_deg=(0.0, 0.0, 0.0), axial_roll_deg=0.0) -> bmesh.types.BMesh:
    bm = bmesh.new()
    base_h = height * 0.68
    b_ring, m_ring = [], []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        b_ring.append(bm.verts.new((radius * c, radius * s, 0.0)))
        m_ring.append(bm.verts.new((radius * 0.88 * c, radius * 0.88 * s, base_h)))
    apex = bm.verts.new((0.0, 0.0, height))
    bm.faces.new(list(reversed(b_ring)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((b_ring[k], b_ring[kn], m_ring[kn], m_ring[k]))
        bm.faces.new((m_ring[k], m_ring[kn], apex))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(
        bm,
        matrix=Matrix.Translation(Vector(center)) @ rot_m @ Matrix.Rotation(math.radians(axial_roll_deg), 4, "Z"),
        verts=bm.verts,
    )
    return bm


def _finalize_item(name: str, parts: list[bpy.types.Object], col, mat_ucx, icon_name: str, cam_loc: tuple[float, float, float], target_z: float, cam_lens: float = 52.0) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris}, size=({mx[0]-mn[0]:.2f} x {mx[1]-mn[1]:.2f} x {mx[2]-mn[2]:.2f}) m")
    if tris > 5000:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds 5,000 budget!")
    mp.finalize_and_export_hero(
        mesh_name=name, parts=parts, ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)], export_col=col, mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc), target=Vector((0.0, 0.0, target_z)), lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend", fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png", icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens, texels_per_meter=1.55, qa_out=QA_DIR / f"QA_{name}.png",
    )


def _trophy_plaque(parts, oak, iron, brass, col, prefix):
    parts.append(mp.create_part(f"{prefix}_Plaque", mp.bm_frustum(0.0, 0.036, 0.22, 0.24, 0.20, 0.22), oak, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_Rim", mp.bm_box((0.0, 0.0, 0.018), (0.45, 0.055, 0.042)), iron, col, 0.003, bevel_segments=1))
    for sx in (-0.16, 0.16):
        parts.append(mp.create_part(f"{prefix}_Stud_{sx:.2f}", mp.bm_cylinder((sx, -0.18, 0.040), 0.014, 0.010, 8, "Z"), brass, col, 0.002))


def build_hog_remains() -> None:
    col, mats = _setup_item_scene()
    oak, iron, brass, bone, leather = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_SailCanvas"], mats["M_FF_Leather"]
    parts = []
    _trophy_plaque(parts, oak, iron, brass, col, "Hog")
    parts.append(mp.create_part("Hog_Armor", mp.bm_frustum(0.034, 0.145, 0.14, 0.15, 0.10, 0.11), leather, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Hog_Ridge", mp.bm_box((0.0, 0.01, 0.165), (0.065, 0.21, 0.052)), iron, col, 0.006, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Hog_TuskA_{sx}", _bm_taper_horn((sx * 0.08, -0.08, 0.10), (sx * 0.18, -0.14, 0.18), 0.034, 0.022), bone, col, 0.002))
        parts.append(mp.create_part(f"Hog_TuskB_{sx}", _bm_taper_horn((sx * 0.18, -0.14, 0.18), (sx * 0.15, -0.06, 0.29), 0.022, 0.006), bone, col, 0.001))
    _finalize_item("SM_FF_HogRemains", parts, col, oak, "T_Icon_HogRemains", (0.82, -0.86, 0.68), 0.13)


def build_spitter_remains() -> None:
    col, mats = _setup_item_scene()
    oak, iron, brass, basalt, ember = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_DarkBasalt"], mats["M_FF_EmberGlow"]
    parts = []
    _trophy_plaque(parts, oak, iron, brass, col, "Spit")
    parts.append(mp.create_part("Spit_Skull", mp.bm_frustum(0.034, 0.155, 0.14, 0.17, 0.09, 0.11), basalt, col, 0.007, bevel_segments=1))
    parts.append(mp.create_part("Spit_Bezel", mp.bm_cylinder((0.0, -0.02, 0.168), 0.068, 0.030, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Spit_Gland", mp.bm_cylinder((0.0, -0.02, 0.188), 0.052, 0.042, 12, "Z", radius2=0.032), ember, col, 0.003, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Spit_Crest_{sx}", _bm_taper_horn((sx * 0.06, 0.02, 0.14), (sx * 0.15, 0.16, 0.28), 0.032, 0.008), brass, col, 0.002))
    _finalize_item("SM_FF_SpitterRemains", parts, col, oak, "T_Icon_SpitterRemains", (0.82, -0.86, 0.68), 0.13)


def build_stinger_remains() -> None:
    col, mats = _setup_item_scene()
    oak, iron, brass, basalt, emerald = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_DarkBasalt"], mats["MI_FF_EmeraldRuneGlow"]
    parts = []
    _trophy_plaque(parts, oak, iron, brass, col, "Sting")
    parts.append(mp.create_part("Sting_Thorax", mp.bm_cylinder((0.0, 0.02, 0.105), 0.12, 0.11, 10, "Z", radius2=0.09), basalt, col, 0.006, bevel_segments=1))
    for k, ox in enumerate((-0.055, -0.018, 0.018, 0.055)):
        parts.append(mp.create_part(f"Sting_Eye_{k}", mp.bm_cylinder((ox, -0.095, 0.12), 0.013, 0.020, 8, "Y"), emerald, col, 0.002))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Sting_FangA_{sx}", _bm_taper_horn((sx * 0.07, -0.04, 0.10), (sx * 0.16, -0.16, 0.19), 0.028, 0.016), iron, col, 0.002))
        parts.append(mp.create_part(f"Sting_FangB_{sx}", _bm_taper_horn((sx * 0.16, -0.16, 0.19), (sx * 0.06, -0.22, 0.25), 0.016, 0.005), brass, col, 0.001))
    _finalize_item("SM_FF_StingerRemains", parts, col, oak, "T_Icon_StingerRemains", (0.82, -0.86, 0.68), 0.12)


def build_hatcher_remains() -> None:
    col, mats = _setup_item_scene()
    oak, iron, brass, leather, violet = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Leather"], mats["MI_FF_AstralVioletGlow"]
    parts = []
    _trophy_plaque(parts, oak, iron, brass, col, "Hatch")
    parts.append(mp.create_part("Hatch_Pod", mp.bm_cylinder((0.0, 0.0, 0.12), 0.135, 0.15, 8, "Z", radius2=0.095), leather, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Hatch_Core", _bm_crystal_prism((0.0, 0.0, 0.125), 0.068, 0.145, 6), violet, col, 0.002, bevel_segments=1))
    for k in range(5):
        th = k * (2.0 * math.pi / 5.0)
        parts.append(mp.create_part(f"Hatch_Petal_{k}", _bm_taper_horn((0.095 * math.cos(th), 0.095 * math.sin(th), 0.16), (0.14 * math.cos(th), 0.14 * math.sin(th), 0.24), 0.032, 0.012), oak, col, 0.002))
    _finalize_item("SM_FF_HatcherRemains", parts, col, oak, "T_Icon_HatcherRemains", (0.82, -0.86, 0.68), 0.13)


def build_beast_protein() -> None:
    """Iron-strapped oak alchemist jar sealed with crimson wax & packed Beast Protein cake."""
    col, mats = _setup_item_scene()
    oak, iron, brass, ruby, leather = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["MI_FF_RubyBerryGlow"], mats["M_FF_Leather"]
    parts = []
    parts.append(mp.create_part("BProt_Jar", mp.bm_cylinder((0.0, 0.0, 0.145), 0.145, 0.25, 16, "Z", radius2=0.132), oak, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    for bz in (0.045, 0.145, 0.240):
        parts.append(mp.create_part(f"BProt_Band_{bz:.2f}", mp.bm_tube_ring((0.0, 0.0, bz), 0.152, 0.130, 0.024, 16, "Z"), iron, col, 0.002))
    parts.append(mp.create_part("BProt_Core", mp.bm_cylinder((0.0, 0.0, 0.150), 0.148, 0.070, 14, "Z"), ruby, col, 0.003))
    parts.append(mp.create_part("BProt_Lid", mp.bm_cylinder((0.0, 0.0, 0.285), 0.125, 0.034, 14, "Z"), leather, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BProt_WaxSeal", mp.bm_cylinder((0.0, -0.095, 0.278), 0.036, 0.020, 10, "Y"), ruby, col, 0.002))
    parts.append(mp.create_part("BProt_Cap", mp.bm_cylinder((0.0, 0.0, 0.312), 0.056, 0.026, 10, "Z"), brass, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_BeastProtein", parts, col, oak, "T_Icon_BeastProtein", (0.76, -0.80, 0.66), 0.16)


def build_beast_essence_phial() -> None:
    """Brass-caged apothecary hourglass phial glowing with distilled emerald Beast Essence."""
    col, mats = _setup_item_scene()
    brass, gold, oak, emerald, cyan = mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["M_FF_WarmOak"], mats["MI_FF_EmeraldRuneGlow"], mats["MI_FF_ArcaneCyanGlow"]
    parts = []
    parts.append(mp.create_part("BEss_Base", mp.bm_cylinder((0.0, 0.0, 0.024), 0.145, 0.048, 12, "Z", radius2=0.130), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BEss_TopCap", mp.bm_cylinder((0.0, 0.0, 0.365), 0.130, 0.036, 12, "Z"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BEss_Stopper", mp.bm_cylinder((0.0, 0.0, 0.405), 0.052, 0.054, 10, "Z", radius2=0.062), oak, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("BEss_StopRing", mp.bm_tube_ring((0.0, 0.0, 0.445), 0.036, 0.022, 0.014, 12, "Y"), gold, col, 0.002))
    # Hourglass double-bulb glowing core
    parts.append(mp.create_part("BEss_BulbBot", mp.bm_cylinder((0.0, 0.0, 0.125), 0.095, 0.14, 14, "Z", radius2=0.038), emerald, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BEss_BulbTop", mp.bm_cylinder((0.0, 0.0, 0.270), 0.038, 0.14, 14, "Z", radius2=0.092), cyan, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BEss_Waist", mp.bm_tube_ring((0.0, 0.0, 0.198), 0.066, 0.036, 0.026, 14, "Z"), gold, col, 0.002))
    for k in range(4):
        th = k * (math.pi * 0.5) + 0.785
        parts.append(mp.create_part(f"BEss_Strut_{k}", mp.bm_beam((0.12 * math.cos(th), 0.12 * math.sin(th), 0.04), (0.115 * math.cos(th), 0.115 * math.sin(th), 0.355), 0.018, 0.018), brass, col, 0.002))
    _finalize_item("SM_FF_BeastEssencePhial", parts, col, brass, "T_Icon_BeastEssencePhial", (0.82, -0.86, 0.68), 0.21)


def _add_crossbow_quarrel(parts, idx, cx, cy, shaft_mat, head_mat, vane_mat, tip_mat, col, length=0.58):
    parts.append(mp.create_part(f"Bolt_{idx}_Shaft", mp.bm_cylinder((cx, cy, 0.028), 0.016, length, 10, "X"), shaft_mat, col, 0.002))
    parts.append(mp.create_part(f"Bolt_{idx}_Head", _bm_crystal_prism((cx + length * 0.5 - 0.01, cy, 0.028), 0.026, 0.115, 4, (0.0, 90.0, 0.0), axial_roll_deg=45.0), head_mat, col, 0.002))
    parts.append(mp.create_part(f"Bolt_{idx}_Band", mp.bm_tube_ring((cx + length * 0.45, cy, 0.028), 0.022, 0.014, 0.024, 10, "X"), tip_mat, col, 0.001))
    for vz in (-0.018, 0.018):
        parts.append(mp.create_part(f"Bolt_{idx}_Vane_{vz:.2f}", mp.bm_box((cx - length * 0.40, cy, 0.028 + vz), (0.095, 0.006, 0.022)), vane_mat, col, 0.001))


def build_iron_bolt() -> None:
    col, mats = _setup_item_scene()
    iron, brass, leather, oak = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Leather"], mats["M_FF_WarmOak"]
    parts = []
    for idx, (cy, dz) in enumerate(((-0.075, 0.0), (0.075, 0.0), (0.0, 0.068))):
        parts.append(mp.create_part(f"IBolt_S_{idx}", mp.bm_cylinder((0.0, cy, 0.036 + dz), 0.018, 0.54, 10, "X"), oak, col, 0.002))
        parts.append(mp.create_part(f"IBolt_H_{idx}", _bm_crystal_prism((0.26, cy, 0.036 + dz), 0.032, 0.125, 4, (0.0, 90.0, 0.0), axial_roll_deg=45.0), iron, col, 0.002))
        for ang in (-35.0, 35.0):
            parts.append(mp.create_part(f"IBolt_F_{idx}_{ang}", mp.bm_box((-0.21, cy, 0.036 + dz), (0.095, 0.044, 0.006), rot_deg=(ang, 0.0, 0.0)), brass, col, 0.001))
    parts.append(mp.create_part("IBolt_Strap", mp.bm_tube_ring((-0.02, 0.0, 0.056), 0.11, 0.088, 0.046, 14, "X"), leather, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_IronBolt", parts, col, oak, "T_Icon_IronBolt", (0.76, -0.84, 0.68), 0.06)


def build_shock_ward_bolt() -> None:
    col, mats = _setup_item_scene()
    iron, gold, brass, cyan, leather = mats["M_FF_WroughtIron"], mats["M_FF_SunGold"], mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_Leather"]
    parts = []
    for idx, (cy, dz) in enumerate(((-0.075, 0.0), (0.075, 0.0), (0.0, 0.068))):
        parts.append(mp.create_part(f"SBolt_S_{idx}", mp.bm_cylinder((0.0, cy, 0.036 + dz), 0.018, 0.54, 10, "X"), iron, col, 0.002))
        parts.append(mp.create_part(f"SBolt_C_{idx}", mp.bm_tube_ring((0.14, cy, 0.036 + dz), 0.030, 0.018, 0.085, 10, "X"), gold, col, 0.002))
        parts.append(mp.create_part(f"SBolt_H_{idx}", _bm_crystal_prism((0.25, cy, 0.036 + dz), 0.034, 0.125, 4, (0.0, 90.0, 0.0), axial_roll_deg=45.0), cyan, col, 0.002))
        parts.append(mp.create_part(f"SBolt_F_{idx}", mp.bm_box((-0.21, cy, 0.036 + dz), (0.095, 0.044, 0.006)), brass, col, 0.001))
    parts.append(mp.create_part("SBolt_Strap", mp.bm_tube_ring((-0.02, 0.0, 0.056), 0.11, 0.088, 0.046, 14, "X"), leather, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_ShockWardBolt", parts, col, iron, "T_Icon_ShockWardBolt", (0.76, -0.84, 0.68), 0.06)


def build_shatter_bolt() -> None:
    col, mats = _setup_item_scene()
    oak, brass, quartz, cyan, leather = mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["M_FF_MithrilSteel"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_Leather"]
    parts = []
    for idx, (cy, dz) in enumerate(((-0.075, 0.0), (0.075, 0.0), (0.0, 0.068))):
        parts.append(mp.create_part(f"ShBolt_S_{idx}", mp.bm_cylinder((0.0, cy, 0.036 + dz), 0.018, 0.50, 10, "X"), oak, col, 0.002))
        parts.append(mp.create_part(f"ShBolt_Col_{idx}", mp.bm_tube_ring((0.20, cy, 0.036 + dz), 0.034, 0.018, 0.038, 10, "X"), brass, col, 0.002))
        for sy in (-0.020, 0.020):
            parts.append(mp.create_part(f"ShBolt_Shard_{idx}_{sy}", _bm_crystal_prism((0.215, cy + sy, 0.036 + dz), 0.022, 0.115, 5, (0.0, 90.0, 0.0), axial_roll_deg=0.0), quartz if sy > 0 else cyan, col, 0.001))
        parts.append(mp.create_part(f"ShBolt_F_{idx}", mp.bm_box((-0.20, cy, 0.036 + dz), (0.095, 0.044, 0.006)), brass, col, 0.001))
    parts.append(mp.create_part("ShBolt_Strap", mp.bm_tube_ring((-0.02, 0.0, 0.056), 0.11, 0.088, 0.046, 14, "X"), leather, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_ShatterBolt", parts, col, oak, "T_Icon_ShatterBolt", (0.76, -0.84, 0.68), 0.06)


def build_noxious_spore_flask() -> None:
    col, mats = _setup_item_scene()
    iron, brass, oak, emerald = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_WarmOak"], mats["MI_FF_EmeraldRuneGlow"]
    parts = []
    parts.append(mp.create_part("NFlask_Foot", mp.bm_cylinder((0.0, 0.0, 0.018), 0.135, 0.036, 14, "Z"), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("NFlask_Orb", mp.bm_cylinder((0.0, 0.0, 0.145), 0.140, 0.21, 14, "Z", radius2=0.110), emerald, col, 0.006, bevel_segments=1))
    for az, ro, ri in ((0.075, 0.142, 0.122), (0.195, 0.128, 0.106)):
        parts.append(mp.create_part(f"NFlask_Ring_{az:.2f}", mp.bm_tube_ring((0.0, 0.0, az), ro, ri, 0.022, 16, "Z"), iron, col, 0.002))
    for k in range(4):
        th = k * (math.pi * 0.5)
        parts.append(mp.create_part(f"NFlask_Rib_{k}", mp.bm_beam((0.138 * math.cos(th), 0.138 * math.sin(th), 0.03), (0.112 * math.cos(th), 0.112 * math.sin(th), 0.24), 0.016, 0.016), brass, col, 0.002))
    parts.append(mp.create_part("NFlask_Neck", mp.bm_cylinder((0.0, 0.0, 0.285), 0.068, 0.075, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("NFlask_Cork", mp.bm_cylinder((0.0, 0.0, 0.340), 0.048, 0.048, 10, "Z"), oak, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_NoxiousSporeFlask", parts, col, iron, "T_Icon_NoxiousSporeFlask", (0.76, -0.80, 0.64), 0.17)


def build_pulse_nobelisk() -> None:
    col, mats = _setup_item_scene()
    brass, gold, iron, cyan = mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["M_FF_WroughtIron"], mats["MI_FF_ArcaneCyanGlow"]
    parts = []
    parts.append(mp.create_part("PNob_Foot", mp.bm_cylinder((0.0, 0.0, 0.020), 0.145, 0.040, 14, "Z"), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("PNob_Core", mp.bm_cylinder((0.0, 0.0, 0.155), 0.115, 0.20, 12, "Z"), cyan, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("PNob_RingZ", mp.bm_tube_ring((0.0, 0.0, 0.155), 0.150, 0.118, 0.028, 20, "Z"), gold, col, 0.002))
    parts.append(mp.create_part("PNob_RingX", mp.bm_tube_ring((0.0, 0.0, 0.155), 0.158, 0.128, 0.024, 20, "X"), brass, col, 0.002))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"PNob_Pin_{sy}", mp.bm_cylinder((0.0, sy * 0.126, 0.155), 0.018, 0.036, 8, "Y"), iron, col, 0.002))
    parts.append(mp.create_part("PNob_Cap", mp.bm_cylinder((0.0, 0.0, 0.280), 0.072, 0.048, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    _finalize_item("SM_FF_PulseNobelisk", parts, col, brass, "T_Icon_PulseNobelisk", (0.78, -0.82, 0.64), 0.16)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build MAM bestiary remains and ammo")
    parser.add_argument("--only-bolts", action="store_true", help="Build only IronBolt, ShockWardBolt, and ShatterBolt")
    args = parser.parse_args(argv)

    if args.only_bolts:
        build_iron_bolt()
        build_shock_ward_bolt()
        build_shatter_bolt()
        return 0

    build_hog_remains()
    build_spitter_remains()
    build_stinger_remains()
    build_hatcher_remains()
    build_beast_protein()
    build_beast_essence_phial()
    build_iron_bolt()
    build_shock_ward_bolt()
    build_shatter_bolt()
    build_noxious_spore_flask()
    build_pulse_nobelisk()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
