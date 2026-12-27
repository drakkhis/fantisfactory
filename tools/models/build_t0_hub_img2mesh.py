#!/usr/bin/env python3
"""
Blender 5.3.0 Hybrid Architecture + High-Res TRELLIS.2 img2mesh HUB Suite Builder:
  1. SM_FF_TheKeep_HUB     (Build_TradingPost_C SM_Hub_Stg_01..06, <= 25k tris)
       - Crisp architectural Medieval Tudor Guildhouse (M_FF_StoneCobble + M_FF_DressedStone +
         2K M_FF_LimePlaster + M_FF_WarmOak half-timbering + 2K M_FF_SlateShingles roof & 4 dormers +
         battered stone/brick chimney + shuttered mullioned windows + solid West wall sconce)
       - High-res TRELLIS.2 small-scale sculptures:
           * Open carved-stone West doorway portal (07_hub_stone_portal -> M_FF_HubPortal)
           * Guild Signal Brazier (03_hub_brazier -> M_FF_HubBrazier, 3,400 tris)
           * 4x Corner Iron Lamp Posts (04_hub_lantern_post -> M_FF_HubLantern, 1,150 tris each)
  2. SM_FF_HubWorkbench    (preserved, 4,200 tris open-air table)
  3. SM_FF_HubTerminal     (preserved, Charter Lectern + Astrolabe)
  4. SM_FF_HubHearthBurner (fixed floating -X flywheel -> solid spoked wheel & copper drive axle, ~7k tris)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_hub_img2mesh.py
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import build_t6_railways_img2mesh as rail  # noqa: E402
import trellis_clean_retopo as retopo  # noqa: E402

RAW_DIR = REPO_ROOT / "assets" / "packs" / "hub_img2mesh" / "raw"
TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
ARCH_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_arch"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = EXPORT_DIR / "qa"

REF_FACTORY_DIR = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
)

KEEP_LIGHTS = [
    ("Studio_Key_Light", Vector((-22.0, -25.0, 24.0)), 22000.0, 15.0),
    ("Studio_Fill_Light", Vector((20.0, -18.0, 15.0)), 9500.0, 16.0),
    ("Studio_Rim_Light", Vector((16.0, 24.0, 22.0)), 11500.0, 15.0),
]

PROP_LIGHTS = [
    ("Studio_Key_Light", Vector((-6.0, -7.0, 8.0)), 2200.0, 5.0),
    ("Studio_Fill_Light", Vector((6.0, -5.0, 5.0)), 950.0, 6.0),
    ("Studio_Rim_Light", Vector((4.0, 7.0, 7.0)), 1300.0, 5.0),
]

FLOOR_Z = 1.30
EAVE_Z = 4.75
RIDGE_Z = 8.85

PLAYER_STARTS = (
    ("PlayerStart0", (3.579, 3.931, 3.064)),
    ("PlayerStart1", (1.509, 5.791, 3.154)),
    ("PlayerStart2", (2.039, 4.171, 3.154)),
    ("PlayerStart3", (2.969, 5.801, 3.154)),
)


# ---------------------------------------------------------------------------
# Texture Packing & Arch Materials
# ---------------------------------------------------------------------------

def pack_hub_pbr_sets() -> dict[str, tuple[Path, Path, Path]]:
    """Require freshly baked 2K DX PBR sets from trellis_clean_retopo + load 2K architectural PBR sets."""
    specs = {
        "M_FF_HubPortal": "T_FF_HubPortal",
        "M_FF_HubToilet": "T_FF_HubToilet",
        "M_FF_HubWardrobe": "T_FF_HubWardrobe",
        "M_FF_HubWorkbench": "T_FF_HubWorkbench",
        "M_FF_HubBrazier": "T_FF_HubBrazier",
        "M_FF_HubLantern": "T_FF_HubLantern",
        "M_FF_HubTerminal": "T_FF_HubTerminal",
        "M_FF_HubHearth": "T_FF_HubHearth",
    }
    resolved: dict[str, tuple[Path, Path, Path]] = {}
    for mat_name, tex_prefix in specs.items():
        bc_out = TEX_OUT_DIR / f"{tex_prefix}_BaseColor.png"
        nx_out = TEX_OUT_DIR / f"{tex_prefix}_NormalDX.png"
        orm_out = TEX_OUT_DIR / f"{tex_prefix}_ORM.png"
        for p in (bc_out, nx_out, orm_out):
            if not p.exists():
                raise FileNotFoundError(
                    f"Missing baked 2K DX PBR map {p}. Run tools/models/trellis_clean_retopo.py (--gpu-retopo and --bake-all) first."
                )
        resolved[mat_name] = (bc_out, nx_out, orm_out)

    for mat_name, prefix in (
        ("M_FF_LimePlaster", "T_FF_LimePlaster"),
        ("M_FF_SlateShingles", "T_FF_SlateShingles"),
    ):
        bc_p = ARCH_TEX_DIR / f"{prefix}_BaseColor.png"
        nx_p = ARCH_TEX_DIR / f"{prefix}_NormalDX.png"
        orm_p = ARCH_TEX_DIR / f"{prefix}_ORM.png"
        for p in (bc_p, nx_p, orm_p):
            if not p.exists():
                raise FileNotFoundError(f"Missing architectural texture {p}. Run tools/models/generate_hub_arch_textures.py first.")
        resolved[mat_name] = (bc_p, nx_p, orm_p)
    return resolved


# ---------------------------------------------------------------------------
# Scene & UV-Safe Geometry Helpers
# ---------------------------------------------------------------------------

def _open_hub_scene(
    pbr_sets: dict[str, tuple[Path, Path, Path]],
    lights: list[tuple[str, Vector, float, float]],
    target: Vector,
) -> tuple[bpy.types.Collection, bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    rig_col = toolkit._get_or_create_collection("Studio_Icon_Rig")
    ref_col.hide_viewport = True
    ref_col.hide_render = True

    mats = mp.ensure_t2_materials()
    for mat_name, (bc, nx, orm) in pbr_sets.items():
        mats[mat_name] = toolkit._build_pbr_material_from_paths(mat_name, bc, nx, orm)

    scene = bpy.context.scene
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "AgX"

    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is None:
            ld = bpy.data.lights.new(lname, type="AREA")
            lo = bpy.data.objects.new(lname, ld)
            toolkit._link_exclusively(lo, rig_col)
        lo.location = loc
        lo.data.energy = energy
        lo.data.size = lsize
        toolkit._point_at(lo, target)

    return export_col, ref_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    smooth: bool = True,
    segs: int = 1,
    texels_per_meter: float = 0.34,
) -> bpy.types.Object:
    """Create procedural part with clean UVMap so joining with img2mesh preserves UV0."""
    obj = mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        smooth=smooth,
        bevel_segments=segs if bevel > 0.0 else 0,
        sharp_angle_deg=42.0,
    )
    if len(obj.data.uv_layers) == 0:
        mp.apply_box_uv(obj.data, texels_per_meter=texels_per_meter, strip_tag=False)
    obj.data.uv_layers[0].name = "UVMap"
    return obj


def _apply_slate_slope_uv(
    obj: bpy.types.Object,
    ridge_axis: str = "Y",
    slope_deg: float = 41.0,
    texels_per_meter: float = 0.42,
) -> None:
    """
    Map horizontal shingle courses cleanly parallel to eaves with drip shadows pointing DOWN-slope.
    T_FF_SlateShingles has U=horizontal across course, V decreasing downward toward drip edge.
    """
    sin_a = max(math.sin(math.radians(abs(slope_deg))), 0.25)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            horiz = co.y if ridge_axis.upper() == "Y" else co.x
            u = horiz * texels_per_meter
            v = (co.z / sin_a) * texels_per_meter
            lp[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _make_marker(
    ref_col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    rgba: tuple[float, float, float, float],
    shape: str = "box",
) -> bpy.types.Object:
    mat_name = f"Mat_Marker_{name}"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Emission Color"].default_value = rgba
    bsdf.inputs["Emission Strength"].default_value = 2.5
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = rgba[3]
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if shape == "cyl":
        bm = mp.bm_cylinder(loc, size[0], size[1], 14, "Z")
    else:
        bm = mp.bm_box(loc, size)
    obj = mp.create_part(name, bm, mat, ref_col, bevel_width=0.0, smooth=False)
    obj.hide_render = True
    return obj


def _finalize_hub_hero(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    blend_out: Path,
    fbx_out: Path,
    cam_lens: float,
    poly_budget: int,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    qa_out: Path | None = None,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    ghost_obj: bpy.types.Object | None = None,
    extra_context_objs: list[bpy.types.Object] | None = None,
    ucx_custom: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    """Join parts preserving UVMap (UV0), create Lightmap UV1, add UCX/sockets, export & QA."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        if len(o.data.uv_layers) == 0:
            mp.apply_box_uv(o.data, texels_per_meter=0.35, strip_tag=False)
        o.data.uv_layers[0].name = "UVMap"
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    hero.data.transform(hero.matrix_world)
    hero.matrix_world = Matrix.Identity(4)

    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(f"[{mesh_name}] Joined tris={tris} (budget {poly_budget})", flush=True)
    if tris > poly_budget:
        raise RuntimeError(f"{mesh_name} exceeded poly budget: {tris} > {poly_budget}")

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

    for ucx_name, center, size in ucx_boxes:
        ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_ucx, export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True
    if ucx_custom:
        for ucx_name, ucx_bm in ucx_custom:
            ucx = mp.create_part(ucx_name, ucx_bm, mat_ucx, export_col, bevel_width=0.0, smooth=False)
            ucx.display_type = "WIRE"
            ucx.hide_render = True

    if sockets:
        mp.add_socket_empties(export_col, sockets)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    bmin, bmax = rail._bounds(hero)
    ext = bmax - bmin
    open_be = retopo.audit_opaque_boundary_edges(hero)
    if open_be != 0:
        raise RuntimeError(f"{mesh_name} failed topology gate: {open_be} open opaque boundary edges")
    print(
        f"[OK] {mesh_name}: tris={tris}, be={open_be}, size=({ext.x:.2f} x {ext.y:.2f} x {ext.z:.2f}) m, "
        f"min=({bmin.x:.2f},{bmin.y:.2f},{bmin.z:.2f}), max=({bmax.x:.2f},{bmax.y:.2f},{bmax.z:.2f}), "
        f"mats={[m.name for m in hero.data.materials]}, uvs={[u.name for u in hero.data.uv_layers]}",
        flush=True,
    )

    ghost_name = ghost_obj.name if ghost_obj is not None else None
    extra_names = [eo.name for eo in extra_context_objs] if extra_context_objs else None

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    if toolkit.cmd_validate_export(blend_out, fbx_out) != 0:
        raise RuntimeError(f"FBX export validation failed for {mesh_name}")

    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)

    if qa_out is not None:
        rail._render_4panel_with_overlay(
            blend_out, qa_out, cam_loc, target, cam_lens, ghost_name=ghost_name, extra_names=extra_names
        )


# ---------------------------------------------------------------------------
# 1. SM_FF_HubTerminal, SM_FF_HubWorkbench & SM_FF_HubHearthBurner
# ---------------------------------------------------------------------------

def build_hub_terminal(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    target = Vector((0.0, -0.56, 2.19))
    export_col, ref_col, mats = _open_hub_scene(pbr_sets, PROP_LIGHTS, target)
    ghost, _ = rail._attach_vanilla_ghost(
        REF_FACTORY_DIR / "TradingPost" / "Mesh" / "HubTerminalStage1and2_static.glb",
        ref_col,
        "Vanilla_HubTerminal",
        ensure_x_long=False,
    )
    m_porch = _make_marker(ref_col, "Marker_PorchPlane", (0.0, -0.56, 1.335), (1.80, 1.40, 0.03), (0.2, 0.85, 1.0, 0.75))

    term = retopo.load_clean_retopo_mesh("05_hub_terminal_trellis2", "Terminal_Hero", export_col)
    rail._assign_single_material(term, mats["M_FF_HubTerminal"])
    bmin, bmax = rail._bounds(term)
    ext = bmax - bmin
    term.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), -bmin.z)))
    term.data.transform(Matrix.Diagonal((1.16 / max(ext.x, 1e-4), 0.84 / max(ext.y, 1e-4), 1.70 / max(ext.z, 1e-4), 1.0)))
    term.data.transform(Matrix.Translation((0.0, -0.56, 1.34)))
    term.data.update()

    ucx = [("UCX_SM_FF_HubTerminal_01", (0.0, -0.56, 2.19), (1.20, 0.88, 1.70))]
    _finalize_hub_hero(
        mesh_name="SM_FF_HubTerminal",
        parts=[term],
        ucx_boxes=ucx,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((-2.6, -3.4, 3.1)),
        target=target,
        lights=PROP_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubTerminal.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubTerminal.fbx",
        cam_lens=46.0,
        poly_budget=5000,
        qa_out=QA_DIR / "QA_SM_FF_HubTerminal.png",
        ghost_obj=ghost,
        extra_context_objs=[m_porch],
    )


