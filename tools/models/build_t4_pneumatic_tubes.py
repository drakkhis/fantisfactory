#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Aether-Vane Pneumatic Tubes & Stackables (Step 4.4):
  1. SM_FF_PneumaticTube_Mk1           (Build_PipeHyper_C, X=[0,1], R=0.794, 3 LODs, 2 spline slots)
       - Slot 0: MI_FF_PneumaticTube_Glass (parent MI_HyperTube_Glass)
       - Slot 1: MI_FF_PneumaticTube_Ribs  (parent MI_HyperTube)
  2. SM_FF_PneumaticTube_Intake        (Build_PipeHyperStart_C, SOCKET_VFX_Socket_01)
  3. SM_FF_PneumaticTubePole_01..04 + SM_FF_PneumaticTube_SupportHead (Build_PipeHyperSupport_C)
  4. SM_FF_PneumaticTubePole_Stackable (Build_HyperPoleStackable_C)
  5. SM_FF_CopperPipePole_Stackable    (Build_PipeSupportStackable_C)
  6. SM_FF_PneumaticTube_Junction      (Build_HyperTubeJunction_C, Yaw=+90, 3-way 120-deg arms)
  7. SM_FF_PneumaticTube_Branch        (Build_HypertubeTJunction_C, Yaw=0, 0 / 180 / 240 deg 120-deg Y-branch arms)

Strict Invariants:
  - Static meshes use shared M_FF_*, MI_FF_*Glow, and single-walled M_FF_ClearCisternGlass ONLY (never spline mats, zero new shaders).
  - All tubular bores remain open and unobstructed with clear glass windows for NS_JunctionOutputSelection arrows.
  - All poly counts <= 5,000 tris.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_pneumatic_tubes.py [-- --only-junctions]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TUBE_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "pneumatic_tube"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "logistics"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((7.5, -7.5, 9.0)), 2200.0, 5.5),
    ("Studio_Fill_Light", Vector((-7.0, -5.5, 5.5)), 980.0, 6.5),
    ("Studio_Rim_Light", Vector((-5.0, 8.0, 7.0)), 1250.0, 5.0),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_angle_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
        recalc_normals=recalc_normals,
    )


