#!/usr/bin/env python3
"""
Blender 5.3.0 Headless Decimator & Cycles High-to-Low Baker for Direct3D-V3 + UltraTex.

Recommended AAA Mode (--textured):
  Takes the 2M Direct3D-V3 sculpt (--high) AND the clean 50k UltraTex textured GLB
  (--textured + UltraTex BaseColor/Roughness/Metallic PNGs):
    1. Decimates a clean copy of the 2M HighMesh in Blender via Collapse DECIMATE
       to --target-faces (default 50000 for High-Poly Hero vehicles/Direct3D heroes; 25000 intricate machines; 12000 simple; 5000 prop),
       preserving gear teeth, thin pipes, and filigree cages cleanly.
    2. Unwraps UV0 ("UVMap") cleanly on LowMesh, then bakes:
       - NormalDX (-Y) from HighMesh (2M) -> LowMesh
       - Cycles AO     from HighMesh (2M) -> LowMesh
       - BaseColor     transferred from TexMesh (50k) -> LowMesh (Emission=1.0 bypass)
       - Roughness/Metallic transferred from TexMesh (50k) -> LowMesh + packed ORM
         with a default --roughness-min 64 (0.25) specular floor so dark metals shine cleanly.
    3. Adds UV1 ("Lightmap"), white Face-Corner BYTE_COLOR ("Col"), and DX-flipped preview
       material <mat_name> inside Export_Model -> saves <out_blend>.
    4. Optionally renders an AgX HDRI Cycles QA image (--qa-render <out.png>).

Legacy Direct Mode (--low, when --textured is omitted):
  Keeps direct 2M -> pre-unwrapped --low NormalDX + AO baking cleanly.
"""

from __future__ import annotations

import argparse
import io
import math
import sys
import tempfile
from pathlib import Path
from typing import Optional

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_HDRI_PATH = REPO_ROOT / "assets" / "textures" / "hdri" / "brown_photostudio_02_1k.hdr"


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Decimate & bake Direct3D-V3 2M + UltraTex 50k PBR maps for UE5.")
    p.add_argument("--high", required=True, type=Path, help="High-poly Direct3D-V3 2M GLB path.")
    p.add_argument("--textured", default=None, type=Path, help="Clean 50k UltraTex textured GLB path (recommended AAA mode).")
    p.add_argument("--low", default=None, type=Path, help="Legacy pre-decimated UV-unwrapped low-poly GLB (if --textured omitted).")
    p.add_argument("--existing-low-blend", default=None, type=Path, help="Optional existing baked .blend whose LowMesh + UVMap should be reused intact instead of re-decimating/unwrapping.")
    p.add_argument("--target-faces", type=int, default=50000, help="Blender Collapse decimate target face count in --textured mode (default: 50000 High-Poly Hero Tier).")
    p.add_argument("--voxel-div", type=float, default=220.0, help="Voxel remesh resolution divisor (max_dim / voxel_div) before Collapse decimation when source mesh has non-manifold/boundary edges; 0 disables.")
    p.add_argument("--basecolor", default=None, type=Path, help="UltraTex BaseColor PNG (optional; falls back to embedded glTF basecolor).")
    p.add_argument("--roughness", default=None, type=Path, help="UltraTex Roughness PNG (optional; defaults to 180/255).")
    p.add_argument("--metallic", default=None, type=Path, help="UltraTex Metallic PNG (optional; defaults to 0).")
    p.add_argument("--out-tex-dir", required=True, type=Path, help="Output directory for BaseColor/NormalDX/ORM PNGs.")
    p.add_argument("--tex-prefix", required=True, help="Output texture prefix, e.g. T_FF_ArcaneSmelter.")
    p.add_argument("--mat-name", required=True, help="Preview material name, e.g. M_FF_ArcaneSmelter.")
    p.add_argument("--out-blend", required=True, type=Path, help="Output .blend path for Phase 4 assembly.")
    p.add_argument("--res", type=int, default=2048, help="Output texture resolution (default: 2048).")
    p.add_argument("--samples", type=int, default=32, help="Cycles AO bake samples (default: 32).")
    p.add_argument("--cage-ratio", type=float, default=0.025, help="Bake cage_extrusion fraction of max extent (default: 0.025).")
    p.add_argument("--ray-ratio", type=float, default=0.06, help="Bake max_ray_distance fraction of max extent (default: 0.06).")
    p.add_argument("--margin", type=int, default=16, help="Bake UV island bleed margin in pixels (default: 16).")
    p.add_argument("--roughness-min", type=int, default=64, help="Minimum uint8 roughness floor (default: 64 ~= 0.25 roughness).")
    p.add_argument("--raw-roughness", action="store_true", help="Skip [roughness_min, 245] roughness safety clamp.")
    p.add_argument("--qa-render", default=None, type=Path, help="Optional HDRI Cycles QA preview PNG path.")
    p.add_argument("--qa-res", type=int, default=640, help="QA preview resolution (default: 640).")
    p.add_argument("--cpu", action="store_true", help="Force Cycles CPU rendering instead of CUDA GPU.")
    return p.parse_args(argv)


