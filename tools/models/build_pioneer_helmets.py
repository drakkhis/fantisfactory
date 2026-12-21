#!/usr/bin/env python3
"""
Phase 2: All 14 Keep Wardrobe Helmets for FantisFactory (Satisfactory 1.2+, UE 5.6.1).

Exact helmetSocket alignment matching vanilla Helmet_01.glb:
  - Front faces -Y in Blender (= +Y in UE5 -> Actor +X via CharacterMesh3P Yaw=-90)
  - Neck collar overlaps down to Z = -0.060 m (world Z = 1.581 m) -> zero neck gap
  - Every helmet has an enclosed shadow cowl / armored face-mask / visor interior
    (SK_Pioneer_01 has no human head mesh inside).

Exports:
  - FBX:   assets/exports/pioneer/helmets/SM_FF_Helmet_<Key>.fbx
  - Blend: assets/blender/pioneer/helmets/SM_FF_Helmet_<Key>.blend
  - Icons: assets/exports/pioneer/icons/T_Icon_Helmet_<Key>_{256,512}.png
  - QA:    assets/exports/pioneer/qa/QA_Helmets_Set{1,2}.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_pioneer_helmets.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "helmets"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "helmets"
QA_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "qa"

for _d in (EXPORT_DIR, ICON_DIR, BLEND_DIR, QA_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Material Library (5-ShaderMapHash compliant!)
# ---------------------------------------------------------------------------
def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = bpy.data.collections.get("Export_Model")
    if col is None:
        col = bpy.data.collections.new("Export_Model")
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    mats = mp.ensure_t9_materials()

    custom_dir = REPO_ROOT / "assets" / "textures" / "custom"
    cloth_specs = {
        "M_FF_Cloth_CrimsonVelvet": ("cloth_crimson_velvet", "T_FF_Cloth_CrimsonVelvet"),
        "M_FF_Cloth_ArcaneIndigo": ("cloth_arcane_indigo", "T_FF_Cloth_ArcaneIndigo"),
        "M_FF_Cloth_CharcoalWool": ("cloth_charcoal_wool", "T_FF_Cloth_CharcoalWool"),
        "M_FF_Cloth_ForestWool": ("cloth_forest_wool", "T_FF_Cloth_ForestWool"),
        "M_FF_Cloth_CreamFur": ("cloth_cream_fur", "T_FF_Cloth_CreamFur"),
    }
    for mname, (folder, prefix) in cloth_specs.items():
        if mname not in mats:
            d = custom_dir / folder
            mats[mname] = toolkit._build_pbr_material_from_paths(
                mname,
                d / f"{prefix}_BaseColor.png",
                d / f"{prefix}_NormalDX.png",
                d / f"{prefix}_ORM.png",
            )
    return col, mats


# ---------------------------------------------------------------------------
# Sculpted Loft / Sweep / Dome Primitives (Watertight, High-Detail)
# ---------------------------------------------------------------------------
def _bm_loft_ellipses(
    rings: list[tuple[tuple[float, float, float], float, float, float]],
    segments: int = 24,
    cap_start: bool = True,
    cap_end: bool = True,
    fold_amp: float = 0.0,
    fold_freq: int = 5,
) -> bmesh.types.BMesh:
    """Loft closed elliptical cross-sections: each ring is ((cx, cy, cz), rx, ry, pitch_deg)."""
    bm = bmesh.new()
    vert_rings: list[list[bmesh.types.BMVert]] = []
    for r_idx, ((cx, cy, cz), rx, ry, pitch_deg) in enumerate(rings):
        rot = Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        center = Vector((cx, cy, cz))
        ring = []
        for i in range(segments):
            th = (2.0 * math.pi * i) / segments
            wob = 1.0 + fold_amp * math.sin(fold_freq * th + r_idx * 0.65)
            local = Vector((rx * wob * math.cos(th), ry * wob * math.sin(th), 0.0))
            world = center + (rot @ local)
            ring.append(bm.verts.new(world))
        vert_rings.append(ring)

    for a, b in zip(vert_rings, vert_rings[1:]):
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((a[i], a[ni], b[ni], b[i]))

    if cap_start:
        bm.faces.new(list(reversed(vert_rings[0])))
    if cap_end:
        bm.faces.new(vert_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _catmull_rom_samples(
    samples: list[tuple[tuple[float, float, float], float]],
    subdiv: int = 3,
) -> list[tuple[Vector, float]]:
    """Smoothly subdivide 3D (point, radius) control points using centripetal Catmull-Rom."""
    if len(samples) < 3 or subdiv <= 1:
        return [(Vector(p), r) for p, r in samples]
    pts = [Vector(p) for p, _ in samples]
    rads = [r for _, r in samples]
    ext_p = [pts[0] * 2.0 - pts[1]] + pts + [pts[-1] * 2.0 - pts[-2]]
    ext_r = [rads[0]] + rads + [rads[-1]]
    out: list[tuple[Vector, float]] = []
    for i in range(1, len(ext_p) - 2):
        p0, p1, p2, p3 = ext_p[i - 1], ext_p[i], ext_p[i + 1], ext_p[i + 2]
        r0, r1, r2, r3 = ext_r[i - 1], ext_r[i], ext_r[i + 1], ext_r[i + 2]
        steps = subdiv if i < len(ext_p) - 3 else subdiv + 1
        for s in range(steps):
            t = s / float(subdiv)
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            r = max(0.002, r1 + (r2 - r1) * t)
            out.append((p, r))
    return out


def _bm_sweep_tube(
    samples: list[tuple[tuple[float, float, float], float]],
    segments: int = 14,
    cap_ends: bool = True,
    rib_amp: float = 0.0,
    subdiv: int = 3,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> bmesh.types.BMesh:
    """Sweep a twist-free Bishop-frame smooth tube along a 3D Catmull-Rom spline."""
    bm = bmesh.new()
    dense = _catmull_rom_samples(samples, subdiv=subdiv)
    pts = [p for p, _ in dense]
    rads = [r for _, r in dense]
    rings = []

    # Initial frame orthogonal to first tangent
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(t0.z) > 0.92 else Vector((0.0, 0.0, 1.0))
    u = t0.cross(ref).normalized()

    for idx, (pt, rad) in enumerate(zip(pts, rads)):
        if idx == 0:
            t = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[idx + 1] - pts[idx - 1]).normalized()
        # Parallel-transport u (ZERO 180-degree flipping!)
        u_proj = u - t * u.dot(t)
        if u_proj.length < 1e-5:
            fallback = Vector((1.0, 0.0, 0.0)) if abs(t.z) > 0.92 else Vector((0.0, 0.0, 1.0))
            u = t.cross(fallback).normalized()
        else:
            u = u_proj.normalized()
        v = t.cross(u).normalized()

        r_eff = rad * (1.0 + rib_amp * math.sin(idx * 2.2))
        ring = []
        for i in range(segments):
            th = (2.0 * math.pi * i) / segments
            pos = pt + u * (r_eff * scale_x * math.cos(th)) + v * (r_eff * scale_y * math.sin(th))
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for a, b in zip(rings, rings[1:]):
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((a[i], a[ni], b[ni], b[i]))
    if cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_sphere_ellipsoid(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    u_seg: int = 20,
    v_seg: int = 12,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_base_inner_head(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    collar_mat: bpy.types.Material,
    eye_glow_mat: bpy.types.Material | None = None,
    face_mask_mat: bpy.types.Material | None = None,
    eye_z: float = 0.088,
    eye_y: float = -0.118,
    eye_x: float = 0.036,
) -> list[bpy.types.Object]:
    """Enclosed shadowed inner cowl + neck collar overlap so NO hollow neck stump ever shows."""
    parts = []
    # Neck gorget / collar base overlapping Pioneer neck down to z = -0.062
    parts.append(mp.create_part(
        "Base_Collar",
        _bm_loft_ellipses([
            ((0.0, -0.008, -0.064), 0.112, 0.118, 0.0),
            ((0.0, -0.012, -0.032), 0.102, 0.108, 0.0),
            ((0.0, -0.016, 0.005), 0.092, 0.098, 0.0),
        ], segments=24),
        collar_mat, col, bevel_width=0.0, sharp_angle_deg=55.0,
    ))
    # Matte-black shadowed inner head/face shroud
    parts.append(mp.create_part(
        "Base_ShadowHead",
        _bm_sphere_ellipsoid((0.0, -0.020, 0.086), (0.094, 0.106, 0.118), u_seg=22, v_seg=14),
        mats["M_FF_PortVoid"], col, bevel_width=0.0, sharp_angle_deg=60.0,
    ))
    # Optional half-face armored leather / cloth scarf covering nose & chin cleanly
    if face_mask_mat is not None:
        parts.append(mp.create_part(
            "Base_FaceMask",
            _bm_loft_ellipses([
                ((0.0, -0.022, -0.018), 0.096, 0.105, 0.0),
                ((0.0, -0.034, 0.026), 0.102, 0.114, -6.0),
                ((0.0, -0.042, 0.064), 0.098, 0.108, -10.0),
            ], segments=24, fold_amp=0.025, fold_freq=6),
            face_mask_mat, col, bevel_width=0.0, sharp_angle_deg=55.0,
        ))
    # Optional subtle twin arcane/ember eyes peering out of shadow cowl
    if eye_glow_mat is not None:
        for sx in (-eye_x, eye_x):
            parts.append(mp.create_part(
                f"Base_Eye_{sx:+.2f}",
                _bm_sphere_ellipsoid((sx, eye_y, eye_z), (0.013, 0.008, 0.006), u_seg=10, v_seg=6),
                eye_glow_mat, col, bevel_width=0.0, sharp_angle_deg=60.0,
            ))
    return parts


def _add_pointed_hood_shell(
    col: bpy.types.Collection,
    hood_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    clasp_mat: bpy.types.Material,
    tail_len: float = 0.24,
    tail_drop: float = 0.10,
    prefix: str = "Hood",
) -> list[bpy.types.Object]:
    """Sculpted medieval cloth hood with thick rolled brow cuff, shoulder mantle & trailing point."""
    parts = []
    # Main sculpted cowl wrapping around head from brow (-Y) back to a graceful trailing point (+Y)
    rings = [
        ((0.0, -0.140, 0.088), 0.116, 0.122, 82.0),   # thick front opening rim
        ((0.0, -0.105, 0.096), 0.126, 0.138, 76.0),   # temple/brow fullness
        ((0.0, -0.035, 0.108), 0.132, 0.146, 62.0),   # mid crown
        ((0.0,  0.045, 0.112), 0.124, 0.136, 48.0),   # back crown
        ((0.0,  0.115, 0.098), 0.092, 0.098, 36.0),   # taper start
        ((0.0,  0.115 + tail_len * 0.55, 0.098 - tail_drop * 0.45), 0.052, 0.056, 22.0),
        ((0.0,  0.115 + tail_len, 0.098 - tail_drop), 0.014, 0.016, 12.0),
    ]
    parts.append(mp.create_part(
        f"{prefix}_Cowl",
        _bm_loft_ellipses(rings, segments=26, cap_start=False, cap_end=True, fold_amp=0.038, fold_freq=7),
        hood_mat, col, bevel_width=0.0, sharp_angle_deg=55.0,
    ))
    # Rolled outer brow trim arch framing the face cleanly
    brow_pts = []
    for i in range(17):
        th = math.radians(-15.0 + 210.0 * (i / 16.0))  # left jaw -> top brow -> right jaw
        bx = 0.118 * math.cos(th)
        bz = 0.088 + 0.126 * math.sin(th)
        by = -0.136 - 0.012 * math.sin(th)
        brow_pts.append(((bx, by, bz), 0.016))
    parts.append(mp.create_part(
        f"{prefix}_BrowTrim",
        _bm_sweep_tube(brow_pts, segments=10, cap_ends=True),
        trim_mat, col, bevel_width=0.0, sharp_angle_deg=55.0,
    ))
    # Shoulder mantle capelet at base of hood
    parts.append(mp.create_part(
        f"{prefix}_Mantle",
        _bm_loft_ellipses([
            ((0.0, -0.008, -0.068), 0.138, 0.138, 0.0),
            ((0.0, -0.010, -0.028), 0.124, 0.126, 0.0),
            ((0.0, -0.014,  0.012), 0.106, 0.112, 0.0),
        ], segments=26, fold_amp=0.035, fold_freq=8),
        hood_mat, col, bevel_width=0.0, sharp_angle_deg=55.0,
    ))
    # Throat clasp brooch
    parts.append(mp.create_part(
        f"{prefix}_Clasp",
        mp.bm_cylinder((0.0, -0.120, -0.025), 0.024, 0.014, 12, "Y"),
        clasp_mat, col, bevel_width=0.002,
    ))
    return parts


def _add_brass_goggles(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    z_pos: float = 0.158,
    y_pos: float = -0.132,
    lens_mat_key: str = "M_FF_ClearCisternGlass",
    pitch_deg: float = -22.0,
    prefix: str = "Gog",
) -> list[bpy.types.Object]:
    """Riveted twin-lens steampunk brass goggles perched on the brow or over eyes."""
    parts = []
    brass = mats["M_FF_Brass"]
    leather = mats["M_FF_Leather"]
    copper = mats["M_FF_Copper"]
    lens_mat = mats[lens_mat_key]

    rot = Matrix.Rotation(math.radians(pitch_deg), 4, "X")
    piv = Vector((0.0, y_pos, z_pos))
    for sx in (-0.044, 0.044):
        bm_rim = mp.bm_tube_ring((sx, 0.0, 0.0), 0.036, 0.026, 0.030, 18, "Y")
        bmesh.ops.transform(bm_rim, matrix=Matrix.Translation(piv) @ rot, verts=bm_rim.verts)
        parts.append(mp.create_part(f"{prefix}_Rim_{sx:+.2f}", bm_rim, brass, col, bevel_width=0.0018))

        bm_l = mp.bm_cylinder((sx, -0.004, 0.0), 0.027, 0.012, 16, "Y")
        bmesh.ops.transform(bm_l, matrix=Matrix.Translation(piv) @ rot, verts=bm_l.verts)
        parts.append(mp.create_part(f"{prefix}_Lens_{sx:+.2f}", bm_l, lens_mat, col, bevel_width=0.0))

        # Side copper loupe gear knob
        bm_k = mp.bm_cylinder((sx * 1.68, 0.006, 0.0), 0.010, 0.014, 10, "X")
        bmesh.ops.transform(bm_k, matrix=Matrix.Translation(piv) @ rot, verts=bm_k.verts)
        parts.append(mp.create_part(f"{prefix}_Knob_{sx:+.2f}", bm_k, copper, col, bevel_width=0.0015))

    # Nose bridge + leather headband strap wrapping back around hood
    bm_br = mp.bm_box((0.0, -0.004, 0.0), (0.026, 0.016, 0.014))
    bmesh.ops.transform(bm_br, matrix=Matrix.Translation(piv) @ rot, verts=bm_br.verts)
    parts.append(mp.create_part(f"{prefix}_Bridge", bm_br, brass, col, bevel_width=0.002))

    strap_pts = []
    for i in range(17):
        th = math.radians(-150.0 + 300.0 * (i / 16.0))
        bx = 0.130 * math.sin(th)
        by = -0.018 + 0.136 * math.cos(th)
        bz = z_pos - 0.018 * math.cos(th)
        strap_pts.append(((bx, by, bz), 0.011))
    parts.append(mp.create_part(f"{prefix}_Strap", _bm_sweep_tube(strap_pts, 8), leather, col, bevel_width=0.0))
    return parts


# ---------------------------------------------------------------------------
# All 14 Distinct Fantasy / Medieval / Steampunk / Arcane Helmet Builders
# ---------------------------------------------------------------------------
def build_apprentice_hood(col, mats):
    """1. Desc_Helmet_Default -> Guild Apprentice Hood & Leather Cap."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Leather"], mats["MI_FF_SunGoldGlow"], mats["M_FF_Leather"])
    parts += _add_pointed_hood_shell(col, mats["M_FF_Cloth_CharcoalWool"], mats["M_FF_Leather"], mats["M_FF_Brass"], tail_len=0.22, tail_drop=0.09)
    # Guildsman stitched leather brow strap & brass forehead emblem medallion
    parts.append(mp.create_part("App_BrowSigil", mp.bm_cylinder((0.0, -0.152, 0.195), 0.022, 0.012, 12, "Y"), mats["M_FF_Brass"], col, 0.002))
    parts.append(mp.create_part("App_BrowGem", mp.bm_octa_crystal((0.0, -0.160, 0.195), 0.010, 0.022), mats["MI_FF_SunGoldGlow"], col, 0.0))
    return parts


