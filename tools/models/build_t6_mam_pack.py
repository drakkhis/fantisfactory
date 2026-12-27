#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 MAM Unlock Buildables (AAA Pass):
  1. SM_FF_ArcaneProgrammableSplitter      (Build_ConveyorAttachmentSplitterProgrammable_C)
  2. SM_FF_ArcaneProgrammableLiftSplitter  (Build_ConveyorAttachmentSplitterProgrammableLift_C)
  3. SM_FF_AstralScryingSpire              (Build_RadarTower_C static body + Foot_01..04)
  4. SM_FF_AstralScryingSpire_Crown        (Build_RadarTower_C rotating astrolabe crown at Z=104m)
  5. SM_FF_AstralPowerAugmenter            (Build_AlienPowerBuilding_C static body + Input0 + 8 sockets)
  6. SM_FF_AstralPowerAugmenter_Core       (Build_AlienPowerBuilding_C rotating astral nexus core at Z=15.5m)

Coordinate & Invariant Rules:
  - Uses ONLY existing manifest materials (notably MI_FF_AstralVioletGlow and single-walled M_FF_ClearCisternGlass).
  - Never calls center_xy_and_ground_z0 on static buildables (preserves exact vanilla pivots, ports, and Foot_* sockets).
  - Rotating attachments (Crown, Core) are centered cleanly around (0,0,0) and composited at runtime offsets for icons/QA.
  - All belt hoods recess matte-black M_FF_PortVoid inset planes with >= 0.15 m approach clearance.
  - Budgets: <= 5k tris (splitters), <= 12k tris (towers/bases), <= 4k tris (rotating sub-meshes).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_mam_pack.py
