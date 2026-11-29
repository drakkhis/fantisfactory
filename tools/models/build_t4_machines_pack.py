#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Hero Machines & Grand Storage Vault:
  1. SM_FF_ClockworkGrandAssembler + SM_FF_ClockworkGrandAssembler_Cams (Build_ManufacturerMk1_C)
       - 4 Inputs:  Blender (+-6.00, +8.75, 1.00), (+-2.00, +8.75, 1.00) -> UE (+-600/200, -875, 100)
       - 1 Output:  Blender ( 0.00, -8.00, 1.00)                         -> UE (0, +800, 100)
       - Power:     Blender (+8.40, -4.95, 10.15)                        -> UE (+840.0, +495.2, 1014.6)
       - Indicator: Blender (-6.93, -5.24, 11.19)                        -> UE (-693.2, +523.9, 1119.4)
       - Cams Mount: Blender (0, 0, 7.40) -> UE (0, 0, 740); 11 foot_01..11 sockets @ Z=66cm
  2. SM_FF_DeepCoreDrill + SM_FF_DeepCoreDrill_Bit (Build_MinerMk2_C)
       - Output:    Blender (0.00, -8.00, 1.00)                          -> UE (0, +800, 100)
       - Power:     Blender (+1.39, -0.21, 17.98)                        -> UE (+139.1, +20.8, 1798.5)
       - Indicator: Blender (0.00, -7.65, 2.85)                          -> UE (0, +764.8, 284.6)
       - Bit Mount: Blender (0, 0, 2.60) -> UE (0, 0, 260); 4 foot_01..04 sockets @ Z=100cm
  3. SM_FF_GrandStorageVault (Build_StorageContainerMk2_C)
       - 2 Inputs:  Blender (0, +4.00, 1.00), (0, +4.00, 5.00)           -> UE (0, -400, 100/500)
       - 2 Outputs: Blender (0, -4.00, 1.00), (0, -4.00, 5.00)           -> UE (0, +400, 100/500)
       - 4 Foot_01..Foot_04 sockets (capital F!) @ Z=100cm

Strict rules: shared M_FF_* + M_FF_EmberGlow MIs (0 extra ShaderMaps), <= 12k tris static / <= 2.5k anim,
recessed M_FF_PortVoid inside every conveyor hood, clean composite icons + 3-angle QA strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_machines_pack.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "machines"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

GRAND_ASM_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-7.900, +5.300, 0.660)),
    ("foot_02", (-7.900, +0.300, 0.660)),
    ("foot_03", (-7.900, -3.300, 0.660)),
    ("foot_04", (+8.068, +5.152, 0.660)),
    ("foot_05", (+8.068, +0.639, 0.660)),
    ("foot_06", (+8.068, -3.361, 0.660)),
    ("foot_07", (+4.050, +9.150, 0.660)),
    ("foot_08", (-0.050, +9.150, 0.660)),
    ("foot_09", (-4.050, +9.150, 0.660)),
    ("foot_10", (-2.213, -7.523, 0.660)),
    ("foot_11", (+2.226, -7.523, 0.660)),
]

DRILL_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (+2.235, -4.878, 1.000)),
    ("foot_02", (+2.235, +0.033, 1.000)),
    ("foot_03", (-2.217, +0.024, 1.000)),
    ("foot_04", (-2.233, -4.855, 1.000)),
]

VAULT_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (+1.420, -4.410, 1.000)),
    ("Foot_02", (-1.420, -4.410, 1.000)),
    ("Foot_03", (-1.420, +4.410, 1.000)),
    ("Foot_04", (+1.420, +4.410, 1.000)),
]

GRAND_ASM_CAMS_MOUNT = (0.0, 0.0, 7.40)
DRILL_BIT_MOUNT = (0.0, 0.0, 2.60)

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((24.0, -24.0, 26.0)), 14000.0, 14.0),
    ("Studio_Fill_Light", Vector((-22.0, -16.0, 14.0)), 6200.0, 16.0),
    ("Studio_Rim_Light", Vector((-14.0, 24.0, 22.0)), 8200.0, 13.0),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 36.0,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1, smooth=smooth, sharp_angle_deg=sharp_deg)


