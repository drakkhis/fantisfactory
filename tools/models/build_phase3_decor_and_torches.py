#!/usr/bin/env python3
"""
Phase 3 Procedural Blender 5.3.0 Generator — Torches, Arrival Vessel Monument & Courtyard Decor Props:
  1. SM_FF_TorchFlame              -> Shared sculpted multi-tongue ember flame (origin (0,0,0), NOT grounded)
  2. SM_FF_WallTorch               -> Wall-mounted wrought-iron sconce (+X outward from X=0 wall, flame @ (0.38,0,0.24))
  3. SM_FF_StandingBrazier         -> Grounded stone & wrought-iron tripod courtyard brazier (flame @ (0,0,1.36))
  4. SM_FF_ArrivalVessel_Monument  -> Grounded Guild Memorial Reliquary Vessel on octagonal carved stone plinth
  5. SM_FF_Prop_HayBale            -> Grounded stacked thatched straw bales on slatted oak farm pallet
  6. SM_FF_Prop_OakKegs            -> Grounded timber stillage cradle with banded mahogany/oak barrels & brass taps
  7. SM_FF_Prop_GuildBanner        -> Grounded stone plinth, tall iron standard & heraldy guild banner
  8. SM_FF_Prop_CrateStack         -> Grounded medieval supply crates, chest & tied canvas sacks

Strict invariants:
  - Reuses ONLY existing shared M_FF_* and MI_FF_* materials (0 new ShaderMaps).
  - WallTorch & TorchFlame keep exact pivot coordinates (NEVER call center_xy_and_ground_z0 on them).
  - Grounded props call mp.center_xy_and_ground_z0(parts) and include clean UCX_* hulls.
  - All parts stay cleanly within real-time poly budgets (<=12k monument, <=5k props/torches, <=400 flame).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_phase3_decor_and_torches.py
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import build_t0_arrival_vessel as arrival_mod  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop" / "phase3"

for d in (EXPORT_DIR, ICON_DIR, QA_DIR, BLEND_DIR):
    d.mkdir(parents=True, exist_ok=True)

PROP_LIGHTS = [
    ("Studio_Key_Light", Vector((3.8, -4.4, 4.6)), 680.0, 2.8),
    ("Studio_Fill_Light", Vector((-3.6, -3.2, 2.8)), 340.0, 3.6),
    ("Studio_Rim_Light", Vector((-2.6, 4.2, 4.0)), 440.0, 3.0),
]

MONUMENT_LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -9.2, 8.8)), 2800.0, 6.0),
    ("Studio_Fill_Light", Vector((-8.2, -6.4, 5.4)), 1250.0, 7.0),
    ("Studio_Rim_Light", Vector((-5.8, 8.6, 8.2)), 1650.0, 5.5),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    return export_col, mats


def _part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.006,
    smooth: bool = True,
    sharp_angle_deg: float = 42.0,
    rot_deg: tuple[float, float, float] | None = None,
    pivot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    if rot_deg is not None and any(abs(a) > 1e-4 for a in rot_deg):
        rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        piv = Vector(pivot)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(piv) @ rm @ Matrix.Translation(-piv), verts=bm.verts)
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
    )


def _bm_flame_tongue(
    samples: list[tuple[tuple[float, float, float], float]],
    sides: int = 6,
) -> bmesh.types.BMesh:
    """Build a closed organically tapered flame tongue along [(pos, radius), ...]."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    n = len(samples)
    for idx, (pos, rad) in enumerate(samples[:-1]):
        p = Vector(pos)
        if idx == 0:
            tan = (Vector(samples[1][0]) - p).normalized()
        else:
            tan = (Vector(samples[idx + 1][0]) - Vector(samples[idx - 1][0])).normalized()
        up_h = Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        right = tan.cross(up_h).normalized()
        fwd = right.cross(tan).normalized()
        ring = []
        for s in range(sides):
            th = 2.0 * math.pi * s / float(sides)
            ring.append(bm.verts.new(p + right * (rad * math.cos(th)) + fwd * (rad * math.sin(th))))
        rings.append(ring)
    tip = bm.verts.new(Vector(samples[-1][0]))
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    last = rings[-1]
    for s in range(sides):
        sn = (s + 1) % sides
        bm.faces.new((last[s], last[sn], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_torch_flame_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
) -> list[bpy.types.Object]:
    ember = mats["M_FF_EmberGlow"]
    gold = mats["MI_FF_SunGoldGlow"]
    ox, oy, oz = offset

    def s_pts(pts: list[tuple[tuple[float, float, float], float]]) -> list[tuple[tuple[float, float, float], float]]:
        return [((ox + p[0] * scale, oy + p[1] * scale, oz + p[2] * scale), r * scale) for p, r in pts]

    parts: list[bpy.types.Object] = []
    # Main swirling outer ember flame tongue
    parts.append(
        _part(
            "Flame_MainOuter",
            _bm_flame_tongue(
                s_pts([
                    ((0.0, 0.0, 0.0), 0.048),
                    ((0.012, -0.008, 0.075), 0.078),
                    ((-0.010, 0.012, 0.165), 0.056),
                    ((0.016, -0.005, 0.245), 0.026),
                    ((0.004, 0.008, 0.305), 0.0),
                ]),
                sides=7,
            ),
            ember,
            col,
            bevel=0.0,
            sharp_angle_deg=65.0,
        )
    )
    # Bright sun-gold inner heat core
    parts.append(
        _part(
            "Flame_HotCore",
            _bm_flame_tongue(
                s_pts([
                    ((0.0, 0.0, 0.005), 0.032),
                    ((0.006, 0.004, 0.068), 0.052),
                    ((-0.004, 0.008, 0.145), 0.030),
                    ((0.004, 0.0, 0.210), 0.0),
                ]),
                sides=6,
            ),
            gold,
            col,
            bevel=0.0,
            sharp_angle_deg=65.0,
        )
    )
    # Asymmetric licking side wisps for dynamic silhouette from any viewing angle
    wisp_specs = [
        (0, [((0.032, 0.015, 0.015), 0.024), ((0.062, 0.025, 0.088), 0.032), ((0.046, 0.018, 0.168), 0.016), ((0.058, 0.022, 0.218), 0.0)]),
        (1, [((-0.028, -0.020, 0.020), 0.022), ((-0.055, -0.032, 0.095), 0.029), ((-0.038, -0.022, 0.172), 0.014), ((-0.048, -0.028, 0.222), 0.0)]),
    ]
    for widx, pts in wisp_specs:
        parts.append(
            _part(
                f"Flame_Wisp_{widx}",
                _bm_flame_tongue(s_pts(pts), sides=5),
                ember,
                col,
                bevel=0.0,
                sharp_angle_deg=65.0,
            )
        )
    return parts


def _export_with_optional_preview(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    fbx_out: Path,
    icon_base: str | None = None,
    max_tris: int = 5000,
    cam_lens: float = 48.0,
    texels_per_meter: float = 1.5,
    preview_fn=None,
) -> None:
    tri_est = sum(sum(len(poly.vertices) - 2 for poly in o.data.polygons) for o in parts)
    print(f"[{mesh_name}] Pre-export tris={tri_est} (budget <= {max_tris})")
    if tri_est > max_tris:
        raise RuntimeError(f"{mesh_name} tri estimate {tri_est} exceeds {max_tris}!")

    blend_out = BLEND_DIR / f"{mesh_name}.blend"
    icon_256 = (ICON_DIR / f"{icon_base}_256.png") if icon_base else None
    icon_512 = (ICON_DIR / f"{icon_base}_512.png") if icon_base else None
    qa_out = QA_DIR / f"QA_{mesh_name}.png" if icon_base or preview_fn is None else None

    if preview_fn is None:
        mp.finalize_and_export_hero(
            mesh_name=mesh_name,
            parts=parts,
            ucx_boxes=ucx_boxes,
            export_col=col,
            mat_ucx=mat_ucx,
            cam_loc=cam_loc,
            target=target,
            lights=lights,
            blend_out=blend_out,
            fbx_out=fbx_out,
            icon_256=icon_256,
            icon_512=icon_512,
            cam_lens=cam_lens,
            texels_per_meter=texels_per_meter,
            qa_out=qa_out,
        )
        return

    # Export clean FBX without the dynamic runtime flame, then append preview flame for icon & QA sheet
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mat_ucx,
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=blend_out,
        fbx_out=fbx_out,
        icon_256=None,
        icon_512=None,
        cam_lens=cam_lens,
        texels_per_meter=texels_per_meter,
        qa_out=None,
    )
    bpy.ops.wm.open_mainfile(filepath=str(blend_out))
    pcol = toolkit._get_or_create_collection("Export_Model")
    pmats = mp.ensure_t4_materials()
    preview_parts = preview_fn(pmats, pcol)
    if preview_parts:
        hero = bpy.data.objects.get(mesh_name)
        if hero is not None:
            bpy.ops.object.select_all(action="DESELECT")
            hero.select_set(True)
            for p in preview_parts:
                p.select_set(True)
            bpy.context.view_layer.objects.active = hero
            bpy.ops.object.join()
            bpy.context.active_object.hide_render = False
    with tempfile.NamedTemporaryFile(suffix="_preview.blend", delete=False) as tf:
        preview_blend = Path(tf.name)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(preview_blend))
        if icon_256 is not None and icon_512 is not None:
            toolkit.cmd_render_icon(preview_blend, icon_256, icon_512)
        mp.render_qa_sheet(preview_blend, QA_DIR / f"QA_{mesh_name}.png", cam_loc, target, cam_lens=cam_lens)
    finally:
        if preview_blend.exists():
            preview_blend.unlink()


