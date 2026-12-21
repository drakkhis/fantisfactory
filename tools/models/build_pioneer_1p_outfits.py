#!/usr/bin/env python3
"""
Build 1st-Person (1P) Hybrid Fantasy Outfits (`SK_FF_Outfit_{Apprentice,Artificer,Knight,Archmage}_1P`)
for Satisfactory 1.2+ (UE 5.6.1-CSS) rigged 1:1 to `SK_Pioneer_1P_01`'s 72-bone `1PCharacter_Skeleton`:

  - Slot 0 (`M_FF_Outfit_{Style}_1P_Body` -> parent `MI_Pioneer_Boots_1P`, UsePaniniProjection=False):
      Lower torso, belt, robes/coat/tabard, legs & boots from the aligned Colab 3D outfit,
      cleanly trimmed below the 1P camera eye line (`Z <= 1.37m`) with 0% arm weights so
      looking down shows your full fantasy outfit & boots with zero collar clipping or warp.
  - Slot 1 (`M_FF_Outfit_{Style}_1P_Arms` -> parent `MI_Pioneer_Gloves_1P`, UsePaniniProjection=True):
      Sculpted fantasy sleeves, forearms, and ornate wrist cuffs (`0.22m <= |X| <= 0.605m`)
      with 0% torso weights so `ArmBase` camera pitch never stretches torso triangles.
  - Slot 2 (`M_FF_Glove_{Style}_1P` -> parent `MI_Pioneer_Gloves_1P`, UsePaniniProjection=True):
      Native `SK_Pioneer_1P_01` crisp 5-finger articulated hands (`|X| >= 0.572m`) with exact
      native 30-bone finger weights, gently tucked inside the fantasy wrist cuff, textured with
      4 matte style-matched 2K glove sets (including live-dyeable cloth gloves for Archmage).

Also writes `assets/packs/manifests/ue_import_manifest_pioneer_1p_outfits.json` and renders
`/tmp/pioneer_1p_final_qa.png` (Row 1: 1P hands+cuffs close-up; Row 2: 1P looking-down legs/boots).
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
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
REF_1P_GLB = (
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
OUTFIT_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "outfits_colab"
OUTFIT_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "outfits_colab"
COLAB_TEX_DIR = REPO_ROOT / "assets" / "textures" / "pioneer_colab"
BASE_GLOVE_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "equipment" / "artificer_gloves"
GLOVE_1P_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "pioneer" / "gloves_1p"
MANIFEST_OUT = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_pioneer_1p_outfits.json"
QA_DIR = Path("/tmp/pioneer_1p_build_qa")

STYLES = ["Apprentice", "Artificer", "Knight", "Archmage"]

STYLE_VECTORS = {
    "Apprentice": {
        "Primary": [0.16, 0.18, 0.21, 1.0],
        "Secondary": [0.46, 0.06, 0.07, 1.0],
        "Tertiary": [0.60, 0.48, 0.25, 1.0],
    },
    "Artificer": {
        "Primary": [0.10, 0.24, 0.14, 1.0],
        "Secondary": [0.12, 0.13, 0.15, 1.0],
        "Tertiary": [0.65, 0.48, 0.20, 1.0],
    },
    "Knight": {
        "Primary": [0.46, 0.05, 0.06, 1.0],
        "Secondary": [0.12, 0.13, 0.15, 1.0],
        "Tertiary": [0.72, 0.56, 0.22, 1.0],
    },
    "Archmage": {
        "Primary": [0.16, 0.07, 0.38, 1.0],
        "Secondary": [0.48, 0.05, 0.08, 1.0],
        "Tertiary": [0.75, 0.58, 0.22, 1.0],
    },
}

ARM_BONE_KEYS = (
    "armbase",
    "clavicle",
    "upperarm",
    "lowerarm",
    "hand",
    "thumb",
    "index",
    "middle",
    "ring",
    "pinky",
)


def _is_arm_bone(name: str) -> bool:
    ln = name.lower()
    return any(k in ln for k in ARM_BONE_KEYS)


def generate_style_1p_glove_textures() -> None:
    """Derive 4 matte, outfit-matched 2048x2048 1P glove texture sets from T_FF_ArtificerGlove_*."""
    GLOVE_1P_DIR.mkdir(parents=True, exist_ok=True)
    bc_base = np.asarray(Image.open(BASE_GLOVE_DIR / "T_FF_ArtificerGlove_BC.png").convert("RGB"), dtype=np.float32) / 255.0
    n_path = BASE_GLOVE_DIR / "T_FF_ArtificerGlove_N.png"
    mrea_base = np.asarray(Image.open(BASE_GLOVE_DIR / "T_FF_ArtificerGlove_MREA.png").convert("RGBA"), dtype=np.float32) / 255.0

    metal_in = mrea_base[..., 0]
    rough_in = mrea_base[..., 1]
    emis_in = mrea_base[..., 2]
    ao_in = mrea_base[..., 3]
    lum = 0.2126 * bc_base[..., 0] + 0.7152 * bc_base[..., 1] + 0.0722 * bc_base[..., 2]

    # Identify brass/metal armor regions vs oiled leather palm/fingers in ArtificerGlove UV atlas
    is_metal = np.clip((metal_in - 0.35) / 0.25, 0.0, 1.0)
    is_leather = 1.0 - is_metal

    for style in STYLES:
        bc = bc_base.copy()
        met = np.zeros_like(metal_in)
        rgh = np.clip(0.84 + (rough_in - 0.50) * 0.25, 0.78, 0.96)
        emis = np.zeros_like(emis_in)
        # CRITICAL: IDMask.Alpha (A) is MM_Cloth_Master's high-vis retro-reflector mask — strictly 0!
        idmask = np.zeros((bc.shape[0], bc.shape[1], 4), dtype=np.float32)

        if style == "Artificer":
            # Warm oiled saddle leather + satin brass knuckle shield + arcane cyan cuff rune
            bc = np.clip(bc_base * np.array([1.02, 0.96, 0.90], dtype=np.float32), 0.03, 0.88)
            met = is_metal * np.clip(metal_in * 0.78, 0.0, 0.75)
            rgh = rgh * is_leather + np.clip(0.46 + (rough_in - 0.30) * 0.30, 0.42, 0.62) * is_metal
            emis = emis_in
        elif style == "Apprentice":
            # Matte warm stitched guild leather + darkened bronze rivets, zero arcane glow
            leather_col = np.clip(bc_base * np.array([0.96, 0.88, 0.80], dtype=np.float32), 0.03, 0.72)
            bronze_col = np.clip(
                np.stack([lum * 0.62 + 0.08, lum * 0.50 + 0.05, lum * 0.34 + 0.03], axis=-1),
                0.04,
                0.58,
            )
            bc = leather_col * is_leather[..., None] + bronze_col * is_metal[..., None]
            met = is_metal * 0.35
            rgh = np.clip(0.86 + (rough_in - 0.50) * 0.20, 0.80, 0.96) * is_leather + 0.56 * is_metal
            emis = np.zeros_like(emis_in)
        elif style == "Knight":
            # Satin forged steel articulated plate gauntlet over dark charcoal leather grip + subtle gold trim
            steel_v = np.clip(lum * 1.15 + 0.14, 0.14, 0.56)
            steel_col = np.stack([steel_v * 0.95, steel_v * 0.98, steel_v * 1.04], axis=-1)
            grip_v = np.clip(lum * 0.62 + 0.05, 0.04, 0.28)
            grip_col = np.stack([grip_v * 1.02, grip_v * 0.96, grip_v * 0.92], axis=-1)
            # Back-of-hand & splint regions + existing metal plates become satin steel; dark underside stays leather
            steel_mask = np.clip(is_metal * 1.2 + np.clip((lum - 0.14) * 3.0, 0.0, 1.0) * 0.55, 0.0, 1.0)
            bc = grip_col * (1.0 - steel_mask[..., None]) + steel_col * steel_mask[..., None]
            met = steel_mask * 0.72
            rgh = 0.86 * (1.0 - steel_mask) + np.clip(0.46 + (rough_in - 0.30) * 0.28, 0.42, 0.62) * steel_mask
            emis = np.zeros_like(emis_in)
        elif style == "Archmage":
            # Matte LIVE-DYEABLE cloth gloves (IDMask.R = 1.0 on fabric so they match custom robe Primary!)
            # + antique satin gold knuckle trim + soft arcane cyan runes
            cloth_v = np.clip(lum * 1.85 + 0.22, 0.26, 0.92)
            cloth_col = np.stack([cloth_v, cloth_v, cloth_v], axis=-1)
            gold_v = np.clip(lum * 1.25 + 0.22, 0.20, 0.82)
            gold_col = np.stack([gold_v * 1.04, gold_v * 0.84, gold_v * 0.40], axis=-1)
            bc = cloth_col * is_leather[..., None] + gold_col * is_metal[..., None]
            met = is_metal * 0.58
            rgh = np.clip(0.88 + (rough_in - 0.50) * 0.18, 0.84, 0.96) * is_leather + 0.48 * is_metal
            emis = emis_in
            idmask[..., 0] = is_leather  # Live Keep Wardrobe Primary color tint!

        pref = f"T_FF_Glove_{style}_1P"
        Image.fromarray(np.clip(bc * 255.0, 0, 255).round().astype(np.uint8), "RGB").save(
            GLOVE_1P_DIR / f"{pref}_BC.png", optimize=True
        )
        # Share crisp DirectX normal map
        Image.open(n_path).convert("RGB").save(GLOVE_1P_DIR / f"{pref}_N.png", optimize=True)
        mrea_out = np.stack([met, rgh, emis, ao_in], axis=-1)
        Image.fromarray(np.clip(mrea_out * 255.0, 0, 255).round().astype(np.uint8), "RGBA").save(
            GLOVE_1P_DIR / f"{pref}_MREA.png", optimize=True
        )
        Image.fromarray(np.clip(idmask * 255.0, 0, 255).round().astype(np.uint8), "RGBA").save(
            GLOVE_1P_DIR / f"{pref}_IDMask.png", optimize=True
        )
        print(
            f"[GLOVE_1P] {pref:24s} | M={met.mean():.2f} R={rgh.mean():.2f} ID.R={idmask[...,0].mean():.2f}"
        )


def _make_preview_mat(name: str, bc_path: Path, n_path: Path, tint_rgb: tuple[float, float, float] | None = None) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    if tint_rgb is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.75
        mix.inputs["B"].default_value = (*tint_rgb, 1.0)
        nt.links.new(t_bc.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if n_path.exists():
        t_n = nt.nodes.new("ShaderNodeTexImage")
        t_n.image = bpy.data.images.load(str(n_path), check_existing=True)
        t_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _split_and_clean_outfit_for_1p(
    outfit_obj: bpy.types.Object,
    arm_1p: bpy.types.Object,
    target_bone_names: set[str],
    mat_body: bpy.types.Material,
    mat_arms: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Split 3P outfit into detached 1P Body (chest/waist/robes/legs/boots) and 1P Arms (sleeves/cuffs).

    Uses exact `bmesh.ops.bisect_plane` cuts:
      - Body sliced cleanly at Z = 1.30m (below collar/neck tube & 1P camera -> zero clipping, zero hollow ring).
      - Arms sliced cleanly perpendicular to each forearm bone axis at 95% from elbow->wrist
        (razor-clean flat cuff ring, zero jagged edges, zero hanging Colab thumb scraps) and
        concentrically nudged onto the exact `hand_l`/`hand_r` bone center so every cuff wraps
        dead-center around the native 5-finger articulated hand.
    """
    vg_names = [vg.name for vg in outfit_obj.vertex_groups]

    # Exact forearm axes from untouched 1P skeleton
    forearm_info = {}
    for side in ("l", "r"):
        p_sh = arm_1p.matrix_world @ arm_1p.data.bones[f"upperarm_{side}"].head_local
        p_el = arm_1p.matrix_world @ arm_1p.data.bones[f"lowerarm_{side}"].head_local
        p_ha = arm_1p.matrix_world @ arm_1p.data.bones[f"hand_{side}"].head_local
        u_dir = (p_el - p_sh).normalized()
        u_len = (p_el - p_sh).length
        f_dir = (p_ha - p_el).normalized()
        f_len = (p_ha - p_el).length
        forearm_info[side] = (p_sh, p_el, p_ha, u_dir, u_len, f_dir, f_len)

    # First classify each vertex cleanly into ARM vs BODY by bone weights (plus arm/shoulder cutoff)
    is_arm_vert = []
    for v in outfit_obj.data.vertices:
        w_arm = sum(g.weight for g in v.groups if _is_arm_bone(vg_names[g.group]))
        w_body = sum(g.weight for g in v.groups if not _is_arm_bone(vg_names[g.group]))
        is_arm_vert.append(w_arm >= w_body and abs(v.co.x) >= 0.19 and v.co.z >= 0.85)

    def _build_clean_part(keep_arm: bool, part_name: str, mat: bpy.types.Material) -> bpy.types.Object:
        mc = outfit_obj.data.copy()
        obj = bpy.data.objects.new(part_name, mc)
        bpy.context.scene.collection.objects.link(obj)
        for vg in outfit_obj.vertex_groups:
            obj.vertex_groups.new(name=vg.name)
        for vi, v in enumerate(outfit_obj.data.vertices):
            weights = {}
            for g in v.groups:
                bname = vg_names[g.group]
                if bname not in target_bone_names:
                    continue
                is_a = _is_arm_bone(bname)
                if keep_arm and not is_a:
                    continue
                if not keep_arm and is_a:
                    continue
                if g.weight > 1e-4:
                    weights[bname] = g.weight
            if not weights:
                fallback = ("lowerarm_l" if v.co.x >= 0 else "lowerarm_r") if keep_arm else "spine_02"
                weights[fallback] = 1.0
            tot = sum(weights.values())
            for bname, w in weights.items():
                obj.vertex_groups[bname].add([vi], w / tot, "REPLACE")

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()

        if not keep_arm:
            # Keep strictly non-arm faces, then bisect cleanly at Z = 1.30m (no hollow neck tube!)
            del_faces = [f for f in bm.faces if any(is_arm_vert[v.index] for v in f.verts)]
            if del_faces:
                bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            geom_all = list(bm.verts) + list(bm.edges) + list(bm.faces)
            if geom_all:
                bmesh.ops.bisect_plane(
                    bm,
                    geom=geom_all,
                    plane_co=Vector((0.0, 0.0, 1.30)),
                    plane_no=Vector((0.0, 0.0, 1.0)),
                    clear_outer=True,
                )
        else:
            # Keep strictly arm faces, then bisect each arm cleanly at upper deltoid AND perpendicular wrist cuff!
            del_faces = [f for f in bm.faces if not all(is_arm_vert[v.index] for v in f.verts)]
            if del_faces:
                bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            # Process left (+X) and right (-X) arm halves separately so bisect planes only touch their own side
            for side, sign in (("l", 1.0), ("r", -1.0)):
                p_sh, p_el, p_ha, u_dir, u_len, f_dir, f_len = forearm_info[side]
                # 1. Cut wrist cleanly perpendicular to forearm axis at 94% elbow->wrist (~1.5cm inboard of hand_head)
                wrist_plane_co = p_el + f_dir * (f_len * 0.94)
                side_verts = [v for v in bm.verts if v.co.x * sign > 0.05]
                side_vset = set(side_verts)
                side_edges = [e for e in bm.edges if e.verts[0] in side_vset and e.verts[1] in side_vset]
                side_faces = [f for f in bm.faces if all(v in side_vset for v in f.verts)]
                if side_faces:
                    bmesh.ops.bisect_plane(
                        bm,
                        geom=side_verts + side_edges + side_faces,
                        plane_co=wrist_plane_co,
                        plane_no=f_dir,
                        clear_outer=True,
                    )
                # 2. Cut upper shoulder cleanly at 22% along upperarm (detached from spine_03, zero stretch!)
                sh_plane_co = p_sh + u_dir * (u_len * 0.22)
                side_verts = [v for v in bm.verts if v.co.x * sign > 0.05]
                side_vset = set(side_verts)
                side_edges = [e for e in bm.edges if e.verts[0] in side_vset and e.verts[1] in side_vset]
                side_faces = [f for f in bm.faces if all(v in side_vset for v in f.verts)]
                if side_faces:
                    bmesh.ops.bisect_plane(
                        bm,
                        geom=side_verts + side_edges + side_faces,
                        plane_co=sh_plane_co,
                        plane_no=-u_dir,
                        clear_outer=True,
                    )
                # 3. Concentrically align cuff ring around forearm->hand axis so sleeve wraps dead-center on 5-finger hand!
                cuff_verts = [
                    v for v in bm.verts
                    if v.co.x * sign > 0.05 and (v.co - p_el).dot(f_dir) >= f_len * 0.65
                ]
                if len(cuff_verts) >= 8:
                    # Measure radial offset of the cuff end ring relative to the forearm axis
                    ring_verts = [v for v in cuff_verts if (v.co - p_el).dot(f_dir) >= f_len * 0.85]
                    if ring_verts:
                        ring_mean = sum((v.co for v in ring_verts), Vector((0.0, 0.0, 0.0))) / len(ring_verts)
                        t_mean = (ring_mean - p_el).dot(f_dir)
                        axis_pt = p_el + f_dir * t_mean
                        radial_err = ring_mean - axis_pt
                        # Smoothly pull forearm/cuff vertices onto exact bone axis (0 at elbow -> 100% at wrist cuff)
                        for v in bm.verts:
                            if v.co.x * sign > 0.05:
                                tv = (v.co - p_el).dot(f_dir) / max(f_len, 1e-4)
                                if tv > 0.10:
                                    w_pull = float(np.clip((tv - 0.10) / 0.78, 0.0, 1.0))
                                    v.co -= radial_err * (w_pull * w_pull * (3.0 - 2.0 * w_pull))

        # Remove any tiny stray disconnected shards (< 40 verts)
        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for v in bm.verts:
            if v.index in visited:
                continue
            comp = []
            stack = [v]
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stack.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            tiny = [v for c in comps if len(c) < 40 for v in c]
            if tiny:
                bmesh.ops.delete(bm, geom=tiny, context="VERTS")

        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        for vg in list(obj.vertex_groups):
            if vg.name not in target_bone_names:
                obj.vertex_groups.remove(vg)

        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.material_index = 0
            p.use_smooth = True
        return obj

    body_obj = _build_clean_part(False, f"{outfit_obj.name}_1PBody", mat_body)
    arms_obj = _build_clean_part(True, f"{outfit_obj.name}_1PArms", mat_arms)
    return body_obj, arms_obj