def build_wayfarer_goggles(col, mats):
    """2. Desc_Helmet_Scout -> Wayfarer Ranger Hood & Brass Goggles."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Leather"], None, mats["M_FF_Cloth_CharcoalWool"])
    parts += _add_pointed_hood_shell(col, mats["M_FF_Cloth_ForestWool"], mats["M_FF_Leather"], mats["M_FF_Brass"], tail_len=0.26, tail_drop=0.11, prefix="Way")
    parts += _add_brass_goggles(col, mats, z_pos=0.102, y_pos=-0.128, lens_mat_key="MI_FF_EmeraldRuneGlow", pitch_deg=0.0, prefix="WayGog")
    feather_pts = [((-0.118, -0.050, 0.125), 0.006), ((-0.142, 0.015, 0.200), 0.015), ((-0.150, 0.090, 0.260), 0.016), ((-0.138, 0.155, 0.292), 0.004)]
    parts.append(mp.create_part("Way_Plume", _bm_sweep_tube(feather_pts, 10, scale_x=0.35, scale_y=1.4), mats["M_FF_Cloth_CrimsonVelvet"], col, 0.0))
    return parts


def build_foundry_visor(col, mats):
    """3. Desc_Helmet_Welder -> Foundry Smith Hinged Visor."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Leather"], mats["M_FF_EmberGlow"], None, eye_y=-0.125)
    iron, brass, copper, leather = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Copper"], mats["M_FF_Leather"]
    parts.append(mp.create_part(
        "Fnd_Dome",
        _bm_loft_ellipses([
            ((0.0, -0.018, 0.082), 0.124, 0.136, 0.0),
            ((0.0, -0.016, 0.145), 0.128, 0.140, 0.0),
            ((0.0, -0.014, 0.205), 0.106, 0.116, 0.0),
            ((0.0, -0.012, 0.244), 0.045, 0.050, 0.0),
        ], segments=24),
        iron, col, 0.0, sharp_angle_deg=45.0,
    ))
    comb_pts = [((0.0, -0.142, 0.138), 0.012), ((0.0, -0.080, 0.230), 0.016), ((0.0, 0.015, 0.254), 0.016), ((0.0, 0.115, 0.202), 0.013), ((0.0, 0.138, 0.098), 0.010)]
    parts.append(mp.create_part("Fnd_Comb", _bm_sweep_tube(comb_pts, 10, scale_x=0.55, scale_y=1.25), brass, col, 0.0))
    parts.append(mp.create_part(
        "Fnd_VisorPlate",
        _bm_loft_ellipses([
            ((0.0, -0.036, -0.025), 0.118, 0.130, 0.0),
            ((0.0, -0.044,  0.048), 0.126, 0.142, 0.0),
            ((0.0, -0.040,  0.122), 0.124, 0.138, 0.0),
        ], segments=24),
        iron, col, 0.0, sharp_angle_deg=42.0,
    ))
    parts.append(mp.create_part("Fnd_SlitFrame", mp.bm_box((0.0, -0.172, 0.092), (0.146, 0.026, 0.038)), copper, col, 0.003))
    parts.append(mp.create_part("Fnd_SlitGlow", mp.bm_box((0.0, -0.180, 0.092), (0.120, 0.016, 0.016)), mats["M_FF_EmberGlow"], col, 0.001))
    # Forged breather louver ribs & brass rivets below forge sight slit
    for lz in (0.048, 0.026, 0.004):
        parts.append(mp.create_part(f"Fnd_Louver_{lz:.3f}", mp.bm_box((0.0, -0.174, lz), (0.092, 0.016, 0.010)), brass, col, 0.0015))
    for sx in (-0.130, 0.130):
        parts.append(mp.create_part(f"Fnd_Hinge_{sx:+.2f}", mp.bm_cylinder((sx, -0.025, 0.110), 0.026, 0.024, 14, "X"), brass, col, 0.002))
    parts.append(mp.create_part(
        "Fnd_NeckApron",
        _bm_loft_ellipses([
            ((0.0, 0.010, -0.068), 0.142, 0.142, 0.0),
            ((0.0, 0.004,  0.015), 0.126, 0.130, 0.0),
        ], segments=24),
        leather, col, 0.0, sharp_angle_deg=55.0,
    ))
    return parts


