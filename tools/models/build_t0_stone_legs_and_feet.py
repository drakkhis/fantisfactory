#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Medieval Dressed-Stone & Wrought-Iron
Factory Legs and Feet (replacing vanilla FactoryFoot_01, FactoryLeg,
SpaceElevator_Foot, and SpaceElevator_Leg).

All pivots & bounds match vanilla UE5 FBX conventions (apply_unit_scale=True):
  - SM_FF_StoneFactoryFoot: bottom-pivoted Z in [0.0, +0.76], X [-0.46,+0.46], Y [-0.40,+0.40]
  - SM_FF_StoneFactoryLeg:  top-pivoted    Z in [-0.375, 0.0], X [-0.275,+0.275], Y [-0.275,+0.275]
  - SM_FF_SpireFoot:        bottom-pivoted Z in [0.0, +1.28], X [-1.14,+1.14], Y [-1.14,+1.14]
  - SM_FF_SpireLeg:         top-pivoted    Z in [-0.516, 0.0], X [-0.68,+0.68], Y [-0.68,+0.68]

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_stone_legs_and_feet.py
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

SHARED_REF_DIR = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "-Shared"
    / "SharedParts"
    / "Mesh"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

DUMMY_LIGHTS = [
    ("Studio_Key_Light", Vector((-4.0, -5.0, 5.0)), 600.0, 3.0),
    ("Studio_Fill_Light", Vector((4.0, -4.0, 3.0)), 250.0, 4.0),
    ("Studio_Rim_Light", Vector((3.0, 5.0, 4.0)), 350.0, 3.0),
]


def _setup_scene(ref_glb_name: str) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(SHARED_REF_DIR / ref_glb_name, ref_col)
    mats = mp.ensure_t0_materials()
    return export_col, mats


def build_stone_factory_foot() -> None:
    export_col, mats = _setup_scene("FactoryFoot_01.glb")
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Lower heavy chamfered rough-stone footing (Z = 0.0..0.56m)
    parts.append(mp.create_part("FootStoneBase", mp.bm_frustum(0.0, 0.56, 0.45, 0.39, 0.35, 0.31), mat_stone, export_col, 0.02))
    # Upper castle-brick shoulder block (Z = 0.56..0.73m)
    parts.append(mp.create_part("FootBrickCap", mp.bm_frustum(0.56, 0.73, 0.34, 0.30, 0.30, 0.27), mat_brick, export_col, 0.015))
    # Wrought-iron clamping collar band & corner anchor cleats + copper rivet bosses
    parts.append(mp.create_part("FootIronCollar", mp.bm_box((0.0, 0.0, 0.57), (0.72, 0.64, 0.11)), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("FootCrownPlate", mp.bm_box((0.0, 0.0, 0.74), (0.54, 0.48, 0.04)), mat_iron, export_col, 0.005))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"FootCornerCleat_{sx}_{sy}", mp.bm_beam((sx * 0.40, sy * 0.34, 0.06), (sx * 0.31, sy * 0.27, 0.58), 0.09, 0.09), mat_iron, export_col, 0.006))
            parts.append(mp.create_part(f"FootCopperRivet_{sx}_{sy}", mp.bm_box((sx * 0.365, sy * 0.325, 0.57), (0.055, 0.055, 0.055)), mat_copper, export_col, 0.004))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneFactoryFoot",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_StoneFactoryFoot_01", (0.0, 0.0, 0.38), (0.88, 0.76, 0.76))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-2.2, -2.5, 1.8)),
        target=Vector((0.0, 0.0, 0.38)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneFactoryFoot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneFactoryFoot.fbx",
        icon_256=None,
        icon_512=None,
        texels_per_meter=0.75,
        qa_out=mp.QA_DIR / "QA_StoneFactoryFoot.png",
    )


def build_stone_factory_leg() -> None:
    export_col, mats = _setup_scene("FactoryLeg.glb")
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []
    # Continuous Z-aligned stone core & wrought-iron corner angle irons (Z = -0.375..0.0m, stretches cleanly!)
    parts.append(mp.create_part("LegStoneCore", mp.bm_frustum(-0.375, 0.0, 0.245, 0.245, 0.245, 0.245), mat_stone, export_col, 0.012))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"LegCornerIron_{sx}_{sy}", mp.bm_box((sx * 0.23, sy * 0.23, -0.1875), (0.09, 0.09, 0.325)), mat_iron, export_col, 0.005))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneFactoryLeg",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_StoneFactoryLeg_01", (0.0, 0.0, -0.1875), (0.54, 0.54, 0.375))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-1.8, -2.0, 0.6)),
        target=Vector((0.0, 0.0, -0.1875)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneFactoryLeg.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneFactoryLeg.fbx",
        icon_256=None,
        icon_512=None,
        texels_per_meter=0.80,
    )


