#!/usr/bin/env python3
"""
Render studio UI build-menu & Customizer icons for Wooden FICSIT Palisade Walls:
  - T_Icon_TimberWall_{256,512}.png

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_wall_icons.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "timber_wall"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "icons"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"


def _build_timber_wall_material() -> bpy.types.Material:
    bc = TEX_DIR / "T_FF_TimberWall_BaseColor.png"
    nx = TEX_DIR / "T_FF_TimberWall_NormalDX.png"
    orm = TEX_DIR / "T_FF_TimberWall_ORM.png"
    for p in (bc, nx, orm):
        if not p.exists():
            raise FileNotFoundError(f"Missing timber wall texture: {p}")

    mat = bpy.data.materials.get("M_FF_TimberWall") or bpy.data.materials.new("M_FF_TimberWall")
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


def _apply_uv_scale(mesh: bpy.types.Mesh, scale: float = 0.25) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay and ax >= az:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(mesh)
    bm.free()


def render_wall_icon() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    mat_wall = _build_timber_wall_material()
    mat_oak = mats["M_FF_WarmOak"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]

    # 8m wide x 4m tall x 0.42m thick palisade wall preview with end posts & riveted iron straps
    panel = mp.create_part("Wall_Panel", mp.bm_box((0.0, 0.0, 2.04), (7.52, 0.34, 3.34)), mat_wall, export_col, 0.03)
    _apply_uv_scale(panel.data, scale=0.25)
    mp.apply_weighted_normals(panel)
    sill = mp.create_part("Wall_StoneSill", mp.bm_box((0.0, 0.0, 0.19), (8.04, 0.50, 0.38)), mat_stone, export_col, 0.025)
    _apply_uv_scale(sill.data, scale=0.40)
    mp.apply_weighted_normals(sill)
    cap = mp.create_part("Wall_TopBeam", mp.bm_box((0.0, 0.0, 3.86), (8.04, 0.50, 0.30)), mat_oak, export_col, 0.025)
    _apply_uv_scale(cap.data, scale=0.35)
    mp.apply_weighted_normals(cap)
    for sx in (-1.0, 1.0):
        post = mp.create_part(f"Wall_EndPost_{sx}", mp.bm_box((sx * 3.82, 0.0, 2.04), (0.42, 0.48, 3.34)), mat_oak, export_col, 0.025)
        _apply_uv_scale(post.data, scale=0.35)
        mp.apply_weighted_normals(post)
        for sz in (0.78, 2.04, 3.30):
            strap_parts: list[bpy.types.Object] = []
            mp.add_riveted_iron_strap(
                strap_parts,
                f"Wall_Strap_{sx}_{sz}",
                (sx * 3.82, 0.0, sz),
                (0.48, 0.54, 0.22),
                mat_iron,
                export_col,
                rivet_count=2,
                rivet_axis="X",
                rivet_face="-Y",
                bevel=0.012,
            )
            for sp in strap_parts:
                _apply_uv_scale(sp.data, scale=0.45)
                mp.apply_weighted_normals(sp)

    target = Vector((0.0, 0.0, 2.00))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((6.2, -9.2, 4.6))
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in [
        ("Studio_Key_Light", Vector((8.5, -10.5, 10.5)), 3800.0, 6.0),
        ("Studio_Fill_Light", Vector((-9.0, -7.5, 7.5)), 1600.0, 8.0),
        ("Studio_Rim_Light", Vector((-6.0, 10.0, 9.0)), 2000.0, 5.5),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    blend_path = SCRATCH_BLEND_DIR / "Icon_TimberWall.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    toolkit.cmd_render_icon(
        blend_path,
        ICON_DIR / "T_Icon_TimberWall_256.png",
        ICON_DIR / "T_Icon_TimberWall_512.png",
    )
    mp.render_qa_sheet(blend_path, mp.QA_DIR / "QA_TimberWall.png", Vector((6.2, -9.2, 4.6)), target, cam_lens=42.0)


def main() -> int:
    render_wall_icon()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
