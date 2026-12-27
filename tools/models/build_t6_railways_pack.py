#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 Runed Steam-Railways, Platforms & Signals (AAA Pass):
  1.  SM_FF_RunedRailTrack              (Build_RailroadTrack_C & Build_RailroadTrackIntegrated_C, LOD0..LOD2)
  2.  SM_FF_RunedLocomotive_Body        (BP_Locomotive_C)
  3.  SM_FF_FreightCarriage_Body        (BP_FreightWagon_C)
  4.  SM_FF_FreightCargoCrate           (SM_Freight_Cargo: X[-6.7..6.7], Y[-2.1..2.1], Z[+2.54..+7.10])
  5.  SM_FF_FreightCargoTank            (SM_Freight_Fuel:  X[-7.2..7.2], Y[-2.5..2.5], Z[+2.58..+7.74])
  6.  SM_FF_GrandRailwayTerminal        (Build_TrainStation_C, 12 sockets)
  7.  SM_FF_SolidFreightPlatform        (Build_TrainDockingStation_C, 12 sockets, 4 conveyor ports)
  8.  SM_FF_FluidFreightPlatform        (Build_TrainDockingStationLiquid_C, 12 sockets, 4 pipe ports)
  9.  SM_FF_StoneRailPlatform           (Build_TrainPlatformEmpty_C, 12 sockets)
 10.  SM_FF_CatwalkRailPlatform         (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C)
 11.  SM_FF_IronBufferStop              (Build_RailroadEndStop_C)
 12.  SM_FF_ArcaneBlockSemaphore_{R,L}  (Build_RailroadBlockSignal_C, M_FF_EmberGlow beacon slot)
 13.  SM_FF_ArcanePathSemaphore_{R,L}   (Build_RailroadPathSignal_C, M_FF_EmberGlow beacon slot)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_railways_pack.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "railways"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"
RAIL_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "runed_rail_track"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 8500.0, 12.0),
    ("Studio_Fill_Light", Vector((-20.0, -16.0, 14.0)), 3600.0, 15.0),
    ("Studio_Rim_Light", Vector((-16.0, 22.0, 20.0)), 4800.0, 12.0),
]

STATION_LIGHTS = [
    ("Studio_Key_Light", Vector((34.0, -38.0, 36.0)), 24000.0, 18.0),
    ("Studio_Fill_Light", Vector((-32.0, -26.0, 22.0)), 11000.0, 22.0),
    ("Studio_Rim_Light", Vector((-24.0, 34.0, 30.0)), 14000.0, 18.0),
]

# Exact probed leg sockets (UE (x, y, z) cm -> Blender (+x/100, -y/100, +z/100))
def _ue_sockets(pts: list[tuple[str, float, float, float]]) -> list[tuple[str, tuple[float, float, float]]]:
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


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _add_belt_port(parts: list[bpy.types.Object], prefix: str, xyz: tuple[float, float, float], m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Conveyor port facing -Y on platform front wall (Y=-16.00 m) extending from wall Y=-15.30 m with recessed M_FF_PortVoid."""
    px, py, pz = xyz
    stone, iron, brass, void = m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_PortVoid"]
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((px, py + 0.38, pz - 0.30), (2.36, 0.96, 0.24)), stone, col, 0.015))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((px, py + 0.34, pz + 1.08), (2.42, 1.00, 0.24)), iron, col, 0.012))
    parts.append(_p(f"{prefix}_Trim", mp.bm_box((px, py - 0.14, pz + 1.08), (2.26, 0.14, 0.14)), brass, col, 0.008))
    for sx in (-1.06, 1.06):
        parts.append(_p(f"{prefix}_Jamb_{sx:.2f}", mp.bm_box((px + sx, py + 0.34, pz + 0.38), (0.26, 0.96, 1.36)), stone, col, 0.012))
    mp.add_port_void_plane(parts, f"{prefix}_Void", (px, py + 0.56, pz + 0.38), 1.86, 1.18, "Y", col, thickness=0.06, mat_void=void)


def _add_pipe_port(parts: list[bpy.types.Object], prefix: str, xyz: tuple[float, float, float], m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Flanged pipe port facing -Y on fluid platform wall extending from Y=-15.50 m with recessed M_FF_PortVoid disc."""
    px, py, pz = xyz
    copper, brass, iron, void = m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_WroughtIron"], m["M_FF_PortVoid"]
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px, py + 0.34, pz), 0.44, 0.58, 14, "Y"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_Flange", mp.bm_tube_ring((px, py + 0.04, pz), 0.68, 0.42, 0.16, 14, "Y"), brass, col, 0.0))
    parts.append(_p(f"{prefix}_Collar", mp.bm_tube_ring((px, py + 0.20, pz), 0.58, 0.44, 0.10, 14, "Y"), iron, col, 0.0))
    mp.add_pipe_port_void_disc(parts, f"{prefix}_Void", (px, py + 0.10, pz), 0.43, "Y", col, thickness=0.04, segments=14, mat_void=void)


