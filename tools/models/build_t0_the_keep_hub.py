#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 The Keep / Outpost Lodge (SM_FF_TheKeep_HUB),
replacing vanilla HUB (Build_TradingPost_C SM_Hub_Stg_01..06).

Verified Coordinate Transform (MainMesh rot=(0,0,0), loc=(0,0,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Integrated Sub-Building & Interior Clearances (Blender m):
      * mGenerator1Location:            (+1.900, +10.985, 0.900) -> Rear Hearth Deck top Z=0.88m
      * mGenerator2Location:            (-1.900, +10.985, 0.900) -> Rear Hearth Deck top Z=0.88m
      * mHubTerminalLocation:           ( 0.000,   0.000,-0.666) -> Porch Deck top Z=0.68m
      * mStorageLocation:               (-3.400,  -0.600, 0.700) -> Porch Deck top Z=0.68m
      * mWorkBenchLocation:             (+0.100,  -5.400, 0.400) -> Courtyard Deck top Z=0.38m
      * mCalendarLocation:              (+2.200,   0.000, 2.500) -> Flush South Exterior Wall Y=+0.04m
      * mCharacterCustomizationLocation:(+0.385,  +7.816, 1.759) -> Great Hall North Wardrobe Alcove (floor Z=1.30m)
      * mMiniGameLocation:              (-3.335,  +2.181, 2.400) -> Great Hall West-South Study Desk (top Z=2.10m)
      * mPioneerPottyLocation:          (+3.800,  +1.000, 1.700) -> Great Hall SE Privy Corner (floor Z=1.30m)
      * PlayerStart0..3:                (+3.579,+3.931,3.064), (+1.509,+5.791,3.154),
                                        (+2.039,+4.171,3.154), (+2.969,+5.801,3.154)
                                        -> Unobstructed interior walkable floor at Z=1.30m
      * HubLadderComponent:             (-4.592,  +7.907, 4.625) -> Exterior West Lodge roof ladder
  - Leg Sockets (lowercase foot_01..06):
      * foot_01: (+5.382,  +1.396, 1.00)
      * foot_02: (+5.382,  +8.774, 1.00)
      * foot_03: (+5.382, -10.085, 1.00)
      * foot_04: (-5.963, -10.085, 1.00)
      * foot_05: (-7.711,  +1.396, 1.00)
      * foot_06: (-7.709,  +8.774, 1.00)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_the_keep_hub.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

REF_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "TradingPost"
    / "Mesh"
    / "SM_Hub_Stg_06.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TheKeep_HUB.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TheKeep_HUB.fbx"
ICON_256 = ICON_DIR / "T_Icon_TheKeep_HUB_256.png"
ICON_512 = ICON_DIR / "T_Icon_TheKeep_HUB_512.png"

FLOOR_Z = 1.30
EAVE_Z = 4.75
RIDGE_Z = 8.65

PLAYER_STARTS = (
    ("PlayerStart0", (3.579, 3.931, 3.064)),
    ("PlayerStart1", (1.509, 5.791, 3.154)),
    ("PlayerStart2", (2.039, 4.171, 3.154)),
    ("PlayerStart3", (2.969, 5.801, 3.154)),
)


def _p(
    name: str,
    bm,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    smooth: bool = True,
    segs: int = 1,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, smooth=smooth, bevel_segments=segs)


def _aabb_intersects(
    a_min: tuple[float, float, float],
    a_max: tuple[float, float, float],
    b_min: tuple[float, float, float],
    b_max: tuple[float, float, float],
    tol: float = 1e-4,
) -> bool:
    return (
        a_max[0] > b_min[0] + tol
        and a_min[0] < b_max[0] - tol
        and a_max[1] > b_min[1] + tol
        and a_min[1] < b_max[1] - tol
        and a_max[2] > b_min[2] + tol
        and a_min[2] < b_max[2] - tol
    )


def _ucx_bounds(center: tuple[float, float, float], size: tuple[float, float, float]):
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    return (cx - hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz + hz)


def _validate_clearances(ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]) -> None:
    """Assert single-token UCX names, unobstructed respawn capsules, open doorway, and station clearances."""
    prefix = "UCX_SM_FF_TheKeep_HUB_"
    parsed = []
    for name, center, size in ucx_boxes:
        assert name.startswith(prefix), f"Bad UCX prefix on '{name}'"
        suffix = name[len(prefix):]
        assert suffix and "_" not in suffix, f"Extra underscore in UCX suffix '{name}' (UE5 drops multi-token UCX!)"
        parsed.append((name, *_ucx_bounds(center, size)))

    floor_entry = [b for b in parsed if b[0] == "UCX_SM_FF_TheKeep_HUB_LodgeFloor"]
    assert len(floor_entry) == 1, "Missing LodgeFloor UCX hull"
    _, fl_min, fl_max = floor_entry[0]
    assert abs(fl_max[2] - FLOOR_Z) < 1e-4, f"Expected LodgeFloor top at Z={FLOOR_Z}, got {fl_max[2]}"

    # 1-2. Verify every PlayerStart spawns inside LodgeFloor XY and has zero blocking collisions along capsule [1.32..3.30]
    for pname, (px, py, pz) in PLAYER_STARTS:
        assert fl_min[0] + 0.45 <= px <= fl_max[0] - 0.45 and fl_min[1] + 0.45 <= py <= fl_max[1] - 0.45, (
            f"{pname} ({px},{py}) outside LodgeFloor [{fl_min}..{fl_max}]"
        )
        cap_min = (px - 0.45, py - 0.45, FLOOR_Z + 0.02)
        cap_max = (px + 0.45, py + 0.45, 3.30)
        for uname, umin, umax in parsed:
            if _aabb_intersects(cap_min, cap_max, umin, umax):
                raise AssertionError(f"{pname} spawn capsule intersects {uname} [{umin}..{umax}]")
        assert pz - 2.50 <= FLOOR_Z <= pz, f"{pname} Z={pz} out of 2.50m ground search range for floor Z={FLOOR_Z}"

    # 3. Verify West doorway walkthrough volume (X in [-5.2, -3.5], Y in [4.25, 5.75], Z in [1.32, 3.60]) is clear
    door_min = (-5.20, 4.25, FLOOR_Z + 0.02)
    door_max = (-3.50, 5.75, 3.60)
    for uname, umin, umax in parsed:
        if _aabb_intersects(door_min, door_max, umin, umax):
            raise AssertionError(f"West doorway volume intersects {uname} [{umin}..{umax}]")

    # 4. Verify interactive sub-actors have zero blocking collision overlaps
    stations = [
        ("CharacterCustomizationLocation", (0.385 - 0.40, 7.816 - 0.40, FLOOR_Z + 0.05), (0.385 + 0.40, 7.816 + 0.35, 3.20)),
        ("CalendarLocation_Front", (1.45, -0.25, 2.08), (2.95, 0.03, 2.92)),
        ("MiniGameLocation", (-3.335 - 0.35, 2.181 - 0.35, 2.15), (-3.335 + 0.35, 2.181 + 0.35, 3.20)),
        ("Potty", (3.800 - 0.35, 1.000 - 0.35, FLOOR_Z + 0.05), (3.800 + 0.35, 1.000 + 0.35, 2.80)),
    ]
    for sname, smin, smax in stations:
        for uname, umin, umax in parsed:
            if _aabb_intersects(smin, smax, umin, umax):
                raise AssertionError(f"{sname} overlaps {uname} [{umin}..{umax}]")


def _add_decks_and_stairs(parts: list[bpy.types.Object], mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    stone = mats["M_FF_RoughStone"]

    # A) Courtyard Deck (Z = 0.0..0.38m) under WorkBench (+0.10, -5.40, 0.40) & Signal Brazier (Y = -10.35m)
    parts.append(_p("CourtyardStoneSkirt", mp.bm_box((-0.30, -7.65, 0.14), (11.60, 10.40, 0.28)), stone, col, 0.03))
    parts.append(_p("CourtyardPlankDeck", mp.bm_box((-0.30, -7.65, 0.33), (11.30, 10.10, 0.10)), planks, col, 0.02))

    # B) Front Porch Deck (Z = 0.0..0.68m, X in [-5.95,+5.25], Y in [-2.49,+0.04]) flush against Keep South Wall Y=+0.04m
    parts.append(_p("PorchStoneSkirt", mp.bm_box((-0.35, -1.24, 0.29), (11.40, 2.56, 0.58)), stone, col, 0.03))
    parts.append(_p("PorchPlankDeck", mp.bm_box((-0.35, -1.225, 0.63), (11.20, 2.53, 0.10)), planks, col, 0.02))
    # Flush Abutting West Porch Apron Wing (X in [-7.55,-5.95], Y in [-2.49,-0.25], zero X-overlap with PorchPlankDeck!)
    parts.append(_p("WestPorchStoneSkirt", mp.bm_box((-6.75, -1.39, 0.29), (1.60, 2.34, 0.58)), stone, col, 0.03))
    parts.append(_p("WestPorchPlankDeck", mp.bm_box((-6.75, -1.37, 0.63), (1.60, 2.24, 0.10)), planks, col, 0.02))

    # Wide Courtyard-to-Porch Steps at X=-2.05m & X=+3.15m
    for sx_step in (-2.05, 3.15):
        parts.append(_p(f"PorchStep_{sx_step:.1f}", mp.bm_box((sx_step, -2.62, 0.48), (2.20, 0.44, 0.14)), oak, col, 0.012))

    # C) Raised West Approach Deck @ Z=1.30m (X in [-7.65,-4.45], Y in [+1.15,+8.85]) flush with Great Hall floor
    parts.append(_p("WestLodgeApron", mp.bm_box((-6.05, 5.00, 0.59), (3.20, 7.70, 1.18)), stone, col, 0.03))
    parts.append(_p("WestLodgeDeck", mp.bm_box((-6.05, 5.00, 1.24), (3.16, 7.66, 0.12)), planks, col, 0.02))

    # 4-Step Timber Staircase (Y in [-0.25,+1.15]) rising from Porch Z=0.68m to WestLodgeDeck Z=1.30m
    step_specs = [
        ("WestStair1", -0.07, 0.42, 0.84),
        ("WestStair2", +0.28, 0.50, 1.00),
        ("WestStair3", +0.63, 0.575, 1.15),
        ("WestStair4", +0.98, 0.65, 1.30),
    ]
    for sname, sy, sz_c, sz_h in step_specs:
        parts.append(_p(f"{sname}_Stone", mp.bm_box((-6.02, sy, sz_c - 0.05), (2.82, 0.36, sz_h - 0.10)), stone, col, 0.015))
        parts.append(_p(f"{sname}_Tread", mp.bm_box((-6.02, sy, sz_h - 0.05), (2.88, 0.38, 0.10)), oak, col, 0.01))
    # Flanking outer stair curb stringer
    parts.append(_p("WestStairStringer", mp.bm_beam((-7.50, -0.22, 0.84), (-7.50, 1.18, 1.48), 0.16, 0.24), oak, col, 0.01))

    # Outer West Timber Guardrail along WestLodgeDeck outer edge (X=-7.52, Y in [+1.25,+8.75])
    parts.append(_p("WestRailTop", mp.bm_box((-7.52, 5.00, 2.22), (0.14, 7.56, 0.10)), oak, col, 0.01))
    parts.append(_p("WestRailMid", mp.bm_box((-7.52, 5.00, 1.76), (0.10, 7.46, 0.08)), oak, col, 0.008))
    for k in range(11):
        py = 1.30 + k * 0.74
        is_main = k in (0, 5, 10)
        w = 0.18 if is_main else 0.09
        h = 1.02 if is_main else 0.90
        parts.append(_p(f"WestRailPost_{k}", mp.bm_box((-7.52, py, 1.30 + h * 0.5), (w, w, h)), oak, col, 0.008 if is_main else 0.0))

    # D) Rear Generator Hearth Deck (Z=0.0..0.88m, Y in [+8.75,+12.90]) & 2 North Transition Steps off WestLodgeDeck
    parts.append(_p("GenDeckStoneBase", mp.bm_box((-0.20, 10.82, 0.39), (10.50, 4.30, 0.78)), stone, col, 0.03))
    parts.append(_p("GenDeckPlankTop", mp.bm_box((-0.20, 10.82, 0.83), (10.20, 4.10, 0.10)), planks, col, 0.02))
    # Transition Apron connecting North West steps seamlessly onto Rear Generator Deck
    parts.append(_p("WestGenApronStone", mp.bm_box((-6.18, 9.55, 0.39), (2.60, 1.50, 0.78)), stone, col, 0.025))
    parts.append(_p("WestGenApronPlank", mp.bm_box((-6.18, 9.55, 0.83), (2.56, 1.46, 0.10)), planks, col, 0.015))
    # 2 North transition steps from WestLodgeDeck (Z=1.30m) down to WestGenApron (Z=0.88m)
    parts.append(_p("WestNorthStepStone", mp.bm_box((-6.18, 9.05, 0.49), (2.52, 0.44, 0.98)), stone, col, 0.015))
    parts.append(_p("WestNorthStepTread", mp.bm_box((-6.18, 9.05, 1.04), (2.58, 0.46, 0.10)), oak, col, 0.01))

    # Rear Generator Parapet (leaving X=-5.15, Y=[+8.85,+9.85] open to walk from WestNorthStep onto GenDeck)
    parts.append(_p("GenRearParapet", mp.bm_box((-0.20, 12.74, 1.32), (10.20, 0.36, 0.88)), stone, col, 0.025))
    parts.append(_p("GenSideParapet_E", mp.bm_box((4.75, 10.85, 1.32), (0.36, 3.90, 0.88)), stone, col, 0.025))
    parts.append(_p("GenSideParapet_W", mp.bm_box((-5.15, 11.30, 1.32), (0.36, 2.90, 0.88)), stone, col, 0.025))

    # E) Outer Footing Spurs & Side Entry Stairs matching all 6 foot sockets (foot_01..06)
    foot_pts = (
        (5.382, 1.396),
        (5.382, 8.774),
        (5.382, -10.085),
        (-5.963, -10.085),
        (-7.711, 1.396),
        (-7.709, 8.774),
    )
    for idx, (fx, fy) in enumerate(foot_pts):
        parts.append(_p(f"KeepFootPad_{idx}", mp.bm_frustum(0.0, 0.36, 0.72, 0.72, 0.58, 0.58, cx=fx, cy=fy), stone, col, 0.025))
    for st in range(2):
        parts.append(_p(f"WestSideStair_{st}", mp.bm_box((-6.25 - st * 0.48, -5.40, 0.26 - st * 0.12), (0.52, 3.20, 0.14)), oak, col, 0.012))
        parts.append(_p(f"EastSideStair_{st}", mp.bm_box((5.65 + st * 0.48, -5.40, 0.26 - st * 0.12), (0.52, 3.20, 0.14)), oak, col, 0.012))


def _add_wall_segment(
    parts: list[bpy.types.Object],
    prefix: str,
    center_xy: tuple[float, float],
    span_xy: tuple[float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build a hollow-wall segment with stone lower dado (Z=0..1.98m) + timber plank upper (Z=1.98..4.75m) + belt trim."""
    stone = mats["M_FF_RoughStone"]
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]
    cx, cy = center_xy
    sx, sy = span_xy
    parts.append(_p(f"{prefix}_Dado", mp.bm_box((cx, cy, 0.99), (sx, sy, 1.98)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_Upper", mp.bm_box((cx, cy, 3.365), (sx - 0.02, sy - 0.02, 2.77)), planks, col, 0.02))
    parts.append(_p(f"{prefix}_Belt", mp.bm_box((cx, cy, 1.98), (sx + 0.06, sy + 0.06, 0.16)), oak, col, 0.012))
    parts.append(_p(f"{prefix}_Eave", mp.bm_box((cx, cy, EAVE_Z), (sx + 0.08, sy + 0.08, 0.28)), oak, col, 0.015))


def _add_great_hall_shell(parts: list[bpy.types.Object], mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    stone = mats["M_FF_RoughStone"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]

    # 1. Great Hall Interior Walkable Floor Slab (Z_top = 1.30m across X=[-4.55,+4.65], Y=[+0.04,+8.75])
    parts.append(_p("LodgeFloorStone", mp.bm_box((0.05, 4.395, 0.59), (9.20, 8.71, 1.18)), stone, col, 0.025))
    parts.append(_p("LodgeFloorPlanks", mp.bm_box((0.05, 4.395, 1.24), (9.16, 8.67, 0.12)), planks, col, 0.015))

    # 2. Hollow Perimeter Walls (0.40m thick -> clear room X in [-4.15,+4.25], Y in [+0.44,+8.35])
    # South (Front) Wall: Y in [+0.04,+0.44] (outer face flush at Y=+0.04m behind CalendarLocation (+2.20, 0.00, 2.50))
    _add_wall_segment(parts, "WallSouth", (0.05, 0.24), (9.20, 0.40), mats, col)
    # North (Rear) Wall: Y in [+8.35,+8.75]
    _add_wall_segment(parts, "WallNorth", (0.05, 8.55), (9.20, 0.40), mats, col)
    # East (+X) Wall: X in [+4.25,+4.65]
    _add_wall_segment(parts, "WallEast", (4.45, 4.395), (0.40, 8.71), mats, col)
    # West (-X) Wall split around Wide-Open Portal Archway (Y in [+4.05,+5.95], Z in [1.30,+3.85])
    _add_wall_segment(parts, "WallWestS", (-4.35, 2.045), (0.40, 4.01), mats, col)
    _add_wall_segment(parts, "WallWestN", (-4.35, 7.35), (0.40, 2.80), mats, col)
    # Doorway Header Wall above archway (Y in [+4.05,+5.95], Z in [+3.85,+4.75])
    parts.append(_p("WallWestHeader", mp.bm_box((-4.35, 5.00, 4.30), (0.38, 1.92, 0.90)), planks, col, 0.015))
    parts.append(_p("WallWestHeaderEave", mp.bm_box((-4.35, 5.00, EAVE_Z), (0.46, 1.98, 0.28)), oak, col, 0.012))

    # Heavy Oak Corner Pilasters on all 4 corners (proud 0.50m to avoid coplanar Z-fighting with wall/dado)
    for idx_c, (px, py) in enumerate(((-4.35, 0.24), (4.45, 0.24), (-4.35, 8.55), (4.45, 8.55))):
        parts.append(_p(f"LodgeCornerPost_{idx_c}", mp.bm_box((px, py, 2.50), (0.50, 0.50, 4.82)), oak, col, 0.02))

    # 3. South Exterior Wall Features: Front-Left Window + Flush Solstice Calendar Frame (X in [+1.35,+3.05], Z in [+1.98,+3.02])
    mp.add_mullioned_window(parts, "SouthWin_L", (-3.25, -0.02, 3.22), 1.38, 1.18, 0.14, "-Y", oak, iron, ember, col)
    # Carved Oak Calendar Noticeboard Surround framing BP_ChristmasCalendar (inner clear X=[1.41,2.99], Z=[2.04,2.96], wall face Y=+0.04)
    parts.append(_p("CalFrameL", mp.bm_box((1.35, 0.02, 2.50), (0.10, 0.08, 1.00)), oak, col, 0.01))
    parts.append(_p("CalFrameR", mp.bm_box((3.05, 0.02, 2.50), (0.10, 0.08, 1.00)), oak, col, 0.01))
    parts.append(_p("CalFrameTop", mp.bm_box((2.20, 0.01, 3.03), (1.88, 0.10, 0.12)), oak, col, 0.012))
    parts.append(_p("CalFrameBot", mp.bm_box((2.20, 0.01, 1.97), (1.84, 0.10, 0.12)), oak, col, 0.012))
    for px_c in (1.35, 3.05):
        parts.append(_p(f"CalPin_{px_c:.2f}", mp.bm_box((px_c, -0.03, 3.03), (0.08, 0.06, 0.08)), iron, col, 0.0))

    # Sheltering Front Porch Awning framing Terminal & Solstice Calendar cleanly without blocking SouthWin_L
    parts.append(_p("PorchAwningSlope", mp.bm_box((1.00, -0.82, 3.56), (5.30, 1.88, 0.14), (20.0, 0.0, 0.0)), planks, col, 0.015))
    for px_p in (-1.45, 3.45):
        parts.append(_p(f"PorchPost_{px_p:.1f}", mp.bm_box((px_p, -1.66, 2.02), (0.26, 0.26, 2.70)), oak, col, 0.015))
        parts.append(_p(f"PorchPostBase_{px_p:.1f}", mp.bm_box((px_p, -1.66, 0.78), (0.34, 0.34, 0.20)), stone, col, 0.012))

    # North Rear Windows flanking Wardrobe Alcove + East & West Side Windows
    for wx in (-2.65, 2.65):
        mp.add_mullioned_window(parts, f"NorthWin_{wx:.1f}", (wx, 8.80, 3.22), 1.32, 1.16, 0.14, "+Y", oak, iron, ember, col)
    for wy in (2.25, 6.75):
        mp.add_mullioned_window(parts, f"EastWin_{wy:.1f}", (4.70, wy, 3.18), 1.24, 1.14, 0.14, "+X", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "WestWin_S", (-4.60, 2.10, 3.18), 1.24, 1.14, 0.14, "-X", oak, iron, ember, col)

    # 4. Grand West (-X) Portal Archway (Y in [+4.05,+5.95], Z in [1.30,+3.85]) + Swung-Open Oak Door Leaves
    for sy_j in (3.97, 6.03):
        parts.append(_p(f"WestPortalJamb_{sy_j:.2f}", mp.bm_box((-4.35, sy_j, 2.58), (0.56, 0.28, 2.56)), stone, col, 0.02))
    parts.append(_p("WestPortalLintel", mp.bm_box((-4.35, 5.00, 3.92), (0.60, 2.38, 0.30)), oak, col, 0.02))
    parts.append(_p("WestPortalHood", mp.bm_box((-4.95, 5.00, 4.18), (1.05, 2.60, 0.14), (0.0, -22.0, 0.0)), planks, col, 0.012))
    parts.append(_p("WestPortalLanternArm", mp.bm_box((-4.72, 5.00, 3.92), (0.48, 0.10, 0.10)), iron, col, 0.006))
    parts.append(_p("WestPortalLantern", mp.bm_box((-4.92, 5.00, 3.64), (0.22, 0.22, 0.30)), ember, col, 0.008))
    for sy_leaf, dy in ((-1.0, 3.55), (1.0, 6.45)):
        parts.append(_p(f"OpenDoorLeaf_{sy_leaf:.0f}", mp.bm_box((-4.04, dy, 2.48), (0.10, 0.92, 2.32)), oak, col, 0.01))
        for bz in (1.72, 3.22):
            parts.append(_p(f"OpenDoorStrap_{sy_leaf:.0f}_{bz:.1f}", mp.bm_box((-4.00, dy, bz), (0.12, 0.88, 0.08)), iron, col, 0.0))

    # 5. Grand Pitched Plank Roof, Gables & Exposed Interior Ceiling Tie-Beams (Z = 4.75..8.65m)
    for sx, ang in ((-1.0, -38.0), (1.0, 38.0)):
        parts.append(_p(f"LodgeRoofSlope_{sx}", mp.bm_box((0.05 + sx * 2.56, 4.395, 6.68), (6.20, 9.45, 0.20), (0.0, ang, 0.0)), planks, col, 0.025))
    mp.add_gable_roof_details(parts, "LodgeRoof", (0.05, 4.395), EAVE_Z, RIDGE_Z, 9.90, 9.45, "Y", oak, iron, col, n_rafters=5, beam_t=0.22)
    for sy in (-1.0, 1.0):
        py = 4.395 + sy * 4.18
        parts.append(_p(f"GableBaseBox_{sy}", mp.bm_frustum(4.80, 8.55, 4.45, 0.16, 0.22, 0.14, cx=0.05, cy=py), planks, col, 0.02))
        parts.append(_p(f"GableKingPost_{sy}", mp.bm_box((0.05, py + sy * 0.04, 6.65), (0.30, 0.24, 3.70)), oak, col, 0.015))
    for ty in (2.40, 4.55, 6.70):
        parts.append(_p(f"HallTieBeam_{ty:.1f}", mp.bm_box((0.05, ty, 4.65), (8.40, 0.26, 0.28)), oak, col, 0.015))
        for sx in (-1.0, 1.0):
            wx = 0.05 + sx * 4.10
            parts.append(_p(f"HallTieKnee_{ty:.1f}_{sx}", mp.bm_beam((wx, ty, 3.85), (wx - sx * 0.85, ty, 4.65), 0.16, 0.16), oak, col, 0.01))

    # 6. Tall Castle-Brick Hearth Chimney on Exterior East Wall (X=+5.05m, Y=+4.55m, strictly outside room inner wall X=+4.25m)
    parts.append(_p("KeepChimneyBase", mp.bm_frustum(0.0, 4.90, 0.62, 1.05, 0.44, 0.80, cx=5.05, cy=4.55), stone, col, 0.03))
    parts.append(_p("KeepChimneyBrick", mp.bm_box((5.05, 4.55, 6.85), (0.96, 1.42, 3.95)), brick, col, 0.025))
    parts.append(_p("KeepChimneyCap", mp.bm_frustum(8.78, 9.02, 0.60, 0.88, 0.54, 0.78, cx=5.05, cy=4.55), stone, col, 0.02))

    # 7. Exterior Lodge Roof Ladder Aligned to HubLadderComponent (-4.592, +7.907, 4.625)
    lx, ly = -4.59, 7.91
    for sy in (-1.0, 1.0):
        parts.append(_p(f"KeepLadderRail_{sy}", mp.bm_box((lx, ly + sy * 0.30, 3.235), (0.10, 0.10, 3.83)), oak, col, 0.008))
    for r in range(10):
        parts.append(_p(f"KeepLadderRung_{r}", mp.bm_cylinder((lx, ly, 1.60 + r * 0.37), 0.036, 0.62, 8, "Y"), oak, col, 0.0))


def _add_interior_furnishings(parts: list[bpy.types.Object], mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Furnish the walkable Great Hall cleanly around all 4 PlayerStarts, Wardrobe Locker, MiniGame & Potty."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    stone = mats["M_FF_RoughStone"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]

    # 1. North Heraldic Customization Wardrobe Alcove framing Build_Locker_MK1 at (+0.385, +7.816, 1.759)
    parts.append(_p("WardrobeDais", mp.bm_box((0.385, 8.00, 1.34), (1.88, 0.70, 0.08)), oak, col, 0.01))
    parts.append(_p("WardrobeCanopy", mp.bm_box((0.385, 8.10, 3.55), (2.10, 0.50, 0.22)), oak, col, 0.015))
    for sx_w in (-0.52, +1.29):
        parts.append(_p(f"WardrobePilaster_{sx_w:.2f}", mp.bm_box((sx_w, 8.13, 2.42), (0.22, 0.42, 2.24)), oak, col, 0.012))
        parts.append(_p(f"WardrobeBracket_{sx_w:.2f}", mp.bm_box((sx_w, 7.90, 2.75), (0.10, 0.14, 0.10)), iron, col, 0.0))
        parts.append(_p(f"WardrobeSconce_{sx_w:.2f}", mp.bm_box((sx_w, 7.86, 2.90), (0.14, 0.14, 0.22)), ember, col, 0.0))

    # 2. Interior Hearth Fireplace on East Wall (flush X in [+4.10,+4.25], leaving >0.52m clearance from PlayerStart0 X=3.58)
    parts.append(_p("HearthFireback", mp.bm_box((4.22, 4.55, 2.02), (0.06, 1.14, 1.38)), mats["M_FF_CastleBrick"], col, 0.01))
    for sy_f in (3.85, 5.25):
        parts.append(_p(f"HearthJamb_{sy_f:.2f}", mp.bm_box((4.16, sy_f, 2.02), (0.18, 0.26, 1.44)), stone, col, 0.015))
    parts.append(_p("HearthMantel", mp.bm_box((4.12, 4.55, 2.82), (0.28, 1.74, 0.18)), oak, col, 0.015))
    parts.append(_p("HearthStoneApron", mp.bm_box((4.12, 4.55, 1.33), (0.28, 1.66, 0.06)), stone, col, 0.01))
    parts.append(_p("HearthEmbers", mp.bm_box((4.16, 4.55, 1.46), (0.10, 0.90, 0.18)), ember, col, 0.01))
    for k in range(3):
        parts.append(_p(f"HearthAndiron_{k}", mp.bm_box((4.12, 4.18 + k * 0.37, 1.50), (0.06, 0.06, 0.24)), iron, col, 0.0))

    # 3. West-South Artisan Study Desk supporting MiniGameLocation (-3.335, +2.181, 2.400)
    parts.append(_p("StudyDeskTop", mp.bm_box((-3.60, 2.15, 2.06), (1.04, 1.42, 0.08)), oak, col, 0.01))
    for lx_d in (-4.04, -3.16):
        for ly_d in (1.52, 2.78):
            parts.append(_p(f"StudyDeskLeg_{lx_d:.2f}_{ly_d:.2f}", mp.bm_box((lx_d, ly_d, 1.66), (0.10, 0.10, 0.72)), oak, col, 0.008))

    # 4. West-North Guild Timber Bunk (X in [-4.05,-1.75], Y in [+7.25,+8.25], well north of archway Y<=5.95)
    parts.append(_p("BunkFrame", mp.bm_box((-2.90, 7.75, 1.66), (2.26, 0.96, 0.14)), oak, col, 0.01))
    parts.append(_p("BunkBedding", mp.bm_box((-2.90, 7.75, 1.80), (2.14, 0.84, 0.14)), planks, col, 0.01))
    for lx_b in (-3.96, -1.84):
        for ly_b in (7.32, 8.18):
            parts.append(_p(f"BunkPost_{lx_b:.2f}_{ly_b:.2f}", mp.bm_box((lx_b, ly_b, 1.65), (0.12, 0.12, 0.70)), oak, col, 0.008))

    # 5. SE Corner Open-Entry Privy Half-Screen framing Potty (+3.800, +1.000, 1.700), clear of PlayerStart0 (Y=3.93)
    parts.append(_p("PrivyScreenPost", mp.bm_box((3.10, 2.05, 2.25), (0.14, 0.14, 1.90)), oak, col, 0.01))
    parts.append(_p("PrivyScreenPanel", mp.bm_box((3.68, 2.05, 1.95), (1.12, 0.10, 1.30)), planks, col, 0.01))
    parts.append(_p("PrivyScreenCap", mp.bm_box((3.68, 2.05, 2.63), (1.18, 0.14, 0.08)), oak, col, 0.008))


def _add_courtyard_brazier_and_palisade(parts: list[bpy.types.Object], mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    stone = mats["M_FF_RoughStone"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    bx, by = 0.0, -10.35
    parts.append(_p("BrazierAltarTier1", mp.bm_frustum(0.38, 0.76, 2.25, 2.25, 1.95, 1.95, cx=bx, cy=by), stone, col, 0.03))
    parts.append(_p("BrazierAltarTier2", mp.bm_frustum(0.76, 1.28, 1.65, 1.65, 1.38, 1.38, cx=bx, cy=by), brick, col, 0.025))
    parts.append(_p("BrazierBowlBase", mp.bm_cylinder((bx, by, 1.62), 1.05, 0.72, 24, "Z", radius2=1.42), iron, col, 0.02))
    parts.append(_p("BrazierBowlRim", mp.bm_tube_ring((bx, by, 1.98), 1.48, 1.24, 0.16, 24, "Z"), iron, col, 0.01))
    parts.append(_p("BrazierEmberCore", mp.bm_cylinder((bx, by, 2.02), 1.22, 0.38, 24, "Z", radius2=0.55), ember, col, 0.02))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        px = bx + 1.38 * math.cos(th)
        py = by + 1.38 * math.sin(th)
        parts.append(_p(f"BrazierCageFin_{k}", mp.bm_box((px, py, 2.48), (0.14, 0.24, 1.08), (0.0, 0.0, math.degrees(th))), iron, col, 0.01))

    for sx in (-1.0, 1.0):
        px = -0.30 + sx * 5.20
        for py in (-12.35, -7.85, -3.15):
            parts.append(_p(f"CourtLanternPost_{sx}_{py:.1f}", mp.bm_box((px, py, 2.15), (0.34, 0.34, 3.60)), oak, col, 0.02))
            parts.append(_p(f"CourtPostBase_{sx}_{py:.1f}", mp.bm_frustum(0.38, 0.75, 0.30, 0.30, 0.24, 0.24, cx=px, cy=py), stone, col, 0.015))
            if py != -7.85:
                arm_x = px - sx * 0.46
                parts.append(_p(f"CourtArm_{sx}_{py:.1f}", mp.bm_box((px - sx * 0.25, py, 3.72), (0.68, 0.14, 0.14)), oak, col, 0.01))
                parts.append(_p(f"CourtLantern_{sx}_{py:.1f}", mp.bm_box((arm_x, py, 3.26), (0.24, 0.24, 0.32)), ember, col, 0.01))
                parts.append(_p(f"CourtLanternCap_{sx}_{py:.1f}", mp.bm_frustum(3.42, 3.55, 0.20, 0.20, 0.06, 0.06, cx=arm_x, cy=py), copper, col, 0.0))

        parts.append(_p(f"FrontPalisadeRail_{sx}", mp.bm_box((-0.30 + sx * 3.10, -12.45, 0.92), (4.20, 0.22, 1.05)), planks, col, 0.02))
        parts.append(_p(f"FrontPalisadeCap_{sx}", mp.bm_box((-0.30 + sx * 3.10, -12.45, 1.48), (4.26, 0.28, 0.12)), oak, col, 0.015))
        parts.append(_p(f"SidePalisadeRail_{sx}", mp.bm_box((px, -10.10, 0.92), (0.22, 4.40, 1.05)), planks, col, 0.02))
        parts.append(_p(f"SidePalisadeCap_{sx}", mp.bm_box((px, -10.10, 1.48), (0.28, 4.46, 0.12)), oak, col, 0.015))


def build_the_keep_hub() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(REF_GLB, ref_col)

    mats = mp.ensure_t0_materials()
    parts: list[bpy.types.Object] = []

    _add_decks_and_stairs(parts, mats, export_col)
    _add_great_hall_shell(parts, mats, export_col)
    _add_interior_furnishings(parts, mats, export_col)
    _add_courtyard_brazier_and_palisade(parts, mats, export_col)

    # Open-interior UCX collision hulls (single-token suffix after UCX_SM_FF_TheKeep_HUB_)
    ucx_boxes = [
        ("UCX_SM_FF_TheKeep_HUB_CourtDeck", (-0.30, -7.65, 0.19), (11.30, 10.10, 0.38)),
        ("UCX_SM_FF_TheKeep_HUB_PorchDeck", (-0.35, -1.225, 0.34), (11.20, 2.53, 0.68)),
        ("UCX_SM_FF_TheKeep_HUB_PorchWest", (-6.75, -1.37, 0.34), (1.60, 2.24, 0.68)),
        ("UCX_SM_FF_TheKeep_HUB_GenDeck", (-0.20, 10.82, 0.44), (10.20, 4.10, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_WestGenApron", (-6.18, 9.55, 0.44), (2.56, 1.46, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_WestDeck", (-6.05, 5.00, 0.65), (3.20, 7.70, 1.30)),
        ("UCX_SM_FF_TheKeep_HUB_WestStep1", (-6.02, -0.07, 0.42), (2.86, 0.36, 0.84)),
        ("UCX_SM_FF_TheKeep_HUB_WestStep2", (-6.02, +0.28, 0.50), (2.86, 0.36, 1.00)),
        ("UCX_SM_FF_TheKeep_HUB_WestStep3", (-6.02, +0.63, 0.575), (2.86, 0.36, 1.15)),
        ("UCX_SM_FF_TheKeep_HUB_WestStep4", (-6.02, +0.98, 0.65), (2.86, 0.36, 1.30)),
        ("UCX_SM_FF_TheKeep_HUB_WestNorthStep", (-6.18, +9.05, 0.545), (2.56, 0.44, 1.09)),
        ("UCX_SM_FF_TheKeep_HUB_WestRail", (-7.52, 5.00, 1.78), (0.22, 7.50, 0.96)),
        # Walkable Hollow Keep Shell
        ("UCX_SM_FF_TheKeep_HUB_LodgeFloor", (0.05, 4.395, 0.65), (9.20, 8.71, 1.30)),
        ("UCX_SM_FF_TheKeep_HUB_WallSouth", (0.05, 0.24, 3.05), (9.20, 0.40, 3.50)),
        ("UCX_SM_FF_TheKeep_HUB_WallNorth", (0.05, 8.55, 3.05), (9.20, 0.40, 3.50)),
        ("UCX_SM_FF_TheKeep_HUB_WallEast", (4.45, 4.395, 3.05), (0.40, 8.71, 3.50)),
        ("UCX_SM_FF_TheKeep_HUB_WallWestS", (-4.35, 2.045, 3.05), (0.40, 4.01, 3.50)),
        ("UCX_SM_FF_TheKeep_HUB_WallWestN", (-4.35, 7.35, 3.05), (0.40, 2.80, 3.50)),
        ("UCX_SM_FF_TheKeep_HUB_WallWestTop", (-4.35, 5.00, 4.32), (0.40, 1.94, 0.96)),
        ("UCX_SM_FF_TheKeep_HUB_Roof", (0.225, 4.395, 6.65), (9.25, 8.80, 3.90)),
        # Interior furniture low/corner hulls (far clear of all 4 PlayerStarts & doorway)
        ("UCX_SM_FF_TheKeep_HUB_StudyDesk", (-3.60, 2.15, 1.70), (1.04, 1.42, 0.80)),
        ("UCX_SM_FF_TheKeep_HUB_BunkBed", (-2.90, 7.75, 1.62), (2.26, 0.96, 0.64)),
        ("UCX_SM_FF_TheKeep_HUB_PrivyScreen", (3.66, 2.05, 2.25), (1.20, 0.16, 1.90)),
        # Exterior features & palisade
        ("UCX_SM_FF_TheKeep_HUB_Chimney", (5.05, 4.55, 4.50), (1.28, 1.85, 9.00)),
        ("UCX_SM_FF_TheKeep_HUB_Brazier", (0.0, -10.35, 1.65), (4.10, 4.10, 2.60)),
        ("UCX_SM_FF_TheKeep_HUB_FrontPalisadeL", (-3.40, -12.45, 0.96), (4.26, 0.30, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_FrontPalisadeR", (2.80, -12.45, 0.96), (4.26, 0.30, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_SidePalisadeL", (-5.50, -10.10, 0.96), (0.36, 4.90, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_SidePalisadeR", (4.90, -10.10, 0.96), (0.36, 4.90, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_RearPostL", (-5.50, -3.15, 2.15), (0.36, 0.36, 3.60)),
        ("UCX_SM_FF_TheKeep_HUB_RearPostR", (4.90, -3.15, 2.15), (0.36, 0.36, 3.60)),
        ("UCX_SM_FF_TheKeep_HUB_PorchPostL", (-1.45, -1.66, 2.02), (0.30, 0.30, 2.70)),
        ("UCX_SM_FF_TheKeep_HUB_PorchPostR", (3.45, -1.66, 2.02), (0.30, 0.30, 2.70)),
        ("UCX_SM_FF_TheKeep_HUB_GenRearWall", (-0.20, 12.74, 1.32), (10.20, 0.36, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_GenSideWallL", (-5.15, 11.30, 1.32), (0.36, 2.90, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_GenSideWallR", (4.75, 10.85, 1.32), (0.36, 3.90, 0.88)),
    ]
    _validate_clearances(ucx_boxes)

    lights = [
        ("Studio_Key_Light", Vector((-21.0, -24.0, 24.0)), 18000.0, 14.0),
        ("Studio_Fill_Light", Vector((20.0, -18.0, 15.0)), 7500.0, 16.0),
        ("Studio_Rim_Light", Vector((16.0, 24.0, 22.0)), 9500.0, 14.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TheKeep_HUB",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((-20.5, -24.5, 16.5)),
        target=Vector((-0.2, 0.0, 3.4)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=38.0,
        texels_per_meter=0.32,
        sockets=[
            ("foot_01", (5.382, 1.396, 1.00)),
            ("foot_02", (5.382, 8.774, 1.00)),
            ("foot_03", (5.382, -10.085, 1.00)),
            ("foot_04", (-5.963, -10.085, 1.00)),
            ("foot_05", (-7.711, 1.396, 1.00)),
            ("foot_06", (-7.709, 8.774, 1.00)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_the_keep_hub())
