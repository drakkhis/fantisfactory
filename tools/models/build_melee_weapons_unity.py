#!/usr/bin/env python3
"""
Blender 5.3.0 asset & PBR texture builder for melee weapons from local Unity Asset Store packs:
  - SM_FF_WardingRod / SM_FF_WardingRod_Item       <- AssetMaiden Dagger02 (replaces Xeno-Zapper)
  - SM_FF_ThunderMaul / SM_FF_ThunderMaul_Item     <- TriForge Mace_2 (replaces Xeno-Basher)

Reads source FBX + 4K textures directly from the downloaded .unitypackage archives,
packs 2K BaseColor / NormalDX (-Y) / ORM (R=AO, G=Roughness, B=Metallic) PNGs,
aligns grips cleanly to (0,0,0) matching SK_ShockShank_01 / SK_StunSpear_01 handle bones,
keeps all meshes <= 5,000 tris with preserved UV0 + Lightmap UV1 + UCX_* collision,
and renders diagonal 256/512 icons + 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_melee_weapons_unity.py
"""

from __future__ import annotations

import argparse
import math
import sys
import tarfile
import tempfile
from pathlib import Path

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

ASSET_MAIDEN_PKG = Path(
    "/home/drakkhis/.local/share/unity3d/Asset Store-5.x/"
    "Asset Maiden/3D ModelsPropsWeapons/Medieval weapons kit.unitypackage"
)
TRIFORGE_PKG = Path(
    "/home/drakkhis/.local/share/unity3d/Asset Store-5.x/"
    "TriForge Assets/3D ModelsPropsWeapons/"
    "Medieval Weapons - Melee Weapon Pack - Swords Axes Maces Polearms.unitypackage"
)

TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "weapons"

T0_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
T0_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
T0_ITEM_EXPORT_DIR = T0_EXPORT_DIR / "items"
T0_ICON_DIR = T0_EXPORT_DIR / "icons"
T0_QA_DIR = T0_EXPORT_DIR / "qa"

T3_BLEND_EQUIP_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "equipment"
T3_BLEND_ITEM_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "items"
T3_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03"
T3_EQUIP_EXPORT_DIR = T3_EXPORT_DIR / "equipment"
T3_ITEM_EXPORT_DIR = T3_EXPORT_DIR / "items"
T3_ICON_DIR = T3_EXPORT_DIR / "icons"
T3_QA_DIR = T3_EXPORT_DIR / "qa"

TEX_SIZE = (2048, 2048)

DAGGER_LIGHTS = [
    ("Studio_Key_Light", Vector((0.85, -0.95, 1.15)), 115.0, 0.9),
    ("Studio_Fill_Light", Vector((-0.95, -0.70, 0.65)), 60.0, 1.4),
    ("Studio_Rim_Light", Vector((-0.55, 0.95, 1.00)), 90.0, 1.0),
]

MACE_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.85, 2.15)), 240.0, 1.4),
    ("Studio_Fill_Light", Vector((-1.85, -1.40, 1.25)), 125.0, 2.2),
    ("Studio_Rim_Light", Vector((-1.05, 1.85, 1.85)), 180.0, 1.5),
]


def _extract_from_unitypackage(pkg_path: Path, wanted_paths: set[str], out_dir: Path) -> dict[str, Path]:
    """Extract requested asset paths from a .unitypackage tar.gz archive."""
    if not pkg_path.exists():
        raise FileNotFoundError(f"Unity package not found: {pkg_path}")

    extracted: dict[str, Path] = {}
    with tarfile.open(pkg_path, "r:gz") as tf:
        by_guid: dict[str, dict[str, tarfile.TarInfo]] = {}
        for m in tf.getmembers():
            parts = m.name.lstrip("./").split("/")
            if len(parts) < 2:
                continue
            by_guid.setdefault(parts[0], {})[parts[1]] = m

        for _guid, entries in by_guid.items():
            if "pathname" not in entries or "asset" not in entries:
                continue
            asset_rel = tf.extractfile(entries["pathname"]).read().decode("utf-8", errors="replace").splitlines()[0].strip()
            if asset_rel not in wanted_paths:
                continue
            dst = out_dir / asset_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            with open(dst, "wb") as f:
                f.write(tf.extractfile(entries["asset"]).read())
            extracted[asset_rel] = dst

    missing = sorted(wanted_paths - set(extracted.keys()))
    if missing:
        raise RuntimeError(f"Missing expected entries in {pkg_path.name}: {missing}")
    return extracted


