#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 3 Pipe Logistics, Fittings & Stone Cistern:
  1. SM_FF_CopperPipe_Mk1            (Build_Pipeline_C & Build_Pipeline_NoIndicator_C)
       - X in [0.00, 1.00] m, R = 0.75 m barrel + 0.79 m riveted brass end collars
       - Mapped to MI_FF_CopperPipe_Mk1 (MI_PipelineBase parent, 0 new ShaderMaps)
  2. SM_FF_CopperPipePole_01..04     (Build_PipelineSupport_C mPoleVariations: H=0.75/1.75/2.75/3.75 m)
     + SM_FF_CopperPipeSupport_Head  (Build_PipelineSupport_C mSupportMeshInstanceData, Z_local=+1.00m pipe axis along X)
  3. SM_FF_BrassJunction_Cross       (Build_PipelineJunction_Cross_C: ports at +-1.00 on X and Y)
  4. SM_FF_BrassJunction_T           (Build_PipelineJunction_T_C: ports at +-1.00 X, +1.00 Y)
  5. SM_FF_BrassValve                (Build_Valve_C: PumpMesh loc=(+70,0,0) rot=(0,-180,0) -> X in [-0.25, +1.20])
  6. SM_FF_ClockworkPump             (Build_PipelinePump_C: inlet X=-1.50, outlet X=+1.95, power term (+1.78, -0.45, +1.12))
  7. SM_FF_StoneCistern              (Build_PipeStorageTank_C: sockets Foot_01..Foot_04 [capital F],
                                      pipe ports (0, +-2.00, 1.75), flush stone pilasters at X=+-2.76m)

Strict rules:
  - Existing M_FF_* shared materials + MI_FF_CopperPipe_Mk1 preview (0 new ShaderMaps in UE5).
  - <= 5,000 tris per pipe/pole/fitting; <= 10,000 tris for Stone Cistern.
  - Exports .blend, .fbx, 256/512px icons, and 3-angle QA_*.png strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t3_pipes_and_cistern.py
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "pipes"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"
COPPER_PIPE_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "copper_pipe"

CISTERN_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (0.00, +1.65, 0.17)),
    ("Foot_02", (+1.65, 0.00, 0.17)),
    ("Foot_03", (0.00, -1.666, 0.17)),
    ("Foot_04", (-1.65, 0.00, 0.17)),
]

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((11.0, -11.0, 12.0)), 4200.0, 7.0),
    ("Studio_Fill_Light", Vector((-10.0, -8.0, 7.0)), 1800.0, 8.0),
    ("Studio_Rim_Light", Vector((-8.0, 11.0, 9.0)), 2400.0, 6.0),
]


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_angle_deg: float = 40.0,
) -> bpy.types.Object:
    """Thin wrapper locking bevel_segments=1 max so all pipe fittings stay lean."""
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel_width,
        bevel_segments=bevel_segments,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
    )


