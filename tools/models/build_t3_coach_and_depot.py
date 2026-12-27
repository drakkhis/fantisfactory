#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for final Tier 3 Transportation assets:
  1. SM_FF_CoachDepot (replaces TruckStation_static on Build_TruckStation_C)
       - Identity proxy: Actor (ax, ay, az) cm -> Blender (+ax/100, -ay/100, +az/100)
       - 6 exact SOCKET_foot_01..06 piers
       - 5 rear conveyor hoods at Y_bl ~= +10.05m (Input0..2, Output0..1)
       - Flush rear ladder bay (+0.50, +11.00, +5.00), power pylon (-2.512, +9.935, +10.685),
         production indicator cupola (+1.058, +8.418, +9.103)
       - Truck-safe open drive-through bay (LegacyDockArea (+1.892, -0.463, +2.40)):
         building sits behind Y_bl >= +4.55m; cantilevered crane & canopy stay >= +7.50m Z,
         clearing both Steam Coach and Heavy Truck (10.81 x 6.64 x 5.53m).
  2. SM_FF_SteamCoach_Wheel / SM_FF_SteamCoach_Body / SM_FF_SteamCoach_Proxy
       - CRITICAL: Never call center_xy_and_ground_z0 on SteamCoach meshes!
       - Body keeps exact (0, 0, 0) BodyJoint origin; Wheel keeps exact (0, 0, 0) axle origin,
         radius = 0.655m, symmetric +/-Y, axle along Y.

Strict rules:
  - Reuses ONLY existing shared M_FF_* materials (0 new ShaderMaps).
  - <= 12,000 tris per hero / proxy mesh (<= 1,500 wheel, <= 8,000 body).
  - Exports .blend, .fbx, 256/512px icons, and 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t3_coach_and_depot.py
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

MACHINE_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "machines"
VEHICLE_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "vehicles"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"

COACH_DEPOT_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-1.2143, +11.0920, +1.00)),
    ("foot_02", (-4.9678, +8.0233, +1.00)),
    ("foot_03", (+9.9885, +8.0223, +1.00)),
    ("foot_04", (+4.9837, +4.9457, +1.00)),
    ("foot_05", (-1.2147, +4.9547, +1.00)),
    ("foot_06", (+4.9833, +11.0870, +1.00)),
]

WHEEL_OFFSET_FL = (+1.0783, +1.2471, +0.6550)
WHEEL_OFFSET_FR = (+1.0783, -1.2471, +0.6550)
WHEEL_OFFSET_BL = (-1.0792, +1.2470, +0.6550)
WHEEL_OFFSET_BR = (-1.0792, -1.2470, +0.6550)

DEPOT_LIGHTS = [
    ("Studio_Key_Light", Vector((24.0, -22.0, 22.0)), 8200.0, 12.0),
    ("Studio_Fill_Light", Vector((-20.0, -14.0, 14.0)), 3400.0, 14.0),
    ("Studio_Rim_Light", Vector((-14.0, 22.0, 18.0)), 4500.0, 11.0),
]

COACH_LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -8.5, 9.5)), 2200.0, 5.5),
    ("Studio_Fill_Light", Vector((-7.5, -6.5, 6.0)), 950.0, 6.5),
    ("Studio_Rim_Light", Vector((-6.0, 8.0, 8.0)), 1350.0, 5.0),
]


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_angle_deg: float = 38.0,
) -> bpy.types.Object:
    """Create part capping bevel_segments at 1 so high-detail assets stay cleanly inside poly budget."""
    return mp.create_part(
        name=name,
        bm=bm,
        mat=mat,
        col=col,
        bevel_width=bevel_width,
        smooth=smooth,
        bevel_segments=min(bevel_segments, 1),
        sharp_angle_deg=sharp_angle_deg,
    )


def _add_rear_conveyor_hood(
    parts: list[bpy.types.Object],
    tag: str,
    cx: float,
    port_y: float,
    port_z: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    with_roof_cap: bool = True,
    is_output: bool = False,
) -> None:
    """Build 1.88m clear-interior stone & metal conveyor hood opening cleanly toward +Y (Input=Iron, Output=Brass)."""
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]

    y_outer = port_y + 0.14
    depth = 1.02
    ym = y_outer - depth * 0.5
    y_throat = y_outer - 0.92
    z_bed = port_z - 0.06

    # Solid sill masonry under lower ports or intermediate sill beam under upper ports
    if port_z < 1.50:
        parts.append(_part(f"Dep_Sill_{tag}", mp.bm_box((cx, ym, 0.50), (2.40, depth, 0.80)), stone, col, 0.015))
    else:
        parts.append(_part(f"Dep_Sill_{tag}", mp.bm_box((cx, ym, port_z - 0.34), (2.40, depth, 0.48)), stone, col, 0.015))

    parts.append(_part(f"Dep_Bed_{tag}", mp.bm_box((cx, ym, z_bed), (1.92, depth + 0.02, 0.08)), frame_mat, col))
    for sx in (-1.0, 1.0):
        parts.append(_part(f"Dep_Cheek_{tag}_{sx}", mp.bm_box((cx + sx * 1.08, ym, port_z + 0.56), (0.28, depth, 1.18)), frame_mat, col, 0.01))
        parts.append(_part(f"Dep_Trim_{tag}_{sx}", mp.bm_box((cx + sx * 1.10, y_outer - 0.075, port_z + 0.56), (0.14, 0.20, 1.20)), frame_mat, col))
    parts.append(_part(f"Dep_Lintel_{tag}", mp.bm_box((cx, ym + 0.02, port_z + 1.24), (2.46, depth + 0.06, 0.20)), frame_mat, col, 0.01))
    if with_roof_cap:
        parts.append(_part(f"Dep_HoodCap_{tag}", mp.bm_box((cx, ym, port_z + 1.50), (2.36, depth - 0.06, 0.32)), brick, col, 0.015))
    mp.add_port_void_plane(parts, f"Dep_Throat_{tag}", (cx, y_throat, port_z + 0.56), 1.86, 1.08, "+Y", col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])


