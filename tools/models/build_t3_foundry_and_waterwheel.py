#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 3 Machines (Foundry & Water Extractor):
  1. SM_FF_BrassFoundry  (replaces FoundryMk1_static on Build_FoundryMk1_C)
  2. SM_FF_WaterWheelPump (replaces SM_WaterPump_01 on Build_WaterPump_C)

Coordinate contracts (VERIFIED via headless UnrealEditor-Cmd Blueprint audit):
  - Build_FoundryMk1_C FGColoredInstanceMeshProxy:
      loc = (0, -40, 0) cm, rot = (0, -180, 0) deg
      Actor (ax, ay, az) cm -> Blender (bx, by, bz) m = (-ax/100, (ay+40)/100, az/100)
      Input0:   (-2.00, -2.60, 1.00)   Input1: (+2.00, -2.60, 1.00)
      Output2:  (+2.00, +2.40, 1.00)   Power:  (+4.20, +3.60, 5.55)
      Indic:    (+3.573, +2.364, 3.411) Ladder: (+3.90, -1.30, 2.85)
      Sockets:  6x foot_01..06 at Exact UE Local locations

  - Build_WaterPump_C FGColoredInstanceMeshProxy:
      Identity transform -> Actor (ax, ay, az) cm -> Blender (+ax/100, -ay/100, +az/100)
      Waterline: Z = 0.00 m (pontoons & wheel blades extend below Z=0)
      PipeOut:   (0.00, +4.60, 2.40) pointing +Y Blender
      Power:     (-5.93, -3.22, 10.47)
      Indic:     (-3.132, -3.339, 12.473)

Strict rules:
  - Reuses ONLY existing shared M_FF_* materials (0 new ShaderMaps).
  - <= 12,000 tris per machine.
  - Exports .blend, .fbx, 256/512px icons, and 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t3_foundry_and_waterwheel.py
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

REF_FOUNDRY_GLB = (
    REPO_ROOT
    / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame"
    / "Buildable" / "Factory" / "FoundryMk1" / "Mesh" / "FoundryMk1_static.glb"
)
REF_WATER_GLB = (
    REPO_ROOT
    / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame"
    / "Buildable" / "Factory" / "WaterPump" / "Mesh" / "SM_WaterPump_01.glb"
)

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "machines"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"

FOUNDRY_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.75, -3.50, 1.00)),
    ("foot_02", (-3.75, +2.50, 1.00)),
    ("foot_03", (+3.75, -3.50, 1.00)),
    ("foot_04", (+3.75, +2.50, 1.00)),
    ("foot_05", (-3.75, -0.50, 1.00)),
    ("foot_06", (+3.75, -0.50, 1.00)),
]

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((16.0, -16.0, 18.0)), 6200.0, 10.0),
    ("Studio_Fill_Light", Vector((-15.0, -11.0, 10.0)), 2600.0, 12.0),
    ("Studio_Rim_Light", Vector((-10.0, 15.0, 14.0)), 3400.0, 9.0),
]


