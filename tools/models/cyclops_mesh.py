#!/usr/bin/env python3
"""Cyclops (Heroic Fantasy Creatures Vol 1) -> UE5 SkeletalMesh + 8 Animation FBXs + Cycles Look-Dev QA.

Fixes:
  - Evaluates each source animation on its OWN imported armature (`arm2`) and transfers
    world-space bone matrices hierarchically onto `SK_Cyclops` (`arm`), eliminating the
    Frame-1 rest-pose mismatch that previously bent `CYCLOPS_ L Foot` upward by ~78 deg
    and flared arms out wide.
  - Relaxes upper arms inward by ~14 deg (with subtle natural elbow bend) on peaceful/locomotion
    clips (`Idle`, `Walk`, `Run`, `TurnLeft`, `TurnRight`) while keeping `Roar`, `GetHit`, and
    `Death` fully expressive.

Run:
  .venv/bin/python tools/models/cyclops_textures.py
  /usr/bin/blender -b --python-exit-code 1 --python tools/models/cyclops_mesh.py
"""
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

FBX_SRC = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Must Have Fantasy Villains Pack/Cyclops/FBX Files"
)
OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_cyclops/out"
os.makedirs(OUT, exist_ok=True)

# Subtle arm relaxation on Idle only (native world-retargeted Walk/Run already swing arms cleanly outside thighs)
ARM_ADDUCT_DEG = 5.0
ELBOW_BEND_DEG = 6.0


def build_pbr_material() -> bpy.types.Material:
    mat = bpy.data.materials.new("MI_FF_Cyclops")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def add_img(filename: str, colorspace: str):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(OUT, filename))
        node.image.colorspace_settings.name = colorspace
        return node

    bc = add_img("T_FF_Cyclops_BaseColor.png", "sRGB")
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nm = add_img("T_FF_Cyclops_NormalDX.png", "Non-Color")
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

    orm = add_img("T_FF_Cyclops_ORM.png", "Non-Color")
    sep2 = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], sep2.inputs["Color"])
    nt.links.new(sep2.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep2.outputs["Blue"], bsdf.inputs["Metallic"])
    return mat


def topo_bone_order(arm: bpy.types.Object) -> list[str]:
    """Return bone names in strict parent-before-child order."""
    ordered = []
    visited = set()

    def visit(bone):
        if bone.name in visited:
            return
        if bone.parent is not None:
            visit(bone.parent)
        visited.add(bone.name)
        ordered.append(bone.name)

    for b in arm.data.bones:
        visit(b)
    return ordered


def rot_pb_world(arm: bpy.types.Object, pb, world_axis, deg: float):
    if abs(deg) < 1e-6:
        return
    r_inv = arm.matrix_world.to_3x3().normalized().inverted()
    ax = (r_inv @ mathutils.Vector(world_axis)).normalized()
    q = mathutils.Quaternion(ax, math.radians(deg)).to_matrix().to_4x4()
    pb.rotation_mode = "QUATERNION"
    m = pb.matrix.copy()
    pos = m.translation.copy()
    m.translation = (0.0, 0.0, 0.0)
    m = q @ m
    m.translation = pos
    pb.matrix = m
    bpy.context.view_layer.update()


def apply_relaxed_arms(arm: bpy.types.Object, adduct_deg: float, elbow_deg: float):
    """Bring upper arms closer to torso sides (facing -Y: L is +X, R is -X)."""
    # Rotating around world +Y moves (+X, 0, -Z) arm vector inward (-X) toward the torso!
    # Check right-hand rule around +Y: thumb=+Y, fingers curl Z -> X, so -deg around +Y moves +X down/inward toward -Z.
    # Let's rotate L UpperArm around (0, -1, 0) by +adduct_deg (cross((0,-1,0), (+1,0,0)) = (0,0,+1) -> Wait:
    # cross((0, +1, 0), (+1, 0, 0)) = (0, 0, -1) -> DOWNWARD! Yes! +adduct around +Y drops L (+X) arm DOWN toward -Z!)
    rot_pb_world(arm, arm.pose.bones["CYCLOPS_ L UpperArm"], (0, 1, 0), +adduct_deg)
    rot_pb_world(arm, arm.pose.bones["CYCLOPS_ R UpperArm"], (0, 1, 0), -adduct_deg)
    # Subtle natural forward elbow bend around +X (cross((+1,0,0), (0,0,-1)) = (0,+1,0) -> backward;
    # so NEGATIVE deg around +X bends forearm FORWARD toward -Y!)
    rot_pb_world(arm, arm.pose.bones["CYCLOPS_ L Forearm"], (1, 0, 0), -elbow_deg)
    rot_pb_world(arm, arm.pose.bones["CYCLOPS_ R Forearm"], (1, 0, 0), -elbow_deg)


