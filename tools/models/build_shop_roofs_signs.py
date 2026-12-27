#!/usr/bin/env python3
"""
Wave S6 Procedural Generator — Timber Slate Roofs (10 variants with explicit hip/valley triangulation)
& Carved Guild Sign Frames & Pole Bracket (4 meshes).

Generates 14 FBX/Blend meshes + 14 icon pairs + QA contact sheets under:
  assets/blender/shop/s6/
  assets/exports/shop/{meshes,icons,qa}/

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_roofs_signs.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "s6"


def _bm_tri_slab(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    thickness: float,
) -> bmesh.types.BMesh:
    """Create a closed crisp-normal triangular roof deck wedge extruded down along Z by thickness."""
    bm = bmesh.new()
    t = [bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2)]
    b = [bm.verts.new((p[0], p[1], p[2] - thickness)) for p in (p0, p1, p2)]
    bm.faces.new(t)
    bm.faces.new(list(reversed(b)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_roof_straight(rise_m: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Straight sloped timber slate roof: HIGH -X (0.20+H), LOW +X (0.20) + 0.46m eave overhang."""
    slate = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0
    z_eave = z_lo - 0.46 * slope
    # Main slate roof slab extending continuously from X=-4.00 to X=+4.46
    parts.append(sc.part("RF_SlateDeck", sc.bm_sloped_quad(-4.00, 4.46, -3.92, 3.92, z_hi, z_eave, z_eave, z_hi, 0.22), slate, col, bevel=0.0))
    # Bargeboard timber fascia strictly flanking -Y/+Y edges (+4cm proud above slate, -2cm deeper soffit)
    for tag, y0, y1 in (("N", -4.02, -3.90), ("P", 3.90, 4.02)):
        parts.append(sc.part(f"RF_Barge_{tag}", sc.bm_sloped_quad(-4.00, 4.45, y0, y1, z_hi + 0.04, z_eave + 0.04, z_eave + 0.04, z_hi + 0.04, 0.28), oak, col, 0.008))
    parts.append(sc.part("RF_RidgeCap", mp.bm_box((-3.88, 0.0, z_hi + 0.06), (0.24, 8.08, 0.14)), iron, col, 0.008))
    parts.append(sc.part("RF_EaveFascia", mp.bm_box((4.42, 0.0, z_eave - 0.12), (0.14, 8.08, 0.22)), brass, col, 0.008))
    # Underside exposed oak rafters & cross purlin
    for off in (-2.40, 0.0, 2.40):
        parts.append(sc.part(f"RF_Rafter_{off}", mp.bm_beam((-3.90, off, z_hi - 0.24), (4.10, off, z_lo - 0.24), 0.18, 0.18), oak, col, 0.008))
    parts.append(sc.part("RF_PurlinMid", mp.bm_box((0.0, 0.0, 0.5 * (z_hi + z_lo) - 0.26), (0.22, 7.90, 0.22)), iron, col, 0.008))
    return parts


