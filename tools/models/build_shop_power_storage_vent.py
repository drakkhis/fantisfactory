#!/usr/bin/env python3
"""
Wave S2 Procedural Generator — Wall Power Sconces (Mk1-3 Single/Double),
Workshop Shelf, Apothecary/Alchemist Chests, Timber Draft Wheel & Iron Louvre Grate.

Generates 11 FBX/Blend meshes + 11 icon pairs + QA contact sheets under:
  assets/blender/shop/s2/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_power_storage_vent.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "s2"


def _sconce_tier_spec(tier: int, mats: dict[str, bpy.types.Material]):
    if tier == 1:
        return (
            0.275,
            mats["M_FF_WroughtIron"],
            mats["M_FF_Copper"],
            mats["M_FF_WarmOak"],
            mats["M_FF_EmberGlow"],
        )
    if tier == 2:
        return (
            0.342,
            mats["M_FF_WroughtIron"],
            mats["M_FF_Brass"],
            mats["M_FF_Brass"],
            mats["MI_FF_SunGoldGlow"],
        )
    return (
        0.428,
        mats["M_FF_MithrilSteel"],
        mats["M_FF_SunGold"],
        mats["M_FF_Mahogany"],
        mats["MI_FF_ArcaneCyanGlow"],
    )


def _add_sconce_arm(
    parts: list[bpy.types.Object],
    prefix: str,
    side_sign: float,
    x_start: float,
    tier: int,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    r_max, mat_body, mat_metal, mat_trim, mat_glow = _sconce_tier_spec(tier, mats)
    # Tapered mounting neck + heavy flange collar + coiled insulator + glowing crystal finial
    n_fins = 4 if tier >= 2 else 2
    neck_mid = side_sign * ((x_start + 0.56) * 0.5)
    neck_len = max(0.56 - x_start, 0.22)
    parts.append(sc.part(f"{prefix}_Neck", mp.bm_cylinder((neck_mid, 0.0, 0.0), r_max * 0.42, neck_len, 10, "X", radius2=r_max * 0.34), mat_body, col, 0.006))
    parts.append(sc.part(f"{prefix}_Collar", mp.bm_cylinder((side_sign * 0.58, 0.0, 0.0), r_max * 0.62, 0.14, 12, "X"), mat_metal, col, 0.006))
    parts.append(sc.part(f"{prefix}_CoreBody", mp.bm_cylinder((side_sign * 0.72, 0.0, 0.0), r_max * 0.48, 0.18, 12, "X"), mat_trim, col, 0.006))
    parts.append(sc.part(f"{prefix}_BellCap", mp.bm_cylinder((side_sign * 0.86, 0.0, 0.0), r_max * 0.56, 0.10, 12, "X"), mat_metal, col, 0.005))
    parts.append(sc.part(f"{prefix}_Crystal", mp.bm_cylinder((side_sign * 0.94, 0.0, 0.0), r_max * 0.30, 0.11, 10, "X", radius2=r_max * 0.14), mat_glow, col, 0.004))

    for i in range(n_fins):
        ang = (math.pi / 4.0) + i * (2.0 * math.pi / float(n_fins))
        fy, fz = r_max * 0.68 * math.cos(ang), r_max * 0.68 * math.sin(ang)
        parts.append(sc.part(f"{prefix}_Rib_{i}", mp.bm_beam((side_sign * (x_start + 0.04), fy * 1.15, fz * 1.15), (side_sign * 0.84, fy * 0.78, fz * 0.78), 0.045 + 0.01 * tier, 0.05 + 0.01 * tier), mat_body, col, 0.005))


def _build_sconce(tier: int, double: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    r_max, mat_body, mat_metal, _, _ = _sconce_tier_spec(tier, mats)
    parts: list[bpy.types.Object] = []
    if double:
        parts.append(sc.part("WCS_CenterFlange", mp.bm_cylinder((0.0, 0.0, 0.0), r_max * 0.96, 0.22, 12, "X"), mat_body, col, 0.008))
        parts.append(sc.part("WCS_CenterBand", mp.bm_tube_ring((0.0, 0.0, 0.0), r_max * 0.99, r_max * 0.65, 0.10, 12, "X"), mat_metal, col, 0.005))
        _add_sconce_arm(parts, "WCS_Pos", 1.0, 0.11, tier, mats, col)
        _add_sconce_arm(parts, "WCS_Neg", -1.0, 0.11, tier, mats, col)
    else:
        parts.append(sc.part("WCS_WallPlate", mp.bm_cylinder((0.145, 0.0, 0.0), r_max * 0.96, 0.08, 12, "X"), mat_body, col, 0.008))
        parts.append(sc.part("WCS_WallTrim", mp.bm_cylinder((0.20, 0.0, 0.0), r_max * 0.78, 0.06, 12, "X"), mat_metal, col, 0.006))
        _add_sconce_arm(parts, "WCS_Arm", 1.0, 0.21, tier, mats, col)
    return parts


def _build_workshop_shelf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WorkshopShelf: X=[-2..2], Y=[-1..1], Z=[0..2.125]; open interior bays with thin floor/post UCX."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 4 corner posts + 2 center posts
    for px in (-1.92, 0.0, 1.92):
        for py in (-0.92, 0.92):
            w = 0.15 if abs(px) > 1.0 else 0.11
            parts.append(sc.part(f"WS_Post_{px}_{py}", mp.bm_box((px, py, 1.06), (w, 0.15, 2.12)), oak, col, 0.01))
            parts.append(sc.part(f"WS_Foot_{px}_{py}", mp.bm_box((px, py, 0.06), (w + 0.03, 0.18, 0.12)), iron, col, 0.006))
            if abs(px) > 1.0:
                parts.append(sc.part(f"WS_Cap_{px}_{py}", mp.bm_box((px, py, 2.09), (0.18, 0.18, 0.07)), brass, col, 0.005))

    # Bottom, middle, top shelf decks (open interior bay at Z=[0.18..1.74])
    for idx, z_deck in enumerate((0.11, 1.00, 1.84)):
        parts.append(sc.part(f"WS_Deck_{idx}", mp.bm_box((0.0, 0.0, z_deck), (3.88, 1.88, 0.09)), planks, col, 0.008))
        for sy in (-0.94, 0.94):
            parts.append(sc.part(f"WS_Rail_{idx}_{sy}", mp.bm_box((0.0, sy, z_deck), (3.96, 0.10, 0.13)), iron, col, 0.008))
        for sx in (-1.94, 1.94):
            parts.append(sc.part(f"WS_EndBar_{idx}_{sx}", mp.bm_box((sx, 0.0, z_deck), (0.10, 1.94, 0.13)), iron, col, 0.008))

    # Diagonal X-bracing at left/right end bays
    for sx in (-1.92, 1.92):
        parts.append(sc.part(f"WS_XBraceA_{sx}", mp.bm_beam((sx, -0.88, 0.16), (sx, 0.88, 1.78), 0.055, 0.055), iron, col, 0.005))
        parts.append(sc.part(f"WS_XBraceB_{sx}", mp.bm_beam((sx, 0.88, 0.16), (sx, -0.88, 1.78), 0.055, 0.055), iron, col, 0.005))

    # Top guard bars + front work lantern
    for sy in (-0.92, 0.92):
        parts.append(sc.part(f"WS_TopGuard_{sy}", mp.bm_box((0.0, sy, 2.07), (3.92, 0.07, 0.07)), iron, col, 0.006))
    parts.append(sc.part("WS_Placard", mp.bm_box((0.0, -0.985, 1.84), (0.58, 0.04, 0.16)), brass, col, 0.005))
    parts.append(sc.part("WS_LanternGlow", mp.bm_box((0.0, -0.995, 2.04), (0.18, 0.05, 0.07)), ember, col, 0.003))
    return parts


def _build_storage_chest(hazard: bool, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Apothecary (Medkit) or Alchemist (Hazard) chest: X=[-0.76..0.76], Y=[-0.48..0.51], Z=[0..0.78]."""
    body_mat = mats["M_FF_DarkBasalt"] if hazard else mats["M_FF_Mahogany"]
    lid_mat = mats["M_FF_WroughtIron"] if hazard else mats["M_FF_WarmOak"]
    strap_mat = mats["M_FF_Brass"] if hazard else mats["M_FF_WroughtIron"]
    trim_mat = mats["M_FF_Brass"]
    emblem_mat = mats["M_FF_EmberGlow"] if hazard else mats["MI_FF_RubyBerryGlow"]
    parts: list[bpy.types.Object] = []

    # Heavy corner iron skids & main rectangular coffer box
    parts.append(sc.part("SC_BaseSkid", mp.bm_box((0.0, 0.0, 0.045), (1.50, 0.94, 0.09)), mats["M_FF_WroughtIron"], col, 0.008))
    parts.append(sc.part("SC_BoxBody", mp.bm_box((0.0, 0.0, 0.30), (1.46, 0.90, 0.44)), body_mat, col, 0.014))
    # Beveled cambered chest lid (Z=[0.50..0.775])
    parts.append(sc.part("SC_LidMain", mp.bm_frustum(0.51, 0.77, 0.75, 0.47, 0.66, 0.39), lid_mat, col, 0.012))

    # Wrapping straps across X=-0.50, +0.50 (and mid-clasp at X=0)
    for sx in (-0.50, 0.50):
        parts.append(sc.part(f"SC_StrapBox_{sx}", mp.bm_box((sx, 0.0, 0.31), (0.09, 0.94, 0.46)), strap_mat, col, 0.006))
        bm_strap = mp.bm_frustum(0.51, 0.782, 0.048, 0.482, 0.048, 0.402)
        bmesh.ops.translate(bm_strap, vec=(sx, 0.0, 0.0), verts=bm_strap.verts)
        parts.append(sc.part(f"SC_StrapLid_{sx}", bm_strap, strap_mat, col, 0.005))

    # Front lockplate on +Y=0.47..0.51 + side bronze carrying handles
    parts.append(sc.part("SC_LockPlate", mp.bm_box((0.0, 0.475, 0.48), (0.28, 0.06, 0.22)), trim_mat, col, 0.006))
    parts.append(sc.part("SC_HaspEmblem", mp.bm_box((0.0, 0.502, 0.50), (0.14, 0.03, 0.14)), emblem_mat, col, 0.004))
    if not hazard:
        # Apothecary cross bars on top/front crest
        parts.append(sc.part("SC_CrossH", mp.bm_box((0.0, 0.0, 0.768), (0.34, 0.11, 0.024)), emblem_mat, col, 0.003))
        parts.append(sc.part("SC_CrossV", mp.bm_box((0.0, 0.0, 0.768), (0.11, 0.34, 0.024)), emblem_mat, col, 0.003))
    else:
        for sx in (-0.28, 0.28):
            parts.append(sc.part(f"SC_HazRib_{sx}", mp.bm_box((sx, 0.46, 0.30), (0.07, 0.04, 0.38)), emblem_mat, col, 0.004))
    for sx in (-0.75, 0.75):
        parts.append(sc.part(f"SC_Handle_{sx}", mp.bm_box((sx, 0.0, 0.34), (0.035, 0.26, 0.07)), trim_mat, col, 0.004))
    return parts


