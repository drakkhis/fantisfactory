# blender -b --python-exit-code 1 --python tools/models/dragon_mesh.py
"""Phase 3c: Mountain Dragon -> continuous, smooth, body-height-centered flapping loops.

Outputs in build/unity_dragons/out/ (git-ignored, licensed third-party source):
  SK_FF_Dragon.fbx            12k-tri skinned adult + A_FF_Dragon_FlightCycle (6.00s @ 30fps)
  SK_FF_DragonHatchling.fbx   3k-tri skinned hatchling + A_FF_Hatchling_FlightCycle (5.20s @ 30fps)
  QA_Flight_Strip.png         6-panel front-3/4 contact strip across 1 wingbeat
  QA_Flight_Front.png         6-panel dead-front ortho contact strip across 1 wingbeat
"""
import glob
import math
import os
import bpy
import mathutils
import numpy as np
import io_scene_fbx.import_fbx as _ifbx

_ifbx.blen_read_shapes = lambda *a, **k: {}


class _AS(dict):
    def __missing__(self, k):
        return (mathutils.Matrix(), None)


_oi = _ifbx.FbxImportHelperNode.__init__


def _ni(self, *a, **k):
    _oi(self, *a, **k)
    self.armature_setup = _AS()


_ifbx.FbxImportHelperNode.__init__ = _ni

ROOT = '/mnt/Workspace/Antigravity/fantisfactory/build/unity_dragons'
FBX = glob.glob(f'{ROOT}/hfc1/Assets/*/Fantasy Lizards Pack/Mountain Dragon/FBX Files')[0]
OUT = f'{ROOT}/out'
ADULT_TRIS, HATCH_TRIS = 12000, 3000
WING_BASE_DROP_DEG = 33.2  # Lowers +33.2 deg rest/glide wing dihedral to horizontal at body height (Z~2.85m)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=f'{FBX}/SK_MountainDragon.FBX')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = next(o for o in bpy.data.objects if o.type == 'MESH')
body.matrix_parent_inverse = mathutils.Matrix.Identity(4)


def import_action(fbx_file, name):
    before = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=f'{FBX}/{fbx_file}')
    act = max([a for a in bpy.data.actions if a not in before], key=lambda a: a.frame_range[1] - a.frame_range[0])
    act.name = name
    for o in [o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not arm]:
        bpy.data.objects.remove(o, do_unlink=True)
    return act


act_glide = import_action('MountainDragon@Glide.FBX', 'src_glide')
for a in list(bpy.data.actions):
    if a is not act_glide:
        bpy.data.actions.remove(a)

R_arm = arm.matrix_world.to_3x3().normalized()
R_arm_inv = R_arm.inverted()
arm_inv_3x3 = arm.matrix_world.inverted().to_3x3()


def rot_pb_world(pb, world_axis, deg):
    if abs(deg) < 1e-6:
        return
    ax = (R_arm_inv @ mathutils.Vector(world_axis)).normalized()
    q = mathutils.Quaternion(ax, math.radians(deg)).to_matrix().to_4x4()
    pb.rotation_mode = 'QUATERNION'
    m = pb.matrix.copy()
    pos = m.translation.copy()
    m.translation = (0.0, 0.0, 0.0)
    m = q @ m
    m.translation = pos
    pb.matrix = m
    bpy.context.view_layer.update()


def rot_limb_bones_world(bone_substr, world_axis, deg):
    for pb in arm.pose.bones:
        if 'Wing' in pb.name:
            continue  # Never twist MountainDragon_Wing*_Hand when sweeping legs/claws
        if bone_substr in pb.name:
            rot_pb_world(pb, world_axis, deg)


orig_modes = {pb.name: pb.rotation_mode for pb in arm.pose.bones}


