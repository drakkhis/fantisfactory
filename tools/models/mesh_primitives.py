#!/usr/bin/env python3
"""
Shared BMesh primitive helpers, material loaders, and UE5 export pipeline glue
for FantisFactory procedural Blender 5.3.0 generators.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import blender_ue_toolkit as toolkit  # noqa: E402

WARM_OAK_BC = REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt" / "T_FF_WarmOak_BC.png"


def ensure_t0_materials() -> dict[str, bpy.types.Material]:
    """Ensure all Tier 0 architectural PBR & emissive materials exist in bpy.data.materials."""
    mats: dict[str, bpy.types.Material] = {}
    for name in (
        "M_FF_RoughStone",
        "M_FF_CastleBrick",
        "M_FF_TimberPlanks",
        "M_FF_WroughtIron",
        "M_FF_Copper",
        "M_FF_Brass",
    ):
        mat = bpy.data.materials.get(name)
        if mat is None:
            raise RuntimeError(f"Missing starter template material '{name}'.")
        mats[name] = mat

    if "M_FF_WarmOak" not in bpy.data.materials:
        mat_oak = toolkit._build_pbr_material("M_FF_WarmOak", "brown_planks_03")
        if WARM_OAK_BC.exists():
            for node in mat_oak.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image and "BaseColor" in node.image.name:
                    node.image = toolkit._load_image(WARM_OAK_BC, "sRGB")
        mats["M_FF_WarmOak"] = mat_oak
    else:
        mats["M_FF_WarmOak"] = bpy.data.materials["M_FF_WarmOak"]

    if "M_FF_Leather" not in bpy.data.materials:
        mats["M_FF_Leather"] = toolkit._build_pbr_material("M_FF_Leather", "brown_leather")
    else:
        mats["M_FF_Leather"] = bpy.data.materials["M_FF_Leather"]

    ember = bpy.data.materials.get("M_FF_EmberGlow") or bpy.data.materials.new("M_FF_EmberGlow")
    ember.use_nodes = True
    ember.use_fake_user = True
    nt = ember.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)
    bsdf.inputs["Base Color"].default_value = (0.08, 0.025, 0.008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.28, 0.03, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 6.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["M_FF_EmberGlow"] = ember
    return mats


def import_vanilla_ref(glb_path: Path, ref_col: bpy.types.Collection, prefix: str = "REF_Vanilla_") -> None:
    if not glb_path.exists():
        return
    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in existing:
            obj.name = f"{prefix}{obj.name}"
            toolkit._link_exclusively(obj, ref_col)
            obj.display_type = "WIRE"
            obj.hide_render = True


def create_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.02,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    toolkit._link_exclusively(obj, col)
    return obj


def bm_box(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    mat = Matrix.Translation(Vector(center)) @ rot_m @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm


def bm_beam(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width_x: float,
    width_y: float,
) -> bmesh.types.BMesh:
    v0 = Vector(p0)
    v1 = Vector(p1)
    delta = v1 - v0
    length = max(delta.length, 1e-4)
    mid = (v0 + v1) * 0.5
    quat = delta.normalized().to_track_quat("Z", "X")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((width_x, width_y, length, 1.0)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def bm_cylinder(
    center: tuple[float, float, float],
    radius1: float,
    depth: float,
    segments: int = 16,
    axis: str = "Z",
    radius2: float | None = None,
) -> bmesh.types.BMesh:
    r2 = radius1 if radius2 is None else radius2
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=r2,
        depth=depth,
    )
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_tube_ring(
    center: tuple[float, float, float],
    r_outer: float,
    r_inner: float,
    depth: float,
    segments: int = 20,
    axis: str = "Z",
) -> bmesh.types.BMesh:
    """Create a closed manifold hollow circular ring / rim."""
    bm = bmesh.new()
    hz = depth * 0.5
    rings: list[list[bmesh.types.BMVert]] = []
    for z, rad in ((-hz, r_outer), (hz, r_outer), (hz, r_inner), (-hz, r_inner)):
        ring = []
        for k in range(segments):
            th = 2.0 * math.pi * k / float(segments)
            ring.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), z)))
        rings.append(ring)
    for r_idx in range(4):
        n_idx = (r_idx + 1) % 4
        r0, r1 = rings[r_idx], rings[n_idx]
        for k in range(segments):
            k_next = (k + 1) % segments
            bm.faces.new((r0[k], r0[k_next], r1[k_next], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_frustum(
    z0: float,
    z1: float,
    hx0: float,
    hy0: float,
    hx1: float,
    hy1: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """8-corner chamfered octagonal frustum for stone piers and tapered hoods."""
    bm = bmesh.new()

    def _ring(z: float, hx: float, hy: float) -> list[bmesh.types.BMVert]:
        ch = min(hx, hy) * 0.24
        pts = [
            (cx - hx + ch, cy - hy, z),
            (cx + hx - ch, cy - hy, z),
            (cx + hx, cy - hy + ch, z),
            (cx + hx, cy + hy - ch, z),
            (cx + hx - ch, cy + hy, z),
            (cx - hx + ch, cy + hy, z),
            (cx - hx, cy + hy - ch, z),
            (cx - hx, cy - hy + ch, z),
        ]
        return [bm.verts.new(p) for p in pts]

    bot = _ring(z0, hx0, hy0)
    top = _ring(z1, hx1, hy1)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    return bm


def apply_box_uv(mesh: bpy.types.Mesh, texels_per_meter: float = 0.42) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * texels_per_meter, co.y * texels_per_meter
            elif ax >= ay and ax >= az:
                u, v = co.y * texels_per_meter, co.z * texels_per_meter
            else:
                u, v = co.x * texels_per_meter, co.z * texels_per_meter
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def add_socket_empties(
    export_col: bpy.types.Collection,
    sockets: list[tuple[str, tuple[float, float, float]]],
) -> None:
    """Add SOCKET_* Empty objects into Export_Model for UE5 Interchange socket import."""
    for sname, sloc in sockets:
        empty = bpy.data.objects.new(f"SOCKET_{sname}", None)
        empty.empty_display_type = "PLAIN_AXES"
        empty.empty_display_size = 0.25
        empty.location = Vector(sloc)
        empty.hide_render = True
        toolkit._link_exclusively(empty, export_col)


def finalize_and_export_hero(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    blend_out: Path,
    fbx_out: Path,
    icon_256: Path,
    icon_512: Path,
    cam_lens: float = 45.0,
    texels_per_meter: float = 0.42,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
) -> None:
    """Join parts, generate UV0/UV1, attach UCX hulls/sockets, save, export FBX, and render UI icons."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    apply_box_uv(hero.data, texels_per_meter=texels_per_meter)
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    for ucx_name, center, size in ucx_boxes:
        ucx = create_part(ucx_name, bm_box(center, size), mat_ucx, export_col, bevel_width=0.0)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    if sockets:
        add_socket_empties(export_col, sockets)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f}) m, "
        f"min=({mn[0]:.2f}, {mn[1]:.2f}, {mn[2]:.2f}), max=({mx[0]:.2f}, {mx[1]:.2f}, {mx[2]:.2f}), "
        f"tris~={tris}, mats={len(hero.data.materials)}, uvs={len(hero.data.uv_layers)}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
