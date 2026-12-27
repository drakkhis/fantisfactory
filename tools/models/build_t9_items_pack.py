#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 9 Ascendant Arcana Items, Endgame Payloads & Gases:
  14 solid conveyor meshes (.blend + .fbx + 256/512 icons + QA_*) + 2 icon-only celestial gas orbs:
    - SM_FF_ArcaneDiamond             (Desc_Diamond_C)
    - SM_FF_ChronoShard               (Desc_TimeCrystal_C)
    - SM_FF_AstralIngot               (Desc_FicsiteIngot_C)
    - SM_FF_AstralSigilLattice        (Desc_FicsiteMesh_C)
    - SM_FF_CrystallizedVoidSphere    (Desc_DarkMatter_C)
    - SM_FF_RealityAnchor             (Desc_QuantumOscillator_C)
    - SM_FF_ChronoArcaneMatrix        (Desc_TemporalProcessor_C)
    - SM_FF_SingularityVessel         (Desc_SingularityCell_C)
    - SM_FF_AscendantAetherium        (Desc_Ficsonium_C)
    - SM_FF_AetheriumManaRod          (Desc_FicsoniumFuelRod_C)
    - SM_FF_AstralPowerMatrix         (Desc_AlienPowerFuel_C)
    - SM_FF_PhilosophersStone         (Desc_SpaceElevatorPart_10_C)
    - SM_FF_AstralWarpVessel          (Desc_SpaceElevatorPart_11_C)
    - SM_FF_GrandGrimoireNexus        (Desc_SpaceElevatorPart_12_C)
    - Icon_VoidEssence                (Desc_DarkEnergy_C -> T_Icon_VoidEssence)
    - Icon_StarlightCondensate        (Desc_QuantumEnergy_C -> T_Icon_StarlightCondensate)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t9_items_pack.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "items"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.0)), 66.0, 1.4),
    ("Studio_Fill_Light", Vector((-2.4, -2.0, 1.8)), 30.0, 1.8),
    ("Studio_Rim_Light", Vector((-1.6, 2.8, 2.6)), 42.0, 1.4),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.004,
    smooth: bool = True,
    sharp_deg: float = 42.0,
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


def _poke_ngons(bm: bmesh.types.BMesh) -> bmesh.types.BMesh:
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.poke(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_tilted_ring(
    center: tuple[float, float, float],
    r_out: float,
    r_in: float,
    depth: float,
    rot_deg: tuple[float, float, float],
    segs: int = 24,
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_out, r_in, depth, segs, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_facet_gem(
    center: tuple[float, float, float],
    rad: float,
    height: float,
    sides: int = 8,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    h2 = height * 0.5
    bot = bm.verts.new((0.0, 0.0, -h2))
    top = bm.verts.new((0.0, 0.0, h2))
    low_ring = []
    hi_ring = []
    for k in range(sides):
        th0 = 2.0 * math.pi * k / float(sides)
        th1 = 2.0 * math.pi * (k + 0.5) / float(sides)
        low_ring.append(bm.verts.new((rad * math.cos(th0), rad * math.sin(th0), -h2 * 0.34)))
        hi_ring.append(bm.verts.new((rad * 0.92 * math.cos(th1), rad * 0.92 * math.sin(th1), h2 * 0.34)))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((bot, low_ring[kn], low_ring[k]))
        bm.faces.new((low_ring[k], low_ring[kn], hi_ring[k]))
        bm.faces.new((low_ring[kn], hi_ring[kn], hi_ring[k]))
        bm.faces.new((hi_ring[k], hi_ring[kn], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _finalize_t9_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.60,
    max_tris: int = 3800,
    ground: bool = True,
) -> None:
    if ground:
        mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})")
    if tris > max_tris:
        raise RuntimeError(f"{name} exceeded tri budget: {tris} > {max_tris}")

    pts: list[Vector] = []
    for o in parts:
        for v in o.data.vertices:
            pts.append(o.matrix_world @ v.co)
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    size = mx - mn
    ucx_boxes = [(f"UCX_{name}_01", (center.x, center.y, center.z), (max(size.x, 0.06), max(size.y, 0.06), max(size.z, 0.06)))]

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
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


def _export_icon_only(
    name: str,
    icon_name: str,
    parts: list[bpy.types.Object],
    cam_loc: tuple[float, float, float],
    target_z: float,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    for o in parts:
        mp.apply_box_uv(o.data, 1.5, True)
        mp.apply_weighted_normals(o)
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector(cam_loc)
        cam.data.lens = 52.0
        toolkit._point_at(cam, Vector((0.0, 0.0, target_z)))
    for lname, loc, energy, lsize in ITEM_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, Vector((0.0, 0.0, target_z)))
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    sb = SCRATCH_BLEND_DIR / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(sb))
    toolkit.cmd_render_icon(sb, ICON_DIR / f"{icon_name}_256.png", ICON_DIR / f"{icon_name}_512.png")
    mp.render_qa_sheet(sb, QA_DIR / f"QA_{icon_name}.png", Vector(cam_loc), Vector((0.0, 0.0, target_z)), cam_lens=52.0)


# ---------------------------------------------------------------------------
# 1-14. Tier 9 Ascendant Arcana Solid Conveyor Items
# ---------------------------------------------------------------------------

def build_arcane_diamond() -> None:
    """Clustered faceted Starlight & Aurora octahedra crowned inside a bevelled Mithril & Sun-Gold cradle."""
    col, m = _setup_scene()
    basalt, mithril, gold, star, aurora = (
        m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_AuroraTealGlow"],
    )
    parts = [
        _p("AD_Plinth", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.028), 0.165, 0.056, 8, "Z")), basalt, col, 0.004),
        _p("AD_Cradle", mp.bm_tube_ring((0.0, 0.0, 0.068), 0.155, 0.110, 0.036, 12, "Z"), mithril, col, 0.003),
        _p("AD_GoldHalo", mp.bm_tube_ring((0.0, 0.0, 0.145), 0.145, 0.125, 0.022, 16, "Z"), gold, col, 0.002),
        _p("AD_MainGem", _bm_facet_gem((0.0, 0.0, 0.21), 0.105, 0.24, 8), star, col, 0.0, smooth=False),
        _p("AD_SideGemA", _bm_facet_gem((0.095, -0.04, 0.14), 0.055, 0.14, 6, (18.0, 22.0, 12.0)), aurora, col, 0.0, smooth=False),
        _p("AD_SideGemB", _bm_facet_gem((-0.090, 0.05, 0.15), 0.052, 0.13, 6, (-16.0, -24.0, -18.0)), aurora, col, 0.0, smooth=False),
        _p("AD_SideGemC", _bm_facet_gem((-0.03, -0.095, 0.13), 0.048, 0.12, 6, (22.0, -14.0, 30.0)), star, col, 0.0, smooth=False),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"AD_Prong_{k}", mp.bm_beam((0.135 * math.cos(th), 0.135 * math.sin(th), 0.07), (0.132 * math.cos(th), 0.132 * math.sin(th), 0.16), 0.020, 0.020), gold, col, 0.002))
    _finalize_t9_item("SM_FF_ArcaneDiamond", parts, col, mithril, "T_Icon_ArcaneDiamond", (0.72, -0.76, 0.56), 0.16)


