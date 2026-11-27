#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0 Equipment:
  - SM_FF_WoodcuttersAxe (Fuel-free starter wood-harvesting axe)
  - T_Icon_WoodcuttersAxe_256 / T_Icon_WoodcuttersAxe_512

Alignment verified against SK_StunSpear_01.glb on Pioneer hand_rSocket:
  - Origin (0, 0, 0): right-hand grip center
  - Shaft runs upward along Blender +Z (bz in [-0.16, +0.75] m)
  - Axe blade edge faces Blender +X (bx up to +0.195 m)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_woodcutters_axe.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

AXE_LIGHTS = [
    ("Studio_Key_Light", Vector((1.5, -1.8, 2.0)), 195.0, 1.3),
    ("Studio_Fill_Light", Vector((-1.7, -1.4, 1.1)), 105.0, 2.0),
    ("Studio_Rim_Light", Vector((-1.0, 1.7, 1.7)), 145.0, 1.4),
]


def _haft_center_x(z: float) -> float:
    """Gentle ergonomic S-curve along the oak axe haft in meters."""
    if z < -0.08:
        t = (-0.08 - z) / 0.08
        return -0.024 * (t * t)
    if z < 0.16:
        return 0.0
    t = max(0.0, min(1.0, (z - 0.16) / 0.60))
    return 0.018 * math.sin(t * math.pi) - 0.010 * (t * t)


