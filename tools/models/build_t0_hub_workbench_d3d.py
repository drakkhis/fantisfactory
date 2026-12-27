#!/usr/bin/env python3
"""
Phase 4 Assembler & UE5 Exporter for The HUB Integrated Workbench
("Stone Workbench" / SM_FF_HubWorkbench, overriding Build_WorkBenchIntegrated_C).

Inputs:
  - pipeline/ai_refinement/clean_retopo/hub_workbench_baked.blend (LowMesh, 5,000 tris)
  - assets/textures/custom/hub_img2mesh/T_FF_HubWorkbench_{BaseColor,NormalDX,ORM}.png

Orientation & Placement (verified by geometric probe on LowMesh):
  - 0 deg Z rotation places: long axis along X, bench vise on front -Y edge,
    blacksmith anvil on -X left, and chunky square brass/iron lantern at +X, +Y.
  - Scaled cleanly to 2.200 x 1.280 x 1.400 m (tabletop ~0.95 m waist height),
    centered XY at (0.0, +0.05) with Z in [-0.070, +1.330] m matching Keep deck
    mount offset (0.10, -5.40, 0.45).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_hub_workbench_d3d.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "hub_workbench_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
BC_TEX = TEX_DIR / "T_FF_HubWorkbench_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_HubWorkbench_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_HubWorkbench_ORM.png"

BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_HubWorkbench.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_HubWorkbench.fbx"
QA_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "qa" / "QA_SM_FF_HubWorkbench.png"

TARGET_SIZE = (2.200, 1.280, 1.400)


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _keep_only_uvmap(mesh: bpy.types.Mesh) -> None:
    if len(mesh.uv_layers) == 0:
        mesh.uv_layers.new(name="UVMap")
    else:
        if "UVMap" not in mesh.uv_layers:
            mesh.uv_layers[0].name = "UVMap"
        for uv in list(mesh.uv_layers):
            if uv.name != "UVMap":
                mesh.uv_layers.remove(uv)
    uv0 = mesh.uv_layers["UVMap"]
    mesh.uv_layers.active = uv0
    uv0.active_render = True


def _append_lowmesh(baked_blend: Path, export_col: bpy.types.Collection) -> bpy.types.Object:
    if not baked_blend.exists():
        raise FileNotFoundError(f"Missing baked blend file: {baked_blend}")
    with bpy.data.libraries.load(str(baked_blend), link=False) as (data_from, data_to):
        if "LowMesh" not in data_from.objects:
            raise RuntimeError(f"'LowMesh' object not found inside {baked_blend}")
        data_to.objects = ["LowMesh"]
    lo = bpy.data.objects.get("LowMesh") or data_to.objects[0]
    toolkit._link_exclusively(lo, export_col)
    return lo


def build_hub_workbench() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")

    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    lo = _append_lowmesh(BAKED_BLEND, export_col)
    _keep_only_uvmap(lo.data)

    mat_wb = toolkit._build_pbr_material_from_paths("M_FF_HubWorkbench", BC_TEX, NX_TEX, ORM_TEX)
    lo.data.materials.clear()
    lo.data.materials.append(mat_wb)

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pts0 = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn0 = [min(p[i] for p in pts0) for i in range(3)]
    mx0 = [max(p[i] for p in pts0) for i in range(3)]
    sz0 = [max(mx0[i] - mn0[i], 1e-4) for i in range(3)]

    scale_m = Matrix.Diagonal(
        (TARGET_SIZE[0] / sz0[0], TARGET_SIZE[1] / sz0[1], TARGET_SIZE[2] / sz0[2], 1.0)
    )
    lo.matrix_world = scale_m @ lo.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z = min(v.z for v in verts_co)

    # Center XY at (0.0, +0.05) and ground min_z at -0.070m matching courtyard deck
    shift = Vector((-(min_x + max_x) * 0.5, 0.05 - (min_y + max_y) * 0.5, -0.070 - min_z))
    lo.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    mesh_name = "SM_FF_HubWorkbench"
    lo.name = mesh_name
    lo.data.name = f"{mesh_name}_Mesh"
    _keep_only_uvmap(lo.data)

    # Create UV1 Lightmap without disturbing UV0 UVMap
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    mp.apply_weighted_normals(lo)
    _set_white_byte_color(lo.data, "Col")

    pts = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)

    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_Body",
        mp.bm_box((0.0, 0.05, -0.070 + sz[2] * 0.5), (sz[0] + 0.02, sz[1] + 0.04, sz[2])),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    cam_loc = Vector((-3.2, -3.5, 2.5))
    target = Vector((0.0, 0.05, 0.62))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 44.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((-4.2, -4.4, 4.8)), 220.0, 3.0),
        ("Studio_Fill_Light", Vector((4.0, -3.2, 3.4)), 100.0, 3.4),
        ("Studio_Rim_Light", Vector((3.2, 3.8, 4.4)), 130.0, 3.0),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    mat_names = [m.name if m else "<None>" for m in lo.data.materials]
    uv_names = [u.name for u in lo.data.uv_layers]
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris:,}, mats={mat_names}, uvs={uv_names}"
    )

    if tris > 50000:
        raise RuntimeError(f"Triangle budget exceeded: {tris} > 50000")
    if uv_names != ["UVMap", "Lightmap"]:
        raise RuntimeError(f"Unexpected UV layers: {uv_names}")

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    rc = toolkit.cmd_validate_export(BLEND_OUT, FBX_OUT)
    if rc != 0:
        return rc

    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=44.0, samples=32)
    return 0


if __name__ == "__main__":
    raise SystemExit(build_hub_workbench())
