#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Timber Power Post Mk.1 (SM_FF_TimberPowerPost_Mk1),
replacing vanilla Power Pole Mk.1 (Build_PowerPoleMk1_C).

Verified Coordinate Alignment:
  - Build_PowerPoleMk1_C PoleMeshProxy & LW_INSTANCES[0]: RelativeLocation = (0, 0, +10 cm)
  - PowerConnection at Actor (0, 0, 700 cm) -> Mesh Local (0, 0, 690 cm) -> Blender (0, 0, 6.90 m)
  - Vanilla Z range [-0.598, +7.401] m includes underground plinth skirt to avoid slope floating.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_power_post.py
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
    / "PowerPoleMk1"
    / "Mesh"
    / "SM_PowerPole_Mk1.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TimberPowerPost_Mk1.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TimberPowerPost_Mk1.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_TimberPowerPost_Mk1_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_TimberPowerPost_Mk1_512.png"


def build_timber_power_post() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Underground Skirt & Stepped Rough-Stone Foundation Plinth (Z = -0.58..+0.35m)
    parts.append(mp.create_part("UndergroundPlinth", mp.bm_frustum(-0.58, 0.35, 0.30, 0.30, 0.24, 0.24), mat_stone, export_col, 0.02))

    # 2. Bolted Wrought-Iron Base Boot & Vertical Straps (Z = 0.35..1.18m)
    parts.append(mp.create_part("IronBaseBoot", mp.bm_frustum(0.35, 0.95, 0.22, 0.22, 0.19, 0.19), mat_iron, export_col, 0.015))
    parts.append(mp.create_part("IronLowerBand", mp.bm_box((0.0, 0.0, 1.12), (0.40, 0.40, 0.14)), mat_iron, export_col, 0.01))

    # 3. Tapered Chamfered Solid-Oak Post (Z = 0.35..7.30m) + Mid-Height Forged Iron Cuff
    parts.append(mp.create_part("OakPostShaft", mp.bm_frustum(0.35, 6.80, 0.18, 0.18, 0.135, 0.135), mat_oak, export_col, 0.018))
    parts.append(mp.create_part("IronMidCuff", mp.bm_box((0.0, 0.0, 3.70), (0.36, 0.36, 0.22)), mat_iron, export_col, 0.01))
    parts.append(mp.create_part("IronUpperBand", mp.bm_box((0.0, 0.0, 6.42), (0.34, 0.34, 0.18)), mat_iron, export_col, 0.01))

    # 4. Top Forged-Iron Insulator Cage Centered at Exact PowerConnection Z = 6.90m
    z_pow = 6.90
    parts.append(mp.create_part("InsulatorRing", mp.bm_tube_ring((0.0, 0.0, z_pow), 0.37, 0.28, 0.16, segments=16, axis="Z"), mat_iron, export_col, 0.01))
    for k in range(4):
        ang = k * (math.pi * 0.5) + math.pi * 0.25
        px = 0.31 * math.cos(ang)
        py = 0.31 * math.sin(ang)
        parts.append(mp.create_part(f"CageStrutBot_{k}", mp.bm_beam((px * 0.42, py * 0.42, 6.45), (px, py, z_pow - 0.04), 0.055, 0.055), mat_iron, export_col, 0.006))
        parts.append(mp.create_part(f"CageStrutTop_{k}", mp.bm_beam((px, py, z_pow + 0.04), (px * 0.35, py * 0.35, 7.24), 0.05, 0.05), mat_iron, export_col, 0.006))

    # Hammered copper insulator core + warm ember indicator band + oak finial crown
    parts.append(mp.create_part("CopperInsulatorCore", mp.bm_cylinder((0.0, 0.0, z_pow), 0.16, 0.42, 16, "Z"), mat_copper, export_col, 0.01))
    parts.append(mp.create_part("EmberConductorBand", mp.bm_cylinder((0.0, 0.0, z_pow), 0.17, 0.12, 16, "Z"), mat_ember, export_col, 0.006))
    parts.append(mp.create_part("OakPostTop", mp.bm_box((0.0, 0.0, 7.20), (0.26, 0.26, 0.24)), mat_oak, export_col, 0.018))
    parts.append(mp.create_part("IronFinialCap", mp.bm_frustum(7.30, 7.42, 0.14, 0.14, 0.05, 0.05), mat_iron, export_col, 0.01))

    ucx_boxes = [
        ("UCX_SM_FF_TimberPowerPost_Mk1_01", (0.0, 0.0, 3.70), (0.60, 0.60, 7.40)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((5.5, -5.5, 9.0)), 1400.0, 4.5),
        ("Studio_Fill_Light", Vector((-5.5, -4.5, 5.5)), 650.0, 6.0),
        ("Studio_Rim_Light", Vector((-4.5, 6.5, 8.0)), 950.0, 4.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberPowerPost_Mk1",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((8.6, -9.4, 6.2)),
        target=Vector((0.0, 0.0, 3.45)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=38.0,
        texels_per_meter=0.55,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_power_post())
