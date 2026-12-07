#!/usr/bin/env python3
"""
Wave S5a Procedural Generator — Fences/Railings (4), Masonry Barriers (4) & Framework Foundations/Ramp (4).

Generates 12 FBX/Blend meshes + 12 icon pairs + QA contact sheets under:
  assets/blender/shop/s5a/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_structural_a.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "s5a"


def _build_fence_wood_iron(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Fence_WoodIron (Fence_01): X=[-0.108..0.171], Y=[-4..4], Z=[0..1.134]."""
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("FWI_TopRail", mp.bm_box((0.02, 0.0, 1.04), (0.14, 7.92, 0.10)), oak, col, 0.008))
    parts.append(sc.part("FWI_MidRail", mp.bm_box((0.02, 0.0, 0.54), (0.10, 7.92, 0.08)), iron, col, 0.006))
    parts.append(sc.part("FWI_KickCurb", mp.bm_box((0.02, 0.0, 0.09), (0.22, 7.96, 0.18)), stone, col, 0.01))
    for i, py in enumerate((-3.90, -1.95, 0.0, 1.95, 3.90)):
        parts.append(sc.part(f"FWI_Post_{i}", mp.bm_box((0.02, py, 0.56), (0.18, 0.18, 1.12)), stone, col, 0.01))
        parts.append(sc.part(f"FWI_Finial_{i}", mp.bm_cylinder((0.02, py, 1.12), 0.075, 0.06, 8, "Z"), brass, col, bevel=0.0))
    for k in range(16):
        py = -3.65 + k * (7.30 / 15.0)
        if abs(py) < 0.12 or abs(abs(py) - 1.95) < 0.12:
            continue
        parts.append(sc.part(f"FWI_Picket_{k}", mp.bm_box((0.02, py, 0.58), (0.045, 0.045, 0.88)), iron, col, 0.004))
    return parts


