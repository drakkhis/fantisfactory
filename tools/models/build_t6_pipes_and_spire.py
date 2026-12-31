#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 Pipeline Mk.2, Pressure Pump Mk.2 & Aether Wind Spire:
  1. SM_FF_MithrilPipe_Mk2           (Build_PipelineMK2_C & Build_PipelineMK2_NoIndicator_C)
       - X in [0.00, 1.00] m, R=0.75m barrel + R=0.80m end flanges + R=0.785m center band
       - Single slot MI_FF_MithrilPipe_Mk2 with recessed 8cm bore lips + matte-black end caps on all 3 LODs
  2. SM_FF_ArcanePressurePump_Mk2    (Build_PipelinePumpMk2_C)
       - PumpMesh Transform in UE: loc=(-29, 0, 0) -> inlet X=-1.71, outlet X=+2.29
       - PowerInput at Mesh Blender (+1.455, +1.411, +0.493), Indicator at (+1.470, +0.843, +0.471)
  3. SM_FF_AetherWindSpire_Tower + SM_FF_AetherWindSpire_Sails (AFFBuildableAetherWindSpire)
       - 4 SOCKET_foot_01..04 at (+-3.10, +-3.10, 1.00)
       - Power Mast: (0.00, -3.70, 5.20) -> UE (0, +370, +520) cm
       - Sails Mount: (+2.80, 0.00, 17.80) -> UE (+280, 0, +1780) cm, R=7.4m
       - <= 12,000 tris combined

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_pipes_and_spire.py
"""

from __future__ import annotations

import argparse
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "pipes_spire"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"
PIPE_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "mithril_pipe_mk2"

SPIRE_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (+3.10, -3.10, 1.00)),
    ("foot_02", (-3.10, -3.10, 1.00)),
    ("foot_03", (-3.10, +3.10, 1.00)),
    ("foot_04", (+3.10, +3.10, 1.00)),
]

SPIRE_SAIL_MOUNT = (+2.80, 0.00, 17.80)

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((11.0, -11.0, 12.0)), 4200.0, 7.0),
    ("Studio_Fill_Light", Vector((-10.0, -8.0, 7.0)), 1800.0, 8.0),
    ("Studio_Rim_Light", Vector((-8.0, 11.0, 9.0)), 2400.0, 6.0),
]

SPIRE_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 8500.0, 12.0),
    ("Studio_Fill_Light", Vector((-20.0, -14.0, 14.0)), 3400.0, 14.0),
    ("Studio_Rim_Light", Vector((-14.0, 22.0, 20.0)), 4600.0, 12.0),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _ensure_mithril_pipe_preview_material(name: str = "MI_FF_MithrilPipe_Mk2") -> bpy.types.Material:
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

    def _load(fname: str, cs: str, loc: tuple[float, float]) -> bpy.types.Node:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.location = loc
        ip = PIPE_TEX_DIR / fname
        if ip.exists():
            img = bpy.data.images.load(str(ip), check_existing=True)
            img.colorspace_settings.name = cs
            tn.image = img
        return tn

    bc_n = _load("T_FF_MithrilPipeMk2_BC.png", "sRGB", (-320, 260))
    nt.links.new(bc_n.outputs["Color"], bsdf.inputs["Base Color"])

    mreo_n = _load("T_FF_MithrilPipeMk2_MREO.png", "Non-Color", (-320, -10))
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-40, -10)
    nt.links.new(mreo_n.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    n_n = _load("T_FF_MithrilPipeMk2_N.png", "Non-Color", (-520, -280))
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-260, -280)
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-100, -280)
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -280)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (180, -280)
    nt.links.new(n_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# 1. SM_FF_MithrilPipe_Mk2 (Single-Slot LOD0..LOD2 + Recessed Bore Caps)
# ---------------------------------------------------------------------------

def _build_mithril_pipe_bmesh(lod_level: int = 0) -> bmesh.types.BMesh:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    if lod_level == 0:
        profile = [
            (0.00, 0.75, 0.018),
            (0.02, 0.80, 0.028),
            (0.09, 0.80, 0.090),
            (0.12, 0.75, 0.120),
            (0.42, 0.75, 0.420),
            (0.45, 0.785, 0.450),
            (0.55, 0.785, 0.550),
            (0.58, 0.75, 0.580),
            (0.88, 0.75, 0.880),
            (0.91, 0.80, 0.910),
            (0.98, 0.80, 0.972),
            (1.00, 0.75, 0.982),
        ]
        n_rad = 24
    elif lod_level == 1:
        profile = [
            (0.00, 0.75, 0.018),
            (0.02, 0.80, 0.028),
            (0.09, 0.80, 0.090),
            (0.12, 0.75, 0.120),
            (0.42, 0.75, 0.420),
            (0.50, 0.785, 0.500),
            (0.58, 0.75, 0.580),
            (0.88, 0.75, 0.880),
            (0.91, 0.80, 0.910),
            (0.98, 0.80, 0.972),
            (1.00, 0.75, 0.982),
        ]
        n_rad = 12
    else:
        profile = [
            (0.00, 0.75, 0.018),
            (0.12, 0.75, 0.120),
            (0.42, 0.75, 0.420),
            (0.58, 0.75, 0.580),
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
        is_banding = (
            (x1 <= 0.12 + 1e-4)
            or (x0 >= 0.88 - 1e-4)
            or (x0 >= 0.42 - 1e-4 and x1 <= 0.58 + 1e-4)
        )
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

    # Recessed 8cm inner bore lip + matte-black interior cap disc on ALL 3 LODs
    for x_edge, x_back, u_edge, u_back, u_cap in (
        (0.00, 0.08, 0.018, 0.012, 0.006),
        (1.00, 0.92, 0.982, 0.988, 0.994),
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


def build_mithril_pipe_mk2() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    pipe_mat = _ensure_mithril_pipe_preview_material("MI_FF_MithrilPipe_Mk2")
    banding_mat = _ensure_mithril_pipe_preview_material("MI_FF_MithrilPipe_Mk2_Banding")

    lod_root = bpy.data.objects.new("LOD_SM_FF_MithrilPipe_Mk2", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs: list[bpy.types.Object] = []
    for lod_level in range(3):
        pipe_obj = _p(
            f"SM_FF_MithrilPipe_Mk2_LOD{lod_level}",
            _build_mithril_pipe_bmesh(lod_level),
            pipe_mat,
            export_col,
            bevel=0.0,
            sharp_deg=55.0,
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

    cam_loc = Vector((2.20, -2.10, 1.38))
    target = Vector((0.50, 0.0, 0.0))
    cam_lens = 44.0
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_MithrilPipe_Mk2: lod_tris={lod_tris}")
    assert max(lod_tris) <= 5000

    blend_out = BLEND_DIR / "SM_FF_MithrilPipe_Mk2.blend"
    fbx_out = EXPORT_DIR / "SM_FF_MithrilPipe_Mk2.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(
        blend_out,
        ICON_DIR / "T_Icon_MithrilPipe_Mk2_256.png",
        ICON_DIR / "T_Icon_MithrilPipe_Mk2_512.png",
    )
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_MithrilPipe_Mk2.png", cam_loc, target, cam_lens=cam_lens)


# ---------------------------------------------------------------------------
# 2. SM_FF_ArcanePressurePump_Mk2 (Build_PipelinePumpMk2_C)
# ---------------------------------------------------------------------------

def build_arcane_pressure_pump_mk2() -> None:
    """
    Build_PipelinePumpMk2_C:
      PumpMesh offset in UE = (-29, 0, 0) -> Blender = (ax/100 + 0.29, -ay/100, az/100)
      Inlet  = (-1.71, 0.00, 0.00) [-X]
      Outlet = (+2.29, 0.00, 0.00) [+X]
      Power  = (+1.4545, +1.4113, +0.4928)
      Ind    = (+1.4699, +0.8428, +0.4708)
    """
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    m = mp.ensure_t4_materials()
    mithril, brass, iron, copper, gold, cyan, glass, void = (
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_WroughtIron"],
        m["M_FF_Copper"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Pipe Inlet (-1.71) & Outlet (+2.29) flanged collars + recessed dark bore voids
    parts.append(_p("PMP_MainBarrel", mp.bm_cylinder((0.29, 0.0, 0.0), 0.78, 3.84, 20, "X"), mithril, col, 0.0))
    for side_tag, px in (("In", -1.71), ("Out", +2.29)):
        sgn = -1.0 if px < 0 else 1.0
        flange_mat = brass if side_tag == "Out" else iron
        parts.append(_p(f"PMP_Flange_{side_tag}", mp.bm_tube_ring((px - sgn * 0.08, 0.0, 0.0), 0.96, 0.72, 0.18, 20, "X"), flange_mat, col, 0.0))
        parts.append(_p(f"PMP_NeckClamp_{side_tag}", mp.bm_tube_ring((px - sgn * 0.28, 0.0, 0.0), 0.88, 0.74, 0.14, 20, "X"), flange_mat, col, 0.0))
        mp.add_pipe_port_void_disc(
            parts, f"PMP_Void_{side_tag}", (px - sgn * 0.06, 0.0, 0.0),
            0.73, "+X" if sgn > 0 else "-X", col, thickness=0.04, segments=18, mat_void=void,
        )

    # 2. Central Double-Chamber Booster Drum + Impeller Rib Rings (X in [-0.85, +1.43])
    parts.append(_p("PMP_ChamberDrum", mp.bm_cylinder((0.29, 0.0, 0.0), 1.08, 2.15, 20, "X"), iron, col, 0.0))
    for rx in (-0.75, -0.22, +0.29, +0.80, +1.33):
        parts.append(_p(f"PMP_Rib_{rx:.2f}", mp.bm_tube_ring((rx, 0.0, 0.0), 1.18, 0.96, 0.16, 20, "X"), brass, col, 0.0))
    for sx in (-1.05, +1.63):
        parts.append(_p(f"PMP_Sleeve_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.0), 0.92, 0.42, 16, "X"), copper, col, 0.0))

    # 3. Structural Iron Support Yoke & Top Clear Arcane Pressure Dome (X=+0.29, Z=+1.10..+1.75)
    parts.append(_p("PMP_SaddleL", mp.bm_box((0.29, -1.08, -0.05), (2.25, 0.24, 1.38)), iron, col, 0.012))
    parts.append(_p("PMP_SaddleR", mp.bm_box((0.29, +1.08, -0.05), (2.25, 0.24, 1.38)), iron, col, 0.012))
    parts.append(_p("PMP_BaseSkid", mp.bm_box((0.29, 0.0, -1.04), (2.55, 1.95, 0.22)), iron, col, 0.015))
    parts.append(_p("PMP_SightNeck", mp.bm_cylinder((0.29, 0.0, 1.10), 0.62, 0.24, 16, "Z"), brass, col, 0.0))
    parts.append(_p("PMP_CoreCrystal", mp.bm_cylinder((0.29, 0.0, 1.44), 0.34, 0.48, 8, "Z"), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("PMP_SightCap", mp.bm_cylinder((0.29, 0.0, 1.72), 0.60, 0.14, 16, "Z", radius2=0.42), gold, col, 0.0))
    parts.append(_p("PMP_SightGlass", mp.bm_open_cylinder((0.29, 0.0, 1.44), 0.56, 0.46, 16), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    # Flanking directional pressure gauge & brass handwheel valve
    mp.add_pressure_gauge(parts, "PMP_Gauge", (-0.30, -1.22, 0.25), normal="-Y", radius=0.22, mat_bezel=brass, mat_face=cyan, mat_needle=iron, col=col)
    mp.add_handwheel_valve(parts, "PMP_Valve", (+0.85, -1.22, 0.25), axis="-Y", radius=0.34, mat_wheel=brass, mat_stem=iron, col=col)

    # 4. Exact SCS PowerInput Mount (+1.4545, +1.4113, +0.4928) & Indicator Bracket (+1.4699, +0.8428, +0.4708)
    px_t, py_t, pz_t = +1.4545, +1.4113, +0.4928
    parts.append(_p("PMP_PowerArm", mp.bm_beam((0.92, 1.05, 0.32), (px_t, py_t, pz_t - 0.18), 0.16, 0.16), iron, col, 0.008))
    parts.append(_p("PMP_PowerCore", mp.bm_cylinder((px_t, py_t, pz_t - 0.06), 0.08, 0.26, 10, "Z"), copper, col, 0.0))
    parts.append(_p("PMP_PowerRing", mp.bm_tube_ring((px_t, py_t, pz_t - 0.08), 0.17, 0.07, 0.10, 10, "Z"), gold, col, 0.0))

    ix, iy, iz = +1.4699, +0.8428, +0.4708
    parts.append(_p("PMP_IndBracket", mp.bm_beam((1.05, 0.72, 0.42), (ix, iy, iz - 0.06), 0.14, 0.12), iron, col, 0.006))
    parts.append(_p("PMP_IndBezel", mp.bm_cylinder((ix, iy, iz - 0.02), 0.14, 0.08, 12, "Z"), brass, col, 0.0))

    _check_budget("SM_FF_ArcanePressurePump_Mk2", parts, 5000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ArcanePressurePump_Mk2",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_ArcanePressurePump_Mk2_Body", (0.29, 0.0, 0.05), (3.85, 2.35, 2.35)),
            ("UCX_SM_FF_ArcanePressurePump_Mk2_Dome", (0.29, 0.0, 1.42), (1.30, 1.30, 0.72)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((3.55, -3.95, 2.65)),
        target=Vector((0.29, 0.0, 0.22)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ArcanePressurePump_Mk2.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ArcanePressurePump_Mk2.fbx",
        icon_256=ICON_DIR / "T_Icon_ArcanePressurePump_Mk2_256.png",
        icon_512=ICON_DIR / "T_Icon_ArcanePressurePump_Mk2_512.png",
        cam_lens=46.0,
        texels_per_meter=0.55,
        qa_out=QA_DIR / "QA_SM_FF_ArcanePressurePump_Mk2.png",
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_AetherWindSpire_Tower + SM_FF_AetherWindSpire_Sails
# ---------------------------------------------------------------------------

def _make_aether_spire_tower_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone, basalt, mithril, brass, gold, copper, iron, cyan = (
        m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"],
        m["M_FF_Brass"], m["M_FF_SunGold"], m["M_FF_Copper"],
        m["M_FF_WroughtIron"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Corner Dressed-Stone Foundation Piers over foot_01..04 (+-3.10, +-3.10, 1.00)
    for sname, (fx, fy, _fz) in SPIRE_SOCKETS:
        parts.append(_p(f"AWS_Pier_{sname}", mp.bm_frustum(0.0, 3.20, 0.72, 0.72, 0.56, 0.56, cx=fx, cy=fy), stone, col, 0.02))
        parts.append(_p(f"AWS_PierCap_{sname}", mp.bm_box((fx, fy, 3.25), (1.26, 1.26, 0.22)), basalt, col, 0.015))
        # Diagonal stone/mithril buttress flying strut from pier top into main shaft
        parts.append(_p(f"AWS_Buttress_{sname}", mp.bm_beam((fx * 0.92, fy * 0.92, 3.20), (fx * 0.44, fy * 0.44, 11.40), 0.36, 0.36), mithril, col, 0.012))

    # 2. Stepped Octagonal Dark Basalt Plinth & Dressed-Stone Spire Shaft (Z=0..16.2m)
    parts.append(_p("AWS_OctPlinth", mp.bm_cylinder((0.0, 0.0, 0.90), 3.45, 1.80, 8, "Z", radius2=3.10), basalt, col, 0.02))
    parts.append(_p("AWS_LowerShaft", mp.bm_cylinder((0.0, 0.0, 5.20), 2.80, 6.80, 8, "Z", radius2=2.20), stone, col, 0.02))
    parts.append(_p("AWS_MidCollar", mp.bm_tube_ring((0.0, 0.0, 8.70), 2.46, 1.95, 0.36, 16, "Z"), brass, col, 0.0))
    parts.append(_p("AWS_UpperShaft", mp.bm_cylinder((0.0, 0.0, 12.40), 2.15, 7.20, 8, "Z", radius2=1.68), stone, col, 0.02))

    # 3. Proud Arcane Cyan Rune Lancet Windows around cardinal faces (offset proudly >= 4cm)
    for k, (lx, ly, yaw_z) in enumerate(((2.35, 0.0, 0.0), (-2.35, 0.0, 0.0), (0.0, 2.35, 90.0), (0.0, -2.35, 90.0))):
        sx = 0.06 if abs(lx) > 0.1 else 0.38
        sy = 0.38 if abs(lx) > 0.1 else 0.06
        parts.append(_p(f"AWS_RuneBay_{k}", mp.bm_box((lx * 0.94, ly * 0.94, 6.00), (sx * 1.6, sy * 1.6, 2.10)), iron, col, 0.008))
        parts.append(_p(f"AWS_RuneLit_{k}", mp.bm_box((lx, ly, 6.00), (sx, sy, 1.75)), cyan, col, 0.0, smooth=False))
    for k, (lx, ly) in enumerate(((1.88, 0.0), (-1.88, 0.0), (0.0, 1.88), (0.0, -1.88))):
        sx = 0.06 if abs(lx) > 0.1 else 0.28
        sy = 0.28 if abs(lx) > 0.1 else 0.06
        parts.append(_p(f"AWS_UpRuneLit_{k}", mp.bm_box((lx, ly, 12.20), (sx, sy, 1.45)), cyan, col, 0.0, smooth=False))

    # 4. Cantilevered Observatory Gallery Deck & Mithril Nacelle Head (Z=16.0..23.2m)
    parts.append(_p("AWS_GalleryDeck", mp.bm_cylinder((0.0, 0.0, 16.05), 2.55, 0.34, 16, "Z"), basalt, col, 0.015))
    parts.append(_p("AWS_GalleryTrim", mp.bm_tube_ring((0.0, 0.0, 16.25), 2.62, 2.42, 0.18, 16, "Z"), gold, col, 0.0))
    parts.append(_p("AWS_NacelleDrum", mp.bm_cylinder((0.35, 0.0, 17.80), 1.48, 3.85, 16, "X"), mithril, col, 0.0))
    parts.append(_p("AWS_NacelleFront", mp.bm_cylinder((2.42, 0.0, 17.80), 1.25, 0.45, 16, "X", radius2=0.72), brass, col, 0.0))
    parts.append(_p("AWS_NacelleCore", mp.bm_box((-1.55, 0.0, 17.80), (0.36, 1.40, 1.40)), cyan, col, 0.0, smooth=False))

    # Crown Gothic Roof Cone & Finial Spire (Z=19.0..23.6m)
    parts.append(_p("AWS_RoofBase", mp.bm_cylinder((0.0, 0.0, 19.30), 2.20, 0.40, 16, "Z"), brass, col, 0.0))
    parts.append(_p("AWS_RoofCone", mp.bm_cylinder((0.0, 0.0, 21.10), 2.05, 3.40, 8, "Z", radius2=0.14), copper, col, 0.01))
    parts.append(_p("AWS_FinialMast", mp.bm_cylinder((0.0, 0.0, 23.15), 0.12, 1.15, 8, "Z", radius2=0.03), gold, col, 0.0))
    parts.append(_p("AWS_FinialGem", mp.bm_box((0.0, 0.0, 22.90), (0.36, 0.36, 0.48), rot_deg=(0.0, 0.0, 45.0)), cyan, col, 0.0, smooth=False))

    # 5. Grounded Brass & Iron Power Insulator Mast -> Tip EXACT at Blender (0.00, -3.70, 5.20)
    px, py, pz = 0.00, -3.70, 5.20
    parts.append(_p("AWS_PowerPost", mp.bm_cylinder((px, py, 2.55), 0.22, 4.90, 10, "Z"), iron, col, 0.0))
    parts.append(_p("AWS_PowerFooting", mp.bm_frustum(0.0, 0.85, 0.56, 0.56, 0.40, 0.40, cx=px, cy=py), basalt, col, 0.015))
    parts.append(_p("AWS_PowerCore", mp.bm_cylinder((px, py, pz - 0.16), 0.11, 0.36, 10, "Z"), copper, col, 0.0))
    parts.append(_p("AWS_PowerRing", mp.bm_tube_ring((px, py, pz - 0.18), 0.24, 0.10, 0.14, 10, "Z"), gold, col, 0.0))
    parts.append(_p("AWS_PowerTieTop", mp.bm_beam((px, py, pz - 0.65), (0.0, -2.05, 5.00), 0.20, 0.20), iron, col, 0.008))
    parts.append(_p("AWS_PowerTieBot", mp.bm_beam((px, py, 2.40), (0.0, -2.55, 2.40), 0.20, 0.20), iron, col, 0.008))
    return parts


def _make_aether_spire_sails_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    brass, mithril, oak, canvas, gold, cyan = (
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_WarmOak"],
        m["M_FF_SailCanvas"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Central rotor nose hub & concentric tension ring (origin = sail axle (0,0,0), YZ sweep radius 7.40 m)
    parts.append(_p("AWS_HubCollar", mp.bm_cylinder((0.08, 0.0, 0.0), 0.82, 0.72, 16, "X"), mithril, col, 0.0))
    parts.append(_p("AWS_NoseCone", mp.bm_cylinder((0.72, 0.0, 0.0), 0.72, 0.65, 16, "X", radius2=0.14), gold, col, 0.0))
    parts.append(_p("AWS_BraceRing", mp.bm_tube_ring((0.22, 0.0, 0.0), 4.15, 3.92, 0.18, 24, "X"), brass, col, 0.0))

    # 6 swept mithril-spar & cream-canvas turbine sails
    n_blades = 6
    blade_len = 7.35
    for b in range(n_blades):
        th = (2.0 * math.pi * b) / float(n_blades)
        rot_x = Matrix.Rotation(th, 4, "X")

        def _tx(bm_in: bmesh.types.BMesh) -> bmesh.types.BMesh:
            bmesh.ops.transform(bm_in, matrix=rot_x, verts=bm_in.verts)
            return bm_in

        # Radial mithril spar beam along +Z in local frame
        parts.append(_p(f"AWS_Spar_{b}", _tx(mp.bm_beam((0.20, 0.0, 0.60), (0.20, 0.0, blade_len), 0.22, 0.22)), mithril, col, 0.008))
        # Swept trapezoidal canvas sail panel tilted 14 deg around Z for aerodynamic pitch
        sail_bm = mp.bm_box((0.22, 0.72, 4.30), (0.08, 1.38, 5.20), rot_deg=(0.0, 0.0, 14.0))
        parts.append(_p(f"AWS_Canvas_{b}", _tx(sail_bm), canvas, col, bevel=0.0, smooth=False))
        # Gilded brass batten rib + glowing arcane tip rune crystal
        parts.append(_p(f"AWS_TipCap_{b}", _tx(mp.bm_box((0.20, 0.0, blade_len + 0.08), (0.28, 0.28, 0.22))), gold, col, 0.005))
        parts.append(_p(f"AWS_TipRune_{b}", _tx(mp.bm_box((0.36, 0.0, blade_len - 0.15), (0.12, 0.24, 0.45))), cyan, col, 0.0, smooth=False))

    return parts


def build_aether_wind_spire() -> None:
    # 1. Export SM_FF_AetherWindSpire_Tower
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    m = mp.ensure_t4_materials()
    tower_parts = _make_aether_spire_tower_parts(m, col)
    _check_budget("SM_FF_AetherWindSpire_Tower", tower_parts, 9500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherWindSpire_Tower",
        parts=tower_parts,
        ucx_boxes=[
            ("UCX_SM_FF_AetherWindSpire_Tower_Base", (0.0, 0.0, 1.00), (6.60, 6.60, 2.00)),
            ("UCX_SM_FF_AetherWindSpire_Tower_Shaft", (0.0, 0.0, 10.20), (4.60, 4.60, 17.50)),
        ],
        export_col=col,
        mat_ucx=m["M_FF_WroughtIron"],
        cam_loc=Vector((21.0, -23.0, 18.0)),
        target=Vector((0.0, 0.0, 10.5)),
        lights=SPIRE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AetherWindSpire_Tower.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AetherWindSpire_Tower.fbx",
        cam_lens=42.0,
        texels_per_meter=0.36,
        sockets=SPIRE_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_AetherWindSpire_Tower.png",
    )

    # 2. Export SM_FF_AetherWindSpire_Sails
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    m = mp.ensure_t4_materials()
    sail_parts = _make_aether_spire_sails_parts(m, col)
    _check_budget("SM_FF_AetherWindSpire_Sails", sail_parts, 3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherWindSpire_Sails",
        parts=sail_parts,
        ucx_boxes=[("UCX_SM_FF_AetherWindSpire_Sails_01", (0.20, 0.0, 0.0), (1.20, 14.0, 14.0))],
        export_col=col,
        mat_ucx=m["M_FF_WarmOak"],
        cam_loc=Vector((14.5, -12.0, 5.5)),
        target=Vector((0.2, 0.0, 0.0)),
        lights=SPIRE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AetherWindSpire_Sails.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AetherWindSpire_Sails.fbx",
        cam_lens=46.0,
        texels_per_meter=0.42,
        qa_out=QA_DIR / "QA_SM_FF_AetherWindSpire_Sails.png",
    )

    # 3. Composite Showcase Icon + QA Render (Tower + Mounted Sails at +2.80, 0.0, 17.80)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    m = mp.ensure_t4_materials()
    all_parts = _make_aether_spire_tower_parts(m, col)
    mount = Vector(SPIRE_SAIL_MOUNT)
    for so in _make_aether_spire_sails_parts(m, col):
        so.location = mount
        all_parts.append(so)
    for o in all_parts:
        mp.apply_box_uv(o.data, 0.36, True)
        mp.apply_weighted_normals(o)
    bpy.context.view_layer.update()

    cam_loc = Vector((23.0, -24.5, 19.5))
    target = Vector((0.8, 0.0, 12.2))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in SPIRE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Icon_AetherWindSpire.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(
        comp_blend,
        ICON_DIR / "T_Icon_AetherWindSpire_256.png",
        ICON_DIR / "T_Icon_AetherWindSpire_512.png",
    )
    mp.render_qa_sheet(comp_blend, QA_DIR / "QA_SM_FF_AetherWindSpire_Composite.png", cam_loc, target, cam_lens=40.0)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Tier 6 pipe, pump Mk.2, and Aether Wind Spire meshes.")
    parser.add_argument("--only-pipe", action="store_true", help="Only rebuild SM_FF_MithrilPipe_Mk2.")
    args, _ = parser.parse_known_args(argv)
    build_mithril_pipe_mk2()
    if args.only_pipe:
        return 0
    build_arcane_pressure_pump_mk2()
    build_aether_wind_spire()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
