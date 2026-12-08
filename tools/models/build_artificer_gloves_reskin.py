#!/usr/bin/env python3
"""
Baked 2048x2048 PBR texture reskin for Satisfactory Pioneer 1P/3P Hands & Gloves
(`SK_Pioneer_1P_01` / `MI_Pioneer_Gloves_1P` / `MI_Pioneer_Gloves` via `MM_Cloth_Master`).

Preserves the vanilla skeletal mesh, rigging, animations, Panini projection mask,
and clothing/boots/torso slots 100% intact while overriding ONLY `PioneerGlove_01` via:
  - T_FF_ArtificerGlove_BC.png     (sRGB RGB: oiled saddle leather, stitched chestnut vambrace, brass knuckle shield, dark iron splints)
  - T_FF_ArtificerGlove_N.png      (DirectX Tangent-Space Normal, G = -Y)
  - T_FF_ArtificerGlove_MREA.png   (4-ch RGBA Linear: R=Metallic, G=Roughness, B=EmissiveMask, A=AO)
  - T_FF_ArtificerGlove_IDMask.png (4-ch RGBA Linear: solid 0 so suit tint swatches never overwrite leather/brass colors)

Dedupes mirrored Left/Right overlapping UVs (keeps 34 Left islands + unique Right [03],[18] on BakeTarget;
moves duplicate Right twins + Torso/Boots/Legs to AO_ExtraOccluder for clean zero-Z-fighting Cycles baking).

Also saves a preview `.blend` and renders a 3-angle QA strip (`QA_ArtificerGloves_Reskin.png`).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_artificer_gloves_reskin.py
"""

from __future__ import annotations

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
    / "SK_Pioneer_1P_01.glb"
)
TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "equipment" / "artificer_gloves"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier07" / "equipment" / "SK_FF_ArtificerGloves_Reskin.blend"
QA_OUT = REPO_ROOT / "assets" / "exports" / "tier07" / "qa" / "QA_ArtificerGloves_Reskin.png"

BAKE_RES = 2048
BAKE_MARGIN = 12

TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
QA_OUT.parent.mkdir(parents=True, exist_ok=True)

PBR_SOURCES = {
    "leather": REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_leather" / "T_brown_leather_BaseColor.png",
    "brass": REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_BaseColor.png",
    "iron": REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png",
    "sungold": REPO_ROOT / "assets" / "textures" / "custom" / "sungold" / "T_FF_SunGold_BaseColor.png",
}

GLOVE_LIGHTS = [
    ("Studio_Key_Light", Vector((0.35, -1.25, 1.95)), 240.0, 1.2),
    ("Studio_Fill_Light", Vector((-0.85, -0.95, 1.35)), 120.0, 1.6),
    ("Studio_Rim_Light", Vector((0.0, 0.90, 1.85)), 160.0, 1.2),
]


