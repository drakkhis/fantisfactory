#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 conveyor belt & stackable portal:
  1. SM_FF_IronRollerBelt_Mk2       (Build_ConveyorBeltMk2_C)
  2. SM_FF_IronConveyorPole_Stackable (Build_ConveyorPoleStackable_C)

Strict invariants preserved:
  - Belt bounds X [0.00, 2.00], Y [-0.89, +0.89], Z [-0.18, +0.16]
  - Exact U=0.500 atlas split: left stationary iron channels/straps, right scrolling rollers
  - Alpha=255 BaseColor, dV=0.25 roller wrap, <= 5k tris
  - Stackable pole bounds match vanilla ConveyorPoleMulti_01_static (X [-0.43,+0.43], Y [-1.25,+1.25], Z [-0.10,+3.07])

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_iron_belt_and_stackable_pole.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "iron_roller_belt"
REF_BELT_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "ConveyorBeltMk2"
    / "Mesh"
    / "SM_ConveyorBelt_Mk2.glb"
)
REF_POLE_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "ConveyorPoleStackable"
    / "Mesh"
    / "ConveyorPoleMulti_01_static.glb"
)

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
ICON_DIR = EXPORT_DIR / "icons"


def _build_iron_belt_material() -> bpy.types.Material:
    bc_path = BELT_TEX_DIR / "T_FF_IronRollerBelt_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_IronRollerBelt_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_IronRollerBelt_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing iron belt texture: {p}")

    mat = bpy.data.materials.get("MI_FF_IronRollerBelt_Mk2") or bpy.data.materials.new("MI_FF_IronRollerBelt_Mk2")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 260)
    tex_bc.image = toolkit._load_image(bc_path, "sRGB")
    nt.links.new(tc.outputs["UV"], tex_bc.inputs["Vector"])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_mreo = nt.nodes.new("ShaderNodeTexImage")
    tex_mreo.location = (-560, -20)
    tex_mreo.image = toolkit._load_image(mreo_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_mreo.inputs["Vector"])

    sep_m = nt.nodes.new("ShaderNodeSeparateColor")
    sep_m.location = (-260, -20)
    nt.links.new(tex_mreo.outputs["Color"], sep_m.inputs["Color"])
    nt.links.new(sep_m.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_m.outputs["Green"], bsdf.inputs["Roughness"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.location = (-560, -320)
    tex_n.image = toolkit._load_image(n_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_n.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -320)
    nt.links.new(tex_n.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-120, -340)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])

    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -320)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])

    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (60, -140)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _add_extruded_strip(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    profile_yz: list[tuple[float, float, float]],
    x_positions: list[float],
    v_scale: float = 0.5,
    v_sign: float = 1.0,
) -> None:
    rings: list[list[bmesh.types.BMVert]] = [
        [bm.verts.new((x, y, z)) for (y, z, _u) in profile_yz] for x in x_positions
    ]
    n_pts = len(profile_yz)
    for ix in range(len(x_positions) - 1):
        v0 = v_sign * x_positions[ix] * v_scale
        v1 = v_sign * x_positions[ix + 1] * v_scale
        r0, r1 = rings[ix], rings[ix + 1]
        for ip in range(n_pts):
            jp = (ip + 1) % n_pts
            u_a, u_b = profile_yz[ip][2], profile_yz[jp][2]
            face = bm.faces.new((r0[ip], r1[ip], r1[jp], r0[jp]))
            face.smooth = False
            for loop, uv in zip(face.loops, [(u_a, v0), (u_a, v1), (u_b, v1), (u_b, v0)]):
                loop[uv_layer].uv = uv

    # Cap exposed x=0 and x=L channel ends inside inner-face iron band U in [0.02, 0.08]
    ys = [pt[0] for pt in profile_yz]
    zs = [pt[1] for pt in profile_yz]
    cy, cz = (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
    dy, dz = max(max(ys) - min(ys), 1e-4), max(max(zs) - min(zs), 1e-4)
    for end_ring, rev in ((rings[0], False), (rings[-1], True)):
        cap = bm.faces.new(list(reversed(end_ring)) if rev else end_ring)
        cap.smooth = False
        for loop in cap.loops:
            co = loop.vert.co
            u = 0.02 + ((co.y - cy) / dy + 0.5) * 0.06
            v = 0.05 + ((co.z - cz) / dz + 0.5) * 0.45
            loop[uv_layer].uv = (u, v)


def _add_iron_roller(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    cx: float,
    cz: float,
    radius: float,
    y_half: float,
    n_sides: int,
    v_offset: float,
    y_stops: list[float] | None = None,
) -> None:
    if y_stops is None:
        y_stops = [-y_half, -0.58, -0.29, 0.00, 0.29, 0.58, y_half]
    u_stops = [0.504 + (y + y_half) / (2.0 * y_half) * 0.492 for y in y_stops]

    rings: list[list[bmesh.types.BMVert]] = []
    for y in y_stops:
        ring = []
        for k in range(n_sides):
            theta = 2.0 * math.pi * k / float(n_sides)
            x = cx - radius * math.sin(theta)
            z = cz - radius * math.cos(theta)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    # Smooth drum barrel mapped to U in [0.504, 0.996], dV = 0.25 per rev (dV/dX < 0 on top)
    for iy in range(len(y_stops) - 1):
        u0, u1 = u_stops[iy], u_stops[iy + 1]
        r0, r1 = rings[iy], rings[iy + 1]
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            v0 = v_offset - (k / float(n_sides)) * 0.25
            v1 = v_offset - ((k + 1) / float(n_sides)) * 0.25
            face = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            face.smooth = True
            for loop, uv in zip(face.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[uv_layer].uv = uv

    for cap_verts in (list(reversed(rings[0])), rings[-1]):
        cap = bm.faces.new(cap_verts)
        cap.smooth = False
        for loop in cap.loops:
            p = loop.vert.co
            u = 0.395 + ((p.x - cx) / (2.0 * radius) + 0.5) * 0.085
            v = 0.05 + ((p.z - cz) / (2.0 * radius) + 0.5) * 0.90
            loop[uv_layer].uv = (u, v)


def _add_hex_axle(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    cx: float,
    cz: float,
    radius: float,
    y0: float,
    y1: float,
) -> None:
    n_sides = 8
    rings = []
    for y in (y0, y1):
        ring = []
        for k in range(n_sides):
            theta = 2.0 * math.pi * k / float(n_sides)
            ring.append(bm.verts.new((cx - radius * math.sin(theta), y, cz - radius * math.cos(theta))))
        rings.append(ring)

    for k in range(n_sides):
        kn = (k + 1) % n_sides
        face = bm.faces.new((rings[0][k], rings[0][kn], rings[1][kn], rings[1][k]))
        face.smooth = False
        u0 = 0.395 + (k / float(n_sides)) * 0.085
        u1 = 0.395 + ((k + 1) / float(n_sides)) * 0.085
        for loop, uv in zip(face.loops, [(u0, 0.05), (u1, 0.05), (u1, 0.95), (u0, 0.95)]):
            loop[uv_layer].uv = uv

    for cap_verts in (list(reversed(rings[0])), rings[1]):
        cap = bm.faces.new(cap_verts)
        cap.smooth = False
        for loop in cap.loops:
            p = loop.vert.co
            loop[uv_layer].uv = (0.395 + ((p.x - cx) / (2.0 * radius) + 0.5) * 0.085, 0.5)


def _add_hw_box(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    u_min: float,
    u_max: float,
    bevel: float = 0.004,
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)), verts=tmp.verts)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    pts_all = [v.co for v in tmp.verts]
    xb = (min(p.x for p in pts_all), max(p.x for p in pts_all))
    yb = (min(p.y for p in pts_all), max(p.y for p in pts_all))
    zb = (min(p.z for p in pts_all), max(p.z for p in pts_all))
    dx, dy, dz = max(xb[1] - xb[0], 1e-4), max(yb[1] - yb[0], 1e-4), max(zb[1] - zb[0], 1e-4)

    vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.smooth = False
        n = f.normal
        pts = [v.co for v in f.verts]
        if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z):
            c0, c1 = [(p.y - yb[0]) / dy for p in pts], [(p.z - zb[0]) / dz for p in pts]
        elif abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z):
            c0, c1 = [(p.z - zb[0]) / dz for p in pts], [(p.x - xb[0]) / dx for p in pts]
        else:
            c0, c1 = [(p.y - yb[0]) / dy for p in pts], [(p.x - xb[0]) / dx for p in pts]
        for loop, a, b in zip(nf.loops, c0, c1):
            loop[uv_layer].uv = (u_min + a * (u_max - u_min), 0.04 + b * 0.92)
    tmp.free()


