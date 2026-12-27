#!/usr/bin/env python3
"""
Phase 1: Pixel-Exact 2048x2048 PBR texture reskin for Satisfactory Pioneer 1P/3P
Body, Legs, Boots, Default Backpack, and Arcane Warding Vestments (Hazmat Suit).

Bakes real 3D Cycles Box-Projected PBR layers + raytraced AO + float32 Object-Space
Position map per slot, then composites at full 2048x2048 pixel resolution using
exact vanilla IDMask channels + smooth spatial masks (ZERO polygon sawtooth edges,
ZERO FICSIT branding).

Outputs (assets/textures/ue_ready/pioneer/):
  1. T_FF_PioneerTorso_{BC,N,MREA,IDMask}.png        (MI_Pioneer_Torso_02 + _1P)
  2. T_FF_PioneerLegs_{BC,N,MREA,IDMask}.png         (MI_Pioneer_Legs_02 + _1P)
  3. T_FF_PioneerBoots_{BC,N,MREA,IDMask}.png        (MI_Pioneer_Boots + _1P)
  4. T_FF_PioneerBackpack_{BC,N,MREA,IDMask}.png     (MI_Pioneer_Backpack)
  5. T_FF_PioneerHazmatTorso_{BC,N,MREA,IDMask}.png  (MI_Pioneer_Torso_Hazmat + _1P)
  6. T_FF_PioneerHazmatLegs_{BC,N,MREA,IDMask}.png   (MI_Pioneer_Legs_Hazmat + _1P)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_pioneer_body_reskin.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402

REF_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Character"
    / "Player"
    / "Mesh"
    / "SK_Pioneer_01.glb"
)
IDMASK_DIR = REPO_ROOT / "assets" / "reference_models" / "pioneer_idmasks"
GLOVE_TEX_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "equipment" / "artificer_gloves"
TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "pioneer"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "pioneer" / "SK_FF_PioneerBody_Reskin.blend"
QA_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "qa"

BAKE_RES = 2048
BAKE_MARGIN = 14

# Position encoding bounds (covers SK_Pioneer_01 [-0.8..0.8, -0.3..0.3, -0.05..1.75])
POS_MIN = np.array([-1.0, -0.5, -0.1], dtype=np.float32)
POS_MAX = np.array([1.0, 0.5, 1.9], dtype=np.float32)

TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

PBR_SOURCES = {
    "leather": REPO_ROOT / "assets/textures/ue_ready/brown_leather/T_brown_leather_BaseColor.png",
    "cloth": REPO_ROOT / "assets/textures/custom/sail_canvas/T_FF_SailCanvas_BaseColor.png",
    "brass": REPO_ROOT / "assets/textures/custom/brass/T_FF_Brass_BaseColor.png",
    "iron": REPO_ROOT / "assets/textures/custom/wrought_iron/T_FF_WroughtIron_BaseColor.png",
    "sungold": REPO_ROOT / "assets/textures/custom/sungold/T_FF_SunGold_BaseColor.png",
    "wood": REPO_ROOT / "assets/textures/custom/mahogany/T_FF_Mahogany_BaseColor.png",
}


def _srgb_to_lin(r: float, g: float, b: float) -> tuple[float, float, float, float]:
    def _c(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (_c(r), _c(g), _c(b), 1.0)


def _add_box_tex(nt: bpy.types.NodeTree, img_path: Path, scale: float, x: float, y: float) -> bpy.types.Node:
    tc = nt.nodes.get("FF_TC") or nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "FF_TC"
    tc.location = (-1300, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (x - 250, y)
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.location = (x, y)
    tx.image = img
    tx.projection = "BOX"
    tx.projection_blend = 0.28
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    return tx


def _make_zone_mat(
    name: str,
    src_key: str,
    scale: float,
    tint: tuple[float, float, float, float],
    metallic: float,
    rough_range: tuple[float, float],
    bump_strength: float = 0.16,
    bump_scale: float = 95.0,
    quilt_scale: float = 0.0,
    emissive: float = 0.0,
    id_r: float = 0.0,
) -> tuple[bpy.types.Material, dict[str, float]]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tx = _add_box_tex(nt, PBR_SOURCES[src_key], scale, -760, 200)

    # Blender 5.x ShaderNodeMix RGBA sockets: inputs[6]=A, inputs[7]=B, outputs[2]=Result
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = tint
    mix.location = (-280, 220)
    nt.links.new(tx.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    rgb2bw.location = (-500, -140)
    nt.links.new(tx.outputs["Color"], rgb2bw.inputs["Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-220, -140)
    mr.inputs["From Min"].default_value = 0.15
    mr.inputs["From Max"].default_value = 0.85
    mr.inputs["To Min"].default_value = rough_range[1]
    mr.inputs["To Max"].default_value = rough_range[0]
    nt.links.new(rgb2bw.outputs["Val"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    tc = nt.nodes["FF_TC"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, -380)
    noise.inputs["Scale"].default_value = bump_scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    height_out = noise.outputs["Fac"]
    if quilt_scale > 0.0:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.location = (-600, -600)
        vor.feature = "DISTANCE_TO_EDGE"
        vor.distance = "MANHATTAN"
        vor.inputs["Scale"].default_value = quilt_scale
        vor.inputs["Randomness"].default_value = 0.04
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

        q_mr = nt.nodes.new("ShaderNodeMapRange")
        q_mr.location = (-380, -600)
        q_mr.inputs["From Min"].default_value = 0.0
        q_mr.inputs["From Max"].default_value = 0.12
        q_mr.inputs["To Min"].default_value = 0.0
        q_mr.inputs["To Max"].default_value = 1.0
        q_mr.clamp = True
        nt.links.new(vor.outputs["Distance"], q_mr.inputs["Value"])

        add_h = nt.nodes.new("ShaderNodeMath")
        add_h.operation = "MULTIPLY_ADD"
        add_h.location = (-180, -480)
        add_h.inputs[1].default_value = 0.35
        nt.links.new(noise.outputs["Fac"], add_h.inputs[0])
        nt.links.new(q_mr.outputs["Result"], add_h.inputs[2])
        height_out = add_h.outputs["Value"]

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -340)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.007
    nt.links.new(height_out, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0  # Keep 0 during DIFFUSE bake; metallic comes from meta!

    bake_img = nt.nodes.new("ShaderNodeTexImage")
    bake_img.name = "FF_BakeTarget"
    bake_img.location = (460, -380)
    nt.nodes.active = bake_img
    return mat, {"metallic": metallic, "emissive": emissive, "id_r": id_r}


def _make_pos_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("FF_ObjPosBaker")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    for ch, axis, mn, mx in [
        ("Red", "X", float(POS_MIN[0]), float(POS_MAX[0])),
        ("Green", "Y", float(POS_MIN[1]), float(POS_MAX[1])),
        ("Blue", "Z", float(POS_MIN[2]), float(POS_MAX[2])),
    ]:
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = mn
        mr.inputs["From Max"].default_value = mx
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 1.0
        mr.clamp = True
        nt.links.new(sep.outputs[axis], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], comb.inputs[ch])
    nt.links.new(comb.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    bake_img = nt.nodes.new("ShaderNodeTexImage")
    bake_img.name = "FF_BakeTarget"
    nt.nodes.active = bake_img
    return mat


def _build_zone_palette() -> tuple[dict[str, bpy.types.Material], dict[str, dict[str, float]]]:
    specs = {
        # --- Default Medieval Apprentice / Guildsman Suit ---
        "gambeson_main": ("cloth", 8.0, _srgb_to_lin(0.24, 0.27, 0.33), 0.0, (0.72, 0.88), 0.22, 115.0, 26.0, 0.0, 0.0),
        "tunic_heraldic": ("cloth", 8.0, _srgb_to_lin(0.46, 0.14, 0.12), 0.0, (0.64, 0.82), 0.18, 120.0, 24.0, 0.0, 0.45),
        "linen_sleeve": ("cloth", 9.0, _srgb_to_lin(0.62, 0.54, 0.43), 0.0, (0.76, 0.92), 0.14, 135.0, 0.0, 0.0, 0.0),
        "wool_trousers": ("cloth", 8.0, _srgb_to_lin(0.25, 0.21, 0.18), 0.0, (0.78, 0.92), 0.16, 125.0, 0.0, 0.0, 0.0),
        "leather_chestnut": ("leather", 6.0, _srgb_to_lin(0.52, 0.28, 0.14), 0.0, (0.44, 0.64), 0.20, 95.0, 0.0, 0.0, 0.0),
        "leather_espresso": ("leather", 6.5, _srgb_to_lin(0.24, 0.15, 0.09), 0.0, (0.38, 0.58), 0.20, 105.0, 0.0, 0.0, 0.0),
        "brass_trim": ("brass", 7.0, _srgb_to_lin(0.90, 0.68, 0.26), 0.92, (0.20, 0.36), 0.10, 140.0, 0.0, 0.0, 0.0),
        "iron_plate": ("iron", 6.5, _srgb_to_lin(0.32, 0.35, 0.40), 0.88, (0.26, 0.44), 0.14, 130.0, 0.0, 0.0, 0.0),
        "oak_frame": ("wood", 4.5, _srgb_to_lin(0.38, 0.22, 0.12), 0.0, (0.54, 0.74), 0.20, 85.0, 0.0, 0.0, 0.0),
        "bedroll_canvas": ("cloth", 8.5, _srgb_to_lin(0.72, 0.63, 0.48), 0.0, (0.78, 0.93), 0.20, 120.0, 0.0, 0.0, 0.0),
        "pack_lantern": ("sungold", 6.0, _srgb_to_lin(1.0, 0.82, 0.32), 0.25, (0.16, 0.28), 0.04, 120.0, 0.0, 1.0, 0.0),
        # --- Arcane Warding Vestments (Hazmat Suit) ---
        "haz_indigo": ("cloth", 8.5, _srgb_to_lin(0.14, 0.21, 0.46), 0.0, (0.60, 0.78), 0.16, 125.0, 0.0, 0.0, 0.0),
        "haz_indigo_quilt": ("cloth", 8.5, _srgb_to_lin(0.14, 0.21, 0.46), 0.0, (0.58, 0.76), 0.20, 120.0, 26.0, 0.0, 0.0),
        "haz_parchment": ("cloth", 8.5, _srgb_to_lin(0.76, 0.68, 0.54), 0.0, (0.50, 0.68), 0.14, 130.0, 0.0, 0.0, 0.0),
        "haz_sungold": ("sungold", 6.5, _srgb_to_lin(0.96, 0.74, 0.24), 0.92, (0.18, 0.34), 0.10, 140.0, 0.0, 0.0, 0.0),
        "haz_rune": ("sungold", 8.0, _srgb_to_lin(0.36, 0.92, 1.0), 0.20, (0.14, 0.26), 0.04, 140.0, 0.0, 1.0, 0.0),
    }
    mats: dict[str, bpy.types.Material] = {}
    metas: dict[str, dict[str, float]] = {}
    for key, (src, sc, tint, met, rrng, bs, bsc, qs, em, idr) in specs.items():
        m, meta = _make_zone_mat(f"FF_Z_{key}", src, sc, tint, met, rrng, bs, bsc, qs, em, idr)
        mats[key] = m
        metas[key] = meta
    return mats, metas


def _extract_slot_meshes(src_obj: bpy.types.Object, slot_index: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    target_mesh = src_obj.data.copy()
    target_mesh.name = f"BakeTarget_Slot{slot_index}"
    target_obj = bpy.data.objects.new(target_mesh.name, target_mesh)
    bpy.context.collection.objects.link(target_obj)

    occ_mesh = src_obj.data.copy()
    occ_mesh.name = f"AO_Occluder_Slot{slot_index}"
    occ_obj = bpy.data.objects.new(occ_mesh.name, occ_mesh)
    bpy.context.collection.objects.link(occ_obj)

    bm = bmesh.new()
    bm.from_mesh(target_mesh)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != slot_index], context="FACES")
    bm.faces.ensure_lookup_table()

    seen_uv_cells: set[tuple[int, int]] = set()
    faces_sorted = sorted(bm.faces, key=lambda f: (0 if f.calc_center_median().x <= 0.005 else 1, f.index))
    dup_faces = []
    for f in faces_sorted:
        uvs = [l[uv_layer].uv for l in f.loops]
        cu = sum(u.x for u in uvs) / len(uvs)
        cv = sum(u.y for u in uvs) / len(uvs)
        cell = (int(cu * 96), int(cv * 96))
        if f.calc_center_median().x > 0.02 and cell in seen_uv_cells:
            dup_faces.append(f)
        else:
            seen_uv_cells.add(cell)
    if dup_faces:
        bmesh.ops.delete(bm, geom=dup_faces, context="FACES")
    for f in bm.faces:
        f.material_index = 0
    bm.to_mesh(target_mesh)
    bm.free()

    bm_o = bmesh.new()
    bm_o.from_mesh(occ_mesh)
    bm_o.faces.ensure_lookup_table()
    bmesh.ops.delete(bm_o, geom=[f for f in bm_o.faces if f.material_index == slot_index], context="FACES")
    bm_o.to_mesh(occ_mesh)
    bm_o.free()
    print(f"  [Slot {slot_index}] BakeTarget faces={len(target_mesh.polygons)} (dropped {len(dup_faces)} UV twins)")
    return target_obj, occ_obj


def _make_img(name: str, cs: str, float_buf: bool = False) -> bpy.types.Image:
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, width=BAKE_RES, height=BAKE_RES, alpha=True, float_buffer=float_buf)
    im.colorspace_settings.name = cs
    return im


def _img_f32(im: bpy.types.Image) -> np.ndarray:
    buf = np.empty(BAKE_RES * BAKE_RES * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    return np.flipud(buf.reshape((BAKE_RES, BAKE_RES, 4)))


def _set_single_mat(obj: bpy.types.Object, mat: bpy.types.Material, img: bpy.types.Image) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    n = mat.node_tree.nodes["FF_BakeTarget"]
    n.image = img
    mat.node_tree.nodes.active = n


def _bake_slot_base(
    target_obj: bpy.types.Object,
    occ_obj: bpy.types.Object,
    pos_mat: bpy.types.Material,
    needed_zones: list[str],
    zone_mats: dict[str, bpy.types.Material],
) -> dict:
    """Bake AO, float32 ObjectPos, and per-zone (BC, NormalDX, Roughness) layers cleanly."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.render.bake.margin = BAKE_MARGIN
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj

    # 1. Float32 3D Object Position map (pixel-exact spatial coordinates!)
    occ_obj.hide_render = True
    img_pos = _make_img("FF_Pos", "Non-Color", float_buf=True)
    _set_single_mat(target_obj, pos_mat, img_pos)
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    pos_raw = _img_f32(img_pos)
    alpha = pos_raw[..., 3]
    pos_xyz = POS_MIN + pos_raw[..., :3] * (POS_MAX - POS_MIN)
    bpy.data.images.remove(img_pos)

    # 2. Raytraced Ambient Occlusion (with full body occluder!)
    occ_obj.hide_render = False
    img_ao = _make_img("FF_AO", "Non-Color", float_buf=False)
    _set_single_mat(target_obj, zone_mats[needed_zones[0]], img_ao)
    scene.cycles.samples = 32
    bpy.ops.object.bake(type="AO")
    ao_raw = _img_f32(img_ao)
    ao_a = np.clip(95.0 + (255.0 - 95.0) * ao_raw[..., 0] + 0.5, 95.0, 255.0).astype(np.uint8)
    ao_a[alpha < 0.5] = 255
    bpy.data.images.remove(img_ao)

    # 3. Per-zone clean 3D Box-Projected BC, DirectX Normal, and Roughness layers
    occ_obj.hide_render = True
    layers: dict[str, dict[str, np.ndarray]] = {}
    for z in needed_zones:
        mat = zone_mats[z]
        img_bc = _make_img(f"FF_L_{z}_BC", "sRGB", float_buf=False)
        _set_single_mat(target_obj, mat, img_bc)
        scene.cycles.samples = 8
        scene.render.bake.use_pass_direct = False
        scene.render.bake.use_pass_indirect = False
        scene.render.bake.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        bc = _img_f32(img_bc)[..., :3].copy()
        bpy.data.images.remove(img_bc)

        img_n = _make_img(f"FF_L_{z}_N", "Non-Color", float_buf=False)
        _set_single_mat(target_obj, mat, img_n)
        scene.cycles.samples = 6
        scene.render.bake.normal_space = "TANGENT"
        scene.render.bake.normal_r = "POS_X"
        scene.render.bake.normal_g = "NEG_Y"
        scene.render.bake.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        nrm = _img_f32(img_n)[..., :3].copy()
        bpy.data.images.remove(img_n)

        img_r = _make_img(f"FF_L_{z}_R", "Non-Color", float_buf=False)
        _set_single_mat(target_obj, mat, img_r)
        scene.cycles.samples = 6
        bpy.ops.object.bake(type="ROUGHNESS")
        rgh = _img_f32(img_r)[..., 0].copy()
        bpy.data.images.remove(img_r)

        layers[z] = {"bc": bc, "n": nrm, "r": rgh}
        print(f"    baked layer '{z}'")

    return {"pos": pos_xyz, "alpha": alpha, "ao_a": ao_a, "layers": layers}


