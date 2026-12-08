#!/usr/bin/env python3
"""
Phase 3 Procedural Blender 5.3.0 Generator — Spellcasting VFX Meshes for Arcane Grimoire & Orbs:
  1. SM_FF_Spell_CometTrail  -> Flowing -X helical flame/energy tail + trailing ember flecks (<= 500 tris)
  2. SM_FF_Spell_RuneHalo    -> XY-centered beveled runic ring + interlocking hexagram + 6 diamond shards (<= 420 tris)
  3. SM_FF_Spell_SparkMote   -> Centered elongated 8-facet arcane ember octahedron (<= 32 tris)

Strict invariants:
  - Uses ONLY existing single material slot `M_FF_EmberGlow` (C++ swaps slot 0 at runtime to MI_FF_*Glow).
  - Zero new textures, zero new ShaderMaps (preserves strictly 5 ShaderMapHashes across all 4 formats).
  - Zero UCX collision; centered cleanly around local origin (or extending -X from origin on CometTrail).
  - Studio lights remain in Studio_Icon_Rig / non-exported collections outside Export_Model.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_phase3_spell_vfx.py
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
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "vfx"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "vfx"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

for d in (BLEND_DIR, EXPORT_DIR, QA_DIR):
    d.mkdir(parents=True, exist_ok=True)

VFX_LIGHTS = [
    ("Studio_Key_Light", Vector((1.6, -2.0, 2.2)), 260.0, 1.4),
    ("Studio_Fill_Light", Vector((-1.5, -1.4, -1.2)), 140.0, 1.8),
    ("Studio_Rim_Light", Vector((-1.0, 1.8, 1.6)), 200.0, 1.5),
]


def _setup_scene() -> tuple[bpy.types.Collection, bpy.types.Material]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    ember = mats["M_FF_EmberGlow"]
    return export_col, ember


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=42.0,
        recalc_normals=True,
    )


def _finalize_vfx(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    ember_mat: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    max_tris: int,
) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})")
    if tris > max_tris:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {max_tris}")

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=ember_mat,
        cam_loc=cam_loc,
        target=target,
        lights=VFX_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=38.0,
        texels_per_meter=2.0,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _bm_diamond_shard(center: tuple[float, float, float], r_xy: float, half_z: float, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bmesh.types.BMesh:
    """Create a watertight 8-triangle (or elongated) diamond octahedron shard."""
    bm = bmesh.new()
    top = bm.verts.new((0.0, 0.0, half_z))
    bot = bm.verts.new((0.0, 0.0, -half_z))
    eq = [
        bm.verts.new((r_xy, 0.0, 0.0)),
        bm.verts.new((0.0, r_xy, 0.0)),
        bm.verts.new((-r_xy, 0.0, 0.0)),
        bm.verts.new((0.0, -r_xy, 0.0)),
    ]
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((eq[k], eq[kn], top))
        bm.faces.new((bot, eq[kn], eq[k]))
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_helix_wake_ribbon(
    start_x: float,
    end_x: float,
    r_start: float,
    r_end: float,
    start_angle_rad: float,
    turns: float,
    thick_start: float,
    thick_end: float,
    steps: int = 12,
) -> bmesh.types.BMesh:
    """Create a tapered helical 4-sided diamond energy ribbon trailing along -X."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(steps + 1):
        u = i / float(steps)
        x = start_x + (end_x - start_x) * u
        rad = r_start + (r_end - r_start) * (u ** 0.85)
        th = start_angle_rad + u * turns * 2.0 * math.pi
        ht = (thick_start + (thick_end - thick_start) * u) * 0.5
        hw = ht * 1.45

        radial = Vector((0.0, math.cos(th), math.sin(th)))
        tang = Vector((0.0, -math.sin(th), math.cos(th)))
        center = Vector((x, radial.y * rad, radial.z * rad))

        v0 = bm.verts.new(center + radial * ht)
        v1 = bm.verts.new(center + tang * hw)
        v2 = bm.verts.new(center - radial * ht)
        v3 = bm.verts.new(center - tang * hw)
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


