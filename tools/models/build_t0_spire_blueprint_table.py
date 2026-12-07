#!/usr/bin/env python3
"""
Phase 4 Assembler & UE5 Exporter for the Spire Architect's Blueprint Table
(SM_FF_SpireBlueprintTable), combining:
  - Baked Direct3D-V3 + UltraTex 50k drafting table mesh (LowMesh + UVMap)
  - Procedural stone wall-bridge plinth (M_FF_RoughStone) + iron anchor cleats (M_FF_WroughtIron)
  - Lightmap UV1, WeightedNormal split normals, white BYTE_COLOR Col, and UCX collision hulls

Coordinate convention (for attachment at UE (-2035, 0, 0) cm -> Blender (-20.35, 0, 0) m):
  - Front sloped blueprint desktop faces -X (toward approaching player)
  - Twin corner lanterns sit along +X rear edge (toward Spire Citadel wall)
  - Plinth spans X in [-0.90, +1.25] m so at X=-20.35 m it bridges cleanly to X=-19.10 m

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_spire_blueprint_table.py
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

BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "spire_blueprint_table_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "spire_blueprint_table"
BC_TEX = TEX_DIR / "T_FF_SpireBlueprintTable_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_SpireBlueprintTable_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_SpireBlueprintTable_ORM.png"

BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_SpireBlueprintTable.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_SpireBlueprintTable.fbx"
QA_OUT = REPO_ROOT / "assets" / "qa_renders" / "QA_SM_FF_SpireBlueprintTable.png"


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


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


def build_spire_blueprint_table() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")

    # Clear any stray placeholder objects from Export_Model if present
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    lo = _append_lowmesh(BAKED_BLEND, export_col)
    _keep_only_uvmap(lo.data)

    # Assign DX-aware preview PBR material directly from Phase 3 textures
    mat_table = toolkit._build_pbr_material_from_paths("M_FF_SpireBlueprintTable", BC_TEX, NX_TEX, ORM_TEX)
    lo.data.materials.clear()
    lo.data.materials.append(mat_table)

    # Rotate -90 deg around Z (front sloped desktop -> -X, rear lanterns -> +X) and scale 3.0x
    rot_m = Matrix.Rotation(math.radians(-90.0), 4, "Z")
    scale_m = Matrix.Diagonal((3.0, 3.0, 3.0, 1.0))
    lo.matrix_world = scale_m @ rot_m @ lo.matrix_world

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_x = min(v.x for v in verts_co)
    max_x = max(v.x for v in verts_co)
    min_y = min(v.y for v in verts_co)
    max_y = max(v.y for v in verts_co)
    min_z = min(v.z for v in verts_co)

    # Center XY at (0,0) and seat bottom at Z = +0.13m (1cm embedded into 0.14m stone plinth)
    shift = Vector((-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, 0.13 - min_z))
    lo.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Procedural stone wall-bridge plinth + twin iron anchor cleats (Box-UV'd individually BEFORE join!)
    mats = mp.ensure_t0_materials()
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]

    plinth = mp.create_part(
        "StonePlinth",
        mp.bm_box((0.175, 0.0, 0.07), (2.15, 2.52, 0.14)),
        mat_stone,
        export_col,
        bevel_width=0.025,
        smooth=True,
        bevel_segments=1,
    )
    cleat_l = mp.create_part(
        "AnchorCleat_L",
        mp.bm_box((0.92, 1.18, 0.10), (0.48, 0.16, 0.12)),
        mat_iron,
        export_col,
        bevel_width=0.012,
        smooth=True,
        bevel_segments=1,
    )
    cleat_r = mp.create_part(
        "AnchorCleat_R",
        mp.bm_box((0.92, -1.18, 0.10), (0.48, 0.16, 0.12)),
        mat_iron,
        export_col,
        bevel_width=0.012,
        smooth=True,
        bevel_segments=1,
    )

    proc_parts = [plinth, cleat_l, cleat_r]
    for part in proc_parts:
        mp.apply_box_uv(part.data, texels_per_meter=0.42)
        _keep_only_uvmap(part.data)

    # Join procedural base onto LowMesh (preserving LowMesh's baked UVMap verbatim)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [lo] + proc_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.join()

    hero = bpy.context.view_layer.objects.active
    mesh_name = "SM_FF_SpireBlueprintTable"
    hero.name = mesh_name
    hero.data.name = f"{mesh_name}_Mesh"
    _keep_only_uvmap(hero.data)

    # Create UV1 Lightmap without disturbing UV0 UVMap
    uv1 = hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active = hero.data.uv_layers["UVMap"]
    hero.data.uv_layers["UVMap"].active_render = True

    mp.apply_weighted_normals(hero)
    _set_white_byte_color(hero.data, "Col")

    # Add UCX collision hulls
    ucx_specs = [
        (f"UCX_{mesh_name}_01", (0.0, 0.0, 0.85), (1.60, 2.30, 1.70)),
        (f"UCX_{mesh_name}_02", (0.175, 0.0, 0.07), (2.15, 2.52, 0.14)),
    ]
    for ucx_name, center, size in ucx_specs:
        ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_iron, export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    # Frame Studio_Icon_Camera & studio lights from -X hero side
    cam_loc = Vector((-3.4, -2.8, 2.15))
    target = Vector((0.0, 0.0, 0.90))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 45.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((-4.8, -4.2, 5.2)), 240.0, 3.2),
        ("Studio_Fill_Light", Vector((-1.5, 4.5, 3.2)), 110.0, 3.6),
        ("Studio_Rim_Light", Vector((4.2, 3.8, 4.6)), 140.0, 3.2),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)
    mat_names = [m.name if m else "<None>" for m in hero.data.materials]
    uv_names = [u.name for u in hero.data.uv_layers]

    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris:,}, mats={mat_names}, uvs={uv_names}"
    )

    if tris > 5500:
        raise RuntimeError(f"Triangle budget exceeded: {tris} > 5500")
    if len(uv_names) != 2 or uv_names != ["UVMap", "Lightmap"]:
        raise RuntimeError(f"Unexpected UV layers: {uv_names}")

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    rc = toolkit.cmd_validate_export(BLEND_OUT, FBX_OUT)
    if rc != 0:
        return rc

    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=45.0, samples=32)
    return 0


if __name__ == "__main__":
    raise SystemExit(build_spire_blueprint_table())