def _build_roof_in_corner(rise_m: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Inwards Valley Roof: NN/NP/PP = HIGH (0.20+H), PN(+X,-Y) = LOW (0.20); triangulated along NN(-4,-4)->PP(+4,+4)."""
    slate = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    z_hi = 0.20 + rise_m
    z_lo = 0.20
    p_nn = (-4.0, -4.0, z_hi)
    p_np = (-4.0, 4.0, z_hi)
    p_pp = (4.0, 4.0, z_hi)
    p_pn = (4.0, -4.0, z_lo)

    parts = [
        sc.part("RFC_TriHi", _bm_tri_slab(p_nn, p_pp, p_np, 0.24), slate, col, bevel=0.0),
        sc.part("RFC_TriSlope", _bm_tri_slab(p_nn, p_pn, p_pp, 0.24), slate, col, bevel=0.0),
        # Valley iron gutter beam & high-edge oak ridge fascia
        sc.part("RFC_ValleyBeam", mp.bm_beam((-3.95, -3.95, z_hi + 0.02), (3.95, 3.95, z_hi + 0.02), 0.22, 0.12), brass, col, 0.008),
        sc.part("RFC_ValleyFlankA", mp.bm_beam((-3.95, -3.95, z_hi - 0.18), (3.95, -3.95, z_lo - 0.18), 0.18, 0.24), oak, col, 0.008),
        sc.part("RFC_ValleyFlankB", mp.bm_beam((3.95, 3.95, z_hi - 0.18), (3.95, -3.95, z_lo - 0.18), 0.18, 0.24), oak, col, 0.008),
        sc.part("RFC_UnderStrut", mp.bm_beam((-3.90, -3.90, z_hi - 0.26), (3.90, -3.90, z_lo - 0.26), 0.18, 0.18), iron, col, 0.008),
    ]
    return parts


def _build_roof_out_corner(rise_m: float, mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Outwards Hip Roof: NP(-4,+4) = HIGH (0.20+H), NN/PN/PP = LOW (0.20); hip ridge along NP(-4,+4)->PN(+4,-4) + eaves @ +X=4.46, -Y=-4.46."""
    slate = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0
    z_eave = z_lo - 0.46 * slope

    # Extend outer low edges to X=+4.46 and Y=-4.46 along each planar slope!
    p_np = (-4.00, 4.00, z_hi)
    p_nn_eave = (-4.00, -4.46, z_eave)
    p_pp_eave = (4.46, 4.00, z_eave)
    p_pn_eave = (4.46, -4.46, z_eave)

    return [
        sc.part("RFO_SlopeSideY", _bm_tri_slab(p_np, p_nn_eave, p_pn_eave, 0.24), slate, col, bevel=0.0),
        sc.part("RFO_SlopeSideX", _bm_tri_slab(p_np, p_pn_eave, p_pp_eave, 0.24), slate, col, bevel=0.0),
        # Exposed timber hip ridge & outer bronze eaves fascia
        sc.part("RFO_HipCap", mp.bm_beam(p_np, p_pn_eave, 0.24, 0.16), iron, col, 0.008),
        sc.part("RFO_HipBoss", mp.bm_cylinder((-3.88, 3.88, z_hi + 0.04), 0.20, 0.18, 8, "Z"), brass, col, bevel=0.0),
        sc.part("RFO_EaveY", mp.bm_beam((-3.98, -4.42, z_eave - 0.12), (4.44, -4.42, z_eave - 0.12), 0.16, 0.22), brass, col, 0.008),
        sc.part("RFO_EaveX", mp.bm_beam((4.42, -4.42, z_eave - 0.12), (4.42, 3.98, z_eave - 0.12), 0.16, 0.22), brass, col, 0.008),
        sc.part("RFO_GableBeamA", mp.bm_beam((-3.96, 3.96, z_hi - 0.22), (-3.96, -4.38, z_eave - 0.18), 0.18, 0.20), oak, col, 0.008),
        sc.part("RFO_GableBeamB", mp.bm_beam((-3.96, 3.96, z_hi - 0.22), (4.38, 3.96, z_eave - 0.18), 0.18, 0.20), oak, col, 0.008),
    ]


def _build_sign_frame(
    half_y: float,
    half_z: float,
    border: float,
    back_x_min: float,
    back_x_max: float,
    rim_x_max: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build carved mahogany + brass + iron perimeter frame strictly BEHIND/OUTSIDE the active sign ProxyMesh."""
    oak = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    bdepth = (back_x_max - back_x_min) * 0.65
    bx = back_x_max - 0.5 * bdepth
    rx = 0.5 * (back_x_min + rim_x_max)
    rdepth = rim_x_max - back_x_min

    parts = [
        # Dark iron rear coffer recessed forward of rim backplane so zero faces share X=back_x_min
        sc.part("SF_BackBoard", mp.bm_box((bx, 0.0, 0.0), (bdepth, 2.0 * half_y - 1.95 * border, 2.0 * half_z - 1.95 * border)), iron, col, 0.004),
        # Outer perimeter timber moulding rails outside the widget viewport
        sc.part("SF_RailTop", mp.bm_box((rx, 0.0, half_z - border * 0.5), (rdepth, 2.0 * half_y, border)), oak, col, 0.006),
        sc.part("SF_RailBot", mp.bm_box((rx, 0.0, -half_z + border * 0.5), (rdepth, 2.0 * half_y, border)), oak, col, 0.006),
        sc.part("SF_RailLeft", mp.bm_box((rx, -half_y + border * 0.5, 0.0), (rdepth * 0.96, border, 2.0 * half_z - 1.95 * border)), oak, col, 0.006),
        sc.part("SF_RailRight", mp.bm_box((rx, half_y - border * 0.5, 0.0), (rdepth * 0.96, border, 2.0 * half_z - 1.95 * border)), oak, col, 0.006),
    ]
    # Corner brass escutcheon plates
    for sy in (-half_y + border * 0.55, half_y - border * 0.55):
        for sz in (-half_z + border * 0.55, half_z - border * 0.55):
            parts.append(sc.part(f"SF_Corner_{sy:.2f}_{sz:.2f}", mp.bm_box((rx + 0.004, sy, sz), (rdepth * 1.04, border * 1.15, border * 1.15)), brass, col, 0.004))
    return parts


def _build_sign_post_holder(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_SignPostHolder (SM_PoleHolder_01): X=[-0.079..0.069], Y=[-0.242..0.242], Z=[-0.12..0.12]."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    return [
        sc.part("SPH_ClampBar", mp.bm_box((-0.01, 0.0, 0.0), (0.12, 0.46, 0.16)), iron, col, 0.006),
        sc.part("SPH_Collar", mp.bm_cylinder((0.02, 0.0, 0.0), 0.11, 0.08, 10, "X"), brass, col, bevel=0.0),
        sc.part("SPH_BoltL", mp.bm_cylinder((0.04, -0.17, 0.0), 0.032, 0.06, 8, "X"), brass, col, bevel=0.0),
        sc.part("SPH_BoltR", mp.bm_cylinder((0.04, 0.17, 0.0), 0.032, 0.06, 8, "X"), brass, col, bevel=0.0),
    ]


def main() -> int:
    # 1-4. Straight & Flat Timber Roofs
    for name, icon, rise in (
        ("SM_FF_TimberRoof_Flat", "T_Icon_TimberRoof_Flat", 0.0),
        ("SM_FF_TimberRoof_1m", "T_Icon_TimberRoof_1m", 1.0),
        ("SM_FF_TimberRoof_2m", "T_Icon_TimberRoof_2m", 2.0),
        ("SM_FF_TimberRoof_4m", "T_Icon_TimberRoof_4m", 4.0),
    ):
        ucx = [(f"UCX_{name}_{i+1:02d}", (-3.5 + i * 1.0, 0.0, 0.08 + rise * (1.0 - (i + 0.5) / 8.0)), (1.05, 8.00, 0.34)) for i in range(8)]
        sc.export_shop_mesh(WAVE, name, lambda m, c, r=rise: _build_roof_straight(r, m, c), ucx, icon_name=icon, qa_name=name, az_deg=-38.0, el_deg=26.0)

    # 5-7. Inwards Corner Roofs
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        name = f"SM_FF_TimberRoof_InCorner_{tag}"
        ucx = [(f"UCX_{name}_01", (0.0, 0.0, 0.08 + rise * 0.5), (8.00, 8.00, 0.40 + rise * 0.9))]
        sc.export_shop_mesh(WAVE, name, lambda m, c, r=rise: _build_roof_in_corner(r, m, c), ucx, icon_name=f"T_Icon_TimberRoof_InCorner_{tag}", qa_name=name, az_deg=-42.0, el_deg=26.0)

    # 8-10. Outwards Corner Roofs
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        name = f"SM_FF_TimberRoof_OutCorner_{tag}"
        ucx = [(f"UCX_{name}_01", (0.20, -0.20, 0.08 + rise * 0.45), (8.40, 8.40, 0.40 + rise * 0.9))]
        sc.export_shop_mesh(WAVE, name, lambda m, c, r=rise: _build_roof_out_corner(r, m, c), ucx, icon_name=f"T_Icon_TimberRoof_OutCorner_{tag}", qa_name=name, az_deg=-38.0, el_deg=26.0)

    # 11-14. Carved Guild Sign Frames & Post Holder
    # Large/Huge Billboard Frame: SM_DigitalBillboard_01 bounds X=[-0.34..+0.23], Y=+-3.50, Z=+-1.75 (ProxyMesh strictly clear in front of +0.16!)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_SignBillboardFrame",
        lambda m, c: _build_sign_frame(3.50, 1.76, 0.24, -0.32, 0.14, 0.21, m, c),
        [("UCX_SM_FF_SignBillboardFrame_01", (-0.06, 0.0, 0.0), (0.50, 7.00, 3.52))],
        icon_name="T_Icon_SignBillboardFrame",
        qa_name="SM_FF_SignBillboardFrame",
        az_deg=24.0,
        el_deg=14.0,
    )
    # Display Frame (Medium/Portrait/Square): SM_MediumDigitalSign_01 bounds X=[-0.116..+0.087], Y=+-1.005, Z=+-0.505 (backboard <= +0.055)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_SignDisplayFrame",
        lambda m, c: _build_sign_frame(1.00, 0.505, 0.08, -0.11, 0.052, 0.085, m, c),
        [("UCX_SM_FF_SignDisplayFrame_01", (-0.015, 0.0, 0.0), (0.19, 2.00, 1.01))],
        icon_name="T_Icon_SignDisplayFrame",
        qa_name="SM_FF_SignDisplayFrame",
        az_deg=24.0,
        el_deg=14.0,
    )
    # Label Frame (Small/Wide/VeryWide): SM_SmallDigitalSign_01 bounds X=[-0.12..+0.08], Y=+-1.005, Z=+-0.255 (backboard <= +0.052)
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_SignLabelFrame",
        lambda m, c: _build_sign_frame(1.00, 0.255, 0.055, -0.11, 0.050, 0.078, m, c),
        [("UCX_SM_FF_SignLabelFrame_01", (-0.015, 0.0, 0.0), (0.19, 2.00, 0.51))],
        icon_name="T_Icon_SignLabelFrame",
        qa_name="SM_FF_SignLabelFrame",
        az_deg=24.0,
        el_deg=16.0,
    )
    # Sign Post Bracket
    sc.export_shop_mesh(
        WAVE,
        "SM_FF_SignPostHolder",
        _build_sign_post_holder,
        [("UCX_SM_FF_SignPostHolder_01", (-0.01, 0.0, 0.0), (0.14, 0.48, 0.22))],
        icon_name="T_Icon_SignPostHolder",
        qa_name="SM_FF_SignPostHolder",
        az_deg=35.0,
        el_deg=20.0,
    )

    print("[WAVE S6 COMPLETE] 14 meshes + 14 icon pairs exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
