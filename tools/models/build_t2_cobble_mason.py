#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 Cobble & Gear Mason
(SM_FF_CobbleGearMason), replacing vanilla Assembler Mk.1 (Build_AssemblerMk1_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,-50,-20)cm, rot=(0,0,0)):
  - Actor (ax, ay, az) cm -> Blender (bx, by, bz) m = (ax/100, -(ay+50)/100, (az+20)/100)
  - Input0:  Actor (+200, -600, 100)       -> Blender (+2.000, +5.500, 1.200) (Hood +Y -> +5.64)
  - Input1:  Actor (-200, -600, 100)       -> Blender (-2.000, +5.500, 1.200) (Hood +Y -> +5.64)
  - Output0: Actor (   0, +500, 100)       -> Blender ( 0.000, -5.500, 1.200) (Hood -Y -> -5.64)
  - Power:   MeshLocal (+483.5, +123.6, +695.0) [parent = mesh proxy] -> Blender (+4.835, -1.236, 6.950)
  - Indicat: Actor (+144.2,  -58.0, +737.1)-> Blender (+1.442, +0.080, 7.571)
  - Sockets: 6x foot_01..foot_06 at exact UE mesh-local coords (Z=1.00m)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_cobble_mason.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

REF_STATIC_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "AssemblerMk1"
    / "Mesh"
    / "AssemblerMk1_static.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier02" / "SM_FF_CobbleGearMason.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_CobbleGearMason.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_CobbleGearMason_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_CobbleGearMason_512.png"

MASON_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.736, -4.618, 1.000)),
    ("foot_02", (-3.710, 0.026, 1.000)),
    ("foot_03", (-3.709, 4.594, 1.000)),
    ("foot_04", (3.732, -4.618, 1.000)),
    ("foot_05", (3.732, 0.028, 1.000)),
    ("foot_06", (3.732, 4.615, 1.000)),
]


