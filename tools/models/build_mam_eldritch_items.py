#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Wave 2 MAM Eldritch Relics & Astral Arcana + Icons:
  1. SM_FF_AstralOre            (T_Icon_AstralOre_{256,512}            -> Desc_SAM_C)
  2. SM_FF_AwakenedAstralMatter (T_Icon_AwakenedAstralMatter_{256,512} -> Desc_SAMIngot_C)
  3. SM_FF_AstralFluctuator     (T_Icon_AstralFluctuator_{256,512}     -> Desc_SAMFluctuator_C)
  4. SM_FF_MercerSphere         (T_Icon_MercerSphere_{256,512}         -> Desc_WAT2_C)
  5. SM_FF_Somersloop           (T_Icon_Somersloop_{256,512}           -> Desc_WAT1_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_eldritch_items.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.60, -1.90, 2.30)), 260.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.85, -1.30, 1.35)), 140.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.90, 1.80, 1.90)), 200.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _clean_ngons(parts: list[bpy.types.Object]) -> None:
    for obj in parts:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()


def _bm_crystal_prism(center, radius, height, sides=6, rot_deg=(0.0, 0.0, 0.0)) -> bmesh.types.BMesh:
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
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_tilted_ring(center, r_outer, r_inner, depth, rot_deg, segments=20) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer, r_inner, depth, segments, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _finalize_item(name: str, parts: list[bpy.types.Object], col, mat_ucx, icon_name: str, cam_loc: tuple[float, float, float], target_z: float, cam_lens: float = 52.0, texels_per_meter: float = 1.55) -> None:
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
        cam_lens=cam_lens, texels_per_meter=texels_per_meter, qa_out=QA_DIR / f"QA_{name}.png",
    )


def build_astral_ore() -> None:
    """Jagged obsidian basalt meteorite chunk veined with radiant astral violet star-matter."""
    col, mats = _setup_item_scene()
    basalt, violet, cyan = mats["M_FF_DarkBasalt"], mats["MI_FF_AstralVioletGlow"], mats["MI_FF_ArcaneCyanGlow"]
    parts = []
    for idx, (c, sc, rot, seed) in enumerate([
        ((0.0, 0.0, 0.13), (0.34, 0.30, 0.20), (4.0, -5.0, 14.0), 4301),
        ((-0.11, 0.08, 0.15), (0.21, 0.18, 0.14), (10.0, 8.0, 48.0), 4302),
    ]):
        parts.append(mp.create_part(f"AOre_Rock_{idx}", mp.bm_faceted_rock(c, sc, rot, seed, 0.22), basalt, col, 0.006, bevel_segments=1))
    crystals = [
        ((0.01, -0.02, 0.15), 0.068, 0.27, 6, (10.0, -12.0, 18.0), violet),
        ((-0.09, -0.07, 0.13), 0.052, 0.21, 6, (-20.0, -22.0, -16.0), violet),
        ((0.10, 0.06, 0.14), 0.050, 0.20, 6, (18.0, 24.0, 35.0), cyan),
        ((-0.04, 0.10, 0.15), 0.044, 0.18, 5, (-26.0, 14.0, 65.0), violet),
    ]
    for idx, (c, rad, h, sides, rot, m) in enumerate(crystals):
        parts.append(mp.create_part(f"AOre_Cryst_{idx}", _bm_crystal_prism(c, rad, h, sides, rot), m, col, 0.002, bevel_segments=1))
    _clean_ngons(parts)
    scale = 2.60
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_AstralOre",
        parts,
        col,
        basalt,
        "T_Icon_AstralOre",
        (0.82 * scale, -0.84 * scale, 0.66 * scale),
        0.16 * scale,
        texels_per_meter=0.95,
    )


