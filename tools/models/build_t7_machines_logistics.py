#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 7 Machines & Mk.5 Levitation Logistics (AAA Pass):
  1. SM_FF_AlchemicalCalcinator          (Build_Blender_C / SM_Blender_01)
  2. SM_FF_AlchemicalCalcinator_Agitator (Animated rotor replacing SM_Blender_VAT)
  3. SM_FF_LevitationBelt_Mk5            (Build_ConveyorBeltMk5_C, 4 LODs, 1 material slot)
  4. SM_FF_LevitationLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf} (Build_ConveyorLiftMk5_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t7_machines_logistics.py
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
import build_t4_belt_and_lift as t4_belt  # noqa: E402
import build_t5_machines_pack as t5_mach  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "levitation_belt_mk5"
BLEND_MACH_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "machines"
BLEND_LOG_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "logistics"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((24.0, -26.0, 28.0)), 7200.0, 12.0),
    ("Studio_Fill_Light", Vector((-24.0, -18.0, 16.0)), 3200.0, 15.0),
    ("Studio_Rim_Light", Vector((-18.0, 26.0, 24.0)), 4200.0, 12.0),
]

BELT_LIGHTS = [
    ("Studio_Key_Light", Vector((3.5, -2.5, 4.0)), 360.0),
    ("Studio_Fill_Light", Vector((-2.0, -2.5, 2.5)), 170.0),
    ("Studio_Rim_Light", Vector((-1.5, 3.5, 3.0)), 250.0),
]

LIFT_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.5, 11.5)), 2800.0, 6.0),
    ("Studio_Fill_Light", Vector((-9.0, -6.5, 7.5)), 1200.0, 7.5),
    ("Studio_Rim_Light", Vector((-6.0, 9.5, 10.5)), 1500.0, 5.5),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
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


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int = 12000) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


# ---------------------------------------------------------------------------
# 1. SM_FF_AlchemicalCalcinator (Build_Blender_C) + Animated Agitator Rotor
# ---------------------------------------------------------------------------

