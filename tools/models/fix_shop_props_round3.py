#!/usr/bin/env python3
"""
Round-3 AAA Watertight Fix for the 3 remaining Guild Shop props:
  - SM_FF_Prop_DragonSkullPedestal
  - SM_FF_Prop_ArcaneCrystalPlinth
  - SM_FF_Prop_GrimoireLectern

(SM_FF_Prop_AlchemicalCauldron was already perfected in Round 2!)

Pipeline per prop:
  1. Import pristine ~1.98M-tri Direct3D-V3 highpoly_glb.
  2. SOLIDIFY (0.006) -> Fine VOXEL REMESH (0.0020) -> Clean QEM COLLAPSE (36,000 tris)
     Converts any open/inverted-normal triangle soup into a 100% watertight, zero-hole,
     razor-sharp manifold mesh preserving every fang, horn, filigree prong, book page, & candle.
  3. Clean Smart-UV0 unwrap (island_margin=0.012).
  4. Cycles GPU bake NormalDX & AO directly from the pristine 1.98M-tri highpoly_glb.
  5. Cycles GPU bake BaseColor, Roughness, Metallic from UltraTex textured_glb with tight
     ray distance + black-hole rejection + smooth multi-pass inpainting + clean per-prop
     3D-zone polish (e.g., creamy candles/parchment on lectern, icy cyan-violet crystal tips
     on plinth, aged bone + glowing cyan eyes on dragon skull) & matte non-metal roughness clamp.
  6. Export UE5 FBX, render normalized 512/256 icons, and render 3-view Cycles QA sheets.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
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


def _make_pos_emit_mat(name: str) -> bpy.types.Material:
    """Emits raw object-space XYZ mapped from [-0.5, +0.5] -> [0, 1] for exact 3D-zone texel lookup."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vec_add = nt.nodes.new("ShaderNodeVectorMath")
    vec_add.operation = "ADD"
    vec_add.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(geom.outputs["Position"], vec_add.inputs[0])
    nt.links.new(vec_add.outputs["Vector"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _bake_to_array(
    low_obj: bpy.types.Object,
    src_obj: bpy.types.Object | None,
    res: int,
    bake_type: str,
    cage_extrusion: float = 0.018,
    max_ray_distance: float = 0.045,
    margin: int = 12,
    normal_dx: bool = False,
) -> np.ndarray:
    img = bpy.data.images.new(
        name=f"_Bake_{bake_type}",
        width=res,
        height=res,
        alpha=True,
        float_buffer=(src_obj is None),  # float precision for position map
    )
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.zeros(res * res * 4, dtype=np.float32))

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
    low_obj.hide_render = False
    low_obj.hide_viewport = False
    if src_obj is not None:
        src_obj.hide_render = False
        src_obj.hide_viewport = False
        src_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    bake = bpy.context.scene.render.bake
    bake.use_selected_to_active = src_obj is not None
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
    arr = np.flipud(arr.reshape((res, res, 4))).copy()
    bpy.data.images.remove(img)
    return arr


def _inpaint_masked(rgb: np.ndarray, valid: np.ndarray, default_rgb: tuple[float, float, float], iters: int = 160) -> np.ndarray:
    out = rgb.copy()
    v = valid.copy()
    if v.all():
        return out
    if not v.any():
        out[:, :, 0] = default_rgb[0]
        out[:, :, 1] = default_rgb[1]
        out[:, :, 2] = default_rgb[2]
        return out
    for _ in range(iters):
        if v.all():
            break
        acc = np.zeros_like(out)
        cnt = np.zeros(v.shape, dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sv = np.roll(np.roll(v, dy, axis=0), dx, axis=1)
                sc = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
                m = sv & (~v)
                acc[m] += sc[m]
                cnt[m] += 1.0
        grow = cnt > 0.5
        if not grow.any():
            break
        out[grow] = acc[grow] / cnt[grow, None]
        v[grow] = True
    if not v.all():
        out[~v] = np.array(default_rgb, dtype=np.float32)
    return out


def _linear_to_srgb_u8(arr: np.ndarray) -> np.ndarray:
    c = np.clip(arr, 0.0, 1.0)
    srgb = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-8), 1.0 / 2.4) - 0.055)
    return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)


