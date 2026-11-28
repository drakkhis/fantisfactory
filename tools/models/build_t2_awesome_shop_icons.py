#!/usr/bin/env python3
"""
Render Tier 0-3 AWESOME Shop (Guild Quartermaster Stall) UI icons & chrome banner:
  - 8 Foundations pack icons (T_Icon_Shop_QuarterPipe .. QuarterPipeExt)
  - 8 Walls pack icons (T_Icon_Shop_ConveyorWall .. WindowedWall)
  - 5 Shop category tab icons (T_Icon_Shop_Cat_Architecture .. Curios)
  - 1 4:1 header logo banner (T_Icon_Shop_GuildCrestBanner.png, 512x128)
  - 1 contact sheet QA image (build/qa/QA_AwesomeShop_Icons.png)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_awesome_shop_icons.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier02" / "icons" / "shop"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes" / "shop"
QA_CONTACT_SHEET = REPO_ROOT / "build" / "qa" / "QA_AwesomeShop_Icons.png"


def _build_dx_pbr_material(name: str, bc: Path, nx: Path, orm: Path) -> bpy.types.Material:
    for p in (bc, nx, orm):
        if not p.exists():
            raise FileNotFoundError(f"Missing texture for {name}: {p}")

    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 260)
    tex_bc.image = toolkit._load_image(bc, "sRGB")
    nt.links.new(tc.outputs["UV"], tex_bc.inputs["Vector"])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.location = (-560, -20)
    tex_orm.image = toolkit._load_image(orm, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_orm.inputs["Vector"])

    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    sep_orm.location = (-260, -20)
    nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nx = nt.nodes.new("ShaderNodeTexImage")
    tex_nx.location = (-560, -320)
    tex_nx.image = toolkit._load_image(nx, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_nx.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -320)
    nt.links.new(tex_nx.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-120, -340)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])

    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -320)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])

    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (60, -140)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_leaded_glass_material() -> bpy.types.Material:
    mat = bpy.data.materials.get("M_Icon_LeadedGlass") or bpy.data.materials.new("M_Icon_LeadedGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)
    bsdf.inputs["Base Color"].default_value = (0.38, 0.34, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.95, 0.62, 0.22, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.55
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_soft_ember_material() -> bpy.types.Material:
    mat = bpy.data.materials.get("M_Icon_WarmAle") or bpy.data.materials.new("M_Icon_WarmAle")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)
    bsdf.inputs["Base Color"].default_value = (0.68, 0.34, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.95, 0.45, 0.08, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ensure_shop_materials() -> dict[str, bpy.types.Material]:
    mats = mp.ensure_t2_materials()
    mats["M_FF_TimberFoundation"] = _build_dx_pbr_material(
        "M_FF_TimberFoundation",
        TEX_DIR / "timber_foundation" / "T_FF_TimberFoundation_BaseColor.png",
        TEX_DIR / "timber_foundation" / "T_FF_TimberFoundation_NormalDX.png",
        TEX_DIR / "timber_foundation" / "T_FF_TimberFoundation_ORM.png",
    )
    mats["M_FF_TimberWall"] = _build_dx_pbr_material(
        "M_FF_TimberWall",
        TEX_DIR / "timber_wall" / "T_FF_TimberWall_BaseColor.png",
        TEX_DIR / "timber_wall" / "T_FF_TimberWall_NormalDX.png",
        TEX_DIR / "timber_wall" / "T_FF_TimberWall_ORM.png",
    )
    mats["M_Icon_LeadedGlass"] = _build_leaded_glass_material()
    mats["M_Icon_WarmAle"] = _build_soft_ember_material()
    return mats


def _apply_box_uv(mesh: bpy.types.Mesh, scale: float = 0.25) -> None:
    mp.apply_box_uv(mesh, texels_per_meter=scale, strip_tag=True)


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.03,
    uv_scale: float = 0.25,
    bevel_segments: int = 2,
    sharp_deg: float = 40.0,
) -> bpy.types.Object:
    obj = mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        smooth=True,
        bevel_segments=bevel_segments,
        sharp_angle_deg=sharp_deg,
    )
    _apply_box_uv(obj.data, scale=uv_scale)
    mp.apply_weighted_normals(obj)
    return obj


def _setup_studio(target: Vector, cam_loc: Vector, lens: float = 42.0, scale_light: float = 1.0) -> None:
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in [
        ("Studio_Key_Light", Vector((10.5 * scale_light, -10.5 * scale_light, 13.0 * scale_light)), 4200.0 * (scale_light ** 1.4), 6.0 * scale_light),
        ("Studio_Fill_Light", Vector((-10.0 * scale_light, -7.5 * scale_light, 8.5 * scale_light)), 1900.0 * (scale_light ** 1.4), 8.0 * scale_light),
        ("Studio_Rim_Light", Vector((-7.5 * scale_light, 11.5 * scale_light, 11.0 * scale_light)), 2500.0 * (scale_light ** 1.4), 5.5 * scale_light),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)


def _finalize_and_render(icon_name: str, blend_name: str) -> Path:
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    bp = SCRATCH_BLEND_DIR / f"{blend_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    out_256 = ICON_DIR / f"{icon_name}_256.png"
    out_512 = ICON_DIR / f"{icon_name}_512.png"
    toolkit.cmd_render_icon(bp, out_256, out_512)
    return out_512


def _new_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_shop_materials()
    return col, mats


def _bm_extruded_profile_y(pts_xz: list[tuple[float, float]], y0: float = -4.0, y1: float = 4.0) -> bmesh.types.BMesh:
    """Create a solid prism by extruding an ordered polygon in the XZ plane across [y0, y1]."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    back = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_hull(pts: list[tuple[float, float, float]]) -> bmesh.types.BMesh:
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=list(bm.verts))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# 8 Foundations Icons
# ---------------------------------------------------------------------------