def build_alchemical_calcinator(skip_icons: bool = False) -> None:
    """
    Master Alchemist's Pressurized Calcinator (Build_Blender_C / SM_Blender_01):
      Proxy Transform: loc=(0,0,0), yaw=0 -> Blender=(+mx/100, -my/100, +mz/100).
      - Input0  (+2.00, +7.00, 1.00) +Y    - Input1 (+6.00, +7.00, 1.00) +Y
      - PipeIn0 (-2.00, +7.00, 1.75) +Y    - PipeIn1 (-6.00, +7.00, 1.75) +Y
      - Output1 (-2.00, -7.00, 1.00) -Y    - PipeOut (-6.00, -7.40, 1.75) -Y
      - Power   (-8.807, +6.900, 10.945)   - Indicator (+2.165, 0.0, 11.550)
      - 9 Foot sockets (foot_01..foot_09); central glass vat clear for CalcinatorAgitator
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, mahog, patina, cyan, violet, ember, glass, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_Mahogany"],
        m["M_FF_PatinaCopper"],
        m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AstralVioletGlow"],
        m["M_FF_EmberGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Crucible Hearth Plinth (Y strictly inside [-6.45, +6.45] leaving all Y=+/-7.0..7.4 ports clear!)
    parts.append(_p("AC_PlinthLow", mp.bm_frustum(0.0, 0.72, 8.55, 6.42, 8.35, 6.22), basalt, col, 0.025))
    parts.append(_p("AC_DeckMid", mp.bm_box((0.0, 0.0, 1.15), (16.40, 12.15, 0.86)), stone, col, 0.02))
    parts.append(_p("AC_Coping", mp.bm_box((0.0, 0.0, 1.66), (16.95, 12.50, 0.24)), basalt, col, 0.015))
    mp.add_riveted_iron_strap(parts, "AC_SouthStrap", (0.0, -6.12, 1.15), (12.60, 0.14, 0.24), iron, col, rivet_count=6, rivet_axis="X", rivet_face="-Y")

    foot_coords = [
        (0.0, -7.60, 0.80), (4.0, -7.60, 0.80), (8.35, -5.20, 0.80),
        (8.35, 0.0, 0.80), (8.35, 5.20, 0.80), (4.0, 7.60, 0.80),
        (0.0, 7.60, 0.80), (-8.34, 5.20, 0.80), (-8.34, -5.20, 0.80),
    ]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"AC_FootPad_{idx:02d}", mp.bm_box((fx, fy, 0.42), (0.86, 0.86, 0.84)), basalt, col, 0.015))
        parts.append(_p(f"AC_FootTie_{idx:02d}", mp.bm_beam((fx, fy, 0.82), (fx * 0.72, fy * 0.72, 1.15), 0.28, 0.28), iron, col, 0.01))

    # 2. All 6 Verified Logistics Bays & Pressure Manifolds
    t5_mach._add_belt_port_bay(parts, "AC_BeltIn0", (2.00, 7.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    t5_mach._add_belt_port_bay(parts, "AC_BeltIn1", (6.00, 7.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    t5_mach._add_belt_port_bay(parts, "AC_BeltOut1", (-2.00, -7.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)
    t5_mach._add_pipe_port_collar(parts, "AC_PipeIn0", (-2.00, 7.00, 1.75), +1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=False)
    t5_mach._add_pipe_port_collar(parts, "AC_PipeIn1", (-6.00, 7.00, 1.75), +1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=False)
    t5_mach._add_pipe_port_collar(parts, "AC_PipeOut", (-6.00, -7.40, 1.75), -1.0, copper, brass, iron, void, col, neck_len=0.92, is_output=True)

    p0_pts = mp.sample_cubic_bezier((-2.00, 6.25, 1.75), (-2.00, 5.20, 2.20), (-3.80, 4.40, 3.60), (-4.90, 3.10, 4.10), steps=4)
    parts.append(_p("AC_ManifoldIn0", mp.bm_curved_pipe(p0_pts, 0.34, segs=8, collar_indices=[0, 4]), copper, col, 0.0))
    p1_pts = mp.sample_cubic_bezier((-6.00, 6.25, 1.75), (-6.00, 5.30, 1.85), (-5.60, 4.30, 2.50), (-5.40, 3.10, 2.90), steps=4)
    parts.append(_p("AC_ManifoldIn1", mp.bm_curved_pipe(p1_pts, 0.34, segs=8, collar_indices=[0, 4]), copper, col, 0.0))
    pout_pts = mp.sample_cubic_bezier((-5.40, -3.10, 2.80), (-5.80, -4.60, 2.20), (-6.00, -5.80, 1.75), (-6.00, -6.55, 1.75), steps=4)
    parts.append(_p("AC_ManifoldOut", mp.bm_curved_pipe(pout_pts, 0.36, segs=8, collar_indices=[0, 4]), copper, col, 0.0))
    mp.add_handwheel_valve(parts, "AC_ValveIn", (-6.65, 5.50, 1.75), "-X", 0.32, brass, iron, col)
    mp.add_handwheel_valve(parts, "AC_ValveOut", (-6.65, -5.85, 1.75), "-X", 0.32, brass, iron, col)

    # 3. Central Crucible Vessel + Gothic Furnace Alcoves + Exposed Planetary Crown Gear (Z=1.78..12.8m)
    parts.append(_p("AC_VatHearthBase", mp.bm_cylinder((0.0, 0.0, 2.40), 3.72, 1.28, 16, "Z", radius2=3.48), stone, col, 0.015))
    parts.append(_p("AC_VatRingBot", mp.bm_tube_ring((0.0, 0.0, 3.16), 3.65, 3.05, 0.36, 16, "Z"), iron, col, 0.0))
    parts.append(_p("AC_VatRingMid", mp.bm_tube_ring((0.0, 0.0, 5.40), 3.48, 3.20, 0.22, 16, "Z"), brass, col, 0.0))
    parts.append(_p("AC_VatRingTop", mp.bm_tube_ring((0.0, 0.0, 7.65), 3.65, 3.05, 0.36, 16, "Z"), iron, col, 0.0))
    parts.append(_p("AC_VatGlassWall", mp.bm_open_cylinder((0.0, 0.0, 5.40), 3.22, 4.30, 18, "Z"), glass, col, 0.0, recalc_normals=False))

    rib_bm = bmesh.new()
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        rx, ry = 3.46 * math.cos(ang), 3.46 * math.sin(ang)
        mp._append_bm(rib_bm, mp.bm_beam((rx, ry, 3.10), (rx, ry, 7.70), 0.26, 0.26))
        mp._append_bm(rib_bm, mp.bm_beam((rx, ry, 7.50), (rx * 0.72, ry * 0.72, 9.65), 0.22, 0.20))
    bmesh.ops.recalc_face_normals(rib_bm, faces=rib_bm.faces)
    parts.append(_p("AC_CageRibs", rib_bm, iron, col, 0.0))

    # Recessed arched hearth ember boxes with strictly proud grate bars (>=4cm clear)
    for deg, fa in ((0.0, "+X"), (90.0, "+Y"), (180.0, "-X"), (270.0, "-Y")):
        ang = math.radians(deg)
        gx, gy = 3.58 * math.cos(ang), 3.58 * math.sin(ang)
        parts.append(_p(f"AC_HearthArch_{deg:.0f}", mp.bm_arched_alcove_frame((gx * 1.03, gy * 1.03, 2.38), 1.25, 0.92, 0.26, 0.18, fa, 4), basalt, col, 0.0))
        parts.append(_p(f"AC_EmberDoor_{deg:.0f}", mp.bm_box((gx * 0.96, gy * 0.96, 2.34), (0.14, 1.15, 0.76), (0.0, 0.0, deg)), void, col, 0.0, smooth=False))
        parts.append(_p(f"AC_EmberCore_{deg:.0f}", mp.bm_box((gx * 0.99, gy * 0.99, 2.34), (0.08, 0.98, 0.58), (0.0, 0.0, deg)), ember, col, 0.0, smooth=False))
        parts.append(_p(f"AC_EmberBar_{deg:.0f}", mp.bm_box((gx * 1.05, gy * 1.05, 2.34), (0.06, 1.10, 0.10), (0.0, 0.0, deg)), iron, col, 0.0, smooth=False))

    parts.append(_p("AC_VatDomeLow", mp.bm_cylinder((0.0, 0.0, 8.75), 3.48, 1.85, 14, "Z", radius2=2.25), mithril, col, 0.0))
    parts.append(_p("AC_VatDomeGear", mp.bm_spur_gear((0.0, 0.0, 9.75), 2.55, 2.15, 1.45, 0.28, 12, "Z"), brass, col, 0.0))
    parts.append(_p("AC_VatDomeCap", mp.bm_cylinder((0.0, 0.0, 10.35), 2.15, 1.15, 14, "Z", radius2=0.88), patina, col, 0.0))
    parts.append(_p("AC_VatSpire", mp.bm_cylinder((0.0, 0.0, 11.45), 0.42, 1.25, 10, "Z", radius2=0.14), gold, col, 0.0))
    parts.append(_p("AC_VatCrownOrb", mp.bm_octa_crystal((0.0, 0.0, 12.25), 0.44, 0.88), violet, col, 0.0, smooth=False))

    # 4. Twin -X Pressurized Copper Retorts with Recessed Clear-Glass Sight Bays (NO neon tape bands!) & Swan-Neck Vapor Pipes
    for tag, ry, r_glow in (("S", -2.95, violet), ("N", 2.95, cyan)):
        parts.append(_p(f"AC_DrumFoot_{tag}", mp.bm_cylinder((-5.40, ry, 2.05), 1.98, 0.56, 12, "Z"), basalt, col, 0.0))
        parts.append(_p(f"AC_DrumBody_{tag}", mp.bm_cylinder((-5.40, ry, 4.95), 1.80, 5.25, 12, "Z", radius2=1.68), copper, col, 0.0))
        parts.append(_p(f"AC_DrumBeltA_{tag}", mp.bm_tube_ring((-5.40, ry, 3.35), 1.88, 1.72, 0.20, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"AC_DrumBeltB_{tag}", mp.bm_tube_ring((-5.40, ry, 6.75), 1.82, 1.66, 0.20, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"AC_DrumDome_{tag}", mp.bm_cylinder((-5.40, ry, 8.15), 1.68, 1.15, 12, "Z", radius2=0.62), brass, col, 0.0))
        # Arched bolted bronze sight-window housing on outer -X flank with recessed glowing crystal & protective brass bars (zero full-drum glass wrap!)
        parts.append(_p(f"AC_DrumSightArch_{tag}", mp.bm_arched_alcove_frame((-7.12, ry, 5.10), 1.05, 1.85, 0.36, 0.22, "-X", 4), brass, col, 0.0))
        parts.append(_p(f"AC_DrumSightBack_{tag}", mp.bm_box((-7.04, ry, 5.05), (0.14, 0.92, 1.55)), void, col, 0.0, smooth=False))
        parts.append(_p(f"AC_DrumSightGlow_{tag}", mp.bm_cylinder((-7.12, ry, 5.05), 0.22, 1.32, 8, "Z"), r_glow, col, 0.0, smooth=False))
        for b_off in (-0.18, 0.18):
            parts.append(_p(f"AC_DrumSightBar_{tag}_{b_off:+.2f}", mp.bm_box((-7.26, ry + b_off, 5.05), (0.06, 0.06, 1.48)), brass, col, 0.0))
        # Graceful curved swan-neck copper vapor pipe arching from drum crown to central crucible dome
        vap_pts = mp.sample_cubic_bezier((-5.40, ry, 8.65), (-5.40, ry, 10.30), (-2.60, ry * 0.45, 10.40), (-1.95, ry * 0.36, 9.20), steps=4)
        parts.append(_p(f"AC_DrumVaporPipe_{tag}", mp.bm_curved_pipe(vap_pts, 0.30, segs=8, collar_indices=[0, 4]), copper, col, 0.0))
        mp.add_pressure_gauge(parts, f"AC_DrumGauge_{tag}", (-7.24, ry, 3.95), "-X", 0.30, brass, gold, iron, col)

    # 5. Twin +X Crucible Exhaust Flues & Sloped Feed Bunkers
    for tag, sy in (("S", -3.25), ("N", 3.25)):
        parts.append(_p(f"AC_StackBase_{tag}", mp.bm_frustum(1.75, 4.25, 1.78, 1.78, 1.40, 1.40, cx=5.40, cy=sy), stone, col, 0.02))
        parts.append(_p(f"AC_StackPipe_{tag}", mp.bm_cylinder((5.40, sy, 8.25), 1.06, 8.05, 10, "Z", radius2=0.84), iron, col, 0.0))
        parts.append(_p(f"AC_StackCollarB_{tag}", mp.bm_tube_ring((5.40, sy, 9.80), 1.18, 0.80, 0.28, 10, "Z"), brass, col, 0.0))
        parts.append(_p(f"AC_StackCrown_{tag}", mp.bm_cylinder((5.40, sy, 12.60), 1.20, 0.68, 10, "Z", radius2=0.92), copper, col, 0.0))
        mp.add_pipe_port_void_disc(parts, f"AC_StackVoid_{tag}", (5.40, sy, 12.90), 0.82, "Z", col, thickness=0.08, segments=10, mat_void=void)
        parts.append(_p(f"AC_FlueBridge_{tag}", mp.bm_beam((5.40, sy, 9.80), (2.05, sy * 0.42, 9.65), 0.42, 0.42), iron, col, 0.01))

    parts.append(_p("AC_FeedChute0", mp.bm_beam((2.00, 6.20, 1.55), (1.10, 3.10, 2.65), 0.85, 0.65), iron, col, 0.015))
    parts.append(_p("AC_FeedChute1", mp.bm_beam((6.00, 6.20, 1.55), (5.40, 3.40, 2.95), 0.85, 0.65), iron, col, 0.015))
    parts.append(_p("AC_OutChute", mp.bm_beam((-2.00, -6.20, 1.45), (-1.10, -3.10, 2.35), 0.85, 0.55), iron, col, 0.015))

    # 6. Bracketed Iron-and-Mahogany Catwalk Gallery (Z=7.80m), Ladder & Verified Power (-8.807,+6.9,10.945) & Indicator (+2.165,0,11.55)
    parts.append(_p("AC_CatwalkPlanks", mp.bm_box((0.0, 0.0, 7.82), (13.30, 8.00, 0.18)), mahog, col, 0.015))
    cat_trim = bmesh.new()
    for sx in (-6.65, 6.65):
        mp._append_bm(cat_trim, mp.bm_box((sx, 0.0, 7.78), (0.28, 8.28, 0.32)))
    for sy in (-4.05, 4.05):
        mp._append_bm(cat_trim, mp.bm_box((0.0, sy, 7.78), (13.56, 0.28, 0.32)))
    for bx in (-5.4, 5.4):
        for sy in (-1.0, 1.0):
            mp._append_bm(cat_trim, mp.bm_beam((bx, sy * 3.15, 5.80), (bx, sy * 3.95, 7.66), 0.22, 0.20))
    for bx in (-6.55, 6.55):
        for sy in (-1.0, 1.0):
            mp._append_bm(cat_trim, mp.bm_beam((bx, sy * 3.95, 4.40), (bx, sy * 3.95, 7.66), 0.22, 0.22))
    bmesh.ops.recalc_face_normals(cat_trim, faces=cat_trim.faces)
    parts.append(_p("AC_CatwalkGirderTrim", cat_trim, iron, col, 0.0))

    ac_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    # South upper rail split around 1.20m clear upper ladder boarding gate centered at X=+2.65
    mp.add_catwalk_railing(parts, "AC_RailSW", [(-6.50, -3.95, 7.92), (1.98, -3.95, 7.92)], iron, col, height=0.92, closed=False, ucx_out=ac_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalCalcinator")
    mp.add_catwalk_railing(parts, "AC_RailSE", [(3.32, -3.95, 7.92), (6.50, -3.95, 7.92)], iron, col, height=0.92, closed=False, ucx_out=ac_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalCalcinator")
    mp.add_catwalk_railing(parts, "AC_RailN", [(-6.50, 3.95, 7.92), (6.50, 3.95, 7.92)], iron, col, height=0.92, closed=False, ucx_out=ac_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalCalcinator")
    # East upper rail split around 4.08m center catwalk boarding gate (West side open for West snapped walkway)
    mp.add_catwalk_railing(parts, "AC_RailES", [(6.50, -3.95, 7.92), (6.50, -2.04, 7.92)], iron, col, height=0.92, closed=False, ucx_out=ac_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalCalcinator")
    mp.add_catwalk_railing(parts, "AC_RailEN", [(6.50, +2.04, 7.92), (6.50, +3.95, 7.92)], iron, col, height=0.92, closed=False, ucx_out=ac_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalCalcinator")

    # 6B. Grounded Two-Stage -Y Service Ladders: Stage 1 (Ground Z=0 -> Plinth Z=1.78 @ X=+2.00) + Stage 2 (Plinth Z=1.78 -> Upper Catwalk Z=7.91 @ X=+2.65)
    lad_iron = bmesh.new()
    lad_brass = bmesh.new()
    # Stage 1: Lower plinth ladder (X=+2.00, Y=-6.48, Z=0.00..1.78, clear of foot_01, foot_02, ports, and +/-X walkways)
    for sx_l in (1.68, 2.32):
        mp._append_bm(lad_iron, mp.bm_box((sx_l, -6.48, 1.09), (0.08, 0.08, 2.18)))
        for zb, y_wall in ((0.45, -6.28), (1.15, -6.05), (1.66, -6.22)):
            mp._append_bm(lad_iron, mp.bm_beam((sx_l, -6.48, zb), (sx_l, y_wall, zb), 0.07, 0.07))
        # Low curved top grab-handles returning into coping
        mp._append_bm(lad_iron, mp.bm_beam((sx_l, -6.48, 2.18), (sx_l, -6.22, 2.18), 0.07, 0.07))
        mp._append_bm(lad_iron, mp.bm_beam((sx_l, -6.22, 2.18), (sx_l, -6.22, 1.78), 0.07, 0.07))
    n_low_rungs = 5
    for i_r in range(n_low_rungs):
        rz = 0.28 + i_r * ((1.60 - 0.28) / (n_low_rungs - 1))
        mp._append_bm(lad_brass, mp.bm_box((2.00, -6.48, rz), (0.64, 0.055, 0.055)))
    mp._append_bm(lad_brass, mp.bm_box((2.00, -6.40, 1.73), (1.22, 0.06, 0.10)))
    parts.append(_p("AC_LowLadApron", mp.bm_box((2.00, -6.33, 1.66), (1.20, 0.18, 0.24)), basalt, col, 0.0))

    # Stage 2: Grounded upper service ladder tower (X=+2.65, Y=-4.32, Z=1.78..7.91, bolted onto AC_Coping)
    for sx_u in (2.33, 2.97):
        mp._append_bm(lad_iron, mp.bm_box((sx_u, -4.32, 5.31), (0.08, 0.08, 7.06)))
        # Grounded heavy vertical iron stanchion column behind stile + bolted base shoe
        mp._append_bm(lad_iron, mp.bm_box((sx_u, -4.06, 4.78), (0.14, 0.14, 6.00)))
        mp._append_bm(lad_iron, mp.bm_box((sx_u, -4.16, 1.84), (0.28, 0.44, 0.14)))
        for zb in (2.25, 3.60, 4.95, 6.30, 7.70):
            mp._append_bm(lad_iron, mp.bm_beam((sx_u, -4.32, zb), (sx_u, -4.04, zb), 0.07, 0.07))
        mp._append_bm(lad_iron, mp.bm_beam((sx_u, -4.06, 6.90), (sx_u, -4.24, 7.64), 0.11, 0.11))
    # X-bracing between the two vertical stanchion columns
    for z0, z1 in ((2.05, 4.75), (4.75, 7.55)):
        mp._append_bm(lad_iron, mp.bm_beam((2.33, -4.06, z0), (2.97, -4.06, z1), 0.07, 0.07))
        mp._append_bm(lad_iron, mp.bm_beam((2.97, -4.06, z0), (2.33, -4.06, z1), 0.07, 0.07))
    # Return top & mid grab-rails framing the 1.20m upper gate
    mp._append_bm(lad_iron, mp.bm_beam((2.33, -4.32, 8.84), (1.98, -3.95, 8.84), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((2.97, -4.32, 8.84), (3.32, -3.95, 8.84), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((2.33, -4.32, 8.38), (1.98, -3.95, 8.38), 0.06, 0.06))
    mp._append_bm(lad_iron, mp.bm_beam((2.97, -4.32, 8.38), (3.32, -3.95, 8.38), 0.06, 0.06))
    n_up_rungs = 17
    for i_r in range(n_up_rungs):
        rz = 2.08 + i_r * ((7.72 - 2.08) / (n_up_rungs - 1))
        mp._append_bm(lad_brass, mp.bm_box((2.65, -4.32, rz), (0.64, 0.055, 0.055)))
    mp._append_bm(lad_brass, mp.bm_box((2.65, -4.24, 7.86), (1.26, 0.06, 0.10)))
    for gx_f in (1.98, 3.32):
        mp._append_bm(lad_brass, mp.bm_box((gx_f, -3.95, 8.86), (0.13, 0.13, 0.14)))
        mp._append_bm(lad_brass, mp.bm_cylinder((gx_f, -3.95, 8.98), 0.07, 0.10, 6, "Z", radius2=0.035))
    bmesh.ops.recalc_face_normals(lad_iron, faces=lad_iron.faces)
    bmesh.ops.recalc_face_normals(lad_brass, faces=lad_brass.faces)
    parts.append(_p("AC_LaddersIron", lad_iron, iron, col, bevel=0.0, smooth=False))
    parts.append(_p("AC_LaddersBrass", lad_brass, brass, col, bevel=0.0, smooth=False))
    parts.append(_p("AC_UpLadLanding", mp.bm_box((2.65, -4.11, 7.77), (1.24, 0.30, 0.28)), mahog, col, 0.0))

    parts.append(_p("AC_PowerPier", mp.bm_frustum(1.65, 5.80, 0.65, 0.65, 0.45, 0.45, cx=-7.80, cy=5.40), stone, col, 0.015))
    parts.append(_p("AC_PowerCant", mp.bm_beam((-7.80, 5.40, 5.80), (-8.807, 6.900, 7.60), 0.34, 0.34), iron, col, 0.01))
    t5_mach._add_power_truss(parts, "AC_Power", (-8.807, 6.900, 10.945), 7.45, (-5.40, 3.25, 8.40), iron, copper, brass, col)

    parts.append(_p("AC_IndArm", mp.bm_beam((2.165, 0.0, 11.46), (0.80, 0.0, 10.40), 0.22, 0.22), iron, col, 0.01))
    parts.append(_p("AC_IndBrace", mp.bm_beam((2.165, 0.0, 11.46), (2.20, 0.0, 7.95), 0.16, 0.16), iron, col, 0.01))
    parts.append(_p("AC_IndPad", mp.bm_cylinder((2.165, 0.0, 11.48), 0.26, 0.14, 10, "Z"), gold, col, 0.0))

    sockets = [(f"foot_{idx:02d}", coord) for idx, coord in enumerate(foot_coords, start=1)]
    # Octagonal tapered upper crucible dome UCX keeping wide 1.46m landing plaza & 1.80m East corridor clear
    ac_ucx_bmeshes.append(("UCX_SM_FF_AlchemicalCalcinator_CoreTop", mp.bm_cylinder((0.0, 0.0, 10.30), 3.30, 4.78, 8, "Z", radius2=2.10)))
    ucx_boxes = [
        ("UCX_SM_FF_AlchemicalCalcinator_01", (0.0, 0.0, 0.89), (16.95, 12.50, 1.78)),
        ("UCX_SM_FF_AlchemicalCalcinator_UpperDeck", (0.0, 0.0, 7.77), (13.56, 8.28, 0.28)),
        ("UCX_SM_FF_AlchemicalCalcinator_CoreLow", (0.0, 0.0, 4.70), (7.20, 7.20, 5.84)),
        ("UCX_SM_FF_AlchemicalCalcinator_DrumS", (-5.40, -2.95, 5.25), (3.60, 3.60, 6.94)),
        ("UCX_SM_FF_AlchemicalCalcinator_DrumN", (-5.40, +2.95, 5.25), (3.60, 3.60, 6.94)),
        ("UCX_SM_FF_AlchemicalCalcinator_StackS", (+5.40, -3.25, 7.34), (2.20, 2.20, 11.12)),
        ("UCX_SM_FF_AlchemicalCalcinator_StackN", (+5.40, +3.25, 7.34), (2.20, 2.20, 11.12)),
        ("UCX_SM_FF_AlchemicalCalcinator_LowLadWall", (2.00, -6.33, 0.89), (1.20, 0.18, 1.78)),
        ("UCX_SM_FF_AlchemicalCalcinator_UpLadWall", (2.65, -4.11, 4.845), (1.20, 0.30, 6.13)),
    ]
    _check_budget("SM_FF_AlchemicalCalcinator", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AlchemicalCalcinator",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ac_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((25.5, -26.5, 19.5)),
        target=Vector((0.0, 0.0, 5.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_AlchemicalCalcinator.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AlchemicalCalcinator.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_AlchemicalCalcinator_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_AlchemicalCalcinator_512.png"),
        cam_lens=44.0,
        texels_per_meter=0.30,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_AlchemicalCalcinator.png",
    )


def build_alchemical_calcinator_agitator() -> None:
    """Rotary Sun-Gold & Mithril Hydrofoil Agitator Assembly spinning inside the Calcinator vat (origin=(0,0,0))."""
    col, m = _setup_scene()
    gold, mithril, brass, cyan = (
        m["M_FF_SunGold"],
        m["M_FF_MithrilSteel"],
        m["M_FF_Brass"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = [
        _p("Agit_Shaft", mp.bm_cylinder((0.0, 0.0, 5.45), 0.24, 5.40, 12, "Z"), mithril, col, 0.0),
        _p("Agit_CenterCollar", mp.bm_tube_ring((0.0, 0.0, 5.35), 0.85, 0.30, 0.34, 14, "Z"), brass, col, 0.0),
        _p("Agit_CrystalCore", mp.bm_octa_crystal((0.0, 0.0, 5.35), 0.72, 1.55), cyan, col, 0.0, smooth=False),
        _p("Agit_GearLower", mp.bm_spur_gear((0.0, 0.0, 3.85), 1.12, 0.86, 0.24, 0.18, 12, "Z"), gold, col, 0.0),
        _p("Agit_GearUpper", mp.bm_spur_gear((0.0, 0.0, 6.85), 1.12, 0.86, 0.24, 0.18, 12, "Z"), brass, col, 0.0),
    ]
    for k in range(4):
        deg = k * 90.0
        ang = math.radians(deg)
        for rz, r_tip, tilt in ((4.25, 2.45, 22.0), (6.45, 2.15, -22.0)):
            px, py = (r_tip * 0.54) * math.cos(ang), (r_tip * 0.54) * math.sin(ang)
            parts.append(_p(f"Agit_Paddle_{k}_{rz:.1f}", mp.bm_box((px, py, rz), (r_tip * 0.88, 0.12, 0.52), (tilt, 0.0, deg)), gold, col, 0.01))
            parts.append(_p(f"Agit_Spoke_{k}_{rz:.1f}", mp.bm_beam((0.24 * math.cos(ang), 0.24 * math.sin(ang), rz), (r_tip * 0.90 * math.cos(ang), r_tip * 0.90 * math.sin(ang), rz), 0.14, 0.14), mithril, col, 0.008))
            parts.append(_p(f"Agit_OrbTip_{k}_{rz:.1f}", mp.bm_octa_crystal((r_tip * 0.96 * math.cos(ang), r_tip * 0.96 * math.sin(ang), rz), 0.19, 0.38), cyan, col, 0.0, smooth=False))

    _check_budget("SM_FF_AlchemicalCalcinator_Agitator", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AlchemicalCalcinator_Agitator",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mithril,
        cam_loc=Vector((7.5, -7.8, 7.2)),
        target=Vector((0.0, 0.0, 5.4)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_AlchemicalCalcinator_Agitator.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AlchemicalCalcinator_Agitator.fbx",
        cam_lens=46.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_AlchemicalCalcinator_Agitator.png",
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_LevitationBelt_Mk5 (Build_ConveyorBeltMk5_C, 4 LODs, 1 Material Slot)
# ---------------------------------------------------------------------------

def _build_levitation_belt_preview_material() -> bpy.types.Material:
    name = "MI_FF_LevitationBelt_Mk5"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    bc_path = BELT_TEX_DIR / "T_FF_LevitationBeltMk5_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_LevitationBeltMk5_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_LevitationBeltMk5_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing Mk.5 Levitation Belt texture: {p}")

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 260)
    tex_bc.image = toolkit._load_image(bc_path, "sRGB")
    nt.links.new(tc.outputs["UV"], tex_bc.inputs["Vector"])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_mreo = nt.nodes.new("ShaderNodeTexImage")
    tex_mreo.location = (-560, -20)
    tex_mreo.image = toolkit._load_image(mreo_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_mreo.inputs["Vector"])

    sep_m = nt.nodes.new("ShaderNodeSeparateColor")
    sep_m.location = (-280, -20)
    nt.links.new(tex_mreo.outputs["Color"], sep_m.inputs["Color"])
    nt.links.new(sep_m.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_m.outputs["Green"], bsdf.inputs["Roughness"])

    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.location = (-60, 120)
    em_mul.inputs[1].default_value = 3.2
    nt.links.new(sep_m.outputs["Blue"], em_mul.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (0.35, 0.90, 1.0, 1.0)
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.location = (-560, -320)
    tex_n.image = toolkit._load_image(n_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_n.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -320)
    nt.links.new(tex_n.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-120, -340)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])

    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (40, -320)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])

    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (60, -140)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_levitation_belt_object(
    name: str,
    belt_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    lod_level: int,
) -> bpy.types.Object:
    """Sleek aerofoil-chamfered Sky-Silver & Sun-Gold guide rails + glowing Arcane Cyan track channel."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    seg_by_lod = {0: 16, 1: 12, 2: 8, 3: 4}
    n_seg = seg_by_lod[lod_level]
    x_slices = [2.0 * i / float(n_seg) for i in range(n_seg + 1)]

    # 1. Sleek Swept Aerofoil Guide Rails (angled Arcane Cyan emitter lip U=0.31..0.34, zero chunky box cleats!)
    for side in (-1.0, 1.0):
        if lod_level == 0:
            pts = [
                (side * 0.715, -0.140, 0.02),
                (side * 0.715, +0.065, 0.14),
                (side * 0.742, +0.128, 0.326),  # glowing cyan emitter bevel facing track
                (side * 0.785, +0.155, 0.355),  # sleek sun-gold crown ridge
                (side * 0.858, +0.145, 0.305),
                (side * 0.895, +0.075, 0.22),   # sky-silver outer chamfered flank
                (side * 0.895, -0.115, 0.11),
                (side * 0.835, -0.178, 0.04),   # tapered basalt under-keel
                (side * 0.745, -0.178, 0.02),
            ]
        else:
            pts = [
                (side * 0.715, -0.175, 0.02),
                (side * 0.715, +0.125, 0.326),
                (side * 0.785, +0.155, 0.355),
                (side * 0.895, +0.075, 0.22),
                (side * 0.895, -0.175, 0.06),
            ]
        if side < 0:
            pts = list(reversed(pts))
        t4_belt._add_extruded_strip(bm, uv_layer, pts, x_slices, v_scale=0.5, v_sign=1.0)

    # 2. Scrolling Astral-Sapphire Levitation Channel (U in [0.504, 0.996], dV = -0.5/m)
    if lod_level == 0:
        deck_pts = [
            (-0.715, -0.130, 0.504),
            (-0.715, -0.022, 0.515),
            (-0.675, -0.002, 0.525),
            (+0.675, -0.002, 0.975),
            (+0.715, -0.022, 0.985),
            (+0.715, -0.130, 0.996),
        ]
    else:
        deck_pts = [
            (-0.715, -0.135, 0.504),
            (-0.715, -0.002, 0.504),
            (+0.715, -0.002, 0.996),
            (+0.715, -0.135, 0.996),
        ]
    t4_belt._add_extruded_strip(bm, uv_layer, deck_pts, x_slices, v_scale=0.5, v_sign=-1.0)

    # 3. Low-Profile Flank Levitation Anchor Brackets & Underside Keel Struts (LOD0-1, zero clunky top cubes!)
    if lod_level <= 1:
        hw_bevel = 0.004 if lod_level == 0 else 0.0
        for bx in (0.333, 1.000, 1.667):
            t4_belt._add_hw_box(bm, uv_layer, (bx, 0.0, -0.155), (0.085, 1.44, 0.044), 0.385, 0.492, bevel=hw_bevel)
            for side in (-1.0, 1.0):
                t4_belt._add_hw_box(bm, uv_layer, (bx, side * 0.896, -0.025), (0.115, 0.024, 0.220), 0.385, 0.492, bevel=hw_bevel)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= math.radians(38.0):
            e.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(belt_mat)

    obj = bpy.data.objects.new(name, mesh)
    toolkit._link_exclusively(obj, export_col)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    mp.apply_weighted_normals(obj)

    mesh.uv_layers.new(name="Lightmap")
    mesh.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.uv_layers.active_index = 0
    return obj


