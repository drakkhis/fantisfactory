#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 AAA generator for Master Aldric's Arrival Vessel
(replaces both Intro and Landed BP_StartingPod_C / SK_DropPod across 4 bone-attached StaticMeshes):

  1. SM_FF_ArrivalVessel_Body   -> attached to bone `droppodmoveable`
  2. SM_FF_ArrivalVessel_Door   -> attached to bone `door_04`
  3. SM_FF_ArrivalVessel_Screen -> attached to bone `screen_rotation` (M_FF_DarkBasalt slot = video quad)
  4. SM_FF_ArrivalVessel_Seat   -> attached to bone `droppod`

CRITICAL INVARIANTS:
  - NEVER call center_xy_and_ground_z0() on any Arrival Vessel mesh! All geometry stays
    in exact SK_DropPod Bind-Pose Component Space (Blender Z-up meters: X=UE_X/100,
    Y_bl=-UE_Y/100, Z=UE_Z/100; facing -Y_bl toward the exit doorway).
  - Reuses ONLY existing shared M_FF_* materials (0 new ShaderMaps).
  - Screen video quad keeps exact non-mirrored upright UV0 via FF_PRESERVE_UV, assigned
    exclusively to slot M_FF_DarkBasalt so C++ swaps it to live Cutscene_Video_Mat.
  - Also renders assembled 3-angle exterior QA strip, 512px icon, AND a 2-panel Pilot's-Eye
    First-Person Interior QA render (with Screen visible + looking through Door lancet viewport).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_arrival_vessel.py
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

VESSEL_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00" / "vessels"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "qa"

# Pod capsule centerline in SK_DropPod Component Bind-Pose Space
HULL_CX = 0.0
HULL_CY = -0.58

VESSEL_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.5, 9.0)), 2600.0, 6.0),
    ("Studio_Fill_Light", Vector((-8.0, -6.5, 5.5)), 1100.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.0, 8.5, 8.5)), 1500.0, 5.5),
]