def _build_iron_belt_object(
    name: str,
    belt_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    lod_level: int,
) -> bpy.types.Object:
    """Build one spline-preserving LOD mesh for SM_FF_IronRollerBelt_Mk2."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Preserve dense longitudinal slices across all LODs so curved splines never turn blocky
    seg_by_lod = {0: 16, 1: 16, 2: 8, 3: 4}
    n_seg = seg_by_lod[lod_level]
    x_slices = [2.0 * i / float(n_seg) for i in range(n_seg + 1)]

    # 1. Wrought-Iron Side Rails (|Y| in [0.715, 0.888], Z in [-0.178, +0.130])
    for side in (-1.0, 1.0):
        if lod_level == 0:
            pts = [
                (side * 0.715, -0.155, 0.02),
                (side * 0.715, 0.095, 0.08),
                (side * 0.750, 0.130, 0.29),
                (side * 0.858, 0.130, 0.36),
                (side * 0.888, 0.092, 0.275),
                (side * 0.888, -0.140, 0.105),
                (side * 0.852, -0.178, 0.07),
                (side * 0.750, -0.178, 0.02),
            ]
        else:
            pts = [
                (side * 0.715, -0.178, 0.02),
                (side * 0.715, +0.130, 0.09),
                (side * 0.888, +0.130, 0.275),
                (side * 0.888, -0.178, 0.105),
            ]
        if side < 0:
            pts = list(reversed(pts))
        _add_extruded_strip(bm, uv_layer, pts, x_slices, v_scale=0.5, v_sign=1.0)

    # 2. Fluted Wrought-Iron Rollers (LOD0-1) or Animated Roller Deck Slab (LOD2-3)
    if lod_level <= 1:
        roller_r = 0.080
        roller_cz = -roller_r
        v_offsets = [0.00, 0.08, 0.16, 0.04, 0.12, 0.20, 0.06, 0.14]
        r_sides = 14 if lod_level == 0 else 8
        y_stops = None if lod_level == 0 else [-0.665, 0.0, 0.665]
        for i, v_off in enumerate(v_offsets):
            cx = 0.125 + 0.25 * i
            _add_iron_roller(bm, uv_layer, cx, roller_cz, roller_r, y_half=0.665, n_sides=r_sides, v_offset=v_off, y_stops=y_stops)
            if lod_level == 0:
                _add_hex_axle(bm, uv_layer, cx, roller_cz, 0.028, -0.725, -0.660)
                _add_hex_axle(bm, uv_layer, cx, roller_cz, 0.028, 0.660, 0.725)

        # 3. Structural Wrought-Iron Under-Truss Crossbars & Side Gussets
        hw_bevel = 0.004 if lod_level == 0 else 0.0
        for bx in (0.25, 0.75, 1.25, 1.75):
            _add_hw_box(bm, uv_layer, (bx, 0.0, -0.158), (0.072, 1.44, 0.042), 0.385, 0.492, bevel=hw_bevel)
            for side in (-1.0, 1.0):
                _add_hw_box(bm, uv_layer, (bx, side * 0.892, -0.022), (0.14, 0.022, 0.245), 0.385, 0.492, bevel=hw_bevel)
                if lod_level == 0:
                    _add_hw_box(bm, uv_layer, (bx, side * 0.804, 0.136), (0.14, 0.120, 0.020), 0.385, 0.492, bevel=0.003)
    else:
        slab_pts = [
            (-0.715, -0.160, 0.504),
            (-0.715, -0.002, 0.504),
            (+0.715, -0.002, 0.996),
            (+0.715, -0.160, 0.996),
        ]
        _add_extruded_strip(bm, uv_layer, slab_pts, x_slices, v_scale=0.5, v_sign=-1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= math.radians(38.0):
            e.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(belt_mat)

    obj = bpy.data.objects.new(name, mesh)
    toolkit._link_exclusively(obj, export_col)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    mp.apply_weighted_normals(obj)

    mesh.uv_layers.new(name="Lightmap")
    mesh.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.uv_layers.active_index = 0
    return obj


def build_iron_roller_belt() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_BELT_GLB, ref_col)
    belt_mat = _build_iron_belt_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_IronRollerBelt_Mk2", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs: list[bpy.types.Object] = []
    for lod_level in range(4):
        lod_obj = _build_iron_belt_object(
            f"SM_FF_IronRollerBelt_Mk2_LOD{lod_level}",
            belt_mat,
            export_col,
            lod_level,
        )
        lod_obj.parent = lod_root
        if lod_level > 0:
            lod_obj.hide_render = True
        lod_objs.append(lod_obj)

    bpy.context.view_layer.update()
    obj = lod_objs[0]
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(
        f"[OK] Built SM_FF_IronRollerBelt_Mk2: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"lod_tris={lod_tris}"
    )

    target = Vector((1.0, 0.0, -0.02))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((3.3, -2.55, 2.15))
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)
    for lname, loc, energy in [
        ("Studio_Key_Light", Vector((3.5, -2.5, 4.0)), 340.0),
        ("Studio_Fill_Light", Vector((-2.0, -2.5, 2.5)), 160.0),
        ("Studio_Rim_Light", Vector((-1.5, 3.5, 3.0)), 240.0),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            toolkit._point_at(lobj, target)

    blend_path = BLEND_DIR / "SM_FF_IronRollerBelt_Mk2.blend"
    fbx_path = EXPORT_DIR / "SM_FF_IronRollerBelt_Mk2.fbx"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    toolkit.cmd_validate_export(blend_path, fbx_path)
    toolkit.cmd_render_icon(
        blend_path,
        ICON_DIR / "T_Icon_IronRollerBelt_Mk2_256.png",
        ICON_DIR / "T_Icon_IronRollerBelt_Mk2_512.png",
    )
    mp.render_qa_sheet(
        blend_path,
        mp.QA_T2_DIR / "QA_SM_FF_IronRollerBelt_Mk2.png",
        Vector((3.3, -2.55, 2.15)),
        target,
        cam_lens=48.0,
    )


def build_stackable_iron_pole() -> None:
    """Stackable riveted wrought-iron & stone conveyor portal matching ConveyorPoleMulti_01_static."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_POLE_GLB, ref_col)

    mats = mp.ensure_t2_materials()
    stone, iron, steel = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped dressed-stone footing pads on both sides (Y = +-1.08m), center clear for belt
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"SPole_FootStone_{sy}", mp.bm_frustum(-0.10, 0.28, 0.42, 0.19, 0.36, 0.16, 0.0, sy * 1.08), stone, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"SPole_FootShoe_{sy}", mp.bm_box((0.0, sy * 1.08, 0.30), (0.76, 0.30, 0.08)), iron, export_col, 0.01, bevel_segments=1))
        # Twin vertical H-channel iron side uprights (X = +-0.26, Y = +-1.08, Z = 0.28..2.98)
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"SPole_Post_{sx}_{sy}", mp.bm_box((sx * 0.26, sy * 1.08, 1.63), (0.14, 0.16, 2.70)), iron, export_col, 0.012, bevel_segments=1))
        # Diagonal side X-braces between front/back uprights
        parts.append(mp.create_part(f"SPole_BraceA_{sy}", mp.bm_beam((-0.24, sy * 1.08, 0.42), (0.24, sy * 1.08, 2.66), 0.07, 0.09), iron, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"SPole_BraceB_{sy}", mp.bm_beam((0.24, sy * 1.08, 0.42), (-0.24, sy * 1.08, 2.66), 0.07, 0.09), iron, export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part(f"SPole_MidCollar_{sy}", mp.bm_box((0.0, sy * 1.08, 1.54), (0.70, 0.22, 0.14)), iron, export_col, 0.008, bevel_segments=1))
        # Top cheek walls & steel stacking alignment lugs (Z = 2.66..3.06)
        parts.append(mp.create_part(f"SPole_TopCheek_{sy}", mp.bm_box((0.0, sy * 1.06, 2.86), (0.82, 0.24, 0.38)), iron, export_col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"SPole_StackPeg_{sy}", mp.bm_cylinder((0.0, sy * 1.08, 3.04), 0.08, 0.06, 12, "Z"), steel, export_col, 0.005, bevel_segments=1))

        # Exterior wrought-iron climbing ladder matching BP_LadderComponent (Y = +-1.22)
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"SPole_LadderRail_{sy}_{sx}", mp.bm_box((sx * 0.21, sy * 1.22, 1.62), (0.045, 0.045, 2.66)), iron, export_col, 0.005, bevel_segments=1))
        for ri in range(8):
            rz = 0.42 + ri * 0.33
            parts.append(mp.create_part(f"SPole_Rung_{sy}_{ri}", mp.bm_cylinder((0.0, sy * 1.22, rz), 0.018, 0.40, 8, "X"), steel, export_col, 0.0, bevel_segments=1))

    # 2. Low base sill tie (leaves Z > 0.12 completely open for ground-level belts) & Upper Conveyor Saddle Transom
    parts.append(mp.create_part("SPole_BotSill", mp.bm_box((0.0, 0.0, 0.02), (0.64, 2.08, 0.16)), iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("SPole_TopTransom", mp.bm_box((0.0, 0.0, 2.74), (0.76, 2.18, 0.20)), iron, export_col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("SPole_TopWearPlate", mp.bm_box((0.0, 0.0, 2.85), (0.82, 1.72, 0.04)), steel, export_col, 0.006, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"SPole_Knee_{sy}", mp.bm_beam((0.0, sy * 0.98, 2.28), (0.0, sy * 0.62, 2.70), 0.11, 0.09), iron, export_col, 0.008, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_IronConveyorPole_Stackable_01", (0.0, -1.08, 1.48), (0.82, 0.34, 3.10)),
        ("UCX_SM_FF_IronConveyorPole_Stackable_02", (0.0, 1.08, 1.48), (0.82, 0.34, 3.10)),
        ("UCX_SM_FF_IronConveyorPole_Stackable_03", (0.0, 0.0, 2.85), (0.82, 2.40, 0.42)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((4.8, -5.0, 5.2)), 900.0, 3.5),
        ("Studio_Fill_Light", Vector((-4.8, -3.5, 3.2)), 420.0, 4.5),
        ("Studio_Rim_Light", Vector((-3.5, 5.2, 4.8)), 620.0, 3.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IronConveyorPole_Stackable",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((4.6, -4.8, 3.35)),
        target=Vector((0.0, 0.0, 1.48)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_IronConveyorPole_Stackable.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronConveyorPole_Stackable.fbx",
        icon_256=ICON_DIR / "T_Icon_IronConveyorPole_Stackable_256.png",
        icon_512=ICON_DIR / "T_Icon_IronConveyorPole_Stackable_512.png",
        cam_lens=46.0,
        texels_per_meter=0.55,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_IronConveyorPole_Stackable.png",
    )


def main() -> int:
    build_iron_roller_belt()
    build_stackable_iron_pole()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