def build_levitation_belt_mk5() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    belt_mat = _build_levitation_belt_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_LevitationBelt_Mk5", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_level in range(4):
        lo = _build_levitation_belt_object(f"SM_FF_LevitationBelt_Mk5_LOD{lod_level}", belt_mat, export_col, lod_level)
        lo.parent = lod_root
        if lod_level > 0:
            lo.hide_render = True
        lod_objs.append(lo)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_LevitationBelt_Mk5: lod_tris={lod_tris}")

    target = Vector((1.0, 0.0, 0.0))
    cam_loc = Vector((3.3, -2.55, 2.15))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)
    for lname, loc, energy in BELT_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            toolkit._point_at(lobj, target)

    blend_out = BLEND_LOG_DIR / "SM_FF_LevitationBelt_Mk5.blend"
    fbx_out = EXPORT_DIR / "SM_FF_LevitationBelt_Mk5.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_LevitationBelt_Mk5_256.png", ICON_DIR / "T_Icon_LevitationBelt_Mk5_512.png")
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_LevitationBelt_Mk5.png", cam_loc, target, cam_lens=48.0)


# ---------------------------------------------------------------------------
# 3. Mk.5 Levitation Stream Lift Kit (Build_ConveyorLiftMk5_C)
# ---------------------------------------------------------------------------

