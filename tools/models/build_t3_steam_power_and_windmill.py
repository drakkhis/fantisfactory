#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 3 Native C++ Steam & Wind Power Buildables:
  1. SM_FF_SteamBoiler
       - Footprint 7.6m x 9.6m x 9.26m, 4 SOCKET_foot_01..04 at (+-3.20, +-3.80, 1.00)
       - Belt Fuel Input:  (-2.00, -4.60, 1.00)  -> UE (-200, +460, 100)
       - Pipe Water Input: (+2.00, -4.60, 1.75)  -> UE (+200, +460, 175)
       - Pipe Steam Out:   ( 0.00, +4.60, 1.75)  -> UE (   0, -460, 175)
  2. SM_FF_SteamTurbine_Body + SM_FF_SteamTurbine_Flywheel
       - Footprint 7.6m x 9.6m x 7.4m, 4 SOCKET_foot_01..04 at (+-3.20, +-3.80, 1.00)
       - Pipe Steam In:    ( 0.00, -4.60, 1.75)  -> UE (   0, +460, 175)
       - Power Mast:       (+2.80, +3.60, 5.40)  -> UE (+280, -360, 540)
       - Flywheel Mount:   (-2.35, +0.20, 2.85)  -> UE (-235,  -20, 285), YZ plane spin around X
  3. SM_FF_MasonryWindmill_Tower + SM_FF_MasonryWindmill_Sails
       - Tall octagonal dressed-stone smock windmill (6.0m x 6.0m x 16.4m)
       - 4 SOCKET_foot_01..04 at (+-2.45, +-2.45, 1.00)
       - Power Mast:       (0.00, -3.10, 4.40)   -> UE (   0, +310, 440)
       - Sails Mount:      (+2.25, 0.00, 13.60)  -> UE (+225,    0, 1360), R=5.5m

Strict rules:
  - Reuses ONLY existing shared M_FF_* materials (0 new ShaderMaps).
  - <= 12,000 tris combined per machine.
  - Exports .blend, .fbx, composite 256/512px icons, and 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t3_steam_power_and_windmill.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "machines"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

BOILER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.20, -3.80, 1.00)),
    ("foot_02", (+3.20, -3.80, 1.00)),
    ("foot_03", (+3.20, +3.80, 1.00)),
    ("foot_04", (-3.20, +3.80, 1.00)),
]

TURBINE_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.20, -3.80, 1.00)),
    ("foot_02", (+3.20, -3.80, 1.00)),
    ("foot_03", (+3.20, +3.80, 1.00)),
    ("foot_04", (-3.20, +3.80, 1.00)),
]

MASONRY_WM_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (+2.45, -2.45, 1.00)),
    ("foot_02", (-2.45, -2.45, 1.00)),
    ("foot_03", (-2.45, +2.45, 1.00)),
    ("foot_04", (+2.45, +2.45, 1.00)),
]

TURBINE_FLYWHEEL_MOUNT = (-2.35, +0.20, 2.85)
MASONRY_WM_SAIL_MOUNT = (+2.25, 0.00, 13.60)

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((17.0, -17.0, 19.0)), 6400.0, 10.0),
    ("Studio_Fill_Light", Vector((-16.0, -11.0, 11.0)), 2700.0, 12.0),
    ("Studio_Rim_Light", Vector((-11.0, 16.0, 15.0)), 3600.0, 9.0),
]


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_angle_deg: float = 35.0,
) -> bpy.types.Object:
    """Thin wrapper forcing bevel_segments=1 max so high-detail hero machines stay <= 12k tris."""
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel_width,
        bevel_segments=bevel_segments,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
    )


def _add_pipe_port(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_output: bool = False,
) -> None:
    """Build bolted pipe flange collar + stone pedestal anchor down to Z=0 (Input=Iron, Output=Brass)."""
    stone = mats["M_FF_DressedStone"]
    copper = mats["M_FF_Copper"]
    flange_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]
    px, py, pz = loc
    ym_ped = py - dir_y * 0.54
    ped_h = max(0.40, pz - 0.58)
    parts.append(_part(f"{prefix}_Pedestal", mp.bm_box((px, ym_ped, ped_h * 0.5), (1.30, 0.68, ped_h)), stone, col, 0.02))
    parts.append(_part(f"{prefix}_PipeNeck", mp.bm_cylinder((px, py - dir_y * 0.52, pz), 0.62, 0.70, 16, "Y"), copper, col, 0.0))
    parts.append(_part(f"{prefix}_FlangeRing", mp.bm_tube_ring((px, py - dir_y * 0.09, pz), 0.82, 0.54, 0.24, 16, "Y"), flange_mat, col, 0.006))
    parts.append(_part(f"{prefix}_CradleBand", mp.bm_box((px, ym_ped, pz - 0.56), (1.42, 0.36, 0.26)), flange_mat, col, 0.01))
    mp.add_pipe_port_void_disc(
        parts, f"{prefix}_Void", (px, py - dir_y * 0.12, pz),
        radius=0.57, normal_axis="+Y" if dir_y > 0 else "-Y", col=col, thickness=0.04, segments=16, mat_void=mats["M_FF_PortVoid"],
    )


