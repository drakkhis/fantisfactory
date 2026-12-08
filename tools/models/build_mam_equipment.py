#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Scholar's Study (MAM) Tier 0-4 Equipment (Wave 3):
  Held / Bone-Pivot Meshes (origin at grip/mount bone — NEVER grounded!):
    1. SM_FF_IronBoltLauncher     -> Equip_RebarGun_Projectile_C (Handle, -Y = forward) [Medieval Hand Crossbow]
    2. (ObjectScanner body reskinned via tools/models/build_object_scanner_reskin.py; vanilla SK_ObjectScanner_01 kept)
    3. SM_FF_AlchemicalDetonator  -> Equip_NobeliskDetonator_C (Body, +Z = plunger up)
    4. SM_FF_BrassPulleyZipline   -> Equip_Zipline_C (handle along X, +Z = pulleys up)
    5. SM_FF_HerbalElixirFlask    -> Equip_MedKit_C (single1_Joint & SM_Medkit_01 centered)
    6. SM_FF_PlagueDoctorMask     -> Equip_GasMask_C (SM_Gasmask_01 head socket offset, +X = beak forward)
    7. SM_FF_SpringGreave         -> Equip_JumpingStilts_C (single1_Joint cuff at Z=0, foot at Z=-0.55)

  Conveyor / Item Meshes & Icons (centered XY and grounded Z=0):
    - SM_FF_PlagueDoctorMask_Item -> T_Icon_PlagueDoctorMask_{256,512}
    - SM_FF_SpringGreaves_Item    -> T_Icon_SpringGreaves_{256,512}
    - SM_FF_GliderCanopy_Item     -> T_Icon_GliderCanopy_{256,512} (Desc_Parachute_C item only)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_equipment.py
"""

from __future__ import annotations

import argparse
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

EQUIP_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "equipment"
ITEM_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "equipment"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

EQUIP_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ITEM_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ICON_DIR.mkdir(parents=True, exist_ok=True)
BLEND_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

EQUIP_LIGHTS = [
    ("Studio_Key_Light", Vector((1.15, -1.30, 1.55)), 160.0, 1.0),
    ("Studio_Fill_Light", Vector((-1.25, -0.95, 0.90)), 80.0, 1.5),
    ("Studio_Rim_Light", Vector((-0.75, 1.25, 1.35)), 120.0, 1.1),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _bm_crystal_prism(
    center: tuple[float, float, float],
    radius: float,
    height: float,
    sides: int = 6,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    base_h = height * 0.65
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


def _bm_tapered_sweep(
    samples: list[tuple[tuple[float, float, float], float, float]],
    sides: int = 4,
    up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> bmesh.types.BMesh:
    """Closed tapered polygonal sweep along [(pos, half_w, half_h), ...] with flat quad profiles."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    n = len(samples)
    up_v = Vector(up_hint)
    for i, (pos, hw, hh) in enumerate(samples):
        p = Vector(pos)
        if i == 0:
            tangent = (Vector(samples[1][0]) - p).normalized()
        elif i == n - 1:
            tangent = (p - Vector(samples[-2][0])).normalized()
        else:
            tangent = (Vector(samples[i + 1][0]) - Vector(samples[i - 1][0])).normalized()
        use_up = up_v if abs(tangent.dot(up_v)) < 0.92 else Vector((1.0, 0.0, 0.0))
        right = tangent.cross(use_up).normalized()
        binorm = right.cross(tangent).normalized()
        ring = []
        if sides == 4:
            for cr, cb in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
                ring.append(bm.verts.new(p + right * (cr * hw) + binorm * (cb * hh)))
        else:
            for s in range(sides):
                th = 2.0 * math.pi * s / float(sides)
                ring.append(bm.verts.new(p + right * (hw * math.cos(th)) + binorm * (hh * math.sin(th))))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _compute_bounds(parts: list[bpy.types.Object]) -> tuple[list[float], list[float], tuple[float, float, float], tuple[float, float, float]]:
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.06), max(mx[1] - mn[1], 0.06), max(mx[2] - mn[2], 0.06))
    return mn, mx, ucx_c, ucx_s


