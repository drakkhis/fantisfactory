#!/usr/bin/env python3
"""
Blender 5.3.0 Option B Railway Stations, Freight Platforms, Catwalk & Buffer Stop Builder
(TRELLIS.2 img2mesh kitbash pieces 05..08 + Exact Port/Socket/Ladder Geometry).

Builds, validates, exports FBX, renders icons & 4-panel QA sheets (with vanilla ghost
+ 3D port/power/ladder alignment markers) for all 6 Option B assets:
  1. SM_FF_GrandRailwayTerminal    (Build_TrainStation_C,          12 sockets, <= 12k tris)
  2. SM_FF_SolidFreightPlatform    (Build_TrainDockingStation_C,   12 sockets, 4 conveyor ports, <= 12k tris)
  3. SM_FF_FluidFreightPlatform    (Build_TrainDockingStationLiquid_C [SM_DockingPlatform_02], 12 sockets, 4 pipe ports, <= 12k tris)
  4. SM_FF_StoneRailPlatform       (Build_TrainPlatformEmpty_C,    12 sockets, <= 5k tris)
  5. SM_FF_CatwalkRailPlatform     (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C, <= 5k tris)
  6. SM_FF_IronBufferStop          (Build_RailroadEndStop_C,       <= 5k tris)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_stations_img2mesh.py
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
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import build_t6_railways_img2mesh as rail  # noqa: E402

PILOT_DIR = rail.PILOT_DIR
TEX_OUT_DIR = rail.TEX_OUT_DIR
BLEND_DIR = rail.BLEND_DIR
EXPORT_DIR = rail.EXPORT_DIR
ICON_DIR = rail.ICON_DIR
QA_DIR = rail.QA_DIR
RAW_GLB_ROOT = REPO_ROOT / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame" / "Buildable"

STATION_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -38.0, 36.0)), 42000.0, 20.0),
    ("Studio_Fill_Light", Vector((-32.0, -26.0, 22.0)), 18000.0, 24.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 30.0)), 22000.0, 20.0),
]

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 18000.0, 14.0),
    ("Studio_Fill_Light", Vector((-20.0, -16.0, 14.0)), 8000.0, 16.0),
    ("Studio_Rim_Light", Vector((-16.0, 22.0, 20.0)), 11000.0, 14.0),
]


def _ue_sockets(pts: list[tuple[str, float, float, float]]) -> list[tuple[str, tuple[float, float, float]]]:
    """Convert UE (x, y, z) cm coordinates to Blender (+x/100, -y/100, +z/100) meters."""
    return [(n, (x / 100.0, -y / 100.0, z / 100.0)) for n, x, y, z in pts]


STATION_SOCKETS = _ue_sockets([
    ("Foot_01", 758.0, 728.4, 68.2), ("Foot_02", 758.3, 1081.9, 68.2),
    ("Foot_03", -789.7, 1087.4, 68.2), ("Foot_04", -790.1, 732.8, 68.2),
    ("Foot_05", 760.5, -733.3, 68.2), ("Foot_06", 760.5, -1082.9, 68.2),
    ("foot_07", -790.1, -731.6, 68.2), ("foot_08", 760.5, -1437.9, 68.2),
    ("foot_09", 758.3, 1436.9, 68.2), ("foot_10", -789.7, 1437.4, 68.2),
    ("foot_11", -790.1, -1081.6, 68.2), ("foot_12", -790.1, -1441.6, 68.2),
])

SOLID_DOCK_SOCKETS = _ue_sockets([
    ("Foot_01", 767.3, 727.3, 68.3), ("Foot_02", 767.3, 1083.3, 68.3),
    ("Foot_03", 767.3, 1438.3, 68.3), ("Foot_04", -771.3, 1442.3, 68.3),
    ("Foot_05", 767.3, -1083.1, 68.3), ("Foot_06", -771.3, 733.1, 68.3),
    ("foot_07", -771.3, 1082.3, 68.3), ("foot_08", -771.3, -723.1, 68.3),
    ("foot_09", -771.3, -1092.0, 68.3), ("foot_10", 767.3, -730.9, 68.3),
    ("foot_11", 767.3, -1438.1, 68.3), ("foot_12", -771.3, -1437.0, 68.3),
])

FLUID_DOCK_SOCKETS = _ue_sockets([
    ("Foot_01", 760.0, -735.0, 70.0), ("Foot_02", 760.0, -1085.0, 70.0),
    ("Foot_03", 760.0, -1445.0, 70.0), ("Foot_04", 760.0, 725.0, 70.0),
    ("Foot_05", 760.0, 1085.0, 70.0), ("Foot_06", 760.0, 1440.0, 70.0),
    ("foot_07", -790.0, 1435.0, 70.0), ("foot_08", -790.0, 1085.0, 70.0),
    ("foot_09", -790.0, 725.0, 70.0), ("foot_10", -790.0, -735.0, 70.0),
    ("foot_11", -790.0, -1085.0, 70.0), ("foot_12", -790.0, -1435.0, 70.0),
])

EMPTY_PLATFORM_SOCKETS = _ue_sockets([
    ("Foot_01", 761.4, 727.8, 70.1), ("Foot_02", 761.4, 1086.5, 70.1),
    ("Foot_03", -791.8, 1086.5, 70.1), ("Foot_04", -791.8, 731.5, 70.1),
    ("Foot_05", -786.8, -719.8, 70.1), ("Foot_06", -791.8, -1078.2, 70.1),
    ("foot_07", 761.5, -1083.2, 70.1), ("foot_08", 761.5, -733.0, 70.1),
    ("foot_09", 761.5, -1438.2, 70.1), ("foot_10", 761.4, 1436.5, 70.1),
    ("foot_11", -791.8, -1438.2, 70.1), ("foot_12", -791.8, 1436.5, 70.1),
])


# ---------------------------------------------------------------------------
# Texture Packing for 4 Kitbash Pieces (05..08)
# ---------------------------------------------------------------------------

def pack_kitbash_pbr_sets() -> dict[str, tuple[Path, Path, Path]]:
    """Pack raw TRELLIS.2 PNG outputs (05..08) into 2048x2048 BaseColor, NormalDX, ORM."""
    TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = {
        "M_FF_RailKitCrane": ("05_kit_gantry_crane_trellis2", "T_FF_RailKitCrane"),
        "M_FF_RailKitConsole": ("06_kit_control_console_trellis2", "T_FF_RailKitConsole"),
        "M_FF_RailKitArch": ("07_kit_station_archway_trellis2", "T_FF_RailKitArch"),
        "M_FF_RailKitPillar": ("08_kit_fluted_pillar_trellis2", "T_FF_RailKitPillar"),
    }
    resolved: dict[str, tuple[Path, Path, Path]] = {}
    for mat_name, (src_stem, tex_prefix) in specs.items():
        bc_src = PILOT_DIR / f"{src_stem}_BaseColor.png"
        nx_src = PILOT_DIR / f"{src_stem}_Normal.png"
        rg_src = PILOT_DIR / f"{src_stem}_Roughness.png"
        mt_src = PILOT_DIR / f"{src_stem}_Metallic.png"
        ao_src = PILOT_DIR / f"{src_stem}_AO.png"
        for p in (bc_src, nx_src, rg_src, mt_src, ao_src):
            if not p.exists():
                raise FileNotFoundError(f"Missing kitbash img2mesh map: {p}")

        bc_out = TEX_OUT_DIR / f"{tex_prefix}_BaseColor.png"
        nx_out = TEX_OUT_DIR / f"{tex_prefix}_NormalDX.png"
        orm_out = TEX_OUT_DIR / f"{tex_prefix}_ORM.png"

        with Image.open(bc_src) as im_bc:
            im_bc = im_bc.convert("RGB")
            w, h = im_bc.size
            im_bc.save(bc_out, format="PNG")
        with Image.open(nx_src) as im_nx:
            im_nx.convert("RGB").resize((w, h), Image.Resampling.LANCZOS).save(nx_out, format="PNG")
        with (
            Image.open(ao_src) as im_ao,
            Image.open(rg_src) as im_rg,
            Image.open(mt_src) as im_mt,
        ):
            r_ao = np.asarray(im_ao.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            g_rg = np.asarray(im_rg.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            b_mt = np.asarray(im_mt.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            Image.fromarray(np.stack([r_ao, g_rg, b_mt], axis=-1), mode="RGB").save(orm_out, format="PNG")

        resolved[mat_name] = (bc_out, nx_out, orm_out)
        print(f"[OK] Packed 2K DX PBR set {tex_prefix} -> {TEX_OUT_DIR}", flush=True)
    return resolved


# ---------------------------------------------------------------------------
# Scene & Kitbash Instancing Helpers (Preserving UVMap on All Pieces!)
# ---------------------------------------------------------------------------

def _open_station_scene(
    kit_pbr_sets: dict[str, tuple[Path, Path, Path]],
    lights: list[tuple[str, Vector, float, float]],
) -> tuple[bpy.types.Collection, bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    for mat_name, (bc, nx, orm) in kit_pbr_sets.items():
        mats[mat_name] = toolkit._build_pbr_material_from_paths(mat_name, bc, nx, orm)

    scene = bpy.context.scene
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "AgX"

    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is None:
            ld = bpy.data.lights.new(lname, type="AREA")
            lo = bpy.data.objects.new(lname, ld)
            toolkit._link_exclusively(lo, toolkit._get_or_create_collection("Studio_Icon_Rig"))
        lo.location = loc
        lo.data.energy = energy
        lo.data.size = lsize
        toolkit._point_at(lo, Vector((0.0, 0.0, 4.0)))
    return export_col, ref_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    texels_per_meter: float = 0.25,
    bevel: float = 0.015,
    smooth: bool = True,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    """Create procedural part with clean world-space box UV on UVMap so joining with img2mesh preserves UV0."""
    obj = mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=42.0,
        recalc_normals=recalc_normals,
    )
    if len(obj.data.uv_layers) == 0:
        mp.apply_box_uv(obj.data, texels_per_meter=texels_per_meter, strip_tag=False)
    obj.data.uv_layers[0].name = "UVMap"
    return obj


def _make_kit_template(
    glb_path: Path,
    name: str,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    target_tris: int,
) -> bpy.types.Object:
    """Import, bake transforms, decimate once while preserving UVMap, and return clean template."""
    obj = rail._import_glb_baked(glb_path, name, col)
    rail._assign_single_material(obj, mat)
    rail._decimate_preserve_uv(obj, target_tris)
    obj.data.uv_layers[0].name = "UVMap"
    return obj


def _spawn_kit_instance(
    template: bpy.types.Object,
    name: str,
    col: bpy.types.Collection,
    scale_xyz: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bottom_z: float | None = None,
    center_xy: tuple[float, float] | None = None,
    world_offset: tuple[float, float, float] | None = None,
) -> bpy.types.Object:
    """Duplicate decimated kitbash template and bake scale/rotation/translation into mesh data."""
    obj = template.copy()
    obj.data = template.data.copy()
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    toolkit._link_exclusively(obj, col)

    # First normalize base min.z -> 0 and XY centered so placement is exact
    bmin, bmax = rail._bounds(obj)
    obj.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), -bmin.z)))
    obj.data.transform(Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0)))
    if any(abs(a) > 1e-4 for a in rot_deg):
        obj.data.transform(Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4())

    bmin2, bmax2 = rail._bounds(obj)
    dx, dy, dz = 0.0, 0.0, 0.0
    if center_xy is not None:
        dx = center_xy[0] - 0.5 * (bmin2.x + bmax2.x)
        dy = center_xy[1] - 0.5 * (bmin2.y + bmax2.y)
    if bottom_z is not None:
        dz = bottom_z - bmin2.z
    if world_offset is not None:
        dx += world_offset[0]
        dy += world_offset[1]
        dz += world_offset[2]
    obj.data.transform(Matrix.Translation((dx, dy, dz)))
    obj.data.update()
    return obj


def _fit_kit_target_dims(
    template: bpy.types.Object,
    target_size_xyz: tuple[float, float, float],
) -> tuple[float, float, float]:
    bmin, bmax = rail._bounds(template)
    ext = bmax - bmin
    return (
        target_size_xyz[0] / max(ext.x, 1e-4),
        target_size_xyz[1] / max(ext.y, 1e-4),
        target_size_xyz[2] / max(ext.z, 1e-4),
    )


def _add_marker(
    ref_col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    rgba: tuple[float, float, float, float],
    shape: str = "box",
    axis: str = "Y",
) -> bpy.types.Object:
    """Create bright non-exported QA alignment marker rendered only in QA panel 4."""
    mat_name = f"Mat_Marker_{name}"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Emission Color"].default_value = rgba
    bsdf.inputs["Emission Strength"].default_value = 3.5
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if shape == "cyl":
        bm = mp.bm_cylinder(loc, size[0], size[1], 14, axis)
    else:
        bm = mp.bm_box(loc, size)
    obj = mp.create_part(name, bm, mat, ref_col, bevel_width=0.0, smooth=False)
    obj.hide_render = True
    return obj


def _finalize_station_hero(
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
    icon_256: Path,
    icon_512: Path,
    cam_lens: float,
    qa_out: Path,
    ghost_obj: bpy.types.Object,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    marker_objs: list[bpy.types.Object] | None = None,
    port_cam_override: tuple[Vector, Vector, float] | None = None,
    budget: int = 12000,
) -> None:
    """Join parts preserving UVMap, apply Lightmap UV1, add sockets/UCX, export FBX, render icon & 4-panel QA."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        if len(o.data.uv_layers) == 0:
            mp.apply_box_uv(o.data, texels_per_meter=0.45, strip_tag=False)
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
    print(f"[{mesh_name}] Joined tris={tris} (budget {budget})", flush=True)
    if tris > budget:
        raise RuntimeError(f"{mesh_name} exceeded tri budget: {tris} > {budget}")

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
    print(
        f"[OK] {mesh_name}: tris={tris}, size=({ext.x:.2f} x {ext.y:.2f} x {ext.z:.2f}), "
        f"min=({bmin.x:.2f}, {bmin.y:.2f}, {bmin.z:.2f}), max=({bmax.x:.2f}, {bmax.y:.2f}, {bmax.z:.2f}), "
        f"mats={len(hero.data.materials)}, uvs={[u.name for u in hero.data.uv_layers]}",
        flush=True,
    )

    ghost_name = ghost_obj.name
    marker_names = [m.name for m in (marker_objs or [])]

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    if toolkit.cmd_validate_export(blend_out, fbx_out) != 0:
        raise RuntimeError(f"FBX export validation failed for {mesh_name}")

    toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
    _render_station_qa(
        blend_out,
        qa_out,
        cam_loc,
        target,
        cam_lens,
        ghost_name=ghost_name,
        marker_names=marker_names,
        port_cam_override=port_cam_override,
    )