def _add_conveyor_hood(
    parts: list[bpy.types.Object],
    prefix: str,
    cx: float,
    port_y: float,
    floor_z: float,
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    void_depth: float = 0.58,
) -> None:
    """Standard 1.88m clear-width medieval brass & stone conveyor hood with +12cm belt overlap & PortVoid."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]

    mouth_y = port_y + dir_y * 0.12
    back_y = port_y - dir_y * 1.15
    mid_y = (mouth_y + back_y) * 0.5
    hood_d = abs(mouth_y - back_y)

    # Clear interior [-0.94..+0.94], walls outside (+-1.08), sill below belt (Z_rel=0.68), lintel at Z_rel=2.04
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((cx, mid_y, floor_z + 0.68), (2.40, hood_d, 0.24)), stone, col, 0.02))
    for sx in (-1.08, 1.08):
        parts.append(_p(f"{prefix}_Jamb_{sx:.2f}", mp.bm_box((cx + sx, mid_y, floor_z + 1.42), (0.28, hood_d, 1.32)), iron, col, 0.015))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((cx, mid_y, floor_z + 2.12), (2.48, hood_d + 0.06, 0.28)), brass, col, 0.02))
    parts.append(_p(f"{prefix}_TrimTop", mp.bm_box((cx, mouth_y - dir_y * 0.10, floor_z + 2.30), (2.10, 0.24, 0.16)), gold, col, 0.01))
    mp.add_port_void_plane(
        parts,
        f"{prefix}_Void",
        (cx, port_y - dir_y * void_depth, floor_z + 1.38),
        1.86,
        1.28,
        "+Y" if dir_y > 0 else "-Y",
        col,
        thickness=0.08,
        mat_void=mats["M_FF_PortVoid"],
    )


def _add_ladder(
    parts: list[bpy.types.Object],
    prefix: str,
    face_x: float,
    cy: float,
    z0: float,
    z1: float,
    dir_x: float,
    brass: bpy.types.Material,
    iron: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    h = z1 - z0
    cz = (z0 + z1) * 0.5
    rx = face_x + dir_x * 0.16
    for sy in (-0.28, 0.28):
        parts.append(_p(f"{prefix}_Rail_{sy:.2f}", mp.bm_box((rx, cy + sy, cz), (0.08, 0.08, h)), iron, col, 0.008))
    steps = max(4, int(h / 0.42))
    for i in range(steps):
        rz = z0 + 0.25 + i * ((h - 0.50) / max(1, steps - 1))
        parts.append(_p(f"{prefix}_Rung_{i}", mp.bm_cylinder((rx, cy, rz), 0.032, 0.56, 6, "Y"), brass, col, 0.0, False))


def _make_grand_asm_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Monumental Basalt & Stone Foundation Plinth (X: +-8.6, Y: -7.9..+8.4) + 11 Anchor Piers
    parts.append(_p("Asm_Foundation", mp.bm_box((0.0, 0.15, 0.72), (16.80, 15.80, 1.44)), basalt, col, 0.04))
    parts.append(_p("Asm_FloorCornice", mp.bm_box((0.0, 0.15, 1.54), (17.20, 16.20, 0.28)), stone, col, 0.03))
    for sname, (fx, fy, _fz) in GRAND_ASM_SOCKETS:
        parts.append(_p(f"Asm_Pier_{sname}", mp.bm_frustum(0.0, 1.62, 0.65, 0.65, 0.52, 0.52, fx, fy), stone, col, 0.0))

    # 2. Grand Mahogany Automaton Hall & Side Buttress Bays (Z = 1.68 .. 7.40 m)
    parts.append(_p("Asm_HallBody", mp.bm_box((0.0, -0.35, 4.30), (14.40, 12.20, 5.20)), mahog, col, 0.03))
    parts.append(_p("Asm_BeltDeck", mp.bm_box((0.0, 0.40, 2.25), (15.20, 14.80, 1.45)), stone, col, 0.02))
    for bx in (-7.25, -2.55, 2.55, 7.25):
        for sy in (-6.45, 5.75):
            parts.append(_p(f"Asm_Pilaster_{bx:.1f}_{sy:.1f}", mp.bm_box((bx, sy, 4.35), (0.85, 0.75, 5.45)), stone, col, 0.0))
            parts.append(_p(f"Asm_PilCollar_{bx:.1f}_{sy:.1f}", mp.bm_box((bx, sy, 6.85), (1.02, 0.90, 0.36)), brass, col, 0.0))

    # Illuminated Arcane Clerestory Gallery Windows centered cleanly between pilasters
    for wx in (-4.90, 0.0, 4.90):
        for sy_str, wy in (("+Y", 5.80), ("-Y", -6.50)):
            mp.add_mullioned_window(parts, f"Asm_Win_{sy_str}_{wx:.0f}", (wx, wy, 4.80), 2.10, 2.10, 0.26, sy_str, oak, brass, cyan, col)
    for sx_str, wx in (("+X", 7.25), ("-X", -7.25)):
        for wy in (-3.20, 2.20):
            mp.add_mullioned_window(parts, f"Asm_Win_{sx_str}_{wy:.0f}", (wx, wy, 4.80), 2.20, 2.10, 0.26, sx_str, oak, brass, cyan, col)

    # 3. Open Upper Clockwork Automaton Bridge & Twin Pressurized Dome Turrets (Z = 6.90 .. 11.2 m)
    parts.append(_p("Asm_RoofDeck", mp.bm_box((0.0, -0.35, 7.12), (14.80, 12.60, 0.44)), basalt, col, 0.0))
    for sx in (-5.60, 5.60):
        parts.append(_p(f"Asm_TurretBase_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 8.60), 2.15, 2.80, 10, "Z"), stone, col, 0.02))
        parts.append(_p(f"Asm_TurretDome_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 10.65), 1.95, 1.50, 10, "Z", radius2=0.55), brass, col, 0.015))
        parts.append(_p(f"Asm_TurretCap_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 11.55), 0.36, 0.65, 8, "Z", radius2=0.10), gold, col, 0.0))

    # Open arched gantry bridge straddling the centered spinning Cam/Flywheel well at (0, 0, 7.40)
    parts.append(_p("Asm_CamWell", mp.bm_box((0.0, 0.0, 7.45), (5.40, 4.60, 0.38)), brass, col, 0.015))
    for sx in (-3.65, 3.65):
        parts.append(_p(f"Asm_BridgePier_{sx:.1f}", mp.bm_box((sx, 0.0, 8.80), (0.85, 2.40, 3.10)), iron, col, 0.015))
    parts.append(_p("Asm_BridgeBeam", mp.bm_beam((-3.90, 0.0, 10.25), (3.90, 0.0, 10.25), 0.72, 0.78), brass, col, 0.015))
    parts.append(_p("Asm_BridgeCrest", mp.bm_cylinder((0.0, 0.0, 10.85), 0.68, 0.72, 8, "Z", radius2=0.22), gold, col, 0.0))

    # 4. 4 Front Input Conveyor Hoods (+Y) + 1 Rear Output Hood (-Y), ALL with M_FF_PortVoid!
    for idx, ix in enumerate((+6.00, +2.00, -2.00, -6.00)):
        _add_conveyor_hood(parts, f"Asm_In{idx}", ix, +8.75, 0.0, +1.0, mats, col)
    _add_conveyor_hood(parts, "Asm_Out0", 0.00, -8.00, 0.0, -1.0, mats, col)

    # 5. Exact Power Mast at (+8.40, -4.95, 10.15) & Grounded Production Indicator Mast at (-6.93, -5.24, 11.19)
    parts.append(_p("Asm_PowBase", mp.bm_box((8.40, -4.95, 4.40), (1.10, 1.10, 8.80)), iron, col, 0.015))
    parts.append(_p("Asm_PowBrace", mp.bm_beam((6.80, -4.95, 7.20), (8.40, -4.95, 9.60), 0.36, 0.36), brass, col, 0.01))
    parts.append(_p("Asm_PowMast", mp.bm_cylinder((8.40, -4.95, 9.35), 0.24, 1.65, 10, "Z", radius2=0.14), brass, col, 0.0))
    parts.append(_p("Asm_PowHalo", mp.bm_tube_ring((8.40, -4.95, 10.05), 0.42, 0.22, 0.16, 12, "Z"), gold, col, 0.0))

    parts.append(_p("Asm_IndPlinth", mp.bm_box((-6.93, -5.24, 7.45), (0.85, 0.85, 0.48)), stone, col, 0.015))
    parts.append(_p("Asm_IndStand", mp.bm_cylinder((-6.93, -5.24, 9.35), 0.24, 3.60, 10, "Z", radius2=0.15), iron, col, 0.0))
    parts.append(_p("Asm_IndPlate", mp.bm_box((-6.93, -5.24, 11.10), (0.62, 0.62, 0.20)), brass, col, 0.01))
    return parts


def _make_grand_asm_cams_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Centered spinning twin Sun-Gold escapement flywheels & brass cam drums around (0,0,0), spinning around X."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Cams_Axle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.26, 7.20, 12, "X"), steel, col, 0.01))
    for sx in (-2.55, 2.55):
        parts.append(_p(f"Cams_WheelRim_{sx:.1f}", mp.bm_tube_ring((sx, 0.0, 0.0), 2.15, 1.78, 0.36, 20, "X"), gold, col, 0.0, True, 48.0))
        parts.append(_p(f"Cams_WheelGear_{sx:.1f}", mp.bm_spur_gear((sx, 0.0, 0.0), 2.34, 2.08, 1.76, 0.20, n_teeth=12, axis="X"), brass, col, 0.0))
        parts.append(_p(f"Cams_WheelHub_{sx:.1f}", mp.bm_cylinder((sx, 0.0, 0.0), 0.45, 0.56, 12, "X"), iron, col, 0.01))
        for k in range(6):
            th = math.radians(k * 60.0)
            parts.append(_p(f"Cams_Spoke_{sx:.1f}_{k}", mp.bm_beam((sx, 0.0, 0.0), (sx, 1.85 * math.cos(th), 1.85 * math.sin(th)), 0.16, 0.16), brass, col, 0.008))

    for idx, cx in enumerate((-1.35, -0.45, +0.45, +1.35)):
        ang = idx * 90.0
        cy, cz = 0.42 * math.cos(math.radians(ang)), 0.42 * math.sin(math.radians(ang))
        parts.append(_p(f"Cams_Lobe_{idx}", mp.bm_cylinder((cx, cy, cz), 0.62, 0.42, 12, "X"), brass, col, 0.015))
        parts.append(_p(f"Cams_Jewel_{idx}", mp.bm_cylinder((cx, cy * 1.3, cz * 1.3), 0.16, 0.48, 8, "X"), cyan, col, 0.0))
    return parts


def _make_drill_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped Derrick Bed & 4 Anchor Leg Piers (foot_01..04)
    parts.append(_p("Drill_Plinth", mp.bm_box((0.0, -2.40, 0.55), (5.40, 9.60, 1.10)), basalt, col, 0.03))
    parts.append(_p("Drill_WellCollar", mp.bm_tube_ring((0.0, 0.0, 0.65), 2.35, 1.45, 1.30, 16, "Z"), stone, col, 0.02))
    for sname, (fx, fy, _fz) in DRILL_SOCKETS:
        parts.append(_p(f"Drill_Pier_{sname}", mp.bm_frustum(0.0, 1.35, 0.58, 0.58, 0.44, 0.44, fx, fy), stone, col, 0.02))

    # 2. Rear Ore Hopper & Output Chute extending to Output0 at (0, -8.00, 1.00)
    parts.append(_p("Drill_ChuteBody", mp.bm_box((0.0, -5.20, 1.65), (2.75, 4.90, 2.20)), basalt, col, 0.03))
    _add_conveyor_hood(parts, "Drill_Out0", 0.00, -8.00, 0.0, -1.0, mats, col)

    # 3. Twin Brass & Copper Steam Piston Cylinders flanking central bore well
    for sx in (-1.95, 1.95):
        parts.append(_p(f"Drill_Cyl_{sx:.1f}", mp.bm_cylinder((sx, -1.80, 4.10), 0.72, 4.60, 14, "Z"), copper, col, 0.02))
        parts.append(_p(f"Drill_CylCap_{sx:.1f}", mp.bm_cylinder((sx, -1.80, 6.55), 0.84, 0.50, 14, "Z"), brass, col, 0.02))
        parts.append(_p(f"Drill_FurnaceBox_{sx:.1f}", mp.bm_box((sx, -1.80, 1.50), (1.42, 1.52, 1.64)), iron, col, 0.02))
        parts.append(_p(f"Drill_FurnaceGlow_{sx:.1f}", mp.bm_box((sx, -1.80, 1.45), (1.48, 0.84, 0.62)), ember, col, 0.0))

    # 4. Towering 18.0m Wrought-Iron & Brass Boring Derrick A-Frame
    leg_bases = [(-2.30, +0.20, 1.05), (+2.30, +0.20, 1.05), (+2.30, -5.20, 1.05), (-2.30, -5.20, 1.05)]
    leg_tops = [(-0.75, +0.40, 16.40), (+0.75, +0.40, 16.40), (+0.75, -1.40, 16.40), (-0.75, -1.40, 16.40)]
    for idx in range(4):
        parts.append(_p(f"Drill_DerrickLeg_{idx}", mp.bm_beam(leg_bases[idx], leg_tops[idx], 0.42, 0.42), iron, col, 0.02))
        p_mid = tuple(0.55 * leg_bases[idx][i] + 0.45 * leg_tops[idx][i] for i in range(3))
        inext = (idx + 1) % 4
        p_mid_next = tuple(0.55 * leg_bases[inext][i] + 0.45 * leg_tops[inext][i] for i in range(3))
        parts.append(_p(f"Drill_LegCollar_{idx}", mp.bm_box(p_mid, (0.56, 0.56, 0.42)), iron, col, 0.015))
        parts.append(_p(f"Drill_Brace_{idx}", mp.bm_beam(p_mid, p_mid_next, 0.24, 0.24), brass, col, 0.01))

    # Crown Pulley Headframe + Exact Power Finial at (+1.39, -0.21, 17.98)
    parts.append(_p("Drill_CrownDeck", mp.bm_box((0.0, -0.50, 16.55), (2.40, 2.40, 0.52)), stone, col, 0.02))
    parts.append(_p("Drill_CrownWheel", mp.bm_spur_gear((0.0, -0.50, 17.25), 1.05, 0.88, 0.28, 0.34, n_teeth=12, axis="X"), gold, col, 0.0))
    parts.append(_p("Drill_PowArm", mp.bm_beam((0.50, -0.21, 16.65), (1.39, -0.21, 17.85), 0.24, 0.24), brass, col, 0.01))
    parts.append(_p("Drill_PowFinial", mp.bm_tube_ring((1.39, -0.21, 17.95), 0.34, 0.16, 0.16, 12, "Z"), gold, col, 0.008))

    # Maintenance Ladder at (+2.50, -3.10, 0.4..5.4) & Indicator Mount at (0.00, -7.65, 2.85)
    _add_ladder(parts, "Drill_Lad", +2.50, -3.10, 0.30, 5.40, +1.0, brass, iron, col)
    parts.append(_p("Drill_IndBracket", mp.bm_box((0.0, -7.65, 2.75), (0.58, 0.58, 0.22)), brass, col, 0.015))
    return parts


def _make_drill_bit_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Centered spinning fluted Sun-Gold & steel drill bit around (0,0,0) spanning Z=-2.4..+3.8m."""
    steel = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Bit_Shaft", mp.bm_cylinder((0.0, 0.0, 0.65), 0.56, 6.20, 12, "Z"), steel, col, 0.015))
    parts.append(_p("Bit_Helix", mp.bm_coil_spring((0.0, 0.0, -0.45), 0.88, 0.22, 3.60, turns=3.2, steps_per_turn=14, wire_sides=6, axis="Z"), gold, col, 0.0, True, 180.0))
    parts.append(_p("Bit_Chuck", mp.bm_spur_gear((0.0, 0.0, 2.35), 1.35, 1.12, 0.52, 0.42, n_teeth=10, axis="Z"), brass, col, 0.0))
    return parts


