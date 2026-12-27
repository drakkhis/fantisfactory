#!/usr/bin/env python3
"""
Builds flush square-top seamless 8x1, 8x2, and 8x4 stone/cobble/marble foundation meshes:
  - assets/blender/tier02/SM_FF_Foundation_Seamless_8x{1,2,4}.blend
  - assets/exports/tier02/SM_FF_Foundation_Seamless_8x{1,2,4}.fbx
  - assets/exports/tier02/qa/QA_SM_FF_Foundation_Seamless.png

Eliminates the vanilla SM_Foundation_Concrete_8x{1,2,4} 1.5 cm top chamfer V-groove
(hairline seams every 8 m) and 0.973 top UV0 shrink while preserving vanilla UV1
Customizers Stencil coordinates and white Vertex Color (Col).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_foundation"
BC_TEX = TEX_DIR / "T_FF_DressedStoneFoundation_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_DressedStoneFoundation_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_DressedStoneFoundation_ORM.png"

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
QA_PATH = EXPORT_DIR / "qa" / "QA_SM_FF_Foundation_Seamless.png"


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _create_flush_foundation_mesh(name: str, height_m: float, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    bm = bmesh.new()
    hx, hy = 4.0, 4.0
    coords = [
        (-hx, -hy, 0.0),
        (hx, -hy, 0.0),
        (hx, hy, 0.0),
        (-hx, hy, 0.0),
        (-hx, -hy, height_m),
        (hx, -hy, height_m),
        (hx, hy, height_m),
        (-hx, hy, height_m),
    ]
    v = [bm.verts.new(c) for c in coords]
    bm.faces.new((v[3], v[2], v[1], v[0]))  # Bottom (-Z)
    bm.faces.new((v[4], v[5], v[6], v[7]))  # Top (+Z)
    bm.faces.new((v[0], v[1], v[5], v[4]))  # South (-Y)
    bm.faces.new((v[1], v[2], v[6], v[5]))  # East (+X)
    bm.faces.new((v[2], v[3], v[7], v[6]))  # North (+Y)
    bm.faces.new((v[3], v[0], v[4], v[7]))  # West (-X)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("UV1_Stencil")

    for face in bm.faces:
        n = face.normal
        abs_x, abs_y, abs_z = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if abs_z >= abs_x and abs_z >= abs_y:
                u0 = (p.x + 4.0) / 8.0
                v0 = (p.y + 4.0) / 8.0
            elif abs_x >= abs_y:
                u0 = (p.y + 4.0) / 8.0
                v0 = p.z / 8.0
            else:
                u0 = (p.x + 4.0) / 8.0
                v0 = p.z / 8.0
            loop[uv0].uv = (u0, v0)
            loop[uv1].uv = (0.002 + 0.996 * u0, 0.002 + 0.996 * v0)

    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    toolkit._link_exclusively(obj, col)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = False

    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True
    _set_white_byte_color(me, "Col")
    return obj


def _build_single_height(h: int) -> None:
    mesh_name = f"SM_FF_Foundation_Seamless_8x{h}"
    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    fbx_out = EXPORT_DIR / f"{mesh_name}.fbx"

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_stone = toolkit._build_pbr_material_from_paths("M_FF_DressedStoneFoundation", BC_TEX, NX_TEX, ORM_TEX)
    hero = _create_flush_foundation_mesh(mesh_name, float(h), mat_stone, export_col)

    ucx = mp.create_part(
        f"UCX_{mesh_name}_01",
        mp.bm_box((0.0, 0.0, 0.5 * float(h)), (8.0, 8.0, float(h))),
        mat_stone,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    tri_cnt = len(hero.data.polygons) * 2
    uv_names = [u.name for u in hero.data.uv_layers]
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        raise RuntimeError(f"cmd_validate_export failed for {mesh_name}: rc={rc}")
    print(f"[OK] Built & exported {mesh_name} (tris={tri_cnt}, uvs={uv_names})")


def _render_tiled_qa() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_Foundation_Seamless_8x1.blend"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    base_obj = bpy.data.objects["SM_FF_Foundation_Seamless_8x1"]
    col = bpy.data.collections.get("Export_Model") or scene.collection
    offsets = [(-4.0, -4.0, 0), (4.0, -4.0, 90), (-4.0, 4.0, 180), (4.0, 4.0, 270)]
    base_obj.location = Vector((offsets[0][0], offsets[0][1], 0.0))
    for ox, oy, yaw in offsets[1:]:
        dup = base_obj.copy()
        dup.data = base_obj.data
        dup.location = Vector((ox, oy, 0.0))
        dup.rotation_euler.z = math.radians(yaw)
        col.objects.link(dup)

    # Low grazing directional light to prove ZERO shadow V-groove along X=0 and Y=0 joints
    cam_d = bpy.data.cameras.new("TileQACam")
    cam_d.lens = 35.0
    cam = bpy.data.objects.new("TileQACam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((-9.5, -10.5, 6.2))
    toolkit._point_at(cam, Vector((0.0, 0.0, 0.8)))

    sun_d = bpy.data.lights.new("SunQA", "SUN")
    sun_d.energy = 3.2
    sun = bpy.data.objects.new("SunQA", sun_d)
    scene.collection.objects.link(sun)
    sun.location = Vector((12.0, -8.0, 6.5))
    toolkit._point_at(sun, Vector((0.0, 0.0, 1.0)))

    QA_PATH.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(QA_PATH)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered tiled 2x2 QA -> {QA_PATH}")


def main() -> int:
    for h in (1, 2, 4):
        _build_single_height(h)
    _render_tiled_qa()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