def build_chrono_shard() -> None:
    """Hourglass-cut Aurora Teal & Starlight crystal suspended inside twin tilted Sun-Gold chronometer rings."""
    col, m = _setup_scene()
    gold, mithril, aurora, star, basalt = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_AuroraTealGlow"],
        m["MI_FF_CelestialStarlightGlow"], m["M_FF_DarkBasalt"],
    )
    parts = [
        _p("CS_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.025), 0.145, 0.050, 8, "Z")), basalt, col, 0.004),
        _p("CS_Collar", mp.bm_tube_ring((0.0, 0.0, 0.065), 0.125, 0.080, 0.030, 14, "Z"), gold, col, 0.003),
        _p("CS_RingOuter", _bm_tilted_ring((0.0, 0.0, 0.23), 0.165, 0.142, 0.024, (22.0, -18.0, 0.0), 24), gold, col, 0.002),
        _p("CS_RingInner", _bm_tilted_ring((0.0, 0.0, 0.23), 0.132, 0.114, 0.020, (-28.0, 24.0, 40.0), 20), mithril, col, 0.002),
        _p("CS_TopCrystal", _bm_facet_gem((0.0, 0.0, 0.285), 0.068, 0.125, 6), aurora, col, 0.0, smooth=False),
        _p("CS_BotCrystal", _bm_facet_gem((0.0, 0.0, 0.175), 0.068, 0.125, 6, (180.0, 0.0, 30.0)), aurora, col, 0.0, smooth=False),
        _p("CS_WaistStar", mp.bm_octa_crystal((0.0, 0.0, 0.230), 0.036, 0.072), star, col, 0.0, smooth=False),
        _p("CS_AxisNeedle", mp.bm_cylinder((0.0, 0.0, 0.23), 0.012, 0.34, 8, "Z"), gold, col, 0.0),
    ]
    _finalize_t9_item("SM_FF_ChronoShard", parts, col, gold, "T_Icon_ChronoShard", (0.76, -0.80, 0.58), 0.21)


def build_astral_ingot() -> None:
    """Chamfered Sun-Gold & Mithril celestial bullion bar with proud glowing Astral Violet rune inlay."""
    col, m = _setup_scene()
    gold, mithril, basalt, violet, star = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_DarkBasalt"],
        m["MI_FF_AstralVioletGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("AI_BaseTrim", mp.bm_box((0.0, 0.0, 0.016), (0.46, 0.29, 0.032)), basalt, col, 0.004),
        _p("AI_CoreBar", mp.bm_frustum(0.034, 0.122, 0.215, 0.130, 0.180, 0.100), mithril, col, 0.008),
        _p("AI_GoldCrown", mp.bm_box((0.0, 0.0, 0.130), (0.33, 0.18, 0.022)), gold, col, 0.004),
        _p("AI_RuneSpine", mp.bm_box((0.0, 0.0, 0.146), (0.26, 0.052, 0.016)), violet, col, 0.0, smooth=False),
        _p("AI_StarSeal", mp.bm_octa_crystal((0.0, 0.0, 0.165), 0.042, 0.046), star, col, 0.0, smooth=False),
    ]
    for sx in (-0.132, 0.132):
        parts.append(_p(f"AI_Strap_{sx:+.2f}", mp.bm_box((sx, 0.0, 0.072), (0.034, 0.278, 0.124)), gold, col, 0.004))
    _finalize_t9_item("SM_FF_AstralIngot", parts, col, gold, "T_Icon_AstralIngot", (0.72, -0.78, 0.56), 0.08)


def build_astral_sigil_lattice() -> None:
    """Triangular interlocking Sun-Gold & Mithril rune-trigon framework with suspended Starlight knot."""
    col, m = _setup_scene()
    gold, mithril, star, aurora = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_CelestialStarlightGlow"], m["MI_FF_AuroraTealGlow"],
    )
    parts: list[bpy.types.Object] = []
    r_tri = 0.195
    z_mid = 0.14
    verts = [(r_tri * math.cos(math.radians(k * 120.0 + 90.0)), r_tri * math.sin(math.radians(k * 120.0 + 90.0)), z_mid) for k in range(3)]
    for k in range(3):
        a = Vector(verts[k])
        b = Vector(verts[(k + 1) % 3])
        u_ab = (b - a).normalized()
        rail_a = tuple(a + u_ab * 0.024)
        rail_b = tuple(b - u_ab * 0.024)
        parts.append(_p(f"ASL_Rail_{k}", mp.bm_beam(rail_a, rail_b, 0.034, 0.042), gold, col, 0.004))

        ia = Vector((a.x * 0.62, a.y * 0.62, z_mid + 0.040))
        ib = Vector((b.x * 0.62, b.y * 0.62, z_mid + 0.040))
        u_i = (ib - ia).normalized()
        parts.append(_p(f"ASL_Inner_{k}", mp.bm_beam(tuple(ia + u_i * 0.028), tuple(ib - u_i * 0.028), 0.018, 0.018), mithril, col, 0.002))
        parts.append(_p(f"ASL_InnerNode_{k}", _poke_ngons(mp.bm_cylinder((a.x * 0.62, a.y * 0.62, z_mid + 0.030), 0.024, 0.040, 6, "Z")), mithril, col, 0.002))

        parts.append(_p(f"ASL_NodeCap_{k}", _poke_ngons(mp.bm_cylinder((a.x, a.y, z_mid), 0.042, 0.084, 6, "Z")), mithril, col, 0.004))
        parts.append(_p(f"ASL_NodeGem_{k}", mp.bm_octa_crystal((a.x, a.y, z_mid + 0.062), 0.026, 0.056), aurora, col, 0.0, smooth=False))

        r_dir = Vector((a.x, a.y, 0.0)).normalized()
        spoke_in = (r_dir.x * 0.056, r_dir.y * 0.056, z_mid - 0.012)
        spoke_out = (r_dir.x * (r_tri - 0.026), r_dir.y * (r_tri - 0.026), z_mid - 0.012)
        parts.append(_p(f"ASL_Spoke_{k}", mp.bm_beam(spoke_out, spoke_in, 0.020, 0.018), gold, col, 0.002))
    parts.append(_p("ASL_CenterRing", mp.bm_tube_ring((0.0, 0.0, z_mid), 0.068, 0.044, 0.052, 12, "Z"), gold, col, 0.003))
    parts.append(_p("ASL_CenterStar", mp.bm_octa_crystal((0.0, 0.0, z_mid + 0.014), 0.048, 0.115), star, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_AstralSigilLattice", parts, col, gold, "T_Icon_AstralSigilLattice", (0.72, -0.78, 0.62), 0.10)


def build_crystallized_void_sphere() -> None:
    """Faceted cosmic Void Abyss singularity orb held inside a 3-ring Sun-Gold & Mithril runic cage."""
    col, m = _setup_scene()
    basalt, gold, mithril, void_g, star = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("CVS_Stand", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.028), 0.155, 0.056, 8, "Z")), basalt, col, 0.004),
        _p("CVS_Cradle", mp.bm_tube_ring((0.0, 0.0, 0.072), 0.135, 0.088, 0.032, 16, "Z"), gold, col, 0.003),
        _p("CVS_CoreOrb", _bm_facet_gem((0.0, 0.0, 0.225), 0.102, 0.195, 10), void_g, col, 0.0, smooth=False),
        _p("CVS_CoreBand", mp.bm_tube_ring((0.0, 0.0, 0.225), 0.116, 0.098, 0.022, 18, "Z"), star, col, 0.0, smooth=False),
        _p("CVS_RingA", _bm_tilted_ring((0.0, 0.0, 0.225), 0.175, 0.152, 0.024, (28.0, 14.0, 0.0), 24), gold, col, 0.002),
        _p("CVS_RingB", _bm_tilted_ring((0.0, 0.0, 0.225), 0.165, 0.144, 0.022, (-32.0, 48.0, 35.0), 22), mithril, col, 0.002),
        _p("CVS_RingC", _bm_tilted_ring((0.0, 0.0, 0.225), 0.155, 0.136, 0.020, (55.0, -25.0, 70.0), 22), gold, col, 0.002),
    ]
    _finalize_t9_item("SM_FF_CrystallizedVoidSphere", parts, col, gold, "T_Icon_CrystallizedVoidSphere", (0.78, -0.82, 0.58), 0.20)


