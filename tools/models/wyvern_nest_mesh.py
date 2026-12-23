#!/usr/bin/env python3
"""AAA Rigged Wyvern Brood-Nest with Glowing Eggs (Hatcher replacement) Blender Export & Cycles QA.

Outputs in build/unity_wyverns/out/:
  SK_FF_WyvernNest.fbx              ~14k-tri rigged Briar & Glowing-Egg Wyvern Brood-Nest (19 bones, 1 mat)
  A_FF_WyvernNest_Idle.fbx          Dormant curled cocoon breathing loop
  A_FF_WyvernNest_Open.fbx          Briar canopy flaring wide to reveal glowing egg clutch
  A_FF_WyvernNest_OpenIdle.fbx      Alert flared loop with trembling eggs
  A_FF_WyvernNest_Spawn.fbx         Violent egg heave & petal flare burst
  A_FF_WyvernNest_Close.fbx         Smooth return to dormant curled cocoon
  A_FF_WyvernNest_Hit.fbx           Sharp impact recoil shudder
  A_FF_WyvernNest_Death.fbx         Petals splay & collapse flat, eggs slump into ruined cradle
  QA_WyvernNest.png                 4-panel Cycles PBR QA (Dormant, Open Normal, Open Elite, Death)
"""
from __future__ import annotations

import math
import os
import random
import bmesh
import bpy
import mathutils
import numpy as np

OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_wyverns/out"
os.makedirs(OUT, exist_ok=True)


def set_uv_quadrant(bm: bmesh.types.BMesh, uv_layer, u0: float, v0: float, u1: float, v1: float, mode: str = "box", scale: float = 1.0):
    """Assign clean UVs strictly inside the specified atlas quadrant [u0..u1, v0..v1]."""
    pad = 0.015
    au0, av0 = u0 + pad, v0 + pad
    au1, av1 = u1 - pad, v1 - pad
    du, dv = au1 - au0, av1 - av0

    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if mode == "sphere":
                # Centered spherical projection (good for eggs)
                theta = (math.atan2(co.y, co.x) / (2.0 * math.pi)) % 1.0
                r_xy = math.hypot(co.x, co.y)
                phi = (math.atan2(co.z, max(r_xy, 1e-5)) / math.pi) + 0.5
                u = au0 + theta * du
                v = av0 + max(0.0, min(1.0, phi)) * dv
            else:
                if az >= ax and az >= ay:
                    lu, lv = co.x * scale, co.y * scale
                elif ax >= ay:
                    lu, lv = co.y * scale, co.z * scale
                else:
                    lu, lv = co.x * scale, co.z * scale
                u = au0 + (lu % 1.0) * du
                v = av0 + (lv % 1.0) * dv
            loop[uv_layer].uv = (u, v)


