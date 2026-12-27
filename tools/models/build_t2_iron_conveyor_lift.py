#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the 6 modular meshes of Tier 2
Mk.2 Iron Chain Lift (Build_ConveyorLiftMk2_C):
  1. SM_FF_IronLift_Bottom   (X [-1.08,+1.08], Y [-1.09,+1.09], Z [-0.62,+2.24])
  2. SM_FF_IronLift_Top      (X [-1.09,+1.09], Y [-1.09,+1.09], Z [-1.14,+1.74])
  3. SM_FF_IronLift_Mid      (X [-1.06,-0.41], Y [-0.89,+0.89], Z [ 0.00,+2.00])
  4. SM_FF_IronLift_HalfMid  (height = 1.00m)
  5. SM_FF_IronLift_Bellow   (X [ 0.00,+1.00], Y [-1.00,+1.00], Z [-0.41,+1.51])
  6. SM_FF_IronLift_Shelf    (X [-0.66,+0.64], Y [-0.62,+0.62], Z [-0.38,+0.72])
Plus composite icon T_Icon_IronLift_Mk2_{256,512}.png & QA_IronLift_Mk2.png.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_iron_conveyor_lift.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"


def _finalize_part_mesh(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    texels_per_meter: float = 0.50,
) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    mp.apply_box_uv(hero.data, texels_per_meter=texels_per_meter, strip_tag=True)
    mp.apply_weighted_normals(hero)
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

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(f"[OK] Built {mesh_name}: min=({mn[0]:.2f},{mn[1]:.2f},{mn[2]:.2f}) max=({mx[0]:.2f},{mx[1]:.2f},{mx[2]:.2f}) tris~={tris}")

    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, EXPORT_DIR / f"{mesh_name}.fbx")