def build_hub_workbench(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    target = Vector((0.0, 0.05, 0.57))
    export_col, ref_col, mats = _open_hub_scene(pbr_sets, PROP_LIGHTS, target)
    ghost, _ = rail._attach_vanilla_ghost(
        REF_FACTORY_DIR / "WorkBench" / "Mesh" / "WorkbenchIntegrated_static_LOD0.glb",
        ref_col,
        "Vanilla_WorkbenchIntegrated",
        ensure_x_long=False,
    )
    m_deck = _make_marker(ref_col, "Marker_CourtyardDeck", (0.0, 0.0, -0.09), (3.40, 2.20, 0.04), (0.2, 0.85, 1.0, 0.75))

    wb = retopo.load_clean_retopo_mesh("02_hub_workbench_trellis2", "Workbench_Hero", export_col)
    rail._assign_single_material(wb, mats["M_FF_HubWorkbench"])
    wb.data.transform(Matrix.Rotation(math.radians(-90.0), 4, "Z"))
    bmin, bmax = rail._bounds(wb)
    ext = bmax - bmin
    wb.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), -bmin.z)))
    wb.data.transform(Matrix.Diagonal((2.20 / max(ext.x, 1e-4), 1.20 / max(ext.y, 1e-4), 1.28 / max(ext.z, 1e-4), 1.0)))
    wb.data.transform(Matrix.Translation((0.0, 0.05, -0.07)))
    wb.data.update()

    ucx = [("UCX_SM_FF_HubWorkbench_Body", (0.0, 0.05, 0.57), (2.22, 1.24, 1.28))]
    _finalize_hub_hero(
        mesh_name="SM_FF_HubWorkbench",
        parts=[wb],
        ucx_boxes=ucx,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((-3.2, -3.5, 2.4)),
        target=target,
        lights=PROP_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubWorkbench.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubWorkbench.fbx",
        cam_lens=44.0,
        poly_budget=5000,
        qa_out=QA_DIR / "QA_SM_FF_HubWorkbench.png",
        ghost_obj=ghost,
        extra_context_objs=[m_deck],
    )


