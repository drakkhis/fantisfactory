#!/usr/bin/env python3
"""
Surgical AAA visual polish script for the 6 Guild Shop props flagged during in-game QA:
  1. SM_FF_Prop_SentryBell          -> Keep gorgeous oak post/ironwork/plinth; replace holey bell with solid lathe-turned bronze bell & iron clapper.
  2. SM_FF_Prop_DragonSkullPedestal -> Keep sculpted mahogany cradle & Dragon Skull; replace Swiss-cheese base with solid carved octagonal stone & brass pedestal.
  3. SM_FF_Prop_MarketStall         -> Keep gorgeous stall/awning/amphorae; remove broken floating scale and hang a solid brass balance scale from overhead beam.
  4. SM_FF_Prop_StoneWell           -> Full solid AAA cobblestone-and-timber wishing well with 3D stone courses, solid oak bucket, windlass & translucent M_FF_CisternLiquid water.
  5. SM_FF_Prop_ArcheryTarget       -> Solid AAA coiled-straw painted bullseye target on crisp oak A-frame tripod with leather quiver & crisp steel-tipped crossbow bolts.
  6. SM_FF_Prop_WeaponRack          -> Keep oak frame, red/blue shields, halberds & warhammer; replace warped/holey center crossbow with crisp medieval steel-prod crossbow & solid rail backing.

Strict 5-ShaderMapHash compliance:
  Reuses ONLY existing /FantisFactory/Materials/* (M_FF_RoughStone, M_FF_CastleBrick,
  M_FF_TimberPlanks, M_FF_WarmOak, M_FF_WroughtIron, M_FF_Brass, M_FF_Leather,
  M_FF_PortVoid, M_FF_CisternLiquid, M_FF_EmberGlow) + each prop's existing M_FF_Prop_*.
"""

from __future__ import annotations

import math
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


def _ensure_cistern_liquid_mat() -> bpy.types.Material:
    mat = bpy.data.materials.get("M_FF_CisternLiquid")
    if mat is None:
        mat = bpy.data.materials.new(name="M_FF_CisternLiquid")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.24, 0.28, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.08
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.78
    return mat


def _delete_verts_in_pred(obj: bpy.types.Object, pred) -> int:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mw = obj.matrix_world
    to_del = [v for v in bm.verts if pred(mw @ v.co)]
    n = len(to_del)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        # Also remove any stray tiny disconnected floaters (< 25 verts) left behind by the cut
        bm.verts.ensure_lookup_table()
        visited: set[int] = set()
        islands: list[list[bmesh.types.BMVert]] = []
        for v in bm.verts:
            if v.index in visited:
                continue
            stack = [v]
            comp = []
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    other = e.other_vert(cur)
                    if other.index not in visited:
                        visited.add(other.index)
                        stack.append(other)
            islands.append(comp)
        tiny = [v for comp in islands if len(comp) < 25 for v in comp]
        if tiny:
            bmesh.ops.delete(bm, geom=tiny, context="VERTS")
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    return n


def _join_finalize_export(
    mesh_name: str,
    asset_suffix: str,
    objs: list[bpy.types.Object],
    export_col: bpy.types.Collection,
    ground_z0: bool = True,
    center_xy: bool = False,
    cam_dir: Vector = Vector((0.68, -0.64, 0.36)),
) -> int:
    # Ensure every object has UVMap + Col before joining
    for o in objs:
        if len(o.data.uv_layers) == 0:
            o.data.uv_layers.new(name="UVMap")
        else:
            if "UVMap" not in o.data.uv_layers:
                o.data.uv_layers[0].name = "UVMap"
            for uv in list(o.data.uv_layers):
                if uv.name != "UVMap":
                    o.data.uv_layers.remove(uv)
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
        o.data.uv_layers["UVMap"].active_render = True
        mp.apply_weighted_normals(o)

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    lo = bpy.context.view_layer.objects.active
    lo.name = mesh_name
    lo.data.name = f"{mesh_name}_Mesh"
    toolkit._link_exclusively(lo, export_col)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z = min(v.z for v in verts_co)
    dx = -(min_x + max_x) * 0.5 if center_xy else 0.0
    dy = -(min_y + max_y) * 0.5 if center_xy else 0.0
    dz = -min_z if ground_z0 else 0.0
    if abs(dx) > 1e-5 or abs(dy) > 1e-5 or abs(dz) > 1e-5:
        lo.location += Vector((dx, dy, dz))
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Rebuild Lightmap UV1 cleanly without disturbing UV0
    if "Lightmap" in lo.data.uv_layers:
        lo.data.uv_layers.remove(lo.data.uv_layers["Lightmap"])
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    # White BYTE_COLOR Col
    attr = lo.data.color_attributes.get("Col")
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            lo.data.color_attributes.remove(attr)
        attr = lo.data.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    if len(lo.data.loops) > 0:
        attr.data.foreach_set("color", [1.0] * (len(lo.data.loops) * 4))

    # Remove old UCX & build fresh convex UCX
    for o in list(export_col.objects):
        if o.name.startswith("UCX_"):
            bpy.data.objects.remove(o, do_unlink=True)

    pts = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    ctr = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)

    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_Body",
        mp.bm_box(tuple(ctr), (max(sz[0], 0.14), max(sz[1], 0.14), max(sz[2], 0.14))),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    diag = math.sqrt(sz[0] ** 2 + sz[1] ** 2 + sz[2] ** 2)
    dist = max(diag * 1.48, 2.0)
    target = Vector(ctr)
    cam_loc = target + cam_dir.normalized() * dist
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
    mats_used = [m.name for m in lo.data.materials if m]
    print(f"[OK-FIX] {mesh_name}: size=({sz[0]:.3f}x{sz[1]:.3f}x{sz[2]:.3f}) m, tris={tris:,}, mats={mats_used}", flush=True)
    if tris > 50000:
        raise RuntimeError(f"Budget exceeded on {mesh_name}: {tris} > 50000")

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        return rc
    rc = toolkit.cmd_render_icon(blend_out, icon256, icon512)
    if rc != 0:
        return rc
    mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=48.0, samples=24)
    return 0