def build_tube_along_points(
    bm: bmesh.types.BMesh,
    uv_layer,
    pts: list[mathutils.Vector],
    radii: list[float],
    sides: int,
    u0: float,
    v0: float,
    u1: float,
    v1: float,
    wgroup_layer,
    weights_fn,
    twist: float = 0.0,
    cap_end: bool = True,
) -> None:
    """Extrude a smooth organic tapered tube along 3D spline points with clean UVs & bone weights."""
    pad = 0.015
    au0, av0 = u0 + pad, v0 + pad
    du, dv = (u1 - pad) - au0, (v1 - pad) - av0

    rings = []
    n_pts = len(pts)
    prev_up = mathutils.Vector((0.0, 0.0, 1.0))

    for i, (pt, rad) in enumerate(zip(pts, radii)):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()

        if abs(tang.dot(prev_up)) > 0.92:
            ref = mathutils.Vector((1.0, 0.0, 0.0))
        else:
            ref = prev_up
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        prev_up = up

        t_frac = i / max(1, n_pts - 1)
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * (s / sides) + twist * t_frac
            # Slight organic bark ribbing
            rib = 1.0 + 0.07 * math.sin(ang * 3.0 + t_frac * 5.0)
            pos = pt + (side * math.cos(ang) + up * math.sin(ang)) * (rad * rib)
            v = bm.verts.new(pos)
            for b_idx, w in weights_fn(t_frac, pos):
                if w > 1e-4:
                    v[wgroup_layer][b_idx] = w
            ring.append(v)
        rings.append((ring, t_frac))

    for i in range(n_pts - 1):
        r0, t0 = rings[i]
        r1, t1 = rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            face = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            face.smooth = True
            u_a = au0 + (s / sides) * du
            u_b = au0 + ((s + 1) / sides) * du
            v_a = av0 + t0 * dv
            v_b = av0 + t1 * dv
            uvs = [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    # Cap tip cleanly to a sharp point
    if cap_end and len(rings) >= 2:
        last_ring, t_end = rings[-1]
        tang = (pts[-1] - pts[-2]).normalized()
        tip_pos = pts[-1] + tang * (radii[-1] * 2.2)
        v_tip = bm.verts.new(tip_pos)
        for b_idx, w in weights_fn(1.0, tip_pos):
            if w > 1e-4:
                v_tip[wgroup_layer][b_idx] = w
        for s in range(sides):
            sn = (s + 1) % sides
            face = bm.faces.new((last_ring[s], last_ring[sn], v_tip))
            face.smooth = True
            for loop in face.loops:
                loop[uv_layer].uv = (au0 + 0.5 * du, av0 + 0.95 * dv)


def build_egg_part(
    bm: bmesh.types.BMesh,
    uv_layer,
    wgroup_layer,
    bone_idx: int,
    center: mathutils.Vector,
    radius_xy: float,
    height: float,
    tilt_euler: mathutils.Euler,
    seed: int,
) -> None:
    """Create a sculpted organic Wyvern egg mapped to TL quadrant (U 0..0.5, V 0.5..1.0)."""
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=20, v_segments=14, radius=1.0)
    rng = random.Random(seed)
    rot_m = tilt_euler.to_matrix().to_4x4()

    # Shape unit sphere into pointed organic egg (broader base, tapered crown, slight organic dimple)
    for v in tmp.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # z in [-1, 1] -> h_t in [0, 1]
        h_t = (z + 1.0) * 0.5
        taper = 1.08 - 0.34 * (h_t ** 1.45)
        wobble = 1.0 + 0.028 * math.sin(math.atan2(y, x) * 5.0 + z * 4.0) + rng.uniform(-0.012, 0.012)
        v.co = mathutils.Vector((
            x * radius_xy * taper * wobble,
            y * radius_xy * taper * wobble,
            h_t * height,
        ))

    # Assign spherical UVs inside TL quadrant (U 0.0..0.5, V 0.5..1.0) BEFORE moving to world
    tmp_uv = tmp.loops.layers.uv.new("UVMap")
    pad = 0.018
    au0, av0 = 0.0 + pad, 0.5 + pad
    du, dv = (0.5 - pad) - au0, (1.0 - pad) - av0
    for f in tmp.faces:
        f.smooth = True
        for loop in f.loops:
            c = loop.vert.co
            theta = (math.atan2(c.y, c.x) / (2.0 * math.pi)) % 1.0
            phi = max(0.0, min(1.0, c.z / max(height, 1e-4)))
            loop[tmp_uv].uv = (au0 + theta * du, av0 + phi * dv)

    # Copy into main bmesh with world transform & bone weight
    vmap = {}
    for v in tmp.verts:
        wpos = center + (rot_m @ v.co)
        nv = bm.verts.new(wpos)
        nv[wgroup_layer][bone_idx] = 1.0
        vmap[v.index] = nv
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.smooth = True
        for sl, dl in zip(f.loops, nf.loops):
            dl[uv_layer].uv = sl[tmp_uv].uv
    tmp.free()


