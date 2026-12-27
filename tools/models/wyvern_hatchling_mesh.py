#!/usr/bin/env python3
"""Mini Wyvern Hatchling (Flying Baby Crab replacement) Blender Export & Cycles QA.

Outputs in build/unity_wyverns/out/ (git-ignored: derived from licensed third-party art):
  SK_FF_WyvernHatchling.fbx          21,354-tri winged Mini Wyvern (~1.05m wingspan, centered at origin)
  A_FF_WyvernHatchling_Fly.fbx       Seamless wing-flap flight loop
  A_FF_WyvernHatchling_Glide.fbx     Swooping dive/glide loop
  A_FF_WyvernHatchling_Hover.fbx     Hovering/circling flap loop
  QA_WyvernHatchling.png             4-panel Cycles PBR QA (Normal Fly, Normal Glide, Elite Fly, Top/Rear)
"""
from __future__ import annotations

import math
import os
import bpy
import mathutils
import numpy as np
import io_scene_fbx.import_fbx as _ifbx

# Workaround for ProtoFactor Unity FBX blendshapes / missing armature_setup entries in Blender 5.x
_ifbx.blen_read_shapes = lambda *a, **k: {}


class _AS(dict):
    def __missing__(self, k):
        return (mathutils.Matrix(), None)


_orig_init = _ifbx.FbxImportHelperNode.__init__


def _patched_init(self, *a, **k):
    _orig_init(self, *a, **k)
    self.armature_setup = _AS()


_ifbx.FbxImportHelperNode.__init__ = _patched_init

PACK_DIR = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Fantasy Lizards Pack/Wyvern/FBX Files"
)
OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_wyverns/out"
os.makedirs(OUT, exist_ok=True)

# Raw SK_Wyvern is ~15.5m wingspan x 13.4m length; 0.068 -> ~1.05m wingspan x 0.91m length
TARGET_SCALE = 0.068


