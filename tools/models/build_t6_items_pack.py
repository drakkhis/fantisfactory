#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 6 & Phase 3 Core Items + UI Icons (AAA Pass):
  Items (grounded Z=0, centered XY, <= 4,200 tris, 0 n-gons):
    1. SM_FF_ArcaneComputingMatrix  (Desc_Computer_C -> T_Icon_ArcaneComputingMatrix_{256,512})
    2. SM_FF_ClockworkDriveEngine   (Desc_SpaceElevatorPart_4_C -> T_Icon_ClockworkDriveEngine_{256,512})
    3. SM_FF_CelestialGyroscope     (Desc_SpaceElevatorPart_5_C -> T_Icon_CelestialGyroscope_{256,512})

  Icon-Only Showcase Scenes (saved under build/icon_scenes/ only, no FBX export):
    4. T_Icon_GrandDraftingHall_Mk2_{256,512}   (Build_BlueprintDesigner_MK2_C / Schematic_6-6_C)
    5. T_Icon_DaisyChainConduit_{256,512}       (Research_Caterium_5_2_C -> assets/exports/mam/icons/)
    6. T_Icon_MasterAlchemistSatchel_{256,512}  (Research_Sulfur_6_C -> assets/exports/mam/icons/)
    7. T_Icon_ManualRiftUploader_{256,512}      (Research_Alien_CentralInventory_C -> assets/exports/mam/icons/)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_items_pack.py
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
import build_t4_drafting_pavilion as t4_draft  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "items"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "items"

MAM_ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
MAM_QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

