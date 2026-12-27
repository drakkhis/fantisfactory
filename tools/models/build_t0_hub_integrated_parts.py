#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Medieval Tier 0/1 HUB Integrated
Sub-Buildings (and shared Personal Storage Chest):
  - SM_FF_HubWorkbench     (Build_WorkBenchIntegrated_C)
  - SM_FF_HubHearthBurner  (Build_GeneratorIntegratedBiomass_C)
  - SM_FF_HubStorageBox    (Build_StorageIntegrated_C + Build_StoragePlayer_C)
  - SM_FF_HubTerminal      (Build_HubTerminal_C)

All transforms matched carefully to Build_TradingPost_C child sockets and
our SM_FF_TheKeep_HUB stepped Courtyard/Porch/Hearth decks!

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_hub_integrated_parts.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

RAW_FACTORY_DIR = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
)

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

DUMMY_LIGHTS = [
    ("Studio_Key_Light", Vector((-6.0, -7.0, 8.0)), 1800.0, 5.0),
    ("Studio_Fill_Light", Vector((6.0, -5.0, 5.0)), 800.0, 6.0),
    ("Studio_Rim_Light", Vector((4.0, 7.0, 7.0)), 1100.0, 5.0),
]


def _setup_scene(ref_glb_rel: str) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(RAW_FACTORY_DIR / ref_glb_rel, ref_col)
    mats = mp.ensure_t0_materials()
    return export_col, mats


