#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 3 Resources & Items + UI Icons:
  - SM_FF_SpringWaterFlask   (T_Icon_SpringWater_{256,512} for Desc_Water)
  - SM_FF_HighPressureSteam  (T_Icon_HighPressureSteam_{256,512} for UDesc_FF_Steam RF_GAS)
  - SM_FF_BrassIngot         (UDesc_FF_BrassIngot)
  - SM_FF_BoilerPlate        (UDesc_FF_BoilerPlate)
  - SM_FF_BrassTubing        (Desc_SteelPipe — Copper & Brass Tubing)
  - SM_FF_CrucibleSteelIngot (Desc_SteelIngot)
  - SM_FF_SteelGirder        (Desc_SteelPlate)

Note: Deep Anthracite Coal (Desc_Coal -> SM_FF_AnthraciteCoal / T_Icon_AnthraciteCoal)
was already authored in build_t2_items_pack.py and wired in Tier 2.

All models are XY-centered at (0,0), grounded cleanly at Z=0.00m, <= 5,000 tris each,
reuse existing shared M_FF_* materials (0 new ShaderMaps), and export .blend + .fbx +
256/512 UI icons + 3-angle QA strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t3_items_pack.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
QA_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 245.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 120.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 185.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    return export_col, mats


def _finalize_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.55,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector((0.0, 0.0, target_z)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=QA_T3_DIR / f"QA_{name}.png",
    )


