#!/usr/bin/env python3
"""
Wave S5b Procedural Generator — Structural Pillars (9) & +Z-Aligned Beams/Chains/Connectors (11).

Generates 20 FBX/Blend meshes + 20 icon pairs + QA contact sheets under:
  assets/blender/shop/s5b/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_structural_b.py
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

WAVE = "s5b"


# ---------------------------------------------------------------------------
# 9 Structural Pillars
# ---------------------------------------------------------------------------


def _build_pillar_base_big(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PillarBase_Big (SM_Pillar_01): X/Y=[-4..4], Z=[0..4]."""
    basalt = mats["M_FF_DarkBasalt"]
    brick = mats["M_FF_CastleBrick"]
    stone = mats["M_FF_DressedStone"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("PBB_Plinth", mp.bm_box((0.0, 0.0, 0.45), (7.98, 7.98, 0.90)), basalt, col, 0.02),
        sc.part("PBB_Slope", mp.bm_frustum(0.88, 3.55, 3.85, 3.85, 2.25, 2.25), brick, col, 0.02),
        sc.part("PBB_Collar", mp.bm_box((0.0, 0.0, 3.76), (4.60, 4.60, 0.44)), stone, col, 0.016),
        sc.part("PBB_BrassTrim", mp.bm_box((0.0, 0.0, 3.94), (4.72, 4.72, 0.12)), brass, col, 0.008),
    ]


def _build_pillar_top_big(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PillarTop_Big (SM_Pillar_Top): X/Y=[-4..4], Z=[0..4]; corbel flares Z=0 -> Z=4."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("PTB_BaseCollar", mp.bm_box((0.0, 0.0, 0.24), (4.40, 4.40, 0.48)), iron, col, 0.016),
        sc.part("PTB_Corbel", mp.bm_frustum(0.46, 3.20, 2.15, 2.15, 3.85, 3.85), stone, col, 0.02),
        sc.part("PTB_Abacus", mp.bm_box((0.0, 0.0, 3.60), (7.98, 7.98, 0.80)), basalt, col, 0.02),
        sc.part("PTB_BrassBand", mp.bm_box((0.0, 0.0, 0.50), (4.54, 4.54, 0.14)), brass, col, 0.008),
    ]