def _add_foundry_hood(
    parts: list[bpy.types.Object],
    tag: str,
    cx: float,
    port_y: float,
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build 1.88m clear-interior conveyor hood extending 14cm past port_y along dir_y."""
    brick = mats["M_FF_CastleBrick"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]

    y_outer = port_y + dir_y * 0.14
    depth = 1.05
    ym = y_outer - dir_y * (depth * 0.5)
    y_throat = y_outer - dir_y * 0.96

    # Continuous solid stone sill + iron conveyor bedplate (Z = 0.00..0.98)
    parts.append(mp.create_part(f"Fdy_Sill_{tag}", mp.bm_box((cx, ym, 0.45), (2.40, depth, 0.90)), stone, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part(f"Fdy_Bed_{tag}", mp.bm_box((cx, ym, 0.94), (1.92, depth + 0.02, 0.08)), iron, col, 0.0))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Fdy_Cheek_{tag}_{sx}", mp.bm_box((cx + sx * 1.08, ym, 1.56), (0.28, depth, 1.24)), iron, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_Trim_{tag}_{sx}", mp.bm_box((cx + sx * 1.12, y_outer - dir_y * 0.12, 1.56), (0.14, 0.22, 1.26)), brass, col, 0.0))
    parts.append(mp.create_part(f"Fdy_Lintel_{tag}", mp.bm_box((cx, ym, 2.24), (2.46, depth + 0.04, 0.22)), brass, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part(f"Fdy_HoodCap_{tag}", mp.bm_box((cx, ym, 2.52), (2.36, depth - 0.06, 0.34)), brick, col, 0.015, bevel_segments=1))
    mp.add_port_void_plane(parts, f"Fdy_Throat_{tag}", (cx, y_throat, 1.55), 1.86, 1.06, "+Y" if dir_y > 0 else "-Y", col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])


def build_brass_foundry() -> None:
    """Brass & Crucible Foundry (SM_FF_BrassFoundry) replacing Build_FoundryMk1_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_FOUNDRY_GLB, ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    leather = mats["M_FF_Leather"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Six corner & mid Dressed-Stone piers seated over exact foot_01..06 sockets
    for sname, (fx, fy, _fz) in FOUNDRY_SOCKETS:
        parts.append(mp.create_part(f"Fdy_Pier_{sname}", mp.bm_frustum(0.0, 2.65, 0.56, 0.56, 0.44, 0.44, cx=fx, cy=fy), stone, export_col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_PierCap_{sname}", mp.bm_box((fx, fy, 2.74), (0.96, 0.96, 0.20)), iron, export_col, 0.0))

    # Main masonry hearth deck (X in [-3.75, +3.75], Y in [-2.60, +2.40], Z = 0..2.75)
    parts.append(mp.create_part("Fdy_BasePlinth", mp.bm_box((0.0, -0.10, 0.65), (7.60, 5.20, 1.30)), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Fdy_HearthMass", mp.bm_box((-0.15, -0.10, 2.05), (7.30, 4.90, 1.60)), brick, export_col, 0.02, bevel_segments=1))
    # Flush East Wall pilaster behind climbable Ladder at (+3.90, -1.30, 2.85), flush with upper deck at Z=3.05!
    parts.append(mp.create_part("Fdy_EastLadderWall", mp.bm_box((3.62, -1.30, 1.50), (0.36, 1.90, 2.95)), stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_EastPlatform", mp.bm_box((2.15, -0.10, 3.00), (3.45, 4.80, 0.36)), basalt, export_col, 0.015, bevel_segments=1))

    # Perimeter Brass/Iron Handrail along east deck (opening cleanly above Ladder bay Y in [-2.0, -0.6] on East edge)
    for rx in (0.65, 2.15, 3.55):
        parts.append(mp.create_part(f"Fdy_RailPostF_{rx}", mp.bm_cylinder((rx, -2.30, 3.65), 0.045, 0.95, 8, "Z"), iron, export_col, 0.0))
        parts.append(mp.create_part(f"Fdy_RailPostR_{rx}", mp.bm_cylinder((rx, +2.10, 3.65), 0.045, 0.95, 8, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_TopRailF", mp.bm_box((2.10, -2.30, 4.10), (3.15, 0.08, 0.08)), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_TopRailR", mp.bm_box((2.10, +2.10, 4.10), (3.15, 0.08, 0.08)), brass, export_col, 0.0))

    # 2. Three Conveyor Port Hoods: Input0 (-2.00, -2.60), Input1 (+2.00, -2.60), Output2 (+2.00, +2.40)
    _add_foundry_hood(parts, "In0", -2.00, -2.60, -1.0, mats, export_col)
    _add_foundry_hood(parts, "In1", +2.00, -2.60, -1.0, mats, export_col)
    _add_foundry_hood(parts, "Out2", +2.00, +2.40, +1.0, mats, export_col)

    # 3. Upper Brass Crucible Cupola & Tall Brick Smokestack (concentrated in Blender X <= 0 for upper clearance!)
    parts.append(mp.create_part("Fdy_CupolaBase", mp.bm_frustum(2.85, 4.45, 2.15, 2.05, 1.75, 1.75, cx=-1.60, cy=-0.10), brick, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Fdy_CupolaDrum", mp.bm_cylinder((-1.60, -0.10, 5.15), 1.52, 1.40, 14, "Z"), brass, export_col, 0.0, sharp_angle_deg=55.0))
    for bz in (4.55, 5.75):
        parts.append(mp.create_part(f"Fdy_CupolaBand_{bz:.2f}", mp.bm_tube_ring((-1.60, -0.10, bz), 1.64, 1.42, 0.22, 14, "Z"), iron, export_col, 0.0))

    # Tall tapered brick-and-iron chimney centered at (-1.60, +0.40) rising to Z=8.65m (relocated smoke VFX target)
    parts.append(mp.create_part("Fdy_ChimneyPlinth", mp.bm_cylinder((-1.60, +0.40, 6.20), 1.15, 0.90, 12, "Z", radius2=0.92), copper, export_col, 0.0))
    parts.append(mp.create_part("Fdy_ChimneyStack", mp.bm_cylinder((-1.60, +0.40, 7.50), 0.82, 2.15, 12, "Z", radius2=0.66), brick, export_col, 0.0))
    for cz, cr in ((6.85, 0.84), (7.65, 0.78), (8.45, 0.74)):
        parts.append(mp.create_part(f"Fdy_ChimneyRing_{cz:.2f}", mp.bm_tube_ring((-1.60, +0.40, cz), cr, cr - 0.14, 0.18, 12, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_ChimneyCrown", mp.bm_tube_ring((-1.60, +0.40, 8.62), 0.84, 0.48, 0.22, 12, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_ChimneyGlow", mp.bm_cylinder((-1.60, +0.40, 8.48), 0.46, 0.10, 10, "Z"), ember, export_col, 0.0))

    # Twin glowing crucible sight-slits & molten slag spout trough on front/side of Cupola
    for sy in (-1.45, +1.25):
        parts.append(mp.create_part(f"Fdy_SlitFrame_{sy:.2f}", mp.bm_box((-1.60, sy, 3.65), (1.35, 0.42, 0.72)), iron, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_SlitEmber_{sy:.2f}", mp.bm_box((-1.60, sy + (0.04 if sy > 0 else -0.04), 3.65), (1.02, 0.36, 0.44)), ember, export_col, 0.0))

    # Molten alloy transfer pipe arcing from Cupola (+X) over toward Output2 trough
    parts.append(mp.create_part("Fdy_PourTrough", mp.bm_beam((-0.15, 0.45, 3.35), (1.95, 1.55, 2.25), 0.56, 0.36), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PourGlow", mp.bm_beam((-0.10, 0.45, 3.45), (1.85, 1.55, 2.38), 0.26, 0.12), ember, export_col, 0.0))

    # 4. Twin Oak-and-Leather Bellows mounted cleanly along West Flank (-X) + Brass Tuyere Pipes
    for idx, by in enumerate((-1.10, +0.85)):
        parts.append(mp.create_part(f"Fdy_BellowBase_{idx}", mp.bm_box((-3.30, by, 3.05), (1.25, 1.32, 0.22)), oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_BellowSack_{idx}", mp.bm_box((-3.38, by, 3.55), (1.08, 1.14, 0.85), rot_deg=(0.0, 12.0, 0.0)), leather, export_col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_BellowLid_{idx}", mp.bm_box((-3.30, by, 4.05), (1.28, 1.32, 0.20), rot_deg=(0.0, 22.0, 0.0)), oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_Tuyere_{idx}", mp.bm_cylinder((-2.50, by, 3.45), 0.20, 1.15, 10, "X"), brass, export_col, 0.0))

    # 5. ProductionIndicator Pedestal Bracket at Actor (-357.3, 196.4, 341.1) -> Blender (+3.573, +2.364, 3.411)
    ix, iy, iz = 3.573, 2.364, 3.411
    parts.append(mp.create_part("Fdy_IndicArm", mp.bm_beam((2.85, 2.10, 2.95), (ix, iy, iz - 0.16), 0.20, 0.20), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_IndicCup", mp.bm_cylinder((ix, iy, iz - 0.18), 0.24, 0.20, 10, "Z"), brass, export_col, 0.0))

    # 6. Power Mast anchored on rear-right pier to Actor (-420, 320, 555) -> Blender (+4.20, +3.60, 5.55)
    px, py, pz = 4.20, 3.60, 5.55
    parts.append(mp.create_part("Fdy_PowBase", mp.bm_frustum(0.0, 1.65, 0.56, 0.56, 0.42, 0.42, cx=px, cy=py), stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PowTie", mp.bm_beam((3.45, 2.40, 2.55), (px, py, 2.55), 0.24, 0.24), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowMast", mp.bm_box((px, py, 3.45), (0.30, 0.30, 4.10)), oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PowCap", mp.bm_cylinder((px, py, pz - 0.12), 0.22, 0.24, 10, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowTip", mp.bm_cylinder((px, py, pz + 0.04), 0.12, 0.22, 10, "Z"), copper, export_col, 0.0))

    ucx_boxes = [
        ("UCX_SM_FF_BrassFoundry_01", (0.0, -0.10, 1.45), (7.80, 5.40, 2.90)),
        ("UCX_SM_FF_BrassFoundry_02", (-1.60, 0.00, 5.80), (3.80, 3.80, 5.80)),
        ("UCX_SM_FF_BrassFoundry_03", (+4.20, +3.60, 2.75), (0.90, 0.90, 5.50)),
        ("UCX_SM_FF_BrassFoundry_HoodIn0", (-2.00, -2.215, 1.35), (2.20, 1.09, 2.70)),
        ("UCX_SM_FF_BrassFoundry_HoodIn1", (+2.00, -2.215, 1.35), (2.20, 1.09, 2.70)),
        ("UCX_SM_FF_BrassFoundry_HoodOut2", (+2.00, +2.015, 1.35), (2.20, 1.09, 2.70)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BrassFoundry",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-10.8, -13.6, 9.6)),
        target=Vector((0.0, -0.1, 3.6)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BrassFoundry.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BrassFoundry.fbx",
        icon_256=ICON_DIR / "T_Icon_BrassFoundry_256.png",
        icon_512=ICON_DIR / "T_Icon_BrassFoundry_512.png",
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=FOUNDRY_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_BrassFoundry.png",
    )


def build_water_wheel_pump() -> None:
    """Water Wheel / Archimedean Pump (SM_FF_WaterWheelPump) replacing Build_WaterPump_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_WATER_GLB, ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Twin Catamaran Timber-and-Stone Pontoons submerged cleanly across Waterline Z=0.0
    for sx in (-1.0, 1.0):
        px = sx * 5.25
        parts.append(mp.create_part(f"Wtr_Keel_{sx}", mp.bm_frustum(-3.60, -0.40, 1.35, 5.20, 1.65, 5.80, cx=px, cy=-2.40), basalt, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"Wtr_Hull_{sx}", mp.bm_box((px, -2.40, 0.45), (3.10, 11.80, 1.75)), oak, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"Wtr_Deck_{sx}", mp.bm_box((px, -2.40, 1.42), (3.30, 12.10, 0.24)), planks, export_col, 0.015, bevel_segments=1))
        for ry in (-7.2, -4.0, -0.8, 2.4):
            parts.append(mp.create_part(f"Wtr_Strap_{sx}_{ry:.1f}", mp.bm_box((px, ry, 0.55), (3.24, 0.34, 1.68)), iron, export_col, 0.0))

    # Rear Heavy Cross-Beams + Unified Wide Front Timber Bridge (no black gap!)
    for cy_beam in (-7.8, -5.6):
        parts.append(mp.create_part(f"Wtr_CrossBeam_{cy_beam:.1f}", mp.bm_box((0.0, cy_beam, 1.35), (12.80, 0.72, 0.58)), oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Wtr_ForwardBridgeBeam", mp.bm_box((0.0, +3.35, 1.35), (12.80, 2.35, 0.58)), oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Wtr_ForwardBridgeDeck", mp.bm_box((0.0, +3.35, 1.62), (11.20, 2.25, 0.22)), planks, export_col, 0.01, bevel_segments=1))

    # 2. Twin Dressed-Stone Axle Piers flanking central Paddlewheel (X = +-2.85, Y = -1.20)
    for sx in (-1.0, 1.0):
        ax_x = sx * 2.85
        parts.append(mp.create_part(f"Wtr_AxlePier_{sx}", mp.bm_frustum(1.20, 4.10, 1.05, 1.45, 0.78, 1.05, cx=ax_x, cy=-1.20), stone, export_col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"Wtr_BearingBlock_{sx}", mp.bm_box((ax_x, -1.20, 3.05), (0.85, 0.96, 0.76)), iron, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Wtr_BearingBrass_{sx}", mp.bm_cylinder((ax_x, -1.20, 2.95), 0.54, 0.94, 12, "X"), brass, export_col, 0.0))

    # 3. Monumental Wooden-and-Brass Undershot Paddlewheel (center (0, -1.20, 2.95), R=4.25m, dips to Z=-1.30m)
    w_cy, w_cz = -1.20, 2.95
    parts.append(mp.create_part("Wtr_MainAxle", mp.bm_cylinder((0.0, w_cy, w_cz), 0.34, 6.40, 12, "X"), iron, export_col, 0.0))
    for rx in (-1.75, 1.75):
        parts.append(mp.create_part(f"Wtr_WheelRim_{rx:.2f}", mp.bm_tube_ring((rx, w_cy, w_cz), 3.45, 3.05, 0.28, 16, "X"), oak, export_col, 0.0, sharp_angle_deg=55.0))
        parts.append(mp.create_part(f"Wtr_WheelTire_{rx:.2f}", mp.bm_tube_ring((rx, w_cy, w_cz), 3.50, 3.40, 0.30, 16, "X"), brass, export_col, 0.0, sharp_angle_deg=55.0))
        for sp_k in range(4):
            ang = math.radians(sp_k * 45.0)
            dy = 3.25 * math.cos(ang)
            dz = 3.25 * math.sin(ang)
            parts.append(mp.create_part(
                f"Wtr_Spoke_{rx:.2f}_{sp_k}",
                mp.bm_beam((rx, w_cy - dy, w_cz - dz), (rx, w_cy + dy, w_cz + dz), 0.22, 0.22),
                oak, export_col, 0.0,
            ))

    # 12 Broad Oak & Brass-Shod Paddles (clean poly budget: bevel_width=0.0!)
    for pk in range(12):
        ang = math.radians(pk * 30.0)
        py = w_cy + 3.65 * math.cos(ang)
        pz = w_cz + 3.65 * math.sin(ang)
        rot_x = math.degrees(ang)
        parts.append(mp.create_part(f"Wtr_Paddle_{pk}", mp.bm_box((0.0, py, pz), (3.85, 0.14, 1.08), rot_deg=(rot_x, 0.0, 0.0)), oak, export_col, 0.0))
        py_tip = w_cy + 4.18 * math.cos(ang)
        pz_tip = w_cz + 4.18 * math.sin(ang)
        parts.append(mp.create_part(f"Wtr_PaddleTip_{pk}", mp.bm_box((0.0, py_tip, pz_tip), (3.90, 0.16, 0.18), rot_deg=(rot_x, 0.0, 0.0)), brass, export_col, 0.0))

    # 4. Rear Stone Pump House + Properly Pitched Copper Gable Roof + Brick Attic Gables + Surge Tank
    parts.append(mp.create_part("Wtr_PumpHouseLower", mp.bm_box((0.0, -6.40, 3.00), (7.60, 3.60, 3.20)), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PumpHouseUpper", mp.bm_box((0.0, -6.40, 5.40), (7.10, 3.25, 1.80)), brick, export_col, 0.015, bevel_segments=1))
    # Properly oriented gable roof panels curving DOWNward toward +/-Y eaves!
    for sy in (-1.0, 1.0):
        roof_bm = bmesh.new()
        nx_n, ny_n, nz_n = 0.0, sy * 0.62, 0.78
        inv_l = 1.0 / math.sqrt(ny_n * ny_n + nz_n * nz_n)
        oy, oz = 0.18 * ny_n * inv_l, 0.18 * nz_n * inv_l
        p_b = [(-3.88, -6.40 + sy * 1.95, 6.22), (+3.88, -6.40 + sy * 1.95, 6.22), (+3.88, -6.40, 7.82), (-3.88, -6.40, 7.82)]
        bv = [roof_bm.verts.new(p) for p in p_b]
        tv = [roof_bm.verts.new((p[0], p[1] + oy, p[2] + oz)) for p in p_b]
        roof_bm.faces.new(list(reversed(bv)))
        roof_bm.faces.new(tv)
        for i in range(4):
            jn = (i + 1) % 4
            roof_bm.faces.new((bv[i], bv[jn], tv[jn], tv[i]))
        parts.append(mp.create_part(f"Wtr_RoofSlope_{sy}", roof_bm, copper, export_col, 0.0))
    # Solid brick triangular gable end cheeks + oak ridge beam
    for gx in (-3.50, +3.50):
        gb = bmesh.new()
        v0 = gb.verts.new((gx - 0.18, -8.02, 6.22))
        v1 = gb.verts.new((gx - 0.18, -4.78, 6.22))
        v2 = gb.verts.new((gx - 0.18, -6.40, 7.80))
        b_v = [gb.verts.new((gx + 0.18, v.co.y, v.co.z)) for v in (v0, v1, v2)]
        gb.faces.new((v0, v1, v2))
        gb.faces.new((b_v[2], b_v[1], b_v[0]))
        for i in range(3):
            jn = (i + 1) % 3
            fv = [v0, v1, v2]
            gb.faces.new((fv[i], fv[jn], b_v[jn], b_v[i]))
        parts.append(mp.create_part(f"Wtr_GableCheek_{gx:.1f}", gb, brick, export_col, 0.0))
    parts.append(mp.create_part("Wtr_RoofRidge", mp.bm_box((0.0, -6.40, 7.98), (7.86, 0.34, 0.24)), oak, export_col, 0.01, bevel_segments=1))

    # Brass Drive Gear & Copper Surge Dome cleanly below roof
    parts.append(mp.create_part("Wtr_DriveGear", mp.bm_spur_gear((-2.15, w_cy, w_cz), 1.45, 1.24, 0.42, 0.34, 12, "X"), brass, export_col, 0.0))
    parts.append(mp.create_part("Wtr_SurgeDome", mp.bm_cylinder((2.40, -4.00, 3.20), 1.05, 3.20, 12, "Z"), copper, export_col, 0.0))
    parts.append(mp.create_part("Wtr_SurgeCap", mp.bm_cylinder((2.40, -4.00, 5.05), 1.05, 0.65, 12, "Z", radius2=0.35), brass, export_col, 0.0))

    # 5. Archimedean Copper/Brass Delivery Pipe & Output Flange at EXACT Blender (0.00, +4.60, 2.40)
    parts.append(mp.create_part("Wtr_ScrewBarrel", mp.bm_beam((2.40, -4.00, 2.65), (0.0, 3.65, 2.40), 0.96, 0.96), copper, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Wtr_OutHeader", mp.bm_cylinder((0.0, +3.94, 2.40), 0.64, 1.08, 14, "Y"), copper, export_col, 0.0))
    parts.append(mp.create_part("Wtr_OutSupport", mp.bm_box((0.0, +3.75, 1.55), (1.35, 0.95, 1.65)), stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Wtr_OutFlange", mp.bm_tube_ring((0.0, +4.56, 2.40), 0.86, 0.56, 0.24, 14, "Y"), brass, export_col, 0.0, sharp_angle_deg=55.0))
    mp.add_pipe_port_void_disc(parts, "Wtr_OutVoid", (0.0, +4.53, 2.40), radius=0.59, normal_axis="+Y", col=export_col, thickness=0.04, segments=16, mat_void=mats["M_FF_PortVoid"])

    # 6. Rear-Left Watch Turret under ProductionIndicator (-3.132, -3.339, 12.473) & Grounded Power Mast to (-5.93, -3.22, 10.47)
    ix, iy, iz = -3.132, -3.339, 12.473
    parts.append(mp.create_part("Wtr_TurretShaft", mp.bm_frustum(1.40, 11.40, 1.45, 1.45, 1.05, 1.05, cx=ix, cy=iy), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_TurretCrown", mp.bm_cylinder((ix, iy, 11.75), 1.22, 0.75, 12, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Wtr_IndicPlinth", mp.bm_cylinder((ix, iy, iz - 0.25), 0.38, 0.52, 10, "Z"), iron, export_col, 0.0))
    mp.add_mullioned_window(parts, "Wtr_TurretWin", (ix, iy + 1.22, 8.20), 0.62, 1.15, 0.22, "+Y", oak, iron, ember, export_col)

    px, py, pz = -5.93, -3.22, 10.47
    # Full continuous oak mast grounded cleanly from deck Z=1.40 up to PowerConnection Cap at Z=10.38m!
    parts.append(mp.create_part("Wtr_PowDeckMast", mp.bm_box((px, py, 5.90), (0.42, 0.42, 9.00)), oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PowBraceA", mp.bm_beam((ix - 0.8, iy, 8.20), (px, py, 9.65), 0.28, 0.28), oak, export_col, 0.0))
    parts.append(mp.create_part("Wtr_PowBraceB", mp.bm_beam((-5.93, -3.22, 1.45), (-5.93, -1.55, 4.65), 0.24, 0.24), iron, export_col, 0.0))
    parts.append(mp.create_part("Wtr_PowCup", mp.bm_cylinder((px, py, pz - 0.14), 0.34, 0.30, 12, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Wtr_PowCoil", mp.bm_cylinder((px, py, pz + 0.02), 0.18, 0.26, 12, "Z"), copper, export_col, 0.0))

    ucx_boxes = [
        ("UCX_SM_FF_WaterWheelPump_01", (-5.25, -2.40, 0.50), (3.20, 12.00, 4.20)),
        ("UCX_SM_FF_WaterWheelPump_02", (+5.25, -2.40, 0.50), (3.20, 12.00, 4.20)),
        ("UCX_SM_FF_WaterWheelPump_03", (0.00, -6.40, 4.60), (7.80, 4.00, 6.60)),
        ("UCX_SM_FF_WaterWheelPump_04", (0.00, +1.50, 2.50), (5.00, 6.20, 3.80)),
        ("UCX_SM_FF_WaterWheelPump_Turret", (-3.132, -3.339, 6.90), (2.50, 2.50, 11.00)),
        ("UCX_SM_FF_WaterWheelPump_PowMast", (-5.93, -3.22, 5.95), (0.65, 0.65, 9.10)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WaterWheelPump",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-17.5, +19.5, 13.8)),
        target=Vector((-0.4, -1.5, 4.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WaterWheelPump.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WaterWheelPump.fbx",
        icon_256=ICON_DIR / "T_Icon_WaterWheelPump_256.png",
        icon_512=ICON_DIR / "T_Icon_WaterWheelPump_512.png",
        cam_lens=40.0,
        texels_per_meter=0.34,
        qa_out=QA_DIR / "QA_SM_FF_WaterWheelPump.png",
    )


def main() -> int:
    build_brass_foundry()
    build_water_wheel_pump()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
