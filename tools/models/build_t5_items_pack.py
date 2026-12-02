#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 5 Alchemical Core Items, Fluids & Flasks (AAA Pass):
  Fluids (UI Icon & fallback meshes):
    1. SM_FF_CrudeAether               (T_Icon_CrudeAether_{256,512})
    2. SM_FF_PhilosophicalMercury      (T_Icon_PhilosophicalMercury_{256,512})
    3. SM_FF_DistilledAetherSpirits    (T_Icon_DistilledAetherSpirits_{256,512})
    4. SM_FF_VerdantSpirits            (T_Icon_VerdantSpirits_{256,512})
    5. SM_FF_TurbofuelSpirits          (T_Icon_TurbofuelSpirits_{256,512})

  Solid Alchemical Intermediates:
    6. SM_FF_TemperedAlchemicalGlass   (T_Icon_TemperedAlchemicalGlass_{256,512})
    7. SM_FF_ElasticResin              (T_Icon_ElasticResin_{256,512})
    8. SM_FF_AlchemicalAmberResin      (T_Icon_AlchemicalAmberResin_{256,512})
    9. SM_FF_AlchemicalCinder          (T_Icon_AlchemicalCinder_{256,512}, 0% n-gons)

  Alchemical Flasks (Empty + 6 Bottled Variants):
   10. SM_FF_EmptyAlchemicalFlask      (T_Icon_EmptyAlchemicalFlask_{256,512})
   11. SM_FF_BottledSpringWater        (T_Icon_BottledSpringWater_{256,512})
   12. SM_FF_BottledCrudeAether        (T_Icon_BottledCrudeAether_{256,512})
   13. SM_FF_BottledPhilosophicalMercury (T_Icon_BottledPhilosophicalMercury_{256,512})
   14. SM_FF_BottledAetherSpirits      (T_Icon_BottledAetherSpirits_{256,512})
   15. SM_FF_BottledVerdantSpirits     (T_Icon_BottledVerdantSpirits_{256,512})
   16. SM_FF_BottledTurbofuelSpirits   (T_Icon_BottledTurbofuelSpirits_{256,512})

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t5_items_pack.py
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
import shop_common as sc  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
QA_T5_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier05" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 245.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 120.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 185.0, 1.6),
]


def _setup_item_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 44.0,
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
    )