def _bm_loft_ellipse(
    stations: list[tuple[float, float, float, float]],
    segments: int = 16,
) -> bmesh.types.BMesh:
    """Create a closed manifold lofted oval shaft from (z, cx, rx, ry) stations."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for z, cx, rx, ry in stations:
        ring: list[bmesh.types.BMVert] = []
        for k in range(segments):
            th = 2.0 * math.pi * k / float(segments)
            x = cx + rx * math.cos(th)
            y = ry * math.sin(th)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_axe_head_sculpt(
    slices: list[tuple[float, float, float, float]],
) -> bmesh.types.BMesh:
    """
    Create a sleek forged axe blade solid from X-stations (x, z_bot, z_top, half_y).
    Top and bottom form clean crisp spines while cheeks taper gracefully into the edge.
    """
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for x, zb, zt, hy in slices:
        hy_safe = max(hy, 0.0011)
        zm = 0.5 * (zb + zt)
        zh = max((zt - zb) * 0.5, 0.002)
        pts = [
            (x, 0.0, zb),
            (x, hy_safe * 0.86, zm - zh * 0.58),
            (x, hy_safe, zm),
            (x, hy_safe * 0.86, zm + zh * 0.58),
            (x, 0.0, zt),
            (x, -hy_safe * 0.86, zm + zh * 0.58),
            (x, -hy_safe, zm),
            (x, -hy_safe * 0.86, zm - zh * 0.58),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    ref_col.hide_viewport = True
    ref_col.hide_render = True

    mats = mp.ensure_t0_materials()
    if "M_FF_MithrilSteel" in bpy.data.materials:
        mats["M_FF_MithrilSteel"] = bpy.data.materials["M_FF_MithrilSteel"]
    else:
        mats["M_FF_MithrilSteel"] = toolkit._build_pbr_material("M_FF_MithrilSteel", "Metal055A")
    return export_col, mats


def build_woodcutters_axe() -> None:
    export_col, mats = _build_scene()
    mat_oak = mats["M_FF_WarmOak"]
    mat_leather = mats["M_FF_Leather"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []

    # 1. Curved Seasoned Oak Haft (bz in [-0.155, +0.746] m, grip centered at z=0.0)
    haft_z = [
        -0.155, -0.130, -0.095, -0.055, 0.000, 0.075, 0.150,
        0.250, 0.360, 0.460, 0.545, 0.600, 0.715, 0.744,
    ]
    haft_stations: list[tuple[float, float, float, float]] = []
    for z in haft_z:
        cx = _haft_center_x(z)
        if z < -0.10:
            t = (-0.10 - z) / 0.055
            rx = 0.022 + 0.011 * t
            ry = 0.017 + 0.004 * t
        elif z <= 0.16:
            rx = 0.022
            ry = 0.016
        elif z < 0.55:
            t = (z - 0.16) / 0.39
            rx = 0.022 - 0.002 * math.sin(t * math.pi) + 0.004 * t
            ry = 0.016 + 0.002 * t
        else:
            t = (z - 0.55) / 0.194
            rx = 0.026 + 0.004 * t
            ry = 0.018 + 0.002 * t
        haft_stations.append((z, cx, rx, ry))

    parts.append(
        mp.create_part(
            "AxeOakHaft",
            _bm_loft_ellipse(haft_stations, segments=18),
            mat_oak,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )

    # 2. Copper Pommel Ferrule Cap (bz in [-0.162, -0.128])
    pom_cx = _haft_center_x(-0.145)
    parts.append(
        mp.create_part(
            "AxePommelFerrule",
            _bm_loft_ellipse(
                [
                    (-0.162, pom_cx - 0.003, 0.031, 0.021),
                    (-0.148, pom_cx - 0.001, 0.036, 0.023),
                    (-0.128, _haft_center_x(-0.128), 0.030, 0.020),
                ],
                segments=18,
            ),
            mat_copper,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )

    # 3. Stitched Leather Grip Bands (bz in [-0.085, +0.152]) + Brass Trim Collars
    for idx in range(7):
        z0 = -0.082 + idx * 0.033
        z1 = z0 + 0.029
        zm = 0.5 * (z0 + z1)
        parts.append(
            mp.create_part(
                f"AxeGripWrap_{idx:02d}",
                _bm_loft_ellipse(
                    [
                        (z0, _haft_center_x(z0), 0.0235, 0.0175),
                        (zm, _haft_center_x(zm), 0.0255, 0.0190),
                        (z1, _haft_center_x(z1), 0.0235, 0.0175),
                    ],
                    segments=18,
                ),
                mat_leather,
                export_col,
                bevel_width=0.0,
                smooth=True,
            )
        )

    for tag, zc in (("Bot", -0.090), ("Top", 0.156)):
        cx = _haft_center_x(zc)
        parts.append(
            mp.create_part(
                f"AxeGripCollar_{tag}",
                _bm_loft_ellipse(
                    [
                        (zc - 0.008, cx, 0.0260, 0.0195),
                        (zc, cx, 0.0275, 0.0205),
                        (zc + 0.008, cx, 0.0260, 0.0195),
                    ],
                    segments=18,
                ),
                mat_copper,
                export_col,
                bevel_width=0.0,
                smooth=True,
            )
        )

    # 4. Leather Overstrike Neck Guard below iron collar (bz in [+0.455, +0.558])
    parts.append(
        mp.create_part(
            "AxeOverstrikeCollar",
            _bm_loft_ellipse(
                [
                    (0.455, _haft_center_x(0.455), 0.0275, 0.0195),
                    (0.506, _haft_center_x(0.506), 0.0292, 0.0208),
                    (0.558, _haft_center_x(0.558), 0.0305, 0.0218),
                ],
                segments=18,
            ),
            mat_leather,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )
    parts.append(
        mp.create_part(
            "AxeOverstrikeCollarRing",
            _bm_loft_ellipse(
                [
                    (0.450, _haft_center_x(0.450), 0.0290, 0.0205),
                    (0.458, _haft_center_x(0.458), 0.0300, 0.0212),
                    (0.466, _haft_center_x(0.466), 0.0290, 0.0205),
                ],
                segments=18,
            ),
            mat_copper,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )

    # 5. Forged Dark Steel Axe Eye, Heavy Poll, Brass Bolster & Curved Bearded Blade
    head_cx = _haft_center_x(0.665)
    # Socket eye sleeve wrapping the haft seamlessly from z=0.565 up to crown 0.742
    parts.append(
        mp.create_part(
            "AxeSteelEyeCheeks",
            _bm_loft_ellipse(
                [
                    (0.562, head_cx + 0.002, 0.038, 0.024),
                    (0.605, head_cx + 0.002, 0.044, 0.028),
                    (0.660, head_cx + 0.002, 0.047, 0.030),
                    (0.710, head_cx + 0.002, 0.045, 0.028),
                    (0.742, head_cx + 0.002, 0.040, 0.024),
                ],
                segments=20,
            ),
            mat_steel,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )
    # Flush forged crown wedge seated solidly into top of eye (z in [0.736, 0.758])
    parts.append(
        mp.create_part(
            "AxeCrownWedge",
            mp.bm_box((head_cx + 0.002, 0.0, 0.747), (0.068, 0.038, 0.022)),
            mat_brass,
            export_col,
            bevel_width=0.004,
            bevel_segments=1,
        )
    )
    # Sculpted rear hammering poll (tapered octagonal butt extending backward to -X)
    parts.append(
        mp.create_part(
            "AxeHammerPoll",
            _bm_axe_head_sculpt(
                [
                    (head_cx - 0.072, 0.614, 0.714, 0.021),
                    (head_cx - 0.056, 0.606, 0.720, 0.025),
                    (head_cx - 0.015, 0.600, 0.728, 0.027),
                ]
            ),
            mat_steel,
            export_col,
            bevel_width=0.002,
            smooth=True,
            bevel_segments=1,
            sharp_angle_deg=35.0,
        )
    )

    # Graceful bearded axe blade profile: continuous 7-station sculpt from eye to gleaming curved bit!
    # Stations 0..3 form the forged blade cheek (M_FF_Steel), 3..6 form the bright honed bit!
    blade_body_slices = [
        (head_cx + 0.018, 0.598, 0.732, 0.026),
        (head_cx + 0.048, 0.592, 0.738, 0.021),
        (head_cx + 0.084, 0.568, 0.748, 0.0155),
        (head_cx + 0.120, 0.530, 0.760, 0.0110),
    ]
    parts.append(
        mp.create_part(
            "AxeBladeCheek",
            _bm_axe_head_sculpt(blade_body_slices),
            mat_steel,
            export_col,
            bevel_width=0.001,
            smooth=True,
            bevel_segments=1,
            sharp_angle_deg=35.0,
        )
    )
    edge_bevel_slices = [
        (head_cx + 0.118, 0.529, 0.761, 0.0112),
        (head_cx + 0.146, 0.514, 0.769, 0.0076),
        (head_cx + 0.172, 0.520, 0.774, 0.0040),
        (head_cx + 0.192, 0.548, 0.764, 0.0013),
    ]
    parts.append(
        mp.create_part(
            "AxeCuttingEdge",
            _bm_axe_head_sculpt(edge_bevel_slices),
            mat_steel,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )

    # Brass shoulder collar & twin side langet straps with copper rivets
    parts.append(
        mp.create_part(
            "AxeEyeLowerCollar",
            _bm_loft_ellipse(
                [
                    (0.556, head_cx + 0.001, 0.036, 0.0235),
                    (0.566, head_cx + 0.001, 0.040, 0.0260),
                    (0.576, head_cx + 0.001, 0.038, 0.0250),
                ],
                segments=18,
            ),
            mat_brass,
            export_col,
            bevel_width=0.0,
            smooth=True,
        )
    )
    for sy in (-1.0, 1.0):
        parts.append(
            mp.create_part(
                f"AxeLanget_{int(sy)}",
                mp.bm_box((head_cx + 0.001, sy * 0.0235, 0.530), (0.026, 0.007, 0.092)),
                mat_brass,
                export_col,
                bevel_width=0.002,
                bevel_segments=1,
            )
        )
        for rz in (0.498, 0.534, 0.592, 0.708):
            parts.append(
                mp.create_part(
                    f"AxeRivet_{int(sy)}_{rz:.3f}",
                    mp.bm_cylinder((head_cx + 0.002, sy * 0.0278, rz), 0.0042, 0.0055, 10, "Y"),
                    mat_copper,
                    export_col,
                    bevel_width=0.0,
                    smooth=True,
                )
            )

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WoodcuttersAxe",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_WoodcuttersAxe_01", (0.055, 0.0, 0.305), (0.290, 0.085, 0.945)),
        ],
        export_col=export_col,
        mat_ucx=mat_steel,
        cam_loc=Vector((0.82, -1.28, 0.42)),
        target=Vector((0.045, 0.0, 0.310)),
        lights=AXE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WoodcuttersAxe.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WoodcuttersAxe.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_WoodcuttersAxe.png",
        cam_lens=44.0,
        texels_per_meter=1.8,
    )

    # Render studio icon angled diagonally (+38 deg roll so pommel is bottom-left, blade head top-right)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_WoodcuttersAxe.blend"))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((0.82, -1.28, 0.42))
        cam.data.lens = 55.0
        toolkit._point_at(cam, Vector((0.045, 0.0, 0.305)))
        roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(38.0)), "XYZ").to_matrix()
        cam.rotation_euler = roll_mat.to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "SM_FF_WoodcuttersAxe.blend"))
    toolkit.cmd_render_icon(
        BLEND_DIR / "SM_FF_WoodcuttersAxe.blend",
        ICON_DIR / "T_Icon_WoodcuttersAxe_256.png",
        ICON_DIR / "T_Icon_WoodcuttersAxe_512.png",
    )


def main() -> int:
    build_woodcutters_axe()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
