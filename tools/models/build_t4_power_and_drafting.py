#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Power Infrastructure & Architect's Drafting Lectern:
  1. SM_FF_AetherCapacitor + SM_FF_AetherCapacitor_Rotor (Build_PowerStorageMk1_C)
       - Octagonal stone pedestal + 4-arch brass gallery + cyan Ley-crystal core
       - PowerConnection: Blender (0.00, +3.215, 11.50) -> UE (0, -321.5, 1150)
       - 4 Foot_01..Foot_04 sockets (capital F!) @ Z=100cm
       - Spinning Rotor submesh attached at (0, 0, 560cm)
  2. SM_FF_PowerTower + SM_FF_PowerTower_Platform (Build_PowerTower_C / Build_PowerTowerPlatform_C)
       - 28.5m gothic wrought-iron & brass lattice pylon w/ 4 stone piers & 4 Socket* sockets
       - PowerConnection @ Z=12.10m, PowerTowerConnection @ Z=27.70m
       - Elevated observation gallery platform (PlatformMesh offset Z=-10cm -> deck @ Z=10.30m)
  3. SM_FF_BrassLightningPylon_Mk3 (Build_PowerPoleMk3_C)
       - Proxy Z=+10cm -> PowerConnection Z=7.00m Actor = 6.90m MeshLocal
       - Underground stone plinth skirt down to Z=-0.60m + 3 Sun-Gold Tesla rings + cyan finial
  4. SM_FF_DraftingLectern (Build_BlueprintDesigner_C TerminalMesh)
       - Mahogany & brass Architect's drafting lectern w/ drafting lamp & blueprint scroll

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t4_power_and_drafting.py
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

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "power"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

CAP_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (0.00, -2.65, 1.00)),
    ("Foot_02", (-2.65, 0.00, 1.00)),
    ("Foot_03", (0.00, +2.65, 1.00)),
    ("Foot_04", (+2.65, 0.00, 1.00)),
]

TOWER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Socket", (+4.336, -4.328, 0.263)),
    ("Socket1", (-4.336, +4.346, 0.196)),
    ("Socket2", (-4.336, -4.341, 0.244)),
    ("Socket0", (+4.336, +4.336, 0.077)),
]

CAP_ROTOR_MOUNT = (0.0, 0.0, 5.60)

POWER_LIGHTS = [
    ("Studio_Key_Light", Vector((28.0, -28.0, 32.0)), 22000.0, 16.0),
    ("Studio_Fill_Light", Vector((-24.0, -18.0, 16.0)), 9500.0, 18.0),
    ("Studio_Rim_Light", Vector((-16.0, 26.0, 26.0)), 12500.0, 15.0),
]

SMALL_LIGHTS = [
    ("Studio_Key_Light", Vector((4.5, -4.8, 5.8)), 950.0, 3.2),
    ("Studio_Fill_Light", Vector((-4.2, -3.2, 3.2)), 440.0, 4.0),
    ("Studio_Rim_Light", Vector((-2.4, 4.4, 4.6)), 580.0, 3.2),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 38.0,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1, smooth=smooth, sharp_angle_deg=sharp_deg)


