#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 4 Power Infrastructure:
  1. SM_FF_AetherCapacitor + SM_FF_AetherCapacitor_Rotor (Build_PowerStorageMk1_C)
       - Octagonal stone pedestal + gothic arched 4-column gallery + fluted brass crystal containment cage
       - PowerConnection: Blender (0.00, +3.215, 11.50) -> UE (0, -321.5, 1150)
       - 4 Foot_01..Foot_04 sockets (capital F!) @ Z=100cm
       - Spinning Rotor submesh attached at (0, 0, 560cm)
  2. SM_FF_PowerTower + SM_FF_PowerTower_Platform (Build_PowerTower_C / Build_PowerTowerPlatform_C)
       - 29.5m gothic wrought-iron & brass lattice pylon w/ sculpted stone piers, perimeter arches,
         5 cross-braced bays, Y-aligned cross-arms & hanging crystal/brass insulator bells
       - Elevated oak & iron balustrade observation gallery @ Z=19.70m w/ full climbable ladder
         from Z=0.30..20.55m at X=-3.72m matching vanilla SM_PowerTower_Platform_01.glb
  3. SM_FF_BrassLightningPylon_Mk3 (Build_PowerPoleMk3_C)
       - Proxy Z=+10cm -> PowerConnection Z=7.00m Actor = 6.90m MeshLocal
       - Underground stone plinth skirt down to Z=-0.60m + 3 Sun-Gold Tesla rings + cyan finial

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

    # 2. Central Luminous Arcane Ley-Crystal Core + Fluted Brass Cage & Sun-Gold Collar Rings (Z=1.7..9.9m)
    parts.append(_p("Cap_CorePedestal", mp.bm_cylinder((0.0, 0.0, 2.05), 1.42, 0.72, 12, "Z", radius2=1.20), brass, col, 0.02))
    parts.append(_p("Cap_CrystalCol", mp.bm_cylinder((0.0, 0.0, 5.85), 0.72, 7.20, 8, "Z"), cyan, col, 0.02))
    for rz in (2.65, 4.25, 6.95, 8.60):
        parts.append(_p(f"Cap_CoreBand_{rz:.1f}", mp.bm_tube_ring((0.0, 0.0, rz), 0.98, 0.74, 0.24, 12, "Z"), gold, col, 0.01))
    for k in range(6):
        th_c = 2.0 * math.pi * k / 6.0
        parts.append(_p(f"Cap_CageBar_{k}", mp.bm_box((0.88 * math.cos(th_c), 0.88 * math.sin(th_c), 5.85), (0.11, 0.11, 7.20), (0.0, 0.0, math.degrees(th_c))), brass, col, 0.01))

    # 3. Open 4-Arch Riveted Iron & Brass Containment Gallery clear of Rotor (pier axes @ R=2.65m)
    for idx, (_sname, (px, py, _fz)) in enumerate(CAP_SOCKETS):
        th = math.atan2(py, px)
        yaw = math.degrees(th)
        parts.append(_p(f"Cap_ArchCol_{idx}", mp.bm_box((px, py, 5.65), (0.64, 0.64, 7.60), (0.0, 0.0, yaw)), iron, col, 0.02))
        parts.append(_p(f"Cap_ArchColBand_{idx}", mp.bm_box((px, py, 5.60), (0.76, 0.76, 0.34), (0.0, 0.0, yaw)), brass, col, 0.015))
        parts.append(_p(f"Cap_ArchRib_{idx}", mp.bm_beam((px, py, 9.20), (1.35 * math.cos(th), 1.35 * math.sin(th), 10.25), 0.52, 0.52), brass, col, 0.02))
        _, (nx, ny, _nz) = CAP_SOCKETS[(idx + 1) % 4]
        mx, my = (px + nx) * 0.5, (py + ny) * 0.5
        # Gothic perimeter tie arches at base (Z=2.0..3.15) & crown (Z=8.3..9.5), R>=1.88..2.65m (outside Rotor @ Z=5.6)
        parts.append(_p(f"Cap_LowArchA_{idx}", mp.bm_beam((px, py, 2.05), (mx, my, 3.05), 0.24, 0.28), iron, col, 0.012))
        parts.append(_p(f"Cap_LowArchB_{idx}", mp.bm_beam((mx, my, 3.05), (nx, ny, 2.05), 0.24, 0.28), iron, col, 0.012))
        parts.append(_p(f"Cap_TopArchA_{idx}", mp.bm_beam((px, py, 8.20), (mx, my, 9.35), 0.28, 0.30), iron, col, 0.012))
        parts.append(_p(f"Cap_TopArchB_{idx}", mp.bm_beam((mx, my, 9.35), (nx, ny, 8.20), 0.28, 0.30), iron, col, 0.012))

    # 4. Domed Patina-Copper Capstone w/ Standing Seam Ribs & Arched Brass Arm to PowerConnection (0.00, +3.215, 11.50)
    parts.append(_p("Cap_CrownDeck", mp.bm_cylinder((0.0, 0.0, 9.75), 2.82, 0.62, 8, "Z", radius2=2.38), stone, col, 0.03))
    parts.append(_p("Cap_DomeBase", mp.bm_cylinder((0.0, 0.0, 10.60), 2.12, 1.20, 12, "Z", radius2=1.25), patina, col, 0.02))
    for k in range(8):
        th_d = math.radians(k * 45.0)
        cd, sd = math.cos(th_d), math.sin(th_d)
        parts.append(_p(f"Cap_DomeRib_{k}", mp.bm_beam((2.14 * cd, 2.14 * sd, 10.02), (1.26 * cd, 1.26 * sd, 11.20), 0.12, 0.14), brass, col, 0.008))
    parts.append(_p("Cap_DomeRing", mp.bm_tube_ring((0.0, 0.0, 11.22), 1.32, 0.96, 0.20, 12, "Z"), gold, col, 0.01))
    parts.append(_p("Cap_DomeSpire", mp.bm_cylinder((0.0, 0.0, 11.65), 0.85, 0.95, 8, "Z", radius2=0.14), gold, col, 0.015))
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


