#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 Runed Steam-Rail Rolling Stock (Tier 9 Method):
  1. SM_FF_RunedLocomotive_Body  (BP_Locomotive_C, X[-8.10..8.10], Y[-3.15..3.15], Z[0.58/1.34..7.20])
  2. SM_FF_RunedLocomotive_Core  (Animated Aether-Core Gyroscope attached at UE (80, 0, 435), R<=1.48m)
  3. SM_FF_FreightCarriage_Body   (BP_FreightWagon_C flatcar, X[-8.10..8.10], Y[-2.75..2.75], Z[0.58/1.34..2.52])
  4. SM_FF_FreightCargoCrate      (SM_Freight_Cargo, EXACT X[-6.70..6.70], Y[-2.10..2.10], Z[+2.54..+7.10])
  5. SM_FF_FreightCargoTank       (SM_Freight_Fuel,  EXACT X[-7.20..7.20], Y[-2.50..2.50], Z[+2.58..+7.74])

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_train_pack.py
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
import build_t9_machines_pack as t9  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "railways"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 14000.0, 14.0),
    ("Studio_Fill_Light", Vector((-20.0, -16.0, 14.0)), 6200.0, 16.0),
    ("Studio_Rim_Light", Vector((-16.0, 22.0, 20.0)), 8400.0, 14.0),
]

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((6.0, -7.0, 6.0)), 2200.0, 4.5),
    ("Studio_Fill_Light", Vector((-5.5, -4.5, 3.0)), 1000.0, 5.5),
    ("Studio_Rim_Light", Vector((-4.0, 6.0, 5.0)), 1400.0, 4.5),
]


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
    bevel: float = 0.012,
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