def build_spire_foot() -> None:
    export_col, mats = _setup_scene("SpaceElevator_Foot.glb")
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Symmetrical compact citadel plinth centered at (0,0), Z in [0.0, +1.28m] (never protrudes out sideways!)
    parts.append(mp.create_part("SpireFootStoneBase", mp.bm_frustum(0.0, 0.66, 1.12, 1.12, 0.94, 0.94), mat_stone, export_col, 0.03))
    parts.append(mp.create_part("SpireFootBrickDrum", mp.bm_frustum(0.66, 1.24, 0.88, 0.88, 0.74, 0.74), mat_brick, export_col, 0.025))
    # Wrought-iron mid collar & crown collar + copper rivet studs + 8 radial iron gusset ribs
    # Octagonal chamfered wrought-iron mid collar & crown collar matching brick/stone octagons cleanly
    parts.append(mp.create_part("SpireFootMidRing", mp.bm_frustum(0.58, 0.78, 0.99, 0.99, 0.93, 0.93), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("SpireFootCrownCap", mp.bm_frustum(1.16, 1.28, 0.80, 0.80, 0.77, 0.77), mat_iron, export_col, 0.012, bevel_segments=1))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        c, s = math.cos(th), math.sin(th)
        parts.append(mp.create_part(f"SpireFootButtress_{k}", mp.bm_beam((0.98 * c, 0.98 * s, 0.14), (0.72 * c, 0.72 * s, 1.16), 0.18, 0.16), mat_iron, export_col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"SpireFootRivet_{k}", mp.bm_cylinder((0.94 * c, 0.94 * s, 0.68), 0.058, 0.12, 10, "Z"), mat_copper, export_col, 0.0))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SpireFoot",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_SpireFoot_01", (0.0, 0.0, 0.64), (2.16, 2.16, 1.28))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-4.2, -4.6, 2.8)),
        target=Vector((0.0, 0.0, 0.64)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SpireFoot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SpireFoot.fbx",
        icon_256=None,
        icon_512=None,
        texels_per_meter=0.45,
        qa_out=mp.QA_DIR / "QA_SpireFoot.png",
    )


def build_spire_leg() -> None:
    export_col, mats = _setup_scene("SpaceElevator_Leg.glb")
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []
    # Massive octagonal rough-stone pier extending downward (Z in [-0.516, 0.0]) with continuous vertical iron pilasters
    parts.append(mp.create_part("SpireLegStoneCore", mp.bm_frustum(-0.516, 0.0, 0.67, 0.67, 0.67, 0.67), mat_stone, export_col, 0.02))
    for k in range(4):
        th = math.pi * 0.5 * k
        c, s = math.cos(th), math.sin(th)
        parts.append(mp.create_part(f"SpireLegCardinalRib_{k}", mp.bm_box((0.63 * c, 0.63 * s, -0.258), (0.14, 0.14, 0.466), (0.0, 0.0, k * 90.0)), mat_iron, export_col, 0.008))
        th_d = th + math.pi * 0.25
        parts.append(mp.create_part(f"SpireLegCornerRib_{k}", mp.bm_box((0.55 * math.cos(th_d), 0.55 * math.sin(th_d), -0.258), (0.12, 0.22, 0.466), (0.0, 0.0, k * 90.0 + 45.0)), mat_iron, export_col, 0.008))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SpireLeg",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_SpireLeg_01", (0.0, 0.0, -0.258), (1.34, 1.34, 0.516))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-3.0, -3.4, 0.8)),
        target=Vector((0.0, 0.0, -0.258)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SpireLeg.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SpireLeg.fbx",
        icon_256=None,
        icon_512=None,
        texels_per_meter=0.55,
    )


def main() -> int:
    build_stone_factory_foot()
    build_stone_factory_leg()
    build_spire_foot()
    build_spire_leg()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