def _make_vault_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStoneWall"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    # Heavy Two-Story Fortress Masonry Treasury Vault (4.8m x 7.2m core + protruding port hoods) + 4 Foot_01..04 piers
    parts.append(_p("Vault_Core", mp.bm_box((0.0, 0.0, 4.00), (4.60, 7.20, 7.80)), mahog, col, 0.04))
    parts.append(_p("Vault_BasePlinth", mp.bm_box((0.0, 0.0, 0.35), (5.05, 7.80, 0.70)), basalt, col, 0.03))
    parts.append(_p("Vault_RoofCornice", mp.bm_box((0.0, 0.0, 7.85), (5.10, 7.85, 0.52)), stone, col, 0.03))

    for sx in (-2.25, 2.25):
        out_dir = 1.0 if sx > 0 else -1.0
        for sy in (-3.35, 0.0, 3.35):
            parts.append(_p(f"Vault_Quoin_{sx:.1f}_{sy:.1f}", mp.bm_box((sx, sy, 4.00), (0.68, 0.78, 7.60)), stone, col, 0.025))
        # Side ornate clockwork vault wheel locks seated cleanly proud of +-2.59m pilaster face
        parts.append(_p(f"Vault_LockBack_{sx:.1f}", mp.bm_cylinder((sx + out_dir * 0.36, 0.0, 4.00), 1.48, 0.14, 16, "X"), basalt, col, 0.01))
        parts.append(_p(f"Vault_LockRing_{sx:.1f}", mp.bm_tube_ring((sx + out_dir * 0.44, 0.0, 4.00), 1.45, 1.10, 0.26, 20, "X"), brass, col, 0.015))
        parts.append(_p(f"Vault_LockGear_{sx:.1f}", mp.bm_spur_gear((sx + out_dir * 0.48, 0.0, 4.00), 1.05, 0.85, 0.24, 0.22, n_teeth=10, axis="X"), gold, col, 0.0))
        parts.append(_p(f"Vault_LockHub_{sx:.1f}", mp.bm_cylinder((sx + out_dir * 0.56, 0.0, 4.00), 0.36, 0.18, 12, "X"), brass, col, 0.01))

    for sname, (fx, fy, _fz) in VAULT_SOCKETS:
        parts.append(_p(f"Vault_Pier_{sname}", mp.bm_frustum(0.0, 1.10, 0.52, 0.52, 0.42, 0.42, fx, fy), stone, col, 0.02))

    # 4 Stacked Conveyor Hoods (Input0/1 @ +Y, Output1/2 @ -Y; Z=1.00 and Z=5.00), ALL with M_FF_PortVoid clear of +-3.60m core!
    _add_conveyor_hood(parts, "Vault_InBot", 0.0, +4.00, 0.0, +1.0, mats, col, void_depth=0.22)
    _add_conveyor_hood(parts, "Vault_InTop", 0.0, +4.00, 4.0, +1.0, mats, col, void_depth=0.22)
    _add_conveyor_hood(parts, "Vault_OutBot", 0.0, -4.00, 0.0, -1.0, mats, col, void_depth=0.22)
    _add_conveyor_hood(parts, "Vault_OutTop", 0.0, -4.00, 4.0, -1.0, mats, col, void_depth=0.22)

    # 4 Corner Vertical Ladders at X=+-2.42, Y=+-3.40
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_ladder(parts, f"Vault_Lad_{sx}_{sy}", sx * 2.42, sy * 3.40, 0.30, 7.60, sx, brass, iron, col)
    return parts