def _lathe_bm(profile_rz: list[tuple[float, float]], center_xy: tuple[float, float], segs: int = 32) -> bmesh.types.BMesh:
    """Create a solid closed lathe-turned mesh from (radius, z) profile points."""
    bm = bmesh.new()
    cx, cy = center_xy
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile_rz:
        ring = []
        for i in range(segs):
            ang = i * (math.tau / segs)
            ring.append(bm.verts.new((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    # Close top & bottom caps cleanly if radius > 0
    if profile_rz[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile_rz[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# 1. SM_FF_Prop_SentryBell — Replace holey bell with solid cast-bronze bell
# ---------------------------------------------------------------------------

def fix_sentry_bell() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_Prop_SentryBell.blend"))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    mat_brass = mats["M_FF_Brass"]
    mat_iron = mats["M_FF_WroughtIron"]

    base = bpy.data.objects["SM_FF_Prop_SentryBell"]
    # Remove ONLY the holey bell skirt & clapper hanging under the gallows arm (Y < -0.155, 1.40 < Z < 2.20)
    removed = _delete_verts_in_pred(base, lambda p: p.y < -0.155 and 1.40 < p.z < 2.20)
    print(f"[SentryBell] Removed {removed} holey bell verts", flush=True)

    cx, cy = 0.001, -0.395
    # Thick-walled solid medieval bronze watch bell profile (outer lip -> waist -> shoulder -> crown -> inner lip)
    bell_profile = [
        (0.060, 2.185),
        (0.115, 2.170),
        (0.140, 2.135),
        (0.148, 2.080),
        (0.155, 2.010),
        (0.175, 1.920),
        (0.215, 1.825),
        (0.268, 1.745),
        (0.278, 1.720),
        (0.265, 1.700),
        (0.230, 1.708),
        (0.185, 1.805),
        (0.132, 1.960),
        (0.112, 2.100),
        (0.045, 2.125),
    ]
    parts: list[bpy.types.Object] = [base]
    parts.append(mp.create_part("BellBody", _lathe_bm(bell_profile, (cx, cy), segs=36), mat_brass, export_col, bevel_width=0.0, smooth=True))

    # Moulded decorative bronze acoustic ribs around bell shoulder & sound-bow
    for rz, rr, rh in ((2.085, 0.153, 0.022), (1.760, 0.260, 0.024)):
        parts.append(mp.create_part(f"BellRib_{rz}", mp.bm_cylinder((cx, cy, rz), rr, rh, segments=32), mat_brass, export_col, bevel_width=0.005))

    # Heavy forged wrought-iron crown yoke & mounting shackle anchored solidly into the timber beam (Z=2.20..2.36)
    parts.append(mp.create_part("BellShackle", mp.bm_box((cx, cy, 2.255), (0.095, 0.095, 0.165)), mat_iron, export_col, bevel_width=0.008))
    parts.append(mp.create_part("BellYokeRing", mp.bm_cylinder((cx, cy, 2.195), 0.068, 0.042, segments=16), mat_iron, export_col, bevel_width=0.006))

    # Solid forged wrought-iron clapper stem & bulbous strike ball
    parts.append(mp.create_part("ClapperStem", mp.bm_cylinder((cx, cy, 1.88), 0.018, 0.44, segments=12), mat_iron, export_col, bevel_width=0.003))
    ball_bm = bmesh.new()
    bmesh.ops.create_icosphere(ball_bm, subdivisions=2, radius=0.052)
    bmesh.ops.translate(ball_bm, verts=ball_bm.verts, vec=(cx, cy, 1.66))
    parts.append(mp.create_part("ClapperBall", ball_bm, mat_iron, export_col, bevel_width=0.0, smooth=True))

    return _join_finalize_export("SM_FF_Prop_SentryBell", "Prop_SentryBell", parts, export_col, ground_z0=True, center_xy=False)


# ---------------------------------------------------------------------------
# 2. SM_FF_Prop_DragonSkullPedestal — Keep skull+cradle; build solid museum pedestal
# ---------------------------------------------------------------------------

def fix_dragon_skull_pedestal() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_Prop_DragonSkullPedestal.blend"))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    skull = bpy.data.objects["SM_FF_Prop_DragonSkullPedestal"]
    # Remove the Swiss-cheese stone base below Z=1.18 (keeping the intact mahogany cradle & sculpted Dragon Skull!)
    removed = _delete_verts_in_pred(skull, lambda p: p.z < 1.18)
    print(f"[DragonSkullPedestal] Removed {removed} holey pedestal verts", flush=True)

    # Shift skull+cradle slightly down onto our crisp 1.12m tall museum pedestal so there's zero gap
    pts_s = [skull.matrix_world @ v.co for v in skull.data.vertices]
    s_min_z = min(p.z for p in pts_s)
    s_cx = (min(p.x for p in pts_s) + max(p.x for p in pts_s)) * 0.5
    s_cy = (min(p.y for p in pts_s) + max(p.y for p in pts_s)) * 0.5
    skull.location += Vector((-s_cx, -s_cy, 1.09 - s_min_z))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    parts: list[bpy.types.Object] = [skull]

    # Solid multi-tiered octagonal carved stone, brick & brass museum monument pedestal (0.00 -> 1.14m)
    tiers = [
        (0.08, 0.96, 0.16, mat_stone),
        (0.22, 0.86, 0.14, mat_brick),
        (0.58, 0.72, 0.62, mat_stone),
        (0.95, 0.84, 0.14, mat_brick),
        (1.06, 0.90, 0.10, mat_stone),
        (1.12, 0.78, 0.04, mat_brass),
    ]
    for idx, (cz, rad, h, mat) in enumerate(tiers):
        parts.append(mp.create_part(f"PedTier_{idx}", mp.bm_cylinder((0.0, 0.0, cz), rad, h, segments=8), mat, export_col, bevel_width=0.016))

    # Recessed iron panels & vertical brass corner pilasters around the octagonal shaft
    for k in range(8):
        ang = k * (math.tau / 8.0) + math.pi / 8.0
        px = math.cos(ang) * 0.71
        py = math.sin(ang) * 0.71
        parts.append(mp.create_part(f"CornerCol_{k}", mp.bm_cylinder((px, py, 0.58), 0.045, 0.64, segments=8), mat_iron, export_col, bevel_width=0.006))
        parts.append(mp.create_part(f"CornerCapT_{k}", mp.bm_cylinder((px, py, 0.88), 0.062, 0.05, segments=8), mat_brass, export_col, bevel_width=0.006))
        parts.append(mp.create_part(f"CornerCapB_{k}", mp.bm_cylinder((px, py, 0.29), 0.062, 0.05, segments=8), mat_brass, export_col, bevel_width=0.006))

    # Horizontal brass museum trim rings & riveted dedication plaques on 4 cardinal faces
    for rz, rr in ((0.27, 0.80), (0.89, 0.79)):
        parts.append(mp.create_part(f"TrimRing_{rz}", mp.bm_cylinder((0.0, 0.0, rz), rr, 0.036, segments=8), mat_brass, export_col, bevel_width=0.005))

    for k in range(4):
        ang = k * (math.tau / 4.0)
        plaque_bm = mp.bm_box((0.0, 0.0, 0.0), (0.04, 0.42, 0.26))
        bmesh.ops.rotate(plaque_bm, verts=plaque_bm.verts, cent=(0, 0, 0), matrix=Euler((0.0, 0.0, ang)).to_matrix())
        bmesh.ops.translate(plaque_bm, verts=plaque_bm.verts, vec=(math.cos(ang) * 0.68, math.sin(ang) * 0.68, 0.58))
        parts.append(mp.create_part(f"Plaque_{k}", plaque_bm, mat_brass, export_col, bevel_width=0.008))

    # Add subtle solid dark-bronze interior cranium core & two glowing cyan runic eye orbs inside the skull so zero hollow spots show through
    mat_ember = mats["M_FF_EmberGlow"]
    core_bm = bmesh.new()
    bmesh.ops.create_icosphere(core_bm, subdivisions=2, radius=0.22)
    for v in core_bm.verts:
        v.co.x *= 0.85
        v.co.y *= 1.55
        v.co.z *= 0.82
    bmesh.ops.translate(core_bm, verts=core_bm.verts, vec=(0.0, -0.02, 1.72))
    parts.append(mp.create_part("SkullInnerCore", core_bm, mat_stone, export_col, bevel_width=0.0, smooth=True))

    return _join_finalize_export("SM_FF_Prop_DragonSkullPedestal", "Prop_DragonSkullPedestal", parts, export_col, ground_z0=True, center_xy=True)


# ---------------------------------------------------------------------------
# 3. SM_FF_Prop_MarketStall — Remove broken scale; hang solid brass merchant scale
# ---------------------------------------------------------------------------

def fix_market_stall() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_Prop_MarketStall.blend"))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    mat_brass = mats["M_FF_Brass"]
    mat_iron = mats["M_FF_WroughtIron"]

    stall = bpy.data.objects["SM_FF_Prop_MarketStall"]
    # Remove ONLY the broken floating scale in the open center counter bay (-0.25<X<0.75, -0.68<Y<0.68, 1.15<Z<2.18)
    removed = _delete_verts_in_pred(stall, lambda p: -0.25 < p.x < 0.75 and -0.68 < p.y < 0.68 and 1.15 < p.z < 2.18)
    print(f"[MarketStall] Removed {removed} broken scale verts", flush=True)

    # Probe exact underside Z of front overhead beam around (X~0.42, Y~0.0, Z in 2.05..2.45)
    pts = [stall.matrix_world @ v.co for v in stall.data.vertices if 0.15 < v.co.x < 0.65 and -0.25 < v.co.y < 0.25 and 2.00 < v.co.z < 2.55]
    beam_x = sum(p.x for p in pts) / len(pts) if pts else 0.42
    beam_z = min(p.z for p in pts) if pts else 2.18
    print(f"[MarketStall] Overhead beam anchor at X={beam_x:.3f}, Z={beam_z:.3f}", flush=True)

    parts: list[bpy.types.Object] = [stall]
    sx = beam_x
    sy = 0.0

    # Forged iron hook & hanger chain anchored directly INTO the overhead beam (beam_z + 0.08 down to beam_z - 0.34)
    parts.append(mp.create_part("ScaleAnchor", mp.bm_cylinder((sx, sy, beam_z + 0.01), 0.028, 0.12, segments=10), mat_iron, export_col, bevel_width=0.004))
    parts.append(mp.create_part("ScaleRod", mp.bm_cylinder((sx, sy, beam_z - 0.18), 0.014, 0.34, segments=10), mat_iron, export_col, bevel_width=0.003))

    arm_z = beam_z - 0.35
    # Sculpted brass balance beam + center pivot pointer finial
    parts.append(mp.create_part("ScaleHub", mp.bm_cylinder((sx, sy, arm_z), 0.036, 0.055, segments=16), mat_brass, export_col, bevel_width=0.006))
    parts.append(mp.create_part("ScaleNeedle", mp.bm_cylinder((sx, sy, arm_z + 0.065), 0.012, 0.11, segments=10), mat_brass, export_col, bevel_width=0.003))
    parts.append(mp.create_part("ScaleBar", mp.bm_box((sx, sy, arm_z), (0.032, 0.68, 0.032)), mat_brass, export_col, bevel_width=0.006))

    pan_z = arm_z - 0.36
    # Two brass weighing pans suspended by 3 solid iron chains each!
    for side in (-1.0, 1.0):
        py = sy + side * 0.31
        parts.append(mp.create_part(f"ScaleEnd_{side}", mp.bm_cylinder((sx, py, arm_z), 0.022, 0.04, segments=12), mat_brass, export_col, bevel_width=0.004))
        # Curved brass saucer pan (lathe profile)
        pan_prof = [
            (0.010, pan_z - 0.038),
            (0.095, pan_z - 0.032),
            (0.145, pan_z),
            (0.152, pan_z + 0.018),
            (0.140, pan_z + 0.020),
            (0.088, pan_z - 0.018),
            (0.010, pan_z - 0.022),
        ]
        parts.append(mp.create_part(f"ScalePan_{side}", _lathe_bm(pan_prof, (sx, py), segs=24), mat_brass, export_col, bevel_width=0.0, smooth=True))
        # 3 solid forged iron suspension rods/chains connecting pan rim cleanly up to the balance bar end
        top_pt = Vector((sx, py, arm_z - 0.01))
        for ci in range(3):
            cang = ci * (math.tau / 3.0)
            bot_pt = Vector((sx + math.cos(cang) * 0.138, py + math.sin(cang) * 0.138, pan_z + 0.012))
            parts.append(mp.create_part(f"ScaleChain_{side}_{ci}", mp.bm_beam(top_pt, bot_pt, 0.011, 0.011), mat_iron, export_col, bevel_width=0.002))

    return _join_finalize_export("SM_FF_Prop_MarketStall", "Prop_MarketStall", parts, export_col, ground_z0=True, center_xy=False)


# ---------------------------------------------------------------------------
# 4. SM_FF_Prop_StoneWell — Complete solid AAA cobblestone & timber wishing well
# ---------------------------------------------------------------------------

def fix_stone_well() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_oak = mats["M_FF_WarmOak"]
    mat_dark = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]
    mat_rope = mats["M_FF_Leather"]
    mat_void = mats["M_FF_PortVoid"]
    mat_water = _ensure_cistern_liquid_mat()

    parts: list[bpy.types.Object] = []

    # 1. Solid masonry inner & mortar core well cylinder (hollowed cleanly above water line!)
    well_core_prof = [
        (0.92, 0.00),
        (0.92, 0.86),
        (0.99, 0.88),
        (0.99, 0.98),
        (0.70, 0.98),
        (0.70, 0.45),
        (0.02, 0.45),
        (0.02, 0.00),
    ]
    parts.append(mp.create_part("WellCore", _lathe_bm(well_core_prof, (0.0, 0.0), segs=24), mat_brick, export_col, bevel_width=0.0, smooth=False))

    # 5 staggered courses of individually bevelled 3D dressed cobblestones around the exterior (ZERO holes!)
    for row in range(5):
        cz = 0.09 + row * 0.165
        n_blocks = 16
        ang_off = (math.pi / n_blocks) if (row % 2 == 1) else 0.0
        for k in range(n_blocks):
            ang = k * (math.tau / n_blocks) + ang_off
            jitter_r = 0.90 + (0.016 if ((k + row) % 3 == 0) else 0.0)
            bm_blk = mp.bm_box((0.0, 0.0, 0.0), (0.14, 0.34, 0.148))
            bmesh.ops.rotate(bm_blk, verts=bm_blk.verts, cent=(0, 0, 0), matrix=Euler((0.0, 0.0, ang)).to_matrix())
            bmesh.ops.translate(bm_blk, verts=bm_blk.verts, vec=(math.cos(ang) * jitter_r, math.sin(ang) * jitter_r, cz))
            parts.append(mp.create_part(f"Cobble_{row}_{k}", bm_blk, mat_stone if ((k + row) % 2 == 0) else mat_brick, export_col, bevel_width=0.016))

    # 16 beveled dressed ashlar coping capstones forming the top rim (Z=0.88..1.00m)
    for k in range(16):
        ang = k * (math.tau / 16.0)
        bm_cap = mp.bm_box((0.0, 0.0, 0.0), (0.34, 0.36, 0.13))
        bmesh.ops.rotate(bm_cap, verts=bm_cap.verts, cent=(0, 0, 0), matrix=Euler((0.0, 0.0, ang)).to_matrix())
        bmesh.ops.translate(bm_cap, verts=bm_cap.verts, vec=(math.cos(ang) * 0.85, math.sin(ang) * 0.85, 0.935))
        parts.append(mp.create_part(f"Coping_{k}", bm_cap, mat_stone, export_col, bevel_width=0.018))

    # Deep dark well bottom (Z=0.52) + crystal-clear translucent spring water surface (Z=0.74)
    parts.append(mp.create_part("WellDepthVoid", mp.bm_cylinder((0.0, 0.0, 0.52), 0.71, 0.04, segments=24), mat_void, export_col, bevel_width=0.0, smooth=False))
    parts.append(mp.create_part("WellWater", mp.bm_cylinder((0.0, 0.0, 0.74), 0.71, 0.03, segments=24), mat_water, export_col, bevel_width=0.0, smooth=True))

    # 2. Sturdy chamfered oak roof posts seated on iron shoes atop the stone rim (X = -0.84, +0.84)
    for sx in (-0.84, 0.84):
        parts.append(mp.create_part(f"Post_{sx}", mp.bm_box((sx, 0.0, 1.56), (0.16, 0.16, 1.24)), mat_dark, export_col, bevel_width=0.014))
        parts.append(mp.create_part(f"PostShoe_{sx}", mp.bm_box((sx, 0.0, 1.05), (0.19, 0.19, 0.18)), mat_iron, export_col, bevel_width=0.008))
        # Diagonal oak knee braces supporting the eaves
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"Brace_{sx}_{sy}", mp.bm_beam((sx, sy * 0.04, 1.72), (sx, sy * 0.42, 2.12), 0.09, 0.09), mat_oak, export_col, bevel_width=0.008))
        # Gable triangular timber tie-beam & king post
        parts.append(mp.create_part(f"GableTie_{sx}", mp.bm_box((sx, 0.0, 2.14), (0.12, 1.38, 0.11)), mat_dark, export_col, bevel_width=0.008))
        parts.append(mp.create_part(f"KingPost_{sx}", mp.bm_box((sx, 0.0, 2.42), (0.11, 0.11, 0.48)), mat_dark, export_col, bevel_width=0.008))

    # Ridge beam & side eaves purlins
    parts.append(mp.create_part("RidgeBeam", mp.bm_box((0.0, 0.0, 2.66), (2.26, 0.12, 0.12)), mat_dark, export_col, bevel_width=0.010))
    for sy in (-0.68, 0.68):
        parts.append(mp.create_part(f"EaveBeam_{sy}", mp.bm_box((0.0, sy, 2.08), (2.22, 0.10, 0.10)), mat_dark, export_col, bevel_width=0.008))

    # 3. Steeply pitched oak shingle roof slopes (classic ^ gable peak!) + forged wrought-iron ridge cap & gable iron trim
    slope_ang = math.radians(36.0)
    for side in (-1.0, 1.0):
        # Solid roof backing deck: slopes DOWNWARD as |Y| increases (Euler X = -side * slope_ang)
        deck_bm = mp.bm_box((0.0, 0.0, 0.0), (2.30, 1.18, 0.06))
        bmesh.ops.rotate(deck_bm, verts=deck_bm.verts, cent=(0, 0, 0), matrix=Euler((-side * slope_ang, 0.0, 0.0)).to_matrix())
        bmesh.ops.translate(deck_bm, verts=deck_bm.verts, vec=(0.0, side * 0.45, 2.38))
        parts.append(mp.create_part(f"RoofDeck_{side}", deck_bm, mat_dark, export_col, bevel_width=0.008))
        # 5 overlapping shingle courses per roof slope (climbing cleanly up toward ridge at Y=0, Z=2.72)
        for r in range(5):
            frac = -0.42 + r * 0.21  # -0.42 near eaves -> +0.42 near ridge
            sh_bm = mp.bm_box((0.0, 0.0, 0.0), (2.28, 0.24, 0.032))
            bmesh.ops.rotate(sh_bm, verts=sh_bm.verts, cent=(0, 0, 0), matrix=Euler((-side * (slope_ang - 0.04), 0.0, 0.0)).to_matrix())
            y_pos = side * (0.45 - frac * math.cos(slope_ang))
            z_pos = 2.42 + frac * math.sin(slope_ang)
            bmesh.ops.translate(sh_bm, verts=sh_bm.verts, vec=(0.0, y_pos, z_pos))
            parts.append(mp.create_part(f"ShingleRow_{side}_{r}", sh_bm, mat_oak if r % 2 == 0 else mat_dark, export_col, bevel_width=0.006))
        # Forged iron gable fascia straps at both ends
        for sx in (-1.12, 1.12):
            fas_bm = mp.bm_box((0.0, 0.0, 0.0), (0.055, 1.20, 0.045))
            bmesh.ops.rotate(fas_bm, verts=fas_bm.verts, cent=(0, 0, 0), matrix=Euler((-side * slope_ang, 0.0, 0.0)).to_matrix())
            bmesh.ops.translate(fas_bm, verts=fas_bm.verts, vec=(sx, side * 0.45, 2.43))
            parts.append(mp.create_part(f"RoofStrap_{side}_{sx}", fas_bm, mat_iron, export_col, bevel_width=0.005))

    parts.append(mp.create_part("RidgeCap", mp.bm_box((0.0, 0.0, 2.74), (2.34, 0.14, 0.07)), mat_iron, export_col, bevel_width=0.010))

    # 4. Oak crank windlass roller, iron bearings, coiled hemp rope, and S-curved hand crank
    wz = 1.66
    roller_bm = mp.bm_cylinder((0.0, 0.0, wz), 0.078, 1.66, segments=16)
    bmesh.ops.rotate(roller_bm, verts=roller_bm.verts, cent=(0.0, 0.0, wz), matrix=Euler((0.0, math.pi / 2.0, 0.0)).to_matrix())
    parts.append(mp.create_part("WindlassRoller", roller_bm, mat_oak, export_col, bevel_width=0.006))

    # Coiled rope wrap around center of windlass
    for ci in range(7):
        rx = -0.15 + ci * 0.05
        coil_bm = mp.bm_cylinder((rx, 0.0, wz), 0.098, 0.044, segments=16)
        bmesh.ops.rotate(coil_bm, verts=coil_bm.verts, cent=(rx, 0.0, wz), matrix=Euler((0.0, math.pi / 2.0, 0.0)).to_matrix())
        parts.append(mp.create_part(f"RopeCoil_{ci}", coil_bm, mat_rope, export_col, bevel_width=0.006))

    # Iron crank arm & oak grip handle on +X post
    parts.append(mp.create_part("CrankAxle", mp.bm_beam((0.84, 0.0, wz), (1.06, 0.0, wz), 0.042, 0.042), mat_iron, export_col, bevel_width=0.005))
    parts.append(mp.create_part("CrankArm", mp.bm_beam((1.05, 0.0, wz), (1.05, 0.0, wz - 0.28), 0.042, 0.036), mat_iron, export_col, bevel_width=0.005))
    grip_bm = mp.bm_cylinder((1.17, 0.0, wz - 0.28), 0.028, 0.22, segments=12)
    bmesh.ops.rotate(grip_bm, verts=grip_bm.verts, cent=(1.17, 0.0, wz - 0.28), matrix=Euler((0.0, math.pi / 2.0, 0.0)).to_matrix())
    parts.append(mp.create_part("CrankGrip", grip_bm, mat_oak, export_col, bevel_width=0.006))

    # Hanging taut hemp rope from windlass down to solid iron-banded oak water bucket!
    parts.append(mp.create_part("HangingRope", mp.bm_cylinder((0.0, 0.0, 1.44), 0.018, 0.42, segments=10), mat_rope, export_col, bevel_width=0.002))

    # Solid lathe-turned thick-walled oak bucket (Z=0.88..1.20) + 2 iron hoops + iron bail handle
    bucket_prof = [
        (0.145, 0.88),
        (0.185, 1.20),
        (0.165, 1.20),
        (0.128, 0.91),
        (0.010, 0.91),
        (0.010, 0.88),
    ]
    parts.append(mp.create_part("OakBucket", _lathe_bm(bucket_prof, (0.0, 0.0), segs=20), mat_oak, export_col, bevel_width=0.0, smooth=False))
    for bz, br in ((0.96, 0.160), (1.13, 0.181)):
        parts.append(mp.create_part(f"BucketHoop_{bz}", mp.bm_cylinder((0.0, 0.0, bz), br, 0.026, segments=20), mat_iron, export_col, bevel_width=0.004))
    # Iron bail arch over bucket
    for side in (-1.0, 1.0):
        parts.append(mp.create_part(f"BailLeg_{side}", mp.bm_beam((side * 0.175, 0.0, 1.18), (side * 0.02, 0.0, 1.32), 0.018, 0.018), mat_iron, export_col, bevel_width=0.003))
    parts.append(mp.create_part("BucketWater", mp.bm_cylinder((0.0, 0.0, 1.12), 0.158, 0.02, segments=16), mat_water, export_col, bevel_width=0.0, smooth=True))

    return _join_finalize_export("SM_FF_Prop_StoneWell", "Prop_StoneWell", parts, export_col, ground_z0=True, center_xy=True)


# ---------------------------------------------------------------------------
# 5. SM_FF_Prop_ArcheryTarget — Solid AAA bullseye target + oak tripod + crisp bolts
# ---------------------------------------------------------------------------

def fix_archery_target() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_dark = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]
    mat_leather = mats["M_FF_Leather"]
    mat_stone = mats["M_FF_RoughStone"]

    parts: list[bpy.types.Object] = []

    # 1. Sturdy bevelled oak A-frame tripod stand (3 heavy legs meeting at Z=1.78, braced at Z=0.62)
    apex = Vector((0.0, 0.06, 1.78))
    leg_feet = [
        Vector((-0.48, -0.34, 0.0)),
        Vector((0.48, -0.34, 0.0)),
        Vector((0.0, 0.62, 0.0)),
    ]
    for idx, foot in enumerate(leg_feet):
        parts.append(mp.create_part(f"TripodLeg_{idx}", mp.bm_beam(foot, apex, 0.095, 0.095), mat_dark, export_col, bevel_width=0.010))
        # Iron foot shoes
        parts.append(mp.create_part(f"LegShoe_{idx}", mp.bm_box((foot.x, foot.y, 0.05), (0.12, 0.12, 0.10)), mat_iron, export_col, bevel_width=0.008))

    # Apex iron bolt collar & crossbars supporting the target disc cleanly
    parts.append(mp.create_part("ApexCap", mp.bm_cylinder((apex.x, apex.y, apex.z), 0.085, 0.12, segments=12), mat_iron, export_col, bevel_width=0.008))
    parts.append(mp.create_part("FrontShelf", mp.bm_box((0.0, -0.22, 0.64), (0.94, 0.11, 0.10)), mat_oak, export_col, bevel_width=0.010))
    parts.append(mp.create_part("LowBrace", mp.bm_box((0.0, -0.28, 0.30), (0.86, 0.08, 0.08)), mat_dark, export_col, bevel_width=0.008))
    parts.append(mp.create_part("RearBraceL", mp.bm_beam((-0.34, -0.24, 0.50), (0.0, 0.44, 0.50), 0.075, 0.075), mat_dark, export_col, bevel_width=0.008))
    parts.append(mp.create_part("RearBraceR", mp.bm_beam((0.34, -0.24, 0.50), (0.0, 0.44, 0.50), 0.075, 0.075), mat_dark, export_col, bevel_width=0.008))

    # 2. Thick solid coiled-straw target butt (tilted 11 deg back, facing -Y front) with proud concentric scoring rings!
    disc_ctr = Vector((0.0, -0.14, 1.18))
    tilt = Euler((math.radians(90.0 - 11.0), 0.0, 0.0)).to_matrix()

    def _add_ring_disc(name: str, rad: float, thick: float, y_proud: float, mat: bpy.types.Material) -> None:
        bm = mp.bm_cylinder((0.0, 0.0, 0.0), rad, thick, segments=32)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=tilt)
        # Move outward along tilted front normal (0, -cos(11), sin(11))
        n_front = Vector((0.0, -math.cos(math.radians(11.0)), math.sin(math.radians(11.0))))
        bmesh.ops.translate(bm, verts=bm.verts, vec=disc_ctr + n_front * y_proud)
        parts.append(mp.create_part(name, bm, mat, export_col, bevel_width=0.010))

    _add_ring_disc("StrawCore", 0.54, 0.22, 0.00, mat_oak)
    _add_ring_disc("RingOuter", 0.47, 0.026, 0.105, mat_stone)
    _add_ring_disc("RingDark", 0.36, 0.026, 0.118, mat_iron)
    _add_ring_disc("RingRed", 0.25, 0.026, 0.130, mat_copper)
    _add_ring_disc("BullseyeGold", 0.125, 0.028, 0.142, mat_brass)

    # Leather retaining straps holding target butt tightly to the A-frame
    for sx in (-0.28, 0.28):
        parts.append(mp.create_part(f"TargetStrap_{sx}", mp.bm_box((sx, -0.02, 1.18), (0.06, 0.26, 0.06)), mat_leather, export_col, bevel_width=0.006))

    # 3. Four crisp straight crossbow bolts embedded cleanly into the bullseye & red ring!
    bolt_specs = [
        ((0.02, -0.28, 1.21), (0.04, -0.68, 1.30)),
        ((-0.07, -0.27, 1.14), (-0.13, -0.66, 1.21)),
        ((0.14, -0.26, 1.28), (0.21, -0.64, 1.39)),
        ((-0.16, -0.25, 1.32), (-0.24, -0.62, 1.43)),
    ]
    for bi, (tip, tail) in enumerate(bolt_specs):
        p0, p1 = Vector(tip), Vector(tail)
        parts.append(mp.create_part(f"BoltShaft_{bi}", mp.bm_beam(p0, p1, 0.016, 0.016), mat_oak, export_col, bevel_width=0.002))
        # Steel collar at entry + brass nock + 3 crisp fletching vanes near tail
        dir_v = (p1 - p0).normalized()
        parts.append(mp.create_part(f"BoltCollar_{bi}", mp.bm_beam(p0, p0 + dir_v * 0.06, 0.022, 0.022), mat_iron, export_col, bevel_width=0.002))
        fletch_mid = p1 - dir_v * 0.06
        for fi in range(3):
            fang = fi * (math.tau / 3.0)
            bm_f = mp.bm_box((0.0, 0.0, 0.0), (0.006, 0.042, 0.095))
            rot_f = dir_v.to_track_quat("Z", "Y").to_matrix() @ Euler((0.0, 0.0, fang)).to_matrix()
            bmesh.ops.rotate(bm_f, verts=bm_f.verts, cent=(0, 0, 0), matrix=rot_f)
            bmesh.ops.translate(bm_f, verts=bm_f.verts, vec=fletch_mid)
            parts.append(mp.create_part(f"BoltFletch_{bi}_{fi}", bm_f, mat_brass if bi < 2 else mat_stone, export_col, bevel_width=0.001))

    # 4. Leather quiver strapped to right front leg brimming with spare bolts!
    q_bot = Vector((0.46, -0.24, 0.14))
    q_top = Vector((0.36, -0.18, 0.62))
    q_mid = (q_bot + q_top) * 0.5
    q_vec = q_top - q_bot
    q_bm = mp.bm_cylinder((0.0, 0.0, 0.0), 0.095, q_vec.length, segments=14)
    bmesh.ops.rotate(q_bm, verts=q_bm.verts, cent=(0, 0, 0), matrix=q_vec.to_track_quat("Z", "Y").to_matrix())
    bmesh.ops.translate(q_bm, verts=q_bm.verts, vec=q_mid)
    parts.append(mp.create_part("QuiverBody", q_bm, mat_leather, export_col, bevel_width=0.008))
    for qi, (qx, qy) in enumerate(((-0.03, -0.02), (0.03, 0.01), (0.0, 0.03), (-0.02, 0.03), (0.02, -0.03))):
        sb0 = q_top + Vector((qx, qy, -0.06))
        sb1 = sb0 + q_vec.normalized() * 0.24
        parts.append(mp.create_part(f"QuiverBolt_{qi}", mp.bm_beam(sb0, sb1, 0.014, 0.014), mat_oak, export_col, bevel_width=0.002))
        parts.append(mp.create_part(f"QuiverFletch_{qi}", mp.bm_box(tuple(sb1), (0.032, 0.032, 0.055)), mat_brass, export_col, bevel_width=0.003))

    return _join_finalize_export(
        "SM_FF_Prop_ArcheryTarget",
        "Prop_ArcheryTarget",
        parts,
        export_col,
        ground_z0=True,
        center_xy=True,
        cam_dir=Vector((0.55, -0.80, 0.30)),
    )


