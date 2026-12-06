#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for remaining Tier 0-1 Conveyor Items & UI Icons:
  - SM_FF_TimberLogs          -> T_Icon_TimberLogs_{256,512}
  - SM_FF_BrushwoodHerbs      -> T_Icon_BrushwoodHerbs_{256,512}
  - SM_FF_RoughFieldstone     -> T_Icon_RoughFieldstone_{256,512}
  - SM_FF_BogIronOre          -> T_Icon_BogIronOre_{256,512}
  - SM_FF_MalachiteCopperOre  -> T_Icon_MalachiteCopperOre_{256,512}
  - SM_FF_CopperIngot         -> T_Icon_CopperIngot_{256,512}
  - SM_FF_CopperWire          -> T_Icon_CopperWire_{256,512}
  - SM_FF_ConduitBraid        -> T_Icon_ConduitBraid_{256,512}
  - SM_FF_IronRivets          -> T_Icon_IronRivets_{256,512}

All items are centered at XY=(0, 0), rest cleanly at Z=0.00m for Satisfactory
belt sockets, stay <= 3,000 triangles, reuse existing M_FF_* materials (0 new
ShaderMaps), and export .blend + .fbx + 256/512 icons + 3-angle QA strips.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_items_pack_part2.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 175.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    if "M_FF_MithrilSteel" not in mats:
        mats["M_FF_MithrilSteel"] = (
            bpy.data.materials.get("M_FF_MithrilSteel")
            or toolkit._build_pbr_material("M_FF_MithrilSteel", "Metal055A")
        )
    return export_col, mats


def _center_xy_and_ground_z0(parts: list[bpy.types.Object]) -> None:
    """Shift all parts uniformly so XY bounding box centers on (0, 0) and min Z equals 0.00m."""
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


