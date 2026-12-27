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
    is_output: bool = False,
) -> None:
    """Standard 1.88m clear-width medieval conveyor hood with +12cm belt overlap & PortVoid (Input=Iron, Output=Brass)."""
    stone = mats["M_FF_DressedStone"]
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]

    mouth_y = port_y + dir_y * 0.12
    back_y = port_y - dir_y * 1.15
    mid_y = (mouth_y + back_y) * 0.5
    hood_d = abs(mouth_y - back_y)

    # Clear interior [-0.94..+0.94], walls outside (+-1.08), sill below belt (Z_rel=0.68), lintel at Z_rel=2.04
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((cx, mid_y, floor_z + 0.68), (2.40, hood_d, 0.24)), stone, col, 0.02))
    for sx in (-1.08, 1.08):
        parts.append(_p(f"{prefix}_Jamb_{sx:.2f}", mp.bm_box((cx + sx, mid_y, floor_z + 1.42), (0.28, hood_d, 1.32)), frame_mat, col, 0.015))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((cx, mid_y, floor_z + 2.12), (2.48, hood_d + 0.06, 0.28)), frame_mat, col, 0.02))
    parts.append(_p(f"{prefix}_TrimTop", mp.bm_box((cx, mouth_y - dir_y * 0.10, floor_z + 2.30), (2.10, 0.24, 0.16)), frame_mat, col, 0.01))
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