def _add_rail_bogie(
    parts: list[bpy.types.Object],
    prefix: str,
    axle_xs: tuple[float, ...],
    wheel_r: float,
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_loco: bool = True,
) -> None:
    """
    Open-frame rail-aligned bogie assembly so spoked driving wheels & brass rods read boldly from the side:
      - Track rail crowns at |Y| = 0.78 m, Z_top = 1.35 m -> wheels centered at Z_axle = 1.34 + wheel_r.
      - Upper bolster transom & open arched side-frame sit cleanly ABOVE wheel rims (Z >= 1.98 m) with
        narrow pedestal drops strictly at the axles, leaving every spoke, tire, flange & rod unobstructed!
    """
    iron, mithril, brass, cyan = (
        m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"],
        m["M_FF_Brass"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    z_axle = 1.34 + wheel_r
    x_min, x_max = min(axle_xs), max(axle_xs)
    cx = 0.5 * (x_min + x_max)
    span_x = (x_max - x_min) + 1.35

    # Upper bolster transom strictly clear above center rail (Z >= 1.56 m)
    parts.append(_p(f"{prefix}_Bolster", mp.bm_box((cx, 0.0, z_axle + 0.14), (span_x * 0.72, 2.35, 0.30)), iron, col, 0.012))
    parts.append(_p(f"{prefix}_PivotRing", mp.bm_cylinder((cx, 0.0, z_axle + 0.34), 0.72, 0.14, 12, "Z"), brass, col, 0.0))

    # Rail wheels on |Y| = 0.84 m gauge (treads overlap 0.78 rail crown) + inner flanges + spoked centers + connecting rods
    for wi, wx in enumerate(axle_xs):
        parts.append(_p(f"{prefix}_Axle_{wi}", mp.bm_cylinder((wx, 0.0, z_axle), 0.12, 2.38, 8, "Y"), iron, col, 0.0))
        for sy in (-1.0, 1.0):
            ry = sy * 0.84
            # Proud spoked mithril driving wheel cleanly visible from side
            parts.append(
                _p(
                    f"{prefix}_Wheel_{wi}_{sy:+.0f}",
                    mp.bm_spoked_wheel((wx, ry, z_axle), "Y", wheel_r, 0.22, wheel_r * 0.30, 6 if is_loco else 4, 0.048, 12),
                    mithril,
                    col,
                    0.0,
                )
            )
            # Inner flange & outer brass crankpin boss
            parts.append(_p(f"{prefix}_Flange_{wi}_{sy:+.0f}", mp.bm_cylinder((wx, ry - sy * 0.11, z_axle), wheel_r + 0.055, 0.04, 12, "Y"), iron, col, 0.0))
            parts.append(_p(f"{prefix}_HubCap_{wi}_{sy:+.0f}", mp.bm_cylinder((wx, ry + sy * 0.14, z_axle), wheel_r * 0.24, 0.10, 8, "Y"), brass, col, 0.0))
            parts.append(_p(f"{prefix}_CrankPin_{wi}_{sy:+.0f}", mp.bm_cylinder((wx, ry + sy * 0.18, z_axle - wheel_r * 0.36), 0.09, 0.16, 8, "Y"), brass, col, 0.0))

    # Open Wrought-Iron Frame Beams positioned cleanly ABOVE axle centerline so spokes & connecting rods stay visible!
    for sy in (-1.0, 1.0):
        y_rod = sy * 1.02
        y_rail = sy * 1.24
        if len(axle_xs) >= 2:
            parts.append(
                _p(
                    f"{prefix}_MainRod_{sy:+.0f}",
                    mp.bm_beam((x_min, y_rod, z_axle - wheel_r * 0.36), (x_max, y_rod, z_axle - wheel_r * 0.36), 0.11, 0.08),
                    brass,
                    col,
                    0.0,
                )
            )
            # Diagonal piston tie bar on locomotive front bogie
            if is_loco and cx > 0.0:
                parts.append(
                    _p(
                        f"{prefix}_ValveRod_{sy:+.0f}",
                        mp.bm_beam((x_min, y_rod + sy * 0.06, z_axle - wheel_r * 0.36), (x_max + 1.15, sy * 1.42, 2.15), 0.09, 0.07),
                        mithril,
                        col,
                        0.0,
                    )
                )
        # Upper archbar top chord sitting right under deck (Z = 2.04 m)
        parts.append(_p(f"{prefix}_TopChord_{sy:+.0f}", mp.bm_box((cx, y_rail, 2.04), (span_x + 0.35, 0.18, 0.22)), iron, col, 0.0))
        parts.append(_p(f"{prefix}_LowerTie_{sy:+.0f}", mp.bm_beam((x_min, y_rail, z_axle - 0.14), (x_max, y_rail, z_axle - 0.14), 0.12, 0.09), m["M_FF_DarkBasalt"], col, 0.0))
        for wi, wx in enumerate(axle_xs):
            parts.append(_p(f"{prefix}_JBox_{wi}_{sy:+.0f}", mp.bm_box((wx, y_rail, z_axle), (0.36, 0.26, 0.38)), brass, col, 0.0))
            parts.append(_p(f"{prefix}_SpringPed_{wi}_{sy:+.0f}", mp.bm_box((wx, y_rail, 0.5 * (z_axle + 2.04)), (0.24, 0.20, max(0.18, 2.04 - z_axle))), iron, col, 0.0))
        if not is_loco:
            parts.append(_p(f"{prefix}_SideRune_{sy:+.0f}", mp.bm_box((cx, y_rail + sy * 0.10, 2.04), (span_x * 0.55, 0.04, 0.09)), cyan, col, 0.0, smooth=False))


def _add_buffer_beam(
    parts: list[bpy.types.Object],
    prefix: str,
    x_pos: float,
    out_sign: float,
    z_center: float,
    width_y: float,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Heavy wrought-iron & brass buffer beam with twin sprung buffers and central coupler pocket."""
    parts.append(_p(f"{prefix}_Beam", mp.bm_box((x_pos, 0.0, z_center), (0.38, width_y, 0.58)), iron, col, 0.015))
    parts.append(_p(f"{prefix}_BrassCap", mp.bm_box((x_pos + out_sign * 0.16, 0.0, z_center), (0.14, width_y * 0.96, 0.40)), brass, col, 0.01))
    parts.append(_p(f"{prefix}_CouplerHook", mp.bm_box((x_pos + out_sign * 0.34, 0.0, z_center - 0.04), (0.36, 0.32, 0.24)), iron, col, 0.01))
    for sy in (-0.82, +0.82):
        parts.append(_p(f"{prefix}_BufStem_{sy:+.1f}", mp.bm_cylinder((x_pos + out_sign * 0.28, sy, z_center), 0.16, 0.28, 10, "X"), iron, col, 0.0))
        parts.append(_p(f"{prefix}_BufPad_{sy:+.1f}", mp.bm_cylinder((x_pos + out_sign * 0.42, sy, z_center), 0.24, 0.10, 12, "X"), brass, col, 0.0))


# ---------------------------------------------------------------------------
# 1. SM_FF_RunedLocomotive_Body + SM_FF_RunedLocomotive_Core
# ---------------------------------------------------------------------------

def build_runed_locomotive() -> None:
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, patina, mahog, oak, ember, cyan, aurora, star, glass = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Copper"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_PatinaCopper"],
        m["M_FF_Mahogany"], m["M_FF_WarmOak"], m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Open Rail-Aligned Running Gear (X = +4.55 front, X = -4.55 rear, R=0.68m spoked drivers visible from side!)
    _add_rail_bogie(parts, "Loco_BogieF", (+3.55, +5.55), 0.68, m, col, is_loco=True)
    _add_rail_bogie(parts, "Loco_BogieR", (-5.55, -3.55), 0.68, m, col, is_loco=True)

    # Center Under-Sill Arcane Collector Pods safely between bogies & outside rails (|Y| = 1.65 m, X in [-1.5, +1.5])
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Loco_UnderPod_{sy:+.0f}", mp.bm_box((+0.10, sy * 1.58, 1.62), (2.75, 0.56, 0.85)), basalt, col, 0.012))
        parts.append(_p(f"Loco_PodTrim_{sy:+.0f}", mp.bm_box((+0.10, sy * 1.88, 1.62), (2.35, 0.08, 0.22)), brass, col, 0.0))
        parts.append(_p(f"Loco_PodRune_{sy:+.0f}", mp.bm_box((+0.10, sy * 1.93, 1.62), (1.75, 0.05, 0.12)), cyan, col, 0.0, smooth=False))

    parts.append(_p("Loco_Chassis", mp.bm_box((-0.45, 0.0, 2.38), (14.90, 2.35, 0.54)), iron, col, 0.018))
    parts.append(_p("Loco_Deck", mp.bm_box((-0.45, 0.0, 2.74), (14.60, 4.75, 0.18)), basalt, col, 0.015))
    parts.append(_p("Loco_RunningBoard", mp.bm_box((+0.10, 0.0, 2.70), (13.40, 5.15, 0.12)), mithril, col, 0.012))
    _add_buffer_beam(parts, "Loco_RearBuf", -7.82, -1.0, 2.26, 4.70, iron, brass, col)

    # Default thin bars & detail brackets to bevel=0.0 so hero bevels stay crisp well within tri budget
    parts.append(_p("Loco_NoseApron", mp.bm_box((+7.05, 0.0, 2.28), (0.68, 4.95, 0.56)), iron, col, 0.012))
    parts.append(_p("Loco_CowNose", mp.bm_frustum(1.42, 2.35, 0.52, 2.25, 0.22, 1.30, cx=+7.46, cy=0.0), iron, col, 0.0))
    for k in range(-3, 4):
        ky = k * 0.42
        z_bot = 1.42 if abs(ky) < 1.20 else 0.72
        parts.append(_p(f"Loco_CowBar_{k:+d}", mp.bm_beam((+7.08, ky, 2.22), (+7.98 - abs(ky) * 0.22, ky * 0.84, z_bot), 0.11, 0.11), iron, col, 0.0))
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Loco_CowWing_{sy:+.0f}", mp.bm_frustum(0.68, 2.20, 0.58, 0.52, 0.28, 0.36, cx=+7.28, cy=sy * 1.72), basalt, col, 0.0))
        parts.append(_p(f"Loco_CowTrim_{sy:+.0f}", mp.bm_beam((+7.12, sy * 2.20, 2.20), (+7.72, sy * 1.38, 0.76), 0.12, 0.10), brass, col, 0.0))
    parts.append(_p("Loco_ProwShield", mp.bm_box((+7.55, 0.0, 2.26), (0.28, 0.78, 0.72)), gold, col, 0.0))
    parts.append(_p("Loco_ProwGem", mp.bm_octa_crystal((+7.74, 0.0, 2.26), 0.16, 0.42), cyan, col, 0.0, smooth=False))

    # Side Pressure Cylinders, Copper Steam Manifolds, Valves & Firebox Grates
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Loco_CylDrum_{sy:+.0f}", mp.bm_cylinder((+4.95, sy * 2.15, 2.20), 0.58, 2.85, 14, "X"), basalt, col, 0.0))
        for rx in (+3.65, +6.25):
            parts.append(_p(f"Loco_CylCap_{rx:.1f}_{sy:+.0f}", mp.bm_tube_ring((rx, sy * 2.15, 2.20), 0.64, 0.52, 0.18, 14, "X"), brass, col, 0.0))
        parts.append(_p(f"Loco_SteamChest_{sy:+.0f}", mp.bm_box((+4.95, sy * 2.05, 2.95), (2.25, 0.62, 0.46)), copper, col, 0.012))
        # Curved external copper steam pipe from Steam Dome down to cylinder chest
        p_pts = mp.sample_cubic_bezier((+4.45, sy * 0.55, 5.85), (+4.55, sy * 1.72, 5.20), (+4.70, sy * 2.08, 4.10), (+4.85, sy * 2.05, 3.18), steps=4)
        parts.append(_p(f"Loco_SteamPipe_{sy:+.0f}", mp.bm_curved_pipe(p_pts, 0.14, segs=8, collar_indices=[0, 4]), copper, col, 0.0))
        t9._add_clean_handwheel_valve(parts, f"Loco_Valve_{sy:+.0f}", (+5.85, sy * 2.22, 3.35), "+Y" if sy > 0 else "-Y", 0.24, brass, iron, col)
        mp.add_pressure_gauge(parts, f"Loco_Gauge_{sy:+.0f}", (+3.25, sy * 1.98, 4.45), "+Y" if sy > 0 else "-Y", 0.24, brass, gold, iron, col)

        # Running-board brass safety rails forward of cab
        mp.add_catwalk_railing(
            parts,
            f"Loco_FrontRail_{sy:+.0f}",
            [(-1.25, sy * 2.48, 2.76), (+2.85, sy * 2.48, 2.76), (+6.90, sy * 2.32, 2.76)],
            brass,
            col,
            height=0.72,
            mid_rail=True,
            closed=False,
            post_w=0.07,
            rail_w=0.055,
        )

        # Flanking glowing Firebox Alcoves beneath the central Aether-Reactor Chamber
        parts.append(_p(f"Loco_FireHood_{sy:+.0f}", mp.bm_box((+0.80, sy * 2.02, 3.18), (2.55, 0.28, 0.88)), iron, col, 0.0))
        parts.append(_p(f"Loco_FireEmber_{sy:+.0f}", mp.bm_box((+0.80, sy * 2.15, 3.18), (2.15, 0.08, 0.62)), ember, col, 0.0, smooth=False))
        for bx in (-0.10, +0.50, +1.10, +1.70):
            parts.append(_p(f"Loco_FireGrate_{bx:.1f}_{sy:+.0f}", mp.bm_box((bx, sy * 2.23, 3.18), (0.09, 0.08, 0.78)), iron, col, 0.0))

    # 2. Fore Hammered-Copper & Iron Smokebox (X = +2.85..+6.88 m, Z_center = 4.35 m)
    parts.append(_p("Loco_BoilerFore", mp.bm_cylinder((+4.05, 0.0, 4.35), 1.72, 2.40, 16, "X"), copper, col, 0.0))
    parts.append(_p("Loco_Smokebox", mp.bm_cylinder((+6.08, 0.0, 4.35), 1.76, 1.66, 16, "X"), iron, col, 0.0))
    parts.append(_p("Loco_SmokeDoor", mp.bm_cylinder((+6.98, 0.0, 4.35), 1.68, 0.24, 16, "X", radius2=1.22), basalt, col, 0.0))
    parts.append(_p("Loco_SmokeCompass", mp.bm_cylinder((+7.12, 0.0, 4.35), 0.72, 0.14, 12, "X"), gold, col, 0.0))
    parts.append(_p("Loco_SmokeGlyph", mp.bm_octa_crystal((+7.22, 0.0, 4.35), 0.34, 0.18), cyan, col, 0.0, smooth=False))
    parts.append(_p("Loco_BoilerSaddle", mp.bm_box((+5.10, 0.0, 3.10), (3.60, 2.55, 0.95)), basalt, col, 0.015))
    for bx in (+2.92, +4.10, +5.25, +6.82):
        parts.append(_p(f"Loco_BoilerBand_{bx:.2f}", mp.bm_tube_ring((bx, 0.0, 4.35), 1.84, 1.68, 0.20, 16, "X"), brass, col, 0.0))

    # Gothic Smokestack (X = +5.95 m, rising to Z = 7.18 m) & Twin Brass Steam Domes
    parts.append(_p("Loco_StackBase", mp.bm_frustum(5.78, 6.08, 0.78, 0.78, 0.56, 0.56, cx=+5.95, cy=0.0), iron, col, 0.0))
    parts.append(_p("Loco_StackShaft", mp.bm_cylinder((+5.95, 0.0, 6.45), 0.44, 0.85, 12, "Z", radius2=0.58), iron, col, 0.0))
    parts.append(_p("Loco_StackCrown", mp.bm_cylinder((+5.95, 0.0, 6.98), 0.76, 0.32, 12, "Z", radius2=0.60), gold, col, 0.0))
    parts.append(_p("Loco_StackRim", mp.bm_tube_ring((+5.95, 0.0, 7.12), 0.78, 0.52, 0.12, 12, "Z"), brass, col, 0.0))
    # Twin Brass Steam Domes + Relief Whistle Assembly & Brass Finial Ribs on Smokestack
    for dx, r_dome, h_dome in ((+3.70, 0.62, 0.82), (+4.62, 0.52, 0.68)):
        parts.append(_p(f"Loco_DomeBase_{dx:.2f}", mp.bm_cylinder((dx, 0.0, 6.12), r_dome, h_dome, 12, "Z", radius2=r_dome * 0.76), brass, col, 0.0))
        parts.append(_p(f"Loco_DomeCap_{dx:.2f}", mp.bm_cylinder((dx, 0.0, 6.12 + h_dome * 0.52), r_dome * 0.76, 0.22, 12, "Z", radius2=0.14), gold, col, 0.0))
    parts.append(_p("Loco_WhistleStem", mp.bm_cylinder((+3.18, 0.0, 6.12), 0.14, 0.48, 8, "Z"), brass, col, 0.0))
    parts.append(_p("Loco_WhistleBell", mp.bm_cylinder((+3.18, 0.0, 6.46), 0.20, 0.28, 8, "Z", radius2=0.08), gold, col, 0.0))

    # Headlamp Hood aligned at Vanilla SpotlightBeam (+7.08, 0.0, 3.45) + Upper Marker Lamp
    parts.append(_p("Loco_HeadlampBracket", mp.bm_box((+6.98, 0.0, 3.12), (0.58, 0.72, 0.24)), iron, col, 0.0))
    parts.append(_p("Loco_HeadlampHousing", mp.bm_cylinder((+7.12, 0.0, 3.45), 0.48, 0.44, 12, "X"), brass, col, 0.0))
    parts.append(_p("Loco_HeadlampLens", mp.bm_cylinder((+7.34, 0.0, 3.45), 0.36, 0.08, 12, "X"), cyan, col, 0.0, smooth=False))
    parts.append(_p("Loco_TopLampBox", mp.bm_box((+6.72, 0.0, 6.15), (0.48, 0.62, 0.56)), iron, col, 0.0))
    parts.append(_p("Loco_TopLampLens", mp.bm_cylinder((+6.98, 0.0, 6.15), 0.22, 0.08, 10, "X"), cyan, col, 0.0, smooth=False))

    # 3. Open Central Crystal Aether-Core Reactor Chamber (X = -1.25..+2.85 m, open inside R < 1.65 m!)
    for rx in (-1.22, +2.82):
        parts.append(_p(f"Loco_CoreCollar_{rx:+.2f}", mp.bm_tube_ring((rx, 0.0, 4.35), 2.02, 1.64, 0.34, 16, "X"), mithril, col, 0.0))
        parts.append(_p(f"Loco_CoreTrim_{rx:+.2f}", mp.bm_tube_ring((rx, 0.0, 4.35), 2.10, 1.72, 0.16, 16, "X"), gold, col, 0.0))
    parts.append(_p("Loco_CoreCradle", mp.bm_box((+0.80, 0.0, 2.75), (4.10, 2.70, 0.32)), basalt, col, 0.012))
    parts.append(_p("Loco_CoreGlass", mp.bm_open_cylinder((+0.80, 0.0, 4.35), 1.78, 3.88, 18, "X"), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    # 4 Continuous Swept Mithril + Sun-Gold Gothic Reactor Ribs Outside Glass Shell (zero obstruction to spinning core!)
    for k, ang_deg in enumerate((-42.0, +42.0, +138.0, -138.0)):
        th = math.radians(ang_deg)
        cy_n, cz_n = math.cos(th), math.sin(th)
        r_mid = 1.96
        r_end = 1.88
        rib_pts = [
            (-1.22, cy_n * r_end, 4.35 + cz_n * r_end),
            (-0.20, cy_n * r_mid, 4.35 + cz_n * r_mid),
            (+0.80, cy_n * (r_mid + 0.04), 4.35 + cz_n * (r_mid + 0.04)),
            (+1.80, cy_n * r_mid, 4.35 + cz_n * r_mid),
            (+2.82, cy_n * r_end, 4.35 + cz_n * r_end),
        ]
        parts.append(_p(f"Loco_CoreRib_{k}", t9._bm_loft_rect_path(rib_pts, 0.24, 0.20, side_vec=(0.0, -cz_n, cy_n)), mithril, col, 0.0))
        gold_pts = [(p[0], p[1] * 1.07, 4.35 + (p[2] - 4.35) * 1.07) for p in rib_pts]
        parts.append(_p(f"Loco_CoreGoldRib_{k}", t9._bm_loft_rect_path(gold_pts, 0.12, 0.12, side_vec=(0.0, -cz_n, cy_n)), gold, col, 0.0))

    # 4. Royal Mahogany & Mithril Clerestory Engineer Cab (X = -7.80..-1.35 m, Z = 2.82..7.18 m)
    parts.append(_p("Loco_CabLower", mp.bm_box((-4.58, 0.0, 3.72), (6.20, 5.25, 1.88)), mahog, col, 0.018))
    parts.append(_p("Loco_CabFrontWall", mp.bm_box((-1.42, 0.0, 4.55), (0.34, 5.15, 3.45)), basalt, col, 0.015))
    for sy in (-1.0, 1.0):
        # Wainscot trim & side glowing rune plaque
        parts.append(_p(f"Loco_CabBelt_{sy:+.0f}", mp.bm_box((-4.58, sy * 2.66, 4.58), (6.32, 0.14, 0.24)), brass, col, 0.0))
        parts.append(_p(f"Loco_CabPlaque_{sy:+.0f}", mp.bm_box((-4.58, sy * 2.65, 3.68), (3.40, 0.08, 0.65)), iron, col, 0.0))
        parts.append(_p(f"Loco_CabRune_{sy:+.0f}", mp.bm_box((-4.58, sy * 2.71, 3.68), (2.75, 0.04, 0.26)), cyan, col, 0.0, smooth=False))
        for px in (-7.48, -5.55, -3.55, -1.55):
            parts.append(_p(f"Loco_CabPilaster_{px:.2f}_{sy:+.0f}", mp.bm_box((px, sy * 2.62, 5.45), (0.38, 0.34, 1.82)), mithril, col, 0.0))
        for wx in (-6.50, -4.55, -2.55):
            parts.append(_p(f"Loco_CabWinArch_{wx:.2f}_{sy:+.0f}", mp.bm_arched_alcove_frame((wx, sy * 2.62, 5.42), 1.35, 1.48, 0.22, 0.16, "+Y" if sy > 0 else "-Y", 5), brass, col, 0.0))
        # Clear single-walled side glazing band
        parts.append(_p(f"Loco_CabGlass_{sy:+.0f}", mp.bm_box((-4.55, sy * 2.52, 5.38), (5.50, 0.04, 1.32)), glass, col, bevel=0.0, smooth=False, recalc_normals=False))

    # Grounded rear boarding steps (diagonal stringers rising solidly from step tread into chassis deck!) + interior cab hearth
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Loco_StepPost_{sy:+.0f}", mp.bm_box((-7.65, sy * 2.42, 4.10), (0.14, 0.14, 2.75)), brass, col, 0.0))
        parts.append(_p(f"Loco_StepHangerA_{sy:+.0f}", mp.bm_box((-7.65, sy * 2.38, 2.22), (0.12, 0.12, 1.15)), iron, col, 0.0))
        parts.append(_p(f"Loco_StepHangerB_{sy:+.0f}", mp.bm_box((-7.05, sy * 2.38, 2.22), (0.12, 0.12, 1.15)), iron, col, 0.0))
        parts.append(_p(f"Loco_StepTread_{sy:+.0f}", mp.bm_box((-7.35, sy * 2.34, 1.68), (0.85, 0.48, 0.14)), brass, col, 0.0))
    parts.append(_p("Loco_CabConsole", mp.bm_box((-2.10, 0.0, 3.65), (0.75, 2.60, 1.55)), brass, col, 0.0))
    parts.append(_p("Loco_CabHearthGlow", mp.bm_cylinder((-1.75, 0.0, 3.55), 0.42, 0.22, 10, "X"), ember, col, 0.0, smooth=False))

    # Pitched Vaulted Copper & Mithril Cab Roof + Raised Clerestory + Gold Crest
    parts.append(_p("Loco_CabEaveCornice", mp.bm_box((-4.62, 0.0, 6.28), (6.72, 5.75, 0.22)), gold, col, 0.012))
    parts.append(_p("Loco_CabRoofLow", mp.bm_frustum(6.35, 6.88, 3.45, 2.95, 2.95, 2.25, cx=-4.62, cy=0.0), patina, col, 0.015))
    parts.append(_p("Loco_CabClerestory", mp.bm_box((-4.62, 0.0, 6.96), (5.60, 2.20, 0.34)), mithril, col, 0.0))
    parts.append(_p("Loco_CabCrest", mp.bm_box((-4.62, 0.0, 7.16), (6.20, 0.38, 0.18)), gold, col, 0.0))

    ucx = [("UCX_SM_FF_RunedLocomotive_Body_01", (0.0, 0.0, 3.88), (15.80, 5.40, 6.60))]
    _check_budget("SM_FF_RunedLocomotive_Body", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunedLocomotive_Body",
        parts=parts,
        ucx_boxes=ucx,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((15.5, -17.5, 6.8)),
        target=Vector((0.0, 0.0, 3.4)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_RunedLocomotive_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedLocomotive_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_RunedLocomotive_256.png",
        icon_512=ICON_DIR / "T_Icon_RunedLocomotive_512.png",
        cam_lens=44.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_RunedLocomotive_Body.png",
    )


def _centered_coil(
    center: tuple[float, float, float],
    radius: float,
    wire_r: float,
    length: float,
    turns: float,
    mirror_chirality: bool = False,
) -> bmesh.types.BMesh:
    """Create a smooth manifold helical coil at exact world `center` along X (positive turns avoids 12-step clamp)."""
    bm = mp.bm_coil_spring((0.0, 0.0, 0.0), radius, wire_r, length, turns=abs(turns), steps_per_turn=18, wire_sides=7, axis="X")
    if mirror_chirality:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((1.0, -1.0, 1.0, 1.0)), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    return bm


def build_runed_locomotive_core() -> None:
    """Spinning Mithril & Sun-Gold Aether-Core Gyroscope centered strictly at (0,0,0) inside R=1.78m glass bay."""
    col, m = _setup_scene()
    mithril, gold, cyan, aurora, star = (
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts: list[bpy.types.Object] = [
        _p("LC_HeartStar", mp.bm_octa_crystal((0.0, 0.0, 0.0), 0.56, 1.35), star, col, 0.0, smooth=False),
        _p("LC_HeartRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.80, 0.66, 0.14, 18, "X"), cyan, col, 0.0, smooth=False),
        _p("LC_HelixA", _centered_coil((0.0, 0.0, 0.0), 0.92, 0.095, 2.20, 2.0, mirror_chirality=False), aurora, col, 0.0),
        _p("LC_HelixB", _centered_coil((0.0, 0.0, 0.0), 0.74, 0.080, 1.95, 2.0, mirror_chirality=True), cyan, col, 0.0),
        _p("LC_GyroOuter", t9._bm_tilted_ring((0.0, 0.0, 0.0), 1.40, 1.22, 0.20, (24.0, 16.0, 10.0), 24), gold, col, 0.0),
        _p("LC_GyroMid", t9._bm_tilted_ring((0.0, 0.0, 0.0), 1.18, 1.02, 0.16, (-34.0, 42.0, 0.0), 22), mithril, col, 0.0),
        _p("LC_GyroInner", t9._bm_tilted_ring((0.0, 0.0, 0.0), 0.98, 0.84, 0.14, (64.0, -24.0, 30.0), 20), gold, col, 0.0),
    ]
    rot_m = Euler((math.radians(24.0), math.radians(16.0), math.radians(10.0)), "XYZ").to_matrix()
    for k in range(6):
        th = math.radians(k * 60.0)
        p_out = rot_m @ Vector((1.44 * math.cos(th), 1.44 * math.sin(th), 0.0))
        parts.append(_p(f"LC_Node_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.15, 0.36), cyan if k % 2 == 0 else aurora, col, 0.0, smooth=False))

    _check_budget("SM_FF_RunedLocomotive_Core", parts, 3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunedLocomotive_Core",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=gold,
        cam_loc=Vector((4.8, -5.2, 3.0)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_RunedLocomotive_Core.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedLocomotive_Core.fbx",
        cam_lens=46.0,
        texels_per_meter=0.50,
        qa_out=QA_DIR / "QA_SM_FF_RunedLocomotive_Core.png",
    )


# ---------------------------------------------------------------------------
# 2-4. Freight Carriage Flatcar, Solid Cargo Crate & Alchemical Cargo Tank
# ---------------------------------------------------------------------------

def build_freight_carriage_and_cargos() -> None:
    # A. SM_FF_FreightCarriage_Body (Z_wheels = 1.34 m, deck Z_top = 2.50 m strictly below cargo bases 2.54/2.58 m)
    col, m = _setup_scene()
    basalt, iron, brass, mithril, oak, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_Brass"],
        m["M_FF_MithrilSteel"], m["M_FF_WarmOak"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []
    _add_rail_bogie(parts, "Wag_BogieF", (+3.85, +5.65), 0.56, m, col, is_loco=False)
    _add_rail_bogie(parts, "Wag_BogieR", (-5.65, -3.85), 0.56, m, col, is_loco=False)

    parts.append(_p("Wag_SpineGirder", mp.bm_box((0.0, 0.0, 2.16), (15.50, 2.15, 0.34)), iron, col, 0.012))
    parts.append(_p("Wag_OakDeck", mp.bm_box((0.0, 0.0, 2.38), (15.80, 4.68, 0.24)), oak, col, 0.016))
    parts.append(_p("Wag_CenterChock", mp.bm_box((0.0, 0.0, 2.45), (14.40, 4.10, 0.14)), basalt, col, 0.01))
    for sx in (-6.80, -3.40, 0.0, +3.40, +6.80):
        parts.append(_p(f"Wag_CrossRib_{sx:+.1f}", mp.bm_box((sx, 0.0, 2.28), (0.32, 4.88, 0.42)), iron, col, 0.0))
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Wag_SillFrame_{sy:+.0f}", mp.bm_box((0.0, sy * 2.36, 2.36), (15.60, 0.18, 0.32)), mithril, col, 0.01))
        parts.append(_p(f"Wag_SillRune_{sy:+.0f}", mp.bm_box((0.0, sy * 2.46, 2.36), (11.80, 0.05, 0.11)), cyan, col, 0.0, smooth=False))
    for kx in (-6.95, -2.40, +2.40, +6.95):
        for sy in (-2.34, +2.34):
            parts.append(_p(f"Wag_Stake_{kx:+.1f}_{sy:+.1f}", mp.bm_box((kx, sy, 2.74), (0.28, 0.24, 0.62)), brass, col, 0.0))
    _add_buffer_beam(parts, "Wag_BufF", +7.92, +1.0, 2.20, 4.70, iron, brass, col)
    _add_buffer_beam(parts, "Wag_BufR", -7.92, -1.0, 2.20, 4.70, iron, brass, col)

    _check_budget("SM_FF_FreightCarriage_Body", parts, 8000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCarriage_Body",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCarriage_Body_01", (0.0, 0.0, 1.55), (15.90, 4.80, 1.95))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.5, -16.5, 5.2)),
        target=Vector((0.0, 0.0, 1.8)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCarriage_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCarriage_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_FreightCarriage_256.png",
        icon_512=ICON_DIR / "T_Icon_FreightCarriage_512.png",
        cam_lens=44.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCarriage_Body.png",
    )

    # B. SM_FF_FreightCargoCrate (EXACT X[-6.70..+6.70], Y[-2.10..+2.10], Z[+2.54..+7.10])
    # Clean pitched copper gable roof (extruded prism, 0 twisted frustum!) + ornate arched Gothic end-bulkhead gates!
    col, m = _setup_scene()
    basalt, iron, brass, mithril, gold, patina, mahog, oak, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"], m["M_FF_PatinaCopper"], m["M_FF_Mahogany"], m["M_FF_WarmOak"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("Crate_SkidBase", mp.bm_box((0.0, 0.0, 2.74), (13.34, 4.14, 0.40)), basalt, col, 0.015),
        _p("Crate_MainHull", mp.bm_box((0.0, 0.0, 4.58), (12.84, 3.74, 3.30)), mahog, col, 0.02),
        _p("Crate_UpperBelt", mp.bm_box((0.0, 0.0, 6.22), (13.14, 3.96, 0.24)), brass, col, 0.012),
        _p("Crate_RoofEave", mp.bm_box((0.0, 0.0, 6.46), (12.88, 3.72, 0.26)), iron, col, 0.012),
        _p("Crate_RoofGable", mp.bm_box((0.0, 0.0, 6.72), (12.40, 2.75, 0.34)), patina, col, 0.015),
        _p("Crate_RoofCrest", mp.bm_box((0.0, 0.0, 6.98), (12.60, 0.56, 0.20)), gold, col, 0.012),
    ]
    for rx in (-6.22, -3.11, 0.0, +3.11, +6.22):
        parts.append(_p(f"Crate_Buttress_{rx:+.2f}", mp.bm_box((rx, 0.0, 4.58), (0.38, 4.04, 3.60)), mithril, col, 0.014))
        parts.append(_p(f"Crate_ArchRib_{rx:+.2f}", mp.bm_box((rx, 0.0, 6.56), (0.28, 3.84, 0.48)), iron, col, 0.01))
    for mx in (-4.66, -1.55, +1.55, +4.66):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"Crate_PanelOak_{mx:+.2f}_{sy:+.0f}", mp.bm_box((mx, sy * 1.90, 4.55), (2.25, 0.10, 2.35)), oak, col, 0.012))
            parts.append(_p(f"Crate_ArchFrame_{mx:+.2f}_{sy:+.0f}", mp.bm_arched_alcove_frame((mx, sy * 1.97, 4.55), 1.38, 1.75, 0.14, 0.14, "+Y" if sy > 0 else "-Y", 6), brass, col, 0.0))
            parts.append(_p(f"Crate_WardingSeal_{mx:+.2f}_{sy:+.0f}", mp.bm_box((mx, sy * 2.02, 4.55), (0.68, 0.06, 0.95)), cyan, col, 0.0, smooth=False))
    # Ornate arched bulkhead doors & cross-braces capping BOTH -X and +X ends cleanly!
    for sx_end in (-1.0, 1.0):
        ex = sx_end * 6.48
        parts.append(_p(f"Crate_EndOak_{sx_end:+.0f}", mp.bm_box((ex, 0.0, 4.58), (0.14, 3.25, 3.05)), oak, col, 0.012))
        parts.append(_p(f"Crate_EndArch_{sx_end:+.0f}", mp.bm_arched_alcove_frame((ex + sx_end * 0.07, 0.0, 4.58), 2.15, 2.45, 0.16, 0.18, "+X" if sx_end > 0 else "-X", 6), brass, col, 0.0))
        parts.append(_p(f"Crate_EndSeal_{sx_end:+.0f}", mp.bm_box((ex + sx_end * 0.11, 0.0, 4.58), (0.06, 0.92, 1.15)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"Crate_EndGable_{sx_end:+.0f}", mp.bm_box((ex * 0.96, 0.0, 6.62), (0.36, 2.78, 0.56)), basalt, col, 0.012))
    for kx in (-5.40, +5.40):
        for ky in (-1.35, +1.35):
            parts.append(_p(f"Crate_LiftRing_{kx:+.1f}_{ky:+.1f}", mp.bm_tube_ring((kx, ky, 6.94), 0.18, 0.10, 0.08, 10, "X"), gold, col, 0.0))

    _check_budget("SM_FF_FreightCargoCrate", parts, 6500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCargoCrate",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCargoCrate_01", (0.0, 0.0, 4.82), (13.30, 4.16, 4.52))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.0, -15.5, 9.5)),
        target=Vector((0.0, 0.0, 4.80)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCargoCrate.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoCrate.fbx",
        cam_lens=46.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoCrate.png",
    )

    # C. SM_FF_FreightCargoTank (EXACT X[-7.20..+7.20], Y[-2.50..+2.50], Z[+2.58..+7.74])
    col, m = _setup_scene()
    basalt, iron, copper, brass, mithril, gold, cyan, aurora, glass = (
        m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_Copper"], m["M_FF_Brass"],
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AuroraTealGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("Tank_Skid", mp.bm_box((0.0, 0.0, 2.80), (13.95, 4.24, 0.44)), basalt, col, 0.015),
    ]
    z_tc = 5.06
    for sx in (-1.0, 1.0):
        # Split copper barrel + 3-ring dished spherical end bulkheads with glowing end crystal medallions!
        parts.append(_p(f"Tank_Barrel_{sx:+.0f}", mp.bm_cylinder((sx * 3.70, 0.0, z_tc), 2.08, 5.56, 20, "X"), copper, col, 0.0))
        for step_i, (r_cap, off_x, mat_cap) in enumerate(((1.92, 6.56, iron), (1.58, 6.76, mithril), (1.08, 6.94, copper))):
            parts.append(_p(f"Tank_DomeRing_{sx:+.0f}_{step_i}", mp.bm_cylinder((sx * off_x, 0.0, z_tc), r_cap, 0.24, 18, "X"), mat_cap, col, 0.0))
        parts.append(_p(f"Tank_EndBoss_{sx:+.0f}", mp.bm_tube_ring((sx * 7.06, 0.0, z_tc), 0.72, 0.36, 0.14, 16, "X"), gold, col, 0.0))
        parts.append(_p(f"Tank_EndCore_{sx:+.0f}", mp.bm_cylinder((sx * 7.09, 0.0, z_tc), 0.34, 0.10, 12, "X"), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"Tank_SightRim_{sx:+.0f}", mp.bm_tube_ring((sx * 0.94, 0.0, z_tc), 2.26, 2.02, 0.18, 20, "X"), gold, col, 0.0))
        # Twin ornate top pressure domes (Z <= 7.72 m)
        dx = sx * 3.25
        parts.append(_p(f"Tank_TopDome_{sx:+.0f}", mp.bm_cylinder((dx, 0.0, 7.22), 0.78, 0.72, 16, "Z", radius2=0.56), mithril, col, 0.0))
        parts.append(_p(f"Tank_DomeCrown_{sx:+.0f}", mp.bm_tube_ring((dx, 0.0, 7.56), 0.64, 0.40, 0.16, 16, "Z"), gold, col, 0.0))
        # Lower discharge manifold + valve + pressure gauge on each side
        m_pts = mp.sample_cubic_bezier((sx * 0.60, sx * 2.22, 3.60), (sx * 2.40, sx * 2.34, 3.35), (sx * 4.50, sx * 2.30, 3.15), (sx * 5.80, sx * 2.15, 2.95), steps=5)
        parts.append(_p(f"Tank_Manifold_{sx:+.0f}", mp.bm_curved_pipe(m_pts, 0.16, segs=10, collar_indices=[0, 5]), copper, col, 0.0))
        t9._add_clean_handwheel_valve(parts, f"Tank_Valve_{sx:+.0f}", (sx * 2.55, sx * 2.38, 3.35), "+Y" if sx > 0 else "-Y", 0.28, brass, iron, col)
        mp.add_pressure_gauge(parts, f"Tank_Gauge_{sx:+.0f}", (sx * 4.65, sx * 2.18, 4.45), "+Y" if sx > 0 else "-Y", 0.28, brass, gold, iron, col)

    # Top maintenance bridge walkway connecting twin domes + subtle top safety rails (Z <= 7.72 m) & side boarding ladder
    parts.append(_p("Tank_TopWalk", mp.bm_box((0.0, 0.0, 7.18), (5.20, 0.92, 0.14)), iron, col, 0.0))
    for sy_r in (-0.42, +0.42):
        parts.append(_p(f"Tank_TopRail_{sy_r:+.2f}", mp.bm_box((0.0, sy_r, 7.56), (4.60, 0.05, 0.05)), brass, col, 0.0))
    for sx_post in (-2.25, 0.0, +2.25):
        for sy_r in (-0.42, +0.42):
            parts.append(_p(f"Tank_TopPost_{sx_post:+.1f}_{sy_r:+.2f}", mp.bm_box((sx_post, sy_r, 7.38), (0.06, 0.06, 0.42)), brass, col, 0.0))
    for sx_st in (+1.35, +1.85):
        parts.append(_p(f"Tank_LadStile_{sx_st:+.2f}", mp.bm_beam((sx_st, -2.18, 2.95), (sx_st, -1.65, 7.15), 0.06, 0.06), iron, col, 0.0))
    for ri in range(6):
        t_r = (ri + 1) / 7.0
        parts.append(_p(f"Tank_LadRung_{ri}", mp.bm_beam((+1.35, -2.18 + t_r * 0.53, 2.95 + t_r * 4.20), (+1.85, -2.18 + t_r * 0.53, 2.95 + t_r * 4.20), 0.045, 0.045), brass, col, 0.0))
    for rx in (-6.20, -4.15, -2.05, +2.05, +4.15, +6.20):
        parts.append(_p(f"Tank_Band_{rx:+.2f}", mp.bm_tube_ring((rx, 0.0, z_tc), 2.22, 2.04, 0.20, 20, "X"), brass, col, 0.0))
        parts.append(_p(f"Tank_Saddle_{rx:+.2f}", mp.bm_box((rx, 0.0, 3.22), (0.36, 3.65, 0.88)), iron, col, 0.012))
    parts.append(_p("Tank_CenterSaddle", mp.bm_box((0.0, 0.0, 3.05), (0.48, 3.80, 0.54)), iron, col, 0.012))

    # Central Crystal Sight Chamber (single-walled glass outside glowing fluid core & spiral coil centered cleanly at z_tc!)
    parts.append(_p("Tank_CoreGlow", mp.bm_cylinder((0.0, 0.0, z_tc), 1.32, 1.92, 16, "X"), cyan, col, 0.0, smooth=False))
    parts.append(_p("Tank_CoreCoil", _centered_coil((0.0, 0.0, z_tc), 1.62, 0.11, 1.72, 2.0), aurora, col, 0.0))
    parts.append(_p("Tank_SightGlass", mp.bm_open_cylinder((0.0, 0.0, z_tc), 2.16, 1.84, 20, "X"), glass, col, bevel=0.0, smooth=True, recalc_normals=False))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        cy_b, cz_b = 2.24 * math.cos(th), z_tc + 2.24 * math.sin(th)
        parts.append(_p(f"Tank_CageBar_{k}", mp.bm_beam((-0.96, cy_b, cz_b), (+0.96, cy_b, cz_b), 0.16, 0.16), iron, col, 0.0))

    _check_budget("SM_FF_FreightCargoTank", parts, 6500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCargoTank",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCargoTank_01", (0.0, 0.0, 5.16), (14.20, 4.85, 5.10))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.5, -16.0, 10.2)),
        target=Vector((0.0, 0.0, 5.10)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCargoTank.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoTank.fbx",
        cam_lens=46.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoTank.png",
    )


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    build_runed_locomotive()
    build_runed_locomotive_core()
    build_freight_carriage_and_cargos()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
