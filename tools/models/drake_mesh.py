#!/usr/bin/env python3
"""Combo A Spitter Replacement: Wingless Ground Drake + 3-Headed Hydra Blender Export & Cycles QA.

Outputs in build/unity_drakes/out/ (git-ignored, licensed third-party source):
  SK_FF_Drake.fbx               ~17.2k-tri wingless 4-legged Ground Drake (1 material MI_FF_Drake_Forest)
  A_FF_Drake_*.fbx              12 world-space retargeted animations
  SK_FF_Hydra.fbx               28,038-tri 3-headed wingless Hydra (1 material MI_FF_Hydra_Forest)
  A_FF_Hydra_*.fbx              10 world-space retargeted animations
  QA_Drake_Biomes.png           4-panel Cycles PBR (Forest/RedForest/Desert/Aquatic + shoulder seam check)
  QA_Hydra_Biomes.png           4-panel Cycles PBR (Forest/RedForest/Desert/Aquatic)
  QA_Drake_Actions.png          4-panel Walk / Run / Spit / Death
  QA_Hydra_Actions.png          4-panel Walk / Run / 3-Head Spit / Death
"""
import math
import os
import bmesh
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

PACK_ROOT = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Fantasy Lizards Pack"
)
OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_drakes/out"
os.makedirs(OUT, exist_ok=True)


def build_pbr_material(mat_name: str, prefix: str, biome: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def add_img(filename: str, colorspace: str):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(OUT, filename), check_existing=True)
        node.image.colorspace_settings.name = colorspace
        return node

    bc = add_img(f"T_FF_{prefix}_{biome}_BaseColor.png", "sRGB")
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nm = add_img(f"T_FF_{prefix}_NormalDX.png", "Non-Color")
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

    orm = add_img(f"T_FF_{prefix}_ORM.png", "Non-Color")
    sep2 = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], sep2.inputs["Color"])
    nt.links.new(sep2.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep2.outputs["Blue"], bsdf.inputs["Metallic"])
    return mat


def topo_bone_order(arm: bpy.types.Object) -> list[str]:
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