def build_guildmaster_crown(col, mats):
    """4. Desc_Helmet_Golden -> Gilded Guildmaster Crown-Helm."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_CrimsonVelvet"], mats["MI_FF_SunGoldGlow"], mats["M_FF_WroughtIron"])
    gold, iron, velvet = mats["M_FF_SunGold"], mats["M_FF_WroughtIron"], mats["M_FF_Cloth_CrimsonVelvet"]
    # Royal iron-and-velvet upper dome cap (sits ABOVE eye line cleanly!)
    parts.append(mp.create_part("Gld_Coif", _bm_sphere_ellipsoid((0.0, -0.014, 0.142), (0.114, 0.126, 0.104), 24, 14), velvet, col, 0.0))
    # Ornate Sun-Gold circlet crown band + sculpted tapered spires with jewel tips
    parts.append(mp.create_part("Gld_Band", mp.bm_tube_ring((0.0, -0.016, 0.168), 0.130, 0.112, 0.042, 28, "Z"), gold, col, 0.0025))
    parts.append(mp.create_part("Gld_BrowRim", mp.bm_tube_ring((0.0, -0.016, 0.144), 0.133, 0.116, 0.014, 28, "Z"), iron, col, 0.0015))
    for k in range(8):
        th = (2.0 * math.pi * k) / 8.0 - math.pi * 0.5
        px = 0.120 * math.cos(th)
        py = -0.016 + 0.128 * math.sin(th)
        h = 0.088 if k == 0 else (0.064 if k in (1, 7) else 0.048)
        parts.append(mp.create_part(f"Gld_Spire_{k}", mp.bm_frustum(0.186, 0.186 + h, 0.017, 0.004, 0.014, 0.004, cx=px, cy=py), gold, col, 0.0015))
        parts.append(mp.create_part(f"Gld_Orb_{k}", _bm_sphere_ellipsoid((px, py, 0.188 + h), (0.009, 0.009, 0.009), 10, 6), gold, col, 0.0))
    parts.append(mp.create_part("Gld_Gem", mp.bm_octa_crystal((0.0, -0.148, 0.180), 0.017, 0.042), mats["MI_FF_RubyBerryGlow"], col, 0.0))
    # Curved royal cheek-guards wrapping smoothly along jaw
    for sign in (-1.0, 1.0):
        ck_pts = [((sign * 0.118, -0.018, 0.148), 0.022), ((sign * 0.116, -0.056, 0.082), 0.024), ((sign * 0.088, -0.105, 0.016), 0.018)]
        parts.append(mp.create_part(f"Gld_Cheek_{sign:+.0f}", _bm_sweep_tube(ck_pts, 10, scale_x=0.45, scale_y=1.4), gold, col, 0.0))
    parts.append(mp.create_part("Gld_Gorget", mp.bm_tube_ring((0.0, -0.010, -0.042), 0.132, 0.104, 0.036, 24, "Z"), iron, col, 0.003))
    return parts


def build_knight_greathelm(col, mats):
    """5. Desc_MechaHelmet -> Ironclad Knight Greathelm."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_WroughtIron"], mats["MI_FF_SunGoldGlow"], None, eye_z=0.102, eye_y=-0.122)
    iron, brass, velvet = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Cloth_CrimsonVelvet"]
    parts.append(mp.create_part(
        "Knt_Shell",
        _bm_loft_ellipses([
            ((0.0, -0.016, -0.042), 0.128, 0.144, 0.0),
            ((0.0, -0.024,  0.035), 0.122, 0.152, 0.0),
            ((0.0, -0.026,  0.115), 0.124, 0.154, 0.0),
            ((0.0, -0.020,  0.195), 0.120, 0.142, 0.0),
            ((0.0, -0.014,  0.240), 0.095, 0.110, 0.0),
            ((0.0, -0.012,  0.252), 0.042, 0.048, 0.0),
        ], segments=20),
        iron, col, 0.0, sharp_angle_deg=35.0,
    ))
    parts.append(mp.create_part("Knt_SlitRecess", mp.bm_box((0.0, -0.174, 0.102), (0.148, 0.018, 0.020)), mats["M_FF_PortVoid"], col, 0.001))
    parts.append(mp.create_part("Knt_CrossV", mp.bm_box((0.0, -0.178, 0.088), (0.024, 0.022, 0.222)), brass, col, 0.003))
    parts.append(mp.create_part("Knt_CrossH", mp.bm_box((0.0, -0.176, 0.102), (0.178, 0.024, 0.032)), brass, col, 0.003))
    parts.append(mp.create_part("Knt_CrownBand", mp.bm_tube_ring((0.0, -0.018, 0.195), 0.130, 0.116, 0.022, 20, "Z"), brass, col, 0.002))
    # Twin rows of dark breathing slits on lower cheek plates
    for sx in (-0.058, -0.036, 0.036, 0.058):
        for sz in (0.020, 0.046):
            parts.append(mp.create_part(f"Knt_Vent_{sx:+.2f}_{sz:.2f}", mp.bm_cylinder((sx, -0.168, sz), 0.008, 0.018, 8, "Y"), mats["M_FF_PortVoid"], col, 0.0))
    # Smooth sweeping crimson knight crest plume
    parts.append(mp.create_part("Knt_CrestBase", mp.bm_box((0.0, -0.010, 0.254), (0.032, 0.155, 0.024)), brass, col, 0.003))
    crest_pts = [((0.0, -0.095, 0.272), 0.022), ((0.0, -0.015, 0.312), 0.032), ((0.0, 0.080, 0.296), 0.030), ((0.0, 0.155, 0.225), 0.022), ((0.0, 0.182, 0.130), 0.010)]
    parts.append(mp.create_part("Knt_Plume", _bm_sweep_tube(crest_pts, 12, scale_x=0.48, scale_y=1.35), velvet, col, 0.0))
    return parts


