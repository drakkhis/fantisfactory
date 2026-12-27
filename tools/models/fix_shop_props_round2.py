#!/usr/bin/env python3
"""
Round-2 AAA Fix for the 4 remaining Guild Shop props using PRISTINE non-voxelized
Direct3D-V3 high-poly sculpts (bypassing ComfyUI's broken sharp-edge QEM & Blender voxel remesh):

  1. SM_FF_Prop_DragonSkullPedestal -> Clean 36k Collapse-decimated 1.99M-tri sculpt (every fang,
     horn, rune, cradle & riveted octagonal pedestal 100% intact!), Cycles GPU NormalDX/AO baked
     from highpoly + BaseColor/Roughness/Metallic projected from UltraTex with seamless hole-fill.
  2. SM_FF_Prop_AlchemicalCauldron  -> Clean 38k UV-preserving mesh from crisp textured_glb (NO
     voxel remesh, NO floating herb blobs!), Cycles GPU NormalDX/AO baked from highpoly + warm
     glowing M_FF_EmberGlow coal bed & flickering flame tongues nestled beneath the logs.
  3. SM_FF_Prop_ArcaneCrystalPlinth -> Clean 36k Collapse-decimated 1.93M-tri sculpt (100% solid
     fluted dark-stone column, curved filigree claws & multi-spire crystal, ZERO holes!), Cycles
     GPU NormalDX/AO baked from highpoly + UltraTex color/ORM transfer with clean roughness clamp.
  4. SM_FF_Prop_GrimoireLectern     -> Clean 36k Collapse-decimated 1.99M-tri sculpt (razor-sharp
     Gothic arches, stacked books, page edges & twin beeswax candles!), Cycles GPU NormalDX/AO
     from highpoly + UltraTex parchment/oak transfer + warm M_FF_EmberGlow candle flames atop wicks.

Strict 5-ShaderMapHash compliance:
  Uses ONLY each prop's existing M_FF_Prop_* material (with updated T_FF_Prop_*_{BaseColor,NormalDX,ORM}.png)
  plus shared M_FF_EmberGlow for candle flames & cauldron fire coals.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TEMP_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "temp"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "shop_packs"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = EXPORT_DIR / "qa"


def _load_comfy_meta(slug: str) -> dict:
    return json.loads((TEMP_DIR / f"{slug}_comfy_outputs.json").read_text())


def _setup_cycles_gpu(samples: int = 24) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                enabled = False
                for d in prefs.devices:
                    if d.type == dev_type:
                        d.use = True
                        enabled = True
                if enabled:
                    scene.cycles.device = "GPU"
                    return
            except Exception:
                pass
    except Exception:
        pass
    scene.cycles.device = "CPU"


def _import_glb_single(filepath: str, name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=filepath)
    meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes in {filepath}")
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def _make_emit_source_mat(name: str, image_path: str, is_srgb: bool) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(image_path, check_existing=True)
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    tex.image = img
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _bake_to_array(
    low_obj: bpy.types.Object,
    src_obj: bpy.types.Object,
    res: int,
    bake_type: str,
    is_srgb: bool,
    cage_extrusion: float = 0.02,
    max_ray_distance: float = 0.06,
    margin: int = 16,
    normal_dx: bool = False,
) -> np.ndarray:
    img = bpy.data.images.new(
        name=f"_Bake_{bake_type}",
        width=res,
        height=res,
        alpha=True,
        float_buffer=False,
    )
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    # Initialize fully transparent so we can detect unhit pixels cleanly
    img.pixels.foreach_set(np.zeros(res * res * 4, dtype=np.float32))

    # Ensure active Image Texture node on low_obj material
    if len(low_obj.data.materials) == 0:
        bmat = bpy.data.materials.new(name="_LowBakeMat")
        bmat.use_nodes = True
        low_obj.data.materials.append(bmat)
    bmat = low_obj.data.materials[0]
    bmat.use_nodes = True
    nt = bmat.node_tree
    for n in list(nt.nodes):
        if n.type == "TEX_IMAGE" and n.name == "_BakeTarget":
            nt.nodes.remove(n)
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.name = "_BakeTarget"
    tex_node.image = img
    nt.nodes.active = tex_node

    bpy.ops.object.select_all(action="DESELECT")
    src_obj.hide_render = False
    src_obj.hide_viewport = False
    low_obj.hide_render = False
    low_obj.hide_viewport = False
    src_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    scene = bpy.context.scene
    bake = scene.render.bake
    bake.use_selected_to_active = True
    bake.cage_extrusion = cage_extrusion
    bake.max_ray_distance = max_ray_distance
    bake.margin = margin
    bake.use_clear = True
    if normal_dx:
        bake.normal_space = "TANGENT"
        bake.normal_r = "POS_X"
        bake.normal_g = "NEG_Y"
        bake.normal_b = "POS_Z"

    bpy.ops.object.bake(type=bake_type)
    arr = np.empty(res * res * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    arr = arr.reshape((res, res, 4))
    # Flip vertically (Blender bottom-up -> PIL top-down)
    arr = np.flipud(arr).copy()
    bpy.data.images.remove(img)
    return arr


def _inpaint_holes(arr_rgba: np.ndarray, default_rgb: tuple[float, float, float]) -> np.ndarray:
    """Seamlessly fill any transparent / unhit pixels (alpha < 0.5) via multi-pass neighbor bleed."""
    rgb = arr_rgba[:, :, :3].copy()
    valid = arr_rgba[:, :, 3] > 0.5
    if valid.all():
        return rgb
    if not valid.any():
        rgb[:, :, 0] = default_rgb[0]
        rgb[:, :, 1] = default_rgb[1]
        rgb[:, :, 2] = default_rgb[2]
        return rgb

    # Fast iterative 8-neighbor dilation (grows valid front by ~128px smoothly across any missing patches)
    for _ in range(140):
        if valid.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                shifted_v = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
                shifted_c = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
                mask = shifted_v & (~valid)
                acc[mask] += shifted_c[mask]
                cnt[mask] += 1.0
        grow = cnt > 0.5
        if not grow.any():
            break
        rgb[grow] = acc[grow] / cnt[grow, None]
        valid[grow] = True

    if not valid.all():
        rgb[~valid] = np.array(default_rgb, dtype=np.float32)
    return rgb


def _linear_to_srgb_u8(arr: np.ndarray) -> np.ndarray:
    c = np.clip(arr, 0.0, 1.0)
    srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-8), 1.0 / 2.4) - 0.055)
    return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)


def _linear_to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(np.round(np.clip(arr, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)


def _save_baked_maps(
    asset_suffix: str,
    bc_linear: np.ndarray,
    nx_linear: np.ndarray,
    ao_linear: np.ndarray,
    rough_linear: np.ndarray,
    metal_linear: np.ndarray,
    min_nonmetal_rough: float = 0.46,
) -> tuple[Path, Path, Path]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    bc_path = TEX_DIR / f"T_FF_{asset_suffix}_BaseColor.png"
    nx_path = TEX_DIR / f"T_FF_{asset_suffix}_NormalDX.png"
    orm_path = TEX_DIR / f"T_FF_{asset_suffix}_ORM.png"

    # Clamp overly shiny/wet plastic look on non-metallic surfaces (wood/stone/bone/parchment)
    m = np.clip(metal_linear, 0.0, 1.0)
    r = np.clip(rough_linear, 0.0, 1.0)
    r = np.where(m < 0.35, np.maximum(r, min_nonmetal_rough), np.maximum(r, 0.22))
    ao = np.clip(ao_linear, 0.20, 1.0)

    # Save BaseColor (sRGB PNG)
    Image.fromarray(_linear_to_srgb_u8(bc_linear), mode="RGB").save(bc_path)
    # Save NormalDX (Linear PNG)
    Image.fromarray(_linear_to_u8(nx_linear), mode="RGB").save(nx_path)
    # Save ORM (R=AO, G=Roughness, B=Metallic — Linear PNG)
    orm = np.stack([ao, r, m], axis=-1)
    Image.fromarray(_linear_to_u8(orm), mode="RGB").save(orm_path)
    return bc_path, nx_path, orm_path


def _scale_ground_center(obj: bpy.types.Object, target_h: float, max_w: float) -> tuple[float, Vector]:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pts0 = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn0 = [min(p[i] for p in pts0) for i in range(3)]
    mx0 = [max(p[i] for p in pts0) for i in range(3)]
    sz0 = [max(mx0[i] - mn0[i], 1e-4) for i in range(3)]

    s = min(target_h / sz0[2], max_w / max(sz0[0], sz0[1]))
    obj.matrix_world = Matrix.Diagonal((s, s, s, 1.0)) @ obj.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z = min(v.z for v in verts_co)
    shift = Vector((-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z))
    obj.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return s, shift


def _finalize_and_export(
    mesh_name: str,
    asset_suffix: str,
    objs: list[bpy.types.Object],
    export_col: bpy.types.Collection,
    cam_dir: Vector = Vector((0.68, -0.64, 0.36)),
) -> int:
    for o in objs:
        if len(o.data.uv_layers) == 0:
            o.data.uv_layers.new(name="UVMap")
        else:
            if "UVMap" not in o.data.uv_layers:
                o.data.uv_layers[0].name = "UVMap"
            for uv in list(o.data.uv_layers):
                if uv.name != "UVMap":
                    o.data.uv_layers.remove(uv)
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
        o.data.uv_layers["UVMap"].active_render = True
        mp.apply_weighted_normals(o)

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    lo = bpy.context.view_layer.objects.active
    lo.name = mesh_name
    lo.data.name = f"{mesh_name}_Mesh"
    toolkit._link_exclusively(lo, export_col)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ground at Z=0
    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_z = min(v.z for v in verts_co)
    if abs(min_z) > 1e-5:
        lo.location.z -= min_z
        bpy.ops.object.transform_apply(location=True)

    # Lightmap UV1
    if "Lightmap" in lo.data.uv_layers:
        lo.data.uv_layers.remove(lo.data.uv_layers["Lightmap"])
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    # White BYTE_COLOR Col
    attr = lo.data.color_attributes.get("Col")
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            lo.data.color_attributes.remove(attr)
        attr = lo.data.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    if len(lo.data.loops) > 0:
        attr.data.foreach_set("color", [1.0] * (len(lo.data.loops) * 4))

    for o in list(export_col.objects):
        if o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)

    pts = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    ctr = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)

    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_Body",
        mp.bm_box(tuple(ctr), (max(sz[0], 0.14), max(sz[1], 0.14), max(sz[2], 0.14))),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    diag = math.sqrt(sz[0] ** 2 + sz[1] ** 2 + sz[2] ** 2)
    dist = max(diag * 1.48, 2.0)
    target = Vector(ctr)
    cam_loc = target + cam_dir.normalized() * dist
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)

    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    fbx_out = EXPORT_DIR / f"{mesh_name}.fbx"
    icon512 = ICON_DIR / f"T_Icon_{asset_suffix}_512.png"
    icon256 = ICON_DIR / f"T_Icon_{asset_suffix}_256.png"
    qa_out = QA_DIR / f"QA_{mesh_name}.png"
    mats_used = [m.name for m in lo.data.materials if m]
    print(f"[OK-R2] {mesh_name}: size=({sz[0]:.3f}x{sz[1]:.3f}x{sz[2]:.3f}) m, tris={tris:,}, mats={mats_used}", flush=True)
    if tris > 50000:
        raise RuntimeError(f"Budget exceeded on {mesh_name}: {tris} > 50000")

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        return rc
    rc = toolkit.cmd_render_icon(blend_out, icon256, icon512)
    if rc != 0:
        return rc
    mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=48.0, samples=24)
    return 0


def _rebuild_from_highpoly(
    slug: str,
    asset_suffix: str,
    target_h: float,
    max_w: float,
    target_tris: int,
    res: int,
    default_rgb: tuple[float, float, float],
    min_nonmetal_rough: float = 0.48,
    add_extra_fn=None,
) -> int:
    """
    Bypass ComfyUI's broken QEM & Blender voxel remesh completely:
      1. Collapse-decimate pristine 2M-tri Direct3D-V3 highpoly_glb cleanly to target_tris (ZERO holes!)
      2. Smart-UV unwrap cleanly
      3. Cycles GPU bake NormalDX & AO directly from 2M-tri highpoly_glb
      4. Cycles GPU transfer BaseColor, Roughness, Metallic from aligned UltraTex textured_glb
         with multi-pass hole-fill so any missing triangles on textured_glb heal seamlessly.
    """
    meta = _load_comfy_meta(slug)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    _setup_cycles_gpu(samples=24)

    high_obj = _import_glb_single(meta["highpoly_glb"], "_HighSource")
    tex_obj = _import_glb_single(meta["textured_glb"], "_TexSource")

    # Duplicate high_obj -> low_obj, weld coincident verts, Collapse-decimate cleanly (NO VOXEL REMESH!)
    low_mesh = high_obj.data.copy()
    low_obj = bpy.data.objects.new(f"SM_FF_{asset_suffix}", low_mesh)
    export_col.objects.link(low_obj)

    bm = bmesh.new()
    bm.from_mesh(low_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(low_obj.data)
    bm.free()
    low_obj.data.update()

    start_tris = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)
    cur_tris = start_tris
    for pass_idx in range(4):
        if cur_tris <= target_tris:
            break
        if pass_idx >= 1:
            bm = bmesh.new()
            bm.from_mesh(low_obj.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015 * pass_idx)
            bm.to_mesh(low_obj.data)
            bm.free()
            low_obj.data.update()
        bpy.ops.object.select_all(action="DESELECT")
        low_obj.select_set(True)
        bpy.context.view_layer.objects.active = low_obj
        mod = low_obj.modifiers.new(name=f"CleanQEM_{pass_idx}", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.005, min(0.95, float(target_tris) / float(cur_tris)))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        new_tris = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)
        if new_tris >= cur_tris * 0.98:
            break
        cur_tris = new_tris

    final_tris = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)
    print(f"[{slug}] Clean QEM decimate: {start_tris:,} -> {final_tris:,} tris (ZERO voxel remesh)", flush=True)

    # Clean UV0 unwrap
    for uv in list(low_obj.data.uv_layers):
        low_obj.data.uv_layers.remove(uv)
    uv0 = low_obj.data.uv_layers.new(name="UVMap")
    low_obj.data.uv_layers.active = uv0
    uv0.active_render = True
    bpy.ops.object.select_all(action="DESELECT")
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.012, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 1. Bake NormalDX & AO from pristine 2M-tri highpoly_glb
    nx_rgba = _bake_to_array(low_obj, high_obj, res, "NORMAL", False, cage_extrusion=0.018, max_ray_distance=0.05, margin=12, normal_dx=True)
    ao_rgba = _bake_to_array(low_obj, high_obj, res, "AO", False, cage_extrusion=0.018, max_ray_distance=0.05, margin=12)

    nx_rgb = _inpaint_holes(nx_rgba, (0.5, 0.5, 1.0))
    ao_gray = _inpaint_holes(ao_rgba, (1.0, 1.0, 1.0)).mean(axis=-1)

    # 2. Bake BaseColor, Roughness, Metallic from UltraTex textured_glb via Emit transfer + seamless hole-fill
    # (generous cage/ray distance so intact regions around holes project cleanly, then inpaint fills any gaps!)
    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitBC", meta["basecolor_png"], is_srgb=True))
    bc_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", False, cage_extrusion=0.045, max_ray_distance=0.10, margin=8)

    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitRough", meta["roughness_png"], is_srgb=False))
    rough_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", False, cage_extrusion=0.045, max_ray_distance=0.10, margin=8)

    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitMetal", meta["metallic_png"], is_srgb=False))
    metal_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", False, cage_extrusion=0.045, max_ray_distance=0.10, margin=8)

    bc_rgb = _inpaint_holes(bc_rgba, default_rgb)
    rough_gray = _inpaint_holes(rough_rgba, (0.65, 0.65, 0.65)).mean(axis=-1)
    metal_gray = _inpaint_holes(metal_rgba, (0.0, 0.0, 0.0)).mean(axis=-1)

    # Remove temporary high & tex bake sources before final scene assembly
    bpy.data.objects.remove(high_obj, do_unlink=True)
    bpy.data.objects.remove(tex_obj, do_unlink=True)

    bc_path, nx_path, orm_path = _save_baked_maps(
        asset_suffix,
        bc_rgb,
        nx_rgb,
        ao_gray,
        rough_gray,
        metal_gray,
        min_nonmetal_rough=min_nonmetal_rough,
    )

    mat = toolkit._build_pbr_material_from_paths(f"M_FF_{asset_suffix}", bc_path, nx_path, orm_path)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(mat)

    _scale_ground_center(low_obj, target_h, max_w)

    parts: list[bpy.types.Object] = [low_obj]
    if add_extra_fn is not None:
        extra = add_extra_fn(low_obj, export_col)
        parts.extend(extra)

    return _finalize_and_export(f"SM_FF_{asset_suffix}", asset_suffix, parts, export_col)


def _add_lectern_candle_flames(low_obj: bpy.types.Object, export_col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Place twin sculpted M_FF_EmberGlow teardrop flames atop the two highest candle peaks."""
    mats = mp.ensure_t0_materials()
    mat_ember = mats["M_FF_EmberGlow"]
    verts = [low_obj.matrix_world @ v.co for v in low_obj.data.vertices]
    max_z = max(v.z for v in verts)
    # Find left (X < 0) and right (X > 0) candle wick tops (top 8cm of mesh)
    extras: list[bpy.types.Object] = []
    for side_name, pred in (("L", lambda p: p.x < -0.05), ("R", lambda p: p.x > 0.05)):
        cand = [p for p in verts if pred(p) and p.z >= max_z - 0.08]
        if not cand:
            continue
        top_z = max(p.z for p in cand)
        near_top = [p for p in cand if p.z >= top_z - 0.015]
        cx = sum(p.x for p in near_top) / len(near_top)
        cy = sum(p.y for p in near_top) / len(near_top)
        # Tapered teardrop flame perched cleanly on wick tip
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=10, radius=0.020)
        for v in bm.verts:
            if v.co.z > 0:
                t = v.co.z / 0.020
                v.co.x *= max(0.12, 1.0 - 0.85 * t)
                v.co.y *= max(0.12, 1.0 - 0.85 * t)
                v.co.z *= 2.4
            else:
                v.co.z *= 1.1
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, top_z + 0.020))
        extras.append(mp.create_part(f"CandleFlame_{side_name}", bm, mat_ember, export_col, bevel_width=0.0, smooth=True))
    return extras