def _ensure_pneumatic_spline_preview_materials() -> tuple[bpy.types.Material, bpy.types.Material]:
    """Build Blender preview materials matching vanilla SM_HyperTube_01 slot order [0: Glass, 1: Ribs]."""
    glass_mat = bpy.data.materials.get("MI_FF_PneumaticTube_Glass")
    if glass_mat is None:
        glass_mat = bpy.data.materials.new("MI_FF_PneumaticTube_Glass")
        glass_mat.use_nodes = True
        nt = glass_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.32, 0.72, 0.88, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Transmission Weight"].default_value = 0.75
        bsdf.inputs["Alpha"].default_value = 0.42
        bsdf.inputs["IOR"].default_value = 1.45
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ribs_mat = bpy.data.materials.get("MI_FF_PneumaticTube_Ribs")
    if ribs_mat is None:
        ribs_mat = bpy.data.materials.new("MI_FF_PneumaticTube_Ribs")
        ribs_mat.use_nodes = True
        nt = ribs_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (520, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (220, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bc_n = nt.nodes.new("ShaderNodeTexImage")
        bc_n.image = toolkit._load_image(TUBE_TEX_DIR / "T_FF_PneumaticTube_BC.png", "sRGB")
        nt.links.new(bc_n.outputs["Color"], bsdf.inputs["Base Color"])

        mreo_n = nt.nodes.new("ShaderNodeTexImage")
        mreo_n.image = toolkit._load_image(TUBE_TEX_DIR / "T_FF_PneumaticTube_MREO.png", "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mreo_n.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = toolkit._load_image(TUBE_TEX_DIR / "T_FF_PneumaticTube_N.png", "Non-Color")
        sep_n = nt.nodes.new("ShaderNodeSeparateColor")
        inv_g = nt.nodes.new("ShaderNodeMath")
        inv_g.operation = "SUBTRACT"
        inv_g.inputs[0].default_value = 1.0
        comb_n = nt.nodes.new("ShaderNodeCombineColor")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n_tex.outputs["Color"], sep_n.inputs["Color"])
        nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
        nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
        nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
        nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
        nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return glass_mat, ribs_mat


def _build_pneumatic_tube_lod(
    name: str,
    lod_level: int,
    glass_mat: bpy.types.Material,
    ribs_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
) -> bpy.types.Object:
    """Build open 1m X-aligned spline transit tube [Slot 0: Glass, Slot 1: Ribs]."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    n_rad = {0: 24, 1: 14, 2: 8}[lod_level]
    n_x = {0: 8, 1: 4, 2: 2}[lod_level]
    xs = [i / float(n_x) for i in range(n_x + 1)]

    def _add_open_cyl(radius: float, mat_idx: int, flip_normals: bool = False) -> None:
        rings = []
        for xv in xs:
            ring = []
            for k in range(n_rad):
                th = 2.0 * math.pi * k / float(n_rad)
                ring.append(bm.verts.new((xv, radius * math.cos(th), radius * math.sin(th))))
            rings.append(ring)
        for ix in range(len(xs) - 1):
            u0, u1 = 0.16 + xs[ix] * 0.68, 0.16 + xs[ix + 1] * 0.68
            r0, r1 = rings[ix], rings[ix + 1]
            for k in range(n_rad):
                kn = (k + 1) % n_rad
                v0, v1 = k / float(n_rad), (k + 1) / float(n_rad)
                verts = (r0[kn], r1[kn], r1[k], r0[k]) if flip_normals else (r0[k], r1[k], r1[kn], r0[kn])
                uvs = ((u0, v1), (u1, v1), (u1, v0), (u0, v0)) if flip_normals else ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
                f = bm.faces.new(verts)
                f.material_index = mat_idx
                f.smooth = True
                f[tag_layer] = 1
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv

    # Slot 0: Open double-skin translucent Glass barrel (outer R=0.735, inner R=0.715)
    _add_open_cyl(0.735, 0, flip_normals=False)
    if lod_level <= 1:
        _add_open_cyl(0.715, 0, flip_normals=True)

    # Slot 1: Brass compression end flange collars (X in [0..0.11] & [0.89..1.00], open center!)
    def _add_collar(x0: float, x1: float, r_in: float, r_out: float, u_span: tuple[float, float]) -> None:
        prof = [
            (x0, r_in, u_span[0]),
            (x0, r_out, u_span[0] + 0.03),
            (x1, r_out, u_span[1] - 0.03),
            (x1, r_in, u_span[1]),
        ]
        rings = []
        for px, pr, _pu in prof:
            ring = []
            for k in range(n_rad):
                th = 2.0 * math.pi * k / float(n_rad)
                ring.append(bm.verts.new((px, pr * math.cos(th), pr * math.sin(th))))
            rings.append(ring)
        for ip in range(len(prof)):
            jp = (ip + 1) % len(prof)
            ua, ub = prof[ip][2], prof[jp][2]
            r0, r1 = rings[ip], rings[jp]
            for k in range(n_rad):
                kn = (k + 1) % n_rad
                v0, v1 = k / float(n_rad), (k + 1) / float(n_rad)
                f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
                f.material_index = 1
                f.smooth = (ip in (1,))
                f[tag_layer] = 1
                for lp, uv in zip(f.loops, ((ua, v0), (ub, v0), (ub, v1), (ua, v1))):
                    lp[uv_layer].uv = uv

    _add_collar(0.00, 0.11, 0.720, 0.794, (0.015, 0.138))
    _add_collar(0.89, 1.00, 0.720, 0.794, (0.862, 0.985))

    # 4 Longitudinal structural brass/copper spine ribs at 45, 135, 225, 315 deg
    if lod_level <= 1:
        n_rseg = 4 if lod_level == 0 else 2
        rxs = [0.09 + (0.82 * i) / float(n_rseg) for i in range(n_rseg + 1)]
        half_ang = math.radians(4.2)
        for rib_i in range(4):
            a_mid = math.radians(45.0 + rib_i * 90.0)
            a0, a1 = a_mid - half_ang, a_mid + half_ang
            prof = [
                (0.724 * math.cos(a0), 0.724 * math.sin(a0), 0.18),
                (0.768 * math.cos(a0), 0.768 * math.sin(a0), 0.42),
                (0.768 * math.cos(a1), 0.768 * math.sin(a1), 0.58),
                (0.724 * math.cos(a1), 0.724 * math.sin(a1), 0.82),
            ]
            rings = [[bm.verts.new((rx, py, pz)) for (py, pz, _u) in prof] for rx in rxs]
            v_mid = (45.0 + rib_i * 90.0) / 360.0
            for ix in range(len(rxs) - 1):
                u0, u1 = 0.18 + 0.64 * (ix / float(n_rseg)), 0.18 + 0.64 * ((ix + 1) / float(n_rseg))
                for ip in range(4):
                    jp = (ip + 1) % 4
                    f = bm.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][jp], rings[ix][jp]))
                    f.material_index = 1
                    f.smooth = False
                    f[tag_layer] = 1
                    for lp, uv in zip(f.loops, ((u0, v_mid - 0.015), (u1, v_mid - 0.015), (u1, v_mid + 0.015), (u0, v_mid + 0.015))):
                        lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(glass_mat)
    mesh.materials.append(ribs_mat)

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


def build_pneumatic_tube_spline() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    glass_mat, ribs_mat = _ensure_pneumatic_spline_preview_materials()

    lod_root = bpy.data.objects.new("LOD_SM_FF_PneumaticTube_Mk1", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_i in range(3):
        lo = _build_pneumatic_tube_lod(f"SM_FF_PneumaticTube_Mk1_LOD{lod_i}", lod_i, glass_mat, ribs_mat, export_col)
        lo.parent = lod_root
        if lod_i > 0:
            lo.hide_render = True
        lod_objs.append(lo)

    bpy.context.view_layer.update()
    pts = [lod_objs[0].matrix_world @ Vector(c) for c in lod_objs[0].bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_PneumaticTube_Mk1: min=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f}) max=({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f}) lod_tris={lod_tris}")

    target = Vector((0.50, 0.0, 0.0))
    cam_loc = Vector((2.2, -2.1, 1.35))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 44.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy * 0.25
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    blend_out = BLEND_DIR / "SM_FF_PneumaticTube_Mk1.blend"
    fbx_out = EXPORT_DIR / "SM_FF_PneumaticTube_Mk1.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_PneumaticTube_256.png", ICON_DIR / "T_Icon_PneumaticTube_512.png")
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_PneumaticTube_Mk1.png", cam_loc, target, cam_lens=44.0)


# ---------------------------------------------------------------------------
# Static Pneumatic Tube & Pipe Support / Junction Builders (M_FF_* only!)
# ---------------------------------------------------------------------------

def _make_intake_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Hollow flared pneumatic intake bell matching SM_HyperTubeStart_01 (X [-0.75, +0.76], Y [-1.13, +1.13], Z [-0.06, +2.65])."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Heavy Stone & Basalt Cradle Base (Z = -0.06 .. +0.32, strictly below R=0.73m bore floor at 0.35m)
    parts.append(_p("In_BaseStone", mp.bm_box((0.0, 0.0, 0.09), (1.38, 2.08, 0.30)), stone, col, 0.02))
    parts.append(_p("In_CradleIron", mp.bm_box((0.0, 0.0, 0.25), (1.28, 1.88, 0.14)), basalt, col, 0.015))
    for sy in (-0.98, +0.98):
        parts.append(_p(f"In_Yoke_{sy:.2f}", mp.bm_box((0.0, sy, 0.78), (1.16, 0.24, 0.96)), iron, col, 0.015))

    # 2. Open Hollow Intake Tunnel & Flared Bell centered at (0, 0, +1.08) along X (R_bore >= 0.72 clear!)
    parts.append(_p("In_RearCasing", mp.bm_tube_ring((-0.44, 0.0, 1.08), 0.94, 0.73, 0.62, 24, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("In_MidDrum", mp.bm_tube_ring((+0.10, 0.0, 1.08), 0.98, 0.74, 0.56, 24, "X"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("In_BellMouth", mp.bm_tube_ring((+0.54, 0.0, 1.08), 1.08, 0.78, 0.36, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("In_MouthGoldLip", mp.bm_tube_ring((+0.71, 0.0, 1.08), 1.11, 0.84, 0.10, 24, "X"), gold, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("In_ArcaneRing", mp.bm_tube_ring((+0.62, 0.0, 1.08), 0.86, 0.78, 0.08, 24, "X"), cyan, col, 0.0))

    # 3. Brass Power Finial Mast rising to PowerInput MeshLocal ~ (0.005, 0.003, 2.50) + Indicator Bracket
    parts.append(_p("In_CrownArch", mp.bm_box((0.0, 0.0, 2.02), (0.86, 0.86, 0.22)), iron, col, 0.015))
    parts.append(_p("In_PowerMast", mp.bm_cylinder((0.0, 0.0, 2.34), 0.14, 0.58, 12, "Z", radius2=0.08), brass, col, 0.01))
    parts.append(_p("In_PowerHalo", mp.bm_tube_ring((0.0, 0.0, 2.56), 0.24, 0.11, 0.10, 12, "Z"), gold, col, 0.008))
    parts.append(_p("In_IndArm", mp.bm_box((0.01, -0.96, 1.19), (0.34, 0.22, 0.22)), brass, col, 0.01))
    return parts


def _make_tube_pole_parts(height_m: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    plinth_h = min(0.36, height_m * 0.44)
    parts.append(_p("TPole_Plinth", mp.bm_frustum(0.0, plinth_h, 0.34, 0.34, 0.26, 0.26), stone, col, 0.015))
    parts.append(_p("TPole_Ring", mp.bm_cylinder((0.0, 0.0, plinth_h + 0.03), 0.28, 0.08, 12, "Z"), brass, col, 0.006))
    shaft_h = max(0.18, height_m - plinth_h - 0.04)
    parts.append(_p("TPole_Shaft", mp.bm_cylinder((0.0, 0.0, plinth_h + shaft_h * 0.5), 0.16, shaft_h, 12, "Z", radius2=0.14), iron, col, 0.0))
    parts.append(_p("TPole_TopCollar", mp.bm_cylinder((0.0, 0.0, height_m - 0.05), 0.23, 0.10, 12, "Z"), gold, col, 0.006))
    if height_m > 1.40:
        for rz in (1.00, 2.00, 3.00):
            if rz < height_m - 0.20:
                parts.append(_p(f"TPole_Band_{rz:.1f}", mp.bm_tube_ring((0.0, 0.0, rz), 0.20, 0.14, 0.09, 12, "Z"), brass, col, 0.0))
    return parts


def _make_tube_support_head_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Open saddle cradle matching SM_HyperPipe_Support_01 (X [-0.60, +0.60], Y [-1.04, +1.04], Z [-0.21, +2.13])."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("TH_Neck", mp.bm_cylinder((0.0, 0.0, 0.02), 0.22, 0.42, 12, "Z", radius2=0.28), iron, col, 0.0))
    parts.append(_p("TH_CrossBeam", mp.bm_box((0.0, 0.0, 0.24), (0.64, 1.92, 0.16)), brass, col, 0.012))
    for sy in (-0.90, +0.90):
        parts.append(_p(f"TH_Yoke_{sy:.2f}", mp.bm_box((0.0, sy, 0.56), (0.48, 0.16, 0.64)), iron, col, 0.01))
        parts.append(_p(f"TH_Pip_{sy:.2f}", mp.bm_cylinder((0.0, sy * 1.10, 1.00), 0.09, 0.12, 8, "Y"), cyan, col))
    # Open circular Sun-Gold & Brass saddle clamp (R_in = 0.78m clear along X)
    parts.append(_p("TH_ClampRing", mp.bm_tube_ring((0.0, 0.0, 1.00), 0.94, 0.78, 0.44, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("TH_OuterStrap", mp.bm_tube_ring((0.0, 0.0, 1.00), 0.99, 0.90, 0.20, 24, "X"), gold, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("TH_CrownCap", mp.bm_box((0.0, 0.0, 2.02), (0.48, 0.42, 0.18)), iron, col, 0.01))
    return parts


def _make_stackable_frame_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    half_x: float,
    top_z: float,
    is_tube: bool,
) -> list[bpy.types.Object]:
    """Shared gantry builder for Stackable Hypertube (Z=4.82) & Copper Pipe (Z=4.75) Supports (centerline Z=3.75)."""
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    accent = mats["M_FF_SunGold"] if is_tube else mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    for sy in (-1.0, 1.0):
        py = sy * 1.04
        parts.append(_p(f"St_Foot_{sy}", mp.bm_frustum(-0.09, 0.34, half_x * 0.92, 0.20, half_x * 0.76, 0.16, 0.0, py), stone, col, 0.015))
        parts.append(_p(f"St_Shoe_{sy}", mp.bm_box((0.0, py, 0.38), (half_x * 1.56, 0.32, 0.10)), iron, col, 0.01))
        for sx in (-1.0, 1.0):
            parts.append(_p(f"St_Post_{sx}_{sy}", mp.bm_box((sx * (half_x * 0.56), py, 2.55), (0.14, 0.16, 4.30)), iron, col, 0.012))
        parts.append(_p(f"St_MidBand_{sy}", mp.bm_box((0.0, py, 2.15), (half_x * 1.48, 0.18, 0.14)), brass, col, 0.008))
        parts.append(_p(f"St_TopHeader_{sy}", mp.bm_box((0.0, py, top_z - 0.16), (half_x * 1.66, 0.24, 0.26)), iron, col, 0.012))
        parts.append(_p(f"St_StackLug_{sy}", mp.bm_cylinder((0.0, py, top_z - 0.02), 0.09, 0.06, 10, "Z"), gold, col))

        # Side Ladder Rails & Rungs (Y = +-1.22m, completely clear of pier framing)
        for sx in (-1.0, 1.0):
            parts.append(_p(f"St_LadRail_{sy}_{sx}", mp.bm_box((sx * 0.21, sy * 1.22, 2.40), (0.045, 0.045, 4.30)), iron, col, 0.005))
        for ri in range(11):
            rz = 0.45 + ri * 0.39
            parts.append(_p(f"St_Rung_{sy}_{ri}", mp.bm_cylinder((0.0, sy * 1.22, rz), 0.018, 0.40, 8, "X"), brass, col))

    # Open circular transit/pipe clamp ring at Z = 3.75m (R_in = 0.78m clear along X)
    r_in = 0.79 if is_tube else 0.76
    r_out = 0.94 if is_tube else 0.90
    parts.append(_p("St_CradleRing", mp.bm_tube_ring((0.0, 0.0, 3.75), r_out, r_in, half_x * 0.95, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_p("St_CradleStrap", mp.bm_tube_ring((0.0, 0.0, 3.75), r_out + 0.05, r_out - 0.02, half_x * 0.42, 24, "X"), accent, col, 0.0, sharp_angle_deg=45.0))
    for sy in (-1.0, 1.0):
        parts.append(_p(f"St_CradleArm_{sy}", mp.bm_beam((0.0, sy * 0.96, 3.30), (0.0, sy * (r_out - 0.04), 3.75), 0.14, 0.14), iron, col, 0.01))
    parts.append(_p("St_CrownBar", mp.bm_box((0.0, 0.0, top_z - 0.14), (half_x * 0.90, 2.12, 0.18)), accent, col, 0.01))
    if is_tube:
        parts.append(_p("St_CyanGem", mp.bm_cylinder((0.0, 0.0, top_z - 0.01), 0.12, 0.08, 8, "Z"), mats["MI_FF_ArcaneCyanGlow"], col))
    return parts


def _add_rotated_tube_arm(
    parts: list[bpy.types.Object],
    tag: str,
    ang_deg: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    entry_collar: bool = False,
) -> None:
    """Hollow clear-glass pneumatic branch arm centered at Z=0 extending from R=0.88 to R=2.60 along ang_deg."""
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    glass = mats["M_FF_ClearCisternGlass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    rot_m = Matrix.Rotation(math.radians(ang_deg), 4, "Z")

    # Single-walled crystal-glass sleeve (recalc_normals=False so outward normals are preserved for M_FF_ClearCisternGlass)
    bm_glass = mp.bm_open_cylinder((1.68, 0.0, 0.0), radius=0.745, depth=1.56, segments=20, axis="X")
    bmesh.ops.transform(bm_glass, matrix=rot_m, verts=bm_glass.verts)
    parts.append(
        _p(
            f"{tag}_GlassBarrel",
            bm_glass,
            glass,
            col,
            bevel=0.0,
            smooth=True,
            sharp_angle_deg=45.0,
            recalc_normals=False,
        )
    )

    # 4 slim diagonal longitudinal copper spine ribs at 45/135/225/315 deg (leaving top/bottom/sides wide open!)
    for ra_deg in (45.0, 135.0, 225.0, 315.0):
        ra = math.radians(ra_deg)
        bm_rib = mp.bm_box(
            (1.68, 0.768 * math.cos(ra), 0.768 * math.sin(ra)),
            (1.54, 0.055, 0.055),
            (ra_deg, 0.0, 0.0),
        )
        bmesh.ops.transform(bm_rib, matrix=rot_m, verts=bm_rib.verts)
        parts.append(_p(f"{tag}_Rib_{int(ra_deg)}", bm_rib, copper, col, bevel=0.008, smooth=False))

    for sub, r_mid, length, r_out, r_in, mat in (
        ("InnerCollar", 0.96, 0.14, 0.84, 0.72, brass),
        ("Flange", 2.49, 0.18, 0.90, 0.72, brass),
        ("Lip", 2.57, 0.06, 0.86, 0.72, gold),
    ):
        bm = mp.bm_tube_ring((r_mid, 0.0, 0.0), r_out, r_in, length, 20, "X")
        bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
        parts.append(_p(f"{tag}_{sub}", bm, mat, col, 0.0, sharp_angle_deg=45.0))

    if entry_collar:
        bm_ec = mp.bm_tube_ring((2.24, 0.0, 0.0), 0.88, 0.76, 0.12, 20, "X")
        bmesh.ops.transform(bm_ec, matrix=rot_m, verts=bm_ec.verts)
        parts.append(_p(f"{tag}_EntryCollar", bm_ec, gold, col, 0.0, sharp_angle_deg=45.0))
        for side_idx, sy in enumerate((-0.89, +0.89)):
            bm_pip = mp.bm_box((2.24, sy, 0.0), (0.08, 0.08, 0.08))
            bmesh.ops.transform(bm_pip, matrix=rot_m, verts=bm_pip.verts)
            parts.append(_p(f"{tag}_EntryPip_{side_idx}", bm_pip, cyan, col, 0.006, smooth=False))


def _make_junction_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """3-way 120-deg Y-Junction matching SM_HyperTubeJunction_01 (Yaw=+90, Blender arms at 0, 120, 240 deg, clear glass view)."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    glass = mats["M_FF_ClearCisternGlass"]
    parts: list[bpy.types.Object] = []

    # Open Floor Plinth & Open Ring Roof Crown with clear crystal-glass skylight (leaving |Z| < 0.74m completely clear!)
    parts.append(_p("J3_FloorPlinth", mp.bm_cylinder((0.0, 0.0, -0.92), 1.32, 0.26, 12, "Z"), basalt, col, 0.02))
    parts.append(_p("J3_CrownRing", mp.bm_tube_ring((0.0, 0.0, +0.86), 1.32, 0.86, 0.20, 12, "Z"), iron, col, 0.015))
    parts.append(_p("J3_SkylightBezel", mp.bm_tube_ring((0.0, 0.0, +0.96), 0.94, 0.80, 0.08, 12, "Z"), gold, col, 0.008))
    parts.append(
        _p(
            "J3_SkylightGlass",
            mp.bm_planar_disc((0.0, 0.0, +0.92), 0.84, segments=16, rings=2, axis="Z"),
            glass,
            col,
            bevel=0.0,
            smooth=True,
            recalc_normals=False,
        )
    )

    # 3 Perimeter Structural Pilasters + Arcane Cyan Crown Jewels strictly BETWEEN arms at 60, 180, 300 deg
    for idx, pd in enumerate((60.0, 180.0, 300.0)):
        th = math.radians(pd)
        px, py = 1.12 * math.cos(th), 1.12 * math.sin(th)
        parts.append(_p(f"J3_Pilaster_{idx}", mp.bm_box((px, py, 0.0), (0.34, 0.42, 1.72), (0.0, 0.0, pd)), iron, col, 0.015))
        parts.append(_p(f"J3_PilBand_{idx}", mp.bm_box((px, py, 0.0), (0.38, 0.46, 0.20), (0.0, 0.0, pd)), gold, col, 0.01))
        jx, jy = 1.10 * math.cos(th), 1.10 * math.sin(th)
        parts.append(_p(f"J3_CrownGem_{idx}", mp.bm_cylinder((jx, jy, +1.01), 0.11, 0.08, 8, "Z"), cyan, col))

    # Upper & lower frame rings around bores
    parts.append(_p("J3_RingTop", mp.bm_tube_ring((0.0, 0.0, +0.76), 1.24, 0.88, 0.14, 20, "Z"), gold, col))
    parts.append(_p("J3_RingBot", mp.bm_tube_ring((0.0, 0.0, -0.76), 1.24, 0.88, 0.14, 20, "Z"), brass, col))

    for idx, ang in enumerate((0.0, 120.0, 240.0)):
        _add_rotated_tube_arm(parts, f"J3_Arm_{idx}", ang, mats, col)
    return parts


def _make_branch_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """One-way 120-deg Y-Branch matching SM_HyperJunction_02 mounted at Yaw=0 deg (Blender arms at 0, 180, 240 deg)."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    glass = mats["M_FF_ClearCisternGlass"]
    parts: list[bpy.types.Object] = []

    # Open Floor Plinth & Open Ring Roof Crown with clear crystal-glass skylight (centered at (0, -0.05))
    parts.append(_p("JB_FloorPlinth", mp.bm_cylinder((0.0, -0.05, -0.92), 1.18, 0.26, 12, "Z"), basalt, col, 0.02))
    parts.append(_p("JB_CrownRing", mp.bm_tube_ring((0.0, -0.05, +0.86), 1.20, 0.82, 0.20, 12, "Z"), iron, col, 0.015))
    parts.append(_p("JB_SkylightBezel", mp.bm_tube_ring((0.0, -0.05, +0.96), 0.90, 0.76, 0.08, 12, "Z"), gold, col, 0.008))
    parts.append(
        _p(
            "JB_SkylightGlass",
            mp.bm_planar_disc((0.0, -0.05, +0.92), 0.80, segments=16, rings=2, axis="Z"),
            glass,
            col,
            bevel=0.0,
            smooth=True,
            recalc_normals=False,
        )
    )

    # Diegetic one-way Y-fork directional chevron emblem on the +X entry outer rim (proud at Z=+1.02, clear of skylight)
    parts.append(_p("JB_EntryRimPip", mp.bm_cylinder((+0.98, -0.05, +1.01), 0.10, 0.08, 8, "Z"), cyan, col))
    parts.append(_p("JB_DirChev_N", mp.bm_box((+0.92, +0.16, +1.02), (0.30, 0.07, 0.06), (0.0, 0.0, +25.0)), gold, col, 0.006))
    parts.append(_p("JB_DirChev_S", mp.bm_box((+0.92, -0.26, +1.02), (0.30, 0.07, 0.06), (0.0, 0.0, -25.0)), gold, col, 0.006))

    # Perimeter structural pilasters strictly outside all three bores (Y_max <= +1.04m matching vanilla +1.052m!)
    parts.append(_p("JB_NorthBastion", mp.bm_box((0.0, +0.90, 0.0), (1.40, 0.24, 1.72)), iron, col, 0.015))
    parts.append(_p("JB_NorthTrim", mp.bm_box((0.0, +1.00, 0.0), (1.10, 0.08, 0.24)), brass, col, 0.01))
    parts.append(_p("JB_ObtusePil", mp.bm_box((+0.58, -1.00, 0.0), (0.28, 0.34, 1.72), (0.0, 0.0, 300.0)), iron, col, 0.015))
    parts.append(_p("JB_ObtuseBand", mp.bm_box((+0.58, -1.00, 0.0), (0.32, 0.38, 0.20), (0.0, 0.0, 300.0)), gold, col, 0.01))

    parts.append(_p("JB_RingTop", mp.bm_tube_ring((0.0, -0.05, +0.76), 1.14, 0.84, 0.14, 20, "Z"), gold, col))
    parts.append(_p("JB_RingBot", mp.bm_tube_ring((0.0, -0.05, -0.76), 1.14, 0.84, 0.14, 20, "Z"), brass, col))

    _add_rotated_tube_arm(parts, "JB_Arm_0", 0.0, mats, col, entry_collar=True)
    _add_rotated_tube_arm(parts, "JB_Arm_1", 180.0, mats, col)
    _add_rotated_tube_arm(parts, "JB_Arm_2", 240.0, mats, col)
    return parts


def _export_static(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    icon_name: str | None = None,
    qa_name: str | None = None,
    texels: float = 0.45,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    parts = builder(mats, col)
    i256 = (ICON_DIR / f"{icon_name}_256.png") if icon_name else None
    i512 = (ICON_DIR / f"{icon_name}_512.png") if icon_name else None
    qa_out = (QA_DIR / f"QA_{qa_name}.png") if qa_name else None
    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=i256,
        icon_512=i512,
        cam_lens=42.0,
        texels_per_meter=texels,
        sockets=sockets,
        qa_out=qa_out,
    )


def _render_composite_tube_support() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_tube_pole_parts(0.74, mats, col):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
    for o in _make_tube_support_head_parts(mats, col):
        mp.apply_box_uv(o.data, 0.48, True)
        mp.apply_weighted_normals(o)
        o.location = (0.0, 0.0, 0.74)

    cam_loc = Vector((3.8, -3.8, 2.5))
    target = Vector((0.0, 0.0, 1.35))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_PneumaticTubeSupport.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_PneumaticTubeSupport_256.png", ICON_DIR / "T_Icon_PneumaticTubeSupport_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_PneumaticTubeSupport.png", cam_loc, target, cam_lens=42.0)


def main() -> int:
    only_junctions = "--only-junctions" in sys.argv
    if not only_junctions:
        build_pneumatic_tube_spline()

        _export_static(
            "SM_FF_PneumaticTube_Intake",
            _make_intake_parts,
            [("UCX_SM_FF_PneumaticTube_Intake_01", (0.0, 0.0, 1.15), (1.45, 2.15, 2.35))],
            Vector((4.2, -4.4, 3.0)),
            Vector((0.0, 0.0, 1.15)),
            sockets=[("VFX_Socket_01", (-0.732, 0.0, 1.056))],
            icon_name="T_Icon_PneumaticTubeIntake",
            qa_name="SM_FF_PneumaticTube_Intake",
        )

        for pole_name, h_m in (
            ("SM_FF_PneumaticTubePole_01", 0.74),
            ("SM_FF_PneumaticTubePole_02", 1.72),
            ("SM_FF_PneumaticTubePole_03", 2.73),
            ("SM_FF_PneumaticTubePole_04", 3.71),
        ):
            _export_static(
                pole_name,
                lambda m, c, hh=h_m: _make_tube_pole_parts(hh, m, c),
                [(f"UCX_{pole_name}_01", (0.0, 0.0, h_m * 0.5), (0.64, 0.64, h_m))],
                Vector((4.0, -4.0, h_m + 1.2)),
                Vector((0.0, 0.0, h_m * 0.5)),
            )
        _export_static(
            "SM_FF_PneumaticTube_SupportHead",
            _make_tube_support_head_parts,
            [("UCX_SM_FF_PneumaticTube_SupportHead_01", (0.0, 0.0, 1.00), (0.72, 1.98, 2.00))],
            Vector((3.2, -3.2, 2.2)),
            Vector((0.0, 0.0, 1.00)),
        )
        _render_composite_tube_support()

        _export_static(
            "SM_FF_PneumaticTubePole_Stackable",
            lambda m, c: _make_stackable_frame_parts(m, c, half_x=0.58, top_z=4.82, is_tube=True),
            [
                ("UCX_SM_FF_PneumaticTubePole_Stackable_Left", (0.0, -1.04, 2.41), (1.04, 0.34, 4.82)),
                ("UCX_SM_FF_PneumaticTubePole_Stackable_Right", (0.0, +1.04, 2.41), (1.04, 0.34, 4.82)),
                ("UCX_SM_FF_PneumaticTubePole_Stackable_Top", (0.0, 0.0, 4.66), (0.86, 2.12, 0.32)),
            ],
            Vector((5.8, -6.2, 4.4)),
            Vector((0.0, 0.0, 2.35)),
            icon_name="T_Icon_PneumaticTubeStackable",
            qa_name="SM_FF_PneumaticTubePole_Stackable",
        )
        _export_static(
            "SM_FF_CopperPipePole_Stackable",
            lambda m, c: _make_stackable_frame_parts(m, c, half_x=0.45, top_z=4.75, is_tube=False),
            [
                ("UCX_SM_FF_CopperPipePole_Stackable_Left", (0.0, -1.04, 2.375), (0.82, 0.34, 4.75)),
                ("UCX_SM_FF_CopperPipePole_Stackable_Right", (0.0, +1.04, 2.375), (0.82, 0.34, 4.75)),
                ("UCX_SM_FF_CopperPipePole_Stackable_Top", (0.0, 0.0, 4.59), (0.72, 2.12, 0.32)),
            ],
            Vector((5.8, -6.2, 4.4)),
            Vector((0.0, 0.0, 2.30)),
            icon_name="T_Icon_CopperPipeStackable",
            qa_name="SM_FF_CopperPipePole_Stackable",
        )
    _export_static(
        "SM_FF_PneumaticTube_Junction",
        _make_junction_parts,
        [("UCX_SM_FF_PneumaticTube_Junction_01", (0.20, 0.0, 0.0), (4.60, 5.10, 2.05))],
        Vector((6.4, -6.4, 5.0)),
        Vector((0.0, 0.0, 0.0)),
        icon_name="T_Icon_PneumaticTubeJunction",
        qa_name="SM_FF_PneumaticTube_Junction",
    )
    _export_static(
        "SM_FF_PneumaticTube_Branch",
        _make_branch_parts,
        [
            ("UCX_SM_FF_PneumaticTube_Branch_Trunk", (0.0, 0.0, 0.0), (5.20, 1.90, 2.05)),
            ("UCX_SM_FF_PneumaticTube_Branch_Spur", (-1.10, -1.65, 0.0), (2.10, 2.10, 2.05)),
        ],
        Vector((5.2, -6.6, 5.2)),
        Vector((-0.25, -0.45, 0.0)),
        icon_name="T_Icon_PneumaticTubeBranch",
        qa_name="SM_FF_PneumaticTube_Branch",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
