#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0-1 Equipment & Item Meshes:
  - SM_FF_ArchitectsStaff       -> T_Icon_ArchitectsStaff_{256,512}
  - SM_FF_WardingRod            -> T_Icon_WardingRod_{256,512}
  - SM_FF_WardingRod_Item       -> Conveyor/pickup mesh (shares T_Icon_WardingRod)
  - SM_FF_HandDredgeRig         -> T_Icon_HandDredgeRig_{256,512}
  - SM_FF_HandDredgeRig_Item    -> Conveyor/pickup mesh (shares T_Icon_HandDredgeRig)

Uses ONLY existing M_FF_* materials (0 new ShaderMaps), stays well below
poly budgets (<= 3.5k Staff, <= 4.5k Dredge Rig, <= 3.0k Item), and writes
.blend + .fbx + 256/512 icons + QA_*.png strips.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_equipment_pack.py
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

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
ITEM_EXPORT_DIR = EXPORT_DIR / "items"
ICON_DIR = EXPORT_DIR / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"

STAFF_LIGHTS = [
    ("Studio_Key_Light", Vector((0.85, -0.95, 1.15)), 110.0, 0.9),
    ("Studio_Fill_Light", Vector((-0.95, -0.70, 0.65)), 55.0, 1.4),
    ("Studio_Rim_Light", Vector((-0.55, 0.95, 1.00)), 85.0, 1.0),
]

RIG_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -3.0, 3.4)), 480.0, 2.2),
    ("Studio_Fill_Light", Vector((-2.8, -2.1, 1.9)), 220.0, 3.0),
    ("Studio_Rim_Light", Vector((-1.4, 2.8, 2.9)), 320.0, 2.2),
]

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.65, -1.95, 2.35)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.90, -1.35, 1.30)), 115.0, 2.2),
    ("Studio_Rim_Light", Vector((-0.95, 1.85, 1.95)), 175.0, 1.6),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t0_materials()
    if "M_FF_MithrilSteel" not in mats:
        mats["M_FF_MithrilSteel"] = (
            bpy.data.materials.get("M_FF_MithrilSteel")
            or toolkit._build_pbr_material("M_FF_MithrilSteel", "Metal055A")
        )
    return export_col, mats


def _center_xy_and_ground_z0(parts: list[bpy.types.Object]) -> None:
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    dx = -0.5 * (min_x + max_x)
    dy = -0.5 * (min_y + max_y)
    dz = -min_z
    for obj in parts:
        obj.location.x += dx
        obj.location.y += dy
        obj.location.z += dz
    bpy.context.view_layer.update()


def _bm_octa_crystal(center: tuple[float, float, float], rx: float, ry: float, hz: float) -> bmesh.types.BMesh:
    """Create a pointed octagonal ember focus crystal centered at center."""
    bm = bmesh.new()
    ring = [bm.verts.new((rx * math.cos(2.0 * math.pi * i / 6.0), ry * math.sin(2.0 * math.pi * i / 6.0), 0.0)) for i in range(6)]
    top = bm.verts.new((0.0, 0.0, hz))
    bot = bm.verts.new((0.0, 0.0, -hz * 0.72))
    for i in range(6):
        inext = (i + 1) % 6
        bm.faces.new((ring[i], ring[inext], top))
        bm.faces.new((ring[inext], ring[i], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)), verts=bm.verts)
    return bm