def _linear_to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(np.round(np.clip(arr, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8)


def _scale_ground_center(obj: bpy.types.Object, target_h: float, max_w: float) -> None:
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
    obj.location += Vector((-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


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

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_z = min(v.z for v in verts_co)
    if abs(min_z) > 1e-5:
        lo.location.z -= min_z
        bpy.ops.object.transform_apply(location=True)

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
    print(f"[OK-R3] {mesh_name}: size=({sz[0]:.3f}x{sz[1]:.3f}x{sz[2]:.3f}) m, tris={tris:,}, mats={mats_used}", flush=True)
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


def _build_watertight_prop(
    slug: str,
    asset_suffix: str,
    target_h: float,
    max_w: float,
    target_tris: int,
    res: int,
    default_rgb: tuple[float, float, float],
    min_nonmetal_rough: float = 0.52,
    post_tex_fn=None,
    add_extra_fn=None,
) -> int:
    meta = _load_comfy_meta(slug)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    _setup_cycles_gpu(samples=24)
    high_obj = _import_glb_single(meta["highpoly_glb"], "_HighSource")
    tex_obj = _import_glb_single(meta["textured_glb"], "_TexSource")

    # 1. SOLIDIFY -> Fine VOXEL -> Clean 36k QEM COLLAPSE (100% watertight, zero origami, zero holes!)
    low_mesh = high_obj.data.copy()
    low_obj = bpy.data.objects.new(f"SM_FF_{asset_suffix}", low_mesh)
    export_col.objects.link(low_obj)
    bpy.ops.object.select_all(action="DESELECT")
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    sol = low_obj.modifiers.new("SolidifySoup", "SOLIDIFY")
    sol.thickness = 0.006
    sol.offset = 0.0
    bpy.ops.object.modifier_apply(modifier=sol.name)

    rem = low_obj.modifiers.new("WatertightRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.0020
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)
    t_rem = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)

    dec = low_obj.modifiers.new("CleanDec", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = min(1.0, float(target_tris) / max(t_rem, 1))
    dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=dec.name)
    t_dec = sum(max(1, len(p.vertices) - 2) for p in low_obj.data.polygons)
    print(f"[{slug}] Watertight Solidify+Voxel+QEM: {t_rem:,} -> {t_dec:,} tris", flush=True)

    # Clean UV0
    for uv in list(low_obj.data.uv_layers):
        low_obj.data.uv_layers.remove(uv)
    uv0 = low_obj.data.uv_layers.new(name="UVMap")
    low_obj.data.uv_layers.active = uv0
    uv0.active_render = True
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.012, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 2. Bake Position map (object-space XYZ in [-0.5..+0.5]) for exact 3D zone refinement
    pos_mat = _make_pos_emit_mat("_PosMat")
    low_obj.data.materials.clear()
    low_obj.data.materials.append(pos_mat)
    pos_rgba = _bake_to_array(low_obj, None, res, "EMIT", margin=8)
    pos_xyz = pos_rgba[:, :, :3] - 0.5  # exact raw XYZ per texel!

    # Reset bake material on low_obj
    low_obj.data.materials.clear()
    bmat = bpy.data.materials.new("_LowBakeMat")
    bmat.use_nodes = True
    low_obj.data.materials.append(bmat)

    # 3. Bake NormalDX & AO directly from pristine 1.98M-tri highpoly_glb
    nx_rgba = _bake_to_array(low_obj, high_obj, res, "NORMAL", cage_extrusion=0.014, max_ray_distance=0.04, margin=12, normal_dx=True)
    ao_rgba = _bake_to_array(low_obj, high_obj, res, "AO", cage_extrusion=0.014, max_ray_distance=0.04, margin=12)
    nx_rgb = _inpaint_masked(nx_rgba[:, :, :3], nx_rgba[:, :, 3] > 0.5, (0.5, 0.5, 1.0))
    ao_gray = _inpaint_masked(ao_rgba[:, :, :3], ao_rgba[:, :, 3] > 0.5, (1.0, 1.0, 1.0)).mean(axis=-1)

    # 4. Transfer BaseColor, Roughness, Metallic from UltraTex textured_glb with tight ray distance
    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitBC", meta["basecolor_png"], is_srgb=True))
    bc_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", cage_extrusion=0.028, max_ray_distance=0.055, margin=4)

    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitRough", meta["roughness_png"], is_srgb=False))
    r_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", cage_extrusion=0.028, max_ray_distance=0.055, margin=4)

    tex_obj.data.materials.clear()
    tex_obj.data.materials.append(_make_emit_source_mat("_EmitMetal", meta["metallic_png"], is_srgb=False))
    m_rgba = _bake_to_array(low_obj, tex_obj, res, "EMIT", cage_extrusion=0.028, max_ray_distance=0.055, margin=4)

    bpy.data.objects.remove(high_obj, do_unlink=True)
    bpy.data.objects.remove(tex_obj, do_unlink=True)

    # Reject unhit texels AND ultra-dark hole-shadow artifacts (luminance < 0.012 linear) before inpainting
    lum = 0.2126 * bc_rgba[:, :, 0] + 0.7152 * bc_rgba[:, :, 1] + 0.0722 * bc_rgba[:, :, 2]
    valid_bc = (bc_rgba[:, :, 3] > 0.5) & (lum > 0.010)
    bc_rgb = _inpaint_masked(bc_rgba[:, :, :3], valid_bc, default_rgb)
    rough_gray = _inpaint_masked(r_rgba[:, :, :3], valid_bc, (0.65, 0.65, 0.65)).mean(axis=-1)
    metal_gray = _inpaint_masked(m_rgba[:, :, :3], valid_bc, (0.0, 0.0, 0.0)).mean(axis=-1)

    if post_tex_fn is not None:
        bc_rgb, rough_gray, metal_gray = post_tex_fn(bc_rgb, rough_gray, metal_gray, ao_gray, pos_xyz, bc_rgba[:, :, 3] > 0.5)

    # Clamp overly shiny plastic look on non-metallic areas
    m = np.clip(metal_gray, 0.0, 1.0)
    r = np.clip(rough_gray, 0.0, 1.0)
    r = np.where(m < 0.35, np.maximum(r, min_nonmetal_rough), np.maximum(r, 0.24))
    ao = np.clip(ao_gray, 0.24, 1.0)

    TEX_DIR.mkdir(parents=True, exist_ok=True)
    bc_path = TEX_DIR / f"T_FF_{asset_suffix}_BaseColor.png"
    nx_path = TEX_DIR / f"T_FF_{asset_suffix}_NormalDX.png"
    orm_path = TEX_DIR / f"T_FF_{asset_suffix}_ORM.png"
    Image.fromarray(_linear_to_srgb_u8(bc_rgb), mode="RGB").save(bc_path)
    Image.fromarray(_linear_to_u8(nx_rgb), mode="RGB").save(nx_path)
    Image.fromarray(_linear_to_u8(np.stack([ao, r, m], axis=-1)), mode="RGB").save(orm_path)

    mat = toolkit._build_pbr_material_from_paths(f"M_FF_{asset_suffix}", bc_path, nx_path, orm_path)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(mat)

    _scale_ground_center(low_obj, target_h, max_w)
    parts: list[bpy.types.Object] = [low_obj]
    if add_extra_fn is not None:
        parts.extend(add_extra_fn(low_obj, export_col))

    return _finalize_and_export(f"SM_FF_{asset_suffix}", asset_suffix, parts, export_col)


def _polish_dragon_skull_tex(bc, r, m, ao, pos, hit):
    """Ensure warm aged ivory bone + rich sepia AO crevices on the skull & clean weathered stone/brass on pedestal."""
    z = pos[:, :, 2]
    # Preserve cyan/turquoise eye sockets where blue+green clearly exceed red!
    is_cyan_eye = (bc[:, :, 2] > bc[:, :, 0] * 1.15) & (bc[:, :, 1] > bc[:, :, 0] * 1.10) & (z > 0.08)
    # Upper skull zone (above pedestal top Z ~ 0.00, excluding dark mahogany cradle back)
    lum = 0.2126 * bc[:, :, 0] + 0.7152 * bc[:, :, 1] + 0.0722 * bc[:, :, 2]
    is_cradle = (z > -0.04) & (z < 0.14) & (bc[:, :, 0] > bc[:, :, 2] * 1.5) & (lum < 0.18)
    is_skull = (z > 0.01) & (~is_cradle) & (~is_cyan_eye)
    # Clean warm aged bone tint blended gently wherever hit was weak/dirty or missing
    bone_ridge = np.array([0.62, 0.50, 0.34], dtype=np.float32)
    bone_crev = np.array([0.14, 0.09, 0.05], dtype=np.float32)
    ao_t = np.clip((ao - 0.30) / 0.65, 0.0, 1.0)[:, :, None]
    clean_bone = bone_crev * (1.0 - ao_t) + bone_ridge * ao_t
    # Blend 55% clean bone shader + 45% UltraTex on skull, 100% clean bone on unhit horn tips/fangs
    w = np.where(hit, 0.55, 0.95)[:, :, None]
    bc = np.where(is_skull[:, :, None], bc * (1.0 - w) + clean_bone * w, bc)
    # Brighten turquoise eye sockets nicely
    eye_glow = np.array([0.12, 0.68, 0.78], dtype=np.float32)
    bc = np.where(is_cyan_eye[:, :, None], bc * 0.45 + eye_glow * 0.55, bc)
    r = np.where(is_skull, np.clip(0.58 + (1.0 - ao) * 0.25, 0.52, 0.85), r)
    m = np.where(is_skull, 0.0, m)
    return bc, r, m


def _polish_arcane_crystal_tex(bc, r, m, ao, pos, hit):
    """Give the faceted crystal spires a clean luminous icy-cyan-to-violet sheen and crisp dark stone/bronze plinth."""
    z = pos[:, :, 2]
    rad_xy = np.sqrt(pos[:, :, 0] ** 2 + pos[:, :, 1] ** 2)
    # Crystal cluster sits at top center (Z > 0.22 inside crown, or Z > 0.32 everywhere)
    is_crystal = (z > 0.33) | ((z > 0.21) & (rad_xy < 0.088))
    # Height gradient inside crystal: glowing icy cyan base -> luminous royal violet-cyan tips
    t_h = np.clip((z - 0.21) / 0.26, 0.0, 1.0)[:, :, None]
    cyan = np.array([0.14, 0.72, 0.95], dtype=np.float32)
    violet = np.array([0.42, 0.28, 0.88], dtype=np.float32)
    crystal_col = cyan * (1.0 - t_h * 0.65) + violet * (t_h * 0.65)
    # Blend cleanly with UltraTex crystal colors (heavier on clean shader where textured_glb had missing tip)
    wc = np.where(hit, 0.62, 0.95)[:, :, None]
    bc = np.where(is_crystal[:, :, None], bc * (1.0 - wc) + crystal_col * wc, bc)
    r = np.where(is_crystal, 0.16, np.maximum(r, 0.52))
    m = np.where(is_crystal, 0.05, m)

    # Pedestal dark stone + antique bronze: clean out any bluish bleed from old holes on column!
    is_plinth = ~is_crystal
    has_blue_bleed = is_plinth & (bc[:, :, 2] > bc[:, :, 0] * 1.08)
    stone_base = (np.array([0.10, 0.095, 0.09], dtype=np.float32) * (0.55 + 0.65 * ao[:, :, None]))
    bc = np.where(has_blue_bleed[:, :, None], stone_base, bc)
    return bc, r, m


def _polish_grimoire_lectern_tex(bc, r, m, ao, pos, hit):
    """Clean out torn black holes on open grimoire pages, restore creamy beeswax candles & matte oiled oak."""
    z = pos[:, :, 2]
    x = pos[:, :, 0]
    y = pos[:, :, 1]
    lum = 0.2126 * bc[:, :, 0] + 0.7152 * bc[:, :, 1] + 0.0722 * bc[:, :, 2]

    # 1. Twin beeswax candles & brass candlesticks perched at top corners (Z > 0.26, |X| > 0.14)
    is_candle_wax = (z > 0.305) & (np.abs(x) > 0.13)
    is_candle_holder = (z > 0.245) & (z <= 0.305) & (np.abs(x) > 0.13)
    wax_col = np.array([0.78, 0.68, 0.48], dtype=np.float32) * (0.72 + 0.35 * ao[:, :, None])
    brass_col = np.array([0.52, 0.36, 0.14], dtype=np.float32) * (0.65 + 0.45 * ao[:, :, None])
    bc = np.where(is_candle_wax[:, :, None], wax_col, bc)
    bc = np.where(is_candle_holder[:, :, None], brass_col, bc)
    r = np.where(is_candle_wax, 0.52, r)
    m = np.where(is_candle_wax, 0.0, m)
    r = np.where(is_candle_holder, 0.30, r)
    m = np.where(is_candle_holder, 0.85, m)

    # 2. Open Grimoire pages on the sloped top (Z > 0.08, |X| < 0.22, Y < 0.10): heal any dark hole tears into clean aged parchment!
    is_book_zone = (z > 0.08) & (z < 0.28) & (np.abs(x) < 0.22) & (y < 0.11)
    is_torn_dark = is_book_zone & ((~hit) | (lum < 0.14))
    parchment = np.array([0.74, 0.60, 0.38], dtype=np.float32) * (0.65 + 0.42 * ao[:, :, None])
    bc = np.where(is_torn_dark[:, :, None], parchment, bc)
    r = np.where(is_book_zone, np.maximum(r, 0.72), r)
    m = np.where(is_book_zone, 0.0, m)

    # 3. Ensure dark oiled oak wood everywhere else stays warm & matte (never glossy plastic!)
    is_wood_dark_hole = (~is_book_zone) & (~is_candle_wax) & (~is_candle_holder) & ((~hit) | (lum < 0.035))
    oak_col = np.array([0.16, 0.085, 0.042], dtype=np.float32) * (0.55 + 0.65 * ao[:, :, None])
    bc = np.where(is_wood_dark_hole[:, :, None], oak_col, bc)
    return bc, r, m


def _add_lectern_candle_flames(low_obj: bpy.types.Object, export_col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Place twin sculpted M_FF_EmberGlow teardrop flames perched cleanly atop both candle wicks."""
    mats = mp.ensure_t0_materials()
    mat_ember = mats["M_FF_EmberGlow"]
    verts = [low_obj.matrix_world @ v.co for v in low_obj.data.vertices]
    max_z = max(v.z for v in verts)
    extras: list[bpy.types.Object] = []
    for side_name, pred in (("L", lambda p: p.x < -0.10), ("R", lambda p: p.x > 0.10)):
        cand = [p for p in verts if pred(p) and p.z >= max_z - 0.10]
        if not cand:
            continue
        top_z = max(p.z for p in cand)
        near_top = [p for p in cand if p.z >= top_z - 0.015]
        cx = sum(p.x for p in near_top) / len(near_top)
        cy = sum(p.y for p in near_top) / len(near_top)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=10, radius=0.019)
        for v in bm.verts:
            if v.co.z > 0:
                t = v.co.z / 0.019
                v.co.x *= max(0.12, 1.0 - 0.85 * t)
                v.co.y *= max(0.12, 1.0 - 0.85 * t)
                v.co.z *= 2.35
            else:
                v.co.z *= 1.0
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, top_z + 0.018))
        extras.append(mp.create_part(f"CandleFlame_{side_name}", bm, mat_ember, export_col, bevel_width=0.0, smooth=True))
    return extras


def main() -> int:
    # 1. Dragon Skull Pedestal — 100% watertight 36k sculpt + 2048px aged bone & turquoise eyes
    rc = _build_watertight_prop(
        slug="prop_dragon_skull_pedestal",
        asset_suffix="Prop_DragonSkullPedestal",
        target_h=2.40,
        max_w=2.30,
        target_tris=36000,
        res=2048,
        default_rgb=(0.45, 0.39, 0.30),
        min_nonmetal_rough=0.56,
        post_tex_fn=_polish_dragon_skull_tex,
    )
    if rc != 0:
        return rc

    # 2. Arcane Crystal Plinth — 100% watertight 36k fluted obelisk + glowing cyan-violet crystal cluster
    rc = _build_watertight_prop(
        slug="prop_arcane_crystal_plinth",
        asset_suffix="Prop_ArcaneCrystalPlinth",
        target_h=2.45,
        max_w=1.25,
        target_tris=36000,
        res=1024,
        default_rgb=(0.14, 0.13, 0.13),
        min_nonmetal_rough=0.52,
        post_tex_fn=_polish_arcane_crystal_tex,
    )
    if rc != 0:
        return rc

    # 3. Scholar's Grimoire Lectern — 100% watertight 36k Gothic lectern + clean parchment + candle flames
    rc = _build_watertight_prop(
        slug="prop_grimoire_lectern",
        asset_suffix="Prop_GrimoireLectern",
        target_h=1.55,
        max_w=1.25,
        target_tris=36000,
        res=1024,
        default_rgb=(0.18, 0.10, 0.05),
        min_nonmetal_rough=0.58,
        post_tex_fn=_polish_grimoire_lectern_tex,
        add_extra_fn=_add_lectern_candle_flames,
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