def _add_bogie_pair(parts: list[bpy.types.Object], prefix: str, center_x: float, z_axle: float, m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    """Two-axle wrought-iron rail truck with flanged mithril-and-brass railway wheels."""
    iron, mithril, brass = m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"], m["M_FF_Brass"]
    parts.append(_p(f"{prefix}_TruckFrame", mp.bm_box((center_x, 0.0, z_axle + 0.12), (3.55, 2.60, 0.34)), iron, col, 0.015))
    for wx in (center_x - 1.15, center_x + 1.15):
        parts.append(_p(f"{prefix}_Axle_{wx:.2f}", mp.bm_cylinder((wx, 0.0, z_axle), 0.11, 2.70, 10, "Y"), iron, col, 0.0))
        for sy in (-1.12, +1.12):
            parts.append(_p(f"{prefix}_Wheel_{wx:.2f}_{sy:.2f}", mp.bm_cylinder((wx, sy, z_axle), 0.52, 0.22, 14, "Y"), mithril, col, 0.0))
            parts.append(_p(f"{prefix}_Hub_{wx:.2f}_{sy:.2f}", mp.bm_cylinder((wx, sy + (0.12 if sy > 0 else -0.12), z_axle), 0.24, 0.10, 10, "Y"), brass, col, 0.0))


# ---------------------------------------------------------------------------
# 1. SM_FF_RunedRailTrack (Single-Material Spline Atlas, LOD0..LOD2)
# ---------------------------------------------------------------------------

def _ensure_rail_track_preview_material() -> bpy.types.Material:
    name = "MI_FF_RunedRailTrack"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _load(fname: str, cs: str, loc: tuple[float, float]) -> bpy.types.Node:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.location = loc
        ip = RAIL_TEX_DIR / fname
        if ip.exists():
            img = bpy.data.images.load(str(ip), check_existing=True)
            img.colorspace_settings.name = cs
            tn.image = img
        return tn

    bc_n = _load("T_FF_RunedRailTrack_BC.png", "sRGB", (-320, 260))
    nt.links.new(bc_n.outputs["Color"], bsdf.inputs["Base Color"])

    mreo_n = _load("T_FF_RunedRailTrack_MREO.png", "Non-Color", (-320, -10))
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-40, -10)
    nt.links.new(mreo_n.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.08, 0.72, 1.0, 1.0)
        mul_em = nt.nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_em.inputs[1].default_value = 3.5
        nt.links.new(sep.outputs["Blue"], mul_em.inputs[0])
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    n_n = _load("T_FF_RunedRailTrack_N.png", "Non-Color", (-520, -280))
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-260, -280)
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-100, -280)
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -280)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (180, -280)
    nt.links.new(n_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_rail_track_bmesh(lod_level: int = 0) -> bmesh.types.BMesh:
    """
    12m Runed Railway segment matching SM_TrainTrack_02:
      X in [0.00, 12.00] m, Y in [-2.83, +2.83] m, Z in [0.00, +1.35] m.
    UV bands map cleanly into T_FF_RunedRailTrack atlas (V=stone/oak/mithril/iron/brass/rune).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    n_x = 24 if lod_level == 0 else (12 if lod_level == 1 else 6)
    xs = [12.0 * i / float(n_x) for i in range(n_x + 1)]

    def _extrude_profile(profile_yz: list[tuple[float, float]], v_range: tuple[float, float], u_scale: float = 1.0 / 3.0, smooth: bool = False) -> None:
        rings = []
        for x in xs:
            rings.append([bm.verts.new((x, y, z)) for y, z in profile_yz])
        m = len(profile_yz)
        v0, v1 = v_range
        for ix in range(n_x):
            u0 = xs[ix] * u_scale
            u1 = xs[ix + 1] * u_scale
            r0, r1 = rings[ix], rings[ix + 1]
            for j in range(m):
                jn = (j + 1) % m
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.smooth = smooth
                f[tag_layer] = 1
                t0 = (j / float(m))
                t1 = ((j + 1) / float(m))
                va = v0 + (v1 - v0) * (t0 * 0.8 + 0.1)
                vb = v0 + (v1 - v0) * (t1 * 0.8 + 0.1)
                for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                    lp[uv_layer].uv = uv
        c0 = bm.faces.new(list(reversed(rings[0])))
        c1 = bm.faces.new(rings[-1])
        for cf in (c0, c1):
            cf.smooth = False
            cf[tag_layer] = 1
            for lp in cf.loops:
                lp[uv_layer].uv = (0.5, 0.5 * (v0 + v1))

    # 1. Chamfered Dressed-Stone Ballast Embankment (Z=0.00..0.38, Y[-2.82..+2.82])
    _extrude_profile(
        [(-2.82, 0.00), (+2.82, 0.00), (+2.42, 0.38), (-2.42, 0.38)],
        (0.03, 0.22),
        u_scale=1.0 / 4.0,
    )

    # 2. Central Arcane Third-Rail Conduit (Y[-0.24..+0.24], Z=0.38..0.82)
    # Build sides with dark wrought iron band, top glow strip in [0.92, 0.985]
    rings_tr = [[bm.verts.new((x, y, z)) for y, z in ((-0.24, 0.38), (+0.24, 0.38), (+0.20, 0.82), (-0.20, 0.82))] for x in xs]
    for ix in range(n_x):
        u0, u1 = xs[ix] / 4.0, xs[ix + 1] / 4.0
        r0, r1 = rings_tr[ix], rings_tr[ix + 1]
        for j, (va, vb) in ((0, (0.66, 0.72)), (1, (0.66, 0.74)), (2, (0.935, 0.970)), (3, (0.66, 0.74))):
            jn = (j + 1) % 4
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = False
            f[tag_layer] = 1
            for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                lp[uv_layer].uv = uv

    # 3. Left & Right Running Rails (Y = +-1.12m, total Z=0.58..1.34)
    for ry in (-1.12, +1.12):
        # Wrought-iron rail foot & web (Z=0.56..1.04)
        _extrude_profile(
            [(ry - 0.24, 0.56), (ry + 0.24, 0.56), (ry + 0.09, 0.74), (ry + 0.09, 1.04), (ry - 0.09, 1.04), (ry - 0.09, 0.74)],
            (0.65, 0.75),
            u_scale=1.0 / 3.0,
        )
        # Silver-mithril polished rail crown (Z=1.04..1.34)
        _extrude_profile(
            [(ry - 0.14, 1.04), (ry + 0.14, 1.04), (ry + 0.12, 1.34), (ry - 0.12, 1.34)],
            (0.48, 0.59),
            u_scale=1.0 / 3.0,
            smooth=True,
        )
        # Brass clamp flanges flanking rail foot
        if lod_level <= 1:
            _extrude_profile(
                [(ry - 0.34, 0.54), (ry - 0.24, 0.54), (ry - 0.24, 0.66), (ry - 0.34, 0.66)],
                (0.80, 0.88),
                u_scale=1.0 / 3.0,
            )
            _extrude_profile(
                [(ry + 0.24, 0.54), (ry + 0.34, 0.54), (ry + 0.34, 0.66), (ry + 0.24, 0.66)],
                (0.80, 0.88),
                u_scale=1.0 / 3.0,
            )

    # 4. Oak Cross-Sleepers (LOD0: 16 sleepers, LOD1: 8 sleepers, Z=0.38..0.58)
    n_ties = 16 if lod_level == 0 else (8 if lod_level == 1 else 0)
    for it in range(n_ties):
        tx = (it + 0.5) * (12.0 / float(n_ties))
        tie_bm = mp.bm_box((tx, 0.0, 0.47), (0.34, 4.46, 0.20))
        vmap = {v: bm.verts.new(v.co) for v in tie_bm.verts}
        for src_f in tie_bm.faces:
            nf = bm.faces.new([vmap[v] for v in src_f.verts])
            nf.smooth = False
            nf[tag_layer] = 1
            for lp in nf.loops:
                co = lp.vert.co
                lp[uv_layer].uv = (co.y * 0.28 + 0.5, 0.35 + (co.x - tx) * 0.12)
        tie_bm.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_runed_rail_track() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    rail_mat = _ensure_rail_track_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_RunedRailTrack", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs = []
    for lod_level in range(3):
        ro = _p(f"SM_FF_RunedRailTrack_LOD{lod_level}", _build_rail_track_bmesh(lod_level), rail_mat, export_col, bevel=0.0, smooth=False)
        bpy.context.view_layer.objects.active = ro
        bpy.ops.object.select_all(action="DESELECT")
        ro.select_set(True)
        mp.apply_weighted_normals(ro)
        mesh = ro.data
        while len(mesh.uv_layers) < 2:
            mesh.uv_layers.new(name="Lightmap")
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers[1].name = "Lightmap"
        mesh.uv_layers.active_index = 1
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh.uv_layers.active_index = 0
        ro.parent = lod_root
        if lod_level > 0:
            ro.hide_render = True
        lod_objs.append(ro)

    cam_loc = Vector((11.5, -8.5, 5.2))
    target = Vector((6.0, 0.0, 0.55))
    cam_lens = 42.0
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    bpy.context.view_layer.update()
    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] Built SM_FF_RunedRailTrack: lod_tris={lod_tris}")
    assert max(lod_tris) <= 5000

    blend_out = BLEND_DIR / "SM_FF_RunedRailTrack.blend"
    fbx_out = EXPORT_DIR / "SM_FF_RunedRailTrack.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_RunedRailTrack_256.png", ICON_DIR / "T_Icon_RunedRailTrack_512.png")
    mp.render_qa_sheet(blend_out, QA_DIR / "QA_SM_FF_RunedRailTrack.png", cam_loc, target, cam_lens=cam_lens)


# ---------------------------------------------------------------------------
# 2. SM_FF_RunedLocomotive_Body (BP_Locomotive_C)
# ---------------------------------------------------------------------------

def build_runed_locomotive() -> None:
    col, m = _setup_scene()
    iron, copper, brass, mithril, mahog, gold, ember, cyan, glass, dark = (
        m["M_FF_WroughtIron"], m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["M_FF_Mahogany"], m["M_FF_SunGold"], m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"], m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Twin Rail Bogies (Wheels Z_axle = 1.65 m, Flange bottoms at ~1.13, Cowcatcher skirt to 0.45 m)
    _add_bogie_pair(parts, "Loco_BogieF", +4.65, 1.68, m, col)
    _add_bogie_pair(parts, "Loco_BogieR", -4.65, 1.68, m, col)

    # Heavy chassis girder deck (Z=2.05..2.58, X in [-7.95..+7.30])
    parts.append(_p("Loco_Chassis", mp.bm_box((-0.25, 0.0, 2.32), (15.20, 4.45, 0.56)), iron, col, 0.02))
    parts.append(_p("Loco_Walkway", mp.bm_box((-0.25, 0.0, 2.66), (14.90, 5.20, 0.16)), mithril, col, 0.015))
    parts.append(_p("Loco_RearBuffer", mp.bm_box((-7.92, 0.0, 2.18), (0.36, 4.65, 0.52)), brass, col, 0.015))

    # Angled wrought-iron cowcatcher at +X nose (X=+6.95..+8.05, Z=0.45..2.15)
    parts.append(_p("Loco_Cowcatcher", mp.bm_frustum(0.45, 2.15, 0.65, 2.20, 0.45, 1.85, cx=+7.45, cy=0.0), iron, col, 0.015))
    parts.append(_p("Loco_NosePlate", mp.bm_box((+7.22, 0.0, 2.28), (0.55, 4.50, 0.60)), iron, col, 0.015))

    # 2. Cylindrical Copper & Mithril Pressurized Boiler Barrel (Z=4.35, X in [-2.20..+6.85])
    parts.append(_p("Loco_BoilerCore", mp.bm_cylinder((+2.32, 0.0, 4.32), 1.82, 8.90, 20, "X"), copper, col, 0.0))
    parts.append(_p("Loco_BoilerNoseCone", mp.bm_cylinder((+6.88, 0.0, 4.32), 1.80, 0.42, 20, "X", radius2=1.42), iron, col, 0.0))
    for bx in (-1.60, +0.20, +2.00, +3.80, +5.60):
        parts.append(_p(f"Loco_BoilerBand_{bx:.1f}", mp.bm_tube_ring((bx, 0.0, 4.32), 1.90, 1.78, 0.22, 20, "X"), brass, col, 0.0))

    # Exact Headlamp Housing at SpotlightBeam location (+7.10, 0.0, 3.40) + Crown Runic Bezel
    parts.append(_p("Loco_HeadlampDrum", mp.bm_cylinder((+7.06, 0.0, 3.40), 0.54, 0.36, 16, "X"), brass, col, 0.0))
    parts.append(_p("Loco_HeadlampGlow", mp.bm_cylinder((+7.24, 0.0, 3.40), 0.42, 0.08, 16, "X"), cyan, col, 0.0, smooth=False))

    # Brass Steam Domes & Gothic Smokestack (Z=5.8..7.05)
    parts.append(_p("Loco_SmokestackBase", mp.bm_cylinder((+5.35, 0.0, 6.25), 0.48, 1.10, 14, "Z", radius2=0.58), iron, col, 0.0))
    parts.append(_p("Loco_SmokestackCrown", mp.bm_cylinder((+5.35, 0.0, 6.90), 0.72, 0.24, 14, "Z", radius2=0.58), brass, col, 0.0))
    for dx in (+1.45, +3.25):
        parts.append(_p(f"Loco_SteamDome_{dx:.1f}", mp.bm_cylinder((dx, 0.0, 6.18), 0.62, 0.78, 14, "Z", radius2=0.44), brass, col, 0.0))

    # Flanking Aether Pistons & Grounded Side Conduits / Boiler Firebox Grates
    for sy in (-2.38, +2.38):
        ys = 1.0 if sy > 0 else -1.0
        parts.append(_p(f"Loco_Piston_{sy:.2f}", mp.bm_cylinder((+4.20, sy, 2.95), 0.52, 3.20, 12, "X"), iron, col, 0.0))
        parts.append(_p(f"Loco_RuneRail_{sy:.2f}", mp.bm_box((+0.60, ys * 1.80, 4.10), (5.40, 0.24, 0.42)), iron, col, 0.01))
        parts.append(_p(f"Loco_SideRunes_{sy:.2f}", mp.bm_box((+0.60, ys * 1.92, 4.10), (5.10, 0.14, 0.24)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"Loco_FireFrame_{sy:.2f}", mp.bm_box((-1.00, ys * 2.18, 3.05), (1.96, 0.16, 0.80)), iron, col, 0.01))
        parts.append(_p(f"Loco_FireGrate_{sy:.2f}", mp.bm_box((-1.00, ys * 2.26, 3.05), (1.76, 0.10, 0.64)), ember, col, 0.0, smooth=False))
        for bx in (-1.50, -1.00, -0.50):
            parts.append(_p(f"Loco_FireBar_{sy:.2f}_{bx:.1f}", mp.bm_box((bx, ys * 2.33, 3.05), (0.08, 0.06, 0.76)), iron, col, 0.0))

    # 3. Grand Mahogany & Mithril Engineer Cab (X in [-7.65..-2.15], Z=2.70..7.00)
    parts.append(_p("Loco_CabLower", mp.bm_box((-4.90, 0.0, 3.65), (5.30, 5.10, 1.85)), mahog, col, 0.02))
    for sx in (-7.42, -4.90, -2.38):
        for sy in (-2.42, +2.42):
            parts.append(_p(f"Loco_CabPost_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 5.35), (0.34, 0.34, 1.90)), brass, col, 0.01))
    parts.append(_p("Loco_CabRoof", mp.bm_frustum(6.30, 7.05, 2.75, 2.95, 2.35, 2.65, cx=-4.90, cy=0.0), mithril, col, 0.02))
    parts.append(_p("Loco_CabPeak", mp.bm_box((-4.90, 0.0, 7.08), (5.10, 0.45, 0.16)), gold, col, 0.01))
    # Clear single-walled Cab Window Glass
    parts.append(_p("Loco_CabGlass", mp.bm_open_cylinder((-4.90, 0.0, 5.35), 2.30, 1.55, 8), glass, col, bevel=0.0, smooth=False, recalc_normals=False))

    _check_budget("SM_FF_RunedLocomotive_Body", parts, 12000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunedLocomotive_Body",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_RunedLocomotive_Body_01", (0.0, 0.0, 3.75), (15.60, 5.40, 6.40))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((16.5, -18.5, 11.5)),
        target=Vector((0.0, 0.0, 3.6)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_RunedLocomotive_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedLocomotive_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_RunedLocomotive_256.png",
        icon_512=ICON_DIR / "T_Icon_RunedLocomotive_512.png",
        cam_lens=44.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_RunedLocomotive_Body.png",
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_FreightCarriage_Body + SM_FF_FreightCargoCrate + Tank
# ---------------------------------------------------------------------------

def build_freight_carriage_and_containers() -> None:
    # A. SM_FF_FreightCarriage_Body (Z in [0.4..2.54 m], deck top at Z=2.54)
    col, m = _setup_scene()
    iron, brass, mithril, oak, dark = (
        m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["M_FF_WarmOak"], m["M_FF_DarkBasalt"],
    )
    parts: list[bpy.types.Object] = []
    _add_bogie_pair(parts, "Wag_BogieF", +4.85, 1.65, m, col)
    _add_bogie_pair(parts, "Wag_BogieR", -4.85, 1.65, m, col)
    parts.append(_p("Wag_SpineGirder", mp.bm_box((0.0, 0.0, 2.08), (15.60, 3.40, 0.44)), iron, col, 0.015))
    parts.append(_p("Wag_FlatDeck", mp.bm_box((0.0, 0.0, 2.41), (15.90, 5.10, 0.26)), oak, col, 0.018))
    for sx in (-7.98, +7.98):
        parts.append(_p(f"Wag_BufferBeam_{sx:.2f}", mp.bm_box((sx, 0.0, 2.15), (0.34, 4.90, 0.56)), brass, col, 0.012))
    for kx in (-6.6, -2.2, +2.2, +6.6):
        for sy in (-2.50, +2.50):
            parts.append(_p(f"Wag_Stake_{kx:.1f}_{sy:.1f}", mp.bm_box((kx, sy, 2.75), (0.28, 0.24, 0.65)), mithril, col, 0.008))

    _check_budget("SM_FF_FreightCarriage_Body", parts, 7000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCarriage_Body",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCarriage_Body_01", (0.0, 0.0, 1.85), (15.80, 5.10, 2.00))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.5, -16.5, 9.2)),
        target=Vector((0.0, 0.0, 2.2)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCarriage_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCarriage_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_FreightCarriage_256.png",
        icon_512=ICON_DIR / "T_Icon_FreightCarriage_512.png",
        cam_lens=44.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCarriage_Body.png",
    )

    # B. SM_FF_FreightCargoCrate (EXACT Z in [+2.54, +7.10 m], NO centering!)
    col, m = _setup_scene()
    oak, iron, brass, mithril, cyan = (
        m["M_FF_WarmOak"], m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["MI_FF_ArcaneCyanGlow"]
    )
    parts = []
    parts.append(_p("Crate_BaseSill", mp.bm_box((0.0, 0.0, 2.74), (13.30, 4.16, 0.36)), iron, col, 0.015))
    parts.append(_p("Crate_MainBody", mp.bm_box((0.0, 0.0, 4.78), (12.90, 3.84, 3.80)), oak, col, 0.02))
    parts.append(_p("Crate_RoofCap", mp.bm_box((0.0, 0.0, 6.86), (13.28, 4.16, 0.42)), mithril, col, 0.02))
    for rx in (-6.35, -3.15, 0.0, +3.15, +6.35):
        parts.append(_p(f"Crate_Rib_{rx:.1f}", mp.bm_box((rx, 0.0, 4.82), (0.34, 4.06, 4.35)), iron, col, 0.01))
    for sy in (-1.0, 1.0):
        parts.append(_p(f"Crate_Crest_{sy:.1f}", mp.bm_box((0.0, sy * 2.00, 4.82), (2.20, 0.14, 1.40)), brass, col, 0.008))
        parts.append(_p(f"Crate_Rune_{sy:.1f}", mp.bm_box((0.0, sy * 2.09, 4.82), (1.35, 0.06, 0.55)), cyan, col, 0.0, smooth=False))

    _check_budget("SM_FF_FreightCargoCrate", parts, 5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCargoCrate",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCargoCrate_01", (0.0, 0.0, 4.82), (13.20, 4.10, 4.50))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.0, -15.5, 9.5)),
        target=Vector((0.0, 0.0, 4.80)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCargoCrate.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoCrate.fbx",
        cam_lens=46.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoCrate.png",
    )

    # C. SM_FF_FreightCargoTank (EXACT Z in [+2.58, +7.74 m], NO centering!)
    col, m = _setup_scene()
    iron, copper, brass, mithril, cyan, glass = (
        m["M_FF_WroughtIron"], m["M_FF_Copper"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["MI_FF_ArcaneCyanGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = []
    parts.append(_p("Tank_SkidFrame", mp.bm_box((0.0, 0.0, 2.82), (13.90, 4.20, 0.44)), iron, col, 0.015))
    # Split copper barrel around central X in [-0.82, +0.82] sight bay so Tank_MidCore glows through Tank_SightRing
    for sx_sign in (-1.0, 1.0):
        parts.append(_p(f"Tank_Barrel_{sx_sign:.0f}", mp.bm_cylinder((sx_sign * 3.86, 0.0, 5.05), 2.22, 6.08, 20, "X"), copper, col, 0.0))
        parts.append(_p(f"Tank_SightTrim_{sx_sign:.0f}", mp.bm_tube_ring((sx_sign * 0.84, 0.0, 5.05), 2.38, 2.12, 0.14, 20, "X"), brass, col, 0.0))
    for rx in (-6.6, -4.4, -2.2, +2.2, +4.4, +6.6):
        parts.append(_p(f"Tank_Band_{rx:.1f}", mp.bm_tube_ring((rx, 0.0, 5.05), 2.34, 2.18, 0.22, 20, "X"), brass, col, 0.0))
        parts.append(_p(f"Tank_Saddle_{rx:.1f}", mp.bm_box((rx, 0.0, 3.25), (0.36, 3.60, 0.90)), iron, col, 0.01))
    parts.append(_p("Tank_Saddle_0.0", mp.bm_box((0.0, 0.0, 3.12), (0.42, 3.60, 0.62)), iron, col, 0.01))
    for dx in (-3.2, +3.2):
        parts.append(_p(f"Tank_TopDome_{dx:.1f}", mp.bm_cylinder((dx, 0.0, 7.35), 0.72, 0.68, 14, "Z", radius2=0.54), mithril, col, 0.0))
        parts.append(_p(f"Tank_DomeRing_{dx:.1f}", mp.bm_tube_ring((dx, 0.0, 7.64), 0.62, 0.42, 0.14, 14, "Z"), brass, col, 0.0))
    parts.append(_p("Tank_MidCore", mp.bm_cylinder((0.0, 0.0, 5.05), 1.45, 1.85, 14, "X"), cyan, col, 0.0, smooth=False))
    parts.append(_p("Tank_SightRing", mp.bm_open_cylinder((0.0, 0.0, 5.05), 2.28, 1.66, 20, "X"), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    _check_budget("SM_FF_FreightCargoTank", parts, 5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FreightCargoTank",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_FreightCargoTank_01", (0.0, 0.0, 5.15), (14.20, 4.80, 5.00))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((14.5, -16.0, 10.2)),
        target=Vector((0.0, 0.0, 5.10)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FreightCargoTank.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoTank.fbx",
        cam_lens=46.0,
        texels_per_meter=0.38,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoTank.png",
    )


# ---------------------------------------------------------------------------
# 4. SM_FF_GrandRailwayTerminal (Build_TrainStation_C)
# ---------------------------------------------------------------------------

def build_grand_railway_terminal() -> None:
    """
    Grand Railway Terminal (Build_TrainStation_C):
      X in [-9.40, +8.00] m, Y in [-16.95, +16.95] m, Z in [0.00, +20.70] m.
      Train tunnel Y in [-3.85, +3.85] m, Z in [0.00, +8.30] m completely open!
      Name marquee slab centered at (-3.67, -0.06, 19.93) (faces at X=-3.61 & -3.73).
      Power mast tip at (-0.26, +16.63, 18.80); indicator pedestal at (-0.70, +14.70, 5.80).
    """
    col, m = _setup_scene()
    stone, brick, basalt, iron, mithril, brass, gold, oak, ember, cyan = (
        m["M_FF_DressedStone"], m["M_FF_CastleBrick"], m["M_FF_DarkBasalt"],
        m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"], m["M_FF_Brass"],
        m["M_FF_SunGold"], m["M_FF_WarmOak"], m["M_FF_EmberGlow"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Flanking Masonry Boarding Platforms + Flush Center Track Ballast Apron
    parts.append(_p("Stn_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015))
    for sy_sign in (-1.0, 1.0):
        yc = sy_sign * 10.45
        parts.append(_p(f"Stn_PlatBase_{sy_sign:.0f}", mp.bm_box((0.0, yc, 0.48), (15.95, 12.80, 0.96)), stone, col, 0.02))
        parts.append(_p(f"Stn_PlatCoping_{sy_sign:.0f}", mp.bm_box((0.0, yc - sy_sign * 6.20, 1.00), (15.95, 0.65, 0.14)), brass, col, 0.01))
        parts.append(_p(f"Stn_OuterWall_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 16.05, 6.20), (15.90, 1.35, 10.80)), brick, col, 0.025))
        parts.append(_p(f"Stn_WallCornice_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 16.05, 11.75), (16.20, 1.65, 0.45)), basalt, col, 0.02))
        # Arched Gothic Windows / Lantern Niches on Exterior Walls
        for kx in (-5.2, 0.0, +5.2):
            parts.append(_p(f"Stn_WinGlow_{sy_sign:.0f}_{kx:.1f}", mp.bm_box((kx, sy_sign * 16.75, 6.40), (1.85, 0.12, 3.60)), cyan, col, 0.0, smooth=False))
            parts.append(_p(f"Stn_WinTrim_{sy_sign:.0f}_{kx:.1f}", mp.bm_box((kx, sy_sign * 16.65, 6.40), (2.25, 0.24, 4.00)), mithril, col, 0.015))

    # 2. Soaring Arched Vaulted Roof Trusses Spanning Above Z=11.0..19.8m (100% clear of Z=8.3m tunnel!)
    for rx in (-6.8, 0.0, +6.8):
        for sy_s in (-1.0, 1.0):
            parts.append(_p(f"Stn_PierCol_{rx:.1f}_{sy_s:.0f}", mp.bm_box((rx, sy_s * 15.20, 6.20), (1.10, 1.10, 10.80)), stone, col, 0.02))
            parts.append(_p(f"Stn_ArchLeg_{rx:.1f}_{sy_s:.0f}", mp.bm_beam((rx, sy_s * 15.20, 11.60), (rx, sy_s * 5.20, 18.60), 0.72, 0.72), iron, col, 0.015))
        parts.append(_p(f"Stn_ArchCrown_{rx:.1f}", mp.bm_beam((rx, -5.20, 18.60), (rx, +5.20, 18.60), 0.72, 0.72), iron, col, 0.015))
        parts.append(_p(f"Stn_Lantern_{rx:.1f}", mp.bm_box((rx, 0.0, 17.50), (0.65, 0.65, 0.95)), ember, col, 0.0, smooth=False))

    # Vault Roof Slabs & Pitched Oak/Mithril Train Shed Canopy (eaves land squarely onto Stn_WallCornice at Z=11.75m!)
    for sy_s in (-1.0, 1.0):
        parts.append(_p(f"Stn_RoofSlope_{sy_s:.0f}", mp.bm_box((0.0, sy_s * 10.75, 14.90), (15.95, 12.60, 0.44), rot_deg=(sy_s * -24.5, 0.0, 0.0)), oak, col, 0.02))
    parts.append(_p("Stn_RoofRidge", mp.bm_box((0.0, 0.0, 18.85), (15.95, 10.60, 0.46)), mithril, col, 0.02))
    parts.append(_p("Stn_RidgeCrest", mp.bm_box((0.0, 0.0, 19.35), (16.10, 0.85, 0.55)), gold, col, 0.015))

    # 3. Thin Framed Name Marquee Banner at (-3.67, -0.06, 19.93) matching Name (-359.27) & Name_back (-374.27)
    parts.append(_p("Stn_MarqueeBoard", mp.bm_box((-3.67, -0.06, 19.93), (0.10, 11.20, 1.55)), basalt, col, 0.01))
    parts.append(_p("Stn_MarqueeFrameT", mp.bm_box((-3.67, -0.06, 20.72), (0.28, 11.50, 0.24)), gold, col, 0.01))
    parts.append(_p("Stn_MarqueeFrameB", mp.bm_box((-3.67, -0.06, 19.14), (0.28, 11.50, 0.24)), gold, col, 0.01))

    # 4. Exact Power Spire (-0.26, +16.63, 18.80), Indicator Pedestal (-0.70, +14.70, 5.80) & Ladders
    parts.append(_p("Stn_PowerTower", mp.bm_cylinder((-0.26, +16.63, 15.20), 0.34, 6.80, 10, "Z"), iron, col, 0.0))
    parts.append(_p("Stn_PowerCore", mp.bm_cylinder((-0.26, +16.63, 18.60), 0.14, 0.42, 10, "Z"), m["M_FF_Copper"], col, 0.0))
    parts.append(_p("Stn_PowerRing", mp.bm_tube_ring((-0.26, +16.63, 18.58), 0.30, 0.13, 0.16, 10, "Z"), gold, col, 0.0))
    parts.append(_p("Stn_IndPillar", mp.bm_box((-0.70, +14.70, 3.28), (0.72, 0.72, 4.65)), stone, col, 0.015))
    parts.append(_p("Stn_IndCap", mp.bm_box((-0.70, +14.70, 5.66), (0.90, 0.90, 0.22)), brass, col, 0.01))

    _check_budget("SM_FF_GrandRailwayTerminal", parts, 15000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GrandRailwayTerminal",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_GrandRailwayTerminal_S", (0.0, -10.45, 6.50), (15.80, 12.60, 13.0)),
            ("UCX_SM_FF_GrandRailwayTerminal_N", (0.0, +10.45, 6.50), (15.80, 12.60, 13.0)),
            ("UCX_SM_FF_GrandRailwayTerminal_Roof", (0.0, 0.0, 17.20), (15.80, 26.0, 3.80)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((30.0, -34.0, 22.0)),
        target=Vector((0.0, 0.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GrandRailwayTerminal.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GrandRailwayTerminal.fbx",
        icon_256=ICON_DIR / "T_Icon_GrandRailwayTerminal_256.png",
        icon_512=ICON_DIR / "T_Icon_GrandRailwayTerminal_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=STATION_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_GrandRailwayTerminal.png",
    )


# ---------------------------------------------------------------------------
# 5-6. Solid & Fluid Freight Platforms
# ---------------------------------------------------------------------------

def _build_platform_base_and_gantry(
    parts: list[bpy.types.Object],
    m: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    prefix: str,
) -> None:
    """Shared unobstructed track bed, north boarding pier, overhead gantry arch, and power arm (0, -20.25, 16.65)."""
    stone, basalt, iron, mithril, brass, gold, copper, cyan = (
        m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts.append(_p(f"{prefix}_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015))
    # North pier (Y=+4.1..+16.95, Z=0..1.05) + dwarf balustrade
    parts.append(_p(f"{prefix}_NorthPlat", mp.bm_box((0.0, +10.50, 0.52), (15.95, 12.80, 1.04)), stone, col, 0.02))
    parts.append(_p(f"{prefix}_NorthEdge", mp.bm_box((0.0, +4.25, 1.02), (15.95, 0.58, 0.16)), brass, col, 0.01))
    # South warehouse base (Y=-16.0..-4.1, Z=0..1.05)
    parts.append(_p(f"{prefix}_SouthPlat", mp.bm_box((0.0, -10.50, 0.52), (15.95, 12.80, 1.04)), stone, col, 0.02))

    # Grounded Gantry Columns on BOTH North & South piers down to Z=1.04 m (100% clear of train tunnel!)
    for sx in (-6.6, +6.6):
        parts.append(_p(f"{prefix}_NorthCol_{sx:.1f}", mp.bm_box((sx, +14.80, 8.92), (1.35, 1.35, 15.76)), iron, col, 0.02))
        parts.append(_p(f"{prefix}_SouthCol_{sx:.1f}", mp.bm_box((sx, -14.80, 8.92), (1.35, 1.35, 15.76)), iron, col, 0.02))
        parts.append(_p(f"{prefix}_GantryBeam_{sx:.1f}", mp.bm_box((sx, 0.0, 17.50), (1.45, 31.20, 1.55)), mithril, col, 0.02))
        parts.append(_p(f"{prefix}_GantryCap_{sx:.1f}", mp.bm_box((sx, 0.0, 18.45), (1.05, 31.40, 0.36)), brass, col, 0.015))

    # Cross gantry carriage bridge over track (Z=16.0..19.8) + South Cross Lintel grounding PwrArm
    parts.append(_p(f"{prefix}_BridgeDeck", mp.bm_box((0.0, 0.0, 18.80), (14.40, 3.80, 1.40)), iron, col, 0.02))
    parts.append(_p(f"{prefix}_BridgeCrest", mp.bm_box((0.0, 0.0, 19.75), (6.50, 4.10, 0.62)), gold, col, 0.015))
    parts.append(_p(f"{prefix}_BridgeRune", mp.bm_box((0.0, 0.0, 18.02), (4.80, 3.92, 0.35)), cyan, col, 0.0, smooth=False))
    parts.append(_p(f"{prefix}_SouthLintel", mp.bm_box((0.0, -14.80, 16.40), (14.40, 1.25, 1.25)), iron, col, 0.02))

    # Cantilevered Power Arm reaching FGPowerConnection = (0.00, -20.25, +16.65)
    parts.append(_p(f"{prefix}_PwrArm", mp.bm_beam((0.0, -14.80, 16.40), (0.0, -20.25, 16.52), 0.34, 0.34), iron, col, 0.01))
    parts.append(_p(f"{prefix}_PwrCore", mp.bm_cylinder((0.0, -20.25, 16.52), 0.14, 0.38, 10, "Z"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_PwrRing", mp.bm_tube_ring((0.0, -20.25, 16.50), 0.30, 0.12, 0.16, 10, "Z"), gold, col, 0.0))


def build_freight_platforms() -> None:
    # A. SM_FF_SolidFreightPlatform (Build_TrainDockingStation_C)
    col, m = _setup_scene()
    stone, brick, iron, oak, brass = m["M_FF_DressedStone"], m["M_FF_CastleBrick"], m["M_FF_WroughtIron"], m["M_FF_WarmOak"], m["M_FF_Brass"]
    parts: list[bpy.types.Object] = []
    _build_platform_base_and_gantry(parts, m, col, "SFP")

    # Cargo Warehouse Hall set slightly north (Y in [-15.30, -5.20], Z=1.04..13.0m) so front Y=-16.00 belt port hoods recess cleanly into dark voids!
    parts.append(_p("SFP_WarehouseHall", mp.bm_box((0.0, -10.25, 6.80), (14.40, 10.10, 11.50)), brick, col, 0.025))
    parts.append(_p("SFP_WarehouseRoof", mp.bm_box((0.0, -10.25, 12.85), (14.90, 10.60, 0.65)), stone, col, 0.02))
    parts.append(_p("SFP_FrontFascia", mp.bm_box((0.0, -15.32, 8.20), (13.60, 0.24, 0.38)), brass, col, 0.01))
    # Grounded 4-leg North Observation Landing backing BP_LadderComponent (+1.15, +12.15)
    parts.append(_p("SFP_NorthLandingDeck", mp.bm_box((+1.15, +13.50, 8.60), (2.20, 2.00, 0.24)), stone, col, 0.015))
    for lx in (+0.15, +2.15):
        for ly in (+12.60, +14.40):
            parts.append(_p(f"SFP_LandingLeg_{lx:.2f}_{ly:.2f}", mp.bm_box((lx, ly, 4.82), (0.24, 0.24, 7.56)), iron, col, 0.01))

    # 4 Exact Conveyor Ports on Y=-16.00m facing -Y
    for idx, (px, pz) in enumerate(((-3.0, 1.0), (-3.0, 5.0), (+3.0, 1.0), (+3.0, 5.0))):
        _add_belt_port(parts, f"SFP_Port_{idx}", (px, -16.00, pz), m, col)

    _check_budget("SM_FF_SolidFreightPlatform", parts, 14000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SolidFreightPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_SolidFreightPlatform_House", (0.0, -10.50, 6.60), (14.60, 11.00, 13.00)),
            ("UCX_SM_FF_SolidFreightPlatform_North", (0.0, +10.50, 0.55), (15.80, 12.60, 1.10)),
            ("UCX_SM_FF_SolidFreightPlatform_Top", (0.0, 0.0, 18.20), (14.40, 29.0, 3.00)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_SolidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SolidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_SolidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_SolidFreightPlatform_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=SOLID_DOCK_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_SolidFreightPlatform.png",
    )

    # B. SM_FF_FluidFreightPlatform (Build_TrainDockingStationLiquid_C)
    col, m = _setup_scene()
    stone, iron, copper, brass, mithril, cyan, glass = (
        m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Copper"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["MI_FF_ArcaneCyanGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = []
    _build_platform_base_and_gantry(parts, m, col, "FFP")

    # Twin Alchemical Cistern Silos + Clear Glass Windows at Y=-10.50m; narrow hall slightly (X[-6.3..+6.3], Y[-15.50..-11.30]) so pipe necks protrude cleanly and east ladder (+6.90,-12.20) stays clear!
    parts.append(_p("FFP_ManifoldHall", mp.bm_box((0.0, -13.40, 4.40), (12.60, 4.20, 6.70)), stone, col, 0.02))
    parts.append(_p("FFP_LadderPier", mp.bm_box((+6.90, -12.65, 4.40), (0.80, 0.45, 6.70)), iron, col, 0.015))
    for sx in (-3.80, +3.80):
        parts.append(_p(f"FFP_TankBase_{sx:.1f}", mp.bm_cylinder((sx, -9.20, 2.40), 3.30, 2.70, 18, "Z"), iron, col, 0.0))
        parts.append(_p(f"FFP_TankCore_{sx:.1f}", mp.bm_cylinder((sx, -9.20, 6.60), 2.10, 5.40, 12, "Z"), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"FFP_TankCap_{sx:.1f}", mp.bm_cylinder((sx, -9.20, 10.60), 3.30, 2.40, 18, "Z", radius2=1.90), copper, col, 0.0))
        parts.append(_p(f"FFP_TankBand_{sx:.1f}", mp.bm_tube_ring((sx, -9.20, 9.45), 3.45, 2.90, 0.36, 18, "Z"), brass, col, 0.0))
        parts.append(_p(f"FFP_TankGlass_{sx:.1f}", mp.bm_open_cylinder((sx, -9.20, 6.60), 3.15, 5.75, 20), glass, col, bevel=0.0, smooth=True, recalc_normals=False))
        for deg in (0, 90, 180, 270):
            rad = math.radians(deg)
            parts.append(_p(f"FFP_CageBar_{sx:.1f}_{deg}", mp.bm_box((sx + 3.26 * math.cos(rad), -9.20 + 3.26 * math.sin(rad), 6.60), (0.18, 0.18, 5.80)), iron, col, 0.008))

    # 4 Exact Pipe Ports on Y=-16.00m facing -Y
    for idx, (px, pz) in enumerate(((-3.0, 1.75), (-3.0, 5.75), (+3.0, 1.75), (+3.0, 5.75))):
        _add_pipe_port(parts, f"FFP_PipePort_{idx}", (px, -16.00, pz), m, col)

    _check_budget("SM_FF_FluidFreightPlatform", parts, 14000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_FluidFreightPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_FluidFreightPlatform_House", (0.0, -10.50, 6.60), (14.60, 11.00, 13.00)),
            ("UCX_SM_FF_FluidFreightPlatform_North", (0.0, +10.50, 0.55), (15.80, 12.60, 1.10)),
            ("UCX_SM_FF_FluidFreightPlatform_Top", (0.0, 0.0, 18.20), (14.40, 29.0, 3.00)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((28.0, -34.0, 22.0)),
        target=Vector((0.0, -2.0, 8.5)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_FluidFreightPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FluidFreightPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_FluidFreightPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_FluidFreightPlatform_512.png",
        cam_lens=38.0,
        texels_per_meter=0.25,
        sockets=FLUID_DOCK_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_FluidFreightPlatform.png",
    )


# ---------------------------------------------------------------------------
# 7-8. Empty Rail Platforms & Catwalk Bridge
# ---------------------------------------------------------------------------

def build_empty_platforms_and_catwalk() -> None:
    # A. SM_FF_StoneRailPlatform (Build_TrainPlatformEmpty_C)
    col, m = _setup_scene()
    stone, basalt, brass, iron = m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_Brass"], m["M_FF_WroughtIron"]
    parts = [
        _p("ERP_TrackApron", mp.bm_box((0.0, 0.0, 0.08), (15.95, 7.90, 0.16)), basalt, col, 0.015),
        _p("ERP_DeckS", mp.bm_box((0.0, -10.45, 0.50), (15.95, 12.80, 1.00)), stone, col, 0.02),
        _p("ERP_DeckN", mp.bm_box((0.0, +10.45, 0.50), (15.95, 12.80, 1.00)), stone, col, 0.02),
        _p("ERP_TrimS", mp.bm_box((0.0, -4.25, 1.00), (15.95, 0.56, 0.14)), brass, col, 0.01),
        _p("ERP_TrimN", mp.bm_box((0.0, +4.25, 1.00), (15.95, 0.56, 0.14)), brass, col, 0.01),
    ]
    _check_budget("SM_FF_StoneRailPlatform", parts, 4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneRailPlatform",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_StoneRailPlatform_S", (0.0, -10.45, 0.50), (15.90, 12.70, 1.00)),
            ("UCX_SM_FF_StoneRailPlatform_N", (0.0, +10.45, 0.50), (15.90, 12.70, 1.00)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((20.0, -24.0, 14.0)),
        target=Vector((0.0, 0.0, 0.6)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_StoneRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_StoneRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_StoneRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_StoneRailPlatform_512.png",
        cam_lens=40.0,
        texels_per_meter=0.28,
        sockets=EMPTY_PLATFORM_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_StoneRailPlatform.png",
    )

    # B. SM_FF_CatwalkRailPlatform (SM_TrainCatwalk_02 on Build_TrainPlatformEmpty_02_C)
    # Exact bounds: X in [-8.0, +8.0], Y in [-12.33, +12.33], Z in [6.09, 8.95], overhead walkway clear above Z=7.6m!
    col, m = _setup_scene()
    iron, oak, brass, mithril, ember = m["M_FF_WroughtIron"], m["M_FF_WarmOak"], m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_EmberGlow"]
    parts = [
        _p("CWP_BridgeDeck", mp.bm_box((0.0, 0.0, 7.72), (3.80, 16.50, 0.34)), oak, col, 0.015),
        _p("CWP_SideTrussL", mp.bm_box((-1.85, 0.0, 8.28), (0.24, 16.50, 0.96)), iron, col, 0.01),
        _p("CWP_SideTrussR", mp.bm_box((+1.85, 0.0, 8.28), (0.24, 16.50, 0.96)), iron, col, 0.01),
    ]
    for sy_sign in (-1.0, 1.0):
        # Grounded masonry/mithril bridge piers descending onto the Z=1.00 m platform decks outside train envelope
        parts.append(_p(f"CWP_Pier_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 9.80, 4.35), (3.60, 4.60, 6.75)), mithril, col, 0.015))
        parts.append(_p(f"CWP_PierBase_{sy_sign:.0f}", mp.bm_box((0.0, sy_sign * 9.80, 1.15), (4.10, 5.10, 0.45)), iron, col, 0.015))
        parts.append(_p(f"CWP_PostL_{sy_sign:.0f}", mp.bm_box((-1.85, sy_sign * 8.20, 8.25), (0.34, 0.34, 1.40)), brass, col, 0.01))
        parts.append(_p(f"CWP_Lantern_{sy_sign:.0f}", mp.bm_box((-1.85, sy_sign * 8.20, 8.85), (0.28, 0.28, 0.36)), ember, col, 0.0, smooth=False))
        for sy_end in (-1.0, 1.0):
            parts.append(_p(f"CWP_AnchorBar_{sy_sign:.0f}_{sy_end:.0f}", mp.bm_beam((sy_end * 5.80, sy_sign * 9.80, 1.15), (sy_end * 1.90, sy_sign * 9.80, 7.20), 0.32, 0.32), iron, col, 0.01))

    _check_budget("SM_FF_CatwalkRailPlatform", parts, 5000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CatwalkRailPlatform",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_CatwalkRailPlatform_01", (0.0, 0.0, 7.80), (4.00, 21.0, 1.80))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((18.0, -21.0, 13.5)),
        target=Vector((0.0, 0.0, 7.2)),
        lights=STATION_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CatwalkRailPlatform.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CatwalkRailPlatform.fbx",
        icon_256=ICON_DIR / "T_Icon_CatwalkRailPlatform_256.png",
        icon_512=ICON_DIR / "T_Icon_CatwalkRailPlatform_512.png",
        cam_lens=40.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_CatwalkRailPlatform.png",
    )


# ---------------------------------------------------------------------------
# 9. SM_FF_IronBufferStop (Build_RailroadEndStop_C)
# ---------------------------------------------------------------------------

def build_iron_buffer_stop() -> None:
    """Exact bounds: X in [-0.20, +6.10] m, Y in [-2.90, +2.90] m, Z in [0.00, +2.45] m."""
    col, m = _setup_scene()
    iron, oak, brass, basalt, ember = m["M_FF_WroughtIron"], m["M_FF_WarmOak"], m["M_FF_Brass"], m["M_FF_DarkBasalt"], m["M_FF_EmberGlow"]
    parts = [
        _p("IBS_StoneBase", mp.bm_box((+3.10, 0.0, 0.20), (5.40, 5.40, 0.40)), basalt, col, 0.02),
        _p("IBS_BumperOak", mp.bm_box((+0.35, 0.0, 1.72), (0.65, 3.80, 0.65)), oak, col, 0.02),
        _p("IBS_BumperPlate", mp.bm_box((-0.02, 0.0, 1.72), (0.14, 3.60, 0.56)), iron, col, 0.01),
    ]
    for sy in (-1.12, +1.12):
        parts.append(_p(f"IBS_LegF_{sy:.2f}", mp.bm_beam((+0.40, sy, 1.65), (+1.45, sy, 0.35), 0.28, 0.28), iron, col, 0.01))
        parts.append(_p(f"IBS_LegB_{sy:.2f}", mp.bm_beam((+0.40, sy, 1.65), (+5.45, sy, 0.35), 0.32, 0.32), iron, col, 0.01))
        parts.append(_p(f"IBS_Buffer_{sy:.2f}", mp.bm_cylinder((-0.10, sy, 1.72), 0.26, 0.22, 12, "X"), brass, col, 0.0))
        parts.append(_p(f"IBS_LampBase_{sy:.2f}", mp.bm_box((+0.35, sy, 2.04), (0.44, 0.44, 0.10)), brass, col, 0.008))
        parts.append(_p(f"IBS_Lantern_{sy:.2f}", mp.bm_box((+0.35, sy, 2.26), (0.32, 0.32, 0.34)), ember, col, 0.0, smooth=False))
        parts.append(_p(f"IBS_LampCap_{sy:.2f}", mp.bm_cylinder((+0.35, sy, 2.50), 0.28, 0.18, 8, "Z", radius2=0.05), brass, col, 0.0))

    _check_budget("SM_FF_IronBufferStop", parts, 4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IronBufferStop",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_IronBufferStop_01", (+2.80, 0.0, 1.20), (5.80, 4.60, 2.40))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((-6.5, -7.2, 4.8)),
        target=Vector((2.6, 0.0, 1.15)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_IronBufferStop.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronBufferStop.fbx",
        icon_256=ICON_DIR / "T_Icon_IronBufferStop_256.png",
        icon_512=ICON_DIR / "T_Icon_IronBufferStop_512.png",
        cam_lens=46.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_IronBufferStop.png",
    )


# ---------------------------------------------------------------------------
# 10-11. Arcane Block & Path Semaphores (Right & Left Handed)
# ---------------------------------------------------------------------------

def _build_semaphore(mesh_name: str, is_path: bool, sign_x: float, icon_stem: str | None) -> None:
    """
    Exact bounds:
      Right-handed (sign_x=+1): X in [-0.45, +3.60] m
      Left-handed  (sign_x=-1): X in [-3.60, +0.45] m
      Y in [-1.10, +1.10] m, Z in [-0.55, +11.05] m.
    Sole M_FF_EmberGlow slot sits on the crystal lantern beacon so live signal aspect MID drives color!
    """
    col, m = _setup_scene()
    stone, basalt, iron, brass, mithril, gold, ember = (
        m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_EmberGlow"],
    )
    # Pole stands at Track-Outer edge (sign_x * 3.0m), cantilevered signal head hovers over X=0.0m!
    xp = sign_x * 2.95
    parts = [
        _p("Sig_FootSub", mp.bm_box((xp, 0.0, 0.25), (1.10, 1.10, 1.55)), basalt, col, 0.02),
        _p("Sig_Plinth", mp.bm_frustum(0.95, 2.50, 0.65, 0.65, 0.44, 0.44, cx=xp, cy=0.0), stone, col, 0.02),
        _p("Sig_Mast", mp.bm_cylinder((xp, 0.0, 6.20), 0.24, 7.60, 12, "Z", radius2=0.18), mithril if is_path else iron, col, 0.0),
        _p("Sig_MastCollar", mp.bm_tube_ring((xp, 0.0, 5.20), 0.30, 0.20, 0.24, 12, "Z"), brass, col, 0.0),
        _p("Sig_ArmBeam", mp.bm_beam((xp, 0.0, 9.75), (sign_x * 0.20, 0.0, 9.75), 0.28, 0.28), iron, col, 0.01),
        _p("Sig_ArmBrace", mp.bm_beam((xp, 0.0, 7.80), (sign_x * 1.10, 0.0, 9.75), 0.18, 0.18), brass, col, 0.008),
        # Gilded Lantern Cage at cantilevered signal head X=0.0, Z=9.75
        _p("Sig_CageTop", mp.bm_cylinder((0.0, 0.0, 10.65), 0.48, 0.46, 8, "Z", radius2=0.14), gold if is_path else brass, col, 0.0),
        _p("Sig_CageBot", mp.bm_cylinder((0.0, 0.0, 8.95), 0.20, 0.36, 8, "Z", radius2=0.46), brass, col, 0.0),
        # Live Aspect Beacon Crystal (sole M_FF_EmberGlow slot!)
        _p("Sig_AspectCrystal", mp.bm_cylinder((0.0, 0.0, 9.78), 0.38 if not is_path else 0.42, 0.96, 4 if is_path else 8, "Z"), ember, col, bevel=0.0, smooth=False),
    ]
    if is_path:
        # Distinct twin-horned astrolabe crown on Path Semaphores
        parts.append(_p("Sig_PathHalo", mp.bm_tube_ring((0.0, 0.0, 9.78), 0.72, 0.56, 0.14, 16, "Y"), gold, col, 0.0))
        for side_y in (-0.58, +0.58):
            parts.append(_p(f"Sig_PathHorn_{side_y:.2f}", mp.bm_beam((0.0, side_y * 0.6, 10.35), (0.0, side_y, 11.00), 0.12, 0.12), gold, col, 0.005))

    _check_budget(mesh_name, parts, 4000)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[(f"UCX_{mesh_name}_01", (xp * 0.5, 0.0, 5.20), (3.80, 1.40, 11.20))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((xp + 6.5, -9.0, 8.5)),
        target=Vector((xp * 0.5, 0.0, 6.2)),
        lights=STD_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=(ICON_DIR / f"{icon_stem}_256.png") if icon_stem else None,
        icon_512=(ICON_DIR / f"{icon_stem}_512.png") if icon_stem else None,
        cam_lens=44.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
    )


def main() -> int:
    build_runed_rail_track()
    build_runed_locomotive()
    build_freight_carriage_and_containers()
    build_grand_railway_terminal()
    build_freight_platforms()
    build_empty_platforms_and_catwalk()
    build_iron_buffer_stop()
    _build_semaphore("SM_FF_ArcaneBlockSemaphore_R", False, +1.0, "T_Icon_ArcaneBlockSemaphore")
    _build_semaphore("SM_FF_ArcaneBlockSemaphore_L", False, -1.0, None)
    _build_semaphore("SM_FF_ArcanePathSemaphore_R", True, +1.0, "T_Icon_ArcanePathSemaphore")
    _build_semaphore("SM_FF_ArcanePathSemaphore_L", True, -1.0, None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
