#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Modular Drafting Pavilion (Blueprint Designer Mk.1/2/3):
  1. SM_FF_DraftingLectern            (SM_BluerpintDesigner_Computer, ~6.5m bureau + chest alcove + canopy roof)
  2. SM_FF_DraftingPavilion_BaseCorner (SM_BlueprintDesigner_BaseCorner_01, 12.99m stone terrace + 9.04m corner pillar)
  3. SM_FF_DraftingPavilion_BaseBetween(SM_BlueprintDesigner_BaseBetween_01, 8x12.99m edge deck + outer terrace)
  4. SM_FF_DraftingPavilion_BaseCenter (SM_BlueprintDesigner_BaseCenter_01 & SM_Foundation_Concrete_8x1, 8x8m stone/brass grid)
  5. SM_FF_DraftingPavilion_TopCorner  (SM_BlueprintDesigner_TopCorner_01, upper gothic corner column + twin truss arms)
  6. SM_FF_DraftingPavilion_Beam       (SM_BlueprintDesigner_Beam_01, fluted wrought-iron & Sun-Gold collared girder)

Also renders composite T_Icon_DraftingPavilion_{256,512}.png and QA_SM_FF_DraftingPavilion_Composite.png.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_drafting_pavilion.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "drafting"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SMALL_LIGHTS = [
    ("Studio_Key_Light", Vector((7.5, -8.5, 7.5)), 2400.0, 5.0),
    ("Studio_Fill_Light", Vector((-7.0, -5.5, 4.5)), 1100.0, 6.0),
    ("Studio_Rim_Light", Vector((-4.5, 7.5, 6.5)), 1500.0, 5.0),
]

LARGE_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 22.0)), 18000.0, 14.0),
    ("Studio_Fill_Light", Vector((-20.0, -16.0, 14.0)), 8000.0, 16.0),
    ("Studio_Rim_Light", Vector((-14.0, 22.0, 20.0)), 10500.0, 13.0),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 38.0,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1, smooth=smooth, sharp_angle_deg=sharp_deg)


