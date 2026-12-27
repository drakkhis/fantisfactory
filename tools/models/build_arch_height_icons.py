#!/usr/bin/env python3
"""
Batch-render height-specific 3D Cycles PBR icons (512px & 256px) for ALL
multi-height Satisfactory architectural pieces across FantisFactory's
5 Foundation materials (Timber, Stone, Cobble, Iron, Marble) and
3 Wall materials (Timber, Stone, Iron):

  - Foundation (1m, 2m, 4m) x 5
  - HalfFound (1m, 2m, 4m) x 5
  - Ramp (1m, 2m, 4m) x 5
  - DoubleRamp (2m, 4m, 8m) x 5   [true slanted double-ramp profile!]
  - InvRamp (1m, 2m, 4m) x 5
  - RampUpCorner (1m, 2m, 4m) x 5
  - RampDownCorner (1m, 2m, 4m) x 5
  - InvUpCorner (1m, 2m, 4m) x 5
  - InvDownCorner (1m, 2m, 4m) x 5
  - Stairs (1m, 2m, 4m) x 5
  - WallRamp (1m, 2m, 4m, 8m) x 3
  - WallInvRamp (1m, 2m, 4m, 8m) x 3
  - Wall_1m (1m) x 3

Every icon uses the exact true physical proportion so 1m, 2m, 4m (and 8m)
slopes and slab thicknesses are immediately distinguishable at a glance in
the Build Menu, while still passing normalize_icons.py --audit (0.89-0.95
max fill, cy <= 0.51, 0 edge clipping).

Usage:
  /usr/bin/blender --background --python-exit-code 1 \
    --python tools/models/build_arch_height_icons.py
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
from pathlib import Path

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
MODELS_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(MODELS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import build_arch_variant_icons as base  # noqa: E402
from normalize_icons import measure_icon  # noqa: E402

OUT_ICONS = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
QA_SHEET = Path("/tmp/qa_arch_height_icons.png")


# ============================================================================
# HEIGHT-PARAMETERIZED SHAPE BUILDERS
# ============================================================================

def _shape_foundation_h(col, m_body, m_trim, m_dado, h: float):
    parts = []
    trim_h = min(0.28, h * 0.24)
    rim_h = min(0.18, h * 0.16)
    parts.append(base._make_part("Core", mp.bm_box((0, 0, h * 0.5), (7.86, 7.86, max(0.30, h - 0.10))), m_body, col, "body", min(0.05, h * 0.04)))
    parts.append(base._make_part("Base", mp.bm_box((0, 0, trim_h * 0.5), (8.02, 8.02, trim_h)), m_trim, col, "trim", 0.025))
    parts.append(base._make_part("Rim", mp.bm_box((0, 0, h - rim_h * 0.5), (8.04, 8.04, rim_h)), m_body, col, "body", 0.03))
    if h >= 1.8:
        parts.append(base._make_part("Dado", mp.bm_box((0, 0, h * 0.50), (7.96, 7.96, min(0.18, h * 0.08))), m_dado, col, "dado", 0.02))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(base._make_part(f"Pier_{sx}_{sy}", mp.bm_box((sx * 3.84, sy * 3.84, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.0, -12.5, 9.6)), Vector((0.0, 0.0, h * 0.45))


def _shape_half_foundation_h(col, m_body, m_trim, m_dado, h: float):
    parts = []
    trim_h = min(0.26, h * 0.24)
    rim_h = min(0.16, h * 0.16)
    parts.append(base._make_part("Core", mp.bm_box((0, 0, h * 0.5), (7.86, 3.86, max(0.30, h - 0.10))), m_body, col, "body", min(0.045, h * 0.04)))
    parts.append(base._make_part("Base", mp.bm_box((0, 0, trim_h * 0.5), (8.02, 4.02, trim_h)), m_trim, col, "trim", 0.025))
    parts.append(base._make_part("Rim", mp.bm_box((0, 0, h - rim_h * 0.5), (8.04, 4.04, rim_h)), m_body, col, "body", 0.03))
    if h >= 1.8:
        parts.append(base._make_part("Dado", mp.bm_box((0, 0, h * 0.50), (7.94, 3.94, min(0.16, h * 0.08))), m_dado, col, "dado", 0.02))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(base._make_part(f"Pier_{sx}_{sy}", mp.bm_box((sx * 3.84, sy * 1.84, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.02))
    return parts, Vector((12.0, -12.0, 8.8)), Vector((0.0, 0.0, h * 0.45))


def _shape_ramp_h(col, m_body, m_trim, m_dado, h: float):
    # Wedge sloping up from +X (low, Z=h0) to -X (high, Z=h)
    s = 3.95
    h0 = min(0.24, max(0.10, h * 0.08))
    base_h = min(0.26, max(0.12, h * 0.12))
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h0), (s, s, h0), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    parts = [base._make_part("Wedge", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.04, h * 0.025))]
    parts.append(base._make_part("Base", mp.bm_box((0, 0, base_h * 0.5), (8.02, 8.02, base_h)), m_trim, col, "trim", 0.02))
    for sy in (-1.0, 1.0):
        parts.append(base._make_part(f"HighPier_{sy}", mp.bm_box((-3.84, sy * 3.84, h * 0.5), (0.42, 0.42, h + 0.05)), m_trim, col, "trim", 0.02))
        parts.append(base._make_part(f"LowCap_{sy}", mp.bm_box((3.84, sy * 3.84, h0 * 0.5 + 0.04), (0.42, 0.42, h0 + 0.10)), m_trim, col, "trim", 0.015))
    # Lower camera elevation slightly so 1m / 2m / 4m slope angle reads super clearly in profile!
    return parts, Vector((13.0, -13.2, 6.8)), Vector((0.0, 0.0, h * 0.40))


def _shape_double_ramp_h(col, m_body, m_trim, m_dado, total_h: float):
    # True Satisfactory Double Ramp (2m, 4m, or 8m total height):
    # Regular ramp on top + inverted ramp underneath (thick slanted diamond/parallelogram!).
    # Low edge at +X: Z in [0 .. h_mid]; High edge at -X: Z in [h_mid .. total_h]?
    # Wait: in Satisfactory, a Double Ramp is symmetric vertically:
    # At +X (low nose): thin edge at Z = total_h * 0.5 (height = nose_t)
    # At -X (high butt): full height Z in [0 .. total_h]!
    # That makes a crisp, unmistakable double-sloped wedge (top slopes UP, bottom slopes DOWN)!
    s = 3.95
    mid = total_h * 0.5
    nose_half = min(0.20, max(0.08, total_h * 0.045))
    verts = [
        (-s, -s, 0.0), (s, -s, mid - nose_half), (s, s, mid - nose_half), (-s, s, 0.0),
        (-s, -s, total_h), (s, -s, mid + nose_half), (s, s, mid + nose_half), (-s, s, total_h),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    parts = [base._make_part("DoubleWedge", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.04, total_h * 0.018))]
    # Center horizontal belt/seam band on the vertical high back face & corner piers to highlight the double-wedge symmetry
    for sy in (-1.0, 1.0):
        parts.append(base._make_part(f"HighPier_{sy}", mp.bm_box((-3.84, sy * 3.84, total_h * 0.5), (0.44, 0.44, total_h + 0.06)), m_trim, col, "trim", 0.02))
        parts.append(base._make_part(f"NoseCap_{sy}", mp.bm_box((3.84, sy * 3.84, mid), (0.40, 0.40, nose_half * 2.0 + 0.10)), m_trim, col, "trim", 0.015))
    parts.append(base._make_part("MidRib", mp.bm_box((0, 0, mid), (7.80, 8.06, min(0.24, max(0.12, total_h * 0.05)))), m_dado, col, "dado", 0.015))
    cam_dist = 13.4 if total_h <= 4.5 else 15.8
    return parts, Vector((cam_dist, -cam_dist * 1.02, 5.8 + total_h * 0.35)), Vector((0.0, 0.0, mid))


def _shape_inv_ramp_h(col, m_body, m_trim, m_dado, h: float):
    # Inverted overhanging wedge: flat top Z=h, underside rises from -X (Z=0) to +X (Z=h - lip)
    s = 3.95
    lip = min(0.26, max(0.12, h * 0.14))
    h_under = h - lip
    verts = [
        (-s, -s, 0), (s, -s, h_under), (s, s, h_under), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    parts = [base._make_part("InvWedge", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.04, h * 0.025))]
    parts.append(base._make_part("TopRim", mp.bm_box((0, 0, h - lip * 0.45), (8.04, 8.04, lip)), m_trim, col, "trim", 0.02))
    for sy in (-1.0, 1.0):
        parts.append(base._make_part(f"BackPier_{sy}", mp.bm_box((-3.84, sy * 3.84, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.4, -13.2, 5.8)), Vector((0.0, 0.0, h * 0.55))


def _shape_ramp_up_corner_h(col, m_body, m_trim, m_dado, h: float):
    # Pyramid up-corner: back-left (-s, +s) is high (Z=h), other 3 corners low (Z=h0)
    s = 3.95
    h0 = min(0.26, max(0.11, h * 0.09))
    base_h = min(0.26, max(0.12, h * 0.12))
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h0), (s, -s, h0), (s, s, h0), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 7), (5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [base._make_part("UpCorner", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.035, h * 0.022))]
    parts.append(base._make_part("Base", mp.bm_box((0, 0, base_h * 0.5), (8.02, 8.02, base_h)), m_trim, col, "trim", 0.02))
    parts.append(base._make_part("PeakPier", mp.bm_box((-3.84, 3.84, h * 0.5), (0.44, 0.44, h + 0.05)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.2, -13.2, 6.8)), Vector((0.0, 0.0, h * 0.38))


def _shape_ramp_down_corner_h(col, m_body, m_trim, m_dado, h: float):
    # Outer down-corner: 3 corners high (Z=h), front-right (+s, -s) low (Z=h0)
    s = 3.95
    h0 = min(0.26, max(0.11, h * 0.09))
    base_h = min(0.26, max(0.12, h * 0.12))
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h0), (s, s, h), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [base._make_part("DownCorner", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.035, h * 0.022))]
    parts.append(base._make_part("Base", mp.bm_box((0, 0, base_h * 0.5), (8.02, 8.02, base_h)), m_trim, col, "trim", 0.02))
    for cx, cy in ((-3.84, -3.84), (-3.84, 3.84), (3.84, 3.84)):
        parts.append(base._make_part(f"Pier_{cx}_{cy}", mp.bm_box((cx, cy, h * 0.5), (0.42, 0.42, h + 0.05)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.4, -13.4, 7.2)), Vector((0.0, 0.0, h * 0.45))


def _shape_inv_up_corner_h(col, m_body, m_trim, m_dado, h: float):
    s = 3.95
    lip = min(0.26, max(0.12, h * 0.14))
    hu = h - lip
    verts = [
        (-s, -s, hu), (s, -s, hu), (s, s, hu), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (4, 5, 6, 7),
        (0, 3, 1), (1, 3, 2),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [base._make_part("InvUpCorner", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.035, h * 0.022))]
    parts.append(base._make_part("TopRim", mp.bm_box((0, 0, h - lip * 0.45), (8.04, 8.04, lip)), m_trim, col, "trim", 0.02))
    parts.append(base._make_part("CornerPier", mp.bm_box((-3.84, 3.84, h * 0.5), (0.44, 0.44, h + 0.04)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.4, -13.2, 5.8)), Vector((0.0, 0.0, h * 0.55))


def _shape_inv_down_corner_h(col, m_body, m_trim, m_dado, h: float):
    s = 3.95
    lip = min(0.26, max(0.12, h * 0.14))
    hu = h - lip
    verts = [
        (-s, -s, 0), (s, -s, hu), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (4, 5, 6, 7),
        (0, 2, 1), (0, 3, 2),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [base._make_part("InvDownCorner", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.035, h * 0.022))]
    parts.append(base._make_part("TopRim", mp.bm_box((0, 0, h - lip * 0.45), (8.04, 8.04, lip)), m_trim, col, "trim", 0.02))
    for cx, cy in ((-3.84, -3.84), (-3.84, 3.84), (3.84, 3.84)):
        parts.append(base._make_part(f"Pier_{cx}_{cy}", mp.bm_box((cx, cy, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.4, -13.4, 5.8)), Vector((0.0, 0.0, h * 0.52))


def _shape_stairs_h(col, m_body, m_trim, m_dado, h: float):
    parts = []
    n_steps = 3 if h <= 1.2 else (5 if h <= 2.4 else 8)
    step_d = 7.9 / n_steps
    step_h = h / n_steps
    for i in range(n_steps):
        x_center = 3.95 - (i + 0.5) * step_d
        h_cur = (i + 1) * step_h
        parts.append(base._make_part(f"Step_{i}", mp.bm_box((x_center, 0.0, h_cur * 0.5), (step_d + 0.02, 7.64, h_cur)), m_body, col, "body", 0.02))
        parts.append(base._make_part(f"Nose_{i}", mp.bm_box((x_center + step_d * 0.42, 0.0, h_cur - 0.04), (0.14, 7.68, 0.08)), m_dado, col, "dado", 0.012))
    s = 3.95
    h0 = min(0.45, step_h)
    for sy in (-1.0, 1.0):
        y0, y1 = sy * 3.96 - 0.16 * sy, sy * 3.96 + 0.04 * sy
        ymin, ymax = min(y0, y1), max(y0, y1)
        verts = [
            (-s, ymin, 0), (s, ymin, 0), (s, ymax, 0), (-s, ymax, 0),
            (-s, ymin, h + 0.04), (s, ymin, h0), (s, ymax, h0), (-s, ymax, h + 0.04),
        ]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
        parts.append(base._make_part(f"Stringer_{sy}", base._bm_from_verts_faces(verts, faces), m_trim, col, "trim", 0.018))
    base_h = min(0.24, max(0.12, h * 0.12))
    parts.append(base._make_part("Base", mp.bm_box((0, 0, base_h * 0.5), (8.02, 8.02, base_h)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.0, -13.0, 7.0)), Vector((0.0, 0.0, h * 0.42))


def _shape_wall_ramp_h(col, m_body, m_trim, m_void, h: float, inverted: bool = False):
    w, t = 3.96, 0.22
    h0 = min(0.24, max(0.10, h * 0.08))
    if not inverted:
        verts = [
            (-w, -t, 0), (w, -t, 0), (w, t, 0), (-w, t, 0),
            (-w, -t, h), (w, -t, h0), (w, t, h0), (-w, t, h),
        ]
    else:
        verts = [
            (-w, -t, 0), (w, -t, h - h0), (w, t, h - h0), (-w, t, 0),
            (-w, -t, h), (w, -t, h), (w, t, h), (-w, t, h),
        ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    parts = [base._make_part("TriWall", base._bm_from_verts_faces(verts, faces), m_body, col, "body", min(0.03, h * 0.02))]
    parts.append(base._make_part("HighPost", mp.bm_box((-3.82, 0, h * 0.5), (0.36, 0.54, h + 0.06)), m_trim, col, "trim", 0.018))
    sill_h = min(0.26, max(0.12, h * 0.12))
    if not inverted:
        parts.append(base._make_part("BaseSill", mp.bm_box((0, 0, sill_h * 0.5), (8.02, 0.56, sill_h)), m_trim, col, "trim", 0.018))
    else:
        parts.append(base._make_part("TopCap", mp.bm_box((0, 0, h - sill_h * 0.5), (8.02, 0.56, sill_h)), m_trim, col, "trim", 0.018))
    cam_d = 12.2 if h <= 4.5 else 16.0
    return parts, Vector((cam_d * 0.86, -cam_d, 2.2 + h * 0.55)), Vector((0.0, 0.0, h * 0.48))


def _shape_wall_1m(col, m_body, m_trim, m_void):
    h = 1.0
    parts = [
        base._make_part("Body", mp.bm_box((0, 0, h * 0.5), (7.88, 0.42, h - 0.08)), m_body, col, "body", 0.025),
        base._make_part("BaseSill", mp.bm_box((0, 0, 0.11), (8.02, 0.56, 0.22)), m_trim, col, "trim", 0.018),
        base._make_part("TopCap", mp.bm_box((0, 0, h - 0.10), (8.04, 0.58, 0.20)), m_trim, col, "trim", 0.018),
    ]
    for sx in (-3.80, 3.80):
        parts.append(base._make_part(f"Post_{sx}", mp.bm_box((sx, 0, h * 0.5), (0.38, 0.54, h + 0.04)), m_trim, col, "trim", 0.018))
    return parts, Vector((10.5, -12.0, 3.6)), Vector((0.0, 0.0, 0.5))


def main() -> int:
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    base._configure_cycles_gpu(samples=24)
    col = toolkit._get_or_create_collection("Export_Model")
    mats = base._ensure_materials()

    found_sets = [
        ("Timber", mats["M_FF_TimberPlanks"], mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"]),
        ("Stone", mats["M_FF_DressedStoneFoundation"], mats["M_FF_WroughtIron"], mats["M_FF_WroughtIron"]),
        ("Cobble", mats["M_FF_StoneCobble"], mats["M_FF_WroughtIron"], mats["M_FF_WroughtIron"]),
        ("Iron", mats["M_FF_RivetedIronDeck"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"]),
        ("Marble", mats["M_FF_PolishedMarble"], mats["M_FF_Brass"], mats["M_FF_Brass"]),
    ]

    found_height_specs = [
        ("Foundation", _shape_foundation_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("HalfFound", _shape_half_foundation_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("Ramp", _shape_ramp_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("DoubleRamp", _shape_double_ramp_h, [("2m", 2.0), ("4m", 4.0), ("8m", 8.0)]),
        ("InvRamp", _shape_inv_ramp_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("RampUpCorner", _shape_ramp_up_corner_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("RampDownCorner", _shape_ramp_down_corner_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("InvUpCorner", _shape_inv_up_corner_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("InvDownCorner", _shape_inv_down_corner_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
        ("Stairs", _shape_stairs_h, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0)]),
    ]

    wall_sets = [
        ("Timber", mats["M_FF_TimberPlanks"], mats["M_FF_WarmOak"], mats["M_FF_PortVoid"]),
        ("Stone", mats["M_FF_DressedStoneWall"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"]),
        ("Iron", mats["M_FF_IronBastionWall"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"]),
    ]

    wall_height_specs = [
        ("WallRamp", False, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0), ("8m", 8.0)]),
        ("WallInvRamp", True, [("1m", 1.0), ("2m", 2.0), ("4m", 4.0), ("8m", 8.0)]),
    ]

    rendered: list[tuple[str, Path]] = []
    qa_samples: list[tuple[str, Path]] = []
    failed: list[str] = []

    with tempfile.TemporaryDirectory(prefix="ff_arch_h_icons_") as tmpdir:
        raw_png = Path(tmpdir) / "raw.png"
        bpy.context.scene.render.filepath = str(raw_png)

        # 1. Foundation/Ramp/Stair shapes x heights x 5 materials (150 icon pairs)
        for shape_name, builder, heights in found_height_specs:
            for h_tag, h_val in heights:
                base._clear_col(col)
                m0 = found_sets[0]
                parts, cam_loc, cam_target = builder(col, m0[1], m0[2], m0[3], h_val)
                base._setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
                for mat_name, mb, mt, md in found_sets:
                    stem = f"T_Icon_{mat_name}_{shape_name}_{h_tag}"
                    base._swap_materials(parts, mb, mt, md)
                    bpy.ops.render.render(write_still=True)
                    out_512 = OUT_ICONS / f"{stem}_512.png"
                    out_256 = OUT_ICONS / f"{stem}_256.png"
                    base._normalize_and_save(raw_png, out_512, out_256)
                    mf, fw, fh, cy, clipped, _, _ = measure_icon(out_256)
                    if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                        failed.append(f"{stem} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")
                    rendered.append((stem, out_256))
                    if mat_name in ("Timber", "Cobble"):
                        qa_samples.append((stem, out_256))
            print(f"[OK] Rendered {shape_name} x 3 heights x 5 mats ({len(rendered)} total)")

        # 2. Ramp Walls x 4 heights x 3 materials (24 icon pairs)
        for shape_name, inv, heights in wall_height_specs:
            for h_tag, h_val in heights:
                base._clear_col(col)
                m0 = wall_sets[0]
                parts, cam_loc, cam_target = _shape_wall_ramp_h(col, m0[1], m0[2], m0[3], h_val, inverted=inv)
                base._setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
                for mat_name, mb, mt, mv in wall_sets:
                    stem = f"T_Icon_{mat_name}_{shape_name}_{h_tag}"
                    base._swap_materials(parts, mb, mt, mv)
                    bpy.ops.render.render(write_still=True)
                    out_512 = OUT_ICONS / f"{stem}_512.png"
                    out_256 = OUT_ICONS / f"{stem}_256.png"
                    base._normalize_and_save(raw_png, out_512, out_256)
                    mf, fw, fh, cy, clipped, _, _ = measure_icon(out_256)
                    if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                        failed.append(f"{stem} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")
                    rendered.append((stem, out_256))
                    if mat_name == "Timber":
                        qa_samples.append((stem, out_256))
            print(f"[OK] Rendered {shape_name} x 4 heights x 3 mats ({len(rendered)} total)")

        # 3. 1m low walls x 3 materials (3 icon pairs)
        base._clear_col(col)
        m0 = wall_sets[0]
        parts, cam_loc, cam_target = _shape_wall_1m(col, m0[1], m0[2], m0[3])
        base._setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
        for mat_name, mb, mt, mv in wall_sets:
            stem = f"T_Icon_{mat_name}_Wall_1m"
            base._swap_materials(parts, mb, mt, mv)
            bpy.ops.render.render(write_still=True)
            out_512 = OUT_ICONS / f"{stem}_512.png"
            out_256 = OUT_ICONS / f"{stem}_256.png"
            base._normalize_and_save(raw_png, out_512, out_256)
            mf, fw, fh, cy, clipped, _, _ = measure_icon(out_256)
            if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                failed.append(f"{stem} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")
            rendered.append((stem, out_256))
            qa_samples.append((stem, out_256))

    # Build QA comparison sheet showing side-by-side 1m / 2m / 4m (/ 8m) progressions
    cols = 6
    rows = math.ceil(len(qa_samples) / cols)
    cell = 176
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (43, 46, 52, 255))
    draw = ImageDraw.Draw(sheet)
    for idx, (stem, p256) in enumerate(qa_samples):
        r, c = divmod(idx, cols)
        with Image.open(p256) as im:
            thumb = im.convert("RGBA").resize((146, 146), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (c * cell + 15, r * cell + 6), thumb)
        label = stem.replace("T_Icon_", "")[:25]
        draw.text((c * cell + 6, r * cell + 156), label, fill=(235, 235, 240, 255))
    sheet.save(QA_SHEET)

    elapsed = time.time() - t0
    print(f"[DONE] Rendered {len(rendered)} height-variant icon pairs ({len(rendered)*2} PNGs) in {elapsed:.1f}s -> QA: {QA_SHEET}")
    if failed:
        print(f"[WARN] Framing audit issues ({len(failed)}): {failed[:12]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
