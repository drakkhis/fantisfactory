#!/usr/bin/env python3
"""Build Tier 2 medieval Ladder (wood rungs + wrought-iron supports) and 5 Walkways (wood deck + wrought-iron rails)."""
from __future__ import annotations
import math, sys
from pathlib import Path
import bmesh, bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = MODELS_DIR.parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path: sys.path.insert(0, str(TOOLS_DIR))
if str(MODELS_DIR) not in sys.path: sys.path.insert(0, str(MODELS_DIR))

import blender_ue_toolkit as toolkit
import mesh_primitives as mp

BLEND_DIR = REPO_ROOT / "assets/blender/tier02"
EXPORT_DIR = REPO_ROOT / "assets/exports/tier02"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = REPO_ROOT / "assets/qa_renders/tier02"

def _box(parts, name, center, size, mat, col, rot_deg=(0.0, 0.0, 0.0), bevel=0.005):
    parts.append(mp.create_part(name, mp.bm_box(center, size, rot_deg=rot_deg), mat, col, bevel_width=bevel, bevel_segments=1))

def _sheared_rail_bm(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    thickness: float = 0.14,
    height: float = 1.08,
) -> bmesh.types.BMesh:
    """Create a strictly convex 8-vertex sheared prism along a flat or sloped railing run."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy = x1 - x0, y1 - y0
    h_len = math.hypot(dx, dy)
    if h_len < 1e-6:
        raise ValueError(f"Degenerate railing run: {p0} -> {p1}")
    nx, ny = -dy / h_len, dx / h_len
    ht = thickness * 0.5
    bm = bmesh.new()
    bot = [
        bm.verts.new((x0 - nx * ht, y0 - ny * ht, z0)),
        bm.verts.new((x1 - nx * ht, y1 - ny * ht, z1)),
        bm.verts.new((x1 + nx * ht, y1 + ny * ht, z1)),
        bm.verts.new((x0 + nx * ht, y0 + ny * ht, z0)),
    ]
    top = [
        bm.verts.new((x0 - nx * ht, y0 - ny * ht, z0 + height)),
        bm.verts.new((x1 - nx * ht, y1 - ny * ht, z1 + height)),
        bm.verts.new((x1 + nx * ht, y1 + ny * ht, z1 + height)),
        bm.verts.new((x0 + nx * ht, y0 + ny * ht, z0 + height)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def _finish_asset(
    name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple],
    cam_loc: Vector,
    target: Vector,
    skip_icons: bool = False,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    exp_col = toolkit._get_or_create_collection("Export_Model")
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name; joined.data.name = name
    toolkit._link_exclusively(joined, exp_col)
    mp.apply_box_uv(joined.data, texels_per_meter=0.45)
    if len(joined.data.uv_layers) < 2:
        joined.data.uv_layers.new(name="LightMapUV")
        joined.data.uv_layers.active_index = 1
        bpy.ops.object.select_all(action="DESELECT")
        joined.select_set(True); bpy.context.view_layer.objects.active = joined
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.lightmap_pack(PREF_CONTEXT='ALL_FACES', PREF_PACK_IN_ONE=True, PREF_MARGIN_DIV=0.05)
        bpy.ops.object.mode_set(mode="OBJECT")
        joined.data.uv_layers.active_index = 0
    mp.apply_weighted_normals(joined)
    for entry in ucx_boxes:
        cname, loc, dim = entry[0], entry[1], entry[2]
        rot_deg = entry[3] if len(entry) >= 4 else (0.0, 0.0, 0.0)
        bm = mp.bm_box(loc, dim, rot_deg=rot_deg)
        me = bpy.data.meshes.new(cname); bm.to_mesh(me); bm.free()
        co = bpy.data.objects.new(cname, me); co.location = (0.0, 0.0, 0.0)
        co.display_type = "WIRE"; co.hide_render = True
        toolkit._link_exclusively(co, exp_col)
    for cname, bm in (ucx_bmeshes or []):
        me = bpy.data.meshes.new(cname); bm.to_mesh(me); bm.free()
        co = bpy.data.objects.new(cname, me); co.location = (0.0, 0.0, 0.0)
        co.display_type = "WIRE"; co.hide_render = True
        toolkit._link_exclusively(co, exp_col)
    tris = sum(len(p.vertices) - 2 for p in joined.data.polygons)
    bpath = BLEND_DIR / f"{name}.blend"
    fpath = EXPORT_DIR / f"{name}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(bpath))
    if toolkit.cmd_validate_export(bpath, fpath) != 0:
        raise RuntimeError(f"validate-export failed for {name}")
    if not skip_icons:
        icon_stem = name[6:] if name.startswith("SM_FF_") else name
        toolkit.cmd_render_icon(bpath, ICON_DIR / f"T_Icon_{icon_stem}_256.png", ICON_DIR / f"T_Icon_{icon_stem}_512.png")
    mp.render_qa_sheet(bpath, QA_DIR / f"QA_{name}.png", cam_loc, target, cam_lens=45.0, samples=20)
    print(f"[OK] {name}: {tris} tris -> {fpath.name}")

def build_ladder():
    toolkit.cmd_init_template()
    mats = mp.ensure_t2_materials()
    col = toolkit._get_or_create_collection("Export_Model")
    iron, oak = mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"]
    parts = []
    # Wrought-iron side rails + wall brackets (X = +/-0.355m, Y = -0.055m, Z = 0..2.00m)
    for sx in (-0.355, 0.355):
        _box(parts, "Rail", (sx, -0.055, 1.00), (0.055, 0.065, 2.00), iron, col, bevel=0.006)
        for cz in (0.04, 1.00, 1.96):
            _box(parts, "Bracket", (sx, -0.032, cz), (0.070, 0.085, 0.055), iron, col, bevel=0.004)
    # 6 wooden rungs with wrought-iron end ferrules
    for i in range(6):
        rz = 0.16 + i * 0.333
        parts.append(mp.create_part("Rung", mp.bm_cylinder((0.0, -0.055, rz), 0.022, 0.66, 12, axis="X"), oak, col, bevel_width=0.0))
        for sx in (-0.315, 0.315):
            parts.append(mp.create_part("Ferrule", mp.bm_cylinder((sx, -0.055, rz), 0.028, 0.045, 10, axis="X"), iron, col, bevel_width=0.0))
    _finish_asset("SM_FF_Ladder", parts, [("UCX_SM_FF_Ladder_01", (0.0, -0.05, 1.0), (0.77, 0.12, 2.00))], Vector((1.6, -2.0, 1.4)), Vector((0.0, -0.05, 1.0)))

def _add_flat_deck(parts, x0, x1, wood, oak, iron, col):
    cx = (x0 + x1) * 0.5; sx = x1 - x0
    n_planks = 8; pw = (4.0 - 0.16) / n_planks
    for i in range(n_planks):
        py = -2.0 + 0.08 + pw * (i + 0.5)
        _box(parts, "Plank", (cx, py, -0.038), (sx - 0.04, pw - 0.012, 0.075), wood, col)
    _box(parts, "FrameY0", (cx, -1.96, -0.07), (sx, 0.08, 0.14), iron, col)
    _box(parts, "FrameY1", (cx,  1.96, -0.07), (sx, 0.08, 0.14), iron, col)
    _box(parts, "FrameX0", (x0 + 0.04, 0.0, -0.07), (0.08, 3.84, 0.14), iron, col)
    _box(parts, "FrameX1", (x1 - 0.04, 0.0, -0.07), (0.08, 3.84, 0.14), iron, col)
    for bx in (x0 + sx * 0.25, x0 + sx * 0.5, x0 + sx * 0.75):
        _box(parts, "Joist", (bx, 0.0, -0.12), (0.11, 3.84, 0.12), oak, col)

def _add_railing(parts, p0, p1, iron, col):
    v = Vector(p1) - Vector(p0); L = v.length; u = v.normalized()
    yaw = math.degrees(math.atan2(u.y, u.x))
    pitch = math.degrees(math.atan2(-u.z, math.hypot(u.x, u.y)))
    mid = (Vector(p0) + Vector(p1)) * 0.5
    for t in (0.04, 0.5, 0.96):
        q = Vector(p0).lerp(Vector(p1), t)
        _box(parts, "Post", (q.x, q.y, q.z + 0.52), (0.07, 0.07, 1.06), iron, col, bevel=0.006)
        _box(parts, "Finial", (q.x, q.y, q.z + 1.06), (0.10, 0.10, 0.05), iron, col, bevel=0.006)
    for rz, bh in ((1.02, 0.06), (0.54, 0.04), (0.08, 0.09)):
        _box(parts, "Rail", (mid.x, mid.y, mid.z + rz), (L, 0.05, bh), iron, col, rot_deg=(0.0, pitch, yaw), bevel=0.004)

def build_walkway(name: str, x0: float, x1: float, rails: list[tuple], is_ramp: bool = False, skip_icons: bool = False):
    toolkit.cmd_init_template()
    mats = mp.ensure_t2_materials()
    col = toolkit._get_or_create_collection("Export_Model")
    wood, oak, iron = mats["M_FF_TimberPlanks"], mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"]
    parts = []
    if is_ramp:
        L = math.hypot(4.0, 2.0); pitch = math.degrees(math.atan2(2.0, 4.0))
        for i in range(8):
            py = -2.0 + 0.08 + ((4.0 - 0.16) / 8) * (i + 0.5)
            _box(parts, "RampPlank", (-2.0, py, 0.96), (L, 0.44, 0.08), wood, col, rot_deg=(0.0, pitch, 0.0))
        rail_ucx: list[tuple[str, bmesh.types.BMesh]] = []
        for idx, ry in enumerate((-1.94, 1.94), start=1):
            _box(parts, "RampStringer", (-2.0, ry, 0.92), (L, 0.09, 0.15), iron, col, rot_deg=(0.0, pitch, 0.0))
            _add_railing(parts, (0.0, ry, 0.0), (-4.0, ry, 2.0), iron, col)
            rail_ucx.append((f"UCX_{name}_Rail{idx:02d}", _sheared_rail_bm((0.0, ry, 0.0), (-4.0, ry, 2.0), thickness=0.14, height=1.08)))
        ucx = [("UCX_SM_FF_Walkway_Ramp_01", (-2.0, 0.0, 0.92), (L, 4.0, 0.16), (0.0, pitch, 0.0))]
        _finish_asset(name, parts, ucx, Vector((4.2, -5.2, 4.2)), Vector((-2.0, 0.0, 1.0)), skip_icons=skip_icons, ucx_bmeshes=rail_ucx)
    else:
        _add_flat_deck(parts, x0, x1, wood, oak, iron, col)
        rail_ucx = []
        for idx, (p0, p1) in enumerate(rails, start=1):
            _add_railing(parts, p0, p1, iron, col)
            rail_ucx.append((f"UCX_{name}_Rail{idx:02d}", _sheared_rail_bm(p0, p1, thickness=0.14, height=1.08)))
        cx = (x0 + x1) * 0.5
        _finish_asset(name, parts, [(f"UCX_{name}_Deck", (cx, 0.0, -0.08), (4.0, 4.0, 0.16))], Vector((cx + 5.5, -5.5, 4.2)), Vector((cx, 0.0, 0.4)), skip_icons=skip_icons, ucx_bmeshes=rail_ucx)

def main():
    only_ramp = "--only-ramp" in sys.argv
    only_walkways = "--only-walkways" in sys.argv
    skip_icons = "--skip-icons" in sys.argv or only_walkways
    if only_ramp:
        build_walkway("SM_FF_Walkway_Ramp", -4.0, 0.0, [], is_ramp=True, skip_icons=True)
        return
    if not only_walkways:
        build_ladder()
    build_walkway("SM_FF_Walkway_Straight", -4.0, 0.0, [((-4.0, -1.94, 0.0), (0.0, -1.94, 0.0)), ((-4.0, 1.94, 0.0), (0.0, 1.94, 0.0))], skip_icons=skip_icons)
    build_walkway("SM_FF_Walkway_Turn",      0.0, 4.0, [(( 3.94, -2.0, 0.0), (3.94, 2.0, 0.0)), (( 0.0, 1.94, 0.0), (4.0, 1.94, 0.0))], skip_icons=skip_icons)
    build_walkway("SM_FF_Walkway_T",         0.0, 4.0, [(( 3.94, -2.0, 0.0), (3.94, 2.0, 0.0))], skip_icons=skip_icons)
    if not only_walkways:
        build_walkway("SM_FF_Walkway_Cross", 0.0, 4.0, [], skip_icons=skip_icons)
    build_walkway("SM_FF_Walkway_Ramp",     -4.0, 0.0, [], is_ramp=True, skip_icons=skip_icons)

if __name__ == "__main__":
    main()
