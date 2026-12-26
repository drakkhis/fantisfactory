#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 & Tier 7 Pipe-Network Steam Power Buildables:
  1. SM_FF_MithrilBoiler (Tier 6 - AFFBuildableMithrilBoiler, width matched to Mk.2 Turbine)
       - Envelope ~8.5m x 10.6m x 10.4m, 4 SOCKET_foot_01..04 at (+-3.60, +-4.30, 1.00)
       - Belt Fuel Input:  (-2.00, -5.10, 1.00)  -> UE (-200, +510, 100)
       - Pipe Water Input: (+2.00, -5.10, 1.75)  -> UE (+200, +510, 175)
       - Pipe Steam Out:   ( 0.00, +5.10, 1.75)  -> UE (   0, -510, 175)
  2. SM_FF_MithrilSteamTurbine_Body + SM_FF_MithrilSteamTurbine_Flywheel (Tier 6 - 600 MW)
       - Envelope ~8.4m x 10.0m x 8.2m, 4 SOCKET_foot_01..04 at (+-3.60, +-4.00, 1.00)
       - Pipe Steam In:    ( 0.00, -4.90, 1.75)  -> UE (   0, +490, 175)
       - Power Mast:       (+3.10, +3.90, 6.20)  -> UE (+310, -390, 620)
       - Flywheel Mount:   (-2.60, +0.20, 3.10)  -> UE (-260,  -20, 310), YZ plane Roll spin
  3. SM_FF_ArcaneBoiler (Tier 7 - AFFBuildableArcaneBoiler)
       - Envelope ~15.3m x 17.6m x 22.8m, 4 SOCKET_foot_01..04 at (+-6.40, +-6.80, 1.00)
       - Belt Fuel Input:    (-4.00, -8.60, 1.00)  -> UE (-400, +860, 100)
       - Pipe Water Input 0: (+4.00, -8.60, 1.75)  -> UE (+400, +860, 175)
       - Pipe Water Input 1: ( 0.00, -8.60, 1.75)  -> UE (   0, +860, 175)
       - Pipe Steam Out:     ( 0.00, +8.60, 1.75)  -> UE (   0, -860, 175)
  4. SM_FF_AstralSteamDynamo_Body + SM_FF_AstralSteamDynamo_Rotor (Tier 7 - 1,250 MW)
       - Envelope ~9.2m x 10.6m x 11.4m, 4 SOCKET_foot_01..04 at (+-3.80, +-4.30, 1.00)
       - Pipe Steam In:    ( 0.00, -5.10, 1.75)  -> UE (   0, +510, 175)
       - Power Mast:       (+3.40, +4.10, 7.60)  -> UE (+340, -410, 760)
       - Vertical Rotor:   ( 0.00, +0.10, 5.20)  -> UE (   0,  -10, 520), Z-axis Yaw spin
  5. T_Icon_SuperheatedSteam_{256,512} (Tier 6 RF_GAS Icon)

Strict rules:
  - 100% procedural Blender + ONLY existing cooked shared M_FF_*/MI_FF_* materials (0 new shaders).
  - <= 12,000 tris combined per machine.
  - Exports .blend, .fbx, composite 256/512px icons, and 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_t7_steam_power.py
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
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

T6_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "machines"
T6_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
T6_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
T6_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

T7_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "machines"
T7_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "meshes"
T7_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "icons"
T7_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"

SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

MITHRIL_BOILER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.60, -4.30, 1.00)),
    ("foot_02", (+3.60, -4.30, 1.00)),
    ("foot_03", (+3.60, +4.30, 1.00)),
    ("foot_04", (-3.60, +4.30, 1.00)),
]

MITHRIL_TURBINE_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.60, -4.00, 1.00)),
    ("foot_02", (+3.60, -4.00, 1.00)),
    ("foot_03", (+3.60, +4.00, 1.00)),
    ("foot_04", (-3.60, +4.00, 1.00)),
]
MITHRIL_FLYWHEEL_MOUNT = (-2.60, +0.20, 3.10)

ARCANE_BOILER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-6.40, -6.80, 1.00)),
    ("foot_02", (+6.40, -6.80, 1.00)),
    ("foot_03", (+6.40, +6.80, 1.00)),
    ("foot_04", (-6.40, +6.80, 1.00)),
]

ASTRAL_DYNAMO_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-6.40, -6.40, 1.00)),
    ("foot_02", (+6.40, -6.40, 1.00)),
    ("foot_03", (+6.40, +6.40, 1.00)),
    ("foot_04", (-6.40, +6.40, 1.00)),
]
ASTRAL_ROTOR_MOUNT = (0.00, +0.20, 9.60)

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((20.0, -21.0, 23.0)), 6800.0, 11.0),
    ("Studio_Fill_Light", Vector((-19.0, -14.0, 14.0)), 3000.0, 14.0),
    ("Studio_Rim_Light", Vector((-14.0, 20.0, 19.0)), 4000.0, 11.0),
]

MONUMENTAL_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -36.0, 38.0)), 22000.0, 18.0),
    ("Studio_Fill_Light", Vector((-32.0, -24.0, 24.0)), 9500.0, 22.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 32.0)), 13500.0, 18.0),
]

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.4)), 260.0, 1.8),
    ("Studio_Fill_Light", Vector((-2.4, -2.0, 2.0)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-1.6, 2.6, 2.8)), 165.0, 1.6),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=bevel_segments if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _check_budget(label: str, objs: list[bpy.types.Object], limit: int = 12000) -> int:
    exact_tris = 0
    for o in objs:
        if o.type != "MESH":
            continue
        o.data.calc_loop_triangles()
        exact_tris += len(o.data.loop_triangles)
    print(f"[BUDGET] {label}: {exact_tris} tris (limit={limit})")
    if exact_tris > limit:
        raise RuntimeError(f"{label} exceeds poly budget: {exact_tris} > {limit}")
    return exact_tris