def _build_pillar_shaft(size_xy: float, style: str, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build 4x4x4 or 2x2x4 vertical middle pillar shaft (iron / stone / frame)."""
    hs = size_xy * 0.5
    iron = mats["M_FF_WroughtIron"]
    stone = mats["M_FF_DressedStoneWall"]
    brick = mats["M_FF_CastleBrick"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    if style == "iron":
        parts.append(sc.part("PS_Core", mp.bm_box((0.0, 0.0, 2.0), (size_xy * 0.80, size_xy * 0.80, 3.94)), iron, col, 0.016))
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(sc.part(f"PS_Flange_{sx}_{sy}", mp.bm_box((sx * hs * 0.80, sy * hs * 0.80, 2.0), (size_xy * 0.20, size_xy * 0.20, 4.00)), iron, col, 0.01))
        for z_ring in (0.14, 2.00, 3.86):
            parts.append(sc.part(f"PS_Band_{z_ring}", mp.bm_box((0.0, 0.0, z_ring), (size_xy * 0.90, size_xy * 0.90, 0.18)), brass, col, 0.008))
    elif style == "stone":
        parts.append(sc.part("PS_Base", mp.bm_box((0.0, 0.0, 0.40), (size_xy * 0.96, size_xy * 0.96, 0.80)), brick, col, 0.016))
        parts.append(sc.part("PS_Ashlar", mp.bm_box((0.0, 0.0, 2.20), (size_xy * 0.90, size_xy * 0.90, 2.84)), stone, col, 0.016))
        parts.append(sc.part("PS_Capital", mp.bm_box((0.0, 0.0, 3.80), (size_xy * 0.96, size_xy * 0.96, 0.40)), iron, col, 0.014))
        parts.append(sc.part("PS_MidStrut", mp.bm_box((0.0, 0.0, 2.00), (size_xy * 0.94, size_xy * 0.94, 0.16)), brass, col, 0.008))
    else:  # frame
        pw = max(size_xy * 0.12, 0.22)
        off = hs - pw * 0.5
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(sc.part(f"PS_Post_{sx}_{sy}", mp.bm_box((sx * off, sy * off, 2.0), (pw, pw, 4.00)), iron, col, 0.01))
        for sz in (0.14, 2.00, 3.86):
            parts.append(sc.part(f"PS_Collar_{sz}", mp.bm_box((0.0, 0.0, sz), (size_xy * 0.98, size_xy * 0.98, 0.26)), oak if sz == 2.0 else brass, col, 0.008))
        for sy in (-off, off):
            parts.append(sc.part(f"PS_BraceX1_{sy}", mp.bm_beam((-off, sy, 0.22), (off, sy, 3.78), pw * 0.55, pw * 0.55), iron, col, 0.008))
            parts.append(sc.part(f"PS_BraceX2_{sy}", mp.bm_beam((off, sy, 0.22), (-off, sy, 3.78), pw * 0.55, pw * 0.55), iron, col, 0.008))
        for sx in (-off, off):
            parts.append(sc.part(f"PS_BraceY1_{sx}", mp.bm_beam((sx, -off, 0.22), (sx, off, 3.78), pw * 0.55, pw * 0.55), iron, col, 0.008))
            parts.append(sc.part(f"PS_BraceY2_{sx}", mp.bm_beam((sx, off, 0.22), (sx, -off, 3.78), pw * 0.55, pw * 0.55), iron, col, 0.008))
    return parts


def _build_pillar_base_small(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_PillarBase_Small (SM_SmallPillarbase_01): X/Y=[-2..2], Z=[0..2]."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("PBS_Plinth", mp.bm_box((0.0, 0.0, 0.28), (3.96, 3.96, 0.56)), basalt, col, 0.018),
        sc.part("PBS_Cone", mp.bm_frustum(0.54, 1.72, 1.90, 1.90, 1.12, 1.12), stone, col, 0.016),
        sc.part("PBS_Collar", mp.bm_box((0.0, 0.0, 1.86), (2.28, 2.28, 0.26)), brass, col, 0.01),
    ]


# ---------------------------------------------------------------------------
# 11 +Z-Aligned Beams, Chains & Connectors
# ---------------------------------------------------------------------------


def _build_beam_iron(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_Iron (SM_Beam_02): X=[-0.398..0.398], Y=[-0.5..0.5], Z=[0..4]; extends along +Z."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts = [
        sc.part("BI_Web", mp.bm_box((0.0, 0.0, 2.00), (0.18, 0.72, 3.98)), iron, col, 0.008),
        sc.part("BI_FlangeN", mp.bm_box((0.0, -0.42, 2.00), (0.78, 0.14, 3.98)), iron, col, 0.01),
        sc.part("BI_FlangeP", mp.bm_box((0.0, 0.42, 2.00), (0.78, 0.14, 3.98)), iron, col, 0.01),
    ]
    for z in (0.14, 1.34, 2.66, 3.86):
        parts.append(sc.part(f"BI_Stiff_{z}", mp.bm_box((0.0, 0.0, z), (0.76, 0.72, 0.14)), brass, col, 0.006))
    return parts


def _build_beam_timber(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_Timber (SM_BeamPainted_01): X/Y=[-0.5..0.5], Z=[0..4]; oak bridge beam along +Z."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts = [sc.part("BT_TimberCore", mp.bm_box((0.0, 0.0, 2.00), (0.94, 0.94, 3.98)), oak, col, 0.016)]
    for z in (0.16, 1.38, 2.62, 3.84):
        parts.append(sc.part(f"BT_IronCollar_{z}", mp.bm_box((0.0, 0.0, z), (0.99, 0.99, 0.18)), iron, col, 0.008))
    parts.append(sc.part("BT_MidBrass", mp.bm_box((0.0, 0.0, 2.00), (0.98, 0.98, 0.12)), brass, col, 0.006))
    return parts


def _build_beam_stone(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_Stone (SM_Beam_07): X/Y=[-0.5..0.5], Z=[0..1]."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    return [
        sc.part("BS_StoneBlock", mp.bm_box((0.0, 0.0, 0.50), (0.96, 0.96, 0.99)), stone, col, 0.016),
        sc.part("BS_Band", mp.bm_box((0.0, 0.0, 0.50), (0.99, 0.99, 0.14)), iron, col, 0.008),
    ]


def _build_beam_cross_truss(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_CrossTruss (SM_Beam_01): X/Y=[-0.5..0.5], Z=[0..1]; open X-truss module along +Z."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []
    for sx in (-0.42, 0.42):
        for sy in (-0.42, 0.42):
            parts.append(sc.part(f"BCT_Chord_{sx}_{sy}", mp.bm_box((sx, sy, 0.50), (0.12, 0.12, 1.00)), iron, col, 0.008))
    for sz in (0.07, 0.93):
        parts.append(sc.part(f"BCT_Cap_{sz}", mp.bm_box((0.0, 0.0, sz), (0.992, 0.992, 0.10)), brass, col, 0.006))
    for sy in (-0.42, 0.42):
        parts.append(sc.part(f"BCT_DiagX1_{sy}", mp.bm_beam((-0.42, sy, 0.08), (0.42, sy, 0.92), 0.068, 0.068), iron, col, 0.005))
        parts.append(sc.part(f"BCT_DiagX2_{sy}", mp.bm_beam((0.42, sy, 0.08), (-0.42, sy, 0.92), 0.068, 0.068), iron, col, 0.005))
        parts.append(sc.part(f"BCT_XHub_{sy}", mp.bm_box((0.0, sy, 0.50), (0.13, 0.10, 0.13)), brass, col, 0.005))
    return parts


def _build_beam_forged_h(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_ForgedH (SM_Beam_04): X=[-0.398..0.398], Y=[-0.5..0.5], Z=[0..1]."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("BFH_Web", mp.bm_box((0.0, 0.0, 0.50), (0.18, 0.72, 1.00)), iron, col, 0.008),
        sc.part("BFH_FlN", mp.bm_box((0.0, -0.42, 0.50), (0.78, 0.14, 1.00)), iron, col, 0.008),
        sc.part("BFH_FlP", mp.bm_box((0.0, 0.42, 0.50), (0.78, 0.14, 1.00)), iron, col, 0.008),
        sc.part("BFH_Band", mp.bm_box((0.0, 0.0, 0.50), (0.76, 0.72, 0.14)), brass, col, 0.006),
    ]


def _build_beam_shelf_bracket(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_ShelfBracket (SM_Beam_05): X=[-0.396..0.396], Y=[-0.5..0.5], Z=[0..1]; C-channel oak-inlaid iron."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("BSB_Spine", mp.bm_box((0.0, -0.35, 0.50), (0.78, 0.24, 1.00)), iron, col, 0.008),
        sc.part("BSB_LipBot", mp.bm_box((-0.305, 0.125, 0.50), (0.145, 0.73, 0.99)), iron, col, 0.008),
        sc.part("BSB_LipTop", mp.bm_box((0.305, 0.125, 0.50), (0.145, 0.73, 0.99)), iron, col, 0.008),
        sc.part("BSB_OakBed", mp.bm_box((0.0, -0.09, 0.50), (0.44, 0.36, 0.98)), oak, col, 0.008),
        sc.part("BSB_Collar", mp.bm_box((0.0, -0.465, 0.50), (0.76, 0.05, 0.18)), brass, col, 0.005),
    ]


def _build_beam_chain(cluster: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Beam_IronChain (1 strand along +Z) / SM_FF_Beam_ChainBundle (3 strands along +Z)."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []
    offsets = [(0.0, 0.0)] if not cluster else [(-0.24, -0.22), (0.24, -0.22), (0.0, 0.24)]

    for si, (ox, oy) in enumerate(offsets):
        parts.append(sc.part(f"BC_CoreRod_{si}", mp.bm_cylinder((ox, oy, 0.50), 0.055, 1.00, 8, "Z"), iron, col, bevel=0.0))
        for li in range(4):
            cz = 0.125 + li * 0.25
            sx_l, sy_l = (0.34, 0.16) if li % 2 == 0 else (0.16, 0.34)
            parts.append(sc.part(f"BC_Link_{si}_{li}", mp.bm_box((ox, oy, cz), (sx_l * (0.72 if cluster else 1.0), sy_l * (0.72 if cluster else 1.0), 0.21)), brass if (li == 1 and not cluster) else iron, col, 0.012))
    if cluster:
        for z_c in (0.12, 0.88):
            parts.append(sc.part(f"BC_BundleCollar_{z_c}", mp.bm_box((0.0, 0.0, z_c), (0.82, 0.86, 0.14)), brass, col, 0.008))
    return parts


def _build_beam_connector(double: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_BeamConnector (+-0.55^3) / SM_FF_BeamConnector_Double (X=[-1.097..0.999], Y/Z=+-0.553)."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    cx = -0.05 if double else 0.0
    sx = 2.08 if double else 1.08
    parts = [
        sc.part("BConn_Core", mp.bm_box((cx, 0.0, 0.0), (sx, 1.06, 1.06)), iron, col, 0.014),
        sc.part("BConn_OakInlay", mp.bm_box((cx, 0.0, 0.0), (sx * 0.78, 1.085, 0.78)), oak, col, 0.01),
        sc.part("BConn_BrassBand", mp.bm_box((cx, 0.0, 0.0), (sx + 0.02, 0.24, 1.10)), brass, col, 0.008),
    ]
    return parts


def _build_beam_support(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_BeamSupport (SM_SmallestPillarBase_01): X/Y=[-1..1], Z=[0..0.596]."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("BSup_Plinth", mp.bm_box((0.0, 0.0, 0.16), (1.98, 1.98, 0.32)), basalt, col, 0.014),
        sc.part("BSup_Crown", mp.bm_frustum(0.30, 0.54, 0.88, 0.88, 0.58, 0.58), iron, col, 0.012),
        sc.part("BSup_Plate", mp.bm_box((0.0, 0.0, 0.56), (1.22, 1.22, 0.07)), brass, col, 0.006),
    ]


def main() -> int:
    # 1-9. Pillars
    sc.export_shop_mesh(WAVE, "SM_FF_PillarBase_Big", _build_pillar_base_big, [("UCX_SM_FF_PillarBase_Big_01", (0.0, 0.0, 2.00), (7.98, 7.98, 4.00))], icon_name="T_Icon_PillarBase_Big", qa_name="SM_FF_PillarBase_Big")
    sc.export_shop_mesh(WAVE, "SM_FF_PillarTop_Big", _build_pillar_top_big, [("UCX_SM_FF_PillarTop_Big_01", (0.0, 0.0, 2.00), (7.98, 7.98, 4.00))], icon_name="T_Icon_PillarTop_Big", qa_name="SM_FF_PillarTop_Big")
    for name, icon, sxy, st in (
        ("SM_FF_Pillar_Iron", "T_Icon_Pillar_Iron", 4.0, "iron"),
        ("SM_FF_Pillar_Stone", "T_Icon_Pillar_Stone", 4.0, "stone"),
        ("SM_FF_Pillar_Frame", "T_Icon_Pillar_Frame", 4.0, "frame"),
        ("SM_FF_SmallPillar_Iron", "T_Icon_SmallPillar_Iron", 2.0, "iron"),
        ("SM_FF_SmallPillar_Stone", "T_Icon_SmallPillar_Stone", 2.0, "stone"),
        ("SM_FF_SmallPillar_Frame", "T_Icon_SmallPillar_Frame", 2.0, "frame"),
    ):
        sc.export_shop_mesh(WAVE, name, lambda m, c, sz=sxy, style=st: _build_pillar_shaft(sz, style, m, c), [(f"UCX_{name}_01", (0.0, 0.0, 2.00), (sxy * 0.98, sxy * 0.98, 4.00))], icon_name=icon, qa_name=name)
    sc.export_shop_mesh(WAVE, "SM_FF_PillarBase_Small", _build_pillar_base_small, [("UCX_SM_FF_PillarBase_Small_01", (0.0, 0.0, 1.00), (3.96, 3.96, 2.00))], icon_name="T_Icon_PillarBase_Small", qa_name="SM_FF_PillarBase_Small")

    # 10-20. Beams, Chains & Connectors
    beam_specs = [
        ("SM_FF_Beam_Iron", "T_Icon_Beam_Iron", _build_beam_iron, (0.0, 0.0, 2.0), (0.80, 1.00, 4.00)),
        ("SM_FF_Beam_Timber", "T_Icon_Beam_Timber", _build_beam_timber, (0.0, 0.0, 2.0), (1.00, 1.00, 4.00)),
        ("SM_FF_Beam_Stone", "T_Icon_Beam_Stone", _build_beam_stone, (0.0, 0.0, 0.5), (1.00, 1.00, 1.00)),
        ("SM_FF_Beam_CrossTruss", "T_Icon_Beam_CrossTruss", _build_beam_cross_truss, (0.0, 0.0, 0.5), (1.00, 1.00, 1.00)),
        ("SM_FF_Beam_ForgedH", "T_Icon_Beam_ForgedH", _build_beam_forged_h, (0.0, 0.0, 0.5), (0.80, 1.00, 1.00)),
        ("SM_FF_Beam_ShelfBracket", "T_Icon_Beam_ShelfBracket", _build_beam_shelf_bracket, (0.0, 0.0, 0.5), (0.80, 1.00, 1.00)),
        ("SM_FF_Beam_IronChain", "T_Icon_Beam_IronChain", lambda m, c: _build_beam_chain(False, m, c), (0.0, 0.0, 0.5), (0.48, 0.48, 1.00)),
        ("SM_FF_Beam_ChainBundle", "T_Icon_Beam_ChainBundle", lambda m, c: _build_beam_chain(True, m, c), (0.0, 0.0, 0.5), (0.86, 0.94, 1.00)),
        ("SM_FF_BeamConnector", "T_Icon_BeamConnector", lambda m, c: _build_beam_connector(False, m, c), (0.0, 0.0, 0.0), (1.10, 1.10, 1.10)),
        ("SM_FF_BeamConnector_Double", "T_Icon_BeamConnector_Double", lambda m, c: _build_beam_connector(True, m, c), (-0.05, 0.0, 0.0), (2.08, 1.10, 1.10)),
        ("SM_FF_BeamSupport", "T_Icon_BeamSupport", _build_beam_support, (0.0, 0.0, 0.30), (1.98, 1.98, 0.60)),
    ]
    for name, icon, fn, uc, us in beam_specs:
        sc.export_shop_mesh(WAVE, name, fn, [(f"UCX_{name}_01", uc, us)], icon_name=icon, qa_name=name)

    print("[WAVE S5b COMPLETE] 20 meshes + 20 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