def _downscale_and_convert_normal_dx(src_path: Path, dst_path: Path) -> None:
    """Convert Unity OpenGL (+Y) normal map to DirectX (-Y) 2048x2048 PNG with unit renormalization."""
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
        if rgb.size != TEX_SIZE:
            rgb = rgb.resize(TEX_SIZE, Image.Resampling.LANCZOS)
        arr = np.asarray(rgb, dtype=np.float32) / 255.0

    nx = arr[:, :, 0] * 2.0 - 1.0
    ny = -(arr[:, :, 1] * 2.0 - 1.0)  # Flip OpenGL +Y -> DirectX -Y
    nz = np.maximum(arr[:, :, 2] * 2.0 - 1.0, 0.01)
    mag = np.sqrt(nx * nx + ny * ny + nz * nz)
    mag = np.maximum(mag, 1e-6)
    nx /= mag
    ny /= mag
    nz /= mag

    out_arr = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=2)
    out_u8 = np.clip(np.rint(out_arr * 255.0), 0, 255).astype(np.uint8)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_u8, mode="RGB").save(dst_path)


def _load_blender_rgba_topdown(src_path: Path) -> np.ndarray:
    """Load 4-channel TIFF via Blender because PIL drops TIFF extra alpha (Smoothness) channels."""
    im = bpy.data.images.load(str(src_path), check_existing=False)
    try:
        w, h = int(im.size[0]), int(im.size[1])
        ch = int(im.channels)
        if ch < 4:
            raise RuntimeError(f"Expected 4 channels in {src_path}, got {ch}")
        arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, ch))
        return np.flipud(arr)
    finally:
        bpy.data.images.remove(im)


