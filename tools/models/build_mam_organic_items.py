#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Wave 2 MAM Organic, Slug & Herbarium Items + UI Icons:
  1. SM_FF_PowerSlug_Blue   (T_Icon_PowerSlug_Blue_{256,512}   -> Desc_Crystal_C)
  2. SM_FF_PowerSlug_Yellow (T_Icon_PowerSlug_Yellow_{256,512} -> Desc_Crystal_mk2_C)
  3. SM_FF_PowerSlug_Purple (T_Icon_PowerSlug_Purple_{256,512} -> Desc_Crystal_mk3_C)
  4. SM_FF_PowerShard       (T_Icon_PowerShard_{256,512}       -> Desc_CrystalShard_C)
  5. SM_FF_Mycelia          (T_Icon_Mycelia_{256,512}          -> Desc_Mycelia_C)
  6. SM_FF_FungalFabric     (T_Icon_FungalFabric_{256,512}     -> Desc_Fabric_C)
  7. SM_FF_BreathWardFilter (T_Icon_BreathWardFilter_{256,512} -> Desc_Filter_C)
  8. SM_FF_Paleberry        (T_Icon_Paleberry_{256,512}        -> Desc_Berry_C)
  9. SM_FF_BerylNut         (T_Icon_BerylNut_{256,512}         -> Desc_Nut_C)
 10. SM_FF_BaconAgaric      (T_Icon_BaconAgaric_{256,512}      -> Desc_Shroom_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_organic_items.py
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


def _bm_ellipsoid(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    u_segs: int = 12,
    v_rings: int = 8,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_rings, radius=1.0)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    mat = Matrix.Translation(Vector(center)) @ rot_m @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_crystal_prism(
    center: tuple[float, float, float],
    radius: float,
    height: float,
    sides: int = 6,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    base_h = height * 0.68
    base_ring, mid_ring = [], []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        base_ring.append(bm.verts.new((radius * c, radius * s, 0.0)))
        mid_ring.append(bm.verts.new((radius * 0.88 * c, radius * 0.88 * s, base_h)))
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
        texels_per_meter=1.55,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _build_power_slug(tier: str, glow_key: str, shell_key: str, icon_name: str, spine_count: int) -> None:
    """Bioluminescent crystal-backed Power Slug resting in an oak & brass scholar dish."""
    col, mats = _setup_item_scene()
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    shell = mats[shell_key]
    glow = mats[glow_key]
    parts: list[bpy.types.Object] = []

    # Brass-rimmed specimen tray
    parts.append(mp.create_part(f"Slug_{tier}_Tray", mp.bm_cylinder((0.0, 0.0, 0.015), 0.24, 0.030, 18, "Z"), oak, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part(f"Slug_{tier}_Rim", mp.bm_tube_ring((0.0, 0.0, 0.022), 0.25, 0.222, 0.028, 18, "Z"), brass, col, 0.002, bevel_segments=1))

    # Curved slug body segments curving gracefully along X/Y
    segs = [
        ((-0.13, 0.04, 0.056), (0.070, 0.052, 0.042), (0.0, 0.0, -18.0)),
        ((-0.05, 0.02, 0.072), (0.082, 0.068, 0.058), (0.0, 0.0, -6.0)),
        ((0.04, -0.01, 0.078), (0.088, 0.072, 0.062), (0.0, 0.0, 10.0)),
        ((0.125, -0.035, 0.086), (0.072, 0.062, 0.058), (0.0, -12.0, 18.0)),
    ]
    for idx, (c, r, rot) in enumerate(segs):
        parts.append(mp.create_part(f"Slug_{tier}_Body_{idx}", _bm_ellipsoid(c, r, rot), shell, col, 0.0, sharp_angle_deg=60.0))

    # Glowing dorsal crystal spines & twin antennae stalks
    for idx in range(spine_count):
        t = -0.09 + (0.18 * idx / max(spine_count - 1, 1))
        z_base = 0.115 - abs(t) * 0.15
        parts.append(mp.create_part(f"Slug_{tier}_Spine_{idx}", _bm_crystal_prism((t, 0.01 * math.sin(idx), z_base), 0.024, 0.085, 5, (-12.0 * idx + 15.0, -8.0, 18.0 * idx)), glow, col, 0.001))

    for side in (-1.0, 1.0):
        parts.append(mp.create_part(f"Slug_{tier}_Stalk_{side}", mp.bm_beam((0.165, -0.04 + side * 0.022, 0.105), (0.215, -0.05 + side * 0.048, 0.165), 0.014, 0.014), shell, col, 0.002))
        parts.append(mp.create_part(f"Slug_{tier}_EyeOrb_{side}", _bm_ellipsoid((0.218, -0.05 + side * 0.050, 0.168), (0.020, 0.020, 0.020)), glow, col, 0.0, sharp_angle_deg=60.0))

    _finalize_item(f"SM_FF_PowerSlug_{tier}", parts, col, oak, icon_name, (0.76, -0.80, 0.62), 0.09)


def build_power_shard() -> None:
    """Faceted cyan arcane focus crystal clasped inside filigree brass & Sun-Gold containment prongs."""
    col, mats = _setup_item_scene()
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Shard_CoreTop", _bm_crystal_prism((0.0, 0.0, 0.155), 0.072, 0.175, 6), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Shard_CoreBot", _bm_crystal_prism((0.0, 0.0, 0.155), 0.072, 0.140, 6, (180.0, 0.0, 0.0)), cyan, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Shard_Collar", mp.bm_tube_ring((0.0, 0.0, 0.155), 0.095, 0.072, 0.030, 12, "Z"), gold, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Shard_Foot", mp.bm_frustum(0.0, 0.036, 0.125, 0.125, 0.095, 0.095), brass, col, 0.004, bevel_segments=1))

    for k in range(3):
        th = k * (2.0 * math.pi / 3.0)
        p0 = (0.092 * math.cos(th), 0.092 * math.sin(th), 0.035)
        p1 = (0.098 * math.cos(th), 0.098 * math.sin(th), 0.245)
        parts.append(mp.create_part(f"Shard_Claw_{k}", mp.bm_beam(p0, p1, 0.022, 0.022), brass, col, 0.002, bevel_segments=1))

    _finalize_item("SM_FF_PowerShard", parts, col, brass, "T_Icon_PowerShard", (0.76, -0.80, 0.64), 0.16)


def build_mycelia() -> None:
    """Trio of pale shelf-cap forest fungi bundled tightly with leather twine on an oak sprig."""
    col, mats = _setup_item_scene()
    cap_mat = mats["M_FF_SailCanvas"]
    stem_mat = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    moss = mats["M_FF_PatinaCopper"]
    parts: list[bpy.types.Object] = []

    mush = [
        ((0.0, 0.0, 0.0), 0.155, 0.22, (4.0, -4.0, 0.0)),
        ((-0.11, -0.05, 0.0), 0.115, 0.16, (-14.0, -16.0, 28.0)),
        ((0.10, 0.06, 0.0), 0.105, 0.145, (15.0, 18.0, -24.0)),
    ]
    for idx, (base, rad, h, rot) in enumerate(mush):
        parts.append(mp.create_part(f"Myc_Stem_{idx}", mp.bm_cylinder((base[0], base[1], h * 0.45), rad * 0.25, h * 0.9, 10, "Z", radius2=rad * 0.18), stem_mat, col, 0.002))
        parts.append(mp.create_part(f"Myc_Cap_{idx}", _bm_ellipsoid((base[0], base[1], h * 0.92), (rad, rad * 0.92, rad * 0.42), rot, 14, 7), cap_mat, col, 0.0, sharp_angle_deg=60.0))
        parts.append(mp.create_part(f"Myc_Gills_{idx}", mp.bm_cylinder((base[0], base[1], h * 0.85), rad * 0.68, 0.016, 12, "Z"), leather, col, 0.001))
    parts.append(mp.create_part("Myc_RootPad", mp.bm_cylinder((0.0, 0.0, 0.016), 0.15, 0.032, 12, "Z"), moss, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Myc_Tie", mp.bm_tube_ring((0.0, 0.0, 0.062), 0.092, 0.075, 0.020, 14, "Z"), leather, col, 0.002))

    _finalize_item("SM_FF_Mycelia", parts, col, cap_mat, "T_Icon_Mycelia", (0.78, -0.82, 0.64), 0.13)


def build_fungal_fabric() -> None:
    """Rolled bolt of pale woven Fungal Fabric secured with twin leather belts & brass buckles."""
    col, mats = _setup_item_scene()
    cloth = mats["M_FF_SailCanvas"]
    leather = mats["M_FF_Leather"]
    brass = mats["M_FF_Brass"]
    oak = mats["M_FF_WarmOak"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Fab_CoreTube", mp.bm_cylinder((0.0, 0.0, 0.12), 0.042, 0.56, 12, "X"), oak, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Fab_BoltRoll", mp.bm_cylinder((0.0, 0.0, 0.12), 0.115, 0.48, 18, "X"), cloth, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    # Unfurled trailing tail flap curving forward
    parts.append(mp.create_part("Fab_TailFlap", mp.bm_box((0.0, -0.145, 0.022), (0.46, 0.22, 0.024)), cloth, col, 0.004, bevel_segments=1))
    for bx in (-0.14, 0.14):
        parts.append(mp.create_part(f"Fab_Belt_{bx:.2f}", mp.bm_tube_ring((bx, 0.0, 0.12), 0.124, 0.106, 0.034, 18, "X"), leather, col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"Fab_Buckle_{bx:.2f}", mp.bm_box((bx, -0.122, 0.12), (0.044, 0.020, 0.052)), brass, col, 0.003, bevel_segments=1))

    _finalize_item("SM_FF_FungalFabric", parts, col, cloth, "T_Icon_FungalFabric", (0.86, -0.92, 0.72), 0.11)


def build_breath_ward_filter() -> None:
    """Brass & wrought-iron apothecary charcoal filter canister with perforated intake grille."""
    col, mats = _setup_item_scene()
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    cloth = mats["M_FF_SailCanvas"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("BWF_Body", mp.bm_cylinder((0.0, 0.0, 0.115), 0.165, 0.20, 18, "Z"), iron, col, 0.005, bevel_segments=1, sharp_angle_deg=55.0))
    parts.append(mp.create_part("BWF_BotRim", mp.bm_tube_ring((0.0, 0.0, 0.020), 0.175, 0.145, 0.036, 18, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("BWF_TopRim", mp.bm_tube_ring((0.0, 0.0, 0.215), 0.175, 0.130, 0.038, 18, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("BWF_ClothPad", mp.bm_cylinder((0.0, 0.0, 0.220), 0.132, 0.022, 16, "Z"), cloth, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("BWF_GrilleCross1", mp.bm_box((0.0, 0.0, 0.236), (0.26, 0.024, 0.016)), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("BWF_GrilleCross2", mp.bm_box((0.0, 0.0, 0.236), (0.024, 0.26, 0.016)), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("BWF_CenterSeal", mp.bm_cylinder((0.0, 0.0, 0.244), 0.038, 0.018, 10, "Z"), emerald, col, 0.002))

    _finalize_item("SM_FF_BreathWardFilter", parts, col, iron, "T_Icon_BreathWardFilter", (0.76, -0.80, 0.66), 0.13)


def build_paleberry() -> None:
    """Cluster of plump ruby-blushed Paleberries nestled on leaves inside an oak foraging dish."""
    col, mats = _setup_item_scene()
    oak = mats["M_FF_WarmOak"]
    leaf = mats["M_FF_PatinaCopper"]
    berry = mats["MI_FF_RubyBerryGlow"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Berry_Dish", mp.bm_cylinder((0.0, 0.0, 0.020), 0.21, 0.040, 16, "Z", radius2=0.23), oak, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Berry_DishRim", mp.bm_tube_ring((0.0, 0.0, 0.036), 0.235, 0.205, 0.022, 16, "Z"), brass, col, 0.002))
    berries = [
        (0.0, 0.0, 0.11, 0.072),
        (-0.082, -0.052, 0.092, 0.062),
        (0.085, -0.042, 0.095, 0.064),
        (0.012, 0.088, 0.095, 0.062),
        (-0.075, 0.068, 0.085, 0.054),
    ]
    for idx, (bx, by, bz, br) in enumerate(berries):
        parts.append(mp.create_part(f"Berry_Fruit_{idx}", _bm_ellipsoid((bx, by, bz), (br, br, br * 0.94), u_segs=12, v_rings=8), berry, col, 0.0, sharp_angle_deg=60.0))
    for k in range(4):
        th = k * (math.pi * 0.5) + 0.4
        parts.append(mp.create_part(f"Berry_Leaf_{k}", _bm_ellipsoid((0.12 * math.cos(th), 0.12 * math.sin(th), 0.056), (0.075, 0.038, 0.012), (0.0, -14.0, math.degrees(th))), leaf, col, 0.0, sharp_angle_deg=60.0))

    _finalize_item("SM_FF_Paleberry", parts, col, oak, "T_Icon_Paleberry", (0.70, -0.74, 0.62), 0.09)


def build_beryl_nut() -> None:
    """Cluster of jewel-green shelled Beryl Nuts cradled in mahogany husks."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Nut_Dish", mp.bm_cylinder((0.0, 0.0, 0.018), 0.20, 0.036, 16, "Z"), mahogany, col, 0.004, bevel_segments=1))
    nuts = [
        ((0.00, 0.00, 0.115), (12.0, -8.0, 20.0), 1.0),
        ((-0.095, -0.045, 0.088), (-24.0, 15.0, -35.0), 0.85),
        ((0.092, 0.055, 0.090), (22.0, 18.0, 50.0), 0.85),
    ]
    for idx, (loc, rot, s) in enumerate(nuts):
        parts.append(mp.create_part(f"Nut_Core_{idx}", _bm_ellipsoid(loc, (0.060 * s, 0.054 * s, 0.078 * s), rot), emerald, col, 0.0, sharp_angle_deg=60.0))
        parts.append(mp.create_part(f"Nut_Husk_{idx}", _bm_ellipsoid((loc[0], loc[1], loc[2] - 0.028 * s), (0.072 * s, 0.066 * s, 0.046 * s), rot), mahogany, col, 0.0, sharp_angle_deg=60.0))
    parts.append(mp.create_part("Nut_Tag", mp.bm_tube_ring((0.0, 0.0, 0.022), 0.21, 0.188, 0.024, 16, "Z"), brass, col, 0.002))

    _finalize_item("SM_FF_BerylNut", parts, col, mahogany, "T_Icon_BerylNut", (0.70, -0.74, 0.62), 0.09)


def build_bacon_agaric() -> None:
    """Woodland toadstool trio with striped reddish-mahogany and cream caps on stone mossy earth."""
    col, mats = _setup_item_scene()
    mahogany = mats["M_FF_Mahogany"]
    cream = mats["M_FF_SailCanvas"]
    oak = mats["M_FF_WarmOak"]
    turf = mats["M_FF_RoughStone"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Agaric_Turf", mp.bm_cylinder((0.0, 0.0, 0.018), 0.21, 0.036, 14, "Z"), turf, col, 0.005, bevel_segments=1))
    caps = [
        ((0.0, 0.0, 0.0), 0.145, 0.24, (4.0, -5.0, 10.0)),
        ((-0.11, -0.05, 0.0), 0.095, 0.16, (-14.0, -18.0, 22.0)),
        ((0.10, 0.05, 0.0), 0.088, 0.14, (12.0, 16.0, -20.0)),
    ]
    for idx, (c, rad, h, rot) in enumerate(caps):
        parts.append(mp.create_part(f"Agaric_Stem_{idx}", mp.bm_cylinder((c[0], c[1], h * 0.45), rad * 0.24, h * 0.88, 10, "Z", radius2=rad * 0.20), cream, col, 0.002))
        parts.append(mp.create_part(f"Agaric_Cap_{idx}", _bm_ellipsoid((c[0], c[1], h * 0.90), (rad, rad, rad * 0.46), rot, 14, 7), mahogany, col, 0.0, sharp_angle_deg=60.0))
        parts.append(mp.create_part(f"Agaric_Band_{idx}", _bm_ellipsoid((c[0], c[1], h * 0.91 + rad * 0.28), (rad * 0.54, rad * 0.54, rad * 0.22), rot, 12, 6), cream, col, 0.0, sharp_angle_deg=60.0))

    _finalize_item("SM_FF_BaconAgaric", parts, col, mahogany, "T_Icon_BaconAgaric", (0.74, -0.78, 0.62), 0.13)


def main() -> int:
    _build_power_slug("Blue", "MI_FF_ArcaneCyanGlow", "M_FF_PatinaCopper", "T_Icon_PowerSlug_Blue", 4)
    _build_power_slug("Yellow", "MI_FF_SunGoldGlow", "M_FF_Brimstone", "T_Icon_PowerSlug_Yellow", 5)
    _build_power_slug("Purple", "MI_FF_AstralVioletGlow", "M_FF_DarkBasalt", "T_Icon_PowerSlug_Purple", 6)
    build_power_shard()
    build_mycelia()
    build_fungal_fabric()
    build_breath_ward_filter()
    build_paleberry()
    build_beryl_nut()
    build_bacon_agaric()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