def _ll_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, brass, cyan, violet = (
        mats["M_FF_DarkBasalt"], mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"],
        mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"], mats["MI_FF_AstralVioletGlow"],
    )
    parts = [
        _p("LLB_Plinth", mp.bm_frustum(-0.62, -0.06, 1.08, 1.08, 1.03, 1.03), basalt, col, 0.02),
        _p("LLB_Sill", mp.bm_box((0.0, 0.0, -0.01), (2.22, 2.22, 0.14)), mithril, col, 0.015),
        _p("LLB_Back", mp.bm_box((-0.91, 0.0, 1.15), (0.26, 1.84, 2.18)), mithril, col, 0.018),
        _p("LLB_MouthArch", mp.bm_arched_alcove_frame((0.92, 0.0, 0.56), 1.66, 1.18, 0.24, 0.18, "+X", 8), gold, col, 0.01),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"LLB_Post_{sy}", mp.bm_box((-0.75, sy * 0.97, 1.15), (0.62, 0.20, 2.18)), mithril, col, 0.014))
        parts.append(_p(f"LLB_Clasp_{sy}", mp.bm_box((-0.75, sy * 0.99, 1.15), (0.66, 0.22, 0.18)), gold, col, 0.008))
        parts.append(_p(f"LLB_Cheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.60), (1.46, 0.14, 1.08)), basalt, col, 0.014))
        parts.append(_p(f"LLB_Flange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.60), (0.20, 0.21, 1.08)), gold, col, 0.01))
        parts.append(_p(f"LLB_CheekArch_{sy}", mp.bm_arched_alcove_frame((0.28, sy * 1.03, 0.56), 0.86, 0.72, 0.10, 0.09, "+Y" if sy > 0 else "-Y", 6), brass, col, 0.006))
        parts.append(_p(f"LLB_RuneA_{sy}", mp.bm_box((0.28, sy * 1.055, 0.54), (0.68, 0.03, 0.24)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"LLB_RuneB_{sy}", mp.bm_octa_crystal((-0.75, sy * 1.09, 1.15), 0.08, 0.22), violet, col, 0.0, smooth=False))
    mp.add_lift_bottom_eye_slot_collar(
        parts,
        "LLB",
        col,
        mat_lintel=gold,
        mat_wall=mithril,
        mat_inner=basalt,
        mat_rim=gold,
        mat_void=mats["M_FF_PortVoid"],
    )
    parts.append(_p("LLB_Crest", mp.bm_box((0.91, 0.0, 1.715), (0.18, 1.96, 0.07)), cyan, col, 0.005))
    parts.append(_p("LLB_Drum", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.24, 1.64, 14, "Y"), brass, col, 0.0))
    parts.append(_p("LLB_Axle", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.09, 2.18, 10, "Y"), gold, col, 0.0))
    mp.add_port_void_plane(parts, "LLB_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _ll_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, brass, cyan, violet = (
        mats["M_FF_DarkBasalt"], mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"],
        mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"], mats["MI_FF_AstralVioletGlow"],
    )
    parts = [
        _p("LLT_Back", mp.bm_box((-0.91, 0.0, 0.01), (0.26, 1.84, 2.30)), mithril, col, 0.018),
        _p("LLT_Cap", mp.bm_frustum(1.32, 1.72, 1.08, 1.08, 0.82, 0.82), mithril, col, 0.02),
        _p("LLT_Roof", mp.bm_box((0.0, 0.0, 1.75), (1.66, 1.66, 0.08)), gold, col, 0.01),
        _p("LLT_Finial", mp.bm_octa_crystal((0.0, 0.0, 2.02), 0.26, 0.48), cyan, col, 0.0, smooth=False),
        _p("LLT_Cornice", mp.bm_box((0.0, 0.0, 1.24), (2.22, 2.22, 0.18)), gold, col, 0.012),
        _p("LLT_MouthArch", mp.bm_arched_alcove_frame((0.92, 0.0, 0.56), 1.66, 1.18, 0.24, 0.18, "+X", 8), gold, col, 0.01),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"LLT_Post_{sy}", mp.bm_box((-0.75, sy * 0.97, 0.01), (0.62, 0.20, 2.30)), mithril, col, 0.014))
        parts.append(_p(f"LLT_Clasp_{sy}", mp.bm_box((-0.75, sy * 0.99, 0.62), (0.66, 0.22, 0.18)), gold, col, 0.008))
        parts.append(_p(f"LLT_Cheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.59), (1.46, 0.14, 1.14)), basalt, col, 0.014))
        parts.append(_p(f"LLT_Flange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.59), (0.20, 0.21, 1.14)), gold, col, 0.01))
        parts.append(_p(f"LLT_CheekArch_{sy}", mp.bm_arched_alcove_frame((0.28, sy * 1.03, 0.56), 0.86, 0.72, 0.10, 0.09, "+Y" if sy > 0 else "-Y", 6), brass, col, 0.006))
        parts.append(_p(f"LLT_RuneA_{sy}", mp.bm_box((0.28, sy * 1.055, 0.54), (0.68, 0.03, 0.24)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"LLT_RuneB_{sy}", mp.bm_octa_crystal((-0.75, sy * 1.09, 0.62), 0.08, 0.22), violet, col, 0.0, smooth=False))
    mp.add_lift_top_eye_slot_collar(
        parts,
        "LLT",
        col,
        mat_sill=basalt,
        mat_wall=mithril,
        mat_inner=basalt,
        mat_rim=gold,
        mat_floor=basalt,
        mat_void=mats["M_FF_PortVoid"],
    )
    parts.append(_p("LLT_Drum", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.16, 1.66, 14, "Y"), brass, col, 0.0))
    parts.append(_p("LLT_Axle", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.08, 2.18, 10, "Y"), gold, col, 0.0))
    mp.add_port_void_plane(parts, "LLT_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _ll_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, basalt, gold, cyan, violet = (
        mats["M_FF_MithrilSteel"], mats["M_FF_DarkBasalt"], mats["M_FF_SunGold"],
        mats["MI_FF_ArcaneCyanGlow"], mats["MI_FF_AstralVioletGlow"],
    )
    parts = [
        _p("LLM_Back", mp.bm_box((-0.85, 0.0, height * 0.5), (0.20, 1.64, height)), basalt, col, 0.014),
        _p("LLM_Flange", mp.bm_box((-0.70, 0.0, 0.09), (0.58, 1.78, 0.12)), gold, col, 0.01),
        _p("LLM_CenterRune", mp.bm_box((-0.73, 0.0, height * 0.5), (0.04, 0.12, height * 0.88)), violet, col, 0.0, smooth=False),
        _p("LLM_CenterFrame", mp.bm_box((-0.72, 0.0, height * 0.5), (0.06, 0.22, height * 0.90)), mithril, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"LLM_Post_{sy}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.28, 0.22, height)), mithril, col, 0.014))
        parts.append(_p(f"LLM_PostRib_{sy}", mp.bm_box((-0.59, sy * 0.88, height * 0.5), (0.14, 0.06, height * 0.92)), gold, col, 0.006))
        parts.append(_p(f"LLM_RuneStrip_{sy}", mp.bm_box((-0.44, sy * 0.76, height * 0.5), (0.04, 0.08, height * 0.90)), cyan, col, 0.0, smooth=False))
    n_bays = 2 if height > 1.5 else 1
    for b in range(n_bays):
        zb = b * (height / float(n_bays))
        zt = (b + 1) * (height / float(n_bays))
        parts.append(_p(f"LLM_DiagA_{b}", mp.bm_beam((-0.66, -0.68, zb + 0.08), (-0.66, 0.68, zt - 0.08), 0.10, 0.10), gold, col, 0.006))
        parts.append(_p(f"LLM_DiagB_{b}", mp.bm_beam((-0.66, 0.68, zb + 0.08), (-0.66, -0.68, zt - 0.08), 0.10, 0.10), gold, col, 0.006))
    return parts


def _ll_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, gold, brass, cyan = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("LLBel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), mithril, col, 0.014),
        _p("LLBel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), gold, col, 0.014),
    ]
    mp.add_lift_hollow_bellow_collar(parts, "LLBel", col, cyan, outer_y=1.02, z_bot=-0.42, z_top=1.52, bevel_width=0.008)
    for sy in (-1.0, 1.0):
        parts.append(_p(f"LLBel_Side_{sy}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), mithril, col, 0.014))
        parts.append(_p(f"LLBel_SideRib_{sy:+.0f}", mp.bm_box((0.50, sy * 1.01, 0.55), (0.24, 0.06, 0.16)), brass, col, 0.008))
    return parts


def _ll_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, gold, brass, cyan = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("LLSh_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.06, 1.20, 0.14)), mithril, col, 0.014),
        _p("LLSh_Back", mp.bm_box((-0.565, 0.0, 0.27), (0.13, 1.16, 0.82)), mats["M_FF_DarkBasalt"], col, 0.01),
        _p("LLSh_Hook", mp.bm_box((-0.645, 0.0, 0.62), (0.03, 0.34, 0.20)), gold, col, 0.008),
        _p("LLSh_FrontLip", mp.bm_box((0.60, 0.0, -0.01), (0.08, 1.24, 0.18)), gold, col, 0.008),
        _p("LLSh_RuneEdge", mp.bm_box((0.64, 0.0, -0.01), (0.025, 0.94, 0.08)), cyan, col, 0.0, smooth=False),
        _p("LLSh_Roller", mp.bm_cylinder((0.52, 0.0, 0.05), 0.055, 1.08, 10, "Y"), brass, col, 0.0),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"LLSh_Gusset_{sy}", mp.bm_beam((-0.49, sy * 0.53, 0.62), (0.50, sy * 0.53, 0.03), 0.10, 0.08), gold, col, 0.006))
        parts.append(_p(f"LLSh_Skid_{sy}", mp.bm_box((0.03, sy * 0.42, -0.25), (1.02, 0.14, 0.26)), mithril, col, 0.012))
    return parts


def build_levitation_lift_mk5() -> None:
    lift_specs = [
        ("SM_FF_LevitationLift_Bottom", _ll_bottom, [("UCX_SM_FF_LevitationLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_LevitationLift_Top", _ll_top, [("UCX_SM_FF_LevitationLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_LevitationLift_Mid", lambda m, c: _ll_mid(2.00, m, c), [("UCX_SM_FF_LevitationLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_LevitationLift_HalfMid", lambda m, c: _ll_mid(1.00, m, c), [("UCX_SM_FF_LevitationLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_LevitationLift_Bellow", _ll_bellow, [("UCX_SM_FF_LevitationLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_LevitationLift_Shelf", _ll_shelf, []),
    ]
    for mesh_name, builder, ucx_boxes in lift_specs:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = sc.ensure_shop_materials()
        parts = builder(mats, col)
        mp.finalize_and_export_hero(
            mesh_name=mesh_name,
            parts=parts,
            ucx_boxes=ucx_boxes,
            export_col=col,
            mat_ucx=mats["M_FF_WroughtIron"],
            cam_loc=Vector((4.0, -4.0, 2.5)),
            target=Vector((0.0, 0.0, 0.6)),
            lights=[(n, l, e, s) for n, l, e, s in LIFT_LIGHTS],
            blend_out=BLEND_LOG_DIR / f"{mesh_name}.blend",
            fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
            texels_per_meter=0.50,
        )

    # Composite Showcase Render for T_Icon_LevitationLift_Mk5 + QA sheet
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, 0.50, True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_ll_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_ll_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_ll_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_ll_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (3.05, 4.45):
        _place(_ll_shelf(mats, col), (0.05, 0.0, sz))

    cam_loc = Vector((8.2, -7.8, 6.4))
    target = Vector((0.0, 0.0, 3.70))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in LIFT_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    comp_blend = REPO_ROOT / "build" / "icon_scenes" / "SM_FF_LevitationLift_Mk5_Composite.blend"
    comp_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, ICON_DIR / "T_Icon_LevitationLift_Mk5_256.png", ICON_DIR / "T_Icon_LevitationLift_Mk5_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_LevitationLift_Mk5.png", cam_loc, target, cam_lens=42.0)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_MACH_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_LOG_DIR.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    skip_icons = "--skip-icons" in argv
    if "--only-calcinator" in argv:
        build_alchemical_calcinator(skip_icons=skip_icons)
        return 0
    if "--only-lift" in argv:
        build_levitation_lift_mk5()
        return 0

    build_alchemical_calcinator(skip_icons=skip_icons)
    build_alchemical_calcinator_agitator()
    build_levitation_belt_mk5()
    build_levitation_lift_mk5()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
