#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for The Spire of Ascension — Phase 3 (plus Phase 2 Animated Halo):
  - SM_FF_SpireOfAscension_Phase3   (72m Gothic-Arcane citadel core, 15 leg sockets, 6 gated conveyor bays w/ PortVoid, <= 22k tris)
  - SM_FF_SpireP3_FloatingButtresses(4 hovering basalt/Sun-Gold buttress monoliths at R=14.5m, <= 6k tris; attach Z=3100cm)
  - SM_FF_SpireP3_AstrolabeOuter    (22-deg tilted brass/Sun-Gold outer armillary ring R=10.6..11.6m, <= 4k tris; Z=4600cm)
  - SM_FF_SpireP3_AstrolabeInner    (-32-deg counter-rotating Sun-Gold + cyan jewel ring R=7.6..8.4m, <= 3.5k tris; Z=4600cm)
  - SM_FF_SpireP3_ArcaneBeacons     (8 brass-caged hovering cyan crystal beacon prisms R=6.8m, <= 3.5k tris; Z=5850cm)
  - SM_FF_SpireP2_AstrolabeRing     (16-deg geared brass/copper halo ring for Phase 2 Spire R=6.9..7.6m, <= 3k tris; Z=3280cm)

Also exports composite T_Icon_SpireOfAscension_Phase3_{256,512}.png & QA_SM_FF_SpireOfAscension_Phase3_Assembled.png.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_spire_phase3.py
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
import build_t0_spire_phase1 as spire1  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "spire"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SPIRE_LIGHTS = [
    ("Studio_Key_Light", Vector((-68.0, -76.0, 92.0)), 240000.0, 42.0),
    ("Studio_Fill_Light", Vector((66.0, -56.0, 56.0)), 110000.0, 46.0),
    ("Studio_Rim_Light", Vector((48.0, 74.0, 84.0)), 145000.0, 40.0),
]

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((28.0, -32.0, 26.0)), 32000.0, 16.0),
    ("Studio_Fill_Light", Vector((-26.0, -20.0, 14.0)), 15000.0, 18.0),
    ("Studio_Rim_Light", Vector((-16.0, 28.0, 24.0)), 21000.0, 16.0),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 42.0,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1, smooth=smooth, sharp_angle_deg=sharp_deg)


def _bm_tilted_ring(r_out: float, r_in: float, depth: float, rot_deg: tuple[float, float, float], segs: int = 28) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_out, r_in, depth, segs, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
    return bm


