#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 1 The Spire of Ascension — Phase 1
(SM_FF_SpireOfAscension_Phase1), replacing vanilla Space Elevator (Build_SpaceElevator_C).

Verified Coordinate Transform (MainMesh rot=(0,0,0), loc=(0,0,0)):
  - UE MeshLocal -> Blender = (+ux/100, -uy/100, +uz/100)
  - 6 Conveyor Inputs (Blender m):
      * North Gatehouse bays: X = 12.0, 15.0, 18.0, Y = +20.00, Z = 1.00m
      * South Gatehouse bays: X = 12.0, 15.0, 18.0, Y = -20.00, Z = 1.00m
  - Front Ladders: (+22.35, +-12.80, 0..5.8m)
  - All 15 Leg Sockets (Foot_01..foot_15) placed with stone anchor plinths & buttresses.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_spire_phase1.py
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

REF_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "SpaceElevator"
    / "Mesh"
    / "SpaceElevator.glb"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_SpireOfAscension_Phase1.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_SpireOfAscension_Phase1.fbx"
ICON_256 = ICON_DIR / "T_Icon_SpireOfAscension_Phase1_256.png"
ICON_512 = ICON_DIR / "T_Icon_SpireOfAscension_Phase1_512.png"

SPIRE_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (25.632, 0.0, 1.00)),
    ("Foot_02", (20.00, -7.75, 1.00)),
    ("Foot_03", (10.00, -7.75, 1.00)),
    ("Foot_04", (20.00, 7.75, 1.00)),
    ("Foot_05", (10.00, 7.75, 1.00)),
    ("Foot_06", (1.75, 12.50, 1.00)),
    ("foot_07", (-3.25, 21.20, 1.00)),
    ("foot_08", (-12.93, 22.39, 1.00)),
    ("foot_09", (-11.80, 4.75, 1.00)),
    ("foot_10", (-16.816, 13.364, 1.00)),
    ("foot_11", (-11.80, -4.75, 1.00)),
    ("foot_12", (-16.75, -13.40, 1.00)),
    ("foot_13", (-12.913, -22.393, 1.00)),
    ("foot_14", (-3.25, -21.20, 1.00)),
    ("foot_15", (1.75, -12.55, 1.00)),
]


