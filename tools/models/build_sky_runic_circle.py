#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Celestial Runic Sky Circle
(replaces vanilla BP_ProjectAssembly_C orbital station across Phases 0-5):
  1. SM_FF_SkyRune_Stage0_Seed        (r=0.55m -> ~7.0 km sky dia)
  2. SM_FF_SkyRune_Stage1_Hexagram    (r=0.90m -> ~11.4 km sky dia)
  3. SM_FF_SkyRune_Stage2_Astrolabe   (r=1.28m -> ~16.3 km sky dia)
  4. SM_FF_SkyRune_Stage3_StarWeb     (r=1.65m -> ~21.0 km sky dia)
  5. SM_FF_SkyRune_Stage4_GyroRings   (r=1.92m -> ~24.4 km sky dia)
  6. SM_FF_SkyRune_Stage4_Vortex      (r=1.15m -> ~14.6 km radial CisternGas disc)
  7. SM_FF_SkyRune_Stage5_Crown       (r=2.25m -> ~28.6 km sky dia)
  8. SM_FF_SkyRune_ImpactFlare       (r=1.85m -> ~23.5 km radial strike bloom)

All meshes are authored at BP_ProjectAssembly unit scale (x6350 in sky),
XY-centered at (0,0), Z=0 orbital plane, zero UCX collision, <= 6,000 tris each,
reusing strictly existing M_FF_* / MI_FF_* shaders (0 new ShaderMapHashes).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_sky_runic_circle.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "sky_rune"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"

