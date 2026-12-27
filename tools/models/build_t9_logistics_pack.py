#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 9 Ascendant Logistics (AAA Pass):
  1. SM_FF_AstralConduitBelt_Mk6         (Build_ConveyorBeltMk6_C, 4 LODs, 1 material slot MI_FF_AstralConduitBelt_Mk6)
  2. SM_FF_AstralLightLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf} (Build_ConveyorLiftMk6_C)
  3. Composite Lift Icon & QA Sheet      (T_Icon_AstralLightLift_Mk6_{256,512}.png + QA_SM_FF_AstralLightLift_Mk6.png)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t9_logistics_pack.py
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
import build_t4_belt_and_lift as t4_log  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "astral_conduit_mk6"
BLEND_LOG_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "logistics"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

BELT_LIGHTS = [
    ("Studio_Key_Light", Vector((3.6, -2.6, 4.1)), 360.0),
    ("Studio_Fill_Light", Vector((-2.2, -2.5, 2.6)), 170.0),
    ("Studio_Rim_Light", Vector((-1.6, 3.6, 3.1)), 260.0),
]

LIFT_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.5, 11.5)), 2800.0, 6.0),
    ("Studio_Fill_Light", Vector((-9.0, -6.5, 7.5)), 1200.0, 7.5),
    ("Studio_Rim_Light", Vector((-6.0, 9.5, 10.5)), 1550.0, 5.5),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.010,
    smooth: bool = True,
    sharp_deg: float = 40.0,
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
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int = 5000) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


# ---------------------------------------------------------------------------
# 1. SM_FF_AstralConduitBelt_Mk6 (4 LODs, 1 Material Slot)
# ---------------------------------------------------------------------------

def _build_astral_belt_preview_material() -> bpy.types.Material:
    name = "MI_FF_AstralConduitBelt_Mk6"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    bc_path = BELT_TEX_DIR / "T_FF_AstralConduitMk6_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_AstralConduitMk6_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_AstralConduitMk6_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing Mk.6 Astral Conduit texture: {p}")

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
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
    em_mul.location = (-60, 140)
    em_mul.inputs[1].default_value = 3.2
    nt.links.new(sep_m.outputs["Blue"], em_mul.inputs[0])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Emission Color"])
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


def _build_astral_belt_object(
    name: str,
    belt_mat: bpy.types.Material,
    export_col: bpy.types.Collection,
    lod_level: int,
) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    seg_by_lod = {0: 16, 1: 12, 2: 6, 3: 3}
    n_seg = seg_by_lod[lod_level]
    x_slices = [2.0 * i / float(n_seg) for i in range(n_seg + 1)]

    # 1. Sculpted Obsidian-Basalt, Mithril & Chased Sun-Gold Outer Levitation Rails
    #    Keep U in [0.0, 0.375] (stationary rail region in T_FF_AstralConduitMk6):
    #      * Basalt/Mithril flange: u ~ 0.04..0.24 (Aurora seam sits at u=0.211)
    #      * Sun-Gold chamfered upper rail crown + Starlight emitter lip: u ~ 0.28..0.36 (Starlight seam at u=0.324)
    for side in (-1.0, 1.0):
        if lod_level == 0:
            pts = [
                (side * 0.720, -0.155, 0.04),
                (side * 0.720, +0.065, 0.205),
                (side * 0.748, +0.138, 0.320),
                (side * 0.858, +0.145, 0.340),
                (side * 0.895, +0.095, 0.255),
                (side * 0.895, -0.135, 0.120),
                (side * 0.850, -0.185, 0.060),
                (side * 0.752, -0.185, 0.030),
            ]
        else:
            pts = [
                (side * 0.720, -0.180, 0.04),
                (side * 0.720, +0.142, 0.21),
                (side * 0.895, +0.142, 0.32),
                (side * 0.895, -0.180, 0.12),
            ]
        if side < 0:
            pts = list(reversed(pts))
        t4_log._add_extruded_strip(bm, uv_layer, pts, x_slices, v_scale=0.5, v_sign=1.0)

    # 2. Scrolling Astral Light Conduit Channel Ribbon (U in [0.504, 0.996], dV = -0.5/m)
    #    Gently dished luminous starlight track slightly recessed inside gold rail crowns.
    if lod_level == 0:
        deck_pts = [
            (-0.695, -0.112, 0.504),
            (-0.695, -0.022, 0.512),
            (-0.640, -0.002, 0.525),
            (+0.640, -0.002, 0.975),
            (+0.695, -0.022, 0.988),
            (+0.695, -0.112, 0.996),
        ]
    else:
        deck_pts = [
            (-0.695, -0.112, 0.504),
            (-0.695, -0.002, 0.504),
            (+0.695, -0.002, 0.996),
            (+0.695, -0.112, 0.996),
        ]
    t4_log._add_extruded_strip(bm, uv_layer, deck_pts, x_slices, v_scale=0.5, v_sign=-1.0)

    # 3. Stationary Celestial Keel Ribs & Sleek Flank Focus Cradles (LOD0-1, non-coplanar, U in [0.382, 0.494])
    if lod_level <= 1:
        bevel = 0.004 if lod_level == 0 else 0.0
        for bx in (0.33, 1.00, 1.67):
            t4_log._add_hw_box(bm, uv_layer, (bx, 0.0, -0.162), (0.09, 1.48, 0.044), 0.382, 0.494, bevel=bevel)
            for side in (-1.0, 1.0):
                t4_log._add_hw_box(bm, uv_layer, (bx, side * 0.896, -0.02), (0.14, 0.024, 0.25), 0.382, 0.494, bevel=bevel)
                if lod_level == 0:
                    # Sleek flush lower-flank rib wrap (kept below Z=0.145 top rail crown so top light track looks pure!)
                    t4_log._add_hw_box(bm, uv_layer, (bx, side * 0.905, 0.065), (0.12, 0.018, 0.115), 0.405, 0.480, bevel=0.003)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) <= math.radians(40.0):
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


