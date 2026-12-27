#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the 6 modular meshes of Tier 1
Mk.1 Wooden Bucket Lift (Build_ConveyorLiftMk1_C):
  1. SM_FF_WoodLift_Bottom   (van: X [-1.06,+1.07], Y [-1.08,+1.08], Z [-0.64,+2.25])
  2. SM_FF_WoodLift_Top      (van: X [-1.06,+1.07], Y [-1.08,+1.08], Z [-1.15,+1.74])
  3. SM_FF_WoodLift_Mid      (van: X [-1.06,-0.41], Y [-0.89,+0.89], Z [ 0.00,+2.20])
  4. SM_FF_WoodLift_HalfMid  (van: X [-1.06,-0.41], Y [-0.89,+0.89], Z [ 0.00,+1.20])
  5. SM_FF_WoodLift_Bellow   (van: X [ 0.00,+1.00], Y [-0.99,+0.99], Z [-0.41,+1.52])
  6. SM_FF_WoodLift_Shelf    (van: X [-0.64,+0.64], Y [-0.64,+0.64], Z [-0.40,+0.72])
Plus composite icon T_Icon_WoodLift_Mk1_{256,512}.png.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_wood_conveyor_lift.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"


def _finalize_part_mesh(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    texels_per_meter: float = 0.48,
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
    sz = [mx[i] - mn[i] for i in range(3)]
    print(
        f"[OK] Built {mesh_name}: min=({mn[0]:.2f}, {mn[1]:.2f}, {mn[2]:.2f}), "
        f"max=({mx[0]:.2f}, {mx[1]:.2f}, {mx[2]:.2f}), size=({sz[0]:.2f}x{sz[1]:.2f}x{sz[2]:.2f})m"
    )

    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, EXPORT_DIR / f"{mesh_name}.fbx")


