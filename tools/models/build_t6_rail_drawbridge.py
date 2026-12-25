#!/usr/bin/env python3
"""
Tier 6 Generator — Grand Railway Bascule Drawbridge (16m wide x 24m long).

Exports 4 FBX/Blend meshes + 1 composite icon pair (512/256) + 1 3-angle QA contact sheet:
  assets/blender/tier06/rail_drawbridge/
  assets/exports/tier06/meshes/
    - SM_FF_RailDrawbridge_Frame.fbx
    - SM_FF_RailDrawbridge_Leaf.fbx
    - SM_FF_RailDrawbridge_WinchDrum.fbx
    - SM_FF_RailDrawbridge_Chain.fbx
  assets/exports/tier06/icons/
    - T_Icon_RailDrawbridge_{512,256}.png
  assets/exports/tier06/qa/
    - QA_RailDrawbridge.png

Coordinate Convention (Blender meters -> UE5 cm: ux=+100*bx, uy=-100*by, uz=+100*bz):
  - Footprint: X in [-12.00..+12.00] m (24m span), Y in [-8.00..+8.00] m (16m width),
               Foundation deck Z in [-0.50..+0.50] m (top flush at Z=+0.50m = +50cm).
  - Runed Rail alignment (matches SM_FF_RunedRailTrack / vanilla SM_TrainTrack_02 exactly):
      Track base Z = +0.50m, ballast top Z = +0.96m (Y +-2.82..+-2.18),
      sleeper top Z = +1.18m (width 3.70m), third-rail crown Z = +1.55m (width 0.32m),
      running rail crowns Y = +-0.78m at Z = +1.85m.
  - Clear locomotive portal: |Y| < 4.80 m (9.60 m wide), Z < 11.00 m (10.50 m above track base).
  - Hinge pivot (Actor space): (-10.60, 0.00, +0.20) m.
  - Leaf mesh is exported in leaf-local space with origin (0,0,0) at the hinge pivot,
    extending X_local in [0.00..+22.60] m (far tip at X_world = +12.00 m).
  - Winch drum pivot (Actor space): (-11.00, 0.00, +11.40) m.
  - Chain pulley anchor (Actor space): (-11.00, +-4.15, +11.40) m.
  - Leaf chain clevis (Leaf-local): (+11.80, +-4.15, +3.10) m.
  - Base chain mesh extends along +X from 0.00 to 12.00 m.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_rail_drawbridge.py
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
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "rail_drawbridge"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

PIVOT_X = -10.60
PIVOT_Z = 0.20
WINCH_X = -11.00
WINCH_Z = 11.40
CHAIN_Y = 4.15
LEAF_CHAIN_X = 11.80
LEAF_CHAIN_Z = 3.10
CHAIN_BASE_LEN = 12.00

_BASE_ENSURE_SHOP_MATERIALS = sc.ensure_shop_materials


def _ensure_rail_bridge_materials() -> dict[str, bpy.types.Material]:
    mats = _BASE_ENSURE_SHOP_MATERIALS()
    mats.update(mp.ensure_t4_materials())

    for mat_name, fallback_key in (
        ("M_FF_DressedStoneFoundation", "M_FF_DressedStone"),
        ("M_FF_RivetedIronDeck", "M_FF_WroughtIron"),
        ("M_FF_MithrilSteel", "M_FF_WroughtIron"),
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

    # Preview cyan glow material matching cooked MI_FF_ArcaneCyanGlow
    cyan_name = "MI_FF_ArcaneCyanGlow"
    if cyan_name not in mats:
        existing = bpy.data.materials.get(cyan_name)
        if existing is not None:
            mats[cyan_name] = existing
        else:
            mat = bpy.data.materials.new(name=cyan_name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (0.10, 0.85, 1.0, 1.0)
            em.inputs["Strength"].default_value = 6.0
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            mat.use_fake_user = True
            mats[cyan_name] = mat
    return mats


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.014,
    smooth: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=42.0,
    )


def _bm_extruded_yz_prism(
    x0: float,
    x1: float,
    profile_yz: list[tuple[float, float]],
) -> bmesh.types.BMesh:
    """Creates a clean closed prism extruded along X from x0 to x1 with outward normals."""
    bm = bmesh.new()
    r0 = [bm.verts.new((x0, y, z)) for y, z in profile_yz]
    r1 = [bm.verts.new((x1, y, z)) for y, z in profile_yz]
    m = len(profile_yz)
    for j in range(m):
        jn = (j + 1) % m
        bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_rail_track_segment(
    prefix: str,
    x0: float,
    x1: float,
    z_base: float,
    sleeper_count: int,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Adds a Runed Rail Track segment matching SM_FF_RunedRailTrack (build_t6_railways_img2mesh.py) exactly."""
    cx = 0.5 * (x0 + x1)
    length = x1 - x0
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    mithril = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]

    # 1. Chamfered Ballast Embankment (Z_base + 0.00..0.46, Y +-2.82 -> +-2.18)
    parts.append(_part(
        f"{prefix}_Ballast",
        _bm_extruded_yz_prism(
            x0, x1,
            [(-2.82, z_base), (+2.82, z_base), (+2.18, z_base + 0.46), (-2.18, z_base + 0.46)],
        ),
        stone, col, 0.0, smooth=False,
    ))

    # 2. Aged Oak Cross-Sleepers (Z_base + 0.45..0.68, width 3.70m, length 0.36m)
    for idx in range(sleeper_count):
        sx = x0 + (idx + 0.5) * (length / float(sleeper_count))
        parts.append(_part(f"{prefix}_Tie_{idx}", mp.bm_box((sx, 0.0, z_base + 0.565), (0.36, 3.70, 0.23)), oak, col, 0.008))

    # 3. Central Glowing Arcane Ley-Line Conduit (tapered Y +-0.22 at Z+0.46 -> +-0.16 at Z+1.05)
    parts.append(_part(
        f"{prefix}_ThirdRailBody",
        _bm_extruded_yz_prism(
            x0, x1,
            [(-0.22, z_base + 0.46), (+0.22, z_base + 0.46), (+0.165, z_base + 1.01), (-0.165, z_base + 1.01)],
        ),
        iron, col, 0.0, smooth=False,
    ))
    parts.append(_part(
        f"{prefix}_ThirdRailGlow",
        _bm_extruded_yz_prism(
            x0, x1,
            [(-0.165, z_base + 1.01), (+0.165, z_base + 1.01), (+0.16, z_base + 1.05), (-0.16, z_base + 1.05)],
        ),
        cyan, col, 0.0, smooth=False,
    ))

    # 4. Twin Running Rails at EXACT Vanilla / SM_FF_RunedRailTrack Gauge Y = +-0.78m, crown Z = +1.35m!
    for side_tag, ry in (("L", -0.78), ("R", +0.78)):
        parts.append(_part(
            f"{prefix}_RailFootWeb_{side_tag}",
            _bm_extruded_yz_prism(
                x0, x1,
                [
                    (ry - 0.18, z_base + 0.68),
                    (ry + 0.18, z_base + 0.68),
                    (ry + 0.07, z_base + 0.84),
                    (ry + 0.07, z_base + 1.12),
                    (ry - 0.07, z_base + 1.12),
                    (ry - 0.07, z_base + 0.84),
                ],
            ),
            iron, col, 0.0, smooth=False,
        ))
        parts.append(_part(
            f"{prefix}_RailCrown_{side_tag}",
            _bm_extruded_yz_prism(
                x0, x1,
                [
                    (ry - 0.12, z_base + 1.12),
                    (ry + 0.12, z_base + 1.12),
                    (ry + 0.10, z_base + 1.35),
                    (ry - 0.10, z_base + 1.35),
                ],
            ),
            mithril, col, 0.0, smooth=True,
        ))
        for cy_off in (-0.23, +0.23):
            parts.append(_part(
                f"{prefix}_Clamp_{side_tag}_{cy_off:+.2f}",
                mp.bm_box((cx, ry + cy_off, z_base + 0.71), (length, 0.10, 0.10)),
                brass, col, 0.004,
            ))


