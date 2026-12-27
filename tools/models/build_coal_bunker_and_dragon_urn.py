#!/usr/bin/env python3
"""
Crisp AAA procedural-sculpt Blender builder for SM_FF_Prop_CoalBunker and
SM_FF_Prop_DragonClawUrn using FantisFactory's shared CC0 PBR material library
(0 new ShaderMapHashes, 0 extra texture MB, razor-sharp bevelled silhouettes).
"""

from __future__ import annotations

import math
import random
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
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = EXPORT_DIR / "qa"


def _finalize_and_export(mesh_name: str, asset_suffix: str, parts: list[bpy.types.Object], export_col: bpy.types.Collection) -> int:
    for p in parts:
        mp.apply_weighted_normals(p)

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = mesh_name
    obj.data.name = f"{mesh_name}_Mesh"
    toolkit._link_exclusively(obj, export_col)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ground min_z = 0.0 and center XY
    verts_co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z, max_z = min(v.z for v in verts_co), max(v.z for v in verts_co)
    obj.location += Vector((-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ensure UVMap + Lightmap
    if "UVMap" not in obj.data.uv_layers:
        if len(obj.data.uv_layers) > 0:
            obj.data.uv_layers[0].name = "UVMap"
        else:
            obj.data.uv_layers.new(name="UVMap")
    if "Lightmap" in obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers["Lightmap"])
    uv1 = obj.data.uv_layers.new(name="Lightmap")
    obj.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
    obj.data.uv_layers["UVMap"].active_render = True

    # White BYTE_COLOR Col
    attr = obj.data.color_attributes.get("Col")
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            obj.data.color_attributes.remove(attr)
        attr = obj.data.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    if len(obj.data.loops) > 0:
        attr.data.foreach_set("color", [1.0] * (len(obj.data.loops) * 4))

    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    ctr = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)

    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_Body",
        mp.bm_box(tuple(ctr), (sz[0], sz[1], sz[2])),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    diag = math.sqrt(sz[0] ** 2 + sz[1] ** 2 + sz[2] ** 2)
    dist = max(diag * 1.48, 2.2)
    target = Vector(ctr)
    cam_loc = target + Vector((0.72, -0.68, 0.42)).normalized() * dist
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)

    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    fbx_out = EXPORT_DIR / f"{mesh_name}.fbx"
    icon512 = ICON_DIR / f"T_Icon_{asset_suffix}_512.png"
    icon256 = ICON_DIR / f"T_Icon_{asset_suffix}_256.png"
    qa_out = QA_DIR / f"QA_{mesh_name}.png"

    print(f"[OK-AAA] {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, tris={tris:,}", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        return rc
    rc = toolkit.cmd_render_icon(blend_out, icon256, icon512)
    if rc != 0:
        return rc
    mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=48.0, samples=24)
    return 0