def _bm_crystal_spire(
    center: tuple[float, float, float],
    rad: float,
    height: float,
    sides: int = 6,
    invert: bool = False,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    s_dir = -1.0 if invert else 1.0
    rim = []
    shoulder = []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        rim.append(bm.verts.new((rad * c, rad * s, 0.0)))
        shoulder.append(bm.verts.new((rad * 0.86 * c, rad * 0.86 * s, s_dir * height * 0.58)))
    apex = bm.verts.new((0.0, 0.0, s_dir * height))
    bm.faces.new(rim if invert else list(reversed(rim)))
    for k in range(sides):
        kn = (k + 1) % sides
        if invert:
            bm.faces.new((rim[kn], rim[k], shoulder[k], shoulder[kn]))
            bm.faces.new((shoulder[kn], shoulder[k], apex))
        else:
            bm.faces.new((rim[k], rim[kn], shoulder[kn], shoulder[k]))
            bm.faces.new((shoulder[k], shoulder[kn], apex))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    return bm


def _make_spire3_core_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    patina = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mahogany = mats["M_FF_Mahogany"]
    ember = mats["M_FF_EmberGlow"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Monumental Gothic-Arcane Citadel Ring (Z = 0..6.4m) + 16 Buttress Bastions
    parts.append(_p("S3_CoreDeck", mp.bm_cylinder((0.0, 0.0, 2.91), 18.20, 5.82, 24, "Z"), basalt, col, 0.04))
    parts.append(_p("S3_DeckSlab", mp.bm_cylinder((0.0, 0.0, 5.96), 19.35, 0.44, 24, "Z"), stone, col, 0.04))
    n_seg = 16
    for k in range(n_seg):
        th = 2.0 * math.pi * (k + 0.5) / float(n_seg)
        yaw = math.degrees(th)
        parts.append(_p(f"S3_RingWall_{k}", mp.bm_box((15.60 * math.cos(th), 15.60 * math.sin(th), 2.86), (6.60, 6.20, 5.72), (0.0, 0.0, yaw)), basalt, col, 0.03))
        parts.append(_p(f"S3_Buttress_{k}", mp.bm_box((19.35 * math.cos(th), 19.35 * math.sin(th), 3.30), (1.85, 1.65, 6.60), (0.0, 0.0, yaw)), stone, col, 0.03))

    # 2. All 15 Exact Vanilla Leg Socket Plinths & Spurs
    for idx, (sname, (fx, fy, _fz)) in enumerate(spire1.SPIRE_SOCKETS):
        parts.append(_p(f"S3_SocketPlinth_{sname}", mp.bm_frustum(0.0, 1.15, 1.35, 1.35, 1.05, 1.05, cx=fx, cy=fy), stone, col, 0.03))
        r_foot = math.hypot(fx, fy)
        if r_foot > 19.5:
            parts.append(_p(f"S3_SocketSpur_{idx}", mp.bm_beam((fx, fy, 0.65), (fx * (18.2 / r_foot), fy * (18.2 / r_foot), 2.40), 1.45, 1.25), basalt, col, 0.03))

    # 3. Twin Upgraded Clockwork-Gothic Gatehouses (preserves exact X=12,15,18 Y=+-20 Z=1.0 + PortVoids!) + Front Ladders
    spire1._add_conveyor_gatehouse(+1.0, stone, basalt, mahogany, brass, iron, col, parts)
    spire1._add_conveyor_gatehouse(-1.0, stone, basalt, mahogany, brass, iron, col, parts)
    for side_y in (-1.0, 1.0):
        ly = side_y * 12.80
        parts.append(_p(f"S3_Stair_{side_y}", mp.bm_box((20.80, ly, 2.65), (4.20, 2.80, 5.30)), stone, col, 0.03))
        for sy_rail in (-1.0, 1.0):
            parts.append(_p(f"S3_LadRail_{side_y}_{sy_rail}", mp.bm_box((22.35, ly + sy_rail * 0.36, 3.05), (0.14, 0.14, 6.10)), iron, col, 0.0))
        for r in range(14):
            parts.append(_p(f"S3_LadRung_{side_y}_{r}", mp.bm_cylinder((22.35, ly, 0.45 + r * 0.42), 0.045, 0.72, 6, "Y"), brass, col, 0.0, False))

    # 4. Towering 4-Tier Gothic-Arcane Cathedral Core (Z = 6.1 .. 54.0 m)
    spire_tiers = [
        (6.10, 18.20, 9.60, 8.20, basalt, stone),
        (18.20, 31.00, 7.50, 6.00, stone, brass),
        (31.00, 43.20, 5.40, 4.30, basalt, gold),
        (43.20, 54.00, 3.90, 2.85, stone, gold),
    ]
    for idx, (z0, z1, r0, r1, wall_m, trim_m) in enumerate(spire_tiers):
        parts.append(_p(f"S3_KeepTier_{idx}", mp.bm_cylinder((0.0, 0.0, (z0 + z1) * 0.5), r0, z1 - z0, 8, "Z", radius2=r1), wall_m, col, 0.04))
        parts.append(_p(f"S3_KeepCornice_{idx}", mp.bm_cylinder((0.0, 0.0, z1), r1 + 0.65, 0.72, 8, "Z", radius2=r1 + 0.35), trim_m, col, 0.03))

    # 8 Dramatic Vertical Basalt Ribs & Glowing Cyan Ley-Conduit Channels running Z=6.2..49.0m
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        yaw = math.degrees(th)
        p_rib_bot = (8.90 * c, 8.90 * s, 6.20)
        p_rib_top = (3.45 * c, 3.45 * s, 48.00)
        parts.append(_p(f"S3_LeyRib_{idx}", mp.bm_beam(p_rib_bot, p_rib_top, 0.85, 0.85), basalt, col, 0.02))
        parts.append(_p(f"S3_LeyChan_{idx}", mp.bm_beam((9.32 * c, 9.32 * s, 7.20), (3.86 * c, 3.86 * s, 47.20), 0.34, 0.24), cyan, col, 0.0))

        # Arched lancet glow windows at lower nave & mid gallery
        th_w = math.radians(idx * 45.0 + 22.5)
        cw, sw = math.cos(th_w), math.sin(th_w)
        parts.append(_p(f"S3_LancetLower_{idx}", mp.bm_box((8.45 * cw, 8.45 * sw, 11.80), (0.45, 1.45, 6.40), (0.0, 0.0, math.degrees(th_w))), ember, col, 0.0))
        parts.append(_p(f"S3_LancetMid_{idx}", mp.bm_box((6.20 * cw, 6.20 * sw, 24.40), (0.40, 1.05, 5.20), (0.0, 0.0, math.degrees(th_w))), cyan, col, 0.0))

    # 5. 8 Grounded Gothic Buttress Towers + Double Flyers + Hearth Brazier Crowns (R=16.0m)
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        px, py = 16.00 * c, 16.00 * s
        parts.append(_p(f"S3_OuterPier_{idx}", mp.bm_frustum(6.10, 17.80, 1.65, 1.65, 1.15, 1.15, px, py), basalt, col, 0.04))
        parts.append(_p(f"S3_OuterCap_{idx}", mp.bm_cylinder((px, py, 18.20), 1.42, 0.65, 8, "Z"), stone, col, 0.02))
        parts.append(_p(f"S3_OuterSpire_{idx}", mp.bm_frustum(18.50, 22.60, 0.92, 0.92, 0.14, 0.14, px, py), patina, col, 0.02))
        parts.append(_p(f"S3_OuterBrazier_{idx}", mp.bm_cylinder((px, py, 22.90), 0.36, 0.65, 8, "Z", radius2=0.14), ember, col, 0.0))
        parts.append(_p(f"S3_FlyerLow_{idx}", mp.bm_beam((px, py, 11.40), (8.20 * c, 8.20 * s, 16.80), 1.05, 1.30), stone, col, 0.02))
        parts.append(_p(f"S3_FlyerHigh_{idx}", mp.bm_beam((px, py, 16.20), (6.10 * c, 6.10 * s, 26.20), 0.90, 1.15), basalt, col, 0.02))

    # 6. High Sun-Gold & Arcane Crystal Pinnacle (Z = 54.0 .. 72.0 m)
    parts.append(_p("S3_CrownDrum", mp.bm_cylinder((0.0, 0.0, 56.80), 2.70, 5.60, 8, "Z", radius2=1.95), brass, col, 0.03))
    parts.append(_p("S3_CrownCollar", mp.bm_tube_ring((0.0, 0.0, 58.60), 3.65, 2.25, 0.68, 16, "Z"), gold, col, 0.02))
    parts.append(_p("S3_CrownCone", mp.bm_cylinder((0.0, 0.0, 62.60), 1.85, 6.20, 8, "Z", radius2=0.55), patina, col, 0.02))
    parts.append(_p("S3_CrownCradle", mp.bm_cylinder((0.0, 0.0, 66.00), 1.10, 0.90, 8, "Z", radius2=0.80), gold, col, 0.02))
    parts.append(_p("S3_ApexObelisk", _bm_crystal_spire((0.0, 0.0, 66.20), 0.85, 5.80, sides=6), cyan, col, 0.0))
    parts.append(_p("S3_CopperCollar", mp.bm_tube_ring((0.0, 0.0, 68.20), 1.02, 0.72, 0.35, 12, "Z"), copper, col, 0.01))
    return parts


def _make_floating_buttress_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """4 hovering gothic buttress monoliths at R=14.5m around (0,0,0), spanning Z=-5.5..+5.5m."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    for idx in range(4):
        th = math.radians(idx * 90.0 + 45.0)
        c, s = math.cos(th), math.sin(th)
        yaw = math.degrees(th)
        rx, ry = 14.50 * c, 14.50 * s
        parts.append(_p(f"FB_Core_{idx}", mp.bm_box((rx, ry, 0.20), (2.40, 2.10, 6.20), (0.0, 0.0, yaw)), basalt, col, 0.04))
        parts.append(_p(f"FB_Shoulder_{idx}", mp.bm_box((rx, ry, 2.80), (2.75, 2.45, 0.75), (0.0, 0.0, yaw)), stone, col, 0.03))
        parts.append(_p(f"FB_GoldBand_{idx}", mp.bm_box((rx, ry, -0.30), (2.60, 2.30, 0.55), (0.0, 0.0, yaw)), gold, col, 0.02))
        parts.append(_p(f"FB_Pinnacle_{idx}", _bm_crystal_spire((rx, ry, 3.15), 1.35, 3.35, sides=4), stone, col, 0.02))
        parts.append(_p(f"FB_ApexPip_{idx}", _bm_crystal_spire((rx, ry, 6.20), 0.42, 0.95, sides=6), cyan, col, 0.0))
        parts.append(_p(f"FB_LevCradle_{idx}", mp.bm_box((rx, ry, -3.15), (2.25, 1.95, 0.60), (0.0, 0.0, yaw)), brass, col, 0.02))
        parts.append(_p(f"FB_LevCrystal_{idx}", _bm_crystal_spire((rx, ry, -3.25), 0.95, 2.45, sides=6, invert=True), cyan, col, 0.0))
        # Inward harmonic crystal emitter & brass flange seated on inner body face (points toward spire core)
        ex, ey = 13.15 * c, 13.15 * s
        parts.append(_p(f"FB_EmitFlange_{idx}", mp.bm_box((ex, ey, 0.45), (0.55, 1.25, 1.25), (0.0, 0.0, yaw)), brass, col, 0.02))
        emit_bm = _bm_crystal_spire((0.0, 0.0, 0.0), 0.44, 1.55, sides=6)
        emit_rot = Euler((0.0, math.radians(-90.0), th), "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(emit_bm, matrix=Matrix.Translation((ex, ey, 0.45)) @ emit_rot, verts=emit_bm.verts)
        parts.append(_p(f"FB_EmitCrystal_{idx}", emit_bm, cyan, col, 0.0))
    return parts


def _make_astrolabe_outer_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """22-deg tilted giant Brass & Sun-Gold celestial armillary ring around (0,0,0), R=10.6..11.6m."""
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    rot_deg = (22.0, 12.0, 0.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    parts.append(_p("AstroOut_Ring", _bm_tilted_ring(11.60, 10.60, 0.78, rot_deg, 44), brass, col, 0.0, True, 50.0))
    parts.append(_p("AstroOut_Trim", _bm_tilted_ring(11.75, 11.25, 0.28, rot_deg, 44), gold, col, 0.0, True, 50.0))

    for k in range(12):
        th = 2.0 * math.pi * k / 12.0
        p = rot_m @ Vector((11.65 * math.cos(th), 11.65 * math.sin(th), 0.0))
        parts.append(_p(f"AstroOut_Boss_{k}", mp.bm_box((p.x, p.y, p.z), (0.65, 0.65, 0.92), rot_deg), gold, col, 0.02))
    for k in range(4):
        th = 2.0 * math.pi * k / 4.0
        p0 = rot_m @ Vector((10.65 * math.cos(th), 10.65 * math.sin(th), 0.0))
        p1 = rot_m @ Vector((9.45 * math.cos(th), 9.45 * math.sin(th), 0.0))
        parts.append(_p(f"AstroOut_Vane_{k}", mp.bm_beam((p0.x, p0.y, p0.z), (p1.x, p1.y, p1.z), 0.34, 0.38), iron, col, 0.01))
    return parts


def _make_astrolabe_inner_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """-32-deg counter-rotating Sun-Gold armillary ring around (0,0,0), R=7.6..8.4m + 8 cyan star jewels."""
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    rot_deg = (-32.0, 16.0, 25.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    parts.append(_p("AstroIn_MainRing", _bm_tilted_ring(8.40, 7.60, 0.64, rot_deg, 40), gold, col, 0.015, True, 50.0))
    parts.append(_p("AstroIn_OrthoRing", _bm_tilted_ring(8.20, 7.65, 0.42, (rot_deg[0] + 58.0, -rot_deg[1], 15.0), 36), brass, col, 0.015, True, 50.0))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        p = rot_m @ Vector((8.48 * math.cos(th), 8.48 * math.sin(th), 0.0))
        parts.append(_p(f"AstroIn_Star_{k}", mp.bm_cylinder((p.x, p.y, p.z), 0.40, 0.56, 8, "Z"), cyan, col, 0.0))
    return parts


def _make_beacons_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Crown ring of 8 hovering brass-caged cyan crystal beacon prisms around (0,0,0) at R=6.8m."""
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        bx, by = 6.80 * math.cos(th), 6.80 * math.sin(th)
        yaw = math.degrees(th)
        parts.append(_p(f"Beacon_CageBot_{k}", mp.bm_cylinder((bx, by, -1.25), 0.56, 0.45, 6, "Z"), brass, col, 0.02))
        parts.append(_p(f"Beacon_CageTop_{k}", mp.bm_cylinder((bx, by, 1.25), 0.56, 0.45, 6, "Z"), gold, col, 0.02))
        for j in range(3):
            ta = math.radians(yaw + j * 120.0)
            sx, sy = bx + 0.42 * math.cos(ta), by + 0.42 * math.sin(ta)
            parts.append(_p(f"Beacon_Rib_{k}_{j}", mp.bm_box((sx, sy, 0.0), (0.11, 0.11, 2.35), (0.0, 0.0, math.degrees(ta))), brass, col, 0.0))
        parts.append(_p(f"Beacon_GemTop_{k}", _bm_crystal_spire((bx, by, 0.0), 0.36, 1.30, sides=6), cyan, col, 0.0))
        parts.append(_p(f"Beacon_GemBot_{k}", _bm_crystal_spire((bx, by, 0.0), 0.36, 1.30, sides=6, invert=True), cyan, col, 0.0))
    return parts


def _make_phase2_halo_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """16-deg geared Brass & Copper astrolabe halo ring for Phase 2 Spire around (0,0,0), R=6.9..7.6m."""
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    sunglow = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    rot_deg = (16.0, -8.0, 0.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    parts.append(_p("P2Halo_Ring", _bm_tilted_ring(7.60, 6.90, 0.58, rot_deg, 40), brass, col, 0.015, True, 50.0))
    parts.append(_p("P2Halo_InnerBand", _bm_tilted_ring(7.10, 6.70, 0.72, rot_deg, 36), copper, col, 0.015, True, 50.0))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        p = rot_m @ Vector((7.72 * math.cos(th), 7.72 * math.sin(th), 0.0))
        parts.append(_p(f"P2Halo_Pip_{k}", mp.bm_cylinder((p.x, p.y, p.z), 0.28, 0.46, 8, "Z"), sunglow, col, 0.0))
    return parts


def _export_submesh(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    texels: float = 0.22,
    qa_out: Path | None = None,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    if name == "SM_FF_SpireOfAscension_Phase3":
        ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
        ref_col.hide_viewport = True
        ref_col.hide_render = True
        mp.import_vanilla_ref(spire1.REF_GLB, ref_col)
    parts = builder(mats, col)
    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        cam_lens=34.0,
        texels_per_meter=texels,
        sockets=sockets,
        qa_out=qa_out,
        ucx_bmeshes=ucx_bmeshes,
    )


def _render_assembled_phase3_showcase() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    for o in _make_spire3_core_parts(mats, col):
        mp.apply_box_uv(o.data, 0.16, True)
        mp.apply_weighted_normals(o)
    attachments = [
        (_make_floating_buttress_parts, Vector((0.0, 0.0, 31.0))),
        (_make_astrolabe_outer_parts, Vector((0.0, 0.0, 46.0))),
        (_make_astrolabe_inner_parts, Vector((0.0, 0.0, 46.0))),
        (_make_beacons_parts, Vector((0.0, 0.0, 58.5))),
    ]
    for fn, offset in attachments:
        for o in fn(mats, col):
            mp.apply_box_uv(o.data, 0.24, True)
            mp.apply_weighted_normals(o)
            o.location = offset

    cam_loc = Vector((66.0, -76.0, 50.0))
    target = Vector((0.0, 0.0, 31.0))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 30.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in SPIRE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_SpireOfAscension_Phase3.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(
        comp_blend,
        ICON_DIR / "T_Icon_SpireOfAscension_Phase3_256.png",
        ICON_DIR / "T_Icon_SpireOfAscension_Phase3_512.png",
    )
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_SpireOfAscension_Phase3_Assembled.png", cam_loc, target, cam_lens=30.0)


def main() -> int:
    core_name = "SM_FF_SpireOfAscension_Phase3"
    phase3_upper_ucx: list[tuple[str, bmesh.types.BMesh]] = [
        (f"UCX_{core_name}_KeepTier0", mp.bm_cylinder((0.0, 0.0, 12.15), 9.65, 12.10, 8, "Z", radius2=8.25)),
        (f"UCX_{core_name}_KeepTier1", mp.bm_cylinder((0.0, 0.0, 24.60), 7.55, 12.80, 8, "Z", radius2=6.05)),
        (f"UCX_{core_name}_KeepTier2", mp.bm_cylinder((0.0, 0.0, 37.10), 5.45, 12.20, 8, "Z", radius2=4.35)),
        (f"UCX_{core_name}_KeepTier3", mp.bm_cylinder((0.0, 0.0, 48.60), 3.95, 10.80, 8, "Z", radius2=2.90)),
        (f"UCX_{core_name}_CrownDrum", mp.bm_cylinder((0.0, 0.0, 56.80), 2.75, 5.60, 8, "Z", radius2=1.95)),
        (f"UCX_{core_name}_CrownApex", mp.bm_cylinder((0.0, 0.0, 65.80), 1.90, 12.40, 8, "Z", radius2=0.40)),
    ]
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        px, py = 16.00 * c, 16.00 * s
        phase3_upper_ucx.extend([
            (f"UCX_{core_name}_OuterPier{idx}", mp.bm_frustum(6.10, 22.60, 1.68, 1.68, 0.35, 0.35, px, py)),
            (f"UCX_{core_name}_FlyerLow{idx}", mp.bm_beam((px, py, 11.40), (8.20 * c, 8.20 * s, 16.80), 1.08, 1.34)),
            (f"UCX_{core_name}_FlyerHigh{idx}", mp.bm_beam((px, py, 16.20), (6.10 * c, 6.10 * s, 26.20), 0.94, 1.20)),
        ])
    core_ucx_bmeshes = spire1.build_spire_base_ucx(core_name) + phase3_upper_ucx
    _export_submesh(
        core_name,
        _make_spire3_core_parts,
        [],
        Vector((62.0, -70.0, 48.0)),
        Vector((1.0, 0.0, 29.0)),
        SPIRE_LIGHTS,
        sockets=spire1.SPIRE_SOCKETS,
        texels=0.16,
        qa_out=QA_DIR / "QA_SM_FF_SpireOfAscension_Phase3.png",
        ucx_bmeshes=core_ucx_bmeshes,
    )
    _export_submesh("SM_FF_SpireP3_FloatingButtresses", _make_floating_buttress_parts, [], Vector((28.0, -30.0, 14.0)), Vector((0.0, 0.0, 0.0)), SUB_LIGHTS, qa_out=QA_DIR / "QA_SM_FF_SpireP3_FloatingButtresses.png")
    _export_submesh("SM_FF_SpireP3_AstrolabeOuter", _make_astrolabe_outer_parts, [], Vector((22.0, -24.0, 14.0)), Vector((0.0, 0.0, 0.0)), SUB_LIGHTS, qa_out=QA_DIR / "QA_SM_FF_SpireP3_AstrolabeOuter.png")
    _export_submesh("SM_FF_SpireP3_AstrolabeInner", _make_astrolabe_inner_parts, [], Vector((18.0, -20.0, 11.0)), Vector((0.0, 0.0, 0.0)), SUB_LIGHTS, qa_out=QA_DIR / "QA_SM_FF_SpireP3_AstrolabeInner.png")
    _export_submesh("SM_FF_SpireP3_ArcaneBeacons", _make_beacons_parts, [], Vector((16.0, -18.0, 9.0)), Vector((0.0, 0.0, 0.0)), SUB_LIGHTS, qa_out=QA_DIR / "QA_SM_FF_SpireP3_ArcaneBeacons.png")
    _export_submesh("SM_FF_SpireP2_AstrolabeRing", _make_phase2_halo_parts, [], Vector((17.0, -18.0, 10.0)), Vector((0.0, 0.0, 0.0)), SUB_LIGHTS, qa_out=QA_DIR / "QA_SM_FF_SpireP2_AstrolabeRing.png")
    _render_assembled_phase3_showcase()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