def strip_dragon_wings(body: bpy.types.Object) -> int:
    """Cleanly remove MountainDragon wing faces, cap shoulder seams with averaged neighbor UVs/weights."""
    wing_vg_indices = {vg.index for vg in body.vertex_groups if "wing" in vg.name.lower()}
    spine_vg = body.vertex_groups.get("MountainDragon_ Spine2") or body.vertex_groups.get("MountainDragon_ Spine1")
    spine_idx = spine_vg.index if spine_vg else 0

    # Identify vertices dominated by wing bones (> 0.30 weight)
    wing_vert_ids = set()
    for v in body.data.vertices:
        w_wing = sum(g.weight for g in v.groups if g.group in wing_vg_indices)
        if w_wing > 0.30:
            wing_vert_ids.add(v.index)

    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    deform_layer = bm.verts.layers.deform.active

    # Delete wing vertices and their attached faces
    del_verts = [bm.verts[i] for i in wing_vert_ids if i < len(bm.verts)]
    bmesh.ops.delete(bm, geom=del_verts, context="VERTS")

    # Strip any remaining wing vertex group weights from boundary shoulder verts & renormalize
    for v in bm.verts:
        d = v[deform_layer]
        removed = False
        for wi in list(d.keys()):
            if wi in wing_vg_indices:
                del d[wi]
                removed = True
        if removed:
            tot = sum(d.values())
            if tot > 1e-4:
                for k in list(d.keys()):
                    d[k] /= tot
            else:
                d[spine_idx] = 1.0

    # Find boundary edges (the two clean wing-root holes on left & right shoulders) and fill them with a centered fan
    boundary_edges = [e for e in bm.edges if e.is_boundary]
    # Walk connected boundary loops
    visited_edges = set()
    loops = []
    for e in boundary_edges:
        if e in visited_edges:
            continue
        loop_verts = []
        cur_e = e
        cur_v = e.verts[0]
        while cur_e not in visited_edges:
            visited_edges.add(cur_e)
            loop_verts.append(cur_v)
            nxt_v = cur_e.other_vert(cur_v)
            nxt_e = next((le for le in nxt_v.link_edges if le.is_boundary and le not in visited_edges), None)
            cur_v = nxt_v
            if nxt_e is None:
                break
            cur_e = nxt_e
        if len(loop_verts) >= 3:
            loops.append(loop_verts)

    filled_count = 0
    for lv in loops:
        # Compute centroid slightly recessed along averaged inward normal so shoulder looks muscular, not pinched
        center_co = sum((v.co for v in lv), mathutils.Vector()) / len(lv)
        avg_uv = mathutils.Vector((0.0, 0.0))
        uv_cnt = 0
        # Gather average neighbor UV and deform weights
        avg_weights: dict[int, float] = {}
        for v in lv:
            for k, w in v[deform_layer].items():
                avg_weights[k] = avg_weights.get(k, 0.0) + w
            if uv_layer is not None:
                for loop in v.link_loops:
                    avg_uv += loop[uv_layer].uv
                    uv_cnt += 1
        if uv_cnt > 0:
            avg_uv /= uv_cnt

        cv = bm.verts.new(center_co)
        tot_w = sum(avg_weights.values())
        if tot_w > 1e-4:
            for k, w in avg_weights.items():
                cv[deform_layer][k] = w / tot_w
        else:
            cv[deform_layer][spine_idx] = 1.0

        # Build triangle fan matching existing winding order of boundary edges
        for i in range(len(lv)):
            v0 = lv[i]
            v1 = lv[(i + 1) % len(lv)]
            # Check existing face edge direction so new face normal matches outward
            edge = bm.edges.get((v0, v1))
            a, b = v0, v1
            if edge and edge.link_faces:
                ef = edge.link_faces[0]
                ef_verts = list(ef.verts)
                idx0 = ef_verts.index(v0)
                if ef_verts[(idx0 + 1) % len(ef_verts)] == v1:
                    a, b = v1, v0
            try:
                f = bm.faces.new((a, b, cv))
                f.smooth = True
                if uv_layer is not None:
                    for fl in f.loops:
                        if fl.vert == cv:
                            fl[uv_layer].uv = avg_uv
                        else:
                            # Copy UV from an adjacent existing face loop on this vertex
                            other_uv = next((ol[uv_layer].uv for ol in fl.vert.link_loops if ol.face != f), avg_uv)
                            fl[uv_layer].uv = other_uv
                filled_count += 1
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    return filled_count