def build_reality_anchor() -> None:
    """Ornate Mithril & Sun-Gold harmonic gyroscope frame stabilizing twin counter-phased Aurora & Void crystals."""
    col, m = _setup_scene()
    basalt, mithril, gold, aurora, void_g, star = (
        m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["MI_FF_AuroraTealGlow"], m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("RA_Plinth", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.032), 0.195, 0.064, 8, "Z")), basalt, col, 0.005),
        _p("RA_BaseRing", mp.bm_tube_ring((0.0, 0.0, 0.075), 0.185, 0.135, 0.032, 16, "Z"), gold, col, 0.003),
        _p("RA_OuterArchX", _bm_tilted_ring((0.0, 0.0, 0.235), 0.194, 0.166, 0.028, (90.0, 0.0, 0.0), 24), mithril, col, 0.003),
        _p("RA_OuterArchY", _bm_tilted_ring((0.0, 0.0, 0.235), 0.168, 0.142, 0.024, (90.0, 0.0, 90.0), 24), gold, col, 0.003),
        _p("RA_Equator", mp.bm_tube_ring((0.0, 0.0, 0.235), 0.208, 0.180, 0.034, 24, "Z"), gold, col, 0.003),
        _p("RA_GemTop", _bm_facet_gem((0.0, 0.0, 0.305), 0.058, 0.115, 6), aurora, col, 0.0, smooth=False),
        _p("RA_GemBot", _bm_facet_gem((0.0, 0.0, 0.165), 0.058, 0.115, 6, (180.0, 0.0, 30.0)), void_g, col, 0.0, smooth=False),
        _p("RA_CoreNode", mp.bm_octa_crystal((0.0, 0.0, 0.235), 0.045, 0.095), star, col, 0.0, smooth=False),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"RA_Knob_{k}", _poke_ngons(mp.bm_cylinder((0.206 * math.cos(th), 0.206 * math.sin(th), 0.235), 0.022, 0.044, 8, "Z")), mithril, col, 0.002))
    _finalize_t9_item("SM_FF_RealityAnchor", parts, col, gold, "T_Icon_RealityAnchor", (0.82, -0.86, 0.62), 0.21)


