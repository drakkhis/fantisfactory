#!/usr/bin/env python3
"""
Wave S3 Procedural Generator — Street Lantern, Hall Chandelier, Beacon Mast & Wall Lamp,
Lantern Switchboard, Automated Gate (8x4 Open Arch) & Coach House Gate (16x8 Open Arch).

Generates 8 FBX/Blend meshes + 7 icon pairs + QA contact sheets under:
  assets/blender/shop/s3/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_lighting_gates.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "s3"


def _build_street_lantern(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_StreetLantern: X=[-0.325..0.325], Y=[-7.005..2.030], Z=[0..10.857]; lamp head overhangs -Y."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    gold = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # Hexagonal stone & iron plinth base
    parts.append(sc.part("SL_BasePlinth", mp.bm_cylinder((0.0, 0.0, 0.45), 0.30, 0.90, 8, "Z", radius2=0.25), stone, col, bevel=0.0))
    parts.append(sc.part("SL_BaseCollar", mp.bm_cylinder((0.0, 0.0, 0.98), 0.27, 0.22, 8, "Z"), iron, col, bevel=0.0))
    # Tapered forged-iron column shaft up to Z=10.3m
    parts.append(sc.part("SL_MastLower", mp.bm_cylinder((0.0, 0.0, 3.20), 0.20, 4.30, 10, "Z", radius2=0.15), iron, col, bevel=0.0))
    parts.append(sc.part("SL_MidCollar", mp.bm_cylinder((0.0, 0.0, 5.45), 0.22, 0.26, 10, "Z"), brass, col, bevel=0.0))
    parts.append(sc.part("SL_MastUpper", mp.bm_cylinder((0.0, 0.0, 7.90), 0.145, 4.75, 10, "Z", radius2=0.11), oak, col, bevel=0.0))
    parts.append(sc.part("SL_TopFinial", mp.bm_cylinder((0.0, 0.0, 10.58), 0.16, 0.50, 8, "Z", radius2=0.04), brass, col, bevel=0.0))

    # Sweeping cantilevered iron jib arm toward -Y=-6.8m + counter-scroll toward +Y=+1.95m
    parts.append(sc.part("SL_MainJib", mp.bm_beam((0.0, 1.85, 9.65), (0.0, -6.55, 10.22), 0.16, 0.22), iron, col, 0.008))
    parts.append(sc.part("SL_JibStrut", mp.bm_beam((0.0, -0.05, 8.20), (0.0, -3.40, 9.85), 0.12, 0.16), iron, col, 0.008))
    parts.append(sc.part("SL_TieRod", mp.bm_beam((0.0, 0.0, 10.50), (0.0, -5.60, 10.16), 0.06, 0.06), brass, col, 0.004))
    parts.append(sc.part("SL_CounterWeight", mp.bm_cylinder((0.0, 1.88, 9.55), 0.16, 0.36, 10, "Z"), brass, col, bevel=0.0))

    # Large warm hanging street lantern at (0.0, -6.45, 9.35)
    lx, ly = 0.0, -6.42
    parts.append(sc.part("SL_LampHood", mp.bm_cylinder((lx, ly, 9.95), 0.31, 0.28, 8, "Z", radius2=0.10), brass, col, bevel=0.0))
    parts.append(sc.part("SL_LampCore", mp.bm_cylinder((lx, ly, 9.52), 0.24, 0.58, 8, "Z", radius2=0.20), gold, col, bevel=0.0))
    parts.append(sc.part("SL_LampFloor", mp.bm_cylinder((lx, ly, 9.16), 0.22, 0.14, 8, "Z", radius2=0.08), iron, col, bevel=0.0))
    return parts


def _build_hall_chandelier(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_HallChandelier: X=[-5.44..5.44], Y=[-5.58..6.38], Z=[-0.856..0.062]; ceiling hanging ring chandelier."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    gold = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # Central ceiling rose & octagonal iron-oak ring hoop (Z=[-0.85..0.05])
    parts.append(sc.part("HC_CeilingRose", mp.bm_cylinder((0.0, 0.0, -0.05), 0.85, 0.18, 12, "Z"), brass, col, bevel=0.0))
    parts.append(sc.part("HC_CenterDrop", mp.bm_cylinder((0.0, 0.0, -0.44), 0.24, 0.72, 12, "Z"), iron, col, bevel=0.0))
    parts.append(sc.part("HC_OuterRingIron", mp.bm_tube_ring((0.0, 0.0, -0.58), 5.38, 4.92, 0.24, 24, "Z"), iron, col, bevel=0.0))
    parts.append(sc.part("HC_InnerRingOak", mp.bm_tube_ring((0.0, 0.0, -0.58), 4.92, 4.60, 0.18, 24, "Z"), oak, col, bevel=0.0))
    parts.append(sc.part("HC_CenterGlowCore", mp.bm_cylinder((0.0, 0.0, -0.76), 0.42, 0.20, 12, "Z"), gold, col, bevel=0.0))

    # 8 radial suspension spokes + perimeter chandelier lantern sconces
    for i in range(8):
        th = 2.0 * math.pi * i / 8.0
        ca, sa = math.cos(th), math.sin(th)
        parts.append(sc.part(f"HC_Spoke_{i}", mp.bm_beam((0.40 * ca, 0.40 * sa, -0.10), (5.05 * ca, 5.05 * sa, -0.54), 0.14, 0.12), iron, col, 0.008))
        parts.append(sc.part(f"HC_Strut_{i}", mp.bm_beam((0.30 * ca, 0.30 * sa, -0.56), (4.95 * ca, 4.95 * sa, -0.58), 0.12, 0.10), oak, col, 0.008))
        px, py = 5.15 * ca, 5.15 * sa
        parts.append(sc.part(f"HC_LanternCup_{i}", mp.bm_cylinder((px, py, -0.42), 0.26, 0.14, 8, "Z"), brass, col, bevel=0.0))
        parts.append(sc.part(f"HC_LanternFlame_{i}", mp.bm_cylinder((px, py, -0.72), 0.20, 0.26, 8, "Z", radius2=0.14), gold, col, bevel=0.0))

    # Power feed: vanilla PowerConnection (Root) Actor (0, -600, -60) -> Blender (0, +6.00, -0.60).
    # Iron conduit arm reaches out past the +Y lantern to a brass insulator whose outer face is the wire point.
    parts.append(sc.part("HC_PowerArm", mp.bm_beam((0.0, 5.30, -0.58), (0.0, 5.90, -0.60), 0.12, 0.12), iron, col, 0.006))
    parts.append(sc.part("HC_PowerBracket", mp.bm_beam((0.0, 5.05, -0.20), (0.0, 5.80, -0.56), 0.08, 0.08), iron, col, 0.004))
    parts.append(sc.part("HC_PowerInsulator", mp.bm_cylinder((0.0, 5.92, -0.60), 0.10, 0.16, 10, "Y", radius2=0.07), brass, col, bevel=0.0))
    return parts


def _build_beacon_mast_tower(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_BeaconMast_Tower: X=[-3.998..3.998], Y=[-4.003..4.005], Z=[0..34.241]; Head mounts @ (-0.33, 0, 33.95)."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Ground stone piers at (+-3.35, +-3.35) + stone plinth collar
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(sc.part(f"BMT_Pier_{sx}_{sy}", mp.bm_box((sx * 3.32, sy * 3.32, 1.40), (1.32, 1.32, 2.80)), stone, col, 0.02))
            # 4 main inclined wrought-iron lattice corner legs converging from Z=2.7 -> Z=33.8
            parts.append(sc.part(f"BMT_Leg_{sx}_{sy}", mp.bm_beam((sx * 3.30, sy * 3.30, 2.65), (sx * 0.72, sy * 1.15, 33.80), 0.36, 0.36), iron, col, 0.012))

    # Cross-tier horizontal collars & diagonal X-bracing along the 34m spire (5 bays -> ultra lean!)
    z_tiers = [2.6, 8.8, 15.6, 22.8, 30.0, 33.75]
    for idx in range(len(z_tiers)):
        z = z_tiers[idx]
        t = (z - 2.65) / (33.80 - 2.65)
        hx = 3.30 + t * (0.72 - 3.30)
        hy = 3.30 + t * (1.15 - 3.30)
        parts.append(sc.part(f"BMT_Ring_{idx}", mp.bm_box((0.0, 0.0, z), (hx * 2.1, hy * 2.1, 0.32 if idx < 5 else 0.52)), oak if idx < 5 else brass, col, 0.015))
        if idx < len(z_tiers) - 1:
            z_next = z_tiers[idx + 1]
            t2 = (z_next - 2.65) / (33.80 - 2.65)
            hx2 = 3.30 + t2 * (0.72 - 3.30)
            hy2 = 3.30 + t2 * (1.15 - 3.30)
            # Single diagonal front/back/side brace per bay for crisp iron lattice silhouette
            for sx in (-1.0, 1.0):
                parts.append(sc.part(f"BMT_BraceX_{idx}_{sx}", mp.bm_beam((sx * hx, -hy, z), (sx * hx2, hy2, z_next), 0.16, 0.16), iron, col, 0.008))
            for sy in (-1.0, 1.0):
                parts.append(sc.part(f"BMT_BraceY_{idx}_{sy}", mp.bm_beam((-hx, sy * hy, z), (hx2, sy * hy2, z_next), 0.16, 0.16), iron, col, 0.008))

    # Central iron cable conduit + top brass trunnion saddle for SM_FloodLight_02
    parts.append(sc.part("BMT_CorePipe", mp.bm_cylinder((0.0, 0.0, 18.0), 0.20, 32.0, 8, "Z"), brass, col, bevel=0.0))
    parts.append(sc.part("BMT_TopCradle", mp.bm_box((-0.20, 0.0, 34.00), (1.70, 2.75, 0.44)), iron, col, 0.015))

    # Power feed: vanilla PowerConnection (mesh proxy) MeshLocal (-141.5, -3.4, 784.2) -> Blender (-1.415, +0.034, 7.842).
    # Forged junction bracket cantilevers off the central conduit to a brass insulator ending on the wire point.
    pz, py = 7.842, 0.034
    parts.append(sc.part("BMT_PowerBracket", mp.bm_beam((-0.15, py, pz), (-1.24, py, pz), 0.16, 0.16), iron, col, 0.008))
    parts.append(sc.part("BMT_PowerStrut", mp.bm_beam((-0.15, py, pz - 0.85), (-1.10, py, pz - 0.06), 0.10, 0.10), iron, col, 0.006))
    parts.append(sc.part("BMT_PowerJunction", mp.bm_box((-1.14, py, pz), (0.22, 0.30, 0.30)), iron, col, 0.01))
    parts.append(sc.part("BMT_PowerInsulator", mp.bm_cylinder((-1.33, py, pz), 0.10, 0.17, 10, "X", radius2=0.07), brass, col, bevel=0.0))
    return parts


def _build_beacon_wall_mount(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_BeaconWallMount: X=[0..0.977], Y=[-1.414..1.414], Z=[-1.025..0.73]; lamp head mounts @(0.57, 0, 0.043)."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("BWM_WallPlate", mp.bm_box((0.08, 0.0, -0.15), (0.14, 2.72, 1.66)), iron, col, 0.014))
    parts.append(sc.part("BWM_WallOakPad", mp.bm_box((0.18, 0.0, -0.15), (0.08, 2.38, 1.38)), oak, col, 0.012))
    parts.append(sc.part("BWM_ReachYoke", mp.bm_box((0.52, 0.0, 0.02), (0.76, 1.80, 0.28)), iron, col, 0.012))
    for sy in (-0.84, 0.84):
        parts.append(sc.part(f"BWM_Gusset_{sy}", mp.bm_beam((0.16, sy, -0.82), (0.72, sy, -0.05), 0.16, 0.18), iron, col, 0.008))
        parts.append(sc.part(f"BWM_Trunnion_{sy}", mp.bm_cylinder((0.57, sy * 1.10, 0.05), 0.14, 0.18, 10, "Y"), brass, col, bevel=0.0))

    # Power feed: vanilla PowerConnection (Root) Actor (27.5, 0, -94.2) -> Blender (+0.275, 0, -0.942).
    # Iron junction box on the wall plate foot with a brass stud whose face is the wire point.
    parts.append(sc.part("BWM_PowerJunction", mp.bm_box((0.195, 0.0, -0.90), (0.13, 0.30, 0.20)), iron, col, 0.01))
    parts.append(sc.part("BWM_PowerStud", mp.bm_cylinder((0.268, 0.0, -0.942), 0.06, 0.016, 10, "X"), brass, col, bevel=0.0))
    return parts


def _build_beacon_lamp_head(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_BeaconLampHead: X=[-0.368..4.459], Y=[-3.893..3.888], Z=[-0.944..0.368]; aims toward +X."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # Forged-iron transverse gimbal beam & 3 massive brass/iron beacon searchlight drums
    parts.append(sc.part("BLH_GimbalBar", mp.bm_box((0.20, 0.0, -0.08), (0.68, 7.20, 0.38)), iron, col, 0.014))
    for k, py in enumerate((-2.55, 0.0, 2.55)):
        parts.append(sc.part(f"BLH_Drum_{k}", mp.bm_cylinder((1.75, py, -0.25), 0.88, 3.30, 14, "X", radius2=1.08), iron, col, bevel=0.0))
        parts.append(sc.part(f"BLH_BrassHood_{k}", mp.bm_tube_ring((3.55, py, -0.25), 1.14, 0.96, 0.42, 14, "X"), brass, col, bevel=0.0))
        parts.append(sc.part(f"BLH_LensGlow_{k}", mp.bm_cylinder((3.42, py, -0.25), 0.92, 0.14, 14, "X"), gold, col, bevel=0.0))
        parts.append(sc.part(f"BLH_RearCap_{k}", mp.bm_cylinder((-0.02, py, -0.25), 0.72, 0.44, 12, "X", radius2=0.42), brass, col, bevel=0.0))
    return parts


def _build_lantern_switchboard(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_LanternSwitchboard: X=[-0.999..0.947], Y=[-0.556..0.556], Z=[0..3.039]."""
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("LSB_StoneBase", mp.bm_box((0.0, 0.0, 0.24), (1.84, 1.06, 0.48)), stone, col, 0.016))
    parts.append(sc.part("LSB_DeskSlant", mp.bm_box((0.0, 0.0, 0.86), (1.76, 0.96, 0.78)), oak, col, 0.016))
    parts.append(sc.part("LSB_UpperCabinet", mp.bm_box((0.0, -0.06, 1.72), (1.66, 0.60, 1.18)), oak, col, 0.016))
    parts.append(sc.part("LSB_ArchCrown", mp.bm_cylinder((0.0, -0.06, 2.31), 0.62, 0.50, 12, "Y"), iron, col, bevel=0.0))
    parts.append(sc.part("LSB_TopFinial", mp.bm_cylinder((0.0, -0.06, 2.95), 0.14, 0.16, 10, "Z"), brass, col, bevel=0.0))
    # Brass corner stiles
    for sx in (-0.84, 0.84):
        parts.append(sc.part(f"LSB_Pillar_{sx}", mp.bm_box((sx, -0.06, 1.44), (0.14, 0.68, 1.92)), iron, col, 0.01))
    # Copper conduit tubes arcing beside panel
    for sx in (-0.52, 0.52):
        parts.append(sc.part(f"LSB_LeverShaft_{sx}", mp.bm_cylinder((sx, 0.44, 1.12), 0.04, 0.34, 8, "Z"), brass, col, bevel=0.0))
        parts.append(sc.part(f"LSB_LeverKnob_{sx}", mp.bm_cylinder((sx, 0.44, 1.30), 0.065, 0.07, 8, "Z"), ember, col, bevel=0.0))
    # Glowing arcane relay dials on upper board face (+Y)
    for idx, (sx, gmat) in enumerate(((-0.46, ember), (0.0, cyan), (0.46, ember))):
        parts.append(sc.part(f"LSB_DialRing_{idx}", mp.bm_cylinder((sx, 0.27, 1.82), 0.18, 0.07, 12, "Y"), brass, col, bevel=0.0))
        parts.append(sc.part(f"LSB_DialCore_{idx}", mp.bm_cylinder((sx, 0.30, 1.82), 0.13, 0.04, 12, "Y"), gmat, col, bevel=0.0))

    # Downstream power feed: vanilla DownstreamConnection (mesh proxy) (79.5, 0, 272.0) -> Blender (+0.795, 0, 2.720).
    # Brass insulator post rising from the right iron stile; its cap top is the wire point.
    parts.append(sc.part("LSB_PowerPost", mp.bm_cylinder((0.795, 0.0, 2.54), 0.055, 0.30, 10, "Z"), iron, col, bevel=0.0))
    parts.append(sc.part("LSB_PowerInsulator", mp.bm_cylinder((0.795, 0.0, 2.665), 0.09, 0.11, 10, "Z", radius2=0.06), brass, col, bevel=0.0))
    return parts