def build_astral_conduit_belt() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    belt_mat = _build_astral_belt_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_AstralConduitBelt_Mk6", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_level in range(4):
        lo = _build_astral_belt_object(
            f"SM_FF_AstralConduitBelt_Mk6_LOD{lod_level}", belt_mat, export_col, lod_level
        )
        lo.parent = lod_root
        if lod_level > 0:
            lo.hide_render = True
        lod_objs.append(lo)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_AstralConduitBelt_Mk6: lod_tris={lod_tris}")
    if lod_tris[0] > 1600:
        raise RuntimeError(f"SM_FF_AstralConduitBelt_Mk6 LOD0 tris {lod_tris[0]} > 1600")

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

    blend_out = BLEND_LOG_DIR / "SM_FF_AstralConduitBelt_Mk6.blend"
    fbx_out = EXPORT_DIR / "SM_FF_AstralConduitBelt_Mk6.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(
        blend_out,
        ICON_DIR / "T_Icon_AstralConduitBelt_Mk6_256.png",
        ICON_DIR / "T_Icon_AstralConduitBelt_Mk6_512.png",
    )
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_AstralConduitBelt_Mk6.png", cam_loc, target, cam_lens=48.0)


# ---------------------------------------------------------------------------
# 2. Mk.6 Astral Light Lift Kit (Build_ConveyorLiftMk6_C)
# ---------------------------------------------------------------------------

