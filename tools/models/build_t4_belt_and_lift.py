#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Belt & Vertical Lift Logistics (Step 4.4):
  1. SM_FF_ClockworkTrackBelt_Mk3 (Build_ConveyorBeltMk3_C):
       - Bounds X [0.00, 2.00], Y [-0.895, +0.895], Z [-0.19, +0.22]
       - 4 LODs via LOD_SM_FF_ClockworkTrackBelt_Mk3 (LodGroup)
       - Exact U=0.500 atlas split matching MM_ConveyorBelt:
           U < 0.5:  stationary sculpted brass/iron channel rails, gold flange lip, bolted straps
           U >= 0.5: scrolling articulated track ribbon (dV = -0.5 per m, forward chevron inlays)
       - Material slot: MI_FF_ClockworkTrackBelt_Mk3 (parent MI_ConveyorBelt_Mk3_01, 0 ShaderMaps)
  2. SM_FF_ClockworkLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf} (Build_ConveyorLiftMk3_C):
       - Exact vanilla bounds preserved for drop-in snapping + shelf animation
       - Dark basalt plinth, mahogany & wrought-iron hoist cheeks, Sun-Gold trim, spur gears,
         cyan indicator pips, and recessed M_FF_PortVoid behind port hoods
       - Composite Icon & QA: T_Icon_ClockworkLift_Mk3_{256,512}.png + QA_SM_FF_ClockworkLift_Mk3.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_belt_and_lift.py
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

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "clockwork_track_belt"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "logistics"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

BELT_LIGHTS = [
    ("Studio_Key_Light", Vector((3.5, -2.5, 4.0)), 340.0),
    ("Studio_Fill_Light", Vector((-2.0, -2.5, 2.5)), 160.0),
    ("Studio_Rim_Light", Vector((-1.5, 3.5, 3.0)), 240.0),
]

LIFT_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.5, 11.5)), 2600.0, 6.0),
    ("Studio_Fill_Light", Vector((-9.0, -6.5, 7.5)), 1100.0, 7.5),
    ("Studio_Rim_Light", Vector((-6.0, 9.5, 10.5)), 1400.0, 5.5),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 38.0,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1, smooth=smooth, sharp_angle_deg=sharp_deg)


def _build_clockwork_belt_preview_material() -> bpy.types.Material:
    name = "MI_FF_ClockworkTrackBelt_Mk3"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    bc_path = BELT_TEX_DIR / "T_FF_ClockworkTrackBelt_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_ClockworkTrackBelt_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_ClockworkTrackBelt_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing Clockwork Track Belt texture: {p}")

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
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
    sep_m.location = (-280, -20)
    nt.links.new(tex_mreo.outputs["Color"], sep_m.inputs["Color"])
    nt.links.new(sep_m.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_m.outputs["Green"], bsdf.inputs["Roughness"])

    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.location = (-60, 120)
    em_mul.inputs[1].default_value = 1.8
    nt.links.new(sep_m.outputs["Blue"], em_mul.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (0.10, 0.78, 1.0, 1.0)
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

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
    comb_n.location = (40, -320)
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
        pts = [v.co for v in f.verts]
        n = f.normal
        if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z):
            c0, c1 = [(p.y - yb[0]) / dy for p in pts], [(p.z - zb[0]) / dz for p in pts]
        elif abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z):
            c0, c1 = [(p.z - zb[0]) / dz for p in pts], [(p.x - xb[0]) / dx for p in pts]
        else:
            c0, c1 = [(p.y - yb[0]) / dy for p in pts], [(p.x - xb[0]) / dx for p in pts]
        for loop, a, b in zip(nf.loops, c0, c1):
            loop[uv_layer].uv = (u_min + a * (u_max - u_min), 0.04 + b * 0.92)
    tmp.free()


def _add_drive_roller(
    bm: bmesh.types.BMesh,
    uv_layer: bmesh.types.BMLayerItem,
    cx: float,
    cz: float,
    radius: float,
    y_half: float,
    n_sides: int,
) -> None:
    rings = []
    for y in (-y_half, y_half):
        ring = []
        for k in range(n_sides):
            th = 2.0 * math.pi * k / float(n_sides)
            ring.append(bm.verts.new((cx - radius * math.sin(th), y, cz - radius * math.cos(th))))
        rings.append(ring)
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        f = bm.faces.new((rings[0][k], rings[0][kn], rings[1][kn], rings[1][k]))
        f.smooth = True
        for loop, uv in zip(f.loops, ((0.39, 0.1), (0.39, 0.9), (0.48, 0.9), (0.48, 0.1))):
            loop[uv_layer].uv = uv