def _bm_torus(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    major_seg: int = 20,
    minor_seg: int = 8,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    """Create a smooth closed manifold torus coil centered at center."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_seg):
        phi = 2.0 * math.pi * i / float(major_seg)
        cp, sp = math.cos(phi), math.sin(phi)
        ring: list[bmesh.types.BMVert] = []
        for j in range(minor_seg):
            theta = 2.0 * math.pi * j / float(minor_seg)
            r = major_r + minor_r * math.cos(theta)
            z = minor_r * math.sin(theta)
            ring.append(bm.verts.new((r * cp, r * sp, z)))
        rings.append(ring)

    for i in range(major_seg):
        inext = (i + 1) % major_seg
        r0, r1 = rings[i], rings[inext]
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[jnext], r0[jnext]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_faceted_rock(
    center: tuple[float, float, float],
    scale_xyz: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    seed: int,
    jaggedness: float = 0.24,
) -> bmesh.types.BMesh:
    """Create an angular quarry boulder or mineral host rock chunk."""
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


def _bm_crystal_cluster(
    center: tuple[float, float, float],
    radius: float,
    height: float,
    rot_deg: tuple[float, float, float],
    sides: int = 6,
) -> bmesh.types.BMesh:
    """Create a pointed hexagonal/pentagonal ore crystal seam protrusion."""
    bm = bmesh.new()
    ring_b = []
    ring_m = []
    h_base = height * 0.62
    for i in range(sides):
        th = 2.0 * math.pi * i / float(sides)
        ring_b.append(bm.verts.new((radius * math.cos(th), radius * math.sin(th), 0.0)))
        ring_m.append(bm.verts.new((radius * 0.88 * math.cos(th), radius * 0.88 * math.sin(th), h_base)))
    tip = bm.verts.new((0.0, 0.0, height))
    bm.faces.new(list(reversed(ring_b)))
    for i in range(sides):
        inext = (i + 1) % sides
        bm.faces.new((ring_b[i], ring_b[inext], ring_m[inext], ring_m[i]))
        bm.faces.new((ring_m[i], ring_m[inext], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_trapezoid_bar(
    length_y: float,
    bot_w: float,
    top_w: float,
    height_z: float,
    end_taper_y: float = 0.06,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    hy_b = length_y * 0.5
    hy_t = max(length_y * 0.5 - end_taper_y, 0.02)
    hx_b = bot_w * 0.5
    hx_t = top_w * 0.5

    bot = [
        bm.verts.new((-hx_b, -hy_b, 0.0)),
        bm.verts.new((hx_b, -hy_b, 0.0)),
        bm.verts.new((hx_b, hy_b, 0.0)),
        bm.verts.new((-hx_b, hy_b, 0.0)),
    ]
    top = [
        bm.verts.new((-hx_t, -hy_t, height_z)),
        bm.verts.new((hx_t, -hy_t, height_z)),
        bm.verts.new((hx_t, hy_t, height_z)),
        bm.verts.new((-hx_t, hy_t, height_z)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_timber_logs() -> int:
    export_col, mats = _setup_item_scene()
    mat_bark = mats["M_FF_TimberPlanks"]
    mat_heart = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_leather = mats["M_FF_Leather"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Pyramid of 3 felled timber logs with lighter heartwood ends and hauler straps
    logs = [
        ("Log_Bot_L", (-0.165, 0.015, 0.145), 0.142, 0.88, (0.0, 0.0, 1.5)),
        ("Log_Bot_R", (0.165, -0.015, 0.145), 0.142, 0.88, (0.0, 0.0, -1.8)),
        ("Log_Top", (0.005, 0.005, 0.372), 0.136, 0.84, (0.0, 0.0, 2.1)),
    ]
    for name, (lx, ly, lz), rad, length, (rx, ry, rz) in logs:
        bark = mp.create_part(name, mp.bm_cylinder((0.0, 0.0, 0.0), rad, length, 14, "Y"), mat_bark, export_col, 0.012, bevel_segments=1)
        bark.location = Vector((lx, ly, lz))
        bark.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        parts.append(bark)
        for sy in (-1.0, 1.0):
            end_disk = mp.create_part(
                f"{name}_Heart_{sy}",
                mp.bm_cylinder((0.0, sy * (length * 0.5 + 0.003), 0.0), rad * 0.76, 0.012, 14, "Y"),
                mat_heart,
                export_col,
                0.004,
                bevel_segments=1,
            )
            end_disk.location = Vector((lx, ly, lz))
            end_disk.rotation_euler = bark.rotation_euler
            parts.append(end_disk)

    # Oak cradle skids underneath bottom logs + leather/iron hauler sling bands
    for sy in (-0.23, 0.23):
        parts.append(mp.create_part(f"SkidBeam_{sy:.2f}", mp.bm_box((0.0, sy, 0.022), (0.64, 0.055, 0.042)), mat_heart, export_col, 0.006, bevel_segments=1))
        # Upper arched iron/leather binding belt wrapping the top log to base
        parts.append(mp.create_part(f"TopSlingStrap_{sy:.2f}", mp.bm_box((0.0, sy, 0.495), (0.32, 0.048, 0.022)), mat_leather, export_col, 0.004, bevel_segments=1))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"SlingSide_{sy:.2f}_{sx}", mp.bm_beam((sx * 0.31, sy, 0.04), (sx * 0.145, sy, 0.50), 0.024, 0.044), mat_iron, export_col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"SlingBuckle_{sy:.2f}", mp.bm_box((0.0, sy, 0.510), (0.075, 0.056, 0.018)), mat_copper, export_col, 0.003, bevel_segments=1))

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberLogs",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_TimberLogs_01", (0.0, 0.0, 0.25), (0.66, 0.90, 0.50))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.10, -1.20, 0.94)),
        target=Vector((0.0, 0.0, 0.23)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_TimberLogs.blend",
        fbx_out=EXPORT_DIR / "SM_FF_TimberLogs.fbx",
        icon_256=ICON_DIR / "T_Icon_TimberLogs_256.png",
        icon_512=ICON_DIR / "T_Icon_TimberLogs_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def build_brushwood_herbs() -> int:
    export_col, mats = _setup_item_scene()
    mat_bark = mats["M_FF_TimberPlanks"]
    mat_oak = mats["M_FF_WarmOak"]
    mat_leather = mats["M_FF_Leather"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # 11 overlapping organic kindling sticks cinched tightly around a compact waist
    twig_specs = [
        ((-0.07, 0.0, 0.055), (0.0, 0.0, 4.5), 0.038, 0.84, mat_bark),
        ((0.07, 0.0, 0.055), (0.0, 0.0, -4.5), 0.036, 0.86, mat_oak),
        ((0.0, 0.01, 0.048), (0.0, 0.0, 1.0), 0.040, 0.88, mat_bark),
        ((-0.10, -0.02, 0.108), (2.5, 0.0, 7.5), 0.034, 0.80, mat_oak),
        ((0.10, 0.02, 0.108), (-2.0, 0.0, -7.0), 0.034, 0.82, mat_bark),
        ((-0.04, 0.01, 0.125), (1.5, 0.0, -3.5), 0.035, 0.85, mat_bark),
        ((0.05, -0.01, 0.128), (-1.5, 0.0, 4.0), 0.034, 0.83, mat_oak),
        ((-0.02, 0.02, 0.172), (3.5, 0.0, 5.5), 0.030, 0.78, mat_oak),
        ((0.03, -0.02, 0.176), (-3.0, 0.0, -5.0), 0.029, 0.76, mat_bark),
        ((-0.08, 0.01, 0.155), (3.0, 0.0, -6.5), 0.028, 0.74, mat_bark),
        ((0.08, -0.01, 0.155), (-2.5, 0.0, 6.0), 0.028, 0.75, mat_oak),
    ]
    for i, ((px, py, pz), (rx, ry, rz), rad, length, mat) in enumerate(twig_specs):
        twig = mp.create_part(
            f"KindlingTwig_{i}",
            mp.bm_cylinder((0.0, 0.0, 0.0), rad, length, 8, "Y", radius2=rad * 0.78),
            mat,
            export_col,
            0.004,
            bevel_segments=1,
        )
        twig.location = Vector((px, py, pz))
        twig.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        parts.append(twig)

    # Tucked dry herb sprig resting snugly along upper groove under waist strap
    for i, (ox, oy, oz, yaw) in enumerate(((-0.04, 0.16, 0.195, -14.0), (0.04, -0.16, 0.195, 16.0))):
        sprig = mp.create_part(
            f"HerbSprig_{i}",
            mp.bm_beam((0.0, 0.0, 0.0), (0.0, 0.14 * (1.0 if oy > 0 else -1.0), 0.025), 0.020, 0.018),
            mat_copper,
            export_col,
            0.003,
            bevel_segments=1,
        )
        sprig.location = Vector((ox, oy, oz))
        sprig.rotation_euler = Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
        parts.append(sprig)

    # Snug leather waist binding hugging the bundle with zero air gap + brass cinch
    for cy in (-0.055, 0.055):
        belt = mp.create_part(f"BundleCord_{cy:.3f}", _bm_torus((0.0, cy, 0.112), 0.118, 0.022, 18, 8, (90.0, 0.0, 0.0)), mat_leather, export_col, 0.0, smooth=True)
        belt.scale = Vector((1.18, 0.78, 1.0))
        parts.append(belt)
    parts.append(mp.create_part("WaistBuckle", mp.bm_box((0.0, 0.0, 0.212), (0.072, 0.155, 0.024)), mat_brass, export_col, 0.004, bevel_segments=1))

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BrushwoodHerbs",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_BrushwoodHerbs_01", (0.0, 0.0, 0.145), (0.50, 0.90, 0.29))],
        export_col=export_col,
        mat_ucx=mat_leather,
        cam_loc=Vector((0.98, -1.08, 0.76)),
        target=Vector((0.0, 0.0, 0.13)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BrushwoodHerbs.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BrushwoodHerbs.fbx",
        icon_256=ICON_DIR / "T_Icon_BrushwoodHerbs_256.png",
        icon_512=ICON_DIR / "T_Icon_BrushwoodHerbs_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def _dynamic_ucx_box(mesh_name: str, parts: list[bpy.types.Object]) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    """Compute a tight single UCX box around scaled item parts."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    center = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    size = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))
    return [(f"UCX_{mesh_name}_01", center, size)]


def build_rough_fieldstone() -> int:
    export_col, mats = _setup_item_scene()
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Cluster of 3 angular quarried limestone boulders (crisp low-poly chiseled facets)
    parts.append(mp.create_part("Boulder_Main", _bm_faceted_rock((-0.05, 0.03, 0.16), (0.62, 0.56, 0.42), (0.0, 0.0, 14.0), seed=101, jaggedness=0.20), mat_stone, export_col, 0.008, bevel_segments=1, smooth=False))
    parts.append(mp.create_part("Boulder_Side", _bm_faceted_rock((0.21, -0.11, 0.11), (0.38, 0.34, 0.28), (6.0, -8.0, 52.0), seed=202, jaggedness=0.22), mat_stone, export_col, 0.007, bevel_segments=1, smooth=False))
    parts.append(mp.create_part("Boulder_Crown", _bm_faceted_rock((-0.06, -0.02, 0.33), (0.36, 0.32, 0.24), (-8.0, 5.0, -28.0), seed=303, jaggedness=0.22), mat_stone, export_col, 0.007, bevel_segments=1, smooth=False))

    # Iron quarry splitting wedge driven cleanly into crown seam
    wedge = mp.create_part("QuarryWedge", _bm_trapezoid_bar(0.14, 0.062, 0.024, 0.120, 0.015), mat_iron, export_col, 0.004, bevel_segments=1)
    wedge.location = Vector((-0.04, 0.01, 0.39))
    wedge.rotation_euler = Euler((math.radians(14.0), math.radians(-10.0), math.radians(24.0)), "XYZ")
    parts.append(wedge)

    scale = 1.45
    mp.scale_parts_uniform(parts, scale)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RoughFieldstone",
        parts=parts,
        ucx_boxes=_dynamic_ucx_box("SM_FF_RoughFieldstone", parts),
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.00, -1.08, 0.84)) * scale,
        target=Vector((0.0, 0.0, 0.20)) * scale,
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_RoughFieldstone.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RoughFieldstone.fbx",
        icon_256=ICON_DIR / "T_Icon_RoughFieldstone_256.png",
        icon_512=ICON_DIR / "T_Icon_RoughFieldstone_512.png",
        cam_lens=52.0,
        texels_per_meter=0.95,
    )
    return 0