def _add_box_tex_chain(
    nt: bpy.types.NodeTree,
    img_path: Path,
    scale: float,
    x_pos: float,
    y_pos: float,
    colorspace: str = "sRGB",
) -> bpy.types.Node:
    tex_coord = nt.nodes.get("FF_TexCoord") or nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.name = "FF_TexCoord"
    tex_coord.location = (-1250, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (x_pos - 260, y_pos)
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.colorspace_settings.name = colorspace

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (x_pos, y_pos)
    tex.image = img
    tex.projection = "BOX"
    tex.projection_blend = 0.25
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _build_pbr_zone_material(
    name: str,
    bc_path: Path | None,
    box_scale: float,
    tint_rgba: tuple[float, float, float, float],
    metallic: float,
    rough_range: tuple[float, float],
    bump_strength: float = 0.16,
    bump_scale: float = 150.0,
    emissive: float = 0.0,
    solid_color: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    a_metal = nt.nodes.new("ShaderNodeValue")
    a_metal.name = "FF_BakeMetallic"
    a_metal.outputs[0].default_value = metallic
    a_metal.location = (-200, -520)

    a_emit = nt.nodes.new("ShaderNodeValue")
    a_emit.name = "FF_BakeEmissive"
    a_emit.outputs[0].default_value = emissive
    a_emit.location = (-200, -640)

    if bc_path is not None:
        tex_bc = _add_box_tex_chain(nt, bc_path, box_scale, -740, 260, "sRGB")
        vm_tint = nt.nodes.new("ShaderNodeVectorMath")
        vm_tint.operation = "MULTIPLY"
        vm_tint.inputs[1].default_value = tint_rgba[:3]
        vm_tint.location = (-360, 260)
        nt.links.new(tex_bc.outputs["Color"], vm_tint.inputs[0])
        nt.links.new(vm_tint.outputs["Vector"], bsdf.inputs["Base Color"])

        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        rgb2bw.location = (-440, 20)
        nt.links.new(tex_bc.outputs["Color"], rgb2bw.inputs["Color"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-740, -180)
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        tex_coord = nt.nodes.get("FF_TexCoord")
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "FLOAT"
        mix_h.inputs["Factor"].default_value = 0.36
        mix_h.location = (-240, -40)
        nt.links.new(rgb2bw.outputs["Val"], mix_h.inputs["A"])
        nt.links.new(noise.outputs["Fac"], mix_h.inputs["B"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.location = (-30, 60)
        map_r.inputs["From Min"].default_value = 0.15
        map_r.inputs["From Max"].default_value = 0.85
        map_r.inputs["To Min"].default_value = rough_range[0]
        map_r.inputs["To Max"].default_value = rough_range[1]
        nt.links.new(mix_h.outputs["Result"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-30, -180)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0010
        nt.links.new(mix_h.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = solid_color or tint_rgba
        bsdf.inputs["Roughness"].default_value = 0.5 * (rough_range[0] + rough_range[1])

    return mat


def _build_bake_zone_materials() -> dict[str, bpy.types.Material]:
    return {
        # Deep espresso oiled leather palm pad & articulated finger grips
        "Zone_DarkLeather": _build_pbr_zone_material(
            "Zone_DarkLeather",
            PBR_SOURCES["leather"],
            box_scale=34.0,
            tint_rgba=(0.30, 0.21, 0.15, 1.0),
            metallic=0.0,
            rough_range=(0.62, 0.78),
            bump_strength=0.44,
            bump_scale=320.0,
        ),
        # Rich aged chestnut saddle-leather glove body & stitched vambrace cuff
        "Zone_ChestnutLeather": _build_pbr_zone_material(
            "Zone_ChestnutLeather",
            PBR_SOURCES["leather"],
            box_scale=28.0,
            tint_rgba=(0.56, 0.36, 0.22, 1.0),
            metallic=0.0,
            rough_range=(0.56, 0.72),
            bump_strength=0.40,
            bump_scale=280.0,
        ),
        # Antique hammered brass knuckle shield & forearm collar rings
        "Zone_BrassArmor": _build_pbr_zone_material(
            "Zone_BrassArmor",
            PBR_SOURCES["brass"],
            box_scale=18.0,
            tint_rgba=(0.94, 0.80, 0.56, 1.0),
            metallic=0.92,
            rough_range=(0.28, 0.40),
            bump_strength=0.22,
            bump_scale=240.0,
        ),
        # Dark forged wrought-iron forearm splints, buckles & edge framing
        "Zone_IronTrim": _build_pbr_zone_material(
            "Zone_IronTrim",
            PBR_SOURCES["iron"],
            box_scale=18.0,
            tint_rgba=(1.15, 1.20, 1.28, 1.0),
            metallic=0.88,
            rough_range=(0.44, 0.58),
            bump_strength=0.28,
            bump_scale=220.0,
        ),
        # Gilded Sun-Gold cuff rivets & filigree fasteners
        "Zone_SunGoldRivet": _build_pbr_zone_material(
            "Zone_SunGoldRivet",
            PBR_SOURCES["sungold"],
            box_scale=20.0,
            tint_rgba=(0.98, 0.88, 0.66, 1.0),
            metallic=0.95,
            rough_range=(0.22, 0.34),
            bump_strength=0.14,
            bump_scale=240.0,
        ),
        # Subtle glowing arcane-cyan rune trim strip matching Hover Pack control grips
        "Zone_ArcaneRune": _build_pbr_zone_material(
            "Zone_ArcaneRune",
            None,
            box_scale=1.0,
            tint_rgba=(0.14, 0.86, 1.00, 1.0),
            metallic=0.0,
            rough_range=(0.18, 0.22),
            emissive=1.0,
            solid_color=(0.14, 0.86, 1.00, 1.0),
        ),
    }


def _classify_island(
    idx: int,
    cx: float,
    uv_bounds: tuple[float, float, float, float],
    top_bone: str,
) -> str:
    """Assign each of the 36 non-overlapping glove UV islands (and sub-UV regions inside hand_l) a base zone."""
    # Unique forearm & wrist hardware islands
    if idx in (20, 43, 45, 48, 49, 51, 53, 55, 57, 61, 62, 63, 65, 67, 68):
        return "Zone_SunGoldRivet"
    if idx == 38:
        return "Zone_ArcaneRune"
    if idx in (23, 24, 28, 34, 39):
        return "Zone_BrassArmor"
    if idx in (16, 17, 18, 26, 31, 32, 36, 41):
        return "Zone_IronTrim"
    if idx in (5, 7, 9, 11):
        return "Zone_DarkLeather"
    if idx == 1:
        return "Zone_ChestnutLeather"
    # Hand shells ([00] Left combined, [03] Right unique palm/thumb) fall back to Chestnut; faces refined below
    return "Zone_ChestnutLeather"


def _prepare_bake_target_and_occluder(
    src_obj: bpy.types.Object, zone_mats: dict[str, bpy.types.Material]
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Keep ALL 34 Left (cx >= 0) MAT[1] islands + unique Right [03] and [18] on BakeTarget (0 UV overlap),
    and move the duplicate Right mirrored islands + Boots/Torso/Legs onto AO_ExtraOccluder.
    """
    me = src_obj.data
    vgroups = {vg.index: vg.name for vg in src_obj.vertex_groups}
    v_bone = {}
    for v in me.vertices:
        best = ("hand_l", 0.0)
        for g in v.groups:
            if g.weight > best[1]:
                best = (vgroups[g.group], g.weight)
        v_bone[v.index] = best[0]

    target_obj = src_obj.copy()
    target_obj.data = src_obj.data.copy()
    target_obj.name = "BakeTarget"
    target_obj.modifiers.clear()
    bpy.context.scene.collection.objects.link(target_obj)

    zone_names = list(zone_mats.keys())
    zone_idx_map = {zname: i for i, zname in enumerate(zone_names)}
    target_obj.data.materials.clear()
    for zname in zone_names:
        target_obj.data.materials.append(zone_mats[zname])

    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    uv_layer = bm.loops.layers.uv.active
    visited: set[int] = set()
    islands: list[list[bmesh.types.BMFace]] = []

    for f in bm.faces:
        if f.material_index != 1 or f.index in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.material_index == 1 and nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        islands.append(comp)
    islands.sort(key=lambda c: -len(c))

    keep_faces: set[int] = set()
    zone_counts: dict[str, int] = {}

    for idx, comp in enumerate(islands):
        cx = sum(v.co.x for cf in comp for v in cf.verts) / max(sum(len(cf.verts) for cf in comp), 1)
        if not (cx >= 0.0 or idx in (3, 18)):
            continue
        us = [l[uv_layer].uv.x for cf in comp for l in cf.loops]
        vs = [l[uv_layer].uv.y for cf in comp for l in cf.loops]
        bones: dict[str, int] = {}
        for cf in comp:
            for l in cf.loops:
                bn = v_bone[l.vert.index]
                bones[bn] = bones.get(bn, 0) + 1
        top_bone = max(bones.items(), key=lambda kv: kv[1])[0]
        base_zone = _classify_island(idx, cx, (min(us), max(us), min(vs), max(vs)), top_bone)

        for cf in comp:
            keep_faces.add(cf.index)
            fu = sum(l[uv_layer].uv.x for l in cf.loops) / float(len(cf.loops))
            fv = sum(l[uv_layer].uv.y for l in cf.loops) / float(len(cf.loops))
            zname = base_zone
            # Refine Left combined hand shell [00] using exact dorsal knuckle shield bounds & palm pad UVs
            if idx == 0:
                if 0.420 <= fu <= 0.630 and 0.282 <= fv <= 0.422:
                    zname = "Zone_BrassArmor"  # Dorsal knuckle plate armor!
                elif 0.000 <= fu <= 0.185 and 0.270 <= fv <= 0.535:
                    zname = "Zone_DarkLeather"  # Suede grip inner palm pad!
                else:
                    b_counts = {}
                    for v in cf.verts:
                        bn = v_bone[v.index]
                        b_counts[bn] = b_counts.get(bn, 0) + 1
                    f_bone = max(b_counts.items(), key=lambda kv: kv[1])[0]
                    if f_bone.startswith("thumb_03") or f_bone.startswith("thumb_02"):
                        zname = "Zone_DarkLeather"

            cf.material_index = zone_idx_map[zname]
            zone_counts[zname] = zone_counts.get(zname, 0) + 1

    drop_faces = [f for f in bm.faces if f.index not in keep_faces]
    bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
    bm.to_mesh(target_obj.data)
    bm.free()

    while len(target_obj.data.uv_layers) > 1:
        target_obj.data.uv_layers.remove(target_obj.data.uv_layers[-1])
    target_obj.data.uv_layers[0].active = True
    target_obj.data.uv_layers[0].active_render = True
    print("[ArtificerGloves Bake] Zone face counts:", zone_counts)

    # AO_ExtraOccluder keeps complement faces (duplicate Right arm + Suit/Boots)
    occ_obj = src_obj.copy()
    occ_obj.data = src_obj.data.copy()
    occ_obj.name = "AO_ExtraOccluder"
    occ_obj.modifiers.clear()
    bpy.context.scene.collection.objects.link(occ_obj)

    bm_occ = bmesh.new()
    bm_occ.from_mesh(occ_obj.data)
    del_occ = [f for f in bm_occ.faces if f.index in keep_faces]
    bmesh.ops.delete(bm_occ, geom=del_occ, context="FACES")
    bm_occ.to_mesh(occ_obj.data)
    bm_occ.free()

    return target_obj, occ_obj


def _make_bake_image(name: str, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.new(name, width=BAKE_RES, height=BAKE_RES, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    return img


def _set_all_bake_targets(zone_mats: dict[str, bpy.types.Material], img: bpy.types.Image) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        node = nt.nodes.get("FF_BakeImageTarget")
        if node is None:
            node = nt.nodes.new("ShaderNodeTexImage")
            node.name = "FF_BakeImageTarget"
            node.location = (520, -320)
        node.image = img
        for n in nt.nodes:
            n.select = False
        node.select = True
        nt.nodes.active = node


def _wire_scalar_to_emit(zone_mats: dict[str, bpy.types.Material], val_node_name: str) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        emit = nt.nodes.get("FF_BakeEmitShader") or nt.nodes.new("ShaderNodeEmission")
        emit.name = "FF_BakeEmitShader"
        emit.location = (220, -480)
        val = nt.nodes.get(val_node_name)
        for lk in list(emit.inputs["Color"].links):
            nt.links.remove(lk)
        emit.inputs["Color"].default_value = (val.outputs[0].default_value,) * 3 + (1.0,)
        emit.inputs["Strength"].default_value = 1.0
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _restore_bsdf_surface(zone_mats: dict[str, bpy.types.Material]) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _image_to_u8(img: bpy.types.Image) -> np.ndarray:
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((BAKE_RES, BAKE_RES, 4))
    arr = np.clip(arr[::-1, :, :] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return arr


def _bake_glove_textures() -> dict[str, Path]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not REF_GLB.exists():
        raise FileNotFoundError(f"Missing reference GLB: {REF_GLB}")
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))
    for o in list(bpy.data.objects):
        if o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)

    src_obj = bpy.data.objects["SK_Pioneer_1P_01"]
    zone_mats = _build_bake_zone_materials()
    target_obj, occ_obj = _prepare_bake_target_and_occluder(src_obj, zone_mats)

    src_obj.hide_render = True
    src_obj.hide_viewport = True

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.margin = BAKE_MARGIN
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj

    # 1. Albedo (sRGB): temporarily zero Metallic so metals keep bright albedo
    for mat in zone_mats.values():
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value = 0.0
    occ_obj.hide_render = True
    img_bc = _make_bake_image("Bake_BC", "sRGB")
    _set_all_bake_targets(zone_mats, img_bc)
    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type="DIFFUSE")
    for mat in zone_mats.values():
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value = mat.node_tree.nodes["FF_BakeMetallic"].outputs[0].default_value
    bc_arr = _image_to_u8(img_bc)
    bc_rgb = bc_arr[..., :3].copy()
    bc_rgb[bc_arr[..., 3] < 128] = (72, 44, 26)
    bc_path = TEX_OUT_DIR / "T_FF_ArtificerGlove_BC.png"
    Image.fromarray(bc_rgb, mode="RGB").save(bc_path, optimize=True)

    # 2. DirectX Tangent-Space Normal (G = -Y)
    img_n = _make_bake_image("Bake_N", "Non-Color")
    _set_all_bake_targets(zone_mats, img_n)
    scene.cycles.samples = 8
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "NEG_Y"
    scene.render.bake.normal_b = "POS_Z"
    bpy.ops.object.bake(type="NORMAL")
    n_arr = _image_to_u8(img_n)
    n_rgb = n_arr[..., :3].copy()
    n_rgb[n_arr[..., 3] < 128] = (128, 128, 255)
    n_path = TEX_OUT_DIR / "T_FF_ArtificerGlove_N.png"
    Image.fromarray(n_rgb, mode="RGB").save(n_path, optimize=True)

    # 3. Ambient Occlusion (with AO_ExtraOccluder active so body/arms occlude naturally)
    occ_obj.hide_render = False
    img_ao = _make_bake_image("Bake_AO", "Non-Color")
    _set_all_bake_targets(zone_mats, img_ao)
    scene.cycles.samples = 64
    bpy.ops.object.bake(type="AO")
    ao_arr = _image_to_u8(img_ao)
    ao_a = ao_arr[..., 0].astype(np.float32) / 255.0
    ao_a = np.clip(90.0 + (255.0 - 90.0) * ao_a + 0.5, 90.0, 255.0).astype(np.uint8)
    ao_a[ao_arr[..., 3] < 128] = 255

    # 4. Roughness -> G channel of MREA
    occ_obj.hide_render = True
    img_rough = _make_bake_image("Bake_Rough", "Non-Color")
    _set_all_bake_targets(zone_mats, img_rough)
    scene.cycles.samples = 8
    bpy.ops.object.bake(type="ROUGHNESS")
    rough_arr = _image_to_u8(img_rough)
    rough_g = np.clip(rough_arr[..., 0], 54, 224).astype(np.uint8)
    rough_g[rough_arr[..., 3] < 128] = 152

    # 5. Metallic -> R channel of MREA
    _wire_scalar_to_emit(zone_mats, "FF_BakeMetallic")
    img_metal = _make_bake_image("Bake_Metal", "Non-Color")
    _set_all_bake_targets(zone_mats, img_metal)
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    metal_arr = _image_to_u8(img_metal)
    metal_r = metal_arr[..., 0].copy()
    metal_r[metal_arr[..., 3] < 128] = 0

    # 6. EmissiveMask -> B channel of MREA (strictly cuff rune strip)
    _wire_scalar_to_emit(zone_mats, "FF_BakeEmissive")
    img_em = _make_bake_image("Bake_Emissive", "Non-Color")
    _set_all_bake_targets(zone_mats, img_em)
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    em_arr = _image_to_u8(img_em)
    em_b = np.where((em_arr[..., 3] >= 128) & (em_arr[..., 0] >= 128), np.uint8(255), np.uint8(0))

    _restore_bsdf_surface(zone_mats)

    # 4-channel RGBA MREA for UE5 MM_Cloth_Master: R=Metallic, G=Roughness, B=Emissive, A=AO
    mrea_path = TEX_OUT_DIR / "T_FF_ArtificerGlove_MREA.png"
    Image.fromarray(np.dstack([metal_r, rough_g, em_b, ao_a]), mode="RGBA").save(mrea_path, optimize=True)

    # Zero IDMask so HUB suit color customization does not tint leather/brass armor
    id_path = TEX_OUT_DIR / "T_FF_ArtificerGlove_IDMask.png"
    Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(id_path, optimize=True)

    print(f"[OK] Baked 2048x2048 ArtificerGloves PBR set -> {TEX_OUT_DIR}")
    return {"bc": bc_path, "n": n_path, "mrea": mrea_path, "id": id_path}


def _wire_preview_materials(obj: bpy.types.Object, tex_paths: dict[str, Path]) -> None:
    mats = obj.data.materials
    mat = mats[1]
    mat.name = "MI_FF_PioneerGloves_Preview"
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-820, 0)

    def _load(p: Path, cs: str) -> bpy.types.Image:
        im = bpy.data.images.load(str(p), check_existing=False)
        im.colorspace_settings.name = cs
        return im

    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.location = (-540, 260)
    t_bc.image = _load(tex_paths["bc"], "sRGB")
    nt.links.new(tc.outputs["UV"], t_bc.inputs["Vector"])

    t_mrea = nt.nodes.new("ShaderNodeTexImage")
    t_mrea.location = (-540, -20)
    t_mrea.image = _load(tex_paths["mrea"], "Non-Color")
    nt.links.new(tc.outputs["UV"], t_mrea.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-260, -20)
    nt.links.new(t_mrea.outputs["Color"], sep.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.78
    mix_ao.location = (60, 220)
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(t_mrea.outputs["Alpha"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.14, 0.86, 1.00, 1.0)
    if "Emission Strength" in bsdf.inputs:
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = 2.6
        nt.links.new(sep.outputs["Blue"], em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    t_n = nt.nodes.new("ShaderNodeTexImage")
    t_n.location = (-540, -320)
    t_n.image = _load(tex_paths["n"], "Non-Color")
    nt.links.new(tc.outputs["UV"], t_n.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_n.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])


def _build_preview_and_render(tex_paths: dict[str, Path]) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))
    for o in list(bpy.data.objects):
        if o.as_pointer() not in existing:
            if o.name == "Icosphere":
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            toolkit._link_exclusively(o, export_col)
            if o.type == "ARMATURE":
                o.hide_render = True

    pioneer = bpy.data.objects["SK_Pioneer_1P_01"]
    _wire_preview_materials(pioneer, tex_paths)

    # Keep ONLY the gloves/arms mesh in QA preview so framing focuses sharply on the gauntlets
    bm = bmesh.new()
    bm.from_mesh(pioneer.data)
    non_glove = [f for f in bm.faces if f.material_index != 1]
    bmesh.ops.delete(bm, geom=non_glove, context="FACES")
    bm.to_mesh(pioneer.data)
    bm.free()

    cam_loc = Vector((0.46, -0.78, 1.46))
    target = Vector((0.60, -0.10, 1.20))
    cam_lens = 48.0

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in GLOVE_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=cam_lens, samples=48)
    print(f"[OK] Rendered QA_ArtificerGloves_Reskin -> {QA_OUT}")


def main() -> int:
    tex_paths = _bake_glove_textures()
    _build_preview_and_render(tex_paths)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
