#!/usr/bin/env python3
"""
Wave S4 Procedural Generator — Clockwork Iron Catwalks (6 shapes) & Clockwork Personnel Elevator (9 parts).

Generates 15 FBX/Blend meshes + 8 icon pairs + QA contact sheets under:
  assets/blender/shop/s4/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_traversal_elevator.py
"""

from __future__ import annotations

import argparse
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

WAVE = "s4"


# ---------------------------------------------------------------------------
# Catwalks (6 meshes + 6 icons) — exact vanilla offset coordinates!
# ---------------------------------------------------------------------------


def _add_flat_catwalk_deck(
    parts: list[bpy.types.Object],
    prefix: str,
    x_min: float,
    x_max: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    cx = 0.5 * (x_min + x_max)
    iron = mats["M_FF_WroughtIron"]
    planks = mats["M_FF_TimberPlanks"]
    brass = mats["M_FF_Brass"]

    # Main perimeter girder apron (Z=[-0.18..0.00]) + slatted oak walkway planks
    parts.append(sc.part(f"{prefix}_FrameX0", mp.bm_box((x_min + 0.09, 0.0, -0.09), (0.18, 3.98, 0.18)), iron, col, 0.008))
    parts.append(sc.part(f"{prefix}_FrameX1", mp.bm_box((x_max - 0.09, 0.0, -0.09), (0.18, 3.98, 0.18)), iron, col, 0.008))
    for sy in (-1.91, 1.91):
        parts.append(sc.part(f"{prefix}_SideBeam_{sy}", mp.bm_box((cx, sy, -0.09), (3.64, 0.18, 0.18)), iron, col, 0.008))
    # Cross joist under-ribs
    for fx in (-1.20, 0.0, 1.20):
        parts.append(sc.part(f"{prefix}_Joist_{fx}", mp.bm_box((cx + fx, 0.0, -0.14), (0.14, 3.64, 0.10)), brass, col, 0.006))
    parts.append(sc.part(f"{prefix}_DeckSurface", mp.bm_box((cx, 0.0, -0.045), (3.64, 3.64, 0.09)), planks, col, 0.008))


def _add_railing_run(
    parts: list[bpy.types.Object],
    prefix: str,
    p0: tuple[float, float],
    p1: tuple[float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    add_glow: bool = False,
) -> None:
    """Add an ornate wrought-iron + brass handrail along horizontal XY span p0->p1 at Z=0..1.09."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    oak = mats["M_FF_WarmOak"]
    x0, y0 = p0
    x1, y1 = p1
    parts.append(sc.part(f"{prefix}_TopRail", mp.bm_beam((x0, y0, 1.05), (x1, y1, 1.05), 0.11, 0.09), oak, col, 0.008))
    parts.append(sc.part(f"{prefix}_MidRail", mp.bm_beam((x0, y0, 0.56), (x1, y1, 0.56), 0.075, 0.065), iron, col, 0.006))
    parts.append(sc.part(f"{prefix}_KickBoard", mp.bm_beam((x0, y0, 0.09), (x1, y1, 0.09), 0.07, 0.14), iron, col, 0.006))
    for k, frac in enumerate((0.02, 0.34, 0.66, 0.98)):
        px = x0 + frac * (x1 - x0)
        py = y0 + frac * (y1 - y0)
        is_end = k in (0, 3)
        parts.append(sc.part(f"{prefix}_Post_{k}", mp.bm_box((px, py, 0.53), (0.11 if is_end else 0.08, 0.11 if is_end else 0.08, 1.06)), iron, col, 0.006))
        if is_end:
            parts.append(sc.part(f"{prefix}_Ball_{k}", mp.bm_cylinder((px, py, 1.08), 0.075, 0.07, 8, "Z"), brass, col, bevel=0.0))
    if add_glow:
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        parts.append(sc.part(f"{prefix}_LanternPip", mp.bm_box((mx, my, 1.05), (0.14, 0.14, 0.09)), mats["M_FF_EmberGlow"], col, 0.004))


def _build_catwalk_straight(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_Straight: X=[-4..0], Y=[-2..2], rails on +-Y, open +-X."""
    parts: list[bpy.types.Object] = []
    _add_flat_catwalk_deck(parts, "CS", -4.0, 0.0, mats, col)
    _add_railing_run(parts, "CS_RYN", (-4.0, -1.91), (0.0, -1.91), mats, col, add_glow=True)
    _add_railing_run(parts, "CS_RYP", (-4.0, 1.91), (0.0, 1.91), mats, col, add_glow=True)
    return parts


def _build_catwalk_corner(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_Corner: X=[0..4], Y=[-2..2], rails on +X and +Y, open -X and -Y."""
    parts: list[bpy.types.Object] = []
    _add_flat_catwalk_deck(parts, "CC", 0.0, 4.0, mats, col)
    _add_railing_run(parts, "CC_RXP", (3.91, -1.91), (3.91, 1.91), mats, col, add_glow=True)
    _add_railing_run(parts, "CC_RYP", (0.08, 1.91), (3.91, 1.91), mats, col, add_glow=True)
    return parts


def _build_catwalk_t(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_T: X=[0..4], Y=[-2..2], rail on +X only, open -X/-Y/+Y."""
    parts: list[bpy.types.Object] = []
    _add_flat_catwalk_deck(parts, "CT", 0.0, 4.0, mats, col)
    _add_railing_run(parts, "CT_RXP", (3.91, -1.91), (3.91, 1.91), mats, col, add_glow=True)
    return parts


def _build_catwalk_cross(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_Cross: X=[0..4], Y=[-2..2], open all 4 edges (Z=[-0.18..0])."""
    parts: list[bpy.types.Object] = []
    _add_flat_catwalk_deck(parts, "CX", 0.0, 4.0, mats, col)
    for (kx, ky) in ((0.18, -1.82), (0.18, 1.82), (3.82, -1.82), (3.82, 1.82)):
        parts.append(sc.part(f"CX_CornerBrass_{kx}_{ky}", mp.bm_box((kx, ky, -0.04), (0.28, 0.28, 0.14)), mats["M_FF_Brass"], col, 0.006))
    return parts


def _build_catwalk_ramp(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_Ramp: X=[-4..0], Y=[-2..2]; high -X (Z=2.0m deck) -> low +X (Z=0.0m deck); rails on +-Y."""
    iron = mats["M_FF_WroughtIron"]
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Sloped timber ramp deck + iron stringers (high X=-4 @ Z=2.00, low X=0 @ Z=0.00)
    parts.append(sc.part("CR_SlopeDeck", sc.bm_sloped_quad(-4.0, 0.0, -1.82, 1.82, 2.00, 0.00, 0.00, 2.00, 0.14), planks, col, 0.008))
    for sy in (-1.91, 1.91):
        parts.append(sc.part(f"CR_Stringer_{sy}", sc.bm_sloped_quad(-4.0, 0.0, sy - 0.09, sy + 0.09, 2.00, 0.00, 0.00, 2.00, 0.18), iron, col, 0.008))
        # Sloped handrail along +-Y (Z = 1.04 above deck)
        parts.append(sc.part(f"CR_TopRail_{sy}", mp.bm_beam((-4.0, sy, 3.01), (0.0, sy, 1.04), 0.11, 0.09), oak, col, 0.008))
        parts.append(sc.part(f"CR_MidRail_{sy}", mp.bm_beam((-4.0, sy, 2.52), (0.0, sy, 0.56), 0.075, 0.065), iron, col, 0.006))
        for k, frac in enumerate((0.04, 0.36, 0.68, 0.96)):
            px = -4.0 + frac * 4.0
            pz = 2.0 * (1.0 - frac)
            parts.append(sc.part(f"CR_Post_{sy}_{k}", mp.bm_box((px, sy, pz + 0.50), (0.09, 0.09, 1.06)), iron, col, 0.006))
    for px, pz in ((-3.8, 1.82), (-2.0, 0.92), (-0.2, -0.02)):
        parts.append(sc.part(f"CR_UnderBrace_{px}", mp.bm_box((px, 0.0, pz), (0.14, 3.74, 0.12)), brass, col, 0.006))
    return parts


def _build_catwalk_stairs(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronCatwalk_Stairs: X=[-4.14..0.06], Y=[-2..2]; high -X (Z=4.0m deck) -> low +X (Z=0.0m deck); 12 oak treads + iron stringers."""
    iron = mats["M_FF_WroughtIron"]
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    n_steps = 12
    for i in range(n_steps):
        # Step i rises from X=0 -> X=-4.0, Z=0 -> Z=4.0
        tx = -(i + 0.5) * (4.0 / n_steps)
        tz = (i + 0.85) * (4.0 / n_steps) - 0.12
        parts.append(sc.part(f"CST_Tread_{i}", mp.bm_box((tx, 0.0, tz), (0.42, 3.64, 0.12)), planks, col, 0.008))
        parts.append(sc.part(f"CST_Nose_{i}", mp.bm_box((tx + 0.18, 0.0, tz + 0.045), (0.05, 3.62, 0.04)), brass, col, 0.004))

    for sy in (-1.91, 1.91):
        parts.append(sc.part(f"CST_Stringer_{sy}", mp.bm_beam((-4.05, sy, 3.92), (0.02, sy, -0.08), 0.16, 0.24), iron, col, 0.008))
        parts.append(sc.part(f"CST_TopRail_{sy}", mp.bm_beam((-4.02, sy, 4.91), (0.02, sy, 1.06), 0.11, 0.09), oak, col, 0.008))
        parts.append(sc.part(f"CST_MidRail_{sy}", mp.bm_beam((-4.02, sy, 4.44), (0.02, sy, 0.56), 0.075, 0.065), iron, col, 0.006))
        for k, frac in enumerate((0.02, 0.35, 0.68, 0.98)):
            px = -4.0 * (1.0 - frac)
            pz = 4.0 * (1.0 - frac)
            parts.append(sc.part(f"CST_Post_{sy}_{k}", mp.bm_box((px, sy, pz + 0.48), (0.10, 0.10, 1.04)), iron, col, 0.006))
        parts.append(sc.part(f"CST_TopLantern_{sy}", mp.bm_box((-3.98, sy, 4.92), (0.15, 0.15, 0.10)), mats["M_FF_EmberGlow"], col, 0.004))
    return parts


# ---------------------------------------------------------------------------
# Clockwork Personnel Elevator (9 meshes + 2 composite/floorstop icons)
# ---------------------------------------------------------------------------


def _build_elevator_cap(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Cap: X/Y=[-3.683..3.683], Z=[-0.032..0.032]."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("ECap_Slab", mp.bm_box((0.0, 0.0, 0.0), (7.34, 7.34, 0.056)), iron, col, 0.006))
    parts.append(sc.part("ECap_Inlay", mp.bm_box((0.0, 0.0, 0.0), (6.40, 6.40, 0.060)), oak, col, 0.005))
    parts.append(sc.part("ECap_Medallion", mp.bm_cylinder((0.0, 0.0, 0.0), 1.65, 0.064, 16, "Z"), brass, col, bevel=0.0))
    return parts


def _add_shaft_ring(
    parts: list[bpy.types.Object],
    prefix: str,
    z0: float,
    z1: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    open_front_door: bool = False,
) -> None:
    """Hollow 8m 4-way symmetric stone/iron/brass shaft with framed mullioned windows (and optional +X doorway)."""
    stone = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_FF_PneumaticTube_Glass"]
    cz = 0.5 * (z0 + z1)
    h = z1 - z0

    # Layer depths strictly distinct (zero coplanar faces):
    #   pilasters = 0.32, iron jambs = 0.30, brass bands = 0.29,
    #   stone piers = 0.26, transoms = 0.12, mullions = 0.10, glass = 0.05
    # 4 corner structural iron pilasters (|X|,|Y| in [3.67..3.99])
    for sx in (-3.83, 3.83):
        for sy in (-3.83, 3.83):
            parts.append(sc.part(f"{prefix}_Corner_{sx}_{sy}", mp.bm_box((sx, sy, cz), (0.32, 0.32, h)), iron, col, 0.01))

    def _add_face_bay(axis_name: str, sign: float, is_doorway: bool) -> None:
        pos = sign * 3.84
        ftag = f"{axis_name}{'P' if sign > 0 else 'N'}"

        # Flanking dressed stone piers [1.24..3.67] + iron jambs [1.16..1.24] + brass pier belt bands
        for side_s in (-1.0, 1.0):
            pier_off = side_s * 2.455
            jamb_off = side_s * 1.20
            if axis_name == "X":
                pier_loc, pier_sz = (pos, pier_off, cz), (0.26, 2.43, h)
                jamb_loc, jamb_sz = (pos, jamb_off, cz), (0.30, 0.08, h)
            else:
                pier_loc, pier_sz = (pier_off, pos, cz), (2.43, 0.26, h)
                jamb_loc, jamb_sz = (jamb_off, pos, cz), (0.08, 0.30, h)
            parts.append(sc.part(f"{prefix}_{ftag}_Pier_{side_s}", mp.bm_box(pier_loc, pier_sz), stone, col, 0.01))
            parts.append(sc.part(f"{prefix}_{ftag}_Jamb_{side_s}", mp.bm_box(jamb_loc, jamb_sz), iron, col, 0.006))

            # Horizontal brass trim bands along each pier (steps 0.29m proud of 0.26m stone, recessed inside 0.30m jamb)
            band_zs = (z0 + 0.14, z1 - 0.14) if h > 2.5 else (cz,)
            for bz in band_zs:
                if axis_name == "X":
                    b_loc, b_sz = (pos, pier_off, bz), (0.29, 2.41, 0.14)
                else:
                    b_loc, b_sz = (pier_off, pos, bz), (2.41, 0.29, 0.14)
                parts.append(sc.part(f"{prefix}_{ftag}_PierBand_{side_s}_{bz:.2f}", mp.bm_box(b_loc, b_sz), brass, col, 0.004))

        if not is_doorway:
            # Recessed crystal-glass bay [|offset| < 1.16] with vertical iron mullions + horizontal brass transoms
            win_h = max(0.12, h - 0.04)
            if axis_name == "X":
                gl_loc, gl_sz = (pos, 0.0, cz), (0.05, 2.32, win_h)
            else:
                gl_loc, gl_sz = (0.0, pos, cz), (2.32, 0.05, win_h)
            parts.append(sc.part(f"{prefix}_{ftag}_Glass", mp.bm_box(gl_loc, gl_sz), glass, col, 0.003))

            for m_off in (-0.40, 0.40):
                if axis_name == "X":
                    m_loc, m_sz = (pos, m_off, cz), (0.10, 0.07, h)
                else:
                    m_loc, m_sz = (m_off, pos, cz), (0.07, 0.10, h)
                parts.append(sc.part(f"{prefix}_{ftag}_Mullion_{m_off}", mp.bm_box(m_loc, m_sz), iron, col, 0.004))

            transom_zs = (z0 + 1.35, z0 + 2.65) if h > 2.5 else (cz,)
            for tz in transom_zs:
                if axis_name == "X":
                    t_loc, t_sz = (pos, 0.0, tz), (0.12, 2.32, 0.09)
                else:
                    t_loc, t_sz = (0.0, pos, tz), (2.32, 0.12, 0.09)
                parts.append(sc.part(f"{prefix}_{ftag}_Transom_{tz:.2f}", mp.bm_box(t_loc, t_sz), brass, col, 0.004))
        elif z1 > 2.95:
            # FloorStop open +X doorway up to Z=2.84, stone lintel + brass header above Z=2.84
            lh = z1 - 2.84
            parts.append(sc.part(f"{prefix}_DoorLintel", mp.bm_box((3.84, 0.0, 2.84 + 0.5 * lh), (0.26, 2.32, lh)), stone, col, 0.01))
            parts.append(sc.part(f"{prefix}_DoorBrassHeader", mp.bm_box((3.84, 0.0, 2.91), (0.30, 2.32, 0.14)), brass, col, 0.005))

    _add_face_bay("X", 1.0, open_front_door)
    _add_face_bay("X", -1.0, False)
    _add_face_bay("Y", -1.0, False)
    _add_face_bay("Y", 1.0, False)


def _build_elevator_shaft_1m(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Shaft1m: X/Y=[-3.995..3.995], Z=[0..1]; 4-sided windowed hollow shaft."""
    parts: list[bpy.types.Object] = []
    _add_shaft_ring(parts, "ES1", 0.0, 1.0, mats, col, open_front_door=False)
    return parts


def _build_elevator_shaft_4m(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Shaft4m: X/Y=[-3.995..3.995], Z=[0..4]; 4-sided mullioned glass gallery shaft."""
    parts: list[bpy.types.Object] = []
    _add_shaft_ring(parts, "ES4", 0.0, 4.0, mats, col, open_front_door=False)
    return parts


def _build_elevator_floor_stop(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_FloorStop: X/Y=[-3.995..3.995], Z=[-0.598..4.0]; 3 windowed sides + OPEN +X doorway Z=[0.0..2.84]."""
    parts: list[bpy.types.Object] = []
    _add_shaft_ring(parts, "EFS", 0.0, 4.0, mats, col, open_front_door=True)
    # Landing apron skirt wrapping Z=[-0.58..0.0] slightly proud of stone walls without Z-fighting
    for sx in (-3.84, 3.84):
        parts.append(sc.part(f"EFS_SillX_{sx}", mp.bm_box((sx, 0.0, -0.29), (0.33, 8.00, 0.58)), mats["M_FF_WroughtIron"], col, 0.01))
    for sy in (-3.84, 3.84):
        parts.append(sc.part(f"EFS_SillY_{sy}", mp.bm_box((0.0, sy, -0.29), (7.34, 0.33, 0.58)), mats["M_FF_WroughtIron"], col, 0.01))
    # Flush brass call-button escutcheon directly behind vanilla ButtonMesh (UE (397.1,-184.7,162.6) -> Blender (3.971,+1.847,1.626))
    parts.append(sc.part("EFS_ButtonEscutcheon", mp.bm_box((3.968, 1.847, 1.626), (0.012, 0.30, 0.44)), mats["M_FF_Brass"], col, 0.004))
    parts.append(sc.part("EFS_StopLanternL", mp.bm_cylinder((3.99, -1.52, 2.75), 0.10, 0.22, 8, "Z"), mats["M_FF_EmberGlow"], col, bevel=0.0))
    parts.append(sc.part("EFS_StopLanternR", mp.bm_cylinder((3.99, 1.52, 2.75), 0.10, 0.22, 8, "Z"), mats["M_FF_EmberGlow"], col, bevel=0.0))
    return parts


def _build_elevator_door(left: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_DoorL / DoorR: X=[3.754..3.896], Y=[-1.125..0] or [0..1.125], Z=[0.045..2.799]."""
    oak = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    glass = mats["MI_FF_PneumaticTube_Glass"]
    parts: list[bpy.types.Object] = []
    cy = -0.56 if left else 0.56
    tag = "EDL" if left else "EDR"

    # Sliding oak & wrought-iron grille carriage door leaf
    parts.append(sc.part(f"{tag}_StileOut", mp.bm_box((3.825, cy - (0.48 if left else -0.48), 1.42), (0.12, 0.16, 2.72)), iron, col, 0.008))
    parts.append(sc.part(f"{tag}_StileIn", mp.bm_box((3.825, cy + (0.49 if left else -0.49), 1.42), (0.12, 0.12, 2.72)), iron, col, 0.008))
    parts.append(sc.part(f"{tag}_BottomPanel", mp.bm_box((3.825, cy, 0.66), (0.09, 0.90, 1.20)), oak, col, 0.008))
    parts.append(sc.part(f"{tag}_MidRail", mp.bm_box((3.825, cy, 1.32), (0.12, 0.96, 0.14)), brass, col, 0.006))
    parts.append(sc.part(f"{tag}_UpperGlass", mp.bm_box((3.825, cy, 2.02), (0.04, 0.86, 1.24)), glass, col, 0.004))
    parts.append(sc.part(f"{tag}_TopRail", mp.bm_box((3.825, cy, 2.72), (0.12, 1.10, 0.14)), iron, col, 0.006))
    for k, gy in enumerate((-0.24, 0.24)):
        parts.append(sc.part(f"{tag}_Bar_{k}", mp.bm_box((3.825, cy + gy, 2.02), (0.07, 0.04, 1.24)), brass, col, 0.004))
    return parts


def _build_elevator_button(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Button: X=[-0.09..0.09], Y=[-0.064..0.0], Z=[-0.11..0.11], front facing -Y (matches UE +Y; Actor +X with scale=1.2)."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    return [
        sc.part("EB_MountPlate", mp.bm_box((0.0, -0.014, 0.0), (0.18, 0.028, 0.22)), iron, col, 0.004),
        sc.part("EB_BrassBezel", mp.bm_box((0.0, -0.032, 0.0), (0.14, 0.018, 0.16)), brass, col, 0.003),
        sc.part("EB_RingCollar", mp.bm_tube_ring((0.0, -0.045, 0.0), 0.056, 0.040, 0.016, 16, "Y"), brass, col, bevel=0.0),
        sc.part("EB_Gem", mp.bm_cylinder((0.0, -0.052, 0.0), 0.044, 0.024, 16, "Y"), ember, col, bevel=0.0),
    ]


def _build_elevator_cabin(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Cabin: [-3.626..3.626, -3.626..3.626, +0.092..+3.908]; 4-way OPEN doorways |axis|<1.20 for any FloorStop."""
    oak = mats["M_FF_Mahogany"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # Timber floor deck top @ Z=0.185 (matches vanilla SM_ElevatorCabin_01 Z=0.180 under -14.7cm BP offset), stepped below iron trim
    parts.append(sc.part("ECab_Floor", mp.bm_box((0.0, 0.0, 0.145), (7.10, 7.10, 0.08)), planks, col, 0.008))
    parts.append(sc.part("ECab_FloorTrim", mp.bm_box((0.0, 0.0, 0.135), (7.25, 7.25, 0.08)), iron, col, 0.006))
    parts.append(sc.part("ECab_Roof", mp.bm_box((0.0, 0.0, 3.82), (7.24, 7.24, 0.16)), oak, col, 0.01))
    parts.append(sc.part("ECab_CeilingLamp", mp.bm_cylinder((0.0, 0.0, 3.66), 0.55, 0.16, 12, "Z"), brass, col, bevel=0.0))
    parts.append(sc.part("ECab_CeilingGlow", mp.bm_cylinder((0.0, 0.0, 3.55), 0.42, 0.08, 12, "Z"), gold, col, bevel=0.0))

    # 4 structural iron corner posts
    for sx in (-3.50, 3.50):
        for sy in (-3.50, 3.50):
            parts.append(sc.part(f"ECab_Post_{sx}_{sy}", mp.bm_box((sx, sy, 2.00), (0.24, 0.24, 3.60)), iron, col, 0.008))

    # Open doorways (|axis| < 1.20, Z=[0.185..2.86]) on ALL FOUR cardinal sides (+X, -X, +Y, -Y)
    for axis_name in ("X", "Y"):
        for sgn in (-1.0, 1.0):
            wall_pos = sgn * 3.52
            rail_pos = sgn * 3.36
            tag = f"{axis_name}{'P' if sgn > 0 else 'N'}"

            # Flanking corner L-enclosure oak panels spanning [1.22..3.42] (width 2.20) + interior brass handrails
            for side_s in (-1.0, 1.0):
                bay_off = side_s * 2.32
                if axis_name == "X":
                    p_loc, p_sz = (wall_pos, bay_off, 1.96), (0.18, 2.20, 3.56)
                    r_loc, r_sz = (rail_pos, bay_off, 1.05), (0.09, 2.04, 0.08)
                else:
                    p_loc, p_sz = (bay_off, wall_pos, 1.96), (2.20, 0.18, 3.56)
                    r_loc, r_sz = (bay_off, rail_pos, 1.05), (2.04, 0.09, 0.08)
                parts.append(sc.part(f"ECab_Bay_{tag}_{side_s}", mp.bm_box(p_loc, p_sz), oak, col, 0.008))
                parts.append(sc.part(f"ECab_Rail_{tag}_{side_s}", mp.bm_box(r_loc, r_sz), brass, col, 0.004))

            # Iron doorway header lintel above Z=2.86
            if axis_name == "X":
                h_loc, h_sz = (wall_pos, 0.0, 3.30), (0.20, 2.48, 0.88)
            else:
                h_loc, h_sz = (0.0, wall_pos, 3.30), (2.48, 0.20, 0.88)
            parts.append(sc.part(f"ECab_Header_{tag}", mp.bm_box(h_loc, h_sz), iron, col, 0.008))
    return parts


def _build_elevator_console(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Elevator_Console: X=[-0.41..0.41], Y=[-0.41..0.10], Z=[0.17..2.03]; front faces -Y (matches UE +Y)."""
    oak = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Compact iron base plinth (Y=[-0.34..+0.08], Z=[0.17..0.88])
    parts.append(sc.part("ECon_BaseFoot", mp.bm_box((0.0, -0.13, 0.22), (0.80, 0.44, 0.10)), brass, col, 0.006))
    parts.append(sc.part("ECon_Pedestal", mp.bm_box((0.0, -0.11, 0.57), (0.74, 0.38, 0.62)), iron, col, 0.01))
    # Recessed mahogany lectern backing board (Y=[-0.10..+0.08], Z=[0.88..1.88]) leaving dynamic floor buttons unobstructed in front (-Y)
    parts.append(sc.part("ECon_BackBoard", mp.bm_box((0.0, -0.01, 1.38), (0.78, 0.18, 1.00)), oak, col, 0.008))
    for k, sx in enumerate((-0.37, 0.37)):
        parts.append(sc.part(f"ECon_SideStile_{k}", mp.bm_box((sx, -0.04, 1.38), (0.06, 0.24, 1.02)), brass, col, 0.005))
    # Crown hood + small forward-facing (-Y) arcane status gem
    parts.append(sc.part("ECon_CrownHood", mp.bm_box((0.0, -0.05, 1.94), (0.80, 0.26, 0.14)), brass, col, 0.008))
    parts.append(sc.part("ECon_CrownDial", mp.bm_cylinder((0.0, -0.185, 1.94), 0.045, 0.02, 10, "Y"), cyan, col, bevel=0.0))
    return parts


def _sheared_rail_bm(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    thickness: float = 0.14,
    height: float = 1.08,
) -> bmesh.types.BMesh:
    """Create a strictly convex 8-vertex sheared prism along a sloped catwalk railing run."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy = x1 - x0, y1 - y0
    h_len = math.hypot(dx, dy)
    nx, ny = -dy / h_len, dx / h_len
    ht = thickness * 0.5
    bm = bmesh.new()
    bot = [
        bm.verts.new((x0 - nx * ht, y0 - ny * ht, z0)),
        bm.verts.new((x1 - nx * ht, y1 - ny * ht, z1)),
        bm.verts.new((x1 + nx * ht, y1 + ny * ht, z1)),
        bm.verts.new((x0 + nx * ht, y0 + ny * ht, z0)),
    ]
    top = [
        bm.verts.new((x0 - nx * ht, y0 - ny * ht, z0 + height)),
        bm.verts.new((x1 - nx * ht, y1 - ny * ht, z1 + height)),
        bm.verts.new((x1 + nx * ht, y1 + ny * ht, z1 + height)),
        bm.verts.new((x0 + nx * ht, y0 + ny * ht, z0 + height)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Wave S4 Clockwork Catwalks & Personnel Elevator.")
    parser.add_argument(
        "--only-floorstop-button",
        action="store_true",
        help="Only rebuild SM_FF_Elevator_FloorStop, SM_FF_Elevator_Button, and T_Icon_ElevatorFloorStop.",
    )
    parser.add_argument(
        "--only-catwalk-ramps-stairs",
        action="store_true",
        help="Only rebuild SM_FF_IronCatwalk_Ramp and SM_FF_IronCatwalk_Stairs (without overwriting icons).",
    )
    args, _ = parser.parse_known_args(argv)
    floorstop_ucx = [
        ("UCX_SM_FF_Elevator_FloorStop_01", (-3.84, 0.0, 1.71), (0.30, 7.98, 4.58)),
        ("UCX_SM_FF_Elevator_FloorStop_02", (0.0, -3.84, 1.71), (7.36, 0.30, 4.58)),
        ("UCX_SM_FF_Elevator_FloorStop_03", (0.0, 3.84, 1.71), (7.36, 0.30, 4.58)),
        ("UCX_SM_FF_Elevator_FloorStop_04", (3.82, -2.55, 1.71), (0.26, 2.86, 4.58)),
        ("UCX_SM_FF_Elevator_FloorStop_05", (3.82, 2.55, 1.71), (0.26, 2.86, 4.58)),
        ("UCX_SM_FF_Elevator_FloorStop_06", (3.84, 0.0, 3.42), (0.30, 2.32, 1.16)),
        ("UCX_SM_FF_Elevator_FloorStop_07", (3.84, 0.0, -0.29), (0.30, 2.32, 0.58)),
    ]
    if args.only_floorstop_button:
        sc.export_shop_mesh(WAVE, "SM_FF_Elevator_FloorStop", _build_elevator_floor_stop, floorstop_ucx, qa_name="SM_FF_Elevator_FloorStop", tri_budget=8000)
        sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Button", _build_elevator_button, [("UCX_SM_FF_Elevator_Button_01", (0.0, -0.034, 0.0), (0.20, 0.076, 0.24))], qa_name="SM_FF_Elevator_Button", az_deg=-132.0)
        sc.render_composite_shop_icon(
            "T_Icon_ElevatorFloorStop",
            "SM_FF_ElevatorFloorStop",
            [
                (_build_elevator_floor_stop, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                (lambda m, c: _build_elevator_door(True, m, c), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                (lambda m, c: _build_elevator_door(False, m, c), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                (_build_elevator_button, (3.971, 1.847, 1.626), (0.0, 0.0, 90.0)),
            ],
            az_deg=34.0,
            el_deg=20.0,
        )
        return 0

    ramp_ucx = [
        (f"UCX_SM_FF_IronCatwalk_Ramp_{i+1:02d}", (-0.25 - i * 0.5, 0.0, 0.04 + i * 0.25), (0.54, 3.64, 0.16))
        for i in range(8)
    ]
    ramp_rail_bmeshes = [
        ("UCX_SM_FF_IronCatwalk_Ramp_09", _sheared_rail_bm((0.0, -1.91, 0.0), (-4.0, -1.91, 2.0), thickness=0.14, height=1.08)),
        ("UCX_SM_FF_IronCatwalk_Ramp_10", _sheared_rail_bm((0.0, 1.91, 0.0), (-4.0, 1.91, 2.0), thickness=0.14, height=1.08)),
    ]
    stairs_ucx = [
        (f"UCX_SM_FF_IronCatwalk_Stairs_{i+1:02d}", (-0.25 - i * 0.5, 0.0, 0.18 + i * 0.50), (0.52, 3.64, 0.24))
        for i in range(8)
    ]
    stairs_rail_bmeshes = [
        ("UCX_SM_FF_IronCatwalk_Stairs_09", _sheared_rail_bm((0.02, -1.91, 0.0), (-4.02, -1.91, 3.92), thickness=0.14, height=1.08)),
        ("UCX_SM_FF_IronCatwalk_Stairs_10", _sheared_rail_bm((0.02, 1.91, 0.0), (-4.02, 1.91, 3.92), thickness=0.14, height=1.08)),
    ]
    if args.only_catwalk_ramps_stairs:
        sc.export_shop_mesh(
            WAVE,
            "SM_FF_IronCatwalk_Ramp",
            _build_catwalk_ramp,
            ramp_ucx,
            ucx_bmeshes=ramp_rail_bmeshes,
            icon_name=None,
            qa_name="SM_FF_IronCatwalk_Ramp",
        )
        sc.export_shop_mesh(
            WAVE,
            "SM_FF_IronCatwalk_Stairs",
            _build_catwalk_stairs,
            stairs_ucx,
            ucx_bmeshes=stairs_rail_bmeshes,
            icon_name=None,
            qa_name="SM_FF_IronCatwalk_Stairs",
        )
        return 0

    # 1-6. Catwalks
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_Straight",
        _build_catwalk_straight,
        [
            ("UCX_SM_FF_IronCatwalk_Straight_01", (-2.0, 0.0, -0.09), (4.00, 3.98, 0.18)),
            ("UCX_SM_FF_IronCatwalk_Straight_02", (-2.0, -1.91, 0.54), (4.00, 0.14, 1.08)),
            ("UCX_SM_FF_IronCatwalk_Straight_03", (-2.0, 1.91, 0.54), (4.00, 0.14, 1.08)),
        ],
        icon_name="T_Icon_IronCatwalk_Straight",
        qa_name="SM_FF_IronCatwalk_Straight",
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_Corner",
        _build_catwalk_corner,
        [
            ("UCX_SM_FF_IronCatwalk_Corner_01", (2.0, 0.0, -0.09), (4.00, 3.98, 0.18)),
            ("UCX_SM_FF_IronCatwalk_Corner_02", (3.91, 0.0, 0.54), (0.14, 3.98, 1.08)),
            ("UCX_SM_FF_IronCatwalk_Corner_03", (2.0, 1.91, 0.54), (3.98, 0.14, 1.08)),
        ],
        icon_name="T_Icon_IronCatwalk_Corner",
        qa_name="SM_FF_IronCatwalk_Corner",
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_T",
        _build_catwalk_t,
        [
            ("UCX_SM_FF_IronCatwalk_T_01", (2.0, 0.0, -0.09), (4.00, 3.98, 0.18)),
            ("UCX_SM_FF_IronCatwalk_T_02", (3.91, 0.0, 0.54), (0.14, 3.98, 1.08)),
        ],
        icon_name="T_Icon_IronCatwalk_T",
        qa_name="SM_FF_IronCatwalk_T",
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_Cross",
        _build_catwalk_cross,
        [("UCX_SM_FF_IronCatwalk_Cross_01", (2.0, 0.0, -0.09), (4.00, 3.98, 0.18))],
        icon_name="T_Icon_IronCatwalk_Cross",
        qa_name="SM_FF_IronCatwalk_Cross",
        el_deg=32.0,
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_Ramp",
        _build_catwalk_ramp,
        ramp_ucx,
        ucx_bmeshes=ramp_rail_bmeshes,
        icon_name="T_Icon_IronCatwalk_Ramp",
        qa_name="SM_FF_IronCatwalk_Ramp",
    )
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronCatwalk_Stairs",
        _build_catwalk_stairs,
        stairs_ucx,
        ucx_bmeshes=stairs_rail_bmeshes,
        icon_name="T_Icon_IronCatwalk_Stairs",
        qa_name="SM_FF_IronCatwalk_Stairs",
    )

    # 7-15. Clockwork Personnel Elevator (9 meshes + 2 composite icons)
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Cap", _build_elevator_cap, [("UCX_SM_FF_Elevator_Cap_01", (0.0, 0.0, 0.0), (7.34, 7.34, 0.064))])
    shaft1_ucx = [
        ("UCX_SM_FF_Elevator_Shaft1m_01", (-3.84, 0.0, 0.50), (0.30, 7.98, 1.00)),
        ("UCX_SM_FF_Elevator_Shaft1m_02", (3.84, 0.0, 0.50), (0.30, 7.98, 1.00)),
        ("UCX_SM_FF_Elevator_Shaft1m_03", (0.0, -3.84, 0.50), (7.36, 0.30, 1.00)),
        ("UCX_SM_FF_Elevator_Shaft1m_04", (0.0, 3.84, 0.50), (7.36, 0.30, 1.00)),
    ]
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Shaft1m", _build_elevator_shaft_1m, shaft1_ucx, qa_name="SM_FF_Elevator_Shaft1m")
    shaft4_ucx = [
        ("UCX_SM_FF_Elevator_Shaft4m_01", (-3.84, 0.0, 2.00), (0.30, 7.98, 4.00)),
        ("UCX_SM_FF_Elevator_Shaft4m_02", (3.84, 0.0, 2.00), (0.30, 7.98, 4.00)),
        ("UCX_SM_FF_Elevator_Shaft4m_03", (0.0, -3.84, 2.00), (7.36, 0.30, 4.00)),
        ("UCX_SM_FF_Elevator_Shaft4m_04", (0.0, 3.84, 2.00), (7.36, 0.30, 4.00)),
    ]
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Shaft4m", _build_elevator_shaft_4m, shaft4_ucx, qa_name="SM_FF_Elevator_Shaft4m", tri_budget=8000)
    # FloorStop non-blocking perimeter UCX leaving core + +X doorway wide open and call-button front face clear
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_FloorStop", _build_elevator_floor_stop, floorstop_ucx, qa_name="SM_FF_Elevator_FloorStop", tri_budget=8000)
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_DoorL", lambda m, c: _build_elevator_door(True, m, c), [("UCX_SM_FF_Elevator_DoorL_01", (3.825, -0.56, 1.42), (0.14, 1.12, 2.74))])
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_DoorR", lambda m, c: _build_elevator_door(False, m, c), [("UCX_SM_FF_Elevator_DoorR_01", (3.825, 0.56, 1.42), (0.14, 1.12, 2.74))])
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Button", _build_elevator_button, [("UCX_SM_FF_Elevator_Button_01", (0.0, -0.034, 0.0), (0.20, 0.076, 0.24))], qa_name="SM_FF_Elevator_Button", az_deg=-132.0)
    cabin_ucx = [
        ("UCX_SM_FF_Elevator_Cabin_01", (0.0, 0.0, 0.14), (7.24, 7.24, 0.09)),
        ("UCX_SM_FF_Elevator_Cabin_02", (0.0, 0.0, 3.82), (7.24, 7.24, 0.16)),
        ("UCX_SM_FF_Elevator_Cabin_03", (-3.52, -2.36, 1.96), (0.22, 2.48, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_04", (-3.52, 2.36, 1.96), (0.22, 2.48, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_05", (3.52, -2.36, 1.96), (0.22, 2.48, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_06", (3.52, 2.36, 1.96), (0.22, 2.48, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_07", (-2.36, -3.52, 1.96), (2.48, 0.22, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_08", (2.36, -3.52, 1.96), (2.48, 0.22, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_09", (-2.36, 3.52, 1.96), (2.48, 0.22, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_10", (2.36, 3.52, 1.96), (2.48, 0.22, 3.56)),
        ("UCX_SM_FF_Elevator_Cabin_11", (-3.52, 0.0, 3.30), (0.22, 2.48, 0.88)),
        ("UCX_SM_FF_Elevator_Cabin_12", (3.52, 0.0, 3.30), (0.22, 2.48, 0.88)),
        ("UCX_SM_FF_Elevator_Cabin_13", (0.0, -3.52, 3.30), (2.48, 0.22, 0.88)),
        ("UCX_SM_FF_Elevator_Cabin_14", (0.0, 3.52, 3.30), (2.48, 0.22, 0.88)),
    ]
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Cabin", _build_elevator_cabin, cabin_ucx, qa_name="SM_FF_Elevator_Cabin", tri_budget=8000)
    sc.export_shop_mesh(WAVE, "SM_FF_Elevator_Console", _build_elevator_console, [("UCX_SM_FF_Elevator_Console_01", (0.0, -0.10, 1.10), (0.80, 0.44, 1.85))], qa_name="SM_FF_Elevator_Console", az_deg=-132.0)

    # Composite icons for Clockwork Elevator & Elevator Floor Stop
    sc.render_composite_shop_icon(
        "T_Icon_ElevatorFloorStop",
        "SM_FF_ElevatorFloorStop",
        [
            (_build_elevator_floor_stop, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (lambda m, c: _build_elevator_door(True, m, c), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (lambda m, c: _build_elevator_door(False, m, c), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (_build_elevator_button, (3.971, 1.847, 1.626), (0.0, 0.0, 90.0)),
        ],
        az_deg=34.0,
        el_deg=20.0,
    )
    sc.render_composite_shop_icon(
        "T_Icon_ClockworkElevator",
        "SM_FF_ClockworkElevator",
        [
            (_build_elevator_cap, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
            (_build_elevator_floor_stop, (0.0, 0.0, 0.60), (0.0, 0.0, 0.0)),
            (_build_elevator_cabin, (0.0, 0.0, 0.60), (0.0, 0.0, 0.0)),
            (lambda m, c: _build_elevator_door(True, m, c), (0.0, 0.0, 0.60), (0.0, 0.0, 0.0)),
            (lambda m, c: _build_elevator_door(False, m, c), (0.0, 0.0, 0.60), (0.0, 0.0, 0.0)),
            (_build_elevator_shaft_4m, (0.0, 0.0, 4.60), (0.0, 0.0, 0.0)),
            (_build_elevator_floor_stop, (0.0, 0.0, 8.60), (0.0, 0.0, 0.0)),
            (_build_elevator_cap, (0.0, 0.0, 12.60), (0.0, 0.0, 0.0)),
        ],
        az_deg=34.0,
        el_deg=18.0,
    )

    print("[WAVE S4 COMPLETE] 15 meshes + 8 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
