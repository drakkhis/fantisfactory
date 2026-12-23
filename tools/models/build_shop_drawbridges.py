#!/usr/bin/env python3
"""
Guild Shop Generator — Wooden & Stone Automated Drawbridges (8m wide x 16m long).

Exports 6 FBX/Blend meshes + 2 composite icon pairs (512/256) + 2 3-angle QA contact sheets:
  assets/blender/shop/drawbridges/
  assets/exports/shop/meshes/
    - SM_FF_Drawbridge_Wood_Frame.fbx
    - SM_FF_Drawbridge_Wood_Leaf.fbx
    - SM_FF_Drawbridge_Stone_Frame.fbx
    - SM_FF_Drawbridge_Stone_Leaf.fbx
    - SM_FF_Drawbridge_WinchDrum.fbx
    - SM_FF_Drawbridge_Chain.fbx
  assets/exports/shop/icons/
    - T_Icon_WoodDrawbridge_{512,256}.png
    - T_Icon_StoneDrawbridge_{512,256}.png
  assets/exports/shop/qa/
    - QA_Drawbridge_Wood.png
    - QA_Drawbridge_Stone.png

Coordinate Convention (Blender meters -> UE5 cm: ux=+100*bx, uy=-100*by, uz=+100*bz):
  - Footprint: X in [-8.00..+8.00] m (16m span), Y in [-4.00..+4.00] m (8m width),
               Foundation deck Z in [-0.50..+0.50] m (top flush at Z=+0.50m = +50cm).
  - Clear carriageway portal: |Y| < 3.44 m (6.88 m wide), Z < 6.10 m (5.60 m headroom).
  - Hinge pivot (Actor space): (-7.10, 0.00, +0.15) m.
  - Leaf mesh is exported in leaf-local space with origin (0,0,0) at the hinge pivot.
  - Winch drum pivot (Actor space): (-7.35, 0.00, +7.25) m.
  - Chain pulley anchor (Actor space): (-7.35, +-3.30, +7.25) m.
  - Leaf chain ring (Leaf-local): (+7.10, +-3.30, +0.45) m.
  - Base chain mesh extends along +X from 0.00 to 10.00 m.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_drawbridges.py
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

WAVE = "drawbridges"

PIVOT_X = -7.10
PIVOT_Z = 0.15
WINCH_X = -7.35
WINCH_Z = 7.25
CHAIN_Y = 3.30
LEAF_CHAIN_X = 7.10
LEAF_CHAIN_Z = 0.45
CHAIN_BASE_LEN = 10.00


_BASE_ENSURE_SHOP_MATERIALS = sc.ensure_shop_materials


def _ensure_drawbridge_materials() -> dict[str, bpy.types.Material]:
    mats = _BASE_ENSURE_SHOP_MATERIALS()
    # Ensure M_FF_DressedStoneFoundation & M_FF_TimberFoundation exist in Blender preview
    # (in UE5, ue_import_pipeline maps by exact material name to cooked /FantisFactory/Materials/*).
    for mat_name, fallback_key in (
        ("M_FF_DressedStoneFoundation", "M_FF_DressedStone"),
        ("M_FF_TimberFoundation", "M_FF_TimberPlanks"),
        ("M_FF_Mahogany", "M_FF_WarmOak"),
    ):
        if mat_name not in mats:
            existing = bpy.data.materials.get(mat_name)
            if existing is not None:
                mats[mat_name] = existing
            else:
                dup = mats[fallback_key].copy()
                dup.name = mat_name
                dup.use_fake_user = True
                mats[mat_name] = dup
    return mats


def _add_pier_lantern(
    prefix: str,
    x: float,
    y: float,
    z: float,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    ember: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Wall-mounted sconce lantern whose crystal core uses M_FF_EmberGlow (swapped at runtime for mode color)."""
    parts.append(sc.part(f"{prefix}_Arm", mp.bm_box((x - 0.14, y, z + 0.18), (0.34, 0.10, 0.10)), iron, col, 0.006))
    parts.append(sc.part(f"{prefix}_Plate", mp.bm_box((x - 0.28, y, z + 0.12), (0.06, 0.22, 0.36)), iron, col, 0.006))
    parts.append(sc.part(f"{prefix}_Cap", mp.bm_cylinder((x, y, z + 0.16), 0.17, 0.14, 6, "Z", radius2=0.05), brass, col, 0.0))
    parts.append(sc.part(f"{prefix}_Base", mp.bm_cylinder((x, y, z - 0.22), 0.14, 0.10, 6, "Z", radius2=0.06), iron, col, 0.0))
    # 3 slim vertical cage ribs proud of crystal
    for k in range(3):
        ang = math.radians(k * 120.0 + 30.0)
        rx = x + 0.145 * math.cos(ang)
        ry = y + 0.145 * math.sin(ang)
        parts.append(sc.part(f"{prefix}_Rib{k}", mp.bm_box((rx, ry, z - 0.03), (0.025, 0.025, 0.32)), iron, col, 0.0))
    # Glowing mode indicator core (sole user of M_FF_EmberGlow on the frame mesh!)
    parts.append(sc.part(f"{prefix}_Glow", mp.bm_cylinder((x, y, z - 0.03), 0.115, 0.28, 8, "Z", radius2=0.105), ember, col, 0.0))