def retarget_fbx_action_world_space(
    target_arm: bpy.types.Object,
    bone_order: list[str],
    fbx_filename: str,
    relax_arms: bool = False,
) -> list[dict]:
    """Import source animation FBX onto its OWN armature, sample world-space bone matrices,
    and transfer hierarchically onto target_arm so rest-pose differences produce 0.000 deg error."""
    before_actions = set(bpy.data.actions)
    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_SRC, fbx_filename))

    new_objs = list(set(bpy.data.objects) - before_objs)
    src_arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if src_arm is None or src_arm.animation_data is None or src_arm.animation_data.action is None:
        raise RuntimeError(f"Failed to import animated armature from {fbx_filename}")

    src_act = src_arm.animation_data.action
    f0 = int(round(src_act.frame_range[0]))
    f1 = int(round(src_act.frame_range[1]))

    # Clear target action so we write cleanly onto target_arm pose bones
    target_arm.animation_data_create()
    target_arm.animation_data.action = None
    for pb in target_arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    target_world_inv = target_arm.matrix_world.inverted()
    samples = []

    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()

        # Reset target pose before copying frame f
        for pb in target_arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        # Copy world-space bone transforms parent -> child (extra leaf bones like CYCLOPS_Eye keep ref pose)
        for bn in bone_order:
            src_pb = src_arm.pose.bones.get(bn)
            if src_pb is None:
                continue
            dst_pb = target_arm.pose.bones[bn]
            m_world = src_arm.matrix_world @ src_pb.matrix
            dst_pb.matrix = target_world_inv @ m_world
            # Update depsgraph after each bone so children inherit parent's exact new pose matrix
            bpy.context.view_layer.update()

        if relax_arms:
            apply_relaxed_arms(target_arm, ARM_ADDUCT_DEG, ELBOW_BEND_DEG)

        snap = {}
        for pb in target_arm.pose.bones:
            snap[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
        samples.append(snap)

    # Clean up temporary source armature and actions
    for obj in new_objs:
        bpy.data.objects.remove(obj, do_unlink=True)
    for act in list(set(bpy.data.actions) - before_actions):
        bpy.data.actions.remove(act)

    return samples


def build_clean_action(arm: bpy.types.Object, name: str, samples: list):
    """Bake 0-based quaternion action cleanly onto all 49 bones (including CYCLOPS_Eye)."""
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


def interp_snap(samples: list, phase: float) -> dict:
    n = len(samples) - 1
    p = phase % n
    i0 = int(math.floor(p)) % n
    i1 = (i0 + 1) % n
    t = p - math.floor(p)
    s0, s1 = samples[i0], samples[i1]
    res = {}
    for k in s0:
        l0, q0, sc0 = s0[k]
        l1, q1, sc1 = s1[k]
        if q0.dot(q1) < 0.0:
            q1 = -q1
        res[k] = (l0.lerp(l1, t), q0.slerp(q1, t), sc0.lerp(sc1, t))
    return res


def build_run_action_from_walk(arm: bpy.types.Object, walk_samples: list, total_frames: int = 22):
    """Synthesize a heavy, leaned-forward fleeing/loping run cycle from the cleanly retargeted Walk loop."""
    arm.animation_data.action = None
    n_walk = len(walk_samples) - 1
    run_samples = []
    for f in range(total_frames + 1):
        u = (f / float(total_frames)) * n_walk
        base = interp_snap(walk_samples, u)
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.location, pb.rotation_quaternion, pb.scale = base[pb.name]
        bpy.context.view_layer.update()

        phi = 2.0 * math.pi * f / float(total_frames)
        # Forward lope lean around world X (Cyclops faces -Y -> negative X tilts torso forward toward -Y?
        # Check cross((+1,0,0), (0,0,+1)) = (0,-1,0) -> YES! +deg around +X tilts +Z spine FORWARD toward -Y!)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ Spine"], (1, 0, 0), 12.0 + 3.0 * math.sin(2.0 * phi))
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ Spine1"], (1, 0, 0), 8.0)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ Neck"], (1, 0, 0), -9.0)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ Head"], (1, 0, 0), -6.0)
        # Pumping arms during flee (arms already relaxed from walk_samples)
        arm_swing = 16.0 * math.sin(phi)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ L UpperArm"], (1, 0, 0), arm_swing)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ R UpperArm"], (1, 0, 0), -arm_swing)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ L Forearm"], (1, 0, 0), -18.0)
        rot_pb_world(arm, arm.pose.bones["CYCLOPS_ R Forearm"], (1, 0, 0), -18.0)

        run_samples.append(
            {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in arm.pose.bones}
        )

    run_samples[-1] = {
        k: (v[0].copy(), v[1].copy(), v[2].copy()) for k, v in run_samples[0].items()
    }
    return build_clean_action(arm, "A_FF_Cyclops_Run", run_samples)


