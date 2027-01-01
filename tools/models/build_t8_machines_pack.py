#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 8 Monumental Machines & Clockwork Owl (AAA Pass):
  1. SM_FF_ManaCoreReactor             + _Ring (Build_GeneratorNuclear_C)
  2. SM_FF_ArcaneFamiliarRookery               (Build_DroneStation_C)
  3. SM_FF_ClockworkOwlFamiliar                (BP_DroneTransport_C / SK_DroneTransport_01)
  4. SM_FF_LeyWellResonator                    (Build_FrackingSmasher_C)
  5. SM_FF_LeyWellTap                          (Build_FrackingExtractor_C)
  6. SM_FF_RunedDeepBoreMk3            + _Bit  (Build_MinerMk3_C)
  7. SM_FF_RunicResonanceMonolith      + _Ring (Build_HadronCollider_C, all 13 foot sockets!)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t8_machines_pack.py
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
import build_t5_machines_pack as t5_mach  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

BLEND_MACH_DIR = REPO_ROOT / "assets" / "blender" / "tier08" / "machines"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "qa"

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -38.0, 42.0)), 14000.0, 18.0),
    ("Studio_Fill_Light", Vector((-32.0, -24.0, 22.0)), 6200.0, 22.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 34.0)), 8200.0, 18.0),
]

