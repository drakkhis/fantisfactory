#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 5 Logistics, Vehicles & Aether-Wing Harness (AAA Pass):
  1. SM_FF_RunedBelt_Mk4          (Build_ConveyorBeltMk4_C, 4 LODs — preserved crisp AAA)
  2. SM_FF_RunedLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf} (Build_ConveyorLiftMk4_C — corner clasps + seams preserved)
  3. SM_FF_HeavySteamWain_{Body,Wheel,Proxy} (BP_Truck_C / BP_Truck_Proxy_C, BodyJoint=(0,0,0))
  4. SM_FF_TankerCoach_{Body,Proxy}          (BP_FluidTruck_C / BP_FluidTruck_Proxy_C, SOCKET_HoseAttachLocation)
  5. SM_FF_FluidCoachDepot                   (Build_FluidTruckStation_C / SM_TruckStation_Fluid_01)
  6. SM_FF_AetherWingHarness + _Item         (Equip_JetPack_C / BP_EquipmentDescriptorJetPack_C, Root=(0,0,0))

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t5_logistics_vehicles.py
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
import build_t4_belt_and_lift as t4_belt  # noqa: E402
import build_t5_machines_pack as t5_mach  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

BELT_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "runed_belt_mk4"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier05" / "logistics"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "meshes"
EQUIP_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "equipment"
ITEM_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

BELT_LIGHTS = [
    ("Studio_Key_Light", Vector((3.5, -2.5, 4.0)), 360.0),
    ("Studio_Fill_Light", Vector((-2.0, -2.5, 2.5)), 170.0),
    ("Studio_Rim_Light", Vector((-1.5, 3.5, 3.0)), 250.0),
]

LIFT_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.5, 11.5)), 2800.0, 6.0),
    ("Studio_Fill_Light", Vector((-9.0, -6.5, 7.5)), 1200.0, 7.5),
    ("Studio_Rim_Light", Vector((-6.0, 9.5, 10.5)), 1500.0, 5.5),
]

VEH_LIGHTS = [
    ("Studio_Key_Light", Vector((12.0, -13.0, 14.0)), 3600.0, 7.0),
    ("Studio_Fill_Light", Vector((-12.0, -9.0, 8.5)), 1500.0, 9.0),
    ("Studio_Rim_Light", Vector((-8.0, 12.0, 13.0)), 2100.0, 7.0),
]