def _configure_cycles(scene: bpy.types.Scene, force_cpu: bool) -> str:
    scene.render.engine = "CYCLES"
    # Critical: Standard prevents AgX/Filmic tone mapping from skewing linear bake buffers
    scene.view_settings.view_transform = "Standard"
    scene.cycles.use_denoising = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("BakeWorld")

    if force_cpu:
        scene.cycles.device = "CPU"
        return "CPU"

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == "CUDA"]
        if devs:
            for d in prefs.devices:
                d.use = d.type == "CUDA"
            scene.cycles.device = "GPU"
            return "CUDA"
    except Exception as exc:
        print(f"[WARN] CUDA device setup failed ({exc}); falling back to CPU.")

    scene.cycles.device = "CPU"
    return "CPU"


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def _link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)


def _import_glb_as_single_mesh(glb_path: Path, name: str, target_col: bpy.types.Collection) -> bpy.types.Object:
    if not glb_path.exists():
        raise FileNotFoundError(f"Missing GLB file: {glb_path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    not_exp = bpy.data.collections.get("glTF_not_exported")
    not_exp_objs = set(not_exp.objects) if not_exp else set()

    meshes = [
        o
        for o in imported
        if o.type == "MESH" and o not in not_exp_objs and not o.name.startswith("Icosphere")
    ]
    if not meshes:
        raise RuntimeError(f"No mesh objects found inside GLB: {glb_path}")

    for obj in imported:
        if obj not in meshes:
            bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.hide_set(False)
        m.hide_viewport = False
        _link_exclusively(m, target_col)
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.convert(target="MESH")
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()

    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    _link_exclusively(obj, target_col)
    return obj


def _world_bbox(obj: bpy.types.Object) -> tuple[Vector, Vector, Vector, Vector]:
    pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    ctr = (bmin + bmax) * 0.5
    return bmin, bmax, ext, ctr


def _align_src_to_ref(src: bpy.types.Object, ref: bpy.types.Object, label: str) -> None:
    _smin, _smax, sext, sctr = _world_bbox(src)
    _rmin, _rmax, rext, rctr = _world_bbox(ref)
    s_max = max(sext.x, sext.y, sext.z, 1e-6)
    r_max = max(rext.x, rext.y, rext.z, 1e-6)
    scale_ratio = r_max / s_max
    center_delta = (rctr - sctr).length

    if abs(scale_ratio - 1.0) > 0.01 or center_delta > 0.01 * r_max:
        print(f"[ALIGN] Aligning {label} to reference bbox (scale={scale_ratio:.5f}, delta={center_delta:.5f})")
        mat = (
            Matrix.Translation(rctr)
            @ Matrix.Diagonal((scale_ratio, scale_ratio, scale_ratio, 1.0))
            @ Matrix.Translation(-sctr)
        )
        src.matrix_world = mat @ src.matrix_world
        bpy.ops.object.select_all(action="DESELECT")
        src.select_set(True)
        bpy.context.view_layer.objects.active = src
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def _decimate_in_blender(
    src: bpy.types.Object, target_faces: int, col: bpy.types.Collection, voxel_div: float = 220.0
) -> bpy.types.Object:
    lo_data = src.data.copy()
    lo_data.name = "LowMesh_Data"
    lo = bpy.data.objects.new("LowMesh", lo_data)
    lo.matrix_world = src.matrix_world.copy()
    col.objects.link(lo)

    bm = bmesh.new()
    bm.from_mesh(lo.data)
    be = sum(1 for e in bm.edges if e.is_boundary)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo

    if voxel_div > 0.0 and (be > 0 or nm > 0):
        max_dim = max(float(lo.dimensions.x), float(lo.dimensions.y), float(lo.dimensions.z), 1e-3)
        vox = max(1e-4, max_dim / float(voxel_div))
        rm = lo.modifiers.new("FantisVoxelRemesh", "REMESH")
        rm.mode = "VOXEL"
        rm.voxel_size = vox
        rm.adaptivity = 0.0
        rm.use_smooth_shade = True
        bpy.ops.object.modifier_apply(modifier=rm.name)
        print(f"[REMESH] Voxelized non-manifold source (be={be}, nm={nm}) -> {len(lo.data.polygons):,} polys (voxel_size={vox:.5f})")

    src_tris = max(1, sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons))
    if src_tris > target_faces:
        mod = lo.modifiers.new("FantisDecimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = float(target_faces) / float(src_tris)
        if hasattr(mod, "use_collapse_triangulate"):
            mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    final_tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)
    print(f"[DECIMATE] Source {src_tris:,} tris -> LowMesh {final_tris:,} tris (target={target_faces:,})")
    return lo