def _make_capacitor_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    patina = mats["M_FF_PatinaCopper"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Octagonal Dressed-Stone & Basalt Plinth + 4 Foot Anchor Piers
    parts.append(_p("Cap_PlinthBot", mp.bm_cylinder((0.0, 0.0, 0.72), 2.95, 1.44, 8, "Z", radius2=2.72), basalt, col, 0.04))
    parts.append(_p("Cap_PlinthTop", mp.bm_cylinder((0.0, 0.0, 1.56), 2.86, 0.34, 8, "Z", radius2=2.68), stone, col, 0.03))
    for sname, (fx, fy, _fz) in CAP_SOCKETS:
        parts.append(_p(f"Cap_Pier_{sname}", mp.bm_frustum(0.0, 1.85, 0.64, 0.64, 0.50, 0.50, fx, fy), stone, col, 0.02))

    # 2. Central Luminous Arcane Ley-Crystal Core Column + Brass Containment Caps (Z=1.7..9.9m)
    parts.append(_p("Cap_CorePedestal", mp.bm_cylinder((0.0, 0.0, 2.05), 1.38, 0.70, 12, "Z", radius2=1.18), brass, col, 0.02))
    parts.append(_p("Cap_CrystalCol", mp.bm_cylinder((0.0, 0.0, 5.85), 0.78, 7.20, 8, "Z"), cyan, col, 0.02))
    for rz in (3.30, 5.60, 7.90):
        parts.append(_p(f"Cap_CoreBand_{rz:.1f}", mp.bm_tube_ring((0.0, 0.0, rz), 0.96, 0.74, 0.28, 12, "Z"), gold, col, 0.01))

    # 3. Open 4-Arch Riveted Iron & Brass Containment Gallery clear of Rotor (pier axes @ R=2.65m)
    for idx, (_sname, (px, py, _fz)) in enumerate(CAP_SOCKETS):
        th = math.atan2(py, px)
        yaw = math.degrees(th)
        parts.append(_p(f"Cap_ArchCol_{idx}", mp.bm_box((px, py, 5.65), (0.64, 0.64, 7.60), (0.0, 0.0, yaw)), iron, col, 0.02))
        parts.append(_p(f"Cap_ArchRib_{idx}", mp.bm_beam((px, py, 9.20), (1.35 * math.cos(th), 1.35 * math.sin(th), 10.25), 0.52, 0.52), brass, col, 0.02))

    # 4. Domed Patina-Copper Capstone & Arched Brass Conductor Arm to PowerConnection (0.00, +3.215, 11.50)
    parts.append(_p("Cap_CrownDeck", mp.bm_cylinder((0.0, 0.0, 9.75), 2.75, 0.62, 8, "Z", radius2=2.35), stone, col, 0.03))
    parts.append(_p("Cap_DomeBase", mp.bm_cylinder((0.0, 0.0, 10.60), 2.10, 1.20, 12, "Z", radius2=1.25), patina, col, 0.02))
    parts.append(_p("Cap_DomeSpire", mp.bm_cylinder((0.0, 0.0, 11.55), 0.85, 0.95, 8, "Z", radius2=0.14), gold, col, 0.015))
    parts.append(_p("Cap_PowArm", mp.bm_beam((0.0, 1.15, 10.65), (0.0, 3.215, 11.38), 0.34, 0.34), brass, col, 0.015))
    parts.append(_p("Cap_PowPost", mp.bm_cylinder((0.0, 3.215, 11.44), 0.24, 0.36, 10, "Z", radius2=0.16), gold, col, 0.01))
    parts.append(_p("Cap_PowIns", mp.bm_tube_ring((0.0, 3.215, 11.48), 0.36, 0.18, 0.14, 12, "Z"), gold, col, 0.006))
    return parts


def _make_capacitor_rotor_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Centered spinning Brass & Sun-Gold Ley-Flywheel Rotor around (0,0,0) clearing 2.35m piers (R<=2.12m)."""
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Rotor_OuterRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.10, 1.78, 0.38, 20, "Z"), brass, col, 0.0, True, 48.0))
    parts.append(_p("Rotor_InnerRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.48, 1.24, 0.28, 18, "Z"), gold, col, 0.0, True, 48.0))
    for k in range(6):
        th = 2.0 * math.pi * k / 6.0
        c, s = math.cos(th), math.sin(th)
        parts.append(_p(f"Rotor_Vane_{k}", mp.bm_beam((1.22 * c, 1.22 * s, 0.0), (2.06 * c, 2.06 * s, 0.0), 0.20, 0.56), gold, col, 0.01))
        parts.append(_p(f"Rotor_Jewel_{k}", mp.bm_cylinder((2.14 * c, 2.14 * s, 0.0), 0.16, 0.44, 8, "Z"), cyan, col, 0.0))
    return parts


def _make_power_tower_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. 4 Stone & Basalt Corner Lattice Piers on (+-4.34, +-4.34, Z=-0.60..3.0m) -> tapering to crown
    bays = [
        (4.336, 3.00, 1.25),   # ground pier top at Z=3.0m
        (2.85, 11.80, 0.38),   # lower cross-arm bay @ 11.8m
        (1.85, 20.40, 0.32),   # mid lattice bay @ 20.4m
        (1.05, 27.10, 0.28),   # crown platform @ 27.1m
    ]
    for sname, (fx, fy, _fz) in TOWER_SOCKETS:
        parts.append(_p(f"Twr_Foot_{sname}", mp.bm_frustum(-0.60, 3.00, 0.92, 0.92, 0.62, 0.62, fx, fy), stone, col, 0.03))

    signs = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    for b_idx in range(len(bays) - 1):
        r0, z0, w0 = bays[b_idx]
        r1, z1, w1 = bays[b_idx + 1]
        for c_idx, (sx, sy) in enumerate(signs):
            p0 = (sx * r0, sy * r0, z0 - 0.15)
            p1 = (sx * r1, sy * r1, z1 + 0.15)
            parts.append(_p(f"Twr_Leg_{b_idx}_{c_idx}", mp.bm_beam(p0, p1, w0, w0), iron, col, 0.015))
            # Horizontal perimeter ties & X-diagonals
            nx, ny = signs[(c_idx + 1) % 4]
            q0 = (nx * r0, ny * r0, z0 + 0.25)
            q1 = (nx * r1, ny * r1, z1)
            parts.append(_p(f"Twr_Tie_{b_idx}_{c_idx}", mp.bm_beam(p1, q1, 0.26, 0.26), basalt if b_idx == 0 else iron, col, 0.01))
            parts.append(_p(f"Twr_DiagA_{b_idx}_{c_idx}", mp.bm_beam(p0, q1, 0.18, 0.18), brass, col, 0.0))
            parts.append(_p(f"Twr_DiagB_{b_idx}_{c_idx}", mp.bm_beam(q0, p1, 0.18, 0.18), iron, col, 0.0))

    # 2. Lower Grid Tie Crown at Z=12.10m (PowerConnection (0,0,1210))
    parts.append(_p("Twr_LowHub", mp.bm_cylinder((0.0, 0.0, 11.95), 0.95, 0.72, 12, "Z"), brass, col, 0.02))
    parts.append(_p("Twr_LowCrossX", mp.bm_box((0.0, 0.0, 12.10), (7.60, 0.42, 0.36)), iron, col, 0.015))
    parts.append(_p("Twr_LowRing", mp.bm_tube_ring((0.0, 0.0, 12.10), 1.45, 1.08, 0.26, 16, "Z"), gold, col, 0.01))
    for sx in (-3.60, 3.60):
        parts.append(_p(f"Twr_LowCoil_{sx:.1f}", mp.bm_cylinder((sx, 0.0, 12.10), 0.32, 0.88, 10, "Z"), cyan, col, 0.01))

    # 3. High-Tension Sun-Gold & Cyan Crown at Z=27.70m (PowerTowerConnection (0,0,2770))
    parts.append(_p("Twr_CrownDeck", mp.bm_box((0.0, 0.0, 27.15), (2.75, 2.75, 0.48)), stone, col, 0.02))
    parts.append(_p("Twr_CrownArm", mp.bm_box((0.0, 0.0, 27.70), (6.40, 0.56, 0.46)), brass, col, 0.02))
    parts.append(_p("Twr_CrownOrb", mp.bm_cylinder((0.0, 0.0, 27.75), 0.62, 1.15, 12, "Z"), cyan, col, 0.02))
    parts.append(_p("Twr_CrownHalo", mp.bm_tube_ring((0.0, 0.0, 27.70), 2.15, 1.85, 0.22, 18, "Z"), gold, col, 0.01))
    parts.append(_p("Twr_Finial", mp.bm_cylinder((0.0, 0.0, 29.10), 0.28, 1.85, 8, "Z", radius2=0.04), gold, col, 0.01))
    return parts


def _make_power_tower_platform_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Elevated Stone & Oak Observation Platform for Build_PowerTowerPlatform_C (PlatformMesh offset Z=-10cm)."""
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Open 4-wing deck around central 3.1m x 3.1m lattice tower shaft at Z=10.30m (Actor Z=10.20m)
    deck_z = 10.30
    strips = [
        ("Plat_DeckN", (0.0, 2.85, deck_z), (8.40, 2.70, 0.36)),
        ("Plat_DeckS", (0.0, -2.85, deck_z), (8.40, 2.70, 0.36)),
        ("Plat_DeckW", (-2.85, 0.0, deck_z), (2.70, 3.00, 0.36)),
        ("Plat_DeckE", (+2.85, 0.0, deck_z), (2.70, 3.00, 0.36)),
    ]
    for dname, loc, sz in strips:
        parts.append(_p(dname, mp.bm_box(loc, sz), oak, col, 0.02))
        parts.append(_p(dname + "_Trim", mp.bm_box((loc[0], loc[1], deck_z - 0.24), (sz[0] + 0.12, sz[1] + 0.12, 0.22)), stone, col, 0.02))

    # Diagonal support brackets tying deck back cleanly to tower pier bays at Z=6.8m
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"Plat_Bracket_{sx}_{sy}", mp.bm_beam((sx * 2.55, sy * 2.55, 6.80), (sx * 3.85, sy * 3.85, deck_z - 0.25), 0.32, 0.32), iron, col, 0.01))

    # Brass perimeter guardrails (leaving (-4.0, 0.0) ladder landing open!)
    rail_segments = [
        ((0.0, 4.10, deck_z + 0.72), (8.30, 0.12, 0.95)),
        ((0.0, -4.10, deck_z + 0.72), (8.30, 0.12, 0.95)),
        ((4.10, 0.0, deck_z + 0.72), (0.12, 8.30, 0.95)),
        ((-4.10, 2.45, deck_z + 0.72), (0.12, 3.40, 0.95)),
        ((-4.10, -2.45, deck_z + 0.72), (0.12, 3.40, 0.95)),
    ]
    for idx, (loc, sz) in enumerate(rail_segments):
        parts.append(_p(f"Plat_Rail_{idx}", mp.bm_box(loc, sz), brass, col, 0.015))
    return parts