def _add_hinge_knuckles(
    prefix: str,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """5 heavy wrought-iron trunnion knuckles along the hinge axis X=-7.10, Z=+0.15."""
    for idx, hy in enumerate((-2.80, -1.40, 0.0, 1.40, 2.80)):
        parts.append(sc.part(f"{prefix}_Knuckle_{idx}", mp.bm_cylinder((PIVOT_X - 0.12, hy, PIVOT_Z), 0.18, 0.34, 10, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"{prefix}_Pin_{idx}", mp.bm_cylinder((PIVOT_X, hy, PIVOT_Z), 0.09, 0.50, 8, "Y"), brass, col, 0.0))


def _add_side_crank_gear(
    prefix: str,
    x: float,
    y_outer: float,
    z: float,
    iron: bpy.types.Material,
    oak: bpy.types.Material,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Decorative medieval manual winch crank wheel on outer -Y tower face (well clear of lane)."""
    parts.append(sc.part(f"{prefix}_Housing", mp.bm_box((x, y_outer + 0.04, z), (0.44, 0.16, 0.56)), iron, col, 0.008))
    parts.append(sc.part(f"{prefix}_Ring", mp.bm_tube_ring((x, y_outer - 0.08, z), 0.56, 0.44, 0.10, 16, "Y"), iron, col, 0.0))
    parts.append(sc.part(f"{prefix}_Hub", mp.bm_cylinder((x, y_outer - 0.08, z), 0.16, 0.22, 10, "Y"), brass, col, 0.0))
    for k in range(4):
        ang = math.radians(k * 45.0)
        dx = 0.48 * math.cos(ang)
        dz = 0.48 * math.sin(ang)
        parts.append(sc.part(f"{prefix}_Spoke_{k}", mp.bm_beam((x - dx, y_outer - 0.08, z - dz), (x + dx, y_outer - 0.08, z + dz), 0.07, 0.07), oak, col, 0.0))
    parts.append(sc.part(f"{prefix}_Handle", mp.bm_cylinder((x + 0.44, y_outer - 0.24, z), 0.045, 0.28, 8, "Y"), oak, col, 0.0))


# =============================================================================
# 1. WOODEN DRAWBRIDGE — Frame + Leaf
# =============================================================================

def _build_wood_frame(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_Wood_Frame: Oak trestle gatehouse, stone plinths, far timber abutment."""
    oak = mats["M_FF_WarmOak"]
    timber = mats["M_FF_TimberPlanks"]
    dark_wood = mats["M_FF_Mahogany"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Fixed Gatehouse Apron (X=[-8.00..-7.10], Y=[-4..4], Z=[-0.50..+0.50])
    parts.append(sc.part("WF_ApronStoneBase", mp.bm_box((-7.55, 0.0, -0.14), (0.90, 8.00, 0.72)), stone, col, 0.015))
    parts.append(sc.part("WF_ApronDeck", mp.bm_box((-7.55, 0.0, 0.36), (0.90, 8.00, 0.28)), timber, col, 0.012))
    parts.append(sc.part("WF_ApronEdgeIron", mp.bm_box((-7.12, 0.0, 0.48), (0.08, 6.84, 0.05)), iron, col, 0.005))
    _add_hinge_knuckles("WF", iron, brass, col, parts)

    # 2. Twin Oak Trestle Gatehouse Towers (|Y| in [3.44..4.00], X in [-7.98..-6.82])
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        cy = side * 3.72
        # Fieldstone plinth footing Z=[0.50..1.55]
        parts.append(sc.part(f"WF_Plinth_{s}", mp.bm_box((-7.40, cy, 1.025), (1.16, 0.56, 1.05)), stone, col, 0.015))
        parts.append(sc.part(f"WF_PlinthCap_{s}", mp.bm_box((-7.40, cy, 1.58), (1.20, 0.60, 0.10)), iron, col, 0.008))

        # Paired vertical heavy oak posts (front & rear) Z=[1.60..7.55]
        for px_lbl, px in (("Back", -7.82), ("Front", -6.98)):
            parts.append(sc.part(f"WF_Post_{s}_{px_lbl}", mp.bm_box((px, cy, 4.58), (0.28, 0.48, 5.96)), oak, col, 0.012))
            # Iron base & mid collars proud by 2cm
            for cz in (2.40, 4.60, 6.60):
                parts.append(sc.part(f"WF_Collar_{s}_{px_lbl}_{cz}", mp.bm_box((px, cy, cz), (0.32, 0.52, 0.12)), iron, col, 0.005))

        # Horizontal timber girts & diagonal X-bracing between front/rear posts
        for gz in (3.10, 5.20, 7.25):
            parts.append(sc.part(f"WF_Girt_{s}_{gz}", mp.bm_box((-7.40, cy, gz), (0.76, 0.36, 0.22)), dark_wood, col, 0.008))
        parts.append(sc.part(f"WF_BraceA_{s}", mp.bm_beam((-7.76, cy, 1.80), (-7.04, cy, 3.00), 0.14, 0.24), dark_wood, col, 0.006))
        parts.append(sc.part(f"WF_BraceB_{s}", mp.bm_beam((-7.04, cy, 1.80), (-7.76, cy, 3.00), 0.14, 0.24), dark_wood, col, 0.006))
        parts.append(sc.part(f"WF_BraceC_{s}", mp.bm_beam((-7.76, cy, 3.22), (-7.04, cy, 5.08), 0.14, 0.24), dark_wood, col, 0.006))
        parts.append(sc.part(f"WF_BraceD_{s}", mp.bm_beam((-7.04, cy, 3.22), (-7.76, cy, 5.08), 0.14, 0.24), dark_wood, col, 0.006))

        # Gable roof turret cap Z=[7.55..8.35]
        roof_pts = [(-8.08, 7.55), (-6.72, 7.55), (-7.40, 8.28)]
        parts.append(sc.part(f"WF_CapRoof_{s}", sc.bm_wedge_prism(roof_pts, cy - 0.36, cy + 0.36), dark_wood, col, 0.010))
        parts.append(sc.part(f"WF_CapRidge_{s}", mp.bm_box((-7.40, cy, 8.30), (0.14, 0.78, 0.10)), iron, col, 0.006))
        parts.append(sc.part(f"WF_Finial_{s}", mp.bm_cylinder((-7.40, cy, 8.58), 0.07, 0.46, 8, "Z", radius2=0.015), brass, col, 0.0))

        # Iron pulley sheave cheek plates at chain line (X=-7.35, Y=+-3.30, Z=7.25)
        py = side * CHAIN_Y
        parts.append(sc.part(f"WF_PulleyBracket_{s}", mp.bm_box((WINCH_X, py + side * 0.12, WINCH_Z), (0.58, 0.28, 0.42)), iron, col, 0.008))
        parts.append(sc.part(f"WF_PulleyWheel_{s}", mp.bm_cylinder((WINCH_X, py, WINCH_Z), 0.24, 0.10, 14, "Y"), brass, col, 0.0))

        # Hanging stone counterweight basket tucked behind rear post (X=-7.88)
        parts.append(sc.part(f"WF_CWChain_{s}", mp.bm_cylinder((-7.86, cy, 5.40), 0.035, 3.40, 6, "Z"), iron, col, 0.0))
        parts.append(sc.part(f"WF_CWWeight_{s}", mp.bm_box((-7.86, cy, 3.35), (0.34, 0.42, 0.72)), stone, col, 0.012))
        parts.append(sc.part(f"WF_CWBands_{s}", mp.bm_box((-7.86, cy, 3.35), (0.38, 0.46, 0.12)), iron, col, 0.005))

        # Pier Status Lantern facing outward/forward (+X side of pier, Z=3.85)
        _add_pier_lantern(f"WF_Lantern_{s}", -6.68, cy, 3.85, iron, brass, ember, col, parts)

    # Outer manual crank wheel on -Y tower
    _add_side_crank_gear("WF_Crank", -7.40, -4.04, 2.55, iron, oak, brass, col, parts)

    # 3. Overhead Timber Winch Lintel & Knee-Braces (clear headroom Z >= 6.10 m!)
    parts.append(sc.part("WF_TopBeamMain", mp.bm_box((-7.40, 0.0, 6.46), (0.64, 7.60, 0.44)), oak, col, 0.014))
    parts.append(sc.part("WF_TopBeamUpper", mp.bm_box((-7.40, 0.0, 7.42), (0.52, 7.60, 0.28)), dark_wood, col, 0.012))
    parts.append(sc.part("WF_TopRoofRidge", mp.bm_box((-7.40, 0.0, 7.66), (0.76, 6.96, 0.18)), dark_wood, col, 0.010))
    # Short corner knee-braces staying strictly outside Heavy Wagon clearance (|Y|>2.95, Z>5.65)
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        parts.append(sc.part(f"WF_Knee_{s}", mp.bm_beam((-7.40, side * 3.46, 5.55), (-7.40, side * 2.65, 6.32), 0.24, 0.22), oak, col, 0.008))
        # Iron truss tie-straps on lintel
        for ly in (-2.20, -1.10, 1.10, 2.20):
            parts.append(sc.part(f"WF_LintelStrap_{s}_{ly}", mp.bm_box((-7.40, ly, 6.46), (0.68, 0.10, 0.48)), iron, col, 0.004))
    # Central brass & iron heraldic medallion on front & back of lintel
    for sx_lbl, sx in (("F", -7.06), ("B", -7.74)):
        parts.append(sc.part(f"WF_CrestPlate_{sx_lbl}", mp.bm_box((sx, 0.0, 6.50), (0.06, 0.96, 0.56)), iron, col, 0.008))
        parts.append(sc.part(f"WF_CrestBoss_{sx_lbl}", mp.bm_cylinder((sx + (0.03 if sx > -7.4 else -0.03), 0.0, 6.50), 0.20, 0.06, 10, "X"), brass, col, 0.0))

    # 4. Far-Bank Landing Abutment (X=[+7.76..+8.00], Y=[-4..4], Z=[-0.50..+0.50])
    parts.append(sc.part("WF_FarStoneBase", mp.bm_box((7.88, 0.0, -0.14), (0.24, 8.00, 0.72)), stone, col, 0.010))
    parts.append(sc.part("WF_FarTimberSill", mp.bm_box((7.88, 0.0, 0.36), (0.24, 8.00, 0.28)), timber, col, 0.010))
    parts.append(sc.part("WF_FarStriker", mp.bm_box((7.78, 0.0, 0.48), (0.06, 6.84, 0.05)), iron, col, 0.004))
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        by = side * 3.74
        parts.append(sc.part(f"WF_Bollard_{s}", mp.bm_box((7.82, by, 0.96), (0.34, 0.34, 0.92)), oak, col, 0.012))
        parts.append(sc.part(f"WF_BollardBand_{s}", mp.bm_box((7.82, by, 1.24), (0.38, 0.38, 0.09)), iron, col, 0.004))
        parts.append(sc.part(f"WF_BollardCap_{s}", mp.bm_cylinder((7.82, by, 1.48), 0.14, 0.14, 8, "Z", radius2=0.05), brass, col, 0.0))

    return parts


def _build_wood_leaf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_Wood_Leaf: Origin at hinge pivot (-7.10, 0, +0.15). X=[0..14.86], |Y|<=3.36, Z=[-0.58..+0.50]."""
    oak = mats["M_FF_WarmOak"]
    timber = mats["M_FF_TimberPlanks"]
    dark_wood = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # 1. Flush Oak Plank Roadway Deck (top Z_leaf = +0.35 -> Actor Z = +0.50 m!)
    # Built as 6 longitudinal modular deck bay slabs framed by transverse iron wear strips
    bay_len = 14.86 / 6.0
    for i in range(6):
        cx = (i + 0.5) * bay_len
        parts.append(sc.part(f"WL_DeckBay_{i}", mp.bm_box((cx, 0.0, 0.17), (bay_len - 0.02, 6.54, 0.36)), timber, col, 0.012))
        if i > 0:
            sx = i * bay_len
            parts.append(sc.part(f"WL_WearStrip_{i}", mp.bm_box((sx, 0.0, 0.352), (0.10, 6.46, 0.024)), iron, col, 0.004))

    # 2. Low Chamfered Oak Wheel-Guard Curbs (|Y| in [3.14..3.36], Z_leaf in [0.00..0.48])
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        cy = side * 3.25
        parts.append(sc.part(f"WL_Curb_{s}", mp.bm_box((7.43, cy, 0.24), (14.86, 0.22, 0.48)), oak, col, 0.012))
        # Riveted iron binding brackets along curb
        for bx in (0.60, 2.80, 5.00, 7.10, 9.40, 11.80, 14.10):
            parts.append(sc.part(f"WL_CurbStrap_{s}_{bx}", mp.bm_box((bx, cy, 0.26), (0.16, 0.26, 0.52)), iron, col, 0.005))

    # 3. Heavy Underside Oak Stringers & Cross-Joists (dramatic visual when raised at 76 deg!)
    for sy in (-2.75, -0.95, 0.95, 2.75):
        parts.append(sc.part(f"WL_Stringer_{sy}", mp.bm_box((7.40, sy, -0.24), (14.60, 0.34, 0.48)), dark_wood, col, 0.012))
    for jx in (0.45, 2.40, 4.40, 6.40, 8.40, 10.40, 12.40, 14.35):
        parts.append(sc.part(f"WL_Joist_{jx}", mp.bm_box((jx, 0.0, -0.18), (0.28, 6.44, 0.32)), oak, col, 0.008))
    # Underside diagonal cross-braces
    for bx0, bx1 in ((0.55, 4.30), (4.50, 8.30), (8.50, 12.30)):
        parts.append(sc.part(f"WL_UnderDiagA_{bx0}", mp.bm_beam((bx0, -2.55, -0.32), (bx1, 2.55, -0.32), 0.16, 0.16), dark_wood, col, 0.006))
        parts.append(sc.part(f"WL_UnderDiagB_{bx0}", mp.bm_beam((bx0, 2.55, -0.32), (bx1, -2.55, -0.32), 0.16, 0.16), dark_wood, col, 0.006))

    # 4. Hinge Barrels & Forged Iron Hinge Straps at X=0
    for idx, hy in enumerate((-2.80, -1.40, 0.0, 1.40, 2.80)):
        parts.append(sc.part(f"WL_HingeRing_{idx}", mp.bm_cylinder((0.0, hy, 0.0), 0.16, 0.24, 10, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"WL_HingeArm_{idx}", mp.bm_box((0.72, hy, -0.46), (1.44, 0.20, 0.08)), iron, col, 0.005))

    # 5. Chain Shackle Anchor Brackets at (X=7.10, Y=+-3.30, Z=+0.45)
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        ay = side * CHAIN_Y
        parts.append(sc.part(f"WL_ChainLug_{s}", mp.bm_box((LEAF_CHAIN_X, ay, 0.32), (0.64, 0.18, 0.42)), iron, col, 0.008))
        parts.append(sc.part(f"WL_ChainRing_{s}", mp.bm_tube_ring((LEAF_CHAIN_X, ay, LEAF_CHAIN_Z + 0.04), 0.17, 0.10, 0.08, 12, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"WL_ChainPin_{s}", mp.bm_cylinder((LEAF_CHAIN_X, ay, LEAF_CHAIN_Z + 0.04), 0.06, 0.24, 8, "Y"), brass, col, 0.0))

    # 6. Far-End Beveled Iron Landing Lip
    parts.append(sc.part("WL_FarLip", mp.bm_box((14.88, 0.0, 0.32), (0.14, 6.68, 0.07)), iron, col, 0.006))

    return parts


# =============================================================================
# 2. STONE DRAWBRIDGE — Frame + Leaf
# =============================================================================

def _build_stone_frame(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_Stone_Frame: Crenellated ashlar castle gatehouse, gothic arch & far stone abutment."""
    stone = mats["M_FF_DressedStoneWall"]
    stone_deck = mats["M_FF_DressedStoneFoundation"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Fixed Stone Gatehouse Apron (X=[-8.00..-7.10], Y=[-4..4], Z=[-0.50..+0.50])
    parts.append(sc.part("SF_ApronBrickBase", mp.bm_box((-7.55, 0.0, -0.15), (0.90, 8.00, 0.70)), brick, col, 0.015))
    parts.append(sc.part("SF_ApronFlagstone", mp.bm_box((-7.55, 0.0, 0.35), (0.90, 8.00, 0.30)), stone_deck, col, 0.012))
    parts.append(sc.part("SF_ApronEdgeIron", mp.bm_box((-7.12, 0.0, 0.48), (0.08, 6.84, 0.05)), iron, col, 0.005))
    _add_hinge_knuckles("SF", iron, brass, col, parts)

    # 2. Monumental Crenellated Castle Gatehouse Towers (|Y| in [3.44..4.00], X in [-8.00..-6.76])
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        cy = side * 3.72
        # Battered brick base plinth Z=[0.50..1.95]
        parts.append(sc.part(f"SF_Base_{s}", mp.bm_box((-7.38, cy, 1.225), (1.24, 0.56, 1.45)), brick, col, 0.018))
        parts.append(sc.part(f"SF_BaseBelt_{s}", mp.bm_box((-7.38, cy, 1.98), (1.30, 0.60, 0.14)), stone, col, 0.012))
        # Ashlar stone pier shaft Z=[2.05..7.55]
        parts.append(sc.part(f"SF_Shaft_{s}", mp.bm_box((-7.38, cy, 4.80), (1.16, 0.54, 5.50)), stone, col, 0.018))
        # Proud masonry quoins & wrought-iron anchor plates along front/back edges
        for qz in (2.60, 3.60, 4.60, 5.60, 6.60):
            parts.append(sc.part(f"SF_Quoin_{s}_{qz}", mp.bm_box((-7.38, cy, qz), (1.22, 0.58, 0.30)), brick, col, 0.010))
        # Corbeled parapet cornice Z=[7.55..7.90] + crenellated castle merlons Z=[7.90..8.58]
        parts.append(sc.part(f"SF_Cornice_{s}", mp.bm_box((-7.38, cy, 7.72), (1.36, 0.72, 0.34)), stone, col, 0.014))
        for mx in (-7.84, -6.92):
            parts.append(sc.part(f"SF_Merlon_{s}_{mx}", mp.bm_box((mx, cy, 8.24), (0.38, 0.64, 0.68)), stone, col, 0.012))
            parts.append(sc.part(f"SF_MerlonCap_{s}_{mx}", mp.bm_box((mx, cy, 8.60), (0.42, 0.68, 0.08)), brick, col, 0.008))

        # Iron chain chute & pulley sheave at (X=-7.35, Y=+-3.30, Z=7.25)
        py = side * CHAIN_Y
        parts.append(sc.part(f"SF_ChainChute_{s}", mp.bm_box((WINCH_X, py + side * 0.10, WINCH_Z), (0.64, 0.30, 0.48)), iron, col, 0.008))
        parts.append(sc.part(f"SF_Pulley_{s}", mp.bm_cylinder((WINCH_X, py, WINCH_Z), 0.24, 0.10, 14, "Y"), brass, col, 0.0))

        # Gothic sconce lantern on front face (+X)
        _add_pier_lantern(f"SF_Lantern_{s}", -6.64, cy, 3.85, iron, brass, ember, col, parts)

    # Outer geared iron winch wheel on -Y tower
    _add_side_crank_gear("SF_Crank", -7.38, -4.04, 2.55, iron, oak, brass, col, parts)

    # 3. Monumental Overhead Stone Arch Lintel & Battlement Parapet (clear headroom Z >= 6.12 m!)
    parts.append(sc.part("SF_LintelMain", mp.bm_box((-7.38, 0.0, 6.72), (1.06, 7.00, 1.12)), stone, col, 0.018))
    parts.append(sc.part("SF_LintelGirder", mp.bm_box((-7.38, 0.0, 6.18), (0.86, 6.96, 0.18)), iron, col, 0.008))
    parts.append(sc.part("SF_ParapetWall", mp.bm_box((-7.38, 0.0, 7.56), (1.14, 7.00, 0.58)), brick, col, 0.015))
    # Crenellations along top of gatehouse arch Z=[7.85..8.42]
    for my in (-2.50, -1.25, 0.0, 1.25, 2.50):
        parts.append(sc.part(f"SF_ArchMerlon_{my}", mp.bm_box((-7.38, my, 8.14), (0.88, 0.62, 0.56)), stone, col, 0.012))
    # Subtle raised iron portcullis spike teeth along underside Z=6.04 (still >= 5.54m above deck!)
    for sy in (-2.40, -1.20, 0.0, 1.20, 2.40):
        parts.append(sc.part(f"SF_Tooth_{sy}", mp.bm_cylinder((-7.38, sy, 6.02), 0.065, 0.22, 6, "Z", radius2=0.015), iron, col, 0.0))
    # Corner arched stone haunches (strictly |Y| > 2.85, Z > 5.70)
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        parts.append(sc.part(f"SF_Haunch_{s}", mp.bm_beam((-7.38, side * 3.44, 5.58), (-7.38, side * 2.70, 6.26), 0.42, 0.34), stone, col, 0.012))
    # Sculpted Brass Guild Heraldic Crest on front & rear of arch
    for sx_lbl, sx in (("F", -6.82), ("B", -7.94)):
        parts.append(sc.part(f"SF_CrestBack_{sx_lbl}", mp.bm_box((sx, 0.0, 6.82), (0.08, 1.38, 0.86)), iron, col, 0.010))
        parts.append(sc.part(f"SF_CrestShield_{sx_lbl}", mp.bm_box((sx + (0.04 if sx > -7.38 else -0.04), 0.0, 6.82), (0.08, 1.04, 0.68)), brass, col, 0.010))

    # 4. Far-Bank Dressed-Stone Abutment (X=[+7.76..+8.00], Y=[-4..4], Z=[-0.50..+0.50])
    parts.append(sc.part("SF_FarBase", mp.bm_box((7.88, 0.0, -0.15), (0.24, 8.00, 0.70)), brick, col, 0.010))
    parts.append(sc.part("SF_FarSill", mp.bm_box((7.88, 0.0, 0.35), (0.24, 8.00, 0.30)), stone_deck, col, 0.010))
    parts.append(sc.part("SF_FarStriker", mp.bm_box((7.78, 0.0, 0.48), (0.06, 6.84, 0.05)), iron, col, 0.004))
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        by = side * 3.72
        parts.append(sc.part(f"SF_FarPier_{s}", mp.bm_box((7.80, by, 1.02), (0.38, 0.46, 1.04)), stone, col, 0.014))
        parts.append(sc.part(f"SF_FarCap_{s}", mp.bm_box((7.80, by, 1.58), (0.44, 0.52, 0.12)), brick, col, 0.010))
        parts.append(sc.part(f"SF_FarFinial_{s}", mp.bm_cylinder((7.80, by, 1.78), 0.14, 0.28, 8, "Z", radius2=0.04), brass, col, 0.0))

    return parts


def _build_stone_leaf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_Stone_Leaf: Flagstone causeway slab framed in riveted iron chassis."""
    stone_deck = mats["M_FF_DressedStoneFoundation"]
    stone_wall = mats["M_FF_DressedStoneWall"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # 1. Dressed Flagstone Causeway Deck (top Z_leaf = +0.35 -> Actor Z = +0.50 m!)
    bay_len = 14.86 / 5.0
    for i in range(5):
        cx = (i + 0.5) * bay_len
        parts.append(sc.part(f"SL_StoneSlab_{i}", mp.bm_box((cx, 0.0, 0.17), (bay_len - 0.06, 6.20, 0.36)), stone_deck, col, 0.014))
        if i > 0:
            sx = i * bay_len
            parts.append(sc.part(f"SL_IronDivider_{i}", mp.bm_box((sx, 0.0, 0.22), (0.14, 6.50, 0.28)), iron, col, 0.006))

    # 2. Riveted Iron Edge Girders & Stone Coping Curbs (|Y| in [3.10..3.36])
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        cy = side * 3.23
        parts.append(sc.part(f"SL_SideGirder_{s}", mp.bm_box((7.43, cy, -0.02), (14.86, 0.26, 0.72)), iron, col, 0.010))
        parts.append(sc.part(f"SL_StoneCurb_{s}", mp.bm_box((7.43, cy, 0.42), (14.70, 0.24, 0.18)), stone_wall, col, 0.010))
        for bx in (0.75, 3.00, 5.20, 7.10, 9.50, 11.90, 14.15):
            parts.append(sc.part(f"SL_CurbClamp_{s}_{bx}", mp.bm_box((bx, cy, 0.43), (0.16, 0.28, 0.22)), iron, col, 0.005))

    # 3. Armored Iron & Oak Underside Chassis (imposing fortress gate face when raised!)
    parts.append(sc.part("SL_UnderArmourPlate", mp.bm_box((7.43, 0.0, -0.10), (14.64, 6.26, 0.16)), oak, col, 0.008))
    for sy in (-2.55, -0.85, 0.85, 2.55):
        parts.append(sc.part(f"SL_IronBeam_{sy}", mp.bm_box((7.43, sy, -0.32), (14.70, 0.28, 0.40)), iron, col, 0.008))
    for jx in (0.50, 2.95, 5.40, 7.85, 10.30, 12.75, 14.35):
        parts.append(sc.part(f"SL_CrossGirder_{jx}", mp.bm_box((jx, 0.0, -0.30), (0.26, 6.46, 0.36)), iron, col, 0.008))
    # Central decorative brass-studded castle boss on underside
    parts.append(sc.part("SL_UnderBoss", mp.bm_cylinder((7.43, 0.0, -0.46), 0.72, 0.14, 12, "Z"), iron, col, 0.0))
    parts.append(sc.part("SL_UnderBossRing", mp.bm_tube_ring((7.43, 0.0, -0.50), 0.62, 0.46, 0.08, 12, "Z"), brass, col, 0.0))

    # 4. Hinge Barrels & Forged Iron Arms at X=0
    for idx, hy in enumerate((-2.80, -1.40, 0.0, 1.40, 2.80)):
        parts.append(sc.part(f"SL_HingeRing_{idx}", mp.bm_cylinder((0.0, hy, 0.0), 0.17, 0.24, 10, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"SL_HingeArm_{idx}", mp.bm_box((0.80, hy, -0.50), (1.60, 0.24, 0.09)), iron, col, 0.005))

    # 5. Chain Shackle Anchor Brackets at (X=7.10, Y=+-3.30, Z=+0.45)
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        ay = side * CHAIN_Y
        parts.append(sc.part(f"SL_ChainLug_{s}", mp.bm_box((LEAF_CHAIN_X, ay, 0.34), (0.72, 0.20, 0.46)), iron, col, 0.008))
        parts.append(sc.part(f"SL_ChainRing_{s}", mp.bm_tube_ring((LEAF_CHAIN_X, ay, LEAF_CHAIN_Z + 0.05), 0.18, 0.11, 0.09, 12, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"SL_ChainPin_{s}", mp.bm_cylinder((LEAF_CHAIN_X, ay, LEAF_CHAIN_Z + 0.05), 0.065, 0.26, 8, "Y"), brass, col, 0.0))

    # 6. Far-End Beveled Iron Landing Lip
    parts.append(sc.part("SL_FarLip", mp.bm_box((14.88, 0.0, 0.32), (0.14, 6.68, 0.08)), iron, col, 0.006))

    return parts


# =============================================================================
# 3. SHARED ANIMATED PARTS — Winch Drum + Forged Iron Chain
# =============================================================================

def _build_winch_drum(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_WinchDrum: Centered at (0,0,0), spans Y=[-3.52..+3.52], rotates around Y."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    parts.append(sc.part("WD_Axle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.11, 7.08, 10, "Y"), iron, col, 0.0))
    parts.append(sc.part("WD_Barrel", mp.bm_cylinder((0.0, 0.0, 0.0), 0.22, 6.40, 10, "Y"), oak, col, 0.0))
    for side in (-1.0, 1.0):
        s = "L" if side < 0 else "R"
        # Coiled chain spool at Y=+-3.30
        parts.append(sc.part(f"WD_Spool_{s}", mp.bm_cylinder((0.0, side * CHAIN_Y, 0.0), 0.30, 0.34, 12, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"WD_FlangeIn_{s}", mp.bm_cylinder((0.0, side * (CHAIN_Y - 0.18), 0.0), 0.38, 0.06, 12, "Y"), iron, col, 0.0))
        parts.append(sc.part(f"WD_FlangeOut_{s}", mp.bm_cylinder((0.0, side * (CHAIN_Y + 0.18), 0.0), 0.38, 0.06, 12, "Y"), iron, col, 0.0))
        # Geared ratchet drum collar
        parts.append(sc.part(f"WD_GearHub_{s}", mp.bm_cylinder((0.0, side * 2.86, 0.0), 0.34, 0.12, 12, "Y"), brass, col, 0.0))
        for k in range(8):
            ang = k * (math.pi / 4.0)
            tx = 0.37 * math.cos(ang)
            tz = 0.37 * math.sin(ang)
            parts.append(sc.part(f"WD_Tooth_{s}_{k}", mp.bm_box((tx, side * 2.86, tz), (0.09, 0.10, 0.09)), iron, col, 0.0))
    for cy in (-1.60, 0.0, 1.60):
        parts.append(sc.part(f"WD_Band_{cy}", mp.bm_cylinder((0.0, cy, 0.0), 0.24, 0.12, 10, "Y"), iron, col, 0.0))
    return parts


def _build_chain(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_Drawbridge_Chain: Forged iron interlocking chain from X=0 to X=10.00m along +X."""
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    n_links = 34
    step = CHAIN_BASE_LEN / n_links
    link_len = step * 1.32
    link_w = 0.145
    bar_t = 0.036

    for i in range(n_links):
        cx = (i + 0.5) * step
        x0 = cx - link_len * 0.5
        x1 = cx + link_len * 0.5
        if i % 2 == 0:
            # Vertical link (spread in XZ)
            parts.append(sc.part(f"CH_L{i}_A", mp.bm_box((cx, 0.0, link_w * 0.5), (link_len, bar_t, bar_t)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_B", mp.bm_box((cx, 0.0, -link_w * 0.5), (link_len, bar_t, bar_t)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_C", mp.bm_box((x0 + bar_t * 0.4, 0.0, 0.0), (bar_t, bar_t, link_w)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_D", mp.bm_box((x1 - bar_t * 0.4, 0.0, 0.0), (bar_t, bar_t, link_w)), iron, col, 0.0))
        else:
            # Horizontal link (spread in XY)
            parts.append(sc.part(f"CH_L{i}_A", mp.bm_box((cx, link_w * 0.5, 0.0), (link_len, bar_t, bar_t)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_B", mp.bm_box((cx, -link_w * 0.5, 0.0), (link_len, bar_t, bar_t)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_C", mp.bm_box((x0 + bar_t * 0.4, 0.0, 0.0), (bar_t, link_w, bar_t)), iron, col, 0.0))
            parts.append(sc.part(f"CH_L{i}_D", mp.bm_box((x1 - bar_t * 0.4, 0.0, 0.0), (bar_t, link_w, bar_t)), iron, col, 0.0))
    return parts


# =============================================================================
# UCX Convex Colliders (strictly leaving 6.80m x 5.60m carriageway 100% OPEN!)
# =============================================================================

def _frame_ucx(mesh_name: str) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    return [
        # Gatehouse apron slab (below deck top Z=+0.50)
        (f"UCX_{mesh_name}_01", (-7.55, 0.0, 0.0), (0.90, 8.00, 1.00)),
        # Left outer gatehouse pier (Y in [-4.00..-3.44] -> leaves |Y|<3.44 completely open!)
        (f"UCX_{mesh_name}_02", (-7.38, -3.72, 4.45), (1.20, 0.56, 7.90)),
        # Right outer gatehouse pier (Y in [+3.44..+4.00])
        (f"UCX_{mesh_name}_03", (-7.38, 3.72, 4.45), (1.20, 0.56, 7.90)),
        # Overhead winch arch lintel (Z in [6.15..8.40] -> leaves 5.65m clear headroom!)
        (f"UCX_{mesh_name}_04", (-7.38, 0.0, 7.25), (1.10, 7.00, 2.20)),
        # Far-bank landing sill (below deck top Z=+0.50)
        (f"UCX_{mesh_name}_05", (7.88, 0.0, 0.0), (0.24, 8.00, 1.00)),
        # Far-bank outer bollards (|Y| in [3.54..4.00])
        (f"UCX_{mesh_name}_06", (7.82, -3.74, 1.02), (0.38, 0.44, 1.04)),
        (f"UCX_{mesh_name}_07", (7.82, 3.74, 1.02), (0.38, 0.44, 1.04)),
    ]


def _leaf_ucx(mesh_name: str) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float]]]:
    return [
        (f"UCX_{mesh_name}_01", (7.43, 0.0, -0.08), (14.86, 6.72, 0.86)),
    ]


def _render_composite_drawbridge_icon(
    icon_name: str,
    qa_name: str,
    frame_builder,
    leaf_builder,
    preview_lift_deg: float = 16.0,
) -> None:
    """Assemble Frame + WinchDrum + slightly-raised Leaf + 2 taut Chains and render hero icon & 3-angle QA."""
    bpy.ops.wm.open_mainfile(filepath=str(sc.toolkit.TEMPLATE_PATH))
    col = sc.toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_drawbridge_materials()

    all_objs: list[bpy.types.Object] = []

    def add_piece(builder, xf: Matrix, texels: float = 0.45) -> None:
        objs = builder(mats, col)
        for o in objs:
            mp.apply_box_uv(o.data, texels, True)
            mp.apply_weighted_normals(o)
            o.matrix_world = xf @ o.matrix_world
            all_objs.append(o)

    # 1. Fixed Gatehouse Frame at origin
    add_piece(frame_builder, Matrix.Identity(4))

    # 2. Winch Drum at (WINCH_X, 0, WINCH_Z)
    add_piece(_build_winch_drum, Matrix.Translation(Vector((WINCH_X, 0.0, WINCH_Z))))

    # 3. Bridge Leaf pivoted at (PIVOT_X, 0, PIVOT_Z), lifted upward by preview_lift_deg
    # Note: In Blender right-handed coords, NEGATIVE rotation around +Y lifts +X upward toward +Z!
    rot_leaf = Euler((0.0, -math.radians(preview_lift_deg), 0.0), "XYZ").to_matrix().to_4x4()
    xf_leaf = Matrix.Translation(Vector((PIVOT_X, 0.0, PIVOT_Z))) @ rot_leaf
    add_piece(leaf_builder, xf_leaf)

    # 4. Left & Right Taut Iron Chains from winch pulley to rotated leaf chain anchor
    rad = math.radians(preview_lift_deg)
    anchor_x = PIVOT_X + LEAF_CHAIN_X * math.cos(rad) - LEAF_CHAIN_Z * math.sin(rad)
    anchor_z = PIVOT_Z + LEAF_CHAIN_X * math.sin(rad) + LEAF_CHAIN_Z * math.cos(rad)
    dx = anchor_x - WINCH_X
    dz = anchor_z - WINCH_Z
    chain_len = math.hypot(dx, dz)
    chain_pitch = math.atan2(dz, dx)  # positive lifts +X toward +Z -> Blender Y rot = -chain_pitch
    scale_x = chain_len / CHAIN_BASE_LEN
    for side in (-1.0, 1.0):
        xf_chain = (
            Matrix.Translation(Vector((WINCH_X, side * CHAIN_Y, WINCH_Z)))
            @ Euler((0.0, -chain_pitch, 0.0), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((scale_x, 1.0, 1.0, 1.0))
        )
        add_piece(_build_chain, xf_chain)

    bpy.context.view_layer.update()
    cam_loc, target = sc.auto_camera_for_parts(all_objs, az_deg=38.0, el_deg=24.0, fov_lens=44.0, pad=1.18)
    lights = sc.scaled_lights_for(cam_loc, target)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 44.0
        sc.toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            sc.toolkit._point_at(lo, target)

    sc.SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    sc.ICON_DIR.mkdir(parents=True, exist_ok=True)
    sc.QA_DIR.mkdir(parents=True, exist_ok=True)
    comp = sc.SCRATCH_BLEND_DIR / f"{icon_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    sc.toolkit.cmd_render_icon(comp, sc.ICON_DIR / f"{icon_name}_256.png", sc.ICON_DIR / f"{icon_name}_512.png")
    mp.render_qa_sheet(comp, sc.QA_DIR / f"QA_{qa_name}.png", cam_loc, target, cam_lens=44.0)
    print(f"[DRAWBRIDGE COMPOSITE OK] {icon_name} + QA_{qa_name}.png")


def main() -> int:
    # Ensure our custom material wrapper is used inside export_shop_mesh
    orig_ensure = sc.ensure_shop_materials
    sc.ensure_shop_materials = _ensure_drawbridge_materials
    try:
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_Wood_Frame", _build_wood_frame,
            _frame_ucx("SM_FF_Drawbridge_Wood_Frame"),
            tri_budget=12000,
        )
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_Wood_Leaf", _build_wood_leaf,
            _leaf_ucx("SM_FF_Drawbridge_Wood_Leaf"),
            tri_budget=8000,
        )
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_Stone_Frame", _build_stone_frame,
            _frame_ucx("SM_FF_Drawbridge_Stone_Frame"),
            tri_budget=12000,
        )
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_Stone_Leaf", _build_stone_leaf,
            _leaf_ucx("SM_FF_Drawbridge_Stone_Leaf"),
            tri_budget=8000,
        )
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_WinchDrum", _build_winch_drum,
            [],
            tri_budget=3000,
        )
        sc.export_shop_mesh(
            WAVE, "SM_FF_Drawbridge_Chain", _build_chain,
            [],
            tri_budget=3000,
        )

        # Render hero assembled icons & 3-angle QA strips (9 deg hover shows active drawbridge + cohesive silhouette)
        _render_composite_drawbridge_icon(
            "T_Icon_WoodDrawbridge", "Drawbridge_Wood",
            _build_wood_frame, _build_wood_leaf, preview_lift_deg=9.0,
        )
        _render_composite_drawbridge_icon(
            "T_Icon_StoneDrawbridge", "Drawbridge_Stone",
            _build_stone_frame, _build_stone_leaf, preview_lift_deg=9.0,
        )
    finally:
        sc.ensure_shop_materials = orig_ensure
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
