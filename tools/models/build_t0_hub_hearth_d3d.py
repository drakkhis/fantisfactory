#!/usr/bin/env python3
"""
Phase 4 Assembler & UE5 Exporter for The HUB Twin Hearth Burners
("Hearth Burner" / SM_FF_HubHearthBurner, overriding Build_GeneratorIntegratedBiomass_C).

Inputs:
  - pipeline/ai_refinement/clean_retopo/hub_hearth_burner_baked.blend (LowMesh, 6,000 tris)
  - assets/textures/custom/hub_img2mesh/T_FF_HubHearth_{BaseColor,NormalDX,ORM}.png

Orientation, Scale & Functional Anchors:
  - 180 deg Z rotation places the arched glowing firebox outward toward +Y (facing the
    player over The Keep's north parapet), flat brick wall toward -Y (Keep wall),
    and side inspection dial on +X/-X.
  - Scaled cleanly to (2.400, 2.400, 4.190) m with chimney crown centered at XY=(0,0),
    Z in [-0.040, +4.150] m matching ChimneyVFX at (0, 0, 415) cm and keeping >= 1.25 m
    aisle between twin generators mounted at (+-1.90, 10.985, 0.90).
  - Box-UV'd procedural attachments (each Box-UV'd BEFORE joining to keep baked UVMap!):
      * Power Insulator Post at exact UE (-0.348, +0.755, +3.750)
      * Production Indicator Bracket at exact UE (+1.20, +1.45, +2.55)
      * Solid 6-spoke wrought-iron flywheel + copper axle anchored cleanly on -X
      * Recessed glowing ember core tucked strictly behind the +Y firebox grate bars

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_hub_hearth_d3d.py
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

BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "hub_hearth_burner_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
BC_TEX = TEX_DIR / "T_FF_HubHearth_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_HubHearth_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_HubHearth_ORM.png"

BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_HubHearthBurner.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_HubHearthBurner.fbx"
QA_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "qa" / "QA_SM_FF_HubHearthBurner.png"

TARGET_SIZE = (2.400, 2.400, 4.190)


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


def build_hub_hearth() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")

    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    lo = _append_lowmesh(BAKED_BLEND, export_col)
    _keep_only_uvmap(lo.data)

    mat_hearth = toolkit._build_pbr_material_from_paths("M_FF_HubHearth", BC_TEX, NX_TEX, ORM_TEX)
    lo.data.materials.clear()
    lo.data.materials.append(mat_hearth)

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Rotate furnace body 180 deg around Z so arched firebox faces outward (+Y over Keep parapet)
    lo.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ lo.matrix_world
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

    # Center upper chimney crown (top 10% verts) at XY=(0,0) for ChimneyVFX (0,0,415) cm,
    # and seat min_z at -0.040m so max_z = +4.150m cleanly.
    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_z = min(v.z for v in verts_co)
    max_z = max(v.z for v in verts_co)
    top_z_cut = min_z + 0.90 * (max_z - min_z)
    top_v = [v for v in verts_co if v.z >= top_z_cut]
    cx_chim = sum(v.x for v in top_v) / max(len(top_v), 1)
    cy_chim = sum(v.y for v in top_v) / max(len(top_v), 1)

    lo.location += Vector((-cx_chim, -cy_chim, -0.040 - min_z))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Probe exact furnace body & firebox bounds (+Y outward front) after scaling
    fb_verts = [
        v.co for v in lo.data.vertices
        if abs(v.co.x) < 0.22 and 1.10 <= v.co.z <= 1.65 and v.co.y > 0.50
    ]
    grate_outer_y = max((v.y for v in fb_verts), default=1.06)
    grate_inner_y = min((v.y for v in fb_verts), default=0.90)
    cornice_pts = [v.co for v in lo.data.vertices if 2.45 <= v.co.z <= 2.76]
    cornice_max_z = max((v.z for v in cornice_pts), default=2.72)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_ember = mats["M_FF_EmberGlow"]

    proc_parts: list[bpy.types.Object] = []

    # 1. PowerConnection Insulator Post at exact Blender (-0.348, +0.755, +3.750)
    pm_x, pm_y, pm_z = -0.348, 0.755, 3.750
    post_bot = cornice_max_z - 0.16
    post_top = pm_z - 0.05
    proc_parts.append(
        mp.create_part(
            "HubPowerPost",
            mp.bm_box((pm_x, pm_y, 0.5 * (post_bot + post_top)), (0.13, 0.13, post_top - post_bot)),
            mat_oak,
            export_col,
            bevel_width=0.01,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubPowerTie",
            mp.bm_beam((-0.05, 0.14, 3.45), (pm_x, pm_y, 3.55), 0.11, 0.11),
            mat_iron,
            export_col,
            bevel_width=0.008,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubPowerRing",
            mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.19, 0.12, 0.12, 16, "Z"),
            mat_iron,
            export_col,
            bevel_width=0.006,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubPowerCore",
            mp.bm_cylinder((pm_x, pm_y, pm_z), 0.085, 0.22, 12, "Z"),
            mat_copper,
            export_col,
            bevel_width=0.005,
            smooth=True,
            bevel_segments=1,
        )
    )

    # 2. ProductionIndicator Bracket at exact Blender (+1.20, +1.45, +2.55)
    proc_parts.append(
        mp.create_part(
            "HubIndArm",
            mp.bm_beam((0.80, 0.82, 2.28), (1.20, 1.45, 2.52), 0.13, 0.11),
            mat_iron,
            export_col,
            bevel_width=0.006,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubIndMount",
            mp.bm_box((1.20, 1.45, 2.55), (0.30, 0.30, 0.10)),
            mat_iron,
            export_col,
            bevel_width=0.006,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubIndCollar",
            mp.bm_box((1.20, 1.45, 2.60), (0.20, 0.20, 0.05)),
            mat_copper,
            export_col,
            bevel_width=0.004,
            smooth=True,
            bevel_segments=1,
        )
    )

    # 3. Solid 6-spoke wrought-iron flywheel + copper drive axle centered on -X side boiler dial
    proc_parts.append(
        mp.create_part(
            "HubFlywheel",
            mp.bm_spoked_wheel((-1.26, 0.0, 1.88), "X", outer_r=0.40, rim_w=0.10, hub_r=0.11, spoke_count=6, spoke_r=0.04, segs=18),
            mat_iron,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubFlywheelAxle",
            mp.bm_cylinder((-1.10, 0.0, 1.88), 0.072, 0.44, 12, "X"),
            mat_copper,
            export_col,
            bevel_width=0.004,
            smooth=True,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "HubFlywheelFlange",
            mp.bm_cylinder((-1.16, 0.0, 1.88), 0.14, 0.08, 14, "X"),
            mat_iron,
            export_col,
            bevel_width=0.005,
            smooth=True,
            bevel_segments=1,
        )
    )

    # 4. Subtle recessed ember bed tucked safely inside the +Y firebox cavity behind grate bars
    ember_y = max(grate_inner_y - 0.03, grate_outer_y - 0.14)
    proc_parts.append(
        mp.create_part(
            "HubEmberCore",
            mp.bm_box((0.0, ember_y, 1.38), (0.36, 0.10, 0.20)),
            mat_ember,
            export_col,
            bevel_width=0.01,
            smooth=True,
            bevel_segments=1,
        )
    )

    # CRITICAL: Box-UV EACH procedural piece BEFORE joining so LowMesh's baked UVMap stays intact
    for part in proc_parts:
        mp.apply_box_uv(part.data, texels_per_meter=0.42)
        _keep_only_uvmap(part.data)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in [lo] + proc_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.join()

    hero = bpy.context.view_layer.objects.active
    mesh_name = "SM_FF_HubHearthBurner"
    hero.name = mesh_name
    hero.data.name = f"{mesh_name}_Mesh"
    _keep_only_uvmap(hero.data)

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

    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)

    ucx_specs = [
        (f"UCX_{mesh_name}_Body", (0.0, 0.0, 1.32), (2.48, 2.40, 2.72)),
        (f"UCX_{mesh_name}_Chimney", (0.0, 0.0, 3.42), (1.05, 1.05, 1.46)),
    ]
    for ucx_name, center, size in ucx_specs:
        ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_iron, export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    cam_loc = Vector((6.2, 7.2, 5.0))
    target = Vector((0.0, 0.0, 2.00))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 44.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((7.5, 8.0, 9.0)), 620.0, 5.0),
        ("Studio_Fill_Light", Vector((-7.5, 5.8, 6.2)), 290.0, 5.5),
        ("Studio_Rim_Light", Vector((-5.8, -7.2, 8.2)), 360.0, 5.0),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    mat_names = [m.name if m else "<None>" for m in hero.data.materials]
    uv_names = [u.name for u in hero.data.uv_layers]
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris:,}, mats={mat_names}, uvs={uv_names}"
    )

    if tris > 10000:
        raise RuntimeError(f"Triangle budget exceeded: {tris} > 10000")
    if mat_names != ["M_FF_HubHearth", "M_FF_WarmOak", "M_FF_WroughtIron", "M_FF_Copper", "M_FF_EmberGlow"]:
        raise RuntimeError(f"Unexpected material slots: {mat_names}")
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
    raise SystemExit(build_hub_hearth())