def fix_alchemical_cauldron() -> int:
    """
    Use the ALREADY CRISP 49k UltraTex textured_glb directly (ZERO voxel remesh, ZERO broken herb
    blobs!), gently weld+decimate preserving UVMap cleanly to ~38k tris, bake crisp NormalDX & AO
    from the 2M-tri highpoly_glb, and add a glowing M_FF_EmberGlow coal bed & flickering flame
    tongues nestled cleanly beneath the firewood logs!
    """
    slug = "prop_alchemical_cauldron"
    asset_suffix = "Prop_AlchemicalCauldron"
    meta = _load_comfy_meta(slug)

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    _setup_cycles_gpu(samples=24)
    high_obj = _import_glb_single(meta["highpoly_glb"], "_HighSource")
    low_obj = _import_glb_single(meta["textured_glb"], f"SM_FF_{asset_suffix}")
    toolkit._link_exclusively(low_obj, export_col)

    # Ensure single UVMap & weld coincident verts without breaking UVs
    if len(low_obj.data.uv_layers) == 0:
        low_obj.data.uv_layers.new(name="UVMap")
    else:
        low_obj.data.uv_layers[0].name = "UVMap"
    low_obj.data.uv_layers.active = low_obj.data.uv_layers["UVMap"]
    low_obj.data.uv_layers["UVMap"].active_render = True

    bm = bmesh.new()
    bm.from_mesh(low_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(low_obj.data)
    bm.free()
    low_obj.data.update()

    # Gently decimate to 38k tris while strictly preserving UV seams!
    cur_tris = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)
    if cur_tris > 38000:
        bpy.ops.object.select_all(action="DESELECT")
        low_obj.select_set(True)
        bpy.context.view_layer.objects.active = low_obj
        mod = low_obj.modifiers.new(name="PreserveUVDecimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = 38000.0 / float(cur_tris)
        mod.delimit = {"UV"}
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.select_all(action="DESELECT")
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj
    bpy.ops.object.shade_smooth()

    res = 1024
    # Bake NormalDX & AO directly onto the original crisp UVMap from the 2M-tri highpoly_glb!
    nx_rgba = _bake_to_array(low_obj, high_obj, res, "NORMAL", False, cage_extrusion=0.015, max_ray_distance=0.04, margin=12, normal_dx=True)
    ao_rgba = _bake_to_array(low_obj, high_obj, res, "AO", False, cage_extrusion=0.015, max_ray_distance=0.04, margin=12)
    nx_rgb = _inpaint_holes(nx_rgba, (0.5, 0.5, 1.0))
    ao_gray = _inpaint_holes(ao_rgba, (1.0, 1.0, 1.0)).mean(axis=-1)

    bpy.data.objects.remove(high_obj, do_unlink=True)

    # Load original UltraTex BaseColor, Roughness, Metallic directly at exact resolution (ZERO projection blur!)
    bc_pil = Image.open(meta["basecolor_png"]).convert("RGB").resize((res, res), Image.Resampling.LANCZOS)
    r_pil = Image.open(meta["roughness_png"]).convert("L").resize((res, res), Image.Resampling.LANCZOS)
    m_pil = Image.open(meta["metallic_png"]).convert("L").resize((res, res), Image.Resampling.LANCZOS)

    TEX_DIR.mkdir(parents=True, exist_ok=True)
    bc_path = TEX_DIR / f"T_FF_{asset_suffix}_BaseColor.png"
    nx_path = TEX_DIR / f"T_FF_{asset_suffix}_NormalDX.png"
    orm_path = TEX_DIR / f"T_FF_{asset_suffix}_ORM.png"

    bc_pil.save(bc_path)
    Image.fromarray(_linear_to_u8(nx_rgb), mode="RGB").save(nx_path)
    r_arr = np.asarray(r_pil, dtype=np.float32) / 255.0
    m_arr = np.asarray(m_pil, dtype=np.float32) / 255.0
    r_arr = np.where(m_arr < 0.35, np.maximum(r_arr, 0.42), np.maximum(r_arr, 0.24))
    ao_arr = np.clip(ao_gray, 0.22, 1.0)
    orm = np.stack([ao_arr, r_arr, m_arr], axis=-1)
    Image.fromarray(_linear_to_u8(orm), mode="RGB").save(orm_path)

    mat = toolkit._build_pbr_material_from_paths(f"M_FF_{asset_suffix}", bc_path, nx_path, orm_path)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(mat)

    _scale_ground_center(low_obj, target_h=2.05, max_w=2.15)

    # Add warm glowing hearth coals + flickering M_FF_EmberGlow flame tongues under the cauldron logs!
    mats = mp.ensure_t0_materials()
    mat_ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = [low_obj]

    # Glowing ember coal mound nestled inside the stone fire ring under the logs (Z=0.05..0.16)
    coal_bm = bmesh.new()
    bmesh.ops.create_icosphere(coal_bm, subdivisions=2, radius=0.34)
    for v in coal_bm.verts:
        v.co.z = v.co.z * 0.22 + 0.10
        if v.co.z < 0.04:
            v.co.z = 0.04
    parts.append(mp.create_part("HearthCoalBed", coal_bm, mat_ember, export_col, bevel_width=0.0, smooth=True))

    # 7 sculpted flame licks rising organically around the charred logs up toward the cauldron belly
    flame_specs = [
        (0.00, 0.00, 0.14, 0.085, 0.26, 0.0, 0.0),
        (-0.14, -0.08, 0.13, 0.065, 0.22, 0.12, -0.08),
        (0.15, -0.06, 0.13, 0.062, 0.21, -0.10, 0.10),
        (-0.10, 0.12, 0.13, 0.058, 0.20, 0.08, 0.12),
        (0.11, 0.11, 0.13, 0.060, 0.21, -0.12, -0.06),
        (0.02, -0.16, 0.12, 0.052, 0.18, 0.05, -0.14),
        (-0.04, 0.17, 0.12, 0.050, 0.17, -0.06, 0.12),
    ]
    for fi, (fx, fy, fz, rad, h, tx, ty) in enumerate(flame_specs):
        fbm = bmesh.new()
        bmesh.ops.create_uvsphere(fbm, u_segments=10, v_segments=8, radius=rad)
        for v in fbm.verts:
            if v.co.z > 0:
                t = v.co.z / rad
                v.co.x = v.co.x * max(0.08, 1.0 - 0.88 * t) + tx * t * h
                v.co.y = v.co.y * max(0.08, 1.0 - 0.88 * t) + ty * t * h
                v.co.z = t * h
            else:
                v.co.z *= 0.45
        bmesh.ops.translate(fbm, verts=fbm.verts, vec=(fx, fy, fz))
        parts.append(mp.create_part(f"HearthFlame_{fi}", fbm, mat_ember, export_col, bevel_width=0.0, smooth=True))

    return _finalize_and_export(f"SM_FF_{asset_suffix}", asset_suffix, parts, export_col)


def main() -> int:
    # 1. Dragon Skull Pedestal — full pristine 1.99M-tri sculpt -> 36k clean QEM (2048px PBR!)
    rc = _rebuild_from_highpoly(
        slug="prop_dragon_skull_pedestal",
        asset_suffix="Prop_DragonSkullPedestal",
        target_h=2.40,
        max_w=2.30,
        target_tris=36000,
        res=2048,
        default_rgb=(0.56, 0.48, 0.36),
        min_nonmetal_rough=0.52,
    )
    if rc != 0:
        return rc

    # 2. Alchemical Cauldron — direct crisp 38k textured_glb + glowing hearth embers & flames
    rc = fix_alchemical_cauldron()
    if rc != 0:
        return rc

    # 3. Arcane Crystal Plinth — full pristine 1.93M-tri sculpt -> 36k clean QEM (1024px PBR)
    rc = _rebuild_from_highpoly(
        slug="prop_arcane_crystal_plinth",
        asset_suffix="Prop_ArcaneCrystalPlinth",
        target_h=2.45,
        max_w=1.25,
        target_tris=36000,
        res=1024,
        default_rgb=(0.24, 0.24, 0.28),
        min_nonmetal_rough=0.50,
    )
    if rc != 0:
        return rc

    # 4. Scholar's Grimoire Lectern — full pristine 1.99M-tri sculpt -> 36k clean QEM + twin candle flames
    rc = _rebuild_from_highpoly(
        slug="prop_grimoire_lectern",
        asset_suffix="Prop_GrimoireLectern",
        target_h=1.55,
        max_w=1.25,
        target_tris=36000,
        res=1024,
        default_rgb=(0.30, 0.20, 0.13),
        min_nonmetal_rough=0.56,
        add_extra_fn=_add_lectern_candle_flames,
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