def _render_station_qa(
    blend_path: Path,
    qa_out: Path,
    cam_loc: Vector,
    target: Vector,
    cam_lens: float,
    ghost_name: str,
    marker_names: list[str],
    port_cam_override: tuple[Vector, Vector, float] | None,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False
    cam = bpy.data.objects["Studio_Icon_Camera"]
    scene.camera = cam

    world = scene.world
    if world and world.use_nodes:
        nt = world.node_tree
        bg = nt.nodes.get("Background")
        out_w = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        if bg is not None and out_w is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            cam_bg = nt.nodes.new("ShaderNodeBackground")
            cam_bg.inputs["Color"].default_value = (0.045, 0.050, 0.058, 1.0)
            cam_bg.inputs["Strength"].default_value = 1.0
            mix_s = nt.nodes.new("ShaderNodeMixShader")
            for lk in list(out_w.inputs["Surface"].links):
                nt.links.remove(lk)
            nt.links.new(lp.outputs["Is Camera Ray"], mix_s.inputs["Fac"])
            nt.links.new(bg.outputs["Background"], mix_s.inputs[1])
            nt.links.new(cam_bg.outputs["Background"], mix_s.inputs[2])
            nt.links.new(mix_s.outputs["Shader"], out_w.inputs["Surface"])

    ghost_obj = bpy.data.objects.get(ghost_name)
    marker_objs = [bpy.data.objects[n] for n in marker_names if n in bpy.data.objects]

    off = cam_loc - target
    rot_rear = Matrix.Rotation(math.radians(150.0), 3, "Z") @ off
    side_dist = math.hypot(off.x, off.y)
    panel2_loc, panel2_tgt, panel2_lens = (
        port_cam_override
        if port_cam_override is not None
        else (Vector((target.x, target.y - side_dist * 0.94, target.z + 1.0)), target, cam_lens)
    )
    panel4_loc, panel4_tgt, panel4_lens = (
        (port_cam_override[0] + Vector((4.5, -2.0, 2.5)), port_cam_override[1], port_cam_override[2])
        if port_cam_override is not None
        else (cam_loc, target, cam_lens)
    )
    views = [
        ("hero", cam_loc, target, cam_lens, False),
        ("front_port", panel2_loc, panel2_tgt, panel2_lens, False),
        ("rear", target + rot_rear, target, cam_lens, False),
        ("overlay_markers", panel4_loc, panel4_tgt, panel4_lens, True),
    ]

    panels: list[np.ndarray] = []
    with tempfile.TemporaryDirectory() as tmp:
        for vname, loc, tgt, lens, show_ctx in views:
            if ghost_obj is not None:
                ghost_obj.hide_render = not show_ctx
            for mo in marker_objs:
                mo.hide_render = not show_ctx
            cam.location = loc
            cam.data.lens = lens
            toolkit._point_at(cam, tgt)
            p = Path(tmp) / f"{vname}.png"
            scene.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(p), check_existing=False)
            panels.append(np.array(im.pixels[:], dtype=np.float32).reshape((512, 512, 4))[::-1, :, :])
            bpy.data.images.remove(im)

    div = np.full((512, 4, 4), (0.16, 0.17, 0.19, 1.0), dtype=np.float32)
    strip = np.concatenate([panels[0], div, panels[1], div, panels[2], div, panels[3]], axis=1)
    qa_out.parent.mkdir(parents=True, exist_ok=True)
    h, w, _ = strip.shape
    out_im = bpy.data.images.new("QA_Strip", width=w, height=h, alpha=True)
    out_im.pixels[:] = strip[::-1, :, :].ravel().tolist()
    out_im.filepath_raw = str(qa_out)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[OK] Rendered 4-panel QA -> {qa_out}", flush=True)