def _parts_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone, iron, steel, brass = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"]
    parts = [
        mp.create_part("IBot_StoneFoot", mp.bm_box((0.0, 0.0, -0.35), (2.10, 2.10, 0.54)), stone, col, 0.025, bevel_segments=1),
        mp.create_part("IBot_SillPlate", mp.bm_box((0.0, 0.0, -0.01), (2.16, 2.16, 0.14)), iron, col, 0.015, bevel_segments=1),
        mp.create_part("IBot_BackArmor", mp.bm_box((-0.91, 0.0, 1.15), (0.26, 1.84, 2.18)), iron, col, 0.018, bevel_segments=1),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"IBot_SidePost_{sy}", mp.bm_box((-0.75, sy * 0.97, 1.15), (0.62, 0.18, 2.18)), iron, col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"IBot_SideCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.60), (1.46, 0.14, 1.08)), steel, col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"IBot_HoodFlange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.60), (0.20, 0.21, 1.08)), iron, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"IBot_BearingCap_{sy}", mp.bm_cylinder((-0.05, sy * 0.90, -0.10), 0.15, 0.12, 16, "Y"), brass, col, 0.008, bevel_segments=1))
        for rz in (0.26, 0.60, 0.94):
            parts.append(mp.create_part(f"IBot_Rivet_{sy}_{rz:.2f}", mp.bm_cylinder((0.96, sy * 1.072, rz), 0.024, 0.016, 8, "Y"), steel, col, 0.003, bevel_segments=1))
    mp.add_lift_bottom_eye_slot_collar(
        parts,
        "IBot",
        col,
        mat_lintel=iron,
        mat_wall=iron,
        mat_inner=steel,
        mat_rim=steel,
        mat_void=mats.get("M_FF_PortVoid"),
    )
    parts.append(mp.create_part("IBot_SprocketDrum", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.24, 1.64, 20, "Y"), steel, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("IBot_Axle", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.09, 2.18, 12, "Y"), iron, col, 0.005, bevel_segments=1))
    mp.add_port_void_plane(parts, "IBot_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats.get("M_FF_PortVoid"))
    return parts


def _parts_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron, steel, brass = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"]
    parts = [
        mp.create_part("ITop_BackArmor", mp.bm_box((-0.91, 0.0, 0.01), (0.26, 1.84, 2.30)), iron, col, 0.018, bevel_segments=1),
        mp.create_part("ITop_HeadCap", mp.bm_frustum(1.32, 1.68, 1.07, 1.07, 0.86, 0.86, 0.0, 0.0), iron, col, 0.02, bevel_segments=1),
        mp.create_part("ITop_RoofPlate", mp.bm_box((0.0, 0.0, 1.71), (1.64, 1.64, 0.06)), steel, col, 0.01, bevel_segments=1),
        mp.create_part("ITop_CorniceRim", mp.bm_box((0.0, 0.0, 1.24), (2.18, 2.18, 0.16)), iron, col, 0.012, bevel_segments=1),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"ITop_VertPost_{sy}", mp.bm_box((-0.75, sy * 0.97, 0.01), (0.62, 0.18, 2.30)), iron, col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"ITop_PortCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.59), (1.46, 0.14, 1.14)), steel, col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"ITop_HoodFlange_{sy}", mp.bm_box((0.96, sy * 0.965, 0.59), (0.20, 0.21, 1.14)), iron, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"ITop_Bearing_{sy}", mp.bm_cylinder((-0.20, sy * 0.90, 1.09), 0.13, 0.12, 16, "Y"), brass, col, 0.008, bevel_segments=1))
        for rz in (0.24, 0.59, 0.94):
            parts.append(mp.create_part(f"ITop_Rivet_{sy}_{rz:.2f}", mp.bm_cylinder((0.96, sy * 1.072, rz), 0.024, 0.016, 8, "Y"), steel, col, 0.003, bevel_segments=1))
    mp.add_lift_top_eye_slot_collar(
        parts,
        "ITop",
        col,
        mat_sill=iron,
        mat_wall=iron,
        mat_inner=steel,
        mat_rim=steel,
        mat_floor=iron,
        mat_void=mats.get("M_FF_PortVoid"),
    )
    parts.append(mp.create_part("ITop_SprocketDrum", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.16, 1.66, 20, "Y"), steel, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("ITop_Axle", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.08, 2.18, 12, "Y"), iron, col, 0.005, bevel_segments=1))
    mp.add_port_void_plane(parts, "ITop_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats.get("M_FF_PortVoid"))
    return parts


def _parts_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron, steel, oak = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_WarmOak"]
    parts = [
        mp.create_part("IMid_BackPlate", mp.bm_box((-0.85, 0.0, height * 0.5), (0.20, 1.64, height)), iron, col, 0.014, bevel_segments=1),
        mp.create_part("IMid_SeamFlange", mp.bm_box((-0.70, 0.0, 0.09), (0.56, 1.76, 0.10)), steel, col, 0.01, bevel_segments=1),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"IMid_RailPost_{sy}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.28, 0.20, height)), iron, col, 0.014, bevel_segments=1))
        # Exposed iron lift chains along side channels matching T2_03 center-top study
        n_links = 8 if height > 1.5 else 4
        for li in range(n_links):
            zl = (li + 0.5) * (height / float(n_links))
            parts.append(mp.create_part(f"IMid_Chain_{sy}_{li}", mp.bm_box((-0.455, sy * 0.60, zl), (0.085, 0.095, height / float(n_links) * 0.78)), steel, col, 0.008, bevel_segments=1))
    # X-truss iron back struts & horizontal oak rub-batten strips
    n_bays = 2 if height > 1.5 else 1
    for b in range(n_bays):
        zb = b * (height / float(n_bays))
        zt = (b + 1) * (height / float(n_bays))
        parts.append(mp.create_part(f"IMid_DiagA_{b}", mp.bm_beam((-0.66, -0.68, zb + 0.08), (-0.66, 0.68, zt - 0.08), 0.09, 0.09), iron, col, 0.007, bevel_segments=1))
        parts.append(mp.create_part(f"IMid_DiagB_{b}", mp.bm_beam((-0.66, 0.68, zb + 0.08), (-0.66, -0.68, zt - 0.08), 0.09, 0.09), iron, col, 0.007, bevel_segments=1))
        parts.append(mp.create_part(f"IMid_OakBumper_{b}", mp.bm_box((-0.73, 0.0, (zb + zt) * 0.5), (0.08, 1.38, 0.12)), oak, col, 0.008, bevel_segments=1))
    return parts


def _parts_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron, steel = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"]
    parts = [
        mp.create_part("IBel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), iron, col, 0.014, bevel_segments=1),
        mp.create_part("IBel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), iron, col, 0.014, bevel_segments=1),
    ]
    mp.add_lift_hollow_bellow_collar(parts, "IBel", col, steel, bevel_width=0.012)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"IBel_Side_{sy}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), iron, col, 0.014, bevel_segments=1))
    return parts


def _parts_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    iron, steel, brass = mats["M_FF_WroughtIron"], mats["M_FF_MithrilSteel"], mats["M_FF_Brass"]
    parts = [
        mp.create_part("IShelf_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.06, 1.20, 0.14)), iron, col, 0.014, bevel_segments=1),
        mp.create_part("IShelf_BackPlate", mp.bm_box((-0.565, 0.0, 0.27), (0.13, 1.16, 0.82)), steel, col, 0.01, bevel_segments=1),
        mp.create_part("IShelf_Hook", mp.bm_box((-0.645, 0.0, 0.62), (0.03, 0.34, 0.20)), brass, col, 0.008, bevel_segments=1),
        mp.create_part("IShelf_FrontLip", mp.bm_box((0.60, 0.0, -0.01), (0.08, 1.24, 0.18)), iron, col, 0.008, bevel_segments=1),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"IShelf_Gusset_{sy}", mp.bm_beam((-0.49, sy * 0.53, 0.62), (0.50, sy * 0.53, 0.03), 0.09, 0.07), iron, col, 0.006, bevel_segments=1))
        parts.append(mp.create_part(f"IShelf_Skid_{sy}", mp.bm_box((0.03, sy * 0.42, -0.25), (1.02, 0.14, 0.26)), iron, col, 0.012, bevel_segments=1))
    return parts


def _render_composite_lift_icon() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, texels_per_meter=0.50, strip_tag=True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_parts_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_parts_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (3.05, 4.45):
        _place(_parts_shelf(mats, col), (0.05, 0.0, sz))

    target = Vector((0.0, 0.0, 3.70))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((8.2, -7.8, 6.4))
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in [
        ("Studio_Key_Light", Vector((9.0, -9.5, 11.5)), 2600.0, 6.0),
        ("Studio_Fill_Light", Vector((-9.0, -6.5, 7.5)), 1100.0, 7.5),
        ("Studio_Rim_Light", Vector((-6.0, 9.5, 10.5)), 1400.0, 5.5),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    blend_path = SCRATCH_BLEND_DIR / "Icon_IronLift_Mk2.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    toolkit.cmd_render_icon(
        blend_path,
        EXPORT_DIR / "icons" / "T_Icon_IronLift_Mk2_256.png",
        EXPORT_DIR / "icons" / "T_Icon_IronLift_Mk2_512.png",
    )
    mp.render_qa_sheet(blend_path, mp.QA_T2_DIR / "QA_IronLift_Mk2.png", Vector((8.2, -7.8, 6.4)), target, cam_lens=42.0)


def main() -> int:
    specs = [
        ("SM_FF_IronLift_Bottom", _parts_bottom, [("UCX_SM_FF_IronLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_IronLift_Top", _parts_top, [("UCX_SM_FF_IronLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_IronLift_Mid", lambda m, c: _parts_mid(2.00, m, c), [("UCX_SM_FF_IronLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_IronLift_HalfMid", lambda m, c: _parts_mid(1.00, m, c), [("UCX_SM_FF_IronLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_IronLift_Bellow", _parts_bellow, [("UCX_SM_FF_IronLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_IronLift_Shelf", _parts_shelf, []),
    ]
    for mesh_name, builder_fn, ucx_boxes in specs:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t2_materials()
        parts = builder_fn(mats, col)
        _finalize_part_mesh(mesh_name, parts, ucx_boxes, col, mats["M_FF_WroughtIron"])

    _render_composite_lift_icon()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
