#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 1m Dressed Stone Castle Battlement:
  - Mesh: SM_FF_DressedStoneBattlement_1m (replaces Build_Wall_Concrete_8x1_C / SM_WallSetConcrete_8x1_01)
  - Exact identity axis bounds matching SM_WallSetConcrete_8x1_01:
      X in [-0.27, +0.27] m (thickness, ~54 cm coping width, 44-50 cm masonry course)
      Y in [-4.00, +4.00] m (8.00 m length along Y)
      Z in [0.00, +1.00] m  (1.00 m height: 0.52 m parapet + 0.48 m merlons)
  - 4 bevelled stone merlons @ Y = (-3.00, -1.00, +1.00, +3.00) with 1.20 m body width,
    leaving 0.80 m embrasure gaps and 0.40 m half-gaps at Y = +-4.00 m for seamless tiling.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_stone_battlement_1m.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = MODELS_DIR.parent
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = REPO_ROOT / "assets" / "qa_renders" / "tier02"

LIGHTS = [
    ("Studio_Key_Light", Vector((10.5, -10.5, 13.0)), 4200.0, 6.0),
    ("Studio_Fill_Light", Vector((-10.0, -7.5, 8.5)), 1800.0, 8.0),
    ("Studio_Rim_Light", Vector((-7.5, 11.5, 11.0)), 2400.0, 5.5),
]


def _make_battlement_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone_wall = mats["M_FF_DressedStoneWall"]
    dressed_stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # 1. Base dressed-stone plinth (Z = 0.00 .. 0.12 m) & main parapet course (Z = 0.08 .. 0.46 m)
    parts.append(
        mp.create_part(
            "Bat_Plinth",
            mp.bm_box((0.0, 0.0, 0.06), (0.50, 8.00, 0.12)),
            dressed_stone,
            col,
            bevel_width=0.012,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            "Bat_ParapetBody",
            mp.bm_box((0.0, 0.0, 0.28), (0.44, 8.00, 0.38)),
            stone_wall,
            col,
            bevel_width=0.015,
            bevel_segments=2,
        )
    )

    # 2. Projecting bevelled string-course sill (Z = 0.44 .. 0.52 m)
    parts.append(
        mp.create_part(
            "Bat_StringCourse",
            mp.bm_box((0.0, 0.0, 0.48), (0.52, 8.00, 0.08)),
            dressed_stone,
            col,
            bevel_width=0.015,
            bevel_segments=2,
        )
    )

    # 3. Four seamless merlons @ Y = -3, -1, +1, +3 (1.20m wide => 0.80m gaps & 0.40m half-gaps at ends)
    merlon_ys = (-3.00, -1.00, +1.00, +3.00)
    for idx, cy in enumerate(merlon_ys):
        parts.append(
            mp.create_part(
                f"Bat_Merlon_{idx}",
                mp.bm_box((0.0, cy, 0.72), (0.46, 1.20, 0.40)),
                stone_wall,
                col,
                bevel_width=0.018,
                bevel_segments=2,
            )
        )
        parts.append(
            mp.create_part(
                f"Bat_Coping_{idx}",
                mp.bm_box((0.0, cy, 0.955), (0.54, 1.28, 0.09)),
                dressed_stone,
                col,
                bevel_width=0.016,
                bevel_segments=2,
            )
        )
        parts.append(
            mp.create_part(
                f"Bat_Corbel_{idx}",
                mp.bm_box((0.0, cy, 0.415), (0.48, 0.26, 0.07)),
                dressed_stone,
                col,
                bevel_width=0.010,
                bevel_segments=1,
            )
        )
        # Subtle vertical wrought-iron tie cramp on both faces of each merlon
        for sx in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"Bat_MerlonCramp_{idx}_{sx:.0f}",
                    mp.bm_box((sx * 0.23, cy, 0.72), (0.03, 0.08, 0.22)),
                    iron,
                    col,
                    bevel_width=0.005,
                    bevel_segments=1,
                )
            )

    # 4. Embrasure iron masonry tie-cramps along parapet course @ Y = -2, 0, +2
    for b_idx, by in enumerate((-2.00, 0.00, +2.00)):
        for sx in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"Bat_WallCrampBar_{b_idx}_{sx:.0f}",
                    mp.bm_box((sx * 0.222, by, 0.27), (0.028, 0.40, 0.06)),
                    iron,
                    col,
                    bevel_width=0.004,
                    bevel_segments=1,
                )
            )
            for dy in (-0.16, +0.16):
                parts.append(
                    mp.create_part(
                        f"Bat_WallCrampPin_{b_idx}_{sx:.0f}_{dy:.2f}",
                        mp.bm_box((sx * 0.226, by + dy, 0.27), (0.032, 0.05, 0.16)),
                        iron,
                        col,
                        bevel_width=0.004,
                        bevel_segments=1,
                    )
                )

    return parts


def main() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    parts = _make_battlement_parts(mats, col)

    ucx_boxes = [
        ("UCX_SM_FF_DressedStoneBattlement_1m_Base", (0.0, 0.0, 0.26), (0.50, 8.00, 0.52)),
        ("UCX_SM_FF_DressedStoneBattlement_1m_M0", (0.0, -3.00, 0.76), (0.50, 1.24, 0.48)),
        ("UCX_SM_FF_DressedStoneBattlement_1m_M1", (0.0, -1.00, 0.76), (0.50, 1.24, 0.48)),
        ("UCX_SM_FF_DressedStoneBattlement_1m_M2", (0.0, +1.00, 0.76), (0.50, 1.24, 0.48)),
        ("UCX_SM_FF_DressedStoneBattlement_1m_M3", (0.0, +3.00, 0.76), (0.50, 1.24, 0.48)),
    ]

    cam_loc = Vector((9.2, -6.2, 3.6))
    target = Vector((0.0, 0.0, 0.45))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_DressedStoneBattlement_1m",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_DressedStoneBattlement_1m.blend",
        fbx_out=EXPORT_DIR / "SM_FF_DressedStoneBattlement_1m.fbx",
        icon_256=ICON_DIR / "T_Icon_DressedStoneBattlement_1m_256.png",
        icon_512=ICON_DIR / "T_Icon_DressedStoneBattlement_1m_512.png",
        cam_lens=42.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_DressedStoneBattlement_1m.png",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