def _build_clockwork_belt_object(
    name: str,
    belt_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    lod_level: int,
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    seg_by_lod = {0: 16, 1: 16, 2: 8, 3: 4}
    n_seg = seg_by_lod[lod_level]
    x_slices = [2.0 * i / float(n_seg) for i in range(n_seg + 1)]

    # 1. Sculpted Wrought-Iron & Riveted Brass Side Rails (|Y| in [0.715, 0.895], Z in [-0.185, +0.165])
    for side in (-1.0, 1.0):
        if lod_level == 0:
            pts = [
                (side * 0.715, -0.155, 0.02),
                (side * 0.715, 0.105, 0.08),
                (side * 0.752, 0.155, 0.29),
                (side * 0.862, 0.155, 0.36),
                (side * 0.895, 0.105, 0.275),
                (side * 0.895, -0.145, 0.105),
                (side * 0.855, -0.185, 0.07),
                (side * 0.752, -0.185, 0.02),
            ]
        else:
            pts = [
                (side * 0.715, -0.185, 0.02),
                (side * 0.715, +0.155, 0.09),
                (side * 0.895, +0.155, 0.275),
                (side * 0.895, -0.185, 0.105),
            ]
        if side < 0:
            pts = list(reversed(pts))
        _add_extruded_strip(bm, uv_layer, pts, x_slices, v_scale=0.5, v_sign=1.0)

    # 2. Scrolling Articulated Clockwork Track Belt Ribbon (|Y| <= 0.715, Z in [-0.145, 0.00])
    #    Top surface uses dV/dX = -0.5 (v_sign=-1.0) matching vanilla SM_ConveyorBelt_Mk3!
    if lod_level == 0:
        deck_pts = [
            (-0.715, -0.135, 0.504),
            (-0.715, -0.025, 0.515),
            (-0.675, -0.002, 0.525),
            (+0.675, -0.002, 0.975),
            (+0.715, -0.025, 0.985),
            (+0.715, -0.135, 0.996),
        ]
    else:
        deck_pts = [
            (-0.715, -0.140, 0.504),
            (-0.715, -0.002, 0.504),
            (+0.715, -0.002, 0.996),
            (+0.715, -0.140, 0.996),
        ]
    _add_extruded_strip(bm, uv_layer, deck_pts, x_slices, v_scale=0.5, v_sign=-1.0)

    # 3. Stationary Bolted Crossbars, Side Cog-Rail Bolsters & Underside Rollers (LOD0-1)
    if lod_level <= 1:
        hw_bevel = 0.004 if lod_level == 0 else 0.0
        for bx in (0.25, 0.75, 1.25, 1.75):
            _add_hw_box(bm, uv_layer, (bx, 0.0, -0.165), (0.075, 1.44, 0.045), 0.385, 0.492, bevel=hw_bevel)
            for side in (-1.0, 1.0):
                _add_hw_box(bm, uv_layer, (bx, side * 0.892, -0.015), (0.14, 0.026, 0.285), 0.385, 0.492, bevel=hw_bevel)
                if lod_level == 0:
                    _add_hw_box(bm, uv_layer, (bx, side * 0.808, 0.178), (0.14, 0.130, 0.040), 0.385, 0.492, bevel=0.003)
            if lod_level == 0:
                _add_drive_roller(bm, uv_layer, bx, -0.115, 0.052, 0.710, n_sides=10)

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


def build_clockwork_belt() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    belt_mat = _build_clockwork_belt_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_ClockworkTrackBelt_Mk3", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_level in range(4):
        lo = _build_clockwork_belt_object(f"SM_FF_ClockworkTrackBelt_Mk3_LOD{lod_level}", belt_mat, export_col, lod_level)
        lo.parent = lod_root
        if lod_level > 0:
            lo.hide_render = True
        lod_objs.append(lo)

    bpy.context.view_layer.update()
    pts = [lod_objs[0].matrix_world @ Vector(c) for c in lod_objs[0].bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_ClockworkTrackBelt_Mk3: min=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f}) max=({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f}) lod_tris={lod_tris}")

    target = Vector((1.0, 0.0, 0.0))
    cam_loc = Vector((3.3, -2.55, 2.15))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)
    for lname, loc, energy in BELT_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            toolkit._point_at(lobj, target)

    blend_out = BLEND_DIR / "SM_FF_ClockworkTrackBelt_Mk3.blend"
    fbx_out = EXPORT_DIR / "SM_FF_ClockworkTrackBelt_Mk3.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_ClockworkTrackBelt_Mk3_256.png", ICON_DIR / "T_Icon_ClockworkTrackBelt_Mk3_512.png")
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_ClockworkTrackBelt_Mk3.png", cam_loc, target, cam_lens=48.0)


# ---------------------------------------------------------------------------
# Mk.3 Clockwork Lift Modules
# ---------------------------------------------------------------------------