def _build_automated_gate_8x4(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_AutomatedGate_8x4: X=[-0.45..0.44], Y=[-4.15..4.07], Z=[0..4.01]; OPEN arch |Y|<3.05, Z<3.42."""
    stone = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Left & Right heavy stone gate piers stopping cleanly below lintel at Z=3.44
    parts.append(sc.part("AG_PierL", mp.bm_box((0.0, -3.58, 1.72), (0.86, 1.04, 3.44)), stone, col, 0.018))
    parts.append(sc.part("AG_PierR", mp.bm_box((0.0, 3.56, 1.72), (0.86, 1.00, 3.44)), stone, col, 0.018))
    # Top dressed-stone & forged-iron lintel beam above Z=3.44
    parts.append(sc.part("AG_Lintel", mp.bm_box((0.0, -0.02, 3.72), (0.88, 8.16, 0.56)), stone, col, 0.018))
    parts.append(sc.part("AG_PortcullisTeeth", mp.bm_box((0.0, 0.0, 3.38), (0.28, 6.08, 0.18)), iron, col, 0.008))
    # Tucked open oak/iron gate leaves framing inner pier edges (non-blocking)
    for sy in (-2.96, 2.96):
        parts.append(sc.part(f"AG_DoorLeaf_{sy}", mp.bm_box((0.0, sy, 1.70), (0.24, 0.22, 3.36)), oak, col, 0.008))
        parts.append(sc.part(f"AG_Strap_{sy}", mp.bm_box((0.0, sy, 1.70), (0.28, 0.26, 0.18)), iron, col, 0.006))
        for sx in (-0.42, 0.42):
            parts.append(sc.part(f"AG_TorchBracket_{sx}_{sy}", mp.bm_box((sx * 1.02, sy * 1.18, 2.65), (0.12, 0.18, 0.16)), brass, col, 0.006))
            parts.append(sc.part(f"AG_TorchGlow_{sx}_{sy}", mp.bm_cylinder((sx * 1.04, sy * 1.18, 2.84), 0.09, 0.22, 8, "Z"), ember, col, bevel=0.0))
    for sx in (-0.43, 0.43):
        parts.append(sc.part(f"AG_Crest_{sx}", mp.bm_box((sx, 0.0, 3.72), (0.08, 0.72, 0.46)), brass, col, 0.008))
    return parts


def _build_coach_house_gate_16x8(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_CoachHouseGate_16x8: X=[-0.414..0.414], Y=[-8..8], Z=[0..8]; OPEN bay |Y|<6.38, Z<6.82."""
    stone = mats["M_FF_DressedStoneWall"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Monumental flank piers Y=[-7.98..-6.40] and [6.40..7.98]
    for sy_sgn in (-1.0, 1.0):
        py = sy_sgn * 7.19
        parts.append(sc.part(f"CHG_PierBase_{sy_sgn}", mp.bm_box((0.0, py, 0.90), (0.82, 1.58, 1.80)), brick, col, 0.02))
        parts.append(sc.part(f"CHG_PierShaft_{sy_sgn}", mp.bm_box((0.0, py, 4.30), (0.78, 1.54, 5.10)), stone, col, 0.02))
        parts.append(sc.part(f"CHG_OakGateLeaf_{sy_sgn}", mp.bm_box((0.0, sy_sgn * 6.26, 3.40), (0.34, 0.30, 6.72)), oak, col, 0.012))
        for sz in (1.40, 3.40, 5.40):
            parts.append(sc.part(f"CHG_Hinge_{sy_sgn}_{sz}", mp.bm_box((0.0, sy_sgn * 6.32, sz), (0.42, 0.42, 0.24)), iron, col, 0.008))
        for sx in (-0.39, 0.39):
            parts.append(sc.part(f"CHG_Brazier_{sx}_{sy_sgn}", mp.bm_cylinder((sx * 1.04, sy_sgn * 7.15, 5.45), 0.22, 0.34, 10, "Z"), brass, col, bevel=0.0))
            parts.append(sc.part(f"CHG_Flame_{sx}_{sy_sgn}", mp.bm_cylinder((sx * 1.04, sy_sgn * 7.15, 5.75), 0.16, 0.28, 8, "Z", radius2=0.06), ember, col, bevel=0.0))

    # Top monumental arched stone & iron lintel Z=[6.82..7.99] + raised iron portcullis grate spikes
    parts.append(sc.part("CHG_TopHeader", mp.bm_box((0.0, 0.0, 7.41), (0.82, 15.96, 1.18)), stone, col, 0.02))
    parts.append(sc.part("CHG_IronGirder", mp.bm_box((0.0, 0.0, 6.84), (0.64, 12.84, 0.24)), iron, col, 0.01))
    for sy in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):
        parts.append(sc.part(f"CHG_Spike_{sy}", mp.bm_cylinder((0.0, sy, 6.62), 0.08, 0.34, 6, "Z", radius2=0.02), iron, col, bevel=0.0))
    for sx in (-0.40, 0.40):
        parts.append(sc.part(f"CHG_GuildShield_{sx}", mp.bm_box((sx, 0.0, 7.42), (0.10, 1.65, 0.88)), brass, col, 0.012))
    return parts


def main() -> int:
    # 1. Street Lantern
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_StreetLantern",
        _build_street_lantern,
        [
            ("UCX_SM_FF_StreetLantern_01", (0.0, 0.0, 5.30), (0.58, 0.58, 10.60)),
            ("UCX_SM_FF_StreetLantern_02", (0.0, -2.50, 9.85), (0.58, 8.60, 0.85)),
        ],
        icon_name="T_Icon_StreetLantern",
        qa_name="SM_FF_StreetLantern",
        az_deg=-25.0,
        el_deg=18.0,
    )

    # 2. Hall Chandelier
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_HallChandelier",
        _build_hall_chandelier,
        [("UCX_SM_FF_HallChandelier_01", (0.0, 0.0, -0.45), (10.60, 10.60, 0.78))],
        icon_name="T_Icon_HallChandelier",
        qa_name="SM_FF_HallChandelier",
        az_deg=-42.0,
        el_deg=-22.0,
    )

    # 3, 4, 5. Beacon Mast Tower + Beacon Wall Mount + Beacon Lamp Head + Composite Icons
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_BeaconMast_Tower",
        _build_beacon_mast_tower,
        [
            ("UCX_SM_FF_BeaconMast_Tower_01", (0.0, 0.0, 4.00), (7.60, 7.60, 8.00)),
            ("UCX_SM_FF_BeaconMast_Tower_02", (0.0, 0.0, 21.00), (2.80, 3.20, 26.00)),
        ],
        tri_budget=10000,
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_BeaconWallMount",
        _build_beacon_wall_mount,
        [("UCX_SM_FF_BeaconWallMount_01", (0.48, 0.0, -0.15), (0.94, 2.74, 1.68))],
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_BeaconLampHead",
        _build_beacon_lamp_head,
        [("UCX_SM_FF_BeaconLampHead_01", (2.05, 0.0, -0.25), (4.70, 7.60, 1.25))],
    )
    sc.render_composite_shop_icon(
        "T_Icon_BeaconMast",
        "SM_FF_BeaconMast",
        [
            (_build_beacon_mast_tower, (0.0, 0.03, 0.0), (0.0, 0.0, 0.0)),
            (_build_beacon_lamp_head, (-0.332, 0.0, 33.952), (0.0, 0.0, 0.0)),
        ],
        az_deg=-35.0,
        el_deg=14.0,
    )
    sc.render_composite_shop_icon(
        "T_Icon_BeaconWallMount",
        "SM_FF_BeaconWallMount",
        [
            (_build_beacon_wall_mount, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (_build_beacon_lamp_head, (0.57, 0.0, 0.043), (0.0, 0.0, 0.0)),
        ],
        az_deg=-38.0,
        el_deg=20.0,
    )

    # 6. Lantern Switchboard
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_LanternSwitchboard",
        _build_lantern_switchboard,
        [("UCX_SM_FF_LanternSwitchboard_01", (0.0, 0.0, 1.50), (1.88, 1.06, 3.00))],
        icon_name="T_Icon_LanternSwitchboard",
        qa_name="SM_FF_LanternSwitchboard",
        az_deg=52.0,
        el_deg=18.0,
    )

    # 7. Automated Gate 8x4 (OPEN arch with non-blocking perimeter UCX)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_AutomatedGate_8x4",
        _build_automated_gate_8x4,
        [
            ("UCX_SM_FF_AutomatedGate_8x4_01", (0.0, -3.58, 1.98), (0.86, 1.04, 3.96)),
            ("UCX_SM_FF_AutomatedGate_8x4_02", (0.0, 3.56, 1.98), (0.86, 1.00, 3.96)),
            ("UCX_SM_FF_AutomatedGate_8x4_03", (0.0, -0.02, 3.72), (0.88, 8.16, 0.56)),
        ],
        icon_name="T_Icon_AutomatedGate_8x4",
        qa_name="SM_FF_AutomatedGate_8x4",
        az_deg=-26.0,
        el_deg=16.0,
    )

    # 8. Coach House Gate 16x8 (OPEN arch with non-blocking perimeter UCX)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_CoachHouseGate_16x8",
        _build_coach_house_gate_16x8,
        [
            ("UCX_SM_FF_CoachHouseGate_16x8_01", (0.0, -7.19, 3.95), (0.82, 1.58, 7.90)),
            ("UCX_SM_FF_CoachHouseGate_16x8_02", (0.0, 7.19, 3.95), (0.82, 1.58, 7.90)),
            ("UCX_SM_FF_CoachHouseGate_16x8_03", (0.0, 0.0, 7.41), (0.82, 15.96, 1.18)),
        ],
        icon_name="T_Icon_CoachHouseGate_16x8",
        qa_name="SM_FF_CoachHouseGate_16x8",
        tri_budget=12000,
        az_deg=-26.0,
        el_deg=14.0,
    )

    print("[WAVE S3 COMPLETE] 8 meshes + 7 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