def build_coal_bunker() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_dark = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brass = mats["M_FF_Brass"]
    mat_coal = mats["M_FF_PortVoid"]

    parts: list[bpy.types.Object] = []

    # Heavy stone foundation skids
    for sx in (-0.82, 0.82):
        parts.append(mp.create_part("Skid", mp.bm_box((sx, 0.0, 0.07), (0.22, 1.38, 0.14)), mat_stone, export_col, bevel_width=0.018))

    # Oak floor deck planks
    for i in range(6):
        py = -0.55 + i * 0.22
        parts.append(mp.create_part(f"Floor_{i}", mp.bm_box((0.0, py, 0.175), (1.92, 0.20, 0.07)), mat_dark, export_col, bevel_width=0.008))

    # 4 heavy corner posts (higher back wall, stepped lower front scoop lip)
    post_specs = [
        (-0.88, -0.60, 0.92), (0.88, -0.60, 0.92),
        (-0.88, 0.60, 1.32), (0.88, 0.60, 1.32),
        (0.0, 0.60, 1.32),
    ]
    for idx, (px, py, ph) in enumerate(post_specs):
        parts.append(mp.create_part(f"Post_{idx}", mp.bm_box((px, py, 0.18 + ph * 0.5), (0.13, 0.13, ph)), mat_dark, export_col, bevel_width=0.012))

    # Horizontal oak wall planks (back: 5 high, sides: 4 high + sloped top plank, front: 3 high scoop apron)
    for row in range(5):
        pz = 0.30 + row * 0.21
        parts.append(mp.create_part(f"BackPlank_{row}", mp.bm_box((0.0, 0.60, pz), (1.84, 0.07, 0.19)), mat_oak, export_col, bevel_width=0.009))
    for row in range(4):
        pz = 0.30 + row * 0.21
        for sx in (-0.88, 0.88):
            parts.append(mp.create_part(f"SidePlank_{sx}_{row}", mp.bm_box((sx, 0.0, pz), (0.07, 1.24, 0.19)), mat_oak, export_col, bevel_width=0.009))
    for row in range(3):
        pz = 0.30 + row * 0.20
        parts.append(mp.create_part(f"FrontPlank_{row}", mp.bm_box((0.0, -0.60, pz), (1.84, 0.07, 0.18)), mat_oak, export_col, bevel_width=0.009))

    # Sloped wooden rain-hood overhang along back top
    hood_bm = mp.bm_box((0.0, 0.34, 1.48), (2.06, 0.72, 0.07))
    bmesh.ops.rotate(hood_bm, verts=hood_bm.verts, cent=(0.0, 0.34, 1.48), matrix=Euler((math.radians(-14.0), 0.0, 0.0)).to_matrix())
    parts.append(mp.create_part("RainHood", hood_bm, mat_dark, export_col, bevel_width=0.012))

    # Forged iron corner straps & rivets
    for bz in (0.36, 0.76):
        parts.append(mp.create_part(f"StrapF_{bz}", mp.bm_box((0.0, -0.645, bz), (1.92, 0.025, 0.055)), mat_iron, export_col, bevel_width=0.005))
        parts.append(mp.create_part(f"StrapB_{bz}", mp.bm_box((0.0, 0.645, bz), (1.92, 0.025, 0.055)), mat_iron, export_col, bevel_width=0.005))
        for sx in (-0.925, 0.925):
            parts.append(mp.create_part(f"StrapS_{sx}_{bz}", mp.bm_box((sx, 0.0, bz), (0.025, 1.32, 0.055)), mat_iron, export_col, bevel_width=0.005))
        for rx in (-0.82, -0.42, 0.0, 0.42, 0.82):
            parts.append(mp.create_part(f"RivF_{bz}_{rx}", mp.bm_cylinder((rx, -0.662, bz), 0.016, 0.018, segments=8), mat_brass, export_col, bevel_width=0.003))

    # Rich mound of faceted coal chunks filling the bunker + overflowing slightly in front scoop
    rng = random.Random(42)
    base_bm = bmesh.new()
    bmesh.ops.create_icosphere(base_bm, subdivisions=3, radius=1.0)
    for v in base_bm.verts:
        v.co.x *= 0.84
        v.co.y *= 0.54
        v.co.z = max(0.0, v.co.z) * 0.66 + 0.56
        n = 0.06 * math.sin(v.co.x * 7.1 + v.co.y * 5.3) + 0.04 * math.cos(v.co.y * 9.7)
        v.co.z += n
    parts.append(mp.create_part("CoalMound", base_bm, mat_coal, export_col, bevel_width=0.0, smooth=False))

    for i in range(68):
        cx = rng.uniform(-0.74, 0.74)
        cy = rng.uniform(-0.46, 0.44)
        hill = 1.0 - (cx / 0.90) ** 2 * 0.55 - ((cy - 0.06) / 0.64) ** 2 * 0.55
        cz = 0.72 + max(0.0, hill) * 0.48 + rng.uniform(-0.04, 0.07)
        r = rng.uniform(0.075, 0.145)
        cbm = bmesh.new()
        bmesh.ops.create_icosphere(cbm, subdivisions=1, radius=r)
        for v in cbm.verts:
            v.co.x *= rng.uniform(0.8, 1.3)
            v.co.y *= rng.uniform(0.8, 1.25)
            v.co.z *= rng.uniform(0.65, 1.1)
        bmesh.ops.rotate(cbm, verts=cbm.verts, cent=(0, 0, 0), matrix=Euler((rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6))).to_matrix())
        bmesh.ops.translate(cbm, verts=cbm.verts, vec=(cx, cy, cz))
        parts.append(mp.create_part(f"CoalChunk_{i}", cbm, mat_coal, export_col, bevel_width=0.0, smooth=False))

    # Forged coal shovel leaning cleanly against the right (+X) side!
    shov_handle = mp.bm_cylinder((1.03, -0.18, 0.78), 0.024, 1.28, segments=12)
    bmesh.ops.rotate(shov_handle, verts=shov_handle.verts, cent=(1.03, -0.18, 0.78), matrix=Euler((0.0, math.radians(-14.0), 0.0)).to_matrix())
    parts.append(mp.create_part("ShovelHandle", shov_handle, mat_oak, export_col, bevel_width=0.004))

    shov_grip = mp.bm_box((0.88, -0.18, 1.40), (0.04, 0.16, 0.04))
    parts.append(mp.create_part("ShovelGrip", shov_grip, mat_iron, export_col, bevel_width=0.006))

    shov_blade = mp.bm_box((1.16, -0.18, 0.22), (0.03, 0.28, 0.34))
    bmesh.ops.rotate(shov_blade, verts=shov_blade.verts, cent=(1.16, -0.18, 0.22), matrix=Euler((0.0, math.radians(-14.0), 0.0)).to_matrix())
    parts.append(mp.create_part("ShovelBlade", shov_blade, mat_iron, export_col, bevel_width=0.006))

    return _finalize_and_export("SM_FF_Prop_CoalBunker", "Prop_CoalBunker", parts, export_col)