def _add_hood_channel(
    parts: list[bpy.types.Object],
    tag: str,
    cx: float,
    port_y: float,
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_output: bool = False,
) -> None:
    """Build 1.88m interior clear conveyor port hood extending 14cm past port_y along dir_y (Input=Iron, Output=Brass)."""
    oak, stone = mats["M_FF_WarmOak"], mats["M_FF_DressedStone"]
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]
    # Sill sits at Z=1.00m (Actor 80cm), lintel at Z=2.18m (Actor 198cm)
    y_outer = port_y + dir_y * 0.14
    y_len = 1.10
    y_mid = y_outer - dir_y * (y_len * 0.5)
    parts.append(mp.create_part(f"Mason_PortSill_{tag}", mp.bm_box((cx, y_mid, 0.50), (2.44, y_len, 1.00)), stone, col, 0.025, bevel_segments=1))
    parts.append(mp.create_part(f"Mason_PortBed_{tag}", mp.bm_box((cx, y_mid, 1.02), (1.92, y_len + 0.04, 0.12)), frame_mat, col, 0.01, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_PortCheek_{tag}_{sx}", mp.bm_box((cx + sx * 1.10, y_mid, 1.62), (0.32, y_len, 1.18)), frame_mat, col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"Mason_PortPost_{tag}_{sx}", mp.bm_box((cx + sx * 1.24, y_outer - dir_y * 0.16, 1.62), (0.16, 0.28, 1.28)), frame_mat, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part(f"Mason_PortLintel_{tag}", mp.bm_box((cx, y_mid, 2.24), (2.56, y_len + 0.06, 0.22)), frame_mat, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part(f"Mason_PortHood_{tag}", mp.bm_box((cx, y_mid, 2.48), (2.50, y_len, 0.28)), oak, col, 0.02, bevel_segments=1))
    mp.add_port_void_plane(
        parts,
        f"Mason_PortVoid_{tag}",
        (cx, y_outer - dir_y * 0.88, 1.60),
        1.86,
        1.02,
        "+Y" if dir_y > 0 else "-Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )


def build_cobble_gear_mason() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    cobble = mats["M_FF_StoneCobble"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    steel = mats["M_FF_MithrilSteel"]
    copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Masonry Workshop Base & 6 Dressed-Stone Corner/Mid Piers above all foot sockets
    for sname, (fx, fy, _fz) in MASON_SOCKETS:
        parts.append(mp.create_part(f"Mason_Pier_{sname}", mp.bm_frustum(0.0, 2.45, 0.54, 0.54, 0.44, 0.44, cx=fx, cy=fy), stone, export_col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"Mason_PierCap_{sname}", mp.bm_box((fx, fy, 2.52), (0.94, 0.94, 0.20)), iron, export_col, 0.012, bevel_segments=1))

    # Perimeter Cobblestone & Dressed-Stone Workshop Skirt Walls (Z = 0.0..2.65m)
    parts.append(mp.create_part("Mason_SlabFloor", mp.bm_box((0.0, 0.0, 0.52), (7.30, 9.10, 1.04)), cobble, export_col, 0.03, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_SideWall_{sx}", mp.bm_box((sx * 3.55, 0.0, 1.85), (0.56, 8.90, 1.66)), cobble, export_col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"Mason_SideCap_{sx}", mp.bm_box((sx * 3.60, 0.0, 2.74), (0.76, 9.40, 0.22)), oak, export_col, 0.02, bevel_segments=1))

    # Back wall bridging between Input0 (+2.00) and Input1 (-2.00) and front Output0 (0.00) wings
    parts.append(mp.create_part("Mason_InDividerWall", mp.bm_box((0.0, 4.35, 1.85), (1.72, 0.72, 1.66)), cobble, export_col, 0.025, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_OutWing_{sx}", mp.bm_box((sx * 2.40, -4.40, 1.85), (2.25, 0.68, 1.66)), cobble, export_col, 0.025, bevel_segments=1))

    # 2. Exact Dual-Input & Single-Output Conveyor Port Hoods (10-14cm overlap)
    _add_hood_channel(parts, "In0", 2.00, 5.50, +1.0, mats, export_col, is_output=False)
    _add_hood_channel(parts, "In1", -2.00, 5.50, +1.0, mats, export_col, is_output=False)
    _add_hood_channel(parts, "Out0", 0.00, -5.50, -1.0, mats, export_col, is_output=True)

    # 3. Heavy Open-Bay Timber Post-and-Beam Gantry Frame (Z = 2.65..6.85m) matching T2_02 concept
    post_xs = (-3.62, 3.62)
    post_ys = (-4.55, 0.00, 4.55)
    for px in post_xs:
        for py in post_ys:
            parts.append(mp.create_part(f"Mason_Post_{px:.1f}_{py:.1f}", mp.bm_box((px, py, 4.72), (0.48, 0.48, 3.96)), oak, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"Mason_PostBracket_{px:.1f}_{py:.1f}", mp.bm_box((px, py, 6.56), (0.56, 0.56, 0.34)), iron, export_col, 0.012, bevel_segments=1))
            if abs(py) > 1.0:
                sy = -1.0 if py > 0 else 1.0
                parts.append(mp.create_part(f"Mason_KneeY_{px:.1f}_{py:.1f}", mp.bm_beam((px, py, 5.05), (px, py + sy * 1.45, 6.50), 0.24, 0.24), oak, export_col, 0.014, bevel_segments=1))
            sx_in = -1.0 if px > 0 else 1.0
            parts.append(mp.create_part(f"Mason_KneeX_{px:.1f}_{py:.1f}", mp.bm_beam((px, py, 5.15), (px + sx_in * 1.45, py, 6.50), 0.24, 0.24), oak, export_col, 0.014, bevel_segments=1))

    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_GantryTopX_{sy}", mp.bm_box((0.0, sy * 4.55, 6.62), (7.86, 0.48, 0.44)), oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Mason_GantryMidX", mp.bm_box((0.0, 0.0, 6.62), (7.60, 0.44, 0.42)), oak, export_col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_GantryTopY_{sx}", mp.bm_box((sx * 3.62, 0.0, 6.62), (0.48, 9.65, 0.44)), oak, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"Mason_GantryMidRailY_{sx}", mp.bm_box((sx * 3.62, 0.0, 4.45), (0.34, 9.10, 0.28)), oak, export_col, 0.015, bevel_segments=1))

    # Twin longitudinal upper press crown girders supporting the screw-press turret
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_PressBeam_{sx}", mp.bm_box((sx * 1.25, 0.0, 6.62), (0.38, 9.30, 0.42)), oak, export_col, 0.018, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_PressCross_{sy}", mp.bm_box((0.0, sy * 1.55, 6.62), (7.50, 0.38, 0.40)), oak, export_col, 0.018, bevel_segments=1))

    # 4. Central Forged-Iron Screw Press Assembly & Work Anvil Platform (moving platen & top wheel split to animated sub-meshes!)
    parts.append(mp.create_part("Mason_PressBed", mp.bm_frustum(1.00, 1.95, 2.25, 2.35, 1.85, 1.95, 0.0, 0.0), stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("Mason_AnvilDie", mp.bm_box((0.0, 0.0, 2.15), (2.40, 2.50, 0.40)), iron, export_col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_PressCol_{sx}", mp.bm_box((sx * 1.25, 0.0, 4.35), (0.34, 0.56, 4.65)), iron, export_col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("Mason_PressCrownBox", mp.bm_box((0.0, 0.0, 6.72), (2.85, 1.25, 0.65)), iron, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Mason_PressBrassNut", mp.bm_cylinder((0.0, 0.0, 7.25), 0.44, 0.52, 12, "Z"), brass, export_col, 0.01, bevel_segments=1))

    # Twin internal timber feed troughs from Input0/1 merging onto the Anvil Die -> Output0
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_InChute_{sx}", mp.bm_beam((sx * 2.00, 4.65, 1.04), (sx * 0.65, 1.15, 1.98), 1.05, 0.16), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_OutChute", mp.bm_beam((0.0, -1.15, 1.98), (0.0, -4.45, 1.04), 0.16, 1.18), iron, export_col, 0.01, bevel_segments=1))

    # 5. Exterior Spur Gears on -X Flank shifted clear of Y=0 ladder corridor (Big brass gear & +X flywheel split to animated sub-meshes!)
    gears = [
        ("Mason_GearTop", (-3.96, 1.58, 4.45), 1.10, 0.88, 0.24, 12, iron),
        ("Mason_GearPinion", (-3.96, 2.15, 2.35), 0.78, 0.62, 0.24, 10, iron),
    ]
    for gname, (gx, gy, gz), r_out, r_root, bore, nt, gmat in gears:
        parts.append(mp.create_part(gname, mp.bm_spur_gear((gx, gy, gz), r_out, r_root, bore, 0.30, n_teeth=nt, axis="X"), gmat, export_col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"{gname}_Axle", mp.bm_cylinder((gx + 0.26, gy, gz), bore * 0.92, 0.85, 10, "X"), steel, export_col, 0.0, bevel_segments=1))
        parts.append(mp.create_part(f"{gname}_HubCap", mp.bm_cylinder((gx - 0.14, gy, gz), bore * 1.45, 0.16, 10, "X"), brass if gmat == iron else iron, export_col, 0.006, bevel_segments=1))
    # Static axle journal & pillow block for animated Mason_GearBig at (-3.96, -1.85, 3.15) & +X Flywheel at (3.98, 0.0, 3.80)
    parts.append(mp.create_part("Mason_GearBig_Pillow", mp.bm_box((-3.62, -1.85, 2.94), (0.48, 0.56, 0.62)), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_GearBig_Axle", mp.bm_cylinder((-3.70, -1.85, 3.15), 0.22, 0.85, 10, "X"), steel, export_col, 0.0, bevel_segments=1))
    parts.append(mp.create_part("Mason_FlyHub_Journal", mp.bm_cylinder((3.72, 0.0, 3.80), 0.26, 0.68, 12, "X"), copper, export_col, 0.008, bevel_segments=1))

    # 6. Ladder Bracket along -X cleanly clear of exterior spur gears (Y in [-0.28..+0.28] vs gears <= -0.37 / >= +0.48!)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mason_LadRail_{sy}", mp.bm_box((-4.48, sy * 0.28, 3.55), (0.09, 0.09, 6.20)), iron, export_col, 0.0, bevel_segments=1))
    for ri in range(12):
        parts.append(mp.create_part(f"Mason_LadRung_{ri}", mp.bm_cylinder((-4.48, 0.0, 0.65 + ri * 0.50), 0.032, 0.56, 6, "Y"), steel, export_col, 0.0, bevel_segments=1))
    for bz in (1.50, 6.48):
        parts.append(mp.create_part(f"Mason_LadStandoff_{bz:.2f}", mp.bm_box((-4.04, 0.0, bz), (0.90, 0.56, 0.14)), iron, export_col, 0.01, bevel_segments=1))

    # 7. Exact Power Mast at PowerInput. FGPowerConnectionComponent is parented to the
    #    FGColoredInstanceMeshProxy (mesh-local, NOT Actor space): MeshLocal (483.5, 123.6, 695.0) cm
    #    -> Blender (+4.835, -1.236, 6.950). Copper insulator cap top sits exactly on the wire point.
    pm_x, pm_y, pm_z = 4.835, -1.236, 6.950
    shaft_bot, shaft_top = 0.575, pm_z - 0.20
    parts.append(mp.create_part("Mason_PowPlinth", mp.bm_frustum(0.0, 0.65, 0.44, 0.44, 0.34, 0.34, pm_x, pm_y), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Mason_PowShaft", mp.bm_box((pm_x, pm_y, 0.5 * (shaft_bot + shaft_top)), (0.28, 0.28, shaft_top - shaft_bot)), oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Mason_PowBraceTop", mp.bm_beam((3.62, pm_y, 6.45), (pm_x, pm_y, 6.45), 0.22, 0.22), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_PowBraceDiag", mp.bm_beam((3.62, pm_y, 4.65), (pm_x, pm_y, 6.30), 0.18, 0.18), oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_PowRing", mp.bm_tube_ring((pm_x, pm_y, pm_z - 0.12), 0.28, 0.19, 0.18, 16, "Z"), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_PowCoil", mp.bm_cylinder((pm_x, pm_y, pm_z - 0.13), 0.13, 0.26, 14, "Z"), copper, export_col, 0.008, bevel_segments=1))

    # 8. Production Indicator Pedestal rising from Press Crown at Actor (144.2, -58.0, 737.1) -> Blender (+1.442, +0.080, 7.571)
    ind_x, ind_y, ind_z = 1.442, 0.080, 7.571
    parts.append(mp.create_part("Mason_IndPedestal", mp.bm_box((ind_x, ind_y, 7.26), (0.34, 0.34, 0.62)), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Mason_IndPad", mp.bm_box((ind_x, ind_y, ind_z - 0.03), (0.40, 0.40, 0.12)), iron, export_col, 0.01, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_CobbleGearMason_01", (0.0, 0.0, 1.40), (7.80, 9.60, 2.80)),
        ("UCX_SM_FF_CobbleGearMason_02", (0.0, 0.0, 3.95), (7.60, 9.20, 2.30)),
        ("UCX_SM_FF_CobbleGearMason_Upper", (0.0, 0.0, 6.00), (7.60, 9.20, 1.72)),
        ("UCX_SM_FF_CobbleGearMason_InHoods", (0.0, +5.09, 1.32), (6.50, 1.15, 2.64)),
        ("UCX_SM_FF_CobbleGearMason_Crown", (0.0, 0.0, 7.50), (2.90, 2.90, 0.85)),
        ("UCX_SM_FF_CobbleGearMason_03", (pm_x, pm_y, 3.60), (0.65, 0.65, 7.20)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-14.5, -13.5, 16.0)), 4200.0, 8.0),
        ("Studio_Fill_Light", Vector((14.0, -9.5, 10.5)), 1800.0, 9.5),
        ("Studio_Rim_Light", Vector((10.0, 14.5, 13.5)), 2400.0, 7.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CobbleGearMason",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-14.0, -14.2, 10.6)),
        target=Vector((0.0, 0.0, 3.6)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=44.0,
        texels_per_meter=0.35,
        sockets=MASON_SOCKETS,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_CobbleGearMason.png",
    )

    # Export 4 animated kinetic sub-meshes pivoted cleanly at their local centers!
    sub_lights = [
        ("Studio_Key_Light", Vector((-6.5, -6.5, 7.5)), 2400.0, 5.0),
        ("Studio_Fill_Light", Vector((6.0, -5.0, 5.0)), 1100.0, 6.0),
        ("Studio_Rim_Light", Vector((4.5, 6.5, 6.0)), 1400.0, 5.0),
    ]
    blend_dir = BLEND_OUT.parent
    fbx_dir = FBX_OUT.parent

    # 1. SM_FF_CobbleGearMason_TopWheel (pivot=(0,0,7.82), spins around Z)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t2_materials()
    sp = [mp.create_part("MTW_Rim", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.38, 1.18, 0.22, 16, "Z"), ms["M_FF_WroughtIron"], col_s, 0.01, bevel_segments=1)]
    sp.append(mp.create_part("MTW_Hub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.30, 0.34, 12, "Z"), ms["M_FF_Brass"], col_s, 0.008, bevel_segments=1))
    for k in range(6):
        ang = k * (math.pi / 3.0)
        sp.append(mp.create_part(f"MTW_Spoke_{k}", mp.bm_beam((0.0, 0.0, 0.0), (1.24 * math.cos(ang), 1.24 * math.sin(ang), 0.0), 0.12, 0.12), ms["M_FF_WroughtIron"], col_s, 0.0, bevel_segments=1))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CobbleGearMason_TopWheel", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((3.5, -3.5, 3.2)), target=Vector((0.0, 0.0, 0.0)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_CobbleGearMason_TopWheel.blend", fbx_out=fbx_dir / "SM_FF_CobbleGearMason_TopWheel.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_T2_DIR / "QA_SM_FF_CobbleGearMason_TopWheel.png",
    )

    # 2. SM_FF_CobbleGearMason_Flywheel (pivot=(3.98, 0.0, 3.80), spins around X)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t2_materials()
    sp = [
        mp.create_part("MFW_Rim", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.32, 1.14, 0.28, 16, "X"), ms["M_FF_WroughtIron"], col_s, 0.01, bevel_segments=1),
        mp.create_part("MFW_Hub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.28, 0.42, 12, "X"), ms["M_FF_Copper"], col_s, 0.008, bevel_segments=1),
    ]
    for k in range(6):
        ang = k * (math.pi / 3.0)
        sp.append(mp.create_part(f"MFW_Spoke_{k}", mp.bm_beam((0.0, 0.0, 0.0), (0.0, 1.20 * math.cos(ang), 1.20 * math.sin(ang)), 0.10, 0.10), ms["M_FF_WroughtIron"], col_s, 0.0, bevel_segments=1))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CobbleGearMason_Flywheel", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((3.8, -3.2, 2.0)), target=Vector((0.0, 0.0, 0.0)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_CobbleGearMason_Flywheel.blend", fbx_out=fbx_dir / "SM_FF_CobbleGearMason_Flywheel.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_T2_DIR / "QA_SM_FF_CobbleGearMason_Flywheel.png",
    )

    # 3. SM_FF_CobbleGearMason_GearBig (pivot=(-3.96, -1.85, 3.15), spins around X)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t2_materials()
    sp = [
        mp.create_part("MGB_Gear", mp.bm_spur_gear((0.0, 0.0, 0.0), 1.48, 1.22, 0.24, 0.30, n_teeth=14, axis="X"), ms["M_FF_Brass"], col_s, 0.0, bevel_segments=1),
        mp.create_part("MGB_HubCap", mp.bm_cylinder((-0.14, 0.0, 0.0), 0.35, 0.16, 10, "X"), ms["M_FF_WroughtIron"], col_s, 0.006, bevel_segments=1),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CobbleGearMason_GearBig", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((-4.0, -3.2, 2.0)), target=Vector((0.0, 0.0, 0.0)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_CobbleGearMason_GearBig.blend", fbx_out=fbx_dir / "SM_FF_CobbleGearMason_GearBig.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_T2_DIR / "QA_SM_FF_CobbleGearMason_GearBig.png",
    )

    # 4. SM_FF_CobbleGearMason_PressRam (pivot=(0.0, 0.0, 3.35), strokes vertically along Z)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t2_materials()
    sp = [
        mp.create_part("MPR_PlatenDie", mp.bm_box((0.0, 0.0, 0.0), (2.15, 2.15, 0.42)), ms["M_FF_WroughtIron"], col_s, 0.02, bevel_segments=1),
        mp.create_part("MPR_ScrewShaft", mp.bm_cylinder((0.0, 0.0, 2.20), 0.22, 4.40, 12, "Z"), ms["M_FF_MithrilSteel"], col_s, 0.008, bevel_segments=1),
    ]
    for tz in range(8):
        sp.append(mp.create_part(f"MPR_Thread_{tz}", mp.bm_cylinder((0.0, 0.0, 0.50 + tz * 0.28), 0.26, 0.09, 10, "Z"), ms["M_FF_WroughtIron"], col_s, 0.0, bevel_segments=1))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CobbleGearMason_PressRam", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((-5.2, -5.2, 3.8)), target=Vector((0.0, 0.0, 1.8)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_CobbleGearMason_PressRam.blend", fbx_out=fbx_dir / "SM_FF_CobbleGearMason_PressRam.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_T2_DIR / "QA_SM_FF_CobbleGearMason_PressRam.png",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_cobble_gear_mason())