def _parts_bottom(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Bottom lift boot: X in [-1.08,+1.08], Y in [-1.09,+1.09], Z in [-0.62,+2.24]. Zero coplanar faces."""
    oak, planks, stone, iron, copper = mats["M_FF_WarmOak"], mats["M_FF_TimberPlanks"], mats["M_FF_RoughStone"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"]
    parts = [
        mp.create_part("Bot_StoneBoot", mp.bm_box((0.0, 0.0, -0.35), (2.10, 2.10, 0.54)), stone, col, 0.025),
        mp.create_part("Bot_SillBed", mp.bm_box((0.0, 0.0, -0.01), (2.16, 2.16, 0.14)), oak, col, 0.015),
        mp.create_part("Bot_BackWall", mp.bm_box((-0.91, 0.0, 1.15), (0.26, 1.84, 2.18)), planks, col, 0.02),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Bot_SideRail_{sy}", mp.bm_box((-0.75, sy * 0.97, 1.15), (0.62, 0.18, 2.18)), oak, col, 0.015))
        parts.append(mp.create_part(f"Bot_SideCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.60), (1.46, 0.14, 1.08)), oak, col, 0.015))
        parts.append(mp.create_part(f"Bot_Bracket_{sy}", mp.bm_box((0.96, sy * 0.965, 0.60), (0.20, 0.21, 1.08)), iron, col, 0.01))
        parts.append(mp.create_part(f"Bot_Bearing_{sy}", mp.bm_cylinder((-0.05, sy * 0.90, -0.10), 0.14, 0.12, 18, "Y"), copper, col, 0.008))
        for rz in (0.26, 0.60, 0.94):
            parts.append(mp.create_part(f"Bot_BracketRivet_{sy}_{rz:.2f}", mp.bm_cylinder((0.96, sy * 1.072, rz), 0.024, 0.016, 8, "Y"), iron, col, 0.003))
    mp.add_lift_bottom_eye_slot_collar(
        parts,
        "Bot",
        col,
        mat_lintel=iron,
        mat_wall=oak,
        mat_inner=planks,
        mat_rim=iron,
        mat_void=mats.get("M_FF_PortVoid"),
    )
    parts.append(mp.create_part("Bot_LowerRoller", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.24, 1.64, 24, "Y"), copper, col, 0.01))
    parts.append(mp.create_part("Bot_Axle", mp.bm_cylinder((-0.05, 0.0, -0.10), 0.09, 2.18, 16, "Y"), iron, col, 0.006))
    mp.add_port_void_plane(parts, "Bot_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats.get("M_FF_PortVoid"))
    return parts


def _parts_top(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Top lift headhouse: X in [-1.09,+1.09], Y in [-1.09,+1.09], Z in [-1.14,+1.74]. Zero coplanar faces."""
    oak, planks, iron, copper = mats["M_FF_WarmOak"], mats["M_FF_TimberPlanks"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"]
    parts = [
        mp.create_part("Top_BackWall", mp.bm_box((-0.91, 0.0, 0.01), (0.26, 1.84, 2.30)), planks, col, 0.02),
        mp.create_part("Top_CapRoof", mp.bm_frustum(1.32, 1.68, 1.07, 1.07, 0.86, 0.86, cx=0.0, cy=0.0), oak, col, 0.022),
        mp.create_part("Top_RoofPeakPlate", mp.bm_box((0.0, 0.0, 1.71), (1.64, 1.64, 0.06)), iron, col, 0.01),
        mp.create_part("Top_RoofRim", mp.bm_box((0.0, 0.0, 1.24), (2.18, 2.18, 0.16)), iron, col, 0.012),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Top_VertPost_{sy}", mp.bm_box((-0.75, sy * 0.97, 0.01), (0.62, 0.18, 2.30)), oak, col, 0.015))
        parts.append(mp.create_part(f"Top_PortCheek_{sy}", mp.bm_box((0.29, sy * 0.96, 0.59), (1.46, 0.14, 1.14)), oak, col, 0.015))
        parts.append(mp.create_part(f"Top_PortIron_{sy}", mp.bm_box((0.96, sy * 0.965, 0.59), (0.20, 0.21, 1.14)), iron, col, 0.01))
        parts.append(mp.create_part(f"Top_Bearing_{sy}", mp.bm_cylinder((-0.20, sy * 0.90, 1.09), 0.13, 0.12, 18, "Y"), copper, col, 0.008))
        for rz in (0.24, 0.59, 0.94):
            parts.append(mp.create_part(f"Top_PortRivet_{sy}_{rz:.2f}", mp.bm_cylinder((0.96, sy * 1.072, rz), 0.024, 0.016, 8, "Y"), iron, col, 0.003))
    mp.add_lift_top_eye_slot_collar(
        parts,
        "Top",
        col,
        mat_sill=iron,
        mat_wall=oak,
        mat_inner=planks,
        mat_rim=iron,
        mat_floor=oak,
        mat_void=mats.get("M_FF_PortVoid"),
    )
    parts.append(mp.create_part("Top_HeadPulley", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.16, 1.66, 24, "Y"), copper, col, 0.012))
    parts.append(mp.create_part("Top_Axle", mp.bm_cylinder((-0.20, 0.0, 1.09), 0.08, 2.18, 16, "Y"), iron, col, 0.006))
    mp.add_port_void_plane(parts, "Top_PortVoid", (-0.75, 0.0, 0.58), 1.66, 1.12, "+X", col, thickness=0.04, mat_void=mats.get("M_FF_PortVoid"))
    return parts


def _parts_mid(height: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Mid / HalfMid spine frame: exact step height (2.00m / 1.00m) with proud iron seam collar."""
    oak, planks, iron = mats["M_FF_WarmOak"], mats["M_FF_TimberPlanks"], mats["M_FF_WroughtIron"]
    parts = [
        mp.create_part("Mid_BackSpine", mp.bm_box((-0.85, 0.0, height * 0.5), (0.22, 1.64, height)), planks, col, 0.015),
        mp.create_part("Mid_SeamBand", mp.bm_box((-0.70, 0.0, 0.09), (0.56, 1.76, 0.10)), iron, col, 0.01),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Mid_RailPost_{sy}", mp.bm_box((-0.59, sy * 0.76, height * 0.5), (0.30, 0.20, height)), oak, col, 0.015))
        parts.append(mp.create_part(f"Mid_ChainTrack_{sy}", mp.bm_box((-0.455, sy * 0.60, height * 0.5), (0.09, 0.12, height)), iron, col, 0.008))
    n_rungs = 4 if height > 1.5 else 2
    for i in range(n_rungs):
        zr = (i + 0.5) * (height / float(n_rungs))
        parts.append(mp.create_part(f"Mid_Rung_{i}", mp.bm_box((-0.67, 0.0, zr), (0.14, 1.32, 0.14)), iron, col, 0.008))
    return parts


def _parts_bellow(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Connector sleeve: X in [0.00, +1.00], Y in [-1.00, +1.00], Z in [-0.41, +1.51]. Hollow collar open through."""
    oak, iron = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"]
    parts = [
        mp.create_part("Bel_Floor", mp.bm_box((0.50, 0.0, -0.28), (1.00, 1.88, 0.20)), oak, col, 0.015),
        mp.create_part("Bel_Roof", mp.bm_box((0.50, 0.0, 1.38), (1.00, 1.88, 0.20)), oak, col, 0.015),
    ]
    mp.add_lift_hollow_bellow_collar(parts, "Bel", col, iron, bevel_width=0.012)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Bel_SideWall_{sy}", mp.bm_box((0.50, sy * 0.88, 0.55), (1.00, 0.16, 1.46)), oak, col, 0.015))
    return parts


def _parts_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Moving bucket shelf: X in [-0.66, +0.64], Y in [-0.62, +0.62], Z in [-0.38, +0.72]. Zero coplanar faces."""
    oak, iron, copper = mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_Copper"]
    parts = [
        mp.create_part("Shelf_Deck", mp.bm_box((0.03, 0.0, -0.05), (1.06, 1.20, 0.14)), oak, col, 0.015),
        mp.create_part("Shelf_BackPlate", mp.bm_box((-0.565, 0.0, 0.27), (0.13, 1.16, 0.82)), iron, col, 0.01),
        mp.create_part("Shelf_HookLug", mp.bm_box((-0.645, 0.0, 0.62), (0.03, 0.34, 0.20)), copper, col, 0.008),
        mp.create_part("Shelf_FrontLip", mp.bm_box((0.60, 0.0, -0.01), (0.08, 1.24, 0.18)), iron, col, 0.008),
    ]
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"Shelf_Gusset_{sy}", mp.bm_beam((-0.49, sy * 0.53, 0.62), (0.50, sy * 0.53, 0.03), 0.09, 0.07), iron, col, 0.006))
        parts.append(mp.create_part(f"Shelf_Skid_{sy}", mp.bm_box((0.03, sy * 0.42, -0.25), (1.02, 0.14, 0.26)), oak, col, 0.012))
    return parts


def _render_composite_lift_icon() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()

    def _place(objs: list[bpy.types.Object], offset: tuple[float, float, float]) -> None:
        ox, oy, oz = offset
        for o in objs:
            mp.apply_box_uv(o.data, texels_per_meter=0.48, strip_tag=True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x + ox, o.location.y + oy, o.location.z + oz)

    _place(_parts_bottom(mats, col), (0.0, 0.0, 0.64))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 2.00))
    _place(_parts_mid(2.00, mats, col), (0.0, 0.0, 4.00))
    _place(_parts_top(mats, col), (0.0, 0.0, 5.80))
    for sz in (3.05, 4.45):
        _place(_parts_shelf(mats, col), (0.05, 0.0, sz))

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    target = Vector((0.0, 0.0, 3.70))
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
    blend_path = SCRATCH_BLEND_DIR / "Icon_WoodLift_Mk1.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    toolkit.cmd_render_icon(
        blend_path,
        EXPORT_DIR / "icons" / "T_Icon_WoodLift_Mk1_256.png",
        EXPORT_DIR / "icons" / "T_Icon_WoodLift_Mk1_512.png",
    )
    mp.render_qa_sheet(blend_path, mp.QA_DIR / "QA_WoodLift_Mk1.png", Vector((8.2, -7.8, 6.4)), target, cam_lens=42.0)


def main() -> int:
    specs = [
        ("SM_FF_WoodLift_Bottom", _parts_bottom, [("UCX_SM_FF_WoodLift_Bottom_01", (0.0, 0.0, 0.80), (2.10, 2.10, 2.86))]),
        ("SM_FF_WoodLift_Top", _parts_top, [("UCX_SM_FF_WoodLift_Top_01", (0.0, 0.0, 0.28), (2.10, 2.10, 2.86))]),
        ("SM_FF_WoodLift_Mid", lambda m, c: _parts_mid(2.00, m, c), [("UCX_SM_FF_WoodLift_Mid_01", (-0.68, 0.0, 1.00), (0.56, 1.76, 2.00))]),
        ("SM_FF_WoodLift_HalfMid", lambda m, c: _parts_mid(1.00, m, c), [("UCX_SM_FF_WoodLift_HalfMid_01", (-0.68, 0.0, 0.50), (0.56, 1.76, 1.00))]),
        ("SM_FF_WoodLift_Bellow", _parts_bellow, [("UCX_SM_FF_WoodLift_Bellow_01", (0.50, 0.0, 0.55), (1.00, 1.94, 1.92))]),
        ("SM_FF_WoodLift_Shelf", _parts_shelf, []),
    ]
    for mesh_name, builder_fn, ucx_boxes in specs:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t0_materials()
        parts = builder_fn(mats, col)
        _finalize_part_mesh(mesh_name, parts, ucx_boxes, col, mats["M_FF_WroughtIron"])

    _render_composite_lift_icon()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