# ---------------------------------------------------------------------------
# Port & Platform Shared Structural Helpers
# ---------------------------------------------------------------------------

def _add_belt_port(
    parts: list[bpy.types.Object],
    prefix: str,
    xyz: tuple[float, float, float],
    is_input: bool,
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Conveyor port facing -Y flush at Y=-16.00m from Y=-15.30m wall, Z_sill <= 0.82 on lower ports."""
    px, py, pz = xyz
    stone = m["M_FF_DressedStone"]
    iron = m["M_FF_WroughtIron"]
    accent = m["M_FF_Brass"] if is_input else m["M_FF_MithrilSteel"]
    void = m["M_FF_PortVoid"]

    # Lower Z=1.00 port sill top = 0.82m (18cm clear below belt centerline Z=1.00); Upper Z=5.00 sill top = 4.82m
    sill_top = pz - 0.18
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((px, py + 0.36, sill_top - 0.11), (2.28, 0.72, 0.22)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((px, py + 0.36, pz + 1.12), (2.34, 0.72, 0.24)), iron, col, 0.015))
    parts.append(_p(f"{prefix}_TrimTop", mp.bm_box((px, py + 0.06, pz + 1.12), (2.14, 0.14, 0.16)), accent, col, 0.01))
    for sx in (-1.06, +1.06):
        parts.append(_p(f"{prefix}_Jamb_{sx:.2f}", mp.bm_box((px + sx, py + 0.36, pz + 0.41), (0.24, 0.72, 1.24)), stone, col, 0.015))
        parts.append(_p(f"{prefix}_JambTrim_{sx:.2f}", mp.bm_box((px + sx * 0.90, py + 0.06, pz + 0.41), (0.10, 0.12, 1.06)), accent, col, 0.008))

    # Recessed matte-black PortVoid at Y = -15.44 (0.56m behind flush mouth Y = -16.00)
    void_obj = mp.add_port_void_plane(parts, f"{prefix}_Void", (px, py + 0.56, pz + 0.41), 1.88, 1.18, "Y", col, thickness=0.06, mat_void=void)
    mp.apply_box_uv(void_obj.data, texels_per_meter=0.5, strip_tag=False)


def _add_pipe_port(
    parts: list[bpy.types.Object],
    prefix: str,
    xyz: tuple[float, float, float],
    is_input: bool,
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Flanged pipe port facing -Y flush at Y=-16.00m from Y=-15.40m manifold wall."""
    px, py, pz = xyz
    copper = m["M_FF_Copper"]
    flange_mat = m["M_FF_Brass"] if is_input else m["M_FF_MithrilSteel"]
    iron = m["M_FF_WroughtIron"]
    void = m["M_FF_PortVoid"]

    # Copper neck ends at Y=-15.88; Flange ring protrudes to Y=-16.00; matte-black PortVoid disc sits at Y=-15.92 (inside flange, proud of copper cap!)
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px, py + 0.37, pz), 0.44, 0.50, 10, "Y"), copper, col, bevel=0.0))
    parts.append(_p(f"{prefix}_Flange", mp.bm_tube_ring((px, py + 0.07, pz), 0.68, 0.42, 0.14, 12, "Y"), flange_mat, col, bevel=0.0))
    parts.append(_p(f"{prefix}_Collar", mp.bm_tube_ring((px, py + 0.24, pz), 0.56, 0.44, 0.12, 10, "Y"), iron, col, bevel=0.0))
    void_obj = mp.add_pipe_port_void_disc(parts, f"{prefix}_Void", (px, py + 0.08, pz), 0.43, "Y", col, thickness=0.05, segments=10, mat_void=void)
    mp.apply_box_uv(void_obj.data, texels_per_meter=0.5, strip_tag=False)