def _export_asset(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    fbx_path: Path,
    icon_name: str | None,
    cam_loc: tuple[float, float, float],
    target: tuple[float, float, float],
    cam_lens: float = 52.0,
    ground_z0: bool = False,
) -> None:
    if ground_z0:
        mp.center_xy_and_ground_z0(parts)
    mn, mx, ucx_c, ucx_s = _compute_bounds(parts)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris}, min=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f}) max=({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
    if tris > 5000:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds 5,000 budget!")

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector(target),
        lights=EQUIP_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=fbx_path,
        icon_256=ICON_DIR / f"{icon_name}_256.png" if icon_name else None,
        icon_512=ICON_DIR / f"{icon_name}_512.png" if icon_name else None,
        cam_lens=cam_lens,
        texels_per_meter=2.0,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def build_iron_bolt_launcher() -> None:
    """
    Medieval Oak, Mahogany & Forged-Steel Hand Crossbow (Desc_RebarGunProjectile_C / Equip_RebarGun_Projectile_C).
    Axis contract matching SK_RebarGun_01.glb Handle=(0,0,0):
      -Y = FORWARD (muzzle), +Y = BACKWARD (buttstock), +Z = UP, ±X = LEFT/RIGHT.
    """
    col, mats = _setup_scene()
    mahogany = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    iron = mats["M_FF_WroughtIron"]
    steel = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    # 1. Ergonomic leather-wrapped pistol grip centered cleanly at Handle=(0,0,0)
    parts.append(mp.create_part("XBow_GripCore", mp.bm_beam((0.0, -0.004, 0.036), (0.0, 0.022, -0.100), 0.032, 0.042), oak, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("XBow_GripWrap", mp.bm_beam((0.0, 0.000, 0.020), (0.0, 0.018, -0.082), 0.035, 0.044), leather, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("XBow_Pommel", mp.bm_box((0.0, 0.024, -0.106), (0.040, 0.052, 0.020), rot_deg=(-12.0, 0.0, 0.0)), brass, col, 0.003, bevel_segments=1))

    # Forged iron trigger guard loop & curved brass trigger lever in front (-Y) of Handle
    parts.append(mp.create_part("XBow_TGuardF", mp.bm_beam((0.0, -0.068, 0.036), (0.0, -0.062, -0.026), 0.012, 0.012), iron, col, 0.002))
    parts.append(mp.create_part("XBow_TGuardB", mp.bm_beam((0.0, -0.062, -0.026), (0.0, -0.010, -0.024), 0.012, 0.012), iron, col, 0.002))
    parts.append(mp.create_part("XBow_Trigger", mp.bm_beam((0.0, -0.036, 0.036), (0.0, -0.032, 0.002), 0.008, 0.014), brass, col, 0.001))

    # 2. Horizontal mahogany crossbow tiller/stock running backward (+Y=+0.10) to iron nose (-Y=-0.255)
    parts.append(mp.create_part("XBow_TillerMain", mp.bm_box((0.0, -0.080, 0.058), (0.048, 0.345, 0.044)), mahogany, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("XBow_ButtCap", mp.bm_box((0.0, 0.095, 0.054), (0.052, 0.024, 0.058)), brass, col, 0.003, bevel_segments=1))
    # Flight track bed & brass bolt guide rails on top of tiller
    parts.append(mp.create_part("XBow_FlightRailL", mp.bm_box((-0.016, -0.125, 0.083), (0.012, 0.25, 0.010)), brass, col, 0.0015, bevel_segments=1))
    parts.append(mp.create_part("XBow_FlightRailR", mp.bm_box((0.016, -0.125, 0.083), (0.012, 0.25, 0.010)), brass, col, 0.0015, bevel_segments=1))
    parts.append(mp.create_part("XBow_BrassNut", mp.bm_cylinder((0.0, -0.015, 0.082), 0.019, 0.034, 12, "X"), gold, col, 0.002))
    # Rear brass spring catch & side winding pins (+Y)
    parts.append(mp.create_part("XBow_CockingBar", mp.bm_cylinder((0.0, 0.032, 0.068), 0.010, 0.082, 8, "X"), brass, col, 0.0015))
    parts.append(mp.create_part("XBow_SidePlates", mp.bm_box((0.0, -0.02, 0.060), (0.056, 0.080, 0.036)), iron, col, 0.002, bevel_segments=1))

    # 3. Massive forged-iron nose prod socket (Y=-0.245) & arched front foot-stirrup loop
    parts.append(mp.create_part("XBow_NoseSocket", mp.bm_box((0.0, -0.242, 0.062), (0.064, 0.048, 0.056)), iron, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("XBow_LashingBand", mp.bm_box((0.0, -0.238, 0.064), (0.072, 0.022, 0.062)), brass, col, 0.002, bevel_segments=1))
    # Foot stirrup projecting cleanly ahead (-Y = -0.26..-0.325)
    for sx in (-0.032, 0.032):
        parts.append(mp.create_part(f"XBow_StirrupArm_{sx:.2f}", mp.bm_beam((sx, -0.250, 0.060), (sx, -0.312, 0.058), 0.010, 0.010), iron, col, 0.0015))
    parts.append(mp.create_part("XBow_StirrupCross", mp.bm_beam((-0.034, -0.312, 0.058), (0.034, -0.312, 0.058), 0.012, 0.012), iron, col, 0.0015))

    # 4. Graceful wide continuous curved laminated Mithril-Steel & Brass recurve bow limbs (prod)
    for sx in (-1.0, 1.0):
        limb_samples = [
            ((sx * 0.024, -0.242, 0.064), 0.013, 0.018),
            ((sx * 0.085, -0.236, 0.066), 0.012, 0.017),
            ((sx * 0.146, -0.208, 0.068), 0.011, 0.015),
            ((sx * 0.194, -0.165, 0.070), 0.0095, 0.013),
            ((sx * 0.224, -0.126, 0.072), 0.0085, 0.011),
        ]
        parts.append(mp.create_part(f"XBow_Prod_{sx}", _bm_tapered_sweep(limb_samples, 4), steel, col, 0.0, sharp_angle_deg=50.0))
        parts.append(mp.create_part(f"XBow_Nock_{sx}", mp.bm_beam((sx * 0.222, -0.128, 0.072), (sx * 0.242, -0.138, 0.073), 0.022, 0.018), brass, col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"XBow_ProdCollar_{sx}", mp.bm_box((sx * 0.088, -0.236, 0.066), (0.018, 0.028, 0.036), rot_deg=(0.0, 0.0, sx * -16.0)), leather, col, 0.002))
        parts.append(mp.create_part(f"XBow_String_{sx}", mp.bm_beam((sx * 0.236, -0.133, 0.074), (0.0, -0.015, 0.078), 0.0055, 0.0055), leather, col, 0.001))

    # 5. Loaded Wrought-Iron Crossbow Bolt sitting ready in the top flight groove!
    parts.append(mp.create_part("XBow_LoadedShaft", mp.bm_cylinder((0.0, -0.145, 0.086), 0.0085, 0.27, 10, "Y"), oak, col, 0.0015))
    parts.append(mp.create_part("XBow_LoadedHead", _bm_crystal_prism((0.0, -0.268, 0.086), 0.016, 0.068, 4, (90.0, 45.0, 0.0)), iron, col, 0.001))
    for vz in (-0.010, 0.010):
        parts.append(mp.create_part(f"XBow_LoadedFletch_{vz:.2f}", mp.bm_box((vz, -0.048, 0.088), (0.004, 0.042, 0.016), rot_deg=(0.0, vz * 1800.0, 0.0)), brass, col, 0.001))

    _export_asset(
        "SM_FF_IronBoltLauncher", parts, col, iron,
        EQUIP_EXPORT_DIR / "SM_FF_IronBoltLauncher.fbx",
        "T_Icon_IronBoltLauncher",
        cam_loc=(0.46, -0.52, 0.34), target=(0.0, -0.11, 0.03), cam_lens=52.0, ground_z0=False,
    )


def build_alchemical_detonator() -> None:
    """
    NOTE: Superseded in Phase 3 by build_arcane_grimoire() in tools/models/build_phase3_equipment.py
    which exports the Arcane Grimoire Spellbook directly to SM_FF_AlchemicalDetonator.fbx.
    Mahogany & Forged-Iron Nobelisk Trigger Plunger Box (BP_EquipmentDescriptorNobeliskDetonator_C / Equip_NobeliskDetonator_C).
    Origin Body=(0,0,0), brass T-handle rising up along +Z to +0.23.
    """
    col, mats = _setup_scene()
    mahogany, iron, brass, copper, ember, leather = (
        mats["M_FF_Mahogany"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"],
        mats["M_FF_Copper"], mats["M_FF_EmberGlow"], mats["M_FF_Leather"],
    )
    parts = []
    parts.append(mp.create_part("Det_Box", mp.bm_box((0.0, 0.0, 0.010), (0.105, 0.088, 0.178)), mahogany, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Det_BotCap", mp.bm_box((0.0, 0.0, -0.078), (0.114, 0.096, 0.024)), iron, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Det_TopCap", mp.bm_box((0.0, 0.0, 0.100), (0.116, 0.098, 0.028)), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Det_SparkRune", mp.bm_box((0.0, 0.0, 0.015), (0.044, 0.092, 0.056)), ember, col, 0.002))
    parts.append(mp.create_part("Det_Collar", mp.bm_cylinder((0.0, 0.0, 0.128), 0.026, 0.032, 12, "Z"), iron, col, 0.002))
    parts.append(mp.create_part("Det_Rod", mp.bm_cylinder((0.0, 0.0, 0.175), 0.014, 0.092, 10, "Z"), copper, col, 0.0015))
    parts.append(mp.create_part("Det_TBar", mp.bm_cylinder((0.0, 0.0, 0.222), 0.018, 0.118, 12, "X"), brass, col, 0.002, bevel_segments=1))
    for sx in (-0.058, 0.058):
        parts.append(mp.create_part(f"Det_TKnob_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.222), 0.022, 0.018, 10, "X"), leather, col, 0.002))

    _export_asset(
        "SM_FF_AlchemicalDetonator", parts, col, iron,
        EQUIP_EXPORT_DIR / "SM_FF_AlchemicalDetonator.fbx",
        "T_Icon_AlchemicalDetonator",
        cam_loc=(0.46, -0.50, 0.24), target=(0.0, 0.0, 0.07), cam_lens=52.0, ground_z0=False,
    )


def build_brass_pulley_zipline() -> None:
    """
    Twin-Wheel Brass Conduit-Glide Pulley Hook (BP_EqDescZipLine_C / Equip_Zipline_C).
    Origin handle=(0,0,0) along X axis, twin pulley jaws extending +Z to +0.225.
    """
    col, mats = _setup_scene()
    leather, iron, brass, steel, gold, cyan = (
        mats["M_FF_Leather"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"],
        mats["M_FF_MithrilSteel"], mats["M_FF_SunGold"], mats["MI_FF_ArcaneCyanGlow"],
    )
    parts = []
    parts.append(mp.create_part("Zip_Grip", mp.bm_cylinder((0.0, 0.0, 0.0), 0.022, 0.135, 12, "X"), leather, col, 0.002, bevel_segments=1))
    for sx in (-0.068, 0.068):
        parts.append(mp.create_part(f"Zip_StrutA_{sx:.2f}", mp.bm_beam((sx, 0.0, 0.0), (sx * 1.15, 0.0, 0.088), 0.024, 0.020), iron, col, 0.002))
        parts.append(mp.create_part(f"Zip_JawArm_{sx:.2f}", mp.bm_beam((sx * 1.15, 0.0, 0.088), (sx * 0.85, 0.0, 0.210), 0.028, 0.024), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("Zip_Yoke", mp.bm_box((0.0, 0.0, 0.088), (0.165, 0.040, 0.044)), iron, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Zip_WardCore", _bm_crystal_prism((0.0, 0.0, 0.105), 0.020, 0.048, 6), cyan, col, 0.001))
    parts.append(mp.create_part("Zip_Axle", mp.bm_cylinder((0.0, 0.0, 0.200), 0.014, 0.145, 10, "X"), gold, col, 0.002))
    for sx in (-0.044, 0.044):
        parts.append(mp.create_part(f"Zip_Sheave_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.200), 0.044, 0.016, 0.022, 16, "X"), steel, col, 0.002))

    _export_asset(
        "SM_FF_BrassPulleyZipline", parts, col, brass,
        EQUIP_EXPORT_DIR / "SM_FF_BrassPulleyZipline.fbx",
        "T_Icon_BrassPulleyZipline",
        cam_loc=(0.44, -0.48, 0.24), target=(0.0, 0.0, 0.10), cam_lens=52.0, ground_z0=False,
    )


def build_herbal_elixir_flask() -> None:
    """
    Brass-Caged Apothecary Restorative Elixir Flask (Desc_Medkit_C / Equip_MedKit_C).
    Origin matches SM_Medkit_01 / SK_Medkit bbox center=(-0.036, 0.0, 0.0).
    """
    col, mats = _setup_scene()
    brass, leather, oak, emerald, ruby = (
        mats["M_FF_Brass"], mats["M_FF_Leather"], mats["M_FF_WarmOak"],
        mats["MI_FF_EmeraldRuneGlow"], mats["MI_FF_RubyBerryGlow"],
    )
    parts = []
    cx = -0.036
    parts.append(mp.create_part("Elix_Base", mp.bm_cylinder((cx, 0.0, -0.092), 0.056, 0.026, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Elix_Vial", mp.bm_cylinder((cx, 0.0, -0.005), 0.048, 0.148, 14, "Z", radius2=0.042), emerald, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Elix_Crown", mp.bm_cylinder((cx, 0.0, 0.072), 0.052, 0.024, 12, "Z"), brass, col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("Elix_Cork", mp.bm_cylinder((cx, 0.0, 0.095), 0.026, 0.026, 10, "Z"), oak, col, 0.002))
    parts.append(mp.create_part("Elix_WaxSeal", mp.bm_cylinder((cx, -0.045, 0.042), 0.020, 0.012, 10, "Y"), ruby, col, 0.001))
    for k in range(4):
        th = k * (math.pi * 0.5) + 0.785
        parts.append(mp.create_part(f"Elix_Cage_{k}", mp.bm_beam((cx + 0.050 * math.cos(th), 0.050 * math.sin(th), -0.082), (cx + 0.048 * math.cos(th), 0.048 * math.sin(th), 0.068), 0.011, 0.011), brass, col, 0.0015))
    parts.append(mp.create_part("Elix_HandStrap", mp.bm_box((0.020, 0.0, 0.0), (0.020, 0.044, 0.128)), leather, col, 0.002))
    for sz in (-0.056, 0.056):
        parts.append(mp.create_part(f"Elix_StrapLug_{sz:.2f}", mp.bm_box((0.002, 0.0, sz), (0.042, 0.036, 0.018)), brass, col, 0.002))

    _export_asset(
        "SM_FF_HerbalElixirFlask", parts, col, brass,
        EQUIP_EXPORT_DIR / "SM_FF_HerbalElixirFlask.fbx",
        "T_Icon_HerbalElixirFlask",
        cam_loc=(0.38, -0.44, 0.14), target=(cx, 0.0, 0.0), cam_lens=52.0, ground_z0=False,
    )


def _assemble_plague_mask_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """Build Medieval Leather & Brass Plague Doctor Mask protruding forward along +X."""
    leather = mats["M_FF_Leather"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    parts = []
    # Fitted leather mask cowl curving gently around face
    parts.append(mp.create_part("Mask_Hood", mp.bm_frustum(-0.062, 0.056, 0.042, 0.088, 0.038, 0.080, cx=0.098), leather, col, 0.006, bevel_segments=1))
    # Pointed hooked tapered 8-sided Plague Doctor beak projecting cleanly +X out to 0.270
    beak_samples = [
        ((0.105, 0.0, -0.008), 0.044, 0.046),
        ((0.165, 0.0, -0.024), 0.032, 0.034),
        ((0.220, 0.0, -0.046), 0.020, 0.022),
        ((0.268, 0.0, -0.074), 0.011, 0.012),
    ]
    parts.append(mp.create_part("Mask_Beak", _bm_tapered_sweep(beak_samples, 8), leather, col, 0.0, sharp_angle_deg=55.0))
    parts.append(mp.create_part("Mask_BeakTip", mp.bm_cylinder((0.265, 0.0, -0.072), 0.013, 0.020, 8, "X"), copper, col, 0.0015))
    parts.append(mp.create_part("Mask_Seam", mp.bm_beam((0.118, 0.0, 0.022), (0.258, 0.0, -0.056), 0.009, 0.012), brass, col, 0.001))
    # Twin emerald alchemy glass goggles
    for sy in (-0.050, 0.050):
        parts.append(mp.create_part(f"Mask_Rim_{sy:.2f}", mp.bm_tube_ring((0.130, sy, 0.022), 0.034, 0.025, 0.020, 14, "X"), brass, col, 0.002))
        parts.append(mp.create_part(f"Mask_Lens_{sy:.2f}", mp.bm_cylinder((0.133, sy, 0.022), 0.026, 0.014, 12, "X"), emerald, col, 0.001))
    # Leather cheek straps
    for sy in (-0.088, 0.088):
        parts.append(mp.create_part(f"Mask_Strap_{sy:.2f}", mp.bm_beam((0.088, sy, 0.012), (0.012, sy * 0.92, 0.012), 0.016, 0.011), leather, col, 0.002))
    return parts


def build_plague_doctor_mask() -> None:
    col, mats = _setup_scene()
    parts = _assemble_plague_mask_parts(col, mats)
    _export_asset(
        "SM_FF_PlagueDoctorMask", parts, col, mats["M_FF_Leather"],
        EQUIP_EXPORT_DIR / "SM_FF_PlagueDoctorMask.fbx",
        None,
        cam_loc=(0.48, -0.40, 0.14), target=(0.14, 0.0, -0.01), cam_lens=52.0, ground_z0=False,
    )


def build_plague_doctor_mask_item() -> None:
    col, mats = _setup_scene()
    parts = _assemble_plague_mask_parts(col, mats)
    rot = Euler((0.0, 0.0, math.radians(-55.0)), "XYZ").to_matrix().to_4x4()
    for obj in parts:
        obj.data.transform(rot)
    # Center stand directly under transformed mask hood!
    cx, cy = 0.062, -0.088
    parts.append(mp.create_part("MaskItem_Tray", mp.bm_cylinder((cx + 0.03, cy - 0.03, -0.145), 0.160, 0.024, 16, "Z"), mats["M_FF_WarmOak"], col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("MaskItem_Stand", mp.bm_cylinder((cx, cy, -0.092), 0.016, 0.095, 10, "Z"), mats["M_FF_Brass"], col, 0.002))
    _export_asset(
        "SM_FF_PlagueDoctorMask_Item", parts, col, mats["M_FF_Leather"],
        ITEM_EXPORT_DIR / "SM_FF_PlagueDoctorMask_Item.fbx",
        "T_Icon_PlagueDoctorMask",
        cam_loc=(0.56, -0.58, 0.42), target=(0.0, 0.0, 0.09), cam_lens=52.0, ground_z0=True,
    )


def _assemble_single_greave(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], ox: float = 0.0) -> list[bpy.types.Object]:
    """Build single Mithril-Steel & Brass Spring Greave cleanly (< 1,500 tris so pair stays < 3,000 tris)."""
    steel = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    leather = mats["M_FF_Leather"]
    iron = mats["M_FF_WroughtIron"]
    parts = []
    # Upper shin cuff around knee/calf at (ox, 0, -0.015)
    parts.append(mp.create_part(f"Greave_Cuff_{ox:.2f}", mp.bm_tube_ring((ox, 0.0, -0.015), 0.092, 0.072, 0.092, 10, "Z"), steel, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part(f"Greave_Strap_{ox:.2f}", mp.bm_tube_ring((ox, 0.0, -0.015), 0.098, 0.088, 0.030, 10, "Z"), leather, col, 0.0))
    # Continuous swept brass C-spring blade from cuff rear -> Y=+0.295 at Z=-0.28 -> heel sole
    spring_samples = [
        ((ox, 0.078, -0.025), 0.016, 0.012),
        ((ox, 0.215, -0.125), 0.016, 0.012),
        ((ox, 0.292, -0.280), 0.016, 0.012),
        ((ox, 0.220, -0.435), 0.015, 0.011),
        ((ox, 0.040, -0.525), 0.014, 0.011),
    ]
    parts.append(mp.create_part(f"Greave_Spring_{ox:.2f}", _bm_tapered_sweep(spring_samples, 4, up_hint=(1.0, 0.0, 0.0)), brass, col, 0.0, sharp_angle_deg=55.0))
    # Front shin strut & lower ankle collar bolted to strut
    parts.append(mp.create_part(f"Greave_FrontStrut_{ox:.2f}", mp.bm_beam((ox, -0.052, -0.05), (ox, -0.018, -0.522), 0.022, 0.022), iron, col, 0.0))
    parts.append(mp.create_part(f"Greave_Ankle_{ox:.2f}", mp.bm_tube_ring((ox, 0.012, -0.39), 0.064, 0.048, 0.028, 10, "Z"), leather, col, 0.0))
    parts.append(mp.create_part(f"Greave_AnkleStay_{ox:.2f}", mp.bm_box((ox, -0.014, -0.39), (0.026, 0.060, 0.022)), iron, col, 0.0))
    parts.append(mp.create_part(f"Greave_Sole_{ox:.2f}", mp.bm_box((ox, -0.005, -0.538), (0.11, 0.18, 0.032)), iron, col, 0.003, bevel_segments=1))
    return parts


def build_spring_greave() -> None:
    col, mats = _setup_scene()
    parts = _assemble_single_greave(col, mats, 0.0)
    _export_asset(
        "SM_FF_SpringGreave", parts, col, mats["M_FF_MithrilSteel"],
        EQUIP_EXPORT_DIR / "SM_FF_SpringGreave.fbx",
        None,
        cam_loc=(0.82, -0.78, -0.10), target=(0.0, 0.09, -0.26), cam_lens=50.0, ground_z0=False,
    )


def build_spring_greaves_item() -> None:
    col, mats = _setup_scene()
    parts = _assemble_single_greave(col, mats, -0.115) + _assemble_single_greave(col, mats, 0.115)
    _export_asset(
        "SM_FF_SpringGreaves_Item", parts, col, mats["M_FF_MithrilSteel"],
        ITEM_EXPORT_DIR / "SM_FF_SpringGreaves_Item.fbx",
        "T_Icon_SpringGreaves",
        cam_loc=(0.95, -0.95, 0.72), target=(0.0, 0.06, 0.28), cam_lens=50.0, ground_z0=True,
    )


def _bm_parachute_canopy(
    base_z: float = 0.48,
    dome_height: float = 0.27,
    rim_radius: float = 0.42,
    vent_radius: float = 0.065,
    thickness: float = 0.015,
    gores: int = 8,
    sub_per_gore: int = 2,
    rings: int = 4,
) -> bmesh.types.BMesh:
    """Build a watertight billowing scalloped parachute canopy dome shell with outward normals."""
    bm = bmesh.new()
    segs = gores * sub_per_gore
    outer_rings: list[list[bmesh.types.BMVert]] = []
    inner_rings: list[list[bmesh.types.BMVert]] = []

    for ri in range(rings + 1):
        t = ri / float(rings)
        phi = t * (math.pi * 0.5)
        r_base = vent_radius + (rim_radius - vent_radius) * math.cos(phi) ** 0.88
        z_base = base_z + dome_height * math.sin(phi) ** 0.92
        o_ring: list[bmesh.types.BMVert] = []
        i_ring: list[bmesh.types.BMVert] = []
        for si in range(segs):
            th = 2.0 * math.pi * si / float(segs)
            gore_phase = (si % sub_per_gore) / float(sub_per_gore)
            billow = math.sin(gore_phase * math.pi)
            r_puff = 0.032 * billow * (1.0 - 0.65 * t)
            z_scallop = 0.024 * billow * (1.0 - t) ** 1.4
            ro = r_base + r_puff
            zo = z_base + z_scallop
            nx = math.cos(th) * math.cos(phi)
            ny = math.sin(th) * math.cos(phi)
            nz = math.sin(phi)
            o_ring.append(bm.verts.new((ro * math.cos(th), ro * math.sin(th), zo)))
            i_ring.append(bm.verts.new((ro * math.cos(th) - nx * thickness, ro * math.sin(th) - ny * thickness, zo - nz * thickness)))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)

    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((outer_rings[ri][si], outer_rings[ri][sn], outer_rings[ri + 1][sn], outer_rings[ri + 1][si]))
            bm.faces.new((inner_rings[ri][sn], inner_rings[ri][si], inner_rings[ri + 1][si], inner_rings[ri + 1][sn]))

    for si in range(segs):
        sn = (si + 1) % segs
        bm.faces.new((inner_rings[0][si], inner_rings[0][sn], outer_rings[0][sn], outer_rings[0][si]))
        bm.faces.new((outer_rings[rings][si], outer_rings[rings][sn], inner_rings[rings][sn], inner_rings[rings][si]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_glider_canopy_item() -> None:
    """Open billowing Renaissance Silk Parachute Canopy over a leather & brass harness pack (Desc_Parachute_C)."""
    col, mats = _setup_scene()
    cloth, oak, leather, brass = mats["M_FF_SailCanvas"], mats["M_FF_WarmOak"], mats["M_FF_Leather"], mats["M_FF_Brass"]
    parts = []

    base_z, dome_h, rim_r, vent_r, gores = 0.48, 0.27, 0.42, 0.065, 8
    parts.append(mp.create_part(
        "Para_Canopy",
        _bm_parachute_canopy(base_z=base_z, dome_height=dome_h, rim_radius=rim_r, vent_radius=vent_r, thickness=0.015, gores=gores, sub_per_gore=2, rings=4),
        cloth, col, bevel_width=0.0,
    ))
    parts.append(mp.create_part(
        "Para_ApexRing",
        mp.bm_tube_ring((0.0, 0.0, base_z + dome_h + 0.004), vent_r + 0.018, vent_r - 0.012, 0.024, 16, "Z"),
        brass, col, 0.002,
    ))
    rim_points: list[tuple[float, float, float]] = []
    for k in range(gores):
        th = 2.0 * math.pi * k / float(gores)
        ct, st = math.cos(th), math.sin(th)
        pts_m = []
        for ri in range(4):
            t = ri / 3.0
            phi = t * (math.pi * 0.5)
            r_b = vent_r + (rim_r - vent_r) * math.cos(phi) ** 0.88 + 0.005
            z_b = base_z + dome_h * math.sin(phi) ** 0.92 + 0.005
            pts_m.append((r_b * ct, r_b * st, z_b))
        rim_points.append((rim_r * ct, rim_r * st, base_z))
        for si in range(3):
            parts.append(mp.create_part(f"Para_Rib_{k}_{si}", mp.bm_beam(pts_m[si], pts_m[si + 1], 0.016, 0.012), oak, col, 0.0))
        parts.append(mp.create_part(f"Para_RimRing_{k}", mp.bm_cylinder((rim_r * ct, rim_r * st, base_z - 0.004), 0.016, 0.016, 8, "Z"), brass, col, 0.0))

    parts.append(mp.create_part("Para_PackBody", mp.bm_box((0.0, 0.0, 0.105), (0.24, 0.15, 0.21)), leather, col, 0.014, bevel_segments=2))
    parts.append(mp.create_part("Para_PackFlap", mp.bm_box((0.0, -0.072, 0.155), (0.22, 0.028, 0.09)), leather, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Para_CenterBuckle", mp.bm_box((0.0, -0.088, 0.120), (0.068, 0.020, 0.056)), brass, col, 0.003, bevel_segments=1))
    for sx in (-0.095, 0.095):
        parts.append(mp.create_part(f"Para_Strap_{sx:.3f}", mp.bm_box((sx, 0.0, 0.108), (0.040, 0.172, 0.224)), oak, col, 0.003, bevel_segments=1))
        parts.append(mp.create_part(f"Para_StrapBuckle_{sx:.3f}", mp.bm_box((sx, -0.090, 0.065), (0.048, 0.018, 0.036)), brass, col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"Para_DRing_{sx:.3f}", mp.bm_tube_ring((sx, 0.0, 0.225), 0.028, 0.016, 0.016, 12, "Y"), brass, col, 0.002))

    for k, rp in enumerate(rim_points):
        anchor_x = 0.095 if rp[0] >= -0.001 else -0.095
        anchor = (anchor_x, rp[1] * 0.12, 0.225)
        parts.append(mp.create_part(f"Para_Shroud_{k}", mp.bm_beam(rp, anchor, 0.011, 0.011), leather, col, 0.0))

    _export_asset(
        "SM_FF_GliderCanopy_Item", parts, col, cloth,
        ITEM_EXPORT_DIR / "SM_FF_GliderCanopy_Item.fbx",
        "T_Icon_GliderCanopy",
        cam_loc=(1.35, -1.55, 0.72), target=(0.0, 0.0, 0.38), cam_lens=50.0, ground_z0=True,
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build MAM equipment models and icons")
    parser.add_argument("--only-parachute", action="store_true", help="Build only SM_FF_GliderCanopy_Item")
    args = parser.parse_args(argv)

    if args.only_parachute:
        build_glider_canopy_item()
        return 0
    build_iron_bolt_launcher()
    build_alchemical_detonator()
    build_brass_pulley_zipline()
    build_herbal_elixir_flask()
    build_plague_doctor_mask()
    build_plague_doctor_mask_item()
    build_spring_greave()
    build_spring_greaves_item()
    build_glider_canopy_item()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