def build_hub_hearth_burner(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    target = Vector((0.0, 0.0, 2.00))
    export_col, ref_col, mats = _open_hub_scene(pbr_sets, PROP_LIGHTS, target)
    ghost, _ = rail._attach_vanilla_ghost(
        REF_FACTORY_DIR / "TradingPost" / "Mesh" / "HubBiomass_static_LOD0.glb",
        ref_col,
        "Vanilla_HubBiomass",
        ensure_x_long=False,
    )

    stove = retopo.load_clean_retopo_mesh("06_hub_hearth_burner_trellis2", "Hearth_Hero", export_col)
    rail._assign_single_material(stove, mats["M_FF_HubHearth"])

    bmin, bmax = rail._bounds(stove)
    ext = bmax - bmin
    sx = 3.00 / max(ext.x, 1e-4)
    sy = 2.44 / max(ext.y, 1e-4)
    sz = 4.19 / max(ext.z, 1e-4)
    stove.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), -bmin.z)))
    stove.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
    stove.data.transform(Matrix.Translation((0.0, 0.0, -0.04)))
    stove.data.update()

    # Assert outer front (-Y) and back (+Y) stove body walls (excluding +X open log basket) remain outward-facing
    bm_chk = bmesh.new()
    bm_chk.from_mesh(stove.data)
    back_f = [
        f for f in bm_chk.faces
        if abs(f.calc_center_median().x) < 0.7 and 1.2 < f.calc_center_median().z < 2.2 and f.calc_center_median().y > 0.80
    ]
    front_f = [
        f for f in bm_chk.faces
        if abs(f.calc_center_median().x) < 0.7 and 1.2 < f.calc_center_median().z < 2.2 and f.calc_center_median().y < -0.75
    ]
    bm_chk.normal_update()
    back_ratio = sum(1 for f in back_f if f.normal.y > 0.0) / max(len(back_f), 1)
    front_ratio = sum(1 for f in front_f if f.normal.y < 0.0) / max(len(front_f), 1)
    bm_chk.free()
    assert back_ratio >= 0.75 and front_ratio >= 0.75, (
        f"SM_FF_HubHearthBurner outward normal ratio too low: back={back_ratio:.2%}, front={front_ratio:.2%}"
    )

    parts: list[bpy.types.Object] = [stove]

    # Solid, crisp wrought-iron 6-spoke flywheel & copper drive axle firmly anchored into -X stove wall!
    parts.append(
        _p(
            "HubFlywheel",
            mp.bm_spoked_wheel((-1.20, 0.0, 1.50), "X", outer_r=0.44, rim_w=0.10, hub_r=0.11, spoke_count=6, spoke_r=0.04, segs=18),
            mats["M_FF_WroughtIron"],
            export_col,
            bevel=0.0,
            smooth=True,
        )
    )
    parts.append(
        _p(
            "HubFlywheelAxle",
            mp.bm_cylinder((-1.04, 0.0, 1.50), 0.072, 0.50, 12, "X"),
            mats["M_FF_Copper"],
            export_col,
            bevel=0.004,
            smooth=True,
        )
    )
    parts.append(
        _p(
            "HubFlywheelFlange",
            mp.bm_cylinder((-0.94, 0.0, 1.50), 0.14, 0.08, 14, "X"),
            mats["M_FF_WroughtIron"],
            export_col,
            bevel=0.005,
            smooth=True,
        )
    )

    # Exact PowerConnection insulator at Blender (-0.348, +0.755, +3.750)
    pm_x, pm_y, pm_z = -0.348, 0.755, 3.750
    parts.append(_p("HubPowerPost", mp.bm_box((pm_x, pm_y, 2.98), (0.12, 0.12, 1.44)), mats["M_FF_WarmOak"], export_col, bevel=0.01))
    parts.append(_p("HubPowerTie", mp.bm_beam((-0.05, 0.18, 3.40), (pm_x, pm_y, 3.55), 0.11, 0.11), mats["M_FF_WroughtIron"], export_col, bevel=0.008))
    parts.append(_p("HubPowerRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.19, 0.12, 0.12, 16, "Z"), mats["M_FF_WroughtIron"], export_col, bevel=0.006))
    parts.append(_p("HubPowerCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.085, 0.22, 12, "Z"), mats["M_FF_Copper"], export_col, bevel=0.005))

    # Exact ProductionIndicator bracket at Blender (+1.20, +1.45, +2.55)
    parts.append(_p("HubIndArm", mp.bm_beam((0.92, 0.92, 2.38), (1.20, 1.45, 2.52), 0.12, 0.10), mats["M_FF_WroughtIron"], export_col, bevel=0.006))
    parts.append(_p("HubIndMount", mp.bm_box((1.20, 1.45, 2.55), (0.30, 0.30, 0.10)), mats["M_FF_WroughtIron"], export_col, bevel=0.006))
    parts.append(_p("HubIndCollar", mp.bm_box((1.20, 1.45, 2.60), (0.20, 0.20, 0.05)), mats["M_FF_Copper"], export_col, bevel=0.004))

    # Glowing ember core recessed strictly behind firebox arch grate (-Y)
    parts.append(_p("HubEmberCore", mp.bm_box((-0.12, -0.52, 1.15), (0.44, 0.14, 0.24)), mats["M_FF_EmberGlow"], export_col, bevel=0.01))

    m_pwr = _make_marker(ref_col, "Marker_Power", (pm_x, pm_y, pm_z), (0.14, 0.22, 0.22), (0.15, 0.95, 0.25, 0.85), shape="cyl")
    m_ind = _make_marker(ref_col, "Marker_Indicator", (1.20, 1.45, 2.75), (0.25, 0.25, 0.45), (1.0, 0.85, 0.1, 0.85))
    m_vfx = _make_marker(ref_col, "Marker_ChimneyVFX", (0.0, 0.0, 4.18), (0.20, 0.20, 0.40), (1.0, 0.3, 0.1, 0.85))

    ucx = [
        ("UCX_SM_FF_HubHearthBurner_Body", (0.0, 0.0, 1.24), (2.98, 2.40, 2.56)),
        ("UCX_SM_FF_HubHearthBurner_Chimney", (0.0, 0.0, 3.30), (1.20, 1.20, 1.70)),
    ]
    _finalize_hub_hero(
        mesh_name="SM_FF_HubHearthBurner",
        parts=parts,
        ucx_boxes=ucx,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((-6.5, -7.8, 5.2)),
        target=target,
        lights=PROP_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubHearthBurner.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubHearthBurner.fbx",
        cam_lens=44.0,
        poly_budget=12000,
        qa_out=QA_DIR / "QA_SM_FF_HubHearthBurner.png",
        ghost_obj=ghost,
        extra_context_objs=[m_pwr, m_ind, m_vfx],
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_TheKeep_HUB (Crisp Architectural Tudor Keep + TRELLIS.2 Portal/Brazier/Lamps)
# ---------------------------------------------------------------------------

def _aabb_intersects(
    a_min: tuple[float, float, float],
    a_max: tuple[float, float, float],
    b_min: tuple[float, float, float],
    b_max: tuple[float, float, float],
    tol: float = 1e-4,
) -> bool:
    return (
        a_max[0] > b_min[0] + tol
        and a_min[0] < b_max[0] - tol
        and a_max[1] > b_min[1] + tol
        and a_min[1] < b_max[1] - tol
        and a_max[2] > b_min[2] + tol
        and a_min[2] < b_max[2] - tol
    )


def _ucx_bounds(center: tuple[float, float, float], size: tuple[float, float, float]):
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    return (cx - hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz + hz)


def _bm_gable_prism(
    y_center: float,
    x_center: float,
    span_x: float,
    eave_z: float,
    ridge_z: float,
    thick_y: float,
) -> bmesh.types.BMesh:
    """Create a 6-vertex triangular convex gable prism oriented along X."""
    hx = span_x * 0.5
    hy = thick_y * 0.5
    bm = bmesh.new()
    v = [
        bm.verts.new((x_center - hx, y_center - hy, eave_z)),
        bm.verts.new((x_center + hx, y_center - hy, eave_z)),
        bm.verts.new((x_center, y_center - hy, ridge_z)),
        bm.verts.new((x_center - hx, y_center + hy, eave_z)),
        bm.verts.new((x_center + hx, y_center + hy, eave_z)),
        bm.verts.new((x_center, y_center + hy, ridge_z)),
    ]
    bm.faces.new((v[0], v[1], v[2]))
    bm.faces.new((v[3], v[5], v[4]))
    bm.faces.new((v[0], v[3], v[4], v[1]))
    bm.faces.new((v[0], v[2], v[5], v[3]))
    bm.faces.new((v[1], v[4], v[5], v[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _validate_clearances(
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    mesh_name: str = "SM_FF_TheKeep_HUB",
    ucx_custom: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    """Assert single-token UCX names, unobstructed PlayerStart0..3 capsules, open doorway, and station clearances."""
    prefix = f"UCX_{mesh_name}_"
    parsed = []
    for name, center, size in ucx_boxes:
        assert name.startswith(prefix), f"Bad UCX prefix on '{name}'"
        suffix = name[len(prefix):]
        assert suffix and "_" not in suffix, f"Extra underscore in UCX suffix '{name}' (UE5 drops multi-token UCX!)"
        parsed.append((name, *_ucx_bounds(center, size)))
    for name, bm in (ucx_custom or []):
        assert name.startswith(prefix), f"Bad UCX prefix on '{name}'"
        suffix = name[len(prefix):]
        assert suffix and "_" not in suffix, f"Extra underscore in UCX suffix '{name}' (UE5 drops multi-token UCX!)"
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        parsed.append((name, (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))))

    floor_entry = [b for b in parsed if b[0] == f"{prefix}LodgeFloor"]
    assert len(floor_entry) == 1, "Missing LodgeFloor UCX hull"
    _, fl_min, fl_max = floor_entry[0]
    assert abs(fl_max[2] - FLOOR_Z) < 1e-4, f"Expected LodgeFloor top at Z={FLOOR_Z}, got {fl_max[2]}"

    for pname, (px, py, pz) in PLAYER_STARTS:
        assert fl_min[0] + 0.45 <= px <= fl_max[0] - 0.45 and fl_min[1] + 0.45 <= py <= fl_max[1] - 0.45, (
            f"{pname} ({px},{py}) outside LodgeFloor [{fl_min}..{fl_max}]"
        )
        cap_min = (px - 0.45, py - 0.45, FLOOR_Z + 0.02)
        cap_max = (px + 0.45, py + 0.45, 3.30)
        for uname, umin, umax in parsed:
            if _aabb_intersects(cap_min, cap_max, umin, umax):
                raise AssertionError(f"{pname} spawn capsule intersects {uname} [{umin}..{umax}]")
        assert pz - 2.50 <= FLOOR_Z <= pz, f"{pname} Z={pz} out of 2.50m ground search range for floor Z={FLOOR_Z}"

    # Centered West carved stone archway walkthrough clear volume (Y in [4.25, 5.75], Z in [1.32, 3.55])
    door_min = (-5.20, 4.25, FLOOR_Z + 0.02)
    door_max = (-3.50, 5.75, 3.55)
    for uname, umin, umax in parsed:
        if _aabb_intersects(door_min, door_max, umin, umax):
            raise AssertionError(f"West doorway volume intersects {uname} [{umin}..{umax}]")

    stations = [
        ("CharacterCustomizationLocation", (0.385 - 0.40, 7.42, FLOOR_Z + 0.05), (0.385 + 0.40, 7.97, 3.20)),
        ("CalendarLocation_Front", (1.45, -0.25, 2.08), (2.95, 0.03, 2.92)),
        ("MiniGameLocation", (-3.335 - 0.35, 2.181 - 0.35, 2.15), (-3.335 + 0.35, 2.181 + 0.35, 3.20)),
        ("Potty", (3.800 - 0.35, 1.000 - 0.35, 1.68), (3.800 + 0.35, 1.000 + 0.35, 2.80)),
    ]
    for sname, smin, smax in stations:
        for uname, umin, umax in parsed:
            if _aabb_intersects(smin, smax, umin, umax):
                raise AssertionError(f"{sname} overlaps {uname} [{umin}..{umax}]")


def _add_upgraded_platforms(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    stage: int = 6,
) -> None:
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    cobble = mats["M_FF_StoneCobble"]
    dressed = mats["M_FF_DressedStone"]
    slate = mats["M_FF_SlateShingles"]

    # A) Courtyard Flagstone Terrace (Z_top = 0.38m) — present from Stage 1
    parts.append(_p("CourtStoneSkirt", mp.bm_box((-0.30, -7.65, 0.14), (11.60, 10.40, 0.28)), cobble, col, bevel=0.03))
    parts.append(_p("CourtFlagTop", mp.bm_box((-0.30, -7.65, 0.33), (11.30, 10.10, 0.10)), dressed, col, bevel=0.02))
    parts.append(_p("CourtEdgeTrimF", mp.bm_box((-0.30, -12.76, 0.34), (9.20, 0.12, 0.14)), oak, col, bevel=0.01))

    # Integrated SW & SE Courtyard Corner Stone Piers (enclose foot_04 & foot_03 from Stage 1)
    for tag_p, px_p, py_p in (("SW", -5.45, -12.20), ("SE", 4.85, -12.20)):
        parts.append(_p(f"CourtCornerPierBase_{tag_p}", mp.bm_box((px_p, py_p, 0.48), (1.18, 1.18, 0.96)), cobble, col, bevel=0.025))
        parts.append(_p(f"CourtCornerPierCap_{tag_p}", mp.bm_box((px_p, py_p, 1.02), (1.28, 1.28, 0.12)), dressed, col, bevel=0.015))

    if stage >= 2:
        # Sleek Low Courtyard Stone Curbing (Z = 0.38..0.84m, terminating cleanly before SW/SE corner piers)
        for sx in (-1.0, 1.0):
            cx_s = -3.20 if sx < 0 else 2.60
            parts.append(_p(f"CourtCurbFrontBase_{sx}", mp.bm_box((cx_s, -12.45, 0.56), (3.26, 0.38, 0.36)), cobble, col, bevel=0.02))
            parts.append(_p(f"CourtCurbFrontCap_{sx}", mp.bm_box((cx_s, -12.45, 0.79), (3.30, 0.46, 0.10)), dressed, col, bevel=0.015))
            px_side = -5.45 if sx < 0 else 4.85
            parts.append(_p(f"CourtCurbSideBase_{sx}", mp.bm_box((px_side, -10.10, 0.56), (0.38, 2.96, 0.36)), cobble, col, bevel=0.02))
            parts.append(_p(f"CourtCurbSideCap_{sx}", mp.bm_box((px_side, -10.10, 0.79), (0.46, 3.00, 0.10)), dressed, col, bevel=0.015))

    # B) Front Porch Deck (Z_top = 0.68m) + West Porch Apron — present from Stage 1
    parts.append(_p("PorchStoneSkirt", mp.bm_box((-0.35, -1.25, 0.29), (11.40, 2.54, 0.58)), cobble, col, bevel=0.03))
    parts.append(_p("PorchPlankDeck", mp.bm_box((-0.35, -1.24, 0.63), (11.20, 2.50, 0.10)), planks, col, bevel=0.02))
    parts.append(_p("WestPorchStoneSkirt", mp.bm_box((-6.77, -1.39, 0.275), (1.56, 2.34, 0.55)), cobble, col, bevel=0.03))
    parts.append(_p("WestPorchPlankDeck", mp.bm_box((-6.735, -1.37, 0.60), (1.63, 2.24, 0.10)), planks, col, bevel=0.02))

    for sx_step in (-2.05, 3.15):
        parts.append(_p(f"PorchStep_{sx_step:.1f}", mp.bm_box((sx_step, -2.62, 0.46), (2.20, 0.44, 0.16)), oak, col, bevel=0.012))
    parts.append(_p("CourtFrontEntryStep", mp.bm_box((-0.30, -12.82, 0.10), (2.50, 0.48, 0.20)), dressed, col, bevel=0.015))

    if stage >= 3:
        # Sheltering Slate-Shingled Front Porch Awning framing Terminal & Solstice Calendar cleanly
        awning = _p("PorchAwningSlate", mp.bm_box((1.00, -0.82, 3.56), (5.30, 1.88, 0.14), (20.0, 0.0, 0.0)), slate, col, bevel=0.012)
        _apply_slate_slope_uv(awning, ridge_axis="X", slope_deg=20.0, texels_per_meter=0.42)
        parts.append(awning)
        parts.append(_p("PorchAwningBeam", mp.bm_box((1.00, -1.66, 3.22), (5.26, 0.18, 0.20)), oak, col, bevel=0.012))
        for px_p in (-1.45, 3.45):
            parts.append(_p(f"PorchPost_{px_p:.1f}", mp.bm_box((px_p, -1.66, 1.97), (0.24, 0.24, 2.34)), oak, col, bevel=0.015))
            parts.append(_p(f"PorchPostBase_{px_p:.1f}", mp.bm_box((px_p, -1.66, 0.78), (0.34, 0.34, 0.20)), dressed, col, bevel=0.012))

    # C) Raised West Veranda Deck (Z_top = 1.30m) + 4-step Staircase — present from Stage 1
    parts.append(_p("WestLodgeApron", mp.bm_box((-6.10, 5.00, 0.59), (3.10, 7.70, 1.18)), cobble, col, bevel=0.03))
    parts.append(_p("WestLodgeDeck", mp.bm_box((-6.08, 5.00, 1.24), (3.06, 7.66, 0.12)), planks, col, bevel=0.02))
    step_specs = [("WestStair1", -0.07, 0.42, 0.84), ("WestStair2", 0.28, 0.50, 1.00), ("WestStair3", 0.63, 0.575, 1.15), ("WestStair4", 0.98, 0.65, 1.30)]
    for sname, sy, sz_c, sz_h in step_specs:
        parts.append(_p(f"{sname}_Stone", mp.bm_box((-6.02, sy, sz_c - 0.05), (2.82, 0.36, sz_h - 0.10)), cobble, col, bevel=0.015))
        parts.append(_p(f"{sname}_Tread", mp.bm_box((-6.02, sy, sz_h - 0.05), (2.88, 0.38, 0.10)), oak, col, bevel=0.01))

    if stage >= 2:
        parts.append(_p("WestStairStringer", mp.bm_beam((-7.52, -0.22, 0.84), (-7.52, 1.15, 1.45), 0.12, 0.24), oak, col, bevel=0.01))
        parts.append(_p("WestRailTop", mp.bm_box((-7.52, 5.00, 2.22), (0.16, 7.56, 0.10)), oak, col, bevel=0.01))
        parts.append(_p("WestRailMid", mp.bm_box((-7.52, 5.00, 1.76), (0.05, 7.46, 0.08)), oak, col, bevel=0.008))
        for k in range(11):
            py = 1.30 + k * 0.74
            is_main = k in (0, 5, 10)
            w = 0.22 if is_main else 0.10
            h = 1.02 if is_main else 0.87
            parts.append(_p(f"WestRailPost_{k}", mp.bm_box((-7.52, py, 1.30 + h * 0.5), (w, w, h)), oak, col, bevel=0.008 if is_main else 0.0))

        # D) Rear Generator Hearth Deck (Z_top = 0.88m) & North Transition Step + Rear Ground Access Steps
        parts.append(_p("GenDeckStoneBase", mp.bm_box((-0.20, 10.82, 0.39), (10.50, 4.30, 0.78)), cobble, col, bevel=0.03))
        parts.append(_p("GenDeckFlagTop", mp.bm_box((-0.20, 10.82, 0.83), (10.20, 4.10, 0.10)), dressed, col, bevel=0.02))
        parts.append(_p("WestGenApronStone", mp.bm_box((-6.465, 9.765, 0.39), (2.03, 1.07, 0.78)), cobble, col, bevel=0.025))
        parts.append(_p("WestGenApronTop", mp.bm_box((-6.38, 9.76, 0.83), (2.16, 1.04, 0.10)), dressed, col, bevel=0.015))
        parts.append(_p("WestNorthStepStone", mp.bm_box((-6.18, 9.13, 0.49), (2.52, 0.44, 0.98)), cobble, col, bevel=0.015))
        parts.append(_p("WestNorthStepTread", mp.bm_box((-6.18, 9.13, 1.04), (2.58, 0.46, 0.10)), oak, col, bevel=0.01))
        parts.append(_p("RearGroundStep1_Stone", mp.bm_box((-6.18, 10.46, 0.24), (2.34, 0.40, 0.48)), cobble, col, bevel=0.012))
        parts.append(_p("RearGroundStep1", mp.bm_box((-6.18, 10.46, 0.53), (2.40, 0.42, 0.10)), oak, col, bevel=0.012))
        parts.append(_p("RearGroundStep2_Stone", mp.bm_box((-6.18, 10.86, 0.10), (2.34, 0.40, 0.20)), cobble, col, bevel=0.012))
        parts.append(_p("RearGroundStep2", mp.bm_box((-6.18, 10.86, 0.25), (2.40, 0.42, 0.10)), oak, col, bevel=0.012))

        parts.append(_p("GenRearParapet", mp.bm_box((-0.20, 12.74, 1.24), (10.20, 0.36, 0.72)), dressed, col, bevel=0.02))
        parts.append(_p("GenSideParapet_E", mp.bm_box((4.75, 10.725, 1.24), (0.36, 3.65, 0.72)), dressed, col, bevel=0.02))
        parts.append(_p("GenSideParapet_W", mp.bm_box((-5.15, 11.20, 1.24), (0.36, 2.70, 0.72)), dressed, col, bevel=0.02))

    # E) Grounded Side Entry Stairs seated cleanly into courtyard skirt below Z=0.28m — present from Stage 1
    parts.append(_p("WestSideStair0_Stone", mp.bm_box((-6.305, -5.40, 0.075), (0.51, 3.14, 0.15)), cobble, col, bevel=0.0))
    parts.append(_p("WestSideStair_0", mp.bm_box((-6.32, -5.40, 0.195), (0.50, 3.20, 0.09)), oak, col, bevel=0.0))
    parts.append(_p("WestSideStair_1", mp.bm_box((-6.80, -5.40, 0.055), (0.52, 3.20, 0.11)), oak, col, bevel=0.0))
    parts.append(_p("EastSideStair0_Stone", mp.bm_box((5.705, -5.40, 0.075), (0.51, 3.14, 0.15)), cobble, col, bevel=0.0))
    parts.append(_p("EastSideStair_0", mp.bm_box((5.72, -5.40, 0.195), (0.50, 3.20, 0.09)), oak, col, bevel=0.0))
    parts.append(_p("EastSideStair_1", mp.bm_box((6.20, -5.40, 0.055), (0.52, 3.20, 0.11)), oak, col, bevel=0.0))


def _add_tudor_wall_segment(
    parts: list[bpy.types.Object],
    prefix: str,
    center_xy: tuple[float, float],
    span_xy: tuple[float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    stud_coords: list[float] | None = None,
    axis: str = "X",
    stage: int = 6,
) -> None:
    """Build crisp multi-material wall: cobble dado + dressed water-table belt + LimePlaster outside + TimberPlanks inside + proud oak framing."""
    cobble = mats["M_FF_StoneCobble"]
    dressed = mats["M_FF_DressedStone"]
    plaster = mats["M_FF_LimePlaster"]
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]

    cx, cy = center_xy
    sx, sy = span_xy
    # Lower cobble masonry dado (Z = 0.0..1.94m) + proud beveled water-table stone sill
    parts.append(_p(f"{prefix}_Dado", mp.bm_box((cx, cy, 0.97), (sx, sy, 1.94)), cobble, col, bevel=0.02))
    if axis == "X":
        parts.append(_p(f"{prefix}_WaterTable", mp.bm_box((cx, cy, 1.98), (sx - 0.16, sy + 0.06, 0.14)), dressed, col, bevel=0.015))
    else:
        parts.append(_p(f"{prefix}_WaterTable", mp.bm_box((cx, cy, 1.98), (sx + 0.06, sy - 0.06, 0.14)), dressed, col, bevel=0.015))
    if stage < 3:
        return
    # Upper wall: hierarchical >=2.5cm thickness & staggered end caps so zero coplanar/near-coplanar overlap!
    if axis == "X":
        parts.append(_p(f"{prefix}_Plaster", mp.bm_box((cx, cy, 3.34), (sx - 0.08, sy - 0.10, 2.68)), plaster, col, bevel=0.012, texels_per_meter=0.35))
        in_y = cy + (0.14 if cy < 4.4 else -0.14)
        parts.append(_p(f"{prefix}_InnerPlank", mp.bm_box((cx, in_y, 3.31), (sx - 0.24, 0.08, 2.38)), planks, col, bevel=0.0))
        parts.append(_p(f"{prefix}_MidRail", mp.bm_box((cx, cy, 3.10), (sx - 0.28, sy + 0.07, 0.14)), oak, col, bevel=0.012))
        parts.append(_p(f"{prefix}_EavePlate", mp.bm_box((cx, cy, EAVE_Z - 0.08), (sx - 0.20, sy + 0.12, 0.22)), oak, col, bevel=0.015))
    else:
        parts.append(_p(f"{prefix}_Plaster", mp.bm_box((cx, cy, 3.34), (sx - 0.10, sy - 0.02, 2.68)), plaster, col, bevel=0.012, texels_per_meter=0.35))
        in_x = cx + (0.14 if cx < 0.0 else -0.14)
        parts.append(_p(f"{prefix}_InnerPlank", mp.bm_box((in_x, cy, 3.31), (0.08, sy - 0.12, 2.38)), planks, col, bevel=0.0))
        parts.append(_p(f"{prefix}_MidRail", mp.bm_box((cx, cy, 3.10), (sx + 0.07, sy - 0.08, 0.14)), oak, col, bevel=0.012))
        parts.append(_p(f"{prefix}_EavePlate", mp.bm_box((cx, cy, EAVE_Z - 0.08), (sx + 0.12, sy + 0.04, 0.22)), oak, col, bevel=0.015))

    for idx_s, sc in enumerate(stud_coords or []):
        if axis == "X":
            parts.append(_p(f"{prefix}_Stud_{idx_s}", mp.bm_box((sc, cy, 3.305), (0.20, sy + 0.02, 2.51)), oak, col, bevel=0.012))
        else:
            parts.append(_p(f"{prefix}_Stud_{idx_s}", mp.bm_box((cx, sc, 3.305), (sx + 0.02, 0.20, 2.51)), oak, col, bevel=0.012))


def _add_tudor_gable(
    parts: list[bpy.types.Object],
    prefix: str,
    y_center: float,
    x_center: float,
    span_x: float,
    eave_z: float,
    ridge_z: float,
    thick_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Create crisp triangular LimePlaster gable infill + hierarchical >=2.5cm proud oak Tudor framing."""
    plaster = mats["M_FF_LimePlaster"]
    oak = mats["M_FF_WarmOak"]
    hy = thick_y * 0.5

    bm = _bm_gable_prism(y_center, x_center, span_x, eave_z, ridge_z, thick_y)
    parts.append(_p(f"{prefix}_Infill", bm, plaster, col, bevel=0.0, smooth=False, texels_per_meter=0.35))

    # Hierarchical oak Tudor gable framing (Tie=0.24 > King=0.19 > Collar=0.14 = SideStud=0.14 > VStrut=0.09)
    sign_y = -1.0 if y_center < 4.4 else 1.0
    fy = y_center + sign_y * (hy + 0.03)
    parts.append(_p(f"{prefix}_Tie", mp.bm_box((x_center, fy, eave_z + 0.04), (span_x + 0.14, 0.24, 0.22)), oak, col, bevel=0.012))
    king_h = (ridge_z - eave_z) - 0.22
    parts.append(_p(f"{prefix}_King", mp.bm_box((x_center, fy, eave_z + 0.14 + king_h * 0.5), (0.24, 0.19, king_h)), oak, col, bevel=0.012))
    parts.append(_p(f"{prefix}_Collar", mp.bm_box((x_center, fy, eave_z + 2.15), (span_x * 0.44, 0.14, 0.18)), oak, col, bevel=0.01))
    for sx in (-1.0, 1.0):
        parts.append(_p(f"{prefix}_VStrut_{sx}", mp.bm_beam((x_center, fy, eave_z + 0.16), (x_center + sx * 2.15, fy, eave_z + 2.05), 0.14, 0.09), oak, col, bevel=0.01))
        parts.append(_p(f"{prefix}_SideStud_{sx}", mp.bm_box((x_center + sx * 2.55, fy, eave_z + 1.09), (0.18, 0.14, 1.88)), oak, col, bevel=0.01))


def _add_slate_dormer(
    parts: list[bpy.types.Object],
    prefix: str,
    x_center: float,
    y_center: float,
    z_sill: float,
    side: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build a crisp architectural roof dormer with plaster cheeks, slate gable roof & ember leaded glass."""
    oak = mats["M_FF_WarmOak"]
    plaster = mats["M_FF_LimePlaster"]
    slate = mats["M_FF_SlateShingles"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]

    sgn = -1.0 if side == "-X" else 1.0
    # Dormer cheek box recessed back into main roof slope
    d_depth = 1.85
    d_w = 1.48
    d_h = 1.28
    parts.append(_p(f"{prefix}_Body", mp.bm_box((x_center - sgn * (d_depth * 0.32), y_center, z_sill + d_h * 0.46), (d_depth, d_w, d_h)), plaster, col, bevel=0.01, texels_per_meter=0.40))
    # Oak dormer face posts, sill & cross lintel (>=3cm proud of dormer body and inner post face)
    fx = x_center + sgn * 0.34
    for sy in (-1.0, 1.0):
        parts.append(_p(f"{prefix}_Post_{sy}", mp.bm_box((fx, y_center + sy * (d_w * 0.5 - 0.04), z_sill + d_h * 0.46), (0.14, 0.14, d_h - 0.08)), oak, col, bevel=0.0))
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((fx + sgn * 0.02, y_center, z_sill - 0.04), (0.26, d_w + 0.14, 0.12)), oak, col, bevel=0.0))
    parts.append(_p(f"{prefix}_TopPlate", mp.bm_box((fx, y_center, z_sill + d_h - 0.04), (0.20, d_w + 0.10, 0.12)), oak, col, bevel=0.0))

    # Gable triangle front + pitched slate dormer roofs (courses horizontal along X!)
    g_bm = bmesh.new()
    gx0 = x_center - sgn * (d_depth * 0.80)
    gx1 = fx + sgn * 0.08
    zg = z_sill + d_h - 0.02
    zp = zg + 0.66
    vy = [
        g_bm.verts.new((gx1, y_center - d_w * 0.5, zg)),
        g_bm.verts.new((gx1, y_center + d_w * 0.5, zg)),
        g_bm.verts.new((gx1, y_center, zp)),
        g_bm.verts.new((gx0, y_center - d_w * 0.5, zg)),
        g_bm.verts.new((gx0, y_center + d_w * 0.5, zg)),
        g_bm.verts.new((gx0, y_center, zp)),
    ]
    for f_idx in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)):
        g_bm.faces.new([vy[i] for i in f_idx])
    bmesh.ops.recalc_face_normals(g_bm, faces=g_bm.faces)
    parts.append(_p(f"{prefix}_Gable", g_bm, plaster, col, bevel=0.0, texels_per_meter=0.40))

    r_len = d_depth + 0.42
    rx = x_center - sgn * (d_depth * 0.28)
    for sy_r, ang in ((-1.0, 41.0), (1.0, -41.0)):
        slab = _p(f"{prefix}_Roof_{sy_r}", mp.bm_box((rx, y_center + sy_r * 0.44, zg + 0.34), (r_len, 1.12, 0.10), (ang, 0.0, 0.0)), slate, col, bevel=0.008)
        _apply_slate_slope_uv(slab, ridge_axis="X", slope_deg=41.0, texels_per_meter=0.55)
        parts.append(slab)
    parts.append(_p(f"{prefix}_Ridge", mp.bm_box((rx, y_center, zp + 0.05), (r_len + 0.08, 0.14, 0.12)), oak, col, bevel=0.0))

    # Glowing leaded window pane + proud wrought-iron cross mullions (>=2.5cm/side hierarchy)
    parts.append(_p(f"{prefix}_Pane", mp.bm_box((fx + sgn * 0.02, y_center, z_sill + d_h * 0.46), (0.04, 0.96, 0.88)), ember, col, bevel=0.0))
    parts.append(_p(f"{prefix}_MulV", mp.bm_box((fx + sgn * 0.02, y_center, z_sill + d_h * 0.46), (0.14, 0.06, 0.92)), iron, col, bevel=0.0))
    parts.append(_p(f"{prefix}_MulH", mp.bm_box((fx + sgn * 0.02, y_center, z_sill + d_h * 0.46), (0.09, 1.00, 0.06)), iron, col, bevel=0.0))


def _add_shuttered_window(
    parts: list[bpy.types.Object],
    prefix: str,
    center: tuple[float, float, float],
    width: float,
    height: float,
    normal_axis: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Append a crisp mullioned leaded cottage window with dressed-stone sill & oak shutters."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    dressed = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]

    ax = normal_axis.strip("+-").upper()
    sgn = 1.0 if not normal_axis.startswith("-") else -1.0
    cx, cy, cz = center
    depth = 0.14
    fw = 0.11
    sh_w = 0.30
    off_lat = width * 0.5 + 0.12 + sh_w * 0.5

    def _wbox(sx_lat: float, sy_nrm: float, sz: float, off_l: float = 0.0, off_n: float = 0.0, off_z: float = 0.0):
        if ax == "Y":
            return mp.bm_box((cx + off_l, cy + sgn * off_n, cz + off_z), (sx_lat, sy_nrm, sz))
        return mp.bm_box((cx + sgn * off_n, cy + off_l, cz + off_z), (sy_nrm, sx_lat, sz))

    # Crisp frame (1-seg bevel on perimeter timber & stone sill; >=2.5cm/side pane/mullion/shutter hierarchy)
    parts.append(_p(f"{prefix}_Pane", _wbox(width - 0.14, 0.04, height - 0.14), ember, col, bevel=0.0))
    parts.append(_p(f"{prefix}_MulV", _wbox(0.055, 0.14, height - 0.06), iron, col, bevel=0.0))
    parts.append(_p(f"{prefix}_MulH", _wbox(width - 0.06, 0.09, 0.055), iron, col, bevel=0.0))
    parts.append(_p(f"{prefix}_Lintel", _wbox(width + 0.16, depth + 0.07, 0.11, off_z=height * 0.5 + 0.04), oak, col, bevel=0.008))
    parts.append(_p(f"{prefix}_Sill", _wbox(width + 0.14, depth + 0.06, 0.09, off_z=-height * 0.5 - 0.03), oak, col, bevel=0.008))
    for side in (-1.0, 1.0):
        parts.append(_p(f"{prefix}_Jamb_{side}", _wbox(fw, depth + 0.04, height, off_l=side * (width * 0.5 + 0.01)), oak, col, bevel=0.0))
        parts.append(_p(f"{prefix}_Shutter_{side}", _wbox(sh_w, 0.06, height, off_l=side * off_lat, off_n=0.04), planks, col, bevel=0.0))
        parts.append(_p(f"{prefix}_ShutStrap_{side}", _wbox(sh_w + 0.02, 0.05, 0.07, off_l=side * off_lat, off_n=0.075), iron, col, bevel=0.0))
    parts.append(_p(f"{prefix}_StoneSill", _wbox(width + 0.40, 0.24, 0.12, off_n=0.06, off_z=-height * 0.5 - 0.12), dressed, col, bevel=0.012))


def _bm_arched_header(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_top: float,
    cy: float,
    cz: float,
    radius: float,
    segs: int = 10,
) -> bmesh.types.BMesh:
    """Create a manifold extruded lintel slab with a smooth semicircular arch cutout along Y."""
    bm = bmesh.new()
    bot_pts: list[tuple[float, float]] = [(y0, cz)]
    for i in range(segs + 1):
        theta = math.pi * (1.0 - float(i) / float(segs))
        bot_pts.append((cy + radius * math.cos(theta), cz + radius * math.sin(theta)))
    bot_pts.append((y1, cz))

    front_bot = [bm.verts.new((x0, y, z)) for y, z in bot_pts]
    front_top = [bm.verts.new((x0, y, z_top)) for y, _ in bot_pts]
    back_bot = [bm.verts.new((x1, y, z)) for y, z in bot_pts]
    back_top = [bm.verts.new((x1, y, z_top)) for y, _ in bot_pts]

    n = len(bot_pts)
    for k in range(n - 1):
        bm.faces.new((front_bot[k], front_bot[k + 1], front_top[k + 1], front_top[k]))
        bm.faces.new((back_bot[k + 1], back_bot[k], back_top[k], back_top[k + 1]))
        bm.faces.new((front_top[k], front_top[k + 1], back_top[k + 1], back_top[k]))
        bm.faces.new((front_bot[k + 1], front_bot[k], back_bot[k], back_bot[k + 1]))

    bm.faces.new((back_bot[0], front_bot[0], front_top[0], back_top[0]))
    bm.faces.new((front_bot[-1], back_bot[-1], back_top[-1], front_top[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_architectural_guildhouse(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    export_col: bpy.types.Collection,
    stage: int = 6,
) -> None:
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    cobble = mats["M_FF_StoneCobble"]
    dressed = mats["M_FF_DressedStone"]
    plaster = mats["M_FF_LimePlaster"]
    slate = mats["M_FF_SlateShingles"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    # 1. Solid Great Hall Floor strictly inside perimeter walls (present from Stage 1); Ceiling (Stage 4+)
    parts.append(_p("LodgeFloorStone", mp.bm_box((0.05, 4.395, 0.59), (8.38, 7.88, 1.18)), cobble, col, bevel=0.02))
    parts.append(_p("LodgeFloorPlanks", mp.bm_box((0.05, 4.395, 1.24), (8.38, 7.88, 0.12)), planks, col, bevel=0.0))

    if stage == 1:
        # Flush stone perimeter foundation curb (Z in [0.0..1.30], X in [-4.55, 4.65], Y in [0.04, 8.75])
        # encloses foot_01/foot_02 with >=0.12m stone margin and finishes the open Stage 1 platform edge cleanly.
        parts.append(_p("Stage1FoundationWallS", mp.bm_box((0.05, 0.24, 0.65), (9.20, 0.40, 1.30)), cobble, col, bevel=0.02))
        parts.append(_p("Stage1FoundationWallN", mp.bm_box((0.05, 8.55, 0.65), (9.20, 0.40, 1.30)), cobble, col, bevel=0.02))
        parts.append(_p("Stage1FoundationWallE", mp.bm_box((4.45, 4.395, 0.65), (0.40, 7.86, 1.30)), cobble, col, bevel=0.02))
        parts.append(_p("Stage1FoundationWallWS", mp.bm_box((-4.35, 2.3025, 0.65), (0.40, 3.675, 1.30)), cobble, col, bevel=0.02))
        parts.append(_p("Stage1FoundationWallWN", mp.bm_box((-4.35, 7.0925, 0.65), (0.40, 2.465, 1.30)), cobble, col, bevel=0.02))
        parts.append(_p("Stage1FoundationThreshold", mp.bm_box((-4.35, 5.00, 0.665), (0.44, 1.72, 1.33)), dressed, col, bevel=0.015))
        return

    if stage >= 4:
        parts.append(_p("LodgeCeilingPlanks", mp.bm_box((0.05, 4.395, 4.74), (8.28, 7.80, 0.14)), planks, col, bevel=0.0))
        for ty in (2.40, 4.55, 6.70):
            parts.append(_p(f"HallTieBeam_{ty:.1f}", mp.bm_box((0.05, ty, 4.58), (8.36, 0.26, 0.28)), oak, col, bevel=0.0))
            for sx in (-1.0, 1.0):
                wx = 0.05 + sx * 4.06
                parts.append(_p(f"HallTieKnee_{ty:.1f}_{sx}", mp.bm_beam((wx, ty, 3.80), (wx - sx * 0.80, ty, 4.58), 0.15, 0.15), oak, col, bevel=0.0))

    # 2. Hollow Perimeter Tudor Walls (non-overlapping corners: Y walls butt strictly between North/South)
    _add_tudor_wall_segment(parts, "WallSouth", (0.05, 0.24), (9.20, 0.40), mats, col, stud_coords=[-1.75, -0.35, 1.10, 3.45], axis="X", stage=stage)
    _add_tudor_wall_segment(parts, "WallNorth", (0.05, 8.55), (9.20, 0.40), mats, col, stud_coords=[-1.25, 0.05, 1.25], axis="X", stage=stage)
    _add_tudor_wall_segment(parts, "WallEast", (4.45, 4.395), (0.40, 7.86), mats, col, stud_coords=[3.48, 5.62], axis="Y", stage=stage)
    _add_tudor_wall_segment(parts, "WallWestS", (-4.35, 2.3025), (0.40, 3.675), mats, col, stud_coords=[1.10, 3.20], axis="Y", stage=stage)
    _add_tudor_wall_segment(parts, "WallWestN", (-4.35, 7.0925), (0.40, 2.465), mats, col, stud_coords=[6.68, 7.65], axis="Y", stage=stage)

    # Corner Quoin Plinths (Stage 2+) & Threshold; Corner Oak Pilasters + Arched Header (Stage 3+)
    for idx_c, (px, py) in enumerate(((-4.35, 0.24), (4.45, 0.24), (-4.35, 8.55), (4.45, 8.55))):
        if stage >= 3:
            parts.append(_p(f"LodgeCornerPost_{idx_c}", mp.bm_box((px, py, 3.345), (0.58, 0.58, 2.61)), oak, col, bevel=0.02))
        parts.append(_p(f"LodgeCornerQuoin_{idx_c}", mp.bm_box((px, py, 1.045), (0.64, 0.64, 2.09)), dressed, col, bevel=0.02))
    parts.append(_p("PortalThreshold", mp.bm_box((-4.43, 5.00, 1.31), (0.76, 1.62, 0.05)), dressed, col, bevel=0.01))

    if stage >= 3:
        # Arched Doorway Header Wall (semicircular cutout R=0.84m tucked strictly behind stone voussoir ring!)
        parts.append(_p("WallWestHeaderPlaster", _bm_arched_header(-4.47, -4.23, 4.10, 5.90, 4.75, 5.00, 3.00, 0.84, segs=10), plaster, col, bevel=0.0, smooth=False, texels_per_meter=0.35))
        parts.append(_p("WallWestHeaderInner", _bm_arched_header(-4.24, -4.16, 4.16, 5.84, 4.73, 5.00, 3.00, 0.84, segs=10), planks, col, bevel=0.0, smooth=False))
        parts.append(_p("WallWestHeaderEave", mp.bm_box((-4.35, 5.00, EAVE_Z - 0.08), (0.44, 1.74, 0.22)), oak, col, bevel=0.015))

        # 3. Sculpted Open Carved-Stone West Portal Archway (07_hub_stone_portal -> M_FF_HubPortal, proud X in [-4.82, -4.04])
        portal = retopo.load_clean_retopo_mesh("07_hub_stone_portal_trellis2", "WestStonePortal", export_col)
        rail._assign_single_material(portal, mats["M_FF_HubPortal"])
        portal.data.transform(Matrix.Rotation(math.radians(-90.0), 4, "Z"))
        pb_min, pb_max = rail._bounds(portal)
        pb_ext = pb_max - pb_min
        portal.data.transform(Matrix.Translation((-0.5 * (pb_min.x + pb_max.x), -0.5 * (pb_min.y + pb_max.y), -pb_min.z)))
        portal.data.transform(Matrix.Diagonal((0.78 / max(pb_ext.x, 1e-4), 3.04 / max(pb_ext.y, 1e-4), 3.02 / max(pb_ext.z, 1e-4), 1.0)))
        portal.data.transform(Matrix.Translation((-4.43, 5.00, 1.28)))
        portal.data.update()
        parts.append(portal)

        for sy_leaf, dy in ((-1.0, 3.85), (1.0, 6.15)):
            parts.append(_p(f"OpenDoorLeaf_{sy_leaf:.0f}", mp.bm_box((-4.00, dy, 2.42), (0.09, 0.78, 2.20)), planks, col, bevel=0.01))
            for bz in (1.72, 3.12):
                parts.append(_p(f"OpenDoorStrap_{sy_leaf:.0f}_{bz:.1f}", mp.bm_box((-3.94, dy, bz), (0.11, 0.72, 0.08)), iron, col, bevel=0.0))

        lx_w, ly_w, lz_w = -4.78, 3.55, 3.22
        parts.append(_p("PortalSconcePlate", mp.bm_box((-4.53, ly_w, lz_w), (0.06, 0.18, 0.42)), iron, col, bevel=0.008))
        parts.append(_p("PortalSconceArm", mp.bm_beam((-4.53, ly_w, lz_w + 0.14), (lx_w, ly_w, lz_w + 0.16), 0.07, 0.07), iron, col, bevel=0.005))
        parts.append(_p("PortalSconceStay", mp.bm_beam((-4.53, ly_w, lz_w - 0.10), (lx_w + 0.04, ly_w, lz_w + 0.15), 0.05, 0.05), iron, col, bevel=0.0))
        parts.append(_p("PortalSconceCap", mp.bm_frustum(lz_w - 0.04, lz_w + 0.10, 0.18, 0.18, 0.04, 0.04, cx=lx_w, cy=ly_w), copper, col, bevel=0.006))
        parts.append(_p("PortalSconceGlow", mp.bm_cylinder((lx_w, ly_w, lz_w - 0.18), 0.11, 0.28, 6, "Z", radius2=0.13), ember, col, bevel=0.0))
        parts.append(_p("PortalSconceBot", mp.bm_frustum(lz_w - 0.36, lz_w - 0.31, 0.06, 0.06, 0.13, 0.13, cx=lx_w, cy=ly_w), iron, col, bevel=0.005))

        # 6. Shuttered Leaded Cottage Windows & Solstice Calendar Frame (Stage 3+)
        _add_shuttered_window(parts, "SouthWin_L", (-3.05, -0.05, 3.22), 1.32, 1.18, "-Y", mats, col)
        _add_shuttered_window(parts, "WestWin_S", (-4.64, 1.92, 3.22), 1.24, 1.14, "-X", mats, col)
        for wx in (-2.55, 2.55):
            _add_shuttered_window(parts, f"NorthWin_{wx:.1f}", (wx, 8.84, 3.22), 1.30, 1.14, "+Y", mats, col)
        for wy in (2.15, 6.95):
            _add_shuttered_window(parts, f"EastWin_{wy:.1f}", (4.74, wy, 3.22), 1.24, 1.14, "+X", mats, col)

        parts.append(_p("CalFrameL", mp.bm_box((1.35, 0.02, 2.54), (0.10, 0.08, 0.82)), oak, col, bevel=0.0))
        parts.append(_p("CalFrameR", mp.bm_box((3.05, 0.02, 2.54), (0.10, 0.08, 0.82)), oak, col, bevel=0.0))
        parts.append(_p("CalFrameTop", mp.bm_box((2.20, 0.02, 2.99), (1.88, 0.08, 0.08)), oak, col, bevel=0.0))
        parts.append(_p("CalFrameBot", mp.bm_box((2.20, 0.02, 2.09), (1.84, 0.08, 0.08)), oak, col, bevel=0.0))

        # Lower masonry chimney hearth base (Stage 3+)
        parts.append(_p("KeepChimneyBase", mp.bm_frustum(0.0, 4.85, 0.72, 1.05, 0.48, 0.78, cx=5.02, cy=4.55), cobble, col, bevel=0.025))
        parts.append(_p("KeepChimneySill", mp.bm_box((5.02, 4.55, 4.88), (1.06, 1.62, 0.18)), dressed, col, bevel=0.015))

    if stage >= 4:
        # 4. Crisp Steep Slate Roof + Gables + Bargeboards + Rafter Tails + Dormers (Stage 4+); Finials (Stage 6)
        _add_tudor_gable(parts, "GableSouth", 0.24, 0.05, 9.20, EAVE_Z, RIDGE_Z, 0.38, mats, col)
        _add_tudor_gable(parts, "GableNorth", 8.55, 0.05, 9.20, EAVE_Z, RIDGE_Z, 0.38, mats, col)

        slope_dy = 4.10 / 4.60
        ang_deg = math.degrees(math.atan(slope_dy))
        half_len_x = 5.42 / math.cos(math.radians(ang_deg))
        roof_center_z = 0.5 * (RIDGE_Z + (RIDGE_Z - 5.42 * slope_dy))
        for sx_r, rot_y in ((-1.0, -ang_deg), (1.0, ang_deg)):
            r_cx = 0.05 + sx_r * 2.71
            slab = _p(
                f"LodgeRoofSlate_{sx_r}",
                mp.bm_box((r_cx, 4.395, roof_center_z + 0.11), (half_len_x, 9.95, 0.16), (0.0, rot_y, 0.0)),
                slate,
                col,
                bevel=0.012,
            )
            _apply_slate_slope_uv(slab, ridge_axis="Y", slope_deg=ang_deg, texels_per_meter=0.40)
            parts.append(slab)

        parts.append(_p("RoofRidgeIron", mp.bm_box((0.05, 4.395, RIDGE_Z + 0.16), (0.28, 10.22, 0.16)), iron, col, bevel=0.012))
        for end_y in (-0.54, 9.33):
            for sx_b in (-1.0, 1.0):
                parts.append(_p(f"RoofBarge_{end_y:.1f}_{sx_b}", mp.bm_beam((0.05, end_y, RIDGE_Z + 0.04), (0.05 + sx_b * 5.36, end_y, RIDGE_Z - 5.36 * slope_dy + 0.04), 0.18, 0.24), oak, col, bevel=0.01))
        for k in range(8):
            ry = 0.45 + k * 1.12
            for sx_t in (-1.0, 1.0):
                if sx_t > 0 and 3.65 <= ry <= 5.45:
                    continue  # skip chimney stack masonry intersection on East eave
                parts.append(_p(f"RoofRafterTail_{k}_{sx_t}", mp.bm_beam((0.05 + sx_t * 4.45, ry, 4.82), (0.05 + sx_t * 5.25, ry, 4.10), 0.12, 0.15), oak, col, bevel=0.0))

        for idx_d, dy in enumerate((2.35, 6.45)):
            _add_slate_dormer(parts, f"WestDormer_{idx_d}", -3.25, dy, 5.55, "-X", mats, col)
        for idx_d, dy in enumerate((2.35, 6.45)):
            _add_slate_dormer(parts, f"EastDormer_{idx_d}", +3.35, dy, 5.55, "+X", mats, col)

        # Upper brick chimney shaft (Stage 4+)
        parts.append(_p("KeepChimneyBrick", mp.bm_frustum(4.95, 8.55, 0.48, 0.74, 0.40, 0.62, cx=5.02, cy=4.55), brick, col, bevel=0.02))
        for bz in (6.10, 7.65):
            parts.append(_p(f"KeepChimneyBand_{bz:.1f}", mp.bm_box((5.02, 4.55, bz), (1.02, 1.52, 0.12)), iron, col, bevel=0.006))

        # 8. Exterior Roof Ladder aligned cleanly to HubLadderComponent (Stage 4+ matches mLadderVisibilityLevel=3!)
        # Placed at X=-5.54m so rails stand clearly outside the West roof eave (-5.42m) on WestDeck.
        lx, ly = -5.54, 7.91
        for sy in (-1.0, 1.0):
            parts.append(_p(f"KeepLadderRail_{sy}", mp.bm_beam((lx, ly + sy * 0.28, 1.32), (lx, ly + sy * 0.28, 4.78), 0.09, 0.09), oak, col, bevel=0.0))
        for rz in (1.75, 3.55):
            for sy in (-1.0, 1.0):
                parts.append(_p(f"KeepLadderBrace_{rz:.1f}_{sy}", mp.bm_box((-5.005, ly + sy * 0.28, rz), (0.92, 0.08, 0.08)), oak, col, bevel=0.0))
        for r in range(10):
            parts.append(_p(f"KeepLadderRung_{r}", mp.bm_cylinder((lx, ly, 1.56 + r * 0.34), 0.036, 0.58, 8, "Y"), oak, col, bevel=0.0))

        # Interior core quarters: fireplace, study desk, timber bunk (Stage 4+)
        parts.append(_p("HearthFireback", mp.bm_box((4.16, 4.55, 2.02), (0.06, 1.14, 1.38)), brick, col, bevel=0.0))
        for sy_f in (3.85, 5.25):
            parts.append(_p(f"HearthJamb_{sy_f:.2f}", mp.bm_box((4.08, sy_f, 2.02), (0.18, 0.26, 1.44)), dressed, col, bevel=0.0))
        parts.append(_p("HearthMantel", mp.bm_box((4.05, 4.55, 2.82), (0.26, 1.74, 0.18)), oak, col, bevel=0.0))
        parts.append(_p("HearthEmbers", mp.bm_box((4.10, 4.55, 1.46), (0.10, 0.90, 0.18)), ember, col, bevel=0.0))

        parts.append(_p("StudyDeskTop", mp.bm_box((-3.58, 2.15, 2.06), (1.04, 1.42, 0.08)), oak, col, bevel=0.0))
        for lx_d in (-4.00, -3.16):
            for ly_d in (1.52, 2.78):
                parts.append(_p(f"StudyDeskLeg_{lx_d:.2f}_{ly_d:.2f}", mp.bm_box((lx_d, ly_d, 1.66), (0.10, 0.10, 0.72)), oak, col, bevel=0.0))

        parts.append(_p("BunkFrame", mp.bm_box((2.95, 7.75, 1.66), (2.10, 0.96, 0.14)), oak, col, bevel=0.0))
        parts.append(_p("BunkBedding", mp.bm_box((2.95, 7.75, 1.80), (1.98, 0.84, 0.14)), planks, col, bevel=0.0))
        for lx_b in (1.98, 3.92):
            for ly_b in (7.32, 8.18):
                parts.append(_p(f"BunkPost_{lx_b:.2f}_{ly_b:.2f}", mp.bm_box((lx_b, ly_b, 1.65), (0.12, 0.12, 0.70)), oak, col, bevel=0.0))

    if stage >= 5:
        # 9. Sculpted TRELLIS.2 Guild Wardrobe & Arcane Privy (Stage 5+)
        wardrobe = retopo.load_clean_retopo_mesh("09_hub_wardrobe_trellis2", "GuildWardrobe", export_col)
        rail._assign_single_material(wardrobe, mats["M_FF_HubWardrobe"])
        wb0, wb1 = rail._bounds(wardrobe)
        w_ext = wb1 - wb0
        wardrobe.data.transform(Matrix.Translation((-0.5 * (wb0.x + wb1.x), -0.5 * (wb0.y + wb1.y), -wb0.z)))
        wardrobe.data.transform(Matrix.Diagonal((1.92 / max(w_ext.x, 1e-4), 0.62 / max(w_ext.y, 1e-4), 2.28 / max(w_ext.z, 1e-4), 1.0)))
        wardrobe.data.transform(Matrix.Translation((0.46, 8.03, FLOOR_Z)))
        wardrobe.data.update()
        parts.append(wardrobe)
        for sx_sc in (-0.66, +1.58):
            parts.append(_p(f"WardrobeSconce_{sx_sc:.2f}", mp.bm_box((sx_sc, 8.26, 2.76), (0.14, 0.14, 0.22)), ember, col, bevel=0.0))
            parts.append(_p(f"WardrobeSconceCap_{sx_sc:.2f}", mp.bm_box((sx_sc, 8.26, 2.90), (0.18, 0.18, 0.06)), iron, col, bevel=0.0))

        parts.append(_p("PrivyScreenPost", mp.bm_box((3.10, 2.05, 2.25), (0.14, 0.14, 1.90)), oak, col, bevel=0.0))
        parts.append(_p("PrivyScreenPanel", mp.bm_box((3.64, 2.05, 1.95), (1.06, 0.10, 1.30)), planks, col, bevel=0.0))
        parts.append(_p("PrivyScreenCap", mp.bm_box((3.64, 2.05, 2.63), (1.14, 0.14, 0.08)), oak, col, bevel=0.008))
        parts.append(_p("PrivyDais", mp.bm_box((3.70, 1.00, 1.475), (1.10, 1.12, 0.35)), dressed, col, bevel=0.015))

        toilet = retopo.load_clean_retopo_mesh("08_hub_arcane_toilet_trellis2", "ArcaneToilet", export_col)
        rail._assign_single_material(toilet, mats["M_FF_HubToilet"])
        toilet.data.transform(Matrix.Rotation(math.radians(180.0), 4, "Z"))
        tb0, tb1 = rail._bounds(toilet)
        t_ext = tb1 - tb0
        toilet.data.transform(Matrix.Translation((-0.5 * (tb0.x + tb1.x), -tb0.y, -tb0.z)))
        toilet.data.transform(Matrix.Diagonal((0.68 / max(t_ext.x, 1e-4), 0.78 / max(t_ext.y, 1e-4), 1.22 / max(t_ext.z, 1e-4), 1.0)))
        toilet.data.transform(Matrix.Translation((3.72, 0.46, 1.64)))
        toilet.data.update()
        parts.append(toilet)

    if stage >= 6:
        # Roof finials & stone chimney crown + copper pots (Stage 6 Keep Complete)
        for end_y in (-0.42, 9.21):
            parts.append(_p(f"RoofFinialBase_{end_y:.1f}", mp.bm_cylinder((0.05, end_y, RIDGE_Z + 0.44), 0.06, 0.42, 8, "Z", radius2=0.02), iron, col, bevel=0.0))
            parts.append(_p(f"RoofFinialTip_{end_y:.1f}", mp.bm_frustum(RIDGE_Z + 0.65, RIDGE_Z + 0.90, 0.07, 0.07, 0.01, 0.01, cx=0.05, cy=end_y), iron, col, bevel=0.0))
        parts.append(_p("KeepChimneyCorbel", mp.bm_frustum(8.52, 8.85, 0.42, 0.62, 0.54, 0.74, cx=5.02, cy=4.55), dressed, col, bevel=0.018))
        parts.append(_p("KeepChimneyCap", mp.bm_box((5.02, 4.55, 8.92), (1.14, 1.54, 0.16)), dressed, col, bevel=0.015))
        for pot_y in (4.22, 4.88):
            parts.append(_p(f"KeepChimneyPot_{pot_y:.2f}", mp.bm_cylinder((5.02, pot_y, 9.25), 0.18, 0.52, 12, "Z", radius2=0.14), copper, col, bevel=0.008))
            parts.append(_p(f"KeepChimneyPotRim_{pot_y:.2f}", mp.bm_cylinder((5.02, pot_y, 9.52), 0.165, 0.06, 12, "Z"), iron, col, bevel=0.0))


def build_the_keep_hub(
    pbr_sets: dict[str, tuple[Path, Path, Path]],
    stage: int = 6,
    skip_icons_and_qa: bool = False,
) -> None:
    if not (1 <= stage <= 6):
        raise ValueError(f"Expected Keep stage in 1..6, got {stage}")

    mesh_name = "SM_FF_TheKeep_HUB" if stage == 6 else f"SM_FF_TheKeep_HUB_Stg0{stage}"
    target = Vector((-0.2, 0.0, 3.3))
    export_col, ref_col, mats = _open_hub_scene(pbr_sets, KEEP_LIGHTS, target)
    van_ref = REF_FACTORY_DIR / "TradingPost" / "Mesh" / f"SM_Hub_Stg_0{stage}.glb"
    if not van_ref.exists():
        van_ref = REF_FACTORY_DIR / "TradingPost" / "Mesh" / "SM_Hub_Stg_06.glb"
    ghost, _ = rail._attach_vanilla_ghost(
        van_ref,
        ref_col,
        f"Vanilla_SM_Hub_Stg_0{stage}",
        ensure_x_long=False,
    )

    parts: list[bpy.types.Object] = []
    _add_upgraded_platforms(parts, mats, export_col, stage=stage)
    _add_architectural_guildhouse(parts, mats, export_col, export_col, stage=stage)

    if stage >= 6:
        # High-Poly Direct3D-V3 + UltraTex 2K PBR Courtyard Signal Brazier (18,000 tris)
        # seated cleanly onto a crisp, beveled 3-tiered octagonal dressed-stone & cobble pedestal!
        bx, by, bz0 = 0.0, -10.35, 0.36
        # Tier 1: Wide octagonal cobble foundation step (Z=0.36..0.66, R=1.64m)
        parts.append(_p("CourtBrazierPed_T1", mp.bm_cylinder((bx, by, bz0 + 0.15), 1.64, 0.30, 8, "Z", radius2=1.58), mats["M_FF_StoneCobble"], export_col, bevel=0.03))
        parts.append(_p("CourtBrazierPed_T1Cap", mp.bm_cylinder((bx, by, bz0 + 0.31), 1.66, 0.04, 8, "Z", radius2=1.62), mats["M_FF_DressedStone"], export_col, bevel=0.012))
        # Tier 2: Middle octagonal stone step where the 4 scrolled iron legs plant firmly (Z=0.66..0.96, R=1.30m)
        parts.append(_p("CourtBrazierPed_T2", mp.bm_cylinder((bx, by, bz0 + 0.46), 1.32, 0.30, 8, "Z", radius2=1.26), mats["M_FF_DressedStone"], export_col, bevel=0.03))
        parts.append(_p("CourtBrazierPed_T2Cap", mp.bm_cylinder((bx, by, bz0 + 0.62), 1.34, 0.04, 8, "Z", radius2=1.30), mats["M_FF_StoneCobble"], export_col, bevel=0.012))
        # Tier 3: Central octagonal hearth plinth rising cleanly up into the iron rivet collar (Z=0.96..1.32, R=0.72m)
        parts.append(_p("CourtBrazierPed_T3", mp.bm_cylinder((bx, by, bz0 + 0.78), 0.76, 0.36, 8, "Z", radius2=0.66), mats["M_FF_DressedStone"], export_col, bevel=0.025))

        brazier_blend = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "hub_brazier_baked.blend"
        with bpy.data.libraries.load(str(brazier_blend), link=False) as (df, dt):
            dt.objects = ["LowMesh"]
        brazier = dt.objects[0]
        brazier.name = "CourtBrazier"
        brazier.data.name = "CourtBrazier_Mesh"
        export_col.objects.link(brazier)
        while len(brazier.data.uv_layers) > 1:
            brazier.data.uv_layers.remove(brazier.data.uv_layers[-1])
        brazier.data.uv_layers[0].name = "UVMap"
        rail._assign_single_material(brazier, mats["M_FF_HubBrazier"])
        bb_min, bb_max = rail._bounds(brazier)
        bb_ext = bb_max - bb_min
        brazier.data.transform(Matrix.Translation((-0.5 * (bb_min.x + bb_max.x), -0.5 * (bb_min.y + bb_max.y), -bb_min.z)))
        # Proportional scale: ~2.38m wide across scroll handles, ~1.54m tall -> feet sink cleanly 4 cm into Tier 2 at Z=0.94, rim at Z=2.48, coals at Z=2.08!
        sc_b = 2.38 / max(bb_ext.x, bb_ext.y, 1e-4)
        brazier.data.transform(Matrix.Diagonal((sc_b, sc_b, sc_b * 1.02, 1.0)))
        brazier.data.transform(Matrix.Translation((bx, by, bz0 + 0.56)))
        brazier.data.update()
        parts.append(brazier)
        # Subtle recessed glowing ember heart nestled strictly inside the coal bed (Z=2.04) beneath live Niagara fire
        parts.append(_p("CourtBrazierEmber", mp.bm_cylinder((bx, by, 2.04), 0.62, 0.14, 18, "Z", radius2=0.38), mats["M_FF_EmberGlow"], export_col, bevel=0.0))

    # Note: Stage 5+ Courtyard Corner Lamp Posts are now mounted at runtime as 4x instanced
    # High-Poly clear-glass SM_FF_HubLanternPost meshes (9.9k tris each) with live dancing
    # flames & flickering golden firelight inside each glass lantern!

    # Stage-matched Single-token UCX collision hulls matching centered West portal Y=[4.15, 5.85]
    p_ucx = f"UCX_{mesh_name}_"
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = [
        (f"{p_ucx}CourtDeck", (-0.30, -7.575, 0.19), (11.30, 10.25, 0.38)),
        (f"{p_ucx}PorchDeck", (-0.35, -1.225, 0.34), (11.20, 2.53, 0.68)),
        (f"{p_ucx}PorchWest", (-6.75, -1.37, 0.34), (1.60, 2.24, 0.68)),
        (f"{p_ucx}WestDeck", (-6.05, 5.00, 0.65), (3.20, 7.70, 1.30)),
        (f"{p_ucx}WestStep1", (-6.02, -0.07, 0.42), (2.86, 0.36, 0.84)),
        (f"{p_ucx}WestStep2", (-6.02, +0.28, 0.50), (2.86, 0.36, 1.00)),
        (f"{p_ucx}WestStep3", (-6.02, +0.63, 0.575), (2.86, 0.36, 1.15)),
        (f"{p_ucx}WestStep4", (-6.02, +0.98, 0.65), (2.86, 0.36, 1.30)),
        (f"{p_ucx}WestSideStep1", (-6.23, -5.40, 0.14), (0.62, 3.20, 0.28)),
        (f"{p_ucx}WestSideStep2", (-6.73, -5.40, 0.07), (0.52, 3.20, 0.14)),
        (f"{p_ucx}EastSideStep1", (5.63, -5.40, 0.14), (0.62, 3.20, 0.28)),
        (f"{p_ucx}EastSideStep2", (6.13, -5.40, 0.07), (0.52, 3.20, 0.14)),
        (f"{p_ucx}PorchStepL", (-2.05, -2.62, 0.27), (2.20, 0.44, 0.54)),
        (f"{p_ucx}PorchStepR", (3.15, -2.62, 0.27), (2.20, 0.44, 0.54)),
        (f"{p_ucx}FrontEntryStep", (-0.30, -12.82, 0.10), (2.50, 0.48, 0.20)),
        (f"{p_ucx}LodgeFloor", (0.05, 4.395, 0.65), (9.20, 8.71, 1.30)),
        (f"{p_ucx}PierSW", (-5.45, -12.20, 0.54), (1.24, 1.24, 1.08)),
        (f"{p_ucx}PierSE", (4.85, -12.20, 0.54), (1.24, 1.24, 1.08)),
    ]
    ucx_custom: list[tuple[str, bmesh.types.BMesh]] = []
    if stage >= 2:
        ucx_boxes.extend([
            (f"{p_ucx}GenDeck", (-0.20, 10.82, 0.44), (10.20, 4.10, 0.88)),
            (f"{p_ucx}WestGenApron", (-6.18, 9.55, 0.44), (2.56, 1.46, 0.88)),
            (f"{p_ucx}WestNorthStep", (-6.18, +9.05, 0.545), (2.56, 0.44, 1.09)),
            (f"{p_ucx}RearStep1", (-6.18, 10.46, 0.29), (2.40, 0.42, 0.58)),
            (f"{p_ucx}RearStep2", (-6.18, 10.86, 0.15), (2.40, 0.42, 0.30)),
            (f"{p_ucx}WestRail", (-7.52, 5.00, 1.78), (0.22, 7.50, 0.96)),
            (f"{p_ucx}CurbFrontL", (-3.45, -12.45, 0.61), (3.98, 0.46, 0.46)),
            (f"{p_ucx}CurbFrontR", (2.85, -12.45, 0.61), (3.98, 0.46, 0.46)),
            (f"{p_ucx}CurbSideL", (-5.45, -10.50, 0.61), (0.46, 3.88, 0.46)),
            (f"{p_ucx}CurbSideR", (4.85, -10.50, 0.61), (0.46, 3.88, 0.46)),
            (f"{p_ucx}GenRearWall", (-0.20, 12.74, 1.24), (10.20, 0.36, 0.72)),
            (f"{p_ucx}GenSideWallL", (-5.15, 11.30, 1.24), (0.36, 2.90, 0.72)),
            (f"{p_ucx}GenSideWallR", (4.75, 10.85, 1.24), (0.36, 3.90, 0.72)),
        ])
    if stage == 2:
        # Waist-high masonry dado walls (Z in [1.30, 2.05])
        ucx_boxes.extend([
            (f"{p_ucx}WallSouth", (0.05, 0.25, 1.675), (9.20, 0.42, 0.75)),
            (f"{p_ucx}WallNorth", (0.05, 8.55, 1.675), (9.20, 0.40, 0.75)),
            (f"{p_ucx}WallEast", (4.45, 4.395, 1.675), (0.40, 8.71, 0.75)),
            (f"{p_ucx}WallWestS", (-4.35, 2.09, 1.675), (0.40, 4.10, 0.75)),
            (f"{p_ucx}WallWestN", (-4.35, 7.30, 1.675), (0.40, 2.90, 0.75)),
        ])
    elif stage >= 3:
        ucx_boxes.extend([
            (f"{p_ucx}WallSouth", (0.05, 0.25, 3.05), (9.20, 0.42, 3.50)),
            (f"{p_ucx}WallNorth", (0.05, 8.55, 3.05), (9.20, 0.40, 3.50)),
            (f"{p_ucx}WallEast", (4.45, 4.395, 3.05), (0.40, 8.71, 3.50)),
            (f"{p_ucx}WallWestS", (-4.35, 2.09, 3.05), (0.40, 4.10, 3.50)),
            (f"{p_ucx}WallWestN", (-4.35, 7.30, 3.05), (0.40, 2.90, 3.50)),
            (f"{p_ucx}WallWestTop", (-4.35, 5.00, 4.245), (0.40, 1.72, 1.01)),
            (f"{p_ucx}PorchPostL", (-1.45, -1.66, 2.02), (0.30, 0.30, 2.70)),
            (f"{p_ucx}PorchPostR", (3.45, -1.66, 2.02), (0.30, 0.30, 2.70)),
        ])
        ucx_custom.append((f"{p_ucx}PorchAwning", mp.bm_box((1.00, -0.82, 3.56), (5.30, 1.88, 0.18), (20.0, 0.0, 0.0))))
    if stage == 3:
        ucx_boxes.append((f"{p_ucx}Chimney", (5.02, 4.55, 2.50), (1.40, 2.00, 5.00)))
    elif stage >= 4:
        slope_dy_u = 4.10 / 4.60
        ang_deg_u = math.degrees(math.atan(slope_dy_u))
        half_len_x_u = 5.42 / math.cos(math.radians(ang_deg_u))
        roof_cz_u = 0.5 * (RIDGE_Z + (RIDGE_Z - 5.42 * slope_dy_u))
        ucx_boxes.extend([
            (f"{p_ucx}Ceiling", (0.05, 4.395, 4.74), (8.60, 8.20, 0.16)),
            (f"{p_ucx}StudyDesk", (-3.58, 2.15, 1.70), (1.04, 1.42, 0.80)),
            (f"{p_ucx}BunkBed", (2.95, 7.75, 1.62), (2.10, 0.96, 0.64)),
            (f"{p_ucx}ChimneyBase", (5.02, 4.55, 2.425), (1.40, 2.00, 4.85)),
            (f"{p_ucx}ChimneyShaft", (5.02, 4.55, 7.20), (1.04, 1.54, 4.70)),
        ])
        ucx_custom.extend([
            (f"{p_ucx}RoofWest", mp.bm_box((0.05 - 2.71, 4.395, roof_cz_u + 0.08), (half_len_x_u, 9.95, 0.22), (0.0, -ang_deg_u, 0.0))),
            (f"{p_ucx}RoofEast", mp.bm_box((0.05 + 2.71, 4.395, roof_cz_u + 0.08), (half_len_x_u, 9.95, 0.22), (0.0, ang_deg_u, 0.0))),
            (f"{p_ucx}GableSouth", _bm_gable_prism(0.24, 0.05, 9.20, EAVE_Z, RIDGE_Z, 0.40)),
            (f"{p_ucx}GableNorth", _bm_gable_prism(8.55, 0.05, 9.20, EAVE_Z, RIDGE_Z, 0.40)),
        ])
    if stage >= 5:
        ucx_boxes.extend([
            (f"{p_ucx}Wardrobe", (0.46, 8.16, 2.44), (1.88, 0.34, 2.26)),
            (f"{p_ucx}PrivyScreen", (3.64, 2.05, 2.25), (1.16, 0.16, 1.90)),
            (f"{p_ucx}PrivyDais", (3.70, 1.00, 1.475), (1.10, 1.12, 0.35)),
            (f"{p_ucx}LampSWPost", (-5.45, -12.20, 2.92), (0.26, 0.26, 2.38)),
            (f"{p_ucx}LampSEPost", (4.85, -12.20, 2.92), (0.26, 0.26, 2.38)),
            (f"{p_ucx}LampNWPost", (-5.45, -3.05, 2.54), (0.30, 0.30, 2.74)),
            (f"{p_ucx}LampNEPost", (4.85, -3.05, 2.54), (0.30, 0.30, 2.74)),
        ])
        ucx_custom.extend([
            (f"{p_ucx}LampSWBase", mp.bm_cylinder((-5.45, -12.20, 1.40), 0.35, 0.68, 8, "Z")),
            (f"{p_ucx}LampSEBase", mp.bm_cylinder((4.85, -12.20, 1.40), 0.35, 0.68, 8, "Z")),
            (f"{p_ucx}LampNWBase", mp.bm_cylinder((-5.45, -3.05, 0.77), 0.41, 0.82, 8, "Z")),
            (f"{p_ucx}LampNEBase", mp.bm_cylinder((4.85, -3.05, 0.77), 0.41, 0.82, 8, "Z")),
        ])
    if stage >= 6:
        ucx_custom.extend([
            (f"{p_ucx}BrazierBase", mp.bm_cylinder((0.0, -10.35, 0.80), 1.42, 0.88, 8, "Z", radius2=1.18)),
            (f"{p_ucx}BrazierBowl", mp.bm_cylinder((0.0, -10.35, 1.89), 1.34, 1.30, 8, "Z", radius2=1.44)),
        ])

    _validate_clearances(ucx_boxes, mesh_name=mesh_name, ucx_custom=ucx_custom)

    foot_sockets = [
        ("foot_01", (3.95, 1.25, 1.00)),
        ("foot_02", (3.95, 8.10, 1.00)),
        ("foot_03", (4.85, -12.20, 0.96)),
        ("foot_04", (-5.45, -12.20, 0.96)),
        ("foot_05", (-6.95, 1.85, 1.00)),
        ("foot_06", (-6.95, 8.15, 1.00)),
    ]
    foot_enclosures = {
        "foot_01": (-4.55, 4.65, 0.04, 8.75, 1.30),
        "foot_02": (-4.55, 4.65, 0.04, 8.75, 1.30),
        "foot_03": (4.26, 5.44, -12.79, -11.61, 1.08),
        "foot_04": (-6.04, -4.86, -12.79, -11.61, 1.08),
        "foot_05": (-7.65, -4.45, 1.15, 8.85, 1.30),
        "foot_06": (-7.65, -4.45, 1.15, 8.85, 1.30),
    }
    for sname, (sx_f, sy_f, _sz_f) in foot_sockets:
        ex0, ex1, ey0, ey1, ez1 = foot_enclosures[sname]
        assert min(
            (sx_f - 0.46) - ex0,
            ex1 - (sx_f + 0.46),
            (sy_f - 0.40) - ey0,
            ey1 - (sy_f + 0.40),
            ez1 - 0.76,
        ) >= 0.12, f"{sname} violates >=0.12m enclosure margin inside {foot_enclosures[sname]}"

    markers = [
        _make_marker(ref_col, f"Marker_{pname}", (px, py, 2.20), (0.42, 1.80, 0.0), (0.1, 1.0, 0.25, 0.55), shape="cyl")
        for pname, (px, py, _pz) in PLAYER_STARTS
    ]

    emit_icons = (stage == 6) and (not skip_icons_and_qa)
    _finalize_hub_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((-20.5, -24.5, 16.5)),
        target=target,
        lights=KEEP_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=(ICON_DIR / "T_Icon_TheKeep_HUB_256.png") if emit_icons else None,
        icon_512=(ICON_DIR / "T_Icon_TheKeep_HUB_512.png") if emit_icons else None,
        cam_lens=38.0,
        poly_budget=50000,
        qa_out=(QA_DIR / "QA_SM_FF_TheKeep_HUB.png") if emit_icons else None,
        sockets=foot_sockets,
        ghost_obj=ghost,
        extra_context_objs=markers,
        ucx_custom=ucx_custom,
    )


# ---------------------------------------------------------------------------
# 3. Wide Assembled + True First-Person Eye-Level Close-Up QA Renders
# ---------------------------------------------------------------------------

def _render_assembled_and_closeups() -> None:
    """Render both 2x2 Wide Assembled QA and 2x2 First-Person Eye-Level Close-Ups matching player screenshots."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    toolkit.configure_fast_cycles_device(sc)
    sc.cycles.samples = 36
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 640
    sc.render.resolution_y = 640
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QAWorld")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.95

    for lname, loc, energy, lsize in KEEP_LIGHTS:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = lsize
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        toolkit._point_at(lo, Vector((0.0, 0.0, 3.0)))
        sc.collection.objects.link(lo)
    hall_ld = bpy.data.lights.new("QA_Hall_Interior_Fill", type="AREA")
    hall_ld.energy = 650.0
    hall_ld.size = 4.5
    hall_ld.color = (1.0, 0.90, 0.76)
    hall_lo = bpy.data.objects.new("QA_Hall_Interior_Fill", hall_ld)
    hall_lo.location = Vector((-0.5, 4.4, 4.3))
    toolkit._point_at(hall_lo, Vector((1.2, 4.4, 1.8)))
    sc.collection.objects.link(hall_lo)

    def _append_blend_hero(blend_path: Path, obj_name: str, loc: tuple[float, float, float]) -> bpy.types.Object:
        with bpy.data.libraries.load(str(blend_path), link=False) as (_df, dt):
            dt.objects = [obj_name]
        o = bpy.data.objects[obj_name]
        sc.collection.objects.link(o)
        o.location = Vector(loc)
        return o

    _append_blend_hero(BLEND_DIR / "SM_FF_TheKeep_HUB.blend", "SM_FF_TheKeep_HUB", (0.0, 0.0, 0.0))
    _append_blend_hero(BLEND_DIR / "SM_FF_HubWorkbench.blend", "SM_FF_HubWorkbench", (0.10, -5.40, 0.45))
    _append_blend_hero(BLEND_DIR / "SM_FF_HubTerminal.blend", "SM_FF_HubTerminal", (0.0, 0.0, -0.666))
    for i, gx in enumerate((-1.90, 1.90)):
        with bpy.data.libraries.load(str(BLEND_DIR / "SM_FF_HubHearthBurner.blend"), link=False) as (_df, dt):
            dt.objects = ["SM_FF_HubHearthBurner"]
        ho = dt.objects[0]
        ho.name = f"HearthBurner_{i}"
        sc.collection.objects.link(ho)
        ho.location = Vector((gx, 10.985, 0.90))
    _append_blend_hero(BLEND_DIR / "SM_FF_HubStorageBox.blend", "SM_FF_HubStorageBox", (-3.40, -0.60, 0.70))

    caps = [
        _make_marker(sc.collection, f"Cap_{pname}", (px, py, 2.20), (0.38, 1.80, 0.0), (0.15, 0.95, 0.25, 0.75), shape="cyl")
        for pname, (px, py, _) in PLAYER_STARTS
    ]
    interact_markers = [
        _make_marker(sc.collection, "Marker_PottyProxy", (3.669, 0.920, 2.130), (0.14, 0.14, 0.14), (0.2, 0.85, 1.0, 0.85), shape="cyl"),
        _make_marker(sc.collection, "Marker_FlushProxy", (3.752, 0.523, 2.400), (0.14, 0.14, 0.14), (1.0, 0.8, 0.15, 0.85)),
        _make_marker(sc.collection, "Marker_InteractBox", (0.460, 7.720, 2.450), (0.14, 0.14, 0.14), (0.25, 0.95, 0.85, 0.85)),
    ]

    cam_d = bpy.data.cameras.new("AssembledCam")
    cam = bpy.data.objects.new("AssembledCam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def _render_grid(view_specs, out_path: Path):
        panels = []
        with tempfile.TemporaryDirectory() as tmp:
            for spec in view_specs:
                vname, loc, tgt, lens, show_caps = spec[:5]
                show_interact = spec[5] if len(spec) > 5 else False
                for c in caps:
                    c.hide_render = not show_caps
                for m in interact_markers:
                    m.hide_render = not show_interact
                cam.location = loc
                cam.data.lens = lens
                toolkit._point_at(cam, tgt)
                p = Path(tmp) / f"{vname}.png"
                sc.render.filepath = str(p)
                bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(str(p), check_existing=False)
                panels.append(np.array(im.pixels[:], dtype=np.float32).reshape((640, 640, 4))[::-1, :, :])
                bpy.data.images.remove(im)
        row0 = np.concatenate([panels[0], panels[1]], axis=1)
        row1 = np.concatenate([panels[2], panels[3]], axis=1)
        grid = np.concatenate([row0, row1], axis=0)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.clip(np.round(grid * 255.0), 0, 255).astype(np.uint8), mode="RGBA").save(out_path)
        print(f"[OK] Rendered 2x2 QA -> {out_path}", flush=True)

    wide_views = [
        ("sw_hero", Vector((-20.5, -24.5, 16.5)), Vector((-0.2, 0.0, 3.0)), 38.0, False),
        ("ne_rear", Vector((20.0, 23.0, 15.0)), Vector((0.0, 1.5, 3.2)), 38.0, False),
        ("courtyard", Vector((-7.5, -16.5, 11.5)), Vector((0.0, -4.5, 1.8)), 34.0, False),
        ("south_facade", Vector((4.5, -14.5, 5.2)), Vector((-0.2, 0.8, 3.6)), 32.0, False),
    ]
    _render_grid(wide_views, QA_DIR / "QA_HUB_Assembled_New.png")

    # Match user's exact 4 in-game Satisfactory screenshot perspectives!
    fpv_views = [
        ("fpv_west_portal", Vector((-7.3, 4.8, 2.8)), Vector((-4.2, 4.9, 2.6)), 26.0, True),
        ("fpv_west_stairs", Vector((-7.4, -2.8, 2.3)), Vector((-2.5, 2.8, 4.6)), 26.0, False),
        ("fpv_rear_burners", Vector((-0.2, 16.2, 2.8)), Vector((0.0, 9.5, 3.6)), 26.0, False),
        ("fpv_interior_hall", Vector((-6.2, 5.0, 2.9)), Vector((3.2, 4.9, 2.4)), 24.0, True),
    ]
    _render_grid(fpv_views, QA_DIR / "QA_HUB_FirstPerson_Closeups.png")

    interior_views = [
        ("interior_privy", Vector((-0.2, 2.8, 2.75)), Vector((3.70, 1.00, 2.10)), 26.0, False, True),
        ("interior_wardrobe", Vector((0.45, 5.2, 2.55)), Vector((0.46, 8.00, 2.45)), 26.0, False, True),
        ("rear_hearth_closeup", Vector((0.0, 15.6, 2.8)), Vector((0.0, 11.0, 2.40)), 26.0, False, False),
        ("interior_wide", Vector((-3.8, 5.0, 3.05)), Vector((2.20, 4.60, 2.15)), 22.0, True, False),
    ]
    _render_grid(interior_views, QA_DIR / "QA_HUB_Interior_Props.png")


def _render_stages_qa_sheet() -> None:
    """Render a 3x2 Cycles hero QA contact sheet across progressive HUB Stages 1..6."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    toolkit.configure_fast_cycles_device(sc)
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    pw, ph = 640, 480
    sc.render.resolution_x = pw
    sc.render.resolution_y = ph
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QAStagesWorld")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.95

    for lname, loc, energy, lsize in KEEP_LIGHTS:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = lsize
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        toolkit._point_at(lo, Vector((0.0, 0.0, 3.0)))
        sc.collection.objects.link(lo)

    def _append_blend_hero(blend_path: Path, obj_name: str, new_name: str, loc: tuple[float, float, float]) -> bpy.types.Object:
        with bpy.data.libraries.load(str(blend_path), link=False) as (_df, dt):
            dt.objects = [obj_name]
        o = dt.objects[0]
        o.name = new_name
        sc.collection.objects.link(o)
        o.location = Vector(loc)
        return o

    stage_objs: list[bpy.types.Object] = []
    for s in range(1, 7):
        bname = "SM_FF_TheKeep_HUB" if s == 6 else f"SM_FF_TheKeep_HUB_Stg0{s}"
        obj = _append_blend_hero(BLEND_DIR / f"{bname}.blend", bname, f"QA_{bname}", (0.0, 0.0, 0.0))
        obj.hide_render = True
        stage_objs.append(obj)

    wb = _append_blend_hero(BLEND_DIR / "SM_FF_HubWorkbench.blend", "SM_FF_HubWorkbench", "QA_WB", (0.10, -5.40, 0.45))
    term = _append_blend_hero(BLEND_DIR / "SM_FF_HubTerminal.blend", "SM_FF_HubTerminal", "QA_Term", (0.0, 0.0, -0.666))
    stor = _append_blend_hero(BLEND_DIR / "SM_FF_HubStorageBox.blend", "SM_FF_HubStorageBox", "QA_Stor", (-3.40, -0.60, 0.70))
    hb1 = _append_blend_hero(BLEND_DIR / "SM_FF_HubHearthBurner.blend", "SM_FF_HubHearthBurner", "QA_HB1", (-1.90, 10.985, 0.90))
    hb2 = _append_blend_hero(BLEND_DIR / "SM_FF_HubHearthBurner.blend", "SM_FF_HubHearthBurner", "QA_HB2", (1.90, 10.985, 0.90))

    cam_d = bpy.data.cameras.new("StagesCam")
    cam_d.lens = 36.0
    cam = bpy.data.objects.new("StagesCam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = Vector((-21.0, -24.5, 16.5))
    toolkit._point_at(cam, Vector((-0.2, 0.0, 3.0)))

    stage_meta = [
        (0, False, False, False, "Stage 1 (Initial): Camp Platform + Terminal & Workbench"),
        (1, True, False, False, "Stage 2 (Upgrade 1): Masonry Base & Curbs + Storage Chest"),
        (2, True, True, False, "Stage 3 (Upgrade 2): Tudor Walls & Portal + Hearth Burner #1"),
        (3, True, True, False, "Stage 4 (Upgrade 3): Slate Roof, Chimney & Ladder + Quarters"),
        (4, True, True, True, "Stage 5 (Upgrades 4-5): Wardrobe, Privy, Lamps + Burner #2"),
        (5, True, True, True, "Stage 6 (Upgrade 6): Brazier, Finials & Chimney Pots Complete"),
    ]

    panels: list[Image.Image] = []
    with tempfile.TemporaryDirectory() as tmp:
        for idx, show_stor, show_hb1, show_hb2, label in stage_meta:
            for si, so in enumerate(stage_objs):
                so.hide_render = (si != idx)
            wb.hide_render = False
            term.hide_render = False
            stor.hide_render = not show_stor
            hb1.hide_render = not show_hb1
            hb2.hide_render = not show_hb2
            p = Path(tmp) / f"stg_{idx + 1}.png"
            sc.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            with Image.open(p) as im:
                panels.append(im.convert("RGBA"))

    pad = 16
    cap_h = 34
    cols, rows = 3, 2
    grid_w = cols * pw + (cols + 1) * pad
    grid_h = rows * (ph + cap_h) + (rows + 1) * pad + 44
    sheet = Image.new("RGBA", (grid_w, grid_h), (43, 46, 52, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 22)
        font_cap = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_cap = ImageFont.load_default()

    draw.text((pad, 12), "The Keep (HUB) - Progressive Phase 0 Construction (Stages 1 to 6)", font=font_title, fill=(238, 234, 224, 255))
    for i, (_, _, _, _, label) in enumerate(stage_meta):
        r, c = divmod(i, cols)
        x0 = pad + c * (pw + pad)
        y0 = 48 + pad + r * (ph + cap_h + pad)
        sheet.paste(panels[i], (x0, y0))
        draw.rectangle((x0, y0 + ph, x0 + pw, y0 + ph + cap_h), fill=(32, 35, 40, 255))
        draw.text((x0 + 10, y0 + ph + 7), label, font=font_cap, fill=(234, 228, 212, 255))

    out_artifact = Path("/home/drakkhis/.gemini/antigravity/brain/40c41280-b826-4364-a142-2be8f5aa94f5/QA_HUB_Stages_1to6.png")
    out_artifact.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_artifact, format="PNG")
    out_qa = QA_DIR / "QA_HUB_Stages_1to6.png"
    out_qa.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_qa, format="PNG")
    print(f"[OK] Rendered 3x2 progressive stages QA -> {out_artifact}", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    pbr_sets = pack_hub_pbr_sets()
    if "--stage56" in argv:
        build_the_keep_hub(pbr_sets, stage=5, skip_icons_and_qa=True)
        build_the_keep_hub(pbr_sets, stage=6, skip_icons_and_qa=True)
        return 0
    if "--stage6" in argv:
        build_the_keep_hub(pbr_sets, stage=6, skip_icons_and_qa=False)
        return 0
    if "--stages" in argv:
        for stg in range(1, 6):
            build_the_keep_hub(pbr_sets, stage=stg, skip_icons_and_qa=True)
        build_the_keep_hub(pbr_sets, stage=6, skip_icons_and_qa=True)
        _render_stages_qa_sheet()
        return 0

    build_hub_terminal(pbr_sets)
    build_hub_workbench(pbr_sets)
    build_hub_hearth_burner(pbr_sets)
    for stg in range(1, 6):
        build_the_keep_hub(pbr_sets, stage=stg, skip_icons_and_qa=True)
    build_the_keep_hub(pbr_sets, stage=6, skip_icons_and_qa=False)
    _render_assembled_and_closeups()
    _render_stages_qa_sheet()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
