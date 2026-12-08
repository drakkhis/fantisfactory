#!/usr/bin/env python3
"""
Phase 2 Equipment Procedural Blender 5.3.0 Generator:
  1. SM_FF_HoverGrip_L & SM_FF_HoverGrip_R  -> Equip_HoverPack_C 1P controller_l / controller_r grips
  2. SM_FF_SteamTimberSaw                   -> Equip_Chainsaw_C 1P/3P weapon mesh (RightHandle pivot)
  3. SM_FF_SteamTimberSaw_Item              -> Desc_Chainsaw_C grounded conveyor/pickup mesh + icons

All held/attached meshes remain in exact vanilla skeletal bind-pose component space (NEVER grounded!).
Only *_Item meshes are centered XY and grounded Z=0.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_phase2_equipment.py
"""

from __future__ import annotations

import argparse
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

REF_HOVER_1P = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Equipment"
    / "HoverPack"
    / "Mesh"
    / "SK_1pHoverPack_01.glb"
)
REF_CHAINSAW = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Equipment"
    / "Chainsaw"
    / "Mesh"
    / "SK_Chainsaw_01.glb"
)

EQUIP_T7_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "equipment"
BLEND_T7_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "equipment"
QA_T7_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"

EQUIP_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "equipment"
ITEM_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "items"
ICON_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
BLEND_T3_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "equipment"
QA_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"

for d in (EQUIP_T7_DIR, BLEND_T7_DIR, QA_T7_DIR, EQUIP_T3_DIR, ITEM_T3_DIR, ICON_T3_DIR, BLEND_T3_DIR, QA_T3_DIR):
    d.mkdir(parents=True, exist_ok=True)

GRIP_LIGHTS = [
    ("Studio_Key_Light", Vector((1.05, -0.65, 1.55)), 110.0, 0.8),
    ("Studio_Fill_Light", Vector((0.35, -0.75, 1.05)), 65.0, 1.1),
    ("Studio_Rim_Light", Vector((0.75, 0.45, 1.45)), 85.0, 0.9),
]

SAW_LIGHTS = [
    ("Studio_Key_Light", Vector((1.35, -1.65, 1.25)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.45, -1.20, 0.85)), 120.0, 2.0),
    ("Studio_Rim_Light", Vector((-0.85, 1.35, 1.15)), 165.0, 1.5),
]


def _setup_scene(ref_glb: Path | None = None) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    if ref_glb is not None and ref_glb.exists():
        before = {o.as_pointer() for o in bpy.data.objects}
        bpy.ops.import_scene.gltf(filepath=str(ref_glb))
        for o in list(bpy.data.objects):
            if o.as_pointer() not in before:
                if o.name == "Icosphere":
                    bpy.data.objects.remove(o, do_unlink=True)
                    continue
                toolkit._link_exclusively(o, ref_col)
                o.hide_render = True
                o.display_type = "WIRE"
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.002,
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
        sharp_angle_deg=44.0,
    )


