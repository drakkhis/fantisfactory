#!/usr/bin/env python3
"""
Phase 2 Procedural Generator — Medieval Thatched Straw Roofs (10 variants).

Replaces vanilla Build_Roof_Tar_* / SM_Roof_Tar_* with a cohesive golden-reed
thatched cottage roof set:
  1-4.   SM_FF_ThatchRoof_{Flat,1m,2m,4m}
  5-7.   SM_FF_ThatchRoof_InCorner_{1m,2m,4m}   (true NP->PN concave V-valley)
  8-10.  SM_FF_ThatchRoof_OutCorner_{1m,2m,4m}  (true NP->PN convex hip + overhanging eaves)

Outputs:
  - assets/blender/shop/p2_thatch/SM_FF_ThatchRoof_*.blend
  - assets/exports/shop/meshes/SM_FF_ThatchRoof_*.fbx
  - assets/exports/shop/icons/T_Icon_ThatchRoof_*_{256,512}.png
  - assets/exports/shop/qa/QA_SM_FF_ThatchRoof_*.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_thatch_roofs.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "p2_thatch"
_UV_SCALE = 0.25  # 2.000 exact tiles across an 8.0m roof span


def _assign_downslope_uv(
    obj: bpy.types.Object,
    down_dir_xy: tuple[float, float],
    slope_tan: float = 0.0,
    uv_scale: float = _UV_SCALE,
    v_shift: float = 0.0,
) -> None:
    """Stamp FF_PRESERVE_UV on obj with UV0 oriented so combed straw V points up-slope and runs down-slope."""
    dx, dy = down_dir_xy
    dlen = max(math.hypot(dx, dy), 1e-6)
    dx /= dlen
    dy /= dlen
    px, py = -dy, dx  # Perpendicular along ridge/eave
    sec_slope = math.sqrt(1.0 + slope_tan * slope_tan)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    preserve = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER)
    if preserve is None:
        preserve = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    for face in bm.faces:
        face[preserve] = 1
        fn = face.normal
        # Side edges/caps use steeper Z wrap so eave end-grain thickness maps cleanly without UV pinching
        for loop in face.loops:
            co = loop.vert.co
            u = (co.x * px + co.y * py) * uv_scale
            s_down = (co.x * dx + co.y * dy) * sec_slope
            if abs(fn.z) < 0.35:
                v = (co.z * 0.45 - s_down) * uv_scale + v_shift
            else:
                v = -s_down * uv_scale + v_shift
            loop[uv_layer].uv = (u, v)

    bm.to_mesh(obj.data)
    bm.free()


def _thatch_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    down_dir_xy: tuple[float, float],
    slope_tan: float,
    bevel: float = 0.018,
    v_shift: float = 0.0,
) -> bpy.types.Object:
    obj = mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=True,
        sharp_angle_deg=44.0,
    )
    _assign_downslope_uv(obj, down_dir_xy, slope_tan=slope_tan, v_shift=v_shift)
    return obj


def _bm_tri_slab(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    p2: tuple[float, float, float],
    thickness: float,
) -> bmesh.types.BMesh:
    """Create a closed crisp triangular prism extruded downward by thickness."""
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


def _build_roof_straight(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Straight sloped thatched straw roof: HIGH -X (0.20+H), LOW +X (0.20) + deep 0.48m tufted eave."""
    thatch = mats["M_FF_ThatchedStraw"]
    oak = mats["M_FF_WarmOak"]
    mahogany = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0
    z_eave = z_lo - 0.48 * slope

    # Main dense combed thatch blanket (32 cm thick + proud +6 cm blanket crown over rafters)
    parts.append(
        _thatch_part(
            "TR_ThatchMain",
            sc.bm_sloped_quad(-4.00, 4.48, -3.96, 3.96, z_hi + 0.06, z_eave + 0.06, z_eave + 0.06, z_hi + 0.06, 0.30),
            thatch,
            col,
            (1.0, 0.0),
            slope,
            bevel=0.022,
        )
    )
    # Stepped overlapping thick eave apron course along lower roof skirt (+2.80..+4.46)
    z_step_hi = z_lo + 0.15 * rise_m
    parts.append(
        _thatch_part(
            "TR_EaveApron",
            sc.bm_sloped_quad(2.80, 4.50, -3.94, 3.94, z_step_hi + 0.08, z_eave + 0.11, z_eave + 0.11, z_step_hi + 0.08, 0.14),
            thatch,
            col,
            (1.0, 0.0),
            slope,
            bevel=0.018,
            v_shift=0.14,
        )
    )

    if rise_m > 0.05:
        # Rounded bundled thatch ridge bolster along HIGH -X crest + mahogany scissor-pole binders!
        parts.append(
            _thatch_part(
                "TR_RidgeBolster",
                mp.bm_cylinder((-3.88, 0.0, z_hi + 0.09), 0.16, 7.96, 10, "Y"),
                thatch,
                col,
                (1.0, 0.0),
                slope,
                bevel=0.012,
                v_shift=0.35,
            )
        )
        # Crossed rustic hazel/mahogany ridge pins & wrought-iron collars tying the crown straw down
        for py in (-3.20, -1.60, 0.0, 1.60, 3.20):
            parts.append(sc.part(f"TR_RidgePoleA_{py:.1f}", mp.bm_beam((-4.10, py - 0.06, z_hi + 0.06), (-3.62, py + 0.06, z_hi + 0.30), 0.055, 0.055), mahogany, col, 0.005))
            parts.append(sc.part(f"TR_RidgePoleB_{py:.1f}", mp.bm_beam((-3.62, py - 0.06, z_hi + 0.04), (-4.10, py + 0.06, z_hi + 0.30), 0.055, 0.055), mahogany, col, 0.005))
        parts.append(sc.part("TR_RidgeRunner", mp.bm_cylinder((-3.86, 0.0, z_hi + 0.24), 0.045, 8.04, 8, "Y"), mahogany, col, 0.004))
    else:
        # Flat roof keeps clean proud hazel/mahogany lashing poles & wrought-iron end staple clamps
        for py in (-2.50, 0.0, 2.50):
            parts.append(sc.part(f"TR_FlatBinder_{py:.1f}", mp.bm_beam((-3.88, py, z_hi + 0.145), (4.40, py, z_eave + 0.145), 0.085, 0.065), mahogany, col, 0.006))
            for cx in (-3.76, 4.28):
                parts.append(sc.part(f"TR_FlatClamp_{py:.1f}_{cx:.1f}", mp.bm_box((cx, py, z_hi + 0.145), (0.14, 0.13, 0.08)), iron, col, 0.005))

    # Gable bargeboards flanking -Y / +Y edges (slightly proud oak timber framing)
    for tag, y0, y1 in (("N", -4.02, -3.90), ("P", 3.90, 4.02)):
        parts.append(sc.part(f"TR_Barge_{tag}", sc.bm_sloped_quad(-4.00, 4.42, y0, y1, z_hi + 0.04, z_eave + 0.04, z_eave + 0.04, z_hi + 0.04, 0.28), oak, col, 0.008))

    # Undercroft exposed oak rafters, mid purlin & wrought-iron bracket ties + eave wall-plate beam
    for off in (-2.50, 0.0, 2.50):
        parts.append(sc.part(f"TR_Rafter_{off:.1f}", mp.bm_beam((-3.90, off, z_hi - 0.26), (4.16, off, z_lo - 0.26), 0.17, 0.17), oak, col, 0.008))
        parts.append(sc.part(f"TR_RafterClip_{off:.1f}", mp.bm_box((0.0, off, 0.5 * (z_hi + z_lo) - 0.26), (0.26, 0.22, 0.22)), iron, col, 0.006))
    parts.append(sc.part("TR_PurlinMid", mp.bm_box((0.0, 0.0, 0.5 * (z_hi + z_lo) - 0.27), (0.18, 7.92, 0.20)), mahogany, col, 0.008))
    parts.append(sc.part("TR_EaveBeam", mp.bm_box((3.92, 0.0, z_lo - 0.22), (0.20, 7.96, 0.20)), oak, col, 0.008))
    return parts