def build_bog_iron_ore() -> int:
    export_col, mats = _setup_item_scene()
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Host rock matrix with protruding dark wrought-iron ore crystal spikes & rust glints
    parts.append(mp.create_part("HostRock_Main", _bm_faceted_rock((0.0, 0.0, 0.16), (0.64, 0.56, 0.38), (0.0, 0.0, -22.0), seed=401, jaggedness=0.24), mat_stone, export_col, 0.007, bevel_segments=1, smooth=False))
    parts.append(mp.create_part("HostRock_Flank", _bm_faceted_rock((-0.18, 0.14, 0.11), (0.36, 0.32, 0.26), (12.0, 8.0, 40.0), seed=402, jaggedness=0.24), mat_stone, export_col, 0.006, bevel_segments=1, smooth=False))

    iron_veins = [
        ((0.02, 0.02, 0.24), 0.115, 0.24, (-12.0, 14.0, 15.0)),
        ((-0.14, -0.08, 0.20), 0.095, 0.21, (-26.0, -24.0, 35.0)),
        ((0.18, 0.06, 0.19), 0.090, 0.20, (18.0, 32.0, -40.0)),
        ((-0.05, 0.16, 0.18), 0.082, 0.18, (28.0, -18.0, 60.0)),
        ((0.12, -0.16, 0.16), 0.082, 0.17, (-24.0, 26.0, -20.0)),
    ]
    for i, (pos, r, h, rot) in enumerate(iron_veins):
        mat = mat_iron if i != 2 else mat_steel
        parts.append(mp.create_part(f"IronVein_{i}", _bm_crystal_cluster(pos, r, h, rot, sides=6), mat, export_col, 0.005, bevel_segments=1, smooth=False))

    # Subtle rust-oxidized nodules
    for i, (pos, rot) in enumerate((((0.14, -0.05, 0.23), (12.0, 18.0, 0.0)), ((-0.16, 0.06, 0.22), (-16.0, -20.0, 45.0)))):
        parts.append(mp.create_part(f"OxideNodule_{i}", _bm_faceted_rock(pos, (0.14, 0.12, 0.11), rot, seed=500 + i, jaggedness=0.25), mat_copper, export_col, 0.004, bevel_segments=1, smooth=False))

    scale = 1.72
    mp.scale_parts_uniform(parts, scale)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_BogIronOre",
        parts=parts,
        ucx_boxes=_dynamic_ucx_box("SM_FF_BogIronOre", parts),
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.02, -1.08, 0.86)) * scale,
        target=Vector((0.0, 0.0, 0.21)) * scale,
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_BogIronOre.blend",
        fbx_out=EXPORT_DIR / "SM_FF_BogIronOre.fbx",
        icon_256=ICON_DIR / "T_Icon_BogIronOre_256.png",
        icon_512=ICON_DIR / "T_Icon_BogIronOre_512.png",
        cam_lens=52.0,
        texels_per_meter=0.95,
    )
    return 0


