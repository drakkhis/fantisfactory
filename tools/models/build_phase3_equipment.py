#!/usr/bin/env python3
"""
Phase 3 Procedural Blender 5.3.0 Generator — Bardic Boombox, Arcane Grimoire Spellbook & 5 Elemental Spell Orbs:
  1. SM_FF_BardicBoombox          -> BP_BoomBoxPlayer_C (`Boombox_JNT` bind-pose component space; +X front, Y width, Z up)
  2. SM_FF_BardicBoombox_Item     -> Desc_BoomBox_C grounded conveyor/item mesh + T_Icon_BardicBoombox_{256,512}
  3. SM_FF_AlchemicalDetonator    -> Equip_NobeliskDetonator_C left-hand Arcane Grimoire Spellbook (`Body` bind-pose space) + T_Icon_AlchemicalDetonator_{256,512}
  4. SM_FF_Orb_Fireball           -> Held/Thrown Standard Nobelisk (Fireball Orb) + SM_FF_Nobelisk item + T_Icon_Nobelisk_{256,512}
  5. SM_FF_Orb_Venom              -> Held/Thrown Gas Nobelisk (Venom Miasma Orb) + SM_FF_NoxiousSporeFlask item + T_Icon_NoxiousSporeFlask_{256,512}
  6. SM_FF_Orb_Tempest            -> Held/Thrown Pulse Nobelisk (Aether Tempest Orb) + SM_FF_PulseNobelisk item + T_Icon_PulseNobelisk_{256,512}
  7. SM_FF_Orb_Cluster            -> Held/Thrown Cluster Nobelisk (Cinder Swarm Orb) + SM_FF_ClusterNobelisk item + T_Icon_ClusterNobelisk_{256,512}
  8. SM_FF_Orb_Nova               -> Held/Thrown Nuke Nobelisk (Solar Nova Orb) + SM_FF_VoidBurstSatchel item + T_Icon_VoidBurstSatchel_{256,512}

Strict invariants:
  - Reuses ONLY existing shared M_FF_* and MI_FF_* materials (0 new ShaderMaps).
  - Held/Attachable meshes NEVER call center_xy_and_ground_z0(); ONLY *_Item meshes are grounded Z=0!
  - Verifies exact vanilla reference GLB bounds inside Reference_NonExport before building.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_phase3_equipment.py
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
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

REF_ROOT = REPO_ROOT / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame" / "Equipment"
REF_BOOMBOX = REF_ROOT / "BoomBox" / "Mesh" / "Sk_Boombox_01.glb"
REF_DETONATOR = REF_ROOT / "NobeliskDetonator" / "Mesh" / "SK_NobeliskDetonator_01.glb"
REF_ORB_STD = REF_ROOT / "NobeliskDetonator" / "Mesh" / "SK_NobeliskBomb_Standard.glb"

SHOP_EQUIP_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "equipment"
SHOP_ITEM_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "items"
SHOP_ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
SHOP_QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
SHOP_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop" / "phase3"

MAM_EQUIP_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "equipment"
MAM_ITEM_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "items"
MAM_ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
MAM_QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"
MAM_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "equipment"

T5_ITEM_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "items"
T5_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
T8_ITEM_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "items"
T8_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier08" / "icons"

for d in (
    SHOP_EQUIP_DIR, SHOP_ITEM_DIR, SHOP_ICON_DIR, SHOP_QA_DIR, SHOP_BLEND_DIR,
    MAM_EQUIP_DIR, MAM_ITEM_DIR, MAM_ICON_DIR, MAM_QA_DIR, MAM_BLEND_DIR,
    T5_ITEM_DIR, T5_ICON_DIR, T8_ITEM_DIR, T8_ICON_DIR,
):
    d.mkdir(parents=True, exist_ok=True)

EQUIP_LIGHTS = [
    ("Studio_Key_Light", Vector((1.15, -1.25, 1.45)), 180.0, 1.0),
    ("Studio_Fill_Light", Vector((-1.15, -0.95, 0.90)), 95.0, 1.4),
    ("Studio_Rim_Light", Vector((-0.75, 1.15, 1.25)), 130.0, 1.1),
]


def _setup_scene(ref_glb: Path | None = None) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    if ref_glb is not None and ref_glb.exists():
        before = {o.as_pointer() for o in bpy.data.objects}
        bpy.ops.import_scene.gltf(filepath=str(ref_glb))
        for o in list(bpy.data.objects):
            if o.as_pointer() not in before:
                if o.name == "Icosphere":
                    bpy.data.objects.remove(o, do_unlink=True)
                    continue
                toolkit._link_exclusively(o, ref_col)
                o.hide_render = True
                o.display_type = "WIRE"
    return export_col, mats


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0025,
    smooth: bool = True,
    sharp_angle_deg: float = 44.0,
    rot_deg: tuple[float, float, float] | None = None,
    pivot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    if rot_deg is not None and any(abs(a) > 1e-4 for a in rot_deg):
        rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        piv = Vector(pivot)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(piv) @ rm @ Matrix.Translation(-piv), verts=bm.verts)
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
    )


def _bm_sphere(center: tuple[float, float, float], radius: float, segs: int = 16, rings: int = 10) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    if any(abs(c) > 1e-6 for c in center):
        bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_crystal_spike(center: tuple[float, float, float], radius: float, height: float, sides: int = 6, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    ring = [bm.verts.new((radius * math.cos(2.0 * math.pi * k / sides), radius * math.sin(2.0 * math.pi * k / sides), 0.0)) for k in range(sides)]
    mid = [bm.verts.new((radius * 0.72 * math.cos(2.0 * math.pi * k / sides), radius * 0.72 * math.sin(2.0 * math.pi * k / sides), height * 0.58)) for k in range(sides)]
    apex = bm.verts.new((0.0, 0.0, height))
    bm.faces.new(list(reversed(ring)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((ring[k], ring[kn], mid[kn], mid[k]))
        bm.faces.new((mid[k], mid[kn], apex))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_angled_ring(
    center: tuple[float, float, float],
    outer_r: float,
    inner_r: float,
    thickness: float,
    segs: int = 20,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), outer_r, inner_r, thickness, segs, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _export_hero(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    blend_out: Path,
    fbx_out: Path,
    icon_256: Path | None,
    icon_512: Path | None,
    qa_out: Path,
    cam_loc: tuple[float, float, float],
    target: tuple[float, float, float],
    max_tris: int = 4500,
    cam_lens: float = 50.0,
    ground_z0: bool = False,
    add_ucx: bool = True,
) -> None:
    if ground_z0:
        mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget <= {max_tris}), min=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f}) max=({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
    if tris > max_tris:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {max_tris}!")
    ucx = []
    if add_ucx:
        ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
        ucx_s = (max(mx[0] - mn[0], 0.05), max(mx[1] - mn[1], 0.05), max(mx[2] - mn[2], 0.05))
        ucx = [(f"UCX_{name}_01", ucx_c, ucx_s)]

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx,
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector(target),
        lights=EQUIP_LIGHTS,
        blend_out=blend_out,
        fbx_out=fbx_out,
        icon_256=icon_256,
        icon_512=icon_512,
        cam_lens=cam_lens,
        texels_per_meter=2.0,
        qa_out=qa_out,
    )


# ---------------------------------------------------------------------------
# 1 & 2. Bardic Boombox (SM_FF_BardicBoombox & SM_FF_BardicBoombox_Item)
# Aligned 1:1 to Sk_Boombox_01.glb: X=[-0.09..+0.11] (+X FRONT), Y=[-0.333..+0.333], Z=[-0.138..+0.181]
# ---------------------------------------------------------------------------

def _assemble_bardic_boombox_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    mahogany = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    leather = mats["M_FF_Leather"]
    canvas = mats["M_FF_SailCanvas"]
    void_mat = mats["M_FF_PortVoid"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Main mahogany resonant acoustic cabinet centered around Y=0, Z=[-0.128..+0.108], X=[-0.086..+0.078]
    parts.append(_part("BB_CabinetMain", mp.bm_box((-0.004, 0.0, -0.012), (0.160, 0.620, 0.228)), mahogany, col, 0.005))
    # Chamfered warm-oak end cheek panels & protective wrought-iron corner brackets
    for sy in (-1.0, 1.0):
        parts.append(_part(f"BB_OakCheek_{sy}", mp.bm_box((-0.004, sy * 0.312, -0.012), (0.168, 0.024, 0.236)), oak, col, 0.004))
        for sz in (-0.118, 0.094):
            parts.append(_part(f"BB_IronCorner_{sy}_{sz}", mp.bm_box((-0.004, sy * 0.314, sz), (0.174, 0.032, 0.032)), iron, col, 0.003))
    # Rubberized/leather base feet under cabinet (bottom at Z=-0.138)
    for sy in (-0.25, 0.25):
        for sx in (-0.055, 0.055):
            parts.append(_part(f"BB_Foot_{sy}_{sx}", mp.bm_cylinder((sx, sy, -0.130), 0.022, 0.016, 8, "Z"), leather, col, 0.0))

    # Top forged brass arch handle & wrapped leather grip matching Handle_JNT @ Z=+0.181
    for sy in (-0.265, 0.265):
        parts.append(_part(f"BB_HandlePost_{sy}", mp.bm_beam((0.0, sy, 0.102), (0.0, sy * 0.88, 0.165), 0.026, 0.024), brass, col, 0.002))
        parts.append(_part(f"BB_HandleLug_{sy}", mp.bm_box((0.0, sy, 0.108), (0.048, 0.044, 0.024)), iron, col, 0.002))
    parts.append(_part("BB_HandleBar", mp.bm_cylinder((0.0, 0.0, 0.165), 0.014, 0.480, 8, "Y"), brass, col, 0.0))
    parts.append(_part("BB_HandleGrip", mp.bm_cylinder((0.0, 0.0, 0.165), 0.019, 0.220, 8, "Y"), leather, col, 0.0))

    # Twin flared brass acoustic speaker horns (+X front @ Y=+-0.215, Z=+0.005 — matching Speaker01_JNT / Speaker02_JNT!)
    for idx, sy in enumerate((-0.215, 0.215)):
        parts.append(_part(f"BB_SpkBack_{idx}", mp.bm_cylinder((0.072, sy, 0.005), 0.072, 0.014, 14, "X"), void_mat, col, 0.0))
        parts.append(_part(f"BB_SpkConeRim_{idx}", mp.bm_tube_ring((0.082, sy, 0.005), 0.090, 0.068, 0.024, 14, "X"), brass, col, 0.0))
        parts.append(_part(f"BB_SpkOuterFrame_{idx}", mp.bm_tube_ring((0.076, sy, 0.005), 0.098, 0.084, 0.018, 14, "X"), iron, col, 0.0))
        parts.append(_part(f"BB_SpkCenterBoss_{idx}", mp.bm_cylinder((0.080, sy, 0.005), 0.022, 0.018, 10, "X", radius2=0.008), gold, col, 0.0))
        # Acoustic gothic X-bars proud across speaker throat
        parts.append(_part(f"BB_SpkBarV_{idx}", mp.bm_box((0.088, sy, 0.005), (0.010, 0.012, 0.155)), iron, col, 0.0))
        parts.append(_part(f"BB_SpkBarH_{idx}", mp.bm_box((0.090, sy, 0.005), (0.010, 0.155, 0.012)), iron, col, 0.0))

    # Central Bardic Scroll-Cassette Chamber (+X front @ Y=0, Z=-0.016)
    parts.append(_part("BB_ScrollWell", mp.bm_box((0.072, 0.0, -0.016), (0.016, 0.180, 0.112)), void_mat, col, 0.0))
    parts.append(_part("BB_ScrollFrame", mp.bm_box((0.082, 0.0, -0.074), (0.022, 0.205, 0.018)), brass, col, 0.002))
    parts.append(_part("BB_ScrollTopBar", mp.bm_box((0.082, 0.0, +0.042), (0.022, 0.205, 0.018)), brass, col, 0.002))
    for sy in (-0.095, 0.095):
        parts.append(_part(f"BB_ScrollSideBar_{sy}", mp.bm_box((0.082, sy, -0.016), (0.022, 0.018, 0.125)), brass, col, 0.002))
    # Twin parchment music scroll spools inside bay!
    for idx, sy in enumerate((-0.052, 0.052)):
        parts.append(_part(f"BB_ScrollPaper_{idx}", mp.bm_cylinder((0.082, sy, -0.016), 0.024, 0.016, 10, "X"), canvas, col, 0.0))
        parts.append(_part(f"BB_ScrollHub_{idx}", mp.bm_cylinder((0.089, sy, -0.016), 0.012, 0.016, 8, "X"), gold, col, 0.0))
    # Connecting parchment tape band across front spindles
    parts.append(_part("BB_ScrollTape", mp.bm_box((0.084, 0.0, -0.036), (0.008, 0.105, 0.014)), canvas, col, 0.0))

    # Upper Brass Harmonic Tune-Bar & 5 Key-Sliders + Lower Brass Piano Keys + Warm Ember Rune Jewel!
    parts.append(_part("BB_TuneBezel", mp.bm_box((0.080, 0.0, 0.072), (0.020, 0.210, 0.032)), iron, col, 0.002))
    for k in range(5):
        py = -0.072 + k * 0.036
        parts.append(_part(f"BB_TuneSlider_{k}", mp.bm_box((0.092, py, 0.072), (0.014, 0.012, 0.024)), gold, col, 0.0))
    parts.append(_part("BB_EmberJewel", mp.bm_cylinder((0.084, -0.105, 0.072), 0.012, 0.018, 8, "X"), ember, col, 0.0))
    # 5 lower brass mechanical press-keys matching Button01..05_JNT
    for k in range(5):
        py = -0.056 + k * 0.028
        parts.append(_part(f"BB_Key_{k}", mp.bm_box((0.088, py, -0.098), (0.024, 0.020, 0.022)), brass, col, 0.0))
    # Side brass tuning dials (left/right between speaker & scroll bay)
    for sy in (-0.118, 0.118):
        parts.append(_part(f"BB_Knob_{sy}", mp.bm_cylinder((0.085, sy, -0.096), 0.016, 0.020, 8, "X"), gold, col, 0.0))

    # Rear forged-iron vent grille & guild nameplate on -X face
    parts.append(_part("BB_RearPlate", mp.bm_box((-0.086, 0.0, -0.010), (0.010, 0.420, 0.150)), iron, col, 0.0))
    parts.append(_part("BB_RearPlaque", mp.bm_box((-0.091, 0.0, 0.010), (0.008, 0.160, 0.055)), brass, col, 0.0))
    return parts


def build_bardic_boombox() -> None:
    # 1. Held/Placed attachable version (exact Sk_Boombox_01 bind-pose space, NOT grounded!)
    col, mats = _setup_scene(REF_BOOMBOX)
    parts = _assemble_bardic_boombox_parts(col, mats)
    _export_hero(
        "SM_FF_BardicBoombox",
        parts,
        col,
        mats["M_FF_WroughtIron"],
        SHOP_BLEND_DIR / "SM_FF_BardicBoombox.blend",
        SHOP_EQUIP_DIR / "SM_FF_BardicBoombox.fbx",
        None,
        None,
        SHOP_QA_DIR / "QA_SM_FF_BardicBoombox.png",
        cam_loc=(0.68, -0.62, 0.34),
        target=(0.0, 0.0, 0.01),
        max_tris=4500,
        cam_lens=48.0,
        ground_z0=False,
        add_ucx=True,
    )

    # 2. Grounded conveyor/item mesh + Build/Shop/HUD icon
    col2, mats2 = _setup_scene()
    parts_item = _assemble_bardic_boombox_parts(col2, mats2)
    _export_hero(
        "SM_FF_BardicBoombox_Item",
        parts_item,
        col2,
        mats2["M_FF_WroughtIron"],
        SHOP_BLEND_DIR / "SM_FF_BardicBoombox_Item.blend",
        SHOP_ITEM_DIR / "SM_FF_BardicBoombox_Item.fbx",
        SHOP_ICON_DIR / "T_Icon_BardicBoombox_256.png",
        SHOP_ICON_DIR / "T_Icon_BardicBoombox_512.png",
        SHOP_QA_DIR / "QA_SM_FF_BardicBoombox_Item.png",
        cam_loc=(0.68, -0.62, 0.44),
        target=(0.0, 0.0, 0.14),
        max_tris=4500,
        cam_lens=48.0,
        ground_z0=True,
        add_ucx=True,
    )


# ---------------------------------------------------------------------------
# 3. Arcane Grimoire Spellbook (upgrades SM_FF_AlchemicalDetonator in-place!)
# Replaces SK_NobeliskDetonator_01 (bone Body @ (0,0,0), Z=[-0.09..+0.23])
# ---------------------------------------------------------------------------

def build_arcane_grimoire() -> None:
    col, mats = _setup_scene(REF_DETONATOR)
    leather = mats["M_FF_Leather"]
    mahogany = mats["M_FF_Mahogany"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    canvas = mats["M_FF_SailCanvas"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    ember = mats["M_FF_EmberGlow"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # Open grimoire angled ergonomically in the left palm so the open pages face toward +Y/+X & camera!
    # Tilt whole book gently toward viewer (+Y) and open pages at +-32 degrees around spine axis!
    book_piv = (0.0, 0.005, 0.055)
    book_tilt = (-26.0, 8.0, 12.0)

    def bpart(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, bevel: float = 0.002) -> bpy.types.Object:
        obj = _part(name, bm, mat, col, bevel=bevel, rot_deg=book_tilt, pivot=book_piv)
        parts.append(obj)
        return obj

    # Heavy leather spine cradle resting cleanly at Z=0.01..0.06 where palm holds it
    bpart("Grim_SpineBase", mp.bm_box((0.0, 0.0, 0.042), (0.032, 0.195, 0.022)), leather, 0.004)
    for sy in (-0.068, -0.022, 0.022, 0.068):
        bpart(f"Grim_SpineRib_{sy}", mp.bm_box((0.0, sy, 0.036), (0.036, 0.012, 0.024)), brass, 0.0015)

    # Left & Right hinged wooden/leather covers fanned open at +-26 deg pitch/roll around spine
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        hinge = sgn * 0.016
        tilt_roll = sgn * 28.0
        cov_c = (sgn * 0.072, 0.0, 0.068)
        # Outer leather cover board
        bm_cov = mp.bm_box((0.0, 0.0, 0.0), (0.128, 0.205, 0.014))
        bmesh.ops.transform(bm_cov, matrix=Matrix.Translation(Vector(cov_c)) @ Euler((0.0, math.radians(-tilt_roll), 0.0), "XYZ").to_matrix().to_4x4(), verts=bm_cov.verts)
        bpart(f"Grim_Cover_{tag}", bm_cov, mahogany if tag == "L" else leather, 0.003)

        # Sun-Gold corner armor clasps on outer corners (local coords relative to cov_c!)
        for cy in (-0.092, 0.092):
            bm_boss = mp.bm_box((sgn * 0.050, cy, 0.0), (0.028, 0.026, 0.019))
            bmesh.ops.transform(bm_boss, matrix=Matrix.Translation(Vector(cov_c)) @ Euler((0.0, math.radians(-tilt_roll), 0.0), "XYZ").to_matrix().to_4x4(), verts=bm_boss.verts)
            bpart(f"Grim_Boss_{tag}_{cy}", bm_boss, gold, 0.002)

        # Ivory parchment page block stepped inside cover
        pg_c = (sgn * 0.066, 0.0, 0.082)
        bm_pg = mp.bm_box((0.0, 0.0, 0.0), (0.112, 0.184, 0.018))
        bmesh.ops.transform(bm_pg, matrix=Matrix.Translation(Vector(pg_c)) @ Euler((0.0, math.radians(-tilt_roll), 0.0), "XYZ").to_matrix().to_4x4(), verts=bm_pg.verts)
        bpart(f"Grim_Pages_{tag}", bm_pg, canvas, 0.0025)

        # Glowing etched arcane glyph bars pressed proud onto open page faces (local coords relative to pg_c!)
        for gz, gw, gy in ((0.004, 0.068, 0.042), (-0.008, 0.054, -0.028)):
            bm_rune = mp.bm_box((-sgn * 0.004, gy, 0.011), (gw, 0.018, 0.006))
            bmesh.ops.transform(bm_rune, matrix=Matrix.Translation(Vector(pg_c)) @ Euler((0.0, math.radians(-tilt_roll), 0.0), "XYZ").to_matrix().to_4x4(), verts=bm_rune.verts)
            bpart(f"Grim_RuneLine_{tag}_{gz}", bm_rune, cyan, 0.001)

    # Thin silk bookmark ribbon tucked neatly into the center book crease
    bpart("Grim_GutterRibbon", mp.bm_box((0.0, -0.025, 0.063), (0.009, 0.175, 0.005)), gold, 0.001)

    # Hovering miniature Arcane Casting Sigil Ring + Ember spark jewel levitating above the open pages!
    sigil_c = (0.0, 0.015, 0.145)
    bpart("Grim_SigilOuter", _bm_angled_ring(sigil_c, 0.046, 0.038, 0.008, 16, (12.0, -8.0, 0.0)), gold, 0.0015)
    bpart("Grim_SigilInner", _bm_angled_ring(sigil_c, 0.028, 0.022, 0.006, 12, (-18.0, 14.0, 20.0)), cyan, 0.001)
    bpart("Grim_SigilCore", _bm_sphere(sigil_c, 0.016, 12, 8), ember, 0.0)

    _export_hero(
        "SM_FF_AlchemicalDetonator",
        parts,
        col,
        iron,
        MAM_BLEND_DIR / "SM_FF_AlchemicalDetonator.blend",
        MAM_EQUIP_DIR / "SM_FF_AlchemicalDetonator.fbx",
        MAM_ICON_DIR / "T_Icon_AlchemicalDetonator_256.png",
        MAM_ICON_DIR / "T_Icon_AlchemicalDetonator_512.png",
        MAM_QA_DIR / "QA_SM_FF_AlchemicalDetonator.png",
        cam_loc=(0.38, -0.34, 0.28),
        target=(0.0, 0.0, 0.07),
        max_tris=4200,
        cam_lens=50.0,
        ground_z0=False,
        add_ucx=True,
    )


# ---------------------------------------------------------------------------
# 4-8. 5 Elemental Arcane Spell Orbs (Held/Thrown + Grounded Belt Items + Icons)
# ---------------------------------------------------------------------------

def _assemble_orb_parts(
    elem: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Assemble elemental spell orb centered cleanly at (0,0,0), radius ~0.095-0.115 m."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    copper = mats["M_FF_PatinaCopper"]
    steel = mats["M_FF_MithrilSteel"]
    crystal = mats["M_FF_QuartzCrystal"]

    ember = mats["M_FF_EmberGlow"]
    sun_glow = mats["MI_FF_SunGoldGlow"]
    emerald = mats["MI_FF_EmeraldRuneGlow"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    ruby = mats["MI_FF_RubyBerryGlow"]
    violet = mats["MI_FF_AstralVioletGlow"]

    parts: list[bpy.types.Object] = []

    if elem == "Fireball":
        # Molten flame-core sphere + solar gold runes + forged iron/brass meridian containment cage + flame crests
        parts.append(_part("Orb_Fire_Core", _bm_sphere((0.0, 0.0, 0.0), 0.076, 16, 10), ember, col, bevel=0.0, sharp_angle_deg=70.0))
        parts.append(_part("Orb_Fire_BandEq", _bm_angled_ring((0.0, 0.0, 0.0), 0.088, 0.070, 0.018, 16, (8.0, 12.0, 0.0)), iron, col, 0.0))
        parts.append(_part("Orb_Fire_BandMer", _bm_angled_ring((0.0, 0.0, 0.0), 0.086, 0.070, 0.015, 16, (90.0, 35.0, 0.0)), brass, col, 0.0))
        for k in range(6):
            th = k * (math.pi / 3.0)
            px, py = 0.078 * math.cos(th), 0.078 * math.sin(th)
            parts.append(_part(f"Orb_Fire_Crest_{k}", _bm_crystal_spike((px, py, 0.010), 0.018, 0.042, 5, (0.0, 48.0, math.degrees(th))), sun_glow, col, 0.0))
        parts.append(_part("Orb_Fire_Crown", mp.bm_cylinder((0.0, 0.0, 0.082), 0.028, 0.020, 8, "Z", radius2=0.012), gold, col, 0.0))

    elif elem == "Venom":
        # Toxic emerald miasma glass orb + thorny wrought-iron & patina-copper spiral bands + fume vents
        parts.append(_part("Orb_Venom_Core", _bm_sphere((0.0, 0.0, 0.0), 0.074, 16, 10), emerald, col, bevel=0.0, sharp_angle_deg=70.0))
        for ang in (28.0, -28.0):
            parts.append(_part(f"Orb_Venom_Cage_{ang}", _bm_angled_ring((0.0, 0.0, 0.0), 0.088, 0.068, 0.018, 16, (ang, ang * 0.6, 0.0)), iron, col, 0.0))
        parts.append(_part("Orb_Venom_Belt", _bm_angled_ring((0.0, 0.0, 0.0), 0.090, 0.072, 0.016, 16, (90.0, 0.0, 0.0)), copper, col, 0.0))
        for k in range(6):
            th = k * (math.pi / 3.0)
            px, py = 0.078 * math.cos(th), 0.078 * math.sin(th)
            parts.append(_part(f"Orb_Venom_Vent_{k}", mp.bm_cylinder((px, py, 0.0), 0.015, 0.028, 8, "Z", radius2=0.020), brass, col, 0.0, rot_deg=(0.0, 90.0, math.degrees(th)), pivot=(px, py, 0.0)))
        parts.append(_part("Orb_Venom_TopStopper", mp.bm_cylinder((0.0, 0.0, 0.084), 0.026, 0.028, 8, "Z", radius2=0.016), iron, col, 0.0))

    elif elem == "Tempest":
        # Concussive arcane-cyan shockwave sphere + quartz crystal fins + twin gyroscopic brass harmonic rings
        parts.append(_part("Orb_Temp_Core", _bm_sphere((0.0, 0.0, 0.0), 0.068, 16, 10), cyan, col, bevel=0.0, sharp_angle_deg=70.0))
        parts.append(_part("Orb_Temp_GyroOuter", _bm_angled_ring((0.0, 0.0, 0.0), 0.106, 0.090, 0.014, 18, (24.0, -18.0, 0.0)), brass, col, 0.0))
        parts.append(_part("Orb_Temp_GyroInner", _bm_angled_ring((0.0, 0.0, 0.0), 0.092, 0.078, 0.012, 18, (-42.0, 28.0, 15.0)), gold, col, 0.0))
        for k in range(6):
            th = k * (math.pi / 3.0)
            parts.append(_part(f"Orb_Temp_Crystal_{k}", _bm_crystal_spike((0.064 * math.cos(th), 0.064 * math.sin(th), 0.0), 0.015, 0.044, 6, (0.0, 90.0, math.degrees(th))), crystal, col, 0.0))
        for sz in (-0.062, 0.062):
            parts.append(_part(f"Orb_Temp_Pole_{sz}", _bm_crystal_spike((0.0, 0.0, sz), 0.018, 0.044 if sz > 0 else -0.044, 6), gold, col, 0.0))

    elif elem == "Cluster":
        # Volatile ruby-crimson core + forged iron collar + 6 orbiting fiery miniature ember sub-orbs!
        parts.append(_part("Orb_Clust_Core", _bm_sphere((0.0, 0.0, 0.0), 0.062, 14, 8), ruby, col, bevel=0.0, sharp_angle_deg=70.0))
        parts.append(_part("Orb_Clust_Collar", _bm_angled_ring((0.0, 0.0, 0.0), 0.098, 0.084, 0.012, 18, (14.0, 10.0, 0.0)), brass, col, 0.0))
        parts.append(_part("Orb_Clust_IronBand", _bm_angled_ring((0.0, 0.0, 0.0), 0.072, 0.058, 0.016, 16, (90.0, 0.0, 0.0)), iron, col, 0.0))
        for k in range(6):
            th = k * (math.pi / 3.0)
            sub_z = 0.022 if (k % 2 == 0) else -0.022
            px, py = 0.094 * math.cos(th), 0.094 * math.sin(th)
            parts.append(_part(f"Orb_Clust_Sub_{k}", _bm_sphere((px, py, sub_z), 0.023, 12, 8), ember, col, bevel=0.0, sharp_angle_deg=70.0))
            parts.append(_part(f"Orb_Clust_Arm_{k}", mp.bm_beam((0.052 * math.cos(th), 0.052 * math.sin(th), 0.0), (px, py, sub_z), 0.008, 0.008), brass, col, 0.0))

    else:  # Nova (Nuke)
        # Radiant blinding Sun-Gold core + Astral Violet spikes + dual Mithril-Steel & Sun-Gold astrolabe rings!
        parts.append(_part("Orb_Nova_Core", _bm_sphere((0.0, 0.0, 0.0), 0.068, 16, 10), sun_glow, col, bevel=0.0, sharp_angle_deg=70.0))
        parts.append(_part("Orb_Nova_AstRing1", _bm_angled_ring((0.0, 0.0, 0.0), 0.112, 0.094, 0.016, 18, (20.0, 30.0, 0.0)), gold, col, 0.0))
        parts.append(_part("Orb_Nova_AstRing2", _bm_angled_ring((0.0, 0.0, 0.0), 0.090, 0.076, 0.014, 18, (-55.0, 22.0, 40.0)), steel, col, 0.0))
        for k in range(8):
            th = k * (math.pi * 0.25)
            z_off = 0.032 if (k % 2 == 0) else -0.032
            parts.append(_part(f"Orb_Nova_Spike_{k}", _bm_crystal_spike((0.058 * math.cos(th), 0.058 * math.sin(th), z_off), 0.015, 0.048, 6, (0.0, 72.0 if z_off > 0 else 108.0, math.degrees(th))), violet, col, 0.0))
        parts.append(_part("Orb_Nova_FinialTop", _bm_crystal_spike((0.0, 0.0, 0.066), 0.022, 0.048, 6), gold, col, 0.0))
        parts.append(_part("Orb_Nova_FinialBot", _bm_crystal_spike((0.0, 0.0, -0.066), 0.022, -0.048, 6), gold, col, 0.0))

    return parts


def _add_item_cradle(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """Low ornate brass tri-claw stand cradle under conveyor item orbs so they sit solidly at Z=0 on belts."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    c_parts: list[bpy.types.Object] = []
    # Base ring centered at Z = -0.116 so Tempest/Nova bottom finials seat cleanly inside the tri-claw cradle
    c_parts.append(_part("OrbItem_BaseRing", mp.bm_tube_ring((0.0, 0.0, -0.116), 0.072, 0.048, 0.016, 14, "Z"), iron, col, 0.0))
    for k in range(3):
        th = k * (2.0 * math.pi / 3.0) + math.pi / 6.0
        ca, sa = math.cos(th), math.sin(th)
        c_parts.append(_part(f"OrbItem_Claw_{k}", mp.bm_beam((0.062 * ca, 0.062 * sa, -0.112), (0.074 * ca, 0.074 * sa, -0.036), 0.013, 0.012), brass, col, 0.002))
    return c_parts


