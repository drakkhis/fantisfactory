#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 1 Wind Power:
  1. SM_FF_TimberWindmill_Tower (stationary stone plinth, gallery, smock tower, turret cap & power mast)
     - Includes 4 mandatory SOCKET_foot_01..04 empties at exact UE corners (±185, ±185, +100) cm
  2. SM_FF_TimberWindmill_Sails (dynamic rotating 4-blade oak-lattice + woven-linen sail rotor)
     - Pivot strictly at (0, 0, 0), facing +X, blades sweeping YZ plane (UE Roll rotation around X)
  3. Composite 512px/256px UI icons & 3-angle QA sheet (Hero / Rear / Close-Up)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t1_timber_windmill.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier01"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier01"
ICON_DIR = REPO_ROOT / "assets" / "icons" / "tier01"
QA_T1_DIR = REPO_ROOT / "assets" / "qa_renders" / "tier01"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SAIL_MOUNT_LOC = (1.78, 0.0, 9.45)

# Exact mapping: Blender (bx, by, bz) m -> UE (+100*bx, -100*by, +100*bz) cm
WINDMILL_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (1.85, -1.85, 1.00)),
    ("foot_02", (-1.85, -1.85, 1.00)),
    ("foot_03", (-1.85, 1.85, 1.00)),
    ("foot_04", (1.85, 1.85, 1.00)),
]