def _al_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, stone, mithril, gold, brass = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_DressedStone"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Brass"],
    )
    star, aurora, void_g, void_m = (
        mats["MI_FF_CelestialStarlightGlow"],
        mats["MI_FF_AuroraTealGlow"],
        mats["MI_FF_VoidAbyssGlow"],
        mats["M_FF_PortVoid"],
    )
    parts = [
        _p("ALBot_Plinth", mp.bm_box((0.0, 0.0, -0.36), (2.06, 2.06, 0.52)), basalt, col, 0.02),
        _p("ALBot_DeckPlate", mp.bm_box((0.0, 0.0, -0.03), (2.18, 2.18, 0.12)), stone, col, 0.015),
        _p("ALBot_GoldTrim", mp.bm_box((0.0, 0.0, 0.055), (2.22, 2.22, 0.045)), gold, col, 0.010),
        _p("ALBot_BackArmor", mp.bm_box((-0.89, 0.0, 1.15), (0.20, 1.82, 2.16)), mithril, col, 0.016),
        _p("ALBot_BackStarSpine", mp.bm_box((-1.06, 0.0, 1.18), (0.06, 0.34, 1.82)), star, col, 0.008),
        _p("ALBot_FloorBeam", mp.bm_box((0.18, 0.0, -0.105), (0.44, 1.52, 0.12)), aurora, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"ALBot_Post_{sy:+.0f}", mp.bm_box((-0.73, sy * 0.96, 1.15), (0.52, 0.14, 2.16)), basalt, col, 0.014))
        parts.append(_p(f"ALBot_Wing_{sy:+.0f}", mp.bm_box((0.28, sy * 0.99, 0.62), (1.38, 0.12, 1.02)), mithril, col, 0.014))
        parts.append(_p(f"ALBot_Flange_{sy:+.0f}", mp.bm_box((0.97, sy * 0.97, 0.62), (0.18, 0.22, 1.06)), gold, col, 0.010))
        parts.append(_p(f"ALBot_SideRune_{sy:+.0f}", mp.bm_box((0.26, sy * 1.07, 0.62), (0.80, 0.05, 0.18)), void_g, col, 0.006))
        parts.append(_p(f"ALBot_SideGem_{sy:+.0f}", mp.bm_octa_crystal((0.97, sy * 1.10, 0.96), 0.10, 0.22), star, col, 0.0, smooth=False))
        parts.append(_p(f"ALBot_CollarKnob_{sy:+.0f}", mp.bm_cylinder((0.26, sy * 1.07, 0.24), 0.16, 0.08, 10, "Y"), brass, col, 0.008))
    mp.add_lift_bottom_eye_slot_collar(
        parts,
        "ALBot",
        col,
        mat_lintel=gold,
        mat_wall=basalt,
        mat_inner=mithril,
        mat_rim=gold,
        mat_void=void_m,
        x_back_outer=-0.47,
        z_mouth_top=1.13,
        outer_y=1.05,
    )
    # Sleek front-rim crest & beacon strictly over the front rim (X >= +0.78, clear of eye slot)
    parts.append(_p("ALBot_HoodCrest", mp.bm_frustum(1.67, 1.83, 0.13, 0.96, 0.07, 0.72, cx=0.91, cy=0.0), mithril, col, 0.010))
    parts.append(_p("ALBot_CrownBeacon", mp.bm_octa_crystal((0.91, 0.0, 1.95), 0.09, 0.22), aurora, col, 0.0, smooth=False))
    mp.add_port_void_plane(parts, "ALBot_PortVoid", (-0.74, 0.0, 0.58), 1.64, 1.10, "+X", col, thickness=0.04, mat_void=void_m)
    _check_budget("SM_FF_AstralLightLift_Bottom", parts)
    return parts