def build_archmage_hat(col, mats):
    """6. Desc_Helmet_Neon -> Archmage Runed Pointed Hat."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_ArcaneIndigo"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_Cloth_ArcaneIndigo"])
    indigo, gold, cyan = mats["M_FF_Cloth_ArcaneIndigo"], mats["M_FF_SunGold"], mats["MI_FF_ArcaneCyanGlow"]
    parts.append(mp.create_part(
        "Arc_Brim",
        _bm_loft_ellipses([
            ((0.0, -0.015, 0.146), 0.242, 0.256, 4.0),
            ((0.0, -0.015, 0.165), 0.236, 0.250, 4.0),
            ((0.0, -0.015, 0.172), 0.116, 0.126, 2.0),
        ], segments=32, fold_amp=0.022, fold_freq=4),
        indigo, col, 0.0, sharp_angle_deg=55.0,
    ))
    cone_rings = [
        ((0.000, -0.015, 0.166), 0.116, 0.126, 0.0),
        ((0.005, -0.005, 0.238), 0.092, 0.100, 8.0),
        ((0.014,  0.022, 0.312), 0.068, 0.074, 18.0),
        ((0.028,  0.070, 0.378), 0.044, 0.048, 32.0),
        ((0.045,  0.130, 0.422), 0.022, 0.024, 48.0),
        ((0.056,  0.178, 0.415), 0.008, 0.008, 65.0),
    ]
    parts.append(mp.create_part("Arc_Cone", _bm_loft_ellipses(cone_rings, 28, fold_amp=0.025, fold_freq=5), indigo, col, 0.0, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Arc_Band", mp.bm_tube_ring((0.0, -0.012, 0.184), 0.120, 0.106, 0.030, 28, "Z"), gold, col, 0.002))
    parts.append(mp.create_part("Arc_Buckle", mp.bm_box((0.0, -0.132, 0.188), (0.046, 0.018, 0.040)), gold, col, 0.003))
    parts.append(mp.create_part("Arc_RuneGem", mp.bm_octa_crystal((0.0, -0.142, 0.188), 0.014, 0.034), cyan, col, 0.0))
    parts.append(mp.create_part("Arc_BrimRune", mp.bm_tube_ring((0.0, -0.015, 0.156), 0.246, 0.236, 0.010, 32, "Z"), cyan, col, 0.0))
    parts.append(mp.create_part("Arc_TipStar", mp.bm_octa_crystal((0.060, 0.188, 0.412), 0.014, 0.032), cyan, col, 0.0))
    return parts


def build_tankard_cap(col, mats):
    """7. Desc_Helmet_Coffee -> Tavernkeeper Tankard Cap (nod to Coffee Helmet!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Leather"], mats["MI_FF_SunGoldGlow"], mats["M_FF_Cloth_CharcoalWool"])
    oak, brass, leather, foam = mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["M_FF_Leather"], mats["M_FF_Cloth_CreamFur"]
    # Fitted leather skullcap helmet sitting cleanly ABOVE eye-line so glowing eyes & face-wrap show!
    parts.append(mp.create_part(
        "Tnk_Cap",
        _bm_loft_ellipses([
            ((0.0, -0.016, 0.128), 0.124, 0.136, 0.0),
            ((0.0, -0.016, 0.188), 0.118, 0.128, 0.0),
            ((0.0, -0.016, 0.235), 0.082, 0.090, 0.0),
            ((0.0, -0.016, 0.252), 0.032, 0.036, 0.0),
        ], segments=26),
        leather, col, 0.0, sharp_angle_deg=55.0,
    ))
    parts.append(mp.create_part("Tnk_Band", mp.bm_tube_ring((0.0, -0.016, 0.138), 0.132, 0.116, 0.026, 26, "Z"), brass, col, 0.002))
    # Front leather bill / brim above eyes
    parts.append(mp.create_part("Tnk_Brim", mp.bm_box((0.0, -0.146, 0.130), (0.148, 0.056, 0.014)), leather, col, 0.003))
    for sx in (-0.158, 0.158):
        parts.append(mp.create_part(f"Tnk_Mount_{sx:+.2f}", mp.bm_box((sx * 0.80, -0.016, 0.144), (0.048, 0.036, 0.024)), brass, col, 0.002))
        parts.append(mp.create_part(f"Tnk_Mug_{sx:+.2f}", mp.bm_frustum(0.118, 0.228, 0.044, 0.037, 0.044, 0.037, cx=sx, cy=-0.016), oak, col, 0.002))
        for hz in (0.138, 0.206):
            parts.append(mp.create_part(f"Tnk_Hoop_{sx:+.2f}_{hz:.2f}", mp.bm_tube_ring((sx, -0.016, hz), 0.046, 0.038, 0.014, 18, "Z"), brass, col, 0.0015))
        parts.append(mp.create_part(f"Tnk_Foam_{sx:+.2f}", _bm_sphere_ellipsoid((sx, -0.016, 0.232), (0.040, 0.040, 0.022), 16, 8), foam, col, 0.0))
        sign = 1.0 if sx > 0 else -1.0
        tube_pts = [((sx, -0.016, 0.222), 0.006), ((sx, -0.072, 0.242), 0.006), ((sx * 0.68, -0.138, 0.132), 0.006), ((sign * 0.032, -0.146, 0.044), 0.006)]
        parts.append(mp.create_part(f"Tnk_Straw_{sx:+.2f}", _bm_sweep_tube(tube_pts, 10), mats["M_FF_Copper"], col, 0.0))
    return parts


def build_hound_hood(col, mats):
    """8. Desc_Helmet_Dogo -> Lizard-Hound Leather Hood (nod to Doggo Helmet!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Leather"], mats["MI_FF_SunGoldGlow"], mats["M_FF_Leather"])
    parts += _add_pointed_hood_shell(col, mats["M_FF_Leather"], mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_Brass"], tail_len=0.14, tail_drop=0.05, prefix="Hnd")
    for sign in (-1.0, 1.0):
        ear_pts = [
            ((sign * 0.088, -0.020, 0.195), 0.030),
            ((sign * 0.148, -0.028, 0.228), 0.034),
            ((sign * 0.195, -0.035, 0.188), 0.030),
            ((sign * 0.210, -0.040, 0.125), 0.022),
            ((sign * 0.204, -0.042, 0.082), 0.010),
        ]
        parts.append(mp.create_part(f"Hnd_Ear_{sign:+.0f}", _bm_sweep_tube(ear_pts, 12, scale_x=0.65, scale_y=1.25), mats["M_FF_Leather"], col, 0.0))
    for i, (cy, cz) in enumerate([(-0.080, 0.226), (-0.015, 0.242), (0.052, 0.228), (0.112, 0.192)]):
        parts.append(mp.create_part(f"Hnd_Spine_{i}", mp.bm_frustum(cz, cz + 0.048, 0.014, 0.004, 0.022, 0.005, cx=0.0, cy=cy), mats["M_FF_Cloth_CrimsonVelvet"], col, 0.0015))
    return parts


def build_familiar_cat_hood(col, mats):
    """9. Desc_Helmet_Neko -> Arcane Familiar Cat-Hood (nod to Neko Helmet!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_ArcaneIndigo"], mats["MI_FF_AstralVioletGlow"], mats["M_FF_Cloth_CharcoalWool"])
    parts += _add_pointed_hood_shell(col, mats["M_FF_Cloth_ArcaneIndigo"], mats["M_FF_SunGold"], mats["M_FF_SunGold"], tail_len=0.14, tail_drop=0.05, prefix="Cat")
    for sign in (-1.0, 1.0):
        ear_rings = [
            ((sign * 0.072, -0.025, 0.195), 0.038, 0.030, 0.0),
            ((sign * 0.095, -0.028, 0.248), 0.028, 0.022, 0.0),
            ((sign * 0.114, -0.030, 0.298), 0.014, 0.012, 0.0),
            ((sign * 0.122, -0.030, 0.322), 0.004, 0.004, 0.0),
        ]
        parts.append(mp.create_part(f"Cat_Ear_{sign:+.0f}", _bm_loft_ellipses(ear_rings, 14), mats["M_FF_Cloth_ArcaneIndigo"], col, 0.0))
        inner_rings = [
            ((sign * 0.076, -0.042, 0.205), 0.022, 0.012, 0.0),
            ((sign * 0.104, -0.042, 0.278), 0.008, 0.006, 0.0),
        ]
        parts.append(mp.create_part(f"Cat_EarIn_{sign:+.0f}", _bm_loft_ellipses(inner_rings, 12), mats["M_FF_SunGold"], col, 0.0))
    parts.append(mp.create_part("Cat_BrowGem", mp.bm_octa_crystal((0.0, -0.148, 0.168), 0.016, 0.036), mats["MI_FF_AstralVioletGlow"], col, 0.0))
    return parts


def build_solstice_hood(col, mats):
    """10. Desc_Helmet_Ficsmas -> Frosttide Solstice Hood (nod to FICSMAS!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_CreamFur"], mats["MI_FF_SunGoldGlow"], mats["M_FF_Cloth_CrimsonVelvet"])
    velvet, fur, gold = mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_Cloth_CreamFur"], mats["M_FF_SunGold"]
    parts += _add_pointed_hood_shell(col, velvet, fur, gold, tail_len=0.32, tail_drop=0.14, prefix="Sol")
    parts.append(mp.create_part("Sol_FurRuff", mp.bm_tube_ring((0.0, -0.010, -0.038), 0.146, 0.106, 0.044, 24, "Z"), fur, col, 0.0))
    parts.append(mp.create_part("Sol_Pom", _bm_sphere_ellipsoid((0.0, 0.440, -0.045), (0.040, 0.040, 0.040), 16, 10), fur, col, 0.0))
    parts.append(mp.create_part("Sol_Bell", _bm_sphere_ellipsoid((0.0, 0.440, -0.088), (0.022, 0.022, 0.024), 14, 8), gold, col, 0.0))
    parts.append(mp.create_part("Sol_Holly", mp.bm_box((0.056, -0.148, 0.172), (0.042, 0.014, 0.022)), mats["MI_FF_EmeraldRuneGlow"], col, 0.002))
    parts.append(mp.create_part("Sol_Berry", _bm_sphere_ellipsoid((0.056, -0.156, 0.172), (0.012, 0.012, 0.012), 10, 6), mats["MI_FF_RubyBerryGlow"], col, 0.0))
    return parts


def build_envoy_scarf(col, mats):
    """11. Desc_Helmet_Scarf -> Guild Envoy Silk Scarf & Circlet (nod to Scarf!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_CrimsonVelvet"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_Cloth_CrimsonVelvet"])
    velvet, gold, cream = mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_SunGold"], mats["M_FF_Cloth_CreamFur"]
    parts.append(mp.create_part(
        "Env_Wrap",
        _bm_loft_ellipses([
            ((0.0, -0.018, 0.115), 0.122, 0.132, 0.0),
            ((0.0, -0.016, 0.165), 0.132, 0.144, 0.0),
            ((0.0, -0.014, 0.218), 0.114, 0.124, 0.0),
            ((0.0, -0.012, 0.246), 0.058, 0.064, 0.0),
        ], segments=28, fold_amp=0.032, fold_freq=8),
        velvet, col, 0.0, sharp_angle_deg=55.0,
    ))
    for sz, rr in [(-0.044, 0.138), (-0.012, 0.130), (0.018, 0.118)]:
        parts.append(mp.create_part(f"Env_Coil_{sz:.2f}", mp.bm_tube_ring((0.0, -0.012, sz), rr, rr - 0.026, 0.032, 26, "Z"), cream if sz < -0.03 else velvet, col, 0.0))
    tail_pts = [((0.035, 0.112, -0.015), 0.036), ((0.052, 0.155, -0.095), 0.040), ((0.062, 0.175, -0.190), 0.034), ((0.065, 0.180, -0.260), 0.020)]
    parts.append(mp.create_part("Env_Tail", _bm_sweep_tube(tail_pts, 12, scale_x=1.4, scale_y=0.35), velvet, col, 0.0))
    parts.append(mp.create_part("Env_Circlet", mp.bm_tube_ring((0.0, -0.018, 0.162), 0.138, 0.126, 0.022, 28, "Z"), gold, col, 0.002))
    parts.append(mp.create_part("Env_Brooch", mp.bm_octa_crystal((0.0, -0.156, 0.164), 0.016, 0.038), mats["MI_FF_ArcaneCyanGlow"], col, 0.0))
    return parts


def build_dragon_horn_helm(col, mats):
    """12. Desc_Helmet_Bobble -> Dragon-Horned Trophy Helm."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_WroughtIron"], mats["M_FF_EmberGlow"], mats["M_FF_WroughtIron"])
    iron, brass, ivory, ember = mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Cloth_CreamFur"], mats["M_FF_EmberGlow"]
    parts.append(mp.create_part(
        "Drg_Bowl",
        _bm_loft_ellipses([
            ((0.0, -0.020, 0.095), 0.124, 0.138, 0.0),
            ((0.0, -0.018, 0.150), 0.128, 0.142, 0.0),
            ((0.0, -0.014, 0.214), 0.104, 0.116, 0.0),
            ((0.0, -0.010, 0.254), 0.042, 0.048, 0.0),
        ], segments=24),
        iron, col, 0.0, sharp_angle_deg=42.0,
    ))
    parts.append(mp.create_part("Drg_Brow", mp.bm_box((0.0, -0.150, 0.132), (0.198, 0.034, 0.030)), brass, col, 0.003))
    parts.append(mp.create_part("Drg_Nasal", mp.bm_box((0.0, -0.158, 0.072), (0.024, 0.022, 0.124)), brass, col, 0.002))
    parts.append(mp.create_part("Drg_Rune", mp.bm_octa_crystal((0.0, -0.166, 0.152), 0.015, 0.038), ember, col, 0.0))
    for sign in (-1.0, 1.0):
        parts.append(mp.create_part(f"Drg_Socket_{sign:+.0f}", mp.bm_cylinder((sign * 0.118, -0.022, 0.168), 0.036, 0.028, 14, "X"), brass, col, 0.002))
        horn_pts = [
            ((sign * 0.118, -0.022, 0.168), 0.034),
            ((sign * 0.188, -0.016, 0.194), 0.029),
            ((sign * 0.246,  0.014, 0.250), 0.023),
            ((sign * 0.266,  0.056, 0.324), 0.016),
            ((sign * 0.248,  0.088, 0.388), 0.009),
            ((sign * 0.224,  0.098, 0.422), 0.003),
        ]
        parts.append(mp.create_part(f"Drg_Horn_{sign:+.0f}", _bm_sweep_tube(horn_pts, 14, rib_amp=0.055), ivory, col, 0.0))
    return parts


def build_founder_crest(col, mats):
    """13. Desc_Helmet_Alpha -> First Founder Mithril Crest (nod to Alpha!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_MithrilSteel"], mats["MI_FF_CelestialStarlightGlow"], mats["M_FF_MithrilSteel"])
    mithril, gold, star = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["MI_FF_CelestialStarlightGlow"]
    parts.append(mp.create_part(
        "FndM_Sallet",
        _bm_loft_ellipses([
            ((0.0,  0.015, 0.095), 0.124, 0.168, -12.0),
            ((0.0, -0.010, 0.145), 0.126, 0.152, -4.0),
            ((0.0, -0.014, 0.208), 0.104, 0.120, 0.0),
            ((0.0, -0.014, 0.250), 0.044, 0.052, 0.0),
        ], segments=26),
        mithril, col, 0.0, sharp_angle_deg=42.0,
    ))
    for sign in (-1.0, 1.0):
        for k, (dz, dy, scale) in enumerate([(0.00, 0.00, 1.0), (0.032, 0.025, 0.85), (0.062, 0.050, 0.68)]):
            w_pts = [
                ((sign * 0.124, -0.012 + dy * 0.3, 0.140 + dz * 0.4), 0.015 * scale),
                ((sign * 0.172,  0.055 + dy,       0.200 + dz),       0.017 * scale),
                ((sign * 0.194,  0.148 + dy * 1.2, 0.272 + dz * 1.1), 0.005 * scale),
            ]
            parts.append(mp.create_part(f"FndM_Wing_{sign:+.0f}_{k}", _bm_sweep_tube(w_pts, 10, scale_x=0.45, scale_y=1.45), gold, col, 0.0))
    crest_pts = [((0.0, -0.140, 0.172), 0.014), ((0.0, -0.045, 0.272), 0.020), ((0.0, 0.065, 0.278), 0.018), ((0.0, 0.155, 0.198), 0.010)]
    parts.append(mp.create_part("FndM_Crest", _bm_sweep_tube(crest_pts, 10, scale_x=0.45, scale_y=1.35), gold, col, 0.0))
    parts.append(mp.create_part("FndM_Star", mp.bm_octa_crystal((0.0, -0.150, 0.172), 0.016, 0.038), star, col, 0.0))
    return parts


def build_scholar_circlet(col, mats):
    """14. Desc_Helmet_Beta -> Collegium Scholar Circlet & Hood (nod to Beta!)."""
    parts = _add_base_inner_head(col, mats, mats["M_FF_Cloth_CrimsonVelvet"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_Cloth_CharcoalWool"])
    velvet, brass, gold, cyan = mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_Brass"], mats["M_FF_SunGold"], mats["MI_FF_ArcaneCyanGlow"]
    parts.append(mp.create_part(
        "Sch_Beret",
        _bm_loft_ellipses([
            ((0.0, -0.016, 0.148), 0.124, 0.134, 0.0),
            ((0.014, -0.010, 0.192), 0.172, 0.178, -5.0),
            ((0.020, -0.006, 0.232), 0.160, 0.166, -8.0),
            ((0.018, -0.003, 0.256), 0.098, 0.104, -8.0),
            ((0.016, -0.002, 0.264), 0.036, 0.038, -8.0),
        ], segments=32, fold_amp=0.025, fold_freq=7),
        velvet, col, 0.0, sharp_angle_deg=55.0,
    ))
    parts.append(mp.create_part("Sch_Circlet", mp.bm_tube_ring((0.0, -0.016, 0.152), 0.134, 0.120, 0.024, 28, "Z"), brass, col, 0.002))
    parts.append(mp.create_part("Sch_MonoArm", mp.bm_beam((-0.115, -0.048, 0.148), (-0.048, -0.138, 0.095), 0.010, 0.010), gold, col, 0.001))
    parts.append(mp.create_part("Sch_MonoRim", mp.bm_tube_ring((-0.042, -0.142, 0.095), 0.034, 0.025, 0.018, 20, "Y"), gold, col, 0.0015))
    parts.append(mp.create_part("Sch_MonoLens", mp.bm_cylinder((-0.042, -0.144, 0.095), 0.026, 0.008, 18, "Y"), cyan, col, 0.0))
    parts.append(mp.create_part("Sch_Arc", mp.bm_torus_tilted((0.088, -0.042, 0.185), 0.048, 0.007, (0.35, 0.65, 0.0), 22, 10), gold, col, 0.0))
    return parts


HELMET_REGISTRY = [
    ("ApprenticeHood",  "Desc_Helmet_Default",  build_apprentice_hood),
    ("WayfarerGoggles", "Desc_Helmet_Scout",    build_wayfarer_goggles),
    ("FoundryVisor",    "Desc_Helmet_Welder",   build_foundry_visor),
    ("GuildmasterCrown","Desc_Helmet_Golden",   build_guildmaster_crown),
    ("KnightGreathelm", "Desc_MechaHelmet",     build_knight_greathelm),
    ("ArchmageHat",     "Desc_Helmet_Neon",     build_archmage_hat),
    ("TankardCap",      "Desc_Helmet_Coffee",   build_tankard_cap),
    ("HoundHood",       "Desc_Helmet_Dogo",     build_hound_hood),
    ("FamiliarCatHood", "Desc_Helmet_Neko",     build_familiar_cat_hood),
    ("SolsticeHood",    "Desc_Helmet_Ficsmas",  build_solstice_hood),
    ("EnvoyScarf",      "Desc_Helmet_Scarf",    build_envoy_scarf),
    ("DragonHornHelm",  "Desc_Helmet_Bobble",   build_dragon_horn_helm),
    ("FounderCrest",    "Desc_Helmet_Alpha",    build_founder_crest),
    ("ScholarCirclet",  "Desc_Helmet_Beta",     build_scholar_circlet),
]


# ---------------------------------------------------------------------------
# Export, Icon Render & QA Panel Render
# ---------------------------------------------------------------------------
def _setup_studio_world(transparent: bool) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.get("Helm_World") or bpy.data.worlds.new("Helm_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.050, 0.062, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    for name, loc, energy, size in [
        ("H_Key", Vector((0.85, -1.15, 0.95)), 110.0, 0.65),
        ("H_Fill", Vector((-1.05, -0.75, 0.55)), 48.0, 0.90),
        ("H_Rim", Vector((0.20, 1.10, 0.90)), 75.0, 0.65),
    ]:
        l_obj = bpy.data.objects.get(name)
        if not l_obj:
            ld = bpy.data.lights.new(name, type="AREA")
            l_obj = bpy.data.objects.new(name, ld)
            bpy.context.scene.collection.objects.link(l_obj)
        l_obj.data.energy = energy
        l_obj.data.size = size
        l_obj.location = loc
        l_obj.rotation_euler = (Vector((0.0, -0.02, 0.11)) - loc).to_track_quat("-Z", "Y").to_euler()


def _bbox_center_radius(obj: bpy.types.Object) -> tuple[Vector, float]:
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) * 0.5
    rad = max((p - c).length for p in pts)
    return c, max(rad, 0.14)


def _render_helmet_views(key: str, mesh_obj: bpy.types.Object) -> tuple[Image.Image, Image.Image]:
    scene = bpy.context.scene
    cam_obj = bpy.data.objects.get("H_Cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("H_Cam")
        cam_obj = bpy.data.objects.new("H_Cam", cd)
        bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.data.lens = 58.0

    c, rad = _bbox_center_radius(mesh_obj)
    dist = rad * 4.35

    # 1. Transparent 512px + 256px Wardrobe Icon (hero 3/4 front)
    _setup_studio_world(transparent=True)
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    hero_dir = Vector((0.52, -0.82, 0.24)).normalized()
    cam_obj.location = c + hero_dir * dist
    cam_obj.rotation_euler = (c - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    icon512 = ICON_DIR / f"T_Icon_Helmet_{key}_512.png"
    icon256 = ICON_DIR / f"T_Icon_Helmet_{key}_256.png"
    scene.render.filepath = str(icon512)
    bpy.ops.render.render(write_still=True)
    Image.open(icon512).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS).save(icon256, optimize=True)

    # 2. Neutral-backdrop QA Front 3/4 + Rear 3/4 (384x384 panels)
    _setup_studio_world(transparent=False)
    scene.render.resolution_x = 384
    scene.render.resolution_y = 384
    tmp_f = Path(f"/tmp/qa_helm_{key}_f.png")
    scene.render.filepath = str(tmp_f)
    bpy.ops.render.render(write_still=True)
    im_f = Image.open(tmp_f).convert("RGB")

    rear_dir = Vector((-0.55, 0.80, 0.26)).normalized()
    cam_obj.location = c + rear_dir * dist
    cam_obj.rotation_euler = (c - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    tmp_r = Path(f"/tmp/qa_helm_{key}_r.png")
    scene.render.filepath = str(tmp_r)
    bpy.ops.render.render(write_still=True)
    im_r = Image.open(tmp_r).convert("RGB")
    return im_f, im_r


def _build_one(key: str, builder_fn) -> tuple[Image.Image, Image.Image, int]:
    col, mats = _setup_scene()
    parts = builder_fn(col, mats)

    # Apply crisp box UV with high texel density for close-up headgear + WeightedNormal
    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=1.55)
        mp.apply_weighted_normals(obj)

    # Join into single clean SM_FF_Helmet_<Key> mesh preserving all material slots!
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    hero = bpy.context.view_layer.objects.active
    hero.name = f"SM_FF_Helmet_{key}"
    hero.data.name = hero.name
    tris = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)

    # Save .blend and export UE5 FBX via toolkit (axis_forward="X", axis_up="Z")
    blend_path = BLEND_DIR / f"SM_FF_Helmet_{key}.blend"
    fbx_path = EXPORT_DIR / f"SM_FF_Helmet_{key}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        colors_type="LINEAR",
        axis_forward="X",
        axis_up="Z",
    )

    im_f, im_r = _render_helmet_views(key, hero)
    mat_names = [m.name for m in hero.data.materials if m]
    print(f"[OK] SM_FF_Helmet_{key:18s} tris={tris:5d} mats={mat_names}")
    return im_f, im_r, tris


def _save_qa_grid(items: list[tuple[str, Image.Image, Image.Image]], out_path: Path) -> None:
    pw, ph = 384, 384
    cols = 2  # front + rear side-by-side per helmet, stacked vertically in 2 meta-columns? Or 7 rows x 2 cols -> 768x2688? Better: 4 cols x 4 rows (each helmet = 2 panels)
    # 7 helmets: 2 rows x 4 pairs -> clean landscape 1536x1536 or 4 pairs wide!
    # Let's do 4 helmets on top row (each pair 384+384 -> shrink to 280x280 so 4 pairs = 2240 wide? Even cleaner: 2 columns of helmet pairs x 4 rows = 1536x1536!)
    grid_w = pw * 4
    rows = (len(items) + 1) // 2
    grid_h = ph * rows
    sheet = Image.new("RGB", (grid_w, grid_h), (32, 35, 42))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im_f, im_r) in enumerate(items):
        row = idx // 2
        col = (idx % 2) * 2
        x0 = col * pw
        y0 = row * ph
        sheet.paste(im_f, (x0, y0))
        sheet.paste(im_r, (x0 + pw, y0))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 230, y0 + 30], fill=(18, 20, 26))
        draw.text((x0 + 12, y0 + 12), label, fill=(240, 225, 190))
    sheet.save(out_path, optimize=True)
    print(f"[OK] Saved QA contact sheet -> {out_path}")


def main() -> None:
    results = []
    for key, _desc, fn in HELMET_REGISTRY:
        im_f, im_r, _tris = _build_one(key, fn)
        results.append((key, im_f, im_r))
    _save_qa_grid(results[:7], QA_DIR / "QA_Helmets_Set1.png")
    _save_qa_grid(results[7:], QA_DIR / "QA_Helmets_Set2.png")
    print("[DONE] All 14 Phase 2 Wardrobe helmets built, exported & rendered!")


if __name__ == "__main__":
    main()