# ---------------------------------------------------------------------------
# 1. SM_FF_TorchFlame
# ---------------------------------------------------------------------------

def build_torch_flame() -> None:
    col, mats = _setup_scene()
    parts = _make_torch_flame_parts(mats, col, offset=(0.0, 0.0, 0.0), scale=1.0)
    _export_with_optional_preview(
        "SM_FF_TorchFlame",
        parts,
        [],
        col,
        mats["M_FF_EmberGlow"],
        cam_loc=Vector((0.55, -0.60, 0.30)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_TorchFlame.fbx",
        icon_base=None,
        max_tris=400,
        cam_lens=48.0,
        texels_per_meter=2.0,
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_WallTorch (Wall attachment axis: +X outward from X=0 wall!)
# ---------------------------------------------------------------------------

def build_wall_torch() -> None:
    col, mats = _setup_scene()
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    brass = mats["M_FF_Brass"]
    basalt = mats["M_FF_DarkBasalt"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Forged-iron wall escutcheon plate flush at X = 0.00..0.045
    parts.append(_part("WT_WallPlate", mp.bm_box((0.022, 0.0, -0.04), (0.044, 0.22, 0.56)), iron, col, 0.005))
    parts.append(_part("WT_PlateCrest", mp.bm_cylinder((0.024, 0.0, 0.26), 0.11, 0.042, 8, "X"), iron, col, 0.004))
    parts.append(_part("WT_PlateBoss", mp.bm_cylinder((0.048, 0.0, 0.25), 0.045, 0.026, 8, "X"), brass, col, 0.003))
    for sz in (-0.25, 0.17):
        for sy in (-0.065, 0.065):
            parts.append(_part(f"WT_Rivet_{sy}_{sz}", mp.bm_cylinder((0.046, sy, sz), 0.014, 0.018, 6, "X"), brass, col, 0.002))

    # Projecting upper & lower wall bracket straps gripping the angled torch sleeve (+X outward)
    parts.append(_part("WT_UpperArm", mp.bm_beam((0.036, 0.0, 0.07), (0.28, 0.0, 0.07), 0.044, 0.034), iron, col, 0.004))
    parts.append(_part("WT_LowerBrace", mp.bm_beam((0.036, 0.0, -0.22), (0.23, 0.0, -0.02), 0.038, 0.030), iron, col, 0.004))
    parts.append(_part("WT_SocketCollar", mp.bm_cylinder((0.26, 0.0, 0.06), 0.056, 0.11, 10, "Z", radius2=0.064), brass, col, 0.003, rot_deg=(0.0, 26.0, 0.0), pivot=(0.26, 0.0, 0.06)))

    # Angled charred-oak torch shaft passing from bottom tail @(0.15, 0, -0.17) cleanly up into the upright iron fire cup
    parts.append(_part("WT_OakShaft", mp.bm_beam((0.155, 0.0, -0.175), (0.378, 0.0, 0.210), 0.062, 0.062), oak, col, 0.004))
    parts.append(_part("WT_ShaftPommel", mp.bm_cylinder((0.145, 0.0, -0.195), 0.045, 0.048, 8, "Z", radius2=0.025), iron, col, 0.003, rot_deg=(0.0, 26.0, 0.0), pivot=(0.145, 0.0, -0.195)))

    # Flared forged-iron brazier cup & glowing coal bed centered cleanly at FlamePos=(0.38, 0.0, 0.24)
    fx, fy, fz = 0.38, 0.0, 0.24
    parts.append(_part("WT_CupBowl", mp.bm_cylinder((fx, fy, fz - 0.045), 0.065, 0.12, 10, "Z", radius2=0.115), iron, col, 0.004))
    parts.append(_part("WT_CupRim", mp.bm_tube_ring((fx, fy, fz + 0.025), 0.128, 0.095, 0.028, 12, "Z"), brass, col, 0.003))
    parts.append(_part("WT_CupCageRing", mp.bm_tube_ring((fx, fy, fz + 0.11), 0.122, 0.100, 0.020, 12, "Z"), iron, col, 0.002))
    for k in range(4):
        th = (k + 0.5) * (math.pi * 0.5)
        rx0, ry0 = fx + 0.112 * math.cos(th), fy + 0.112 * math.sin(th)
        parts.append(_part(f"WT_CageBar_{k}", mp.bm_beam((rx0, ry0, fz + 0.01), (rx0, ry0, fz + 0.12), 0.016, 0.016), iron, col, 0.002))

    parts.append(_part("WT_CharcoalMound", mp.bm_cylinder((fx, fy, fz - 0.005), 0.090, 0.055, 8, "Z", radius2=0.062), basalt, col, 0.004))
    parts.append(_part("WT_CoalEmbers", mp.bm_cylinder((fx, fy, fz + 0.012), 0.072, 0.032, 8, "Z", radius2=0.048), ember, col, 0.0))

    _export_with_optional_preview(
        "SM_FF_WallTorch",
        parts,
        [("UCX_SM_FF_WallTorch_01", (0.24, 0.0, 0.04), (0.48, 0.28, 0.72))],
        col,
        iron,
        cam_loc=Vector((1.12, -1.05, 0.62)),
        target=Vector((0.24, 0.0, 0.14)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_WallTorch.fbx",
        icon_base="T_Icon_WallTorch",
        max_tris=3500,
        cam_lens=46.0,
        texels_per_meter=1.5,
        preview_fn=lambda pmats, pcol: _make_torch_flame_parts(pmats, pcol, offset=(0.38, 0.0, 0.24), scale=1.05),
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_StandingBrazier
# ---------------------------------------------------------------------------

def build_standing_brazier() -> None:
    col, mats = _setup_scene()
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    # Stepped octagonal stone pedestal plinth (Z = 0.00 .. 0.34)
    parts.append(_part("SB_PlinthBot", mp.bm_cylinder((0.0, 0.0, 0.09), 0.50, 0.18, 8, "Z", radius2=0.45), stone, col, 0.010))
    parts.append(_part("SB_PlinthTop", mp.bm_cylinder((0.0, 0.0, 0.26), 0.42, 0.16, 8, "Z", radius2=0.35), basalt, col, 0.008))
    parts.append(_part("SB_CenterStem", mp.bm_cylinder((0.0, 0.0, 0.68), 0.14, 0.74, 10, "Z", radius2=0.11), iron, col, 0.005))
    parts.append(_part("SB_StemCollar", mp.bm_tube_ring((0.0, 0.0, 0.66), 0.19, 0.12, 0.09, 10, "Z"), brass, col, 0.004))

    # 3 Forged wrought-iron tripod buttress legs with flared lion-paw feet & scroll braces
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0) + math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(_part(f"SB_LegBase_{k}", mp.bm_beam((0.36 * ca, 0.36 * sa, 0.34), (0.28 * ca, 0.28 * sa, 0.88), 0.075, 0.085), iron, col, 0.005))
        parts.append(_part(f"SB_LegUpper_{k}", mp.bm_beam((0.28 * ca, 0.28 * sa, 0.88), (0.43 * ca, 0.43 * sa, 1.24), 0.072, 0.082), iron, col, 0.005))
        parts.append(_part(f"SB_LegStrut_{k}", mp.bm_beam((0.12 * ca, 0.12 * sa, 0.66), (0.31 * ca, 0.31 * sa, 0.94), 0.048, 0.048), brass, col, 0.003))
        parts.append(_part(f"SB_FootShoe_{k}", mp.bm_cylinder((0.36 * ca, 0.36 * sa, 0.36), 0.085, 0.08, 8, "Z"), brass, col, 0.004))

    # Flared riveted wrought-iron fire bowl (Z = 1.04 .. 1.40) + proud side pull rings
    parts.append(_part("SB_BowlUnder", mp.bm_cylinder((0.0, 0.0, 1.12), 0.18, 0.18, 12, "Z", radius2=0.38), iron, col, 0.006))
    parts.append(_part("SB_BowlBody", mp.bm_cylinder((0.0, 0.0, 1.28), 0.38, 0.22, 12, "Z", radius2=0.49), iron, col, 0.006))
    parts.append(_part("SB_BowlBrassBand", mp.bm_tube_ring((0.0, 0.0, 1.27), 0.46, 0.40, 0.055, 16, "Z"), brass, col, 0.004))
    parts.append(_part("SB_BowlLip", mp.bm_tube_ring((0.0, 0.0, 1.39), 0.51, 0.41, 0.055, 16, "Z"), iron, col, 0.005))

    for sy in (-1.0, 1.0):
        parts.append(_part(f"SB_HandleMount_{sy}", mp.bm_box((0.0, sy * 0.48, 1.27), (0.10, 0.08, 0.09)), brass, col, 0.004))
        parts.append(_part(f"SB_HandleRing_{sy}", mp.bm_tube_ring((0.0, sy * 0.525, 1.20), 0.095, 0.068, 0.032, 12, "Y"), iron, col, 0.003))

    # Heaped glowing coal bed (ember core proud cleanly above charcoal base)
    parts.append(_part("SB_CoalBase", mp.bm_cylinder((0.0, 0.0, 1.33), 0.41, 0.10, 12, "Z", radius2=0.32), basalt, col, 0.006))
    parts.append(_part("SB_CoalEmbers", mp.bm_cylinder((0.0, 0.0, 1.365), 0.34, 0.065, 10, "Z", radius2=0.22), ember, col, 0.0))

    mp.center_xy_and_ground_z0(parts)
    _export_with_optional_preview(
        "SM_FF_StandingBrazier",
        parts,
        [("UCX_SM_FF_StandingBrazier_01", (0.0, 0.0, 0.72), (0.98, 0.98, 1.44))],
        col,
        iron,
        cam_loc=Vector((2.15, -2.35, 2.05)),
        target=Vector((0.0, 0.0, 0.96)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_StandingBrazier.fbx",
        icon_base="T_Icon_StandingBrazier",
        max_tris=4500,
        cam_lens=46.0,
        texels_per_meter=1.0,
        preview_fn=lambda pmats, pcol: _make_torch_flame_parts(pmats, pcol, offset=(0.0, 0.0, 1.36), scale=2.1),
    )


# ---------------------------------------------------------------------------
# 4. SM_FF_ArrivalVessel_Monument (<= 12,000 tris)
# ---------------------------------------------------------------------------

def build_arrival_vessel_monument() -> None:
    col, mats = _setup_scene()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    brass = mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    planks = mats["M_FF_TimberPlanks"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    # Octagonal stepped stone & brick memorial plinth (Z = 0.00 .. 0.62 m)
    parts.append(_part("AVM_PlinthLower", mp.bm_cylinder((0.0, 0.0, 0.16), 2.38, 0.32, 8, "Z", radius2=2.24), brick, col, 0.018))
    parts.append(_part("AVM_PlinthUpper", mp.bm_cylinder((0.0, 0.0, 0.44), 2.20, 0.28, 8, "Z", radius2=2.04), stone, col, 0.016))
    parts.append(_part("AVM_PlinthBrassRim", mp.bm_tube_ring((0.0, 0.0, 0.56), 2.08, 1.88, 0.08, 8, "Z"), brass, col, 0.006))

    # Front stepped boarding stairs (-Y side) ascending from courtyard ground onto vessel threshold
    parts.append(_part("AVM_FrontStep1", mp.bm_box((0.0, -2.38, 0.11), (1.36, 0.46, 0.22)), stone, col, 0.012))
    parts.append(_part("AVM_FrontStep2", mp.bm_box((0.0, -2.14, 0.30), (1.22, 0.44, 0.26)), stone, col, 0.012))
    # Front commemorative brass plaque on pedestal (-Y face)
    parts.append(_part("AVM_PlaqueFrame", mp.bm_box((0.0, -2.18, 0.46), (0.86, 0.10, 0.30)), iron, col, 0.008))
    parts.append(_part("AVM_PlaqueFace", mp.bm_box((0.0, -2.215, 0.46), (0.74, 0.05, 0.20)), gold, col, 0.004))

    # 4 Corner memorial bollards with brass finials around plinth diagonals (between pylon legs)
    for k in range(4):
        ang = k * (math.pi * 0.5)
        bx, by = 2.04 * math.cos(ang), 2.04 * math.sin(ang)
        if k == 3:  # -Y front: pair left & right of stairs instead of blocking stairway
            continue
        parts.append(_part(f"AVM_Bollard_{k}", mp.bm_cylinder((bx, by, 0.72), 0.12, 0.42, 8, "Z", radius2=0.095), iron, col, 0.005))
        parts.append(_part(f"AVM_BollardCap_{k}", mp.bm_cylinder((bx, by, 0.96), 0.11, 0.12, 8, "Z", radius2=0.04), brass, col, 0.004))
    for sx in (-0.98, 0.98):
        parts.append(_part(f"AVM_StairBollard_{sx}", mp.bm_cylinder((sx, -2.06, 0.72), 0.11, 0.42, 8, "Z", radius2=0.09), iron, col, 0.005))
        parts.append(_part(f"AVM_StairBollardCap_{sx}", mp.bm_cylinder((sx, -2.06, 0.96), 0.10, 0.11, 8, "Z", radius2=0.04), brass, col, 0.004))

    # Build Arrival Vessel body + door + seat (reusing our existing crafted tier00 geometry!)
    v_parts = (
        arrival_mod._make_body_parts(mats, col)
        + arrival_mod._make_door_parts(mats, col)
        + arrival_mod._make_seat_parts(mats, col)
    )

    # Shift vessel so HULL_CX/HULL_CY sits centered at (0,0) and PylonShoe bottoms (+0.32m above plinth) sit squarely on stone deck!
    # Also prune buried underground heat tip/cone/keels & hidden interior micro-coils so total tris <= 12,000 with zero below-ground geo.
    prune_prefixes = ("AV_HeatTip", "AV_HeatConeLow", "AV_KeelRib_", "AV_CabinDial_", "AV_CabinRunePip_")
    shift_m = Matrix.Translation(Vector((-arrival_mod.HULL_CX, -arrival_mod.HULL_CY, 0.66)))
    kept_vessel: list[bpy.types.Object] = []
    for o in v_parts:
        if o.name.startswith(prune_prefixes):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.data.transform(shift_m)
        kept_vessel.append(o)

    # Central stone cradling pedestal ring bridging Z = 0.50 .. 0.88 cleanly around the underside of AV_HeatConeUpper
    parts.append(_part("AVM_VesselCradle", mp.bm_cylinder((0.0, 0.0, 0.68), 1.38, 0.36, 12, "Z", radius2=1.18), planks, col, 0.010))
    parts.extend(kept_vessel)

    # Ensure strictly grounded Z=0 and centered XY
    mp.center_xy_and_ground_z0(parts)

    # Check tri budget cleanly
    tri_total = sum(sum(len(poly.vertices) - 2 for poly in o.data.polygons) for o in parts)
    print(f"[SM_FF_ArrivalVessel_Monument] assembled tris={tri_total}")

    _export_with_optional_preview(
        "SM_FF_ArrivalVessel_Monument",
        parts,
        [
            ("UCX_SM_FF_ArrivalVessel_Monument_01", (0.0, 0.0, 0.30), (4.65, 4.65, 0.60)),
            ("UCX_SM_FF_ArrivalVessel_Monument_02", (0.0, 0.0, 2.45), (3.45, 3.45, 3.70)),
        ],
        col,
        iron,
        cam_loc=Vector((7.8, -8.2, 4.6)),
        target=Vector((0.0, 0.0, 2.25)),
        lights=MONUMENT_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_ArrivalVessel_Monument.fbx",
        icon_base="T_Icon_ArrivalVesselMonument",
        max_tris=12000,
        cam_lens=44.0,
        texels_per_meter=0.45,
    )


# ---------------------------------------------------------------------------
# 5. SM_FF_Prop_HayBale
# ---------------------------------------------------------------------------

def build_prop_hay_bale() -> None:
    col, mats = _setup_scene()
    straw = mats["M_FF_ThatchedStraw"]
    gold_straw = mats["M_FF_GoldenStraw"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # Low slatted oak farm pallet (Z = 0.00 .. 0.14)
    for sx in (-0.72, 0.0, 0.72):
        parts.append(_part(f"HB_Runner_{sx}", mp.bm_box((sx, 0.0, 0.045), (0.12, 1.34, 0.09)), oak, col, 0.006))
    for k in range(5):
        py = -0.54 + k * 0.27
        parts.append(_part(f"HB_Slat_{k}", mp.bm_box((0.0, py, 0.115), (1.76, 0.18, 0.045)), oak, col, 0.005))

    def add_bale(idx: int, center: tuple[float, float, float], rot_z: float) -> None:
        cx, cy, cz = center
        bw, bd, bh = 0.78, 1.18, 0.56
        # Slightly pillowed chamfered straw bale core + crisp golden straw ends + twin leather twine bindings
        parts.append(_part(f"HB_Body_{idx}", mp.bm_box((cx, cy, cz), (bw, bd, bh)), straw, col, 0.042, rot_deg=(0.0, 0.0, rot_z), pivot=center))
        for sy in (-0.585, 0.585):
            parts.append(_part(f"HB_End_{idx}_{sy}", mp.bm_box((cx, cy + sy, cz), (bw - 0.09, 0.03, bh - 0.09)), gold_straw, col, 0.012, rot_deg=(0.0, 0.0, rot_z), pivot=center))
        for ty in (-0.28, 0.28):
            parts.append(_part(f"HB_Twine_{idx}_{ty}", mp.bm_box((cx, cy + ty, cz), (bw + 0.025, 0.045, bh + 0.025)), leather, col, 0.004, rot_deg=(0.0, 0.0, rot_z), pivot=center))

    add_bale(0, (-0.43, 0.0, 0.42), 2.5)
    add_bale(1, (+0.43, -0.02, 0.42), -3.5)
    add_bale(2, (+0.02, 0.04, 0.99), 8.5)

    mp.center_xy_and_ground_z0(parts)
    _export_with_optional_preview(
        "SM_FF_Prop_HayBale",
        parts,
        [("UCX_SM_FF_Prop_HayBale_01", (0.0, 0.0, 0.64), (1.78, 1.36, 1.28))],
        col,
        iron,
        cam_loc=Vector((2.85, -3.25, 2.15)),
        target=Vector((0.0, 0.0, 0.62)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_Prop_HayBale.fbx",
        icon_base="T_Icon_Prop_HayBale",
        max_tris=3500,
        cam_lens=46.0,
        texels_per_meter=0.9,
    )


# ---------------------------------------------------------------------------
# 6. SM_FF_Prop_OakKegs
# ---------------------------------------------------------------------------

def _add_barrel(
    parts: list[bpy.types.Object],
    tag: str,
    center: tuple[float, float, float],
    axis: str,
    radius_mid: float,
    radius_end: float,
    length: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    add_spigot: bool = False,
) -> None:
    mahogany = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    cx, cy, cz = center
    hl = length * 0.5
    seg_h = length * 0.50

    if axis == "Y":
        # 2-halves bulged stave profile (lower half + upper half) for authentic curved barrel belly!
        parts.append(_part(f"{tag}_BodyA", mp.bm_cylinder((cx, cy - seg_h * 0.5, cz), radius_end, seg_h, 12, "Y", radius2=radius_mid), mahogany, col, 0.0))
        parts.append(_part(f"{tag}_BodyB", mp.bm_cylinder((cx, cy + seg_h * 0.5, cz), radius_mid, seg_h, 12, "Y", radius2=radius_end), mahogany, col, 0.0))
        parts.append(_part(f"{tag}_HeadF", mp.bm_cylinder((cx, cy - hl + 0.02, cz), radius_end * 0.88, 0.03, 12, "Y"), oak, col, 0.0))
        parts.append(_part(f"{tag}_HeadB", mp.bm_cylinder((cx, cy + hl - 0.02, cz), radius_end * 0.88, 0.03, 12, "Y"), oak, col, 0.0))
        for fy, rr in ((-hl * 0.84, radius_end + 0.012), (-hl * 0.34, radius_mid * 0.965), (hl * 0.34, radius_mid * 0.965), (hl * 0.84, radius_end + 0.012)):
            parts.append(_part(f"{tag}_Hoop_{fy:.2f}", mp.bm_tube_ring((cx, cy + fy, cz), rr + 0.012, rr - 0.012, 0.045, 12, "Y"), iron, col, 0.0))
        if add_spigot:
            parts.append(_part(f"{tag}_BungRim", mp.bm_cylinder((cx, cy - hl - 0.005, cz - radius_end * 0.36), 0.034, 0.035, 8, "Y"), brass, col, 0.0))
            parts.append(_part(f"{tag}_Spigot", mp.bm_cylinder((cx, cy - hl - 0.055, cz - radius_end * 0.36), 0.018, 0.085, 8, "Y"), brass, col, 0.0))
            parts.append(_part(f"{tag}_Nozzle", mp.bm_cylinder((cx, cy - hl - 0.090, cz - radius_end * 0.36 - 0.024), 0.014, 0.052, 8, "Z"), brass, col, 0.0))
    else:  # Upright "Z" keg
        parts.append(_part(f"{tag}_BodyA", mp.bm_cylinder((cx, cy, cz - seg_h * 0.5), radius_end, seg_h, 12, "Z", radius2=radius_mid), mahogany, col, 0.0))
        parts.append(_part(f"{tag}_BodyB", mp.bm_cylinder((cx, cy, cz + seg_h * 0.5), radius_mid, seg_h, 12, "Z", radius2=radius_end), mahogany, col, 0.0))
        parts.append(_part(f"{tag}_HeadT", mp.bm_cylinder((cx, cy, cz + hl - 0.02), radius_end * 0.88, 0.03, 12, "Z"), oak, col, 0.0))
        for fz, rr in ((-hl * 0.84, radius_end + 0.012), (-hl * 0.32, radius_mid * 0.965), (hl * 0.32, radius_mid * 0.965), (hl * 0.84, radius_end + 0.012)):
            parts.append(_part(f"{tag}_Hoop_{fz:.2f}", mp.bm_tube_ring((cx, cy, cz + fz), rr + 0.012, rr - 0.012, 0.045, 12, "Z"), iron, col, 0.0))


def build_prop_oak_kegs() -> None:
    col, mats = _setup_scene()
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    # Heavy oak timber stillage sleepers & notched chocks (Z = 0.00 .. 0.24)
    for py in (-0.34, 0.34):
        parts.append(_part(f"Keg_Beam_{py}", mp.bm_box((-0.24, py, 0.09), (1.38, 0.16, 0.18)), oak, col, 0.008))
        for sx in (-0.72, -0.32, -0.10, 0.30):
            parts.append(_part(f"Keg_Chock_{py}_{sx}", mp.bm_box((sx, py, 0.21), (0.14, 0.14, 0.12)), oak, col, 0.005))

    # Two lower horizontal oak/mahogany casks on stillage + one upper cradled cask + one upright side keg
    _add_barrel(parts, "KegLowL", (-0.52, 0.0, 0.52), "Y", 0.34, 0.28, 0.92, mats, col, add_spigot=True)
    _add_barrel(parts, "KegLowR", (+0.16, 0.0, 0.52), "Y", 0.34, 0.28, 0.92, mats, col, add_spigot=True)
    # Mid timber saddle chocks between lower casks supporting top cask
    for py in (-0.28, 0.28):
        parts.append(_part(f"Keg_TopSaddle_{py}", mp.bm_box((-0.18, py, 0.78), (0.58, 0.12, 0.12)), oak, col, 0.005))
    _add_barrel(parts, "KegTop", (-0.18, 0.0, 1.12), "Y", 0.32, 0.26, 0.88, mats, col, add_spigot=True)
    _add_barrel(parts, "KegStand", (+0.78, -0.14, 0.42), "Z", 0.27, 0.22, 0.84, mats, col, add_spigot=False)

    mp.center_xy_and_ground_z0(parts)
    _export_with_optional_preview(
        "SM_FF_Prop_OakKegs",
        parts,
        [("UCX_SM_FF_Prop_OakKegs_01", (0.0, 0.0, 0.72), (1.96, 1.05, 1.44))],
        col,
        iron,
        cam_loc=Vector((2.75, -3.35, 2.15)),
        target=Vector((0.0, 0.0, 0.68)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_Prop_OakKegs.fbx",
        icon_base="T_Icon_Prop_OakKegs",
        max_tris=4200,
        cam_lens=46.0,
        texels_per_meter=0.9,
    )


# ---------------------------------------------------------------------------
# 7. SM_FF_Prop_GuildBanner
# ---------------------------------------------------------------------------

def build_prop_guild_banner() -> None:
    col, mats = _setup_scene()
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    canvas = mats["M_FF_SailCanvas"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Stepped octagonal dressed-stone & wrought-iron pole base (Z = 0.00 .. 0.48)
    parts.append(_part("GB_PlinthLow", mp.bm_cylinder((0.0, 0.0, 0.10), 0.46, 0.20, 8, "Z", radius2=0.40), stone, col, 0.010))
    parts.append(_part("GB_PlinthSocket", mp.bm_cylinder((0.0, 0.0, 0.30), 0.26, 0.22, 8, "Z", radius2=0.14), iron, col, 0.006))
    parts.append(_part("GB_BaseRing", mp.bm_tube_ring((0.0, 0.0, 0.42), 0.16, 0.09, 0.06, 10, "Z"), brass, col, 0.003))

    # Tall wrought-iron standard pole (Z = 0.40 .. 3.72 m) with brass collar & spear finial
    parts.append(_part("GB_MainPole", mp.bm_cylinder((0.0, 0.0, 1.98), 0.055, 3.22, 10, "Z", radius2=0.042), iron, col, 0.003))
    parts.append(_part("GB_CrossBar", mp.bm_cylinder((0.0, 0.0, 3.36), 0.032, 1.24, 8, "Y"), brass, col, 0.002))
    for sy in (-0.64, 0.64):
        parts.append(_part(f"GB_CrossAcorn_{sy}", mp.bm_cylinder((0.0, sy, 3.36), 0.048, 0.09, 8, "Y", radius2=0.015), gold, col, 0.002))
    parts.append(_part("GB_SpearCollar", mp.bm_cylinder((0.0, 0.0, 3.60), 0.068, 0.10, 8, "Z"), brass, col, 0.003))
    parts.append(_part("GB_SpearBlade", mp.bm_cylinder((0.0, 0.0, 3.78), 0.062, 0.28, 4, "Z", radius2=0.005), gold, col, 0.002))

    # Hanging quilted guild banner cloth centered around bx with gentle organic billow & swallowtail cleft
    bx = 0.085
    z_rows = [3.34, 2.86, 2.38, 1.90, 1.44]
    y_cols = [-0.50, -0.25, 0.0, 0.25, 0.50]
    bm = bmesh.new()
    verts_f: list[list[bmesh.types.BMVert]] = []
    verts_b: list[list[bmesh.types.BMVert]] = []
    half_t = 0.012
    edge_x: list[float] = []
    for r, zv in enumerate(z_rows):
        row_f, row_b = [], []
        wave = 0.018 * math.sin(r * 1.15)
        edge_x.append(bx + wave + 0.008 * math.cos(y_cols[0] * 1.8))
        for c, yv in enumerate(y_cols):
            sag = 0.008 * math.cos(c * 0.9)
            xf = bx + wave + sag
            row_f.append(bm.verts.new((xf + half_t, yv, zv)))
            row_b.append(bm.verts.new((xf - half_t, yv, zv)))
        verts_f.append(row_f)
        verts_b.append(row_b)
    # Swallowtail twin lower tips at Y=-0.46 and Y=+0.46 descending to Z=1.06 while center notches at 1.44
    tip_l_f = bm.verts.new((bx + 0.010 + half_t, -0.46, 1.06))
    tip_l_b = bm.verts.new((bx + 0.010 - half_t, -0.46, 1.06))
    tip_r_f = bm.verts.new((bx + 0.010 + half_t, +0.46, 1.06))
    tip_r_b = bm.verts.new((bx + 0.010 - half_t, +0.46, 1.06))

    for r in range(len(z_rows) - 1):
        for c in range(len(y_cols) - 1):
            bm.faces.new((verts_f[r][c], verts_f[r][c + 1], verts_f[r + 1][c + 1], verts_f[r + 1][c]))
            bm.faces.new((verts_b[r + 1][c], verts_b[r + 1][c + 1], verts_b[r][c + 1], verts_b[r][c]))
    # Lower swallowtail left/right pendants
    bm.faces.new((verts_f[-1][0], verts_f[-1][2], tip_l_f))
    bm.faces.new((tip_l_b, verts_b[-1][2], verts_b[-1][0]))
    bm.faces.new((verts_f[-1][2], verts_f[-1][4], tip_r_f))
    bm.faces.new((tip_r_b, verts_b[-1][4], verts_b[-1][2]))
    # Side edges
    for r in range(len(z_rows) - 1):
        bm.faces.new((verts_b[r][0], verts_f[r][0], verts_f[r + 1][0], verts_b[r + 1][0]))
        bm.faces.new((verts_f[r][-1], verts_b[r][-1], verts_b[r + 1][-1], verts_f[r + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(_part("GB_ClothBody", bm, canvas, col, bevel=0.0, sharp_angle_deg=60.0))

    # Contoured heraldic leather border trim following banner wave + proud two-sided Sun-Gold guild diamond emblem
    for r in range(len(z_rows) - 1):
        for ty in (-0.495, 0.495):
            parts.append(_part(f"GB_ClothTrim_{r}_{ty}", mp.bm_beam((edge_x[r], ty, z_rows[r]), (edge_x[r + 1], ty, z_rows[r + 1]), 0.044, 0.052), leather, col, 0.003))
    crest_xc = bx + 0.024
    parts.append(_part("GB_CrestDiamond", mp.bm_box((crest_xc, 0.0, 2.54), (0.072, 0.34, 0.34), rot_deg=(45.0, 0.0, 0.0)), gold, col, 0.005))
    parts.append(_part("GB_CrestInner", mp.bm_box((crest_xc, 0.0, 2.54), (0.088, 0.18, 0.18), rot_deg=(45.0, 0.0, 0.0)), leather, col, 0.004))

    mp.center_xy_and_ground_z0(parts)
    _export_with_optional_preview(
        "SM_FF_Prop_GuildBanner",
        parts,
        [("UCX_SM_FF_Prop_GuildBanner_01", (0.0, 0.0, 1.92), (0.92, 1.32, 3.84))],
        col,
        iron,
        cam_loc=Vector((3.85, -3.55, 2.85)),
        target=Vector((0.0, 0.0, 1.90)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_Prop_GuildBanner.fbx",
        icon_base="T_Icon_Prop_GuildBanner",
        max_tris=3500,
        cam_lens=46.0,
        texels_per_meter=0.7,
    )


# ---------------------------------------------------------------------------
# 8. SM_FF_Prop_CrateStack
# ---------------------------------------------------------------------------

def build_prop_crate_stack() -> None:
    col, mats = _setup_scene()
    planks = mats["M_FF_TimberPlanks"]
    oak = mats["M_FF_WarmOak"]
    mahogany = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    canvas = mats["M_FF_SailCanvas"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    def add_framed_crate(tag: str, center: tuple[float, float, float], size: float, rot_z: float) -> None:
        cx, cy, cz = center
        hs = size * 0.5
        ft = 0.068
        parts.append(_part(f"{tag}_Core", mp.bm_box(center, (size * 0.90, size * 0.90, size * 0.90)), planks, col, 0.006, rot_deg=(0, 0, rot_z), pivot=center))
        # Edge frame posts
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(_part(f"{tag}_Post_{sx}_{sy}", mp.bm_box((cx + sx * (hs - ft * 0.5), cy + sy * (hs - ft * 0.5), cz), (ft, ft, size)), oak, col, 0.005, rot_deg=(0, 0, rot_z), pivot=center))
                parts.append(_part(f"{tag}_IronC_{sx}_{sy}", mp.bm_box((cx + sx * (hs - ft * 0.3), cy + sy * (hs - ft * 0.3), cz + hs - 0.045), (ft * 1.1, ft * 1.1, 0.09)), iron, col, 0.004, rot_deg=(0, 0, rot_z), pivot=center))
        for sz in (-1.0, 1.0):
            zpos = cz + sz * (hs - ft * 0.5)
            for sy in (-1.0, 1.0):
                parts.append(_part(f"{tag}_RailX_{sz}_{sy}", mp.bm_box((cx, cy + sy * (hs - ft * 0.5), zpos), (size - ft * 2.0, ft, ft)), oak, col, 0.004, rot_deg=(0, 0, rot_z), pivot=center))
            for sx in (-1.0, 1.0):
                parts.append(_part(f"{tag}_RailY_{sz}_{sx}", mp.bm_box((cx + sx * (hs - ft * 0.5), cy, zpos), (ft, size - ft * 2.0, ft)), oak, col, 0.004, rot_deg=(0, 0, rot_z), pivot=center))
        # Diagonal brace bars on all 4 vertical faces
        for sy in (-1.0, 1.0):
            parts.append(_part(f"{tag}_DiagY_{sy}", mp.bm_beam((cx - hs + ft, cy + sy * (hs - ft * 0.45), cz - hs + ft), (cx + hs - ft, cy + sy * (hs - ft * 0.45), cz + hs - ft), ft * 0.72, ft * 0.72), oak, col, 0.004, rot_deg=(0, 0, rot_z), pivot=center))
        for sx in (-1.0, 1.0):
            parts.append(_part(f"{tag}_DiagX_{sx}", mp.bm_beam((cx + sx * (hs - ft * 0.45), cy - hs + ft, cz - hs + ft), (cx + sx * (hs - ft * 0.45), cy + hs - ft, cz + hs - ft), ft * 0.72, ft * 0.72), oak, col, 0.004, rot_deg=(0, 0, rot_z), pivot=center))

    # Main heavy guild shipping crate + upper small mahogany strongbox + 2 leaning plump grain sacks
    add_framed_crate("CS_Big", (-0.28, 0.05, 0.48), 0.96, 4.0)
    add_framed_crate("CS_Med", (0.58, 0.24, 0.34), 0.68, -14.0)

    # Top mahogany & brass supply chest seated solidly on CS_Big (CS_Big top=0.96, chest half-height=0.17 -> center Z=1.10)
    tc = (-0.26, 0.06, 1.10)
    parts.append(_part("CS_ChestBody", mp.bm_box(tc, (0.64, 0.44, 0.34)), mahogany, col, 0.010, rot_deg=(0, 0, -18.0), pivot=tc))
    for sy in (-0.20, 0.20):
        parts.append(_part(f"CS_ChestBand_{sy}", mp.bm_box((tc[0], tc[1] + sy * 0.55, tc[2] + 0.01), (0.66, 0.045, 0.36)), iron, col, 0.003, rot_deg=(0, 0, -18.0), pivot=tc))
    parts.append(_part("CS_ChestClasp", mp.bm_box((tc[0] + 0.02, tc[1] - 0.225, tc[2] + 0.03), (0.09, 0.03, 0.12)), brass, col, 0.003, rot_deg=(0, 0, -18.0), pivot=tc))

    # 2 plump tied grain sacks leaning front-right (kept >= Z=0.0 so both shipping crates ground flush at Z=0.0!)
    for idx, (sc_pos, srot) in enumerate((
        ((0.46, -0.34, 0.28), (-14.0, 8.0, 22.0)),
        ((0.82, -0.26, 0.28), (42.0, 12.0, -35.0)),
    )):
        parts.append(_part(f"CS_SackBody_{idx}", mp.bm_cylinder(sc_pos, 0.22, 0.48, 10, "Z", radius2=0.14), canvas, col, 0.024, rot_deg=srot, pivot=sc_pos))
        parts.append(_part(f"CS_SackTie_{idx}", mp.bm_tube_ring((sc_pos[0], sc_pos[1], sc_pos[2] + 0.16), 0.12, 0.09, 0.035, 10, "Z"), leather, col, 0.003, rot_deg=srot, pivot=sc_pos))
        parts.append(_part(f"CS_SackNeck_{idx}", mp.bm_cylinder((sc_pos[0], sc_pos[1], sc_pos[2] + 0.24), 0.08, 0.10, 8, "Z", radius2=0.14), canvas, col, 0.010, rot_deg=srot, pivot=sc_pos))

    mp.center_xy_and_ground_z0(parts)
    _export_with_optional_preview(
        "SM_FF_Prop_CrateStack",
        parts,
        [("UCX_SM_FF_Prop_CrateStack_01", (0.0, 0.0, 0.68), (1.95, 1.38, 1.36))],
        col,
        iron,
        cam_loc=Vector((2.85, -3.25, 2.25)),
        target=Vector((0.0, 0.0, 0.66)),
        lights=PROP_LIGHTS,
        fbx_out=EXPORT_DIR / "SM_FF_Prop_CrateStack.fbx",
        icon_base="T_Icon_Prop_CrateStack",
        max_tris=3800,
        cam_lens=46.0,
        texels_per_meter=0.9,
    )


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Subset of builders to run")
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    builders = {
        "torch_flame": build_torch_flame,
        "wall_torch": build_wall_torch,
        "standing_brazier": build_standing_brazier,
        "arrival_vessel": build_arrival_vessel_monument,
        "hay_bale": build_prop_hay_bale,
        "oak_kegs": build_prop_oak_kegs,
        "guild_banner": build_prop_guild_banner,
        "crate_stack": build_prop_crate_stack,
    }
    targets = args.only if args.only else list(builders.keys())
    for key in targets:
        builders[key]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