def build_hub_workbench() -> None:
    """Build SM_FF_HubWorkbench (X [-2.05,+1.85], Y [-0.78,+1.70], Z [-0.08,+2.75] m)."""
    export_col, mats = _setup_scene("WorkBench/Mesh/WorkbenchIntegrated_static_LOD0.glb")
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = bpy.data.materials.get("M_FF_Brass") or mat_copper
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    # Stone hearth base plinths (Z = -0.08..0.38m -> sits flush on Courtyard Deck Z=0.38m under mWorkBenchLocation Z=0.40+0.05)
    parts.append(mp.create_part("WbStoneSkirt", mp.bm_box((-0.10, 0.45, 0.14), (3.80, 2.32, 0.44)), mat_stone, export_col, 0.025))
    # Heavy oak legs & bottom tool storage shelf (Z = 0.36..0.94m)
    for sx in (-1.90, -0.65, 0.55, 1.70):
        for sy in (-0.65, 1.48):
            parts.append(mp.create_part(f"WbLeg_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.65), (0.20, 0.20, 0.62)), mat_oak, export_col, 0.012))
    parts.append(mp.create_part("WbLowerShelf", mp.bm_box((-0.10, 0.42, 0.52), (3.62, 2.08, 0.08)), mat_planks, export_col, 0.01))
    # Thick butcher-block timber workbench deck (Z = 0.92..1.08m)
    parts.append(mp.create_part("WbTableTop", mp.bm_box((-0.10, 0.46, 1.00), (3.86, 2.42, 0.16)), mat_oak, export_col, 0.015))
    parts.append(mp.create_part("WbFrontEdgeTrim", mp.bm_box((-0.10, -0.73, 1.00), (3.86, 0.06, 0.18)), mat_iron, export_col, 0.008))

    # Forged blacksmith anvil & copper quenching trough on tabletop
    parts.append(mp.create_part("WbAnvilBase", mp.bm_frustum(1.08, 1.18, 0.26, 0.20, 0.21, 0.15, cx=-0.95, cy=0.22), mat_iron, export_col, 0.01, True, 1))
    parts.append(mp.create_part("WbAnvilWaist", mp.bm_frustum(1.18, 1.29, 0.20, 0.14, 0.14, 0.10, cx=-0.95, cy=0.22), mat_iron, export_col, 0.008, True, 1))
    parts.append(mp.create_part("WbAnvilFace", mp.bm_box((-0.95, 0.22, 1.33), (0.48, 0.24, 0.16)), mat_iron, export_col, 0.012, True, 1))
    parts.append(mp.create_part("WbAnvilHorn", mp.bm_cylinder((-0.56, 0.22, 1.34), 0.09, 0.34, 16, "X", radius2=0.025), mat_iron, export_col, 0.006, True, 1))
    parts.append(mp.create_part("WbQuenchTub", mp.bm_cylinder((0.85, 0.30, 1.24), 0.30, 0.34, 24, "Z", radius2=0.34), mat_copper, export_col, 0.01, True, 1))
    parts.append(mp.create_part("WbQuenchHoop", mp.bm_tube_ring((0.85, 0.30, 1.37), 0.355, 0.32, 0.05, 24, "Z"), mat_iron, export_col, 0.006, True, 1))
    parts.append(mp.create_part("WbViseJaw", mp.bm_box((0.05, -0.68, 1.12), (0.24, 0.18, 0.18)), mat_iron, export_col, 0.008, True, 1))

    # Timber tool rack backboard (Y = 1.48, Z = 1.08..2.22m) with hanging copper gear & iron tools
    parts.append(mp.create_part("WbBackBoard", mp.bm_box((-0.10, 1.50, 1.65), (3.70, 0.14, 1.16)), mat_planks, export_col, 0.015, True, 1))
    parts.append(mp.create_part("WbToolBar", mp.bm_box((-0.10, 1.40, 1.85), (3.45, 0.08, 0.08)), mat_iron, export_col, 0.006, True, 1))
    parts.append(mp.create_part("WbWallGear", mp.bm_tube_ring((0.95, 1.36, 1.62), 0.30, 0.18, 0.08, 24, "Y"), mat_copper, export_col, 0.008, True, 1))
    parts.append(mp.create_part("WbWallGearHub", mp.bm_cylinder((0.95, 1.36, 1.62), 0.08, 0.11, 16, "Y"), mat_iron, export_col, 0.005, True, 1))
    parts.append(mp.create_part("WbWallHammerHead", mp.bm_box((-1.05, 1.38, 1.68), (0.28, 0.10, 0.12)), mat_iron, export_col, 0.006))
    parts.append(mp.create_part("WbWallHammerShaft", mp.bm_box((-1.05, 1.38, 1.42), (0.06, 0.06, 0.44)), mat_oak, export_col, 0.005))

    # 4 corner canopy posts + pitched plank shelter roof + warm glowing ember work lantern
    for sx in (-1.92, 1.72):
        for sy in (-0.66, 1.52):
            parts.append(mp.create_part(f"WbPost_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 1.66), (0.18, 0.18, 1.24)), mat_oak, export_col, 0.01))
    for side, ang in ((-1.0, 16.0), (1.0, -16.0)):
        parts.append(mp.create_part(f"WbRoofSlope_{side}", mp.bm_box((-0.10, 0.43 + side * 0.62, 2.50), (3.92, 1.38, 0.12), (ang, 0.0, 0.0)), mat_planks, export_col, 0.015))
    parts.append(mp.create_part("WbRoofRidge", mp.bm_box((-0.10, 0.43, 2.72), (3.98, 0.22, 0.18)), mat_oak, export_col, 0.01))
    parts.append(mp.create_part("WbLanternRod", mp.bm_cylinder((-0.10, 0.43, 2.50), 0.03, 0.24, 8, "Z"), mat_iron, export_col, 0.004))
    parts.append(mp.create_part("WbLanternGlow", mp.bm_box((-0.10, 0.43, 2.28), (0.22, 0.22, 0.26)), mat_ember, export_col, 0.008))
    parts.append(mp.create_part("WbLanternCap", mp.bm_frustum(2.41, 2.50, 0.18, 0.18, 0.06, 0.06, cx=-0.10, cy=0.43), mat_copper, export_col, 0.005))

    ucx = [
        ("UCX_SM_FF_HubWorkbench_Body", (-0.10, 0.45, 0.52), (3.85, 2.40, 1.16)),
        ("UCX_SM_FF_HubWorkbench_Back", (-0.10, 1.50, 1.70), (3.85, 0.35, 1.40)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HubWorkbench",
        parts=parts,
        ucx_boxes=ucx,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-6.0, -7.2, 4.4)),
        target=Vector((-0.10, 0.45, 1.35)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubWorkbench.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubWorkbench.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_HubWorkbench.png",
        texels_per_meter=0.50,
    )


def build_hub_hearth_burner() -> None:
    """
    Build SM_FF_HubHearthBurner for Build_GeneratorIntegratedBiomass_C:
      - Width strictly X in [-1.60, +1.60] (3.20m) so twin units at X=+-1.90m never overlap
      - Y in [-1.92, +1.92], Z in [-0.04, +4.15] (sits on Keep Hearth Deck Z=0.88m)
      - Power mast insulator anchored at Blender (-0.348, +0.755, 3.750)
      - Production indicator bracket at Blender (+1.20, +1.45, 2.55)
      - Chimney smoke anchor at Blender (0.0, 0.0, 4.15)
    """
    export_col, mats = _setup_scene("TradingPost/Mesh/HubBiomass_static_LOD0.glb")
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = bpy.data.materials.get("M_FF_Brass") or mat_copper
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    # 1. Stepped Rough-Stone Base Plinth (Z = -0.04..0.52m, <= 3.20m wide)
    parts.append(mp.create_part("HubHearthBase", mp.bm_frustum(-0.04, 0.52, 1.58, 1.88, 1.48, 1.72), mat_stone, export_col, 0.025))
    # 2. Castle-Brick & Stone Hearth Core (X in [-1.42, +1.42], Y in [-1.58, +1.58], Z = 0.52..2.48m)
    parts.append(mp.create_part("HubHearthCore", mp.bm_box((0.0, 0.0, 1.50), (2.78, 3.12, 1.96)), mat_brick, export_col, 0.025))
    parts.append(mp.create_part("HubHearthBelt", mp.bm_box((0.0, 0.0, 2.48), (3.08, 3.38, 0.22)), mat_stone, export_col, 0.02))
    # Corner oak pilasters & horizontal wrought-iron binding bands
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"HubHearthPost_{sx}_{sy}", mp.bm_box((sx * 1.38, sy * 1.54, 1.50), (0.30, 0.30, 2.02)), mat_oak, export_col, 0.015))
    for bz in (0.95, 1.95):
        parts.append(mp.create_part(f"HubHearthStrap_{bz:.2f}", mp.bm_box((0.0, 0.0, bz), (2.92, 3.24, 0.14)), mat_iron, export_col, 0.01))

    # 3. Glowing Ember Firebox Grate Openings (-Y & +Y faces) + Front Fuel Feed Hopper
    for side_y in (-1.0, 1.0):
        fy = side_y * 1.56
        parts.append(mp.create_part(f"HubFireGlow_{side_y}", mp.bm_box((0.0, fy, 1.15), (1.12, 0.14, 0.92)), mat_ember, export_col, 0.01))
        for gx in (-0.38, 0.0, 0.38):
            parts.append(mp.create_part(f"HubFireGrate_{side_y}_{gx:.2f}", mp.bm_box((gx, fy + side_y * 0.08, 1.15), (0.07, 0.08, 0.92)), mat_iron, export_col, 0.005))
        parts.append(mp.create_part(f"HubFireArch_{side_y}", mp.bm_box((0.0, fy + side_y * 0.06, 1.66), (1.32, 0.18, 0.18)), mat_iron, export_col, 0.008))

    # Front Oak Timber Hopper Chute (-Y = -1.88..-1.56, Z = 0.56..1.52)
    parts.append(mp.create_part("HubHopperChute", mp.bm_frustum(0.56, 1.48, 0.72, 0.24, 0.96, 0.34, cx=0.0, cy=-1.74), mat_planks, export_col, 0.015))
    parts.append(mp.create_part("HubHopperRim", mp.bm_box((0.0, -1.74, 1.50), (1.96, 0.70, 0.10)), mat_iron, export_col, 0.008))

    # Side Copper Boiler Coil (+X side) & Cast-Iron Flywheel (-X side, safely inside +-1.60m!)
    parts.append(mp.create_part("HubCopperTank", mp.bm_cylinder((1.42, 0.0, 1.48), 0.28, 1.28, 20, "Y"), mat_copper, export_col, 0.01, True, 1))
    for sy in (-0.44, 0.44):
        parts.append(mp.create_part(f"HubTankBand_{sy:.2f}", mp.bm_tube_ring((1.42, sy, 1.48), 0.30, 0.26, 0.07, 20, "Y"), mat_iron, export_col, 0.006, True, 1))
    parts.append(mp.create_part("HubFlywheelRim", mp.bm_tube_ring((-1.44, 0.0, 1.50), 0.56, 0.42, 0.12, 24, "X"), mat_iron, export_col, 0.01, True, 1))
    parts.append(mp.create_part("HubFlywheelHub", mp.bm_cylinder((-1.44, 0.0, 1.50), 0.14, 0.20, 16, "X"), mat_copper, export_col, 0.008, True, 1))
    for i in range(4):
        ang = math.radians(i * 90.0 + 45.0)
        dy, dz = math.cos(ang), math.sin(ang)
        parts.append(
            mp.create_part(
                f"HubFlywheelSpoke_{i}",
                mp.bm_beam((-1.44, dy * 0.11, 1.50 + dz * 0.11), (-1.44, dy * 0.45, 1.50 + dz * 0.45), 0.07, 0.07),
                mat_iron,
                export_col,
                0.006,
                True,
                1,
            )
        )

    # 4. Tapered Brick/Iron Chimney Stack rising to exact VFX anchor (0.0, 0.0, 4.15m)
    parts.append(mp.create_part("HubChimneyBase", mp.bm_frustum(2.55, 3.25, 1.05, 1.15, 0.65, 0.65), mat_brick, export_col, 0.02))
    parts.append(mp.create_part("HubChimneyFlue", mp.bm_frustum(3.25, 4.02, 0.58, 0.58, 0.48, 0.48), mat_stone, export_col, 0.02))
    parts.append(mp.create_part("HubChimneyCrown", mp.bm_frustum(4.02, 4.18, 0.60, 0.60, 0.54, 0.54), mat_iron, export_col, 0.015))

    # 5. Exact PowerConnection Mast at Blender (-0.348, +0.755, 3.750)
    pm_x, pm_y, pm_z = -0.348, 0.755, 3.750
    parts.append(mp.create_part("HubPowerPost", mp.bm_box((pm_x, pm_y, 3.10), (0.18, 0.18, 1.24)), mat_oak, export_col, 0.01))
    parts.append(mp.create_part("HubPowerTie", mp.bm_beam((0.0, 0.42, 3.40), (pm_x, pm_y, 3.55), 0.12, 0.12), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("HubPowerRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.20, 0.13, 0.12, 24, "Z"), mat_iron, export_col, 0.008, True, 1))
    parts.append(mp.create_part("HubPowerCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.09, 0.22, 16, "Z"), mat_copper, export_col, 0.006, True, 1))

    # 6. Production Indicator Bracket at Blender (+1.20, +1.45, 2.55)
    parts.append(mp.create_part("HubIndicatorMount", mp.bm_box((1.20, 1.45, 2.56), (0.34, 0.34, 0.12)), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("HubIndicatorTrim", mp.bm_box((1.20, 1.45, 2.62), (0.22, 0.22, 0.06)), mat_copper, export_col, 0.005))

    ucx = [
        ("UCX_SM_FF_HubHearthBurner_Body", (0.0, 0.0, 1.24), (3.16, 3.60, 2.56)),
        ("UCX_SM_FF_HubHearthBurner_Chimney", (0.0, 0.0, 3.30), (1.60, 1.60, 1.70)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HubHearthBurner",
        parts=parts,
        ucx_boxes=ucx,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-6.5, -7.8, 5.2)),
        target=Vector((0.0, 0.0, 2.0)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubHearthBurner.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubHearthBurner.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_HubHearthBurner.png",
        texels_per_meter=0.45,
    )


def build_hub_storage_box() -> None:
    """Build SM_FF_HubStorageBox (shared by Build_StorageIntegrated_C & Build_StoragePlayer_C) + icons."""
    export_col, mats = _setup_scene("StoragePlayer/Mesh/StoragePlayer_static.glb")
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    # Twin heavy oak skids (Z = -0.02..0.06m)
    for sx in (-0.54, 0.54):
        parts.append(mp.create_part(f"ChestSkid_{sx:.2f}", mp.bm_box((sx, 0.01, 0.02), (0.18, 0.94, 0.08)), mat_oak, export_col, 0.008))
    # Main paneled oak chest box (Z = 0.06..0.56m, X [-0.74,+0.74], Y [-0.46,+0.48])
    parts.append(mp.create_part("ChestBoxPlanks", mp.bm_box((0.0, 0.01, 0.31), (1.44, 0.88, 0.50)), mat_planks, export_col, 0.012))
    # Corner oak stiles & bottom/top rails
    for sx in (-0.68, 0.68):
        for sy in (-0.41, 0.43):
            parts.append(mp.create_part(f"ChestCorner_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.31), (0.14, 0.14, 0.52)), mat_oak, export_col, 0.008))
    # Chamfered arched lid (Z = 0.56..0.78m)
    parts.append(mp.create_part("ChestLidLower", mp.bm_frustum(0.56, 0.72, 0.75, 0.47, 0.72, 0.42, cx=0.0, cy=0.01), mat_oak, export_col, 0.012, True, 1))
    parts.append(mp.create_part("ChestLidCrown", mp.bm_frustum(0.72, 0.78, 0.70, 0.36, 0.66, 0.24, cx=0.0, cy=0.01), mat_planks, export_col, 0.01, True, 1))

    # 3 heavy wrought-iron banding straps hugging body + arched lid (contoured frustums, no corner overhang)
    for sx in (-0.52, 0.0, 0.52):
        parts.append(mp.create_part(f"ChestIronStrapBody_{sx:.2f}", mp.bm_box((sx, 0.01, 0.31), (0.09, 0.93, 0.50)), mat_iron, export_col, 0.005, True, 1))
        parts.append(mp.create_part(f"ChestIronStrapLidL_{sx:.2f}", mp.bm_frustum(0.56, 0.725, 0.048, 0.482, 0.048, 0.432, cx=sx, cy=0.01), mat_iron, export_col, 0.004, True, 1))
        parts.append(mp.create_part(f"ChestIronStrapLidC_{sx:.2f}", mp.bm_frustum(0.72, 0.794, 0.048, 0.372, 0.048, 0.252, cx=sx, cy=0.01), mat_iron, export_col, 0.004, True, 1))
    parts.append(mp.create_part("ChestLockPlate", mp.bm_box((0.0, -0.45, 0.52), (0.20, 0.06, 0.22)), mat_copper, export_col, 0.006))
    parts.append(mp.create_part("ChestPadlockBody", mp.bm_box((0.0, -0.48, 0.46), (0.11, 0.06, 0.13)), mat_iron, export_col, 0.005))
    # Side iron carry handles
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"ChestHandle_{sx}", mp.bm_box((sx * 0.74, 0.01, 0.36), (0.05, 0.30, 0.08)), mat_iron, export_col, 0.004))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HubStorageBox",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_HubStorageBox_01", (0.0, 0.01, 0.38), (1.50, 0.96, 0.80))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-2.2, -2.6, 1.65)),
        target=Vector((0.0, 0.01, 0.38)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubStorageBox.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubStorageBox.fbx",
        icon_256=ICON_DIR / "T_Icon_HubStorageBox_256.png",
        icon_512=ICON_DIR / "T_Icon_HubStorageBox_512.png",
        cam_lens=42.0,
        texels_per_meter=0.65,
    )


def build_hub_terminal() -> None:
    """
    Build SM_FF_HubTerminal for Build_HubTerminal_C:
      - Vanilla mesh sits at Z in [1.415, 3.105] due to Build_TradingPost's Z = -66.6 cm offset!
      - Building from Z = 1.34..3.06 m lands squarely on Keep Porch Deck (Z = 0.68 m)
        and comfortably under Porch Awning (Z = 3.25..3.58 m)!
    """
    export_col, mats = _setup_scene("TradingPost/Mesh/HubTerminalStage1and2_static.glb")
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = bpy.data.materials.get("M_FF_Brass") or mat_copper
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    cy = -0.56
    # 1. Stepped Rough-Stone & Oak Lectern Plinth (Z = 1.34..1.66m -> Keep world Z = +0.674m on Porch Deck!)
    parts.append(mp.create_part("TermStoneBase", mp.bm_frustum(1.34, 1.60, 0.64, 0.45, 0.56, 0.40, cx=0.0, cy=cy), mat_stone, export_col, 0.02))
    parts.append(mp.create_part("TermOakSill", mp.bm_box((0.0, cy, 1.65), (1.16, 0.82, 0.12)), mat_oak, export_col, 0.01))

    # 2. Carved Oak & Iron-Strapped Charter Pedestal Cabinet (Z = 1.66..2.42m)
    parts.append(mp.create_part("TermCabinetBody", mp.bm_box((0.0, cy + 0.04, 2.04), (1.02, 0.68, 0.76)), mat_planks, export_col, 0.012))
    for sx in (-0.48, 0.48):
        for sy_off in (-0.30, 0.34):
            parts.append(mp.create_part(f"TermPost_{sx:.2f}_{sy_off:.2f}", mp.bm_box((sx, cy + sy_off, 2.06), (0.14, 0.14, 0.80)), mat_oak, export_col, 0.008))
    parts.append(mp.create_part("TermIronBand", mp.bm_box((0.0, cy + 0.04, 2.02), (1.08, 0.74, 0.10)), mat_iron, export_col, 0.006))
    parts.append(mp.create_part("TermFrontCrest", mp.bm_box((0.0, cy - 0.32, 2.02), (0.36, 0.06, 0.38)), mat_copper, export_col, 0.006))

    # 3. Sloped Oak Reading Desk facing -Y (Z = 2.42..2.66m) + Open Parchment Charter & Glowing Seal
    parts.append(mp.create_part("TermDeskSlab", mp.bm_box((0.0, cy, 2.48), (1.24, 0.86, 0.12), (-22.0, 0.0, 0.0)), mat_oak, export_col, 0.01))
    parts.append(mp.create_part("TermLedgerPlate", mp.bm_box((0.0, cy - 0.04, 2.56), (0.68, 0.48, 0.05), (-22.0, 0.0, 0.0)), mat_planks, export_col, 0.006))
    parts.append(mp.create_part("TermEmberSeal", mp.bm_cylinder((0.0, cy + 0.12, 2.66), 0.11, 0.08, 18, "Z"), mat_ember, export_col, 0.005, True, 1))

    # 4. Rear Carved Oak & Brass Astrolabe Dial Arch + Twin Ember Desk Lanterns (Z = 2.55..3.06m)
    parts.append(mp.create_part("TermBackArchBar", mp.bm_box((0.0, cy + 0.34, 2.64), (1.10, 0.12, 0.14)), mat_oak, export_col, 0.008, True, 1))
    for sx in (-0.48, 0.48):
        parts.append(mp.create_part(f"TermArchStanchion_{sx:.2f}", mp.bm_box((sx, cy + 0.34, 2.46), (0.12, 0.12, 0.42)), mat_oak, export_col, 0.008, True, 1))
        parts.append(mp.create_part(f"TermArchCollar_{sx:.2f}", mp.bm_box((sx, cy + 0.34, 2.64), (0.16, 0.16, 0.10)), mat_iron, export_col, 0.005, True, 1))
    parts.append(mp.create_part("TermAstrolabeOuter", mp.bm_tube_ring((0.0, cy + 0.34, 2.86), 0.24, 0.19, 0.06, 24, "Y"), mat_brass, export_col, 0.006, True, 1))
    parts.append(mp.create_part("TermAstrolabeInner", mp.bm_tube_ring((0.0, cy + 0.34, 2.86), 0.15, 0.11, 0.05, 24, "Y"), mat_brass, export_col, 0.005, True, 1))
    parts.append(mp.create_part("TermAstrolabeGem", mp.bm_cylinder((0.0, cy + 0.34, 2.86), 0.06, 0.08, 16, "Y"), mat_ember, export_col, 0.004, True, 1))

    for sx in (-0.48, 0.48):
        parts.append(mp.create_part(f"TermLanternStand_{sx:.2f}", mp.bm_box((sx, cy + 0.28, 2.68), (0.08, 0.08, 0.20)), mat_iron, export_col, 0.005))
        parts.append(mp.create_part(f"TermLanternGlow_{sx:.2f}", mp.bm_box((sx, cy + 0.28, 2.84), (0.14, 0.14, 0.18)), mat_ember, export_col, 0.006))
        parts.append(mp.create_part(f"TermLanternCap_{sx:.2f}", mp.bm_frustum(2.93, 3.04, 0.12, 0.12, 0.04, 0.04, cx=sx, cy=cy + 0.28), mat_copper, export_col, 0.005))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HubTerminal",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_HubTerminal_01", (0.0, cy, 2.20), (1.28, 0.90, 1.72))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-2.6, -3.2, 2.9)),
        target=Vector((0.0, cy, 2.20)),
        lights=DUMMY_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HubTerminal.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HubTerminal.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_HubTerminal.png",
        texels_per_meter=0.60,
    )


def main() -> int:
    build_hub_workbench()
    build_hub_hearth_burner()
    build_hub_storage_box()
    build_hub_terminal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