def _add_bell_insulator(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    hang_dir: float = -1.0,
) -> None:
    """Ornate tiered copper/brass insulator bell enclosing a subtle glowing cyan crystal pin."""
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    x, y, z = loc
    parts.append(_p(f"{prefix}_Cap", mp.bm_cylinder((x, y, z), 0.34, 0.24, 10, "Z"), brass, col, 0.01))
    parts.append(_p(f"{prefix}_BellA", mp.bm_cylinder((x, y, z + hang_dir * 0.24), 0.42, 0.18, 12, "Z"), copper, col, 0.01))
    parts.append(_p(f"{prefix}_BellB", mp.bm_cylinder((x, y, z + hang_dir * 0.48), 0.36, 0.16, 12, "Z"), gold, col, 0.01))
    parts.append(_p(f"{prefix}_Core", mp.bm_cylinder((x, y, z + hang_dir * 0.72), 0.18, 0.38, 8, "Z"), cyan, col, 0.0))


def _make_power_tower_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    copper = mats["M_FF_Copper"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. 4 Sculpted Gothic Masonry Corner Piers + Brass Caps + Walk-Under Perimeter Tie Arches
    bays = [
        (4.336, 3.50, 0.46),   # Pier cap top @ Z=3.50m
        (3.35, 8.00, 0.42),    # Bay 1 @ Z=8.00m
        (2.75, 12.10, 0.38),   # Lower power cross-arm bay @ Z=12.10m
        (2.40, 16.00, 0.34),   # Bay 3 @ Z=16.00m
        (2.04, 19.70, 0.30),   # Observation gallery shaft cutout @ Z=19.70m (+-2.18m clear!)
        (1.12, 27.10, 0.26),   # Upper crown deck @ Z=27.10m
    ]
    for sname, (fx, fy, _fz) in TOWER_SOCKETS:
        parts.append(_p(f"Twr_FootBase_{sname}", mp.bm_frustum(-0.60, 0.90, 1.02, 1.02, 0.84, 0.84, fx, fy), stone, col, 0.03))
        parts.append(_p(f"Twr_PierShaft_{sname}", mp.bm_frustum(0.88, 3.45, 0.76, 0.76, 0.52, 0.52, fx, fy), basalt, col, 0.025))
        parts.append(_p(f"Twr_PierCollar_{sname}", mp.bm_box((fx, fy, 3.50), (1.16, 1.16, 0.34)), brass, col, 0.015))

    signs = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    for c_idx, (sx, sy) in enumerate(signs):
        nx, ny = signs[(c_idx + 1) % 4]
        ax0, ay0 = sx * 4.18, sy * 4.18
        ax1, ay1 = nx * 4.18, ny * 4.18
        mx, my = (ax0 + ax1) * 0.5, (ay0 + ay1) * 0.5
        if c_idx == 3:
            # Leave West (-X) ladder climbing lane (Y=[-1.45,+1.45]) completely unobstructed!
            parts.append(_p("Twr_BaseHaunchW_N", mp.bm_beam((-4.18, +4.18, 2.75), (-3.85, +1.55, 4.15), 0.30, 0.34), stone, col, 0.015))
            parts.append(_p("Twr_BaseHaunchW_S", mp.bm_beam((-4.18, -4.18, 2.75), (-3.85, -1.55, 4.15), 0.30, 0.34), stone, col, 0.015))
        else:
            parts.append(_p(f"Twr_BaseArchA_{c_idx}", mp.bm_beam((ax0, ay0, 2.75), (mx, my, 4.05), 0.32, 0.36), stone, col, 0.015))
            parts.append(_p(f"Twr_BaseArchB_{c_idx}", mp.bm_beam((mx, my, 4.05), (ax1, ay1, 2.75), 0.32, 0.36), stone, col, 0.015))
            parts.append(_p(f"Twr_BaseBrace_{c_idx}", mp.bm_beam((ax0, ay0, 3.55), (ax1, ay1, 3.55), 0.24, 0.24), iron, col, 0.01))

    # 2. 5 Proportionate Cross-Braced Gothic Lattice Bays (all 4 faces X-braced + corner collars)
    for b_idx in range(len(bays) - 1):
        r0, z0, w0 = bays[b_idx]
        r1, z1, w1 = bays[b_idx + 1]
        for c_idx, (sx, sy) in enumerate(signs):
            p0 = (sx * r0, sy * r0, z0)
            p1 = (sx * r1, sy * r1, z1)
            parts.append(_p(f"Twr_Leg_{b_idx}_{c_idx}", mp.bm_beam(p0, p1, w0, w0), iron, col, 0.015))
            parts.append(_p(f"Twr_Collar_{b_idx}_{c_idx}", mp.bm_box(p1, (w1 * 1.48, w1 * 1.48, 0.30)), stone if b_idx in (1, 3) else brass, col, 0.012))
            nx, ny = signs[(c_idx + 1) % 4]
            q0 = (nx * r0, ny * r0, z0)
            q1 = (nx * r1, ny * r1, z1)
            parts.append(_p(f"Twr_Tie_{b_idx}_{c_idx}", mp.bm_beam(p1, q1, 0.22, 0.22), iron, col, 0.01))
            parts.append(_p(f"Twr_DiagA_{b_idx}_{c_idx}", mp.bm_beam(p0, q1, 0.14, 0.14), brass, col, 0.008))
            parts.append(_p(f"Twr_DiagB_{b_idx}_{c_idx}", mp.bm_beam(q0, p1, 0.14, 0.14), iron, col, 0.008))

    # 3. Lower Grid Tie Cross-Arm at Z=12.10m aligned along Y (PowerConnection (0,0,1210), keeps X=-3.72 ladder clear!)
    parts.append(_p("Twr_LowHub", mp.bm_cylinder((0.0, 0.0, 12.10), 0.96, 0.72, 12, "Z"), brass, col, 0.02))
    parts.append(_p("Twr_LowArmTop", mp.bm_box((0.0, 0.0, 12.22), (0.48, 7.60, 0.24)), iron, col, 0.015))
    parts.append(_p("Twr_LowArmBot", mp.bm_box((0.0, 0.0, 11.88), (0.36, 6.20, 0.18)), brass, col, 0.012))
    parts.append(_p("Twr_LowRing", mp.bm_tube_ring((0.0, 0.0, 12.10), 1.48, 1.10, 0.24, 16, "Z"), gold, col, 0.01))
    for sy_arm in (-3.40, 3.40):
        parts.append(_p(f"Twr_LowStrut_{sy_arm:.1f}", mp.bm_beam((0.0, sy_arm * 0.55, 10.65), (0.0, sy_arm, 12.05), 0.20, 0.20), iron, col, 0.01))
        _add_bell_insulator(parts, f"Twr_LowBell_{sy_arm:.1f}", (0.0, sy_arm, 11.75), mats, col, hang_dir=-1.0)

    # 4. High-Tension Sweeping Y-Axis Crown at Z=27.1..30.0m (PowerTowerConnection (0,0,2770), wire_locs Y=+-6.10m, Z=24.50m)
    parts.append(_p("Twr_CrownDeck", mp.bm_box((0.0, 0.0, 27.15), (2.75, 2.75, 0.52)), stone, col, 0.025))
    parts.append(_p("Twr_CrownCornice", mp.bm_box((0.0, 0.0, 27.46), (2.92, 2.92, 0.18)), brass, col, 0.015))
    parts.append(_p("Twr_CrownArmMain", mp.bm_box((0.0, 0.0, 27.78), (0.62, 12.80, 0.40)), iron, col, 0.02))
    parts.append(_p("Twr_CrownArmCap", mp.bm_box((0.0, 0.0, 28.04), (0.72, 13.00, 0.16)), gold, col, 0.012))
    for sy_cr in (-1.0, 1.0):
        parts.append(_p(f"Twr_CrownKnee_{sy_cr:.0f}", mp.bm_beam((0.0, sy_cr * 1.15, 24.40), (0.0, sy_cr * 5.20, 27.62), 0.26, 0.26), iron, col, 0.012))
        parts.append(_p(f"Twr_CrownTie_{sy_cr:.0f}", mp.bm_beam((0.0, sy_cr * 2.15, 27.85), (0.0, sy_cr * 4.50, 28.65), 0.16, 0.16), brass, col, 0.008))
        _add_bell_insulator(parts, f"Twr_HiBellIn_{sy_cr:.0f}", (0.0, sy_cr * 3.45, 27.52), mats, col, hang_dir=-1.0)
        # Drop hanger post from outer crossbar (Z=27.60m) down to exact wire_loc (0, +-6.10, 24.50) so wires & zip-lines clear the tower
        dy = sy_cr * 6.10
        parts.append(_p(f"Twr_HiDropCollar_{sy_cr:.0f}", mp.bm_box((0.0, dy, 27.54), (0.44, 0.44, 0.20)), brass, col, 0.01))
        parts.append(_p(f"Twr_HiDropPost_{sy_cr:.0f}", mp.bm_box((0.0, dy, 26.46), (0.28, 0.28, 2.28)), iron, col, 0.012))
        parts.append(_p(f"Twr_HiDropCore_{sy_cr:.0f}", mp.bm_cylinder((0.0, dy, 24.92), 0.11, 0.96, 8, "Z"), iron, col, 0.0))
        _add_bell_insulator(parts, f"Twr_HiBellDrop_{sy_cr:.0f}", (0.0, dy, 25.32), mats, col, hang_dir=-1.0)
        parts.append(_p(f"Twr_HiDropLug_{sy_cr:.0f}", mp.bm_cylinder((0.0, dy, 24.48), 0.12, 0.14, 10, "Z"), brass, col, 0.008))

    parts.append(_p("Twr_CrownOrbBase", mp.bm_cylinder((0.0, 0.0, 28.25), 0.85, 0.36, 12, "Z"), brass, col, 0.015))
    parts.append(_p("Twr_CrownOrb", mp.bm_cylinder((0.0, 0.0, 28.75), 0.56, 0.92, 12, "Z"), cyan, col, 0.015))
    parts.append(_p("Twr_CrownHalo", mp.bm_tube_ring((0.0, 0.0, 28.75), 2.15, 1.85, 0.22, 18, "Z"), gold, col, 0.01))
    parts.append(_p("Twr_Finial", mp.bm_cylinder((0.0, 0.0, 29.75), 0.26, 1.45, 8, "Z", radius2=0.04), copper, col, 0.01))
    return parts


def _make_power_tower_platform_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Elevated Oak, Dressed Stone & Iron Balustrade Observation Gallery @ Z=19.70m w/ Full Climbable Ladder (Z=0.3..20.55m)."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    oak = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Exact Observation Gallery Deck @ Z=19.70m spanning +-4.14m around +-2.18m shaft cutout
    #    with vanilla 2.20m West ladder landing notch (Y in [-1.10, +1.10], X in [-4.14, -3.56])
    deck_z = 19.70
    strips = [
        ("Plat_DeckN", (0.0, +3.16, deck_z), (8.28, 1.96, 0.30)),
        ("Plat_DeckS", (0.0, -3.16, deck_z), (8.28, 1.96, 0.30)),
        ("Plat_DeckWN", (-3.16, +1.64, deck_z), (1.96, 1.08, 0.30)),
        ("Plat_DeckWS", (-3.16, -1.64, deck_z), (1.96, 1.08, 0.30)),
        ("Plat_DeckWIn", (-2.87, 0.00, deck_z), (1.38, 2.20, 0.30)),
        ("Plat_DeckE", (+3.16, 0.0, deck_z), (1.96, 4.36, 0.30)),
    ]
    for dname, loc, sz in strips:
        parts.append(_p(dname, mp.bm_box(loc, sz), oak, col, 0.02))
        trim_xy = (sz[0], sz[1], 0.20) if dname.startswith("Plat_DeckW") else (sz[0] + 0.14, sz[1] + 0.14, 0.20)
        parts.append(_p(dname + "_Trim", mp.bm_box((loc[0], loc[1], deck_z - 0.22), trim_xy), stone, col, 0.02))
        parts.append(_p(dname + "_Fascia", mp.bm_box((loc[0], loc[1], deck_z - 0.36), (sz[0], sz[1], 0.12)), basalt, col, 0.015))

    # Diagonal under-deck wrought-iron corbel fans anchoring outer gallery corners & sides into 4 bolted leg saddles @ tower legs (+-2.27, +-2.27, Z=17.35)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            saddle = (sx * 2.27, sy * 2.27, 17.35)
            parts.append(_p(f"Plat_LegSaddle_{sx}_{sy}", mp.bm_box(saddle, (0.52, 0.52, 0.36)), iron, col, 0.015))
            parts.append(_p(f"Plat_LegSaddleBand_{sx}_{sy}", mp.bm_box((saddle[0], saddle[1], saddle[2] + 0.14), (0.58, 0.58, 0.12)), brass, col, 0.01))
            parts.append(_p(f"Plat_CorbelA_{sx}_{sy}", mp.bm_beam(saddle, (sx * 3.92, sy * 3.92, deck_z - 0.28), 0.26, 0.26), iron, col, 0.015))
            parts.append(_p(f"Plat_CorbelBX_{sx}_{sy}", mp.bm_beam(saddle, (sx * 3.92, sy * 2.27, deck_z - 0.28), 0.20, 0.20), brass, col, 0.01))
            parts.append(_p(f"Plat_CorbelBY_{sx}_{sy}", mp.bm_beam(saddle, (sx * 2.27, sy * 3.92, deck_z - 0.28), 0.20, 0.20), brass, col, 0.01))

    # 2. Full Vertical Climbable Ladder (X=-3.72m, Y=+-0.34m, Z=0.30..20.55m matching SM_PowerTower_Platform_01.glb!)
    lad_x = -3.72
    for sy_r in (-0.34, +0.34):
        parts.append(_p(f"Plat_LadRail_{sy_r:.2f}", mp.bm_box((lad_x, sy_r, 10.42), (0.09, 0.09, 20.25)), iron, col, 0.008))
    n_rungs = 50
    for i in range(n_rungs):
        rz = 0.45 + i * 0.40
        parts.append(_p(f"Plat_LadRung_{i}", mp.bm_cylinder((lad_x, 0.0, rz), 0.032, 0.68, 6, "Y"), brass, col, 0.0, False))
    # Stand-off iron tie struts connecting ladder spine cleanly back into tower horizontal tie beams at matching Z heights
    for tie_z, target_x in ((8.00, -3.35), (12.10, -2.75), (16.00, -2.40)):
        for sy_t in (-0.34, +0.34):
            parts.append(_p(f"Plat_LadStrut_{tie_z:.1f}_{sy_t:.2f}", mp.bm_beam((lad_x + 0.06, sy_t, tie_z), (target_x, sy_t, tie_z), 0.10, 0.10), iron, col, 0.006))

    # 3. True Open Gothic Iron & Brass Balustrade + 4 Corner Brass Lantern Newel Posts (Z=19.85..20.95m)
    #    Open 4.08m center catwalk boarding gates ([-2.04, +2.04]) on North (+Y), South (-Y), and East (+X)
    #    framed by gilded gate newel posts so snapped 4.00m Wooden Walkways & Iron Catwalks join seamlessly!
    post_xy = [
        (-4.04, -4.04), (+4.04, -4.04), (+4.04, +4.04), (-4.04, +4.04),
        (-2.04, -4.04), (+2.04, -4.04),
        (-2.04, +4.04), (+2.04, +4.04),
        (+4.04, -2.04), (+4.04, +2.04),
        (-4.04, -1.10), (-4.04, +1.10), (-3.60, -1.10), (-3.60, +1.10),
    ]
    for idx, (px, py) in enumerate(post_xy):
        is_corner = idx < 4
        parts.append(_p(f"Plat_Newel_{idx}", mp.bm_box((px, py, deck_z + 0.62), (0.22 if is_corner else 0.16, 0.22 if is_corner else 0.16, 1.02)), iron, col, 0.012))
        parts.append(_p(f"Plat_NewelCap_{idx}", mp.bm_box((px, py, deck_z + 1.15), (0.26 if is_corner else 0.20, 0.26 if is_corner else 0.20, 0.10)), gold, col, 0.01))
        if is_corner:
            parts.append(_p(f"Plat_Lantern_{idx}", mp.bm_cylinder((px, py, deck_z + 1.32), 0.12, 0.24, 8, "Z"), ember, col, 0.008))
            parts.append(_p(f"Plat_LanternHat_{idx}", mp.bm_cylinder((px, py, deck_z + 1.48), 0.18, 0.12, 8, "Z", radius2=0.04), brass, col, 0.008))

    # Perimeter handrails + mid-rails + vertical balusters (leaving -X ladder notch & N/S/E 4.08m catwalk gates open!)
    spans = [
        ((-4.04, +4.04), (-2.04, +4.04), 3),   # North West
        ((+2.04, +4.04), (+4.04, +4.04), 3),   # North East
        ((-4.04, -4.04), (-2.04, -4.04), 3),   # South West
        ((+2.04, -4.04), (+4.04, -4.04), 3),   # South East
        ((+4.04, -4.04), (+4.04, -2.04), 3),   # East South
        ((+4.04, +2.04), (+4.04, +4.04), 3),   # East North
        ((-4.04, +1.10), (-4.04, +4.04), 4),   # West North
        ((-4.04, -4.04), (-4.04, -1.10), 4),   # West South
        ((-4.04, +1.10), (-3.60, +1.10), 1),   # Ladder Notch Return N
        ((-4.04, -1.10), (-3.60, -1.10), 1),   # Ladder Notch Return S
    ]
    for s_idx, ((x0, y0), (x1, y1), n_bal) in enumerate(spans):
        parts.append(_p(f"Plat_TopRail_{s_idx}", mp.bm_beam((x0, y0, deck_z + 1.02), (x1, y1, deck_z + 1.02), 0.12, 0.10), brass, col, 0.008))
        parts.append(_p(f"Plat_MidRail_{s_idx}", mp.bm_beam((x0, y0, deck_z + 0.56), (x1, y1, deck_z + 0.56), 0.08, 0.08), iron, col, 0.006))
        for k in range(1, n_bal):
            t = k / float(n_bal)
            bx, by = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
            parts.append(_p(f"Plat_Bal_{s_idx}_{k}", mp.bm_box((bx, by, deck_z + 0.56), (0.07, 0.07, 0.88)), iron, col, 0.006))
    return parts


def _make_pylon_mk3_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Brass Lightning Pylon Mk.3 (PoleMeshProxy loc=(0,0,+10cm) -> real Build_PowerPoleMk3_C Actor PowerConnection Z=885cm == Mesh Z=8.75m, vanilla height 9.88m)."""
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

    # Tall tapered riveted iron & brass lightning mast rising cleanly to Z=8.75m power connection (Actor Z=885cm)
    parts.append(_p("Pylon_MastLower", mp.bm_cylinder((0.0, 0.0, 3.40), 0.28, 4.50, 10, "Z", radius2=0.20), iron, col, 0.01))
    parts.append(_p("Pylon_MidCollar", mp.bm_tube_ring((0.0, 0.0, 3.60), 0.31, 0.21, 0.16, 12, "Z"), brass, col, 0.008))
    parts.append(_p("Pylon_UpperCollar", mp.bm_tube_ring((0.0, 0.0, 5.65), 0.28, 0.17, 0.18, 12, "Z"), gold, col, 0.008))
    parts.append(_p("Pylon_MastUpper", mp.bm_cylinder((0.0, 0.0, 7.09), 0.20, 2.98, 10, "Z", radius2=0.12), brass, col, 0.01))

    # Three stepped Sun-Gold Tesla coil insulator rings + radial brass spokes + glowing cyan orb centered at EXACT Z=8.75m
    for idx, (rz, r_out) in enumerate(((6.95, 0.56), (7.55, 0.46), (8.12, 0.36))):
        parts.append(_p(f"Pylon_TeslaRing_{idx}", mp.bm_tube_ring((0.0, 0.0, rz), r_out, r_out - 0.10, 0.11, 16, "Z"), gold, col, 0.008))
        for k in range(3):
            th = math.radians(idx * 30.0 + k * 120.0)
            parts.append(_p(f"Pylon_Spoke_{idx}_{k}", mp.bm_beam((0.04 * math.cos(th), 0.04 * math.sin(th), rz), ((r_out - 0.04) * math.cos(th), (r_out - 0.04) * math.sin(th), rz), 0.055, 0.055), brass, col, 0.0))
    parts.append(_p("Pylon_OrbCradle", mp.bm_cylinder((0.0, 0.0, 8.50), 0.24, 0.22, 12, "Z"), brass, col, 0.01))
    parts.append(_p("Pylon_FinialOrb", mp.bm_cylinder((0.0, 0.0, 8.75), 0.20, 0.36, 12, "Z"), cyan, col, 0.02))
    parts.append(_p("Pylon_LightningTip", mp.bm_frustum(8.92, 9.28, 0.09, 0.09, 0.02, 0.02), gold, col, 0.006))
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
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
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
        ucx_bmeshes=ucx_bmeshes,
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


def _render_power_tower_platform_composite() -> None:
    """Render composite Build_PowerTowerPlatform icon showing the full Power Tower + Gallery Platform + Ladder."""
    cam_loc = Vector((-27.5, -29.0, 22.5))
    target = Vector((-0.6, 0.0, 14.5))
    comp_lights = [
        ("Studio_Key_Light", Vector((-26.0, -28.0, 32.0)), 22000.0, 16.0),
        ("Studio_Fill_Light", Vector((24.0, -18.0, 16.0)), 9500.0, 18.0),
        ("Studio_Rim_Light", Vector((16.0, 26.0, 26.0)), 12500.0, 15.0),
    ]
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_power_tower_parts(mats, col):
        mp.apply_box_uv(o.data, 0.25, True)
        mp.apply_weighted_normals(o)
    for o in _make_power_tower_platform_parts(mats, col):
        mp.apply_box_uv(o.data, 0.34, True)
        mp.apply_weighted_normals(o)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 38.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in comp_lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_PowerTowerPlatform.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / "T_Icon_PowerTowerPlatform_256.png", ICON_DIR / "T_Icon_PowerTowerPlatform_512.png")
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_PowerTower_Platform.png", cam_loc, target, cam_lens=38.0)


def main() -> int:
    cli_args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    skip_icons = "--skip-icons" in cli_args
    if "--only-platform-icon" in cli_args:
        _render_power_tower_platform_composite()
        return 0
    platform_ucx_boxes = [
        ("UCX_SM_FF_PowerTower_Platform_N", (0.0, +3.16, 19.68), (8.28, 1.96, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_S", (0.0, -3.16, 19.68), (8.28, 1.96, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_WN", (-3.16, +1.64, 19.68), (1.96, 1.08, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_WS", (-3.16, -1.64, 19.68), (1.96, 1.08, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_WIn", (-2.87, 0.00, 19.68), (1.38, 2.20, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_E", (+3.16, 0.0, 19.68), (1.96, 4.36, 0.36)),
        ("UCX_SM_FF_PowerTower_Platform_LadderSpine", (-3.62, 0.0, 9.90), (0.12, 0.68, 19.20)),
        # Solid railing collision hulls matching widened 4.08m N/S/E boarding gates & open West ladder notch
        ("UCX_SM_FF_PowerTower_Platform_RailNW", (-3.04, +4.04, 20.38), (2.14, 0.16, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailNE", (+3.04, +4.04, 20.38), (2.14, 0.16, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailSW", (-3.04, -4.04, 20.38), (2.14, 0.16, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailSE", (+3.04, -4.04, 20.38), (2.14, 0.16, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailES", (+4.04, -3.04, 20.38), (0.16, 2.14, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailEN", (+4.04, +3.04, 20.38), (0.16, 2.14, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailWN", (-4.04, +2.57, 20.38), (0.16, 3.08, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailWS", (-4.04, -2.57, 20.38), (0.16, 3.08, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailNotchN", (-3.82, +1.10, 20.38), (0.58, 0.16, 1.08)),
        ("UCX_SM_FF_PowerTower_Platform_RailNotchS", (-3.82, -1.10, 20.38), (0.58, 0.16, 1.08)),
    ]
    if "--only-pylon-mk3" in cli_args:
        _export_asset(
            "SM_FF_BrassLightningPylon_Mk3",
            _make_pylon_mk3_parts,
            [("UCX_SM_FF_BrassLightningPylon_Mk3_01", (0.0, 0.0, 4.35), (0.95, 0.95, 9.88))],
            Vector((9.2, -9.6, 7.4)),
            Vector((0.0, 0.0, 4.4)),
            POWER_LIGHTS,
            icon_name=None if skip_icons else "T_Icon_BrassLightningPylon_Mk3",
            qa_out=QA_DIR / "QA_SM_FF_BrassLightningPylon_Mk3.png",
            texels=0.55,
        )
        return 0
    if "--only-platform" in cli_args:
        _export_asset(
            "SM_FF_PowerTower_Platform",
            _make_power_tower_platform_parts,
            platform_ucx_boxes,
            Vector((14.5, -16.5, 22.8)),
            Vector((-1.0, 0.0, 14.5)),
            POWER_LIGHTS,
            qa_out=QA_DIR / "QA_SM_FF_PowerTower_Platform.png",
        )
        if not skip_icons:
            _render_power_tower_platform_composite()
        return 0
    # 1. Aether Capacitor + Spinning Rotor
    _export_asset(
        "SM_FF_AetherCapacitor",
        _make_capacitor_parts,
        [],
        Vector((14.0, -14.5, 10.5)),
        Vector((0.0, 0.0, 5.8)),
        POWER_LIGHTS,
        sockets=CAP_SOCKETS,
        ucx_bmeshes=[("UCX_SM_FF_AetherCapacitor_01", mp.bm_cylinder((0.0, 0.0, 5.95), 3.05, 11.90, 8, "Z"))],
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

    # 2. Power Tower + Power Tower Platform (walk-under piers + Y-aligned crown + Z=19.70m gallery + full ladder)
    tower_ucx = [
        ("UCX_SM_FF_PowerTower_Pier0", (-4.34, -4.34, 1.65), (1.70, 1.70, 4.10)),
        ("UCX_SM_FF_PowerTower_Pier1", (+4.34, -4.34, 1.65), (1.70, 1.70, 4.10)),
        ("UCX_SM_FF_PowerTower_Pier2", (+4.34, +4.34, 1.65), (1.70, 1.70, 4.10)),
        ("UCX_SM_FF_PowerTower_Pier3", (-4.34, +4.34, 1.65), (1.70, 1.70, 4.10)),
        ("UCX_SM_FF_PowerTower_MidShaft", (0.0, 0.0, 15.60), (4.80, 4.80, 22.80)),
        ("UCX_SM_FF_PowerTower_Crown", (0.0, 0.0, 28.10), (2.80, 12.40, 3.00)),
    ]
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    _export_asset(
        "SM_FF_PowerTower",
        _make_power_tower_parts,
        tower_ucx,
        Vector((28.0, -30.0, 22.0)),
        Vector((0.0, 0.0, 13.0)),
        POWER_LIGHTS,
        sockets=TOWER_SOCKETS,
        icon_name="T_Icon_PowerTower",
        qa_out=QA_DIR / "QA_SM_FF_PowerTower.png",
        texels=0.25,
    )
    if "--only-tower" in argv:
        return 0
    _export_asset(
        "SM_FF_PowerTower_Platform",
        _make_power_tower_platform_parts,
        platform_ucx_boxes,
        Vector((14.5, -16.5, 22.8)),
        Vector((-1.0, 0.0, 14.5)),
        POWER_LIGHTS,
    )
    if not skip_icons:
        _render_power_tower_platform_composite()

    # 3. Brass Lightning Pylon Mk.3
    _export_asset(
        "SM_FF_BrassLightningPylon_Mk3",
        _make_pylon_mk3_parts,
        [("UCX_SM_FF_BrassLightningPylon_Mk3_01", (0.0, 0.0, 4.35), (0.95, 0.95, 9.88))],
        Vector((9.2, -9.6, 7.4)),
        Vector((0.0, 0.0, 4.4)),
        POWER_LIGHTS,
        icon_name=None if skip_icons else "T_Icon_BrassLightningPylon_Mk3",
        qa_out=QA_DIR / "QA_SM_FF_BrassLightningPylon_Mk3.png",
        texels=0.55,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