ITEM_LIGHTS = [
    ("Studio_Key_Light", Vector((1.75, -2.05, 2.40)), 255.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.95, -1.40, 1.35)), 125.0, 2.2),
    ("Studio_Rim_Light", Vector((-1.00, 1.90, 2.00)), 195.0, 1.6),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.004,
    smooth: bool = True,
    sharp_deg: float = 42.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _poke_ngons(bm: bmesh.types.BMesh) -> bmesh.types.BMesh:
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.poke(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_octa_crystal(center: tuple[float, float, float], r: float, h: float) -> bmesh.types.BMesh:
    bm = bmesh.new()
    cx, cy, cz = center
    sides = 6
    ring_lo = []
    ring_hi = []
    for k in range(sides):
        th = 2.0 * math.pi * k / float(sides)
        c, s = math.cos(th), math.sin(th)
        ring_lo.append(bm.verts.new((cx + r * 0.85 * c, cy + r * 0.85 * s, cz - h * 0.16)))
        ring_hi.append(bm.verts.new((cx + r * c, cy + r * s, cz + h * 0.16)))
    top = bm.verts.new((cx, cy, cz + h * 0.50))
    bot = bm.verts.new((cx, cy, cz - h * 0.50))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((bot, ring_lo[kn], ring_lo[k]))
        bm.faces.new((ring_lo[k], ring_lo[kn], ring_hi[kn], ring_hi[k]))
        bm.faces.new((ring_hi[k], ring_hi[kn], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_torus_tilted(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    major_segs: int = 24,
    minor_segs: int = 8,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_segs):
        phi = 2.0 * math.pi * i / float(major_segs)
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for j in range(minor_segs):
            th = 2.0 * math.pi * j / float(minor_segs)
            rr = major_r + minor_r * math.cos(th)
            ring.append(bm.verts.new((rr * cp, rr * sp, minor_r * math.sin(th))))
        rings.append(ring)
    for i in range(major_segs):
        inext = (i + 1) % major_segs
        r0, r1 = rings[i], rings[inext]
        for j in range(minor_segs):
            jnext = (j + 1) % minor_segs
            bm.faces.new((r0[j], r1[j], r1[jnext], r0[jnext]))
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _finalize_item(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    icon_name: str,
    cam_loc: tuple[float, float, float],
    target_z: float,
    cam_lens: float = 52.0,
    texels_per_meter: float = 1.60,
    max_tris: int = 4000,
) -> None:
    mp.center_xy_and_ground_z0(parts)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = ((mn[0] + mx[0]) * 0.5, (mn[1] + mx[1]) * 0.5, (mn[2] + mx[2]) * 0.5)
    ucx_s = (max(mx[0] - mn[0], 0.08), max(mx[1] - mn[1], 0.08), max(mx[2] - mn[2], 0.08))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {max_tris})")
    if tris > max_tris:
        raise RuntimeError(f"{name} pre-export tri estimate {tris} exceeds budget {max_tris}!")

    mp.finalize_and_export_hero(
        mesh_name=name,
        parts=parts,
        ucx_boxes=[(f"UCX_{name}_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=Vector(cam_loc),
        target=Vector((0.0, 0.0, target_z)),
        lights=ITEM_LIGHTS,
        blend_out=BLEND_DIR / f"{name}.blend",
        fbx_out=EXPORT_DIR / f"{name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=QA_DIR / f"QA_{name}.png",
    )


def _render_icon_only(
    scene_name: str,
    parts: list[bpy.types.Object],
    icon_256: Path,
    icon_512: Path,
    qa_out: Path,
    cam_loc: tuple[float, float, float],
    target: tuple[float, float, float],
    lights: list[tuple[str, Vector, float, float]],
    cam_lens: float = 48.0,
    texels: float = 1.4,
    ground: bool = True,
) -> None:
    if ground:
        mp.center_xy_and_ground_z0(parts)
    for o in parts:
        mp.apply_box_uv(o.data, texels, True)
        mp.apply_weighted_normals(o)
    bpy.context.view_layer.update()

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector(cam_loc)
        cam.data.lens = cam_lens
        toolkit._point_at(cam, Vector(target))
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, Vector(target))

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    scratch_blend = SCRATCH_BLEND_DIR / f"{scene_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch_blend))
    toolkit.cmd_render_icon(scratch_blend, icon_256, icon_512)
    mp.render_qa_sheet(scratch_blend, qa_out, Vector(cam_loc), Vector(target), cam_lens=cam_lens)


# ---------------------------------------------------------------------------
# 1. SM_FF_ArcaneComputingMatrix (Desc_Computer_C)
# ---------------------------------------------------------------------------

def build_arcane_computing_matrix() -> None:
    col, m = _setup_scene()
    mahog, iron, brass, gold, mithril, cyan, dark, glass = (
        m["M_FF_Mahogany"], m["M_FF_WroughtIron"], m["M_FF_Brass"],
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_DarkBasalt"], m["M_FF_ClearCisternGlass"],
    )
    parts: list[bpy.types.Object] = []

    # Tiered mahogany & basalt calculating casket base (~0.56 x 0.44 x 0.36 m)
    parts.append(_p("ACM_BasaltFoot", mp.bm_box((0.0, 0.0, 0.03), (0.58, 0.46, 0.06)), dark, col, 0.008))
    parts.append(_p("ACM_CasketBody", mp.bm_box((0.0, 0.0, 0.14), (0.52, 0.40, 0.16)), mahog, col, 0.010))
    parts.append(_p("ACM_BrassFrame", mp.bm_box((0.0, 0.0, 0.22), (0.54, 0.42, 0.03)), brass, col, 0.005))

    # Corner brass claw brackets
    for sx in (-0.25, 0.25):
        for sy in (-0.19, 0.19):
            parts.append(_p(f"ACM_Corner_{sx:.2f}_{sy:.2f}", mp.bm_box((sx, sy, 0.13), (0.05, 0.05, 0.22)), iron, col, 0.005))

    # Stacked parallel mithril logic wafers + gold trace busbars on deck
    for i in range(4):
        ox = -0.15 + i * 0.10
        parts.append(_p(f"ACM_Wafer_{i}", mp.bm_box((ox, -0.02, 0.28), (0.035, 0.28, 0.10)), mithril, col, 0.003))
        parts.append(_p(f"ACM_Bus_{i}", mp.bm_box((ox, -0.02, 0.34), (0.042, 0.16, 0.018)), gold, col, 0.002))

    # Front mechanical gear drum & toggle dials facing -Y
    parts.append(_p("ACM_FrontDrum", mp.bm_cylinder((0.0, -0.225, 0.13), 0.042, 0.36, 12, "X"), brass, col, 0.0))
    for kx in (-0.12, 0.0, 0.12):
        parts.append(_p(f"ACM_Dial_{kx:.2f}", mp.bm_spur_gear((kx, -0.23, 0.13), 0.048, 0.036, 0.016, 0.022, 8, "Y"), gold, col, 0.0))

    # Elevated astrolabe crystal core housing at back (+Y)
    parts.append(_p("ACM_CorePedestal", mp.bm_cylinder((0.0, 0.08, 0.26), 0.095, 0.08, 14, "Z"), brass, col, 0.0))
    parts.append(_p("ACM_CoreRingA", _bm_torus_tilted((0.0, 0.08, 0.36), 0.105, 0.013, (68.0, 0.0, 25.0), 16, 6), gold, col, 0.0))
    parts.append(_p("ACM_CoreRingB", _bm_torus_tilted((0.0, 0.08, 0.36), 0.085, 0.011, (-62.0, 28.0, 0.0), 16, 6), mithril, col, 0.0))
    parts.append(_p("ACM_CoreCrystal", _bm_octa_crystal((0.0, 0.08, 0.36), 0.052, 0.11), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("ACM_DomeGlass", mp.bm_open_cylinder((0.0, 0.08, 0.35), 0.125, 0.15, 16), glass, col, bevel=0.0, smooth=True, recalc_normals=False))

    _finalize_item(
        "SM_FF_ArcaneComputingMatrix",
        parts,
        col,
        iron,
        "T_Icon_ArcaneComputingMatrix",
        (0.76, -0.82, 0.58),
        0.20,
        cam_lens=52.0,
        max_tris=3800,
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_ClockworkDriveEngine (Desc_SpaceElevatorPart_4_C)
# ---------------------------------------------------------------------------

def build_clockwork_drive_engine() -> None:
    col, m = _setup_scene()
    iron, copper, brass, mithril, rubber, ember, gold = (
        m["M_FF_WroughtIron"], m["M_FF_Copper"], m["M_FF_Brass"],
        m["M_FF_MithrilSteel"], m["M_FF_DarkBasalt"], m["M_FF_EmberGlow"], m["M_FF_SunGold"],
    )
    parts: list[bpy.types.Object] = []

    # Heavy twin-rail wrought-iron sump bed + dark elastic resin dampener pads (~0.64 x 0.48 x 0.50 m)
    parts.append(_p("CDE_SumpPlate", mp.bm_box((0.0, 0.0, 0.03), (0.62, 0.44, 0.06)), iron, col, 0.008))
    for sx in (-0.24, 0.24):
        for sy in (-0.17, 0.17):
            parts.append(_p(f"CDE_MountPad_{sx:.2f}_{sy:.2f}", mp.bm_cylinder((sx, sy, 0.07), 0.052, 0.05, 10, "Z"), rubber, col, 0.004))

    # Central glowing ember combustion crankcase
    parts.append(_p("CDE_Crankcase", mp.bm_cylinder((0.0, 0.0, 0.16), 0.14, 0.46, 14, "X"), iron, col, 0.006))
    parts.append(_p("CDE_FireCore", mp.bm_box((0.0, 0.0, 0.18), (0.28, 0.22, 0.11)), ember, col, 0.0, smooth=False))
    for kx in (-0.10, 0.0, 0.10):
        parts.append(_p(f"CDE_Grate_{kx:.2f}", mp.bm_box((kx, -0.135, 0.18), (0.028, 0.03, 0.10)), brass, col, 0.002))

    # Twin angled V-cylinders with mithril cooling fins & copper exhaust manifolds
    for side in (-1.0, 1.0):
        ang = side * 0.48
        cy = side * 0.11
        cz = 0.30
        for cx in (-0.12, 0.12):
            cyl_bm = mp.bm_cylinder((0.0, 0.0, 0.0), 0.072, 0.20, 12, "Z")
            head_bm = mp.bm_box((0.0, 0.0, 0.105), (0.16, 0.16, 0.035))
            rot_m = Matrix.Translation((cx, cy, cz)) @ Euler((ang, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(cyl_bm, matrix=rot_m, verts=cyl_bm.verts)
            bmesh.ops.transform(head_bm, matrix=rot_m, verts=head_bm.verts)
            parts.append(_p(f"CDE_Cyl_{side:.0f}_{cx:.2f}", cyl_bm, copper, col, 0.003))
            parts.append(_p(f"CDE_Head_{side:.0f}_{cx:.2f}", head_bm, brass, col, 0.004))

    # Exposed clockwork escapement flywheels on both ends (+X / -X)
    for end_s in (-1.0, 1.0):
        parts.append(_p(f"CDE_Flywheel_{end_s:.0f}", mp.bm_spoked_wheel((end_s * 0.27, 0.0, 0.16), "X", 0.13, 0.036, 0.032, 6, 0.014, 14), brass, col, 0.0))
        parts.append(_p(f"CDE_CapGear_{end_s:.0f}", mp.bm_spur_gear((end_s * 0.31, 0.0, 0.16), 0.065, 0.048, 0.020, 0.025, 8, "X"), gold, col, 0.0))

    # Top mithril intake manifold bridge
    parts.append(_p("CDE_TopManifold", mp.bm_box((0.0, 0.0, 0.41), (0.36, 0.12, 0.065)), mithril, col, 0.005))
    parts.append(_p("CDE_PressureGauge", mp.bm_cylinder((0.0, -0.07, 0.43), 0.048, 0.035, 12, "Y"), gold, col, 0.0))

    _finalize_item(
        "SM_FF_ClockworkDriveEngine",
        parts,
        col,
        iron,
        "T_Icon_ClockworkDriveEngine",
        (0.84, -0.90, 0.62),
        0.22,
        cam_lens=52.0,
        max_tris=4200,
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_CelestialGyroscope (Desc_SpaceElevatorPart_5_C)
# ---------------------------------------------------------------------------

def build_celestial_gyroscope() -> None:
    col, m = _setup_scene()
    dark, iron, brass, gold, mithril, cyan = (
        m["M_FF_DarkBasalt"], m["M_FF_WroughtIron"], m["M_FF_Brass"],
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts: list[bpy.types.Object] = []

    # Stepped octagonal observatory plinth & cradle yoke
    parts.append(_p("CGS_PlinthBase", mp.bm_cylinder((0.0, 0.0, 0.035), 0.26, 0.07, 8, "Z"), dark, col, 0.008))
    parts.append(_p("CGS_PlinthCollar", mp.bm_cylinder((0.0, 0.0, 0.085), 0.21, 0.04, 16, "Z"), brass, col, 0.004))
    parts.append(_p("CGS_YokeBridge", mp.bm_box((0.0, 0.0, 0.13), (0.48, 0.07, 0.05)), iron, col, 0.006))
    for sx in (-0.23, 0.23):
        parts.append(_p(f"CGS_YokeArm_{sx:.2f}", mp.bm_box((sx, 0.0, 0.25), (0.045, 0.065, 0.22)), iron, col, 0.005))
        parts.append(_p(f"CGS_Trunnion_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.34), 0.032, 0.08, 10, "X"), gold, col, 0.002))

    # Triple concentric gimbal rings
    parts.append(_p("CGS_OuterRing", _bm_torus_tilted((0.0, 0.0, 0.34), 0.205, 0.018, (90.0, 0.0, 12.0), 28, 8), mithril, col, 0.0))
    parts.append(_p("CGS_MidRing", _bm_torus_tilted((0.0, 0.0, 0.34), 0.162, 0.015, (64.0, 32.0, -18.0), 24, 6), gold, col, 0.0))
    parts.append(_p("CGS_InnerRing", _bm_torus_tilted((0.0, 0.0, 0.34), 0.120, 0.013, (-48.0, 56.0, 24.0), 22, 6), brass, col, 0.0))

    # Radiant faceted cyan astral core orb + equatorial runic bezel
    parts.append(_p("CGS_AstralCore", _bm_octa_crystal((0.0, 0.0, 0.34), 0.078, 0.155), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("CGS_CoreBand", _bm_torus_tilted((0.0, 0.0, 0.34), 0.082, 0.009, (0.0, 0.0, 0.0), 18, 6), gold, col, 0.0))

    # Twin crown sighting pointers
    for sy in (-0.19, 0.19):
        parts.append(_p(f"CGS_Scribe_{sy:.2f}", mp.bm_cylinder((0.0, sy * 0.45, 0.56), 0.010, 0.07, 8, "Z", radius2=0.002), gold, col, 0.0))

    _finalize_item(
        "SM_FF_CelestialGyroscope",
        parts,
        col,
        iron,
        "T_Icon_CelestialGyroscope",
        (0.74, -0.82, 0.62),
        0.28,
        cam_lens=52.0,
        max_tris=3800,
    )


# ---------------------------------------------------------------------------
# 4. Tier 6 Grand Drafting Hall Mk.2 Icon (Icon-Only Diorama)
# ---------------------------------------------------------------------------

def build_drafting_hall_mk2_icon() -> None:
    col, m = _setup_scene()
    parts: list[bpy.types.Object] = []

    def _spawn(fn, offset: tuple[float, float, float], rot_z_deg: float = 0.0) -> None:
        for o in fn(m, col):
            if rot_z_deg != 0.0:
                o.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
            o.location = Vector(offset)
            parts.append(o)

    _spawn(t4_draft._make_base_corner_parts, (0.0, 0.0, 0.0))
    _spawn(t4_draft._make_base_between_parts, (-4.0, 0.0, 0.0))
    _spawn(t4_draft._make_lectern_parts, (-4.0, -10.0, 1.0))
    _spawn(t4_draft._make_top_corner_parts, (0.0, 0.0, 9.04))

    # Tier 6 Mk.2 differentiation: glowing arcane cyan drafting floor runes + gilded mithril crown finial & twin beacons
    cyan, gold, mithril = m["MI_FF_ArcaneCyanGlow"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"]
    for off in (-3.2, 0.0, 3.2):
        parts.append(_p(f"MK2_RuneX_{off:.1f}", mp.bm_box((4.0, -4.0 + off, 1.05), (7.6, 0.16, 0.04)), cyan, col, bevel=0.0, smooth=False))
        parts.append(_p(f"MK2_RuneY_{off:.1f}", mp.bm_box((4.0 + off, -4.0, 1.05), (0.16, 7.6, 0.04)), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("MK2_CrownSpire", mp.bm_frustum(17.1, 19.6, 1.15, 1.15, 0.24, 0.24, cx=8.30, cy=-8.30), mithril, col, 0.02))
    parts.append(_p("MK2_CrownBeacon", _bm_octa_crystal((8.30, -8.30, 20.6), 0.72, 1.55), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("MK2_CrownHalo", _bm_torus_tilted((8.30, -8.30, 20.6), 1.25, 0.12, (25.0, -15.0, 0.0), 20, 6), gold, col, 0.0))

    _render_icon_only(
        "Icon_GrandDraftingHall_Mk2",
        parts,
        ICON_DIR / "T_Icon_GrandDraftingHall_Mk2_256.png",
        ICON_DIR / "T_Icon_GrandDraftingHall_Mk2_512.png",
        QA_DIR / "QA_GrandDraftingHall_Mk2.png",
        cam_loc=(24.0, -34.5, 22.0),
        target=(2.2, -5.8, 8.0),
        lights=t4_draft.LARGE_LIGHTS,
        cam_lens=34.0,
        texels=0.32,
        ground=False,
    )


# ---------------------------------------------------------------------------
# 5-7. Tier 6 MAM Upgrade Node Icons (Icon-Only Dioramas)
# ---------------------------------------------------------------------------

def build_mam_tier6_upgrade_icons() -> None:
    MAM_ICON_DIR.mkdir(parents=True, exist_ok=True)
    MAM_QA_DIR.mkdir(parents=True, exist_ok=True)

    # 5. Runic Conduit Daisy-Chaining (Research_Caterium_5_2_C)
    col, m = _setup_scene()
    parts: list[bpy.types.Object] = []
    iron, brass, gold, copper, stone, cyan = (
        m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_SunGold"],
        m["M_FF_Copper"], m["M_FF_DressedStone"], m["MI_FF_ArcaneCyanGlow"],
    )
    parts.append(_p("DCC_BaseSlab", mp.bm_box((0.0, 0.0, 0.04), (0.62, 0.36, 0.08)), stone, col, 0.008))
    for sx in (-0.18, 0.18):
        parts.append(_p(f"DCC_Post_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 0.24), 0.052, 0.34, 12, "Z"), iron, col, 0.004))
        parts.append(_p(f"DCC_CollarA_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.34), 0.085, 0.04, 0.032, 12, "Z"), brass, col, 0.002))
        parts.append(_p(f"DCC_CollarB_{sx:.2f}", mp.bm_tube_ring((sx, 0.0, 0.42), 0.072, 0.035, 0.030, 12, "Z"), gold, col, 0.002))
        parts.append(_p(f"DCC_Orb_{sx:.2f}", _bm_octa_crystal((sx, 0.0, 0.49), 0.050, 0.095), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("DCC_BridgeArc", mp.bm_curved_pipe([(-0.18, 0.0, 0.43), (-0.06, 0.0, 0.54), (0.06, 0.0, 0.54), (0.18, 0.0, 0.43)], radius=0.024, segs=10), gold, col, 0.0))
    parts.append(_p("DCC_SecondArc", mp.bm_curved_pipe([(-0.18, 0.0, 0.34), (-0.06, 0.06, 0.40), (0.06, 0.06, 0.40), (0.18, 0.0, 0.34)], radius=0.018, segs=8), copper, col, 0.0))
    _render_icon_only(
        "Icon_DaisyChainConduit",
        parts,
        MAM_ICON_DIR / "T_Icon_DaisyChainConduit_256.png",
        MAM_ICON_DIR / "T_Icon_DaisyChainConduit_512.png",
        MAM_QA_DIR / "QA_DaisyChainConduit.png",
        cam_loc=(0.72, -0.82, 0.58),
        target=(0.0, 0.0, 0.25),
        lights=ITEM_LIGHTS,
        cam_lens=50.0,
        texels=1.8,
    )

    # 6. Master Alchemist's Satchel (Research_Sulfur_6_C)
    col, m = _setup_scene()
    parts = []
    leather, mahog, brass, gold, cyan, oak = (
        m["M_FF_Leather"], m["M_FF_Mahogany"], m["M_FF_Brass"],
        m["M_FF_SunGold"], m["MI_FF_EmeraldRuneGlow"], m["M_FF_WarmOak"],
    )
    parts.append(_p("MAS_PackBody", mp.bm_box((0.0, 0.0, 0.19), (0.44, 0.28, 0.36)), leather, col, 0.022))
    parts.append(_p("MAS_Flap", mp.bm_box((0.0, -0.02, 0.33), (0.45, 0.30, 0.11)), mahog, col, 0.016))
    for sx in (-0.13, 0.13):
        parts.append(_p(f"MAS_Strap_{sx:.2f}", mp.bm_box((sx, -0.155, 0.22), (0.045, 0.03, 0.28)), brass, col, 0.004))
        parts.append(_p(f"MAS_Buckle_{sx:.2f}", mp.bm_box((sx, -0.17, 0.16), (0.065, 0.032, 0.055)), gold, col, 0.004))
        parts.append(_p(f"MAS_SidePouch_{sx:.2f}", mp.bm_box((sx * 1.95, 0.0, 0.15), (0.09, 0.18, 0.20)), leather, col, 0.012))
    parts.append(_p("MAS_GuildSeal", mp.bm_cylinder((0.0, -0.175, 0.32), 0.058, 0.028, 12, "Y"), gold, col, 0.003))
    parts.append(_p("MAS_SealGem", _bm_octa_crystal((0.0, -0.19, 0.32), 0.028, 0.055), cyan, col, bevel=0.0, smooth=False))
    parts.append(_p("MAS_Bedroll", mp.bm_cylinder((0.0, 0.04, 0.42), 0.068, 0.42, 14, "X"), oak, col, 0.005))
    _render_icon_only(
        "Icon_MasterAlchemistSatchel",
        parts,
        MAM_ICON_DIR / "T_Icon_MasterAlchemistSatchel_256.png",
        MAM_ICON_DIR / "T_Icon_MasterAlchemistSatchel_512.png",
        MAM_QA_DIR / "QA_MasterAlchemistSatchel.png",
        cam_loc=(0.76, -0.82, 0.56),
        target=(0.0, 0.0, 0.22),
        lights=ITEM_LIGHTS,
        cam_lens=50.0,
        texels=1.8,
    )

    # 7. Manual Rift Uploader (Research_Alien_CentralInventory_C)
    col, m = _setup_scene()
    parts = []
    basalt, gold, mithril, violet, iron = (
        m["M_FF_DarkBasalt"], m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_AstralVioletGlow"], m["M_FF_WroughtIron"],
    )
    parts.append(_p("MRU_Plinth", mp.bm_cylinder((0.0, 0.0, 0.04), 0.22, 0.08, 8, "Z"), basalt, col, 0.008))
    parts.append(_p("MRU_Basin", mp.bm_tube_ring((0.0, 0.0, 0.12), 0.19, 0.12, 0.06, 16, "Z"), gold, col, 0.004))
    for k in range(3):
        th = 2.0 * math.pi * k / 3.0
        parts.append(_p(f"MRU_Prong_{k}", mp.bm_beam((0.17 * math.cos(th), 0.17 * math.sin(th), 0.11), (0.11 * math.cos(th), 0.11 * math.sin(th), 0.34), 0.038, 0.038), iron, col, 0.004))
    parts.append(_p("MRU_HaloA", _bm_torus_tilted((0.0, 0.0, 0.30), 0.145, 0.014, (55.0, 20.0, 0.0), 22, 6), gold, col, 0.0))
    parts.append(_p("MRU_HaloB", _bm_torus_tilted((0.0, 0.0, 0.30), 0.120, 0.012, (-55.0, 25.0, 40.0), 20, 6), mithril, col, 0.0))
    parts.append(_p("MRU_MercerOrb", _bm_octa_crystal((0.0, 0.0, 0.30), 0.068, 0.145), violet, col, bevel=0.0, smooth=False))
    _render_icon_only(
        "Icon_ManualRiftUploader",
        parts,
        MAM_ICON_DIR / "T_Icon_ManualRiftUploader_256.png",
        MAM_ICON_DIR / "T_Icon_ManualRiftUploader_512.png",
        MAM_QA_DIR / "QA_ManualRiftUploader.png",
        cam_loc=(0.68, -0.74, 0.52),
        target=(0.0, 0.0, 0.22),
        lights=ITEM_LIGHTS,
        cam_lens=50.0,
        texels=1.8,
    )


def main() -> int:
    build_arcane_computing_matrix()
    build_clockwork_drive_engine()
    build_celestial_gyroscope()
    build_drafting_hall_mk2_icon()
    build_mam_tier6_upgrade_icons()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
