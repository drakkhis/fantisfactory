#!/usr/bin/env python3
"""
Phase 1: Headless Blender 5.3 script to prepare and render a procedural low-poly
base mesh into studio RGBA beauty + normalized linear depth maps for ComfyUI 3D refinement.

Usage:
  blender -b -P render_base_views.py -- --blend <low.blend> --out-dir <dir> [options]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Prepare and render base mesh views + depth maps")
    parser.add_argument("--blend", required=True, help="Path to source low-poly .blend file")
    parser.add_argument("--out-dir", required=True, help="Output directory for renders and metadata")
    parser.add_argument("--asset-name", default=None, help="Asset prefix (defaults to blend stem)")
    parser.add_argument("--mode", choices=("single", "multiview"), default="single")
    parser.add_argument("--view", choices=("iso", "front"), default="iso", help="Single-view angle")
    parser.add_argument("--size", type=int, default=1024, help="Square render resolution (default: 1024)")
    parser.add_argument("--samples", type=int, default=32, help="Cycles samples for beauty render")
    parser.add_argument("--device", choices=("optix", "cuda", "cpu"), default="optix")
    parser.add_argument("--low-object", default=None, help="Specific mesh object name to render")
    parser.add_argument("--ensure-uv", action="store_true", help="Auto-unwrap UVMap if missing")
    parser.add_argument("--ensure-vcolor", action="store_true", help="Create Face Corner Byte Color if missing")
    parser.add_argument("--save-prepped", default=None, help="Optional path to save modified .blend")
    return parser.parse_args(argv)


def _configure_cycles_device(scene: bpy.types.Scene, requested: str) -> str:
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    if requested == "cpu":
        scene.cycles.device = "CPU"
        return "CPU"

    order = ["OPTIX", "CUDA"] if requested == "optix" else ["CUDA"]
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpu_devices = [d for d in prefs.devices if d.type == backend]
            if gpu_devices:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                return backend
        except Exception:
            continue

    scene.cycles.device = "CPU"
    return "CPU"


def _collect_target_meshes(low_object: str | None) -> list[bpy.types.Object]:
    if low_object:
        obj = bpy.data.objects.get(low_object)
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Requested --low-object '{low_object}' not found or not a MESH.")
        return [obj]

    export_col = bpy.data.collections.get("Export_Model")
    if export_col is not None:
        meshes = [o for o in export_col.all_objects if o.type == "MESH"]
        sm_meshes = [o for o in meshes if o.name.startswith("SM_")]
        if sm_meshes:
            return sm_meshes
        non_col = [o for o in meshes if not o.name.startswith(("UCX_", "REF_"))]
        if non_col:
            return non_col

    meshes = [
        o
        for o in bpy.context.scene.objects
        if o.type == "MESH" and not o.name.startswith(("REF_", "UCX_", "SOCKET_")) and not o.hide_render
    ]
    if not meshes:
        raise RuntimeError("No renderable target MESH objects found in scene.")
    return meshes


def _ensure_uv_map(obj: bpy.types.Object) -> bool:
    if len(obj.data.uv_layers) > 0:
        return False
    obj.hide_viewport = False
    obj.hide_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    uv_layer = obj.data.uv_layers.new(name="UVMap")
    obj.data.uv_layers.active = uv_layer
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    return True


def _ensure_byte_color(obj: bpy.types.Object) -> bool:
    mesh = obj.data
    existing = [a for a in mesh.color_attributes if a.domain == "CORNER" and a.data_type == "BYTE_COLOR"]
    if existing:
        return False
    attr = mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    n_items = len(attr.data)
    if n_items > 0:
        attr.data.foreach_set("color", [1.0, 1.0, 1.0, 1.0] * n_items)
    mesh.color_attributes.active_color = attr
    return True


def _inspect_targets(targets: list[bpy.types.Object]) -> dict[str, Any]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    pts: list[Vector] = []
    total_tris = 0
    uv_info: list[dict[str, Any]] = []
    vcolor_info: list[dict[str, Any]] = []

    for obj in targets:
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        eval_mesh.calc_loop_triangles()
        total_tris += len(eval_mesh.loop_triangles)
        for v in eval_mesh.vertices:
            pts.append(obj.matrix_world @ v.co)
        eval_obj.to_mesh_clear()

        uv_names = [u.name for u in obj.data.uv_layers]
        in_bounds = True
        if obj.data.uv_layers.active is not None:
            data = obj.data.uv_layers.active.data
            if len(data) > 0:
                u_vals = [d.uv[0] for d in data]
                v_vals = [d.uv[1] for d in data]
                in_bounds = (
                    min(u_vals) >= -1e-4
                    and max(u_vals) <= 1.0 + 1e-4
                    and min(v_vals) >= -1e-4
                    and max(v_vals) <= 1.0 + 1e-4
                )
        uv_info.append({"object": obj.name, "uv_layers": uv_names, "active_in_unit_0_1": in_bounds})

        byte_attrs = [
            a.name
            for a in obj.data.color_attributes
            if a.domain == "CORNER" and a.data_type == "BYTE_COLOR"
        ]
        vcolor_info.append({"object": obj.name, "corner_byte_color_attrs": byte_attrs})

    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    ctr = [(mn[i] + mx[i]) * 0.5 for i in range(3)]

    scene = bpy.context.scene
    ucx_objs = [o.name for o in scene.objects if o.name.startswith("UCX_")]
    socket_objs = [o.name for o in scene.objects if o.name.startswith("SOCKET_")]

    return {
        "unit_scale": float(scene.unit_settings.scale_length),
        "target_objects": [o.name for o in targets],
        "triangle_count": int(total_tris),
        "world_aabb_min": mn,
        "world_aabb_max": mx,
        "world_aabb_size": sz,
        "world_aabb_center": ctr,
        "uv_info": uv_info,
        "vertex_color_info": vcolor_info,
        "ucx_objects": ucx_objs,
        "socket_objects": socket_objs,
    }


def _point_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _camera_axes_from_dir(view_dir: Vector) -> tuple[Vector, Vector, Vector]:
    """Return (cam_forward, cam_right, cam_up) unit vectors for a look direction."""
    fwd = view_dir.normalized()
    up_ref = Vector((0.0, 0.0, 1.0))
    if abs(fwd.dot(up_ref)) > 0.99:
        up_ref = Vector((0.0, 1.0, 0.0))
    right = fwd.cross(up_ref).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


def _compute_camera_distance(
    corners: list[Vector],
    center: Vector,
    view_dir: Vector,
    fov_deg: float,
    pad_factor: float = 1.15,
) -> tuple[float, float, float]:
    """Compute camera distance and (near_z, far_z) to fit bounding box cleanly."""
    fwd, right, up = _camera_axes_from_dir(view_dir)
    half_w = max(abs((c - center).dot(right)) for c in corners)
    half_h = max(abs((c - center).dot(up)) for c in corners)
    half_d = max(abs((c - center).dot(fwd)) for c in corners)
    half_tan = math.tan(math.radians(fov_deg) * 0.5)
    dist = max(half_w, half_h, 1e-4) * pad_factor / half_tan + half_d
    near_z = max(1e-4, dist - half_d * 1.1)
    far_z = dist + half_d * 1.1
    return dist, near_z, far_z


def _create_studio_rig(center: Vector, diag: float) -> tuple[bpy.types.Collection, bpy.types.Object]:
    rig_col = bpy.data.collections.new("_AI_BakePrep_Rig")
    bpy.context.scene.collection.children.link(rig_col)

    cam_data = bpy.data.cameras.new("_AI_BakePrep_Cam")
    cam_data.lens_unit = "FOV"
    cam_data.clip_start = max(1e-4, diag * 0.005)
    cam_data.clip_end = max(100.0, diag * 50.0)
    cam_obj = bpy.data.objects.new("_AI_BakePrep_Cam", cam_data)
    rig_col.objects.link(cam_obj)

    scale = max(diag, 1.0)
    energy_scale = (scale / 3.0) ** 2
    lights = [
        ("_AI_KeyLight", Vector((1.4, -1.3, 1.6)), 380.0 * energy_scale, 0.9 * scale, (1.0, 0.96, 0.92)),
        ("_AI_FillLight", Vector((-1.5, -1.0, 0.9)), 180.0 * energy_scale, 1.2 * scale, (0.86, 0.92, 1.0)),
        ("_AI_RimLight", Vector((-0.9, 1.6, 1.3)), 240.0 * energy_scale, 0.8 * scale, (0.90, 0.95, 1.0)),
    ]
    for name, offset, energy, area_size, color in lights:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = area_size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = center + offset.normalized() * (scale * 1.8)
        _point_at(lobj, center)
        rig_col.objects.link(lobj)

    return rig_col, cam_obj


def _create_depth_material(near_z: float, far_z: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name="_AI_DepthOverrideMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    cam_data = nt.nodes.new("ShaderNodeCameraData")
    cam_data.location = (-480, 0)

    map_range = nt.nodes.new("ShaderNodeMapRange")
    map_range.location = (-220, 0)
    map_range.clamp = True
    map_range.inputs["From Min"].default_value = float(near_z)
    map_range.inputs["From Max"].default_value = float(far_z)
    map_range.inputs["To Min"].default_value = 1.0
    map_range.inputs["To Max"].default_value = 0.0

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (40, 0)
    emit.inputs["Strength"].default_value = 1.0

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (280, 0)

    nt.links.new(cam_data.outputs["View Z Depth"], map_range.inputs["Value"])
    nt.links.new(map_range.outputs["Result"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _ensure_neutral_world() -> bpy.types.World:
    world = bpy.data.worlds.new("_AI_BakePrep_World")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def main() -> int:
    args = _parse_args()
    blend_path = Path(args.blend).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    asset_name = args.asset_name or blend_path.stem

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    backend = _configure_cycles_device(scene, args.device)
    print(f"[INFO] Cycles backend: {backend}")

    targets = _collect_target_meshes(args.low_object)
    target_set = {o.as_pointer() for o in targets}

    mutated = False
    if args.ensure_uv:
        for obj in targets:
            if _ensure_uv_map(obj):
                mutated = True
                print(f"[INFO] Created Smart UVMap on {obj.name} (island_margin=0.02)")
    if args.ensure_vcolor:
        for obj in targets:
            if _ensure_byte_color(obj):
                mutated = True
                print(f"[INFO] Created Face Corner Byte Color 'Col' on {obj.name}")

    if args.save_prepped:
        prepped_path = Path(args.save_prepped).resolve()
        prepped_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(prepped_path))
        print(f"[OK] Saved prepped blend (mutated={mutated}) -> {prepped_path}")

    meta = _inspect_targets(targets)
    mn = Vector(meta["world_aabb_min"])
    mx = Vector(meta["world_aabb_max"])
    center = Vector(meta["world_aabb_center"])
    size_vec = Vector(meta["world_aabb_size"])
    diag = max(size_vec.length, 0.01)

    corners = [
        Vector((x, y, z))
        for x in (mn.x, mx.x)
        for y in (mn.y, mx.y)
        for z in (mn.z, mx.z)
    ]

    # Hide all non-target meshes & existing lights during beauty/depth rendering
    for obj in scene.objects:
        if obj.type == "MESH":
            is_target = obj.as_pointer() in target_set
            obj.hide_render = not is_target
            if is_target:
                obj.hide_viewport = False
        elif obj.type == "LIGHT":
            obj.hide_render = True

    rig_col, cam_obj = _create_studio_rig(center, diag)
    scene.camera = cam_obj
    scene.world = _ensure_neutral_world()

    scene.render.resolution_x = args.size
    scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"

    if args.mode == "single":
        fov_deg = 36.0
        pad = 1.15
        if args.view == "iso":
            # Look from +X, -Y, +Z toward center (matches FantisFactory isometric hero view)
            view_dir = Vector((-1.0, 1.0, -0.58)).normalized()
        else:
            view_dir = Vector((0.0, 1.0, -0.12)).normalized()
        views = [("single", view_dir)]
    else:
        # Fixed 90-deg CCW orbit rig matching Pixal3DMultiViewConditioning (fov=20 deg)
        fov_deg = 20.0
        pad = 1.12
        views = [
            ("front", Vector((0.0, 1.0, 0.0))),
            ("left", Vector((-1.0, 0.0, 0.0))),
            ("back", Vector((0.0, -1.0, 0.0))),
            ("right", Vector((1.0, 0.0, 0.0))),
        ]

    cam_obj.data.angle = math.radians(fov_deg)

    # For multiview, lock constant distance across all 4 views so object scale matches everywhere
    cam_params: dict[str, tuple[Vector, float, float, float]] = {}
    max_dist = 0.0
    for tag, vdir in views:
        d, nz, fz = _compute_camera_distance(corners, center, vdir, fov_deg, pad_factor=pad)
        cam_params[tag] = (vdir, d, nz, fz)
        if d > max_dist:
            max_dist = d

    if args.mode == "multiview":
        for tag in list(cam_params.keys()):
            vdir, _, _, _ = cam_params[tag]
            fwd, _, _ = _camera_axes_from_dir(vdir)
            half_d = max(abs((c - center).dot(fwd)) for c in corners)
            cam_params[tag] = (vdir, max_dist, max(1e-4, max_dist - half_d * 1.1), max_dist + half_d * 1.1)

    rendered_views: dict[str, dict[str, str]] = {}
    view_layer = bpy.context.view_layer
    orig_view_transform = scene.view_settings.view_transform

    for tag, (vdir, dist, near_z, far_z) in cam_params.items():
        cam_obj.location = center - vdir.normalized() * dist
        _point_at(cam_obj, center)

        if args.mode == "single":
            beauty_path = out_dir / f"{asset_name}_render.png"
            depth_path = out_dir / f"{asset_name}_depth.png"
        else:
            beauty_path = out_dir / f"{asset_name}_view_{tag}.png"
            depth_path = out_dir / f"{asset_name}_depth_{tag}.png"

        # 1. Beauty RGBA render
        view_layer.material_override = None
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = orig_view_transform
        scene.render.filepath = str(beauty_path)
        bpy.ops.render.render(write_still=True)

        # 2. Normalized linear depth render (1.0=nearest, 0.0=farthest/bg)
        depth_mat = _create_depth_material(near_z, far_z)
        view_layer.material_override = depth_mat
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = False
        scene.view_settings.view_transform = "Standard"
        if scene.world and scene.world.use_nodes:
            bg_node = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
            if bg_node:
                bg_node.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                bg_node.inputs["Strength"].default_value = 1.0
        scene.render.filepath = str(depth_path)
        bpy.ops.render.render(write_still=True)

        # Restore neutral world for next view if multiview
        if scene.world and scene.world.use_nodes:
            bg_node = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
            if bg_node:
                bg_node.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
                bg_node.inputs["Strength"].default_value = 0.75
        view_layer.material_override = None
        bpy.data.materials.remove(depth_mat)

        rendered_views[tag] = {
            "beauty": str(beauty_path),
            "depth": str(depth_path),
            "distance": dist,
            "near_z": near_z,
            "far_z": far_z,
        }
        print(f"[OK] Rendered {tag}: {beauty_path.name} & {depth_path.name}")

    meta["mode"] = args.mode
    meta["render_size"] = args.size
    meta["fov_deg"] = fov_deg
    meta["views"] = rendered_views

    meta_path = out_dir / f"{asset_name}_prep_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[OK] Wrote prep metadata -> {meta_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