def _add_conveyor_gatehouse(
    sign_y: float,
    mat_stone: bpy.types.Material,
    mat_brick: bpy.types.Material,
    mat_oak: bpy.types.Material,
    mat_planks: bpy.types.Material,
    mat_iron: bpy.types.Material,
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Build 3-bay masonry intake gatehouse cleanly straddling X=12,15,18 at Y=+-20.0m, Z=1.0m."""
    label = "North" if sign_y > 0 else "South"
    cy = sign_y * 17.60
    face_y = sign_y * 20.00
    # Lower continuous sill (Z = 0.0..0.42m, safely under belt height Z = 0.55..1.2m)
    parts.append(mp.create_part(f"GateSill_{label}", mp.bm_box((15.0, cy, 0.21), (10.64, 5.56, 0.42)), mat_stone, col, 0.03))
    # 4 vertical stone piers separating the 3 belt channels (stop cleanly under GateLintel at Z=2.42m to avoid coplanar overlap!)
    for idx, px in enumerate((10.25, 13.50, 16.50, 19.75)):
        parts.append(mp.create_part(f"GatePier_{label}_{idx}", mp.bm_box((px, cy, 1.42), (1.06, 5.18, 2.04)), mat_stone, col, 0.03))
    # Iron port collars & copper keystone blocks at outer intake mouths (Y = +-20.00m)
    mat_copper = bpy.data.materials.get("M_FF_Copper") or mat_iron
    for idx, bx in enumerate((12.0, 15.0, 18.0)):
        parts.append(mp.create_part(f"GateCollarTop_{label}_{idx}", mp.bm_box((bx, face_y, 2.26), (2.25, 0.62, 0.26)), mat_iron, col, 0.015, True, 1))
        parts.append(mp.create_part(f"GateKeystone_{label}_{idx}", mp.bm_box((bx, face_y + sign_y * 0.14, 2.38), (0.48, 0.34, 0.30)), mat_copper, col, 0.012, True, 1))
        parts.append(mp.create_part(f"GateChuteWallL_{label}_{idx}", mp.bm_box((bx - 0.98, face_y - sign_y * 0.65, 1.32), (0.18, 1.65, 1.75)), mat_iron, col, 0.01, True, 1))
        parts.append(mp.create_part(f"GateChuteWallR_{label}_{idx}", mp.bm_box((bx + 0.98, face_y - sign_y * 0.65, 1.32), (0.18, 1.65, 1.75)), mat_iron, col, 0.01, True, 1))
        mp.add_port_void_plane(
            parts,
            f"GatePortVoid_{label}_{idx}",
            (bx, face_y - sign_y * 1.15, 1.28),
            1.78,
            1.66,
            "+Y" if sign_y > 0 else "-Y",
            col,
            thickness=0.08,
        )
    # Upper masonry entablature, chamfered gables & crenellated gatehouse top (Z = 2.38..7.85m)
    parts.append(mp.create_part(f"GateLintel_{label}", mp.bm_box((15.0, cy, 4.00), (10.68, 5.42, 3.24)), mat_brick, col, 0.03, True, 1))
    parts.append(mp.create_part(f"GateCornice_{label}", mp.bm_box((15.0, cy, 5.70), (11.10, 5.72, 0.34)), mat_stone, col, 0.025, True, 1))
    for end_y in (cy - 2.48, cy + 2.48):
        parts.append(mp.create_part(f"GateGable_{label}_{end_y:.1f}", mp.bm_frustum(5.68, 7.80, 4.92, 0.14, 0.18, 0.12, cx=15.0, cy=end_y), mat_planks, col, 0.02, True, 1))
    # Timber gatehouse gable canopy roof over the parapet (Z = 5.56..7.88m; ridge along Y)
    for sx, ang in ((-1.0, -26.0), (1.0, 26.0)):
        parts.append(mp.create_part(f"GateRoof_{label}_{sx}", mp.bm_box((15.0 + sx * 2.55, cy, 6.70), (5.50, 5.60, 0.18), (0.0, ang, 0.0)), mat_planks, col, 0.02, True, 1))
    mp.add_gable_roof_details(parts, f"GateRoofDetail_{label}", (15.0, cy), 5.56, 7.88, 10.04, 5.60, "Y", mat_oak, mat_iron, col, n_rafters=3, beam_t=0.18)


def _bm_stair_wedge(y0: float, y1: float) -> bmesh.types.BMesh:
    """Convex stair wedge spanning X=[18.65..21.85], sloping Z=5.30 (rear) -> 3.15 (nose) below sloped ladder corridor."""
    bm = bmesh.new()
    verts = [
        bm.verts.new((18.65, y0, 0.0)),
        bm.verts.new((21.85, y0, 0.0)),
        bm.verts.new((21.85, y1, 0.0)),
        bm.verts.new((18.65, y1, 0.0)),
        bm.verts.new((18.65, y0, 5.30)),
        bm.verts.new((21.85, y0, 3.15)),
        bm.verts.new((21.85, y1, 3.15)),
        bm.verts.new((18.65, y1, 5.30)),
    ]
    faces = [
        (0, 3, 2, 1),  # bottom (-Z)
        (4, 5, 6, 7),  # sloped stair top (+Z)
        (0, 1, 5, 4),  # side y0
        (3, 7, 6, 2),  # side y1
        (0, 4, 7, 3),  # back (X=18.65)
        (1, 2, 6, 5),  # front nose (X=21.85)
    ]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_spire_base_ucx(mesh_name: str) -> list[tuple[str, bmesh.types.BMesh]]:
    """Shared 28 convex hulls sealing the R=19.55m citadel deck, both 3-bay conveyor
    gatehouses (without blocking conveyor snaps or GatePortVoid), sloped entry stair
    wedges (clearing sloped ladders at X=21.00, Y=+-12.80), and all 9 outer leg anchor spurs."""
    hulls: list[tuple[str, bmesh.types.BMesh]] = [
        (f"UCX_{mesh_name}_CitadelBase", mp.bm_cylinder((0.0, 0.0, 3.09), 19.55, 6.18, 16, "Z")),
        (f"UCX_{mesh_name}_EntryStairN", _bm_stair_wedge(11.40, 14.20)),
        (f"UCX_{mesh_name}_EntryStairS", _bm_stair_wedge(-14.20, -11.40)),
    ]

    for sign_y, tag in ((1.0, "N"), (-1.0, "S")):
        cy = sign_y * 17.60
        hulls.extend([
            (f"UCX_{mesh_name}_Gate{tag}Sill", mp.bm_box((15.0, cy, 0.21), (10.64, 5.56, 0.42))),
            (f"UCX_{mesh_name}_Gate{tag}Back", mp.bm_box((15.0, sign_y * 16.65, 1.42), (10.64, 3.66, 2.04))),
            (f"UCX_{mesh_name}_Gate{tag}Upper", mp.bm_box((15.0, cy, 4.15), (10.80, 5.56, 3.50))),
            (f"UCX_{mesh_name}_Gate{tag}Roof", mp.bm_frustum(5.70, 7.85, 5.05, 2.80, 0.45, 2.80, cx=15.0, cy=cy)),
        ])
        for idx, px in enumerate((10.25, 13.50, 16.50, 19.75)):
            hulls.append(
                (f"UCX_{mesh_name}_Gate{tag}Pier{idx}", mp.bm_box((px, sign_y * 19.35, 1.42), (1.08, 1.80, 2.04)))
            )

    spur_i = 0
    for _sname, (fx, fy, _fz) in SPIRE_SOCKETS:
        r_foot = math.hypot(fx, fy)
        if r_foot > 19.5:
            ox, oy = fx * ((r_foot + 0.95) / r_foot), fy * ((r_foot + 0.95) / r_foot)
            ix, iy = fx * (18.2 / r_foot), fy * (18.2 / r_foot)
            hulls.append((f"UCX_{mesh_name}_Spur{spur_i}", mp.bm_beam((ox, oy, 0.65), (ix, iy, 2.40), 1.50, 1.35)))
            spur_i += 1

    return hulls


def build_spire_phase1() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(REF_GLB, ref_col)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Massive Citadel Foundation Ring (R = 11.4..19.2m, Z = 0..5.8m) & Seamless 16-Sided Top Parapet Deck (Z = 5.74..6.18m)
    parts.append(mp.create_part("CitadelInnerFloor", mp.bm_cylinder((0.0, 0.0, 2.91), 18.20, 5.82, 24, "Z"), mat_stone, export_col, 0.04, True, 1))
    parts.append(mp.create_part("CitadelRingTopSlab", mp.bm_cylinder((0.0, 0.0, 5.96), 19.35, 0.44, 24, "Z"), mat_stone, export_col, 0.04, True, 1))
    n_seg = 16
    for k in range(n_seg):
        th = 2.0 * math.pi * (k + 0.5) / float(n_seg)
        rc = 15.60
        px, py = rc * math.cos(th), rc * math.sin(th)
        yaw = math.degrees(th)
        parts.append(mp.create_part(f"CitadelRingWall_{k}", mp.bm_box((px, py, 2.86), (6.60, 6.20, 5.72), (0.0, 0.0, yaw)), mat_brick, export_col, 0.04, True, 1))
        # Non-overlapping outer stone merlon blocks along outer rim
        bx, by = 19.35 * math.cos(th), 19.35 * math.sin(th)
        parts.append(mp.create_part(f"CitadelButtress_{k}", mp.bm_box((bx, by, 3.12), (1.75, 1.55, 6.24), (0.0, 0.0, yaw)), mat_stone, export_col, 0.03, True, 1))

    # 2. Outer Anchor Stone Plinths & Buttress Ribs at ALL 15 Leg Sockets
    for idx, (sname, (fx, fy, _fz)) in enumerate(SPIRE_SOCKETS):
        parts.append(mp.create_part(f"SocketPlinth_{sname}", mp.bm_frustum(0.0, 1.15, 1.35, 1.35, 1.05, 1.05, cx=fx, cy=fy), mat_stone, export_col, 0.03, True, 1))
        r_foot = math.hypot(fx, fy)
        if r_foot > 19.5:
            # Radial stone tie rib connecting distant foot anchor smoothly into main citadel ring
            ix, iy = fx * (18.2 / r_foot), fy * (18.2 / r_foot)
            parts.append(mp.create_part(f"SocketSpur_{idx}", mp.bm_beam((fx, fy, 0.65), (ix, iy, 2.40), 1.45, 1.25), mat_stone, export_col, 0.03, True, 1))

    # 3. Twin 3-Bay Stone Intake Gatehouses (North Y=+20.0m, South Y=-20.0m) + Twin Front Stairs (+22.35, +-12.80)
    _add_conveyor_gatehouse(+1.0, mat_stone, mat_brick, mat_oak, mat_planks, mat_iron, export_col, parts)
    _add_conveyor_gatehouse(-1.0, mat_stone, mat_brick, mat_oak, mat_planks, mat_iron, export_col, parts)

    for side_y in (-1.0, 1.0):
        ly = side_y * 12.80
        parts.append(mp.create_part(f"EntryStairBlock_{side_y}", mp.bm_box((20.80, ly, 2.65), (4.20, 2.80, 5.30)), mat_stone, export_col, 0.03, True, 1))
        for sy_rail in (-1.0, 1.0):
            parts.append(mp.create_part(f"SpireLadderRail_{side_y}_{sy_rail}", mp.bm_box((22.35, ly + sy_rail * 0.36, 3.05), (0.14, 0.14, 6.10)), mat_oak, export_col, 0.01, True, 1))
        for r in range(14):
            parts.append(mp.create_part(f"SpireLadderRung_{side_y}_{r}", mp.bm_cylinder((22.35, ly, 0.45 + r * 0.42), 0.045, 0.72, 10, "Y"), mat_oak, export_col, 0.0, False))

    # 4. Timber Construction Scaffolding Ring (R = 16.5m, Z = 6.1..12.8m) & 4 Pulley Derrick Cranes
    scaf_angles_deg = [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]
    for idx, deg in enumerate(scaf_angles_deg):
        th = math.radians(deg)
        c, s = math.cos(th), math.sin(th)
        r_in, r_out = 15.2, 18.2
        z_top = 20.6 if idx % 2 == 1 else 12.8
        for tag, rr in (("In", r_in), ("Out", r_out)):
            parts.append(mp.create_part(
                f"ScafPost_{tag}_{idx}",
                mp.bm_box((rr * c, rr * s, 6.1 + (z_top - 6.1) * 0.5), (0.46, 0.46, z_top - 6.1), (0.0, 0.0, deg)),
                mat_oak,
                export_col,
                0.02,
                True,
                1,
            ))
        # Catwalk timber deck tiers at Z = 9.4m and 12.6m
        for tz in (9.4, 12.6):
            parts.append(mp.create_part(
                f"ScafDeck_{idx}_{tz:.1f}",
                mp.bm_box((16.7 * c, 16.7 * s, tz), (3.40, 2.20, 0.20), (0.0, 0.0, deg)),
                mat_planks,
                export_col,
                0.015,
                True,
                1,
            ))
        # Diagonal Timber Boom Cranes on the 4 corner bays (45, 135, 225, 315)
        if idx % 2 == 1:
            p_pivot = (15.2 * c, 15.2 * s, 14.5)
            p_tip = (9.6 * c, 9.6 * s, 23.4)
            parts.append(mp.create_part(f"CraneMastBrace_{idx}", mp.bm_beam((18.2 * c, 18.2 * s, 19.8), p_tip, 0.22, 0.22), mat_iron, export_col, 0.01, True, 1))
            parts.append(mp.create_part(f"CraneJib_{idx}", mp.bm_beam(p_pivot, p_tip, 0.44, 0.44), mat_oak, export_col, 0.02, True, 1))
            parts.append(mp.create_part(f"CranePulley_{idx}", mp.bm_cylinder(p_tip, 0.42, 0.18, 16, "Z"), mat_copper, export_col, 0.01, True, 1))
            # Suspended wrought-iron rope & cut-stone counterweight bucket
            p_hook = (p_tip[0], p_tip[1], p_tip[2] - 4.2)
            parts.append(mp.create_part(f"CraneRope_{idx}", mp.bm_beam(p_tip, p_hook, 0.10, 0.10), mat_iron, export_col, 0.005, True, 1))
            parts.append(mp.create_part(f"CraneWeight_{idx}", mp.bm_frustum(p_hook[2] - 1.1, p_hook[2], 0.62, 0.62, 0.48, 0.48, cx=p_hook[0], cy=p_hook[1]), mat_stone, export_col, 0.02, True, 1))

    # Horizontal timber walkways linking adjacent scaffold towers at Z = 9.4m
    for idx in range(len(scaf_angles_deg)):
        deg0 = scaf_angles_deg[idx]
        deg1 = scaf_angles_deg[(idx + 1) % len(scaf_angles_deg)]
        th0, th1 = math.radians(deg0), math.radians(deg1)
        p0 = (16.7 * math.cos(th0), 16.7 * math.sin(th0), 9.45)
        p1 = (16.7 * math.cos(th1), 16.7 * math.sin(th1), 9.45)
        parts.append(mp.create_part(f"ScafWalk_{idx}", mp.bm_beam(p0, p1, 1.80, 0.22), mat_planks, export_col, 0.015, True, 1))

    # 5. Central Brick & Stone Altar Pedestal + Giant Iron-Ribbed Summoning Brazier
    parts.append(mp.create_part("CentralAltarStep1", mp.bm_cylinder((0.0, 0.0, 6.70), 7.40, 2.60, 24, "Z", radius2=6.60), mat_stone, export_col, 0.04, True, 1))
    parts.append(mp.create_part("CentralAltarStep2", mp.bm_cylinder((0.0, 0.0, 9.75), 5.80, 3.60, 24, "Z", radius2=4.90), mat_brick, export_col, 0.04, True, 1))
    parts.append(mp.create_part("CentralAltarCap", mp.bm_cylinder((0.0, 0.0, 11.75), 5.30, 0.60, 24, "Z"), mat_stone, export_col, 0.03, True, 1))
    # Colossal Wrought-Iron Summoning Brazier Bowl (Z = 12.0..17.4m)
    parts.append(mp.create_part("MainBrazierBowl", mp.bm_cylinder((0.0, 0.0, 14.20), 3.40, 4.40, 24, "Z", radius2=5.40), mat_iron, export_col, 0.03, True, 1))
    parts.append(mp.create_part("MainBrazierRim", mp.bm_tube_ring((0.0, 0.0, 16.45), 5.60, 4.80, 0.55, 24, "Z"), mat_iron, export_col, 0.02, True, 1))
    parts.append(mp.create_part("MainBrazierFire", mp.bm_cylinder((0.0, 0.0, 16.35), 4.65, 1.40, 24, "Z", radius2=2.20), mat_ember, export_col, 0.03, True, 1))
    for k in range(12):
        th = 2.0 * math.pi * k / 12.0
        parts.append(mp.create_part(
            f"MainBrazierRib_{k}",
            mp.bm_box((5.25 * math.cos(th), 5.25 * math.sin(th), 16.65), (0.45, 0.72, 3.60), (0.0, 0.0, math.degrees(th))),
            mat_iron,
            export_col,
            0.02,
        ))

    # 6. Monumental 3-Rib Phase 1 Timber & Copper Ascension Crown Pylons (rising to Z = 36.5m!)
    for idx in range(3):
        th = math.radians(idx * 120.0 + 30.0)
        c, s = math.cos(th), math.sin(th)
        p_base = (10.6 * c, 10.6 * s, 5.80)
        p_mid = (6.8 * c, 6.8 * s, 21.00)
        p_top = (2.8 * c, 2.8 * s, 36.20)
        parts.append(mp.create_part(f"SpirePylonBoot_{idx}", mp.bm_cylinder((10.6 * c, 10.6 * s, 6.75), 1.18, 1.90, 12, "Z", radius2=0.92), mat_iron, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"SpireRibLower_{idx}", mp.bm_beam(p_base, p_mid, 1.35, 1.35), mat_oak, export_col, 0.03, True, 1))
        parts.append(mp.create_part(f"SpireRibUpper_{idx}", mp.bm_beam(p_mid, p_top, 0.98, 0.98), mat_copper, export_col, 0.02, True, 1))
    # Upper Summoning Crown Ring, Arcane Obelisk Core & 8-Rib Containment Cage at Z = 36.5..38.7m
    parts.append(mp.create_part("SpireCrownRing", mp.bm_tube_ring((0.0, 0.0, 36.40), 3.45, 2.35, 0.95, 24, "Z"), mat_copper, export_col, 0.025, True, 1))
    parts.append(mp.create_part("SpireCrownCore", mp.bm_cylinder((0.0, 0.0, 36.60), 1.35, 3.90, 24, "Z", radius2=0.22), mat_ember, export_col, 0.02, True, 1))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        ck, sk = math.cos(th), math.sin(th)
        parts.append(
            mp.create_part(
                f"SpireCageRib_{k}",
                mp.bm_beam((2.85 * ck, 2.85 * sk, 35.95), (1.05 * ck, 1.05 * sk, 38.65), 0.18, 0.18),
                mat_iron,
                export_col,
                0.01,
                True,
                1,
            )
        )
    parts.append(mp.create_part("SpireUpperCrownRing", mp.bm_tube_ring((0.0, 0.0, 38.65), 1.22, 0.92, 0.28, 24, "Z"), mat_copper, export_col, 0.015, True, 1))

    mesh_name = "SM_FF_SpireOfAscension_Phase1"
    phase1_upper_ucx: list[tuple[str, bmesh.types.BMesh]] = [
        (f"UCX_{mesh_name}_AltarStep1", mp.bm_cylinder((0.0, 0.0, 7.10), 7.40, 2.00, 12, "Z", radius2=6.60)),
        (f"UCX_{mesh_name}_AltarStep2", mp.bm_cylinder((0.0, 0.0, 10.05), 5.80, 3.90, 12, "Z", radius2=4.95)),
        (f"UCX_{mesh_name}_BrazierBowl", mp.bm_cylinder((0.0, 0.0, 15.25), 3.60, 6.50, 12, "Z", radius2=5.65)),
        (f"UCX_{mesh_name}_CrownTop", mp.bm_cylinder((0.0, 0.0, 37.30), 3.45, 3.00, 12, "Z", radius2=1.40)),
    ]
    for idx in range(3):
        th = math.radians(idx * 120.0 + 30.0)
        c, s = math.cos(th), math.sin(th)
        phase1_upper_ucx.append(
            (f"UCX_{mesh_name}_PylonLow{idx}", mp.bm_beam((10.6 * c, 10.6 * s, 5.80), (6.8 * c, 6.8 * s, 21.00), 1.40, 1.40))
        )
        phase1_upper_ucx.append(
            (f"UCX_{mesh_name}_PylonHigh{idx}", mp.bm_beam((6.8 * c, 6.8 * s, 21.00), (2.8 * c, 2.8 * s, 36.20), 1.04, 1.04))
        )
    jib_i = 0
    for idx, deg in enumerate(scaf_angles_deg):
        th0 = math.radians(deg)
        th1 = math.radians(scaf_angles_deg[(idx + 1) % len(scaf_angles_deg)])
        c, s = math.cos(th0), math.sin(th0)
        z_top = 20.6 if idx % 2 == 1 else 12.8
        phase1_upper_ucx.append(
            (f"UCX_{mesh_name}_ScafTower{idx}", mp.bm_box((16.7 * c, 16.7 * s, 6.1 + (z_top - 6.1) * 0.5), (3.45, 0.90, z_top - 6.1), (0.0, 0.0, deg)))
        )
        phase1_upper_ucx.append(
            (f"UCX_{mesh_name}_ScafWalk{idx}", mp.bm_beam((16.7 * math.cos(th0), 16.7 * math.sin(th0), 9.45), (16.7 * math.cos(th1), 16.7 * math.sin(th1), 9.45), 1.85, 0.28))
        )
        if idx % 2 == 1:
            phase1_upper_ucx.append(
                (f"UCX_{mesh_name}_CraneJib{jib_i}", mp.bm_beam((15.2 * c, 15.2 * s, 14.5), (9.6 * c, 9.6 * s, 23.4), 0.50, 0.50))
            )
            jib_i += 1
    ucx_bmeshes = build_spire_base_ucx(mesh_name) + phase1_upper_ucx

    lights = [
        ("Studio_Key_Light", Vector((-45.0, -52.0, 55.0)), 95000.0, 26.0),
        ("Studio_Fill_Light", Vector((45.0, -38.0, 34.0)), 42000.0, 30.0),
        ("Studio_Rim_Light", Vector((32.0, 52.0, 48.0)), 54000.0, 26.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((42.0, -48.0, 32.0)),
        target=Vector((1.0, 0.0, 14.5)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=35.0,
        texels_per_meter=0.20,
        sockets=SPIRE_SOCKETS,
        ucx_bmeshes=ucx_bmeshes,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_spire_phase1())
