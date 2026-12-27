#!/usr/bin/env python3
"""
Phases 4 & 5:
  - Phase 4A: All 10 Medieval/Arcane Architect's Staff Trinkets (exact vanilla pivot Z=0 top hook,
              hanging down ~4.4 cm) + 20 Wardrobe icons + QA_Trinkets_All10.png
  - Phase 4B: All 8 Wardrobe Architect's Staff Finishes rendered directly from
              SM_FF_ArchitectsStaff.blend + 16 Wardrobe icons + QA_StaffSkins_All8.png
  - Phase 5:  Stitched Cream-Linen & Oak-Spar Silk Parachute canopy (SM_FF_SilkParachute_Canopy)
              matching SK_Parachute.glb exact envelope (4.90m x 2.65m x 4.60m) + QA_SilkParachute.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_pioneer_trinkets_and_parachute.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TRINKET_EXP_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "trinkets"
PARACHUTE_EXP_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "parachute"
ICON_TRINKET_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "icons_trinkets"
ICON_SKIN_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "icons_staffskins"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "accessories"
QA_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "qa"

for _d in (TRINKET_EXP_DIR, PARACHUTE_EXP_DIR, ICON_TRINKET_DIR, ICON_SKIN_DIR, BLEND_DIR, QA_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _ensure_all_mats() -> dict[str, bpy.types.Material]:
    mats = mp.ensure_t9_materials()
    custom_dir = REPO_ROOT / "assets" / "textures" / "custom"
    extra = {
        "M_FF_Cloth_CrimsonVelvet": ("cloth_crimson_velvet", "T_FF_Cloth_CrimsonVelvet"),
        "M_FF_Cloth_ArcaneIndigo": ("cloth_arcane_indigo", "T_FF_Cloth_ArcaneIndigo"),
        "M_FF_Cloth_CharcoalWool": ("cloth_charcoal_wool", "T_FF_Cloth_CharcoalWool"),
        "M_FF_Cloth_ForestWool": ("cloth_forest_wool", "T_FF_Cloth_ForestWool"),
        "M_FF_Cloth_CreamFur": ("cloth_cream_fur", "T_FF_Cloth_CreamFur"),
    }
    for mname, (folder, prefix) in extra.items():
        if mname not in mats:
            d = custom_dir / folder
            mats[mname] = toolkit._build_pbr_material_from_paths(
                mname, d / f"{prefix}_BaseColor.png", d / f"{prefix}_NormalDX.png", d / f"{prefix}_ORM.png"
            )
    if "M_FF_PolishedMarble" not in mats:
        mats["M_FF_PolishedMarble"] = mats.get("M_FF_QuartzCrystal") or mats["M_FF_Cloth_CreamFur"]
    return mats


def _setup_template() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = bpy.data.collections.get("Export_Model")
    if col is None:
        col = bpy.data.collections.new("Export_Model")
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return col, _ensure_all_mats()


def _sphere(center, radii, u=14, v=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for vert in bm.verts:
        vert.co = Vector((cx + vert.co.x * rx, cy + vert.co.y * ry, cz + vert.co.z * rz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_hook_ring(col, mats, z=0.0):
    """Standard top eyelet hook ring at (0,0,0) matching SM_Trinket_*.glb pivot, with snug bail stem."""
    return [
        mp.create_part("HookRing", mp.bm_torus_tilted((0.0, 0.0, z - 0.004), 0.0045, 0.0014, (math.pi * 0.5, 0.0, 0.0), 14, 8), mats["M_FF_Brass"], col, 0.0),
        mp.create_part("HookBail", mp.bm_cylinder((0.0, 0.0, z - 0.010), 0.0022, 0.009, 8, "Z"), mats["M_FF_Brass"], col, 0.0),
    ]


# ---------------------------------------------------------------------------
# All 10 Fantasy Trinket Builders (Z=0 top hook -> hangs down to ~-0.044m)
# ---------------------------------------------------------------------------
def build_trinket_guild_seal(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("SealRim", mp.bm_cylinder((0.0, 0.0, -0.024), 0.017, 0.006, 18, "Y"), mats["M_FF_SunGold"], col, 0.001))
    p.append(mp.create_part("SealWax", mp.bm_cylinder((0.0, 0.0, -0.024), 0.013, 0.008, 16, "Y"), mats["M_FF_Cloth_CrimsonVelvet"], col, 0.001))
    p.append(mp.create_part("SealGem", mp.bm_octa_crystal((0.0, 0.0, -0.024), 0.006, 0.014), mats["MI_FF_SunGoldGlow"], col, 0.0))
    return p


def build_trinket_guild_scrip(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("ScripBody", mp.bm_box((0.0, 0.0, -0.024), (0.022, 0.005, 0.036)), mats["M_FF_SunGold"], col, 0.0012))
    p.append(mp.create_part("ScripFace", mp.bm_box((0.0, 0.0, -0.024), (0.016, 0.007, 0.028)), mats["M_FF_Cloth_CreamFur"], col, 0.0008))
    p.append(mp.create_part("ScripGem", mp.bm_octa_crystal((0.0, 0.0, -0.024), 0.005, 0.012), mats["MI_FF_RubyBerryGlow"], col, 0.0))
    return p


def build_trinket_brass_caliper(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("CalPivot", mp.bm_cylinder((0.0, 0.0, -0.012), 0.006, 0.007, 12, "Y"), mats["M_FF_Brass"], col, 0.001))
    for sign in (-1.0, 1.0):
        p.append(mp.create_part(f"CalLeg_{sign:+.0f}", mp.bm_beam((0.0, 0.0, -0.012), (sign * 0.014, 0.0, -0.044), 0.0045, 0.004), mats["M_FF_WroughtIron"], col, 0.0008))
        p.append(mp.create_part(f"CalTip_{sign:+.0f}", mp.bm_beam((sign * 0.014, 0.0, -0.044), (sign * 0.005, 0.0, -0.048), 0.0035, 0.0035), mats["M_FF_Brass"], col, 0.0006))
    p.append(mp.create_part("CalArc", mp.bm_box((0.0, 0.0, -0.028), (0.024, 0.003, 0.004)), mats["M_FF_Brass"], col, 0.0006))
    return p


def build_trinket_golden_acorn(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("AcornCap", _sphere((0.0, 0.0, -0.016), (0.014, 0.014, 0.010), 16, 10), mats["M_FF_WarmOak"], col, 0.0))
    p.append(mp.create_part("AcornRim", mp.bm_torus_tilted((0.0, 0.0, -0.020), 0.0135, 0.0025, (0.0, 0.0, 0.0), 16, 8), mats["M_FF_Brass"], col, 0.0))
    p.append(mp.create_part("AcornNut", _sphere((0.0, 0.0, -0.030), (0.0115, 0.0115, 0.016), 16, 12), mats["M_FF_SunGold"], col, 0.0))
    return p


def build_trinket_clockwork_hound(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("HndBailExt", mp.bm_cylinder((0.0, 0.0, -0.016), 0.0020, 0.010, 8, "Z"), mats["M_FF_Brass"], col, 0.0))
    p.append(mp.create_part("HndBody", mp.bm_box((0.0, 0.0, -0.024), (0.024, 0.012, 0.014)), mats["M_FF_Brass"], col, 0.002))
    p.append(mp.create_part("HndHead", mp.bm_box((-0.013, 0.0, -0.015), (0.012, 0.011, 0.011)), mats["M_FF_Copper"], col, 0.002))
    p.append(mp.create_part("HndSnout", mp.bm_box((-0.021, 0.0, -0.017), (0.008, 0.007, 0.006)), mats["M_FF_Brass"], col, 0.001))
    for sx in (-0.008, 0.008):
        for sy in (-0.004, 0.004):
            p.append(mp.create_part(f"HndLeg_{sx:+.3f}_{sy:+.3f}", mp.bm_cylinder((sx, sy, -0.036), 0.0025, 0.014, 8, "Z"), mats["M_FF_WroughtIron"], col, 0.0))
    p.append(mp.create_part("HndEye", _sphere((-0.018, 0.0, -0.013), (0.002, 0.0065, 0.002), 8, 6), mats["MI_FF_SunGoldGlow"], col, 0.0))
    return p


def build_trinket_pine_sprig(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("PineTrunk", mp.bm_cylinder((0.0, 0.0, -0.025), 0.0025, 0.040, 8, "Z"), mats["M_FF_WarmOak"], col, 0.0))
    for i, (z0, z1, r) in enumerate([(-0.020, -0.006, 0.009), (-0.031, -0.016, 0.013), (-0.042, -0.026, 0.016)]):
        p.append(mp.create_part(f"PineTier_{i}", mp.bm_frustum(z0, z1, r, 0.002, r * 0.45, 0.002), mats["M_FF_Cloth_ForestWool"], col, 0.0008))
    p.append(mp.create_part("PineGem", mp.bm_octa_crystal((0.0, 0.0, -0.012), 0.004, 0.009), mats["MI_FF_EmeraldRuneGlow"], col, 0.0))
    return p


def build_trinket_solstice_bauble(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("BauCap", mp.bm_cylinder((0.0, 0.0, -0.009), 0.0055, 0.006, 12, "Z"), mats["M_FF_SunGold"], col, 0.0008))
    p.append(mp.create_part("BauOrb", _sphere((0.0, 0.0, -0.026), (0.015, 0.015, 0.015), 18, 12), mats["M_FF_Cloth_CrimsonVelvet"], col, 0.0))
    p.append(mp.create_part("BauBand", mp.bm_torus_tilted((0.0, 0.0, -0.026), 0.0155, 0.0022, (0.0, 0.0, 0.0), 18, 8), mats["M_FF_SunGold"], col, 0.0))
    p.append(mp.create_part("BauGlow", mp.bm_torus_tilted((0.0, 0.0, -0.026), 0.0160, 0.0012, (math.pi * 0.5, 0.0, 0.0), 18, 8), mats["MI_FF_SunGoldGlow"], col, 0.0))
    return p


def build_trinket_starlight_charm(col, mats):
    p = _add_hook_ring(col, mats)
    for k in range(4):
        ang = k * (math.pi * 0.25)
        bm = mp.bm_box((0.0, 0.0, 0.0), (0.032 if k % 2 == 0 else 0.024, 0.005, 0.006))
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 0.0, -0.026)) @ Matrix.Rotation(ang, 4, "Y"), verts=bm.verts)
        p.append(mp.create_part(f"StarRay_{k}", bm, mats["M_FF_SunGold"], col, 0.0008))
    p.append(mp.create_part("StarCore", mp.bm_octa_crystal((0.0, 0.0, -0.026), 0.007, 0.016), mats["MI_FF_CelestialStarlightGlow"], col, 0.0))
    return p


def build_trinket_alchemical_vial(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("VialCap", mp.bm_cylinder((0.0, 0.0, -0.010), 0.006, 0.008, 12, "Z"), mats["M_FF_Copper"], col, 0.0008))
    p.append(mp.create_part("VialBody", mp.bm_cylinder((0.0, 0.0, -0.028), 0.011, 0.028, 14, "Z"), mats["MI_FF_EmeraldRuneGlow"], col, 0.0))
    for rz in (-0.017, -0.039):
        p.append(mp.create_part(f"VialRing_{rz:.3f}", mp.bm_torus_tilted((0.0, 0.0, rz), 0.012, 0.0022, (0.0, 0.0, 0.0), 14, 8), mats["M_FF_Brass"], col, 0.0))
    return p


def build_trinket_arcane_relic(col, mats):
    p = _add_hook_ring(col, mats)
    p.append(mp.create_part("SloopA", mp.bm_torus_tilted((0.0, 0.0, -0.026), 0.015, 0.0038, (math.pi * 0.5, 0.35, 0.0), 20, 10), mats["M_FF_SunGold"], col, 0.0))
    p.append(mp.create_part("SloopB", mp.bm_torus_tilted((0.0, 0.0, -0.026), 0.015, 0.0038, (math.pi * 0.5, -0.35, 0.0), 20, 10), mats["M_FF_MithrilSteel"], col, 0.0))
    p.append(mp.create_part("SloopCore", mp.bm_octa_crystal((0.0, 0.0, -0.026), 0.006, 0.018), mats["MI_FF_AstralVioletGlow"], col, 0.0))
    return p


TRINKET_REGISTRY = [
    ("GuildSeal",      "Desc_Trinket_Default",       build_trinket_guild_seal),
    ("GuildScrip",     "Desc_Trinket_FicsitCoupon",  build_trinket_guild_scrip),
    ("BrassCaliper",   "Desc_Trinket_Checkit",       build_trinket_brass_caliper),
    ("GoldenAcorn",    "Desc_Trinket_Nut",           build_trinket_golden_acorn),
    ("ClockworkHound", "Desc_Trinket_Alpaca",        build_trinket_clockwork_hound),
    ("PineSprig",      "Desc_Trinket_AirFrechener",  build_trinket_pine_sprig),
    ("SolsticeBauble", "Desc_Trinket_FicsmasBall",   build_trinket_solstice_bauble),
    ("StarlightCharm", "Desc_Trinket_FicsmasStar",   build_trinket_starlight_charm),
    ("AlchemicalVial", "Desc_Trinket_NuclearWaste",  build_trinket_alchemical_vial),
    ("ArcaneRelic",    "Desc_Trinket_Somersloop",    build_trinket_arcane_relic),
]

STAFF_SKIN_REGISTRY = [
    ("Default",      ["M_FF_WarmOak", "M_FF_Leather", "M_FF_Brass", "M_FF_WroughtIron", "M_FF_MithrilSteel", "M_FF_EmberGlow"]),
    ("Golden",       ["M_FF_Mahogany", "M_FF_Cloth_CrimsonVelvet", "M_FF_SunGold", "M_FF_SunGold", "M_FF_SunGold", "MI_FF_SunGoldGlow"]),
    ("Neon",         ["M_FF_Cloth_ArcaneIndigo", "M_FF_Cloth_CharcoalWool", "M_FF_MithrilSteel", "M_FF_WroughtIron", "M_FF_SunGold", "MI_FF_ArcaneCyanGlow"]),
    ("Cammo",        ["M_FF_Cloth_ForestWool", "M_FF_Leather", "M_FF_PatinaCopper", "M_FF_WarmOak", "M_FF_Brass", "MI_FF_EmeraldRuneGlow"]),
    ("Worn",         ["M_FF_DarkBasalt", "M_FF_Leather", "M_FF_WroughtIron", "M_FF_WroughtIron", "M_FF_Copper", "M_FF_EmberGlow"]),
    ("Striped",      ["M_FF_Cloth_CrimsonVelvet", "M_FF_Leather", "M_FF_SunGold", "M_FF_WroughtIron", "M_FF_Brass", "MI_FF_RubyBerryGlow"]),
    ("ColoredSides", ["M_FF_PolishedMarble", "M_FF_Cloth_ArcaneIndigo", "M_FF_MithrilSteel", "M_FF_MithrilSteel", "M_FF_SunGold", "MI_FF_CelestialStarlightGlow"]),
    ("HalfNHalf",    ["M_FF_Mahogany", "M_FF_Leather", "M_FF_Copper", "M_FF_Brass", "M_FF_MithrilSteel", "MI_FF_AuroraTealGlow"]),
]


# ---------------------------------------------------------------------------
# Phase 5: Silk Parachute Canopy (exact SK_Parachute.glb 4.90m x 2.65m x 4.60m!)
# ---------------------------------------------------------------------------
def build_silk_parachute(col, mats):
    """Stitched cream-linen medieval glider canopy with crimson heraldic center stripes,
    curved oak cross-spars, brass grommets & taut hemp rigging lines converging to shoulders."""
    canvas, crimson, oak, brass, leather = (
        mats["M_FF_SailCanvas"], mats["M_FF_Cloth_CrimsonVelvet"],
        mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["M_FF_Leather"],
    )
    parts = []

    # 1. Arched ribbed medieval wing canopy spanning X=[-2.40, +2.40], Y=[-1.28, +1.28], Z=[4.65..5.68]
    bm = bmesh.new()
    u_seg, v_seg = 24, 10
    thick = 0.032

    def _canopy_pt(s: float, t: float, dz: float) -> Vector:
        # s in [-1..+1] spanwise, t in [-1..+1] chordwise (-1 front, +1 rear)
        x = 2.42 * s
        chord = 1.28 * (1.0 - 0.24 * s * s)
        y = chord * t
        # Graceful parabolic wing arch + billowed fabric cells between 7 oak ribs!
        arch_z = 5.66 - 0.96 * (s * s)
        camber_z = 0.16 * (1.0 - t * t)
        cell_billow = 0.065 * abs(math.sin(3.0 * math.pi * s)) * (1.0 - 0.4 * t * t)
        return Vector((x, y, arch_z + camber_z + cell_billow + dz))

    top_g = [[bm.verts.new(_canopy_pt(-1 + 2 * iu / u_seg, -1 + 2 * iv / v_seg, thick * 0.5)) for iu in range(u_seg + 1)] for iv in range(v_seg + 1)]
    bot_g = [[bm.verts.new(_canopy_pt(-1 + 2 * iu / u_seg, -1 + 2 * iv / v_seg, -thick * 0.5)) for iu in range(u_seg + 1)] for iv in range(v_seg + 1)]

    for iv in range(v_seg):
        for iu in range(u_seg):
            # Heraldic crimson stripes on center panel & wingtip borders!
            s_mid = abs(-1.0 + 2.0 * (iu + 0.5) / u_seg)
            m_idx = 1 if (s_mid < 0.16 or s_mid > 0.84) else 0
            f1 = bm.faces.new((top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu]))
            f2 = bm.faces.new((bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1], bot_g[iv][iu + 1]))
            f1.material_index = m_idx
            f2.material_index = m_idx
    for iu in range(u_seg):
        bm.faces.new((top_g[0][iu], bot_g[0][iu], bot_g[0][iu + 1], top_g[0][iu + 1])).material_index = 1
        bm.faces.new((top_g[v_seg][iu], top_g[v_seg][iu + 1], bot_g[v_seg][iu + 1], bot_g[v_seg][iu])).material_index = 1
    for iv in range(v_seg):
        bm.faces.new((top_g[iv][0], top_g[iv + 1][0], bot_g[iv + 1][0], bot_g[iv][0])).material_index = 1
        bm.faces.new((top_g[iv][u_seg], bot_g[iv][u_seg], bot_g[iv + 1][u_seg], top_g[iv + 1][u_seg])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    canopy_obj = mp.create_part("Para_Canopy", bm, canvas, col, 0.0, sharp_angle_deg=55.0)
    canopy_obj.data.materials.append(crimson)
    parts.append(canopy_obj)

    # 2. Curved Warm Oak arched cross-spar & 7 chordwise stiffening ribs + brass grommets
    spar_pts = [_canopy_pt(-1.0 + 2.0 * k / 12.0, 0.0, -0.042) for k in range(13)]
    for k in range(len(spar_pts) - 1):
        parts.append(mp.create_part(f"Para_MainSpar_{k}", mp.bm_beam(tuple(spar_pts[k]), tuple(spar_pts[k + 1]), 0.056, 0.048), oak, col, 0.006))

    rib_s_vals = [-0.95, -0.66, -0.33, 0.0, 0.33, 0.66, 0.95]
    for ri, rs in enumerate(rib_s_vals):
        p_front = _canopy_pt(rs, -0.96, -0.025)
        p_mid = _canopy_pt(rs, 0.0, -0.025)
        p_rear = _canopy_pt(rs, 0.96, -0.025)
        parts.append(mp.create_part(f"Para_RibF_{ri}", mp.bm_beam(tuple(p_front), tuple(p_mid), 0.036, 0.032), oak, col, 0.004))
        parts.append(mp.create_part(f"Para_RibR_{ri}", mp.bm_beam(tuple(p_mid), tuple(p_rear), 0.036, 0.032), oak, col, 0.004))
        parts.append(mp.create_part(f"Para_Grom_{ri}", mp.bm_cylinder(tuple(p_mid), 0.042, 0.068, 10, "Z"), brass, col, 0.004))

        # Taut hemp rigging shrouds from each rib front & rear down to left/right shoulder harness ring!
        shoulder = Vector((-0.24 if rs < 0 else (0.24 if rs > 0 else 0.0), 0.05, 1.38))
        if rs == 0.0:
            for sx in (-0.24, 0.24):
                sh = Vector((sx, 0.05, 1.38))
                parts.append(mp.create_part(f"Para_RopeC_{sx:+.2f}", mp.bm_beam(tuple(p_mid), tuple(sh), 0.015, 0.015), leather, col, 0.0))
        else:
            parts.append(mp.create_part(f"Para_RopeF_{ri}", mp.bm_beam(tuple(p_front), tuple(shoulder), 0.014, 0.014), leather, col, 0.0))
            parts.append(mp.create_part(f"Para_RopeR_{ri}", mp.bm_beam(tuple(p_rear), tuple(shoulder), 0.014, 0.014), leather, col, 0.0))

    # 3. Brass shoulder riser spreader bar & carved oak pack frame at shoulders (z=1.18..1.42)
    for sx in (-0.24, 0.24):
        parts.append(mp.create_part(f"Para_Ring_{sx:+.2f}", mp.bm_torus_tilted((sx, 0.05, 1.38), 0.046, 0.012, (math.pi * 0.5, 0.0, 0.0), 14, 8), brass, col, 0.0))
        parts.append(mp.create_part(f"Para_Strap_{sx:+.2f}", mp.bm_beam((sx, 0.05, 1.38), (sx * 0.72, 0.14, 1.15), 0.032, 0.016), leather, col, 0.003))
    parts.append(mp.create_part("Para_YokeBar", mp.bm_beam((-0.24, 0.05, 1.38), (0.24, 0.05, 1.38), 0.026, 0.026), oak, col, 0.004))
    return parts


# ---------------------------------------------------------------------------
# Rendering & Export Helpers
# ---------------------------------------------------------------------------
def _setup_studio(target: Vector, scale: float, transparent: bool) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.get("Acc_World") or bpy.data.worlds.new("Acc_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.050, 0.062, 1.0)
        bg.inputs["Strength"].default_value = 0.88

    for name, off, energy, size in [
        ("A_Key", Vector((1.6, -2.2, 1.8)), 380.0, 1.2),
        ("A_Fill", Vector((-2.0, -1.4, 1.0)), 160.0, 1.8),
        ("A_Rim", Vector((0.3, 2.2, 1.6)), 240.0, 1.2),
    ]:
        l_obj = bpy.data.objects.get(name)
        if not l_obj:
            ld = bpy.data.lights.new(name, type="AREA")
            l_obj = bpy.data.objects.new(name, ld)
            bpy.context.scene.collection.objects.link(l_obj)
        l_obj.location = target + off * scale
        l_obj.data.energy = energy * (scale * scale)
        l_obj.data.size = size * scale
        l_obj.rotation_euler = (target - l_obj.location).to_track_quat("-Z", "Y").to_euler()

    cam_obj = bpy.data.objects.get("A_Cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("A_Cam")
        cam_obj = bpy.data.objects.new("A_Cam", cd)
        bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.data.lens = 56.0
    cam_obj.data.clip_start = 0.003
    cam_obj.data.clip_end = 100.0
    return cam_obj


def _bbox(obj: bpy.types.Object) -> tuple[Vector, float]:
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) * 0.5
    rad = max((p - c).length for p in pts)
    return c, max(rad, 0.015)


def _export_static_fbx(obj: bpy.types.Object, fbx_path: Path) -> int:
    tris = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        colors_type="LINEAR",
        axis_forward="X",
        axis_up="Z",
    )
    return tris


def main() -> None:
    # 1. Build all 10 Trinkets
    trinket_panels = []
    for key, _desc, fn in TRINKET_REGISTRY:
        col, mats = _setup_template()
        parts = fn(col, mats)
        for o in parts:
            mp.apply_box_uv(o.data, texels_per_meter=6.0)
            mp.apply_weighted_normals(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        hero = bpy.context.view_layer.objects.active
        hero.name = f"SM_FF_Trinket_{key}"
        hero.data.name = hero.name
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"{hero.name}.blend"))
        tris = _export_static_fbx(hero, TRINKET_EXP_DIR / f"{hero.name}.fbx")

        c, rad = _bbox(hero)
        cam = _setup_studio(c, max(rad * 6.0, 0.15), transparent=True)
        scene = bpy.context.scene
        scene.render.resolution_x = 512
        scene.render.resolution_y = 512
        cam.location = c + Vector((0.36, -0.90, 0.22)).normalized() * (rad * 4.4)
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        p512 = ICON_TRINKET_DIR / f"T_Icon_Trinket_{key}_512.png"
        p256 = ICON_TRINKET_DIR / f"T_Icon_Trinket_{key}_256.png"
        scene.render.filepath = str(p512)
        bpy.ops.render.render(write_still=True)
        Image.open(p512).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS).save(p256, optimize=True)

        scene.render.film_transparent = False
        scene.render.resolution_x = 320
        scene.render.resolution_y = 320
        tmp = Path(f"/tmp/qa_trinket_{key}.png")
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        trinket_panels.append((key, Image.open(tmp).convert("RGB")))
        print(f"[OK] {hero.name:28s} tris={tris:4d}")

    # Save 5x2 Trinkets QA sheet
    sheet = Image.new("RGB", (320 * 5, 320 * 2), (28, 31, 38))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im) in enumerate(trinket_panels):
        x0, y0 = (idx % 5) * 320, (idx // 5) * 320
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 185, y0 + 28], fill=(16, 18, 24))
        draw.text((x0 + 12, y0 + 11), label, fill=(245, 228, 190))
    sheet.save(QA_DIR / "QA_Trinkets_All10.png", optimize=True)
    print(f"[OK] Saved {QA_DIR / 'QA_Trinkets_All10.png'}")

    # 2. Render all 8 Wardrobe Architect's Staff Skin icons from SM_FF_ArchitectsStaff.blend!
    staff_panels = []
    bpy.ops.wm.open_mainfile(filepath=str(REPO_ROOT / "assets/blender/tier00/SM_FF_ArchitectsStaff.blend"))
    mats = _ensure_all_mats()
    staff_obj = bpy.data.objects["SM_FF_ArchitectsStaff"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o != staff_obj:
            o.hide_render = True
            o.hide_viewport = True
    # Tilt staff cleanly at a dramatic 35-deg icon diagonal for crystal-clear Wardrobe icon readability
    staff_obj.rotation_euler = Euler((math.radians(12.0), math.radians(38.0), math.radians(-18.0)), "XYZ")
    bpy.context.view_layer.update()
    c, rad = _bbox(staff_obj)
    for skin_key, slot_mat_names in STAFF_SKIN_REGISTRY:
        for idx, mname in enumerate(slot_mat_names):
            if idx < len(staff_obj.data.materials):
                staff_obj.data.materials[idx] = mats[mname]
        cam = _setup_studio(c, max(rad * 1.6, 0.5), transparent=True)
        scene = bpy.context.scene
        scene.render.resolution_x = 512
        scene.render.resolution_y = 512
        cam.location = c + Vector((0.45, -0.86, 0.22)).normalized() * (rad * 4.1)
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        p512 = ICON_SKIN_DIR / f"T_Icon_StaffSkin_{skin_key}_512.png"
        p256 = ICON_SKIN_DIR / f"T_Icon_StaffSkin_{skin_key}_256.png"
        scene.render.filepath = str(p512)
        bpy.ops.render.render(write_still=True)
        Image.open(p512).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS).save(p256, optimize=True)

        scene.render.film_transparent = False
        scene.render.resolution_x = 320
        scene.render.resolution_y = 320
        tmp = Path(f"/tmp/qa_staffskin_{skin_key}.png")
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        staff_panels.append((skin_key, Image.open(tmp).convert("RGB")))
        print(f"[OK] Rendered StaffSkin_{skin_key}")

    sheet2 = Image.new("RGB", (320 * 4, 320 * 2), (28, 31, 38))
    draw2 = ImageDraw.Draw(sheet2)
    for idx, (label, im) in enumerate(staff_panels):
        x0, y0 = (idx % 4) * 320, (idx // 4) * 320
        sheet2.paste(im, (x0, y0))
        draw2.rectangle([x0 + 6, y0 + 6, x0 + 180, y0 + 28], fill=(16, 18, 24))
        draw2.text((x0 + 12, y0 + 11), label, fill=(245, 228, 190))
    sheet2.save(QA_DIR / "QA_StaffSkins_All8.png", optimize=True)
    print(f"[OK] Saved {QA_DIR / 'QA_StaffSkins_All8.png'}")

    # 3. Phase 5: Silk Parachute Canopy (SM_FF_SilkParachute_Canopy)
    col, mats = _setup_template()
    p_parts = build_silk_parachute(col, mats)
    for o in p_parts:
        mp.apply_box_uv(o.data, texels_per_meter=0.55)
        mp.apply_weighted_normals(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in p_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = p_parts[0]
    if len(p_parts) > 1:
        bpy.ops.object.join()
    para = bpy.context.view_layer.objects.active
    para.name = "SM_FF_SilkParachute_Canopy"
    para.data.name = para.name
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"{para.name}.blend"))
    tris = _export_static_fbx(para, PARACHUTE_EXP_DIR / f"{para.name}.fbx")
    print(f"[OK] {para.name} tris={tris} mats={[m.name for m in para.data.materials if m]}")

    c, rad = _bbox(para)
    cam = _setup_studio(c, max(rad * 1.1, 2.5), transparent=False)
    scene = bpy.context.scene
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    p_imgs = []
    for tag, dvec in [
        ("hero", Vector((0.62, -0.76, 0.22))),
        ("rear", Vector((-0.62, 0.76, 0.28))),
        ("under", Vector((0.35, -0.78, -0.50))),
    ]:
        cam.location = c + dvec.normalized() * (rad * 4.2)
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        tmp = Path(f"/tmp/qa_para_{tag}.png")
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        p_imgs.append(Image.open(tmp).convert("RGB"))
    strip = Image.new("RGB", (640 * 3, 640))
    for i, im in enumerate(p_imgs):
        strip.paste(im, (i * 640, 0))
    strip.save(QA_DIR / "QA_SilkParachute.png", optimize=True)
    print(f"[DONE] Saved {QA_DIR / 'QA_SilkParachute.png'}")


if __name__ == "__main__":
    main()
