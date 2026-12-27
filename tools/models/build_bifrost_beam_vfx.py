#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Dramatic Thor-Style Prismatic Bifrost
Ascension Beam VFX Meshes attached dynamically when the Spire is built or launches
a Project Assembly phase (pure clear sky when idle):
  1. SM_FF_Bifrost_GroundRune    (r=28.0m burnt-light Spire perimeter rune ring)
  2. SM_FF_Bifrost_Shockwave     (r=12.0m radial CisternGas + Starlight shockwave)
  3. SM_FF_Bifrost_Core          (Z=0..100m flaring base -> sky pillar core)
  4. SM_FF_Bifrost_HelixA        (Z=0..400m 5-strand prismatic helix, 4 turns)
  5. SM_FF_Bifrost_HelixB        (Z=0..400m counter-wound 5-strand helix, 3 turns)
  6. SM_FF_Bifrost_Sheath        (Z=0..100m M_FF_ClearCisternGlass Fresnel sheath)
  7. SM_FF_Bifrost_PulseRing     (r=6.8m beveled runic ring + 8 light fins)
  8. SM_FF_Bifrost_SparkStream   (Z=0..260m ~130 prismatic ascending streaks)

All meshes are 1:1 world meters, Z=0 anchored at Spire crown/base, zero UCX collision,
<= 5,000 tris each, reusing strictly existing M_FF_* / MI_FF_* shaders.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_bifrost_beam_vfx.py
"""

from __future__ import annotations

import math
import random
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "bifrost"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"

VFX_LIGHTS = [
    ("Studio_Key_Light", Vector((75.0, -90.0, 110.0)), 65000.0, 45.0),
    ("Studio_Fill_Light", Vector((-70.0, -55.0, 60.0)), 28000.0, 55.0),
    ("Studio_Rim_Light", Vector((-45.0, 80.0, 85.0)), 42000.0, 45.0),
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
    bevel: float = 0.04,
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


def _finalize_vfx_mesh(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    limit: int = 5000,
    texels_per_meter: float = 0.08,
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
        cam_loc=cam_loc,
        target=target,
        lights=VFX_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=38.0,
        texels_per_meter=texels_per_meter,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _prismatic_mats(mats: dict[str, bpy.types.Material]) -> list[bpy.types.Material]:
    return [
        mats["MI_FF_SunGoldGlow"],
        mats["MI_FF_ArcaneCyanGlow"],
        mats["MI_FF_AstralVioletGlow"],
        mats["MI_FF_EmeraldRuneGlow"],
        mats["MI_FF_RubyBerryGlow"],
    ]


def _bm_helical_ribbon(
    radius: float,
    height: float,
    turns: float,
    start_angle_rad: float,
    radial_thick: float,
    tangential_width: float,
    steps: int = 72,
    clockwise: bool = True,
) -> bmesh.types.BMesh:
    """Create a watertight corkscrewing 4-sided diamond energy ribbon."""
    bm = bmesh.new()
    sign = 1.0 if clockwise else -1.0
    hr = radial_thick * 0.5
    ht = tangential_width * 0.5
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(steps + 1):
        u = i / float(steps)
        z = u * height
        th = start_angle_rad + sign * u * turns * 2.0 * math.pi
        radial = Vector((math.cos(th), math.sin(th), 0.0))
        tang = Vector((-math.sin(th) * sign, math.cos(th) * sign, 0.0))
        up = Vector((0.0, 0.0, 1.0))
        # Taper softly at very top/bottom only by a tiny epsilon to keep joints sharp
        center = radial * radius + Vector((0.0, 0.0, z))
        # Diamond section elongated along tangent/vertical blend so it reads thick from all azimuths
        v0 = bm.verts.new(center + radial * hr)
        v1 = bm.verts.new(center + tang * ht + up * (hr * 0.6))
        v2 = bm.verts.new(center - radial * hr)
        v3 = bm.verts.new(center - tang * ht - up * (hr * 0.6))
        rings.append([v0, v1, v2, v3])

    for i in range(steps):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_ground_rune() -> None:
    """SM_FF_Bifrost_GroundRune (r=28.0m, Z=0.18..0.34m)."""
    col, m = _setup_scene()
    gold_g, cyan_g, star = m["MI_FF_SunGoldGlow"], m["MI_FF_ArcaneCyanGlow"], m["MI_FF_CelestialStarlightGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("GR_OuterRing", mp.bm_tube_ring((0.0, 0.0, 0.26), 28.0, 26.5, 0.16, 40, "Z"), gold_g, col, 0.02))
    parts.append(_p("GR_MidRing", mp.bm_tube_ring((0.0, 0.0, 0.25), 23.6, 22.5, 0.14, 40, "Z"), star, col, 0.0))
    parts.append(_p("GR_InnerRing", mp.bm_tube_ring((0.0, 0.0, 0.24), 19.3, 18.5, 0.14, 36, "Z"), cyan_g, col, 0.0))

    # Inscribed hexagram linking the Spire perimeter
    for idx, off, gz in ((0, 0.0, 0.28), (1, 60.0, 0.22)):
        for k in range(3):
            a0 = math.radians(off + k * 120.0)
            a1 = math.radians(off + (k + 1) * 120.0)
            p0 = Vector((23.0 * math.cos(a0), 23.0 * math.sin(a0), gz))
            p1 = Vector((23.0 * math.cos(a1), 23.0 * math.sin(a1), gz))
            d = (p1 - p0).normalized()
            parts.append(_p(f"GR_Hex_{idx}_{k}", mp.bm_beam(tuple(p0 - d * 0.4), tuple(p1 + d * 0.4), 0.72, 0.12), gold_g, col, 0.0))

    # 8 radial rune spokes & 16 perimeter angular runic glyphs
    for k in range(8):
        th = math.radians(k * 45.0)
        ca, sa = math.cos(th), math.sin(th)
        parts.append(_p(f"GR_Spoke_{k}", mp.bm_beam((18.5 * ca, 18.5 * sa, 0.27), (27.3 * ca, 27.3 * sa, 0.27), 0.78, 0.13), star, col, 0.0))
    for k in range(16):
        deg = k * 22.5 + 11.25
        th = math.radians(deg)
        mat = cyan_g if (k % 2 == 0) else gold_g
        parts.append(_p(
            f"GR_Glyph_{k}",
            mp.bm_box((25.1 * math.cos(th), 25.1 * math.sin(th), 0.29), (1.35, 1.15, 0.16), rot_deg=(0.0, 0.0, deg + 45.0)),
            mat,
            col,
            0.0,
        ))

    _finalize_vfx_mesh("SM_FF_Bifrost_GroundRune", parts, col, gold_g, Vector((0.0, -45.0, 48.0)), Vector((0.0, 0.0, 0.0)))


def build_shockwave() -> None:
    """SM_FF_Bifrost_Shockwave (r=12.0m planar CisternGas disc + Starlight rim)."""
    col, m = _setup_scene()
    gas, star = m["M_FF_CisternGas"], m["MI_FF_CelestialStarlightGlow"]
    parts = [
        _p("SW_GasDisc", mp.bm_planar_disc((0.0, 0.0, 0.12), 11.2, segments=32, rings=8, axis="Z"), gas, col, bevel=0.0, smooth=True, recalc_normals=False),
        _p("SW_OuterRim", mp.bm_tube_ring((0.0, 0.0, 0.20), 12.0, 10.6, 0.40, 32, "Z"), star, col, 0.05),
    ]
    _finalize_vfx_mesh("SM_FF_Bifrost_Shockwave", parts, col, star, Vector((0.0, -22.0, 20.0)), Vector((0.0, 0.0, 0.2)))


def build_core() -> None:
    """SM_FF_Bifrost_Core (Z=0..100m single-walled flaring beam core)."""
    col, m = _setup_scene()
    star = m["MI_FF_CelestialStarlightGlow"]
    profile = [(0.0, 7.5), (3.0, 5.4), (7.5, 3.8), (12.0, 3.2), (100.0, 3.2)]
    segs = 24
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for z, rad in profile:
        ring = []
        for k in range(segs):
            th = 2.0 * math.pi * k / float(segs)
            ring.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True

    parts = [
        _p("Core_Pillar", bm, star, col, bevel=0.0, smooth=True, sharp_deg=65.0, recalc_normals=False),
    ]
    _finalize_vfx_mesh("SM_FF_Bifrost_Core", parts, col, star, Vector((42.0, -56.0, 50.0)), Vector((0.0, 0.0, 48.0)))


def _build_helix(name: str, radius: float, turns: float, clockwise: bool, start_offset_deg: float) -> None:
    col, m = _setup_scene()
    p_mats = _prismatic_mats(m)
    parts: list[bpy.types.Object] = []
    for idx in range(5):
        ang = math.radians(start_offset_deg + idx * 72.0)
        bm = _bm_helical_ribbon(
            radius=radius,
            height=400.0,
            turns=turns,
            start_angle_rad=ang,
            radial_thick=0.55,
            tangential_width=1.15,
            steps=72,
            clockwise=clockwise,
        )
        parts.append(_p(f"{name}_Strand_{idx}", bm, p_mats[idx], col, bevel=0.0, smooth=True, sharp_deg=65.0, recalc_normals=False))

    _finalize_vfx_mesh(name, parts, col, p_mats[0], Vector((90.0, -110.0, 200.0)), Vector((0.0, 0.0, 195.0)), texels_per_meter=0.04)


def build_sheath() -> None:
    """SM_FF_Bifrost_Sheath (Z=0..100m M_FF_ClearCisternGlass Fresnel outer conduit)."""
    col, m = _setup_scene()
    glass = m["M_FF_ClearCisternGlass"]
    parts = [
        _p("Sheath_GlassTube", mp.bm_open_cylinder((0.0, 0.0, 50.0), 7.4, 100.0, 28, "Z"), glass, col, bevel=0.0, smooth=True, sharp_deg=65.0, recalc_normals=False),
    ]
    _finalize_vfx_mesh("SM_FF_Bifrost_Sheath", parts, col, glass, Vector((42.0, -56.0, 50.0)), Vector((0.0, 0.0, 48.0)))


def build_pulse_ring() -> None:
    """SM_FF_Bifrost_PulseRing (r=6.8m runic ring + 8 radial light fins)."""
    col, m = _setup_scene()
    gold_g, cyan_g = m["MI_FF_SunGoldGlow"], m["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("PR_MainRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 6.8, 5.4, 0.55, 24, "Z"), gold_g, col, bevel=0.06),
    ]
    for k in range(8):
        deg = k * 45.0
        th = math.radians(deg)
        ca, sa = math.cos(th), math.sin(th)
        parts.append(_p(
            f"PR_Fin_{k}",
            mp.bm_box((7.55 * ca, 7.55 * sa, 0.0), (1.70, 0.52, 0.90), rot_deg=(0.0, 0.0, deg)),
            cyan_g,
            col,
            bevel=0.04,
        ))
    _finalize_vfx_mesh("SM_FF_Bifrost_PulseRing", parts, col, gold_g, Vector((14.0, -17.0, 10.0)), Vector((0.0, 0.0, 0.0)))


def build_spark_stream() -> None:
    """SM_FF_Bifrost_SparkStream (Z=0..260m ~130 ascending prismatic streaks)."""
    col, m = _setup_scene()
    p_mats = _prismatic_mats(m)
    rng = random.Random(9042)
    bms = [bmesh.new() for _ in range(5)]

    n_streaks = 130
    for i in range(n_streaks):
        slot = i % 5
        z = (i / float(n_streaks)) * 252.0 + rng.uniform(0.0, 4.0)
        th = (i * 0.42) + rng.uniform(-0.22, 0.22)
        rad = rng.uniform(5.0, 12.5)
        length = rng.uniform(5.0, 11.5)
        sr = rng.uniform(0.18, 0.38)
        cx, cy = rad * math.cos(th), rad * math.sin(th)
        # Elongated 4-sided diamond bipyramid tilted slightly along ascending spiral tangent
        tilt_x = math.radians(rng.uniform(-5.0, 5.0))
        tilt_y = math.radians(rng.uniform(-5.0, 5.0))
        rot_m = Euler((tilt_x, tilt_y, th), "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation((cx, cy, z + length * 0.5)) @ rot_m

        bm = bms[slot]
        hz = length * 0.5
        mid = [
            bm.verts.new(xf @ Vector((sr, 0.0, 0.0))),
            bm.verts.new(xf @ Vector((0.0, sr, 0.0))),
            bm.verts.new(xf @ Vector((-sr, 0.0, 0.0))),
            bm.verts.new(xf @ Vector((0.0, -sr, 0.0))),
        ]
        top_v = bm.verts.new(xf @ Vector((0.0, 0.0, hz)))
        bot_v = bm.verts.new(xf @ Vector((0.0, 0.0, -hz)))
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((mid[k], mid[kn], top_v))
            bm.faces.new((mid[kn], mid[k], bot_v))

    parts: list[bpy.types.Object] = []
    for idx, bm in enumerate(bms):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(_p(f"SparkGroup_{idx}", bm, p_mats[idx], col, bevel=0.0, smooth=False, recalc_normals=False))

    _finalize_vfx_mesh("SM_FF_Bifrost_SparkStream", parts, col, p_mats[0], Vector((65.0, -80.0, 130.0)), Vector((0.0, 0.0, 130.0)), texels_per_meter=0.05)


def main() -> int:
    build_ground_rune()
    build_shockwave()
    build_core()
    _build_helix("SM_FF_Bifrost_HelixA", radius=4.6, turns=4.0, clockwise=True, start_offset_deg=0.0)
    _build_helix("SM_FF_Bifrost_HelixB", radius=6.3, turns=3.0, clockwise=False, start_offset_deg=36.0)
    build_sheath()
    build_pulse_ring()
    build_spark_stream()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