def build_architects_staff() -> int:
    """Compact Master Architect's Drafting Scepter aligned to SK_BuildGun_01 hand grip (0,0,0)."""
    export_col, mats = _setup_scene()
    mat_oak = mats["M_FF_WarmOak"]
    mat_leather = mats["M_FF_Leather"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_brass = mats["M_FF_Brass"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    # Main turned octagonal oak scepter haft passing cleanly through grip origin (0,0,0)
    parts.append(mp.create_part("StaffHaft", mp.bm_cylinder((0.0, 0.0, 0.025), 0.0175, 0.285, 8, "Z", radius2=0.023), mat_oak, export_col, 0.002, bevel_segments=1))

    # Leather grip sleeve & 3 stitched bolster ribs at Z = -0.075 .. +0.045
    parts.append(mp.create_part("GripLeather", mp.bm_cylinder((0.0, 0.0, -0.015), 0.0205, 0.125, 10, "Z"), mat_leather, export_col, 0.002, bevel_segments=1))
    for gz in (-0.068, -0.015, 0.038):
        parts.append(mp.create_part(f"GripRing_{gz:.3f}", mp.bm_cylinder((0.0, 0.0, gz), 0.0235, 0.014, 12, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))

    # Brass lower pommel cap & forged iron spike
    parts.append(mp.create_part("PommelCap", mp.bm_cylinder((0.0, 0.0, -0.105), 0.025, 0.032, 8, "Z", radius2=0.019), mat_brass, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("PommelFinial", mp.bm_cylinder((0.0, 0.0, -0.136), 0.004, 0.034, 8, "Z", radius2=0.016), mat_iron, export_col, 0.002, bevel_segments=1))

    # Upper iron socket collar & brass drafting bezel neck (Z = 0.145..0.185)
    parts.append(mp.create_part("NeckCollarIron", mp.bm_cylinder((0.0, 0.0, 0.155), 0.028, 0.030, 8, "Z", radius2=0.034), mat_iron, export_col, 0.003, bevel_segments=1))
    parts.append(mp.create_part("NeckCollarBrass", mp.bm_cylinder((0.0, 0.0, 0.175), 0.036, 0.016, 12, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))

    # Twin arched brass drafting caliper prongs flanking an astrolabe ring (Z = 0.18..0.31m)
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"CaliperLower_{sx}", mp.bm_beam((sx * 0.022, 0.0, 0.180), (sx * 0.056, 0.0, 0.228), 0.011, 0.015), mat_brass, export_col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"CaliperUpper_{sx}", mp.bm_beam((sx * 0.056, 0.0, 0.228), (sx * 0.024, 0.0, 0.296), 0.010, 0.014), mat_brass, export_col, 0.002, bevel_segments=1))
        parts.append(mp.create_part(f"CaliperStud_{sx}", mp.bm_cylinder((sx * 0.059, 0.0, 0.228), 0.009, 0.018, 8, "Y"), mat_steel, export_col, 0.001, bevel_segments=1))

    # Astrolabe gimbal rings cradling central EmberGlow focus crystal
    parts.append(mp.create_part("AstrolabeOuter", mp.bm_tube_ring((0.0, 0.0, 0.232), 0.044, 0.034, 0.012, 18, "Y"), mat_iron, export_col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("AstrolabeInner", mp.bm_tube_ring((0.0, 0.0, 0.232), 0.033, 0.027, 0.009, 16, "X"), mat_brass, export_col, 0.001, bevel_segments=1))
    parts.append(mp.create_part("FocusCrystal", _bm_octa_crystal((0.0, 0.0, 0.232), 0.017, 0.017, 0.036), mat_ember, export_col, 0.0, smooth=False))

    # Upper brass surveying crown & needle tip (Z = 0.29..0.33m)
    parts.append(mp.create_part("CrownCap", mp.bm_cylinder((0.0, 0.0, 0.294), 0.026, 0.016, 8, "Z", radius2=0.016), mat_iron, export_col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("CrownSpire", mp.bm_cylinder((0.0, 0.0, 0.318), 0.012, 0.038, 6, "Z", radius2=0.002), mat_brass, export_col, 0.001, bevel_segments=1))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ArchitectsStaff",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ArchitectsStaff_01", (0.0, 0.0, 0.09), (0.14, 0.12, 0.48))],
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((0.46, -0.58, 0.18)),
        target=Vector((0.0, 0.0, 0.10)),
        lights=STAFF_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ArchitectsStaff.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ArchitectsStaff.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_ArchitectsStaff.png",
        cam_lens=48.0,
        texels_per_meter=2.2,
    )

    # Render angled diagonal studio icon (+34 deg camera roll like WoodcuttersAxe)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_ArchitectsStaff.blend"))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((0.46, -0.60, 0.18))
        cam.data.lens = 54.0
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.10)))
        roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(34.0)), "XYZ").to_matrix()
        cam.rotation_euler = roll_mat.to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "SM_FF_ArchitectsStaff.blend"))
    toolkit.cmd_render_icon(
        BLEND_DIR / "SM_FF_ArchitectsStaff.blend",
        ICON_DIR / "T_Icon_ArchitectsStaff_256.png",
        ICON_DIR / "T_Icon_ArchitectsStaff_512.png",
    )
    return 0


