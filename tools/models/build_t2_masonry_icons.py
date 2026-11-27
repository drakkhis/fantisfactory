#!/usr/bin/env python3
"""
Render studio UI build-menu & Customizer icons for Tier 2 Dressed Stone Architecture:
  - T_Icon_DressedStoneFoundation_{256,512}.png
  - T_Icon_DressedStoneWall_{256,512}.png
  - QA_DressedStone_Architecture.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_masonry_icons.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier02" / "icons"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"


def _set_box_uv(obj: bpy.types.Object, scale: float = 0.25) -> None:
    mp.apply_box_uv(obj.data, texels_per_meter=scale, strip_tag=True)
    mp.apply_weighted_normals(obj)


def _frame(target: Vector, cam_loc: Vector, lens: float = 42.0) -> None:
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in [
        ("Studio_Key_Light", Vector((10.5, -10.5, 13.0)), 4200.0, 6.0),
        ("Studio_Fill_Light", Vector((-10.0, -7.5, 8.5)), 1800.0, 8.0),
        ("Studio_Rim_Light", Vector((-7.5, 11.5, 11.0)), 2400.0, 5.5),
    ]:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)


def render_dressed_stone_foundation_icon() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    stone_f, iron = mats["M_FF_DressedStoneFoundation"], mats["M_FF_WroughtIron"]

    body = mp.create_part("DSFound_Body", mp.bm_box((0.0, 0.0, 1.0), (8.0, 8.0, 2.0)), stone_f, col, bevel_width=0.14, bevel_segments=2)
    _set_box_uv(body, 0.25)
    deck = mp.create_part("DSFound_Deck", mp.bm_box((0.0, 0.0, 2.02), (7.6, 7.6, 0.14)), stone_f, col, bevel_width=0.05, bevel_segments=2)
    _set_box_uv(deck, 0.25)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            co = mp.create_part(f"DSFound_Cramp_{sx}_{sy}", mp.bm_box((sx * 3.88, sy * 3.88, 1.02), (0.34, 0.34, 1.88)), iron, col, bevel_width=0.02, bevel_segments=1)
            _set_box_uv(co, 0.45)

    _frame(Vector((0.0, 0.0, 1.0)), Vector((11.2, -11.2, 8.8)))
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bp = SCRATCH_BLEND_DIR / "Icon_DressedStoneFoundation.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    toolkit.cmd_render_icon(bp, ICON_DIR / "T_Icon_DressedStoneFoundation_256.png", ICON_DIR / "T_Icon_DressedStoneFoundation_512.png")
    mp.render_qa_sheet(bp, mp.QA_T2_DIR / "QA_DressedStone_Architecture.png", Vector((11.2, -11.2, 8.8)), Vector((0.0, 0.0, 1.0)), cam_lens=42.0)


def render_dressed_stone_wall_icon() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    stone_w, stone, iron = mats["M_FF_DressedStoneWall"], mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"]

    panel = mp.create_part("DSWall_Panel", mp.bm_box((0.0, 0.0, 1.88), (7.60, 0.46, 3.24)), stone_w, col, bevel_width=0.04, bevel_segments=2)
    _set_box_uv(panel, 0.25)
    sill = mp.create_part("DSWall_Plinth", mp.bm_box((0.0, 0.0, 0.22), (8.04, 0.60, 0.44)), stone, col, bevel_width=0.03, bevel_segments=2)
    _set_box_uv(sill, 0.35)
    # Fortress battlements crenels along top wall course matching T2_01 moodboard
    for k in range(4):
        cx = -3.0 + k * 2.0
        merlon = mp.create_part(f"DSWall_Merlon_{k}", mp.bm_box((cx, 0.0, 3.82), (1.30, 0.56, 0.64)), stone_w, col, bevel_width=0.03, bevel_segments=2)
        _set_box_uv(merlon, 0.30)
        cop = mp.create_part(f"DSWall_Coping_{k}", mp.bm_box((cx, 0.0, 4.16), (1.42, 0.64, 0.12)), stone, col, bevel_width=0.02, bevel_segments=1)
        _set_box_uv(cop, 0.35)
    for sx in (-1.0, 1.0):
        pier = mp.create_part(f"DSWall_Pier_{sx}", mp.bm_box((sx * 3.82, 0.0, 1.92), (0.48, 0.56, 3.30)), stone, col, bevel_width=0.03, bevel_segments=1)
        _set_box_uv(pier, 0.35)
        band = mp.create_part(f"DSWall_Iron_{sx}", mp.bm_box((sx * 3.82, 0.0, 2.0), (0.52, 0.60, 0.20)), iron, col, bevel_width=0.015, bevel_segments=1)
        _set_box_uv(band, 0.45)

    _frame(Vector((0.0, 0.0, 2.05)), Vector((6.2, -9.2, 4.7)))
    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bp = SCRATCH_BLEND_DIR / "Icon_DressedStoneWall.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    toolkit.cmd_render_icon(bp, ICON_DIR / "T_Icon_DressedStoneWall_256.png", ICON_DIR / "T_Icon_DressedStoneWall_512.png")
    mp.render_qa_sheet(bp, mp.QA_T2_DIR / "QA_DressedStoneWall.png", Vector((6.2, -9.2, 4.7)), Vector((0.0, 0.0, 2.05)), cam_lens=42.0)


def main() -> int:
    render_dressed_stone_foundation_icon()
    render_dressed_stone_wall_icon()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