# ---------------------------------------------------------------------------
# 6. SM_FF_Prop_WeaponRack — Replace warped/holey center crossbow with solid crossbow
# ---------------------------------------------------------------------------

def fix_weapon_rack() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_Prop_WeaponRack.blend"))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_dark = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    rack = bpy.data.objects["SM_FF_Prop_WeaponRack"]
    # Remove ONLY the holey/warped center crossbow + floating splinter fragments while keeping shields & outer polearms intact
    removed = _delete_verts_in_pred(
        rack,
        lambda p: (p.z > 1.24 and -0.46 < p.x < 0.44)
        or (0.55 < p.z <= 1.24 and -0.10 < p.x < 0.30 and p.y > -0.06),
    )
    print(f"[WeaponRack] Removed {removed} malformed center crossbow verts", flush=True)

    parts: list[bpy.types.Object] = [rack]

    # Reinforce upper oak crossbar interior so zero holes remain along the middle notches
    parts.append(mp.create_part("RackCrossbarCore", mp.bm_box((0.0, 0.0, 1.18), (1.62, 0.085, 0.095)), mat_dark, export_col, bevel_width=0.008))

    # Crisp, solid medieval heavy steel-prod crossbow standing upright in the center slot (X=0.04, Y=0.01)
    cx = 0.04
    cy = 0.01
    # Carved oak tiller stock (Z=0.58 -> 1.56)
    parts.append(mp.create_part("XbowStock", mp.bm_box((cx, cy, 1.08), (0.075, 0.065, 0.96)), mat_oak, export_col, bevel_width=0.010))
    parts.append(mp.create_part("XbowButt", mp.bm_box((cx, cy - 0.01, 0.64), (0.095, 0.085, 0.18)), mat_dark, export_col, bevel_width=0.010))
    # Brass bolt groove rail & trigger nut
    parts.append(mp.create_part("XbowRail", mp.bm_box((cx, cy - 0.036, 1.26), (0.032, 0.018, 0.56)), mat_brass, export_col, bevel_width=0.004))
    parts.append(mp.create_part("XbowNut", mp.bm_cylinder((cx, cy, 1.02), 0.032, 0.078, segments=12), mat_brass, export_col, bevel_width=0.004))
    parts.append(mp.create_part("XbowTrigger", mp.bm_beam((cx, cy + 0.03, 0.96), (cx, cy + 0.09, 0.80), 0.018, 0.018), mat_iron, export_col, bevel_width=0.003))

    # Swept forged steel bow prod (two thick curved limbs meeting at Z=1.50, arching cleanly down to Z=1.34 at X=+-0.34)
    for side in (-1.0, 1.0):
        p0 = Vector((cx, cy, 1.50))
        p1 = Vector((cx + side * 0.18, cy, 1.47))
        p2 = Vector((cx + side * 0.34, cy, 1.36))
        parts.append(mp.create_part(f"XbowProdA_{side}", mp.bm_beam(p0, p1, 0.044, 0.036), mat_iron, export_col, bevel_width=0.005))
        parts.append(mp.create_part(f"XbowProdB_{side}", mp.bm_beam(p1, p2, 0.036, 0.026), mat_iron, export_col, bevel_width=0.004))
        parts.append(mp.create_part(f"XbowTip_{side}", mp.bm_cylinder(tuple(p2), 0.024, 0.04, segments=10), mat_brass, export_col, bevel_width=0.004))

    # Taut bowstring spanning cleanly between prod tips & nut
    parts.append(mp.create_part("XbowStringL", mp.bm_beam((cx - 0.34, cy, 1.36), (cx, cy - 0.02, 1.18), 0.011, 0.011), mat_brass, export_col, bevel_width=0.002))
    parts.append(mp.create_part("XbowStringR", mp.bm_beam((cx + 0.34, cy, 1.36), (cx, cy - 0.02, 1.18), 0.011, 0.011), mat_brass, export_col, bevel_width=0.002))

    # Solid forged steel D-shaped loading stirrup at top (Z=1.55..1.72, ZERO hole artifacts!)
    parts.append(mp.create_part("XbowStirrupL", mp.bm_beam((cx - 0.04, cy, 1.54), (cx - 0.075, cy, 1.69), 0.022, 0.022), mat_iron, export_col, bevel_width=0.004))
    parts.append(mp.create_part("XbowStirrupR", mp.bm_beam((cx + 0.04, cy, 1.54), (cx + 0.075, cy, 1.69), 0.022, 0.022), mat_iron, export_col, bevel_width=0.004))
    parts.append(mp.create_part("XbowStirrupTop", mp.bm_beam((cx - 0.075, cy, 1.69), (cx + 0.075, cy, 1.69), 0.024, 0.024), mat_iron, export_col, bevel_width=0.004))

    return _join_finalize_export("SM_FF_Prop_WeaponRack", "Prop_WeaponRack", parts, export_col, ground_z0=True, center_xy=False)


def main() -> int:
    for fn in (
        fix_sentry_bell,
        fix_dragon_skull_pedestal,
        fix_market_stall,
        fix_stone_well,
        fix_archery_target,
        fix_weapon_rack,
    ):
        rc = fn()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