def _assemble_hand_dredge_parts(
    export_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    compact: bool = False,
) -> list[bpy.types.Object]:
    """Build either deployed world Hand Dredge Rig (compact=False) or belt item (compact=True)."""
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_brass = mats["M_FF_Brass"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []
    s = 0.56 if compact else 1.0

    r_foot = 0.28 if compact else 0.55
    r_top = 0.08 if compact else 0.15
    z_top_hub = 0.56 if compact else 1.16
    z_brace = 0.28 if compact else 0.54
    r_brace = r_foot + (r_top - r_foot) * (z_brace / z_top_hub)

    # 3 Tripod Oak Legs + iron shoes & bracing triangle (open bay facing -Y for Ore Catch Hopper)
    leg_angles_deg = (90.0, 210.0, 330.0)
    brace_pts = []
    for i, deg in enumerate(leg_angles_deg):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        p_bot = (r_foot * ca, r_foot * sa, 0.03 * s)
        p_top = (r_top * ca, r_top * sa, z_top_hub)
        brace_pts.append((r_brace * ca, r_brace * sa, z_brace))

        parts.append(mp.create_part(f"TripodLeg_{i}", mp.bm_beam(p_bot, p_top, 0.085 * s, 0.085 * s), mat_oak, export_col, 0.008 * s, bevel_segments=1))
        parts.append(mp.create_part(f"LegFootShoe_{i}", mp.bm_frustum(0.0, 0.075 * s, 0.085 * s, 0.085 * s, 0.068 * s, 0.068 * s, cx=p_bot[0], cy=p_bot[1]), mat_iron, export_col, 0.006 * s, bevel_segments=1))
        parts.append(mp.create_part(f"LegClamp_{i}", mp.bm_cylinder((r_brace * ca, r_brace * sa, z_brace), 0.062 * s, 0.065 * s, 8, "Z"), mat_copper, export_col, 0.004 * s, bevel_segments=1))

    for i in range(3):
        p0 = brace_pts[i]
        p1 = brace_pts[(i + 1) % 3]
        parts.append(mp.create_part(f"TripodBrace_{i}", mp.bm_beam(p0, p1, 0.055 * s, 0.055 * s), mat_planks, export_col, 0.006 * s, bevel_segments=1))

    # Central gearbox housing collar + brass crown + carrying bail
    parts.append(mp.create_part("GearboxDrum", mp.bm_cylinder((0.0, 0.0, z_top_hub), 0.165 * s, 0.24 * s, 10, "Z"), mat_iron, export_col, 0.008 * s, bevel_segments=1))
    parts.append(mp.create_part("GearboxCap", mp.bm_cylinder((0.0, 0.0, z_top_hub + 0.145 * s), 0.140 * s, 0.055 * s, 12, "Z", radius2=0.105 * s), mat_brass, export_col, 0.005 * s, bevel_segments=1))
    # Bail handle arch above crown
    parts.append(mp.create_part("BailTop", mp.bm_box((0.0, 0.0, z_top_hub + 0.275 * s), (0.28 * s, 0.042 * s, 0.036 * s)), mat_iron, export_col, 0.005 * s, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"BailPost_{sx}", mp.bm_box((sx * 0.128 * s, 0.0, z_top_hub + 0.205 * s), (0.036 * s, 0.042 * s, 0.15 * s)), mat_iron, export_col, 0.004 * s, bevel_segments=1))

    # Vertical fluted steel dredge auger shaft + helical cutting fins + forged drill point
    aug_bot_z = 0.03 if compact else 0.00
    aug_len = z_top_hub - aug_bot_z
    aug_mid_z = 0.5 * (z_top_hub + aug_bot_z)
    parts.append(mp.create_part("AugerShaft", mp.bm_cylinder((0.0, 0.0, aug_mid_z + 0.04 * s), 0.052 * s, aug_len, 10, "Z"), mat_steel, export_col, 0.004 * s, bevel_segments=1))
    parts.append(mp.create_part("AugerTip", mp.bm_cylinder((0.0, 0.0, aug_bot_z + 0.11 * s), 0.006 * s, 0.22 * s, 8, "Z", radius2=0.088 * s), mat_iron, export_col, 0.004 * s, bevel_segments=1))
    for k in range(4):
        fz = aug_bot_z + (0.24 + k * 0.19) * s
        parts.append(mp.create_part(f"AugerFlight_{k}", mp.bm_box((0.0, 0.0, fz), (0.21 * s, 0.095 * s, 0.030 * s), rot_deg=(18.0, 0.0, k * 48.0)), mat_steel, export_col, 0.004 * s, bevel_segments=1))

    # Side hand-crank flywheel (+X) with wooden grip handle
    wheel_x = 0.26 * s
    parts.append(mp.create_part("CrankAxle", mp.bm_cylinder((0.14 * s, 0.0, z_top_hub), 0.036 * s, 0.24 * s, 10, "X"), mat_steel, export_col, 0.004 * s, bevel_segments=1))
    parts.append(mp.create_part("FlywheelRim", mp.bm_tube_ring((wheel_x, 0.0, z_top_hub), 0.215 * s, 0.172 * s, 0.042 * s, 18, "X"), mat_brass, export_col, 0.004 * s, bevel_segments=1))
    for ang in (0.0, 60.0, 120.0):
        parts.append(mp.create_part(f"WheelSpoke_{int(ang)}", mp.bm_box((wheel_x, 0.0, z_top_hub), (0.026 * s, 0.030 * s, 0.36 * s), rot_deg=(ang, 0.0, 0.0)), mat_iron, export_col, 0.003 * s, bevel_segments=1))
    parts.append(mp.create_part("CrankGrip", mp.bm_cylinder((wheel_x + 0.075 * s, 0.0, z_top_hub - 0.175 * s), 0.024 * s, 0.13 * s, 8, "X"), mat_oak, export_col, 0.004 * s, bevel_segments=1))

    # Attached ore catch-hopper bucket mounted cleanly at (-Y front side)
    hy = -0.21 * s if compact else -0.26 * s
    hz = 0.25 * s if compact else 0.48 * s
    parts.append(mp.create_part("OreHopperBody", mp.bm_frustum(hz - 0.14 * s, hz + 0.15 * s, 0.14 * s, 0.11 * s, 0.18 * s, 0.14 * s, cy=hy), mat_planks, export_col, 0.008 * s, bevel_segments=1))
    parts.append(mp.create_part("OreHopperRim", mp.bm_box((0.0, hy, hz + 0.145 * s), (0.37 * s, 0.29 * s, 0.034 * s)), mat_iron, export_col, 0.005 * s, bevel_segments=1))
    parts.append(mp.create_part("OreHopperBadge", mp.bm_box((0.0, hy - 0.145 * s, hz + 0.02 * s), (0.11 * s, 0.024 * s, 0.075 * s)), mat_brass, export_col, 0.003 * s, bevel_segments=1))

    return parts


def build_hand_dredge_rig() -> int:
    export_col, mats = _setup_scene()
    parts = _assemble_hand_dredge_parts(export_col, mats, compact=False)
    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HandDredgeRig",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_HandDredgeRig_01", (0.0, 0.0, 0.72), (1.12, 1.12, 1.44))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((2.15, -2.35, 1.55)),
        target=Vector((0.0, 0.0, 0.68)),
        lights=RIG_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HandDredgeRig.blend",
        fbx_out=EXPORT_DIR / "SM_FF_HandDredgeRig.fbx",
        icon_256=ICON_DIR / "T_Icon_HandDredgeRig_256.png",
        icon_512=ICON_DIR / "T_Icon_HandDredgeRig_512.png",
        cam_lens=48.0,
        texels_per_meter=1.1,
    )
    return 0