SKY_LIGHTS = [
    ("Studio_Key_Light", Vector((4.5, -5.0, 6.0)), 620.0, 2.5),
    ("Studio_Fill_Light", Vector((-4.5, -3.5, -4.5)), 420.0, 3.5),
    ("Studio_Rim_Light", Vector((-3.0, 4.5, 4.8)), 400.0, 2.8),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.008,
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


def _finalize_sky_mesh(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_dist: float,
    limit: int = 6000,
) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector((0.0, -cam_dist * 0.55, -cam_dist)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SKY_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=38.0,
        texels_per_meter=1.2,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _bm_tilted_ring(
    center: tuple[float, float, float],
    r_out: float,
    r_in: float,
    depth: float,
    rot_deg: tuple[float, float, float],
    segs: int = 36,
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_out, r_in, depth, segs, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_octa_pylon(center: tuple[float, float, float], r: float, h: float) -> bmesh.types.BMesh:
    bm = mp.bm_octa_crystal((0.0, 0.0, 0.0), r, h)
    # Symmetrize above & below Z=0 so pylon reads from sky & horizon angles
    bm_bot = mp.bm_octa_crystal((0.0, 0.0, 0.0), r, h)
    bmesh.ops.transform(bm_bot, matrix=Matrix.Rotation(math.pi, 4, "X"), verts=bm_bot.verts)
    tmp_mesh = bpy.data.meshes.new("_tmp_pylon")
    bm_bot.to_mesh(tmp_mesh)
    bm_bot.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    return bm


def _add_polygon_ring_bars(
    parts: list[bpy.types.Object],
    prefix: str,
    sides: int,
    radius: float,
    width: float,
    height: float,
    angle_offset_deg: float,
    z_offset: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.004,
) -> None:
    """Place wide flat-profile geometric polygon chord bars around a circle with clean corner overlaps."""
    for i in range(sides):
        a0 = math.radians(angle_offset_deg + i * (360.0 / sides))
        a1 = math.radians(angle_offset_deg + (i + 1) * (360.0 / sides))
        p0 = Vector((radius * math.cos(a0), radius * math.sin(a0), z_offset))
        p1 = Vector((radius * math.cos(a1), radius * math.sin(a1), z_offset))
        # Extend slightly past corners so vertices miter cleanly with zero gaps
        dir_v = (p1 - p0).normalized()
        pa = tuple(p0 - dir_v * (width * 0.35))
        pb = tuple(p1 + dir_v * (width * 0.35))
        parts.append(_p(f"{prefix}_{i}", mp.bm_beam(pa, pb, width, height), mat, col, bevel=bevel))


def build_stage0_seed() -> None:
    """SM_FF_SkyRune_Stage0_Seed (r=0.55m -> ~7.0 km sky dia)."""
    col, m = _setup_scene()
    gold, basalt, star, gold_g, cyan_g = (
        m["M_FF_SunGold"],
        m["M_FF_DarkBasalt"],
        m["MI_FF_CelestialStarlightGlow"],
        m["MI_FF_SunGoldGlow"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("S0_OuterGoldRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.55, 0.45, 0.075, 36, "Z"), gold, col, 0.008))
    parts.append(_p("S0_AnchorBasalt", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.44, 0.39, 0.095, 36, "Z"), basalt, col, 0.006))
    parts.append(_p("S0_StarInnerRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.37, 0.29, 0.055, 32, "Z"), star, col, 0.004))

    # 4 cardinal diamond-chevron glyphs protruding inside and outside the anchor ring
    for k in range(4):
        ang = math.radians(k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        gx, gy = 0.46 * ca, 0.46 * sa
        parts.append(_p(
            f"S0_Glyph_{k}",
            mp.bm_box((gx, gy, 0.0), (0.14, 0.14, 0.090), rot_deg=(0.0, 0.0, math.degrees(ang) + 45.0)),
            gold_g,
            col,
            0.005,
        ))
        parts.append(_p(
            f"S0_GlyphBar_{k}",
            mp.bm_beam((0.18 * ca, 0.18 * sa, 0.0), (0.31 * ca, 0.31 * sa, 0.0), 0.055, 0.055),
            gold_g,
            col,
            0.003,
        ))

    # Central pulsing focal eye (octagonal basalt bezel + luminous cyan star-core)
    parts.append(_p("S0_EyeBezel", mp.bm_cylinder((0.0, 0.0, 0.0), 0.16, 0.075, 8, "Z"), basalt, col, 0.006))
    parts.append(_p("S0_EyeCore", mp.bm_cylinder((0.0, 0.0, 0.0), 0.12, 0.105, 8, "Z"), cyan_g, col, 0.005))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage0_Seed", parts, col, basalt, cam_dist=1.85)


def build_stage1_hexagram() -> None:
    """SM_FF_SkyRune_Stage1_Hexagram (r=0.90m -> ~11.4 km sky dia)."""
    col, m = _setup_scene()
    gold, gold_g, cyan_g, basalt = (
        m["M_FF_SunGold"],
        m["MI_FF_SunGoldGlow"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("S1_OuterBand", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.90, 0.79, 0.075, 42, "Z"), gold, col, 0.008))

    # 24 proud engraved perimeter rune blocks (Z proud by +-0.015m -> zero Z-fighting)
    for k in range(24):
        deg = k * 15.0
        th = math.radians(deg)
        parts.append(_p(
            f"S1_RuneBlock_{k}",
            mp.bm_box((0.845 * math.cos(th), 0.845 * math.sin(th), 0.0), (0.060, 0.052, 0.105), rot_deg=(0.0, 0.0, deg)),
            gold_g,
            col,
            0.003,
        ))

    # Inscribed sacred 6-pointed hexagram (2 overlapping triangles at offset Z to avoid coplanar overlap)
    _add_polygon_ring_bars(parts, "S1_TriA", 3, 0.78, 0.062, 0.048, 0.0, 0.012, gold_g, col, 0.004)
    _add_polygon_ring_bars(parts, "S1_TriB", 3, 0.78, 0.062, 0.048, 60.0, -0.012, gold_g, col, 0.004)

    # 6 corner medallions with dark basalt bezels & luminous cyan cores
    for k in range(6):
        deg = k * 60.0
        th = math.radians(deg)
        cx, cy = 0.78 * math.cos(th), 0.78 * math.sin(th)
        parts.append(_p(f"S1_CornerBezel_{k}", mp.bm_cylinder((cx, cy, 0.0), 0.088, 0.082, 6, "Z"), basalt, col, 0.005))
        parts.append(_p(f"S1_CornerCore_{k}", mp.bm_cylinder((cx, cy, 0.0), 0.062, 0.108, 6, "Z"), cyan_g, col, 0.004))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage1_Hexagram", parts, col, gold, cam_dist=2.85)


def build_stage2_astrolabe() -> None:
    """SM_FF_SkyRune_Stage2_Astrolabe (r=1.28m -> ~16.3 km sky dia)."""
    col, m = _setup_scene()
    brass, gold, cyan_g, gold_g = (
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_SunGoldGlow"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("S2_AstrolabeGear", mp.bm_spur_gear((0.0, 0.0, 0.0), 1.15, 1.24, 1.285, 0.075, 24, "Z"), brass, col, 0.0))
    parts.append(_p("S2_InnerRim", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.14, 1.07, 0.095, 36, "Z"), gold, col, 0.006))

    for k in range(12):
        deg = k * 30.0
        th = math.radians(deg)
        ca, sa = math.cos(th), math.sin(th)
        # 12 radial ley-spokes linking Phase 1 outer ring to Astrolabe ring
        parts.append(_p(
            f"S2_Spoke_{k}",
            mp.bm_beam((0.91 * ca, 0.91 * sa, 0.0), (1.11 * ca, 1.11 * sa, 0.0), 0.055, 0.052),
            cyan_g,
            col,
            0.0,
        ))
        # Zodiacal bracket + constellation pip at staggered angles
        th_mid = math.radians(deg + 15.0)
        parts.append(_p(
            f"S2_ZodiacBracket_{k}",
            mp.bm_box((1.03 * math.cos(th_mid), 1.03 * math.sin(th_mid), 0.0), (0.065, 0.24, 0.088), rot_deg=(0.0, 0.0, deg + 15.0)),
            gold,
            col,
            0.003,
        ))
        parts.append(_p(
            f"S2_Pip_{k}",
            mp.bm_cylinder((1.19 * ca, 1.19 * sa, 0.0), 0.048, 0.115, 6, "Z"),
            gold_g,
            col,
            0.0,
        ))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage2_Astrolabe", parts, col, brass, cam_dist=4.00)


def build_stage3_starweb() -> None:
    """SM_FF_SkyRune_Stage3_StarWeb (r=1.65m -> ~21.0 km sky dia)."""
    col, m = _setup_scene()
    mithril, gold, emerald_g, cyan_g, violet_g, basalt = (
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["MI_FF_EmeraldRuneGlow"],
        m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AstralVioletGlow"],
        m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("S3_OuterMithrilRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.56, 1.46, 0.080, 40, "Z"), mithril, col, 0.006))

    # 12-pointed celestial star polygon (3 rotated squares cleanly staggered in Z)
    _add_polygon_ring_bars(parts, "S3_SqA", 4, 1.48, 0.056, 0.048, 0.0, 0.022, emerald_g, col, 0.0)
    _add_polygon_ring_bars(parts, "S3_SqB", 4, 1.48, 0.056, 0.048, 30.0, 0.000, cyan_g, col, 0.0)
    _add_polygon_ring_bars(parts, "S3_SqC", 4, 1.48, 0.056, 0.048, 60.0, -0.022, emerald_g, col, 0.0)

    # 12 outer floating vertical crystal pylons anchored by Sun-Gold/Basalt sockets
    for k in range(12):
        deg = k * 30.0 + 15.0
        th = math.radians(deg)
        ca, sa = math.cos(th), math.sin(th)
        px, py = 1.60 * ca, 1.60 * sa
        parts.append(_p(f"S3_Bridge_{k}", mp.bm_beam((1.29 * ca, 1.29 * sa, 0.0), (1.52 * ca, 1.52 * sa, 0.0), 0.060, 0.056), gold, col, 0.0))
        parts.append(_p(f"S3_PylonSocket_{k}", mp.bm_cylinder((px, py, 0.0), 0.072, 0.14, 6, "Z"), basalt, col, 0.004))
        parts.append(_p(f"S3_PylonCrystal_{k}", _bm_octa_pylon((px, py, 0.0), 0.052, 0.21), violet_g, col, 0.0, smooth=False))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage3_StarWeb", parts, col, mithril, cam_dist=5.10)


def build_stage4_gyrorings() -> None:
    """SM_FF_SkyRune_Stage4_GyroRings (r=1.92m -> ~24.4 km sky dia)."""
    col, m = _setup_scene()
    gold, violet_g, star = (
        m["M_FF_SunGold"],
        m["MI_FF_AstralVioletGlow"],
        m["MI_FF_CelestialStarlightGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Twin 3D tilted orbital hoops (+22 deg around X and -22 deg around Y)
    parts.append(_p("S4_GyroGoldA", _bm_tilted_ring((0.0, 0.0, 0.0), 1.88, 1.74, 0.085, (22.0, 0.0, 0.0), 40), gold, col, 0.006))
    parts.append(_p("S4_GyroVioletA", _bm_tilted_ring((0.0, 0.0, 0.0), 1.84, 1.78, 0.108, (22.0, 0.0, 0.0), 40), violet_g, col, 0.0))
    parts.append(_p("S4_GyroGoldB", _bm_tilted_ring((0.0, 0.0, 0.0), 1.92, 1.79, 0.085, (0.0, -22.0, 18.0), 40), gold, col, 0.006))
    parts.append(_p("S4_GyroVioletB", _bm_tilted_ring((0.0, 0.0, 0.0), 1.88, 1.82, 0.108, (0.0, -22.0, 18.0), 40), violet_g, col, 0.0))

    # 16 star-sigil diamond nodes riding around both tilted orbits
    for ring_idx, rot_deg, rad in ((0, (22.0, 0.0, 0.0), 1.82), (1, (0.0, -22.0, 18.0), 1.86)):
        rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
        for k in range(8):
            th = math.radians(k * 45.0 + ring_idx * 22.5)
            p = rot_m @ Vector((rad * math.cos(th), rad * math.sin(th), 0.0))
            parts.append(_p(f"S4_Node_{ring_idx}_{k}", _bm_octa_pylon((p.x, p.y, p.z), 0.072, 0.16), star, col, 0.0, smooth=False))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage4_GyroRings", parts, col, gold, cam_dist=6.00)


def build_stage4_vortex() -> None:
    """SM_FF_SkyRune_Stage4_Vortex (r=1.15m -> ~14.6 km radial CisternGas vortex disc)."""
    col, m = _setup_scene()
    gas = m["M_FF_CisternGas"]
    parts = [
        _p("S4_VortexGasDisc", mp.bm_planar_disc((0.0, 0.0, 0.0), 1.15, segments=32, rings=8, axis="Z"), gas, col, bevel=0.0, smooth=True, recalc_normals=False),
    ]
    _finalize_sky_mesh("SM_FF_SkyRune_Stage4_Vortex", parts, col, gas, cam_dist=3.60)


def build_stage5_crown() -> None:
    """SM_FF_SkyRune_Stage5_Crown (r=2.25m -> ~28.6 km sky dia)."""
    col, m = _setup_scene()
    gold, gold_g, star, violet_g, basalt = (
        m["M_FF_SunGold"],
        m["MI_FF_SunGoldGlow"],
        m["MI_FF_CelestialStarlightGlow"],
        m["MI_FF_AstralVioletGlow"],
        m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("S5_SovereignOuter", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.00, 1.88, 0.085, 44, "Z"), gold, col, 0.006))
    parts.append(_p("S5_RunicInner", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.78, 1.68, 0.078, 44, "Z"), basalt, col, 0.004))
    parts.append(_p("S5_RunicVioletBand", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.76, 1.70, 0.098, 44, "Z"), violet_g, col, 0.0))

    # 24 radiant solar-flare corona rays (alternating SunGoldGlow & CelestialStarlightGlow)
    for k in range(24):
        deg = k * 15.0
        th = math.radians(deg)
        ca, sa = math.cos(th), math.sin(th)
        r_tip = 2.25 if (k % 2 == 0) else 2.14
        mat = star if (k % 2 == 0) else gold_g
        w = 0.068 if (k % 2 == 0) else 0.050
        parts.append(_p(f"S5_CoronaRay_{k}", mp.bm_beam((1.90 * ca, 1.90 * sa, 0.0), (r_tip * ca, r_tip * sa, 0.0), w, 0.065), mat, col, 0.0))

    # 8 grand diamond crown spires at the 8 principal axes
    for k in range(8):
        th = math.radians(k * 45.0)
        sx, sy = 2.08 * math.cos(th), 2.08 * math.sin(th)
        parts.append(_p(f"S5_GrandSocket_{k}", mp.bm_cylinder((sx, sy, 0.0), 0.088, 0.16, 6, "Z"), gold, col, 0.004))
        parts.append(_p(f"S5_GrandSpire_{k}", _bm_octa_pylon((sx, sy, 0.0), 0.068, 0.28), violet_g, col, 0.0, smooth=False))

    _finalize_sky_mesh("SM_FF_SkyRune_Stage5_Crown", parts, col, gold, cam_dist=7.00)


def build_impact_flare() -> None:
    """SM_FF_SkyRune_ImpactFlare (r=1.85m -> ~23.5 km radial strike bloom)."""
    col, m = _setup_scene()
    gas, star = m["M_FF_CisternGas"], m["MI_FF_CelestialStarlightGlow"]
    parts = [
        _p("IF_GasDisc", mp.bm_planar_disc((0.0, 0.0, 0.0), 1.75, segments=32, rings=8, axis="Z"), gas, col, bevel=0.0, smooth=True, recalc_normals=False),
        _p("IF_HaloRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.85, 1.72, 0.075, 48, "Z"), star, col, 0.006),
    ]
    _finalize_sky_mesh("SM_FF_SkyRune_ImpactFlare", parts, col, star, cam_dist=5.80)


def _bm_domed_portal_disc(
    radius: float,
    arch_height: float,
    segments: int = 40,
    rings: int = 8,
) -> bmesh.types.BMesh:
    """Create a radial UV0-centered disc subtly arched along +Z for non-degenerate 3D bounds."""
    bm = mp.bm_planar_disc((0.0, 0.0, 0.0), radius, segments=segments, rings=rings, axis="Z")
    inv_r = 1.0 / max(radius, 1e-6)
    for v in bm.verts:
        u = min(1.0, math.hypot(v.co.x, v.co.y) * inv_r)
        v.co.z += arch_height * (1.0 - u * u)
    return bm


def _bm_tapered_ray_blade(
    r_inner: float,
    r_outer: float,
    angle_rad: float,
    half_w_in: float,
    half_z: float,
) -> bmesh.types.BMesh:
    """Create a 3D faceted diamond-section sunbeam blade pointing radially along angle_rad."""
    bm = bmesh.new()
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    pa, pb = -sa, ca  # unit tangent

    def _pt(r: float, t: float, z: float) -> tuple[float, float, float]:
        return (r * ca + t * pa, r * sa + t * pb, z)

    v_in = bm.verts.new(_pt(r_inner, 0.0, 0.0))
    v_tip = bm.verts.new(_pt(r_outer, 0.0, 0.0))
    r_mid = r_inner + (r_outer - r_inner) * 0.28
    m_l = bm.verts.new(_pt(r_mid, half_w_in, 0.0))
    m_r = bm.verts.new(_pt(r_mid, -half_w_in, 0.0))
    m_u = bm.verts.new(_pt(r_mid, 0.0, half_z))
    m_d = bm.verts.new(_pt(r_mid, 0.0, -half_z))
    for a, b, c in (
        (v_in, m_u, m_l), (v_in, m_l, m_d), (v_in, m_d, m_r), (v_in, m_r, m_u),
        (v_tip, m_l, m_u), (v_tip, m_d, m_l), (v_tip, m_r, m_d), (v_tip, m_u, m_r),
    ):
        bm.faces.new((a, b, c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_sky_portal_arch_crown() -> None:
    """SM_FF_SkyPortal_ArchCrown (r=2.48m -> ~31.5 km 12-pointed celestial gateway frame)."""
    col, m = _setup_scene()
    gold, basalt, star, violet_g = (
        m["M_FF_SunGold"],
        m["M_FF_DarkBasalt"],
        m["MI_FF_CelestialStarlightGlow"],
        m["MI_FF_AstralVioletGlow"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("PA_CathedralOuterRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.48, 2.34, 0.11, 36, "Z"), gold, col, 0.006))
    parts.append(_p("PA_CathedralBasaltRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.32, 2.18, 0.14, 36, "Z"), basalt, col, 0.004))
    parts.append(_p("PA_KeystoneHub", mp.bm_tube_ring((0.0, 0.0, 0.22), 0.46, 0.36, 0.085, 24, "Z"), gold, col, 0.004))

    # 12 radially-arranged towering runic spire pylons with starlight crystal tips
    for k in range(12):
        th = math.radians(k * 30.0)
        ca, sa = math.cos(th), math.sin(th)
        px, py = 2.44 * ca, 2.44 * sa
        parts.append(_p(f"PA_PylonSocket_{k}", mp.bm_cylinder((px, py, 0.0), 0.095, 0.18, 6, "Z"), basalt, col, 0.0))
        parts.append(_p(f"PA_PylonTip_{k}", _bm_octa_pylon((px, py, 0.0), 0.072, 0.34), star, col, 0.0, smooth=False))
        # Short inward bridge spoke
        parts.append(_p(f"PA_Spoke_{k}", mp.bm_beam((2.04 * ca, 2.04 * sa, 0.0), (2.26 * ca, 2.26 * sa, 0.0), 0.055, 0.065), gold, col, 0.0))

    # 6 vaulted astral arch ribs crossing cleanly over the central portal aperture
    for k in range(6):
        th = math.radians(k * 60.0 + 15.0)
        ca, sa = math.cos(th), math.sin(th)
        r_pts = (0.44, 1.05, 1.66, 2.22)
        z_pts = (0.22, 0.19, 0.11, 0.00)
        for seg in range(3):
            p0 = (r_pts[seg] * ca, r_pts[seg] * sa, z_pts[seg])
            p1 = (r_pts[seg + 1] * ca, r_pts[seg + 1] * sa, z_pts[seg + 1])
            rib_mat = violet_g if seg == 1 else gold
            parts.append(_p(f"PA_VaultRib_{k}_{seg}", mp.bm_beam(p0, p1, 0.058, 0.058), rib_mat, col, 0.0))

    _finalize_sky_mesh("SM_FF_SkyPortal_ArchCrown", parts, col, gold, cam_dist=7.40)


def build_sky_portal_event_horizon() -> None:
    """SM_FF_SkyPortal_EventHorizon (r=2.02m -> ~25.6 km shimmering domed astral gateway)."""
    col, m = _setup_scene()
    gas, glass, star = (
        m["M_FF_CisternGas"],
        m["M_FF_ClearCisternGlass"],
        m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("EH_GasMembrane", _bm_domed_portal_disc(2.02, 0.095, segments=40, rings=10), gas, col, bevel=0.0, smooth=True, recalc_normals=False),
        _p("EH_GlassRimCollar", mp.bm_open_cylinder((0.0, 0.0, 0.0), 2.01, 0.14, segments=48, axis="Z"), glass, col, bevel=0.0, smooth=True, recalc_normals=False),
        _p("EH_StarIrisRing", mp.bm_tube_ring((0.0, 0.0, 0.075), 0.72, 0.62, 0.055, 36, "Z"), star, col, 0.004),
        _p("EH_OuterFilament", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.04, 1.97, 0.055, 48, "Z"), star, col, 0.004),
    ]
    _finalize_sky_mesh("SM_FF_SkyPortal_EventHorizon", parts, col, gas, cam_dist=6.20)


def build_sky_portal_starburst() -> None:
    """SM_FF_SkyPortal_Starburst (r=3.35m -> ~42.5 km 16-ray golden corona & prismatic halo)."""
    col, m = _setup_scene()
    star, gas = m["MI_FF_CelestialStarlightGlow"], m["M_FF_CisternGas"]
    parts: list[bpy.types.Object] = [
        _p("SB_PrismaticHalo", _bm_domed_portal_disc(2.95, 0.070, segments=36, rings=6), gas, col, bevel=0.0, smooth=True, recalc_normals=False),
    ]
    for k in range(16):
        th = math.radians(k * 22.5)
        is_major = (k % 2 == 0)
        r_out = 3.35 if is_major else 2.75
        hw = 0.095 if is_major else 0.068
        hz = 0.055 if is_major else 0.038
        parts.append(_p(
            f"SB_Ray_{k}",
            _bm_tapered_ray_blade(0.85, r_out, th, hw, hz),
            star,
            col,
            bevel=0.0,
            smooth=False,
        ))
    _finalize_sky_mesh("SM_FF_SkyPortal_Starburst", parts, col, star, cam_dist=9.80)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Sky Runic Circle and Astral Portal sky meshes.")
    parser.add_argument("--portal-only", action="store_true", help="Only build the 3 SM_FF_SkyPortal_* meshes.")
    args, _unknown = parser.parse_known_args(argv)

    portal_fns = (
        build_sky_portal_arch_crown,
        build_sky_portal_event_horizon,
        build_sky_portal_starburst,
    )
    all_fns = (
        build_stage0_seed,
        build_stage1_hexagram,
        build_stage2_astrolabe,
        build_stage3_starweb,
        build_stage4_gyrorings,
        build_stage4_vortex,
        build_stage5_crown,
        build_impact_flare,
    ) + portal_fns

    for fn in (portal_fns if args.portal_only else all_fns):
        fn()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