def build_malachite_copper_ore() -> int:
    export_col, mats = _setup_item_scene()
    mat_stone = mats["M_FF_RoughStone"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]
    mat_iron = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []
    parts.append(mp.create_part("CopperHost_Main", _bm_faceted_rock((0.0, 0.0, 0.15), (0.60, 0.54, 0.36), (0.0, 0.0, 32.0), seed=601, jaggedness=0.23), mat_stone, export_col, 0.007, bevel_segments=1, smooth=False))

    # Dramatic bright copper & golden-brass mineral crystal fan bursting from rock
    copper_spires = [
        ((0.0, 0.0, 0.22), 0.125, 0.28, (-8.0, 12.0, 10.0), mat_copper),
        ((-0.14, 0.05, 0.20), 0.105, 0.25, (18.0, -28.0, 22.0), mat_copper),
        ((0.15, -0.06, 0.19), 0.100, 0.24, (-22.0, 28.0, -15.0), mat_copper),
        ((0.06, 0.14, 0.18), 0.090, 0.22, (28.0, 14.0, 50.0), mat_brass),
        ((-0.09, -0.14, 0.18), 0.088, 0.21, (-32.0, -14.0, -35.0), mat_brass),
        ((0.20, 0.09, 0.14), 0.075, 0.18, (22.0, 38.0, 18.0), mat_copper),
    ]
    for i, (pos, r, h, rot, mat) in enumerate(copper_spires):
        parts.append(mp.create_part(f"CopperSpire_{i}", _bm_crystal_cluster(pos, r, h, rot, sides=6), mat, export_col, 0.005, bevel_segments=1, smooth=False))

    scale = 1.88
    mp.scale_parts_uniform(parts, scale)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_MalachiteCopperOre",
        parts=parts,
        ucx_boxes=_dynamic_ucx_box("SM_FF_MalachiteCopperOre", parts),
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((1.02, -1.08, 0.86)) * scale,
        target=Vector((0.0, 0.0, 0.22)) * scale,
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_MalachiteCopperOre.blend",
        fbx_out=EXPORT_DIR / "SM_FF_MalachiteCopperOre.fbx",
        icon_256=ICON_DIR / "T_Icon_MalachiteCopperOre_256.png",
        icon_512=ICON_DIR / "T_Icon_MalachiteCopperOre_512.png",
        cam_lens=52.0,
        texels_per_meter=0.95,
    )
    return 0