SCREEN_LIGHTS = [
    ("Studio_Key_Light", Vector((1.6, 1.8, 2.8)), 160.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.4, 1.4, 2.0)), 80.0, 1.8),
    ("Studio_Rim_Light", Vector((0.8, -2.2, 2.5)), 110.0, 1.5),
]


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_angle_deg: float = 38.0,
    rot_deg: tuple[float, float, float] | None = None,
    pivot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Create mesh part capping bevel_segments at 1 for crisp highlights inside poly budget."""
    if rot_deg is not None and any(abs(a) > 1e-4 for a in rot_deg):
        rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        piv = Vector(pivot)
        mat_xform = Matrix.Translation(piv) @ rm @ Matrix.Translation(-piv)
        bmesh.ops.transform(bm, matrix=mat_xform, verts=bm.verts)
    return mp.create_part(
        name=name,
        bm=bm,
        mat=mat,
        col=col,
        bevel_width=bevel_width,
        smooth=smooth,
        bevel_segments=bevel_segments,
        sharp_angle_deg=sharp_angle_deg,
    )


def _bm_ring_frustum_open(
    z0: float,
    z1: float,
    r0: float,
    r1: float,
    thickness: float,
    cx: float = 0.0,
    cy: float = 0.0,
    sectors: int = 8,
    skip_sector: int | None = None,
) -> bmesh.types.BMesh:
    """Build closed manifold thick wall shell over sectors (capping ONLY open ends, zero internal seam bulkheads)."""
    bm = bmesh.new()
    angle_offset = math.pi / float(sectors)
    for s in range(sectors):
        if skip_sector is not None and s == skip_sector:
            continue
        a0 = 2.0 * math.pi * s / float(sectors) + angle_offset
        a1 = 2.0 * math.pi * (s + 1) / float(sectors) + angle_offset
        ir0 = max(r0 - thickness, 0.15)
        ir1 = max(r1 - thickness, 0.15)

        pts = [
            bm.verts.new((cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z0)),
            bm.verts.new((cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z0)),
            bm.verts.new((cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z1)),
            bm.verts.new((cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z1)),
            bm.verts.new((cx + ir0 * math.cos(a0), cy + ir0 * math.sin(a0), z0)),
            bm.verts.new((cx + ir0 * math.cos(a1), cy + ir0 * math.sin(a1), z0)),
            bm.verts.new((cx + ir1 * math.cos(a1), cy + ir1 * math.sin(a1), z1)),
            bm.verts.new((cx + ir1 * math.cos(a0), cy + ir1 * math.sin(a0), z1)),
        ]
        bm.faces.new((pts[0], pts[1], pts[2], pts[3]))  # outer
        bm.faces.new((pts[7], pts[6], pts[5], pts[4]))  # inner
        bm.faces.new((pts[3], pts[2], pts[6], pts[7]))  # top
        bm.faces.new((pts[4], pts[5], pts[1], pts[0]))  # bottom
        if skip_sector is not None and ((s - 1) % sectors) == skip_sector:
            bm.faces.new((pts[4], pts[0], pts[3], pts[7]))  # open end cap a0
        if skip_sector is not None and ((s + 1) % sectors) == skip_sector:
            bm.faces.new((pts[1], pts[5], pts[6], pts[2]))  # open end cap a1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_body_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_ArrivalVessel_Body in SK_DropPod bind-pose Component Space (bone droppodmoveable)."""
    parts: list[bpy.types.Object] = []
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    leather = mats["M_FF_Leather"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]

    cx, cy = HULL_CX, HULL_CY

    # =========================================================================
    # 1. LOWER HEAT-WARDED IMPACT BOWL (Z = -1.48 .. +0.28 m)
    # =========================================================================
    parts.append(_part("AV_HeatTip", mp.bm_cylinder((cx, cy, -1.24), 0.38, 0.48, 8, "Z", radius2=0.72), basalt, col, 0.014))
    parts.append(_part("AV_HeatConeLow", mp.bm_cylinder((cx, cy, -0.64), 0.72, 0.74, 8, "Z", radius2=1.08), basalt, col, 0.014))
    parts.append(_part("AV_HeatConeUpper", mp.bm_cylinder((cx, cy, +0.02), 1.08, 0.58, 12, "Z", radius2=1.24), oak, col, 0.012))
    parts.append(_part("AV_SkirtIronCollar", mp.bm_tube_ring((cx, cy, +0.26), 1.28, 0.86, 0.14, 12, "Z"), iron, col, 0.0))
    parts.append(_part("AV_SkirtBrassRing", mp.bm_tube_ring((cx, cy, +0.16), 1.26, 1.06, 0.07, 12, "Z"), brass, col, 0.0))

    # 8 forged heat-strake keel ribs descending along the lower cone
    for k in range(8):
        ang = (k + 0.5) * (2.0 * math.pi / 8.0)
        p0 = (cx + 0.42 * math.cos(ang), cy + 0.42 * math.sin(ang), -1.42)
        p1 = (cx + 1.26 * math.cos(ang), cy + 1.26 * math.sin(ang), +0.24)
        parts.append(_part(f"AV_KeelRib_{k}", mp.bm_beam(p0, p1, 0.08, 0.10), iron, col, 0.0))

    # =========================================================================
    # 2. MAIN HOLLOW OCTAGONAL CAPSULE SHELL + 360 INTERIOR CABIN
    # =========================================================================
    front_sector = 5  # a0=247.5..292.5 deg centered at 270 deg (-Y_bl doorway)

    # Outer & inner hull drum from Z = +0.26 .. +2.10 with front sector open for doorway:
    parts.append(_part(
        "AV_HullShellMid",
        _bm_ring_frustum_open(0.26, 2.08, 1.24, 1.18, thickness=0.28, cx=cx, cy=cy, sectors=8, skip_sector=front_sector),
        planks,
        col,
        bevel_width=0.010,
    ))
    # Lower apron sill below doorway (Z = +0.26 .. +0.64) + upper doorway transom/lintel (Z = +2.02 .. +2.22)
    parts.append(_part("AV_DoorSillApron", mp.bm_box((0.0, cy - 1.04, 0.45), (1.02, 0.34, 0.38)), oak, col, 0.012))
    parts.append(_part("AV_DoorThresholdIron", mp.bm_box((0.0, cy - 1.05, 0.63), (0.96, 0.40, 0.06)), iron, col, 0.008))
    parts.append(_part("AV_DoorLintel", mp.bm_box((0.0, cy - 0.96, 2.13), (1.08, 0.36, 0.22)), oak, col, 0.012))
    parts.append(_part("AV_DoorBrassArchBar", mp.bm_box((0.0, cy - 1.08, 2.035), (0.98, 0.14, 0.075)), brass, col, 0.006))

    # Flanking front portal piers around exact doorway aperture X = [-0.49 .. +0.49], Z = [+0.64 .. +2.02]
    for sx in (-1.0, 1.0):
        parts.append(_part(f"AV_PortalJamb_{sx}", mp.bm_box((sx * 0.56, cy - 0.96, 1.33), (0.16, 0.36, 1.44)), oak, col, 0.010))
        parts.append(_part(f"AV_PortalArmor_{sx}", mp.bm_box((sx * 0.64, cy - 1.04, 1.33), (0.10, 0.24, 1.48)), iron, col, 0.006))
        parts.append(_part(f"AV_PortalBrassTrim_{sx}", mp.bm_box((sx * 0.50, cy - 1.105, 1.33), (0.05, 0.10, 1.38)), brass, col, 0.0))

    # Exterior forged boarding steps below front sill (strictly below Z=0.60 so walk path is clear)
    parts.append(_part("AV_StepUpper", mp.bm_box((0.0, cy - 1.24, 0.50), (0.78, 0.18, 0.06)), planks, col, 0.006))
    parts.append(_part("AV_StepLower", mp.bm_box((0.0, cy - 1.32, 0.295), (0.78, 0.18, 0.06)), planks, col, 0.006))
    for sx in (-1.0, 1.0):
        parts.append(_part(f"AV_StepCheek_{sx}", mp.bm_box((sx * 0.42, cy - 1.26, 0.42), (0.06, 0.26, 0.34)), iron, col, 0.0))
        parts.append(_part(f"AV_GrabRail_{sx}", mp.bm_beam((sx * 0.58, cy - 1.15, 0.42), (sx * 0.58, cy - 1.15, 1.48), 0.045, 0.045), brass, col, 0.0))
        for rz in (0.55, 1.38):
            parts.append(_part(f"AV_GrabMount_{sx}_{rz}", mp.bm_box((sx * 0.58, cy - 1.09, rz), (0.06, 0.14, 0.06)), iron, col, 0.0))

    # 8 Vertical hull iron ribs & waist belts around exterior (stopping short of doorway)
    for k in range(8):
        ang = (k + 0.5) * (2.0 * math.pi / 8.0)
        rx0, ry0 = cx + 1.25 * math.cos(ang), cy + 1.25 * math.sin(ang)
        rx1, ry1 = cx + 1.20 * math.cos(ang), cy + 1.20 * math.sin(ang)
        parts.append(_part(f"AV_HullRib_{k}", mp.bm_beam((rx0, ry0, 0.26), (rx1, ry1, 2.12), 0.10, 0.11), iron, col, 0.0))

    # Belts at Z=0.84 and Z=1.84 framing the middle band cleanly without crossing the side rune panels
    for hz, rad, mat_h in ((0.84, 1.23, iron), (1.84, 1.20, brass)):
        for s in range(8):
            if s == front_sector:
                continue
            a0 = 2.0 * math.pi * s / 8.0 + math.pi / 8.0
            a1 = 2.0 * math.pi * (s + 1) / 8.0 + math.pi / 8.0
            p0 = (cx + rad * math.cos(a0), cy + rad * math.sin(a0), hz)
            p1 = (cx + rad * math.cos(a1), cy + rad * math.sin(a1), hz)
            parts.append(_part(f"AV_Belt_{hz}_{s}", mp.bm_beam(p0, p1, 0.065, 0.075), mat_h, col, 0.0))

    # Symmetric glowing ember-rune ward windows centered cleanly on the 4 oblique hull walls (s = 0:45°, 2:135°, 4:225°, 6:315°? No, let's check!)
    #Wait: corner edges are at (s+0.5)*45° -> Wait! Let's check:
    # a0(s) = s*45° + 22.5°, a1(s) = (s+1)*45° + 22.5°. Wall center angle of sector s is (s + 0.5)*45° + 22.5° = (s + 1)*45°!
    # Check: for s=5 -> 6*45 = 270° (-Y doorway).
    # Symmetric side/rear panels: s=3 (180° left/-X), s=7 (0° right/+X), s=0 (45°), s=2 (135°) -> wait: s=0(45°), s=2(135°), s=3(180°), s=7(0°), s=4(225°), s=6(315°)!
    # Notice Pylons sit at corner angles 45°, 135°, 225°, 315°? NO! Pylons sit at (45,135,225,315) which ARE wall centers of s=0,2,4,6!
    # Wait! That's why earlier s=0,4 overlapped the pylons while s=3,7 were unobstructed between pylons!
    # Pure +/-X (s=3 at 180°, s=7 at 0°) and Pure +Y rear (s=1 at 90°) sit cleanly BETWEEN pylons!
    for idx, ang_deg in enumerate((0.0, 90.0, 180.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        # Recessed glowing ember rune pane (outer face at r=1.162, 3.3cm behind outer brass lip at r=1.195)
        parts.append(_part(f"AV_FlankRune_{idx}", mp.bm_box((cx + 1.140 * ca, cy + 1.140 * sa, 1.34), (0.044, 0.25, 0.46), rot_deg=(0, 0, ang_deg)), ember, col, 0.0))
        # Wrought-iron cross-mullions cleanly proud of ember pane (r=[1.165..1.183] and [1.167..1.185], staggered 2mm)
        parts.append(_part(f"AV_FlankMullionV_{idx}", mp.bm_box((cx + 1.174 * ca, cy + 1.174 * sa, 1.34), (0.018, 0.032, 0.44), rot_deg=(0, 0, ang_deg)), iron, col, 0.0))
        parts.append(_part(f"AV_FlankMullionH_{idx}", mp.bm_box((cx + 1.176 * ca, cy + 1.176 * sa, 1.34), (0.018, 0.24, 0.032), rot_deg=(0, 0, ang_deg)), iron, col, 0.0))
        # Hollow 4-bar brass bezel frame (r=[1.115..1.195], non-overlapping corners)
        for sz, tag in ((-1.0, "Bot"), (1.0, "Top")):
            parts.append(_part(f"AV_FlankFrame{tag}_{idx}", mp.bm_box((cx + 1.155 * ca, cy + 1.155 * sa, 1.34 + sz * 0.255), (0.080, 0.38, 0.055), rot_deg=(0, 0, ang_deg)), brass, col, 0.006))
        for sy, tag in ((-1.0, "L"), (1.0, "R")):
            ty = sy * 0.160
            parts.append(_part(f"AV_FlankFrameSide{tag}_{idx}", mp.bm_box((cx + 1.155 * ca - ty * sa, cy + 1.155 * sa + ty * ca, 1.34), (0.080, 0.060, 0.450), rot_deg=(0, 0, ang_deg)), brass, col, 0.006))

    # =========================================================================
    # 3. INTERIOR CABIN APPOINTMENTS (CLEAR OF SCREEN/LIGHT/PILOT ENVELOPE)
    # =========================================================================
    parts.append(_part("AV_CabinFloor", mp.bm_cylinder((cx, cy, 0.28), 0.94, 0.08, 12, "Z"), planks, col, 0.008))
    parts.append(_part("AV_CabinFloorTrim", mp.bm_tube_ring((cx, cy, 0.32), 0.92, 0.72, 0.04, 12, "Z"), iron, col, 0.0))

    # Side leather crash bolsters & brass astrolabe gauge clusters angled gently in peripheral view
    # (kept strictly outside X=[-0.52..+0.52] doorway exit path)
    for sx in (-1.0, 1.0):
        parts.append(_part(f"AV_CabinBolster_{sx}", mp.bm_box((sx * 0.80, -0.58, 1.24), (0.12, 0.88, 0.62)), leather, col, 0.014))
        parts.append(_part(f"AV_CabinRib_{sx}", mp.bm_box((sx * 0.82, -0.82, 1.56), (0.10, 0.12, 1.25)), oak, col, 0.008))
        con_piv = (sx * 0.68, -1.16, 1.60)
        con_yaw = -sx * 28.0
        parts.append(_part(f"AV_CabinConsole_{sx}", mp.bm_box(con_piv, (0.10, 0.30, 0.34), rot_deg=(0, 0, con_yaw)), brass, col, 0.006))
        parts.append(_part(f"AV_CabinDial_{sx}", mp.bm_cylinder((sx * 0.63, -1.14, 1.65), 0.072, 0.04, 10, "X"), copper, col, 0.0, rot_deg=(0, 0, con_yaw), pivot=(sx * 0.63, -1.14, 1.65)))
        parts.append(_part(f"AV_CabinRunePip_{sx}", mp.bm_box((sx * 0.64, -1.18, 1.49), (0.04, 0.14, 0.05), rot_deg=(0, 0, con_yaw)), ember, col, 0.0))

    # Rear bulkhead wainscot & arcane ward seal behind seat
    parts.append(_part("AV_CabinRearWall", mp.bm_box((0.0, +0.26, 1.28), (1.10, 0.16, 1.72)), oak, col, 0.010))
    parts.append(_part("AV_CabinRearSeal", mp.bm_cylinder((0.0, +0.18, 1.68), 0.24, 0.05, 10, "Y"), brass, col, 0.0))

    # Vaulted ceiling dome liner & ribs (arching Z = +2.10 at rim up to Z = +2.74 at center, clearing Z=2.60 arm!)
    parts.append(_part("AV_VaultCapInner", mp.bm_cylinder((cx, cy, 2.74), 0.96, 0.10, 8, "Z", radius2=0.58), oak, col, 0.008))
    for k in range(8):
        ang = (k + 0.5) * (math.pi / 4.0)
        p0 = (cx + 1.05 * math.cos(ang), cy + 1.05 * math.sin(ang), 2.10)
        p1 = (cx + 0.50 * math.cos(ang), cy + 0.50 * math.sin(ang), 2.74)
        parts.append(_part(f"AV_VaultRib_{k}", mp.bm_beam(p0, p1, 0.09, 0.11), oak, col, 0.0))

    # =========================================================================
    # 4. 4 OUTER BUTTRESS PYLONS + ARRESTING-RUNE BRAKING BELLS + ARMILLARY CROWN
    # =========================================================================
    # Hollow tapered octagonal crown shell so interior ceiling opens up to Z=+2.74m (keeps all 4 interior lights unobstructed!)
    parts.append(_part(
        "AV_CrownShoulder",
        _bm_ring_frustum_open(2.06, 2.92, 1.22, 0.78, thickness=0.22, cx=cx, cy=cy, sectors=8, skip_sector=None),
        oak,
        col,
        bevel_width=0.012,
    ))
    parts.append(_part("AV_CrownTopCap", mp.bm_cylinder((cx, cy, 2.90), 0.80, 0.08, 8, "Z"), oak, col, 0.008))
    parts.append(_part("AV_CrownIronRing", mp.bm_tube_ring((cx, cy, 2.135), 1.25, 0.96, 0.12, 12, "Z"), iron, col, 0.0))
    parts.append(_part("AV_CrownTopRing", mp.bm_tube_ring((cx, cy, 2.92), 0.84, 0.56, 0.10, 12, "Z"), brass, col, 0.0))

    # 4 diagonal corner outrigger columns + downward canted arresting-rune braking bells
    for idx, ang_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        ang = math.radians(ang_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = cx + 1.48 * ca, cy + 1.48 * sa
        parts.append(_part(f"AV_PylonCol_{idx}", mp.bm_cylinder((px, py, 1.26), 0.13, 2.68, 8, "Z"), iron, col, 0.006))
        parts.append(_part(f"AV_PylonShoe_{idx}", mp.bm_cylinder((px, py, -0.04), 0.18, 0.34, 8, "Z", radius2=0.14), basalt, col, 0.006))
        parts.append(_part(f"AV_PylonBrassBand_{idx}", mp.bm_cylinder((px, py, 1.38), 0.15, 0.12, 8, "Z"), brass, col, 0.0))
        parts.append(_part(f"AV_PylonTieBot_{idx}", mp.bm_beam((cx + 1.05 * ca, cy + 1.05 * sa, 0.24), (px, py, 0.24), 0.10, 0.12), iron, col, 0.0))
        parts.append(_part(f"AV_PylonTieTop_{idx}", mp.bm_beam((cx + 1.08 * ca, cy + 1.08 * sa, 2.08), (px, py, 2.38), 0.11, 0.13), iron, col, 0.0))

        bx, by = cx + 1.98 * ca, cy + 1.98 * sa
        parts.append(_part(f"AV_ThrusterArm_{idx}", mp.bm_beam((cx + 0.85 * ca, cy + 0.85 * sa, 2.48), (bx, by, 2.86), 0.14, 0.16), iron, col, 0.006))
        parts.append(_part(f"AV_BellHousing_{idx}", mp.bm_cylinder((bx, by, 2.64), 0.34, 0.42, 10, "Z", radius2=0.22), iron, col, 0.006, rot_deg=(0.0, 14.0 if ca >= 0 else -14.0, 0.0), pivot=(bx, by, 2.64)))
        parts.append(_part(f"AV_BellRimBrass_{idx}", mp.bm_tube_ring((bx, by, 2.44), 0.37, 0.26, 0.08, 10, "Z"), brass, col, 0.0))
        parts.append(_part(f"AV_BellRuneCore_{idx}", mp.bm_cylinder((bx, by, 2.48), 0.23, 0.10, 8, "Z"), ember, col, 0.0))
        parts.append(_part(f"AV_BellFinial_{idx}", mp.bm_cylinder((bx, by, 3.06), 0.16, 0.44, 8, "Z", radius2=0.05), brass, col, 0.0))

    # 2 Concentric Guild Brass Armillary / Astrolabe Halo Rings cleanly above Z=2.60 & inside braking bells
    parts.append(_part(
        "AV_ArmillaryRingOuter",
        mp.bm_tube_ring((cx, cy, 3.12), 1.32, 1.21, 0.08, 20, "Z"),
        brass,
        col,
        0.0,
        rot_deg=(16.0, -12.0, 0.0),
        pivot=(cx, cy, 3.12),
    ))
    parts.append(_part(
        "AV_ArmillaryRingInner",
        mp.bm_tube_ring((cx, cy, 3.24), 1.08, 0.99, 0.07, 20, "Z"),
        copper,
        col,
        0.0,
        rot_deg=(-14.0, +14.0, 0.0),
        pivot=(cx, cy, 3.24),
    ))

    # 5. Upper Lantern Cupola & Guild Arcane Beacon Spire (terminates near Z = +4.20 m under NewBuildingPing)
    parts.append(_part("AV_LanternBody", mp.bm_cylinder((0.0, -0.50, 3.22), 0.62, 0.56, 8, "Z", radius2=0.44), oak, col, 0.010))
    parts.append(_part("AV_LanternEmberCore", mp.bm_cylinder((0.0, -0.50, 3.22), 0.54, 0.28, 8, "Z"), ember, col, 0.0))
    for k in range(4):
        ang = k * (math.pi * 0.5)
        fx, fy = 0.58 * math.cos(ang), -0.50 + 0.58 * math.sin(ang)
        parts.append(_part(f"AV_LanternStrut_{k}", mp.bm_beam((fx, fy, 2.92), (0.40 * math.cos(ang), -0.50 + 0.40 * math.sin(ang), 3.52), 0.08, 0.08), iron, col, 0.0))
    parts.append(_part("AV_SpireRoof", mp.bm_cylinder((0.0, -0.50, 3.68), 0.48, 0.36, 8, "Z", radius2=0.14), iron, col, 0.008))
    parts.append(_part("AV_SpireFinialRod", mp.bm_cylinder((0.0, -0.50, 4.00), 0.055, 0.42, 8, "Z", radius2=0.02), brass, col, 0.0))
    parts.append(_part("AV_SpireOrb", mp.bm_cylinder((0.0, -0.50, 4.18), 0.095, 0.14, 8, "Z", radius2=0.04), ember, col, 0.0))

    return parts


def _make_door_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_ArrivalVessel_Door in bind-pose Component Space (bone door_04).
    Must stay within X=[-0.47..+0.47], Y_bl=[-1.64..-1.34], Z=[+0.67..+1.99],
    leaving the Gothic lancet viewport aperture X=[-0.16..+0.16], Z=[+1.31..+1.81] OPEN!
    """
    parts: list[bpy.types.Object] = []
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]

    yc = -1.48  # Door slab center in Y_bl (outer=-1.56, inner=-1.40)

    # Lower armored oak hatch panel (below viewport: Z = +0.67 .. +1.28)
    parts.append(_part("AVDoor_LowerPlanks", mp.bm_box((0.0, yc, 0.975), (0.86, 0.13, 0.61)), planks, col, 0.010))
    parts.append(_part("AVDoor_LowerIronBand", mp.bm_box((0.0, yc, 0.84), (0.90, 0.165, 0.11)), iron, col, 0.008))
    # Exterior Guild Medallion on lower hatch
    parts.append(_part("AVDoor_ExtMedallion", mp.bm_cylinder((0.0, yc - 0.075, 1.05), 0.16, 0.05, 12, "Y"), brass, col, 0.005))
    parts.append(_part("AVDoor_ExtMedCore", mp.bm_cylinder((0.0, yc - 0.088, 1.05), 0.08, 0.04, 10, "Y"), ember, col, 0.0))

    # Flanking vertical stiles left & right of open Gothic viewport (X = +-0.16 .. +-0.45, Z = +1.28 .. +1.86)
    for sx in (-1.0, 1.0):
        parts.append(_part(f"AVDoor_StileOak_{sx}", mp.bm_box((sx * 0.305, yc, 1.57), (0.29, 0.13, 0.58)), oak, col, 0.010))
        parts.append(_part(f"AVDoor_StileIron_{sx}", mp.bm_box((sx * 0.42, yc, 1.33), (0.08, 0.16, 1.30)), iron, col, 0.006))
        # Inner brass lancet tracery vertical edging stopped strictly between sill (+1.308) and header (+1.812) so zero corner Z-fight!
        parts.append(_part(f"AVDoor_ViewBrassSide_{sx}", mp.bm_box((sx * 0.18, yc, 1.56), (0.045, 0.15, 0.504)), brass, col, 0.005))
        # Subtle glowing rune ward pip on stile (interior + exterior)
        parts.append(_part(f"AVDoor_ViewRunePip_{sx}", mp.bm_box((sx * 0.25, yc, 1.57), (0.04, 0.145, 0.14)), ember, col, 0.0))
        # Twin Interior Pull Latches matching SK_DropPod doorhandle_l/r at X=+-0.30, Z=1.70
        parts.append(_part(f"AVDoor_LatchPost_{sx}", mp.bm_cylinder((sx * 0.31, yc + 0.095, 1.70), 0.025, 0.09, 8, "Y"), iron, col, 0.0))
        parts.append(_part(f"AVDoor_LatchGrip_{sx}", mp.bm_cylinder((sx * 0.31, yc + 0.135, 1.70), 0.022, 0.20, 8, "Z"), brass, col, 0.0))

    # Upper vaulted transom above viewport (Z = +1.84 .. +1.99) + sill bar cleanly non-overlapping
    parts.append(_part("AVDoor_HeaderOak", mp.bm_box((0.0, yc, 1.915), (0.88, 0.14, 0.15)), oak, col, 0.010))
    parts.append(_part("AVDoor_HeaderBrass", mp.bm_box((0.0, yc, 1.84), (0.405, 0.155, 0.055)), brass, col, 0.005))
    parts.append(_part("AVDoor_SillBrass", mp.bm_box((0.0, yc, 1.28), (0.405, 0.155, 0.055)), brass, col, 0.005))
    parts.append(_part("AVDoor_TopPivotIron", mp.bm_box((0.0, yc + 0.06, 1.97), (0.56, 0.20, 0.08)), iron, col, 0.006))

    return parts


def _make_screen_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_ArrivalVessel_Screen (bone screen_rotation):
    - Ornate Brass & Oak Scrying Slate frame around (-0.29..+0.29, Y_bl=-0.81..-0.77, Z=+1.64..+2.02)
    - Dedicated M_FF_DarkBasalt Video Quad at exact SK_DropPod Cutscene_Video_Mat coordinates!
    """
    parts: list[bpy.types.Object] = []
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]
    screen_mat = mats["M_FF_DarkBasalt"]  # EXCLUSIVE to VideoQuad so C++ swaps ONLY this slot!

    # Carved dark-oak backing plate behind the video quad (Y_bl = -0.820 .. -0.776)
    parts.append(_part("AVScreen_BackOak", mp.bm_box((0.0, -0.798, 1.8324), (0.556, 0.044, 0.366)), oak, col, 0.008))
    parts.append(_part("AVScreen_BackIronPlate", mp.bm_box((0.0, -0.824, 1.8324), (0.420, 0.022, 0.260)), iron, col, 0.006))

    # Bevelled Brass Scrying Bezel around exact screen aperture X=[-0.2457..+0.2457], Z=[+1.6788..+1.9860]
    for sz in (-1.0, 1.0):
        zc = 1.8324 + sz * 0.169
        parts.append(_part(f"AVScreen_BezelH_{sz}", mp.bm_box((0.0, -0.782, zc), (0.564, 0.042, 0.036)), brass, col, 0.006))
    for sx in (-1.0, 1.0):
        xc = sx * 0.264
        parts.append(_part(f"AVScreen_BezelV_{sx}", mp.bm_box((xc, -0.782, 1.8324), (0.040, 0.042, 0.370)), brass, col, 0.006))
        # Corner filigree clasps & ember rune pips
        for sz in (-1.0, 1.0):
            parts.append(_part(f"AVScreen_CornerClasp_{sx}_{sz}", mp.bm_box((sx * 0.270, -0.778, 1.8324 + sz * 0.168), (0.056, 0.048, 0.052)), copper, col, 0.005))
            parts.append(_part(f"AVScreen_CornerPip_{sx}_{sz}", mp.bm_box((sx * 0.270, -0.768, 1.8324 + sz * 0.168), (0.022, 0.020, 0.022)), ember, col, 0.003))

    # Upper pivot knuckle & braided copper conduit loops underneath
    parts.append(_part("AVScreen_ArmYoke", mp.bm_cylinder((0.0, -0.840, 1.985), 0.036, 0.24, 10, "X"), iron, col, 0.005))
    for sx in (-0.11, +0.11):
        parts.append(_part(f"AVScreen_Coil_{sx}", mp.bm_cylinder((sx, -0.805, 1.648), 0.018, 0.06, 8, "Z"), copper, col, 0.003))

    # EXACT Video Screen Quad matching SK_DropPod Cutscene_Video_Mat (Y_bl = -0.7693, facing +Y_bl)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    preserve_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    v_bl = bm.verts.new((+0.2457, -0.7693, +1.6788))
    v_br = bm.verts.new((-0.2457, -0.7693, +1.6788))
    v_tr = bm.verts.new((-0.2457, -0.7693, +1.9860))
    v_tl = bm.verts.new((+0.2457, -0.7693, +1.9860))
    face = bm.faces.new((v_bl, v_br, v_tr, v_tl))  # Winding gives normal (0, +1, 0) facing pilot!

    uv_coords = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uv_coords):
        loop[uv_layer].uv = uv
    face[preserve_layer] = 1

    mesh = bpy.data.meshes.new("AVScreen_VideoQuad")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(screen_mat)
    quad_obj = bpy.data.objects.new("AVScreen_VideoQuad", mesh)
    toolkit._link_exclusively(quad_obj, col)
    parts.append(quad_obj)

    return parts


def _make_seat_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Build SM_FF_ArrivalVessel_Seat in bind-pose Component Space (bone droppod)."""
    parts: list[bpy.types.Object] = []
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    leather = mats["M_FF_Leather"]

    # Seat cradle sits around X=[-0.52..+0.52], Y_bl=[-0.88..+0.02], Z=[+0.32..+1.52]
    parts.append(_part("AVSeat_PlinthBase", mp.bm_box((0.0, -0.34, 0.49), (0.64, 0.56, 0.30)), oak, col, 0.012))
    parts.append(_part("AVSeat_IronFrame", mp.bm_box((0.0, -0.34, 0.65), (0.68, 0.58, 0.08)), iron, col, 0.008))
    parts.append(_part("AVSeat_DeckPlate", mp.bm_box((0.0, -0.74, 0.36), (0.94, 0.42, 0.06)), planks, col, 0.008))

    # Stitched leather cushion & contoured backrest
    parts.append(_part("AVSeat_Cushion", mp.bm_box((0.0, -0.38, 0.76), (0.58, 0.50, 0.14)), leather, col, 0.020))
    parts.append(_part("AVSeat_BackFrame", mp.bm_box((0.0, -0.10, 1.14), (0.56, 0.10, 0.70)), oak, col, 0.012))
    parts.append(_part("AVSeat_BackPad", mp.bm_box((0.0, -0.15, 1.14), (0.48, 0.10, 0.62)), leather, col, 0.020))
    parts.append(_part("AVSeat_HeadRest", mp.bm_box((0.0, -0.15, 1.50), (0.32, 0.11, 0.16)), leather, col, 0.018))
    parts.append(_part("AVSeat_CrestCap", mp.bm_box((0.0, -0.10, 1.56), (0.36, 0.12, 0.08)), brass, col, 0.008))

    # Twin forged brass & leather armrests + forward iron foot-rest bars
    for sx in (-1.0, 1.0):
        parts.append(_part(f"AVSeat_ArmPost_{sx}", mp.bm_box((sx * 0.32, -0.34, 0.80), (0.06, 0.12, 0.28)), iron, col, 0.006))
        parts.append(_part(f"AVSeat_ArmRest_{sx}", mp.bm_box((sx * 0.32, -0.36, 0.96), (0.09, 0.42, 0.06)), brass, col, 0.008))
        parts.append(_part(f"AVSeat_ArmPad_{sx}", mp.bm_box((sx * 0.32, -0.38, 0.995), (0.08, 0.32, 0.03)), leather, col, 0.008))
    parts.append(_part("AVSeat_FootBar", mp.bm_cylinder((0.0, -0.82, 0.44), 0.028, 0.54, 8, "X"), iron, col, 0.004))

    return parts


def _verify_screen_uv_integrity(screen_blend: Path) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(screen_blend))
    obj = bpy.data.objects.get("SM_FF_ArrivalVessel_Screen")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("Missing SM_FF_ArrivalVessel_Screen mesh object.")
    mat_idx = next((i for i, s in enumerate(obj.material_slots) if s.material and s.material.name == "M_FF_DarkBasalt"), None)
    if mat_idx is None:
        raise RuntimeError("SM_FF_ArrivalVessel_Screen missing M_FF_DarkBasalt video slot.")
    uv_layer = obj.data.uv_layers[0].data
    video_polys = [p for p in obj.data.polygons if p.material_index == mat_idx]
    if len(video_polys) != 1:
        raise RuntimeError(f"Expected exactly 1 M_FF_DarkBasalt face on Screen, got {len(video_polys)}.")
    poly = video_polys[0]
    uvs = [(round(uv_layer[li].uv[0], 3), round(uv_layer[li].uv[1], 3)) for li in poly.loop_indices]
    if sorted(uvs) != [(0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0)]:
        raise RuntimeError(f"Video quad UVs were overwritten or corrupted: {uvs}")
    if poly.normal.y < 0.95:
        raise RuntimeError(f"Video quad normal does not face +Y_bl (pilot): {tuple(poly.normal)}")
    print(f"[OK] Verified VideoQuad slot={mat_idx} normal={tuple(round(c,3) for c in poly.normal)} uvs={uvs}")


def _render_assembled_qa_and_fpv() -> None:
    """Assemble all 4 Arrival Vessel parts in one studio scene for exterior 3-view, icon, and 2-panel FPV renders."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()

    # Load all 4 built .blend heroes into one preview scene cleanly
    loaded: dict[str, bpy.types.Object] = {}
    for sname in ("SM_FF_ArrivalVessel_Body", "SM_FF_ArrivalVessel_Door", "SM_FF_ArrivalVessel_Screen", "SM_FF_ArrivalVessel_Seat"):
        bpath = VESSEL_BLEND_DIR / f"{sname}.blend"
        with bpy.data.libraries.load(str(bpath), link=False) as (df, dt):
            dt.objects = [sname]
        for o in dt.objects:
            if o is not None:
                toolkit._link_exclusively(o, col)
                loaded[sname] = o

    # Also build a bright parchment-amber proxy material on the VideoQuad for interior FPV visibility
    scr = loaded["SM_FF_ArrivalVessel_Screen"]
    preview_mat = bpy.data.materials.new("Preview_GuildParchment")
    preview_mat.use_nodes = True
    bsdf = preview_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.85, 0.68, 0.38, 1.0)
        bsdf.inputs["Emission Color"].default_value = (0.92, 0.70, 0.34, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.6
    for i, slot in enumerate(scr.material_slots):
        if slot.material and slot.material.name.startswith("M_FF_DarkBasalt"):
            scr.material_slots[i].material = preview_mat

    # Configure studio camera & lights for Exterior Hero Strip + Icon
    cam_loc = Vector((+6.8, -7.2, +3.6))
    target = Vector((0.0, -0.58, +1.55))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam:
        cam.location = cam_loc
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in VESSEL_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    preview_blend = Path(tempfile.gettempdir()) / "SM_FF_ArrivalVessel_AssembledPreview.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(preview_blend))
    toolkit.cmd_render_icon(preview_blend, ICON_DIR / "T_Icon_ArrivalVessel_256.png", ICON_DIR / "T_Icon_ArrivalVessel_512.png")
    mp.render_qa_sheet(preview_blend, QA_DIR / "QA_SM_FF_ArrivalVessel.png", cam_loc, target, cam_lens=42.0, samples=28)

    # Now render 2-panel Pilot's-Eye First-Person Interior QA!
    bpy.ops.wm.open_mainfile(filepath=str(preview_blend))
    scene = bpy.context.scene
    rig_col = toolkit._get_or_create_collection("Studio_Icon_Rig")

    # Add warm cabin interior lights matching BP_StartingPod_C PointLight_roof & PointLight_door
    for name, loc, energy in (
        ("QA_IntLightRoof", (0.075, -0.440, 2.15), 85.0),
        ("QA_IntLightDoor", (-0.006, -1.075, 2.08), 55.0),
    ):
        ld = bpy.data.lights.new(name, "POINT")
        ld.energy = energy
        ld.color = (1.0, 0.72, 0.38)
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(name, ld)
        toolkit._link_exclusively(lo, rig_col)
        lo.location = loc

    fpv_cam_d = bpy.data.cameras.new("QA_FPV_Cam")
    fpv_cam_d.lens = 18.0  # ~90 deg horizontal FOV matching mIntroSequencePlayerCameraFOV = 90
    fpv_cam_d.clip_start = 0.02
    fpv_cam = bpy.data.objects.new("QA_FPV_Cam", fpv_cam_d)
    toolkit._link_exclusively(fpv_cam, rig_col)
    fpv_cam.location = Vector((0.0, -0.34, 1.72))
    toolkit._point_at(fpv_cam, Vector((0.0, -1.60, 1.70)))
    scene.camera = fpv_cam
    scene.cycles.samples = 32
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False

    fpv_panels: list[np.ndarray] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        # Panel 0: Briefing State (Scrying Slate down in front of pilot)
        p0 = Path(tmpdir) / "fpv_screen.png"
        scene.render.filepath = str(p0)
        bpy.ops.render.render(write_still=True)
        img0 = bpy.data.images.load(str(p0), check_existing=False)
        fpv_panels.append(np.array(img0.pixels[:], dtype=np.float32).reshape((512, 512, 4))[::-1, :, :])
        bpy.data.images.remove(img0)

        # Panel 1: Descent State (Screen swung UP into ceiling bay, looking straight through Door lancet viewport!)
        scr_obj = bpy.data.objects.get("SM_FF_ArrivalVessel_Screen")
        if scr_obj:
            scr_obj.hide_render = True
        fpv_cam.location = Vector((0.0, -0.40, 1.66))
        toolkit._point_at(fpv_cam, Vector((0.0, -1.60, 1.60)))
        p1 = Path(tmpdir) / "fpv_door_window.png"
        scene.render.filepath = str(p1)
        bpy.ops.render.render(write_still=True)
        img1 = bpy.data.images.load(str(p1), check_existing=False)
        fpv_panels.append(np.array(img1.pixels[:], dtype=np.float32).reshape((512, 512, 4))[::-1, :, :])
        bpy.data.images.remove(img1)

    div = np.full((512, 4, 4), (0.16, 0.17, 0.19, 1.0), dtype=np.float32)
    strip = np.concatenate([fpv_panels[0], div, fpv_panels[1]], axis=1)
    out_fpv = QA_DIR / "QA_ArrivalVessel_Interior_FPV.png"
    out_img = bpy.data.images.new("QA_FPV_Strip", width=strip.shape[1], height=strip.shape[0], alpha=True)
    out_img.pixels[:] = strip[::-1, :, :].ravel().tolist()
    out_img.filepath_raw = str(out_fpv)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[OK] Rendered Interior 2-panel FPV QA -> {out_fpv}")

    if preview_blend.exists():
        preview_blend.unlink()


def main() -> int:
    configs = [
        (
            "SM_FF_ArrivalVessel_Body",
            _make_body_parts,
            Vector((+6.8, -7.2, +3.6)),
            Vector((0.0, -0.58, +1.55)),
            VESSEL_LIGHTS,
            42.0,
            0.45,
            QA_DIR / "QA_SM_FF_ArrivalVessel_Body.png",
        ),
        (
            "SM_FF_ArrivalVessel_Door",
            _make_door_parts,
            Vector((+1.6, -3.2, +1.6)),
            Vector((0.0, -1.48, +1.34)),
            SCREEN_LIGHTS,
            45.0,
            0.85,
            QA_DIR / "QA_SM_FF_ArrivalVessel_Door.png",
        ),
        (
            "SM_FF_ArrivalVessel_Screen",
            _make_screen_parts,
            Vector((+0.9, +0.9, +1.95)),
            Vector((0.0, -0.78, +1.83)),
            SCREEN_LIGHTS,
            48.0,
            1.2,
            QA_DIR / "QA_SM_FF_ArrivalVessel_Screen.png",
        ),
        (
            "SM_FF_ArrivalVessel_Seat",
            _make_seat_parts,
            Vector((+1.8, -2.0, +1.5)),
            Vector((0.0, -0.40, +0.95)),
            SCREEN_LIGHTS,
            45.0,
            0.85,
            QA_DIR / "QA_SM_FF_ArrivalVessel_Seat.png",
        ),
    ]

    for name, builder, cam_loc, tgt, lights, lens, tpm, qa_path in configs:
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t2_materials()
        parts = builder(mats, col)
        blend_out = VESSEL_BLEND_DIR / f"{name}.blend"
        mp.finalize_and_export_hero(
            mesh_name=name,
            parts=parts,
            ucx_boxes=[],
            export_col=col,
            mat_ucx=mats["M_FF_WroughtIron"],
            cam_loc=cam_loc,
            target=tgt,
            lights=lights,
            blend_out=blend_out,
            fbx_out=EXPORT_DIR / f"{name}.fbx",
            cam_lens=lens,
            texels_per_meter=tpm,
            qa_out=qa_path,
        )

    _verify_screen_uv_integrity(VESSEL_BLEND_DIR / "SM_FF_ArrivalVessel_Screen.blend")
    _render_assembled_qa_and_fpv()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
