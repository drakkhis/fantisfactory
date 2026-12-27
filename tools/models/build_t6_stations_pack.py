#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 Railway Stations, Platforms, Catwalk, Buffer Stop & Semaphores
(Tier 9 Pure Procedural BMesh + Swept Gothic Rib Architecture):
  1. SM_FF_GrandRailwayTerminal       (Build_TrainStation_C, 12 sockets, <= 15k tris)
  2. SM_FF_SolidFreightPlatform       (Build_TrainDockingStation_C, 12 sockets, 4 belt ports, <= 14k tris)
  3. SM_FF_FluidFreightPlatform       (Build_TrainDockingStationLiquid_C, 12 sockets, 4 pipe ports, <= 14k tris)
  4. SM_FF_StoneRailPlatform          (Build_TrainPlatformEmpty_C, 12 sockets, <= 5k tris)
  5. SM_FF_CatwalkRailPlatform        (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C, <= 5k tris)
  6. SM_FF_IronBufferStop             (Build_RailroadEndStop_C, <= 4.5k tris)
  7. SM_FF_ArcaneBlockSemaphore_{R,L} (Build_RailroadBlockSignal_C, sole M_FF_EmberGlow beacon slot, <= 4.5k tris)
  8. SM_FF_ArcanePathSemaphore_{R,L}  (Build_RailroadPathSignal_C, astrolabe crown + M_FF_EmberGlow, <= 4.5k tris)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_stations_pack.py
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
import build_t5_machines_pack as t5_mach  # noqa: E402
import build_t9_machines_pack as t9  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "railways"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

STATION_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -38.0, 36.0)), 26000.0, 20.0),
    ("Studio_Fill_Light", Vector((-32.0, -26.0, 22.0)), 12000.0, 24.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 30.0)), 15000.0, 20.0),
]

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((20.0, -22.0, 22.0)), 12000.0, 14.0),
    ("Studio_Fill_Light", Vector((-18.0, -14.0, 12.0)), 5400.0, 16.0),
    ("Studio_Rim_Light", Vector((-14.0, 20.0, 18.0)), 7200.0, 14.0),
]


def _ue_sockets(pts: list[tuple[str, float, float, float]]) -> list[tuple[str, tuple[float, float, float]]]:
    return [(n, (x / 100.0, -y / 100.0, z / 100.0)) for n, x, y, z in pts]


STATION_SOCKETS = _ue_sockets([
    ("Foot_01", 758.0, 728.4, 68.2), ("Foot_02", 758.3, 1081.9, 68.2),
    ("Foot_03", -789.7, 1087.4, 68.2), ("Foot_04", -790.1, 732.8, 68.2),
    ("Foot_05", 760.5, -733.3, 68.2), ("Foot_06", 760.5, -1082.9, 68.2),
    ("foot_07", -790.1, -731.6, 68.2), ("foot_08", 760.5, -1437.9, 68.2),
    ("foot_09", 758.3, 1436.9, 68.2), ("foot_10", -789.7, 1437.4, 68.2),
    ("foot_11", -790.1, -1081.6, 68.2), ("foot_12", -790.1, -1441.6, 68.2),
])

SOLID_DOCK_SOCKETS = _ue_sockets([
    ("Foot_01", 767.3, 727.3, 68.3), ("Foot_02", 767.3, 1083.3, 68.3),
    ("Foot_03", 767.3, 1438.3, 68.3), ("Foot_04", -771.3, 1442.3, 68.3),
    ("Foot_05", 767.3, -1083.1, 68.3), ("Foot_06", -771.3, 733.1, 68.3),
    ("foot_07", -771.3, 1082.3, 68.3), ("foot_08", -771.3, -723.1, 68.3),
    ("foot_09", -771.3, -1092.0, 68.3), ("foot_10", 767.3, -730.9, 68.3),
    ("foot_11", 767.3, -1438.1, 68.3), ("foot_12", -771.3, -1437.0, 68.3),
])

FLUID_DOCK_SOCKETS = _ue_sockets([
    ("Foot_01", 760.0, -735.0, 70.0), ("Foot_02", 760.0, -1085.0, 70.0),
    ("Foot_03", 760.0, -1445.0, 70.0), ("Foot_04", 760.0, 725.0, 70.0),
    ("Foot_05", 760.0, 1085.0, 70.0), ("Foot_06", 760.0, 1440.0, 70.0),
    ("foot_07", -790.0, 1435.0, 70.0), ("foot_08", -790.0, 1085.0, 70.0),
    ("foot_09", -790.0, 725.0, 70.0), ("foot_10", -790.0, -735.0, 70.0),
    ("foot_11", -790.0, -1085.0, 70.0), ("foot_12", -790.0, -1435.0, 70.0),
])

EMPTY_PLATFORM_SOCKETS = _ue_sockets([
    ("Foot_01", 761.4, 727.8, 70.1), ("Foot_02", 761.4, 1086.5, 70.1),
    ("Foot_03", -791.8, 1086.5, 70.1), ("Foot_04", -791.8, 731.5, 70.1),
    ("Foot_05", -786.8, -719.8, 70.1), ("Foot_06", -791.8, -1078.2, 70.1),
    ("foot_07", 761.5, -1083.2, 70.1), ("foot_08", 761.5, -733.0, 70.1),
    ("foot_09", 761.5, -1438.2, 70.1), ("foot_10", 761.4, 1436.5, 70.1),
    ("foot_11", -791.8, -1438.2, 70.1), ("foot_12", -791.8, 1436.5, 70.1),
])


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    smooth: bool = True,
    sharp_deg: float = 42.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