def build_copper_ingot() -> int:
    export_col, mats = _setup_item_scene()
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]
    mat_iron = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []
    bar_low = mp.create_part("CopperIngotLower", _bm_trapezoid_bar(0.84, 0.35, 0.24, 0.140, 0.065), mat_copper, export_col, 0.010, bevel_segments=1)
    bar_low.rotation_euler = Euler((0.0, 0.0, math.radians(-8.0)), "XYZ")
    parts.append(bar_low)

    for ry in (-0.27, 0.27):
        parts.append(mp.create_part(f"CopperRib_{ry:.2f}", mp.bm_box((0.0, ry, 0.142), (0.21, 0.044, 0.016), rot_deg=(0.0, 0.0, -8.0)), mat_brass, export_col, 0.004, bevel_segments=1))

    bar_high = mp.create_part("CopperIngotUpper", _bm_trapezoid_bar(0.62, 0.28, 0.19, 0.125, 0.055), mat_copper, export_col, 0.009, bevel_segments=1)
    bar_high.location = Vector((0.01, 0.0, 0.138))
    bar_high.rotation_euler = Euler((0.0, 0.0, math.radians(16.0)), "XYZ")
    parts.append(bar_high)

    # Recessed brass assay strip & iron stamp pin on upper bar
    parts.append(mp.create_part("AssayStrip", mp.bm_box((0.01, 0.0, 0.264), (0.105, 0.44, 0.015), rot_deg=(0.0, 0.0, 16.0)), mat_brass, export_col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("SmelterStamp", mp.bm_cylinder((0.01, 0.0, 0.275), 0.048, 0.012, 8, "Z"), mat_iron, export_col, 0.003, bevel_segments=1))

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CopperIngot",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_CopperIngot_01", (0.0, 0.0, 0.145), (0.58, 0.86, 0.29))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.98, -1.08, 0.78)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CopperIngot.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CopperIngot.fbx",
        icon_256=ICON_DIR / "T_Icon_CopperIngot_256.png",
        icon_512=ICON_DIR / "T_Icon_CopperIngot_512.png",
        cam_lens=54.0,
        texels_per_meter=1.6,
    )
    return 0