def sample_action(act, frames):
    # Pass 1: sample untouched action frames with original rotation_mode so FBX fcurves evaluate cleanly.
    for pb in arm.pose.bones:
        pb.rotation_mode = orig_modes[pb.name]
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    arm.animation_data_create()
    arm.animation_data.action = act
    raw = []
    for f in frames:
        bpy.context.scene.frame_set(int(round(f)))
        snap = {}
        for pb in arm.pose.bones:
            q = pb.rotation_quaternion.copy() if pb.rotation_mode == 'QUATERNION' else pb.rotation_euler.to_quaternion()
            snap[pb.name] = (pb.location.copy(), q, pb.scale.copy())
        raw.append(snap)
    # Pass 2: apply the streamlined limb sweep once per frame (never accumulating across frames).
    arm.animation_data.action = None
    out = []
    for snap in raw:
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.location, pb.rotation_quaternion, pb.scale = snap[pb.name]
        bpy.context.view_layer.update()
        rot_limb_bones_world('UpperArm',  (1, 0, 0), 55)
        rot_limb_bones_world('Forearm',   (1, 0, 0), 40)
        rot_limb_bones_world('Hand',      (1, 0, 0), 35)
        rot_limb_bones_world('Thigh',     (1, 0, 0), 52)
        rot_limb_bones_world('Calf',      (1, 0, 0), 22)
        rot_limb_bones_world('HorseLink', (1, 0, 0), 15)
        rot_limb_bones_world('Foot',      (1, 0, 0), 48)
        out.append({pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in arm.pose.bones})
    return out


gld_f0, gld_f1 = int(act_glide.frame_range[0]), int(act_glide.frame_range[1])
gld_samples = sample_action(act_glide, range(gld_f0, gld_f1 + 1))


def interp_snap(samples, phase):
    n = len(samples)
    p = phase % n
    i0 = int(math.floor(p)) % n
    i1 = (i0 + 1) % n
    t = p - math.floor(p)
    s0, s1 = samples[i0], samples[i1]
    res = {}
    for b in s0:
        l0, q0, sc0 = s0[b]
        l1, q1, sc1 = s1[b]
        if q0.dot(q1) < 0.0:
            q1 = -q1
        res[b] = (l0.lerp(l1, t), q0.slerp(q1, t), sc0.lerp(sc1, t))
    return res


FINGER_PROFILE = (('A', 0.85, 0.00), ('B', 1.15, 0.18), ('C', 1.45, 0.36))


