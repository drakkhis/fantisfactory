#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Scholar's Study (MAM) Eldritch Buildables (Wave 4b):
  - SM_FF_DimensionalRiftVault -> Build_CentralStorage_C (SM_CentralStorage_01 + SOCKET_MercerLoc)
  - SM_FF_VoidPrivy            -> Build_PortalPotty_C (SM_PortalPotty_01)

Coordinate & Invariant Rules:
  - NEVER call center_xy_and_ground_z0 on either buildable (preserve exact vanilla pivot,
    MercerLoc=(0.0, -1.054, +3.541), +Y conveyor intake on RiftVault, -Y open doorway on VoidPrivy).
  - Inset M_FF_PortVoid plane inside the +Y conveyor intake archway of SM_FF_DimensionalRiftVault.
  - Strictly <= 12,000 tris for RiftVault and <= 6,000 tris for VoidPrivy; only existing M_FF_* / MI_FF_* materials.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_eldritch_buildables.py
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

MESH_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ICON_DIR.mkdir(parents=True, exist_ok=True)
BLEND_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

LIGHTS = [
    ("Studio_Key_Light", Vector((9.5, 9.0, 10.5)), 2400.0, 5.5),
    ("Studio_Fill_Light", Vector((-9.0, 6.5, 6.5)), 1050.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.5, -9.5, 9.5)), 1450.0, 5.5),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def build_dimensional_rift_vault() -> None:
    """
    Arcane Basalt & Brass Reliquary Vault (Build_CentralStorage_C / SM_CentralStorage_01).
    Envelope: X=[-2.37..2.37], Y=[-4.65..5.12], Z=[0..4.27].
    MercerLoc socket: (0.0, -1.054, +3.541) above obsidian dome crown.
    Conveyor intake archway: +Y (Y=+4.65..+5.12, centered X=0, Z=1.65), recessed M_FF_PortVoid at Y=+4.35.
    """
    col, mats = _setup_scene()
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mahogany = mats["M_FF_Mahogany"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Stepped foundation plinth (Z=0.00..0.46, X=[-2.34..+2.34], Y=[-4.58..+4.75])
    parts.append(mp.create_part("Rift_FootSlab", mp.bm_box((0.0, +0.08, 0.14), (4.68, 9.24, 0.28)), basalt, col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("Rift_UpperPlinth", mp.bm_box((0.0, -0.05, 0.37), (4.24, 8.70, 0.20)), stone, col, 0.02, bevel_segments=1))

    # 2. Main vaulted basalt reliquary nave (Z=0.46..2.86)
    parts.append(mp.create_part("Rift_NaveCore", mp.bm_box((0.0, -0.15, 1.66), (3.58, 8.10, 2.40)), basalt, col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("Rift_GirdleBelt", mp.bm_box((0.0, -0.15, 1.56), (3.72, 8.24, 0.22)), iron, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Rift_CorniceTrim", mp.bm_box((0.0, -0.15, 2.86), (3.86, 8.38, 0.24)), brass, col, 0.018, bevel_segments=1))

    # Vaulted gable / pitched roof deck (Z=2.96..3.26) stopping clear of dome pedestal (bm_frustum takes HALF-extents!)
    parts.append(mp.create_part("Rift_RoofDeck", mp.bm_frustum(2.96, 3.24, 1.92, 4.16, 1.61, 3.82, cy=-0.15), basalt, col, 0.02, bevel_segments=1))

    # 3. 4 pairs of stepped side buttresses + vertical Astral Violet rune conduits
    buttress_ys = (-3.55, -1.25, +1.05, +3.35)
    for idx, by in enumerate(buttress_ys):
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"Rift_ButtressLower_{idx}_{sx}", mp.bm_box((sx * 1.98, by, 1.15), (0.64, 0.68, 1.38)), basalt, col, 0.018, bevel_segments=1))
            parts.append(mp.create_part(f"Rift_ButtressUpper_{idx}_{sx}", mp.bm_box((sx * 1.88, by, 2.26), (0.48, 0.56, 0.92)), stone, col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"Rift_ButtressBand_{idx}_{sx}", mp.bm_box((sx * 1.92, by, 1.82), (0.58, 0.64, 0.14)), brass, col, 0.01))
            parts.append(mp.create_part(f"Rift_ButtressFinial_{idx}_{sx}", mp.bm_cylinder((sx * 1.88, by, 2.86), 0.16, 0.34, 8, "Z", radius2=0.05), gold, col, 0.01))
        # Overarching brass roof ribs spanning X across each bay
        parts.append(mp.create_part(f"Rift_RoofRib_{idx}", mp.bm_box((0.0, by, 3.26), (3.28, 0.24, 0.14)), brass, col, 0.012, bevel_segments=1))

    # Recessed tall lancet violet rune conduits in each bay between buttresses
    bay_ys = (-2.40, -0.10, +2.20)
    for bidx, by in enumerate(bay_ys):
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"Rift_RuneFrame_{bidx}_{sx}", mp.bm_box((sx * 1.80, by, 1.72), (0.14, 1.10, 1.72)), iron, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"Rift_RuneCore_{bidx}_{sx}", mp.bm_box((sx * 1.84, by, 1.74), (0.08, 0.24, 1.34)), violet, col, 0.008))
            parts.append(mp.create_part(f"Rift_RuneWood_{bidx}_{sx}", mp.bm_box((sx * 1.835, by, 1.00), (0.12, 0.86, 0.22)), mahogany, col, 0.008))

    # 4. Rear apse facade (-Y=-4.10..-4.63, strictly within vanilla Y>=-4.65 envelope)
    parts.append(mp.create_part("Rift_RearApse", mp.bm_cylinder((0.0, -3.95, 1.66), 0.68, 2.42, 8, "Z"), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Rift_RearDome", mp.bm_cylinder((0.0, -3.95, 3.16), 0.70, 0.62, 8, "Z", radius2=0.30), brass, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Rift_RearSigil", mp.bm_cylinder((0.0, -4.56, 1.72), 0.32, 0.12, 12, "Y"), violet, col, 0.01))

    # 5. Stepped Obsidian Dome Crown centered at (0.0, -1.054) beneath SOCKET_MercerLoc=(0.0, -1.054, +3.541)
    my = -1.054
    parts.append(mp.create_part("Rift_DrumBase", mp.bm_cylinder((0.0, my, 3.00), 1.48, 0.36, 12, "Z", radius2=1.34), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Rift_DrumRing", mp.bm_cylinder((0.0, my, 3.22), 1.22, 0.14, 12, "Z", radius2=1.10), brass, col, 0.012, bevel_segments=1))
    # Cradle pedestal stops at Z=3.32 with shallow saucer top, leaving clean air gap around sphere center Z=3.541
    parts.append(mp.create_part("Rift_CradleGlow", mp.bm_cylinder((0.0, my, 3.30), 0.42, 0.08, 16, "Z"), violet, col, 0.006))
    parts.append(mp.create_part("Rift_CradleHalo", mp.bm_tube_ring((0.0, my, 3.28), 0.78, 0.54, 0.14, 16, "Z"), gold, col, 0.01))
    # 4 splayed brass-and-iron focus claws arcing up around the MercerLoc sphere (at radius ~0.64..0.72, top <= Z=4.16)
    for c_idx in range(4):
        ang = math.radians(45.0 + 90.0 * c_idx)
        cx, cy = math.cos(ang), math.sin(ang)
        p0 = (0.88 * cx, my + 0.88 * cy, 3.26)
        p1 = (0.76 * cx, my + 0.76 * cy, 3.74)
        p2 = (0.56 * cx, my + 0.56 * cy, 4.10)
        parts.append(mp.create_part(f"Rift_ClawL_{c_idx}", mp.bm_beam(p0, p1, 0.14, 0.14), iron, col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"Rift_ClawU_{c_idx}", mp.bm_beam(p1, p2, 0.12, 0.08), gold, col, 0.01, bevel_segments=1))
        parts.append(mp.create_part(f"Rift_ClawTip_{c_idx}", mp.bm_cylinder(p2, 0.075, 0.12, 8, "Z", radius2=0.02), violet, col, 0.006))

    # 6. Forward Spire/Lantern Crest near +Y roof brow (X=0, Y=+2.35, Z=3.24..4.18) balancing silhouette
    parts.append(mp.create_part("Rift_FrontCrestBase", mp.bm_cylinder((0.0, +2.45, 3.36), 0.52, 0.42, 8, "Z", radius2=0.40), basalt, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Rift_FrontCrestSpire", mp.bm_cylinder((0.0, +2.45, 3.84), 0.34, 0.62, 8, "Z", radius2=0.06), brass, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Rift_FrontCrestGem", mp.bm_cylinder((0.0, +2.45, 3.68), 0.24, 0.18, 8, "Z"), violet, col, 0.008))

    # 7. Conveyor Intake Archway at +Y (Y=+4.65..+5.12, centered X=0, Z=1.65) + Recessed PortVoid
    parts.append(mp.create_part("Rift_PortApron", mp.bm_box((0.0, +4.65, 0.50), (2.78, 0.90, 0.96)), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Rift_PortSill", mp.bm_box((0.0, +4.78, 1.00), (2.28, 0.64, 0.14)), brass, col, 0.012, bevel_segments=1))
    for sx in (-1.08, +1.08):
        parts.append(mp.create_part(f"Rift_PortJamb_{sx:.2f}", mp.bm_box((sx, +4.72, 1.66), (0.34, 0.72, 1.32)), iron, col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"Rift_PortPier_{sx:.2f}", mp.bm_box((sx * 1.12, +4.92, 1.56), (0.28, 0.36, 1.48)), brass, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Rift_PortLintel", mp.bm_box((0.0, +4.74, 2.38), (2.56, 0.74, 0.28)), iron, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Rift_PortHoodRoof", mp.bm_frustum(2.48, 2.86, 1.26, 0.38, 0.75, 0.34, cy=+4.74), brass, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Rift_PortKeystone", mp.bm_box((0.0, +5.04, 2.42), (0.32, 0.14, 0.36)), violet, col, 0.008))

    # Recessed matte-black PortVoid inset inside +Y intake hood (never stone/metal/ember backplate)
    mp.add_port_void_plane(
        parts,
        "Rift_PortVoid_PY",
        (0.0, +4.35, 1.65),
        1.86,
        1.22,
        "+Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )

    _check_budget("SM_FF_DimensionalRiftVault", parts, 12000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_DimensionalRiftVault",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_DimensionalRiftVault_Main", (0.0, -0.05, 1.72), (4.48, 8.95, 3.44)),
            ("UCX_SM_FF_DimensionalRiftVault_Crown", (0.0, my, 3.65), (2.40, 2.40, 1.05)),
        ],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((7.8, 9.8, 6.2)),
        target=Vector((0.0, 0.4, 1.95)),
        lights=LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_DimensionalRiftVault.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_DimensionalRiftVault.fbx",
        icon_256=ICON_DIR / "T_Icon_DimensionalRiftVault_256.png",
        icon_512=ICON_DIR / "T_Icon_DimensionalRiftVault_512.png",
        cam_lens=42.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_DimensionalRiftVault.png",
        sockets=[("MercerLoc", (0.0, -1.054, 3.541))],
    )


def build_void_privy() -> None:
    """
    Medieval Oak & Wrought-Iron Rift Sanctuary Outhouse (Build_PortalPotty_C / SM_PortalPotty_01).
    Envelope: X=[-1.12..1.12], Y=[-1.05..1.18], Z=[0..3.68].
    Vanilla SCS coordinate contract (UE -> Blender: (+x/100, -y/100, +z/100)):
      - Open walk-in doorway on -Y (UE +Y): X=[-0.56..+0.56], Z=[0.12..2.46]
      - SpawnPointComponent (FGPlayerStartRespawnPoint): (0.0, -0.25, 1.488) facing -Y
      - SinkProximityVolume: X=[-0.40..+0.40], Y=[-0.65..+0.15], Z=[0.20..0.80]
      - SinkInteractionSnapTarget: (-0.079, -0.25, 0.125) facing -X
      - SinkInteractionVolume (-X wall): X=[-1.05..-0.65], Y=[-0.55..+0.05], Z=[1.10..1.70]
      - NS_Hub_Faucet water jet: (-0.858, -0.25, 1.33)
      - ToiletSpawnLocation (+Y back wall): (0.0, +0.50, 0.40)
      - PointLight: (0.0, +0.20, 2.50) (interior ceiling at Z=2.60)
    """
    col, mats = _setup_scene()
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    mahogany = mats["M_FF_Mahogany"]
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    cy = +0.06
    # 1. Low Walkable Floor Plinth (Z_top=0.12 matching SinkInteractionSnapTarget Z=0.125 & vanilla floor 0.11) + -Y doorstep
    parts.append(mp.create_part("Privy_FootPlinth", mp.bm_box((0.0, cy, 0.04), (2.04, 2.04, 0.08)), basalt, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Privy_FloorDeck", mp.bm_box((0.0, cy, 0.10), (1.92, 1.92, 0.04)), planks, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Privy_DoorStep", mp.bm_box((0.0, -1.00, 0.045), (1.24, 0.24, 0.09)), stone, col, 0.012, bevel_segments=1))

    # 2. Corner Timber Posts + Wrought-Iron Bases (Z=[0.12..2.60], height=2.48)
    for sx in (-0.94, +0.94):
        for sy in (-0.90, +0.98):
            parts.append(mp.create_part(f"Privy_Post_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 1.36), (0.16, 0.16, 2.48)), mahogany, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"Privy_PostBase_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.24), (0.18, 0.18, 0.24)), iron, col, 0.008))

    # 3. Solid Back (+Y) and Side (-X / +X) Plank Walls (Z=[0.12..2.58], interior clear X=[-0.91..+0.91], Y=[-0.84..+0.92])
    parts.append(mp.create_part("Privy_WallBack", mp.bm_box((0.0, +0.98, 1.35), (1.90, 0.12, 2.46)), planks, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_WallLeft", mp.bm_box((-0.96, cy, 1.35), (0.10, 1.88, 2.46)), planks, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_WallRight", mp.bm_box((+0.96, cy, 1.35), (0.10, 1.88, 2.46)), planks, col, 0.012, bevel_segments=1))

    # Exterior horizontal wrought-iron strap braces on -X, +X, and +Y walls
    for bz in (0.72, 2.04):
        parts.append(mp.create_part(f"Privy_StrapBack_{bz}", mp.bm_box((0.0, +1.045, bz), (1.92, 0.04, 0.10)), iron, col, 0.008))
        for sx_side in (-1.0, 1.0):
            wx = sx_side * 1.015
            parts.append(mp.create_part(f"Privy_StrapSide_{sx_side}_{bz}", mp.bm_box((wx, cy, bz), (0.04, 1.90, 0.10)), iron, col, 0.008))

    # Small gothic violet slit windows on +X side wall and upper +Y back wall (strictly avoiding -X interior sink wall)
    parts.append(mp.create_part("Privy_WindowRim_Right", mp.bm_box((+1.01, cy, 1.56), (0.05, 0.34, 0.44)), iron, col, 0.008))
    parts.append(mp.create_part("Privy_WindowGlow_Right", mp.bm_box((+1.02, cy, 1.56), (0.04, 0.20, 0.30)), violet, col, 0.005))
    parts.append(mp.create_part("Privy_WindowRim_Back", mp.bm_box((0.0, +1.045, 2.02), (0.34, 0.05, 0.36)), iron, col, 0.008))
    parts.append(mp.create_part("Privy_WindowGlow_Back", mp.bm_box((0.0, +1.055, 2.02), (0.20, 0.04, 0.22)), violet, col, 0.005))

    # 4. Open Front (-Y) Doorway Frame (clear opening X=[-0.56..+0.56], Z=[0.12..2.46])
    parts.append(mp.create_part("Privy_FrontPillarL", mp.bm_box((-0.75, -0.90, 1.35), (0.38, 0.12, 2.46)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_FrontPillarR", mp.bm_box((+0.75, -0.90, 1.35), (0.38, 0.12, 2.46)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_DoorLintel", mp.bm_box((0.0, -0.90, 2.54), (1.88, 0.14, 0.16)), mahogany, col, 0.012, bevel_segments=1))

    # Brass Crest Medallion mounted proud on front -Y gable fascia (gable front at Y=-1.00)
    parts.append(mp.create_part("Privy_CrestPlate", mp.bm_cylinder((0.0, -1.03, 2.74), 0.24, 0.06, 10, "Y"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_CrestRing", mp.bm_tube_ring((0.0, -1.06, 2.74), 0.21, 0.13, 0.05, 10, "Y"), gold, col, 0.0))
    parts.append(mp.create_part("Privy_CrestGem", mp.bm_cylinder((0.0, -1.07, 2.74), 0.10, 0.04, 8, "Y"), violet, col, 0.0))

    # Swung-open oak privy door hinged on front-right (+X, -Y) jamb swinging wide outward (stays strictly X >= +0.58; NO UCX!)
    hinge_x, hinge_y = +0.58, -0.96
    door_ang = math.radians(-30.0)
    ca, sa = math.cos(door_ang), math.sin(door_ang)
    door_cx = hinge_x + 0.31 * ca
    door_cy = hinge_y + 0.31 * sa
    door = mp.create_part("Privy_OpenDoor", mp.bm_box((0.0, 0.0, 0.0), (0.62, 0.07, 2.18)), oak, col, 0.01, bevel_segments=1)
    door.location = Vector((door_cx, door_cy, 1.24))
    door.rotation_euler = Euler((0.0, 0.0, door_ang), "XYZ")
    parts.append(door)
    for hz in (0.68, 1.82):
        strap = mp.create_part(f"Privy_DoorHinge_{hz:.2f}", mp.bm_box((0.0, 0.0, 0.0), (0.50, 0.10, 0.09)), iron, col, 0.006)
        strap.location = Vector((hinge_x + 0.27 * ca, hinge_y + 0.27 * sa, hz))
        strap.rotation_euler = Euler((0.0, 0.0, door_ang), "XYZ")
        parts.append(strap)
    handle = mp.create_part("Privy_DoorRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.06, 0.036, 0.028, 10, "Y"), brass, col, 0.0)
    handle.location = Vector((hinge_x + 0.50 * ca + 0.05 * sa, hinge_y + 0.50 * sa - 0.05 * ca, 1.18))
    handle.rotation_euler = Euler((0.0, 0.0, door_ang), "XYZ")
    parts.append(handle)

    # 5. Interior -X Wall Hand-Washing Basin & Brass Spigot (aligned to NS_Hub_Faucet (-0.858,-0.25,1.33) & SinkInteractionVolume)
    parts.append(mp.create_part("Privy_SinkBasin", mp.bm_box((-0.78, -0.25, 0.94), (0.26, 0.50, 0.16)), stone, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Privy_SinkBowl", mp.bm_box((-0.77, -0.25, 1.025), (0.18, 0.38, 0.03)), basalt, col, 0.006))
    parts.append(mp.create_part("Privy_SinkCorbel", mp.bm_box((-0.84, -0.25, 0.78), (0.14, 0.24, 0.18)), stone, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Privy_FaucetPlate", mp.bm_box((-0.895, -0.25, 1.33), (0.03, 0.18, 0.24)), brass, col, 0.005))
    parts.append(mp.create_part("Privy_FaucetSpout", mp.bm_cylinder((-0.845, -0.25, 1.35), 0.022, 0.11, 10, "X"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_FaucetTip", mp.bm_cylinder((-0.80, -0.25, 1.33), 0.020, 0.05, 10, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_FaucetHandle", mp.bm_cylinder((-0.87, -0.17, 1.35), 0.018, 0.06, 8, "X"), gold, col, 0.0))

    # 6. Interior +Y Back Wall Void Rift Throne / Privy Seat (aligned to ToiletSpawnLocation (0.0,+0.50,0.40))
    parts.append(mp.create_part("Privy_BenchBody", mp.bm_box((0.0, +0.66, 0.36), (0.88, 0.52, 0.48)), oak, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Privy_BenchRim", mp.bm_tube_ring((0.0, +0.62, 0.635), 0.28, 0.18, 0.07, 14, "Z"), basalt, col, 0.0))
    parts.append(mp.create_part("Privy_RiftBasin", mp.bm_cylinder((0.0, +0.62, 0.615), 0.18, 0.05, 14, "Z"), violet, col, 0.0))
    parts.append(mp.create_part("Privy_CisternTank", mp.bm_box((0.0, +0.82, 1.56), (0.58, 0.20, 0.40)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_CisternBand", mp.bm_box((0.0, +0.82, 1.56), (0.60, 0.22, 0.08)), iron, col, 0.006))
    parts.append(mp.create_part("Privy_FlushPipe", mp.bm_cylinder((0.0, +0.84, 1.00), 0.032, 0.76, 10, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_PullChain", mp.bm_cylinder((+0.26, +0.76, 1.16), 0.012, 0.48, 8, "Z"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_PullHandle", mp.bm_cylinder((+0.26, +0.76, 0.90), 0.025, 0.08, 8, "Z"), gold, col, 0.0))
    parts.append(mp.create_part("Privy_VentPipe", mp.bm_cylinder((+0.78, +0.80, 1.56), 0.07, 2.04, 10, "Z"), brass, col, 0.0))

    # 7. High Gabled Timber Roof + Iron Ridge + Brass Finial (ceiling Z=2.60 clears PointLight 2.50 & SpawnPoint 2.39; peak <= 3.68)
    parts.append(mp.create_part("Privy_GableBase", mp.bm_box((0.0, cy, 2.66), (2.16, 2.12, 0.12)), mahogany, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofLower", mp.bm_frustum(2.70, 3.12, 1.06, 1.04, 0.96, 0.50, cx=0.0, cy=cy), planks, col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofUpper", mp.bm_frustum(3.10, 3.36, 0.96, 0.50, 0.90, 0.12, cx=0.0, cy=cy), iron, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Privy_RidgeCap", mp.bm_box((0.0, cy, 3.38), (1.84, 0.16, 0.12)), brass, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofFinial", mp.bm_cylinder((0.0, cy, 3.55), 0.11, 0.26, 8, "Z", radius2=0.025), gold, col, 0.0))
    parts.append(mp.create_part("Privy_RoofJewel", mp.bm_cylinder((0.0, cy, 3.47), 0.08, 0.09, 8, "Z"), violet, col, 0.0))

    _check_budget("SM_FF_VoidPrivy", parts, 6000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_VoidPrivy",
        parts=parts,
        ucx_boxes=[
            ("UCX_SM_FF_VoidPrivy_01", (0.0, cy, 0.06), (2.04, 2.04, 0.12)),         # Floor plinth Z=[0.00..0.12]
            ("UCX_SM_FF_VoidPrivy_02", (0.0, +0.98, 1.36), (2.04, 0.24, 2.48)),      # Back +Y wall Y=[0.86..1.10]
            ("UCX_SM_FF_VoidPrivy_03", (-0.97, cy, 1.36), (0.18, 2.04, 2.48)),       # Left -X wall X=[-1.06..-0.88] (clears SinkInteractionVolume)
            ("UCX_SM_FF_VoidPrivy_04", (+0.97, cy, 1.36), (0.18, 2.04, 2.48)),       # Right +X wall X=[0.88..1.06]
            ("UCX_SM_FF_VoidPrivy_05", (-0.75, -0.90, 1.36), (0.38, 0.16, 2.48)),    # Front-Left jamb X=[-0.94..-0.56]
            ("UCX_SM_FF_VoidPrivy_06", (+0.75, -0.90, 1.36), (0.38, 0.16, 2.48)),    # Front-Right jamb X=[0.56..0.94]
            ("UCX_SM_FF_VoidPrivy_07", (0.0, cy, 3.14), (2.16, 2.16, 1.08)),         # Roof/Header Z=[2.60..3.68] (clears PointLight & SpawnPoint)
            ("UCX_SM_FF_VoidPrivy_08", (0.0, +0.66, 0.40), (0.88, 0.52, 0.56)),      # Back throne bench Y=[0.40..0.92], Z=[0.12..0.68]
        ],
        export_col=col,
        mat_ucx=oak,
        cam_loc=Vector((-4.2, -5.0, 3.1)),
        target=Vector((0.0, 0.05, 1.70)),
        lights=[
            ("Studio_Key_Light", Vector((-6.5, -8.0, 8.5)), 2000.0, 4.5),
            ("Studio_Fill_Light", Vector((6.5, -7.0, 5.5)), 950.0, 6.0),
            ("Studio_Rim_Light", Vector((6.0, 7.5, 8.0)), 1150.0, 5.0),
        ],
        blend_out=BLEND_DIR / "SM_FF_VoidPrivy.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_VoidPrivy.fbx",
        icon_256=ICON_DIR / "T_Icon_VoidPrivy_256.png",
        icon_512=ICON_DIR / "T_Icon_VoidPrivy_512.png",
        cam_lens=45.0,
        texels_per_meter=0.5,
        qa_out=QA_DIR / "QA_SM_FF_VoidPrivy.png",
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build MAM eldritch buildables (DimensionalRiftVault & VoidPrivy).")
    parser.add_argument("--only-void-privy", action="store_true", help="Only rebuild SM_FF_VoidPrivy.")
    args, _ = parser.parse_known_args(argv)
    if args.only_void_privy:
        build_void_privy()
        return 0
    build_dimensional_rift_vault()
    build_void_privy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