def _al_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, brass = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Brass"],
    )
    star, aurora, void_g, void_m = (
        mats["MI_FF_CelestialStarlightGlow"],
        mats["MI_FF_AuroraTealGlow"],
        mats["MI_FF_VoidAbyssGlow"],
        mats["M_FF_PortVoid"],
    )
    parts = [
        _p("ALTop_BackArmor", mp.bm_box((-0.89, 0.0, 0.02), (0.20, 1.82, 2.26)), mithril, col, 0.016),
        _p("ALTop_BackStarSpine", mp.bm_box((-1.06, 0.0, 0.06), (0.06, 0.34, 1.86)), star, col, 0.008),
        _p("ALTop_Cornice", mp.bm_box((0.0, 0.0, 1.24), (2.18, 2.18, 0.16)), gold, col, 0.012),
        _p("ALTop_HeadCap", mp.bm_frustum(1.34, 1.74, 1.05, 1.05, 0.80, 0.80, 0.0, 0.0), basalt, col, 0.018),
        _p("ALTop_RoofPlate", mp.bm_box((0.0, 0.0, 1.80), (1.54, 1.54, 0.08)), mithril, col, 0.010),
        _p("ALTop_HaloRing", mp.bm_tube_ring((0.0, 0.0, 1.98), 0.72, 0.56, 0.08, 20, "Z"), aurora, col, 0.008),
        _p("ALTop_FinialGem", mp.bm_octa_crystal((0.0, 0.0, 2.12), 0.22, 0.52), star, col, 0.0, smooth=False),
        _p("ALTop_SillTrim", mp.bm_box((1.07, 0.0, -0.05), (0.08, 2.02, 0.10)), gold, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"ALTop_Post_{sy:+.0f}", mp.bm_box((-0.73, sy * 0.96, 0.02), (0.52, 0.14, 2.26)), basalt, col, 0.014))
        parts.append(_p(f"ALTop_Cheek_{sy:+.0f}", mp.bm_box((0.28, sy * 0.99, 0.60), (1.38, 0.12, 1.08)), mithril, col, 0.014))
        parts.append(_p(f"ALTop_Flange_{sy:+.0f}", mp.bm_box((0.97, sy * 0.97, 0.60), (0.18, 0.22, 1.12)), gold, col, 0.010))
        parts.append(_p(f"ALTop_Rune_{sy:+.0f}", mp.bm_box((0.26, sy * 1.07, 0.60), (0.80, 0.05, 0.18)), void_g, col, 0.006))
        parts.append(_p(f"ALTop_Gem_{sy:+.0f}", mp.bm_octa_crystal((0.97, sy * 1.10, 0.96), 0.10, 0.22), star, col, 0.0, smooth=False))
        parts.append(_p(f"ALTop_FocusRing_{sy:+.0f}", mp.bm_cylinder((0.26, sy * 1.07, 0.26), 0.16, 0.08, 10, "Y"), brass, col, 0.008))
    mp.add_lift_top_eye_slot_collar(
        parts,
        "ALTop",
        col,
        mat_sill=mithril,
        mat_wall=basalt,
        mat_inner=mithril,
        mat_rim=gold,
        mat_floor=basalt,
        mat_void=void_m,
        x_back_outer=-0.47,
        z_mouth_bot=0.04,
        z_cheek_bot=0.06,
        outer_y=1.05,
    )
    mp.add_port_void_plane(parts, "ALTop_PortVoid", (-0.74, 0.0, 0.58), 1.64, 1.10, "+X", col, thickness=0.04, mat_void=void_m)
    _check_budget("SM_FF_AstralLightLift_Top", parts)
    return parts


