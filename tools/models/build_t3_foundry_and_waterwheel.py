#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 3 Machines (Foundry & Water Extractor):
  1. SM_FF_BrassFoundry  (replaces FoundryMk1_static on Build_FoundryMk1_C)
  2. SM_FF_WaterWheelPump (replaces SM_WaterPump_01 on Build_WaterPump_C)

Coordinate contracts (VERIFIED via headless UnrealEditor-Cmd SubobjectDataSubsystem + GLB audit):
  - Build_FoundryMk1_C FGColoredInstanceMeshProxy:
      loc = (0, -40, 0) cm, rot = (0, -180, 0) deg
      RootComponent Actor (ax, ay, az) cm -> Blender (bx, by, bz) m = (-ax/100, (ay+40)/100, az/100)
      MeshLocal (mx, my, mz) cm -> Blender (bx, by, bz) m = (+mx/100, -my/100, +mz/100)
      Input0 (Root):   (-2.00, -2.60, 1.00)   Input1 (Root): (+2.00, -2.60, 1.00)
      Output2 (Root):  (+2.00, +2.40, 1.00)   Indic (Root):  (+3.573, +2.364, 3.411)
      Ladder (Root):   (+3.90, -1.30, 2.85)
      Power (Proxy):   (-4.20, -3.20, 5.55)
      Chimney Crown:   (-1.74, +0.51, 8.75)   Sockets: 6x foot_01..06 at MeshLocal locations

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
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

WATERWHEEL_MOUNT = (+3.45, -1.40, 2.50)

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
    is_output: bool = False,
) -> None:
    """Build 1.88m clear-interior conveyor hood extending 14cm past port_y along dir_y (Input=Iron, Output=Brass)."""
    brick = mats["M_FF_CastleBrick"]
    stone = mats["M_FF_DressedStone"]
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]

    y_outer = port_y + dir_y * 0.14
    depth = 1.04
    ym = y_outer - dir_y * (depth * 0.5)
    y_throat = y_outer - dir_y * 0.30

    # Continuous solid stone sill + metal conveyor bedplate (Z = 0.00..0.98)
    parts.append(mp.create_part(f"Fdy_Sill_{tag}", mp.bm_box((cx, ym, 0.45), (2.44, depth, 0.90)), stone, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part(f"Fdy_Bed_{tag}", mp.bm_box((cx, ym, 0.94), (1.88, depth + 0.04, 0.08)), frame_mat, col, 0.0))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Fdy_Cheek_{tag}_{sx:+.0f}", mp.bm_box((cx + sx * 1.06, ym, 1.56), (0.24, depth, 1.24)), frame_mat, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_Trim_{tag}_{sx:+.0f}", mp.bm_box((cx + sx * 1.13, y_outer - dir_y * 0.13, 1.56), (0.14, 0.20, 1.18)), frame_mat, col, 0.0))
    parts.append(mp.create_part(f"Fdy_Lintel_{tag}", mp.bm_box((cx, ym, 2.26), (2.52, depth + 0.06, 0.22)), frame_mat, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part(f"Fdy_HoodCap_{tag}", mp.bm_box((cx, ym, 2.53), (2.34, depth - 0.06, 0.34)), brick, col, 0.015, bevel_segments=1))
    mp.add_port_void_plane(parts, f"Fdy_Throat_{tag}", (cx, y_throat, 1.55), 1.86, 1.06, "+Y" if dir_y > 0 else "-Y", col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])


