# blender -b --python-exit-code 1 --python tools/models/dragon_mesh.py
"""Phase 3c: Mountain Dragon -> seamless, zero-pop Fly+Glide skeletal loops for adult & hatchlings.

Outputs in build/unity_dragons/out/ (git-ignored, licensed third-party source):
  SK_FF_Dragon.fbx                       12k-tri skinned adult + A_FF_Dragon_FlightCycle (8.0s @ 30fps)
  SK_FF_DragonHatchling.fbx              3k-tri skinned hatchling + A_FF_Hatchling_FlightCycle (4.8s @ 30fps)
"""
import bpy, glob, math, mathutils
import io_scene_fbx.import_fbx as _ifbx
_ifbx.blen_read_shapes = lambda *a, **k: {}
class _AS(dict):
    def __missing__(self, k): return (mathutils.Matrix(), None)
_oi = _ifbx.FbxImportHelperNode.__init__
def _ni(self, *a, **k):
    _oi(self, *a, **k); self.armature_setup = _AS()
_ifbx.FbxImportHelperNode.__init__ = _ni

ROOT = '/mnt/Workspace/Antigravity/fantisfactory/build/unity_dragons'
FBX = glob.glob(f'{ROOT}/hfc1/Assets/*/Fantasy Lizards Pack/Mountain Dragon/FBX Files')[0]
OUT = f'{ROOT}/out'
ADULT_TRIS, HATCH_TRIS = 12000, 3000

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

act_fly = import_action('MountainDragon@FlyNormal.FBX', 'src_fly')
act_glide = import_action('MountainDragon@Glide.FBX', 'src_glide')
for a in list(bpy.data.actions):
    if a not in (act_fly, act_glide):
        bpy.data.actions.remove(a)

R_arm = arm.matrix_world.to_3x3().normalized()
def rot_bone_world(bone_substr, world_axis, deg):
    ax = (R_arm.inverted() @ mathutils.Vector(world_axis)).normalized()
    q = mathutils.Quaternion(ax, math.radians(deg)).to_matrix().to_4x4()
    for pb in arm.pose.bones:
        if bone_substr in pb.name:
            pb.rotation_mode = 'QUATERNION'
            m = pb.matrix.copy()
            pos = m.translation.copy()
            m.translation = (0, 0, 0)
            m = q @ m
            m.translation = pos
            pb.matrix = m
            bpy.context.view_layer.update()

orig_modes = {pb.name: pb.rotation_mode for pb in arm.pose.bones}
def sample_action(act, frames):
    # Pass 1: sample untouched action frames with original rotation_mode so FBX fcurves evaluate cleanly.
    for pb in arm.pose.bones:
        pb.rotation_mode = orig_modes[pb.name]
        pb.location = (0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    arm.animation_data_create(); arm.animation_data.action = act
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
        rot_bone_world('UpperArm',  (1, 0, 0),  55)
        rot_bone_world('Forearm',   (1, 0, 0),  40)
        rot_bone_world('Hand',      (1, 0, 0),  35)
        rot_bone_world('Thigh',     (1, 0, 0),  52)
        rot_bone_world('Calf',      (1, 0, 0),  22)
        rot_bone_world('HorseLink', (1, 0, 0),  15)
        rot_bone_world('Foot',      (1, 0, 0),  48)
        out.append({pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in arm.pose.bones})
    return out
fly_f0, fly_f1 = int(act_fly.frame_range[0]), int(act_fly.frame_range[1])
gld_f0, gld_f1 = int(act_glide.frame_range[0]), int(act_glide.frame_range[1])
fly_samples = sample_action(act_fly, range(fly_f0, fly_f1))        # 24 frames (exact 1-beat loop)
gld_samples = sample_action(act_glide, range(gld_f0, gld_f1 + 1))  # 62 frames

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
        if q0.dot(q1) < 0.0: q1 = -q1
        res[b] = (l0.lerp(l1, t), q0.slerp(q1, t), sc0.lerp(sc1, t))
    return res

def blend_snap(a, b, w):
    w = max(0.0, min(1.0, w))
    w = w * w * (3.0 - 2.0 * w)
    res = {}
    for k in a:
        la, qa, sca = a[k]
        lb, qb, scb = b[k]
        if qa.dot(qb) < 0.0: qb = -qb
        res[k] = (la.lerp(lb, w), qa.slerp(qb, w), sca.lerp(scb, w))
    return res

def build_flight_action(name, flap_beats, beat_frames, glide_frames, blend_frames):
    """Build a zero-pop periodic loop: half-glide -> smooth ease-in -> flap_beats -> smooth ease-out -> half-glide."""
    n_fly = len(fly_samples)
    flap_len = flap_beats * beat_frames
    glide_half = glide_frames // 2
    total = glide_half + blend_frames + flap_len + blend_frames + (glide_frames - glide_half)
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    first_pose = None
    last_pose = None
    f_flap_start = glide_half
    f_flap_full = glide_half + blend_frames
    f_flap_end = f_flap_full + flap_len
    f_glide_back = f_flap_end + blend_frames

    for f in range(total + 1):
        # Smooth periodic ping-pong over glide so gld_p(0) == gld_p(total)
        gld_u = 0.5 * (1.0 - math.cos(2.0 * math.pi * f / float(total))) * (len(gld_samples) - 1)
        gld_p = interp_snap(gld_samples, gld_u)
        # Wingbeat phase: aligned so f_flap_full is phase 0 and f_flap_end is phase 0
        fly_phase = ((f - f_flap_full) / float(beat_frames)) * n_fly
        fly_p = blend_snap(interp_snap(fly_samples, fly_phase), gld_p, 0.36)

        if f <= f_flap_start or f >= f_glide_back:
            pose = gld_p
        elif f < f_flap_full:
            pose = blend_snap(gld_p, fly_p, (f - f_flap_start) / float(blend_frames))
        elif f <= f_flap_end:
            pose = fly_p
        else:
            pose = blend_snap(fly_p, gld_p, (f - f_flap_end) / float(blend_frames))

        if f == 0: first_pose = pose
        if f == total: last_pose = pose
        for pb in arm.pose.bones:
            loc, q, sc = pose[pb.name]
            pb.location = loc
            pb.rotation_quaternion = q
            pb.scale = sc
            pb.keyframe_insert('location', frame=f)
            pb.keyframe_insert('rotation_quaternion', frame=f)
            pb.keyframe_insert('scale', frame=f)

    max_diff = max((first_pose[k][0] - last_pose[k][0]).length + (1.0 - abs(first_pose[k][1].dot(last_pose[k][1]))) for k in first_pose)
    print(f'{name}: total={total}f ({total/30.0:.2f}s), max_loop_diff={max_diff:.2e}')
    return act, total

# Adult: 3 slow beats * 38 frames (~1.27s/beat) + 96 frames glide + 2*15f crossfade = 240 frames (8.00s)
act_adult, adult_end = build_flight_action('A_FF_Dragon_FlightCycle', flap_beats=3, beat_frames=38, glide_frames=96, blend_frames=15)
# Hatchling: 3 brisk beats * 26 frames (~0.87s/beat) + 42 frames glide + 2*12f crossfade = 144 frames (4.80s)
act_hatch, hatch_end = build_flight_action('A_FF_Hatchling_FlightCycle', flap_beats=3, beat_frames=26, glide_frames=42, blend_frames=12)

bpy.data.actions.remove(act_fly)
bpy.data.actions.remove(act_glide)

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def decimate(o, target):
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('Dec', 'DECIMATE'); m.ratio = min(1.0, target / tris(o)); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)