def build_continuous_flight_action(
    name,
    flap_beats,
    beat_frames,
    amp_arm,
    amp_fore,
    amp_hand,
    amp_f1,
    amp_f2,
    amp_f3,
    sw_arm,
    sw_fore,
    sw_hand,
    feath_fore,
    feath_hand,
    heave_m,
):
    """Build a continuous, zero-pop traveling-wave wingbeat loop with supple membrane flex centered at body height."""
    total = flap_beats * beat_frames
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'

    first_pose = None
    last_pose = None
    beat_arm_angs = []
    beat_tip_angs = []
    beat_mesh_tip_zs = []
    deps = bpy.context.evaluated_depsgraph_get()

    for f in range(total + 1):
        # Smooth periodic ping-pong over glide keeps subtle spine/neck/tail/leg life looping seamlessly.
        gld_u = 0.5 * (1.0 - math.cos(2.0 * math.pi * f / float(total))) * (len(gld_samples) - 1)
        gld_p = interp_snap(gld_samples, gld_u)

        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.location, pb.rotation_quaternion, pb.scale = gld_p[pb.name]
        bpy.context.view_layer.update()

        phi = 2.0 * math.pi * flap_beats * f / float(total)

        # 1. Counter-phase body heave (arm_inv_3x3 maps world Z meter offset into rotated root bone space).
        dz = -heave_m * math.sin(phi - 0.35)
        root_pb = arm.pose.bones['MountainDragon_']
        m_root = root_pb.matrix.copy()
        m_root.translation = m_root.translation + (arm_inv_3x3 @ mathutils.Vector((0.0, 0.0, dz)))
        root_pb.matrix = m_root
        bpy.context.view_layer.update()

        # 2. Fluid spine, neck stabilization, & tail counterbalance pitch around world X.
        rot_pb_world(arm.pose.bones['MountainDragon_ Spine1'], (1, 0, 0), 2.8 * math.sin(phi - 0.25))
        rot_pb_world(arm.pose.bones['MountainDragon_ Neck'], (1, 0, 0), -2.0 * math.sin(phi - 0.30))
        for tail_name, lag in (('MountainDragon_ Tail2', 0.70), ('MountainDragon_ Tail5', 1.10), ('MountainDragon_ Tail8', 1.50)):
            rot_pb_world(arm.pose.bones[tail_name], (1, 0, 0), -2.5 * math.sin(phi - lag))

        # 3. Body-height wing centering + supple traveling-wave flex, elliptical sweep, & dual-joint feathering (parent -> child).
        e_arm = amp_arm * math.sin(phi)
        e_fore = amp_fore * math.sin(phi - 0.72)
        e_hand = amp_hand * math.sin(phi - 1.25)
        s_arm = sw_arm * math.cos(phi - 0.15)
        s_fore = sw_fore * math.cos(phi - 0.55)
        s_hand = sw_hand * math.cos(phi - 0.95)
        f_fore = -feath_fore * math.cos(phi - 0.20)
        f_hand = -feath_hand * math.cos(phi - 0.65)

        for side, s in (('WingL', 1.0), ('WingR', -1.0)):
            pb_arm = arm.pose.bones[f'MountainDragon_{side}_Arm']
            rot_pb_world(pb_arm, (0, 1, 0), s * (WING_BASE_DROP_DEG - e_arm))
            rot_pb_world(pb_arm, (0, 0, 1), s * s_arm)

            pb_fore = arm.pose.bones[f'MountainDragon_{side}_ForeArm']
            rot_pb_world(pb_fore, (0, 1, 0), s * (-e_fore))
            rot_pb_world(pb_fore, (0, 0, 1), s * s_fore)
            rot_pb_world(pb_fore, (1, 0, 0), f_fore)

            pb_hand = arm.pose.bones[f'MountainDragon_{side}_Hand']
            rot_pb_world(pb_hand, (0, 1, 0), s * (-e_hand))
            rot_pb_world(pb_hand, (0, 0, 1), s * s_hand)
            rot_pb_world(pb_hand, (1, 0, 0), f_hand)

            for fn, mult, clag in FINGER_PROFILE:
                rot_pb_world(arm.pose.bones[f'MountainDragon_{side}_Finger{fn}_1'], (0, 1, 0), s * (-amp_f1 * mult * math.sin(phi - 1.50 - clag)))
                rot_pb_world(arm.pose.bones[f'MountainDragon_{side}_Finger{fn}_2'], (0, 1, 0), s * (-amp_f2 * mult * math.sin(phi - 1.75 - clag)))
                rot_pb_world(arm.pose.bones[f'MountainDragon_{side}_Finger{fn}_3'], (0, 1, 0), s * (-amp_f3 * mult * math.sin(phi - 2.00 - clag)))

        pose_snap = {}
        for pb in arm.pose.bones:
            loc = pb.location.copy()
            q = pb.rotation_quaternion.copy()
            sc = pb.scale.copy()
            pose_snap[pb.name] = (loc, q, sc)
            pb.keyframe_insert('location', frame=f)
            pb.keyframe_insert('rotation_quaternion', frame=f)
            pb.keyframe_insert('scale', frame=f)

        if f == 0:
            first_pose = pose_snap
        if f == total:
            last_pose = pose_snap

        if f <= beat_frames:
            wa = arm.matrix_world @ arm.pose.bones['MountainDragon_WingL_Arm'].head
            wf = arm.matrix_world @ arm.pose.bones['MountainDragon_WingL_ForeArm'].head
            wt = arm.matrix_world @ arm.pose.bones['MountainDragon_WingL_FingerA_3'].head
            beat_arm_angs.append(math.degrees(math.atan2(wf.z - wa.z, max(math.hypot(wf.x - wa.x, wf.y - wa.y), 1e-5))))
            beat_tip_angs.append(math.degrees(math.atan2(wt.z - wa.z, max(math.hypot(wt.x - wa.x, wt.y - wa.y), 1e-5))))
            deps.update()
            ev = body.evaluated_get(deps)
            me = ev.to_mesh()
            lverts = [body.matrix_world @ v.co for v in me.vertices if (body.matrix_world @ v.co).x > 3.0]
            mx_x = max(v.x for v in lverts)
            outer_zs = [v.z for v in lverts if v.x > mx_x - 1.0]
            beat_mesh_tip_zs.append(sum(outer_zs) / len(outer_zs))
            ev.to_mesh_clear()

    max_diff = max(
        (first_pose[k][0] - last_pose[k][0]).length + (1.0 - abs(first_pose[k][1].dot(last_pose[k][1])))
        for k in first_pose
    )
    print(
        f'{name}: total={total}f ({total/30.0:.2f}s), max_loop_diff={max_diff:.2e} | '
        f'armAng={min(beat_arm_angs):+.1f}..{beat_arm_angs[beat_frames//2]:+.1f}..{max(beat_arm_angs):+.1f} deg, '
        f'tipAng={min(beat_tip_angs):+.1f}..{beat_tip_angs[beat_frames//2]:+.1f}..{max(beat_tip_angs):+.1f} deg, '
        f'meshTipZ={min(beat_mesh_tip_zs):+.2f}..{beat_mesh_tip_zs[beat_frames//2]:+.2f}..{max(beat_mesh_tip_zs):+.2f}m'
    )
    return act, total


