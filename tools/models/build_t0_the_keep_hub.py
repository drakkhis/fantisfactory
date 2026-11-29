#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 The Keep / Outpost Lodge (SM_FF_TheKeep_HUB),
replacing vanilla HUB (Build_TradingPost_C SM_Hub_Stg_01..06).

Verified Coordinate Transform (MainMesh rot=(0,0,0), loc=(0,0,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - Integrated Sub-Building Clearances (Blender m):
      * mGenerator1Location: (+1.90, +10.985, 0.90) -> Raised Hearth Deck top Z=0.88m
      * mGenerator2Location: (-1.90, +10.985, 0.90) -> Raised Hearth Deck top Z=0.88m
      * mHubTerminalLocation: (0.00, 0.00, -0.666)   -> Porch Deck top Z=0.68m (Terminal base Z=0.75m)
      * mStorageLocation:     (-3.40, -0.60, 0.70)   -> Porch Deck top Z=0.68m
      * mWorkBenchLocation:   (+0.10, -5.40, 0.40)   -> Courtyard Deck top Z=0.38m
      * HubLadderComponent:   (-4.592, +7.907, 4.625)-> Exterior lodge roof ladder on -X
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


def build_the_keep_hub() -> int:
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
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Three Walkable Stepped Decks + Stone Foundations Matching Integrated Sub-Building Heights
    # A) Courtyard Deck (Z = 0.0..0.38m) under WorkBench (+0.10, -5.40, 0.40) & Signal Brazier (Y = -10.35m)
    parts.append(mp.create_part("CourtyardStoneSkirt", mp.bm_box((-0.30, -7.65, 0.14), (11.60, 10.40, 0.28)), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("CourtyardPlankDeck", mp.bm_box((-0.30, -7.65, 0.33), (11.30, 10.10, 0.10)), mat_planks, export_col, 0.02))
    # B) Porch Deck (Z = 0.0..0.68m) under Terminal (0, 0, -0.666->0.75) & Storage (-3.40, -0.60, 0.70)
    parts.append(mp.create_part("PorchStoneSkirt", mp.bm_box((-0.35, -0.95, 0.29), (11.40, 3.20, 0.58)), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("PorchPlankDeck", mp.bm_box((-0.35, -0.95, 0.63), (11.20, 3.08, 0.10)), mat_planks, export_col, 0.02))
    # Wide Courtyard-to-Porch Steps at X = -2.0m (clear of Terminal at X = 0) and X = +3.1m
    for sx_step in (-2.05, 3.15):
        parts.append(mp.create_part(f"PorchStep1_{sx_step:.1f}", mp.bm_box((sx_step, -2.72, 0.44), (2.20, 0.46, 0.14)), mat_oak, export_col, 0.012))
    # C) Generator Hearth Deck at rear (Z = 0.0..0.88m) under Generators (+/-1.90, +10.985, 0.90)
    parts.append(mp.create_part("GenDeckStoneBase", mp.bm_box((-0.20, 10.75, 0.39), (10.50, 4.45, 0.78)), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("GenDeckPlankTop", mp.bm_box((-0.20, 10.75, 0.83), (10.20, 4.20, 0.10)), mat_planks, export_col, 0.02))
    # Low rear stone parapet around Generators (+Y = 12.75m, -X/+X edges)
    parts.append(mp.create_part("GenRearParapet", mp.bm_box((-0.20, 12.72, 1.32), (10.20, 0.36, 0.88)), mat_stone, export_col, 0.025))
    for sx in (-1.0, 1.0):
        px = -0.20 + sx * 4.95
        parts.append(mp.create_part(f"GenSideParapet_{sx}", mp.bm_box((px, 10.85, 1.32), (0.36, 3.90, 0.88)), mat_stone, export_col, 0.025))

    # D) Outer Footing Spurs & Side Entry Stairs matching all 6 foot sockets (including foot_05/06 at X = -7.71m)
    foot_pts = (
        (5.382, 1.396),
        (5.382, 8.774),
        (5.382, -10.085),
        (-5.963, -10.085),
        (-7.711, 1.396),
        (-7.709, 8.774),
    )
    for idx, (fx, fy) in enumerate(foot_pts):
        parts.append(mp.create_part(f"KeepFootPad_{idx}", mp.bm_frustum(0.0, 0.36, 0.72, 0.72, 0.58, 0.58, cx=fx, cy=fy), mat_stone, export_col, 0.025))
    # West (-X) timber stair wings tying foot_05/06 (+Y) & side courtyard entry (-X = -6.2m, Y = -5.4m)
    parts.append(mp.create_part("WestLodgeApron", mp.bm_box((-6.35, 5.05, 0.24), (3.10, 8.30, 0.48)), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("WestLodgeDeck", mp.bm_box((-6.35, 5.05, 0.54), (2.90, 8.00, 0.12)), mat_planks, export_col, 0.02))
    for st in range(2):
        parts.append(mp.create_part(f"WestSideStair_{st}", mp.bm_box((-6.25 - st * 0.48, -5.40, 0.26 - st * 0.12), (0.52, 3.20, 0.14)), mat_oak, export_col, 0.012))
        parts.append(mp.create_part(f"EastSideStair_{st}", mp.bm_box((5.65 + st * 0.48, -5.40, 0.26 - st * 0.12), (0.52, 3.20, 0.14)), mat_oak, export_col, 0.012))

    # 2. The Keep Great Hall / Timber Lodge (X in [-4.55,+4.65], Y in [+0.68,+8.55], Z = 0..8.85m)
    # Stone Lower Masonry Courses (Z = 0..1.45m)
    parts.append(mp.create_part("LodgeStoneLower", mp.bm_box((0.05, 4.62, 0.74), (9.20, 7.80, 1.48)), mat_stone, export_col, 0.03))
    # Upper Timber-Framed Plank Shell (Z = 1.48..4.85m)
    parts.append(mp.create_part("LodgeTimberBody", mp.bm_box((0.05, 4.62, 3.16), (8.90, 7.50, 3.36)), mat_planks, export_col, 0.025))
    # Heavy Oak Corner Pilasters, Sill/Eave Beams & Tudor Cross-Bracing
    for sx in (-1.0, 1.0):
        px = 0.05 + sx * 4.46
        for sy in (-1.0, 1.0):
            py = 4.62 + sy * 3.74
            parts.append(mp.create_part(f"LodgeCornerPost_{sx}_{sy}", mp.bm_box((px, py, 3.15), (0.42, 0.42, 3.60)), mat_oak, export_col, 0.02))
        parts.append(mp.create_part(f"LodgeSideEave_{sx}", mp.bm_box((px, 4.62, 4.82), (0.42, 7.90, 0.34)), mat_oak, export_col, 0.02))
        parts.append(mp.create_part(f"LodgeSideBelt_{sx}", mp.bm_box((px, 4.62, 1.54), (0.38, 7.80, 0.24)), mat_oak, export_col, 0.015))
        # Side Glowing Leaded Windows
        for wy in (2.65, 6.45):
            mp.add_mullioned_window(
                parts,
                f"SideWin_{sx}_{wy:.1f}",
                (px + sx * 0.06, wy, 3.18),
                1.28,
                1.18,
                0.16,
                "+X" if sx > 0 else "-X",
                mat_oak,
                mat_iron,
                mat_ember,
                export_col,
            )

    for sy in (-1.0, 1.0):
        py = 4.62 + sy * 3.76
        parts.append(mp.create_part(f"LodgeEndEave_{sy}", mp.bm_box((0.05, py, 4.82), (9.30, 0.42, 0.34)), mat_oak, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"LodgeEndBelt_{sy}", mp.bm_box((0.05, py, 1.54), (9.20, 0.38, 0.24)), mat_oak, export_col, 0.015, True, 1))
        # Upper Front/Rear Glowing Dormer Windows
        for wx in (-2.45, 2.55):
            mp.add_mullioned_window(
                parts,
                f"EndWin_{sy}_{wx:.1f}",
                (wx, py + sy * 0.06, 3.22),
                1.38,
                1.18,
                0.16,
                "+Y" if sy > 0 else "-Y",
                mat_oak,
                mat_iron,
                mat_ember,
                export_col,
            )

    # Carved Heavy Oak Front Keep Portal Doorway at Y = +0.76m (above Porch Deck, flanking X = +1.95m so X=0 Terminal has space)
    parts.append(mp.create_part("PortalArchLeft", mp.bm_box((1.15, 0.74, 2.25), (0.34, 0.30, 1.95)), mat_stone, export_col, 0.02))
    parts.append(mp.create_part("PortalArchRight", mp.bm_box((2.75, 0.74, 2.25), (0.34, 0.30, 1.95)), mat_stone, export_col, 0.02))
    parts.append(mp.create_part("PortalLintel", mp.bm_box((1.95, 0.72, 3.24), (2.10, 0.36, 0.34)), mat_oak, export_col, 0.02))
    parts.append(mp.create_part("PortalOakDoor", mp.bm_box((1.95, 0.80, 2.15), (1.28, 0.14, 1.85)), mat_oak, export_col, 0.015))

    # Sheltering Timber Porch Awning over HUB Terminal (Y in [-1.15, +0.75], Z = 3.25..4.15m)
    parts.append(mp.create_part("PorchAwningSlope", mp.bm_box((0.05, -0.22, 3.58), (6.60, 2.15, 0.14), (22.0, 0.0, 0.0)), mat_planks, export_col, 0.015))
    for px_p in (-2.95, 3.05):
        parts.append(mp.create_part(f"PorchPost_{px_p:.1f}", mp.bm_box((px_p, -1.12, 1.95), (0.28, 0.28, 2.55)), mat_oak, export_col, 0.015))

    # Grand Pitched Plank Roof & Gable Ends over Great Hall (Z = 4.82..8.75m, ridge along Y)
    for sx, ang in ((-1.0, -38.0), (1.0, 38.0)):
        parts.append(mp.create_part(f"LodgeRoofSlope_{sx}", mp.bm_box((0.05 + sx * 2.56, 4.62, 6.72), (6.20, 8.55, 0.20), (0.0, ang, 0.0)), mat_planks, export_col, 0.025, True, 1))
    mp.add_gable_roof_details(parts, "LodgeRoof", (0.05, 4.62), 4.82, 8.64, 9.90, 8.55, "Y", mat_oak, mat_iron, export_col, n_rafters=5, beam_t=0.22)
    # Front/Rear Gable Triangles
    for sy in (-1.0, 1.0):
        py = 4.62 + sy * 3.74
        parts.append(mp.create_part(f"GableBaseBox_{sy}", mp.bm_frustum(4.85, 8.55, 4.45, 0.16, 0.22, 0.14, cx=0.05, cy=py), mat_planks, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"GableKingPost_{sy}", mp.bm_box((0.05, py + sy * 0.04, 6.70), (0.30, 0.24, 3.70)), mat_oak, export_col, 0.015, True, 1))

    # Tall Castle-Brick & Stone Hearth Chimney on +X Wall (X = +4.45m, Y = +4.55m, Z = 0..8.95m)
    parts.append(mp.create_part("KeepChimneyBase", mp.bm_frustum(0.0, 4.90, 1.05, 1.15, 0.72, 0.85, cx=4.55, cy=4.55), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("KeepChimneyBrick", mp.bm_box((4.55, 4.55, 6.85), (1.28, 1.48, 3.95)), mat_brick, export_col, 0.025))
    parts.append(mp.create_part("KeepChimneyCap", mp.bm_frustum(8.78, 9.02, 0.82, 0.92, 0.72, 0.82, cx=4.55, cy=4.55), mat_stone, export_col, 0.02))

    # Exterior Lodge Roof Ladder Aligned to HubLadderComponent (-4.592, +7.907, 4.625)
    lx, ly = -4.59, 7.91
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"KeepLadderRail_{sy}", mp.bm_box((lx, ly + sy * 0.30, 2.95), (0.10, 0.10, 5.20)), mat_oak, export_col, 0.008))
    for r in range(13):
        parts.append(mp.create_part(f"KeepLadderRung_{r}", mp.bm_cylinder((lx, ly, 0.85 + r * 0.38), 0.036, 0.62, 8, "Y"), mat_oak, export_col, 0.004))

    # 3. Courtyard Signal Brazier Monument (X = 0.0m, Y = -10.35m, Z = 0.38..4.15m)
    bx, by = 0.0, -10.35
    parts.append(mp.create_part("BrazierAltarTier1", mp.bm_frustum(0.38, 0.76, 2.25, 2.25, 1.95, 1.95, cx=bx, cy=by), mat_stone, export_col, 0.03, True, 1))
    parts.append(mp.create_part("BrazierAltarTier2", mp.bm_frustum(0.76, 1.28, 1.65, 1.65, 1.38, 1.38, cx=bx, cy=by), mat_brick, export_col, 0.025, True, 1))
    parts.append(mp.create_part("BrazierBowlBase", mp.bm_cylinder((bx, by, 1.62), 1.05, 0.72, 24, "Z", radius2=1.42), mat_iron, export_col, 0.02, True, 1))
    parts.append(mp.create_part("BrazierBowlRim", mp.bm_tube_ring((bx, by, 1.98), 1.48, 1.24, 0.16, 24, "Z"), mat_iron, export_col, 0.01, True, 1))
    parts.append(mp.create_part("BrazierEmberCore", mp.bm_cylinder((bx, by, 2.02), 1.22, 0.38, 24, "Z", radius2=0.55), mat_ember, export_col, 0.02, True, 1))
    # 8 Heavy Iron Cage Fin Ribs around the Signal Brazier
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        px = bx + 1.38 * math.cos(th)
        py = by + 1.38 * math.sin(th)
        parts.append(mp.create_part(f"BrazierCageFin_{k}", mp.bm_box((px, py, 2.48), (0.14, 0.24, 1.08), (0.0, 0.0, math.degrees(th))), mat_iron, export_col, 0.01))

    # 4 Courtyard Oak Lantern Posts & Hanging Copper Fire Lanterns + Low Palisade Rails
    for sx in (-1.0, 1.0):
        px = -0.30 + sx * 5.20
        # Courtyard perimeter railing posts
        for py in (-12.35, -7.85, -3.15):
            parts.append(mp.create_part(f"CourtLanternPost_{sx}_{py:.1f}", mp.bm_box((px, py, 2.15), (0.34, 0.34, 3.60)), mat_oak, export_col, 0.02))
            parts.append(mp.create_part(f"CourtPostBase_{sx}_{py:.1f}", mp.bm_frustum(0.38, 0.75, 0.30, 0.30, 0.24, 0.24, cx=px, cy=py), mat_stone, export_col, 0.015))
            if py != -7.85:
                arm_x = px - sx * 0.46
                parts.append(mp.create_part(f"CourtArm_{sx}_{py:.1f}", mp.bm_box((px - sx * 0.25, py, 3.72), (0.68, 0.14, 0.14)), mat_oak, export_col, 0.01))
                parts.append(mp.create_part(f"CourtLantern_{sx}_{py:.1f}", mp.bm_box((arm_x, py, 3.26), (0.24, 0.24, 0.32)), mat_ember, export_col, 0.01))
                parts.append(mp.create_part(f"CourtLanternCap_{sx}_{py:.1f}", mp.bm_frustum(3.42, 3.55, 0.20, 0.20, 0.06, 0.06, cx=arm_x, cy=py), mat_copper, export_col, 0.006))

        # Palisade wall segments on -Y end (Y=-12.5m) & along outer sides away from stairs
        parts.append(mp.create_part(f"FrontPalisadeRail_{sx}", mp.bm_box((-0.30 + sx * 3.10, -12.45, 0.92), (4.20, 0.22, 1.05)), mat_planks, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"FrontPalisadeCap_{sx}", mp.bm_box((-0.30 + sx * 3.10, -12.45, 1.48), (4.26, 0.28, 0.12)), mat_oak, export_col, 0.015, True, 1))
        parts.append(mp.create_part(f"SidePalisadeRail_{sx}", mp.bm_box((px, -10.10, 0.92), (0.22, 4.40, 1.05)), mat_planks, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"SidePalisadeCap_{sx}", mp.bm_box((px, -10.10, 1.48), (0.28, 4.46, 0.12)), mat_oak, export_col, 0.015, True, 1))

    # Collision hulls: decks walkable everywhere, solid Keep Lodge + Chimney + Palisade Walls + Posts + Generator Parapets + Signal Brazier
    ucx_boxes = [
        ("UCX_SM_FF_TheKeep_HUB_CourtDeck", (-0.30, -7.65, 0.19), (11.30, 10.10, 0.38)),
        ("UCX_SM_FF_TheKeep_HUB_PorchDeck", (-0.35, -0.95, 0.34), (11.20, 3.08, 0.68)),
        ("UCX_SM_FF_TheKeep_HUB_GenDeck", (-0.20, 10.75, 0.44), (10.20, 4.20, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_WestDeck", (-6.35, 5.05, 0.30), (3.10, 8.30, 0.60)),
        ("UCX_SM_FF_TheKeep_HUB_Lodge", (0.05, 4.62, 4.35), (9.20, 7.80, 8.70)),
        ("UCX_SM_FF_TheKeep_HUB_Chimney", (4.55, 4.55, 4.50), (1.65, 1.85, 9.00)),
        ("UCX_SM_FF_TheKeep_HUB_Brazier", (0.0, -10.35, 1.65), (4.10, 4.10, 2.60)),
        ("UCX_SM_FF_TheKeep_HUB_FrontPalisadeL", (-3.40, -12.45, 0.96), (4.26, 0.30, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_FrontPalisadeR", (2.80, -12.45, 0.96), (4.26, 0.30, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_SidePalisadeL", (-5.50, -10.10, 0.96), (0.36, 4.90, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_SidePalisadeR", (4.90, -10.10, 0.96), (0.36, 4.90, 1.16)),
        ("UCX_SM_FF_TheKeep_HUB_RearPostL", (-5.50, -3.15, 2.15), (0.36, 0.36, 3.60)),
        ("UCX_SM_FF_TheKeep_HUB_RearPostR", (4.90, -3.15, 2.15), (0.36, 0.36, 3.60)),
        ("UCX_SM_FF_TheKeep_HUB_PorchPostL", (-2.95, -1.12, 1.95), (0.30, 0.30, 2.55)),
        ("UCX_SM_FF_TheKeep_HUB_PorchPostR", (3.05, -1.12, 1.95), (0.30, 0.30, 2.55)),
        ("UCX_SM_FF_TheKeep_HUB_GenRearWall", (-0.20, 12.72, 1.32), (10.20, 0.36, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_GenSideWallL", (-5.15, 10.85, 1.32), (0.36, 3.90, 0.88)),
        ("UCX_SM_FF_TheKeep_HUB_GenSideWallR", (4.75, 10.85, 1.32), (0.36, 3.90, 0.88)),
    ]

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
        mat_ucx=mat_iron,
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
