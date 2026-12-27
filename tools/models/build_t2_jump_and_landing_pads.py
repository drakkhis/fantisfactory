#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 movement pads:
  1. SM_FF_CatapultJumpPad_Base  (Build_JumpPadAdjustable_C SM_JumpPad_01)
  2. SM_FF_CatapultJumpPad_Deck  (SM_JumpPad_Top_01, dynamic hinged deck w/ SOCKET_VFX_Socket)
  3. SM_FF_HaystackLandingPad    (Build_LandingPad_C LandingPad_static w/ 4 foot sockets)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_jump_and_landing_pads.py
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

REF_DIR = REPO_ROOT / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame" / "Buildable" / "Factory"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

LANDING_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (-3.720, -3.763, 0.000)),
    ("Foot_02", (3.800, -3.763, 0.000)),
    ("Foot_03", (3.750, 3.763, 0.000)),
    ("Foot_04", (-3.750, 3.763, 0.000)),
]


def _make_catapult_base_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone, oak, iron, copper = mats["M_FF_DressedStone"], mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped dressed-stone plinth (X in [-2.35,+2.55], Y in [-2.65,+2.35], Z in [0.0,0.42])
    parts.append(mp.create_part("JPad_StonePlinth", mp.bm_frustum(0.0, 0.42, 2.42, 2.52, 2.26, 2.36, cx=0.10, cy=-0.15), stone, col, 0.025, bevel_segments=1))

    # 2. Heavy timber catapult skid rails & cross-ties + iron corner brackets
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"JPad_SkidBeam_{sx}", mp.bm_box((sx * 1.48, -0.15, 0.56), (0.38, 4.45, 0.30)), oak, col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"JPad_SideAFrame_{sx}", mp.bm_beam((sx * 1.48, -1.54, 0.69), (sx * 1.48, 0.85, 0.56), 0.24, 0.24), oak, col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"JPad_PivotBearing_{sx}", mp.bm_cylinder((sx * 1.48, -1.54, 0.69), 0.22, 0.24, 14, "X"), iron, col, 0.01, bevel_segments=1))
    for cy in (-1.85, 0.0, 1.75):
        parts.append(mp.create_part(f"JPad_CrossTie_{cy:.2f}", mp.bm_box((0.0, cy, 0.56), (3.30, 0.32, 0.26)), oak, col, 0.015, bevel_segments=1))

    # Central iron pivot axle + twin helical wrought-iron launch springs
    parts.append(mp.create_part("JPad_PivotAxle", mp.bm_cylinder((0.0, -1.54, 0.69), 0.10, 3.30, 14, "X"), iron, col, 0.008, bevel_segments=1))
    for sx in (-0.82, 0.82):
        parts.append(mp.create_part(f"JPad_SpringCup_{sx}", mp.bm_cylinder((sx, 1.05, 0.72), 0.32, 0.10, 14, "Z"), iron, col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"JPad_Spring_{sx}", mp.bm_coil_spring((sx, 1.05, 1.15), coil_r=0.22, wire_r=0.055, height=0.82, turns=3.5, steps_per_turn=14, wire_sides=8, axis="Z"), iron, col, 0.0, bevel_segments=1))

    # Corner stone-and-iron power post at FGPowerConnection Blender (-2.12, +2.10, 1.55) & Indicator at (-1.78, +1.766, 0.72)
    parts.append(mp.create_part("JPad_PowStone", mp.bm_frustum(0.0, 0.52, 0.34, 0.34, 0.28, 0.28, -2.12, 2.10), stone, col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("JPad_PowPost", mp.bm_box((-2.12, 2.10, 1.02), (0.24, 0.24, 1.06)), oak, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("JPad_PowRing", mp.bm_tube_ring((-2.12, 2.10, 1.55), 0.22, 0.14, 0.14, 14, "Z"), iron, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("JPad_PowCoil", mp.bm_cylinder((-2.12, 2.10, 1.55), 0.10, 0.24, 12, "Z"), copper, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("JPad_IndPlinth", mp.bm_box((-1.78, 1.766, 0.54), (0.34, 0.34, 0.38)), iron, col, 0.012, bevel_segments=1))
    return parts


def _make_catapult_deck_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Top hinged catapult platform relative to LauncherMeshComponent at (0, +154, +69)cm."""
    planks, oak, iron, leather = mats["M_FF_TimberPlanks"], mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Vanilla bounds X [-1.53, +1.53], Y [-0.16, +3.06], Z [-0.48, +0.15] (pivots around X axis at local (0,0,0))
    for i in range(5):
        px = -1.16 + i * 0.58
        parts.append(mp.create_part(f"Deck_Plank_{i}", mp.bm_box((px, 1.48, -0.02), (0.52, 2.92, 0.14)), planks if i % 2 == 0 else oak, col, 0.012, bevel_segments=1))
    for cy in (0.18, 1.48, 2.78):
        parts.append(mp.create_part(f"Deck_CrossIron_{cy:.2f}", mp.bm_box((0.0, cy, -0.14), (2.98, 0.22, 0.14)), iron, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Deck_StrapTop_{cy:.2f}", mp.bm_box((0.0, cy, 0.07), (2.96, 0.16, 0.04)), iron, col, 0.006, bevel_segments=1))
    # Twin underside oak spring-strike rails + rope/leather lashings at tip
    for sx in (-0.82, 0.82):
        parts.append(mp.create_part(f"Deck_UnderBeam_{sx}", mp.bm_box((sx, 1.46, -0.26), (0.28, 2.75, 0.22)), oak, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Deck_RopeWrap", mp.bm_box((0.0, 2.78, -0.02), (3.02, 0.28, 0.22)), leather, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Deck_PivotArm", mp.bm_cylinder((0.0, 0.0, 0.0), 0.18, 2.98, 14, "X"), iron, col, 0.01, bevel_segments=1))
    return parts


def build_catapult_jump_pad() -> None:
    # 1. Base
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_DIR / "JumpPad" / "Mesh" / "SM_JumpPad_01.glb", ref_col)
    mats = mp.ensure_t2_materials()
    parts_base = _make_catapult_base_parts(mats, col)
    lights = [
        ("Studio_Key_Light", Vector((7.5, -8.5, 9.5)), 2400.0, 5.5),
        ("Studio_Fill_Light", Vector((-7.5, -6.0, 6.5)), 1000.0, 7.0),
        ("Studio_Rim_Light", Vector((-5.5, 8.5, 8.0)), 1400.0, 5.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CatapultJumpPad_Base",
        parts=parts_base,
        ucx_boxes=[("UCX_SM_FF_CatapultJumpPad_Base_01", (0.10, -0.15, 0.55), (4.80, 5.00, 1.10))],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((7.6, -7.8, 5.4)),
        target=Vector((0.0, 0.0, 0.90)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_CatapultJumpPad_Base.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CatapultJumpPad_Base.fbx",
        cam_lens=44.0,
        texels_per_meter=0.45,
    )

    # 2. Deck (with exact SOCKET_VFX_Socket at UE (0, -153.3, 0) -> Blender (0, +1.533, 0))
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_DIR / "JumpPad" / "Mesh" / "SM_JumpPad_Top_01.glb", ref_col)
    mats = mp.ensure_t2_materials()
    parts_deck = _make_catapult_deck_parts(mats, col)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CatapultJumpPad_Deck",
        parts=parts_deck,
        ucx_boxes=[("UCX_SM_FF_CatapultJumpPad_Deck_01", (0.0, 1.48, -0.10), (3.00, 3.00, 0.42))],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((5.8, -5.8, 4.2)),
        target=Vector((0.0, 1.48, 0.0)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_CatapultJumpPad_Deck.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CatapultJumpPad_Deck.fbx",
        cam_lens=44.0,
        texels_per_meter=0.50,
        sockets=[("VFX_Socket", (0.0, 1.533, 0.0))],
    )

    # 3. Composite Icon + 3-angle QA strip showing Base + hinged Deck assembled
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for o in _make_catapult_base_parts(mats, col):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
    for o in _make_catapult_deck_parts(mats, col):
        mp.apply_box_uv(o.data, 0.50, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(22.0)
        o.location = (0.0, -1.54, 0.69)

    target = Vector((0.0, 0.0, 0.95))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((7.6, -7.8, 5.4))
        cam.data.lens = 44.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_CatapultJumpPad.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, EXPORT_DIR / "icons" / "T_Icon_CatapultJumpPad_256.png", EXPORT_DIR / "icons" / "T_Icon_CatapultJumpPad_512.png")
    mp.render_qa_sheet(comp_blend, mp.QA_T2_DIR / "QA_CatapultJumpPad.png", Vector((7.6, -7.8, 5.4)), target, cam_lens=44.0)


def build_haystack_landing_pad() -> None:
    """Heavy Stone & Timber Haystack Landing Cushion matching Build_LandingPad_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_DIR / "LandingPad" / "Mesh" / "LandingPad_static.glb", ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    straw = mats["M_FF_GoldenStraw"]
    leather = mats["M_FF_Leather"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped octagonal dressed-stone foundation crib + 4 corner piers above foot_01..foot_04
    parts.append(mp.create_part("LPad_StoneBase", mp.bm_frustum(0.0, 0.65, 4.45, 4.45, 4.15, 4.15, 0.0, 0.0), stone, col, 0.04, bevel_segments=1))
    for sname, (fx, fy, _fz) in LANDING_SOCKETS:
        parts.append(mp.create_part(f"LPad_Pier_{sname}", mp.bm_frustum(-0.15, 0.85, 0.62, 0.62, 0.50, 0.50, fx, fy), stone, col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"LPad_Bollard_{sname}", mp.bm_box((fx * 0.94, fy * 0.94, 1.35), (0.54, 0.54, 1.15)), oak, col, 0.02, bevel_segments=1))
        parts.append(mp.create_part(f"LPad_IronCap_{sname}", mp.bm_box((fx * 0.94, fy * 0.94, 1.95), (0.60, 0.60, 0.16)), iron, col, 0.012, bevel_segments=1))

    # 2. Timber pallet crib deck & perimeter curb rails
    parts.append(mp.create_part("LPad_TimberCrib", mp.bm_box((0.0, 0.0, 0.78), (7.80, 7.80, 0.34)), oak, col, 0.025, bevel_segments=1))
    for k in range(4):
        ang = k * 90.0
        parts.append(mp.create_part(f"LPad_CurbWall_{k}", mp.bm_box((3.72 * math.cos(math.radians(ang)), 3.72 * math.sin(math.radians(ang)), 1.18), (0.36, 7.20, 0.52), (0.0, 0.0, ang)), oak, col, 0.02, bevel_segments=1))

    # 3. Massive Layered Golden Straw Haystack Mound + 12 Perimeter Bound Hay Bales + Quilted Hide Cushion
    parts.append(mp.create_part("LPad_HayBase", mp.bm_cylinder((0.0, 0.0, 1.28), 3.65, 0.86, 20, "Z", radius2=3.15), straw, col, 0.06, bevel_segments=1))
    parts.append(mp.create_part("LPad_HayMound", mp.bm_cylinder((0.0, 0.0, 1.88), 3.12, 0.72, 20, "Z", radius2=2.05), straw, col, 0.06, bevel_segments=1))
    for k in range(12):
        th = 2.0 * math.pi * k / 12.0
        bx, by = 3.05 * math.cos(th), 3.05 * math.sin(th)
        parts.append(mp.create_part(f"LPad_HayBale_{k}", mp.bm_box((bx, by, 1.52), (0.95, 1.55, 0.78), (0.0, 0.0, math.degrees(th))), straw, col, 0.04, bevel_segments=1))
        parts.append(mp.create_part(f"LPad_BaleTwine_{k}", mp.bm_box((bx, by, 1.52), (0.98, 0.14, 0.81), (0.0, 0.0, math.degrees(th))), leather, col, 0.01, bevel_segments=1))

    # Tufted quilted hide-and-canvas central landing cushion nested cleanly atop the haystack
    parts.append(mp.create_part("LPad_FeatherPad", mp.bm_box((0.0, 0.0, 2.28), (3.45, 3.45, 0.42), (0.0, 0.0, 15.0)), leather, col, 0.09, bevel_segments=2))

    # 4. Corner Power Mast anchored at exact FGPowerConnection Blender (+4.59, -5.25, 4.64) + Indicator plinth at (+4.131, -4.031, 1.997)
    pm_x, pm_y, pm_z = 4.59, -5.25, 4.64
    parts.append(mp.create_part("LPad_PowPlinth", mp.bm_frustum(0.0, 0.85, 0.56, 0.56, 0.44, 0.44, pm_x, pm_y), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("LPad_PowPost", mp.bm_box((pm_x, pm_y, 2.65), (0.34, 0.34, 3.85)), oak, col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("LPad_PowStrut", mp.bm_beam((3.75, -3.76, 1.55), (pm_x, pm_y, 3.25), 0.22, 0.22), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("LPad_PowRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.28, 0.19, 0.18, 16, "Z"), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("LPad_PowCoil", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.13, 0.28, 14, "Z"), copper, col, 0.008, bevel_segments=1))

    parts.append(mp.create_part("LPad_IndPillar", mp.bm_frustum(0.0, 2.00, 0.34, 0.34, 0.26, 0.26, 4.131, -4.031), stone, col, 0.015, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_HaystackLandingPad_01", (0.0, 0.0, 1.25), (8.60, 8.60, 2.50)),
        ("UCX_SM_FF_HaystackLandingPad_02", (pm_x, pm_y, 2.35), (0.80, 0.80, 4.70)),
    ]
    lights = [
        ("Studio_Key_Light", Vector((13.5, -13.5, 14.5)), 4800.0, 8.0),
        ("Studio_Fill_Light", Vector((-13.5, -9.5, 10.0)), 2100.0, 9.5),
        ("Studio_Rim_Light", Vector((-9.5, 13.5, 12.0)), 2600.0, 7.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HaystackLandingPad",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((12.8, -13.2, 9.8)),
        target=Vector((0.0, 0.0, 1.45)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_HaystackLandingPad.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HaystackLandingPad.fbx",
        icon_256=EXPORT_DIR / "icons" / "T_Icon_HaystackLandingPad_256.png",
        icon_512=EXPORT_DIR / "icons" / "T_Icon_HaystackLandingPad_512.png",
        cam_lens=44.0,
        texels_per_meter=0.35,
        sockets=LANDING_SOCKETS,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_HaystackLandingPad.png",
    )


def main() -> int:
    build_catapult_jump_pad()
    build_haystack_landing_pad()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