act_adult, adult_end = build_continuous_flight_action(
    'A_FF_Dragon_FlightCycle',
    flap_beats=4,
    beat_frames=45,
    amp_arm=20.0,
    amp_fore=17.0,
    amp_hand=12.0,
    amp_f1=5.0,
    amp_f2=7.0,
    amp_f3=7.0,
    sw_arm=4.0,
    sw_fore=6.5,
    sw_hand=5.0,
    feath_fore=5.5,
    feath_hand=5.0,
    heave_m=0.28,
)
act_hatch, hatch_end = build_continuous_flight_action(
    'A_FF_Hatchling_FlightCycle',
    flap_beats=6,
    beat_frames=26,
    amp_arm=21.5,
    amp_fore=18.5,
    amp_hand=13.0,
    amp_f1=5.5,
    amp_f2=7.5,
    amp_f3=7.5,
    sw_arm=4.5,
    sw_fore=7.0,
    sw_hand=5.5,
    feath_fore=6.0,
    feath_hand=5.5,
    heave_m=0.24,
)

bpy.data.actions.remove(act_glide)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, target):
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('Dec', 'DECIMATE')
    m.ratio = min(1.0, target / tris(o))
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)


def make_mat():
    mat = bpy.data.materials.new('MI_FF_BlackDragon')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']

    def img(n, cs):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{OUT}/{n}')
        t.image.colorspace_settings.name = cs
        return t

    bc = img('T_FF_Dragon_BaseColor.png', 'sRGB')
    nt.links.new(bc.outputs[0], bsdf.inputs['Base Color'])
    nm = img('T_FF_Dragon_NormalDX.png', 'Non-Color')
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    com = nt.nodes.new('ShaderNodeCombineColor')
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1
    nt.links.new(nm.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], inv.inputs[1])
    nt.links.new(sep.outputs[0], com.inputs[0])
    nt.links.new(inv.outputs[0], com.inputs[1])
    nt.links.new(sep.outputs[2], com.inputs[2])
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 1.0
    nt.links.new(com.outputs[0], nmap.inputs['Color'])
    nt.links.new(nmap.outputs[0], bsdf.inputs['Normal'])
    orm = img('T_FF_Dragon_ORM.png', 'Non-Color')
    s2 = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm.outputs[0], s2.inputs[0])
    nt.links.new(s2.outputs[1], bsdf.inputs['Roughness'])
    nt.links.new(s2.outputs[2], bsdf.inputs['Metallic'])
    em = img('T_FF_Dragon_Emissive.png', 'sRGB')
    nt.links.new(em.outputs[0], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 3.0
    return mat


mat = make_mat()

hatch = body.copy()
hatch.data = body.data.copy()
hatch.name = 'SK_FF_DragonHatchling'
bpy.context.scene.collection.objects.link(hatch)
decimate(hatch, HATCH_TRIS)
hatch.data.materials.clear()
hatch.data.materials.append(mat)
hatch.data.polygons.foreach_set('use_smooth', [True] * len(hatch.data.polygons))
hatch.data.update()

decimate(body, ADULT_TRIS)
body.data.materials.clear()
body.data.materials.append(mat)
body.name = 'SK_FF_Dragon'
arm.name = 'FF_Dragon_Armature'
body.data.polygons.foreach_set('use_smooth', [True] * len(body.data.polygons))
body.data.update()


def export(objs, path, f_end):
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = f_end
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        axis_forward='X',
        axis_up='Z',
        global_scale=1.0,
        apply_unit_scale=True,
        object_types={'ARMATURE', 'MESH'},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True,
        use_armature_deform_only=True,
        mesh_smooth_type='FACE',
    )