def _add_portal_semaphore_lantern(
    prefix: str,
    x: float,
    y: float,
    z: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Monumental railway portal status beacon (sole M_FF_EmberGlow slot on Frame for runtime mode color swap)."""
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]

    parts.append(_part(f"{prefix}_Bracket", mp.bm_box((x - 0.26, y, z + 0.26), (0.58, 0.18, 0.16)), iron, col, 0.01))
    parts.append(_part(f"{prefix}_Backplate", mp.bm_box((x - 0.52, y, z + 0.08), (0.10, 0.44, 0.72)), iron, col, 0.01))
    parts.append(_part(f"{prefix}_Hood", mp.bm_cylinder((x, y, z + 0.28), 0.32, 0.26, 8, "Z", radius2=0.09), brass, col, 0.0))
    parts.append(_part(f"{prefix}_Base", mp.bm_cylinder((x, y, z - 0.34), 0.26, 0.18, 8, "Z", radius2=0.10), iron, col, 0.0))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        rx = x + 0.26 * math.cos(ang)
        ry = y + 0.26 * math.sin(ang)
        parts.append(_part(f"{prefix}_Rib{k}", mp.bm_box((rx, ry, z - 0.03), (0.04, 0.04, 0.56)), iron, col, 0.0))
    # Mode beacon crystal (SOLE M_FF_EmberGlow user on SM_FF_RailDrawbridge_Frame!)
    parts.append(_part(f"{prefix}_Glow", mp.bm_cylinder((x, y, z - 0.03), 0.21, 0.48, 10, "Z", radius2=0.19), ember, col, 0.0))


def _build_frame(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    parts: list[bpy.types.Object] = []
    stone_f = mats["M_FF_DressedStoneFoundation"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    deck_iron = mats["M_FF_RivetedIronDeck"]
    brass = mats["M_FF_Brass"]
    oak = mats["M_FF_WarmOak"]

    # 1. Main Approach Masonry Bastion (X = -12.00..-10.55 m, Y = -8.00..+8.00 m, Z = -0.50..+0.50 m)
    parts.append(_part("Approach_Slab", mp.bm_box((-11.28, 0.0, 0.0), (1.44, 16.00, 1.00)), stone_f, col, 0.02))
    # Stepped sub-pier foundation skirts dropping cleanly on each side
    for sy in (-1.0, +1.0):
        tag = "L" if sy < 0 else "R"
        parts.append(_part(f"Bastion_Foot_{tag}", mp.bm_box((-10.95, sy * 6.45, -0.05), (2.10, 3.10, 1.10)), stone, col, 0.025))
        # Monumental Dressed-Stone Gothic Lower Portal Tower (Y in [+-5.10..+-7.75], Z = +0.50..+6.40)
        parts.append(_part(f"Tower_Lower_{tag}", mp.bm_box((-11.00, sy * 6.42, 3.45), (1.96, 2.64, 5.90)), stone, col, 0.025))
        # Proud masonry plinth collar & upper capital cornice
        parts.append(_part(f"Tower_Plinth_{tag}", mp.bm_box((-11.00, sy * 6.42, 0.90), (2.20, 2.88, 0.80)), stone_f, col, 0.02))
        parts.append(_part(f"Tower_Cornice_{tag}", mp.bm_box((-11.00, sy * 6.42, 6.45), (2.28, 2.94, 0.42)), stone, col, 0.02))
        # Iron reinforcement strapping bands around stone tower
        for bz in (2.30, 4.40, 6.10):
            parts.append(_part(f"Tower_Band_{tag}_{bz:.1f}", mp.bm_box((-11.00, sy * 6.42, bz), (2.06, 2.74, 0.16)), iron, col, 0.008))

        # Riveted Wrought-Iron Upper Counterweight Gantry Tower (Z = +6.65..+13.45 m)
        for cx_off in (-0.72, +0.72):
            for cy_off in (-0.98, +0.98):
                parts.append(_part(
                    f"Gantry_Col_{tag}_{cx_off:+.1f}_{cy_off:+.1f}",
                    mp.bm_box((-11.00 + cx_off, sy * 6.42 + cy_off, 10.05), (0.34, 0.34, 6.80)),
                    iron, col, 0.01,
                ))
        # Horizontal tie girts & X-bracing bays inside each upper iron tower
        for gz in (8.30, 10.20, 12.10, 13.30):
            parts.append(_part(f"Gantry_GirtX_{tag}_{gz:.1f}", mp.bm_box((-11.00, sy * 6.42, gz), (1.68, 2.20, 0.24)), iron, col, 0.008))
        for z0, z1 in ((6.80, 8.30), (8.30, 10.20), (10.20, 12.10)):
            p_a = (-11.00, sy * 5.44, z0)
            p_b = (-11.00, sy * 7.40, z1)
            p_c = (-11.00, sy * 7.40, z0)
            p_d = (-11.00, sy * 5.44, z1)
            parts.append(_part(f"Gantry_BraceA_{tag}_{z0:.1f}", mp.bm_beam(p_a, p_b, 0.14, 0.14), iron, col, 0.0))
            parts.append(_part(f"Gantry_BraceB_{tag}_{z0:.1f}", mp.bm_beam(p_c, p_d, 0.14, 0.14), iron, col, 0.0))

        # Tower crown cap, brass counterweight gearbox housing & spire finial
        parts.append(_part(f"Tower_Cap_{tag}", mp.bm_box((-11.00, sy * 6.42, 13.62), (2.10, 2.56, 0.42)), deck_iron, col, 0.015))
        parts.append(_part(f"Tower_FinialBase_{tag}", mp.bm_cylinder((-11.00, sy * 6.42, 14.08), 0.36, 0.52, 8, "Z", radius2=0.14), brass, col, 0.0))
        parts.append(_part(f"Tower_FinialTip_{tag}", mp.bm_cylinder((-11.00, sy * 6.42, 14.62), 0.14, 0.62, 8, "Z", radius2=0.02), brass, col, 0.0))

        # Side Maintenance Catwalk Wing along tower flank (X = -12.00..-9.80, Y = +-5.05..+-7.85)
        parts.append(_part(f"Catwalk_Deck_{tag}", mp.bm_box((-10.90, sy * 6.45, 0.52), (2.20, 2.75, 0.08)), oak, col, 0.006))
        parts.append(_part(f"Catwalk_OuterRail_{tag}", mp.bm_box((-10.90, sy * 7.82, 1.55), (2.16, 0.10, 0.12)), iron, col, 0.006))
        for px in (-11.90, -10.90, -9.90):
            parts.append(_part(f"Catwalk_Post_{tag}_{px:.1f}", mp.bm_box((px, sy * 7.82, 1.04), (0.10, 0.10, 1.06)), iron, col, 0.004))

        # Bearing journal pedestals for overhead winch shaft at Z = 11.40 m
        parts.append(_part(f"Winch_Journal_{tag}", mp.bm_box((WINCH_X, sy * 5.25, WINCH_Z), (0.72, 0.56, 0.72)), brass, col, 0.012))

        # Portal Mode Status Semaphore Beacon (SOLE M_FF_EmberGlow user on Frame!)
        _add_portal_semaphore_lantern(f"Semaphore_{tag}", -10.30, sy * 5.05, 6.80, mats, col, parts)

    # 2. Overhead Monumental Riveted Iron Portal Bridge Lintel (Clear soffit Z = +11.10 m! > 7.74 m Freight Tank)
    parts.append(_part("Lintel_BottomChord", mp.bm_box((-11.00, 0.0, 11.24), (1.76, 11.20, 0.28)), iron, col, 0.01))
    parts.append(_part("Lintel_TopChord", mp.bm_box((-11.00, 0.0, 13.06), (1.84, 11.40, 0.32)), iron, col, 0.012))
    # Overhead truss diagonals & vertical posts across Y = -5.2..+5.2
    lintel_ys = [-5.0, -3.33, -1.67, 0.0, 1.67, 3.33, 5.0]
    for i, ly in enumerate(lintel_ys):
        parts.append(_part(f"Lintel_Vert_{i}", mp.bm_box((-11.00, ly, 12.15), (0.30, 0.24, 1.60)), iron, col, 0.008))
        if i + 1 < len(lintel_ys):
            ly2 = lintel_ys[i + 1]
            z_lo, z_hi = (11.35, 12.95) if (i % 2 == 0) else (12.95, 11.35)
            for fx in (-11.68, -10.32):
                parts.append(_part(f"Lintel_Diag_{i}_{fx:.1f}", mp.bm_beam((fx, ly, z_lo), (fx, ly2, z_hi), 0.14, 0.14), iron, col, 0.0))
    # Central Brass Guild Keystone Crest Medallion on overhead arch
    parts.append(_part("Lintel_CrestPlate", mp.bm_box((-10.05, 0.0, 12.15), (0.14, 2.20, 1.15)), brass, col, 0.012))
    parts.append(_part("Lintel_CrestBoss", mp.bm_cylinder((-9.92, 0.0, 12.15), 0.42, 0.16, 12, "X"), iron, col, 0.0))

    # 3. Heavy Forged-Iron Bascule Hinge Knuckles & Brass Axle Pins at (-10.60, Y, +0.20)
    for hy in (-4.15, -1.65, +1.65, +4.15):
        parts.append(_part(f"Hinge_Bracket_{hy:+.2f}", mp.bm_box((PIVOT_X - 0.12, hy, PIVOT_Z), (0.68, 0.56, 0.64)), iron, col, 0.012))
        parts.append(_part(f"Hinge_Pin_{hy:+.2f}", mp.bm_cylinder((PIVOT_X, hy, PIVOT_Z), 0.18, 0.78, 12, "Y"), brass, col, 0.0))

    # 4. Fixed Approach Runed Rail Track Apron (X = -12.00..-10.60 m, Z_base = +0.50 m)
    _add_rail_track_segment("ApproachTrack", -12.00, -10.60, 0.50, 2, mats, col, parts)

    return parts


def _build_leaf(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """
    Moving 22.60m Railway Bascule Leaf in leaf-local space (origin = hinge pivot (-10.60, 0.00, +0.20)).
    Extends X_local in [0.00..+22.60] m so tip reaches X_world = +12.00 m.
    Track base sits at Z_local = +0.30 m (= Z_world +0.50 m).
    """
    parts: list[bpy.types.Object] = []
    iron = mats["M_FF_WroughtIron"]
    deck_iron = mats["M_FF_RivetedIronDeck"]
    brass = mats["M_FF_Brass"]
    oak = mats["M_FF_WarmOak"]

    span = 22.60
    z_deck_top = 0.30  # Z_world = +0.50 m (flush with foundation top)

    # 1. Main Steel Plate Deck & Longitudinal Under-Deck Box Girders (Z_local = -0.35..+0.30)
    parts.append(_part("Leaf_DeckPlate", mp.bm_box((span * 0.5, 0.0, z_deck_top - 0.14), (span, 8.60, 0.28)), deck_iron, col, 0.012))
    for gy in (-4.15, -2.55, -0.78, +0.78, +2.55, +4.15):
        parts.append(_part(f"Leaf_Stringer_{gy:+.2f}", mp.bm_box((span * 0.5, gy, -0.22), (span - 0.16, 0.30, 0.56)), iron, col, 0.01))
    # Transverse floorbeams every 2.26m
    for i in range(11):
        fx = i * 2.26
        if i == 0:
            fx = 0.18
        elif i == 10:
            fx = span - 0.18
        parts.append(_part(f"Leaf_Floorbeam_{i}", mp.bm_box((fx, 0.0, -0.22), (0.28, 8.50, 0.52)), iron, col, 0.008))

    # 2. Integrated Moving Runed Railway Track (X_local = 0.00..+22.60, Z_base = +0.30 m, 30 ties = ~0.75m pitch)
    _add_rail_track_segment("LeafTrack", 0.00, span, z_deck_top, 30, mats, col, parts)

    # 3. Side Timber Inspection Catwalks inside the trusses (clear of +-2.82m ballast toe)
    for sy in (-1.0, +1.0):
        tag = "L" if sy < 0 else "R"
        parts.append(_part(f"Leaf_Walkway_{tag}", mp.bm_box((span * 0.5, sy * 3.36, z_deck_top + 0.10), (span - 0.20, 0.84, 0.14)), oak, col, 0.008))
        parts.append(_part(f"Leaf_Curb_{tag}", mp.bm_box((span * 0.5, sy * 2.88, z_deck_top + 0.24), (span - 0.12, 0.12, 0.24)), iron, col, 0.006))

    # 4. Tapered Riveted Wrought-Iron Warren Truss Side Girders (Y = +-4.15 m, inner clearance 7.70 m > 6.30 m loco!)
    # Upper chord tapers gracefully from Z_local=+3.25m near hinge -> +3.10m at chain anchor (x=11.8) -> +1.85m at far nose
    bay_xs = [0.20, 3.10, 6.00, 8.90, 11.80, 14.50, 17.20, 19.90, 22.40]

    def _top_z(x: float) -> float:
        if x <= 11.80:
            return 3.25 - 0.15 * (x / 11.80)
        t = (x - 11.80) / (22.40 - 11.80)
        return 3.10 - 1.25 * t

    for sy in (-1.0, +1.0):
        tag = "L" if sy < 0 else "R"
        ty = sy * CHAIN_Y
        # Bottom flange chord along deck edge
        parts.append(_part(f"Truss_BotChord_{tag}", mp.bm_box((span * 0.5, ty, z_deck_top + 0.18), (span, 0.42, 0.36)), iron, col, 0.01))

        for i in range(len(bay_xs)):
            x0 = bay_xs[i]
            z0 = _top_z(x0)
            # Vertical truss post + brass rivet gusset plate
            post_h = z0 - (z_deck_top + 0.20)
            parts.append(_part(
                f"Truss_Post_{tag}_{i}",
                mp.bm_box((x0, ty, z_deck_top + 0.20 + post_h * 0.5), (0.28, 0.34, post_h)),
                iron, col, 0.008,
            ))
            parts.append(_part(
                f"Truss_Gusset_{tag}_{i}",
                mp.bm_box((x0, ty, z0 - 0.12), (0.58, 0.40, 0.44)),
                deck_iron, col, 0.006,
            ))
            if i + 1 < len(bay_xs):
                x1 = bay_xs[i + 1]
                z1 = _top_z(x1)
                # Top chord segment
                parts.append(_part(
                    f"Truss_TopChord_{tag}_{i}",
                    mp.bm_beam((x0, ty, z0), (x1, ty, z1), 0.34, 0.36),
                    iron, col, 0.0,
                ))
                # Alternating Warren diagonal strut
                if i % 2 == 0:
                    parts.append(_part(
                        f"Truss_Diag_{tag}_{i}",
                        mp.bm_beam((x0, ty, z_deck_top + 0.25), (x1, ty, z1 - 0.12), 0.22, 0.22),
                        iron, col, 0.0,
                    ))
                else:
                    parts.append(_part(
                        f"Truss_Diag_{tag}_{i}",
                        mp.bm_beam((x0, ty, z0 - 0.12), (x1, ty, z_deck_top + 0.25), 0.22, 0.22),
                        iron, col, 0.0,
                    ))

        # Heavy Brass Lifting Chain Clevis Anchor at exact (LEAF_CHAIN_X=11.80, +-4.15, LEAF_CHAIN_Z=3.10)
        parts.append(_part(f"Chain_ClevisPlate_{tag}", mp.bm_box((LEAF_CHAIN_X, ty, LEAF_CHAIN_Z + 0.14), (0.86, 0.50, 0.56)), brass, col, 0.012))
        parts.append(_part(f"Chain_ClevisPin_{tag}", mp.bm_cylinder((LEAF_CHAIN_X, ty, LEAF_CHAIN_Z + 0.28), 0.15, 0.66, 12, "Y"), iron, col, 0.0))

    # 5. Far Tip Locking Apron Plate & Brass Expansion Teeth (X_local = +22.48 m)
    parts.append(_part("Leaf_TipLockBar", mp.bm_box((span - 0.12, 0.0, z_deck_top - 0.02), (0.24, 8.60, 0.26)), brass, col, 0.01))

    return parts


def _build_winch_drum(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Overhead rotating railway counterweight gear-winch axle (centered at origin)."""
    parts: list[bpy.types.Object] = []
    iron = mats["M_FF_WroughtIron"]
    mithril = mats["M_FF_MithrilSteel"]
    brass = mats["M_FF_Brass"]

    # Main forged steel drive shaft spanning Y = -5.45..+5.45 m
    parts.append(_part("Winch_MainShaft", mp.bm_cylinder((0.0, 0.0, 0.0), 0.24, 10.90, 14, "Y"), mithril, col, 0.0))

    for sy in (-1.0, +1.0):
        tag = "L" if sy < 0 else "R"
        # Ribbed iron chain windlass spool centered at Y = +-CHAIN_Y (+-4.15 m)
        parts.append(_part(f"Winch_Spool_{tag}", mp.bm_cylinder((0.0, sy * CHAIN_Y, 0.0), 0.56, 1.15, 16, "Y"), iron, col, 0.0))
        for fy in (-0.56, +0.56):
            parts.append(_part(f"Winch_Flange_{tag}_{fy:+.2f}", mp.bm_cylinder((0.0, sy * CHAIN_Y + fy, 0.0), 0.84, 0.14, 16, "Y"), brass, col, 0.0))
        # Monumental spoked brass bull gear wheel at Y = +-4.95 m
        gy = sy * 4.92
        parts.append(_part(f"Winch_GearRim_{tag}", mp.bm_tube_ring((0.0, gy, 0.0), 1.12, 0.84, 0.22, 20, "Y"), brass, col, 0.0))
        parts.append(_part(f"Winch_GearHub_{tag}", mp.bm_cylinder((0.0, gy, 0.0), 0.36, 0.28, 12, "Y"), iron, col, 0.0))
        for k in range(6):
            ang = math.radians(k * 60.0)
            p1 = (0.28 * math.cos(ang), gy, 0.28 * math.sin(ang))
            p2 = (0.94 * math.cos(ang), gy, 0.94 * math.sin(ang))
            parts.append(_part(f"Winch_Spoke_{tag}_{k}", mp.bm_beam(p1, p2, 0.10, 0.14), brass, col, 0.0))
        # Gear teeth around rim (12 chunky teeth)
        for k in range(12):
            ang = math.radians(k * 30.0)
            tx = 1.16 * math.cos(ang)
            tz = 1.16 * math.sin(ang)
            parts.append(_part(f"Winch_Tooth_{tag}_{k}", mp.bm_box((tx, gy, tz), (0.14, 0.20, 0.14)), iron, col, 0.0))

    # Central counterweight balance collar
    parts.append(_part("Winch_CenterCollar", mp.bm_cylinder((0.0, 0.0, 0.0), 0.42, 0.90, 14, "Y"), iron, col, 0.0))
    return parts


def _build_chain(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Heavy forged-iron oval railway lifting chain extending along +X from 0.00 to 12.00 m."""
    parts: list[bpy.types.Object] = []
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]

    # 30 heavy forged links along 12.00 m (alternating flat/vertical orientation)
    n_links = 30
    pitch = CHAIN_BASE_LEN / float(n_links)
    for idx in range(n_links):
        lx = (idx + 0.5) * pitch
        vertical = (idx % 2 == 1)
        bm = bmesh.new()
        r_minor = 0.065
        if vertical:
            # Top & bottom bars + front/back pins in XZ plane
            for dz in (-0.12, +0.12):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx, 0.0, dz)) @ Matrix.Diagonal((pitch * 1.12, r_minor * 2.0, r_minor * 1.8, 1.0)))
            for dx in (-pitch * 0.46, +pitch * 0.46):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx + dx, 0.0, 0.0)) @ Matrix.Diagonal((r_minor * 1.9, r_minor * 2.0, 0.30, 1.0)))
        else:
            # Left & right bars + front/back pins in XY plane
            for dy in (-0.12, +0.12):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx, dy, 0.0)) @ Matrix.Diagonal((pitch * 1.12, r_minor * 1.8, r_minor * 2.0, 1.0)))
            for dx in (-pitch * 0.46, +pitch * 0.46):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((lx + dx, 0.0, 0.0)) @ Matrix.Diagonal((r_minor * 1.9, 0.30, r_minor * 2.0, 1.0)))
        parts.append(_part(f"Chain_Link_{idx}", bm, iron, col, 0.0, smooth=False))

    # Brass shackle collars at both ends
    parts.append(_part("Chain_ShackleStart", mp.bm_box((0.18, 0.0, 0.0), (0.36, 0.34, 0.34)), brass, col, 0.01))
    parts.append(_part("Chain_ShackleEnd", mp.bm_box((CHAIN_BASE_LEN - 0.18, 0.0, 0.0), (0.36, 0.34, 0.34)), brass, col, 0.01))
    return parts


def _export_single_mesh(
    mesh_name: str,
    builder_fn,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    budget: int,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_rail_bridge_materials()

    parts = builder_fn(mats, export_col)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{mesh_name}] Pre-export tris={tris} (budget {budget})")
    if tris > budget:
        raise RuntimeError(f"{mesh_name} tri count {tris} exceeds budget {budget}!")

    cam_loc, target = sc.auto_camera_for_parts(parts, az_deg=38.0, el_deg=24.0, fov_lens=44.0, pad=1.22)
    lights = sc.scaled_lights_for(cam_loc, target)

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=44.0,
        texels_per_meter=0.45,
        sockets=[],
        qa_out=None,
    )


def _render_composite_icon_and_qa(preview_pitch_deg: float = 16.0) -> None:
    """Renders assembled Grand Railway Bascule Drawbridge at an iconic raised bascule angle."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_rail_bridge_materials()

    all_objs: list[bpy.types.Object] = []

    def add_piece(builder_fn, xf: Matrix, texels: float = 0.45) -> None:
        objs = builder_fn(mats, export_col)
        for obj in objs:
            mp.apply_box_uv(obj.data, texels, True)
            mp.apply_weighted_normals(obj)
            obj.matrix_world = xf @ obj.matrix_world
            all_objs.append(obj)

    # 1. Fixed Gantry Frame at origin
    add_piece(_build_frame, Matrix.Identity(4))

    # 2. Overhead Winch Drum at (WINCH_X, 0, WINCH_Z)
    add_piece(_build_winch_drum, Matrix.Translation(Vector((WINCH_X, 0.0, WINCH_Z))))

    # 3. Moving Warren-Truss Leaf lifted upward (negative Y rotation lifts +X toward +Z in Blender)
    rad = math.radians(preview_pitch_deg)
    leaf_rot = Euler((0.0, -rad, 0.0), "XYZ").to_matrix().to_4x4()
    add_piece(_build_leaf, Matrix.Translation(Vector((PIVOT_X, 0.0, PIVOT_Z))) @ leaf_rot)

    # 4. Left & Right Taut Lifting Chains from winch pulley -> rotated leaf clevis
    c, s = math.cos(rad), math.sin(rad)
    anchor_x = PIVOT_X + LEAF_CHAIN_X * c - LEAF_CHAIN_Z * s
    anchor_z = PIVOT_Z + LEAF_CHAIN_X * s + LEAF_CHAIN_Z * c
    dx = anchor_x - WINCH_X
    dz = anchor_z - WINCH_Z
    chain_len = math.hypot(dx, dz)
    chain_pitch = math.atan2(dz, dx)
    chain_scale_x = chain_len / CHAIN_BASE_LEN

    for sy in (-1.0, +1.0):
        cxform = (
            Matrix.Translation(Vector((WINCH_X, sy * CHAIN_Y, WINCH_Z)))
            @ Euler((0.0, -chain_pitch, 0.0), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((chain_scale_x, 1.0, 1.0, 1.0))
        )
        add_piece(_build_chain, cxform)

    bpy.context.view_layer.update()
    cam_loc, target = sc.auto_camera_for_parts(all_objs, az_deg=38.0, el_deg=24.0, fov_lens=44.0, pad=1.18)
    lights = sc.scaled_lights_for(cam_loc, target)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 44.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    comp = BLEND_DIR / "T_Icon_RailDrawbridge_Composite.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_RailDrawbridge_256.png", ICON_DIR / "T_Icon_RailDrawbridge_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_RailDrawbridge.png", cam_loc, target, cam_lens=44.0)
    print("[RAIL DRAWBRIDGE COMPOSITE OK] T_Icon_RailDrawbridge + QA_RailDrawbridge.png")


def main() -> None:
    # 1. Fixed Masonry Bastions, Catwalks & Counterweight Gantry Frame
    frame_ucx = [
        ("UCX_SM_FF_RailDrawbridge_Frame_01", (-11.28, 0.0, 0.0), (1.44, 16.00, 1.00)),
        ("UCX_SM_FF_RailDrawbridge_Frame_02", (-11.00, -6.42, 7.00), (2.20, 2.85, 13.00)),
        ("UCX_SM_FF_RailDrawbridge_Frame_03", (-11.00, +6.42, 7.00), (2.20, 2.85, 13.00)),
        ("UCX_SM_FF_RailDrawbridge_Frame_04", (-11.00, 0.0, 12.15), (1.84, 11.40, 2.10)),
    ]
    _export_single_mesh("SM_FF_RailDrawbridge_Frame", _build_frame, frame_ucx, budget=25000)

    # 2. Moving 22.6m Warren-Truss Railway Bascule Leaf (collision driven by C++ UBoxComponent)
    _export_single_mesh("SM_FF_RailDrawbridge_Leaf", _build_leaf, [], budget=25000)

    # 3. Overhead Rotating Counterweight Gear-Winch Drum
    _export_single_mesh("SM_FF_RailDrawbridge_WinchDrum", _build_winch_drum, [], budget=6000)

    # 4. Heavy Forged-Iron Railway Lifting Chain
    _export_single_mesh("SM_FF_RailDrawbridge_Chain", _build_chain, [], budget=4000)

    # 5. Composite 3-angle QA sheet & auto-framed 512/256 icon pair
    _render_composite_icon_and_qa(preview_pitch_deg=6.0)
    print("Grand Railway Bascule Drawbridge generation complete.")


if __name__ == "__main__":
    main()