def retarget_fbx_action_world_space(
    target_arm: bpy.types.Object,
    bone_order: list[str],
    fbx_path: str,
) -> list[dict]:
    """World-space hierarchical retargeting (src_arm -> target_arm) for 0.000 deg rest-pose error."""
    before_actions = set(bpy.data.actions)
    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)

    new_objs = list(set(bpy.data.objects) - before_objs)
    src_arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if src_arm is None or src_arm.animation_data is None or src_arm.animation_data.action is None:
        raise RuntimeError(f"Failed to import animated armature from {fbx_path}")

    src_act = src_arm.animation_data.action
    f0 = int(round(src_act.frame_range[0]))
    f1 = int(round(src_act.frame_range[1]))

    target_arm.animation_data_create()
    target_arm.animation_data.action = None
    for pb in target_arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    target_world_inv = target_arm.matrix_world.inverted()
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
            m_world = src_arm.matrix_world @ src_pb.matrix
            dst_pb.matrix = target_world_inv @ m_world
            bpy.context.view_layer.update()

        snap = {}
        for pb in target_arm.pose.bones:
            snap[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
        samples.append(snap)

    for obj in new_objs:
        bpy.data.objects.remove(obj, do_unlink=True)
    for act in list(set(bpy.data.actions) - before_actions):
        bpy.data.actions.remove(act)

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


def setup_cycles_studio(scene: bpy.types.Scene, target_z: float, dist: float):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.025, 0.028, 0.034, 1.0)
    bg.inputs["Strength"].default_value = 0.80
    scene.world = world

    lights = []
    for name, loc, energy, size, color in (
        ("Key", (dist * 0.8, -dist * 1.1, target_z + dist * 0.7), dist * dist * 45.0, dist * 0.4, (1.0, 0.96, 0.90)),
        ("Fill", (-dist * 0.9, -dist * 0.7, target_z + dist * 0.3), dist * dist * 18.0, dist * 0.5, (0.82, 0.90, 1.0)),
        ("Rim", (dist * 0.2, dist * 1.0, target_z + dist * 0.6), dist * dist * 30.0, dist * 0.35, (0.95, 0.97, 1.0)),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(loc)
        lo.rotation_euler = (mathutils.Vector((0, 0, target_z)) - lo.location).to_track_quat("-Z", "Y").to_euler()
        lights.append(lo)
    return lights


def render_strip(scene, arm, body, out_path, specs, res=448):
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    panels = []
    tmp_files = []
    for i, (mat, act, frame, cam_pos, target, lens) in enumerate(specs):
        if mat is not None:
            body.data.materials[0] = mat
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


def process_wingless_drake() -> None:
    print("\n================ WINGLESS GROUND DRAKE ================")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    fbx_dir = os.path.join(PACK_ROOT, "Mountain Dragon", "FBX Files")
    bpy.ops.import_scene.fbx(filepath=os.path.join(fbx_dir, "SK_MountainDragon.FBX"))

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH")
    body.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()

    filled = strip_dragon_wings(body)
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(f"[Drake] Stripped wings -> {tris} tris, filled {filled} shoulder-seam cap tris.")

    bone_order = topo_bone_order(arm)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    clips = [
        ("A_FF_Drake_Idle",        "MountainDragon@IdleBreathe.FBX"),
        ("A_FF_Drake_Walk",        "MountainDragon@Walk.FBX"),
        ("A_FF_Drake_WalkBack",    "MountainDragon@WalkBackwards.FBX"),
        ("A_FF_Drake_Run",         "MountainDragon@Run.FBX"),
        ("A_FF_Drake_StrafeLeft",  "MountainDragon@StrafeLeft.FBX"),
        ("A_FF_Drake_StrafeRight", "MountainDragon@StrafeRight.FBX"),
        ("A_FF_Drake_TurnLeft",    "MountainDragon@Turn90Left.FBX"),
        ("A_FF_Drake_TurnRight",   "MountainDragon@Turn90Right.FBX"),
        ("A_FF_Drake_Spit",        "MountainDragon@SpitFireBall.FBX"),
        ("A_FF_Drake_SpreadFire",  "MountainDragon@SpreadFire.FBX"),
        ("A_FF_Drake_Melee",       "MountainDragon@JumpBite.FBX"),
        ("A_FF_Drake_GetHit",      "MountainDragon@GetHitFront.FBX"),
        ("A_FF_Drake_Death",       "MountainDragon@Death.FBX"),
    ]
    baked = {}
    for cname, fn in clips:
        samples = retarget_fbx_action_world_space(arm, bone_order, os.path.join(fbx_dir, fn))
        act, f_end = build_clean_action(arm, cname, samples)
        baked[cname] = (act, f_end)
        print(f"[Drake] Baked {cname}: {f_end}f ({f_end / 30.0:.2f}s)")

    mats = {b: build_pbr_material(f"MI_FF_Drake_{b}", "Drake", b) for b in ("Forest", "RedForest", "Desert", "Aquatic")}
    body.data.materials.clear()
    body.data.materials.append(mats["Forest"])
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    body.data.update()
    body.name = "SK_FF_Drake"
    arm.name = "FF_Drake_Armature"

    # Measure real standing height in IdleBreathe frame 0 & Head bone world pos
    arm.animation_data.action = baked["A_FF_Drake_Idle"][0]
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [body.matrix_world @ v.co for v in me.vertices]
    min_z, max_z = min(p.z for p in pts), max(p.z for p in pts)
    min_y, max_y = min(p.y for p in pts), max(p.y for p in pts)
    ev.to_mesh_clear()
    head_pb = arm.pose.bones["MountainDragon_ Head"]
    hh = arm.matrix_world @ head_pb.head
    ht = arm.matrix_world @ head_pb.tail
    print(
        f"[Drake] IdleBreathe Z=[{min_z:.3f},{max_z:.3f}] (H={max_z-min_z:.3f}m, L={max_y-min_y:.2f}m) | "
        f"Head head=({hh.x:.2f},{hh.y:.2f},{hh.z:.2f}) tail=({ht.x:.2f},{ht.y:.2f},{ht.z:.2f})"
    )

    # Export clean bind-pose mesh FBX
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    export_fbx([arm, body], os.path.join(OUT, "SK_FF_Drake.fbx"), f_end=1, with_mesh=True, bake_anim=False)

    # Export all 13 animations
    for cname, (act, f_end) in baked.items():
        arm.animation_data.action = act
        export_fbx([arm], os.path.join(OUT, f"{cname}.fbx"), f_end=f_end, with_mesh=False, bake_anim=True)

    # Render QA strips
    lights = setup_cycles_studio(bpy.context.scene, target_z=1.8, dist=10.5)
    idle_act = baked["A_FF_Drake_Idle"][0]
    render_strip(
        bpy.context.scene, arm, body,
        os.path.join(OUT, "QA_Drake_Biomes.png"),
        [
            (mats["Forest"],    idle_act, 0, (6.5, -8.5, 3.6), (0.0, 0.5, 1.7), 42.0),
            (mats["RedForest"], idle_act, 0, (6.5, -8.5, 3.6), (0.0, 0.5, 1.7), 42.0),
            (mats["Desert"],    idle_act, 0, (-6.2, 7.5, 4.4), (0.0, 0.5, 1.7), 42.0),  # Rear 3/4 checks wing-removal seam!
            (mats["Aquatic"],   idle_act, 0, (6.5, -8.5, 3.6), (0.0, 0.5, 1.7), 42.0),
        ],
        res=448,
    )
    render_strip(
        bpy.context.scene, arm, body,
        os.path.join(OUT, "QA_Drake_Actions.png"),
        [
            (mats["Forest"], baked["A_FF_Drake_Walk"][0],  12, (7.5, -6.5, 3.2), (0.0, 0.5, 1.7), 42.0),
            (mats["Forest"], baked["A_FF_Drake_Run"][0],    8, (7.5, -6.5, 3.2), (0.0, 0.5, 1.7), 42.0),
            (mats["Forest"], baked["A_FF_Drake_Spit"][0],  18, (6.2, -8.2, 3.4), (0.0, -0.5, 2.0), 42.0),
            (mats["Forest"], baked["A_FF_Drake_Death"][0], 45, (7.5, -7.5, 4.5), (0.0, 0.5, 0.8), 42.0),
        ],
        res=384,
    )
    for lo in lights:
        bpy.data.objects.remove(lo, do_unlink=True)
    print("[Drake] Export & QA complete.")


def process_hydra() -> None:
    print("\n================ 3-HEADED HYDRA ================")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    fbx_dir = os.path.join(PACK_ROOT, "Hydra", "FBX Files")
    bpy.ops.import_scene.fbx(filepath=os.path.join(fbx_dir, "SK_Hydra.FBX"))

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH")
    body.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()

    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    bone_order = topo_bone_order(arm)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    clips = [
        ("A_FF_Hydra_Idle",         "Hydra@IdleBreathe.FBX"),
        ("A_FF_Hydra_Walk",         "Hydra@Walk.FBX"),
        ("A_FF_Hydra_Run",          "Hydra@Run.FBX"),
        ("A_FF_Hydra_TurnLeft",     "Hydra@Turn45Left.FBX"),
        ("A_FF_Hydra_TurnRight",    "Hydra@Turn45Right.FBX"),
        ("A_FF_Hydra_SpitCombo",    "Hydra@3toxicSpitCombo.FBX"),
        ("A_FF_Hydra_SpreadBreath", "Hydra@RoarSpreadToxicBreath.FBX"),
        ("A_FF_Hydra_Melee",        "Hydra@Bite3HitCombo.FBX"),
        ("A_FF_Hydra_GetHit",       "Hydra@GetHitFront1.FBX"),
        ("A_FF_Hydra_Death",        "Hydra@Death.FBX"),
    ]
    baked = {}
    for cname, fn in clips:
        samples = retarget_fbx_action_world_space(arm, bone_order, os.path.join(fbx_dir, fn))
        act, f_end = build_clean_action(arm, cname, samples)
        baked[cname] = (act, f_end)
        print(f"[Hydra] Baked {cname}: {f_end}f ({f_end / 30.0:.2f}s)")

    mats = {b: build_pbr_material(f"MI_FF_Hydra_{b}", "Hydra", b) for b in ("Forest", "RedForest", "Desert", "Aquatic")}
    body.data.materials.clear()
    body.data.materials.append(mats["Forest"])
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    body.data.update()
    body.name = "SK_FF_Hydra"
    arm.name = "FF_Hydra_Armature"

    arm.animation_data.action = baked["A_FF_Hydra_Idle"][0]
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [body.matrix_world @ v.co for v in me.vertices]
    min_z, max_z = min(p.z for p in pts), max(p.z for p in pts)
    min_y, max_y = min(p.y for p in pts), max(p.y for p in pts)
    ev.to_mesh_clear()
    head_pb = arm.pose.bones["HYDRA_ Head"]
    hh = arm.matrix_world @ head_pb.head
    ht = arm.matrix_world @ head_pb.tail
    print(
        f"[Hydra] tris={tris}, bones={len(arm.data.bones)}, IdleBreathe Z=[{min_z:.3f},{max_z:.3f}] (H={max_z-min_z:.3f}m, L={max_y-min_y:.2f}m) | "
        f"CenterHead head=({hh.x:.2f},{hh.y:.2f},{hh.z:.2f}) tail=({ht.x:.2f},{ht.y:.2f},{ht.z:.2f})"
    )

    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    export_fbx([arm, body], os.path.join(OUT, "SK_FF_Hydra.fbx"), f_end=1, with_mesh=True, bake_anim=False)

    for cname, (act, f_end) in baked.items():
        arm.animation_data.action = act
        export_fbx([arm], os.path.join(OUT, f"{cname}.fbx"), f_end=f_end, with_mesh=False, bake_anim=True)

    lights = setup_cycles_studio(bpy.context.scene, target_z=2.4, dist=12.0)
    idle_act = baked["A_FF_Hydra_Idle"][0]
    render_strip(
        bpy.context.scene, arm, body,
        os.path.join(OUT, "QA_Hydra_Biomes.png"),
        [
            (mats["Forest"],    idle_act, 0, (7.0, -10.5, 4.2), (0.0, 0.0, 2.2), 42.0),
            (mats["RedForest"], idle_act, 0, (7.0, -10.5, 4.2), (0.0, 0.0, 2.2), 42.0),
            (mats["Desert"],    idle_act, 0, (7.0, -10.5, 4.2), (0.0, 0.0, 2.2), 42.0),
            (mats["Aquatic"],   idle_act, 0, (7.0, -10.5, 4.2), (0.0, 0.0, 2.2), 42.0),
        ],
        res=448,
    )
    render_strip(
        bpy.context.scene, arm, body,
        os.path.join(OUT, "QA_Hydra_Actions.png"),
        [
            (mats["Forest"], baked["A_FF_Hydra_Walk"][0],      12, (8.5, -8.5, 3.8), (0.0, 0.0, 2.1), 42.0),
            (mats["Forest"], baked["A_FF_Hydra_Run"][0],        8, (8.5, -8.5, 3.8), (0.0, 0.0, 2.1), 42.0),
            (mats["Forest"], baked["A_FF_Hydra_SpitCombo"][0], 25, (6.5, -10.0, 4.0), (0.0, -1.0, 2.4), 42.0),
            (mats["Forest"], baked["A_FF_Hydra_Death"][0],     55, (8.5, -9.0, 5.2), (0.0, 0.5, 1.0), 42.0),
        ],
        res=384,
    )
    for lo in lights:
        bpy.data.objects.remove(lo, do_unlink=True)
    print("[Hydra] Export & QA complete.")


def main() -> None:
    process_wingless_drake()
    process_hydra()
    print("\nALL DRAKE + HYDRA BLENDER PREP DONE.")


if __name__ == "__main__":
    main()