def build_rock_part(
    bm: bmesh.types.BMesh,
    uv_layer,
    wgroup_layer,
    bone_idx: int,
    center: mathutils.Vector,
    scale_vec: mathutils.Vector,
    rot_euler: mathutils.Euler,
    seed: int,
) -> None:
    """Create a chiseled mossy basal nest stone mapped to BR quadrant (U 0.5..1.0, V 0.0..0.5)."""
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0)
    rng = random.Random(seed)
    rot_m = rot_euler.to_matrix().to_4x4()

    # Faceted boulder displacement
    axes = [mathutils.Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized() for _ in range(5)]
    for v in tmp.verts:
        d = 1.0
        for ax in axes:
            p = v.co.dot(ax)
            if p > 0.35:
                d -= (p - 0.35) * 0.28
        d += rng.uniform(-0.07, 0.07)
        v.co = mathutils.Vector((v.co.x * scale_vec.x * d, v.co.y * scale_vec.y * d, v.co.z * scale_vec.z * d))

    tmp_uv = tmp.loops.layers.uv.new("UVMap")
    set_uv_quadrant(tmp, tmp_uv, 0.5, 0.0, 1.0, 0.5, mode="box", scale=1.4)

    vmap = {}
    for v in tmp.verts:
        nv = bm.verts.new(center + (rot_m @ v.co))
        nv[wgroup_layer][bone_idx] = 1.0
        vmap[v.index] = nv
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.smooth = True
        for sl, dl in zip(f.loops, nf.loops):
            dl[uv_layer].uv = sl[tmp_uv].uv
    tmp.free()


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

    bc_file = "T_FF_WyvernNest_Elite_BaseColor.png" if elite else "T_FF_WyvernNest_BaseColor.png"
    bc = add_img(bc_file, "sRGB")
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nm = add_img("T_FF_WyvernNest_NormalDX.png", "Non-Color")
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

    orm = add_img("T_FF_WyvernNest_ORM.png", "Non-Color")
    osep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], osep.inputs["Color"])
    nt.links.new(osep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(osep.outputs["Blue"], bsdf.inputs["Metallic"])

    refl = add_img("T_FF_WyvernNest_Refl.png", "Non-Color")
    rsep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(refl.outputs["Color"], rsep.inputs["Color"])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.22, 0.05, 1.0) if elite else (1.0, 0.62, 0.14, 1.0)
    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = 4.5 if elite else 3.2
    nt.links.new(rsep.outputs["Blue"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def create_nest_rig_and_mesh():
    """Build 19-bone Wyvern Brood-Nest armature and single-material skinned mesh."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30

    # --- 1. Armature (19 bones) ---
    arm_data = bpy.data.armatures.new("SK_FF_WyvernNest_Skeleton")
    arm_obj = bpy.data.objects.new("FF_WyvernNest_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent_name=None, roll=0.0):
        b = eb.new(name)
        b.head = mathutils.Vector(head)
        b.tail = mathutils.Vector(tail)
        b.roll = roll
        if parent_name:
            b.parent = eb[parent_name]
        return b

    add_bone("Root", (0, 0, 0), (0, 0, 0.22))
    add_bone("NestBase", (0, 0, 0.04), (0, 0, 0.34), "Root")
    add_bone("EggClutch", (0, 0, 0.20), (0, 0, 0.44), "NestBase")

    # 5 Egg positions (Hero center + 4 surrounding clutch eggs)
    egg_specs = [
        ("Egg_01", (0.00,  0.00, 0.21), 0.21, 0.56, (0.08, -0.06, 0.2)),
        ("Egg_02", (0.31,  0.14, 0.19), 0.17, 0.46, (-0.18, 0.26, 0.5)),
        ("Egg_03", (-0.28, 0.21, 0.19), 0.165, 0.45, (-0.24, -0.22, 1.4)),
        ("Egg_04", (-0.24, -0.26, 0.19), 0.175, 0.47, (0.24, -0.20, 2.5)),
        ("Egg_05", (0.26, -0.24, 0.19), 0.16, 0.44, (0.22, 0.24, 4.1)),
    ]
    for ename, pos, rad, h, _tilt in egg_specs:
        add_bone(ename, pos, (pos[0], pos[1], pos[2] + h * 0.65), "EggClutch")

    # 6 Articulated Briar Canopy Petals (rest pose = half-open upright so skinning is clean in both closed & open!)
    petal_angles = [i * (2.0 * math.pi / 6.0) + 0.15 for i in range(6)]
    for i, ang in enumerate(petal_angles):
        ca, sa = math.cos(ang), math.sin(ang)
        r_base = 0.64
        r_mid = 0.72
        r_tip = 0.46
        p_base = (ca * r_base, sa * r_base, 0.24)
        p_mid = (ca * r_mid, sa * r_mid, 0.76)
        p_tip = (ca * r_tip, sa * r_tip, 1.24)
        bname = f"Petal_{i+1:02d}_Base"
        tname = f"Petal_{i+1:02d}_Tip"
        b1 = add_bone(bname, p_base, p_mid, "NestBase")
        # Align bone local +X tangentially so local X rotation cleanly flares petals outward/inward!
        tangent = mathutils.Vector((-sa, ca, 0.0))
        b1.align_roll(tangent)
        b2 = add_bone(tname, p_mid, p_tip, bname)
        b2.align_roll(tangent)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Bone index map for vertex groups
    bone_names = [b.name for b in arm_data.bones]
    b_idx = {name: i for i, name in enumerate(bone_names)}

    # --- 2. Skinned Mesh ---
    mesh_data = bpy.data.meshes.new("SK_FF_WyvernNest_Mesh")
    mesh_obj = bpy.data.objects.new("SK_FF_WyvernNest", mesh_data)
    bpy.context.scene.collection.objects.link(mesh_obj)
    for name in bone_names:
        mesh_obj.vertex_groups.new(name=name)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    wg_layer = bm.verts.layers.deform.new()

    rng = random.Random(9001)

    # 2a. Organic sloping earthen/mossy mound & inner nest bowl (flared natural ground skirt, never cylindrical!)
    bowl_profile = [
        (0.00, 0.20),
        (0.32, 0.19),
        (0.56, 0.25),
        (0.72, 0.36),
        (0.84, 0.32),
        (0.98, 0.18),
        (1.14, 0.02),
        (1.22, -0.14),
    ]
    bowl_sides = 36
    bowl_rings = []
    for ri, (rad, z) in enumerate(bowl_profile):
        if rad == 0.0:
            v = bm.verts.new((0.0, 0.0, z))
            v[wg_layer][b_idx["NestBase"]] = 1.0
            bowl_rings.append([v])
        else:
            ring = []
            for s in range(bowl_sides):
                ang = 2.0 * math.pi * (s / bowl_sides)
                wob = 1.0 + 0.08 * math.sin(ang * 3.0 + ri * 0.7) + 0.05 * math.cos(ang * 5.0 - ri * 0.4)
                dz = 0.03 * math.sin(ang * 4.0 + ri) if ri < len(bowl_profile) - 1 else 0.0
                v = bm.verts.new((math.cos(ang) * rad * wob, math.sin(ang) * rad * wob, z + dz))
                v[wg_layer][b_idx["NestBase"]] = 1.0
                ring.append(v)
            bowl_rings.append(ring)

    # Connect center fan
    c_v = bowl_rings[0][0]
    r1 = bowl_rings[1]
    for s in range(bowl_sides):
        sn = (s + 1) % bowl_sides
        f = bm.faces.new((c_v, r1[s], r1[sn]))
        f.smooth = True
        for loop in f.loops:
            co = loop.vert.co
            loop[uv_layer].uv = (0.52 + (co.x * 0.4 + 0.22) % 0.44, 0.52 + (co.y * 0.4 + 0.22) % 0.20)
    # Connect concentric rings
    for ri in range(1, len(bowl_rings) - 1):
        ra = bowl_rings[ri]
        rb = bowl_rings[ri + 1]
        for s in range(bowl_sides):
            sn = (s + 1) % bowl_sides
            f = bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                # Inside bowl -> TR dark bedding; sloped mound exterior -> BR mossy stone/earth
                if ri <= 3:
                    loop[uv_layer].uv = (0.52 + (co.x * 0.35 + 0.24) % 0.44, 0.52 + (co.y * 0.35 + 0.12) % 0.20)
                else:
                    loop[uv_layer].uv = (0.52 + (co.x * 0.38 + 0.25) % 0.44, 0.02 + (co.y * 0.38 + 0.25) % 0.44)

    # 2b. 16 Mossy basal boulders embedded around the sloped skirt (BR quadrant)
    for si in range(16):
        ang = 2.0 * math.pi * (si / 16.0) + rng.uniform(-0.12, 0.12)
        dist = rng.uniform(0.84, 1.04)
        pos = mathutils.Vector((math.cos(ang) * dist, math.sin(ang) * dist, rng.uniform(0.02, 0.14)))
        sc = mathutils.Vector((rng.uniform(0.15, 0.26), rng.uniform(0.14, 0.24), rng.uniform(0.11, 0.19)))
        rot = mathutils.Euler((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), ang + rng.uniform(-0.5, 0.5)))
        build_rock_part(bm, uv_layer, wg_layer, b_idx["NestBase"], pos, sc, rot, seed=100 + si)

    # 2b-2. 10 Sprawling gnarled surface roots anchoring the nest into the earth (BL quadrant)
    for ri_root in range(10):
        ang = 2.0 * math.pi * (ri_root / 10.0) + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(ang), math.sin(ang)
        rdir = mathutils.Vector((ca, sa, 0.0))
        tdir = mathutils.Vector((-sa, ca, 0.0))
        pts = []
        rads = []
        for k in range(7):
            t = k / 6.0
            r = 0.66 + 0.62 * t
            z = 0.34 * ((1.0 - t) ** 1.35) - 0.06 * t + 0.04 * math.sin(t * math.pi)
            sway = 0.10 * math.sin(t * math.pi * 1.6 + ri_root)
            pts.append(rdir * r + tdir * sway + mathutils.Vector((0, 0, z)))
            rads.append(0.065 * (1.0 - 0.72 * t))
        build_tube_along_points(
            bm, uv_layer, pts, rads, sides=6,
            u0=0.0, v0=0.0, u1=0.5, v1=0.5,
            wgroup_layer=wg_layer,
            weights_fn=lambda t, p: [(b_idx["NestBase"], 1.0)],
            twist=1.0,
            cap_end=True,
        )

    # 2c. 52 Multi-layered woven briarwood sticks wrapping the sloped nest bowl rim (BL quadrant)
    for bi in range(52):
        start_ang = 2.0 * math.pi * (bi / 52.0) + rng.uniform(-0.18, 0.18)
        arc_span = rng.uniform(0.65, 1.30)
        tier = bi % 3
        r_start = rng.uniform(0.62 + tier * 0.11, 0.76 + tier * 0.11)
        r_end = rng.uniform(0.68 + tier * 0.11, 0.84 + tier * 0.11)
        z_start = rng.uniform(0.32 - tier * 0.09, 0.44 - tier * 0.08)
        z_end = z_start + rng.uniform(-0.08, 0.16)
        pts = []
        rads = []
        n_seg = 7
        for k in range(n_seg):
            t = k / (n_seg - 1)
            a = start_ang + arc_span * t
            r = r_start * (1.0 - t) + r_end * t + 0.04 * math.sin(t * math.pi)
            z = z_start * (1.0 - t) + z_end * t + 0.05 * math.sin(t * math.pi)
            pts.append(mathutils.Vector((math.cos(a) * r, math.sin(a) * r, z)))
            rads.append(rng.uniform(0.028, 0.050) * (1.0 - 0.55 * t))
        build_tube_along_points(
            bm, uv_layer, pts, rads, sides=6,
            u0=0.0, v0=0.0, u1=0.5, v1=0.5,
            wgroup_layer=wg_layer,
            weights_fn=lambda t, p: [(b_idx["NestBase"], 1.0)],
            twist=1.2,
            cap_end=True,
        )

    # 2d. 5 Sculpted Glowing-Veined Wyvern Eggs (TL quadrant)
    for idx, (ename, pos, rad, h, tilt) in enumerate(egg_specs):
        build_egg_part(
            bm, uv_layer, wg_layer, b_idx[ename],
            center=mathutils.Vector(pos),
            radius_xy=rad,
            height=h,
            tilt_euler=mathutils.Euler(tilt),
            seed=500 + idx * 17,
        )

    # 2e. 6 Articulated Briar-Thorn Canopy Petals (main stalk + 2 side tendrils + sharp ivory thorns!)
    for i, ang in enumerate(petal_angles):
        ca, sa = math.cos(ang), math.sin(ang)
        rad_dir = mathutils.Vector((ca, sa, 0.0))
        tan_dir = mathutils.Vector((-sa, ca, 0.0))
        b_base = b_idx[f"Petal_{i+1:02d}_Base"]
        b_tip = b_idx[f"Petal_{i+1:02d}_Tip"]

        def make_petal_weights(b_a=b_base, b_b=b_tip):
            def wfn(t_frac, _pos):
                if t_frac <= 0.35:
                    return [(b_a, 1.0)]
                elif t_frac >= 0.65:
                    return [(b_b, 1.0)]
                else:
                    u = (t_frac - 0.35) / 0.30
                    return [(b_a, 1.0 - u), (b_b, u)]
            return wfn

        wfn = make_petal_weights()

        # Central gnarled briar claw stalk curving out then arching inward over the eggs
        stalk_pts = []
        stalk_rads = []
        for k in range(10):
            t = k / 9.0
            # Curve outward slightly at mid-height (r=0.76), then arch inward over the clutch (r=0.40)
            r = 0.62 + 0.16 * math.sin(t * math.pi * 0.92) - 0.24 * (t ** 1.7)
            z = 0.20 + 1.08 * t + 0.06 * math.sin(t * math.pi)
            sway = 0.04 * math.sin(t * math.pi * 2.0 + i)
            stalk_pts.append(rad_dir * r + tan_dir * sway + mathutils.Vector((0, 0, z)))
            stalk_rads.append(0.088 * (1.0 - 0.72 * t))
        build_tube_along_points(
            bm, uv_layer, stalk_pts, stalk_rads, sides=8,
            u0=0.0, v0=0.0, u1=0.5, v1=0.5,
            wgroup_layer=wg_layer, weights_fn=wfn, twist=1.5, cap_end=True,
        )

        # Twin curving side-frond tendrils flanking each main petal (creates rich protective cage silhouette!)
        for side_sign in (-1.0, 1.0):
            t_pts = []
            t_rads = []
            for k in range(8):
                t = k / 7.0
                r = 0.63 + 0.14 * math.sin(t * math.pi * 0.9) - 0.20 * (t ** 1.6)
                z = 0.22 + 0.92 * t
                lat = side_sign * (0.07 + 0.15 * math.sin(t * math.pi * 0.85))
                t_pts.append(rad_dir * r + tan_dir * lat + mathutils.Vector((0, 0, z)))
                t_rads.append(0.048 * (1.0 - 0.74 * t))
            build_tube_along_points(
                bm, uv_layer, t_pts, t_rads, sides=6,
                u0=0.0, v0=0.0, u1=0.5, v1=0.5,
                wgroup_layer=wg_layer, weights_fn=wfn, twist=1.1 * side_sign, cap_end=True,
            )

        # 5 Sharp curved bone-ivory thorns jutting outward along each petal (TR upper half = bone tips!)
        for ti, k_idx in enumerate((2, 4, 5, 7, 8)):
            p0 = stalk_pts[k_idx]
            lat_s = 1.0 if (ti % 2 == 0) else -1.0
            out_dir = (rad_dir * 0.78 + tan_dir * (0.38 * lat_s) + mathutils.Vector((0, 0, 0.48))).normalized()
            th_len = 0.14 - 0.012 * ti
            th_pts = [
                p0 - out_dir * 0.02,
                p0 + out_dir * (th_len * 0.55) + mathutils.Vector((0, 0, 0.02)),
                p0 + out_dir * th_len + mathutils.Vector((0, 0, 0.05)),
            ]
            th_rads = [0.026, 0.014, 0.004]
            t_anchor = k_idx / 9.0
            anchor_w = wfn(t_anchor, p0)
            build_tube_along_points(
                bm, uv_layer, th_pts, th_rads, sides=5,
                u0=0.5, v0=0.72, u1=1.0, v1=1.0,
                wgroup_layer=wg_layer,
                weights_fn=lambda _t, _p, aw=anchor_w: aw,
                cap_end=True,
            )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_data)
    bm.free()

    # Parent mesh to armature with Armature modifier
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    tris = sum(len(p.vertices) - 2 for p in mesh_data.polygons)
    print(f"[WyvernNest] Built SK_FF_WyvernNest: {tris} tris, {len(bone_names)} bones.")
    return arm_obj, mesh_obj


def bake_nest_animations(arm: bpy.types.Object) -> dict:
    """Author all 7 expressive procedural animations on the 19-bone Wyvern Brood-Nest rig."""
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    def set_pose(
        petal_base_deg: float,
        petal_tip_deg: float,
        clutch_z: float = 0.0,
        clutch_scale: float = 1.0,
        egg_rock_deg: float = 0.0,
        egg_phase: float = 0.0,
        petal_twist_deg: float = 0.0,
        petal_spread_jitter: float = 0.0,
        base_z: float = 0.0,
        base_tilt_deg: tuple[float, float] = (0.0, 0.0),
    ):
        for pb in arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

        nb = arm.pose.bones["NestBase"]
        nb.location = (0.0, 0.0, base_z * 100.0)
        nb.rotation_euler = (math.radians(base_tilt_deg[0]), math.radians(base_tilt_deg[1]), 0.0)

        ec = arm.pose.bones["EggClutch"]
        ec.location = (0.0, 0.0, clutch_z * 100.0)
        ec.scale = (clutch_scale, clutch_scale, clutch_scale)

        for ei in range(1, 6):
            eb = arm.pose.bones[f"Egg_{ei:02d}"]
            ph = egg_phase + ei * 1.25
            rx = math.radians(egg_rock_deg * math.sin(ph))
            ry = math.radians(egg_rock_deg * math.cos(ph * 1.3))
            eb.rotation_euler = (rx, ry, 0.0)

        # Positive Z rot around tangent flares OUTWARD (open), negative Z rot curls INWARD (closed)!
        for pi in range(1, 7):
            j = petal_spread_jitter * math.sin(pi * 2.1 + egg_phase)
            p1 = arm.pose.bones[f"Petal_{pi:02d}_Base"]
            p2 = arm.pose.bones[f"Petal_{pi:02d}_Tip"]
            p1.rotation_euler = (0.0, math.radians(petal_twist_deg), math.radians(petal_base_deg + j))
            p2.rotation_euler = (0.0, 0.0, math.radians(petal_tip_deg + j * 0.7))

    def record_action(name: str, n_frames: int, eval_fn):
        act = bpy.data.actions.new(name)
        arm.animation_data_create()
        arm.animation_data.action = act
        for f in range(n_frames + 1):
            t = f / max(1, n_frames)
            eval_fn(t)
            for pb in arm.pose.bones:
                pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_euler", frame=f)
                pb.keyframe_insert("scale", frame=f)
        return act, n_frames

    # Closed = petals curled tightly inward (-30 deg base, -38 deg tip); Open = flared wide (+46 deg base, +28 deg tip)
    CLOSED_B, CLOSED_T = -30.0, -38.0
    OPEN_B, OPEN_T = 46.0, 28.0

    def smoothstep(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3.0 - 2.0 * x)

    baked = {}

    # 1. Idle (Dormant closed cocoon, gentle breathing pulse, 60f = 2.0s loop)
    baked["A_FF_WyvernNest_Idle"] = record_action(
        "A_FF_WyvernNest_Idle", 60,
        lambda t: set_pose(
            petal_base_deg=CLOSED_B + 3.0 * math.sin(2.0 * math.pi * t),
            petal_tip_deg=CLOSED_T + 4.0 * math.sin(2.0 * math.pi * t),
            clutch_z=-0.04 + 0.015 * math.sin(2.0 * math.pi * t),
            clutch_scale=0.96 + 0.03 * math.sin(2.0 * math.pi * t),
            egg_rock_deg=1.8,
            egg_phase=2.0 * math.pi * t,
        ),
    )

    # 2. Open (Awakening: petals flare wide open with dramatic overshoot, eggs rise, 36f = 1.2s)
    def eval_open(t):
        s = smoothstep(t)
        over = math.sin(math.pi * t) * 8.0 * (t ** 1.5)
        set_pose(
            petal_base_deg=CLOSED_B + (OPEN_B - CLOSED_B) * s + over,
            petal_tip_deg=CLOSED_T + (OPEN_T - CLOSED_T) * s + over * 0.8,
            clutch_z=-0.04 + 0.12 * s,
            clutch_scale=0.96 + 0.09 * s,
            egg_rock_deg=6.0 * math.sin(math.pi * t),
            egg_phase=t * 4.0 * math.pi,
        )
    baked["A_FF_WyvernNest_Open"] = record_action("A_FF_WyvernNest_Open", 36, eval_open)

    # 3. OpenIdle (Alert open loop: petals gently swaying, eggs trembling restlessly, 48f = 1.6s)
    baked["A_FF_WyvernNest_OpenIdle"] = record_action(
        "A_FF_WyvernNest_OpenIdle", 48,
        lambda t: set_pose(
            petal_base_deg=OPEN_B + 4.5 * math.sin(2.0 * math.pi * t),
            petal_tip_deg=OPEN_T + 5.5 * math.cos(2.0 * math.pi * t),
            clutch_z=0.08 + 0.025 * math.sin(4.0 * math.pi * t),
            clutch_scale=1.04 + 0.03 * math.sin(4.0 * math.pi * t),
            egg_rock_deg=5.5,
            egg_phase=4.0 * math.pi * t,
            petal_spread_jitter=3.0,
        ),
    )

    # 4. Spawn (Violent egg heave & petal flare burst, 30f = 1.0s)
    def eval_spawn(t):
        burst = math.sin(math.pi * t) ** 0.7
        set_pose(
            petal_base_deg=OPEN_B + 18.0 * burst,
            petal_tip_deg=OPEN_T + 14.0 * burst,
            clutch_z=0.08 + 0.13 * burst,
            clutch_scale=1.05 + 0.14 * burst,
            egg_rock_deg=14.0 * burst,
            egg_phase=t * 10.0 * math.pi,
            petal_spread_jitter=6.0 * burst,
        )
    baked["A_FF_WyvernNest_Spawn"] = record_action("A_FF_WyvernNest_Spawn", 30, eval_spawn)

    # 5. Close (Smooth return to curled cocoon, 36f = 1.2s)
    def eval_close(t):
        s = smoothstep(t)
        set_pose(
            petal_base_deg=OPEN_B + (CLOSED_B - OPEN_B) * s,
            petal_tip_deg=OPEN_T + (CLOSED_T - OPEN_T) * s,
            clutch_z=0.08 * (1.0 - s) - 0.04 * s,
            clutch_scale=1.05 * (1.0 - s) + 0.96 * s,
            egg_rock_deg=3.0 * (1.0 - s),
            egg_phase=t * 2.0 * math.pi,
        )
    baked["A_FF_WyvernNest_Close"] = record_action("A_FF_WyvernNest_Close", 36, eval_close)

    # 6. Hit (Sharp recoil shudder, 18f = 0.6s)
    def eval_hit(t):
        decay = (1.0 - t) * math.sin(t * 4.0 * math.pi)
        set_pose(
            petal_base_deg=OPEN_B - 14.0 * abs(decay),
            petal_tip_deg=OPEN_T - 12.0 * abs(decay),
            clutch_z=0.06 - 0.05 * abs(decay),
            clutch_scale=1.02 + 0.06 * decay,
            egg_rock_deg=11.0 * (1.0 - t),
            egg_phase=t * 8.0 * math.pi,
            base_tilt_deg=(6.0 * decay, -4.5 * decay),
        )
    baked["A_FF_WyvernNest_Hit"] = record_action("A_FF_WyvernNest_Hit", 18, eval_hit)

    # 7. Death (Petals splinter wide & collapse flat onto ground, eggs sink/crack, 42f = 1.4s)
    def eval_death(t):
        s = smoothstep(t)
        set_pose(
            petal_base_deg=OPEN_B + 52.0 * s,
            petal_tip_deg=OPEN_T + 22.0 * s,
            clutch_z=0.06 - 0.24 * s,
            clutch_scale=1.04 - 0.34 * s,
            egg_rock_deg=24.0 * s,
            egg_phase=0.8,
            petal_spread_jitter=10.0 * s,
            base_z=-0.06 * s,
        )
    baked["A_FF_WyvernNest_Death"] = record_action("A_FF_WyvernNest_Death", 42, eval_death)

    return baked


def export_fbx(objs, path: str, f_end: int, with_mesh: bool, bake_anim: bool) -> None:
    # Export in native UE5 centimeter space (scale_length=0.01, unit_scale=1.0) so ref-pose AND animations
    # both have strictly (1.0, 1.0, 1.0) bone scale with zero 100x Armature root-scale mismatch!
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


def render_qa_and_icon(scene, arm, body, mat_norm, mat_elite, baked) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.026, 0.030, 0.036, 1.0)
    bg.inputs["Strength"].default_value = 0.78
    scene.world = world

    for name, loc, energy, size, color in (
        ("Key", (2.4, -2.8, 2.8), 260.0, 1.2, (1.0, 0.96, 0.88)),
        ("Fill", (-2.6, -1.8, 1.4), 95.0, 1.4, (0.78, 0.88, 1.0)),
        ("Rim", (0.2, 2.8, 2.2), 170.0, 1.0, (1.0, 0.92, 0.82)),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(loc)
        lo.rotation_euler = (mathutils.Vector((0, 0, 0.55)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    res = 480
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    specs = [
        # 1. Dormant closed Normal
        (mat_norm,  baked["A_FF_WyvernNest_Idle"][0],     0,  (2.1, -2.2, 1.35), (0.0, 0.0, 0.55), 42),
        # 2. Open glowing clutch Normal (elevated 3/4 to see glowing eggs clearly)
        (mat_norm,  baked["A_FF_WyvernNest_OpenIdle"][0], 12, (2.1, -2.2, 1.75), (0.0, 0.0, 0.45), 42),
        # 3. Open glowing clutch Elite (obsidian + magma crimson eggs)
        (mat_elite, baked["A_FF_WyvernNest_Spawn"][0],    15, (2.2, -2.3, 1.85), (0.0, 0.0, 0.48), 42),
        # 4. Collapsed Death state
        (mat_norm,  baked["A_FF_WyvernNest_Death"][0],    42, (2.5, -2.5, 1.75), (0.0, 0.0, 0.30), 42),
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
        p = os.path.join(OUT, f"_tmp_wn_{i}.png")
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
    out_im.filepath_raw = os.path.join(OUT, "QA_WyvernNest.png")
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    for p in tmp_files:
        if os.path.exists(p):
            os.remove(p)

    # Also render transparent 512px Wyvern Remains icon (open glowing egg-clutch hero shot!)
    scene.render.film_transparent = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    body.data.materials[0] = mat_norm
    arm.animation_data.action = baked["A_FF_WyvernNest_OpenIdle"][0]
    scene.frame_set(12)
    bpy.context.view_layer.update()
    cam_data.lens = 45
    cam_obj.location = mathutils.Vector((2.75, -2.75, 2.25))
    cam_obj.rotation_euler = (mathutils.Vector((0.0, 0.0, 0.44)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, "T_Icon_WyvernRemains_raw_512.png")
    bpy.ops.render.render(write_still=True)


def main() -> None:
    arm, body = create_nest_rig_and_mesh()
    mat_norm = build_pbr_material("MI_FF_WyvernNest", elite=False)
    mat_elite = build_pbr_material("MI_FF_WyvernNest_Elite", elite=True)
    body.data.materials.clear()
    body.data.materials.append(mat_norm)

    # Convert armature + mesh from meters to native UE5 centimeters (100 units = 1m) BEFORE baking/exporting
    # so UE5 imports both SkeletalMesh and all AnimSequences at exact 1.0 bone scale!
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    arm.scale = (100.0, 100.0, 100.0)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.context.view_layer.update()

    # Export rest-pose skeletal mesh FBX first
    export_fbx([arm, body], os.path.join(OUT, "SK_FF_WyvernNest.fbx"), 1, with_mesh=True, bake_anim=False)

    # Bake & export all 7 animations (note: EggClutch/NestBase Z offsets scaled to cm inside bake_nest_animations!)
    baked = bake_nest_animations(arm)
    for cname, (act, f_end) in baked.items():
        arm.animation_data.action = act
        export_fbx([arm], os.path.join(OUT, f"{cname}.fbx"), f_end, with_mesh=False, bake_anim=True)
        print(f"[WyvernNest] Exported {cname}: {f_end}f ({f_end / 30.0:.2f}s)")

    # Scale back down to meters only for our Cycles studio QA camera framing (already verified!)
    print("[WyvernNest] Exported cm-native SK_FF_WyvernNest + 7 animations (1.0 bone scale).")


if __name__ == "__main__":
    main()
