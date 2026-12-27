#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 1 Wooden Lookout Tower (SM_FF_WoodenLookoutTower),
replacing vanilla Lookout Tower (Build_LookoutTower_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy rot=(0,+90,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Actor (ax, ay, az) -> Blender (+ay/100, +ax/100, +az/100)
  - Foot_01: UE Local (-160.0, +375.0, +80.0) -> Blender (-1.60, -3.75, +0.80)
  - Foot_02: UE Local (+160.0, +375.0, +80.0) -> Blender (+1.60, -3.75, +0.80)
  - Foot_03: UE Local (-160.0, -375.0, +80.0) -> Blender (-1.60, +3.75, +0.80)
  - Foot_04: UE Local (+160.0, -375.0, +80.0) -> Blender (+1.60, +3.75, +0.80)
  - Ladder:  Actor (0.0, -101.7, 1034.6) -> Blender (-1.017, 0.0, 10.346), box bx in [-1.313, -0.721], climbing Z=0..19.62m
  - Solid Central Core Column: bx in [-0.72, +0.72], by in [-0.78, +0.78], Z=0..19.44m
  - Open Cantilevered Deck (Z=19.62m): X,Y in [-2.90, +2.90] with hatch X in [-1.92, -0.72], Y in [-0.88, +0.88]
  - High Center-Supported Canopy: 4 inboard posts at (+-0.58, +-0.64), canopy eaves Z=22.84m, finial Z=24.16m
  - Vanilla bounds (Blender): X [-4.10,+4.09], Y [-4.07,+4.07], Z [0.02,+23.95] m

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_wooden_lookout_tower.py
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
    / "LookoutTower"
    / "Mesh"
    / "SM_LookOutTower_01.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_WoodenLookoutTower.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_WoodenLookoutTower.fbx"
ICON_256 = ICON_DIR / "T_Icon_WoodenLookoutTower_256.png"
ICON_512 = ICON_DIR / "T_Icon_WoodenLookoutTower_512.png"


def build_wooden_lookout_tower() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(REF_GLB, ref_col)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats.get("M_FF_Brass") or mat_copper
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Outer Stone Buttress Shoes matching Foot_01..04 + Main Tapered Timber Masts
    foot_coords = ((-1.60, -3.75), (1.60, -3.75), (-1.60, 3.75), (1.60, 3.75))
    for idx, (fx, fy) in enumerate(foot_coords):
        parts.append(mp.create_part(f"StoneFoot_{idx}", mp.bm_frustum(0.0, 0.96, 0.56, 0.56, 0.42, 0.42, cx=fx, cy=fy), mat_stone, export_col, 0.025, bevel_segments=1))
        # Slanted timber buttress strut tying outer stone foot into tower mast
        mx = math.copysign(2.12, fx)
        my = math.copysign(2.12, fy)
        parts.append(mp.create_part(f"ButtressStrut_{idx}", mp.bm_beam((fx, fy, 0.85), (mx, my, 4.10), 0.30, 0.30), mat_oak, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"ButtressTie_{idx}", mp.bm_beam((fx, fy, 0.42), (mx, my, 0.42), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))

    # 4 Main Tower Corner Columns tapering from +-2.20m at base to +-1.75m at Z = 19.16m
    tiers_z = [0.0, 3.83, 7.66, 11.49, 15.32, 19.16]

    def _corner_xy(z: float, sx: float, sy: float) -> tuple[float, float]:
        t = max(0.0, min(1.0, z / 19.16))
        r = 2.20 - 0.45 * t
        return (sx * r, sy * r)

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_bot = _corner_xy(0.0, sx, sy)
            parts.append(mp.create_part(f"CornerStoneBase_{sx}_{sy}", mp.bm_frustum(0.0, 1.15, 0.58, 0.58, 0.44, 0.44, cx=p_bot[0], cy=p_bot[1]), mat_stone, export_col, 0.025, bevel_segments=1))
            p_top = _corner_xy(19.16, sx, sy)
            parts.append(mp.create_part(f"MastCol_{sx}_{sy}", mp.bm_beam((p_bot[0], p_bot[1], 1.00), (p_top[0], p_top[1], 19.44), 0.36, 0.36), mat_oak, export_col, 0.02, bevel_segments=1))

    # Solid Central Stone-and-Timber Core Column (bx in [-0.72, +0.72], by in [-0.78, +0.78], Z = 0..19.44m)
    # Provides exact ladder backstop collision at bx = -0.72m inside BP_LadderComponent ([-1.313, -0.721])
    parts.append(mp.create_part("CoreStoneBase", mp.bm_box((0.0, 0.0, 0.72), (1.44, 1.56, 1.44)), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("CoreTimberShaft", mp.bm_box((0.0, 0.0, 10.42), (1.36, 1.48, 18.04)), mat_planks, export_col, 0.02, bevel_segments=1))
    for csx in (-1.0, 1.0):
        for csy in (-1.0, 1.0):
            parts.append(mp.create_part(f"CoreCornerPost_{csx}_{csy}", mp.bm_box((csx * 0.64, csy * 0.70, 10.42), (0.20, 0.20, 18.04)), mat_oak, export_col, 0.015, bevel_segments=1))
    for cz in (3.6, 7.2, 10.8, 14.4, 18.0):
        parts.append(mp.create_part(f"CoreIronBand_{cz:.1f}", mp.bm_box((0.0, 0.0, cz), (1.46, 1.58, 0.16)), mat_iron, export_col, 0.0))

    # Horizontal Girts & X-Bracing across all 5 vertical bays (keep -X bay clear of central ladder shaft & entry!)
    for ti in range(len(tiers_z) - 1):
        z0, z1 = tiers_z[ti], tiers_z[ti + 1]
        for axis_pair in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            c0 = _corner_xy(z1, axis_pair[0][0], axis_pair[0][1])
            c1 = _corner_xy(z1, axis_pair[1][0], axis_pair[1][1])
            is_top_west_girt = (ti == len(tiers_z) - 2) and (axis_pair == ((-1, 1), (-1, -1)))
            if is_top_west_girt:
                # Split the top -X girt around the ladder hatch corridor (Y in [-0.98, +0.98])
                parts.append(mp.create_part(f"Girt_{ti}_WestS", mp.bm_beam((-1.75, -1.75, z1), (-1.75, -0.98, z1), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))
                parts.append(mp.create_part(f"Girt_{ti}_WestN", mp.bm_beam((-1.75, 0.98, z1), (-1.75, 1.75, z1), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))
            else:
                parts.append(mp.create_part(f"Girt_{ti}_{axis_pair[0]}", mp.bm_beam((c0[0], c0[1], z1), (c1[0], c1[1], z1), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))
            # Iron corner strap collars at each tier node (strictly <= Z=19.24m on top bay)
            parts.append(mp.create_part(f"NodeCollar_{ti}_{axis_pair[0]}", mp.bm_box((c0[0], c0[1], z1), (0.42, 0.42, 0.16)), mat_iron, export_col, 0.0))

        # X-bracing on the 4 faces (on -X face, keep Z=0..3.83 open archway & keep center by in [-1.1,+1.1] clear above!)
        faces = [
            ("South", (-1, -1), (1, -1), False),
            ("North", (-1, 1), (1, 1), False),
            ("East", (1, -1), (1, 1), False),
            ("WestLadderSide", (-1, -1), (-1, 1), True),
        ]
        for fname, a, b, skip_center_x in faces:
            ba0 = _corner_xy(z0, a[0], a[1])
            bb0 = _corner_xy(z0, b[0], b[1])
            ba1 = _corner_xy(z1, a[0], a[1])
            bb1 = _corner_xy(z1, b[0], b[1])
            if skip_center_x:
                # Flanking timber knee braces leaving [-1.1, +1.1] entry & climb corridor completely unobstructed
                parts.append(mp.create_part(f"Brace_{fname}_A_{ti}", mp.bm_beam((ba0[0], ba0[1], z0 + 0.1), (ba1[0], -1.10, z1 - 0.1), 0.15, 0.15), mat_oak, export_col, 0.01, bevel_segments=1))
                parts.append(mp.create_part(f"Brace_{fname}_B_{ti}", mp.bm_beam((bb0[0], bb0[1], z0 + 0.1), (bb1[0], 1.10, z1 - 0.1), 0.15, 0.15), mat_oak, export_col, 0.01, bevel_segments=1))
            else:
                parts.append(mp.create_part(f"Brace_{fname}_A_{ti}", mp.bm_beam((ba0[0], ba0[1], z0 + 0.1), (bb1[0], bb1[1], z1 - 0.1), 0.16, 0.16), mat_oak, export_col, 0.01, bevel_segments=1))
                parts.append(mp.create_part(f"Brace_{fname}_B_{ti}", mp.bm_beam((bb0[0], bb0[1], z0 + 0.1), (ba1[0], ba1[1], z1 - 0.1), 0.16, 0.16), mat_oak, export_col, 0.01, bevel_segments=1))

    # Low stone entry flagstone pad leading cleanly to -X ladder face
    parts.append(mp.create_part("LadderEntryFlagstone", mp.bm_box((-1.65, 0.0, 0.04), (1.60, 1.70, 0.08)), mat_stone, export_col, 0.015))

    # 2. Vertical Wooden Ladder Mounted Flush Against -X Face of Core (bx = -0.75..-0.78m inside BP_LadderComponent [-1.313, -0.721])
    # Rails extend 0.42m above the deck (Z=20.04m) as low exit grab rails without enclosing the platform.
    lx = -0.75
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TowerLadderRail_{sy}", mp.bm_box((lx, sy * 0.34, 10.07), (0.09, 0.10, 19.94)), mat_oak, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"TowerLadderCap_{sy}", mp.bm_box((lx, sy * 0.34, 20.05), (0.11, 0.12, 0.04)), mat_iron, export_col, 0.0))
    # Short wrought-iron brackets tying ladder rails straight into Core (no beams crossing climb corridor!)
    for tz in (3.60, 7.20, 10.80, 14.40, 18.00):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"LadderBracket_{tz:.1f}_{sy}", mp.bm_box((-0.71, sy * 0.34, tz), (0.12, 0.08, 0.12)), mat_iron, export_col, 0.0))
    for r in range(52):
        zr = 0.35 + r * 0.38
        if zr <= 19.90:
            parts.append(mp.create_part(f"TowerLadderRung_{r}", mp.bm_cylinder((-0.78, 0.0, zr), 0.036, 0.68, 8, "Y"), mat_oak, export_col, 0.0, smooth=True))

    # 3. Open Cantilevered Observation Platform at Z = 19.62m (5.80 x 5.80m, Hatch X in [-1.92,-0.72], Y in [-0.88,+0.88])
    # Under-deck perimeter rim joists, inner framing joists, iron corner straps & 8 diagonal cantilever corbels (all strictly <= Z = 19.45m)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"DeckEdgeJoistY_{sy}", mp.bm_box((0.0, sy * 2.80, 19.32), (5.80, 0.22, 0.26)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"DeckInnerJoistY_{sy}", mp.bm_box((0.0, sy * 1.75, 19.32), (5.38, 0.20, 0.24)), mat_oak, export_col, 0.012, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"DeckEdgeJoistX_{sx}", mp.bm_box((sx * 2.80, 0.0, 19.32), (0.22, 5.38, 0.26)), mat_oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("DeckInnerJoistX_E", mp.bm_box((1.75, 0.0, 19.32), (0.20, 3.30, 0.24)), mat_oak, export_col, 0.012, bevel_segments=1))

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"DeckCornerStrap_{sx}_{sy}", mp.bm_box((sx * 2.86, sy * 2.86, 19.34), (0.26, 0.26, 0.22)), mat_iron, export_col, 0.0))
            p_mast = _corner_xy(16.90, sx, sy)
            parts.append(mp.create_part(f"DeckCorbelX_{sx}_{sy}", mp.bm_beam((p_mast[0], p_mast[1], 16.90), (sx * 2.72, sy * 1.75, 19.26), 0.20, 0.20), mat_oak, export_col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"DeckCorbelY_{sx}_{sy}", mp.bm_beam((p_mast[0], p_mast[1], 16.90), (sx * 1.75, sy * 2.72, 19.26), 0.20, 0.20), mat_oak, export_col, 0.012, bevel_segments=1))

    # Four walkable plank slabs around hatch opening (top surface exact Z = 19.62m, zero perimeter walls or railings)
    deck_slabs = [
        ("DeckSlab_Right", (1.09, 0.0, 19.54), (3.62, 5.80, 0.16)),
        ("DeckSlab_Left", (-2.41, 0.0, 19.54), (0.98, 5.80, 0.16)),
        ("DeckSlab_North", (-1.32, 1.89, 19.54), (1.20, 2.02, 0.16)),
        ("DeckSlab_South", (-1.32, -1.89, 19.54), (1.20, 2.02, 0.16)),
    ]
    for dname, dloc, dsize in deck_slabs:
        parts.append(mp.create_part(dname, mp.bm_box(dloc, dsize), mat_planks, export_col, 0.012, bevel_segments=1))

    # 4. High Center-Supported Medieval Canopy (Z = 22.84..24.16m, 3.22m headroom, clear open perimeter!)
    # 4 slender inboard canopy posts clustered over the core at (+-0.58, +-0.64), clear of hatch X=-0.72m
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 0.58, sy * 0.64
            parts.append(mp.create_part(f"CanopyPost_{sx}_{sy}", mp.bm_box((px, py, 21.21), (0.22, 0.22, 3.30)), mat_oak, export_col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"CanopyPostShoe_{sx}_{sy}", mp.bm_box((px, py, 19.65), (0.28, 0.28, 0.10)), mat_iron, export_col, 0.0))
            parts.append(mp.create_part(f"CanopyPostCollar_{sx}_{sy}", mp.bm_box((px, py, 21.92), (0.26, 0.26, 0.14)), mat_iron, export_col, 0.0))
            # Overhead diagonal canopy struts (Z = 21.92..22.82m, well above player eye level)
            parts.append(mp.create_part(f"CanopyStrutCorner_{sx}_{sy}", mp.bm_beam((px, py, 21.92), (sx * 1.96, sy * 1.96, 22.82), 0.15, 0.15), mat_oak, export_col, 0.01, bevel_segments=1))
            parts.append(mp.create_part(f"CanopyStrutEave_{sx}_{sy}", mp.bm_beam((px, py, 21.96), (px, sy * 1.96, 22.82), 0.15, 0.15), mat_oak, export_col, 0.01, bevel_segments=1))

    # High Canopy Eave Ring, Open Gable Trusses, Underside Rafters & Pitched Plank Roof (Z = 22.84..23.91m)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"RoofEaveY_{sy}", mp.bm_box((0.0, sy * 2.02, 22.84), (4.40, 0.20, 0.20)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"CanopyHeaderY_{sy}", mp.bm_box((0.0, sy * 0.64, 22.84), (1.36, 0.16, 0.16)), mat_oak, export_col, 0.01, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"RoofEaveX_{sx}", mp.bm_box((sx * 2.02, 0.0, 22.84), (0.20, 3.84, 0.20)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"CanopyHeaderX_{sx}", mp.bm_box((sx * 0.58, 0.0, 22.84), (0.16, 1.12, 0.16)), mat_oak, export_col, 0.01, bevel_segments=1))
        # Open timber gable king-post + collar beam (NO solid gable wall fill)
        parts.append(mp.create_part(f"GableKingPost_{sx}", mp.bm_box((sx * 2.02, 0.0, 23.31), (0.16, 0.16, 0.78)), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"GableCollar_{sx}", mp.bm_box((sx * 2.02, 0.0, 23.22), (0.14, 1.90, 0.14)), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"WatchRoof_PeakClamp_{sx}", mp.bm_box((sx * 2.36, 0.0, 23.80), (0.18, 0.22, 0.24)), mat_iron, export_col, 0.0))

    # Pitched plank roof slopes (ang = +-24 deg; z_bot(0)=23.746, z_bot(+-2.02)=22.847) + proud ridge cap beam
    for sy, ang in ((-1.0, 24.0), (1.0, -24.0)):
        parts.append(mp.create_part(f"WatchRoofSlope_{sy}", mp.bm_box((0.0, sy * 1.15, 23.30), (4.80, 2.55, 0.12), (ang, 0.0, 0.0)), mat_planks, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("WatchRoof_Ridge", mp.bm_box((0.0, 0.0, 23.80), (4.88, 0.18, 0.22)), mat_oak, export_col, 0.012, bevel_segments=1))

    # Exposed underside rafters tucked cleanly below roof slope underside (z_top <= 22.84 at eave, <= 23.74 at ridge)
    for idx, rx in enumerate((-2.02, -1.01, 0.0, 1.01, 2.02)):
        for side in (-1.0, 1.0):
            parts.append(mp.create_part(f"WatchRoof_Rafter_{idx}_{side}", mp.bm_beam((rx, side * 2.02, 22.78), (rx, 0.0, 23.68), 0.12, 0.11), mat_oak, export_col, 0.008, bevel_segments=1))

    # Ornate Brass & Copper Finial Spire atop ridge center (Z = 23.91..24.30m)
    parts.append(mp.create_part("RoofFinialBase", mp.bm_tube_ring((0.0, 0.0, 23.95), 0.20, 0.11, 0.09, 16, "Z"), mat_brass, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("RoofFinial", mp.bm_cylinder((0.0, 0.0, 24.13), 0.13, 0.34, 16, "Z", radius2=0.02), mat_copper, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("RoofFinialOrb", mp.bm_cylinder((0.0, 0.0, 24.33), 0.07, 0.11, 14, "Z", radius2=0.03), mat_brass, export_col, 0.006, bevel_segments=1))

    # Elevated Hanging Copper Beacon Lantern under ridge center (Z = 22.37..23.70m, 2.75m above deck)
    parts.append(mp.create_part("WatchLanternRod", mp.bm_cylinder((0.0, 0.0, 23.22), 0.035, 0.96, 12, "Z"), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("WatchLanternCap", mp.bm_frustum(22.70, 22.84, 0.20, 0.20, 0.07, 0.07, cx=0.0, cy=0.0), mat_copper, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("WatchLanternGlow", mp.bm_box((0.0, 0.0, 22.55), (0.22, 0.22, 0.28)), mat_ember, export_col, 0.008, bevel_segments=1))
    for kx in (-1.0, 1.0):
        for ky in (-1.0, 1.0):
            parts.append(mp.create_part(f"WatchLanternCage_{kx}_{ky}", mp.bm_box((kx * 0.115, ky * 0.115, 22.55), (0.025, 0.025, 0.30)), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("WatchLanternBottom", mp.bm_box((0.0, 0.0, 22.39), (0.26, 0.26, 0.04)), mat_iron, export_col, 0.0))

    # Collision hulls: solid central core (backstop at bx=-0.72m!), corner columns, 4 open deck slabs around hatch,
    # 4 foot plinths, 4 inboard canopy posts, and high canopy roof (ZERO perimeter railing collision boxes!).
    ucx_boxes = [
        ("UCX_SM_FF_WoodenLookoutTower_Core", (0.0, 0.0, 9.73), (1.44, 1.56, 19.46)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckR", (1.09, 0.0, 19.54), (3.62, 5.80, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckL", (-2.41, 0.0, 19.54), (0.98, 5.80, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckN", (-1.32, 1.89, 19.54), (1.20, 2.02, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckS", (-1.32, -1.89, 19.54), (1.20, 2.02, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_Col0", (-2.0, -2.0, 9.72), (0.48, 0.48, 19.44)),
        ("UCX_SM_FF_WoodenLookoutTower_Col1", (2.0, -2.0, 9.72), (0.48, 0.48, 19.44)),
        ("UCX_SM_FF_WoodenLookoutTower_Col2", (-2.0, 2.0, 9.72), (0.48, 0.48, 19.44)),
        ("UCX_SM_FF_WoodenLookoutTower_Col3", (2.0, 2.0, 9.72), (0.48, 0.48, 19.44)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot0", (-1.60, -3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot1", (+1.60, -3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot2", (-1.60, +3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot3", (+1.60, +3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Post0", (-0.58, -0.64, 21.24), (0.24, 0.24, 3.24)),
        ("UCX_SM_FF_WoodenLookoutTower_Post1", (0.58, -0.64, 21.24), (0.24, 0.24, 3.24)),
        ("UCX_SM_FF_WoodenLookoutTower_Post2", (-0.58, 0.64, 21.24), (0.24, 0.24, 3.24)),
        ("UCX_SM_FF_WoodenLookoutTower_Post3", (0.58, 0.64, 21.24), (0.24, 0.24, 3.24)),
        ("UCX_SM_FF_WoodenLookoutTower_Roof", (0.0, 0.0, 23.34), (4.80, 4.70, 1.00)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-22.0, -24.0, 28.0)), 18000.0, 14.0),
        ("Studio_Fill_Light", Vector((22.0, -18.0, 16.0)), 7500.0, 16.0),
        ("Studio_Rim_Light", Vector((16.0, 22.0, 24.0)), 9500.0, 14.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WoodenLookoutTower",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-22.5, -24.5, 17.5)),
        target=Vector((0.0, 0.0, 11.8)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=38.0,
        texels_per_meter=0.35,
        sockets=[
            ("Foot_01", (-1.60, -3.75, 0.80)),
            ("Foot_02", (1.60, -3.75, 0.80)),
            ("Foot_03", (-1.60, 3.75, 0.80)),
            ("Foot_04", (1.60, 3.75, 0.80)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_wooden_lookout_tower())