def pack_dagger_textures(am_files: dict[str, Path]) -> tuple[Path, Path, Path]:
    """Pack 2K BaseColor, NormalDX, and ORM from AssetMaiden Swords2 4K TIFFs."""
    TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
    bc_out = TEX_OUT_DIR / "T_FF_WardingRod_BaseColor.png"
    nx_out = TEX_OUT_DIR / "T_FF_WardingRod_NormalDX.png"
    orm_out = TEX_OUT_DIR / "T_FF_WardingRod_ORM.png"

    with Image.open(am_files["Assets/Medieval weapons kit/Textures/Swords2_AlbedoTransparency.tif"]) as im:
        im.convert("RGB").resize(TEX_SIZE, Image.Resampling.LANCZOS).save(bc_out)

    ms_arr = _load_blender_rgba_topdown(am_files["Assets/Medieval weapons kit/Textures/Swords2_MetallicSmoothness.tif"])
    metallic = np.clip(ms_arr[:, :, 0], 0.0, 1.0)
    smoothness = np.clip(ms_arr[:, :, 3], 0.0, 1.0)
    roughness = np.clip(1.0 - smoothness, 0.08, 0.96)
    ao = np.ones_like(metallic, dtype=np.float32)  # AssetMaiden diffuse already contains baked cavity AO
    orm_u8 = np.clip(np.rint(np.stack([ao, roughness, metallic], axis=2) * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(orm_u8, mode="RGB").resize(TEX_SIZE, Image.Resampling.LANCZOS).save(orm_out)

    _downscale_and_convert_normal_dx(am_files["Assets/Medieval weapons kit/Textures/Swords2_Normal.tif"], nx_out)
    print(f"[OK] Packed Dagger textures -> {TEX_OUT_DIR}/T_FF_WardingRod_*.png")
    return bc_out, nx_out, orm_out


def pack_mace_textures(tf_files: dict[str, Path]) -> tuple[Path, Path, Path]:
    """Pack 2K BaseColor, NormalDX, and ORM from TriForge Mace_2 4K HDRP textures."""
    TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
    bc_out = TEX_OUT_DIR / "T_FF_ThunderMaul_BaseColor.png"
    nx_out = TEX_OUT_DIR / "T_FF_ThunderMaul_NormalDX.png"
    orm_out = TEX_OUT_DIR / "T_FF_ThunderMaul_ORM.png"

    with Image.open(tf_files["Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_albedo.png"]) as im:
        im.convert("RGB").resize(TEX_SIZE, Image.Resampling.LANCZOS).save(bc_out)

    with Image.open(tf_files["Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_MaskMap.png"]) as im:
        rgba = np.asarray(im.convert("RGBA"), dtype=np.uint8)
        # Unity HDRP MaskMap: R=Metallic, G=AO, B=Detail, A=Smoothness -> ORM: R=AO, G=Roughness, B=Metallic
        ao = rgba[:, :, 1]
        rough = np.clip(255 - rgba[:, :, 3].astype(np.int16), 20, 245).astype(np.uint8)
        metal = rgba[:, :, 0]
        orm_img = Image.fromarray(np.stack([ao, rough, metal], axis=2), mode="RGB")
        orm_img.resize(TEX_SIZE, Image.Resampling.LANCZOS).save(orm_out)

    _downscale_and_convert_normal_dx(tf_files["Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_normal.png"], nx_out)
    print(f"[OK] Packed Mace textures -> {TEX_OUT_DIR}/T_FF_ThunderMaul_*.png")
    return bc_out, nx_out, orm_out


def _build_weapon_preview_material(
    mat_name: str,
    bc_path: Path,
    nx_path: Path,
    orm_path: Path,
    ao_strength: float = 0.55,
) -> bpy.types.Material:
    """Build Cycles preview material matching UE5 ORM + DirectX Normal (flips G back for OpenGL Cycles)."""
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    tex_bc.image.colorspace_settings.name = "sRGB"

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.image = bpy.data.images.load(str(orm_path), check_existing=True)
    tex_orm.image.colorspace_settings.name = "Non-Color"
    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])

    if ao_strength > 0.0:
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_strength
        nt.links.new(tex_bc.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(sep_orm.outputs["Red"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nx = nt.nodes.new("ShaderNodeTexImage")
    tex_nx.image = bpy.data.images.load(str(nx_path), check_existing=True)
    tex_nx.image.colorspace_settings.name = "Non-Color"
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_nx.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _import_single_clean_mesh(fbx_path: Path, export_col: bpy.types.Collection) -> bpy.types.Object:
    """Import FBX, strip embedded animation tracks & non-LOD0 nodes, bake transforms, preserve UV0."""
    before = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = [o for o in bpy.data.objects if o.as_pointer() not in before]

    meshes = [
        o for o in imported
        if o.type == "MESH" and not any(tag in o.name.upper() for tag in ("LOD1", "LOD2", "LOD3", "LOD_1", "LOD_2", "LOD_3"))
    ]
    if not meshes:
        meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh objects found in {fbx_path}")

    for o in imported:
        if o not in meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    for o in meshes:
        o.animation_data_clear()
        if o.data.animation_data:
            o.data.animation_data_clear()
        o.parent = None
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        toolkit._link_exclusively(o, export_col)
        if len(o.data.uv_layers) > 0:
            o.data.uv_layers[0].name = "UVMap"

    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        hero = bpy.context.active_object
    else:
        hero = meshes[0]
    return hero


def _center_xy_and_ground_z0(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    dx = -0.5 * (mn.x + mx.x)
    dy = -0.5 * (mn.y + mx.y)
    dz = -mn.z
    obj.data.transform(Matrix.Translation((dx, dy, dz)))
    obj.data.update()
    pts2 = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn2 = Vector((min(p.x for p in pts2), min(p.y for p in pts2), min(p.z for p in pts2)))
    mx2 = Vector((max(p.x for p in pts2), max(p.y for p in pts2), max(p.z for p in pts2)))
    return mn2, mx2


def _finalize_custom_uv_weapon(
    mesh_name: str,
    hero: bpy.types.Object,
    mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    blend_out: Path,
    fbx_out: Path,
    qa_out: Path,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    icon_cam_loc: Vector | None = None,
    icon_target: Vector | None = None,
    cam_lens: float = 48.0,
) -> None:
    """Keep UV0 intact, generate Lightmap UV1, add UCX box, export FBX, and render QA + icons."""
    hero.name = mesh_name
    hero.data.name = mesh_name
    hero.data.materials.clear()
    hero.data.materials.append(mat)
    toolkit._link_exclusively(hero, export_col)

    if len(hero.data.uv_layers) == 0:
        raise RuntimeError(f"{mesh_name} missing source UV0 layer")
    hero.data.uv_layers[0].name = "UVMap"
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ v.co for v in hero.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    sz = mx - mn
    ucx_center = tuple(0.5 * (mn + mx))
    ucx_size = tuple(sz + Vector((0.02, 0.02, 0.02)))

    ucx = mp.create_part(
        f"UCX_{mesh_name}_01",
        mp.bm_box(ucx_center, ucx_size),
        mat,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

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

    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(
        f"[OK] Built {mesh_name}: size=({sz.x:.3f} x {sz.y:.3f} x {sz.z:.3f}) m, "
        f"min=({mn.x:.3f}, {mn.y:.3f}, {mn.z:.3f}), max=({mx.x:.3f}, {mx.y:.3f}, {mx.z:.3f}), "
        f"tris={tris}, mats={len(hero.data.materials)}, uvs={[u.name for u in hero.data.uv_layers]}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    if toolkit.cmd_validate_export(blend_out, fbx_out) != 0:
        raise RuntimeError(f"FBX validation/export failed for {mesh_name}")

    # Render upright 3-angle QA strip first using upright cam_loc/target
    mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=cam_lens)

    # Render diagonal studio icon if requested (+34 deg roll like WoodcuttersAxe / ArchitectsStaff)
    if icon_256 is not None and icon_512 is not None:
        bpy.ops.wm.open_mainfile(filepath=str(blend_out))
        cam = bpy.data.objects.get("Studio_Icon_Camera")
        if cam is not None:
            cam.location = icon_cam_loc if icon_cam_loc is not None else cam_loc
            cam.data.lens = 54.0
            itgt = icon_target if icon_target is not None else target
            toolkit._point_at(cam, itgt)
            roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(34.0)), "XYZ").to_matrix()
            cam.rotation_euler = roll_mat.to_euler()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)


def build_dagger_assets(
    fbx_src: Path,
    tex_paths: tuple[Path, Path, Path],
) -> None:
    """Build SM_FF_WardingRod (equipped) + SM_FF_WardingRod_Item + icons + QA."""
    bc_p, nx_p, orm_p = tex_paths

    # 1. Equipped Dagger aligned to SK_ShockShank_01 handle bone at (0,0,0)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mat = _build_weapon_preview_material("M_FF_WardingRod", bc_p, nx_p, orm_p, ao_strength=0.0)
    hero = _import_single_clean_mesh(fbx_src, export_col)

    # Native bounds: Z in [-1.090, +1.783] m, leather grip center at z = -0.515 m.
    # Shift grip center to Z=0 and scale 0.165 -> ~0.474 m total length along +Z.
    xf = Matrix.Diagonal((0.165, 0.165, 0.165, 1.0)) @ Matrix.Translation((0.0, 0.0, 0.515))
    hero.data.transform(xf)
    hero.data.update()
    pts = [v.co for v in hero.data.vertices]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    hero.data.transform(Matrix.Translation((-cx, -cy, 0.0)))
    hero.data.update()

    _finalize_custom_uv_weapon(
        mesh_name="SM_FF_WardingRod",
        hero=hero,
        mat=mat,
        export_col=export_col,
        cam_loc=Vector((0.44, -0.58, 0.16)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=DAGGER_LIGHTS,
        blend_out=T0_BLEND_DIR / "SM_FF_WardingRod.blend",
        fbx_out=T0_EXPORT_DIR / "SM_FF_WardingRod.fbx",
        qa_out=T0_QA_DIR / "QA_SM_FF_WardingRod.png",
        icon_256=T0_ICON_DIR / "T_Icon_WardingRod_256.png",
        icon_512=T0_ICON_DIR / "T_Icon_WardingRod_512.png",
        icon_cam_loc=Vector((0.46, -0.60, 0.14)),
        icon_target=Vector((0.0, 0.0, 0.14)),
        cam_lens=48.0,
    )

    # 2. Resting conveyor/pickup item mesh laid flat & grounded at Z=0 (~0.545 m matching vanilla ShockShank)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mat = _build_weapon_preview_material("M_FF_WardingRod", bc_p, nx_p, orm_p, ao_strength=0.0)
    item = _import_single_clean_mesh(fbx_src, export_col)
    rot_item = Euler((math.radians(90.0), 0.0, math.radians(22.0)), "XYZ").to_matrix().to_4x4()
    item_xf = rot_item @ Matrix.Diagonal((0.190, 0.190, 0.190, 1.0)) @ Matrix.Translation((0.0, 0.0, 0.515))
    item.data.transform(item_xf)
    mn, mx = _center_xy_and_ground_z0(item)
    center = 0.5 * (mn + mx)

    _finalize_custom_uv_weapon(
        mesh_name="SM_FF_WardingRod_Item",
        hero=item,
        mat=mat,
        export_col=export_col,
        cam_loc=center + Vector((0.46, -0.50, 0.34)),
        target=center,
        lights=DAGGER_LIGHTS,
        blend_out=T0_BLEND_DIR / "SM_FF_WardingRod_Item.blend",
        fbx_out=T0_ITEM_EXPORT_DIR / "SM_FF_WardingRod_Item.fbx",
        qa_out=T0_QA_DIR / "QA_SM_FF_WardingRod_Item.png",
        cam_lens=50.0,
    )


def _prepare_mace_mesh(fbx_src: Path, export_col: bpy.types.Collection, scale_factor: float = 1.18) -> bpy.types.Object:
    """Import TriForge Mace_2, center grip XY at Z=0, scale to Basher size, and keep <= 4,900 tris."""
    hero = _import_single_clean_mesh(fbx_src, export_col)
    pts = [v.co for v in hero.data.vertices]
    grip_pts = [p for p in pts if -0.05 <= p.z <= 0.05] or pts
    gx = 0.5 * (min(p.x for p in grip_pts) + max(p.x for p in grip_pts))
    gy = 0.5 * (min(p.y for p in grip_pts) + max(p.y for p in grip_pts))
    xf = Matrix.Diagonal((scale_factor, scale_factor, scale_factor, 1.0)) @ Matrix.Translation((-gx, -gy, 0.0))
    hero.data.transform(xf)
    hero.data.update()

    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    if tris > 4900:
        ratio = 4750.0 / float(tris)
        mod = hero.modifiers.new("BudgetDecimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.75, min(0.95, ratio))
        mod.use_collapse_triangulate = True
        mod.delimit = {"UV", "NORMAL"}
        bpy.ops.object.select_all(action="DESELECT")
        hero.select_set(True)
        bpy.context.view_layer.objects.active = hero
        bpy.ops.object.modifier_apply(modifier=mod.name)
        new_tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
        print(f"[INFO] Decimated {fbx_src.name}: {tris} -> {new_tris} tris (ratio={mod.ratio:.3f})")
    return hero


def build_mace_assets(
    fbx_src: Path,
    tex_paths: tuple[Path, Path, Path],
) -> None:
    """Build SM_FF_ThunderMaul (equipped) + SM_FF_ThunderMaul_Item + icons + QA."""
    bc_p, nx_p, orm_p = tex_paths

    # 1. Equipped Mace aligned to SK_StunSpear_01 handle bone at (0,0,0)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mat = _build_weapon_preview_material("M_FF_ThunderMaul", bc_p, nx_p, orm_p, ao_strength=0.60)
    hero = _prepare_mace_mesh(fbx_src, export_col, scale_factor=1.18)

    _finalize_custom_uv_weapon(
        mesh_name="SM_FF_ThunderMaul",
        hero=hero,
        mat=mat,
        export_col=export_col,
        cam_loc=Vector((0.88, -1.18, 0.36)),
        target=Vector((0.0, 0.0, 0.35)),
        lights=MACE_LIGHTS,
        blend_out=T3_BLEND_EQUIP_DIR / "SM_FF_ThunderMaul.blend",
        fbx_out=T3_EQUIP_EXPORT_DIR / "SM_FF_ThunderMaul.fbx",
        qa_out=T3_QA_DIR / "QA_SM_FF_ThunderMaul.png",
        icon_256=T3_ICON_DIR / "T_Icon_ThunderMaul_256.png",
        icon_512=T3_ICON_DIR / "T_Icon_ThunderMaul_512.png",
        icon_cam_loc=Vector((0.95, -1.25, 0.35)),
        icon_target=Vector((0.0, 0.0, 0.35)),
        cam_lens=48.0,
    )

    # 2. Resting conveyor/pickup item mesh laid flat & grounded at Z=0
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mat = _build_weapon_preview_material("M_FF_ThunderMaul", bc_p, nx_p, orm_p, ao_strength=0.60)
    item = _prepare_mace_mesh(fbx_src, export_col, scale_factor=1.18)
    rot_item = Euler((math.radians(90.0), 0.0, math.radians(22.0)), "XYZ").to_matrix().to_4x4()
    item.data.transform(rot_item)
    mn, mx = _center_xy_and_ground_z0(item)
    center = 0.5 * (mn + mx)

    _finalize_custom_uv_weapon(
        mesh_name="SM_FF_ThunderMaul_Item",
        hero=item,
        mat=mat,
        export_col=export_col,
        cam_loc=center + Vector((0.82, -0.92, 0.62)),
        target=center,
        lights=MACE_LIGHTS,
        blend_out=T3_BLEND_ITEM_DIR / "SM_FF_ThunderMaul_Item.blend",
        fbx_out=T3_ITEM_EXPORT_DIR / "SM_FF_ThunderMaul_Item.fbx",
        qa_out=T3_QA_DIR / "QA_SM_FF_ThunderMaul_Item.png",
        cam_lens=50.0,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build melee weapons from Unity Asset Store packs.")
    parser.add_argument("--only", choices=("all", "dagger", "mace"), default="all")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])

    with tempfile.TemporaryDirectory(prefix="ff_unity_weapons_") as tmp_str:
        tmp_dir = Path(tmp_str)
        if args.only in ("all", "dagger"):
            am_files = _extract_from_unitypackage(
                ASSET_MAIDEN_PKG,
                {
                    "Assets/Medieval weapons kit/Meshes/Dagger02.FBX",
                    "Assets/Medieval weapons kit/Textures/Swords2_AlbedoTransparency.tif",
                    "Assets/Medieval weapons kit/Textures/Swords2_MetallicSmoothness.tif",
                    "Assets/Medieval weapons kit/Textures/Swords2_Normal.tif",
                },
                tmp_dir / "am",
            )
            dagger_tex = pack_dagger_textures(am_files)
            build_dagger_assets(am_files["Assets/Medieval weapons kit/Meshes/Dagger02.FBX"], dagger_tex)

        if args.only in ("all", "mace"):
            tf_files = _extract_from_unitypackage(
                TRIFORGE_PKG,
                {
                    "Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/mace_1h.fbx",
                    "Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_albedo.png",
                    "Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_MaskMap.png",
                    "Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/TX_mace_1h_normal.png",
                },
                tmp_dir / "tf",
            )
            mace_tex = pack_mace_textures(tf_files)
            build_mace_assets(tf_files["Assets/TriForge Assets/Medieval Weapons/Weapons/Mace_2/mace_1h.fbx"], mace_tex)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
