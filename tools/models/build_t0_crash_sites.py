#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 AAA generator for World Crash Site Hard-Drive Vessels & Wreckage:

  1. SM_FF_CrashSite_Vessel -> replaces /Game/FactoryGame/World/Benefit/DropPod/Mesh/DropPod
       - Fallen Guild Reliquary Freighter matching DropPod.glb bounds:
         X=[-1.97..+1.97], Y_bl=[-3.53..+4.33], Z=[-0.51..+4.05] (NO center_xy_and_ground_z0!)
       - Recessed Guild Reliquary Vault Door & Hard-Drive Seal on +Y_bl face
       - Brass Arcane Power-Conduit Socket Pylon at exact computed PowerConnection2 local coord:
         UE (0.71, -407.64, 46.93) cm -> Blender (+0.0071, +4.0764, +0.4693) m
  2. SM_FF_WreckDebris_01   -> replaces Spaceship_Debris_01 / 05 (starboard shattered hull & scorch deck)
  3. SM_FF_WreckDebris_02   -> replaces Spaceship_Debris_02 / 06 (fractured Brass Armillary Ring & cowling)
  4. SM_FF_WreckDebris_03   -> replaces Spaceship_Debris_03 / 07 (crushed Arresting-Rune Bell & oak truss)
  5. SM_FF_WreckDebris_04   -> replaces Spaceship_Debris_04 / 08 (bent iron rib & bulkhead flange)

Strict rules:
  - Reuses ONLY existing shared M_FF_* materials (0 new ShaderMaps).
  - Never calls center_xy_and_ground_z0() so pivot aligns with BP_DropPod_C & BP_DebrisActor_01..03 VFX.
  - <= 11,500 tris for CrashSite_Vessel (with 3 UCX hulls); <= 3,500 tris per WreckDebris (with UCX).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_crash_sites.py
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
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

VESSEL_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00" / "vessels"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "qa"

CRASH_LIGHTS = [
    ("Studio_Key_Light", Vector((11.0, +11.0, 9.0)), 3200.0, 7.0),
    ("Studio_Fill_Light", Vector((-10.0, +8.0, 6.0)), 1400.0, 8.0),
    ("Studio_Rim_Light", Vector((-8.0, -10.0, 8.5)), 1800.0, 6.5),
]

DEBRIS_LIGHTS = [
    ("Studio_Key_Light", Vector((9.0, -9.0, 8.5)), 2200.0, 6.5),
    ("Studio_Fill_Light", Vector((-8.0, -6.0, 5.5)), 950.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.0, +8.5, 7.5)), 1300.0, 5.5),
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
    """Create mesh part capping bevel_segments at 1 inside budget."""
    if rot_deg is not None and any(abs(a) > 1e-4 for a in rot_deg):
        rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        piv = Vector(pivot)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(piv) @ rm @ Matrix.Translation(-piv), verts=bm.verts)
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