def _al_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold = mats["M_FF_DarkBasalt"], mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"]
    star, aurora, void_g = mats["MI_FF_CelestialStarlightGlow"], mats["MI_FF_AuroraTealGlow"], mats["MI_FF_VoidAbyssGlow"]
    parts = [
        _p("ALMid_BackPlate", mp.bm_box((-0.86, 0.0, height * 0.5), (0.20, 1.66, height)), basalt, col, 0.014),
        _p("ALMid_SeamFlange", mp.bm_box((-0.70, 0.0, 0.10), (0.56, 1.78, 0.10)), gold, col, 0.010),
        _p("ALMid_VoidAura", mp.bm_box((-0.72, 0.0, height * 0.5 + 0.08), (0.04, 0.58, height * 0.78)), void_g, col, 0.005),
        _p("ALMid_StarStream", mp.bm_box((-0.65, 0.0, height * 0.5 + 0.08), (0.05, 0.30, height * 0.78)), star, col, 0.006),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"ALMid_RailPost_{sy:+.0f}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.28, 0.20, height)), mithril, col, 0.014))
        parts.append(_p(f"ALMid_AuroraRail_{sy:+.0f}", mp.bm_box((-0.42, sy * 0.76, height * 0.5), (0.05, 0.08, height * 0.86)), aurora, col, 0.005))
    n_bays = 2 if height > 1.5 else 1
    for b in range(n_bays):
        zb = b * (height / float(n_bays))
        zt = (b + 1) * (height / float(n_bays))
        parts.append(_p(f"ALMid_BraceA_{b}", mp.bm_beam((-0.58, -0.66, zb + 0.08), (-0.58, 0.66, zt - 0.08), 0.05, 0.07), gold, col, 0.006))
        parts.append(_p(f"ALMid_BraceB_{b}", mp.bm_beam((-0.51, 0.66, zb + 0.08), (-0.51, -0.66, zt - 0.08), 0.05, 0.07), gold, col, 0.006))
    tag = "Mid" if height > 1.5 else "HalfMid"
    _check_budget(f"SM_FF_AstralLightLift_{tag}", parts)
    return parts


def _al_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, aurora = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["MI_FF_AuroraTealGlow"],
    )
    parts = [
        _p("ALBel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), basalt, col, 0.014),
        _p("ALBel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), mithril, col, 0.014),
        _p("ALBel_AuroraTop", mp.bm_box((0.50, 0.0, 1.52), (0.24, 1.88, 0.04)), aurora, col, 0.006),
    ]
    mp.add_lift_hollow_bellow_collar(parts, "ALBel_Gold", col, gold, bevel_width=0.012)
    for sy in (-1.0, 1.0):
        parts.append(_p(f"ALBel_Side_{sy:+.0f}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), mithril, col, 0.014))
        parts.append(_p(f"ALBel_AuroraSide_{sy:+.0f}", mp.bm_box((0.50, sy * 1.01, 0.55), (0.24, 0.04, 1.38)), aurora, col, 0.006))
    _check_budget("SM_FF_AstralLightLift_Bellow", parts)
    return parts


def _al_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, gold = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"]
    star, aurora = mats["MI_FF_CelestialStarlightGlow"], mats["MI_FF_AuroraTealGlow"]
    parts = [
        _p("ALShelf_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.04, 1.22, 0.12)), gold, col, 0.012),
        _p("ALShelf_CorePlate", mp.bm_box((0.03, 0.0, -0.15), (0.86, 1.06, 0.08)), star, col, 0.008),
        _p("ALShelf_SpineMount", mp.bm_box((-0.53, 0.0, 0.24), (0.12, 0.82, 0.68)), mithril, col, 0.010),
        _p("ALShelf_AuroraLip", mp.bm_box((0.58, 0.0, -0.01), (0.08, 1.26, 0.16)), aurora, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"ALShelf_Fin_{sy:+.0f}", mp.bm_beam((-0.47, sy * 0.55, 0.52), (0.48, sy * 0.55, 0.04), 0.08, 0.06), mithril, col, 0.006))
        parts.append(_p(f"ALShelf_Skid_{sy:+.0f}", mp.bm_box((0.04, sy * 0.44, -0.22), (0.94, 0.10, 0.12)), gold, col, 0.008))
    _check_budget("SM_FF_AstralLightLift_Shelf", parts)
    return parts


def _export_lift_part(
    mesh_name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()
    parts = builder(mats, col)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_DarkBasalt"],
        cam_loc=Vector((4.0, -4.0, 2.5)),
        target=Vector((0.0, 0.0, 0.6)),
        lights=LIFT_LIGHTS,
        blend_out=BLEND_LOG_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        texels_per_meter=0.50,
    )


def _render_composite_lift_qa() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, 0.50, True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_al_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_al_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_al_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_al_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (3.05, 4.45):
        _place(_al_shelf(mats, col), (0.05, 0.0, sz))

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
    comp = SCRATCH_BLEND_DIR / "Icon_AstralLightLift_Mk6.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(
        comp,
        ICON_DIR / "T_Icon_AstralLightLift_Mk6_256.png",
        ICON_DIR / "T_Icon_AstralLightLift_Mk6_512.png",
    )
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_AstralLightLift_Mk6.png", cam_loc, target, cam_lens=42.0)


def main() -> int:
    if "--only-lift" not in sys.argv:
        build_astral_conduit_belt()
    lift_specs = [
        ("SM_FF_AstralLightLift_Bottom", _al_bottom, [("UCX_SM_FF_AstralLightLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_AstralLightLift_Top", _al_top, [("UCX_SM_FF_AstralLightLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_AstralLightLift_Mid", lambda m, c: _al_mid(2.00, m, c), [("UCX_SM_FF_AstralLightLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_AstralLightLift_HalfMid", lambda m, c: _al_mid(1.00, m, c), [("UCX_SM_FF_AstralLightLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_AstralLightLift_Bellow", _al_bellow, [("UCX_SM_FF_AstralLightLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_AstralLightLift_Shelf", _al_shelf, []),
    ]
    for name, fn, ucx in lift_specs:
        _export_lift_part(name, fn, ucx)
    _render_composite_lift_qa()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