def build_comet_trail() -> None:
    """SM_FF_Spell_CometTrail: 3 helical ribbons + 6 trailing diamond flecks along -X."""
    col, ember = _setup_scene()
    parts: list[bpy.types.Object] = []

    for idx in range(3):
        ang = idx * (2.0 * math.pi / 3.0)
        bm = _bm_helix_wake_ribbon(
            start_x=-0.04,
            end_x=-1.65,
            r_start=0.135,
            r_end=0.025,
            start_angle_rad=ang,
            turns=1.35,
            thick_start=0.036,
            thick_end=0.008,
            steps=12,
        )
        parts.append(_part(f"Comet_Ribbon_{idx}", bm, ember, col, bevel=0.0, smooth=True))

    # 6 detached trailing diamond ember flecks staggered along -X
    for k in range(6):
        u = (k + 0.5) / 6.0
        fx = -0.24 - 1.32 * u
        ang = k * 1.45
        fr = 0.085 - 0.045 * u
        fy = fr * math.cos(ang)
        fz = fr * math.sin(ang)
        f_scale = 1.0 - 0.35 * u
        bm_f = _bm_diamond_shard((fx, fy, fz), r_xy=0.020 * f_scale, half_z=0.036 * f_scale, rot_deg=(0.0, 90.0, math.degrees(ang)))
        parts.append(_part(f"Comet_Fleck_{k}", bm_f, ember, col, bevel=0.0, smooth=False))

    _finalize_vfx(
        "SM_FF_Spell_CometTrail",
        parts,
        col,
        ember,
        cam_loc=Vector((0.75, -1.65, 0.72)),
        target=Vector((-0.78, 0.0, 0.0)),
        max_tris=500,
    )


def build_rune_halo() -> None:
    """SM_FF_Spell_RuneHalo: XY-centered circular runic ring + 6-point hexagram + 6 outer diamond shards."""
    col, ember = _setup_scene()
    parts: list[bpy.types.Object] = []

    # Outer runic circle (r_out = 0.24m)
    parts.append(_part("Halo_OuterRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.240, 0.214, 0.016, segments=20, axis="Z"), ember, col, bevel=0.0, smooth=True))

    # Nested 6-point interlocking hexagram (2 rotated triangles)
    for tri_idx, off_deg in ((0, 0.0), (1, 60.0)):
        for edge in range(3):
            a0 = math.radians(off_deg + edge * 120.0)
            a1 = math.radians(off_deg + (edge + 1) * 120.0)
            p0 = Vector((0.198 * math.cos(a0), 0.198 * math.sin(a0), 0.0))
            p1 = Vector((0.198 * math.cos(a1), 0.198 * math.sin(a1), 0.0))
            d = (p1 - p0).normalized()
            parts.append(_part(
                f"Halo_Hex_{tri_idx}_{edge}",
                mp.bm_beam(tuple(p0 - d * 0.004), tuple(p1 + d * 0.004), 0.015, 0.014),
                ember,
                col,
                bevel=0.0,
                smooth=True,
            ))

    # 6 floating outer diamond rune shards around r = 0.265m pointing radially outward
    for k in range(6):
        deg = k * 60.0 + 30.0
        th = math.radians(deg)
        sx = 0.265 * math.cos(th)
        sy = 0.265 * math.sin(th)
        parts.append(_part(
            f"Halo_Shard_{k}",
            _bm_diamond_shard((sx, sy, 0.0), r_xy=0.016, half_z=0.032, rot_deg=(0.0, 90.0, deg)),
            ember,
            col,
            bevel=0.0,
            smooth=False,
        ))

    _finalize_vfx(
        "SM_FF_Spell_RuneHalo",
        parts,
        col,
        ember,
        cam_loc=Vector((0.0, -0.52, 0.44)),
        target=Vector((0.0, 0.0, 0.0)),
        max_tris=420,
    )


def build_spark_mote() -> None:
    """SM_FF_Spell_SparkMote: Centered elongated 8-facet arcane ember octahedron."""
    col, ember = _setup_scene()
    parts = [
        _part("Spark_Core", _bm_diamond_shard((0.0, 0.0, 0.0), r_xy=0.045, half_z=0.068), ember, col, bevel=0.0, smooth=False),
    ]
    _finalize_vfx(
        "SM_FF_Spell_SparkMote",
        parts,
        col,
        ember,
        cam_loc=Vector((0.18, -0.22, 0.12)),
        target=Vector((0.0, 0.0, 0.0)),
        max_tris=32,
    )


def main() -> int:
    build_comet_trail()
    build_rune_halo()
    build_spark_mote()
    print("[OK] Built all 3 Phase 3 Spell VFX meshes cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