OWL_LIGHTS = [
    ("Studio_Key_Light", Vector((12.0, -14.0, 12.0)), 3200.0, 6.0),
    ("Studio_Fill_Light", Vector((-12.0, -10.0, 6.0)), 1400.0, 8.0),
    ("Studio_Rim_Light", Vector((-8.0, 12.0, 10.0)), 1800.0, 6.0),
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


def _catmull_rom_closed(ctrl: list[tuple[float, float, float]], samples_per_seg: int = 4) -> list[tuple[float, float, float]]:
    """Evaluate a closed periodic Catmull-Rom spline returning a closed loop (last == first)."""
    n = len(ctrl)
    pts: list[tuple[float, float, float]] = []
    v = [Vector(p) for p in ctrl]
    for i in range(n):
        p0, p1, p2, p3 = v[(i - 1) % n], v[i], v[(i + 1) % n], v[(i + 2) % n]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            pts.append((float(p.x), float(p.y), float(p.z)))
    pts.append(pts[0])
    return pts


def _add_pipe_collar_x(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    copper: bpy.types.Material,
    brass: bpy.types.Material,
    iron: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    neck_len: float = 0.72,
    is_output: bool = True,
) -> None:
    """Flanged pipe nozzle facing +/-X with recessed M_FF_PortVoid disc (Input=Iron, Output=Brass)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    flange_mat = brass if is_output else iron
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px + d_in * (neck_len * 0.5 + 0.12), py, pz), 0.42, neck_len, 14, "X"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_Flange", mp.bm_tube_ring((px + d_in * 0.06, py, pz), 0.64, 0.40, 0.14, 14, "X"), flange_mat, col, 0.0))
    parts.append(_p(f"{prefix}_Clamp", mp.bm_tube_ring((px + d_in * 0.22, py, pz), 0.56, 0.42, 0.10, 14, "X"), flange_mat, col, 0.0))
    mp.add_pipe_port_void_disc(parts, f"{prefix}_Void", (px + d_in * 0.06, py, pz), 0.415, "X", col, thickness=0.04, segments=14, mat_void=void_mat)


# ---------------------------------------------------------------------------
# 1. SM_FF_ManaCoreReactor (Build_GeneratorNuclear_C) + _Ring
# ---------------------------------------------------------------------------

def build_mana_core_reactor(skip_icons: bool = False) -> None:
    """
    Cathedral Hyperbolic Arcane Mana Core Reactor (Build_GeneratorNuclear_C):
      - Input0=(-2.00,-19.88,1.00) -Y   - Output0=(+2.00,-19.88,1.00) -Y
      - PipeIn=(0.0,-20.65,5.75) -Y     - Power=(-6.623,+18.991,8.887)
      - Indicator=(-4.204,-17.536,11.270)
      - 6 Foot sockets at Z=3.28m; chimney crown strictly <= 35.9m (ManaCoreRing at Z=39.2m)
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, patina, emerald, cyan, glass, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_PatinaCopper"],
        m["MI_FF_EmeraldRuneGlow"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Citadel Sanctuary Plinth (Z=0..3.7m) + Vaulted Skirt + 6 Sculpted Foot Pier Bastions
    parts.append(_p("MCR_PlinthLow", mp.bm_cylinder((0.0, 0.0, 0.85), 15.10, 1.70, 16, "Z", radius2=14.40), basalt, col, 0.025))
    parts.append(_p("MCR_BaseHex", mp.bm_cylinder((0.0, 0.0, 2.45), 14.00, 1.65, 8, "Z", radius2=13.25), stone, col, 0.025))
    parts.append(_p("MCR_CopingHex", mp.bm_cylinder((0.0, 0.0, 3.48), 13.75, 0.44, 8, "Z", radius2=13.45), basalt, col, 0.02))
    parts.append(_p("MCR_GiltBelt", mp.bm_tube_ring((0.0, 0.0, 3.55), 13.85, 13.10, 0.24, 16, "Z"), gold, col, 0.0))

    # Perimeter iron balustrade along upper sanctuary plinth with open 4.08m East/North/West boarding gates (keeping -Y gatehouse clear)
    mcr_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    mp.add_catwalk_railing(
        parts, "MCR_PlinthRailSE",
        [(5.50, -12.00, 3.70), (12.20, -5.50, 3.70), (12.35, -2.04, 3.70)],
        iron, col, height=1.05, closed=False, post_w=0.14, rail_w=0.10,
        ucx_out=mcr_ucx_bmeshes, ucx_mesh_name="SM_FF_ManaCoreReactor",
    )
    mp.add_catwalk_railing(
        parts, "MCR_PlinthRailNE",
        [(12.35, +2.04, 3.70), (12.40, +5.20, 3.70), (5.20, +12.40, 3.70), (+2.04, +12.40, 3.70)],
        iron, col, height=1.05, closed=False, post_w=0.14, rail_w=0.10,
        ucx_out=mcr_ucx_bmeshes, ucx_mesh_name="SM_FF_ManaCoreReactor",
    )
    mp.add_catwalk_railing(
        parts, "MCR_PlinthRailNW",
        [(-2.04, +12.40, 3.70), (-5.20, +12.40, 3.70), (-12.40, +5.20, 3.70), (-12.35, +2.04, 3.70)],
        iron, col, height=1.05, closed=False, post_w=0.14, rail_w=0.10,
        ucx_out=mcr_ucx_bmeshes, ucx_mesh_name="SM_FF_ManaCoreReactor",
    )
    mp.add_catwalk_railing(
        parts, "MCR_PlinthRailSW",
        [(-12.35, -2.04, 3.70), (-12.20, -5.50, 3.70), (-5.50, -12.00, 3.70)],
        iron, col, height=1.05, closed=False, post_w=0.14, rail_w=0.10,
        ucx_out=mcr_ucx_bmeshes, ucx_mesh_name="SM_FF_ManaCoreReactor",
    )

    foot_coords = [
        (-11.29, -11.28, 3.28), (-15.91, 0.0, 3.28), (11.28, -11.22, 3.28),
        (15.91, 0.01, 3.28), (11.27, 11.21, 3.28), (-11.25, 11.24, 3.28),
    ]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"MCR_FootPier_{idx:02d}", mp.bm_frustum(0.0, 3.50, 1.65, 1.65, 1.12, 1.12, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"MCR_FootCap_{idx:02d}", mp.bm_box((fx, fy, 3.72), (2.45, 2.45, 0.42)), stone, col, 0.02))
        parts.append(_p(f"MCR_FootPinn_{idx:02d}", mp.bm_frustum(3.92, 6.20, 0.72, 0.72, 0.16, 0.16, cx=fx * 0.92, cy=fy * 0.92), mithril, col, 0.015))
        parts.append(_p(f"MCR_FootStrut_{idx:02d}", mp.bm_beam((fx * 0.88, fy * 0.88, 3.55), (fx * 0.56, fy * 0.56, 8.60), 0.72, 0.72), iron, col, 0.015))

    # 2. South Front Twin-Gabled Gothic Gatehouse & Aqueduct Pipe Bridge (Y=-19.88 / -20.65)
    parts.append(_p("MCR_GateHall", mp.bm_box((0.0, -15.20, 2.85), (8.40, 8.10, 5.70)), stone, col, 0.025))
    parts.append(_p("MCR_GateQuoinL", mp.bm_box((-4.25, -15.20, 2.85), (0.65, 8.30, 5.85)), basalt, col, 0.02))
    parts.append(_p("MCR_GateQuoinR", mp.bm_box((4.25, -15.20, 2.85), (0.65, 8.30, 5.85)), basalt, col, 0.02))
    parts.append(_p("MCR_GateRoof", mp.bm_frustum(5.70, 7.65, 4.75, 4.45, 1.40, 4.10, cx=0.0, cy=-15.20), patina, col, 0.025))
    mp.add_gable_roof_details(parts, "MCR_GateGable", (0.0, -15.20), 5.75, 7.70, 9.20, 8.80, "Y", m["M_FF_Mahogany"], iron, col, n_rafters=5, beam_t=0.22)
    t5_mach._add_belt_port_bay(parts, "MCR_BeltIn", (-2.00, -19.88, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    t5_mach._add_belt_port_bay(parts, "MCR_BeltOut", (2.00, -19.88, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)

    # Aqueduct pier & curved coolant manifold for PipeIn at (0, -20.65, 5.75)
    parts.append(_p("MCR_PipeBridge", mp.bm_box((0.0, -19.45, 5.75), (2.15, 1.95, 1.80)), basalt, col, 0.02))
    t5_mach._add_pipe_port_collar(parts, "MCR_PipeIn", (0.0, -20.65, 5.75), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=False)
    pip_run = mp.sample_cubic_bezier((0.0, -19.20, 5.75), (0.0, -16.80, 6.40), (0.0, -12.50, 7.80), (0.0, -8.50, 8.40), steps=6)
    parts.append(_p("MCR_CoolantRun", mp.bm_curved_pipe(pip_run, 0.42, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    mp.add_handwheel_valve(parts, "MCR_CoolantValve", (-0.85, -18.10, 6.10), "-X", 0.36, brass, iron, col)
    mp.add_pressure_gauge(parts, "MCR_CoolantGauge", (0.95, -18.20, 6.30), "+X", 0.34, brass, gold, iron, col)

    # 3. Hyperbolic Containment Cathedral Chamber, Helical Brass Coils & Flying Buttresses (Z=3.6..35.85m)
    parts.append(_p("MCR_CoreCrystal", mp.bm_cylinder((0.0, 0.0, 17.50), 2.45, 27.50, 8, "Z", radius2=1.75), emerald, col, 0.0))
    parts.append(_p("MCR_CoreHelix", mp.bm_coil_spring((0.0, 0.0, 14.50), 3.35, 0.24, 15.50, turns=4.5, steps_per_turn=14, wire_sides=6, axis="Z"), brass, col, 0.0))
    parts.append(_p("MCR_CoreGlass", mp.bm_open_cylinder((0.0, 0.0, 15.20), 4.65, 18.60, 16, "Z"), glass, col, 0.0, recalc_normals=False))

    parts.append(_p("MCR_TowerLow", mp.bm_cylinder((0.0, 0.0, 5.75), 9.40, 4.30, 8, "Z", radius2=7.30), stone, col, 0.025))
    parts.append(_p("MCR_TowerMidDeck", mp.bm_cylinder((0.0, 0.0, 23.60), 6.95, 1.35, 8, "Z", radius2=6.40), stone, col, 0.02))
    parts.append(_p("MCR_TowerNeck", mp.bm_cylinder((0.0, 0.0, 27.20), 6.15, 6.20, 8, "Z", radius2=6.75), basalt, col, 0.02))
    parts.append(_p("MCR_TowerCrown", mp.bm_cylinder((0.0, 0.0, 32.80), 6.75, 5.10, 16, "Z", radius2=7.55), patina, col, 0.02))
    parts.append(_p("MCR_CrownLip", mp.bm_tube_ring((0.0, 0.0, 35.55), 8.05, 6.20, 0.62, 16, "Z"), gold, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "MCR_ChimneyVoid", (0.0, 0.0, 35.28), 6.15, "Z", col, thickness=0.20, segments=16, mat_void=void)

    # 8 Flying Buttresses + Gothic Iron Tracery Arches + Belfry Steam Louvers
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        yaw = math.degrees(th)
        c, s = math.cos(th), math.sin(th)
        parts.append(_p(f"MCR_CageRib_{k}", mp.bm_beam((8.45 * c, 8.45 * s, 3.60), (5.95 * c, 5.95 * s, 23.60), 0.72, 0.72), iron, col, 0.015))
        parts.append(_p(f"MCR_RuneVein_{k}", mp.bm_beam((8.86 * c, 8.86 * s, 4.40), (6.36 * c, 6.36 * s, 22.80), 0.20, 0.14), cyan, col, 0.0, smooth=False))
        # Outer flying buttress pier + stone pinnacle + sloping stone arch flyer
        px, py = 11.40 * c, 11.40 * s
        parts.append(_p(f"MCR_FlyPier_{k}", mp.bm_frustum(3.60, 13.80, 1.15, 1.15, 0.85, 0.85, cx=px, cy=py), basalt, col, 0.02))
        parts.append(_p(f"MCR_FlyPinn_{k}", mp.bm_frustum(13.80, 16.40, 0.62, 0.62, 0.14, 0.14, cx=px, cy=py), gold, col, 0.015))
        parts.append(_p(f"MCR_FlyArch_{k}", mp.bm_beam((px, py, 12.20), (6.80 * c, 6.80 * s, 18.80), 0.85, 0.70), stone, col, 0.02))
        # Belfry arched louver vent recess (Z=27.2m) + crown parapet merlon (Z=35.75m, <=35.9m!)
        parts.append(_p(f"MCR_BelfryVoid_{k}", mp.bm_box((6.25 * c, 6.25 * s, 27.20), (0.32, 1.55, 3.40), (0.0, 0.0, yaw)), void, col, 0.0, smooth=False))
        parts.append(_p(f"MCR_BelfryArch_{k}", mp.bm_box((6.45 * c, 6.45 * s, 29.00), (0.45, 1.85, 0.36), (0.0, 0.0, yaw)), brass, col, 0.015))
        parts.append(_p(f"MCR_CrownMerlon_{k}", mp.bm_box((7.55 * c, 7.55 * s, 35.80), (0.65, 1.25, 0.55), (0.0, 0.0, yaw)), brass, col, 0.015))

    for rz, rr in ((10.2, 7.45), (16.4, 6.75), (22.6, 6.20), (30.8, 7.00)):
        parts.append(_p(f"MCR_Hoop_{rz:.1f}", mp.bm_tube_ring((0.0, 0.0, rz), rr + 0.38, rr - 0.14, 0.46, 16, "Z"), brass, col, 0.0))

    # 4. Rear Power Pier (-6.623, +18.991, 8.887) & Front Cantilever Indicator (-4.204, -17.536, 11.270)
    parts.append(_p("MCR_PowerPier", mp.bm_frustum(0.0, 5.20, 1.35, 1.35, 0.95, 0.95, cx=-6.623, cy=18.991), stone, col, 0.02))
    t5_mach._add_power_truss(parts, "MCR_Power", (-6.623, 18.991, 8.887), 5.05, (-3.60, 8.60, 7.80), iron, copper, brass, col)
    parts.append(_p("MCR_IndArm", mp.bm_beam((-4.204, -17.536, 11.18), (-2.60, -8.80, 10.60), 0.24, 0.24), iron, col, 0.01))
    parts.append(_p("MCR_IndBrace", mp.bm_beam((-4.204, -17.536, 11.18), (-3.60, -14.80, 6.30), 0.20, 0.20), iron, col, 0.01))
    parts.append(_p("MCR_IndPad", mp.bm_cylinder((-4.204, -17.536, 11.18), 0.28, 0.16, 10, "Z"), gold, col, 0.0))

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_ManaCoreReactor_01", (0.0, 0.0, 1.85), (27.4, 27.4, 3.70)),
        ("UCX_SM_FF_ManaCoreReactor_Gate", (0.0, -15.20, 3.75), (8.80, 8.60, 7.50)),
        ("UCX_SM_FF_ManaCoreReactor_02", (0.0, 0.0, 19.80), (15.6, 15.6, 32.2)),
    ]
    _check_budget("SM_FF_ManaCoreReactor", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ManaCoreReactor",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=mcr_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((42.0, -48.0, 34.0)),
        target=Vector((0.0, -1.0, 16.5)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_ManaCoreReactor.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ManaCoreReactor.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_ManaCoreReactor_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_ManaCoreReactor_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.22,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_ManaCoreReactor.png",
    )


def build_mana_core_reactor_ring() -> None:
    """Nested spinning Sun-Gold & Mithril rune astrolabe gyroscope rings (origin=(0,0,0))."""
    col, m = _setup_scene()
    gold, mithril, brass, emerald = m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["MI_FF_EmeraldRuneGlow"]
    parts = [
        _p("MCRR_RingOut", mp.bm_torus_tilted((0.0, 0.0, 0.0), 7.55, 0.30, (22.0, 10.0, 0.0), 32, 8), gold, col, 0.0),
        _p("MCRR_RingMid", mp.bm_torus_tilted((0.0, 0.0, 0.0), 6.70, 0.22, (22.0, 10.0, 0.0), 28, 8), brass, col, 0.0),
        _p("MCRR_RingIn", mp.bm_torus_tilted((0.0, 0.0, 0.0), 5.95, 0.26, (-28.0, 16.0, 35.0), 28, 8), mithril, col, 0.0),
    ]
    rot_m = Euler((math.radians(22.0), math.radians(10.0), 0.0), "XYZ").to_matrix()
    for k in range(8):
        th = math.radians(k * 45.0)
        p_out = rot_m @ Vector((7.55 * math.cos(th), 7.55 * math.sin(th), 0.0))
        p_mid = rot_m @ Vector((6.70 * math.cos(th), 6.70 * math.sin(th), 0.0))
        parts.append(_p(f"MCRR_Spoke_{k}", mp.bm_beam((p_mid.x, p_mid.y, p_mid.z), (p_out.x, p_out.y, p_out.z), 0.26, 0.22), brass, col, 0.01))
        parts.append(_p(f"MCRR_Jewel_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.38, 0.90), emerald, col, 0.0, smooth=False))
    _check_budget("SM_FF_ManaCoreReactor_Ring", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ManaCoreReactor_Ring",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mithril,
        cam_loc=Vector((14.0, -15.0, 8.5)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_ManaCoreReactor_Ring.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ManaCoreReactor_Ring.fbx",
        cam_lens=44.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_ManaCoreReactor_Ring.png",
    )


# ---------------------------------------------------------------------------
# 2 & 3. SM_FF_ArcaneFamiliarRookery (Build_DroneStation_C) & SM_FF_ClockworkOwlFamiliar
# ---------------------------------------------------------------------------

def build_arcane_familiar_rookery() -> None:
    """
    Citadel Falconry Bastion Arcane Owl Rookery (Build_DroneStation_C, Proxy yaw=+90deg -> mesh-local):
      - Output0=(-9, +12, 1) +Y   - Input1=(-5, +12, 1) +Y   - Input0=(+7, +12, 1) +Y
      - Power=(-8.488, +9.738, 13.782)   - Ind=(-8.901, +8.051, 11.594)
      - Landing hearth strictly flat at Z=3.65m inside r=8.5m around (0,-0.6) so Clockwork Owl docks unobstructed!
    """
    col, m = _setup_scene()
    basalt, stone, iron, brass, mithril, gold, cyan, mahog, patina, ember, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_Mahogany"],
        m["M_FF_PatinaCopper"],
        m["M_FF_EmberGlow"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Masonry Sanctuary Bastion (Y [-11.35, +11.40] keeping +Y=+12.0 ports >=0.60m proud)
    parts.append(_p("AFR_BasePlinth", mp.bm_frustum(0.0, 1.55, 11.80, 11.35, 11.55, 11.15), basalt, col, 0.03))
    parts.append(_p("AFR_VaultBody", mp.bm_box((0.0, 0.0, 2.48), (22.60, 22.00, 1.92)), stone, col, 0.025))
    parts.append(_p("AFR_DeckLip", mp.bm_box((0.0, 0.0, 3.55), (23.20, 22.60, 0.34)), basalt, col, 0.02))

    # Corner stone quoins & recessed blind Gothic flank arches + iron strap ribs
    quoin_bm = bmesh.new()
    arch_bm = bmesh.new()
    arch_void_bm = bmesh.new()
    for sx in (-11.15, 11.15):
        for sy in (-10.85, 10.85):
            mp._append_bm(quoin_bm, mp.bm_box((sx, sy, 1.85), (1.05, 1.05, 3.60)))
        parts.append(_p(f"AFR_FlankCrest_{sx:.1f}", mp.bm_box((sx * 1.02, -0.60, 3.55), (0.30, 18.00, 0.26)), gold, col, 0.012))
    for k, ay in enumerate((-6.4, 0.0, 6.4)):
        for sx, fa in ((-11.35, "-X"), (11.35, "+X")):
            mp._append_bm(arch_bm, mp.bm_arched_alcove_frame((sx, ay, 1.95), 2.30, 2.20, 0.32, 0.30, fa, 4))
            mp._append_bm(arch_void_bm, mp.bm_box((sx * 0.992, ay, 1.85), (0.16, 2.00, 1.85)))
    for kx in (-6.8, 0.0, 6.8):
        mp._append_bm(arch_bm, mp.bm_arched_alcove_frame((kx, -11.05, 1.95), 2.60, 2.20, 0.34, 0.32, "-Y", 4))
        mp._append_bm(arch_void_bm, mp.bm_box((kx, -10.95, 1.85), (2.30, 0.16, 1.90)))
    bmesh.ops.recalc_face_normals(quoin_bm, faces=quoin_bm.faces)
    bmesh.ops.recalc_face_normals(arch_bm, faces=arch_bm.faces)
    bmesh.ops.recalc_face_normals(arch_void_bm, faces=arch_void_bm.faces)
    parts.append(_p("AFR_Quoins", quoin_bm, basalt, col, 0.0))
    parts.append(_p("AFR_BastionArches", arch_bm, stone, col, 0.0))
    parts.append(_p("AFR_BastionVoids", arch_void_bm, void, col, 0.0, smooth=False))

    # Flat Octagonal Inlaid Compass-Rose Flight Courtyard flush at Z=3.65..3.71m
    parts.append(_p("AFR_FlightDeck", mp.bm_cylinder((0.0, -0.60, 3.58), 10.60, 0.20, 16, "Z"), basalt, col, 0.02))
    parts.append(_p("AFR_SigilOuter", mp.bm_tube_ring((0.0, -0.60, 3.69), 7.20, 6.75, 0.07, 16, "Z"), gold, col, 0.0))
    parts.append(_p("AFR_SigilMid", mp.bm_tube_ring((0.0, -0.60, 3.69), 5.30, 5.00, 0.07, 16, "Z"), mithril, col, 0.0))
    parts.append(_p("AFR_SigilInner", mp.bm_tube_ring((0.0, -0.60, 3.70), 3.85, 3.45, 0.07, 16, "Z"), cyan, col, 0.0))
    parts.append(_p("AFR_RunicPerchPad", mp.bm_cylinder((0.0, -0.60, 3.71), 2.25, 0.08, 12, "Z"), brass, col, 0.0))
    # Flush cardinal compass rays & rune medallions
    compass_bm = bmesh.new()
    for k in range(8):
        ang = math.radians(k * 45.0)
        mp._append_bm(compass_bm, mp.bm_beam((2.35 * math.cos(ang), -0.60 + 2.35 * math.sin(ang), 3.69), (6.80 * math.cos(ang), -0.60 + 6.80 * math.sin(ang), 3.69), 0.18, 0.06))
    bmesh.ops.recalc_face_normals(compass_bm, faces=compass_bm.faces)
    parts.append(_p("AFR_CompassRays", compass_bm, gold, col, 0.0))

    # Perimeter low stone merlons (strictly outside |X|>=10.6 or Y<=-10.6, max Z<=4.30m)
    merlon_bm = bmesh.new()
    for my in (-8.0, -4.5, -1.0, 2.5):
        for sx in (-11.05, 11.05):
            mp._append_bm(merlon_bm, mp.bm_box((sx, my, 3.96), (0.65, 1.35, 0.56)))
    for mx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        mp._append_bm(merlon_bm, mp.bm_box((mx, -10.85, 3.96), (1.45, 0.65, 0.56)))
    bmesh.ops.recalc_face_normals(merlon_bm, faces=merlon_bm.faces)
    parts.append(_p("AFR_DeckMerlons", merlon_bm, stone, col, 0.0))

    # 6 Grounded Foot Pads matching exact SM_DroneStation_01 sockets
    foot_coords = [
        (11.70, -1.67, 0.89), (11.70, 2.85, 0.89), (11.70, 7.36, 0.89),
        (-11.70, -1.67, 0.89), (-11.72, 2.85, 0.89), (-11.70, 7.36, 0.89),
    ]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"AFR_Foot_{idx:02d}", mp.bm_frustum(0.0, 1.25, 0.88, 0.88, 0.68, 0.68, cx=fx, cy=fy), basalt, col, 0.0))

    # 2. All 3 Logistics Bays on +Y Face (+12.00, Z=1.00)
    t5_mach._add_belt_port_bay(parts, "AFR_BeltOut0", (-9.00, 12.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)
    t5_mach._add_belt_port_bay(parts, "AFR_BeltIn1", (-5.00, 12.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    t5_mach._add_belt_port_bay(parts, "AFR_BeltIn0", (7.00, 12.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)

    # 3. Twin Multi-Story Gothic Belfry Roost Towers + Sky-Bridge Gallery along +Y >= 7.5m
    for tag, sx, tw_h in (("W", -8.50, 10.60), ("E", 8.50, 10.20)):
        parts.append(_p(f"AFR_BelfryBase_{tag}", mp.bm_box((sx, 9.20, 6.20), (3.80, 3.60, 5.20)), stone, col, 0.02))
        parts.append(_p(f"AFR_BelfryPlinth_{tag}", mp.bm_box((sx, 9.20, 3.95), (4.20, 4.00, 0.65)), basalt, col, 0.015))
        parts.append(_p(f"AFR_BelfryMach_{tag}", mp.bm_box((sx, 9.20, 8.70), (4.30, 4.10, 0.55)), basalt, col, 0.015))
        parts.append(_p(f"AFR_BelfryRoost_{tag}", mp.bm_box((sx, 9.20, 10.10), (3.45, 3.25, 2.30)), mahog, col, 0.015))
        parts.append(_p(f"AFR_BelfryRoof_{tag}", mp.bm_frustum(11.20, 14.35, 2.45, 2.45, 0.28, 0.28, cx=sx, cy=9.20), patina, col, 0.015))
        parts.append(_p(f"AFR_BelfryFinial_{tag}", mp.bm_octa_crystal((sx, 9.20, 14.95), 0.42, 0.95), cyan, col, 0.0, smooth=False))
        # Arched owl-roost entry bays facing South (-Y toward courtyard)
        parts.append(_p(f"AFR_RoostArch_{tag}", mp.bm_arched_alcove_frame((sx, 7.36, 6.45), 1.65, 2.25, 0.36, 0.28, "-Y", 5), brass, col, 0.0))
        parts.append(_p(f"AFR_RoostVoid_{tag}", mp.bm_box((sx, 7.42, 6.35), (1.42, 0.20, 1.95)), void, col, 0.0, smooth=False))
        mp.add_mullioned_window(parts, f"AFR_TowerWin_{tag}", (sx, 7.56, 10.15), 1.35, 1.25, 0.22, "-Y", mahog, iron, ember, col)

    # Vaulted Sky-Bridge Gallery linking West & East Belfries
    parts.append(_p("AFR_BridgeFloor", mp.bm_box((0.0, 9.40, 5.20), (13.60, 2.50, 0.42)), basalt, col, 0.015))
    parts.append(_p("AFR_BridgeWall", mp.bm_box((0.0, 9.40, 6.65), (13.40, 2.20, 2.55)), stone, col, 0.015))
    parts.append(_p("AFR_BridgeRoof", mp.bm_frustum(7.85, 9.65, 6.90, 1.45, 6.40, 0.24, cx=0.0, cy=9.40), patina, col, 0.015))
    mp.add_gable_roof_details(parts, "AFR_BridgeGable", (0.0, 9.40), 7.88, 9.68, 2.90, 13.80, "X", mahog, iron, col, n_rafters=4, beam_t=0.18)
    for k, wx in enumerate((-3.8, 0.0, 3.8)):
        mp.add_mullioned_window(parts, f"AFR_BridgeWin_{k}", (wx, 8.28, 6.65), 1.35, 1.35, 0.20, "-Y", mahog, iron, ember, col)
    parts.append(_p("AFR_GuildEmblem", mp.bm_cylinder((0.0, 8.20, 5.20), 0.72, 0.16, 12, "Y"), gold, col, 0.015))

    # 4 Corner Stone-and-Iron Brazier Beacons framing the open landing courtyard
    for px_b, py_b in ((-10.6, -10.4), (10.6, -10.4), (-10.6, 2.2), (10.6, 2.2)):
        parts.append(_p(f"AFR_BeaconPost_{px_b:.1f}_{py_b:.1f}", mp.bm_cylinder((px_b, py_b, 4.44), 0.44, 1.62, 8, "Z", radius2=0.34), stone, col, 0.015))
        parts.append(_p(f"AFR_BeaconCage_{px_b:.1f}_{py_b:.1f}", mp.bm_tube_ring((px_b, py_b, 5.20), 0.48, 0.34, 0.16, 10, "Z"), iron, col, 0.0))
        parts.append(_p(f"AFR_BeaconGem_{px_b:.1f}_{py_b:.1f}", mp.bm_octa_crystal((px_b, py_b, 5.65), 0.32, 0.72), cyan, col, 0.0, smooth=False))

    # 4. Verified Power (-8.488, +9.738, 13.782) & Indicator Arm (-8.901, +8.051, 11.594)
    t5_mach._add_power_truss(parts, "AFR_Power", (-8.488, 9.738, 13.782), 11.20, (-8.50, 9.20, 11.40), iron, m["M_FF_Copper"], brass, col)
    parts.append(_p("AFR_IndArm", mp.bm_beam((-8.901, 8.051, 11.50), (-8.50, 9.20, 10.60), 0.22, 0.22), iron, col, 0.01))
    parts.append(_p("AFR_IndPad", mp.bm_cylinder((-8.901, 8.051, 11.52), 0.26, 0.16, 10, "Z"), gold, col, 0.0))

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_ArcaneFamiliarRookery_01", (0.0, 0.0, 1.82), (23.0, 22.8, 3.65)),
        ("UCX_SM_FF_ArcaneFamiliarRookery_02", (0.0, 9.20, 8.60), (20.8, 4.2, 9.8)),
    ]
    _check_budget("SM_FF_ArcaneFamiliarRookery", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ArcaneFamiliarRookery",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((30.0, -32.0, 24.0)),
        target=Vector((0.0, 0.5, 4.5)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_ArcaneFamiliarRookery.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ArcaneFamiliarRookery.fbx",
        icon_256=ICON_DIR / "T_Icon_ArcaneFamiliarRookery_256.png",
        icon_512=ICON_DIR / "T_Icon_ArcaneFamiliarRookery_512.png",
        cam_lens=42.0,
        texels_per_meter=0.28,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_ArcaneFamiliarRookery.png",
    )


def _bm_tapered_feather(length: float, chord: float, thick: float) -> bmesh.types.BMesh:
    """Create a sculpted cambered tapered feather vane along -X (root at X=0, tapered tip at X=-length)."""
    bm = bmesh.new()
    # Profile along X with 3 stations (root, mid-bellied cambered, tapered tip)
    stations = [
        (0.0, chord * 0.36, thick * 0.5, 0.02),
        (-length * 0.42, chord * 0.52, thick * 0.45, 0.05),
        (-length * 0.84, chord * 0.34, thick * 0.32, 0.02),
        (-length, chord * 0.12, thick * 0.18, -0.02),
    ]
    rings = []
    for x, hw, ht, camber_z in stations:
        rings.append([
            bm.verts.new((x, -hw, camber_z - ht)),
            bm.verts.new((x, hw, camber_z - ht)),
            bm.verts.new((x, hw * 0.88, camber_z + ht)),
            bm.verts.new((x, -hw * 0.88, camber_z + ht)),
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_clockwork_owl_familiar() -> None:
    """
    Sculpted Leonardo Filigree Clockwork Great Horned Owl Courier (BP_DroneTransport_C / SK_DroneTransport_01):
      - Forward nose/eyes = +X (X in [-2.6, +2.75]), Wingspan = +/-Y (Y in [-7.35, +7.35]), Z in [-1.85, +1.55].
      - Rotor pods centered at Y = +/-2.26m & +/-4.52m.
    """
    col, m = _setup_scene()
    brass, copper, mahog, gold, mithril, iron, cyan = (
        m["M_FF_Brass"],
        m["M_FF_Copper"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["M_FF_MithrilSteel"],
        m["M_FF_WroughtIron"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Sculpted Aerodynamic Multi-Lofted Owl Torso & Scalloped Plumage Plates (+X forward)
    torso_bm = bmesh.new()
    # Smooth loft from rump (-1.75) through broad muscular chest (+1.10) to neck collar (+1.78)
    loft_stations = [
        (-1.72, 0.56, 0.44, 0.04),
        (-1.05, 0.92, 0.78, 0.06),
        (-0.10, 1.18, 1.02, 0.08),
        (0.85, 1.24, 1.08, 0.12),
        (1.52, 1.04, 0.94, 0.22),
        (1.88, 0.78, 0.74, 0.30),
    ]
    n_radial = 12
    t_rings = []
    for sx, ry, rz, sz in loft_stations:
        ring = []
        for k in range(n_radial):
            th = 2.0 * math.pi * k / float(n_radial)
            ring.append(torso_bm.verts.new((sx, ry * math.cos(th), sz + rz * math.sin(th))))
        t_rings.append(ring)
    for i in range(len(t_rings) - 1):
        r0, r1 = t_rings[i], t_rings[i + 1]
        for k in range(n_radial):
            kn = (k + 1) % n_radial
            torso_bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
    torso_bm.faces.new(list(reversed(t_rings[0])))
    torso_bm.faces.new(t_rings[-1])
    bmesh.ops.recalc_face_normals(torso_bm, faces=torso_bm.faces)
    parts.append(_p("Owl_BodyShell", torso_bm, copper, col, 0.0))

    # Scalloped gilded brass breast plumage chevrons & dorsal clockwork heart bay
    plumage_bm = bmesh.new()
    for row, (px, rad_scale, py_span) in enumerate(((1.22, 1.15, 0.45), (0.68, 1.24, 0.55), (0.12, 1.20, 0.50), (-0.45, 1.08, 0.40))):
        for sy in (-1.0, 0.0, 1.0):
            plate = mp.bm_cylinder((px, sy * py_span, -0.45 * rad_scale), 0.36, 0.14, 8, "Z")
            rot_p = Euler((0.0, math.radians(-58.0), sy * math.radians(18.0)), "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(plate, matrix=Matrix.Translation((px, sy * py_span, -0.58)) @ rot_p @ Matrix.Translation((-px, -sy * py_span, 0.58)), verts=plate.verts)
            mp._append_bm(plumage_bm, plate)
    bmesh.ops.recalc_face_normals(plumage_bm, faces=plumage_bm.faces)
    parts.append(_p("Owl_BreastPlumage", plumage_bm, brass, col, 0.0))

    # Dorsal clockwork gear heart & spine ribcage
    parts.append(_p("Owl_SpineCogMain", mp.bm_spur_gear((0.40, 0.0, 1.14), 0.72, 0.58, 0.20, 0.16, 10, "Z"), gold, col, 0.0))
    parts.append(_p("Owl_SpineCogRear", mp.bm_spur_gear((-0.65, 0.0, 1.06), 0.52, 0.40, 0.16, 0.16, 8, "Z"), mithril, col, 0.0))
    parts.append(_p("Owl_HeartCore", mp.bm_octa_crystal((0.40, 0.0, 1.16), 0.24, 0.40), cyan, col, 0.0, smooth=False))
    parts.append(_p("Owl_NeckGorget", mp.bm_tube_ring((1.76, 0.0, 0.30), 0.88, 0.68, 0.26, 12, "X"), gold, col, 0.0))

    # 2. Sculpted Great Horned Owl Cranium, Heart Facial Disc, Hooked Beak & Prominent Horn Ear-Tufts
    parts.append(_p("Owl_Cranium", mp.bm_cylinder((2.16, 0.0, 0.42), 0.94, 0.88, 12, "X", radius2=0.68), mithril, col, 0.0))
    parts.append(_p("Owl_ShoulderCape", mp.bm_cylinder((1.35, 0.0, 0.48), 1.12, 1.05, 12, "X", radius2=0.88), brass, col, 0.0))
    parts.append(_p("Owl_HookBeakUpper", mp.bm_cylinder((2.76, 0.0, 0.28), 0.24, 0.60, 8, "X", radius2=0.04), gold, col, 0.0))
    parts.append(_p("Owl_HookBeakTip", mp.bm_beam((2.82, 0.0, 0.28), (3.00, 0.0, 0.02), 0.14, 0.12), gold, col, 0.01))

    feather_bm_mahog = bmesh.new()
    feather_bm_brass = bmesh.new()
    for sy in (-1.0, 1.0):
        # Facial disc cheek plate + brass monocle ocular bezel + cyan eye gem + arched brow horn ridge
        parts.append(_p(f"Owl_Disc_{sy:.0f}", mp.bm_cylinder((2.50, sy * 0.28, 0.44), 0.56, 0.16, 10, "X", radius2=0.50), copper, col, 0.0))
        parts.append(_p(f"Owl_BrowArch_{sy:.0f}", mp.bm_beam((2.60, sy * 0.06, 0.58), (2.28, sy * 0.72, 0.96), 0.20, 0.14), gold, col, 0.01))
        parts.append(_p(f"Owl_EyeBezel_{sy:.0f}", mp.bm_tube_ring((2.58, sy * 0.35, 0.48), 0.31, 0.18, 0.18, 10, "X"), gold, col, 0.0))
        parts.append(_p(f"Owl_EyeLens_{sy:.0f}", mp.bm_octa_crystal((2.66, sy * 0.35, 0.48), 0.19, 0.22), cyan, col, 0.0, smooth=False))
        # Prominent swept-UP Great Horned Owl ear tufts rising high above crown (Z = 0.88 -> 1.56m)
        for t_idx in range(2):
            tuft = _bm_tapered_feather(1.20 - t_idx * 0.20, 0.30, 0.10)
            rot_t = Euler((0.0, math.radians(38.0 + t_idx * 10.0), sy * math.radians(26.0 + t_idx * 10.0)), "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(tuft, matrix=Matrix.Translation((2.28 - t_idx * 0.14, sy * (0.48 + t_idx * 0.12), 0.86 + t_idx * 0.04)) @ rot_t, verts=tuft.verts)
            mp._append_bm(feather_bm_brass, tuft)

        # 3. Swept Cambered Gull-Wing Armature + Continuous Wing Covert Deck + Overlapping Flight Feathers (zero comb-gaps!)
        parts.append(_p(f"Owl_ShoulderCog_{sy:.0f}", mp.bm_spur_gear((0.55, sy * 1.15, 0.36), 0.54, 0.42, 0.14, 0.16, 8, "Z"), gold, col, 0.0))
        parts.append(_p(f"Owl_WristCog_{sy:.0f}", mp.bm_spur_gear((0.68, sy * 3.85, 0.44), 0.42, 0.32, 0.10, 0.14, 8, "Z"), gold, col, 0.0))
        parts.append(_p(f"Owl_WingInnerSpar_{sy:.0f}", mp.bm_beam((0.55, sy * 1.05, 0.34), (0.68, sy * 3.85, 0.46), 0.38, 0.28), brass, col, 0.015))
        parts.append(_p(f"Owl_WingOuterSpar_{sy:.0f}", mp.bm_beam((0.68, sy * 3.85, 0.46), (-0.45, sy * 7.25, 0.24), 0.30, 0.20), copper, col, 0.015))
        # Continuous tapered cambered covert mantle wing bridging behind leading spar so feathers never look like gapped fingers
        parts.append(_p(f"Owl_WingCovert_{sy:.0f}", mp.bm_box((-0.18, sy * 3.15, 0.36), (1.72, 4.10, 0.14), (sy * 2.5, 4.0, sy * -8.0)), copper, col, 0.012))

        # 5 Widened overlapping Primary + Secondary swept cambered flight feathers per wing
        feather_specs = [
            (1.60, 0.35, 2.35, 1.24, -4.0, True),
            (2.65, 0.38, 2.45, 1.20, -8.0, False),
            (3.72, 0.40, 2.50, 1.14, -12.0, True),
            (4.82, 0.22, 2.35, 1.05, -17.0, False),
            (5.95, -0.05, 2.15, 0.92, -23.0, True),
        ]
        for wy, wx_root, flen, fchord, sweep_deg, use_brass in feather_specs:
            f_bm = _bm_tapered_feather(flen, fchord, 0.09)
            rot_f = Euler((math.radians(sy * 4.0), math.radians(5.0), math.radians(sy * sweep_deg)), "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(f_bm, matrix=Matrix.Translation((wx_root, sy * wy, 0.31)) @ rot_f, verts=f_bm.verts)
            mp._append_bm(feather_bm_brass if use_brass else feather_bm_mahog, f_bm)

        # Twin Ducted Levitation Nacelles at exact Y = +/-2.26m & Y = +/-4.52m
        for py in (2.26, 4.52):
            parts.append(_p(f"Owl_PodShroud_{sy:.0f}_{py:.2f}", mp.bm_tube_ring((0.0, sy * py, -0.36), 0.96, 0.74, 0.34, 12, "Z"), copper, col, 0.0))
            parts.append(_p(f"Owl_PodLip_{sy:.0f}_{py:.2f}", mp.bm_tube_ring((0.0, sy * py, -0.18), 0.98, 0.82, 0.10, 12, "Z"), gold, col, 0.0))
            parts.append(_p(f"Owl_PodStrut_{sy:.0f}_{py:.2f}", mp.bm_beam((0.0, sy * py, -0.18), (0.35, sy * py, 0.36), 0.16, 0.14), iron, col, 0.01))
            parts.append(_p(f"Owl_PodCore_{sy:.0f}_{py:.2f}", mp.bm_octa_crystal((0.0, sy * py, -0.36), 0.42, 0.50), cyan, col, 0.0, smooth=False))

    # 4. 7-Feather Fanned Tail Rudder (-X) & Articulated Talons Gripping Freight Chest (Z=-1.25..-1.65)
    for k in range(-3, 4):
        yaw_d = k * 11.0
        t_bm = _bm_tapered_feather(1.55 - abs(k) * 0.10, 0.44, 0.08)
        rot_t = Euler((0.0, math.radians(-5.0), math.radians(yaw_d)), "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(t_bm, matrix=Matrix.Translation((-1.35, k * 0.20, 0.10)) @ rot_t, verts=t_bm.verts)
        mp._append_bm(feather_bm_brass if k % 2 == 0 else feather_bm_mahog, t_bm)

    bmesh.ops.recalc_face_normals(feather_bm_mahog, faces=feather_bm_mahog.faces)
    bmesh.ops.recalc_face_normals(feather_bm_brass, faces=feather_bm_brass.faces)
    parts.append(_p("Owl_WingFeathersMahog", feather_bm_mahog, mahog, col, 0.0))
    parts.append(_p("Owl_WingFeathersBrass", feather_bm_brass, brass, col, 0.0))

    # Freight Chest + Wrought-Iron Talons gripping underneath
    parts.append(_p("Owl_CargoFrame", mp.bm_box((0.0, 0.0, -1.24), (2.25, 1.98, 0.30)), iron, col, 0.02))
    parts.append(_p("Owl_CargoChest", mp.bm_box((0.0, 0.0, -1.52), (1.72, 1.48, 0.46)), mahog, col, 0.02))
    parts.append(_p("Owl_CargoBands", mp.bm_box((0.0, 0.0, -1.52), (1.78, 0.24, 0.50)), gold, col, 0.01))
    for sx in (-0.80, 0.80):
        for sy in (-0.75, 0.75):
            parts.append(_p(f"Owl_Talon_{sx:.1f}_{sy:.1f}", mp.bm_beam((sx * 0.65, sy * 0.70, -0.78), (sx, sy * 1.05, -1.34), 0.16, 0.14), iron, col, 0.01))

    _check_budget("SM_FF_ClockworkOwlFamiliar", parts, limit=5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ClockworkOwlFamiliar",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ClockworkOwlFamiliar_01", (0.0, 0.0, 0.0), (5.2, 14.4, 3.2))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((9.5, -11.5, 6.2)),
        target=Vector((0.0, 0.0, -0.1)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_ClockworkOwlFamiliar.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ClockworkOwlFamiliar.fbx",
        icon_256=ICON_DIR / "T_Icon_ClockworkOwlFamiliar_256.png",
        icon_512=ICON_DIR / "T_Icon_ClockworkOwlFamiliar_512.png",
        cam_lens=42.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkOwlFamiliar.png",
    )


# ---------------------------------------------------------------------------
# 4 & 5. SM_FF_LeyWellResonator (Build_FrackingSmasher_C) & SM_FF_LeyWellTap
# ---------------------------------------------------------------------------

def build_ley_well_resonator(skip_icons: bool = False) -> None:
    """Seismic Runic Bell-Temple & Arcane Pile-Driver for Resource Wells (Build_FrackingSmasher_C)."""
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, patina, cyan = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_PatinaCopper"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    foot_coords = [
        (1.31, 7.87, 0.80), (-1.31, 7.87, 0.80), (-4.69, 2.70, 0.80), (-7.46, -2.80, 0.80),
        (-6.15, -5.07, 0.80), (0.0, -5.39, 0.80), (6.16, -5.07, 0.80), (7.47, -2.80, 0.80),
    ]
    # 1. Stepped Octagonal Wellhead Sanctuary Collar & 8 Radial Buttress Struts + Trussed A-Frame Ribs
    parts.append(_p("LWR_WellCurb", mp.bm_tube_ring((0.0, 0.0, 0.55), 4.65, 3.05, 1.05, 16, "Z"), basalt, col, 0.02))
    parts.append(_p("LWR_WellCoping", mp.bm_tube_ring((0.0, 0.0, 1.18), 4.35, 3.20, 0.34, 16, "Z"), stone, col, 0.02))
    parts.append(_p("LWR_WellTrim", mp.bm_tube_ring((0.0, 0.0, 1.38), 3.70, 3.25, 0.22, 16, "Z"), brass, col, 0.0))

    truss_bm = bmesh.new()
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"LWR_FootBase_{idx:02d}", mp.bm_frustum(0.0, 2.15, 1.15, 1.15, 0.82, 0.82, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"LWR_FootCap_{idx:02d}", mp.bm_frustum(2.05, 2.45, 0.92, 0.92, 0.72, 0.72, cx=fx, cy=fy), stone, col, 0.015))
        # Radial ground stone runner uniting well curb to each foot pier
        r_len = math.hypot(fx, fy)
        parts.append(_p(f"LWR_GroundRunner_{idx:02d}", mp.bm_beam((fx * (3.8 / r_len), fy * (3.8 / r_len), 0.45), (fx, fy, 0.65), 0.78, 0.72), stone, col, 0.02))
        # Doubled parallel A-frame gantry ribs + knee brace
        mp._append_bm(truss_bm, mp.bm_beam((fx, fy, 2.20), (fx * 0.28, fy * 0.28, 6.25), 0.44, 0.44))
        mp._append_bm(truss_bm, mp.bm_beam((fx * 0.86, fy * 0.86, 1.25), (fx * 0.36, fy * 0.36, 4.80), 0.28, 0.28))
        # Cross tie to next foot rib at mid-elevation
        nx, ny, _ = foot_coords[idx % len(foot_coords)]
        mp._append_bm(truss_bm, mp.bm_beam((fx * 0.56, fy * 0.56, 4.50), (nx * 0.56, ny * 0.56, 4.50), 0.22, 0.22))
    bmesh.ops.recalc_face_normals(truss_bm, faces=truss_bm.faces)
    parts.append(_p("LWR_TrussFrame", truss_bm, iron, col, 0.0))

    # 2. Crenellated Crown Gallery Deck (Z=6.45m) with Railings & Mithril Piston Guide Rails
    parts.append(_p("LWR_CrownDeck", mp.bm_cylinder((0.0, 0.0, 6.45), 3.65, 0.95, 16, "Z"), stone, col, 0.02))
    parts.append(_p("LWR_CrownGilt", mp.bm_tube_ring((0.0, 0.0, 6.96), 3.78, 3.25, 0.24, 16, "Z"), gold, col, 0.0))
    lwr_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    rail_ring = [(3.48 * math.cos(k * math.pi / 4.0), 3.48 * math.sin(k * math.pi / 4.0), 6.95) for k in range(8)]
    mp.add_catwalk_railing(parts, "LWR_CrownRail", rail_ring, iron, col, height=0.88, closed=True, post_w=0.10, rail_w=0.08, ucx_out=lwr_ucx_bmeshes, ucx_mesh_name="SM_FF_LeyWellResonator")

    # 3. 4 Vertical Mithril Piston Guide Rails & Upper Guide Collar (moving hammer split to SM_FF_LeyWellResonator_Plunger!)
    parts.append(_p("LWR_UpperSleeve", mp.bm_tube_ring((0.0, 0.0, 5.75), 1.92, 1.56, 0.65, 16, "Z"), brass, col, 0.0))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        rx, ry = 2.25 * math.cos(th), 2.25 * math.sin(th)
        parts.append(_p(f"LWR_GuideRail_{k}", mp.bm_beam((rx, ry, 1.35), (rx, ry, 6.50), 0.28, 0.28), mithril, col, 0.015))
        parts.append(_p(f"LWR_FeedPipe_{k}", mp.bm_curved_pipe([(rx * 1.18, ry * 1.18, 6.85), (rx * 1.35, ry * 1.35, 5.20), (rx * 0.90, ry * 0.90, 3.40)], 0.14, segs=8, collar_indices=[0, 2]), copper, col, 0.0))

    # 4. Open 4-Pillar Gothic Clockwork Belfry Spire & Suspended Pendulum Core (Z=6.8..13.5m)
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        bx, by = 1.65 * math.cos(th), 1.65 * math.sin(th)
        parts.append(_p(f"LWR_BelfryCol_{k}", mp.bm_beam((bx, by, 6.90), (bx * 0.65, by * 0.65, 11.40), 0.34, 0.34), stone, col, 0.015))
    parts.append(_p("LWR_BelfryPendulum", mp.bm_octa_crystal((0.0, 0.0, 8.90), 0.72, 2.15), cyan, col, 0.0, smooth=False))
    parts.append(_p("LWR_TuneRingA", mp.bm_tube_ring((0.0, 0.0, 8.20), 2.35, 1.95, 0.34, 16, "Z"), gold, col, 0.0))
    parts.append(_p("LWR_TuneRingB", mp.bm_tube_ring((0.0, 0.0, 10.10), 1.85, 1.50, 0.28, 16, "Z"), brass, col, 0.0))
    parts.append(_p("LWR_GearCrown", mp.bm_spur_gear((0.0, 0.0, 11.35), 1.45, 1.16, 0.42, 0.32, 12, "Z"), brass, col, 0.0))
    parts.append(_p("LWR_TopCupola", mp.bm_cylinder((0.0, 0.0, 12.15), 1.52, 1.25, 12, "Z", radius2=0.45), patina, col, 0.0))
    parts.append(_p("LWR_TopOrb", mp.bm_octa_crystal((0.0, 0.0, 13.30), 0.58, 1.35), cyan, col, 0.0, smooth=False))
    mp.add_pressure_gauge(parts, "LWR_Gauge", (0.0, -3.55, 6.45), "-Y", 0.38, brass, gold, iron, col)

    # Power=(0.0, +4.057, 11.534), Ind=(0.0, -0.30, 12.415)
    t5_mach._add_power_truss(parts, "LWR_Power", (0.0, 4.057, 11.534), 6.90, (0.0, 1.10, 10.20), iron, copper, brass, col)
    parts.append(_p("LWR_IndArm", mp.bm_beam((0.0, -0.30, 12.35), (0.0, 0.0, 10.80), 0.22, 0.22), iron, col, 0.01))
    parts.append(_p("LWR_IndPad", mp.bm_cylinder((0.0, -0.30, 12.38), 0.26, 0.14, 10, "Z"), gold, col, 0.0))

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_LeyWellResonator_01", (0.0, 0.80, 1.50), (15.2, 13.8, 3.0)),
        ("UCX_SM_FF_LeyWellResonator_Shaft", (0.0, 0.0, 4.50), (4.8, 4.8, 5.00)),
        ("UCX_SM_FF_LeyWellResonator_CrownDeck", (0.0, 0.0, 6.475), (7.1, 7.1, 0.95)),
        ("UCX_SM_FF_LeyWellResonator_Belfry", (0.0, 0.0, 10.20), (3.4, 3.4, 6.50)),
    ]
    _check_budget("SM_FF_LeyWellResonator", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyWellResonator",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=lwr_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((21.0, -23.0, 16.5)),
        target=Vector((0.0, 0.5, 6.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_LeyWellResonator.blend",
        fbx_out=EXPORT_DIR / "SM_FF_LeyWellResonator.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_LeyWellResonator_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_LeyWellResonator_512.png"),
        cam_lens=44.0,
        texels_per_meter=0.32,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_LeyWellResonator.png",
    )


def build_ley_well_resonator_plunger() -> None:
    """Animated Seismic Hammer Plunger for SM_FF_LeyWellResonator (origin=(0,0,0), strokes along +Z)."""
    col, m = _setup_scene()
    basalt, copper, brass, gold, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"]
    )
    parts = [
        _p("LWRP_RamBarrel", mp.bm_cylinder((0.0, 0.0, 4.55), 1.50, 4.20, 16, "Z", radius2=1.20), copper, col, 0.0),
        _p("LWRP_RamHead", mp.bm_cylinder((0.0, 0.0, 2.35), 1.72, 1.15, 12, "Z", radius2=1.42), basalt, col, 0.02),
        _p("LWRP_RamRing", mp.bm_tube_ring((0.0, 0.0, 2.95), 1.78, 1.46, 0.22, 14, "Z"), gold, col, 0.0),
        _p("LWRP_RamSpring", mp.bm_coil_spring((0.0, 0.0, 4.55), 1.66, 0.13, 3.30, turns=4.5, steps_per_turn=14, wire_sides=6, axis="Z"), brass, col, 0.0),
        _p("LWRP_HammerTip", mp.bm_octa_crystal((0.0, 0.0, 1.15), 1.10, 2.20), cyan, col, 0.0, smooth=False),
    ]
    _check_budget("SM_FF_LeyWellResonator_Plunger", parts, limit=3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyWellResonator_Plunger",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=basalt,
        cam_loc=Vector((7.5, -8.5, 5.0)),
        target=Vector((0.0, 0.0, 3.4)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_LeyWellResonator_Plunger.blend",
        fbx_out=EXPORT_DIR / "SM_FF_LeyWellResonator_Plunger.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_LeyWellResonator_Plunger.png",
    )


def build_ley_well_tap() -> None:
    """Sculpted Arcane Wellhead Siphon Shrine (Build_FrackingExtractor_C, PipeOut=(+1.0, 0, 3.75))."""
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, gold, patina, cyan, glass, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["M_FF_PatinaCopper"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = [
        _p("LWT_WellCurb", mp.bm_cylinder((0.0, 0.0, 0.35), 2.22, 1.30, 8, "Z", radius2=2.02), basalt, col, 0.02),
        _p("LWT_StoneDeck", mp.bm_cylinder((0.0, 0.0, 1.25), 1.96, 0.58, 8, "Z", radius2=1.84), stone, col, 0.02),
        _p("LWT_BelFlangeBot", mp.bm_tube_ring((0.0, 0.0, 1.62), 1.08, 0.72, 0.22, 14, "Z"), brass, col, 0.0),
        _p("LWT_SiphonBell", mp.bm_cylinder((0.0, 0.0, 2.38), 0.90, 1.50, 14, "Z", radius2=0.82), copper, col, 0.0),
        _p("LWT_BelFlangeTop", mp.bm_tube_ring((0.0, 0.0, 3.16), 1.04, 0.68, 0.20, 14, "Z"), brass, col, 0.0),
        # Helical brass siphon coil inside single-walled M_FF_ClearCisternGlass lantern cage
        _p("LWT_SightCore", mp.bm_cylinder((0.0, 0.0, 4.00), 0.34, 1.50, 12, "Z"), cyan, col, 0.0),
        _p("LWT_SightHelix", mp.bm_coil_spring((0.0, 0.0, 4.00), 0.54, 0.055, 1.38, turns=3.5, steps_per_turn=14, wire_sides=6, axis="Z"), brass, col, 0.0),
        _p("LWT_SightGlass", mp.bm_open_cylinder((0.0, 0.0, 4.00), 0.76, 1.60, 16, "Z"), glass, col, 0.0, recalc_normals=False),
        _p("LWT_LanternCollar", mp.bm_tube_ring((0.0, 0.0, 4.82), 0.96, 0.62, 0.22, 14, "Z"), iron, col, 0.0),
        _p("LWT_Cupola", mp.bm_cylinder((0.0, 0.0, 5.30), 1.04, 0.78, 12, "Z", radius2=0.28), patina, col, 0.0),
        _p("LWT_CrownFinial", mp.bm_octa_crystal((0.0, 0.0, 5.95), 0.28, 0.62), gold, col, 0.0, smooth=False),
    ]
    # 8 corner basalt pilasters & iron anchor plates around plinth + 6 bell ribs + 4 Gothic lantern cage ribs
    pil_bm = bmesh.new()
    for k in range(8):
        th = math.radians(k * 45.0)
        mp._append_bm(pil_bm, mp.bm_box((1.95 * math.cos(th), 1.95 * math.sin(th), 0.78), (0.34, 0.34, 1.48), (0.0, 0.0, k * 45.0)))
    bmesh.ops.recalc_face_normals(pil_bm, faces=pil_bm.faces)
    parts.append(_p("LWT_Pilasters", pil_bm, stone, col, 0.015))

    cage_bm = bmesh.new()
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        rx, ry = 0.84 * math.cos(th), 0.84 * math.sin(th)
        mp._append_bm(cage_bm, mp.bm_box((rx, ry, 2.38), (0.14, 0.14, 1.48)))
        mp._append_bm(cage_bm, mp.bm_beam((rx, ry, 3.16), (rx * 0.96, ry * 0.96, 4.82), 0.12, 0.12))
    bmesh.ops.recalc_face_normals(cage_bm, faces=cage_bm.faces)
    parts.append(_p("LWT_IronCage", cage_bm, iron, col, 0.0))

    _add_pipe_collar_x(parts, "LWT_PipeOut", (1.00, 0.0, 3.75), +1.0, copper, brass, iron, void, col, neck_len=0.58, is_output=True)
    mp.add_handwheel_valve(parts, "LWT_Valve", (0.55, -0.78, 2.65), "-Y", 0.32, brass, iron, col)
    mp.add_pressure_gauge(parts, "LWT_Gauge", (0.0, -0.92, 2.65), "-Y", 0.28, brass, gold, iron, col)

    _check_budget("SM_FF_LeyWellTap", parts, limit=5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyWellTap",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_LeyWellTap_01", (0.0, 0.0, 2.35), (4.2, 4.2, 5.6))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((7.8, -8.5, 6.2)),
        target=Vector((0.0, 0.0, 2.5)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_LeyWellTap.blend",
        fbx_out=EXPORT_DIR / "SM_FF_LeyWellTap.fbx",
        icon_256=ICON_DIR / "T_Icon_LeyWellTap_256.png",
        icon_512=ICON_DIR / "T_Icon_LeyWellTap_512.png",
        cam_lens=44.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_LeyWellTap.png",
    )


# ---------------------------------------------------------------------------
# 6. SM_FF_RunedDeepBoreMk3 (Build_MinerMk3_C) + _Bit
# ---------------------------------------------------------------------------

def build_runed_deep_bore_mk3(skip_icons: bool = False) -> None:
    """
    Gilded Mithril & Basalt Siege-Cathedral Arcane Bore Derrick (Build_MinerMk3_C):
      - Output0=(0, -8.0, 1.0) -Y   - Power=(+1.391, -0.208, 17.985)   - Ind=(0, -7.648, 2.500)
      - Foot_01..04 at (2.23,-4.87,1.0), (2.23,0.03,1.0), (-2.21,0.03,1.0), (-2.23,-4.85,1.0)
      - Central bore clear (r >= 1.25m, Z=0.4..10.5m) for spinning FF_Anim_DeepBoreMk3Bit!
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, mahog, patina, violet, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_Mahogany"],
        m["M_FF_PatinaCopper"],
        m["MI_FF_AstralVioletGlow"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    foot_coords = [(2.23, -4.87, 1.0), (2.23, 0.03, 1.0), (-2.21, 0.03, 1.0), (-2.23, -4.85, 1.0)]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"DBM3_Foot_{idx:02d}", mp.bm_frustum(0.0, 1.55, 1.05, 1.05, 0.72, 0.72, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"DBM3_FootCap_{idx:02d}", mp.bm_box((fx, fy, 1.55), (1.35, 1.35, 0.34)), stone, col, 0.015))

    # 1. Fortified Stone Ore-Crusher Bastion & Vaulted Output Chute Viaduct (Y=-7.3..-0.6)
    parts.append(_p("DBM3_LowerCollar", mp.bm_tube_ring((0.0, 0.0, 0.95), 2.85, 1.52, 1.05, 16, "Z"), basalt, col, 0.0))
    parts.append(_p("DBM3_CollarRim", mp.bm_tube_ring((0.0, 0.0, 1.52), 2.55, 1.58, 0.24, 16, "Z"), brass, col, 0.0))
    parts.append(_p("DBM3_ChuteDeck", mp.bm_box((0.0, -4.00, 1.50), (3.40, 6.50, 1.85)), stone, col, 0.02))
    parts.append(_p("DBM3_ChuteSlant", mp.bm_beam((0.0, -0.75, 4.10), (0.0, -7.10, 1.65), 1.95, 0.75), iron, col, 0.015))
    mp.add_riveted_iron_strap(parts, "DBM3_ChuteStrap", (0.0, -4.15, 2.48), (3.55, 0.42, 0.32), iron, col, rivet_count=4, rivet_axis="X", rivet_face="+Z")
    mp.add_pressure_gauge(parts, "DBM3_BaseGauge", (1.76, -3.60, 2.15), "+X", 0.32, brass, gold, iron, col)
    t5_mach._add_belt_port_bay(parts, "DBM3_BeltOut", (0.0, -8.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)

    # 2. Exposed Brass Bevel-Gear Winch & Twin Spoked Flywheel Drive House (Z=4.45m, open center r>=1.25m)
    parts.append(_p("DBM3_WinchFrame", mp.bm_tube_ring((0.0, 0.0, 4.45), 2.05, 1.32, 1.10, 16, "Z"), brass, col, 0.0))
    parts.append(_p("DBM3_DriveRingGear", mp.bm_spur_gear((0.0, 0.0, 5.10), 1.95, 1.62, 1.34, 0.26, 16, "Z"), gold, col, 0.0))
    for sx in (-1.0, 1.0):
        parts.append(_p(f"DBM3_Flywheel_{sx:.0f}", mp.bm_spoked_wheel((sx * 2.12, 0.0, 4.45), "X", 1.15, 0.26, 0.36, 8, 0.08, 16), brass, col, 0.0))
        parts.append(_p(f"DBM3_HydPipe_{sx:.0f}", mp.bm_curved_pipe([(sx * 1.95, 0.0, 5.20), (sx * 2.20, -1.20, 3.60), (sx * 1.45, -2.80, 2.20)], 0.16, segs=10, collar_indices=[0, 2]), copper, col, 0.0))

    # 3. Heavy Riveted Siege Derrick Gantry + Recessed Rune-Stone Conduit Channels + 2 Catwalk Decks
    parts.append(_p("DBM3_DeckMid", mp.bm_box((0.0, 0.0, 6.20), (4.60, 4.60, 0.26)), mahog, col, 0.02))
    parts.append(_p("DBM3_DeckHigh", mp.bm_box((0.0, 0.0, 11.20), (3.85, 3.85, 0.24)), mahog, col, 0.02))
    dbm3_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    mp.add_catwalk_railing(
        parts, "DBM3_RailMid",
        [(+1.1, -2.2, 6.33), (-2.2, -2.2, 6.33), (-2.2, 2.2, 6.33), (2.2, 2.2, 6.33), (2.2, -1.1, 6.33)],
        iron, col, height=0.88, closed=False,
        ucx_out=dbm3_ucx_bmeshes, ucx_mesh_name="SM_FF_RunedDeepBoreMk3",
    )
    mp.add_catwalk_railing(
        parts, "DBM3_RailHigh",
        [(-1.82, -1.82, 11.32), (1.82, -1.82, 11.32), (1.82, 1.82, 11.32), (-1.82, 1.82, 11.32)],
        iron, col, height=0.84, closed=True,
        ucx_out=dbm3_ucx_bmeshes, ucx_mesh_name="SM_FF_RunedDeepBoreMk3",
    )

    channel_bm = bmesh.new()
    for sx in (-2.15, 2.15):
        for sy in (-2.15, 2.15):
            parts.append(_p(f"DBM3_Leg_{sx:.1f}_{sy:.1f}", mp.bm_beam((sx, sy, 1.20), (sx * 0.62, sy * 0.62, 16.00), 0.44, 0.44), mithril, col, 0.015))
            # Recessed iron U-channel housing holding glowing violet rune core (never bare floating neon sticks!)
            mp._append_bm(channel_bm, mp.bm_beam((sx * 1.07, sy * 1.07, 2.40), (sx * 0.68, sy * 0.68, 15.40), 0.24, 0.20))
            parts.append(_p(f"DBM3_LegRune_{sx:.1f}_{sy:.1f}", mp.bm_beam((sx * 1.11, sy * 1.11, 2.50), (sx * 0.72, sy * 0.72, 15.30), 0.11, 0.08), violet, col, 0.0, smooth=False))
    bmesh.ops.recalc_face_normals(channel_bm, faces=channel_bm.faces)
    parts.append(_p("DBM3_RuneChannels", channel_bm, iron, col, 0.0))

    for fx, fy, _fz in foot_coords:
        parts.append(_p(f"DBM3_FootTie_{fx:.2f}_{fy:.2f}", mp.bm_beam((fx, fy, 1.25), (fx * 0.45, max(-2.0, fy * 0.55), 1.45), 0.38, 0.38), iron, col, 0.01))

    brace_bm = bmesh.new()
    for z0, z1 in ((1.8, 6.2), (6.2, 11.2), (11.2, 15.6)):
        s0 = 1.0 - 0.38 * ((z0 - 1.2) / 14.8)
        s1 = 1.0 - 0.38 * ((z1 - 1.2) / 14.8)
        sides = [((-2.15, -2.15), (2.15, -2.15)), ((2.15, -2.15), (2.15, 2.15)), ((2.15, 2.15), (-2.15, 2.15)), ((-2.15, 2.15), (-2.15, -2.15))]
        for (ax, ay), (bx, by) in sides:
            mp._append_bm(brace_bm, mp.bm_beam((ax * s0, ay * s0, z0), (bx * s0, by * s0, z0), 0.24, 0.24))
            mp._append_bm(brace_bm, mp.bm_beam((ax * s0, ay * s0, z0), (bx * s1, by * s1, z1), 0.14, 0.14))
    bmesh.ops.recalc_face_normals(brace_bm, faces=brace_bm.faces)
    parts.append(_p("DBM3_LatticeBracing", brace_bm, iron, col, 0.0))

    # 4. Crown Gothic Belfry Cap-House (Z=15.6..19.2m) & Pulley Head
    parts.append(_p("DBM3_TopCollar", mp.bm_box((0.0, 0.0, 15.65), (3.30, 3.30, 0.44)), brass, col, 0.015))
    parts.append(_p("DBM3_CrownBox", mp.bm_box((0.0, 0.0, 16.70), (2.95, 2.95, 1.75)), basalt, col, 0.025))
    mp.add_mullioned_window(parts, "DBM3_CrownWinF", (0.0, -1.50, 16.75), 1.35, 1.05, 0.18, "-Y", mahog, iron, violet, col)
    parts.append(_p("DBM3_CrownRoof", mp.bm_frustum(17.55, 19.15, 1.95, 1.95, 0.32, 0.32), patina, col, 0.02))
    parts.append(_p("DBM3_CrownPulley", mp.bm_spoked_wheel((0.0, 0.0, 15.05), "X", 0.92, 0.22, 0.26, 6, 0.07, 14), gold, col, 0.0))
    parts.append(_p("DBM3_CrownBeacon", mp.bm_octa_crystal((0.0, 0.0, 19.55), 0.36, 0.78), violet, col, 0.0, smooth=False))

    # Power=(+1.391, -0.208, 17.985), Ind=(0, -7.648, 2.500), Ladder=(+2.50, -3.10, 0.48..8.48)
    t5_mach._add_power_truss(parts, "DBM3_Power", (1.391, -0.208, 17.985), 16.20, (0.80, -0.15, 16.80), iron, copper, brass, col)
    parts.append(_p("DBM3_IndPlinth", mp.bm_box((0.0, -7.76, 2.28), (0.86, 0.72, 0.26)), basalt, col, 0.015))
    parts.append(_p("DBM3_IndCap", mp.bm_box((0.0, -7.78, 2.42), (0.74, 0.62, 0.12)), iron, col, 0.01))
    parts.append(_p("DBM3_IndPad", mp.bm_box((0.0, -7.79, 2.49), (0.62, 0.52, 0.06)), gold, col, 0.01))

    lad_x, lad_y = 2.50, -3.10
    lad_z0, lad_z1 = 0.48, 8.40
    for sy_r in (-0.26, 0.26):
        parts.append(_p(f"DBM3_LadRail_{sy_r:.2f}", mp.bm_box((lad_x, lad_y + sy_r, 0.5 * (lad_z0 + lad_z1)), (0.09, 0.09, lad_z1 - lad_z0)), iron, col, 0.008))
    for ri in range(19):
        rz = lad_z0 + 0.25 + ri * 0.42
        parts.append(_p(f"DBM3_LadRung_{ri}", mp.bm_cylinder((lad_x, lad_y, rz), 0.032, 0.52, 8, "Y"), brass, col, 0.0))
    for bz, tx, ty in ((1.60, 1.65, -3.10), (3.80, 1.65, -3.10), (6.20, 1.95, -2.15), (8.20, 1.65, -1.65)):
        for sy_r in (-0.26, 0.26):
            parts.append(_p(f"DBM3_LadStrut_{bz:.1f}_{sy_r:.2f}", mp.bm_beam((lad_x - 0.04, lad_y + sy_r, bz), (tx, ty + sy_r * 0.5, bz), 0.09, 0.09), iron, col, 0.006))
    parts.append(_p("DBM3_LadWalkway", mp.bm_box((2.15, -2.65, 6.20), (0.85, 1.15, 0.22)), mahog, col, 0.015))

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_RunedDeepBoreMk3_01", (0.0, -3.5, 2.4), (5.2, 9.6, 4.8)),
        ("UCX_SM_FF_RunedDeepBoreMk3_DeckMid", (0.0, 0.0, 6.20), (4.60, 4.60, 0.26)),
        ("UCX_SM_FF_RunedDeepBoreMk3_ShaftMid", (0.0, 0.0, 8.76), (3.00, 3.00, 4.86)),
        ("UCX_SM_FF_RunedDeepBoreMk3_DeckHigh", (0.0, 0.0, 11.20), (3.85, 3.85, 0.24)),
        ("UCX_SM_FF_RunedDeepBoreMk3_Crown", (0.0, 0.0, 15.50), (3.40, 3.40, 8.30)),
    ]
    _check_budget("SM_FF_RunedDeepBoreMk3", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunedDeepBoreMk3",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=dbm3_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((18.0, -22.0, 15.0)),
        target=Vector((0.0, -2.5, 8.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_RunedDeepBoreMk3.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedDeepBoreMk3.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_RunedDeepBoreMk3_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_RunedDeepBoreMk3_512.png"),
        cam_lens=42.0,
        texels_per_meter=0.35,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_RunedDeepBoreMk3.png",
    )


def build_runed_deep_bore_mk3_bit() -> None:
    """Multi-flute helical mithril & astral-violet spinning auger drill bit (origin=(0,0,0))."""
    col, m = _setup_scene()
    mithril, gold, brass, violet = m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_Brass"], m["MI_FF_AstralVioletGlow"]
    parts = [
        _p("Bit_Shaft", mp.bm_cylinder((0.0, 0.0, 4.70), 0.36, 9.80, 12, "Z"), mithril, col, 0.0),
        _p("Bit_GearCollar", mp.bm_spur_gear((0.0, 0.0, 4.00), 1.05, 0.82, 0.36, 0.32, 12, "Z"), brass, col, 0.0),
        _p("Bit_UpperCollar", mp.bm_tube_ring((0.0, 0.0, 7.20), 0.72, 0.36, 0.42, 12, "Z"), gold, col, 0.0),
        _p("Bit_Cone", mp.bm_cylinder((0.0, 0.0, 0.75), 0.16, 1.85, 12, "Z", radius2=1.08), gold, col, 0.0),
        _p("Bit_HelixA", mp.bm_coil_spring((0.0, 0.0, 2.55), 0.76, 0.16, 4.80, turns=4.5, steps_per_turn=12, wire_sides=6, axis="Z"), gold, col, 0.0),
        _p("Bit_HelixB", mp.bm_coil_spring((0.0, 0.0, 2.55), 0.62, 0.12, 4.80, turns=-4.5, steps_per_turn=10, wire_sides=6, axis="Z"), mithril, col, 0.0),
        _p("Bit_TipGem", mp.bm_octa_crystal((0.0, 0.0, -0.15), 0.28, 0.64), violet, col, 0.0, smooth=False),
    ]
    _check_budget("SM_FF_RunedDeepBoreMk3_Bit", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunedDeepBoreMk3_Bit",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mithril,
        cam_loc=Vector((6.2, -6.5, 4.8)),
        target=Vector((0.0, 0.0, 3.2)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_RunedDeepBoreMk3_Bit.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedDeepBoreMk3_Bit.fbx",
        cam_lens=46.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_RunedDeepBoreMk3_Bit.png",
    )


# ---------------------------------------------------------------------------
# 7. SM_FF_RunicResonanceMonolith (Build_HadronCollider_C) + _Ring
# ---------------------------------------------------------------------------

def build_runic_resonance_monolith(skip_icons: bool = False) -> None:
    """
    Gothic Arcane Observatory Basilica & Smooth 27-Segment Runic Collider Loop (Build_HadronCollider_C):
      Proxy (1000, -200, 0) yaw=180deg -> ALL ports parented to proxy (mesh-local directly):
        - Input0=(-6,-9,1) -Y   - Input1=(-2,-9,1) -Y   - PipeIn=(+2,-9.9,1.75) -Y
        - Output0=(-4,+13.1,1) +Y   - Power=(-8.330, -6.749, 6.166)
        - ALL 13 Foot sockets (foot_01..foot_13) matching SM_HadronCollider_01!
        - MonolithRing attached at (-1.30, +2.00, 24.50) (R=4.90..6.20m) -> keep tower radius < 4.0m!
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, patina, mahog, violet, cyan, glass, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"],
        m["M_FF_PatinaCopper"],
        m["M_FF_Mahogany"],
        m["MI_FF_AstralVioletGlow"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # Exact all 13 leg sockets (UE -> Blender (+ux/100, -uy/100, +uz/100))
    foot_coords = [
        (-8.038, 2.200, 1.000),   # foot_01
        (-8.038, -5.552, 1.000),  # foot_02
        (-8.038, 9.934, 1.000),   # foot_03
        (5.304, 10.990, 1.000),   # foot_04
        (14.689, 10.990, 1.000),  # foot_05
        (24.627, 12.806, 1.000),  # foot_06
        (24.627, 5.574, 1.000),   # foot_07
        (16.790, 5.574, 1.000),   # foot_08
        (10.650, 2.643, 1.000),   # foot_09
        (18.933, -2.139, 1.000),  # foot_10
        (16.803, -5.828, 1.000),  # foot_11
        (8.516, -1.044, 1.000),   # foot_12
        (4.055, -5.546, 1.000),   # foot_13 (prevents "Surface is too uneven!")
    ]

    # 1. West Injection Basilica Hall (X [-8.2, +5.4], Y [-8.4, +12.4], keeping ports >=0.6m clear)
    parts.append(_p("RRM_HallPlinth", mp.bm_frustum(0.0, 2.05, 7.15, 10.45, 6.75, 10.05, cx=-1.30, cy=2.00), basalt, col, 0.03))
    parts.append(_p("RRM_HallBody", mp.bm_box((-1.30, 2.00, 4.95), (12.80, 19.60, 5.80)), stone, col, 0.025))
    parts.append(_p("RRM_HallCoping", mp.bm_box((-1.30, 2.00, 7.98), (13.40, 20.20, 0.48)), basalt, col, 0.02))
    # True Gabled Pitched Patinated-Copper Nave Roof + Slope-Matched Standing-Seam Ribs & Bargeboards
    parts.append(_p("RRM_NaveRoof", mp.bm_frustum(8.15, 11.15, 6.45, 9.85, 0.35, 9.65, cx=-1.30, cy=2.00), patina, col, 0.025))
    parts.append(_p("RRM_NaveRidge", mp.bm_box((-1.30, 2.00, 11.16), (0.72, 19.46, 0.22)), mahog, col, 0.012))
    parts.append(_p("RRM_RidgeGold", mp.bm_box((-1.30, 2.00, 11.34), (0.36, 19.60, 0.32)), gold, col, 0.015))
    for ey in (-7.65, 11.65):
        parts.append(_p(f"RRM_PeakClamp_{ey:.2f}", mp.bm_box((-1.30, ey, 11.24), (0.48, 0.36, 0.42)), iron, col, 0.01))
    roof_len = math.hypot(6.10, 3.00)
    roof_nx = 3.00 / roof_len
    roof_nz = 6.10 / roof_len
    for s_idx, s in enumerate((-1.0, 1.0)):
        for ry in (-7.40, -1.20, 5.20, 11.40):
            p_eave = (-1.30 + s * (6.45 + 0.05 * roof_nx), ry, 8.15 + 0.05 * roof_nz)
            p_ridge = (-1.30 + s * (0.35 + 0.05 * roof_nx), ry, 11.15 + 0.05 * roof_nz)
            parts.append(_p(f"RRM_RoofRib_{s_idx}_{ry:.2f}", mp.bm_beam(p_eave, p_ridge, 0.15, 0.14), iron, col, 0.0))
        for b_tag, y_eave, y_ridge in (("S", -7.82, -7.64), ("N", 11.82, 11.64)):
            p_eave = (-1.30 + s * (6.45 + 0.06 * roof_nx), y_eave, 8.15 + 0.06 * roof_nz)
            p_ridge = (-1.30 + s * (0.35 + 0.06 * roof_nx), y_ridge, 11.15 + 0.06 * roof_nz)
            parts.append(_p(f"RRM_Barge_{s_idx}_{b_tag}", mp.bm_beam(p_eave, p_ridge, 0.24, 0.24), mahog, col, 0.01))

    # Recessed Gothic Arched Lancet Windows + Stepped Buttress Pilasters & Twin East Collider Bulkhead Portals
    pil_bm = bmesh.new()
    arch_rrm_bm = bmesh.new()
    for wx, fa, ox, win_ys in (
        (-7.75, "-X", -0.05, (-4.30, 2.00, 8.30)),
        (5.15, "+X", 0.05, (2.00,)),
    ):
        for wy in win_ys:
            mp._append_bm(arch_rrm_bm, mp.bm_arched_alcove_frame((wx + ox, wy, 5.15), 2.20, 3.60, 0.40, 0.34, fa, 4))
            parts.append(_p(f"RRM_WinGlow_{wx:.1f}_{wy:.1f}", mp.bm_box((wx - ox * 0.4, wy, 5.05), (0.14, 1.75, 2.80)), violet, col, 0.0, smooth=False))
            mp._append_bm(pil_bm, mp.bm_box((wx + ox * 1.4, wy, 5.05), (0.12, 0.16, 3.00)))
        for by in (-7.40, -1.20, 5.20, 11.40):
            mp._append_bm(pil_bm, mp.bm_box((wx + ox * 1.5, by, 4.95), (0.85, 1.05, 6.10)))
            mp._append_bm(pil_bm, mp.bm_box((wx + ox * 1.5, by, 8.55), (0.95, 1.15, 0.72)))
    bmesh.ops.recalc_face_normals(arch_rrm_bm, faces=arch_rrm_bm.faces)
    bmesh.ops.recalc_face_normals(pil_bm, faces=pil_bm.faces)
    parts.append(_p("RRM_LancetArches", arch_rrm_bm, stone, col, 0.0))
    parts.append(_p("RRM_ButtressPilasters", pil_bm, basalt, col, 0.0))

    # Twin Mirror-Symmetric Gothic Stone-and-Brass Collider Bulkhead Portals on East Wall (Y = +8.30 & -4.30, Z = 5.05)
    for tag, py in (("N", 8.30), ("S", -4.30)):
        pz = 5.05
        parts.append(_p(f"RRM_Portal{tag}_Boss", mp.bm_box((5.25, py, pz), (0.58, 3.76, 4.90)), stone, col, 0.02))
        parts.append(_p(f"RRM_Portal{tag}_Lintel", mp.bm_box((5.42, py, 7.38), (0.64, 4.02, 0.36)), basalt, col, 0.015))
        parts.append(_p(f"RRM_Portal{tag}_Corbel", mp.bm_frustum(2.05, 3.85, 0.56, 1.35, 0.50, 1.05, cx=5.42, cy=py), basalt, col, 0.015))
        parts.append(_p(f"RRM_Portal{tag}_Arch", mp.bm_arched_alcove_frame((5.54, py, 5.08), 2.75, 3.65, 0.42, 0.34, "+X", 6), stone, col, 0.0))
        mp.add_pipe_port_void_disc(parts, f"RRM_Portal{tag}_Void", (5.50, py, pz), 1.46, "X", col, thickness=0.08, segments=16, mat_void=void)
        parts.append(_p(f"RRM_Portal{tag}_IronCollar", mp.bm_tube_ring((5.64, py, pz), 1.72, 1.18, 0.30, 16, "X"), iron, col, 0.0))
        parts.append(_p(f"RRM_Portal{tag}_GoldFlange", mp.bm_tube_ring((5.84, py, pz), 1.58, 1.15, 0.28, 16, "X"), gold, col, 0.0))
        parts.append(_p(f"RRM_Portal{tag}_TopHood", mp.bm_box((5.68, py, pz + 1.24), (0.68, 0.88, 0.78)), iron, col, 0.012))
        parts.append(_p(f"RRM_Portal{tag}_TopBezel", mp.bm_tube_ring((5.98, py, pz + 1.24), 0.42, 0.25, 0.16, 12, "X"), brass, col, 0.0))
        parts.append(_p(f"RRM_Portal{tag}_BotSocket", mp.bm_box((5.68, py, pz - 1.24), (0.62, 0.68, 0.54)), brass, col, 0.01))

    # 2. Tiered Gothic Observatory Belfry Tower over (-1.30, +2.00) (outer R<=3.7m at Z=24.5m -> clears MonolithRing R=4.90m!)
    # Monumental Cathedral Crossing Plinth sunk deep through the pitched gable roof down to Z=7.60m (zero roof gap!)
    parts.append(_p("RRM_TowerCrossingBase", mp.bm_cylinder((-1.30, 2.00, 9.65), 5.15, 4.10, 8, "Z", radius2=4.95), stone, col, 0.025))
    parts.append(_p("RRM_TowerBaseCollar", mp.bm_cylinder((-1.30, 2.00, 11.75), 5.12, 0.62, 8, "Z", radius2=4.88), basalt, col, 0.02))
    parts.append(_p("RRM_TowerBaseGilt", mp.bm_tube_ring((-1.30, 2.00, 12.06), 4.96, 4.48, 0.18, 16, "Z"), gold, col, 0.0))
    parts.append(_p("RRM_TowerDrum", mp.bm_cylinder((-1.30, 2.00, 14.65), 4.65, 5.50, 8, "Z", radius2=3.95), stone, col, 0.025))
    parts.append(_p("RRM_TowerMidCollar", mp.bm_tube_ring((-1.30, 2.00, 17.45), 4.35, 3.35, 0.55, 16, "Z"), basalt, col, 0.0))
    # Illuminated Glass Lantern Observatory Chamber (Z=17.7..22.6m) housing central glowing prism
    parts.append(_p("RRM_LanternPrism", mp.bm_octa_crystal((-1.30, 2.00, 20.10), 1.45, 4.20), cyan, col, 0.0, smooth=False))
    parts.append(_p("RRM_LanternGlass", mp.bm_open_cylinder((-1.30, 2.00, 20.15), 2.85, 4.80, 16, "Z"), glass, col, 0.0, recalc_normals=False))
    parts.append(_p("RRM_LanternCap", mp.bm_cylinder((-1.30, 2.00, 23.05), 3.45, 0.95, 8, "Z", radius2=2.85), basalt, col, 0.02))
    parts.append(_p("RRM_TowerSpire", mp.bm_cylinder((-1.30, 2.00, 26.85), 2.65, 6.80, 8, "Z", radius2=0.55), patina, col, 0.02))
    parts.append(_p("RRM_ApexCrystal", mp.bm_octa_crystal((-1.30, 2.00, 31.15), 0.72, 2.05), violet, col, 0.0, smooth=False))
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        cx, sy = -1.30 + 3.05 * math.cos(th), 2.00 + 3.05 * math.sin(th)
        parts.append(_p(f"RRM_LanternMul_{k}", mp.bm_beam((cx, sy, 17.55), (cx, sy, 22.70), 0.30, 0.30), iron, col, 0.012))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        bx, by = -1.30 + 4.88 * math.cos(th), 2.00 + 4.88 * math.sin(th)
        parts.append(_p(f"RRM_RibButtress_{k}", mp.bm_beam((bx, by, 7.80), (bx, by, 11.95), 0.92, 0.92), basalt, col, 0.015))
        parts.append(_p(f"RRM_Rib_{k}", mp.bm_beam((-1.30 + 4.75 * math.cos(th), 2.00 + 4.75 * math.sin(th), 11.65), (-1.30 + 3.35 * math.cos(th), 2.00 + 3.35 * math.sin(th), 23.20), 0.56, 0.56), gold, col, 0.015))

    # 3. All 4 Verified Basilica Logistics Bays + Solid Backing Vestibules
    parts.append(_p("RRM_BeltInVestibule", mp.bm_box((-4.00, -8.15, 1.25), (6.50, 1.10, 2.50)), stone, col, 0.015))
    t5_mach._add_belt_port_bay(parts, "RRM_BeltIn0", (-6.00, -9.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    t5_mach._add_belt_port_bay(parts, "RRM_BeltIn1", (-2.00, -9.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    parts.append(_p("RRM_PipePier", mp.bm_box((2.00, -8.80, 1.25), (1.75, 1.95, 2.50)), stone, col, 0.015))
    t5_mach._add_pipe_port_collar(parts, "RRM_PipeIn", (2.00, -9.90, 1.75), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=False)
    parts.append(_p("RRM_BeltOutVestibule", mp.bm_box((-4.00, 12.15, 1.25), (2.76, 1.15, 2.50)), stone, col, 0.015))
    t5_mach._add_belt_port_bay(parts, "RRM_BeltOut0", (-4.00, 13.10, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)

    # 4. Aligned 12-Point Perpendicular Runic Ley-Collider Loop & 8 Exterior Induction Yokes
    ctrl_loop = [
        ( 4.50,  8.30, 5.05),  # 0: North Portal bulkhead interior anchor
        ( 8.80,  8.38, 5.30),  # 1: Exterior Yoke 1 (NW straight)
        (14.80,  9.85, 7.05),  # 2: Exterior Yoke 2 (N-mid, beside foot_05)
        (21.20,  9.65, 8.60),  # 3: Exterior Yoke 3 (NE bend)
        (24.60,  5.55, 9.45),  # 4: Exterior Yoke 4 (East apex N, over foot_07)
        (24.10, -0.35, 8.90),  # 5: Exterior Yoke 5 (East apex S)
        (19.20, -4.35, 7.25),  # 6: Exterior Yoke 6 (SE bend, between foot_10 & foot_11)
        (13.60, -4.75, 5.95),  # 7: Exterior Yoke 7 (S-mid)
        ( 8.80, -4.33, 5.30),  # 8: Exterior Yoke 8 (SW straight)
        ( 4.50, -4.30, 5.05),  # 9: South Portal bulkhead interior anchor
        ( 0.80, -4.30, 5.05),  # 10: Basilica interior south bus (C++ VFX continuity)
        ( 0.80,  8.30, 5.05),  # 11: Basilica interior north bus (C++ VFX continuity)
    ]
    smooth_closed = _catmull_rom_closed(ctrl_loop, samples_per_seg=3)
    ext_loop = smooth_closed[:28]  # ctrl_loop[0] (X=4.50) -> ctrl_loop[9] (X=4.50), 27 exterior segments
    ext_yoke_indices = [3, 6, 9, 12, 15, 18, 21, 24]
    parts.append(_p("RRM_AcceleratorTrack", mp.bm_curved_pipe(ext_loop, 1.12, segs=12, collar_indices=ext_yoke_indices), copper, col, 0.0))
    core_pts = [(lx, ly, lz + 1.24) for (lx, ly, lz) in ext_loop]
    parts.append(_p("RRM_AcceleratorCore", mp.bm_curved_pipe(core_pts, 0.24, segs=10, collar_indices=[]), cyan, col, 0.0))
    rail_pts_in = [(lx, ly, lz - 1.24) for (lx, ly, lz) in ext_loop]
    parts.append(_p("RRM_AcceleratorRailLow", mp.bm_curved_pipe(rail_pts_in, 0.22, segs=8, collar_indices=[]), brass, col, 0.0))

    yoke_bm = bmesh.new()
    for idx in ext_yoke_indices:
        lx, ly, lz = ext_loop[idx]
        p_prev = Vector(ext_loop[idx - 1])
        p_next = Vector(ext_loop[idx + 1])
        t_vec = (p_next - p_prev).normalized()
        rot_m = Matrix.Translation(Vector((lx, ly, lz))) @ t_vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
        c_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), 1.85, 1.15, 0.62, 12, "Z")
        bmesh.ops.transform(c_bm, matrix=rot_m, verts=c_bm.verts)
        mp._append_bm(yoke_bm, c_bm)
    bmesh.ops.recalc_face_normals(yoke_bm, faces=yoke_bm.faces)
    parts.append(_p("RRM_InductionYokes", yoke_bm, gold, col, 0.0))

    # 5. Masonry Pier Foundations, Cradle Saddles & Courtyard Resonance Pylon anchored over ALL 13 Foot Sockets
    exterior_tube_pts = ext_loop[3:-3]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"RRM_FootPad_{idx:02d}", mp.bm_frustum(0.0, 1.35, 1.25, 1.25, 0.90, 0.90, cx=fx, cy=fy), stone, col, 0.02))
        parts.append(_p(f"RRM_FootCollar_{idx:02d}", mp.bm_box((fx, fy, 1.42), (1.75, 1.75, 0.28)), basalt, col, 0.015))
        if idx == 4:
            # NE Basilica Hall corner bastion tying foot_04 flush into the plinth/pilaster corner (no wall-piercing leg)
            parts.append(_p("RRM_CornerBastion_04", mp.bm_box((5.25, 11.05, 1.05), (1.35, 1.45, 2.10)), basalt, col, 0.015))
        elif idx == 9:
            # Central Courtyard Arcane Resonance Pylon bracing BOTH North & South collider arms symmetrically
            parts.append(_p("RRM_CourtyardPylon", mp.bm_cylinder((fx, fy, 3.025), 0.85, 3.25, 8, "Z", radius2=0.58), basalt, col, 0.015))
            parts.append(_p("RRM_CourtyardBezel", mp.bm_tube_ring((fx, fy, 4.72), 0.72, 0.42, 0.22, 12, "Z"), brass, col, 0.0))
            parts.append(_p("RRM_CourtyardCrystal", mp.bm_octa_crystal((fx, fy, 5.25), 0.42, 1.05), cyan, col, 0.0, smooth=False))
            near_n = min((pt for pt in exterior_tube_pts if pt[1] > 2.0), key=lambda pt: (pt[0] - fx) ** 2 + (pt[1] - fy) ** 2)
            near_s = min((pt for pt in exterior_tube_pts if pt[1] < 2.0), key=lambda pt: (pt[0] - fx) ** 2 + (pt[1] - fy) ** 2)
            for arm_tag, near in (("N", near_n), ("S", near_s)):
                parts.append(_p(f"RRM_CourtyardBrace_{arm_tag}", mp.bm_beam((fx, fy, 3.60), (near[0], near[1], near[2] - 1.15), 0.56, 0.56), iron, col, 0.0))
                parts.append(_p(f"RRM_CourtyardSaddle_{arm_tag}", mp.bm_box((near[0], near[1], near[2] - 1.15), (0.95, 0.95, 0.42)), iron, col, 0.0))
                parts.append(_p(f"RRM_CourtyardSaddleTrim_{arm_tag}", mp.bm_box((near[0], near[1], near[2] - 1.00), (1.10, 1.10, 0.16)), brass, col, 0.0))
        elif idx in (5, 6, 7, 8, 10, 11, 12):
            near = min(exterior_tube_pts, key=lambda pt: (pt[0] - fx) ** 2 + (pt[1] - fy) ** 2)
            shoulder_z = min(2.60, near[2] - 2.20)
            parts.append(_p(f"RRM_PierShoulder_{idx:02d}", mp.bm_frustum(1.40, shoulder_z, 0.72, 0.72, 0.58, 0.58, cx=fx, cy=fy), basalt, col, 0.015))
            parts.append(_p(f"RRM_PierCol_{idx:02d}", mp.bm_beam((fx, fy, shoulder_z - 0.15), (near[0], near[1], near[2] - 1.18), 0.68, 0.68), basalt, col, 0.01))
            parts.append(_p(f"RRM_PierSaddle_{idx:02d}", mp.bm_box((near[0], near[1], near[2] - 1.18), (0.95, 0.95, 0.44)), iron, col, 0.0))
            parts.append(_p(f"RRM_PierSaddleTrim_{idx:02d}", mp.bm_box((near[0], near[1], near[2] - 1.02), (1.10, 1.10, 0.16)), brass, col, 0.0))

    # 6. Power Pier (-8.330, -6.749, 6.166)
    parts.append(_p("RRM_PowerPier", mp.bm_frustum(0.0, 2.85, 0.95, 0.95, 0.65, 0.65, cx=-8.330, cy=-6.749), stone, col, 0.02))
    t5_mach._add_power_truss(parts, "RRM_Power", (-8.330, -6.749, 6.166), 2.75, (-5.80, -3.80, 5.20), iron, copper, brass, col)

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_RunicResonanceMonolith_01", (-1.3, 2.0, 4.2), (13.6, 21.2, 8.4)),
        ("UCX_SM_FF_RunicResonanceMonolith_02", (15.8, 2.8, 5.4), (20.4, 17.6, 10.8)),
    ]
    _check_budget("SM_FF_RunicResonanceMonolith", parts, limit=16000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunicResonanceMonolith",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((40.0, -42.0, 34.0)),
        target=Vector((6.5, 2.0, 10.5)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_RunicResonanceMonolith.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunicResonanceMonolith.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_RunicResonanceMonolith_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_RunicResonanceMonolith_512.png"),
        cam_lens=38.0,
        texels_per_meter=0.22,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_RunicResonanceMonolith.png",
    )


def build_runic_resonance_monolith_ring() -> None:
    """Spinning Astral-Violet & Sun-Gold Astrolabe Gyroscope Halo around the Observatory spire (origin=(0,0,0))."""
    col, m = _setup_scene()
    gold, mithril, brass, violet, cyan = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["MI_FF_AstralVioletGlow"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("RRMR_RingOut", mp.bm_torus_tilted((0.0, 0.0, 0.0), 6.25, 0.24, (24.0, -14.0, 0.0), 32, 8), gold, col, 0.0),
        _p("RRMR_RingMid", mp.bm_torus_tilted((0.0, 0.0, 0.0), 5.55, 0.18, (24.0, -14.0, 0.0), 28, 8), brass, col, 0.0),
        _p("RRMR_RingIn", mp.bm_torus_tilted((0.0, 0.0, 0.0), 4.90, 0.22, (-28.0, 18.0, 45.0), 28, 8), mithril, col, 0.0),
    ]
    rot_m = Euler((math.radians(24.0), math.radians(-14.0), 0.0), "XYZ").to_matrix()
    for k in range(8):
        th = math.radians(k * 45.0)
        p_out = rot_m @ Vector((6.25 * math.cos(th), 6.25 * math.sin(th), 0.0))
        p_mid = rot_m @ Vector((5.55 * math.cos(th), 5.55 * math.sin(th), 0.0))
        parts.append(_p(f"RRMR_Spoke_{k}", mp.bm_beam((p_mid.x, p_mid.y, p_mid.z), (p_out.x, p_out.y, p_out.z), 0.22, 0.18), brass, col, 0.01))
        gmat = violet if k % 2 == 0 else cyan
        parts.append(_p(f"RRMR_Gem_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.34, 0.80), gmat, col, 0.0, smooth=False))
    _check_budget("SM_FF_RunicResonanceMonolith_Ring", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunicResonanceMonolith_Ring",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mithril,
        cam_loc=Vector((12.0, -13.0, 7.5)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_RunicResonanceMonolith_Ring.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunicResonanceMonolith_Ring.fbx",
        cam_lens=44.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_RunicResonanceMonolith_Ring.png",
    )


def build_monolith_lightning_arc() -> None:
    """SM_FF_Monolith_LightningArc: Unit-X (0..1m) forked high-voltage arcane lightning bolt VFX."""
    col, m = _setup_scene()
    cyan = m["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    def _add_polyline(prefix: str, pts: list[tuple[float, float, float]], width_mid: float, width_tip: float) -> None:
        n_segs = len(pts) - 1
        for i in range(n_segs):
            p0 = Vector(pts[i])
            p1 = Vector(pts[i + 1])
            d = (p1 - p0)
            if d.length < 1e-5:
                continue
            dir_v = d.normalized()
            u = (i + 0.5) / float(n_segs)
            taper = math.sin(u * math.pi)
            w = width_tip + (width_mid - width_tip) * taper
            # Slight overlap at bends so sharp lightning corners never crack open
            ext = w * 0.45
            s0 = p0 - dir_v * (0.0 if i == 0 else ext)
            s1 = p1 + dir_v * (0.0 if i == n_segs - 1 else ext)
            parts.append(
                _p(
                    f"{prefix}_{i}",
                    mp.bm_beam(tuple(s0), tuple(s1), w, w),
                    cyan,
                    col,
                    bevel=0.0,
                    smooth=False,
                )
            )

    # Primary jagged bolt from X=0.0 -> X=1.0 (zero lateral offset at endpoints for exact anchoring)
    main_pts = [
        (0.00,  0.000,  0.000),
        (0.11,  0.048,  0.032),
        (0.21, -0.062,  0.068),
        (0.32,  0.084, -0.028),
        (0.43, -0.044, -0.076),
        (0.54,  0.078,  0.054),
        (0.66, -0.088,  0.022),
        (0.77,  0.056, -0.064),
        (0.88, -0.042,  0.036),
        (1.00,  0.000,  0.000),
    ]
    _add_polyline("Arc_Main", main_pts, width_mid=0.034, width_tip=0.018)

    # 3 forked high-voltage branches shooting off sharp bends
    branches = [
        ("Arc_ForkA", [main_pts[2], (0.29, -0.145, 0.135), (0.39, -0.180, 0.195)]),
        ("Arc_ForkB", [main_pts[5], (0.61,  0.165, 0.125), (0.70,  0.220, 0.085)]),
        ("Arc_ForkC", [main_pts[6], (0.72, -0.155, -0.065), (0.81, -0.195, -0.135)]),
    ]
    for name, bpts in branches:
        _add_polyline(name, bpts, width_mid=0.017, width_tip=0.010)

    # Secondary crackling leader arc bridging bends 1 -> 4 -> 7
    leader_pts = [
        main_pts[1],
        (0.27,  0.018, -0.052),
        main_pts[4],
        (0.60, -0.018,  0.078),
        main_pts[7],
    ]
    _add_polyline("Arc_Leader", leader_pts, width_mid=0.014, width_tip=0.010)

    _check_budget("SM_FF_Monolith_LightningArc", parts, limit=450)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_Monolith_LightningArc",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=cyan,
        cam_loc=Vector((0.50, -1.55, 0.65)),
        target=Vector((0.50, 0.0, 0.0)),
        lights=OWL_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_Monolith_LightningArc.blend",
        fbx_out=EXPORT_DIR / "SM_FF_Monolith_LightningArc.fbx",
        cam_lens=45.0,
        texels_per_meter=1.0,
        qa_out=QA_DIR / "QA_SM_FF_Monolith_LightningArc.png",
    )


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_MACH_DIR.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    skip_icons = "--skip-icons" in argv
    if "--only-railed" in argv:
        build_mana_core_reactor(skip_icons=skip_icons)
        build_ley_well_resonator(skip_icons=skip_icons)
        build_runed_deep_bore_mk3(skip_icons=skip_icons)
        return 0
    if "--only-reactor" in argv:
        build_mana_core_reactor(skip_icons=skip_icons)
        return 0
    if "--only-monolith" in argv:
        build_runic_resonance_monolith(skip_icons=skip_icons)
        return 0
    if "--only-monolith-vfx" in argv:
        build_monolith_lightning_arc()
        return 0
    if "--only-wave1-2" in argv:
        build_arcane_familiar_rookery()
        build_ley_well_resonator(skip_icons=skip_icons)
        build_ley_well_resonator_plunger()
        return 0

    build_mana_core_reactor(skip_icons=skip_icons)
    build_mana_core_reactor_ring()
    build_arcane_familiar_rookery()
    build_clockwork_owl_familiar()
    build_ley_well_resonator(skip_icons=skip_icons)
    build_ley_well_resonator_plunger()
    build_ley_well_tap()
    build_runed_deep_bore_mk3(skip_icons=skip_icons)
    build_runed_deep_bore_mk3_bit()
    build_runic_resonance_monolith(skip_icons=skip_icons)
    build_runic_resonance_monolith_ring()
    build_monolith_lightning_arc()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