def _load_idmask_2k(filename: str, erase_pack_ficsit: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    im = Image.open(IDMASK_DIR / filename).convert("RGB").resize((BAKE_RES, BAKE_RES), Image.Resampling.BILINEAR)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    if erase_pack_ficsit:
        # Erase the small black "FICSIT" cutout inside Pack_IDMask.R near top-center
        y0, y1 = int(0.045 * BAKE_RES), int(0.115 * BAKE_RES)
        x0, x1 = int(0.50 * BAKE_RES), int(0.69 * BAKE_RES)
        arr[y0:y1, x0:x1, 0] = 1.0
    return arr[..., 0], arr[..., 1], arr[..., 2]


def _smoothstep(x: np.ndarray, edge0: float, edge1: float) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _band(x: np.ndarray, lo: float, hi: float, feather: float = 0.004) -> np.ndarray:
    return _smoothstep(x, lo - feather, lo + feather) * (1.0 - _smoothstep(x, hi - feather, hi + feather))


def _composite_and_save(
    prefix: str,
    slot_data: dict,
    weights: dict[str, np.ndarray],
    zone_metas: dict[str, dict[str, float]],
    bg_rgb: tuple[int, int, int],
    save_id_mask: bool = False,
) -> dict[str, Path]:
    """Blend baked PBR layers using normalized pixel-exact weights and save BC/N/MREA/IDMask."""
    alpha = slot_data["alpha"]
    layers = slot_data["layers"]

    # Normalize weights across all zones so every pixel sums to 1.0
    wsum = np.zeros((BAKE_RES, BAKE_RES), dtype=np.float32)
    for w in weights.values():
        wsum += w
    wsum = np.maximum(wsum, 1e-6)

    bc = np.zeros((BAKE_RES, BAKE_RES, 3), dtype=np.float32)
    nrm = np.zeros((BAKE_RES, BAKE_RES, 3), dtype=np.float32)
    rgh = np.zeros((BAKE_RES, BAKE_RES), dtype=np.float32)
    met = np.zeros((BAKE_RES, BAKE_RES), dtype=np.float32)
    em = np.zeros((BAKE_RES, BAKE_RES), dtype=np.float32)
    idr = np.zeros((BAKE_RES, BAKE_RES), dtype=np.float32)

    for z, w_raw in weights.items():
        w = w_raw / wsum
        w3 = w[..., None]
        bc += layers[z]["bc"] * w3
        nrm += layers[z]["n"] * w3
        rgh += layers[z]["r"] * w
        met += zone_metas[z]["metallic"] * w
        em += zone_metas[z]["emissive"] * w
        idr += zone_metas[z]["id_r"] * w

    bg_mask = alpha < 0.5

    bc_u8 = np.clip(bc * 255.0 + 0.5, 0, 255).astype(np.uint8)
    bc_u8[bg_mask] = bg_rgb
    bc_path = TEX_OUT_DIR / f"{prefix}_BC.png"
    Image.fromarray(bc_u8, "RGB").save(bc_path, optimize=True)

    n_u8 = np.clip(nrm * 255.0 + 0.5, 0, 255).astype(np.uint8)
    n_u8[bg_mask] = (128, 128, 255)
    n_path = TEX_OUT_DIR / f"{prefix}_N.png"
    Image.fromarray(n_u8, "RGB").save(n_path, optimize=True)

    met_u8 = np.clip(met * 255.0 + 0.5, 0, 255).astype(np.uint8)
    met_u8[bg_mask] = 0
    rgh_u8 = np.clip(rgh * 255.0 + 0.5, 42, 238).astype(np.uint8)
    rgh_u8[bg_mask] = 176
    em_u8 = np.clip(em * 255.0 + 0.5, 0, 255).astype(np.uint8)
    em_u8[bg_mask] = 0
    ao_u8 = slot_data["ao_a"]

    mrea_path = TEX_OUT_DIR / f"{prefix}_MREA.png"
    Image.fromarray(np.dstack([met_u8, rgh_u8, em_u8, ao_u8]), "RGBA").save(mrea_path, optimize=True)

    id_path = TEX_OUT_DIR / f"{prefix}_IDMask.png"
    if save_id_mask:
        idr_u8 = np.clip(idr * 255.0 + 0.5, 0, 255).astype(np.uint8)
        idr_u8[bg_mask] = 0
        z0 = np.zeros_like(idr_u8)
        a255 = np.full_like(idr_u8, 255)
        Image.fromarray(np.dstack([idr_u8, z0, z0, a255]), "RGBA").save(id_path, optimize=True)
    else:
        Image.new("RGBA", (64, 64), (0, 0, 0, 255)).save(id_path, optimize=True)

    print(f"  [OK] Composited {prefix}_{{BC,N,MREA,IDMask}}.png")
    return {"bc": bc_path, "n": n_path, "mrea": mrea_path, "id": id_path}


def _wire_preview_slot(
    mat: bpy.types.Material,
    bc_path: Path,
    n_path: Path,
    mrea_path: Path,
    em_color: tuple[float, float, float, float] = (0.35, 0.90, 1.0, 1.0),
    em_strength: float = 2.0,
) -> None:
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _tex(p: Path, cs: str) -> bpy.types.Node:
        im = bpy.data.images.load(str(p), check_existing=True)
        im.colorspace_settings.name = cs
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        return t

    t_bc = _tex(bc_path, "sRGB")
    t_mrea = _tex(mrea_path, "Non-Color")
    t_n = _tex(n_path, "Non-Color")

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_mrea.outputs["Color"], sep.inputs["Color"])

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.65
    nt.links.new(t_bc.outputs["Color"], ao_mix.inputs[6])
    nt.links.new(t_mrea.outputs["Alpha"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Emission Color"].default_value = em_color
    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = em_strength
    nt.links.new(sep.outputs["Blue"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])


def _render_qa_strip(out_path: Path, title_tag: str) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.get("QA_World") or bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.050, 0.060, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    for name, loc, energy, size in [
        ("QA_Key", Vector((1.8, -2.6, 2.5)), 420.0, 1.4),
        ("QA_Fill", Vector((-2.2, -1.8, 1.6)), 180.0, 2.0),
        ("QA_Rim", Vector((0.3, 2.5, 2.4)), 280.0, 1.4),
    ]:
        l_obj = bpy.data.objects.get(name)
        if not l_obj:
            ld = bpy.data.lights.new(name, type="AREA")
            l_obj = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(l_obj)
        l_obj.data.energy = energy
        l_obj.data.size = size
        l_obj.location = loc
        l_obj.rotation_euler = (Vector((0.0, 0.0, 0.95)) - loc).to_track_quat("-Z", "Y").to_euler()

    cam_obj = bpy.data.objects.get("QA_Cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("QA_Cam")
        cam_obj = bpy.data.objects.new("QA_Cam", cd)
        bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.data.lens = 50.0

    views = [
        ("front", Vector((0.45, -2.55, 1.05)), Vector((0.0, 0.0, 0.92))),
        ("rear", Vector((-0.45, 2.55, 1.08)), Vector((0.0, 0.0, 0.96))),
        ("closeup", Vector((0.28, -1.25, 1.32)), Vector((0.0, 0.0, 1.24))),
    ]
    panels = []
    for tag, loc, target in views:
        cam_obj.location = loc
        cam_obj.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        tmp = Path(f"/tmp/qa_pioneer_{title_tag}_{tag}.png")
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        panels.append(Image.open(tmp).convert("RGB"))

    strip = Image.new("RGB", (640 * 3, 640))
    for i, im in enumerate(panels):
        strip.paste(im, (i * 640, 0))
    strip.save(out_path, optimize=True)
    print(f"[OK] Rendered QA strip -> {out_path}")


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))

    src_obj = bpy.data.objects["SK_Pioneer_01"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o != src_obj:
            bpy.data.objects.remove(o, do_unlink=True)
    src_obj.hide_render = True
    src_obj.hide_viewport = True

    zone_mats, zone_metas = _build_zone_palette()
    pos_mat = _make_pos_mat()
    baked = {}

    # ------------------------------------------------------------------
    # SLOT 0: BOOTS (Default Medieval)
    # ------------------------------------------------------------------
    print("\n=== Slot 0: Boots ===")
    t_obj, o_obj = _extract_slot_meshes(src_obj, 0)
    sd = _bake_slot_base(t_obj, o_obj, pos_mat, ["leather_espresso", "leather_chestnut", "brass_trim", "iron_plate"], zone_mats)
    r, g, b = _load_idmask_2k("Boots_IDMask.png")
    ax, y, z = np.abs(sd["pos"][..., 0]), sd["pos"][..., 1], sd["pos"][..., 2]
    m_brass = r * _smoothstep(z, 0.105, 0.120)
    m_iron = np.clip(
        r * (1.0 - _smoothstep(z, 0.105, 0.120))
        + (1.0 - r) * (1.0 - _smoothstep(z, 0.068, 0.080)) * (1.0 - _smoothstep(y, -0.132, -0.118)),
        0.0, 1.0,
    )
    rem = np.clip(1.0 - m_brass - m_iron, 0.0, 1.0)
    m_chest = rem * _smoothstep(z, 0.185, 0.205)
    m_espr = rem * (1.0 - _smoothstep(z, 0.185, 0.205))
    baked["boots"] = _composite_and_save(
        "T_FF_PioneerBoots", sd,
        {"leather_espresso": m_espr, "leather_chestnut": m_chest, "brass_trim": m_brass, "iron_plate": m_iron},
        zone_metas, bg_rgb=(44, 28, 20),
    )
    bpy.data.objects.remove(t_obj, do_unlink=True)
    bpy.data.objects.remove(o_obj, do_unlink=True)

    # ------------------------------------------------------------------
    # SLOT 2: BACKPACK (Default Medieval — FICSIT logo erased!)
    # ------------------------------------------------------------------
    print("\n=== Slot 2: Backpack ===")
    t_obj, o_obj = _extract_slot_meshes(src_obj, 2)
    sd = _bake_slot_base(
        t_obj, o_obj, pos_mat,
        ["leather_chestnut", "leather_espresso", "oak_frame", "brass_trim", "iron_plate", "bedroll_canvas", "pack_lantern"],
        zone_mats,
    )
    r, g, b = _load_idmask_2k("Pack_IDMask.png", erase_pack_ficsit=True)
    ax, y, z = np.abs(sd["pos"][..., 0]), sd["pos"][..., 1], sd["pos"][..., 2]
    m_top = _smoothstep(z, 1.460, 1.472)
    m_cinch = m_top * _band(ax, 0.064, 0.088, 0.003)
    m_bed = m_top * (1.0 - _band(ax, 0.064, 0.088, 0.003))
    m_lant = (1.0 - m_top) * _smoothstep(y, 0.156, 0.164) * (1.0 - _smoothstep(ax, 0.026, 0.032)) * _band(z, 1.325, 1.375, 0.004)
    body = np.clip(1.0 - m_top - m_lant, 0.0, 1.0)
    m_chest = body * r
    frame = body * (1.0 - r)
    m_oak = frame * _smoothstep(ax, 0.095, 0.105)
    m_brass = frame * (1.0 - _smoothstep(ax, 0.095, 0.105)) * _smoothstep(ax, 0.056, 0.066) * _band(z, 1.24, 1.44, 0.005)
    m_iron = np.clip(frame - m_oak - m_brass, 0.0, 1.0)
    baked["pack"] = _composite_and_save(
        "T_FF_PioneerBackpack", sd,
        {
            "bedroll_canvas": m_bed, "leather_espresso": m_cinch, "pack_lantern": m_lant,
            "leather_chestnut": m_chest, "oak_frame": m_oak, "brass_trim": m_brass, "iron_plate": m_iron,
        },
        zone_metas, bg_rgb=(68, 42, 26),
    )
    bpy.data.objects.remove(t_obj, do_unlink=True)
    bpy.data.objects.remove(o_obj, do_unlink=True)

    # ------------------------------------------------------------------
    # SLOT 3: TORSO (Both Default Medieval AND Arcane Warding Hazmat!)
    # ------------------------------------------------------------------
    print("\n=== Slot 3: Torso (Default + Hazmat) ===")
    t_obj, o_obj = _extract_slot_meshes(src_obj, 3)
    sd = _bake_slot_base(
        t_obj, o_obj, pos_mat,
        [
            "gambeson_main", "tunic_heraldic", "linen_sleeve", "leather_chestnut", "leather_espresso", "brass_trim",
            "haz_indigo_quilt", "haz_parchment", "haz_sungold", "haz_rune",
        ],
        zone_mats,
    )
    r, g, b = _load_idmask_2k("Torso_IDMask.png")
    blk = np.clip(1.0 - r - g - b, 0.0, 1.0)
    ax, y, z = np.abs(sd["pos"][..., 0]), sd["pos"][..., 1], sd["pos"][..., 2]

    # Exact clean masks for sleeves, forearm bracer cuffs & front brass clasps
    m_sleeve = blk * _smoothstep(ax, 0.195, 0.212)
    m_torso_flank = blk * (1.0 - _smoothstep(ax, 0.195, 0.212))
    m_collar_rim = _smoothstep(z, 1.568, 1.580)
    m_front = 1.0 - _smoothstep(y, -0.118, -0.104)
    m_buckles = g * m_front * np.clip(
        (1.0 - _smoothstep(ax, 0.040, 0.050)) * (_band(z, 1.01, 1.075, 0.004) + _band(z, 1.38, 1.43, 0.004))
        + _band(ax, 0.082, 0.125, 0.004) * _band(z, 1.255, 1.310, 0.004),
        0.0, 1.0,
    )

    # Default Medieval Torso
    w_cuff_brass = m_sleeve * _band(ax, 0.460, 0.478, 0.003)
    w_cuff_leather = m_sleeve * _smoothstep(ax, 0.440, 0.450) * (1.0 - _band(ax, 0.460, 0.478, 0.003))
    w_linen = np.clip(m_sleeve - w_cuff_brass - w_cuff_leather, 0.0, 1.0)
    w_heraldic = r * (1.0 - m_collar_rim)
    w_espr = g * (1.0 - m_buckles) + r * m_collar_rim + w_cuff_leather
    w_brass = m_buckles + w_cuff_brass
    w_gamb = b
    w_chest = m_torso_flank
    baked["torso"] = _composite_and_save(
        "T_FF_PioneerTorso", sd,
        {
            "gambeson_main": w_gamb, "tunic_heraldic": w_heraldic, "linen_sleeve": w_linen,
            "leather_chestnut": w_chest, "leather_espresso": w_espr, "brass_trim": w_brass,
        },
        zone_metas, bg_rgb=(46, 50, 58), save_id_mask=True,
    )

    # Arcane Warding Vestments (Hazmat) Torso
    h_sleeve_rune = m_sleeve * _band(ax, 0.458, 0.474, 0.0025)
    h_sleeve_gold = m_sleeve * _smoothstep(ax, 0.474, 0.482)
    h_sleeve_parch = np.clip(m_sleeve - h_sleeve_rune - h_sleeve_gold, 0.0, 1.0)
    h_sternum_rune = g * m_front * (1.0 - _smoothstep(ax, 0.032, 0.040)) * _band(z, 1.388, 1.424, 0.003)
    h_gold = np.clip(r + m_buckles * (1.0 - h_sternum_rune) + h_sleeve_gold, 0.0, 1.0)
    h_parch = np.clip(g * (1.0 - m_buckles) * (1.0 - h_sternum_rune) + h_sleeve_parch, 0.0, 1.0)
    h_indigo = np.clip(b + m_torso_flank, 0.0, 1.0)
    h_rune = np.clip(h_sleeve_rune + h_sternum_rune, 0.0, 1.0)
    baked["haz_torso"] = _composite_and_save(
        "T_FF_PioneerHazmatTorso", sd,
        {"haz_indigo_quilt": h_indigo, "haz_parchment": h_parch, "haz_sungold": h_gold, "haz_rune": h_rune},
        zone_metas, bg_rgb=(28, 38, 82),
    )
    bpy.data.objects.remove(t_obj, do_unlink=True)
    bpy.data.objects.remove(o_obj, do_unlink=True)

    # ------------------------------------------------------------------
    # SLOT 4: LEGS (Both Default Medieval AND Arcane Warding Hazmat!)
    # ------------------------------------------------------------------
    print("\n=== Slot 4: Legs (Default + Hazmat) ===")
    t_obj, o_obj = _extract_slot_meshes(src_obj, 4)
    sd = _bake_slot_base(
        t_obj, o_obj, pos_mat,
        ["wool_trousers", "leather_chestnut", "leather_espresso", "iron_plate", "haz_indigo", "haz_parchment", "haz_sungold", "haz_rune"],
        zone_mats,
    )
    r, g, b = _load_idmask_2k("Legs_IDMask.png")
    blk = np.clip(1.0 - r - g - b, 0.0, 1.0)
    ax, y, z = np.abs(sd["pos"][..., 0]), sd["pos"][..., 1], sd["pos"][..., 2]

    # Default Medieval Legs (100% pixel-exact IDMask seams!)
    m_knee_strap = blk * _band(z, 0.41, 0.56, 0.008)
    m_other_strap = blk * (1.0 - _band(z, 0.41, 0.56, 0.008))
    baked["legs"] = _composite_and_save(
        "T_FF_PioneerLegs", sd,
        {"wool_trousers": b + g, "iron_plate": r, "leather_espresso": m_knee_strap, "leather_chestnut": m_other_strap},
        zone_metas, bg_rgb=(48, 42, 38),
    )

    # Arcane Warding Vestments (Hazmat) Legs
    h_knee_rune = blk * _band(z, 0.478, 0.494, 0.0025) * (1.0 - _smoothstep(y, -0.075, -0.060))
    baked["haz_legs"] = _composite_and_save(
        "T_FF_PioneerHazmatLegs", sd,
        {"haz_indigo": b + g, "haz_sungold": r, "haz_parchment": np.clip(blk - h_knee_rune, 0.0, 1.0), "haz_rune": h_knee_rune},
        zone_metas, bg_rgb=(28, 38, 82),
    )
    bpy.data.objects.remove(t_obj, do_unlink=True)
    bpy.data.objects.remove(o_obj, do_unlink=True)

    # ------------------------------------------------------------------
    # Preview .blend & 3-angle QA strips
    # ------------------------------------------------------------------
    src_obj.hide_render = False
    src_obj.hide_viewport = False
    mats = src_obj.data.materials

    _wire_preview_slot(mats[0], baked["boots"]["bc"], baked["boots"]["n"], baked["boots"]["mrea"])
    _wire_preview_slot(
        mats[1],
        GLOVE_TEX_DIR / "T_FF_ArtificerGlove_BC.png",
        GLOVE_TEX_DIR / "T_FF_ArtificerGlove_N.png",
        GLOVE_TEX_DIR / "T_FF_ArtificerGlove_MREA.png",
        em_color=(0.15, 0.85, 1.15, 1.0), em_strength=1.6,
    )
    _wire_preview_slot(
        mats[2], baked["pack"]["bc"], baked["pack"]["n"], baked["pack"]["mrea"],
        em_color=(1.0, 0.72, 0.25, 1.0), em_strength=3.0,
    )
    _wire_preview_slot(mats[3], baked["torso"]["bc"], baked["torso"]["n"], baked["torso"]["mrea"])
    _wire_preview_slot(mats[4], baked["legs"]["bc"], baked["legs"]["n"], baked["legs"]["mrea"])
    _render_qa_strip(QA_DIR / "QA_PioneerBody_Default.png", "default")

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print(f"[OK] Saved preview blend -> {BLEND_OUT}")

    _wire_preview_slot(
        mats[3], baked["haz_torso"]["bc"], baked["haz_torso"]["n"], baked["haz_torso"]["mrea"],
        em_color=(0.35, 0.92, 1.0, 1.0), em_strength=3.2,
    )
    _wire_preview_slot(
        mats[4], baked["haz_legs"]["bc"], baked["haz_legs"]["n"], baked["haz_legs"]["mrea"],
        em_color=(0.35, 0.92, 1.0, 1.0), em_strength=3.2,
    )
    _render_qa_strip(QA_DIR / "QA_PioneerBody_Hazmat.png", "hazmat")
    print("[DONE] Phase 1 pixel-exact Pioneer body & Hazmat reskin complete!")


if __name__ == "__main__":
    main()
