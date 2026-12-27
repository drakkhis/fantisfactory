#!/usr/bin/env python3
"""
Shared BMesh primitive builders, weighted-normal / smooth-shading helpers,
architectural medieval trim builders, and UE5 export + multi-angle QA pipeline glue
for FantisFactory procedural Blender 5.3.0 generators.
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import blender_ue_toolkit as toolkit  # noqa: E402

QA_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "qa"
QA_T2_DIR = REPO_ROOT / "assets" / "exports" / "tier02" / "qa"
WARM_OAK_BC = REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt" / "T_FF_WarmOak_BC.png"
_PRESERVE_UV_LAYER = "FF_PRESERVE_UV"


def _ensure_emissive_material(
    name: str,
    base_rgba: tuple[float, float, float, float],
    roughness: float,
    emissive_rgba: tuple[float, float, float, float],
    strength: float,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_fake_user = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive_rgba
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def ensure_t0_materials() -> dict[str, bpy.types.Material]:
    """Ensure all Tier 0 architectural PBR & emissive materials exist in bpy.data.materials."""
    mats: dict[str, bpy.types.Material] = {}
    for name in (
        "M_FF_RoughStone",
        "M_FF_CastleBrick",
        "M_FF_TimberPlanks",
        "M_FF_WarmOak",
        "M_FF_WroughtIron",
        "M_FF_Copper",
        "M_FF_Brass",
        "M_FF_Leather",
        "M_FF_PortVoid",
    ):
        mat = bpy.data.materials.get(name)
        if mat is None:
            if name in toolkit.CUSTOM_STARTER_MATERIALS:
                bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS[name]
                mat = toolkit._build_pbr_material_from_paths(name, bc, nx, orm)
            elif name == "M_FF_Leather":
                mat = toolkit._build_pbr_material("M_FF_Leather", "brown_leather")
            else:
                raise RuntimeError(f"Missing starter template material '{name}'. Run toolkit init-template.")
        mats[name] = mat

    if "M_FF_MithrilSteel" in bpy.data.materials:
        mats["M_FF_MithrilSteel"] = bpy.data.materials["M_FF_MithrilSteel"]

    mats["M_FF_EmberGlow"] = _ensure_emissive_material(
        "M_FF_EmberGlow",
        (0.08, 0.025, 0.008, 1.0),
        0.72,
        (1.0, 0.28, 0.03, 1.0),
        6.0,
    )
    return mats


def ensure_cistern_fluid_materials() -> dict[str, bpy.types.Material]:
    """Create local Blender preview materials matching UE5 M_FF_ClearCisternGlass / Liquid / Gas."""
    specs = {
        "M_FF_ClearCisternGlass": ((0.86, 0.94, 0.98, 1.0), 0.06, 0.90, 0.22, 1.45, (0.86, 0.94, 0.98, 1.0), 0.03),
        "M_FF_CisternLiquid": ((0.10, 0.50, 0.85, 1.0), 0.08, 0.65, 0.82, 1.33, (0.10, 0.50, 0.85, 1.0), 0.16),
        "M_FF_CisternGas": ((0.76, 0.88, 0.96, 1.0), 0.65, 0.00, 0.35, 1.05, (0.76, 0.88, 0.96, 1.0), 0.20),
    }
    out: dict[str, bpy.types.Material] = {}
    for name, (bc, rough, trans, alpha, ior, em, em_str) in specs.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.use_fake_user = True
        nt = mat.node_tree
        nt.nodes.clear()
        node_out = nt.nodes.new("ShaderNodeOutputMaterial")
        node_out.location = (340, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (60, 0)
        bsdf.inputs["Base Color"].default_value = bc
        bsdf.inputs["Roughness"].default_value = rough
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = trans
        bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["IOR"].default_value = ior
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = em
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = em_str
        nt.links.new(bsdf.outputs["BSDF"], node_out.inputs["Surface"])
        out[name] = mat
    return out


def ensure_t2_materials() -> dict[str, bpy.types.Material]:
    """Ensure all Tier 0 + Tier 2 Masonry/Basalt/Patina/Straw PBR materials exist."""
    mats = ensure_t0_materials()
    pack_map = dict(toolkit.STARTER_MATERIALS)
    for name in (
        "M_FF_MithrilSteel",
        "M_FF_DressedStone",
        "M_FF_DarkBasalt",
        "M_FF_PatinaCopper",
        "M_FF_StoneCobble",
        "M_FF_GoldenStraw",
        "M_FF_ThatchedStraw",
        "M_FF_DressedStoneFoundation",
        "M_FF_DressedStoneWall",
        "M_FF_SailCanvas",
        "M_FF_QuartzCrystal",
    ):
        mat = bpy.data.materials.get(name)
        if mat is None:
            if name in toolkit.CUSTOM_STARTER_MATERIALS:
                bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS[name]
                mat = toolkit._build_pbr_material_from_paths(name, bc, nx, orm)
            elif name in pack_map:
                mat = toolkit._build_pbr_material(name, pack_map[name])
            else:
                raise RuntimeError(f"Missing Tier 2 material mapping for '{name}'.")
        mats[name] = mat
    mats.update(ensure_cistern_fluid_materials())
    return mats


def ensure_t4_materials() -> dict[str, bpy.types.Material]:
    """Ensure all Tier 0-3 materials plus Tier 4 Sun-Gold, Brimstone, Mahogany, and Glow instances exist."""
    mats = ensure_t2_materials()
    custom_dir = REPO_ROOT / "assets" / "textures" / "custom"
    t4_pbr = {
        "M_FF_SunGold": ("sungold", "T_FF_SunGold"),
        "M_FF_Brimstone": ("brimstone", "T_FF_Brimstone"),
        "M_FF_Mahogany": ("mahogany", "T_FF_Mahogany"),
    }
    for name, (folder, prefix) in t4_pbr.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            tex_dir = custom_dir / folder
            mat = toolkit._build_pbr_material_from_paths(
                name,
                tex_dir / f"{prefix}_BaseColor.png",
                tex_dir / f"{prefix}_NormalDX.png",
                tex_dir / f"{prefix}_ORM.png",
            )
        mats[name] = mat

    t4_emissives = {
        "MI_FF_ArcaneCyanGlow": ((0.02, 0.09, 0.14, 1.0), 0.24, (0.06, 0.62, 0.98, 1.0), 3.6),
        "MI_FF_SunGoldGlow": ((0.14, 0.09, 0.02, 1.0), 0.28, (1.0, 0.68, 0.10, 1.0), 3.2),
        "MI_FF_EmeraldRuneGlow": ((0.02, 0.10, 0.04, 1.0), 0.30, (0.08, 0.82, 0.24, 1.0), 3.2),
        "MI_FF_AstralVioletGlow": ((0.09, 0.02, 0.14, 1.0), 0.24, (0.64, 0.16, 0.98, 1.0), 3.6),
        "MI_FF_RubyBerryGlow": ((0.15, 0.02, 0.04, 1.0), 0.26, (0.95, 0.14, 0.24, 1.0), 3.2),
    }
    for name, (base_rgba, rough, em_rgba, strength) in t4_emissives.items():
        mats[name] = _ensure_emissive_material(name, base_rgba, rough, em_rgba, strength)
    return mats


def ensure_t9_materials() -> dict[str, bpy.types.Material]:
    """Ensure all Tier 0-8 materials plus Tier 9 Ascendant Celestial & Void preview emissives exist."""
    mats = ensure_t4_materials()
    mats.update(ensure_cistern_fluid_materials())
    t9_emissives = {
        "MI_FF_CelestialStarlightGlow": ((0.96, 0.88, 0.62, 1.0), 0.18, (1.00, 0.90, 0.60, 1.0), 2.5),
        "MI_FF_VoidAbyssGlow": ((0.05, 0.01, 0.12, 1.0), 0.20, (0.42, 0.05, 0.95, 1.0), 2.4),
        "MI_FF_AuroraTealGlow": ((0.03, 0.14, 0.13, 1.0), 0.20, (0.06, 0.85, 0.68, 1.0), 2.3),
    }
    for name, (base_rgba, rough, em_rgba, strength) in t9_emissives.items():
        mats[name] = _ensure_emissive_material(name, base_rgba, rough, em_rgba, strength)
    return mats


def import_vanilla_ref(glb_path: Path, ref_col: bpy.types.Collection, prefix: str = "REF_Vanilla_") -> None:
    if not glb_path.exists():
        return
    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in existing:
            obj.name = f"{prefix}{obj.name}"
            toolkit._link_exclusively(obj, ref_col)
            obj.display_type = "WIRE"
            obj.hide_render = True


def _apply_angle_smoothing(bm: bmesh.types.BMesh, smooth: bool, sharp_angle_deg: float) -> None:
    if not smooth:
        for f in bm.faces:
            f.smooth = False
        return
    thresh = math.radians(sharp_angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= thresh
        else:
            e.smooth = False


def create_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.02,
    smooth: bool = True,
    bevel_segments: int = 2,
    sharp_angle_deg: float = 38.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=bevel_segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    _apply_angle_smoothing(bm, smooth=smooth, sharp_angle_deg=sharp_angle_deg)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    toolkit._link_exclusively(obj, col)
    return obj


def bm_box(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    mat = Matrix.Translation(Vector(center)) @ rot_m @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm


def bm_beam(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width_x: float,
    width_y: float,
    uv_scale: float = 0.40,
) -> bmesh.types.BMesh:
    """Create a timber/iron beam between p0..p1 with grain UVs aligned along the beam axis."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    delta = v1 - v0
    length = max(delta.length, 1e-4)
    mid = (v0 + v1) * 0.5
    quat = delta.normalized().to_track_quat("Z", "X")

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((width_x, width_y, length, 1.0)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Author longitudinal wood-grain UVs before rotating to world orientation (V follows beam length Z)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(_PRESERVE_UV_LAYER) or bm.faces.layers.int.new(_PRESERVE_UV_LAYER)
    for face in bm.faces:
        face[tag_layer] = 1
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            loop[uv_layer].uv = (u, v)

    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def bm_cylinder(
    center: tuple[float, float, float],
    radius1: float,
    depth: float,
    segments: int = 20,
    axis: str = "Z",
    radius2: float | None = None,
) -> bmesh.types.BMesh:
    r2 = radius1 if radius2 is None else radius2
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=r2,
        depth=depth,
    )
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_octa_crystal(center: tuple[float, float, float], radius: float, height: float) -> bmesh.types.BMesh:
    """Create a 6-sided double-terminated faceted crystal gemstone."""
    bm = bmesh.new()
    cx, cy, cz = center
    sides = 6
    ring_lo = []
    ring_hi = []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        ring_lo.append(bm.verts.new((cx + radius * 0.85 * c, cy + radius * 0.85 * s, cz - height * 0.16)))
        ring_hi.append(bm.verts.new((cx + radius * c, cy + radius * s, cz + height * 0.16)))
    top = bm.verts.new((cx, cy, cz + height * 0.50))
    bot = bm.verts.new((cx, cy, cz - height * 0.50))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((bot, ring_lo[kn], ring_lo[k]))
        bm.faces.new((ring_lo[k], ring_lo[kn], ring_hi[kn], ring_hi[k]))
        bm.faces.new((ring_hi[k], ring_hi[kn], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_torus_tilted(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    major_seg: int = 24,
    minor_seg: int = 8,
) -> bmesh.types.BMesh:
    """Create a tilted torus ring rotated by Euler XYZ degrees around its center."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_seg):
        phi = 2.0 * math.pi * i / float(major_seg)
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for j in range(minor_seg):
            th = 2.0 * math.pi * j / float(minor_seg)
            rr = major_r + minor_r * math.cos(th)
            ring.append(bm.verts.new((rr * cp, rr * sp, minor_r * math.sin(th))))
        rings.append(ring)
    for i in range(major_seg):
        inext = (i + 1) % major_seg
        r0, r1 = rings[i], rings[inext]
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[jnext], r0[jnext]))
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_tube_ring(
    center: tuple[float, float, float],
    r_outer: float,
    r_inner: float,
    depth: float,
    segments: int = 24,
    axis: str = "Z",
) -> bmesh.types.BMesh:
    """Create a closed manifold hollow circular ring / rim."""
    bm = bmesh.new()
    hz = depth * 0.5
    rings: list[list[bmesh.types.BMVert]] = []
    for z, rad in ((-hz, r_outer), (hz, r_outer), (hz, r_inner), (-hz, r_inner)):
        ring = []
        for k in range(segments):
            th = 2.0 * math.pi * k / float(segments)
            ring.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), z)))
        rings.append(ring)
    for r_idx in range(4):
        n_idx = (r_idx + 1) % 4
        r0, r1 = rings[r_idx], rings[n_idx]
        for k in range(segments):
            k_next = (k + 1) % segments
            bm.faces.new((r0[k], r0[k_next], r1[k_next], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_open_cylinder(
    center: tuple[float, float, float],
    radius: float,
    depth: float,
    segments: int = 24,
    axis: str = "Z",
    uv_scale_u: float = 2.0,
    uv_scale_v: float = 1.0,
) -> bmesh.types.BMesh:
    """Create an uncapped single-wall cylinder with strictly outward normals and preserved seam-free cylindrical UV0."""
    bm = bmesh.new()
    hz = depth * 0.5
    bot_ring: list[bmesh.types.BMVert] = []
    top_ring: list[bmesh.types.BMVert] = []
    for k in range(segments):
        th = 2.0 * math.pi * k / float(segments)
        cx, sy = radius * math.cos(th), radius * math.sin(th)
        bot_ring.append(bm.verts.new((cx, sy, -hz)))
        top_ring.append(bm.verts.new((cx, sy, +hz)))

    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(_PRESERVE_UV_LAYER) or bm.faces.layers.int.new(_PRESERVE_UV_LAYER)
    for k in range(segments):
        kn = (k + 1) % segments
        u0 = (k / float(segments)) * uv_scale_u
        u1 = ((k + 1) / float(segments)) * uv_scale_u
        face = bm.faces.new((bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]))
        face[tag_layer] = 1
        face.smooth = True
        uvs = ((u0, 0.0), (u1, 0.0), (u1, uv_scale_v), (u0, uv_scale_v))
        for loop, uv in zip(face.loops, uvs):
            loop[uv_layer].uv = uv

    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_planar_disc(
    center: tuple[float, float, float],
    radius: float,
    segments: int = 24,
    rings: int = 5,
    axis: str = "Z",
) -> bmesh.types.BMesh:
    """Create a multi-ring circular disc with +normal facing and centered [0..1] planar UV0."""
    bm = bmesh.new()
    v_center = bm.verts.new((0.0, 0.0, 0.0))
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for r_idx in range(1, rings + 1):
        rad = radius * (r_idx / float(rings))
        ring = []
        for k in range(segments):
            th = 2.0 * math.pi * k / float(segments)
            ring.append(bm.verts.new((rad * math.cos(th), rad * math.sin(th), 0.0)))
        ring_verts.append(ring)

    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(_PRESERVE_UV_LAYER) or bm.faces.layers.int.new(_PRESERVE_UV_LAYER)

    inv_d = 0.5 / max(radius, 1e-6)
    first_ring = ring_verts[0]
    for k in range(segments):
        kn = (k + 1) % segments
        f = bm.faces.new((v_center, first_ring[k], first_ring[kn]))
        f[tag_layer] = 1
        f.smooth = True
        for loop in f.loops:
            co = loop.vert.co
            loop[uv_layer].uv = (0.5 + co.x * inv_d, 0.5 + co.y * inv_d)

    for r_idx in range(rings - 1):
        r0 = ring_verts[r_idx]
        r1 = ring_verts[r_idx + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f[tag_layer] = 1
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (0.5 + co.x * inv_d, 0.5 + co.y * inv_d)

    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_frustum(
    z0: float,
    z1: float,
    hx0: float,
    hy0: float,
    hx1: float,
    hy1: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """8-corner chamfered octagonal frustum for stone piers and tapered hoods."""
    bm = bmesh.new()

    def _ring(z: float, hx: float, hy: float) -> list[bmesh.types.BMVert]:
        ch = min(hx, hy) * 0.24
        pts = [
            (cx - hx + ch, cy - hy, z),
            (cx + hx - ch, cy - hy, z),
            (cx + hx, cy - hy + ch, z),
            (cx + hx, cy + hy - ch, z),
            (cx + hx - ch, cy + hy, z),
            (cx - hx + ch, cy + hy, z),
            (cx - hx, cy + hy - ch, z),
            (cx - hx, cy - hy + ch, z),
        ]
        return [bm.verts.new(p) for p in pts]

    bot = _ring(z0, hx0, hy0)
    top = _ring(z1, hx1, hy1)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(8):
        kn = (k + 1) % 8
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    return bm


def bm_notched_octagon_slab(
    z0: float,
    z1: float,
    outer_x: float = 1.88,
    outer_y: float = 1.88,
    chamfer: float = 0.70,
    notch_half: float = 0.48,
    notch_back_x: float = 1.34,
    notch_back_y: float = 1.34,
) -> bmesh.types.BMesh:
    """Watertight 45-deg chamfered octagonal slab with centered inspection notches on all 4 sides."""
    if not (0.0 < notch_half < outer_x - chamfer < notch_back_x < outer_x):
        raise ValueError("Invalid X dimensions for notched octagon slab")
    if not (0.0 < notch_half < outer_y - chamfer < notch_back_y < outer_y):
        raise ValueError("Invalid Y dimensions for notched octagon slab")

    ring_xy = [
        (+notch_back_x, +notch_half),
        (+outer_x, +notch_half),
        (+outer_x, +(outer_y - chamfer)),
        (+(outer_x - chamfer), +outer_y),
        (+notch_half, +outer_y),
        (+notch_half, +notch_back_y),
        (-notch_half, +notch_back_y),
        (-notch_half, +outer_y),
        (-(outer_x - chamfer), +outer_y),
        (-outer_x, +(outer_y - chamfer)),
        (-outer_x, +notch_half),
        (-notch_back_x, +notch_half),
        (-notch_back_x, -notch_half),
        (-outer_x, -notch_half),
        (-outer_x, -(outer_y - chamfer)),
        (-(outer_x - chamfer), -outer_y),
        (-notch_half, -outer_y),
        (-notch_half, -notch_back_y),
        (+notch_half, -notch_back_y),
        (+notch_half, -outer_y),
        (+(outer_x - chamfer), -outer_y),
        (+outer_x, -(outer_y - chamfer)),
        (+outer_x, -notch_half),
        (+notch_back_x, -notch_half),
    ]

    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring_xy]
    top = [bm.verts.new((x, y, z1)) for x, y in ring_xy]

    # Decompose top/bottom caps into 1 convex central octagon + 4 convex corner hexagons
    face_groups = [
        [0, 5, 6, 11, 12, 17, 18, 23],
        [0, 1, 2, 3, 4, 5],
        [6, 7, 8, 9, 10, 11],
        [12, 13, 14, 15, 16, 17],
        [18, 19, 20, 21, 22, 23],
    ]
    for grp in face_groups:
        bm.faces.new([top[i] for i in grp])
        bm.faces.new([bot[i] for i in reversed(grp)])

    n = len(ring_xy)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_chamfered_corner_pier(
    sx: float,
    sy: float,
    z0: float,
    z1: float,
    inner_xy: float = 1.06,
    outer_xy: float = 1.86,
    chamfer_sum: float = 3.03,
) -> bmesh.types.BMesh:
    """5-sided 45-degree chamfered corner pier prism for notched splitters and mergers."""
    chamfer_inner = chamfer_sum - outer_xy
    if not (inner_xy < chamfer_inner < outer_xy):
        raise ValueError(
            f"Invalid chamfer pier dimensions: inner={inner_xy}, chamfer_inner={chamfer_inner}, outer={outer_xy}"
        )
    pts_q1 = [
        (inner_xy, inner_xy),
        (outer_xy, inner_xy),
        (outer_xy, chamfer_inner),
        (chamfer_inner, outer_xy),
        (inner_xy, outer_xy),
    ]
    pts = [(sx * x, sy * y) for x, y in pts_q1]
    if sx * sy < 0.0:
        pts.reverse()

    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(pts)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_notched_junction_ucx(
    mesh_name: str,
    core_z0: float,
    core_z1: float,
    pier_z0: float,
    pier_z1: float,
) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    """Build 5 convex UCX hulls (core + 4 corner piers) keeping all 4 port/notch corridors clear."""
    core_cz = 0.5 * (core_z0 + core_z1)
    core_hz = core_z1 - core_z0
    pier_cz = 0.5 * (pier_z0 + pier_z1)
    pier_hz = pier_z1 - pier_z0
    boxes = [
        (f"UCX_{mesh_name}_01", (0.0, 0.0, core_cz), (2.56, 2.56, core_hz)),
    ]
    idx = 2
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            boxes.append((f"UCX_{mesh_name}_{idx:02d}", (sx * 1.38, sy * 1.38, pier_cz), (0.92, 0.92, pier_hz)))
            idx += 1
    return boxes


def center_xy_and_ground_z0(parts: list[bpy.types.Object]) -> None:
    """Shift parts uniformly so combined XY bounds center at (0,0) and min Z rests at 0.00m."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    dx = -0.5 * (min_x + max_x)
    dy = -0.5 * (min_y + max_y)
    dz = -min_z
    for obj in parts:
        obj.location.x += dx
        obj.location.y += dy
        obj.location.z += dz
    bpy.context.view_layer.update()


def scale_parts_uniform(parts: list[bpy.types.Object], factor: float) -> None:
    """Uniformly scale parts about world origin, apply scale, and re-center XY / ground Z=0."""
    if not parts or abs(factor - 1.0) < 1e-6:
        return
    for obj in parts:
        obj.location = obj.location * factor
        obj.scale = obj.scale * factor
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    center_xy_and_ground_z0(parts)


def bm_faceted_rock(
    center: tuple[float, float, float],
    scale_xyz: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    seed: int,
    jaggedness: float = 0.24,
) -> bmesh.types.BMesh:
    """Create a flat-bottomed faceted stone, coal, or ore clump."""
    import random

    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts:
        k = 1.0 + rng.uniform(-jaggedness, jaggedness)
        v.co.x *= k * scale_xyz[0]
        v.co.y *= k * scale_xyz[1]
        v.co.z *= k * scale_xyz[2]
        if v.co.z < -0.28 * scale_xyz[2]:
            v.co.z = -0.28 * scale_xyz[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def bm_spur_gear(
    center: tuple[float, float, float],
    outer_r: float,
    root_r: float,
    bore_r: float,
    thickness: float,
    n_teeth: int = 12,
    axis: str = "Z",
) -> bmesh.types.BMesh:
    """Create a closed manifold chamfered spur gear with trapezoidal teeth and central bore."""
    bm = bmesh.new()
    hz = thickness * 0.5
    n_outer = n_teeth * 4
    outer_bot: list[bmesh.types.BMVert] = []
    outer_top: list[bmesh.types.BMVert] = []
    inner_bot: list[bmesh.types.BMVert] = []
    inner_top: list[bmesh.types.BMVert] = []

    step = 2.0 * math.pi / float(n_teeth)
    # 4 outer angular stations per tooth: root_start, tip_start, tip_end, root_end
    for t in range(n_teeth):
        th0 = t * step
        stations = [
            (th0 + step * 0.08, root_r),
            (th0 + step * 0.20, outer_r),
            (th0 + step * 0.44, outer_r),
            (th0 + step * 0.56, root_r),
        ]
        for th, rad in stations:
            x, y = rad * math.cos(th), rad * math.sin(th)
            outer_bot.append(bm.verts.new((x, y, -hz)))
            outer_top.append(bm.verts.new((x, y, hz)))
            bx, by = bore_r * math.cos(th), bore_r * math.sin(th)
            inner_bot.append(bm.verts.new((bx, by, -hz)))
            inner_top.append(bm.verts.new((bx, by, hz)))

    for i in range(n_outer):
        inext = (i + 1) % n_outer
        bm.faces.new((outer_bot[i], outer_bot[inext], outer_top[inext], outer_top[i]))
        bm.faces.new((inner_top[i], inner_top[inext], inner_bot[inext], inner_bot[i]))
        bm.faces.new((inner_top[i], outer_top[i], outer_top[inext], inner_top[inext]))
        bm.faces.new((outer_bot[i], inner_bot[i], inner_bot[inext], outer_bot[inext]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_coil_spring(
    center: tuple[float, float, float],
    coil_r: float,
    wire_r: float,
    height: float,
    turns: float = 4.5,
    steps_per_turn: int = 16,
    wire_sides: int = 8,
    axis: str = "Z",
) -> bmesh.types.BMesh:
    """Create a closed manifold helical compression coil spring."""
    bm = bmesh.new()
    n_steps = max(int(turns * steps_per_turn), 12)
    z0 = -height * 0.5
    rings: list[list[bmesh.types.BMVert]] = []

    for i in range(n_steps + 1):
        frac = i / float(n_steps)
        th = 2.0 * math.pi * turns * frac
        cx = coil_r * math.cos(th)
        cy = coil_r * math.sin(th)
        cz = z0 + frac * height
        rad_dir = Vector((math.cos(th), math.sin(th), 0.0))
        binorm = Vector((0.0, 0.0, 1.0))
        ring = []
        for j in range(wire_sides):
            phi = 2.0 * math.pi * j / float(wire_sides)
            p = Vector((cx, cy, cz)) + rad_dir * (wire_r * math.cos(phi)) + binorm * (wire_r * math.sin(phi))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for i in range(n_steps):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(wire_sides):
            jn = (j + 1) % wire_sides
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if axis == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def sample_cubic_bezier(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    p3: tuple[float, float, float],
    steps: int = 8,
) -> list[tuple[float, float, float]]:
    """Sample a smooth cubic Bezier curve from p0 to p3 using control handles p1, p2."""
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    pts: list[tuple[float, float, float]] = []
    n = max(int(steps), 2)
    for i in range(n + 1):
        t = i / float(n)
        u = 1.0 - t
        p = (u * u * u) * v0 + (3.0 * u * u * t) * v1 + (3.0 * u * t * t) * v2 + (t * t * t) * v3
        pts.append((float(p.x), float(p.y), float(p.z)))
    return pts


def _append_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    """Append src BMesh geometry into dst and free src."""
    mesh = bpy.data.meshes.new("_tmp_append_bm")
    src.to_mesh(mesh)
    src.free()
    dst.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def bm_curved_pipe(
    points: list[tuple[float, float, float]],
    radius: float,
    segs: int = 12,
    collar_indices: list[int] | None = None,
    collar_radius_mult: float = 1.30,
    collar_len: float = 0.16,
    cap_ends: bool = True,
) -> bmesh.types.BMesh:
    """Sweep a smooth circular tube along a 3D polyline with parallel-transport frames and optional collars."""
    clean_pts: list[Vector] = []
    for pt in points:
        v = Vector(pt)
        if not clean_pts or (v - clean_pts[-1]).length > 1e-4:
            clean_pts.append(v)
    if len(clean_pts) < 2:
        raise ValueError("bm_curved_pipe requires at least 2 distinct points")

    n_pts = len(clean_pts)
    tangents: list[Vector] = []
    for i in range(n_pts):
        if i == 0:
            t = (clean_pts[1] - clean_pts[0]).normalized()
        elif i == n_pts - 1:
            t = (clean_pts[-1] - clean_pts[-2]).normalized()
        else:
            t0 = (clean_pts[i] - clean_pts[i - 1]).normalized()
            t1 = (clean_pts[i + 1] - clean_pts[i]).normalized()
            s = t0 + t1
            t = s.normalized() if s.length > 1e-4 else t1
        tangents.append(t)

    # Parallel transport frame avoiding twist flip
    t0 = tangents[0]
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    n_vec = t0.cross(ref).normalized()
    b_vec = t0.cross(n_vec).normalized()

    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i, pos in enumerate(clean_pts):
        ti = tangents[i]
        if i > 0:
            rot_q = tangents[i - 1].rotation_difference(ti)
            n_vec = (rot_q @ n_vec).normalized()
            n_vec = (n_vec - ti * n_vec.dot(ti)).normalized()
            b_vec = ti.cross(n_vec).normalized()
        ring: list[bmesh.types.BMVert] = []
        for k in range(segs):
            th = 2.0 * math.pi * k / float(segs)
            off = n_vec * (radius * math.cos(th)) + b_vec * (radius * math.sin(th))
            ring.append(bm.verts.new(pos + off))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

    if cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    if collar_indices:
        c_rad = radius * collar_radius_mult
        in_rad = radius * 0.90
        for raw_idx in collar_indices:
            idx = max(0, min(n_pts - 1, int(raw_idx)))
            pos = clean_pts[idx]
            ti = tangents[idx]
            ring_bm = bm_tube_ring((0.0, 0.0, 0.0), c_rad, in_rad, collar_len, max(segs, 10), "Z")
            rot_m = ti.to_track_quat("Z", "X").to_matrix().to_4x4()
            bmesh.ops.transform(ring_bm, matrix=Matrix.Translation(pos) @ rot_m, verts=ring_bm.verts)
            _append_bm(bm, ring_bm)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_spoked_wheel(
    center: tuple[float, float, float],
    axis: str,
    outer_r: float,
    rim_w: float,
    hub_r: float,
    spoke_count: int = 8,
    spoke_r: float = 0.055,
    segs: int = 20,
    hub_w: float | None = None,
) -> bmesh.types.BMesh:
    """Create a spoked wooden/iron heavy carriage or machine flywheel centered at `center` along `axis`."""
    bm = bmesh.new()
    tire_inner = outer_r * 0.83
    felloe_inner = outer_r * 0.72
    hw = rim_w * 1.18 if hub_w is None else hub_w

    _append_bm(bm, bm_tube_ring((0.0, 0.0, 0.0), outer_r, tire_inner, rim_w, segs, "Z"))
    _append_bm(bm, bm_tube_ring((0.0, 0.0, 0.0), tire_inner * 1.01, felloe_inner, rim_w * 0.80, segs, "Z"))
    _append_bm(bm, bm_cylinder((0.0, 0.0, 0.0), hub_r, hw, max(12, segs - 4), "Z"))
    _append_bm(bm, bm_tube_ring((0.0, 0.0, 0.0), hub_r * 1.24, hub_r * 0.75, rim_w * 0.56, max(12, segs - 4), "Z"))

    spoke_len = max((felloe_inner + 0.03) - (hub_r * 0.78), 0.05)
    mid_r = 0.5 * ((felloe_inner + 0.03) + (hub_r * 0.78))
    for k in range(spoke_count):
        th = 2.0 * math.pi * k / float(spoke_count)
        sp_bm = bm_cylinder((0.0, 0.0, 0.0), spoke_r * 1.12, spoke_len, 6, "Z", radius2=spoke_r * 0.86)
        dir_vec = Vector((math.cos(th), math.sin(th), 0.0))
        rot_m = dir_vec.to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.transform(sp_bm, matrix=Matrix.Translation(dir_vec * mid_r) @ rot_m, verts=sp_bm.verts)
        _append_bm(bm, sp_bm)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ax = axis.upper()
    if ax == "X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Y")
    elif ax == "Y":
        rot = Matrix.Rotation(math.radians(90.0), 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def bm_arched_alcove_frame(
    center: tuple[float, float, float],
    width: float,
    height: float,
    depth: float,
    wall_thick: float,
    facing_axis: str = "+Y",
    segs: int = 8,
) -> bmesh.types.BMesh:
    """Create a Romanesque arched stone/iron surround (jambs + voussoir arch + keystone + sill)."""
    bm = bmesh.new()
    arch_r_in = width * 0.5
    arch_r_out = arch_r_in + wall_thick
    spring_z = height * 0.5 - arch_r_in * 0.85
    bot_z = -height * 0.5
    jamb_h = max(spring_z - bot_z, 0.15)
    jamb_cz = 0.5 * (bot_z + spring_z)

    for sx in (-1.0, 1.0):
        _append_bm(bm, bm_box((sx * (arch_r_in + wall_thick * 0.5), 0.0, jamb_cz), (wall_thick, depth, jamb_h)))
    _append_bm(bm, bm_box((0.0, 0.0, bot_z - wall_thick * 0.35), (width + wall_thick * 2.4, depth * 1.18, wall_thick * 0.72)))

    hy = depth * 0.52
    for i in range(segs):
        a0 = math.pi * (i / float(segs))
        a1 = math.pi * ((i + 1) / float(segs))
        v_bm = bmesh.new()
        pts_front = [
            (arch_r_in * math.cos(a0), -hy, spring_z + arch_r_in * math.sin(a0)),
            (arch_r_out * math.cos(a0), -hy, spring_z + arch_r_out * math.sin(a0)),
            (arch_r_out * math.cos(a1), -hy, spring_z + arch_r_out * math.sin(a1)),
            (arch_r_in * math.cos(a1), -hy, spring_z + arch_r_in * math.sin(a1)),
        ]
        pts_back = [(x, hy, z) for x, _, z in pts_front]
        vf = [v_bm.verts.new(p) for p in pts_front]
        vb = [v_bm.verts.new(p) for p in pts_back]
        v_bm.faces.new(vf)
        v_bm.faces.new(list(reversed(vb)))
        for k in range(4):
            kn = (k + 1) % 4
            v_bm.faces.new((vf[k], vb[k], vb[kn], vf[kn]))
        _append_bm(bm, v_bm)

    _append_bm(bm, bm_box((0.0, 0.0, spring_z + arch_r_in + wall_thick * 0.58), (wall_thick * 1.15, depth * 1.24, wall_thick * 1.32)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    fa = facing_axis.strip().upper()
    if fa in ("+X", "X"):
        rot = Matrix.Rotation(math.radians(-90.0), 4, "Z")
    elif fa == "-X":
        rot = Matrix.Rotation(math.radians(90.0), 4, "Z")
    elif fa == "-Y":
        rot = Matrix.Rotation(math.radians(180.0), 4, "Z")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot, verts=bm.verts)
    return bm


def add_handwheel_valve(
    parts: list[bpy.types.Object],
    prefix: str,
    pos: tuple[float, float, float],
    axis: str,
    radius: float,
    mat_wheel: bpy.types.Material,
    mat_stem: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Append a compact 4-spoke brass/iron valve wheel, stem, and gland bonnet."""
    ax = axis.strip("+-").upper()
    sgn = -1.0 if axis.startswith("-") else 1.0
    stem_len = radius * 1.05
    d = [0.0, 0.0, 0.0]
    idx = {"X": 0, "Y": 1, "Z": 2}[ax]
    d[idx] = sgn

    stem_c = (pos[0] - d[0] * stem_len * 0.5, pos[1] - d[1] * stem_len * 0.5, pos[2] - d[2] * stem_len * 0.5)
    parts.append(create_part(f"{prefix}_Stem", bm_cylinder(stem_c, radius * 0.22, stem_len, 8, ax), mat_stem, col, bevel_width=0.0, smooth=True))
    parts.append(create_part(f"{prefix}_Bonnet", bm_cylinder(pos, radius * 0.34, radius * 0.26, 8, ax), mat_stem, col, bevel_width=0.0, smooth=True))
    parts.append(create_part(f"{prefix}_Rim", bm_tube_ring(pos, radius, radius * 0.76, radius * 0.24, 12, ax), mat_wheel, col, bevel_width=0.0, smooth=True))
    if ax == "Z":
        sp_dims = ((radius * 1.72, radius * 0.16, radius * 0.16), (radius * 0.16, radius * 1.72, radius * 0.16))
    elif ax == "Y":
        sp_dims = ((radius * 1.72, radius * 0.16, radius * 0.16), (radius * 0.16, radius * 0.16, radius * 1.72))
    else:
        sp_dims = ((radius * 0.16, radius * 1.72, radius * 0.16), (radius * 0.16, radius * 0.16, radius * 1.72))
    parts.append(create_part(f"{prefix}_SpokeA", bm_box(pos, sp_dims[0]), mat_wheel, col, bevel_width=0.0, smooth=False))
    parts.append(create_part(f"{prefix}_SpokeB", bm_box(pos, sp_dims[1]), mat_wheel, col, bevel_width=0.0, smooth=False))


def add_pressure_gauge(
    parts: list[bpy.types.Object],
    prefix: str,
    pos: tuple[float, float, float],
    normal: str,
    radius: float,
    mat_bezel: bpy.types.Material,
    mat_face: bpy.types.Material,
    mat_needle: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Append a brass dial pressure gauge facing along `normal` (+X/-X/+Y/-Y/+Z/-Z)."""
    ax = normal.strip("+-").upper()
    sgn = -1.0 if normal.startswith("-") else 1.0
    idx = {"X": 0, "Y": 1, "Z": 2}[ax]

    def _off(dist: float) -> tuple[float, float, float]:
        p = [pos[0], pos[1], pos[2]]
        p[idx] += sgn * dist
        return (p[0], p[1], p[2])

    parts.append(create_part(f"{prefix}_Case", bm_cylinder(_off(-radius * 0.18), radius * 1.04, radius * 0.42, 12, ax), mat_bezel, col, bevel_width=0.0, smooth=True))
    parts.append(create_part(f"{prefix}_Bezel", bm_tube_ring(_off(radius * 0.04), radius * 1.08, radius * 0.80, radius * 0.16, 12, ax), mat_bezel, col, bevel_width=0.0, smooth=True))
    parts.append(create_part(f"{prefix}_Face", bm_cylinder(_off(radius * 0.02), radius * 0.82, radius * 0.08, 12, ax), mat_face, col, bevel_width=0.0, smooth=False))
    needle_pos = _off(radius * 0.08)
    if ax == "Z":
        n_rot = (0.0, 0.0, 35.0)
        n_sz = (radius * 0.82, radius * 0.10, radius * 0.06)
    elif ax == "Y":
        n_rot = (0.0, 35.0, 0.0)
        n_sz = (radius * 0.82, radius * 0.06, radius * 0.10)
    else:
        n_rot = (35.0, 0.0, 0.0)
        n_sz = (radius * 0.06, radius * 0.82, radius * 0.10)
    parts.append(create_part(f"{prefix}_Needle", bm_box(needle_pos, n_sz, n_rot), mat_needle, col, bevel_width=0.0, smooth=False))


def bm_sheared_rail(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    thickness: float = 0.14,
    height: float = 1.04,
) -> bmesh.types.BMesh:
    """Create a strictly convex 8-vertex sheared prism along a flat or sloped railing segment."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy = x1 - x0, y1 - y0
    h_len = math.hypot(dx, dy)
    if h_len < 1e-5:
        return bm_box((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1) + 0.5 * height), (thickness, thickness, height))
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
    for idx in range(4):
        nxt = (idx + 1) % 4
        bm.faces.new((bot[idx], bot[nxt], top[nxt], top[idx]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def add_catwalk_railing(
    parts: list[bpy.types.Object],
    prefix: str,
    waypoints: list[tuple[float, float, float]],
    mat_iron: bpy.types.Material,
    col: bpy.types.Collection,
    height: float = 0.98,
    mid_rail: bool = True,
    closed: bool = True,
    post_w: float = 0.09,
    rail_w: float = 0.075,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
    ucx_mesh_name: str | None = None,
) -> None:
    """Append continuous wrought-iron catwalk stanchion posts and top/mid handrails along waypoints,
    plus optional per-segment convex UCX collision prisms when ucx_out & ucx_mesh_name are provided."""
    if len(waypoints) < 2:
        return
    # Combined single BMesh keeps part count & draw/join overhead minimal
    bm = bmesh.new()
    for x, y, z in waypoints:
        _append_bm(bm, bm_box((x, y, z + height * 0.5), (post_w, post_w, height)))
    n_seg = len(waypoints) if closed else len(waypoints) - 1
    clean_tag = "".join(ch for ch in prefix if ch.isalnum())
    ucx_thick = max(post_w + 0.05, 0.14)
    ucx_height = height + 0.06
    for i in range(n_seg):
        p0 = waypoints[i]
        p1 = waypoints[(i + 1) % len(waypoints)]
        if (Vector(p1) - Vector(p0)).length < 0.05:
            continue
        _append_bm(bm, bm_beam((p0[0], p0[1], p0[2] + height), (p1[0], p1[1], p1[2] + height), rail_w, rail_w))
        if mid_rail:
            _append_bm(bm, bm_beam((p0[0], p0[1], p0[2] + height * 0.52), (p1[0], p1[1], p1[2] + height * 0.52), rail_w * 0.78, rail_w * 0.78))
        if ucx_out is not None and ucx_mesh_name:
            ucx_out.append((f"UCX_{ucx_mesh_name}_{clean_tag}{i:02d}", bm_sheared_rail(p0, p1, thickness=ucx_thick, height=ucx_height)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(create_part(prefix, bm, mat_iron, col, bevel_width=0.0, smooth=False))


def add_riveted_iron_strap(
    parts: list[bpy.types.Object],
    prefix: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_iron: bpy.types.Material,
    col: bpy.types.Collection,
    rivet_count: int = 3,
    rivet_axis: str = "X",
    rivet_face: str = "+Y",
    bevel: float = 0.008,
) -> None:
    """Append a chamfered forged-iron strap band with subtle dome rivet bosses."""
    parts.append(create_part(f"{prefix}_Band", bm_box(center, size), mat_iron, col, bevel))
    if rivet_count <= 0:
        return

    axis_idx = {"X": 0, "Y": 1, "Z": 2}[rivet_axis.upper()]
    sign = 1.0 if rivet_face.startswith("+") else -1.0
    face_char = rivet_face[-1].upper()
    face_idx = {"X": 0, "Y": 1, "Z": 2}[face_char]

    span = max(size[axis_idx] * 0.72, 0.05)
    rivet_r = max(min(size[0], size[1], size[2]) * 0.42, 0.014)
    rivet_r = min(rivet_r, 0.032)
    rivet_d = rivet_r * 0.72

    for k in range(rivet_count):
        frac = 0.0 if rivet_count == 1 else (k / float(rivet_count - 1) - 0.5)
        pos = [center[0], center[1], center[2]]
        pos[axis_idx] += frac * span
        pos[face_idx] += sign * (size[face_idx] * 0.5 + rivet_d * 0.25)
        parts.append(
            create_part(
                f"{prefix}_Rivet_{k}",
                bm_cylinder((pos[0], pos[1], pos[2]), rivet_r, rivet_d, segments=8, axis=face_char, radius2=rivet_r * 0.72),
                mat_iron,
                col,
                0.003,
            )
        )


def add_mullioned_window(
    parts: list[bpy.types.Object],
    prefix: str,
    center: tuple[float, float, float],
    width: float,
    height: float,
    depth: float,
    normal_axis: str,
    mat_oak: bpy.types.Material,
    mat_iron: bpy.types.Material,
    mat_glow: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Append a recessed ember-lit medieval timber casement window with sill, lintel, jambs & mullions."""
    ax = normal_axis.strip("+-").upper()
    sgn = 1.0 if not normal_axis.startswith("-") else -1.0
    cx, cy, cz = center
    frame_t = min(width, height) * 0.14
    frame_t = max(0.06, min(frame_t, 0.12))

    if ax == "Y":
        parts.append(create_part(f"{prefix}_Pane", bm_box((cx, cy, cz), (width, depth * 0.45, height)), mat_glow, col, 0.005))
        parts.append(create_part(f"{prefix}_Lintel", bm_box((cx, cy + sgn * 0.02, cz + height * 0.5 + frame_t * 0.45), (width + frame_t * 2.2, depth * 1.25, frame_t * 1.1)), mat_oak, col, 0.012))
        parts.append(create_part(f"{prefix}_Sill", bm_box((cx, cy + sgn * 0.03, cz - height * 0.5 - frame_t * 0.45), (width + frame_t * 2.5, depth * 1.45, frame_t)), mat_oak, col, 0.012))
        for sx in (-1.0, 1.0):
            parts.append(create_part(f"{prefix}_Jamb_{sx}", bm_box((cx + sx * (width * 0.5 + frame_t * 0.4), cy + sgn * 0.01, cz), (frame_t, depth * 1.1, height)), mat_oak, col, 0.01))
        parts.append(create_part(f"{prefix}_MulV", bm_box((cx, cy + sgn * 0.018, cz), (frame_t * 0.42, depth * 0.7, height)), mat_iron, col, 0.005))
        parts.append(create_part(f"{prefix}_MulH", bm_box((cx, cy + sgn * 0.018, cz), (width, depth * 0.7, frame_t * 0.42)), mat_iron, col, 0.005))
    else:
        parts.append(create_part(f"{prefix}_Pane", bm_box((cx, cy, cz), (depth * 0.45, width, height)), mat_glow, col, 0.005))
        parts.append(create_part(f"{prefix}_Lintel", bm_box((cx + sgn * 0.02, cy, cz + height * 0.5 + frame_t * 0.45), (depth * 1.25, width + frame_t * 2.2, frame_t * 1.1)), mat_oak, col, 0.012))
        parts.append(create_part(f"{prefix}_Sill", bm_box((cx + sgn * 0.03, cy, cz - height * 0.5 - frame_t * 0.45), (depth * 1.45, width + frame_t * 2.5, frame_t)), mat_oak, col, 0.012))
        for sy in (-1.0, 1.0):
            parts.append(create_part(f"{prefix}_Jamb_{sy}", bm_box((cx + sgn * 0.01, cy + sy * (width * 0.5 + frame_t * 0.4), cz), (depth * 1.1, frame_t, height)), mat_oak, col, 0.01))
        parts.append(create_part(f"{prefix}_MulV", bm_box((cx + sgn * 0.018, cy, cz), (depth * 0.7, frame_t * 0.42, height)), mat_iron, col, 0.005))
        parts.append(create_part(f"{prefix}_MulH", bm_box((cx + sgn * 0.018, cy, cz), (depth * 0.7, width, frame_t * 0.42)), mat_iron, col, 0.005))


def add_port_void_plane(
    parts: list[bpy.types.Object],
    name: str,
    center: tuple[float, float, float],
    width: float,
    height: float,
    normal_axis: str,
    col: bpy.types.Collection,
    thickness: float = 0.06,
    mat_void: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Append a recessed matte-black conveyor port void plane (M_FF_PortVoid)
    inside a machine's input/output hood so belt items cleanly enter/exit darkness."""
    mat = mat_void or bpy.data.materials.get("M_FF_PortVoid")
    if mat is None:
        bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS["M_FF_PortVoid"]
        mat = toolkit._build_pbr_material_from_paths("M_FF_PortVoid", bc, nx, orm)
    ax = normal_axis.strip("+-").upper()
    size = (thickness, width, height) if ax == "X" else (width, thickness, height)
    obj = create_part(name, bm_box(center, size), mat, col, bevel_width=0.0, smooth=False)
    parts.append(obj)
    return obj


def add_pipe_port_void_disc(
    parts: list[bpy.types.Object],
    name: str,
    center: tuple[float, float, float],
    radius: float,
    normal_axis: str,
    col: bpy.types.Collection,
    thickness: float = 0.04,
    segments: int = 20,
    mat_void: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Append a recessed matte-black circular void disc (M_FF_PortVoid) inside
    a flanged pipe input/output port so pipes terminate into dark interior shadow."""
    mat = mat_void or bpy.data.materials.get("M_FF_PortVoid")
    if mat is None:
        bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS["M_FF_PortVoid"]
        mat = toolkit._build_pbr_material_from_paths("M_FF_PortVoid", bc, nx, orm)
    ax = normal_axis.strip("+-").upper()
    obj = create_part(name, bm_cylinder(center, radius, thickness, segments, ax), mat, col, bevel_width=0.0, smooth=False)
    parts.append(obj)
    return obj


def _resolve_port_void_mat(mat_void: bpy.types.Material | None) -> bpy.types.Material:
    mat = mat_void or bpy.data.materials.get("M_FF_PortVoid")
    if mat is None:
        bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS["M_FF_PortVoid"]
        mat = toolkit._build_pbr_material_from_paths("M_FF_PortVoid", bc, nx, orm)
    return mat


def add_lift_bottom_eye_slot_collar(
    parts: list[bpy.types.Object],
    prefix: str,
    col: bpy.types.Collection,
    mat_lintel: bpy.types.Material,
    mat_wall: bpy.types.Material,
    mat_inner: bpy.types.Material,
    mat_rim: bpy.types.Material,
    mat_void: bpy.types.Material | None = None,
    *,
    x_back_outer: float = -0.44,
    z_mouth_top: float = 1.14,
    outer_y: float = 1.03,
    bevel_segments: int = 1,
) -> None:
    """Build a 40 cm deep framed vertical eye-slot throat above a conveyor lift's
    Bottom front mouth so shelves and items emerge from recessed dark shadow rather
    than clipping through a solid flat top cover."""
    void_m = _resolve_port_void_mat(mat_void)
    inner_y = outer_y - 0.14

    # Front mouth lintel stopping cleanly at X=+0.76 (12 cm clear of moving shelf)
    parts.append(
        create_part(
            f"{prefix}_PortLintel",
            bm_box((0.92, 0.0, z_mouth_top + 0.08), (0.32, 2.18, 0.16)),
            mat_lintel,
            col,
            bevel_width=0.012,
            bevel_segments=bevel_segments,
        )
    )
    # Recessed matte-black eye-slot floor (Z_bot = z_mouth_top + 0.06 > z_mouth_top -> no light leak)
    parts.append(
        create_part(
            f"{prefix}_EyeSlotVoid",
            bm_box((0.0, 0.0, z_mouth_top + 0.10), (1.58, inner_y * 2.0, 0.08)),
            void_m,
            col,
            bevel_width=0.0,
            smooth=False,
        )
    )
    # Front coaming wall tucked cleanly between outer side walls (zero coplanar outer faces)
    parts.append(
        create_part(
            f"{prefix}_SlotFrontWall",
            bm_box((0.90, 0.0, z_mouth_top + 0.30), (0.26, inner_y * 2.0, 0.28)),
            mat_wall,
            col,
            bevel_width=0.014,
            bevel_segments=bevel_segments,
        )
    )
    # Proud beveled front rim lip framing the front edge of the eye slot
    parts.append(
        create_part(
            f"{prefix}_SlotRimFront",
            bm_box((0.91, 0.0, z_mouth_top + 0.49), (0.34, 2.16, 0.10)),
            mat_rim,
            col,
            bevel_width=0.012,
            bevel_segments=bevel_segments,
        )
    )

    sx_bridge = 0.76 - x_back_outer
    cx_bridge = 0.5 * (x_back_outer + 0.76)
    sx_outer = 1.04 - x_back_outer
    cx_outer = 0.5 * (x_back_outer + 1.04)
    sx_rim_ext = -0.36 - x_back_outer
    cx_rim_ext = 0.5 * (x_back_outer - 0.36)
    sy_inner_cheek = inner_y - 0.76
    cy_inner_cheek = 0.5 * (0.76 + inner_y)
    sy_rim_ext = 1.08 - inner_y
    cy_rim_ext = 0.5 * (inner_y + 1.08)

    for sy in (-1.0, 1.0):
        tag = f"{sy:+.0f}"
        parts.append(
            create_part(
                f"{prefix}_SlotSideBridge_{tag}",
                bm_box((cx_bridge, sy * (inner_y + 0.07), z_mouth_top + 0.08), (sx_bridge, 0.14, 0.16)),
                mat_wall,
                col,
                bevel_width=0.014,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotOuterSide_{tag}",
                bm_box((cx_outer, sy * (inner_y + 0.07), z_mouth_top + 0.30), (sx_outer, 0.14, 0.28)),
                mat_wall,
                col,
                bevel_width=0.014,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotInnerCheek_{tag}",
                bm_box((0.205, sy * cy_inner_cheek, z_mouth_top + 0.29), (1.13, sy_inner_cheek, 0.30)),
                mat_inner,
                col,
                bevel_width=0.008,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotRimSide_{tag}",
                bm_box((0.19, sy * 0.91, z_mouth_top + 0.49), (1.10, 0.34, 0.10)),
                mat_rim,
                col,
                bevel_width=0.012,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotRimOuterExt_{tag}",
                bm_box((cx_rim_ext, sy * cy_rim_ext, z_mouth_top + 0.49), (sx_rim_ext, sy_rim_ext, 0.10)),
                mat_rim,
                col,
                bevel_width=0.012,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotCleat_{tag}",
                bm_box((0.77, sy * 0.42, z_mouth_top + 0.49), (0.08, 0.12, 0.12)),
                mat_lintel,
                col,
                bevel_width=0.005,
                bevel_segments=bevel_segments,
            )
        )


def add_lift_top_eye_slot_collar(
    parts: list[bpy.types.Object],
    prefix: str,
    col: bpy.types.Collection,
    mat_sill: bpy.types.Material,
    mat_wall: bpy.types.Material,
    mat_inner: bpy.types.Material,
    mat_rim: bpy.types.Material,
    mat_floor: bpy.types.Material,
    mat_void: bpy.types.Material | None = None,
    *,
    x_back_outer: float = -0.44,
    z_mouth_bot: float = 0.02,
    z_cheek_bot: float | None = None,
    outer_y: float = 1.03,
    bevel_segments: int = 1,
) -> None:
    """Build a 40 cm deep framed vertical eye-slot throat beneath a conveyor lift's
    Top front mouth so ascending shelves and items enter recessed dark shadow cleanly
    while keeping the front mouth floor solid and covering the Bellow lower edge."""
    void_m = _resolve_port_void_mat(mat_void)
    inner_y = outer_y - 0.14
    z_bridge_top = z_cheek_bot if z_cheek_bot is not None else z_mouth_bot

    # Front port sill bar stopping cleanly at X=+0.76 (12 cm clear of moving shelf)
    parts.append(
        create_part(
            f"{prefix}_PortSillFront",
            bm_box((0.92, 0.0, z_mouth_bot - 0.09), (0.32, 2.18, 0.18)),
            mat_sill,
            col,
            bevel_width=0.010,
            bevel_segments=bevel_segments,
        )
    )
    # Solid interior floor for the Top front conveyor mouth (Z in [z_mouth_bot - 0.06, z_mouth_bot])
    parts.append(
        create_part(
            f"{prefix}_MouthFloor",
            bm_box((-0.01, 0.0, z_mouth_bot - 0.03), (1.56, inner_y * 2.0, 0.06)),
            mat_floor,
            col,
            bevel_width=0.006,
            bevel_segments=bevel_segments,
        )
    )
    # Recessed matte-black eye-slot ceiling (separated by 2 cm below MouthFloor -> zero coplanar faces)
    parts.append(
        create_part(
            f"{prefix}_EyeSlotVoid",
            bm_box((0.0, 0.0, z_mouth_bot - 0.12), (1.58, inner_y * 2.0, 0.08)),
            void_m,
            col,
            bevel_width=0.0,
            smooth=False,
        )
    )
    # Front coaming wall tucked cleanly between outer side walls
    parts.append(
        create_part(
            f"{prefix}_SlotFrontWall",
            bm_box((0.90, 0.0, z_mouth_bot - 0.32), (0.26, inner_y * 2.0, 0.28)),
            mat_wall,
            col,
            bevel_width=0.014,
            bevel_segments=bevel_segments,
        )
    )
    # Proud beveled lower front rim lip
    parts.append(
        create_part(
            f"{prefix}_SlotRimFront",
            bm_box((0.91, 0.0, z_mouth_bot - 0.51), (0.34, 2.16, 0.10)),
            mat_rim,
            col,
            bevel_width=0.012,
            bevel_segments=bevel_segments,
        )
    )

    sx_bridge = 0.76 - x_back_outer
    cx_bridge = 0.5 * (x_back_outer + 0.76)
    sz_bridge = z_bridge_top - (z_mouth_bot - 0.18)
    cz_bridge = 0.5 * (z_bridge_top + (z_mouth_bot - 0.18))
    sx_outer = 1.04 - x_back_outer
    cx_outer = 0.5 * (x_back_outer + 1.04)
    sx_rim_ext = -0.36 - x_back_outer
    cx_rim_ext = 0.5 * (x_back_outer - 0.36)
    sy_inner_cheek = inner_y - 0.76
    cy_inner_cheek = 0.5 * (0.76 + inner_y)
    sy_rim_ext = 1.08 - inner_y
    cy_rim_ext = 0.5 * (inner_y + 1.08)

    for sy in (-1.0, 1.0):
        tag = f"{sy:+.0f}"
        parts.append(
            create_part(
                f"{prefix}_SlotSideBridge_{tag}",
                bm_box((cx_bridge, sy * (inner_y + 0.07), cz_bridge), (sx_bridge, 0.14, sz_bridge)),
                mat_wall,
                col,
                bevel_width=0.014,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotOuterSide_{tag}",
                bm_box((cx_outer, sy * (inner_y + 0.07), z_mouth_bot - 0.32), (sx_outer, 0.14, 0.28)),
                mat_wall,
                col,
                bevel_width=0.014,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotInnerCheek_{tag}",
                bm_box((0.205, sy * cy_inner_cheek, z_mouth_bot - 0.31), (1.13, sy_inner_cheek, 0.30)),
                mat_inner,
                col,
                bevel_width=0.008,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotRimSide_{tag}",
                bm_box((0.19, sy * 0.91, z_mouth_bot - 0.51), (1.10, 0.34, 0.10)),
                mat_rim,
                col,
                bevel_width=0.012,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotRimOuterExt_{tag}",
                bm_box((cx_rim_ext, sy * cy_rim_ext, z_mouth_bot - 0.51), (sx_rim_ext, sy_rim_ext, 0.10)),
                mat_rim,
                col,
                bevel_width=0.012,
                bevel_segments=bevel_segments,
            )
        )
        parts.append(
            create_part(
                f"{prefix}_SlotCleat_{tag}",
                bm_box((0.77, sy * 0.42, z_mouth_bot - 0.51), (0.08, 0.12, 0.12)),
                mat_sill,
                col,
                bevel_width=0.005,
                bevel_segments=bevel_segments,
            )
        )


def add_lift_hollow_bellow_collar(
    parts: list[bpy.types.Object],
    prefix: str,
    col: bpy.types.Collection,
    mat_collar: bpy.types.Material,
    *,
    x_center: float = 0.50,
    x_thick: float = 0.18,
    outer_y: float = 1.00,
    inner_y: float = 0.82,
    z_bot: float = -0.41,
    z_top: float = 1.51,
    inner_z_bot: float = -0.19,
    inner_z_top: float = 1.29,
    bevel_width: float = 0.012,
    bevel_segments: int = 1,
) -> None:
    """Build a hollow 4-sided perimeter collar ring around a conveyor lift bellow
    so the interior tunnel bore (|Y| <= 0.80, Z in [-0.18, +1.28]) remains 100% open
    through like vanilla ConveyorLift_Connector."""
    parts.append(
        create_part(
            f"{prefix}_CollarTop",
            bm_box((x_center, 0.0, 0.5 * (inner_z_top + z_top)), (x_thick, outer_y * 2.0, z_top - inner_z_top)),
            mat_collar,
            col,
            bevel_width=bevel_width,
            bevel_segments=bevel_segments,
        )
    )
    parts.append(
        create_part(
            f"{prefix}_CollarBot",
            bm_box((x_center, 0.0, 0.5 * (z_bot + inner_z_bot)), (x_thick, outer_y * 2.0, inner_z_bot - z_bot)),
            mat_collar,
            col,
            bevel_width=bevel_width,
            bevel_segments=bevel_segments,
        )
    )
    side_y_thick = outer_y - inner_y
    side_y_mid = 0.5 * (inner_y + outer_y)
    side_z_span = inner_z_top - inner_z_bot
    side_z_mid = 0.5 * (inner_z_bot + inner_z_top)
    for sy in (-1.0, 1.0):
        parts.append(
            create_part(
                f"{prefix}_CollarSide_{sy:+.0f}",
                bm_box((x_center, sy * side_y_mid, side_z_mid), (x_thick, side_y_thick, side_z_span)),
                mat_collar,
                col,
                bevel_width=bevel_width,
                bevel_segments=bevel_segments,
            )
        )


def add_gable_roof_details(
    parts: list[bpy.types.Object],
    prefix: str,
    center_xy: tuple[float, float],
    eave_z: float,
    ridge_z: float,
    span_w: float,
    length_l: float,
    ridge_axis: str,
    mat_oak: bpy.types.Material,
    mat_iron: bpy.types.Material,
    col: bpy.types.Collection,
    n_rafters: int = 5,
    beam_t: float = 0.12,
) -> None:
    """Append structural ridge beam, sloped bargeboards at both gable ends, and exposed underside rafters."""
    cx, cy = center_xy
    half_span = span_w * 0.5
    half_len = length_l * 0.5
    is_y = ridge_axis.upper() == "Y"

    # 1. Heavy Timber Ridge Beam + Iron Finial Caps
    if is_y:
        parts.append(create_part(f"{prefix}_Ridge", bm_box((cx, cy, ridge_z), (beam_t * 1.2, length_l + 0.14, beam_t * 1.3)), mat_oak, col, 0.012))
    else:
        parts.append(create_part(f"{prefix}_Ridge", bm_box((cx, cy, ridge_z), (length_l + 0.14, beam_t * 1.2, beam_t * 1.3)), mat_oak, col, 0.012))

    # 2. Sloped Bargeboards at both ends & underside rafter beams
    rafter_xs = [0.0] if n_rafters <= 1 else [(-0.46 + 0.92 * k / float(n_rafters - 1)) * length_l for k in range(n_rafters)]
    for idx, off in enumerate(rafter_xs):
        is_end = idx in (0, len(rafter_xs) - 1)
        bw = beam_t * (1.05 if is_end else 0.78)
        z_drop = 0.0 if is_end else -0.05
        for side in (-1.0, 1.0):
            if is_y:
                p_eave = (cx + side * half_span, cy + off, eave_z + z_drop)
                p_peak = (cx, cy + off, ridge_z + z_drop)
            else:
                p_eave = (cx + off, cy + side * half_span, eave_z + z_drop)
                p_peak = (cx + off, cy, ridge_z + z_drop)
            parts.append(create_part(f"{prefix}_Rafter_{idx}_{side}", bm_beam(p_eave, p_peak, bw, bw * 0.95), mat_oak, col, 0.008))

    # End iron collar brackets tying gable peak bargeboards together
    for end_s in (-1.0, 1.0):
        ex, ey = (cx, cy + end_s * (half_len - 0.02)) if is_y else (cx + end_s * (half_len - 0.02), cy)
        parts.append(create_part(f"{prefix}_PeakClamp_{end_s}", bm_box((ex, ey, ridge_z - 0.02), (beam_t * 1.4, beam_t * 1.4, beam_t * 1.6)), mat_iron, col, 0.008))


def apply_box_uv(mesh: bpy.types.Mesh, texels_per_meter: float = 0.42, strip_tag: bool = True) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    preserve_layer = bm.faces.layers.int.get(_PRESERVE_UV_LAYER)
    for face in bm.faces:
        if preserve_layer is not None and face[preserve_layer] == 1:
            continue
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * texels_per_meter, co.y * texels_per_meter
            elif ax >= ay and ax >= az:
                u, v = co.y * texels_per_meter, co.z * texels_per_meter
            else:
                u, v = co.x * texels_per_meter, co.z * texels_per_meter
            loop[uv_layer].uv = (u, v)
    if strip_tag and preserve_layer is not None:
        bm.faces.layers.int.remove(preserve_layer)
    bm.to_mesh(mesh)
    bm.free()


def apply_weighted_normals(obj: bpy.types.Object) -> None:
    """Bake face-area-weighted split vertex normals preserving sharp crease edges."""
    if obj.type != "MESH" or len(obj.data.polygons) == 0:
        return
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="FF_WeightedNormal", type="WEIGHTED_NORMAL")
    mod.keep_sharp = True
    mod.weight = 50
    bpy.ops.object.modifier_apply(modifier=mod.name)


def add_socket_empties(
    export_col: bpy.types.Collection,
    sockets: list[tuple[str, tuple[float, float, float]]],
) -> None:
    """Add SOCKET_* Empty objects into Export_Model for UE5 Interchange socket import."""
    for sname, sloc in sockets:
        empty = bpy.data.objects.new(f"SOCKET_{sname}", None)
        empty.empty_display_type = "PLAIN_AXES"
        empty.empty_display_size = 0.25
        empty.location = Vector(sloc)
        empty.hide_render = True
        toolkit._link_exclusively(empty, export_col)


def render_qa_sheet(
    blend_path: Path,
    qa_out: Path,
    cam_loc: Vector,
    target: Vector,
    cam_lens: float = 45.0,
    samples: int = 32,
) -> None:
    """Render Hero 3/4 + Opposite Rear 3/4 + Close-Up Detail into a 1536x512 QA inspection strip."""
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is None:
        return

    rig_col = toolkit._get_or_create_collection("Studio_Icon_Rig")
    qa_cam_data = cam.data.copy()
    qa_cam = bpy.data.objects.new("QA_Temp_Camera", qa_cam_data)
    toolkit._link_exclusively(qa_cam, rig_col)
    scene.camera = qa_cam

    orig_samples = scene.cycles.samples
    orig_res_x, orig_res_y = scene.render.resolution_x, scene.render.resolution_y
    orig_trans = scene.render.film_transparent

    scene.cycles.samples = samples
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False  # Dark studio floor/sky helps silhouette contrast

    world = scene.world
    orig_links = []
    added_nodes = []
    if world and world.use_nodes:
        nt = world.node_tree
        bg = nt.nodes.get("Background")
        out_w = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        if bg is not None:
            bg.inputs["Strength"].default_value = 0.95
        if bg is not None and out_w is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            cam_bg = nt.nodes.new("ShaderNodeBackground")
            cam_bg.inputs["Color"].default_value = (0.045, 0.050, 0.058, 1.0)
            cam_bg.inputs["Strength"].default_value = 1.0
            mix_s = nt.nodes.new("ShaderNodeMixShader")
            for lk in list(out_w.inputs["Surface"].links):
                orig_links.append((lk.from_socket, lk.to_socket))
                nt.links.remove(lk)
            nt.links.new(lp.outputs["Is Camera Ray"], mix_s.inputs["Fac"])
            nt.links.new(bg.outputs["Background"], mix_s.inputs[1])
            nt.links.new(cam_bg.outputs["Background"], mix_s.inputs[2])
            nt.links.new(mix_s.outputs["Shader"], out_w.inputs["Surface"])
            added_nodes = [lp, cam_bg, mix_s]

    offset = cam_loc - target
    rot_rear = Matrix.Rotation(math.radians(150.0), 3, "Z") @ offset
    rot_close = Matrix.Rotation(math.radians(-22.0), 3, "Z") @ (offset * 0.56)

    views = [
        ("hero", cam_loc, target, cam_lens),
        ("rear", target + rot_rear, target, cam_lens),
        ("detail", target + rot_close, target + Vector((0.0, 0.0, offset.z * 0.04)), min(cam_lens + 8.0, 62.0)),
    ]

    qa_out.parent.mkdir(parents=True, exist_ok=True)
    panels: list[np.ndarray] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for vname, loc, tgt, lens in views:
            p_path = Path(tmpdir) / f"{vname}.png"
            qa_cam.location = loc
            qa_cam.data.lens = lens
            toolkit._point_at(qa_cam, tgt)
            scene.render.filepath = str(p_path)
            bpy.ops.render.render(write_still=True)

            img = bpy.data.images.load(str(p_path), check_existing=False)
            px = np.array(img.pixels[:], dtype=np.float32).reshape((512, 512, 4))
            # Flip vertically because Blender Image.pixels is bottom-up
            px = px[::-1, :, :]
            panels.append(px)
            bpy.data.images.remove(img)

    # Restore studio defaults and remove temporary QA camera/world nodes
    if world and world.use_nodes and added_nodes:
        nt = world.node_tree
        for n in added_nodes:
            nt.nodes.remove(n)
        for src_s, dst_s in orig_links:
            nt.links.new(src_s, dst_s)
    scene.camera = cam
    scene.cycles.samples = orig_samples
    scene.render.resolution_x = orig_res_x
    scene.render.resolution_y = orig_res_y
    scene.render.film_transparent = orig_trans
    bpy.data.objects.remove(qa_cam, do_unlink=True)
    bpy.data.cameras.remove(qa_cam_data)

    # Stitch 3 panels with crisp 4px neutral slate dividers -> save as 1536x512 RGBA PNG
    divider = np.full((512, 4, 4), (0.16, 0.17, 0.19, 1.0), dtype=np.float32)
    strip = np.concatenate([panels[0], divider, panels[1], divider, panels[2]], axis=1)
    h, w, _ = strip.shape
    out_img = bpy.data.images.new("QA_Strip", width=w, height=h, alpha=True)
    out_img.pixels[:] = strip[::-1, :, :].ravel().tolist()
    out_img.filepath_raw = str(qa_out)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[OK] Rendered QA 3-view sheet -> {qa_out}")


def finalize_and_export_hero(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    blend_out: Path,
    fbx_out: Path,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    cam_lens: float = 45.0,
    texels_per_meter: float = 0.42,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    qa_out: Path | None = None,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> None:
    """Join parts, preserve beam UVs, weight normals, attach UCX/sockets, export FBX, and render icons + QA."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    apply_box_uv(hero.data, texels_per_meter=texels_per_meter, strip_tag=True)
    apply_weighted_normals(hero)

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
        ucx = create_part(ucx_name, bm_box(center, size), mat_ucx, export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    if ucx_bmeshes:
        prefix = f"UCX_{mesh_name}_"
        for ucx_name, ucx_bm in ucx_bmeshes:
            if not ucx_name.startswith(prefix) or "_" in ucx_name[len(prefix):]:
                raise ValueError(
                    f"Invalid UCX name '{ucx_name}' for '{mesh_name}': must match '{prefix}<AlnumToken>' with no extra underscores"
                )
            ucx = create_part(ucx_name, ucx_bm, mat_ucx, export_col, bevel_width=0.0, smooth=False)
            ucx.display_type = "WIRE"
            ucx.hide_render = True

    if sockets:
        add_socket_empties(export_col, sockets)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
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
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f}) m, "
        f"min=({mn[0]:.2f}, {mn[1]:.2f}, {mn[2]:.2f}), max=({mx[0]:.2f}, {mx[1]:.2f}, {mx[2]:.2f}), "
        f"tris~={tris}, mats={len(hero.data.materials)}, uvs={len(hero.data.uv_layers)}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
        target_qa = qa_out if qa_out is not None else (QA_DIR / f"QA_{mesh_name}.png")
        render_qa_sheet(blend_out, target_qa, cam_loc, target, cam_lens=cam_lens)
    elif qa_out is not None:
        render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=cam_lens)


def export_simple_auxiliary_mesh(
    mesh_name: str,
    bm: bmesh.types.BMesh,
    mat_name: str,
    blend_out: Path,
    fbx_out: Path,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    smooth: bool = True,
    sharp_angle_deg: float = 45.0,
    recalc_normals: bool = True,
    texels_per_meter: float = 0.40,
) -> None:
    """Open template scene, build single-mesh auxiliary geometry (glass shell / fluid primitive), and export .blend + .fbx with no UCX."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    fluid_mats = ensure_cistern_fluid_materials()
    resolved_mat = fluid_mats.get(mat_name) or ensure_t2_materials().get(mat_name)
    if resolved_mat is None:
        raise KeyError(f"Material '{mat_name}' not found for auxiliary mesh {mesh_name}")
    ucx_dummy_mat = bpy.data.materials.get("M_FF_WroughtIron") or resolved_mat
    part = create_part(
        mesh_name,
        bm,
        resolved_mat,
        col,
        bevel_width=0.0,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
        recalc_normals=recalc_normals,
    )
    finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=[part],
        ucx_boxes=[],
        export_col=col,
        mat_ucx=ucx_dummy_mat,
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=blend_out,
        fbx_out=fbx_out,
        cam_lens=44.0,
        texels_per_meter=texels_per_meter,
    )