def _add_elevated_concourse_bay(
    parts: list[bpy.types.Object],
    prefix: str,
    y_sign: float,
    x_span: float,
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    include_piers: bool = True,
    y_center: float = 9.93,
    width_y: float = 3.10,
    deck_z: float = 7.72,
    ladder_gap_x: float | None = None,
) -> None:
    """
    Standardized Z = 7.72 m (walkable oak top Z = 7.79 m) elevated Gothic concourse balcony
    matching SM_TrainCatwalk_02 (|Y| in [8.38, 11.48]).
    When ladder_gap_x is set, opens a 1.16 x 1.00 m hatch at |Y|=[11.48, 12.48] surrounded by a
    wrap-around mantle landing (|Y|=[12.48, 14.10]), iron ladder rungs, and grounded backing pier.
    """
    basalt, stone, iron, mithril, brass, oak, ember = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_WarmOak"], m["M_FF_EmberGlow"],
    )
    cy = y_sign * y_center
    hy = 0.5 * width_y

    parts.append(_p(f"{prefix}_DeckStone", mp.bm_box((0.0, cy, deck_z - 0.14), (x_span, width_y, 0.24)), mithril, col, 0.015))
    parts.append(_p(f"{prefix}_DeckOak", mp.bm_box((0.0, cy, deck_z + 0.02), (x_span - 0.08, width_y - 0.34, 0.10)), oak, col, 0.01))
    for jx in (-5.60, -2.80, 0.0, +2.80, +5.60):
        if abs(jx) <= 0.5 * x_span - 0.45:
            parts.append(_p(f"{prefix}_Joist_{jx:+.1f}", mp.bm_box((jx, cy, deck_z - 0.31), (0.24, width_y - 0.24, 0.18)), iron, col, 0.008))
    for edge_s in (-1.0, 1.0):
        ey = cy + edge_s * (hy - 0.08)
        parts.append(_p(f"{prefix}_Fascia_{edge_s:+.0f}", mp.bm_box((0.0, ey, deck_z - 0.14), (x_span, 0.16, 0.34)), iron, col, 0.01))
        parts.append(_p(f"{prefix}_Molding_{edge_s:+.0f}", mp.bm_box((0.0, ey + edge_s * 0.06, deck_z - 0.02), (x_span, 0.08, 0.10)), brass, col, 0.006))
        is_outer_edge = (edge_s * y_sign) > 0.0
        if is_outer_edge and ladder_gap_x is not None:
            gap_l = ladder_gap_x - 1.60
            gap_r = ladder_gap_x + 1.60
            if gap_l > -0.5 * x_span + 0.25:
                mp.add_catwalk_railing(
                    parts,
                    f"{prefix}_Rail_{edge_s:+.0f}_L",
                    [(-0.5 * x_span + 0.25, ey, deck_z + 0.07), (gap_l, ey, deck_z + 0.07)],
                    iron,
                    col,
                    height=0.96,
                    mid_rail=True,
                    closed=False,
                    post_w=0.09,
                    rail_w=0.07,
                )
            if gap_r < 0.5 * x_span - 0.25:
                mp.add_catwalk_railing(
                    parts,
                    f"{prefix}_Rail_{edge_s:+.0f}_R",
                    [(gap_r, ey, deck_z + 0.07), (+0.5 * x_span - 0.25, ey, deck_z + 0.07)],
                    iron,
                    col,
                    height=0.96,
                    mid_rail=True,
                    closed=False,
                    post_w=0.09,
                    rail_w=0.07,
                )
        else:
            mp.add_catwalk_railing(
                parts,
                f"{prefix}_Rail_{edge_s:+.0f}",
                [(-0.5 * x_span + 0.25, ey, deck_z + 0.07), (0.0, ey, deck_z + 0.07), (+0.5 * x_span - 0.25, ey, deck_z + 0.07)],
                iron,
                col,
                height=0.96,
                mid_rail=True,
                closed=False,
                post_w=0.09,
                rail_w=0.07,
            )

    if ladder_gap_x is not None:
        lx = ladder_gap_x
        parts.append(_p(f"{prefix}_WingStoneL", mp.bm_box((lx - 1.09, y_sign * 11.98, deck_z - 0.14), (1.02, 1.00, 0.24)), mithril, col, 0.012))
        parts.append(_p(f"{prefix}_WingOakL", mp.bm_box((lx - 1.09, y_sign * 11.98, deck_z + 0.02), (0.94, 0.94, 0.10)), oak, col, 0.008))
        parts.append(_p(f"{prefix}_WingStoneR", mp.bm_box((lx + 1.09, y_sign * 11.98, deck_z - 0.14), (1.02, 1.00, 0.24)), mithril, col, 0.012))
        parts.append(_p(f"{prefix}_WingOakR", mp.bm_box((lx + 1.09, y_sign * 11.98, deck_z + 0.02), (0.94, 0.94, 0.10)), oak, col, 0.008))
        parts.append(_p(f"{prefix}_LandStone", mp.bm_box((lx, y_sign * 13.29, deck_z - 0.14), (3.20, 1.62, 0.24)), mithril, col, 0.012))
        parts.append(_p(f"{prefix}_LandOak", mp.bm_box((lx, y_sign * 13.29, deck_z + 0.02), (3.06, 1.48, 0.10)), oak, col, 0.008))
        parts.append(_p(f"{prefix}_LandFasciaB", mp.bm_box((lx, y_sign * 14.02, deck_z - 0.14), (3.20, 0.16, 0.34)), iron, col, 0.008))
        parts.append(_p(f"{prefix}_LandMoldingB", mp.bm_box((lx, y_sign * 14.08, deck_z - 0.02), (3.24, 0.08, 0.10)), brass, col, 0.006))
        for xs_l in (-1.52, +1.52):
            parts.append(_p(f"{prefix}_LandFasciaS_{xs_l:+.2f}", mp.bm_box((lx + xs_l, y_sign * 12.79, deck_z - 0.14), (0.16, 2.62, 0.34)), iron, col, 0.008))
        parts.append(_p(f"{prefix}_LadderPier", mp.bm_box((lx, y_sign * 13.115, 4.23), (1.70, 1.27, 6.46)), stone, col, 0.015))
        t5_mach._add_ladder_run(
            parts,
            f"{prefix}_LadderRungs",
            (lx, y_sign * 12.36, 1.00),
            6.80,
            "-Y" if y_sign > 0 else "+Y",
            iron,
            col,
            width=0.62,
            step=0.48,
        )
        mp.add_catwalk_railing(
            parts,
            f"{prefix}_LandRail",
            [
                (lx - 1.52, y_sign * 11.40, deck_z + 0.07),
                (lx - 1.52, y_sign * 14.02, deck_z + 0.07),
                (lx + 1.52, y_sign * 14.02, deck_z + 0.07),
                (lx + 1.52, y_sign * 11.40, deck_z + 0.07),
            ],
            iron,
            col,
            height=0.96,
            mid_rail=True,
            closed=False,
            post_w=0.09,
            rail_w=0.07,
        )

    # Ornate corner newel lanterns with gothic iron cages (no bare glowing cubes!)
    for ex in (-0.5 * x_span + 0.45, +0.5 * x_span - 0.45):
        ny = cy - y_sign * (hy - 0.12)
        parts.append(_p(f"{prefix}_Newel_{ex:+.1f}", mp.bm_box((ex, ny, deck_z + 0.62), (0.24, 0.24, 1.15)), brass, col, 0.0))
        parts.append(_p(f"{prefix}_LampSill_{ex:+.1f}", mp.bm_box((ex, ny, deck_z + 1.18), (0.30, 0.30, 0.08)), iron, col, 0.0))
        parts.append(_p(f"{prefix}_Lamp_{ex:+.1f}", mp.bm_cylinder((ex, ny, deck_z + 1.32), 0.11, 0.24, 8, "Z"), ember, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_LampCap_{ex:+.1f}", mp.bm_cylinder((ex, ny, deck_z + 1.50), 0.20, 0.16, 8, "Z", radius2=0.04), brass, col, 0.0))
        for kx, ky in ((-0.11, -0.11), (+0.11, -0.11), (+0.11, +0.11), (-0.11, +0.11)):
            parts.append(_p(f"{prefix}_LampBar_{ex:+.1f}_{kx:+.2f}_{ky:+.2f}", mp.bm_box((ex + kx, ny + ky, deck_z + 1.32), (0.035, 0.035, 0.26)), iron, col, 0.0))

    if include_piers:
        for px in (-5.60, 0.0, +5.60):
            parts.append(_p(f"{prefix}_PierBase_{px:+.1f}", mp.bm_frustum(0.96, 1.85, 0.92, 0.92, 0.68, 0.68, cx=px, cy=cy), basalt, col, 0.015))
            parts.append(_p(f"{prefix}_PierShaft_{px:+.1f}", mp.bm_frustum(1.85, deck_z - 0.28, 0.56, 0.56, 0.46, 0.46, cx=px, cy=cy), stone, col, 0.012))
            parts.append(_p(f"{prefix}_PierMid_{px:+.1f}", mp.bm_box((px, cy, 4.45), (0.98, 0.98, 0.22)), brass, col, 0.0))
            parts.append(_p(f"{prefix}_PierCap_{px:+.1f}", mp.bm_box((px, cy, deck_z - 0.34), (1.30, 1.55, 0.28)), mithril, col, 0.012))
            for brace_s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_Corbel_{px:+.1f}_{brace_s:+.0f}", mp.bm_beam((px, cy, deck_z - 1.75), (px + brace_s * 1.55, cy, deck_z - 0.24), 0.22, 0.22), iron, col, 0.0))
                parts.append(_p(f"{prefix}_CorbelArch_{px:+.1f}_{brace_s:+.0f}", mp.bm_beam((px, cy, deck_z - 1.10), (px + brace_s * 0.95, cy, deck_z - 0.24), 0.14, 0.14), brass, col, 0.0))


def _number_ucx(
    mesh_name: str,
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    """Generate UE5 FBX-compliant UCX_<MeshName>_NN hull names (strictly no extra underscores)."""
    return [(f"UCX_{mesh_name}_{idx:02d}", center, size) for idx, (center, size) in enumerate(boxes, start=1)]


def _append_concourse_ucx(
    boxes: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    y_sign: float,
    ladder_gap_x: float | None = None,
) -> None:
    """Append walkable elevated concourse slab, railings, support piers, and open-hatch ladder landing UCX hulls."""
    boxes.append(((0.0, y_sign * 9.93, 7.57), (15.95, 3.10, 0.44)))
    boxes.append(((0.0, y_sign * 8.46, 8.27), (15.90, 0.16, 0.96)))
    if ladder_gap_x is None:
        boxes.append(((0.0, y_sign * 11.40, 8.27), (15.90, 0.16, 0.96)))
    else:
        lx = ladder_gap_x
        gap_l = lx - 1.60
        gap_r = lx + 1.60
        if gap_l > -7.95:
            boxes.append(((0.5 * (-7.95 + gap_l), y_sign * 11.40, 8.27), (gap_l + 7.95, 0.16, 0.96)))
        if gap_r < 7.95:
            boxes.append(((0.5 * (gap_r + 7.95), y_sign * 11.40, 8.27), (7.95 - gap_r, 0.16, 0.96)))
        boxes.append(((lx - 1.09, y_sign * 11.98, 7.57), (1.02, 1.00, 0.44)))
        boxes.append(((lx + 1.09, y_sign * 11.98, 7.57), (1.02, 1.00, 0.44)))
        boxes.append(((lx, y_sign * 13.29, 7.57), (3.20, 1.62, 0.44)))
        boxes.append(((lx, y_sign * 13.115, 4.175), (1.70, 1.27, 6.35)))
        boxes.append(((lx, y_sign * 14.02, 8.27), (3.20, 0.16, 0.96)))
        boxes.append(((lx - 1.52, y_sign * 12.71, 8.27), (0.16, 2.66, 0.96)))
        boxes.append(((lx + 1.52, y_sign * 12.71, 8.27), (0.16, 2.66, 0.96)))
    for px in (-5.60, 0.0, +5.60):
        boxes.append(((px, y_sign * 9.93, 4.175), (1.05, 1.05, 6.35)))


def _add_gantry_framework(
    parts: list[bpy.types.Object],
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    prefix: str,
) -> None:
    """
    Shared Swept Gothic Gantry Frame & Power Insulator Arm (0.00, -20.25, +16.65) for Freight Platforms:
      - Tapered basalt/mithril corner towers + swept curved overhead crane arches strictly clear above Z >= 12.2m.
      - Track bed Z=0..0.16m; North pier Z=0..1.00m; South apron strictly Z<=0.82m (clear below Z=1.00 belt ports!).
    """
    basalt, stone, iron, mithril, brass, gold, cyan, aurora, star = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"],
        m["M_FF_Brass"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"],
    )

    parts.append(_p(f"{prefix}_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015))
    parts.append(_p(f"{prefix}_NorthPlat", mp.bm_box((0.0, +10.50, 0.50), (15.95, 12.80, 1.00)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_NorthEdge", mp.bm_box((0.0, +4.25, 1.02), (15.95, 0.56, 0.14)), brass, col, 0.01))
    parts.append(_p(f"{prefix}_NorthRune", mp.bm_box((0.0, +4.25, 1.11), (15.60, 0.12, 0.04)), cyan, col, 0.0, smooth=False))
    parts.append(_p(f"{prefix}_SouthPlat", mp.bm_box((0.0, -10.10, 0.41), (15.95, 11.72, 0.82)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_SouthEdge", mp.bm_box((0.0, -4.32, 0.84), (15.95, 0.52, 0.14)), brass, col, 0.01))

    # 4 Tapered Obsidian & Mithril Gantry Corner Towers + Swept Overhead Curved Crane Arches
    for sx in (-6.65, +6.65):
        for sy_s, y_pos, z_bot in ((-1.0, -14.75, 0.82), (1.0, +14.75, 1.00)):
            parts.append(_p(f"{prefix}_TowerBase_{sx:+.1f}_{sy_s:+.0f}", mp.bm_frustum(z_bot, z_bot + 1.85, 1.25, 1.25, 0.92, 0.92, cx=sx, cy=y_pos), basalt, col, 0.02))
            parts.append(_p(f"{prefix}_TowerShaft_{sx:+.1f}_{sy_s:+.0f}", mp.bm_frustum(z_bot + 1.85, 14.80, 0.82, 0.82, 0.68, 0.68, cx=sx, cy=y_pos), mithril, col, 0.018))
            parts.append(_p(f"{prefix}_TowerCap_{sx:+.1f}_{sy_s:+.0f}", mp.bm_box((sx, y_pos, 15.00), (1.68, 1.68, 0.38)), gold, col, 0.015))
            parts.append(_p(f"{prefix}_TowerSpire_{sx:+.1f}_{sy_s:+.0f}", mp.bm_frustum(15.20, 18.80, 0.72, 0.72, 0.14, 0.14, cx=sx, cy=y_pos), iron, col, 0.01))
            parts.append(_p(f"{prefix}_TowerFinial_{sx:+.1f}_{sy_s:+.0f}", mp.bm_octa_crystal((sx, y_pos, 19.35), 0.28, 0.78), aurora if sy_s > 0 else star, col, 0.0, smooth=False))

        # Swept curved arched crane girder sweeping smoothly from South Tower to Crown to North Tower
        arch_pts = [
            (sx, -14.75, 14.95),
            (sx, -10.80, 17.55),
            (sx, -5.20, 18.75),
            (sx, 0.0, 19.05),
            (sx, +5.20, 18.75),
            (sx, +10.80, 17.55),
            (sx, +14.75, 14.95),
        ]
        parts.append(_p(f"{prefix}_CraneArch_{sx:+.1f}", t9._bm_loft_rect_path(arch_pts, 1.05, 1.15, side_vec=(1.0, 0.0, 0.0)), mithril, col, 0.015))
        crest_pts = [(p[0], p[1], p[2] + 0.66) for p in arch_pts]
        parts.append(_p(f"{prefix}_CraneGoldCap_{sx:+.1f}", t9._bm_loft_rect_path(crest_pts, 0.56, 0.26, side_vec=(1.0, 0.0, 0.0)), gold, col, 0.01))
        for sy_s, y_pos in ((-1.0, -14.75), (1.0, +14.75)):
            parts.append(_p(f"{prefix}_TowerKneeY_{sx:+.1f}_{sy_s:+.0f}", mp.bm_beam((sx, y_pos, 12.40), (sx, sy_s * 11.40, 17.20), 0.24, 0.24), iron, col, 0.008))
        parts.append(_p(f"{prefix}_SouthKneeX_{sx:+.1f}", mp.bm_beam((sx, -14.75, 12.50), (sx - (1.85 if sx > 0 else -1.85), -14.75, 15.00), 0.22, 0.22), brass, col, 0.008))

    # Overhead Gantry Bridge Deck spanning X[-6.7..+6.7] at Z=18.2..20.1 + South Cross Lintel at Y=-14.75, Z=15.0
    parts.append(_p(f"{prefix}_BridgeGirder", mp.bm_box((0.0, 0.0, 18.85), (14.40, 3.40, 1.10)), iron, col, 0.02))
    parts.append(_p(f"{prefix}_BridgeCanopy", mp.bm_frustum(19.38, 20.08, 7.35, 1.85, 5.20, 0.72, cx=0.0, cy=0.0), mithril, col, 0.018))
    parts.append(_p(f"{prefix}_BridgeCrest", mp.bm_box((0.0, 0.0, 20.08), (10.40, 0.52, 0.22)), gold, col, 0.012))
    parts.append(_p(f"{prefix}_BridgeRune", mp.bm_box((0.0, 0.0, 18.22), (8.40, 2.85, 0.14)), cyan, col, 0.0, smooth=False))
    parts.append(_p(f"{prefix}_HoistTrolley", mp.bm_box((0.0, 0.0, 17.85), (4.40, 1.85, 0.62)), brass, col, 0.012))
    parts.append(_p(f"{prefix}_SouthLintel", mp.bm_box((0.0, -14.75, 15.00), (14.20, 1.05, 1.05)), iron, col, 0.02))

    # Cantilevered Wrought-Iron & Sun-Gold Power Insulator Arm reaching FGPowerConnection = (0.00, -20.25, +16.65)
    parts.append(_p(f"{prefix}_PwrArmMain", mp.bm_beam((0.0, -14.75, 15.00), (0.0, -20.25, 16.52), 0.34, 0.34), mithril, col, 0.012))
    parts.append(_p(f"{prefix}_PwrArmStrut", mp.bm_beam((0.0, -14.75, 12.60), (0.0, -18.80, 15.95), 0.20, 0.20), iron, col, 0.01))
    t9._add_gilded_power_spire(parts, f"{prefix}_Pwr", (0.0, -20.25, 16.65), 15.85, (0.0, -19.50, 16.25), mithril, gold, star, col)


# ---------------------------------------------------------------------------
# 1. SM_FF_GrandRailwayTerminal (Build_TrainStation_C)
# ---------------------------------------------------------------------------

def build_grand_railway_terminal() -> None:
    """
    Cathedral Grand Railway Terminal (Build_TrainStation_C):
      - Unobstructed train corridor |Y| <= 3.90 m, Z <= 8.30 m!
      - Continuous Z = 7.72 m elevated concourse walkways along Y = +-10.33 m backing ladders (+4.10, +-12.15).
      - Framed Name Marquee Banner (0.00, 0.00, 21.55) clear above roof ridge; Power Spire (-0.26, +16.63, 18.80); Ind Corbel (-2.40, +17.18, +6.20).
    """
    col, m = _setup_scene()
    basalt, stone, brick, iron, copper, patina, brass, mithril, gold, mahog, oak, ember, cyan, aurora, star = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_CastleBrick"], m["M_FF_WroughtIron"],
        m["M_FF_Copper"], m["M_FF_PatinaCopper"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"], m["M_FF_Mahogany"], m["M_FF_WarmOak"], m["M_FF_EmberGlow"],
        m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Track Bed + Flanking Dressed-Stone Boarding Piers + Safety Coping
    parts.append(_p("Stn_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015))
    for sy_s in (-1.0, 1.0):
        parts.append(_p(f"Stn_PlatBase_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 10.50, 0.50), (15.95, 12.80, 1.00)), stone, col, 0.02))
        parts.append(_p(f"Stn_PlatCoping_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 4.25, 1.02), (15.95, 0.58, 0.14)), brass, col, 0.01))
        parts.append(_p(f"Stn_PlatRune_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 4.25, 1.11), (15.50, 0.12, 0.04)), cyan, col, 0.0, smooth=False))

        # Elevated Z = 7.72 m Concourse Gallery connecting cleanly to SM_FF_CatwalkRailPlatform!
        _add_elevated_concourse_bay(parts, f"Stn_Gallery_{sy_s:+.0f}", sy_s, 15.95, m, col, include_piers=True, ladder_gap_x=+4.10)

        # Grounded masonry & brick Cathedral Arcade Facades (|Y| = 15.85 m, clear of inner gallery)
        parts.append(_p(f"Stn_WallPlinth_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 15.85, 1.65), (15.90, 1.65, 1.35)), basalt, col, 0.02))
        parts.append(_p(f"Stn_WallBody_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 15.85, 6.45), (15.80, 1.30, 8.40)), brick, col, 0.025))
        parts.append(_p(f"Stn_WallCornice_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 15.85, 10.75), (16.10, 1.75, 0.42)), gold, col, 0.015))
        # Arched Gothic Lancet Windows along Exterior Sides
        for wx in (-4.80, 0.0, +4.80):
            fa = "+Y" if sy_s > 0 else "-Y"
            parts.append(_p(f"Stn_WinArch_{sy_s:+.0f}_{wx:+.1f}", mp.bm_arched_alcove_frame((wx, sy_s * 16.46, 5.75), 2.35, 4.45, 0.36, 0.28, fa, 8), mithril, col, 0.0))
            parts.append(_p(f"Stn_WinSill_{sy_s:+.0f}_{wx:+.1f}", mp.bm_box((wx, sy_s * 16.58, 3.52), (2.75, 0.52, 0.24)), basalt, col, 0.012))
            parts.append(_p(f"Stn_WinGlow_{sy_s:+.0f}_{wx:+.1f}", mp.bm_box((wx, sy_s * 16.50, 5.65), (1.92, 0.12, 3.65)), aurora, col, 0.0, smooth=False))
            parts.append(_p(f"Stn_WinMul_{sy_s:+.0f}_{wx:+.1f}", mp.bm_box((wx, sy_s * 16.60, 5.65), (0.14, 0.14, 3.70)), iron, col, 0.0))

        # 3 Tapered Corner & Center Buttress Piers with Spire Finials
        for bx in (-7.20, -2.40, +2.40, +7.20):
            parts.append(_p(f"Stn_ButtBase_{sy_s:+.0f}_{bx:+.1f}", mp.bm_frustum(1.00, 6.20, 0.95, 0.95, 0.72, 0.72, cx=bx, cy=sy_s * 16.45), stone, col, 0.02))
            parts.append(_p(f"Stn_ButtShaft_{sy_s:+.0f}_{bx:+.1f}", mp.bm_frustum(6.20, 11.40, 0.65, 0.65, 0.42, 0.42, cx=bx, cy=sy_s * 16.45), basalt, col, 0.018))
            if abs(bx) > 5.0:
                parts.append(_p(f"Stn_CornerSpire_{sy_s:+.0f}_{bx:+.1f}", mp.bm_frustum(11.40, 14.30, 0.48, 0.48, 0.12, 0.12, cx=bx, cy=sy_s * 16.45), mithril, col, 0.01))
                parts.append(_p(f"Stn_CornerGem_{sy_s:+.0f}_{bx:+.1f}", mp.bm_octa_crystal((bx, sy_s * 16.45, 14.78), 0.22, 0.62), star, col, 0.0, smooth=False))

    # 2. 4 Continuous Swept Curved Cathedral Roof Trusses + Pitched Patina/Mithril Mansard Shed Roof
    for rx in (-6.80, -2.25, +2.25, +6.80):
        rib_pts = [
            (rx, -15.60, 10.75),
            (rx, -11.40, 14.20),
            (rx, -5.60, 17.35),
            (rx, 0.0, 18.65),
            (rx, +5.60, 17.35),
            (rx, +11.40, 14.20),
            (rx, +15.60, 10.75),
        ]
        parts.append(_p(f"Stn_VaultRib_{rx:+.2f}", t9._bm_loft_rect_path(rib_pts, 0.68, 0.82, side_vec=(1.0, 0.0, 0.0)), iron, col, 0.015))
        g_pts = [(p[0], p[1], p[2] + 0.50) for p in rib_pts]
        parts.append(_p(f"Stn_VaultGold_{rx:+.2f}", t9._bm_loft_rect_path(g_pts, 0.28, 0.22, side_vec=(1.0, 0.0, 0.0)), gold, col, 0.01))

    # Vaulted Mansard Roof Slabs (lower steep patina copper, upper mithril clerestory crown)
    for sy_s in (-1.0, 1.0):
        parts.append(_p(f"Stn_RoofEave_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 12.10, 13.00), (15.95, 8.70, 0.42), rot_deg=(sy_s * -34.0, 0.0, 0.0)), patina, col, 0.02))
        parts.append(_p(f"Stn_RoofUpper_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 4.75, 16.95), (15.95, 10.10, 0.42), rot_deg=(sy_s * -17.0, 0.0, 0.0)), mithril, col, 0.02))
    parts.append(_p("Stn_SkylightBox", mp.bm_box((0.0, 0.0, 18.55), (15.70, 3.10, 0.82)), basalt, col, 0.02))
    parts.append(_p("Stn_SkylightGlow", mp.bm_box((0.0, 0.0, 18.55), (15.10, 3.22, 0.34)), cyan, col, 0.0, smooth=False))
    parts.append(_p("Stn_RidgeCap", mp.bm_frustum(18.92, 19.65, 8.02, 1.75, 7.90, 0.55, cx=0.0, cy=0.0), patina, col, 0.02))
    parts.append(_p("Stn_RidgeCrest", mp.bm_box((0.0, 0.0, 19.72), (16.10, 0.65, 0.26)), gold, col, 0.015))

    # Grand Swept Gothic Entrance/Exit Portal Framing Trusses at X = +-7.75 m (strictly clear outside |Y| <= 4.10, Z <= 8.60 m!)
    for sx_end in (-7.75, +7.75):
        for sy_p in (-1.0, 1.0):
            # Inner Portal Pier framing train tunnel clearance cleanly at |Y| = 4.95 m
            parts.append(_p(f"Stn_PortPier_{sx_end:+.2f}_{sy_p:+.0f}", mp.bm_frustum(1.00, 10.60, 0.78, 0.78, 0.56, 0.56, cx=sx_end, cy=sy_p * 5.10), stone, col, 0.015))
            parts.append(_p(f"Stn_PortCap_{sx_end:+.2f}_{sy_p:+.0f}", mp.bm_box((sx_end, sy_p * 5.10, 10.75), (1.28, 1.28, 0.34)), brass, col, 0.01))
        port_pts = [
            (sx_end, -5.10, 10.80),
            (sx_end, -3.65, 13.60),
            (sx_end, -1.80, 15.85),
            (sx_end, 0.0, 16.95),
            (sx_end, +1.80, 15.85),
            (sx_end, +3.65, 13.60),
            (sx_end, +5.10, 10.80),
        ]
        parts.append(_p(f"Stn_PortArch_{sx_end:+.2f}", t9._bm_loft_rect_path(port_pts, 0.62, 0.72, side_vec=(1.0, 0.0, 0.0)), mithril, col, 0.012))
        parts.append(_p(f"Stn_PortGold_{sx_end:+.2f}", t9._bm_loft_rect_path([(p[0], p[1], p[2] - 0.44) for p in port_pts], 0.24, 0.22, side_vec=(1.0, 0.0, 0.0)), gold, col, 0.0))
        parts.append(_p(f"Stn_PortTransom_{sx_end:+.2f}", mp.bm_box((sx_end, 0.0, 12.60), (0.38, 8.30, 0.34)), iron, col, 0.01))
        parts.append(_p(f"Stn_PortKing_{sx_end:+.2f}", mp.bm_beam((sx_end, 0.0, 12.60), (sx_end, 0.0, 16.70), 0.16, 0.18), brass, col, 0.0))
        parts.append(_p(f"Stn_PortRoseRing_{sx_end:+.2f}", mp.bm_tube_ring((sx_end, 0.0, 14.15), 1.32, 1.04, 0.24, 16, "X"), gold, col, 0.0))
        parts.append(_p(f"Stn_PortRoseCore_{sx_end:+.2f}", mp.bm_octa_crystal((sx_end, 0.0, 14.15), 0.44, 0.56), cyan, col, 0.0, smooth=False))
        for deg in (0, 60, 120):
            th = math.radians(deg)
            dy, dz = 1.12 * math.cos(th), 1.12 * math.sin(th)
            parts.append(_p(f"Stn_PortRoseSpoke_{sx_end:+.2f}_{deg}", mp.bm_beam((sx_end, -dy, 14.15 - dz), (sx_end, +dy, 14.15 + dz), 0.11, 0.11), iron, col, 0.0))
        parts.append(_p(f"Stn_PortKeystone_{sx_end:+.2f}", mp.bm_box((sx_end, 0.0, 17.05), (0.88, 1.15, 0.92)), basalt, col, 0.012))
        parts.append(_p(f"Stn_PortGem_{sx_end:+.2f}", mp.bm_octa_crystal((sx_end + (0.48 if sx_end > 0 else -0.48), 0.0, 17.05), 0.26, 0.65), cyan, col, 0.0, smooth=False))

    # Hanging Gothic Chandeliers high inside vault crown (Z >= 15.6 m, miles above trains!)
    for cx in (-4.55, 0.0, +4.55):
        parts.append(_p(f"Stn_ChndStem_{cx:+.1f}", mp.bm_cylinder((cx, 0.0, 16.95), 0.09, 2.10, 8, "Z"), iron, col, 0.0))
        parts.append(_p(f"Stn_ChndRing_{cx:+.1f}", mp.bm_tube_ring((cx, 0.0, 15.85), 0.72, 0.52, 0.16, 12, "Z"), gold, col, 0.0))
        parts.append(_p(f"Stn_ChndEmber_{cx:+.1f}", mp.bm_octa_crystal((cx, 0.0, 15.85), 0.36, 0.78), ember, col, 0.0, smooth=False))

    # 3. Elevated Rooftop Name Marquee Signboard at (0.00, 0.00, 21.55) clear above Stn_RidgeCrest (Z = 19.85 m),
    #    grounded to upper roof slopes & ridge via saddle piers, twin stanchions, outer struts & fore/aft wind braces.
    parts.append(_p("Stn_MarqueeBoard", mp.bm_box((0.0, 0.0, 21.55), (0.18, 11.80, 2.30)), basalt, col, 0.01))
    parts.append(_p("Stn_MarqueeTop", mp.bm_box((0.0, 0.0, 22.81), (0.36, 12.24, 0.22)), gold, col, 0.01))
    parts.append(_p("Stn_MarqueeBot", mp.bm_box((0.0, 0.0, 20.29), (0.36, 12.24, 0.22)), gold, col, 0.01))
    for sy_m in (-6.08, +6.08):
        parts.append(_p(f"Stn_MarqueePost_{sy_m:+.2f}", mp.bm_box((0.0, sy_m, 21.55), (0.42, 0.36, 2.82)), mithril, col, 0.012))
        parts.append(_p(f"Stn_MarqueeGem_{sy_m:+.2f}", mp.bm_octa_crystal((0.0, sy_m, 23.38), 0.24, 0.64), cyan, col, 0.0, smooth=False))
    parts.append(_p("Stn_MarqueeCenterPier", mp.bm_box((0.0, 0.0, 20.00), (0.44, 1.00, 0.38)), iron, col, 0.01))
    parts.append(_p("Stn_MarqueeCenterCollar", mp.bm_box((0.0, 0.0, 19.88), (0.54, 1.16, 0.14)), brass, col, 0.008))
    for sy_s in (-1.0, 1.0):
        sy_l = sy_s * 3.40
        sy_o = sy_s * 5.45
        parts.append(_p(f"Stn_MarqueeLeg_{sy_s:+.0f}", mp.bm_box((0.0, sy_l, 18.79), (0.30, 0.30, 2.82)), iron, col, 0.01))
        parts.append(_p(f"Stn_MarqueeLegBase_{sy_s:+.0f}", mp.bm_box((0.0, sy_l, 17.54), (0.52, 0.52, 0.24), rot_deg=(sy_s * -17.0, 0.0, 0.0)), brass, col, 0.008))
        parts.append(_p(f"Stn_MarqueeLegCap_{sy_s:+.0f}", mp.bm_box((0.0, sy_l, 20.10), (0.44, 0.44, 0.18)), brass, col, 0.008))
        parts.append(_p(f"Stn_MarqueeOuterStrut_{sy_s:+.0f}", mp.bm_beam((0.0, sy_o, 16.82), (0.0, sy_s * 6.02, 20.18), 0.22, 0.22), iron, col, 0.0))
        parts.append(_p(f"Stn_MarqueeOuterBase_{sy_s:+.0f}", mp.bm_box((0.0, sy_o, 16.92), (0.46, 0.46, 0.22), rot_deg=(sy_s * -17.0, 0.0, 0.0)), brass, col, 0.008))
        for sx_b in (-1.50, +1.50):
            parts.append(_p(f"Stn_MarqueeBrace_{sy_s:+.0f}_{sx_b:+.1f}", mp.bm_beam((sx_b, sy_l, 17.44), (0.0, sy_l, 20.12), 0.14, 0.14), brass, col, 0.0))
            parts.append(_p(f"Stn_MarqueeBraceFoot_{sy_s:+.0f}_{sx_b:+.1f}", mp.bm_box((sx_b, sy_l, 17.56), (0.34, 0.34, 0.18), rot_deg=(sy_s * -17.0, 0.0, 0.0)), iron, col, 0.006))

    t9._add_gilded_power_spire(parts, "Stn_Power", (-0.26, +16.63, 18.80), 10.90, (-0.26, +15.80, 13.80), mithril, gold, star, col)
    # Sculpted exterior North buttress corbel bracket supporting SM_FF_IndicatorLantern at (-2.40, +17.18, +6.20)
    parts.append(_p("Stn_IndMountPlate", mp.bm_box((-2.40, +17.08, 6.44), (0.64, 0.20, 0.68)), basalt, col, 0.012))
    parts.append(_p("Stn_IndCorbelShelf", mp.bm_box((-2.40, +17.36, 6.04), (0.86, 0.56, 0.24)), brass, col, 0.01))
    parts.append(_p("Stn_IndCorbelStrut", mp.bm_beam((-2.40, +17.48, 5.96), (-2.40, +17.08, 5.18), 0.16, 0.16), iron, col, 0.008))

    stn_ucx: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = [
        ((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)),
        ((0.0, -10.50, 0.50), (15.95, 12.80, 1.00)),
        ((0.0, +10.50, 0.50), (15.95, 12.80, 1.00)),
        ((0.0, -15.85, 6.00), (15.95, 1.55, 10.00)),
        ((0.0, +15.85, 6.00), (15.95, 1.55, 10.00)),
        ((0.0, 0.0, 17.60), (15.95, 16.00, 4.10)),
        ((0.0, -12.20, 13.60), (15.95, 8.20, 3.20)),
        ((0.0, +12.20, 13.60), (15.95, 8.20, 3.20)),
    ]
    _append_concourse_ucx(stn_ucx, -1.0, ladder_gap_x=+4.10)
    _append_concourse_ucx(stn_ucx, +1.0, ladder_gap_x=+4.10)
    for sx_end in (-7.75, +7.75):
        for sy_p in (-1.0, 1.0):
            stn_ucx.append(((sx_end, sy_p * 5.10, 5.90), (1.20, 1.20, 9.80)))
    stn_ucx.append(((0.0, 0.0, 21.55), (0.44, 12.50, 2.86)))

    _check_budget("SM_FF_GrandRailwayTerminal", parts, 15000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GrandRailwayTerminal",
        parts=parts,
        ucx_boxes=_number_ucx("SM_FF_GrandRailwayTerminal", stn_ucx),
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((30.0, -34.0, 22.0)),
        target=Vector((0.0, 0.0, 8.8)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GrandRailwayTerminal.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GrandRailwayTerminal.fbx",
        icon_256=ICON_DIR / "T_Icon_GrandRailwayTerminal_256.png",
        icon_512=ICON_DIR / "T_Icon_GrandRailwayTerminal_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=STATION_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_GrandRailwayTerminal.png",
    )


# ---------------------------------------------------------------------------
# 2-3. Solid & Fluid Freight Platforms
# ---------------------------------------------------------------------------

def build_solid_freight_platform() -> None:
    col, m = _setup_scene()
    basalt, stone, brick, iron, copper, patina, brass, mithril, gold, cyan, aurora, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_CastleBrick"], m["M_FF_WroughtIron"],
        m["M_FF_Copper"], m["M_FF_PatinaCopper"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AuroraTealGlow"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []
    _add_gantry_framework(parts, m, col, "SFP")
    _add_elevated_concourse_bay(parts, "SFP_NorthGallery", +1.0, 15.95, m, col, include_piers=True, ladder_gap_x=+1.15)

    # Vaulted Gothic Cargo Depot Hall (Y in [-15.30, -5.20], Z = 0.82..12.60 m)
    parts.append(_p("SFP_HallPlinth", mp.bm_box((0.0, -10.25, 1.30), (14.40, 10.20, 0.96)), basalt, col, 0.02))
    parts.append(_p("SFP_HallBody", mp.bm_box((0.0, -10.25, 6.20), (14.10, 9.95, 8.90)), brick, col, 0.025))
    parts.append(_p("SFP_HallCornice", mp.bm_box((0.0, -10.25, 10.75), (14.65, 10.45, 0.38)), gold, col, 0.015))
    parts.append(_p("SFP_HallRoof", mp.bm_frustum(10.95, 12.60, 7.35, 5.25, 6.10, 3.60, cx=0.0, cy=-10.25), patina, col, 0.02))
    for rx in (-4.60, -2.30, 0.0, +2.30, +4.60):
        parts.append(_p(f"SFP_RoofSeamS_{rx:+.1f}", mp.bm_beam((rx, -15.46, 11.02), (rx, -13.84, 12.64), 0.14, 0.14), copper, col, 0.0))
        parts.append(_p(f"SFP_RoofSeamN_{rx:+.1f}", mp.bm_beam((rx, -5.04, 11.02), (rx, -6.66, 12.64), 0.14, 0.14), copper, col, 0.0))
    parts.append(_p("SFP_HallDormer", mp.bm_box((0.0, -10.25, 12.62), (4.90, 3.60, 0.34)), brass, col, 0.012))
    parts.append(_p("SFP_HallCrest", mp.bm_box((0.0, -10.25, 12.86), (11.80, 0.48, 0.24)), mithril, col, 0.012))

    # Front, Track & Side End Gable Pilasters + Illuminated Lancet Clerestory Windows on Hall
    for px in (-4.80, 0.0, +4.80):
        parts.append(_p(f"SFP_FrontRib_{px:+.1f}", mp.bm_box((px, -15.26, 6.00), (0.62, 0.34, 9.20)), mithril, col, 0.015))
    for sy_end in (-12.50, -8.00):
        for sx_w in (-1.0, 1.0):
            parts.append(_p(f"SFP_EndRib_{sx_w:+.0f}_{sy_end:+.1f}", mp.bm_box((sx_w * 7.08, sy_end, 6.00), (0.34, 0.56, 9.20)), mithril, col, 0.012))
            parts.append(_p(f"SFP_EndWin_{sx_w:+.0f}_{sy_end:+.1f}", mp.bm_arched_alcove_frame((sx_w * 7.12, sy_end, 7.35), 1.65, 2.75, 0.24, 0.18, "+X" if sx_w > 0 else "-X", 6), brass, col, 0.0))
            parts.append(_p(f"SFP_EndGlow_{sx_w:+.0f}_{sy_end:+.1f}", mp.bm_box((sx_w * 7.04, sy_end, 7.30), (0.10, 1.26, 2.08)), aurora, col, 0.0, smooth=False))
    for wx in (-2.40, +2.40):
        parts.append(_p(f"SFP_FrontWin_{wx:+.1f}", mp.bm_arched_alcove_frame((wx, -15.32, 8.35), 1.75, 2.55, 0.24, 0.20, "-Y", 6), mithril, col, 0.0))
        parts.append(_p(f"SFP_FrontGlow_{wx:+.1f}", mp.bm_box((wx, -15.24, 8.30), (1.36, 0.10, 1.95)), aurora, col, 0.0, smooth=False))
        parts.append(_p(f"SFP_TrackWin_{wx:+.1f}", mp.bm_arched_alcove_frame((wx, -5.18, 6.45), 1.85, 3.10, 0.24, 0.20, "+Y", 6), brass, col, 0.0))
        parts.append(_p(f"SFP_TrackGlow_{wx:+.1f}", mp.bm_box((wx, -5.26, 6.40), (1.42, 0.10, 2.40)), cyan, col, 0.0, smooth=False))

    # 4 Exact Conveyor Ports facing -Y at Y = -16.00 (Input0/1 X=-3, Output0/1 X=+3, Z=1.0 & Z=5.0)
    for idx, (px, pz) in enumerate(((-3.0, 1.0), (-3.0, 5.0), (+3.0, 1.0), (+3.0, 5.0))):
        t9._add_belt_port_bay_y(parts, f"SFP_Belt_{idx}", (px, -16.00, pz), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=(px > 0.0))

    # Overhead Arcane Hoist Carriage Drums, Chains & Twin Forged Grapple Claws (strictly Z >= 10.6 m above trains!)
    for hx in (-3.20, +3.20):
        parts.append(_p(f"SFP_HoistDrum_{hx:+.1f}", mp.bm_cylinder((hx, 0.0, 17.55), 0.72, 2.15, 14, "X"), brass, col, 0.0))
        parts.append(_p(f"SFP_HoistGear_{hx:+.1f}", mp.bm_spoked_wheel((hx - (1.25 if hx < 0 else -1.25), 0.0, 17.55), "X", 0.96, 0.22, 0.28, 6, 0.06, 12), gold, col, 0.0))
        for hy in (-0.52, +0.52):
            parts.append(_p(f"SFP_HoistCable_{hx:+.1f}_{hy:+.2f}", mp.bm_cylinder((hx, hy, 14.45), 0.075, 6.20, 8, "Z"), iron, col, 0.0))
        parts.append(_p(f"SFP_HoistBeam_{hx:+.1f}", mp.bm_box((hx, 0.0, 11.45), (1.35, 2.45, 0.42)), mithril, col, 0.012))
        parts.append(_p(f"SFP_HoistRune_{hx:+.1f}", mp.bm_box((hx, 0.0, 11.18), (1.05, 1.95, 0.10)), cyan, col, 0.0, smooth=False))
        for gy in (-1.05, +1.05):
            parts.append(_p(f"SFP_HoistClaw_{hx:+.1f}_{gy:+.2f}", mp.bm_beam((hx, gy, 11.35), (hx, gy * 0.72, 10.65), 0.16, 0.16), brass, col, 0.0))

    sfp_ucx: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = [
        ((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)),
        ((0.0, +10.50, 0.50), (15.95, 12.80, 1.00)),
        ((0.0, -10.10, 0.41), (15.95, 11.72, 0.82)),
        ((0.0, -10.25, 6.80), (14.20, 10.00, 11.96)),
        ((0.0, 0.0, 18.40), (14.60, 29.80, 3.20)),
    ]
    _append_concourse_ucx(sfp_ucx, +1.0, ladder_gap_x=+1.15)
    for sx in (-6.65, +6.65):
        for sy_s in (-1.0, 1.0):
            sfp_ucx.append(((sx, sy_s * 14.75, 9.80), (1.60, 1.60, 18.00)))

    _check_budget("SM_FF_SolidFreightPlatform", parts, 14000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SolidFreightPlatform",
        parts=parts,
        ucx_boxes=_number_ucx("SM_FF_SolidFreightPlatform", sfp_ucx),
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.8)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SolidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SolidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_SolidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_SolidFreightPlatform_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=SOLID_DOCK_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_SolidFreightPlatform.png",
    )


def build_fluid_freight_platform() -> None:
    col, m = _setup_scene()
    basalt, stone, iron, copper, patina, brass, mithril, gold, cyan, aurora, glass, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Copper"],
        m["M_FF_PatinaCopper"], m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AuroraTealGlow"], m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []
    _add_gantry_framework(parts, m, col, "FFP")
    _add_elevated_concourse_bay(parts, "FFP_NorthGallery", +1.0, 15.95, m, col, include_piers=True, ladder_gap_x=+1.10)

    # Sculpted Front Manifold Bastion with vaulted patina-copper roof (X[-6.15..+6.15], Y[-15.35..-11.60])
    parts.append(_p("FFP_ManifoldBase", mp.bm_box((0.0, -13.45, 1.30), (12.40, 3.90, 0.96)), basalt, col, 0.02))
    parts.append(_p("FFP_ManifoldHouse", mp.bm_box((0.0, -13.45, 4.55), (12.10, 3.65, 5.65)), stone, col, 0.02))
    parts.append(_p("FFP_ManifoldCap", mp.bm_box((0.0, -13.45, 7.52), (12.50, 4.05, 0.30)), brass, col, 0.012))
    parts.append(_p("FFP_ManifoldRoof", mp.bm_frustum(7.68, 9.15, 6.20, 1.95, 4.90, 0.95, cx=0.0, cy=-13.45), patina, col, 0.018))
    for rx in (-4.0, -2.0, 0.0, +2.0, +4.0):
        tx = rx * (4.90 / 6.20)
        parts.append(_p(f"FFP_ManSeamS_{rx:+.1f}", mp.bm_beam((rx, -15.38, 7.72), (tx, -14.38, 9.16), 0.11, 0.12), copper, col, 0.0))
        parts.append(_p(f"FFP_ManSeamN_{rx:+.1f}", mp.bm_beam((rx, -11.52, 7.72), (tx, -12.52, 9.16), 0.11, 0.12), copper, col, 0.0))
    parts.append(_p("FFP_ManifoldCrest", mp.bm_box((0.0, -13.45, 9.25), (9.90, 0.42, 0.22)), gold, col, 0.01))

    # 4 Flanged Pipe Ports facing -Y at Y = -16.00 (Input0/1 X=-3, Output0/1 X=+3, Z=1.75 & Z=5.75)
    for idx, (px, pz) in enumerate(((-3.0, 1.75), (-3.0, 5.75), (+3.0, 1.75), (+3.0, 5.75))):
        t9._add_pipe_port_collar_y(parts, f"FFP_Pipe_{idx}", (px, -16.00, pz), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=(px > 0.0))

    # Front Brass Pressure Gauges & Valves between pipe port tiers
    t9._add_clean_handwheel_valve(parts, "FFP_ValveMid", (0.0, -15.42, 3.75), "-Y", 0.38, brass, iron, col)
    for sx in (-1.0, 1.0):
        mp.add_pressure_gauge(parts, f"FFP_FrontGauge_{sx:+.0f}", (sx * 1.45, -15.32, 3.75), "-Y", 0.34, brass, gold, iron, col)

    # Twin Tall Crystal Alchemical Silos (X = +-3.70, Y = -8.65, Y_front clear from track at Y = -4.35!)
    for sx in (-3.70, +3.70):
        yc = -8.65
        parts.append(_p(f"FFP_SiloBase_{sx:+.1f}", mp.bm_cylinder((sx, yc, 1.935), 3.24, 2.23, 12, "Z", radius2=3.02), basalt, col, 0.015))
        parts.append(_p(f"FFP_SiloSill_{sx:+.1f}", mp.bm_tube_ring((sx, yc, 3.12), 3.30, 2.75, 0.26, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"FFP_SiloMidBand_{sx:+.1f}", mp.bm_tube_ring((sx, yc, 6.35), 3.22, 2.86, 0.20, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"FFP_SiloCore_{sx:+.1f}", mp.bm_cylinder((sx, yc, 6.35), 1.48, 5.90, 10, "Z"), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"FFP_SiloCoil_{sx:+.1f}", mp.bm_coil_spring((sx, yc, 3.55), 2.15, 0.13, 5.45, turns=2.5, steps_per_turn=10, wire_sides=5, axis="Z"), aurora, col, 0.0))
        parts.append(_p(f"FFP_SiloGlass_{sx:+.1f}", mp.bm_open_cylinder((sx, yc, 6.35), 2.95, 6.20, 14, "Z"), glass, col, bevel=0.0, smooth=True, recalc_normals=False))
        for deg in (0, 60, 120, 180, 240, 300):
            th = math.radians(deg)
            rx, ry = sx + 3.08 * math.cos(th), yc + 3.08 * math.sin(th)
            parts.append(_p(f"FFP_SiloRib_{sx:+.1f}_{deg}", mp.bm_box((rx, ry, 6.35), (0.24, 0.24, 6.30)), mithril, col, 0.0))
        parts.append(_p(f"FFP_SiloBand_{sx:+.1f}", mp.bm_tube_ring((sx, yc, 9.52), 3.25, 2.80, 0.34, 12, "Z"), gold, col, 0.0))
        # Circular 12-sided hemispherical copper & mithril onion cupola crown
        parts.append(_p(f"FFP_SiloDomeA_{sx:+.1f}", mp.bm_cylinder((sx, yc, 10.15), 3.05, 1.00, 12, "Z", radius2=2.45), copper, col, 0.0))
        parts.append(_p(f"FFP_SiloCupolaRing_{sx:+.1f}", mp.bm_tube_ring((sx, yc, 10.65), 2.58, 2.24, 0.16, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"FFP_SiloDomeB_{sx:+.1f}", mp.bm_cylinder((sx, yc, 11.10), 2.42, 0.90, 12, "Z", radius2=1.50), mithril, col, 0.0))
        parts.append(_p(f"FFP_SiloDomeC_{sx:+.1f}", mp.bm_cylinder((sx, yc, 11.90), 1.48, 0.70, 12, "Z", radius2=0.56), copper, col, 0.0))
        parts.append(_p(f"FFP_SiloCrown_{sx:+.1f}", mp.bm_cylinder((sx, yc, 12.48), 0.44, 0.54, 10, "Z", radius2=0.10), gold, col, 0.0))

        # Curved copper supply pipes bridging Silo Base into Pump Bastion + Overhead Siphon Booms!
        p_in = mp.sample_cubic_bezier((sx * 0.85, -12.60, 5.75), (sx * 0.90, -11.90, 5.20), (sx, -11.30, 3.60), (sx, -10.80, 2.20), steps=5)
        parts.append(_p(f"FFP_SupplyPipe_{sx:+.1f}", mp.bm_curved_pipe(p_in, 0.32, segs=8, collar_indices=[0, 5]), copper, col, 0.0))
        # Overhead Siphon Boom dropping down to Z=11.0 m above track center!
        siphon_pts = mp.sample_cubic_bezier((sx, yc, 11.40), (sx, -5.20, 15.60), (sx * 0.85, -1.60, 16.40), (sx * 0.78, 0.0, 11.20), steps=6)
        parts.append(_p(f"FFP_SiphonArm_{sx:+.1f}", mp.bm_curved_pipe(siphon_pts, 0.28, segs=8, collar_indices=[0, 3, 6]), copper, col, 0.0))
        parts.append(_p(f"FFP_SiphonNozzle_{sx:+.1f}", mp.bm_tube_ring((sx * 0.78, 0.0, 11.05), 0.44, 0.24, 0.26, 12, "Z"), gold, col, 0.0))

    ffp_ucx: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = [
        ((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)),
        ((0.0, +10.50, 0.50), (15.95, 12.80, 1.00)),
        ((0.0, -10.10, 0.41), (15.95, 11.72, 0.82)),
        ((0.0, -13.45, 5.04), (12.20, 3.70, 8.44)),
        ((0.0, 0.0, 18.40), (14.60, 29.80, 3.20)),
    ]
    _append_concourse_ucx(ffp_ucx, +1.0, ladder_gap_x=+1.10)
    for sx in (-3.70, +3.70):
        ffp_ucx.append(((sx, -8.65, 6.60), (6.10, 6.10, 11.56)))
    for sx in (-6.65, +6.65):
        for sy_s in (-1.0, 1.0):
            ffp_ucx.append(((sx, sy_s * 14.75, 9.80), (1.60, 1.60, 18.00)))

    _check_budget("SM_FF_FluidFreightPlatform", parts, 14000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FluidFreightPlatform",
        parts=parts,
        ucx_boxes=_number_ucx("SM_FF_FluidFreightPlatform", ffp_ucx),
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.8)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FluidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FluidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_FluidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_FluidFreightPlatform_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=FLUID_DOCK_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_FluidFreightPlatform.png",
    )


# ---------------------------------------------------------------------------
# 4-5. Empty Stone Rail Platform & Lengthwise Catwalk Concourse Platform
# ---------------------------------------------------------------------------

def build_empty_and_catwalk_platforms() -> None:
    # A. SM_FF_StoneRailPlatform (Build_TrainPlatformEmpty_C)
    col, m = _setup_scene()
    basalt, stone, iron, brass, mithril, ember, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = [
        _p("ERP_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015),
    ]
    for sy_s in (-1.0, 1.0):
        parts.append(_p(f"ERP_Deck_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 10.50, 0.50), (15.95, 12.80, 1.00)), stone, col, 0.02))
        parts.append(_p(f"ERP_Coping_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 4.25, 1.02), (15.95, 0.56, 0.14)), brass, col, 0.01))
        parts.append(_p(f"ERP_RuneEdge_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 4.25, 1.11), (15.50, 0.12, 0.04)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"ERP_OuterCurb_{sy_s:+.0f}", mp.bm_box((0.0, sy_s * 16.55, 1.05), (15.95, 0.72, 0.22)), basalt, col, 0.015))
        for px in (-5.30, 0.0, +5.30):
            parts.append(_p(f"ERP_PaverRib_{sy_s:+.0f}_{px:+.1f}", mp.bm_box((px, sy_s * 10.50, 1.01), (0.36, 12.10, 0.05)), basalt, col, 0.008))
        for bx in (-6.60, +6.60):
            # Sculpted outer platform lantern bollards with hexagonal iron cage mullions
            by = sy_s * 15.85
            parts.append(_p(f"ERP_BolBase_{sy_s:+.0f}_{bx:+.1f}", mp.bm_frustum(1.00, 1.95, 0.42, 0.42, 0.28, 0.28, cx=bx, cy=by), basalt, col, 0.015))
            parts.append(_p(f"ERP_BolCollar_{sy_s:+.0f}_{bx:+.1f}", mp.bm_box((bx, by, 2.02), (0.58, 0.58, 0.14)), mithril, col, 0.0))
            parts.append(_p(f"ERP_BolLamp_{sy_s:+.0f}_{bx:+.1f}", mp.bm_cylinder((bx, by, 2.30), 0.17, 0.38, 8, "Z"), ember, col, 0.0, smooth=False))
            parts.append(_p(f"ERP_BolCap_{sy_s:+.0f}_{bx:+.1f}", mp.bm_cylinder((bx, by, 2.62), 0.34, 0.22, 8, "Z", radius2=0.05), brass, col, 0.0))
            for kx, ky in ((-0.17, -0.17), (+0.17, -0.17), (+0.17, +0.17), (-0.17, +0.17)):
                parts.append(_p(f"ERP_BolBar_{sy_s:+.0f}_{bx:+.1f}_{kx:+.2f}_{ky:+.2f}", mp.bm_box((bx + kx, by + ky, 2.30), (0.045, 0.045, 0.40)), iron, col, 0.0))

    _check_budget("SM_FF_StoneRailPlatform", parts, 5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneRailPlatform",
        parts=parts,
        ucx_boxes=_number_ucx(
            "SM_FF_StoneRailPlatform",
            [
                ((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)),
                ((0.0, -10.50, 0.50), (15.95, 12.80, 1.00)),
                ((0.0, +10.50, 0.50), (15.95, 12.80, 1.00)),
            ],
        ),
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((20.0, -24.0, 14.0)),
        target=Vector((0.0, 0.0, 0.8)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_StoneRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_StoneRailPlatform_512.png",
        cam_lens=40.0,
        texels_per_meter=0.28,
        sockets=EMPTY_PLATFORM_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_StoneRailPlatform.png",
    )

    # B. SM_FF_CatwalkRailPlatform (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C)
    # EXACT vanilla orientation: twin lengthwise galleries X[-8..+8], Y[+-8.38..+-11.48], walkable oak top Z=7.79m!
    col, m = _setup_scene()
    iron = m["M_FF_WroughtIron"]
    parts = []
    _add_elevated_concourse_bay(parts, "CWP_South", -1.0, 15.95, m, col, include_piers=True)
    _add_elevated_concourse_bay(parts, "CWP_North", +1.0, 15.95, m, col, include_piers=True)

    cwp_ucx: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = []
    _append_concourse_ucx(cwp_ucx, -1.0)
    _append_concourse_ucx(cwp_ucx, +1.0)

    _check_budget("SM_FF_CatwalkRailPlatform", parts, 5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CatwalkRailPlatform",
        parts=parts,
        ucx_boxes=_number_ucx("SM_FF_CatwalkRailPlatform", cwp_ucx),
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((20.0, -24.0, 16.5)),
        target=Vector((0.0, 0.0, 6.2)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CatwalkRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CatwalkRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_CatwalkRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_CatwalkRailPlatform_512.png",
        cam_lens=40.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_CatwalkRailPlatform.png",
    )


# ---------------------------------------------------------------------------
# 6. SM_FF_IronBufferStop (Build_RailroadEndStop_C)
# ---------------------------------------------------------------------------

def build_iron_buffer_stop() -> None:
    """Exact bounds: X[-0.20, +6.10], Y[-2.90, +2.90], Z[0.00, +2.45]. Rail struts aligned to Y = +-0.78 m."""
    col, m = _setup_scene()
    basalt, stone, iron, mithril, brass, oak, ember, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_WarmOak"],
        m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = [
        _p("IBS_Base", mp.bm_box((+3.00, 0.0, 0.22), (5.60, 5.40, 0.44)), basalt, col, 0.02),
        _p("IBS_StoneWedge", mp.bm_frustum(0.42, 0.96, 2.30, 2.40, 1.85, 2.00, cx=+3.20, cy=0.0), stone, col, 0.02),
        _p("IBS_OakBeam", mp.bm_box((+0.32, 0.0, 1.72), (0.64, 3.85, 0.66)), oak, col, 0.02),
        _p("IBS_ArmorPlate", mp.bm_box((-0.02, 0.0, 1.72), (0.14, 3.65, 0.56)), iron, col, 0.012),
        _p("IBS_CrestStrip", mp.bm_box((+0.32, 0.0, 2.09), (0.52, 3.70, 0.12)), brass, col, 0.01),
    ]
    for sy in (-0.78, +0.78):
        parts.append(_p(f"IBS_LegF_{sy:+.2f}", mp.bm_beam((+0.42, sy, 1.65), (+1.45, sy, 0.42), 0.26, 0.26), iron, col, 0.0))
        parts.append(_p(f"IBS_LegB_{sy:+.2f}", mp.bm_beam((+0.42, sy, 1.65), (+5.40, sy, 0.42), 0.30, 0.30), mithril, col, 0.0))
        parts.append(_p(f"IBS_Gusset_{sy:+.2f}", mp.bm_beam((+1.10, sy, 1.38), (+2.90, sy, 0.96), 0.18, 0.16), mithril, col, 0.0))
        parts.append(_p(f"IBS_RailShoe_{sy:+.2f}", mp.bm_box((+3.35, sy, 0.96), (4.10, 0.26, 0.22)), mithril, col, 0.0))
        parts.append(_p(f"IBS_BufHousing_{sy:+.2f}", mp.bm_cylinder((-0.05, sy, 1.72), 0.26, 0.24, 12, "X"), brass, col, 0.0))
        parts.append(_p(f"IBS_BufCoil_{sy:+.2f}", mp.bm_coil_spring((-0.18, sy, 1.72), 0.145, 0.032, 0.18, turns=3.0, steps_per_turn=14, wire_sides=6, axis="X"), brass, col, 0.0))
        parts.append(_p(f"IBS_BufPad_{sy:+.2f}", mp.bm_cylinder((-0.27, sy, 1.72), 0.24, 0.08, 12, "X"), iron, col, 0.0))
        parts.append(_p(f"IBS_BoltPlate_{sy:+.2f}", mp.bm_box((+0.64, sy, 1.72), (0.08, 0.56, 0.56)), iron, col, 0.008))
        parts.append(_p(f"IBS_LampBase_{sy:+.2f}", mp.bm_box((+0.32, sy, 2.18), (0.42, 0.42, 0.10)), iron, col, 0.0))
        parts.append(_p(f"IBS_LampGlow_{sy:+.2f}", mp.bm_cylinder((+0.32, sy, 2.34), 0.14, 0.24, 8, "Z"), ember, col, 0.0, smooth=False))
        parts.append(_p(f"IBS_LampCap_{sy:+.2f}", mp.bm_cylinder((+0.32, sy, 2.49), 0.26, 0.14, 8, "Z", radius2=0.04), brass, col, 0.0))
        for kx, ky in ((-0.14, -0.14), (+0.14, -0.14), (+0.14, +0.14), (-0.14, +0.14)):
            parts.append(_p(f"IBS_LampBar_{sy:+.2f}_{kx:+.2f}_{ky:+.2f}", mp.bm_box((+0.32 + kx, sy + ky, 2.34), (0.04, 0.04, 0.25)), iron, col, 0.0))
    for oy in (-2.05, +2.05):
        parts.append(_p(f"IBS_Obelisk_{oy:+.2f}", mp.bm_frustum(0.42, 1.98, 0.44, 0.44, 0.26, 0.26, cx=+4.85, cy=oy), basalt, col, 0.015))
        parts.append(_p(f"IBS_ObRune_{oy:+.2f}", mp.bm_box((+4.85, oy - (0.31 if oy > 0 else -0.31), 1.25), (0.14, 0.06, 0.95)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"IBS_ObCap_{oy:+.2f}", mp.bm_box((+4.85, oy, 2.02), (0.60, 0.60, 0.14)), brass, col, 0.01))

    _check_budget("SM_FF_IronBufferStop", parts, 4500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IronBufferStop",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_IronBufferStop_01", (+2.80, 0.0, 1.20), (5.80, 4.60, 2.40))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((-6.5, -7.2, 4.8)),
        target=Vector((2.6, 0.0, 1.15)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_IronBufferStop.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronBufferStop.fbx",
        icon_256=ICON_DIR / "T_Icon_IronBufferStop_256.png",
        icon_512=ICON_DIR / "T_Icon_IronBufferStop_512.png",
        cam_lens=46.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_IronBufferStop.png",
    )


# ---------------------------------------------------------------------------
# 7-8. Arcane Block & Path Semaphores (Right & Left Handed)
# ---------------------------------------------------------------------------

def _build_semaphore(mesh_name: str, is_path: bool, sign_x: float, icon_stem: str | None) -> None:
    """
    Exact trackside-clear bounds matching vanilla SM_TrainSignalType01/02:
      Right-handed (sign_x = +1): trackside post at X = -0.13m, ground rail tie -> +2.90m (Z <= +0.08m),
        upper lantern head cantilevered inward to X = +1.10m strictly at Z = 8.80..11.35m (above 7.25m trains!).
      Left-handed  (sign_x = -1): exact mirror across X = 0 (post at X = +0.13m, head at X = -1.10m).
    IMPORTANT: Single M_FF_EmberGlow slot on Sig_AspectCrystal so PatchRailroadSignalVisuals drives Red/Yellow/Green!
    """
    col, m = _setup_scene()
    basalt, stone, iron, brass, mithril, gold, glass, ember, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["M_FF_ClearCisternGlass"], m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
    )
    # Match vanilla SM_TrainSignalType01/02 EXACTLY:
    #   Post stands OUTSIDE the track at xp = -sign_x * 0.13m (X=-0.13 on _R, X=+0.13 on _L)
    #   Lantern head cantilevers INWARD toward the track at xh = +sign_x * 1.10m strictly ABOVE trains (Z >= 8.80m)!
    xp = -sign_x * 0.13
    xh = +sign_x * 1.10
    mast_mat = mithril if is_path else iron

    arm_pts = mp.sample_cubic_bezier(
        (xp, 0.0, 8.65),
        (xp, 0.0, 9.85),
        (xp + sign_x * 0.55, 0.0, 10.12),
        (xh - sign_x * 0.20, 0.0, 9.82),
        steps=8,
    )
    brace_target = arm_pts[3]

    # Low ground-level basalt sleeper tie + wrought-iron rail anchor strictly below Z=+0.08m (passes cleanly under rails/trains!)
    tie_mid_x = 0.5 * (xp + sign_x * 2.85)
    tie_len_x = abs(sign_x * 2.85 - xp)

    parts: list[bpy.types.Object] = [
        _p("Sig_TrackTie", mp.bm_box((tie_mid_x, 0.0, -0.22), (tie_len_x, 0.62, 0.36)), basalt, col, 0.015),
        _p("Sig_TrackClamp", mp.bm_box((sign_x * 2.65, 0.0, -0.04), (0.64, 0.92, 0.18)), iron, col, 0.012),
        _p("Sig_FootSub", mp.bm_box((xp, 0.0, 0.18), (0.96, 0.96, 1.38)), basalt, col, 0.02),
        _p("Sig_Plinth", mp.bm_frustum(0.85, 2.50, 0.46, 0.46, 0.34, 0.34, cx=xp, cy=0.0), stone, col, 0.02),
        _p("Sig_PlinthCap", mp.bm_box((xp, 0.0, 2.58), (0.78, 0.78, 0.18)), brass, col, 0.012),
        _p("Sig_PlinthRune", mp.bm_box((xp + sign_x * 0.42, 0.0, 1.68), (0.07, 0.24, 0.88)), cyan, col, 0.0, smooth=False),
        _p("Sig_PlinthRuneFore", mp.bm_box((xp, -0.42, 1.68), (0.24, 0.07, 0.88)), cyan, col, 0.0, smooth=False),
        _p("Sig_Mast", mp.bm_cylinder((xp, 0.0, 5.72), 0.22, 6.25, 10, "Z", radius2=0.16), mast_mat, col, 0.0),
        _p("Sig_MastCollarLo", mp.bm_tube_ring((xp, 0.0, 4.45), 0.28, 0.19, 0.20, 10, "Z"), brass, col, 0.0),
        _p("Sig_MastCollarHi", mp.bm_tube_ring((xp, 0.0, 7.55), 0.26, 0.17, 0.20, 10, "Z"), gold if is_path else brass, col, 0.0),
        # Smooth cubic-bezier gooseneck cantilever arm curving inward ABOVE train clearance (Z >= 7.55m)
        _p(
            "Sig_CantileverArm",
            t9._bm_loft_rect_path(arm_pts, 0.24, 0.24, side_vec=(0.0, 1.0, 0.0)),
            mast_mat,
            col,
            0.0,
        ),
        _p("Sig_ArmBrace", mp.bm_beam((xp, 0.0, 7.60), brace_target, 0.15, 0.15), brass, col, 0.0),
        _p("Sig_ArmJoint", mp.bm_box(brace_target, (0.30, 0.28, 0.28)), brass, col, 0.01),
        # Ornate Hexagonal Gothic Lantern Head centered cleanly at (xh, 0.0, 9.68) above passing trains
        _p("Sig_CageBase", mp.bm_cylinder((xh, 0.0, 8.95), 0.22, 0.34, 8, "Z", radius2=0.46), brass, col, 0.0),
        _p("Sig_CageRoof", mp.bm_frustum(10.35, 10.92, 0.50, 0.50, 0.12, 0.12, cx=xh, cy=0.0), gold if is_path else iron, col, 0.012),
        _p("Sig_CageNeedle", mp.bm_cylinder((xh, 0.0, 11.20), 0.09, 0.60, 8, "Z", radius2=0.02), gold, col, 0.0),
        _p("Sig_CageGlass", mp.bm_open_cylinder((xh, 0.0, 9.68), 0.42, 1.22, 6, "Z"), glass, col, bevel=0.0, smooth=False, recalc_normals=False),
        # Sole M_FF_EmberGlow crystal slot inside clear lantern glass
        _p("Sig_AspectCrystal", mp.bm_octa_crystal((xh, 0.0, 9.68), 0.34 if not is_path else 0.38, 0.98), ember, col, 0.0, smooth=False),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        mx, my = xh + 0.46 * math.cos(th), 0.46 * math.sin(th)
        parts.append(_p(f"Sig_CageBar_{k}", mp.bm_beam((mx, my, 9.05), (mx, my, 10.35), 0.055, 0.055), iron, col, 0.0))

    if is_path:
        parts.append(_p("Sig_PathHalo", mp.bm_tube_ring((xh, 0.0, 9.72), 0.78, 0.62, 0.16, 18, "Y"), gold, col, 0.0))
        for sy_h in (-0.64, +0.64):
            parts.append(_p(f"Sig_PathHorn_{sy_h:+.2f}", mp.bm_beam((xh, sy_h * 0.55, 10.45), (xh, sy_h, 11.04), 0.12, 0.12), gold, col, 0.008))

    _check_budget(mesh_name, parts, 4500)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[
            (f"UCX_{mesh_name}_Post", (xp, 0.0, 4.90), (1.02, 1.02, 10.60)),
            (f"UCX_{mesh_name}_Head", (xh, 0.0, 9.80), (1.50, 1.25, 2.50)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((xh + sign_x * 6.5, -10.8, 8.2)),
        target=Vector((0.5 * (xp + xh), 0.0, 5.6)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=(ICON_DIR / f"{icon_stem}_256.png") if icon_stem else None,
        icon_512=(ICON_DIR / f"{icon_stem}_512.png") if icon_stem else None,
        cam_lens=38.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
    )


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if "--only-wave1" in argv:
        build_grand_railway_terminal()
        build_solid_freight_platform()
        build_fluid_freight_platform()
        return 0
    if "--only-semaphores" in argv:
        _build_semaphore("SM_FF_ArcaneBlockSemaphore_R", False, +1.0, None)
        _build_semaphore("SM_FF_ArcaneBlockSemaphore_L", False, -1.0, None)
        _build_semaphore("SM_FF_ArcanePathSemaphore_R", True, +1.0, None)
        _build_semaphore("SM_FF_ArcanePathSemaphore_L", True, -1.0, None)
        return 0

    build_grand_railway_terminal()
    build_solid_freight_platform()
    build_fluid_freight_platform()
    build_empty_and_catwalk_platforms()
    build_iron_buffer_stop()
    _build_semaphore("SM_FF_ArcaneBlockSemaphore_R", False, +1.0, "T_Icon_ArcaneBlockSemaphore")
    _build_semaphore("SM_FF_ArcaneBlockSemaphore_L", False, -1.0, None)
    _build_semaphore("SM_FF_ArcanePathSemaphore_R", True, +1.0, "T_Icon_ArcanePathSemaphore")
    _build_semaphore("SM_FF_ArcanePathSemaphore_L", True, -1.0, None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