def render_quarter_pipe() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Concave quarter-vault block: back X=-4, base Z=0, sweeping curve from X=-1.5,Z=4 down to X=4,Z=0.32
    pts_xz: list[tuple[float, float]] = [(-4.0, 0.0), (4.0, 0.0), (4.0, 0.34)]
    segs = 18
    for i in range(segs + 1):
        t = i / segs
        # Quarter-circle centered at (+4.0, +4.0) with rx=5.5, rz=3.66
        ang = -math.pi * 0.5 - t * (math.pi * 0.5)
        x = 4.0 + 5.5 * math.cos(ang)
        z = 4.0 + 3.66 * math.sin(ang)
        pts_xz.append((x, z))
    pts_xz.append((-4.0, 4.0))

    _part("QP_Body", _bm_extruded_profile_y(pts_xz, -4.0, 4.0), timber, col, bevel=0.04, uv_scale=0.25, bevel_segments=1)
    # Iron corner back posts, front toe iron shoes, and arched edge straps
    for sy in (-1.0, 1.0):
        _part(f"QP_BackPost_{sy}", mp.bm_box((-3.88, sy * 3.88, 2.0), (0.34, 0.34, 3.92)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
        _part(f"QP_FrontShoe_{sy}", mp.bm_box((3.88, sy * 3.88, 0.20), (0.32, 0.32, 0.42)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)
    # Iron curb lip along the top rear ledge
    _part("QP_TopIronCap", mp.bm_box((-3.86, 0.0, 3.92), (0.36, 7.6, 0.24)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
    _part("QP_ToeIronBar", mp.bm_box((3.90, 0.0, 0.22), (0.28, 7.6, 0.28)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 1.55)), Vector((11.5, -11.5, 9.2)), lens=42.0)
    return "Quarter Pipes Pack", _finalize_and_render("T_Icon_Shop_QuarterPipe", "Icon_Shop_QuarterPipe")


def render_corner_ramp() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Corner ramp: base [-4..4]^2 at Z=0..0.22, single peak corner at (-4, +4, 4.0)
    bm = _bm_hull([
        (-4.0, -4.0, 0.0), (4.0, -4.0, 0.0), (4.0, 4.0, 0.0), (-4.0, 4.0, 0.0),
        (-4.0, -4.0, 0.22), (4.0, -4.0, 0.22), (4.0, 4.0, 0.22), (-4.0, 4.0, 4.0),
    ])
    _part("CRamp_Body", bm, timber, col, bevel=0.04, uv_scale=0.25, bevel_segments=1)
    # Iron corner shoes on the 3 low corners + tall iron pier at peak + diagonal spine strap
    _part("CRamp_PeakPost", mp.bm_box((-3.88, 3.88, 2.02), (0.34, 0.34, 3.94)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
    for lx, ly in ((3.88, -3.88), (3.88, 3.88), (-3.88, -3.88)):
        _part(f"CRamp_Shoe_{lx}_{ly}", mp.bm_box((lx, ly, 0.16), (0.34, 0.34, 0.32)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)
    _part("CRamp_RidgeStrap", mp.bm_beam((-3.85, 3.85, 3.96), (3.85, -3.85, 0.20), 0.22, 0.16), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 1.35)), Vector((11.5, -11.5, 9.2)), lens=42.0)
    return "Corner Ramp Pack", _finalize_and_render("T_Icon_Shop_CornerRamp", "Icon_Shop_CornerRamp")


def render_double_ramp() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Symmetrical cantilevered double-wedge: vertical back X=-4 (Z=0..4), horizontal prow X=+4 (Z=1.82..2.18)
    pts_xz = [(-4.0, 0.0), (4.0, 1.82), (4.0, 2.18), (-4.0, 4.0)]
    _part("DRamp_Body", _bm_extruded_profile_y(pts_xz, -4.0, 4.0), timber, col, bevel=0.05, uv_scale=0.25, bevel_segments=1)
    _part("DRamp_ProwCap", mp.bm_box((3.92, 0.0, 2.0), (0.34, 7.88, 0.42)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
    for sy in (-1.0, 1.0):
        _part(f"DRamp_RearPost_{sy}", mp.bm_box((-3.88, sy * 3.88, 2.0), (0.36, 0.36, 3.92)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
        _part(f"DRamp_CheekStrapTop_{sy}", mp.bm_beam((-3.88, sy * 3.96, 3.90), (3.88, sy * 3.96, 2.12), 0.16, 0.18), iron, col, bevel=0.01, uv_scale=0.45, bevel_segments=1)
        _part(f"DRamp_CheekStrapBot_{sy}", mp.bm_beam((-3.88, sy * 3.96, 0.10), (3.88, sy * 3.96, 1.88), 0.16, 0.18), iron, col, bevel=0.01, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((11.6, -11.6, 5.2)), lens=42.0)
    return "Double Ramp Set", _finalize_and_render("T_Icon_Shop_DoubleRamp", "Icon_Shop_DoubleRamp")


def render_foundation_stairs() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]
    oak, stone = mats["M_FF_WarmOak"], mats["M_FF_DressedStone"]

    steps = 8
    dx = 8.0 / steps
    dz = 4.0 / steps
    for i in range(steps):
        # i=0 is top step at X=-3.5..; i=7 is bottom step at X=+3.5..
        x_center = -4.0 + (i + 0.5) * dx
        h = 4.0 - i * dz
        _part(f"Stair_Block_{i}", mp.bm_box((x_center, 0.0, h * 0.5), (dx - 0.02, 7.64, h)), stone if i % 2 == 1 else timber, col, bevel=0.03, uv_scale=0.25, bevel_segments=1)
        _part(f"Stair_Tread_{i}", mp.bm_box((x_center + 0.04, 0.0, h + 0.06), (dx + 0.08, 7.82, 0.14)), timber, col, bevel=0.025, uv_scale=0.28, bevel_segments=1)

    for sy in (-1.0, 1.0):
        _part(f"Stair_Stringer_{sy}", mp.bm_beam((-3.75, sy * 3.88, 3.85), (3.75, sy * 3.88, 0.45), 0.26, 0.48), oak, col, bevel=0.02, uv_scale=0.35, bevel_segments=1)
        _part(f"Stair_BackPost_{sy}", mp.bm_box((-3.88, sy * 3.88, 2.0), (0.34, 0.34, 3.94)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
        _part(f"Stair_ToeIron_{sy}", mp.bm_box((3.88, sy * 3.88, 0.30), (0.32, 0.32, 0.56)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 1.7)), Vector((11.5, -11.5, 9.2)), lens=42.0)
    return "Foundation Stairs Set", _finalize_and_render("T_Icon_Shop_FoundationStairs", "Icon_Shop_FoundationStairs")


def render_half_foundation() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Distinct narrow 4m x 8m x 2m half-width foundation slab
    _part("Half_Body", mp.bm_box((0.0, 0.0, 1.0), (4.0, 8.0, 2.0)), timber, col, bevel=0.12, uv_scale=0.25, bevel_segments=2)
    _part("Half_Deck", mp.bm_box((0.0, 0.0, 2.02), (3.64, 7.64, 0.14)), timber, col, bevel=0.04, uv_scale=0.25, bevel_segments=2)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _part(f"Half_Bracket_{sx}_{sy}", mp.bm_box((sx * 1.90, sy * 3.88, 1.02), (0.34, 0.34, 1.88)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
        _part(f"Half_BandY_{sx}", mp.bm_box((sx * 1.98, 0.0, 0.45), (0.12, 7.6, 0.22)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)
    for sy in (-1.0, 1.0):
        _part(f"Half_BandX_{sy}", mp.bm_box((0.0, sy * 3.98, 0.45), (3.6, 0.12, 0.22)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 1.0)), Vector((10.6, -10.6, 8.4)), lens=42.0)
    return "Half Foundation Set", _finalize_and_render("T_Icon_Shop_HalfFoundation", "Icon_Shop_HalfFoundation")


def render_inverted_corner_ramp() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Flat top deck at Z=3.72..4.00 across [-4..4]^2, tapering down to single column at (-4, +4, 0.0)
    bm = _bm_hull([
        (-4.0, 4.0, 0.0),
        (-4.0, -4.0, 3.74), (4.0, -4.0, 3.74), (4.0, 4.0, 3.74), (-4.0, 4.0, 3.74),
        (-4.0, -4.0, 4.0), (4.0, -4.0, 4.0), (4.0, 4.0, 4.0), (-4.0, 4.0, 4.0),
    ])
    _part("InvCRamp_Body", bm, timber, col, bevel=0.04, uv_scale=0.25, bevel_segments=1)
    _part("InvCRamp_Deck", mp.bm_box((0.0, 0.0, 4.02), (7.64, 7.64, 0.12)), timber, col, bevel=0.03, uv_scale=0.25, bevel_segments=1)
    _part("InvCRamp_Pier", mp.bm_box((-3.88, 3.88, 2.0), (0.36, 0.36, 3.96)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _part(f"InvCRamp_TopCorner_{sx}_{sy}", mp.bm_box((sx * 3.88, sy * 3.88, 3.88), (0.34, 0.34, 0.32)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)
    _part("InvCRamp_UndersideBrace", mp.bm_beam((-3.85, 3.85, 0.16), (3.85, -3.85, 3.76), 0.20, 0.18), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 2.1)), Vector((11.6, -11.6, 8.6)), lens=42.0)
    return "Inverted Corner Ramp Pack", _finalize_and_render("T_Icon_Shop_InvertedCornerRamp", "Icon_Shop_InvertedCornerRamp")


def render_inverted_ramp() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Flat top at Z=4.0, vertical rear X=-4 (Z=0..4), sloped cantilevered underside from (-4,0) to (+4,3.72)
    pts_xz = [(-4.0, 0.0), (4.0, 3.72), (4.0, 4.0), (-4.0, 4.0)]
    _part("InvRamp_Body", _bm_extruded_profile_y(pts_xz, -4.0, 4.0), timber, col, bevel=0.04, uv_scale=0.25, bevel_segments=1)
    _part("InvRamp_Deck", mp.bm_box((0.0, 0.0, 4.02), (7.64, 7.64, 0.12)), timber, col, bevel=0.03, uv_scale=0.25, bevel_segments=1)
    for sy in (-1.0, 1.0):
        _part(f"InvRamp_RearPost_{sy}", mp.bm_box((-3.88, sy * 3.88, 2.0), (0.36, 0.36, 3.96)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)
        _part(f"InvRamp_FrontCorner_{sy}", mp.bm_box((3.88, sy * 3.88, 3.86), (0.34, 0.34, 0.34)), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)
        _part(f"InvRamp_UnderStrap_{sy}", mp.bm_beam((-3.88, sy * 3.96, 0.14), (3.88, sy * 3.96, 3.76), 0.16, 0.22), iron, col, bevel=0.015, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 2.0)), Vector((11.6, -11.6, 8.2)), lens=42.0)
    return "Inverted Ramp Set", _finalize_and_render("T_Icon_Shop_InvertedRamp", "Icon_Shop_InvertedRamp")


def _bm_heightfield_solid(
    xs: list[float],
    ys: list[float],
    z_fn,
    z_bot: float = 0.0,
) -> bmesh.types.BMesh:
    """Build a watertight closed manifold heightfield solid over grid (xs x ys)."""
    bm = bmesh.new()
    nx, ny = len(xs), len(ys)
    top = [[bm.verts.new((xs[ix], ys[iy], float(z_fn(xs[ix], ys[iy])))) for iy in range(ny)] for ix in range(nx)]
    bot = [[bm.verts.new((xs[ix], ys[iy], z_bot)) for iy in range(ny)] for ix in range(nx)]

    for ix in range(nx - 1):
        for iy in range(ny - 1):
            bm.faces.new((top[ix][iy], top[ix + 1][iy], top[ix + 1][iy + 1], top[ix][iy + 1]))
            bm.faces.new((bot[ix][iy], bot[ix][iy + 1], bot[ix + 1][iy + 1], bot[ix + 1][iy]))
    # Perimeter walls
    for ix in range(nx - 1):
        bm.faces.new((bot[ix][0], bot[ix + 1][0], top[ix + 1][0], top[ix][0]))
        bm.faces.new((bot[ix + 1][ny - 1], bot[ix][ny - 1], top[ix][ny - 1], top[ix + 1][ny - 1]))
    for iy in range(ny - 1):
        bm.faces.new((bot[0][iy + 1], bot[0][iy], top[0][iy], top[0][iy + 1]))
        bm.faces.new((bot[nx - 1][iy], bot[nx - 1][iy + 1], top[nx - 1][iy + 1], top[nx - 1][iy]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def render_quarter_pipe_ext() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber, iron = mats["M_FF_TimberFoundation"], mats["M_FF_WroughtIron"]

    # Single watertight heightfield for inner-corner concave quarter-vault (zero Z-fighting!)
    # High back edges along X=-4 (upper terrace X in [-4,-1.6]) and Y=+4 (upper terrace Y in [1.6,4]).
    def qpe_z(x: float, y: float) -> float:
        ux = min(1.0, max(0.0, (4.0 - x) / 5.6))
        uy = min(1.0, max(0.0, (y + 4.0) / 5.6))
        u = max(ux, uy)
        return 4.0 - 3.66 * math.sqrt(max(0.0, 1.0 - u * u))

    xs = [-4.0 + i * (8.0 / 28) for i in range(29)]
    ys = [-4.0 + j * (8.0 / 28) for j in range(29)]
    _part("QPE_Body", _bm_heightfield_solid(xs, ys, qpe_z, 0.0), timber, col, bevel=0.0, uv_scale=0.25, bevel_segments=1, sharp_deg=35.0)

    # Corner iron posts proud of stone/timber bounds so zero coplanar faces exist
    _part("QPE_BackPier", mp.bm_box((-3.92, 3.92, 2.04), (0.42, 0.42, 4.08)), iron, col, bevel=0.025, uv_scale=0.45, bevel_segments=1)
    for px, py in ((-3.92, -3.92), (3.92, 3.92)):
        _part(f"QPE_EndPier_{px}", mp.bm_box((px, py, 2.04), (0.38, 0.38, 4.08)), iron, col, bevel=0.025, uv_scale=0.45, bevel_segments=1)
    _part("QPE_FrontShoe", mp.bm_box((3.92, -3.92, 0.22), (0.38, 0.38, 0.44)), iron, col, bevel=0.02, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 1.55)), Vector((11.5, -11.5, 9.2)), lens=42.0)
    return "Quarter Pipe Extensions Pack", _finalize_and_render("T_Icon_Shop_QuarterPipeExt", "Icon_Shop_QuarterPipeExt")


# ---------------------------------------------------------------------------
# 8 Walls Icons
# ---------------------------------------------------------------------------

def _add_wall_frame_caps(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], include_sill: bool = True, include_top: bool = True) -> None:
    oak, stone, iron = mats["M_FF_WarmOak"], mats["M_FF_RoughStone"], mats["M_FF_WroughtIron"]
    if include_sill:
        _part("Wall_StoneSill", mp.bm_box((0.0, 0.0, 0.19), (8.04, 0.50, 0.38)), stone, col, bevel=0.025, uv_scale=0.40)
    if include_top:
        _part("Wall_TopBeam", mp.bm_box((0.0, 0.0, 3.86), (8.04, 0.50, 0.30)), oak, col, bevel=0.025, uv_scale=0.35)
    for sx in (-1.0, 1.0):
        _part(f"Wall_EndPost_{sx}", mp.bm_box((sx * 3.82, 0.0, 2.04), (0.42, 0.48, 3.34)), oak, col, bevel=0.025, uv_scale=0.35)
        for sz in (0.78, 2.04, 3.30):
            strap_parts: list[bpy.types.Object] = []
            mp.add_riveted_iron_strap(
                strap_parts, f"Wall_Strap_{sx}_{sz}", (sx * 3.82, 0.0, sz), (0.48, 0.54, 0.22),
                iron, col, rivet_count=2, rivet_axis="X", rivet_face="-Y", bevel=0.012,
            )
            for sp in strap_parts:
                _apply_box_uv(sp.data, scale=0.45)
                mp.apply_weighted_normals(sp)


def render_conveyor_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, void_m, iron, oak = mats["M_FF_TimberWall"], mats["M_FF_PortVoid"], mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"]

    # Wall composed of bottom rail, top lintel band, and 4 vertical bays separating 3 belt holes (Z=1.05..2.45)
    _part("CWall_BotPanel", mp.bm_box((0.0, 0.0, 0.72), (7.52, 0.34, 0.72)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("CWall_TopPanel", mp.bm_box((0.0, 0.0, 3.10), (7.52, 0.34, 1.24)), wall_m, col, bevel=0.025, uv_scale=0.25)
    for cx, w in ((-3.30, 0.90), (-1.10, 0.78), (1.10, 0.78), (3.30, 0.90)):
        _part(f"CWall_Pier_{cx}", mp.bm_box((cx, 0.0, 1.78), (w, 0.34, 1.44)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _add_wall_frame_caps(col, mats, True, True)

    for idx, hx in enumerate((-2.20, 0.0, 2.20)):
        # Riveted iron bezel surround + top lintel hood + matte-black PortVoid interior
        for side in (-1.0, 1.0):
            _part(f"CWall_PortJamb_{idx}_{side}", mp.bm_box((hx + side * 0.72, 0.0, 1.78), (0.14, 0.50, 1.46)), iron, col, bevel=0.015, uv_scale=0.45)
        _part(f"CWall_PortLintel_{idx}", mp.bm_box((hx, 0.0, 2.48), (1.58, 0.54, 0.16)), iron, col, bevel=0.015, uv_scale=0.45)
        _part(f"CWall_PortSill_{idx}", mp.bm_box((hx, 0.0, 1.08), (1.56, 0.52, 0.14)), oak, col, bevel=0.015, uv_scale=0.35)
        _part(f"CWall_PortVoid_{idx}", mp.bm_box((hx, 0.0, 1.78), (1.30, 0.28, 1.26)), void_m, col, bevel=0.005, uv_scale=1.0)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((6.2, -9.2, 4.6)), lens=42.0)
    return "Conveyor Walls", _finalize_and_render("T_Icon_Shop_ConveyorWall", "Icon_Shop_ConveyorWall")


def render_inv_ramp_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, stone, iron = mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_FF_RoughStone"], mats["M_FF_WroughtIron"]

    # Inverted right triangle: top Z=3.80 (-4..+4), bottom rises from (-4.0, 0.25) up to (+4.0, 3.60)
    pts_xz = [(-3.90, 0.25), (3.90, 3.60), (3.90, 3.86), (-3.90, 3.86)]
    _part("IRW_Panel", _bm_extruded_profile_y(pts_xz, -0.17, 0.17), wall_m, col, bevel=0.025, uv_scale=0.25, bevel_segments=1)
    _part("IRW_TopBeam", mp.bm_box((0.0, 0.0, 3.86), (8.04, 0.50, 0.30)), oak, col, bevel=0.025, uv_scale=0.35)
    _part("IRW_LeftPost", mp.bm_box((-3.82, 0.0, 2.02), (0.42, 0.48, 3.44)), oak, col, bevel=0.025, uv_scale=0.35)
    _part("IRW_LeftSill", mp.bm_box((-3.82, 0.0, 0.19), (0.62, 0.52, 0.38)), stone, col, bevel=0.02, uv_scale=0.40)
    _part("IRW_SlopeBeam", mp.bm_beam((-3.85, 0.0, 0.25), (3.92, 0.0, 3.68), 0.34, 0.48), oak, col, bevel=0.02, uv_scale=0.35)
    for px, pz in ((-3.82, 3.40), (-3.82, 0.78), (3.60, 3.62)):
        _part(f"IRW_Strap_{px}_{pz}", mp.bm_box((px, 0.0, pz), (0.50, 0.54, 0.24)), iron, col, bevel=0.015, uv_scale=0.45)

    _setup_studio(Vector((0.0, 0.0, 2.25)), Vector((6.2, -9.2, 4.7)), lens=42.0)
    return "Inverted Ramp Wall Bundle", _finalize_and_render("T_Icon_Shop_InvRampWall", "Icon_Shop_InvRampWall")


def render_ramp_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, stone, iron = mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_FF_RoughStone"], mats["M_FF_WroughtIron"]

    # Right triangle sitting on stone sill Z=0..0.38, high left post X=-3.82, slope down to (+4.0, 0.38)
    pts_xz = [(-3.88, 0.32), (3.88, 0.32), (-3.88, 3.82)]
    _part("RW_Panel", _bm_extruded_profile_y(pts_xz, -0.17, 0.17), wall_m, col, bevel=0.025, uv_scale=0.25, bevel_segments=1)
    _part("RW_StoneSill", mp.bm_box((0.0, 0.0, 0.19), (8.04, 0.50, 0.38)), stone, col, bevel=0.025, uv_scale=0.40)
    _part("RW_LeftPost", mp.bm_box((-3.82, 0.0, 2.04), (0.42, 0.48, 3.44)), oak, col, bevel=0.025, uv_scale=0.35)
    _part("RW_RafterBeam", mp.bm_beam((-3.92, 0.0, 3.84), (3.92, 0.0, 0.42), 0.36, 0.48), oak, col, bevel=0.02, uv_scale=0.35)
    for px, pz in ((-3.82, 3.45), (-3.82, 0.80), (3.62, 0.56)):
        _part(f"RW_Strap_{px}_{pz}", mp.bm_box((px, 0.0, pz), (0.48, 0.54, 0.24)), iron, col, bevel=0.015, uv_scale=0.45)

    _setup_studio(Vector((0.0, 0.0, 1.80)), Vector((6.2, -9.2, 4.5)), lens=42.0)
    return "Ramp Wall Bundle", _finalize_and_render("T_Icon_Shop_RampWall", "Icon_Shop_RampWall")


def render_door_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, stone, iron, void_m = (
        mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_FF_RoughStone"],
        mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"],
    )

    # Split wall around center door void X in [-1.05, +1.05], Z in [0.36, 2.95]
    _part("DWall_Left", mp.bm_box((-2.44, 0.0, 2.04), (2.68, 0.34, 3.34)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("DWall_Right", mp.bm_box((2.44, 0.0, 2.04), (2.68, 0.34, 3.34)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("DWall_Transom", mp.bm_box((0.0, 0.0, 3.34), (2.24, 0.34, 0.74)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("DWall_SillL", mp.bm_box((-2.52, 0.0, 0.19), (3.00, 0.50, 0.38)), stone, col, bevel=0.02, uv_scale=0.40)
    _part("DWall_SillR", mp.bm_box((2.52, 0.0, 0.19), (3.00, 0.50, 0.38)), stone, col, bevel=0.02, uv_scale=0.40)
    _part("DWall_Threshold", mp.bm_box((0.0, 0.0, 0.08), (2.20, 0.54, 0.16)), stone, col, bevel=0.015, uv_scale=0.40)
    _add_wall_frame_caps(col, mats, False, True)

    # Heavy oak & iron door casing + dark recessed passage void
    for sx in (-1.0, 1.0):
        _part(f"DWall_Jamb_{sx}", mp.bm_box((sx * 1.12, 0.0, 1.60), (0.28, 0.50, 2.88)), oak, col, bevel=0.02, uv_scale=0.35)
        for sz in (0.65, 2.55):
            _part(f"DWall_HingePlate_{sx}_{sz}", mp.bm_box((sx * 1.12, 0.0, sz), (0.34, 0.56, 0.18)), iron, col, bevel=0.012, uv_scale=0.45)
    _part("DWall_Lintel", mp.bm_box((0.0, 0.0, 2.98), (2.56, 0.54, 0.28)), oak, col, bevel=0.02, uv_scale=0.35)
    _part("DWall_Void", mp.bm_box((0.0, 0.0, 1.50), (1.96, 0.28, 2.68)), void_m, col, bevel=0.005, uv_scale=1.0)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((6.2, -9.2, 4.6)), lens=42.0)
    return "Door Walls", _finalize_and_render("T_Icon_Shop_DoorWall", "Icon_Shop_DoorWall")


def render_iron_frame_window() -> tuple[str, Path]:
    col, mats = _new_scene()
    iron, glass, stone = mats["M_FF_WroughtIron"], mats["M_Icon_LeadedGlass"], mats["M_FF_RoughStone"]

    # Low stone sill curb + slender wrought-iron frame & leaded geometric lattice bars
    _part("IFW_Sill", mp.bm_box((0.0, 0.0, 0.18), (8.04, 0.46, 0.36)), stone, col, bevel=0.025, uv_scale=0.40)
    _part("IFW_Glass", mp.bm_box((0.0, 0.0, 2.10), (7.64, 0.08, 3.48)), glass, col, bevel=0.01, uv_scale=0.5)
    _part("IFW_TopBar", mp.bm_box((0.0, 0.0, 3.90), (8.04, 0.38, 0.22)), iron, col, bevel=0.02, uv_scale=0.45)
    _part("IFW_BotBar", mp.bm_box((0.0, 0.0, 0.44), (8.00, 0.36, 0.18)), iron, col, bevel=0.02, uv_scale=0.45)
    for mx in (-3.86, -1.94, 0.0, 1.94, 3.86):
        _part(f"IFW_Vert_{mx}", mp.bm_box((mx, 0.0, 2.14), (0.20 if abs(mx) > 3.5 else 0.14, 0.32 if abs(mx) > 3.5 else 0.22, 3.56)), iron, col, bevel=0.015, uv_scale=0.45)
    for mz in (1.55, 2.75):
        _part(f"IFW_Horiz_{mz}", mp.bm_box((0.0, 0.0, mz), (7.80, 0.20, 0.12)), iron, col, bevel=0.012, uv_scale=0.45)
    # Diamond iron tracery inside each of the 4 bays
    for bx in (-2.90, -0.97, 0.97, 2.90):
        _part(f"IFW_DiagA_{bx}", mp.bm_beam((bx - 0.88, 0.0, 0.48), (bx + 0.88, 0.0, 3.82), 0.07, 0.14), iron, col, bevel=0.008, uv_scale=0.45, bevel_segments=1)
        _part(f"IFW_DiagB_{bx}", mp.bm_beam((bx + 0.88, 0.0, 0.48), (bx - 0.88, 0.0, 3.82), 0.07, 0.14), iron, col, bevel=0.008, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((6.2, -9.2, 4.6)), lens=42.0)
    return "Steel-Framed Windows", _finalize_and_render("T_Icon_Shop_IronFrameWindow", "Icon_Shop_IronFrameWindow")


def render_gate_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, stone, iron, void_m = (
        mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_FF_RoughStone"],
        mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"],
    )

    # Wide fortress carriage gate opening X in [-2.25, +2.25], Z in [0.16, 3.25]
    _part("GWall_PierL", mp.bm_box((-3.08, 0.0, 2.04), (1.38, 0.38, 3.34)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("GWall_PierR", mp.bm_box((3.08, 0.0, 2.04), (1.38, 0.38, 3.34)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("GWall_HeaderWall", mp.bm_box((0.0, 0.0, 3.52), (4.88, 0.38, 0.42)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("GWall_SillL", mp.bm_box((-3.12, 0.0, 0.19), (1.76, 0.54, 0.38)), stone, col, bevel=0.02, uv_scale=0.40)
    _part("GWall_SillR", mp.bm_box((3.12, 0.0, 0.19), (1.76, 0.54, 0.38)), stone, col, bevel=0.02, uv_scale=0.40)
    _add_wall_frame_caps(col, mats, False, True)

    for sx in (-1.0, 1.0):
        _part(f"GWall_GatePost_{sx}", mp.bm_box((sx * 2.32, 0.0, 1.72), (0.34, 0.54, 3.12)), oak, col, bevel=0.02, uv_scale=0.35)
        _part(f"GWall_IronCap_{sx}", mp.bm_box((sx * 2.32, 0.0, 3.20), (0.40, 0.58, 0.24)), iron, col, bevel=0.015, uv_scale=0.45)
    _part("GWall_Lintel", mp.bm_box((0.0, 0.0, 3.22), (4.98, 0.58, 0.34)), oak, col, bevel=0.02, uv_scale=0.35)
    _part("GWall_Void", mp.bm_box((0.0, 0.0, 1.62), (4.30, 0.24, 3.04)), void_m, col, bevel=0.005, uv_scale=1.0)
    # Raised portcullis iron grate along top 0.85m of gate opening
    _part("GWall_PortcullisBar", mp.bm_box((0.0, 0.0, 2.58), (4.36, 0.16, 0.12)), iron, col, bevel=0.01, uv_scale=0.45)
    for px in (-1.65, -0.82, 0.0, 0.82, 1.65):
        _part(f"GWall_Spear_{px}", mp.bm_box((px, 0.0, 2.78), (0.10, 0.14, 0.68)), iron, col, bevel=0.008, uv_scale=0.45)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((6.2, -9.2, 4.6)), lens=42.0)
    return "Gates", _finalize_and_render("T_Icon_Shop_GateWall", "Icon_Shop_GateWall")


def render_tilted_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, stone, iron = mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_FF_RoughStone"], mats["M_FF_WroughtIron"]

    # Level stone plinth, with the timber-and-plaster wall battered/tilted +24 deg backward (+Y top)
    _part("TWall_StoneSill", mp.bm_box((0.0, 0.25, 0.19), (8.04, 1.20, 0.38)), stone, col, bevel=0.025, uv_scale=0.40)

    tilt_rad = math.radians(-24.0)
    tilt_pivot = Vector((0.0, 0.0, 0.36))
    rot_m = Matrix.Translation(tilt_pivot) @ Matrix.Rotation(tilt_rad, 4, "X") @ Matrix.Translation(-tilt_pivot)

    def _tilted(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, uv_scale: float = 0.25) -> None:
        bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
        _part(name, bm, mat, col, bevel=0.025, uv_scale=uv_scale)

    _tilted("TWall_Panel", mp.bm_box((0.0, 0.0, 2.15), (7.52, 0.34, 3.44)), wall_m, 0.25)
    _tilted("TWall_TopBeam", mp.bm_box((0.0, 0.0, 3.96), (8.04, 0.50, 0.30)), oak, 0.35)
    for sx in (-1.0, 1.0):
        _tilted(f"TWall_Post_{sx}", mp.bm_box((sx * 3.82, 0.0, 2.15), (0.42, 0.48, 3.44)), oak, 0.35)
        for sz in (0.90, 2.15, 3.40):
            _tilted(f"TWall_Strap_{sx}_{sz}", mp.bm_box((sx * 3.82, 0.0, sz), (0.48, 0.54, 0.22)), iron, 0.45)
        # Rear-side iron knee brace behind the tilted wall (+Y side, cleanly tucked behind panel)
        _part(f"TWall_Brace_{sx}", mp.bm_beam((sx * 3.60, 0.72, 0.34), (sx * 3.60, 1.15, 2.55), 0.20, 0.20), iron, col, bevel=0.015, uv_scale=0.45)

    # View slightly more from the side so the 24-degree batter angle reads dramatically
    _setup_studio(Vector((0.0, 0.45, 2.00)), Vector((8.6, -7.8, 4.2)), lens=42.0)
    return "Tilted Walls", _finalize_and_render("T_Icon_Shop_TiltedWall", "Icon_Shop_TiltedWall")


def render_windowed_wall() -> tuple[str, Path]:
    col, mats = _new_scene()
    wall_m, oak, glass, iron = mats["M_FF_TimberWall"], mats["M_FF_WarmOak"], mats["M_Icon_LeadedGlass"], mats["M_FF_WroughtIron"]

    # 3 tall medieval casement windows centered at X=-2.2, 0.0, +2.2 (each 1.24m x 1.88m)
    _part("WWall_BotBand", mp.bm_box((0.0, 0.0, 0.78), (7.52, 0.34, 0.84)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _part("WWall_TopBand", mp.bm_box((0.0, 0.0, 3.38), (7.52, 0.34, 0.68)), wall_m, col, bevel=0.025, uv_scale=0.25)
    for px, pw in ((-3.28, 0.96), (-1.10, 0.92), (1.10, 0.92), (3.28, 0.96)):
        _part(f"WWall_Pier_{px}", mp.bm_box((px, 0.0, 2.12), (pw, 0.34, 1.90)), wall_m, col, bevel=0.025, uv_scale=0.25)
    _add_wall_frame_caps(col, mats, True, True)

    for idx, wx in enumerate((-2.20, 0.0, 2.20)):
        _part(f"WWall_Glass_{idx}", mp.bm_box((wx, 0.0, 2.12), (1.28, 0.10, 1.86)), glass, col, bevel=0.01, uv_scale=0.5)
        _part(f"WWall_OakSill_{idx}", mp.bm_box((wx, 0.0, 1.18), (1.50, 0.52, 0.16)), oak, col, bevel=0.015, uv_scale=0.35)
        _part(f"WWall_OakHead_{idx}", mp.bm_box((wx, 0.0, 3.04), (1.50, 0.50, 0.16)), oak, col, bevel=0.015, uv_scale=0.35)
        for sx in (-1.0, 1.0):
            _part(f"WWall_Jamb_{idx}_{sx}", mp.bm_box((wx + sx * 0.68, 0.0, 2.12), (0.16, 0.44, 1.86)), oak, col, bevel=0.012, uv_scale=0.35)
        _part(f"WWall_MullV_{idx}", mp.bm_box((wx, 0.0, 2.12), (0.09, 0.22, 1.82)), iron, col, bevel=0.008, uv_scale=0.45, bevel_segments=1)
        _part(f"WWall_MullH_{idx}", mp.bm_box((wx, 0.0, 2.14), (1.24, 0.22, 0.09)), iron, col, bevel=0.008, uv_scale=0.45, bevel_segments=1)

    _setup_studio(Vector((0.0, 0.0, 2.00)), Vector((6.2, -9.2, 4.6)), lens=42.0)
    return "Windowed Walls", _finalize_and_render("T_Icon_Shop_WindowedWall", "Icon_Shop_WindowedWall")


# ---------------------------------------------------------------------------
# 5 Category Tab Icons
# ---------------------------------------------------------------------------

def render_cat_architecture() -> tuple[str, Path]:
    col, mats = _new_scene()
    stone_w, stone, iron = mats["M_FF_DressedStoneWall"], mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"]

    # Romanesque stone archway + fluted piers + iron keystone cramp
    _part("Arch_Plinth", mp.bm_box((0.0, 0.0, 0.18), (2.56, 0.96, 0.36)), stone, col, bevel=0.03, uv_scale=0.45)
    for sx in (-1.0, 1.0):
        _part(f"Arch_Pier_{sx}", mp.bm_box((sx * 0.86, 0.0, 1.08), (0.56, 0.62, 1.46)), stone_w, col, bevel=0.03, uv_scale=0.45)
        _part(f"Arch_Impost_{sx}", mp.bm_box((sx * 0.86, 0.0, 1.84), (0.68, 0.72, 0.16)), stone, col, bevel=0.025, uv_scale=0.5)
    # Voussoir arch ring segments
    segs = 9
    for i in range(segs):
        a = math.radians(10.0 + (i / (segs - 1)) * 160.0)
        cx = 0.86 * math.cos(a)
        cz = 1.88 + 0.86 * math.sin(a)
        is_key = i == segs // 2
        tilt = math.degrees(a) - 90.0
        _part(
            f"Arch_Voussoir_{i}",
            mp.bm_box((cx, 0.0, cz), (0.34 if not is_key else 0.42, 0.66 if is_key else 0.58, 0.56 if is_key else 0.46), (0.0, -tilt, 0.0)),
            stone if is_key else stone_w,
            col,
            bevel=0.02,
            uv_scale=0.5,
            bevel_segments=1,
        )
    _part("Arch_KeyCramp", mp.bm_box((0.0, 0.0, 2.74), (0.20, 0.72, 0.24)), iron, col, bevel=0.015, uv_scale=0.6)

    _setup_studio(Vector((0.0, 0.0, 1.45)), Vector((3.9, -4.5, 2.7)), lens=42.0, scale_light=0.48)
    return "Category: Architecture", _finalize_and_render("T_Icon_Shop_Cat_Architecture", "Icon_Shop_Cat_Architecture")


def render_cat_customizer() -> tuple[str, Path]:
    col, mats = _new_scene()
    timber_f, stone_w, iron, oak, brass = (
        mats["M_FF_TimberFoundation"], mats["M_FF_DressedStoneWall"],
        mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"], mats["M_FF_Brass"],
    )

    # Rear dressed stone tile + front angled timber tile + mason's brass-ferruled brush
    _part("Cust_BackTile", mp.bm_box((-0.26, 0.28, 1.32), (1.72, 0.22, 1.72), (0.0, 0.0, -10.0)), stone_w, col, bevel=0.04, uv_scale=0.35)
    _part("Cust_BackRim", mp.bm_box((-0.26, 0.28, 2.16), (1.78, 0.26, 0.14), (0.0, 0.0, -10.0)), iron, col, bevel=0.015, uv_scale=0.5)
    _part("Cust_FrontTile", mp.bm_box((0.28, -0.26, 1.06), (1.72, 0.22, 1.72), (-8.0, 0.0, 12.0)), timber_f, col, bevel=0.04, uv_scale=0.35)
    _part("Cust_FrontRim", mp.bm_box((0.28, -0.26, 1.90), (1.78, 0.26, 0.14), (-8.0, 0.0, 12.0)), iron, col, bevel=0.015, uv_scale=0.5)

    # Angled craft brush overlapping foreground
    _part("Cust_BrushHandle", mp.bm_beam((-0.55, -0.78, 0.38), (0.88, -0.58, 1.98), 0.14, 0.14), oak, col, bevel=0.015, uv_scale=0.6)
    _part("Cust_BrushFerrule", mp.bm_beam((0.76, -0.60, 1.85), (0.98, -0.56, 2.10), 0.26, 0.18), brass, col, bevel=0.015, uv_scale=0.6)
    _part("Cust_BrushBristles", mp.bm_beam((0.96, -0.56, 2.08), (1.22, -0.52, 2.38), 0.28, 0.20), mats["M_FF_GoldenStraw"], col, bevel=0.015, uv_scale=0.6)

    _setup_studio(Vector((0.1, -0.1, 1.25)), Vector((3.8, -4.3, 2.7)), lens=42.0, scale_light=0.48)
    return "Category: Guild Finishes", _finalize_and_render("T_Icon_Shop_Cat_Customizer", "Icon_Shop_Cat_Customizer")


def render_cat_management() -> tuple[str, Path]:
    col, mats = _new_scene()
    stone, iron, brass, copper = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_Copper"]

    # Heavy forged wall mount bracket + brass clamp saddle + copper roller/conduit ring
    _part("Mgmt_BackPad", mp.bm_box((-0.65, 0.0, 1.32), (0.28, 1.18, 1.86)), stone, col, bevel=0.03, uv_scale=0.5)
    _part("Mgmt_ArmMain", mp.bm_box((0.18, 0.0, 1.72), (1.58, 0.36, 0.24)), iron, col, bevel=0.025, uv_scale=0.6)
    _part("Mgmt_Strut", mp.bm_beam((-0.52, 0.0, 0.72), (0.64, 0.0, 1.66), 0.22, 0.22), iron, col, bevel=0.015, uv_scale=0.6)
    _part("Mgmt_BracketPlate", mp.bm_box((-0.46, 0.0, 1.32), (0.14, 0.72, 1.48)), iron, col, bevel=0.015, uv_scale=0.6)
    _part("Mgmt_SaddleRing", mp.bm_tube_ring((0.92, 0.0, 1.18), 0.48, 0.34, 0.56, 20, "Y"), brass, col, bevel=0.015, uv_scale=0.6)
    _part("Mgmt_CopperRoller", mp.bm_cylinder((0.92, 0.0, 1.18), 0.26, 0.76, 20, "Y"), copper, col, bevel=0.02, uv_scale=0.6)

    _setup_studio(Vector((0.1, 0.0, 1.30)), Vector((3.8, -4.1, 2.5)), lens=42.0, scale_light=0.46)
    return "Category: Logistics Mounts", _finalize_and_render("T_Icon_Shop_Cat_Management", "Icon_Shop_Cat_Management")


def render_cat_equipment() -> tuple[str, Path]:
    col, mats = _new_scene()
    oak, brass, iron, ale = mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["M_FF_WroughtIron"], mats["M_Icon_WarmAle"]

    # Brass-hooped medieval guild tankard + handle resting on an iron saucer
    _part("Eq_Saucer", mp.bm_cylinder((0.0, 0.0, 0.08), 1.05, 0.14, 24, "Z", 0.92), iron, col, bevel=0.02, uv_scale=0.55)
    _part("Eq_Tankard", mp.bm_cylinder((0.0, 0.0, 0.88), 0.66, 1.48, 16, "Z", 0.58), oak, col, bevel=0.025, uv_scale=0.6)
    _part("Eq_Brew", mp.bm_cylinder((0.0, 0.0, 1.50), 0.50, 0.16, 16, "Z", 0.50), ale, col, bevel=0.015, uv_scale=0.6)
    for hz, hr in ((0.36, 0.68), (1.36, 0.62)):
        _part(f"Eq_Hoop_{hz}", mp.bm_tube_ring((0.0, 0.0, hz), hr, hr - 0.06, 0.16, 20, "Z"), brass, col, bevel=0.01, uv_scale=0.6)
    # Sturdy iron & brass curved mug handle on +X side
    _part("Eq_HandleTop", mp.bm_box((0.78, 0.0, 1.28), (0.48, 0.18, 0.16)), brass, col, bevel=0.015, uv_scale=0.6)
    _part("Eq_HandleBot", mp.bm_box((0.78, 0.0, 0.46), (0.48, 0.18, 0.16)), brass, col, bevel=0.015, uv_scale=0.6)
    _part("Eq_HandleGrip", mp.bm_box((1.00, 0.0, 0.87), (0.18, 0.20, 0.94)), iron, col, bevel=0.02, uv_scale=0.6)

    _setup_studio(Vector((0.1, 0.0, 0.86)), Vector((3.4, -3.5, 2.4)), lens=42.0, scale_light=0.44)
    return "Category: Guild Gear", _finalize_and_render("T_Icon_Shop_Cat_Equipment", "Icon_Shop_Cat_Equipment")


def render_cat_curios() -> tuple[str, Path]:
    col, mats = _new_scene()
    stone, iron, brass = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"]

    # Stepped dressed-stone plinth + gilded brass guild heraldic gear-crest trophy
    _part("Cur_Base1", mp.bm_cylinder((0.0, 0.0, 0.14), 1.08, 0.28, 8, "Z"), stone, col, bevel=0.025, uv_scale=0.55)
    _part("Cur_Base2", mp.bm_cylinder((0.0, 0.0, 0.40), 0.84, 0.24, 8, "Z"), iron, col, bevel=0.02, uv_scale=0.6)
    _part("Cur_Pedestal", mp.bm_cylinder((0.0, 0.0, 0.72), 0.34, 0.44, 12, "Z", 0.24), brass, col, bevel=0.015, uv_scale=0.6)
    # Crest medallion & 8 brass spur teeth
    _part("Cur_Disk", mp.bm_cylinder((0.0, 0.0, 1.56), 0.78, 0.22, 24, "Y"), brass, col, bevel=0.025, uv_scale=0.6)
    _part("Cur_InnerRing", mp.bm_tube_ring((0.0, -0.02, 1.56), 0.56, 0.42, 0.26, 20, "Y"), iron, col, bevel=0.012, uv_scale=0.6)
    _part("Cur_CenterBoss", mp.bm_cylinder((0.0, -0.04, 1.56), 0.24, 0.30, 6, "Y"), brass, col, bevel=0.02, uv_scale=0.6)
    for i in range(8):
        ang = i * (math.pi / 4.0)
        tx = 0.82 * math.cos(ang)
        tz = 1.56 + 0.82 * math.sin(ang)
        _part(
            f"Cur_Tooth_{i}",
            mp.bm_box((tx, 0.0, tz), (0.22, 0.20, 0.22), (0.0, math.degrees(-ang), 0.0)),
            brass,
            col,
            bevel=0.015,
            uv_scale=0.6,
            bevel_segments=1,
        )

    _setup_studio(Vector((0.0, 0.0, 1.18)), Vector((3.4, -3.7, 2.3)), lens=42.0, scale_light=0.45)
    return "Category: Guild Curios", _finalize_and_render("T_Icon_Shop_Cat_Curios", "Icon_Shop_Cat_Curios")


# ---------------------------------------------------------------------------
# 4:1 Guild Crest Banner (512 x 128 RGBA)
# ---------------------------------------------------------------------------

def render_guild_crest_banner() -> Path:
    """Create crisp 512x128 (exact 4:1 aspect ratio) Guild Quartermaster banner with transparent BG."""
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ICON_DIR / "T_Icon_Shop_GuildCrestBanner.png"

    w, h = 1024, 256  # Render 2x and Lanczos-downsample to 512x128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Left heraldic shield emblem (centered around (118, 128))
    shield_outer = [(52, 40), (184, 40), (184, 138), (118, 214), (52, 138)]
    shield_inner = [(64, 52), (172, 52), (172, 134), (118, 198), (64, 134)]
    d.polygon([(x + 4, y + 6) for x, y in shield_outer], fill=(18, 14, 10, 190))
    d.polygon(shield_outer, fill=(44, 38, 32, 255), outline=(228, 174, 68, 255), width=6)
    d.polygon(shield_inner, fill=(176, 122, 34, 255), outline=(248, 214, 122, 255), width=3)

    # Brass gear emblem inside shield
    cx, cy = 118, 114
    for i in range(8):
        a = i * math.pi / 4.0
        tx = cx + 40 * math.cos(a)
        ty = cy + 40 * math.sin(a)
        d.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), fill=(252, 224, 144, 255), outline=(42, 32, 20, 255), width=2)
    d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=(252, 224, 144, 255), outline=(42, 32, 20, 255), width=3)
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(44, 38, 32, 255), outline=(228, 174, 68, 255), width=2)

    # Main title text + subtle gilded rule line
    font_paths = [
        "/usr/share/fonts/noto/NotoSerif-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
    ]
    font_big = None
    font_sub = None
    for fp in font_paths:
        if Path(fp).exists():
            font_big = ImageFont.truetype(fp, 90)
            font_sub = ImageFont.truetype(fp, 34)
            break
    if font_big is None:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    # Subtle dark pill behind text? No — keep transparent alpha with rich dark drop-shadow + gold stroke so both Dark/Light modes stay crisp
    title = "FANTIS GUILD"
    subtitle = "QUARTERMASTER EXCHANGE"
    tx, ty = 224, 42
    # Shadow + dark outline
    for ox, oy in ((4, 5), (-2, -2), (2, -2), (-2, 2), (2, 2)):
        d.text((tx + ox, ty + oy), title, font=font_big, fill=(24, 18, 12, 235))
    d.text((tx, ty), title, font=font_big, fill=(246, 204, 108, 255))

    # Horizontal brass rule
    d.rectangle((226, 154, 968, 160), fill=(212, 158, 56, 240))
    for ox, oy in ((3, 4), (-2, -2), (2, -2), (-2, 2), (2, 2), (0, 2), (0, -2)):
        d.text((228 + ox, 170 + oy), subtitle, font=font_sub, fill=(24, 18, 12, 240))
    d.text((228, 170), subtitle, font=font_sub, fill=(238, 224, 186, 255))

    final = img.resize((512, 128), Image.Resampling.LANCZOS)
    final.save(out_path)
    print(f"[OK] Generated 4:1 Guild Crest Banner -> {out_path} ({final.size[0]}x{final.size[1]})")
    return out_path


# ---------------------------------------------------------------------------
# Contact Sheet Assembler
# ---------------------------------------------------------------------------

def build_contact_sheet(rendered: list[tuple[str, Path]], banner_path: Path) -> None:
    QA_CONTACT_SHEET.parent.mkdir(parents=True, exist_ok=True)
    cols = 6
    cell = 256
    pad = 18
    header_h = 160
    rows = math.ceil(len(rendered) / cols)
    w = cols * cell + (cols + 1) * pad
    h = header_h + rows * (cell + 34) + pad

    sheet = Image.new("RGBA", (w, h), (43, 46, 52, 255))  # Neutral #2B2E34
    d = ImageDraw.Draw(sheet)

    banner = Image.open(banner_path).convert("RGBA")
    bx = (w - banner.width) // 2
    by = 16
    sheet.alpha_composite(banner, (bx, by))

    font = None
    for fp in ("/usr/share/fonts/noto/NotoSerif-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf"):
        if Path(fp).exists():
            font = ImageFont.truetype(fp, 17)
            break
    if font is None:
        font = ImageFont.load_default()

    for idx, (label, path) in enumerate(rendered):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell + pad)
        y0 = header_h + r * (cell + 34)
        # Subtle card backdrop slightly lighter than canvas to show edges clearly
        d.rounded_rectangle((x0, y0, x0 + cell, y0 + cell), radius=10, fill=(56, 60, 68, 255), outline=(88, 92, 102, 255), width=2)
        im = Image.open(path).convert("RGBA").resize((cell, cell), Image.Resampling.LANCZOS)
        sheet.alpha_composite(im, (x0, y0))
        d.text((x0 + 6, y0 + cell + 6), label[:28], font=font, fill=(236, 230, 214, 255))

    sheet.save(QA_CONTACT_SHEET)
    print(f"[OK] Saved AWESOME Shop icon QA contact sheet -> {QA_CONTACT_SHEET}")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = set(argv)
    all_specs = [
        ("T_Icon_Shop_QuarterPipe", "Quarter Pipes Pack", render_quarter_pipe),
        ("T_Icon_Shop_CornerRamp", "Corner Ramp Pack", render_corner_ramp),
        ("T_Icon_Shop_DoubleRamp", "Double Ramp Set", render_double_ramp),
        ("T_Icon_Shop_FoundationStairs", "Foundation Stairs Set", render_foundation_stairs),
        ("T_Icon_Shop_HalfFoundation", "Half Foundation Set", render_half_foundation),
        ("T_Icon_Shop_InvertedCornerRamp", "Inverted Corner Ramp Pack", render_inverted_corner_ramp),
        ("T_Icon_Shop_InvertedRamp", "Inverted Ramp Set", render_inverted_ramp),
        ("T_Icon_Shop_QuarterPipeExt", "Quarter Pipe Extensions Pack", render_quarter_pipe_ext),
        ("T_Icon_Shop_ConveyorWall", "Conveyor Walls", render_conveyor_wall),
        ("T_Icon_Shop_InvRampWall", "Inverted Ramp Wall Bundle", render_inv_ramp_wall),
        ("T_Icon_Shop_RampWall", "Ramp Wall Bundle", render_ramp_wall),
        ("T_Icon_Shop_DoorWall", "Door Walls", render_door_wall),
        ("T_Icon_Shop_IronFrameWindow", "Steel-Framed Windows", render_iron_frame_window),
        ("T_Icon_Shop_GateWall", "Gates", render_gate_wall),
        ("T_Icon_Shop_TiltedWall", "Tilted Walls", render_tilted_wall),
        ("T_Icon_Shop_WindowedWall", "Windowed Walls", render_windowed_wall),
        ("T_Icon_Shop_Cat_Architecture", "Category: Architecture", render_cat_architecture),
        ("T_Icon_Shop_Cat_Customizer", "Category: Guild Finishes", render_cat_customizer),
        ("T_Icon_Shop_Cat_Management", "Category: Logistics Mounts", render_cat_management),
        ("T_Icon_Shop_Cat_Equipment", "Category: Guild Gear", render_cat_equipment),
        ("T_Icon_Shop_Cat_Curios", "Category: Guild Curios", render_cat_curios),
    ]
    rendered = []
    for icon_name, label, fn in all_specs:
        out_512 = ICON_DIR / f"{icon_name}_512.png"
        if not only or icon_name in only or not out_512.exists():
            rendered.append(fn())
        else:
            rendered.append((label, out_512))
    banner_path = render_guild_crest_banner()
    build_contact_sheet(rendered, banner_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
