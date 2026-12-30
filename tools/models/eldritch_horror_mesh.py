#!/usr/bin/env python3
"""Rig, animate, export FBX, and render Cycles QA strips for SK_FF_EldritchHorror (Concept C: Star-Eater Mantle).

Run headlessly:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/eldritch_horror_mesh.py

Outputs:
  assets/blender/eldritch_horror/SK_FF_EldritchHorror.blend
  assets/exports/eldritch_horror/SK_FF_EldritchHorror.fbx
  assets/exports/eldritch_horror/A_FF_Eldritch_Emerge.fbx
  assets/exports/eldritch_horror/A_FF_Eldritch_Proclaim.fbx
  assets/exports/eldritch_horror/A_FF_Eldritch_Depart.fbx
  assets/exports/eldritch_horror/A_FF_Eldritch_PatrolGlide.fbx
  assets/exports/eldritch_horror/qa/QA_SK_FF_EldritchHorror.png
  assets/exports/eldritch_horror/qa/QA_SK_FF_EldritchHorror_Poses.png
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_GLB = REPO_ROOT / "assets" / "exports" / "eldritch_horror" / "raw" / "star_eater_mantle.glb"
TEX_DIR = REPO_ROOT / "assets" / "exports" / "eldritch_horror" / "textures"
OUT_DIR = REPO_ROOT / "assets" / "exports" / "eldritch_horror"
QA_DIR = OUT_DIR / "qa"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "eldritch_horror" / "SK_FF_EldritchHorror.blend"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_and_normalize_mesh() -> bpy.types.Object:
    bpy.ops.import_scene.gltf(filepath=str(RAW_GLB))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh objects imported from {RAW_GLB}")

    # Bake world transforms into each mesh and join into one clean object
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "SK_FF_EldritchHorror_Mesh"
    obj.data.name = "SK_FF_EldritchHorror_Mesh"

    # Unparent from any empty glTF nodes while preserving world transform
    world_mat = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = world_mat
    for o in list(bpy.data.objects):
        if o != obj:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Canonical orientation mapping (verified right-handed det=+1 from GLB probe):
    #   OldX (wingspan)  -> NewY (±Y left/right)
    #   OldY (back=+Y)   -> NewZ (+Z dorsal up, -Z ventral chest/eyes/claws)
    #   OldZ (head=+Z)   -> NewX (+X forward, -X tail tentacles)
    rot_m = Matrix((
        (0.0, 0.0, 1.0, 0.0),
        (1.0, 0.0, 0.0, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    obj.data.transform(rot_m)

    # Measure extents and normalize wingspan (Y) = 10.0 m (1000 cm in UE5), pivot centered at chest/torso
    coords = np.array([tuple(v.co) for v in obj.data.vertices], dtype=np.float64)
    mn = coords.min(axis=0)
    mx = coords.max(axis=0)
    ext = mx - mn
    scale = 10.0 / float(ext[1])
    center = np.array([(mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5])

    norm_m = Matrix.Scale(scale, 4) @ Matrix.Translation(Vector((-center[0], -center[1], -center[2])))
    obj.data.transform(norm_m)
    obj.data.update()

    # Smooth shading & verify normal consistency
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()

    coords2 = np.array([tuple(v.co) for v in obj.data.vertices], dtype=np.float64)
    mn2, mx2 = coords2.min(axis=0), coords2.max(axis=0)
    tri_count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(
        f"[EldritchMesh] Normalized {obj.name}: verts={len(obj.data.vertices)}, tris={tri_count}, "
        f"X=[{mn2[0]:.2f},{mx2[0]:.2f}], Y=[{mn2[1]:.2f},{mx2[1]:.2f}], Z=[{mn2[2]:.2f},{mx2[2]:.2f}]"
    )
    return obj


def setup_material(obj: bpy.types.Object) -> bpy.types.Material:
    mat = bpy.data.materials.new(name="MI_FF_EldritchHorror")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (650, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    def load_img(fname: str, colorspace: str) -> bpy.types.Image:
        img = bpy.data.images.load(str(TEX_DIR / fname), check_existing=True)
        img.colorspace_settings.name = colorspace
        return img

    # BaseColor
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = load_img("T_FF_EldritchHorror_BaseColor.png", "sRGB")
    t_bc.location = (-450, 320)

    # AOMasks (R=AO)
    t_ao = nt.nodes.new("ShaderNodeTexImage")
    t_ao.image = load_img("T_FF_EldritchHorror_AOMasks.png", "Non-Color")
    t_ao.location = (-450, 60)
    sep_ao = nt.nodes.new("ShaderNodeSeparateColor")
    sep_ao.location = (-160, 120)
    nt.links.new(t_ao.outputs["Color"], sep_ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.45
    mix_ao.location = (50, 280)
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(sep_ao.outputs["Red"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Refl (R=Metallic, G=Roughness, B=EmissiveMask)
    t_refl = nt.nodes.new("ShaderNodeTexImage")
    t_refl.image = load_img("T_FF_EldritchHorror_Refl.png", "Non-Color")
    t_refl.location = (-450, -220)
    sep_refl = nt.nodes.new("ShaderNodeSeparateColor")
    sep_refl.location = (-160, -180)
    nt.links.new(t_refl.outputs["Color"], sep_refl.inputs["Color"])
    nt.links.new(sep_refl.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_refl.outputs["Green"], bsdf.inputs["Roughness"])

    # Emissive preview matching MM_Creature (BaseColor * EmissiveMask * EmissiveIntensity)
    em_mul = nt.nodes.new("ShaderNodeVectorMath")
    em_mul.operation = "SCALE"
    em_mul.location = (50, -120)
    nt.links.new(t_bc.outputs["Color"], em_mul.inputs[0])
    nt.links.new(sep_refl.outputs["Blue"], em_mul.inputs["Scale"])
    nt.links.new(em_mul.outputs["Vector"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 4.5

    # NormalDX -> flip G for Blender OpenGL preview only (UE5 uses T_FF_EldritchHorror_NormalDX directly)
    t_n = nt.nodes.new("ShaderNodeTexImage")
    t_n.image = load_img("T_FF_EldritchHorror_NormalDX.png", "Non-Color")
    t_n.location = (-680, -480)
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-380, -480)
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-180, -500)
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (-10, -480)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (150, -480)
    nt.links.new(t_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat


def sample_centroid(coords: np.ndarray, mask: np.ndarray, fallback: tuple[float, float, float]) -> Vector:
    if np.any(mask):
        c = coords[mask].mean(axis=0)
        return Vector((float(c[0]), float(c[1]), float(c[2])))
    return Vector(fallback)


def build_armature(obj: bpy.types.Object) -> tuple[bpy.types.Object, dict[str, Matrix]]:
    coords = np.array([tuple(v.co) for v in obj.data.vertices], dtype=np.float64)

    arm_data = bpy.data.armatures.new("SK_FF_EldritchHorror_Skeleton")
    arm_obj = bpy.data.objects.new("FF_Eldritch_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_data.edit_bones

    def add_bone(name: str, head: Vector, tail: Vector, parent_name: str | None = None, connected: bool = False):
        b = ebones.new(name)
        b.head = head
        if (tail - head).length < 0.05:
            tail = head + Vector((0.15, 0.0, 0.0))
        b.tail = tail
        b.use_deform = True
        if parent_name:
            b.parent = ebones[parent_name]
            b.use_connect = connected
        b.align_roll(Vector((0.0, 0.0, 1.0)))
        return b

    # Measure torso centerline Z at key X positions
    def torso_pt(x_target: float, half_w: float = 0.25, y_max: float = 0.55) -> Vector:
        m = (np.abs(coords[:, 0] - x_target) <= half_w) & (np.abs(coords[:, 1]) <= y_max)
        c = sample_centroid(coords, m, (x_target, 0.0, 0.0))
        return Vector((x_target, 0.0, c.z))

    p_pelvis = torso_pt(-0.85, 0.25, 0.65)
    p_sp1 = torso_pt(-0.30, 0.22, 0.55)
    p_sp2 = torso_pt(0.25, 0.22, 0.55)
    p_chest = torso_pt(0.85, 0.22, 0.65)
    p_neck = torso_pt(1.38, 0.20, 0.55)
    p_head = torso_pt(1.88, 0.22, 0.55)
    p_crown = torso_pt(2.75, 0.28, 0.65)

    # Root & Spine
    add_bone("root", Vector((0.0, 0.0, 0.0)), Vector((0.35, 0.0, 0.0)), None, False)
    ebones["root"].use_deform = False
    add_bone("pelvis", p_pelvis, p_sp1, "root", False)
    add_bone("spine_01", p_sp1, p_sp2, "pelvis", True)
    add_bone("spine_02", p_sp2, p_chest, "spine_01", True)
    add_bone("chest", p_chest, p_neck, "spine_02", True)
    add_bone("neck", p_neck, p_head, "chest", True)
    add_bone("head", p_head, p_crown, "neck", True)
    add_bone("crown_tip", p_crown, p_crown + Vector((0.30, 0.0, 0.05)), "head", True)

    # Face / jaw tentacles (4 chains x 2 segments = 8 bones)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        for idx, y_off in ((1, 0.16), (2, 0.36)):
            h0 = Vector((1.55, sgn * y_off, p_head.z - 0.32))
            h1 = Vector((1.15, sgn * (y_off + 0.08), p_head.z - 0.55))
            h2 = Vector((0.75, sgn * (y_off + 0.16), p_head.z - 0.62))
            n1 = f"face_tent_{idx}_{side}_01"
            n2 = f"face_tent_{idx}_{side}_02"
            add_bone(n1, h0, h1, "head", False)
            add_bone(n2, h1, h2, n1, True)

    # Twin Crescent Wings (leading edge 6 bones + 3x2 trailing membrane bones per side = 24 bones)
    wing_ys = [0.68, 1.45, 2.28, 3.15, 4.02, 4.82]
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        lead_pts: list[Vector] = []
        trail_pts: list[Vector] = []
        for wy in wing_ys:
            y_val = sgn * wy
            m = (np.abs(coords[:, 1] - y_val) <= 0.28) & (coords[:, 0] > -0.35)
            if np.any(m):
                sub = coords[m]
                # Leading edge is top 20% of X in this Y band; trailing edge is bottom 20% of X
                x_hi = float(np.percentile(sub[:, 0], 85))
                x_lo = float(np.percentile(sub[:, 0], 12))
                z_mid = float(np.median(sub[:, 2]))
                lead_pts.append(Vector((x_hi - 0.08, y_val, z_mid)))
                trail_pts.append(Vector((x_lo + 0.06, y_val, z_mid)))
            else:
                lead_pts.append(Vector((1.05 - 0.08 * wy, y_val, 0.0)))
                trail_pts.append(Vector((0.20, y_val, 0.0)))

        add_bone(f"wing_clav_{side}", p_chest + Vector((0.10, sgn * 0.22, 0.05)), lead_pts[0], "chest", False)
        prev = f"wing_clav_{side}"
        for idx in range(len(lead_pts) - 1):
            bname = f"wing_0{idx + 1}_{side}"
            add_bone(bname, lead_pts[idx], lead_pts[idx + 1], prev, True)
            prev = bname
        # Wingtip extension
        tip_dir = (lead_pts[-1] - lead_pts[-2]).normalized()
        add_bone(f"wing_06_{side}", lead_pts[-1], lead_pts[-1] + tip_dir * 0.22, prev, True)

        # 3 trailing membrane chains attached to wing_01, wing_02, wing_03
        for m_idx, w_idx in enumerate((1, 2, 3), start=1):
            p_start = lead_pts[w_idx]
            p_end = trail_pts[w_idx]
            if (p_start - p_end).length < 0.25:
                p_end = p_start + Vector((-0.65, 0.0, 0.0))
            p_mid = p_start.lerp(p_end, 0.52)
            na = f"wing_mem{m_idx}_a_{side}"
            nb = f"wing_mem{m_idx}_b_{side}"
            add_bone(na, p_start, p_mid, f"wing_0{w_idx}_{side}", False)
            add_bone(nb, p_mid, p_end, na, True)

    # Ventral Grasping Clawed Forelimbs (4 bones per side = 8 bones)
    # In canonical space, arms extend from shoulder (~X=+0.65, |Y|=0.65) aft/outward toward claws (~X=-0.55, |Y|=1.35)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        # Sample forearm & hand centroids from actual arm region (below wing X, outside torso Y)
        arm_band = (coords[:, 0] >= -1.10) & (coords[:, 0] <= 0.65) & (coords[:, 1] * sgn >= 0.72) & (coords[:, 1] * sgn <= 1.85)
        p_sh = Vector((0.68, sgn * 0.56, p_chest.z - 0.14))
        p_el = sample_centroid(
            coords,
            arm_band & (coords[:, 0] >= 0.05) & (coords[:, 0] <= 0.55) & (coords[:, 1] * sgn <= 1.25),
            (0.28, sgn * 0.96, p_chest.z - 0.24),
        )
        p_wr = sample_centroid(
            coords,
            arm_band & (coords[:, 0] >= -0.45) & (coords[:, 0] <= 0.05) & (coords[:, 1] * sgn >= 1.00),
            (-0.22, sgn * 1.28, p_chest.z - 0.28),
        )
        p_cl = sample_centroid(
            coords,
            arm_band & (coords[:, 0] >= -1.05) & (coords[:, 0] <= -0.42) & (coords[:, 1] * sgn >= 1.05),
            (-0.78, sgn * 1.38, p_chest.z - 0.34),
        )
        add_bone(f"arm_clav_{side}", p_chest + Vector((-0.05, sgn * 0.24, -0.10)), p_sh, "chest", False)
        add_bone(f"arm_upper_{side}", p_sh, p_el, f"arm_clav_{side}", True)
        add_bone(f"arm_lower_{side}", p_el, p_wr, f"arm_upper_{side}", True)
        add_bone(f"hand_{side}", p_wr, p_cl, f"arm_lower_{side}", True)

    # 6 Posterior Comet-Tail Tentacles (6 chains x 5 segments = 30 bones)
    # Symmetric Y lanes spanning the actual posterior tentacle fan (X from -0.90 to -2.95)
    tent_x_slices = [-0.92, -1.35, -1.78, -2.22, -2.62, -2.96]
    tent_y_lanes = [
        (-1.85, -1.10, -1.35),
        (-1.10, -0.52, -0.78),
        (-0.52,  0.00, -0.25),
        ( 0.00,  0.52,  0.25),
        ( 0.52,  1.10,  0.78),
        ( 1.10,  1.85,  1.35),
    ]
    for t_idx, (y_lo, y_hi, y_fb) in enumerate(tent_y_lanes, start=1):
        pts: list[Vector] = []
        for s_idx, xv in enumerate(tent_x_slices):
            # Fan widens slightly with distance aft
            fan = 0.55 + 0.55 * (s_idx / (len(tent_x_slices) - 1))
            m = (
                (np.abs(coords[:, 0] - xv) <= 0.24)
                & (coords[:, 1] >= y_lo * fan)
                & (coords[:, 1] <= y_hi * fan)
            )
            pts.append(sample_centroid(coords, m, (xv, y_fb * fan, 0.08 * s_idx)))
        prev_b = "pelvis"
        for seg in range(len(pts) - 1):
            bname = f"tail_tent_{t_idx}_0{seg + 1}"
            add_bone(bname, pts[seg], pts[seg + 1], prev_b, connected=(seg > 0))
            prev_b = bname

    # Capture rest world 3x3 matrices for intuitive world-axis animation keying
    rest_mats: dict[str, Matrix] = {}
    for b in ebones:
        rest_mats[b.name] = b.matrix.to_3x3().copy()

    bpy.ops.object.mode_set(mode="OBJECT")
    deform_count = sum(1 for b in arm_data.bones if b.use_deform)
    print(f"[EldritchRig] Built armature with {len(arm_data.bones)} total bones ({deform_count} deform).")
    return arm_obj, rest_mats


def bind_and_repair_weights(obj: bpy.types.Object, arm_obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    heat_ok = True
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except RuntimeError as exc:
        print(f"[EldritchRig] WARNING: ARMATURE_AUTO raised {exc}; using distance fallback.")
        heat_ok = False
        bpy.ops.object.parent_set(type="ARMATURE_NAME")

    # Build deform bone segment table for repairing any zero-weight vertices (or full fallback)
    deform_bones = [b for b in arm_obj.data.bones if b.use_deform]
    seg_a = np.array([tuple(b.head_local) for b in deform_bones], dtype=np.float64)
    seg_b = np.array([tuple(b.tail_local) for b in deform_bones], dtype=np.float64)
    seg_ab = seg_b - seg_a
    seg_len2 = np.maximum(np.sum(seg_ab * seg_ab, axis=1), 1e-6)
    bone_names = [b.name for b in deform_bones]

    # Ensure every deform bone has a vertex group
    vg_map = {vg.name: vg for vg in obj.vertex_groups}
    for bn in bone_names:
        if bn not in vg_map:
            vg_map[bn] = obj.vertex_groups.new(name=bn)

    unweighted = []
    for v in obj.data.vertices:
        tot = sum(g.weight for g in v.groups)
        if tot < 1e-4 or not heat_ok:
            unweighted.append(v.index)

    if unweighted:
        print(f"[EldritchRig] Assigning smooth inverse-distance weights to {len(unweighted)} unweighted verts...")
        v_coords = np.array([tuple(obj.data.vertices[idx].co) for idx in unweighted], dtype=np.float64)
        # Process in chunks to keep RAM tiny
        chunk = 2048
        for start in range(0, len(unweighted), chunk):
            sub_idx = unweighted[start : start + chunk]
            pts = v_coords[start : start + chunk]  # (C, 3)
            # Distance from each point to each bone segment
            ap = pts[:, None, :] - seg_a[None, :, :]  # (C, B, 3)
            t = np.clip(np.sum(ap * seg_ab[None, :, :], axis=2) / seg_len2[None, :], 0.0, 1.0)
            proj = seg_a[None, :, :] + t[:, :, None] * seg_ab[None, :, :]
            dist2 = np.sum((pts[:, None, :] - proj) ** 2, axis=2)  # (C, B)
            # Pick 3 nearest deform bones
            nearest = np.argpartition(dist2, 3, axis=1)[:, :3]
            for row_i, v_idx in enumerate(sub_idx):
                b_ids = nearest[row_i]
                d2 = dist2[row_i, b_ids]
                w = 1.0 / np.power(np.maximum(d2, 1e-5), 1.5)
                w = w / np.sum(w)
                for bi, wi in zip(b_ids, w):
                    if wi > 0.01:
                        vg_map[bone_names[int(bi)]].add([v_idx], float(wi), "REPLACE")

    # Limit to max 4 bone influences per vertex (UE5 GPUSkin optimal) & normalize
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.35, repeat=2, expand=0.0)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    still_zero = sum(1 for v in obj.data.vertices if sum(g.weight for g in v.groups) < 1e-4)
    print(f"[EldritchRig] Weight audit complete: unweighted_verts={still_zero}/{len(obj.data.vertices)}")


def world_euler_to_bone_local_quat(rest_mat3: Matrix, wx_deg: float, wy_deg: float, wz_deg: float) -> Quaternion:
    """Convert intuitive creature-world XYZ Euler degrees into bone-local delta quaternion."""
    w_rot = Euler((math.radians(wx_deg), math.radians(wy_deg), math.radians(wz_deg)), "XYZ").to_matrix()
    local_m = rest_mat3.inverted() @ w_rot @ rest_mat3
    return local_m.to_quaternion()


def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def build_action(
    arm_obj: bpy.types.Object,
    rest_mats: dict[str, Matrix],
    name: str,
    num_frames: int,
    pose_fn,
) -> tuple[bpy.types.Action, int]:
    act = bpy.data.actions.new(name=name)
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # Keyframe every 2 frames (plus exact final frame) for silky 30fps playback & compact FBX
    frame_list = list(range(0, num_frames, 2))
    if frame_list[-1] != num_frames:
        frame_list.append(num_frames)

    for f in frame_list:
        u = f / float(num_frames)
        # Reset pose
        for pb in arm_obj.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

        pose_map, root_loc = pose_fn(u)
        if root_loc is not None:
            arm_obj.pose.bones["pelvis"].location = root_loc
            arm_obj.pose.bones["pelvis"].keyframe_insert("location", frame=f)

        for bname, (wx, wy, wz) in pose_map.items():
            if bname in arm_obj.pose.bones and bname in rest_mats:
                pb = arm_obj.pose.bones[bname]
                pb.rotation_quaternion = world_euler_to_bone_local_quat(rest_mats[bname], wx, wy, wz)
                pb.keyframe_insert("rotation_quaternion", frame=f)

    return act, num_frames


def eval_proclaim_pose(u: float) -> tuple[dict[str, tuple[float, float, float]], Vector]:
    """Menacing looming hover beneath the bleeding portal (seamless 6.0s loop)."""
    tau = 2.0 * math.pi * u
    p: dict[str, tuple[float, float, float]] = {}

    # Deep menacing hover breath & spine arch
    breath = math.sin(tau)
    p["pelvis"] = (0.0, -8.0 + 3.0 * breath, 0.0)
    p["spine_01"] = (0.0, -4.0 + 2.0 * math.sin(tau - 0.4), 0.0)
    p["spine_02"] = (0.0, -4.0 + 2.5 * math.sin(tau - 0.7), 0.0)
    p["chest"] = (0.0, -5.0 + 3.0 * math.sin(tau - 1.0), 0.0)
    p["neck"] = (0.0, 6.0 + 3.5 * math.sin(2.0 * tau), 2.5 * math.sin(tau))
    p["head"] = (0.0, 8.0 + 4.0 * math.sin(2.0 * tau - 0.5), 3.0 * math.cos(tau))

    # Face tentacles writhing ominously while speaking
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        for idx in (1, 2):
            ph = idx * 1.1 + (0.6 if sgn < 0 else 0.0)
            p[f"face_tent_{idx}_{side}_01"] = (6.0 * sgn * math.sin(2.0 * tau + ph), 12.0 * math.sin(tau + ph), 8.0 * sgn * math.cos(tau + ph))
            p[f"face_tent_{idx}_{side}_02"] = (8.0 * sgn * math.cos(2.0 * tau + ph), 16.0 * math.sin(2.0 * tau + ph - 0.7), 10.0 * sgn * math.sin(tau + ph))

    # Wide slow majestic hover wingbeats with outer-tip & membrane lag (balanced cumulative dihedral)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        p[f"wing_clav_{side}"] = (sgn * (2.0 + 4.5 * math.sin(tau)), 0.0, sgn * (-3.0 + 2.5 * math.cos(tau)))
        p[f"wing_01_{side}"] = (sgn * (3.0 + 7.5 * math.sin(tau - 0.25)), 0.0, sgn * (-2.0 + 3.0 * math.cos(tau - 0.25)))
        p[f"wing_02_{side}"] = (sgn * (2.0 + 8.5 * math.sin(tau - 0.65)), 0.0, sgn * (-1.5 + 2.0 * math.cos(tau - 0.65)))
        p[f"wing_03_{side}"] = (sgn * (1.0 + 9.5 * math.sin(tau - 1.05)), 0.0, 0.0)
        p[f"wing_04_{side}"] = (sgn * (11.0 * math.sin(tau - 1.45)), 0.0, 0.0)
        p[f"wing_05_{side}"] = (sgn * (10.0 * math.sin(tau - 1.85)), 0.0, 0.0)
        for m_idx in (1, 2, 3):
            lag = 0.8 + m_idx * 0.45
            p[f"wing_mem{m_idx}_a_{side}"] = (0.0, 10.0 * math.sin(tau - lag), 0.0)
            p[f"wing_mem{m_idx}_b_{side}"] = (0.0, 14.0 * math.sin(tau - lag - 0.55), 0.0)

        # Forelimbs spread imperiously downward & open
        p[f"arm_clav_{side}"] = (sgn * -8.0, 12.0 + 4.0 * breath, sgn * 8.0)
        p[f"arm_upper_{side}"] = (sgn * -14.0, 18.0 + 6.0 * math.sin(tau - 0.3), sgn * 12.0)
        p[f"arm_lower_{side}"] = (sgn * -8.0, 14.0 + 5.0 * math.sin(tau - 0.7), sgn * 8.0)
        p[f"hand_{side}"] = (0.0, 10.0 + 8.0 * math.sin(2.0 * tau), sgn * 5.0)

    # 6 sinuous undulating tail tentacles (traveling wave down each chain)
    for t_idx in range(1, 7):
        ph = t_idx * 1.05
        for seg in range(1, 6):
            amp = 7.0 + seg * 3.0
            lag = seg * 0.65
            p[f"tail_tent_{t_idx}_0{seg}"] = (
                0.0,
                amp * math.sin(tau - lag + ph),
                amp * 0.65 * math.cos(tau - lag + ph * 0.7),
            )

    return p, Vector((0.0, 0.0, 0.12 * math.sin(tau)))


def eval_patrol_glide_pose(u: float) -> tuple[dict[str, tuple[float, float, float]], Vector]:
    """Hypnotic slow 8.0s celestial manta-seraph wingbeat + glide cycle (seamless loop)."""
    tau = 2.0 * math.pi * u
    p: dict[str, tuple[float, float, float]] = {}

    heave = math.sin(tau)
    p["pelvis"] = (0.0, 2.0 + 3.5 * math.cos(tau), 0.0)
    p["spine_01"] = (0.0, 2.5 * math.cos(tau - 0.35), 0.0)
    p["spine_02"] = (0.0, 2.5 * math.cos(tau - 0.70), 0.0)
    p["chest"] = (0.0, -2.0 + 3.0 * math.cos(tau - 1.05), 0.0)
    p["neck"] = (0.0, 2.0 + 2.0 * math.sin(tau), 0.0)
    p["head"] = (0.0, 2.0 - 2.0 * math.sin(tau), 0.0)

    for side, sgn in (("L", 1.0), ("R", -1.0)):
        for idx in (1, 2):
            ph = idx * 0.9
            p[f"face_tent_{idx}_{side}_01"] = (0.0, -8.0 + 5.0 * math.sin(tau + ph), sgn * 4.0)
            p[f"face_tent_{idx}_{side}_02"] = (0.0, -10.0 + 7.0 * math.sin(tau + ph - 0.5), sgn * 5.0)

        # Deep graceful manta-ray / seraph wave traveling out along wing spars
        p[f"wing_clav_{side}"] = (sgn * (6.0 * math.sin(tau)), 0.0, sgn * (-4.0 + 3.0 * math.cos(tau)))
        p[f"wing_01_{side}"] = (sgn * (9.5 * math.sin(tau - 0.30)), 0.0, sgn * (-3.0 + 3.0 * math.cos(tau - 0.30)))
        p[f"wing_02_{side}"] = (sgn * (11.0 * math.sin(tau - 0.75)), 0.0, sgn * (-1.5 + 2.0 * math.cos(tau - 0.75)))
        p[f"wing_03_{side}"] = (sgn * (12.5 * math.sin(tau - 1.20)), 0.0, 0.0)
        p[f"wing_04_{side}"] = (sgn * (13.5 * math.sin(tau - 1.65)), 0.0, 0.0)
        p[f"wing_05_{side}"] = (sgn * (12.5 * math.sin(tau - 2.10)), 0.0, 0.0)
        for m_idx in (1, 2, 3):
            lag = 0.9 + m_idx * 0.50
            p[f"wing_mem{m_idx}_a_{side}"] = (0.0, 12.0 * math.sin(tau - lag), 0.0)
            p[f"wing_mem{m_idx}_b_{side}"] = (0.0, 16.0 * math.sin(tau - lag - 0.60), 0.0)

        # Forelimbs sleekly tucked back under chest during cruising flight
        p[f"arm_clav_{side}"] = (sgn * 12.0, -18.0, sgn * -14.0)
        p[f"arm_upper_{side}"] = (sgn * 10.0, -22.0, sgn * -12.0)
        p[f"arm_lower_{side}"] = (sgn * 6.0, -14.0, sgn * -6.0)
        p[f"hand_{side}"] = (0.0, -10.0, 0.0)

    # Silky streaming comet-tail wave
    for t_idx in range(1, 7):
        ph = t_idx * 0.85
        for seg in range(1, 6):
            amp = 5.5 + seg * 2.8
            lag = seg * 0.70
            p[f"tail_tent_{t_idx}_0{seg}"] = (
                0.0,
                amp * math.sin(tau - lag + ph),
                amp * 0.45 * math.cos(tau - lag + ph),
            )

    return p, Vector((0.0, 0.0, 0.22 * heave))


def lerp_pose_maps(
    a: dict[str, tuple[float, float, float]],
    b: dict[str, tuple[float, float, float]],
    t: float,
) -> dict[str, tuple[float, float, float]]:
    keys = set(a.keys()) | set(b.keys())
    out: dict[str, tuple[float, float, float]] = {}
    for k in keys:
        va = a.get(k, (0.0, 0.0, 0.0))
        vb = b.get(k, (0.0, 0.0, 0.0))
        out[k] = (
            va[0] + (vb[0] - va[0]) * t,
            va[1] + (vb[1] - va[1]) * t,
            va[2] + (vb[2] - va[2]) * t,
        )
    return out


def eval_emerge_pose(u: float) -> tuple[dict[str, tuple[float, float, float]], Vector]:
    """Crawling downward out of the sky portal rim: claws reach, grip, haul through, wings unfurl."""
    proclaim_0, _ = eval_proclaim_pose(0.0)
    # Coiled portal-grip starting pose
    coiled: dict[str, tuple[float, float, float]] = {
        "pelvis": (0.0, 22.0, 0.0),
        "spine_01": (0.0, 12.0, 0.0),
        "spine_02": (0.0, 10.0, 0.0),
        "chest": (0.0, 8.0, 0.0),
        "neck": (0.0, -14.0, 0.0),
        "head": (0.0, -16.0, 0.0),
    }
    # Haul pull cycle peaks around u=0.42
    pull = math.sin(min(1.0, u / 0.72) * math.pi)
    unfurl = smoothstep((u - 0.18) / 0.78)

    for side, sgn in (("L", 1.0), ("R", -1.0)):
        # Wings start folded tightly aft & tucked, then dramatically unfurl wide
        coiled[f"wing_clav_{side}"] = (sgn * -14.0, 0.0, sgn * -24.0)
        coiled[f"wing_01_{side}"] = (sgn * -12.0, 0.0, sgn * -16.0)
        coiled[f"wing_02_{side}"] = (sgn * -8.0, 0.0, sgn * -10.0)
        coiled[f"wing_03_{side}"] = (sgn * -5.0, 0.0, sgn * -6.0)
        coiled[f"wing_04_{side}"] = (sgn * -4.0, 0.0, 0.0)
        coiled[f"wing_05_{side}"] = (sgn * -3.0, 0.0, 0.0)
        for m_idx in (1, 2, 3):
            coiled[f"wing_mem{m_idx}_a_{side}"] = (0.0, -12.0, 0.0)
            coiled[f"wing_mem{m_idx}_b_{side}"] = (0.0, -16.0, 0.0)

        # Grasping claws reach far forward/wide to grip the golden arch, then haul back powerfully!
        coiled[f"arm_clav_{side}"] = (sgn * -18.0, 32.0 - 26.0 * pull, sgn * (28.0 - 20.0 * pull))
        coiled[f"arm_upper_{side}"] = (sgn * -24.0, 38.0 - 30.0 * pull, sgn * (24.0 - 18.0 * pull))
        coiled[f"arm_lower_{side}"] = (sgn * -12.0, 22.0 - 12.0 * pull, sgn * 14.0)
        coiled[f"hand_{side}"] = (0.0, 24.0 + 14.0 * pull, sgn * 8.0)

        for idx in (1, 2):
            coiled[f"face_tent_{idx}_{side}_01"] = (sgn * 6.0, 14.0 * math.sin(u * 4.0 * math.pi + idx), sgn * 8.0)
            coiled[f"face_tent_{idx}_{side}_02"] = (sgn * 10.0, 18.0 * math.cos(u * 4.0 * math.pi + idx), sgn * 10.0)

    for t_idx in range(1, 7):
        ph = t_idx * 1.0
        for seg in range(1, 6):
            coiled[f"tail_tent_{t_idx}_0{seg}"] = (
                0.0,
                -8.0 + (6.0 + seg * 2.5) * math.sin(u * 4.0 * math.pi - seg * 0.5 + ph),
                (5.0 + seg * 2.0) * math.cos(u * 3.0 * math.pi + ph),
            )

    blended = lerp_pose_maps(coiled, proclaim_0, unfurl)
    # Forward haul surge in pelvis local space
    return blended, Vector((0.0, 0.0, -0.35 * (1.0 - unfurl)))


def eval_depart_pose(u: float) -> tuple[dict[str, tuple[float, float, float]], Vector]:
    """Releases portal stance, colossal power wingbeat, pitches into seamless PatrolGlide."""
    proclaim_0, _ = eval_proclaim_pose(0.0)
    glide_0, _ = eval_patrol_glide_pose(0.0)
    base_blend = lerp_pose_maps(proclaim_0, glide_0, smoothstep(u))

    # Add huge dramatic upstroke (u~0.25) -> colossal downstroke (u~0.58)
    stroke = math.sin(u * 2.0 * math.pi) * math.sin(u * math.pi)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        for w_idx, mult in ((1, 11.0), (2, 13.0), (3, 14.5), (4, 13.5), (5, 11.0)):
            k = f"wing_0{w_idx}_{side}"
            vx, vy, vz = base_blend.get(k, (0.0, 0.0, 0.0))
            base_blend[k] = (vx + sgn * mult * stroke, vy, vz + sgn * (-6.0 * stroke))
    return base_blend, Vector((0.0, 0.0, -0.25 * stroke))


def export_fbx(objs: list[bpy.types.Object], path: Path, f_end: int, with_mesh: bool, bake_anim: bool) -> None:
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = max(f_end, 1)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        axis_forward="X",
        axis_up="Z",
        global_scale=1.0,
        apply_unit_scale=True,
        object_types={"ARMATURE", "MESH"} if with_mesh else {"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=bake_anim,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True,
        use_armature_deform_only=False,
        mesh_smooth_type="FACE",
    )


def setup_cycles_studio(scene: bpy.types.Scene) -> bpy.types.Object:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 675
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.042, 0.048, 0.062, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    light_specs = [
        ("QA_Key", (10.0, -9.0, 9.0), 4200.0, 5.0, (1.0, 0.94, 0.90)),
        ("QA_Fill", (-9.0, 10.0, -6.0), 1900.0, 6.0, (0.68, 0.78, 1.0)),
        ("QA_Rim", (-10.0, -4.0, 11.0), 3200.0, 5.0, (1.0, 0.55, 0.72)),
    ]
    for lname, loc, energy, sz, col in light_specs:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        direction = Vector((0.0, 0.0, 0.0)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(lo)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = 38.0
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def render_view(cam_o: bpy.types.Object, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float, out_path: Path) -> None:
    cam_o.data.lens = lens
    cam_o.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def stitch_2x2(panel_paths: list[tuple[str, Path]], out_path: Path) -> None:
    imgs = [Image.open(p).convert("RGB") for _, p in panel_paths]
    w, h = imgs[0].size
    canvas = Image.new("RGB", (w * 2, h * 2), (24, 27, 34))
    draw = ImageDraw.Draw(canvas)
    positions = [(0, 0), (w, 0), (0, h), (w, h)]
    for (label, _), im, (px, py) in zip(panel_paths, imgs, positions):
        canvas.paste(im, (px, py))
        draw.rectangle([px + 12, py + 12, px + 340, py + 44], fill=(16, 18, 24))
        draw.text((px + 22, py + 20), label, fill=(240, 224, 185))
    canvas.save(out_path, "PNG")
    print(f"[EldritchQA] Wrote 2x2 QA strip -> {out_path}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)

    clear_scene()
    bpy.context.scene.render.fps = 30
    mesh_obj = import_and_normalize_mesh()
    setup_material(mesh_obj)
    arm_obj, rest_mats = build_armature(mesh_obj)
    bind_and_repair_weights(mesh_obj, arm_obj)

    # Build all 4 animation actions
    clips = {
        "A_FF_Eldritch_Emerge": build_action(arm_obj, rest_mats, "A_FF_Eldritch_Emerge", 240, eval_emerge_pose),
        "A_FF_Eldritch_Proclaim": build_action(arm_obj, rest_mats, "A_FF_Eldritch_Proclaim", 180, eval_proclaim_pose),
        "A_FF_Eldritch_Depart": build_action(arm_obj, rest_mats, "A_FF_Eldritch_Depart", 180, eval_depart_pose),
        "A_FF_Eldritch_PatrolGlide": build_action(arm_obj, rest_mats, "A_FF_Eldritch_PatrolGlide", 240, eval_patrol_glide_pose),
    }

    # Reset bind pose & save .blend (before studio lights/camera so .blend stays clean, or keep studio in separate col)
    arm_obj.animation_data.action = None
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print(f"[EldritchMesh] Saved {BLEND_OUT}")

    # 1. Export SkeletalMesh FBX (clean bind pose)
    export_fbx([arm_obj, mesh_obj], OUT_DIR / "SK_FF_EldritchHorror.fbx", f_end=1, with_mesh=True, bake_anim=False)
    print(f"[EldritchMesh] Exported SK_FF_EldritchHorror.fbx")

    # 2. Export all 4 AnimSequence FBXs
    for clip_name, (act, f_end) in clips.items():
        arm_obj.animation_data.action = act
        bpy.context.view_layer.update()
        export_fbx([arm_obj], OUT_DIR / f"{clip_name}.fbx", f_end=f_end, with_mesh=False, bake_anim=True)
        print(f"[EldritchMesh] Exported {clip_name}.fbx ({f_end}f @ 30fps)")

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if "--skip-qa" in argv:
        print("[EldritchMesh] --skip-qa specified; skipping Cycles QA panel renders.")
        return

    # 3. Cycles PBR Look-Dev 4-Panel Bind QA Strip
    cam_o = setup_cycles_studio(bpy.context.scene)
    arm_obj.animation_data.action = None
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    bind_panels = [
        ("1. Front-3/4 Ventral (Ground View)", QA_DIR / "_tmp_b0.png", (7.5, -7.0, -5.8), (0.2, 0.0, -0.1), 36.0),
        ("2. Rear-3/4 Dorsal", QA_DIR / "_tmp_b1.png", (-8.5, 6.8, 5.5), (-0.2, 0.0, 0.0), 36.0),
        ("3. Dorsal Top-Down Wingspan (10m)", QA_DIR / "_tmp_b2.png", (0.2, 0.0, 13.5), (0.0, 0.0, 0.0), 36.0),
        ("4. Head, Crown & Eye Halo Close-Up", QA_DIR / "_tmp_b3.png", (5.2, -2.0, -2.2), (1.7, 0.0, -0.15), 55.0),
    ]
    for _, path, loc, tgt, lens in bind_panels:
        render_view(cam_o, loc, tgt, lens, path)
    stitch_2x2([(lbl, p) for lbl, p, *_ in bind_panels], QA_DIR / "QA_SK_FF_EldritchHorror.png")

    # 4. Cycles 4-Panel Posed Animation Strip (verify clean deformation across all 4 clips!)
    pose_panels = [
        ("1. Emerge (f100: Portal Rim Haul)", QA_DIR / "_tmp_p0.png", "A_FF_Eldritch_Emerge", 100),
        ("2. Proclaim (f90: Looming Speech)", QA_DIR / "_tmp_p1.png", "A_FF_Eldritch_Proclaim", 90),
        ("3. Depart (f85: Power Wingstroke)", QA_DIR / "_tmp_p2.png", "A_FF_Eldritch_Depart", 85),
        ("4. PatrolGlide (f60: Horizon Cruise)", QA_DIR / "_tmp_p3.png", "A_FF_Eldritch_PatrolGlide", 60),
    ]
    for _, path, clip_name, frame in pose_panels:
        act, _ = clips[clip_name]
        arm_obj.animation_data.action = act
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        render_view(cam_o, (9.8, -8.6, -5.8), (0.0, 0.0, 0.2), 34.0, path)
    stitch_2x2([(lbl, p) for lbl, p, *_ in pose_panels], QA_DIR / "QA_SK_FF_EldritchHorror_Poses.png")

    # Clean temp panel PNGs
    for p in QA_DIR.glob("_tmp_*.png"):
        p.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
