#!/usr/bin/env python3
"""
Phase 3: Headless Blender 5.3 script for high-to-low alignment, Cycles OptiX
Normal & AO baking, invariant validation, and UE5/Satisfactory FBX export.

Usage:
  blender -b -P bake_high_to_low.py -- --low <low.blend> --high <high.glb> --out <export_dir> [options]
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
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Align high-poly GLB to low-poly blend & bake Normal/AO maps")
    parser.add_argument("--low", required=True, help="Path to low-poly .blend file")
    parser.add_argument("--high", required=True, help="Path to refined high-poly .glb/.gltf/.obj/.fbx file")
    parser.add_argument("--out", required=True, help="Output directory for baked textures, FBX, and report")
    parser.add_argument("--asset-name", default=None, help="Output prefix (defaults to --low stem)")
    parser.add_argument("--low-object", default=None, help="Specific low-poly MESH object name to target")
    parser.add_argument("--tex-size", type=int, default=2048, help="Bake texture resolution (default: 2048)")
    parser.add_argument("--samples", type=int, default=32, help="Cycles samples for Normal bake (AO uses max(samples, 64))")
    parser.add_argument("--device", choices=("optix", "cuda", "cpu"), default="optix")
    parser.add_argument(
        "--normal-format",
        choices=("dx", "gl"),
        default="dx",
        help="Tangent normal green channel: 'dx' (-Y for UE5/Satisfactory) or 'gl' (+Y for Blender/glTF)",
    )
    parser.add_argument("--cage-extrusion-cm", type=float, default=5.0, help="Cage extrusion in physical cm (default: 5.0)")
    parser.add_argument("--max-ray-distance-cm", type=float, default=10.0, help="Max ray distance in physical cm (default: 10.0)")
    parser.add_argument("--cage-extrusion", type=float, default=None, help="Raw Blender-unit cage extrusion override")
    parser.add_argument("--max-ray-distance", type=float, default=None, help="Raw Blender-unit max ray distance override")

    yaw_group = parser.add_mutually_exclusive_group()
    yaw_group.add_argument("--auto-yaw", dest="auto_yaw", action="store_true", default=True)
    yaw_group.add_argument("--no-auto-yaw", dest="auto_yaw", action="store_false")
    parser.add_argument("--yaw-deg", type=float, default=None, help="Explicit Z rotation in degrees (disables auto-yaw)")

    parser.add_argument("--scale-mode", choices=("bbox", "uniform"), default="bbox")
    parser.add_argument("--unwrap-mode", choices=("keep", "smart"), default="keep")
    parser.add_argument("--ensure-vertex-colors", dest="ensure_vcolor", action="store_true", default=True)
    parser.add_argument("--no-ensure-vertex-colors", dest="ensure_vcolor", action="store_false")
    parser.add_argument("--bake-pbr", action="store_true", help="Also bake BaseColor if high-poly has color data")
    parser.add_argument("--no-fbx", action="store_true", help="Skip FBX export (maps + validation only)")
    parser.add_argument("--save-blend", default=None, help="Optional path to save baked low-poly .blend")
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
        if o.type == "MESH" and not o.name.startswith(("REF_", "UCX_", "SOCKET_"))
    ]
    if not meshes:
        raise RuntimeError("No target low-poly MESH objects found in scene.")
    return meshes


def _world_aabb_of_objects(objs: list[bpy.types.Object]) -> tuple[Vector, Vector, Vector, Vector]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    pts: list[Vector] = []
    for obj in objs:
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        mat = obj.matrix_world
        for v in eval_mesh.vertices:
            pts.append(mat @ v.co)
        eval_obj.to_mesh_clear()

    if not pts:
        raise RuntimeError("Target objects contain zero vertices.")
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    sz = mx - mn
    ctr = (mn + mx) * 0.5
    return mn, mx, sz, ctr


def _snapshot_invariants(targets: list[bpy.types.Object]) -> dict[str, Any]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    per_obj: dict[str, Any] = {}
    for obj in targets:
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        eval_mesh.calc_loop_triangles()
        tris = len(eval_mesh.loop_triangles)
        eval_obj.to_mesh_clear()
        total_tris += tris
        byte_attrs = [
            a.name
            for a in obj.data.color_attributes
            if a.domain == "CORNER" and a.data_type == "BYTE_COLOR"
        ]
        per_obj[obj.name] = {
            "triangles": tris,
            "uv_layers": [u.name for u in obj.data.uv_layers],
            "byte_color_attrs": byte_attrs,
        }

    mn, mx, sz, ctr = _world_aabb_of_objects(targets)
    scene = bpy.context.scene
    ucx = sorted(o.name for o in scene.objects if o.name.startswith("UCX_"))
    sockets = sorted(
        (o.name, [round(v, 5) for v in o.location], [round(v, 5) for v in o.scale])
        for o in scene.objects
        if o.name.startswith("SOCKET_")
    )
    return {
        "unit_scale": float(scene.unit_settings.scale_length),
        "triangle_count": int(total_tris),
        "world_aabb_min": [float(v) for v in mn],
        "world_aabb_max": [float(v) for v in mx],
        "world_aabb_size": [float(v) for v in sz],
        "world_aabb_center": [float(v) for v in ctr],
        "per_object": per_obj,
        "ucx_objects": ucx,
        "socket_objects": sockets,
    }


def _import_high_mesh(high_path: Path, asset_name: str) -> bpy.types.Object:
    if not high_path.is_file():
        raise FileNotFoundError(f"High-poly mesh not found: {high_path}")

    existing_ptrs = {o.as_pointer() for o in bpy.data.objects}
    ext = high_path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(high_path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(high_path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(high_path))
    else:
        raise ValueError(f"Unsupported high-poly mesh format: {ext}")

    imported = [o for o in bpy.data.objects if o.as_pointer() not in existing_ptrs]
    meshes = [o for o in imported if o.type == "MESH" and len(o.data.polygons) > 0]
    non_meshes = [o for o in imported if o not in meshes]

    if not meshes:
        raise RuntimeError(f"Imported high-poly file '{high_path}' contained no valid MESH objects.")

    bpy.context.view_layer.update()
    # Unparent keeping exact world transform before deleting empty hierarchy roots
    for obj in meshes:
        world_mat = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world_mat

    for obj in non_meshes:
        bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]

    if len(meshes) > 1:
        bpy.ops.object.join()

    hi = bpy.context.view_layer.objects.active
    hi.name = f"{asset_name}_high"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Move strictly out of Export_Model into temporary bake collection
    bake_col = bpy.data.collections.get("_AI_Bake_Temp") or bpy.data.collections.new("_AI_Bake_Temp")
    if bake_col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(bake_col)
    for col in list(hi.users_collection):
        col.objects.unlink(hi)
    bake_col.objects.link(hi)
    return hi


def _sample_low_points(targets: list[bpy.types.Object], max_points: int = 512) -> tuple[np.ndarray, BVHTree]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    all_verts: list[Vector] = []
    all_tris: list[tuple[int, int, int]] = []
    face_centers: list[Vector] = []

    offset = 0
    for obj in targets:
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        eval_mesh.calc_loop_triangles()
        mat = obj.matrix_world
        for v in eval_mesh.vertices:
            all_verts.append(mat @ v.co)
        for tri in eval_mesh.loop_triangles:
            v0, v1, v2 = tri.vertices
            all_tris.append((offset + v0, offset + v1, offset + v2))
            face_centers.append((all_verts[offset + v0] + all_verts[offset + v1] + all_verts[offset + v2]) / 3.0)
        offset += len(eval_mesh.vertices)
        eval_obj.to_mesh_clear()

    lo_bvh = BVHTree.FromPolygons(all_verts, all_tris)
    if len(face_centers) <= max_points:
        pts = np.array([[p.x, p.y, p.z] for p in face_centers], dtype=np.float64)
    else:
        idx = np.linspace(0, len(face_centers) - 1, max_points, dtype=np.int64)
        pts = np.array([[face_centers[i].x, face_centers[i].y, face_centers[i].z] for i in idx], dtype=np.float64)
    return pts, lo_bvh


def _compute_alignment_transform(
    coords: np.ndarray,
    yaw_deg: float,
    lo_min: Vector,
    lo_size: Vector,
    lo_center: Vector,
    scale_mode: str,
) -> tuple[np.ndarray, Vector, Vector, Vector]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    rot_z = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    rcoords = coords @ rot_z.T
    r_min = rcoords.min(axis=0)
    r_max = rcoords.max(axis=0)
    r_size = np.maximum(r_max - r_min, 1e-6)
    r_ctr = (r_min + r_max) * 0.5

    if scale_mode == "bbox":
        scale_vec = np.array([lo_size.x / r_size[0], lo_size.y / r_size[1], lo_size.z / r_size[2]], dtype=np.float64)
    else:
        # Uniform scale preserving aspect ratio while matching longest axis / median ratio
        iso = float(np.median(np.array([lo_size.x, lo_size.y, lo_size.z]) / r_size))
        scale_vec = np.array([iso, iso, iso], dtype=np.float64)

    aligned = (rcoords - r_ctr) * scale_vec + np.array([lo_center.x, lo_center.y, lo_center.z], dtype=np.float64)
    a_min = Vector(aligned.min(axis=0).tolist())
    a_max = Vector(aligned.max(axis=0).tolist())
    a_size = a_max - a_min
    return aligned, a_min, a_max, a_size


def _align_high_to_low(
    hi: bpy.types.Object,
    targets: list[bpy.types.Object],
    lo_min: Vector,
    lo_size: Vector,
    lo_center: Vector,
    auto_yaw: bool,
    explicit_yaw_deg: float | None,
    scale_mode: str,
) -> dict[str, Any]:
    mesh = hi.data
    n_verts = len(mesh.vertices)
    raw_coords = np.empty(n_verts * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", raw_coords)
    raw_coords = raw_coords.reshape((n_verts, 3))

    mesh.calc_loop_triangles()
    n_tris = len(mesh.loop_triangles)
    tris_flat = np.empty(n_tris * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris_flat)
    tris = tris_flat.reshape((n_tris, 3)).tolist()

    if explicit_yaw_deg is not None:
        candidates = [float(explicit_yaw_deg)]
    elif auto_yaw:
        candidates = [0.0, 90.0, 180.0, 270.0]
    else:
        candidates = [0.0]

    yaw_scores: dict[str, float] = {}
    best_yaw = candidates[0]
    best_score = float("inf")
    best_aligned = None

    if len(candidates) > 1:
        lo_pts, lo_bvh = _sample_low_points(targets, max_points=512)
        hi_sample_idx = np.linspace(0, n_verts - 1, min(512, n_verts), dtype=np.int64)

        for yaw in candidates:
            aligned, _, _, _ = _compute_alignment_transform(
                raw_coords, yaw, lo_min, lo_size, lo_center, scale_mode
            )
            hi_bvh = BVHTree.FromPolygons([tuple(v) for v in aligned.tolist()], tris)

            d_lo_to_hi = [hi_bvh.find_nearest(tuple(p))[3] for p in lo_pts]
            d_hi_to_lo = [lo_bvh.find_nearest(tuple(aligned[i]))[3] for i in hi_sample_idx]
            mean_lo = sum(d for d in d_lo_to_hi if d is not None) / max(len(d_lo_to_hi), 1)
            mean_hi = sum(d for d in d_hi_to_lo if d is not None) / max(len(d_hi_to_lo), 1)
            score = mean_lo + mean_hi
            yaw_scores[f"{yaw:.0f}deg"] = round(score, 6)
            if score < best_score:
                best_score = score
                best_yaw = yaw
                best_aligned = aligned
    else:
        best_aligned, _, _, _ = _compute_alignment_transform(
            raw_coords, best_yaw, lo_min, lo_size, lo_center, scale_mode
        )
        yaw_scores[f"{best_yaw:.0f}deg"] = 0.0

    assert best_aligned is not None
    hi.matrix_world = Matrix.Identity(4)
    mesh.vertices.foreach_set("co", best_aligned.astype(np.float32).ravel())
    mesh.update()
    bpy.context.view_layer.update()

    hi_min, hi_max, hi_size, hi_ctr = _world_aabb_of_objects([hi])
    rel_errors = [
        abs(hi_size[i] - lo_size[i]) / max(lo_size[i], 1e-6) for i in range(3)
    ]
    max_rel_err = max(rel_errors)
    if scale_mode == "bbox" and max_rel_err > 0.001:
        raise RuntimeError(
            f"High/low AABB mismatch exceeded 0.1% tolerance: max_rel_err={max_rel_err:.6f} "
            f"(low={tuple(lo_size)}, high={tuple(hi_size)})"
        )

    print(
        f"[OK] Aligned {hi.name} -> yaw={best_yaw:.0f} deg, scores={yaw_scores}, "
        f"max_bbox_rel_err={max_rel_err * 100:.5f}%"
    )
    return {
        "chosen_yaw_deg": best_yaw,
        "yaw_scores": yaw_scores,
        "scale_mode": scale_mode,
        "high_aabb_size": [float(v) for v in hi_size],
        "high_aabb_center": [float(v) for v in hi_ctr],
        "max_bbox_rel_error": float(max_rel_err),
    }


def _ensure_outward_high_normals(hi: bpy.types.Object) -> dict[str, Any]:
    """Verify high-poly watertight winding via signed volume & exterior raycasts, flipping only if inverted."""
    mesh = hi.data
    n_verts = len(mesh.vertices)
    n_polys = len(mesh.polygons)
    if n_verts == 0 or n_polys == 0:
        return {"signed_volume": 0.0, "ray_outward": 0, "ray_inward": 0, "flipped": False}

    def _measure_orientation() -> tuple[float, int, int]:
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        verts = np.empty(n_verts * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", verts)
        verts = verts.reshape((-1, 3))
        tris = np.empty(n_tris * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", tris)
        tris = tris.reshape((-1, 3))
        v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
        signed_vol = float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)

        mn = verts.min(axis=0)
        mx = verts.max(axis=0)
        ctr = Vector(((mn + mx) * 0.5).tolist())
        radius = float(np.linalg.norm(mx - mn)) * 2.0 + 1.0
        bvh = BVHTree.FromPolygons([tuple(p) for p in verts.tolist()], tris.tolist())
        dirs = [
            (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
            (0, 0, 1), (0, 0, -1), (1, 1, 1), (-1, -1, 1),
            (1, -1, 1), (-1, 1, -1), (1, 1, -1), (-1, -1, -1),
        ]
        out_hits = 0
        in_hits = 0
        for d in dirs:
            dv = Vector(d).normalized()
            loc, norm, _, _ = bvh.ray_cast(ctr + dv * radius, -dv, radius * 2.0)
            if loc is not None and norm is not None:
                if norm.dot(dv) >= 0.0:
                    out_hits += 1
                else:
                    in_hits += 1
        return signed_vol, out_hits, in_hits

    signed_vol, out_hits, in_hits = _measure_orientation()
    flipped = False
    if in_hits > out_hits and signed_vol < 0.0:
        if mesh.has_custom_normals:
            bpy.ops.object.select_all(action="DESELECT")
            hi.select_set(True)
            bpy.context.view_layer.objects.active = hi
            bpy.ops.mesh.customdata_custom_splitnormals_clear()

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()

        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
        mesh.update()
        signed_vol, out_hits, in_hits = _measure_orientation()
        flipped = True

    print(
        f"[INFO] High-poly orientation: signed_vol={signed_vol:.6f}, "
        f"ray_outward={out_hits}, ray_inward={in_hits}, flipped={flipped}"
    )
    return {
        "signed_volume": signed_vol,
        "ray_outward": out_hits,
        "ray_inward": in_hits,
        "flipped": flipped,
    }


def _prepare_low_mesh_uv_vcolor_shading(
    targets: list[bpy.types.Object],
    unwrap_mode: str,
    ensure_vcolor: bool,
) -> tuple[list[str], list[bpy.types.Modifier]]:
    warnings: list[str] = []
    temp_mods: list[bpy.types.Modifier] = []

    for obj in targets:
        mesh = obj.data

        # Smooth shading without Blender 4.1+ removed mesh.use_auto_smooth
        if len(mesh.polygons) > 0:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
            mesh.update()

        if not mesh.has_custom_normals and not any(m.type == "WEIGHTED_NORMAL" for m in obj.modifiers):
            wn = obj.modifiers.new(name="_AI_BakeWeightedNormal", type="WEIGHTED_NORMAL")
            wn.keep_sharp = True
            wn.weight = 50
            temp_mods.append(wn)

        # UV check / smart unwrap
        need_unwrap = len(mesh.uv_layers) == 0 or unwrap_mode == "smart"
        if need_unwrap:
            obj.hide_viewport = False
            obj.hide_set(False)
            uv_layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
            mesh.uv_layers.active = uv_layer
            uv_layer.active_render = True
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")
            print(f"[INFO] Unwrapped UVMap on {obj.name} (Smart UV Project, island_margin=0.02)")
        else:
            uv_layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers[0]
            mesh.uv_layers.active = uv_layer
            uv_layer.active_render = True
            if len(uv_layer.data) > 0:
                uv_arr = np.empty(len(uv_layer.data) * 2, dtype=np.float32)
                uv_layer.data.foreach_get("uv", uv_arr)
                u_min, u_max = float(uv_arr[0::2].min()), float(uv_arr[0::2].max())
                v_min, v_max = float(uv_arr[1::2].min()), float(uv_arr[1::2].max())
                if u_min < -1e-3 or u_max > 1.0 + 1e-3 or v_min < -1e-3 or v_max > 1.0 + 1e-3:
                    warnings.append(
                        f"{obj.name}: active UV layer '{uv_layer.name}' extends outside [0,1] "
                        f"(U=[{u_min:.2f},{u_max:.2f}], V=[{v_min:.2f},{v_max:.2f}]). "
                        f"Re-run with --unwrap-mode smart if a non-overlapping 0-1 bake atlas is required."
                    )

        if ensure_vcolor:
            existing_bc = [
                a for a in mesh.color_attributes if a.domain == "CORNER" and a.data_type == "BYTE_COLOR"
            ]
            if not existing_bc:
                attr = mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
                if len(attr.data) > 0:
                    attr.data.foreach_set("color", [1.0, 1.0, 1.0, 1.0] * len(attr.data))
                mesh.color_attributes.active_color = attr
                print(f"[INFO] Created Face Corner Byte Color 'Col' on {obj.name}")

    return warnings, temp_mods


def _prepare_bake_material_nodes(
    targets: list[bpy.types.Object], image: bpy.types.Image
) -> tuple[list[tuple[bpy.types.Material, bpy.types.Node, bpy.types.Node | None]], list[bpy.types.Object]]:
    """Inject active unlinked Image Texture node into every target material for Cycles baking."""
    created_nodes: list[tuple[bpy.types.Material, bpy.types.Node, bpy.types.Node | None]] = []
    temp_mat_objs: list[bpy.types.Object] = []
    seen_mats: set[int] = set()

    for obj in targets:
        if len(obj.data.materials) == 0:
            mat = bpy.data.materials.new(name=f"_AI_BakeFallbackMat_{obj.name}")
            mat.use_nodes = True
            obj.data.materials.append(mat)
            temp_mat_objs.append(obj)

        for mat in obj.data.materials:
            if mat is None or mat.as_pointer() in seen_mats:
                continue
            seen_mats.add(mat.as_pointer())
            mat.use_nodes = True
            nt = mat.node_tree
            prev_active = nt.nodes.active
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.name = "_AI_BakeTargetImage"
            tex_node.image = image
            tex_node.select = True
            nt.nodes.active = tex_node
            created_nodes.append((mat, tex_node, prev_active))

    return created_nodes, temp_mat_objs


def _cleanup_bake_material_nodes(
    created_nodes: list[tuple[bpy.types.Material, bpy.types.Node, bpy.types.Node | None]],
    temp_mat_objs: list[bpy.types.Object],
) -> None:
    for mat, tex_node, prev_active in created_nodes:
        nt = mat.node_tree
        if tex_node.name in nt.nodes:
            nt.nodes.remove(tex_node)
        if prev_active is not None and prev_active.name in nt.nodes:
            nt.nodes.active = prev_active
    for obj in temp_mat_objs:
        if len(obj.data.materials) == 1 and obj.data.materials[0] and obj.data.materials[0].name.startswith("_AI_BakeFallbackMat_"):
            mat = obj.data.materials[0]
            obj.data.materials.clear()
            bpy.data.materials.remove(mat)


def _run_bake_pass(
    scene: bpy.types.Scene,
    hi: bpy.types.Object,
    targets: list[bpy.types.Object],
    bake_type: str,
    image: bpy.types.Image,
    samples: int,
    cage_extrusion: float,
    max_ray_distance: float,
    normal_format: str,
) -> None:
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False

    bake = scene.render.bake
    bake.use_selected_to_active = True
    bake.use_cage = False
    bake.cage_extrusion = cage_extrusion
    bake.max_ray_distance = max_ray_distance
    bake.margin = 16
    bake.margin_type = "EXTEND"
    bake.target = "IMAGE_TEXTURES"

    if bake_type == "NORMAL":
        bake.normal_space = "TANGENT"
        bake.normal_r = "POS_X"
        bake.normal_g = "NEG_Y" if normal_format == "dx" else "POS_Y"
        bake.normal_b = "POS_Z"

    created_nodes, temp_mat_objs = _prepare_bake_material_nodes(targets, image)
    target_ptrs = {o.as_pointer() for o in targets}
    orig_hide_render = {o.as_pointer(): o.hide_render for o in scene.objects}
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o.as_pointer() not in target_ptrs and o.as_pointer() != hi.as_pointer()

    try:
        for idx, lo in enumerate(targets):
            bpy.ops.object.select_all(action="DESELECT")
            hi.hide_viewport = False
            hi.hide_render = False
            lo.hide_viewport = False
            lo.hide_render = False
            hi.select_set(True)
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo

            use_clear = idx == 0
            kwargs: dict[str, Any] = {
                "type": bake_type,
                "use_selected_to_active": True,
                "use_cage": False,
                "cage_extrusion": cage_extrusion,
                "max_ray_distance": max_ray_distance,
                "margin": 16,
                "margin_type": "EXTEND",
                "use_clear": use_clear,
            }
            if bake_type == "NORMAL":
                kwargs["normal_space"] = "TANGENT"
                kwargs["normal_r"] = "POS_X"
                kwargs["normal_g"] = "NEG_Y" if normal_format == "dx" else "POS_Y"
                kwargs["normal_b"] = "POS_Z"
            elif bake_type == "DIFFUSE":
                kwargs["pass_filter"] = {"COLOR"}

            bpy.ops.object.bake(**kwargs)
    finally:
        for o in scene.objects:
            ptr = o.as_pointer()
            if ptr in orig_hide_render:
                o.hide_render = orig_hide_render[ptr]
        _cleanup_bake_material_nodes(created_nodes, temp_mat_objs)


def _save_and_check_image(
    image: bpy.types.Image,
    out_path: Path,
    color_depth: str,
    scene: bpy.types.Scene,
    min_mean: float = 0.01,
) -> dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = color_depth
    image.save_render(str(out_path), scene=scene)

    px = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(px)
    rgb = px.reshape((-1, 4))[:, :3]
    std_per_ch = [float(rgb[:, c].std()) for c in range(3)]
    mean_per_ch = [float(rgb[:, c].mean()) for c in range(3)]
    non_blank = (
        out_path.is_file()
        and out_path.stat().st_size > 100
        and max(mean_per_ch) >= min_mean
        and max(std_per_ch) > 1e-4
    )

    return {
        "path": str(out_path),
        "bytes": int(out_path.stat().st_size) if out_path.is_file() else 0,
        "width": int(image.size[0]),
        "height": int(image.size[1]),
        "bit_depth": color_depth,
        "mean_rgb": [round(x, 5) for x in mean_per_ch],
        "std_rgb": [round(x, 5) for x in std_per_ch],
        "non_blank": bool(non_blank),
    }


def _export_fbx(targets: list[bpy.types.Object], fbx_out: Path) -> Path:
    fbx_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")

    export_col = bpy.data.collections.get("Export_Model")
    if export_col is not None and len(export_col.all_objects) > 0:
        to_export = list(export_col.all_objects)
    else:
        to_export = list(targets)
        for obj in bpy.context.scene.objects:
            if obj.name.startswith(("UCX_", "SOCKET_")) and obj not in to_export:
                to_export.append(obj)

    for obj in to_export:
        obj.hide_viewport = False
        obj.select_set(True)

    bpy.context.view_layer.objects.active = targets[0]
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_out),
        use_selection=True,
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        axis_forward="X",
        axis_up="Z",
    )
    print(f"[OK] Exported UE5 FBX -> {fbx_out}")
    return fbx_out


def main() -> int:
    args = _parse_args()
    low_path = Path(args.low).resolve()
    high_path = Path(args.high).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    asset_name = args.asset_name or low_path.stem

    bpy.ops.wm.open_mainfile(filepath=str(low_path))
    scene = bpy.context.scene
    backend = _configure_cycles_device(scene, args.device)
    print(f"[INFO] Cycles baking backend: {backend}")

    scale_len = float(scene.unit_settings.scale_length)
    bu_per_cm = 1.0 / (100.0 * scale_len)
    cage_extrusion = args.cage_extrusion if args.cage_extrusion is not None else args.cage_extrusion_cm * bu_per_cm
    max_ray_distance = args.max_ray_distance if args.max_ray_distance is not None else args.max_ray_distance_cm * bu_per_cm
    print(
        f"[INFO] Scene unit_scale={scale_len}, cage_extrusion={cage_extrusion:.5f} BU, "
        f"max_ray_distance={max_ray_distance:.5f} BU"
    )

    targets = _collect_target_meshes(args.low_object)
    pre_snap = _snapshot_invariants(targets)
    warnings, temp_mods = _prepare_low_mesh_uv_vcolor_shading(
        targets, args.unwrap_mode, args.ensure_vcolor
    )

    hi = _import_high_mesh(high_path, asset_name)
    if len(hi.data.polygons) > 0:
        hi.data.polygons.foreach_set("use_smooth", [True] * len(hi.data.polygons))
        hi.data.update()

    align_info = _align_high_to_low(
        hi,
        targets,
        Vector(pre_snap["world_aabb_min"]),
        Vector(pre_snap["world_aabb_size"]),
        Vector(pre_snap["world_aabb_center"]),
        args.auto_yaw,
        args.yaw_deg,
        args.scale_mode,
    )
    high_winding = _ensure_outward_high_normals(hi)

    # Normal Bake (16-bit PNG, Non-Color)
    norm_img = bpy.data.images.new(
        name=f"{asset_name}_Normal",
        width=args.tex_size,
        height=args.tex_size,
        alpha=False,
        float_buffer=True,
    )
    norm_img.colorspace_settings.name = "Non-Color"
    _run_bake_pass(
        scene,
        hi,
        targets,
        "NORMAL",
        norm_img,
        args.samples,
        cage_extrusion,
        max_ray_distance,
        args.normal_format,
    )
    norm_path = out_dir / f"{asset_name}_Normal.png"
    norm_stats = _save_and_check_image(norm_img, norm_path, "16", scene, min_mean=0.1)
    normal_z_mean = float(norm_stats["mean_rgb"][2])
    if normal_z_mean < 0.80:
        warnings.append(
            f"Low normal Z mean ({normal_z_mean:.3f} < 0.80): high-poly may contain backface hits or inverted shells."
        )
    print(f"[OK] Baked Normal ({args.normal_format.upper()}) -> {norm_path} ({norm_stats['bytes']} bytes)")

    # AO Bake (8-bit PNG, Non-Color)
    ao_img = bpy.data.images.new(
        name=f"{asset_name}_AO",
        width=args.tex_size,
        height=args.tex_size,
        alpha=False,
        float_buffer=False,
    )
    ao_img.colorspace_settings.name = "Non-Color"
    _run_bake_pass(
        scene,
        hi,
        targets,
        "AO",
        ao_img,
        max(args.samples, 64),
        cage_extrusion,
        max_ray_distance,
        args.normal_format,
    )
    ao_path = out_dir / f"{asset_name}_AO.png"
    ao_stats = _save_and_check_image(ao_img, ao_path, "8", scene, min_mean=0.05)
    print(f"[OK] Baked AO -> {ao_path} ({ao_stats['bytes']} bytes)")

    pbr_stats = None
    if args.bake_pbr:
        bc_img = bpy.data.images.new(
            name=f"{asset_name}_BaseColor",
            width=args.tex_size,
            height=args.tex_size,
            alpha=False,
            float_buffer=False,
        )
        bc_img.colorspace_settings.name = "sRGB"
        _run_bake_pass(
            scene,
            hi,
            targets,
            "DIFFUSE",
            bc_img,
            args.samples,
            cage_extrusion,
            max_ray_distance,
            args.normal_format,
        )
        bc_path = out_dir / f"{asset_name}_BaseColor.png"
        pbr_stats = _save_and_check_image(bc_img, bc_path, "8", scene)
        print(f"[OK] Baked BaseColor -> {bc_path}")

    # Cleanup temporary high-poly mesh & temp bake collection
    hi_data = hi.data
    bpy.data.objects.remove(hi, do_unlink=True)
    if hi_data.users == 0:
        bpy.data.meshes.remove(hi_data)
    temp_col = bpy.data.collections.get("_AI_Bake_Temp")
    if temp_col is not None:
        bpy.data.collections.remove(temp_col)

    for wn in temp_mods:
        obj = wn.id_data
        if obj and wn.name in obj.modifiers:
            obj.modifiers.remove(wn)

    post_snap = _snapshot_invariants(targets)

    # Verification checks
    poly_match = post_snap["triangle_count"] == pre_snap["triangle_count"]
    bounds_delta = max(
        abs(post_snap["world_aabb_size"][i] - pre_snap["world_aabb_size"][i]) for i in range(3)
    )
    bounds_match = bounds_delta < 1e-5
    vcolor_ok = all(len(v["byte_color_attrs"]) > 0 for v in post_snap["per_object"].values())
    ucx_ok = post_snap["ucx_objects"] == pre_snap["ucx_objects"]
    sockets_ok = post_snap["socket_objects"] == pre_snap["socket_objects"]
    textures_ok = norm_stats["non_blank"] and ao_stats["non_blank"]

    fbx_path = None
    if not args.no_fbx:
        fbx_path = str(_export_fbx(targets, out_dir / f"{asset_name}.fbx"))

    if args.save_blend:
        save_p = Path(args.save_blend).resolve()
        save_p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(save_p))
        print(f"[OK] Saved baked blend -> {save_p}")

    all_passed = all([poly_match, bounds_match, vcolor_ok, ucx_ok, sockets_ok, textures_ok])
    report = {
        "asset_name": asset_name,
        "cycles_backend": backend,
        "normal_format": args.normal_format,
        "alignment": align_info,
        "high_winding": high_winding,
        "normal_z_mean": normal_z_mean,
        "checks": {
            "polycount_match": poly_match,
            "bounds_match": bounds_match,
            "bounds_max_delta": float(bounds_delta),
            "vertex_colors_intact": vcolor_ok,
            "ucx_colliders_intact": ucx_ok,
            "sockets_intact": sockets_ok,
            "textures_non_blank": textures_ok,
            "all_passed": all_passed,
        },
        "pre_bake": pre_snap,
        "post_bake": post_snap,
        "outputs": {
            "normal": norm_stats,
            "ao": ao_stats,
            "base_color": pbr_stats,
            "fbx": fbx_path,
        },
        "warnings": warnings,
    }
    report_path = out_dir / f"{asset_name}_validation.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[OK] Wrote validation report -> {report_path}")

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)

    if not all_passed:
        print(f"[ERROR] Validation failed: {json.dumps(report['checks'])}", file=sys.stderr)
        return 1

    print("[PASS] All bake & geometry invariants verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