def build_crash_site_vessel() -> None:
    """Build SM_FF_CrashSite_Vessel replacing world DropPod.uasset."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()

    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # =========================================================================
    # 1. FALLEN FREIGHT HULL ENVELOPE (Y_bl = -3.40 .. +3.90, Z = -0.50 .. +4.00)
    # =========================================================================
    # Charred basalt belly keel (extends down to Z = -0.49m to seat cleanly in tilted terrain)
    parts.append(_part("CS_BellyKeel", mp.bm_box((0.0, +0.15, -0.06), (2.78, 6.20, 0.86)), basalt, col, 0.025))
    for sx in (-1.0, 1.0):
        parts.append(_part(f"CS_SkidRail_{sx}", mp.bm_beam((sx * 1.56, -3.20, +0.08), (sx * 1.56, +3.75, +0.08), 0.22, 0.26), iron, col, 0.015))
        # Side slatted lower fender / skid shield along belly matching DropPod.glb's slatted rail
        parts.append(_part(f"CS_SideFenderLow_{sx}", mp.bm_box((sx * 1.84, +0.20, +0.44), (0.16, 6.75, 0.28)), iron, col, 0.012))
        parts.append(_part(f"CS_SideFenderTop_{sx}", mp.bm_box((sx * 1.86, +0.20, +1.22), (0.14, 6.75, 0.16)), brass, col, 0.010))
        for k in range(7):
            py = -2.65 + k * 0.95
            parts.append(_part(f"CS_SideStanchion_{sx}_{k}", mp.bm_box((sx * 1.82, py, +0.83), (0.18, 0.18, 0.78)), iron, col, 0.010))

    # Octagonal chamfered oak-and-iron horizontal freight hull cylinder along Y_bl (Z center +1.96)
    parts.append(_part("CS_HullCore", mp.bm_cylinder((0.0, +0.25, +1.98), 1.66, 6.50, 8, "Y"), oak, col, 0.025, rot_deg=(0.0, 22.5, 0.0), pivot=(0.0, 0.25, 1.98)))
    parts.append(_part("CS_HullDeckPlank", mp.bm_box((0.0, +0.25, +3.66), (2.20, 6.10, 0.34)), planks, col, 0.018))
    # Dorsal scorched armor scar plates (asymmetric battle damage!)
    parts.append(_part("CS_HullScorchPlate", mp.bm_box((-0.42, -0.60, +3.72), (1.35, 2.40, 0.24), rot_deg=(3.0, -8.0, 4.0)), basalt, col, 0.015))

    # 5 Heavy forged iron fuselage hoop ribs wrapping the horizontal barrel
    for k, ry in enumerate((-2.50, -1.15, +0.25, +1.65, +3.05)):
        parts.append(_part(f"CS_HoopTop_{k}", mp.bm_box((0.0, ry, +3.70), (2.42, 0.24, 0.44)), iron, col, 0.012))
        for sx in (-1.0, 1.0):
            parts.append(_part(f"CS_HoopSide_{k}_{sx}", mp.bm_box((sx * 1.68, ry, +2.05), (0.20, 0.24, 2.15)), iron, col, 0.012))
            parts.append(_part(f"CS_HoopBrassPin_{k}_{sx}", mp.bm_box((sx * 1.76, ry, +2.65), (0.10, 0.14, 0.32)), brass, col, 0.008))

    # Cracked / Canted Guild Brass Armillary Ring arcing cleanly across upper spine (Z = +3.60 .. +4.18 m)
    parts.append(_part(
        "CS_CantedHaloRing",
        mp.bm_tube_ring((+0.08, +0.35, +3.62), 1.48, 1.35, 0.11, 24, "Z"),
        brass,
        col,
        0.0,
        rot_deg=(-14.0, +18.0, +6.0),
        pivot=(+0.08, +0.35, +3.62),
    ))
    parts.append(_part("CS_BeaconBase", mp.bm_cylinder((0.0, +1.85, +3.88), 0.42, 0.26, 8, "Z", radius2=0.28), iron, col, 0.010))
    parts.append(_part("CS_BeaconEmber", mp.bm_cylinder((0.0, +1.85, +3.98), 0.24, 0.12, 8, "Z"), ember, col, 0.005))

    # =========================================================================
    # 2. +Y_bl FRONT RELIQUARY VAULT HATCH & EXACT POWERCONDUIT SOCKET (+0.007, +4.076, +0.469)
    # =========================================================================
    yf = +3.65
    # Flanking heavy iron hatch portal stanchions & top cross-beam
    for sx in (-1.0, 1.0):
        parts.append(_part(f"CS_FrontPillar_{sx}", mp.bm_box((sx * 1.12, yf, +1.85), (0.28, 0.54, 3.10)), iron, col, 0.015))
        parts.append(_part(f"CS_FrontGuard_{sx}", mp.bm_beam((sx * 1.68, yf - 0.10, +1.05), (sx * 1.38, yf + 0.56, +1.55), 0.14, 0.14), iron, col, 0.010))
        for step_z in (0.65, 1.15, 1.65):
            parts.append(_part(f"CS_FrontSideGrip_{sx}_{step_z}", mp.bm_box((sx * 1.38, yf + 0.15, step_z), (0.34, 0.26, 0.10)), brass, col, 0.006))

    # Vault Reliquary Door Recessed Panel (Y_bl = +3.60 .. +3.80, X = [-0.92..+0.92], Z = [+1.15..+2.95])
    parts.append(_part("CS_VaultDoorOak", mp.bm_box((0.0, yf + 0.04, +2.02), (1.76, 0.24, 1.82)), planks, col, 0.014))
    parts.append(_part("CS_VaultFrameBrass", mp.bm_box((0.0, yf + 0.16, +2.86), (1.84, 0.16, 0.16)), brass, col, 0.010))
    parts.append(_part("CS_VaultSillBrass", mp.bm_box((0.0, yf + 0.16, +1.18), (1.84, 0.16, 0.16)), brass, col, 0.010))
    parts.append(_part("CS_VaultCrossBar", mp.bm_box((0.0, yf + 0.17, +2.04), (1.78, 0.10, 0.12)), iron, col, 0.008))
    parts.append(_part("CS_VaultVertBar", mp.bm_box((0.0, yf + 0.17, +2.04), (0.12, 0.085, 1.56)), iron, col, 0.008))
    # 4 Guild Rune Dial Studs on door face (evoking DropPod.glb's 4 circular bolt ports!)
    for sx in (-0.44, +0.44):
        for sz in (+1.68, +2.40):
            parts.append(_part(f"CS_VaultRing_{sx}_{sz}", mp.bm_cylinder((sx, yf + 0.20, sz), 0.19, 0.10, 12, "Y"), iron, col, 0.008))
            parts.append(_part(f"CS_VaultCap_{sx}_{sz}", mp.bm_cylinder((sx, yf + 0.24, sz), 0.11, 0.08, 10, "Y"), brass, col, 0.006))
    # Central Hard-Drive Reliquary Seal & Ember Glow Core
    parts.append(_part("CS_VaultCenterHub", mp.bm_cylinder((0.0, yf + 0.22, +2.04), 0.26, 0.14, 12, "Y"), brass, col, 0.008))
    parts.append(_part("CS_VaultEmberCore", mp.bm_cylinder((0.0, yf + 0.28, +2.04), 0.13, 0.08, 10, "Y"), ember, col, 0.004))

    # EXACT PowerConnection2 Socket Drum & Arcane Conduit Pylon at Blender (+0.0071, +4.0764, +0.4693)
    px_c, py_c, pz_c = +0.0071, +4.0764, +0.4693
    parts.append(_part("CS_ConduitPlinth", mp.bm_box((0.0, +3.72, +0.48), (1.42, 0.72, 0.88)), iron, col, 0.015))
    parts.append(_part("CS_ConduitDrum", mp.bm_cylinder((px_c, py_c - 0.10, pz_c), 0.36, 0.42, 12, "Y"), brass, col, 0.010))
    parts.append(_part("CS_ConduitCopperCore", mp.bm_cylinder((px_c, py_c + 0.04, pz_c), 0.22, 0.22, 12, "Y"), copper, col, 0.006))
    parts.append(_part("CS_ConduitEmberRing", mp.bm_cylinder((px_c, py_c + 0.12, pz_c), 0.14, 0.10, 10, "Y"), ember, col, 0.004))
    parts.append(_part("CS_FrontNoseBumper", mp.bm_box((0.0, +4.16, +0.16), (2.56, 0.32, 0.32)), basalt, col, 0.016))

    # =========================================================================
    # 3. -Y_bl AFT BULKHEAD & TWISTED OAK/IRON CRASH CAGE (Y_bl = -3.48 .. -2.50 m)
    # =========================================================================
    yb = -3.10
    parts.append(_part("CS_AftBulkhead", mp.bm_box((0.0, yb + 0.15, +1.72), (2.25, 0.55, 2.55)), oak, col, 0.016))
    parts.append(_part("CS_AftIronFrame", mp.bm_box((0.0, yb - 0.05, +1.65), (1.92, 0.26, 2.20)), iron, col, 0.012))
    # External bent crash-cage cross beams (matching droppod_minusY.png silhouette!)
    parts.append(_part("CS_AftCageLow", mp.bm_beam((-1.78, -3.38, +0.26), (+1.78, -3.30, +0.22), 0.20, 0.22), iron, col, 0.012))
    parts.append(_part("CS_AftCageTop", mp.bm_beam((-1.76, -3.32, +3.32), (+1.76, -3.40, +3.24), 0.20, 0.22), iron, col, 0.012))
    for sx in (-1.0, 1.0):
        parts.append(_part(f"CS_AftCagePost_{sx}", mp.bm_beam((sx * 1.72, -3.36, +0.26), (sx * 1.66, -3.34, +3.26), 0.20, 0.20), iron, col, 0.010))
        parts.append(_part(f"CS_AftCageDiag_{sx}", mp.bm_beam((sx * 1.70, -3.36, +0.34), (sx * 1.24, -2.85, +3.20), 0.14, 0.14), oak, col, 0.008))

    # 3 UCX Convex Collision Hulls
    ucx_boxes = [
        ("UCX_SM_FF_CrashSite_Vessel_01", (0.0, +0.20, +1.82), (3.45, 6.75, 4.10)),
        ("UCX_SM_FF_CrashSite_Vessel_02", (0.0, +3.80, +1.10), (2.75, 0.90, 2.25)),
        ("UCX_SM_FF_CrashSite_Vessel_03", (0.0, -2.95, +1.70), (3.40, 1.00, 3.20)),
    ]

    cam_loc = Vector((+8.8, +8.8, +5.4))
    target = Vector((0.0, +0.40, +1.70))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CrashSite_Vessel",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=CRASH_LIGHTS,
        blend_out=VESSEL_BLEND_DIR / "SM_FF_CrashSite_Vessel.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CrashSite_Vessel.fbx",
        icon_256=ICON_DIR / "T_Icon_CrashSite_Vessel_256.png",
        icon_512=ICON_DIR / "T_Icon_CrashSite_Vessel_512.png",
        cam_lens=42.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_CrashSite_Vessel.png",
    )


def _make_wreck_01(mats: dict[str, bpy.types.Material], col: bpy.types.Collection):
    """SM_FF_WreckDebris_01: Shattered large curved oak-and-iron starboard hull rib section
    matching Spaceship_Debris_01 footprint X=[-4.2..+2.0], Y=[-2.9..+5.0], Z=[-1.6..+2.6]."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    # Main tilted shattered bulkhead deck
    parts.append(_part("WD1_MainHullSlab", mp.bm_box((-1.10, +0.85, +0.45), (3.85, 6.40, 0.56), rot_deg=(12.0, -24.0, 14.0)), oak, col, 0.025))
    parts.append(_part("WD1_CharredArmor", mp.bm_box((-1.35, +1.10, +0.82), (2.90, 5.10, 0.34), rot_deg=(12.0, -24.0, 14.0)), basalt, col, 0.020))
    parts.append(_part("WD1_DeckPlanks", mp.bm_box((-0.65, +0.40, +0.20), (3.20, 4.60, 0.28), rot_deg=(8.0, -18.0, 10.0)), planks, col, 0.015))

    # 4 Sweeping wrought-iron fuselage ribs + cross-ties rising to Z=+2.35m (anchoring Niagara sparks!)
    for k, py in enumerate((-1.80, -0.10, +1.60, +3.30)):
        parts.append(_part(f"WD1_HullRib_{k}", mp.bm_beam((-2.95, py, -0.85), (-0.15, py + 0.35, +2.35), 0.22, 0.28), iron, col, 0.014))
        parts.append(_part(f"WD1_BrassBracket_{k}", mp.bm_box((-1.65, py + 0.15, +0.95), (0.36, 0.32, 0.44), rot_deg=(12.0, -24.0, 14.0)), brass, col, 0.010))
    parts.append(_part("WD1_SpineTie", mp.bm_beam((-0.50, -1.75, +1.92), (-0.15, +3.65, +2.22), 0.18, 0.20), iron, col, 0.012))

    # Solidly anchored torn outrigger beams extending into (-4.0, -0.6, +1.65) and (+1.6, +4.4, +1.2)
    parts.append(_part("WD1_OutriggerL", mp.bm_beam((-1.85, +0.35, +0.55), (-4.05, -0.60, +1.65), 0.24, 0.24), iron, col, 0.012))
    parts.append(_part("WD1_OutriggerR", mp.bm_beam((-0.85, +1.65, +0.48), (+1.65, +4.45, +1.20), 0.24, 0.24), oak, col, 0.012))
    parts.append(_part("WD1_OutriggerCollarR", mp.bm_box((-0.15, +2.45, +0.72), (0.42, 0.42, 0.38), rot_deg=(10.0, -18.0, 22.0)), brass, col, 0.010))
    parts.append(_part("WD1_EmberRift", mp.bm_box((-2.25, +0.30, +0.55), (0.85, 0.45, 0.26), rot_deg=(10.0, -22.0, 28.0)), ember, col, 0.008))

    ucx = [
        ("UCX_SM_FF_WreckDebris_01_01", (-1.10, +0.95, +0.55), (5.20, 6.90, 3.20)),
    ]
    return parts, ucx, Vector((+7.8, -8.5, +5.8)), Vector((-1.0, +0.8, +0.5))


