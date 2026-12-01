#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Runic Cipher-Slate (`Desc_HardDrive_C`):
  - SM_FF_RunicCipherSlate (T_Icon_RunicCipherSlate_{256,512} -> Desc_HardDrive_C)

Carved dark basalt octagonal rune-tablet strapped in wrought-iron reliquary rails,
brass shoulder clasps & suspension ring, Sun-Gold inlaid rune rings, and glowing
arcane cyan central sigil crystal. Reuses existing shared materials only
(0 new ShaderMaps), stays well below 5,000 tris, XY-centered at (0,0), grounded Z=0.00m.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t1_cipher_slate.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier01" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier01" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier01" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier01" / "items"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.55, -1.85, 2.25)), 255.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.80, -1.25, 1.35)), 135.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.85, 1.75, 1.85)), 195.0, 1.6),
]


def _bm_octa_plate(
    hx: float,
    hy: float,
    z0: float,
    z1: float,
    taper: float = 0.94,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """Create a chamfered octagonal stone/metal slab between z0..z1."""
    return mp.bm_frustum(z0, z1, hx, hy, hx * taper, hy * taper, cx=cx, cy=cy)


def _bm_diamond_crystal(
    center: tuple[float, float, float],
    rx: float,
    ry: float,
    hz: float,
    rot_z_deg: float = 0.0,
) -> bmesh.types.BMesh:
    """Faceted arcane bipyramid centerpiece gem with flat underside anchor."""
    bm = bmesh.new()
    base_ring = [
        bm.verts.new((rx, 0.0, 0.0)),
        bm.verts.new((0.0, ry, 0.0)),
        bm.verts.new((-rx, 0.0, 0.0)),
        bm.verts.new((0.0, -ry, 0.0)),
    ]
    top_ring = [
        bm.verts.new((rx * 0.62, 0.0, hz * 0.55)),
        bm.verts.new((0.0, ry * 0.62, hz * 0.55)),
        bm.verts.new((-rx * 0.62, 0.0, hz * 0.55)),
        bm.verts.new((0.0, -ry * 0.62, hz * 0.55)),
    ]
    apex = bm.verts.new((0.0, 0.0, hz))

    bm.faces.new(list(reversed(base_ring)))
    for k in range(4):
        kn = (k + 1) % 4
        bm.faces.new((base_ring[k], base_ring[kn], top_ring[kn], top_ring[k]))
        bm.faces.new((top_ring[k], top_ring[kn], apex))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _add_octa_frame_bars(
    prefix: str,
    hx: float,
    hy: float,
    z: float,
    bar_w: float,
    bar_h: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Place 8 mitered perimeter trim bars around an octagonal profile."""
    ch = min(hx, hy) * 0.24
    ring = [
        (-hx + ch, -hy, z),
        (hx - ch, -hy, z),
        (hx, -hy + ch, z),
        (hx, hy - ch, z),
        (hx - ch, hy, z),
        (-hx + ch, hy, z),
        (-hx, hy - ch, z),
        (-hx, -hy + ch, z),
    ]
    for idx in range(8):
        p0 = ring[idx]
        p1 = ring[(idx + 1) % 8]
        parts.append(
            mp.create_part(
                f"{prefix}_{idx}",
                mp.bm_beam(p0, p1, bar_w, bar_h),
                mat,
                col,
                0.0015,
                bevel_segments=1,
            )
        )


def build_runic_cipher_slate() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Forged wrought-iron underside cradle runners & rear cross-straps (grounds slate cleanly)
    for sx in (-0.155, 0.155):
        parts.append(
            mp.create_part(
                f"RCS_IronRunner_{sx:.2f}",
                mp.bm_box((sx, 0.0, 0.011), (0.044, 0.43, 0.022)),
                iron,
                col,
                0.003,
                bevel_segments=1,
            )
        )
    for sy in (-0.145, 0.0, 0.145):
        parts.append(
            mp.create_part(
                f"RCS_RearBrace_{sy:.2f}",
                mp.bm_box((0.0, sy, 0.015), (0.35, 0.032, 0.016)),
                iron,
                col,
                0.002,
                bevel_segments=1,
            )
        )

    # 2. Primary carved dark basalt octagonal tablet slab & stepped inner rune plinth
    parts.append(
        mp.create_part(
            "RCS_BasaltSlab",
            _bm_octa_plate(0.225, 0.275, 0.018, 0.072, taper=0.95),
            basalt,
            col,
            0.006,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "RCS_BasaltInnerPlinth",
            _bm_octa_plate(0.168, 0.214, 0.070, 0.084, taper=0.96),
            basalt,
            col,
            0.004,
            bevel_segments=1,
        )
    )

    # 3. Wrought-iron side armor channels & forged rivets pinning the stone core
    for sx in (-0.214, 0.214):
        parts.append(
            mp.create_part(
                f"RCS_SideGuard_{sx:.2f}",
                mp.bm_box((sx, 0.0, 0.046), (0.030, 0.295, 0.062)),
                iron,
                col,
                0.004,
                bevel_segments=1,
            )
        )
        for ry in (-0.10, 0.0, 0.10):
            parts.append(
                mp.create_part(
                    f"RCS_SideRivet_{sx:.2f}_{ry:.2f}",
                    mp.bm_cylinder((sx * 1.075, ry, 0.046), 0.010, 0.014, 8, "X"),
                    brass,
                    col,
                    0.0,
                )
            )

    # 4. Heavy chamfered Brass corner reliquary clasps hugging all 4 shoulder chamfers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"RCS_BrassClasp_{sx}_{sy}",
                    mp.bm_box((sx * 0.174, sy * 0.222, 0.046), (0.070, 0.070, 0.062), rot_deg=(0.0, 0.0, 45.0 * sx * sy)),
                    brass,
                    col,
                    0.004,
                    bevel_segments=1,
                )
            )
            parts.append(
                mp.create_part(
                    f"RCS_CornerBoss_{sx}_{sy}",
                    mp.bm_cylinder((sx * 0.170, sy * 0.218, 0.080), 0.012, 0.010, 8, "Z"),
                    gold,
                    col,
                    0.002,
                    bevel_segments=1,
                )
            )

    # 5. Top Brass Relic Crown lug + forged Brass suspension ring (iconic talisman silhouette)
    parts.append(
        mp.create_part(
            "RCS_CrownLug",
            mp.bm_box((0.0, 0.276, 0.046), (0.112, 0.040, 0.044)),
            brass,
            col,
            0.004,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "RCS_CrownBail",
            mp.bm_tube_ring((0.0, 0.308, 0.048), 0.044, 0.028, 0.016, 18, "Z"),
            brass,
            col,
            0.002,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "RCS_BottomSeal",
            mp.bm_box((0.0, -0.272, 0.046), (0.116, 0.028, 0.044)),
            brass,
            col,
            0.004,
            bevel_segments=1,
        )
    )

    # 6. Sun-Gold inlaid geometric octagonal frame + central astrolabe rune dial
    _add_octa_frame_bars("RCS_GoldBorder", 0.156, 0.200, 0.086, 0.014, 0.009, gold, col, parts)
    parts.append(
        mp.create_part(
            "RCS_OuterRuneRing",
            mp.bm_tube_ring((0.0, 0.0, 0.088), 0.116, 0.098, 0.010, 24, "Z"),
            gold,
            col,
            0.002,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "RCS_InnerBrassCollar",
            mp.bm_tube_ring((0.0, 0.0, 0.091), 0.068, 0.054, 0.012, 18, "Z"),
            brass,
            col,
            0.002,
            bevel_segments=1,
        )
    )

    # Eight radial Sun-Gold index pips bridging inner collar and outer rune ring
    for k in range(8):
        th = k * (math.pi * 0.25)
        r_mid = 0.083
        px = r_mid * math.cos(th)
        py = r_mid * math.sin(th)
        deg = math.degrees(th)
        parts.append(
            mp.create_part(
                f"RCS_GoldTick_{k}",
                mp.bm_box((px, py, 0.089), (0.028, 0.012, 0.008), rot_deg=(0.0, 0.0, deg)),
                gold,
                col,
                0.001,
                bevel_segments=1,
            )
        )

    # 7. Glowing Arcane Cyan centerpiece focus crystal + symmetric Elder-style carved rune sigils
    parts.append(
        mp.create_part(
            "RCS_CyanBasaltSocket",
            mp.bm_cylinder((0.0, 0.0, 0.088), 0.052, 0.012, 16, "Z"),
            basalt,
            col,
            0.002,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "RCS_CyanCenterCrystal",
            _bm_diamond_crystal((0.0, 0.0, 0.092), 0.044, 0.058, 0.032, rot_z_deg=0.0),
            cyan,
            col,
            0.0015,
            bevel_segments=1,
        )
    )

    # Geometric angular arcane rune sigils (upper trident spear + lower inverted chevron key)
    glyph_bars = [
        # Upper Algiz-like arcane fork
        ((0.0, 0.155, 0.087), (0.012, 0.052, 0.008), 0.0),
        ((-0.020, 0.150, 0.087), (0.010, 0.040, 0.008), 42.0),
        ((0.020, 0.150, 0.087), (0.010, 0.040, 0.008), -42.0),
        ((0.0, 0.173, 0.087), (0.056, 0.010, 0.008), 0.0),
        # Lower diamond-chevron seal
        ((0.0, -0.156, 0.087), (0.030, 0.030, 0.008), 45.0),
        ((-0.034, -0.150, 0.087), (0.010, 0.036, 0.008), -28.0),
        ((0.034, -0.150, 0.087), (0.010, 0.036, 0.008), 28.0),
        ((0.0, -0.175, 0.087), (0.046, 0.010, 0.008), 0.0),
    ]
    for idx, (loc, sz, rz) in enumerate(glyph_bars):
        parts.append(
            mp.create_part(
                f"RCS_CyanGlyph_{idx}",
                mp.bm_box(loc, sz, rot_deg=(0.0, 0.0, rz)),
                cyan,
                col,
                0.001,
                bevel_segments=1,
            )
        )

    # Center XY & ground Z=0.00m
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()

    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[RunicCipherSlate] Pre-export tris={tris}, bounds min={[round(v, 3) for v in mn]}, max={[round(v, 3) for v in mx]}")
    if tris > 5000:
        raise RuntimeError(f"SM_FF_RunicCipherSlate pre-export tri estimate {tris} exceeds 5,000 budget!")

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_RunicCipherSlate",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_RunicCipherSlate_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=basalt,
        cam_loc=Vector((0.56, -0.72, 0.92)),
        target=Vector((0.0, 0.015, 0.032)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_RunicCipherSlate.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunicCipherSlate.fbx",
        icon_256=ICON_DIR / "T_Icon_RunicCipherSlate_256.png",
        icon_512=ICON_DIR / "T_Icon_RunicCipherSlate_512.png",
        cam_lens=55.0,
        texels_per_meter=1.55,
        qa_out=QA_DIR / "QA_SM_FF_RunicCipherSlate.png",
    )


def main() -> int:
    build_runic_cipher_slate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