def build_pbr_material(mat_name: str, elite: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def add_img(filename: str, colorspace: str):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(OUT, filename), check_existing=True)
        node.image.colorspace_settings.name = colorspace
        return node

    bc_file = "T_FF_WyvernHatchling_Elite_BaseColor.png" if elite else "T_FF_WyvernHatchling_BaseColor.png"
    bc = add_img(bc_file, "sRGB")
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nm = add_img("T_FF_WyvernHatchling_NormalDX.png", "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    com = nt.nodes.new("ShaderNodeCombineColor")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(nm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], com.inputs["Red"])
    nt.links.new(sep.outputs["Green"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], com.inputs["Green"])
    nt.links.new(sep.outputs["Blue"], com.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0
    nt.links.new(com.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    orm = add_img("T_FF_WyvernHatchling_ORM.png", "Non-Color")
    osep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], osep.inputs["Color"])
    nt.links.new(osep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(osep.outputs["Blue"], bsdf.inputs["Metallic"])

    refl = add_img("T_FF_WyvernHatchling_Refl.png", "Non-Color")
    rsep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(refl.outputs["Color"], rsep.inputs["Color"])
    em_col = (1.0, 0.35, 0.08, 1.0) if elite else (1.0, 0.72, 0.18, 1.0)
    bsdf.inputs["Emission Color"].default_value = em_col
    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = 4.0
    nt.links.new(rsep.outputs["Blue"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def topo_bone_order(arm: bpy.types.Object) -> list[str]:
    order: list[str] = []
    visited: set[str] = set()

    def visit(b):
        if b.name in visited:
            return
        if b.parent is not None:
            visit(b.parent)
        visited.add(b.name)
        order.append(b.name)

    for b in arm.data.bones:
        visit(b)
    return order


def retarget_fbx_action_world_space(
    target_arm: bpy.types.Object,
    bone_order: list[str],
    fbx_path: str,
    world_offset: mathutils.Vector,
    yaw_rot: mathutils.Matrix,
    cm_scale: float = 100.0,
) -> list:
    before_objs = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=fbx_path, use_anim=True)
    new_objs = list(set(bpy.data.objects) - before_objs)
    src_arm = next(o for o in new_objs if o.type == "ARMATURE")

    # Scene is already in UE5 cm (scale_length=0.01), so Unity cm FBX imports at scale=1.0 -> multiply strictly by TARGET_SCALE!
    src_arm.scale = (TARGET_SCALE, TARGET_SCALE, TARGET_SCALE)
    bpy.context.view_layer.update()

    act = src_arm.animation_data.action if src_arm.animation_data else None
    assert act is not None, f"No action in {fbx_path}"
    f0 = int(round(act.frame_range[0]))
    f1 = int(round(act.frame_range[1]))

    for pb in target_arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    target_world_inv = target_arm.matrix_world.inverted()
    xform = mathutils.Matrix.Translation(world_offset) @ yaw_rot
    samples = []

    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()

        for pb in target_arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        for bn in bone_order:
            src_pb = src_arm.pose.bones.get(bn)
            if src_pb is None:
                continue
            dst_pb = target_arm.pose.bones[bn]
            m_world = xform @ src_arm.matrix_world @ src_pb.matrix
            # Strip inherited TARGET_SCALE from src_arm.matrix_world so bones stay strictly unit-scale (1,1,1)
            loc_w, rot_w, _sc_w = m_world.decompose()
            m_unit = mathutils.Matrix.Translation(loc_w) @ rot_w.to_matrix().to_4x4()
            dst_pb.matrix = target_world_inv @ m_unit
            dst_pb.scale = (1.0, 1.0, 1.0)
            bpy.context.view_layer.update()

        snap = {}
        for pb in target_arm.pose.bones:
            snap[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
        samples.append(snap)

    for obj in new_objs:
        bpy.data.objects.remove(obj, do_unlink=True)
    for a in list(set(bpy.data.actions) - before_actions):
        bpy.data.actions.remove(a)

    return samples


def build_clean_action(arm: bpy.types.Object, name: str, samples: list):
    act = bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for idx, snap in enumerate(samples):
        for pb in arm.pose.bones:
            loc, q, sc = snap[pb.name]
            pb.location = loc
            pb.rotation_quaternion = q
            pb.scale = sc
            pb.keyframe_insert("location", frame=idx)
            pb.keyframe_insert("rotation_quaternion", frame=idx)
            pb.keyframe_insert("scale", frame=idx)
    return act, len(samples) - 1


def export_fbx(objs, path: str, f_end: int, with_mesh: bool, bake_anim: bool) -> None:
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = max(f_end, 1)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path,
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


def render_qa_strip(scene, arm, body, mat_norm, mat_elite, baked) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.028, 0.032, 0.040, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    scene.world = world

    for name, loc, energy, size, color in (
        ("Key", (1.4, -1.6, 1.2), 110.0, 0.7, (1.0, 0.96, 0.90)),
        ("Fill", (-1.5, -1.0, 0.5), 45.0, 0.9, (0.80, 0.88, 1.0)),
        ("Rim", (-0.6, 1.5, 1.1), 75.0, 0.6, (1.0, 0.94, 0.86)),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(loc)
        lo.rotation_euler = (mathutils.Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    res = 448
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    specs = [
        (mat_norm,  baked["A_FF_WyvernHatchling_Fly"][0],   8,  (1.25, -1.25, 0.55), (0.0, 0.0, 0.0), 42),
        (mat_norm,  baked["A_FF_WyvernHatchling_Glide"][0], 20, (1.30, -1.10, 0.75), (0.0, 0.0, 0.0), 42),
        (mat_elite, baked["A_FF_WyvernHatchling_Fly"][0],   22, (1.25, -1.25, 0.45), (0.0, 0.0, 0.0), 42),
        (mat_elite, baked["A_FF_WyvernHatchling_Hover"][0], 14, (-1.20, 1.15, 0.85), (0.0, 0.0, 0.0), 42),
    ]
    panels = []
    tmp_files = []
    for i, (mat, act, frame, cam_pos, target, lens) in enumerate(specs):
        body.data.materials[0] = mat
        arm.animation_data.action = act
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        cam_data.lens = lens
        cam_obj.location = mathutils.Vector(cam_pos)
        cam_obj.rotation_euler = (mathutils.Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(OUT, f"_tmp_wh_{i}.png")
        tmp_files.append(p)
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p, check_existing=False)
        px = np.array(im.pixels[:], dtype=np.float32).reshape((res, res, 4))
        panels.append(px)
        bpy.data.images.remove(im)

    strip = np.concatenate(panels, axis=1)
    h, w, _ = strip.shape
    out_im = bpy.data.images.new("QA_Strip", width=w, height=h, alpha=True)
    out_im.pixels.foreach_set(strip.ravel())
    out_im.filepath_raw = os.path.join(OUT, "QA_WyvernHatchling.png")
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    for p in tmp_files:
        if os.path.exists(p):
            os.remove(p)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=os.path.join(PACK_DIR, "SK_Wyvern.FBX"), use_anim=False)

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH")
    body.matrix_parent_inverse = mathutils.Matrix.Identity(4)

    # Scale armature into native UE5 centimeter space (~105 cm wingspan) and rename off "Armature"
    # so Blender FBX exports strictly (1.0, 1.0, 1.0) bone scale on both mesh and animations!
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    arm.name = "FF_WyvernHatchling_Armature"
    body.name = "SK_FF_WyvernHatchling"
    arm.scale = (
        arm.scale.x * TARGET_SCALE * 100.0,
        arm.scale.y * TARGET_SCALE * 100.0,
        arm.scale.z * TARGET_SCALE * 100.0,
    )
    bpy.context.view_layer.update()

    # Check head bone direction vs pelvis so we align snout strictly toward +X (Blender +X -> UE +X with axis_forward="X")
    head_bone = next((b for b in arm.data.bones if "head" in b.name.lower()), None)
    pelvis_bone = next((b for b in arm.data.bones if "pelvis" in b.name.lower() or "spine" in b.name.lower()), arm.data.bones[0])
    head_world = arm.matrix_world @ head_bone.head_local
    pelvis_world = arm.matrix_world @ pelvis_bone.head_local
    fwd = (head_world - pelvis_world).xy
    cur_yaw = math.atan2(fwd.y, fwd.x)
    # Rotate so snout points along +X (yaw = 0)
    delta_yaw = -cur_yaw
    yaw_rot = mathutils.Matrix.Rotation(delta_yaw, 4, "Z")
    arm.matrix_world = yaw_rot @ arm.matrix_world
    bpy.context.view_layer.update()

    # Center bounding box cleanly at origin (0,0,0) for flying swarmer sphere collision alignment
    pts = [body.matrix_world @ mathutils.Vector(v) for v in body.bound_box]
    mn = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    world_offset = -center
    arm.location += world_offset
    bpy.context.view_layer.update()

    # Apply transforms cleanly to armature & mesh
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()

    pts2 = [body.matrix_world @ mathutils.Vector(v) for v in body.bound_box]
    sz = mathutils.Vector((
        max(p.x for p in pts2) - min(p.x for p in pts2),
        max(p.y for p in pts2) - min(p.y for p in pts2),
        max(p.z for p in pts2) - min(p.z for p in pts2),
    ))
    head_after = arm.matrix_world @ head_bone.head_local
    pelvis_after = arm.matrix_world @ pelvis_bone.head_local
    print(f"[WyvernHatchling] Final size=({sz.x:.2f}x{sz.y:.2f}x{sz.z:.2f}m), fwd_vec=({head_after.x-pelvis_after.x:.3f}, {head_after.y-pelvis_after.y:.3f})")

    # Material
    mat_norm = build_pbr_material("MI_FF_WyvernHatchling", elite=False)
    mat_elite = build_pbr_material("MI_FF_WyvernHatchling_Elite", elite=True)
    body.data.materials.clear()
    body.data.materials.append(mat_norm)

    bone_order = topo_bone_order(arm)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    # Export rest-pose skeletal mesh FBX first
    export_fbx([arm, body], os.path.join(OUT, "SK_FF_WyvernHatchling.fbx"), 1, with_mesh=True, bake_anim=False)

    # Retarget & export 3 flight animations (cm-native 1.0 bone scale)
    clips = [
        ("A_FF_WyvernHatchling_Fly",   "Wyvern@Fly.FBX"),
        ("A_FF_WyvernHatchling_Glide", "Wyvern@Glide.FBX"),
        ("A_FF_WyvernHatchling_Hover", "Wyvern@FlyStationary.FBX"),
    ]
    baked = {}
    for cname, fn in clips:
        samples = retarget_fbx_action_world_space(arm, bone_order, os.path.join(PACK_DIR, fn), world_offset, yaw_rot, cm_scale=100.0)
        act, f_end = build_clean_action(arm, cname, samples)
        baked[cname] = (act, f_end)
        export_fbx([arm], os.path.join(OUT, f"{cname}.fbx"), f_end, with_mesh=False, bake_anim=True)
        print(f"[WyvernHatchling] Exported {cname}: {f_end}f ({f_end / 30.0:.2f}s)")

    print("[WyvernHatchling] Exported cm-native SK_FF_WyvernHatchling + 3 animations (1.0 bone scale).")


if __name__ == "__main__":
    main()
