#!/usr/bin/env python3
"""
Phase 4 Assembler & UE5 Exporter for The Keep HUB Courtyard Lamp Post
(SM_FF_HubLanternPost, instanced x4 at SW/SE/NW/NE courtyard corners from HUB Stage 5+).

Inputs:
  - pipeline/ai_refinement/clean_retopo/hub_lantern_post_baked.blend (16k watertight Direct3D-V3 sculpt)
  - assets/textures/custom/hub_img2mesh/T_FF_HubLantern_{BaseColor,NormalDX,ORM}.png

Upgrades performed deterministically:
  1. Preserves the entire Direct3D-V3 forged wrought-iron pole, decorative leaves,
     shepherd's-crook scroll, suspension ring, hammered copper dome, and lower copper cup
     (keeping its baked UltraTex UVMap 100% untouched!).
  2. Replaces the bottom stone plinth (which suffered BiRefNet background clipping) with a
     crisp, beveled 2-tiered octagonal stone plinth matching The Keep's courtyard masonry
     (M_FF_StoneCobble + M_FF_DressedStone).
  3. Opens the opaque lantern window block between the hammered copper dome and lower copper
     cup, installing 6 slender wrought-iron mullions, a brass wick cup, and a single-walled
     crystal-clear hexagonal glass sleeve (M_FF_ClearCisternGlass — zero extra ShaderMapHashes!)
     so live C++ dancing flames (SM_FF_TorchFlame at local (+0.669, 0.0, +2.34) m) burn
     visibly inside the glass lantern!

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_hub_lantern_post_d3d.py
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

BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "hub_lantern_post_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
BC_TEX = TEX_DIR / "T_FF_HubLantern_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_HubLantern_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_HubLantern_ORM.png"

BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_HubLanternPost.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_HubLanternPost.fbx"
QA_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "qa" / "QA_SM_FF_HubLanternPost.png"

TARGET_HEIGHT = 3.550


def _ensure_white_col(mesh: bpy.types.Mesh) -> None:
    attr = mesh.color_attributes.get("Col")
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _prep_proc_part(obj: bpy.types.Object, tpm: float = 1.4, smooth_wn: bool = True) -> bpy.types.Object:
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    mp.apply_box_uv(obj.data, texels_per_meter=tpm, strip_tag=True)
    if smooth_wn:
        mp.apply_weighted_normals(obj)
    while len(obj.data.uv_layers) < 2:
        obj.data.uv_layers.new(name="Lightmap")
    obj.data.uv_layers[0].name = "UVMap"
    obj.data.uv_layers[1].name = "Lightmap"
    obj.data.uv_layers.active_index = 0
    return obj


def _seal_bmesh_watertight(bm: bmesh.types.BMesh) -> None:
    """Close any open boundary loops created by planar/window slicing without disturbing existing UVs."""
    for _ in range(6):
        loose_v = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_v:
            bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
        be_edges = [e for e in bm.edges if e.is_boundary]
        if not be_edges:
            break
        bmesh.ops.holes_fill(bm, edges=be_edges, sides=0)
        be_edges2 = [e for e in bm.edges if e.is_boundary]
        if be_edges2:
            whisker_faces = list({f for e in be_edges2 for f in e.link_faces if sum(1 for ee in f.edges if ee.is_boundary) >= 2})
            if whisker_faces:
                bmesh.ops.delete(bm, geom=whisker_faces, context="FACES")
            else:
                bmesh.ops.contextual_create(bm, geom=be_edges2)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def build_hub_lantern_post() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mats = mp.ensure_t2_materials()
    fluid_mats = mp.ensure_cistern_fluid_materials()
    mat_lantern = toolkit._build_pbr_material_from_paths("M_FF_HubLantern", BC_TEX, NX_TEX, ORM_TEX)
    mat_glass = fluid_mats["M_FF_ClearCisternGlass"]
    mat_cobble = mats["M_FF_StoneCobble"]
    mat_stone = mats["M_FF_DressedStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    # 1. Append baked 16k Direct3D-V3 lamp post
    with bpy.data.libraries.load(str(BAKED_BLEND), link=False) as (df, dt):
        dt.objects = ["LowMesh"]
    lo = dt.objects[0]
    lo.name = "HubLantern_IronBody"
    lo.data.name = "HubLantern_IronBody_Mesh"
    toolkit._link_exclusively(lo, export_col)
    lo.data.materials.clear()
    lo.data.materials.append(mat_lantern)
    while len(lo.data.uv_layers) < 2:
        lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers[0].name = "UVMap"
    lo.data.uv_layers[1].name = "Lightmap"
    lo.data.uv_layers.active_index = 0

    # Measure raw pole center, height, and lantern center BEFORE slicing
    vs = [v.co for v in lo.data.vertices]
    zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
    raw_h = zmax - zmin
    mid = [v for v in vs if -0.10 < v.z < 0.05]
    pole_x = sum(v.x for v in mid) / len(mid)
    pole_y = sum(v.y for v in mid) / len(mid)
    lan_vs = [v for v in vs if 0.12 < v.z < 0.26 and ((v.x - pole_x) ** 2 + (v.y - pole_y) ** 2) ** 0.5 > 0.09]
    lan_x_raw = sum(v.x for v in lan_vs) / len(lan_vs)
    lan_y_raw = sum(v.y for v in lan_vs) / len(lan_vs)

    # 2. Slice off broken bottom stone pedestal (raw Z < -0.268) AND open the opaque lantern glass
    #    chamber (raw X > 0.02 and 0.132 < raw Z < 0.218) so the hammered copper dome & lower cup remain!
    bm = bmesh.new()
    bm.from_mesh(lo.data)

    # Clean planar cut just beneath iron base flange
    geom_all = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom_all, plane_co=(0.0, 0.0, -0.266), plane_no=(0.0, 0.0, 1.0), clear_inner=True)

    # Cut open the opaque mid-lantern window block while preserving copper cap (>=0.218) & copper cup (<=0.134)
    glass_verts = [v for v in bm.verts if v.co.x > 0.02 and 0.134 < v.co.z < 0.216]
    if glass_verts:
        bmesh.ops.delete(bm, geom=glass_verts, context="VERTS")

    _seal_bmesh_watertight(bm)
    be_after = sum(1 for e in bm.edges if e.is_boundary)
    print(f"[IRON_BODY] tris={len(bm.faces)}, boundary_edges={be_after}")
    bm.to_mesh(lo.data)
    bm.free()
    lo.data.update()

    # Transform to exact Keep courtyard scale: pole base centered at (0,0,0), total height = 3.550 m
    sc = TARGET_HEIGHT / max(raw_h, 1e-4)
    xform = Matrix.Diagonal((sc, sc, sc, 1.0)) @ Matrix.Translation((-pole_x, -pole_y, -zmin))
    lo.data.transform(xform)
    lo.matrix_world = Matrix.Identity(4)
    lo.data.update()

    # Compute exact scaled lantern center coordinates for mullions, clear glass, brass wick cup, & C++ flame anchor!
    lan_cx = (lan_x_raw - pole_x) * sc
    lan_cy = (lan_y_raw - pole_y) * sc
    lan_z_bot = (0.134 - zmin) * sc
    lan_z_top = (0.216 - zmin) * sc
    lan_z_mid = 0.5 * (lan_z_bot + lan_z_top)
    lan_h = lan_z_top - lan_z_bot
    base_top_z = (-0.266 - zmin) * sc
    print(
        f"[ANCHORS] Scaled lantern center=({lan_cx:+.4f}, {lan_cy:+.4f}), "
        f"glass Z=[{lan_z_bot:.4f}, {lan_z_top:.4f}] (mid={lan_z_mid:.4f}, H={lan_h:.4f}), base_top_z={base_top_z:.4f}"
    )

    # 3. Build crisp procedural masonry plinth + open wrought-iron lantern mullions + brass burner cup
    proc_parts: list[bpy.types.Object] = []

    # 2-tier beveled octagonal stone plinth matching The Keep courtyard masonry (Z = 0.00..base_top_z + 0.02)
    proc_parts.append(
        mp.create_part(
            "Lamp_StoneBase_T1",
            mp.bm_cylinder((0.0, 0.0, 0.095), 0.365, 0.190, 8, "Z", radius2=0.345),
            mat_cobble,
            export_col,
            bevel_width=0.018,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "Lamp_StoneBase_T2",
            mp.bm_cylinder((0.0, 0.0, 0.18 + 0.5 * (base_top_z - 0.16)), 0.275, base_top_z - 0.15, 8, "Z", radius2=0.255),
            mat_stone,
            export_col,
            bevel_width=0.022,
            bevel_segments=1,
        )
    )
    proc_parts.append(
        mp.create_part(
            "Lamp_StoneCapRing",
            mp.bm_cylinder((0.0, 0.0, base_top_z + 0.012), 0.175, 0.036, 12, "Z", radius2=0.145),
            mat_iron,
            export_col,
            bevel_width=0.006,
            bevel_segments=1,
        )
    )

    # 6 slender wrought-iron hexagonal corner mullions bridging sculpted lower copper cup -> upper copper dome
    r_bot = 0.156
    r_top = 0.194
    for k in range(6):
        ang = math.radians(k * 60.0 + 30.0)
        p0 = (lan_cx + r_bot * math.cos(ang), lan_cy + r_bot * math.sin(ang), lan_z_bot - 0.020)
        p1 = (lan_cx + r_top * math.cos(ang), lan_cy + r_top * math.sin(ang), lan_z_top + 0.024)
        proc_parts.append(mp.create_part(f"Lamp_Mullion_{k}", mp.bm_beam(p0, p1, 0.018, 0.018), mat_iron, export_col, 0.0))

    # Crisp wrought-iron top & bottom hexagonal frame rings seating neatly against the sculpted copper dome & cup
    proc_parts.append(
        mp.create_part(
            "Lamp_TopFrameRing",
            mp.bm_tube_ring((lan_cx, lan_cy, lan_z_top + 0.014), r_top + 0.016, r_top - 0.016, 0.028, 6, "Z"),
            mat_iron,
            export_col,
            0.0,
        )
    )
    proc_parts.append(
        mp.create_part(
            "Lamp_BotFrameRing",
            mp.bm_tube_ring((lan_cx, lan_cy, lan_z_bot - 0.010), r_bot + 0.016, r_bot - 0.016, 0.024, 6, "Z"),
            mat_iron,
            export_col,
            0.0,
        )
    )

    # Brass oil-lamp wick holder cup inside the lantern floor (live flame sits cleanly right on top!)
    proc_parts.append(
        mp.create_part(
            "Lamp_WickCup",
            mp.bm_cylinder((lan_cx, lan_cy, lan_z_bot + 0.018), 0.048, 0.042, 12, "Z", radius2=0.056),
            mat_brass,
            export_col,
            0.0,
        )
    )

    for p in proc_parts:
        _prep_proc_part(p, tpm=1.4, smooth_wn=True)

    # 4. Single-walled crystal-clear tapered hexagonal glass sleeve (M_FF_ClearCisternGlass, outward normals!)
    glass_bm = bmesh.new()
    bmesh.ops.create_cone(
        glass_bm,
        cap_ends=False,
        cap_tris=False,
        segments=6,
        radius1=r_bot - 0.010,
        radius2=r_top - 0.010,
        depth=lan_h + 0.012,
        matrix=Matrix.Translation((lan_cx, lan_cy, lan_z_mid)) @ Matrix.Rotation(math.radians(30.0), 4, "Z"),
    )
    glass_obj = mp.create_part("Lamp_ClearGlass", glass_bm, mat_glass, export_col, bevel_width=0.0, smooth=False)
    _prep_proc_part(glass_obj, tpm=1.0, smooth_wn=False)

    # 5. Join baked iron body + procedural stone/mullions + clear glass sleeve (preserving UV0!)
    all_parts = [lo] + proc_parts + [glass_obj]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in all_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = "SM_FF_HubLanternPost"
    hero.data.name = "SM_FF_HubLanternPost"
    _ensure_white_col(hero.data)

    # Pack UV1 Lightmap ONLY (never overwrite UV0!)
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    # Simple watertight UCX column collision
    ucx = mp.create_part("UCX_SM_FF_HubLanternPost_01", mp.bm_box((0.0, 0.0, 1.75), (0.68, 0.68, 3.50)), mat_iron, export_col, bevel_width=0.0, smooth=False)
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    # Setup studio lighting & camera
    cam_loc = Vector((2.6, -2.9, 2.35))
    target = Vector((0.20, 0.0, 1.80))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 45.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((3.5, -3.5, 4.5)), 420.0, 2.5),
        ("Studio_Fill_Light", Vector((-3.5, -2.5, 3.0)), 180.0, 3.0),
        ("Studio_Rim_Light", Vector((-2.0, 3.5, 4.0)), 240.0, 2.5),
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
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    mat_names = [m.name for m in hero.data.materials]
    print(
        f"[OK] Built SM_FF_HubLanternPost: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris:,}, mats={mat_names}"
    )
    if tris > 25000:
        raise RuntimeError(f"Lamp post tri budget exceeded: {tris} > 25000")

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    rc = toolkit.cmd_validate_export(BLEND_OUT, FBX_OUT)
    if rc != 0:
        return rc

    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=45.0, samples=32)
    return 0


if __name__ == "__main__":
    raise SystemExit(build_hub_lantern_post())