def _build_roof_in_corner(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Inwards Valley Thatch Roof: NP/NN/PP = HIGH (0.20+H), PN(+4,-4) = LOW (0.20); true V-valley along NP->PN."""
    thatch = mats["M_FF_ThatchedStraw"]
    oak = mats["M_FF_WarmOak"]
    mahogany = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0

    p_nn = (-4.0, -4.0, z_hi + 0.06)
    p_np = (-4.0, 4.0, z_hi + 0.06)
    p_pp = (4.0, 4.0, z_hi + 0.06)
    p_pn = (4.0, -4.0, z_lo + 0.06)

    parts = [
        # West slope (x+y <= 0) flows down +X
        _thatch_part("TRC_TriWest", _bm_tri_slab(p_nn, p_pn, p_np, 0.30), thatch, col, (1.0, 0.0), slope, bevel=0.016),
        # North/East slope (x+y >= 0) flows down -Y
        _thatch_part("TRC_TriNorth", _bm_tri_slab(p_np, p_pn, p_pp, 0.30), thatch, col, (0.0, -1.0), slope, bevel=0.016),
        # Diagonal oak & forged-iron rainwater valley gutter along NP(-4,+4)->PN(+4,-4)
        sc.part("TRC_ValleyGutter", mp.bm_beam((-3.94, 3.94, z_hi + 0.04), (3.94, -3.94, z_lo + 0.04), 0.24, 0.14), oak, col, 0.008),
        sc.part("TRC_ValleyChannel", mp.bm_beam((-3.92, 3.92, z_hi + 0.09), (3.92, -3.92, z_lo + 0.09), 0.13, 0.07), iron, col, 0.004),
        # Exposed high-edge thatch ridge bolster sticks along -X and +Y ridges
        _thatch_part("TRC_RidgeBolsterW", mp.bm_cylinder((-3.88, 0.0, z_hi + 0.09), 0.15, 7.92, 10, "Y"), thatch, col, (1.0, 0.0), slope, bevel=0.010, v_shift=0.30),
        _thatch_part("TRC_RidgeBolsterN", mp.bm_cylinder((0.0, 3.88, z_hi + 0.09), 0.15, 7.92, 10, "X"), thatch, col, (0.0, -1.0), slope, bevel=0.010, v_shift=0.30),
        sc.part("TRC_RidgePoleW", mp.bm_cylinder((-3.86, 0.0, z_hi + 0.23), 0.045, 7.98, 8, "Y"), mahogany, col, 0.004),
        sc.part("TRC_RidgePoleN", mp.bm_cylinder((0.0, 3.86, z_hi + 0.23), 0.045, 7.98, 8, "X"), mahogany, col, 0.004),
        # Flanking gable bargeboards & underside valley sleeper beam
        sc.part("TRC_BargeS", mp.bm_beam((-3.95, -3.94, z_hi - 0.12), (3.95, -3.94, z_lo - 0.12), 0.16, 0.26), oak, col, 0.008),
        sc.part("TRC_BargeE", mp.bm_beam((3.94, 3.95, z_hi - 0.12), (3.94, -3.95, z_lo - 0.12), 0.16, 0.26), oak, col, 0.008),
        sc.part("TRC_ValleyBeamUnder", mp.bm_beam((-3.88, 3.88, z_hi - 0.24), (3.88, -3.88, z_lo - 0.24), 0.20, 0.18), mahogany, col, 0.008),
    ]
    return parts


def _build_roof_out_corner(
    rise_m: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Outwards Hip Thatch Roof: NP(-4,+4) = HIGH (0.20+H), NN/PN/PP = LOW (0.20); hip ridge along NP->PN + 0.48m eaves."""
    thatch = mats["M_FF_ThatchedStraw"]
    oak = mats["M_FF_WarmOak"]
    mahogany = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]

    z_hi = 0.20 + rise_m
    z_lo = 0.20
    slope = rise_m / 8.0
    z_eave = z_lo - 0.48 * slope

    p_np = (-4.00, 4.00, z_hi + 0.06)
    p_nn_eave = (-4.00, -4.48, z_eave + 0.06)
    p_pp_eave = (4.48, 4.00, z_eave + 0.06)
    p_pn_eave = (4.48, -4.48, z_eave + 0.06)

    parts = [
        # South-facing hip slope flows down -Y
        _thatch_part("TRO_SlopeSideY", _bm_tri_slab(p_np, p_nn_eave, p_pn_eave, 0.30), thatch, col, (0.0, -1.0), slope, bevel=0.016),
        # East-facing hip slope flows down +X
        _thatch_part("TRO_SlopeSideX", _bm_tri_slab(p_np, p_pn_eave, p_pp_eave, 0.30), thatch, col, (1.0, 0.0), slope, bevel=0.016),
        # Braided thatch bolster seam & rustic mahogany saddle poles running down the NP->PN hip ridge
        _thatch_part("TRO_HipBolster", mp.bm_beam((-3.94, 3.94, z_hi + 0.09), (4.40, -4.40, z_eave + 0.09), 0.26, 0.16), thatch, col, (0.707, -0.707), slope / math.sqrt(2.0), bevel=0.012, v_shift=0.30),
        sc.part("TRO_HipRunner", mp.bm_beam((-3.92, 3.92, z_hi + 0.21), (4.36, -4.36, z_eave + 0.21), 0.09, 0.09), mahogany, col, 0.005),
        sc.part("TRO_HipBoss", mp.bm_cylinder((-3.86, 3.86, z_hi + 0.16), 0.14, 0.26, 8, "Z", radius2=0.08), iron, col, bevel=0.0),
        # Under-eave oak beams & iron wall brackets on the exposed +X and -Y sides
        sc.part("TRO_EaveBeamY", mp.bm_beam((-3.96, -3.96, z_lo - 0.22), (4.00, -3.96, z_lo - 0.22), 0.18, 0.20), oak, col, 0.008),
        sc.part("TRO_EaveBeamX", mp.bm_beam((3.96, -3.96, z_lo - 0.22), (3.96, 3.96, z_lo - 0.22), 0.18, 0.20), oak, col, 0.008),
        sc.part("TRO_GableBeamW", mp.bm_beam((-3.96, 3.96, z_hi - 0.24), (-3.96, -4.36, z_eave - 0.20), 0.18, 0.20), oak, col, 0.008),
        sc.part("TRO_GableBeamN", mp.bm_beam((-3.96, 3.96, z_hi - 0.24), (4.36, 3.96, z_eave - 0.20), 0.18, 0.20), oak, col, 0.008),
    ]
    # Diagonal cross-ties along the hip beam
    for t in (0.20, 0.45, 0.70):
        px = -4.0 + 8.4 * t
        py = 4.0 - 8.4 * t
        pz = (z_hi + 0.18) * (1.0 - t) + (z_eave + 0.18) * t
        parts.append(sc.part(f"TRO_HipCross_{t:.2f}", mp.bm_beam((px - 0.18, py - 0.18, pz - 0.05), (px + 0.18, py + 0.18, pz + 0.06), 0.05, 0.05), mahogany, col, 0.004))
    return parts