"""

from __future__ import annotations

import argparse
import math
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

BLEND_DIR = REPO_ROOT / "build" / "models" / "mam"
ICON_SCENE_DIR = REPO_ROOT / "build" / "icon_scenes"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

SMALL_LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -8.5, 9.5)), 2400.0, 5.5),
    ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.5)), 1050.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.0, 8.5, 9.0)), 1350.0, 5.5),
]

LARGE_LIGHTS = [
    ("Studio_Key_Light", Vector((38.0, -42.0, 55.0)), 32000.0, 22.0),
    ("Studio_Fill_Light", Vector((-34.0, -28.0, 32.0)), 14000.0, 26.0),
    ("Studio_Rim_Light", Vector((-26.0, 36.0, 44.0)), 18000.0, 22.0),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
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


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _ue_sockets(pts: list[tuple[str, float, float, float]]) -> list[tuple[str, tuple[float, float, float]]]:
    return [(n, (x / 100.0, -y / 100.0, z / 100.0)) for n, x, y, z in pts]


# ---------------------------------------------------------------------------
# 1-2. Arcane Programmable Splitter & Lift Variant
# ---------------------------------------------------------------------------

def _build_programmable_splitter(is_lift: bool) -> None:
    mesh_name = "SM_FF_ArcaneProgrammableLiftSplitter" if is_lift else "SM_FF_ArcaneProgrammableSplitter"
    icon_stem = "T_Icon_ArcaneProgrammableLiftSplitter" if is_lift else "T_Icon_ArcaneProgrammableSplitter"

    col, m = _setup_scene()
    basalt, iron, mithril, brass, gold, cyan, violet, glass, void = (
        m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"],
        m["M_FF_Brass"], m["M_FF_SunGold"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AstralVioletGlow"], m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []
    prefix = "PLS" if is_lift else "PS"

    pier_z_bot = -0.52 if is_lift else -0.48
    pier_z_top = 1.66 if is_lift else 1.68

    # 1. Notched Octagonal Basalt Footing & Iron Inner Deck (0.96m-wide x 0.54m-deep notches on all 4 sides)
    slab_z0 = -0.50 if is_lift else -0.48
    parts.append(
        _p(
            f"{prefix}_BaseSlab",
            mp.bm_notched_octagon_slab(slab_z0, 0.04, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            basalt,
            col,
            0.018,
        )
    )
    parts.append(
        _p(
            f"{prefix}_DeckPlate",
            mp.bm_notched_octagon_slab(0.04, 0.34, outer_x=1.85, outer_y=1.85, chamfer=0.69, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            iron,
            col,
            0.014,
        )
    )

    # 2. Corner 45-Deg Chamfered Mithril-Clad Basalt Piers & Astral Jewel Corners
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"{prefix}_Corner_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, pier_z_bot, pier_z_top, inner_xy=1.06, outer_xy=1.86, chamfer_sum=3.03), basalt, col, 0.016))
            parts.append(_p(f"{prefix}_CornerClad_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, 0.78, 1.02, inner_xy=1.04, outer_xy=1.89, chamfer_sum=3.08), mithril, col, 0.012))
            parts.append(_p(f"{prefix}_CornerGold_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, pier_z_top - 0.14, pier_z_top, inner_xy=1.04, outer_xy=1.88, chamfer_sum=3.07), gold, col, 0.01))
            chamfer_yaw = math.degrees(math.atan2(sy, sx))
            parts.append(_p(f"{prefix}_CornerGem_{sx}_{sy}", mp.bm_box((sx * 1.53, sy * 1.53, 1.32), (0.14, 0.28, 0.30), rot_deg=(0.0, 0.0, chamfer_yaw)), violet, col, 0.008))

    # 3. Central Astrolabe Core Housing (safely behind +-1.29m PortVoid front faces)
    if is_lift:
        parts.append(_p(f"{prefix}_LiftBody", mp.bm_box((0.0, 0.0, 1.00), (2.44, 2.44, 1.48)), basalt, col, 0.016))
    else:
        parts.append(_p(f"{prefix}_CoreHousing", mp.bm_cylinder((0.0, 0.0, 0.94), 0.98, 1.18, 12, "Z"), mithril, col, 0.012))

    # 4. Four Notched Belt Port Pockets (+X/-X/+Y/-Y) with Split Shoulders & Recessed +-1.26m Port Voids
    # Unified I/O rule: Input = M_FF_WroughtIron, Output = M_FF_Brass (closed/non-port lift sides = M_FF_WroughtIron)
    if is_lift:
        port_defs = (
            ("PX", (+1.0, 0.0), True, iron),
            ("NX", (-1.0, 0.0), True, iron),
            ("PY", (0.0, +1.0), False, brass),
            ("NY", (0.0, -1.0), False, brass),
        )
    else:
        port_defs = (
            ("PX", (+1.0, 0.0), True, iron),
            ("NX", (-1.0, 0.0), True, brass),
            ("PY", (0.0, +1.0), False, brass),
            ("NY", (0.0, -1.0), False, brass),
        )
    for pname, (dx, dy), along_x, mat_port in port_defs:
        ax_sh = dx * 1.615
        ax_jb = dx * 1.565
        ax_bk = dx * 1.295
        ay_sh = dy * 1.615
        ay_jb = dy * 1.565
        ay_bk = dy * 1.295
        lintel_top = 1.66 if is_lift else 1.68
        lintel_cz = 0.5 * (1.44 + lintel_top)
        lintel_hz = lintel_top - 1.44
        jamb_cz = 0.5 * (0.34 + lintel_top)
        jamb_hz = lintel_top - 0.34
        if along_x:
            parts.append(_p(f"{prefix}_BackLintel_{pname}", mp.bm_box((ax_bk, 0.0, lintel_cz), (0.11, 1.88, lintel_hz)), mat_port, col, 0.01))
            parts.append(_p(f"{prefix}_BackSill_{pname}", mp.bm_box((ax_bk, 0.0, 0.29), (0.11, 1.88, 0.14)), iron, col, 0.008))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_LintelSh_{pname}_{s}", mp.bm_box((ax_sh, s * 0.805, lintel_cz - 0.002), (0.57, 0.65, lintel_hz - 0.005)), mat_port, col, 0.012))
                parts.append(_p(f"{prefix}_SillSh_{pname}_{s}", mp.bm_box((dx * 1.61, s * 0.805, 0.29), (0.56, 0.65, 0.14)), iron, col, 0.01))
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((ax_jb, s * 1.02, jamb_cz), (0.65, 0.20, jamb_hz)), mat_port, col, 0.01))
        else:
            parts.append(_p(f"{prefix}_BackLintel_{pname}", mp.bm_box((0.0, ay_bk, lintel_cz), (1.88, 0.11, lintel_hz)), mat_port, col, 0.01))
            parts.append(_p(f"{prefix}_BackSill_{pname}", mp.bm_box((0.0, ay_bk, 0.29), (1.88, 0.11, 0.14)), iron, col, 0.008))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_LintelSh_{pname}_{s}", mp.bm_box((s * 0.805, ay_sh, lintel_cz - 0.002), (0.65, 0.57, lintel_hz - 0.005)), mat_port, col, 0.012))
                parts.append(_p(f"{prefix}_SillSh_{pname}_{s}", mp.bm_box((s * 0.805, dy * 1.61, 0.29), (0.65, 0.56, 0.14)), iron, col, 0.01))
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((s * 1.02, ay_jb, jamb_cz), (0.20, 0.65, jamb_hz)), mat_port, col, 0.01))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        mp.add_port_void_plane(
            parts, f"{prefix}_PortVoid_{pname}", (dx * 1.26, dy * 1.26, 0.90),
            1.86, 1.10, n_axis, col, thickness=0.06, mat_void=void,
        )

    if is_lift:
        parts.append(
            _p(
                f"{prefix}_TopDeck",
                mp.bm_notched_octagon_slab(1.66, 2.02, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                mithril,
                col,
                0.018,
            )
        )
        for wx, wy, sx, sy in (
            (0.0, +1.08, 2.38, 0.22),
            (0.0, -1.08, 2.38, 0.22),
            (+1.08, 0.0, 0.22, 1.94),
            (-1.08, 0.0, 0.22, 1.94),
        ):
            parts.append(_p(f"{prefix}_TopWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, 2.40), (sx, sy, 0.76)), gold, col, 0.012))
            parts.append(_p(f"{prefix}_TopRune_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.05, wy * 1.05, 2.74), (sx * 1.04, sy * 1.04, 0.12)), cyan, col, 0.005, smooth=False))
            parts.append(_p(f"{prefix}_BotWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, -0.58), (sx, sy, 0.34)), brass, col, 0.012))
        parts.append(_p(f"{prefix}_TopLiftVoid", mp.bm_box((0.0, 0.0, 2.66), (1.94, 1.94, 0.06)), void, col, 0.0))
        parts.append(_p(f"{prefix}_BotLiftVoid", mp.bm_box((0.0, 0.0, -0.71), (1.94, 1.94, 0.06)), void, col, 0.0))
    else:
        # 5. Notched Roof Plate + Compact Frustum + Clear Arcane Routing Dome (<= +-1.32m)
        parts.append(
            _p(
                f"{prefix}_RoofPlate",
                mp.bm_notched_octagon_slab(1.68, 2.00, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                mithril,
                col,
                0.016,
            )
        )
        parts.append(_p(f"{prefix}_RoofBase", mp.bm_frustum(2.00, 2.26, 1.32, 1.32, 1.14, 1.14), basalt, col, 0.016))
        parts.append(_p(f"{prefix}_DomeRing", mp.bm_tube_ring((0.0, 0.0, 2.30), 0.96, 0.72, 0.14, 16, "Z"), gold, col, 0.0))
        parts.append(_p(f"{prefix}_LogicPrism", mp.bm_cylinder((0.0, 0.0, 2.62), 0.44, 0.56, 6, "Z", radius2=0.16), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_PrismOrb", mp.bm_cylinder((0.0, 0.0, 2.36), 0.52, 0.16, 8, "Z"), violet, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_DomeCrown", mp.bm_cylinder((0.0, 0.0, 2.94), 0.84, 0.12, 16, "Z", radius2=0.45), brass, col, 0.0))
        parts.append(_p(f"{prefix}_SightGlass", mp.bm_open_cylinder((0.0, 0.0, 2.62), 0.82, 0.56, 16), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    _check_budget(mesh_name, parts, 5000)
    z_ctr = 1.05 if not is_lift else 1.04
    ucx_boxes = mp.build_notched_junction_ucx(
        mesh_name,
        core_z0=-0.74 if is_lift else -0.48,
        core_z1=2.80 if is_lift else 2.98,
        pier_z0=-0.52 if is_lift else -0.48,
        pier_z1=2.02 if is_lift else 2.00,
    )
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((7.2, -7.4, 6.2)),
        target=Vector((0.0, 0.0, z_ctr)),
        lights=SMALL_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=ICON_DIR / f"{icon_stem}_256.png",
        icon_512=ICON_DIR / f"{icon_stem}_512.png",
        cam_lens=46.0,
        texels_per_meter=0.55,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
    )


# ---------------------------------------------------------------------------
# 3-4. Astral Scrying Spire (Build_RadarTower_C): Static Tower + Rotating Crown
# ---------------------------------------------------------------------------

SCRYING_SPIRE_SOCKETS = _ue_sockets([
    ("Foot_01", 375.0, 200.0, 100.0),
    ("Foot_02", -375.0, 199.7, 100.0),
    ("Foot_03", -375.0, -199.8, 100.0),
    ("Foot_04", 375.0, -200.0, 100.0),
])


def build_astral_scrying_spire() -> None:
    """
    Build_RadarTower_C static body (SM_FF_AstralScryingSpire, Z=0..104.5 m)
    and orbiting astrolabe crown (SM_FF_AstralScryingSpire_Crown, centered at (0,0,0), mounted at Z=104m).
    """
    # A. Static Tower Mesh (SM_FF_AstralScryingSpire)
    col, m = _setup_scene()
def _make_scrying_spire_tower_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone, basalt, iron, mithril, brass, gold, copper, oak, cyan, violet = (
        m["M_FF_DressedStone"], m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["M_FF_WarmOak"], m["MI_FF_ArcaneCyanGlow"],
        m["MI_FF_AstralVioletGlow"],
    )
    parts: list[bpy.types.Object] = []

    leg_corners = [(-3.75, -2.00), (+3.75, -2.00), (+3.75, +2.00), (-3.75, +2.00)]
    for idx, (lx, ly) in enumerate(leg_corners):
        parts.append(_p(f"RSS_FootPad_{idx}", mp.bm_frustum(0.0, 2.20, 1.15, 1.15, 0.92, 0.92, cx=lx, cy=ly), basalt, col, 0.02))
        parts.append(_p(f"RSS_FootPier_{idx}", mp.bm_box((lx, ly, 4.60), (1.35, 1.35, 4.80)), stone, col, 0.02))
        parts.append(_p(f"RSS_MainStrutL_{idx}", mp.bm_beam((lx, ly, 7.0), (lx * 0.72, ly * 0.72, 27.0), 0.56, 0.56), iron, col, 0.015))
        parts.append(_p(f"RSS_MainStrutM_{idx}", mp.bm_beam((lx * 0.72, ly * 0.72, 27.0), (lx * 0.48, ly * 0.48, 66.0), 0.46, 0.46), iron, col, 0.015))
        parts.append(_p(f"RSS_MainStrutU_{idx}", mp.bm_beam((lx * 0.48, ly * 0.48, 66.0), (lx * 0.34, ly * 0.34, 102.0), 0.38, 0.38), mithril, col, 0.015))

    parts.append(_p("RSS_BasePlinth", mp.bm_box((0.0, 0.0, 1.10), (8.40, 4.90, 2.20)), basalt, col, 0.025))
    parts.append(_p("RSS_SanctumHall", mp.bm_box((0.0, 0.0, 6.20), (5.80, 3.60, 8.20)), stone, col, 0.025))
    parts.append(_p("RSS_SanctumRoof", mp.bm_box((0.0, 0.0, 10.65), (6.30, 4.10, 0.75)), iron, col, 0.02))
    parts.append(_p("RSS_SanctumConduit", mp.bm_cylinder((0.0, 0.0, 13.80), 0.75, 5.80, 12, "Z"), mithril, col, 0.0))
    parts.append(_p("RSS_SanctumBeacon", mp.bm_box((0.0, 0.0, 6.40), (6.02, 2.20, 2.80)), violet, col, 0.0, smooth=False))

    deck_levels = (
        (16.0, 6.40, 5.20, True),
        (27.0, 5.80, 4.40, True),
        (42.0, 5.00, 3.90, False),
        (54.7, 4.40, 3.50, True),
        (66.7, 4.00, 3.30, True),
        (85.2, 3.60, 3.10, True),
        (92.0, 3.40, 3.00, True),
        (102.0, 3.90, 3.90, True),
    )
    for lz, sx, sy, has_deck in deck_levels:
        if has_deck:
            parts.append(_p(f"RSS_Deck_{lz:.0f}", mp.bm_box((0.0, 0.0, lz), (sx, sy, 0.55)), oak if lz < 70 else mithril, col, 0.015))
            parts.append(_p(f"RSS_DeckRim_{lz:.0f}", mp.bm_box((0.0, 0.0, lz + 0.34), (sx + 0.25, sy + 0.25, 0.16)), brass, col, 0.01))
        else:
            parts.append(_p(f"RSS_RingX1_{lz:.0f}", mp.bm_box((0.0, sy * 0.48, lz), (sx, 0.28, 0.34)), iron, col, 0.01))
            parts.append(_p(f"RSS_RingX2_{lz:.0f}", mp.bm_box((0.0, -sy * 0.48, lz), (sx, 0.28, 0.34)), iron, col, 0.01))

    brace_spans = [(7.0, 27.0, 3.75, 2.70, 2.00, 1.44), (27.0, 54.7, 2.70, 1.98, 1.44, 1.06), (54.7, 85.2, 1.98, 1.40, 1.06, 0.78)]
    for idx_b, (z0, z1, x0, x1, y0, y1) in enumerate(brace_spans):
        for sy_s in (-1.0, 1.0):
            parts.append(_p(f"RSS_BrA_{idx_b}_{sy_s:.0f}", mp.bm_beam((-x0, sy_s * y0, z0), (+x1, sy_s * y1, z1), 0.22, 0.22), iron, col, 0.0))
            parts.append(_p(f"RSS_BrB_{idx_b}_{sy_s:.0f}", mp.bm_beam((+x0, sy_s * y0, z0), (-x1, sy_s * y1, z1), 0.22, 0.22), iron, col, 0.0))

    parts.append(_p("RSS_CenterSpine", mp.bm_cylinder((0.0, 0.0, 59.0), 0.36, 86.0, 10, "Z"), copper, col, 0.0))
    for rz in (34.0, 48.0, 62.0, 76.0, 96.0):
        parts.append(_p(f"RSS_GlowCollar_{rz:.0f}", mp.bm_tube_ring((0.0, 0.0, rz), 0.72, 0.38, 0.32, 10, "Z"), cyan, col, 0.0, smooth=False))

    parts.append(_p("RSS_PwrArm", mp.bm_beam((+0.80, +1.80, 16.20), (+1.1486, +3.4686, 17.10), 0.24, 0.24), iron, col, 0.01))
    parts.append(_p("RSS_PwrCore", mp.bm_cylinder((+1.1486, +3.4686, 17.22), 0.11, 0.30, 10, "Z"), copper, col, 0.0))
    parts.append(_p("RSS_PwrRing", mp.bm_tube_ring((+1.1486, +3.4686, 17.20), 0.24, 0.10, 0.14, 10, "Z"), gold, col, 0.0))

    for idx_i, (ax, ay, az, ix, iy, iz) in enumerate((
        (-0.80, +2.20, 15.60, -1.0291, +3.8770, 15.7303),
        (-1.50, 0.0, 85.10, -6.1327, -0.0416, 85.1899),
        (0.0, +1.40, 91.90, +0.0738, +4.8940, 91.9944),
    )):
        parts.append(_p(f"RSS_IndBoom_{idx_i}", mp.bm_beam((ax, ay, az - 0.15), (ix, iy, iz - 0.12), 0.26, 0.22), iron, col, 0.01))
        parts.append(_p(f"RSS_IndPad_{idx_i}", mp.bm_cylinder((ix, iy, iz - 0.05), 0.28, 0.14, 10, "Z"), brass, col, 0.0))

    for idx_l, (lx, ly, lz) in enumerate(((0.0, -0.65, 27.11), (+1.18, -2.32, 54.72), (+2.34, +0.72, 66.68))):
        parts.append(_p(f"RSS_LadRail_{idx_l}", mp.bm_beam((lx * 0.65, ly * 0.65, lz - 3.5), (lx, ly + 0.16, lz + 1.5), 0.18, 0.18), brass, col, 0.0))

    parts.append(_p("RSS_CrownCup", mp.bm_tube_ring((0.0, 0.0, 102.6), 2.35, 1.55, 0.72, 16, "Z"), gold, col, 0.0))
    parts.append(_p("RSS_CrownEmitter", mp.bm_cylinder((0.0, 0.0, 102.45), 1.30, 0.35, 12, "Z"), cyan, col, 0.0, smooth=False))
    return parts


def _make_scrying_spire_crown_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    gold, brass, mithril, cyan, violet = (
        m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AstralVioletGlow"],
    )
    crown_parts = [
        _p("SSC_CoreGem", mp.bm_cylinder((0.0, 0.0, 0.0), 1.65, 3.20, 8, "Z", radius2=0.42), cyan, col, 0.0, smooth=False),
        _p("SSC_CoreRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.10, 1.55, 0.44, 16, "Z"), violet, col, 0.0, smooth=False),
        _p("SSC_AstrolabeOuter", mp.bm_tube_ring((0.0, 0.0, 0.0), 5.60, 5.05, 0.56, 28, "Z"), gold, col, 0.0),
        _p("SSC_AstrolabeMid", mp.bm_tube_ring((0.0, 0.0, 0.0), 4.90, 4.42, 0.44, 24, "X"), mithril, col, 0.0),
        _p("SSC_MeridianRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 4.30, 3.84, 0.42, 24, "Y"), brass, col, 0.0),
        _p("SSC_CrossSpar", mp.bm_box((0.0, 0.0, 0.0), (11.20, 0.48, 0.48)), gold, col, 0.015),
    ]
    for sx in (-5.60, +5.60):
        crown_parts.append(_p(f"SSC_OrbTip_{sx:.1f}", mp.bm_cylinder((sx, 0.0, 0.0), 0.72, 1.30, 8, "Z"), violet, col, 0.0, smooth=False))
    return crown_parts


def _render_composite_showcase(
    parts_fn_list: list[tuple[callable, Vector, tuple[float, float, float] | None]],
    cam_loc: Vector,
    target: Vector,
    lights: list,
    texels_per_meter: float,
    comp_blend: Path,
    icon_stem: str,
    qa_out: Path,
    cam_lens: float,
) -> None:
    col, m = _setup_scene()
    all_parts: list[bpy.types.Object] = []
    for fn, offset, rot_deg in parts_fn_list:
        sub = fn(m, col)
        for o in sub:
            if rot_deg is not None:
                o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            o.location = Vector(o.location) + offset
            all_parts.append(o)
    for o in all_parts:
        mp.apply_box_uv(o.data, texels_per_meter, True)
        mp.apply_weighted_normals(o)
    bpy.context.view_layer.update()

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    comp_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    toolkit.cmd_render_icon(comp_blend, ICON_DIR / f"{icon_stem}_256.png", ICON_DIR / f"{icon_stem}_512.png")
    mp.render_qa_sheet(comp_blend, qa_out, cam_loc, target, cam_lens=cam_lens)


def build_astral_scrying_spire() -> None:
    """
    Build_RadarTower_C static body (SM_FF_AstralScryingSpire, Z=0..104.5 m)
    and orbiting astrolabe crown (SM_FF_AstralScryingSpire_Crown, centered at (0,0,0), mounted at Z=104m).
    """
    # A. Static Tower Mesh (SM_FF_AstralScryingSpire)
    col, m = _setup_scene()
    parts = _make_scrying_spire_tower_parts(m, col)
    _check_budget("SM_FF_AstralScryingSpire", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralScryingSpire",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_AstralScryingSpire_Base", (0.0, 0.0, 8.5), (8.2, 5.2, 17.0)),
            ("UCX_SM_FF_AstralScryingSpire_Shaft", (0.0, 0.0, 60.0), (5.2, 4.4, 86.0)),
        ],
        export_col=col,
        mat_ucx=m["M_FF_WroughtIron"],
        cam_loc=Vector((98.0, -112.0, 76.0)),
        target=Vector((0.0, 0.0, 54.0)),
        lights=LARGE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AstralScryingSpire.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AstralScryingSpire.fbx",
        cam_lens=36.0,
        texels_per_meter=0.14,
        sockets=SCRYING_SPIRE_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_AstralScryingSpire_Tower.png",
    )

    # B. Rotating Astrolabe Crown Mesh (SM_FF_AstralScryingSpire_Crown)
    col, m = _setup_scene()
    crown_parts = _make_scrying_spire_crown_parts(m, col)
    _check_budget("SM_FF_AstralScryingSpire_Crown", crown_parts, 3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralScryingSpire_Crown",
        parts=crown_parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=m["M_FF_SunGold"],
        cam_loc=Vector((9.5, -10.5, 6.5)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SMALL_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AstralScryingSpire_Crown.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AstralScryingSpire_Crown.fbx",
        cam_lens=45.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / "QA_SM_FF_AstralScryingSpire_Crown.png",
    )

    # C. Composite Icon & QA Render (Tower + Crown mounted at Z=104m)
    _render_composite_showcase(
        [
            (_make_scrying_spire_tower_parts, Vector((0.0, 0.0, 0.0)), None),
            (_make_scrying_spire_crown_parts, Vector((0.0, 0.0, 104.0)), (0.0, 0.0, 18.0)),
        ],
        cam_loc=Vector((98.0, -112.0, 76.0)),
        target=Vector((0.0, 0.0, 56.0)),
        lights=LARGE_LIGHTS,
        texels_per_meter=0.14,
        comp_blend=ICON_SCENE_DIR / "Icon_AstralScryingSpire.blend",
        icon_stem="T_Icon_AstralScryingSpire",
        qa_out=QA_DIR / "QA_SM_FF_AstralScryingSpire.png",
        cam_lens=36.0,
    )


# ---------------------------------------------------------------------------
# 5-6. Astral Ley-Line Augmenter (Build_AlienPowerBuilding_C): Base + Core
# ---------------------------------------------------------------------------

# Measured from Build_AlienPowerBuilding AnimSequence AlienPower_Idle1 (Sommersloop bone Z = 1049.5 cm)
# + Blueprint CDO mVFX_SummerSloop_Loc_Offset (+80.0 cm) = 1129.5 cm (11.30 m active unfueled vortex center)
AUGMENTER_CORE_Z = 11.30

AUGMENTER_SOCKETS = _ue_sockets([
    ("Foot_01", 723.0, 977.0, 85.0),
    ("Foot_02", -723.0, 977.0, 85.0),
    ("Foot_03", -977.0, 723.0, 85.0),
    ("Foot_04", -977.0, -723.0, 85.0),
    ("Foot_05", -723.0, -977.0, 85.0),
    ("Foot_06", 723.0, -977.0, 85.0),
    ("foot_07", 977.0, -723.0, 85.0),
    ("foot_08", 977.0, 723.0, 85.0),
])


def _bm_oct_frustum(z0: float, z1: float, r0: float, r1: float, rot_z_deg: float = 22.5) -> bmesh.types.BMesh:
    """Create a clean 8-sided tapered octagonal prism aligned with rot_z_deg."""
    from mathutils import Matrix
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r0, radius2=r1, depth=(z1 - z0))
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.radians(rot_z_deg), 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.5 * (z0 + z1)), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_tilted_ring(
    center: tuple[float, float, float],
    r_outer: float,
    r_inner: float,
    thickness: float,
    segs: int,
    rot_deg: tuple[float, float, float],
) -> bmesh.types.BMesh:
    """Create a tube ring rotated in 3D around its center."""
    from mathutils import Euler
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer, r_inner, thickness, segs, "Z")
    rot_mat = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_mat, verts=bm.verts)
    if center != (0.0, 0.0, 0.0):
        bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_augmenter_base_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, stone, iron, mithril, brass, gold, copper, cyan, violet, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AstralVioletGlow"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Multi-Tiered Octagonal Citadel Plinth & Stepped Sanctum Deck (Z=0.0..2.85 m)
    parts.append(_p("APA_BaseOctSkirt", _bm_oct_frustum(0.0, 1.05, 7.65, 7.20), basalt, col, 0.025))
    parts.append(_p("APA_BaseOctCornice", _bm_oct_frustum(1.05, 1.38, 7.38, 7.26), stone, col, 0.02))
    parts.append(_p("APA_DeckOctTier", _bm_oct_frustum(1.38, 2.26, 6.65, 6.08), stone, col, 0.02))
    parts.append(_p("APA_DeckBrassBand", _bm_oct_frustum(2.26, 2.44, 6.18, 6.02), brass, col, 0.015))

    # Concentric Astrolabe Basin Rim & Glowing Arcane Pool
    parts.append(_p("APA_BasinIronRing", mp.bm_tube_ring((0.0, 0.0, 2.48), 5.65, 4.95, 0.42, 20, "Z"), iron, col, 0.0))
    parts.append(_p("APA_BasinBrassRim", mp.bm_tube_ring((0.0, 0.0, 2.66), 5.12, 4.32, 0.34, 20, "Z"), brass, col, 0.0))
    parts.append(_p("APA_BasinGoldTrim", mp.bm_tube_ring((0.0, 0.0, 2.86), 4.86, 4.62, 0.14, 20, "Z"), gold, col, 0.0))
    parts.append(_p("APA_FocusPool", mp.bm_cylinder((0.0, 0.0, 2.42), 4.35, 0.24, 16, "Z"), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_InnerAstrolabeRing", mp.bm_tube_ring((0.0, 0.0, 2.58), 3.15, 2.88, 0.14, 16, "Z"), gold, col, 0.0))

    # 2. Sculpted Multi-Stage Central Focal Emitter Pedestal (stops cleanly at Z=7.49 m, ~1.85 m below 11.30 m core bottom!)
    parts.append(_p("APA_EmitBaseOct", _bm_oct_frustum(2.44, 3.24, 2.10, 1.72), basalt, col, 0.02))
    parts.append(_p("APA_EmitBaseCollar", mp.bm_tube_ring((0.0, 0.0, 3.30), 1.84, 1.32, 0.24, 16, "Z"), brass, col, 0.0))
    parts.append(_p("APA_EmitShaft", mp.bm_cylinder((0.0, 0.0, 4.90), 1.36, 3.20, 12, "Z", radius2=0.64), mithril, col, 0.0))
    parts.append(_p("APA_EmitCoilLow", mp.bm_tube_ring((0.0, 0.0, 4.35), 1.32, 1.06, 0.22, 16, "Z"), copper, col, 0.0))
    parts.append(_p("APA_EmitCoilHigh", mp.bm_tube_ring((0.0, 0.0, 5.55), 1.04, 0.80, 0.20, 16, "Z"), gold, col, 0.0))
    parts.append(_p("APA_EmitCup", mp.bm_cylinder((0.0, 0.0, 6.62), 0.64, 0.44, 12, "Z", radius2=0.92), brass, col, 0.0))
    parts.append(_p("APA_EmitCrownRing", mp.bm_tube_ring((0.0, 0.0, 6.88), 0.98, 0.66, 0.16, 16, "Z"), gold, col, 0.0))
    parts.append(_p("APA_EmitTip", mp.bm_cylinder((0.0, 0.0, 7.20), 0.56, 0.58, 6, "Z", radius2=0.12), violet, col, 0.0, smooth=False))

    for k in range(4):
        a_fin = math.radians(k * 90.0)
        fx, fy = math.cos(a_fin), math.sin(a_fin)
        parts.append(_p(f"APA_EmitFin_{k}", mp.bm_beam((fx * 1.92, fy * 1.92, 2.72), (fx * 0.86, fy * 0.86, 6.44), 0.18, 0.34), brass, col, 0.012))
        parts.append(_p(f"APA_EmitFinCap_{k}", mp.bm_box((fx * 1.96, fy * 1.96, 2.74), (0.34, 0.28, 0.46), rot_deg=(0.0, 0.0, k * 90.0)), gold, col, 0.01))
        a_pipe = math.radians(k * 90.0 + 45.0)
        px, py = math.cos(a_pipe), math.sin(a_pipe)
        parts.append(_p(f"APA_EmitPipe_{k}", mp.bm_beam((px * 1.65, py * 1.65, 3.05), (px * 0.88, py * 0.88, 6.58), 0.15, 0.15), copper, col, 0.0))

    # 3. Eight Masonry Corner Piers, Buttress Corbels, Alcoves & Compound Gothic-Arcane Support Ribs
    r_p0, z_p0 = 10.45, 5.45
    r_p1, z_p1 = 8.80, AUGMENTER_CORE_Z
    r_p2, z_p2 = 6.90, 14.35
    r_p3, z_p3 = 5.48, 16.75

    ring_pts: list[tuple[float, float]] = []
    mid_ring_pts: list[tuple[float, float]] = []

    for idx, (_sname, (sx, sy, _sz)) in enumerate(AUGMENTER_SOCKETS):
        ang_deg = math.degrees(math.atan2(sy, sx))
        r_len = math.hypot(sx, sy)
        ux, uy = sx / r_len, sy / r_len
        tx, ty = -uy, ux

        ring_pts.append((ux * 10.60, uy * 10.60))
        mid_ring_pts.append((ux * r_p1, uy * r_p1))

        parts.append(_p(f"APA_FootPadLow_{idx}", mp.bm_box((sx, sy, 0.56), (2.72, 2.72, 1.12), rot_deg=(0.0, 0.0, ang_deg)), basalt, col, 0.025))
        parts.append(_p(f"APA_FootPadTop_{idx}", mp.bm_box((sx * 0.96, sy * 0.96, 1.38), (2.36, 2.36, 0.56), rot_deg=(0.0, 0.0, ang_deg)), iron, col, 0.018))
        parts.append(_p(f"APA_PylonMain_{idx}", mp.bm_box((ux * 10.60, uy * 10.60, 3.35), (2.18, 2.18, 4.30), rot_deg=(0.0, 0.0, ang_deg)), stone, col, 0.02))
        parts.append(_p(f"APA_PylonCap_{idx}", mp.bm_box((ux * 10.55, uy * 10.55, 5.58), (2.46, 2.46, 0.34), rot_deg=(0.0, 0.0, ang_deg)), brass, col, 0.015))
        parts.append(_p(f"APA_Buttress_{idx}", mp.bm_beam((ux * 12.25, uy * 12.25, 1.35), (ux * 11.42, uy * 11.42, 2.46), 0.72, 0.56), basalt, col, 0.018))

        # Framed Lantern / Rune Alcove on Outer Pier Face (strictly proud >= 4 cm, zero Z-fighting, unobstructed)
        parts.append(_p(f"APA_AlcoveBack_{idx}", mp.bm_box((ux * 11.73, uy * 11.73, 3.65), (0.14, 0.96, 2.04), rot_deg=(0.0, 0.0, ang_deg)), basalt, col, 0.0))
        parts.append(_p(f"APA_AlcoveGem_{idx}", mp.bm_box((ux * 11.83, uy * 11.83, 3.65), (0.14, 0.54, 1.56), rot_deg=(0.0, 0.0, ang_deg)), violet, col, 0.0, smooth=False))
        parts.append(_p(f"APA_AlcoveTop_{idx}", mp.bm_box((ux * 11.88, uy * 11.88, 4.68), (0.28, 1.12, 0.22), rot_deg=(0.0, 0.0, ang_deg)), brass, col, 0.0))
        parts.append(_p(f"APA_AlcoveBot_{idx}", mp.bm_box((ux * 11.88, uy * 11.88, 2.62), (0.28, 1.12, 0.22), rot_deg=(0.0, 0.0, ang_deg)), brass, col, 0.0))
        for side in (-1.0, 1.0):
            jx = ux * 11.86 + tx * (side * 0.46)
            jy = uy * 11.86 + ty * (side * 0.46)
            parts.append(_p(f"APA_AlcoveJamb_{idx}_{side:.0f}", mp.bm_box((jx, jy, 3.65), (0.24, 0.18, 1.96), rot_deg=(0.0, 0.0, ang_deg)), gold, col, 0.0))

        # Grounded Radial Glowing Arcane Conduit Channel (connecting pier base to central octagonal plinth)
        parts.append(_p(f"APA_ConduitTrough_{idx}", mp.bm_beam((ux * 9.65, uy * 9.65, 0.36), (ux * 6.95, uy * 6.95, 0.96), 0.62, 0.44), basalt, col, 0.0))
        parts.append(_p(f"APA_ConduitGlow_{idx}", mp.bm_beam((ux * 9.55, uy * 9.55, 0.60), (ux * 7.05, uy * 7.05, 1.20), 0.22, 0.12), cyan, col, 0.0, smooth=False))

        # Compound Curved Gothic-Arcane Support Rib (Inner Iron Arch + Outer Mithril/Brass Filigree Truss)
        parts.append(_p(f"APA_RibIn0_{idx}", mp.bm_beam((ux * r_p0, uy * r_p0, z_p0), (ux * r_p1, uy * r_p1, z_p1), 0.54, 0.50), iron, col, 0.015))
        parts.append(_p(f"APA_RibIn1_{idx}", mp.bm_beam((ux * r_p1, uy * r_p1, z_p1), (ux * r_p2, uy * r_p2, z_p2), 0.46, 0.44), iron, col, 0.015))
        parts.append(_p(f"APA_RibIn2_{idx}", mp.bm_beam((ux * r_p2, uy * r_p2, z_p2), (ux * r_p3, uy * r_p3, z_p3), 0.40, 0.38), mithril, col, 0.012))

        parts.append(_p(f"APA_RibOut0_{idx}", mp.bm_beam((ux * (r_p0 + 0.85), uy * (r_p0 + 0.85), z_p0 + 0.15), (ux * (r_p1 + 0.88), uy * (r_p1 + 0.88), z_p1 + 0.10), 0.28, 0.28), mithril, col, 0.0))
        parts.append(_p(f"APA_RibOut1_{idx}", mp.bm_beam((ux * (r_p1 + 0.88), uy * (r_p1 + 0.88), z_p1 + 0.10), (ux * (r_p2 + 0.62), uy * (r_p2 + 0.62), z_p2 + 0.25), 0.24, 0.24), brass, col, 0.0))
        parts.append(_p(f"APA_RibOut2_{idx}", mp.bm_beam((ux * (r_p2 + 0.62), uy * (r_p2 + 0.62), z_p2 + 0.25), (ux * (r_p3 + 0.30), uy * (r_p3 + 0.30), z_p3 + 0.45), 0.20, 0.20), gold, col, 0.0))

        parts.append(_p(f"APA_RibTieA_{idx}", mp.bm_beam((ux * 9.62, uy * 9.62, 8.38), (ux * 10.50, uy * 10.50, 8.38), 0.22, 0.24), brass, col, 0.0))
        parts.append(_p(f"APA_RibTieB_{idx}", mp.bm_beam((ux * r_p1, uy * r_p1, z_p1), (ux * (r_p1 + 0.90), uy * (r_p1 + 0.90), z_p1 + 0.10), 0.36, 0.44), gold, col, 0.0))
        parts.append(_p(f"APA_RibTieC_{idx}", mp.bm_beam((ux * r_p2, uy * r_p2, z_p2), (ux * (r_p2 + 0.64), uy * (r_p2 + 0.64), z_p2 + 0.25), 0.28, 0.32), brass, col, 0.0))

        # Sculpted Arcane Focusing-Lens Bracket at Z=AUGMENTER_CORE_Z aimed directly at crystal center (0, 0, 11.30)
        parts.append(_p(f"APA_LensYoke_{idx}", mp.bm_beam((ux * (r_p1 - 0.15), uy * (r_p1 - 0.15), z_p1), (ux * (r_p1 - 1.25), uy * (r_p1 - 1.25), z_p1), 0.34, 0.34), brass, col, 0.0))
        parts.append(_p(f"APA_LensSleeve_{idx}", mp.bm_box((ux * (r_p1 - 1.35), uy * (r_p1 - 1.35), z_p1), (0.52, 0.56, 0.56), rot_deg=(0.0, 0.0, ang_deg)), mithril, col, 0.0))
        parts.append(_p(f"APA_LensCrystal_{idx}", mp.bm_box((ux * (r_p1 - 1.64), uy * (r_p1 - 1.64), z_p1), (0.24, 0.34, 0.34), rot_deg=(0.0, 0.0, ang_deg)), cyan, col, 0.0, smooth=False))

        # Upper Gothic Spire & Finial perched cleanly outside the crown rib springings (finial tips ~18.55 m)
        parts.append(_p(f"APA_CrownPed_{idx}", mp.bm_box((ux * (r_p3 + 0.36), uy * (r_p3 + 0.36), 17.32), (0.62, 0.62, 0.72), rot_deg=(0.0, 0.0, ang_deg)), brass, col, 0.0))
        parts.append(_p(f"APA_FinialSpire_{idx}", mp.bm_cylinder((ux * (r_p3 + 0.36), uy * (r_p3 + 0.36), 17.92), 0.28, 1.00, 6, "Z", radius2=0.05), gold, col, 0.0))
        parts.append(_p(f"APA_FinialGem_{idx}", mp.bm_cylinder((ux * (r_p3 + 0.36), uy * (r_p3 + 0.36), 17.64), 0.20, 0.32, 6, "Z"), violet, col, 0.0, smooth=False))

        # 5b. Eight Arched Gothic-Arcane Crown Ribs rising from Halo Crown (r=5.48, Z=17.25) to Collector Cap (r=2.72, Z=21.25)
        r_c1, z_c1 = 4.22, 19.65
        r_c2, z_c2 = 2.72, 21.25
        parts.append(_p(f"APA_CapRibIn0_{idx}", mp.bm_beam((ux * r_p3, uy * r_p3, 17.25), (ux * r_c1, uy * r_c1, z_c1), 0.36, 0.36), iron, col, 0.0))
        parts.append(_p(f"APA_CapRibIn1_{idx}", mp.bm_beam((ux * r_c1, uy * r_c1, z_c1), (ux * r_c2, uy * r_c2, z_c2), 0.32, 0.32), mithril, col, 0.0))
        parts.append(_p(f"APA_CapRibOut0_{idx}", mp.bm_beam((ux * (r_p3 + 0.30), uy * (r_p3 + 0.30), 17.42), (ux * (r_c1 + 0.34), uy * (r_c1 + 0.34), z_c1 + 0.16), 0.18, 0.18), brass, col, 0.0))
        parts.append(_p(f"APA_CapRibOut1_{idx}", mp.bm_beam((ux * (r_c1 + 0.34), uy * (r_c1 + 0.34), z_c1 + 0.16), (ux * (r_c2 + 0.24), uy * (r_c2 + 0.24), z_c2 + 0.14), 0.16, 0.16), gold, col, 0.0))
        parts.append(_p(f"APA_CapRibTie_{idx}", mp.bm_beam((ux * r_c1, uy * r_c1, z_c1), (ux * (r_c1 + 0.36), uy * (r_c1 + 0.36), z_c1 + 0.16), 0.22, 0.22), gold, col, 0.0))

    # 4. Mid-Level Cross-Bracing Tension Ring (Z=11.30m) & Detailed Curtain Walls
    for i in range(len(ring_pts)):
        x0, y0 = ring_pts[i]
        x1, y1 = ring_pts[(i + 1) % len(ring_pts)]
        mx_m, my_m = mid_ring_pts[i]
        nx_m, ny_m = mid_ring_pts[(i + 1) % len(mid_ring_pts)]

        parts.append(_p(f"APA_TensionBeam_{i}", mp.bm_beam((mx_m, my_m, z_p1), (nx_m, ny_m, z_p1), 0.28, 0.34), iron, col, 0.0))
        parts.append(_p(f"APA_TensionTrim_{i}", mp.bm_beam((mx_m * 1.03, my_m * 1.03, z_p1 + 0.14), (nx_m * 1.03, ny_m * 1.03, z_p1 + 0.14), 0.14, 0.12), brass, col, 0.0))

        if y0 < -7.5 and y1 < -7.5:
            continue
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_len = math.hypot(x1 - x0, y1 - y0)
        seg_deg = math.degrees(math.atan2(y1 - y0, x1 - x0))
        out_r = math.hypot(mx, my)
        oux, ouy = mx / out_r, my / out_r
        parts.append(_p(f"APA_CurtainBase_{i}", mp.bm_box((mx, my, 0.42), (seg_len, 1.78, 0.84), rot_deg=(0.0, 0.0, seg_deg)), basalt, col, 0.02))
        parts.append(_p(f"APA_CurtainWall_{i}", mp.bm_box((mx, my, 1.52), (seg_len, 1.48, 1.40), rot_deg=(0.0, 0.0, seg_deg)), stone, col, 0.018))
        parts.append(_p(f"APA_CurtainCap_{i}", mp.bm_box((mx, my, 2.34), (seg_len, 1.84, 0.28), rot_deg=(0.0, 0.0, seg_deg)), brass, col, 0.014))
        parts.append(_p(f"APA_CurtainRune_{i}", mp.bm_box((mx + oux * 0.78, my + ouy * 0.78, 1.52), (seg_len * 0.62, 0.12, 0.20), rot_deg=(0.0, 0.0, seg_deg)), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"APA_CurtainBrace_{i}", mp.bm_box((mx + oux * 0.80, my + ouy * 0.80, 1.52), (0.36, 0.18, 1.48), rot_deg=(0.0, 0.0, seg_deg)), iron, col, 0.0))

    # 5. Celestial Collimator Halo Crown (Z = 16.64..17.56 m, r_inner >= 4.76 m -> >2.0 m vertical clearance above fueled crystal!)
    parts.append(_p("APA_HaloOuterMithril", mp.bm_tube_ring((0.0, 0.0, 16.92), 5.92, 5.10, 0.56, 20, "Z"), mithril, col, 0.0))
    parts.append(_p("APA_HaloOuterGold", mp.bm_tube_ring((0.0, 0.0, 17.24), 6.00, 5.24, 0.16, 20, "Z"), gold, col, 0.0))
    parts.append(_p("APA_HaloInnerCyan", mp.bm_tube_ring((0.0, 0.0, 16.92), 5.06, 4.90, 0.24, 20, "Z"), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_HaloUpperBrass", mp.bm_tube_ring((0.0, 0.0, 17.42), 5.42, 4.90, 0.28, 20, "Z"), brass, col, 0.0))
    parts.append(_p("APA_HaloUpperViolet", mp.bm_tube_ring((0.0, 0.0, 17.42), 4.88, 4.76, 0.16, 20, "Z"), violet, col, 0.0, smooth=False))

    # 5c. Overhead Arcane Collector Cap & Radiant Beacon Crystal (Z = 20.55..26.25 m)
    # Catches both unfueled (~21.8 m) and fueled (~22.8 m) vertical Somersloop beams cleanly inside its recessed focal bell!
    parts.append(_p("APA_CapBellRim", mp.bm_tube_ring((0.0, 0.0, 20.78), 2.52, 1.56, 0.42, 16, "Z"), brass, col, 0.0))
    parts.append(_p("APA_CapBellGlow", mp.bm_tube_ring((0.0, 0.0, 20.68), 1.58, 1.30, 0.22, 16, "Z"), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_CapBellVoid", mp.bm_cylinder((0.0, 0.0, 20.92), 1.32, 0.16, 12, "Z"), void, col, 0.0, smooth=False))
    parts.append(_p("APA_CapCorniceBase", _bm_oct_frustum(20.96, 21.48, 3.18, 2.98), basalt, col, 0.02))
    parts.append(_p("APA_CapCorniceGold", mp.bm_tube_ring((0.0, 0.0, 21.22), 3.24, 2.86, 0.18, 16, "Z"), gold, col, 0.0))
    parts.append(_p("APA_CapCupolaMain", _bm_oct_frustum(21.48, 23.48, 2.86, 1.18), basalt, col, 0.02))
    parts.append(_p("APA_CapMidBand", mp.bm_tube_ring((0.0, 0.0, 22.42), 2.12, 1.92, 0.20, 16, "Z"), mithril, col, 0.0))
    parts.append(_p("APA_CapTopCollar", _bm_oct_frustum(23.48, 23.86, 1.34, 0.96), brass, col, 0.015))
    parts.append(_p("APA_CapTopRing", mp.bm_tube_ring((0.0, 0.0, 23.88), 1.02, 0.72, 0.14, 16, "Z"), gold, col, 0.0))

    # 8 Gold Hip Ribs & Mid-Dome Rune Medallions accenting the octagonal cupola
    cap_ribs_bm = bmesh.new()
    cap_gems_bm = bmesh.new()
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        cx_k, cy_k = math.cos(ang), math.sin(ang)
        mp._append_bm(cap_ribs_bm, mp.bm_beam((cx_k * 2.90, cy_k * 2.90, 21.44), (cx_k * 1.24, cy_k * 1.24, 23.52), 0.16, 0.16))
        ang_f = math.radians(k * 45.0)
        fx_k, fy_k = math.cos(ang_f), math.sin(ang_f)
        mp._append_bm(cap_gems_bm, mp.bm_box((fx_k * 1.98, fy_k * 1.98, 22.42), (0.14, 0.26, 0.42), rot_deg=(0.0, 0.0, k * 45.0)))
    bmesh.ops.recalc_face_normals(cap_ribs_bm, faces=cap_ribs_bm.faces)
    bmesh.ops.recalc_face_normals(cap_gems_bm, faces=cap_gems_bm.faces)
    parts.append(_p("APA_CapHipRibs", cap_ribs_bm, gold, col, 0.0))
    parts.append(_p("APA_CapRuneGems", cap_gems_bm, violet, col, 0.0, smooth=False))

    # Crowning Double-Terminated Radiant Arcane Beacon Crystal + 4 Gold Prongs + Astrolabe Collar (Z = 23.90..26.25 m)
    parts.append(_p("APA_BeaconCrystalBot", mp.bm_cylinder((0.0, 0.0, 24.42), 0.36, 1.04, 6, "Z", radius2=0.78), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_BeaconCrystalTop", mp.bm_cylinder((0.0, 0.0, 25.60), 0.78, 1.32, 6, "Z", radius2=0.05), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_BeaconHaloRing", mp.bm_tube_ring((0.0, 0.0, 24.92), 1.36, 1.18, 0.12, 16, "Z"), gold, col, 0.0))
    claw_bm = bmesh.new()
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        kx, ky = math.cos(ang), math.sin(ang)
        mp._append_bm(claw_bm, mp.bm_beam((kx * 0.90, ky * 0.90, 23.82), (kx * 1.24, ky * 1.24, 24.92), 0.14, 0.14))
        mp._append_bm(claw_bm, mp.bm_beam((kx * 1.24, ky * 1.24, 24.92), (kx * 0.88, ky * 0.88, 25.45), 0.10, 0.10))
    bmesh.ops.recalc_face_normals(claw_bm, faces=claw_bm.faces)
    parts.append(_p("APA_BeaconClaws", claw_bm, gold, col, 0.0))

    # 6. Conveyor Input0 Portal at Blender (0.0, -9.10, +1.00) facing -Y (Input = M_FF_WroughtIron)
    parts.append(_p("APA_InletSill", mp.bm_box((0.0, -8.55, 0.48), (2.86, 1.52, 0.64)), basalt, col, 0.015))
    parts.append(_p("APA_InletLintel", mp.bm_box((0.0, -8.60, 2.26), (2.96, 1.42, 0.38)), iron, col, 0.015))
    parts.append(_p("APA_InletCrown", mp.bm_box((0.0, -9.26, 2.30), (2.76, 0.20, 0.22)), iron, col, 0.01))
    parts.append(_p("APA_InletRune", mp.bm_box((0.0, -9.32, 2.52), (1.80, 0.12, 0.14)), cyan, col, 0.0, smooth=False))
    for sx in (-1.22, +1.22):
        parts.append(_p(f"APA_InletJamb_{sx:.2f}", mp.bm_box((sx, -8.60, 1.42), (0.38, 1.36, 1.42)), iron, col, 0.012))
        parts.append(_p(f"APA_InletPilaster_{sx:.2f}", mp.bm_box((sx * 1.12, -9.18, 1.42), (0.20, 0.24, 1.66)), iron, col, 0.01))
    parts.append(_p("APA_InletTunnel", mp.bm_box((0.0, -7.58, 1.42), (2.68, 1.28, 1.94)), basalt, col, 0.015))
    mp.add_port_void_plane(parts, "APA_InletVoid", (0.0, -8.40, 1.40), 2.02, 1.26, "Y", col, thickness=0.06, mat_void=void)

    # 7. Exact PowerConnection Pylon (+3.7729, -10.4364, +4.6639)
    parts.append(_p("APA_PowerBase", mp.bm_box((+4.36, -9.24, 1.12), (1.10, 1.10, 2.24)), basalt, col, 0.015))
    parts.append(_p("APA_PowerTower", mp.bm_beam((+4.36, -9.24, 2.15), (+3.7729, -10.4364, 4.48), 0.34, 0.34), iron, col, 0.012))
    parts.append(_p("APA_PowerBrace", mp.bm_beam((+4.65, -8.85, 2.20), (+3.95, -10.10, 3.85), 0.16, 0.16), brass, col, 0.0))
    parts.append(_p("APA_PowerCore", mp.bm_cylinder((+3.7729, -10.4364, 4.56), 0.14, 0.38, 10, "Z"), copper, col, 0.0))
    parts.append(_p("APA_PowerRing", mp.bm_tube_ring((+3.7729, -10.4364, 4.54), 0.32, 0.12, 0.16, 10, "Z"), gold, col, 0.0))

    # 8. Exact Production Indicator Pillar (-3.9954, -9.7733, +3.02)
    parts.append(_p("APA_IndBase", mp.bm_box((-3.9954, -9.7733, 0.55), (0.98, 0.98, 1.10)), basalt, col, 0.015))
    parts.append(_p("APA_IndPillar", mp.bm_box((-3.9954, -9.7733, 1.98), (0.68, 0.68, 1.96)), stone, col, 0.015))
    parts.append(_p("APA_IndCollar", mp.bm_box((-3.9954, -9.7733, 2.86), (0.80, 0.80, 0.18)), brass, col, 0.01))
    parts.append(_p("APA_IndBezel", mp.bm_cylinder((-3.9954, -9.7733, 3.02), 0.30, 0.14, 12, "Z"), gold, col, 0.0))

    # 9. East & West Ladder Landing Pads
    for tag, px in (("E", +9.62), ("W", -9.64)):
        parts.append(_p(f"APA_LadPad_{tag}", mp.bm_box((px, 0.0, 2.28), (1.78, 1.24, 0.34)), iron, col, 0.012))
        parts.append(_p(f"APA_LadTrim_{tag}", mp.bm_box((px, 0.0, 2.48), (1.84, 1.30, 0.10)), brass, col, 0.008))
    return parts


def _make_augmenter_core_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """
    Intricate rotating Arcane Nexus Core centered cleanly at (0, 0, 0).
    Mounted at Z = AUGMENTER_CORE_Z (11.30 m = 1130 cm) directly inside the active vanilla Somersloop energy vortex.
    """
    gold, brass, mithril, cyan, violet = (
        m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AstralVioletGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Primary Double-Terminated Hexagonal Crystal Core (Z = -1.96..+1.96 m)
    parts.append(_p("APC_CoreTop", mp.bm_cylinder((0.0, 0.0, +0.98), 1.02, 1.96, 6, "Z", radius2=0.06), violet, col, 0.0, smooth=False))
    parts.append(_p("APC_CoreBot", mp.bm_cylinder((0.0, 0.0, -0.98), 0.06, 1.96, 6, "Z", radius2=1.02), violet, col, 0.0, smooth=False))
    parts.append(_p("APC_CoreBelt", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.32, 0.98, 0.34, 16, "Z"), cyan, col, 0.0, smooth=False))
    parts.append(_p("APC_CollarTop", mp.bm_tube_ring((0.0, 0.0, +0.34), 1.18, 0.92, 0.14, 16, "Z"), gold, col, 0.0))
    parts.append(_p("APC_CollarBot", mp.bm_tube_ring((0.0, 0.0, -0.34), 1.18, 0.92, 0.14, 16, "Z"), gold, col, 0.0))

    # 2. Four Hovering Satellite Shard Prisms (r = 1.88 m, alternating Z = +-0.42 m)
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        sx, sy = math.cos(ang) * 1.88, math.sin(ang) * 1.88
        sz = +0.42 if (k % 2 == 0) else -0.42
        mat_shard = cyan if (k % 2 == 0) else violet
        parts.append(_p(f"APC_ShardTop_{k}", mp.bm_cylinder((sx, sy, sz + 0.38), 0.34, 0.76, 6, "Z", radius2=0.04), mat_shard, col, 0.0, smooth=False))
        parts.append(_p(f"APC_ShardBot_{k}", mp.bm_cylinder((sx, sy, sz - 0.38), 0.04, 0.76, 6, "Z", radius2=0.34), mat_shard, col, 0.0, smooth=False))
        parts.append(_p(f"APC_ShardCap_{k}", mp.bm_tube_ring((sx, sy, sz), 0.42, 0.30, 0.12, 10, "Z"), gold, col, 0.0))

    # 3. Engraved Concentric Astrolabe / Gimbal Rings
    parts.append(_p("APC_RingOuter", mp.bm_tube_ring((0.0, 0.0, 0.0), 3.16, 2.84, 0.34, 28, "Z"), gold, col, 0.0))
    parts.append(_p("APC_RingOuterGlow", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.82, 2.72, 0.14, 24, "Z"), cyan, col, 0.0, smooth=False))
    for t in range(8):
        ang_deg = t * 45.0
        ang = math.radians(ang_deg)
        tx, ty = math.cos(ang) * 3.24, math.sin(ang) * 3.24
        is_cardinal = (t % 2 == 0)
        parts.append(_p(
            f"APC_Tick_{t}",
            mp.bm_box((tx, ty, 0.0), (0.36 if is_cardinal else 0.22, 0.22 if is_cardinal else 0.14, 0.44 if is_cardinal else 0.28), rot_deg=(0.0, 0.0, ang_deg)),
            brass if is_cardinal else gold,
            col,
            0.01,
        ))
        if is_cardinal:
            gx, gy = math.cos(ang) * 3.48, math.sin(ang) * 3.48
            parts.append(_p(f"APC_TickGem_{t}", mp.bm_box((gx, gy, 0.0), (0.18, 0.18, 0.24), rot_deg=(0.0, 0.0, ang_deg)), violet, col, 0.0, smooth=False))

    parts.append(_p("APC_RingMid", _bm_tilted_ring((0.0, 0.0, 0.0), 2.60, 2.34, 0.28, 24, (38.0, 0.0, 0.0)), mithril, col, 0.0))
    parts.append(_p("APC_RingMidGlow", _bm_tilted_ring((0.0, 0.0, 0.0), 2.32, 2.22, 0.12, 20, (38.0, 0.0, 0.0)), violet, col, 0.0, smooth=False))
    parts.append(_p("APC_RingInner", _bm_tilted_ring((0.0, 0.0, 0.0), 2.18, 1.96, 0.24, 24, (0.0, 52.0, 15.0)), brass, col, 0.0))

    for sx in (-1.0, 1.0):
        parts.append(_p(f"APC_Trunnion_{sx:.0f}", mp.bm_box((sx * 2.72, 0.0, 0.0), (0.32, 0.18, 0.18)), gold, col, 0.008))

    return parts


def build_astral_power_augmenter() -> None:
    """
    Build_AlienPowerBuilding_C static body (SM_FF_AstralPowerAugmenter, 24.14x24.14m oct-citadel + 8 sockets)
    and rotating astral nexus core (SM_FF_AstralPowerAugmenter_Core, centered at (0,0,0), mounted at Z=11.30m).
    Input0 belt port sits at Blender (0.0, -9.10, +1.00) facing -Y with clear open approach corridor!
    """
    col, m = _setup_scene()
    parts = _make_augmenter_base_parts(m, col)
    _check_budget("SM_FF_AstralPowerAugmenter", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralPowerAugmenter",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_AstralPowerAugmenter_Center", (0.0, 0.0, 3.70), (11.6, 11.6, 7.4)),
            ("UCX_SM_FF_AstralPowerAugmenter_Ring", (0.0, 0.0, 1.35), (22.4, 22.4, 2.7)),
            ("UCX_SM_FF_AstralPowerAugmenter_Mid", (0.0, 0.0, AUGMENTER_CORE_Z), (17.8, 17.8, 1.2)),
            ("UCX_SM_FF_AstralPowerAugmenter_Halo", (0.0, 0.0, 17.15), (12.2, 12.2, 2.4)),
            ("UCX_SM_FF_AstralPowerAugmenter_Cap", (0.0, 0.0, 22.35), (6.5, 6.5, 3.5)),
        ],
        export_col=col,
        mat_ucx=m["M_FF_WroughtIron"],
        cam_loc=Vector((31.0, -36.0, 28.0)),
        target=Vector((0.0, 0.0, 12.0)),
        lights=LARGE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AstralPowerAugmenter.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AstralPowerAugmenter.fbx",
        cam_lens=40.0,
        texels_per_meter=0.22,
        sockets=AUGMENTER_SOCKETS,
        qa_out=QA_DIR / "QA_SM_FF_AstralPowerAugmenter_Base.png",
    )

    col, m = _setup_scene()
    core_parts = _make_augmenter_core_parts(m, col)
    _check_budget("SM_FF_AstralPowerAugmenter_Core", core_parts, 4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralPowerAugmenter_Core",
        parts=core_parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=m["M_FF_SunGold"],
        cam_loc=Vector((6.8, -7.6, 5.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SMALL_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AstralPowerAugmenter_Core.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AstralPowerAugmenter_Core.fbx",
        cam_lens=46.0,
        texels_per_meter=0.50,
        qa_out=QA_DIR / "QA_SM_FF_AstralPowerAugmenter_Core.png",
    )

    _render_composite_showcase(
        [
            (_make_augmenter_base_parts, Vector((0.0, 0.0, 0.0)), None),
            (_make_augmenter_core_parts, Vector((0.0, 0.0, AUGMENTER_CORE_Z)), (12.0, 18.0, 15.0)),
        ],
        cam_loc=Vector((34.0, -40.0, 29.0)),
        target=Vector((0.0, 0.0, 12.5)),
        lights=LARGE_LIGHTS,
        texels_per_meter=0.22,
        comp_blend=ICON_SCENE_DIR / "Icon_AstralPowerAugmenter.blend",
        icon_stem="T_Icon_AstralPowerAugmenter",
        qa_out=QA_DIR / "QA_SM_FF_AstralPowerAugmenter.png",
        cam_lens=40.0,
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Tier 6 MAM unlockable meshes.")
    parser.add_argument("--only-splitters", action="store_true", help="Only rebuild the 2 arcane programmable splitters.")
    parser.add_argument("--only-augmenter", action="store_true", help="Only rebuild the Astral Ley-Line Augmenter base, core, and composite showcase.")
    args, _ = parser.parse_known_args(argv)

    for d in (BLEND_DIR, ICON_SCENE_DIR, EXPORT_DIR, ICON_DIR, QA_DIR):
        d.mkdir(parents=True, exist_ok=True)
    if args.only_augmenter:
        build_astral_power_augmenter()
        return 0
    _build_programmable_splitter(is_lift=False)
    _build_programmable_splitter(is_lift=True)
    if not args.only_splitters:
        build_astral_scrying_spire()
        build_astral_power_augmenter()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
