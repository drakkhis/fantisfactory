#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Wave 2 MAM Mineral & Ordnance Items + UI Icons:
  1. SM_FF_RunicLimiter      (T_Icon_RunicLimiter_{256,512}      -> Desc_CircuitBoardHighSpeed_C)
  2. SM_FF_RawQuartz         (T_Icon_RawQuartz_{256,512}         -> Desc_RawQuartz_C)
  3. SM_FF_QuartzCrystal     (T_Icon_QuartzCrystal_{256,512}     -> Desc_QuartzCrystal_C)
  4. SM_FF_Silica            (T_Icon_Silica_{256,512}            -> Desc_Silica_C)
  5. SM_FF_CrystalOscillator (T_Icon_CrystalOscillator_{256,512} -> Desc_CrystalOscillator_C)
  6. SM_FF_CompactedCoal     (T_Icon_CompactedCoal_{256,512}     -> Desc_CompactedCoal_C)
  7. SM_FF_Nobelisk          (T_Icon_Nobelisk_{256,512}          -> Desc_NobeliskExplosive_C)

All models are XY-centered at (0,0), grounded cleanly at Z=0.00m, <= 5,000 tris each,
reuse shared M_FF_* and MI_FF_* materials only (0 new ShaderMaps),
and export .blend + .fbx + 256/512 icons + 3-angle QA strips.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_mineral_items.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.60, -1.90, 2.30)), 255.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.85, -1.30, 1.35)), 135.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.90, 1.80, 1.90)), 195.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _clean_ngons(parts: list[bpy.types.Object]) -> None:
    for obj in parts:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()