def _add_high_pressure_pipe_port(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    collar_mat: bpy.types.Material,
    neck_mat: bpy.types.Material,
    ped_w: float = 1.42,
    is_output: bool = False,
) -> None:
    """Grounded pipe port pedestal + ribbed flange collar + proud bolster + M_FF_PortVoid bore disc (Input=Iron, Output=Brass)."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    flange_mat = mats["M_FF_Brass"] if is_output else iron
    px, py, pz = loc
    ym_ped = py - dir_y * 0.62
    ped_h = max(0.42, pz - 0.54)
    parts.append(_p(f"{prefix}_Pedestal", mp.bm_box((px, ym_ped, ped_h * 0.5), (ped_w, 0.64, ped_h)), basalt, col, 0.02))
    parts.append(_p(f"{prefix}_CradleBand", mp.bm_box((px, ym_ped, pz - 0.55), (ped_w + 0.14, 0.42, 0.24)), iron, col, 0.012))
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px, py - dir_y * 0.52, pz), 0.62, 0.76, 16, "Y"), neck_mat, col, 0.0, sharp_deg=45.0))
    parts.append(_p(f"{prefix}_FlangeRing", mp.bm_tube_ring((px, py - dir_y * 0.10, pz), 0.86, 0.55, 0.24, 16, "Y"), flange_mat, col, 0.006, sharp_deg=45.0))
    parts.append(_p(f"{prefix}_FlangeRim", mp.bm_tube_ring((px, py - dir_y * 0.28, pz), 0.76, 0.58, 0.16, 16, "Y"), flange_mat, col, 0.005, sharp_deg=45.0))
    mp.add_pipe_port_void_disc(
        parts,
        f"{prefix}_Void",
        (px, py - dir_y * 0.12, pz),
        radius=0.58,
        normal_axis="+Y" if dir_y > 0 else "-Y",
        col=col,
        thickness=0.04,
        segments=16,
        mat_void=mats["M_FF_PortVoid"],
    )


def _add_fuel_belt_hood(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    cheek_mat: bpy.types.Material,
    lintel_mat: bpy.types.Material,
    void_offset: float = 0.98,
) -> None:
    """belt input hood facing -Y extending cleanly past port plane with recessed M_FF_PortVoid."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    fx, fy, _fz = loc
    # Clear 1.88m width, bed at Z=0.94m, extending 14cm past port plane (fy - 0.14)
    yc = fy + 0.48
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((fx, yc, 0.45), (2.46, 1.24, 0.90)), basalt, col, 0.02))
    parts.append(_p(f"{prefix}_Bed", mp.bm_box((fx, yc, 0.94), (1.94, 1.26, 0.08)), iron, col, 0.008))
    for sx in (-1.0, 1.0):
        parts.append(_p(f"{prefix}_Cheek_{sx:+.0f}", mp.bm_box((fx + sx * 1.10, yc, 1.58), (0.30, 1.24, 1.28)), iron, col, 0.015))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((fx, yc, 2.28), (2.56, 1.30, 0.26)), iron, col, 0.014))
    mp.add_port_void_plane(
        parts,
        f"{prefix}_ThroatVoid",
        (fx, fy + void_offset, 1.56),
        1.88,
        1.10,
        "-Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )


def _oct_ring_frustum(z0: float, z1: float, r0: float, r1: float, rot_deg: float = 22.5, cx: float = 0.0, cy: float = 0.0) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bot, top = [], []
    for k in range(8):
        th = math.radians(rot_deg + k * 45.0)
        bot.append(bm.verts.new((cx + r0 * math.cos(th), cy + r0 * math.sin(th), z0)))
        top.append(bm.verts.new((cx + r1 * math.cos(th), cy + r1 * math.sin(th), z1)))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_octa_frame_arch(
    p0: tuple[float, float, float],
    p_mid: tuple[float, float, float],
    p1: tuple[float, float, float],
    w: float,
    d: float,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    mp._append_bm(bm, mp.bm_beam(p0, p_mid, w, d))
    mp._append_bm(bm, mp.bm_beam(p_mid, p1, w * 0.88, d * 0.88))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ===========================================================================
# 1. SM_FF_MithrilBoiler (Tier 6)
# ===========================================================================

def build_mithril_boiler(skip_icons: bool = False) -> None:
    """Mithril Watertube Boiler Mk.2 (SM_FF_MithrilBoiler, 8.5m x 10.6m x 10.4m — width matched to Mk.2 Turbine)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    ember = mats["M_FF_EmberGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    glass = mats["M_FF_ClearCisternGlass"]

    parts: list[bpy.types.Object] = []

    # 1. Corner Chamfered Piers matching Turbine width (8.50m clearance) + Dark-Basalt & Stone Firebox Base
    for sname, (fx, fy, _fz) in MITHRIL_BOILER_SOCKETS:
        sx = -1.0 if fx < 0.0 else 1.0
        px_p = sx * 3.80
        parts.append(_p(f"MB_Pier_{sname}", mp.bm_frustum(0.0, 2.96, 0.42, 0.60, 0.36, 0.50, cx=px_p, cy=fy), basalt, export_col, 0.02))
        parts.append(_p(f"MB_PierCap_{sname}", mp.bm_box((px_p, fy, 3.04), (0.86, 1.12, 0.22)), mithril, export_col, 0.015))
        parts.append(_p(f"MB_PierTrim_{sname}", mp.bm_box((px_p, fy, 1.48), (0.88, 1.24, 0.18)), gold, export_col, 0.012))

    parts.append(_p("MB_BasePlinth", mp.bm_box((0.0, 0.0, 0.52), (7.80, 9.10, 1.04)), basalt, export_col, 0.03))
    parts.append(_p("MB_FireboxBody", mp.bm_box((0.0, 0.15, 2.04), (6.90, 8.30, 2.02)), stone, export_col, 0.025))
    parts.append(_p("MB_CatwalkDeck", mp.bm_box((0.0, 0.0, 3.16), (7.86, 9.00, 0.24)), iron, export_col, 0.02))

    # Perimeter catwalk railings on left/right sides with open 4.08m center catwalk boarding gates
    mb_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    for sx in (-1.0, 1.0):
        mp.add_catwalk_railing(parts, f"MB_RailS_{sx:+.0f}", [(sx * 3.78, -4.35, 3.28), (sx * 3.78, -2.04, 3.28)], iron, export_col, height=0.88, closed=False, ucx_out=mb_ucx_bmeshes, ucx_mesh_name="SM_FF_MithrilBoiler")
        mp.add_catwalk_railing(parts, f"MB_RailN_{sx:+.0f}", [(sx * 3.78, +2.04, 3.28), (sx * 3.78, +4.35, 3.28)], iron, export_col, height=0.88, closed=False, ucx_out=mb_ucx_bmeshes, ucx_mesh_name="SM_FF_MithrilBoiler")

    # Recessed Side Hearth Fireboxes with proud iron grates & sun-gold mullions (zero Z-fighting!)
    for sx in (-1.0, 1.0):
        wx = sx * 3.45
        for fy in (-1.75, +1.55):
            parts.append(_p(f"MB_HearthSill_{sx:+.0f}_{fy:.1f}", mp.bm_box((wx + sx * 0.08, fy, 1.38), (0.34, 1.95, 0.24)), basalt, export_col, 0.012))
            parts.append(_p(f"MB_HearthFrame_{sx:+.0f}_{fy:.1f}", mp.bm_box((wx + sx * 0.06, fy, 2.02), (0.20, 1.80, 1.12)), iron, export_col, 0.012))
            parts.append(_p(f"MB_HearthEmber_{sx:+.0f}_{fy:.1f}", mp.bm_box((wx + sx * 0.18, fy, 2.02), (0.10, 1.42, 0.80)), ember, export_col, 0.004))
            for gy in (-0.42, 0.0, +0.42):
                parts.append(_p(f"MB_HearthBar_{sx:+.0f}_{fy:.1f}_{gy:.2f}", mp.bm_box((wx + sx * 0.27, fy + gy, 2.02), (0.08, 0.09, 0.90)), gold, export_col, 0.005))

    # 2. Ports: Belt Fuel In (-2.00, -5.10, 1.00), Water Pipe In (+2.00, -5.10, 1.75), Steam Pipe Out (0.00, +5.10, 1.75)
    _add_fuel_belt_hood(parts, "MB_FuelIn", (-2.00, -5.10, 1.00), mats, export_col, mithril, gold)
    parts.append(_p("MB_CoalHopper", mp.bm_frustum(2.38, 3.48, 1.12, 0.78, 0.80, 0.56, cx=-2.00, cy=-3.85), iron, export_col, 0.018))

    _add_high_pressure_pipe_port(parts, "MB_WaterIn", (+2.00, -5.10, 1.75), -1.0, mats, export_col, brass, copper, is_output=False)
    _add_high_pressure_pipe_port(parts, "MB_SteamOut", (0.00, +5.10, 1.75), +1.0, mats, export_col, gold, mithril, is_output=True)

    # Curved Copper Feedwater Riser from WaterIn up into Lower Mud Drum + Deck Grommet Collar
    parts.append(_p("MB_FeedDeckGrommet", mp.bm_cylinder((+1.90, -2.90, 3.30), 0.34, 0.16, 10, "Z"), brass, export_col, 0.0))
    parts.append(_p(
        "MB_FeedwaterPipe",
        mp.bm_curved_pipe(
            [(+2.00, -4.45, 1.75), (+2.00, -3.55, 2.35), (+1.85, -2.55, 3.65), (+1.35, -1.65, 4.35)],
            0.22,
            segs=10,
            collar_indices=[1, 2],
        ),
        copper,
        export_col,
        0.0,
        sharp_deg=45.0,
    ))
    mp.add_handwheel_valve(parts, "MB_FeedValve", (+2.38, -3.65, 2.45), "+X", 0.34, gold, brass, export_col)

    # 3. Widened Twin Stacked Riveted Mithril Watertube Pressure Drums (Mud Drum Z=4.45, Steam Drum Z=6.95)
    for sy in (-2.05, +0.20, +2.35):
        parts.append(_p(f"MB_Saddle_{sy:.2f}", mp.bm_box((0.0, sy, 3.72), (4.40, 0.54, 1.12)), iron, export_col, 0.018))
        # Structural A-frame cradle legs flanking upper drum
        for sx in (-1.0, 1.0):
            parts.append(_p(f"MB_Strut_{sy:.2f}_{sx:+.0f}", mp.bm_beam((sx * 2.50, sy, 3.28), (sx * 1.65, sy, 6.75), 0.24, 0.24), mithril, export_col, 0.012))

    # Lower Mud Drum
    parts.append(_p("MB_MudDrum", mp.bm_cylinder((0.0, +0.20, 4.45), 1.45, 6.10, 20, "Y"), mithril, export_col, 0.0, sharp_deg=45.0))
    for by in (-2.45, -0.75, +0.95, +2.65):
        parts.append(_p(f"MB_MudBand_{by:.2f}", mp.bm_tube_ring((0.0, by, 4.45), 1.56, 1.41, 0.22, 18, "Y"), brass, export_col, 0.0, sharp_deg=45.0))

    # Upper Steam Separation Drum
    parts.append(_p("MB_SteamDrum", mp.bm_cylinder((0.0, +0.15, 6.95), 1.76, 6.60, 22, "Y"), mithril, export_col, 0.0, sharp_deg=45.0))
    for by in (-2.75, -1.05, +0.65, +2.35, +3.20):
        parts.append(_p(f"MB_SteamBand_{by:.2f}", mp.bm_tube_ring((0.0, by, 6.95), 1.88, 1.72, 0.26, 20, "Y"), gold, export_col, 0.0, sharp_deg=45.0))

    # Domed Smokebox Doors Front & Rear + Center Wheel
    parts.append(_p("MB_FrontFaceRing", mp.bm_cylinder((0.0, -3.22, 6.95), 1.62, 0.30, 18, "Y"), iron, export_col, 0.008))
    parts.append(_p("MB_FrontFaceHub", mp.bm_cylinder((0.0, -3.40, 6.95), 0.72, 0.24, 14, "Y"), gold, export_col, 0.008))
    parts.append(_p("MB_DoorWheel", mp.bm_tube_ring((0.0, -3.56, 6.95), 0.44, 0.34, 0.08, 12, "Y"), brass, export_col, 0.0))
    parts.append(_p("MB_RearDome", mp.bm_cylinder((0.0, +3.55, 6.95), 1.62, 0.38, 18, "Y", radius2=1.14), iron, export_col, 0.008))

    # Diagonal External Watertube Riser Bundles linking Mud Drum -> Steam Drum on both flanks
    for sx in (-1.0, 1.0):
        for ty in (-1.65, -0.55, +0.55, +1.65):
            parts.append(_p(
                f"MB_WaterTube_{sx:+.0f}_{ty:.2f}",
                mp.bm_beam((sx * 1.32, ty, 4.75), (sx * 1.62, ty, 6.55), 0.19, 0.19),
                copper,
                export_col,
                0.008,
            ))

    # 4. External Sight-Glass Water Column (single-walled M_FF_ClearCisternGlass) + Front Pressure Gauge
    sg_x, sg_y = -2.02, -2.95
    parts.append(_p("MB_SightPipeTop", mp.bm_beam((-1.42, sg_y, 7.15), (sg_x, sg_y, 7.15), 0.16, 0.16), brass, export_col, 0.008))
    parts.append(_p("MB_SightPipeBot", mp.bm_beam((-1.32, sg_y, 4.65), (sg_x, sg_y, 4.65), 0.16, 0.16), brass, export_col, 0.008))
    parts.append(_p("MB_SightCapBot", mp.bm_cylinder((sg_x, sg_y, 4.78), 0.28, 0.26, 12, "Z"), gold, export_col, 0.008))
    parts.append(_p("MB_SightCapTop", mp.bm_cylinder((sg_x, sg_y, 7.02), 0.28, 0.26, 12, "Z"), gold, export_col, 0.008))
    parts.append(_p("MB_SightCoreGlow", mp.bm_cylinder((sg_x, sg_y, 5.72), 0.11, 1.75, 10, "Z"), gold_glow, export_col, 0.0))
    parts.append(_p(
        "MB_SightGlass",
        mp.bm_open_cylinder((sg_x, sg_y, 5.90), 0.23, 2.02, 16, "Z"),
        glass,
        export_col,
        bevel=0.0,
        smooth=True,
        sharp_deg=60.0,
        recalc_normals=False,
    ))

    mp.add_pressure_gauge(parts, "MB_Gauge", (-1.30, -3.48, 5.65), "-Y", 0.44, gold, gold_glow, iron, export_col)
    parts.append(_p("MB_GaugeStem", mp.bm_beam((-0.85, -2.95, 5.05), (-1.30, -3.35, 5.65), 0.13, 0.13), brass, export_col, 0.006))

    # 5. Superheater Steam Dome + Twin Chimneys + Rear Collector Manifold to SteamOut (0, +5.10, 1.75)
    parts.append(_p("MB_SuperDome", mp.bm_cylinder((0.0, +0.95, 8.85), 1.00, 1.05, 16, "Z"), brass, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("MB_SuperCap", mp.bm_cylinder((0.0, +0.95, 9.52), 1.02, 0.36, 16, "Z", radius2=0.54), gold, export_col, 0.0, sharp_deg=45.0))

    parts.append(_p(
        "MB_SteamCollector",
        mp.bm_curved_pipe(
            [(0.0, +0.95, 9.35), (0.0, +3.75, 9.05), (0.0, +4.35, 6.20), (0.0, +4.42, 1.75)],
            0.34,
            segs=12,
            collar_indices=[1, 2],
        ),
        mithril,
        export_col,
        0.0,
        sharp_deg=45.0,
    ))

    for sx in (-1.55, +1.55):
        parts.append(_p(f"MB_StackBase_{sx:+.0f}", mp.bm_cylinder((sx, -2.05, 8.05), 0.72, 1.35, 14, "Z", radius2=0.58), iron, export_col, 0.012))
        parts.append(_p(f"MB_StackPipe_{sx:+.0f}", mp.bm_cylinder((sx, -2.05, 9.40), 0.54, 1.70, 14, "Z", radius2=0.46), iron, export_col, 0.01))
        parts.append(_p(f"MB_StackBand_{sx:+.0f}", mp.bm_tube_ring((sx, -2.05, 9.26), 0.60, 0.48, 0.20, 14, "Z"), gold, export_col, 0.008))
        parts.append(_p(f"MB_StackCrown_{sx:+.0f}", mp.bm_tube_ring((sx, -2.05, 10.28), 0.66, 0.38, 0.24, 14, "Z"), brass, export_col, 0.01))
        parts.append(_p(f"MB_StackGlow_{sx:+.0f}", mp.bm_cylinder((sx, -2.05, 10.16), 0.36, 0.08, 10, "Z"), ember, export_col, 0.0))

    _check_budget("SM_FF_MithrilBoiler", parts, 12000)

    ucx_boxes = [
        ("UCX_SM_FF_MithrilBoiler_01", (0.0, 0.0, 1.64), (7.86, 9.00, 3.28)),
        ("UCX_SM_FF_MithrilBoiler_02", (0.0, 0.15, 5.75), (5.10, 7.20, 5.10)),
        ("UCX_SM_FF_MithrilBoiler_03", (0.0, -2.05, 8.95), (4.20, 1.65, 3.00)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MithrilBoiler",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=mb_ucx_bmeshes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((15.2, -16.4, 10.8)),
        target=Vector((0.0, -0.1, 4.6)),
        lights=MACHINE_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_MithrilBoiler.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_MithrilBoiler.fbx",
        icon_256=None if skip_icons else (T6_ICON_DIR / "T_Icon_MithrilBoiler_256.png"),
        icon_512=None if skip_icons else (T6_ICON_DIR / "T_Icon_MithrilBoiler_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=MITHRIL_BOILER_SOCKETS,
        qa_out=T6_QA_DIR / "QA_SM_FF_MithrilBoiler.png",
    )


# ===========================================================================
# 2. SM_FF_MithrilSteamTurbine_Body + Flywheel (Tier 6, 600 MW)
# ===========================================================================

def _make_mithril_turbine_body_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Corner Basalt/Mithril Piers over foot_01..04 + Stepped Bedplate
    for sname, (fx, fy, _fz) in MITHRIL_TURBINE_SOCKETS:
        parts.append(_p(f"MT_Pier_{sname}", mp.bm_frustum(0.0, 2.45, 0.62, 0.62, 0.48, 0.48, cx=fx, cy=fy), basalt, col, 0.025))
        parts.append(_p(f"MT_PierCap_{sname}", mp.bm_box((fx, fy, 2.54), (1.02, 1.02, 0.20)), gold, col, 0.012))

    parts.append(_p("MT_BasePlinth", mp.bm_box((0.0, 0.0, 0.48), (7.80, 8.70, 0.96)), basalt, col, 0.03))
    parts.append(_p("MT_UpperDeck", mp.bm_box((0.0, 0.0, 1.06), (7.35, 8.25, 0.24)), stone, col, 0.02))

    # Perimeter catwalk railings on right side with open 4.08m center boarding gate (clear of flywheel at X=-2.60 and power plinth at Y=+3.90)
    mp.add_catwalk_railing(
        parts,
        "MT_Rail_EastS",
        [(+3.52, -3.95, 1.18), (+3.52, -2.04, 1.18)],
        iron,
        col,
        height=0.86,
        closed=False,
        ucx_out=ucx_out,
        ucx_mesh_name="SM_FF_MithrilSteamTurbine_Body",
    )
    mp.add_catwalk_railing(
        parts,
        "MT_Rail_EastN",
        [(+3.52, +2.04, 1.18), (+3.52, +3.25, 1.18)],
        iron,
        col,
        height=0.86,
        closed=False,
        ucx_out=ucx_out,
        ucx_mesh_name="SM_FF_MithrilSteamTurbine_Body",
    )

    # 2. Front Steam Pipe Intake (0.00, -4.90, 1.75) -> Throttle Valve -> Crossover Steam Chest
    _add_high_pressure_pipe_port(parts, "MT_SteamIn", (0.00, -4.90, 1.75), -1.0, mats, col, gold, mithril, is_output=False)
    parts.append(_p("MT_ThrottlePed", mp.bm_box((0.00, -2.55, 1.38), (1.16, 1.16, 0.56)), iron, col, 0.015))
    parts.append(_p("MT_ThrottleBody", mp.bm_cylinder((0.00, -2.55, 1.85), 0.56, 1.10, 16, "Z"), brass, col, 0.008))
    parts.append(_p("MT_ThrottleInRun", mp.bm_cylinder((0.00, -3.48, 1.75), 0.42, 1.95, 14, "Y"), mithril, col, 0.0, sharp_deg=45.0))
    mp.add_handwheel_valve(parts, "MT_ThrottleWheel", (+0.78, -2.55, 1.85), "+X", 0.40, gold, brass, col)
    mp.add_pressure_gauge(parts, "MT_ThrottleGauge", (-0.64, -2.55, 2.15), "-X", 0.34, gold, gold_glow, iron, col)

    parts.append(_p(
        "MT_RiserPipe",
        mp.bm_curved_pipe(
            [(0.00, -2.55, 2.30), (0.00, -2.55, 4.15), (0.00, -1.55, 4.30), (0.00, -0.85, 4.25)],
            0.34,
            segs=12,
            collar_indices=[1, 2],
        ),
        brass,
        col,
        0.0,
        sharp_deg=45.0,
    ))
    parts.append(_p("MT_SteamChest", mp.bm_box((0.00, -0.92, 4.15), (0.86, 0.88, 0.86)), gold, col, 0.015))

    # 3. Compound Multi-Stage Horizontal Turbine Barrel along X (Y=+0.20, Z=3.10)
    ax_y, ax_z = +0.20, 3.10
    # Low-pressure riveted Mithril scroll casing (-1.75 .. +0.35) + High-pressure brass stage (+0.35 .. +1.70)
    parts.append(_p("MT_LPCasing", mp.bm_cylinder((-0.65, ax_y, ax_z), 1.85, 2.25, 22, "X"), mithril, col, 0.0, sharp_deg=45.0))
    for rx in (-1.55, -0.65, +0.25):
        parts.append(_p(f"MT_LPRib_{rx:.2f}", mp.bm_tube_ring((rx, ax_y, ax_z), 1.98, 1.78, 0.22, 20, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_HPCasing", mp.bm_cylinder((+1.00, ax_y, ax_z), 1.32, 1.35, 20, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_HPBand", mp.bm_tube_ring((+1.00, ax_y, ax_z), 1.44, 1.28, 0.22, 18, "X"), gold, col, 0.0, sharp_deg=45.0))

    # Overhead twin copper/brass crossover pipes between HP & LP shells
    for cy_off in (-0.52, +0.52):
        parts.append(_p(
            f"MT_Crossover_{cy_off:+.2f}",
            mp.bm_curved_pipe(
                [(+1.05, ax_y + cy_off, ax_z + 1.20), (+0.65, ax_y + cy_off, ax_z + 2.25), (-0.45, ax_y + cy_off, ax_z + 2.30), (-0.75, ax_y + cy_off, ax_z + 1.70)],
                0.20,
                segs=10,
                collar_indices=[1, 2],
            ),
            copper,
            col,
            0.0,
            sharp_deg=45.0,
        ))

    # Dynamo Stator Hall on +X end (X = +1.75 .. +3.40) with proud commutator louvers & Sun-Gold glow ring
    parts.append(_p("MT_DynamoShell", mp.bm_cylinder((+2.50, ax_y, ax_z), 1.48, 1.65, 20, "X"), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_DynamoBands", mp.bm_tube_ring((+2.50, ax_y, ax_z), 1.56, 1.44, 0.28, 18, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_DynamoCopperBand", mp.bm_tube_ring((+2.05, ax_y, ax_z), 1.53, 1.42, 0.34, 18, "X"), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_DynamoCoreGlow", mp.bm_tube_ring((+3.30, ax_y, ax_z), 1.12, 0.72, 0.14, 16, "X"), gold_glow, col, 0.0))
    parts.append(_p("MT_DynamoEndRim", mp.bm_tube_ring((+3.34, ax_y, ax_z), 1.42, 1.12, 0.16, 16, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_DynamoEndHub", mp.bm_cylinder((+3.36, ax_y, ax_z), 0.72, 0.22, 14, "X", radius2=0.46), mithril, col, 0.0, sharp_deg=45.0))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        ry, rz = ax_y + 0.92 * math.cos(ang), ax_z + 0.92 * math.sin(ang)
        parts.append(_p(f"MT_DynamoGrilleBar_{k}", mp.bm_box((+3.36, ry, rz), (0.08, 0.44, 0.08), (k * 90.0 + 45.0, 0.0, 0.0)), iron, col, 0.0))
    # Centrifugal Flyball Governor Dome atop Riser Shoulder
    parts.append(_p("MT_GovNeck", mp.bm_cylinder((0.00, -2.55, 4.65), 0.26, 0.56, 12, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_GovDome", mp.bm_cylinder((0.00, -2.55, 5.08), 0.42, 0.38, 14, "Z", radius2=0.16), gold, col, 0.0, sharp_deg=45.0))

    parts.append(_p("MT_Cradle_LP", mp.bm_box((-0.65, ax_y, 1.42), (1.92, 2.55, 0.62)), basalt, col, 0.02))
    parts.append(_p("MT_Cradle_Dyn", mp.bm_box((+2.50, ax_y, 1.48), (1.42, 2.10, 0.74)), basalt, col, 0.02))

    # Exposed Steel Drive Shaft through Flywheel Mount (-2.60, +0.20, 3.10) to outboard bearing at X = -3.45
    parts.append(_p("MT_DriveShaft", mp.bm_cylinder((-2.50, ax_y, ax_z), 0.28, 2.25, 14, "X"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_OutboardPier", mp.bm_box((-3.45, ax_y, 2.02), (0.64, 1.45, 1.75)), stone, col, 0.02))
    parts.append(_p("MT_OutboardBearing", mp.bm_cylinder((-3.45, ax_y, ax_z), 0.46, 0.62, 12, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("MT_InboardBearing", mp.bm_cylinder((-1.78, ax_y, ax_z), 0.50, 0.44, 12, "X"), gold, col, 0.0, sharp_deg=45.0))

    # Twin Stepped Condenser Stacks behind turbine barrel (Z = 1.2 .. 8.0m)
    for sx in (-1.05, +0.85):
        parts.append(_p(f"MT_CondBase_{sx:+.2f}", mp.bm_frustum(1.12, 3.65, 0.88, 0.88, 0.64, 0.64, cx=sx, cy=+2.65), basalt, col, 0.02))
        parts.append(_p(f"MT_CondNeckCollar_{sx:+.2f}", mp.bm_box((sx, +2.65, 3.74), (1.44, 1.44, 0.22)), brass, col, 0.012))
        parts.append(_p(f"MT_CondPipe_{sx:+.2f}", mp.bm_cylinder((sx, +2.65, 5.75), 0.58, 3.60, 14, "Z", radius2=0.48), mithril, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"MT_CondMidBand_{sx:+.2f}", mp.bm_tube_ring((sx, +2.65, 5.85), 0.60, 0.50, 0.20, 14, "Z"), gold, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"MT_CondCrown_{sx:+.2f}", mp.bm_tube_ring((sx, +2.65, 7.68), 0.72, 0.42, 0.28, 14, "Z"), gold, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"MT_CondArc_{sx:+.2f}", mp.bm_beam((sx * 0.65, ax_y, ax_z + 1.35), (sx, +2.65, 3.85), 0.54, 0.54), brass, col, 0.012))

    # 4. Grounded Mithril & Gold Power Mast (+3.10, +3.90, 6.20)
    px, py, pz = +3.10, +3.90, 6.20
    parts.append(_p("MT_PowPlinth", mp.bm_frustum(0.0, 1.80, 0.58, 0.58, 0.44, 0.44, cx=px, cy=py), basalt, col, 0.02))
    parts.append(_p("MT_PowMast", mp.bm_box((px, py, 3.75), (0.36, 0.36, 4.30)), mithril, col, 0.015))
    parts.append(_p("MT_PowBrace", mp.bm_beam((+2.50, +1.30, 3.10), (px, py, 3.45), 0.24, 0.24), iron, col, 0.012))
    parts.append(_p("MT_PowCollar", mp.bm_box((px, py, pz - 0.34), (0.58, 0.58, 0.16)), gold, col, 0.01))
    parts.append(_p("MT_PowInsulator", mp.bm_cylinder((px, py, pz - 0.14), 0.26, 0.26, 12, "Z"), gold_glow, col, 0.0))
    parts.append(_p("MT_PowTerminal", mp.bm_cylinder((px, py, pz + 0.06), 0.16, 0.24, 10, "Z"), gold, col, 0.0))

    return parts


def _make_mithril_turbine_flywheel_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_MithrilSteamTurbine_Flywheel centered at (0,0,0), sweeping YZ plane around X."""
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("MFT_WheelCore", mp.bm_spoked_wheel((0.0, 0.0, 0.0), "X", 2.04, 0.36, 0.48, spoke_count=8, spoke_r=0.08, segs=18), mithril, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("MFT_GoldTire", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.10, 1.94, 0.26, 18, "X"), gold, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("MFT_BrassInnerRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.48, 1.38, 0.18, 16, "X"), brass, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("MFT_CounterWeight", mp.bm_box((0.0, 0.0, -1.32), (0.30, 0.92, 0.48)), iron, col, bevel=0.012))
    parts.append(_p("MFT_CrankPin", mp.bm_cylinder((-0.24, +0.96, 0.0), 0.18, 0.30, 12, "X"), gold, col, bevel=0.0, sharp_deg=45.0))
    return parts


def build_mithril_turbine(skip_icons: bool = False) -> None:
    """Mithril Compound Turbine (Body + Flywheel, 600 MW)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_body = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mt_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    body_parts = _make_mithril_turbine_body_parts(mats, col_body, ucx_out=mt_ucx_bmeshes)
    body_tris = _check_budget("SM_FF_MithrilSteamTurbine_Body", body_parts, 10000)

    ucx_body = [
        ("UCX_SM_FF_MithrilSteamTurbine_Body_01", (0.0, 0.0, 0.59), (7.80, 8.70, 1.18)),
        ("UCX_SM_FF_MithrilSteamTurbine_Body_02", (0.0, +0.40, 3.54), (6.00, 5.00, 4.72)),
        ("UCX_SM_FF_MithrilSteamTurbine_Body_03", (+3.10, +3.90, 3.10), (0.95, 0.95, 6.20)),
        ("UCX_SM_FF_MithrilSteamTurbine_Body_Crown", (0.0, +0.45, 6.95), (3.40, 3.80, 1.75)),
    ]
    cam_loc = Vector((14.6, -15.2, 10.2))
    target = Vector((-0.1, 0.0, 3.5))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MithrilSteamTurbine_Body",
        parts=body_parts,
        ucx_boxes=ucx_body,
        ucx_bmeshes=mt_ucx_bmeshes,
        export_col=col_body,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_MithrilSteamTurbine_Body.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_MithrilSteamTurbine_Body.fbx",
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=MITHRIL_TURBINE_SOCKETS,
    )

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_fly = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    fly_parts = _make_mithril_turbine_flywheel_parts(mats, col_fly)
    fly_tris = _check_budget("SM_FF_MithrilSteamTurbine_Flywheel", fly_parts, 4000)
    if body_tris + fly_tris > 12000:
        raise RuntimeError(f"Mithril Turbine combined tris exceed 12k: {body_tris + fly_tris}")
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MithrilSteamTurbine_Flywheel",
        parts=fly_parts,
        ucx_boxes=[],
        export_col=col_fly,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((5.8, -5.8, 3.0)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_MithrilSteamTurbine_Flywheel.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_MithrilSteamTurbine_Flywheel.fbx",
        cam_lens=42.0,
        texels_per_meter=0.50,
    )

    # Composite scene for icon + QA strip + Cycles lookdev
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_mithril_turbine_body_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.38, True)
        mp.apply_weighted_normals(o)
        o.name = f"SM_Comp_Body_{o.name}"
    for o in _make_mithril_turbine_flywheel_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.50, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(18.0)
        o.location = MITHRIL_FLYWHEEL_MOUNT
        o.name = f"SM_Comp_Fly_{o.name}"

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MACHINE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Composite_MithrilSteamTurbine.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    if not skip_icons:
        toolkit.cmd_render_icon(comp_blend, T6_ICON_DIR / "T_Icon_MithrilSteamTurbine_256.png", T6_ICON_DIR / "T_Icon_MithrilSteamTurbine_512.png")
    mp.render_qa_sheet(comp_blend, T6_QA_DIR / "QA_SM_FF_MithrilSteamTurbine.png", cam_loc, target, cam_lens=40.0)


# ===========================================================================
# 3. SM_FF_ArcaneBoiler (Tier 7 — Monumental Cathedral Furnace-Citadel & Tri-Vessel Basilica)
# ===========================================================================

def _build_arcane_boiler_bastions_and_hearths(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    gold = mats["M_FF_SunGold"]
    ember = mats["M_FF_EmberGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]

    # 4 Colossal Stepped Corner Bastions centered directly above foot_01..04 ((±6.40, ±6.80, 1.00))
    for sname, (fx, fy, _fz) in ARCANE_BOILER_SOCKETS:
        parts.append(_p(f"AB_BastionFoot_{sname}", mp.bm_frustum(0.0, 1.65, 1.08, 1.08, 0.96, 0.96, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"AB_BastionShaft_{sname}", _oct_ring_frustum(1.62, 4.35, 1.04, 0.88, cx=fx, cy=fy), basalt, col, 0.0))
        parts.append(_p(f"AB_BastionCollar_{sname}", mp.bm_box((fx, fy, 4.46), (1.76, 1.76, 0.28)), gold, col, 0.012))
        parts.append(_p(f"AB_BastionFinial_{sname}", mp.bm_frustum(4.60, 5.15, 0.52, 0.52, 0.22, 0.22, cx=fx, cy=fy), mithril, col, 0.0))
        # Proud diagonal ward rune plaque facing outward from corner
        sx = -1.0 if fx < 0.0 else 1.0
        sy = -1.0 if fy < 0.0 else 1.0
        diag = math.degrees(math.atan2(sy, sx))
        px, py = fx + sx * 0.74, fy + sy * 0.74
        parts.append(_p(f"AB_BastionRuneFrame_{sname}", mp.bm_box((px, py, 2.85), (0.22, 0.62, 1.48), (0.0, 0.0, diag)), iron, col, 0.0))
        parts.append(_p(f"AB_BastionRuneGlow_{sname}", mp.bm_box((px + sx * 0.11, py + sy * 0.11, 2.85), (0.08, 0.36, 1.12), (0.0, 0.0, diag)), violet, col, 0.0))

    # Multi-stepped Citadel Furnace Platform & Heavy Mithril Catwalk Deck (Z = 0.0..4.35 m)
    parts.append(_p("AB_PlinthLower", mp.bm_box((0.0, 0.0, 0.78), (14.40, 15.60, 1.56)), basalt, col, 0.025))
    parts.append(_p("AB_PlinthBeltTrim", mp.bm_box((0.0, 0.0, 1.62), (13.30, 14.35, 0.24)), gold, col, 0.0))
    parts.append(_p("AB_FireboxGallery", mp.bm_box((0.0, 0.0, 2.95), (12.80, 13.80, 2.55)), stone, col, 0.02))
    parts.append(_p("AB_CatwalkDeck", mp.bm_box((0.0, 0.0, 4.30), (13.80, 14.80, 0.32)), iron, col, 0.018))

    # Perimeter Wrought-Iron Catwalk Handrails along East/West galleries with open 4.08m center boarding gates
    for sx in (-1.0, 1.0):
        mp.add_catwalk_railing(parts, f"AB_SideRailS_{sx:+.0f}", [(sx * 6.72, -5.30, 4.46), (sx * 6.72, -2.04, 4.46)], iron, col, height=0.96, closed=False, ucx_out=ucx_out, ucx_mesh_name="SM_FF_ArcaneBoiler")
        mp.add_catwalk_railing(parts, f"AB_SideRailN_{sx:+.0f}", [(sx * 6.72, +2.04, 4.46), (sx * 6.72, +5.30, 4.46)], iron, col, height=0.96, closed=False, ucx_out=ucx_out, ucx_mesh_name="SM_FF_ArcaneBoiler")
        mp.add_catwalk_railing(
            parts,
            f"AB_FrontRail_{sx:+.0f}",
            [(sx * 2.85, -7.22, 4.46), (sx * 2.04, -7.22, 4.46)],
            iron,
            col,
            height=0.96,
            closed=False,
            ucx_out=ucx_out,
            ucx_mesh_name="SM_FF_ArcaneBoiler",
        )

    # 6 Blazing Gothic Furnace Firebox Bays (3 per side along X = ±6.40, ember 6cm proud of frame -> never buried!)
    for sx in (-1.0, 1.0):
        wx = sx * 6.40
        for fy in (-3.20, 0.0, +3.20):
            parts.append(_p(f"AB_HearthSill_{sx:+.0f}_{fy:+.0f}", mp.bm_box((wx + sx * 0.14, fy, 1.88), (0.42, 2.25, 0.26)), basalt, col, 0.0))
            parts.append(_p(f"AB_HearthArch_{sx:+.0f}_{fy:+.0f}", mp.bm_box((wx + sx * 0.08, fy, 2.75), (0.24, 2.08, 1.54)), iron, col, 0.0))
            parts.append(_p(f"AB_HearthLintel_{sx:+.0f}_{fy:+.0f}", mp.bm_box((wx + sx * 0.18, fy, 3.60), (0.36, 2.24, 0.24)), gold, col, 0.0))
            # Ember glow box outer face = wx + 0.27 (7cm proud of stone wall and 7cm proud of frame backing!)
            parts.append(_p(f"AB_HearthEmber_{sx:+.0f}_{fy:+.0f}", mp.bm_box((wx + sx * 0.21, fy, 2.72), (0.12, 1.68, 1.22)), ember, col, 0.0))
            for gy in (-0.48, 0.0, +0.48):
                parts.append(_p(f"AB_HearthBar_{sx:+.0f}_{fy:+.0f}_{gy:+.2f}", mp.bm_box((wx + sx * 0.31, fy + gy, 2.72), (0.08, 0.10, 1.28)), gold, col, 0.0))


def build_arcane_boiler(skip_icons: bool = False) -> None:
    """Runic Aether-Core Boiler Mk.3 (SM_FF_ArcaneBoiler, 15.2m x 17.6m x 22.6m Cathedral Furnace-Citadel)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    glass = mats["M_FF_ClearCisternGlass"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Citadel Bastions, Gallery Deck & 6 Blazing Fireboxes (Z = 0.0..5.15 m)
    ab_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    _build_arcane_boiler_bastions_and_hearths(parts, mats, export_col, ucx_out=ab_ucx_bmeshes)

    # 2. Ports: Fuel Belt (-4.00, -8.60, 1.00), Dual Water Pipes (+4.00 & 0.00, -8.60, 1.75), Steam Out (0.00, +8.60, 1.75)
    _add_fuel_belt_hood(parts, "AB_FuelIn", (-4.00, -8.60, 1.00), mats, export_col, mithril, gold, void_offset=0.68)
    parts.append(_p("AB_HopperPlinth", mp.bm_box((-4.00, -7.15, 2.95), (2.20, 1.85, 1.35)), iron, export_col, 0.0))
    parts.append(_p("AB_HopperCup", mp.bm_frustum(3.60, 5.45, 1.28, 1.08, 0.88, 0.72, cx=-4.00, cy=-6.85), mithril, export_col, 0.0))
    parts.append(_p("AB_HopperRim", mp.bm_box((-4.00, -6.85, 5.56), (2.05, 1.72, 0.24)), gold, export_col, 0.0))
    parts.append(_p("AB_HopperChute", mp.bm_beam((-4.00, -6.20, 4.95), (-4.00, -4.60, 4.45), 0.78, 0.68), iron, export_col, 0.0))

    _add_high_pressure_pipe_port(parts, "AB_WaterIn", (+4.00, -8.60, 1.75), -1.0, mats, export_col, gold, mithril, ped_w=1.65, is_output=False)
    _add_high_pressure_pipe_port(parts, "AB_WaterIn2", (0.00, -8.60, 1.75), -1.0, mats, export_col, gold, mithril, ped_w=1.65, is_output=False)
    _add_high_pressure_pipe_port(parts, "AB_SteamOut", (0.00, +8.60, 1.75), +1.0, mats, export_col, gold, mithril, ped_w=1.80, is_output=True)

    # Dual-intake water distribution manifold + Clean Over-Deck Copper Risers (zero wall/gauge clipping!)
    parts.append(_p("AB_WaterValveChest", mp.bm_box((+4.00, -7.30, 1.85), (1.42, 1.28, 1.10)), brass, export_col, 0.012))
    mp.add_handwheel_valve(parts, "AB_WaterValve", (+4.88, -7.30, 1.85), "+X", 0.44, gold, brass, export_col)
    parts.append(_p("AB_WaterValveChest2", mp.bm_box((0.00, -7.30, 1.85), (1.42, 1.28, 1.10)), brass, export_col, 0.0))
    mp.add_handwheel_valve(parts, "AB_WaterValve2", (-0.88, -7.30, 1.85), "-X", 0.44, gold, brass, export_col)
    # Horizontal balance header joining WaterIn2 (0.00) and WaterIn (+4.00) cleanly across front intake gallery
    parts.append(_p("AB_WaterHeaderPipe", mp.bm_cylinder((+2.00, -7.30, 1.85), 0.24, 2.75, 8, "X"), copper, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_WaterHeaderCollar", mp.bm_tube_ring((+2.00, -7.30, 1.85), 0.34, 0.22, 0.24, 8, "X"), gold, export_col, 0.0, sharp_deg=45.0))
    # Primary + Secondary copper risers feeding twin flanking drums via unified upper manifold
    parts.append(_p("AB_WaterTrunkPipe", mp.bm_cylinder((+4.00, -7.15, 3.55), 0.26, 2.95, 10, "Z"), copper, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_WaterSplitterBox", mp.bm_box((+4.00, -7.00, 4.95), (0.85, 0.85, 0.72)), gold, export_col, 0.0))
    parts.append(_p("AB_WaterRiser2", mp.bm_curved_pipe(
        [(0.00, -7.20, 2.25), (0.00, -7.15, 3.65), (0.00, -6.45, 4.55), (0.00, -5.85, 4.85)],
        0.24,
        segs=6,
        collar_indices=[1],
    ), copper, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_WaterTeeCenter", mp.bm_box((0.00, -5.85, 4.85), (0.72, 0.72, 0.64)), gold, export_col, 0.0))
    water_riser_paths = [
        ("+4.25", [(+4.00, -6.85, 4.95), (+4.15, -5.85, 5.35), (+4.25, -4.85, 5.85), (+4.25, -3.95, 6.20)]),
        ("-4.25", [(+4.00, -6.85, 4.95), (+2.20, -5.85, 4.85), (-2.20, -5.85, 4.85), (-4.25, -4.85, 5.75), (-4.25, -3.95, 6.20)]),
    ]
    for rtag, rpts in water_riser_paths:
        parts.append(_p(
            f"AB_WaterRiser_{rtag}",
            mp.bm_curved_pipe(
                rpts,
                0.22,
                segs=8,
                collar_indices=[1],
            ),
            copper,
            export_col,
            0.0,
            sharp_deg=45.0,
        ))
    # Giant front Bourdon Steam Dial facing -Y cleanly between ports
    mp.add_pressure_gauge(parts, "AB_FrontGauge", (0.0, -7.02, 5.25), "-Y", 0.72, gold, cyan, iron, export_col)

    # 3. Twin Flanking Horizontal Mithril & Copper Pressure Drums (X = ±4.25, Y ∈ [-5.1, +5.1], Z = 6.95 m, r = 1.68 m)
    for sx in (-1.0, 1.0):
        cx = sx * 4.25
        parts.append(_p(f"AB_DrumBody_{sx:+.0f}", mp.bm_cylinder((cx, 0.0, 6.95), 1.62, 8.60, 14, "Y"), mithril, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_DrumFrontCap_{sx:+.0f}", mp.bm_cylinder((cx, -4.65, 6.95), 1.52, 0.72, 14, "Y", radius2=1.08), copper, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_DrumRearCap_{sx:+.0f}", mp.bm_cylinder((cx, +4.65, 6.95), 1.08, 0.72, 14, "Y", radius2=1.52), copper, export_col, 0.0, sharp_deg=45.0))
        for sy in (-3.20, 0.0, +3.20):
            parts.append(_p(f"AB_DrumSaddle_{sx:+.0f}_{sy:+.0f}", mp.bm_box((cx, sy, 5.10), (2.75, 0.56, 1.38)), basalt, export_col, 0.0))
        for hy in (-4.10, -1.40, +1.40, +4.10):
            parts.append(_p(f"AB_DrumHoop_{sx:+.0f}_{hy:+.1f}", mp.bm_tube_ring((cx, hy, 6.95), 1.78, 1.56, 0.28, 12, "Y"), gold, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_DrumTopDome_{sx:+.0f}", mp.bm_cylinder((cx, -0.30, 8.95), 0.86, 1.05, 10, "Z", radius2=0.72), brass, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_DrumDomeCap_{sx:+.0f}", mp.bm_cylinder((cx, -0.30, 9.58), 0.94, 0.26, 10, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
        for py in (-2.40, +2.00):
            parts.append(_p(
                f"AB_Crossover_{sx:+.0f}_{py:+.0f}",
                mp.bm_curved_pipe(
                    [(cx, py, 8.45), (cx * 0.92, py * 0.72, 11.40), (cx * 0.52, py * 0.36, 12.80)],
                    0.26,
                    segs=8,
                ),
                copper,
                export_col,
                0.0,
                sharp_deg=45.0,
            ))
        # Front Vertical Sight-Glass Water Column (single-walled M_FF_ClearCisternGlass, recalc_normals=False!)
        parts.append(_p(f"AB_SightColBase_{sx:+.0f}", mp.bm_cylinder((cx - sx * 0.85, -5.28, 5.55), 0.24, 0.24, 10, "Z"), gold, export_col, 0.0))
        parts.append(_p(f"AB_SightColTop_{sx:+.0f}", mp.bm_cylinder((cx - sx * 0.85, -5.28, 7.85), 0.24, 0.24, 10, "Z"), gold, export_col, 0.0))
        parts.append(_p(f"AB_SightColCore_{sx:+.0f}", mp.bm_cylinder((cx - sx * 0.85, -5.28, 6.45), 0.09, 1.55, 8, "Z"), gold_glow, export_col, 0.0))
        parts.append(_p(
            f"AB_SightColGlass_{sx:+.0f}",
            mp.bm_open_cylinder((cx - sx * 0.85, -5.28, 6.70), 0.18, 2.06, 12, "Z"),
            glass,
            export_col,
            bevel=0.0,
            smooth=True,
            sharp_deg=60.0,
            recalc_normals=False,
        ))

    # 4. Central Towering Arcane Superheater Sanctum (Z = 4.45 .. 13.40 m, completely unobstructed crystal core)
    parts.append(_p("AB_CorePlinth", _oct_ring_frustum(4.45, 5.55, 3.65, 3.10), gold, export_col, 0.0))
    parts.append(_p("AB_CoreLowerRing", mp.bm_tube_ring((0.0, -0.20, 5.65), 3.05, 2.60, 0.42, 16, "Z"), mithril, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_CoreMidRing", mp.bm_tube_ring((0.0, -0.20, 8.85), 3.02, 2.72, 0.30, 16, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_CoreTopRing", mp.bm_tube_ring((0.0, -0.20, 12.15), 3.15, 2.58, 0.52, 16, "Z"), gold, export_col, 0.0, sharp_deg=45.0))

    # Inner Radiant Core inside single-walled ClearCisternGlass cylinder
    parts.append(_p("AB_CoreEmitterBot", mp.bm_cylinder((0.0, -0.20, 6.05), 1.24, 0.64, 12, "Z"), basalt, export_col, 0.0))
    parts.append(_p("AB_CoreEmitterTop", mp.bm_cylinder((0.0, -0.20, 11.75), 1.24, 0.64, 12, "Z"), basalt, export_col, 0.0))
    parts.append(_p("AB_AetherCrystal", mp.bm_octa_crystal((0.0, -0.20, 8.90), 1.26, 4.40), cyan, export_col, bevel=0.0, smooth=False))
    parts.append(_p("AB_HeatHelix", mp.bm_coil_spring((0.0, -0.20, 7.10), 1.75, 0.11, 1.35, turns=2.0, steps_per_turn=10, wire_sides=5), gold_glow, export_col, bevel=0.0, smooth=True))
    parts.append(_p("AB_ArmillaryA", mp.bm_torus_tilted((0.0, -0.20, 8.90), 1.98, 0.11, (26.0, 16.0, 20.0), major_seg=16, minor_seg=5), gold, export_col, bevel=0.0, smooth=True))
    parts.append(_p("AB_ArmillaryB", mp.bm_torus_tilted((0.0, -0.20, 8.90), 1.76, 0.095, (-30.0, 20.0, 80.0), major_seg=16, minor_seg=5), brass, export_col, bevel=0.0, smooth=True))

    # Single-walled M_FF_ClearCisternGlass cylinder (recalc_normals=False!)
    parts.append(_p(
        "AB_ThermalGlass",
        mp.bm_open_cylinder((0.0, -0.20, 8.90), 2.62, 6.20, 18, "Z"),
        glass,
        export_col,
        bevel=0.0,
        smooth=True,
        sharp_deg=60.0,
        recalc_normals=False,
    ))

    # 6 Outer Gothic Buttress Struts bracing the Central Sanctum cleanly
    for k in range(6):
        ang_deg = 30.0 + k * 60.0
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        p_bot = (3.45 * ca, -0.20 + 3.45 * sa, 4.55)
        p_mid = (3.18 * ca, -0.20 + 3.18 * sa, 9.20)
        p_top = (2.82 * ca, -0.20 + 2.82 * sa, 12.60)
        parts.append(_p(f"AB_SanctumStrut_{k}", _make_octa_frame_arch(p_bot, p_mid, p_top, 0.36, 0.36), mithril, export_col, 0.0))
        parts.append(_p(f"AB_SanctumCollar_{k}", mp.bm_box(p_mid, (0.54, 0.54, 0.46), (0.0, 0.0, ang_deg)), gold, export_col, 0.0))

    # 5. Soaring Cathedral Superheater Dome, 6 Cupola Ribs & Finial Spire (Z = 12.2 .. 22.6 m)
    parts.append(_p("AB_UpperVault", _oct_ring_frustum(12.25, 15.35, 3.25, 2.75, cy=-0.20), mithril, export_col, 0.0))
    parts.append(_p("AB_UpperVaultRing", mp.bm_tube_ring((0.0, -0.20, 14.00), 3.18, 2.75, 0.38, 14, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_CopperDome", mp.bm_cylinder((0.0, -0.20, 16.95), 2.72, 3.20, 14, "Z", radius2=1.08), copper, export_col, 0.0, sharp_deg=45.0))
    for k in range(6):
        ang = math.radians(30.0 + k * 60.0)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_p(
            f"AB_DomeRib_{k}",
            mp.bm_beam((2.76 * ca, -0.20 + 2.76 * sa, 15.35), (1.12 * ca, -0.20 + 1.12 * sa, 18.60), 0.16, 0.22),
            gold,
            export_col,
            0.0,
        ))
    parts.append(_p("AB_LanternSeat", mp.bm_cylinder((0.0, -0.20, 18.85), 1.15, 0.65, 10, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_SpireCone", mp.bm_cylinder((0.0, -0.20, 20.45), 0.56, 2.85, 10, "Z", radius2=0.18), gold, export_col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB_SpireCrystal", mp.bm_octa_crystal((0.0, -0.20, 22.15), 0.46, 0.96), cyan, export_col, bevel=0.0, smooth=False))

    # 6. Four Tall Fluted Exhaust Chimneys & Arched Tie-Bridges (Z = 4.4 .. 20.6 m, positioned cleanly clear of drums!)
    for cx_s, cy_s, z_top in ((-5.65, -4.95, 19.20), (+5.65, -4.95, 19.20), (-5.65, +4.95, 20.60), (+5.65, +4.95, 20.60)):
        parts.append(_p(f"AB_StackBoot_{cx_s:+.0f}_{cy_s:+.0f}", _oct_ring_frustum(4.40, 8.20, 0.96, 0.78, cx=cx_s, cy=cy_s), basalt, export_col, 0.0))
        parts.append(_p(f"AB_StackCollarLo_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_tube_ring((cx_s, cy_s, 11.80), 0.86, 0.64, 0.28, 10, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_StackCollarHi_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_tube_ring((cx_s, cy_s, 14.30), 0.82, 0.58, 0.30, 10, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_StackShaft_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_cylinder((cx_s, cy_s, (8.20 + z_top - 0.55) * 0.5), 0.74, z_top - 8.75, 10, "Z", radius2=0.58), iron, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_StackCrown_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_cylinder((cx_s, cy_s, z_top - 0.28), 0.60, 0.56, 10, "Z", radius2=0.96), copper, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_StackLip_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_tube_ring((cx_s, cy_s, z_top), 1.00, 0.52, 0.24, 10, "Z"), gold, export_col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB_StackTie_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_beam((cx_s * 0.96, cy_s * 0.96, 14.30), (cx_s * 0.34, -0.20 + cy_s * 0.34, 14.00), 0.30, 0.38), mithril, export_col, 0.0))
        parts.append(_p(f"AB_StackStrut_{cx_s:+.0f}_{cy_s:+.0f}", mp.bm_beam((cx_s * 0.96, cy_s * 0.96, 11.80), (cx_s * 0.36, -0.20 + cy_s * 0.36, 13.85), 0.22, 0.22), gold, export_col, 0.0))

    # 7. Twin Heavy Rear Superheated Downcomer Pipes sweeping from Vault down to SteamOut (0.00, +8.60, 1.75)
    parts.append(_p("AB_RearCollectorBox", mp.bm_box((0.0, +6.65, 2.35), (2.25, 1.45, 1.50)), mithril, export_col, 0.0))
    for sx in (-1.0, 1.0):
        parts.append(_p(
            f"AB_SteamDrop_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 1.45, +2.35, 13.40), (sx * 1.35, +5.25, 12.20), (sx * 0.95, +6.75, 6.20), (sx * 0.45, +6.85, 2.40), (0.0, +7.65, 1.75)],
                0.34,
                segs=8,
                collar_indices=[2],
            ),
            gold,
            export_col,
            0.0,
            sharp_deg=45.0,
        ))

    _check_budget("SM_FF_ArcaneBoiler", parts, 13000)

    ucx_boxes = [
        ("UCX_SM_FF_ArcaneBoiler_01", (0.0, 0.0, 2.23), (14.40, 15.60, 4.46)),
        ("UCX_SM_FF_ArcaneBoiler_02", (0.0, 0.0, 8.80), (11.60, 11.40, 8.60)),
        ("UCX_SM_FF_ArcaneBoiler_03", (0.0, 0.0, 17.60), (10.60, 10.60, 9.40)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ArcaneBoiler",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ab_ucx_bmeshes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((26.8, -29.2, 19.6)),
        target=Vector((0.0, 0.0, 10.2)),
        lights=MONUMENTAL_LIGHTS,
        blend_out=T7_BLEND_DIR / "SM_FF_ArcaneBoiler.blend",
        fbx_out=T7_EXPORT_DIR / "SM_FF_ArcaneBoiler.fbx",
        icon_256=None if skip_icons else (T7_ICON_DIR / "T_Icon_ArcaneBoiler_256.png"),
        icon_512=None if skip_icons else (T7_ICON_DIR / "T_Icon_ArcaneBoiler_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.35,
        sockets=ARCANE_BOILER_SOCKETS,
        qa_out=T7_QA_DIR / "QA_SM_FF_ArcaneBoiler.png",
    )


# ===========================================================================
# 4. SM_FF_AstralSteamDynamo_Body + Rotor (Tier 7 — 16m x 16.8m x 23.2m Imperial Rotunda)
# ===========================================================================

def _make_astral_dynamo_body_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    rcx, rcy = 0.0, +0.20

    # 1. Four Corner Basalt Bastions (foot_01..04) + Astral Obelisks & Flying-Buttress Struts + Circular Podium Terrace
    for sname, (fx, fy, _fz) in ASTRAL_DYNAMO_SOCKETS:
        parts.append(_p(f"AD_BastionBase_{sname}", mp.bm_frustum(0.0, 1.65, 1.28, 1.28, 1.12, 1.12, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"AD_BastionPillar_{sname}", _oct_ring_frustum(1.60, 4.10, 1.16, 0.92, cx=fx, cy=fy), basalt, col, 0.0))
        parts.append(_p(f"AD_BastionCap_{sname}", mp.bm_box((fx, fy, 4.22), (1.84, 1.84, 0.26)), gold, col, 0.0))
        # Radial flying-buttress strut tying every bastion solidly into the central circular terrace
        parts.append(_p(
            f"AD_BastionSpur_{sname}",
            mp.bm_beam((fx * 0.92, fy * 0.92, 3.85), (fx * 0.68, fy * 0.68, 4.10), 0.48, 0.56),
            mithril,
            col,
            0.0,
        ))
        # Crown all 3 non-pylon corner bastions with Arcane Capacitor Obelisks (foot_03 carries the tall Lightning Pylon)
        if sname != "foot_03":
            parts.append(_p(f"AD_ObeliskShaft_{sname}", _oct_ring_frustum(4.32, 6.85, 0.62, 0.32, cx=fx, cy=fy), mithril, col, 0.0))
            parts.append(_p(f"AD_ObeliskBand_{sname}", mp.bm_cylinder((fx, fy, 5.60), 0.54, 0.22, 8, "Z"), gold, col, 0.0))
            parts.append(_p(f"AD_ObeliskOrb_{sname}", mp.bm_octa_crystal((fx, fy, 7.22), 0.34, 0.68), violet, col, bevel=0.0, smooth=False))

    parts.append(_p("AD_PodiumLower", mp.bm_box((0.0, 0.0, 0.72), (14.80, 14.80, 1.44)), basalt, col, 0.025))
    parts.append(_p("AD_PodiumTerrace", _oct_ring_frustum(1.40, 3.75, 6.85, 6.05, cx=rcx, cy=rcy), stone, col, 0.0))
    parts.append(_p("AD_StatorFloorRing", mp.bm_tube_ring((rcx, rcy, 3.92), 5.75, 4.15, 0.48, 16, "Z"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_TurbineWellWall", mp.bm_tube_ring((rcx, rcy, 3.85), 4.12, 3.25, 0.72, 16, "Z"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_TurbineWellFloor", mp.bm_cylinder((rcx, rcy, 3.35), 3.35, 0.55, 16, "Z"), basalt, col, 0.0))
    parts.append(_p("AD_EmitterGlowRing", mp.bm_tube_ring((rcx, rcy, 4.15), 3.65, 2.85, 0.16, 16, "Z"), cyan, col, 0.0))

    # 2. Monumental Front Steam Admission Plaza (0.00, -8.20, 1.75) -> Valve Chest + Over-Deck Copper Volute Pipes (zero wall clip!)
    _add_high_pressure_pipe_port(parts, "AD_SteamIn", (0.00, -8.20, 1.75), -1.0, mats, col, gold, mithril, ped_w=1.85, is_output=False)
    parts.append(_p("AD_ValvePlinth", mp.bm_box((0.00, -6.55, 1.45), (2.80, 2.15, 1.65)), basalt, col, 0.0))
    parts.append(_p("AD_ValveChest", mp.bm_box((0.00, -6.55, 2.55), (2.40, 1.65, 1.65)), brass, col, 0.012))
    parts.append(_p("AD_ValveChestTop", mp.bm_box((0.00, -6.55, 3.45), (2.65, 1.85, 0.24)), gold, col, 0.0))
    mp.add_handwheel_valve(parts, "AD_ValveWheelL", (-1.38, -6.55, 2.55), "-X", 0.46, gold, brass, col)
    mp.add_handwheel_valve(parts, "AD_ValveWheelR", (+1.38, -6.55, 2.55), "+X", 0.46, gold, brass, col)
    mp.add_pressure_gauge(parts, "AD_ValveGauge", (0.00, -6.65, 4.10), "-Y", 0.58, gold, cyan, iron, col)

    # 4 Elevated Copper/Gold Steam Scroll Conduits sweeping cleanly OVER the stone terrace rim into the Turbine Well
    for sx in (-1.0, 1.0):
        parts.append(_p(
            f"AD_ScrollInner_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 0.65, -6.20, 3.25), (sx * 1.45, -5.45, 4.30), (sx * 2.45, -3.55, 4.35), (sx * 2.55, -0.45, 4.10)],
                0.28,
                segs=8,
                collar_indices=[1, 2],
            ),
            copper,
            col,
            0.0,
            sharp_deg=45.0,
        ))
        parts.append(_p(
            f"AD_ScrollOuter_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 0.95, -6.45, 3.15), (sx * 2.65, -5.65, 4.45), (sx * 4.25, -2.55, 4.45), (sx * 3.55, +1.80, 4.15)],
                0.24,
                segs=8,
                collar_indices=[1, 2],
            ),
            gold,
            col,
            0.0,
            sharp_deg=45.0,
        ))

    # 3. 6-Pillar Cathedral Stator Rotunda (30, 90, 150, 210, 270, 330 deg -> front & back sightlines completely open!)
    for ang_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        p_bot = (rcx + 5.75 * ca, rcy + 5.75 * sa, 3.75)
        p_mid = (rcx + 5.45 * ca, rcy + 5.45 * sa, 10.20)
        p_top = (rcx + 4.35 * ca, rcy + 4.35 * sa, 16.40)
        parts.append(_p(f"AD_Arch_{ang_deg:.0f}", _make_octa_frame_arch(p_bot, p_mid, p_top, 0.72, 0.72), mithril, col, 0.0))
        parts.append(_p(f"AD_ArchFoot_{ang_deg:.0f}", mp.bm_box((rcx + 6.15 * ca, rcy + 6.15 * sa, 3.05), (1.15, 1.15, 1.85), (0.0, 0.0, ang_deg)), basalt, col, 0.0))
        parts.append(_p(f"AD_ArchCollarMid_{ang_deg:.0f}", mp.bm_box(p_mid, (1.06, 1.06, 0.56), (0.0, 0.0, ang_deg)), gold, col, 0.0))
        c_in = (rcx + 5.18 * ca, rcy + 5.18 * sa, 7.80)
        parts.append(_p(f"AD_InductorCoil_{ang_deg:.0f}", mp.bm_box(c_in, (0.52, 0.56, 3.40), (0.0, 0.0, ang_deg)), copper, col, 0.0))
        r_out = (rcx + 5.88 * ca, rcy + 5.88 * sa, 7.60)
        parts.append(_p(f"AD_ArchRuneFrame_{ang_deg:.0f}", mp.bm_box(r_out, (0.18, 0.42, 2.25), (0.0, 0.0, ang_deg)), iron, col, 0.0))
        parts.append(_p(f"AD_ArchRuneGlow_{ang_deg:.0f}", mp.bm_box((rcx + 5.98 * ca, rcy + 5.98 * sa, 7.60), (0.08, 0.22, 1.85), (0.0, 0.0, ang_deg)), violet, col, 0.0))

    # Mid-Height Circular Stator Gallery Ring (Z = 10.0 m) + Top Rim + Safety Rail
    parts.append(_p("AD_GalleryRing", mp.bm_tube_ring((rcx, rcy, 10.00), 5.65, 5.10, 0.44, 16, "Z"), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_GalleryRimGold", mp.bm_tube_ring((rcx, rcy, 10.28), 5.72, 5.45, 0.16, 16, "Z"), gold, col, 0.0, sharp_deg=45.0))

    # 4. Twin Flanking Hammered-Copper Steam Exhaust Condenser Towers (X = ±6.20, Y = +2.60, Z = 1.5..14.6 m)
    for sx in (-1.0, 1.0):
        tx = sx * 6.20
        ty = +2.60
        parts.append(_p(f"AD_CondPlinth_{sx:+.0f}", mp.bm_cylinder((tx, ty, 2.40), 1.62, 1.85, 10, "Z", radius2=1.48), basalt, col, 0.0))
        parts.append(_p(f"AD_CondBody_{sx:+.0f}", mp.bm_cylinder((tx, ty, 7.90), 1.36, 9.20, 12, "Z", radius2=1.22), copper, col, 0.0, sharp_deg=45.0))
        for fz in (5.00, 7.80, 10.60):
            parts.append(_p(f"AD_CondFin_{sx:+.0f}_{fz:.0f}", mp.bm_tube_ring((tx, ty, fz), 1.56, 1.24, 0.30, 12, "Z"), brass, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AD_CondHood_{sx:+.0f}", mp.bm_cylinder((tx, ty, 13.35), 1.48, 1.75, 12, "Z", radius2=0.72), mithril, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AD_CondLip_{sx:+.0f}", mp.bm_tube_ring((tx, ty, 14.35), 0.96, 0.58, 0.24, 10, "Z"), gold, col, 0.0, sharp_deg=45.0))
        # Clean horizontal flanged exhaust duct from Gallery Ring into Condenser Tower at Z = 9.95 m
        parts.append(_p(
            f"AD_CondDuct_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 5.20, +0.95, 9.95), (sx * 5.75, +1.85, 9.95), (tx, ty, 9.95)],
                0.38,
                segs=8,
                collar_indices=[0, 1],
            ),
            mithril,
            col,
            0.0,
            sharp_deg=45.0,
        ))

    # 5. Soaring Rotunda Inductor Halo Crown, 6 Cupola Ribs & Glowing Beacon Finial (Z = 16.0 .. 23.2 m)
    parts.append(_p("AD_CrownHalo", mp.bm_tube_ring((rcx, rcy, 16.55), 5.05, 3.85, 0.72, 16, "Z"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_CrownMithril", mp.bm_tube_ring((rcx, rcy, 17.30), 4.65, 2.75, 0.78, 16, "Z"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_CrownGlowRing", mp.bm_tube_ring((rcx, rcy, 16.20), 3.92, 3.35, 0.20, 16, "Z"), cyan, col, 0.0))
    parts.append(_p("AD_UpperFocusCone", mp.bm_cylinder((rcx, rcy, 15.65), 1.12, 1.45, 12, "Z", radius2=0.52), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AD_CupolaRoof", mp.bm_cylinder((rcx, rcy, 19.15), 3.15, 2.95, 14, "Z", radius2=1.22), copper, col, 0.0, sharp_deg=45.0))
    for ang_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_p(
            f"AD_CupolaRib_{ang_deg:.0f}",
            mp.bm_beam((rcx + 3.22 * ca, rcy + 3.22 * sa, 17.65), (rcx + 1.28 * ca, rcy + 1.28 * sa, 20.65), 0.18, 0.24),
            gold,
            col,
            0.0,
        ))
    parts.append(_p("AD_FinialBase", mp.bm_cylinder((rcx, rcy, 21.25), 1.18, 1.45, 10, "Z", radius2=0.42), basalt, col, 0.0))
    parts.append(_p("AD_FinialCrystal", mp.bm_octa_crystal((rcx, rcy, 22.55), 0.62, 1.28), gold_glow, col, bevel=0.0, smooth=False))

    # 6. Monumental Corner Arcane Lightning Pylon (+6.00, +6.40, 13.00) solidly pierces all 3 discs into Terminal Orb!
    px, py, pz = +6.00, +6.40, 13.00
    parts.append(_p("AD_PowTowerShaft", _oct_ring_frustum(4.25, pz - 0.10, 0.68, 0.28, cx=px, cy=py), mithril, col, 0.0))
    parts.append(_p("AD_PowCoil", mp.bm_coil_spring((px, py, 6.20), 0.56, 0.075, 0.62, turns=3.0, steps_per_turn=8, wire_sides=5), copper, col, bevel=0.0, smooth=True))
    for dz in (-1.60, -0.95, -0.35):
        parts.append(_p(f"AD_PowDisc_{dz:+.2f}", mp.bm_cylinder((px, py, pz + dz), 0.58 - abs(dz) * 0.10, 0.16, 10, "Z"), gold, col, 0.0, sharp_deg=45.0))
    p_arch_anchor = (rcx + 5.45 * math.cos(math.radians(30.0)), rcy + 5.45 * math.sin(math.radians(30.0)), 10.20)
    parts.append(_p("AD_PowStrutHi", mp.bm_beam(p_arch_anchor, (px, py, 10.10), 0.32, 0.32), gold, col, 0.0))
    parts.append(_p("AD_PowStrutLo", mp.bm_beam((rcx + 5.65 * math.cos(math.radians(30.0)), rcy + 5.65 * math.sin(math.radians(30.0)), 6.20), (px, py, 5.80), 0.34, 0.34), mithril, col, 0.0))
    parts.append(_p("AD_PowTerminalOrb", mp.bm_octa_crystal((px, py, pz + 0.08), 0.42, 0.84), cyan, col, bevel=0.0, smooth=False))

    return parts


def _make_astral_dynamo_rotor_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_AstralSteamDynamo_Rotor centered at (0,0,0), spinning around Z axis (Yaw)."""
    mithril = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    # 8.6 m Vertical Turbine Spindle + Colossal Central Crystal Core (spanning Z in [-4.3, +4.3])
    parts.append(_p("ADR_SpindleCore", mp.bm_cylinder((0.0, 0.0, 0.0), 0.52, 7.60, 12, "Z"), mithril, col, bevel=0.008))
    parts.append(_p("ADR_CenterCrystal", mp.bm_octa_crystal((0.0, 0.0, 0.0), 1.32, 3.85), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("ADR_SpindleCapTop", mp.bm_cylinder((0.0, 0.0, +4.00), 0.62, 0.85, 12, "Z", radius2=0.18), gold, col, bevel=0.008))
    parts.append(_p("ADR_SpindleCapBot", mp.bm_cylinder((0.0, 0.0, -4.00), 0.18, 0.85, 12, "Z", radius2=0.62), gold, col, bevel=0.008))

    # 3 Stacked Counter-Pitched Brass Steam Impulse Blade Wheels (r = 3.05, 3.55, 2.80 m; 10 blades each!)
    for z_tier, rad_ring, twist_deg in ((-3.05, 3.05, +26.0), (0.00, 3.55, -24.0), (+3.05, 2.80, +26.0)):
        parts.append(_p(f"ADR_Hub_{z_tier:+.2f}", mp.bm_tube_ring((0.0, 0.0, z_tier), rad_ring * 0.42, 0.45, 0.56, 14, "Z"), gold, col, bevel=0.0, sharp_deg=45.0))
        parts.append(_p(f"ADR_Shroud_{z_tier:+.2f}", mp.bm_tube_ring((0.0, 0.0, z_tier), rad_ring, rad_ring - 0.24, 0.36, 16, "Z"), mithril, col, bevel=0.0, sharp_deg=45.0))
        for k in range(10):
            deg = k * 36.0
            ang = math.radians(deg)
            rx = (rad_ring * 0.64) * math.cos(ang)
            ry = (rad_ring * 0.64) * math.sin(ang)
            parts.append(_p(
                f"ADR_Blade_{z_tier:+.2f}_{k}",
                mp.bm_box((rx, ry, z_tier), (rad_ring * 0.54, 0.16, 0.72), (twist_deg, 0.0, deg)),
                brass,
                col,
                bevel=0.0,
            ))

    # Twin Giant Counter-Tilted Armillary Inductor Rings & 6 Orbiting Astral Crystals
    parts.append(_p("ADR_ArmillaryA", mp.bm_torus_tilted((0.0, 0.0, 0.0), 3.72, 0.14, (28.0, 16.0, 0.0), major_seg=22, minor_seg=6), gold, col, bevel=0.0, smooth=True))
    parts.append(_p("ADR_ArmillaryB", mp.bm_torus_tilted((0.0, 0.0, 0.0), 3.38, 0.12, (-28.0, 16.0, 90.0), major_seg=20, minor_seg=6), gold_glow, col, bevel=0.0, smooth=True))
    for k in range(6):
        ang = math.radians(k * 60.0)
        ox, oy = 3.75 * math.cos(ang), 3.75 * math.sin(ang)
        parts.append(_p(f"ADR_NodeCrystal_{k}", mp.bm_octa_crystal((ox, oy, 0.0), 0.34, 0.82), violet if k % 2 else cyan, col, bevel=0.0, smooth=False))
        parts.append(_p(f"ADR_NodeMount_{k}", mp.bm_beam((0.55 * math.cos(ang), 0.55 * math.sin(ang), 0.0), (ox * 0.92, oy * 0.92, 0.0), 0.16, 0.16), gold, col, bevel=0.0))

    return parts


def build_astral_dynamo() -> None:
    """Astral Steam Dynamo (Body + 3-Stage Spinning Turbine Gyroscope, 16.0m x 16.8m x 23.2m, 1,250 MW)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_body = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    body_parts = _make_astral_dynamo_body_parts(mats, col_body)
    body_tris = _check_budget("SM_FF_AstralSteamDynamo_Body", body_parts, 9000)

    ucx_body = [
        ("UCX_SM_FF_AstralSteamDynamo_Body_01", (0.0, 0.0, 2.00), (14.80, 14.80, 4.00)),
        ("UCX_SM_FF_AstralSteamDynamo_Body_02", (0.0, +0.20, 10.20), (12.60, 12.60, 12.40)),
        ("UCX_SM_FF_AstralSteamDynamo_Body_03", (+6.00, +6.40, 6.60), (1.80, 1.80, 13.20)),
        ("UCX_SM_FF_AstralSteamDynamo_Body_Crown", (0.0, +0.20, 19.60), (10.20, 10.20, 7.00)),
    ]
    cam_loc = Vector((27.5, -29.8, 20.6))
    target = Vector((0.0, 0.0, 10.4))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralSteamDynamo_Body",
        parts=body_parts,
        ucx_boxes=ucx_body,
        export_col=col_body,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MONUMENTAL_LIGHTS,
        blend_out=T7_BLEND_DIR / "SM_FF_AstralSteamDynamo_Body.blend",
        fbx_out=T7_EXPORT_DIR / "SM_FF_AstralSteamDynamo_Body.fbx",
        cam_lens=40.0,
        texels_per_meter=0.35,
        sockets=ASTRAL_DYNAMO_SOCKETS,
    )

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_rot = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    rot_parts = _make_astral_dynamo_rotor_parts(mats, col_rot)
    rot_tris = _check_budget("SM_FF_AstralSteamDynamo_Rotor", rot_parts, 4000)
    if body_tris + rot_tris > 12000:
        raise RuntimeError(f"Astral Dynamo combined tris exceed 12k: {body_tris + rot_tris}")
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralSteamDynamo_Rotor",
        parts=rot_parts,
        ucx_boxes=[],
        export_col=col_rot,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((9.8, -10.4, 4.6)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=T7_BLEND_DIR / "SM_FF_AstralSteamDynamo_Rotor.blend",
        fbx_out=T7_EXPORT_DIR / "SM_FF_AstralSteamDynamo_Rotor.fbx",
        cam_lens=42.0,
        texels_per_meter=0.45,
    )

    # Composite scene for icon + QA strip + Cycles lookdev
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_astral_dynamo_body_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.35, True)
        mp.apply_weighted_normals(o)
        o.name = f"SM_Comp_Body_{o.name}"
    for o in _make_astral_dynamo_rotor_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.z = math.radians(22.0)
        o.location = ASTRAL_ROTOR_MOUNT
        o.name = f"SM_Comp_Rot_{o.name}"

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MONUMENTAL_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Composite_AstralSteamDynamo.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, T7_ICON_DIR / "T_Icon_AstralSteamDynamo_256.png", T7_ICON_DIR / "T_Icon_AstralSteamDynamo_512.png")
    mp.render_qa_sheet(comp_blend, T7_QA_DIR / "QA_SM_FF_AstralSteamDynamo.png", cam_loc, target, cam_lens=40.0)


# ===========================================================================
# 5. T_Icon_SuperheatedSteam_{256,512} (Tier 6 RF_GAS Icon-Only Scene)
# ===========================================================================

def _bm_icopuff(center: tuple[float, float, float], r: float, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co.x = v.co.x * scale_xyz[0] + center[0]
        v.co.y = v.co.y * scale_xyz[1] + center[1]
        v.co.z = v.co.z * scale_xyz[2] + center[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_superheated_vapor_material() -> bpy.types.Material:
    name = "MI_Studio_SuperheatedVapor"
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.94, 0.78, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Subsurface Weight"].default_value = 0.65
    bsdf.inputs["Subsurface Radius"].default_value = (0.45, 0.34, 0.18)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.56, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.75
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_superheated_steam_icon() -> None:
    """High-contrast Sun-Gold & Mithril pressurized manifold + incandescent gold-white plumes."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    mithril = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    vapor = _make_superheated_vapor_material()

    parts: list[bpy.types.Object] = []
    # Cradle + Horizontal Mithril High-Pressure Header + Twin Sun-Gold End Flanges
    parts.append(_p("SS_Cradle", mp.bm_box((0.0, 0.0, 0.045), (0.36, 0.24, 0.070)), iron, col, 0.006))
    parts.append(_p("SS_Drum", mp.bm_cylinder((0.0, 0.0, 0.145), 0.115, 0.38, 18, "X"), mithril, col, 0.006, sharp_deg=55.0))
    for sx in (-0.195, 0.195):
        parts.append(_p(f"SS_Flange_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.145), 0.142, 0.068, 0.040, 18, "X"), gold, col, 0.004, sharp_deg=55.0))
    parts.append(_p("SS_CenterBand", mp.bm_tube_ring((0.0, 0.0, 0.145), 0.128, 0.112, 0.045, 18, "X"), gold, col, 0.003, sharp_deg=55.0))

    # Top Sun-Gold Vent Nozzle + glowing collar
    parts.append(_p("SS_Nozzle", mp.bm_cylinder((-0.055, 0.0, 0.285), 0.062, 0.115, 14, "Z", radius2=0.075), gold, col, 0.004, sharp_deg=55.0))
    parts.append(_p("SS_NozzleLip", mp.bm_tube_ring((-0.055, 0.0, 0.340), 0.092, 0.056, 0.026, 16, "Z"), brass, col, 0.003, sharp_deg=55.0))

    # Front-Right Bourdon Gauge with incandescent Sun-Gold face + crimson needle
    parts.append(_p("SS_GaugeStem", mp.bm_cylinder((0.112, -0.02, 0.260), 0.024, 0.090, 10, "Z"), gold, col, 0.002))
    parts.append(_p("SS_GaugeCase", mp.bm_cylinder((0.112, -0.02, 0.340), 0.090, 0.048, 18, "Y"), gold, col, 0.005, sharp_deg=55.0))
    parts.append(_p("SS_GaugeDial", mp.bm_cylinder((0.112, -0.044, 0.340), 0.072, 0.014, 18, "Y"), gold_glow, col, 0.002, sharp_deg=55.0))
    parts.append(_p("SS_GaugeNeedle", mp.bm_box((0.128, -0.052, 0.356), (0.052, 0.008, 0.014), (0.0, -35.0, 0.0)), iron, col, 0.0))

    # Front Gold Valve Handwheel
    mp.add_handwheel_valve(parts, "SS_Valve", (0.015, -0.155, 0.145), "-Y", 0.072, gold, brass, col)

    # Billowing Golden-White Superheated Steam Plumes
    puffs = [
        ((-0.055, 0.00, 0.382), 0.066, (1.0, 1.0, 1.12)),
        ((-0.078, -0.02, 0.445), 0.088, (1.06, 1.0, 0.96)),
        ((-0.022, 0.02, 0.478), 0.078, (1.0, 1.0, 1.0)),
        ((-0.098, 0.01, 0.520), 0.104, (1.08, 1.0, 0.94)),
        ((-0.042, -0.01, 0.562), 0.094, (1.0, 1.06, 0.96)),
        ((-0.118, -0.02, 0.594), 0.078, (1.0, 1.0, 1.0)),
        ((-0.012, 0.03, 0.605), 0.068, (1.0, 1.0, 1.0)),
    ]
    for i, (c, rad, scl) in enumerate(puffs):
        parts.append(_p(f"SS_Plume_{i}", _bm_icopuff(c, rad, scl), vapor, col, bevel=0.0, smooth=True, sharp_deg=180.0))

    for o in parts:
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)

    cam_loc = Vector((0.98, -1.00, 0.76))
    target = Vector((0.0, 0.0, 0.30))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 50.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in ITEM_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    icon_blend = SCRATCH_BLEND_DIR / "SM_FF_SuperheatedSteam_Icon.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(icon_blend))
    toolkit.cmd_render_icon(icon_blend, T6_ICON_DIR / "T_Icon_SuperheatedSteam_256.png", T6_ICON_DIR / "T_Icon_SuperheatedSteam_512.png")


def main() -> int:
    for d in (T6_BLEND_DIR, T6_EXPORT_DIR, T6_ICON_DIR, T6_QA_DIR, T7_BLEND_DIR, T7_EXPORT_DIR, T7_ICON_DIR, T7_QA_DIR, SCRATCH_BLEND_DIR):
        d.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_arcane = "--only-arcane-boiler" in argv
    only_mk3 = "--only-mk3" in argv
    only_boilers = "--only-boilers" in argv
    only_railed = "--only-railed" in argv
    skip_icons = "--skip-icons" in argv
    if only_arcane:
        build_arcane_boiler(skip_icons=skip_icons)
    elif only_railed:
        build_mithril_boiler(skip_icons=skip_icons)
        build_mithril_turbine(skip_icons=skip_icons)
        build_arcane_boiler(skip_icons=skip_icons)
    elif only_boilers:
        build_mithril_boiler(skip_icons=skip_icons)
        build_arcane_boiler(skip_icons=skip_icons)
    else:
        if not only_mk3:
            build_mithril_boiler(skip_icons=skip_icons)
            build_mithril_turbine(skip_icons=skip_icons)
        build_arcane_boiler(skip_icons=skip_icons)
        build_astral_dynamo()
        if not only_mk3:
            build_superheated_steam_icon()
    print("[FantisFactory] Tier 6 & Tier 7 Steam Power meshes & icons generated cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