def _parts_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("CBot_BasaltPlinth", mp.bm_box((0.0, 0.0, -0.35), (2.10, 2.10, 0.54)), basalt, col, 0.02),
        _p("CBot_SillPlate", mp.bm_box((0.0, 0.0, -0.01), (2.16, 2.16, 0.14)), stone, col, 0.015),
        _p("CBot_BackArmor", mp.bm_box((-0.91, 0.0, 1.15), (0.26, 1.84, 2.18)), iron, col, 0.018),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"CBot_SidePost_{sy}", mp.bm_box((-0.75, sy * 0.97, 1.15), (0.62, 0.18, 2.18)), iron, col, 0.014))
        parts.append(_p(f"CBot_SideCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.60), (1.46, 0.14, 1.08)), mahog, col, 0.014))
        parts.append(_p(f"CBot_HoodFlange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.60), (0.20, 0.21, 1.08)), brass, col, 0.01))
        parts.append(_p(f"CBot_Gear_{sy}", mp.bm_spur_gear((-0.05, sy * 0.96, 0.18), 0.30, 0.24, 0.12, 0.10, n_teeth=8, axis="Y"), gold, col))
        parts.append(_p(f"CBot_Pip_{sy}", mp.bm_cylinder((0.88, sy * 1.06, 0.92), 0.055, 0.05, 8, "Y"), cyan, col))
    mp.add_lift_bottom_eye_slot_collar(
        parts,
        "CBot",
        col,
        mat_lintel=brass,
        mat_wall=iron,
        mat_inner=mahog,
        mat_rim=brass,
        mat_void=mats["M_FF_PortVoid"],
    )
    parts.append(_p("CBot_PortCrest", mp.bm_box((0.91, 0.0, 1.72), (0.18, 1.98, 0.08)), gold, col, 0.008))
    parts.append(_p("CBot_SprocketDrum", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.24, 1.64, 14, "Y"), brass, col, 0.01))
    parts.append(_p("CBot_Axle", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.09, 2.18, 10, "Y"), iron, col, 0.005))
    # Recessed matte-black void flush against inner BackArmor behind port opening (clear of X=-0.66 Shelf)
    mp.add_port_void_plane(parts, "CBot_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _parts_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("CTop_BackArmor", mp.bm_box((-0.91, 0.0, 0.01), (0.26, 1.84, 2.30)), iron, col, 0.018),
        _p("CTop_HeadCap", mp.bm_frustum(1.32, 1.68, 1.07, 1.07, 0.86, 0.86, 0.0, 0.0), iron, col, 0.02),
        _p("CTop_RoofPlate", mp.bm_box((0.0, 0.0, 1.71), (1.64, 1.64, 0.06)), brass, col, 0.01),
        _p("CTop_RoofFinial", mp.bm_cylinder((0.0, 0.0, 1.78), 0.26, 0.14, 8, "Z", radius2=0.10), gold, col),
        _p("CTop_CorniceRim", mp.bm_box((0.0, 0.0, 1.24), (2.18, 2.18, 0.16)), brass, col, 0.012),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"CTop_VertPost_{sy}", mp.bm_box((-0.75, sy * 0.97, 0.01), (0.62, 0.18, 2.30)), iron, col, 0.014))
        parts.append(_p(f"CTop_PortCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.59), (1.46, 0.14, 1.14)), mahog, col, 0.014))
        parts.append(_p(f"CTop_HoodFlange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.59), (0.20, 0.21, 1.14)), brass, col, 0.01))
        parts.append(_p(f"CTop_Gear_{sy}", mp.bm_spur_gear((-0.20, sy * 0.96, 1.09), 0.24, 0.19, 0.09, 0.10, n_teeth=8, axis="Y"), gold, col))
        parts.append(_p(f"CTop_Pip_{sy}", mp.bm_cylinder((0.88, sy * 1.06, 0.96), 0.055, 0.05, 8, "Y"), cyan, col))
    mp.add_lift_top_eye_slot_collar(
        parts,
        "CTop",
        col,
        mat_sill=iron,
        mat_wall=iron,
        mat_inner=mahog,
        mat_rim=brass,
        mat_floor=iron,
        mat_void=mats["M_FF_PortVoid"],
    )
    parts.append(_p("CTop_SprocketDrum", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.16, 1.66, 14, "Y"), brass, col, 0.01))
    parts.append(_p("CTop_Axle", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.08, 2.18, 10, "Y"), iron, col, 0.005))
    mp.add_port_void_plane(parts, "CTop_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _parts_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron = mats["M_FF_WroughtIron"]
    mahog = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts = [
        _p("CMid_BackPlate", mp.bm_box((-0.85, 0.0, height * 0.5), (0.20, 1.64, height)), iron, col, 0.014),
        _p("CMid_SeamFlange", mp.bm_box((-0.70, 0.0, 0.09), (0.56, 1.76, 0.10)), brass, col, 0.01),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"CMid_RailPost_{sy}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.28, 0.20, height)), iron, col, 0.014))
        n_links = 8 if height > 1.5 else 4
        for li in range(n_links):
            zl = (li + 0.5) * (height / float(n_links))
            parts.append(_p(f"CMid_Chain_{sy}_{li}", mp.bm_box((-0.455, sy * 0.60, zl), (0.085, 0.095, height / float(n_links) * 0.78)), gold, col, 0.006))
    n_bays = 2 if height > 1.5 else 1
    for b in range(n_bays):
        zb = b * (height / float(n_bays))
        zt = (b + 1) * (height / float(n_bays))
        parts.append(_p(f"CMid_DiagA_{b}", mp.bm_beam((-0.66, -0.68, zb + 0.08), (-0.66, 0.68, zt - 0.08), 0.09, 0.09), brass, col, 0.006))
        parts.append(_p(f"CMid_DiagB_{b}", mp.bm_beam((-0.66, 0.68, zb + 0.08), (-0.66, -0.68, zt - 0.08), 0.09, 0.09), brass, col, 0.006))
        parts.append(_p(f"CMid_MahogBumper_{b}", mp.bm_box((-0.73, 0.0, (zb + zt) * 0.5), (0.08, 1.38, 0.14)), mahog, col, 0.008))
    return parts


def _parts_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts = [
        _p("CBel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), iron, col, 0.014),
        _p("CBel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), brass, col, 0.014),
    ]
    mp.add_lift_hollow_bellow_collar(parts, "CBel", col, gold, bevel_width=0.012)
    for sy in (-1.0, 1.0):
        parts.append(_p(f"CBel_Side_{sy}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), iron, col, 0.014))
    return parts


def _parts_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron = mats["M_FF_WroughtIron"]
    steel = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    parts = [
        _p("CShelf_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.06, 1.20, 0.14)), brass, col, 0.014),
        _p("CShelf_BackPlate", mp.bm_box((-0.565, 0.0, 0.27), (0.13, 1.16, 0.82)), steel, col, 0.01),
        _p("CShelf_Hook", mp.bm_box((-0.645, 0.0, 0.62), (0.03, 0.34, 0.20)), brass, col, 0.008),
        _p("CShelf_FrontLip", mp.bm_box((0.60, 0.0, -0.01), (0.08, 1.24, 0.18)), iron, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"CShelf_Gusset_{sy}", mp.bm_beam((-0.49, sy * 0.53, 0.62), (0.50, sy * 0.53, 0.03), 0.09, 0.07), brass, col, 0.006))
        parts.append(_p(f"CShelf_Skid_{sy}", mp.bm_box((0.03, sy * 0.42, -0.25), (1.02, 0.14, 0.26)), iron, col, 0.012))
    return parts


def _export_lift_part(mesh_name: str, builder, ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    parts = builder(mats, col)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((4.0, -4.0, 2.5)),
        target=Vector((0.0, 0.0, 0.6)),
        lights=[(n, l, e, s) for n, l, e, s in LIFT_LIGHTS],
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        texels_per_meter=0.50,
    )


def _render_composite_lift_qa() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, 0.50, True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_parts_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_parts_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (3.05, 4.45):
        _place(_parts_shelf(mats, col), (0.05, 0.0, sz))

    cam_loc = Vector((8.2, -7.8, 6.4))
    target = Vector((0.0, 0.0, 3.70))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in LIFT_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_ClockworkLift_Mk3.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_ClockworkLift_Mk3_256.png", ICON_DIR / "T_Icon_ClockworkLift_Mk3_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_ClockworkLift_Mk3.png", cam_loc, target, cam_lens=42.0)


def main() -> int:
    if "--only-lift" not in sys.argv:
        build_clockwork_belt()
    lift_specs = [
        ("SM_FF_ClockworkLift_Bottom", _parts_bottom, [("UCX_SM_FF_ClockworkLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_ClockworkLift_Top", _parts_top, [("UCX_SM_FF_ClockworkLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_ClockworkLift_Mid", lambda m, c: _parts_mid(2.00, m, c), [("UCX_SM_FF_ClockworkLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_ClockworkLift_HalfMid", lambda m, c: _parts_mid(1.00, m, c), [("UCX_SM_FF_ClockworkLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_ClockworkLift_Bellow", _parts_bellow, [("UCX_SM_FF_ClockworkLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_ClockworkLift_Shelf", _parts_shelf, []),
    ]
    for name, fn, ucx in lift_specs:
        _export_lift_part(name, fn, ucx)
    _render_composite_lift_qa()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