def _make_grand_asm_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Monumental Basalt & Stone Foundation Plinth (X: +-8.6, Y: -7.9..+8.4) + 11 Anchor Piers
    parts.append(_p("Asm_Foundation", mp.bm_box((0.0, 0.25, 0.72), (16.80, 14.90, 1.44)), basalt, col, 0.04))
    parts.append(_p("Asm_FloorCornice", mp.bm_box((0.0, 0.25, 1.54), (17.20, 15.20, 0.28)), stone, col, 0.03))
    for sname, (fx, fy, _fz) in GRAND_ASM_SOCKETS:
        parts.append(_p(f"Asm_Pier_{sname}", mp.bm_frustum(0.0, 1.62, 0.65, 0.65, 0.52, 0.52, fx, fy), stone, col, 0.0))

    # 2. Grand Mahogany Automaton Hall & Side Buttress Bays (Z = 1.68 .. 7.40 m)
    parts.append(_p("Asm_HallBody", mp.bm_box((0.0, -0.35, 4.30), (14.40, 12.20, 5.20)), mahog, col, 0.03))
    parts.append(_p("Asm_BeltDeck", mp.bm_box((0.0, 0.40, 2.25), (15.20, 14.80, 1.45)), stone, col, 0.02))
    for bx in (-7.25, -2.55, 2.55, 7.25):
        for sy in (-6.45, 5.75):
            parts.append(_p(f"Asm_Pilaster_{bx:.1f}_{sy:.1f}", mp.bm_box((bx, sy, 4.35), (0.85, 0.75, 5.45)), stone, col, 0.0))
            parts.append(_p(f"Asm_PilCollar_{bx:.1f}_{sy:.1f}", mp.bm_box((bx, sy, 6.85), (1.02, 0.90, 0.36)), brass, col, 0.0))

    # Warm hearth-amber mullioned clerestory windows + arched dressed-stone hoods centered between pilasters
    for wx in (-4.90, 0.0, 4.90):
        for sy_str, wy in (("+Y", 5.80), ("-Y", -6.50)):
            s_dir = 1.0 if sy_str == "+Y" else -1.0
            mp.add_mullioned_window(parts, f"Asm_Win_{sy_str}_{wx:.0f}", (wx, wy, 4.80), 2.10, 2.10, 0.26, sy_str, oak, brass, ember, col)
            parts.append(_p(f"Asm_WinHood_{sy_str}_{wx:.0f}", mp.bm_frustum(5.96, 6.34, 1.25, 0.22, 0.78, 0.22, wx, wy + s_dir * 0.04), stone, col, 0.0))
    for sx_str, wx in (("+X", 7.25), ("-X", -7.25)):
        s_dir = 1.0 if sx_str == "+X" else -1.0
        for wy in (-3.20, 2.20):
            mp.add_mullioned_window(parts, f"Asm_Win_{sx_str}_{wy:.0f}", (wx, wy, 4.80), 2.20, 2.10, 0.26, sx_str, oak, brass, ember, col)
            parts.append(_p(f"Asm_WinHood_{sx_str}_{wy:.0f}", mp.bm_frustum(5.96, 6.34, 0.22, 1.28, 0.22, 0.80, wx + s_dir * 0.04, wy), stone, col, 0.0))

    # 3. Open Upper Clockwork Automaton Bridge, Flush Z=7.40m Rooftop Deck, Gated Guardrails & Twin Dome Turrets
    parts.append(_p("Asm_RoofDeck", mp.bm_box((0.0, -0.35, 7.18), (14.80, 12.60, 0.44)), basalt, col, 0.0))
    for sy_trim in (-6.65, +5.95):
        parts.append(_p(f"Asm_RoofCopingY_{sy_trim:.1f}", mp.bm_box((0.0, sy_trim, 7.22), (15.10, 0.34, 0.34)), stone, col, 0.015))
        parts.append(_p(f"Asm_RoofTrimY_{sy_trim:.1f}", mp.bm_box((0.0, sy_trim, 7.35), (15.16, 0.40, 0.10)), brass, col, 0.0))
    for sx_trim in (-7.40, +7.40):
        parts.append(_p(f"Asm_RoofCopingX_{sx_trim:.1f}", mp.bm_box((sx_trim, -0.35, 7.22), (0.34, 12.90, 0.34)), stone, col, 0.015))
        parts.append(_p(f"Asm_RoofTrimX_{sx_trim:.1f}", mp.bm_box((sx_trim, -0.35, 7.35), (0.40, 12.96, 0.10)), brass, col, 0.0))
    for sx in (-5.60, 5.60):
        parts.append(_p(f"Asm_TurretBase_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 8.60), 2.15, 2.80, 10, "Z"), stone, col, 0.02))
        parts.append(_p(f"Asm_TurretDome_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 10.65), 1.95, 1.50, 10, "Z", radius2=0.55), brass, col, 0.015))
        parts.append(_p(f"Asm_TurretCap_{sx:.1f}", mp.bm_cylinder((sx, -0.35, 11.55), 0.36, 0.65, 8, "Z", radius2=0.10), gold, col, 0.0))

    # 3B. Rooftop Perimeter Wrought-Iron Guardrails with 4 Open 4.08m Walkway Boarding Gates + Rear-East Ladder Gate
    rail_runs = (
        ("Asm_RailNW", [(-7.34, +5.90, 7.40), (-2.04, +5.90, 7.40)]),
        ("Asm_RailNE", [(+2.04, +5.90, 7.40), (+7.34, +5.90, 7.40)]),
        ("Asm_RailSW", [(-7.34, -6.60, 7.40), (-2.04, -6.60, 7.40)]),
        ("Asm_RailSE", [(+2.04, -6.60, 7.40), (+6.06, -6.60, 7.40)]),
        ("Asm_RailERear", [(+7.34, -6.60, 7.40), (+7.34, -1.60, 7.40)]),
        ("Asm_RailEFrontStub", [(+7.34, +0.90, 7.40), (+7.34, +1.66, 7.40)]),
        ("Asm_RailWRear", [(-7.34, -6.60, 7.40), (-7.34, -1.60, 7.40)]),
        ("Asm_RailWFrontStub", [(-7.34, +0.90, 7.40), (-7.34, +1.66, 7.40)]),
    )
    for r_name, r_pts in rail_runs:
        mp.add_catwalk_railing(
            parts,
            r_name,
            r_pts,
            iron,
            col,
            height=0.96,
            mid_rail=True,
            closed=False,
            post_w=0.09,
            rail_w=0.075,
            ucx_out=ucx_out,
            ucx_mesh_name="SM_FF_ClockworkGrandAssembler",
        )
    # Decorative brass bollard finial caps flanking all 4 walkway gates + ladder entrance
    finial_bm = bmesh.new()
    gate_posts = (
        (-2.04, +5.90), (+2.04, +5.90),
        (-2.04, -6.60), (+2.04, -6.60),
        (+7.34, +1.66), (+7.34, +5.90),
        (-7.34, +1.66), (-7.34, +5.90),
        (+6.06, -6.60), (+7.34, -6.60),
    )
    for gx_f, gy_f in gate_posts:
        mp._append_bm(finial_bm, mp.bm_box((gx_f, gy_f, 8.36), (0.14, 0.14, 0.16)))
        mp._append_bm(finial_bm, mp.bm_cylinder((gx_f, gy_f, 8.49), 0.08, 0.12, 8, "Z", radius2=0.04))
    bmesh.ops.recalc_face_normals(finial_bm, faces=finial_bm.faces)
    parts.append(_p("Asm_GateFinials", finial_bm, brass, col, 0.0, False))

    # 3C. Full-Height Rear-East Climbing Ladder on Stone Corner Pilaster (X=+6.70, Y=-7.42, Z=0.00..7.40m) + 1.21m Top Gate
    lad_iron = bmesh.new()
    lad_brass = bmesh.new()
    for sx_l in (+6.38, +7.02):
        mp._append_bm(lad_iron, mp.bm_box((sx_l, -7.42, 4.18), (0.08, 0.08, 8.36)))
        for zb, y_wall in ((1.54, -7.20), (2.90, -6.95), (5.10, -6.45), (7.15, -6.60)):
            mp._append_bm(lad_iron, mp.bm_beam((sx_l, -7.42, zb), (sx_l, y_wall, zb), 0.07, 0.07))
    # Top safety grab-rails returning from ladder stiles cleanly into the rooftop ladder gate posts
    mp._append_bm(lad_iron, mp.bm_beam((+6.38, -7.42, 8.36), (+6.06, -6.60, 8.36), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((+7.02, -7.42, 8.36), (+7.34, -6.60, 8.36), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((+6.38, -7.42, 7.90), (+6.06, -6.60, 7.90), 0.06, 0.06))
    mp._append_bm(lad_iron, mp.bm_beam((+7.02, -7.42, 7.90), (+7.34, -6.60, 7.90), 0.06, 0.06))
    # Diagonal iron knee braces supporting the cantilevered rooftop landing apron cleanly under the ladder stiles
    mp._append_bm(lad_iron, mp.bm_beam((+6.42, -6.45, 5.85), (+6.42, -7.26, 7.12), 0.12, 0.12))
    mp._append_bm(lad_iron, mp.bm_beam((+6.98, -6.45, 5.85), (+6.98, -7.26, 7.12), 0.12, 0.12))
    # 18 solid brass rungs from Z=0.30m to Z=7.15m
    n_rungs = 18
    for i_r in range(n_rungs):
        rz = 0.30 + i_r * ((7.15 - 0.30) / (n_rungs - 1))
        mp._append_bm(lad_brass, mp.bm_cylinder((+6.70, -7.42, rz), 0.032, 0.64, 6, "X"))
    mp._append_bm(lad_brass, mp.bm_box((+6.70, -7.35, 7.35), (1.26, 0.08, 0.10)))
    bmesh.ops.recalc_face_normals(lad_iron, faces=lad_iron.faces)
    bmesh.ops.recalc_face_normals(lad_brass, faces=lad_brass.faces)
    parts.append(_p("Asm_LadderIron", lad_iron, iron, col, 0.0, False))
    parts.append(_p("Asm_LadderRungsBrass", lad_brass, brass, col, 0.0, False))
    parts.append(_p("Asm_LadderLanding", mp.bm_box((+6.70, -6.96, 7.25), (1.24, 0.78, 0.30)), basalt, col, 0.012))

    # Open arched gantry bridge straddling the centered spinning Cam/Flywheel well at (0, 0, 7.40)
    parts.append(_p("Asm_CamWell", mp.bm_box((0.0, 0.0, 7.45), (5.40, 4.60, 0.38)), brass, col, 0.015))
    for sx in (-3.65, 3.65):
        parts.append(_p(f"Asm_BridgePier_{sx:.1f}", mp.bm_box((sx, 0.0, 8.80), (0.85, 2.40, 3.10)), iron, col, 0.015))
    parts.append(_p("Asm_BridgeBeam", mp.bm_beam((-3.90, 0.0, 10.25), (3.90, 0.0, 10.25), 0.72, 0.78), brass, col, 0.015))
    parts.append(_p("Asm_BridgeCrest", mp.bm_cylinder((0.0, 0.0, 10.85), 0.68, 0.72, 8, "Z", radius2=0.22), gold, col, 0.0))

    # 4. 4 Front Input Conveyor Hoods (+Y) + 1 Rear Output Hood (-Y), ALL with M_FF_PortVoid!
    for idx, ix in enumerate((+6.00, +2.00, -2.00, -6.00)):
        _add_conveyor_hood(parts, f"Asm_In{idx}", ix, +8.75, 0.0, +1.0, mats, col, is_output=False)
    _add_conveyor_hood(parts, "Asm_Out0", 0.00, -8.00, 0.0, -1.0, mats, col, void_depth=0.50, is_output=True)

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
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    patina = mats["M_FF_PatinaCopper"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped Dressed-Stone & Riveted-Iron Derrick Foundation Bed + Octagonal Well Collar
    parts.append(_p("Drill_ToeSkirt", mp.bm_box((0.0, -2.40, -0.04), (5.85, 10.05, 0.56)), basalt, col, 0.02))
    parts.append(_p("Drill_Plinth", mp.bm_box((0.0, -2.40, 0.70), (5.50, 9.70, 0.94)), stone, col, 0.03))
    parts.append(_p("Drill_DeckSlab", mp.bm_box((0.0, -2.40, 1.24), (5.68, 9.86, 0.20)), basalt, col, 0.015))
    mp.add_riveted_iron_strap(parts, "Drill_PlinthStrapE", (2.78, -2.40, 0.72), (0.08, 9.40, 0.26), iron, col, rivet_count=4, rivet_axis="Y", rivet_face="+X", bevel=0.0)
    mp.add_riveted_iron_strap(parts, "Drill_PlinthStrapW", (-2.78, -2.40, 0.72), (0.08, 9.40, 0.26), iron, col, rivet_count=4, rivet_axis="Y", rivet_face="-X", bevel=0.0)
    mp.add_riveted_iron_strap(parts, "Drill_PlinthStrapN", (0.0, 2.48, 0.72), (5.20, 0.08, 0.26), iron, col, rivet_count=3, rivet_axis="X", rivet_face="+Y", bevel=0.0)

    parts.append(_p("Drill_WellCollar", mp.bm_tube_ring((0.0, 0.0, 1.48), 2.42, 1.38, 0.48, 12, "Z"), stone, col, 0.015))
    parts.append(_p("Drill_WellBrass", mp.bm_tube_ring((0.0, 0.0, 1.76), 2.15, 1.36, 0.18, 12, "Z"), brass, col, 0.0))
    for k in range(6):
        th = math.radians(k * 60.0 + 30.0)
        parts.append(_p(f"Drill_WellEmber_{k}", mp.bm_box((1.34 * math.cos(th), 1.34 * math.sin(th), 1.56), (0.14, 0.34, 0.24), (0.0, 0.0, math.degrees(th))), ember, col, 0.0))

    for sname, (fx, fy, _fz) in DRILL_SOCKETS:
        parts.append(_p(f"Drill_Pier_{sname}", mp.bm_frustum(-0.10, 1.42, 0.66, 0.66, 0.46, 0.46, fx, fy), stone, col, 0.015))
        parts.append(_p(f"Drill_Quoin_{sname}", mp.bm_box((fx, fy, 1.46), (0.92, 0.92, 0.22)), brass, col, 0.0))

    # 2. Enclosed Gothic Stone & Mahogany Steam-Crusher House (Y = -2.2 .. -7.1 m) + Output Hood
    parts.append(_p("Drill_HouseCore", mp.bm_box((0.0, -4.60, 2.38), (2.96, 4.70, 2.16)), mahog, col, 0.02))
    for px in (-1.45, 1.45):
        for py in (-2.35, -4.60, -6.85):
            parts.append(_p(f"Drill_HousePil_{px:.1f}_{py:.1f}", mp.bm_box((px, py, 2.40), (0.38, 0.42, 2.28)), stone, col, 0.0))
    for sx_str, fx_w in (("-X", -1.48), ("+X", 1.48)):
        mp.add_mullioned_window(parts, f"Drill_FurnWin_{sx_str}", (fx_w, -3.50, 2.35), 1.15, 0.95, 0.20, sx_str, oak, iron, ember, col)
        mp.add_mullioned_window(parts, f"Drill_FurnWinB_{sx_str}", (fx_w, -5.75, 2.35), 1.15, 0.95, 0.20, sx_str, oak, iron, ember, col)
    # Pitched patina-copper gable roof over crusher house (ridge along Y) + flared copper exhaust stacks
    for sx_r, ang_y in ((-1.0, -26.0), (1.0, 26.0)):
        parts.append(_p(f"Drill_HouseRoof_{sx_r}", mp.bm_box((sx_r * 0.88, -4.60, 3.86), (1.92, 5.10, 0.16), (0.0, ang_y, 0.0)), patina, col, 0.015))
    parts.append(_p("Drill_HouseRidge", mp.bm_box((0.0, -4.60, 4.28), (0.28, 5.20, 0.22)), brass, col, 0.0))
    parts.append(_p("Drill_HouseCornice", mp.bm_box((0.0, -4.60, 3.44), (3.30, 5.05, 0.20)), stone, col, 0.015))
    for sx_st in (-0.98, 0.98):
        parts.append(_p(f"Drill_Stack_{sx_st:.1f}", mp.bm_cylinder((sx_st, -5.95, 5.10), 0.22, 2.20, 10, "Z", radius2=0.17), copper, col, 0.0))
        parts.append(_p(f"Drill_StackRim_{sx_st:.1f}", mp.bm_tube_ring((sx_st, -5.95, 6.20), 0.28, 0.14, 0.14, 10, "Z"), brass, col, 0.0))
    _add_conveyor_hood(parts, "Drill_Out0", 0.00, -8.00, 0.0, -1.0, mats, col, is_output=True)

    # 3. Twin Heavy Copper Steam Boilers, Brass Banding Rings, Pressure Gauges & Steam Manifold Pipes
    for sx in (-1.95, 1.95):
        parts.append(_p(f"Drill_FurnaceBox_{sx:.1f}", mp.bm_box((sx, -1.80, 1.55), (1.46, 1.54, 1.50)), basalt, col, 0.015))
        parts.append(_p(f"Drill_FurnaceGlow_{sx:.1f}", mp.bm_box((sx, -1.80, 1.52), (1.52, 0.78, 0.56)), ember, col, 0.0))
        parts.append(_p(f"Drill_Cyl_{sx:.1f}", mp.bm_cylinder((sx, -1.80, 4.15), 0.72, 4.40, 12, "Z"), copper, col, 0.015))
        for rz in (2.55, 4.05, 5.55):
            parts.append(_p(f"Drill_CylBand_{sx:.1f}_{rz:.1f}", mp.bm_tube_ring((sx, -1.80, rz), 0.78, 0.70, 0.16, 12, "Z"), brass, col, 0.0))
        parts.append(_p(f"Drill_CylCap_{sx:.1f}", mp.bm_cylinder((sx, -1.80, 6.45), 0.84, 0.44, 12, "Z"), brass, col, 0.015))
        # Forward pressure gauge + brass steam manifold feeding the central boring gearbox bridge
        parts.append(_p(f"Drill_GaugeRim_{sx:.1f}", mp.bm_cylinder((sx, -2.56, 3.35), 0.22, 0.12, 8, "Y"), brass, col, 0.0))
        parts.append(_p(f"Drill_GaugeDial_{sx:.1f}", mp.bm_cylinder((sx, -2.62, 3.35), 0.16, 0.06, 8, "Y"), ember, col, 0.0))
        parts.append(_p(f"Drill_SteamPipe_{sx:.1f}", mp.bm_beam((sx, -1.80, 6.20), (sx * 0.52, -0.35, 6.05), 0.24, 0.24), copper, col, 0.0))
        parts.append(_p(f"Drill_GuideRod_{sx:.1f}", mp.bm_beam((sx, -1.80, 6.50), (sx * 0.78, -0.40, 8.20), 0.14, 0.14), brass, col, 0.0))

    # 4. Cast-Iron & Brass Boring Gearbox Bridge above Drill Chuck (Z = 5.35..6.85m, clears Bit_Chuck <= 5.20m!)
    parts.append(_p("Drill_GearBridge", mp.bm_box((0.0, -0.40, 5.95), (3.65, 1.85, 1.05)), iron, col, 0.02))
    parts.append(_p("Drill_GearHousing", mp.bm_cylinder((0.0, 0.0, 5.95), 1.28, 1.28, 12, "Z"), brass, col, 0.015))
    parts.append(_p("Drill_GearCrown", mp.bm_cylinder((0.0, 0.0, 6.72), 0.88, 0.42, 10, "Z", radius2=0.66), gold, col, 0.0))
    parts.append(_p("Drill_GearTopShaft", mp.bm_cylinder((0.0, 0.0, 11.40), 0.24, 9.60, 8, "Z"), iron, col, 0.0))

    # 5. 4-Bay Cross-Braced Victorian-Gothic Derrick Tower (Z = 1.2 .. 16.45 m)
    bays = [
        ((-2.35, +0.35), (+2.35, +0.35), (+2.35, -5.10), (-2.35, -5.10), 1.15, 0.42),
        ((-1.95, +0.38), (+1.95, +0.38), (+1.95, -4.15), (-1.95, -4.15), 4.65, 0.36),
        ((-1.55, +0.40), (+1.55, +0.40), (+1.55, -3.20), (-1.55, -3.20), 8.40, 0.32),
        ((-1.18, +0.42), (+1.18, +0.42), (+1.18, -2.28), (-1.18, -2.28), 12.40, 0.28),
        ((-0.82, +0.44), (+0.82, +0.44), (+0.82, -1.42), (-0.82, -1.42), 16.45, 0.26),
    ]
    for b_idx in range(len(bays) - 1):
        row0, row1 = bays[b_idx], bays[b_idx + 1]
        z0, w0 = row0[4], row0[5]
        z1, w1 = row1[4], row1[5]
        for idx in range(4):
            inext = (idx + 1) % 4
            p0 = (row0[idx][0], row0[idx][1], z0)
            p1 = (row1[idx][0], row1[idx][1], z1)
            q0 = (row0[inext][0], row0[inext][1], z0)
            q1 = (row1[inext][0], row1[inext][1], z1)
            parts.append(_p(f"Drill_Leg_{b_idx}_{idx}", mp.bm_beam(p0, p1, w0, w0), iron, col, 0.0))
            parts.append(_p(f"Drill_Collar_{b_idx}_{idx}", mp.bm_box(p1, (w1 * 1.45, w1 * 1.45, 0.30)), stone if b_idx == 1 else iron, col, 0.0))
            parts.append(_p(f"Drill_Tie_{b_idx}_{idx}", mp.bm_beam(p1, q1, 0.20, 0.20), iron, col, 0.0))
            parts.append(_p(f"Drill_DiagA_{b_idx}_{idx}", mp.bm_beam(p0, q1, 0.14, 0.14), brass, col, 0.0))
            parts.append(_p(f"Drill_DiagB_{b_idx}_{idx}", mp.bm_beam(q0, p1, 0.14, 0.14), iron, col, 0.0))

    # Mid-height Inspection Gallery @ Z=8.40m + Open Handrail + Extended Maintenance Ladder
    parts.append(_p("Drill_GalleryDeck", mp.bm_box((0.0, -1.40, 8.38), (3.85, 4.10, 0.22)), oak, col, 0.015))
    for rx, ry in ((-1.88, -3.40), (+1.88, -3.40), (+1.88, +0.60), (-1.88, +0.60)):
        parts.append(_p(f"Drill_GalPost_{rx:.1f}_{ry:.1f}", mp.bm_box((rx, ry, 8.95), (0.14, 0.14, 1.05)), iron, col, 0.0))
    for sx_rail in (-1.88, +1.88):
        parts.append(_p(f"Drill_GalRailX_{sx_rail:.1f}", mp.bm_box((sx_rail, -1.40, 9.42), (0.10, 4.10, 0.10)), brass, col, 0.0))
    parts.append(_p("Drill_GalRailS", mp.bm_box((0.0, -3.40, 9.42), (3.86, 0.10, 0.10)), brass, col, 0.0))
    parts.append(_p("Drill_GalRailN", mp.bm_box((0.0, +0.60, 9.42), (3.86, 0.10, 0.10)), brass, col, 0.0))

    # Crown Pulley Headframe + A-Frame Gantry + Beacon + Exact Power Finial at (+1.39, -0.21, 17.98)
    parts.append(_p("Drill_CrownDeck", mp.bm_box((0.0, -0.50, 16.55), (2.45, 2.45, 0.48)), stone, col, 0.015))
    parts.append(_p("Drill_CrownCornice", mp.bm_box((0.0, -0.50, 16.86), (2.60, 2.60, 0.18)), brass, col, 0.0))
    for sx_sheave in (-0.52, +0.52):
        parts.append(_p(f"Drill_SheaveArch_{sx_sheave:.1f}", mp.bm_beam((sx_sheave, -1.35, 16.85), (sx_sheave, -0.50, 17.95), 0.18, 0.18), iron, col, 0.0))
        parts.append(_p(f"Drill_SheaveArchB_{sx_sheave:.1f}", mp.bm_beam((sx_sheave, +0.35, 16.85), (sx_sheave, -0.50, 17.95), 0.18, 0.18), iron, col, 0.0))
    parts.append(_p("Drill_CrownWheel", mp.bm_spur_gear((-0.24, -0.50, 17.45), 1.00, 0.84, 0.24, 0.30, n_teeth=12, axis="X"), gold, col, 0.0))
    parts.append(_p("Drill_CrownWheelB", mp.bm_spur_gear((+0.24, -0.50, 17.45), 1.00, 0.84, 0.24, 0.30, n_teeth=12, axis="X"), brass, col, 0.0))
    parts.append(_p("Drill_CrownBeacon", mp.bm_cylinder((0.0, -0.50, 18.22), 0.22, 0.38, 8, "Z"), ember, col, 0.0))
    parts.append(_p("Drill_PowArm", mp.bm_beam((0.50, -0.21, 16.65), (1.39, -0.21, 17.85), 0.24, 0.24), brass, col, 0.0))
    parts.append(_p("Drill_PowFinial", mp.bm_tube_ring((1.39, -0.21, 17.95), 0.34, 0.16, 0.16, 10, "Z"), gold, col, 0.0))

    # Maintenance Ladder rising cleanly to Z=8.55m Inspection Gallery + Grounded Indicator Pedestal at (0.00, -7.65, 2.85)
    _add_ladder(parts, "Drill_Lad", +2.50, -3.10, 0.30, 8.55, +1.0, brass, iron, col)
    parts.append(_p("Drill_IndPlinth", mp.bm_box((0.0, -7.74, 2.46), (0.84, 0.72, 0.50)), stone, col, 0.015))
    parts.append(_p("Drill_IndTrim", mp.bm_box((0.0, -7.76, 2.71), (0.72, 0.62, 0.12)), iron, col, 0.01))
    parts.append(_p("Drill_IndBracket", mp.bm_box((0.0, -7.78, 2.81), (0.60, 0.54, 0.10)), brass, col, 0.01))
    return parts


def _make_drill_bit_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Heavy wrought-iron & Sun-Gold rock-crushing twin-helix auger bit around (0,0,0) spanning Z=-2.4..+3.0m."""
    iron = mats["M_FF_WroughtIron"]
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Bit_Shaft", mp.bm_cylinder((0.0, 0.0, 0.40), 0.44, 5.40, 12, "Z"), iron, col, 0.015))
    for bz in (-0.30, 1.35):
        parts.append(_p(f"Bit_Sleeve_{bz:.1f}", mp.bm_cylinder((0.0, 0.0, bz), 0.56, 0.34, 12, "Z"), brass, col, 0.0))
    # Tightly-hugging twin Sun-Gold & copper auger helices (offset 180 deg)
    bm_h1 = mp.bm_coil_spring((0.0, 0.0, -0.35), 0.62, 0.16, 3.20, turns=3.6, steps_per_turn=10, wire_sides=6, axis="Z")
    parts.append(_p("Bit_HelixA", bm_h1, gold, col, 0.0, True, 180.0))
    bm_h2 = mp.bm_coil_spring((0.0, 0.0, -0.35), 0.58, 0.14, 3.20, turns=3.6, steps_per_turn=10, wire_sides=6, axis="Z")
    bmesh.ops.transform(bm_h2, matrix=Matrix.Rotation(math.radians(180.0), 4, "Z"), verts=bm_h2.verts)
    parts.append(_p("Bit_HelixB", bm_h2, copper, col, 0.0, True, 180.0))

    # Heavy toothed iron & brass rock-breaker cutting crown at base (Z = -2.25 .. -1.35 m)
    parts.append(_p("Bit_CrownRing", mp.bm_cylinder((0.0, 0.0, -1.78), 0.84, 0.68, 12, "Z", radius2=0.58), iron, col, 0.0))
    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        tx, ty = 0.78 * math.cos(th), 0.78 * math.sin(th)
        parts.append(_p(f"Bit_Tooth_{k}", mp.bm_box((tx, ty, -1.98), (0.32, 0.18, 0.42), (0.0, 0.0, math.degrees(th))), gold, col, 0.0))

    # Stepped riveted brass & Sun-Gold bevel drive chuck at top (Z = +2.35 m -> world +4.95 m)
    parts.append(_p("Bit_ChuckCollar", mp.bm_cylinder((0.0, 0.0, 2.02), 0.92, 0.30, 12, "Z"), iron, col, 0.0))
    parts.append(_p("Bit_Chuck", mp.bm_spur_gear((0.0, 0.0, 2.35), 1.32, 1.10, 0.48, 0.42, n_teeth=12, axis="Z"), brass, col, 0.0))
    parts.append(_p("Bit_ChuckCap", mp.bm_cylinder((0.0, 0.0, 2.66), 0.72, 0.24, 12, "Z"), gold, col, 0.0))
    return parts


def _make_vault_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStoneWall"]
    patina = mats["M_FF_PatinaCopper"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    # Heavy Two-Story Fortress Masonry Treasury Vault (keep outer X <= +-2.47m so +-2.52m stacked ladders stand clear!)
    parts.append(_p("Vault_Core", mp.bm_box((0.0, 0.0, 4.15), (4.56, 7.20, 6.90)), mahog, col, 0.04))
    parts.append(_p("Vault_BasePlinth", mp.bm_box((0.0, 0.0, 0.35), (4.92, 7.80, 0.70)), basalt, col, 0.03))
    parts.append(_p("Vault_RoofCornice", mp.bm_box((0.0, 0.0, 7.85), (4.94, 7.95, 0.52)), stone, col, 0.03))

    # Pitched Patina-Copper & Basalt Vaulted Gable Roof (Z = 8.05 .. 9.35 m, eave X <= +-2.44m) + 4 Sun-Gold finials
    for sx_r, ang_y in ((-1.0, -24.0), (1.0, 24.0)):
        parts.append(_p(f"Vault_Roof_{sx_r}", mp.bm_box((sx_r * 1.20, 0.0, 8.62), (2.62, 7.90, 0.22), (0.0, ang_y, 0.0)), patina, col, 0.02))
    for end_y in (-3.65, 3.65):
        parts.append(_p(f"Vault_Gable_{end_y:.1f}", mp.bm_frustum(8.05, 9.22, 2.35, 0.22, 0.14, 0.18, 0.0, end_y), basalt, col, 0.02))
    parts.append(_p("Vault_RidgeBeam", mp.bm_box((0.0, 0.0, 9.24), (0.34, 8.05, 0.28)), iron, col, 0.015))
    for fx in (-2.20, 2.20):
        for fy in (-3.45, 3.45):
            parts.append(_p(f"Vault_CornerSpire_{fx:.1f}_{fy:.1f}", mp.bm_cylinder((fx, fy, 8.62), 0.24, 1.05, 8, "Z", radius2=0.05), gold, col, 0.0))

    for sx in (-2.20, 2.20):
        out_dir = 1.0 if sx > 0 else -1.0
        for sy in (-3.35, 0.0, 3.35):
            parts.append(_p(f"Vault_Quoin_{sx:.1f}_{sy:.1f}", mp.bm_box((sx, sy, 4.145), (0.50, 0.78, 6.89)), stone, col, 0.025))
        # 3 Horizontal riveted wrought-iron chest straps flanking side lock wheel (clear of +-1.55m lock radius & ladders)
        for sz_band in (1.75, 6.25):
            mp.add_riveted_iron_strap(parts, f"Vault_Band_{sx:.1f}_{sz_band:.1f}", (sx + out_dir * 0.14, 0.0, sz_band), (0.14, 6.10, 0.26), iron, col, rivet_count=3, rivet_axis="Y", rivet_face="+X" if out_dir > 0 else "-X")
        for sy_mid in (-2.28, +2.28):
            parts.append(_p(f"Vault_MidBand_{sx:.1f}_{sy_mid:.1f}", mp.bm_box((sx + out_dir * 0.14, sy_mid, 4.00), (0.14, 1.50, 0.26)), iron, col, 0.01))
        # Side ornate clockwork vault wheel locks seated cleanly proud of +-2.45m pilaster face
        parts.append(_p(f"Vault_LockBack_{sx:.1f}", mp.bm_cylinder((sx + out_dir * 0.36, 0.0, 4.00), 1.48, 0.14, 16, "X"), basalt, col, 0.01))
        parts.append(_p(f"Vault_LockRing_{sx:.1f}", mp.bm_tube_ring((sx + out_dir * 0.44, 0.0, 4.00), 1.45, 1.10, 0.26, 16, "X"), brass, col, 0.015))
        parts.append(_p(f"Vault_LockGear_{sx:.1f}", mp.bm_spur_gear((sx + out_dir * 0.48, 0.0, 4.00), 1.05, 0.85, 0.24, 0.22, n_teeth=10, axis="X"), gold, col, 0.0))
        parts.append(_p(f"Vault_LockHub_{sx:.1f}", mp.bm_cylinder((sx + out_dir * 0.56, 0.0, 4.00), 0.36, 0.18, 12, "X"), brass, col, 0.01))

    for sname, (fx, fy, _fz) in VAULT_SOCKETS:
        parts.append(_p(f"Vault_Pier_{sname}", mp.bm_frustum(0.0, 1.10, 0.52, 0.52, 0.42, 0.42, fx, fy), stone, col, 0.02))

    # 4 Stacked Conveyor Hoods (Input0/1 @ +Y, Output1/2 @ -Y; Z=1.00 and Z=5.00), ALL with M_FF_PortVoid clear of +-3.60m core!
    _add_conveyor_hood(parts, "Vault_InBot", 0.0, +4.00, 0.0, +1.0, mats, col, void_depth=0.22, is_output=False)
    _add_conveyor_hood(parts, "Vault_InTop", 0.0, +4.00, 4.0, +1.0, mats, col, void_depth=0.22, is_output=False)
    _add_conveyor_hood(parts, "Vault_OutBot", 0.0, -4.00, 0.0, -1.0, mats, col, void_depth=0.22, is_output=True)
    _add_conveyor_hood(parts, "Vault_OutTop", 0.0, -4.00, 4.0, -1.0, mats, col, void_depth=0.22, is_output=True)

    # 4 Stack-Aligned Vertical Ladders at exact BP_LadderComponent (X=+-2.52, Y=+-3.70, Z=0.00..8.00 m)
    # Uniform 0.40m rung period (0.20 + k*0.40) and unbeveled ends align seamlessly with both Mk.1 & Mk.2!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            rx = sx * 2.52
            cy_l = sy * 3.70
            prefix = f"Vault_Lad_{sx:+.0f}_{sy:+.0f}"
            for ry_off in (-0.28, +0.28):
                parts.append(_p(f"{prefix}_Rail_{ry_off:+.2f}", mp.bm_box((rx, cy_l + ry_off, 4.00), (0.08, 0.08, 8.00)), iron, col, 0.0))
            for k in range(20):
                rz = 0.20 + k * 0.40
                parts.append(_p(f"{prefix}_Rung_{k}", mp.bm_cylinder((rx, cy_l, rz), 0.036, 0.56, 6, "Y"), brass, col, 0.0, False))
            for bz in (0.45, 2.00, 4.00, 6.00, 7.60):
                parts.append(_p(f"{prefix}_Bracket_{bz:.2f}", mp.bm_box((sx * 2.34, cy_l - sy * 0.06, bz), (0.36, 0.72, 0.08)), iron, col, 0.0))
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
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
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
        ucx_bmeshes=ucx_bmeshes,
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
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only_vault = "--only-vault" in argv
    only_asm = "--only-asm" in argv

    if not only_vault:
        # 1. Clockwork Grand Assembler (Body + Cams + Composite Icon/QA)
        asm_ucx = [
            ("UCX_SM_FF_ClockworkGrandAssembler_PlinthMain", (0.0, +1.35, 0.84), (17.20, 15.40, 1.68)),
            ("UCX_SM_FF_ClockworkGrandAssembler_PlinthRearW", (-1.65, -7.10, 0.84), (13.50, 1.50, 1.68)),
            ("UCX_SM_FF_ClockworkGrandAssembler_PlinthRearE", (+6.75, -6.83, 0.84), (3.30, 0.96, 1.68)),
            ("UCX_SM_FF_ClockworkGrandAssembler_Hall", (0.0, -0.35, 4.54), (14.80, 12.60, 5.72)),
            ("UCX_SM_FF_ClockworkGrandAssembler_FrontDeck", (0.0, +7.45, 2.40), (15.40, 2.70, 1.55)),
            ("UCX_SM_FF_ClockworkGrandAssembler_RearOut", (0.0, -7.30, 1.40), (3.00, 1.60, 2.80)),
            ("UCX_SM_FF_ClockworkGrandAssembler_Upper", (0.0, -0.35, 9.60), (14.60, 4.00, 4.40)),
            ("UCX_SM_FF_ClockworkGrandAssembler_PowMast", (+8.40, -4.95, 5.10), (1.10, 1.10, 10.20)),
            ("UCX_SM_FF_ClockworkGrandAssembler_LadderWall", (+6.70, -6.96, 3.70), (1.24, 0.80, 7.40)),
        ]
        asm_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
        _export_single(
            "SM_FF_ClockworkGrandAssembler",
            lambda m, c: _make_grand_asm_parts(m, c, asm_ucx_bmeshes),
            asm_ucx,
            Vector((22.0, -24.0, 17.5)),
            Vector((0.0, 0.0, 5.2)),
            sockets=GRAND_ASM_SOCKETS,
            ucx_bmeshes=asm_ucx_bmeshes,
        )
        if only_asm:
            _render_composite("T_Icon_ClockworkGrandAssembler", "SM_FF_ClockworkGrandAssembler", _make_grand_asm_parts, _make_grand_asm_cams_parts, GRAND_ASM_CAMS_MOUNT, Vector((22.0, -24.0, 17.5)), Vector((0.0, 0.0, 5.2)))
            return 0
        _export_single("SM_FF_ClockworkGrandAssembler_Cams", _make_grand_asm_cams_parts, [], Vector((8.5, -8.5, 4.5)), Vector((0.0, 0.0, 0.0)), qa_out=QA_DIR / "QA_SM_FF_ClockworkGrandAssembler_Cams.png", texels=0.48)
        _render_composite("T_Icon_ClockworkGrandAssembler", "SM_FF_ClockworkGrandAssembler", _make_grand_asm_parts, _make_grand_asm_cams_parts, GRAND_ASM_CAMS_MOUNT, Vector((22.0, -24.0, 17.5)), Vector((0.0, 0.0, 5.2)))

        # 2. Deep-Core Drill (Body + Bit + Composite Icon/QA) — 6 single-token UCX hulls clearing ladder!
        drill_ucx = [
            ("UCX_SM_FF_DeepCoreDrill_PlinthMain", (-0.30, -2.65, 0.70), (5.10, 10.40, 1.40)),
            ("UCX_SM_FF_DeepCoreDrill_PlinthS", (+2.55, -5.95, 0.70), (0.60, 3.60, 1.40)),
            ("UCX_SM_FF_DeepCoreDrill_PlinthN", (+2.55, +0.25, 0.70), (0.60, 4.60, 1.40)),
            ("UCX_SM_FF_DeepCoreDrill_CrusherHouse", (0.0, -5.00, 2.75), (3.40, 5.90, 3.10)),
            ("UCX_SM_FF_DeepCoreDrill_DerrickLower", (0.0, -2.00, 5.20), (4.40, 5.40, 6.80)),
            ("UCX_SM_FF_DeepCoreDrill_DerrickUpper", (0.0, -0.90, 13.40), (3.20, 3.80, 9.70)),
        ]
        _export_single("SM_FF_DeepCoreDrill", _make_drill_parts, drill_ucx, Vector((19.0, -21.0, 14.5)), Vector((0.0, -1.8, 7.6)), sockets=DRILL_SOCKETS)
        _export_single("SM_FF_DeepCoreDrill_Bit", _make_drill_bit_parts, [], Vector((5.5, -5.5, 3.5)), Vector((0.0, 0.0, 0.5)), qa_out=QA_DIR / "QA_SM_FF_DeepCoreDrill_Bit.png", texels=0.45)
        _render_composite("T_Icon_DeepCoreDrill", "SM_FF_DeepCoreDrill", _make_drill_parts, _make_drill_bit_parts, DRILL_BIT_MOUNT, Vector((19.0, -21.0, 14.5)), Vector((0.0, -1.8, 7.6)))

    # 3. Grand Storage Vault
    vault_ucx = [
        ("UCX_SM_FF_GrandStorageVault_01",       (0.0,  0.00, 4.05), (4.85, 7.40, 8.10)),
        ("UCX_SM_FF_GrandStorageVault_Roof",     (0.0,  0.00, 8.68), (4.30, 7.30, 1.36)),
        ("UCX_SM_FF_GrandStorageVault_HoodBotN", (0.0, +3.88, 1.20), (2.52, 0.54, 2.38)),
        ("UCX_SM_FF_GrandStorageVault_HoodBotS", (0.0, -3.88, 1.20), (2.52, 0.54, 2.38)),
        ("UCX_SM_FF_GrandStorageVault_HoodTopN", (0.0, +3.88, 5.47), (2.52, 0.54, 1.82)),
        ("UCX_SM_FF_GrandStorageVault_HoodTopS", (0.0, -3.88, 5.47), (2.52, 0.54, 1.82)),
    ]
    _export_single("SM_FF_GrandStorageVault", _make_vault_parts, vault_ucx, Vector((12.5, -13.5, 9.8)), Vector((0.0, 0.0, 3.8)), sockets=VAULT_SOCKETS, icon_name="T_Icon_GrandStorageVault", qa_out=QA_DIR / "QA_SM_FF_GrandStorageVault.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