def _export_single(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    icon_name: str | None = None,
    qa_out: Path | None = None,
    texels: float = 0.32,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    parts = builder(mats, col)
    i256 = (ICON_DIR / f"{icon_name}_256.png") if icon_name else None
    i512 = (ICON_DIR / f"{icon_name}_512.png") if icon_name else None
    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=i256,
        icon_512=i512,
        cam_lens=38.0,
        texels_per_meter=texels,
        sockets=sockets,
        qa_out=qa_out,
    )


def _render_composite(
    icon_name: str,
    qa_name: str,
    body_fn,
    anim_fn,
    anim_offset: tuple[float, float, float],
    cam_loc: Vector,
    target: Vector,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in body_fn(mats, col):
        mp.apply_box_uv(o.data, 0.30, True)
        mp.apply_weighted_normals(o)
    for o in anim_fn(mats, col):
        mp.apply_box_uv(o.data, 0.42, True)
        mp.apply_weighted_normals(o)
        o.location = Vector(anim_offset)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 36.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MACHINE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / f"Icon_{icon_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, ICON_DIR / f"{icon_name}_256.png", ICON_DIR / f"{icon_name}_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / f"QA_{qa_name}.png", cam_loc, target, cam_lens=36.0)


def main() -> int:
    # 1. Clockwork Grand Assembler (Body + Cams + Composite Icon/QA)
    asm_ucx = [
        ("UCX_SM_FF_ClockworkGrandAssembler_01", (0.0, 0.15, 3.80), (16.40, 15.60, 7.60)),
        ("UCX_SM_FF_ClockworkGrandAssembler_02", (0.0, -0.35, 9.20), (13.60, 8.00, 4.20)),
    ]
    _export_single("SM_FF_ClockworkGrandAssembler", _make_grand_asm_parts, asm_ucx, Vector((22.0, -24.0, 17.5)), Vector((0.0, 0.0, 5.2)), sockets=GRAND_ASM_SOCKETS)
    _export_single("SM_FF_ClockworkGrandAssembler_Cams", _make_grand_asm_cams_parts, [], Vector((8.5, -8.5, 4.5)), Vector((0.0, 0.0, 0.0)), qa_out=QA_DIR / "QA_SM_FF_ClockworkGrandAssembler_Cams.png", texels=0.48)
    _render_composite("T_Icon_ClockworkGrandAssembler", "SM_FF_ClockworkGrandAssembler", _make_grand_asm_parts, _make_grand_asm_cams_parts, GRAND_ASM_CAMS_MOUNT, Vector((22.0, -24.0, 17.5)), Vector((0.0, 0.0, 5.2)))

    # 2. Deep-Core Drill (Body + Bit + Composite Icon/QA)
    drill_ucx = [
        ("UCX_SM_FF_DeepCoreDrill_01", (0.0, -2.50, 2.20), (5.20, 9.80, 4.40)),
        ("UCX_SM_FF_DeepCoreDrill_02", (0.0, -0.90, 11.20), (4.00, 4.80, 13.60)),
    ]
    _export_single("SM_FF_DeepCoreDrill", _make_drill_parts, drill_ucx, Vector((19.0, -21.0, 14.5)), Vector((0.0, -1.8, 7.6)), sockets=DRILL_SOCKETS)
    _export_single("SM_FF_DeepCoreDrill_Bit", _make_drill_bit_parts, [], Vector((5.5, -5.5, 3.5)), Vector((0.0, 0.0, 0.5)), qa_out=QA_DIR / "QA_SM_FF_DeepCoreDrill_Bit.png", texels=0.45)
    _render_composite("T_Icon_DeepCoreDrill", "SM_FF_DeepCoreDrill", _make_drill_parts, _make_drill_bit_parts, DRILL_BIT_MOUNT, Vector((19.0, -21.0, 14.5)), Vector((0.0, -1.8, 7.6)))

    # 3. Grand Storage Vault
    vault_ucx = [("UCX_SM_FF_GrandStorageVault_01", (0.0, 0.0, 4.00), (5.00, 8.20, 8.00))]
    _export_single("SM_FF_GrandStorageVault", _make_vault_parts, vault_ucx, Vector((12.5, -13.5, 9.8)), Vector((0.0, 0.0, 3.8)), sockets=VAULT_SOCKETS, icon_name="T_Icon_GrandStorageVault", qa_out=QA_DIR / "QA_SM_FF_GrandStorageVault.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