def build_awakened_astral_matter() -> None:
    """Runed wrought-iron & brass containment cage suspending a glowing Awakened Astral crystal."""
    col, mats = _setup_item_scene()
    iron, brass, gold, violet = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["MI_FF_AstralVioletGlow"]
    parts = []
    parts.append(mp.create_part("AAM_Base", mp.bm_frustum(0.0, 0.044, 0.20, 0.20, 0.18, 0.18), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("AAM_Top", mp.bm_frustum(0.32, 0.36, 0.18, 0.18, 0.15, 0.15), iron, col, 0.004, bevel_segments=1))
    for sx in (-0.145, 0.145):
        for sy in (-0.145, 0.145):
            parts.append(mp.create_part(f"AAM_Bar_{sx}_{sy}", mp.bm_beam((sx, sy, 0.04), (sx, sy, 0.33), 0.028, 0.028), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("AAM_Ring", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.155, 0.125, 0.024, 16, "Z"), gold, col, 0.002))
    for sx in (-0.138, 0.138):
        parts.append(mp.create_part(f"AAM_Pin_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.185), 0.012, 0.045, 8, "X"), brass, col, 0.001))
    parts.append(mp.create_part("AAM_CoreTop", _bm_crystal_prism((0.0, 0.0, 0.185), 0.068, 0.140, 6), violet, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("AAM_CoreBot", _bm_crystal_prism((0.0, 0.0, 0.185), 0.068, 0.140, 6, (180.0, 0.0, 0.0)), violet, col, 0.002, bevel_segments=1))
    _finalize_item("SM_FF_AwakenedAstralMatter", parts, col, iron, "T_Icon_AwakenedAstralMatter", (0.86, -0.90, 0.72), 0.18)


def build_astral_fluctuator() -> None:
    """Brass & mithril twin-pronged eldritch tuning fork with concentric Sun-Gold rings & violet node."""
    col, mats = _setup_item_scene()
    brass, steel, gold, basalt, violet = mats["M_FF_Brass"], mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["M_FF_DarkBasalt"], mats["MI_FF_AstralVioletGlow"]
    parts = []
    parts.append(mp.create_part("Fluc_Base", mp.bm_frustum(0.0, 0.048, 0.19, 0.16, 0.16, 0.13), basalt, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Fluc_Stem", mp.bm_cylinder((0.0, 0.0, 0.115), 0.036, 0.12, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Fluc_Yoke", mp.bm_box((0.0, 0.0, 0.175), (0.28, 0.062, 0.036)), brass, col, 0.004, bevel_segments=1))
    for sx in (-0.12, 0.12):
        parts.append(mp.create_part(f"Fluc_Tine_{sx:.2f}", mp.bm_box((sx, 0.0, 0.305), (0.032, 0.044, 0.24)), steel, col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"Fluc_Tip_{sx:.2f}", _bm_crystal_prism((sx, 0.0, 0.42), 0.022, 0.060, 6), gold, col, 0.002))
    parts.append(mp.create_part("Fluc_RingA", _bm_tilted_ring((0.0, 0.0, 0.31), 0.105, 0.082, 0.022, (90.0, 0.0, 0.0), 18), gold, col, 0.002))
    parts.append(mp.create_part("Fluc_RingB", _bm_tilted_ring((0.0, 0.0, 0.31), 0.088, 0.068, 0.018, (25.0, 35.0, 15.0), 16), brass, col, 0.002))
    parts.append(mp.create_part("Fluc_Axle", mp.bm_cylinder((0.0, 0.0, 0.31), 0.010, 0.21, 8, "X"), gold, col, 0.001))
    parts.append(mp.create_part("Fluc_OrbTop", _bm_crystal_prism((0.0, 0.0, 0.31), 0.038, 0.064, 6), violet, col, 0.002))
    parts.append(mp.create_part("Fluc_OrbBot", _bm_crystal_prism((0.0, 0.0, 0.31), 0.038, 0.064, 6, (180.0, 0.0, 0.0)), violet, col, 0.002))
    _finalize_item("SM_FF_AstralFluctuator", parts, col, basalt, "T_Icon_AstralFluctuator", (0.86, -0.92, 0.74), 0.22)


def build_mercer_sphere() -> None:
    """Chain-wrought dark iron & brass armillary cage cradling a luminous astral-violet Mercer Sphere."""
    col, mats = _setup_item_scene()
    iron, brass, gold, violet = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["MI_FF_AstralVioletGlow"]
    parts = []
    parts.append(mp.create_part("Merc_Foot", mp.bm_cylinder((0.0, 0.0, 0.022), 0.16, 0.044, 14, "Z", radius2=0.14), iron, col, 0.004, bevel_segments=1))
    cz = 0.23
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.115)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 0.0, cz)), verts=bm.verts)
    parts.append(mp.create_part("Merc_Orb", bm, violet, col, 0.0, sharp_angle_deg=60.0))
    for idx, rot, rad, m in [
        (0, (90.0, 0.0, 0.0), 0.195, brass),
        (1, (90.0, 0.0, 90.0), 0.185, brass),
        (2, (35.0, 28.0, 12.0), 0.172, gold),
        (3, (-35.0, -28.0, -12.0), 0.160, iron),
    ]:
        parts.append(mp.create_part(f"Merc_Cage_{idx}", _bm_tilted_ring((0.0, 0.0, cz), rad, rad - 0.026, 0.024, rot, 18), m, col, 0.0, sharp_angle_deg=50.0))
    _finalize_item("SM_FF_MercerSphere", parts, col, brass, "T_Icon_MercerSphere", (0.84, -0.88, 0.70), cz)


