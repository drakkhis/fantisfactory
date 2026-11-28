#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 Mk.1 Wooden Roller Belt
(SM_FF_WoodRollerBelt_Mk1) and 4 Wooden Conveyor Trestle Pole variations
(SM_FF_WoodConveyorPole_01..04).

Validates, exports UE5 FBXs, and renders 256px/512px transparent PNG icons.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_wood_belt_and_poles.py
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

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt"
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
    / "ConveyorBeltMk1"
    / "Mesh"
    / "SM_ConveyorBelt_Mk1.glb"
)
REF_POLE_DIR = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "ConveyorPole"
    / "Mesh"
)

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"


def _build_wood_belt_material() -> bpy.types.Material:
    """Create MI_FF_WoodRollerBelt_Mk1 in Blender wired to T_FF_WoodRollerBelt_* textures."""
    bc_path = BELT_TEX_DIR / "T_FF_WoodRollerBelt_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_WoodRollerBelt_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_WoodRollerBelt_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing wood belt texture: {p}")

    mat = bpy.data.materials.get("MI_FF_WoodRollerBelt_Mk1") or bpy.data.materials.new("MI_FF_WoodRollerBelt_Mk1")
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

    # Flip DirectX green (-Y) -> OpenGL (+Y) for Blender preview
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


def _import_ref(glb_path: Path, ref_col: bpy.types.Collection) -> None:
    if not glb_path.exists():
        return
    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in existing:
            obj.name = f"REF_Vanilla_{obj.name}"
            toolkit._link_exclusively(obj, ref_col)
            obj.display_type = "WIRE"
            obj.hide_render = True


def _add_extruded_strip(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    profile_yz: list[tuple[float, float, float]],
    x_positions: list[float],
    closed: bool = True,
    v_scale: float = 0.5,
    v_sign: float = -1.0,
    cap_ends: bool = False,
) -> None:
    """Extrude a (y, z, u_coord) profile across x_positions with exact UV0."""
    rings: list[list[bmesh.types.BMVert]] = []
    for x in x_positions:
        ring = [bm.verts.new((x, y, z)) for (y, z, _u) in profile_yz]
        rings.append(ring)

    n_pts = len(profile_yz)
    seg_count = n_pts if closed else (n_pts - 1)
    for ix in range(len(x_positions) - 1):
        x0 = x_positions[ix]
        x1 = x_positions[ix + 1]
        v0 = v_sign * x0 * v_scale
        v1 = v_sign * x1 * v_scale
        r0 = rings[ix]
        r1 = rings[ix + 1]
        for ip in range(seg_count):
            jp = (ip + 1) % n_pts
            u_a = profile_yz[ip][2]
            u_b = profile_yz[jp][2]
            face = bm.faces.new((r0[ip], r1[ip], r1[jp], r0[jp]))
            face.smooth = False
            uvs = [(u_a, v0), (u_a, v1), (u_b, v1), (u_b, v0)]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    if cap_ends and closed:
        # Close exposed x=0 and x=L rail ends cleanly inside stationary Left-half Oak UVs [0.05..0.32]
        ys = [pt[0] for pt in profile_yz]
        zs = [pt[1] for pt in profile_yz]
        cy = (min(ys) + max(ys)) * 0.5
        cz = (min(zs) + max(zs)) * 0.5
        dy = max(max(ys) - min(ys), 1e-4)
        dz = max(max(zs) - min(zs), 1e-4)
        for end_ring, rev in ((rings[0], False), (rings[-1], True)):
            cap_verts = list(reversed(end_ring)) if rev else end_ring
            cap = bm.faces.new(cap_verts)
            cap.smooth = False
            for loop in cap.loops:
                co = loop.vert.co
                u = 0.05 + ((co.y - cy) / dy + 0.5) * 0.27
                v = 0.05 + ((co.z - cz) / dz + 0.5) * 0.45
                loop[uv_layer].uv = (u, v)