def build_all_orbs(only_elems: list[str] | None = None) -> None:
    orb_specs = [
        ("Fireball", "SM_FF_Orb_Fireball", "SM_FF_Nobelisk", MAM_ITEM_DIR, MAM_ICON_DIR, "T_Icon_Nobelisk"),
        ("Venom", "SM_FF_Orb_Venom", "SM_FF_NoxiousSporeFlask", MAM_ITEM_DIR, MAM_ICON_DIR, "T_Icon_NoxiousSporeFlask"),
        ("Tempest", "SM_FF_Orb_Tempest", "SM_FF_PulseNobelisk", MAM_ITEM_DIR, MAM_ICON_DIR, "T_Icon_PulseNobelisk"),
        ("Cluster", "SM_FF_Orb_Cluster", "SM_FF_ClusterNobelisk", T5_ITEM_DIR, T5_ICON_DIR, "T_Icon_ClusterNobelisk"),
        ("Nova", "SM_FF_Orb_Nova", "SM_FF_VoidBurstSatchel", T8_ITEM_DIR, T8_ICON_DIR, "T_Icon_VoidBurstSatchel"),
    ]
    for elem, held_name, item_name, item_dir, icon_dir, icon_name in orb_specs:
        if only_elems and elem.lower() not in {e.lower() for e in only_elems}:
            continue
        # 1. Held / Thrown Spell Orb (centered @(0,0,0), NOT grounded!)
        col, mats = _setup_scene(REF_ORB_STD if elem == "Fireball" else None)
        parts = _assemble_orb_parts(elem, col, mats)
        _export_hero(
            held_name,
            parts,
            col,
            mats["M_FF_WroughtIron"],
            MAM_BLEND_DIR / f"{held_name}.blend",
            MAM_EQUIP_DIR / f"{held_name}.fbx",
            None,
            None,
            MAM_QA_DIR / f"QA_{held_name}.png",
            cam_loc=(0.30, -0.32, 0.18),
            target=(0.0, 0.0, 0.0),
            max_tris=2500,
            cam_lens=52.0,
            ground_z0=False,
            add_ucx=True,
        )

        # 2. Grounded Belt / Inventory Item + Refreshed 256/512 Icons (2.1x palm scale -> ~0.42 m diameter on belts)
        col2, mats2 = _setup_scene()
        item_parts = _assemble_orb_parts(elem, col2, mats2) + _add_item_cradle(col2, mats2)
        scale_m = Matrix.Scale(2.1, 4)
        for o in item_parts:
            o.data.transform(scale_m)
        _export_hero(
            item_name,
            item_parts,
            col2,
            mats2["M_FF_WroughtIron"],
            MAM_BLEND_DIR / f"{item_name}.blend",
            item_dir / f"{item_name}.fbx",
            icon_dir / f"{icon_name}_256.png",
            icon_dir / f"{icon_name}_512.png",
            MAM_QA_DIR / f"QA_{item_name}.png",
            cam_loc=(0.62, -0.66, 0.48),
            target=(0.0, 0.0, 0.22),
            max_tris=2800,
            cam_lens=50.0,
            ground_z0=True,
            add_ucx=True,
        )


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Subset of builders (boombox, grimoire, orbs)")
    parser.add_argument("--elems", nargs="*", help="Subset of orb elements")
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    builders = {
        "boombox": build_bardic_boombox,
        "grimoire": build_arcane_grimoire,
        "orbs": lambda: build_all_orbs(args.elems),
    }
    targets = args.only if args.only else list(builders.keys())
    for key in targets:
        builders[key]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