def _build_railing_wrought_iron(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Railing_WroughtIron (SM_Railing_01): X=[-0.114..0.114], Y=[-2..2], Z=[-0.181..1.099]."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("RWI_BasePlate", mp.bm_box((0.0, 0.0, -0.09), (0.21, 3.98, 0.17)), iron, col, 0.008))
    parts.append(sc.part("RWI_Handrail", mp.bm_box((0.0, 0.0, 1.04), (0.14, 3.98, 0.10)), oak, col, 0.008))
    parts.append(sc.part("RWI_MidRail", mp.bm_box((0.0, 0.0, 0.52), (0.08, 3.94, 0.07)), iron, col, 0.006))
    for i, py in enumerate((-1.91, -0.64, 0.64, 1.91)):
        parts.append(sc.part(f"RWI_Post_{i}", mp.bm_box((0.0, py, 0.48), (0.12, 0.12, 1.08)), iron, col, 0.008))
        if i in (0, 3):
            parts.append(sc.part(f"RWI_Knob_{i}", mp.bm_cylinder((0.0, py, 1.115), 0.08, 0.055, 8, "Z"), brass, col, bevel=0.0))
    for k in range(9):
        py = -1.60 + k * 0.40
        if abs(abs(py) - 0.64) < 0.08:
            continue
        parts.append(sc.part(f"RWI_Bar_{k}", mp.bm_box((0.0, py, 0.50), (0.04, 0.04, 0.94)), iron, col, 0.004))
    return parts


def _build_palisade_canvas(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_TimberPalisade_Canvas (SM_TarpFence_01): X=[-0.25..0.25], Y=[-2..2], Z=[0..2.007]."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    canvas = mats["M_FF_SailCanvas"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("TPC_CanvasSheet", mp.bm_box((0.0, 0.0, 1.02), (0.09, 3.60, 1.56)), canvas, col, 0.006))
    parts.append(sc.part("TPC_BaseBeam", mp.bm_box((0.0, 0.0, 0.14), (0.28, 3.54, 0.20)), oak, col, 0.012))
    parts.append(sc.part("TPC_TopBeam", mp.bm_box((0.0, 0.0, 1.86), (0.26, 3.54, 0.20)), oak, col, 0.012))
    for i, py in enumerate((-1.88, 0.0, 1.88)):
        parts.append(sc.part(f"TPC_Post_{i}", mp.bm_box((0.0, py, 1.00), (0.28, 0.22, 1.98)), oak, col, 0.012))
        parts.append(sc.part(f"TPC_PostShoe_{i}", mp.bm_box((0.0, py, 0.14), (0.38, 0.28, 0.28)), iron, col, 0.008))
        parts.append(sc.part(f"TPC_Finial_{i}", mp.bm_cylinder((0.0, py, 2.02), 0.11, 0.06, 8, "Z"), brass, col, bevel=0.0))
    return parts


def _build_iron_lattice_fence(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronLatticeFence (SM_TarpFence_02): X=[-0.25..0.25], Y=[-2..2], Z=[0..2.007]."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("ILF_StoneCurb", mp.bm_box((0.0, 0.0, 0.14), (0.38, 3.98, 0.28)), stone, col, 0.012))
    parts.append(sc.part("ILF_TopRail", mp.bm_box((0.0, 0.0, 1.84), (0.18, 3.56, 0.14)), iron, col, 0.008))
    parts.append(sc.part("ILF_MidRail", mp.bm_box((0.0, 0.0, 1.02), (0.14, 3.56, 0.10)), iron, col, 0.006))
    for i, py in enumerate((-1.88, 0.0, 1.88)):
        parts.append(sc.part(f"ILF_Pillar_{i}", mp.bm_box((0.0, py, 1.12), (0.28, 0.22, 1.68)), iron, col, 0.01))
        parts.append(sc.part(f"ILF_Cap_{i}", mp.bm_cylinder((0.0, py, 1.99), 0.12, 0.07, 8, "Z"), brass, col, bevel=0.0))
    for k in range(11):
        py = -1.60 + k * 0.32
        if abs(py) < 0.12:
            continue
        parts.append(sc.part(f"ILF_Bar_{k}", mp.bm_box((0.0, py, 1.08), (0.06, 0.06, 1.62)), iron, col, 0.005))
        parts.append(sc.part(f"ILF_Tip_{k}", mp.bm_cylinder((0.0, py, 1.95), 0.045, 0.11, 6, "Z", radius2=0.008), brass, col, bevel=0.0))
    return parts


def _build_stone_road_barrier(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_StoneRoadBarrier (SM_Barrier_01): X=[-2..2], Y=[-0.30..0.30], Z=[0..0.96] (extends along X!)."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("SRB_Plinth", mp.bm_frustum(0.0, 0.30, 1.98, 0.295, 1.94, 0.24), basalt, col, 0.012))
    parts.append(sc.part("SRB_Body", mp.bm_frustum(0.30, 0.95, 1.94, 0.24, 1.88, 0.15), stone, col, 0.014))
    for sx in (-1.30, 0.0, 1.30):
        bm_b = mp.bm_frustum(0.02, 0.96, 0.075, 0.298, 0.075, 0.165)
        bmesh.ops.translate(bm_b, vec=(sx, 0.0, 0.0), verts=bm_b.verts)
        parts.append(sc.part(f"SRB_Strap_{sx}", bm_b, iron, col, 0.006))
    for sx in (-1.30, 1.30):
        for sy in (-0.19, 0.19):
            parts.append(sc.part(f"SRB_Marker_{sx}_{sy}", mp.bm_box((sx, sy, 0.72), (0.18, 0.05, 0.09)), ember, col, 0.003))
    return parts


def _build_masonry_barrier(tall: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_LowMasonryBarrier (H=1m) / SM_FF_TallBattlementBarrier (H=2m): X=[-0.35..0.35], Y=[-2..2], extends along Y."""
    stone = mats["M_FF_DressedStoneWall"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("MB_Plinth", mp.bm_box((0.0, 0.0, 0.16), (0.68, 3.98, 0.32)), brick, col, 0.014))
    if not tall:
        parts.append(sc.part("MB_Wall", mp.bm_box((0.0, 0.0, 0.58), (0.58, 3.94, 0.56)), stone, col, 0.014))
        parts.append(sc.part("MB_Coping", mp.bm_box((0.0, 0.0, 0.92), (0.66, 3.98, 0.14)), brass, col, 0.012))
        for sy in (-1.30, 0.0, 1.30):
            parts.append(sc.part(f"MB_Clamp_{sy}", mp.bm_box((0.0, sy, 0.52), (0.64, 0.14, 0.74)), iron, col, 0.006))
    else:
        parts.append(sc.part("MB_LowerWall", mp.bm_box((0.0, 0.0, 0.92), (0.60, 3.94, 1.24)), stone, col, 0.014))
        parts.append(sc.part("MB_CourseBand", mp.bm_box((0.0, 0.0, 1.56), (0.66, 3.98, 0.14)), iron, col, 0.01))
        # 3 crenellated merlons on top Z=[1.62..1.99]
        for i, my in enumerate((-1.42, 0.0, 1.42)):
            parts.append(sc.part(f"MB_Merlon_{i}", mp.bm_box((0.0, my, 1.80), (0.62, 0.92, 0.38)), stone, col, 0.012))
            parts.append(sc.part(f"MB_MerlonCap_{i}", mp.bm_box((0.0, my, 1.97), (0.66, 0.96, 0.07)), brass, col, 0.006))
    return parts


def _build_stone_corner_bollard(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_StoneCornerBollard (SM_CornerBlock_01): X/Y=[-0.543..0.543], Z=[-0.005..1.036]."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("SCB_Base", mp.bm_box((0.0, 0.0, 0.16), (1.06, 1.06, 0.32)), basalt, col, 0.014),
        sc.part("SCB_Block", mp.bm_box((0.0, 0.0, 0.62), (0.94, 0.94, 0.62)), stone, col, 0.014),
        sc.part("SCB_IronBand", mp.bm_box((0.0, 0.0, 0.62), (0.98, 0.98, 0.12)), iron, col, 0.008),
        sc.part("SCB_CapBase", mp.bm_box((0.0, 0.0, 0.94), (0.98, 0.98, 0.06)), iron, col, 0.008),
        sc.part("SCB_TopCap", mp.bm_cylinder((0.0, 0.0, 1.00), 0.45, 0.11, 8, "Z", radius2=0.33), brass, col, bevel=0.0),
    ]


def _build_frame_floor_flat(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_FrameFloor_Flat (SM_FrameFoundation_01): X/Y=[-4.02..4.02], Z=[-0.03..0.37]; open structural iron lattice."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    for sy in (-3.88, 3.88):
        parts.append(sc.part(f"FFF_OuterY_{sy}", mp.bm_box((0.0, sy, 0.17), (7.98, 0.24, 0.38)), iron, col, 0.01))
    for sx in (-3.88, 3.88):
        parts.append(sc.part(f"FFF_OuterX_{sx}", mp.bm_box((sx, 0.0, 0.17), (0.24, 7.52, 0.38)), iron, col, 0.01))
    # Internal structural oak-and-iron grid joists at -2, 0, +2m
    for k, off in enumerate((-2.0, 0.0, 2.0)):
        parts.append(sc.part(f"FFF_GridX_{k}", mp.bm_box((off, 0.0, 0.17), (0.16, 7.52, 0.28)), oak, col, 0.008))
        parts.append(sc.part(f"FFF_GridY_{k}", mp.bm_box((0.0, off, 0.17), (7.52, 0.16, 0.34)), iron, col, 0.008))
    for sx in (-3.86, 3.86):
        for sy in (-3.86, 3.86):
            parts.append(sc.part(f"FFF_CornerGusset_{sx}_{sy}", mp.bm_box((sx, sy, 0.17), (0.34, 0.34, 0.40)), brass, col, 0.008))
    return parts


def _build_frame_foundation_4m(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_FrameFoundation_4m (SM_FoundationFrame_01): X/Y=[-4.02..4.02], Z=[0..4]; open iron-timber truss block."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    for sx in (-3.84, 3.84):
        for sy in (-3.84, 3.84):
            parts.append(sc.part(f"FF4_Col_{sx}_{sy}", mp.bm_box((sx, sy, 1.97), (0.34, 0.34, 3.94)), iron, col, 0.012))
            parts.append(sc.part(f"FF4_Cap_{sx}_{sy}", mp.bm_box((sx, sy, 3.89), (0.39, 0.39, 0.22)), brass, col, 0.008))
    for sz in (0.16, 3.84):
        for sy in (-3.84, 3.84):
            parts.append(sc.part(f"FF4_BeamX_{sz}_{sy}", mp.bm_box((0.0, sy, sz), (7.36, 0.28, 0.30)), oak, col, 0.01))
        for sx in (-3.84, 3.84):
            parts.append(sc.part(f"FF4_BeamY_{sz}_{sx}", mp.bm_box((sx, 0.0, sz), (0.28, 7.36, 0.30)), oak, col, 0.01))
    # X-diagonals on all 4 vertical faces leaving middle core walkable/clear
    for sy in (-3.84, 3.84):
        parts.append(sc.part(f"FF4_DiagXA_{sy}", mp.bm_beam((-3.74, sy, 0.22), (3.74, sy, 3.78), 0.16, 0.16), iron, col, 0.008))
        parts.append(sc.part(f"FF4_DiagXB_{sy}", mp.bm_beam((3.74, sy, 0.22), (-3.74, sy, 3.78), 0.16, 0.16), iron, col, 0.008))
    for sx in (-3.84, 3.84):
        parts.append(sc.part(f"FF4_DiagYA_{sx}", mp.bm_beam((sx, -3.74, 0.22), (sx, 3.74, 3.78), 0.16, 0.16), iron, col, 0.008))
        parts.append(sc.part(f"FF4_DiagYB_{sx}", mp.bm_beam((sx, 3.74, 0.22), (sx, -3.74, 3.78), 0.16, 0.16), iron, col, 0.008))
    return parts


def _build_skylight_foundation(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_SkylightFoundation (SM_FoundationGlass_01): X/Y=[-4..4], Z=[0..1]; coffered iron/stone skylight glass deck."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []

    for sy in (-3.65, 3.65):
        parts.append(sc.part(f"SKF_BorderY_{sy}", mp.bm_box((0.0, sy, 0.50), (7.98, 0.68, 0.99)), stone, col, 0.016))
    for sx in (-3.65, 3.65):
        parts.append(sc.part(f"SKF_BorderX_{sx}", mp.bm_box((sx, 0.0, 0.50), (0.68, 6.62, 0.99)), stone, col, 0.016))
    # Forged-iron inner glazing rabbet framing the recessed glass deck
    for sy in (-3.28, 3.28):
        parts.append(sc.part(f"SKF_RabbetY_{sy}", mp.bm_box((0.0, sy, 0.910), (6.64, 0.08, 0.06)), iron, col, 0.005))
    for sx in (-3.28, 3.28):
        parts.append(sc.part(f"SKF_RabbetX_{sx}", mp.bm_box((sx, 0.0, 0.910), (0.08, 6.48, 0.06)), iron, col, 0.005))
    # Single clean planar architectural glass sheet (Two-Sided MI_GlassBuilding; readable above and below)
    parts.append(sc.part("SKF_GlassPane", sc.bm_glass_sheet((0.0, 0.0, 0.945), 6.66, 6.66, "Z", (2.0, 2.0)), glass, col, bevel=0.0, smooth=False))
    for off in (-1.65, 0.0, 1.65):
        parts.append(sc.part(f"SKF_MullionX_{off}", mp.bm_box((off, 0.0, 0.80), (0.14, 6.62, 0.24)), iron, col, 0.008))
        parts.append(sc.part(f"SKF_MullionY_{off}", mp.bm_box((0.0, off, 0.78), (6.62, 0.12, 0.20)), brass, col, 0.006))
    for ix in (-1.65, 0.0, 1.65):
        for iy in (-1.65, 0.0, 1.65):
            parts.append(sc.part(f"SKF_Rosette_{ix}_{iy}", mp.bm_box((ix, iy, 0.920), (0.24, 0.24, 0.024)), brass, col, 0.004))
    return parts


def _build_frame_ramp_4m(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_FrameRamp_4m (SM_FrameRamp_01): X/Y=[-4..4], Z=[0..4]; HIGH -X (Z=4.0m), LOW +X (Z=0.0m)."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Open-truss timber/iron lattice deck sloping down from X=-4 (Z=4) to X=+4 (Z=0)
    parts.append(sc.part("FR4_EndWallHigh", mp.bm_box((-3.84, 0.0, 2.00), (0.30, 7.96, 3.98)), iron, col, 0.012))
    for sy in (-3.84, 3.84):
        parts.append(sc.part(f"FR4_SlopeStringer_{sy}", mp.bm_beam((-3.88, sy, 3.88), (3.92, sy, 0.14), 0.30, 0.34), iron, col, 0.01))
        parts.append(sc.part(f"FR4_BaseRunner_{sy}", mp.bm_box((0.0, sy, 0.14), (7.64, 0.28, 0.28)), iron, col, 0.01))
    # Cross slats forming walkable/look-through grid along the sloped deck
    for i in range(9):
        fx = -3.8 + i * (7.6 / 8.0)
        fz = 4.0 * (4.0 - fx) / 8.0
        parts.append(sc.part(f"FR4_CrossRung_{i}", mp.bm_box((fx, 0.0, max(fz - 0.12, 0.12)), (0.24, 7.38, 0.22)), oak, col, 0.008))
    # Longitudinal mid-slope stringers
    for sy in (-1.90, 0.0, 1.90):
        parts.append(sc.part(f"FR4_MidStringer_{sy}", mp.bm_beam((-3.84, sy, 3.86), (3.88, sy, 0.12), 0.18, 0.22), brass, col, 0.008))
    return parts


def _make_sloped_railing_ucx(
    run_axis: str,
    height_m: float,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    dz_bot: float,
    dz_top: float,
) -> bmesh.types.BMesh:
    """Create a closed 8-vertex sloped hexahedron UCX hull aligned with the ramp deck."""
    ax = run_axis.upper()

    def z_deck(x: float, y: float) -> float:
        s = x if ax == "X" else y
        return height_m * (4.0 - s) / 8.0

    bm = bmesh.new()
    bot = [
        bm.verts.new((x0, y0, z_deck(x0, y0) + dz_bot)),
        bm.verts.new((x1, y0, z_deck(x1, y0) + dz_bot)),
        bm.verts.new((x1, y1, z_deck(x1, y1) + dz_bot)),
        bm.verts.new((x0, y1, z_deck(x0, y1) + dz_bot)),
    ]
    top = [
        bm.verts.new((x0, y0, z_deck(x0, y0) + dz_top)),
        bm.verts.new((x1, y0, z_deck(x1, y0) + dz_top)),
        bm.verts.new((x1, y1, z_deck(x1, y1) + dz_top)),
        bm.verts.new((x0, y1, z_deck(x0, y1) + dz_top)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_fence_ramp(
    height_m: float,
    left: bool,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Sloped Timber & Iron Fence matching SM_Industrial_Railing_Ramp_{1m,2m,4m}{,_Left}: runs X=[-4..4], high -X -> low +X."""
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    yc = -0.064 if left else 0.032

    def z_deck(x: float) -> float:
        return height_m * (4.0 - x) / 8.0

    # Sloped Dressed Stone kick curb (top at z_deck + 0.18, bottom at z_deck - 0.01)
    parts.append(
        sc.part(
            "FR_KickCurb",
            sc.bm_sloped_quad(-3.98, 3.98, yc - 0.10, yc + 0.10, z_deck(-3.98) + 0.18, z_deck(3.98) + 0.18, z_deck(3.98) + 0.18, z_deck(-3.98) + 0.18, 0.19),
            stone,
            col,
            0.01,
        )
    )
    # Warm Oak top handrail & Wrought-Iron mid rail (XZ-plane bm_beam: width_x=vertical, width_y=lateral Y)
    parts.append(sc.part("FR_TopRail", mp.bm_beam((-3.94, yc, z_deck(-3.94) + 1.04), (3.94, yc, z_deck(3.94) + 1.04), 0.10, 0.14), oak, col, 0.008))
    parts.append(sc.part("FR_MidRail", mp.bm_beam((-3.90, yc, z_deck(-3.90) + 0.54), (3.90, yc, z_deck(3.90) + 0.54), 0.075, 0.09), iron, col, 0.006))

    post_xs = (-3.90, -1.95, 0.0, 1.95, 3.90)
    for i, px in enumerate(post_xs):
        zd = z_deck(px)
        z_bot = max(zd - 0.06, -0.005)
        z_top = zd + 1.12
        parts.append(sc.part(f"FR_Post_{i}", mp.bm_box((px, yc, 0.5 * (z_bot + z_top)), (0.18, 0.18, z_top - z_bot)), stone, col, 0.01))
        parts.append(sc.part(f"FR_PostCollar_{i}", mp.bm_box((px, yc, zd + 0.18), (0.205, 0.205, 0.075)), iron, col, 0.005))
        parts.append(sc.part(f"FR_Finial_{i}", mp.bm_cylinder((px, yc, zd + 1.135), 0.075, 0.06, 8, "Z"), brass, col, bevel=0.0))

    picket_idx = 0
    for xa, xb in zip(post_xs[:-1], post_xs[1:]):
        for frac in (0.25, 0.50, 0.75):
            px = xa + frac * (xb - xa)
            zd = z_deck(px)
            parts.append(sc.part(f"FR_Picket_{picket_idx}", mp.bm_box((px, yc, zd + 0.585), (0.045, 0.045, 0.89)), iron, col, 0.004))
            parts.append(sc.part(f"FR_RivetCollar_{picket_idx}", mp.bm_box((px, yc, zd + 0.54), (0.065, 0.065, 0.055)), iron, col, 0.003))
            picket_idx += 1
    return parts


def _build_railing_ramp(
    height_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Sloped Wrought-Iron Guard Railing matching SM_RailingRamp_8x{1,2,4}_01: runs Y=[-4..4], high -Y -> low +Y."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    def z_deck(y: float) -> float:
        return height_m * (4.0 - y) / 8.0

    # Sloped Wrought-Iron base plate skirt (top at z_deck, bottom at z_deck - 0.19)
    parts.append(
        sc.part(
            "RR_BasePlate",
            sc.bm_sloped_quad(-0.105, 0.105, -3.99, 3.99, z_deck(-3.99), z_deck(-3.99), z_deck(3.99), z_deck(3.99), 0.19),
            iron,
            col,
            0.008,
        )
    )
    # Warm Oak top handrail & Wrought-Iron mid rail (bm_beam tracks Z along slope, X toward World +Z -> width_x=vertical, width_y=lateral X)
    parts.append(sc.part("RR_Handrail", mp.bm_beam((0.0, -3.98, z_deck(-3.98) + 1.03), (0.0, 3.98, z_deck(3.98) + 1.03), 0.10, 0.14), oak, col, 0.008))
    parts.append(sc.part("RR_MidRail", mp.bm_beam((0.0, -3.94, z_deck(-3.94) + 0.52), (0.0, 3.94, z_deck(3.94) + 0.52), 0.07, 0.08), iron, col, 0.006))

    post_ys = (-3.91, -1.955, 0.0, 1.955, 3.91)
    for i, py in enumerate(post_ys):
        zd = z_deck(py)
        z_bot = zd - 0.16
        z_top = zd + 1.01
        parts.append(sc.part(f"RR_Post_{i}", mp.bm_box((0.0, py, 0.5 * (z_bot + z_top)), (0.12, 0.12, z_top - z_bot)), iron, col, 0.008))
        if i in (0, 4):
            parts.append(sc.part(f"RR_Knob_{i}", mp.bm_cylinder((0.0, py, zd + 1.11), 0.075, 0.055, 8, "Z"), brass, col, bevel=0.0))
        else:
            parts.append(sc.part(f"RR_MidCollar_{i}", mp.bm_box((0.0, py, zd + 0.52), (0.14, 0.14, 0.045)), brass, col, 0.004))

    bar_idx = 0
    for ya, yb in zip(post_ys[:-1], post_ys[1:]):
        for frac in (0.20, 0.40, 0.60, 0.80):
            py = ya + frac * (yb - ya)
            zd = z_deck(py)
            parts.append(sc.part(f"RR_Bar_{bar_idx}", mp.bm_box((0.0, py, zd + 0.495), (0.04, 0.04, 1.03)), iron, col, 0.004))
            bar_idx += 1
    return parts


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = ""
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 < len(argv):
            only = argv[idx + 1].strip().lower()

    if not only:
        # 1-4. Fences & Railings
        sc.export_shop_mesh(WAVE, "SM_FF_Fence_WoodIron", _build_fence_wood_iron, [("UCX_SM_FF_Fence_WoodIron_01", (0.02, 0.0, 0.56), (0.24, 7.96, 1.12))], icon_name="T_Icon_Fence_WoodIron", qa_name="SM_FF_Fence_WoodIron", az_deg=-34.0, el_deg=18.0)
        sc.export_shop_mesh(WAVE, "SM_FF_Railing_WroughtIron", _build_railing_wrought_iron, [("UCX_SM_FF_Railing_WroughtIron_01", (0.0, 0.0, 0.46), (0.20, 3.98, 1.24))], icon_name="T_Icon_Railing_WroughtIron", qa_name="SM_FF_Railing_WroughtIron", az_deg=-36.0, el_deg=18.0)
        sc.export_shop_mesh(WAVE, "SM_FF_TimberPalisade_Canvas", _build_palisade_canvas, [("UCX_SM_FF_TimberPalisade_Canvas_01", (0.0, 0.0, 1.00), (0.36, 3.98, 2.00))], icon_name="T_Icon_TimberPalisade_Canvas", qa_name="SM_FF_TimberPalisade_Canvas", az_deg=-34.0, el_deg=18.0)
        sc.export_shop_mesh(WAVE, "SM_FF_IronLatticeFence", _build_iron_lattice_fence, [("UCX_SM_FF_IronLatticeFence_01", (0.0, 0.0, 1.00), (0.36, 3.98, 2.00))], icon_name="T_Icon_IronLatticeFence", qa_name="SM_FF_IronLatticeFence", az_deg=-34.0, el_deg=18.0)

        # 5-8. Barriers & Corner Bollard
        sc.export_shop_mesh(WAVE, "SM_FF_StoneRoadBarrier", _build_stone_road_barrier, [("UCX_SM_FF_StoneRoadBarrier_01", (0.0, 0.0, 0.48), (3.98, 0.58, 0.96))], icon_name="T_Icon_StoneRoadBarrier", qa_name="SM_FF_StoneRoadBarrier", az_deg=-48.0, el_deg=22.0)
        sc.export_shop_mesh(WAVE, "SM_FF_LowMasonryBarrier", lambda m, c: _build_masonry_barrier(False, m, c), [("UCX_SM_FF_LowMasonryBarrier_01", (0.0, 0.0, 0.50), (0.68, 3.98, 1.00))], icon_name="T_Icon_LowMasonryBarrier", qa_name="SM_FF_LowMasonryBarrier", az_deg=-36.0, el_deg=20.0)
        sc.export_shop_mesh(WAVE, "SM_FF_TallBattlementBarrier", lambda m, c: _build_masonry_barrier(True, m, c), [("UCX_SM_FF_TallBattlementBarrier_01", (0.0, 0.0, 1.00), (0.68, 3.98, 2.00))], icon_name="T_Icon_TallBattlementBarrier", qa_name="SM_FF_TallBattlementBarrier", az_deg=-36.0, el_deg=18.0)
        sc.export_shop_mesh(WAVE, "SM_FF_StoneCornerBollard", _build_stone_corner_bollard, [("UCX_SM_FF_StoneCornerBollard_01", (0.0, 0.0, 0.51), (1.06, 1.06, 1.03))], icon_name="T_Icon_StoneCornerBollard", qa_name="SM_FF_StoneCornerBollard")

        # 9-12. Framework Foundations, Skylight & Ramp
        sc.export_shop_mesh(WAVE, "SM_FF_FrameFloor_Flat", _build_frame_floor_flat, [("UCX_SM_FF_FrameFloor_Flat_01", (0.0, 0.0, 0.17), (8.00, 8.00, 0.38))], icon_name="T_Icon_FrameFloor_Flat", qa_name="SM_FF_FrameFloor_Flat", tri_budget=8000, el_deg=28.0)
        ff4_ucx = [
            ("UCX_SM_FF_FrameFoundation_4m_01", (0.0, 0.0, 0.16), (8.00, 8.00, 0.32)),
            ("UCX_SM_FF_FrameFoundation_4m_02", (0.0, 0.0, 3.84), (8.00, 8.00, 0.32)),
            ("UCX_SM_FF_FrameFoundation_4m_03", (-3.84, -3.84, 2.00), (0.36, 0.36, 4.00)),
            ("UCX_SM_FF_FrameFoundation_4m_04", (3.84, -3.84, 2.00), (0.36, 0.36, 4.00)),
            ("UCX_SM_FF_FrameFoundation_4m_05", (-3.84, 3.84, 2.00), (0.36, 0.36, 4.00)),
            ("UCX_SM_FF_FrameFoundation_4m_06", (3.84, 3.84, 2.00), (0.36, 0.36, 4.00)),
        ]
        sc.export_shop_mesh(WAVE, "SM_FF_FrameFoundation_4m", _build_frame_foundation_4m, ff4_ucx, icon_name="T_Icon_FrameFoundation_4m", qa_name="SM_FF_FrameFoundation_4m", tri_budget=8000, el_deg=22.0)

    if not only or only == "skylight":
        sc.export_shop_mesh(WAVE, "SM_FF_SkylightFoundation", _build_skylight_foundation, [("UCX_SM_FF_SkylightFoundation_01", (0.0, 0.0, 0.50), (8.00, 8.00, 1.00))], icon_name="T_Icon_SkylightFoundation", qa_name="SM_FF_SkylightFoundation", tri_budget=8000, el_deg=28.0)

    if not only:
        fr_ucx = [
            (f"UCX_SM_FF_FrameRamp_4m_{i+1:02d}", (-3.5 + i * 1.0, 0.0, 3.60 - i * 0.50), (1.02, 7.98, 0.34))
            for i in range(8)
        ]
        sc.export_shop_mesh(WAVE, "SM_FF_FrameRamp_4m", _build_frame_ramp_4m, fr_ucx, icon_name="T_Icon_FrameRamp_4m", qa_name="SM_FF_FrameRamp_4m", tri_budget=8000, az_deg=-38.0, el_deg=22.0)

    if not only or only == "ramp_railings":
        for hm, tag in ((1.0, "8x1"), (2.0, "8x2"), (4.0, "8x4")):
            for left, side in ((False, "R"), (True, "L")):
                mname = f"SM_FF_FenceRamp_{tag}_{side}"
                yc = -0.064 if left else 0.032
                ucx_bm = _make_sloped_railing_ucx("X", hm, -3.98, 3.98, yc - 0.11, yc + 0.11, -0.01, 1.14)
                sc.export_shop_mesh(
                    WAVE,
                    mname,
                    lambda m, c, _h=hm, _l=left: _build_fence_ramp(_h, _l, m, c),
                    [],
                    ucx_bmeshes=[(f"UCX_{mname}_01", ucx_bm)],
                    icon_name=None,
                    qa_name=mname,
                    az_deg=-56.0,
                    el_deg=18.0,
                )
        for hm, tag in ((1.0, "8x1"), (2.0, "8x2"), (4.0, "8x4")):
            mname = f"SM_FF_RailingRamp_{tag}"
            ucx_bm = _make_sloped_railing_ucx("Y", hm, -0.11, 0.11, -3.99, 3.99, -0.19, 1.12)
            sc.export_shop_mesh(
                WAVE,
                mname,
                lambda m, c, _h=hm: _build_railing_ramp(_h, m, c),
                [],
                ucx_bmeshes=[(f"UCX_{mname}_01", ucx_bm)],
                icon_name=None,
                qa_name=mname,
                az_deg=-36.0,
                el_deg=18.0,
            )

    if not only:
        print("[WAVE S5a COMPLETE] 21 meshes + 12 icon pairs exported.")
    else:
        print(f"[WAVE S5a COMPLETE] Targeted export '{only}' finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