def _bm_crystal_prism(
    center: tuple[float, float, float],
    radius: float,
    height: float,
    sides: int = 6,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    base_h = height * 0.68
    base_ring: list[bmesh.types.BMVert] = []
    mid_ring: list[bmesh.types.BMVert] = []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        base_ring.append(bm.verts.new((radius * c, radius * s, 0.0)))
        mid_ring.append(bm.verts.new((radius * 0.90 * c, radius * 0.90 * s, base_h)))
    apex = bm.verts.new((0.0, 0.0, height))

    bm.faces.new(list(reversed(base_ring)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((base_ring[k], base_ring[kn], mid_ring[kn], mid_ring[k]))
        bm.faces.new((mid_ring[k], mid_ring[kn], apex))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _finalize_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.55,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris}, size=({mx[0]-mn[0]:.2f} x {mx[1]-mn[1]:.2f} x {mx[2]-mn[2]:.2f}) m")
    if tris > 5000:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds 5,000 budget!")

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector((0.0, 0.0, target_z)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def build_runic_limiter() -> None:
    """Octagonal dark-basalt & brass regulator plate with Sun-Gold coil bridge and cyan rune bar."""
    col, mats = _setup_item_scene()
    basalt = mats["M_FF_DarkBasalt"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("RLim_Base", mp.bm_frustum(0.0, 0.044, 0.25, 0.21, 0.23, 0.19), copper, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("RLim_Slab", mp.bm_frustum(0.042, 0.080, 0.205, 0.165, 0.195, 0.155), basalt, col, 0.004, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"RLim_Clamp_{sx}_{sy}", mp.bm_box((sx * 0.175, sy * 0.135, 0.048), (0.072, 0.072, 0.074)), brass, col, 0.004, bevel_segments=1))
            parts.append(mp.create_part(f"RLim_Pin_{sx}_{sy}", mp.bm_cylinder((sx * 0.175, sy * 0.135, 0.090), 0.013, 0.012, 8, "Z"), gold, col, 0.002, bevel_segments=1))

    # Central regulating coil bridge + glowing cyan limiter core + Sun-Gold trace coils
    parts.append(mp.create_part("RLim_CenterRing", mp.bm_tube_ring((0.0, 0.0, 0.088), 0.086, 0.064, 0.018, 20, "Z"), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("RLim_GlowCore", mp.bm_box((0.0, 0.0, 0.094), (0.095, 0.036, 0.020)), cyan, col, 0.002, bevel_segments=1))
    for sy in (-0.095, 0.095):
        parts.append(mp.create_part(f"RLim_Coil_{sy:.2f}", mp.bm_cylinder((0.0, sy, 0.090), 0.016, 0.24, 10, "X"), gold, col, 0.002, bevel_segments=1))
    for sx in (-0.11, 0.11):
        parts.append(mp.create_part(f"RLim_Arch_{sx:.2f}", mp.bm_box((sx, 0.0, 0.104), (0.028, 0.22, 0.030)), copper, col, 0.003, bevel_segments=1))

    _finalize_item("SM_FF_RunicLimiter", parts, col, copper, "T_Icon_RunicLimiter", (0.64, -0.78, 0.84), 0.045, cam_lens=54.0)


def build_raw_quartz() -> None:
    """Rough fieldstone matrix bursting with angular pale-white & cyan-glinting raw quartz spires."""
    col, mats = _setup_item_scene()
    stone = mats["M_FF_RoughStone"]
    quartz = mats["M_FF_QuartzCrystal"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    rocks = [
        ((0.0, 0.0, 0.11), (0.33, 0.28, 0.17), (5.0, -4.0, 18.0), 4201),
        ((-0.11, 0.08, 0.13), (0.20, 0.17, 0.13), (8.0, 9.0, -40.0), 4202),
    ]
    for idx, (c, sc, r, seed) in enumerate(rocks):
        parts.append(mp.create_part(f"RQuartz_Rock_{idx}", mp.bm_faceted_rock(c, sc, r, seed, 0.20), stone, col, 0.005, bevel_segments=1))

    spires = [
        ((0.00, 0.00, 0.14), 0.072, 0.34, 6, (8.0, -10.0, 15.0), quartz),
        ((-0.09, -0.05, 0.13), 0.056, 0.27, 6, (-22.0, -18.0, -25.0), steel),
        ((0.10, -0.04, 0.12), 0.054, 0.25, 6, (20.0, 18.0, 35.0), quartz),
        ((-0.04, 0.10, 0.14), 0.048, 0.24, 6, (-24.0, 16.0, 65.0), steel),
        ((0.08, 0.09, 0.12), 0.044, 0.21, 6, (22.0, 24.0, -35.0), quartz),
        ((0.04, -0.09, 0.12), 0.040, 0.22, 6, (18.0, 14.0, 45.0), cyan),
    ]
    for idx, (c, rad, h, sides, rot, m) in enumerate(spires):
        parts.append(mp.create_part(f"RQuartz_Spire_{idx}", _bm_crystal_prism(c, rad, h, sides, rot), m, col, 0.002, bevel_segments=1))

    _clean_ngons(parts)
    scale = 2.35
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_RawQuartz",
        parts,
        col,
        stone,
        "T_Icon_RawQuartz",
        (0.86 * scale, -0.88 * scale, 0.68 * scale),
        0.18 * scale,
        texels_per_meter=0.95,
    )


def build_quartz_crystal() -> None:
    """Precision-faceted twin hexagonal Quartz Crystals mounted in a brass & Sun-Gold setting bezel."""
    col, mats = _setup_item_scene()
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    quartz = mats["M_FF_QuartzCrystal"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("QCryst_Base", mp.bm_frustum(0.0, 0.046, 0.16, 0.14, 0.135, 0.115), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("QCryst_Collar", mp.bm_tube_ring((0.0, 0.0, 0.056), 0.125, 0.092, 0.022, 12, "Z"), gold, col, 0.002, bevel_segments=1))

    # Main tall prism + tilted companion prism + luminous arcane inner heart
    parts.append(mp.create_part("QCryst_Main", _bm_crystal_prism((-0.02, -0.01, 0.048), 0.082, 0.36, 6, (6.0, -8.0, 12.0)), quartz, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("QCryst_Side", _bm_crystal_prism((0.068, 0.028, 0.046), 0.054, 0.25, 6, (-14.0, 22.0, -28.0)), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("QCryst_Mini", _bm_crystal_prism((-0.078, 0.044, 0.046), 0.044, 0.19, 6, (16.0, -24.0, 42.0)), steel, col, 0.002, bevel_segments=1))

    strap_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), 0.092, 0.076, 0.020, 6, "Z")
    strap_rot = Euler([math.radians(a) for a in (6.0, -8.0, 12.0)], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(strap_bm, matrix=Matrix.Translation(Vector((-0.025, -0.014, 0.095))) @ strap_rot, verts=strap_bm.verts)
    parts.append(mp.create_part("QCryst_Strap", strap_bm, gold, col, 0.002, bevel_segments=1))

    scale = 2.10
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_QuartzCrystal",
        parts,
        col,
        brass,
        "T_Icon_QuartzCrystal",
        (0.76 * scale, -0.82 * scale, 0.62 * scale),
        0.18 * scale,
        texels_per_meter=0.95,
    )


def build_silica() -> None:
    """Iron-banded oak apothecary chest bin mounded high with luminous white-silver ground Silica."""
    col, mats = _setup_item_scene()
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    silica = mats["M_FF_SailCanvas"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Open square oak bin with full-height side walls touching ground cleanly (zero lower seam gap)
    parts.append(mp.create_part("Sil_Floor", mp.bm_box((0.0, 0.0, 0.016), (0.40, 0.40, 0.032)), oak, col, 0.004, bevel_segments=1))
    for sx in (-0.20, 0.20):
        parts.append(mp.create_part(f"Sil_WallX_{sx:.2f}", mp.bm_box((sx, 0.0, 0.082), (0.040, 0.44, 0.164)), oak, col, 0.004, bevel_segments=1))
    for sy in (-0.20, 0.20):
        parts.append(mp.create_part(f"Sil_WallY_{sy:.2f}", mp.bm_box((0.0, sy, 0.082), (0.36, 0.040, 0.164)), oak, col, 0.004, bevel_segments=1))
    for sx in (-0.205, 0.205):
        for sy in (-0.205, 0.205):
            parts.append(mp.create_part(f"Sil_Corner_{sx}_{sy}", mp.bm_box((sx, sy, 0.086), (0.056, 0.056, 0.172)), iron, col, 0.003, bevel_segments=1))

    # Smooth 2-tier 16-sided conical Silica mound + 3 clean quartz dust flecks + cohesive brass scoop
    parts.append(mp.create_part("Sil_MoundBase", mp.bm_cylinder((0.0, 0.0, 0.085), 0.178, 0.110, 16, "Z", radius2=0.116), silica, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Sil_MoundCrest", mp.bm_cylinder((0.0, 0.0, 0.165), 0.116, 0.074, 16, "Z", radius2=0.024), silica, col, 0.005, bevel_segments=1))
    for idx, pos in enumerate(((0.035, -0.025, 0.185), (-0.042, 0.038, 0.168), (0.052, 0.048, 0.155))):
        parts.append(mp.create_part(f"Sil_Glint_{idx}", _bm_crystal_prism(pos, 0.014, 0.026, 5, (20.0 * idx, -15.0, 35.0 * idx)), cyan, col, 0.001))
    parts.append(mp.create_part("Sil_ScoopBlade", mp.bm_box((-0.10, -0.10, 0.172), (0.068, 0.095, 0.014), rot_deg=(30.0, -8.0, -38.0)), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Sil_ScoopHandle", mp.bm_beam((-0.105, -0.11, 0.176), (-0.21, -0.22, 0.255), 0.020, 0.020), oak, col, 0.002, bevel_segments=1))

    scale = 2.00
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_Silica",
        parts,
        col,
        oak,
        "T_Icon_Silica",
        (0.82 * scale, -0.86 * scale, 0.72 * scale),
        0.10 * scale,
        texels_per_meter=0.95,
    )


def build_crystal_oscillator() -> None:
    """Mahogany & brass harmonic resonator cradling a cyan Quartz prism between Sun-Gold tuning forks."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("COsc_Base", mp.bm_frustum(0.0, 0.054, 0.23, 0.17, 0.21, 0.15), mahogany, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("COsc_Rim", mp.bm_box((0.0, 0.0, 0.056), (0.40, 0.28, 0.020)), brass, col, 0.003, bevel_segments=1))

    # Twin aligned upright Sun-Gold tuning fork arms (collinear stem + arm + coil)
    for sx in (-0.125, 0.125):
        parts.append(mp.create_part(f"COsc_ForkStem_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.115), 0.024, 0.11, 12, "Z"), brass, col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"COsc_ForkArm_{sx:.2f}", mp.bm_box((sx, 0.0, 0.255), (0.028, 0.044, 0.21)), gold, col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"COsc_Coil_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.22), 0.036, 0.022, 0.055, 12, "Z"), steel, col, 0.002, bevel_segments=1))

    # Overhead brass resonator arch & glowing suspended quartz core seated cleanly inside ring
    parts.append(mp.create_part("COsc_TopBar", mp.bm_box((0.0, 0.0, 0.365), (0.31, 0.062, 0.034)), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("COsc_Ring", mp.bm_tube_ring((0.0, 0.0, 0.22), 0.102, 0.080, 0.024, 20, "Y"), gold, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("COsc_CrystalBot", _bm_crystal_prism((0.0, 0.0, 0.22), 0.040, 0.090, 6, (180.0, 0.0, 0.0)), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("COsc_CrystalTop", _bm_crystal_prism((0.0, 0.0, 0.22), 0.040, 0.090, 6, (0.0, 0.0, 0.0)), cyan, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_CrystalOscillator", parts, col, mahogany, "T_Icon_CrystalOscillator", (0.86, -0.92, 0.72), 0.19)


def build_compacted_coal() -> None:
    """Three dense hexagonal pressed Anthracite & Brimstone fuel briquettes strapped in forged iron."""
    col, mats = _setup_item_scene()
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brimstone = mats["M_FF_Brimstone"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    briqs = [
        (-0.085, 0.03, 0.068, 12.0),
        (0.085, 0.03, 0.068, 12.0),
        (0.00, -0.02, 0.188, 12.0),
    ]
    for idx, (bx, by, bz, rz) in enumerate(briqs):
        parts.append(mp.create_part(f"CCoal_Block_{idx}", mp.bm_cylinder((bx, by, bz), 0.086, 0.34, 6, "Y"), basalt, col, 0.006, bevel_segments=1))
        parts.append(mp.create_part(f"CCoal_Strap_{idx}", mp.bm_tube_ring((bx, by, bz), 0.090, 0.072, 0.032, 6, "Y"), iron, col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"CCoal_FlecksFront_{idx}", mp.bm_cylinder((bx, by - 0.172, bz), 0.034, 0.012, 6, "Y"), brimstone, col, 0.001, bevel_segments=1))
        parts.append(mp.create_part(f"CCoal_FlecksRear_{idx}", mp.bm_cylinder((bx, by + 0.172, bz), 0.034, 0.012, 6, "Y"), brimstone, col, 0.001, bevel_segments=1))
    parts.append(mp.create_part("CCoal_EmberDot", mp.bm_cylinder((0.0, -0.195, 0.188), 0.018, 0.010, 6, "Y"), ember, col, 0.001))
    parts.append(mp.create_part("CCoal_EmberDotRear", mp.bm_cylinder((0.0, 0.155, 0.188), 0.018, 0.010, 6, "Y"), ember, col, 0.001))
    parts.append(mp.create_part("CCoal_BasePlate", mp.bm_box((0.0, 0.02, 0.012), (0.34, 0.30, 0.024)), iron, col, 0.003, bevel_segments=1))

    scale = 2.45
    mp.scale_parts_uniform(parts, scale)
    _finalize_item(
        "SM_FF_CompactedCoal",
        parts,
        col,
        basalt,
        "T_Icon_CompactedCoal",
        (0.76 * scale, -0.82 * scale, 0.62 * scale),
        0.12 * scale,
        texels_per_meter=0.95,
    )


def build_nobelisk() -> None:
    """Squat wrought-iron banded alchemical blast charge keg with brass fuse cap & glowing ember wick."""
    col, mats = _setup_item_scene()
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    mahogany = mats["M_FF_Mahogany"]
    ember = mats["M_FF_EmberGlow"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Nob_Body", mp.bm_cylinder((0.0, 0.0, 0.155), 0.125, 0.27, 16, "Z", radius2=0.118), iron, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    for bz in (0.045, 0.155, 0.265):
        parts.append(mp.create_part(f"Nob_Band_{bz:.2f}", mp.bm_tube_ring((0.0, 0.0, bz), 0.134, 0.112, 0.026, 16, "Z"), brass, col, 0.003, bevel_segments=1))
    # Ribbed mahogany stave core & top igniter collar
    for k in range(8):
        th = k * (math.pi * 0.25)
        parts.append(mp.create_part(f"Nob_Rib_{k}", mp.bm_box((0.120 * math.cos(th), 0.120 * math.sin(th), 0.155), (0.018, 0.024, 0.20), rot_deg=(0.0, 0.0, math.degrees(th))), mahogany, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Nob_Crown", mp.bm_cylinder((0.0, 0.0, 0.305), 0.072, 0.044, 12, "Z", radius2=0.056), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Nob_WickCollar", mp.bm_cylinder((0.0, 0.0, 0.340), 0.026, 0.032, 10, "Z"), leather, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Nob_Wick", mp.bm_beam((0.0, 0.0, 0.35), (0.045, -0.035, 0.415), 0.018, 0.018), leather, col, 0.002))
    parts.append(mp.create_part("Nob_Ember", mp.bm_cylinder((0.048, -0.038, 0.422), 0.022, 0.022, 10, "Z"), ember, col, 0.003, bevel_segments=1))

    _finalize_item("SM_FF_Nobelisk", parts, col, iron, "T_Icon_Nobelisk", (0.78, -0.82, 0.64), 0.20)


def main() -> int:
    build_runic_limiter()
    build_raw_quartz()
    build_quartz_crystal()
    build_silica()
    build_crystal_oscillator()
    build_compacted_coal()
    build_nobelisk()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
