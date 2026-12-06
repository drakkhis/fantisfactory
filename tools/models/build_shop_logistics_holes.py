#!/usr/bin/env python3
"""
Wave S1 Procedural Generator — Conveyor/Pipe/Hypertube Supports, Wall/Floor Holes & Monitor.

Generates 12 FBX/Blend meshes + 11 icon pairs + QA 3-angle contact sheets under:
  assets/blender/shop/s1/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_logistics_holes.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "s1"


def _add_rivet_ring(
    parts: list[bpy.types.Object],
    prefix: str,
    center: tuple[float, float, float],
    radius: float,
    count: int,
    axis: str,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    rivet_r: float = 0.032,
    rivet_d: float = 0.036,
) -> None:
    cx, cy, cz = center
    ax = axis.upper()
    for i in range(count):
        th = 2.0 * math.pi * i / float(count)
        u, v = radius * math.cos(th), radius * math.sin(th)
        if ax == "X":
            pos = (cx, cy + u, cz + v)
        elif ax == "Y":
            pos = (cx + u, cy, cz + v)
        else:
            pos = (cx + u, cy + v, cz)
        parts.append(
            sc.part(
                f"{prefix}_{i}",
                mp.bm_cylinder(pos, rivet_r, rivet_d, segments=8, axis=ax, radius2=rivet_r * 0.72),
                mat,
                col,
                bevel=0.0,
            )
        )


def _build_conveyor_wall_mount(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_ConveyorWallMount: X=[0.04..2.89], Y=[-0.45..0.45], Z=[-1.03..-0.08]."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Forged-iron wall escutcheon plate & chamfered oak pad (flush near wall X=0)
    parts.append(sc.part("CWM_WallPlate", mp.bm_box((0.08, 0.0, -0.555), (0.08, 0.84, 0.94)), iron, col, 0.012))
    parts.append(sc.part("CWM_WallOakPad", mp.bm_box((0.145, 0.0, -0.555), (0.06, 0.70, 0.80)), oak, col, 0.01))
    for sy in (-0.30, 0.30):
        for sz in (-0.90, -0.20):
            parts.append(sc.part(f"CWM_Bolt_{sy}_{sz}", mp.bm_cylinder((0.12, sy, sz), 0.036, 0.06, 8, "X"), brass, col, 0.004))

    # Main cantilevered oak girder + twin iron cheek straps (keeps Z <= -0.08)
    parts.append(sc.part("CWM_ArmOak", mp.bm_box((1.50, 0.0, -0.21), (2.72, 0.68, 0.22)), oak, col, 0.012))
    for sy in (-0.37, 0.37):
        parts.append(sc.part(f"CWM_ArmStrap_{sy}", mp.bm_box((1.50, sy, -0.22), (2.74, 0.06, 0.25)), iron, col, 0.008))

    # Diagonal knee braces up to mid-arm
    for sy in (-0.24, 0.24):
        parts.append(sc.part(f"CWM_Brace_{sy}", mp.bm_beam((0.14, sy, -0.94), (1.76, sy, -0.28), 0.11, 0.12), iron, col, 0.008))
    parts.append(sc.part("CWM_BraceShoe", mp.bm_box((1.76, 0.0, -0.32), (0.28, 0.62, 0.10)), brass, col, 0.008))

    # Conveyor roller saddle at X=2.0m (Z top=-0.085, outer tips X=1.22..2.78)
    parts.append(sc.part("CWM_SaddleBed", mp.bm_box((2.00, 0.0, -0.135), (1.66, 0.88, 0.10)), oak, col, 0.01))
    for sx in (1.16, 2.84):
        parts.append(sc.part(f"CWM_SaddleCap_{sx}", mp.bm_box((sx, 0.0, -0.15), (0.10, 0.90, 0.14)), brass, col, 0.008))
    parts.append(sc.part("CWM_TipFinial", mp.bm_cylinder((2.86, 0.0, -0.22), 0.09, 0.12, 10, "X"), brass, col, 0.006))

    # Under-slung warm inspection lantern near belt X=2.45
    parts.append(sc.part("CWM_LanternBracket", mp.bm_box((2.46, 0.0, -0.34), (0.12, 0.12, 0.08)), iron, col, 0.006))
    parts.append(sc.part("CWM_LanternCore", mp.bm_cylinder((2.46, 0.0, -0.44), 0.075, 0.13, 10, "Z"), ember, col, 0.004))
    parts.append(sc.part("CWM_LanternCap", mp.bm_cylinder((2.46, 0.0, -0.52), 0.095, 0.05, 10, "Z", radius2=0.04), brass, col, 0.004))
    return parts


def _build_conveyor_ceiling_mount(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_ConveyorCeilingMount: X=[-1..1], Y=[-0.45..0.45], Z=[0.60..3.10]; Z=3.0..3.1 is ceiling, Z=0.6..0.94 is belt cradle."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Ceiling anchor brackets at top of legs Z=[2.88..3.10]
    for sx in (-0.93, 0.93):
        parts.append(sc.part(f"CCM_CeilFoot_{sx}", mp.bm_box((sx, 0.0, 3.03), (0.14, 0.24, 0.14)), iron, col, 0.008))
        parts.append(sc.part(f"CCM_CeilCollar_{sx}", mp.bm_box((sx, 0.0, 2.91), (0.16, 0.26, 0.10)), brass, col, 0.006))
        # Vertical iron drop rods (keeping |X| <= 0.82 open!)
        parts.append(sc.part(f"CCM_Rod_{sx}", mp.bm_box((sx, 0.0, 1.90), (0.11, 0.19, 2.02)), iron, col, 0.008))
        parts.append(sc.part(f"CCM_Turnbuckle_{sx}", mp.bm_cylinder((sx, 0.0, 1.95), 0.085, 0.22, 10, "Z"), brass, col, 0.006))
        # Gusset corners down onto conveyor cradle
        parts.append(sc.part(f"CCM_CornerKnee_{sx}", mp.bm_box((sx * 0.96, 0.0, 0.96), (0.18, 0.42, 0.16)), iron, col, 0.008))

    # Belt cradle crossbar at bottom Z=[0.60..0.92]
    parts.append(sc.part("CCM_CradleOak", mp.bm_box((0.0, 0.0, 0.84), (1.82, 0.86, 0.16)), oak, col, 0.012))
    parts.append(sc.part("CCM_CradleIronSpine", mp.bm_box((0.0, 0.0, 0.69), (1.96, 0.34, 0.17)), iron, col, 0.01))
    parts.append(sc.part("CCM_CradleBrassKeel", mp.bm_box((0.0, 0.0, 0.625), (1.42, 0.22, 0.05)), brass, col, 0.005))
    for sx in (-0.98, 0.98):
        parts.append(sc.part(f"CCM_Sconce_{sx}", mp.bm_cylinder((sx, 0.0, 0.80), 0.055, 0.10, 8, "X"), ember, col, 0.004))
    return parts


def _build_conveyor_wall_hole(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_ConveyorWallHole: X=[-0.61..0.61], Y=[-1.20..1.20], Z=[-1.10..1.11]; open tunnel |Y|<=0.85, Z in [-0.73..+0.73]."""
    stone = mats["M_FF_DressedStoneWall"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    void = mats["M_FF_PortVoid"]
    parts: list[bpy.types.Object] = []

    # Stepped stone sill + top lintel + twin side pilasters
    parts.append(sc.part("CWH_Sill", mp.bm_box((0.0, 0.0, -0.92), (1.20, 2.38, 0.34)), stone, col, 0.015))
    parts.append(sc.part("CWH_Lintel", mp.bm_box((0.0, 0.0, 0.925), (1.20, 2.38, 0.36)), stone, col, 0.015))
    for sy in (-1.03, 1.03):
        parts.append(sc.part(f"CWH_Jamb_{sy}", mp.bm_box((0.0, sy, 0.0), (1.18, 0.34, 1.54)), stone, col, 0.014))
        parts.append(sc.part(f"CWH_InnerLiner_{sy}", mp.bm_box((0.0, sy * 0.86, 0.0), (1.22, 0.06, 1.48)), iron, col, 0.006))

    # Top/bottom iron chute rim liners + oak sill wear bar (keeps Z=[-0.73..0.73] open)
    parts.append(sc.part("CWH_OakDeck", mp.bm_box((0.0, 0.0, -0.77), (1.22, 1.72, 0.06)), oak, col, 0.006))
    parts.append(sc.part("CWH_TopIronRim", mp.bm_box((0.0, 0.0, 0.76), (1.22, 1.78, 0.06)), iron, col, 0.006))
    for tag, vx, axis_n in (("PX", 0.38, "+X"), ("NX", -0.38, "-X")):
        mp.add_port_void_plane(parts, f"CWH_PortVoid_{tag}", (vx, 0.0, 0.0), 1.74, 1.48, axis_n, col, thickness=0.04, mat_void=void)

    # Front & back forged-iron face straps + brass keystone + ember side sconces
    for sx in (-0.59, 0.59):
        parts.append(sc.part(f"CWH_Keystone_{sx}", mp.bm_box((sx * 1.01, 0.0, 0.92), (0.06, 0.36, 0.32)), brass, col, 0.008))
        for sy in (-0.98, 0.98):
            parts.append(sc.part(f"CWH_Boss_{sx}_{sy}", mp.bm_cylinder((sx * 1.01, sy, 0.88), 0.07, 0.05, 8, "X"), brass, col, 0.005))
            parts.append(sc.part(f"CWH_Lamp_{sx}_{sy}", mp.bm_cylinder((sx * 1.04, sy, 0.62), 0.045, 0.12, 8, "Z"), ember, col, bevel=0.0))
    return parts


def _build_lift_floor_hole_cap(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_LiftFloorHole_Cap: X/Y=[-1.139..1.139], Z=[-0.016..0.498]; open center |X|,|Y| <= 0.81."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Perimeter stone & iron coaming beams stopping cleanly between corner bollards (+-0.81)
    for sx in (-0.98, 0.98):
        parts.append(sc.part(f"LFHC_CurbX_{sx}", mp.bm_box((sx, 0.0, 0.11), (0.30, 1.62, 0.25)), stone, col, 0.012))
        parts.append(sc.part(f"LFHC_RailX_{sx}", mp.bm_box((sx * 0.92, 0.0, 0.28), (0.14, 1.62, 0.10)), iron, col, 0.008))
    for sy in (-0.98, 0.98):
        parts.append(sc.part(f"LFHC_CurbY_{sy}", mp.bm_box((0.0, sy, 0.11), (1.62, 0.30, 0.25)), stone, col, 0.012))
        parts.append(sc.part(f"LFHC_RailY_{sy}", mp.bm_box((0.0, sy * 0.92, 0.28), (1.62, 0.14, 0.10)), iron, col, 0.008))
    parts.append(sc.part("LFHC_PortVoid", mp.bm_box((0.0, 0.0, 0.085), (1.72, 1.72, 0.04)), mats["M_FF_PortVoid"], col, bevel=0.0, smooth=False))

    # 4 corner capstan bollards reaching Z=0.495
    for sx in (-0.97, 0.97):
        for sy in (-0.97, 0.97):
            parts.append(sc.part(f"LFHC_Bollard_{sx}_{sy}", mp.bm_box((sx, sy, 0.23), (0.32, 0.32, 0.48)), basalt, col, 0.014))
            parts.append(sc.part(f"LFHC_Cap_{sx}_{sy}", mp.bm_cylinder((sx, sy, 0.485), 0.13, 0.05, 8, "Z"), brass, col, 0.006))
            parts.append(sc.part(f"LFHC_Glow_{sx}_{sy}", mp.bm_box((sx * 1.03, sy * 1.03, 0.34), (0.10, 0.10, 0.07)), ember, col, 0.004))
    return parts


def _build_lift_floor_hole_mid(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_LiftFloorHole_Mid: X/Y=[-0.972..0.972], Z=[-0.25..0.00]; 0.25m modular shaft liner."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    void = mats["M_FF_PortVoid"]
    parts: list[bpy.types.Object] = []

    for sx in (-0.90, 0.90):
        parts.append(sc.part(f"LFHM_WallX_{sx}", mp.bm_box((sx, 0.0, -0.125), (0.13, 1.66, 0.248)), basalt, col, 0.006))
        parts.append(sc.part(f"LFHM_RibX_{sx}", mp.bm_box((sx * 1.01, 0.0, -0.125), (0.14, 1.66, 0.05)), brass, col, 0.004))
        parts.append(sc.part(f"LFHM_VoidX_{sx}", mp.bm_box((sx * 0.915, 0.0, -0.125), (0.02, 1.60, 0.238)), void, col, bevel=0.0, smooth=False))
    for sy in (-0.90, 0.90):
        parts.append(sc.part(f"LFHM_WallY_{sy}", mp.bm_box((0.0, sy, -0.125), (1.66, 0.13, 0.248)), basalt, col, 0.006))
        parts.append(sc.part(f"LFHM_RibY_{sy}", mp.bm_box((0.0, sy * 1.01, -0.125), (1.66, 0.14, 0.05)), brass, col, 0.004))
        parts.append(sc.part(f"LFHM_VoidY_{sy}", mp.bm_box((0.0, sy * 0.915, -0.125), (1.60, 0.02, 0.238)), void, col, bevel=0.0, smooth=False))
    for sx in (-0.905, 0.905):
        for sy in (-0.905, 0.905):
            parts.append(sc.part(f"LFHM_Post_{sx}_{sy}", mp.bm_box((sx, sy, -0.125), (0.135, 0.135, 0.25)), iron, col, 0.005))
    return parts


def _build_conveyor_monitor(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_ConveyorMonitor: X=[-0.75..0.75], Y=[-1.142..1.142], Z=[-0.203..0.611]; center |Y|<0.82 open above Z=-0.04."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Under-belt forged-iron clamp yoke (strictly below belt bed Z <= -0.09)
    parts.append(sc.part("CM_UnderYoke", mp.bm_box((0.0, 0.0, -0.145), (0.76, 1.88, 0.11)), iron, col, 0.01))
    for sx in (-0.28, 0.28):
        parts.append(sc.part(f"CM_YokeRib_{sx}", mp.bm_box((sx, 0.0, -0.145), (0.10, 1.86, 0.115)), brass, col, 0.006))

    # Left & Right Alchemical Tally Gauge housings (|Y| in [0.83..1.14])
    for sy_sign in (-1.0, 1.0):
        cy = sy_sign * 0.975
        parts.append(sc.part(f"CM_PodOak_{sy_sign}", mp.bm_box((0.0, cy, 0.18), (1.30, 0.25, 0.70)), oak, col, 0.012))
        parts.append(sc.part(f"CM_PodFrame_{sy_sign}", mp.bm_box((0.0, cy, 0.565), (1.34, 0.29, 0.085)), iron, col, 0.008))
        parts.append(sc.part(f"CM_PodBase_{sy_sign}", mp.bm_box((0.0, cy, -0.13), (1.32, 0.29, 0.115)), iron, col, 0.008))
        for sx in (-0.695, 0.695):
            parts.append(sc.part(f"CM_CheekStrut_{sy_sign}_{sx}", mp.bm_box((sx, cy, 0.21), (0.11, 0.31, 0.78)), iron, col, 0.008))

        # Circular Brass & DarkBasalt tally dial facing outward
        fy = sy_sign * 1.11
        parts.append(sc.part(f"CM_DialBezel_{sy_sign}", mp.bm_cylinder((0.0, fy, 0.22), 0.27, 0.06, 18, "Y"), brass, col, 0.006))
        parts.append(sc.part(f"CM_DialFace_{sy_sign}", mp.bm_cylinder((0.0, fy + sy_sign * 0.02, 0.22), 0.21, 0.03, 18, "Y"), basalt, col, 0.003))
        parts.append(sc.part(f"CM_DialGlow_{sy_sign}", mp.bm_cylinder((0.0, fy + sy_sign * 0.025, 0.22), 0.145, 0.025, 14, "Y"), ember, col, 0.002))
        parts.append(sc.part(f"CM_DialNeedle_{sy_sign}", mp.bm_box((0.05, fy + sy_sign * 0.032, 0.25), (0.14, 0.02, 0.035)), brass, col, 0.003))
        # Copper tally conduit pip beside dial
        for sx in (-0.42, 0.42):
            parts.append(sc.part(f"CM_SightPipe_{sy_sign}_{sx}", mp.bm_cylinder((sx, cy + sy_sign * 0.10, 0.22), 0.035, 0.46, 10, "Z"), copper, col, 0.004))
    return parts


def _build_pipe_wall_support(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PipeWallSupport: X=[0..3], Y=[-0.468..0.468], Z=[-1..1]; pipe bore centered at (2.0, 0, 0) along Y."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Vertical forged-iron wall plate at X=0
    parts.append(sc.part("PWS_WallPlate", mp.bm_box((0.07, 0.0, 0.0), (0.12, 0.90, 1.96)), iron, col, 0.012))
    parts.append(sc.part("PWS_WallPad", mp.bm_box((0.15, 0.0, 0.0), (0.06, 0.72, 1.72)), oak, col, 0.01))
    for sz in (-0.78, 0.78):
        for sy in (-0.28, 0.28):
            parts.append(sc.part(f"PWS_Bolt_{sz}_{sy}", mp.bm_cylinder((0.18, sy, sz), 0.04, 0.06, 8, "X"), brass, col, 0.004))

    # Open pipe collar ring at (X=2.00, Y=0, Z=0) along Y (r_inner=0.76m leaves R=0.75m pipe completely clear)
    parts.append(sc.part("PWS_CollarRing", mp.bm_tube_ring((2.00, 0.0, 0.0), 0.985, 0.76, 0.68, 22, "Y"), iron, col, bevel=0.0))
    for sy in (-0.34, 0.34):
        parts.append(sc.part(f"PWS_CollarTrim_{sy}", mp.bm_tube_ring((2.00, sy, 0.0), 0.995, 0.78, 0.08, 22, "Y"), brass, col, bevel=0.0))

    # Cantilever reach beams + upper/lower gusset struts from wall plate X=0.14 into pipe collar X=1.22
    parts.append(sc.part("PWS_CantileverArm", mp.bm_box((0.68, 0.0, 0.0), (1.06, 0.64, 0.34)), oak, col, 0.012))
    for sy in (-0.34, 0.34):
        parts.append(sc.part(f"PWS_ArmStrap_{sy}", mp.bm_box((0.68, sy, 0.0), (1.08, 0.06, 0.38)), iron, col, 0.008))
    for sz in (-1.0, 1.0):
        parts.append(sc.part(f"PWS_Gusset_{sz}", mp.bm_beam((0.14, 0.0, sz * 0.74), (1.28, 0.0, sz * 0.42), 0.16, 0.24), iron, col, 0.008))
    # Outer tip clamp lug at X=2.95
    parts.append(sc.part("PWS_TipCap", mp.bm_box((2.93, 0.0, 0.0), (0.12, 0.42, 0.36)), brass, col, 0.008))
    parts.append(sc.part("PWS_TipEmber", mp.bm_box((2.99, 0.0, 0.0), (0.03, 0.14, 0.14)), ember, col, 0.003))
    return parts


def _build_pipe_wall_hole(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PipeWallHole: X=[-0.468..0.468], Y=[-1..1], Z=[-1..1]; bore axis X, r_inner=0.76m."""
    stone = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    void = mats["M_FF_PortVoid"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("PWH_OuterSleeve", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.94, 0.76, 0.88, 22, "X"), iron, col, bevel=0.0))
    for tag, vx in (("PX", 0.36), ("NX", -0.36)):
        mp.add_pipe_port_void_disc(parts, f"PWH_PortVoid_{tag}", (vx, 0.0, 0.0), 0.77, "X", col, thickness=0.04, segments=22, mat_void=void)
    for sx in (-0.365, 0.365):
        parts.append(sc.part(f"PWH_StoneCollar_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 0.998, 0.845, 0.17, 12, "X"), stone, col, bevel=0.0))
        parts.append(sc.part(f"PWH_BrassLip_{sx}", mp.bm_tube_ring((sx * 1.22, 0.0, 0.0), 0.855, 0.762, 0.07, 22, "X"), brass, col, bevel=0.0))
        _add_rivet_ring(parts, f"PWH_Riv_{sx}", (sx * 1.24, 0.0, 0.0), 0.92, 8, "X", brass, col, 0.032, 0.04)
        parts.append(sc.part(f"PWH_EmberPip_{sx}", mp.bm_cylinder((sx * 1.25, 0.0, 0.92), 0.045, 0.05, 8, "X"), ember, col, bevel=0.0))
    return parts


def _build_pipe_floor_hole_mid(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PipeFloorHole_Mid: X=[0..1], Y/Z=[-0.75..0.75]; modular 1m copper sleeve along +X."""
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("PFHM_CopperBarrel", mp.bm_tube_ring((0.50, 0.0, 0.0), 0.72, 0.62, 1.00, 22, "X"), copper, col, bevel=0.0))
    mp.add_pipe_port_void_disc(parts, "PFHM_PortVoid", (0.50, 0.0, 0.0), 0.63, "X", col, thickness=0.04, segments=22, mat_void=mats["M_FF_PortVoid"])
    for sx, mat in ((0.06, brass), (0.50, iron), (0.94, brass)):
        parts.append(sc.part(f"PFHM_Band_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 0.748, 0.71, 0.11, 22, "X"), mat, col, bevel=0.0))
        _add_rivet_ring(parts, f"PFHM_Riv_{sx}", (sx, 0.0, 0.0), 0.745, 8, "X", brass if mat == iron else iron, col, 0.022, 0.03)
    return parts


def _build_tube_wall_support(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_TubeWallSupport: X=[-0.60..0.60], Y=[-1.05..2.00], Z=[-0.06..2.07]; ring @(0,0,1.0) along X, wall @ Y=+2.00."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Main transit ring around (0,0,1.00) along X (r_inner=0.798 clears 0.794 tube ribs)
    parts.append(sc.part("TWS_RingBody", mp.bm_tube_ring((0.0, 0.0, 1.00), 1.035, 0.798, 1.18, 22, "X"), iron, col, bevel=0.0))
    for sx in (-0.54, 0.54):
        parts.append(sc.part(f"TWS_BrassCheek_{sx}", mp.bm_tube_ring((sx, 0.0, 1.00), 1.045, 0.805, 0.09, 22, "X"), brass, col, bevel=0.0))
        parts.append(sc.part(f"TWS_CyanPip_{sx}", mp.bm_cylinder((sx * 1.02, 0.0, 2.01), 0.055, 0.06, 8, "X"), cyan, col, bevel=0.0))

    # Wall plate at Y=+2.00 + cantilevered iron/oak truss reaching ring at Y=+0.92
    parts.append(sc.part("TWS_WallPlate", mp.bm_box((0.0, 1.93, 1.00), (1.14, 0.12, 1.56)), iron, col, 0.012))
    parts.append(sc.part("TWS_WallOakPad", mp.bm_box((0.0, 1.85, 1.00), (0.94, 0.06, 1.32)), oak, col, 0.01))
    parts.append(sc.part("TWS_ReachArm", mp.bm_box((0.0, 1.40, 1.00), (0.76, 0.96, 0.34)), iron, col, 0.012))
    for sz in (-1.0, 1.0):
        parts.append(sc.part(f"TWS_ArmGusset_{sz}", mp.bm_beam((0.0, 1.86, 1.00 + sz * 0.62), (0.0, 0.92, 1.00 + sz * 0.42), 0.24, 0.14), iron, col, 0.008))
    for sx in (-0.42, 0.42):
        for sz in (0.38, 1.62):
            parts.append(sc.part(f"TWS_WallBolt_{sx}_{sz}", mp.bm_cylinder((sx, 1.82, sz), 0.045, 0.06, 8, "Y"), brass, col, bevel=0.0))
    return parts


def _build_tube_wall_hole(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_TubeWallHole: X=[-0.60..0.60], Y=[-1.05..1.05], Z=[-0.06..2.075]; ring @(0,0,1.00) along X, r_inner=0.798m."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("TWH_RingBody", mp.bm_tube_ring((0.0, 0.0, 1.00), 1.04, 0.798, 1.18, 22, "X"), iron, col, bevel=0.0))
    # Subtle lower plinth skirts flanking the bore on -Y/+Y so Z=-0.05 silhouette seats solidly
    for sy in (-0.90, 0.90):
        parts.append(sc.part(f"TWH_PlinthFoot_{sy}", mp.bm_box((0.0, sy, 0.14), (1.16, 0.26, 0.38)), basalt, col, 0.012))
    for sx in (-0.54, 0.54):
        parts.append(sc.part(f"TWH_BrassRim_{sx}", mp.bm_tube_ring((sx, 0.0, 1.00), 1.046, 0.805, 0.09, 22, "X"), brass, col, bevel=0.0))
        parts.append(sc.part(f"TWH_CyanIris_{sx}", mp.bm_tube_ring((sx * 1.02, 0.0, 1.00), 0.84, 0.802, 0.04, 22, "X"), cyan, col, bevel=0.0))
        _add_rivet_ring(parts, f"TWH_Riv_{sx}", (sx * 1.02, 0.0, 1.00), 0.94, 8, "X", brass, col, 0.038, 0.045)
    return parts


def _build_tube_floor_hole_mid(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_TubeFloorHole_Mid: X=[0..1], Y/Z=[-0.794..0.794]; 1m modular pneumatic sleeve along +X."""
    glass = mats["MI_FF_PneumaticTube_Glass"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("TFHM_GlassTube", mp.bm_tube_ring((0.50, 0.0, 0.0), 0.742, 0.695, 1.00, 22, "X"), glass, col, bevel=0.0))
    for sx in (0.06, 0.50, 0.94):
        parts.append(sc.part(f"TFHM_IronBand_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 0.792, 0.742, 0.10, 22, "X"), iron, col, bevel=0.0))
        parts.append(sc.part(f"TFHM_BrassBead_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 0.796, 0.755, 0.04, 22, "X"), brass, col, bevel=0.0))
    for k, (py, pz) in enumerate(((0.76, 0.0), (-0.76, 0.0), (0.0, 0.76), (0.0, -0.76))):
        parts.append(sc.part(f"TFHM_Rail_{k}", mp.bm_box((0.50, py, pz), (1.00, 0.055, 0.055)), brass, col, 0.005))
    for k, (py, pz) in enumerate(((0.535, 0.535), (-0.535, 0.535), (0.535, -0.535), (-0.535, -0.535))):
        parts.append(sc.part(f"TFHM_GlowStrip_{k}", mp.bm_box((0.50, py, pz), (0.98, 0.032, 0.032)), cyan, col, 0.002))
    return parts


def main() -> int:
    # 1. Conveyor Wall Mount
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_ConveyorWallMount",
        _build_conveyor_wall_mount,
        [
            ("UCX_SM_FF_ConveyorWallMount_01", (1.46, 0.0, -0.21), (2.78, 0.88, 0.26)),
            ("UCX_SM_FF_ConveyorWallMount_02", (0.12, 0.0, -0.55), (0.20, 0.84, 0.94)),
        ],
        icon_name="T_Icon_ConveyorWallMount",
        qa_name="SM_FF_ConveyorWallMount",
        az_deg=-38.0,
        el_deg=24.0,
    )

    # 2. Conveyor Ceiling Mount (vertical U-hanger with open belt portal |X|<=0.82)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_ConveyorCeilingMount",
        _build_conveyor_ceiling_mount,
        [
            ("UCX_SM_FF_ConveyorCeilingMount_01", (0.0, 0.0, 0.77), (1.98, 0.86, 0.34)),
            ("UCX_SM_FF_ConveyorCeilingMount_02", (-0.93, 0.0, 1.98), (0.14, 0.24, 2.20)),
            ("UCX_SM_FF_ConveyorCeilingMount_03", (0.93, 0.0, 1.98), (0.14, 0.24, 2.20)),
        ],
        icon_name="T_Icon_ConveyorCeilingMount",
        qa_name="SM_FF_ConveyorCeilingMount",
        az_deg=-38.0,
        el_deg=18.0,
    )

    # 3. Conveyor Wall Hole (open chute |Y|<=0.85, Z in [-0.73..0.73])
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_ConveyorWallHole",
        _build_conveyor_wall_hole,
        [
            ("UCX_SM_FF_ConveyorWallHole_01", (0.0, -1.03, 0.0), (1.20, 0.34, 1.54)),
            ("UCX_SM_FF_ConveyorWallHole_02", (0.0, 1.03, 0.0), (1.20, 0.34, 1.54)),
            ("UCX_SM_FF_ConveyorWallHole_03", (0.0, 0.0, -0.92), (1.20, 2.38, 0.34)),
            ("UCX_SM_FF_ConveyorWallHole_04", (0.0, 0.0, 0.925), (1.20, 2.38, 0.36)),
        ],
        icon_name="T_Icon_ConveyorWallHole",
        qa_name="SM_FF_ConveyorWallHole",
        az_deg=-36.0,
        el_deg=20.0,
    )

    # 4 & 5. Lift Floor Hole Cap + Mid + Composite Icon
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_LiftFloorHole_Cap",
        _build_lift_floor_hole_cap,
        [
            ("UCX_SM_FF_LiftFloorHole_Cap_01", (-0.98, 0.0, 0.22), (0.30, 2.24, 0.46)),
            ("UCX_SM_FF_LiftFloorHole_Cap_02", (0.98, 0.0, 0.22), (0.30, 2.24, 0.46)),
            ("UCX_SM_FF_LiftFloorHole_Cap_03", (0.0, -0.98, 0.22), (1.66, 0.30, 0.46)),
            ("UCX_SM_FF_LiftFloorHole_Cap_04", (0.0, 0.98, 0.22), (1.66, 0.30, 0.46)),
        ],
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_LiftFloorHole_Mid",
        _build_lift_floor_hole_mid,
        [
            ("UCX_SM_FF_LiftFloorHole_Mid_01", (-0.90, 0.0, -0.125), (0.14, 1.94, 0.25)),
            ("UCX_SM_FF_LiftFloorHole_Mid_02", (0.90, 0.0, -0.125), (0.14, 1.94, 0.25)),
            ("UCX_SM_FF_LiftFloorHole_Mid_03", (0.0, -0.90, -0.125), (1.66, 0.14, 0.25)),
            ("UCX_SM_FF_LiftFloorHole_Mid_04", (0.0, 0.90, -0.125), (1.66, 0.14, 0.25)),
        ],
    )
    sc.render_composite_shop_icon(
        "T_Icon_LiftFloorHole",
        "SM_FF_LiftFloorHole",
        [
            (_build_lift_floor_hole_cap, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (_build_lift_floor_hole_mid, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (_build_lift_floor_hole_mid, (0.0, 0.0, -0.25), (0.0, 0.0, 0.0)),
            (_build_lift_floor_hole_mid, (0.0, 0.0, -0.50), (0.0, 0.0, 0.0)),
        ],
        az_deg=-42.0,
        el_deg=32.0,
    )

    # 6. Conveyor Monitor
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_ConveyorMonitor",
        _build_conveyor_monitor,
        [
            ("UCX_SM_FF_ConveyorMonitor_01", (0.0, -0.98, 0.21), (1.46, 0.30, 0.78)),
            ("UCX_SM_FF_ConveyorMonitor_02", (0.0, 0.98, 0.21), (1.46, 0.30, 0.78)),
            ("UCX_SM_FF_ConveyorMonitor_03", (0.0, 0.0, -0.145), (0.76, 1.92, 0.11)),
        ],
        icon_name="T_Icon_ConveyorMonitor",
        qa_name="SM_FF_ConveyorMonitor",
        az_deg=-42.0,
        el_deg=26.0,
    )

    # 7. Pipe Wall Support
    pipe_wall_ucx = [("UCX_SM_FF_PipeWallSupport_01", (0.62, 0.0, 0.0), (1.20, 0.88, 1.88))]
    sc.add_perimeter_ring_ucx(pipe_wall_ucx, "SM_FF_PipeWallSupport", (2.00, 0.0, 0.0), "Y", 0.76, 0.99, 0.68, start_idx=2)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_PipeWallSupport",
        _build_pipe_wall_support,
        pipe_wall_ucx,
        icon_name="T_Icon_PipeWallSupport",
        qa_name="SM_FF_PipeWallSupport",
        az_deg=-40.0,
        el_deg=22.0,
    )

    # 8 & 9. Pipe Wall Hole + Pipe Floor Hole Mid + Composite Pipe Floor Hole Icon
    pipe_hole_ucx: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
    sc.add_perimeter_ring_ucx(pipe_hole_ucx, "SM_FF_PipeWallHole", (0.0, 0.0, 0.0), "X", 0.76, 0.99, 0.92, start_idx=1)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_PipeWallHole",
        _build_pipe_wall_hole,
        pipe_hole_ucx,
        icon_name="T_Icon_PipeWallHole",
        qa_name="SM_FF_PipeWallHole",
        az_deg=-38.0,
        el_deg=22.0,
    )

    pipe_mid_ucx: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
    sc.add_perimeter_ring_ucx(pipe_mid_ucx, "SM_FF_PipeFloorHole_Mid", (0.50, 0.0, 0.0), "X", 0.62, 0.748, 1.00, start_idx=1)
    sc.export_shop_mesh(WAVE, "SM_FF_PipeFloorHole_Mid", _build_pipe_floor_hole_mid, pipe_mid_ucx)

    sc.render_composite_shop_icon(
        "T_Icon_PipeFloorHole",
        "SM_FF_PipeFloorHole",
        [
            (_build_pipe_wall_hole, (0.0, 0.0, 0.0), (0.0, 90.0, 0.0)),
            (_build_pipe_floor_hole_mid, (0.0, 0.0, 0.0), (0.0, 90.0, 0.0)),
        ],
        az_deg=-42.0,
        el_deg=28.0,
    )

    # 10. Hypertube Wall Support
    tube_wall_ucx = [("UCX_SM_FF_TubeWallSupport_01", (0.0, 1.44, 1.00), (1.10, 1.12, 1.50))]
    sc.add_perimeter_ring_ucx(tube_wall_ucx, "SM_FF_TubeWallSupport", (0.0, 0.0, 1.00), "X", 0.80, 1.04, 1.18, start_idx=2)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_TubeWallSupport",
        _build_tube_wall_support,
        tube_wall_ucx,
        icon_name="T_Icon_TubeWallSupport",
        qa_name="SM_FF_TubeWallSupport",
        az_deg=-44.0,
        el_deg=22.0,
    )

    # 11 & 12. Hypertube Wall Hole + Tube Floor Hole Mid + Composite Tube Floor Hole Icon
    tube_hole_ucx = [("UCX_SM_FF_TubeWallHole_01", (0.0, -0.90, 0.14), (1.16, 0.26, 0.38)), ("UCX_SM_FF_TubeWallHole_02", (0.0, 0.90, 0.14), (1.16, 0.26, 0.38))]
    sc.add_perimeter_ring_ucx(tube_hole_ucx, "SM_FF_TubeWallHole", (0.0, 0.0, 1.00), "X", 0.80, 1.04, 1.18, start_idx=3)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_TubeWallHole",
        _build_tube_wall_hole,
        tube_hole_ucx,
        icon_name="T_Icon_TubeWallHole",
        qa_name="SM_FF_TubeWallHole",
        az_deg=-38.0,
        el_deg=22.0,
    )

    tube_mid_ucx: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
    sc.add_perimeter_ring_ucx(tube_mid_ucx, "SM_FF_TubeFloorHole_Mid", (0.50, 0.0, 0.0), "X", 0.70, 0.796, 1.00, start_idx=1)
    sc.export_shop_mesh(WAVE, "SM_FF_TubeFloorHole_Mid", _build_tube_floor_hole_mid, tube_mid_ucx)

    sc.render_composite_shop_icon(
        "T_Icon_TubeFloorHole",
        "SM_FF_TubeFloorHole",
        [
            (_build_tube_wall_hole, (-1.00, 0.0, 0.0), (0.0, 90.0, 0.0)),
            (_build_tube_floor_hole_mid, (0.0, 0.0, 0.0), (0.0, 90.0, 0.0)),
        ],
        az_deg=-42.0,
        el_deg=28.0,
    )
    print("[WAVE S1 COMPLETE] 12 meshes + 11 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