def _poke_ngons(bm: bmesh.types.BMesh) -> bmesh.types.BMesh:
    """Convert any >4-gon faces into clean centered triangle fans (0% n-gons)."""
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.poke(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_lathe_profile(
    profile_rz: list[tuple[float, float]],
    segments: int = 24,
    scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bmesh.types.BMesh:
    """Closed manifold revolved lathe surface from sorted bottom-to-top (r, z) points, caps poked to tris."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile_rz:
        ring = []
        for k in range(segments):
            th = 2.0 * math.pi * k / float(segments)
            ring.append(bm.verts.new((r * math.cos(th) * scale_xyz[0], r * math.sin(th) * scale_xyz[1], z * scale_xyz[2])))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(rings[-1])
    return _poke_ngons(bm)


def _bm_sphere(center: tuple[float, float, float], r: float, sx: float = 1.0, sy: float = 1.0, sz: float = 1.0, subdiv: int = 2) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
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
    base_h = height * 0.66
    base_ring, mid_ring = [], []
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
    _poke_ngons(bm)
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
    texels_per_meter: float = 1.65,
    max_tris: int = 4200,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})")
    if tris > max_tris:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds {max_tris} budget!")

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
        qa_out=QA_T5_DIR / f"QA_{name}.png",
    )


# ---------------------------------------------------------------------------
# 1-5. Tier 5 Fluid Decanters / Phials (Smooth 24-seg glass + contour-hugging filigree cage)
# ---------------------------------------------------------------------------

def _build_fluid_vessel(
    mesh_name: str,
    icon_name: str,
    core_key: str,
    shell_key: str,
    trim_key: str,
    band_key: str,
    spiked: bool = False,
    spout: bool = False,
) -> None:
    col, mats = _setup_item_scene()
    core_mat = mats[core_key]
    shell_mat = mats[shell_key]
    trim_mat = mats[trim_key]
    band_mat = mats[band_key]
    basalt = mats["M_FF_DarkBasalt"]
    glass = mats["MI_FF_PneumaticTube_Glass"]
    oak = mats["M_FF_WarmOak"]
    parts: list[bpy.types.Object] = []

    # Stepped Pedestal Foot & Cradle
    parts.append(_p("FV_FootBase", _bm_lathe_profile([(0.145, 0.0), (0.140, 0.024), (0.112, 0.056)], segments=16), basalt, col))
    parts.append(_p("FV_FootRing", mp.bm_tube_ring((0.0, 0.0, 0.060), 0.132, 0.095, 0.022, 18, "Z"), trim_mat, col))

    # Smooth Glowing Inner Fluid Core + 24-seg Smooth Glass Decanter Envelope
    parts.append(_p("FV_FluidCore", _bm_sphere((0.0, 0.0, 0.215), 0.140, 1.0, 1.0, 0.96, subdiv=2), core_mat, col, sharp_deg=180.0))
    parts.append(_p("FV_GlassBulb", _bm_sphere((0.0, 0.0, 0.218), 0.168, 1.0, 1.0, 0.98, subdiv=2), glass, col, sharp_deg=180.0))

    # Equatorial Collar + Seamless Flush Curved Meridian Cage Ribs
    parts.append(_p("FV_EquatorBelt", mp.bm_tube_ring((0.0, 0.0, 0.215), 0.180, 0.162, 0.032, 24, "Z"), shell_mat, col))
    parts.append(_p("FV_EquatorTrim", mp.bm_tube_ring((0.0, 0.0, 0.215), 0.186, 0.170, 0.014, 24, "Z"), band_mat, col))
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        cx, cy = math.cos(th), math.sin(th)
        rib_pts = []
        for s_i in range(7):
            phi = math.radians(-52.0 + s_i * (104.0 / 6.0))
            rr = 0.175 * math.cos(phi)
            zz = 0.218 + 0.170 * math.sin(phi)
            rib_pts.append((cx * rr, cy * rr, zz))
        parts.append(_p(f"FV_CageMeridian_{k}", mp.bm_curved_pipe(rib_pts, 0.011, segs=8), trim_mat, col))
        if spiked:
            parts.append(_p(f"FV_Valve_{k}", mp.bm_cylinder((cx * 0.200, cy * 0.200, 0.215), 0.020, 0.050, 8, "Z", radius2=0.008), band_mat, col))

    # Lipped Neck Collar & Wax-Sealed Cork Stopper
    parts.append(_p("FV_Neck", _bm_lathe_profile([(0.070, 0.345), (0.072, 0.388), (0.090, 0.415)], segments=20), trim_mat, col))
    parts.append(_p("FV_LipRing", mp.bm_tube_ring((0.0, 0.0, 0.422), 0.098, 0.068, 0.020, 20, "Z"), band_mat, col))
    parts.append(_p("FV_Stopper", mp.bm_cylinder((0.0, 0.0, 0.455), 0.056, 0.052, 14, "Z", radius2=0.064), oak, col))
    parts.append(_p("FV_Crest", mp.bm_cylinder((0.0, 0.0, 0.492), 0.036, 0.034, 10, "Z", radius2=0.012), trim_mat, col))

    if spout:
        sp_pts = mp.sample_cubic_bezier((0.075, 0.0, 0.375), (0.145, 0.0, 0.385), (0.195, 0.0, 0.340), (0.230, 0.0, 0.295), steps=5)
        parts.append(_p("FV_RetortSpout", mp.bm_curved_pipe(sp_pts, 0.018, segs=10, collar_indices=[0, 5]), shell_mat, col))
        parts.append(_p("FV_SpoutTip", mp.bm_tube_ring((0.232, 0.0, 0.292), 0.028, 0.016, 0.022, 10, "X"), band_mat, col))

    _finalize_item(mesh_name, parts, col, trim_mat, icon_name, (0.82, -0.86, 0.62), 0.24, cam_lens=54.0)


def build_fluids() -> None:
    _build_fluid_vessel("SM_FF_CrudeAether", "T_Icon_CrudeAether", "M_FF_DarkBasalt", "M_FF_WroughtIron", "M_FF_Brass", "M_FF_Copper")
    _build_fluid_vessel("SM_FF_PhilosophicalMercury", "T_Icon_PhilosophicalMercury", "MI_FF_AstralVioletGlow", "M_FF_MithrilSteel", "M_FF_Brass", "M_FF_SunGold", spout=True)
    _build_fluid_vessel("SM_FF_DistilledAetherSpirits", "T_Icon_DistilledAetherSpirits", "MI_FF_SunGoldGlow", "M_FF_Brass", "M_FF_SunGold", "M_FF_Copper")
    _build_fluid_vessel("SM_FF_VerdantSpirits", "T_Icon_VerdantSpirits", "MI_FF_EmeraldRuneGlow", "M_FF_Copper", "M_FF_PatinaCopper", "M_FF_Brass")
    _build_fluid_vessel("SM_FF_TurbofuelSpirits", "T_Icon_TurbofuelSpirits", "MI_FF_RubyBerryGlow", "M_FF_WroughtIron", "M_FF_Brass", "M_FF_Brimstone", spiked=True)


# ---------------------------------------------------------------------------
# 6-9. Tier 5 Solid Alchemical Intermediates (AAA Pass + 0% N-Gons)
# ---------------------------------------------------------------------------

def build_tempered_alchemical_glass() -> None:
    """3-pane stacked beveled crystal sheets in a sleek wrought-iron & brass carrying harness."""
    col, m = _setup_item_scene()
    glass, cyan, brass, mithril, leather, iron = (
        m["MI_FF_PneumaticTube_Glass"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_Brass"],
        m["M_FF_MithrilSteel"],
        m["M_FF_Leather"],
        m["M_FF_WroughtIron"],
    )
    parts: list[bpy.types.Object] = []

    for idx, (cx, cy, cz, yaw) in enumerate(((0.0, 0.0, 0.032, 0.0), (0.008, -0.006, 0.072, 6.0), (-0.006, 0.006, 0.112, -5.0))):
        rot = (0.0, 0.0, yaw)
        parts.append(_p(f"TAG_CoreEdge_{idx}", mp.bm_box((cx, cy, cz), (0.35, 0.25, 0.012), rot), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"TAG_GlassPane_{idx}", mp.bm_box((cx, cy, cz), (0.37, 0.27, 0.026), rot), glass, col, bevel=0.004))
        parts.append(_p(f"TAG_TrimL_{idx}", mp.bm_box((cx - 0.188, cy, cz), (0.014, 0.278, 0.030), rot), mithril, col, 0.0, smooth=False))
        parts.append(_p(f"TAG_TrimR_{idx}", mp.bm_box((cx + 0.188, cy, cz), (0.014, 0.278, 0.030), rot), mithril, col, 0.0, smooth=False))
    # Sleek leather & brass carry harness + corner L-angle clasps around stack
    for sx in (-0.17, 0.17):
        for sy in (-0.125, 0.125):
            parts.append(_p(f"TAG_CornerBrace_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.072), (0.036, 0.036, 0.120)), brass, col, bevel=0.003))
    parts.append(_p("TAG_HarnessStrap", mp.bm_box((0.0, 0.0, 0.072), (0.062, 0.292, 0.122)), leather, col, bevel=0.004))
    parts.append(_p("TAG_HandleBar", mp.bm_cylinder((0.0, 0.0, 0.155), 0.012, 0.145, 8, "X"), iron, col, 0.0))

    _finalize_item("SM_FF_TemperedAlchemicalGlass", parts, col, brass, "T_Icon_TemperedAlchemicalGlass", (0.76, -0.78, 0.56), 0.07, cam_lens=54.0, max_tris=3500)


def build_elastic_resin() -> None:
    """Folded multi-layer molded elastomer bale & coiled braided resin belt bound with riveted iron straps."""
    col, m = _setup_item_scene()
    leather, basalt, brim, brass, iron = (
        m["M_FF_Leather"],
        m["M_FF_DarkBasalt"],
        m["M_FF_Brimstone"],
        m["M_FF_Brass"],
        m["M_FF_WroughtIron"],
    )
    parts: list[bpy.types.Object] = []

    # Rolled multi-turn amber/dark resin belt coil leaning upright against folded sheets
    parts.append(_p("ER_BaseSheetA", mp.bm_box((-0.02, 0.0, 0.030), (0.34, 0.24, 0.044)), basalt, col, bevel=0.008))
    parts.append(_p("ER_BaseSheetB", mp.bm_box((0.0, 0.005, 0.078), (0.33, 0.23, 0.044), (0.0, 0.0, 4.0)), leather, col, bevel=0.008))
    parts.append(_p("ER_BaseSheetC", mp.bm_box((-0.01, -0.005, 0.124), (0.31, 0.21, 0.040), (0.0, 0.0, -3.0)), basalt, col, bevel=0.008))
    parts.append(_p("ER_RollLoop", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.125, 0.075, 0.16, 20, "Y"), leather, col, bevel=0.006))
    parts.append(_p("ER_RollTrim", mp.bm_tube_ring((0.0, 0.0, 0.185), 0.130, 0.118, 0.024, 20, "Y"), brim, col, 0.0))
    for sx in (-0.115, 0.115):
        parts.append(_p(f"ER_IronClamp_{sx:.2f}", mp.bm_box((sx, 0.0, 0.080), (0.036, 0.256, 0.148)), iron, col, bevel=0.004))
    parts.append(_p("ER_BrassTag", mp.bm_box((0.0, -0.126, 0.080), (0.115, 0.018, 0.068)), brass, col, bevel=0.003))

    _finalize_item("SM_FF_ElasticResin", parts, col, brass, "T_Icon_ElasticResin", (0.78, -0.82, 0.58), 0.11, cam_lens=54.0, max_tris=3500)


def build_alchemical_amber_resin() -> None:
    """Chamfered cast-iron alchemical mold tray holding amber ingots and raw faceted resin crystals."""
    col, m = _setup_item_scene()
    iron, brass, gold, sun_glow, brim = (
        m["M_FF_WroughtIron"],
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["MI_FF_SunGoldGlow"],
        m["M_FF_Brimstone"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("AAR_Tray", mp.bm_frustum(0.0, 0.052, 0.23, 0.18, 0.25, 0.20), iron, col, bevel=0.006))
    parts.append(_p("AAR_TrayRim", mp.bm_box((0.0, 0.0, 0.058), (0.48, 0.38, 0.018)), brass, col, bevel=0.003))
    # Two cast amber ingots seated inside the tray + sparkly raw resin prisms
    for sx_i in (-0.105, 0.105):
        parts.append(_p(f"AAR_Ingot_{sx_i:.2f}", mp.bm_frustum(0.055, 0.115, 0.088, 0.135, 0.068, 0.105, cx=sx_i, cy=0.02), gold, col, bevel=0.004))
    nuggets = [
        ((0.0, -0.02, 0.065), 0.072, 0.165, (8.0, -6.0, 14.0), sun_glow),
        ((-0.095, -0.065, 0.062), 0.055, 0.115, (-14.0, 12.0, 42.0), brim),
        ((0.085, -0.072, 0.062), 0.058, 0.125, (12.0, 18.0, -24.0), sun_glow),
        ((0.020, 0.085, 0.068), 0.052, 0.110, (-12.0, -14.0, -52.0), brim),
    ]
    for idx, (pos, rad, ht, rot, mat) in enumerate(nuggets):
        parts.append(_p(f"AAR_Crystal_{idx}", _bm_crystal_prism(pos, rad, ht, 6, rot), mat, col))

    _finalize_item("SM_FF_AlchemicalAmberResin", parts, col, brass, "T_Icon_AlchemicalAmberResin", (0.82, -0.84, 0.62), 0.11, cam_lens=54.0, max_tris=3500)


def build_alchemical_cinder() -> None:
    """Forged iron ember-cradle piled with triangulated (0% n-gons) basalt coke slabs & glowing clinkers."""
    col, m = _setup_item_scene()
    basalt, iron, ember = m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Forged octagonal ribbed iron brazier tray (poked to pure tris/quads -> 0% n-gons!)
    parts.append(_p("AC_Tray", _poke_ngons(mp.bm_frustum(0.0, 0.052, 0.21, 0.21, 0.245, 0.245)), iron, col))
    parts.append(_p("AC_TrayBed", _poke_ngons(mp.bm_frustum(0.050, 0.068, 0.185, 0.185, 0.185, 0.185)), ember, col))
    for k in range(8):
        th = math.radians(k * 45.0)
        parts.append(_p(f"AC_CradleRib_{k}", mp.bm_box((0.228 * math.cos(th), 0.228 * math.sin(th), 0.048), (0.024, 0.024, 0.072), (0.0, 0.0, k * 45.0)), iron, col))

    chunks = [
        ((0.00, 0.00, 0.118), (0.18, 0.16, 0.13), (8.0, 12.0, 22.0), 501, basalt),
        ((-0.110, -0.052, 0.088), (0.14, 0.13, 0.10), (-12.0, 20.0, 58.0), 502, basalt),
        ((0.110, -0.042, 0.092), (0.15, 0.12, 0.11), (14.0, -18.0, 95.0), 503, basalt),
        ((0.010, 0.100, 0.094), (0.14, 0.14, 0.11), (-16.0, -12.0, 140.0), 504, basalt),
        ((0.00, -0.015, 0.102), (0.14, 0.13, 0.090), (4.0, 6.0, 45.0), 505, ember),
        ((0.045, -0.062, 0.082), (0.09, 0.08, 0.075), (10.0, -8.0, 20.0), 506, ember),
    ]
    for idx, (pos, scl, rot, seed, mat) in enumerate(chunks):
        rock_bm = _poke_ngons(mp.bm_faceted_rock(pos, scl, rot, seed, 0.26))
        parts.append(_p(f"AC_Clinker_{idx}", rock_bm, mat, col))

    _finalize_item("SM_FF_AlchemicalCinder", parts, col, iron, "T_Icon_AlchemicalCinder", (0.78, -0.82, 0.60), 0.10, cam_lens=54.0, max_tris=3500)


# ---------------------------------------------------------------------------
# 10-16. Empty & 6 Bottled Alchemical Flasks (24-seg smooth + contour cage ribs)
# ---------------------------------------------------------------------------

def _build_flask(
    mesh_name: str,
    icon_name: str,
    fluid_key: str | None,
    cage_key: str,
    band_key: str,
    spiked: bool = False,
) -> None:
    col, m = _setup_item_scene()
    fluid_mat = m[fluid_key] if fluid_key is not None else None
    cage_mat = m[cage_key]
    band_mat = m[band_key]
    glass = m["MI_FF_PneumaticTube_Glass"]
    oak = m["M_FF_WarmOak"]
    brass = m["M_FF_Brass"]
    mithril = m["M_FF_MithrilSteel"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Fl_BaseCup", _bm_lathe_profile([(0.125, 0.0), (0.142, 0.025), (0.105, 0.062)], segments=16), cage_mat, col))
    parts.append(_p("Fl_WaistCollar", mp.bm_tube_ring((0.0, 0.0, 0.195), 0.174, 0.154, 0.028, 22, "Z"), band_mat, col))

    glass_prof = [
        (0.100, 0.055),
        (0.144, 0.098),
        (0.162, 0.155),
        (0.162, 0.215),
        (0.144, 0.272),
        (0.088, 0.335),
        (0.070, 0.365),
        (0.070, 0.402),
    ]
    parts.append(_p("Fl_GlassBody", _bm_lathe_profile(glass_prof, segments=24), glass, col, sharp_deg=60.0))

    if fluid_mat is not None:
        fluid_prof = [
            (0.088, 0.065),
            (0.130, 0.104),
            (0.144, 0.158),
            (0.144, 0.212),
            (0.128, 0.264),
            (0.066, 0.328),
        ]
        parts.append(_p("Fl_FluidCore", _bm_lathe_profile(fluid_prof, segments=20), fluid_mat, col, sharp_deg=180.0))

    # 4 Smooth Contour-Hugging Curved Filigree Cage Ribs
    for k in range(4):
        th = math.radians(k * 90.0)
        cx, cy = math.cos(th), math.sin(th)
        cage_pts = [
            (cx * 0.112, cy * 0.112, 0.058),
            (cx * 0.154, cy * 0.154, 0.104),
            (cx * 0.172, cy * 0.172, 0.158),
            (cx * 0.172, cy * 0.172, 0.215),
            (cx * 0.152, cy * 0.152, 0.274),
            (cx * 0.098, cy * 0.098, 0.340),
        ]
        parts.append(_p(f"Fl_CurvedStrap_{k}", mp.bm_curved_pipe(cage_pts, 0.011, segs=8), cage_mat, col))
        if spiked:
            parts.append(_p(f"Fl_Fin_{k}", mp.bm_box((cx * 0.186, cy * 0.186, 0.195), (0.028, 0.028, 0.062)), band_mat, col))

    parts.append(_p("Fl_CrestBoss", mp.bm_cylinder((0.172, 0.0, 0.195), 0.050, 0.024, 14, "X"), band_mat, col))
    if fluid_mat is not None:
        parts.append(_p("Fl_CrestGem", _bm_sphere((0.186, 0.0, 0.195), 0.028, 0.72, 1.0, 1.15, subdiv=1), fluid_mat, col, sharp_deg=180.0))

    parts.append(_p("Fl_NeckCollar", mp.bm_tube_ring((0.0, 0.0, 0.355), 0.094, 0.068, 0.026, 20, "Z"), band_mat, col))
    parts.append(_p("Fl_LipFlange", mp.bm_tube_ring((0.0, 0.0, 0.405), 0.092, 0.060, 0.022, 20, "Z"), cage_mat, col))
    parts.append(_p("Fl_Cork", mp.bm_cylinder((0.0, 0.0, 0.434), 0.048, 0.048, 16, "Z", radius2=0.056), oak, col))
    parts.append(_p("Fl_StopperCap", mp.bm_cylinder((0.0, 0.0, 0.464), 0.054, 0.016, 16, "Z"), brass, col))
    parts.append(_p("Fl_StopperRing", mp.bm_tube_ring((0.0, 0.0, 0.488), 0.032, 0.020, 0.010, 14, "Y"), mithril, col))

    _finalize_item(mesh_name, parts, col, cage_mat, icon_name, (0.82, -0.84, 0.62), 0.24, cam_lens=54.0, max_tris=4200)


def build_all_flasks() -> None:
    _build_flask("SM_FF_EmptyAlchemicalFlask", "T_Icon_EmptyAlchemicalFlask", None, "M_FF_MithrilSteel", "M_FF_Brass")
    _build_flask("SM_FF_BottledSpringWater", "T_Icon_BottledSpringWater", "MI_FF_ArcaneCyanGlow", "M_FF_MithrilSteel", "M_FF_Brass")
    _build_flask("SM_FF_BottledCrudeAether", "T_Icon_BottledCrudeAether", "M_FF_DarkBasalt", "M_FF_WroughtIron", "M_FF_Brass")
    _build_flask("SM_FF_BottledPhilosophicalMercury", "T_Icon_BottledPhilosophicalMercury", "MI_FF_AstralVioletGlow", "M_FF_MithrilSteel", "M_FF_SunGold")
    _build_flask("SM_FF_BottledAetherSpirits", "T_Icon_BottledAetherSpirits", "MI_FF_SunGoldGlow", "M_FF_Brass", "M_FF_SunGold")
    _build_flask("SM_FF_BottledVerdantSpirits", "T_Icon_BottledVerdantSpirits", "MI_FF_EmeraldRuneGlow", "M_FF_Copper", "M_FF_Brass")
    _build_flask("SM_FF_BottledTurbofuelSpirits", "T_Icon_BottledTurbofuelSpirits", "MI_FF_RubyBerryGlow", "M_FF_WroughtIron", "M_FF_Brimstone", spiked=True)


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_T5_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    build_fluids()
    build_tempered_alchemical_glass()
    build_elastic_resin()
    build_alchemical_amber_resin()
    build_alchemical_cinder()
    build_all_flasks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