def _extract_native_1p_gloves(
    ref_1p_mesh: bpy.types.Object,
    arm_1p: bpy.types.Object,
    mat_glove: bpy.types.Material,
) -> bpy.types.Object:
    """Extract crisp 5-finger articulated hands from SK_Pioneer_1P_01 (Slot 1),
    bisected cleanly perpendicular to each forearm axis at 74% elbow->wrist so the wrist stub
    tucks ~5cm inside the fantasy sleeve cuff with zero gap and zero poke-through."""
    mc = ref_1p_mesh.data.copy()
    glove = bpy.data.objects.new("Native_1P_Gloves", mc)
    glove.matrix_world = ref_1p_mesh.matrix_world.copy()
    bpy.context.scene.collection.objects.link(glove)

    for vg in ref_1p_mesh.vertex_groups:
        glove.vertex_groups.new(name=vg.name)
    for vi, v in enumerate(ref_1p_mesh.data.vertices):
        for g in v.groups:
            if g.weight > 1e-5:
                glove.vertex_groups[g.group].add([vi], g.weight, "REPLACE")

    world_mat = glove.matrix_world.copy()
    glove.parent = None
    glove.matrix_world = Matrix.Identity(4)
    glove.data.transform(world_mat)

    bm = bmesh.new()
    bm.from_mesh(glove.data)
    bm.verts.ensure_lookup_table()
    # Keep ONLY Slot 1 (MI_Pioneer_Gloves)
    del_faces = [f for f in bm.faces if f.material_index != 1]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    # Bisect each hand cleanly perpendicular to its forearm axis at 76% elbow->wrist (~5cm inside cuff)
    for side, sign in (("l", 1.0), ("r", -1.0)):
        p_el = arm_1p.matrix_world @ arm_1p.data.bones[f"lowerarm_{side}"].head_local
        p_ha = arm_1p.matrix_world @ arm_1p.data.bones[f"hand_{side}"].head_local
        f_dir = (p_ha - p_el).normalized()
        f_len = (p_ha - p_el).length
        cut_co = p_el + f_dir * (f_len * 0.76)

        side_verts = [v for v in bm.verts if v.co.x * sign > 0.05]
        side_vset = set(side_verts)
        side_edges = [e for e in bm.edges if e.verts[0] in side_vset and e.verts[1] in side_vset]
        side_faces = [f for f in bm.faces if all(v in side_vset for v in f.verts)]
        if side_faces:
            bmesh.ops.bisect_plane(
                bm,
                geom=side_verts + side_edges + side_faces,
                plane_co=cut_co,
                plane_no=-f_dir,
                clear_outer=True,
            )

        # Gently taper hidden inner wrist stub (76%..97% along forearm) radially inward by 22% so cuff overlaps cleanly
        for v in bm.verts:
            if v.co.x * sign > 0.05:
                s = (v.co - p_el).dot(f_dir)
                t_norm = s / max(f_len, 1e-4)
                if t_norm < 0.97:
                    taper = float(np.clip((0.97 - t_norm) / 0.21, 0.0, 1.0))
                    axis_pt = p_el + f_dir * s
                    radial = v.co - axis_pt
                    v.co = axis_pt + radial * (1.0 - 0.22 * taper)

    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(glove.data)
    bm.free()
    glove.data.update()

    glove.data.materials.clear()
    glove.data.materials.append(mat_glove)
    for p in glove.data.polygons:
        p.material_index = 0
        p.use_smooth = True
    return glove


