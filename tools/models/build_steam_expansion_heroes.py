#!/usr/bin/env python3
"""
Blender 5.3.0 Concept-Faithful Pathway A/C Hero & Icon Builder for FantisFactory Steam Expansion
(locked to assets/packs/manifests/steam_expansion_models.json):

  1. SM_FF_CoolingTower (Tier 6, Pathway A/C procedural hero modeled on cooling_tower_concept.png, <= 25,000 tris)
       - Grounded Z=0.00..11.75m, footprint inside X[-4.05, 3.85], Y[-4.61, 4.61] (factory_legs = null)
       - CondensateInput0: (0.00, -4.60, 1.75) -Y -> UE (0, +460, 175)
       - WaterOutput0:     (0.00, +4.60, 1.75) +Y -> UE (0, -460, 175)
       - PowerConnection:  (0.00, +3.215, 11.50) +Z -> UE (0, -321.5, 1150) [SAVE-LOCKED]

  2. SM_FF_CondensingAstralDynamo_Body + SM_FF_CondensingAstralDynamo_Rotor
       (Tier 7, Pathway A/C procedural hero modeled on condensing_astral_dynamo_concept.png, <= 35k body + <= 6k rotor)
       - Footprint inside X[-8.1, 8.1], Y[-8.3, 8.3], Z[0.0, 23.4], 4 SOCKET_foot_01..04 at (+-6.40, +-6.40, 1.00)
       - SteamInput0:       ( 0.00, -8.20, 1.75) -Y -> UE (   0, +820, 175) [SINGLE-PORT <= 600 m3/min]
       - CondensateOutput0: ( 0.00, +8.20, 1.75) +Y -> UE (   0, -820, 175) [SINGLE-PORT <= 600 m3/min]
       - PowerConnection:   (+6.00, +6.40, 13.00) +Z -> UE (+600, -640, 1300) [SAVE-LOCKED]
       - Rotor Mount:       ( 0.00, +0.20,  9.60)    -> UE (   0,  -20,  960) [Yaw Z, 140 deg/s]

  3. T_Icon_WarmCondensate_{256,512} (Tier 6 RF_LIQUID Icon)

Strict invariants:
  - Uses shared 2K world-space tiled M_FF_* / MM_FF_CustomizerPBR materials (0 MiB new textures, 5-ShaderMapHash safe).
  - Bakes deterministic BVH Hemisphere Vertex-Color Contact AO into BYTE_COLOR "Col" ([0.45, 1.00]).
  - Runs zfighting_fix.resolve_zfighting BEFORE AO bake and cmd_validate_export for UE5 FBX.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import build_steam_expansion_pack as pack  # noqa: E402
import mesh_primitives as mp  # noqa: E402

T6_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "machines"
T6_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
T6_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
T6_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

T7_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "machines"
T7_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "meshes"
T7_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "icons"
T7_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"

SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ASTRAL_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-6.40, -6.40, 1.00)),
    ("foot_02", (+6.40, -6.40, 1.00)),
    ("foot_03", (+6.40, +6.40, 1.00)),
    ("foot_04", (-6.40, +6.40, 1.00)),
]
ASTRAL_ROTOR_MOUNT = (0.00, +0.20, 9.60)

TOWER_LIGHTS = [
    ("Studio_Key_Light", Vector((19.0, -20.0, 22.0)), 7200.0, 11.0),
    ("Studio_Fill_Light", Vector((-18.0, -14.0, 14.0)), 3200.0, 14.0),
    ("Studio_Rim_Light", Vector((-14.0, 19.0, 18.0)), 4200.0, 11.0),
]

MONUMENTAL_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -36.0, 38.0)), 22000.0, 18.0),
    ("Studio_Fill_Light", Vector((-32.0, -24.0, 24.0)), 9500.0, 22.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 32.0)), 13500.0, 18.0),
]

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.4)), 260.0, 1.8),
    ("Studio_Fill_Light", Vector((-2.4, -2.0, 2.0)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-1.6, 2.6, 2.8)), 165.0, 1.6),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=bevel_segments if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _oct_ring_frustum(
    z0: float,
    z1: float,
    r0: float,
    r1: float,
    rot_deg: float = 22.5,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bot, top = [], []
    for k in range(8):
        th = math.radians(rot_deg + k * 45.0)
        bot.append(bm.verts.new((cx + r0 * math.cos(th), cy + r0 * math.sin(th), z0)))
        top.append(bm.verts.new((cx + r1 * math.cos(th), cy + r1 * math.sin(th), z1)))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_revolved_solid(
    rz_profile: list[tuple[float, float]],
    segs: int = 24,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """Closed solid revolved shell along [(r, z), ...] with flat bottom & top caps."""
    bm = bmesh.new()
    rings = []
    for r, z in rz_profile:
        ring = []
        for k in range(segs):
            th = math.radians(k * (360.0 / segs))
            ring.append(bm.verts.new((cx + r * math.cos(th), cy + r * math.sin(th), z)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_revolved_hollow(
    rz_profile: list[tuple[float, float]],
    wall_thick: float = 0.42,
    segs: int = 24,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """Closed thick-walled hollow revolved tube along [(r_out, z), ...] (watertight outer+inner+caps)."""
    bm = bmesh.new()
    outer_rings = []
    inner_rings = []
    for r_out, z in rz_profile:
        r_in = max(0.25, r_out - wall_thick)
        oring, iring = [], []
        for k in range(segs):
            th = math.radians(k * (360.0 / segs))
            ca, sa = math.cos(th), math.sin(th)
            oring.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z)))
            iring.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z)))
        outer_rings.append(oring)
        inner_rings.append(iring)

    for i in range(len(rz_profile) - 1):
        o0, o1 = outer_rings[i], outer_rings[i + 1]
        i0, i1 = inner_rings[i], inner_rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((o0[k], o0[kn], o1[kn], o1[k]))
            bm.faces.new((i0[kn], i0[k], i1[k], i1[kn]))
    # Bottom and top annular caps
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((outer_rings[0][kn], outer_rings[0][k], inner_rings[0][k], inner_rings[0][kn]))
        bm.faces.new((outer_rings[-1][k], outer_rings[-1][kn], inner_rings[-1][kn], inner_rings[-1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_arc_ring(
    center: tuple[float, float, float],
    r_out: float,
    r_in: float,
    height: float,
    deg0: float,
    deg1: float,
    steps: int = 8,
) -> bmesh.types.BMesh:
    """Closed solid arc segment of a flat horizontal ring between deg0 and deg1."""
    bm = bmesh.new()
    cx, cy, cz = center
    z0, z1 = cz - 0.5 * height, cz + 0.5 * height
    ob, ot, ib, it = [], [], [], []
    for i in range(steps + 1):
        th = math.radians(deg0 + (deg1 - deg0) * (i / steps))
        ca, sa = math.cos(th), math.sin(th)
        ob.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        ot.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
        ib.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        it.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
    for i in range(steps):
        bm.faces.new((ob[i], ob[i + 1], ot[i + 1], ot[i]))
        bm.faces.new((ib[i + 1], ib[i], it[i], it[i + 1]))
        bm.faces.new((ot[i], ot[i + 1], it[i + 1], it[i]))
        bm.faces.new((ib[i], ib[i + 1], ob[i + 1], ob[i]))
    bm.faces.new((ib[0], ob[0], ot[0], it[0]))
    bm.faces.new((ob[-1], ib[-1], it[-1], ot[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ===========================================================================
# 1. SM_FF_CoolingTower (Tier 6, Pathway A/C procedural hero)
# ===========================================================================

def _ct_radius(z: float) -> float:
    """Smooth hyperbolic cooling tower profile R(z) = 2.24 + 0.044*(z - 6.75)^2."""
    return 2.24 + 0.044 * ((z - 6.75) ** 2)


def _make_cooling_tower_shell(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build concept-faithful hyperbolic stone & patina-copper cooling tower shell with riveted iron ribs & crown gallery."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    patina = mats["M_FF_PatinaCopper"]
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    void_mat = mats["M_FF_PortVoid"]

    parts: list[bpy.types.Object] = []
    segs = 24

    # 1. Alternating dressed-stone and patina-copper hyperbolic bands (Z = 1.45..10.65m)
    def _band_pts(z0: float, z1: float, n: int = 4) -> list[tuple[float, float]]:
        return [(_ct_radius(z0 + (z1 - z0) * (i / n)), z0 + (z1 - z0) * (i / n)) for i in range(n + 1)]

    # Lower solid bands (below inner throat basin floor at Z=7.40m)
    parts.append(_p("CT_Band_ApronStone", _bm_revolved_solid(_band_pts(1.45, 2.58, 3), segs), stone, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CT_Band_LowerPatina", _bm_revolved_solid(_band_pts(2.54, 4.38, 4), segs), patina, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CT_Band_MidArcadeStone", _bm_revolved_solid(_band_pts(4.34, 6.88, 5), segs), stone, col, bevel=0.0, sharp_deg=45.0))

    # Upper thick-walled HOLLOW bands (open evaporative throat Z=6.84..10.65m!)
    parts.append(_p("CT_Band_UpperPatina", _bm_revolved_hollow(_band_pts(6.84, 8.88, 4), wall_thick=0.44, segs=segs), patina, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CT_Band_CrownStone", _bm_revolved_hollow(_band_pts(8.84, 10.65, 4), wall_thick=0.48, segs=segs), stone, col, bevel=0.0, sharp_deg=45.0))

    # Dark basalt inner evaporative throat liner + matte-black interior floor + internal copper spray header ring
    inner_pts = [(_ct_radius(z) - 0.34, z) for z in (7.40, 8.20, 9.20, 10.35)]
    parts.append(_p("CT_ThroatInnerWall", _bm_revolved_hollow(inner_pts, wall_thick=0.14, segs=segs), basalt, col, bevel=0.0, sharp_deg=50.0))
    parts.append(_p("CT_ThroatFloorVoid", mp.bm_cylinder((0.0, 0.0, 7.45), 1.98, 0.14, 16, "Z"), void_mat, col, bevel=0.0, smooth=False))
    parts.append(_p("CT_InternalSprayRing", mp.bm_tube_ring((0.0, 0.0, 8.05), 1.62, 1.38, 0.22, 16, "Z"), copper, col, bevel=0.0, sharp_deg=50.0))
    parts.append(_p("CT_InternalSprayCrossX", mp.bm_box((0.0, 0.0, 8.05), (3.00, 0.18, 0.18)), brass, col, bevel=0.0))
    parts.append(_p("CT_InternalSprayCrossY", mp.bm_box((0.0, 0.0, 8.05), (0.18, 3.00, 0.18)), brass, col, bevel=0.0))

    # 2. Central Blind-Arcade Relief Pilasters (16 bays around Z = 4.55..6.65m, strictly proud by +5..10cm -> zero Z-fighting)
    for k in range(16):
        ang_deg = k * 22.5
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        r_mid = _ct_radius(5.60)
        # Recessed dark basalt blind-arch inset panel (strictly proud of shell by +5cm)
        parts.append(_p(
            f"CT_ArcadeBack_{k}",
            mp.bm_box(((r_mid + 0.05) * ca, (r_mid + 0.05) * sa, 5.60), (0.08, 0.44, 1.72), (0.0, 0.0, ang_deg)),
            basalt,
            col,
            bevel=0.0,
        ))
        # Flanking carved stone mullion pier (at midpoint between niches, proud by +10cm)
        ang_p = math.radians(ang_deg + 11.25)
        cp, sp = math.cos(ang_p), math.sin(ang_p)
        parts.append(_p(
            f"CT_ArcadePier_{k}",
            mp.bm_box(((r_mid + 0.10) * cp, (r_mid + 0.10) * sp, 5.60), (0.16, 0.18, 2.02), (0.0, 0.0, ang_deg + 11.25)),
            stone,
            col,
            bevel=0.0,
        ))

    # 3. 5 Heavy Horizontal Brass & SunGold Compression Rings + Carved Parapet Lip
    for z_ring, h_ring, r_pad, mat_r in (
        (2.56, 0.28, 0.16, brass),
        (4.36, 0.24, 0.15, gold),
        (6.86, 0.24, 0.15, gold),
        (8.86, 0.24, 0.15, brass),
        (10.22, 0.30, 0.18, brass),
    ):
        rr = _ct_radius(z_ring)
        parts.append(_p(
            f"CT_CompRing_{z_ring:.2f}",
            mp.bm_tube_ring((0.0, 0.0, z_ring), rr + r_pad, rr - 0.10, h_ring, segs, "Z"),
            mat_r,
            col,
            bevel=0.0,
            sharp_deg=45.0,
        ))

    # Carved flaring upper stone parapet lip & brass cap (Z=10.42..10.76)
    parts.append(_p("CT_CrownLipStone", mp.bm_tube_ring((0.0, 0.0, 10.58), 3.04, 2.38, 0.34, segs, "Z"), stone, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CT_CrownLipBrass", mp.bm_tube_ring((0.0, 0.0, 10.77), 3.08, 2.34, 0.10, segs, "Z"), gold, col, bevel=0.0, sharp_deg=45.0))

    # 4. 8 Curved Vertical Riveted Wrought-Iron Buttress Ribs + 8 Crown Finial Spires
    rib_zs = [2.85, 3.85, 5.15, 6.75, 8.20, 9.50, 10.62]
    for k in range(8):
        ang_deg = 22.5 + k * 45.0
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        bm_rib = bmesh.new()
        pts_rib = [((_ct_radius(z) + 0.14) * ca, (_ct_radius(z) + 0.14) * sa, z) for z in rib_zs]
        for a, b in zip(pts_rib, pts_rib[1:]):
            mp._append_bm(bm_rib, mp.bm_beam(a, b, 0.22, 0.24))
        parts.append(_p(f"CT_IronRib_{k}", bm_rib, iron, col, bevel=0.0))

        # Parapet corner pedestal + sculpted SunGold spire finial
        r_top = _ct_radius(10.65) + 0.12
        fx, fy = r_top * ca, r_top * sa
        parts.append(_p(f"CT_CrownPier_{k}", mp.bm_box((fx, fy, 10.95), (0.42, 0.42, 0.56), (0.0, 0.0, ang_deg)), basalt, col, bevel=0.01))
        parts.append(_p(f"CT_CrownCap_{k}", mp.bm_box((fx, fy, 11.26), (0.48, 0.48, 0.10), (0.0, 0.0, ang_deg)), gold, col, bevel=0.0))
        parts.append(_p(f"CT_CrownFinial_{k}", mp.bm_cylinder((fx, fy, 11.48), 0.14, 0.36, 8, "Z", radius2=0.02), gold, col, bevel=0.0))

    # 5. Openwork Wrought-Iron & Brass Crown Gallery Balustrade (Z = 10.78..11.24)
    parts.append(_p("CT_CrownTopRail", mp.bm_tube_ring((0.0, 0.0, 11.20), 2.98, 2.86, 0.08, segs, "Z"), gold, col, bevel=0.0, sharp_deg=50.0))
    parts.append(_p("CT_CrownMidRail", mp.bm_tube_ring((0.0, 0.0, 10.98), 2.96, 2.88, 0.06, segs, "Z"), iron, col, bevel=0.0, sharp_deg=50.0))
    for k in range(24):
        ang = math.radians(k * 15.0)
        if abs((k * 15.0 - 22.5) % 45.0) < 4.0:
            continue
        bx, by = 2.92 * math.cos(ang), 2.92 * math.sin(ang)
        parts.append(_p(f"CT_CrownPost_{k}", mp.bm_box((bx, by, 10.99), (0.08, 0.08, 0.42)), iron, col, bevel=0.0))

    # 6. Mid-Height Brass Maintenance Catwalk Ring (Z = 3.55m) — cleanly broken around +Y power mast (90), -X sight (180), -Y riser (270)
    cat_arcs = [(-72.0, +72.0), (+108.0, +162.0), (+198.0, +252.0)]
    r_cat_in = _ct_radius(3.55) + 0.05
    r_cat_out = r_cat_in + 0.56
    for idx, (a0, a1) in enumerate(cat_arcs):
        steps = max(4, int((a1 - a0) / 14.0))
        parts.append(_p(f"CT_CatwalkDeck_{idx}", _bm_arc_ring((0.0, 0.0, 3.55), r_cat_out, r_cat_in, 0.12, a0, a1, steps), brass, col, bevel=0.0))
        parts.append(_p(f"CT_CatwalkRail_{idx}", _bm_arc_ring((0.0, 0.0, 4.18), r_cat_out, r_cat_out - 0.07, 0.07, a0, a1, steps), gold, col, bevel=0.0))
        for p_i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * (p_i / steps))
            px_c, py_c = (r_cat_out - 0.04) * math.cos(ang), (r_cat_out - 0.04) * math.sin(ang)
            parts.append(_p(f"CT_CatPost_{idx}_{p_i}", mp.bm_box((px_c, py_c, 3.88), (0.07, 0.07, 0.58)), iron, col, bevel=0.0))
            if p_i % 2 == 0:
                parts.append(_p(
                    f"CT_CatBracket_{idx}_{p_i}",
                    mp.bm_beam(((r_cat_in - 0.08) * math.cos(ang), (r_cat_in - 0.08) * math.sin(ang), 3.12), (px_c, py_c, 3.52), 0.09, 0.09),
                    iron,
                    col,
                    bevel=0.0,
                ))

    return parts


def build_cooling_tower(skip_icons: bool = False) -> None:
    """Condensing Cooling Tower (Tier 6, Pathway A/C procedural hero, 10 MW, 300 m3/min Warm Condensate -> 300 m3/min Water)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    glass = mats["M_FF_ClearCisternGlass"]
    liquid = mats["M_FF_CisternLiquid"]
    gold_glow = mats["MI_FF_SunGoldGlow"]

    parts: list[bpy.types.Object] = []
    parts.extend(_make_cooling_tower_shell(mats, col))

    # 1. Grounded Octagonal Louver Intake Plinth & Chilled-Water Basin (Z = 0.00..2.45m, radius ~3.72m)
    parts.append(_p("CT_BasinPlinth", _oct_ring_frustum(0.0, 1.38, 3.74, 3.58, cx=0.0, cy=0.0), basalt, col, 0.02))
    parts.append(_p("CT_BasinCollar", _oct_ring_frustum(1.34, 1.60, 3.66, 3.50, cx=0.0, cy=0.0), brass, col, 0.01))
    # 8 Radial Basalt/Iron Structural Buttress Piers around the louver intake collar (clear of Y=+-4.60 pipe approaches)
    for k in range(8):
        ang_deg = 22.5 + k * 45.0
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_p(f"CT_Buttress_{k}", mp.bm_box((3.42 * ca, 3.42 * sa, 1.48), (0.64, 0.42, 2.88), (0.0, 0.0, ang_deg)), basalt, col, 0.015))
        parts.append(_p(f"CT_ButtressCap_{k}", mp.bm_box((3.36 * ca, 3.36 * sa, 2.98), (0.72, 0.50, 0.16), (0.0, 0.0, ang_deg)), gold, col, 0.01))

    # Slatted air-intake louver frames on diagonal faces + chilled water sight window on -X flank
    for k in (1, 3, 5, 7):
        ang_deg = k * 45.0
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_p(f"CT_LouverRecess_{k}", mp.bm_box((3.32 * ca, 3.32 * sa, 2.02), (0.14, 1.82, 0.86), (0.0, 0.0, ang_deg)), mats["M_FF_PortVoid"], col, 0.0))
        for lz in (1.72, 2.02, 2.32):
            parts.append(_p(f"CT_Louver_{k}_{lz:.2f}", mp.bm_box((3.42 * ca, 3.42 * sa, lz), (0.16, 1.68, 0.09), (0.0, 18.0, ang_deg)), iron, col, 0.0))

    # Chilled-Water Basin Sight Column on -X flank (single-walled ClearCisternGlass + CisternLiquid)
    sx_g = -3.55
    parts.append(_p("CT_SightBase", mp.bm_cylinder((sx_g, 0.0, 1.15), 0.46, 0.52, 12, "Z"), brass, col, 0.008))
    parts.append(_p("CT_SightTop", mp.bm_cylinder((sx_g, 0.0, 2.98), 0.46, 0.34, 12, "Z"), gold, col, 0.008))
    parts.append(_p("CT_SightLiquid", mp.bm_cylinder((sx_g, 0.0, 2.06), 0.32, 1.48, 12, "Z"), liquid, col, 0.0, sharp_deg=60.0))
    parts.append(_p(
        "CT_SightGlass",
        mp.bm_open_cylinder((sx_g, 0.0, 2.08), 0.40, 1.56, 14, "Z"),
        glass,
        col,
        bevel=0.0,
        smooth=True,
        sharp_deg=60.0,
        recalc_normals=False,
    ))

    # 2. Exact Save-Locked Pipe Ports: CondensateInput0 (0, -4.60, 1.75) -Y & WaterOutput0 (0, +4.60, 1.75) +Y
    pack._add_pipe_port(parts, "CT_CondIn", (0.00, -4.60, 1.75), -1.0, mats, col, copper, iron, ped_w=1.44)
    # Warm condensate copper riser climbing from intake cleanly into the stone waist
    parts.append(_p(
        "CT_SprayRiser",
        mp.bm_curved_pipe(
            [(0.0, -4.08, 1.75), (0.0, -3.55, 2.35), (0.0, -3.22, 5.25), (0.0, -2.25, 5.45)],
            0.28,
            segs=10,
            collar_indices=[1, 2],
        ),
        copper,
        col,
        0.0,
        sharp_deg=45.0,
    ))
    mp.add_handwheel_valve(parts, "CT_InValve", (+0.78, -3.72, 1.95), "+X", 0.36, brass, iron, col)

    pack._add_pipe_port(parts, "CT_WaterOut", (0.00, +4.60, 1.75), +1.0, mats, col, copper, brass, ped_w=1.48)
    parts.append(_p("CT_OutSump", mp.bm_box((0.0, +3.72, 1.48), (1.56, 0.92, 1.18)), brass, col, 0.012))

    # 3. CRITICAL SAVE-LOCKED PowerConnection Insulator Post at exact Blender (0.00, +3.215, 11.50) m!
    px, py, pz = 0.00, +3.215, 11.50
    parts.append(_p("CT_PowSpineBase", mp.bm_box((0.0, +3.215, 1.65), (0.64, 0.64, 3.30)), basalt, col, 0.015))
    parts.append(_p("CT_PowMastShaft", mp.bm_box((px, py, 6.75), (0.34, 0.34, 8.30)), iron, col, 0.01))
    # Two brass braces anchoring the power mast solidly into the hyperbolic tower shell
    parts.append(_p("CT_PowBraceLo", mp.bm_beam((0.0, +2.22, 5.60), (px, py, 5.90), 0.24, 0.24), brass, col, 0.008))
    parts.append(_p("CT_PowBraceHi", mp.bm_beam((0.0, +2.68, 10.35), (px, py, 10.75), 0.26, 0.26), brass, col, 0.008))
    parts.append(_p("CT_PowCollar", mp.bm_cylinder((px, py, pz - 0.42), 0.38, 0.20, 12, "Z"), brass, col, 0.0))
    parts.append(_p("CT_PowInsulator1", mp.bm_cylinder((px, py, pz - 0.22), 0.32, 0.14, 12, "Z"), gold, col, 0.0))
    parts.append(_p("CT_PowInsulatorGlow", mp.bm_cylinder((px, py, pz - 0.08), 0.26, 0.16, 12, "Z"), gold_glow, col, 0.0))
    parts.append(_p("CT_PowTerminalTip", mp.bm_cylinder((px, py, pz + 0.08), 0.18, 0.22, 10, "Z", radius2=0.10), gold, col, 0.0))

    pack._check_budget("SM_FF_CoolingTower", parts, 25000)

    ucx_boxes = [
        ("UCX_SM_FF_CoolingTower_01", (0.0, 0.0, 1.50), (7.40, 8.80, 3.00)),
        ("UCX_SM_FF_CoolingTower_02", (0.0, 0.0, 6.20), (6.00, 6.40, 6.80)),
        ("UCX_SM_FF_CoolingTower_03", (0.0, +0.35, 10.40), (6.00, 6.80, 2.50)),
    ]
    cam_loc = Vector((15.8, -16.8, 12.2))
    target = Vector((0.0, 0.1, 5.4))
    pack.finalize_ao_and_export(
        mesh_name="SM_FF_CoolingTower",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=TOWER_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_CoolingTower.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_CoolingTower.fbx",
        icon_256=None if skip_icons else (T6_ICON_DIR / "T_Icon_CoolingTower_256.png"),
        icon_512=None if skip_icons else (T6_ICON_DIR / "T_Icon_CoolingTower_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.40,
        sockets=None,
        qa_out=T6_QA_DIR / "QA_SM_FF_CoolingTower.png",
        include_ground_ao=True,
        ao_max_dist=1.25,
    )


# ===========================================================================
# 2. SM_FF_CondensingAstralDynamo Body + Rotor (Tier 7, Pathway A/C procedural hero)
# ===========================================================================

def _make_condensing_astral_rotunda(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build concept-faithful 6-arch mithril/gold gothic rotunda + hammered-copper ribbed dome cupola around open rotor chamber."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    patina = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]

    rcx, rcy = 0.0, +0.20
    parts: list[bpy.types.Object] = []

    # 1. Monumental Stepped Octagonal Podium (Z = 0.00..4.05m) + Recessed Arcane Chamber Floor Ring
    parts.append(_p("CAD_PodiumStep1", _oct_ring_frustum(0.00, 1.65, 7.25, 6.95, cx=rcx, cy=rcy), basalt, col, 0.02))
    parts.append(_p("CAD_PodiumTrim1", _oct_ring_frustum(1.60, 1.82, 7.02, 6.84, cx=rcx, cy=rcy), brass, col, 0.0))
    parts.append(_p("CAD_PodiumStep2", _oct_ring_frustum(1.78, 3.68, 6.72, 6.32, cx=rcx, cy=rcy), stone, col, 0.015))
    parts.append(_p("CAD_PodiumTrim2", _oct_ring_frustum(3.64, 4.02, 6.46, 6.28, cx=rcx, cy=rcy), brass, col, 0.01))
    # Recessed dark basalt rotor well floor + arcane cyan ring
    parts.append(_p("CAD_ChamberWell", mp.bm_cylinder((rcx, rcy, 4.05), 4.35, 0.16, 20, "Z"), basalt, col, 0.0))
    parts.append(_p("CAD_ChamberInnerBrass", mp.bm_tube_ring((rcx, rcy, 4.14), 4.38, 4.08, 0.14, 20, "Z"), gold, col, 0.0))
    parts.append(_p("CAD_RotorBaseGlow", mp.bm_tube_ring((rcx, rcy, 4.16), 3.92, 3.45, 0.12, 20, "Z"), cyan, col, 0.0))

    # 2. 6 Soaring Curved Gothic Mithril-Steel & Burnished-Gold Stator Arches (strictly r >= 4.82m in Z=[4.8, 14.5]!)
    arch_curve = [
        (6.05, 3.80),
        (5.96, 7.60),
        (5.72, 11.20),
        (5.18, 14.30),
        (4.35, 16.45),
    ]
    arch_angles = (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)
    for idx, ang_deg in enumerate(arch_angles):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)

        # Pier pedestal base at Z=4.0..5.1m
        parts.append(_p(
            f"CAD_ArchPed_{idx}",
            mp.bm_box((rcx + 6.02 * ca, rcy + 6.02 * sa, 4.48), (1.18, 1.18, 0.96), (0.0, 0.0, ang_deg)),
            basalt,
            col,
            0.015,
        ))
        parts.append(_p(
            f"CAD_ArchPedCap_{idx}",
            mp.bm_box((rcx + 6.00 * ca, rcy + 6.00 * sa, 5.02), (1.28, 1.28, 0.18), (0.0, 0.0, ang_deg)),
            gold,
            col,
            0.0,
        ))

        # Main curved mithril structural arch rib + proud SunGold outer spine
        bm_arch = bmesh.new()
        bm_gold = bmesh.new()
        pts_m = [(rcx + r * ca, rcy + r * sa, z) for r, z in arch_curve]
        pts_g = [(rcx + (r + 0.36) * ca, rcy + (r + 0.36) * sa, z) for r, z in arch_curve]
        for a, b in zip(pts_m, pts_m[1:]):
            mp._append_bm(bm_arch, mp.bm_beam(a, b, 0.70, 0.76))
        for a, b in zip(pts_g, pts_g[1:]):
            mp._append_bm(bm_gold, mp.bm_beam(a, b, 0.24, 0.24))
        parts.append(_p(f"CAD_ArchMain_{idx}", bm_arch, mithril, col, 0.0))
        parts.append(_p(f"CAD_ArchGoldRib_{idx}", bm_gold, gold, col, 0.0))

        # Bolted brass collar bands along pier
        for r_c, z_c in ((5.98, 7.20), (5.76, 11.15), (5.16, 14.25)):
            parts.append(_p(
                f"CAD_ArchCollar_{idx}_{z_c:.0f}",
                mp.bm_box((rcx + r_c * ca, rcy + r_c * sa, z_c), (0.94, 0.94, 0.30), (0.0, 0.0, ang_deg)),
                brass,
                col,
                0.0,
            ))

        # Proud Astral-Violet resonance strip embedded along outer lower arch pier
        parts.append(_p(
            f"CAD_ArchRune_{idx}",
            mp.bm_box((rcx + 6.46 * ca, rcy + 6.46 * sa, 6.20), (0.10, 0.26, 2.20), (0.0, 0.0, ang_deg)),
            violet,
            col,
            0.0,
        ))

        # Pointed gothic inter-arch vault ribs bridging arch[idx] to arch[(idx+1)%6] at Z=12.4..15.3m (strictly r >= 4.95m!)
        ang_next = math.radians(arch_angles[(idx + 1) % 6])
        ang_mid = math.radians(ang_deg + 30.0)
        p_left = (rcx + 5.54 * ca, rcy + 5.54 * sa, 12.25)
        p_right = (rcx + 5.54 * math.cos(ang_next), rcy + 5.54 * math.sin(ang_next), 12.25)
        p_apex = (rcx + 4.95 * math.cos(ang_mid), rcy + 4.95 * math.sin(ang_mid), 15.20)
        bm_sp = bmesh.new()
        mp._append_bm(bm_sp, mp.bm_beam(p_left, p_apex, 0.42, 0.46))
        mp._append_bm(bm_sp, mp.bm_beam(p_right, p_apex, 0.42, 0.46))
        parts.append(_p(f"CAD_GothicSpan_{idx}", bm_sp, mithril, col, 0.0))
        parts.append(_p(f"CAD_Keystone_{idx}", mp.bm_box(p_apex, (0.58, 0.58, 0.56), (0.0, 0.0, ang_deg + 30.0)), gold, col, 0.01))

    # 3. Mid-Height Ornate Gallery Ring (Z = 10.00m, inner R = 5.20m -> >1.3m clearance to rotor!)
    parts.append(_p("CAD_MidGalleryDeck", mp.bm_tube_ring((rcx, rcy, 10.00), 6.14, 5.20, 0.56, 24, "Z"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_MidGalleryTrimHi", mp.bm_tube_ring((rcx, rcy, 10.30), 6.24, 5.96, 0.14, 24, "Z"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_MidGalleryTrimLo", mp.bm_tube_ring((rcx, rcy, 9.70), 6.20, 5.94, 0.14, 24, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_MidGalleryRail", mp.bm_tube_ring((rcx, rcy, 10.92), 6.16, 6.02, 0.10, 24, "Z"), brass, col, 0.0, sharp_deg=50.0))
    for k in range(18):
        ang = math.radians(k * 20.0)
        parts.append(_p(
            f"CAD_MidPost_{k}",
            mp.bm_box((rcx + 6.09 * math.cos(ang), rcy + 6.09 * math.sin(ang), 10.62), (0.10, 0.10, 0.56)),
            iron,
            col,
            0.0,
        ))

    # 4. Ornate Hammered-Copper & Burnished-Gold Ribbed Astral Dome Cupola (Z = 16.15..23.30m)
    parts.append(_p("CAD_CrownDrum", mp.bm_tube_ring((rcx, rcy, 16.65), 5.12, 3.68, 1.04, 24, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_CrownCornice", mp.bm_tube_ring((rcx, rcy, 17.24), 5.34, 4.40, 0.28, 24, "Z"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_CrownHaloGlow", mp.bm_tube_ring((rcx, rcy, 16.08), 4.52, 3.82, 0.14, 24, "Z"), cyan, col, 0.0))

    # Segmented curved hemispherical dome: hammered copper lower shell + patina-copper upper crown
    dome_lo = [(4.66, 17.22), (4.42, 18.00), (3.92, 18.80), (3.22, 19.55)]
    dome_hi = [(3.22, 19.52), (2.42, 20.22), (1.52, 20.76)]
    parts.append(_p("CAD_CupolaCopperLo", _bm_revolved_solid(dome_lo, 24, cx=rcx, cy=rcy), copper, col, bevel=0.0, sharp_deg=50.0))
    parts.append(_p("CAD_CupolaPatinaHi", _bm_revolved_solid(dome_hi, 24, cx=rcx, cy=rcy), patina, col, bevel=0.0, sharp_deg=50.0))

    # 12 proud curved SunGold meridian ribs + 2 horizontal brass compression bands across dome
    dome_rib_pts = [(4.76, 17.24), (4.54, 18.02), (4.04, 18.82), (3.34, 19.58), (2.54, 20.25), (1.64, 20.78)]
    for k in range(12):
        ang = math.radians(k * 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        bm_dr = bmesh.new()
        pts_d = [(rcx + r * ca, rcy + r * sa, z) for r, z in dome_rib_pts]
        for a, b in zip(pts_d, pts_d[1:]):
            mp._append_bm(bm_dr, mp.bm_beam(a, b, 0.20, 0.22))
        parts.append(_p(f"CAD_DomeRib_{k}", bm_dr, gold, col, 0.0))
        if k % 2 == 0:
            fx, fy = rcx + 5.12 * ca, rcy + 5.12 * sa
            parts.append(_p(f"CAD_CrownFinial_{k}", mp.bm_cylinder((fx, fy, 17.90), 0.24, 1.15, 8, "Z", radius2=0.04), gold, col, 0.0))

    parts.append(_p("CAD_DomeBand1", mp.bm_tube_ring((rcx, rcy, 18.42), 4.38, 4.02, 0.22, 24, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_DomeBand2", mp.bm_tube_ring((rcx, rcy, 19.62), 3.36, 3.00, 0.20, 24, "Z"), gold, col, 0.0, sharp_deg=45.0))

    # 5. Upper Lantern Cupola & Pointed Gold Finial Spire (Z = 20.68..23.30m)
    parts.append(_p("CAD_LanternBase", mp.bm_cylinder((rcx, rcy, 20.82), 1.66, 0.32, 16, "Z", radius2=1.52), brass, col, 0.0))
    parts.append(_p("CAD_LanternGlowCore", mp.bm_cylinder((rcx, rcy, 21.40), 0.92, 0.92, 12, "Z"), gold_glow, col, 0.0))
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        parts.append(_p(
            f"CAD_LanternCol_{k}",
            mp.bm_cylinder((rcx + 1.30 * math.cos(ang), rcy + 1.30 * math.sin(ang), 21.40), 0.14, 0.94, 8, "Z"),
            gold,
            col,
            0.0,
        ))
    parts.append(_p("CAD_LanternCap", mp.bm_cylinder((rcx, rcy, 22.08), 1.56, 0.56, 16, "Z", radius2=0.44), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CAD_SpireFinial", mp.bm_cylinder((rcx, rcy, 22.82), 0.34, 0.96, 10, "Z", radius2=0.04), gold, col, 0.0))

    return parts


def _make_condensing_astral_hardware(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build exact save-locked corner bastions, twin SteamInput0/1, sweeping copper condenser coils -> CondensateOutput0, and lightning pylon."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]

    rcx, rcy = 0.0, +0.20
    parts: list[bpy.types.Object] = []

    # 1. Corner Basalt/Mithril Bastions over exact foot_01..04 ((+-6.40, +-6.40, 1.00)) + Grounded Perimeter Skirt
    for sname, (fx, fy, _fz) in ASTRAL_SOCKETS:
        parts.append(_p(f"CAD_BastionBase_{sname}", mp.bm_frustum(0.0, 1.65, 1.24, 1.24, 1.08, 1.08, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"CAD_BastionShaft_{sname}", _oct_ring_frustum(1.60, 4.10, 1.12, 0.90, cx=fx, cy=fy), basalt, col, 0.0))
        parts.append(_p(f"CAD_BastionCap_{sname}", mp.bm_box((fx, fy, 4.22), (1.78, 1.78, 0.24)), gold, col, 0.0))
        parts.append(_p(f"CAD_BastionSpur_{sname}", mp.bm_beam((fx * 0.90, fy * 0.90, 3.85), (fx * 0.68, fy * 0.68, 4.05), 0.44, 0.52), mithril, col, 0.0))
        if sname != "foot_03":
            parts.append(_p(f"CAD_Obelisk_{sname}", _oct_ring_frustum(4.32, 6.75, 0.58, 0.28, cx=fx, cy=fy), mithril, col, 0.0))
            parts.append(_p(f"CAD_ObeliskOrb_{sname}", mp.bm_octa_crystal((fx, fy, 7.10), 0.32, 0.64), violet, col, bevel=0.0, smooth=False))

    parts.append(_p("CAD_GroundSkirt", mp.bm_box((0.0, 0.0, 0.68), (14.60, 14.60, 1.36)), basalt, col, 0.025))

    # 2. SINGLE CENTERED STEAM INPUT: SteamInput0 (0.00, -8.20, 1.75) -Y (<= 600 m3/min at 250% OC)
    pack._add_pipe_port(parts, "CAD_SteamIn", (0.00, -8.20, 1.75), -1.0, mats, col, mithril, iron, ped_w=1.82)
    parts.append(_p("CAD_InChest", mp.bm_box((0.0, -6.65, 2.05), (2.80, 1.56, 1.66)), brass, col, 0.015))
    parts.append(_p("CAD_InChestTop", mp.bm_box((0.0, -6.65, 2.98), (3.04, 1.72, 0.22)), gold, col, 0.01))
    mp.add_handwheel_valve(parts, "CAD_InWheel_R", (+1.56, -6.65, 2.08), "+X", 0.44, gold, brass, col)
    mp.add_handwheel_valve(parts, "CAD_InWheel_L", (-1.56, -6.65, 2.08), "-X", 0.44, gold, brass, col)
    parts.append(_p("CAD_InGaugePost", mp.bm_box((0.0, -6.92, 3.35), (0.96, 0.86, 0.92)), stone, col, 0.012))
    mp.add_pressure_gauge(parts, "CAD_InMainGauge", (0.0, -7.42, 3.35), "-Y", 0.56, gold, cyan, iron, col)
    # Symmetrical twin copper scroll risers splitting cleanly from the central steam chest into the stator podium
    for sx, tag in ((-1.0, "L"), (+1.0, "R")):
        parts.append(_p(
            f"CAD_InScroll_{tag}",
            mp.bm_curved_pipe(
                [(sx * 1.05, -6.20, 2.85), (sx * 2.25, -5.20, 4.35), (sx * 2.35, -3.55, 4.35), (sx * 2.15, -2.55, 3.95)],
                0.30,
                segs=8,
                collar_indices=[1, 2],
            ),
            copper,
            col,
            0.0,
            sharp_deg=45.0,
        ))

    # 3. SAVE-LOCKED CONDENSATE OUTPUT (0.00, +8.20, 1.75) +Y & VISIBLE HELICAL CONDENSER COIL MANIFOLD
    pack._add_pipe_port(parts, "CAD_CondOut", (0.00, +8.20, 1.75), +1.0, mats, col, copper, brass, ped_w=1.82)
    parts.append(_p("CAD_CondHeaderBox", mp.bm_box((0.0, +6.65, 2.05), (3.60, 1.56, 1.72)), brass, col, 0.015))
    parts.append(_p("CAD_CondHeaderTop", mp.bm_box((0.0, +6.65, 3.00), (3.85, 1.74, 0.24)), gold, col, 0.01))
    # Glowing cyan condensate level indicator band facing +Y above CondensateOutput0
    parts.append(_p("CAD_CondLevelFrame", mp.bm_box((0.0, +7.48, 2.60), (2.20, 0.16, 0.42)), iron, col, 0.008))
    parts.append(_p("CAD_CondLevelGlow", mp.bm_box((0.0, +7.56, 2.60), (1.88, 0.08, 0.22)), cyan, col, 0.0))

    # Twin Visible Multi-Turn Helical Copper Condenser Coils flanking the rear (+Y) sweeping down into the Condensate Header
    for sx in (-1.0, 1.0):
        cx_c, cy_c = sx * 3.15, +6.20
        parts.append(_p(f"CAD_CoilPlinth_{sx:+.0f}", mp.bm_cylinder((cx_c, cy_c, 1.65), 1.38, 1.45, 12, "Z", radius2=1.22), basalt, col, 0.0))
        parts.append(_p(f"CAD_CoilCore_{sx:+.0f}", mp.bm_cylinder((cx_c, cy_c, 5.45), 0.72, 6.20, 12, "Z"), mithril, col, 0.0, sharp_deg=45.0))
        parts.append(_p(
            f"CAD_CondHelix_{sx:+.0f}",
            mp.bm_coil_spring((cx_c, cy_c, 2.65), 1.18, 0.17, 1.12, turns=4.5, steps_per_turn=12, wire_sides=6),
            copper,
            col,
            bevel=0.0,
            smooth=True,
        ))
        parts.append(_p(f"CAD_CoilCrown_{sx:+.0f}", mp.bm_cylinder((cx_c, cy_c, 8.65), 1.28, 0.46, 12, "Z", radius2=0.78), gold, col, 0.0, sharp_deg=45.0))
        # Upper exhaust feed duct anchored cleanly into Z=10.0m mid-gallery ring (r=5.55m, strictly outside rotor cavity!)
        parts.append(_p(
            f"CAD_CoilFeedTop_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 3.70, +4.45, 9.95), (cx_c, +5.55, 9.60), (cx_c, cy_c, 8.70)],
                0.34,
                segs=8,
                collar_indices=[1],
            ),
            mithril,
            col,
            0.0,
            sharp_deg=45.0,
        ))
        # Bottom condensate drain pipe linking helical coil sump into central CondensateOutput0 header
        parts.append(_p(
            f"CAD_CoilDrain_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(cx_c, cy_c, 2.35), (sx * 2.15, +6.65, 2.10), (sx * 1.35, +6.65, 2.05)],
                0.28,
                segs=8,
                collar_indices=[1],
            ),
            copper,
            col,
            0.0,
            sharp_deg=45.0,
        ))

    # 4. SAVE-LOCKED MONUMENTAL LIGHTNING PYLON at exact (+6.00, +6.40, 13.00) +Z
    px, py, pz = +6.00, +6.40, 13.00
    parts.append(_p("CAD_PowShaft", _oct_ring_frustum(4.20, pz - 0.10, 0.66, 0.28, cx=px, cy=py), mithril, col, 0.0))
    parts.append(_p("CAD_PowCoil", mp.bm_coil_spring((px, py, 6.20), 0.56, 0.075, 0.62, turns=3.0, steps_per_turn=8, wire_sides=5), copper, col, bevel=0.0, smooth=True))
    for dz in (-1.60, -0.95, -0.35):
        parts.append(_p(f"CAD_PowDisc_{dz:+.2f}", mp.bm_cylinder((px, py, pz + dz), 0.58 - abs(dz) * 0.10, 0.16, 10, "Z"), gold, col, 0.0, sharp_deg=45.0))
    # Braces anchored solidly into the 30-degree mithril arch (r=5.80m at Z=10.1m, r=5.98m at Z=6.2m)
    a30 = math.radians(30.0)
    parts.append(_p("CAD_PowStrutHi", mp.bm_beam((rcx + 5.75 * math.cos(a30), rcy + 5.75 * math.sin(a30), 10.05), (px, py, 10.10), 0.30, 0.30), gold, col, 0.0))
    parts.append(_p("CAD_PowStrutLo", mp.bm_beam((rcx + 5.95 * math.cos(a30), rcy + 5.95 * math.sin(a30), 6.20), (px, py, 5.80), 0.32, 0.32), mithril, col, 0.0))
    parts.append(_p("CAD_PowTerminal", mp.bm_octa_crystal((px, py, pz + 0.08), 0.42, 0.84), cyan, col, bevel=0.0, smooth=False))

    return parts


def _make_condensing_astral_rotor_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build SM_FF_CondensingAstralDynamo_Rotor centered at (0,0,0), Yaw spin around Z at (0, +0.20, 9.60)."""
    mithril = mats["M_FF_MithrilSteel"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("CADR_Spindle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.50, 7.60, 12, "Z"), mithril, col, bevel=0.008))
    parts.append(_p("CADR_CenterCrystal", mp.bm_octa_crystal((0.0, 0.0, 0.0), 1.28, 3.80), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("CADR_CapTop", mp.bm_cylinder((0.0, 0.0, +4.00), 0.60, 0.82, 12, "Z", radius2=0.18), gold, col, bevel=0.008))
    parts.append(_p("CADR_CapBot", mp.bm_cylinder((0.0, 0.0, -4.00), 0.18, 0.82, 12, "Z", radius2=0.60), gold, col, bevel=0.008))

    # 3 Counter-pitched copper & brass condensing steam impulse wheels (clear of r=4.75m cavity)
    for z_tier, rad_ring, twist_deg, blade_mat in (
        (-3.00, 3.00, +26.0, copper),
        (0.00, 3.45, -24.0, brass),
        (+3.00, 2.75, +26.0, copper),
    ):
        parts.append(_p(f"CADR_Hub_{z_tier:+.2f}", mp.bm_tube_ring((0.0, 0.0, z_tier), rad_ring * 0.40, 0.44, 0.54, 14, "Z"), gold, col, bevel=0.0, sharp_deg=45.0))
        parts.append(_p(f"CADR_Shroud_{z_tier:+.2f}", mp.bm_tube_ring((0.0, 0.0, z_tier), rad_ring, rad_ring - 0.22, 0.34, 16, "Z"), mithril, col, bevel=0.0, sharp_deg=45.0))
        for k in range(10):
            deg = k * 36.0
            ang = math.radians(deg)
            rx = (rad_ring * 0.64) * math.cos(ang)
            ry = (rad_ring * 0.64) * math.sin(ang)
            parts.append(_p(
                f"CADR_Blade_{z_tier:+.2f}_{k}",
                mp.bm_box((rx, ry, z_tier), (rad_ring * 0.52, 0.15, 0.70), (twist_deg, 0.0, deg)),
                blade_mat,
                col,
                bevel=0.0,
            ))

    # Twin Counter-Tilted Copper & Gold Condensing Inductor Armillary Rings + 6 Astral Crystals
    parts.append(_p("CADR_ArmillaryA", mp.bm_torus_tilted((0.0, 0.0, 0.0), 3.65, 0.14, (28.0, 16.0, 0.0), major_seg=22, minor_seg=6), copper, col, bevel=0.0, smooth=True))
    parts.append(_p("CADR_ArmillaryB", mp.bm_torus_tilted((0.0, 0.0, 0.0), 3.30, 0.12, (-28.0, 16.0, 90.0), major_seg=20, minor_seg=6), gold_glow, col, bevel=0.0, smooth=True))
    for k in range(6):
        ang = math.radians(k * 60.0)
        ox, oy = 3.68 * math.cos(ang), 3.68 * math.sin(ang)
        parts.append(_p(f"CADR_Orb_{k}", mp.bm_octa_crystal((ox, oy, 0.0), 0.32, 0.80), violet if k % 2 else cyan, col, bevel=0.0, smooth=False))
        parts.append(_p(f"CADR_Spoke_{k}", mp.bm_beam((0.55 * math.cos(ang), 0.55 * math.sin(ang), 0.0), (ox * 0.92, oy * 0.92, 0.0), 0.15, 0.15), gold, col, bevel=0.0))

    return parts


def build_condensing_astral_dynamo(skip_icons: bool = False) -> None:
    """Condensing Astral Dynamo (Tier 7, Pathway A/C procedural hero, Body <= 35k + Yaw Rotor <= 6k, 1,250 MW + 480 m3/min)."""
    # 1. Body
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_body = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    body_parts: list[bpy.types.Object] = []
    body_parts.extend(_make_condensing_astral_rotunda(mats, col_body))
    body_parts.extend(_make_condensing_astral_hardware(mats, col_body))
    pack._check_budget("SM_FF_CondensingAstralDynamo_Body", body_parts, 35000)

    ucx_body = [
        ("UCX_SM_FF_CondensingAstralDynamo_Body_01", (0.0, 0.0, 2.00), (14.80, 15.60, 4.00)),
        ("UCX_SM_FF_CondensingAstralDynamo_Body_02", (0.0, +0.20, 10.20), (12.80, 12.80, 12.40)),
        ("UCX_SM_FF_CondensingAstralDynamo_Body_03", (0.0, +6.30, 5.20), (9.00, 3.60, 7.60)),
        ("UCX_SM_FF_CondensingAstralDynamo_Body_04", (+6.00, +6.40, 6.60), (1.80, 1.80, 13.20)),
        ("UCX_SM_FF_CondensingAstralDynamo_Body_Crown", (0.0, +0.20, 19.60), (10.20, 10.20, 7.00)),
    ]
    cam_loc = Vector((27.8, -30.2, 20.4))
    target = Vector((0.0, +0.2, 10.6))
    pack.finalize_ao_and_export(
        mesh_name="SM_FF_CondensingAstralDynamo_Body",
        parts=body_parts,
        ucx_boxes=ucx_body,
        export_col=col_body,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MONUMENTAL_LIGHTS,
        blend_out=T7_BLEND_DIR / "SM_FF_CondensingAstralDynamo_Body.blend",
        fbx_out=T7_EXPORT_DIR / "SM_FF_CondensingAstralDynamo_Body.fbx",
        cam_lens=40.0,
        texels_per_meter=0.35,
        sockets=ASTRAL_SOCKETS,
        include_ground_ao=True,
        ao_max_dist=1.60,
    )

    # 2. Rotor
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_rot = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    rot_parts = _make_condensing_astral_rotor_parts(mats, col_rot)
    pack._check_budget("SM_FF_CondensingAstralDynamo_Rotor", rot_parts, 6000)
    pack.finalize_ao_and_export(
        mesh_name="SM_FF_CondensingAstralDynamo_Rotor",
        parts=rot_parts,
        ucx_boxes=[],
        export_col=col_rot,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((9.8, -10.4, 4.6)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=TOWER_LIGHTS,
        blend_out=T7_BLEND_DIR / "SM_FF_CondensingAstralDynamo_Rotor.blend",
        fbx_out=T7_EXPORT_DIR / "SM_FF_CondensingAstralDynamo_Rotor.fbx",
        cam_lens=42.0,
        texels_per_meter=0.45,
        include_ground_ao=False,
        ao_max_dist=0.90,
    )

    # 3. Composite scene for icon + 3-angle QA strip showing Body + Rotor mounted at exact (0.0, +0.20, 9.60)
    bpy.ops.wm.open_mainfile(filepath=str(T7_BLEND_DIR / "SM_FF_CondensingAstralDynamo_Body.blend"))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    with bpy.data.libraries.load(str(T7_BLEND_DIR / "SM_FF_CondensingAstralDynamo_Rotor.blend"), link=False) as (df, dt):
        dt.objects = [n for n in df.objects if n == "SM_FF_CondensingAstralDynamo_Rotor"]
    rot_obj = dt.objects[0]
    for c in list(rot_obj.users_collection):
        c.objects.unlink(rot_obj)
    col_comp.objects.link(rot_obj)
    rot_obj.location = ASTRAL_ROTOR_MOUNT
    rot_obj.rotation_euler.z = math.radians(22.0)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MONUMENTAL_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Composite_CondensingAstralDynamo.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    if not skip_icons:
        toolkit.cmd_render_icon(
            comp_blend,
            T7_ICON_DIR / "T_Icon_CondensingAstralDynamo_256.png",
            T7_ICON_DIR / "T_Icon_CondensingAstralDynamo_512.png",
        )
    mp.render_qa_sheet(comp_blend, T7_QA_DIR / "QA_SM_FF_CondensingAstralDynamo.png", cam_loc, target, cam_lens=40.0)


# ===========================================================================
# 3. T_Icon_WarmCondensate_{256,512} (Tier 6 RF_LIQUID Icon)
# ===========================================================================

def _make_warm_condensate_liquid_mat() -> bpy.types.Material:
    name = "MI_Studio_WarmCondensateLiquid"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # Rich vivid warm amber-teal steaming condensate water (high contrast vs cool blue SpringWater!)
    bsdf.inputs["Base Color"].default_value = (0.94, 0.44, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.48, 0.10, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.85
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_warm_condensate_meniscus_mat() -> bpy.types.Material:
    name = "MI_Studio_WarmCondensateMeniscus"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.12, 0.78, 0.76, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Emission Color"].default_value = (0.18, 0.85, 0.82, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.55
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_clean_flask_glass_mat() -> bpy.types.Material:
    name = "MI_Studio_CleanFlaskGlass"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.96, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.45
    bsdf.inputs["Alpha"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_warm_vapor_wisp_mat() -> bpy.types.Material:
    name = "MI_Studio_WarmCondensateVapor"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.88, 0.74, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Alpha"].default_value = 0.72
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.76, 0.44, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bm_uvsphere(center: tuple[float, float, float], r: float, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r)
    for v in bm.verts:
        v.co.x = v.co.x * scale_xyz[0] + center[0]
        v.co.y = v.co.y * scale_xyz[1] + center[1]
        v.co.z = v.co.z * scale_xyz[2] + center[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_warm_condensate_icon() -> None:
    """Render ornate copper-banded glass alchemical flask holding steaming warm amber-teal condensate -> T_Icon_WarmCondensate_{256,512}.png."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    iron = mats["M_FF_WroughtIron"]
    glass = _make_clean_flask_glass_mat()
    liq_mat = _make_warm_condensate_liquid_mat()
    meniscus_mat = _make_warm_condensate_meniscus_mat()
    wisp_mat = _make_warm_vapor_wisp_mat()

    parts: list[bpy.types.Object] = []
    # Copper condenser foot pedestal & riveted cradle ribs
    parts.append(_p("WC_FootBase", mp.bm_cylinder((0.0, 0.0, 0.03), 0.21, 0.06, 24, "Z", radius2=0.18), copper, col, 0.004))
    parts.append(_p("WC_FootRim", mp.bm_tube_ring((0.0, 0.0, 0.075), 0.195, 0.145, 0.04, 24, "Z"), brass, col, 0.0))

    # Vivid warm amber glowing liquid belly + crisp teal-cyan top thermal meniscus inside smooth glass flask
    parts.append(_p("WC_LiquidCore", _bm_uvsphere((0.0, 0.0, 0.242), 0.178, (1.0, 1.0, 0.92)), liq_mat, col, bevel=0.0, smooth=True, sharp_deg=180.0))
    parts.append(_p("WC_LiquidMeniscus", mp.bm_cylinder((0.0, 0.0, 0.355), 0.132, 0.036, 24, "Z", radius2=0.112), meniscus_mat, col, bevel=0.0, smooth=True, sharp_deg=180.0))
    # Smooth clear glass flask outer bulb + neck
    parts.append(_p("WC_GlassBulb", _bm_uvsphere((0.0, 0.0, 0.255), 0.206, (1.0, 1.0, 0.96)), glass, col, bevel=0.0, smooth=True, sharp_deg=180.0, recalc_normals=False))
    parts.append(_p("WC_GlassNeck", mp.bm_open_cylinder((0.0, 0.0, 0.462), 0.074, 0.125, 24, "Z"), glass, col, bevel=0.0, smooth=True, sharp_deg=180.0, recalc_normals=False))

    # External copper condenser coil band + brass equatorial band + neck collars + thermometer dial
    parts.append(_p("WC_EquatorialBand", mp.bm_tube_ring((0.0, 0.0, 0.245), 0.228, 0.200, 0.038, 24, "Z"), brass, col, 0.0, sharp_deg=50.0))
    parts.append(_p("WC_CopperCoil", mp.bm_coil_spring((0.0, 0.0, 0.115), 0.215, 0.017, 0.055, turns=2.2, steps_per_turn=18, wire_sides=8), copper, col, bevel=0.0, smooth=True))
    parts.append(_p("WC_NeckCollar", mp.bm_tube_ring((0.0, 0.0, 0.415), 0.105, 0.072, 0.036, 24, "Z"), gold, col, 0.0))
    parts.append(_p("WC_LipFlange", mp.bm_tube_ring((0.0, 0.0, 0.518), 0.108, 0.066, 0.028, 24, "Z"), copper, col, 0.0))
    # Side curved return spout + miniature brass temperature gauge on +X
    parts.append(_p(
        "WC_SideSpout",
        mp.bm_curved_pipe([(0.16, 0.0, 0.34), (0.26, 0.0, 0.36), (0.29, 0.0, 0.24), (0.19, 0.0, 0.15)], 0.022, segs=12),
        copper,
        col,
        0.0,
    ))
    mp.add_pressure_gauge(parts, "WC_TempDial", (0.245, -0.02, 0.26), "-Y", 0.058, gold, mats["MI_FF_SunGoldGlow"], iron, col)

    # Graceful curved warm rising steam ribbons emerging from the flask mouth
    wisp_paths = [
        [(0.00, 0.00, 0.525), (-0.035, -0.01, 0.585), (0.025, 0.01, 0.645), (-0.015, 0.00, 0.700)],
        [(0.022, 0.01, 0.530), (0.058, 0.01, 0.595), (0.012, -0.01, 0.655), (0.045, 0.00, 0.705)],
    ]
    for i, wp in enumerate(wisp_paths):
        parts.append(_p(f"WC_SteamCurl_{i}", mp.bm_curved_pipe(wp, 0.016 - i * 0.003, segs=10), wisp_mat, col, bevel=0.0, smooth=True, sharp_deg=180.0))

    for o in parts:
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)

    cam_loc = Vector((0.88, -0.94, 0.68))
    target = Vector((0.02, 0.0, 0.31))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 50.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in ITEM_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    icon_blend = SCRATCH_BLEND_DIR / "SM_FF_WarmCondensate_Icon.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(icon_blend))
    toolkit.cmd_render_icon(icon_blend, T6_ICON_DIR / "T_Icon_WarmCondensate_256.png", T6_ICON_DIR / "T_Icon_WarmCondensate_512.png")


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in raw_argv:
        raw_argv = raw_argv[raw_argv.index("--") + 1 :]
    else:
        raw_argv = []

    ap = argparse.ArgumentParser(description="Build FantisFactory Steam Expansion Pathway A/C heroes & WarmCondensate icon.")
    ap.add_argument(
        "--only",
        nargs="+",
        choices=["cooling_tower", "condensing_astral_dynamo", "warm_condensate_icon"],
        help="Build only specified targets",
    )
    ap.add_argument("--skip-icons", action="store_true", help="Skip 256/512 icon renders")
    args = ap.parse_args(raw_argv)

    targets = args.only if args.only else ["cooling_tower", "condensing_astral_dynamo", "warm_condensate_icon"]
    for key in targets:
        print(f"\n=== Building Steam Expansion Hero Target: {key} ===")
        if key == "cooling_tower":
            build_cooling_tower(skip_icons=args.skip_icons)
        elif key == "condensing_astral_dynamo":
            build_condensing_astral_dynamo(skip_icons=args.skip_icons)
        elif key == "warm_condensate_icon":
            build_warm_condensate_icon()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