TRUCK_WHEEL_BONES = [
    ("FL", (+2.409, +2.136, +1.089)),
    ("FR", (+2.409, -2.136, +1.089)),
    ("ML", (-0.625, +2.155, +1.089)),
    ("MR", (-0.625, -2.155, +1.089)),
    ("BL", (-3.651, +2.155, +1.089)),
    ("BR", (-3.651, -2.155, +1.089)),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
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


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


# ---------------------------------------------------------------------------
# 1. Mk.4 Runed Mithril-Inlaid Belt (Build_ConveyorBeltMk4_C) — unchanged AAA
# ---------------------------------------------------------------------------

def _build_runed_belt_preview_material() -> bpy.types.Material:
    name = "MI_FF_RunedBelt_Mk4"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    bc_path = BELT_TEX_DIR / "T_FF_RunedBeltMk4_BC.png"
    n_path = BELT_TEX_DIR / "T_FF_RunedBeltMk4_N.png"
    mreo_path = BELT_TEX_DIR / "T_FF_RunedBeltMk4_MREO.png"
    for p in (bc_path, n_path, mreo_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing Mk.4 Runed Belt texture: {p}")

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
    em_mul.inputs[1].default_value = 2.4
    nt.links.new(sep_m.outputs["Blue"], em_mul.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (0.18, 0.85, 1.0, 1.0)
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


def build_runed_belt_mk4() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    belt_mat = _build_runed_belt_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_RunedBelt_Mk4", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_level in range(4):
        lo = t4_belt._build_clockwork_belt_object(f"SM_FF_RunedBelt_Mk4_LOD{lod_level}", belt_mat, export_col, lod_level)
        lo.parent = lod_root
        if lod_level > 0:
            lo.hide_render = True
        lod_objs.append(lo)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_RunedBelt_Mk4: lod_tris={lod_tris}")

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

    blend_out = BLEND_DIR / "SM_FF_RunedBelt_Mk4.blend"
    fbx_out = EXPORT_DIR / "SM_FF_RunedBelt_Mk4.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_RunedBelt_Mk4_256.png", ICON_DIR / "T_Icon_RunedBelt_Mk4_512.png")
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_RunedBelt_Mk4.png", cam_loc, target, cam_lens=48.0)


# ---------------------------------------------------------------------------
# 2. Mk.4 Runed Mithril-Inlaid Lift (chamfered corner clasps + seams preserved)
# ---------------------------------------------------------------------------

def _rl_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, brass, iron, cyan = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Brass"],
        mats["M_FF_WroughtIron"],
        mats["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("RLB_Plinth", mp.bm_box((0.0, 0.0, -0.35), (2.10, 2.10, 0.54)), basalt, col, 0.02),
        _p("RLB_Sill", mp.bm_box((0.0, 0.0, -0.01), (2.16, 2.16, 0.14)), mithril, col, 0.015),
        _p("RLB_Back", mp.bm_box((-0.91, 0.0, 1.15), (0.26, 1.84, 2.18)), mithril, col, 0.018),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"RLB_Post_{sy}", mp.bm_box((-0.75, sy * 0.97, 1.15), (0.62, 0.18, 2.18)), iron, col, 0.014))
        parts.append(_p(f"RLB_PostClasp_{sy}", mp.bm_box((-0.75, sy * 0.99, 1.15), (0.66, 0.18, 0.16)), brass, col, 0.008))
        parts.append(_p(f"RLB_Cheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.60), (1.46, 0.14, 1.08)), basalt, col, 0.014))
        parts.append(_p(f"RLB_Flange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.60), (0.20, 0.21, 1.08)), gold, col, 0.01))
        parts.append(_p(f"RLB_RuneStrip_{sy}", mp.bm_box((0.30, sy * 1.04, 0.60), (1.05, 0.03, 0.10)), cyan, col, 0.0))
        parts.append(_p(f"RLB_Gear_{sy}", mp.bm_spur_gear((-0.05, sy * 0.96, 0.18), 0.30, 0.24, 0.12, 0.10, 10, "Y"), gold, col))
    parts.append(_p("RLB_Lintel", mp.bm_box((0.69, 0.0, 1.22), (0.78, 2.18, 0.16)), gold, col, 0.012))
    parts.append(_p("RLB_Crest", mp.bm_box((0.92, 0.0, 1.34), (0.24, 1.98, 0.10)), cyan, col, 0.005))
    parts.append(_p("RLB_Cap", mp.bm_box((0.27, 0.0, 1.41), (1.42, 2.04, 0.22)), mithril, col, 0.018))
    parts.append(_p("RLB_Drum", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.24, 1.64, 14, "Y"), brass, col, 0.0))
    parts.append(_p("RLB_Axle", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.09, 2.18, 10, "Y"), iron, col, 0.0))
    mp.add_port_void_plane(parts, "RLB_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _rl_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, mithril, gold, brass, iron, cyan = (
        mats["M_FF_DarkBasalt"],
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Brass"],
        mats["M_FF_WroughtIron"],
        mats["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("RLT_Back", mp.bm_box((-0.91, 0.0, 0.01), (0.26, 1.84, 2.30)), mithril, col, 0.018),
        _p("RLT_Cap", mp.bm_frustum(1.32, 1.68, 1.07, 1.07, 0.86, 0.86), mithril, col, 0.02),
        _p("RLT_Roof", mp.bm_box((0.0, 0.0, 1.71), (1.64, 1.64, 0.06)), gold, col, 0.01),
        _p("RLT_Finial", mp.bm_cylinder((0.0, 0.0, 1.78), 0.26, 0.14, 8, "Z", radius2=0.10), cyan, col),
        _p("RLT_Cornice", mp.bm_box((0.0, 0.0, 1.24), (2.18, 2.18, 0.16)), gold, col, 0.012),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"RLT_Post_{sy}", mp.bm_box((-0.75, sy * 0.97, 0.01), (0.62, 0.18, 2.30)), iron, col, 0.014))
        parts.append(_p(f"RLT_PostClasp_{sy}", mp.bm_box((-0.75, sy * 0.99, 0.62), (0.66, 0.18, 0.16)), brass, col, 0.008))
        parts.append(_p(f"RLT_Cheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.59), (1.46, 0.14, 1.14)), basalt, col, 0.014))
        parts.append(_p(f"RLT_Flange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.59), (0.20, 0.21, 1.14)), gold, col, 0.01))
        parts.append(_p(f"RLT_Rune_{sy}", mp.bm_box((0.30, sy * 1.04, 0.59), (1.05, 0.03, 0.10)), cyan, col, 0.0))
        parts.append(_p(f"RLT_Gear_{sy}", mp.bm_spur_gear((-0.20, sy * 0.96, 1.09), 0.24, 0.19, 0.09, 0.10, 10, "Y"), gold, col))
    parts.append(_p("RLT_Sill", mp.bm_box((0.32, 0.0, -0.07), (1.52, 2.18, 0.18)), iron, col, 0.01))
    parts.append(_p("RLT_Drum", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.16, 1.66, 14, "Y"), brass, col, 0.0))
    parts.append(_p("RLT_Axle", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.08, 2.18, 10, "Y"), iron, col, 0.0))
    mp.add_port_void_plane(parts, "RLT_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats["M_FF_PortVoid"])
    return parts


def _rl_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, basalt, gold, cyan = (
        mats["M_FF_MithrilSteel"],
        mats["M_FF_DarkBasalt"],
        mats["M_FF_SunGold"],
        mats["MI_FF_ArcaneCyanGlow"],
    )
    parts = [
        _p("RLM_Back", mp.bm_box((-0.85, 0.0, height * 0.5), (0.20, 1.64, height)), basalt, col, 0.014),
        _p("RLM_Flange", mp.bm_box((-0.70, 0.0, 0.09), (0.56, 1.76, 0.10)), gold, col, 0.01),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"RLM_Post_{sy}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.28, 0.20, height)), mithril, col, 0.014))
        parts.append(_p(f"RLM_RuneStrip_{sy}", mp.bm_box((-0.44, sy * 0.76, height * 0.5), (0.04, 0.06, height * 0.88)), cyan, col, 0.0))
    n_bays = 2 if height > 1.5 else 1
    for b in range(n_bays):
        zb = b * (height / float(n_bays))
        zt = (b + 1) * (height / float(n_bays))
        parts.append(_p(f"RLM_DiagA_{b}", mp.bm_beam((-0.66, -0.68, zb + 0.08), (-0.66, 0.68, zt - 0.08), 0.09, 0.09), gold, col, 0.006))
        parts.append(_p(f"RLM_DiagB_{b}", mp.bm_beam((-0.66, 0.68, zb + 0.08), (-0.66, -0.68, zt - 0.08), 0.09, 0.09), gold, col, 0.006))
        parts.append(_p(f"RLM_Bumper_{b}", mp.bm_box((-0.73, 0.0, (zb + zt) * 0.5), (0.08, 1.38, 0.14)), mithril, col, 0.008))
    return parts


def _rl_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, gold, cyan = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("RLBel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), mithril, col, 0.014),
        _p("RLBel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), gold, col, 0.014),
        _p("RLBel_Collar", mp.bm_box((0.50, 0.0, 0.55), (0.18, 2.00, 1.92)), cyan, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"RLBel_Side_{sy}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), mithril, col, 0.014))
    return parts


def _rl_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    mithril, gold, cyan = mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("RLSh_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.06, 1.20, 0.14)), mithril, col, 0.014),
        _p("RLSh_Back", mp.bm_box((-0.565, 0.0, 0.27), (0.13, 1.16, 0.82)), mats["M_FF_DarkBasalt"], col, 0.01),
        _p("RLSh_Hook", mp.bm_box((-0.645, 0.0, 0.62), (0.03, 0.34, 0.20)), gold, col, 0.008),
        _p("RLSh_FrontLip", mp.bm_box((0.60, 0.0, -0.01), (0.08, 1.24, 0.18)), gold, col, 0.008),
        _p("RLSh_RuneEdge", mp.bm_box((0.64, 0.0, -0.01), (0.02, 0.90, 0.06)), cyan, col, 0.0),
    ]
    for sy in (-1.0, 1.0):
        parts.append(_p(f"RLSh_Gusset_{sy}", mp.bm_beam((-0.49, sy * 0.53, 0.62), (0.50, sy * 0.53, 0.03), 0.09, 0.07), gold, col, 0.006))
        parts.append(_p(f"RLSh_Skid_{sy}", mp.bm_box((0.03, sy * 0.42, -0.25), (1.02, 0.14, 0.26)), mithril, col, 0.012))
    return parts


def build_runed_lift_mk4() -> None:
    lift_specs = [
        ("SM_FF_RunedLift_Bottom", _rl_bottom, [("UCX_SM_FF_RunedLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_RunedLift_Top", _rl_top, [("UCX_SM_FF_RunedLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_RunedLift_Mid", lambda m, c: _rl_mid(2.00, m, c), [("UCX_SM_FF_RunedLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_RunedLift_HalfMid", lambda m, c: _rl_mid(1.00, m, c), [("UCX_SM_FF_RunedLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_RunedLift_Bellow", _rl_bellow, [("UCX_SM_FF_RunedLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_RunedLift_Shelf", _rl_shelf, []),
    ]
    for mesh_name, builder, ucx_boxes in lift_specs:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = sc.ensure_shop_materials()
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

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, 0.50, True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_rl_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_rl_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_rl_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_rl_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (1.50, 3.10, 4.70):
        _place(_rl_shelf(mats, col), (0.05, 0.0, sz))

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
    comp = SCRATCH_BLEND_DIR / "Icon_RunedLift_Mk4.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_RunedLift_Mk4_256.png", ICON_DIR / "T_Icon_RunedLift_Mk4_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_RunedLift_Mk4.png", cam_loc, target, cam_lens=42.0)


# ---------------------------------------------------------------------------
# 3 & 4. Heavy Steam-Wain (BP_Truck_C) & Tanker Coach (BP_FluidTruck_C) — AAA Coachbuilder Locomotive
# ---------------------------------------------------------------------------

def _add_wheel_fender_arch(
    parts: list[bpy.types.Object],
    prefix: str,
    wx: float,
    wy: float,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Segmented arched mudguard fender framing a wheel at (wx, wy, 1.089) with generous clearance."""
    sgn = 1.0 if wy > 0 else -1.0
    bm = bmesh.new()
    # 5 arched iron fender segments arching R=1.28m above axle (Z=1.089m)
    angs = [148.0, 118.0, 90.0, 62.0, 32.0]
    r_arch = 1.28
    for i in range(len(angs) - 1):
        a0, a1 = math.radians(angs[i]), math.radians(angs[i + 1])
        p0 = (wx + r_arch * math.cos(a0), wy, 1.089 + r_arch * math.sin(a0))
        p1 = (wx + r_arch * math.cos(a1), wy, 1.089 + r_arch * math.sin(a1))
        mp._append_bm(bm, mp.bm_beam(p0, p1, 0.14, 0.90))
    # Two inward bracket struts fastening fender cleanly to the deck frame at |Y|=1.35
    mp._append_bm(bm, mp.bm_beam((wx, wy, 2.28), (wx, sgn * 1.32, 1.75), 0.14, 0.14))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(_p(f"{prefix}_Arch", bm, iron, col, bevel=0.0, smooth=False))
    parts.append(_p(f"{prefix}_OuterLip", mp.bm_box((wx, wy + sgn * 0.44, 2.36), (1.10, 0.06, 0.08)), brass, col, bevel=0.0, smooth=False))


def _assemble_wain_chassis_and_cab(col: bpy.types.Collection, m: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    iron, basalt, mahog, oak, copper, brass, gold, ember, glass, patina, void = (
        m["M_FF_WroughtIron"],
        m["M_FF_DarkBasalt"],
        m["M_FF_Mahogany"],
        m["M_FF_WarmOak"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["M_FF_EmberGlow"],
        m["MI_FF_PneumaticTube_Glass"],
        m["M_FF_PatinaCopper"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Forged Chassis I-Beams, Axles, Arched Mudguard Fenders & Front Cowcatcher Grille
    for sy in (-1.08, 1.08):
        parts.append(_p(f"Wain_Rail_{sy:.2f}", mp.bm_box((-0.65, sy, 1.42), (8.20, 0.36, 0.44)), iron, col, 0.015))
    parts.append(_p("Wain_DeckFrame", mp.bm_box((-0.65, 0.0, 1.72), (8.10, 2.75, 0.24)), basalt, col, 0.015))
    for ax_tag, ax_x in (("F", 2.409), ("M", -0.625), ("B", -3.651)):
        parts.append(_p(f"Wain_Axle_{ax_tag}", mp.bm_cylinder((ax_x, 0.0, 1.089), 0.16, 3.85, 10, "Y"), iron, col, 0.0))
        parts.append(_p(f"Wain_Spring_{ax_tag}", mp.bm_box((ax_x, 0.0, 1.24), (0.92, 2.35, 0.14)), brass, col, 0.0))

    # 6 Arched Wheel Mudguard Fenders framing every wheel well without intersecting tires!
    for wtag, (wx, wy, _wz) in TRUCK_WHEEL_BONES:
        _add_wheel_fender_arch(parts, f"Wain_Fender_{wtag}", wx, wy, iron, brass, col)

    # Front Heavy Timber/Iron Bumper + Sloped Cowcatcher Grille Bars + Side Drive Pistons
    parts.append(_p("Wain_FrontSill", mp.bm_box((3.55, 0.0, 1.38), (0.48, 3.65, 0.44)), oak, col, 0.015))
    cow_bm = bmesh.new()
    mp._append_bm(cow_bm, mp.bm_box((3.82, 0.0, 1.02), (0.36, 3.10, 0.16), (0.0, 22.0, 0.0)))
    for cy_b in (-1.15, -0.58, 0.0, 0.58, 1.15):
        mp._append_bm(cow_bm, mp.bm_beam((3.55, cy_b, 1.32), (4.05, cy_b * 0.85, 0.72), 0.10, 0.10))
    bmesh.ops.recalc_face_normals(cow_bm, faces=cow_bm.faces)
    parts.append(_p("Wain_Cowcatcher", cow_bm, iron, col, bevel=0.0, smooth=False))
    for sy in (-1.28, 1.28):
        # Twin Locomotive Steam Drive Cylinders outboard on front nose
        parts.append(_p(f"Wain_DrvCyl_{sy:.2f}", mp.bm_cylinder((2.40, sy * 1.12, 1.72), 0.34, 1.25, 12, "X"), iron, col, 0.0))
        parts.append(_p(f"Wain_DrvRod_{sy:.2f}", mp.bm_cylinder((1.35, sy * 1.12, 1.72), 0.09, 1.65, 8, "X"), brass, col, 0.0))
        # Bracketed Brass Headlamps with Warm Ember Lenses
        parts.append(_p(f"Wain_LampArm_{sy:.2f}", mp.bm_box((3.52, sy, 2.04), (0.28, 0.14, 0.12)), iron, col, 0.0))
        parts.append(_p(f"Wain_LampCase_{sy:.2f}", mp.bm_cylinder((3.72, sy, 2.12), 0.25, 0.36, 12, "X", radius2=0.20), brass, col, 0.0))
        parts.append(_p(f"Wain_LampGlow_{sy:.2f}", mp.bm_cylinder((3.90, sy, 2.12), 0.18, 0.08, 10, "X"), ember, col, 0.0))

    # 2. Horizontal Riveted Copper & Iron Locomotive Boiler + Smokebox Door + Smokestack (X=+1.20..+3.65)
    parts.append(_p("Wain_Boiler", mp.bm_cylinder((2.20, 0.0, 2.52), 0.92, 1.85, 18, "X"), copper, col, 0.0))
    parts.append(_p("Wain_Smokebox", mp.bm_cylinder((3.32, 0.0, 2.52), 0.96, 0.62, 18, "X"), iron, col, 0.0))
    parts.append(_p("Wain_SmokeDoor", mp.bm_cylinder((3.65, 0.0, 2.52), 0.72, 0.14, 16, "X", radius2=0.52), brass, col, 0.0))
    parts.append(_p("Wain_SmokeLatch", mp.bm_cylinder((3.74, 0.0, 2.52), 0.16, 0.14, 8, "X"), gold, col, 0.0))
    for bx in (1.55, 2.15, 2.75):
        parts.append(_p(f"Wain_BoilBand_{bx:.2f}", mp.bm_tube_ring((bx, 0.0, 2.52), 0.98, 0.88, 0.12, 18, "X"), gold, col, 0.0))
    # Steam Dome + Locomotive Smokestack on top of Boiler
    parts.append(_p("Wain_SteamDome", mp.bm_cylinder((2.05, 0.0, 3.55), 0.44, 0.56, 12, "Z", radius2=0.26), brass, col, 0.0))
    parts.append(_p("Wain_Smokestack", mp.bm_cylinder((3.32, 0.0, 3.78), 0.24, 1.05, 12, "Z", radius2=0.34), iron, col, 0.0))
    parts.append(_p("Wain_StackLip", mp.bm_tube_ring((3.32, 0.0, 4.30), 0.38, 0.26, 0.12, 12, "Z"), brass, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "Wain_StackVoid", (3.32, 0.0, 4.28), 0.24, "Z", col, thickness=0.06, segments=10, mat_void=void)

    # 3. Sloped Mahogany & Brass Coachbuilder Driver's Cab (X=-0.35..+1.35, Z=1.80..4.85)
    parts.append(_p("Wain_CabLower", mp.bm_box((0.48, 0.0, 2.48), (1.76, 3.04, 1.32)), mahog, col, 0.02))
    # Framed Front Windshield Window Surround + Dark Interior Backing + 3 Recessed Glass Panes + Brass Mullions
    parts.append(_p("Wain_CabBackVisor", mp.bm_box((1.24, 0.0, 3.62), (0.16, 2.66, 0.94)), mahog, col, 0.012))
    parts.append(_p("Wain_CabDarkCore", mp.bm_box((1.29, 0.0, 3.62), (0.08, 2.44, 0.72)), basalt, col, 0.0, smooth=False))
    parts.append(_p("Wain_CabGlass3P", mp.bm_box((1.34, 0.0, 3.62), (0.04, 2.40, 0.68)), glass, col, 0.0))
    for my in (-0.42, +0.42):
        parts.append(_p(f"Wain_WinMull_{my:.2f}", mp.bm_box((1.355, my, 3.62), (0.06, 0.08, 0.76)), brass, col, 0.0, smooth=False))
    # Rear Cab Wall + Side Framed Window Bays + Corner Pillars + Running-Board Stirrup Steps
    parts.append(_p("Wain_CabRearWall", mp.bm_box((-0.34, 0.0, 3.62), (0.14, 2.86, 0.96)), mahog, col, 0.01))
    for sx_c in (-0.30, +1.22):
        for sy_c in (-1.42, +1.42):
            parts.append(_p(f"Wain_CabPillar_{sx_c:.1f}_{sy_c:.1f}", mp.bm_box((sx_c, sy_c, 3.68), (0.20, 0.20, 1.18)), iron, col, 0.0))
    for sy_d in (-1.46, +1.46):
        sgn = 1.0 if sy_d > 0 else -1.0
        parts.append(_p(f"Wain_CabSideBack_{sy_d:.1f}", mp.bm_box((0.46, sy_d - sgn * 0.04, 3.62), (1.06, 0.08, 0.76)), basalt, col, 0.0, smooth=False))
        parts.append(_p(f"Wain_CabSideWin_{sy_d:.1f}", mp.bm_box((0.46, sy_d, 3.62), (1.00, 0.04, 0.68)), glass, col, 0.0))
        parts.append(_p(f"Wain_StepPlate_{sy_d:.1f}", mp.bm_box((0.44, sy_d * 1.06, 1.15), (0.72, 0.34, 0.10)), iron, col, 0.0))
        parts.append(_p(f"Wain_GrabBar_{sy_d:.1f}", mp.bm_box((-0.12, sy_d * 1.08, 2.75), (0.06, 0.10, 0.95)), brass, col, 0.0))
    # Sleek Arched Overhanging Patina-Copper Cab Roof (elliptically compressed so Z_top ~ 4.86m, NOT a mushroom dome!)
    parts.append(_p("Wain_CabCornice", mp.bm_box((0.48, 0.0, 4.28), (2.06, 3.36, 0.20)), iron, col, 0.015))
    cab_roof_bm = mp.bm_cylinder((0.0, 0.0, 0.0), 1.60, 1.92, 16, "X")
    bmesh.ops.transform(cab_roof_bm, matrix=Matrix.Translation((0.48, 0.0, 4.30)) @ Matrix.Diagonal((1.0, 1.0, 0.36, 1.0)), verts=cab_roof_bm.verts)
    parts.append(_p("Wain_CabDomeRoof", cab_roof_bm, patina, col, 0.0))
    parts.append(_p("Wain_CabCrest", mp.bm_box((0.48, 0.0, 4.92), (1.42, 0.44, 0.14)), brass, col, 0.01))
    for sy in (-1.38, 1.38):
        parts.append(_p(f"Wain_Stack_{sy:.2f}", mp.bm_cylinder((-0.38, sy, 3.55), 0.18, 2.65, 10, "Z"), copper, col, 0.0))
        parts.append(_p(f"Wain_StackCap_{sy:.2f}", mp.bm_cylinder((-0.38, sy, 4.90), 0.25, 0.16, 10, "Z"), brass, col, 0.0))
    return parts


def _assemble_wheel_parts(col: bpy.types.Collection, m: dict[str, bpy.types.Material], offset: tuple[float, float, float] = (0.0, 0.0, 0.0), tag: str = "W") -> list[bpy.types.Object]:
    """Heavy 8-spoke siege-wagon wheel centered at `offset`, r=1.089m, <= 750 tris."""
    ox, oy, oz = offset
    iron, oak, brass, gold = m["M_FF_WroughtIron"], m["M_FF_WarmOak"], m["M_FF_Brass"], m["M_FF_SunGold"]
    parts = [
        _p(f"{tag}_Tire", mp.bm_tube_ring((ox, oy, oz), 1.089, 0.85, 0.82, 16, "Y"), iron, col, 0.0),
        _p(f"{tag}_SpokedWheel", mp.bm_spoked_wheel((ox, oy, oz), "Y", 0.86, 0.64, 0.28, spoke_count=8, spoke_r=0.060, segs=12, hub_w=0.92), oak, col, 0.0),
        _p(f"{tag}_HubCap", mp.bm_cylinder((ox, oy, oz), 0.22, 0.98, 10, "Y"), brass, col, 0.0),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        parts.append(_p(f"{tag}_Lug_{k}", mp.bm_box((ox + 1.095 * math.cos(th), oy, oz + 1.095 * math.sin(th)), (0.06, 0.72, 0.14), (0.0, -k * 60.0, 0.0)), gold, col, 0.0, smooth=False))
    return parts


def build_heavy_steam_wain() -> None:
    # 1. Wheel Mesh (centered (0,0,0), r=1.089m, budget <= 750 tris)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    m = sc.ensure_shop_materials()
    wparts = _assemble_wheel_parts(col, m, (0.0, 0.0, 0.0), "WainW")
    _check_budget("SM_FF_HeavySteamWain_Wheel", wparts, 750)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HeavySteamWain_Wheel",
        parts=wparts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=m["M_FF_WroughtIron"],
        cam_loc=Vector((2.8, -3.2, 1.4)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=[(n, l, e, s) for n, l, e, s in VEH_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_HeavySteamWain_Wheel.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HeavySteamWain_Wheel.fbx",
        texels_per_meter=0.75,
        qa_out=QA_DIR / "QA_SM_FF_HeavySteamWain_Wheel.png",
    )

    # 2. Body Mesh (Origin strictly at BodyJoint=(0,0,0), NEVER grounded/recentered!)
    def _build_wain_body(col_b: bpy.types.Collection, mb: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
        bparts = _assemble_wain_chassis_and_cab(col_b, mb)
        oak, mahog, patina, iron, brass, gold, cyan, ember = (
            mb["M_FF_WarmOak"],
            mb["M_FF_Mahogany"],
            mb["M_FF_PatinaCopper"],
            mb["M_FF_WroughtIron"],
            mb["M_FF_Brass"],
            mb["M_FF_SunGold"],
            mb["MI_FF_ArcaneCyanGlow"],
            mb["M_FF_EmberGlow"],
        )
        # Panel-Framed Hardwood & Iron Armored Cargo Vault (X=-4.70..-0.55, Z=1.84..5.10)
        bparts.append(_p("Wain_BedBase", mp.bm_box((-2.62, 0.0, 2.02), (4.15, 3.08, 0.42)), iron, col_b, 0.015))
        bparts.append(_p("Wain_CargoHull", mp.bm_box((-2.62, 0.0, 3.38), (3.95, 2.92, 2.30)), oak, col_b, 0.02))
        vault_bm = mp.bm_cylinder((0.0, 0.0, 0.0), 1.50, 4.10, 14, "X")
        bmesh.ops.transform(vault_bm, matrix=Matrix.Translation((-2.62, 0.0, 4.42)) @ Matrix.Diagonal((1.0, 1.0, 0.44, 1.0)), verts=vault_bm.verts)
        bparts.append(_p("Wain_VaultCanopy", vault_bm, patina, col_b, 0.0))
        bparts.append(_p("Wain_VaultRidge", mp.bm_box((-2.62, 0.0, 5.10), (4.16, 0.38, 0.14)), brass, col_b, 0.01))
        for rx in (-4.45, -3.22, -2.02, -0.82):
            bparts.append(_p(f"Wain_Rib_{rx:.2f}", mp.bm_box((rx, 0.0, 3.45), (0.18, 3.12, 2.48)), iron, col_b, 0.0))
        # Diagonal oak/iron side panel bracing + recessed brass heraldic plate + lanterns
        brace_bm = bmesh.new()
        for sy in (-1.48, 1.48):
            for x0, x1 in ((-4.35, -3.32), (-3.12, -2.12), (-1.92, -0.92)):
                mp._append_bm(brace_bm, mp.bm_beam((x0, sy, 2.38), (x1, sy, 4.25), 0.11, 0.08))
                mp._append_bm(brace_bm, mp.bm_beam((x0, sy, 4.25), (x1, sy, 2.38), 0.11, 0.08))
        bmesh.ops.recalc_face_normals(brace_bm, faces=brace_bm.faces)
        bparts.append(_p("Wain_SideXBraces", brace_bm, mahog, col_b, bevel=0.0, smooth=False))
        for sy in (-1.52, 1.52):
            bparts.append(_p(f"Wain_RunePlate_{sy:.2f}", mp.bm_box((-2.62, sy, 3.35), (0.94, 0.08, 0.56)), brass, col_b, 0.0))
            bparts.append(_p(f"Wain_RuneGlow_{sy:.2f}", mp.bm_box((-2.62, sy * 1.02, 3.35), (0.70, 0.04, 0.22)), cyan, col_b, 0.0))
        # Rear Double Fortress Doors + Strap Hinges + Bar + Tail Lanterns
        bparts.append(_p("Wain_RearFrame", mp.bm_box((-4.64, 0.0, 3.38), (0.14, 2.75, 2.15)), mahog, col_b, 0.012))
        for sy_dr in (-0.65, 0.65):
            bparts.append(_p(f"Wain_RearDoor_{sy_dr:.1f}", mp.bm_box((-4.70, sy_dr, 3.38), (0.08, 1.18, 1.92)), oak, col_b, 0.01))
        for hz in (2.80, 3.95):
            bparts.append(_p(f"Wain_Hinge_{hz:.1f}", mp.bm_box((-4.75, 0.0, hz), (0.06, 2.55, 0.12)), iron, col_b, 0.0))
        bparts.append(_p("Wain_LockBar", mp.bm_box((-4.76, 0.0, 3.38), (0.08, 2.10, 0.16)), gold, col_b, 0.0))
        for sy_tl in (-1.20, 1.20):
            bparts.append(_p(f"Wain_TailLamp_{sy_tl:.1f}", mp.bm_box((-4.75, sy_tl, 2.25), (0.14, 0.18, 0.22)), ember, col_b, 0.0))
        return bparts

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_b = toolkit._get_or_create_collection("Export_Model")
    mb = sc.ensure_shop_materials()
    body_parts = _build_wain_body(col_b, mb)
    _check_budget("SM_FF_HeavySteamWain_Body", body_parts, 7500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HeavySteamWain_Body",
        parts=body_parts,
        ucx_boxes=[],
        export_col=col_b,
        mat_ucx=mb["M_FF_WroughtIron"],
        cam_loc=Vector((10.5, -11.0, 7.0)),
        target=Vector((-0.6, 0.0, 2.6)),
        lights=[(n, l, e, s) for n, l, e, s in VEH_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_HeavySteamWain_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HeavySteamWain_Body.fbx",
        texels_per_meter=0.40,
    )

    # 3. Proxy Mesh + Icons + QA (Body + 6 Wheels)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_p = toolkit._get_or_create_collection("Export_Model")
    mp_mats = sc.ensure_shop_materials()
    pparts = _build_wain_body(col_p, mp_mats)
    for wtag, wpos in TRUCK_WHEEL_BONES:
        pparts.extend(_assemble_wheel_parts(col_p, mp_mats, wpos, f"WP_{wtag}"))
    _check_budget("SM_FF_HeavySteamWain_Proxy", pparts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HeavySteamWain_Proxy",
        parts=pparts,
        ucx_boxes=[("UCX_SM_FF_HeavySteamWain_Proxy_01", (-0.65, 0.0, 2.40), (8.2, 5.0, 4.6))],
        export_col=col_p,
        mat_ucx=mp_mats["M_FF_WroughtIron"],
        cam_loc=Vector((11.5, -12.0, 7.6)),
        target=Vector((-0.5, 0.0, 2.4)),
        lights=[(n, l, e, s) for n, l, e, s in VEH_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_HeavySteamWain_Proxy.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HeavySteamWain_Proxy.fbx",
        icon_256=ICON_DIR / "T_Icon_HeavySteamWain_256.png",
        icon_512=ICON_DIR / "T_Icon_HeavySteamWain_512.png",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_HeavySteamWain.png",
    )


def build_tanker_coach() -> None:
    def _build_tank_body(col_b: bpy.types.Collection, mb: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
        bparts = _assemble_wain_chassis_and_cab(col_b, mb)
        copper, brass, gold, iron, glass, cyan, mahog = (
            mb["M_FF_Copper"],
            mb["M_FF_Brass"],
            mb["M_FF_SunGold"],
            mb["M_FF_WroughtIron"],
            mb["MI_FF_PneumaticTube_Glass"],
            mb["MI_FF_ArcaneCyanGlow"],
            mb["M_FF_Mahogany"],
        )
        # Rear Riveted Copper Alchemical Pressure Cistern + Dished End Caps + Cradle Saddles
        bparts.append(_p("Tank_Deck", mp.bm_box((-2.62, 0.0, 1.94), (4.15, 2.95, 0.34)), iron, col_b, 0.015))
        bparts.append(_p("Tank_Cistern", mp.bm_cylinder((-2.58, 0.0, 3.45), 1.54, 3.90, 20, "X"), copper, col_b, 0.0))
        bparts.append(_p("Tank_RearDish", mp.bm_cylinder((-4.68, 0.0, 3.45), 0.72, 0.32, 18, "X", radius2=1.52), brass, col_b, 0.0))
        bparts.append(_p("Tank_FrontDish", mp.bm_cylinder((-0.55, 0.0, 3.45), 1.52, 0.24, 18, "X", radius2=0.88), brass, col_b, 0.0))
        for hx in (-4.15, -3.12, -2.08, -1.05):
            bparts.append(_p(f"Tank_Hoop_{hx:.2f}", mp.bm_tube_ring((hx, 0.0, 3.45), 1.62, 1.48, 0.14, 20, "X"), gold, col_b, 0.0))
            bparts.append(_p(f"Tank_Saddle_{hx:.2f}", mp.bm_box((hx, 0.0, 2.28), (0.28, 2.65, 0.65)), iron, col_b, 0.0))

        # Side Mahogany Running-Board Catwalks + Handrails + Caged Glass Level Gauges
        for sy in (-1.58, 1.58):
            bparts.append(_p(f"Tank_Catwalk_{sy:.2f}", mp.bm_box((-2.62, sy, 2.15), (3.85, 0.42, 0.12)), mahog, col_b, 0.01))
            bparts.append(_p(f"Tank_GaugeGlass_{sy:.2f}", mp.bm_cylinder((-2.62, sy, 3.45), 0.15, 2.45, 10, "X"), glass, col_b, 0.0))
            bparts.append(_p(f"Tank_GaugeFluid_{sy:.2f}", mp.bm_cylinder((-2.62, sy, 3.45), 0.08, 2.25, 8, "X"), cyan, col_b, 0.0))
        mp.add_catwalk_railing(
            bparts,
            "Tank_TopWalkRail",
            [(-4.35, -0.68, 4.98), (-1.45, -0.68, 4.98), (-1.45, 0.68, 4.98), (-4.35, 0.68, 4.98)],
            iron,
            col_b,
            height=0.52,
            mid_rail=False,
        )
        t5_mach._add_ladder_run(bparts, "Tank_RearLadder", (-4.82, -0.58, 2.10), 2.88, "-X", iron, col_b)

        # Rear Brass Discharge Manifold + Twin Shutoff Handwheels + Gauge
        bparts.append(_p("Tank_RearManifold", mp.bm_cylinder((-4.86, 0.0, 2.65), 0.22, 1.25, 10, "Y"), brass, col_b, 0.0))
        mp.add_handwheel_valve(bparts, "Tank_ValveL", (-5.05, -0.45, 2.65), "-X", 0.24, gold, iron, col_b)
        mp.add_handwheel_valve(bparts, "Tank_ValveR", (-5.05, +0.45, 2.65), "-X", 0.24, gold, iron, col_b)
        mp.add_pressure_gauge(bparts, "Tank_RearGauge", (-4.98, 0.0, 3.35), "-X", 0.22, brass, gold, iron, col_b)

        # Ornate Crowned Top Dome Turret matching SOCKET_HoseAttachLocation (-0.783, 0.0, 5.993)
        bparts.append(_p("Tank_CupolaBase", mp.bm_cylinder((-0.783, 0.0, 5.02), 0.62, 1.15, 14, "Z", radius2=0.44), brass, col_b, 0.0))
        bparts.append(_p("Tank_ValveCrown", mp.bm_tube_ring((-0.783, 0.0, 5.76), 0.50, 0.22, 0.24, 14, "Z"), gold, col_b, 0.0))
        pipe_pts = mp.sample_cubic_bezier((-1.85, 0.0, 4.90), (-1.40, 0.0, 5.55), (-1.05, 0.0, 5.55), (-0.783, 0.0, 5.55), steps=5)
        bparts.append(_p("Tank_TopFeedPipe", mp.bm_curved_pipe(pipe_pts, 0.22, segs=10, collar_indices=[0, 5]), copper, col_b, 0.0))
        mp.add_handwheel_valve(bparts, "Tank_TopValve", (-1.15, 0.38, 5.55), "+Y", 0.24, gold, iron, col_b)
        return bparts

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_b = toolkit._get_or_create_collection("Export_Model")
    mb = sc.ensure_shop_materials()
    body_parts = _build_tank_body(col_b, mb)
    _check_budget("SM_FF_TankerCoach_Body", body_parts, 7500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TankerCoach_Body",
        parts=body_parts,
        ucx_boxes=[],
        export_col=col_b,
        mat_ucx=mb["M_FF_WroughtIron"],
        cam_loc=Vector((10.5, -11.0, 7.0)),
        target=Vector((-0.6, 0.0, 2.6)),
        lights=[(n, l, e, s) for n, l, e, s in VEH_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_TankerCoach_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TankerCoach_Body.fbx",
        sockets=[("HoseAttachLocation", (-0.783, 0.0, 5.993))],
        texels_per_meter=0.40,
    )

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_p = toolkit._get_or_create_collection("Export_Model")
    mp_mats = sc.ensure_shop_materials()
    pparts = _build_tank_body(col_p, mp_mats)
    for wtag, wpos in TRUCK_WHEEL_BONES:
        pparts.extend(_assemble_wheel_parts(col_p, mp_mats, wpos, f"TP_{wtag}"))
    _check_budget("SM_FF_TankerCoach_Proxy", pparts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TankerCoach_Proxy",
        parts=pparts,
        ucx_boxes=[("UCX_SM_FF_TankerCoach_Proxy_01", (-0.65, 0.0, 2.40), (8.2, 5.0, 4.6))],
        export_col=col_p,
        mat_ucx=mp_mats["M_FF_WroughtIron"],
        cam_loc=Vector((11.5, -12.0, 7.6)),
        target=Vector((-0.5, 0.0, 2.6)),
        lights=[(n, l, e, s) for n, l, e, s in VEH_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_TankerCoach_Proxy.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TankerCoach_Proxy.fbx",
        icon_256=ICON_DIR / "T_Icon_TankerCoach_256.png",
        icon_512=ICON_DIR / "T_Icon_TankerCoach_512.png",
        cam_lens=44.0,
        sockets=[("HoseAttachLocation", (-0.783, 0.0, 5.993))],
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_TankerCoach.png",
    )


# ---------------------------------------------------------------------------
# 5. SM_FF_FluidCoachDepot (Build_FluidTruckStation_C / SM_TruckStation_Fluid_01)
# ---------------------------------------------------------------------------

def build_fluid_coach_depot() -> None:
    """
    Masonry & Trussed-Gantry Alchemical Fluid Coach Depot (Build_FluidTruckStation_C).
    Identity Proxy -> Blender=(ax/100, -ay/100, az/100).
      - Drive-through Bay: X=[-5.0..10.2], Y=[-0.8..+4.4] unobstructed below Z=7.0m!
      - Pumping Hall:      X=[-4.8..+9.9], Y=[+4.85..+9.85]
      - Fuel Belt In: (+7.00, +10.053, 1.00) [+Y]
      - Pipe Out 0/1: (-3.00, +10.058, 1.80 & 3.80) [+Y]
      - Pipe In  0/1: (+3.00, +10.046, 1.80 & 3.80) [+Y]
      - Power:        (-2.512, +9.935, 10.685)
      - Indicator:    (+1.058, +8.418, 9.103)
      - foot_01..foot_06
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, cyan, glass, void, ember, patina = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_PneumaticTube_Glass"],
        m["M_FF_PortVoid"],
        m["M_FF_EmberGlow"],
        m["M_FF_PatinaCopper"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Coach-House Masonry Plinth, Stepped Cornice & Slate Pitched Hall Roof (X=[-4.8..+9.9], Y=[+4.85..+9.85])
    parts.append(_p("FCD_HallPlinth", mp.bm_frustum(0.0, 1.05, 7.45, 2.50, 7.25, 2.38, cx=2.55, cy=7.25), basalt, col, 0.03))
    parts.append(_p("FCD_HallBody", mp.bm_box((2.55, 7.35, 3.25), (14.10, 4.70, 4.35)), stone, col, 0.025))
    parts.append(_p("FCD_Cornice", mp.bm_box((2.55, 7.35, 5.56), (14.65, 5.15, 0.34)), mahog, col, 0.02))
    parts.append(_p("FCD_HallRoofDeck", mp.bm_box((2.55, 7.35, 5.88), (14.50, 5.00, 0.32)), basalt, col, 0.02))
    for px in (-4.40, -1.00, +2.50, +6.00, +9.40):
        parts.append(_p(f"FCD_QuoinF_{px:.1f}", mp.bm_box((px, 4.95, 3.25), (0.56, 0.28, 4.35)), basalt, col, 0.015))
        rx = 5.45 if abs(px - 6.00) < 0.01 else px
        parts.append(_p(f"FCD_QuoinR_{px:.1f}", mp.bm_box((rx, 9.75, 3.25), (0.56, 0.28, 4.35)), basalt, col, 0.015))
    # Mullioned Workshop Windows + Lantern Sconces along Front Coach-Bay Wall (Y=+4.95) & Gable Ends
    for wx_w in (-2.70, +0.75, +4.25, +7.70):
        mp.add_mullioned_window(parts, f"FCD_FrontWin_{wx_w:.1f}", (wx_w, 4.92, 3.35), 1.45, 1.55, 0.22, "-Y", mahog, iron, ember, col)
    for ex, ax_e in ((-4.58, "-X"), (9.65, "+X")):
        mp.add_mullioned_window(parts, f"FCD_EndWin_{ex:.1f}", (ex, 7.35, 3.35), 1.55, 1.65, 0.22, ax_e, mahog, iron, ember, col)
    # Drive-bay apron slabs & protective corner bollards (leaving drive lane Y=[-0.8..+4.4] 100% open!)
    parts.append(_p("FCD_YardFloor", mp.bm_box((2.40, 2.15, 0.04), (13.80, 5.35, 0.08)), basalt, col, 0.01))
    parts.append(_p("FCD_OuterCurb", mp.bm_box((2.40, -0.62, 0.16), (13.80, 0.44, 0.32)), stone, col, 0.015))
    for bx_b, by_b in ((-4.35, -0.62), (9.15, -0.62), (-4.35, 4.58), (9.15, 4.58)):
        parts.append(_p(f"FCD_Bollard_{bx_b:.1f}_{by_b:.1f}", mp.bm_cylinder((bx_b, by_b, 0.46), 0.20, 0.64, 10, "Z", radius2=0.14), iron, col, 0.0))

    # 2. Rear Ports along Y=+10.05 + Curved Copper Riser Manifold up into Twin Horizontal Roof Cisterns!
    t5_mach._add_belt_port_bay(parts, "FCD_FuelBeltIn", (7.00, 10.053, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.28)
    for pz in (1.80, 3.80):
        t5_mach._add_pipe_port_collar(parts, f"FCD_PipeOut_{pz:.1f}", (-3.00, 10.058, pz), +1.0, copper, brass, iron, void, col, neck_len=0.75)
        t5_mach._add_pipe_port_collar(parts, f"FCD_PipeIn_{pz:.1f}", (3.00, 10.046, pz), +1.0, copper, brass, iron, void, col, neck_len=0.75)
    for px_m, cx_t in ((-3.00, -1.60), (3.00, 3.80)):
        riser_pts = mp.sample_cubic_bezier((px_m, 9.55, 1.80), (px_m, 9.55, 4.60), (cx_t, 9.10, 5.40), (cx_t, 7.60, 6.45), steps=6)
        parts.append(_p(f"FCD_RearRiser_{px_m:.1f}", mp.bm_curved_pipe(riser_pts, 0.28, segs=10, collar_indices=[0, 3, 6]), copper, col, 0.0))
        mp.add_handwheel_valve(parts, f"FCD_RearValve_{px_m:.1f}", (px_m + 0.52, 9.65, 2.75), "+X", 0.26, brass, iron, col)

    # 3. Twin Horizontal Riveted Copper Roof Cistern Drums (Z=7.55m) w/ Caged Sight Gauges & Valved Header
    for tag, cx in (("Out", -1.60), ("In", 3.80)):
        parts.append(_p(f"FCD_DrumSaddleA_{tag}", mp.bm_box((cx - 1.35, 7.45, 6.45), (0.34, 2.15, 0.95)), iron, col, 0.0))
        parts.append(_p(f"FCD_DrumSaddleB_{tag}", mp.bm_box((cx + 1.35, 7.45, 6.45), (0.34, 2.15, 0.95)), iron, col, 0.0))
        parts.append(_p(f"FCD_Drum_{tag}", mp.bm_cylinder((cx, 7.45, 7.55), 1.32, 3.85, 18, "X"), copper, col, 0.0))
        parts.append(_p(f"FCD_DrumDishL_{tag}", mp.bm_cylinder((cx - 2.02, 7.45, 7.55), 0.72, 0.24, 14, "X", radius2=1.28), patina, col, 0.0))
        parts.append(_p(f"FCD_DrumDishR_{tag}", mp.bm_cylinder((cx + 2.02, 7.45, 7.55), 1.28, 0.24, 14, "X", radius2=0.72), patina, col, 0.0))
        for hx in (cx - 1.25, cx, cx + 1.25):
            parts.append(_p(f"FCD_DrumBand_{tag}_{hx:.1f}", mp.bm_tube_ring((hx, 7.45, 7.55), 1.38, 1.26, 0.16, 18, "X"), brass, col, 0.0))
        parts.append(_p(f"FCD_SightGlass_{tag}", mp.bm_cylinder((cx, 6.08, 7.55), 0.14, 2.30, 8, "X"), glass, col, 0.0))
        parts.append(_p(f"FCD_SightCore_{tag}", mp.bm_cylinder((cx, 6.08, 7.55), 0.07, 2.15, 8, "X"), cyan, col, 0.0))
    # Cross Header linking both roof cisterns
    parts.append(_p("FCD_CrossHeader", mp.bm_cylinder((1.10, 7.45, 7.55), 0.34, 2.10, 12, "X"), brass, col, 0.0))

    # 4. Open Trussed Wrought-Iron & Brass Gantry Filling Boom spanning Drive Bay above Z=7.0m!
    truss_bm = bmesh.new()
    for sx in (-3.60, 6.20):
        # Diagonal main boom legs from roof piers to Y=+1.65, Z=8.40..9.25m + lower diagonal strut & diagonals
        mp._append_bm(truss_bm, mp.bm_beam((sx, 5.20, 6.00), (sx, 1.65, 8.20), 0.24, 0.24))
        mp._append_bm(truss_bm, mp.bm_beam((sx, 5.20, 8.65), (sx, 1.65, 8.85), 0.20, 0.20))
        mp._append_bm(truss_bm, mp.bm_beam((sx, 5.20, 6.00), (sx, 5.20, 8.65), 0.24, 0.24))
        mp._append_bm(truss_bm, mp.bm_beam((sx, 5.20, 8.65), (sx, 3.40, 7.10), 0.14, 0.14))
        mp._append_bm(truss_bm, mp.bm_beam((sx, 3.40, 7.10), (sx, 3.40, 8.75), 0.14, 0.14))
        mp._append_bm(truss_bm, mp.bm_beam((sx, 3.40, 8.75), (sx, 1.65, 8.20), 0.14, 0.14))
    # Longitudinal top/bottom gantry truss chords along X from -3.8..+6.4 at Y=+1.65, Z=8.20..9.05m
    mp._append_bm(truss_bm, mp.bm_beam((-3.80, 1.65, 8.20), (6.40, 1.65, 8.20), 0.22, 0.22))
    mp._append_bm(truss_bm, mp.bm_beam((-3.80, 1.65, 9.05), (6.40, 1.65, 9.05), 0.20, 0.20))
    for k in range(5):
        x0 = -3.60 + k * 2.45
        x1 = x0 + 2.45
        mp._append_bm(truss_bm, mp.bm_beam((x0, 1.65, 8.20), (x0, 1.65, 9.05), 0.14, 0.14))
        mp._append_bm(truss_bm, mp.bm_beam((x0, 1.65, 8.20), (x1, 1.65, 9.05), 0.12, 0.12))
    bmesh.ops.recalc_face_normals(truss_bm, faces=truss_bm.faces)
    parts.append(_p("FCD_GantryTruss", truss_bm, iron, col, bevel=0.0, smooth=False))

    # Spoked Brass Pulley Sheave + Curved Copper Transfer Hose + Bellows Nozzle (Z >= 7.08m clearing drive lane!)
    parts.append(_p("FCD_PulleyWheel", mp.bm_spoked_wheel((1.30, 1.65, 8.65), "X", 0.56, 0.20, 0.16, spoke_count=6, spoke_r=0.04, segs=14), brass, col, 0.0))
    hose_pts = mp.sample_cubic_bezier((1.10, 7.45, 7.55), (1.30, 5.20, 9.55), (1.30, 3.10, 9.35), (1.30, 1.65, 8.05), steps=6)
    parts.append(_p("FCD_TransferHose", mp.bm_curved_pipe(hose_pts, 0.26, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    parts.append(_p("FCD_FillingNozzle", mp.bm_cylinder((1.30, 1.65, 7.55), 0.22, 0.92, 12, "Z", radius2=0.38), brass, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "FCD_NozzleVoid", (1.30, 1.65, 7.10), 0.19, "Z", col, thickness=0.04, segments=10, mat_void=void)

    # 5. Braced Power Truss (-2.512, +9.935, 10.685) & Indicator Arm (+1.058, +8.418, 9.103)
    t5_mach._add_power_truss(parts, "FCD_Power", (-2.512, 9.935, 10.685), 5.88, (-1.60, 7.45, 8.85), iron, copper, brass, col)
    parts.append(_p("FCD_IndArm", mp.bm_beam((1.058, 8.418, 9.04), (1.058, 7.45, 7.80), 0.20, 0.20), iron, col, 0.0))
    parts.append(_p("FCD_IndMast", mp.bm_beam((1.058, 7.45, 7.80), (1.058, 7.45, 5.88), 0.22, 0.22), iron, col, 0.0))
    parts.append(_p("FCD_IndPad", mp.bm_cylinder((1.058, 8.418, 9.02), 0.22, 0.14, 10, "Z"), gold, col, 0.0))

    sockets = [
        ("foot_01", (-1.20, 4.95, 0.90)),
        ("foot_02", (4.985, 4.95, 0.90)),
        ("foot_03", (9.999, 8.020, 0.90)),
        ("foot_04", (4.983, 11.094, 0.90)),
        ("foot_05", (-1.215, 11.094, 0.90)),
        ("foot_06", (-4.979, 8.022, 0.90)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_FluidCoachDepot_01", (2.50, 8.05, 3.00), (14.6, 6.2, 6.0)),
        ("UCX_SM_FF_FluidCoachDepot_02", (1.10, 7.50, 8.10), (10.6, 4.4, 4.6)),
    ]
    _check_budget("SM_FF_FluidCoachDepot", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FluidCoachDepot",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((21.5, -15.5, 14.5)),
        target=Vector((2.4, 5.2, 4.8)),
        lights=[(n, l, e, s) for n, l, e, s in t5_mach.MACHINE_LIGHTS],
        blend_out=BLEND_DIR / "SM_FF_FluidCoachDepot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FluidCoachDepot.fbx",
        icon_256=ICON_DIR / "T_Icon_FluidCoachDepot_256.png",
        icon_512=ICON_DIR / "T_Icon_FluidCoachDepot_512.png",
        cam_lens=44.0,
        texels_per_meter=0.35,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_FluidCoachDepot.png",
    )


# ---------------------------------------------------------------------------
# 6. Aether-Wing Harness (Equip_JetPack_C / BP_EquipmentDescriptorJetPack_C) — Da Vinci Glider Pack
# ---------------------------------------------------------------------------

def _assemble_aether_wings(col: bpy.types.Collection, m: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """
    Contoured Leather/Brass Da Vinci Glider & Aether-Jet Pack (Root=(0,0,0), +Y=back, +Z=UP).
    """
    glass = mp.ensure_cistern_fluid_materials()["M_FF_ClearCisternGlass"]
    leather, mahog, brass, copper, gold, iron, sun_glow, cyan = (
        m["M_FF_Leather"],
        m["M_FF_Mahogany"],
        m["M_FF_Brass"],
        m["M_FF_Copper"],
        m["M_FF_SunGold"],
        m["M_FF_WroughtIron"],
        m["MI_FF_SunGoldGlow"],
        m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Contoured Chamfered Cuirass Spine Plate + Yoke Shoulder Straps
    parts.append(_p("AWH_CuirassCore", mp.bm_frustum(-0.18, 0.16, 0.125, 0.040, 0.145, 0.042, cx=0.0, cy=0.055), leather, col, 0.008))
    parts.append(_p("AWH_FramePlate", mp.bm_box((0.0, 0.088, 0.0), (0.24, 0.025, 0.30)), mahog, col, 0.006))
    for sx_s in (-0.095, 0.095):
        parts.append(_p(f"AWH_ShoulderStrap_{sx_s:.2f}", mp.bm_box((sx_s, 0.045, 0.165), (0.042, 0.068, 0.055), (-18.0, 0.0, 0.0)), leather, col, 0.005))
        parts.append(_p(f"AWH_Buckle_{sx_s:.2f}", mp.bm_box((sx_s, 0.085, 0.170), (0.048, 0.018, 0.026)), gold, col, 0.002))

    # Central Astrolabe Regulator Dial & Dual Copper Feed Conduits
    parts.append(_p("AWH_DialBezel", mp.bm_tube_ring((0.0, 0.132, 0.055), 0.068, 0.046, 0.042, 14, "Y"), brass, col, 0.0))
    parts.append(_p("AWH_DialGlow", mp.bm_cylinder((0.0, 0.148, 0.055), 0.046, 0.018, 12, "Y"), cyan, col, 0.0))
    parts.append(_p("AWH_DialNeedle", mp.bm_box((0.0, 0.158, 0.055), (0.044, 0.008, 0.010), (0.0, 38.0, 0.0)), gold, col, 0.0))

    for sx in (-1.0, 1.0):
        cx = sx * 0.125
        # Curved Copper Fuel Pipe from regulator to tank top
        p_pts = mp.sample_cubic_bezier((0.0, 0.132, 0.055), (sx * 0.05, 0.150, 0.145), (cx, 0.150, 0.200), (cx, 0.132, 0.185), steps=5)
        parts.append(_p(f"AWH_FeedPipe_{sx}", mp.bm_curved_pipe(p_pts, 0.012, segs=8), copper, col, 0.0))

        # Riveted Copper Fuel Canister + Domed Brass Cap + Vertical Sight Glass + Multi-Ring Nozzle Bell
        parts.append(_p(f"AWH_Tank_{sx}", mp.bm_cylinder((cx, 0.132, -0.01), 0.070, 0.31, 14, "Z"), copper, col, 0.0))
        parts.append(_p(f"AWH_TankDome_{sx}", mp.bm_cylinder((cx, 0.132, 0.175), 0.068, 0.065, 14, "Z", radius2=0.024), brass, col, 0.0))
        for rz in (-0.11, 0.07):
            parts.append(_p(f"AWH_Hoop_{sx}_{rz:.2f}", mp.bm_tube_ring((cx, 0.132, rz), 0.076, 0.066, 0.022, 14, "Z"), gold, col, 0.0))
        parts.append(
            mp.create_part(
                f"AWH_SightGlass_{sx}",
                mp.bm_open_cylinder((cx + sx * 0.068, 0.132, -0.01), 0.014, 0.15, 10, "Z"),
                glass,
                col,
                bevel_width=0.0,
                bevel_segments=0,
                smooth=True,
                sharp_angle_deg=40.0,
                recalc_normals=False,
            )
        )
        parts.append(_p(f"AWH_SightFluid_{sx}", mp.bm_cylinder((cx + sx * 0.068, 0.132, -0.01), 0.008, 0.13, 8, "Z"), cyan, col, 0.0))

        # Flared Multi-Ring Brass Thruster Bell centered at Exhaust_l/r_01 = (±0.125, +0.115, -0.24)
        parts.append(_p(f"AWH_BellNeck_{sx}", mp.bm_cylinder((cx, 0.115, -0.185), 0.042, 0.065, 12, "Z"), iron, col, 0.0))
        parts.append(_p(f"AWH_Bell_{sx}", mp.bm_cylinder((cx, 0.115, -0.24), 0.072, 0.11, 12, "Z", radius2=0.044), brass, col, 0.0))
        parts.append(_p(f"AWH_BellLip_{sx}", mp.bm_tube_ring((cx, 0.115, -0.292), 0.078, 0.056, 0.018, 12, "Z"), gold, col, 0.0))
        parts.append(_p(f"AWH_Flame_{sx}", mp.bm_cylinder((cx, 0.115, -0.295), 0.052, 0.032, 10, "Z"), sun_glow, col, 0.0))

        # Swept Cambered Da Vinci Wing Panels + Radiating Finger Spars (no jagged protruding tips!)
        parts.append(_p(f"AWH_PivotKnuckle_{sx}", mp.bm_cylinder((cx, 0.145, 0.120), 0.028, 0.036, 10, "Y"), gold, col, 0.0))
        p_sh = (cx, 0.145, 0.120)
        p_kn = (sx * 0.31, 0.215, 0.205)
        p_tip = (sx * 0.54, 0.285, 0.240)
        parts.append(_p(f"AWH_SparIn_{sx}", mp.bm_beam(p_sh, p_kn, 0.022, 0.022), mahog, col, 0.002))
        parts.append(_p(f"AWH_SparOut_{sx}", mp.bm_beam(p_kn, p_tip, 0.018, 0.018), mahog, col, 0.002))
        parts.append(_p(f"AWH_WingJoint_{sx}", mp.bm_cylinder(p_kn, 0.022, 0.028, 8, "Y"), brass, col, 0.0))
        for idx_f, (t_pos, t_tail, pw, ph, rot_e) in enumerate([
            ((sx * 0.23, 0.180, 0.082), (sx * 0.23, 0.182, -0.015), 0.18, 0.20, (0.0, sx * -18.0, sx * 19.0)),
            ((sx * 0.36, 0.222, 0.118), (sx * 0.36, 0.224, +0.028), 0.17, 0.18, (0.0, sx * -14.0, sx * 19.0)),
            ((sx * 0.47, 0.258, 0.155), (sx * 0.47, 0.260, +0.088), 0.14, 0.14, (0.0, sx * -8.0, sx * 19.0)),
        ]):
            parts.append(_p(f"AWH_Sail_{sx}_{idx_f}", mp.bm_box(t_pos, (pw, 0.012, ph), rot_e), leather, col, 0.002))
            parts.append(_p(f"AWH_Finger_{sx}_{idx_f}", mp.bm_beam(p_kn if idx_f > 0 else p_sh, t_tail, 0.012, 0.012), brass, col, 0.0))

    return parts


def build_aether_wing_harness() -> None:
    # 1. Held/Mounted Equipment Mesh (Origin strictly at Root=(0,0,0), NEVER grounded/recentered!)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    m = sc.ensure_shop_materials()
    hparts = _assemble_aether_wings(col, m)
    _check_budget("SM_FF_AetherWingHarness", hparts, 4800)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherWingHarness",
        parts=hparts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=m["M_FF_Brass"],
        cam_loc=Vector((0.95, 1.15, 0.45)),
        target=Vector((0.0, 0.12, 0.0)),
        lights=[
            ("Studio_Key_Light", Vector((1.2, 1.4, 1.6)), 180.0, 1.0),
            ("Studio_Fill_Light", Vector((-1.2, 1.1, 0.9)), 90.0, 1.4),
            ("Studio_Rim_Light", Vector((-0.8, -1.2, 1.3)), 130.0, 1.0),
        ],
        blend_out=BLEND_DIR / "SM_FF_AetherWingHarness.blend",
        fbx_out=EQUIP_EXPORT_DIR / "SM_FF_AetherWingHarness.fbx",
        texels_per_meter=1.5,
        qa_out=QA_DIR / "QA_SM_FF_AetherWingHarness_Held.png",
    )

    # 2. Grounded Conveyor/Pickup/Icon Mesh
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_i = toolkit._get_or_create_collection("Export_Model")
    mi = sc.ensure_shop_materials()
    iparts = _assemble_aether_wings(col_i, mi)
    rot_m = Euler([math.radians(70.0), 0.0, math.radians(180.0)], "XYZ").to_matrix().to_4x4()
    for obj in iparts:
        obj.matrix_world = rot_m @ obj.matrix_world
    mp.center_xy_and_ground_z0(iparts)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in iparts for c in o.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.1), max(mx[1] - mn[1], 0.1), max(mx[2] - mn[2], 0.1))

    _check_budget("SM_FF_AetherWingHarness_Item", iparts, 4800)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherWingHarness_Item",
        parts=iparts,
        ucx_boxes=[("UCX_SM_FF_AetherWingHarness_Item_01", ucx_c, ucx_s)],
        export_col=col_i,
        mat_ucx=mi["M_FF_Brass"],
        cam_loc=Vector((0.95, -1.05, 0.82)),
        target=Vector((0.0, 0.0, 0.18)),
        lights=[
            ("Studio_Key_Light", Vector((1.4, -1.6, 2.0)), 210.0, 1.3),
            ("Studio_Fill_Light", Vector((-1.5, -1.2, 1.1)), 100.0, 1.8),
            ("Studio_Rim_Light", Vector((-0.8, 1.5, 1.6)), 150.0, 1.4),
        ],
        blend_out=BLEND_DIR / "SM_FF_AetherWingHarness_Item.blend",
        fbx_out=ITEM_EXPORT_DIR / "SM_FF_AetherWingHarness_Item.fbx",
        icon_256=ICON_DIR / "T_Icon_AetherWingHarness_256.png",
        icon_512=ICON_DIR / "T_Icon_AetherWingHarness_512.png",
        cam_lens=50.0,
        texels_per_meter=1.5,
        qa_out=QA_DIR / "QA_SM_FF_AetherWingHarness.png",
    )


def main() -> int:
    for d in (BLEND_DIR, EXPORT_DIR, EQUIP_EXPORT_DIR, ITEM_EXPORT_DIR, ICON_DIR, QA_DIR):
        d.mkdir(parents=True, exist_ok=True)
    build_runed_belt_mk4()
    build_runed_lift_mk4()
    build_heavy_steam_wain()
    build_tanker_coach()
    build_fluid_coach_depot()
    build_aether_wing_harness()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
