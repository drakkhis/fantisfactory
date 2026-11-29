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
  - Solid Central Core Column: bx in [-0.72, +0.72], by in [-0.78, +0.78], Z=0..19.62m
  - Hatch opening in walkable deck (Z=19.62m): X in [-1.92, -0.72], Y in [-0.88, +0.88]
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

    # 4 Main Tower Corner Columns tapering from +-2.20m at base to +-1.75m at Z = 19.60m
    tiers_z = [0.0, 3.92, 7.84, 11.76, 15.68, 19.60]

    def _corner_xy(z: float, sx: float, sy: float) -> tuple[float, float]:
        t = max(0.0, min(1.0, z / 19.60))
        r = 2.20 - 0.45 * t
        return (sx * r, sy * r)

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            p_bot = _corner_xy(0.0, sx, sy)
            parts.append(mp.create_part(f"CornerStoneBase_{sx}_{sy}", mp.bm_frustum(0.0, 1.15, 0.58, 0.58, 0.44, 0.44, cx=p_bot[0], cy=p_bot[1]), mat_stone, export_col, 0.025, bevel_segments=1))
            p_top = _corner_xy(19.60, sx, sy)
            parts.append(mp.create_part(f"MastCol_{sx}_{sy}", mp.bm_beam((p_bot[0], p_bot[1], 1.00), (p_top[0], p_top[1], 19.60), 0.36, 0.36), mat_oak, export_col, 0.02, bevel_segments=1))

    # Solid Central Stone-and-Timber Core Column (bx in [-0.72, +0.72], by in [-0.78, +0.78], Z = 0..19.62m)
    # Provides exact ladder backstop collision at bx = -0.72m inside BP_LadderComponent ([-1.313, -0.721])
    parts.append(mp.create_part("CoreStoneBase", mp.bm_box((0.0, 0.0, 0.72), (1.44, 1.56, 1.44)), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("CoreTimberShaft", mp.bm_box((0.0, 0.0, 10.50), (1.36, 1.48, 18.24)), mat_planks, export_col, 0.02, bevel_segments=1))
    for csx in (-1.0, 1.0):
        for csy in (-1.0, 1.0):
            parts.append(mp.create_part(f"CoreCornerPost_{csx}_{csy}", mp.bm_box((csx * 0.64, csy * 0.70, 10.50), (0.20, 0.20, 18.24)), mat_oak, export_col, 0.015, bevel_segments=1))
    for cz in (3.6, 7.2, 10.8, 14.4, 18.0):
        parts.append(mp.create_part(f"CoreIronBand_{cz:.1f}", mp.bm_box((0.0, 0.0, cz), (1.46, 1.58, 0.16)), mat_iron, export_col, 0.01, bevel_segments=1))

    # Horizontal Girts & X-Bracing across all 5 vertical bays (keep -X bay clear of central ladder shaft & entry!)
    for ti in range(len(tiers_z) - 1):
        z0, z1 = tiers_z[ti], tiers_z[ti + 1]
        # Horizontal tie girts at z1 (skip low front -X girt on tier 0? No, z1=3.92m is well above player head height)
        for axis_pair in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            c0 = _corner_xy(z1, axis_pair[0][0], axis_pair[0][1])
            c1 = _corner_xy(z1, axis_pair[1][0], axis_pair[1][1])
            parts.append(mp.create_part(f"Girt_{ti}_{axis_pair[0]}", mp.bm_beam((c0[0], c0[1], z1), (c1[0], c1[1], z1), 0.24, 0.24), mat_oak, export_col, 0.015, bevel_segments=1))
            # Iron corner strap collars at each tier node
            parts.append(mp.create_part(f"NodeCollar_{ti}_{axis_pair[0]}", mp.bm_box((c0[0], c0[1], z1), (0.42, 0.42, 0.16)), mat_iron, export_col, 0.01, bevel_segments=1))

        # X-bracing on the 4 faces (on -X face, keep Z=0..3.92 open archway & keep center by in [-1.1,+1.1] clear above!)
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
    lx = -0.75
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TowerLadderRail_{sy}", mp.bm_box((lx, sy * 0.34, 10.125), (0.09, 0.10, 20.05)), mat_oak, export_col, 0.008, bevel_segments=1))
    # Short wrought-iron brackets tying ladder rails straight into Core (no beams crossing climb corridor!)
    for tz in (3.60, 7.20, 10.80, 14.40, 18.00):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"LadderBracket_{tz:.1f}_{sy}", mp.bm_box((-0.71, sy * 0.34, tz), (0.12, 0.08, 0.12)), mat_iron, export_col, 0.0))
    for r in range(52):
        zr = 0.35 + r * 0.38
        if zr <= 20.08:
            parts.append(mp.create_part(f"TowerLadderRung_{r}", mp.bm_cylinder((-0.78, 0.0, zr), 0.036, 0.68, 10, "Y"), mat_oak, export_col, 0.0, smooth=True))

    # 3. Observation Crow's Nest Deck at Z = 19.62m (Wide Hatch Opening: X in [-1.92,-0.72], Y in [-0.88,+0.88])
    # Deck joist perimeter frame
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"DeckEdgeJoistY_{sy}", mp.bm_box((0.0, sy * 2.50, 19.36), (5.20, 0.24, 0.28)), mat_oak, export_col, 0.015, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"DeckEdgeJoistX_{sx}", mp.bm_box((sx * 2.50, 0.0, 19.36), (0.24, 5.20, 0.28)), mat_oak, export_col, 0.015, bevel_segments=1))
    # Four walkable plank slabs around hatch opening (top surface at Z = 19.62m)
    deck_slabs = [
        ("DeckSlab_Right", (0.94, 0.0, 19.54), (3.32, 5.20, 0.16)),
        ("DeckSlab_Left", (-2.26, 0.0, 19.54), (0.68, 5.20, 0.16)),
        ("DeckSlab_North", (-1.32, 1.74, 19.54), (1.20, 1.72, 0.16)),
        ("DeckSlab_South", (-1.32, -1.74, 19.54), (1.20, 1.72, 0.16)),
    ]
    for dname, dloc, dsize in deck_slabs:
        parts.append(mp.create_part(dname, mp.bm_box(dloc, dsize), mat_planks, export_col, 0.012, bevel_segments=1))

    # Corner canopy posts, timber waist railings (Z = 19.62..21.88m)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"NestPost_{sx}_{sy}", mp.bm_box((sx * 2.42, sy * 2.42, 20.74), (0.26, 0.26, 2.28)), mat_oak, export_col, 0.015, bevel_segments=1))
    for mid in (-1.0, 1.0):
        parts.append(mp.create_part(f"NestMidPostY_{mid}", mp.bm_box((0.0, mid * 2.42, 20.14), (0.18, 0.18, 1.06)), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"NestMidPostX_{mid}", mp.bm_box((mid * 2.42, 0.0, 20.14), (0.18, 0.18, 1.06)), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"RailTopY_{mid}", mp.bm_box((0.0, mid * 2.42, 20.66), (5.05, 0.20, 0.14)), mat_oak, export_col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"RailMidY_{mid}", mp.bm_box((0.0, mid * 2.42, 20.16), (4.85, 0.14, 0.10)), mat_oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"RailTopX_{mid}", mp.bm_box((mid * 2.42, 0.0, 20.66), (0.20, 5.05, 0.14)), mat_oak, export_col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"RailMidX_{mid}", mp.bm_box((mid * 2.42, 0.0, 20.16), (0.14, 4.85, 0.10)), mat_oak, export_col, 0.01, bevel_segments=1))

    # Gabled Watchtower Roof (Z = 21.88..23.22m) + Hanging Copper Beacon Lantern
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"RoofEaveY_{sy}", mp.bm_box((0.0, sy * 2.42, 21.88), (5.20, 0.24, 0.22)), mat_oak, export_col, 0.015, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"RoofEaveX_{sx}", mp.bm_box((sx * 2.42, 0.0, 21.88), (0.24, 5.10, 0.22)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"RoofGableFill_{sx}", mp.bm_frustum(21.92, 23.08, 0.09, 2.15, 0.09, 0.12, cx=sx * 2.42, cy=0.0), mat_planks, export_col, 0.015, bevel_segments=1))
    for sy, ang in ((-1.0, 28.0), (1.0, -28.0)):
        parts.append(mp.create_part(f"WatchRoofSlope_{sy}", mp.bm_box((0.0, sy * 1.40, 22.52), (5.75, 3.10, 0.14), (ang, 0.0, 0.0)), mat_planks, export_col, 0.015, bevel_segments=1))
    mp.add_gable_roof_details(parts, "WatchRoof", (0.0, 0.0), 21.84, 23.20, 5.54, 5.75, "X", mat_oak, mat_iron, export_col, n_rafters=5, beam_t=0.14)
    # Ornate Brass & Copper Finial Spire + Hanging Watch Beacon Lantern inside Roof Center
    parts.append(mp.create_part("RoofFinialBase", mp.bm_tube_ring((0.0, 0.0, 23.28), 0.22, 0.12, 0.10, 18, "Z"), mat_brass, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("RoofFinial", mp.bm_cylinder((0.0, 0.0, 23.48), 0.14, 0.36, 18, "Z", radius2=0.02), mat_copper, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("RoofFinialOrb", mp.bm_cylinder((0.0, 0.0, 23.70), 0.075, 0.12, 16, "Z", radius2=0.03), mat_brass, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("WatchLanternRod", mp.bm_cylinder((1.40, 0.0, 21.64), 0.04, 0.58, 14, "Z"), mat_iron, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("WatchLanternGlow", mp.bm_box((1.40, 0.0, 21.24), (0.26, 0.26, 0.34)), mat_ember, export_col, 0.01, bevel_segments=1))
    for kx in (-1.0, 1.0):
        for ky in (-1.0, 1.0):
            parts.append(mp.create_part(f"WatchLanternCage_{kx}_{ky}", mp.bm_box((1.40 + kx * 0.135, ky * 0.135, 21.24), (0.025, 0.025, 0.35)), mat_iron, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("WatchLanternCap", mp.bm_frustum(21.41, 21.56, 0.22, 0.22, 0.08, 0.08, cx=1.40, cy=0.0), mat_copper, export_col, 0.006, bevel_segments=1))

    # Collision hulls: solid central core (backstop at bx=-0.72m!) + corner columns + 4 deck slabs around wide hatch + railings
    ucx_boxes = [
        ("UCX_SM_FF_WoodenLookoutTower_Core", (0.0, 0.0, 9.81), (1.44, 1.56, 19.62)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckR", (0.94, 0.0, 19.54), (3.32, 5.20, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckL", (-2.26, 0.0, 19.54), (0.68, 5.20, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckN", (-1.32, 1.74, 19.54), (1.20, 1.72, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_DeckS", (-1.32, -1.74, 19.54), (1.20, 1.72, 0.16)),
        ("UCX_SM_FF_WoodenLookoutTower_Col0", (-2.0, -2.0, 9.80), (0.48, 0.48, 19.60)),
        ("UCX_SM_FF_WoodenLookoutTower_Col1", (2.0, -2.0, 9.80), (0.48, 0.48, 19.60)),
        ("UCX_SM_FF_WoodenLookoutTower_Col2", (-2.0, 2.0, 9.80), (0.48, 0.48, 19.60)),
        ("UCX_SM_FF_WoodenLookoutTower_Col3", (2.0, 2.0, 9.80), (0.48, 0.48, 19.60)),
        ("UCX_SM_FF_WoodenLookoutTower_RailN", (0.0, 2.44, 20.18), (5.05, 0.22, 1.10)),
        ("UCX_SM_FF_WoodenLookoutTower_RailS", (0.0, -2.44, 20.18), (5.05, 0.22, 1.10)),
        ("UCX_SM_FF_WoodenLookoutTower_RailE", (2.44, 0.0, 20.18), (0.22, 5.05, 1.10)),
        ("UCX_SM_FF_WoodenLookoutTower_RailW", (-2.44, 0.0, 20.18), (0.22, 5.05, 1.10)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot0", (-1.60, -3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot1", (+1.60, -3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot2", (-1.60, +3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Foot3", (+1.60, +3.75, 0.75), (1.10, 1.10, 1.50)),
        ("UCX_SM_FF_WoodenLookoutTower_Roof", (0.0, 0.0, 22.90), (5.40, 5.40, 1.60)),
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