def build_steam_boiler(skip_icons: bool = False) -> None:
    """Firetube Steam Boiler (SM_FF_SteamBoiler, 7.6m x 9.6m x 9.26m — width matched to Mk.1 Turbine)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Corner Dressed-Stone Piers matching Turbine width (7.60m clearance) + Continuous Brick Firebox Base
    for sname, (fx, fy, _fz) in BOILER_SOCKETS:
        sx = -1.0 if fx < 0.0 else 1.0
        px_p = sx * 3.46
        parts.append(_part(f"Blr_Pier_{sname}", mp.bm_frustum(0.0, 2.76, 0.30, 0.48, 0.26, 0.42, cx=px_p, cy=fy), stone, export_col, 0.02, bevel_segments=1))
        parts.append(_part(f"Blr_PierCap_{sname}", mp.bm_box((px_p, fy, 2.85), (0.62, 0.90, 0.22)), iron, export_col, 0.012))

    parts.append(_part("Blr_BaseSlab", mp.bm_box((0.0, 0.0, 0.55), (7.20, 8.20, 1.10)), stone, export_col, 0.03, bevel_segments=1))
    parts.append(_part("Blr_FireboxMain", mp.bm_box((0.0, 0.20, 2.05), (6.40, 7.50, 2.00)), brick, export_col, 0.025, bevel_segments=1))
    parts.append(_part("Blr_DeckWalk", mp.bm_box((0.0, 0.0, 3.12), (7.16, 8.20, 0.22)), basalt, export_col, 0.02))

    # Flanking Wrought-Iron Catwalk Handrails along East/West Deck Edges (open 4.08m center catwalk boarding gates!)
    blr_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    for sx in (-1.0, 1.0):
        mp.add_catwalk_railing(
            parts,
            f"Blr_SideRailS_{sx:+.0f}",
            [(sx * 3.42, -3.95, 3.23), (sx * 3.42, -2.04, 3.23)],
            iron,
            export_col,
            height=0.85,
            closed=False,
            ucx_out=blr_ucx_bmeshes,
            ucx_mesh_name="SM_FF_SteamBoiler",
        )
        mp.add_catwalk_railing(
            parts,
            f"Blr_SideRailN_{sx:+.0f}",
            [(sx * 3.42, +2.04, 3.23), (sx * 3.42, +3.95, 3.23)],
            iron,
            export_col,
            height=0.85,
            closed=False,
            ucx_out=blr_ucx_bmeshes,
            ucx_mesh_name="SM_FF_SteamBoiler",
        )

    # Glowing Hearth Fire Grates on left & right walls of Brick Firebox (proud >= 6cm, zero Z-fighting!)
    for sx in (-1.0, 1.0):
        wx = sx * 3.20
        for fy in (-1.20, +1.50):
            parts.append(_part(f"Blr_GrateFrame_{sx:+.0f}_{fy:.1f}", mp.bm_box((wx + sx * 0.04, fy, 1.95), (0.20, 1.45, 1.12)), iron, export_col, 0.012))
            parts.append(_part(f"Blr_GrateGlow_{sx:+.0f}_{fy:.1f}", mp.bm_box((wx + sx * 0.14, fy, 1.95), (0.12, 1.12, 0.82)), ember, export_col, 0.004))
            for gy in (-0.34, 0.0, +0.34):
                parts.append(_part(f"Blr_GrateBar_{sx:+.0f}_{fy:.1f}_{gy:+.2f}", mp.bm_box((wx + sx * 0.23, fy + gy, 1.95), (0.06, 0.08, 0.90)), iron, export_col, 0.004))

    # 2. Front Fuel Belt Hood (-2.00, -4.60, 1.00) & Coal Hopper + Front Water Pipe Port (+2.00, -4.60, 1.75)
    fx_b, fy_b = -2.00, -4.60
    parts.append(_part("Blr_FuelSill", mp.bm_box((fx_b, fy_b + 0.42, 0.45), (2.24, 1.12, 0.90)), stone, export_col, 0.02))
    parts.append(_part("Blr_FuelBed", mp.bm_box((fx_b, fy_b + 0.42, 0.94), (1.88, 1.14, 0.08)), iron, export_col, 0.008))
    for sx in (-1.0, 1.0):
        parts.append(_part(f"Blr_FuelCheek_{sx:+.0f}", mp.bm_box((fx_b + sx * 1.02, fy_b + 0.42, 1.56), (0.16, 1.12, 1.24)), iron, export_col, 0.012))
    parts.append(_part("Blr_FuelLintel", mp.bm_box((fx_b, fy_b + 0.42, 2.24), (2.24, 1.16, 0.22)), iron, export_col, 0.012))
    mp.add_port_void_plane(parts, "Blr_FuelThroat", (fx_b, fy_b + 0.90, 1.55), 1.86, 1.06, "-Y", export_col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])
    parts.append(_part("Blr_CoalHopper", mp.bm_frustum(2.35, 3.35, 1.02, 0.72, 0.74, 0.56, cx=fx_b, cy=-3.45), iron, export_col, 0.015))

    # Water Intake Port (+2.00, -4.60, 1.75) + Rear Steam Output Port (0.00, +4.60, 1.75)
    _add_pipe_port(parts, "Blr_WaterIn", (+2.00, -4.60, 1.75), -1.0, mats, export_col, is_output=False)
    _add_pipe_port(parts, "Blr_SteamOut", (0.00, +4.60, 1.75), +1.0, mats, export_col, is_output=True)

    # 3. Widened Horizontal Firetube Pressure Drum + Brass Bands + Smokebox Door (Z = 5.10m)
    for sy in (-1.95, 0.0, +1.95):
        parts.append(_part(f"Blr_Saddle_{sy:.2f}", mp.bm_box((0.0, sy, 3.68), (4.20, 0.54, 1.02)), iron, export_col, 0.018))
    parts.append(_part("Blr_DrumBody", mp.bm_cylinder((0.0, +0.20, 5.10), 2.02, 6.20, 24, "Y"), copper, export_col, 0.0, sharp_angle_deg=45.0))
    for by in (-2.55, -1.05, +0.45, +1.95, +3.10):
        parts.append(_part(f"Blr_DrumBand_{by:.2f}", mp.bm_tube_ring((0.0, by, 5.10), 2.14, 2.00, 0.24, 18, "Y"), brass, export_col, 0.0, sharp_angle_deg=45.0))

    # Domed rear & front smokebox doors + front handwheel
    parts.append(_part("Blr_FrontDoorRing", mp.bm_cylinder((0.0, -2.96, 5.10), 1.90, 0.28, 18, "Y"), iron, export_col, 0.008))
    parts.append(_part("Blr_FrontDoorHub", mp.bm_cylinder((0.0, -3.14, 5.10), 0.78, 0.22, 14, "Y"), brass, export_col, 0.008))
    parts.append(_part("Blr_DoorWheel", mp.bm_tube_ring((0.0, -3.28, 5.10), 0.46, 0.34, 0.08, 12, "Y"), brass, export_col, 0.0))
    parts.append(_part("Blr_RearDome", mp.bm_cylinder((0.0, +3.35, 5.10), 1.82, 0.36, 18, "Y", radius2=1.28), iron, export_col, 0.008))

    # 4. Twin Top Brass Steam Domes + Bourdon Pressure Gauge + Steam Whistles + Overhead Downcomer
    for dy in (-0.45, +1.85):
        parts.append(_part(f"Blr_DomeCyl_{dy:.2f}", mp.bm_cylinder((0.0, dy, 7.15), 0.94, 1.15, 16, "Z"), brass, export_col, 0.0, sharp_angle_deg=45.0))
        parts.append(_part(f"Blr_DomeCap_{dy:.2f}", mp.bm_cylinder((0.0, dy, 7.85), 0.96, 0.38, 16, "Z", radius2=0.48), copper, export_col, 0.0, sharp_angle_deg=45.0))

    # Overhead copper steam collector header bridging domes down to SteamOutput flange (0, +4.60, 1.75)
    parts.append(_part("Blr_HeaderPipeTop", mp.bm_beam((0.0, -0.45, 7.98), (0.0, +3.85, 7.98), 0.56, 0.56), copper, export_col, 0.015))
    parts.append(_part("Blr_HeaderPipeDrop", mp.bm_beam((0.0, +3.85, 7.98), (0.0, +4.06, 1.75), 0.58, 0.58), copper, export_col, 0.015))
    parts.append(_part("Blr_HeaderElbow", mp.bm_cylinder((0.0, +3.85, 7.98), 0.42, 0.65, 12, "Z"), brass, export_col, 0.01))

    # Glowing Bourdon Pressure Gauge facing forward-left (clear of DrumBand_-2.55 & FrontDoorRing -2.82 -> zero Z-fighting)
    parts.append(_part("Blr_GaugeCase", mp.bm_cylinder((-1.38, -2.76, 6.55), 0.48, 0.24, 16, "Y"), brass, export_col, 0.01))
    parts.append(_part("Blr_GaugeDial", mp.bm_cylinder((-1.38, -2.90, 6.55), 0.36, 0.06, 16, "Y"), ember, export_col, 0.004))
    parts.append(_part("Blr_GaugeStem", mp.bm_beam((-0.85, -2.55, 5.85), (-1.38, -2.76, 6.55), 0.14, 0.14), copper, export_col, 0.005))
    parts.append(_part("Blr_Whistle", mp.bm_cylinder((+0.78, +0.75, 7.45), 0.16, 0.95, 12, "Z"), brass, export_col, 0.008))

    # 5. Tall Front Smokestack Chimney rising to Z = 9.26m (within 9.30m clearance!)
    sx_c, sy_c = 0.0, -2.35
    parts.append(_part("Blr_StackPlinth", mp.bm_cylinder((sx_c, sy_c, 7.12), 0.94, 1.20, 14, "Z", radius2=0.72), iron, export_col, 0.012))
    parts.append(_part("Blr_StackShaft", mp.bm_cylinder((sx_c, sy_c, 8.30), 0.68, 1.75, 14, "Z", radius2=0.58), brick, export_col, 0.015))
    parts.append(_part("Blr_StackCrown", mp.bm_tube_ring((sx_c, sy_c, 9.16), 0.78, 0.44, 0.20, 14, "Z"), brass, export_col, 0.01))
    parts.append(_part("Blr_StackGlow", mp.bm_cylinder((sx_c, sy_c, 9.08), 0.42, 0.08, 10, "Z"), ember, export_col, 0.0))

    # Water intake feed riser connecting WaterIn (+2.00, -4.60, 1.75) up into the drum belly
    parts.append(_part("Blr_WaterFeedPipe", mp.bm_beam((+2.00, -3.75, 1.75), (+1.65, -1.85, 4.30), 0.44, 0.44), copper, export_col, 0.012))

    ucx_boxes = [
        ("UCX_SM_FF_SteamBoiler_01", (0.0, 0.0, 1.615), (7.20, 8.20, 3.23)),
        ("UCX_SM_FF_SteamBoiler_02", (0.0, 0.20, 5.35), (4.60, 6.80, 4.00)),
        ("UCX_SM_FF_SteamBoiler_03", (0.0, -2.35, 7.90), (1.70, 1.70, 2.75)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamBoiler",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=blr_ucx_bmeshes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((13.6, -14.8, 9.8)),
        target=Vector((0.0, -0.2, 4.3)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SteamBoiler.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamBoiler.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_SteamBoiler_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_SteamBoiler_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=BOILER_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_SteamBoiler.png",
    )


def _make_turbine_body_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    steel = mats["M_FF_MithrilSteel"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Corner Dressed-Stone Piers (foot_01..04) & Stepped Machine Bedplate (7.4m x 8.4m x 0.90m)
    for sname, (fx, fy, _fz) in TURBINE_SOCKETS:
        parts.append(_part(f"Trb_Pier_{sname}", mp.bm_frustum(0.0, 2.25, 0.56, 0.56, 0.44, 0.44, cx=fx, cy=fy), stone, col, 0.025, bevel_segments=1))
        parts.append(_part(f"Trb_PierCap_{sname}", mp.bm_box((fx, fy, 2.34), (0.94, 0.94, 0.20)), iron, col, 0.012))

    parts.append(_part("Trb_StonePlinth", mp.bm_box((0.0, 0.0, 0.45), (7.20, 8.20, 0.90)), stone, col, 0.03))
    parts.append(_part("Trb_BedDeck", mp.bm_box((0.0, 0.0, 0.98), (6.90, 7.80, 0.22)), basalt, col, 0.02))

    # 2. Front Steam Intake Flange at EXACT Blender (0.00, -4.60, 1.75) -> Grounded Brass Throttle Valve -> Riser -> Bolted Steam Chest on LP Casing
    _add_pipe_port(parts, "Trb_SteamIn", (0.00, -4.60, 1.75), -1.0, mats, col, is_output=False)
    parts.append(_part("Trb_IntakeCollar", mp.bm_tube_ring((0.00, -3.76, 1.75), 0.68, 0.36, 0.18, 16, "Y"), brass, col, 0.006))
    parts.append(_part("Trb_IntakeRun", mp.bm_cylinder((0.00, -3.15, 1.75), 0.42, 1.70, 16, "Y"), copper, col, 0.0, sharp_angle_deg=45.0))

    # Grounded Cast-Brass Throttle Valve & Side Handwheel at (0.00, -2.35, 1.75)
    parts.append(_part("Trb_ValvePedestal", mp.bm_box((0.00, -2.35, 1.30), (1.04, 1.04, 0.56)), iron, col, 0.015))
    parts.append(_part("Trb_ValveBodyY", mp.bm_cylinder((0.00, -2.35, 1.75), 0.54, 0.96, 16, "Y"), brass, col, 0.008, sharp_angle_deg=45.0))
    parts.append(_part("Trb_ValveBodyZ", mp.bm_cylinder((0.00, -2.35, 2.02), 0.48, 0.96, 16, "Z"), brass, col, 0.008, sharp_angle_deg=45.0))
    parts.append(_part("Trb_ValveNeckRing", mp.bm_tube_ring((0.00, -2.35, 2.50), 0.54, 0.34, 0.14, 16, "Z"), iron, col, 0.006))
    parts.append(_part("Trb_ValveStem", mp.bm_cylinder((+0.54, -2.35, 1.75), 0.09, 0.48, 10, "X"), steel, col, 0.004))
    parts.append(_part("Trb_ValveWheel", mp.bm_tube_ring((+0.78, -2.35, 1.75), 0.38, 0.30, 0.07, 16, "X"), brass, col, 0.004))
    parts.append(_part("Trb_ValveSpokeA", mp.bm_beam((+0.78, -2.70, 1.75), (+0.78, -2.00, 1.75), 0.05, 0.05), brass, col, 0.0))
    parts.append(_part("Trb_ValveSpokeB", mp.bm_beam((+0.78, -2.35, 1.40), (+0.78, -2.35, 2.10), 0.05, 0.05), brass, col, 0.0))

    # Vertical Copper Riser -> Top Brass 90-deg Elbow & Governor Dome -> Upper Horizontal Feed Pipe embedded 44-100cm deep into LP Casing
    parts.append(_part("Trb_SteamRiserVert", mp.bm_cylinder((0.00, -2.35, 3.12), 0.36, 1.65, 16, "Z"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Trb_GovElbow", mp.bm_cylinder((0.00, -2.35, 3.85), 0.46, 0.90, 16, "Z"), brass, col, 0.008, sharp_angle_deg=45.0))
    parts.append(_part("Trb_GovElbowBand", mp.bm_tube_ring((0.00, -2.35, 4.32), 0.52, 0.32, 0.14, 16, "Z"), iron, col, 0.006))
    parts.append(_part("Trb_GovDome", mp.bm_cylinder((0.00, -2.35, 4.66), 0.36, 0.62, 16, "Z"), brass, col, 0.006, sharp_angle_deg=45.0))
    parts.append(_part("Trb_GovCap", mp.bm_cylinder((0.00, -2.35, 5.10), 0.36, 0.28, 16, "Z", radius2=0.14), copper, col, 0.004, sharp_angle_deg=45.0))
    parts.append(_part("Trb_SteamFeedUpper", mp.bm_cylinder((0.00, -1.35, 3.85), 0.36, 2.00, 16, "Y"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Trb_SteamChest", mp.bm_box((0.00, -1.12, 3.74), (0.66, 0.88, 0.96)), brass, col, 0.015))
    parts.append(_part("Trb_SteamChestCollar", mp.bm_tube_ring((0.00, -1.60, 3.85), 0.46, 0.34, 0.16, 16, "Y"), iron, col, 0.006))

    # 3. Compound Steam Turbine Casing along Main Axle Y = +0.20, Z = 2.85 (centered at X = -1.55 .. +2.20)
    ax_y, ax_z = +0.20, 2.85
    # Low-pressure riveted iron scroll drum + high-pressure brass barrel
    parts.append(_part("Trb_LPCasing", mp.bm_cylinder((-0.45, ax_y, ax_z), 1.68, 2.15, 24, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    for rx in (-1.35, -0.45, +0.45):
        parts.append(_part(f"Trb_LPRib_{rx:.2f}", mp.bm_tube_ring((rx, ax_y, ax_z), 1.82, 1.62, 0.20, 20, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Trb_HPCasing", mp.bm_cylinder((+1.05, ax_y, ax_z), 1.24, 1.35, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))

    # Copper-wound Electric Dynamo Generator Housing on +X end (X = +1.70 .. +3.25)
    parts.append(_part("Trb_DynamoFrame", mp.bm_cylinder((+2.35, ax_y, ax_z), 1.36, 1.45, 20, "X"), brick, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Trb_DynamoCoil", mp.bm_cylinder((+2.35, ax_y, ax_z), 1.14, 1.62, 20, "X"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Trb_DynamoGlow", mp.bm_cylinder((+2.95, ax_y, ax_z), 0.72, 0.28, 14, "X"), ember, col, 0.0))
    parts.append(_part("Trb_Cradle_LP", mp.bm_box((-0.45, ax_y, 1.32), (1.76, 2.35, 0.56)), iron, col, 0.02))
    parts.append(_part("Trb_Cradle_Dyn", mp.bm_box((+2.35, ax_y, 1.40), (1.28, 1.95, 0.72)), iron, col, 0.02))

    # Exposed Steel Drive Shaft protruding cleanly through flywheel mount (-2.35, +0.20, 2.85) to outboard pillow bearing at X = -3.05
    parts.append(_part("Trb_DriveShaft", mp.bm_cylinder((-2.25, ax_y, ax_z), 0.26, 2.10, 14, "X"), steel, col, 0.008))
    parts.append(_part("Trb_OutboardPier", mp.bm_box((-3.05, ax_y, 1.85), (0.58, 1.35, 1.65)), stone, col, 0.02))
    parts.append(_part("Trb_OutboardBearing", mp.bm_cylinder((-3.05, ax_y, ax_z), 0.44, 0.56, 12, "X"), brass, col, 0.01))
    parts.append(_part("Trb_InboardBearing", mp.bm_cylinder((-1.62, ax_y, ax_z), 0.48, 0.42, 12, "X"), brass, col, 0.01))

    # Twin Exhaust Steam Venting Chimneys behind turbine (Z = 3.8..7.3m)
    for sx in (-0.85, +0.65):
        parts.append(_part(f"Trb_VentBase_{sx:.2f}", mp.bm_box((sx, +2.35, 2.45), (1.35, 1.35, 2.80)), brick, col, 0.02))
        parts.append(_part(f"Trb_VentPipe_{sx:.2f}", mp.bm_cylinder((sx, +2.35, 5.25), 0.56, 3.20, 14, "Z", radius2=0.48), copper, col, 0.012))
        parts.append(_part(f"Trb_VentCrown_{sx:.2f}", mp.bm_tube_ring((sx, +2.35, 6.95), 0.68, 0.42, 0.24, 14, "Z"), brass, col, 0.01))
        parts.append(_part(f"Trb_SteamArc_{sx:.2f}", mp.bm_beam((sx * 0.65, ax_y, ax_z + 1.25), (sx, +2.35, 3.55), 0.52, 0.52), iron, col, 0.012))

    # 4. Power Mast at EXACT Blender (+2.80, +3.60, 5.40) -> UE (+280, -360, 540)
    px, py, pz = +2.80, +3.60, 5.40
    parts.append(_part("Trb_PowPlinth", mp.bm_frustum(0.0, 1.55, 0.54, 0.54, 0.42, 0.42, cx=px, cy=py), stone, col, 0.02))
    parts.append(_part("Trb_PowPost", mp.bm_box((px, py, 3.35), (0.30, 0.30, 4.10)), oak, col, 0.012))
    parts.append(_part("Trb_PowBrace", mp.bm_beam((+2.35, +1.15, 2.85), (px, py, 3.10), 0.22, 0.22), iron, col, 0.01))
    parts.append(_part("Trb_PowCap", mp.bm_cylinder((px, py, pz - 0.14), 0.24, 0.26, 12, "Z"), brass, col, 0.008))
    parts.append(_part("Trb_PowTip", mp.bm_cylinder((px, py, pz + 0.04), 0.13, 0.22, 10, "Z"), copper, col, 0.006))

    return parts


def _make_turbine_flywheel_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_SteamTurbine_Flywheel centered at (0,0,0), sweeping YZ plane around X."""
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    steel = mats["M_FF_MithrilSteel"]
    parts: list[bpy.types.Object] = []

    # Heavy spoked brass-and-iron flywheel (outer R=1.95m, inner rim 1.58m)
    parts.append(_part("Fly_OuterRim", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.95, 1.56, 0.36, 24, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Fly_BrassTire", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.99, 1.88, 0.24, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Fly_Hub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.48, 0.44, 14, "X"), iron, col, 0.008))
    parts.append(_part("Fly_HubCap", mp.bm_cylinder((-0.24, 0.0, 0.0), 0.34, 0.16, 12, "X", radius2=0.18), brass, col, 0.0))

    # 8 Heavy Spoked Brass Spokes sweeping YZ plane + Offset Counterweight Sector (clear rotation cue!)
    for k in range(4):
        ang = math.radians(k * 45.0)
        dy = 1.65 * math.cos(ang)
        dz = 1.65 * math.sin(ang)
        parts.append(_part(f"Fly_Spoke_{k}", mp.bm_beam((0.0, -dy, -dz), (0.0, dy, dz), 0.18, 0.20), brass, col, 0.01))
    parts.append(_part("Fly_BalanceWeight", mp.bm_box((0.0, 0.0, -1.25), (0.28, 0.85, 0.48)), steel, col, 0.012))
    parts.append(_part("Fly_CrankPin", mp.bm_cylinder((-0.22, +0.92, 0.0), 0.16, 0.28, 10, "X"), brass, col, 0.008))

    return parts


def build_steam_turbine(skip_icons: bool = False) -> None:
    """Brass Steam Turbine (Body + Flywheel, 150 MW)."""
    # 1. Body FBX
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_body = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    body_parts = _make_turbine_body_parts(mats, col_body)
    ucx_body = [
        ("UCX_SM_FF_SteamTurbine_Body_01", (0.0, 0.0, 0.545), (7.20, 8.20, 1.09)),
        ("UCX_SM_FF_SteamTurbine_Body_02", (0.0, +0.40, 3.30), (5.60, 4.80, 4.42)),
        ("UCX_SM_FF_SteamTurbine_Body_03", (+2.80, +3.60, 2.70), (0.85, 0.85, 5.40)),
        ("UCX_SM_FF_SteamTurbine_Body_Crown", (0.0, +0.20, 6.25), (3.20, 3.60, 1.55)),
    ]
    cam_loc = Vector((13.2, -13.8, 9.2))
    target = Vector((-0.2, 0.0, 3.2))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTurbine_Body",
        parts=body_parts,
        ucx_boxes=ucx_body,
        export_col=col_body,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SteamTurbine_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamTurbine_Body.fbx",
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=TURBINE_SOCKETS,
    )

    # 2. Flywheel FBX
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_fly = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    fly_parts = _make_turbine_flywheel_parts(mats, col_fly)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTurbine_Flywheel",
        parts=fly_parts,
        ucx_boxes=[],
        export_col=col_fly,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((5.5, -5.5, 2.8)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SteamTurbine_Flywheel.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamTurbine_Flywheel.fbx",
        cam_lens=42.0,
        texels_per_meter=0.50,
    )

    # 3. Composite Assembled Icon + QA strip
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for o in _make_turbine_body_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.38, True)
        mp.apply_weighted_normals(o)
    for o in _make_turbine_flywheel_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.50, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(18.0)
        o.location = TURBINE_FLYWHEEL_MOUNT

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
    comp_blend = SCRATCH_BLEND_DIR / "Icon_SteamTurbine.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    if not skip_icons:
        toolkit.cmd_render_icon(comp_blend, ICON_DIR / "T_Icon_SteamTurbine_256.png", ICON_DIR / "T_Icon_SteamTurbine_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SteamTurbine.png", cam_loc, target, cam_lens=40.0)


