#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Hearth Burner (SM_FF_HearthBurner),
replacing vanilla Biomass Burner (Build_GeneratorBiomass_Automated_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,0,0), rot=(0,0,0)):
  - UE Local = Actor = (+100*bx, -100*by, +100*bz) cm
  - Input0:              Actor (0, +300, 100)            -> Blender (0.00, -3.00, 1.00)
  - PowerConnection:     Actor (+156.93, +315.778, 640)  -> Blender (+1.569, -3.158, 6.400)
  - ProductionIndicator: Actor (-195, +255, 365)         -> Blender (-1.95, -2.55, 3.65)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_hearth_burner.py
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
    / "GeneratorBiomass"
    / "Mesh"
    / "GeneratorBiomass_static.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_HearthBurner.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_HearthBurner.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_HearthBurner_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_HearthBurner_512.png"


def _add_hearth_alcove(
    name_prefix: str,
    side: str,
    mat_brick: bpy.types.Material,
    mat_iron: bpy.types.Material,
    mat_ember: bpy.types.Material,
    mat_oak: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Add an arched castle-brick & wrought-iron glowing log hearth alcove on +Y, -X, or +X face."""
    # Local coords where outward normal is +Y_local, centered at z = 1.85m, radius = 0.85m
    rot_z = {"back_y+": 0.0, "right_x+": -90.0, "left_x-": 90.0}[side]
    rad_z = math.radians(rot_z)

    def _xform(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wx = lx * math.cos(rad_z) - ly * math.sin(rad_z)
        wy = lx * math.sin(rad_z) + ly * math.cos(rad_z)
        return (wx, wy, lz)

    # Outer stone face sits at ly = 2.15m; glowing ember backing at ly = 1.98m (strictly behind logs and grate)
    bx, by, bz = _xform(0.0, 1.97, 1.72)
    parts.append(mp.create_part(f"{name_prefix}_EmberBack", mp.bm_box((bx, by, bz), (1.72, 0.10, 1.75), (0.0, 0.0, rot_z)), mat_ember, col, 0.01))
    bx, by, bz = _xform(0.0, 2.06, 0.92)
    parts.append(mp.create_part(f"{name_prefix}_EmberBed", mp.bm_box((bx, by, bz), (1.64, 0.20, 0.22), (0.0, 0.0, rot_z)), mat_ember, col, 0.02))

    # Stacked split oak fire-logs inside grate (clear of grate bars & cross bar)
    for li, (lx, lz, yaw_off) in enumerate(((-0.28, 1.16, 12.0), (0.26, 1.16, -15.0), (0.0, 1.38, 4.0))):
        wx, wy, wz = _xform(lx, 2.00, lz)
        parts.append(
            mp.create_part(
                f"{name_prefix}_Log_{li}",
                mp.bm_box((wx, wy, wz), (0.24, 0.20, 0.22), (0.0, yaw_off, rot_z)),
                mat_oak,
                col,
                0.02,
                bevel_segments=1,
            )
        )

    # Side castle-brick piers, voussoir arch blocks & protruding stone keystone framing the alcove
    for sp in (-1.0, 1.0):
        px, py, pz = _xform(sp * 0.96, 2.18, 1.50)
        parts.append(mp.create_part(f"{name_prefix}_Pier_{sp}", mp.bm_box((px, py, pz), (0.34, 0.36, 1.35), (0.0, 0.0, rot_z)), mat_brick, col, 0.02, bevel_segments=1))
    n_voussoirs = 7
    for k in range(n_voussoirs):
        ang = math.pi * (k + 0.5) / float(n_voussoirs)
        vx = 0.92 * math.cos(ang)
        vz = 2.12 + 0.88 * math.sin(ang)
        is_key = k == n_voussoirs // 2
        wx, wy, wz = _xform(vx, 2.25 if is_key else 2.20, vz + (0.04 if is_key else 0.0))
        parts.append(
            mp.create_part(
                f"{name_prefix}_Arch_{k}",
                mp.bm_box((wx, wy, wz), (0.38 if is_key else 0.34, 0.44 if is_key else 0.36, 0.42 if is_key else 0.32), (0.0, 0.0, rot_z)),
                mat_brick,
                col,
                0.02,
                bevel_segments=1,
            )
        )

    # Vertical forged wrought-iron hearth grate bars across the opening (>=2.5cm separation from cross & logs)
    for gx in (-0.60, -0.30, 0.0, 0.30, 0.60):
        wx, wy, wz = _xform(gx, 2.20, 1.72)
        parts.append(mp.create_part(f"{name_prefix}_GrateBar_{gx}", mp.bm_cylinder((wx, wy, wz), 0.045, 1.55, 16, "Z"), mat_iron, col, 0.005, bevel_segments=1))
    hx, hy, hz = _xform(0.0, 2.22, 1.45)
    parts.append(mp.create_part(f"{name_prefix}_GrateCross", mp.bm_box((hx, hy, hz), (1.76, 0.18, 0.12), (0.0, 0.0, rot_z)), mat_iron, col, 0.008, bevel_segments=1))


def build_hearth_burner() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Rough-Stone Foundation Plinth (5.2 x 5.2 m, Z = 0..0.52m, >=3.5cm below CornerStrap Z=0.56)
    parts.append(mp.create_part("BaseStoneLower", mp.bm_frustum(0.0, 0.30, 2.60, 2.60, 2.48, 2.48), mat_stone, export_col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("BaseStoneUpper", mp.bm_frustum(0.30, 0.52, 2.38, 2.38, 2.24, 2.24), mat_stone, export_col, 0.025, bevel_segments=1))

    # 2. Inner Masonry Furnace Core (recessed behind oak posts & fireboxes, Z = 0.48..4.05m)
    parts.append(mp.create_part("MasonryCore", mp.bm_box((0.0, 0.0, 2.265), (3.85, 3.85, 3.57)), mat_stone, export_col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("StoneTopCap", mp.bm_frustum(4.02, 4.24, 2.28, 2.28, 2.05, 2.05), mat_stone, export_col, 0.025, bevel_segments=1))

    # 3. Heavy Timber Corner Posts, Frame Beams & Riveted Wrought-Iron Corner Plates
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"TimberPost_{sx}_{sy}", mp.bm_box((sx * 2.02, sy * 2.02, 2.265), (0.42, 0.42, 3.63)), mat_oak, export_col, 0.02, bevel_segments=1))
            for pz in (0.76, 2.30, 3.80):
                parts.append(mp.create_part(f"CornerStrap_{sx}_{sy}_{pz}", mp.bm_box((sx * 2.02, sy * 2.02, pz), (0.50, 0.50, 0.40)), mat_iron, export_col, 0.012, bevel_segments=1))
    for side in (-1.0, 1.0):
        for bz in (0.76, 3.80):
            parts.append(mp.create_part(f"FrameBeamX_{side}_{bz}", mp.bm_box((0.0, side * 2.02, bz), (3.64, 0.36, 0.34)), mat_oak, export_col, 0.018, bevel_segments=1))
            parts.append(mp.create_part(f"FrameBeamY_{side}_{bz}", mp.bm_box((side * 2.02, 0.0, bz), (0.36, 3.64, 0.34)), mat_oak, export_col, 0.018, bevel_segments=1))

    # 4. Glowing Arched Castle-Brick Fireboxes on +Y, -X, +X Sides
    for s in ("back_y+", "left_x-", "right_x+"):
        _add_hearth_alcove(f"Hearth_{s}", s, mat_brick, mat_iron, mat_ember, mat_oak, export_col, parts)

    # 5. Front Conveyor Fuel Intake Chute at Input0 = Blender (0.00, -3.00, 1.00)
    #    12cm overlap past Y=-3.00 (outer cheek/sill at Y=-3.12), 1.88m clear, Z=0.80 sill, Z=1.98 iron lintel, >=3cm hierarchy
    parts.append(mp.create_part("IntakeBed", mp.bm_box((0.0, -2.56, 0.38), (2.64, 1.00, 0.76)), mat_oak, export_col, 0.02))
    parts.append(mp.create_part("IntakeChuteFloor", mp.bm_box((0.0, -2.58, 0.80), (1.88, 1.16, 0.14)), mat_iron, export_col, 0.01))
    mp.add_port_void_plane(parts, "IntakePortVoid", (0.0, -2.22, 1.365), 1.86, 0.96, "-Y", export_col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"IntakeCheek_{sx}", mp.bm_box((sx * 1.15, -2.62, 1.425), (0.42, 1.00, 1.41)), mat_iron, export_col, 0.018))
        parts.append(mp.create_part(f"IntakeStrap_{sx}", mp.bm_box((sx * 1.38, -2.62, 1.42), (0.06, 0.42, 1.06)), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("IntakeIronLintel", mp.bm_box((0.0, -2.62, 1.98), (2.90, 1.08, 0.24)), mat_iron, export_col, 0.012))
    parts.append(mp.create_part("IntakeHoodCap", mp.bm_box((0.0, -2.62, 2.27), (2.98, 1.16, 0.34)), mat_oak, export_col, 0.02))

    # 6. Flared Forged Wrought-Iron Chimney Hood with Seam Ribs (Z = 4.18..6.35m)
    parts.append(mp.create_part("ChimneyBaseCollar", mp.bm_box((0.0, 0.0, 4.24), (2.82, 2.82, 0.24)), mat_iron, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("ChimneyTaper", mp.bm_frustum(4.32, 5.88, 1.32, 1.32, 0.56, 0.56), mat_iron, export_col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"ChimneyHipRib_{sx}_{sy}", mp.bm_beam((sx * 1.24, sy * 1.24, 4.34), (sx * 0.52, sy * 0.52, 5.90), 0.14, 0.14), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("ChimneyMidBand", mp.bm_box((0.0, 0.0, 5.15), (1.92, 1.92, 0.20)), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("ChimneyNeck", mp.bm_box((0.0, 0.0, 6.08), (1.10, 1.10, 0.48)), mat_iron, export_col, 0.015, bevel_segments=1))
    for side in (-1.0, 1.0):
        parts.append(mp.create_part(f"ChimneyCrownX_{side}", mp.bm_box((0.0, side * 0.56, 6.34), (1.36, 0.24, 0.20)), mat_iron, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"ChimneyCrownY_{side}", mp.bm_box((side * 0.56, 0.0, 6.34), (0.18, 0.96, 0.14)), mat_iron, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("ChimneyFlueEmber", mp.bm_box((0.0, 0.0, 6.18), (0.86, 0.86, 0.10)), mat_ember, export_col, 0.008, bevel_segments=1))

    # 7. Power Mast at exact PowerConnection = Blender (+1.569, -3.158, 6.400)
    pm_x, pm_y, pm_z = 1.569, -3.158, 6.400
    parts.append(mp.create_part("PowerMast_Plinth", mp.bm_frustum(0.0, 0.52, 0.42, 0.42, 0.30, 0.30, cx=pm_x, cy=pm_y), mat_stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Shaft", mp.bm_box((pm_x, pm_y, (0.52 + pm_z - 0.14) * 0.5), (0.24, 0.24, pm_z - 0.66)), mat_oak, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_TieTop", mp.bm_beam((2.00, -2.00, 3.84), (pm_x, pm_y, 3.84), 0.18, 0.18), mat_oak, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_TieDiag", mp.bm_beam((2.00, -2.00, 3.60), (pm_x, pm_y, 4.95), 0.12, 0.12), mat_oak, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Ring", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.27, 0.18, 0.18, segments=24, axis="Z"), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_CopperCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.11, 0.28, 20, "Z"), mat_copper, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Finial", mp.bm_box((pm_x, pm_y, pm_z + 0.17), (0.18, 0.18, 0.14)), mat_iron, export_col, 0.01, bevel_segments=1))

    # 8. Wrought-Iron Mounting Bracket at BP_ProductionIndicator = Blender (-1.95, -2.55, 3.65)
    ind_x, ind_y, ind_z = -1.95, -2.55, 3.65
    parts.append(mp.create_part("Indicator_Arm", mp.bm_beam((-2.00, -2.02, ind_z), (ind_x, ind_y, ind_z), 0.14, 0.14), mat_iron, export_col, 0.01))
    parts.append(mp.create_part("Indicator_Brace", mp.bm_beam((-2.00, -2.02, ind_z - 0.55), (ind_x, ind_y + 0.10, ind_z - 0.05), 0.08, 0.08), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("Indicator_Pad", mp.bm_box((ind_x, ind_y, ind_z - 0.04), (0.28, 0.28, 0.12)), mat_iron, export_col, 0.01))

    ucx_boxes = [
        ("UCX_SM_FF_HearthBurner_Plinth", (0.0, 0.0, 0.24), (5.00, 5.00, 0.48)),
        ("UCX_SM_FF_HearthBurner_Core", (0.0, 0.0, 2.32), (4.30, 4.30, 3.68)),
        ("UCX_SM_FF_HearthBurner_InChute", (0.0, -2.62, 1.22), (2.74, 1.04, 2.44)),
        ("UCX_SM_FF_HearthBurner_02", (0.0, 0.0, 5.28), (2.60, 2.60, 2.25)),
        ("UCX_SM_FF_HearthBurner_03", (pm_x, pm_y, pm_z * 0.5), (0.58, 0.58, pm_z + 0.25)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-9.5, -9.5, 11.5)), 2400.0, 6.0),
        ("Studio_Fill_Light", Vector((9.5, -7.5, 8.0)), 1050.0, 7.5),
        ("Studio_Rim_Light", Vector((7.5, 10.5, 11.0)), 1350.0, 5.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HearthBurner",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-9.6, -10.2, 8.0)),
        target=Vector((0.0, -0.35, 3.05)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=45.0,
        texels_per_meter=0.42,
        sockets=[
            ("foot_01", (-1.85, -1.85, 1.00)),
            ("foot_02", (1.85, -1.85, 1.00)),
            ("foot_03", (0.00, 1.95, 1.00)),
            ("burnerVfxSocket", (0.00, 0.00, 6.40)),
            ("funnelVfxSocket", (0.00, -1.80, 1.30)),
            ("grinderVfxSocket", (0.00, -1.80, 0.90)),
        ],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_hearth_burner())
