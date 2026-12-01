#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Scholar's Study (MAM) Eldritch Buildables (Wave 4b):
  - SM_FF_DimensionalRiftVault -> Build_CentralStorage_C (SM_CentralStorage_01 + SOCKET_MercerLoc)
  - SM_FF_VoidPrivy            -> Build_PortalPotty_C (SM_PortalPotty_01)

Coordinate & Invariant Rules:
  - NEVER call center_xy_and_ground_z0 on either buildable (preserve exact vanilla pivot,
    MercerLoc=(0.0, -1.054, +3.541), +Y conveyor intake on RiftVault, -X doorway on VoidPrivy).
  - Inset M_FF_PortVoid plane inside the +Y conveyor intake archway of SM_FF_DimensionalRiftVault.
  - Strictly <= 12,000 tris for RiftVault and <= 6,000 tris for VoidPrivy; only existing M_FF_* / MI_FF_* materials.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_eldritch_buildables.py
"""

from __future__ import annotations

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
    Envelope: X=[-1.12..1.12], Y=[-1.03..1.25], Z=[0..3.70].
    Open doorway faces -X (X=-1.10..-0.86) aligned with SinkInteractionVolume (-85, 25, 140) UE.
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

    cy = 0.10
    # 1. Stepped stone & basalt foundation plinth + -X doorstep (X=-1.10..+1.06, Y=[-0.98..+1.18], Z=0..0.18)
    parts.append(mp.create_part("Privy_FootPlinth", mp.bm_box((+0.02, cy, 0.08), (1.96, 2.08, 0.16)), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Privy_DoorStep", mp.bm_box((-0.94, cy, 0.09), (0.34, 1.18, 0.18)), stone, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Privy_FloorDeck", mp.bm_box((+0.04, cy, 0.19), (1.76, 1.88, 0.08)), planks, col, 0.01, bevel_segments=1))

    # 2. Corner timber posts + wrought-iron corner straps (Z=0.18..2.38)
    for sx in (-0.78, +0.86):
        for sy in (cy - 0.88, cy + 0.88):
            parts.append(mp.create_part(f"Privy_Post_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 1.28), (0.16, 0.16, 2.20)), mahogany, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"Privy_PostBase_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.34), (0.18, 0.18, 0.24)), iron, col, 0.008))

    # 3. Solid Back (+X) and Side (-Y / +Y) Plank Walls
    parts.append(mp.create_part("Privy_WallBack", mp.bm_box((+0.88, cy, 1.28), (0.10, 1.78, 2.16)), planks, col, 0.012, bevel_segments=1))
    for sy_side in (-1.0, 1.0):
        wy = cy + sy_side * 0.88
        parts.append(mp.create_part(f"Privy_WallSide_{sy_side}", mp.bm_box((+0.04, wy, 1.28), (1.68, 0.10, 2.16)), planks, col, 0.012, bevel_segments=1))
        # Horizontal iron strap braces & small arched crescent slit
        for bz in (0.68, 1.88):
            parts.append(mp.create_part(f"Privy_Strap_{sy_side}_{bz}", mp.bm_box((+0.04, wy + sy_side * 0.04, bz), (1.74, 0.05, 0.10)), iron, col, 0.008))
        parts.append(mp.create_part(f"Privy_WindowRim_{sy_side}", mp.bm_box((+0.04, wy + sy_side * 0.04, 1.46), (0.34, 0.06, 0.44)), iron, col, 0.008))
        parts.append(mp.create_part(f"Privy_WindowGlow_{sy_side}", mp.bm_box((+0.04, wy + sy_side * 0.05, 1.46), (0.20, 0.04, 0.30)), violet, col, 0.005))

    # 4. Front (-X) Doorway Frame (open doorway spanning Y=[-0.40..+0.60], Z=[0.20..2.12])
    # Narrow flank wall strips beside the doorway + non-overlapping header lintel between corner posts
    parts.append(mp.create_part("Privy_FrontPillarL", mp.bm_box((-0.78, cy - 0.62, 1.28), (0.12, 0.40, 2.14)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_FrontPillarR", mp.bm_box((-0.78, cy + 0.62, 1.28), (0.12, 0.40, 2.14)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Privy_DoorLintel", mp.bm_box((-0.78, cy, 2.24), (0.14, 1.60, 0.22)), mahogany, col, 0.012, bevel_segments=1))

    # Brass Crest Medallion mounted cleanly proud on the front gable fascia (fascia front X=-0.99)
    parts.append(mp.create_part("Privy_CrestPlate", mp.bm_cylinder((-0.99, cy, 2.48), 0.25, 0.08, 10, "X"), brass, col, 0.0))
    parts.append(mp.create_part("Privy_CrestRing", mp.bm_tube_ring((-1.02, cy, 2.48), 0.22, 0.14, 0.05, 10, "X"), gold, col, 0.0))
    parts.append(mp.create_part("Privy_CrestGem", mp.bm_cylinder((-1.03, cy, 2.48), 0.10, 0.05, 8, "X"), violet, col, 0.0))

    # Swung-open oak privy door hinged on -Y jamb (opening out toward -X/-Y) so doorway stands invitingly open!
    door = mp.create_part("Privy_OpenDoor", mp.bm_box((-0.90, -0.78, 1.14), (0.58, 0.08, 1.76)), oak, col, 0.01, bevel_segments=1)
    door.rotation_euler = Euler((0.0, 0.0, math.radians(-24.0)), "XYZ")
    parts.append(door)
    for hz in (0.62, 1.64):
        strap = mp.create_part(f"Privy_DoorHinge_{hz:.2f}", mp.bm_box((-0.88, -0.78, hz), (0.48, 0.11, 0.09)), iron, col, 0.006)
        strap.rotation_euler = Euler((0.0, 0.0, math.radians(-24.0)), "XYZ")
        parts.append(strap)
    handle = mp.create_part("Privy_DoorRing", mp.bm_tube_ring((-1.08, -0.84, 1.12), 0.065, 0.04, 0.03, 10, "Y"), brass, col, 0.0)
    handle.rotation_euler = Euler((0.0, 0.0, math.radians(-24.0)), "XYZ")
    parts.append(handle)

    # 5. Interior Void Rift Bench & Glowing Basin inside cabin (clearly visible through open -X doorway)
    parts.append(mp.create_part("Privy_BenchBody", mp.bm_box((+0.44, cy, 0.50), (0.72, 1.64, 0.56)), oak, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Privy_BenchRim", mp.bm_tube_ring((+0.42, cy, 0.80), 0.34, 0.22, 0.08, 12, "Z"), basalt, col, 0.0))
    parts.append(mp.create_part("Privy_RiftBasin", mp.bm_cylinder((+0.42, cy, 0.78), 0.21, 0.06, 12, "Z"), violet, col, 0.0))
    parts.append(mp.create_part("Privy_VentPipe", mp.bm_cylinder((+0.70, cy + 0.66, 1.65), 0.08, 1.92, 10, "Z"), brass, col, 0.0))

    # 6. Stepped Gabled Timber Roof + Iron Ridge + Brass Spired Finial (peaking at Z=3.66 <= 3.70; bm_frustum takes HALF-extents!)
    parts.append(mp.create_part("Privy_GableBase", mp.bm_box((+0.04, cy, 2.44), (2.06, 2.18, 0.18)), mahogany, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofLower", mp.bm_frustum(2.50, 2.98, 1.01, 1.06, 0.51, 0.99, cx=+0.04, cy=cy), planks, col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofUpper", mp.bm_frustum(2.96, 3.24, 0.52, 0.99, 0.12, 0.94, cx=+0.04, cy=cy), iron, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Privy_RidgeCap", mp.bm_box((+0.04, cy, 3.26), (0.18, 1.96, 0.14)), brass, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Privy_RoofFinial", mp.bm_cylinder((+0.04, cy, 3.48), 0.12, 0.38, 8, "Z", radius2=0.025), gold, col, 0.0))
    parts.append(mp.create_part("Privy_RoofJewel", mp.bm_cylinder((+0.04, cy, 3.38), 0.09, 0.10, 8, "Z"), violet, col, 0.0))

    _check_budget("SM_FF_VoidPrivy", parts, 6000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_VoidPrivy",
        parts=parts,
        ucx_boxes=[
            # Leave -X threshold slightly clear so player walks up to doorway cleanly without collision pushback
            ("UCX_SM_FF_VoidPrivy_01", (+0.12, cy, 1.78), (1.76, 2.02, 3.46)),
        ],
        export_col=col,
        mat_ucx=oak,
        cam_loc=Vector((-4.6, -4.4, 3.4)),
        target=Vector((0.0, cy, 1.65)),
        lights=[
            ("Studio_Key_Light", Vector((-7.5, -7.5, 8.5)), 1800.0, 4.5),
            ("Studio_Fill_Light", Vector((-7.5, 6.5, 5.5)), 850.0, 6.0),
            ("Studio_Rim_Light", Vector((7.5, 6.5, 8.0)), 1100.0, 5.0),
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
    build_dimensional_rift_vault()
    build_void_privy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