def build_dragon_claw_urn() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # Stepped octagonal carved masonry pedestal (0.0 -> 0.88 m)
    tiers = [
        (0.08, 0.56, 0.16, mat_stone),
        (0.22, 0.48, 0.14, mat_stone),
        (0.52, 0.37, 0.50, mat_stone),
        (0.82, 0.46, 0.12, mat_stone),
        (0.90, 0.40, 0.06, mat_brass),
    ]
    for idx, (cz, rad, h, mat) in enumerate(tiers):
        parts.append(mp.create_part(f"Pedestal_{idx}", mp.bm_cylinder((0.0, 0.0, cz), rad, h, segments=8), mat, export_col, bevel_width=0.014))

    # Decorative vertical brass corner flutes on the octagonal shaft
    for k in range(8):
        ang = k * (math.tau / 8.0) + math.pi / 8.0
        px = math.cos(ang) * 0.36
        py = math.sin(ang) * 0.36
        parts.append(mp.create_part(f"Flute_{k}", mp.bm_cylinder((px, py, 0.52), 0.028, 0.48, segments=8), mat_iron, export_col, bevel_width=0.005))

    # Ornate cast-iron ribbed fire bowl (0.94 -> 1.46 m)
    bowl_rings = [
        (0.96, 0.24, 0.08),
        (1.06, 0.34, 0.12),
        (1.18, 0.44, 0.14),
        (1.31, 0.51, 0.14),
        (1.41, 0.54, 0.08),
    ]
    for idx, (cz, rad, h) in enumerate(bowl_rings):
        parts.append(mp.create_part(f"Bowl_{idx}", mp.bm_cylinder((0.0, 0.0, cz), rad, h, segments=16), mat_iron, export_col, bevel_width=0.012))

    # Raised decorative brass rim lip & rivet studs
    rim_bm = mp.bm_open_cylinder((0.0, 0.0, 1.44), 0.55, 0.07, segments=16)
    parts.append(mp.create_part("BowlRim", rim_bm, mat_brass, export_col, bevel_width=0.008))
    for k in range(16):
        ang = k * (math.tau / 16.0)
        parts.append(mp.create_part(f"RimStud_{k}", mp.bm_cylinder((math.cos(ang) * 0.545, math.sin(ang) * 0.545, 1.43), 0.022, 0.03, segments=8), mat_brass, export_col, bevel_width=0.004))

    # 4 sculpted sweeping Dragon Talons gripping the brazier bowl!
    for k in range(4):
        ang = k * (math.tau / 4.0) + math.pi / 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        # Base knuckle seated on pedestal shoulder
        pts_claw = [
            (0.36, 0.90, 0.075),
            (0.50, 1.00, 0.068),
            (0.58, 1.18, 0.058),
            (0.59, 1.38, 0.048),
            (0.56, 1.56, 0.036),
            (0.49, 1.71, 0.020),
        ]
        for s_idx in range(len(pts_claw) - 1):
            r0, z0, th0 = pts_claw[s_idx]
            r1, z1, th1 = pts_claw[s_idx + 1]
            p0 = Vector((ca * r0, sa * r0, z0))
            p1 = Vector((ca * r1, sa * r1, z1))
            mid = (p0 + p1) * 0.5
            vec = p1 - p0
            seg_len = vec.length
            bm_seg = mp.bm_cylinder((0.0, 0.0, 0.0), (th0 + th1) * 0.5, seg_len * 1.12, segments=8)
            rot = vec.to_track_quat("Z", "Y").to_matrix()
            bmesh.ops.rotate(bm_seg, verts=bm_seg.verts, cent=(0, 0, 0), matrix=rot)
            bmesh.ops.translate(bm_seg, verts=bm_seg.verts, vec=mid)
            parts.append(mp.create_part(f"Claw_{k}_{s_idx}", bm_seg, mat_iron if s_idx < 4 else mat_brass, export_col, bevel_width=0.006))

        # Side twin spur talons gripping lower bowl
        for side in (-1, 1):
            sang = ang + side * 0.24
            sca, ssa = math.cos(sang), math.sin(sang)
            sp0 = Vector((ca * 0.44, sa * 0.44, 0.96))
            sp1 = Vector((sca * 0.54, ssa * 0.54, 1.24))
            smid = (sp0 + sp1) * 0.5
            svec = sp1 - sp0
            bm_spur = mp.bm_cylinder((0.0, 0.0, 0.0), 0.036, svec.length * 1.1, segments=8)
            bmesh.ops.rotate(bm_spur, verts=bm_spur.verts, cent=(0, 0, 0), matrix=svec.to_track_quat("Z", "Y").to_matrix())
            bmesh.ops.translate(bm_spur, verts=bm_spur.verts, vec=smid)
            parts.append(mp.create_part(f"Spur_{k}_{side}", bm_spur, mat_iron, export_col, bevel_width=0.005))

    # Glowing ember coal bed inside top of the urn (proud above bowl interior, matches mFlameOffsetCm Z=146cm!)
    ember_bm = bmesh.new()
    bmesh.ops.create_icosphere(ember_bm, subdivisions=2, radius=0.45)
    for v in ember_bm.verts:
        v.co.z = 1.41 + max(0.0, v.co.z) * 0.28 + 0.025 * math.sin(v.co.x * 11.0 + v.co.y * 9.0)
    parts.append(mp.create_part("EmberBed", ember_bm, mat_ember, export_col, bevel_width=0.0, smooth=False))

    return _finalize_and_export("SM_FF_Prop_DragonClawUrn", "Prop_DragonClawUrn", parts, export_col)


def main() -> int:
    rc1 = build_coal_bunker()
    if rc1 != 0:
        return rc1
    return build_dragon_claw_urn()


if __name__ == "__main__":
    raise SystemExit(main())