def _make_wreck_02(mats: dict[str, bpy.types.Material], col: bpy.types.Collection):
    """SM_FF_WreckDebris_02: Fractured Guild Brass Armillary Ring & louvered oak/iron cowling
    matching Spaceship_Debris_02 X=[-0.95..+1.50], Y=[-2.9..+1.45], Z=[-1.15..+1.15]."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    parts.append(_part("WD2_CowlFrame", mp.bm_box((+0.25, -0.75, -0.15), (1.75, 3.60, 0.90), rot_deg=(-14.0, +18.0, -8.0)), iron, col, 0.020))
    parts.append(_part("WD2_OakRibSlab", mp.bm_box((+0.15, -0.60, +0.35), (1.50, 3.10, 0.46), rot_deg=(-14.0, +18.0, -8.0)), planks, col, 0.015))
    parts.append(_part("WD2_ScorchShield", mp.bm_box((+0.55, -1.25, +0.62), (1.10, 1.90, 0.22), rot_deg=(-10.0, +24.0, -14.0)), basalt, col, 0.014))

    # Transverse oak & iron louver slats along the cowling flank + brass clamp rails
    for k, ly in enumerate((-2.00, -1.20, -0.40, +0.40)):
        parts.append(_part(f"WD2_CowlStrap_{k}", mp.bm_box((+0.22, ly, +0.18), (1.82, 0.16, 0.62), rot_deg=(-14.0, +18.0, -8.0)), oak, col, 0.010))
    parts.append(_part("WD2_BrassSideRail", mp.bm_beam((-0.58, -2.30, -0.02), (-0.42, +0.85, +0.68), 0.12, 0.14), brass, col, 0.008))

    # Smooth 28-segment concentric Brass Armillary Ring seated solidly in the cowling
    parts.append(_part(
        "WD2_BrokenHalo",
        mp.bm_tube_ring((+0.28, -0.82, +0.36), 1.12, 0.94, 0.14, 28, "Z"),
        brass,
        col,
        0.0,
        rot_deg=(48.0, -25.0, +18.0),
        pivot=(+0.28, -0.82, +0.36),
    ))
    parts.append(_part("WD2_CopperConduit", mp.bm_cylinder((+0.48, -1.42, +0.38), 0.14, 1.45, 10, "Y"), copper, col, 0.006, rot_deg=(0.0, 0.0, 16.0), pivot=(0.48, -1.42, 0.38)))
    parts.append(_part("WD2_EmberCrystal", mp.bm_cylinder((+0.45, -1.35, +0.52), 0.16, 0.26, 8, "Z"), ember, col, 0.005))

    ucx = [
        ("UCX_SM_FF_WreckDebris_02_01", (+0.25, -0.75, +0.05), (2.30, 3.90, 2.00)),
    ]
    return parts, ucx, Vector((+5.0, -5.0, +3.6)), Vector((+0.25, -0.75, +0.10))


def _make_wreck_03(mats: dict[str, bpy.types.Material], col: bpy.types.Collection):
    """SM_FF_WreckDebris_03: Crushed wrought-iron & brass arresting-rune thruster bell on charred oak truss
    matching Spaceship_Debris_03 X=[-1.15..+0.90], Y=[-1.22..+1.18], Z=[-0.88..+0.76]."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    # Lower structural oak truss beam staying strictly beneath the bell housing (no intersection across opening!)
    parts.append(_part("WD3_TrussBeam", mp.bm_beam((-1.05, +0.88, -0.48), (+0.65, -0.05, -0.26), 0.28, 0.26), oak, col, 0.015))
    parts.append(_part("WD3_CradleIron", mp.bm_box((0.0, 0.0, -0.26), (1.35, 1.45, 0.42), rot_deg=(8.0, -14.0, 22.0)), iron, col, 0.014))
    # Tilted arresting-rune bell mouth seated above cradle facing toward (+0.42, -1.00, -0.19) fire spot
    # Rotate ALL coaxial bell pieces around the SAME bell pivot so the brass rim & ember core lock coaxially!
    bell_piv = (+0.10, -0.35, +0.14)
    bell_rot = (-12.0, +10.0, -24.0)
    parts.append(_part("WD3_BellCone", mp.bm_cylinder((+0.10, -0.35, +0.14), 0.34, 0.88, 12, "Y", radius2=0.52), basalt, col, 0.012, rot_deg=bell_rot, pivot=bell_piv))
    parts.append(_part("WD3_BellStrapIron", mp.bm_tube_ring((+0.10, -0.22, +0.14), 0.50, 0.36, 0.14, 12, "Y"), iron, col, 0.0, rot_deg=bell_rot, pivot=bell_piv))
    parts.append(_part("WD3_BellBrassLip", mp.bm_tube_ring((+0.10, -0.78, +0.14), 0.58, 0.44, 0.12, 12, "Y"), brass, col, 0.0, rot_deg=bell_rot, pivot=bell_piv))
    parts.append(_part("WD3_BellRuneCore", mp.bm_cylinder((+0.10, -0.80, +0.14), 0.30, 0.14, 10, "Y", radius2=0.22), ember, col, 0.005, rot_deg=bell_rot, pivot=bell_piv))

    ucx = [
        ("UCX_SM_FF_WreckDebris_03_01", (-0.10, -0.05, -0.05), (1.95, 2.25, 1.45)),
    ]
    return parts, ucx, Vector((+3.8, -3.8, +2.6)), Vector((-0.10, -0.05, 0.0))