def _add_crate_stack(
    parts: list[bpy.types.Object],
    prefix: str,
    x: float,
    y: float,
    z_floor: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Place bound oak freight crate and iron-hooped barrel onto dock platform."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    leather = mats["M_FF_Leather"]

    parts.append(_part(f"{prefix}_CrateL", mp.bm_box((x, y, z_floor + 0.42), (0.88, 0.84, 0.84)), oak, col, 0.015))
    parts.append(_part(f"{prefix}_CrateBand", mp.bm_box((x, y, z_floor + 0.42), (0.91, 0.87, 0.12)), iron, col))
    parts.append(_part(f"{prefix}_CrateTop", mp.bm_box((x + 0.06, y - 0.04, z_floor + 1.08), (0.58, 0.58, 0.48), rot_deg=(0.0, 0.0, 14.0)), leather, col, 0.015))
    bx, by = x + 0.82, y + 0.08
    parts.append(_part(f"{prefix}_Barrel", mp.bm_cylinder((bx, by, z_floor + 0.44), 0.30, 0.86, 12, "Z"), oak, col))
    for bz in (0.18, 0.70):
        parts.append(_part(f"{prefix}_Hoop_{bz}", mp.bm_tube_ring((bx, by, z_floor + bz), 0.315, 0.285, 0.07, 12, "Z"), iron, col))


def _bm_extruded_quad_slab(
    top_pts: list[tuple[float, float, float]],
    thickness_z: float = 0.18,
) -> bmesh.types.BMesh:
    """Create a solid prism slab extruded straight down by thickness_z from 4 top vertices."""
    bm = bmesh.new()
    top = [bm.verts.new(p) for p in top_pts]
    bot = [bm.verts.new((p[0], p[1], p[2] - thickness_z)) for p in top_pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_gable_triangle_x(
    cx: float,
    y_min: float,
    y_max: float,
    z_base: float,
    z_peak: float,
    thickness_x: float = 0.24,
) -> bmesh.types.BMesh:
    """Create a solid triangular gable infill prism perpendicular to X."""
    bm = bmesh.new()
    ym = 0.5 * (y_min + y_max)
    hx = 0.5 * thickness_x
    l_pts = [(cx - hx, y_min, z_base), (cx - hx, y_max, z_base), (cx - hx, ym, z_peak)]
    r_pts = [(cx + hx, y_min, z_base), (cx + hx, y_max, z_base), (cx + hx, ym, z_peak)]
    lv = [bm.verts.new(p) for p in l_pts]
    rv = [bm.verts.new(p) for p in r_pts]
    bm.faces.new(lv)
    bm.faces.new(list(reversed(rv)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((lv[i], lv[j], rv[j], rv[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_oriented_sleeve(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    length: float,
    segments: int = 10,
) -> bmesh.types.BMesh:
    """Create a cylinder sleeve centered at midpoint of p0..p1 and oriented along (p1 - p0)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    mid = (v0 + v1) * 0.5
    direction = (v1 - v0).normalized()
    rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(direction)
    mat = Matrix.Translation(mid) @ rot_q.to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=mat,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_lantern(
    parts: list[bpy.types.Object],
    prefix: str,
    pos: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    scale: float = 1.0,
) -> None:
    """Create a hanging wrought-iron & ember-glass coachman lantern."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    lx, ly, lz = pos
    parts.append(_part(f"{prefix}_Cap", mp.bm_cylinder((lx, ly, lz + 0.16 * scale), 0.20 * scale, 0.10 * scale, 8, "Z", radius2=0.05 * scale), brass, col))
    parts.append(_part(f"{prefix}_Core", mp.bm_cylinder((lx, ly, lz), 0.13 * scale, 0.24 * scale, 8, "Z"), ember, col, smooth=False))
    parts.append(_part(f"{prefix}_Base", mp.bm_box((lx, ly, lz - 0.14 * scale), (0.28 * scale, 0.28 * scale, 0.07 * scale)), iron, col))


def build_coach_depot() -> None:
    """Build Coach Depot (SM_FF_CoachDepot) replacing TruckStation_static on Build_TruckStation_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    cobble = mats["M_FF_StoneCobble"]
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Six dressed-stone foundation piers at exact Build_TruckStation_C foot_01..06 coordinates
    # Check clearance: Belts leave from (-3, 10.05), (+3, 10.05), (+7, 10.05) toward +Y,
    # while foot_01 (-1.21, 11.09) & foot_06 (+4.98, 11.09) sit cleanly between lanes (w=0.92m).
    for sname, (fx, fy, _fz) in COACH_DEPOT_SOCKETS:
        parts.append(_part(f"Dep_Pier_{sname}", mp.bm_frustum(0.0, 1.00, 0.50, 0.50, 0.42, 0.42, cx=fx, cy=fy), stone, export_col, 0.015))
        parts.append(_part(f"Dep_PierCap_{sname}", mp.bm_box((fx, fy, 1.04), (0.92, 0.92, 0.14)), iron, export_col))

    # 2. Raised stone & oak loading dock deck strictly at Y_bl >= +4.65m (leaving Y < +4.50m completely open!)
    # Central main hall apron spans X = [-4.60, +9.60], Y = [+4.70, +9.25], Z = [0.46, 1.02]
    parts.append(_part("Dep_MainPlinth", mp.bm_box((+2.20, +6.98, 0.72), (13.60, 4.55, 0.54)), stone, export_col, 0.02))
    # Wing foundation ties bridging to outer feet (-4.97, +8.02) and (+9.99, +8.02)
    parts.append(_part("Dep_WingTieW", mp.bm_box((-3.20, +6.55, 0.72), (3.80, 3.15, 0.52)), cobble, export_col, 0.015))
    parts.append(_part("Dep_WingTieE", mp.bm_box((+7.60, +6.55, 0.72), (4.80, 3.15, 0.52)), cobble, export_col, 0.015))
    # Elevated timber dock terrace flush in front of freight house (Y = +4.65 .. +6.10, Z = 1.04m)
    parts.append(_part("Dep_DockDeck", mp.bm_box((+1.85, +5.38, 1.03), (7.60, 1.48, 0.14)), planks, export_col, 0.015))
    # Heavy oak & iron dock bumper rail along front edge (Y = +4.66m, never < +4.55m!)
    parts.append(_part("Dep_DockBumper", mp.bm_box((+1.85, +4.69, 1.14), (7.40, 0.18, 0.22)), oak, export_col, 0.012))
    for bx in (-1.40, +0.20, +1.85, +3.50, +5.15):
        parts.append(_part(f"Dep_BumperStrap_{bx}", mp.bm_box((bx, +4.69, 1.14), (0.14, 0.24, 0.26)), iron, export_col))

    # 3. Main Freight Hall & Dispatch House (X = -1.65 .. +5.45, Y = +6.05 .. +9.25, Z = 1.05 .. 7.35m)
    parts.append(_part("Dep_HallStoneLower", mp.bm_box((+1.90, +7.65, 2.55), (7.10, 3.20, 3.00)), stone, export_col, 0.02))
    parts.append(_part("Dep_HallBrickUpper", mp.bm_box((+1.90, +7.65, 5.70), (6.90, 3.04, 3.30)), brick, export_col, 0.02))
    parts.append(_part("Dep_HallCornice", mp.bm_box((+1.90, +7.65, 7.36), (7.30, 3.35, 0.24)), stone, export_col, 0.015))

    # Inner timber framing pilasters on front dock facade (outer corners become full stone buttress piers!)
    for px in (+0.15, +3.65):
        parts.append(_part(f"Dep_FrontPilaster_{px}", mp.bm_box((px, +6.08, 4.20), (0.36, 0.24, 6.20)), oak, export_col, 0.015))
    parts.append(_part("Dep_MidTimberBeam", mp.bm_box((+1.90, +6.06, 4.10), (7.20, 0.24, 0.28)), oak, col=export_col, bevel_width=0.012))

    # Arched Double Oak Freight Doors centered at X = +1.90 on dock wall (Y = +6.02m)
    parts.append(_part("Dep_DoorFrame", mp.bm_box((+1.90, +6.00, 2.50), (2.75, 0.24, 2.85)), stone, export_col, 0.015))
    parts.append(_part("Dep_DoorLeafL", mp.bm_box((+1.26, +5.95, 2.42), (1.14, 0.16, 2.56)), oak, export_col, 0.01))
    parts.append(_part("Dep_DoorLeafR", mp.bm_box((+2.54, +5.95, 2.42), (1.14, 0.16, 2.56)), oak, export_col, 0.01))
    for dy in (1.75, 2.95):
        parts.append(_part(f"Dep_DoorStrap_{dy}", mp.bm_box((+1.90, +5.86, dy), (2.36, 0.06, 0.12)), iron, export_col))
    for hx in (+1.68, +2.12):
        parts.append(_part(f"Dep_DoorPull_{hx}", mp.bm_box((hx, +5.83, 2.28), (0.08, 0.08, 0.26)), brass, export_col))
    # Upper-floor dispatch mullioned windows facing the loading lane (-Y) & east/west flanks
    mp.add_mullioned_window(parts, "Dep_WinFrontL", (-0.70, 6.10, 5.55), 1.05, 1.25, 0.26, "-Y", oak, iron, ember, export_col)
    mp.add_mullioned_window(parts, "Dep_WinFrontC", (+1.90, 6.10, 5.55), 1.20, 1.35, 0.26, "-Y", oak, iron, ember, export_col)
    mp.add_mullioned_window(parts, "Dep_WinFrontR", (+4.50, 6.10, 5.55), 1.05, 1.25, 0.26, "-Y", oak, iron, ember, export_col)

    # Stacked cargo crates & barrels on dock terrace (shifted cleanly inward of corner stone buttresses!)
    _add_crate_stack(parts, "Dep_CargoW", -0.78, 5.18, 1.10, mats, export_col)
    _add_crate_stack(parts, "Dep_CargoE", +3.72, 5.20, 1.10, mats, export_col)

    # 4. Pitched Slate & Copper-Ridge Hall Roof (eave Z=7.46, ridge Z=9.35 along X axis) + Solid Gable Ends
    half_run = 1.95
    rise = 1.89
    slope_len = math.hypot(half_run, rise)
    slope_deg = math.degrees(math.atan2(rise, half_run))
    for sgn, rname in ((-1.0, "Front"), (1.0, "Rear")):
        parts.append(
            _part(
                f"Dep_HallRoof_{rname}",
                mp.bm_box((+1.90, +7.65 + sgn * 0.975, 8.405), (7.55, slope_len, 0.20), rot_deg=(-sgn * slope_deg, 0.0, 0.0)),
                basalt,
                export_col,
                0.015,
            )
        )
    parts.append(_part("Dep_HallRidge", mp.bm_box((+1.90, +7.65, 9.38), (7.72, 0.34, 0.26)), copper, export_col, 0.015))
    # Close East & West Main Hall roof gable ends with solid brick triangular pediments (zero hollow black voids)
    for g_tag, gx_end in (("W", -1.52), ("E", +5.32)):
        parts.append(_part(f"Dep_HallGableWall_{g_tag}", _bm_gable_triangle_x(gx_end, +6.15, +9.15, 7.42, 9.28, 0.24), brick, export_col, 0.0, smooth=False))
    mp.add_gable_roof_details(parts, "Dep_HallGable", (+1.90, +7.65), 7.46, 9.35, 3.80, 7.40, "X", oak, iron, export_col, n_rafters=5, beam_t=0.14)

    # 5. West Dispatch Bastion & Power Mast Wing (X = -4.90 .. -1.65, Y = +5.65 .. +9.25)
    parts.append(_part("Dep_WestWingStone", mp.bm_box((-3.25, +7.55, 2.35), (3.15, 3.30, 2.65)), stone, export_col, 0.02))
    parts.append(_part("Dep_WestWingBrick", mp.bm_box((-3.25, +7.55, 4.65), (2.95, 3.08, 2.05)), brick, export_col, 0.02))
    parts.append(_part("Dep_WestRoof", mp.bm_box((-3.25, +7.55, 5.95), (3.30, 3.40, 0.56), rot_deg=(-12.0, 0.0, 0.0)), basalt, export_col, 0.015))
    mp.add_mullioned_window(parts, "Dep_WinWest", (-4.72, 7.55, 4.60), 1.00, 1.15, 0.24, "-X", oak, iron, ember, export_col)
    # Power Input Insulator Pylon reaching exact PowerInput at (-2.5119, +9.9352, +10.6846)
    parts.append(_part("Dep_PowerBase", mp.bm_box((-2.512, +8.85, 6.45), (0.68, 0.68, 0.65)), iron, export_col, 0.015))
    parts.append(_part("Dep_PowerMast", mp.bm_beam((-2.512, +8.85, 6.60), (-2.512, +9.935, 10.35), 0.24, 0.24), iron, export_col, 0.01))
    parts.append(_part("Dep_PowerStay", mp.bm_beam((-2.512, +8.00, 6.15), (-2.512, +9.62, 9.40), 0.12, 0.12), iron, export_col))
    parts.append(_part("Dep_PowerCollar", mp.bm_cylinder((-2.512, +9.935, 10.30), 0.24, 0.28, 12, "Z"), brass, export_col))
    parts.append(_part("Dep_PowerCap", mp.bm_frustum(10.42, 10.72, 0.20, 0.20, 0.09, 0.09, cx=-2.512, cy=+9.935), copper, export_col))

    # 6. East Steam-Winch & Coal Bunker Wing (X = +5.45 .. +9.75, Y = +5.65 .. +9.25)
    parts.append(_part("Dep_EastWingStone", mp.bm_box((+7.55, +7.55, 2.35), (4.20, 3.30, 2.65)), stone, export_col, 0.02))
    parts.append(_part("Dep_EastWingBrick", mp.bm_box((+7.55, +7.55, 4.45), (3.96, 3.04, 1.75)), brick, export_col, 0.02))
    parts.append(_part("Dep_EastRoof", mp.bm_box((+7.55, +7.55, 5.58), (4.30, 3.35, 0.52), rot_deg=(-11.0, 0.0, 0.0)), basalt, export_col, 0.015))
    # Steam-winch donkey boiler, smokestack, brass cable drum & glow firebox on East Wing
    parts.append(_part("Dep_DonkeyBoiler", mp.bm_cylinder((+7.45, +6.18, 4.10), 0.72, 2.35, 14, "X"), copper, export_col))
    for bx in (+6.65, +7.45, +8.25):
        parts.append(_part(f"Dep_DonkeyBand_{bx}", mp.bm_tube_ring((bx, +6.18, 4.10), 0.76, 0.70, 0.14, 14, "X"), brass, export_col))
    parts.append(_part("Dep_DonkeyFirebox", mp.bm_box((+7.45, +5.85, 3.55), (0.95, 0.24, 0.42)), ember, export_col, smooth=False))
    parts.append(_part("Dep_EastChimneyBase", mp.bm_box((+8.95, +8.20, 6.20), (1.15, 1.15, 1.80)), brick, export_col, 0.02))
    parts.append(_part("Dep_EastChimneyStack", mp.bm_frustum(7.05, 9.25, 0.52, 0.52, 0.38, 0.38, cx=+8.95, cy=+8.20), iron, export_col, 0.01))
    parts.append(_part("Dep_EastChimneyCrown", mp.bm_cylinder((+8.95, +8.20, 9.32), 0.48, 0.22, 12, "Z", radius2=0.58), brass, export_col))
    # Winch drum shifted east (+6.45) to clear East stone buttress and visually feed East turret pulley
    parts.append(_part("Dep_WinchDrum", mp.bm_cylinder((+6.45, +6.05, 6.50), 0.48, 1.10, 12, "X"), brass, export_col))

    # 7. Five Rear Conveyor Port Hoods (opening cleanly toward +Y_bl) + Rear Ladder Tower
    _add_rear_conveyor_hood(parts, "In0_Fuel", +7.00, +10.0525, +1.00, mats, export_col, with_roof_cap=True, is_output=False)
    _add_rear_conveyor_hood(parts, "In1", +3.00, +10.0463, +1.00, mats, export_col, with_roof_cap=False, is_output=False)
    _add_rear_conveyor_hood(parts, "In2", +3.00, +10.0463, +3.00, mats, export_col, with_roof_cap=True, is_output=False)
    _add_rear_conveyor_hood(parts, "Out0", -3.00, +10.0576, +1.00, mats, export_col, with_roof_cap=False, is_output=True)
    _add_rear_conveyor_hood(parts, "Out1", -3.00, +10.0576, +3.00, mats, export_col, with_roof_cap=True, is_output=True)

    # Flush rear ladder buttress cleanly behind BP_LadderComponent at (+0.50, +11.00, +5.00)
    # Masonry ends at Y = +10.82m so ladder at Y = +11.00m climbs directly up onto roof landing at Z = 7.45m!
    parts.append(_part("Dep_LadderPilaster", mp.bm_box((+0.50, +10.05, 4.20), (1.36, 1.54, 6.45)), stone, export_col, 0.018))
    parts.append(_part("Dep_LadderLanding", mp.bm_box((+0.50, +9.95, 7.42), (1.76, 1.85, 0.24)), basalt, export_col, 0.015))
    for rx in (-0.30, +1.30):
        parts.append(_part(f"Dep_RoofRailPost_{rx}", mp.bm_cylinder((rx, +10.75, 7.98), 0.05, 0.96, 8, "Z"), iron, export_col))

    # 8. Production Indicator Cupola Turret directly beneath (+1.0580, +8.4179, +9.1033)
    parts.append(_part("Dep_IndicBase", mp.bm_box((+1.058, +8.418, 8.285), (1.28, 1.28, 1.07)), stone, export_col, 0.02))
    parts.append(_part("Dep_IndicCollar", mp.bm_cylinder((+1.058, +8.418, 8.92), 0.46, 0.26, 12, "Z", radius2=0.34), brass, export_col))

    # 9. HEAVY CANTILEVERED OVERHEAD GANTRY CRANE, TWIN SUSPENSION TURRETS & CROSS-GABLE FREIGHT SHELTER
    #    - Clears ALL vehicles: Y < +4.64 strictly clear below Z = 6.35m; main lane Y <= +2.60 clear below Z = 7.35m.
    #    - Merged BMesh assemblies keep total poly count tight while delivering massive structural realism.
    truss_iron_bm = bmesh.new()
    canopy_oak_bm = bmesh.new()
    canopy_brass_bm = bmesh.new()

    # 9A. Twin Heavy Corner Stone Buttress Piers & Roof-Level Suspension Anchor Turrets (gx = -1.50, +5.30)
    for side_tag, gx, sx in (("W", -1.50, -1.64), ("E", +5.30, +5.44)):
        # Grounded masonry buttress pier rising from dock plinth directly over foot_05 / foot_04
        parts.append(_part(f"Dep_ButtressLow_{side_tag}", mp.bm_box((gx, +6.00, 2.60), (0.76, 0.72, 3.10)), stone, export_col, 0.015))
        parts.append(_part(f"Dep_ButtressCorbel_{side_tag}", mp.bm_box((gx, +5.88, 4.45), (0.84, 0.92, 0.62)), stone, export_col, 0.015))
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +5.88, 4.28), (0.88, 0.96, 0.14)))
        parts.append(_part(f"Dep_ButtressUp_{side_tag}", mp.bm_box((gx, +6.05, 6.08), (0.68, 0.62, 2.68)), brick, export_col, 0.012))
        for zb in (5.45, 6.70):
            mp._append_bm(truss_iron_bm, mp.bm_box((gx, +6.05, zb), (0.74, 0.68, 0.12)))

        # Roof-level stone & iron suspension anchor turret (Z = 7.42..10.94m < vanilla 11.05m)
        parts.append(_part(f"Dep_TurretShaft_{side_tag}", mp.bm_box((gx, +6.12, 8.82), (0.76, 0.84, 2.80)), stone, export_col, 0.015))
        for zt in (8.55, 9.75):
            mp._append_bm(truss_iron_bm, mp.bm_box((gx, +6.12, zt), (0.82, 0.90, 0.14)))
        parts.append(_part(f"Dep_TurretCap_{side_tag}", mp.bm_box((gx, +6.12, 10.33), (0.92, 0.98, 0.22)), stone, export_col, 0.012))
        parts.append(_part(f"Dep_TurretSaddle_{side_tag}", mp.bm_box((gx, +6.12, 10.56), (0.64, 0.82, 0.26)), iron, export_col, 0.01))
        mp._append_bm(canopy_brass_bm, mp.bm_cylinder((gx, +6.12, 10.56), 0.11, 0.82, 10, "X"))
        parts.append(_part(f"Dep_TurretFinial_{side_tag}", mp.bm_frustum(10.69, 10.94, 0.26, 0.26, 0.08, 0.08, cx=gx, cy=+6.12), copper, export_col))

        # Heavy rear anchor backstay & horizontal hall tie counterbalancing cantilever tension
        mp._append_bm(truss_iron_bm, mp.bm_beam((gx, +6.35, 10.52), (gx, +9.15, 7.52), 0.18, 0.18))
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +9.15, 7.52), (0.44, 0.44, 0.26)))
        mp._append_bm(truss_iron_bm, mp.bm_beam((gx, +6.45, 9.05), (gx, +7.65, 9.05), 0.16, 0.16))

        # 9B. Massive 3-Stage Sweeping Arched Hammerbeam Knee Brace seated on mid stone corbel
        mp._append_bm(canopy_oak_bm, mp.bm_beam((gx, +5.65, 4.55), (gx, +4.74, 6.25), 0.30, 0.34))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((gx, +4.74, 6.25), (gx, +2.85, 7.42), 0.30, 0.34))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((gx, +2.85, 7.42), (gx, +0.75, 7.86), 0.28, 0.32))
        # Iron spandrel web struts & elbow gusset collars tying arch solidly into bottom truss chord
        mp._append_bm(truss_iron_bm, mp.bm_beam((gx, +4.74, 6.25), (gx, +4.74, 7.86), 0.14, 0.14))
        mp._append_bm(truss_iron_bm, mp.bm_beam((gx, +2.85, 7.42), (gx, +2.85, 7.86), 0.14, 0.14))
        mp._append_bm(truss_iron_bm, mp.bm_beam((gx, +4.74, 6.25), (gx, +2.85, 7.86), 0.13, 0.13))
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +4.74, 6.25), (0.38, 0.38, 0.38)))
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +2.85, 7.42), (0.38, 0.38, 0.38)))

        # 9C. Deep Open-Web Riveted Steel & Oak Cantilever Truss Girder (Z = 7.75..8.71m, Y = -2.86..+6.05m)
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +1.60, 8.60), (0.34, 8.92, 0.22)))
        mp._append_bm(truss_iron_bm, mp.bm_box((gx, +1.60, 7.86), (0.34, 8.92, 0.22)))
        mp._append_bm(canopy_oak_bm, mp.bm_box((gx, +1.60, 7.86), (0.38, 8.76, 0.10)))
        bay_ys = (+5.60, +4.18, +2.76, +1.34, -0.08, -1.50, -2.84)
        for by in bay_ys:
            mp._append_bm(truss_iron_bm, mp.bm_beam((gx, by, 7.86), (gx, by, 8.60), 0.13, 0.13))
        for i in range(len(bay_ys) - 1):
            y0, y1 = bay_ys[i], bay_ys[i + 1]
            if i % 2 == 0:
                mp._append_bm(truss_iron_bm, mp.bm_beam((gx, y0, 7.86), (gx, y1, 8.60), 0.12, 0.12))
            else:
                mp._append_bm(truss_iron_bm, mp.bm_beam((gx, y0, 8.60), (gx, y1, 7.86), 0.12, 0.12))
        for gy_p in (+2.76, +0.95, -0.46, -2.50):
            mp._append_bm(canopy_brass_bm, mp.bm_box((gx, gy_p, 8.60), (0.38, 0.24, 0.24)))

        # 9D. Paired Outboard Forged-Iron Suspension Forestays with Brass Turnbuckles (100% outside slate roof!)
        cx_lug = 0.5 * (gx + sx)
        mp._append_bm(truss_iron_bm, mp.bm_box((cx_lug, +5.90, 10.50), (0.42, 0.28, 0.26)))
        for ay in (+0.95, -2.45):
            mp._append_bm(truss_iron_bm, mp.bm_box((cx_lug, ay, 8.66), (0.42, 0.30, 0.28)))
        p_top_out, p_bot_out = (sx, +5.90, 10.52), (sx, -2.45, 8.66)
        p_top_in, p_bot_in = (sx, +5.90, 10.42), (sx, +0.95, 8.66)
        mp._append_bm(truss_iron_bm, mp.bm_beam(p_top_out, p_bot_out, 0.12, 0.12))
        mp._append_bm(truss_iron_bm, mp.bm_beam(p_top_in, p_bot_in, 0.12, 0.12))
        mp._append_bm(canopy_brass_bm, _bm_oriented_sleeve(p_top_out, p_bot_out, 0.11, 0.52, segments=10))
        mp._append_bm(canopy_brass_bm, _bm_oriented_sleeve(p_top_in, p_bot_in, 0.11, 0.52, segments=10))

    # East Winch-to-Turret Drive Cable & Guide Sheave linking Steam Donkey Winch to Gantry
    mp._append_bm(truss_iron_bm, mp.bm_beam((+6.35, +6.05, 6.92), (+5.72, +6.05, 9.40), 0.08, 0.08))
    mp._append_bm(canopy_brass_bm, mp.bm_cylinder((+5.72, +6.05, 9.40), 0.22, 0.14, 10, "Y"))

    # Inner Front-Pilaster Oak Corbel Brackets (centered cleanly between the 3 upper front windows)
    for ix in (+0.15, +3.65):
        mp._append_bm(truss_iron_bm, mp.bm_box((ix, +6.02, 6.25), (0.36, 0.30, 0.34)))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((ix, +6.02, 6.25), (ix, +4.75, 7.35), 0.22, 0.26))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((ix, +4.75, 7.35), (ix, +2.76, 8.20), 0.22, 0.26))
        mp._append_bm(truss_iron_bm, mp.bm_beam((ix, +4.75, 7.35), (ix, +4.75, 8.58), 0.12, 0.12))

    # 9E. Unified Cross-Gable Valley-Cut Pitched Slate Canopy Roof (seamless join into Main Hall ridge at Y=+7.65!)
    roof_l_bm = _bm_extruded_quad_slab(
        [(+1.90, -3.02, 9.35), (-1.58, -3.02, 8.68), (-1.58, +6.96, 8.68), (+1.90, +7.65, 9.35)],
        thickness_z=0.18,
    )
    roof_r_bm = _bm_extruded_quad_slab(
        [(+1.90, +7.65, 9.35), (+5.38, +6.96, 8.68), (+5.38, -3.02, 8.68), (+1.90, -3.02, 9.35)],
        thickness_z=0.18,
    )
    parts.append(_part("Dep_MarqueeRoofL", roof_l_bm, basalt, export_col, 0.012))
    parts.append(_part("Dep_MarqueeRoofR", roof_r_bm, basalt, export_col, 0.012))
    parts.append(_part("Dep_MarqueeRidge", mp.bm_box((+1.90, +2.30, 9.42), (0.36, 10.72, 0.22)), copper, export_col, 0.012))
    mp._append_bm(canopy_brass_bm, mp.bm_frustum(9.48, 9.84, 0.14, 0.14, 0.04, 0.04, cx=+1.90, cy=-3.00))

    # Exposed Front Gable King-Post Truss (Y = -2.84) + Interior Transverse Tie-Beams & Pitched Timber Rafters
    parts.append(_part("Dep_CraneFrontHeader", mp.bm_box((+1.90, -2.84, 7.92), (7.14, 0.34, 0.34)), oak, export_col, 0.012))
    for fx_s in (-1.50, +1.90, +5.30):
        mp._append_bm(truss_iron_bm, mp.bm_box((fx_s, -2.84, 7.92), (0.28, 0.38, 0.38)))
    mp._append_bm(canopy_oak_bm, mp.bm_beam((+1.90, -2.84, 8.05), (+1.90, -2.84, 9.26), 0.24, 0.22))
    mp._append_bm(canopy_oak_bm, mp.bm_beam((+1.90, -2.84, 8.15), (+0.30, -2.84, 8.92), 0.18, 0.18))
    mp._append_bm(canopy_oak_bm, mp.bm_beam((+1.90, -2.84, 8.15), (+3.50, -2.84, 8.92), 0.18, 0.18))
    mp._append_bm(canopy_oak_bm, mp.bm_beam((-1.62, -2.96, 8.65), (+1.90, -2.96, 9.36), 0.18, 0.24))
    mp._append_bm(canopy_oak_bm, mp.bm_beam((+5.42, -2.96, 8.65), (+1.90, -2.96, 9.36), 0.18, 0.24))

    for ty in (+4.18, +2.76, +1.34, -1.50):
        mp._append_bm(canopy_oak_bm, mp.bm_beam((-1.50, ty, 8.56), (+5.30, ty, 8.56), 0.22, 0.22))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((-1.50, ty, 8.60), (+1.90, ty, 9.24), 0.16, 0.18))
        mp._append_bm(canopy_oak_bm, mp.bm_beam((+5.30, ty, 8.60), (+1.90, ty, 9.24), 0.16, 0.18))
    for ex_f in (-1.54, +5.34):
        mp._append_bm(truss_iron_bm, mp.bm_box((ex_f, +1.60, 8.62), (0.12, 9.10, 0.16)))

    bmesh.ops.recalc_face_normals(truss_iron_bm, faces=truss_iron_bm.faces)
    bmesh.ops.recalc_face_normals(canopy_oak_bm, faces=canopy_oak_bm.faces)
    bmesh.ops.recalc_face_normals(canopy_brass_bm, faces=canopy_brass_bm.faces)
    parts.append(_part("Dep_CanopyTrussIron", truss_iron_bm, iron, export_col, 0.0, smooth=False))
    parts.append(_part("Dep_CanopyBracesOak", canopy_oak_bm, oak, export_col, 0.0, smooth=False))
    parts.append(_part("Dep_CanopyHardwareBrass", canopy_brass_bm, brass, export_col, 0.0, smooth=True))

    # 9F. Transverse Overhead Crane Bridge & High-Clearance Brass Block-and-Tackle Hook (bottom Z = 7.52m >= 7.50m!)
    parts.append(_part("Dep_CraneBridgeTop", mp.bm_box((+1.90, -0.46, 8.42), (6.85, 0.50, 0.36)), iron, export_col, 0.012))
    parts.append(_part("Dep_CraneBridgeTrim", mp.bm_box((+1.90, -0.46, 8.42), (6.92, 0.54, 0.12)), brass, export_col))

    tx, ty = +1.89, -0.46
    parts.append(_part("Dep_TrolleyBody", mp.bm_box((tx, ty, 8.20), (1.35, 1.05, 0.40)), brass, export_col, 0.015))
    parts.append(_part("Dep_TrolleySheaveL", mp.bm_cylinder((tx - 0.35, ty, 7.98), 0.22, 0.16, 12, "Y"), iron, export_col))
    parts.append(_part("Dep_TrolleySheaveR", mp.bm_cylinder((tx + 0.35, ty, 7.98), 0.22, 0.16, 12, "Y"), iron, export_col))
    parts.append(_part("Dep_HoistSpreader", mp.bm_box((tx, ty, 7.64), (1.50, 0.22, 0.16)), oak, export_col, 0.01))
    for hx in (tx - 0.42, tx + 0.42):
        parts.append(_part(f"Dep_HoistChain_{hx}", mp.bm_cylinder((hx, ty, 7.82), 0.045, 0.34, 8, "Z"), iron, export_col))
        parts.append(_part(f"Dep_HoistHook_{hx}", mp.bm_cylinder((hx, ty, 7.55), 0.09, 0.06, 10, "Z"), brass, export_col))

    # Coach Lanterns flanking dock doors & suspended cleanly beneath front truss corners (bottom Z ~ 7.36m)
    _add_lantern(parts, "Dep_LanternDoorL", (+0.38, +5.86, 3.25), mats, export_col, scale=1.05)
    _add_lantern(parts, "Dep_LanternDoorR", (+3.42, +5.86, 3.25), mats, export_col, scale=1.05)
    _add_lantern(parts, "Dep_LanternBayL", (-1.50, -2.82, 7.52), mats, export_col, scale=1.08)
    _add_lantern(parts, "Dep_LanternBayR", (+5.30, -2.82, 7.52), mats, export_col, scale=1.08)
    for lx_h in (-1.50, +5.30):
        parts.append(_part(f"Dep_LanternRod_{lx_h:+.2f}", mp.bm_cylinder((lx_h, -2.82, 7.68), 0.055, 0.22, 8, "Z"), iron, export_col))

    # UCX collision: grounded Freight Hall & East/West wings behind Y >= +4.75 (clear of Y=11.00 ladder!) + high canopy strictly Z >= +7.70m!
    ucx_boxes = [
        ("UCX_SM_FF_CoachDepot_01", (+2.40, +7.60, 3.725), (14.80, 5.70, 7.45)),
        ("UCX_SM_FF_CoachDepot_02", (+1.90, +5.38, 0.55), (7.60, 1.48, 1.10)),
        ("UCX_SM_FF_CoachDepot_03", (+1.90, +1.55, 8.60), (7.20, 9.10, 1.80)),
        ("UCX_SM_FF_CoachDepot_HallRoof", (+1.90, +8.10, 8.35), (7.50, 4.30, 1.80)),
        ("UCX_SM_FF_CoachDepot_EastChimney", (+8.95, +8.20, 7.40), (1.20, 1.20, 4.00)),
    ]

    cam_loc = Vector((+18.5, -15.0, +11.6))
    target = Vector((+2.20, +3.60, +4.60))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CoachDepot",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=DEPOT_LIGHTS,
        blend_out=MACHINE_BLEND_DIR / "SM_FF_CoachDepot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CoachDepot.fbx",
        icon_256=ICON_DIR / "T_Icon_CoachDepot_256.png",
        icon_512=ICON_DIR / "T_Icon_CoachDepot_512.png",
        cam_lens=42.0,
        texels_per_meter=0.35,
        sockets=COACH_DEPOT_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_CoachDepot.png",
    )


def _make_wheel_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tag: str = "W0",
) -> list[bpy.types.Object]:
    """Build single traction carriage wheel concentric around offset, axle along Y, radius = 0.655m, symmetric +/-Y."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ox, oy, oz = offset
    parts: list[bpy.types.Object] = []

    # Main forged iron tire band (widened to 0.52m; outer R = 0.640m, cleats top out at R = 0.655m!)
    parts.append(_part(f"SC_Tire_{tag}", mp.bm_tube_ring((ox, oy, oz), 0.640, 0.545, 0.52, segments=16, axis="Y"), iron, col))
    # Oak felloe rim inside tire
    parts.append(_part(f"SC_Felloe_{tag}", mp.bm_tube_ring((ox, oy, oz), 0.550, 0.425, 0.42, segments=16, axis="Y"), oak, col))

    # 12 wrought-iron traction cleats seated flush along outer tread up to R = 0.655m
    n_cleats = 12
    for i in range(n_cleats):
        ang = 2.0 * math.pi * i / float(n_cleats)
        cx = ox + 0.635 * math.cos(ang)
        cz = oz + 0.635 * math.sin(ang)
        pitch_deg = -math.degrees(ang)
        parts.append(
            _part(
                f"SC_Cleat_{tag}_{i}",
                mp.bm_box((cx, oy, cz), (0.040, 0.48, 0.095), rot_deg=(0.0, pitch_deg, 0.0)),
                iron,
                col,
            )
        )

    # 8 stout radial oak spokes
    n_spokes = 8
    for i in range(n_spokes):
        ang = 2.0 * math.pi * i / float(n_spokes)
        p0 = (ox + 0.14 * math.cos(ang), oy, oz + 0.14 * math.sin(ang))
        p1 = (ox + 0.45 * math.cos(ang), oy, oz + 0.45 * math.sin(ang))
        parts.append(_part(f"SC_Spoke_{tag}_{i}", mp.bm_beam(p0, p1, 0.105, 0.155), oak, col))

    # Symmetrical central iron nave + bolted brass hubcaps on BOTH +/-Y sides (|Y_inner| = 0.987m)
    parts.append(_part(f"SC_Nave_{tag}", mp.bm_cylinder((ox, oy, oz), 0.21, 0.48, 12, "Y"), iron, col))
    for sy in (-1.0, 1.0):
        parts.append(_part(f"SC_Hub_{tag}_{sy}", mp.bm_cylinder((ox, oy + sy * 0.255, oz), 0.145, 0.055, 10, "Y"), brass, col))
        parts.append(_part(f"SC_AxleNut_{tag}_{sy}", mp.bm_cylinder((ox, oy + sy * 0.288, oz), 0.070, 0.036, 6, "Y"), brass, col))

    return parts


def _make_coach_body_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build Steam Coach around exact SK_Tractor BodyJoint (0,0,0), driverSocket, steering, throttle & exhaust sockets."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    leather = mats["M_FF_Leather"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Forged wrought-iron chassis rails strictly inside |Y| <= 0.84m (clears 0.52m wheels with |Y_inner|=0.987m)
    for sy in (-1.0, 1.0):
        parts.append(_part(f"SC_FrameRail_{sy}", mp.bm_box((0.0, sy * 0.56, 0.72), (3.80, 0.14, 0.18)), iron, col, 0.01))
        for ax in (+1.078, -1.079):
            parts.append(_part(f"SC_Spring_{sy}_{ax}", mp.bm_box((ax, sy * 0.74, 0.78), (0.68, 0.11, 0.10)), iron, col))
            parts.append(_part(f"SC_AxleHanger_{sy}_{ax}", mp.bm_box((ax, sy * 0.74, 0.70), (0.12, 0.12, 0.16)), brass, col))

    # Transverse axles bridging chassis cleanly into wheel hubs + heavy iron/brass bumpers
    parts.append(_part("SC_FrontAxle", mp.bm_cylinder((+1.078, 0.0, +0.655), 0.085, 2.02, 12, "Y"), iron, col))
    parts.append(_part("SC_RearAxle", mp.bm_cylinder((-1.079, 0.0, +0.655), 0.095, 2.02, 12, "Y"), iron, col))
    parts.append(_part("SC_FrontBumperBeam", mp.bm_box((+1.90, 0.0, 0.74), (0.20, 1.56, 0.22)), iron, col, 0.012))
    parts.append(_part("SC_FrontCowBar", mp.bm_box((+1.98, 0.0, 0.64), (0.14, 1.48, 0.12)), brass, col, 0.01))
    parts.append(_part("SC_RearBumper", mp.bm_box((-1.90, 0.0, 0.74), (0.18, 1.56, 0.20)), iron, col, 0.012))

    # Arched wrought-iron fenders strictly at Z >= 1.42m (11cm vertical clearance over R=0.655 tires)
    for tag, fx, fy in (
        ("FL", +1.078, +1.25),
        ("FR", +1.078, -1.25),
        ("BL", -1.079, +1.25),
        ("BR", -1.079, -1.25),
    ):
        parts.append(_part(f"SC_FenderTop_{tag}", mp.bm_box((fx, fy, 1.45), (0.88, 0.56, 0.06)), iron, col, 0.008))
        parts.append(_part(f"SC_FenderSlopeF_{tag}", mp.bm_box((fx + 0.56, fy, 1.25), (0.44, 0.54, 0.05), rot_deg=(0.0, +38.0, 0.0)), iron, col))
        parts.append(_part(f"SC_FenderSlopeR_{tag}", mp.bm_box((fx - 0.56, fy, 1.25), (0.44, 0.54, 0.05), rot_deg=(0.0, -38.0, 0.0)), iron, col))
        s_in = -1.0 if fy > 0 else 1.0
        parts.append(_part(f"SC_FenderStay_{tag}", mp.bm_beam((fx, fy + s_in * 0.44, 0.84), (fx, fy, 1.42), 0.08, 0.08), iron, col))

    # 2. Front Riveted Copper Traction Boiler (X = +0.58 .. +1.86m, center Z = +1.42m)
    parts.append(_part("SC_BoilerFirebox", mp.bm_box((+0.90, 0.0, 1.12), (0.72, 0.94, 0.64)), iron, col, 0.015))
    parts.append(_part("SC_BoilerDrum", mp.bm_cylinder((+1.22, 0.0, 1.42), 0.48, 1.26, 16, "X"), copper, col))
    parts.append(_part("SC_BoilerNose", mp.bm_cylinder((+1.86, 0.0, 1.42), 0.48, 0.14, 16, "X", radius2=0.39), iron, col))
    parts.append(_part("SC_BoilerNoseCap", mp.bm_cylinder((+1.94, 0.0, 1.42), 0.16, 0.08, 12, "X"), brass, col))
    for bx in (+0.80, +1.22, +1.62):
        parts.append(_part(f"SC_BoilerBand_{bx}", mp.bm_tube_ring((bx, 0.0, 1.42), 0.505, 0.465, 0.09, 16, "X"), brass, col))
    parts.append(_part("SC_SteamDome", mp.bm_cylinder((+1.06, 0.0, 1.98), 0.23, 0.34, 12, "Z"), brass, col))
    parts.append(_part("SC_SteamDomeCap", mp.bm_cylinder((+1.06, 0.0, 2.17), 0.23, 0.09, 12, "Z", radius2=0.08), copper, col))
    parts.append(_part("SC_Whistle", mp.bm_cylinder((+0.82, -0.24, 2.00), 0.055, 0.28, 8, "Z"), brass, col))
    for sy in (-1.0, 1.0):
        parts.append(_part(f"SC_FireGlow_{sy}", mp.bm_box((+0.90, sy * 0.49, 1.06), (0.44, 0.06, 0.18)), ember, col, smooth=False))

    # Front boiler breather stack (compact forward vent so tall exhaust smoke comes from left exhaustSocket!)
    parts.append(_part("SC_FrontVentBase", mp.bm_cylinder((+1.60, 0.0, 1.98), 0.14, 0.30, 10, "Z"), iron, col))
    parts.append(_part("SC_FrontVentCrown", mp.bm_cylinder((+1.60, 0.0, 2.18), 0.17, 0.12, 10, "Z", radius2=0.20), brass, col))

    # Dual brass headlamps aligned with BP_Tractor_C Headlight (+1.968, 0, +1.721)
    for sy in (-1.0, 1.0):
        lx, ly, lz = +1.88, sy * 0.54, 1.70
        parts.append(_part(f"SC_HeadlampBody_{sy}", mp.bm_cylinder((lx, ly, lz), 0.125, 0.22, 10, "X"), brass, col))
        parts.append(_part(f"SC_HeadlampLens_{sy}", mp.bm_cylinder((lx + 0.12, ly, lz), 0.105, 0.04, 10, "X"), ember, col, smooth=False))
        parts.append(_part(f"SC_HeadlampStalk_{sy}", mp.bm_box((lx - 0.04, ly, lz - 0.15), (0.07, 0.07, 0.18)), iron, col))

    # 3. Midship Enclosed Oak & Leather Stagecoach Cargo Cabin (X = -0.96 .. +0.62m)
    # Narrow lower bay inside |Y| <= 0.84m (Z=0.84..1.48), overhanging stagecoach body at |Y|<=1.10m above Z=1.50!
    parts.append(_part("SC_CabinUnder", mp.bm_box((-0.17, 0.0, 1.15), (1.56, 1.62, 0.62)), oak, col, 0.015))
    parts.append(_part("SC_CabinShell", mp.bm_box((-0.17, 0.0, 2.22), (1.58, 2.16, 1.48)), oak, col, 0.018))
    # Iron corner trim posts & horizontal brass cabin belt
    for cx in (-0.94, +0.60):
        for cy in (-1.06, +1.06):
            parts.append(_part(f"SC_CabinPost_{cx}_{cy}", mp.bm_box((cx, cy, 2.22), (0.12, 0.12, 1.50)), iron, col))
    parts.append(_part("SC_CabinWaistBand", mp.bm_box((-0.17, 0.0, 1.88), (1.62, 2.20, 0.09)), brass, col))
    # Glowing mullioned carriage windows on both left/right cabin flanks + forward lookout glazing
    mp.add_mullioned_window(parts, "SC_WinSideL", (-0.17, +1.07, 2.38), 0.92, 0.62, 0.12, "+Y", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "SC_WinSideR", (-0.17, -1.07, 2.38), 0.92, 0.62, 0.12, "-Y", oak, iron, ember, col)
    # Pitched stitched-leather & copper-ridge coach roof + brass roof luggage rack + rooftop chest (Z = 2.96..3.36m)
    parts.append(_part("SC_CabinEave", mp.bm_box((-0.17, 0.0, 2.98), (1.66, 2.24, 0.14)), oak, col, 0.012))
    for sgn, rtag in ((-1.0, "R"), (1.0, "L")):
        parts.append(_part(f"SC_RoofFill_{rtag}", mp.bm_box((-0.17, sgn * 0.42, 3.04), (1.58, 0.92, 0.10), rot_deg=(-sgn * 11.0, 0.0, 0.0)), oak, col))
        parts.append(_part(f"SC_RoofSlope_{rtag}", mp.bm_box((-0.17, sgn * 0.56, 3.09), (1.68, 1.14, 0.10), rot_deg=(-sgn * 11.0, 0.0, 0.0)), leather, col, 0.01))
    parts.append(_part("SC_RoofCenterPlug", mp.bm_box((-0.17, 0.0, 3.08), (1.62, 0.54, 0.16)), oak, col))
    parts.append(_part("SC_RoofRidge", mp.bm_box((-0.17, 0.0, 3.19), (1.72, 0.20, 0.10)), copper, col, 0.01))
    for gx, gy in ((-0.88, -0.94), (-0.88, +0.94), (+0.52, -0.94), (+0.52, +0.94)):
        parts.append(_part(f"SC_RoofRailPost_{gx}_{gy}", mp.bm_cylinder((gx, gy, 3.22), 0.028, 0.24, 6, "Z"), brass, col))
    for sy in (-1.0, 1.0):
        parts.append(_part(f"SC_RoofRailX_{sy}", mp.bm_box((-0.18, sy * 0.94, 3.34), (1.44, 0.04, 0.04)), brass, col))
    parts.append(_part("SC_RoofChest", mp.bm_box((-0.24, +0.20, 3.30), (0.86, 0.92, 0.34)), planks, col, 0.012))

    # 4. Rear-Right Standing Engineer's Footplate aligned with driverSocket (-1.624, -1.037, +2.643)
    # Pioneer boots stand at Z ~= +1.70m; platform sits at Z=1.60..1.70m, X=-1.94..-0.98, Y=-1.46..-0.44, OPEN OVERHEAD!
    parts.append(_part("SC_EngDeck", mp.bm_box((-1.46, -0.95, 1.65), (0.96, 1.02, 0.10)), planks, col, 0.012))
    parts.append(_part("SC_EngSubFrame", mp.bm_box((-1.46, -0.95, 1.56), (0.94, 0.98, 0.08)), iron, col))
    parts.append(_part("SC_EngBeamIn", mp.bm_beam((-1.46, -0.56, 0.82), (-1.46, -0.56, 1.56), 0.10, 0.10), iron, col))
    parts.append(_part("SC_EngBeamOut", mp.bm_beam((-1.46, -1.25, 1.46), (-1.46, -1.36, 1.58), 0.10, 0.10), iron, col))
    # Iron/oak entry step ladder leading up outer rear-right flank from frame (Z=0.72 -> 1.65)
    parts.append(_part("SC_EngStepLow", mp.bm_box((-1.78, -1.38, 1.15), (0.36, 0.24, 0.07)), oak, col, 0.008))
    # Brass & wrought-iron standing footplate guardrails (waist-high Z=1.70..2.46m along rear & right edge)
    for px, py in ((-1.90, -0.48), (-1.90, -1.42), (-1.04, -1.42)):
        parts.append(_part(f"SC_EngRailPost_{px}_{py}", mp.bm_cylinder((px, py, 2.08), 0.032, 0.78, 8, "Z"), iron, col))
    parts.append(_part("SC_EngRailRear", mp.bm_box((-1.90, -0.95, 2.46), (0.05, 0.98, 0.05)), brass, col))
    parts.append(_part("SC_EngRailSide", mp.bm_box((-1.47, -1.42, 2.46), (0.90, 0.05, 0.05)), brass, col))

    # Engineer control pedestal, Steering Wheel at (-1.102, -0.847, +2.868), & Throttle at (-1.134, -1.245, +2.796)
    parts.append(_part("SC_CtrlConsole", mp.bm_box((-1.04, -1.04, 2.22), (0.20, 0.68, 1.04)), oak, col, 0.012))
    parts.append(_part("SC_GaugeDial", mp.bm_cylinder((-1.15, -1.04, 2.66), 0.11, 0.05, 10, "X"), ember, col, smooth=False))
    parts.append(_part("SC_SteerCol", mp.bm_beam((-1.00, -0.847, 2.42), (-1.102, -0.847, 2.868), 0.055, 0.055), brass, col))
    parts.append(_part("SC_SteerWheel", mp.bm_tube_ring((-1.102, -0.847, 2.868), 0.195, 0.160, 0.045, 12, "X"), brass, col))
    parts.append(_part("SC_ThrottleQuad", mp.bm_box((-1.12, -1.245, 2.68), (0.14, 0.10, 0.18)), brass, col))
    parts.append(_part("SC_ThrottleArm", mp.bm_beam((-1.10, -1.245, 2.68), (-1.134, -1.245, 2.82), 0.036, 0.036), brass, col))

    # 5. Rear-Left Oak Workbench Chest / Cargo Trunk (X = -1.86 .. -1.00m, Y = -0.36 .. +1.12m, Z = 1.50 .. 2.38m)
    parts.append(_part("SC_TrunkFrameL", mp.bm_box((-1.43, +0.34, 1.12), (0.76, 0.88, 0.72)), iron, col, 0.012))
    parts.append(_part("SC_TrunkBody", mp.bm_box((-1.43, +0.38, 1.90), (0.84, 1.46, 0.76)), oak, col, 0.015))
    parts.append(_part("SC_TrunkLid", mp.bm_box((-1.43, +0.38, 2.34), (0.88, 1.50, 0.14)), planks, col, 0.015))
    for sy in (-0.08, +0.84):
        parts.append(_part(f"SC_TrunkBelt_{sy}", mp.bm_box((-1.43, sy, 1.94), (0.90, 0.09, 0.84)), leather, col))
    parts.append(_part("SC_TrunkStrapRear", mp.bm_box((-1.86, +0.38, 1.92), (0.05, 1.50, 0.10)), iron, col))
    parts.append(_part("SC_TrunkClasp", mp.bm_box((-1.87, +0.38, 2.20), (0.07, 0.22, 0.14)), brass, col))
    _add_lantern(parts, "SC_TailLantern", (-1.92, +0.38, 2.52), mats, col, scale=0.68)

    # 6. Tall Rear-Left Exhaust Flue Pipe terminating at exact exhaustSocket (-1.566, +1.902, +3.325)
    parts.append(_part("SC_FlueElbow", mp.bm_beam((-0.90, +1.05, 2.02), (-1.566, +1.86, 2.58), 0.16, 0.16), iron, col))
    parts.append(_part("SC_FlueShaft", mp.bm_cylinder((-1.566, +1.86, 2.92), 0.105, 0.72, 10, "Z"), iron, col))
    parts.append(_part("SC_FlueCrown", mp.bm_cylinder((-1.566, +1.86, 3.29), 0.125, 0.12, 10, "Z", radius2=0.165), brass, col))

    return parts


def build_steam_coach() -> None:
    """Export Wheel, Body (exact BodyJoint origin), and assembled Proxy (icons + QA)."""
    cam_loc = Vector((+6.8, -6.2, +4.0))
    target = Vector((-0.05, 0.0, +1.60))

    # 1. SM_FF_SteamCoach_Wheel (centered strictly at (0,0,0), radius = 0.655m, NEVER grounded)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_w = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    wheel_parts = _make_wheel_parts(mats, col_w)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamCoach_Wheel",
        parts=wheel_parts,
        ucx_boxes=[],
        export_col=col_w,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((2.4, -2.4, 1.4)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=COACH_LIGHTS,
        blend_out=VEHICLE_BLEND_DIR / "SM_FF_SteamCoach_Wheel.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamCoach_Wheel.fbx",
        cam_lens=45.0,
        texels_per_meter=0.65,
    )

    # 2. SM_FF_SteamCoach_Body (centered strictly at SK_Tractor BodyJoint (0,0,0), NEVER shifted)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_b = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    body_parts = _make_coach_body_parts(mats, col_b)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamCoach_Body",
        parts=body_parts,
        ucx_boxes=[],
        export_col=col_b,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=COACH_LIGHTS,
        blend_out=VEHICLE_BLEND_DIR / "SM_FF_SteamCoach_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamCoach_Body.fbx",
        cam_lens=45.0,
        texels_per_meter=0.55,
    )

    # 3. SM_FF_SteamCoach_Proxy (Body + 4 wheels at exact SK_Tractor wheel bone coordinates, renders Icons & QA)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_p = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    proxy_parts = _make_coach_body_parts(mats, col_p)
    for tag, off in (
        ("FL", WHEEL_OFFSET_FL),
        ("FR", WHEEL_OFFSET_FR),
        ("BL", WHEEL_OFFSET_BL),
        ("BR", WHEEL_OFFSET_BR),
    ):
        proxy_parts.extend(_make_wheel_parts(mats, col_p, offset=off, tag=tag))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamCoach_Proxy",
        parts=proxy_parts,
        ucx_boxes=[],
        export_col=col_p,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=COACH_LIGHTS,
        blend_out=VEHICLE_BLEND_DIR / "SM_FF_SteamCoach_Proxy.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SteamCoach_Proxy.fbx",
        icon_256=ICON_DIR / "T_Icon_SteamCoach_256.png",
        icon_512=ICON_DIR / "T_Icon_SteamCoach_512.png",
        cam_lens=45.0,
        texels_per_meter=0.55,
        qa_out=QA_DIR / "QA_SM_FF_SteamCoach.png",
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    build_coach_depot()
    if "--only-depot" not in argv:
        build_steam_coach()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
