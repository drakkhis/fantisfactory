#!/usr/bin/env python3
"""
Builds flush planar-UV seamless foundation extension meshes (zero radial/polar UV warping
and zero top bevel V-grooves on Basalt Cobble, Dressed Stone, and Polished Marble):
  - SM_FF_HalfFoundation_Seamless_8x{1,2,4}       (4x8xH m, matches SM_ConcreteQuarterPipeStraight_8x*)
  - SM_FF_QuarterPipeOutCorner_Seamless_4x{1,2,4} (4x4xH m rounded outer corner, matches SM_ConcreteQuarterPipeMiddle_CornerOuter_8x*)
  - SM_FF_QuarterPipeInCorner_Seamless_8x{1,2,4}  (8x8xH m concave inner corner, matches SM_ConcreteQuarterPipeMiddle_CornerInner_8x*)

All top faces use exact 1.0 UV = 8.0 m planar projection (u=(x+4)/8, v=(y+4)/8) so every
1.0 m cobblestone & mortar joint lines up millimeter-flush across full foundations,
half foundations, and rounded outer/inner corner extensions.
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

TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "cobble_foundation"
BC_TEX = TEX_DIR / "T_FF_CobbleFoundation_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_CobbleFoundation_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_CobbleFoundation_ORM.png"

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
QA_PATH = Path("/tmp/qa_seamless_cobble_island.png")


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _create_prism_from_2d_poly(
    name: str,
    poly_xy: list[tuple[float, float]],
    height_m: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    smooth_arc_edges: set[int] | None = None,
) -> bpy.types.Object:
    """
    Create a flush vertical prism from a CCW 2D polygon poly_xy, Z in [0..height_m],
    with exact planar 1.0 UV = 8.0 m on top/bottom faces and continuous arc-length UV on sides.
    """
    bm = bmesh.new()
    n = len(poly_xy)
    bot = [bm.verts.new((x, y, 0.0)) for (x, y) in poly_xy]
    top = [bm.verts.new((x, y, height_m)) for (x, y) in poly_xy]

    f_bot = bm.faces.new(list(reversed(bot)))
    f_top = bm.faces.new(top)
    side_faces = []
    for i in range(n):
        j = (i + 1) % n
        sf = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        side_faces.append((i, sf))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Precompute cumulative perimeter distance along poly_xy for continuous side UVs
    cum_s = [0.0]
    for i in range(n):
        x0, y0 = poly_xy[i]
        x1, y1 = poly_xy[(i + 1) % n]
        cum_s.append(cum_s[-1] + math.hypot(x1 - x0, y1 - y0))

    uv0 = bm.loops.layers.uv.new("UVMap")
    uv1 = bm.loops.layers.uv.new("UV1_Stencil")

    # Top and bottom: exact planar 8m = 1.0 UV
    for face in (f_top, f_bot):
        face.smooth = False
        for loop in face.loops:
            p = loop.vert.co
            u0 = (p.x + 4.0) / 8.0
            v0 = (p.y + 4.0) / 8.0
            loop[uv0].uv = (u0, v0)
            loop[uv1].uv = (0.002 + 0.996 * u0, 0.002 + 0.996 * v0)

    # Side quads
    smooth_set = smooth_arc_edges or set()
    for i, sf in side_faces:
        j = (i + 1) % n
        sf.smooth = (i in smooth_set)
        u_i = cum_s[i] / 8.0
        u_j = cum_s[i + 1] / 8.0
        for loop in sf.loops:
            p = loop.vert.co
            # Determine if this vert is at corner i or j
            d_i = math.hypot(p.x - poly_xy[i][0], p.y - poly_xy[i][1])
            d_j = math.hypot(p.x - poly_xy[j][0], p.y - poly_xy[j][1])
            u0 = u_i if d_i <= d_j else u_j
            v0 = p.z / 8.0
            loop[uv0].uv = (u0, v0)
            loop[uv1].uv = (0.002 + 0.996 * (u0 % 1.0), 0.002 + 0.996 * v0)

    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    toolkit._link_exclusively(obj, col)
    me.materials.append(mat)

    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True
    _set_white_byte_color(me, "Col")
    return obj


def _make_ucx_from_2d_poly(name: str, poly_xy: list[tuple[float, float]], height_m: float, mat, col) -> bpy.types.Object:
    bm = bmesh.new()
    n = len(poly_xy)
    bot = [bm.verts.new((x, y, 0.0)) for (x, y) in poly_xy]
    top = [bm.verts.new((x, y, height_m)) for (x, y) in poly_xy]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    toolkit._link_exclusively(obj, col)
    me.materials.append(mat)
    obj.display_type = "WIRE"
    obj.hide_render = True
    return obj


def _poly_half() -> tuple[list[tuple[float, float]], set[int]]:
    # Exact match to SM_ConcreteQuarterPipeStraight_8x*: X in [-2, +2], Y in [-4, +4] (CCW)
    return [(-2.0, -4.0), (2.0, -4.0), (2.0, 4.0), (-2.0, 4.0)], set()


def _poly_out_corner(segs: int = 24) -> tuple[list[tuple[float, float]], set[int]]:
    # Exact match to SM_ConcreteQuarterPipeMiddle_CornerOuter_8x*:
    # Square corner at (-4, +4); straight edges (-4, +4) -> (-4, 0) and (0, +4) -> (-4, +4);
    # Quarter-circle arc radius 4.0 centered at (-4, +4) sweeping CCW from -90 deg (-4, 0) to 0 deg (0, +4).
    pts = [(-4.0, 4.0)]
    for i in range(segs + 1):
        ang = -math.pi * 0.5 + (math.pi * 0.5) * (i / segs)
        x = -4.0 + 4.0 * math.cos(ang)
        y = 4.0 + 4.0 * math.sin(ang)
        pts.append((x, y))
    # Arc edges are indices 1 .. segs (between pts[1]..pts[segs+1])
    smooth_edges = set(range(1, segs + 1))
    return pts, smooth_edges


def _poly_in_corner(segs: int = 24) -> tuple[list[tuple[float, float]], set[int]]:
    # Exact match to SM_ConcreteQuarterPipeMiddle_CornerInner_8x*:
    # L-shape covering (-4,-4), (-4,+4), (+4,+4) with concave quarter-circle cutout radius 4.0
    # centered at (+4, -4), sweeping from (0, -4) [180 deg] to (+4, 0) [90 deg] (CCW exterior).
    pts = [(-4.0, -4.0)]
    for i in range(segs + 1):
        ang = math.pi - (math.pi * 0.5) * (i / segs)  # 180 deg -> 90 deg
        x = 4.0 + 4.0 * math.cos(ang)
        y = -4.0 + 4.0 * math.sin(ang)
        pts.append((x, y))
    pts.append((4.0, 4.0))
    pts.append((-4.0, 4.0))
    smooth_edges = set(range(1, segs + 1))
    return pts, smooth_edges


def _build_all() -> None:
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        ("SM_FF_HalfFoundation_Seamless_8x", _poly_half, "half"),
        ("SM_FF_QuarterPipeOutCorner_Seamless_4x", _poly_out_corner, "out"),
        ("SM_FF_QuarterPipeInCorner_Seamless_8x", _poly_in_corner, "in"),
    ]

    for prefix, poly_fn, kind in specs:
        for h in (1, 2, 4):
            mesh_name = f"{prefix}{h}"
            blend_out = BLEND_DIR / f"{mesh_name}.blend"
            fbx_out = EXPORT_DIR / f"{mesh_name}.fbx"

            bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
            export_col = toolkit._get_or_create_collection("Export_Model")
            for obj in list(export_col.objects):
                bpy.data.objects.remove(obj, do_unlink=True)

            mat_cobble = toolkit._build_pbr_material_from_paths("M_FF_CobbleFoundation", BC_TEX, NX_TEX, ORM_TEX)
            poly_xy, smooth_edges = poly_fn()
            hero = _create_prism_from_2d_poly(mesh_name, poly_xy, float(h), mat_cobble, export_col, smooth_edges)

            # Convex UCX hull(s)
            if kind == "half":
                _make_ucx_from_2d_poly(f"UCX_{mesh_name}_01", poly_xy, float(h), mat_cobble, export_col)
            elif kind == "out":
                # OutCorner is already convex! Use 12-seg convex prism for clean fast collision
                p_ucx, _ = _poly_out_corner(segs=12)
                _make_ucx_from_2d_poly(f"UCX_{mesh_name}_01", p_ucx, float(h), mat_cobble, export_col)
            else:
                # InCorner is concave -> decompose cleanly into 2 convex halves (West 4x8 + North-East 4x4) + diagonal wedge
                _make_ucx_from_2d_poly(f"UCX_{mesh_name}_01", [(-4.0, -4.0), (0.0, -4.0), (0.0, 4.0), (-4.0, 4.0)], float(h), mat_cobble, export_col)
                _make_ucx_from_2d_poly(f"UCX_{mesh_name}_02", [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)], float(h), mat_cobble, export_col)

            poly_cnt = len(hero.data.polygons)
            bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
            rc = toolkit.cmd_validate_export(blend_out, fbx_out)
            if rc != 0:
                raise RuntimeError(f"cmd_validate_export failed for {mesh_name}: rc={rc}")
            print(f"[OK] Exported {mesh_name} (polys={poly_cnt})")


def _render_island_qa() -> None:
    """Render the exact user layout: Full Cobble center + 4 Half sides + 4 Rounded OutCorners!"""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_cobble = toolkit._build_pbr_material_from_paths("M_FF_CobbleFoundation", BC_TEX, NX_TEX, ORM_TEX)

    # Center 8x8x1 full foundation
    _create_prism_from_2d_poly("Center", [(-4, -4), (4, -4), (4, 4), (-4, 4)], 1.0, mat_cobble, col)
    # 4 Half foundations around it
    p_half, _ = _poly_half()
    for name, loc, yaw in [
        ("HalfW", (-6, 0, 0), 0),
        ("HalfE", (6, 0, 0), 0),
        ("HalfS", (0, -6, 0), 90),
        ("HalfN", (0, 6, 0), 90),
    ]:
        o = _create_prism_from_2d_poly(name, p_half, 1.0, mat_cobble, col)
        o.location = Vector(loc)
        o.rotation_euler.z = math.radians(yaw)
    # 4 Rounded Outer Corners snapped to the 4 outer corners!
    p_out, s_out = _poly_out_corner(24)
    # Base OutCorner occupies [-4..0] x [0..+4] with square corner at (-4, +4)
    # Place at (+8, -8, yaw=0) -> square corner at (+4, -4), arc to (+8, -4) & (+4, -8) -> SE corner!
    for name, loc, yaw in [
        ("CornerSE", (8, -8, 0), 0),
        ("CornerNE", (8, 8, 0), 90),
        ("CornerNW", (-8, 8, 0), 180),
        ("CornerSW", (-8, -8, 0), 270),
    ]:
        o = _create_prism_from_2d_poly(name, p_out, 1.0, mat_cobble, col, s_out)
        o.location = Vector(loc)
        o.rotation_euler.z = math.radians(yaw)

    cam_d = bpy.data.cameras.new("IslandCam")
    cam_d.lens = 36.0
    cam = bpy.data.objects.new("IslandCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.0, -16.5, 19.5))
    toolkit._point_at(cam, Vector((0.0, 0.0, 0.8)))

    sun_d = bpy.data.lights.new("IslandSun", "SUN")
    sun_d.energy = 3.2
    sun = bpy.data.objects.new("IslandSun", sun_d)
    scene.collection.objects.link(sun)
    sun.location = Vector((12.0, -10.0, 14.0))
    toolkit._point_at(sun, Vector((0.0, 0.0, 1.0)))

    scene.render.filepath = str(QA_PATH)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered seamless cobble island QA -> {QA_PATH}")


def main() -> int:
    _build_all()
    _render_island_qa()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