def build_copper_wire() -> int:
    export_col, mats = _setup_item_scene()
    mat_oak = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Carpenter's upright flanged oak spool with stacked coiled copper windings (<= 2,200 tris)
    parts.append(mp.create_part("SpoolBotFlange", mp.bm_cylinder((0.0, 0.0, 0.025), 0.285, 0.050, 16, "Z"), mat_oak, export_col, 0.007, bevel_segments=1))
    parts.append(mp.create_part("SpoolTopFlange", mp.bm_cylinder((0.0, 0.0, 0.455), 0.285, 0.050, 16, "Z"), mat_oak, export_col, 0.007, bevel_segments=1))
    parts.append(mp.create_part("SpoolCoreHub", mp.bm_cylinder((0.0, 0.0, 0.240), 0.125, 0.390, 12, "Z"), mat_iron, export_col, 0.004, bevel_segments=1))

    # Iron reinforcement axle bosses + top rivet ring
    for fz, label in ((0.050, "Bot"), (0.482, "Top")):
        parts.append(mp.create_part(f"AxlePlate_{label}", mp.bm_box((0.0, 0.0, fz), (0.21, 0.21, 0.018), rot_deg=(0.0, 0.0, 45.0)), mat_iron, export_col, 0.003, bevel_segments=1))
        for rx, ry in ((-0.07, -0.07), (0.07, -0.07), (0.07, 0.07), (-0.07, 0.07)):
            if label == "Top":
                parts.append(mp.create_part(f"SpoolStud_{rx:.2f}_{ry:.2f}", mp.bm_cylinder((rx, ry, fz + 0.012), 0.014, 0.010, 6, "Z"), mat_brass, export_col, 0.0, smooth=True))
    parts.append(mp.create_part("CenterBore", mp.bm_tube_ring((0.0, 0.0, 0.495), 0.068, 0.036, 0.024, 14, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))

    # 5 stacked rounded copper wire coil turns (18x6 torus -> crisp low-poly round wire)
    for idx in range(5):
        wz = 0.092 + idx * 0.074
        parts.append(mp.create_part(f"WireCoil_{idx}", _bm_torus((0.0, 0.0, wz), 0.195, 0.038, 18, 6), mat_copper, export_col, 0.0, smooth=True))

    # Short copper wire lead clipped to upper brass keeper tab
    parts.append(mp.create_part("WireLead", mp.bm_beam((0.22, 0.0, 0.388), (0.27, -0.14, 0.465), 0.022, 0.022), mat_copper, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("LeaderClip", mp.bm_box((0.25, -0.12, 0.482), (0.055, 0.065, 0.016), rot_deg=(0.0, 0.0, -28.0)), mat_brass, export_col, 0.003, bevel_segments=1))

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CopperWire",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_CopperWire_01", (0.0, 0.0, 0.255), (0.60, 0.60, 0.51))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.98, -1.04, 0.88)),
        target=Vector((0.0, 0.0, 0.24)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_CopperWire.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CopperWire.fbx",
        icon_256=ICON_DIR / "T_Icon_CopperWire_256.png",
        icon_512=ICON_DIR / "T_Icon_CopperWire_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def build_conduit_braid() -> int:
    export_col, mats = _setup_item_scene()
    mat_leather = mats["M_FF_Leather"]
    mat_copper = mats["M_FF_Copper"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Two stacked heavy insulated leather conduit loops with copper braid ribbing & iron collars
    parts.append(mp.create_part("BraidCoil_Lower", _bm_torus((0.0, 0.0, 0.062), 0.245, 0.060, 22, 8), mat_leather, export_col, 0.0, smooth=True))
    parts.append(mp.create_part("BraidCoil_Upper", _bm_torus((0.0, 0.0, 0.165), 0.228, 0.056, 22, 8), mat_copper, export_col, 0.0, smooth=True))

    # Braided copper armor chevrons + 3 iron-and-brass binding cuffs cleanly wrapping the stacked pair
    for deg in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
        rad = math.radians(deg)
        cx, cy = 0.238 * math.cos(rad), 0.238 * math.sin(rad)
        is_cuff = int(deg) % 90 == 0
        cuff = mp.create_part(
            f"ConduitBand_{int(deg)}",
            mp.bm_box((0.0, 0.0, 0.0), (0.044 if is_cuff else 0.026, 0.155, 0.215 if is_cuff else 0.185)),
            mat_iron if is_cuff else mat_brass,
            export_col,
            0.005,
            bevel_segments=1,
        )
        cuff.location = Vector((cx, cy, 0.115))
        cuff.rotation_euler = Euler((0.0, 0.0, rad + math.radians(90.0)), "XYZ")
        parts.append(cuff)
        if is_cuff:
            buckle = mp.create_part(
                f"CuffBuckle_{int(deg)}",
                mp.bm_box((cx, cy, 0.226), (0.055, 0.072, 0.022), rot_deg=(0.0, 0.0, deg + 90.0)),
                mat_brass,
                export_col,
                0.004,
                bevel_segments=1,
            )
            parts.append(buckle)

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ConduitBraid",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ConduitBraid_01", (0.0, 0.0, 0.12), (0.64, 0.64, 0.24))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.96, -1.04, 0.84)),
        target=Vector((0.0, 0.0, 0.11)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ConduitBraid.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ConduitBraid.fbx",
        icon_256=ICON_DIR / "T_Icon_ConduitBraid_256.png",
        icon_512=ICON_DIR / "T_Icon_ConduitBraid_512.png",
        cam_lens=52.0,
        texels_per_meter=1.5,
    )
    return 0