def _ensure_copper_pipe_preview_material(name: str = "MI_FF_CopperPipe_Mk1") -> bpy.types.Material:
    """Build Blender preview material for SM_FF_CopperPipe_Mk1 from T_FF_CopperPipe_{BC,N,MREO}.png."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _load_tex(fname: str, colorspace: str, loc: tuple[float, float]) -> bpy.types.Node:
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.location = loc
        img_path = COPPER_PIPE_TEX_DIR / fname
        if img_path.exists():
            img = bpy.data.images.load(str(img_path), check_existing=True)
            img.colorspace_settings.name = colorspace
            tex_node.image = img
        return tex_node

    bc_node = _load_tex("T_FF_CopperPipe_BC.png", "sRGB", (-320, 260))
    nt.links.new(bc_node.outputs["Color"], bsdf.inputs["Base Color"])

    # MREO packed texture matches UE5 MMU_Pipeline (R=Metallic, G=Roughness, B=AO/Mask)
    mreo_node = _load_tex("T_FF_CopperPipe_MREO.png", "Non-Color", (-320, -10))
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-40, -10)
    nt.links.new(mreo_node.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    # Flip DX Green channel (-Y) to GL (+Y) in Blender preview
    n_node = _load_tex("T_FF_CopperPipe_N.png", "Non-Color", (-520, -280))
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-260, -280)
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-100, -280)
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -280)
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (180, -280)
    nt.links.new(n_node.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_copper_pipe_bmesh(lod_level: int = 0) -> bmesh.types.BMesh:
    """Create 1m X-aligned pipe (X in [0.00, 1.00], R=0.75 barrel, R=0.79 flanges, UV0=(x, theta/2pi))."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    if lod_level == 0:
        profile: list[tuple[float, float, float]] = [
            (0.00, 0.75, 0.018),
            (0.02, 0.79, 0.028),
            (0.09, 0.79, 0.090),
            (0.12, 0.75, 0.120),
            (0.32, 0.75, 0.320),
            (0.50, 0.75, 0.500),
            (0.68, 0.75, 0.680),
            (0.88, 0.75, 0.880),
            (0.91, 0.79, 0.910),
            (0.98, 0.79, 0.972),
            (1.00, 0.75, 0.982),
        ]
        n_rad = 24
    elif lod_level == 1:
        profile = [
            (0.00, 0.75, 0.018),
            (0.02, 0.79, 0.028),
            (0.09, 0.79, 0.090),
            (0.12, 0.75, 0.120),
            (0.50, 0.75, 0.500),
            (0.88, 0.75, 0.880),
            (0.91, 0.79, 0.910),
            (0.98, 0.79, 0.972),
            (1.00, 0.75, 0.982),
        ]
        n_rad = 12
    else:
        profile = [
            (0.00, 0.75, 0.018),
            (0.12, 0.75, 0.120),
            (0.50, 0.75, 0.500),
            (0.88, 0.75, 0.880),
            (1.00, 0.75, 0.982),
        ]
        n_rad = 8

    rings: list[list[bmesh.types.BMVert]] = []
    for x_pos, rad, _u in profile:
        ring = []
        for k in range(n_rad):
            # Start seam (k=0 -> V=0/1) on the bottom (-Z) so side equators stay continuous.
            th = -0.5 * math.pi + (2.0 * math.pi * k) / float(n_rad)
            ring.append(bm.verts.new((x_pos, rad * math.cos(th), rad * math.sin(th))))
        rings.append(ring)

    for ix in range(len(profile) - 1):
        x0 = profile[ix][0]
        x1 = profile[ix + 1][0]
        u0 = profile[ix][2]
        u1 = profile[ix + 1][2]
        is_banding = (x1 <= 0.12 + 1e-4) or (x0 >= 0.88 - 1e-4)
        r0 = rings[ix]
        r1 = rings[ix + 1]
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            v0 = k / float(n_rad)
            v1 = (k + 1) / float(n_rad)
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.smooth = True
            f.material_index = 1 if is_banding else 0
            f[tag_layer] = 1
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv

    # Recessed 8cm inner bore lip + matte-black interior disc across ALL LODs (single-material spline safe!)
    for x_edge, x_back, u_edge, u_back, u_cap in (
        (0.00, 0.08, 0.018, 0.025, 0.005),
        (1.00, 0.92, 0.982, 0.975, 0.995),
    ):
        r_outer = rings[0] if x_edge == 0.0 else rings[-1]
        r_inner = [
            bm.verts.new((
                x_back,
                0.67 * math.cos(-0.5 * math.pi + 2.0 * math.pi * k / n_rad),
                0.67 * math.sin(-0.5 * math.pi + 2.0 * math.pi * k / n_rad),
            ))
            for k in range(n_rad)
        ]
        v_center = bm.verts.new((x_back, 0.0, 0.0))
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            v0 = k / float(n_rad)
            v1 = (k + 1) / float(n_rad)
            verts = (r_outer[kn], r_inner[kn], r_inner[k], r_outer[k]) if x_edge == 0.0 else (r_outer[k], r_inner[k], r_inner[kn], r_outer[kn])
            uvs = ((u_edge, v1), (u_back, v1), (u_back, v0), (u_edge, v0)) if x_edge == 0.0 else ((u_edge, v0), (u_back, v0), (u_back, v1), (u_edge, v1))
            f = bm.faces.new(verts)
            f.smooth = True
            f[tag_layer] = 1
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

            cap_verts = (r_inner[kn], v_center, r_inner[k]) if x_edge == 0.0 else (r_inner[k], v_center, r_inner[kn])
            cf = bm.faces.new(cap_verts)
            cf.smooth = False
            cf[tag_layer] = 1
            for loop in cf.loops:
                loop[uv_layer].uv = (u_cap, 0.50)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_copper_pipe() -> None:
    """Export SM_FF_CopperPipe_Mk1 (spline segment mesh X=[0,1], R=0.75) with LOD0..LOD2."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    pipe_mat = _ensure_copper_pipe_preview_material("MI_FF_CopperPipe_Mk1")
    banding_mat = _ensure_copper_pipe_preview_material("MI_FF_CopperPipe_Mk1_Banding")

    lod_root = bpy.data.objects.new("LOD_SM_FF_CopperPipe_Mk1", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs: list[bpy.types.Object] = []
    for lod_level in range(3):
        pipe_obj = _part(
            f"SM_FF_CopperPipe_Mk1_LOD{lod_level}",
            _build_copper_pipe_bmesh(lod_level),
            pipe_mat,
            export_col,
            0.0,
            sharp_angle_deg=55.0,
        )
        pipe_obj.data.materials.append(banding_mat)
        bpy.context.view_layer.objects.active = pipe_obj
        bpy.ops.object.select_all(action="DESELECT")
        pipe_obj.select_set(True)
        mp.apply_weighted_normals(pipe_obj)

        mesh = pipe_obj.data
        while len(mesh.uv_layers) < 2:
            mesh.uv_layers.new(name="Lightmap")
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers[1].name = "Lightmap"
        mesh.uv_layers.active_index = 1
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh.uv_layers.active_index = 0

        pipe_obj.parent = lod_root
        if lod_level > 0:
            pipe_obj.hide_render = True
        lod_objs.append(pipe_obj)

    cam_loc = Vector((2.15, -2.05, 1.35))
    target = Vector((0.50, 0.0, 0.0))
    cam_lens = 44.0
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_CopperPipe_Mk1: lod_tris={lod_tris}")

    blend_out = BLEND_DIR / "SM_FF_CopperPipe_Mk1.blend"
    fbx_out = EXPORT_DIR / "SM_FF_CopperPipe_Mk1.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(
        blend_out,
        ICON_DIR / "T_Icon_CopperPipe_Mk1_256.png",
        ICON_DIR / "T_Icon_CopperPipe_Mk1_512.png",
    )
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_CopperPipe_Mk1.png", cam_loc, target, cam_lens=cam_lens)


def _make_pipe_pole_parts(height_m: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    plinth_h = min(0.38, height_m * 0.45)
    parts.append(_part("Pole_Plinth", mp.bm_frustum(0.0, plinth_h, 0.44, 0.44, 0.32, 0.32), stone, col, 0.015))
    parts.append(_part("Pole_FootRing", mp.bm_cylinder((0.0, 0.0, plinth_h + 0.04), 0.34, 0.10, 12, "Z"), iron, col, 0.008))

    shaft_len = max(0.20, height_m - plinth_h - 0.04)
    shaft_zc = plinth_h + shaft_len * 0.5
    parts.append(_part("Pole_Shaft", mp.bm_cylinder((0.0, 0.0, shaft_zc), 0.17, shaft_len, 12, "Z", radius2=0.15), copper, col, 0.0))
    parts.append(_part("Pole_TopCollar", mp.bm_cylinder((0.0, 0.0, height_m - 0.06), 0.24, 0.12, 12, "Z"), brass, col, 0.008))

    if height_m > 1.50:
        for rz in (1.00, 2.00, 3.00):
            if rz < height_m - 0.22:
                parts.append(_part(f"Pole_Band_{rz:.1f}", mp.bm_tube_ring((0.0, 0.0, rz), 0.21, 0.15, 0.10, 12, "Z"), iron, col, 0.0))

    return parts


def _make_pipe_support_head_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Cradle head matching PipelineSupport_static: base at Z_local=0, pipe centerline at Z_local=+1.00m along X."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # Neck column bridging pole top (Z_local=-0.04..+0.26)
    parts.append(_part("Head_Neck", mp.bm_cylinder((0.0, 0.0, +0.10), 0.24, 0.30, 12, "Z", radius2=0.30), iron, col, 0.0))
    parts.append(_part("Head_CrossSaddle", mp.bm_box((0.0, 0.0, +0.26), (0.62, 1.88, 0.16)), brass, col, 0.012))

    # Flanking upright yoke arms rising from Z=0.26 to pipe equator Z=+1.00
    for sy in (-0.86, +0.86):
        parts.append(_part(f"Head_YokeArm_{sy:.2f}", mp.bm_box((0.0, sy, +0.68), (0.42, 0.18, 0.84)), iron, col, 0.01))
        parts.append(_part(f"Head_BoltBoss_{sy:.2f}", mp.bm_cylinder((0.0, sy * 1.12, +1.00), 0.12, 0.14, 10, "Y"), brass, col, 0.005))

    # Circular hinged brass pipe collar wrapping YZ around pipe centerline (0, 0, +1.00)
    parts.append(_part("Head_ClampRing", mp.bm_tube_ring((0.0, 0.0, +1.00), 0.90, 0.74, 0.32, 20, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Head_OuterBelt", mp.bm_tube_ring((0.0, 0.0, +1.00), 0.94, 0.86, 0.16, 20, "X"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Head_TopCrown", mp.bm_box((0.0, 0.0, +1.93), (0.42, 0.36, 0.14)), iron, col, 0.008))

    return parts


def build_copper_pipe_supports() -> None:
    """Export SM_FF_CopperPipePole_01..04 + SM_FF_CopperPipeSupport_Head + Composite Icon/QA."""
    heights = [
        ("SM_FF_CopperPipePole_01", 0.75),
        ("SM_FF_CopperPipePole_02", 1.75),
        ("SM_FF_CopperPipePole_03", 2.75),
        ("SM_FF_CopperPipePole_04", 3.75),
    ]
    for pole_name, h_m in heights:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t2_materials()
        parts = _make_pipe_pole_parts(h_m, mats, col)
        ucx = [(f"UCX_{pole_name}_01", (0.0, 0.0, h_m * 0.5), (0.68, 0.68, h_m))]
        mp.finalize_and_export_hero(
            mesh_name=pole_name,
            parts=parts,
            ucx_boxes=ucx,
            export_col=col,
            mat_ucx=mats["M_FF_WroughtIron"],
            cam_loc=Vector((4.5, -4.5, h_m + 1.5)),
            target=Vector((0.0, 0.0, h_m * 0.5)),
            lights=STD_LIGHTS,
            blend_out=BLEND_DIR / f"{pole_name}.blend",
            fbx_out=EXPORT_DIR / f"{pole_name}.fbx",
            texels_per_meter=0.45,
        )

    # Support Head mesh
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_h = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    head_parts = _make_pipe_support_head_parts(mats, col_h)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CopperPipeSupport_Head",
        parts=head_parts,
        ucx_boxes=[("UCX_SM_FF_CopperPipeSupport_Head_01", (0.0, 0.0, 1.00), (0.70, 1.92, 1.95))],
        export_col=col_h,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((3.2, -3.2, 2.2)),
        target=Vector((0.0, 0.0, 1.0)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CopperPipeSupport_Head.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CopperPipeSupport_Head.fbx",
        texels_per_meter=0.50,
    )

    # Composite Assembled Pole_02 (Z=0..1.75) + Head (Z_base=0.75? Wait for height 175 Pole_01=0.75 + Head=+0.75 => pipe at 1.75!)
    # Show default placement: Pole_01 (0..0.75m) + Head at Z=+0.75m -> centerline at Z=1.75m!
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_c = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    for o in _make_pipe_pole_parts(0.75, mats, col_c):
        mp.apply_box_uv(o.data, 0.45, True)
        mp.apply_weighted_normals(o)
    for o in _make_pipe_support_head_parts(mats, col_c):
        mp.apply_box_uv(o.data, 0.50, True)
        mp.apply_weighted_normals(o)
        o.location = (0.0, 0.0, 0.75)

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
    comp_blend = SCRATCH_BLEND_DIR / "Icon_CopperPipeSupport.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, ICON_DIR / "T_Icon_CopperPipeSupport_256.png", ICON_DIR / "T_Icon_CopperPipeSupport_512.png")
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_CopperPipeSupport.png", cam_loc, target, cam_lens=42.0)


def _add_fitting_flange(
    parts: list[bpy.types.Object],
    tag: str,
    end_pos: tuple[float, float, float],
    axis: str,
    sign: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    ex, ey, ez = end_pos
    dx = sign if axis == "X" else 0.0
    dy = sign if axis == "Y" else 0.0
    parts.append(_part(f"{tag}_Neck", mp.bm_cylinder((ex - dx * 0.48, ey - dy * 0.48, ez), 0.68, 0.60, 20, axis), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part(f"{tag}_Flange", mp.bm_tube_ring((ex - dx * 0.11, ey - dy * 0.11, ez), 0.88, 0.64, 0.22, 20, axis), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part(f"{tag}_Ring", mp.bm_tube_ring((ex - dx * 0.28, ey - dy * 0.28, ez), 0.76, 0.67, 0.12, 16, axis), brass, col, 0.0))
    mp.add_pipe_port_void_disc(
        parts, f"{tag}_Void", (ex - dx * 0.13, ey - dy * 0.13, ez),
        radius=0.66, normal_axis=axis, col=col, thickness=0.04, segments=20, mat_void=mats["M_FF_PortVoid"],
    )


def build_brass_junctions() -> None:
    """Export SM_FF_BrassJunction_Cross and SM_FF_BrassJunction_T."""
    for is_cross in (True, False):
        mname = "SM_FF_BrassJunction_Cross" if is_cross else "SM_FF_BrassJunction_T"
        icon_stem = "BrassJunction_Cross" if is_cross else "BrassJunction_T"
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t2_materials()
        brass = mats["M_FF_Brass"]
        iron = mats["M_FF_WroughtIron"]
        parts: list[bpy.types.Object] = []

        # Central manifold chest (max radius 0.83 < 0.85 behind recessed port voids!):
        # PrimaryMetal (WroughtIron) structural manifold body + AccentMetal (Brass) outer trim collars/band/finial.
        parts.append(_part("Jnc_Core", mp.bm_cylinder((0.0, 0.0, 0.0), 0.78, 1.48, 16, "Z"), iron, col, 0.0, sharp_angle_deg=45.0))
        parts.append(_part("Jnc_MidBelt", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.83, 0.74, 0.24, 16, "Z"), brass, col, 0.0))
        parts.append(_part("Jnc_TopDome", mp.bm_cylinder((0.0, 0.0, 0.84), 0.72, 0.24, 16, "Z", radius2=0.40), iron, col, 0.0))
        parts.append(_part("Jnc_TopCap", mp.bm_cylinder((0.0, 0.0, 1.02), 0.24, 0.18, 12, "Z"), brass, col, 0.008))

        _add_fitting_flange(parts, "Jnc_NegX", (-1.00, 0.0, 0.0), "X", -1.0, mats, col)
        _add_fitting_flange(parts, "Jnc_PosX", (+1.00, 0.0, 0.0), "X", +1.0, mats, col)
        _add_fitting_flange(parts, "Jnc_PosY", (0.0, +1.00, 0.0), "Y", +1.0, mats, col)
        if is_cross:
            _add_fitting_flange(parts, "Jnc_NegY", (0.0, -1.00, 0.0), "Y", -1.0, mats, col)
        else:
            # Blank off -Y wall cleanly on T-Junction
            parts.append(_part("Jnc_BlankCap", mp.bm_cylinder((0.0, -0.78, 0.0), 0.56, 0.16, 14, "Y"), iron, col, 0.008))

        mp.finalize_and_export_hero(
            mesh_name=mname,
            parts=parts,
            ucx_boxes=[(f"UCX_{mname}_01", (0.0, 0.0, 0.0), (2.00, 2.00, 1.90))],
            export_col=col,
            mat_ucx=iron,
            cam_loc=Vector((3.2, -3.4, 2.5)),
            target=Vector((0.0, 0.0, 0.0)),
            lights=STD_LIGHTS,
            blend_out=BLEND_DIR / f"{mname}.blend",
            fbx_out=EXPORT_DIR / f"{mname}.fbx",
            icon_256=ICON_DIR / f"T_Icon_{icon_stem}_256.png",
            icon_512=ICON_DIR / f"T_Icon_{icon_stem}_512.png",
            cam_lens=42.0,
            texels_per_meter=0.50,
            qa_out=QA_DIR / f"QA_{mname}.png",
        )


def build_brass_valve() -> None:
    """Export SM_FF_BrassValve (PumpMesh loc=(+70,0,0), rot=(0,-180,0) -> ports at -0.25 and +1.20 on X)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    cx = 0.475
    # Barrel spanning X = [-0.085, +1.035] behind deep flanges & recessed matte-black port voids (-X Input=Iron, +X Output=Brass)
    parts.append(_part("Vlv_PipeBody", mp.bm_cylinder((cx, 0.0, 0.0), 0.74, 1.12, 20, "X"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Vlv_FlangeNeg", mp.bm_tube_ring((-0.15, 0.0, 0.0), 0.90, 0.64, 0.22, 20, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Vlv_FlangePos", mp.bm_tube_ring((+1.10, 0.0, 0.0), 0.90, 0.64, 0.22, 20, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    mp.add_pipe_port_void_disc(parts, "Vlv_VoidNeg", (-0.13, 0.0, 0.0), radius=0.66, normal_axis="-X", col=col, thickness=0.04, segments=20, mat_void=mats["M_FF_PortVoid"])
    mp.add_pipe_port_void_disc(parts, "Vlv_VoidPos", (+1.08, 0.0, 0.0), radius=0.66, normal_axis="+X", col=col, thickness=0.04, segments=20, mat_void=mats["M_FF_PortVoid"])

    # Gate Valve Housing + Vertical Bonnet + Spoked Handwheel
    parts.append(_part("Vlv_GateChest", mp.bm_box((cx, 0.0, +0.18), (0.68, 1.56, 1.56)), iron, col, 0.015))
    parts.append(_part("Vlv_BonnetNeck", mp.bm_cylinder((cx, 0.0, +1.08), 0.34, 0.48, 14, "Z", radius2=0.22), brass, col, 0.0))
    parts.append(_part("Vlv_Stem", mp.bm_cylinder((cx, 0.0, +1.36), 0.08, 0.42, 10, "Z"), iron, col, 0.0))
    parts.append(_part("Vlv_WheelRim", mp.bm_tube_ring((cx, 0.0, +1.50), 0.72, 0.56, 0.10, 18, "Z"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Vlv_WheelHub", mp.bm_cylinder((cx, 0.0, +1.50), 0.16, 0.14, 10, "Z"), copper, col, 0.0))
    for k in range(3):
        ang = math.radians(k * 60.0)
        dx, dy = 0.62 * math.cos(ang), 0.62 * math.sin(ang)
        parts.append(_part(f"Vlv_Spoke_{k}", mp.bm_beam((cx - dx, -dy, +1.50), (cx + dx, +dy, +1.50), 0.07, 0.08), brass, col, 0.0))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BrassValve",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_BrassValve_01", (cx, 0.0, 0.35), (1.45, 1.65, 2.25))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((cx + 2.8, -3.0, 2.2)),
        target=Vector((cx, 0.0, 0.35)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BrassValve.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BrassValve.fbx",
        icon_256=ICON_DIR / "T_Icon_BrassValve_256.png",
        icon_512=ICON_DIR / "T_Icon_BrassValve_512.png",
        cam_lens=42.0,
        texels_per_meter=0.50,
        qa_out=QA_DIR / "QA_SM_FF_BrassValve.png",
    )


def build_clockwork_pump() -> None:
    """
    Export SM_FF_ClockworkPump (Build_PipelinePump_C).
    PumpMesh_GEN_VARIABLE has RelativeScale3D=(0.76, 0.76, 0.76) on RootComponent, so mesh-local geometry
    uses Blender = (+ax/76, -ay/76, +az/76) so the housing wraps proudly around the 0.75-0.80 m pipe.
    """
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Outer copper pressure sleeve wrapping around the 0.75-0.80m pipe (R_mesh=1.14m -> R_actor=0.866m) (-X Input=Iron, +X Output=Brass)
    parts.append(_part("Pmp_PipeCore", mp.bm_cylinder((+0.296, 0.0, 0.0), 1.14, 4.16, 20, "X"), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Pmp_FlangeIn", mp.bm_tube_ring((-1.85, 0.0, 0.0), 1.28, 1.00, 0.26, 20, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Pmp_FlangeOut", mp.bm_tube_ring((+2.44, 0.0, 0.0), 1.28, 1.00, 0.26, 20, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Pmp_ClampIn", mp.bm_tube_ring((-1.52, 0.0, 0.0), 1.22, 1.10, 0.16, 20, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Pmp_ClampOut", mp.bm_tube_ring((+2.10, 0.0, 0.0), 1.22, 1.10, 0.16, 20, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
    mp.add_pipe_port_void_disc(parts, "Pmp_VoidIn", (-1.83, 0.0, 0.0), radius=1.02, normal_axis="-X", col=col, thickness=0.05, segments=20, mat_void=mats["M_FF_PortVoid"])
    mp.add_pipe_port_void_disc(parts, "Pmp_VoidOut", (+2.42, 0.0, 0.0), radius=1.02, normal_axis="+X", col=col, thickness=0.05, segments=20, mat_void=mats["M_FF_PortVoid"])

    # Central Centrifugal Volute Drum & Iron Mounting Collar (Y_mesh=+-1.28m -> Y_actor=+-0.973m)
    parts.append(_part("Pmp_VoluteDrum", mp.bm_cylinder((-0.08, 0.0, +0.24), 1.66, 2.56, 24, "Y"), iron, col, 0.0, sharp_angle_deg=45.0))
    for sy in (-1.16, +1.16):
        parts.append(_part(f"Pmp_VoluteRib_{sy:.2f}", mp.bm_tube_ring((-0.08, sy, +0.24), 1.74, 1.56, 0.20, 24, "Y"), brass, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Pmp_BaseSkid", mp.bm_box((-0.08, 0.0, -1.28), (2.15, 2.30, 0.26)), iron, col, 0.015))

    # Twin Brass Air-Chamber Pressure Domes + Neck Collars + Sight Glow Band
    for dx in (-0.54, +0.44):
        parts.append(_part(f"Pmp_DomeCollar_{dx:.2f}", mp.bm_tube_ring((dx, 0.0, +1.56), 0.60, 0.50, 0.12, 16, "Z"), iron, col, 0.0))
        parts.append(_part(f"Pmp_Dome_{dx:.2f}", mp.bm_cylinder((dx, 0.0, +1.96), 0.54, 0.90, 16, "Z"), brass, col, 0.0))
        parts.append(_part(f"Pmp_DomeCap_{dx:.2f}", mp.bm_cylinder((dx, 0.0, +2.54), 0.57, 0.34, 16, "Z", radius2=0.18), copper, col, 0.0))
    parts.append(_part("Pmp_SightBand", mp.bm_box((+1.36, -1.16, +0.26), (0.86, 0.22, 0.72)), iron, col, 0.01))
    parts.append(_part("Pmp_GlowSlit", mp.bm_box((+1.36, -1.28, +0.26), (0.62, 0.08, 0.44)), ember, col, 0.0, smooth=False))

    # Side Flywheel / Governor Gear Wheel on -Y side (clear outside widened volute drum)
    parts.append(_part("Pmp_GearRim", mp.bm_tube_ring((-0.08, -1.46, +0.24), 1.06, 0.86, 0.18, 20, "Y"), brass, col, 0.0))
    parts.append(_part("Pmp_GearHub", mp.bm_cylinder((-0.08, -1.42, +0.24), 0.28, 0.42, 12, "Y"), iron, col, 0.0))
    for k in range(3):
        ang = math.radians(k * 60.0)
        dx, dz = 0.92 * math.cos(ang), 0.92 * math.sin(ang)
        parts.append(_part(f"Pmp_GearSpoke_{k}", mp.bm_beam((-0.08 - dx, -1.46, +0.24 - dz), (-0.08 + dx, -1.46, +0.24 + dz), 0.09, 0.10), oak, col, 0.0))

    # Integrated Brass Power Insulator Mast -> PowerInput Actor (+177.82, +45.121, +111.528) cm at 0.76x scale
    px, py, pz = +2.340, -0.594, +1.468
    parts.append(_part("Pmp_PowBracket", mp.bm_beam((+1.45, -0.45, +0.92), (px, py, pz - 0.288), 0.18, 0.18), iron, col, 0.008))
    parts.append(_part("Pmp_PowPost", mp.bm_cylinder((px, py, pz - 0.21), 0.19, 0.44, 12, "Z"), oak, col, 0.0))
    parts.append(_part("Pmp_PowCap", mp.bm_cylinder((px, py, pz - 0.03), 0.23, 0.18, 12, "Z"), brass, col, 0.0))
    parts.append(_part("Pmp_PowPin", mp.bm_cylinder((px, py, pz + 0.09), 0.12, 0.18, 10, "Z"), copper, col, 0.0))

    # Side Bracket -> BP_ProductionIndicatorInstanced Actor (+157, -118, -12) cm at 0.76x scale
    parts.append(_part("Pmp_IndArm", mp.bm_beam((+1.82, +0.98, -0.158), (+2.066, +1.553, -0.158), 0.18, 0.18), iron, col, 0.008))
    parts.append(_part("Pmp_IndBezel", mp.bm_cylinder((+2.066, +1.553, -0.158), 0.20, 0.22, 12, "Z"), brass, col, 0.0))

    tris_check = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[SM_FF_ClockworkPump] Pre-export tris={tris_check} (budget 5000)")
    if tris_check > 5000:
        raise RuntimeError(f"SM_FF_ClockworkPump tris {tris_check} exceeds 5000")

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ClockworkPump",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_ClockworkPump_Pipe", (+0.296, 0.0, 0.0), (4.54, 2.50, 2.50)),
            ("UCX_SM_FF_ClockworkPump_Volute", (-0.08, 0.0, +0.55), (3.10, 2.75, 3.60)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((6.2, -6.5, 3.8)),
        target=Vector((0.30, 0.0, +0.45)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ClockworkPump.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ClockworkPump.fbx",
        icon_256=ICON_DIR / "T_Icon_ClockworkPump_256.png",
        icon_512=ICON_DIR / "T_Icon_ClockworkPump_512.png",
        cam_lens=42.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkPump.png",
    )


def build_stone_cistern() -> None:
    """Export SM_FF_StoneCistern + SM_FF_StoneCistern_Glass (panoramic arched bays, sockets Foot_01..04, ports (0, +-2.00, 1.75))."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    cobble = mats["M_FF_StoneCobble"]
    brick = mats["M_FF_CastleBrick"]
    basalt = mats["M_FF_DarkBasalt"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    parts: list[bpy.types.Object] = []

    # 1. Recessed Lower Pedestal Core (R=1.74m, Z=0..2.65m) + Compact Anchor Plinths over Foot_01..Foot_04
    parts.append(_part("Cis_Plinth", mp.bm_cylinder((0.0, 0.0, 0.44), 1.90, 0.88, 16, "Z", radius2=1.78), cobble, col, 0.02, sharp_angle_deg=45.0))
    parts.append(_part("Cis_LowerNeck", mp.bm_cylinder((0.0, 0.0, 1.76), 1.66, 1.76, 16, "Z"), stone, col, 0.0, sharp_angle_deg=45.0))
    for sname, (fx, fy, _fz) in CISTERN_SOCKETS:
        parts.append(_part(f"Cis_Pier_{sname}", mp.bm_frustum(0.0, 0.78, 0.56, 0.56, 0.44, 0.44, cx=fx, cy=fy), stone, col, 0.02))
        parts.append(_part(f"Cis_PierCap_{sname}", mp.bm_box((fx, fy, 0.80), (0.94, 0.94, 0.12)), basalt, col, 0.01))

    # 2. Panoramic Arched Stone & Brick Gallery Drum (Z=2.65..6.65m) framing live glass & fluid inside
    parts.append(_part("Cis_CorbelRing", mp.bm_cylinder((0.0, 0.0, 2.74), 2.15, 0.42, 20, "Z", radius2=2.72), stone, col, 0.01, sharp_angle_deg=45.0))
    parts.append(_part("Cis_SillRing", mp.bm_cylinder((0.0, 0.0, 2.94), 2.58, 0.42, 20, "Z"), stone, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Cis_ChamberBed", mp.bm_cylinder((0.0, 0.0, 3.12), 2.36, 0.10, 20, "Z"), basalt, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Cis_BasinLip", mp.bm_tube_ring((0.0, 0.0, 3.12), 2.66, 2.36, 0.16, 20, "Z"), basalt, col, 0.0))
    parts.append(_part("Cis_UpperCornice", mp.bm_tube_ring((0.0, 0.0, 6.46), 2.62, 2.32, 0.36, 20, "Z"), brick, col, 0.0))

    # 8 Dressed-Stone Piers at R=2.48m + 8 Arched Brick Lintel Spans leaving wide-open viewing bays
    pier_bm = bmesh.new()
    arch_bm = bmesh.new()
    for k in range(8):
        deg = k * 45.0 + 22.5
        th0 = math.radians(deg)
        th1 = math.radians(deg + 45.0)
        bx, by = 2.48 * math.cos(th0), 2.48 * math.sin(th0)
        mp._append_bm(pier_bm, mp.bm_box((bx, by, 4.74), (0.34, 0.38, 3.24), (0.0, 0.0, deg)))
        parts.append(_part(f"Cis_PierBase_{k}", mp.bm_box((bx, by, 3.24), (0.40, 0.44, 0.16), (0.0, 0.0, deg)), basalt, col, 0.008))
        parts.append(_part(f"Cis_PierCap_{k}", mp.bm_box((bx, by, 6.22), (0.40, 0.44, 0.16), (0.0, 0.0, deg)), basalt, col, 0.008))
        # Continuous curved medieval arch spandrel between piers k and k+1 (Z_top=6.32, crown Z_bot=6.14)
        n_seg = 8
        arc_span = (th1 - th0) * 0.80
        arc_mid = 0.5 * (th0 + th1)
        stations: list[tuple[bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert]] = []
        r_in_arch, r_out_arch, z_top = 2.34, 2.62, 6.32
        for s_idx in range(n_seg + 1):
            t = s_idx / float(n_seg)
            ang = arc_mid + (t - 0.5) * arc_span
            ca, sa = math.cos(ang), math.sin(ang)
            z_bot = 5.54 + 0.60 * math.sin(math.pi * t)
            stations.append((
                arch_bm.verts.new((r_in_arch * ca, r_in_arch * sa, z_bot)),
                arch_bm.verts.new((r_out_arch * ca, r_out_arch * sa, z_bot)),
                arch_bm.verts.new((r_out_arch * ca, r_out_arch * sa, z_top)),
                arch_bm.verts.new((r_in_arch * ca, r_in_arch * sa, z_top)),
            ))
        for s_idx in range(n_seg):
            s0, s1 = stations[s_idx], stations[s_idx + 1]
            for c0 in range(4):
                c1 = (c0 + 1) % 4
                arch_bm.faces.new((s0[c0], s1[c0], s1[c1], s0[c1]))
        arch_bm.faces.new((stations[0][0], stations[0][1], stations[0][2], stations[0][3]))
        arch_bm.faces.new((stations[-1][3], stations[-1][2], stations[-1][1], stations[-1][0]))
    bmesh.ops.recalc_face_normals(pier_bm, faces=pier_bm.faces)
    bmesh.ops.recalc_face_normals(arch_bm, faces=arch_bm.faces)
    parts.append(_part("Cis_BayPiers", pier_bm, stone, col, bevel_width=0.012, smooth=False))
    parts.append(_part("Cis_BayArches", arch_bm, brick, col, bevel_width=0.0, smooth=True, sharp_angle_deg=42.0))

    parts.append(_part("Cis_IronHoop_3.28", mp.bm_tube_ring((0.0, 0.0, 3.28), 2.70, 2.52, 0.12, 20, "Z"), iron, col, 0.0))
    parts.append(_part("Cis_IronHoop_6.05", mp.bm_tube_ring((0.0, 0.0, 6.05), 2.70, 2.52, 0.12, 20, "Z"), iron, col, 0.0))

    # Internal Copper Standpipe & Brass Intake Diffuser visible inside the fluid chamber
    parts.append(_part("Cis_InnerStandpipe", mp.bm_cylinder((0.0, 0.0, 4.82), 0.38, 3.42, 14, "Z"), copper, col, 0.0))
    parts.append(_part("Cis_InnerDiffuser", mp.bm_cylinder((0.0, 0.0, 3.35), 0.72, 0.44, 14, "Z", radius2=0.40), brass, col, 0.0))
    parts.append(_part("Cis_InnerBraceRing", mp.bm_tube_ring((0.0, 0.0, 4.80), 0.52, 0.36, 0.14, 14, "Z"), brass, col, 0.0))

    # 3. Flush Dressed-Stone Ladder Backing Pilasters at X = +-2.52 (outer face +-2.76m flush behind vanilla ladders at +-2.85m)
    for sx in (-1.0, 1.0):
        parts.append(_part(f"Cis_LadPilaster_{sx}", mp.bm_box((sx * 2.52, 0.0, 3.45), (0.48, 1.18, 6.90)), stone, col, 0.015))
        parts.append(_part(f"Cis_LadHeader_{sx}", mp.bm_box((sx * 2.56, 0.0, 6.76), (0.64, 1.32, 0.36)), basalt, col, 0.012))

    # 4. Exposed Cardinal Y Pipe Ports at EXACT (0.00, +-2.00, 1.75) -> UE (0, -+200, 175)
    for sy in (-1.0, 1.0):
        ym = sy * 2.00
        parts.append(_part(f"Cis_PipeSaddle_{sy}", mp.bm_box((0.0, ym - sy * 0.48, 0.96), (0.76, 0.44, 0.22)), basalt, col, 0.015))
        parts.append(_part(f"Cis_PipeNeck_{sy}", mp.bm_cylinder((0.0, ym - sy * 0.44, 1.75), 0.68, 0.56, 20, "Y"), copper, col, 0.0, sharp_angle_deg=45.0))
        parts.append(_part(f"Cis_Flange_{sy}", mp.bm_tube_ring((0.0, ym - sy * 0.10, 1.75), 0.86, 0.60, 0.22, 20, "Y"), brass, col, 0.0, sharp_angle_deg=45.0))
        mp.add_pipe_port_void_disc(
            parts, f"Cis_PipeVoid_{sy}", (0.0, ym - sy * 0.12, 1.75),
            radius=0.62, normal_axis="+Y" if sy > 0 else "-Y", col=col, thickness=0.04, segments=20, mat_void=mats["M_FF_PortVoid"],
        )

    # 5. Catwalk Cornice + Copper Conical Roof & Brass Pressure Lantern Cupola (Z = 6.5..8.5m)
    parts.append(_part("Cis_RoofCornice", mp.bm_cylinder((0.0, 0.0, 6.66), 2.86, 0.34, 20, "Z"), basalt, col, 0.012))
    parts.append(_part("Cis_RoofDome", mp.bm_cylinder((0.0, 0.0, 7.42), 2.74, 1.18, 20, "Z", radius2=1.05), copper, col, 0.0, sharp_angle_deg=45.0))
    parts.append(_part("Cis_LanternDrum", mp.bm_cylinder((0.0, 0.0, 8.15), 0.78, 0.56, 12, "Z"), oak, col, 0.0))
    parts.append(_part("Cis_LanternRoof", mp.bm_cylinder((0.0, 0.0, 8.62), 0.92, 0.44, 12, "Z", radius2=0.12), brass, col, 0.0))

    tris_check = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[SM_FF_StoneCistern] Pre-export tris={tris_check} (budget 10000)")
    if tris_check > 10000:
        raise RuntimeError(f"SM_FF_StoneCistern tris {tris_check} exceeds 10000")

    ucx = [
        ("UCX_SM_FF_StoneCistern_01", (0.0, 0.0, 1.32), (3.60, 3.60, 2.64)),
        ("UCX_SM_FF_StoneCistern_02", (0.0, 0.0, 4.70), (5.50, 5.50, 4.10)),
        ("UCX_SM_FF_StoneCistern_03", (0.0, 0.0, 7.65), (4.20, 4.20, 1.80)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneCistern",
        parts=parts,
        ucx_boxes=ucx,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((9.8, -10.5, 7.8)),
        target=Vector((0.0, 0.0, 4.0)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneCistern.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneCistern.fbx",
        icon_256=ICON_DIR / "T_Icon_StoneCistern_256.png",
        icon_512=ICON_DIR / "T_Icon_StoneCistern_512.png",
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=CISTERN_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_StoneCistern.png",
    )

    mp.export_simple_auxiliary_mesh(
        mesh_name="SM_FF_StoneCistern_Glass",
        bm=mp.bm_open_cylinder((0.0, 0.0, 4.725), radius=2.38, depth=3.35, segments=24, axis="Z", uv_scale_u=3.0, uv_scale_v=1.5),
        mat_name="M_FF_ClearCisternGlass",
        blend_out=BLEND_DIR / "SM_FF_StoneCistern_Glass.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneCistern_Glass.fbx",
        cam_loc=Vector((8.5, -9.2, 6.0)),
        target=Vector((0.0, 0.0, 4.7)),
        lights=STD_LIGHTS,
        smooth=True,
        sharp_angle_deg=45.0,
        recalc_normals=False,
        texels_per_meter=0.38,
    )


def build_pipe_sight_ring() -> None:
    """Export SM_FF_PipeSightRing + SM_FF_PipeSightFluid + SM_FF_PipeSightGlass + SM_FF_PipeSightPulseRing (Build_PipelineFlowIndicator_C, X-aligned wrapping R=0.75m pipe)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # 1. Twin Stepped Brass & Iron End Collars at X = +-1.42 m (hugging R=0.75m pipe barrel, clear of pulse rings X in [-1.25..+1.25])
    bolt_bm = bmesh.new()
    for sx in (-1.0, 1.0):
        parts.append(_part(f"PSR_IronCollar_{sx}", mp.bm_tube_ring((sx * 1.42, 0.0, 0.0), 1.08, 0.74, 0.24, 24, "X"), iron, col, 0.0, sharp_angle_deg=45.0))
        parts.append(_part(f"PSR_BrassBezel_{sx}", mp.bm_tube_ring((sx * 1.30, 0.0, 0.0), 1.04, 0.74, 0.14, 24, "X"), brass, col, 0.0, sharp_angle_deg=45.0))
        for k in range(6):
            ang = math.radians(k * 60.0 + 30.0)
            by, bz = 0.94 * math.cos(ang), 0.94 * math.sin(ang)
            mp._append_bm(bolt_bm, mp.bm_cylinder((sx * 1.55, by, bz), 0.045, 0.06, 6, "X"))
    bmesh.ops.recalc_face_normals(bolt_bm, faces=bolt_bm.faces)
    parts.append(_part("PSR_CollarBolts", bolt_bm, copper, col, bevel_width=0.0, smooth=False))

    # 2. 4 Slim Wrought-Iron Tie-Rods at 45/135/225/315 deg seated inside R=0.962m (leaving R > 0.97m 360-deg clear for 3 dynamic brass pulse rings!)
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        by, bz = 0.93 * math.cos(ang), 0.93 * math.sin(ang)
        parts.append(_part(f"PSR_TieRod_{k}", mp.bm_cylinder((0.0, by, bz), 0.032, 2.72, 8, "X"), iron, col, 0.0))

    # 3. Decorative Brass Pressure Dial Gauge relocated onto the -X End Collar (X=-1.42, Z=1.18) so it never clips expanding rings
    parts.append(_part("PSR_CollarPedestal", mp.bm_cylinder((-1.42, 0.0, 1.12), 0.14, 0.16, 12, "Z"), iron, col, 0.0))
    parts.append(_part("PSR_CollarDialRing", mp.bm_cylinder((-1.42, 0.0, 1.26), 0.20, 0.11, 16, "Y"), brass, col, 0.0))
    parts.append(_part("PSR_CollarDialFace", mp.bm_cylinder((-1.42, 0.0, 1.26), 0.15, 0.13, 14, "Y"), copper, col, 0.0))

    tris_check = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[SM_FF_PipeSightRing] Pre-export tris={tris_check} (budget 3000)")
    if tris_check > 3000:
        raise RuntimeError(f"SM_FF_PipeSightRing tris {tris_check} exceeds 3000")

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_PipeSightRing",
        parts=parts,
        ucx_boxes=[],  # Zero collision shapes matching vanilla SM_StatusInd_01 so traces click through to the pipeline underneath!
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((3.2, -3.6, 2.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_PipeSightRing.blend",
        fbx_out=EXPORT_DIR / "SM_FF_PipeSightRing.fbx",
        icon_256=ICON_DIR / "T_Icon_PipeSightRing_256.png",
        icon_512=ICON_DIR / "T_Icon_PipeSightRing_512.png",
        cam_lens=42.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_PipeSightRing.png",
    )

    mp.export_simple_auxiliary_mesh(
        mesh_name="SM_FF_PipeSightFluid",
        bm=mp.bm_cylinder((0.0, 0.0, 0.0), 0.87, 2.54, 24, "X"),
        mat_name="M_FF_CisternLiquid",
        blend_out=BLEND_DIR / "SM_FF_PipeSightFluid.blend",
        fbx_out=EXPORT_DIR / "SM_FF_PipeSightFluid.fbx",
        cam_loc=Vector((2.8, -3.2, 1.8)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=STD_LIGHTS,
        smooth=True,
        sharp_angle_deg=45.0,
        recalc_normals=True,
        texels_per_meter=0.45,
    )

    mp.export_simple_auxiliary_mesh(
        mesh_name="SM_FF_PipeSightGlass",
        bm=mp.bm_open_cylinder((0.0, 0.0, 0.0), radius=0.90, depth=2.60, segments=24, axis="X", uv_scale_u=2.0, uv_scale_v=1.5),
        mat_name="M_FF_ClearCisternGlass",
        blend_out=BLEND_DIR / "SM_FF_PipeSightGlass.blend",
        fbx_out=EXPORT_DIR / "SM_FF_PipeSightGlass.fbx",
        cam_loc=Vector((2.8, -3.2, 1.8)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=STD_LIGHTS,
        smooth=True,
        sharp_angle_deg=45.0,
        recalc_normals=False,
        texels_per_meter=0.45,
    )

    # 4. New SM_FF_PipeSightPulseRing (sculpted brass & wrought-iron dynamic expansion collar, 3 instances animated in C++)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    p_col = toolkit._get_or_create_collection("Export_Model")
    p_mats = mp.ensure_t2_materials()
    p_brass = p_mats["M_FF_Brass"]
    p_iron = p_mats["M_FF_WroughtIron"]
    ring_parts: list[bpy.types.Object] = []
    ring_parts.append(_part("PSPR_BrassBand", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.075, 0.985, 0.24, 24, "X"), p_brass, p_col, 0.0, sharp_angle_deg=45.0))
    for sx_rim in (-0.12, 0.12):
        ring_parts.append(_part(f"PSPR_IronTrim_{sx_rim:+.2f}", mp.bm_tube_ring((sx_rim, 0.0, 0.0), 1.015, 0.985, 0.025, 24, "X"), p_iron, p_col, 0.0, sharp_angle_deg=45.0))
    for k in range(8):
        ang = math.radians(k * 45.0)
        ly, lz = 1.08 * math.cos(ang), 1.08 * math.sin(ang)
        lug = _part(f"PSPR_BrassLug_{k}", mp.bm_box((0.0, 0.0, 0.0), (0.20, 0.08, 0.06)), p_brass, p_col, 0.004)
        lug.location = Vector((0.0, ly, lz))
        lug.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
        ring_parts.append(lug)

    pulse_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ring_parts)
    print(f"[SM_FF_PipeSightPulseRing] Pre-export tris={pulse_tris} (budget 1000)")
    if pulse_tris > 1000:
        raise RuntimeError(f"SM_FF_PipeSightPulseRing tris {pulse_tris} exceeds 1000")

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_PipeSightPulseRing",
        parts=ring_parts,
        ucx_boxes=[],
        export_col=p_col,
        mat_ucx=p_iron,
        cam_loc=Vector((2.6, -2.8, 1.8)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_PipeSightPulseRing.blend",
        fbx_out=EXPORT_DIR / "SM_FF_PipeSightPulseRing.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=42.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_PipeSightPulseRing.png",
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Tier 3 pipe logistics, fittings, and cistern meshes.")
    parser.add_argument("--only-pipe", action="store_true", help="Only rebuild SM_FF_CopperPipe_Mk1.")
    parser.add_argument("--only-pipe-and-pump", action="store_true", help="Only rebuild SM_FF_CopperPipe_Mk1 and SM_FF_ClockworkPump.")
    parser.add_argument("--only-pipe-sight", action="store_true", help="Only rebuild SM_FF_PipeSight* meshes.")
    parser.add_argument("--only-junctions", action="store_true", help="Only rebuild SM_FF_BrassJunction_Cross and SM_FF_BrassJunction_T.")
    args, _ = parser.parse_known_args(argv)
    if args.only_pipe:
        build_copper_pipe()
        return 0
    if args.only_pipe_and_pump:
        build_copper_pipe()
        build_clockwork_pump()
        return 0
    if args.only_pipe_sight:
        build_pipe_sight_ring()
        return 0
    if args.only_junctions:
        build_brass_junctions()
        return 0
    build_copper_pipe()
    build_copper_pipe_supports()
    build_brass_junctions()
    build_brass_valve()
    build_clockwork_pump()
    build_stone_cistern()
    build_pipe_sight_ring()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