def _make_pylon_mk3_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Brass Lightning Pylon Mk.3 (PoleMeshProxy loc=(0,0,+10cm) -> Actor PowerConnection Z=700cm == Mesh Z=6.90m)."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # Underground skirt Z=-0.60..0.30m + fluted dark-basalt pedestal
    parts.append(_p("Pylon_Skirt", mp.bm_cylinder((0.0, 0.0, -0.15), 0.62, 0.90, 8, "Z", radius2=0.52), stone, col, 0.02))
    parts.append(_p("Pylon_Plinth", mp.bm_cylinder((0.0, 0.0, 0.72), 0.50, 0.88, 8, "Z", radius2=0.38), basalt, col, 0.02))
    parts.append(_p("Pylon_LowerCollar", mp.bm_tube_ring((0.0, 0.0, 1.20), 0.44, 0.24, 0.18, 12, "Z"), iron, col, 0.01))

    # Tapered riveted iron & brass lightning mast (Z = 1.15 .. 6.75 m)
    parts.append(_p("Pylon_MastLower", mp.bm_cylinder((0.0, 0.0, 2.85), 0.26, 3.40, 10, "Z", radius2=0.18), iron, col, 0.01))
    parts.append(_p("Pylon_MastUpper", mp.bm_cylinder((0.0, 0.0, 5.55), 0.18, 2.30, 10, "Z", radius2=0.11), brass, col, 0.01))

    # Three stepped Sun-Gold Tesla coil insulator rings + radial brass spokes + glowing cyan orb right at Z=6.90m
    for idx, (rz, r_out) in enumerate(((5.35, 0.52), (5.88, 0.42), (6.38, 0.32))):
        parts.append(_p(f"Pylon_TeslaRing_{idx}", mp.bm_tube_ring((0.0, 0.0, rz), r_out, r_out - 0.10, 0.10, 16, "Z"), gold, col, 0.008))
        for k in range(3):
            th = math.radians(idx * 30.0 + k * 120.0)
            parts.append(_p(f"Pylon_Spoke_{idx}_{k}", mp.bm_beam((0.04 * math.cos(th), 0.04 * math.sin(th), rz), ((r_out - 0.04) * math.cos(th), (r_out - 0.04) * math.sin(th), rz), 0.05, 0.05), brass, col, 0.0))
    parts.append(_p("Pylon_OrbCradle", mp.bm_cylinder((0.0, 0.0, 6.70), 0.22, 0.18, 10, "Z"), brass, col, 0.01))
    parts.append(_p("Pylon_FinialOrb", mp.bm_cylinder((0.0, 0.0, 6.92), 0.18, 0.34, 10, "Z"), cyan, col, 0.02))
    return parts


