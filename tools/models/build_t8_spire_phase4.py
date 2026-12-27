#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for The Spire of Ascension — Phase 4 (Tier 8 Ascension):
  - SM_FF_SpireOfAscension_Phase4            (94m Celestial High-Arcane Citadel, 15 sockets, 6 gated bays, <= 25k tris)
  - SM_FF_SpireP4_FloatingIslands            (4 hovering basalt/gold arcane monolith islands R=19.5m, <= 5k tris; attach Z=4200cm)
  - SM_FF_SpireP4_ConstellationHalo          (3-ring tilted Sun-Gold/Mithril celestial armillary halo R=13.5m, <= 5k tris; attach Z=6600cm)

Also exports composite T_Icon_SpireOfAscension_Phase4_{256,512}.png & QA_SM_FF_SpireOfAscension_Phase4_Assembled.png.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t8_spire_phase4.py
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
import shop_common as sc  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier08" / "spire"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SPIRE_LIGHTS = [
    ("Studio_Key_Light", Vector((-78.0, -86.0, 112.0)), 320000.0, 48.0),
    ("Studio_Fill_Light", Vector((74.0, -64.0, 68.0)), 145000.0, 52.0),
    ("Studio_Rim_Light", Vector((54.0, 82.0, 96.0)), 185000.0, 46.0),
]

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -38.0, 32.0)), 42000.0, 18.0),
    ("Studio_Fill_Light", Vector((-30.0, -24.0, 18.0)), 19000.0, 20.0),
    ("Studio_Rim_Light", Vector((-20.0, 34.0, 28.0)), 26000.0, 18.0),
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
    return mp.create_part(
        name, bm, mat, col, bevel_width=bevel, bevel_segments=1 if bevel > 0.0 else 0, smooth=smooth, sharp_angle_deg=sharp_deg
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


def _bm_tilted_ring(r_out: float, r_in: float, depth: float, rot_deg: tuple[float, float, float], segs: int = 32) -> bmesh.types.BMesh:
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


def _make_spire4_core_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    patina = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mithril = mats["M_FF_MithrilSteel"]
    mahogany = mats["M_FF_Mahogany"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Monumental Mithril-trimmed Basalt Citadel Base (Z = 0..6.4m)
    parts.append(_p("S4_CoreDeck", mp.bm_cylinder((0.0, 0.0, 2.91), 18.20, 5.82, 24, "Z"), basalt, col, 0.04))
    parts.append(_p("S4_DeckSlab", mp.bm_cylinder((0.0, 0.0, 5.96), 19.35, 0.44, 24, "Z"), mithril, col, 0.04))
    for k in range(16):
        th = 2.0 * math.pi * (k + 0.5) / 16.0
        yaw = math.degrees(th)
        parts.append(_p(f"S4_RingWall_{k}", mp.bm_box((15.60 * math.cos(th), 15.60 * math.sin(th), 2.86), (6.60, 6.20, 5.72), (0.0, 0.0, yaw)), basalt, col, 0.03))
        parts.append(_p(f"S4_Buttress_{k}", mp.bm_box((19.35 * math.cos(th), 19.35 * math.sin(th), 3.30), (1.85, 1.65, 6.60), (0.0, 0.0, yaw)), stone, col, 0.03))

    # 2. All 15 Exact Vanilla Leg Socket Plinths & Spurs
    for idx, (sname, (fx, fy, _fz)) in enumerate(spire1.SPIRE_SOCKETS):
        parts.append(_p(f"S4_SocketPlinth_{sname}", mp.bm_frustum(0.0, 1.15, 1.35, 1.35, 1.05, 1.05, cx=fx, cy=fy), stone, col, 0.03))
        r_foot = math.hypot(fx, fy)
        if r_foot > 19.5:
            parts.append(_p(f"S4_SocketSpur_{idx}", mp.bm_beam((fx, fy, 0.65), (fx * (18.2 / r_foot), fy * (18.2 / r_foot), 2.40), 1.45, 1.25), basalt, col, 0.03))

    # 3. Twin Upgraded Gatehouses (X=12,15,18 Y=+-20 Z=1.0 + PortVoid) + Access Stairs & Ladders
    spire1._add_conveyor_gatehouse(+1.0, stone, basalt, mahogany, brass, iron, col, parts)
    spire1._add_conveyor_gatehouse(-1.0, stone, basalt, mahogany, brass, iron, col, parts)
    for side_y in (-1.0, 1.0):
        ly = side_y * 12.80
        parts.append(_p(f"S4_Stair_{side_y}", mp.bm_box((20.80, ly, 2.65), (4.20, 2.80, 5.30)), stone, col, 0.03))
        for sy_rail in (-1.0, 1.0):
            parts.append(_p(f"S4_LadRail_{side_y}_{sy_rail}", mp.bm_box((22.35, ly + sy_rail * 0.36, 3.05), (0.14, 0.14, 6.10)), iron, col, 0.0))
        for r in range(14):
            parts.append(_p(f"S4_LadRung_{side_y}_{r}", mp.bm_cylinder((22.35, ly, 0.45 + r * 0.42), 0.045, 0.72, 6, "Y"), gold, col, 0.0, False))

    # 4. Towering 5-Tier High-Arcane Mithril & Gold Sanctuary (Z = 6.1..68.0 m)
    spire_tiers = [
        (6.10, 19.20, 9.80, 8.30, basalt, stone),
        (19.20, 33.40, 7.60, 6.10, mithril, gold),
        (33.40, 47.00, 5.60, 4.40, basalt, gold),
        (47.00, 59.50, 4.10, 3.10, mithril, gold),
        (59.50, 71.00, 2.95, 2.05, patina, gold),
    ]
    for idx, (z0, z1, r0, r1, wall_m, trim_m) in enumerate(spire_tiers):
        parts.append(_p(f"S4_KeepTier_{idx}", mp.bm_cylinder((0.0, 0.0, (z0 + z1) * 0.5), r0, z1 - z0, 8, "Z", radius2=r1), wall_m, col, 0.04))
        parts.append(_p(f"S4_KeepCornice_{idx}", mp.bm_cylinder((0.0, 0.0, z1), r1 + 0.70, 0.75, 8, "Z", radius2=r1 + 0.40), trim_m, col, 0.03))

    # 8 Sweeping Astral-Violet & Cyan Ley Ribs + Lancet Glow Windows
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        parts.append(_p(f"S4_LeyRib_{idx}", mp.bm_beam((9.10 * c, 9.10 * s, 6.20), (2.75 * c, 2.75 * s, 63.00), 0.85, 0.85), mithril, col, 0.02))
        chan_mat = violet if idx % 2 == 0 else cyan
        parts.append(_p(f"S4_LeyChan_{idx}", mp.bm_beam((9.55 * c, 9.55 * s, 7.20), (3.18 * c, 3.18 * s, 62.00), 0.36, 0.24), chan_mat, col, 0.0))

        th_w = math.radians(idx * 45.0 + 22.5)
        cw, sw = math.cos(th_w), math.sin(th_w)
        parts.append(_p(f"S4_LancetLow_{idx}", mp.bm_box((8.60 * cw, 8.60 * sw, 12.60), (0.45, 1.50, 6.80), (0.0, 0.0, math.degrees(th_w))), emerald, col, 0.0))
        parts.append(_p(f"S4_LancetMid_{idx}", mp.bm_box((6.35 * cw, 6.35 * sw, 26.20), (0.40, 1.10, 5.60), (0.0, 0.0, math.degrees(th_w))), cyan, col, 0.0))
        parts.append(_p(f"S4_LancetHi_{idx}", mp.bm_box((4.40 * cw, 4.40 * sw, 40.20), (0.35, 0.85, 4.60), (0.0, 0.0, math.degrees(th_w))), violet, col, 0.0))

    # 5. 8 Outer Celestial Buttress Spires + Double Flying Arches + Pinnacles & Gallery Colonnades (R=16.0m)
    colonnade_bm = bmesh.new()
    finial_bm = bmesh.new()
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        px, py = 16.00 * c, 16.00 * s
        parts.append(_p(f"S4_OuterPier_{idx}", mp.bm_frustum(6.10, 18.80, 1.65, 1.65, 1.15, 1.15, px, py), basalt, col, 0.04))
        parts.append(_p(f"S4_OuterCap_{idx}", mp.bm_cylinder((px, py, 19.20), 1.45, 0.65, 8, "Z"), gold, col, 0.02))
        parts.append(_p(f"S4_OuterSpire_{idx}", mp.bm_frustum(19.50, 24.40, 0.92, 0.92, 0.14, 0.14, px, py), mithril, col, 0.02))
        parts.append(_p(f"S4_OuterGem_{idx}", _bm_crystal_spire((px, py, 24.40), 0.45, 1.25, sides=6), violet, col, 0.0))
        parts.append(_p(f"S4_FlyerLow_{idx}", mp.bm_beam((px, py, 11.80), (8.40 * c, 8.40 * s, 17.50), 1.05, 1.30), stone, col, 0.02))
        parts.append(_p(f"S4_FlyerHigh_{idx}", mp.bm_beam((px, py, 17.00), (6.30 * c, 6.30 * s, 27.60), 0.90, 1.15), mithril, col, 0.02))
        # Arched Gothic tracery struts under flyer arches + Tier-1 & Tier-2 pinnacle spires
        mp._append_bm(colonnade_bm, mp.bm_beam((12.40 * c, 12.40 * s, 6.10), (12.40 * c, 12.40 * s, 13.80), 0.72, 0.72))
        mp._append_bm(colonnade_bm, mp.bm_beam((12.40 * c, 12.40 * s, 13.60), (9.20 * c, 9.20 * s, 19.20), 0.68, 0.68))
        mp._append_bm(finial_bm, mp.bm_frustum(19.20, 22.80, 0.56, 0.56, 0.14, 0.14, 7.75 * c, 7.75 * s))
        mp._append_bm(finial_bm, mp.bm_frustum(33.40, 36.60, 0.44, 0.44, 0.10, 0.10, 5.75 * c, 5.75 * s))
        mp._append_bm(finial_bm, mp.bm_frustum(47.00, 49.80, 0.36, 0.36, 0.08, 0.08, 4.25 * c, 4.25 * s))

    bmesh.ops.recalc_face_normals(colonnade_bm, faces=colonnade_bm.faces)
    bmesh.ops.recalc_face_normals(finial_bm, faces=finial_bm.faces)
    parts.append(_p("S4_GothicArchTruss", colonnade_bm, stone, col, 0.0))
    parts.append(_p("S4_TierPinnacles", finial_bm, gold, col, 0.0))

    # Perimeter Gothic iron gallery railings around Tier 0 deck (Z=6.2m) & Tier 1 observation collar (Z=19.6m)
    mp.add_catwalk_railing(parts, "S4_GalRail0", [(18.6 * math.cos(k * math.pi / 8.0), 18.6 * math.sin(k * math.pi / 8.0), 6.20) for k in range(16)], iron, col, height=0.95, closed=True, post_w=0.14, rail_w=0.10)
    mp.add_catwalk_railing(parts, "S4_GalRail1", [(8.55 * math.cos(k * math.pi / 4.0), 8.55 * math.sin(k * math.pi / 4.0), 19.60) for k in range(8)], gold, col, height=0.88, closed=True, post_w=0.12, rail_w=0.09)

    # 6. Celestial Pinnacle Crown, Crown Buttress Finials & 14m Astral Obelisk Crystal (Z = 71.0..94.0m)
    parts.append(_p("S4_CrownDrum", mp.bm_cylinder((0.0, 0.0, 74.20), 2.35, 6.20, 8, "Z", radius2=1.65), brass, col, 0.03))
    parts.append(_p("S4_CrownCollar", mp.bm_tube_ring((0.0, 0.0, 76.20), 3.65, 2.05, 0.72, 16, "Z"), gold, col, 0.02))
    parts.append(_p("S4_CrownUpperRing", mp.bm_tube_ring((0.0, 0.0, 79.60), 2.85, 1.95, 0.45, 16, "Z"), mithril, col, 0.015))
    parts.append(_p("S4_CrownCradle", mp.bm_cylinder((0.0, 0.0, 79.40), 1.45, 2.60, 8, "Z", radius2=0.95), mithril, col, 0.02))
    parts.append(_p("S4_ApexCrystal", _bm_crystal_spire((0.0, 0.0, 80.50), 1.15, 13.50, sides=6), violet, col, 0.0))
    parts.append(_p("S4_ApexLower", _bm_crystal_spire((0.0, 0.0, 80.50), 1.15, 3.60, sides=6, invert=True), cyan, col, 0.0))
    parts.append(_p("S4_CopperSeal", mp.bm_tube_ring((0.0, 0.0, 81.80), 1.35, 0.95, 0.42, 12, "Z"), copper, col, 0.01))
    return parts


def _make_floating_islands_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """4 sculpted craggy floating sanctuary monolith islands with Gothic shrine pavilions at R=19.5m."""
    basalt, stone, mithril, gold, brass, patina, emerald, violet = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_DressedStone"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Brass"],
        mats["M_FF_PatinaCopper"],
        mats["MI_FF_EmeraldRuneGlow"],
        mats["MI_FF_AstralVioletGlow"],
    )
    parts: list[bpy.types.Object] = []
    for idx in range(4):
        th = math.radians(idx * 90.0 + 45.0)
        c, s = math.cos(th), math.sin(th)
        yaw = math.degrees(th)
        rx, ry = 19.50 * c, 19.50 * s
        # Sculpted faceted rock island crag + stepped paved shrine dais
        parts.append(_p(f"FI_RockMass_{idx}", mp.bm_faceted_rock((rx, ry, -0.55), (5.60, 5.20, 2.80), (0.0, 0.0, yaw), 801 + idx * 17, 0.28), basalt, col, 0.0))
        parts.append(_p(f"FI_Deck_{idx}", mp.bm_cylinder((rx, ry, 0.65), 3.15, 0.65, 8, "Z", radius2=2.85), stone, col, 0.025))
        parts.append(_p(f"FI_DeckTrim_{idx}", mp.bm_tube_ring((rx, ry, 0.98), 3.05, 2.45, 0.24, 12, "Z"), gold, col, 0.0))
        parts.append(_p(f"FI_UnderRoot_{idx}", _bm_crystal_spire((rx, ry, -1.10), 2.35, 6.20, sides=6, invert=True), basalt, col, 0.03))
        # Open 4-pillar Gothic Shrine Pavilion cradling the glowing Astral Beacon
        for px_o, py_o in ((-1.35, -1.35), (1.35, -1.35), (1.35, 1.35), (-1.35, 1.35)):
            wx = rx + px_o * c - py_o * s
            wy = ry + px_o * s + py_o * c
            parts.append(_p(f"FI_Col_{idx}_{px_o:.1f}_{py_o:.1f}", mp.bm_beam((wx, wy, 0.95), (wx, wy, 5.20), 0.34, 0.34), mithril, col, 0.015))
        parts.append(_p(f"FI_ShrineCornice_{idx}", mp.bm_cylinder((rx, ry, 5.35), 2.35, 0.55, 8, "Z"), brass, col, 0.02))
        parts.append(_p(f"FI_ShrineRoof_{idx}", mp.bm_frustum(5.60, 7.60, 1.95, 1.95, 0.25, 0.25, rx, ry), patina, col, 0.02))
        parts.append(_p(f"FI_BeaconCore_{idx}", _bm_crystal_spire((rx, ry, 1.65), 0.68, 3.10, sides=6), violet, col, 0.0))
        parts.append(_p(f"FI_Finial_{idx}", _bm_crystal_spire((rx, ry, 7.60), 0.45, 1.65, sides=6), gold, col, 0.0))
        parts.append(_p(f"FI_CoreGem_{idx}", _bm_crystal_spire((rx, ry, -7.10), 0.68, 2.25, sides=6, invert=True), emerald, col, 0.0))
    return parts