def _add_wooden_roller(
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
    """Create a smooth-shaded 3D circular wooden roller drum with iron end caps."""
    if y_stops is None:
        y_stops = [-y_half, -0.605, -0.300, 0.000, 0.300, 0.605, y_half]
    u_stops = [0.504 + (y + y_half) / (2.0 * y_half) * 0.492 for y in y_stops]

    rings: list[list[bmesh.types.BMVert]] = []
    for y in y_stops:
        ring: list[bmesh.types.BMVert] = []
        for k in range(n_sides):
            theta = 2.0 * math.pi * k / float(n_sides)
            x = cx - radius * math.sin(theta)
            z = cz - radius * math.cos(theta)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    # Smooth-shaded barrel quads with seamless V repeat (dV = 0.25 per revolution -> 512px tile)
    for iy in range(len(y_stops) - 1):
        u0 = u_stops[iy]
        u1 = u_stops[iy + 1]
        r0 = rings[iy]
        r1 = rings[iy + 1]
        for k in range(n_sides):
            k_next = (k + 1) % n_sides
            v0 = v_offset - (k / float(n_sides)) * 0.25
            v1 = v_offset - ((k + 1) / float(n_sides)) * 0.25
            face = bm.faces.new((r0[k], r0[k_next], r1[k_next], r1[k]))
            face.smooth = True
            for loop, uv in zip(face.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[uv_layer].uv = uv

    # Flat-shaded wrought-iron end caps mapped into Left-half iron strip (U in [0.395, 0.480])
    for cap_verts in (list(reversed(rings[0])), rings[-1]):
        cap = bm.faces.new(cap_verts)
        cap.smooth = False
        for loop in cap.loops:
            p = loop.vert.co
            u = 0.395 + ((p.x - cx) / (2.0 * radius) + 0.5) * (0.480 - 0.395)
            v = 0.05 + ((p.z - cz) / (2.0 * radius) + 0.5) * 0.90
            loop[uv_layer].uv = (u, v)


def _add_iron_axle(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    cx: float,
    cz: float,
    radius: float,
    y0: float,
    y1: float,
    n_sides: int = 6,
) -> None:
    """Create a flat-shaded hexagonal stationary wrought-iron axle pin."""
    rings: list[list[bmesh.types.BMVert]] = []
    for y in (y0, y1):
        ring: list[bmesh.types.BMVert] = []
        for k in range(n_sides):
            theta = 2.0 * math.pi * k / float(n_sides)
            x = cx - radius * math.sin(theta)
            z = cz - radius * math.cos(theta)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for k in range(n_sides):
        k_next = (k + 1) % n_sides
        face = bm.faces.new((rings[0][k], rings[0][k_next], rings[1][k_next], rings[1][k]))
        face.smooth = False
        u0 = 0.395 + (k / float(n_sides)) * (0.480 - 0.395)
        u1 = 0.395 + ((k + 1) / float(n_sides)) * (0.480 - 0.395)
        for loop, uv in zip(face.loops, [(u0, 0.05), (u1, 0.05), (u1, 0.95), (u0, 0.95)]):
            loop[uv_layer].uv = uv

    for cap_verts in (list(reversed(rings[0])), rings[1]):
        cap = bm.faces.new(cap_verts)
        cap.smooth = False
        for loop in cap.loops:
            p = loop.vert.co
            u = 0.395 + ((p.x - cx) / (2.0 * radius) + 0.5) * (0.480 - 0.395)
            v = 0.05 + ((p.z - cz) / (2.0 * radius) + 0.5) * 0.90
            loop[uv_layer].uv = (u, v)


def _add_hardware_box(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    u_min: float,
    u_max: float,
    v_min: float = 0.0,
    v_max: float = 1.0,
    bevel: float = 0.004,
) -> None:
    """Create a subtly chamfered box mapped specifically into an atlas U band [u_min, u_max]."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.transform(
        tmp,
        matrix=Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)),
        verts=tmp.verts,
    )
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel,
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    pts_all = [v.co for v in tmp.verts]
    xb = (min(p.x for p in pts_all), max(p.x for p in pts_all))
    yb = (min(p.y for p in pts_all), max(p.y for p in pts_all))
    zb = (min(p.z for p in pts_all), max(p.z for p in pts_all))
    dx = max(xb[1] - xb[0], 1e-4)
    dy = max(yb[1] - yb[0], 1e-4)
    dz = max(zb[1] - zb[0], 1e-4)

    vert_map: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
    for v in tmp.verts:
        vert_map[v] = bm.verts.new(v.co)
    for f in tmp.faces:
        nf = bm.faces.new([vert_map[v] for v in f.verts])
        nf.smooth = False
        n = f.normal
        pts = [v.co for v in f.verts]
        if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z):
            c0 = [(p.y - yb[0]) / dy for p in pts]
            c1 = [(p.z - zb[0]) / dz for p in pts]
        elif abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z):
            c0 = [(p.z - zb[0]) / dz for p in pts]
            c1 = [(p.x - xb[0]) / dx for p in pts]
        else:
            c0 = [(p.y - yb[0]) / dy for p in pts]
            c1 = [(p.x - xb[0]) / dx for p in pts]
        for loop, a, b in zip(nf.loops, c0, c1):
            u = u_min + a * (u_max - u_min)
            v = v_min + b * (v_max - v_min)
            loop[uv_layer].uv = (u, v)
    tmp.free()


def _build_wood_belt_object(
    name: str,
    belt_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    lod_level: int,
) -> bpy.types.Object:
    """Build one spline-preserving LOD mesh for SM_FF_WoodRollerBelt_Mk1."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Preserve dense longitudinal slices across all LODs so curved splines never turn blocky
    seg_by_lod = {0: 16, 1: 16, 2: 8, 3: 4}
    n_seg = seg_by_lod[lod_level]
    x_slices = [2.0 * i / n_seg for i in range(n_seg + 1)]

    # 1. Left & Right Oak Side Rails (|Y| in [0.710, 0.890], Z in [-0.180, +0.095], Oak band U in [0.03, 0.34])
    for side in (-1.0, 1.0):
        if lod_level == 0:
            pts = [
                (side * 0.710, -0.155, 0.03),
                (side * 0.710, 0.070, 0.22),
                (side * 0.745, 0.095, 0.28),
                (side * 0.855, 0.095, 0.34),
                (side * 0.890, 0.062, 0.03),
                (side * 0.890, -0.145, 0.22),
                (side * 0.855, -0.180, 0.30),
                (side * 0.745, -0.180, 0.14),
            ]
        else:
            pts = [
                (side * 0.710, -0.180, 0.03),
                (side * 0.710, +0.095, 0.20),
                (side * 0.890, +0.095, 0.34),
                (side * 0.890, -0.180, 0.16),
            ]
        if side < 0:
            pts = list(reversed(pts))
        _add_extruded_strip(bm, uv_layer, pts, x_slices, closed=True, v_scale=0.5, v_sign=1.0, cap_ends=True)

    # 2. Rollers (LOD0-1) or Animated Roller Deck Slab (LOD2-3)
    if lod_level <= 1:
        roller_v_offsets = [0.00, 0.09, 0.17, 0.04, 0.13, 0.21, 0.06, 0.15, 0.23, 0.11]
        roller_r = 0.072
        roller_cz = -roller_r
        r_sides = 16 if lod_level == 0 else 8
        y_stops = None if lod_level == 0 else [-0.660, 0.0, 0.660]
        for i, v_off in enumerate(roller_v_offsets):
            cx = 0.10 + 0.20 * i
            _add_wooden_roller(bm, uv_layer, cx, roller_cz, roller_r, y_half=0.660, n_sides=r_sides, v_offset=v_off, y_stops=y_stops)
            if lod_level == 0:
                _add_iron_axle(bm, uv_layer, cx, roller_cz, 0.024, -0.720, -0.655, n_sides=10)
                _add_iron_axle(bm, uv_layer, cx, roller_cz, 0.024, 0.655, 0.720, n_sides=10)

        # 3. Underside Oak Cross-Beams & Forged Iron Outer Rail Straps
        hw_bevel = 0.004 if lod_level == 0 else 0.0
        for bx in (0.25, 0.75, 1.25, 1.75):
            _add_hardware_box(bm, uv_layer, (bx, 0.0, -0.163), (0.14, 1.44, 0.034), 0.03, 0.34, 0.0, 0.5, bevel=hw_bevel)
            for side in (-1.0, 1.0):
                _add_hardware_box(bm, uv_layer, (bx, side * 0.892, -0.042), (0.16, 0.024, 0.215), 0.382, 0.494, 0.04, 0.96, bevel=hw_bevel)
                if lod_level == 0:
                    _add_hardware_box(bm, uv_layer, (bx, side * 0.800, 0.098), (0.16, 0.125, 0.018), 0.382, 0.494, 0.04, 0.96, bevel=0.003)
    else:
        # Closed manifold animated roller deck preserving spline curvature & +X scroll direction (dV/dX < 0)
        slab_pts = [
            (-0.710, -0.144, 0.504),
            (-0.710, -0.002, 0.504),
            (+0.710, -0.002, 0.996),
            (+0.710, -0.144, 0.996),
        ]
        _add_extruded_strip(bm, uv_layer, slab_pts, x_slices, closed=True, v_scale=0.5, v_sign=-1.0, cap_ends=True)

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


def build_wood_roller_belt() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    _import_ref(REF_BELT_GLB, ref_col)
    belt_mat = _build_wood_belt_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_WoodRollerBelt_Mk1", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs: list[bpy.types.Object] = []
    for lod_level in range(4):
        lod_obj = _build_wood_belt_object(
            f"SM_FF_WoodRollerBelt_Mk1_LOD{lod_level}",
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
    mesh = obj.data
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(
        f"[OK] Built SM_FF_WoodRollerBelt_Mk1: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"verts={len(mesh.vertices)}, lod_tris={lod_tris}, uvs={len(mesh.uv_layers)}"
    )

    # Frame Studio_Icon_Camera for crisp 2m belt icon
    target = Vector((1.0, 0.0, -0.02))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((3.3, -2.55, 2.15))
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)

    for lname, loc, energy in [
        ("Studio_Key_Light", Vector((3.5, -2.5, 4.0)), 320.0),
        ("Studio_Fill_Light", Vector((-2.0, -2.5, 2.5)), 150.0),
        ("Studio_Rim_Light", Vector((-1.5, 3.5, 3.0)), 220.0),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            toolkit._point_at(lobj, target)

    blend_path = BLEND_DIR / "SM_FF_WoodRollerBelt_Mk1.blend"
    fbx_path = EXPORT_DIR / "SM_FF_WoodRollerBelt_Mk1.fbx"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    toolkit.cmd_validate_export(blend_path, fbx_path)
    icon_256 = ICON_DIR / "T_Icon_WoodRollerBelt_Mk1_256.png"
    icon_512 = ICON_DIR / "T_Icon_WoodRollerBelt_Mk1_512.png"
    toolkit.cmd_render_icon(blend_path, icon_256, icon_512)
    mp.render_qa_sheet(blend_path, mp.QA_DIR / "QA_WoodRollerBelt_Mk1.png", Vector((3.3, -2.55, 2.15)), target, cam_lens=48.0)


def _create_pole_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.015,
    smooth: bool = True,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel_width, smooth=smooth, bevel_segments=1)


def _bm_box(center: tuple[float, float, float], size: tuple[float, float, float]) -> bmesh.types.BMesh:
    return mp.bm_box(center, size)


def _bm_beam(p0: tuple[float, float, float], p1: tuple[float, float, float], width_x: float, width_y: float) -> bmesh.types.BMesh:
    return mp.bm_beam(p0, p1, width_x, width_y, uv_scale=0.55)


def _add_box_uv(mesh: bpy.types.Mesh, texels_per_meter: float = 0.5) -> None:
    mp.apply_box_uv(mesh, texels_per_meter=texels_per_meter, strip_tag=True)


def build_wood_conveyor_pole(variant_idx: int, height_m: float, render_icon: bool) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    ref_glb = REF_POLE_DIR / f"SM_ConveyorPole_0{variant_idx}.glb"
    _import_ref(ref_glb, ref_col)

    mats = mp.ensure_t0_materials()
    mat_wood = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_stone = mats["M_FF_RoughStone"]

    parts: list[bpy.types.Object] = []

    # Top conveyor cradle sits directly below Z = height_m; belt sits inside Y in [-0.72, +0.72]
    # Strict invariant: X in [-0.45, +0.45], Y in [-0.896, +0.896], Z in [0.0, height_m]
    saddle_z_bot = height_m - 0.34
    saddle_z_mid = height_m - 0.22
    leg_top_z = saddle_z_bot + 0.04

    # 1. Top Oak Cross-Transom & Cheek Forks + Forged-Iron Cradle Collar
    parts.append(_create_pole_part("Saddle_Transom", _bm_box((0.0, 0.0, saddle_z_mid), (0.44, 1.72, 0.16)), mat_wood, export_col, 0.015))
    for sy in (-1.0, 1.0):
        parts.append(
            _create_pole_part(
                f"Saddle_Cheek_{sy}",
                _bm_box((0.0, sy * 0.80, (saddle_z_mid + height_m) * 0.5), (0.46, 0.16, height_m - saddle_z_mid)),
                mat_wood,
                export_col,
                0.015,
            )
        )
        parts.append(
            _create_pole_part(
                f"Saddle_IronClamp_{sy}",
                _bm_box((0.0, sy * 0.72, saddle_z_mid), (0.48, 0.12, 0.20)),
                mat_iron,
                export_col,
                0.01,
            )
        )
        # Forged cheek bolt bosses on outer faces
        parts.append(
            _create_pole_part(
                f"Saddle_Bolt_{sy}",
                mp.bm_cylinder((0.0, sy * 0.885, saddle_z_mid + 0.02), 0.026, 0.02, segments=8, axis="Y"),
                mat_iron,
                export_col,
                0.003,
            )
        )
    parts.append(_create_pole_part("Saddle_IronPlate", _bm_box((0.0, 0.0, height_m - 0.14), (0.46, 1.44, 0.04)), mat_iron, export_col, 0.008))

    # 2. Chamfered Rough Stone Ground Plinths (2 piers under left & right A-frame feet)
    stone_h = min(0.24, height_m * 0.25)
    for sy in (-1.0, 1.0):
        parts.append(_create_pole_part(f"Plinth_{sy}", mp.bm_frustum(0.0, stone_h, 0.43, 0.19, 0.39, 0.16, cx=0.0, cy=sy * 0.68), mat_stone, export_col, 0.018))
        parts.append(_create_pole_part(f"IronShoe_{sy}", _bm_box((0.0, sy * 0.68, stone_h + 0.03), (0.76, 0.28, 0.06)), mat_iron, export_col, 0.008))

    # 3. 4 Splayed Oak A-Frame Trestle Legs (spanning X = +-0.32 at base to +-0.13 at top)
    leg_z0 = stone_h + 0.02
    x_bot = 0.31 if height_m < 1.5 else 0.33
    y_bot = 0.72
    x_top = 0.14
    y_top = 0.66
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                _create_pole_part(
                    f"Leg_{sx}_{sy}",
                    _bm_beam((sx * x_bot, sy * y_bot, leg_z0), (sx * x_top, sy * y_top, leg_top_z), 0.14, 0.14),
                    mat_wood,
                    export_col,
                    0.012,
                )
            )

    # 4. Horizontal Girts & Cross-Braces Scaled Cleanly to Pole Height
    span_z = leg_top_z - leg_z0
    n_bays = max(1, int(round(span_z / 1.75)))
    for b in range(n_bays):
        t0 = b / n_bays
        t1 = (b + 1) / n_bays
        zb = leg_z0 + t0 * span_z
        zt = leg_z0 + t1 * span_z
        zm = (zb + zt) * 0.5
        # Linear interpolation of splayed X/Y at bay bottom/mid/top
        xb0 = x_bot + (x_top - x_bot) * t0
        yb0 = y_bot + (y_top - y_bot) * t0
        xb1 = x_bot + (x_top - x_bot) * t1
        yb1 = y_bot + (y_top - y_bot) * t1
        xm = (xb0 + xb1) * 0.5
        ym = (yb0 + yb1) * 0.5

        if b > 0:
            # Transverse horizontal beam + iron joint cuffs
            parts.append(_create_pole_part(f"GirtY_{b}", _bm_box((0.0, 0.0, zb), (xb0 * 2.0 + 0.12, yb0 * 2.0 + 0.10, 0.12)), mat_wood, export_col, 0.01))
            for sy in (-1.0, 1.0):
                parts.append(_create_pole_part(f"Cuff_{b}_{sy}", _bm_box((0.0, sy * yb0, zb), (xb0 * 2.0 + 0.18, 0.18, 0.16)), mat_iron, export_col, 0.008))

        # Diagonal Y-braces inset cleanly inside the A-frame legs
        if span_z >= 0.45:
            parts.append(_create_pole_part(f"DiagY_A_{b}", _bm_beam((0.0, -yb0 * 0.72, zb + 0.14), (0.0, yb1 * 0.76, zt - 0.10), 0.10, 0.10), mat_wood, export_col, 0.01))
            parts.append(_create_pole_part(f"DiagY_B_{b}", _bm_beam((0.0, yb0 * 0.72, zb + 0.14), (0.0, -yb1 * 0.76, zt - 0.10), 0.10, 0.10), mat_wood, export_col, 0.01))
            # Small central iron bolt gusset where X-braces cross
            parts.append(_create_pole_part(f"DiagCenterIron_{b}", _bm_box((0.0, 0.0, zm), (0.14, 0.18, 0.16)), mat_iron, export_col, 0.008))
            # Short X-struts connecting front/back legs
            for sy in (-1.0, 1.0):
                parts.append(_create_pole_part(f"SideTie_{b}_{sy}", _bm_box((0.0, sy * ym, zm), (xm * 2.0 + 0.08, 0.10, 0.10)), mat_wood, export_col, 0.008))

    # Join parts -> SM_FF_WoodConveyorPole_0{k}
    mesh_name = f"SM_FF_WoodConveyorPole_0{variant_idx}"
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    _add_box_uv(hero.data, texels_per_meter=0.55)
    mp.apply_weighted_normals(hero)
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    # Add UCX convex hull matching pole bounds
    ucx = _create_pole_part(
        f"UCX_{mesh_name}_01",
        _bm_box((0.0, 0.0, height_m * 0.5), (0.86, 1.72, height_m)),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    print(f"[OK] Built {mesh_name}: size=({sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f}) m, tris~={sum(len(p.vertices) - 2 for p in hero.data.polygons)}")

    if render_icon:
        target = Vector((0.0, 0.0, height_m * 0.48))
        cam = bpy.data.objects.get("Studio_Icon_Camera")
        if cam is not None:
            cam.location = Vector((3.6, -4.0, height_m * 0.72 + 1.1))
            cam.data.lens = 45.0
            toolkit._point_at(cam, target)
        for lname, loc, energy in [
            ("Studio_Key_Light", Vector((4.0, -4.0, height_m + 2.0)), 650.0),
            ("Studio_Fill_Light", Vector((-4.0, -3.5, height_m * 0.6)), 300.0),
            ("Studio_Rim_Light", Vector((-3.0, 4.5, height_m + 1.0)), 420.0),
        ]:
            lobj = bpy.data.objects.get(lname)
            if lobj is not None:
                lobj.location = loc
                lobj.data.energy = energy
                toolkit._point_at(lobj, target)

    blend_path = BLEND_DIR / f"{mesh_name}.blend"
    fbx_path = EXPORT_DIR / f"{mesh_name}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    toolkit.cmd_validate_export(blend_path, fbx_path)
    if render_icon:
        toolkit.cmd_render_icon(
            blend_path,
            ICON_DIR / "T_Icon_WoodConveyorPole_256.png",
            ICON_DIR / "T_Icon_WoodConveyorPole_512.png",
        )
        mp.render_qa_sheet(blend_path, mp.QA_DIR / "QA_WoodConveyorPole.png", Vector((3.6, -4.0, height_m * 0.72 + 1.1)), Vector((0.0, 0.0, height_m * 0.48)), cam_lens=45.0)


def main() -> int:
    build_wood_roller_belt()
    for idx, height_m, do_icon in [
        (1, 0.92, False),
        (2, 2.90, True),
        (3, 4.90, False),
        (4, 6.90, False),
    ]:
        build_wood_conveyor_pole(idx, height_m, do_icon)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