arm.animation_data.action = act_adult
export([arm, body], f'{OUT}/SK_FF_Dragon.fbx', adult_end)
arm.animation_data.action = act_hatch
export([arm, hatch], f'{OUT}/SK_FF_DragonHatchling.fbx', hatch_end)


def render_qa_strip(out_path, cam_pos, target, ortho_scale=None, beat_frames=45):
    hatch.hide_render = True
    hatch.hide_viewport = True
    arm.animation_data.action = act_adult

    cam_data = bpy.data.cameras.new('QA_Cam')
    if ortho_scale is not None:
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new('QA_Cam', cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = mathutils.Vector(cam_pos)
    cam_obj.rotation_euler = (mathutils.Vector(target) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

    s = bpy.context.scene
    s.camera = cam_obj
    s.render.engine = 'BLENDER_WORKBENCH'
    s.render.resolution_x = 400
    s.render.resolution_y = 400
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.display.shading.light = 'STUDIO'
    s.display.shading.color_type = 'MATERIAL'
    s.world = bpy.data.worlds.new('QA_World')
    s.world.color = (0.17, 0.18, 0.20)

    panels = []
    tmp_paths = []
    for i in range(6):
        f = int(round(i * beat_frames / 6.0))
        s.frame_set(f)
        p = f'{OUT}/_qa_panel_{i}.png'
        tmp_paths.append(p)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p, check_existing=False)
        px = np.array(im.pixels[:], dtype=np.float32).reshape((400, 400, 4))
        panels.append(px)
        bpy.data.images.remove(im)

    strip_px = np.concatenate(panels, axis=1)  # (400, 2400, 4)
    strip_img = bpy.data.images.new('QA_Strip', width=2400, height=400, alpha=True)
    strip_img.pixels.foreach_set(strip_px.ravel())
    strip_img.filepath_raw = out_path
    strip_img.file_format = 'PNG'
    strip_img.save()
    bpy.data.images.remove(strip_img)

    for p in tmp_paths:
        if os.path.exists(p):
            os.remove(p)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)


# Render dual-angle visual QA contact strips after FBX exports are complete
render_qa_strip(f'{OUT}/QA_Flight_Strip.png', cam_pos=(17.5, -22.0, 10.5), target=(0.0, 0.0, 2.85), ortho_scale=None, beat_frames=45)
render_qa_strip(f'{OUT}/QA_Flight_Front.png', cam_pos=(0.0, -24.0, 2.85), target=(0.0, 0.0, 2.85), ortho_scale=24.5, beat_frames=45)
print('DONE')