def _make_constellation_halo_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """3-ring counter-tilted Sun-Gold & Mithril celestial astrolabe halo with radial spokes & star prisms."""
    gold, mithril, brass, cyan, violet = (
        mats["M_FF_SunGold"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"],
        mats["MI_FF_ArcaneCyanGlow"], mats["MI_FF_AstralVioletGlow"],
    )
    parts: list[bpy.types.Object] = []
    specs = [
        ("Outer", 13.80, 12.85, 0.72, (24.0, 14.0, 0.0), gold),
        ("Mid", 11.20, 10.35, 0.58, (-34.0, 18.0, 28.0), mithril),
        ("Inner", 8.60, 7.85, 0.48, (18.0, -42.0, 55.0), brass),
    ]
    spokes_bm = bmesh.new()
    for tag, ro, ri, dep, rdeg, rmat in specs:
        parts.append(_p(f"CH_{tag}Ring", _bm_tilted_ring(ro, ri, dep, rdeg, 36), rmat, col, 0.0, True, 50.0))
        parts.append(_p(f"CH_{tag}InnerRim", _bm_tilted_ring(ri - 0.12, ri - 0.45, dep * 0.55, rdeg, 32), brass, col, 0.0, True, 50.0))
        rot_m = Euler([math.radians(a) for a in rdeg], "XYZ").to_matrix().to_4x4()
        gmat = violet if tag != "Mid" else cyan
        for k in range(8):
            th = 2.0 * math.pi * k / 8.0
            c, s = math.cos(th), math.sin(th)
            p_out = rot_m @ Vector(((ro + 0.42) * c, (ro + 0.42) * s, 0.0))
            p_in = rot_m @ Vector(((ri - 0.42) * c, (ri - 0.42) * s, 0.0))
            mp._append_bm(spokes_bm, mp.bm_beam((p_in.x, p_in.y, p_in.z), (p_out.x, p_out.y, p_out.z), 0.22, 0.18))
            parts.append(_p(f"CH_{tag}Star_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.46, 1.05), gmat, col, 0.0, False))
    bmesh.ops.recalc_face_normals(spokes_bm, faces=spokes_bm.faces)
    parts.append(_p("CH_AstrolabeSpokes", spokes_bm, gold, col, 0.0))
    return parts


def _export_submesh(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    texels: float = 0.20,
    qa_out: Path | None = None,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
    budget: int = 25000,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    parts = builder(mats, col)
    _check_budget(name, parts, budget)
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


def _render_assembled_phase4_showcase() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()

    for o in _make_spire4_core_parts(mats, col):
        mp.apply_box_uv(o.data, 0.16, True)
        mp.apply_weighted_normals(o)
    for fn, offset in (
        (_make_floating_islands_parts, Vector((0.0, 0.0, 42.0))),
        (_make_constellation_halo_parts, Vector((0.0, 0.0, 66.0))),
    ):
        for o in fn(mats, col):
            mp.apply_box_uv(o.data, 0.24, True)
            mp.apply_weighted_normals(o)
            o.location = offset

    cam_loc = Vector((78.0, -90.0, 62.0))
    target = Vector((0.0, 0.0, 42.0))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 28.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in SPIRE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_SpireOfAscension_Phase4.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(
        comp_blend,
        ICON_DIR / "T_Icon_SpireOfAscension_Phase4_256.png",
        ICON_DIR / "T_Icon_SpireOfAscension_Phase4_512.png",
    )
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_SpireOfAscension_Phase4_Assembled.png", cam_loc, target, cam_lens=28.0)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    core_name = "SM_FF_SpireOfAscension_Phase4"
    phase4_ucx: list[tuple[str, bmesh.types.BMesh]] = [
        (f"UCX_{core_name}_Tier0", mp.bm_cylinder((0.0, 0.0, 12.65), 9.85, 13.10, 8, "Z", radius2=8.35)),
        (f"UCX_{core_name}_Tier1", mp.bm_cylinder((0.0, 0.0, 26.30), 7.65, 14.20, 8, "Z", radius2=6.15)),
        (f"UCX_{core_name}_Tier2", mp.bm_cylinder((0.0, 0.0, 40.20), 5.65, 13.60, 8, "Z", radius2=4.45)),
        (f"UCX_{core_name}_Tier3", mp.bm_cylinder((0.0, 0.0, 53.25), 4.15, 12.50, 8, "Z", radius2=3.15)),
        (f"UCX_{core_name}_Crown", mp.bm_cylinder((0.0, 0.0, 74.00), 3.00, 28.00, 8, "Z", radius2=1.30)),
    ]
    core_boxes = [
        (f"UCX_{core_name}_Deck", (0.0, 0.0, 3.00), (36.8, 36.8, 6.0)),
        (f"UCX_{core_name}_GateN", (15.0, 19.6, 3.00), (8.6, 5.2, 6.0)),
        (f"UCX_{core_name}_GateS", (15.0, -19.6, 3.00), (8.6, 5.2, 6.0)),
    ]
    _export_submesh(
        core_name,
        _make_spire4_core_parts,
        core_boxes,
        Vector((76.0, -86.0, 58.0)),
        Vector((0.0, 0.0, 40.0)),
        SPIRE_LIGHTS,
        sockets=spire1.SPIRE_SOCKETS,
        texels=0.16,
        qa_out=QA_DIR / f"QA_{core_name}.png",
        ucx_bmeshes=phase4_ucx,
        budget=25000,
    )
    _export_submesh(
        "SM_FF_SpireP4_FloatingIslands",
        _make_floating_islands_parts,
        [],
        Vector((44.0, -48.0, 26.0)),
        Vector((0.0, 0.0, 1.0)),
        SUB_LIGHTS,
        texels=0.26,
        qa_out=QA_DIR / "QA_SM_FF_SpireP4_FloatingIslands.png",
        budget=5000,
    )
    _export_submesh(
        "SM_FF_SpireP4_ConstellationHalo",
        _make_constellation_halo_parts,
        [],
        Vector((32.0, -34.0, 22.0)),
        Vector((0.0, 0.0, 0.0)),
        SUB_LIGHTS,
        texels=0.28,
        qa_out=QA_DIR / "QA_SM_FF_SpireP4_ConstellationHalo.png",
        budget=5000,
    )
    _render_assembled_phase4_showcase()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