def make_mat():
    mat = bpy.data.materials.new('MI_FF_BlackDragon'); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    def img(n, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{OUT}/{n}'); t.image.colorspace_settings.name = cs; return t
    bc = img('T_FF_Dragon_BaseColor.png', 'sRGB'); nt.links.new(bc.outputs[0], bsdf.inputs['Base Color'])
    nm = img('T_FF_Dragon_NormalDX.png', 'Non-Color')
    sep = nt.nodes.new('ShaderNodeSeparateColor'); com = nt.nodes.new('ShaderNodeCombineColor'); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    nt.links.new(nm.outputs[0], sep.inputs[0]); nt.links.new(sep.outputs[1], inv.inputs[1])
    nt.links.new(sep.outputs[0], com.inputs[0]); nt.links.new(inv.outputs[0], com.inputs[1]); nt.links.new(sep.outputs[2], com.inputs[2])
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = 1.0
    nt.links.new(com.outputs[0], nmap.inputs['Color']); nt.links.new(nmap.outputs[0], bsdf.inputs['Normal'])
    orm = img('T_FF_Dragon_ORM.png', 'Non-Color'); s2 = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs[0], s2.inputs[0])
    nt.links.new(s2.outputs[1], bsdf.inputs['Roughness']); nt.links.new(s2.outputs[2], bsdf.inputs['Metallic'])
    em = img('T_FF_Dragon_Emissive.png', 'sRGB'); nt.links.new(em.outputs[0], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 3.0
    return mat
mat = make_mat()

hatch = body.copy(); hatch.data = body.data.copy()
hatch.name = 'SK_FF_DragonHatchling'
bpy.context.scene.collection.objects.link(hatch)
decimate(hatch, HATCH_TRIS)
hatch.data.materials.clear(); hatch.data.materials.append(mat)
hatch.data.polygons.foreach_set('use_smooth', [True] * len(hatch.data.polygons)); hatch.data.update()

decimate(body, ADULT_TRIS)
body.data.materials.clear(); body.data.materials.append(mat)
body.name = 'SK_FF_Dragon'; arm.name = 'FF_Dragon_Armature'
body.data.polygons.foreach_set('use_smooth', [True] * len(body.data.polygons)); body.data.update()

def export(objs, path, f_end):
    bpy.context.scene.frame_start = 0; bpy.context.scene.frame_end = f_end
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, axis_forward='X', axis_up='Z', global_scale=1.0, apply_unit_scale=True,
        object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True, use_armature_deform_only=True, mesh_smooth_type='FACE')

arm.animation_data.action = act_adult
export([arm, body], f'{OUT}/SK_FF_Dragon.fbx', adult_end)
arm.animation_data.action = act_hatch
export([arm, hatch], f'{OUT}/SK_FF_DragonHatchling.fbx', hatch_end)
print('DONE')