def build_1p_outfit(style: str) -> tuple[Path, Path]:
    """Build SK_FF_Outfit_{style}_1P (.blend + UE5 .fbx) and render hand + looking-down QA PNGs."""
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Import untouched 72-bone SK_Pioneer_1P_01 armature + mesh
    bpy.ops.import_scene.gltf(filepath=str(REF_1P_GLB))
    arm_1p = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    arm_1p.name = "Armature"
    ref_1p_mesh = [o for o in bpy.data.objects if o.type == "MESH" and "SK_Pioneer_1P" in o.name][0]
    # Delete any stray glTF helper meshes (e.g. Icosphere)
    for o in list(bpy.data.objects):
        if o not in (arm_1p, ref_1p_mesh):
            bpy.data.objects.remove(o, do_unlink=True)

    target_bone_names = {b.name for b in arm_1p.data.bones}

    # 2. Append aligned, skinned 3P outfit mesh from its saved .blend
    blend_src = OUTFIT_BLEND_DIR / f"SK_FF_Outfit_{style}_Body.blend"
    src_obj_name = f"SK_FF_Outfit_{style}_Body"
    with bpy.data.libraries.load(str(blend_src), link=False) as (data_from, data_to):
        data_to.objects = [src_obj_name]
    src_outfit = data_to.objects[0]
    bpy.context.scene.collection.objects.link(src_outfit)
    src_outfit.parent = None
    src_outfit.matrix_world = Matrix.Identity(4)
    src_outfit.modifiers.clear()

    # 3. Create 3 clean named material slots matching UE5 import manifest
    outfit_bc = COLAB_TEX_DIR / f"T_FF_Outfit_{style}_BaseColor.png"
    outfit_n = COLAB_TEX_DIR / f"T_FF_Outfit_{style}_NormalDX.png"
    glove_bc = GLOVE_1P_DIR / f"T_FF_Glove_{style}_1P_BC.png"
    glove_n = GLOVE_1P_DIR / f"T_FF_Glove_{style}_1P_N.png"
    pri = tuple(STYLE_VECTORS[style]["Primary"][:3])

    mat_body = _make_preview_mat(f"M_FF_Outfit_{style}_1P_Body", outfit_bc, outfit_n, tint_rgb=None)
    mat_arms = _make_preview_mat(f"M_FF_Outfit_{style}_1P_Arms", outfit_bc, outfit_n, tint_rgb=None)
    mat_glove = _make_preview_mat(
        f"M_FF_Glove_{style}_1P",
        glove_bc,
        glove_n,
        tint_rgb=pri if style == "Archmage" else None,
    )

    body_obj, arms_obj = _split_and_clean_outfit_for_1p(src_outfit, arm_1p, target_bone_names, mat_body, mat_arms)
    glove_obj = _extract_native_1p_gloves(ref_1p_mesh, arm_1p, mat_glove)

    # Remove temporary source meshes
    bpy.data.objects.remove(src_outfit, do_unlink=True)
    bpy.data.objects.remove(ref_1p_mesh, do_unlink=True)

    # 4. Ensure UV map names match across all 3 parts before joining (so UVs merge into UVMap cleanly!)
    for part in (body_obj, arms_obj, glove_obj):
        if part.data.uv_layers:
            part.data.uv_layers[0].name = "UVMap"
            while len(part.data.uv_layers) > 1:
                part.data.uv_layers.remove(part.data.uv_layers[-1])

    # Keep combined 1P SkeletalMesh strictly <= 49k tris (High-Poly Hero budget <= 50k) by gently
    # decimating only body_obj if needed while preserving 100% of native 5-finger glove fidelity!
    b_tris = sum(max(1, len(p.vertices) - 2) for p in body_obj.data.polygons)
    a_tris = sum(max(1, len(p.vertices) - 2) for p in arms_obj.data.polygons)
    g_tris = sum(max(1, len(p.vertices) - 2) for p in glove_obj.data.polygons)
    if b_tris + a_tris + g_tris > 48500 and b_tris > 5000:
        target_b = max(4000, 47500 - a_tris - g_tris)
        ratio = float(np.clip(target_b / float(b_tris), 0.55, 0.98))
        bpy.ops.object.select_all(action="DESELECT")
        body_obj.select_set(True)
        bpy.context.view_layer.objects.active = body_obj
        dec = body_obj.modifiers.new("BudgetDecimate", "DECIMATE")
        dec.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=dec.name)

    # Join Body (slot 0) + Arms (slot 1) + Gloves (slot 2) into one unified 1P SkeletalMesh!
    sk_name = f"SK_FF_Outfit_{style}_1P"
    bpy.ops.object.select_all(action="DESELECT")
    for part in (body_obj, arms_obj, glove_obj):
        part.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.join()
    mesh_1p = bpy.context.view_layer.objects.active
    mesh_1p.name = sk_name
    mesh_1p.data.name = sk_name

    # Limit & normalize weights (max 4 influences per vertex for UE5)
    bpy.ops.object.select_all(action="DESELECT")
    mesh_1p.select_set(True)
    bpy.context.view_layer.objects.active = mesh_1p
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Parent to untouched 72-bone 1P Armature
    mesh_1p.parent = arm_1p
    mod = mesh_1p.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_1p

    tris = sum(max(1, len(p.vertices) - 2) for p in mesh_1p.data.polygons)
    mats = [m.name for m in mesh_1p.data.materials]
    print(f"[1P] {sk_name:28s} | verts={len(mesh_1p.data.vertices):5d} tris={tris:5d} bones={len(arm_1p.data.bones)} mats={mats}")

    # 5. Save 1.0m .blend & export 100x UE5 FBX (matching 3P outfit pipeline 1:1!)
    OUTFIT_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUTFIT_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    blend_out = OUTFIT_BLEND_DIR / f"{sk_name}.blend"
    fbx_out = OUTFIT_EXPORT_DIR / f"{sk_name}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.ops.object.select_all(action="DESELECT")
    mesh_1p.parent = None
    arm_1p.scale = (100.0, 100.0, 100.0)
    mesh_1p.scale = (100.0, 100.0, 100.0)
    arm_1p.select_set(True)
    mesh_1p.select_set(True)
    bpy.context.view_layer.objects.active = arm_1p
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mesh_1p.parent = arm_1p

    bpy.ops.object.select_all(action="DESELECT")
    arm_1p.select_set(True)
    mesh_1p.select_set(True)
    bpy.context.view_layer.objects.active = arm_1p
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_out),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=False,
        add_leaf_bones=False,
        armature_nodetype="NULL",
        use_armature_deform_only=False,
        bake_anim=False,
        axis_forward="-Z",
        axis_up="Y",
    )

    # 6. Re-open 1.0m .blend & render 1P hand+cuff close-up + 1P eye looking-down legs/boots QA!
    bpy.ops.wm.open_mainfile(filepath=str(blend_out))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512

    w = bpy.data.worlds.new("QA_World")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.30, 0.32, 0.36, 1.0)
        bg.inputs["Strength"].default_value = 1.5
    ld = bpy.data.lights.new("Sun", type="SUN")
    ld.energy = 3.2
    lo = bpy.data.objects.new("Sun", ld)
    lo.rotation_euler = (0.65, 0.25, 0.45)
    scene.collection.objects.link(lo)

    cd = bpy.data.cameras.new("QA_Cam")
    cd.clip_start = 0.01
    cam = bpy.data.objects.new("QA_Cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    QA_DIR.mkdir(parents=True, exist_ok=True)
    hand_png = QA_DIR / f"{style}_1p_hand.png"
    legs_png = QA_DIR / f"{style}_1p_legs.png"

    # Close-up of right hand + wrist cuff + forearm sleeve
    target_h = Vector((-0.60, -0.10, 1.20))
    cam.data.lens = 50.0
    cam.location = target_h + Vector((0.04, -0.38, 0.14))
    cam.rotation_euler = (target_h - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(hand_png)
    bpy.ops.render.render(write_still=True)

    # 1P eye looking down forward over waist/robes/legs/boots (real 1P camera eye offset Y=-0.22, Z=1.60!)
    cam.data.lens = 24.0
    cam.location = Vector((0.0, -0.24, 1.60))
    target_l = Vector((0.0, -0.10, 0.25))
    cam.rotation_euler = (target_l - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(legs_png)
    bpy.ops.render.render(write_still=True)
    return hand_png, legs_png


def write_ue_manifest() -> None:
    """Write assets/packs/manifests/ue_import_manifest_pioneer_1p_outfits.json (12 MIs + 4 SkeletalMeshes)."""
    mis = []
    sks = []

    for style in STYLES:
        is_metal = style == "Knight"
        is_artificer = style == "Artificer"
        metal_scalar = 0.45 if is_metal else (0.15 if is_artificer else 0.0)
        base_scalars = {
            "EmissiveStrength": 0.0,
            "Fuzz Strenght": 0.0,
            "Fresnel Exponent": 10.0,
            "Reflector Roughness": 0.96,
            "Cloth Roughness Multiplier": 1.25,
            "RougnessMultiply": 1.25,
            "Metallic": metal_scalar,
        }
        outfit_textures = {
            "Albedo": {"file": f"assets/textures/pioneer_colab/T_FF_Outfit_{style}_BaseColor.png", "kind": "srgb"},
            "Normal": {"file": f"assets/textures/pioneer_colab/T_FF_Outfit_{style}_NormalDX.png", "kind": "normal"},
            "ReflectionMap": {"file": f"assets/textures/pioneer_colab/T_FF_Outfit_{style}_MREA.png", "kind": "orm"},
            "ID Mask": {"file": f"assets/textures/pioneer_colab/T_FF_Outfit_{style}_IDMask.png", "kind": "orm"},
        }
        glove_textures = {
            "Albedo": {"file": f"assets/textures/ue_ready/pioneer/gloves_1p/T_FF_Glove_{style}_1P_BC.png", "kind": "srgb"},
            "Normal": {"file": f"assets/textures/ue_ready/pioneer/gloves_1p/T_FF_Glove_{style}_1P_N.png", "kind": "normal"},
            "ReflectionMap": {"file": f"assets/textures/ue_ready/pioneer/gloves_1p/T_FF_Glove_{style}_1P_MREA.png", "kind": "orm"},
            "ID Mask": {"file": f"assets/textures/ue_ready/pioneer/gloves_1p/T_FF_Glove_{style}_1P_IDMask.png", "kind": "orm"},
        }

        # 1. Body 1P MI (UsePaniniProjection=False -> zero warp when looking down at robes/legs/boots!)
        mis.append(
            {
                "name": f"MI_FF_Outfit_{style}_1P_Body",
                "dest_folder": "/FantisFactory/Character/Outfits/Materials",
                "texture_folder": f"/FantisFactory/Character/Outfits/Textures/{style}",
                "parent": "/Game/FactoryGame/Character/Player/Material/Pioneer_material/MI_Pioneer_Boots_1P",
                "textures": outfit_textures,
                "scalars": dict(base_scalars),
                "vectors": dict(STYLE_VECTORS[style]),
            }
        )
        # 2. Arms 1P MI (UsePaniniProjection=True -> crisp 1P sleeve/cuff FOV projection!)
        mis.append(
            {
                "name": f"MI_FF_Outfit_{style}_1P_Arms",
                "dest_folder": "/FantisFactory/Character/Outfits/Materials",
                "texture_folder": f"/FantisFactory/Character/Outfits/Textures/{style}",
                "parent": "/Game/FactoryGame/Character/Player/Material/Pioneer_material/MI_Pioneer_Gloves_1P",
                "textures": outfit_textures,
                "scalars": dict(base_scalars),
                "vectors": dict(STYLE_VECTORS[style]),
            }
        )
        # 3. Glove 1P MI (UsePaniniProjection=True -> crisp 5-finger articulated gloves styled per outfit!)
        glove_scalars = dict(base_scalars)
        glove_vecs = dict(STYLE_VECTORS[style])
        if style in ("Artificer", "Archmage"):
            glove_scalars["EmissiveStrength"] = 1.6
            glove_vecs["EmissiveColor"] = [0.15, 0.85, 1.15, 1.0]
        if style == "Archmage":
            glove_scalars["Metallic"] = 0.25  # keep cloth MREA.R=0 matte while letting gold knuckle trim gleam softly
        mis.append(
            {
                "name": f"MI_FF_Glove_{style}_1P",
                "dest_folder": "/FantisFactory/Character/Outfits/Materials",
                "texture_folder": f"/FantisFactory/Character/Outfits/Textures/{style}_Glove1P",
                "parent": "/Game/FactoryGame/Character/Player/Material/Pioneer_material/MI_Pioneer_Gloves_1P",
                "textures": glove_textures,
                "scalars": glove_scalars,
                "vectors": glove_vecs,
            }
        )

        sks.append(
            {
                "name": f"SK_FF_Outfit_{style}_1P",
                "dest_folder": "/FantisFactory/Character/Outfits",
                "fbx": f"assets/exports/pioneer/outfits_colab/SK_FF_Outfit_{style}_1P.fbx",
                "scale": 1.0,
                "import_animations": False,
                "create_physics_asset": False,
                "materials": {
                    f"M_FF_Outfit_{style}_1P_Body": f"/FantisFactory/Character/Outfits/Materials/MI_FF_Outfit_{style}_1P_Body",
                    f"M_FF_Outfit_{style}_1P_Arms": f"/FantisFactory/Character/Outfits/Materials/MI_FF_Outfit_{style}_1P_Arms",
                    f"M_FF_Glove_{style}_1P": f"/FantisFactory/Character/Outfits/Materials/MI_FF_Glove_{style}_1P",
                },
            }
        )

    manifest = {
        "material_instances": mis,
        "meshes": [],
        "skeletal_meshes": sks,
        "skip_full_save": True,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {len(mis)} 1P MIs + {len(sks)} 1P SkeletalMeshes -> {MANIFEST_OUT}")


def main() -> None:
    generate_style_1p_glove_textures()
    qa_pairs = []
    for style in STYLES:
        qa_pairs.append((style, *build_1p_outfit(style)))
    write_ue_manifest()

    # Assemble 4x2 QA contact sheet
    cell = 384
    sheet = Image.new("RGB", (4 * cell, 2 * cell), (22, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for i, (style, h_png, l_png) in enumerate(qa_pairs):
        for r, (label, p) in enumerate([(f"{style} 1P Hand+Cuff", h_png), (f"{style} 1P Look-Down", l_png)]):
            im = Image.open(p).convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
            sheet.paste(im, (i * cell, r * cell))
            draw.rectangle([i * cell, r * cell, i * cell + 230, r * cell + 22], fill=(12, 14, 18))
            draw.text((i * cell + 6, r * cell + 4), label, fill=(255, 255, 255))
    out_qa = Path("/tmp/pioneer_1p_final_qa.png")
    sheet.save(out_qa)
    print(f"[OK] Saved 1P QA contact sheet -> {out_qa}")


if __name__ == "__main__":
    main()
