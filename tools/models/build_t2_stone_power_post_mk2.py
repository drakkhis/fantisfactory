#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 Reinforced Power Post Mk.2
(SM_FF_StonePowerPost_Mk2), replacing Build_PowerPoleMk2_C (SM_PowerPole_Mk2).

Verified Coordinate Alignment:
  - Build_PowerPoleMk2_C PoleMeshProxy & LW_INSTANCES[0]: RelativeLocation = (0, 0, +10 cm)
  - PowerConnection at Actor (0, 0, 760 cm) -> Mesh Local (0, 0, 750 cm) -> Blender (0, 0, 7.50 m)
  - Vanilla Z range [-0.59, +8.00] m includes stepped underground plinth skirt for hillside stability.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_stone_power_post_mk2.py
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
    / "PowerPoleMk2"
    / "Mesh"
    / "SM_PowerPole_Mk2.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier02" / "SM_FF_StonePowerPost_Mk2.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_StonePowerPost_Mk2.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_StonePowerPost_Mk2_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_StonePowerPost_Mk2_512.png"


def build_stone_power_post_mk2() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Stepped Octagonal Dressed-Stone Underground Skirt & Base Plinth (Z = -0.58..+1.15m)
    parts.append(mp.create_part("Post2_UndergroundSkirt", mp.bm_frustum(-0.58, 0.55, 0.44, 0.44, 0.34, 0.34), stone, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Post2_PlinthCap", mp.bm_frustum(0.55, 1.05, 0.36, 0.36, 0.25, 0.25), stone, export_col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("Post2_IronShoe", mp.bm_frustum(0.95, 1.24, 0.27, 0.27, 0.22, 0.22), iron, export_col, 0.012, bevel_segments=1))

    # 2. Carved Octagonal Dressed-Stone Pillar Shaft (Z = 1.05..7.15m) + 3 Riveted Iron Collars
    parts.append(mp.create_part("Post2_StoneShaft", mp.bm_frustum(1.05, 7.15, 0.24, 0.24, 0.19, 0.19), stone, export_col, 0.018, bevel_segments=1))
    for cz, w in ((1.40, 0.47), (4.10, 0.44), (6.75, 0.42)):
        parts.append(mp.create_part(f"Post2_Collar_{cz:.2f}", mp.bm_box((0.0, 0.0, cz), (w, w, 0.20)), iron, export_col, 0.01, bevel_segments=1))
        for rx in (-w * 0.25, w * 0.25):
            for sy_f in (-1.0, 1.0):
                parts.append(mp.create_part(f"Post2_Bolt_{cz:.2f}_{rx:.2f}_{sy_f:.0f}", mp.bm_box((rx, sy_f * w * 0.51, cz), (0.045, 0.04, 0.045)), iron, export_col, 0.0, bevel_segments=1))

    # 3. Flared 6-Spoke Wrought-Iron Crown Wheel & 7 Insulator Spools centered at exact PowerConnection Z = 7.50m
    z_pow = 7.50
    parts.append(mp.create_part("Post2_CrownCollar", mp.bm_cylinder((0.0, 0.0, 7.12), 0.23, 0.22, 12, "Z"), iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Post2_CrownRing", mp.bm_tube_ring((0.0, 0.0, z_pow - 0.18), 0.56, 0.41, 0.14, segments=16, axis="Z"), iron, export_col, 0.01, bevel_segments=1))

    # Central + 6 perimeter copper-and-brass insulator spools matching T2_03 top-right study
    spool_xy = [(0.0, 0.0)]
    for k in range(6):
        ang = k * (math.pi / 3.0)
        sx, sy = 0.48 * math.cos(ang), 0.48 * math.sin(ang)
        spool_xy.append((sx, sy))
        parts.append(mp.create_part(f"Post2_Spoke_{k}", mp.bm_beam((0.0, 0.0, z_pow - 0.18), (sx, sy, z_pow - 0.18), 0.075, 0.075), iron, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"Post2_Bracket_{k}", mp.bm_beam((0.12 * math.cos(ang), 0.12 * math.sin(ang), 6.82), (sx * 0.92, sy * 0.92, z_pow - 0.22), 0.07, 0.07), iron, export_col, 0.008, bevel_segments=1))

    for idx, (ix, iy) in enumerate(spool_xy):
        parts.append(mp.create_part(f"Post2_SpoolCore_{idx}", mp.bm_cylinder((ix, iy, z_pow + 0.02), 0.068, 0.28, 10, "Z"), copper, export_col, 0.004, bevel_segments=1))
        for dz in (-0.08, 0.09):
            parts.append(mp.create_part(f"Post2_SpoolSkirt_{idx}_{dz:.2f}", mp.bm_cylinder((ix, iy, z_pow + dz), 0.095, 0.045, 10, "Z"), brass, export_col, 0.0, bevel_segments=1))

    parts.append(mp.create_part("Post2_CenterConductor", mp.bm_cylinder((0.0, 0.0, z_pow), 0.125, 0.20, 12, "Z"), ember, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Post2_FinialCap", mp.bm_frustum(z_pow + 0.16, 7.98, 0.11, 0.11, 0.03, 0.03), iron, export_col, 0.008, bevel_segments=1))

    ucx_boxes = [("UCX_SM_FF_StonePowerPost_Mk2_01", (0.0, 0.0, 3.70), (0.86, 0.86, 8.50))]

    lights = [
        ("Studio_Key_Light", Vector((5.8, -5.8, 9.5)), 1600.0, 4.5),
        ("Studio_Fill_Light", Vector((-5.8, -4.5, 5.8)), 720.0, 6.0),
        ("Studio_Rim_Light", Vector((-4.5, 6.8, 8.2)), 1050.0, 4.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StonePowerPost_Mk2",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((7.8, -8.2, 6.2)),
        target=Vector((0.0, 0.0, 3.80)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=44.0,
        texels_per_meter=0.55,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_StonePowerPost_Mk2.png",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_stone_power_post_mk2())