def build_chrono_arcane_matrix() -> None:
    """Tiered gilded celestial astrolabe processor tablet with floating Aurora & Starlight crystal conduits."""
    col, m = _setup_scene()
    basalt, mithril, gold, aurora, star, void_g = (
        m["M_FF_DarkBasalt"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"],
    )
    parts = [
        _p("CAM_Slab", mp.bm_box((0.0, 0.0, 0.032), (0.42, 0.34, 0.064)), basalt, col, 0.006),
        _p("CAM_Frame", mp.bm_box((0.0, 0.0, 0.072), (0.39, 0.31, 0.024)), mithril, col, 0.004),
        _p("CAM_DialOut", mp.bm_tube_ring((0.0, 0.0, 0.118), 0.135, 0.112, 0.026, 20, "Z"), gold, col, 0.003),
        _p("CAM_DialMid", _bm_tilted_ring((0.0, 0.0, 0.172), 0.105, 0.086, 0.020, (16.0, -14.0, 22.0), 18), mithril, col, 0.002),
        _p("CAM_CenterStar", _bm_facet_gem((0.0, 0.0, 0.180), 0.056, 0.125, 8), star, col, 0.0, smooth=False),
    ]
    for sx, sy, cmat in ((-0.14, -0.11, aurora), (0.14, -0.11, void_g), (0.14, 0.11, aurora), (-0.14, 0.11, void_g)):
        parts.append(_p(f"CAM_Pylon_{sx:+.2f}_{sy:+.2f}", _poke_ngons(mp.bm_cylinder((sx, sy, 0.112), 0.028, 0.075, 6, "Z")), gold, col, 0.003))
        parts.append(_p(f"CAM_Gem_{sx:+.2f}_{sy:+.2f}", mp.bm_octa_crystal((sx, sy, 0.168), 0.026, 0.062), cmat, col, 0.0, smooth=False))
    parts.append(_p("CAM_BusX", mp.bm_box((0.0, 0.0, 0.090), (0.34, 0.026, 0.012)), aurora, col, 0.0, smooth=False))
    parts.append(_p("CAM_BusY", mp.bm_box((0.0, 0.0, 0.100), (0.026, 0.26, 0.012)), aurora, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_ChronoArcaneMatrix", parts, col, gold, "T_Icon_ChronoArcaneMatrix", (0.78, -0.82, 0.60), 0.11)


def build_singularity_vessel() -> None:
    """Clear-glass & Sun-Gold containment lantern sealing a miniature Void Abyss & Starlight singularity star."""
    col, m = _setup_scene()
    basalt, gold, mithril, void_g, star, glass = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("SV_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.036), 0.155, 0.072, 8, "Z")), basalt, col, 0.005),
        _p("SV_BotCollar", mp.bm_tube_ring((0.0, 0.0, 0.088), 0.150, 0.112, 0.034, 16, "Z"), gold, col, 0.003),
        _p("SV_TopCollar", mp.bm_tube_ring((0.0, 0.0, 0.342), 0.145, 0.105, 0.034, 16, "Z"), gold, col, 0.003),
        _p("SV_Cap", mp.bm_frustum(0.355, 0.430, 0.135, 0.135, 0.045, 0.045), mithril, col, 0.004),
        _p("SV_ApexGem", mp.bm_octa_crystal((0.0, 0.0, 0.460), 0.032, 0.072), star, col, 0.0, smooth=False),
        _p("SV_GlassWall", mp.bm_open_cylinder((0.0, 0.0, 0.215), 0.126, 0.240, 18, "Z"), glass, col, 0.0, recalc_normals=False),
        _p("SV_CoreStar", _bm_facet_gem((0.0, 0.0, 0.215), 0.072, 0.145, 8), void_g, col, 0.0, smooth=False),
        _p("SV_CoreRing", _bm_tilted_ring((0.0, 0.0, 0.215), 0.098, 0.082, 0.018, (26.0, 18.0, 0.0), 18), star, col, 0.0, smooth=False),
    ]
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        parts.append(_p(f"SV_Strut_{k}", mp.bm_beam((0.142 * math.cos(th), 0.142 * math.sin(th), 0.085), (0.138 * math.cos(th), 0.138 * math.sin(th), 0.345), 0.022, 0.022), mithril, col, 0.003))
    _finalize_t9_item("SM_FF_SingularityVessel", parts, col, gold, "T_Icon_SingularityVessel", (0.76, -0.82, 0.58), 0.23)


def build_ascendant_aetherium() -> None:
    """Pure radiant Aurora Teal & Starlight transmuted crystal matrix in a delicate Mithril & Sun-Gold filigree crown."""
    col, m = _setup_scene()
    mithril, gold, aurora, star = (
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("AA_Base", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.024), 0.145, 0.048, 8, "Z")), mithril, col, 0.004),
        _p("AA_CrownRing", mp.bm_tube_ring((0.0, 0.0, 0.085), 0.155, 0.125, 0.028, 16, "Z"), gold, col, 0.003),
        _p("AA_CenterPrism", _bm_facet_gem((0.0, 0.0, 0.20), 0.085, 0.25, 8), aurora, col, 0.0, smooth=False),
        _p("AA_CoreStar", mp.bm_octa_crystal((0.0, 0.0, 0.20), 0.052, 0.115), star, col, 0.0, smooth=False),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        rx, ry = 0.118 * math.cos(th), 0.118 * math.sin(th)
        parts.append(_p(f"AA_Petal_{k}", mp.bm_beam((0.142 * math.cos(th), 0.142 * math.sin(th), 0.08), (0.095 * math.cos(th), 0.095 * math.sin(th), 0.24), 0.020, 0.016), gold, col, 0.002))
        parts.append(_p(f"AA_Spire_{k}", _bm_facet_gem((rx * 0.85, ry * 0.85, 0.14), 0.032, 0.11, 6, (14.0 * math.sin(th), -14.0 * math.cos(th), 0.0)), star, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_AscendantAetherium", parts, col, mithril, "T_Icon_AscendantAetherium", (0.72, -0.78, 0.56), 0.15)


def build_aetherium_mana_rod() -> None:
    """Zero-waste tri-bundled gilded Mithril & Starlight scepter fuel rod with glowing Aurora Teal cores."""
    col, m = _setup_scene()
    mithril, gold, aurora, star = (
        m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["MI_FF_AuroraTealGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("AMR_BasePlate", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.024), 0.148, 0.048, 6, "Z")), gold, col, 0.004),
        _p("AMR_CollarMid", mp.bm_tube_ring((0.0, 0.0, 0.20), 0.144, 0.095, 0.038, 14, "Z"), gold, col, 0.003),
        _p("AMR_CollarTop", mp.bm_tube_ring((0.0, 0.0, 0.365), 0.138, 0.088, 0.038, 14, "Z"), mithril, col, 0.003),
        _p("AMR_CenterGem", mp.bm_octa_crystal((0.0, 0.0, 0.445), 0.042, 0.098), star, col, 0.0, smooth=False),
    ]
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        rx, ry = 0.068 * math.cos(th), 0.068 * math.sin(th)
        parts.append(_p(f"AMR_Rod_{k}", _poke_ngons(mp.bm_cylinder((rx, ry, 0.225), 0.032, 0.37, 10, "Z")), aurora, col, 0.002))
        parts.append(_p(f"AMR_Tip_{k}", mp.bm_cylinder((rx, ry, 0.435), 0.038, 0.058, 8, "Z", radius2=0.014), gold, col, 0.002))
    _finalize_t9_item("SM_FF_AetheriumManaRod", parts, col, gold, "T_Icon_AetheriumManaRod", (0.72, -0.76, 0.58), 0.23)


def build_astral_power_matrix() -> None:
    """Triple-ringed Sun-Gold & Void-Violet arcane catalyst orb radiating crystal power prongs."""
    col, m = _setup_scene()
    basalt, gold, mithril, void_g, star = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"],
    )
    parts = [
        _p("APM_Pedestal", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.026), 0.155, 0.052, 8, "Z")), basalt, col, 0.004),
        _p("APM_OrbitA", _bm_tilted_ring((0.0, 0.0, 0.215), 0.168, 0.145, 0.024, (24.0, 12.0, 0.0), 24), gold, col, 0.002),
        _p("APM_OrbitB", _bm_tilted_ring((0.0, 0.0, 0.215), 0.158, 0.136, 0.022, (-35.0, 40.0, 30.0), 22), mithril, col, 0.002),
        _p("APM_OrbitC", _bm_tilted_ring((0.0, 0.0, 0.215), 0.148, 0.128, 0.020, (55.0, -35.0, 65.0), 22), gold, col, 0.002),
        _p("APM_CoreSphere", _bm_facet_gem((0.0, 0.0, 0.215), 0.088, 0.165, 10), void_g, col, 0.0, smooth=False),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        parts.append(_p(f"APM_Prong_{k}", mp.bm_octa_crystal((0.175 * math.cos(th), 0.175 * math.sin(th), 0.215), 0.024, 0.068), star, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_AstralPowerMatrix", parts, col, gold, "T_Icon_AstralPowerMatrix", (0.78, -0.82, 0.58), 0.20)


# ---------------------------------------------------------------------------
# Phase 5 Spire Payloads (Philosopher's Stone, Astral Warp Vessel, Grand Grimoire Nexus)
# ---------------------------------------------------------------------------

def build_philosophers_stone() -> None:
    """Luminous Magnum Opus Philosopher's Stone crimson-ember core suspended inside a gilded filigree chalice."""
    col, m = _setup_scene()
    gold, mithril, ember, star, basalt = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_EmberGlow"],
        m["MI_FF_CelestialStarlightGlow"], m["M_FF_DarkBasalt"],
    )
    parts = [
        _p("PS_Foot", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.032), 0.165, 0.064, 12, "Z")), basalt, col, 0.005),
        _p("PS_Stem", mp.bm_cylinder((0.0, 0.0, 0.115), 0.052, 0.115, 12, "Z", radius2=0.078), gold, col, 0.004),
        _p("PS_CupRing", mp.bm_tube_ring((0.0, 0.0, 0.175), 0.168, 0.118, 0.042, 20, "Z"), gold, col, 0.004),
        _p("PS_HaloA", _bm_tilted_ring((0.0, 0.0, 0.295), 0.192, 0.166, 0.024, (18.0, -24.0, 0.0), 28), gold, col, 0.003),
        _p("PS_HaloB", _bm_tilted_ring((0.0, 0.0, 0.295), 0.160, 0.138, 0.020, (-26.0, 32.0, 45.0), 24), mithril, col, 0.002),
        _p("PS_EquatorialCage", mp.bm_tube_ring((0.0, 0.0, 0.295), 0.128, 0.108, 0.022, 20, "Z"), gold, col, 0.002),
        _p("PS_EmberCore", _bm_facet_gem((0.0, 0.0, 0.295), 0.106, 0.235, 12), ember, col, 0.0, smooth=False),
        _p("PS_StarCrown", mp.bm_octa_crystal((0.0, 0.0, 0.440), 0.036, 0.092), star, col, 0.0, smooth=False),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        parts.append(_p(f"PS_Claw_{k}", mp.bm_beam((0.148 * math.cos(th), 0.148 * math.sin(th), 0.175), (0.116 * math.cos(th), 0.116 * math.sin(th), 0.305), 0.020, 0.018), gold, col, 0.002))
        parts.append(_p(f"PS_ClawTip_{k}", mp.bm_octa_crystal((0.116 * math.cos(th), 0.116 * math.sin(th), 0.315), 0.018, 0.038), star, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_PhilosophersStone", parts, col, gold, "T_Icon_PhilosophersStone", (0.80, -0.86, 0.64), 0.24)


def build_astral_warp_vessel() -> None:
    """Sculpted Sun-Gold & Mithril planar ark cradling a Void Singularity core with sweeping crescent sails."""
    col, m = _setup_scene()
    gold, mithril, basalt, void_g, star, aurora = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_DarkBasalt"],
        m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"], m["MI_FF_AuroraTealGlow"],
    )
    parts = [
        _p("AWV_Cradle", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.028), 0.175, 0.056, 8, "Z")), basalt, col, 0.005),
        _p("AWV_HullRing", mp.bm_tube_ring((0.0, 0.0, 0.215), 0.165, 0.132, 0.044, 24, "Z"), mithril, col, 0.004),
        _p("AWV_Meridian", _bm_tilted_ring((0.0, 0.0, 0.215), 0.178, 0.150, 0.028, (90.0, 0.0, 30.0), 26), gold, col, 0.003),
        _p("AWV_CoreBelt", mp.bm_tube_ring((0.0, 0.0, 0.215), 0.106, 0.088, 0.020, 18, "Z"), gold, col, 0.002),
        _p("AWV_VoidCore", _bm_facet_gem((0.0, 0.0, 0.215), 0.092, 0.185, 10), void_g, col, 0.0, smooth=False),
        _p("AWV_AxisNeedle", mp.bm_cylinder((0.0, 0.0, 0.215), 0.024, 0.42, 10, "Z"), gold, col, 0.0),
        _p("AWV_TopStar", mp.bm_octa_crystal((0.0, 0.0, 0.445), 0.036, 0.088), star, col, 0.0, smooth=False),
    ]
    for k in range(3):
        th = math.radians(k * 120.0)
        yaw = math.degrees(th)
        c, s = math.cos(th), math.sin(th)
        parts.append(_p(f"AWV_SailArm_{k}", mp.bm_beam((0.15 * c, 0.15 * s, 0.215), (0.245 * c, 0.245 * s, 0.265), 0.042, 0.030), gold, col, 0.003))
        # Swept crescent outer Mithril & Gold bow ribs enclosing tapered hexagonal crystal sail blade
        parts.append(_p(f"AWV_SailBowUp_{k}", mp.bm_beam((0.235 * c, 0.235 * s, 0.280), (0.175 * c, 0.175 * s, 0.415), 0.018, 0.018), mithril, col, 0.002))
        parts.append(_p(f"AWV_SailBowDn_{k}", mp.bm_beam((0.235 * c, 0.235 * s, 0.250), (0.185 * c, 0.185 * s, 0.125), 0.018, 0.018), mithril, col, 0.002))
        parts.append(_p(f"AWV_SailBlade_{k}", _bm_facet_gem((0.205 * c, 0.205 * s, 0.270), 0.044, 0.255, 6, (0.0, 0.0, yaw)), aurora, col, 0.0, smooth=False))
        parts.append(_p(f"AWV_SailNode_{k}", mp.bm_octa_crystal((0.245 * c, 0.245 * s, 0.265), 0.022, 0.048), star, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_AstralWarpVessel", parts, col, gold, "T_Icon_AstralWarpVessel", (0.86, -0.92, 0.66), 0.22)


def build_grand_grimoire_nexus() -> None:
    """Monumental Archmage tome-spire: 3 open V-spread leather-bound spellbooks around a blazing Starlight-Ruby Nexus."""
    col, m = _setup_scene()
    gold, mithril, basalt, mahog, ember, star, aurora = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["M_FF_DarkBasalt"], m["M_FF_Mahogany"],
        m["M_FF_EmberGlow"], m["MI_FF_CelestialStarlightGlow"], m["MI_FF_AuroraTealGlow"],
    )
    parts = [
        _p("GGN_Lectern", _poke_ngons(mp.bm_cylinder((0.0, 0.0, 0.032), 0.195, 0.064, 8, "Z")), basalt, col, 0.005),
        _p("GGN_Pedestal", mp.bm_cylinder((0.0, 0.0, 0.112), 0.130, 0.095, 8, "Z", radius2=0.155), mithril, col, 0.004),
        _p("GGN_CrownHalo", mp.bm_tube_ring((0.0, 0.0, 0.290), 0.195, 0.168, 0.026, 24, "Z"), gold, col, 0.003),
        _p("GGN_CoreRing", _bm_tilted_ring((0.0, 0.0, 0.295), 0.110, 0.092, 0.018, (24.0, -20.0, 0.0), 20), gold, col, 0.002),
        _p("GGN_CoreGem", _bm_facet_gem((0.0, 0.0, 0.295), 0.074, 0.185, 8), star, col, 0.0, smooth=False),
        _p("GGN_InnerRuby", mp.bm_octa_crystal((0.0, 0.0, 0.420), 0.038, 0.088), ember, col, 0.0, smooth=False),
    ]
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        yaw = math.degrees(th)
        c, s = math.cos(th), math.sin(th)
        tx, ty = 0.160 * c, 0.160 * s
        # Lectern support arm reaching outward to each tome spine (zero coplanar contact)
        parts.append(_p(f"GGN_Arm_{k}", mp.bm_beam((0.08 * c, 0.08 * s, 0.135), (tx * 0.96, ty * 0.96, 0.195), 0.022, 0.022), gold, col, 0.002))
        parts.append(_p(f"GGN_Spine_{k}", mp.bm_cylinder((tx, ty, 0.220), 0.016, 0.145, 8, "Z"), gold, col, 0.002))
        # Open V-spread Mahogany leather book halves with proud glowing Aurora illuminated script pages!
        for wing_sign, w_tag in ((-1.0, "L"), (1.0, "R")):
            ux, uy = -s * wing_sign, c * wing_sign
            bx, by = tx + ux * 0.044, ty + uy * 0.044
            parts.append(_p(f"GGN_Cover_{k}_{w_tag}", mp.bm_box((bx, by, 0.220), (0.016, 0.074, 0.155), (0.0, -12.0, yaw + wing_sign * 26.0)), mahog, col, 0.003))
            parts.append(_p(f"GGN_Page_{k}_{w_tag}", mp.bm_box((bx - c * 0.014, by - s * 0.014, 0.222), (0.010, 0.060, 0.135), (0.0, -12.0, yaw + wing_sign * 26.0)), aurora, col, 0.0, smooth=False))
    _finalize_t9_item("SM_FF_GrandGrimoireNexus", parts, col, gold, "T_Icon_GrandGrimoireNexus", (0.84, -0.90, 0.65), 0.22)


# ---------------------------------------------------------------------------
# Icon-Only Celestial Gases (Void Essence & Starlight Condensate)
# ---------------------------------------------------------------------------

def _build_gas_orb_icon(name: str, icon_name: str, core_key: str, ring_key: str, accent_key: str) -> None:
    col, m = _setup_scene()
    core_m, ring_m, acc_m, glass = m[core_key], m[ring_key], m[accent_key], m["M_FF_ClearCisternGlass"]
    parts = [
        _p("Gas_Core", _bm_facet_gem((0.0, 0.0, 0.20), 0.105, 0.205, 10), core_m, col, 0.0, smooth=False),
        _p("Gas_GlassOrb", mp.bm_open_cylinder((0.0, 0.0, 0.20), 0.138, 0.22, 18, "Z"), glass, col, 0.0, recalc_normals=False),
        _p("Gas_RingA", _bm_tilted_ring((0.0, 0.0, 0.20), 0.188, 0.164, 0.024, (24.0, -18.0, 0.0), 24), ring_m, col, 0.002),
        _p("Gas_RingB", _bm_tilted_ring((0.0, 0.0, 0.20), 0.172, 0.152, 0.020, (-34.0, 32.0, 42.0), 22), acc_m, col, 0.0, smooth=False),
    ]
    _export_icon_only(name, icon_name, parts, (0.76, -0.82, 0.56), 0.20)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    build_arcane_diamond()
    build_chrono_shard()
    build_astral_ingot()
    build_astral_sigil_lattice()
    build_crystallized_void_sphere()
    build_reality_anchor()
    build_chrono_arcane_matrix()
    build_singularity_vessel()
    build_ascendant_aetherium()
    build_aetherium_mana_rod()
    build_astral_power_matrix()
    build_philosophers_stone()
    build_astral_warp_vessel()
    build_grand_grimoire_nexus()
    _build_gas_orb_icon("Icon_VoidEssence", "T_Icon_VoidEssence", "MI_FF_VoidAbyssGlow", "M_FF_SunGold", "MI_FF_AstralVioletGlow")
    _build_gas_orb_icon("Icon_StarlightCondensate", "T_Icon_StarlightCondensate", "MI_FF_CelestialStarlightGlow", "M_FF_SunGold", "MI_FF_AuroraTealGlow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