def build_iron_rivets() -> int:
    export_col, mats = _setup_item_scene()
    mat_oak = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_brass = mats["M_FF_Brass"]

    parts: list[bpy.types.Object] = []
    # Tightly joined carpenter's oak & iron hardware tray (no corner pocket gaps) resting cleanly at Z=0
    parts.append(mp.create_part("TrayFloor", mp.bm_box((0.0, 0.0, 0.020), (0.56, 0.72, 0.040)), mat_oak, export_col, 0.005, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"TraySideX_{sx}", mp.bm_box((sx * 0.26, 0.0, 0.082), (0.042, 0.72, 0.125)), mat_oak, export_col, 0.005, bevel_segments=1))
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TraySideY_{sy}", mp.bm_box((0.0, sy * 0.34, 0.082), (0.56, 0.042, 0.125)), mat_oak, export_col, 0.005, bevel_segments=1))
        for sx in (-1.0, 1.0):
            # Flush corner iron L-post capping all the way from Z=0 to top of rim cleanly
            parts.append(mp.create_part(f"CornerPost_{sx}_{sy}", mp.bm_box((sx * 0.262, sy * 0.342, 0.075), (0.062, 0.062, 0.150)), mat_iron, export_col, 0.004, bevel_segments=1))

    # Grounded chunky hex bolts, collared dome rivets & brass washers seated inside the tray floor
    hardware = [
        ("Bolt_A", (-0.11, -0.08, 0.075), (84.0, 0.0, 18.0), 0.030, 0.26, 0.058, True, mat_steel),
        ("Bolt_B", (0.12, -0.10, 0.075), (86.0, 0.0, -24.0), 0.030, 0.26, 0.058, True, mat_steel),
        ("Bolt_C", (-0.02, 0.06, 0.132), (-74.0, 14.0, 32.0), 0.029, 0.24, 0.056, True, mat_iron),
        ("Rivet_A", (0.11, 0.15, 0.072), (82.0, 0.0, 142.0), 0.028, 0.20, 0.054, False, mat_brass),
        ("Rivet_B", (-0.13, 0.15, 0.118), (68.0, 0.0, -148.0), 0.028, 0.20, 0.054, False, mat_brass),
    ]
    for name, pos, rot, shank_r, shank_len, head_r, is_hex, head_mat in hardware:
        eul = Euler([math.radians(a) for a in rot], "XYZ")
        shank = mp.create_part(f"{name}_Shank", mp.bm_cylinder((0.0, 0.0, 0.0), shank_r, shank_len, 10, "Z"), mat_iron, export_col, 0.003, bevel_segments=1)
        shank.location = Vector(pos)
        shank.rotation_euler = eul
        parts.append(shank)

        head_offset = eul.to_matrix() @ Vector((0.0, 0.0, shank_len * 0.5 + 0.016))
        head = mp.create_part(
            f"{name}_Head",
            mp.bm_cylinder((0.0, 0.0, 0.0), head_r, 0.042, 6 if is_hex else 10, "Z"),
            head_mat,
            export_col,
            0.005,
            bevel_segments=1,
        )
        head.location = Vector(pos) + head_offset
        head.rotation_euler = eul
        parts.append(head)

    # Heavy brass washers resting flat on the oak floor front
    for wx, wy in ((-0.02, -0.22), (0.11, -0.24)):
        parts.append(mp.create_part(f"Washer_{wx:.2f}", mp.bm_tube_ring((wx, wy, 0.048), 0.052, 0.024, 0.016, 14, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))

    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IronRivets",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_IronRivets_01", (0.0, 0.0, 0.13), (0.60, 0.74, 0.26))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.96, -1.04, 0.88)),
        target=Vector((0.0, 0.0, 0.11)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_IronRivets.blend",
        fbx_out=EXPORT_DIR / "SM_FF_IronRivets.fbx",
        icon_256=ICON_DIR / "T_Icon_IronRivets_256.png",
        icon_512=ICON_DIR / "T_Icon_IronRivets_512.png",
        cam_lens=52.0,
        texels_per_meter=1.6,
    )
    return 0


def main() -> int:
    for builder in (
        build_timber_logs,
        build_brushwood_herbs,
        build_rough_fieldstone,
        build_bog_iron_ore,
        build_malachite_copper_ore,
        build_copper_ingot,
        build_copper_wire,
        build_conduit_braid,
        build_iron_rivets,
    ):
        rc = builder()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