def build_brass_foundry(skip_icons: bool = False) -> None:
    """Brass & Crucible Foundry (SM_FF_BrassFoundry) replacing Build_FoundryMk1_C (AAA pass + fixed (-4.20,-3.20,5.55) mast)."""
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

    # 1. Six United Dressed-Stone Corner/Mid Buttress Piers over foot_01..06 (clearing all hoods cleanly!)
    for sname, (fx, fy, _fz) in FOUNDRY_SOCKETS:
        parts.append(mp.create_part(f"Fdy_FootBoot_{sname}", mp.bm_frustum(0.0, 0.88, 0.48, 0.56, 0.44, 0.50, cx=fx, cy=fy), basalt, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_Pier_{sname}", mp.bm_frustum(0.84, 2.68, 0.43, 0.48, 0.38, 0.42, cx=fx, cy=fy), stone, export_col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_PierBand_{sname}", mp.bm_box((fx, fy, 1.72), (0.88, 0.96, 0.16)), iron, export_col, 0.0))
        parts.append(mp.create_part(f"Fdy_PierCap_{sname}", mp.bm_box((fx, fy, 2.76), (0.86, 0.94, 0.20)), iron, export_col, 0.008, bevel_segments=1))

    # Flanking Masonry Wing Walls uniting all 6 piers continuously into the central furnace hall
    parts.append(mp.create_part("Fdy_WestWingBase", mp.bm_box((-3.58, -0.50, 0.62), (0.68, 6.00, 1.24)), stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_WestWingWall", mp.bm_box((-3.58, -0.50, 1.94), (0.58, 5.90, 1.42)), brick, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_WestParapet", mp.bm_box((-3.58, -0.50, 2.70), (0.74, 6.08, 0.18)), stone, export_col, 0.012, bevel_segments=1))

    parts.append(mp.create_part("Fdy_EastWingBase", mp.bm_box((+3.56, -0.50, 0.62), (0.64, 6.00, 1.24)), stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_EastWingWall", mp.bm_box((+3.52, -0.50, 2.02), (0.52, 5.90, 1.58)), brick, export_col, 0.015, bevel_segments=1))
    # Flush East Stone Ladder Pilaster behind climbable Ladder at (+3.90, -1.30, 2.85)
    parts.append(mp.create_part("Fdy_EastLadderPilaster", mp.bm_box((+3.64, -1.30, 1.48), (0.34, 1.74, 2.96)), stone, export_col, 0.015, bevel_segments=1))

    # Central Stepped Furnace Hall, Buckstay Pilasters, Hearth Bays & Unified Upper Mezzanine Deck
    parts.append(mp.create_part("Fdy_BasePlinth", mp.bm_box((0.0, -0.05, 0.64), (6.72, 4.46, 1.28)), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Fdy_HearthMass", mp.bm_box((0.0, -0.05, 2.06), (6.44, 4.42, 1.60)), brick, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Fdy_HallBelt", mp.bm_box((0.0, -0.05, 2.78), (6.64, 4.62, 0.12)), iron, export_col, 0.0))
    for bx in (-3.14, -0.55, +0.55, +3.14):
        parts.append(mp.create_part(f"Fdy_BuckstayF_{bx:+.2f}", mp.bm_box((bx, -2.28, 2.02), (0.20, 0.18, 1.56)), iron, export_col, 0.0))
    for bx in (-3.14, -0.45, +0.62, +3.14):
        parts.append(mp.create_part(f"Fdy_BuckstayR_{bx:+.2f}", mp.bm_box((bx, +2.18, 2.02), (0.20, 0.18, 1.56)), iron, export_col, 0.0))

    # Blazing Front Hearth Inspection Grate (X=0.00 between Input0 & Input1) + Rear West Hearth Grate (X=-1.75)
    for htag, hcx, hcy, hsgn in (("Front", 0.00, -2.26, -1.0), ("Rear", -1.75, +2.16, +1.0)):
        parts.append(mp.create_part(f"Fdy_HearthSill_{htag}", mp.bm_box((hcx, hcy + hsgn * 0.10, 1.38), (1.08, 0.30, 0.20)), basalt, export_col, 0.0))
        parts.append(mp.create_part(f"Fdy_HearthFrame_{htag}", mp.bm_box((hcx, hcy + hsgn * 0.08, 1.94), (0.98, 0.22, 0.96)), iron, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_HearthEmber_{htag}", mp.bm_box((hcx, hcy + hsgn * 0.18, 1.94), (0.72, 0.10, 0.68)), ember, export_col, 0.0))
        for gx in (-0.20, 0.0, +0.20):
            parts.append(mp.create_part(f"Fdy_HearthBar_{htag}_{gx:+.2f}", mp.bm_box((hcx + gx, hcy + hsgn * 0.26, 1.94), (0.07, 0.08, 0.74)), iron, export_col, 0.0))

    # Unified Full-Span Upper Mezzanine Deck (X in [-3.36, +3.82]) & Gated Safety Railings (open >=4.08m East catwalk gate!)
    parts.append(mp.create_part("Fdy_UpperDeck", mp.bm_box((+0.23, -0.05, 2.98), (7.18, 4.66, 0.28)), basalt, export_col, 0.015, bevel_segments=1))
    fdy_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    mp.add_catwalk_railing(parts, "Fdy_RailFront", [(+0.35, -2.26, 3.12), (+3.65, -2.26, 3.12)], iron, export_col, height=0.88, closed=False, ucx_out=fdy_ucx_bmeshes, ucx_mesh_name="SM_FF_BrassFoundry")
    mp.add_catwalk_railing(parts, "Fdy_RailRearEast", [(+0.35, +2.16, 3.12), (+3.65, +2.16, 3.12)], iron, export_col, height=0.88, closed=False, ucx_out=fdy_ucx_bmeshes, ucx_mesh_name="SM_FF_BrassFoundry")

    # 2. Three Conveyor Port Hoods: Input0 (-2.00, -2.60), Input1 (+2.00, -2.60), Output2 (+2.00, +2.40)
    _add_foundry_hood(parts, "In0", -2.00, -2.60, -1.0, mats, export_col, is_output=False)
    _add_foundry_hood(parts, "In1", +2.00, -2.60, -1.0, mats, export_col, is_output=False)
    _add_foundry_hood(parts, "Out2", +2.00, +2.40, +1.0, mats, export_col, is_output=True)

    # 3. Hero Brass Smelting Cupola, Bustle-Pipe Blast Ring & Tall Brick Smokestack at (-1.74, +0.51, 8.75)
    ccx, ccy = -1.74, +0.10
    parts.append(mp.create_part("Fdy_CupolaPlinth", mp.bm_cylinder((ccx, ccy, 3.10), 2.06, 0.54, 8, "Z"), basalt, export_col, 0.0))
    parts.append(mp.create_part("Fdy_CupolaBase", mp.bm_frustum(3.32, 4.62, 1.90, 1.90, 1.58, 1.58, cx=ccx, cy=ccy), brick, export_col, 0.018, bevel_segments=1))
    # 4 heavy vertical iron buttress ribs bracing the cupola masonry plinth
    for k_rib in range(4):
        ang = math.radians(45.0 + k_rib * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(mp.create_part(f"Fdy_CupolaRib_{k_rib}", mp.bm_beam((ccx + 1.88 * ca, ccy + 1.88 * sa, 3.25), (ccx + 1.56 * ca, ccy + 1.56 * sa, 4.65), 0.24, 0.24), iron, export_col, 0.0))

    parts.append(mp.create_part("Fdy_CupolaDrum", mp.bm_cylinder((ccx, ccy, 5.32), 1.52, 1.48, 20, "Z"), brass, export_col, 0.0, sharp_angle_deg=45.0))
    for bz in (4.66, 5.32, 5.98):
        parts.append(mp.create_part(f"Fdy_CupolaBand_{bz:.2f}", mp.bm_tube_ring((ccx, ccy, bz), 1.64, 1.46, 0.18, 20, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_CupolaCap", mp.bm_cylinder((ccx, ccy, 6.26), 1.64, 0.44, 20, "Z", radius2=1.30), copper, export_col, 0.0, sharp_angle_deg=45.0))

    # Copper Air-Blast Bustle Manifold & 4 Tuyere Nozzles entering Cupola Hearth
    bustle_pts = [
        (ccx + 0.90, ccy - 1.55, 4.90),
        (ccx - 1.55, ccy - 1.50, 4.90),
        (ccx - 1.92, ccy, 4.90),
        (ccx - 1.55, ccy + 1.50, 4.90),
        (ccx + 0.90, ccy + 1.55, 4.90),
    ]
    parts.append(mp.create_part("Fdy_BustlePipe", mp.bm_curved_pipe(bustle_pts, 0.16, segs=12, collar_indices=[1, 2, 3]), copper, export_col, 0.0, sharp_angle_deg=45.0))
    for ttag, p0, p1 in (
        ("FW", (ccx - 1.52, ccy - 1.46, 4.86), (ccx - 1.15, ccy - 1.12, 4.35)),
        ("RW", (ccx - 1.52, ccy + 1.46, 4.86), (ccx - 1.15, ccy + 1.12, 4.35)),
        ("FE", (ccx + 0.78, ccy - 1.52, 4.86), (ccx + 0.56, ccy - 1.15, 4.35)),
        ("RE", (ccx + 0.78, ccy + 1.52, 4.86), (ccx + 0.56, ccy + 1.15, 4.35)),
    ):
        parts.append(mp.create_part(f"Fdy_TuyereNoz_{ttag}", mp.bm_beam(p0, p1, 0.18, 0.18), brass, export_col, 0.0))

    # Front & Rear Crucible Firebox Peep Slits (proud >= 6cm, zero Z-fighting!)
    for sy_d in (-1.0, +1.0):
        fy_s = ccy + sy_d * 1.66
        parts.append(mp.create_part(f"Fdy_SlitFrame_{sy_d:+.0f}", mp.bm_box((ccx, fy_s, 3.92), (1.26, 0.28, 0.76)), iron, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_SlitEmber_{sy_d:+.0f}", mp.bm_box((ccx, fy_s + sy_d * 0.12, 3.92), (0.96, 0.14, 0.46)), ember, export_col, 0.0))
        for gx in (-0.24, +0.24):
            parts.append(mp.create_part(f"Fdy_SlitBar_{sy_d:+.0f}_{gx:+.2f}", mp.bm_box((ccx + gx, fy_s + sy_d * 0.21, 3.92), (0.08, 0.08, 0.54)), brass, export_col, 0.0))

    # Tall tapered brick-and-iron Chimney Stack centered at EXACT (-1.74, +0.51) -> crown Z = 8.75m
    scx, scy = -1.74, +0.51
    parts.append(mp.create_part("Fdy_ChimneyPlinth", mp.bm_cylinder((scx, scy, 6.62), 1.16, 0.88, 14, "Z", radius2=0.90), copper, export_col, 0.0, sharp_angle_deg=45.0))
    parts.append(mp.create_part("Fdy_ChimneyStack", mp.bm_cylinder((scx, scy, 7.82), 0.84, 1.82, 14, "Z", radius2=0.66), brick, export_col, 0.0, sharp_angle_deg=45.0))
    for cz, cr in ((7.12, 0.88), (7.78, 0.82), (8.42, 0.76)):
        parts.append(mp.create_part(f"Fdy_ChimneyRing_{cz:.2f}", mp.bm_tube_ring((scx, scy, cz), cr, cr - 0.14, 0.18, 14, "Z"), iron, export_col, 0.0))
    for r_ang in (45.0, 135.0, 225.0, 315.0):
        ra = math.radians(r_ang)
        ca, sa = math.cos(ra), math.sin(ra)
        parts.append(mp.create_part(f"Fdy_StackRod_{r_ang:.0f}", mp.bm_beam((scx + 0.86 * ca, scy + 0.86 * sa, 6.45), (scx + 0.72 * ca, scy + 0.72 * sa, 8.62), 0.07, 0.07), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_ChimneyCrown", mp.bm_tube_ring((scx, scy, 8.70), 0.90, 0.48, 0.22, 14, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_ChimneyGlow", mp.bm_cylinder((scx, scy, 8.58), 0.44, 0.08, 12, "Z"), ember, export_col, 0.0))

    # 4. Twin Grounded Oak-and-Leather Great Bellows Bases & Tuyeres (moving upper lids/folds split to SM_FF_BrassFoundry_Bellows!)
    for idx, by in enumerate((-1.25, +0.95)):
        for ty_leg in (-0.42, +0.42):
            parts.append(mp.create_part(f"Fdy_BellowLeg_{idx}_{ty_leg:+.2f}", mp.bm_box((-3.38, by + ty_leg, 2.94), (0.96, 0.16, 0.42)), oak, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_BellowBase_{idx}", mp.bm_box((-3.32, by, 3.16), (1.18, 1.28, 0.16)), oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_BellowFold0_{idx}", mp.bm_box((-3.32, by, 3.36), (1.06, 1.12, 0.22), rot_deg=(0.0, 4.0, 0.0)), leather, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"Fdy_BellowHinge_{idx}", mp.bm_cylinder((-2.72, by, 3.75), 0.12, 1.18, 10, "Y"), iron, export_col, 0.0))
        parts.append(mp.create_part(f"Fdy_TuyereMain_{idx}", mp.bm_beam((-2.76, by, 3.35), (-2.95, by, 4.75), 0.18, 0.18), brass, export_col, 0.0))

    # 5. East Casting Launder, Tilting Brass Crucible Ladle & Jib Hoist Gantry above Output2 (+2.00, +1.55)
    parts.append(mp.create_part("Fdy_PourTrough", mp.bm_beam((-0.25, +0.35, 3.72), (+1.85, +1.35, 3.16), 0.56, 0.34), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PourGlow", mp.bm_beam((-0.20, +0.35, 3.84), (+1.78, +1.35, 3.29), 0.24, 0.14), ember, export_col, 0.0))
    for sx_t in (-0.28, +0.28):
        parts.append(mp.create_part(f"Fdy_PourRail_{sx_t:+.2f}", mp.bm_beam((-0.25 + sx_t, +0.35 + sx_t * 0.4, 3.84), (+1.85 + sx_t, +1.35 + sx_t * 0.4, 3.28), 0.08, 0.16), brass, export_col, 0.0))

    # Ingot Casting Hopper Table + Tilting Brass Crucible Ladle & Hoist Arch
    lx, ly = +1.95, +1.45
    parts.append(mp.create_part("Fdy_MoldTable", mp.bm_cylinder((lx, ly, 3.22), 0.66, 0.54, 14, "Z", radius2=0.48), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_MoldCollar", mp.bm_tube_ring((lx, ly, 3.48), 0.68, 0.48, 0.14, 14, "Z"), brass, export_col, 0.0))
    for gx_h in (lx - 0.72, lx + 0.72):
        parts.append(mp.create_part(f"Fdy_HoistPost_{gx_h:+.2f}", mp.bm_box((gx_h, ly, 4.02), (0.18, 0.18, 1.85)), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_HoistBeam", mp.bm_box((lx, ly, 4.92), (1.76, 0.24, 0.22)), iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Fdy_HoistChain", mp.bm_cylinder((lx, ly, 4.46), 0.06, 0.76, 8, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_LadlePot", mp.bm_cylinder((lx, ly, 3.92), 0.46, 0.58, 14, "Z", radius2=0.38), brass, export_col, 0.0, sharp_angle_deg=45.0))
    parts.append(mp.create_part("Fdy_LadleBelt", mp.bm_tube_ring((lx, ly, 3.96), 0.50, 0.42, 0.12, 14, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_LadleGlow", mp.bm_cylinder((lx, ly, 4.18), 0.34, 0.08, 12, "Z"), ember, export_col, 0.0))
    mp.add_handwheel_valve(parts, "Fdy_HoistWheel", (lx + 0.88, ly, 4.02), "+X", 0.32, brass, iron, export_col)

    # Front Mezzanine Furnace Pressure Gauge & Valve Control (seated cleanly on deck pedestals!)
    parts.append(mp.create_part("Fdy_GaugePedestal", mp.bm_cylinder((+1.35, -1.75, 3.45), 0.12, 0.68, 10, "Z"), iron, export_col, 0.0))
    mp.add_pressure_gauge(parts, "Fdy_TempGauge", (+1.35, -1.82, 3.88), "-Y", 0.36, brass, ember, iron, export_col)
    parts.append(mp.create_part("Fdy_BlastValvePedestal", mp.bm_cylinder((+2.20, -1.52, 3.24), 0.12, 0.62, 10, "Z"), iron, export_col, 0.0))
    mp.add_handwheel_valve(parts, "Fdy_BlastValve", (+2.20, -1.75, 3.50), "-Y", 0.30, brass, iron, export_col)

    # 6. ProductionIndicator Pedestal Bracket at EXACT RootComponent ActorInv (+3.573, +2.364, 3.411)
    ix, iy, iz = 3.573, 2.364, 3.411
    parts.append(mp.create_part("Fdy_IndicPedestal", mp.bm_cylinder((ix, iy, 3.06), 0.22, 0.62, 10, "Z"), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_IndicArm", mp.bm_beam((2.85, 2.05, 3.05), (ix, iy, iz - 0.14), 0.18, 0.18), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_IndicCup", mp.bm_cylinder((ix, iy, iz - 0.14), 0.26, 0.22, 12, "Z"), brass, export_col, 0.0))

    # 7. Grounded Steampunk Power Pylon at EXACT FGColoredInstanceMeshProxy MeshLocal (-4.20, -3.20, 5.55)!
    px, py, pz = -4.20, -3.20, 5.55
    parts.append(mp.create_part("Fdy_PowBastionPad", mp.bm_frustum(0.0, 2.88, 0.44, 0.44, 0.36, 0.36, cx=px, cy=py), basalt, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PowShoe", mp.bm_box((px, py, 2.98), (0.58, 0.58, 0.28)), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowMast", mp.bm_box((px, py, 4.18), (0.32, 0.32, 2.24)), oak, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Fdy_PowTieHi", mp.bm_beam((px, py, 4.45), (-3.22, -2.20, 2.95), 0.15, 0.15), iron, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowTieMid", mp.bm_beam((px, py, 3.20), (-3.75, -3.50, 2.50), 0.16, 0.16), iron, export_col, 0.0))
    for psz in (3.55, 4.45):
        parts.append(mp.create_part(f"Fdy_PowStrap_{psz:.2f}", mp.bm_box((px, py, psz), (0.38, 0.38, 0.12)), iron, export_col, 0.0))
    for ik, (iz_d, ir_d) in enumerate(((5.18, 0.25), (5.30, 0.22), (5.42, 0.19))):
        parts.append(mp.create_part(f"Fdy_PowInsul_{ik}", mp.bm_cylinder((px, py, iz_d), ir_d, 0.08, 12, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowCap", mp.bm_cylinder((px, py, pz - 0.06), 0.18, 0.14, 12, "Z"), brass, export_col, 0.0))
    parts.append(mp.create_part("Fdy_PowTip", mp.bm_cylinder((px, py, pz + 0.04), 0.10, 0.22, 10, "Z"), copper, export_col, 0.0))

    _check_waterwheel_budget("SM_FF_BrassFoundry", parts, 12000)

    ucx_boxes = [
        ("UCX_SM_FF_BrassFoundry_01", (0.0, -0.05, 1.56), (7.60, 5.20, 3.12)),
        ("UCX_SM_FF_BrassFoundry_02", (-1.74, 0.10, 5.80), (3.80, 3.80, 5.80)),
        ("UCX_SM_FF_BrassFoundry_03", (-4.20, -3.20, 2.75), (1.05, 1.05, 5.50)),
        ("UCX_SM_FF_BrassFoundry_HoodIn0", (-2.00, -2.22, 1.35), (2.20, 1.08, 2.70)),
        ("UCX_SM_FF_BrassFoundry_HoodIn1", (+2.00, -2.22, 1.35), (2.20, 1.08, 2.70)),
        ("UCX_SM_FF_BrassFoundry_HoodOut2", (+2.00, +2.02, 1.35), (2.20, 1.08, 2.70)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BrassFoundry",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=fdy_ucx_bmeshes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-12.2, -13.8, 10.0)),
        target=Vector((-0.2, -0.4, 3.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BrassFoundry.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BrassFoundry.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_BrassFoundry_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_BrassFoundry_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=FOUNDRY_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_BrassFoundry.png",
    )


def build_brass_foundry_bellows() -> None:
    """Animated Twin Great Bellows Lids & Rocker Bar for SM_FF_BrassFoundry (pivot=(-2.72, -0.15, 3.75), rocks around Y)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    oak, leather, brass, iron = mats["M_FF_WarmOak"], mats["M_FF_Leather"], mats["M_FF_Brass"], mats["M_FF_WroughtIron"]
    px, py, pz = -2.72, -0.15, 3.75
    parts: list[bpy.types.Object] = []
    for idx, by in enumerate((-1.25, +0.95)):
        ly = by - py
        for f_k, (fz, ftilt, fw) in enumerate(((3.62, 12.0, 1.00), (3.86, 18.0, 0.94))):
            parts.append(mp.create_part(f"FdyB_Fold_{idx}_{f_k}", mp.bm_box((-3.32 - px, ly, fz - pz), (fw, 1.07 - f_k * 0.05, 0.20), rot_deg=(0.0, ftilt, 0.0)), leather, export_col, 0.008, bevel_segments=1))
            parts.append(mp.create_part(f"FdyB_Rib_{idx}_{f_k}", mp.bm_box((-3.32 - px, ly, fz + 0.09 - pz), (fw + 0.06, 1.11 - f_k * 0.05, 0.05), rot_deg=(0.0, ftilt + 3.0, 0.0)), brass, export_col, 0.0))
        parts.append(mp.create_part(f"FdyB_Lid_{idx}", mp.bm_box((-3.28 - px, ly, 4.10 - pz), (1.20, 1.28, 0.18), rot_deg=(0.0, 22.0, 0.0)), oak, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"FdyB_Link_{idx}", mp.bm_beam((-3.68 - px, ly, 4.46 - pz), (-3.55 - px, ly, 4.12 - pz), 0.10, 0.10), iron, export_col, 0.0))
    parts.append(mp.create_part("FdyB_RockerBar", mp.bm_box((-3.68 - px, 0.0, 4.46 - pz), (0.14, 2.55, 0.14)), iron, export_col, 0.0))
    _check_waterwheel_budget("SM_FF_BrassFoundry_Bellows", parts, 2000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BrassFoundry_Bellows",
        parts=parts,
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-4.2, -4.5, 2.5)),
        target=Vector((-0.5, 0.0, 0.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BrassFoundry_Bellows.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BrassFoundry_Bellows.fbx",
        cam_lens=45.0,
        texels_per_meter=0.50,
        qa_out=QA_DIR / "QA_SM_FF_BrassFoundry_Bellows.png",
    )


def _check_waterwheel_budget(label: str, objs: list[bpy.types.Object], limit: int) -> int:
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


def _make_water_wheel_pump_body_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> list[bpy.types.Object]:
    """Build static Waterwheel Pump millhouse, catamaran raceway hulls, central surge dome & straight aqueduct."""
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

    # 1. Split Catamaran Pontoons framing an OPEN Starboard Water Raceway (X in [+1.55, +4.95], Y in [-5.80, +2.45])
    # Port/Center Millhouse Pontoon (X in [-6.65, +1.50], Y in [-7.60, +4.10])
    mx, my, mw, ml = -2.575, -1.75, 8.15, 11.70
    parts.append(mp.create_part("Wtr_MillKeel", mp.bm_frustum(-3.40, -0.35, 3.72, 5.65, 4.02, 5.82, cx=mx, cy=my), basalt, col, 0.0))
    parts.append(mp.create_part("Wtr_MillHull", mp.bm_box((mx, my, 0.46), (mw, ml, 1.72)), oak, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_MillDeck", mp.bm_box((mx, my, 1.44), (mw + 0.16, ml + 0.18, 0.24)), planks, col, 0.015, bevel_segments=1))
    for ry in (-5.20, -2.50, +0.20, +2.10):
        parts.append(mp.create_part(f"Wtr_MillStrap_{ry:+.1f}", mp.bm_box((mx, ry, 0.46), (mw + 0.12, 0.30, 1.64)), iron, col, 0.0))

    # Starboard River Pier Pontoon (X in [+4.95, +6.95], Y in [-7.60, +4.10] -> >= 33cm clear of rotating wheel!)
    sx_p, sw_p = +5.95, 2.00
    parts.append(mp.create_part("Wtr_PierKeel", mp.bm_frustum(-3.40, -0.35, 0.84, 5.65, 0.98, 5.82, cx=sx_p, cy=my), basalt, col, 0.0))
    parts.append(mp.create_part("Wtr_PierHull", mp.bm_box((sx_p, my, 0.46), (sw_p, ml, 1.72)), oak, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PierDeck", mp.bm_box((sx_p, my, 1.44), (sw_p + 0.16, ml + 0.18, 0.24)), planks, col, 0.015, bevel_segments=1))
    for ry in (-5.20, -2.50, +0.20, +2.10):
        parts.append(mp.create_part(f"Wtr_PierStrap_{ry:+.1f}", mp.bm_box((sx_p, ry, 0.46), (sw_p + 0.12, 0.30, 1.64)), iron, col, 0.0))

    # Rear & Front Raceway Tie-Bridges (strictly clear of rotating wheel sweep Y in [-4.77, +1.97])
    for btag, by_c in (("Rear", -6.70), ("Front", +3.25)):
        parts.append(mp.create_part(f"Wtr_{btag}TieBeam", mp.bm_box((+3.22, by_c, 1.24), (4.10, 1.48, 0.54)), oak, col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"Wtr_{btag}TieDeck", mp.bm_box((+3.22, by_c, 1.60), (3.84, 1.38, 0.20)), planks, col, 0.01, bevel_segments=1))

    # Front Dock Timber Handrails (clear of central pipe X in [-1.25, +1.25] & front boarding ladder X in [-3.05, -1.50])
    mp.add_catwalk_railing(parts, "Wtr_PortFrontRail", [(-6.20, +3.88, 1.56), (-3.05, +3.88, 1.56)], oak, col, height=0.82, closed=False, ucx_out=ucx_out, ucx_mesh_name="SM_FF_WaterWheelPump")
    mp.add_catwalk_railing(parts, "Wtr_StbdFrontRail", [(+1.65, +3.88, 1.70), (+6.65, +3.88, 1.56)], oak, col, height=0.82, closed=False, ucx_out=ucx_out, ucx_mesh_name="SM_FF_WaterWheelPump")

    # 1b. Front Maritime Boarding Ladder (to the right of the delivery pipe when facing front: X = -2.40, Y = +4.26)
    # Dips below waterline (Z = -0.95 m) up to deck-bolted wrought-iron grab rails (Z = +2.38 m) so players can climb out of water!
    lad_x = -2.40
    lad_y = +4.26
    lad_half_w = 0.40
    for s_tag, sx_off in (("L", -lad_half_w), ("R", +lad_half_w)):
        rx = lad_x + sx_off
        # Vertical wrought-iron side rail dipping below waterline up to boarding grab-rail height
        parts.append(mp.create_part(f"Wtr_LadRail_{s_tag}", mp.bm_box((rx, lad_y, 0.715), (0.075, 0.075, 3.33)), iron, col, 0.0))
        # Curved-style top grab return over deck edge & deck-bolted stanchion post
        parts.append(mp.create_part(f"Wtr_LadTopBar_{s_tag}", mp.bm_box((rx, 4.10, 2.38), (0.075, 0.39, 0.075)), iron, col, 0.0))
        parts.append(mp.create_part(f"Wtr_LadPost_{s_tag}", mp.bm_box((rx, 3.94, 1.97), (0.075, 0.075, 0.84)), iron, col, 0.0))
        parts.append(mp.create_part(f"Wtr_LadFlange_{s_tag}", mp.bm_box((rx, 3.94, 1.58), (0.18, 0.18, 0.05)), brass, col, 0.0))
        # Hull standoff brackets bolting rail securely to front oak hull (Y = +4.10 -> +4.26)
        for bz_br in (0.05, 1.15):
            parts.append(mp.create_part(f"Wtr_LadBrk_{s_tag}_{bz_br:.2f}", mp.bm_box((rx, 4.17, bz_br), (0.08, 0.20, 0.10)), iron, col, 0.0))
    # 9 sturdy oak boarding rungs with brass end ferrules from Z = -0.80 m (underwater) to Z = +1.56 m (deck level)
    for r_idx, rz in enumerate((-0.80, -0.50, -0.20, 0.10, 0.40, 0.70, 1.00, 1.30, 1.56)):
        parts.append(mp.create_part(f"Wtr_LadRung_{r_idx}", mp.bm_box((lad_x, lad_y, rz), (lad_half_w * 2.0 - 0.04, 0.095, 0.065)), oak, col, 0.0))
        for s_tag, sx_off in (("L", -lad_half_w + 0.055), ("R", +lad_half_w - 0.055)):
            parts.append(mp.create_part(f"Wtr_LadFerrule_{r_idx}_{s_tag}", mp.bm_box((lad_x + sx_off, lad_y, rz), (0.045, 0.108, 0.078)), brass, col, 0.0))

    # 2. Twin Dressed-Stone Raceway Axle Piers & Brass Pillow-Block Bearings at Y = -1.40, Z = 2.50
    wx_m, wy_m, wz_m = WATERWHEEL_MOUNT
    # Outer starboard pier on river pontoon
    parts.append(mp.create_part("Wtr_StbdAxlePier", mp.bm_frustum(1.60, 3.60, 0.72, 0.96, 0.54, 0.76, cx=+5.85, cy=wy_m), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_StbdPierCap", mp.bm_box((+5.85, wy_m, 3.70), (1.20, 1.62, 0.22)), iron, col, 0.01))
    parts.append(mp.create_part("Wtr_StbdPillow", mp.bm_box((+5.46, wy_m, wz_m), (0.62, 0.92, 0.74)), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Wtr_StbdJournal", mp.bm_cylinder((+5.30, wy_m, wz_m), 0.42, 0.64, 12, "X"), brass, col, 0.0))

    # Inner starboard millhouse bearing buttress + brass journal & drive shroud
    parts.append(mp.create_part("Wtr_InnerAxlePier", mp.bm_frustum(1.60, 3.55, 0.56, 0.76, 0.44, 0.62, cx=+1.35, cy=wy_m), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_InnerPillow", mp.bm_box((+1.36, wy_m, wz_m), (0.58, 0.88, 0.72)), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Wtr_InnerJournal", mp.bm_cylinder((+1.48, wy_m, wz_m), 0.42, 0.42, 12, "X"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_GearShroud", mp.bm_cylinder((+1.36, wy_m, wz_m), 1.18, 0.34, 14, "X"), iron, col, 0.0))

    # 3. Medieval Stone & Brick Pump Millhouse (X in [-4.90, +1.30], Y in [-6.80, -1.20])
    mh_cx, mh_cy = -1.80, -4.00
    parts.append(mp.create_part("Wtr_PumpHouseLower", mp.bm_box((mh_cx, mh_cy, 3.03), (6.20, 5.60, 3.06)), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PumpHouseCornice", mp.bm_box((mh_cx, mh_cy, 4.66), (6.40, 5.80, 0.22)), stone, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PumpHouseUpper", mp.bm_box((mh_cx, mh_cy, 5.66), (5.88, 5.36, 1.80)), brick, col, 0.015, bevel_segments=1))

    # Pitched Copper Gable Roof (ridge along Y at X = -1.80, eave Z = 6.50, ridge Z = 8.30)
    roof_eave_z = 6.50
    roof_ridge_z = 8.30
    roof_half_x = 3.26
    roof_half_y = 2.93
    for sx_r in (-1.0, 1.0):
        roof_bm = bmesh.new()
        nx_n, nz_n = sx_r * 0.52, 0.85
        inv_l = 1.0 / math.sqrt(nx_n * nx_n + nz_n * nz_n)
        ox, oz = 0.16 * nx_n * inv_l, 0.16 * nz_n * inv_l
        p_b = [
            (mh_cx + sx_r * roof_half_x, mh_cy - roof_half_y, roof_eave_z),
            (mh_cx + sx_r * roof_half_x, mh_cy + roof_half_y, roof_eave_z),
            (mh_cx, mh_cy + roof_half_y, roof_ridge_z),
            (mh_cx, mh_cy - roof_half_y, roof_ridge_z),
        ]
        bv = [roof_bm.verts.new(p) for p in p_b]
        tv = [roof_bm.verts.new((p[0] + ox, p[1], p[2] + oz)) for p in p_b]
        roof_bm.faces.new(list(reversed(bv)))
        roof_bm.faces.new(tv)
        for i in range(4):
            jn = (i + 1) % 4
            roof_bm.faces.new((bv[i], bv[jn], tv[jn], tv[i]))
        bmesh.ops.recalc_face_normals(roof_bm, faces=roof_bm.faces)
        parts.append(mp.create_part(f"Wtr_RoofSlope_{sx_r:+.0f}", roof_bm, copper, col, 0.0))

    # Solid brick triangular gable end cheeks (recessed cleanly under roof slopes, zero Z-fighting)
    for gy in (mh_cy - 2.66, mh_cy + 2.66):
        gb = bmesh.new()
        fv = [
            gb.verts.new((mh_cx - 2.94, gy - 0.12, roof_eave_z + 0.04)),
            gb.verts.new((mh_cx + 2.94, gy - 0.12, roof_eave_z + 0.04)),
            gb.verts.new((mh_cx, gy - 0.12, roof_ridge_z - 0.04)),
        ]
        bv = [gb.verts.new((v.co.x, gy + 0.12, v.co.z)) for v in fv]
        gb.faces.new(fv)
        gb.faces.new(list(reversed(bv)))
        for i in range(3):
            jn = (i + 1) % 3
            gb.faces.new((fv[i], fv[jn], bv[jn], bv[i]))
        bmesh.ops.recalc_face_normals(gb, faces=gb.faces)
        parts.append(mp.create_part(f"Wtr_GableCheek_{gy:.2f}", gb, brick, col, 0.0))

    mp.add_gable_roof_details(
        parts,
        "Wtr_Roof",
        (mh_cx, mh_cy),
        eave_z=roof_eave_z - 0.14,
        ridge_z=roof_ridge_z - 0.08,
        span_w=roof_half_x * 2.0,
        length_l=roof_half_y * 2.0,
        ridge_axis="Y",
        mat_oak=oak,
        mat_iron=iron,
        col=col,
        n_rafters=3,
        beam_t=0.14,
    )
    parts.append(mp.create_part("Wtr_RoofRidgeCap", mp.bm_box((mh_cx, mh_cy, roof_ridge_z + 0.22), (0.22, roof_half_y * 2.0 + 0.16, 0.22)), oak, col, 0.01, bevel_segments=1))

    # Ember-lit mullioned windows (strictly >= 6cm proud of walls!)
    mp.add_mullioned_window(parts, "Wtr_HouseWinF", (-2.05, -1.14, 3.15), 0.96, 1.32, 0.18, "+Y", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "Wtr_HouseWinG", (-1.80, -1.26, 5.66), 0.82, 1.05, 0.18, "+Y", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "Wtr_HouseWinP1", (-4.96, -2.55, 3.15), 0.96, 1.28, 0.18, "-X", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "Wtr_HouseWinP2", (-4.96, -5.25, 3.15), 0.96, 1.28, 0.18, "-X", oak, iron, ember, col)

    # 4. Central Copper Surge Dome & Straight X=0.00 Aqueduct Delivery Pipe -> PipeOut (0.00, +4.60, 2.40)
    # 1.7m+ of open daylight separating central pipe from the starboard spinning wheel!
    sx_d, sy_d = 0.00, -0.35
    parts.append(mp.create_part("Wtr_IntakeSubPipe", mp.bm_cylinder((sx_d, sy_d, +0.15), 0.56, 4.50, 12, "Z"), copper, col, 0.0))
    parts.append(mp.create_part("Wtr_IntakeStrainer", mp.bm_tube_ring((sx_d, sy_d, -2.02), 0.84, 0.58, 0.34, 12, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_SurgePlinth", mp.bm_box((sx_d, sy_d, 1.98), (1.92, 1.92, 0.86)), stone, col, 0.0))
    parts.append(mp.create_part("Wtr_SurgeDome", mp.bm_cylinder((sx_d, sy_d, 3.72), 0.96, 2.90, 14, "Z"), copper, col, 0.0, sharp_angle_deg=45.0))
    for bz_s in (3.00, 4.35):
        parts.append(mp.create_part(f"Wtr_SurgeBand_{bz_s:.2f}", mp.bm_tube_ring((sx_d, sy_d, bz_s), 1.05, 0.98, 0.20, 14, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_SurgeCap", mp.bm_cylinder((sx_d, sy_d, 5.44), 0.98, 0.58, 14, "Z", radius2=0.36), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_SurgeFinial", mp.bm_cylinder((sx_d, sy_d, 5.86), 0.14, 0.44, 10, "Z"), brass, col, 0.0))
    mp.add_pressure_gauge(parts, "Wtr_SurgeGauge", (sx_d, sy_d + 1.02, 3.75), "+Y", 0.40, brass, ember, iron, col)

    # Straight center delivery pipe -> exact output flange (0.00, +4.60, 2.40) + recessed M_FF_PortVoid
    parts.append(mp.create_part("Wtr_DeliveryPipe", mp.bm_cylinder((0.0, +1.82, 2.40), 0.54, 4.30, 14, "Y"), copper, col, 0.0, sharp_angle_deg=45.0))
    for cy_c in (+1.25, +2.85):
        parts.append(mp.create_part(f"Wtr_PipeCollar_{cy_c:.2f}", mp.bm_tube_ring((0.0, cy_c, 2.40), 0.66, 0.55, 0.22, 14, "Y"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_PipeSaddleMid", mp.bm_box((0.0, +1.25, 1.88), (1.32, 0.64, 0.64)), stone, col, 0.0))
    parts.append(mp.create_part("Wtr_OutHeader", mp.bm_cylinder((0.0, +4.04, 2.40), 0.62, 0.96, 14, "Y"), copper, col, 0.0))
    parts.append(mp.create_part("Wtr_OutSupport", mp.bm_box((0.0, +3.60, 1.56), (1.38, 0.86, 1.64)), stone, col, 0.0))
    parts.append(mp.create_part("Wtr_OutFlange", mp.bm_tube_ring((0.0, +4.56, 2.40), 0.86, 0.56, 0.24, 14, "Y"), brass, col, 0.0, sharp_angle_deg=55.0))
    mp.add_pipe_port_void_disc(parts, "Wtr_OutVoid", (0.0, +4.53, 2.40), radius=0.59, normal_axis="+Y", col=col, thickness=0.04, segments=14, mat_void=mats["M_FF_PortVoid"])

    # 5. Watch Turret rising cleanly through millhouse roof under ProductionIndicator (-3.132, -3.339, 12.473)
    ix, iy, iz = -3.132, -3.339, 12.473
    parts.append(mp.create_part("Wtr_TurretShaft", mp.bm_frustum(1.62, 11.35, 1.32, 1.32, 1.04, 1.04, cx=ix, cy=iy), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_TurretCollar", mp.bm_cylinder((ix, iy, 11.45), 1.18, 0.28, 12, "Z"), stone, col, 0.01))
    parts.append(mp.create_part("Wtr_TurretCrown", mp.bm_cylinder((ix, iy, 11.88), 1.08, 0.62, 12, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_IndicPlinth", mp.bm_cylinder((ix, iy, iz - 0.18), 0.38, 0.36, 10, "Z"), iron, col, 0.0))
    mp.add_mullioned_window(parts, "Wtr_TurretWinF", (ix, iy + 1.16, 9.55), 0.62, 1.10, 0.22, "+Y", oak, iron, ember, col)
    mp.add_mullioned_window(parts, "Wtr_TurretWinP", (ix - 1.16, iy, 9.55), 0.62, 1.10, 0.22, "-X", oak, iron, ember, col)

    # 6. Grounded Port-Deck Power Mast -> PowerConnection (-5.93, -3.22, 10.47)
    px, py, pz = -5.93, -3.22, 10.47
    parts.append(mp.create_part("Wtr_PowPlinth", mp.bm_box((px, py, 1.96), (0.96, 0.96, 0.80)), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PowDeckMast", mp.bm_box((px, py, 6.28), (0.42, 0.42, 7.88)), oak, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Wtr_PowTieLo", mp.bm_beam((px, py, 5.45), (-4.70, py, 5.45), 0.26, 0.26), oak, col, 0.0))
    parts.append(mp.create_part("Wtr_PowTieHi", mp.bm_beam((px, py, 9.45), (ix - 0.85, iy, 9.45), 0.28, 0.28), oak, col, 0.0))
    parts.append(mp.create_part("Wtr_PowBraceF", mp.bm_beam((px, py, 4.48), (px, -1.65, 1.62), 0.22, 0.22), iron, col, 0.0))
    parts.append(mp.create_part("Wtr_PowBraceR", mp.bm_beam((px, py, 4.24), (px, -4.75, 1.62), 0.20, 0.20), iron, col, 0.0))
    parts.append(mp.create_part("Wtr_PowCup", mp.bm_cylinder((px, py, pz - 0.14), 0.34, 0.30, 12, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Wtr_PowCoil", mp.bm_cylinder((px, py, pz + 0.02), 0.18, 0.26, 12, "Z"), copper, col, 0.0))

    return parts


def _make_water_wheel_pump_wheel_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build rotating oak-and-brass undershot paddlewheel + drive spur gear centered at local (0, 0, 0)."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []

    # Heavy Iron Axle spanning local X in [-1.95, +1.95] -> seats cleanly into inner (+1.50) & outer (+5.40) bearings
    parts.append(mp.create_part("Whl_MainAxle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.28, 3.90, 14, "X"), iron, col, 0.0))

    # Inner Brass Spur Drive Gear at local X = -1.60 (world X = +1.85, strictly clear of millhouse wall +1.30 & rim +2.26)
    parts.append(mp.create_part("Whl_DriveGear", mp.bm_spur_gear((-1.60, 0.0, 0.0), 1.05, 0.88, 0.28, 0.26, 12, "X"), brass, col, 0.0))

    # Twin Oak Wheel Rims + Proud Outer Brass Tire Bands + Radial Spokes from Hub r=0.44 to Rim r=2.48 (zero Z-fighting!)
    for rx in (-1.05, +1.05):
        parts.append(mp.create_part(f"Whl_Hub_{rx:+.2f}", mp.bm_cylinder((rx, 0.0, 0.0), 0.50, 0.34, 12, "X"), iron, col, 0.0))
        parts.append(mp.create_part(f"Whl_Rim_{rx:+.2f}", mp.bm_tube_ring((rx, 0.0, 0.0), 2.75, 2.38, 0.26, 18, "X"), oak, col, 0.0, sharp_angle_deg=55.0))
        parts.append(mp.create_part(f"Whl_Tire_{rx:+.2f}", mp.bm_tube_ring((rx, 0.0, 0.0), 2.83, 2.76, 0.30, 18, "X"), brass, col, 0.0, sharp_angle_deg=55.0))
        for sp_k in range(8):
            ang = math.radians(sp_k * 45.0)
            ca, sa = math.cos(ang), math.sin(ang)
            parts.append(mp.create_part(
                f"Whl_Spoke_{rx:+.2f}_{sp_k}",
                mp.bm_beam((rx, 0.44 * ca, 0.44 * sa), (rx, 2.48 * ca, 2.48 * sa), 0.18, 0.18),
                oak, col, 0.0,
            ))

    # 12 Broad Oak Paddles + Proud Brass Edge Shoes (R = 2.43..3.37 -> dips Z = -0.87m below waterline!)
    for pk in range(12):
        ang = math.radians(pk * 30.0)
        py = 2.86 * math.cos(ang)
        pz = 2.86 * math.sin(ang)
        rot_x = math.degrees(ang)
        parts.append(mp.create_part(f"Whl_Paddle_{pk}", mp.bm_box((0.0, py, pz), (2.28, 0.12, 0.86), rot_deg=(rot_x, 0.0, 0.0)), oak, col, 0.0))
        py_tip = 3.29 * math.cos(ang)
        pz_tip = 3.29 * math.sin(ang)
        parts.append(mp.create_part(f"Whl_PaddleTip_{pk}", mp.bm_box((0.0, py_tip, pz_tip), (2.34, 0.16, 0.16), rot_deg=(rot_x, 0.0, 0.0)), brass, col, 0.0))

    return parts


def build_water_wheel_pump(skip_icons: bool = False) -> None:
    """Water Wheel / Archimedean Pump (SM_FF_WaterWheelPump + rotating SM_FF_WaterWheelPump_Wheel)."""
    # 1. Export Static Body (with Vanilla reference placed strictly inside Reference_NonExport)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_WATER_GLB, ref_col)

    mats = mp.ensure_t2_materials()
    wtr_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    body_parts = _make_water_wheel_pump_body_parts(mats, export_col, ucx_out=wtr_ucx_bmeshes)
    body_tris = _check_waterwheel_budget("SM_FF_WaterWheelPump", body_parts, 9500)

    ucx_boxes = [
        ("UCX_SM_FF_WaterWheelPump_01", (-2.58, -1.75, -0.92), (8.20, 11.80, 4.96)),
        ("UCX_SM_FF_WaterWheelPump_02", (+5.95, -1.75, -0.92), (2.10, 11.80, 4.96)),
        ("UCX_SM_FF_WaterWheelPump_FrontTie", (+3.22, +3.25, 1.32), (3.84, 1.38, 0.76)),
        ("UCX_SM_FF_WaterWheelPump_RearTie", (+3.22, -6.70, 1.32), (3.84, 1.38, 0.76)),
        ("UCX_SM_FF_WaterWheelPump_03", (-1.80, -4.00, 4.80), (6.40, 5.80, 6.80)),
        ("UCX_SM_FF_WaterWheelPump_04", (+0.00, +1.50, 2.50), (2.40, 6.20, 3.80)),
        ("UCX_SM_FF_WaterWheelPump_Turret", (-3.132, -3.339, 6.90), (2.50, 2.50, 11.00)),
        ("UCX_SM_FF_WaterWheelPump_PowMast", (-5.93, -3.22, 6.00), (0.85, 0.85, 9.20)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WaterWheelPump",
        parts=body_parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=wtr_ucx_bmeshes,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((+18.5, +19.5, 13.8)),
        target=Vector((-0.3, -1.5, 4.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WaterWheelPump.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WaterWheelPump.fbx",
        cam_lens=40.0,
        texels_per_meter=0.34,
    )

    # 2. Export Separate Rotating Undershot Paddlewheel (centered at origin)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    wheel_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    wheel_parts = _make_water_wheel_pump_wheel_parts(mats, wheel_col)
    wheel_tris = _check_waterwheel_budget("SM_FF_WaterWheelPump_Wheel", wheel_parts, 2500)
    if body_tris + wheel_tris > 12000:
        raise RuntimeError(f"Waterwheel Pump combined tris exceed 12k: {body_tris + wheel_tris}")
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WaterWheelPump_Wheel",
        parts=wheel_parts,
        ucx_boxes=[],
        export_col=wheel_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((6.4, +6.4, 3.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WaterWheelPump_Wheel.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WaterWheelPump_Wheel.fbx",
        cam_lens=42.0,
        texels_per_meter=0.45,
    )

    # 3. Render Assembled Composite Scene -> 256/512px Icons + 3-Angle QA Strip
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    comp_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for o in _make_water_wheel_pump_body_parts(mats, comp_col):
        mp.apply_box_uv(o.data, 0.34, True)
        mp.apply_weighted_normals(o)
        o.name = f"SM_Comp_Body_{o.name}"
    for o in _make_water_wheel_pump_wheel_parts(mats, comp_col):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(15.0)
        o.location = WATERWHEEL_MOUNT
        o.name = f"SM_Comp_Whl_{o.name}"

    cam_loc = Vector((+18.5, +19.5, 13.8))
    target = Vector((-0.3, -1.5, 4.0))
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
    comp_blend = SCRATCH_BLEND_DIR / "Composite_WaterWheelPump.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    if not skip_icons:
        toolkit.cmd_render_icon(comp_blend, ICON_DIR / "T_Icon_WaterWheelPump_256.png", ICON_DIR / "T_Icon_WaterWheelPump_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_WaterWheelPump.png", cam_loc, target, cam_lens=40.0)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_waterwheel = "--only-waterwheel" in argv
    only_foundry = "--only-foundry" in argv
    skip_icons = "--skip-icons" in argv
    if not only_waterwheel:
        build_brass_foundry(skip_icons=skip_icons)
        if not skip_icons:
            build_brass_foundry_bellows()
    if not only_foundry:
        build_water_wheel_pump(skip_icons=skip_icons)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