def _make_cloth_panel_bm(
    r0: float,
    r1: float,
    y0: float,
    y1: float,
    x_center: float,
    thickness: float = 0.022,
) -> bmesh.types.BMesh:
    """Create a tapered trapezoidal cloth panel in local arm coordinates with seam-aligned UVs."""
    bm = bmesh.new()
    hx = thickness * 0.5
    # Slight fullness / belly bow toward windward +X along center-chord
    bow = 0.025
    pts_front = [
        (x_center + hx, y0, r0),
        (x_center + hx + bow, 0.5 * (y0 + y1), r0),
        (x_center + hx, y1, r0),
        (x_center + hx, y1 * 0.94, r1),
        (x_center + hx + bow, 0.5 * (y0 + y1 * 0.94), r1),
        (x_center + hx, y0, r1),
    ]
    verts_f = [bm.verts.new(p) for p in pts_front]
    verts_b = [bm.verts.new((p[0] - thickness, p[1], p[2])) for p in pts_front]

    bm.faces.new(verts_f)
    bm.faces.new(list(reversed(verts_b)))
    for i in range(6):
        jn = (i + 1) % 6
        bm.faces.new((verts_f[i], verts_b[i], verts_b[jn], verts_f[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Preserve local cloth panel UVs so stitched 4x4 canvas seams align parallel to the sail spars
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    y_span = max(abs(y1 - y0), 1e-4)
    r_span = max(abs(r1 - r0), 1e-4)
    for face in bm.faces:
        face[tag_layer] = 1
        for loop in face.loops:
            co = loop.vert.co
            u = ((co.y - y0) / y_span) * 0.50
            v = ((co.z - r0) / r_span) * 1.50
            loop[uv_layer].uv = (u, v)
    return bm


def _make_sail_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_TimberWindmill_Sails centered at (0,0,0), facing +X, sweeping YZ plane."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    canvas = mats["M_FF_SailCanvas"]
    parts: list[bpy.types.Object] = []

    # 1. Rear Iron Windshaft Snout (-0.32..+0.10 m) & Central Iron/Oak Spider Hub (+0.00..+0.46 m)
    parts.append(mp.create_part("Sail_DriveShaft", mp.bm_cylinder((-0.11, 0.0, 0.0), 0.16, 0.44, 16, "X"), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Sail_HubCore", mp.bm_cylinder((0.10, 0.0, 0.0), 0.34, 0.36, 8, "X"), oak, col, 0.016, bevel_segments=1))
    for fx in (-0.05, 0.25):
        parts.append(mp.create_part(f"Sail_HubBand_{fx:.2f}", mp.bm_cylinder((fx, 0.0, 0.0), 0.36, 0.08, 12, "X"), iron, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Sail_NoseCap", mp.bm_cylinder((0.36, 0.0, 0.0), 0.26, 0.18, 12, "X", radius2=0.10), brass, col, 0.01, bevel_segments=1))

    # 2. Four Balanced Latticed Arms (arm 0=+Z, arm 1=-Y, arm 2=-Z, arm 3=+Y when viewed along -X)
    # Build each arm along local +Z, trailing +Y with 14 deg weather angle, then rotate around +X
    arm_tilt = math.radians(14.0)
    tilt_m = Matrix.Rotation(arm_tilt, 4, "Z")

    for k in range(4):
        arm_rot = Matrix.Rotation(math.radians(k * 90.0), 4, "X")
        arm_parts: list[bpy.types.Object] = []

        # Main oak whip/stock tapering radially from r=0.22..4.20 m
        whip_bm = bmesh.new()
        bmesh.ops.create_cube(whip_bm, size=1.0)
        bmesh.ops.transform(whip_bm, matrix=Matrix.Translation((0.0, 0.0, 2.21)) @ Matrix.Diagonal((0.15, 0.17, 3.98, 1.0)), verts=whip_bm.verts)
        for v in whip_bm.verts:
            if v.co.z > 2.2:
                v.co.x *= 0.68
                v.co.y *= 0.68
        bmesh.ops.recalc_face_normals(whip_bm, faces=whip_bm.faces)
        arm_parts.append(mp.create_part(f"Sail_{k}_Whip", whip_bm, oak, col, 0.01, bevel_segments=1))

        # Forged iron poll socket clamp at hub & mid-whip reinforcement sleeve
        arm_parts.append(mp.create_part(f"Sail_{k}_PollClamp", mp.bm_box((0.0, 0.0, 0.48), (0.20, 0.22, 0.36)), iron, col, 0.006, bevel_segments=1))
        arm_parts.append(mp.create_part(f"Sail_{k}_MidBand", mp.bm_box((0.0, 0.0, 2.25), (0.16, 0.18, 0.12)), iron, col, 0.005, bevel_segments=1))

        # Tilted oak lattice sail frame + linen sailcloth panel (r = 0.88..4.12 m, trailing chord Y = -0.14..+0.98 m)
        lattice_objs: list[bpy.types.Object] = []
        # Leading storm strip & outer trailing hem-lath
        lattice_objs.append(mp.create_part(f"Sail_{k}_LeadLath", mp.bm_box((-0.02, -0.16, 2.50), (0.045, 0.075, 3.24)), oak, col, 0.004, bevel_segments=1))
        lattice_objs.append(mp.create_part(f"Sail_{k}_TrailLath", mp.bm_beam((-0.02, 0.96, 0.88), (-0.02, 0.90, 4.12), 0.045, 0.055), oak, col, 0.004, bevel_segments=1))

        # 6 transverse sail bars (uplongs) + 2 intermediate longitudinal stringers
        for bi, rz in enumerate((0.90, 1.54, 2.18, 2.82, 3.46, 4.10)):
            tip_t = (rz - 0.90) / 3.20
            y_end = 0.96 - 0.06 * tip_t
            lattice_objs.append(mp.create_part(f"Sail_{k}_Bar_{bi}", mp.bm_beam((-0.02, -0.16, rz), (-0.02, y_end, rz), 0.042, 0.048), oak, col, 0.004, bevel_segments=1))
        for si, sy in enumerate((0.36, 0.68)):
            lattice_objs.append(mp.create_part(f"Sail_{k}_Str_{si}", mp.bm_beam((-0.015, sy, 0.88), (-0.015, sy * 0.94, 4.12), 0.032, 0.038), oak, col, 0.0, bevel_segments=1))

        # Woven linen canvas sheet mounted across the front face of the oak bars
        canvas_bm = _make_cloth_panel_bm(0.92, 4.08, 0.02, 0.95, x_center=0.022, thickness=0.022)
        lattice_objs.append(mp.create_part(f"Sail_{k}_Canvas", canvas_bm, canvas, col, 0.0, bevel_segments=1))

        # Apply aerodynamic weather tilt & rotational arm angle into baked vertices cleanly
        for lobj in lattice_objs:
            lobj.data.transform(arm_rot @ tilt_m)
        for aobj in arm_parts:
            aobj.data.transform(arm_rot)
        parts.extend(arm_parts)
        parts.extend(lattice_objs)

    return parts


def _make_tower_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build stationary SM_FF_TimberWindmill_Tower (stone plinth, gallery walkway, smock tower, turret cap & power mast)."""
    cobble = mats["M_FF_StoneCobble"]
    dressed = mats["M_FF_DressedStone"]
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    glow = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Chamfered Stone Plinth Base (Z = 0.00..2.10 m, 4.20 m x 4.20 m) & 4 Corner Foot Quoin Piers
    parts.append(mp.create_part("Wm_StonePlinth", mp.bm_frustum(0.00, 1.92, 2.10, 2.10, 1.96, 1.96), cobble, col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("Wm_PlinthCoping", mp.bm_frustum(1.92, 2.10, 2.06, 2.06, 1.96, 1.96), dressed, col, 0.025, bevel_segments=1))
    for _, (fx, fy, _fz) in WINDMILL_SOCKETS:
        parts.append(mp.create_part(f"Wm_CornerQuoin_{fx:.1f}_{fy:.1f}", mp.bm_frustum(0.00, 1.98, 0.36, 0.36, 0.30, 0.30, cx=fx, cy=fy), dressed, col, 0.02, bevel_segments=1))

    # Arched -X Medieval Oak Doorway, Iron Hinges & Bracket Ember Lantern
    parts.append(mp.create_part("Wm_DoorRecess", mp.bm_box((-1.98, 0.0, 0.92), (0.14, 0.96, 1.66)), planks, col, 0.01, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Wm_DoorJamb_{sy}", mp.bm_box((-2.02, sy * 0.56, 0.92), (0.24, 0.22, 1.72)), dressed, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Wm_DoorLintel", mp.bm_box((-2.03, 0.0, 1.82), (0.28, 1.42, 0.22)), dressed, col, 0.015, bevel_segments=1))
    for hz in (0.55, 1.32):
        parts.append(mp.create_part(f"Wm_DoorHinge_{hz:.2f}", mp.bm_box((-2.06, -0.14, hz), (0.04, 0.62, 0.09)), iron, col, 0.005, bevel_segments=1))
    # Hanging forge lantern right of doorway
    parts.append(mp.create_part("Wm_LanternArm", mp.bm_box((-2.16, 0.64, 1.68), (0.34, 0.06, 0.06)), iron, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Wm_LanternCore", mp.bm_cylinder((-2.28, 0.64, 1.48), 0.075, 0.18, 8, "Z"), glow, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Wm_LanternCap", mp.bm_cylinder((-2.28, 0.64, 1.60), 0.11, 0.08, 8, "Z", radius2=0.04), iron, col, 0.005, bevel_segments=1))

    # Small glowing casement windows (offset +X on -Y wall so Power Mast at X=0 never occludes window)
    mp.add_mullioned_window(parts, "Wm_WinS", (0.86, -1.99, 1.18), 0.50, 0.58, 0.14, "-Y", oak, iron, glow, col)
    mp.add_mullioned_window(parts, "Wm_WinN", (0.0, 1.99, 1.18), 0.54, 0.62, 0.14, "+Y", oak, iron, glow, col)

    # 2. Lower Timber Stage (Z = 2.10..3.80 m) with Corner Posts & Diagonal Cross-Bracing
    parts.append(mp.create_part("Wm_LowerTimberBody", mp.bm_frustum(2.10, 3.80, 1.84, 1.84, 1.64, 1.64), planks, col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Wm_LowerPost_{sx}_{sy}", mp.bm_beam((sx * 1.48, sy * 1.48, 2.08), (sx * 1.32, sy * 1.32, 3.80), 0.20, 0.20), oak, col, 0.0, bevel_segments=1))
    for sgn in (-1.0, 1.0):
        # X-bracing on +/-X and +/-Y bays (staying clear outside beveled wall skin)
        parts.append(mp.create_part(f"Wm_LowerBraceXA_{sgn}", mp.bm_beam((sgn * 1.82, -1.25, 2.22), (sgn * 1.64, 1.25, 3.68), 0.11, 0.11), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_LowerBraceXB_{sgn}", mp.bm_beam((sgn * 1.82, 1.25, 2.22), (sgn * 1.64, -1.25, 3.68), 0.11, 0.11), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_LowerBraceYA_{sgn}", mp.bm_beam((-1.25, sgn * 1.82, 2.22), (1.25, sgn * 1.64, 3.68), 0.11, 0.11), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_LowerBraceYB_{sgn}", mp.bm_beam((1.25, sgn * 1.82, 2.22), (-1.25, sgn * 1.64, 3.68), 0.11, 0.11), oak, col, 0.0, bevel_segments=1))

    # 3. Elevated Timber Gallery Walkway (Deck Z = 3.80 m, Top Rail Z = 4.65 m -> 60 cm below lowest sail tip 5.25 m)
    parts.append(mp.create_part("Wm_GalleryDeck", mp.bm_frustum(3.74, 3.88, 2.38, 2.38, 2.38, 2.38), oak, col, 0.018, bevel_segments=1))
    gal_r = 2.26
    gal_ch = gal_r * 0.24
    gal_corners = [
        (-gal_r + gal_ch, -gal_r),
        (gal_r - gal_ch, -gal_r),
        (gal_r, -gal_r + gal_ch),
        (gal_r, gal_r - gal_ch),
        (gal_r - gal_ch, gal_r),
        (-gal_r + gal_ch, gal_r),
        (-gal_r, gal_r - gal_ch),
        (-gal_r, -gal_r + gal_ch),
    ]
    for idx in range(8):
        cx, cy = gal_corners[idx]
        nx, ny = gal_corners[(idx + 1) % 8]
        parts.append(mp.create_part(f"Wm_GalPost_{idx}", mp.bm_box((cx, cy, 4.26), (0.12, 0.12, 0.78)), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_GalTopRail_{idx}", mp.bm_beam((cx, cy, 4.62), (nx, ny, 4.62), 0.11, 0.09), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_GalMidRail_{idx}", mp.bm_beam((cx, cy, 4.26), (nx, ny, 4.26), 0.075, 0.075), oak, col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"Wm_GalKnee_{idx}", mp.bm_beam((cx * 0.74, cy * 0.74, 3.05), (cx * 0.96, cy * 0.96, 3.74), 0.13, 0.13), oak, col, 0.0, bevel_segments=1))

    # 4. Upper Tapered Smock Tower (Z = 3.80..8.25 m; tapers 1.64 -> 1.10 m so >= 32 cm behind sail plane X=1.78)
    parts.append(mp.create_part("Wm_SmockBody", mp.bm_frustum(3.80, 8.25, 1.62, 1.62, 1.08, 1.08), planks, col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Wm_SmockRib_{sx}_{sy}", mp.bm_beam((sx * 1.32, sy * 1.32, 3.86), (sx * 0.88, sy * 0.88, 8.25), 0.16, 0.16), oak, col, 0.0, bevel_segments=1))
    # Horizontal timber girth collars & forged iron compression bands
    for gz in (5.05, 6.55, 7.95):
        t = (gz - 3.80) / (8.25 - 3.80)
        hr = 1.64 + (1.10 - 1.64) * t
        parts.append(mp.create_part(f"Wm_SmockCollar_{gz:.2f}", mp.bm_frustum(gz - 0.08, gz + 0.08, hr + 0.04, hr + 0.04, hr + 0.03, hr + 0.03), iron, col, 0.0, bevel_segments=1))
    # Upper loft mullioned windows on +/-Y
    for wname, wy, norm_ax in (("LoftS", -1.36, "-Y"), ("LoftN", 1.36, "+Y")):
        mp.add_mullioned_window(parts, f"Wm_{wname}", (0.0, wy, 6.25), 0.44, 0.56, 0.12, norm_ax, oak, iron, glow, col)

    # 5. Turret Cap, Gable Roof, Bearing Snout & Tailpole (Z = 8.25..10.60 m)
    parts.append(mp.create_part("Wm_CapCurb", mp.bm_frustum(8.22, 8.38, 1.24, 1.24, 1.24, 1.24), oak, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Wm_CapCabin", mp.bm_box((0.0, 0.0, 8.95), (2.28, 2.04, 1.15)), planks, col, 0.014, bevel_segments=1))
    # Pitched gable roof slopes built explicitly in BMesh (eave y=±1.28 z=9.38 -> ridge y=0 z=10.52)
    for sy in (-1.0, 1.0):
        roof_bm = bmesh.new()
        nx_n, ny_n, nz_n = 0.0, sy * 0.68, 0.73
        inv_l = 1.0 / math.sqrt(ny_n * ny_n + nz_n * nz_n)
        off_y, off_z = 0.13 * ny_n * inv_l, 0.13 * nz_n * inv_l
        p_b = [
            (-1.34, sy * 1.26, 9.38),
            (1.42, sy * 1.26, 9.38),
            (1.42, 0.0, 10.52),
            (-1.34, 0.0, 10.52),
        ]
        bot_v = [roof_bm.verts.new(p) for p in p_b]
        top_v = [roof_bm.verts.new((p[0], p[1] + off_y, p[2] + off_z)) for p in p_b]
        roof_bm.faces.new(list(reversed(bot_v)))
        roof_bm.faces.new(top_v)
        for i in range(4):
            inext = (i + 1) % 4
            roof_bm.faces.new((bot_v[i], bot_v[inext], top_v[inext], top_v[i]))
        parts.append(mp.create_part(f"Wm_CapSlope_{sy}", roof_bm, planks, col, 0.01, bevel_segments=1))
    # Triangular front/rear gable cheeks closing cap attic cleanly
    for end_s, ex in (("F", 1.14), ("R", -1.14)):
        g_bm = bmesh.new()
        v0 = g_bm.verts.new((ex - 0.08, -1.04, 9.48))
        v1 = g_bm.verts.new((ex - 0.08, 1.04, 9.48))
        v2 = g_bm.verts.new((ex - 0.08, 0.0, 10.48))
        b_v = [g_bm.verts.new((ex + 0.08, v.co.y, v.co.z)) for v in (v0, v1, v2)]
        g_bm.faces.new((v0, v1, v2))
        g_bm.faces.new((b_v[2], b_v[1], b_v[0]))
        for i in range(3):
            inext = (i + 1) % 3
            fv, bv = [v0, v1, v2], b_v
            g_bm.faces.new((fv[i], fv[inext], bv[inext], bv[i]))
        parts.append(mp.create_part(f"Wm_CapCheek_{end_s}", g_bm, planks, col, 0.008, bevel_segments=1))

    # Gable verge bargeboards framing front/rear roof slopes cleanly + copper ridge flashing
    for end_s, ex in (("F", 1.28), ("R", -1.24)):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Wm_CapVerge_{end_s}_{sy}", mp.bm_beam((ex, sy * 1.28, 9.38), (ex, 0.0, 10.52), 0.11, 0.13), oak, col, 0.006, bevel_segments=1))
    # Copper ridge flashing & brass weathervane finial spire at top
    parts.append(mp.create_part("Wm_CapRidgeCu", mp.bm_box((0.04, 0.0, 10.60), (2.82, 0.20, 0.12)), copper, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Wm_VanePole", mp.bm_cylinder((0.0, 0.0, 10.94), 0.032, 0.72, 10, "Z"), iron, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_VaneFinial", mp.bm_cylinder((0.0, 0.0, 11.30), 0.08, 0.16, 10, "Z", radius2=0.02), brass, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Wm_VaneArrow", mp.bm_box((0.06, 0.0, 11.14), (0.62, 0.025, 0.10)), brass, col, 0.0, bevel_segments=1))

    # Front +X Windshaft Bearing Housing + Brass Thrust Bushing at (1.55, 0, 9.45)
    parts.append(mp.create_part("Wm_BearingBox", mp.bm_box((1.30, 0.0, 9.45), (0.48, 0.54, 0.48)), iron, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Wm_BearingFlange", mp.bm_cylinder((1.58, 0.0, 9.45), 0.25, 0.16, 14, "X"), brass, col, 0.008, bevel_segments=1))

    # Rear -X Oak Tailpole / Luffing Beam descending from cap down near the gallery
    parts.append(mp.create_part("Wm_TailPole", mp.bm_beam((-1.02, 0.0, 8.58), (-2.12, 0.0, 4.92), 0.16, 0.16), oak, col, 0.008, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Wm_TailStrut_{sy}", mp.bm_beam((-0.96, sy * 0.58, 8.38), (-1.62, 0.0, 6.58), 0.11, 0.11), oak, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_TailRing", mp.bm_tube_ring((-2.14, 0.0, 4.90), 0.14, 0.09, 0.06, 12, "X"), iron, col, 0.0, bevel_segments=1))

    # 6. Grounded Power Mast centered at exact Blender (0.0, -2.45, 3.35) -> UE (0, +245, +335)
    pm_x, pm_y, pm_z = 0.0, -2.45, 3.35
    parts.append(mp.create_part("Wm_PowPlinth", mp.bm_frustum(0.00, 0.92, 0.48, 0.48, 0.36, 0.36, cx=pm_x, cy=pm_y), dressed, col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowPost", mp.bm_box((pm_x, pm_y, 2.02), (0.24, 0.24, 2.52)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowTieH", mp.bm_beam((0.0, -1.88, 1.98), (pm_x, pm_y, 1.98), 0.18, 0.18), oak, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowBraceDiag", mp.bm_beam((0.0, -1.78, 2.15), (pm_x, pm_y, 3.05), 0.14, 0.14), oak, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowRing", mp.bm_tube_ring((pm_x, pm_y, pm_z - 0.10), 0.22, 0.14, 0.14, 14, "Z"), iron, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowCoil", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.11, 0.24, 12, "Z"), brass, col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Wm_PowTerminal", mp.bm_cylinder((pm_x, pm_y, pm_z + 0.06), 0.075, 0.18, 10, "Z"), copper, col, 0.0, bevel_segments=1))

    return parts


def build_timber_windmill() -> int:
    lights = [
        ("Studio_Key_Light", Vector((18.0, -16.0, 18.0)), 6200.0, 10.0),
        ("Studio_Fill_Light", Vector((-16.0, -10.0, 11.0)), 2600.0, 12.0),
        ("Studio_Rim_Light", Vector((-12.0, 16.0, 15.0)), 3400.0, 9.0),
    ]
    cam_loc = Vector((15.8, -14.2, 9.8))
    target = Vector((0.35, -0.10, 6.75))

    # 1. Stationary Tower Mesh + Sockets + UCX
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_tower = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    tower_parts = _make_tower_parts(mats, col_tower)

    ucx_tower = [
        ("UCX_SM_FF_TimberWindmill_Tower_01", (0.0, 0.0, 1.05), (4.20, 4.20, 2.10)),
        ("UCX_SM_FF_TimberWindmill_Tower_02", (0.0, 0.0, 5.20), (3.40, 3.40, 6.20)),
        ("UCX_SM_FF_TimberWindmill_Tower_03", (0.0, -2.45, 1.70), (0.60, 0.60, 3.40)),
        ("UCX_SM_FF_TimberWindmill_Tower_Cap", (0.0, 0.0, 9.80), (2.70, 2.70, 3.00)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberWindmill_Tower",
        parts=tower_parts,
        ucx_boxes=ucx_tower,
        export_col=col_tower,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_TimberWindmill_Tower.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TimberWindmill_Tower.fbx",
        cam_lens=40.0,
        texels_per_meter=0.36,
        sockets=WINDMILL_SOCKETS,
    )

    # 2. Rotating Sail Rotor Mesh (pivot at (0,0,0), facing +X, YZ plane)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_sails = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    sail_parts = _make_sail_parts(mats, col_sails)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberWindmill_Sails",
        parts=sail_parts,
        ucx_boxes=[],
        export_col=col_sails,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((9.5, -9.5, 4.0)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_TimberWindmill_Sails.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TimberWindmill_Sails.fbx",
        cam_lens=40.0,
        texels_per_meter=0.45,
    )

    # 3. Composite Assembled Icon + 3-angle QA render (Tower + Sails mounted at (1.78, 0.0, 9.45), roll=22 deg)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for obj in _make_tower_parts(mats, col_comp):
        mp.apply_box_uv(obj.data, 0.36, True)
        mp.apply_weighted_normals(obj)
    for obj in _make_sail_parts(mats, col_comp):
        mp.apply_box_uv(obj.data, 0.45, True)
        mp.apply_weighted_normals(obj)
        obj.rotation_euler.x = math.radians(22.0)
        obj.location = SAIL_MOUNT_LOC

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_TimberWindmill.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(
        comp_blend,
        ICON_DIR / "T_Icon_TimberWindmill_256.png",
        ICON_DIR / "T_Icon_TimberWindmill_512.png",
    )
    mp.render_qa_sheet(
        comp_blend,
        QA_T1_DIR / "QA_TimberWindmill.png",
        cam_loc,
        target,
        cam_lens=40.0,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_windmill())
