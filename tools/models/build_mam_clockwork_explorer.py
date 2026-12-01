#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Clockwork Explorer (BP_Explorer_C / BP_Explorer_Proxy_C, Wave 4c):
  - SM_FF_ClockworkExplorer_Body   -> Attached to SK_Explorer BodyJoint=(0,0,0) (NEVER grounded/recentered!)
  - SM_FF_ClockworkExplorer_Wheel  -> Attached to wheel_front_l/r, wheel_back_l/r (centered (0,0,0), r=0.640 m)
  - SM_FF_ClockworkExplorer_Proxy  -> Combined BP_Explorer_Proxy_C / Hologram / Icon mesh (T_Icon_ClockworkExplorer_{256,512})

Verified SK_Explorer.glb bone coordinates (m):
  +X = FRONT, -X = REAR, +Z = UP
  FL = (+2.754, +1.394, +0.640)
  FR = (+2.754, -1.394, +0.640)
  BL = (-1.817, +1.394, +0.640)
  BR = (-1.817, -1.394, +0.640)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_clockwork_explorer.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

MESH_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ICON_DIR.mkdir(parents=True, exist_ok=True)
BLEND_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

EXPLORER_WHEEL_POSITIONS = [
    (+2.754, +1.394, +0.640),
    (+2.754, -1.394, +0.640),
    (-1.817, +1.394, +0.640),
    (-1.817, -1.394, +0.640),
]

LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -8.5, 9.0)), 2200.0, 5.5),
    ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.0)), 950.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.0, 8.5, 8.5)), 1250.0, 5.5),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _assemble_body(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], include_gear: bool = True) -> list[bpy.types.Object]:
    mahogany = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    leather = mats["M_FF_Leather"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Forged iron lower belly skid frame & main longitudinal chassis rails (X=-2.25..+3.10, Z=0.58..0.88)
    parts.append(mp.create_part("Exp_BellySkid", mp.bm_box((+0.35, 0.0, 0.64), (4.60, 1.48, 0.18)), iron, col, 0.0))
    parts.append(mp.create_part("Exp_FrontBumper", mp.bm_box((+3.08, 0.0, 0.78), (0.34, 1.84, 0.24)), iron, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Exp_BullBar", mp.bm_beam((+3.18, -0.78, 0.90), (+3.26, -0.62, 1.32), 0.08, 0.08), brass, col, 0.0))
    parts.append(mp.create_part("Exp_BullBarR", mp.bm_beam((+3.18, +0.78, 0.90), (+3.26, +0.62, 1.32), 0.08, 0.08), brass, col, 0.0))
    parts.append(mp.create_part("Exp_BullTop", mp.bm_beam((+3.26, -0.64, 1.32), (+3.26, +0.64, 1.32), 0.09, 0.09), brass, col, 0.0))

    # 2. Sloped mahogany scout hood & brass grille nose (+X=+1.05..+3.02)
    parts.append(mp.create_part("Exp_Hood", mp.bm_frustum(0.74, 1.42, 0.96, 0.88, 0.76, 0.68, cx=2.05), mahogany, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Exp_HoodSpine", mp.bm_box((+2.05, 0.0, 1.44), (1.42, 0.18, 0.08)), brass, col, 0.0))
    parts.append(mp.create_part("Exp_NoseGrille", mp.bm_box((+2.96, 0.0, 1.06), (0.14, 1.15, 0.42)), iron, col, 0.0))
    for sy in (-0.52, +0.52):
        parts.append(mp.create_part(f"Exp_HeadlightRim_{sy:.2f}", mp.bm_tube_ring((+3.02, sy, 1.12), 0.16, 0.12, 0.12, 10, "X"), brass, col, 0.0))
        parts.append(mp.create_part(f"Exp_HeadlightCore_{sy:.2f}", mp.bm_cylinder((+3.06, sy, 1.12), 0.11, 0.06, 10, "X"), cyan, col, 0.0))

    # 3. Cockpit tub, leather scout seat & angled brass steering wheel (X=-0.35..+1.10)
    parts.append(mp.create_part("Exp_CockpitFloor", mp.bm_box((+0.35, 0.0, 0.80), (1.65, 1.68, 0.16)), oak, col, 0.0))
    for sy in (-0.82, +0.82):
        parts.append(mp.create_part(f"Exp_SideSill_{sy:.2f}", mp.bm_box((+0.35, sy, 1.08), (1.62, 0.16, 0.44)), mahogany, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Exp_SeatCushion", mp.bm_box((+0.12, 0.0, 1.00), (0.64, 0.72, 0.18)), leather, col, 0.0))
    parts.append(mp.create_part("Exp_SeatBack", mp.bm_box((-0.18, 0.0, 1.44), (0.18, 0.68, 0.78), rot_deg=(0.0, -14.0, 0.0)), leather, col, 0.0))
    parts.append(mp.create_part("Exp_Dash", mp.bm_box((+1.06, 0.0, 1.38), (0.28, 1.48, 0.36)), mahogany, col, 0.0))
    parts.append(mp.create_part("Exp_SteerCol", mp.bm_beam((+1.04, 0.0, 1.42), (+0.78, 0.0, 1.72), 0.06, 0.06), iron, col, 0.0))
    parts.append(mp.create_part("Exp_SteerWheel", mp.bm_tube_ring((+0.76, 0.0, 1.74), 0.22, 0.17, 0.05, 12, "X"), brass, col, 0.0))

    # 4. Sculpted Brass & Wrought-Iron Tubular Roll Cage (Z=1.20..2.28)
    for sy in (-0.84, +0.84):
        parts.append(mp.create_part(f"Exp_CageFront_{sy:.2f}", mp.bm_beam((+1.16, sy, 1.24), (+0.48, sy * 0.88, 2.22), 0.09, 0.09), brass, col, 0.0))
        parts.append(mp.create_part(f"Exp_CageTop_{sy:.2f}", mp.bm_beam((+0.48, sy * 0.88, 2.22), (-1.22, sy * 0.86, 2.18), 0.09, 0.09), iron, col, 0.0))
        parts.append(mp.create_part(f"Exp_CageRear_{sy:.2f}", mp.bm_beam((-1.22, sy * 0.86, 2.18), (-2.12, sy * 0.88, 1.28), 0.09, 0.09), brass, col, 0.0))
    for rx in (+0.48, -0.35, -1.22):
        parts.append(mp.create_part(f"Exp_RoofCross_{rx:.2f}", mp.bm_beam((rx, -0.74, 2.20), (rx, +0.74, 2.20), 0.08, 0.08), brass, col, 0.0))
    parts.append(mp.create_part("Exp_WindDeflector", mp.bm_box((+0.88, 0.0, 1.66), (0.08, 1.44, 0.34), rot_deg=(0.0, -32.0, 0.0)), iron, col, 0.0))

    # 5. Rear Clockwork Powerplant, Brass Flywheel & Copper Twin Exhausts + Workbench Trunk (-X=-2.25..-0.40)
    parts.append(mp.create_part("Exp_EngineDeck", mp.bm_box((-1.32, 0.0, 1.06), (1.78, 1.56, 0.72)), iron, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Exp_WorkbenchChest", mp.bm_box((-0.92, 0.0, 1.54), (0.82, 1.36, 0.32)), oak, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Exp_WorkbenchRim", mp.bm_box((-0.92, 0.0, 1.54), (0.86, 1.40, 0.10)), brass, col, 0.0))
    parts.append(mp.create_part("Exp_CoreBoiler", mp.bm_cylinder((-1.78, 0.0, 1.32), 0.44, 0.78, 12, "X"), copper, col, 0.0))
    if include_gear:
        parts.append(mp.create_part("Exp_ClockGear", mp.bm_spur_gear((-1.78, +0.88, 1.38), 0.42, 0.34, 0.14, 0.14, n_teeth=12, axis="Y"), gold, col, 0.0))
        parts.append(mp.create_part("Exp_ClockGearR", mp.bm_spur_gear((-1.78, -0.88, 1.38), 0.42, 0.34, 0.14, 0.14, n_teeth=12, axis="Y"), gold, col, 0.0))
    for sy in (-0.52, +0.52):
        parts.append(mp.create_part(f"Exp_ExhaustPipe_{sy:.2f}", mp.bm_beam((-1.95, sy, 1.42), (-2.38, sy, 1.88), 0.11, 0.11), copper, col, 0.0))
        parts.append(mp.create_part(f"Exp_ExhaustTip_{sy:.2f}", mp.bm_tube_ring((-2.38, sy, 1.88), 0.08, 0.055, 0.08, 10, "Z"), brass, col, 0.0))

    # 6. 4 Outward Brass Suspension Wishbone Arms connecting chassis rails cleanly to wheel hubs
    for wx, wy, wz in EXPLORER_WHEEL_POSITIONS:
        sgn_y = 1.0 if wy > 0.0 else -1.0
        parts.append(mp.create_part(f"Exp_SuspA_{wx:.1f}_{wy:.1f}", mp.bm_beam((wx, sgn_y * 0.72, 0.72), (wx, wy - sgn_y * 0.22, wz), 0.10, 0.10), iron, col, 0.0))
        parts.append(mp.create_part(f"Exp_SuspB_{wx:.1f}_{wy:.1f}", mp.bm_beam((wx, sgn_y * 0.68, 1.04), (wx, wy - sgn_y * 0.22, wz + 0.10), 0.09, 0.09), brass, col, 0.0))

    return parts


def _assemble_wheel(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], center: tuple[float, float, float] = (0.0, 0.0, 0.0), tag: str = "W") -> list[bpy.types.Object]:
    """Rugged Explorer wheel (radius=0.640m, width=0.56m, rolling axis Y)."""
    cx, cy, cz = center
    iron = mats["M_FF_WroughtIron"]
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part(f"Wheel_Tire_{tag}", mp.bm_tube_ring((cx, cy, cz), 0.615, 0.425, 0.50, 16, "Y"), leather, col, 0.0, sharp_angle_deg=55.0))
    parts.append(mp.create_part(f"Wheel_Rim_{tag}", mp.bm_tube_ring((cx, cy, cz), 0.440, 0.350, 0.44, 12, "Y"), iron, col, 0.0))
    parts.append(mp.create_part(f"Wheel_Hub_{tag}", mp.bm_cylinder((cx, cy, cz), 0.18, 0.56, 10, "Y"), brass, col, 0.0))
    for k in range(4):
        ang = k * 45.0
        parts.append(mp.create_part(f"Wheel_Spoke_{tag}_{k}", mp.bm_box((cx, cy, cz), (0.74, 0.14, 0.10), rot_deg=(0.0, ang, 0.0)), mahogany, col, 0.0))
    # 8 iron off-road traction cleats reaching exactly r=0.640m
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        lx = cx + 0.618 * math.cos(th)
        lz = cz + 0.618 * math.sin(th)
        parts.append(mp.create_part(f"Wheel_Cleat_{tag}_{k}", mp.bm_box((lx, cy, lz), (0.045, 0.48, 0.095), rot_deg=(0.0, -math.degrees(th), 0.0)), iron, col, 0.0))
    return parts


def build_explorer_body() -> None:
    col, mats = _setup_scene()
    parts = _assemble_body(col, mats, include_gear=True)
    _check_budget("SM_FF_ClockworkExplorer_Body", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ClockworkExplorer_Body",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ClockworkExplorer_Body_01", (0.35, 0.0, 1.38), (5.50, 2.05, 1.78))],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((7.2, -7.8, 4.4)),
        target=Vector((0.35, 0.0, 1.25)),
        lights=LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ClockworkExplorer_Body.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkExplorer_Body.fbx",
        cam_lens=44.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkExplorer_Body.png",
    )


def build_explorer_wheel() -> None:
    col, mats = _setup_scene()
    parts = _assemble_wheel(col, mats, (0.0, 0.0, 0.0), "Single")
    _check_budget("SM_FF_ClockworkExplorer_Wheel", parts, 2500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ClockworkExplorer_Wheel",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ClockworkExplorer_Wheel_01", (0.0, 0.0, 0.0), (1.28, 0.56, 1.28))],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((2.1, -2.4, 1.3)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=[
            ("Studio_Key_Light", Vector((4.0, -4.5, 4.5)), 800.0, 3.0),
            ("Studio_Fill_Light", Vector((-4.0, -3.0, 2.5)), 400.0, 4.0),
            ("Studio_Rim_Light", Vector((-2.5, 4.0, 3.5)), 600.0, 3.0),
        ],
        blend_out=BLEND_DIR / "SM_FF_ClockworkExplorer_Wheel.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkExplorer_Wheel.fbx",
        cam_lens=48.0,
        texels_per_meter=0.8,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkExplorer_Wheel.png",
    )


def build_explorer_proxy() -> None:
    col, mats = _setup_scene()
    parts = _assemble_body(col, mats, include_gear=True)
    for idx, wpos in enumerate(EXPLORER_WHEEL_POSITIONS):
        parts.extend(_assemble_wheel(col, mats, wpos, f"P{idx}"))
    _check_budget("SM_FF_ClockworkExplorer_Proxy", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ClockworkExplorer_Proxy",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ClockworkExplorer_Proxy_01", (0.45, 0.0, 1.15), (5.75, 3.40, 2.30))],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((7.4, -7.8, 4.6)),
        target=Vector((0.40, 0.0, 1.10)),
        lights=LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ClockworkExplorer_Proxy.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkExplorer_Proxy.fbx",
        icon_256=ICON_DIR / "T_Icon_ClockworkExplorer_256.png",
        icon_512=ICON_DIR / "T_Icon_ClockworkExplorer_512.png",
        cam_lens=42.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkExplorer_Proxy.png",
    )


def main() -> int:
    build_explorer_body()
    build_explorer_wheel()
    build_explorer_proxy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