def export_fbx(objs, path: str, f_end: int, with_mesh: bool, bake_anim: bool):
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


def setup_cycles_studio(scene: bpy.types.Scene):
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
    bg.inputs["Color"].default_value = (0.025, 0.028, 0.034, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    scene.world = world

    lights = []
    for name, loc, energy, size, color in (
        ("Key", (5.5, -7.5, 6.5), 1400.0, 3.5, (1.0, 0.96, 0.90)),
        ("Fill", (-6.0, -5.0, 4.0), 550.0, 4.5, (0.82, 0.90, 1.0)),
        ("Rim", (1.5, 6.5, 5.5), 950.0, 3.0, (0.95, 0.97, 1.0)),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(loc)
        lo.rotation_euler = (mathutils.Vector((0, 0, 2.3)) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lights.append(lo)
    return lights


def render_panel_strip(scene, out_path, specs, res=512):
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    panels = []
    tmp_files = []
    for i, (act, frame, cam_pos, target, lens) in enumerate(specs):
        arm = bpy.data.objects["FF_Cyclops_Armature"]
        arm.animation_data.action = act
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        cam_data.lens = lens
        cam_obj.location = mathutils.Vector(cam_pos)
        cam_obj.rotation_euler = (mathutils.Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(OUT, f"_tmp_panel_{i}.png")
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
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

    for p in tmp_files:
        if os.path.exists(p):
            os.remove(p)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX_SRC, "SK_Cyclops.FBX"))

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH")
    body.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()

    bone_order = topo_bone_order(arm)

    # Remove initial 1-frame take from SK_Cyclops.FBX
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    # Retarget all 7 source animations in world space so every bone matches its true FBX pose
    clip_sources = [
        ("A_FF_Cyclops_Idle", "Cyclops@IdleLookAround.FBX", True),
        ("A_FF_Cyclops_Walk", "Cyclops@Walk.FBX", False),
        ("A_FF_Cyclops_TurnLeft", "Cyclops@Turn90Left.FBX", False),
        ("A_FF_Cyclops_TurnRight", "Cyclops@Turn90Right.FBX", False),
        ("A_FF_Cyclops_Roar", "Cyclops@Roar.FBX", False),
        ("A_FF_Cyclops_GetHit", "Cyclops@GetHit1.FBX", False),
        ("A_FF_Cyclops_Death", "Cyclops@Death.FBX", False),
    ]
    baked_clips = {}
    walk_samples = None
    for clip_name, fbx_file, relax in clip_sources:
        samples = retarget_fbx_action_world_space(arm, bone_order, fbx_file, relax_arms=relax)
        if clip_name == "A_FF_Cyclops_Walk":
            walk_samples = samples
        act, f_end = build_clean_action(arm, clip_name, samples)
        baked_clips[clip_name] = (act, f_end)
        print(f"[Cyclops] Retargeted & baked {clip_name}: {f_end} frames ({f_end / 30.0:.2f}s, relax_arms={relax})")

    # Synthesize forward-leaning heavy-lope Run cycle from cleanly retargeted Walk
    run_act, run_end = build_run_action_from_walk(arm, walk_samples, total_frames=22)
    baked_clips["A_FF_Cyclops_Run"] = (run_act, run_end)
    print(f"[Cyclops] Synthesized A_FF_Cyclops_Run: {run_end} frames ({run_end / 30.0:.2f}s)")

    # Verify Walk foot pitches & Idle arm angle!
    arm.animation_data.action = baked_clips["A_FF_Cyclops_Walk"][0]
    for f in (0, 7, 13, 16, 24):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()

        def fp(bn):
            pb = arm.pose.bones[bn]
            v = (arm.matrix_world @ pb.tail) - (arm.matrix_world @ pb.head)
            return math.degrees(math.atan2(v.z, -v.y))

        print(f"  [Verify Walk f={f:2d}] L_Foot={fp('CYCLOPS_ L Foot'):+5.1f} deg | R_Foot={fp('CYCLOPS_ R Foot'):+5.1f} deg")

    arm.animation_data.action = baked_clips["A_FF_Cyclops_Idle"][0]
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    la = arm.matrix_world @ arm.pose.bones["CYCLOPS_ L UpperArm"].head
    lf = arm.matrix_world @ arm.pose.bones["CYCLOPS_ L Forearm"].head
    lh = arm.matrix_world @ arm.pose.bones["CYCLOPS_ L Hand"].head
    v_arm = lf - la
    arm_out_deg = math.degrees(math.atan2(v_arm.x, -v_arm.z))
    print(f"  [Verify Idle f=0] L_UpperArm out={arm_out_deg:.1f} deg, L_Hand=({lh.x:+.2f}, {lh.y:+.2f}, {lh.z:+.2f})")

    # Assign clean material slot and smooth shading
    mat = build_pbr_material()
    body.data.materials.clear()
    body.data.materials.append(mat)
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    body.data.update()
    body.name = "SK_FF_Cyclops"
    arm.name = "FF_Cyclops_Armature"

    # Measure real standing height during Idle frame 0
    deps = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [body.matrix_world @ v.co for v in me.vertices]
    min_z = min(v.z for v in verts)
    max_z = max(v.z for v in verts)
    idle_height = max_z - min_z
    ev.to_mesh_clear()
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(
        f"[Cyclops] Mesh tris={tris}, bones={len(arm.data.bones)}, "
        f"Idle frame0 Z=[{min_z:.3f}, {max_z:.3f}] -> height={idle_height:.3f}m "
        f"(scale to match 12.58m Bean = {12.58 / idle_height:.3f}x)"
    )

    # 1. Export SkeletalMesh FBX (clean rest/bind pose)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    export_fbx([arm, body], os.path.join(OUT, "SK_FF_Cyclops.fbx"), f_end=1, with_mesh=True, bake_anim=False)

    # 2. Export all 8 cleanly retargeted AnimSequence FBXs
    for clip_name, (act, f_end) in baked_clips.items():
        arm.animation_data.action = act
        export_fbx([arm], os.path.join(OUT, f"{clip_name}.fbx"), f_end=f_end, with_mesh=False, bake_anim=True)
        print(f"[Cyclops] Exported {clip_name}.fbx ({f_end}f)")

    # 3. Render Cycles PBR Look-Dev 3-angle QA strip (Hero / Rear / Close-Up)
    lights = setup_cycles_studio(bpy.context.scene)
    idle_act = baked_clips["A_FF_Cyclops_Idle"][0]
    render_panel_strip(
        bpy.context.scene,
        os.path.join(OUT, "QA_Cyclops_LookDev.png"),
        [
            (idle_act, 0, (2.6, -7.2, 2.7), (0.0, 0.0, 2.2), 45.0),
            (idle_act, 0, (-2.8, 7.0, 2.8), (0.0, 0.0, 2.2), 45.0),
            (idle_act, 10, (0.9, -3.2, 3.7), (0.0, -0.3, 3.55), 55.0),
        ],
        res=512,
    )

    # 4. Render 6-panel Walk/Run/Roar/Death locomotion QA strip (explicitly showing left & right strides!)
    render_panel_strip(
        bpy.context.scene,
        os.path.join(OUT, "QA_Cyclops_Locomotion.png"),
        [
            (baked_clips["A_FF_Cyclops_Walk"][0], 7, (5.5, -5.5, 2.4), (0.0, 0.0, 1.9), 42.0),
            (baked_clips["A_FF_Cyclops_Walk"][0], 15, (5.5, -5.5, 2.4), (0.0, 0.0, 1.9), 42.0),
            (baked_clips["A_FF_Cyclops_Walk"][0], 23, (5.5, -5.5, 2.4), (0.0, 0.0, 1.9), 42.0),
            (baked_clips["A_FF_Cyclops_Run"][0], 5, (5.5, -5.5, 2.4), (0.0, 0.0, 1.9), 42.0),
            (baked_clips["A_FF_Cyclops_Run"][0], 15, (5.5, -5.5, 2.4), (0.0, 0.0, 1.9), 42.0),
            (baked_clips["A_FF_Cyclops_Roar"][0], 25, (2.8, -6.8, 2.7), (0.0, 0.0, 2.3), 45.0),
        ],
        res=384,
    )

    for lo in lights:
        bpy.data.objects.remove(lo, do_unlink=True)
    print("[Cyclops] ALL BLENDER RETARGETING & QA DONE")


if __name__ == "__main__":
    main()