def _add_brass_grid_tile(
    parts: list[bpy.types.Object],
    prefix: str,
    cx: float,
    cy: float,
    z_top: float,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Add flush 8x8m brass perimeter border + 2m-pitch drafting rule inlays atop a stone slab."""
    bar_t = 0.055
    bar_h = 0.012
    cz = z_top + bar_h * 0.35
    for off in (-3.96, -2.0, 0.0, +2.0, +3.96):
        parts.append(_p(f"{prefix}_GridX_{off:.2f}", mp.bm_box((cx, cy + off, cz), (8.00, bar_t, bar_h)), brass, col, 0.004))
        parts.append(_p(f"{prefix}_GridY_{off:.2f}", mp.bm_box((cx + off, cy, cz), (bar_t, 8.00, bar_h)), brass, col, 0.004))


def _make_lectern_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Full 6.5m Architect's Drafting Bureau + Open Supply Chest Alcove + Pitched Copper Canopy Roof."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    patina = mats["M_FF_PatinaCopper"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Grounded Dressed-Stone Platform Curb (X = -3.25..+3.25, Y = -1.15..+0.55)
    parts.append(_p("Lec_DaisBase", mp.bm_box((-0.05, -0.30, 0.08), (6.40, 1.62, 0.16)), basalt, col, 0.02))
    parts.append(_p("Lec_DaisTop", mp.bm_box((-1.60, -0.30, 0.22), (3.10, 1.48, 0.14)), stone, col, 0.02))

    # 2. Left Architect's Carved Mahogany Drafting Bureau (X = -3.05 .. -0.25)
    parts.append(_p("Lec_Cabinet", mp.bm_box((-1.65, -0.22, 0.72), (2.68, 1.12, 0.86)), mahog, col, 0.025))
    mp.add_riveted_iron_strap(parts, "Lec_CabStrapF", (-1.65, -0.80, 0.42), (2.70, 0.06, 0.10), iron, col, rivet_count=5, rivet_axis="X", rivet_face="-Y")
    for dx in (-2.45, -1.65, -0.85):
        parts.append(_p(f"Lec_Drawer_{dx:.2f}", mp.bm_box((dx, -0.79, 0.72), (0.64, 0.05, 0.24)), oak, col, 0.01))
        parts.append(_p(f"Lec_Knob_{dx:.2f}", mp.bm_cylinder((dx, -0.83, 0.72), 0.035, 0.05, 8, "Y"), gold, col, 0.005))

    parts.append(_p("Lec_BoardSlab", mp.bm_box((-1.65, -0.22, 1.22), (2.88, 1.28, 0.14), (-14.0, 0.0, 0.0)), basalt, col, 0.018))
    parts.append(_p("Lec_BoardTrim", mp.bm_box((-1.65, -0.84, 1.07), (2.92, 0.08, 0.10), (-14.0, 0.0, 0.0)), brass, col, 0.01))
    # Rolled Parchment Blueprint Scroll + Brass T-Square & Miniature Armillary Astrolabe
    parts.append(_p("Lec_Scroll", mp.bm_cylinder((-1.35, -0.18, 1.35), 0.085, 1.18, 12, "X"), oak, col, 0.01))
    for sx in (-1.96, -0.74):
        parts.append(_p(f"Lec_ScrollCap_{sx:.2f}", mp.bm_cylinder((sx, -0.18, 1.35), 0.10, 0.06, 10, "X"), gold, col, 0.008))
    parts.append(_p("Lec_TSquare", mp.bm_box((-0.62, -0.26, 1.30), (0.12, 0.56, 0.03), (-14.0, 0.0, 18.0)), gold, col, 0.005))

    # Miniature Brass Astrolabe on left desk pedestal
    parts.append(_p("Lec_AstroPed", mp.bm_cylinder((-2.58, -0.10, 1.36), 0.16, 0.16, 10, "Z"), stone, col, 0.01))
    parts.append(_p("Lec_AstroStem", mp.bm_cylinder((-2.58, -0.10, 1.54), 0.04, 0.24, 8, "Z"), brass, col, 0.006))
    parts.append(_p("Lec_AstroRingA", mp.bm_tube_ring((-2.58, -0.10, 1.72), 0.22, 0.18, 0.05, 16, "Y"), gold, col, 0.006))
    parts.append(_p("Lec_AstroRingB", mp.bm_tube_ring((-2.58, -0.10, 1.72), 0.17, 0.13, 0.04, 14, "X"), brass, col, 0.006))

    # Warm Amber Architect's Desk Lamp
    parts.append(_p("Lec_LampArm", mp.bm_beam((-1.95, 0.14, 1.32), (-1.90, -0.02, 1.76), 0.045, 0.045), brass, col, 0.006))
    parts.append(_p("Lec_LampOrb", mp.bm_cylinder((-1.90, -0.02, 1.68), 0.08, 0.14, 10, "Z"), ember, col, 0.008))
    parts.append(_p("Lec_LampShade", mp.bm_cylinder((-1.90, -0.02, 1.78), 0.16, 0.11, 10, "Z", radius2=0.05), brass, col, 0.008))

    # 3. Right Open Supply Chest Shelter Bay (X = +0.15 .. +2.95, Y = -0.9..+0.45 -> Build_StorageBlueprint_C unobstructed!)
    parts.append(_p("Lec_BayBack", mp.bm_box((+1.52, +0.34, 1.24), (2.82, 0.24, 2.24)), mahog, col, 0.02))
    parts.append(_p("Lec_BayHeader", mp.bm_box((+1.52, -0.22, 2.34), (2.96, 1.34, 0.20)), stone, col, 0.02))
    parts.append(_p("Lec_BayShelf", mp.bm_box((+1.52, +0.12, 1.78), (2.68, 0.56, 0.12)), oak, col, 0.015))
    for rx in (+0.78, +1.52, +2.26):
        parts.append(_p(f"Lec_BayScroll_{rx:.2f}", mp.bm_cylinder((rx, +0.10, 1.92), 0.065, 0.44, 10, "X"), oak, col, 0.008))

    # 4. 3 Stone-Footed Timber Canopy Posts (along Y=+0.34) + Arched Knee Brackets + Pitched Copper Canopy Roof
    for px in (-3.05, -0.05, +2.98):
        parts.append(_p(f"Lec_PostFoot_{px:.2f}", mp.bm_frustum(0.08, 0.55, 0.22, 0.22, 0.18, 0.18, px, +0.34), stone, col, 0.015))
        parts.append(_p(f"Lec_PostShaft_{px:.2f}", mp.bm_box((px, +0.34, 1.48), (0.24, 0.24, 1.92)), oak, col, 0.015))
        parts.append(_p(f"Lec_PostBrace_{px:.2f}", mp.bm_beam((px, +0.26, 1.85), (px, -0.68, 2.45), 0.14, 0.16), brass, col, 0.008))

    # Full-width Pitched Patina-Copper Canopy Roof (X = -3.26 .. +3.26, Z = 2.42 .. 3.04 m)
    for sy_r, ang_x in ((-1.0, -22.0), (+1.0, 22.0)):
        parts.append(_p(f"Lec_Roof_{sy_r:.0f}", mp.bm_box((0.0, -0.26 + sy_r * 0.44, 2.72), (6.52, 0.98, 0.14), (ang_x, 0.0, 0.0)), patina, col, 0.015))
    parts.append(_p("Lec_RoofRidge", mp.bm_box((0.0, -0.26, 2.94), (6.60, 0.22, 0.18)), brass, col, 0.012))
    for px_fin in (-3.15, 0.0, +3.15):
        parts.append(_p(f"Lec_Finial_{px_fin:.2f}", mp.bm_cylinder((px_fin, -0.26, 3.16), 0.10, 0.34, 8, "Z", radius2=0.02), gold, col, 0.008))
    for lx in (-2.75, +2.75):
        parts.append(_p(f"Lec_HangStem_{lx:.2f}", mp.bm_box((lx, -0.78, 2.38), (0.06, 0.06, 0.24)), brass, col, 0.005))
        parts.append(_p(f"Lec_HangLamp_{lx:.2f}", mp.bm_cylinder((lx, -0.78, 2.18), 0.09, 0.20, 8, "Z"), ember, col, 0.008))
    return parts


def _make_base_corner_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Corner module (X=[0,12.99], Y=[-12.99,0], Z=[0,9.04]): 8x8 stone/brass grid + terrace + 9.04m gothic pillar."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Inner 8x8m Dressed Stone Drafting Floor + Flush Brass Drafting Grid
    parts.append(_p("BC_InnerSlab", mp.bm_box((4.0, -4.0, 0.50), (8.00, 8.00, 1.00)), stone, col, 0.015))
    _add_brass_grid_tile(parts, "BC", 4.0, -4.0, 1.00, brass, col)

    # 2. Outer L-Shaped Walkway Terrace Apron (X=[8..12.1] & Y=[-12.1..-8]) + Battered Skirt out to 12.99m
    parts.append(_p("BC_TerraceE", mp.bm_box((10.05, -6.05, 0.49), (4.10, 12.10, 0.98)), basalt, col, 0.02))
    parts.append(_p("BC_TerraceS", mp.bm_box((4.00, -10.05, 0.49), (8.00, 4.10, 0.98)), basalt, col, 0.02))
    parts.append(_p("BC_PaverE", mp.bm_box((10.00, -6.00, 0.96), (3.92, 11.92, 0.08)), stone, col, 0.015))
    parts.append(_p("BC_PaverS", mp.bm_box((4.00, -10.00, 0.96), (7.92, 3.92, 0.08)), stone, col, 0.015))
    # Battered outer plinth walls down to 12.99m footprint edge
    parts.append(_p("BC_SkirtE", mp.bm_box((12.48, -6.48, 0.34), (0.96, 12.92, 0.68)), basalt, col, 0.025))
    parts.append(_p("BC_SkirtS", mp.bm_box((6.00, -12.48, 0.34), (12.00, 0.96, 0.68)), basalt, col, 0.025))
    parts.append(_p("BC_CurbE", mp.bm_box((12.02, -6.02, 1.02), (0.28, 12.12, 0.14)), stone, col, 0.015))
    parts.append(_p("BC_CurbS", mp.bm_box((6.00, -12.02, 1.02), (12.00, 0.28, 0.14)), stone, col, 0.015))

    # 3. Towering 9.04m Gothic Corner Pavilion Column centered at (8.30, -8.30) matching BaseCorner_01.glb
    px, py = 8.30, -8.30
    parts.append(_p("BC_PilPed", mp.bm_box((px, py, 1.65), (1.28, 1.28, 1.32)), stone, col, 0.025))
    parts.append(_p("BC_PilCap", mp.bm_box((px, py, 2.38), (1.36, 1.36, 0.18)), brass, col, 0.015))
    parts.append(_p("BC_PilCore", mp.bm_box((px, py, 5.72), (0.58, 0.58, 6.64)), iron, col, 0.02))
    parts.append(_p("BC_PilInlay", mp.bm_box((px, py, 5.72), (0.64, 0.32, 6.30)), mahog, col, 0.012))
    parts.append(_p("BC_PilInlayB", mp.bm_box((px, py, 5.72), (0.32, 0.64, 6.30)), mahog, col, 0.012))
    for rz in (3.20, 5.20, 7.20, 8.92):
        parts.append(_p(f"BC_PilBand_{rz:.1f}", mp.bm_box((px, py, rz), (0.74, 0.74, 0.22)), gold, col, 0.012))

    # Inward Corner Sconce Lantern illuminating the Drafting Floor
    parts.append(_p("BC_LanternArm", mp.bm_beam((px - 0.28, py + 0.28, 2.85), (px - 0.62, py + 0.62, 3.05), 0.10, 0.10), brass, col, 0.008))
    parts.append(_p("BC_LanternGlow", mp.bm_cylinder((px - 0.64, py + 0.64, 2.85), 0.16, 0.30, 8, "Z"), ember, col, 0.01))
    parts.append(_p("BC_LanternCap", mp.bm_cylinder((px - 0.64, py + 0.64, 3.06), 0.24, 0.14, 8, "Z", radius2=0.05), brass, col, 0.008))
    return parts


def _make_base_between_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Perimeter tile (X=[-4,+4], Y=[-12.99,0], Z=[0,1.00]): 8x8 drafting floor + outer stone terrace for Lectern/Chest."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("BB_InnerSlab", mp.bm_box((0.0, -4.0, 0.50), (8.00, 8.00, 1.00)), stone, col, 0.015))
    _add_brass_grid_tile(parts, "BB", 0.0, -4.0, 1.00, brass, col)

    parts.append(_p("BB_TerraceS", mp.bm_box((0.0, -10.05, 0.49), (8.00, 4.10, 0.98)), basalt, col, 0.02))
    parts.append(_p("BB_PaverS", mp.bm_box((0.0, -10.00, 0.96), (7.92, 3.92, 0.08)), stone, col, 0.015))
    parts.append(_p("BB_SkirtS", mp.bm_box((0.0, -12.48, 0.34), (8.00, 0.96, 0.68)), basalt, col, 0.025))
    parts.append(_p("BB_CurbS", mp.bm_box((0.0, -12.02, 1.02), (8.00, 0.28, 0.14)), stone, col, 0.015))
    mp.add_riveted_iron_strap(parts, "BB_EdgeStrap", (0.0, -12.16, 0.92), (7.80, 0.08, 0.18), iron, col, rivet_count=6, rivet_axis="X", rivet_face="-Y")
    return parts


def _make_base_center_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Center 8x8m drafting tile (X=[-4,+4], Y=[-4,+4], Z=[0,1.00]) replacing BaseCenter_01 & Foundation_Concrete_8x1."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("BCT_UnderBase", mp.bm_box((0.0, 0.0, 0.35), (7.96, 7.96, 0.70)), basalt, col, 0.015))
    parts.append(_p("BCT_InnerSlab", mp.bm_box((0.0, 0.0, 0.85), (8.00, 8.00, 0.30)), stone, col, 0.015))
    _add_brass_grid_tile(parts, "BCT", 0.0, 0.0, 1.00, brass, col)
    return parts


def _make_top_corner_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Upper Corner Crown (X=[0,8.55], Y=[-8.55,0], Z=[0,8.04]) + gothic cornice truss arms & gilded spire finial."""
    stone = mats["M_FF_DressedStone"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    px, py = 8.28, -8.28
    # Upper column rising from Z=0..7.78m
    parts.append(_p("TC_ColCore", mp.bm_box((px, py, 3.88), (0.56, 0.56, 7.76)), iron, col, 0.02))
    parts.append(_p("TC_ColInlayA", mp.bm_box((px, py, 3.88), (0.62, 0.30, 7.40)), mahog, col, 0.012))
    parts.append(_p("TC_ColInlayB", mp.bm_box((px, py, 3.88), (0.30, 0.62, 7.40)), mahog, col, 0.012))
    for rz in (0.40, 3.80, 7.20):
        parts.append(_p(f"TC_ColBand_{rz:.1f}", mp.bm_box((px, py, rz), (0.72, 0.72, 0.22)), gold, col, 0.012))

    # Sculpted stone & gilded corner capital + spire finial (Z = 7.65 .. 8.95 m)
    parts.append(_p("TC_Capital", mp.bm_box((px, py, 7.82), (0.96, 0.96, 0.42)), stone, col, 0.02))
    parts.append(_p("TC_FinialBase", mp.bm_cylinder((px, py, 8.15), 0.46, 0.24, 8, "Z"), brass, col, 0.015))
    parts.append(_p("TC_FinialSpire", mp.bm_cylinder((px, py, 8.62), 0.24, 0.72, 8, "Z", radius2=0.04), gold, col, 0.01))

    # Twin Perimeter Roof Truss Cornice Arms (along -X to 0 and +Y to 0) + Diagonal Gothic Knee Braces
    parts.append(_p("TC_ArmX", mp.bm_box((4.25, py, 7.78), (8.50, 0.52, 0.46)), iron, col, 0.02))
    parts.append(_p("TC_ArmXCap", mp.bm_box((4.25, py, 8.04), (8.55, 0.60, 0.14)), brass, col, 0.012))
    parts.append(_p("TC_KneeX", mp.bm_beam((px - 0.15, py, 6.25), (px - 1.85, py, 7.68), 0.24, 0.24), brass, col, 0.012))

    parts.append(_p("TC_ArmY", mp.bm_box((px, -4.25, 7.78), (0.52, 8.50, 0.46)), iron, col, 0.02))
    parts.append(_p("TC_ArmYCap", mp.bm_box((px, -4.25, 8.04), (0.60, 8.55, 0.14)), brass, col, 0.012))
    parts.append(_p("TC_KneeY", mp.bm_beam((px, py + 0.15, 6.25), (px, py + 1.85, 7.68), 0.24, 0.24), brass, col, 0.012))
    return parts


def _make_beam_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Perimeter Girder Segment (X=[-0.26,+0.26], Y=[-0.26,+0.26], Z=[-4.0,+4.04]) w/ Brass Flange & Gold Collars."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mahog = mats["M_FF_Mahogany"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Bm_Core", mp.bm_box((0.0, 0.0, 0.02), (0.44, 0.44, 8.04)), iron, col, 0.02))
    parts.append(_p("Bm_RibX", mp.bm_box((0.0, 0.0, 0.02), (0.50, 0.22, 8.00)), mahog, col, 0.012))
    parts.append(_p("Bm_RibY", mp.bm_box((0.0, 0.0, 0.02), (0.22, 0.50, 8.00)), brass, col, 0.012))
    for cz in (-3.60, -1.80, 0.00, +1.80, +3.60):
        parts.append(_p(f"Bm_Collar_{cz:.1f}", mp.bm_box((0.0, 0.0, cz), (0.56, 0.56, 0.20)), gold, col, 0.012))
    return parts