def _make_drafting_lectern_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Ornate Mahogany & Brass Architect's Drafting Lectern replacing Blueprint Designer TerminalMesh."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("Lectern_Base", mp.bm_box((0.0, 0.0, 0.12), (1.36, 0.96, 0.24)), stone, col, 0.02))
    parts.append(_p("Lectern_Cabinet", mp.bm_box((0.0, 0.0, 0.68), (1.16, 0.78, 0.92)), mahog, col, 0.025))
    parts.append(_p("Lectern_TopSlope", mp.bm_box((0.0, 0.0, 1.18), (1.38, 0.92, 0.14), (-14.0, 0.0, 0.0)), basalt, col, 0.015))
    parts.append(_p("Lectern_TrimFront", mp.bm_box((0.0, -0.44, 1.07), (1.40, 0.07, 0.10), (-14.0, 0.0, 0.0)), brass, col, 0.01))
    parts.append(_p("Lectern_Scroll", mp.bm_cylinder((0.0, 0.06, 1.32), 0.075, 0.84, 12, "X"), oak, col, 0.01))
    for sx in (-0.44, +0.44):
        parts.append(_p(f"Lectern_ScrollCap_{sx:.2f}", mp.bm_cylinder((sx, 0.06, 1.32), 0.092, 0.06, 10, "X"), gold, col, 0.008))

    # Glowing drafting crystal desk lamp with conical brass shade + compass instrument
    parts.append(_p("Lectern_LampArm", mp.bm_beam((-0.46, 0.24, 1.22), (-0.42, 0.10, 1.62), 0.05, 0.05), brass, col, 0.008))
    parts.append(_p("Lectern_LampOrb", mp.bm_cylinder((-0.42, 0.10, 1.54), 0.085, 0.14, 10, "Z"), cyan, col, 0.01))
    parts.append(_p("Lectern_LampShade", mp.bm_cylinder((-0.42, 0.10, 1.64), 0.15, 0.10, 10, "Z", radius2=0.05), brass, col, 0.008))
    parts.append(_p("Lectern_Compass", mp.bm_box((0.36, -0.14, 1.26), (0.18, 0.24, 0.03), (-14.0, 0.0, 24.0)), gold, col, 0.005))
    return parts