def main() -> int:
    only_flat = "--only-flat" in sys.argv
    # 1-4. Straight & Flat Thatched Roofs (exact convex sloped slab UCX)
    for name, icon, rise in (
        ("SM_FF_ThatchRoof_Flat", "T_Icon_ThatchRoof_Flat", 0.0),
        ("SM_FF_ThatchRoof_1m", "T_Icon_ThatchRoof_1m", 1.0),
        ("SM_FF_ThatchRoof_2m", "T_Icon_ThatchRoof_2m", 2.0),
        ("SM_FF_ThatchRoof_4m", "T_Icon_ThatchRoof_4m", 4.0),
    ):
        if only_flat and name != "SM_FF_ThatchRoof_Flat":
            continue
        z_hi = 0.26 + rise
        z_lo = 0.26 - 0.48 * (rise / 8.0)
        ucx_bm = sc.bm_sloped_quad(-4.00, 4.48, -4.00, 4.00, z_hi, z_lo, z_lo, z_hi, 0.32)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_straight(r, m, c),
            [],
            icon_name=icon,
            qa_name=name,
            az_deg=-38.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_bm)],
        )

    # 5-7. Inwards Valley Corner Roofs (2 convex sloped tri-prisms meeting cleanly at NP->PN)
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        if only_flat:
            break
        name = f"SM_FF_ThatchRoof_InCorner_{tag}"
        z_hi = 0.26 + rise
        z_lo = 0.26
        p_nn = (-4.0, -4.0, z_hi)
        p_np = (-4.0, 4.0, z_hi)
        p_pp = (4.0, 4.0, z_hi)
        p_pn = (4.0, -4.0, z_lo)
        ucx_w = _bm_tri_slab(p_nn, p_pn, p_np, 0.30)
        ucx_n = _bm_tri_slab(p_np, p_pn, p_pp, 0.30)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_in_corner(r, m, c),
            [],
            icon_name=f"T_Icon_ThatchRoof_InCorner_{tag}",
            qa_name=name,
            az_deg=-42.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_w), (f"UCX_{name}_02", ucx_n)],
        )

    # 8-10. Outwards Hip Corner Roofs (2 convex sloped tri-prisms meeting cleanly at NP->PN)
    for tag, rise in (("1m", 1.0), ("2m", 2.0), ("4m", 4.0)):
        if only_flat:
            break
        name = f"SM_FF_ThatchRoof_OutCorner_{tag}"
        z_hi = 0.26 + rise
        z_eave = 0.26 - 0.48 * (rise / 8.0)
        p_np = (-4.00, 4.00, z_hi)
        p_nn = (-4.00, -4.48, z_eave)
        p_pp = (4.48, 4.00, z_eave)
        p_pn = (4.48, -4.48, z_eave)
        ucx_y = _bm_tri_slab(p_np, p_nn, p_pn, 0.30)
        ucx_x = _bm_tri_slab(p_np, p_pn, p_pp, 0.30)
        sc.export_shop_mesh(
            WAVE,
            name,
            lambda m, c, r=rise: _build_roof_out_corner(r, m, c),
            [],
            icon_name=f"T_Icon_ThatchRoof_OutCorner_{tag}",
            qa_name=name,
            az_deg=-38.0,
            el_deg=26.0,
            tri_budget=4800,
            ucx_bmeshes=[(f"UCX_{name}_01", ucx_y), (f"UCX_{name}_02", ucx_x)],
        )

    print("[PHASE 2 THATCH ROOFS COMPLETE] 10 meshes + 10 icon pairs + 10 QA sheets exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