def _export_mesh(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    texels: float = 0.36,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    parts = builder(mats, col)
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
        cam_lens=38.0,
        texels_per_meter=texels,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _render_composite_pavilion() -> None:
    """Render an assembled Drafting Pavilion corner + Lectern showcase for UI icon & composite QA."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    def _spawn(fn, offset: tuple[float, float, float], rot_z_deg: float = 0.0) -> None:
        rot_m = Vector(offset)
        for o in fn(mats, col):
            mp.apply_box_uv(o.data, 0.32, True)
            mp.apply_weighted_normals(o)
            if rot_z_deg != 0.0:
                o.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
            o.location = rot_m

    # Miniature corner bay composition: BaseCorner + flanking BaseBetween + Lectern + TopCorner + TopBeam
    _spawn(_make_base_corner_parts, (0.0, 0.0, 0.0))
    _spawn(_make_base_between_parts, (-4.0, 0.0, 0.0))
    _spawn(_make_lectern_parts, (-4.0, -10.0, 1.0))
    _spawn(_make_top_corner_parts, (0.0, 0.0, 9.04))

    cam_loc = Vector((23.5, -34.0, 21.5))
    target = Vector((2.2, -5.8, 7.2))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 32.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in LARGE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_DraftingPavilion.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_DraftingPavilion_256.png", ICON_DIR / "T_Icon_DraftingPavilion_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_DraftingPavilion_Composite.png", cam_loc, target, cam_lens=32.0)


def main() -> int:
    _export_mesh(
        "SM_FF_DraftingLectern",
        _make_lectern_parts,
        [
            ("UCX_SM_FF_DraftingLectern_Desk", (-1.65, -0.25, 0.72), (2.88, 1.32, 1.44)),
            ("UCX_SM_FF_DraftingLectern_Canopy", (0.0, -0.26, 2.70), (6.50, 1.85, 0.56)),
            ("UCX_SM_FF_DraftingLectern_PostL", (-3.05, +0.34, 1.25), (0.30, 0.30, 2.50)),
            ("UCX_SM_FF_DraftingLectern_PostR", (+2.98, +0.34, 1.25), (0.30, 0.30, 2.50)),
        ],
        Vector((4.8, -6.4, 3.6)),
        Vector((0.0, -0.2, 1.3)),
        SMALL_LIGHTS,
        texels=0.65,
    )
    _export_mesh(
        "SM_FF_DraftingPavilion_BaseCorner",
        _make_base_corner_parts,
        [
            ("UCX_SM_FF_DraftingPavilion_BaseCorner_Floor", (6.25, -6.25, 0.50), (12.50, 12.50, 1.00)),
            ("UCX_SM_FF_DraftingPavilion_BaseCorner_Pillar", (8.30, -8.30, 5.02), (0.76, 0.76, 8.04)),
        ],
        Vector((18.5, -20.5, 13.5)),
        Vector((6.0, -6.0, 3.8)),
        LARGE_LIGHTS,
        texels=0.28,
    )
    _export_mesh(
        "SM_FF_DraftingPavilion_BaseBetween",
        _make_base_between_parts,
        [("UCX_SM_FF_DraftingPavilion_BaseBetween_Deck", (0.0, -6.25, 0.50), (8.00, 12.50, 1.00))],
        Vector((11.5, -16.5, 7.5)),
        Vector((0.0, -6.2, 0.6)),
        LARGE_LIGHTS,
        texels=0.28,
    )
    _export_mesh(
        "SM_FF_DraftingPavilion_BaseCenter",
        _make_base_center_parts,
        [("UCX_SM_FF_DraftingPavilion_BaseCenter_Tile", (0.0, 0.0, 0.50), (8.00, 8.00, 1.00))],
        Vector((9.5, -10.5, 6.2)),
        Vector((0.0, 0.0, 0.5)),
        LARGE_LIGHTS,
        texels=0.28,
    )
    _export_mesh(
        "SM_FF_DraftingPavilion_TopCorner",
        _make_top_corner_parts,
        [
            ("UCX_SM_FF_DraftingPavilion_TopCorner_Pillar", (8.28, -8.28, 3.90), (0.72, 0.72, 7.80)),
            ("UCX_SM_FF_DraftingPavilion_TopCorner_ArmX", (4.25, -8.28, 7.80), (8.50, 0.62, 0.60)),
            ("UCX_SM_FF_DraftingPavilion_TopCorner_ArmY", (8.28, -4.25, 7.80), (0.62, 8.50, 0.60)),
        ],
        Vector((15.5, -17.0, 11.2)),
        Vector((5.0, -5.0, 5.0)),
        LARGE_LIGHTS,
        texels=0.34,
    )
    _export_mesh(
        "SM_FF_DraftingPavilion_Beam",
        _make_beam_parts,
        [("UCX_SM_FF_DraftingPavilion_Beam_01", (0.0, 0.0, 0.02), (0.54, 0.54, 8.04))],
        Vector((6.8, -7.2, 4.2)),
        Vector((0.0, 0.0, 0.0)),
        SMALL_LIGHTS,
        texels=0.45,
    )
    _render_composite_pavilion()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