def _export_asset(
    name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    icon_name: str | None = None,
    qa_out: Path | None = None,
    texels: float = 0.34,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    parts = builder(mats, col)
    i256 = (ICON_DIR / f"{icon_name}_256.png") if icon_name else None
    i512 = (ICON_DIR / f"{icon_name}_512.png") if icon_name else None
    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=i256,
        icon_512=i512,
        cam_lens=38.0,
        texels_per_meter=texels,
        sockets=sockets,
        qa_out=qa_out,
    )


def _render_capacitor_composite() -> None:
    cam_loc = Vector((14.0, -14.5, 10.5))
    target = Vector((0.0, 0.0, 5.8))
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_capacitor_parts(mats, col):
        mp.apply_box_uv(o.data, 0.34, True)
        mp.apply_weighted_normals(o)
    for o in _make_capacitor_rotor_parts(mats, col):
        mp.apply_box_uv(o.data, 0.42, True)
        mp.apply_weighted_normals(o)
        o.location = Vector(CAP_ROTOR_MOUNT)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 38.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in POWER_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_AetherCapacitor.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_AetherCapacitor_256.png", ICON_DIR / "T_Icon_AetherCapacitor_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_AetherCapacitor.png", cam_loc, target, cam_lens=38.0)


def main() -> int:
    # 1. Aether Capacitor + Spinning Rotor
    _export_asset(
        "SM_FF_AetherCapacitor",
        _make_capacitor_parts,
        [("UCX_SM_FF_AetherCapacitor_01", (0.0, 0.0, 5.80), (5.60, 5.60, 11.60))],
        Vector((14.0, -14.5, 10.5)),
        Vector((0.0, 0.0, 5.8)),
        POWER_LIGHTS,
        sockets=CAP_SOCKETS,
    )
    _export_asset(
        "SM_FF_AetherCapacitor_Rotor",
        _make_capacitor_rotor_parts,
        [],
        Vector((6.0, -6.0, 3.0)),
        Vector((0.0, 0.0, 0.0)),
        POWER_LIGHTS,
        texels=0.45,
    )
    _render_capacitor_composite()

    # 2. Power Tower + Power Tower Platform
    _export_asset(
        "SM_FF_PowerTower",
        _make_power_tower_parts,
        [("UCX_SM_FF_PowerTower_01", (0.0, 0.0, 12.0), (5.60, 5.60, 24.0))],
        Vector((28.0, -30.0, 22.0)),
        Vector((0.0, 0.0, 13.0)),
        POWER_LIGHTS,
        sockets=TOWER_SOCKETS,
        icon_name="T_Icon_PowerTower",
        qa_out=QA_DIR / "QA_SM_FF_PowerTower.png",
        texels=0.25,
    )
    _export_asset(
        "SM_FF_PowerTower_Platform",
        _make_power_tower_platform_parts,
        [
            ("UCX_SM_FF_PowerTower_Platform_N", (0.0, 2.85, 10.30), (8.40, 2.70, 0.45)),
            ("UCX_SM_FF_PowerTower_Platform_S", (0.0, -2.85, 10.30), (8.40, 2.70, 0.45)),
            ("UCX_SM_FF_PowerTower_Platform_W", (-2.85, 0.0, 10.30), (2.70, 3.00, 0.45)),
            ("UCX_SM_FF_PowerTower_Platform_E", (+2.85, 0.0, 10.30), (2.70, 3.00, 0.45)),
        ],
        Vector((14.0, -15.0, 13.5)),
        Vector((0.0, 0.0, 9.2)),
        POWER_LIGHTS,
        icon_name="T_Icon_PowerTowerPlatform",
        qa_out=QA_DIR / "QA_SM_FF_PowerTower_Platform.png",
    )

    # 3. Brass Lightning Pylon Mk.3
    _export_asset(
        "SM_FF_BrassLightningPylon_Mk3",
        _make_pylon_mk3_parts,
        [("UCX_SM_FF_BrassLightningPylon_Mk3_01", (0.0, 0.0, 3.30), (0.95, 0.95, 7.60))],
        Vector((7.5, -7.8, 5.8)),
        Vector((0.0, 0.0, 3.4)),
        POWER_LIGHTS,
        icon_name="T_Icon_BrassLightningPylon_Mk3",
        qa_out=QA_DIR / "QA_SM_FF_BrassLightningPylon_Mk3.png",
        texels=0.55,
    )

    # 4. Architect's Drafting Lectern (Blueprint Designer Terminal)
    _export_asset(
        "SM_FF_DraftingLectern",
        _make_drafting_lectern_parts,
        [("UCX_SM_FF_DraftingLectern_01", (0.0, 0.0, 0.72), (1.42, 0.98, 1.44))],
        Vector((2.1, -2.3, 1.9)),
        Vector((0.0, 0.0, 0.8)),
        SMALL_LIGHTS,
        icon_name="T_Icon_DraftingPavilion",
        qa_out=QA_DIR / "QA_SM_FF_DraftingLectern.png",
        texels=0.95,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