def _bm_octa_crystal(center: tuple[float, float, float], r: float, h: float, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    sides = 6
    ring = [
        bm.verts.new((r * math.cos(2.0 * math.pi * k / sides), r * math.sin(2.0 * math.pi * k / sides), 0.0))
        for k in range(sides)
    ]
    top = bm.verts.new((0.0, 0.0, h * 0.5))
    bot = bm.verts.new((0.0, 0.0, -h * 0.5))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((ring[k], ring[kn], top))
        bm.faces.new((ring[kn], ring[k], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_torus_tilted(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    rot_deg: tuple[float, float, float],
    major_seg: int = 18,
    minor_seg: int = 5,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_seg):
        th = 2.0 * math.pi * i / float(major_seg)
        ct, st = math.cos(th), math.sin(th)
        ring: list[bmesh.types.BMVert] = []
        for j in range(minor_seg):
            ph = 2.0 * math.pi * j / float(minor_seg)
            rc = major_r + minor_r * math.cos(ph)
            ring.append(bm.verts.new((rc * ct, rc * st, minor_r * math.sin(ph))))
        rings.append(ring)
    for i in range(major_seg):
        inext = (i + 1) % major_seg
        r0, r1 = rings[i], rings[inext]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


# ---------------------------------------------------------------------------
# 1. Hover Pack 1P Arcane Control Grips (SM_FF_HoverGrip_L / SM_FF_HoverGrip_R)
# ---------------------------------------------------------------------------

def _create_hover_grip_parts(side_sign: float, col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """
    Build Arcane Control Grip in exact SK_1pHoverPack_01 component space.
      side_sign = +1.0 -> controller_l (X=[+0.634..+0.754], Y=[-0.244..-0.042], Z=[1.113..1.202], button=(+0.659,-0.203,1.180))
      side_sign = -1.0 -> controller_r (mirror X -> -X)
    """
    mahog = mats["M_FF_Mahogany"]
    leather = mats["M_FF_Leather"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]

    s = float(side_sign)
    # Handle core sits snugly centered in the gloved palm: X=s*0.694, Y=-0.165..-0.052, Z=1.150
    gx = s * 0.694
    gy_mid = -0.118
    gz = 1.150
    inward = -s  # inward points toward X=0 (where thumb rests on button_l/r)

    parts: list[bpy.types.Object] = [
        # 1. Carved mahogany grip core + stitched dark leather palm grip sleeve
        _p("HG_Core", mp.bm_cylinder((gx, gy_mid, gz), 0.0175, 0.138, 10, "Y"), mahog, col, 0.0015),
        _p("HG_LeatherGrip", mp.bm_cylinder((gx, -0.112, gz), 0.0198, 0.088, 12, "Y"), leather, col, 0.0012),
        # 2. Rear forged-iron pommel lug & gold filigree ring (+Y rear end ~-0.048)
        _p("HG_PommelRing", mp.bm_tube_ring((gx, -0.064, gz), 0.0235, 0.0165, 0.014, 12, "Y"), brass, col, 0.0),
        _p("HG_PommelCap", mp.bm_cylinder((gx, -0.051, gz), 0.022, 0.018, 8, "Y", radius2=0.014), iron, col, 0.0015),
        _p("HG_PommelFinial", _bm_octa_crystal((gx, -0.040, gz), 0.010, 0.018, (90.0, 0.0, 0.0)), gold, col, 0.0, smooth=False),
        # 3. Forward brass neck collar & thumb control console bezel (-Y ~-0.175..-0.205)
        _p("HG_NeckCollar", mp.bm_cylinder((gx, -0.172, gz + 0.004), 0.024, 0.032, 12, "Y", radius2=0.027), brass, col, 0.0015),
        _p("HG_ConsoleHead", mp.bm_box((s * 0.678, -0.198, gz + 0.014), (0.048, 0.044, 0.034), rot_deg=(12.0, s * -10.0, 0.0)), iron, col, 0.002),
        # Brass thumb cradle plate rising slightly inward to button_l/r at (s*0.659, -0.203, 1.180)
        _p("HG_ThumbBezel", mp.bm_cylinder((s * 0.659, -0.202, 1.178), 0.014, 0.010, 10, "Z"), gold, col, 0.001),
        _p("HG_ThumbRune", _bm_octa_crystal((s * 0.659, -0.202, 1.184), 0.0105, 0.012), cyan, col, 0.0, smooth=False),
        # 4. Sculpted brass & iron outer knuckle guard bow along outer wrist flank (+s side, Y=-0.195..-0.055)
        _p("HG_GuardFront", mp.bm_beam((gx, -0.184, gz + 0.008), (s * 0.742, -0.172, gz - 0.010), 0.012, 0.014), brass, col, 0.0012),
        _p("HG_GuardOuter", mp.bm_beam((s * 0.742, -0.172, gz - 0.010), (s * 0.740, -0.068, gz - 0.012), 0.011, 0.013), iron, col, 0.0012),
        _p("HG_GuardRear", mp.bm_beam((s * 0.740, -0.068, gz - 0.012), (gx, -0.056, gz), 0.011, 0.013), brass, col, 0.0012),
        # 5. Forward Astrolabe Levitation Emitter (Y=-0.218..-0.244): twin nested gimbal rings + arcane crystal!
        _p("HG_EmitterMount", mp.bm_beam((s * 0.684, -0.202, gz + 0.008), (s * 0.684, -0.228, gz + 0.006), 0.018, 0.018), brass, col, 0.0015),
        _p("HG_GyroOuter", _bm_torus_tilted((s * 0.684, -0.230, gz + 0.006), 0.032, 0.0045, (90.0, 0.0, s * 14.0), 18, 5), gold, col, 0.0),
        _p("HG_GyroInner", _bm_torus_tilted((s * 0.684, -0.232, gz + 0.006), 0.022, 0.0038, (76.0, s * 22.0, 0.0), 16, 5), mithril, col, 0.0),
        _p("HG_EmitterCore", _bm_octa_crystal((s * 0.684, -0.231, gz + 0.006), 0.0125, 0.026, (90.0, 0.0, 0.0)), cyan, col, 0.0, smooth=False),
    ]
    # Small side rune pip on outer gyro cardinal nodes
    for dz in (-0.032, 0.032):
        parts.append(_p(f"HG_Node_{dz:.3f}", _bm_octa_crystal((s * 0.684, -0.230, gz + 0.006 + dz), 0.0055, 0.010), cyan, col, 0.0, smooth=False))
    return parts


def build_hover_grips() -> None:
    specs = [
        ("SM_FF_HoverGrip_L", +1.0, Vector((0.42, -0.45, 1.34)), Vector((0.69, -0.14, 1.155))),
        ("SM_FF_HoverGrip_R", -1.0, Vector((-0.42, -0.45, 1.34)), Vector((-0.69, -0.14, 1.155))),
    ]
    for mesh_name, s, cam_loc, target in specs:
        col, mats = _setup_scene(REF_HOVER_1P)
        parts = _create_hover_grip_parts(s, col, mats)
        bpy.context.view_layer.update()
        pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        print(f"[{mesh_name}] bounds: X=[{mn[0]:.3f},{mx[0]:.3f}] Y=[{mn[1]:.3f},{mx[1]:.3f}] Z=[{mn[2]:.3f},{mx[2]:.3f}]", flush=True)
        # Assert alignment directly inside controller envelope (tolerance +-3cm)
        if s > 0 and (mn[0] < 0.60 or mx[0] > 0.78 or mn[2] < 1.09 or mx[2] > 1.23):
            raise RuntimeError(f"{mesh_name} out of controller_l envelope: X={mn[0]:.3f}..{mx[0]:.3f} Z={mn[2]:.3f}..{mx[2]:.3f}")
        if s < 0 and (mn[0] < -0.78 or mx[0] > -0.60 or mn[2] < 1.09 or mx[2] > 1.23):
            raise RuntimeError(f"{mesh_name} out of controller_r envelope: X={mn[0]:.3f}..{mx[0]:.3f} Z={mn[2]:.3f}..{mx[2]:.3f}")

        ucx_c = (0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1]), 0.5 * (mn[2] + mx[2]))
        ucx_s = (max(mx[0] - mn[0], 0.05), max(mx[1] - mn[1], 0.05), max(mx[2] - mn[2], 0.05))

        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
        if tris > 3000:
            raise RuntimeError(f"{mesh_name} tris {tris} exceeds 3000!")

        qa_out = QA_T7_DIR / "QA_SM_FF_HoverGrips.png" if s > 0 else None
        mp.finalize_and_export_hero(
            mesh_name=mesh_name,
            parts=parts,
            ucx_boxes=[(f"UCX_{mesh_name}_01", ucx_c, ucx_s)],
            export_col=col,
            mat_ucx=mats["M_FF_WroughtIron"],
            cam_loc=cam_loc,
            target=target,
            lights=GRIP_LIGHTS,
            blend_out=BLEND_T7_DIR / f"{mesh_name}.blend",
            fbx_out=EQUIP_T7_DIR / f"{mesh_name}.fbx",
            icon_256=None,
            icon_512=None,
            cam_lens=48.0,
            texels_per_meter=2.4,
            qa_out=qa_out,
        )


# ---------------------------------------------------------------------------
# 2. Steam-Driven Timber Saw (SM_FF_SteamTimberSaw & SM_FF_SteamTimberSaw_Item)
# ---------------------------------------------------------------------------

def _create_steam_timber_saw_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """
    Build Steampunk Boiler-Powered Timber Saw in exact SK_Chainsaw_01 component space:
      RightHandle = (0.0, 0.0, 0.0)
      Body_r/l    = X[-0.17..+0.12], Y[-0.49..-0.12], Z[-0.12..+0.10]
      LeftHandle  = X[-0.00..+0.23], Y[-0.41..-0.21], Z[+0.09..+0.20] (center +0.126,-0.237,+0.174)
      Saw Blade   = X[-0.105..-0.058], Y[-1.53..-0.48], Z[-0.12..+0.055]
    """
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Rear Trigger Grip & Stock at RightHandle=(0,0,0)
    parts.append(_p("TS_RearStockBase", mp.bm_box((-0.025, -0.055, -0.065), (0.095, 0.255, 0.075)), mahog, col, 0.004))
    parts.append(_p("TS_RearGripBar", mp.bm_beam((0.0, 0.065, -0.015), (0.0, -0.105, -0.005), 0.036, 0.044), leather, col, 0.003))
    parts.append(_p("TS_TopSpineBridge", mp.bm_beam((-0.015, -0.015, 0.032), (-0.045, -0.140, 0.038), 0.042, 0.030), iron, col, 0.003))
    # Forged iron lower knuckle guard loop & brass trigger
    parts.append(_p("TS_GuardPostRear", mp.bm_beam((0.0, 0.065, -0.025), (0.0, 0.048, -0.138), 0.018, 0.020), iron, col, 0.002))
    parts.append(_p("TS_GuardBottom", mp.bm_beam((0.0, 0.048, -0.138), (-0.015, -0.125, -0.128), 0.020, 0.020), iron, col, 0.002))
    parts.append(_p("TS_GuardPostFront", mp.bm_beam((-0.015, -0.125, -0.128), (-0.025, -0.135, -0.045), 0.022, 0.022), iron, col, 0.002))
    parts.append(_p("TS_BrassTrigger", mp.bm_beam((0.0, -0.055, -0.018), (0.0, -0.042, -0.062), 0.012, 0.018), brass, col, 0.0015))

    # 2. Horizontal Riveted Copper & Brass Steam Boiler Engine Body (X=-0.16..+0.11, Y=-0.48..-0.12)
    parts.append(_p("TS_ChassisPlate", mp.bm_box((-0.030, -0.305, -0.048), (0.240, 0.355, 0.095)), iron, col, 0.005))
    parts.append(_p("TS_BoilerDrum", mp.bm_cylinder((-0.025, -0.305, 0.002), 0.092, 0.320, 14, "Y"), copper, col, 0.003))
    parts.append(_p("TS_BoilerCapF", mp.bm_cylinder((-0.025, -0.468, 0.002), 0.095, 0.028, 14, "Y", radius2=0.072), brass, col, 0.002))
    parts.append(_p("TS_BoilerCapB", mp.bm_cylinder((-0.025, -0.142, 0.002), 0.095, 0.028, 14, "Y", radius2=0.076), iron, col, 0.002))
    for by in (-0.395, -0.305, -0.215):
        parts.append(_p(f"TS_BoilerStrap_{by:.3f}", mp.bm_cylinder((-0.025, by, 0.002), 0.097, 0.018, 14, "Y"), brass, col, 0.001))

    # Undercut firebox grate housing with proud M_FF_EmberGlow louvers along left/right belly (proud >= 6mm!)
    parts.append(_p("TS_FireboxBelly", mp.bm_box((-0.030, -0.305, -0.088), (0.195, 0.275, 0.056)), iron, col, 0.004))
    for lx in (-0.132, 0.072):
        for ly in (-0.37, -0.30, -0.23):
            parts.append(_p(f"TS_EmberSlot_{lx:.2f}_{ly:.2f}", mp.bm_box((lx, ly, -0.086), (0.014, 0.044, 0.028)), ember, col, 0.0, smooth=False))
    parts.append(_p("TS_SightEmberCore", mp.bm_cylinder((-0.025, -0.132, 0.002), 0.032, 0.016, 10, "Y"), ember, col, 0.0, smooth=False))
    parts.append(_p("TS_SightBezel", mp.bm_tube_ring((-0.025, -0.128, 0.002), 0.040, 0.026, 0.014, 12, "Y"), gold, col, 0.0))

    # Left engine side (+X): Brass flywheel housing & twin angled steam chimney stacks + pressure gauge
    parts.append(_p("TS_SideCheekL", mp.bm_box((0.088, -0.305, -0.010), (0.038, 0.240, 0.145)), oak, col, 0.004))
    parts.append(_p("TS_PressureGaugeBody", mp.bm_cylinder((0.112, -0.210, 0.015), 0.034, 0.024, 12, "X"), brass, col, 0.0015))
    parts.append(_p("TS_PressureGaugeFace", mp.bm_cylinder((0.126, -0.210, 0.015), 0.024, 0.006, 12, "X"), gold, col, 0.001))
    # Twin compact copper-brass exhaust pipes venting upward-left behind LeftHandle
    for ey, tz in ((-0.395, 0.148), (-0.340, 0.135)):
        parts.append(_p(f"TS_ExhaustPipe_{ey:.3f}", mp.bm_beam((0.028, ey, 0.055), (0.055, ey + 0.015, tz), 0.024, 0.024), brass, col, 0.0015))
        parts.append(_p(f"TS_ExhaustRim_{ey:.3f}", mp.bm_cylinder((0.055, ey + 0.015, tz), 0.019, 0.016, 10, "Z"), iron, col, 0.001))

    # Right engine side (-X = X~-0.145): Heavy drive sprocket housing aligning into the saw bar at X=-0.082!
    parts.append(_p("TS_DriveHousing", mp.bm_cylinder((-0.118, -0.415, -0.022), 0.078, 0.072, 12, "X"), iron, col, 0.003))
    parts.append(_p("TS_FlywheelGear", mp.bm_spur_gear((-0.156, -0.415, -0.022), 0.068, 0.048, 0.018, 0.016, 10, "X"), brass, col, 0.0))
    parts.append(_p("TS_AxleBoss", mp.bm_cylinder((-0.165, -0.415, -0.022), 0.024, 0.022, 10, "X"), gold, col, 0.0015))

    # 3. Top LeftHandle Overhand Bail passing cleanly through LeftHandle=(+0.126, -0.237, +0.174)!
    parts.append(_p("TS_BailMountTop", mp.bm_beam((-0.078, -0.265, 0.080), (-0.012, -0.250, 0.168), 0.026, 0.026), iron, col, 0.002))
    parts.append(_p("TS_BailTopBar", mp.bm_beam((-0.012, -0.250, 0.168), (0.145, -0.237, 0.174), 0.032, 0.032), leather, col, 0.003))
    parts.append(_p("TS_BailCollarL", mp.bm_cylinder((0.145, -0.237, 0.174), 0.022, 0.024, 10, "Z"), brass, col, 0.0015))
    parts.append(_p("TS_BailSideLeg", mp.bm_beam((0.145, -0.237, 0.174), (0.105, -0.345, -0.025), 0.024, 0.024), iron, col, 0.002))

    # 4. Forward Forged Bucking Dogs & Long Mithril-Steel Guide Bar (X = -0.082, Y = -0.48..-1.51)
    bx = -0.082
    bz = -0.028
    # Heavy bucking spikes biting into tree trunks
    for sz in (-0.082, -0.048, -0.012, 0.024):
        parts.append(_p(f"TS_BuckDog_{sz:.3f}", mp.bm_beam((bx, -0.475, sz), (bx, -0.535, sz + 0.008), 0.014, 0.016), iron, col, 0.0015))

    # Central steel guide bar slab (with full-length milled fuller rib + brass sprocket nose pulley)
    parts.append(_p("TS_GuideBar", mp.bm_box((bx, -0.975, bz), (0.016, 1.00, 0.118)), steel, col, 0.002))
    parts.append(_p("TS_BarFullerRib", mp.bm_box((bx, -0.955, bz), (0.022, 0.88, 0.038)), brass, col, 0.0015))
    parts.append(_p("TS_BarClampPlate", mp.bm_box((bx, -0.545, bz), (0.028, 0.145, 0.128)), iron, col, 0.002))
    parts.append(_p("TS_NoseWheel", mp.bm_cylinder((bx, -1.475, bz), 0.059, 0.020, 14, "X"), steel, col, 0.0015))
    parts.append(_p("TS_NoseRivet", mp.bm_cylinder((bx, -1.475, bz), 0.024, 0.026, 10, "X"), brass, col, 0.001))

    # Sharp Toothed Chain Links along top (Z=+0.036), bottom (Z=-0.092), and rounded nose (-1.535)
    n_teeth = 13
    for i in range(n_teeth):
        ty = -0.525 - i * 0.076
        parts.append(_p(f"TS_ToothTop_{i:02d}", mp.bm_beam((bx, ty + 0.012, bz + 0.060), (bx, ty - 0.018, bz + 0.088), 0.014, 0.018), steel, col, 0.0, smooth=False))
        parts.append(_p(f"TS_ToothBot_{i:02d}", mp.bm_beam((bx, ty - 0.012, bz - 0.060), (bx, ty + 0.018, bz - 0.088), 0.014, 0.018), steel, col, 0.0, smooth=False))
    # Nose tip radial saw teeth around Y=-1.475 semicircle
    for deg in (-60.0, -25.0, 10.0, 45.0):
        rad = math.radians(deg)
        p0 = (bx, -1.475 - 0.056 * math.cos(rad), bz + 0.056 * math.sin(rad))
        p1 = (bx, -1.475 - 0.084 * math.cos(rad + 0.15), bz + 0.084 * math.sin(rad + 0.15))
        parts.append(_p(f"TS_ToothNose_{deg:.0f}", mp.bm_beam(p0, p1, 0.014, 0.016), steel, col, 0.0, smooth=False))

    return parts


def build_steam_timber_saw() -> None:
    # 1. Held/1P/3P Equipment Mesh (RightHandle component space — NEVER grounded!)
    col, mats = _setup_scene(REF_CHAINSAW)
    parts = _create_steam_timber_saw_parts(col, mats)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    print(f"[SM_FF_SteamTimberSaw] component bounds: X=[{mn[0]:.3f},{mx[0]:.3f}] Y=[{mn[1]:.3f},{mx[1]:.3f}] Z=[{mn[2]:.3f},{mx[2]:.3f}]", flush=True)
    if mx[1] < 0.02 or mn[1] > -1.35:
        raise RuntimeError(f"SM_FF_SteamTimberSaw Y alignment mismatch: Y=[{mn[1]:.3f},{mx[1]:.3f}]")

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    if tris > 4500:
        raise RuntimeError(f"SM_FF_SteamTimberSaw tris {tris} exceeds 4500 budget!")

    ucx_boxes = [
        ("UCX_SM_FF_SteamTimberSaw_01", (-0.02, -0.24, 0.01), (0.32, 0.56, 0.34)),
        ("UCX_SM_FF_SteamTimberSaw_02", (-0.08, -1.00, -0.03), (0.08, 1.06, 0.18)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTimberSaw",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((1.32, -1.55, 0.42)),
        target=Vector((-0.02, -0.72, -0.02)),
        lights=SAW_LIGHTS,
        blend_out=BLEND_T3_DIR / "SM_FF_SteamTimberSaw.blend",
        fbx_out=EQUIP_T3_DIR / "SM_FF_SteamTimberSaw.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=50.0,
        texels_per_meter=2.0,
        qa_out=QA_T3_DIR / "QA_SM_FF_SteamTimberSaw.png",
    )

    # 2. Grounded Conveyor / Pickup Item Mesh + Auto-Framed Diagonal Icons
    col, mats = _setup_scene(None)
    item_parts = _create_steam_timber_saw_parts(col, mats)
    # Rotate flat slightly diagonally & ground Z=0 for crisp belt silhouette & icon readability
    bpy.ops.object.select_all(action="DESELECT")
    for obj in item_parts:
        obj.rotation_euler = Euler((0.0, math.radians(-8.0), math.radians(-42.0)), "XYZ")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = item_parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mp.center_xy_and_ground_z0(item_parts)

    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in item_parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = (0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1]), 0.5 * (mn[2] + mx[2]))
    ucx_s = (max(mx[0] - mn[0], 0.12), max(mx[1] - mn[1], 0.12), max(mx[2] - mn[2], 0.10))

    item_blend = BLEND_T3_DIR / "SM_FF_SteamTimberSaw_Item.blend"
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTimberSaw_Item",
        parts=item_parts,
        ucx_boxes=[("UCX_SM_FF_SteamTimberSaw_Item_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((1.08, -1.22, 0.86)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=SAW_LIGHTS,
        blend_out=item_blend,
        fbx_out=ITEM_T3_DIR / "SM_FF_SteamTimberSaw_Item.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=48.0,
        texels_per_meter=2.0,
        qa_out=None,
    )

    # Render crisp 3/4 diagonal studio icon matching other FantisFactory tools
    bpy.ops.wm.open_mainfile(filepath=str(item_blend))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((1.35, -1.10, 0.72))
        cam.data.lens = 50.0
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.05)))
        roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(-22.0)), "XYZ").to_matrix()
        cam.rotation_euler = roll_mat.to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(item_blend))
    toolkit.cmd_render_icon(
        item_blend,
        ICON_T3_DIR / "T_Icon_SteamTimberSaw_256.png",
        ICON_T3_DIR / "T_Icon_SteamTimberSaw_512.png",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Phase 2 equipment (HoverGrips & SteamTimberSaw)")
    parser.add_argument("--only-hovergrips", action="store_true")
    parser.add_argument("--only-timbersaw", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    run_all = not (args.only_hovergrips or args.only_timbersaw)
    if run_all or args.only_hovergrips:
        build_hover_grips()
    if run_all or args.only_timbersaw:
        build_steam_timber_saw()
    print("[PHASE 2 EQUIPMENT COMPLETE]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
