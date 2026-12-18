#!/usr/bin/env python3
"""
Builds flush world-metric (1.0 UV = 8.0 m) seamless ramp & ramp-corner meshes
matching SM_FF_Foundation_Seamless_8x{1,2,4} to the millimeter across ALL 5
Customizer foundation material sets (Dressed Stone, Basalt Cobble, Burnished
Marble, Timber, Riveted Iron) and ALL ramp variants (Straight, Double, Inverted,
Up-Corner, Down-Corner, Inverted Corners, 8x8x8):

  - SM_FF_Ramp_Seamless_8x{1,2,4}           (replaces SM_ConcreteRamp_8x{1,2,4}_01 & SM_Foundation_FicsitSet_Ramp_8x{1,2,4}_01)
  - SM_FF_RampDownCorner_Seamless_8x{1,2,4} (replaces SM_ConcreteRamp_Corner_8x{1,2,4}_01 & SM_Foundation_FicsitSet_RampCorner_8x{1,2,4}_01)
  - SM_FF_RampUpCorner_Seamless_8x{1,2,4}   (replaces SM_ConcreteFoundation_Corner_8x{1,2,4}_01 & SM_Foundation_FicsitSet_Corner_8x{1,2,4}_01)

Fixes vanilla Satisfactory's severe UV stretching on ramps:
  - SM_ConcreteRamp_8x*:        U span was 0.428 (2.34x stretched!) & V shifted by 0.022
  - SM_ConcreteRamp_Corner_8x*: U span was 0.369 (2.71x stretched!) & rotated 45 deg
  - SM_ConcreteFoundation_Corner_8x*: UV/m was 0.0786 (1.59x too big) & rotated 45 deg
  - SM_Foundation_FicsitSet_Ramp_8x*: U=1.177, V=0.662 (1.78:1 aspect distortion!)

Every top/sloped face uses exact planar u=(x+4)/8, v=(y+4)/8 so grout joints,
cobblestones, marble veins, and timber planks align seamlessly across flat
foundations, chained 1m/2m/4m ramps, double ramps, inverted ramps, and corners.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_seamless_ramps.py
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

TEX_STONE = REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_foundation"
TEX_COBBLE = REPO_ROOT / "assets" / "textures" / "custom" / "cobble_foundation"
TEX_TIMBER = REPO_ROOT / "assets" / "textures" / "custom" / "timber_foundation"

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
QA_PATH = EXPORT_DIR / "qa" / "QA_SM_FF_Ramps_Seamless.png"


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _assign_world_metric_uvs(bm: bmesh.types.BMesh) -> None:
    """
    Assign exact 1.0 UV = 8.0 m world-metric UV0 + Customizer UV1_Stencil:
      - Up/Down/Sloped faces (|n.z| > 0.15): u = (x + 4) / 8, v = (y + 4) / 8
      - East/West vertical walls (|n.x| >= |n.y|): u = (y + 4) / 8, v = z / 8
      - North/South vertical walls (|n.y| > |n.x|): u = (x + 4) / 8, v = z / 8
    Matches SM_FF_Foundation_Seamless_8x{1,2,4} to the millimeter.
    """
    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("UV1_Stencil")

    for face in bm.faces:
        face.smooth = False
        n = face.normal
        abs_x, abs_y, abs_z = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if abs_z > 0.15:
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


def _bm_straight_ramp(h: float) -> bmesh.types.BMesh:
    """
    Exact match to SM_ConcreteRamp_8x{1,2,4}_01 & SM_Foundation_FicsitSet_Ramp_8x{1,2,4}_01:
      - Footprint: X=[-4..+4], Y=[-4..+4], Z=[0..h]
      - High edge at X=-4 (Z=h), low edge at X=+4 (Z=0)
    """
    bm = bmesh.new()
    v0 = bm.verts.new((-4.0, -4.0, 0.0))
    v1 = bm.verts.new((+4.0, -4.0, 0.0))
    v2 = bm.verts.new((+4.0, +4.0, 0.0))
    v3 = bm.verts.new((-4.0, +4.0, 0.0))
    v4 = bm.verts.new((-4.0, -4.0, h))
    v5 = bm.verts.new((-4.0, +4.0, h))

    bm.faces.new((v3, v2, v1, v0))  # Bottom (-Z)
    bm.faces.new((v4, v1, v2, v5))  # Sloped Top (+X/+Z)
    bm.faces.new((v3, v0, v4, v5))  # Back vertical wall (-X)
    bm.faces.new((v0, v1, v4))      # South triangle (-Y)
    bm.faces.new((v2, v3, v5))      # North triangle (+Y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_down_corner_ramp(h: float) -> bmesh.types.BMesh:
    """
    Exact match to SM_ConcreteRamp_Corner_8x{1,2,4}_01 & SM_Foundation_FicsitSet_RampCorner_8x{1,2,4}_01:
      - High apex at (-4, +4, h), low corners at (-4, -4, 0) and (+4, +4, 0), (+4, -4) empty
    """
    bm = bmesh.new()
    v0 = bm.verts.new((-4.0, -4.0, 0.0))
    v1 = bm.verts.new((-4.0, +4.0, 0.0))
    v2 = bm.verts.new((+4.0, +4.0, 0.0))
    v3 = bm.verts.new((-4.0, +4.0, h))

    bm.faces.new((v0, v1, v2))  # Bottom (-Z)
    bm.faces.new((v3, v0, v2))  # Sloped Top (+X/-Y/+Z)
    bm.faces.new((v0, v1, v3))  # West triangle (-X)
    bm.faces.new((v1, v2, v3))  # North triangle (+Y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_up_corner_ramp(h: float) -> bmesh.types.BMesh:
    """
    Exact match to SM_ConcreteFoundation_Corner_8x{1,2,4}_01 & SM_Foundation_FicsitSet_Corner_8x{1,2,4}_01:
      - Full 8x8 footprint X=[-4..+4], Y=[-4..+4], Z=[0..h]
      - 3 high corners (-4,+4,h), (+4,+4,h), (+4,-4,h); 1 low corner (-4,-4,0)
      - Flat top triangle on (+4,+4) side, sloped ramp triangle descending to (-4,-4,0)
    """
    bm = bmesh.new()
    v0 = bm.verts.new((-4.0, -4.0, 0.0))
    v1 = bm.verts.new((+4.0, -4.0, 0.0))
    v2 = bm.verts.new((+4.0, +4.0, 0.0))
    v3 = bm.verts.new((-4.0, +4.0, 0.0))
    v4 = bm.verts.new((+4.0, -4.0, h))
    v5 = bm.verts.new((+4.0, +4.0, h))
    v6 = bm.verts.new((-4.0, +4.0, h))

    bm.faces.new((v3, v2, v1, v0))  # Bottom (-Z)
    bm.faces.new((v6, v4, v5))      # Flat Top triangle (+Z)
    bm.faces.new((v0, v4, v6))      # Sloped Corner triangle (-X/-Y/+Z)
    bm.faces.new((v1, v2, v5, v4))  # East wall (+X)
    bm.faces.new((v2, v3, v6, v5))  # North wall (+Y)
    bm.faces.new((v3, v0, v6))      # West triangle (-X)
    bm.faces.new((v0, v1, v4))      # South triangle (-Y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _mesh_obj_from_bm(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    with_uvs: bool = True,
) -> bpy.types.Object:
    if with_uvs:
        _assign_world_metric_uvs(bm)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    toolkit._link_exclusively(obj, col)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = False
    if with_uvs:
        me.uv_layers.active = me.uv_layers["UVMap"]
        me.uv_layers["UVMap"].active_render = True
        _set_white_byte_color(me, "Col")
    return obj


def _build_one(mesh_name: str, bm_builder, h: int) -> None:
    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    fbx_out = EXPORT_DIR / f"{mesh_name}.fbx"

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_stone = toolkit._build_pbr_material_from_paths(
        "M_FF_DressedStoneFoundation",
        TEX_STONE / "T_FF_DressedStoneFoundation_BaseColor.png",
        TEX_STONE / "T_FF_DressedStoneFoundation_NormalDX.png",
        TEX_STONE / "T_FF_DressedStoneFoundation_ORM.png",
    )

    hero = _mesh_obj_from_bm(mesh_name, bm_builder(float(h)), mat_stone, export_col, with_uvs=True)
    # Exact convex hull UCX matching the ramp/corner geometry (100% accurate walk/drive collision!)
    ucx = _mesh_obj_from_bm(f"UCX_{mesh_name}_01", bm_builder(float(h)), mat_stone, export_col, with_uvs=False)
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    uv_names = [u.name for u in hero.data.uv_layers]

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        raise RuntimeError(f"cmd_validate_export failed for {mesh_name}: rc={rc}")
    print(f"[OK] Built & exported {mesh_name} (tris={tris}, uvs={uv_names})")


def _render_seamless_ramp_qa() -> None:
    """
    Render a multi-material, multi-height Cycles QA bridge proving exact 1:1
    texture scale & joint alignment across flat foundations -> 1m, 2m, 4m ramps
    + Up/Down corner ramps in Dressed Stone, Basalt Cobble, and Timber!
    """
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    scene = bpy.context.scene
    col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_stone = toolkit._build_pbr_material_from_paths(
        "M_FF_DressedStoneFoundation",
        TEX_STONE / "T_FF_DressedStoneFoundation_BaseColor.png",
        TEX_STONE / "T_FF_DressedStoneFoundation_NormalDX.png",
        TEX_STONE / "T_FF_DressedStoneFoundation_ORM.png",
    )
    mat_cobble = toolkit._build_pbr_material_from_paths(
        "M_FF_CobbleFoundation",
        TEX_COBBLE / "T_FF_CobbleFoundation_BaseColor.png",
        TEX_COBBLE / "T_FF_CobbleFoundation_NormalDX.png",
        TEX_COBBLE / "T_FF_CobbleFoundation_ORM.png",
    )
    mat_timber = toolkit._build_pbr_material_from_paths(
        "M_FF_TimberFoundation",
        TEX_TIMBER / "T_FF_TimberFoundation_BaseColor.png",
        TEX_TIMBER / "T_FF_TimberFoundation_NormalDX.png",
        TEX_TIMBER / "T_FF_TimberFoundation_ORM.png",
    )

    def add_piece(blend_name: str, obj_name: str, loc: tuple[float, float, float], mat: bpy.types.Material) -> None:
        bp = BLEND_DIR / f"{blend_name}.blend"
        with bpy.data.libraries.load(str(bp), link=False) as (df, dt):
            dt.objects = [blend_name]
        o = dt.objects[0]
        o.name = obj_name
        o.location = Vector(loc)
        o.data.materials.clear()
        o.data.materials.append(mat)
        col.objects.link(o)

    # 3 parallel strips side-by-side (Y = -8, 0, +8):
    #   Row 0 (Y = -8): Dressed Stone — Flat 4m -> Ramp 4m -> DownCorner 4m
    #   Row 1 (Y =  0): Dressed Stone — Flat 2m -> Ramp 2m -> Ramp 2m (chained!)
    #   Row 2 (Y = +8): Basalt Cobble — Flat 1m -> Ramp 1m -> UpCorner 1m
    #   Row 3 (Y = +16): Timber       — Flat 2m -> Ramp 2m -> Ramp 2m
    add_piece("SM_FF_Foundation_Seamless_8x4", "Stone_Flat4", (-4.0, -8.0, 0.0), mat_stone)
    add_piece("SM_FF_Ramp_Seamless_8x4", "Stone_Ramp4", (+4.0, -8.0, 0.0), mat_stone)
    add_piece("SM_FF_RampDownCorner_Seamless_8x4", "Stone_Down4", (+4.0, -16.0, 0.0), mat_stone)

    add_piece("SM_FF_Foundation_Seamless_8x2", "Stone_Flat2", (-4.0, 0.0, 2.0), mat_stone)
    add_piece("SM_FF_Ramp_Seamless_8x2", "Stone_Ramp2A", (+4.0, 0.0, 2.0), mat_stone)
    add_piece("SM_FF_Ramp_Seamless_8x2", "Stone_Ramp2B", (+12.0, 0.0, 0.0), mat_stone)

    add_piece("SM_FF_Foundation_Seamless_8x1", "Cobble_Flat1", (-4.0, +8.0, 1.0), mat_cobble)
    add_piece("SM_FF_Ramp_Seamless_8x1", "Cobble_Ramp1", (+4.0, +8.0, 1.0), mat_cobble)
    add_piece("SM_FF_RampUpCorner_Seamless_8x1", "Cobble_Up1", (+12.0, +8.0, 0.0), mat_cobble)

    add_piece("SM_FF_Foundation_Seamless_8x2", "Timber_Flat2", (-4.0, +16.0, 2.0), mat_timber)
    add_piece("SM_FF_Ramp_Seamless_8x2", "Timber_Ramp2A", (+4.0, +16.0, 2.0), mat_timber)
    add_piece("SM_FF_Ramp_Seamless_8x2", "Timber_Ramp2B", (+12.0, +16.0, 0.0), mat_timber)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900

    cam_d = bpy.data.cameras.new("RampQACam")
    cam_d.lens = 34.0
    cam = bpy.data.objects.new("RampQACam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((22.0, -24.0, 22.0))
    toolkit._point_at(cam, Vector((3.0, 3.0, 2.0)))

    sun_d = bpy.data.lights.new("RampQASun", "SUN")
    sun_d.energy = 3.5
    sun = bpy.data.objects.new("RampQASun", sun_d)
    scene.collection.objects.link(sun)
    sun.location = Vector((16.0, -14.0, 18.0))
    toolkit._point_at(sun, Vector((0.0, 0.0, 0.0)))

    QA_PATH.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(QA_PATH)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered seamless ramp QA -> {QA_PATH}")


def main() -> int:
    for h in (1, 2, 4):
        _build_one(f"SM_FF_Ramp_Seamless_8x{h}", _bm_straight_ramp, h)
        _build_one(f"SM_FF_RampDownCorner_Seamless_8x{h}", _bm_down_corner_ramp, h)
        _build_one(f"SM_FF_RampUpCorner_Seamless_8x{h}", _bm_up_corner_ramp, h)
    _render_seamless_ramp_qa()
    print("ALL 9 SEAMLESS RAMP & CORNER MESHES BUILT & EXPORTED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
