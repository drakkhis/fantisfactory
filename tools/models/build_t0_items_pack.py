#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0-1 Conveyor Items & UI Icons:
  - SM_FF_TimberPlanks      -> T_Icon_TimberPlanks_{256,512}
  - SM_FF_CutStone          -> T_Icon_CutStone_{256,512}
  - SM_FF_WroughtIronIngot  -> T_Icon_WroughtIronIngot_{256,512}
  - SM_FF_WroughtIronPlate  -> T_Icon_WroughtIronPlate_{256,512}
  - SM_FF_IronFittings      -> T_Icon_IronFittings_{256,512}

All items are centered at XY=(0, 0), rest cleanly at Z=0.00m for Satisfactory
belt sockets, stay <= 3,000 triangles, reuse existing M_FF_* materials (0 new
ShaderMaps), and export .blend + .fbx + 256/512 icons + 3-angle QA strips.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_items_pack.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 175.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    if "M_FF_MithrilSteel" not in mats:
        mats["M_FF_MithrilSteel"] = (
            bpy.data.materials.get("M_FF_MithrilSteel")
            or toolkit._build_pbr_material("M_FF_MithrilSteel", "Metal055A")
        )
    return export_col, mats


def _ground_parts_to_z0(parts: list[bpy.types.Object]) -> None:
    """Shift all parts uniformly so exact minimum Z across parts equals 0.00m."""
    min_z = min(
        (obj.matrix_world @ Vector(corner)).z
        for obj in parts
        for corner in obj.bound_box
    )
    if abs(min_z) > 1e-5:
        for obj in parts:
            obj.location.z -= min_z
        bpy.context.view_layer.update()