def _bm_swept_loop(pts: list[tuple[float, float, float]], rad_w: float, rad_h: float, sides: int = 8) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    n = len(pts)
    for i in range(n):
        p = Vector(pts[i])
        tangent = (Vector(pts[(i + 1) % n]) - Vector(pts[(i - 1) % n])).normalized()
        up = Vector((0.0, 1.0, 0.0)) if abs(tangent.y) < 0.92 else Vector((0.0, 0.0, 1.0))
        right = tangent.cross(up).normalized()
        binorm = right.cross(tangent).normalized()
        ring = []
        for s in range(sides):
            th = 2.0 * math.pi * s / float(sides)
            off = right * (rad_w * math.cos(th)) + binorm * (rad_h * math.sin(th))
            ring.append(bm.verts.new(p + off))
        rings.append(ring)
    for i in range(n):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_somersloop() -> None:
    """Sculpted twisted dark-basalt & brass infinity Möbius loop with glowing ruby-violet inner seam."""
    col, mats = _setup_item_scene()
    basalt, brass, gold, glow = mats["M_FF_DarkBasalt"], mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["MI_FF_RubyBerryGlow"]
    parts = []
    parts.append(mp.create_part("Somer_Foot", mp.bm_frustum(0.0, 0.042, 0.19, 0.14, 0.16, 0.11), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Somer_StandStem", mp.bm_cylinder((0.0, 0.0, 0.105), 0.024, 0.14, 10, "Z"), gold, col, 0.002, bevel_segments=1))

    n_seg = 32
    cz = 0.24
    pts_outer, pts_inner = [], []
    for i in range(n_seg):
        t = 2.0 * math.pi * i / float(n_seg)
        px = 0.180 * math.sin(t)
        pz = cz + 0.145 * math.sin(t) * math.cos(t) * 1.45
        py = 0.055 * math.cos(t)
        pts_outer.append((px, py, pz))
        pts_inner.append((px * 0.78, py * 0.78, cz + (pz - cz) * 0.78))

    parts.append(mp.create_part("Somer_OuterLoop", _bm_swept_loop(pts_outer, 0.025, 0.020, 8), basalt, col, 0.0, sharp_angle_deg=50.0))
    parts.append(mp.create_part("Somer_InnerGlow", _bm_swept_loop(pts_inner, 0.013, 0.012, 8), glow, col, 0.0, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Somer_Knot", mp.bm_tube_ring((0.0, 0.0, cz), 0.072, 0.048, 0.040, 16, "Y"), gold, col, 0.002))
    _finalize_item("SM_FF_Somersloop", parts, col, brass, "T_Icon_Somersloop", (0.86, -0.90, 0.72), cz)


def main() -> int:
    build_astral_ore()
    build_awakened_astral_matter()
    build_astral_fluctuator()
    build_mercer_sphere()
    build_somersloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