def _build_draft_wheel(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_TimberDraftWheel: X=[-1.146..1.146], Y=[-1.90..1.90], Z=[-1.90..1.90]; circular blower along X."""
    stone = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("TDW_StoneCasing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.89, 1.54, 2.08, 22, "X"), stone, col, bevel=0.0))
    for sx in (-1.07, 1.07):
        parts.append(sc.part(f"TDW_IronBezel_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 1.90, 1.50, 0.14, 22, "X"), iron, col, bevel=0.0))
        parts.append(sc.part(f"TDW_BrassLip_{sx}", mp.bm_tube_ring((sx * 1.04, 0.0, 0.0), 1.60, 1.48, 0.06, 22, "X"), brass, col, bevel=0.0))

    # Central axle spider & geared brass spinner hub
    parts.append(sc.part("TDW_HubBody", mp.bm_cylinder((0.0, 0.0, 0.0), 0.42, 1.56, 16, "X"), iron, col, bevel=0.0))
    parts.append(sc.part("TDW_HubBand", mp.bm_cylinder((0.0, 0.0, 0.0), 0.45, 0.38, 16, "X"), brass, col, bevel=0.0))
    parts.append(sc.part("TDW_EmberRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.47, 0.39, 0.12, 16, "X"), ember, col, bevel=0.0))
    for sx in (-0.82, 0.82):
        parts.append(sc.part(f"TDW_NoseCone_{sx}", mp.bm_cylinder((sx, 0.0, 0.0), 0.28, 0.18, 14, "X", radius2=0.14), brass, col, 0.005))
        # Radial spider struts bracing hub to outer ring (kept thin so throat stays dramatic)
        for k in range(4):
            th = math.radians(45.0 + 90.0 * k)
            parts.append(sc.part(f"TDW_Spider_{sx}_{k}", mp.bm_beam((sx * 0.92, 0.40 * math.cos(th), 0.40 * math.sin(th)), (sx * 0.92, 1.52 * math.cos(th), 1.52 * math.sin(th)), 0.075, 0.095), iron, col, 0.006))

    # 8 pitched oak+iron fan paddle blades inside X=[-0.55..0.55]
    for i in range(8):
        th = 2.0 * math.pi * i / 8.0
        bm = mp.bm_box((0.0, 0.0, 0.0), (0.64, 1.06, 0.065))
        rot_pitch = Euler((math.radians(28.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        rot_rad = Euler((th, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        trans = Matrix.Translation((0.0, 0.96 * math.cos(th), 0.96 * math.sin(th)))
        bmesh.ops.transform(bm, matrix=trans @ rot_rad @ rot_pitch, verts=bm.verts)
        parts.append(sc.part(f"TDW_Blade_{i}", bm, oak, col, 0.006))
    return parts


def _build_louvre_grate(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_IronLouvreGrate: X=[-0.815..0.815], Y=[-1.908..1.908], Z=[-1.908..1.908]; circular rose vent along X."""
    stone = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("ILG_StoneFrame", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.895, 1.56, 1.48, 22, "X"), stone, col, bevel=0.0))
    for sx in (-0.75, 0.75):
        parts.append(sc.part(f"ILG_IronTrim_{sx}", mp.bm_tube_ring((sx, 0.0, 0.0), 1.91, 1.53, 0.12, 22, "X"), iron, col, bevel=0.0))

    # Angled iron louver slats cropped cleanly inside circular stone opening (R_chord = 1.58)
    for k, z_slat in enumerate((-1.22, -0.82, -0.41, 0.0, 0.41, 0.82, 1.22)):
        chord_half = math.sqrt(max(1.57 * 1.57 - z_slat * z_slat, 0.16))
        bm = mp.bm_box((0.0, 0.0, 0.0), (0.68, chord_half * 1.98, 0.065))
        rot_louvre = Euler((0.0, math.radians(-26.0), 0.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 0.0, z_slat)) @ rot_louvre, verts=bm.verts)
        parts.append(sc.part(f"ILG_Slat_{k}", bm, iron, col, 0.005))

    # Crossed vertical brass stanchions & central rose boss
    for sy in (-0.64, 0.0, 0.64):
        h = 2.0 * math.sqrt(max(1.58 * 1.58 - sy * sy, 0.25))
        parts.append(sc.part(f"ILG_Bar_{sy}", mp.bm_box((0.0, sy, 0.0), (0.14, 0.09, h)), brass, col, 0.006))
    parts.append(sc.part("ILG_RoseHub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.34, 0.26, 14, "X"), copper, col, 0.008))
    return parts


def main() -> int:
    # 1-6. Wall Power Sconces Mk1-Mk3 (Single & Double)
    for tier in (1, 2, 3):
        sc.export_shop_mesh(
            WAVE,
            f"SM_FF_WallConduitSconce_Mk{tier}",
            lambda m, c, t=tier: _build_sconce(t, False, m, c),
            [(f"UCX_SM_FF_WallConduitSconce_Mk{tier}_01", (0.56, 0.0, 0.0), (0.88, 0.56 + 0.12 * (tier - 1), 0.56 + 0.12 * (tier - 1)))],
            icon_name=f"T_Icon_WallConduitSconce_Mk{tier}",
            qa_name=f"SM_FF_WallConduitSconce_Mk{tier}",
            az_deg=-42.0,
            el_deg=20.0,
        )
        sc.export_shop_mesh(
            WAVE,
            f"SM_FF_WallConduitSconceDouble_Mk{tier}",
            lambda m, c, t=tier: _build_sconce(t, True, m, c),
            [(f"UCX_SM_FF_WallConduitSconceDouble_Mk{tier}_01", (0.0, 0.0, 0.0), (1.96, 0.56 + 0.12 * (tier - 1), 0.56 + 0.12 * (tier - 1)))],
            icon_name=f"T_Icon_WallConduitSconceDouble_Mk{tier}",
            qa_name=f"SM_FF_WallConduitSconceDouble_Mk{tier}",
            az_deg=-42.0,
            el_deg=20.0,
        )

    # 7. Workshop Shelf (perimeter/deck UCX so crates placed inside shelves do not bounce)
    shelf_ucx = [
        ("UCX_SM_FF_WorkshopShelf_01", (0.0, 0.0, 0.08), (3.94, 1.94, 0.16)),
        ("UCX_SM_FF_WorkshopShelf_02", (0.0, 0.0, 1.84), (3.94, 1.94, 0.14)),
        ("UCX_SM_FF_WorkshopShelf_03", (-1.92, 0.0, 1.06), (0.16, 1.94, 2.12)),
        ("UCX_SM_FF_WorkshopShelf_04", (1.92, 0.0, 1.06), (0.16, 1.94, 2.12)),
    ]
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_WorkshopShelf",
        _build_workshop_shelf,
        shelf_ucx,
        icon_name="T_Icon_WorkshopShelf",
        qa_name="SM_FF_WorkshopShelf",
        tri_budget=8000,
        az_deg=-36.0,
        el_deg=20.0,
    )

    # 8 & 9. Apothecary & Alchemist Chests
    for mesh_name, icon_name, is_haz in (
        ("SM_FF_ApothecaryChest", "T_Icon_ApothecaryChest", False),
        ("SM_FF_AlchemistChest", "T_Icon_AlchemistChest", True),
    ):
        sc.export_shop_mesh(
            WAVE,
            mesh_name,
            lambda m, c, hz=is_haz: _build_storage_chest(hz, m, c),
            [(f"UCX_{mesh_name}_01", (0.0, 0.0, 0.39), (1.50, 0.96, 0.78))],
            icon_name=icon_name,
            qa_name=mesh_name,
            az_deg=55.0,
            el_deg=24.0,
        )

    # 10 & 11. Timber Draft Wheel & Iron Louvre Grate
    fan_ucx: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] = []
    sc.add_perimeter_ring_ucx(fan_ucx, "SM_FF_TimberDraftWheel", (0.0, 0.0, 0.0), "X", 1.50, 1.90, 2.26, start_idx=1)
    fan_ucx.append(("UCX_SM_FF_TimberDraftWheel_05", (0.0, 0.0, 0.0), (1.56, 0.85, 0.85)))
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_TimberDraftWheel",
        _build_draft_wheel,
        fan_ucx,
        icon_name="T_Icon_TimberDraftWheel",
        qa_name="SM_FF_TimberDraftWheel",
        az_deg=-34.0,
        el_deg=18.0,
    )

    sc.export_shop_mesh(
        WAVE,
        "SM_FF_IronLouvreGrate",
        _build_louvre_grate,
        [("UCX_SM_FF_IronLouvreGrate_01", (0.0, 0.0, 0.0), (1.60, 3.80, 3.80))],
        icon_name="T_Icon_IronLouvreGrate",
        qa_name="SM_FF_IronLouvreGrate",
        az_deg=-34.0,
        el_deg=18.0,
    )

    print("[WAVE S2 COMPLETE] 11 meshes + 11 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
