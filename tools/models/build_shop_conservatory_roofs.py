#!/usr/bin/env python3
"""
Phase 3 Architectural Completion — Leaded Conservatory Roofs (10 variants).

Replaces vanilla Build_Roof_Window_* / SM_Roof_Window_* with leaded
wrought-iron, warm oak, brass-boss, and crystal skylight glazing matching
T_Icon_ConservatoryRoof:
  1-4.   SM_FF_ConservatoryRoof_{Flat,1m,2m,4m}
  5-7.   SM_FF_ConservatoryRoof_InCorner_{1m,2m,4m}   (true NP->PN concave V-valley)
  8-10.  SM_FF_ConservatoryRoof_OutCorner_{1m,2m,4m}  (true NP->PN convex hip + overhanging eaves)

Outputs:
  - assets/blender/shop/p3_conservatory/SM_FF_ConservatoryRoof_*.blend
  - assets/exports/shop/meshes/SM_FF_ConservatoryRoof_*.fbx
  - assets/exports/shop/icons/T_Icon_ConservatoryRoof_*_{256,512}.png
  - assets/exports/shop/qa/QA_SM_FF_ConservatoryRoof_*.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_conservatory_roofs.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "p3_conservatory"
_GLASS_UV_SCALE = 0.25


def _bm_oriented_bar(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width_side: float,
    height_up: float,
    uv_scale: float = 0.40,
) -> bmesh.types.BMesh:
    """Create a twist-free bar between p0..p1 with horizontal width_side and slope-normal height_up."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    delta = v1 - v0
    length = max(delta.length, 1e-4)
    tangent = delta / length
    ref_up = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.98 else Vector((0.0, 1.0, 0.0))
    side = ref_up.cross(tangent).normalized()
    up = tangent.cross(side).normalized()
    mid = (v0 + v1) * 0.5

    rot = Matrix((
        (side.x, up.x, tangent.x, 0.0),
        (side.y, up.y, tangent.y, 0.0),
        (side.z, up.z, tangent.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    xf = Matrix.Translation(mid) @ rot

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((width_side, height_up, length, 1.0)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    for face in bm.faces:
        face[tag_layer] = 1
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            loop[uv_layer].uv = (u, v)

    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    return bm


def _bm_sloped_glass_quad(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    p3: tuple[float, float, float],
    uv_scale: float = _GLASS_UV_SCALE,
) -> bmesh.types.BMesh:
    """Single-sheet planar quad for Two-Sided MI_GlassBuilding with uniform slope-space UVs."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    verts = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    face = bm.faces.new(verts)
    face[tag_layer] = 1

    e_u = (Vector(p1) - Vector(p0)).normalized()
    fn = face.normal
    e_v = fn.cross(e_u).normalized()
    o = Vector(p0)
    for loop in face.loops:
        d = loop.vert.co - o
        loop[uv_layer].uv = (d.dot(e_u) * uv_scale, d.dot(e_v) * uv_scale)
    return bm


def _bm_sloped_glass_tri(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    uv_scale: float = _GLASS_UV_SCALE,
) -> bmesh.types.BMesh:
    """Single-sheet planar triangle for Two-Sided MI_GlassBuilding with uniform slope-space UVs."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    verts = [bm.verts.new(p) for p in (p0, p1, p2)]
    face = bm.faces.new(verts)
    face[tag_layer] = 1

    e_u = (Vector(p1) - Vector(p0)).normalized()
    fn = face.normal
    e_v = fn.cross(e_u).normalized()
    o = Vector(p0)
    for loop in face.loops:
        d = loop.vert.co - o
        loop[uv_layer].uv = (d.dot(e_u) * uv_scale, d.dot(e_v) * uv_scale)
    return bm


def _bm_tri_slab(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    thickness: float,
) -> bmesh.types.BMesh:
    """Closed crisp triangular prism extruded downward by thickness."""
    bm = bmesh.new()
    t = [bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2)]
    b = [bm.verts.new((p[0], p[1], p[2] - thickness)) for p in (p0, p1, p2)]
    bm.faces.new(t)
    bm.faces.new(list(reversed(b)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_roof_straight(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Straight sloped Leaded Conservatory Roof: HIGH -X (0.20+H), LOW +X (0.20) + 0.46m eave."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0

    def z_at(x: float) -> float:
        return z_hi - (x + 4.0) * slope

    z_eave = z_at(4.46)

    # Single-sheet leaded crystal glass pane spanning perimeter rabbet
    parts.append(
        sc.part(
            "CR_GlassPane",
            _bm_sloped_glass_quad(
                (-3.86, -3.86, z_at(-3.86) - 0.04),
                (4.34, -3.86, z_at(4.34) - 0.04),
                (4.34, 3.86, z_at(4.34) - 0.04),
                (-3.86, 3.86, z_at(-3.86) - 0.04),
            ),
            glass,
            col,
            bevel=0.0,
            smooth=False,
        )
    )

    # Perimeter wrought-iron high ridge & side rails + warm oak low eave beam (top = z_at + 0.04)
    parts.append(
        sc.part(
            "CR_RidgeFrame",
            _bm_oriented_bar((-3.86, -4.00, z_at(-3.86) - 0.08), (-3.86, 4.00, z_at(-3.86) - 0.08), 0.28, 0.24),
            iron,
            col,
            0.012,
        )
    )
    parts.append(
        sc.part(
            "CR_EaveFrame",
            _bm_oriented_bar((4.33, -4.00, z_at(4.33) - 0.08), (4.33, 4.00, z_at(4.33) - 0.08), 0.26, 0.24),
            oak,
            col,
            0.012,
        )
    )
    for tag, y0, y1 in (("N", -4.00, -3.72), ("P", 3.72, 4.00)):
        parts.append(
            sc.part(
                f"CR_SideRail_{tag}",
                sc.bm_sloped_quad(-4.00, 4.46, y0, y1, z_hi + 0.04, z_eave + 0.04, z_eave + 0.04, z_hi + 0.04, 0.26),
                iron,
                col,
                0.012,
            )
        )

    # Interior 3x4 leaded skylight grid: 3 sloped mullions + 2 transverse purlins + brass rosettes
    for my in (-1.92, 0.0, 1.92):
        parts.append(
            sc.part(
                f"CR_Mullion_{my:+.2f}",
                _bm_oriented_bar((-3.86, my, z_at(-3.86) - 0.045), (4.34, my, z_at(4.34) - 0.045), 0.14, 0.17),
                iron,
                col,
                0.008,
            )
        )
    for px in (-1.20, 1.55):
        parts.append(
            sc.part(
                f"CR_Purlin_{px:+.2f}",
                _bm_oriented_bar((px, -3.84, z_at(px) - 0.04), (px, 3.84, z_at(px) - 0.04), 0.13, 0.15),
                iron,
                col,
                0.008,
            )
        )
        for my in (-1.92, 0.0, 1.92):
            parts.append(
                sc.part(
                    f"CR_Rosette_{px:+.1f}_{my:+.1f}",
                    mp.bm_box((px, my, z_at(px) - 0.035), (0.21, 0.21, 0.18)),
                    brass,
                    col,
                    0.006,
                )
            )

    # Proud brass corner boss escutcheons (+4 cm proud above frame perimeter)
    for sx, bx in (("Hi", -3.86), ("Lo", 4.33)):
        for sy, by in (("N", -3.86), ("P", 3.86)):
            parts.append(
                sc.part(
                    f"CR_CornerBoss_{sx}_{sy}",
                    mp.bm_box((bx, by, z_at(bx) - 0.06), (0.34, 0.34, 0.28)),
                    brass,
                    col,
                    0.010,
                )
            )

    # Exposed oak wall-plate beam & paired underside rafters for clean roof soffit reading
    parts.append(sc.part("CR_WallPlate", mp.bm_box((3.92, 0.0, z_lo - 0.22), (0.18, 7.90, 0.18)), oak, col, 0.008))
    for ry in (-1.92, 1.92):
        parts.append(
            sc.part(
                f"CR_RafterUnder_{ry:+.2f}",
                _bm_oriented_bar((-3.86, ry, z_at(-3.86) - 0.19), (4.16, ry, z_at(4.16) - 0.19), 0.11, 0.12),
                oak,
                col,
                0.006,
            )
        )
    return parts


def _build_roof_in_corner(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Inwards Valley Leaded Conservatory Roof: NN/NP/PP = HIGH (0.20+H), PN(+4,-4) = LOW (0.20)."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0

    def z_w(x: float) -> float:
        return z_hi - (x + 4.0) * slope

    def z_n(y: float) -> float:
        return z_hi - (4.0 - y) * slope

    # Two triangular crystal glazing panes sharing the NP(-4,+4)->PN(+4,-4) valley centerline
    parts.append(
        sc.part(
            "CRC_GlassWest",
            _bm_sloped_glass_tri(
                (-3.86, -3.86, z_hi - 0.04),
                (3.86, -3.86, z_lo - 0.04),
                (-3.86, 3.86, z_hi - 0.04),
            ),
            glass,
            col,
            bevel=0.0,
            smooth=False,
        )
    )
    parts.append(
        sc.part(
            "CRC_GlassNorth",
            _bm_sloped_glass_tri(
                (-3.86, 3.86, z_hi - 0.04),
                (3.86, -3.86, z_lo - 0.04),
                (3.86, 3.86, z_hi - 0.04),
            ),
            glass,
            col,
            bevel=0.0,
            smooth=False,
        )
    )

    # Perimeter wrought-iron high ridges (West & North) & sloped flanking rails (South & East)
    parts.append(sc.part("CRC_RidgeWest", _bm_oriented_bar((-3.86, -4.00, z_hi - 0.08), (-3.86, 4.00, z_hi - 0.08), 0.28, 0.24), iron, col, 0.012))
    parts.append(sc.part("CRC_RidgeNorth", _bm_oriented_bar((-4.00, 3.86, z_hi - 0.08), (4.00, 3.86, z_hi - 0.08), 0.28, 0.24), iron, col, 0.012))
    parts.append(sc.part("CRC_SideSouth", _bm_oriented_bar((-4.00, -3.86, z_hi - 0.08), (4.00, -3.86, z_lo - 0.08), 0.28, 0.24), iron, col, 0.012))
    parts.append(sc.part("CRC_SideEast", _bm_oriented_bar((3.86, 4.00, z_hi - 0.08), (3.86, -4.00, z_lo - 0.08), 0.28, 0.24), iron, col, 0.012))

    # Diagonal wrought-iron valley spine, proud brass flashing cap & oak valley beam underneath
    parts.append(sc.part("CRC_ValleySpine", _bm_oriented_bar((-3.92, 3.92, z_hi - 0.06), (3.92, -3.92, z_lo - 0.06), 0.26, 0.22), iron, col, 0.010))
    parts.append(sc.part("CRC_ValleyBrassCap", _bm_oriented_bar((-3.88, 3.88, z_hi + 0.05), (3.88, -3.88, z_lo + 0.05), 0.11, 0.055), brass, col, 0.005))
    parts.append(sc.part("CRC_ValleyBeamUnder", _bm_oriented_bar((-3.88, 3.88, z_hi - 0.22), (3.88, -3.88, z_lo - 0.22), 0.18, 0.16), oak, col, 0.008))

    # West tri mullions & transverse purlins aligned to x + y = 0 diagonal
    for my in (-1.92, 0.0, 1.92):
        x_end = -my
        if x_end - (-3.86) >= 0.35:
            parts.append(sc.part(f"CRC_MulW_{my:+.2f}", _bm_oriented_bar((-3.86, my, z_w(-3.86) - 0.045), (x_end, my, z_w(x_end) - 0.045), 0.14, 0.17), iron, col, 0.008))
            parts.append(sc.part(f"CRC_ValleyBossM_{my:+.1f}", mp.bm_box((x_end, my, z_w(x_end) - 0.025), (0.22, 0.22, 0.20)), brass, col, 0.006))
    for px in (-1.20, 1.55):
        y_end = -px
        if y_end - (-3.86) >= 0.35:
            parts.append(sc.part(f"CRC_PurW_{px:+.2f}", _bm_oriented_bar((px, -3.86, z_w(px) - 0.04), (px, y_end, z_w(px) - 0.04), 0.13, 0.15), iron, col, 0.008))
            parts.append(sc.part(f"CRC_ValleyBossP_{px:+.1f}", mp.bm_box((px, y_end, z_w(px) - 0.025), (0.20, 0.20, 0.19)), brass, col, 0.006))
        for my in (-1.92, 0.0, 1.92):
            if px + my < -0.25:
                parts.append(sc.part(f"CRC_RosW_{px:+.1f}_{my:+.1f}", mp.bm_box((px, my, z_w(px) - 0.035), (0.21, 0.21, 0.18)), brass, col, 0.006))

    # North tri mullions & transverse purlins mirrored cleanly across x + y = 0
    for mx in (-1.92, 0.0, 1.92):
        y_end = -mx
        if 3.86 - y_end >= 0.35:
            parts.append(sc.part(f"CRC_MulN_{mx:+.2f}", _bm_oriented_bar((mx, 3.86, z_n(3.86) - 0.045), (mx, y_end, z_n(y_end) - 0.045), 0.14, 0.17), iron, col, 0.008))
    for py in (1.20, -1.55):
        x_start = -py
        if 3.86 - x_start >= 0.35:
            parts.append(sc.part(f"CRC_PurN_{py:+.2f}", _bm_oriented_bar((x_start, py, z_n(py) - 0.04), (3.86, py, z_n(py) - 0.04), 0.13, 0.15), iron, col, 0.008))
        for mx in (-1.92, 0.0, 1.92):
            if mx + py > 0.25:
                parts.append(sc.part(f"CRC_RosN_{mx:+.1f}_{py:+.1f}", mp.bm_box((mx, py, z_n(py) - 0.035), (0.21, 0.21, 0.18)), brass, col, 0.006))

    # Four proud brass corner bosses
    for tag, bx, by, bz in (
        ("NN", -3.86, -3.86, z_hi),
        ("NP", -3.86, 3.86, z_hi),
        ("PP", 3.86, 3.86, z_hi),
        ("PN", 3.86, -3.86, z_lo),
    ):
        parts.append(sc.part(f"CRC_CornerBoss_{tag}", mp.bm_box((bx, by, bz - 0.06), (0.34, 0.34, 0.28)), brass, col, 0.010))
    return parts


def _build_roof_out_corner(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Outwards Hip Leaded Conservatory Roof: NP(-4,+4) HIGH (0.20+H), NN/PN/PP LOW (0.20) + 0.46m eaves."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0

    def z_e(x: float) -> float:
        return z_hi - (x + 4.0) * slope

    def z_s(y: float) -> float:
        return z_hi - (4.0 - y) * slope

    z_eave = z_e(4.46)

    # Two triangular crystal glazing panes meeting on the NP(-4,+4)->PN(+4.46,-4.46) hip ridge
    parts.append(
        sc.part(
            "CRO_GlassSouth",
            _bm_sloped_glass_tri(
                (-3.86, 3.86, z_s(3.86) - 0.04),
                (-3.86, -4.34, z_s(-4.34) - 0.04),
                (4.34, -4.34, z_eave - 0.04),
            ),
            glass,
            col,
            bevel=0.0,
            smooth=False,
        )
    )
    parts.append(
        sc.part(
            "CRO_GlassEast",
            _bm_sloped_glass_tri(
                (-3.86, 3.86, z_e(-3.86) - 0.04),
                (4.34, -4.34, z_eave - 0.04),
                (4.34, 3.86, z_e(4.34) - 0.04),
            ),
            glass,
            col,
            bevel=0.0,
            smooth=False,
        )
    )

    # Warm oak outer low eaves (South + East) & wrought-iron sloped gable side rails (West + North)
    parts.append(sc.part("CRO_EaveSouth", _bm_oriented_bar((-4.00, -4.33, z_s(-4.33) - 0.08), (4.46, -4.33, z_s(-4.33) - 0.08), 0.26, 0.24), oak, col, 0.012))
    parts.append(sc.part("CRO_EaveEast", _bm_oriented_bar((4.33, -4.46, z_e(4.33) - 0.08), (4.33, 4.00, z_e(4.33) - 0.08), 0.26, 0.24), oak, col, 0.012))
    parts.append(sc.part("CRO_GableWest", _bm_oriented_bar((-3.86, 4.00, z_s(4.00) - 0.08), (-3.86, -4.46, z_s(-4.46) - 0.08), 0.28, 0.24), iron, col, 0.012))
    parts.append(sc.part("CRO_GableNorth", _bm_oriented_bar((-4.00, 3.86, z_e(-4.00) - 0.08), (4.46, 3.86, z_e(4.46) - 0.08), 0.28, 0.24), iron, col, 0.012))

    # Diagonal wrought-iron hip spine + proud brass cresting bead + underside oak wall-plate beams
    parts.append(sc.part("CRO_HipSpine", _bm_oriented_bar((-3.92, 3.92, z_hi - 0.05), (4.38, -4.38, z_eave - 0.05), 0.26, 0.22), iron, col, 0.010))
    parts.append(sc.part("CRO_HipBrassCrest", _bm_oriented_bar((-3.86, 3.86, z_hi + 0.055), (4.32, -4.32, z_eave + 0.055), 0.11, 0.055), brass, col, 0.005))
    parts.append(sc.part("CRO_WallPlateSouth", mp.bm_box((0.0, -3.92, z_lo - 0.22), (7.92, 0.18, 0.18)), oak, col, 0.008))
    parts.append(sc.part("CRO_WallPlateEast", mp.bm_box((3.92, 0.0, z_lo - 0.22), (0.18, 7.92, 0.18)), oak, col, 0.008))

    # East tri sloped mullions & purlins aligned cleanly to x + y = 0 hip
    for my in (1.92, 0.0, -1.92):
        x_start = -my
        if 4.34 - x_start >= 0.35:
            parts.append(sc.part(f"CRO_MulE_{my:+.2f}", _bm_oriented_bar((x_start, my, z_e(x_start) - 0.045), (4.34, my, z_e(4.34) - 0.045), 0.14, 0.17), iron, col, 0.008))
            parts.append(sc.part(f"CRO_HipBossM_{my:+.1f}", mp.bm_box((x_start, my, z_e(x_start) - 0.02), (0.22, 0.22, 0.20)), brass, col, 0.006))
    for px in (-1.20, 1.55):
        y_end = -px
        if 3.86 - y_end >= 0.35:
            parts.append(sc.part(f"CRO_PurE_{px:+.2f}", _bm_oriented_bar((px, 3.86, z_e(px) - 0.04), (px, y_end, z_e(px) - 0.04), 0.13, 0.15), iron, col, 0.008))
            parts.append(sc.part(f"CRO_HipBossP_{px:+.1f}", mp.bm_box((px, y_end, z_e(px) - 0.02), (0.20, 0.20, 0.19)), brass, col, 0.006))
        for my in (1.92, 0.0, -1.92):
            if px + my > 0.25:
                parts.append(sc.part(f"CRO_RosE_{px:+.1f}_{my:+.1f}", mp.bm_box((px, my, z_e(px) - 0.035), (0.21, 0.21, 0.18)), brass, col, 0.006))

    # South tri sloped mullions & purlins mirrored across x + y = 0
    for mx in (-1.92, 0.0, 1.92):
        y_start = -mx
        if y_start - (-4.34) >= 0.35:
            parts.append(sc.part(f"CRO_MulS_{mx:+.2f}", _bm_oriented_bar((mx, y_start, z_s(y_start) - 0.045), (mx, -4.34, z_s(-4.34) - 0.045), 0.14, 0.17), iron, col, 0.008))
    for py in (1.20, -1.55):
        x_end = -py
        if x_end - (-3.86) >= 0.35:
            parts.append(sc.part(f"CRO_PurS_{py:+.2f}", _bm_oriented_bar((-3.86, py, z_s(py) - 0.04), (x_end, py, z_s(py) - 0.04), 0.13, 0.15), iron, col, 0.008))
        for mx in (-1.92, 0.0, 1.92):
            if mx + py < -0.25:
                parts.append(sc.part(f"CRO_RosS_{mx:+.1f}_{py:+.1f}", mp.bm_box((mx, py, z_s(py) - 0.035), (0.21, 0.21, 0.18)), brass, col, 0.006))

    # Brass apex finial boss & 3 lower corner bosses
    parts.append(sc.part("CRO_ApexBoss", mp.bm_box((-3.86, 3.86, z_hi - 0.05), (0.36, 0.36, 0.30)), brass, col, 0.010))
    for tag, bx, by, bz in (
        ("NN", -3.86, -4.33, z_s(-4.33)),
        ("PP", 4.33, 3.86, z_e(4.33)),
        ("PN", 4.33, -4.33, z_e(4.33)),
    ):
        parts.append(sc.part(f"CRO_CornerBoss_{tag}", mp.bm_box((bx, by, bz - 0.06), (0.34, 0.34, 0.28)), brass, col, 0.010))
    return parts


def main() -> int:
    # 1-4. Straight & Flat Leaded Conservatory Roofs
    for name, icon, rise in (
        ("SM_FF_ConservatoryRoof_Flat", "T_Icon_ConservatoryRoof_Flat", 0.0),
        ("SM_FF_ConservatoryRoof_1m", "T_Icon_ConservatoryRoof_1m", 1.0),
        ("SM_FF_ConservatoryRoof_2m", "T_Icon_ConservatoryRoof_2m", 2.0),
        ("SM_FF_ConservatoryRoof_4m", "T_Icon_ConservatoryRoof_4m", 4.0),
    ):
        z_hi = 0.24 + rise
        z_eave = 0.24 - 0.46 * (rise / 8.0)
        ucx_bm = sc.bm_sloped_quad(-4.00, 4.46, -4.00, 4.00, z_hi, z_eave, z_eave, z_hi, 0.26)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_straight(r, m, c),
            [],
            icon_name=icon,
            qa_name=name,
            az_deg=-38.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_bm)],
        )

    # 5-7. Inwards Valley Corner Roofs (2 convex sloped tri-prisms meeting cleanly at NP->PN)
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        name = f"SM_FF_ConservatoryRoof_InCorner_{tag}"
        z_hi = 0.24 + rise
        z_lo = 0.24
        p_nn = (-4.0, -4.0, z_hi)
        p_np = (-4.0, 4.0, z_hi)
        p_pp = (4.0, 4.0, z_hi)
        p_pn = (4.0, -4.0, z_lo)
        ucx_w = _bm_tri_slab(p_nn, p_pn, p_np, 0.26)
        ucx_n = _bm_tri_slab(p_np, p_pn, p_pp, 0.26)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_in_corner(r, m, c),
            [],
            icon_name=f"T_Icon_ConservatoryRoof_InCorner_{tag}",
            qa_name=name,
            az_deg=-42.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_w), (f"UCX_{name}_02", ucx_n)],
        )

    # 8-10. Outwards Hip Corner Roofs (2 convex sloped tri-prisms meeting cleanly at NP->PN)
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        name = f"SM_FF_ConservatoryRoof_OutCorner_{tag}"
        z_hi = 0.24 + rise
        z_eave = 0.24 - 0.46 * (rise / 8.0)
        p_np = (-4.00, 4.00, z_hi)
        p_nn = (-4.00, -4.46, z_eave)
        p_pp = (4.46, 4.00, z_eave)
        p_pn = (4.46, -4.46, z_eave)
        ucx_y = _bm_tri_slab(p_np, p_nn, p_pn, 0.26)
        ucx_x = _bm_tri_slab(p_np, p_pn, p_pp, 0.26)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_out_corner(r, m, c),
            [],
            icon_name=f"T_Icon_ConservatoryRoof_OutCorner_{tag}",
            qa_name=name,
            az_deg=-38.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_y), (f"UCX_{name}_02", ucx_x)],
        )

    print("[PHASE 3 CONSERVATORY ROOFS COMPLETE] 10 meshes + 10 icon pairs + 10 QA sheets exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