def _make_wreck_04(mats: dict[str, bpy.types.Material], col: bpy.types.Collection):
    """SM_FF_WreckDebris_04: Fallen bent wrought-iron & oak bulkhead rib + brass flange plate
    matching Spaceship_Debris_04 X=[-0.95..+0.90], Y=[-0.84..+1.04], Z=[-0.28..+0.12]."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    basalt = mats["M_FF_DarkBasalt"]

    parts: list[bpy.types.Object] = []
    parts.append(_part("WD4_ArmL", mp.bm_beam((-0.88, -0.58, -0.08), (-0.05, +0.92, -0.06), 0.20, 0.16), iron, col, 0.012))
    parts.append(_part("WD4_ArmR", mp.bm_beam((-0.05, +0.92, -0.06), (+0.85, -0.45, -0.10), 0.20, 0.16), iron, col, 0.012))
    parts.append(_part("WD4_OakCross", mp.bm_beam((-0.62, +0.08, -0.04), (+0.62, +0.16, -0.04), 0.22, 0.12), oak, col, 0.010))
    parts.append(_part("WD4_BrassFlange", mp.bm_box((-0.04, +0.86, -0.05), (0.36, 0.30, 0.22), rot_deg=(0.0, 0.0, 12.0)), brass, col, 0.010))
    parts.append(_part("WD4_BrassBoltCap", mp.bm_cylinder((-0.04, +0.86, +0.07), 0.09, 0.06, 8, "Z"), iron, col, 0.005))
    parts.append(_part("WD4_EndCollarL", mp.bm_box((-0.56, +0.06, -0.04), (0.14, 0.28, 0.16)), iron, col, 0.008))
    parts.append(_part("WD4_EndCollarR", mp.bm_box((+0.56, +0.14, -0.04), (0.14, 0.28, 0.16)), iron, col, 0.008))
    parts.append(_part("WD4_ScorchCap", mp.bm_box((+0.42, -0.15, -0.08), (0.38, 0.44, 0.14), rot_deg=(4.0, -5.0, -18.0)), basalt, col, 0.008))

    ucx = [
        ("UCX_SM_FF_WreckDebris_04_01", (0.0, +0.15, -0.08), (1.80, 1.75, 0.34)),
    ]
    return parts, ucx, Vector((+2.8, -2.8, +2.0)), Vector((0.0, +0.12, -0.06))


def main() -> int:
    build_crash_site_vessel()

    for idx, builder in (
        (1, _make_wreck_01),
        (2, _make_wreck_02),
        (3, _make_wreck_03),
        (4, _make_wreck_04),
    ):
        name = f"SM_FF_WreckDebris_0{idx}"
        bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
        col = toolkit._get_or_create_collection("Export_Model")
        mats = mp.ensure_t2_materials()
        parts, ucx_boxes, cam_loc, target = builder(mats, col)
        mp.finalize_and_export_hero(
            mesh_name=name,
            parts=parts,
            ucx_boxes=ucx_boxes,
            export_col=col,
            mat_ucx=mats["M_FF_WroughtIron"],
            cam_loc=cam_loc,
            target=target,
            lights=DEBRIS_LIGHTS,
            blend_out=VESSEL_BLEND_DIR / f"{name}.blend",
            fbx_out=EXPORT_DIR / f"{name}.fbx",
            cam_lens=45.0,
            texels_per_meter=0.45,
            qa_out=QA_DIR / f"QA_{name}.png",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