def _bm_trapezoid_bar(
    length_y: float,
    bot_w: float,
    top_w: float,
    height_z: float,
    end_taper_y: float = 0.06,
) -> bmesh.types.BMesh:
    """Create a forged trapezoidal ingot bar resting at Z=0..height_z."""
    bm = bmesh.new()
    hy_b = length_y * 0.5
    hy_t = max(length_y * 0.5 - end_taper_y, 0.02)
    hx_b = bot_w * 0.5
    hx_t = top_w * 0.5

    bot = [
        bm.verts.new((-hx_b, -hy_b, 0.0)),
        bm.verts.new((hx_b, -hy_b, 0.0)),
        bm.verts.new((hx_b, hy_b, 0.0)),
        bm.verts.new((-hx_b, hy_b, 0.0)),
    ]
    top = [
        bm.verts.new((-hx_t, -hy_t, height_z)),
        bm.verts.new((hx_t, -hy_t, height_z)),
        bm.verts.new((hx_t, hy_t, height_z)),
        bm.verts.new((-hx_t, hy_t, height_z)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_chamfered_plate(
    center: tuple[float, float, float],
    width_x: float,
    len_y: float,
    thick_z: float,
    corner_chamfer: float = 0.08,
    rot_z_deg: float = 0.0,
) -> bmesh.types.BMesh:
    """Create an octagonally clipped rectangular iron plate centered in XY at center Z."""
    bm = bmesh.new()
    hx = width_x * 0.5
    hy = len_y * 0.5
    hz = thick_z * 0.5
    ch = min(corner_chamfer, hx * 0.4, hy * 0.4)

    def _ring(z: float) -> list[bmesh.types.BMVert]:
        pts = [
            (-hx + ch, -hy, z),
            (hx - ch, -hy, z),
            (hx, -hy + ch, z),
            (hx, hy - ch, z),
            (hx - ch, hy, z),
            (-hx + ch, hy, z),
            (-hx, hy - ch, z),
            (-hx, -hy + ch, z),
        ]
        return [bm.verts.new(p) for p in pts]

    bot = _ring(-hz)
    top = _ring(hz)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    xf = Matrix.Translation(Vector(center)) @ Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    return bm


def _add_rectangular_strap_band(
    parts: list[bpy.types.Object],
    prefix: str,
    y_pos: float,
    x_span: float,
    z_bot: float,
    z_top: float,
    band_width_y: float,
    band_thick: float,
    mat_band: bpy.types.Material,
    mat_clasp: bpy.types.Material,
    mat_rivet: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Wrap 4 thin chamfered iron band strips around a plank stack plus copper clasp."""
    z_mid = 0.5 * (z_bot + z_top)
    z_h = max(z_top - z_bot - band_thick * 0.6, band_thick)
    x_w = x_span + band_thick * 2.0
    parts.append(mp.create_part(f"{prefix}_Bot", mp.bm_box((0.0, y_pos, z_bot), (x_w, band_width_y, band_thick)), mat_band, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_Top", mp.bm_box((0.0, y_pos, z_top), (x_w, band_width_y, band_thick)), mat_band, col, 0.002, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"{prefix}_Side_{sx}", mp.bm_box((sx * (x_span * 0.5 + band_thick * 0.5), y_pos, z_mid), (band_thick, band_width_y * 0.96, z_h)), mat_band, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_Clasp", mp.bm_box((0.0, y_pos, z_top + band_thick * 0.75), (0.095, band_width_y + 0.012, 0.014)), mat_clasp, col, 0.003, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"{prefix}_Stud_{sx}", mp.bm_cylinder((sx * 0.16, y_pos, z_top + band_thick * 0.7), 0.012, 0.010, 8, "Z"), mat_rivet, col, 0.0, smooth=True))


def build_timber_planks() -> int:
    export_col, mats = _setup_item_scene()
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_oak = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Lower and upper tiers of 4 dressed planks with subtle natural hand-stacked offset
    plank_specs = [
        ("Plank_Bot_L", (-0.165, 0.012, 0.064), (0.295, 0.890, 0.102), (0.0, 0.0, 1.3), mat_planks),
        ("Plank_Bot_R", (0.165, -0.014, 0.064), (0.295, 0.890, 0.102), (0.0, 0.0, -1.1), mat_oak),
        ("Plank_Top_L", (-0.160, -0.022, 0.172), (0.285, 0.865, 0.100), (0.0, 0.0, -1.6), mat_oak),
        ("Plank_Top_R", (0.160, 0.026, 0.172), (0.285, 0.865, 0.100), (0.0, 0.0, 1.5), mat_planks),
    ]
    for name, center, size, rot, mat in plank_specs:
        parts.append(mp.create_part(name, mp.bm_box(center, size, rot_deg=rot), mat, export_col, 0.012, bevel_segments=1))
        # Subtle peg dowel detail on exposed end-grain faces
        for sy in (-1.0, 1.0):
            px = center[0] + sy * 0.055
            py = center[1] + sy * (size[1] * 0.5 + 0.002)
            parts.append(mp.create_part(f"{name}_Peg_{sy}", mp.bm_cylinder((px, py, center[2]), 0.015, 0.012, 8, "Y"), mat_brass, export_col, 0.0, smooth=True))

    # Thin oak spacer batten between bottom and top rows for crisp shadow reveal
    for by in (-0.24, 0.24):
        parts.append(mp.create_part(f"SpacerBatten_{by:.2f}", mp.bm_box((0.0, by, 0.118), (0.58, 0.036, 0.014)), mat_oak, export_col, 0.003, bevel_segments=1))
        _add_rectangular_strap_band(
            parts=parts,
            prefix=f"Strap_{by:.2f}",
            y_pos=by,
            x_span=0.648,
            z_bot=0.006,
            z_top=0.228,
            band_width_y=0.046,
            band_thick=0.012,
            mat_band=mat_iron,
            mat_clasp=mat_copper,
            mat_rivet=mat_brass,
            col=export_col,
        )

    _ground_parts_to_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberPlanks",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_TimberPlanks_01", (0.0, 0.0, 0.12), (0.68, 0.94, 0.24))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.04, -1.14, 0.80)),
        target=Vector((0.0, 0.0, 0.11)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_TimberPlanks.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TimberPlanks.fbx",
        icon_256=ICON_DIR / "T_Icon_TimberPlanks_256.png",
        icon_512=ICON_DIR / "T_Icon_TimberPlanks_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def build_cut_stone() -> int:
    export_col, mats = _setup_item_scene()
    mat_stone = mats["M_FF_RoughStone"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Main dressed monolithic ashlar plinth block + crisp chiseled mortar reveal groove
    parts.append(mp.create_part("StoneBase", mp.bm_frustum(0.0, 0.195, 0.36, 0.29, 0.34, 0.27), mat_stone, export_col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("StoneShadowReveal", mp.bm_frustum(0.190, 0.215, 0.315, 0.245, 0.315, 0.245), mat_iron, export_col, 0.005, bevel_segments=1))

    # Secondary dressed monolithic stone key-block resting dynamically on top (+9 deg Z yaw)
    top_block = mp.create_part("StoneCapBlock", mp.bm_frustum(0.212, 0.360, 0.24, 0.20, 0.20, 0.17), mat_stone, export_col, 0.016, bevel_segments=1)
    top_block.rotation_euler = Euler((0.0, 0.0, math.radians(9.0)), "XYZ")
    top_block.location = Vector((-0.02, 0.01, 0.0))
    parts.append(top_block)

    # Wrought-iron mason's dovetail cramp stitching the upper & lower dressed stone blocks
    cramp = mp.create_part("MasonCramp", mp.bm_box((0.23, -0.04, 0.206), (0.14, 0.045, 0.022), rot_deg=(0.0, 0.0, -8.0)), mat_steel, export_col, 0.004, bevel_segments=1)
    parts.append(cramp)

    # Mason's wrought-iron lewis lifting bracket & brass pin anchored into top ashlar block
    parts.append(mp.create_part("MasonSaddle", mp.bm_box((-0.02, 0.01, 0.365), (0.14, 0.06, 0.022), rot_deg=(0.0, 0.0, 9.0)), mat_iron, export_col, 0.005, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"MasonPin_{sx}", mp.bm_cylinder((-0.02 + sx * 0.045, 0.01, 0.377), 0.012, 0.014, 8, "Z"), mat_brass, export_col, 0.0, smooth=True))
    parts.append(mp.create_part("MasonLiftRing", mp.bm_tube_ring((-0.02, 0.01, 0.410), 0.044, 0.028, 0.018, 16, "X"), mat_iron, export_col, 0.003, bevel_segments=1))

    _ground_parts_to_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CutStone",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_CutStone_01", (0.0, 0.0, 0.21), (0.74, 0.60, 0.42))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.00, -1.06, 0.80)),
        target=Vector((0.0, 0.0, 0.18)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CutStone.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CutStone.fbx",
        icon_256=ICON_DIR / "T_Icon_CutStone_256.png",
        icon_512=ICON_DIR / "T_Icon_CutStone_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def build_wrought_iron_ingot() -> int:
    export_col, mats = _setup_item_scene()
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Lower forged bloomery pig-iron ingot (-7 deg yaw)
    bar_low = mp.create_part("IngotLower", _bm_trapezoid_bar(0.84, 0.34, 0.23, 0.145, 0.065), mat_iron, export_col, 0.010, bevel_segments=1)
    bar_low.rotation_euler = Euler((0.0, 0.0, math.radians(-7.0)), "XYZ")
    parts.append(bar_low)

    # Transverse blacksmith fuller ribs & stamped brass foundry seal on lower ingot
    for ry in (-0.27, 0.27):
        rib = mp.create_part(f"IngotLowerRib_{ry:.2f}", mp.bm_box((0.0, ry, 0.148), (0.21, 0.042, 0.016), rot_deg=(0.0, 0.0, -7.0)), mat_steel, export_col, 0.004, bevel_segments=1)
        parts.append(rib)

    # Upper cross-stacked forged bar (+15 deg yaw, resting cleanly on Z = 0.142m)
    bar_high = mp.create_part("IngotUpper", _bm_trapezoid_bar(0.62, 0.27, 0.18, 0.125, 0.055), mat_iron, export_col, 0.009, bevel_segments=1)
    bar_high.location = Vector((0.01, 0.0, 0.142))
    bar_high.rotation_euler = Euler((0.0, 0.0, math.radians(15.0)), "XYZ")
    parts.append(bar_high)

    # Crowned hammered spine & stamped foundry seal on top ingot
    spine = mp.create_part("IngotUpperSpine", mp.bm_box((0.01, 0.0, 0.268), (0.095, 0.44, 0.016), rot_deg=(0.0, 0.0, 15.0)), mat_steel, export_col, 0.004, bevel_segments=1)
    parts.append(spine)
    parts.append(mp.create_part("FoundrySeal", mp.bm_cylinder((0.01, 0.0, 0.279), 0.052, 0.012, 12, "Z"), mat_brass, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("FoundrySealBoss", mp.bm_box((0.01, 0.0, 0.287), (0.042, 0.042, 0.008), rot_deg=(0.0, 0.0, 45.0)), mat_copper, export_col, 0.002, bevel_segments=1))

    _ground_parts_to_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WroughtIronIngot",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_WroughtIronIngot_01", (0.0, 0.0, 0.145), (0.58, 0.86, 0.29))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.98, -1.08, 0.78)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WroughtIronIngot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WroughtIronIngot.fbx",
        icon_256=ICON_DIR / "T_Icon_WroughtIronIngot_256.png",
        icon_512=ICON_DIR / "T_Icon_WroughtIronIngot_512.png",
        cam_lens=54.0,
        texels_per_meter=1.6,
    )
    return 0


def build_wrought_iron_plate() -> int:
    export_col, mats = _setup_item_scene()
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Lower forged octagonal boiler plate
    parts.append(mp.create_part("PlateBottom", _bm_chamfered_plate((0.0, 0.0, 0.024), 0.78, 0.68, 0.046, 0.085, 0.0), mat_iron, export_col, 0.006, bevel_segments=1))
    # Forged perimeter rim strapping on lower plate
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"BotRimY_{sy}", mp.bm_box((0.0, sy * 0.295, 0.048), (0.58, 0.055, 0.012)), mat_steel, export_col, 0.003, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"BotRimX_{sx}", mp.bm_box((sx * 0.345, 0.0, 0.048), (0.055, 0.48, 0.012)), mat_steel, export_col, 0.003, bevel_segments=1))
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"BotRivet_{sx}_{sy}", mp.bm_cylinder((sx * 0.32, sy * 0.27, 0.056), 0.018, 0.012, 8, "Z"), mat_copper, export_col, 0.0, smooth=True))

    # Upper stacked wrought plate fanned +13 deg yaw for instant layered readability
    yaw_top = 13.0
    parts.append(mp.create_part("PlateTop", _bm_chamfered_plate((0.01, -0.01, 0.072), 0.70, 0.60, 0.044, 0.080, yaw_top), mat_iron, export_col, 0.006, bevel_segments=1))
    # Crossed blacksmith stiffener ribs + corner brass rivets + central anvil boss
    for ang in (yaw_top, yaw_top + 90.0):
        parts.append(mp.create_part(f"TopRib_{int(ang)}", mp.bm_box((0.01, -0.01, 0.098), (0.068, 0.48, 0.016), rot_deg=(0.0, 0.0, ang)), mat_steel, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("PlateCenterBoss", mp.bm_box((0.01, -0.01, 0.106), (0.14, 0.14, 0.014), rot_deg=(0.0, 0.0, yaw_top + 45.0)), mat_brass, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("PlateCenterStud", mp.bm_cylinder((0.01, -0.01, 0.116), 0.024, 0.014, 10, "Z"), mat_copper, export_col, 0.0, smooth=True))

    ang_r = math.radians(yaw_top)
    ca, sa = math.cos(ang_r), math.sin(ang_r)
    for lx, ly in ((-0.26, -0.21), (0.26, -0.21), (0.26, 0.21), (-0.26, 0.21)):
        wx = 0.01 + lx * ca - ly * sa
        wy = -0.01 + lx * sa + ly * ca
        parts.append(mp.create_part(f"TopRivet_{lx:.2f}_{ly:.2f}", mp.bm_cylinder((wx, wy, 0.098), 0.018, 0.014, 8, "Z"), mat_brass, export_col, 0.0, smooth=True))

    _ground_parts_to_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WroughtIronPlate",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_WroughtIronPlate_01", (0.0, 0.0, 0.065), (0.82, 0.78, 0.13))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.92, -0.98, 0.96)),
        target=Vector((0.0, 0.0, 0.055)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WroughtIronPlate.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WroughtIronPlate.fbx",
        icon_256=ICON_DIR / "T_Icon_WroughtIronPlate_256.png",
        icon_512=ICON_DIR / "T_Icon_WroughtIronPlate_512.png",
        cam_lens=54.0,
        texels_per_meter=1.6,
    )
    return 0


def build_iron_fittings() -> int:
    export_col, mats = _setup_item_scene()
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Lower forged saddle bracket holding twin collared tie-rods & fittings
    parts.append(mp.create_part("SaddleBase", mp.bm_box((0.0, -0.14, 0.018), (0.42, 0.16, 0.032)), mat_steel, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("RearBrace", mp.bm_box((0.0, 0.18, 0.018), (0.40, 0.12, 0.032)), mat_steel, export_col, 0.006, bevel_segments=1))

    # Twin forged octagonal tie-rods seated at Z = 0.072m
    for idx, rx in enumerate((-0.115, 0.115)):
        parts.append(mp.create_part(f"TieRod_{idx}", mp.bm_cylinder((rx, 0.0, 0.072), 0.044, 0.74, 8, "Y"), mat_iron, export_col, 0.005, bevel_segments=1))
        # Flared steel collars & hex brass lock-nuts
        for cy in (-0.30, -0.14, 0.18, 0.31):
            parts.append(mp.create_part(f"RodCollar_{idx}_{cy:.2f}", mp.bm_cylinder((rx, cy, 0.072), 0.062, 0.034, 8, "Y"), mat_steel, export_col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"HexNut_{idx}", mp.bm_cylinder((rx, -0.375, 0.072), 0.070, 0.042, 6, "Y"), mat_brass, export_col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"EyeLoop_{idx}", mp.bm_tube_ring((rx, 0.405, 0.072), 0.068, 0.036, 0.034, 16, "X"), mat_steel, export_col, 0.004, bevel_segments=1))

    # Central strapped wrought-iron L-hinge clasp + arched shackle binding the fittings
    parts.append(mp.create_part("ClampArch", mp.bm_box((0.0, -0.14, 0.128), (0.40, 0.11, 0.026)), mat_steel, export_col, 0.005, bevel_segments=1))
    for sx in (-0.19, 0.0, 0.19):
        parts.append(mp.create_part(f"ClampStud_{sx:.2f}", mp.bm_box((sx, -0.14, 0.072), (0.036, 0.075, 0.118)), mat_iron, export_col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"ClampRivet_{sx:.2f}", mp.bm_cylinder((sx, -0.14, 0.146), 0.018, 0.012, 8, "Z"), mat_copper, export_col, 0.0, smooth=True))

    # Diagonal top loose forged angle bracket resting on top of the rods (+22 deg yaw)
    parts.append(mp.create_part("TopCornerBracket", mp.bm_box((0.0, 0.12, 0.126), (0.34, 0.095, 0.024), rot_deg=(0.0, 0.0, 22.0)), mat_brass, export_col, 0.005, bevel_segments=1))
    for lx in (-0.11, 0.11):
        px = lx * math.cos(math.radians(22.0))
        py = 0.12 + lx * math.sin(math.radians(22.0))
        parts.append(mp.create_part(f"BracketBolt_{lx:.2f}", mp.bm_cylinder((px, py, 0.144), 0.016, 0.014, 6, "Z"), mat_copper, export_col, 0.002, bevel_segments=1))

    _ground_parts_to_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IronFittings",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_IronFittings_01", (0.0, 0.01, 0.085), (0.46, 0.90, 0.17))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.96, -1.04, 0.78)),
        target=Vector((0.0, 0.02, 0.075)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_IronFittings.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronFittings.fbx",
        icon_256=ICON_DIR / "T_Icon_IronFittings_256.png",
        icon_512=ICON_DIR / "T_Icon_IronFittings_512.png",
        cam_lens=54.0,
        texels_per_meter=1.8,
    )
    return 0


def main() -> int:
    for builder in (
        build_timber_planks,
        build_cut_stone,
        build_wrought_iron_ingot,
        build_wrought_iron_plate,
        build_iron_fittings,
    ):
        rc = builder()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