def build_hand_dredge_rig_item() -> int:
    export_col, mats = _setup_scene()
    parts = _assemble_hand_dredge_parts(export_col, mats, compact=True)
    _center_xy_and_ground_z0(parts)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_HandDredgeRig_Item",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_HandDredgeRig_Item_01", (0.0, 0.0, 0.41), (0.64, 0.64, 0.82))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((1.25, -1.35, 0.94)),
        target=Vector((0.0, 0.0, 0.39)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_HandDredgeRig_Item.blend",
        fbx_out=ITEM_EXPORT_DIR / "SM_FF_HandDredgeRig_Item.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_HandDredgeRig_Item.png",
        cam_lens=50.0,
        texels_per_meter=1.4,
    )
    return 0


def _assemble_warding_rod_parts(
    export_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Build guild Warding Rod aligned to SK_ShockShank_01 grip origin (0,0,0)."""
    mat_oak = mats["M_FF_WarmOak"]
    mat_leather = mats["M_FF_Leather"]
    mat_brass = mats["M_FF_Brass"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_steel = mats["M_FF_MithrilSteel"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Tapered octagonal oak haft passing cleanly through grip origin (0,0,0)
    parts.append(mp.create_part("RodHaft", mp.bm_cylinder((0.0, 0.0, 0.005), 0.0165, 0.220, 8, "Z", radius2=0.0205), mat_oak, export_col, 0.002, bevel_segments=1))

    # 2. Stitched leather grip wrap, 3 brass bolster rings & brass knuckle-guard spine (-Y)
    parts.append(mp.create_part("GripLeather", mp.bm_cylinder((0.0, 0.0, -0.015), 0.020, 0.114, 10, "Z"), mat_leather, export_col, 0.002, bevel_segments=1))
    for gz in (-0.066, -0.015, 0.036):
        parts.append(mp.create_part(f"GripRing_{gz:.3f}", mp.bm_cylinder((0.0, 0.0, gz), 0.0235, 0.013, 12, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))

    parts.append(mp.create_part("GuardSpineBot", mp.bm_beam((0.0, -0.019, -0.066), (0.0, -0.036, -0.044), 0.009, 0.010), mat_brass, export_col, 0.0015, bevel_segments=1))
    parts.append(mp.create_part("GuardSpineMid", mp.bm_beam((0.0, -0.036, -0.044), (0.0, -0.036, 0.056), 0.009, 0.010), mat_brass, export_col, 0.0015, bevel_segments=1))
    parts.append(mp.create_part("GuardSpineTop", mp.bm_beam((0.0, -0.036, 0.056), (0.0, -0.022, 0.080), 0.009, 0.010), mat_brass, export_col, 0.0015, bevel_segments=1))

    # 3. Flared hexagonal brass pommel cap & forged wrought-iron spike finial
    parts.append(mp.create_part("PommelCap", mp.bm_cylinder((0.0, 0.0, -0.106), 0.024, 0.030, 6, "Z", radius2=0.018), mat_brass, export_col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("PommelFinial", mp.bm_cylinder((0.0, 0.0, -0.133), 0.004, 0.030, 6, "Z", radius2=0.015), mat_iron, export_col, 0.0015, bevel_segments=1))

    # 4. Stepped wrought-iron handguard bell collar & 4 radial brass studs
    parts.append(mp.create_part("GuardBell", mp.bm_cylinder((0.0, 0.0, 0.095), 0.024, 0.034, 8, "Z", radius2=0.034), mat_iron, export_col, 0.0025, bevel_segments=1))
    for deg in (0, 90, 180, 270):
        rad = math.radians(deg)
        axis = "X" if deg in (0, 180) else "Y"
        parts.append(mp.create_part(f"GuardStud_{deg}", mp.bm_cylinder((0.032 * math.cos(rad), 0.032 * math.sin(rad), 0.098), 0.0055, 0.010, 6, axis), mat_brass, export_col, 0.001, bevel_segments=1))

    # 5. Iron induction core barrel, 3 hammered-copper arcane coil rings & brass insulator discs
    parts.append(mp.create_part("CoilCore", mp.bm_cylinder((0.0, 0.0, 0.147), 0.019, 0.074, 10, "Z"), mat_iron, export_col, 0.0015, bevel_segments=1))
    for cz in (0.126, 0.148, 0.170):
        parts.append(mp.create_part(f"CopperCoil_{cz:.3f}", mp.bm_cylinder((0.0, 0.0, cz), 0.0265, 0.013, 12, "Z"), mat_copper, export_col, 0.002, bevel_segments=1))
    for dz in (0.115, 0.137, 0.159, 0.180):
        parts.append(mp.create_part(f"CoilInsulator_{dz:.3f}", mp.bm_cylinder((0.0, 0.0, dz), 0.029, 0.007, 12, "Z"), mat_brass, export_col, 0.001, bevel_segments=1))

    # 6. Upper brass emitter collar, twin arched mithril lightning tines & EmberGlow crystal
    parts.append(mp.create_part("EmitterCollar", mp.bm_cylinder((0.0, 0.0, 0.188), 0.031, 0.018, 12, "Z"), mat_brass, export_col, 0.002, bevel_segments=1))
    for sx in (-1.0, 1.0):
        tag = "L" if sx < 0.0 else "R"
        parts.append(mp.create_part(f"TineLower_{tag}", mp.bm_beam((sx * 0.020, -0.003, 0.186), (sx * 0.045, -0.010, 0.242), 0.010, 0.013), mat_steel, export_col, 0.0015, bevel_segments=1))
        parts.append(mp.create_part(f"TineUpper_{tag}", mp.bm_beam((sx * 0.045, -0.010, 0.242), (sx * 0.019, -0.012, 0.302), 0.009, 0.012), mat_steel, export_col, 0.0015, bevel_segments=1))
        parts.append(mp.create_part(f"TineLug_{tag}", mp.bm_cylinder((sx * 0.022, -0.003, 0.194), 0.011, 0.016, 8, "Z"), mat_brass, export_col, 0.0015, bevel_segments=1))
        parts.append(mp.create_part(f"TineStud_{tag}", mp.bm_cylinder((sx * 0.047, -0.010, 0.242), 0.0085, 0.016, 8, "Y"), mat_steel, export_col, 0.001, bevel_segments=1))
        parts.append(mp.create_part(f"SparkElectrode_{tag}", mp.bm_beam((sx * 0.034, -0.011, 0.264), (sx * 0.017, -0.010, 0.256), 0.0055, 0.0055), mat_brass, export_col, 0.001, bevel_segments=1))

    parts.append(mp.create_part("ContainmentRing", mp.bm_tube_ring((0.0, -0.008, 0.238), 0.027, 0.021, 0.009, 16, "Y"), mat_brass, export_col, 0.0015, bevel_segments=1))
    parts.append(mp.create_part("SparkCrystal", _bm_octa_crystal((0.0, -0.008, 0.238), 0.012, 0.012, 0.028), mat_ember, export_col, 0.0, smooth=False))

    return parts


def build_warding_rod() -> int:
    """Equipped Warding Rod kept strictly in SK_ShockShank_01 grip origin (0,0,0) space."""
    export_col, mats = _setup_scene()
    parts = _assemble_warding_rod_parts(export_col, mats)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WardingRod",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_WardingRod_01", (0.0, -0.006, 0.082), (0.12, 0.10, 0.46))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((0.46, -0.58, 0.14)),
        target=Vector((0.0, 0.0, 0.09)),
        lights=STAFF_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WardingRod.blend",
        fbx_out=EXPORT_DIR / "SM_FF_WardingRod.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_WardingRod.png",
        cam_lens=48.0,
        texels_per_meter=2.2,
    )

    # Render angled diagonal studio icon (+34 deg camera roll like ArchitectsStaff)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "SM_FF_WardingRod.blend"))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((0.46, -0.60, 0.14))
        cam.data.lens = 54.0
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.09)))
        roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(34.0)), "XYZ").to_matrix()
        cam.rotation_euler = roll_mat.to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "SM_FF_WardingRod.blend"))
    toolkit.cmd_render_icon(
        BLEND_DIR / "SM_FF_WardingRod.blend",
        ICON_DIR / "T_Icon_WardingRod_256.png",
        ICON_DIR / "T_Icon_WardingRod_512.png",
    )
    return 0


def build_warding_rod_item() -> int:
    """Resting belt/pickup item mesh laid horizontally and grounded cleanly at Z=0."""
    export_col, mats = _setup_scene()
    parts = _assemble_warding_rod_parts(export_col, mats)

    rot = Euler((math.radians(90.0), 0.0, math.radians(18.0)), "XYZ").to_matrix().to_4x4()
    for obj in parts:
        obj.data.transform(rot)
    _center_xy_and_ground_z0(parts)

    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    min_pt = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_pt = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ucx_center = tuple((min_pt + max_pt) * 0.5)
    ucx_size = tuple((max_pt - min_pt) + Vector((0.02, 0.02, 0.02)))

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_WardingRod_Item",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_WardingRod_Item_01", ucx_center, ucx_size)],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((0.48, -0.52, 0.34)),
        target=Vector(ucx_center),
        lights=STAFF_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_WardingRod_Item.blend",
        fbx_out=ITEM_EXPORT_DIR / "SM_FF_WardingRod_Item.fbx",
        icon_256=None,
        icon_512=None,
        qa_out=mp.QA_DIR / "QA_SM_FF_WardingRod_Item.png",
        cam_lens=50.0,
        texels_per_meter=2.2,
    )
    return 0


def main() -> int:
    # Warding Rod (Dagger02) is built by tools/models/build_melee_weapons_unity.py;
    # pass --legacy-warding-rod only if regenerating the older procedural spark-rod.
    extra_args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    builders = [
        build_architects_staff,
        build_hand_dredge_rig,
        build_hand_dredge_rig_item,
    ]
    if "--legacy-warding-rod" in extra_args:
        builders[1:1] = [build_warding_rod, build_warding_rod_item]

    for builder in builders:
        rc = builder()
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