def _oct_ring_frustum(z0: float, z1: float, r0: float, r1: float) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bot, top = [], []
    for k in range(8):
        th = math.radians(22.5 + k * 45.0)
        bot.append(bm.verts.new((r0 * math.cos(th), r0 * math.sin(th), z0)))
        top.append(bm.verts.new((r1 * math.cos(th), r1 * math.sin(th), z1)))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    return bm


def _make_masonry_wm_tower_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    cobble = mats["M_FF_StoneCobble"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Corner Dressed-Stone Bastion Piers over exact foot_01..04 (+-2.45, +-2.45, 1.00)
    for sname, (fx, fy, _fz) in MASONRY_WM_SOCKETS:
        parts.append(_part(f"Mwm_Pier_{sname}", mp.bm_frustum(0.0, 2.85, 0.56, 0.56, 0.42, 0.42, cx=fx, cy=fy), stone, col, 0.025))
        parts.append(_part(f"Mwm_PierCap_{sname}", mp.bm_box((fx, fy, 2.95), (0.94, 0.94, 0.22)), iron, col, 0.012))

    # 2. Octagonal Stone Smock Base (Z = 0..4.8m) & Tall Dressed-Stone Tower Shaft (Z = 4.8..12.2m)
    parts.append(_part("Mwm_OctPlinth", _oct_ring_frustum(0.0, 1.25, 3.18, 3.05), cobble, col, 0.03, bevel_segments=1))
    parts.append(_part("Mwm_OctLower", _oct_ring_frustum(1.25, 5.20, 2.88, 2.48), stone, col, 0.025, bevel_segments=1))
    parts.append(_part("Mwm_OctUpper", _oct_ring_frustum(5.20, 12.20, 2.38, 1.88), stone, col, 0.025, bevel_segments=1))

    # Iron tension hoops & carved oak doorway + ember-lit mullioned windows
    for hz, hr in ((3.20, 2.74), (5.10, 2.52), (10.80, 2.02)):
        parts.append(_part(f"Mwm_IronHoop_{hz:.1f}", mp.bm_tube_ring((0.0, 0.0, hz), hr, hr - 0.14, 0.18, 16, "Z"), iron, col, 0.0))

    # Front oak doorway arch & mullioned windows
    parts.append(_part("Mwm_DoorFrame", mp.bm_box((+2.68, 0.0, 1.55), (0.34, 1.38, 2.10)), stone, col, 0.02))
    parts.append(_part("Mwm_DoorLeaf", mp.bm_box((+2.72, 0.0, 1.48), (0.14, 1.02, 1.88)), oak, col, 0.01))
    mp.add_mullioned_window(parts, "Mwm_WinF", (+2.12, 0.0, 7.25), 0.72, 1.15, 0.22, "+X", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "Mwm_WinR", (-2.12, 0.0, 7.25), 0.72, 1.15, 0.22, "-X", oak, iron, ember, col)

    # 3. Cantilevered Octagonal Reefing Gallery Deck at Z = 6.55m (Top Rail Z = 7.30m, 0.69m below lowest sail tip 8.06m)
    parts.append(_part("Mwm_GalleryDeck", _oct_ring_frustum(6.20, 6.55, 3.05, 3.05), oak, col, 0.015))
    parts.append(_part("Mwm_GalleryRail", mp.bm_tube_ring((0.0, 0.0, 7.30), 2.98, 2.86, 0.14, 16, "Z"), brass, col, 0.0))
    for k in range(8):
        th = math.radians(k * 45.0)
        rx, ry = 2.92 * math.cos(th), 2.92 * math.sin(th)
        parts.append(_part(f"Mwm_GalPost_{k}", mp.bm_box((rx, ry, 6.92), (0.14, 0.14, 0.78)), oak, col, 0.0))
        parts.append(_part(f"Mwm_GalCorbel_{k}", mp.bm_beam((2.15 * math.cos(th), 2.15 * math.sin(th), 5.25), (rx, ry, 6.25), 0.20, 0.20), oak, col, 0.0))

    # 4. Copper-Clad Dome Turret Cap (Z = 12.2..16.4m) + Brass Windshaft Bearing + Rear Fantail Vane
    parts.append(_part("Mwm_CapCurb", mp.bm_cylinder((0.0, 0.0, 12.45), 2.04, 0.56, 16, "Z"), brass, col, 0.0))
    parts.append(_part("Mwm_CapBody", mp.bm_cylinder((0.0, 0.0, 13.55), 1.98, 1.75, 20, "Z", radius2=1.78), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Mwm_CapCone", mp.bm_cylinder((0.0, 0.0, 15.05), 1.94, 1.35, 20, "Z", radius2=0.35), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Mwm_FinialSpire", mp.bm_cylinder((0.0, 0.0, 16.05), 0.24, 0.95, 12, "Z", radius2=0.04), brass, col, 0.0))

    # Windshaft housing at (+2.18, 0.0, 13.60) receiving Sail Hub at (+2.25, 0.0, 13.60)
    parts.append(_part("Mwm_ShaftBox", mp.bm_box((+1.65, 0.0, 13.60), (1.05, 0.78, 0.74)), iron, col, 0.01))
    parts.append(_part("Mwm_ShaftFlange", mp.bm_cylinder((+2.18, 0.0, 13.60), 0.42, 0.28, 14, "X"), brass, col, 0.0))

    # Ornate Rear Brass/Oak Fantail Rudder Wheel at X = -3.15, Z = 14.30
    for sy in (-0.42, +0.42):
        parts.append(_part(f"Mwm_TailBoom_{sy:.2f}", mp.bm_beam((-1.55, sy, 13.20), (-3.15, sy * 0.4, 14.30), 0.16, 0.16), iron, col, 0.0))
    parts.append(_part("Mwm_FantailRim", mp.bm_tube_ring((-3.25, 0.0, 14.30), 1.05, 0.88, 0.14, 14, "X"), brass, col, 0.0))
    parts.append(_part("Mwm_FantailHub", mp.bm_cylinder((-3.25, 0.0, 14.30), 0.22, 0.28, 10, "X"), iron, col, 0.0))
    for fk in range(4):
        ang = math.radians(fk * 45.0)
        dy, dz = 0.94 * math.cos(ang), 0.94 * math.sin(ang)
        parts.append(_part(f"Mwm_FanBlade_{fk}", mp.bm_beam((-3.25, -dy, 14.30 - dz), (-3.25, dy, 14.30 + dz), 0.08, 0.14), oak, col, 0.0))

    # 5. Grounded Power Mast at EXACT Blender (0.00, -3.10, 4.40) -> UE (0, +310, +440)
    pm_x, pm_y, pm_z = 0.0, -3.10, 4.40
    parts.append(_part("Mwm_PowPlinth", mp.bm_frustum(0.0, 1.35, 0.56, 0.56, 0.40, 0.40, cx=pm_x, cy=pm_y), stone, col, 0.02))
    parts.append(_part("Mwm_PowPost", mp.bm_box((pm_x, pm_y, 2.75), (0.30, 0.30, 3.15)), oak, col, 0.012))
    parts.append(_part("Mwm_PowBrace", mp.bm_beam((0.0, -2.55, 2.65), (pm_x, pm_y, 3.85), 0.20, 0.20), iron, col, 0.008))
    parts.append(_part("Mwm_PowCap", mp.bm_cylinder((pm_x, pm_y, pm_z - 0.12), 0.24, 0.24, 12, "Z"), brass, col, 0.008))
    parts.append(_part("Mwm_PowTip", mp.bm_cylinder((pm_x, pm_y, pm_z + 0.04), 0.12, 0.20, 10, "Z"), copper, col, 0.005))

    return parts


def _make_cloth_panel_bm(r0: float, r1: float, y0: float, y1: float, x_center: float, thickness: float = 0.028) -> bmesh.types.BMesh:
    bm = bmesh.new()
    hx = thickness * 0.5
    bow = 0.032
    pts_f = [
        (x_center + hx, y0, r0),
        (x_center + hx + bow, 0.5 * (y0 + y1), r0),
        (x_center + hx, y1, r0),
        (x_center + hx, y1 * 0.94, r1),
        (x_center + hx + bow, 0.5 * (y0 + y1 * 0.94), r1),
        (x_center + hx, y0, r1),
    ]
    vf = [bm.verts.new(p) for p in pts_f]
    vb = [bm.verts.new((p[0] - thickness, p[1], p[2])) for p in pts_f]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    for i in range(6):
        inext = (i + 1) % 6
        bm.faces.new((vf[i], vb[i], vb[inext], vf[inext]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    y_span, r_span = max(abs(y1 - y0), 1e-4), max(abs(r1 - r0), 1e-4)
    for face in bm.faces:
        face[tag_layer] = 1
        for loop in face.loops:
            co = loop.vert.co
            loop[uv_layer].uv = (((co.y - y0) / y_span) * 0.50, ((co.z - r0) / r_span) * 1.50)
    return bm


def _make_masonry_wm_sail_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_MasonryWindmill_Sails centered at (0,0,0), radius 5.5m, sweeping YZ plane."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    canvas = mats["M_FF_SailCanvas"]
    parts: list[bpy.types.Object] = []

    parts.append(_part("Msail_Shaft", mp.bm_cylinder((0.10, 0.0, 0.0), 0.22, 0.90, 16, "X"), iron, col, 0.01))
    parts.append(_part("Msail_Hub", mp.bm_cylinder((0.46, 0.0, 0.0), 0.44, 0.42, 12, "X"), oak, col, 0.015))
    parts.append(_part("Msail_HubBand", mp.bm_cylinder((0.60, 0.0, 0.0), 0.46, 0.14, 14, "X"), brass, col, 0.008))
    parts.append(_part("Msail_NoseCap", mp.bm_cylinder((0.80, 0.0, 0.0), 0.34, 0.28, 14, "X", radius2=0.10), brass, col, 0.01))

    tilt_m = Matrix.Rotation(math.radians(14.0), 4, "Z")
    for k in range(4):
        arm_rot = Matrix.Rotation(math.radians(k * 90.0), 4, "X")
        arm_parts: list[bpy.types.Object] = []
        arm_parts.append(_part(f"Msail_Stock_{k}", mp.bm_beam((0.48, 0.0, 0.26), (0.48, 0.0, 5.48), 0.24, 0.20), oak, col, 0.0))
        arm_parts.append(_part(f"Msail_BrassStrut_{k}", mp.bm_beam((0.60, 0.0, 0.32), (0.60, 0.0, 5.20), 0.09, 0.06), brass, col, 0.0))
        # Shuttered sail cloth from r = 1.15m .. 5.38m, width +0.08..+1.38m
        arm_parts.append(_part(f"Msail_LeadHem_{k}", mp.bm_beam((0.52, -0.22, 1.15), (0.52, -0.22, 5.38), 0.08, 0.08), oak, col, 0.0))
        arm_parts.append(_part(f"Msail_TrailHem_{k}", mp.bm_beam((0.52, +1.36, 1.15), (0.52, +1.28, 5.38), 0.08, 0.08), oak, col, 0.0))
        for j, zr in enumerate((1.15, 2.20, 3.25, 4.30, 5.35)):
            y_end = 1.36 if j < 2 else 1.28
            arm_parts.append(_part(f"Msail_Bar_{k}_{j}", mp.bm_beam((0.52, -0.22, zr), (0.52, y_end, zr), 0.07, 0.07), oak, col, 0.0))
        arm_parts.append(_part(f"Msail_Cloth_{k}", _make_cloth_panel_bm(1.18, 5.32, +0.08, +1.30, 0.50), canvas, col, 0.0))

        full_m = arm_rot @ tilt_m
        for ap in arm_parts:
            ap.matrix_world = full_m
        bpy.ops.object.select_all(action="DESELECT")
        for ap in arm_parts:
            ap.select_set(True)
        bpy.context.view_layer.objects.active = arm_parts[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        parts.extend(arm_parts)

    return parts


def build_masonry_windmill() -> None:
    """Tall Dressed-Stone Smock Windmill (SM_FF_MasonryWindmill_{Tower,Sails}, 45-75 MW)."""
    cam_loc = Vector((20.5, -18.5, 13.8))
    target = Vector((0.4, -0.1, 9.6))

    # 1. Tower FBX
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_t = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    tower_parts = _make_masonry_wm_tower_parts(mats, col_t)
    ucx_t = [
        ("UCX_SM_FF_MasonryWindmill_Tower_01", (0.0, 0.0, 2.40), (5.80, 5.80, 4.80)),
        ("UCX_SM_FF_MasonryWindmill_Tower_02", (0.0, 0.0, 9.20), (4.40, 4.40, 8.80)),
        ("UCX_SM_FF_MasonryWindmill_Tower_03", (0.0, -3.10, 2.20), (0.80, 0.80, 4.40)),
        ("UCX_SM_FF_MasonryWindmill_Tower_Cap", (0.0, 0.0, 15.00), (3.40, 3.40, 2.90)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MasonryWindmill_Tower",
        parts=tower_parts,
        ucx_boxes=ucx_t,
        export_col=col_t,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_MasonryWindmill_Tower.blend",
        fbx_out=EXPORT_DIR / "SM_FF_MasonryWindmill_Tower.fbx",
        cam_lens=38.0,
        texels_per_meter=0.35,
        sockets=MASONRY_WM_SOCKETS,
    )

    # 2. Sails FBX
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    sail_parts = _make_masonry_wm_sail_parts(mats, col_s)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MasonryWindmill_Sails",
        parts=sail_parts,
        ucx_boxes=[],
        export_col=col_s,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((11.5, -11.5, 4.5)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_MasonryWindmill_Sails.blend",
        fbx_out=EXPORT_DIR / "SM_FF_MasonryWindmill_Sails.fbx",
        cam_lens=40.0,
        texels_per_meter=0.45,
    )

    # 3. Composite Assembled Icon + QA strip
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_c = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for o in _make_masonry_wm_tower_parts(mats, col_c):
        mp.apply_box_uv(o.data, 0.35, True)
        mp.apply_weighted_normals(o)
    for o in _make_masonry_wm_sail_parts(mats, col_c):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(22.0)
        o.location = MASONRY_WM_SAIL_MOUNT

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 38.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MACHINE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_MasonryWindmill.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, ICON_DIR / "T_Icon_MasonryWindmill_256.png", ICON_DIR / "T_Icon_MasonryWindmill_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_MasonryWindmill.png", cam_loc, target, cam_lens=38.0)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_boiler = "--only-boiler" in argv
    only_windmill = "--only-windmill" in argv
    only_boiler_turbine = "--only-boiler-turbine" in argv
    skip_icons = "--skip-icons" in argv
    if only_boiler_turbine:
        build_steam_boiler(skip_icons=skip_icons)
        build_steam_turbine(skip_icons=skip_icons)
        return 0
    if not only_windmill:
        build_steam_boiler(skip_icons=skip_icons)
    if not only_boiler and not only_windmill:
        build_steam_turbine(skip_icons=skip_icons)
    if not only_boiler:
        build_masonry_windmill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