def _build_platform_base_and_gantry(
    parts: list[bpy.types.Object],
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    prefix: str,
    t_crane: bpy.types.Object,
    t_console: bpy.types.Object,
    t_pillar: bpy.types.Object,
    pillar_y_south: float,
) -> None:
    """
    Shared unobstructed track bed (Z=0..0.16), North pier (Y=+4.2..+16.95, Z=0..0.96),
    South apron stepped safely to Z=0.82 (Y=-15.96..-4.20) so Z=1.00 lower ports never clip,
    grounded gantry piers carrying twin TRELLIS.2 cranes at Z=+6.20m (hook Z>10.1m clear of trains!),
    and power arm to FGPowerConnection (0.00, -20.25, +16.65).
    """
    stone, basalt, iron, mithril, brass, gold, copper, cyan = (
        m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts.append(_p(f"{prefix}_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 8.20, 0.16)), basalt, col, 0.015))
    parts.append(_p(f"{prefix}_NorthPlat", mp.bm_box((0.0, +10.55, 0.48), (15.95, 12.70, 0.96)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_NorthCoping", mp.bm_box((0.0, +4.35, 0.98), (15.95, 0.56, 0.14)), brass, col, 0.01))
    # South apron strictly stops at Y=-15.96m and Z=0.82m (18cm below lower Z=1.00 conveyor centerline!)
    parts.append(_p(f"{prefix}_SouthApron", mp.bm_box((0.0, -10.08, 0.41), (15.95, 11.76, 0.82)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_SouthCurb", mp.bm_box((0.0, -4.35, 0.88), (15.95, 0.52, 0.14)), brass, col, 0.01))

    # Outer heavy gantry buttresses at X=+-6.45 (clear of Fluid ladder at +6.90,-12.20 AND cranes!)
    for sx in (-6.45, +6.45):
        parts.append(_p(f"{prefix}_NorthPier_{sx:.1f}", mp.bm_box((sx, +14.80, 9.00), (1.25, 1.25, 16.10)), iron, col, 0.02))
        parts.append(_p(f"{prefix}_SouthPier_{sx:.1f}", mp.bm_box((sx, -14.80, 9.00), (1.25, 1.25, 16.10)), iron, col, 0.02))
        parts.append(_p(f"{prefix}_GantryBeam_{sx:.1f}", mp.bm_box((sx, 0.0, 18.00), (1.35, 31.20, 1.35)), mithril, col, 0.02))
        parts.append(_p(f"{prefix}_GantryTrim_{sx:.1f}", mp.bm_box((sx, 0.0, 18.85), (0.95, 31.40, 0.30)), brass, col, 0.012))

    # Cross gantry bridge overhead (Z=18.2..20.1, completely clear so crane booms shine cleanly below!)
    parts.append(_p(f"{prefix}_BridgeDeck", mp.bm_box((0.0, 0.0, 19.00), (14.10, 3.60, 1.20)), iron, col, 0.02))
    parts.append(_p(f"{prefix}_BridgeCrest", mp.bm_box((0.0, 0.0, 19.85), (6.40, 3.85, 0.50)), gold, col, 0.015))
    parts.append(_p(f"{prefix}_BridgeRune", mp.bm_box((0.0, 0.0, 18.34), (4.60, 3.72, 0.28)), cyan, col, 0.0, smooth=False))
    parts.append(_p(f"{prefix}_SouthLintel", mp.bm_box((0.0, -14.80, 16.40), (14.10, 1.25, 1.25)), iron, col, 0.02))

    # Power arm to exact FGPowerConnection = (0.00, -20.25, +16.65)
    parts.append(_p(f"{prefix}_PwrArm", mp.bm_beam((0.0, -14.80, 16.40), (0.0, -20.25, 16.52), 0.34, 0.34), iron, col, 0.01))
    parts.append(_p(f"{prefix}_PwrCore", mp.bm_cylinder((0.0, -20.25, 16.52), 0.14, 0.38, 10, "Z"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_PwrRing", mp.bm_tube_ring((0.0, -20.25, 16.50), 0.30, 0.12, 0.16, 10, "Z"), gold, col, 0.0))

    # 2x TRELLIS.2 Gantry Cranes (05_kit_gantry_crane): showcased in open bay Z=7.2..17.6 (hook Z=10.5m > 7.74m train!)
    # Raw crane post is at +X (+0.29*L), boom sweeps -X. Rotate +90 deg Z -> post at +Y, boom sweeps -Y across track Y=0!
    cr_sc_n = _fit_kit_target_dims(t_crane, (10.50, 2.00, 9.60))
    parts.append(_spawn_kit_instance(
        t_crane, f"{prefix}_KitCrane_N", col, scale_xyz=cr_sc_n, rot_deg=(0.0, 0.0, +90.0),
        bottom_z=7.20, world_offset=(-4.20, +6.60, 0.0),
    ))
    parts.append(_p(f"{prefix}_CranePed_N", mp.bm_box((-4.20, +9.65, 4.10), (2.20, 2.40, 6.28)), stone, col, 0.02))
    # South crane sits atop depot roof/pier shoulder Z=9.80..17.40 (post at -Y, boom sweeps +Y over track!)
    cr_sc_s = _fit_kit_target_dims(t_crane, (10.00, 1.90, 7.80))
    parts.append(_spawn_kit_instance(
        t_crane, f"{prefix}_KitCrane_S", col, scale_xyz=cr_sc_s, rot_deg=(0.0, 0.0, -90.0),
        bottom_z=9.80, world_offset=(+4.40, -6.20, 0.0),
    ))
    parts.append(_p(f"{prefix}_CranePed_S", mp.bm_box((+4.40, -9.10, 5.30), (2.10, 2.30, 8.98)), stone, col, 0.02))

    # 2x Fluted Pillars flanking South front corners cleanly OUTSIDE belt/pipe bays (X=+-6.90 for Solid, +-5.80 for Fluid)
    px_f = 6.85 if prefix == "SFP" else 5.75
    pil_sc = _fit_kit_target_dims(t_pillar, (1.15, 1.15, 8.60))
    for sign_x in (-1.0, 1.0):
        parts.append(_spawn_kit_instance(
            t_pillar, f"{prefix}_KitPillar_{sign_x:.0f}", col, scale_xyz=pil_sc,
            bottom_z=0.82, center_xy=(sign_x * px_f, pillar_y_south),
        ))

    # 1x Arcane Control Console on North boarding pier facing track (-Y)
    con_sc = _fit_kit_target_dims(t_console, (2.60, 1.15, 1.75))
    parts.append(_spawn_kit_instance(
        t_console, f"{prefix}_KitConsole", col, scale_xyz=con_sc, rot_deg=(0.0, 0.0, 0.0),
        bottom_z=0.96, center_xy=(-2.80, +8.60),
    ))


# ---------------------------------------------------------------------------
# 1. SM_FF_GrandRailwayTerminal (Build_TrainStation_C)
# ---------------------------------------------------------------------------

def build_grand_railway_terminal(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STATION_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "Train" / "Station" / "Mesh" / "SM_Trainstation_01.glb",
        ref_col,
        "Vanilla_SM_Trainstation_01",
        ensure_x_long=False,
    )
    t_arch = _make_kit_template(PILOT_DIR / "07_kit_station_archway_trellis2.glb", "TPL_Arch", mats["M_FF_RailKitArch"], ref_col, 1600)
    t_pillar = _make_kit_template(PILOT_DIR / "08_kit_fluted_pillar_trellis2.glb", "TPL_Pillar", mats["M_FF_RailKitPillar"], ref_col, 450)
    t_console = _make_kit_template(PILOT_DIR / "06_kit_control_console_trellis2.glb", "TPL_Console", mats["M_FF_RailKitConsole"], ref_col, 700)
    for t in (t_arch, t_pillar, t_console):
        t.hide_render = True

    stone, brick, basalt, iron, mithril, brass, gold, oak, ember, cyan = (
        mats["M_FF_DressedStone"], mats["M_FF_CastleBrick"], mats["M_FF_DarkBasalt"],
        mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"],
        mats["M_FF_SunGold"], mats["M_FF_WarmOak"], mats["M_FF_EmberGlow"], mats["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Center track ballast + flanking dressed-stone boarding decks + outer castle-brick arcade walls
    parts.append(_p("Stn_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 8.20, 0.16)), basalt, export_col, 0.015))
    for sy_s in (-1.0, 1.0):
        yc = sy_s * 10.55
        parts.append(_p(f"Stn_PlatDeck_{sy_s:.0f}", mp.bm_box((0.0, yc, 0.48), (15.95, 12.70, 0.96)), stone, export_col, 0.02))
        parts.append(_p(f"Stn_PlatCoping_{sy_s:.0f}", mp.bm_box((0.0, yc - sy_s * 6.20, 0.98), (15.95, 0.62, 0.14)), brass, export_col, 0.01))
        parts.append(_p(f"Stn_OuterWall_{sy_s:.0f}", mp.bm_box((0.0, sy_s * 16.05, 6.10), (15.90, 1.35, 10.60)), brick, export_col, 0.025))
        parts.append(_p(f"Stn_Cornice_{sy_s:.0f}", mp.bm_box((0.0, sy_s * 16.05, 11.55), (16.20, 1.65, 0.45)), basalt, export_col, 0.02))
        # Ladder landing deck supporting BP_LadderComponent1/2 at (+4.10, +-12.15, 4.60)
        parts.append(_p(f"Stn_LadderPier_{sy_s:.0f}", mp.bm_box((+4.10, sy_s * 13.40, 4.80), (1.80, 1.80, 7.80)), stone, export_col, 0.02))
        for kx in (-5.2, 0.0, +5.2):
            parts.append(_p(f"Stn_WinTrim_{sy_s:.0f}_{kx:.1f}", mp.bm_box((kx, sy_s * 16.67, 6.20), (2.20, 0.16, 3.85)), brass, export_col, texels_per_meter=0.45, bevel=0.012))
            parts.append(_p(f"Stn_WinGlow_{sy_s:.0f}_{kx:.1f}", mp.bm_box((kx, sy_s * 16.77, 6.20), (1.76, 0.06, 3.45)), cyan, export_col, bevel=0.0, smooth=False))
            parts.append(_p(f"Stn_WinMullV_{sy_s:.0f}_{kx:.1f}", mp.bm_box((kx, sy_s * 16.82, 6.20), (0.14, 0.08, 3.55)), iron, export_col, bevel=0.0))
            parts.append(_p(f"Stn_WinMullH_{sy_s:.0f}_{kx:.1f}", mp.bm_box((kx, sy_s * 16.82, 6.20), (1.85, 0.08, 0.14)), iron, export_col, bevel=0.0))

    # 2x TRELLIS.2 Station Archways framing -X and +X tunnel portals: rotated 90 deg Z so Y span=16.0m, inner opening Y in [-4.35..+4.35], inner crown Z>=10.0m!
    arch_sc = _fit_kit_target_dims(t_arch, (16.00, 1.80, 12.80))
    for sx in (-7.20, +7.20):
        parts.append(_spawn_kit_instance(
            t_arch, f"Stn_KitArch_{sx:.1f}", export_col, scale_xyz=arch_sc, rot_deg=(0.0, 0.0, 90.0),
            bottom_z=0.0, center_xy=(sx, 0.0),
        ))

    # 4x TRELLIS.2 Fluted Pillars along boarding piers supporting shed eaves (X=+-4.5, Y=+-11.5 -> completely clear of +4.10/+-12.15 ladders? Shift X=-4.6,+2.0!)
    pil_sc = _fit_kit_target_dims(t_pillar, (1.40, 1.40, 10.60))
    for px in (-4.80, +1.80):
        for py in (-12.50, +12.50):
            parts.append(_spawn_kit_instance(
                t_pillar, f"Stn_KitPillar_{px:.1f}_{py:.1f}", export_col, scale_xyz=pil_sc,
                bottom_z=0.96, center_xy=(px, py),
            ))

    # 2x TRELLIS.2 Control Consoles on North & South boarding piers facing track (Y=-8.2 / +8.2)
    con_sc = _fit_kit_target_dims(t_console, (2.60, 1.15, 1.75))
    parts.append(_spawn_kit_instance(t_console, "Stn_KitConsole_N", export_col, scale_xyz=con_sc, rot_deg=(0.0, 0.0, 0.0), bottom_z=0.96, center_xy=(-2.20, +9.00)))
    parts.append(_spawn_kit_instance(t_console, "Stn_KitConsole_S", export_col, scale_xyz=con_sc, rot_deg=(0.0, 0.0, 180.0), bottom_z=0.96, center_xy=(-2.20, -9.00)))

    # Vaulted iron arches & pitched oak/mithril canopy clear above Z=11.0m
    for rx in (-6.8, 0.0, +6.8):
        for sy_s in (-1.0, 1.0):
            parts.append(_p(f"Stn_ArchLeg_{rx:.1f}_{sy_s:.0f}", mp.bm_beam((rx, sy_s * 15.20, 11.40), (rx, sy_s * 5.20, 18.60), 0.72, 0.72), iron, export_col, 0.015))
        parts.append(_p(f"Stn_ArchCrown_{rx:.1f}", mp.bm_beam((rx, -5.20, 18.60), (rx, +5.20, 18.60), 0.72, 0.72), iron, export_col, 0.015))
        parts.append(_p(f"Stn_Lantern_{rx:.1f}", mp.bm_box((rx, 0.0, 17.50), (0.65, 0.65, 0.95)), ember, export_col, 0.0, smooth=False))
    for sy_s in (-1.0, 1.0):
        parts.append(_p(f"Stn_RoofSlope_{sy_s:.0f}", mp.bm_box((0.0, sy_s * 10.75, 14.90), (15.95, 12.60, 0.44), rot_deg=(sy_s * -24.5, 0.0, 0.0)), oak, export_col, texels_per_meter=0.42, bevel=0.02))
    parts.append(_p("Stn_RoofRidge", mp.bm_box((0.0, 0.0, 18.85), (15.95, 10.60, 0.46)), mithril, export_col, 0.02))
    parts.append(_p("Stn_RidgeCrest", mp.bm_box((0.0, 0.0, 19.35), (16.10, 0.85, 0.55)), gold, export_col, 0.015))

    # Thin Marquee Signboard cleanly between TextRender Name (-3.593) & Name_back (-3.743)
    parts.append(_p("Stn_MarqueeBoard", mp.bm_box((-3.668, -0.063, 19.932), (0.10, 11.20, 1.55)), basalt, export_col, 0.01))
    parts.append(_p("Stn_MarqueeFrameT", mp.bm_box((-3.668, -0.063, 20.72), (0.28, 11.50, 0.24)), gold, export_col, 0.01))
    parts.append(_p("Stn_MarqueeFrameB", mp.bm_box((-3.668, -0.063, 19.14), (0.28, 11.50, 0.24)), gold, export_col, 0.01))

    # Exact Power Spire (-0.26, +16.63, 18.80) & Indicator Pedestal (-0.70, +14.70, 5.80)
    parts.append(_p("Stn_PowerTower", mp.bm_cylinder((-0.26, +16.63, 15.10), 0.34, 7.00, 10, "Z"), iron, export_col, 0.0))
    parts.append(_p("Stn_PowerCore", mp.bm_cylinder((-0.26, +16.63, 18.60), 0.14, 0.42, 10, "Z"), mats["M_FF_Copper"], export_col, 0.0))
    parts.append(_p("Stn_PowerRing", mp.bm_tube_ring((-0.26, +16.63, 18.58), 0.30, 0.13, 0.16, 10, "Z"), gold, export_col, 0.0))
    parts.append(_p("Stn_IndPillar", mp.bm_box((-0.70, +14.70, 3.28), (0.72, 0.72, 4.65)), stone, export_col, 0.015))
    parts.append(_p("Stn_IndCap", mp.bm_box((-0.70, +14.70, 5.66), (0.90, 0.90, 0.22)), brass, export_col, 0.01))

    markers = [
        _add_marker(ref_col, "QA_PowerConn", (-0.26, +16.63, 18.80), (0.8, 0.8, 0.8), (1.0, 0.9, 0.1, 1.0)),
        _add_marker(ref_col, "QA_ProdInd", (-0.70, +14.70, 5.80), (0.8, 0.8, 0.8), (0.1, 1.0, 0.3, 1.0)),
        _add_marker(ref_col, "QA_LadderN", (+4.10, +12.15, 4.60), (0.6, 0.6, 8.2), (0.2, 0.8, 1.0, 1.0)),
        _add_marker(ref_col, "QA_LadderS", (+4.10, -12.15, 4.60), (0.6, 0.6, 8.2), (0.2, 0.8, 1.0, 1.0)),
    ]

    _finalize_station_hero(
        mesh_name="SM_FF_GrandRailwayTerminal",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_GrandRailwayTerminal_S", (0.0, -10.50, 6.50), (15.80, 12.60, 13.0)),
            ("UCX_SM_FF_GrandRailwayTerminal_N", (0.0, +10.50, 6.50), (15.80, 12.60, 13.0)),
            ("UCX_SM_FF_GrandRailwayTerminal_Roof", (0.0, 0.0, 17.20), (15.80, 26.0, 3.80)),
        ],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((30.0, -34.0, 22.0)),
        target=Vector((0.0, 0.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GrandRailwayTerminal.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GrandRailwayTerminal.fbx",
        icon_256=ICON_DIR / "T_Icon_GrandRailwayTerminal_256.png",
        icon_512=ICON_DIR / "T_Icon_GrandRailwayTerminal_512.png",
        cam_lens=38.0,
        qa_out=QA_DIR / "QA_SM_FF_GrandRailwayTerminal.png",
        ghost_obj=ghost,
        sockets=STATION_SOCKETS,
        marker_objs=markers,
        budget=12000,
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_SolidFreightPlatform (Build_TrainDockingStation_C, 4 Conveyor Ports)
# ---------------------------------------------------------------------------

def build_solid_freight_platform(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STATION_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "Train" / "Station" / "Mesh" / "SM_DockingPlatform_01.glb",
        ref_col,
        "Vanilla_SM_DockingPlatform_01",
        ensure_x_long=False,
    )
    t_crane = _make_kit_template(PILOT_DIR / "05_kit_gantry_crane_trellis2.glb", "TPL_Crane", mats["M_FF_RailKitCrane"], ref_col, 1600)
    t_console = _make_kit_template(PILOT_DIR / "06_kit_control_console_trellis2.glb", "TPL_Console", mats["M_FF_RailKitConsole"], ref_col, 700)
    t_pillar = _make_kit_template(PILOT_DIR / "08_kit_fluted_pillar_trellis2.glb", "TPL_Pillar", mats["M_FF_RailKitPillar"], ref_col, 450)
    for t in (t_crane, t_console, t_pillar):
        t.hide_render = True

    stone, brick, iron, brass = mats["M_FF_DressedStone"], mats["M_FF_CastleBrick"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []
    _build_platform_base_and_gantry(parts, mats, export_col, "SFP", t_crane, t_console, t_pillar, pillar_y_south=-15.30)

    # South cargo warehouse hall (Y in [-15.30, -5.10], Z=0.82..9.80), crisp masonry density & 0.70m setback behind Y=-16.00 belt hoods!
    parts.append(_p("SFP_WarehouseHall", mp.bm_box((0.0, -10.20, 5.20), (14.40, 10.20, 8.76)), brick, export_col, texels_per_meter=0.38, bevel=0.025))
    parts.append(_p("SFP_WarehouseRoof", mp.bm_box((0.0, -10.20, 9.75), (14.90, 10.60, 0.55)), stone, export_col, texels_per_meter=0.35, bevel=0.02))
    parts.append(_p("SFP_FrontCornice", mp.bm_box((0.0, -15.34, 7.60), (12.40, 0.24, 0.34)), brass, export_col, bevel=0.01))

    # Solid masonry & brass buttress tower backing North BP_LadderComponent (+1.15, +12.15, 4.50)
    parts.append(_p("SFP_NorthLadderTower", mp.bm_box((+1.15, +13.55, 4.78), (2.10, 1.85, 7.64)), stone, export_col, texels_per_meter=0.35, bevel=0.02))
    parts.append(_p("SFP_NorthLandingDeck", mp.bm_box((+1.15, +13.55, 8.70), (2.40, 2.15, 0.26)), iron, export_col, bevel=0.015))

    # EXACT 4 Belt Ports at Y=-16.00 facing -Y: Input0/1 (X=-3.00, Z=1.00/5.00), Output0/1 (X=+3.00, Z=1.00/5.00)
    _add_belt_port(parts, "SFP_Input0", (-3.00, -16.00, 1.00), True, mats, export_col)
    _add_belt_port(parts, "SFP_Input1", (-3.00, -16.00, 5.00), True, mats, export_col)
    _add_belt_port(parts, "SFP_Output0", (+3.00, -16.00, 1.00), False, mats, export_col)
    _add_belt_port(parts, "SFP_Output1", (+3.00, -16.00, 5.00), False, mats, export_col)

    markers = [
        _add_marker(ref_col, "QA_Input0", (-3.00, -16.25, 1.00), (0.50, 0.50, 0.30), (1.0, 0.55, 0.05, 1.0)),
        _add_marker(ref_col, "QA_Input1", (-3.00, -16.25, 5.00), (0.50, 0.50, 0.30), (1.0, 0.55, 0.05, 1.0)),
        _add_marker(ref_col, "QA_Output0", (+3.00, -16.25, 1.00), (0.50, 0.50, 0.30), (0.1, 0.95, 0.35, 1.0)),
        _add_marker(ref_col, "QA_Output1", (+3.00, -16.25, 5.00), (0.50, 0.50, 0.30), (0.1, 0.95, 0.35, 1.0)),
        _add_marker(ref_col, "QA_Power", (0.00, -20.25, 16.65), (0.65, 0.65, 0.65), (1.0, 0.95, 0.1, 1.0)),
        _add_marker(ref_col, "QA_LadderN", (+1.15, +12.15, 4.50), (0.55, 0.55, 8.20), (0.2, 0.85, 1.0, 1.0)),
    ]

    _finalize_station_hero(
        mesh_name="SM_FF_SolidFreightPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_SolidFreightPlatform_House", (0.0, -10.50, 6.50), (14.60, 11.00, 12.80)),
            ("UCX_SM_FF_SolidFreightPlatform_North", (0.0, +10.55, 0.48), (15.80, 12.60, 0.96)),
            ("UCX_SM_FF_SolidFreightPlatform_Top", (0.0, 0.0, 18.20), (14.40, 29.0, 3.00)),
        ],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SolidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SolidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_SolidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_SolidFreightPlatform_512.png",
        cam_lens=38.0,
        qa_out=QA_DIR / "QA_SM_FF_SolidFreightPlatform.png",
        ghost_obj=ghost,
        sockets=SOLID_DOCK_SOCKETS,
        marker_objs=markers,
        port_cam_override=(Vector((0.0, -29.0, 5.2)), Vector((0.0, -15.6, 3.4)), 40.0),
        budget=12000,
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_FluidFreightPlatform (Build_TrainDockingStationLiquid_C [SM_DockingPlatform_02], 4 Pipe Ports)
# ---------------------------------------------------------------------------

def build_fluid_freight_platform(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STATION_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "Train" / "Station" / "Mesh" / "SM_DockingPlatform_02.glb",
        ref_col,
        "Vanilla_SM_DockingPlatform_02",
        ensure_x_long=False,
    )
    t_crane = _make_kit_template(PILOT_DIR / "05_kit_gantry_crane_trellis2.glb", "TPL_Crane", mats["M_FF_RailKitCrane"], ref_col, 1300)
    t_console = _make_kit_template(PILOT_DIR / "06_kit_control_console_trellis2.glb", "TPL_Console", mats["M_FF_RailKitConsole"], ref_col, 600)
    t_pillar = _make_kit_template(PILOT_DIR / "08_kit_fluted_pillar_trellis2.glb", "TPL_Pillar", mats["M_FF_RailKitPillar"], ref_col, 400)
    for t in (t_crane, t_console, t_pillar):
        t.hide_render = True

    stone, iron, copper, brass, cyan, glass = (
        mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"],
        mats["M_FF_Brass"], mats["MI_FF_ArcaneCyanGlow"], mats["M_FF_ClearCisternGlass"],
    )
    parts: list[bpy.types.Object] = []
    _build_platform_base_and_gantry(parts, mats, export_col, "FFP", t_crane, t_console, t_pillar, pillar_y_south=-15.35)

    # South manifold hall (X in [-6.10, +6.10], Y in [-15.40, -11.40]) leaving east ladder (+6.90, -12.20, 4.20) clear!
    parts.append(_p("FFP_ManifoldHall", mp.bm_box((0.0, -13.40, 4.20), (12.20, 4.00, 6.75)), stone, export_col, texels_per_meter=0.35, bevel=0.015))
    parts.append(_p("FFP_LadderPier", mp.bm_box((+6.90, -12.65, 4.20), (0.80, 0.45, 6.75)), iron, export_col, bevel=0.01))

    # Twin single-walled clear-glass alchemical cistern silos at X=+-1.90, Y=-7.80, r<=1.78 (100% clear of CranePed_S at +4.40, -9.10)
    for sx in (-1.90, +1.90):
        parts.append(_p(f"FFP_TankBase_{sx:.1f}", mp.bm_cylinder((sx, -7.80, 2.25), 1.65, 2.85, 14, "Z"), iron, export_col, bevel=0.0))
        parts.append(_p(f"FFP_TankCore_{sx:.1f}", mp.bm_cylinder((sx, -7.80, 6.45), 1.05, 5.40, 10, "Z"), cyan, export_col, bevel=0.0, smooth=False))
        parts.append(_p(f"FFP_TankCap_{sx:.1f}", mp.bm_cylinder((sx, -7.80, 10.45), 1.65, 2.40, 14, "Z", radius2=1.00), copper, export_col, bevel=0.0))
        parts.append(_p(f"FFP_TankBand_{sx:.1f}", mp.bm_tube_ring((sx, -7.80, 9.30), 1.78, 1.48, 0.30, 12, "Z"), brass, export_col, bevel=0.0))
        # Open cylinder single-walled M_FF_ClearCisternGlass with recalc_normals=False (AGENTS Rule #9.4!)
        parts.append(_p(f"FFP_TankGlass_{sx:.1f}", mp.bm_open_cylinder((sx, -7.80, 6.45), 1.58, 5.75, 14), glass, export_col, bevel=0.0, smooth=True, recalc_normals=False))
        for deg in (0, 90, 180, 270):
            rad = math.radians(deg)
            parts.append(_p(f"FFP_CageBar_{sx:.1f}_{deg}", mp.bm_box((sx + 1.68 * math.cos(rad), -7.80 + 1.68 * math.sin(rad), 6.45), (0.14, 0.14, 5.80)), iron, export_col, bevel=0.0))

    # EXACT 4 Pipe Ports at Y=-16.00 facing -Y: PipeFactoryInput0/1 (-3.00, -16.00, 1.75/5.75), PipeFactoryOutput0/1 (+3.00, -16.00, 1.75/5.75)
    _add_pipe_port(parts, "FFP_PipeIn0", (-3.00, -16.00, 1.75), True, mats, export_col)
    _add_pipe_port(parts, "FFP_PipeIn1", (-3.00, -16.00, 5.75), True, mats, export_col)
    _add_pipe_port(parts, "FFP_PipeOut0", (+3.00, -16.00, 1.75), False, mats, export_col)
    _add_pipe_port(parts, "FFP_PipeOut1", (+3.00, -16.00, 5.75), False, mats, export_col)

    markers = [
        _add_marker(ref_col, "QA_PipeIn0", (-3.00, -16.30, 1.75), (0.44, 0.45, 0.44), (1.0, 0.55, 0.05, 1.0), shape="cyl", axis="Y"),
        _add_marker(ref_col, "QA_PipeIn1", (-3.00, -16.30, 5.75), (0.44, 0.45, 0.44), (1.0, 0.55, 0.05, 1.0), shape="cyl", axis="Y"),
        _add_marker(ref_col, "QA_PipeOut0", (+3.00, -16.30, 1.75), (0.44, 0.45, 0.44), (0.1, 0.95, 0.35, 1.0), shape="cyl", axis="Y"),
        _add_marker(ref_col, "QA_PipeOut1", (+3.00, -16.30, 5.75), (0.44, 0.45, 0.44), (0.1, 0.95, 0.35, 1.0), shape="cyl", axis="Y"),
        _add_marker(ref_col, "QA_Power", (0.00, -20.25, 16.65), (0.65, 0.65, 0.65), (1.0, 0.95, 0.1, 1.0)),
        _add_marker(ref_col, "QA_LadderS", (+6.90, -12.20, 4.20), (0.55, 0.55, 8.20), (0.2, 0.85, 1.0, 1.0)),
    ]

    _finalize_station_hero(
        mesh_name="SM_FF_FluidFreightPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_FluidFreightPlatform_House", (0.0, -10.50, 6.50), (14.60, 11.00, 12.80)),
            ("UCX_SM_FF_FluidFreightPlatform_North", (0.0, +10.55, 0.48), (15.80, 12.60, 0.96)),
            ("UCX_SM_FF_FluidFreightPlatform_Top", (0.0, 0.0, 18.20), (14.40, 29.0, 3.00)),
        ],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FluidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FluidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_FluidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_FluidFreightPlatform_512.png",
        cam_lens=38.0,
        qa_out=QA_DIR / "QA_SM_FF_FluidFreightPlatform.png",
        ghost_obj=ghost,
        sockets=FLUID_DOCK_SOCKETS,
        marker_objs=markers,
        port_cam_override=(Vector((0.0, -29.0, 5.4)), Vector((0.0, -15.6, 3.7)), 40.0),
        budget=12000,
    )


# ---------------------------------------------------------------------------
# 4. SM_FF_StoneRailPlatform (Build_TrainPlatformEmpty_C)
# ---------------------------------------------------------------------------

def build_stone_rail_platform(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STATION_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "Train" / "Station" / "Mesh" / "SM_TrainPlatformEmpty.glb",
        ref_col,
        "Vanilla_SM_TrainPlatformEmpty",
        ensure_x_long=False,
    )
    t_pillar = _make_kit_template(PILOT_DIR / "08_kit_fluted_pillar_trellis2.glb", "TPL_Pillar", mats["M_FF_RailKitPillar"], ref_col, 450)
    t_pillar.hide_render = True

    stone, basalt, brass, iron = mats["M_FF_DressedStone"], mats["M_FF_DarkBasalt"], mats["M_FF_Brass"], mats["M_FF_WroughtIron"]
    parts = [
        _p("ERP_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 8.20, 0.16)), basalt, export_col, 0.015),
        _p("ERP_DeckS", mp.bm_box((0.0, -10.55, 0.48), (15.95, 12.70, 0.96)), stone, export_col, 0.02),
        _p("ERP_DeckN", mp.bm_box((0.0, +10.55, 0.48), (15.95, 12.70, 0.96)), stone, export_col, 0.02),
        _p("ERP_TrimS", mp.bm_box((0.0, -4.35, 0.98), (15.95, 0.56, 0.14)), brass, export_col, 0.01),
        _p("ERP_TrimN", mp.bm_box((0.0, +4.35, 0.98), (15.95, 0.56, 0.14)), brass, export_col, 0.01),
    ]
    # 4x compact fluted pillar bollards along outer corners (clear of walking central zone & catwalk piers at Y=+-9.8m)
    pil_sc = _fit_kit_target_dims(t_pillar, (0.85, 0.85, 1.85))
    for px in (-6.80, +6.80):
        for py in (-15.30, +15.30):
            parts.append(_spawn_kit_instance(
                t_pillar, f"ERP_KitBollard_{px:.1f}_{py:.1f}", export_col, scale_xyz=pil_sc,
                bottom_z=0.96, center_xy=(px, py),
            ))

    _finalize_station_hero(
        mesh_name="SM_FF_StoneRailPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_StoneRailPlatform_S", (0.0, -10.55, 0.48), (15.90, 12.60, 0.96)),
            ("UCX_SM_FF_StoneRailPlatform_N", (0.0, +10.55, 0.48), (15.90, 12.60, 0.96)),
        ],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((20.0, -24.0, 14.0)),
        target=Vector((0.0, 0.0, 0.8)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_StoneRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_StoneRailPlatform_512.png",
        cam_lens=40.0,
        qa_out=QA_DIR / "QA_SM_FF_StoneRailPlatform.png",
        ghost_obj=ghost,
        sockets=EMPTY_PLATFORM_SOCKETS,
        budget=5000,
    )


# ---------------------------------------------------------------------------
# 5. SM_FF_CatwalkRailPlatform (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C)
# ---------------------------------------------------------------------------

def build_catwalk_rail_platform(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STATION_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "Train" / "Station" / "Mesh" / "SM_TrainCatwalk_02.glb",
        ref_col,
        "Vanilla_SM_TrainCatwalk_02",
        ensure_x_long=False,
    )
    t_arch = _make_kit_template(PILOT_DIR / "07_kit_station_archway_trellis2.glb", "TPL_Arch", mats["M_FF_RailKitArch"], ref_col, 1400)
    t_arch.hide_render = True

    iron, oak, brass, mithril, ember = (
        mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"], mats["M_FF_Brass"],
        mats["M_FF_MithrilSteel"], mats["M_FF_EmberGlow"],
    )
    parts = [
        _p("CWP_BridgeDeck", mp.bm_box((0.0, 0.0, 7.72), (3.80, 16.50, 0.34)), oak, export_col, 0.015),
        _p("CWP_SideTrussL", mp.bm_box((-1.85, 0.0, 8.28), (0.24, 16.50, 0.96)), iron, export_col, 0.01),
        _p("CWP_SideTrussR", mp.bm_box((+1.85, 0.0, 8.28), (0.24, 16.50, 0.96)), iron, export_col, 0.01),
    ]
    # 2x TRELLIS.2 Station Archways framing catwalk bridge entries at Y=+-8.20m facing walkway along Y (rot_deg=(0,0,0) has opening in X)
    arch_sc = _fit_kit_target_dims(t_arch, (4.20, 0.72, 3.60))
    for sy_sign in (-1.0, 1.0):
        parts.append(_p(f"CWP_Pier_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 9.80, 4.35), (3.60, 4.60, 6.80)), mithril, export_col, 0.015))
        parts.append(_p(f"CWP_PierBase_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 9.80, 1.12), (4.10, 5.10, 0.44)), iron, export_col, 0.015))
        parts.append(_p(f"CWP_PostL_{sy_sign:.0f}", mp.bm_box((-1.85, sy_sign * 8.20, 8.25), (0.34, 0.34, 1.40)), brass, export_col, 0.01))
        parts.append(_p(f"CWP_Lantern_{sy_sign:.0f}", mp.bm_box((-1.85, sy_sign * 8.20, 8.85), (0.28, 0.28, 0.36)), ember, export_col, 0.0, smooth=False))
        parts.append(_spawn_kit_instance(
            t_arch, f"CWP_KitArch_{sy_sign:.0f}", export_col, scale_xyz=arch_sc, rot_deg=(0.0, 0.0, 0.0),
            bottom_z=7.72, center_xy=(0.0, sy_sign * 8.20),
        ))
        for sy_end in (-1.0, 1.0):
            parts.append(_p(f"CWP_AnchorBar_{sy_sign:.0f}_{sy_end:.0f}", mp.bm_beam((sy_end * 5.80, sy_sign * 9.80, 0.96), (sy_end * 1.85, sy_sign * 9.80, 7.20), 0.32, 0.32), iron, export_col, 0.01))
            parts.append(_p(f"CWP_AnchorFoot_{sy_sign:.0f}_{sy_end:.0f}", mp.bm_box((sy_end * 5.80, sy_sign * 9.80, 1.02), (0.76, 0.76, 0.24)), brass, export_col, 0.01))

    _finalize_station_hero(
        mesh_name="SM_FF_CatwalkRailPlatform",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_CatwalkRailPlatform_01", (0.0, 0.0, 7.80), (4.00, 21.0, 1.80))],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((18.0, -21.0, 13.5)),
        target=Vector((0.0, 0.0, 7.2)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CatwalkRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CatwalkRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_CatwalkRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_CatwalkRailPlatform_512.png",
        cam_lens=40.0,
        qa_out=QA_DIR / "QA_SM_FF_CatwalkRailPlatform.png",
        ghost_obj=ghost,
        budget=5000,
    )


# ---------------------------------------------------------------------------
# 6. SM_FF_IronBufferStop (Build_RailroadEndStop_C, Exact +-0.78m Gauge)
# ---------------------------------------------------------------------------

def build_iron_buffer_stop(kit_pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_station_scene(kit_pbr_sets, STD_LIGHTS)
    ghost, _ = rail._attach_vanilla_ghost(
        RAW_GLB_ROOT / "Factory" / "RailwayEndStop" / "Mesh" / "SM_RailwayEndStop_01.glb",
        ref_col,
        "Vanilla_SM_RailwayEndStop_01",
        ensure_x_long=False,
    )
    t_pillar = _make_kit_template(PILOT_DIR / "08_kit_fluted_pillar_trellis2.glb", "TPL_Pillar", mats["M_FF_RailKitPillar"], ref_col, 450)
    t_pillar.hide_render = True

    iron, oak, brass, basalt, ember = (
        mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"], mats["M_FF_Brass"],
        mats["M_FF_DarkBasalt"], mats["M_FF_EmberGlow"],
    )
    parts = [
        _p("IBS_StoneBase", mp.bm_box((+3.10, 0.0, 0.20), (5.40, 5.40, 0.40)), basalt, export_col, 0.02),
        _p("IBS_BumperOak", mp.bm_box((+0.35, 0.0, 1.72), (0.65, 3.60, 0.65)), oak, export_col, 0.02),
        _p("IBS_BumperPlate", mp.bm_box((-0.02, 0.0, 1.72), (0.14, 3.40, 0.56)), iron, export_col, 0.01),
    ]
    # Align struts & buffers cleanly to exact Y = +-0.78m rail gauge (matching SM_FF_RunedRailTrack!)
    for sy in (-0.78, +0.78):
        parts.append(_p(f"IBS_LegF_{sy:.2f}", mp.bm_beam((+0.40, sy, 1.65), (+1.45, sy, 0.35), 0.26, 0.26), iron, export_col, 0.01))
        parts.append(_p(f"IBS_LegB_{sy:.2f}", mp.bm_beam((+0.40, sy, 1.65), (+5.20, sy, 0.35), 0.30, 0.30), iron, export_col, 0.01))
        parts.append(_p(f"IBS_Buffer_{sy:.2f}", mp.bm_cylinder((-0.10, sy, 1.72), 0.26, 0.22, 12, "X"), brass, export_col, 0.0))
        parts.append(_p(f"IBS_LampBase_{sy:.2f}", mp.bm_box((+0.35, sy, 2.04), (0.44, 0.44, 0.10)), brass, export_col, 0.008))
        parts.append(_p(f"IBS_Lantern_{sy:.2f}", mp.bm_box((+0.35, sy, 2.26), (0.32, 0.32, 0.34)), ember, export_col, 0.0, smooth=False))
        parts.append(_p(f"IBS_LampCap_{sy:.2f}", mp.bm_cylinder((+0.35, sy, 2.50), 0.28, 0.18, 8, "Z", radius2=0.05), brass, export_col, 0.0))

    pil_sc = _fit_kit_target_dims(t_pillar, (0.72, 0.72, 1.95))
    for py in (-1.45, +1.45):
        parts.append(_spawn_kit_instance(
            t_pillar, f"IBS_KitPillar_{py:.2f}", export_col, scale_xyz=pil_sc,
            bottom_z=0.38, center_xy=(+5.05, py),
        ))

    _finalize_station_hero(
        mesh_name="SM_FF_IronBufferStop",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_IronBufferStop_01", (+2.80, 0.0, 1.20), (5.80, 4.60, 2.40))],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((-6.5, -7.2, 4.8)),
        target=Vector((2.6, 0.0, 1.15)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_IronBufferStop.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronBufferStop.fbx",
        icon_256=ICON_DIR / "T_Icon_IronBufferStop_256.png",
        icon_512=ICON_DIR / "T_Icon_IronBufferStop_512.png",
        cam_lens=46.0,
        qa_out=QA_DIR / "QA_SM_FF_IronBufferStop.png",
        ghost_obj=ghost,
        budget=5000,
    )


def main() -> int:
    kit_pbr_sets = pack_kitbash_pbr_sets()
    build_grand_railway_terminal(kit_pbr_sets)
    build_solid_freight_platform(kit_pbr_sets)
    build_fluid_freight_platform(kit_pbr_sets)
    build_stone_rail_platform(kit_pbr_sets)
    build_catwalk_rail_platform(kit_pbr_sets)
    build_iron_buffer_stop(kit_pbr_sets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