def _extract_embedded_basecolor(obj: bpy.types.Object) -> Optional[Image.Image]:
    candidates: list[bpy.types.Image] = []
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                inp = node.inputs.get("Base Color")
                if inp and inp.is_linked and inp.links[0].from_node.type == "TEX_IMAGE":
                    img = inp.links[0].from_node.image
                    if img is not None:
                        candidates.insert(0, img)
            elif node.type == "TEX_IMAGE" and node.image is not None:
                candidates.append(node.image)

    for img in candidates:
        if img.packed_file is not None:
            return Image.open(io.BytesIO(img.packed_file.data)).convert("RGB")
        if img.filepath:
            p = Path(bpy.path.abspath(img.filepath))
            if p.exists():
                return Image.open(p).convert("RGB")
        w, h = img.size[0], img.size[1]
        if w > 0 and h > 0 and len(img.pixels) == w * h * 4:
            px = np.asarray(img.pixels[:], dtype=np.float32).reshape((h, w, 4))[::-1, :, :3]
            return Image.fromarray(np.clip(px * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")
    return None


def _extract_image_rgba(img: bpy.types.Image) -> np.ndarray:
    w, h = img.size[0], img.size[1]
    px = np.asarray(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    return px[::-1, :, :].copy()


def _fill_unbaked_rgb(rgba: np.ndarray, fallback_rgb: tuple[float, float, float] | None) -> np.ndarray:
    rgb = rgba[:, :, :3].copy()
    alpha = rgba[:, :, 3]
    unbaked = alpha < 0.5
    if np.any(unbaked):
        if fallback_rgb is None:
            valid = rgb[~unbaked]
            fill_val = valid.mean(axis=0) if len(valid) > 0 else np.array([0.35, 0.35, 0.35], dtype=np.float32)
        else:
            fill_val = np.asarray(fallback_rgb, dtype=np.float32)
        rgb[unbaked] = fill_val
    return rgb


def _load_gray_array(path: Optional[Path], target_size: tuple[int, int], default_val: int) -> np.ndarray:
    if path is None:
        return np.full((target_size[1], target_size[0]), default_val, dtype=np.uint8)
    if not path.exists():
        raise FileNotFoundError(f"Missing texture map: {path}")
    with Image.open(path) as img:
        g = img.convert("L")
        if g.size != target_size:
            g = g.resize(target_size, Image.Resampling.BILINEAR)
        return np.asarray(g, dtype=np.uint8)


def _assign_emission_texture(obj: bpy.types.Object, img_path: Path, colorspace: str, mat_name: str) -> bpy.types.Material:
    raw_img = bpy.data.images.load(str(img_path), check_existing=False)
    raw_img.colorspace_settings.name = colorspace
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = raw_img
    tex.extension = "EXTEND"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat


def _build_preview_material(
    mat_name: str, bc_path: Path, nx_path: Path, orm_path: Path
) -> bpy.types.Material:
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-860, 0)

    def _load_tex(p: Path, cs: str) -> bpy.types.Image:
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = cs
        return img

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 260)
    tex_bc.image = _load_tex(bc_path, "sRGB")
    nt.links.new(tex_coord.outputs["UV"], tex_bc.inputs["Vector"])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.location = (-560, -20)
    tex_orm.image = _load_tex(orm_path, "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_orm.inputs["Vector"])

    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    sep_orm.location = (-260, -20)
    nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nx = nt.nodes.new("ShaderNodeTexImage")
    tex_nx.location = (-560, -320)
    tex_nx.image = _load_tex(nx_path, "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_nx.inputs["Vector"])

    # Flip DirectX (-Y) green channel back to OpenGL (+Y) for accurate Blender viewport display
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


def _ensure_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    count = len(mesh.loops)
    if count > 0:
        attr.data.foreach_set("color", np.ones(count * 4, dtype=np.float32).tolist())


def _render_qa_preview(sc: bpy.types.Scene, lo: bpy.types.Object, out_path: Path, qa_res: int) -> None:
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x = qa_res
    sc.render.resolution_y = qa_res
    sc.render.film_transparent = False
    sc.cycles.samples = 16

    world = sc.world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    if DEFAULT_HDRI_PATH.exists():
        env = wnt.nodes.new("ShaderNodeTexEnvironment")
        himg = bpy.data.images.load(str(DEFAULT_HDRI_PATH), check_existing=True)
        himg.colorspace_settings.name = "Linear Rec.709"
        env.image = himg
        wbg.inputs["Strength"].default_value = 1.3
        wnt.links.new(env.outputs["Color"], wbg.inputs["Color"])
    else:
        wbg.inputs["Color"].default_value = (0.18, 0.20, 0.23, 1.0)
        wbg.inputs["Strength"].default_value = 1.0
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    bmin, bmax, _ext, ctr = _world_bbox(lo)
    rad = max((bmax - bmin).length * 0.5, 0.1)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = 55.0
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = ctr + Vector((-rad * 1.9, -rad * 2.0, rad * 1.25))
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    for name, off, energy in (("Key", (-2.2, -2.5, 3.0), 120.0), ("Fill", (2.5, -1.6, 1.8), 60.0), ("Rim", (1.6, 2.8, 2.4), 75.0)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy * (rad ** 2)
        ld.size = rad * 1.4
        lobj = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lobj)
        lobj.location = ctr + Vector(off) * rad
        lobj.rotation_euler = (ctr - lobj.location).to_track_quat("-Z", "Y").to_euler()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered preview -> {out_path}")


def main() -> int:
    args = _parse_args()
    if args.textured is None and args.low is None:
        raise RuntimeError("Specify --textured <50k_textured.glb> (recommended) or legacy --low <pre_unwrapped_low.glb>.")

    res = int(args.res)
    samples = max(1, int(args.samples))
    rough_floor = 0 if args.raw_roughness else max(0, min(245, int(args.roughness_min)))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    dev = _configure_cycles(sc, args.cpu)
    print(f"[CYCLES] Device={dev}, res={res}x{res}, samples={samples}, rough_floor={rough_floor}")

    high_col = _get_or_create_collection("_HighSrc")
    export_col = _get_or_create_collection("Export_Model")

    hi = _import_glb_as_single_mesh(args.high, "HighMesh", high_col)
    tex_col: Optional[bpy.types.Collection] = None
    tex_obj: Optional[bpy.types.Object] = None
    embedded_bc: Optional[Image.Image] = None

    if args.textured is not None:
        tex_col = _get_or_create_collection("_TexSrc")
        tex_obj = _import_glb_as_single_mesh(args.textured, "TexMesh", tex_col)
        _align_src_to_ref(tex_obj, hi, "TexMesh")
        if len(tex_obj.data.uv_layers) == 0:
            raise RuntimeError(f"TexMesh '{args.textured}' has no UV layer for color/MR transfer.")
        if args.basecolor is None:
            embedded_bc = _extract_embedded_basecolor(tex_obj)
            if embedded_bc is None:
                raise RuntimeError("No --basecolor provided and could not extract embedded BaseColor from --textured GLB.")

        if args.existing_low_blend is not None:
            if not args.existing_low_blend.exists():
                raise FileNotFoundError(f"Missing existing baked blend: {args.existing_low_blend}")
            before_lo = set(bpy.data.objects)
            with bpy.data.libraries.load(str(args.existing_low_blend), link=False) as (data_from, data_to):
                if "LowMesh" not in data_from.objects:
                    raise RuntimeError(f"'LowMesh' object not found inside {args.existing_low_blend}")
                data_to.objects = ["LowMesh"]
            imported_lo = [o for o in bpy.data.objects if o not in before_lo and o.type == "MESH"]
            lo = imported_lo[0] if imported_lo else bpy.data.objects["LowMesh"]
            _link_exclusively(lo, export_col)
            lo.name = "LowMesh"
            if "UVMap" not in lo.data.uv_layers:
                raise RuntimeError(f"Reused LowMesh in '{args.existing_low_blend}' has no 'UVMap' layer!")
            for existing_uv in list(lo.data.uv_layers):
                if existing_uv.name != "UVMap":
                    lo.data.uv_layers.remove(existing_uv)
            uv0 = lo.data.uv_layers["UVMap"]
            lo.data.uv_layers.active = uv0
            uv0.active_render = True
            _hmin, _hmax, hext, hctr = _world_bbox(hi)
            _lmin, _lmax, lext, lctr = _world_bbox(lo)
            max_hi_dim = max(float(hext.x), float(hext.y), float(hext.z), 1e-6)
            delta = max((lctr - hctr).length, (lext - hext).length)
            print(f"[REUSE_LOW] Reused LowMesh from {args.existing_low_blend} (bbox delta={delta:.5f}, max_hi_dim={max_hi_dim:.5f})")
            if delta > 0.05 * max_hi_dim:
                raise RuntimeError(f"Reused LowMesh bbox mismatch vs HighMesh: delta={delta:.5f} > 0.05*{max_hi_dim:.5f}")
            bpy.ops.object.select_all(action="DESELECT")
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo
            bpy.ops.object.shade_smooth()
        else:
            dec_src = tex_obj if float(args.voxel_div) > 0.0 else hi
            lo = _decimate_in_blender(dec_src, int(args.target_faces), export_col, voxel_div=float(args.voxel_div))
            bpy.ops.object.select_all(action="DESELECT")
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo
            bpy.ops.object.shade_smooth()
            for existing_uv in list(lo.data.uv_layers):
                lo.data.uv_layers.remove(existing_uv)
            uv0 = lo.data.uv_layers.new(name="UVMap")
            lo.data.uv_layers.active = uv0
            uv0.active_render = True
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008)
            bpy.ops.object.mode_set(mode="OBJECT")
    else:
        assert args.low is not None
        lo = _import_glb_as_single_mesh(args.low, "LowMesh", export_col)
        _align_src_to_ref(hi, lo, "HighMesh")
        if len(lo.data.uv_layers) == 0:
            raise RuntimeError(f"LowMesh '{args.low}' has no UV layers! Run UTXUnwrapMeshUVV25 first.")
        active_uv = lo.data.uv_layers.active or lo.data.uv_layers[0]
        active_uv.name = "UVMap"
        lo.data.uv_layers.active = active_uv
        active_uv.active_render = True
        if args.basecolor is None:
            embedded_bc = _extract_embedded_basecolor(lo)
            if embedded_bc is None:
                raise RuntimeError("No --basecolor provided and could not extract embedded BaseColor from --low GLB.")
        bpy.ops.object.select_all(action="DESELECT")
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.shade_smooth()

    bm = bmesh.new()
    bm.from_mesh(lo.data)
    tri_count = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    be = sum(1 for e in bm.edges if e.is_boundary)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    print(f"[LOWMESH] tris={tri_count:,}, boundary_edges={be}, non_manifold_edges={nm}")

    max_dim = max(float(lo.dimensions.x), float(lo.dimensions.y), float(lo.dimensions.z), 1e-3)
    sc.render.bake.use_selected_to_active = True
    sc.render.bake.cage_extrusion = max(1e-4, float(args.cage_ratio) * max_dim)
    sc.render.bake.max_ray_distance = max(2e-4, float(args.ray_ratio) * max_dim)
    sc.render.bake.margin = int(args.margin)
    sc.render.bake.use_clear = True

    # Dedicated unlinked BakeTargetMat prevents Cycles circular dependency
    bake_mat = bpy.data.materials.new("BakeTargetMat")
    bake_mat.use_nodes = True
    bt_node = bake_mat.node_tree.nodes.new("ShaderNodeTexImage")
    bake_mat.node_tree.nodes.active = bt_node
    lo.data.materials.clear()
    lo.data.materials.append(bake_mat)

    def _run_bake(src_obj: bpy.types.Object, btype: str, target_img: bpy.types.Image, bake_samples: int, **kw) -> np.ndarray:
        for obj in bpy.data.objects:
            if obj.type == "MESH":
                obj.hide_render = obj not in (src_obj, lo)
        sc.cycles.samples = bake_samples
        bt_node.image = target_img
        bpy.ops.object.select_all(action="DESELECT")
        src_obj.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type=btype, **kw)
        return _extract_image_rgba(target_img)

    args.out_tex_dir.mkdir(parents=True, exist_ok=True)
    bc_out = args.out_tex_dir / f"{args.tex_prefix}_BaseColor.png"
    nx_out = args.out_tex_dir / f"{args.tex_prefix}_NormalDX.png"
    orm_out = args.out_tex_dir / f"{args.tex_prefix}_ORM.png"

    # Pass 1: DirectX Tangent-Space Normal from 2M HighMesh (+X, -Y, +Z)
    img_nx = bpy.data.images.new("BakedNX", res, res, alpha=True)
    img_nx.colorspace_settings.name = "Non-Color"
    rgba_nx = _run_bake(
        hi,
        "NORMAL",
        img_nx,
        bake_samples=max(4, min(samples, 16)),
        normal_space="TANGENT",
        normal_r="POS_X",
        normal_g="NEG_Y",
        normal_b="POS_Z",
    )
    nx_rgb = np.clip(_fill_unbaked_rgb(rgba_nx, (0.5, 0.5, 1.0)) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(nx_rgb, mode="RGB").save(nx_out, format="PNG")
    print(f"[OUT] NormalDX -> {nx_out}")

    # Pass 2: Cycles AO from 2M HighMesh
    img_ao = bpy.data.images.new("BakedAO", res, res, alpha=True)
    img_ao.colorspace_settings.name = "Non-Color"
    rgba_ao = _run_bake(hi, "AO", img_ao, bake_samples=samples)
    ao_rgb = _fill_unbaked_rgb(rgba_ao, (1.0, 1.0, 1.0))
    ao_u8 = np.clip(ao_rgb.mean(axis=2) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    fg_mask = rgba_ao[:, :, 3] >= 0.5
    fg_pct = float(fg_mask.mean() * 100.0)
    fg_ao = ao_u8[fg_mask]
    if len(fg_ao) > 0:
        zero_pct = float((fg_ao == 0).mean() * 100.0)
        dark_pct = float((fg_ao < 30).mean() * 100.0)
        med_ao = float(np.median(fg_ao))
    else:
        zero_pct = dark_pct = med_ao = 0.0
    print(f"[AO_CHECK] fg={fg_pct:.1f}%, AO==0: {zero_pct:.2f}%, AO<30: {dark_pct:.2f}%, med={med_ao:.0f}")

    if tex_obj is not None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_dir = Path(tmpdir)
            # Determine source BC path on disk (or write extracted embedded BC)
            if args.basecolor is not None:
                if not args.basecolor.exists():
                    raise FileNotFoundError(f"Missing BaseColor map: {args.basecolor}")
                src_bc_path = args.basecolor
                with Image.open(src_bc_path) as im:
                    src_size = im.size
            else:
                assert embedded_bc is not None
                src_size = embedded_bc.size
                src_bc_path = tmp_dir / "src_bc.png"
                embedded_bc.save(src_bc_path, format="PNG")

            # Pass 3: Transfer BaseColor from TexMesh (50k) -> LowMesh via Emission(Strength=1.0)
            # Load/bake as Non-Color under Standard view transform so exact 8-bit sRGB pixel bytes transfer 1:1
            _assign_emission_texture(tex_obj, src_bc_path, "Non-Color", "TexEmitBC")
            img_bc = bpy.data.images.new("BakedBC", res, res, alpha=True)
            img_bc.colorspace_settings.name = "Non-Color"
            rgba_bc = _run_bake(tex_obj, "EMIT", img_bc, bake_samples=1)
            bc_rgb = np.clip(_fill_unbaked_rgb(rgba_bc, None) * 255.0 + 0.5, 0, 255).astype(np.uint8)
            Image.fromarray(bc_rgb, mode="RGB").save(bc_out, format="PNG")
            print(f"[OUT] BaseColor -> {bc_out}")

            # Pass 4: Transfer Roughness & Metallic from TexMesh (50k) -> LowMesh via Emission bypass
            r_arr = _load_gray_array(args.roughness, src_size, default_val=180)
            m_arr = _load_gray_array(args.metallic, src_size, default_val=0)
            mr_stack = np.stack([np.full_like(r_arr, 255), r_arr, m_arr], axis=-1)
            src_mr_path = tmp_dir / "src_mr.png"
            Image.fromarray(mr_stack, mode="RGB").save(src_mr_path, format="PNG")

            _assign_emission_texture(tex_obj, src_mr_path, "Non-Color", "TexEmitMR")
            img_mr = bpy.data.images.new("BakedMR", res, res, alpha=True)
            img_mr.colorspace_settings.name = "Non-Color"
            rgba_mr = _run_bake(tex_obj, "EMIT", img_mr, bake_samples=1)
            mr_rgb = _fill_unbaked_rgb(rgba_mr, (1.0, 0.72, 0.0))
            rough_u8 = np.clip(mr_rgb[:, :, 1] * 255.0 + 0.5, 0, 255).astype(np.uint8)
            metal_u8 = np.clip(mr_rgb[:, :, 2] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    else:
        # Legacy direct UV mode: write/resize BaseColor + read Roughness/Metallic directly
        if args.basecolor is not None:
            if not args.basecolor.exists():
                raise FileNotFoundError(f"Missing BaseColor map: {args.basecolor}")
            with Image.open(args.basecolor) as img:
                bc_img = img.convert("RGB")
                if bc_img.size != (res, res):
                    bc_img = bc_img.resize((res, res), Image.Resampling.LANCZOS)
                bc_img.save(bc_out, format="PNG")
        else:
            assert embedded_bc is not None
            if embedded_bc.size != (res, res):
                embedded_bc = embedded_bc.resize((res, res), Image.Resampling.LANCZOS)
            embedded_bc.save(bc_out, format="PNG")
        print(f"[OUT] BaseColor -> {bc_out}")
        rough_u8 = _load_gray_array(args.roughness, (res, res), default_val=180)
        metal_u8 = _load_gray_array(args.metallic, (res, res), default_val=0)

    if not args.raw_roughness:
        rough_u8 = np.clip(rough_u8, rough_floor, 245)
    orm_u8 = np.stack([ao_u8, rough_u8, metal_u8], axis=-1)
    Image.fromarray(orm_u8, mode="RGB").save(orm_out, format="PNG")
    print(f"[OUT] ORM       -> {orm_out}")

    # Cleanup HighMesh, TexMesh, BakeTargetMat
    lo.hide_render = False
    bpy.data.objects.remove(hi, do_unlink=True)
    bpy.data.collections.remove(high_col)
    if tex_obj is not None and tex_col is not None:
        bpy.data.objects.remove(tex_obj, do_unlink=True)
        bpy.data.collections.remove(tex_col)
    bpy.data.materials.remove(bake_mat)

    # Add UV1 Lightmap + white BYTE_COLOR Col + DX preview PBR material
    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo

    for existing_uv in list(lo.data.uv_layers):
        if existing_uv.name != "UVMap":
            lo.data.uv_layers.remove(existing_uv)
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    _ensure_white_byte_color(lo.data, "Col")

    preview_mat = _build_preview_material(args.mat_name, bc_out, nx_out, orm_out)
    lo.data.materials.clear()
    lo.data.materials.append(preview_mat)

    args.out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out_blend))
    print(f"[OUT] Baked Blend -> {args.out_blend}")

    if args.qa_render is not None:
        _render_qa_preview(sc, lo, args.qa_render, int(args.qa_res))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