def _bm_ingot_bar(
    bottom_len: float,
    bottom_wid: float,
    top_len: float,
    top_wid: float,
    height: float,
    center_z: float = 0.0,
) -> bmesh.types.BMesh:
    """Build a chamfered trapezoidal cast bullion bar."""
    bm = bmesh.new()
    bx, by = bottom_len * 0.5, bottom_wid * 0.5
    tx, ty = top_len * 0.5, top_wid * 0.5
    z0, z1 = center_z, center_z + height
    v_bot = [
        bm.verts.new((-bx, -by, z0)),
        bm.verts.new((bx, -by, z0)),
        bm.verts.new((bx, by, z0)),
        bm.verts.new((-bx, by, z0)),
    ]
    v_top = [
        bm.verts.new((-tx, -ty, z1)),
        bm.verts.new((tx, -ty, z1)),
        bm.verts.new((tx, ty, z1)),
        bm.verts.new((-tx, ty, z1)),
    ]
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for i in range(4):
        jn = (i + 1) % 4
        bm.faces.new((v_bot[i], v_bot[jn], v_top[jn], v_top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_curved_shell_plate(
    radius: float,
    thickness: float,
    arc_deg: float,
    length_x: float,
    n_arc: int = 12,
) -> bmesh.types.BMesh:
    """Create a thick curved cylindrical-arc boiler shell segment arching up in +Z."""
    bm = bmesh.new()
    half_arc = math.radians(arc_deg * 0.5)
    hx = length_x * 0.5
    r_in = radius
    r_out = radius + thickness

    # Create two end-rings of quads (at -hx and +hx) along the upper arc centered on Z-axis
    rings_front = []
    rings_back = []
    for i in range(n_arc + 1):
        ang = -half_arc + (2.0 * half_arc * i / float(n_arc))
        sy = math.sin(ang)
        cz = math.cos(ang)
        v_fi = bm.verts.new((-hx, r_in * sy, r_in * cz - r_in * math.cos(half_arc)))
        v_fo = bm.verts.new((-hx, r_out * sy, r_out * cz - r_in * math.cos(half_arc)))
        v_bi = bm.verts.new((hx, r_in * sy, r_in * cz - r_in * math.cos(half_arc)))
        v_bo = bm.verts.new((hx, r_out * sy, r_out * cz - r_in * math.cos(half_arc)))
        rings_front.append((v_fi, v_fo))
        rings_back.append((v_bi, v_bo))

    for i in range(n_arc):
        fi0, fo0 = rings_front[i]
        fi1, fo1 = rings_front[i + 1]
        bi0, bo0 = rings_back[i]
        bi1, bo1 = rings_back[i + 1]
        bm.faces.new((fo0, fo1, bo1, bo0))  # outer convex
        bm.faces.new((bi0, bi1, fi1, fi0))  # inner concave
        bm.faces.new((fi0, fo0, fo1, fi1))  # -X end wall
        bm.faces.new((bi1, bo1, bo0, bi0))  # +X end wall

    # Side edge caps
    bm.faces.new((rings_front[0][0], rings_back[0][0], rings_back[0][1], rings_front[0][1]))
    bm.faces.new((rings_front[-1][1], rings_back[-1][1], rings_back[-1][0], rings_front[-1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_sphere(center: tuple[float, float, float], radius: float, segs: int = 12, rings: int = 8) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_icopuff(center: tuple[float, float, float], radius: float, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal(Vector((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0)))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_curved_handle(pts: list[tuple[float, float, float]], rad_y: float = 0.015, rad_r: float = 0.016) -> bmesh.types.BMesh:
    """Extrude a smooth continuous rectangular-chamfered loop handle along XZ curve points."""
    bm = bmesh.new()
    vecs = [Vector(p) for p in pts]
    rings = []
    for idx, p in enumerate(vecs):
        if idx == 0:
            tangent = (vecs[1] - vecs[0]).normalized()
        elif idx == len(vecs) - 1:
            tangent = (vecs[-1] - vecs[-2]).normalized()
        else:
            tangent = (vecs[idx + 1] - vecs[idx - 1]).normalized()
        side_y = Vector((0.0, 1.0, 0.0))
        normal_r = tangent.cross(side_y).normalized()
        ring = [
            bm.verts.new(p - normal_r * rad_r - side_y * rad_y),
            bm.verts.new(p + normal_r * rad_r - side_y * rad_y),
            bm.verts.new(p + normal_r * rad_r + side_y * rad_y),
            bm.verts.new(p - normal_r * rad_r + side_y * rad_y),
        ]
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_spring_water_flask() -> None:
    """Riveted silver-pewter & brass spring-water ewer flask (Desc_Water UI icon)."""
    col, mats = _setup_item_scene()
    pewter = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Stepped brass pedestal foot & swelling pewter-steel flask body
    parts.append(mp.create_part("Water_BaseFoot", mp.bm_cylinder((0.0, 0.0, 0.024), 0.145, 0.048, 18, "Z", radius2=0.125), brass, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_LowerBody", mp.bm_cylinder((0.0, 0.0, 0.115), 0.125, 0.140, 18, "Z", radius2=0.185), pewter, col, 0.008, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_UpperShoulder", mp.bm_cylinder((0.0, 0.0, 0.255), 0.185, 0.145, 18, "Z", radius2=0.088), pewter, col, 0.008, bevel_segments=1, sharp_angle_deg=55.0))

    # Belted brass equatorial band + copper rivets + leather waist sling
    parts.append(mp.create_part("Water_BellyRing", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.194, 0.178, 0.036, 18, "Z"), brass, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_LeatherStrap", mp.bm_tube_ring((0.0, 0.0, 0.148), 0.172, 0.158, 0.022, 18, "Z"), leather, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        parts.append(mp.create_part(f"Water_Rivet_{k}", _bm_sphere((0.194 * math.cos(th), 0.194 * math.sin(th), 0.185), 0.011, 8, 6), copper, col, 0.0, sharp_angle_deg=180.0))

    # Hammered copper neck collar, flared lip, spout & turned oak bung stopper
    parts.append(mp.create_part("Water_Neck", mp.bm_cylinder((0.0, 0.0, 0.352), 0.072, 0.068, 16, "Z", radius2=0.080), brass, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_LipRing", mp.bm_tube_ring((0.0, 0.0, 0.392), 0.092, 0.066, 0.024, 16, "Z"), brass, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_Spout", mp.bm_beam((0.060, 0.0, 0.362), (0.158, 0.0, 0.422), 0.044, 0.052), pewter, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Water_Cork", mp.bm_cylinder((0.0, 0.0, 0.420), 0.056, 0.055, 14, "Z", radius2=0.064), oak, col, 0.006, bevel_segments=1))

    # Smooth continuous forged-iron bail handle & front pewter-and-brass medallion boss
    handle_pts = [
        (-0.072, 0.0, 0.365),
        (-0.145, 0.0, 0.362),
        (-0.198, 0.0, 0.320),
        (-0.214, 0.0, 0.252),
        (-0.196, 0.0, 0.195),
        (-0.172, 0.0, 0.185),
    ]
    parts.append(mp.create_part("Water_Handle", _bm_curved_handle(handle_pts, rad_y=0.014, rad_r=0.015), iron, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Water_DropBoss", mp.bm_cylinder((0.182, 0.0, 0.185), 0.056, 0.026, 14, "X"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Water_DropGem", _bm_icopuff((0.194, 0.0, 0.185), 0.036, (0.75, 1.0, 1.15)), copper, col, 0.0, sharp_angle_deg=180.0))

    _finalize_item("SM_FF_SpringWaterFlask", parts, col, brass, "T_Icon_SpringWater", (0.86, -0.88, 0.66), 0.21, cam_lens=54.0)


def _make_studio_steam_vapor_material() -> bpy.types.Material:
    """Create a smooth warm-white studio-only vapor material for 2D steam UI icon renders."""
    mat = bpy.data.materials.get("M_FF_StudioSteamVapor") or bpy.data.materials.new("M_FF_StudioSteamVapor")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (0.93, 0.95, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_high_pressure_steam() -> None:
    """Pressurized brass/copper manifold + Bourdon dial + sculpted warm-white steam plumes (UDesc_FF_Steam)."""
    col, mats = _setup_item_scene()
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    vapor = _make_studio_steam_vapor_material()
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Horizontal copper pressure header drum + wrought-iron cradle + bolted brass flanges
    parts.append(mp.create_part("Steam_Cradle", mp.bm_box((0.0, 0.0, 0.045), (0.34, 0.22, 0.065)), iron, col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("Steam_Drum", mp.bm_cylinder((0.0, 0.0, 0.135), 0.105, 0.36, 16, "X"), copper, col, 0.006, bevel_segments=1, sharp_angle_deg=55.0))
    for sx in (-0.185, 0.185):
        parts.append(mp.create_part(f"Steam_Flange_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.135), 0.128, 0.062, 0.036, 16, "X"), brass, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))

    # Top exhaust nozzle & vertical brass pressure gauge stem + glowing dial + needle
    parts.append(mp.create_part("Steam_Nozzle", mp.bm_cylinder((-0.055, 0.0, 0.265), 0.056, 0.10, 14, "Z", radius2=0.068), brass, col, 0.004, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Steam_NozzleLip", mp.bm_tube_ring((-0.055, 0.0, 0.315), 0.082, 0.052, 0.022, 16, "Z"), brass, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))

    # Pressure gauge mounted front-right on the header
    parts.append(mp.create_part("Steam_GaugeStem", mp.bm_cylinder((0.105, -0.02, 0.245), 0.022, 0.085, 10, "Z"), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Steam_GaugeCase", mp.bm_cylinder((0.105, -0.02, 0.320), 0.082, 0.044, 18, "Y"), brass, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Steam_GaugeDial", mp.bm_cylinder((0.105, -0.040, 0.320), 0.064, 0.012, 18, "Y"), ember, col, 0.002, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Steam_GaugeNeedle", mp.bm_box((0.120, -0.048, 0.334), (0.048, 0.008, 0.012), (0.0, -35.0, 0.0)), iron, col, 0.0))

    # Side copper valve hand-wheel on front of drum
    parts.append(mp.create_part("Steam_ValveStem", mp.bm_cylinder((0.02, -0.115, 0.135), 0.018, 0.065, 10, "Y"), brass, col, 0.002))
    parts.append(mp.create_part("Steam_ValveWheel", mp.bm_tube_ring((0.02, -0.150, 0.135), 0.068, 0.050, 0.018, 16, "Y"), copper, col, 0.003, bevel_segments=1, sharp_angle_deg=55.0))
    for rdeg in (0.0, 90.0):
        parts.append(mp.create_part(f"Steam_ValveSpoke_{rdeg:.0f}", mp.bm_box((0.02, -0.150, 0.135), (0.118 if rdeg == 0.0 else 0.014, 0.014, 0.014 if rdeg == 0.0 else 0.118)), copper, col, 0.0))

    # Sculptural icosphere steam cloud puffs (uniform UVs with 180-deg smoothing -> zero polar grid lines!)
    puffs = [
        ((-0.055, 0.00, 0.355), 0.062, (1.0, 1.0, 1.1)),
        ((-0.075, -0.02, 0.415), 0.082, (1.05, 1.0, 0.95)),
        ((-0.025, 0.02, 0.445), 0.072, (1.0, 1.0, 1.0)),
        ((-0.095, 0.01, 0.485), 0.098, (1.08, 1.0, 0.92)),
        ((-0.045, -0.01, 0.525), 0.088, (1.0, 1.05, 0.96)),
        ((-0.115, -0.02, 0.555), 0.074, (1.0, 1.0, 1.0)),
        ((-0.015, 0.03, 0.565), 0.065, (1.0, 1.0, 1.0)),
    ]
    for i, (c, rad, scl) in enumerate(puffs):
        parts.append(mp.create_part(f"Steam_Plume_{i}", _bm_icopuff(c, rad, scl), vapor, col, 0.0, sharp_angle_deg=180.0))

    _finalize_item("SM_FF_HighPressureSteam", parts, col, brass, "T_Icon_HighPressureSteam", (0.94, -0.96, 0.72), 0.28, cam_lens=50.0, texels_per_meter=0.45)


def build_brass_ingot() -> None:
    """Cast chamfered medieval guild Brass Ingot bar (UDesc_FF_BrassIngot)."""
    col, mats = _setup_item_scene()
    brass, copper, iron = mats["M_FF_Brass"], mats["M_FF_Copper"], mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # Primary trapezoid cast bar + twin lower cast ribs + recessed copper assay stamp & brass crest
    parts.append(mp.create_part("Brass_MainBar", _bm_ingot_bar(0.56, 0.28, 0.44, 0.19, 0.145, 0.0), brass, col, 0.010, bevel_segments=1))
    for sx in (-0.18, 0.18):
        parts.append(mp.create_part(f"Brass_Rib_{sx:.2f}", mp.bm_box((sx, 0.0, 0.146), (0.045, 0.165, 0.016)), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Brass_CrestPlate", mp.bm_box((0.0, 0.0, 0.148), (0.18, 0.115, 0.016)), copper, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Brass_CrestRing", mp.bm_tube_ring((0.0, 0.0, 0.158), 0.045, 0.024, 0.014, 14, "Z"), brass, col, 0.003, bevel_segments=1))
    # Forged iron pouring handle lug at both ends
    for sx in (-0.28, 0.28):
        parts.append(mp.create_part(f"Brass_EndLug_{sx:.2f}", mp.bm_box((sx, 0.0, 0.042), (0.048, 0.120, 0.042)), iron, col, 0.005, bevel_segments=1))

    _finalize_item("SM_FF_BrassIngot", parts, col, brass, "T_Icon_BrassIngot", (0.98, -1.02, 0.80), 0.08)


def build_boiler_plate() -> None:
    """Heavy curved brass & wrought-iron Riveted Boiler Plate (UDesc_FF_BoilerPlate)."""
    col, mats = _setup_item_scene()
    brass, iron, copper = mats["M_FF_Brass"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # Curved brass outer hull arc + dark iron backing lip & bolted end flanges
    parts.append(mp.create_part("BoilerPlate_Shell", _bm_curved_shell_plate(0.46, 0.042, 68.0, 0.56, n_arc=12), brass, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("BoilerPlate_IronFrame", _bm_curved_shell_plate(0.452, 0.014, 72.0, 0.60, n_arc=12), iron, col, 0.003, bevel_segments=1))

    # Central iron strap + oval pressure-hatch inspection boss + perimeter copper/iron rivets
    parts.append(mp.create_part("BoilerPlate_CenterBand", _bm_curved_shell_plate(0.498, 0.018, 66.0, 0.09, n_arc=10), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BoilerPlate_HatchRing", mp.bm_tube_ring((0.0, 0.0, 0.118), 0.095, 0.056, 0.030, 14, "Z"), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("BoilerPlate_HatchCap", mp.bm_cylinder((0.0, 0.0, 0.120), 0.054, 0.026, 12, "Z"), brass, col, 0.004, bevel_segments=1))

    # Curved perimeter rivet rows along both X edges of the arc
    r_riv = 0.506
    z_off = 0.46 * math.cos(math.radians(34.0))
    for ex in (-0.23, 0.0, 0.23):
        for ang_deg in (-26.0, -13.0, 0.0, 13.0, 26.0):
            if ex == 0.0 and abs(ang_deg) < 16.0:
                continue
            ang = math.radians(ang_deg)
            ry = r_riv * math.sin(ang)
            rz = r_riv * math.cos(ang) - z_off
            parts.append(mp.create_part(f"BoilerPlate_Riv_{ex:.2f}_{ang_deg:.0f}", _bm_sphere((ex, ry, rz), 0.013, 8, 6), copper, col, 0.0))

    _finalize_item("SM_FF_BoilerPlate", parts, col, brass, "T_Icon_BoilerPlate", (1.06, -1.06, 0.86), 0.08)


def build_brass_tubing() -> None:
    """Bundled Copper & Brass Tubing pipes bound in iron straps (Desc_SteelPipe)."""
    col, mats = _setup_item_scene()
    copper, brass, iron = mats["M_FF_Copper"], mats["M_FF_Brass"], mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # 3 bundled hollow copper pipes (2 lower, 1 nestled upper) with bolted brass end flanges
    pipe_specs = [
        (0.0, -0.105, 0.092, 0.62),
        (0.0, 0.105, 0.092, 0.62),
        (0.0, 0.000, 0.245, 0.60),
    ]
    for idx, (px, py, pz, ln) in enumerate(pipe_specs):
        parts.append(mp.create_part(f"Tubing_Pipe_{idx}", mp.bm_tube_ring((px, py, pz), 0.084, 0.058, ln, 14, "X"), copper, col, 0.003, bevel_segments=1))
        for end_s in (-1.0, 1.0):
            fx = px + end_s * (ln * 0.5 - 0.022)
            parts.append(mp.create_part(f"Tubing_Flange_{idx}_{end_s}", mp.bm_tube_ring((fx, py, pz), 0.104, 0.060, 0.036, 14, "X"), brass, col, 0.004, bevel_segments=1))

    # Twin wrought-iron cradle clamp bands binding the 3-pipe bundle cleanly
    for bx in (-0.135, 0.135):
        parts.append(mp.create_part(f"Tubing_StrapL_{bx:.2f}", mp.bm_box((bx, 0.0, 0.092), (0.048, 0.425, 0.195)), iron, col, 0.005, bevel_segments=1))
        parts.append(mp.create_part(f"Tubing_StrapT_{bx:.2f}", mp.bm_box((bx, 0.0, 0.235), (0.048, 0.215, 0.165)), iron, col, 0.005, bevel_segments=1))
        parts.append(mp.create_part(f"Tubing_BoltTop_{bx:.2f}", mp.bm_cylinder((bx, 0.0, 0.324), 0.018, 0.022, 6, "Z"), brass, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_BrassTubing", parts, col, copper, "T_Icon_BrassTubing", (1.16, -1.16, 0.92), 0.15)


def build_crucible_steel_ingot() -> None:
    """Dark gleaming forged Crucible Steel Ingot billet with fuller channel & ember mark (Desc_SteelIngot)."""
    col, mats = _setup_item_scene()
    steel, iron, brass, ember = mats["M_FF_MithrilSteel"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Twin dark wrought-iron base cradle bars + precision chamfered forged steel billet
    for sx in (-0.19, 0.19):
        parts.append(mp.create_part(f"Steel_Skid_{sx:.2f}", mp.bm_box((sx, 0.0, 0.015), (0.065, 0.255, 0.030)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Steel_BilletCore", _bm_ingot_bar(0.60, 0.24, 0.48, 0.175, 0.135, 0.025), steel, col, 0.009, bevel_segments=1))

    # Twin raised outer bevel rails creating a recessed center fuller channel + warm forge stamp
    for sy in (-0.064, 0.064):
        parts.append(mp.create_part(f"Steel_Rail_{sy:.2f}", mp.bm_box((0.0, sy, 0.162), (0.44, 0.036, 0.020)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Steel_StampCollar", mp.bm_box((-0.12, 0.0, 0.162), (0.095, 0.088, 0.022)), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Steel_ForgeEmber", mp.bm_box((-0.12, 0.0, 0.168), (0.055, 0.048, 0.018)), ember, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_CrucibleSteelIngot", parts, col, steel, "T_Icon_CrucibleSteelIngot", (0.98, -1.02, 0.80), 0.09)


def build_steel_girder() -> None:
    """Riveted heavy steampunk I-beam Steel Girder with web gussets & end splice plates (Desc_SteelPlate)."""
    col, mats = _setup_item_scene()
    iron, steel, brass = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Wide-flange I-beam rotated cleanly in horizontal X span (0.66m x 0.26m x 0.22m)
    parts.append(mp.create_part("Girder_BottomFlange", mp.bm_box((0.0, 0.0, 0.024), (0.64, 0.24, 0.044)), iron, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Girder_TopFlange", mp.bm_box((0.0, 0.0, 0.204), (0.64, 0.24, 0.044)), iron, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Girder_CenterWeb", mp.bm_box((0.0, 0.0, 0.114), (0.60, 0.042, 0.165)), steel, col, 0.004, bevel_segments=1))

    # Diagonal stiffening ribs on both sides + bolted steel end splice plates + brass rivets
    for gx in (-0.17, 0.0, 0.17):
        parts.append(mp.create_part(f"Girder_WebStiff_{gx:.2f}", mp.bm_box((gx, 0.0, 0.114), (0.036, 0.205, 0.145)), iron, col, 0.004, bevel_segments=1))
    for ex in (-0.315, 0.315):
        parts.append(mp.create_part(f"Girder_EndPlate_{ex:.2f}", mp.bm_box((ex, 0.0, 0.114), (0.032, 0.256, 0.226)), steel, col, 0.005, bevel_segments=1))
        for sy in (-0.082, 0.082):
            for sz in (0.056, 0.172):
                parts.append(mp.create_part(f"Girder_EndBolt_{ex:.2f}_{sy:.2f}_{sz:.2f}", mp.bm_cylinder((ex + (0.018 if ex > 0 else -0.018), sy, sz), 0.014, 0.018, 6, "X"), brass, col, 0.0))

    for rx in (-0.23, -0.085, 0.085, 0.23):
        for ry in (-0.085, 0.085):
            parts.append(mp.create_part(f"Girder_TopRivet_{rx:.2f}_{ry:.2f}", mp.bm_cylinder((rx, ry, 0.228), 0.013, 0.016, 6, "Z"), steel, col, 0.0))

    _finalize_item("SM_FF_SteelGirder", parts, col, steel, "T_Icon_SteelGirder", (1.14, -1.14, 0.90), 0.11)


def build_spire_framing_truss() -> None:
    """Crucible-steel lattice truss cube encasing a dressed-stone keystone & brass collars (Desc_SpaceElevatorPart_2)."""
    col, mats = _setup_item_scene()
    steel = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    stone = mats["M_FF_DressedStoneWall"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    h = 0.22
    z_mid = h + 0.035
    # Perimeter Crucible Steel structural cube girders (posts + rails)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Truss_Post_{sx}_{sy}", mp.bm_box((sx * h, sy * h, z_mid), (0.062, 0.062, h * 2.0 + 0.04)), steel, col, 0.006, bevel_segments=1))
    for sz in (-1.0, 1.0):
        zz = z_mid + sz * h
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Truss_RailX_{sz}_{sy}", mp.bm_box((0.0, sy * h, zz), (h * 2.0 + 0.04, 0.060, 0.060)), steel, col, 0.005, bevel_segments=1))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"Truss_RailY_{sz}_{sx}", mp.bm_box((sx * h, 0.0, zz), (0.060, h * 2.0 + 0.04, 0.060)), steel, col, 0.005, bevel_segments=1))

    # 8 riveted wrought-iron corner gusset shoes + top/bottom/side diagonal steel X-bracing
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                parts.append(
                    mp.create_part(
                        f"Truss_Gusset_{sx}_{sy}_{sz}",
                        mp.bm_box((sx * h, sy * h, z_mid + sz * h), (0.088, 0.088, 0.088)),
                        iron,
                        col,
                        0.006,
                        bevel_segments=1,
                    )
                )

    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Truss_DiagY1_{sy}", mp.bm_beam((-h + 0.02, sy * h, 0.055), (h - 0.02, sy * h, h * 2.0 + 0.015), 0.036, 0.036), steel, col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"Truss_DiagY2_{sy}", mp.bm_beam((-h + 0.02, sy * h, h * 2.0 + 0.015), (h - 0.02, sy * h, 0.055), 0.036, 0.036), steel, col, 0.004, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Truss_DiagX1_{sx}", mp.bm_beam((sx * h, -h + 0.02, 0.055), (sx * h, h - 0.02, h * 2.0 + 0.015), 0.036, 0.036), steel, col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"Truss_DiagX2_{sx}", mp.bm_beam((sx * h, -h + 0.02, h * 2.0 + 0.015), (sx * h, h - 0.02, 0.055), 0.036, 0.036), steel, col, 0.004, bevel_segments=1))

    # Anchored inner dressed-stone keystone core + intersecting wrought-iron carrier struts + brass collars
    parts.append(mp.create_part("Truss_CarrierX", mp.bm_box((0.0, 0.0, z_mid), (h * 1.9, 0.052, 0.052)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Truss_CarrierY", mp.bm_box((0.0, 0.0, z_mid), (0.052, h * 1.9, 0.052)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Truss_CarrierZ", mp.bm_box((0.0, 0.0, z_mid), (0.052, 0.052, h * 1.9)), iron, col, 0.004, bevel_segments=1))

    parts.append(mp.create_part("Truss_StoneCore", mp.bm_cylinder((0.0, 0.0, z_mid), 0.135, 0.215, 8, "Z", radius2=0.115), stone, col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("Truss_BrassBeltZ", mp.bm_tube_ring((0.0, 0.0, z_mid), 0.148, 0.118, 0.038, 12, "Z"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Truss_BrassRingFront", mp.bm_tube_ring((0.0, -h, z_mid), 0.072, 0.044, 0.048, 12, "Y"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Truss_BrassRingSide", mp.bm_tube_ring((h, 0.0, z_mid), 0.072, 0.044, 0.048, 12, "X"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Truss_HoistBoss", mp.bm_cylinder((0.0, 0.0, z_mid + h + 0.030), 0.058, 0.032, 12, "Z"), brass, col, 0.004, bevel_segments=1))

    _finalize_item("SM_FF_SpireFramingTruss", parts, col, steel, "T_Icon_SpireFramingTruss", (1.28, -1.28, 0.98), z_mid)


def main() -> int:
    build_spring_water_flask()
    build_high_pressure_steam()
    build_brass_ingot()
    build_boiler_plate()
    build_brass_tubing()
    build_crucible_steel_ingot()
    build_steel_girder()
    build_spire_framing_truss()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
