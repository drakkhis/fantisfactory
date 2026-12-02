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

    x_outer = 1.84 if is_lift else 1.94
    pier_z_bot = -0.56 if is_lift else -0.48
    pier_z_top = 2.02 if is_lift else 1.76
    pier_cz = 0.5 * (pier_z_bot + pier_z_top)
    pier_hz = pier_z_top - pier_z_bot

    # 1. Corner Mithril-Capped Basalt Piers & Astral Jewel Corners
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"{prefix}_Corner_{sx}_{sy}", mp.bm_box((sx * 1.48, sy * 1.48, pier_cz), (0.76, 0.76, pier_hz)), basalt, col, 0.018))
            parts.append(_p(f"{prefix}_CornerClad_{sx}_{sy}", mp.bm_box((sx * 1.48, sy * 1.48, 0.90), (0.82, 0.82, 0.24)), mithril, col, 0.012))
            parts.append(_p(f"{prefix}_CornerGold_{sx}_{sy}", mp.bm_box((sx * 1.48, sy * 1.48, pier_z_top + 0.06), (0.64, 0.64, 0.14)), gold, col, 0.01))
            parts.append(_p(f"{prefix}_CornerGem_{sx}_{sy}", mp.bm_box((sx * 1.62, sy * 1.62, 1.42), (0.22, 0.22, 0.30)), violet, col, 0.008))

    # 2. Structural Slab & Central Astrolabe Core Housing
    slab_z = -0.34 if is_lift else -0.22
    slab_h = 0.68 if is_lift else 0.52
    parts.append(_p(f"{prefix}_BaseSlab", mp.bm_box((0.0, 0.0, slab_z), (3.54 if is_lift else 3.88, 3.88, slab_h)), basalt, col, 0.02))
    parts.append(_p(f"{prefix}_DeckPlate", mp.bm_box((0.0, 0.0, 0.20), (3.48 if is_lift else 3.92, 3.92, 0.26)), iron, col, 0.015))
    parts.append(_p(f"{prefix}_CoreHousing", mp.bm_cylinder((0.0, 0.0, 0.94), 1.02, 1.18, 12, "Z"), mithril, col, 0.012))

    # 3. Four Belt Port Hoods (+X/-X/+Y/-Y) with Recessed Matte-Black Port Voids
    port_defs = (
        ("PX", (+1.0, 0.0), True, mithril),
        ("NX", (-1.0, 0.0), True, gold),
        ("PY", (0.0, +1.0), False, brass),
        ("NY", (0.0, -1.0), False, brass),
    )
    for pname, (dx, dy), along_x, mat_port in port_defs:
        px, py = dx * x_outer, dy * 1.94
        if along_x:
            parts.append(_p(f"{prefix}_Lintel_{pname}", mp.bm_box((px, py, 1.54), (0.28, 2.24, 0.22)), mat_port, col, 0.012))
            parts.append(_p(f"{prefix}_Sill_{pname}", mp.bm_box((px, py, 0.30), (0.28, 2.20, 0.14)), iron, col, 0.01))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((px, s * 1.04, 0.92), (0.26, 0.20, 1.16)), mat_port, col, 0.01))
        else:
            parts.append(_p(f"{prefix}_Lintel_{pname}", mp.bm_box((px, py, 1.54), (2.24, 0.28, 0.22)), mat_port, col, 0.012))
            parts.append(_p(f"{prefix}_Sill_{pname}", mp.bm_box((px, py, 0.30), (2.20, 0.28, 0.14)), iron, col, 0.01))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((s * 1.04, py, 0.92), (0.20, 0.26, 1.16)), mat_port, col, 0.01))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        mp.add_port_void_plane(
            parts, f"{prefix}_PortVoid_{pname}", (dx * (x_outer - 0.22), dy * 1.70, 0.895),
            1.84, 1.02, n_axis, col, thickness=0.06, mat_void=void,
        )

    if is_lift:
        parts.append(_p(f"{prefix}_LiftBody", mp.bm_box((0.0, 0.0, 1.08), (3.52, 3.68, 1.66)), basalt, col, 0.018))
        parts.append(_p(f"{prefix}_TopDeck", mp.bm_box((0.0, 0.0, 1.88), (3.58, 3.86, 0.56)), mithril, col, 0.018))
        for wx, wy, sx, sy in (
            (0.0, +1.08, 2.38, 0.22),
            (0.0, -1.08, 2.38, 0.22),
            (+1.08, 0.0, 0.22, 1.94),
            (-1.08, 0.0, 0.22, 1.94),
        ):
            parts.append(_p(f"{prefix}_TopWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, 2.46), (sx, sy, 0.64)), gold, col, 0.012))
            parts.append(_p(f"{prefix}_TopRune_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.05, wy * 1.05, 2.74), (sx * 1.04, sy * 1.04, 0.12)), cyan, col, 0.005, smooth=False))
            parts.append(_p(f"{prefix}_BotWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, -0.58), (sx, sy, 0.34)), brass, col, 0.012))
        parts.append(_p(f"{prefix}_TopLiftVoid", mp.bm_box((0.0, 0.0, 2.66), (1.94, 1.94, 0.06)), void, col, 0.0))
        parts.append(_p(f"{prefix}_BotLiftVoid", mp.bm_box((0.0, 0.0, -0.71), (1.94, 1.94, 0.06)), void, col, 0.0))
    else:
        # 4. Ornate Stepped Roof + Clear Arcane Routing Dome Housing Faceted Cyan/Violet Logic Prism
        parts.append(_p(f"{prefix}_RoofPlate", mp.bm_box((0.0, 0.0, 1.86), (3.92, 3.92, 0.30)), mithril, col, 0.016))
        parts.append(_p(f"{prefix}_RoofBase", mp.bm_frustum(2.00, 2.26, 1.64, 1.64, 1.24, 1.24), basalt, col, 0.018))
        parts.append(_p(f"{prefix}_DomeRing", mp.bm_tube_ring((0.0, 0.0, 2.30), 0.96, 0.72, 0.14, 16, "Z"), gold, col, 0.0))
        parts.append(_p(f"{prefix}_LogicPrism", mp.bm_cylinder((0.0, 0.0, 2.62), 0.44, 0.56, 6, "Z", radius2=0.16), cyan, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_PrismOrb", mp.bm_cylinder((0.0, 0.0, 2.36), 0.52, 0.16, 8, "Z"), violet, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_DomeCrown", mp.bm_cylinder((0.0, 0.0, 2.94), 0.84, 0.12, 16, "Z", radius2=0.45), brass, col, 0.0))
        parts.append(_p(f"{prefix}_SightGlass", mp.bm_open_cylinder((0.0, 0.0, 2.62), 0.82, 0.56, 16), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    _check_budget(mesh_name, parts, 5000)
    z_ctr = 1.05 if not is_lift else 1.04
    ucx_s = (3.88, 3.88, 2.94) if not is_lift else (3.64, 3.88, 3.48)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[(f"UCX_{mesh_name}_01", (0.0, 0.0, z_ctr), ucx_s)],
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


def _make_augmenter_base_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    basalt, stone, iron, mithril, brass, gold, copper, cyan, violet, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"],
        m["M_FF_MithrilSteel"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AstralVioletGlow"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    parts.append(_p("APA_CenterPlinth", mp.bm_frustum(0.0, 1.30, 7.20, 7.20, 6.40, 6.40), basalt, col, 0.025))
    parts.append(_p("APA_HearthDeck", mp.bm_frustum(1.30, 2.40, 6.20, 6.20, 5.40, 5.40), stone, col, 0.02))
    parts.append(_p("APA_HearthRim", mp.bm_tube_ring((0.0, 0.0, 2.55), 5.35, 4.10, 0.45, 24, "Z"), brass, col, 0.0))
    parts.append(_p("APA_FocusEmitter", mp.bm_cylinder((0.0, 0.0, 2.55), 3.60, 0.36, 16, "Z"), cyan, col, 0.0, smooth=False))
    parts.append(_p("APA_FocusSpindle", mp.bm_cylinder((0.0, 0.0, 4.80), 1.45, 4.40, 12, "Z", radius2=0.35), mithril, col, 0.0))
    parts.append(_p("APA_EmitterTip", mp.bm_cylinder((0.0, 0.0, 7.30), 0.72, 0.90, 8, "Z", radius2=0.10), violet, col, 0.0, smooth=False))

    for idx, (_sname, (sx, sy, _sz)) in enumerate(AUGMENTER_SOCKETS):
        ang_deg = math.degrees(math.atan2(sy, sx))
        r_len = math.hypot(sx, sy)
        ux, uy = sx / r_len, sy / r_len
        parts.append(_p(f"APA_FootPad_{idx}", mp.bm_box((sx, sy, 0.85), (2.45, 2.45, 1.70), rot_deg=(0.0, 0.0, ang_deg)), basalt, col, 0.025))
        parts.append(_p(f"APA_Pylon_{idx}", mp.bm_box((ux * 10.60, uy * 10.60, 3.60), (2.25, 2.25, 4.40), rot_deg=(0.0, 0.0, ang_deg)), stone, col, 0.02))
        parts.append(_p(f"APA_PylonGem_{idx}", mp.bm_box((ux * 11.78, uy * 11.78, 3.80), (0.28, 0.65, 1.80), rot_deg=(0.0, 0.0, ang_deg)), violet, col, 0.0, smooth=False))
        parts.append(_p(f"APA_RibLower_{idx}", mp.bm_beam((ux * 10.40, uy * 10.40, 5.40), (ux * 8.10, uy * 8.10, 12.20), 0.78, 0.78), iron, col, 0.015))
        parts.append(_p(f"APA_RibUpper_{idx}", mp.bm_beam((ux * 8.10, uy * 8.10, 12.20), (ux * 5.30, uy * 5.30, 15.50), 0.62, 0.62), mithril, col, 0.015))
        parts.append(_p(f"APA_Finial_{idx}", mp.bm_cylinder((ux * 5.30, uy * 5.30, 16.45), 0.34, 1.65, 8, "Z", radius2=0.10), gold, col, 0.0))

    parts.append(_p("APA_HaloRingMain", mp.bm_tube_ring((0.0, 0.0, 15.50), 5.65, 4.95, 0.62, 24, "Z"), gold, col, 0.0))
    parts.append(_p("APA_HaloRingRune", mp.bm_tube_ring((0.0, 0.0, 15.50), 4.92, 4.78, 0.24, 24, "Z"), cyan, col, 0.0, smooth=False))

    ring_pts = []
    for _n, (sx_s, sy_s, _) in AUGMENTER_SOCKETS:
        rr = math.hypot(sx_s, sy_s)
        ring_pts.append(((sx_s / rr) * 10.60, (sy_s / rr) * 10.60))
    for i in range(len(ring_pts)):
        x0, y0 = ring_pts[i]
        x1, y1 = ring_pts[(i + 1) % len(ring_pts)]
        if y0 < -7.5 and y1 < -7.5:
            continue
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_len = math.hypot(x1 - x0, y1 - y0)
        seg_deg = math.degrees(math.atan2(y1 - y0, x1 - x0))
        parts.append(_p(f"APA_CurtainWall_{i}", mp.bm_box((mx, my, 1.15), (seg_len, 1.55, 2.30), rot_deg=(0.0, 0.0, seg_deg)), stone, col, 0.02))
        parts.append(_p(f"APA_CurtainCap_{i}", mp.bm_box((mx, my, 2.42), (seg_len, 1.80, 0.28), rot_deg=(0.0, 0.0, seg_deg)), brass, col, 0.015))

    parts.append(_p("APA_InletSill", mp.bm_box((0.0, -8.55, 0.50), (2.75, 1.45, 0.65)), basalt, col, 0.015))
    parts.append(_p("APA_InletLintel", mp.bm_box((0.0, -8.60, 2.25), (2.85, 1.35, 0.36)), mithril, col, 0.015))
    parts.append(_p("APA_InletCrown", mp.bm_box((0.0, -9.22, 2.25), (2.60, 0.16, 0.18)), gold, col, 0.01))
    for sx in (-1.20, +1.20):
        parts.append(_p(f"APA_InletJamb_{sx:.2f}", mp.bm_box((sx, -8.60, 1.42), (0.34, 1.30, 1.38)), stone, col, 0.012))
    parts.append(_p("APA_InletTunnel", mp.bm_box((0.0, -7.60, 1.42), (2.60, 1.25, 1.90)), basalt, col, 0.015))
    mp.add_port_void_plane(parts, "APA_InletVoid", (0.0, -8.40, 1.40), 2.02, 1.26, "Y", col, thickness=0.06, mat_void=void)

    parts.append(_p("APA_PowerTower", mp.bm_beam((+4.40, -9.20, 2.20), (+3.7729, -10.4364, 4.48), 0.34, 0.34), iron, col, 0.012))
    parts.append(_p("APA_PowerCore", mp.bm_cylinder((+3.7729, -10.4364, 4.56), 0.14, 0.38, 10, "Z"), copper, col, 0.0))
    parts.append(_p("APA_PowerRing", mp.bm_tube_ring((+3.7729, -10.4364, 4.54), 0.30, 0.12, 0.16, 10, "Z"), gold, col, 0.0))

    parts.append(_p("APA_IndPillar", mp.bm_box((-3.9954, -9.7733, 1.52), (0.72, 0.72, 3.00)), basalt, col, 0.015))
    parts.append(_p("APA_IndBezel", mp.bm_cylinder((-3.9954, -9.7733, 3.02), 0.30, 0.14, 12, "Z"), brass, col, 0.0))

    parts.append(_p("APA_LadPadE", mp.bm_box((+9.60, 0.0, 2.28), (1.75, 1.20, 0.36)), iron, col, 0.01))
    parts.append(_p("APA_LadPadW", mp.bm_box((-9.64, 0.0, 2.28), (1.75, 1.20, 0.36)), iron, col, 0.01))
    return parts


def _make_augmenter_core_parts(m: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    gold, brass, mithril, cyan, violet = (
        m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_MithrilSteel"],
        m["MI_FF_ArcaneCyanGlow"], m["MI_FF_AstralVioletGlow"],
    )
    return [
        _p("APC_NexusOct", mp.bm_cylinder((0.0, 0.0, +1.05), 1.45, 2.10, 6, "Z", radius2=0.10), violet, col, 0.0, smooth=False),
        _p("APC_NexusOctBot", mp.bm_cylinder((0.0, 0.0, -1.05), 0.10, 2.10, 6, "Z", radius2=1.45), violet, col, 0.0, smooth=False),
        _p("APC_NexusBand", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.75, 1.35, 0.42, 16, "Z"), cyan, col, 0.0, smooth=False),
        _p("APC_RingOuter", mp.bm_tube_ring((0.0, 0.0, 0.0), 3.30, 2.95, 0.42, 24, "Z"), gold, col, 0.0),
        _p("APC_RingTilt1", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.70, 2.40, 0.34, 22, "X"), mithril, col, 0.0),
        _p("APC_RingTilt2", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.30, 2.04, 0.30, 20, "Y"), brass, col, 0.0),
    ]


def build_astral_power_augmenter() -> None:
    """
    Build_AlienPowerBuilding_C static body (SM_FF_AstralPowerAugmenter, 24.14x24.14m oct-citadel + 8 sockets)
    and rotating astral nexus core (SM_FF_AstralPowerAugmenter_Core, centered at (0,0,0), mounted at Z=15.5m).
    Input0 belt port sits at Blender (0.0, -9.10, +1.00) facing -Y with clear open approach corridor!
    """
    col, m = _setup_scene()
    parts = _make_augmenter_base_parts(m, col)
    _check_budget("SM_FF_AstralPowerAugmenter", parts, 12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralPowerAugmenter",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_AstralPowerAugmenter_Center", (0.0, 0.0, 3.80), (11.2, 11.2, 7.6)),
            ("UCX_SM_FF_AstralPowerAugmenter_Ring", (0.0, 0.0, 1.30), (22.0, 22.0, 2.6)),
            ("UCX_SM_FF_AstralPowerAugmenter_Halo", (0.0, 0.0, 15.50), (11.5, 11.5, 2.2)),
        ],
        export_col=col,
        mat_ucx=m["M_FF_WroughtIron"],
        cam_loc=Vector((26.0, -30.0, 22.0)),
        target=Vector((0.0, 0.0, 7.5)),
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
            (_make_augmenter_core_parts, Vector((0.0, 0.0, 15.50)), (15.0, 25.0, 12.0)),
        ],
        cam_loc=Vector((29.0, -34.0, 24.0)),
        target=Vector((0.0, 0.0, 8.5)),
        lights=LARGE_LIGHTS,
        texels_per_meter=0.22,
        comp_blend=ICON_SCENE_DIR / "Icon_AstralPowerAugmenter.blend",
        icon_stem="T_Icon_AstralPowerAugmenter",
        qa_out=QA_DIR / "QA_SM_FF_AstralPowerAugmenter.png",
        cam_lens=40.0,
    )


def main() -> int:
    for d in (BLEND_DIR, ICON_SCENE_DIR, EXPORT_DIR, ICON_DIR, QA_DIR):
        d.mkdir(parents=True, exist_ok=True)
    _build_programmable_splitter(is_lift=False)
    _build_programmable_splitter(is_lift=True)
    build_astral_scrying_spire()
    build_astral_power_augmenter()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
