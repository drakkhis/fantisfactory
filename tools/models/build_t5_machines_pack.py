#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 5 Alchemical Era Core Machines (AAA Pass):
  0a. SM_FF_T5_HiddenVfxProxy                (2 cm basalt cube fallback)
  0b. SM_FF_AetherCombustionEngine_VfxSockets (hidden VAT proxy carrying exact flue sockets)
  1.  SM_FF_LeyLineExtractor                 (Build_OilPump_C / OilPump_static)
  2.  SM_FF_DistillationAlembic              (Build_OilRefinery_C / SM_OilRefinery_01 + 7 VFX sockets)
  3.  SM_FF_AlchemicalBottler                (Build_Packager_C / SM_Packager_01 + VFX_Ventilation_Socket)
  4.  SM_FF_AetherCombustionEngine           (Build_GeneratorFuel_C / SM_GeneratorFuel_01)
  5.  SM_FF_GrandGlassCistern                (Build_IndustrialTank_C / SM_IndustrialFluidContainer)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t5_machines_pack.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
QA_T5_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "qa"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier05" / "machines"

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 6500.0, 12.0),
    ("Studio_Fill_Light", Vector((-22.0, -16.0, 14.0)), 2800.0, 15.0),
    ("Studio_Rim_Light", Vector((-16.0, 24.0, 22.0)), 3800.0, 12.0),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()
    mats.update(mp.ensure_cistern_fluid_materials())
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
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


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int = 12000) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


def _add_belt_port_bay(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    stone: bpy.types.Material,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    void_depth: float = 0.62,
    is_output: bool = False,
) -> None:
    """Hooded medieval-alchemical conveyor port facing +/-Y with recessed M_FF_PortVoid (Input=Iron, Output=Brass)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    frame_mat = brass if is_output else iron
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((px, py + d_in * 0.35, pz - 0.30), (2.36, 0.92, 0.24)), stone, col, 0.015))
    parts.append(_p(f"{prefix}_Apron", mp.bm_box((px, py + out_sign * 0.06, pz - 0.22), (2.18, 0.20, 0.14)), frame_mat, col, 0.012))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((px, py + d_in * 0.30, pz + 1.08), (2.42, 0.98, 0.26)), frame_mat, col, 0.015))
    parts.append(_p(f"{prefix}_Trim", mp.bm_box((px, py + out_sign * 0.10, pz + 1.08), (2.28, 0.14, 0.14)), frame_mat, col, 0.01))
    for sx in (-1.06, 1.06):
        parts.append(_p(f"{prefix}_Jamb_{sx:.2f}", mp.bm_box((px + sx, py + d_in * 0.30, pz + 0.38), (0.26, 0.94, 1.38)), frame_mat, col, 0.015))
        parts.append(_p(f"{prefix}_Flange_{sx:.2f}", mp.bm_box((px + sx, py + out_sign * 0.08, pz + 0.38), (0.16, 0.16, 1.28)), frame_mat, col, 0.01))
    mp.add_port_void_plane(
        parts,
        f"{prefix}_PortVoid",
        (px, py + d_in * void_depth, pz + 0.38),
        1.88,
        1.20,
        "Y",
        col,
        thickness=0.06,
        mat_void=void_mat,
    )


def _add_pipe_port_collar(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    copper: bpy.types.Material,
    brass: bpy.types.Material,
    iron: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    neck_len: float = 0.65,
    is_output: bool | None = None,
) -> None:
    """Flanged pipe nozzle facing +/-Y with recessed M_FF_PortVoid disc (Input=Iron, Output=Brass, None=neutral)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    if is_output is None:
        flange_mat, clamp_mat = brass, iron
    elif is_output:
        flange_mat = clamp_mat = brass
    else:
        flange_mat = clamp_mat = iron
    parts.append(_p(f"{prefix}_PipeNeck", mp.bm_cylinder((px, py + d_in * (neck_len * 0.5 + 0.12), pz), 0.42, neck_len, 14, "Y"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_Flange", mp.bm_tube_ring((px, py + d_in * 0.06, pz), 0.64, 0.40, 0.14, 14, "Y"), flange_mat, col, 0.0))
    parts.append(_p(f"{prefix}_Clamp", mp.bm_tube_ring((px, py + d_in * 0.22, pz), 0.56, 0.42, 0.10, 14, "Y"), clamp_mat, col, 0.0))
    mp.add_pipe_port_void_disc(
        parts,
        f"{prefix}_PipeVoid",
        (px, py + d_in * 0.06, pz),
        0.415,
        "Y",
        col,
        thickness=0.04,
        segments=14,
        mat_void=void_mat,
    )


def _add_power_truss(
    parts: list[bpy.types.Object],
    prefix: str,
    tip_xyz: tuple[float, float, float],
    base_z: float,
    anchor_xyz: tuple[float, float, float],
    iron: bpy.types.Material,
    copper: bpy.types.Material,
    brass: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Gusseted wrought-iron & copper power insulator pylon grounded smoothly into machine framing."""
    tx, ty, tz = tip_xyz
    h = max(tz - base_z, 0.8)
    parts.append(_p(f"{prefix}_Mast", mp.bm_cylinder((tx, ty, base_z + h * 0.5 - 0.14), 0.14, h - 0.24, 10, "Z"), iron, col, 0.0))
    parts.append(_p(f"{prefix}_CollarBase", mp.bm_tube_ring((tx, ty, base_z + 0.14), 0.26, 0.12, 0.22, 10, "Z"), brass, col, 0.0))
    parts.append(_p(f"{prefix}_Core", mp.bm_cylinder((tx, ty, tz - 0.20), 0.09, 0.42, 10, "Z"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_InsulatorA", mp.bm_tube_ring((tx, ty, tz - 0.22), 0.20, 0.08, 0.12, 10, "Z"), brass, col, 0.0))
    parts.append(_p(f"{prefix}_InsulatorB", mp.bm_tube_ring((tx, ty, tz - 0.40), 0.17, 0.08, 0.10, 10, "Z"), brass, col, 0.0))
    parts.append(_p(f"{prefix}_StrutUpper", mp.bm_beam((tx, ty, tz - 0.48), anchor_xyz, 0.14, 0.14), iron, col, 0.008))
    ax, ay, az = anchor_xyz
    mid_z = max(base_z + 0.30, min(tz - 0.90, az - 1.25))
    parts.append(_p(f"{prefix}_StrutDiag", mp.bm_beam((tx, ty, mid_z), (ax, ay, az), 0.12, 0.12), iron, col, 0.008))


def _add_ladder_run(
    parts: list[bpy.types.Object],
    prefix: str,
    base_xyz: tuple[float, float, float],
    height: float,
    out_dir: str,
    iron: bpy.types.Material,
    col: bpy.types.Collection,
    width: float = 0.54,
    step: float = 0.44,
) -> None:
    """Compact single-BMesh wrought-iron service ladder (stiles + rungs + standoff ties)."""
    bx, by, bz = base_xyz
    bm = bmesh.new()
    hw = width * 0.5
    is_x = out_dir.upper().endswith("X")
    if is_x:
        for sy in (-hw, hw):
            mp._append_bm(bm, mp.bm_beam((bx, by + sy, bz), (bx, by + sy, bz + height), 0.06, 0.06))
    else:
        for sx in (-hw, hw):
            mp._append_bm(bm, mp.bm_beam((bx + sx, by, bz), (bx + sx, by, bz + height), 0.06, 0.06))
    n_rungs = max(int(height / step), 2)
    for i in range(1, n_rungs + 1):
        rz = bz + (i - 0.35) * (height / float(n_rungs))
        if is_x:
            mp._append_bm(bm, mp.bm_beam((bx, by - hw, rz), (bx, by + hw, rz), 0.045, 0.045))
        else:
            mp._append_bm(bm, mp.bm_beam((bx - hw, by, rz), (bx + hw, by, rz), 0.045, 0.045))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(_p(prefix, bm, iron, col, bevel=0.0, smooth=False))


def _add_furnace_alcove(
    parts: list[bpy.types.Object],
    prefix: str,
    center: tuple[float, float, float],
    width: float,
    height: float,
    facing_axis: str,
    stone: bpy.types.Material,
    iron: bpy.types.Material,
    ember: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Recessed arched masonry furnace hearth with glowing coal bed and vertical iron grate bars."""
    cx, cy, cz = center
    ax = facing_axis.strip("+-").upper()
    sgn = -1.0 if facing_axis.startswith("-") else 1.0
    parts.append(_p(f"{prefix}_Arch", mp.bm_arched_alcove_frame(center, width, height, 0.42, 0.18, facing_axis=facing_axis, segs=6), stone, col, 0.0))
    if ax == "X":
        parts.append(_p(f"{prefix}_Back", mp.bm_box((cx + sgn * 0.02, cy, cz - height * 0.06), (0.04, width * 0.84, height * 0.72)), void_mat, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_Fire", mp.bm_box((cx + sgn * 0.06, cy, cz - height * 0.14), (0.05, width * 0.78, height * 0.56)), ember, col, 0.0, smooth=False))
        for k in (-0.28, 0.0, 0.28):
            parts.append(_p(f"{prefix}_Bar_{k:.2f}", mp.bm_box((cx + sgn * 0.13, cy + width * k, cz - height * 0.05), (0.06, 0.06, height * 0.76)), iron, col, 0.0, smooth=False))
    else:
        parts.append(_p(f"{prefix}_Back", mp.bm_box((cx, cy + sgn * 0.02, cz - height * 0.06), (width * 0.84, 0.04, height * 0.72)), void_mat, col, 0.0, smooth=False))
        parts.append(_p(f"{prefix}_Fire", mp.bm_box((cx, cy + sgn * 0.06, cz - height * 0.14), (width * 0.78, 0.05, height * 0.56)), ember, col, 0.0, smooth=False))
        for k in (-0.28, 0.0, 0.28):
            parts.append(_p(f"{prefix}_Bar_{k:.2f}", mp.bm_box((cx + width * k, cy + sgn * 0.13, cz - height * 0.05), (0.06, 0.06, height * 0.76)), iron, col, 0.0, smooth=False))


# ---------------------------------------------------------------------------
# 0. Hidden VAT VFX Proxies
# ---------------------------------------------------------------------------

def build_hidden_vfx_proxy() -> None:
    col, mats = _setup_scene()
    parts = [_p("FF_HiddenVfxProxyCube", mp.bm_box((0.0, 0.0, 0.20), (0.04, 0.04, 0.04)), mats["M_FF_DarkBasalt"], col, bevel=0.0, smooth=False)]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_T5_HiddenVfxProxy",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mats["M_FF_DarkBasalt"],
        cam_loc=Vector((0.6, -0.6, 0.6)),
        target=Vector((0.0, 0.0, 0.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_T5_HiddenVfxProxy.blend",
        fbx_out=EXPORT_DIR / "SM_FF_T5_HiddenVfxProxy.fbx",
        cam_lens=50.0,
        texels_per_meter=1.0,
    )


def build_aether_engine_vfx_proxy() -> None:
    """
    Hidden VAT proxy for Build_GeneratorFuel_C AnimatedMesh (offset loc=(0, 0, +42.5 cm)).
    Placing smokeVfxSocket_01..04 at VAT-local Z=25.775 m puts the emitters cleanly at Actor Z=26.20 m
    (the exact flue crown mouth of SM_FF_AetherCombustionEngine).
    """
    col, mats = _setup_scene()
    parts = [_p("ACE_VfxProxyCube", mp.bm_box((0.0, 0.0, 0.50), (0.02, 0.02, 0.02)), mats["M_FF_WroughtIron"], col, bevel=0.0, smooth=False)]
    sockets = [
        ("smokeVfxSocket_01", (0.0, 0.0, 25.775)),
        ("smokeVfxSocket_02", (0.0, 0.0, 25.775)),
        ("smokeVfxSocket_03", (0.0, 0.0, 25.775)),
        ("smokeVfxSocket_04", (0.0, 0.0, 25.775)),
        ("AudioSocket_Exhaust", (0.0, 0.0, 25.400)),
        ("AudioSocket_Root", (0.0, 0.0, 3.500)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherCombustionEngine_VfxSockets",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((0.6, -0.6, 0.6)),
        target=Vector((0.0, 0.0, 0.50)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AetherCombustionEngine_VfxSockets.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AetherCombustionEngine_VfxSockets.fbx",
        cam_lens=50.0,
        texels_per_meter=1.0,
        sockets=sockets,
    )


# ---------------------------------------------------------------------------
# 1. SM_FF_LeyLineExtractor (Build_OilPump_C / OilPump_static)
# ---------------------------------------------------------------------------

def build_ley_line_extractor() -> None:
    """
    Monumental Alchemical Ley-Line Walker Derrick (Build_OilPump_C).
    Proxy Transform: loc=(0, +110, 0), rot=(0,0,0) -> Blender = (ax/100, -(ay-110)/100, az/100).
      - Pipe Output: (0.0, -6.50, 1.75) [-Y]
      - Power Input: (1.016, +5.251, 16.551)
      - Indicator:   (-1.281, +2.905, 15.525)
      - Foot_01..Foot_04
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, violet, glass, void, ember = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_AstralVioletGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
        m["M_FF_EmberGlow"],
    )
    parts: list[bpy.types.Object] = []
    well_y = 0.55

    # 1. Stepped Octagonal Wellhead Masonry Plinth + Front Cradle Deck + Rear Pump-Engine House
    parts.append(_p("LLE_PlinthBase", mp.bm_frustum(0.0, 1.05, 3.70, 3.45, 3.35, 3.15, cx=0.0, cy=-0.45), basalt, col, 0.025))
    parts.append(_p("LLE_PlinthDeck", mp.bm_box((0.0, -0.45, 1.24), (6.50, 6.00, 0.42)), stone, col, 0.02))
    # Rear -Y Discharge Cradle Plinth (supports surge drum cleanly)
    parts.append(_p("LLE_SurgePad", mp.bm_frustum(0.0, 1.15, 2.50, 1.65, 2.25, 1.45, cx=0.0, cy=-4.45), basalt, col, 0.025))
    for cx_s in (-1.30, 1.30):
        parts.append(_p(f"LLE_DrumSaddle_{cx_s:.1f}", mp.bm_box((cx_s, -4.45, 1.95), (0.55, 2.25, 1.65)), stone, col, 0.02))

    # Front-Side +Y Stone & Timber Pump-Engine House (houses crank flywheels & carries braced Power tower)
    parts.append(_p("LLE_PumpHouseBase", mp.bm_frustum(0.0, 1.10, 2.65, 1.75, 2.45, 1.60, cx=0.0, cy=4.35), basalt, col, 0.025))
    parts.append(_p("LLE_PumpHouseWalls", mp.bm_box((0.0, 4.35, 2.85), (4.30, 2.75, 3.55)), stone, col, 0.025))
    parts.append(_p("LLE_PumpHouseCornice", mp.bm_box((0.0, 4.35, 4.72), (4.65, 3.10, 0.28)), mahog, col, 0.02))
    # Twin pitched slate roof slabs + exposed gable rafters
    for sgn, rot_deg in ((-1.0, (0.0, -24.0, 0.0)), (1.0, (0.0, 24.0, 0.0))):
        parts.append(_p(f"LLE_PumpRoof_{sgn:.0f}", mp.bm_box((sgn * 1.18, 4.35, 5.26), (2.65, 3.25, 0.22), rot_deg), basalt, col, 0.015))
    mp.add_gable_roof_details(parts, "LLE_PumpGable", (0.0, 4.35), 4.80, 5.75, 4.65, 3.15, "Y", mahog, iron, col, n_rafters=3, beam_t=0.14)
    for sx_w in (-2.20, 2.20):
        mp.add_mullioned_window(parts, f"LLE_PumpWin_{sx_w:.1f}", (sx_w, 4.35, 2.85), 1.05, 1.25, 0.20, "+X" if sx_w > 0 else "-X", mahog, iron, ember, col)

    # 2. Continuous Unbroken Borehole Drill & Siphon String from Z=1.25m all the way to Z=16.05m Horsehead!
    parts.append(_p("LLE_WellCollar", mp.bm_tube_ring((0.0, well_y, 1.56), 1.50, 0.85, 0.36, 16, "Z"), brass, col, 0.0))
    parts.append(_p("LLE_VioletWell", mp.bm_cylinder((0.0, well_y, 1.48), 0.82, 0.16, 14, "Z"), violet, col, 0.0))
    # Lower drill auger housing (Z=1.5..3.0m) + middle Caged Violet Aether Siphon Chamber (Z=3.0..7.4m)
    parts.append(_p("LLE_LowerStem", mp.bm_cylinder((0.0, well_y, 2.30), 0.38, 1.65, 12, "Z"), iron, col, 0.0))
    parts.append(_p("LLE_SiphonBaseCap", mp.bm_cylinder((0.0, well_y, 3.18), 0.98, 0.38, 16, "Z"), brass, col, 0.0))
    parts.append(_p("LLE_SiphonTopCap", mp.bm_cylinder((0.0, well_y, 7.22), 0.98, 0.38, 16, "Z"), brass, col, 0.0))
    parts.append(_p("LLE_SiphonGlass", mp.bm_open_cylinder((0.0, well_y, 5.20), 0.80, 3.70, 16, "Z"), glass, col, 0.0, recalc_normals=False))
    parts.append(_p("LLE_SiphonCore", mp.bm_cylinder((0.0, well_y, 5.20), 0.44, 3.70, 10, "Z"), violet, col, 0.0))
    parts.append(_p("LLE_SiphonCoil", mp.bm_coil_spring((0.0, well_y, 5.20), 0.62, 0.08, 3.40, turns=4.0, steps_per_turn=8, wire_sides=6, axis="Z"), copper, col, 0.0))
    for k in range(6):
        th = math.radians(k * 60.0)
        rx, ry = 0.92 * math.cos(th), well_y + 0.92 * math.sin(th)
        parts.append(_p(f"LLE_CageRod_{k}", mp.bm_beam((rx, ry, 3.15), (rx, ry, 7.25), 0.10, 0.10), iron, col, 0.0, smooth=False))
    # Mid-deck Stuffing Box Gland at Z=8.4m + Continuous Polish Rod through Z=16.05m Horsehead!
    parts.append(_p("LLE_StuffingGland", mp.bm_cylinder((0.0, well_y, 8.55), 0.62, 0.72, 12, "Z"), brass, col, 0.0))
    # Moving pump rod split to SM_FF_LeyLineExtractor_Rod!

    # 3. Braced 4-Leg Wrought-Iron & Timber Derrick Tower (Z=1.4..15.2m) with X-bracing & Mid Inspection Platform
    legs_bot = [(-2.65, -2.55, 1.40), (2.65, -2.55, 1.40), (2.65, 2.55, 1.40), (-2.65, 2.55, 1.40)]
    legs_top = [(-1.05, -0.55, 15.10), (1.05, -0.55, 15.10), (1.05, 1.65, 15.10), (-1.05, 1.65, 15.10)]
    for i in range(4):
        parts.append(_p(f"LLE_TowerLeg_{i}", mp.bm_beam(legs_bot[i], legs_top[i], 0.30, 0.30), iron, col, 0.0, smooth=False))

    # Diagonal X-bracing + girth frames across 3 bays (1.4->5.0, 5.0->8.4, 8.4->11.8)
    tier_zs = [1.40, 5.00, 8.40, 11.80, 15.10]
    tier_pts: list[list[Vector]] = []
    for bz in tier_zs:
        t = (bz - 1.40) / (15.10 - 1.40)
        tier_pts.append([Vector(legs_bot[i]).lerp(Vector(legs_top[i]), t) for i in range(4)])

    xb_bm = bmesh.new()
    for t_idx in range(len(tier_zs) - 1):
        row0, row1 = tier_pts[t_idx], tier_pts[t_idx + 1]
        for i in range(4):
            j = (i + 1) % 4
            if t_idx > 0:
                parts.append(_p(f"LLE_Girth_{t_idx}_{i}", mp.bm_beam(tuple(row0[i]), tuple(row0[j]), 0.20, 0.22), mahog, col, 0.0, smooth=False))
            mp._append_bm(xb_bm, mp.bm_beam(tuple(row0[i]), tuple(row1[j]), 0.11, 0.11))
            mp._append_bm(xb_bm, mp.bm_beam(tuple(row0[j]), tuple(row1[i]), 0.11, 0.11))
    bmesh.ops.recalc_face_normals(xb_bm, faces=xb_bm.faces)
    parts.append(_p("LLE_DerrickXBracing", xb_bm, iron, col, bevel=0.0, smooth=False))

    # Mid-level Railed Inspection Catwalk Deck at Z=8.4m + 4 corner guardrails with open center catwalk gates
    parts.append(_p("LLE_MidDeck", mp.bm_box((0.0, 0.0, 8.42), (4.45, 4.55, 0.24)), mahog, col, 0.015))
    lle_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    for ctag, cpts in (
        ("SW", [(-1.25, -2.18, 8.54), (-2.15, -2.18, 8.54), (-2.15, -1.25, 8.54)]),
        ("SE", [(+1.25, -2.18, 8.54), (+2.15, -2.18, 8.54), (+2.15, -1.25, 8.54)]),
        ("NE", [(+1.25, +2.18, 8.54), (+2.15, +2.18, 8.54), (+2.15, +1.25, 8.54)]),
        ("NW", [(-1.25, +2.18, 8.54), (-2.15, +2.18, 8.54), (-2.15, +1.25, 8.54)]),
    ):
        mp.add_catwalk_railing(
            parts, f"LLE_MidRail_{ctag}", cpts, iron, col, height=0.95, closed=False,
            ucx_out=lle_ucx_bmeshes, ucx_mesh_name="SM_FF_LeyLineExtractor",
        )
    _add_ladder_run(parts, "LLE_TowerLadder", (2.32, -0.35, 1.45), 7.05, "+X", iron, col)

    # 4. Static Crown Deck, Trunnion Pedestal & Crank Pillow Blocks (moving Beam, Rod & Flywheels split to animated sub-meshes!)
    parts.append(_p("LLE_CrownDeck", mp.bm_box((0.0, 0.55, 15.18), (2.75, 2.95, 0.40)), iron, col, 0.015))
    parts.append(_p("LLE_TrunnionPost", mp.bm_box((0.0, 1.65, 15.72), (1.35, 0.72, 0.72)), brass, col, 0.015))
    for sx_p in (-1.15, 1.15):
        parts.append(_p(f"LLE_CrankPillow_{sx_p:+.1f}", mp.bm_box((sx_p, 4.25, 5.20), (0.42, 0.72, 1.25)), iron, col, 0.012))
    # Static twin guide stanchions framing the rear pitman stroke cleanly
    for sx_p in (-0.42, 0.42):
        parts.append(_p(f"LLE_PitmanSleeve_{sx_p:.1f}", mp.bm_cylinder((sx_p, 4.25, 6.20), 0.24, 1.10, 10, "Z"), brass, col, 0.0))

    # 5. Riveted Copper Surge Cistern + Curved Manifold Pipes into PipeOut (0, -6.50, 1.75) + Valve & Gauge
    parts.append(_p("LLE_SurgeDrum", mp.bm_cylinder((0.0, -4.45, 3.55), 1.25, 3.20, 14, "X"), copper, col, 0.0))
    for cx_d in (-1.60, 1.60):
        parts.append(_p(f"LLE_DrumDome_{cx_d:.1f}", mp.bm_cylinder((cx_d * 1.10, -4.45, 3.55), 1.22, 0.42, 14, "X", radius2=0.55), brass, col, 0.0))
    for hx_d in (-1.15, 0.0, 1.15):
        parts.append(_p(f"LLE_DrumHoop_{hx_d:.1f}", mp.bm_tube_ring((hx_d, -4.45, 3.55), 1.34, 1.20, 0.16, 14, "X"), iron, col, 0.0))

    feed_pts = mp.sample_cubic_bezier((0.0, well_y - 0.85, 3.18), (0.0, -1.80, 3.18), (0.0, -2.50, 3.55), (0.0, -3.20, 3.55), steps=5)
    parts.append(_p("LLE_FeedCurve", mp.bm_curved_pipe(feed_pts, 0.34, segs=10, collar_indices=[0, 5]), copper, col, 0.0))
    drop_pts = mp.sample_cubic_bezier((0.0, -4.45, 2.35), (0.0, -4.45, 1.75), (0.0, -5.20, 1.75), (0.0, -5.85, 1.75), steps=5)
    parts.append(_p("LLE_DropCurve", mp.bm_curved_pipe(drop_pts, 0.38, segs=10, collar_indices=[0, 5]), copper, col, 0.0))
    _add_pipe_port_collar(parts, "LLE_PipeOut", (0.0, -6.50, 1.75), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=True)
    mp.add_handwheel_valve(parts, "LLE_OutValve", (-0.62, -5.30, 1.75), "-X", 0.38, brass, iron, col)
    mp.add_pressure_gauge(parts, "LLE_SurgeGauge", (0.0, -5.75, 3.55), "-Y", 0.28, brass, gold, iron, col)

    # 6. Integrated Braced Power Lattice Tower (+1.016, +5.251, +16.551) & Gusseted Indicator Arm (-1.281, +2.905, 15.525)
    parts.append(_p("LLE_PowerPier", mp.bm_frustum(4.55, 5.60, 0.34, 0.34, 0.28, 0.28, cx=1.016, cy=5.251), stone, col, 0.015))
    parts.append(_p("LLE_PowerTieMid", mp.bm_beam((1.016, 5.251, 8.54), (1.75, 2.05, 8.54), 0.16, 0.16), iron, col, 0.0, smooth=False))
    _add_power_truss(parts, "LLE_Power", (1.016, 5.251, 16.551), 5.55, (1.05, 1.65, 15.10), iron, copper, brass, col)
    parts.append(_p("LLE_IndArm", mp.bm_beam((-1.281, 2.905, 15.46), (-1.05, 1.65, 15.10), 0.18, 0.18), iron, col, 0.01))
    parts.append(_p("LLE_IndBrace", mp.bm_beam((-1.281, 2.905, 15.46), (-1.40, 1.85, 13.60), 0.14, 0.14), iron, col, 0.01))
    parts.append(_p("LLE_IndPad", mp.bm_cylinder((-1.281, 2.905, 15.46), 0.22, 0.12, 10, "Z"), brass, col, 0.0))

    sockets = [
        ("foot_01", (3.475, -3.283, 0.974)),
        ("foot_02", (3.475, 2.424, 0.974)),
        ("foot_03", (-3.470, -3.283, 0.974)),
        ("foot_04", (-3.448, 2.424, 0.974)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_LeyLineExtractor_01", (0.0, -0.40, 2.40), (7.0, 11.4, 4.8)),
        ("UCX_SM_FF_LeyLineExtractor_MidDeck", (0.0, 0.0, 8.42), (4.45, 4.55, 0.24)),
        ("UCX_SM_FF_LeyLineExtractor_TowerLow", (0.0, 0.55, 6.55), (2.20, 2.20, 3.50)),
        ("UCX_SM_FF_LeyLineExtractor_TowerHigh", (0.0, 0.55, 13.00), (2.10, 2.30, 6.40)),
    ]
    _check_budget("SM_FF_LeyLineExtractor", parts)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyLineExtractor",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=lle_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((18.5, -20.5, 15.0)),
        target=Vector((0.0, 0.2, 7.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_LeyLineExtractor.blend",
        fbx_out=EXPORT_DIR / "SM_FF_LeyLineExtractor.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_LeyLineExtractor_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_LeyLineExtractor_512.png",
        cam_lens=44.0,
        texels_per_meter=0.35,
        sockets=sockets,
        qa_out=QA_T5_DIR / "QA_SM_FF_LeyLineExtractor.png",
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_DistillationAlembic (Build_OilRefinery_C / SM_OilRefinery_01)
# ---------------------------------------------------------------------------

def build_distillation_alembic() -> None:
    """
    Monumental Dual-Retort Copper Distillation Alembic (Build_OilRefinery_C).
    Proxy Transform: loc=(0,0,0), rot=(0, 180, 0) Yaw=180 deg -> Blender=(-ax/100, +ay/100, az/100).
      - Belt In:   (-2.00, +9.00, 1.00) [+Y]
      - Pipe In:   (+2.00, +9.00, 1.75) [+Y]
      - Belt Out:  (-2.00, -9.00, 1.00) [-Y]
      - Pipe Out:  (+2.00, -9.00, 1.75) [-Y]
      - Power:     (0.0, -9.690, 18.725)
      - Indicator: (-0.739, -9.067, 19.456)
      - Foot_01..Foot_06
      - VFX Sockets: Chimney_Big_VFX_Socket (main flue @ (0,-6.20,23.55)),
                     Chimney_Small_VFX_Socket (condenser flue @ (0,+7.20,28.55)),
                     + BurnerVent / BigVent / SideVent sockets.
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, cyan, glass, void, ember = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
        m["M_FF_EmberGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Monumental Masonry Hearth Plinth + Buttressed Pilots + Arched Glowing Ovens
    parts.append(_p("DA_PlinthBase", mp.bm_frustum(0.0, 1.25, 4.75, 8.55, 4.45, 8.35), basalt, col, 0.03))
    parts.append(_p("DA_HearthHall", mp.bm_box((0.0, 0.0, 2.48), (8.40, 16.80, 2.35)), stone, col, 0.025))
    parts.append(_p("DA_LowerCatwalk", mp.bm_box((0.0, 0.0, 3.80), (9.35, 17.65, 0.30)), basalt, col, 0.02))
    da_rail_ucx: list[tuple[str, bmesh.types.BMesh]] = []
    # Gated lower terrace railings leaving exact 4.08m center boarding gates (Y in [-2.04, +2.04]) for 4m snapped walkways
    for stag, rx in (("W", -4.52), ("E", +4.52)):
        mp.add_catwalk_railing(
            parts, f"DA_LowerRail{stag}S", [(rx, -7.80, 3.95), (rx, -2.04, 3.95)], iron, col, height=0.92, closed=False,
            ucx_out=da_rail_ucx, ucx_mesh_name="SM_FF_DistillationAlembic",
        )
        mp.add_catwalk_railing(
            parts, f"DA_LowerRail{stag}N", [(rx, +2.04, 3.95), (rx, +7.80, 3.95)], iron, col, height=0.92, closed=False,
            ucx_out=da_rail_ucx, ucx_mesh_name="SM_FF_DistillationAlembic",
        )
    for sy_b in (-6.2, -2.0, 2.0, 6.2):
        for sx in (-4.40, 4.40):
            parts.append(_p(f"DA_Pilaster_{sx:.1f}_{sy_b:.1f}", mp.bm_box((sx, sy_b, 2.05), (0.62, 0.85, 3.55)), stone, col, 0.015))
    for fy in (-4.1, 0.0, 4.1):
        for sx, ax_f in ((-4.26, "-X"), (4.26, "+X")):
            _add_furnace_alcove(parts, f"DA_Furnace_{sx:.1f}_{fy:.1f}", (sx, fy, 2.15), 1.35, 1.55, ax_f, stone, iron, ember, void, col)

    # 2. Port Bays (+Y In, -Y Out) + Rear Header Risers
    _add_belt_port_bay(parts, "DA_BeltIn", (-2.00, 9.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.40, is_output=False)
    _add_belt_port_bay(parts, "DA_BeltOut", (-2.00, -9.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.40, is_output=True)
    _add_pipe_port_collar(parts, "DA_PipeIn", (2.00, 9.00, 1.75), +1.0, copper, brass, iron, void, col, neck_len=0.75, is_output=False)
    _add_pipe_port_collar(parts, "DA_PipeOut", (2.00, -9.00, 1.75), -1.0, copper, brass, iron, void, col, neck_len=0.75, is_output=True)

    in_pts = mp.sample_cubic_bezier((2.00, 8.35, 1.75), (2.20, 6.80, 1.75), (2.20, 5.60, 4.20), (1.85, 3.20, 5.20), steps=6)
    parts.append(_p("DA_PipeInCurve", mp.bm_curved_pipe(in_pts, 0.36, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    out_pts = mp.sample_cubic_bezier((2.00, -8.35, 1.75), (2.20, -6.80, 1.75), (2.20, -5.60, 4.20), (1.85, -3.20, 5.20), steps=6)
    parts.append(_p("DA_PipeOutCurve", mp.bm_curved_pipe(out_pts, 0.36, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    mp.add_handwheel_valve(parts, "DA_ValveIn", (2.82, 7.60, 1.75), "+X", 0.34, brass, iron, col)
    mp.add_handwheel_valve(parts, "DA_ValveOut", (2.82, -7.60, 1.75), "+X", 0.34, brass, iron, col)

    # 3. Twin Bulbous 18-seg Copper Onion-Dome Retort Stills (Y=-2.65 & +2.65; Z=3.95..14.6)
    for tag, ry, r_glow in (("Front", -2.65, ember), ("Rear", 2.65, cyan)):
        parts.append(_p(f"DA_RetortPlinth_{tag}", mp.bm_tube_ring((0.0, ry, 4.20), 3.35, 2.75, 0.55, 18, "Z"), stone, col, 0.0))
        parts.append(_p(f"DA_RetortBelly_{tag}", mp.bm_cylinder((0.0, ry, 6.60), 3.25, 4.30, 18, "Z", radius2=3.00), copper, col, 0.0))
        parts.append(_p(f"DA_RetortShoulder_{tag}", mp.bm_cylinder((0.0, ry, 9.95), 3.00, 2.40, 18, "Z", radius2=1.95), m["M_FF_PatinaCopper"], col, 0.0))
        parts.append(_p(f"DA_RetortDome_{tag}", mp.bm_cylinder((0.0, ry, 12.15), 1.95, 2.00, 16, "Z", radius2=0.82), copper, col, 0.0))
        for hz, rh in ((5.30, 3.24), (7.60, 3.12), (9.20, 2.86)):
            parts.append(_p(f"DA_Hoop_{tag}_{hz:.1f}", mp.bm_tube_ring((0.0, ry, hz), rh + 0.14, rh - 0.10, 0.22, 18, "Z"), brass, col, 0.0))
        # Proud Mullioned Sight-Glass Portholes on both +/-X flanks
        for sx in (-3.22, 3.22):
            sgn_x = 1.0 if sx > 0 else -1.0
            parts.append(_p(f"DA_SightRing_{tag}_{sx:.1f}", mp.bm_tube_ring((sx, ry, 6.60), 0.72, 0.46, 0.28, 12, "X"), brass, col, 0.0))
            parts.append(_p(f"DA_SightGlow_{tag}_{sx:.1f}", mp.bm_cylinder((sx - sgn_x * 0.03, ry, 6.60), 0.48, 0.16, 12, "X"), r_glow, col, 0.0))
            parts.append(_p(f"DA_SightMullV_{tag}_{sx:.1f}", mp.bm_box((sx + sgn_x * 0.07, ry, 6.60), (0.08, 0.08, 0.92)), iron, col, 0.004))
            parts.append(_p(f"DA_SightMullH_{tag}_{sx:.1f}", mp.bm_box((sx + sgn_x * 0.07, ry, 6.60), (0.08, 0.92, 0.08)), iron, col, 0.004))
        mp.add_pressure_gauge(parts, f"DA_RetGauge_{tag}", (-3.28, ry, 8.20), "-X", 0.30, brass, gold, iron, col)

    # 4. Towering Main Fractionating Chimney (Y=-6.20, Crown Z=23.50) + Secondary Condenser Chimney (Y=+7.20, Crown Z=28.50)
    # Main Chimney (-Y): Big smoke crown!
    mx_y = -6.20
    parts.append(_p("DA_MainStackBase", mp.bm_frustum(3.90, 9.20, 1.55, 1.55, 1.32, 1.32, cx=0.0, cy=mx_y), stone, col, 0.02))
    parts.append(_p("DA_MainStackPipe", mp.bm_cylinder((0.0, mx_y, 16.00), 1.24, 13.60, 14, "Z", radius2=0.98), iron, col, 0.0))
    for cz_m in (12.0, 16.5, 20.8):
        parts.append(_p(f"DA_MainCollar_{cz_m:.0f}", mp.bm_tube_ring((0.0, mx_y, cz_m), 1.42, 0.96, 0.28, 14, "Z"), brass, col, 0.0))
    parts.append(_p("DA_MainCrown", mp.bm_cylinder((0.0, mx_y, 23.10), 1.38, 0.80, 14, "Z", radius2=1.08), brass, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "DA_MainFlueVoid", (0.0, mx_y, 23.48), 0.96, "Z", col, thickness=0.10, segments=12, mat_void=void)

    # Secondary Taller Brass Condenser Flue (+Y): Small smoke crown + Open-Cage Cyan Lantern!
    sx_y = 7.20
    parts.append(_p("DA_SecStackBase", mp.bm_frustum(3.90, 8.80, 1.35, 1.35, 1.15, 1.15, cx=0.0, cy=sx_y), basalt, col, 0.02))
    parts.append(_p("DA_SecStackPipeLow", mp.bm_cylinder((0.0, sx_y, 16.625), 1.05, 15.65, 12, "Z", radius2=0.84), iron, col, 0.0))
    parts.append(_p("DA_SecStackPipeTop", mp.bm_cylinder((0.0, sx_y, 27.05), 0.82, 1.40, 12, "Z", radius2=0.78), iron, col, 0.0))
    parts.append(_p("DA_SecHelix", mp.bm_coil_spring((0.0, sx_y, 17.80), 1.18, 0.14, 9.50, turns=3.5, steps_per_turn=12, wire_sides=6, axis="Z"), copper, col, 0.0))
    for cz_s in (13.0, 18.5, 24.0):
        parts.append(_p(f"DA_SecCollar_{cz_s:.0f}", mp.bm_tube_ring((0.0, sx_y, cz_s), 1.24, 0.80, 0.24, 14, "Z"), brass, col, 0.0))
    parts.append(_p("DA_SecLanternRingBot", mp.bm_cylinder((0.0, sx_y, 24.48), 1.04, 0.24, 12, "Z"), brass, col, 0.0))
    parts.append(_p("DA_SecLanternRingTop", mp.bm_cylinder((0.0, sx_y, 26.32), 1.04, 0.24, 12, "Z"), brass, col, 0.0))
    lantern_ribs_bm = bmesh.new()
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        ang = math.radians(ang_deg)
        rx, ry = 0.94 * math.cos(ang), sx_y + 0.94 * math.sin(ang)
        mp._append_bm(lantern_ribs_bm, mp.bm_beam((rx, ry, 24.48), (rx, ry, 26.32), 0.09, 0.09))
    bmesh.ops.recalc_face_normals(lantern_ribs_bm, faces=lantern_ribs_bm.faces)
    parts.append(_p("DA_SecLanternRibs", lantern_ribs_bm, iron, col, bevel=0.0, smooth=False))
    parts.append(_p("DA_SecLanternGlass", mp.bm_open_cylinder((0.0, sx_y, 25.40), 0.88, 1.72, 12, "Z"), glass, col, 0.0, recalc_normals=False))
    parts.append(_p("DA_SecLanternGlow", mp.bm_cylinder((0.0, sx_y, 25.40), 0.56, 1.66, 10, "Z"), cyan, col, 0.0))
    parts.append(_p("DA_SecCrown", mp.bm_cylinder((0.0, sx_y, 28.10), 1.15, 0.80, 12, "Z", radius2=0.86), copper, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "DA_SecFlueVoid", (0.0, sx_y, 28.48), 0.74, "Z", col, thickness=0.10, segments=12, mat_void=void)

    # 5. Curved Multi-Segment Copper Swan-Neck Vapor Bridges linking both Retorts into Both Stacks
    swan_f = mp.sample_cubic_bezier((0.0, -2.65, 13.05), (0.0, -2.65, 16.40), (0.0, -6.20, 16.40), (0.0, -6.20, 14.50), steps=7)
    parts.append(_p("DA_SwanFront", mp.bm_curved_pipe(swan_f, 0.44, segs=12, collar_indices=[0, 4, 7]), copper, col, 0.0))
    swan_r = mp.sample_cubic_bezier((0.0, 2.65, 13.05), (0.0, 2.65, 17.20), (0.0, 7.20, 17.20), (0.0, 7.20, 15.20), steps=7)
    parts.append(_p("DA_SwanRear", mp.bm_curved_pipe(swan_r, 0.44, segs=12, collar_indices=[0, 4, 7]), copper, col, 0.0))
    # Cross equalizer bridge tying both stacks
    parts.append(_p("DA_CrossEqualizer", mp.bm_cylinder((0.0, 0.50, 19.20), 0.34, 13.20, 12, "Y"), copper, col, 0.0))

    # 6. Sturdy Knee-Braced Elevated Maintenance Gallery Deck (Z=11.4m) + Full Railings + Service Ladder
    parts.append(_p("DA_GalleryDeck", mp.bm_box((0.0, 0.40, 11.45), (5.60, 15.40, 0.28)), mahog, col, 0.015))
    for gy in (-6.80, -3.40, 0.0, 3.40, 6.80):
        for sx_k in (-2.40, 2.40):
            parts.append(_p(f"DA_KneePost_{sx_k:.1f}_{gy:.1f}", mp.bm_beam((sx_k, gy, 3.90), (sx_k, gy, 11.35), 0.24, 0.24), iron, col, 0.01))
            parts.append(_p(f"DA_KneeDiag_{sx_k:.1f}_{gy:.1f}", mp.bm_beam((sx_k, gy, 9.20), (sx_k * 0.65, gy, 11.35), 0.16, 0.16), iron, col, 0.008))
    # Gated upper gallery railings leaving exact 4.08m center catwalk boarding gates on East & West (Y in [-1.64, +2.44], centered at Y=+0.40)
    # matching Actor-space snaps (±280, +40, 1159), PLUS a clean 1.20m boarding gate on East (+X) at Y in [-5.60, -4.40] for DA_UpperLadder!
    mp.add_catwalk_railing(
        parts,
        "DA_UpperRailSW",
        [(-2.68, -1.64, 11.59), (-2.68, -7.15, 11.59), (2.68, -7.15, 11.59), (2.68, -5.60, 11.59)],
        iron,
        col,
        height=0.98,
        closed=False,
        ucx_out=da_rail_ucx,
        ucx_mesh_name="SM_FF_DistillationAlembic",
    )
    mp.add_catwalk_railing(
        parts,
        "DA_UpperRailSE",
        [(2.68, -4.40, 11.59), (2.68, -1.64, 11.59)],
        iron,
        col,
        height=0.98,
        closed=False,
        ucx_out=da_rail_ucx,
        ucx_mesh_name="SM_FF_DistillationAlembic",
    )
    mp.add_catwalk_railing(
        parts,
        "DA_UpperRailN",
        [(-2.68, +2.44, 11.59), (-2.68, +7.95, 11.59), (2.68, +7.95, 11.59), (2.68, +2.44, 11.59)],
        iron,
        col,
        height=0.98,
        closed=False,
        ucx_out=da_rail_ucx,
        ucx_mesh_name="SM_FF_DistillationAlembic",
    )
    # Matching ground-to-lower-terrace (+X East boarding gate, Z=0..3.95m) & terrace-to-upper-gallery (Z=3.92..11.57m) ladders!
    _add_ladder_run(parts, "DA_LowerLadder", (4.72, -1.35, 0.0), 3.95, "+X", iron, col)
    _add_ladder_run(parts, "DA_UpperLadder", (2.82, -5.00, 3.92), 7.65, "+X", iron, col)

    # 7. Braced Power Truss (0.0, -9.690, 18.725) & Braced Indicator Arm (-0.739, -9.067, 19.456)
    _add_power_truss(parts, "DA_Power", (0.0, -9.690, 18.725), 11.45, (0.0, -6.20, 17.50), iron, copper, brass, col)
    parts.append(_p("DA_PowerBridge", mp.bm_beam((0.0, -6.20, 11.45), (0.0, -9.690, 11.45), 0.28, 0.28), iron, col, 0.01))
    parts.append(_p("DA_PowerKnee", mp.bm_beam((0.0, -6.20, 8.80), (0.0, -9.690, 11.45), 0.22, 0.22), iron, col, 0.0, smooth=False))
    parts.append(_p("DA_IndArmMain", mp.bm_beam((-0.739, -9.067, 19.40), (0.0, -6.20, 19.20), 0.20, 0.20), iron, col, 0.01))
    parts.append(_p("DA_IndArmBrace", mp.bm_beam((-0.739, -9.067, 19.40), (0.0, -6.20, 16.80), 0.15, 0.15), iron, col, 0.008))
    parts.append(_p("DA_IndPad", mp.bm_cylinder((-0.739, -9.067, 19.38), 0.22, 0.14, 10, "Z"), gold, col, 0.0))

    # Blender (bx, by, bz) -> UE cm (bx*100, -by*100, bz*100)
    sockets = [
        ("foot_01", (-3.567, 0.007, 0.80)),
        ("foot_02", (-3.555, -5.352, 0.80)),
        ("foot_03", (3.566, -5.367, 0.80)),
        ("foot_04", (3.578, 0.0, 0.80)),
        ("foot_05", (3.578, 5.357, 0.80)),
        ("foot_06", (-3.556, 5.357, 0.80)),
        ("Chimney_Big_VFX_Socket", (0.0, -6.20, 23.55)),
        ("Chimney_Small_VFX_Socket", (0.0, 7.20, 28.55)),
        ("BurnerVent_VFX_Socket_01", (0.0, -6.20, 23.55)),
        ("BurnerVent_VFX_Socket_02", (0.0, 7.20, 28.55)),
        ("BigVent_VFX_Socket", (0.0, -6.20, 23.55)),
        ("SideVent_L_VFX_Socket", (0.0, -6.20, 23.55)),
        ("SideVent_R_VFX_Socket", (0.0, 7.20, 28.55)),
    ]
    # Tight per-structure convex hulls keeping BOTH the lower terrace (Z=3.95m)
    # and the upper gallery walkway (Z=11.59m) + adjacent top walkways completely walkable!
    ucx_boxes = [
        ("UCX_SM_FF_DistillationAlembic_Base", (0.0, 0.0, 1.975), (9.35, 17.65, 3.95)),
        ("UCX_SM_FF_DistillationAlembic_Deck", (0.0, 0.40, 11.45), (5.60, 15.40, 0.28)),
        ("UCX_SM_FF_DistillationAlembic_MainStackLow", (0.0, -6.20, 6.575), (2.90, 2.90, 5.25)),
        ("UCX_SM_FF_DistillationAlembic_SecStackLow", (0.0, 7.20, 6.375), (2.50, 2.50, 4.85)),
        ("UCX_SM_FF_DistillationAlembic_UpperLadder", (2.74, -5.00, 7.745), (0.14, 0.72, 7.65)),
    ]
    ucx_bmeshes = [
        ("UCX_SM_FF_DistillationAlembic_RetortFrontLow", mp.bm_cylinder((0.0, -2.65, 7.63), 3.15, 7.36, 8, "Z", radius2=2.00)),
        ("UCX_SM_FF_DistillationAlembic_RetortRearLow", mp.bm_cylinder((0.0, 2.65, 7.63), 3.15, 7.36, 8, "Z", radius2=2.00)),
        ("UCX_SM_FF_DistillationAlembic_RetortFrontTop", mp.bm_cylinder((0.0, -2.65, 12.395), 1.65, 1.61, 8, "Z", radius2=0.80)),
        ("UCX_SM_FF_DistillationAlembic_RetortRearTop", mp.bm_cylinder((0.0, 2.65, 12.395), 1.65, 1.61, 8, "Z", radius2=0.80)),
        ("UCX_SM_FF_DistillationAlembic_MainStackHigh", mp.bm_cylinder((0.0, -6.20, 16.35), 1.18, 14.30, 8, "Z", radius2=1.02)),
        ("UCX_SM_FF_DistillationAlembic_SecStackHigh", mp.bm_cylinder((0.0, 7.20, 18.65), 1.02, 19.70, 8, "Z", radius2=0.82)),
    ] + da_rail_ucx
    _check_budget("SM_FF_DistillationAlembic", parts, limit=15000)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_DistillationAlembic",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((33.5, -38.0, 25.5)),
        target=Vector((0.0, 0.2, 13.5)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_DistillationAlembic.blend",
        fbx_out=EXPORT_DIR / "SM_FF_DistillationAlembic.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_DistillationAlembic_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_DistillationAlembic_512.png",
        cam_lens=44.0,
        texels_per_meter=0.30,
        sockets=sockets,
        qa_out=QA_T5_DIR / "QA_SM_FF_DistillationAlembic.png",
    )


# ---------------------------------------------------------------------------
# 3. SM_FF_AlchemicalBottler (Build_Packager_C / SM_Packager_01)
# ---------------------------------------------------------------------------

def build_alchemical_bottler() -> None:
    """
    Open-Arched Two-Story Alchemical Bottling Press (Build_Packager_C).
    Proxy Transform: loc=(0,0,0), rot=(0, 540, 0) Yaw=180 deg -> Blender=(-ax/100, +ay/100, az/100).
      - Belt In:   (0.0, -3.00, 1.00) [-Y]
      - Pipe In:   (0.0, -3.80, 3.75) [-Y]
      - Belt Out:  (0.0, +3.00, 1.00) [+Y]
      - Pipe Out:  (0.0, +3.50, 3.75) [+Y]
      - Power:     (-2.190, -0.480, 10.740)
      - Indicator: (-3.402, +0.744, 8.670)
      - Foot_01..Foot_04
      - VFX_Ventilation_Socket: (+1.65, -1.65, 9.85) -> UE [+165.0, +165.0, 985.0]
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, cyan, glass, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_ClearCisternGlass"],
        m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Basalt Plinth + Open-Arched Stone Arcade Corner Piers (wide side sightlines!)
    parts.append(_p("AB_Plinth", mp.bm_frustum(0.0, 0.90, 3.90, 3.60, 3.65, 3.35), basalt, col, 0.025))
    for sx in (-2.95, 2.95):
        for sy in (-2.55, 2.55):
            parts.append(_p(f"AB_Pier_{sx:.1f}_{sy:.1f}", mp.bm_box((sx, sy, 2.75), (1.05, 1.05, 3.70)), stone, col, 0.02))
        parts.append(_p(f"AB_SideArch_{sx:.1f}", mp.bm_arched_alcove_frame((sx, 0.0, 2.75), 3.40, 3.40, 0.92, 0.34, facing_axis="+X" if sx > 0 else "-X", segs=8), stone, col, 0.0))
        parts.append(_p(f"AB_SideRail_{sx:.1f}", mp.bm_box((sx + (0.28 if sx > 0 else -0.28), 0.0, 1.55), (0.08, 4.10, 0.09)), iron, col, 0.008))
    parts.append(_p("AB_MidDeck", mp.bm_box((0.0, 0.0, 4.72), (7.50, 6.50, 0.44)), mahog, col, 0.02))

    # 2. Static Carousel Pedestal, Central Column & Overhead Corking Nozzles (rotating turntable+phials split to SM_FF_AlchemicalBottler_Carousel!)
    parts.append(_p("AB_CarouselPedestal", mp.bm_cylinder((0.0, 0.0, 1.28), 1.55, 0.72, 16, "Z"), iron, col, 0.0))
    parts.append(_p("AB_CenterColumn", mp.bm_cylinder((0.0, 0.0, 3.25), 0.36, 2.40, 12, "Z"), m["M_FF_MithrilSteel"], col, 0.0))
    parts.append(_p("AB_CorkHead", mp.bm_cylinder((0.0, 0.0, 3.95), 1.15, 0.38, 12, "Z"), brass, col, 0.0))
    for k in range(6):
        th = math.radians(k * 60.0 + 30.0)
        fx, fy = 1.22 * math.cos(th), 1.22 * math.sin(th)
        parts.append(_p(f"AB_Nozzle_{k}", mp.bm_cylinder((fx, fy, 3.60), 0.09, 0.42, 8, "Z", radius2=0.05), copper, col, 0.0))

    # 3. Belt Bays (-Y In, +Y Out) & Curved Overhead Pipe Manifolds (Z=3.75 -> Vat Z=5.8)
    _add_belt_port_bay(parts, "AB_BeltIn", (0.0, -3.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.52, is_output=False)
    _add_belt_port_bay(parts, "AB_BeltOut", (0.0, +3.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.52, is_output=True)
    _add_pipe_port_collar(parts, "AB_PipeIn", (0.0, -3.80, 3.75), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=False)
    _add_pipe_port_collar(parts, "AB_PipeOut", (0.0, +3.50, 3.75), +1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=True)

    pip_in = mp.sample_cubic_bezier((0.0, -3.20, 3.75), (0.0, -2.55, 3.75), (0.0, -2.40, 5.55), (0.0, -1.75, 5.85), steps=6)
    parts.append(_p("AB_PipeInArch", mp.bm_curved_pipe(pip_in, 0.34, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    pip_out = mp.sample_cubic_bezier((0.0, +2.90, 3.75), (0.0, +2.45, 3.75), (0.0, +2.35, 5.55), (0.0, +1.75, 5.85), steps=6)
    parts.append(_p("AB_PipeOutArch", mp.bm_curved_pipe(pip_out, 0.34, segs=12, collar_indices=[0, 3, 6]), copper, col, 0.0))
    parts.append(_p("AB_ManifoldBracket", mp.bm_box((0.0, 0.0, 4.45), (1.35, 5.40, 0.42)), iron, col, 0.015))
    mp.add_handwheel_valve(parts, "AB_ValveIn", (0.58, -3.05, 3.75), "+X", 0.30, brass, iron, col)
    mp.add_handwheel_valve(parts, "AB_ValveOut", (-0.58, +2.85, 3.75), "-X", 0.30, brass, iron, col)

    # 4. Upper Riveted Copper Dosing Vat, Caged Sight Strips & Dedicated Brass Relief Vent Chimney
    parts.append(_p("AB_VatTank", mp.bm_cylinder((0.0, 0.0, 7.20), 2.32, 4.55, 20, "Z", radius2=2.06), copper, col, 0.0))
    parts.append(_p("AB_VatDome", mp.bm_cylinder((0.0, 0.0, 10.00), 2.06, 1.08, 20, "Z", radius2=0.72), m["M_FF_PatinaCopper"], col, 0.0))
    parts.append(_p("AB_VatFinial", mp.bm_cylinder((0.0, 0.0, 10.85), 0.34, 0.68, 10, "Z", radius2=0.08), gold, col, 0.0))
    for hz in (5.60, 7.25, 8.95):
        rh = 2.34 - (hz - 5.60) * 0.07
        parts.append(_p(f"AB_VatHoop_{hz:.1f}", mp.bm_tube_ring((0.0, 0.0, hz), rh + 0.10, rh - 0.08, 0.20, 20, "Z"), brass, col, 0.0))
    # Caged vertical sight-glass level strips on +/-X (slim glass + recessed cyan core + brass cage bars)
    for sx in (-2.28, 2.28):
        sgn = 1.0 if sx > 0 else -1.0
        parts.append(_p(f"AB_SightGlass_{sx:.1f}", mp.bm_cylinder((sx, 0.0, 7.25), 0.24, 2.85, 10, "Z"), glass, col, 0.0))
        parts.append(_p(f"AB_SightCore_{sx:.1f}", mp.bm_cylinder((sx, 0.0, 7.25), 0.13, 2.65, 8, "Z"), cyan, col, 0.0))
        for cz_s in (5.90, 7.25, 8.60):
            parts.append(_p(f"AB_SightCap_{sx:.1f}_{cz_s:.1f}", mp.bm_tube_ring((sx, 0.0, cz_s), 0.30, 0.18, 0.14, 10, "Z"), brass, col, 0.0))
        parts.append(_p(f"AB_SightGuard_{sx:.1f}", mp.bm_box((sx + sgn * 0.26, 0.0, 7.25), (0.06, 0.08, 2.80)), iron, col, 0.004))
    mp.add_pressure_gauge(parts, "AB_VatGaugeFront", (-2.26, -1.25, 6.90), "-X", 0.26, brass, gold, iron, col)

    # Dedicated Brass Steam-Relief Vent Chimney Stack (VFX_Ventilation_Socket @ (+1.65, -1.65, 9.85))
    vx, vy = 1.65, -1.65
    parts.append(_p("AB_VentBase", mp.bm_beam((0.95, -0.95, 7.20), (vx, vy, 7.20), 0.42, 0.42), iron, col, 0.01))
    parts.append(_p("AB_VentStack", mp.bm_cylinder((vx, vy, 8.05), 0.32, 3.25, 12, "Z", radius2=0.26), brass, col, 0.0))
    parts.append(_p("AB_VentCrown", mp.bm_cylinder((vx, vy, 9.65), 0.42, 0.34, 12, "Z", radius2=0.34), iron, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "AB_VentVoid", (vx, vy, 9.81), 0.24, "Z", col, thickness=0.06, segments=10, mat_void=void)

    # Upper railed deck apron leaving East/West (+/-X) open for 4m snapped walkways + Rear-West (+Y) ladder gate
    ab_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    mp.add_catwalk_railing(
        parts, "AB_UpperRailS", [(-3.45, -2.95, 4.94), (3.45, -2.95, 4.94)], iron, col, height=0.88, closed=False,
        ucx_out=ab_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalBottler",
    )
    mp.add_catwalk_railing(
        parts, "AB_UpperRailN", [(-2.14, +2.95, 4.94), (3.45, +2.95, 4.94)], iron, col, height=0.88, closed=False,
        ucx_out=ab_ucx_bmeshes, ucx_mesh_name="SM_FF_AlchemicalBottler",
    )
    # Full-height Rear-West (+Y output face) climbing ladder on corner stone pier (X=-2.80, Y=+3.66, Z=0.00..5.82)
    # Clear of +/-X snapped walkways (Y=[-2,+2]), adjacent 8m Bottlers, BeltOut (X=[-1.21,+1.21]), and PipeOut!
    lad_iron = bmesh.new()
    lad_brass = bmesh.new()
    for sx_l in (-3.12, -2.48):
        mp._append_bm(lad_iron, mp.bm_box((sx_l, 3.66, 2.91), (0.08, 0.08, 5.82)))
        for zb, y_wall in ((0.45, 3.40), (1.45, 3.02), (2.75, 3.02), (4.10, 3.02), (4.79, 3.25)):
            mp._append_bm(lad_iron, mp.bm_beam((sx_l, 3.66, zb), (sx_l, y_wall, zb), 0.07, 0.07))
        # Diagonal iron knee braces tucked directly under the stiles supporting the landing apron
        mp._append_bm(lad_iron, mp.bm_beam((sx_l, 3.05, 3.85), (sx_l, 3.52, 4.66), 0.11, 0.11))
    # Visual corner bollard post at (-3.45, +2.95) (visual-only, no extra UCX so Pioneer has full 1.54m top exit)
    mp._append_bm(lad_iron, mp.bm_box((-3.45, 2.95, 5.38), (0.09, 0.09, 0.88)))
    # Top & mid safety return grab-rails framing the open rooftop ladder gate
    mp._append_bm(lad_iron, mp.bm_beam((-3.12, 3.66, 5.82), (-3.45, 2.95, 5.82), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((-2.48, 3.66, 5.82), (-2.14, 2.95, 5.82), 0.075, 0.075))
    mp._append_bm(lad_iron, mp.bm_beam((-3.12, 3.66, 5.38), (-3.45, 2.95, 5.38), 0.06, 0.06))
    mp._append_bm(lad_iron, mp.bm_beam((-2.48, 3.66, 5.38), (-2.14, 2.95, 5.38), 0.06, 0.06))
    # 13 solid brass rungs from Z=0.30m to Z=4.74m
    n_rungs = 13
    for i_r in range(n_rungs):
        rz = 0.30 + i_r * ((4.74 - 0.30) / (n_rungs - 1))
        mp._append_bm(lad_brass, mp.bm_cylinder((-2.80, 3.66, rz), 0.032, 0.64, 6, "X"))
    # Brass threshold trim & gate post finial caps
    mp._append_bm(lad_brass, mp.bm_box((-2.80, 3.57, 4.89), (1.22, 0.06, 0.10)))
    for gx_f in (-3.45, -2.14):
        mp._append_bm(lad_brass, mp.bm_box((gx_f, 2.95, 5.84), (0.13, 0.13, 0.14)))
        mp._append_bm(lad_brass, mp.bm_cylinder((gx_f, 2.95, 5.96), 0.07, 0.10, 8, "Z", radius2=0.035))
    bmesh.ops.recalc_face_normals(lad_iron, faces=lad_iron.faces)
    bmesh.ops.recalc_face_normals(lad_brass, faces=lad_brass.faces)
    parts.append(_p("AB_LadderIron", lad_iron, iron, col, bevel=0.0, smooth=False))
    parts.append(_p("AB_LadderRungsBrass", lad_brass, brass, col, bevel=0.0, smooth=False))
    parts.append(_p("AB_LadderLanding", mp.bm_box((-2.80, 3.42, 4.79), (1.20, 0.36, 0.30)), mahog, col, 0.012))

    # 5. Braced Power Truss (-2.190, -0.480, 10.740) & Indicator Arm (-3.402, +0.744, 8.670)
    _add_power_truss(parts, "AB_Power", (-2.190, -0.480, 10.740), 4.94, (-1.60, -0.48, 8.95), iron, copper, brass, col)
    parts.append(_p("AB_IndArm", mp.bm_beam((-3.402, 0.744, 8.62), (-1.95, 0.65, 7.65), 0.18, 0.18), iron, col, 0.01))
    parts.append(_p("AB_IndStrut", mp.bm_beam((-3.402, 0.744, 8.62), (-2.12, 0.65, 5.60), 0.18, 0.18), iron, col, 0.01))
    parts.append(_p("AB_IndPad", mp.bm_cylinder((-3.402, 0.744, 8.60), 0.22, 0.12, 10, "Z"), gold, col, 0.0))

    sockets = [
        ("Foot_01", (3.60, -2.00, 1.00)),
        ("Foot_02", (3.60, 2.00, 1.00)),
        ("Foot_03", (-3.60, 2.00, 1.00)),
        ("Foot_04", (-3.60, -2.00, 1.00)),
        ("VFX_Ventilation_Socket", (1.65, -1.65, 9.85)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_AlchemicalBottler_01", (0.0, 0.0, 2.47), (7.50, 6.50, 4.94)),
        ("UCX_SM_FF_AlchemicalBottler_Plinth", (0.0, 0.0, 0.45), (7.60, 7.16, 0.90)),
        ("UCX_SM_FF_AlchemicalBottler_LadderWall", (-2.80, 3.42, 2.47), (1.20, 0.36, 4.94)),
        ("UCX_SM_FF_AlchemicalBottler_02", (0.0, 0.0, 8.20), (4.8, 4.8, 6.52)),
    ]
    _check_budget("SM_FF_AlchemicalBottler", parts)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AlchemicalBottler",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ab_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((13.5, -14.8, 11.2)),
        target=Vector((0.0, 0.0, 5.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AlchemicalBottler.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AlchemicalBottler.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_AlchemicalBottler_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_AlchemicalBottler_512.png",
        cam_lens=45.0,
        texels_per_meter=0.40,
        sockets=sockets,
        qa_out=QA_T5_DIR / "QA_SM_FF_AlchemicalBottler.png",
    )


# ---------------------------------------------------------------------------
# 4. SM_FF_AetherCombustionEngine (Build_GeneratorFuel_C / SM_GeneratorFuel_01)
# ---------------------------------------------------------------------------

def build_aether_combustion_engine() -> None:
    """
    Monumental Quad-Cylinder Radial Aether Combustion Engine (Build_GeneratorFuel_C).
    Identity Proxy -> Blender=(ax/100, -ay/100, az/100).
      - Pipe In:   (0.0, +8.602, 1.75) [+Y]
      - Power:     (-0.001, -5.384, 9.197)
      - Indicator: (-1.387, +5.176, 5.414)
      - Foot_01..Foot_08
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mahog, gold, sun_glow, void, ember = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_SunGoldGlow"],
        m["M_FF_PortVoid"],
        m["M_FF_EmberGlow"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Chamfered Cruciform & Octagonal Dressed-Stone Engine Plinth spanning all 8 leg sockets
    parts.append(_p("ACE_OctPlinth", mp.bm_frustum(0.0, 1.35, 7.75, 7.75, 7.20, 7.20), basalt, col, 0.035))
    parts.append(_p("ACE_SouthArm", mp.bm_frustum(0.0, 2.25, 3.95, 2.55, 3.70, 2.35, cx=0.0, cy=-7.35), basalt, col, 0.03))
    for sx in (-2.95, 2.95):
        parts.append(_p(f"ACE_FrontPier_{sx:+.1f}", mp.bm_frustum(0.0, 2.25, 0.92, 1.55, 0.78, 1.38, cx=sx, cy=8.28), basalt, col, 0.03))
    parts.append(_p("ACE_PipeBayApron", mp.bm_box((0.0, 7.80, 0.18), (4.10, 1.65, 0.36)), basalt, col, 0.02))
    parts.append(_p("ACE_EastWestArm", mp.bm_frustum(0.0, 2.25, 9.95, 3.70, 9.75, 3.45), basalt, col, 0.03))
    parts.append(_p("ACE_UpperMasonry", mp.bm_frustum(1.35, 3.95, 7.05, 7.05, 6.60, 6.60), stone, col, 0.03))
    parts.append(_p("ACE_PipeArch", mp.bm_arched_alcove_frame((0.0, 7.12, 1.85), 2.10, 2.15, 0.50, 0.28, facing_axis="+Y", segs=8), stone, col, 0.0))
    # Buttress pilasters at all 8 corner-shoulder anchors
    for sx in (-6.50, 6.50):
        for sy in (-2.90, 2.90):
            parts.append(_p(f"ACE_ButtEW_{sx:.1f}_{sy:.1f}", mp.bm_box((sx, sy, 2.05), (0.85, 0.85, 3.65)), stone, col, 0.0, smooth=False))
    for sy in (-6.50, 6.50):
        for sx in (-2.90, 2.90):
            parts.append(_p(f"ACE_ButtNS_{sx:.1f}_{sy:.1f}", mp.bm_box((sx, sy, 2.05), (0.85, 0.85, 3.65)), stone, col, 0.0, smooth=False))

    # Perimeter Mahogany & Iron Maintenance Catwalk Deck (Z=4.05m) + Full Safety Railings + Access Ladder
    parts.append(_p("ACE_CatwalkDeck", mp.bm_frustum(3.92, 4.25, 7.35, 7.35, 7.35, 7.35), mahog, col, 0.02))
    # Octagonal gallery handrails split at 4 cardinal 4.08m boarding gates ([-2.04, +2.04]) matching 4m snapped walkways
    ch = 7.12 * 0.24
    h = 7.12
    g = 2.04
    ace_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    for ctag, cpts in (
        ("SW", [(-g, -h, 4.25), (-h + ch, -h, 4.25), (-h, -h + ch, 4.25), (-h, -g, 4.25)]),
        ("SE", [(+g, -h, 4.25), (+h - ch, -h, 4.25), (+h, -h + ch, 4.25), (+h, -g, 4.25)]),
        ("NE", [(+h, +g, 4.25), (+h, +h - ch, 4.25), (+h - ch, +h, 4.25), (+g, +h, 4.25)]),
        ("NW", [(-g, +h, 4.25), (-h + ch, +h, 4.25), (-h, +h - ch, 4.25), (-h, +g, 4.25)]),
    ):
        mp.add_catwalk_railing(
            parts, f"ACE_CatwalkRail_{ctag}", cpts, iron, col, height=0.96, closed=False,
            ucx_out=ace_ucx_bmeshes, ucx_mesh_name="SM_FF_AetherCombustionEngine",
        )
    _add_ladder_run(parts, "ACE_FrontLadder", (-4.55, 7.18, 0.85), 3.45, "+Y", iron, col)

    # Arched glowing furnace grates on the lower +/-X & -Y plinth shoulders
    _add_furnace_alcove(parts, "ACE_GrateN", (0.0, -7.20, 2.35), 1.65, 1.75, "-Y", stone, iron, ember, void, col)
    _add_furnace_alcove(parts, "ACE_GrateW", (-7.20, 0.0, 2.35), 1.65, 1.75, "-X", stone, iron, ember, void, col)
    _add_furnace_alcove(parts, "ACE_GrateE", (7.20, 0.0, 2.35), 1.65, 1.75, "+X", stone, iron, ember, void, col)

    # 2. Central Glowing Sun-Gold Combustion Chamber & Banded Masonry/Iron Chimney Flue (Z=4.2..26.20m)
    parts.append(_p("ACE_CoreBase", mp.bm_cylinder((0.0, 0.0, 5.45), 3.55, 2.40, 16, "Z"), stone, col, 0.0))
    parts.append(_p("ACE_CoreGlow", mp.bm_cylinder((0.0, 0.0, 7.70), 3.42, 2.25, 16, "Z"), sun_glow, col, 0.0))
    parts.append(_p("ACE_CoreCollarBot", mp.bm_tube_ring((0.0, 0.0, 6.58), 3.68, 3.20, 0.34, 16, "Z"), brass, col, 0.0))
    parts.append(_p("ACE_CoreCollarTop", mp.bm_tube_ring((0.0, 0.0, 8.85), 3.68, 3.20, 0.34, 16, "Z"), brass, col, 0.0))
    for k in range(8):
        th = math.radians(k * 45.0)
        parts.append(_p(f"ACE_CoreCage_{k}", mp.bm_box((3.56 * math.cos(th), 3.56 * math.sin(th), 7.70), (0.34, 0.34, 2.30), (0.0, 0.0, k * 45.0)), iron, col, 0.0, smooth=False))
    parts.append(_p("ACE_BoilerDrum", mp.bm_cylinder((0.0, 0.0, 12.80), 3.25, 7.60, 16, "Z", radius2=2.25), copper, col, 0.0))
    for hz_b, rb_b in ((10.6, 3.12), (13.4, 2.86), (16.0, 2.45)):
        parts.append(_p(f"ACE_BoilerHoop_{hz_b:.0f}", mp.bm_tube_ring((0.0, 0.0, hz_b), rb_b + 0.16, rb_b - 0.10, 0.28, 16, "Z"), brass, col, 0.0))
    parts.append(_p("ACE_FlueLower", mp.bm_cylinder((0.0, 0.0, 18.80), 2.15, 4.60, 16, "Z", radius2=1.82), stone, col, 0.0))
    parts.append(_p("ACE_FlueStack", mp.bm_cylinder((0.0, 0.0, 23.20), 1.82, 4.80, 16, "Z", radius2=1.48), iron, col, 0.0))
    parts.append(_p("ACE_FlueCrown", mp.bm_cylinder((0.0, 0.0, 25.80), 2.02, 0.80, 16, "Z", radius2=1.52), brass, col, 0.0))
    mp.add_pipe_port_void_disc(parts, "ACE_FlueVoid", (0.0, 0.0, 26.16), 1.32, "Z", col, thickness=0.14, segments=14, mat_void=void)

    # 3. Four Radial Aether Combustion Cylinders w/ PROUD Mullioned Ember Windows + Curved Copper Manifolds!
    for ix, sx in enumerate((-4.35, 4.35)):
        for iy, sy in enumerate((-4.35, 4.35)):
            tag = f"{ix}_{iy}"
            parts.append(_p(f"ACE_CylBase_{tag}", mp.bm_cylinder((sx, sy, 8.10), 1.82, 7.70, 16, "Z"), iron, col, 0.0))
            parts.append(_p(f"ACE_CylFinLo_{tag}", mp.bm_tube_ring((sx, sy, 5.55), 1.98, 1.74, 0.26, 16, "Z"), copper, col, 0.0))
            parts.append(_p(f"ACE_CylFinMid_{tag}", mp.bm_tube_ring((sx, sy, 9.65), 1.98, 1.74, 0.26, 16, "Z"), brass, col, 0.0))
            parts.append(_p(f"ACE_CylHead_{tag}", mp.bm_cylinder((sx, sy, 12.55), 2.04, 1.25, 16, "Z", radius2=1.28), brass, col, 0.0))
            # PROUD Ember Combustion Sight Ring (r=1.88 > 1.82 cylinder body!) + vertical wrought-iron cage bars
            parts.append(_p(f"ACE_CylEmber_{tag}", mp.bm_cylinder((sx, sy, 7.60), 1.88, 1.35, 16, "Z"), ember, col, 0.0))
            parts.append(_p(f"ACE_CylBezelTop_{tag}", mp.bm_tube_ring((sx, sy, 8.32), 2.02, 1.78, 0.20, 16, "Z"), brass, col, 0.0))
            parts.append(_p(f"ACE_CylBezelBot_{tag}", mp.bm_tube_ring((sx, sy, 6.88), 2.02, 1.78, 0.20, 16, "Z"), brass, col, 0.0))
            for kb in range(6):
                th_b = math.radians(kb * 60.0 + 15.0)
                bx, by = sx + 1.94 * math.cos(th_b), sy + 1.94 * math.sin(th_b)
                parts.append(_p(f"ACE_CylBar_{tag}_{kb}", mp.bm_box((bx, by, 7.60), (0.14, 0.14, 1.48), (0.0, 0.0, kb * 60.0 + 15.0)), iron, col, 0.0, smooth=False))
            # Curved Multi-Segment Copper Exhaust Manifold into central Boiler Dome
            ex_pts = mp.sample_cubic_bezier(
                (sx, sy, 13.05),
                (sx, sy, 16.40),
                (sx * 0.44, sy * 0.44, 16.40),
                (sx * 0.44, sy * 0.44, 17.60),
                steps=6,
            )
            parts.append(_p(f"ACE_ExhCurve_{tag}", mp.bm_curved_pipe(ex_pts, 0.44, segs=10, collar_indices=[0, 3, 6]), copper, col, 0.0))
            # Outer Pressure Gauge seated cleanly on embedded brass mounting boss (0 floating gap)
            g_ax = "+X" if sx > 0 else "-X"
            g_sgn = 1.0 if sx > 0 else -1.0
            parts.append(_p(f"ACE_CylGaugeBoss_{tag}", mp.bm_cylinder((sx + g_sgn * 1.80, sy, 9.05), 0.18, 0.32, 10, "X"), brass, col, 0.0))
            mp.add_pressure_gauge(parts, f"ACE_CylGauge_{tag}", (sx + g_sgn * 1.92, sy, 9.05), g_ax, 0.26, brass, gold, iron, col)

    # 4. Pillow-Block Pedestals for Twin Spoked Brass Side Flywheels (wheels+gears split to SM_FF_AetherCombustionEngine_Flywheels!)
    for sx in (-6.75, 6.75):
        parts.append(_p(f"ACE_FlyPillow_{sx:.1f}", mp.bm_box((sx * 0.85, 0.0, 5.20), (1.35, 1.85, 1.95)), iron, col, 0.015))
        parts.append(_p(f"ACE_FlyCollar_{sx:.1f}", mp.bm_cylinder((sx * 0.85, 0.0, 6.50), 0.56, 1.45, 12, "X"), brass, col, 0.0))

    # 5. Pipe Intake (0.0, +8.602, 1.75) + Valve/Gauge + Power Truss (-0.001, -5.384, 9.197) + Indicator (-1.387, +5.176, 5.414)
    _add_pipe_port_collar(parts, "ACE_PipeIn", (0.0, 8.602, 1.75), +1.0, copper, brass, iron, void, col, neck_len=1.80, is_output=False)
    mp.add_handwheel_valve(parts, "ACE_InValve", (0.76, 7.80, 1.75), "+X", 0.36, brass, iron, col)
    mp.add_pressure_gauge(parts, "ACE_InGauge", (-0.46, 7.80, 1.75), "-X", 0.26, brass, gold, iron, col)
    _add_power_truss(parts, "ACE_Power", (-0.001, -5.384, 9.197), 4.25, (0.0, -3.40, 8.15), iron, copper, brass, col)
    parts.append(_p("ACE_IndArm", mp.bm_beam((-1.387, 5.176, 5.36), (-1.387, 3.45, 4.25), 0.22, 0.22), iron, col, 0.01))
    parts.append(_p("ACE_IndStrut", mp.bm_beam((-1.387, 5.176, 5.36), (-1.85, 5.176, 4.25), 0.16, 0.16), iron, col, 0.01))
    parts.append(_p("ACE_IndPad", mp.bm_cylinder((-1.387, 5.176, 5.34), 0.24, 0.14, 10, "Z"), gold, col, 0.0))

    sockets = [
        ("Foot_01", (3.00, 9.50, 0.80)),
        ("Foot_02", (-3.00, 9.50, 0.80)),
        ("Foot_03", (-9.734, 2.80, 0.80)),
        ("Foot_04", (-9.734, -2.80, 0.80)),
        ("Foot_05", (9.734, 2.80, 0.80)),
        ("Foot_06", (9.734, -2.80, 0.80)),
        ("Foot_07", (2.983, -9.540, 0.80)),
        ("Foot_08", (-2.974, -9.540, 0.80)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_AetherCombustionEngine_01", (0.0, 0.0, 2.125), (14.6, 14.6, 4.25)),
        ("UCX_SM_FF_AetherCombustionEngine_02", (0.0, 0.0, 15.10), (7.2, 7.2, 21.7)),
        ("UCX_SM_FF_AetherCombustionEngine_03", (0.0, -8.40, 1.12), (7.6, 3.0, 2.24)),
        ("UCX_SM_FF_AetherCombustionEngine_04", (-8.40, 0.0, 1.12), (2.96, 6.8, 2.24)),
        ("UCX_SM_FF_AetherCombustionEngine_05", (8.40, 0.0, 1.12), (2.96, 6.8, 2.24)),
        ("UCX_SM_FF_AetherCombustionEngine_06", (-2.95, 8.28, 1.12), (1.8, 3.0, 2.24)),
        ("UCX_SM_FF_AetherCombustionEngine_07", (2.95, 8.28, 1.12), (1.8, 3.0, 2.24)),
    ]
    for ci, (cx_c, cy_c) in enumerate(((-4.35, -4.35), (-4.35, 4.35), (4.35, -4.35), (4.35, 4.35)), start=1):
        ace_ucx_bmeshes.append((f"UCX_SM_FF_AetherCombustionEngine_Cyl{ci:02d}", mp.bm_cylinder((cx_c, cy_c, 8.75), 1.88, 9.00, 8, "Z")))
    _check_budget("SM_FF_AetherCombustionEngine", parts)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherCombustionEngine",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ace_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((30.0, -33.0, 24.0)),
        target=Vector((0.0, 0.0, 10.5)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AetherCombustionEngine.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AetherCombustionEngine.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_AetherCombustionEngine_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_AetherCombustionEngine_512.png",
        cam_lens=44.0,
        texels_per_meter=0.25,
        sockets=sockets,
        qa_out=QA_T5_DIR / "QA_SM_FF_AetherCombustionEngine.png",
    )


# ---------------------------------------------------------------------------
# 5. SM_FF_GrandGlassCistern (Build_IndustrialTank_C / SM_IndustrialFluidContainer)
# ---------------------------------------------------------------------------

def build_grand_glass_cistern() -> None:
    """
    Monumental Grand Alchemical Glass Conservatory Cistern (Build_IndustrialTank_C).
    Identity Proxy -> Blender=(ax/100, -ay/100, az/100).
      - Pipe Any0: (0.0, -6.00, 1.75) [-Y]
      - Pipe Any1: (0.0, +6.00, 1.75) [+Y]
      - Foot_01..Foot_04
    """
    col, m = _setup_scene()
    fluid_mats = mp.ensure_cistern_fluid_materials()
    basalt, stone, iron, copper, brass, mahog, gold, cyan, void = (
        m["M_FF_DarkBasalt"],
        m["M_FF_DressedStone"],
        m["M_FF_WroughtIron"],
        m["M_FF_Copper"],
        m["M_FF_Brass"],
        m["M_FF_Mahogany"],
        m["M_FF_SunGold"],
        m["MI_FF_ArcaneCyanGlow"],
        m["M_FF_PortVoid"],
    )
    cis_glass = fluid_mats["M_FF_ClearCisternGlass"]
    parts: list[bpy.types.Object] = []

    # 1. Buttressed Octagonal Basalt & Dressed Stone Plinth (Z=0..2.75m)
    parts.append(_p("GGC_PlinthLower", mp.bm_frustum(0.0, 1.25, 6.50, 6.50, 6.10, 6.10), basalt, col, 0.035))
    parts.append(_p("GGC_StoneDeck", mp.bm_frustum(1.25, 2.65, 5.82, 5.82, 5.58, 5.58), stone, col, 0.03))
    parts.append(_p("GGC_BasinBed", mp.bm_cylinder((0.0, 0.0, 2.74), 4.86, 0.22, 16, "Z"), basalt, col, 0.0))
    parts.append(_p("GGC_DeckCornice", mp.bm_tube_ring((0.0, 0.0, 2.72), 5.65, 4.85, 0.34, 16, "Z"), brass, col, 0.0))
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        bx, by = 5.65 * math.cos(th), 5.65 * math.sin(th)
        parts.append(_p(f"GGC_PlinthPier_{k}", mp.bm_box((bx, by, 1.45), (0.85, 0.85, 2.55), (0.0, 0.0, k * 45.0 + 22.5)), stone, col, 0.02))

    # 2. Internal Hydraulic Diffuser, Central Copper Standpipe, Ribbed Brass Baffle Coil & Top Agitator
    # (Dynamic liquid, wave surface, gas mist & separate outer glass shell SM_FF_GrandGlassCistern_Glass attach at runtime!)
    parts.append(_p("GGC_CenterDiffuser", mp.bm_cylinder((0.0, 0.0, 3.65), 2.10, 2.00, 14, "Z", radius2=1.45), copper, col, 0.0))
    parts.append(_p("GGC_InnerStandpipe", mp.bm_cylinder((0.0, 0.0, 6.72), 0.34, 5.75, 12, "Z", radius2=0.34), copper, col, 0.0))
    parts.append(_p("GGC_InnerBaffleCoil", mp.bm_coil_spring((0.0, 0.0, 6.65), 1.95, 0.16, 5.20, turns=3.0, steps_per_turn=14, wire_sides=6, axis="Z"), brass, col, 0.0))
    for sz in (5.00, 8.00):
        parts.append(_p(f"GGC_CoilBraceX_{sz:.0f}", mp.bm_beam((-1.92, 0.0, sz), (+1.92, 0.0, sz), 0.12, 0.12), brass, col, 0.0))
        parts.append(_p(f"GGC_CoilBraceY_{sz:.0f}", mp.bm_beam((0.0, -1.92, sz), (0.0, +1.92, sz), 0.12, 0.12), brass, col, 0.0))
    parts.append(_p("GGC_TopAgitator", mp.bm_cylinder((0.0, 0.0, 9.75), 2.15, 0.72, 14, "Z", radius2=1.55), iron, col, 0.0))

    # 3. 8 Conservatory Wrought-Iron & Brass Mullions, 3 Tension Hoops & Lower X-Bracing
    mull_r_bot = 5.45
    mull_r_top = 4.98
    rib_pts_bot: list[tuple[float, float, float]] = []
    rib_pts_mid: list[tuple[float, float, float]] = []
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        cx, cy = math.cos(th), math.sin(th)
        p_b = (cx * mull_r_bot, cy * mull_r_bot, 2.70)
        p_m = (cx * 5.08, cy * 5.08, 5.25)
        p_t = (cx * mull_r_top, cy * mull_r_top, 9.65)
        rib_pts_bot.append(p_b)
        rib_pts_mid.append(p_m)
        parts.append(_p(f"GGC_RibLo_{k}", mp.bm_beam(p_b, p_m, 0.34, 0.34), iron, col, 0.012))
        parts.append(_p(f"GGC_RibHi_{k}", mp.bm_beam(p_m, p_t, 0.30, 0.30), iron, col, 0.012))
        # Raised brass standing-seam rib arching over the Patina-Copper dome
        seam_pts = mp.sample_cubic_bezier(p_t, (cx * 4.50, cy * 4.50, 11.15), (cx * 2.50, cy * 2.50, 11.75), (cx * 1.45, cy * 1.45, 11.95), steps=5)
        parts.append(_p(f"GGC_DomeSeam_{k}", mp.bm_curved_pipe(seam_pts, 0.14, segs=8), brass, col, 0.0))

    # Diagonal wrought-iron filigree X-bracing across lower gallery bay (Z=2.7..5.25m)
    xb_bm = bmesh.new()
    for k in range(8):
        kn = (k + 1) % 8
        mp._append_bm(xb_bm, mp.bm_beam(rib_pts_bot[k], rib_pts_mid[kn], 0.10, 0.10))
        mp._append_bm(xb_bm, mp.bm_beam(rib_pts_bot[kn], rib_pts_mid[k], 0.10, 0.10))
    bmesh.ops.recalc_face_normals(xb_bm, faces=xb_bm.faces)
    parts.append(_p("GGC_LowerXBracing", xb_bm, iron, col, bevel=0.0, smooth=False))

    for hz, rad in ((4.90, 5.12), (7.20, 5.04), (9.35, 4.98)):
        parts.append(_p(f"GGC_Hoop_{hz:.1f}", mp.bm_tube_ring((0.0, 0.0, hz), rad + 0.16, rad - 0.12, 0.24, 16, "Z"), brass, col, 0.0))

    # 4. Wrap-Around Upper Inspection Catwalk Gallery (Z=9.4m) + Full Railings (open at +X ladder) + Caged Vertical Ladder
    parts.append(_p("GGC_CatwalkRing", mp.bm_tube_ring((0.0, 0.0, 9.48), 6.18, 4.90, 0.24, 16, "Z"), mahog, col, 0.0))
    ggc_ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    rail_pts = []
    for k in range(1, 16):
        th = 2.0 * math.pi * k / 16.0
        rail_pts.append((6.06 * math.cos(th), 6.06 * math.sin(th), 9.60))
    mp.add_catwalk_railing(
        parts, "GGC_CatwalkRail", rail_pts, iron, col, height=0.92, closed=False,
        ucx_out=ggc_ucx_bmeshes, ucx_mesh_name="SM_FF_GrandGlassCistern",
    )
    for k in range(8):
        th = math.radians(k * 45.0)
        cx, cy = math.cos(th), math.sin(th)
        parts.append(_p(f"GGC_CatKnee_{k}", mp.bm_beam((cx * 5.05, cy * 5.05, 8.20), (cx * 6.00, cy * 6.00, 9.40), 0.16, 0.16), iron, col, 0.008))
    _add_ladder_run(parts, "GGC_ServiceLadder", (6.24, 0.0, 0.65), 9.05, "+X", iron, col)

    # 5. Standing-Seam Cupola Dome, Glazed Lantern Cupola & Curved Copper Relief Horns
    parts.append(_p("GGC_Cupola", mp.bm_cylinder((0.0, 0.0, 10.75), 4.92, 1.95, 16, "Z", radius2=1.85), m["M_FF_PatinaCopper"], col, 0.0))
    parts.append(_p("GGC_LanternGlass", mp.bm_tube_ring((0.0, 0.0, 12.40), 1.52, 1.38, 1.35, 12, "Z"), cis_glass, col, 0.0))
    parts.append(_p("GGC_LanternGlow", mp.bm_cylinder((0.0, 0.0, 12.40), 0.92, 1.25, 10, "Z"), cyan, col, 0.0))
    parts.append(_p("GGC_LanternCap", mp.bm_cylinder((0.0, 0.0, 13.45), 1.75, 0.92, 12, "Z", radius2=0.35), gold, col, 0.0))
    parts.append(_p("GGC_Finial", mp.bm_cylinder((0.0, 0.0, 14.35), 0.18, 1.05, 8, "Z", radius2=0.04), gold, col, 0.0))
    for sx_h in (-1.0, 1.0):
        horn_pts = mp.sample_cubic_bezier((sx_h * 1.45, 0.0, 12.05), (sx_h * 2.35, 0.0, 12.75), (sx_h * 2.55, 0.0, 11.45), (sx_h * 2.55, 0.0, 10.65), steps=6)
        parts.append(_p(f"GGC_ReliefHorn_{sx_h:.0f}", mp.bm_curved_pipe(horn_pts, 0.20, segs=10, collar_indices=[0, 3]), copper, col, 0.0))

    # 6. Opposite Arched Masonry Pipe Portals + Brass Pipe Collars + Shutoff Handwheels & Gauges
    for tag, py_port, out_s, ax_face in (("PipeAny0", -6.00, -1.0, "-Y"), ("PipeAny1", +6.00, +1.0, "+Y")):
        parts.append(_p(f"GGC_Portal_{tag}", mp.bm_arched_alcove_frame((0.0, py_port - out_s * 0.48, 1.75), 1.55, 2.05, 0.95, 0.34, facing_axis=ax_face, segs=6), stone, col, 0.0))
        _add_pipe_port_collar(parts, f"GGC_{tag}", (0.0, py_port, 1.75), out_s, copper, brass, iron, void, col, neck_len=1.05)
        mp.add_handwheel_valve(parts, f"GGC_Valve_{tag}", (0.78, py_port - out_s * 0.55, 1.75), "+X", 0.34, brass, iron, col)
        mp.add_pressure_gauge(parts, f"GGC_Gauge_{tag}", (-0.76, py_port - out_s * 0.55, 2.20), "-X", 0.26, brass, gold, iron, col)

    sockets = [
        ("Foot_01", (4.40, -4.40, 0.80)),
        ("Foot_02", (-4.40, -4.40, 0.80)),
        ("Foot_03", (-4.40, 4.40, 0.80)),
        ("Foot_04", (4.40, 4.40, 0.80)),
    ]
    ucx_boxes = [
        ("UCX_SM_FF_GrandGlassCistern_01", (0.0, 0.0, 1.35), (12.8, 12.8, 2.7)),
    ]
    ggc_ucx_bmeshes.append(("UCX_SM_FF_GrandGlassCistern_Body", mp.bm_cylinder((0.0, 0.0, 8.00), 4.95, 10.80, 12, "Z")))
    ggc_ucx_bmeshes.append(("UCX_SM_FF_GrandGlassCistern_Ring", mp.bm_cylinder((0.0, 0.0, 9.48), 6.18, 0.24, 12, "Z")))
    _check_budget("SM_FF_GrandGlassCistern", parts)
    skip_icons = "--skip-icons" in sys.argv
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GrandGlassCistern",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ggc_ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((22.0, -23.5, 16.5)),
        target=Vector((0.0, 0.0, 6.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_GrandGlassCistern.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GrandGlassCistern.fbx",
        icon_256=None if skip_icons else ICON_DIR / "T_Icon_GrandGlassCistern_256.png",
        icon_512=None if skip_icons else ICON_DIR / "T_Icon_GrandGlassCistern_512.png",
        cam_lens=44.0,
        texels_per_meter=0.30,
        sockets=sockets,
        qa_out=QA_T5_DIR / "QA_SM_FF_GrandGlassCistern.png",
    )

    # Separate outer conservatory glass cylinder (RM_NONE translucent glass + sort priority=2)
    mp.export_simple_auxiliary_mesh(
        mesh_name="SM_FF_GrandGlassCistern_Glass",
        bm=mp.bm_open_cylinder((0.0, 0.0, 6.31), radius=4.86, depth=6.98, segments=24, axis="Z", uv_scale_u=4.0, uv_scale_v=2.0),
        mat_name="M_FF_ClearCisternGlass",
        blend_out=BLEND_DIR / "SM_FF_GrandGlassCistern_Glass.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GrandGlassCistern_Glass.fbx",
        cam_loc=Vector((18.0, -19.0, 12.0)),
        target=Vector((0.0, 0.0, 6.3)),
        lights=MACHINE_LIGHTS,
        smooth=True,
        sharp_angle_deg=45.0,
        recalc_normals=False,
        texels_per_meter=0.35,
    )


def build_cistern_fluid_meshes() -> None:
    """Export normalized R=1.0m dynamic liquid, wave meniscus & gas mist primitives shared across cisterns."""
    specs = [
        (
            "SM_FF_CisternLiquidBody",
            lambda: mp.bm_cylinder((0.0, 0.0, 0.50), 1.0, 1.0, 24, "Z"),
            "M_FF_CisternLiquid",
            True,
        ),
        (
            "SM_FF_CisternWaveSurface",
            lambda: mp.bm_planar_disc((0.0, 0.0, 0.0), 1.0, segments=24, rings=5, axis="Z"),
            "M_FF_CisternLiquid",
            False,
        ),
        (
            "SM_FF_CisternGasLayer",
            lambda: mp.bm_planar_disc((0.0, 0.0, 0.0), 1.0, segments=24, rings=2, axis="Z"),
            "M_FF_CisternGas",
            False,
        ),
    ]
    for mesh_name, bm_fn, mat_name, recalc in specs:
        mp.export_simple_auxiliary_mesh(
            mesh_name=mesh_name,
            bm=bm_fn(),
            mat_name=mat_name,
            blend_out=BLEND_DIR / f"{mesh_name}.blend",
            fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
            cam_loc=Vector((3.2, -3.4, 2.2)),
            target=Vector((0.0, 0.0, 0.35)),
            lights=MACHINE_LIGHTS,
            smooth=True,
            sharp_angle_deg=45.0,
            recalc_normals=recalc,
            texels_per_meter=0.50,
        )


def build_t5_animated_submeshes() -> None:
    """Export all Tier 5 animated kinetic sub-meshes pivoted cleanly at their local rotation/stroke origins."""
    # 1. SM_FF_LeyLineExtractor_Beam (pivot at Blender (0.0, 1.65, 16.05), rocks around X)
    col, m = _setup_scene()
    mahog, brass, iron, gold = m["M_FF_Mahogany"], m["M_FF_Brass"], m["M_FF_WroughtIron"], m["M_FF_SunGold"]
    py, pz = 1.65, 16.05
    parts = [
        _p("LLEB_WalkerBeam", mp.bm_box((0.0, 2.15 - py, 16.05 - pz), (0.58, 4.65, 0.54)), mahog, col, 0.015),
        _p("LLEB_HorseheadArm", mp.bm_box((0.0, 0.25 - py, 15.95 - pz), (0.64, 1.35, 0.78)), brass, col, 0.02),
        _p("LLEB_HorseheadCap", mp.bm_cylinder((0.0, 0.55 - py, 16.05 - pz), 0.72, 0.68, 12, "X"), iron, col, 0.0),
        _p("LLEB_PitmanCross", mp.bm_cylinder((0.0, 4.25 - py, 16.02 - pz), 0.22, 1.45, 10, "X"), brass, col, 0.0),
        _p("LLEB_FinialSpire", mp.bm_cylinder((0.0, 0.0, 0.72), 0.20, 1.15, 10, "Z", radius2=0.05), gold, col, 0.0),
    ]
    _check_budget("SM_FF_LeyLineExtractor_Beam", parts, limit=2500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyLineExtractor_Beam", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=iron,
        cam_loc=Vector((5.5, -5.0, 2.2)), target=Vector((0.0, 0.5, 0.0)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_LeyLineExtractor_Beam.blend", fbx_out=EXPORT_DIR / "SM_FF_LeyLineExtractor_Beam.fbx",
        cam_lens=45.0, texels_per_meter=0.45, qa_out=QA_T5_DIR / "QA_SM_FF_LeyLineExtractor_Beam.png",
    )

    # 2. SM_FF_LeyLineExtractor_Rod (pivot at Blender (0.0, 0.55, 11.65), strokes vertically along Z)
    col, m = _setup_scene()
    mithril, brass = m["M_FF_MithrilSteel"], m["M_FF_Brass"]
    parts = [
        _p("LLER_Rod", mp.bm_cylinder((0.0, 0.0, 0.0), 0.22, 9.20, 10, "Z"), mithril, col, 0.0),
        _p("LLER_Collar", mp.bm_tube_ring((0.0, 0.0, 1.40), 0.36, 0.20, 0.24, 10, "Z"), brass, col, 0.0),
    ]
    _check_budget("SM_FF_LeyLineExtractor_Rod", parts, limit=1200)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyLineExtractor_Rod", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=mithril,
        cam_loc=Vector((6.0, -6.0, 2.0)), target=Vector((0.0, 0.0, 0.0)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_LeyLineExtractor_Rod.blend", fbx_out=EXPORT_DIR / "SM_FF_LeyLineExtractor_Rod.fbx",
        cam_lens=45.0, texels_per_meter=0.45, qa_out=QA_T5_DIR / "QA_SM_FF_LeyLineExtractor_Rod.png",
    )

    # 3. SM_FF_LeyLineExtractor_Pitman (pivot at Blender (0.0, 4.25, 10.90), strokes vertically opposite Rod)
    col, m = _setup_scene()
    iron = m["M_FF_WroughtIron"]
    parts = [
        _p("LLEP_RodL", mp.bm_beam((-0.42, 0.0, -5.15), (-0.42, 0.0, 5.15), 0.16, 0.16), iron, col, 0.0, smooth=False),
        _p("LLEP_RodR", mp.bm_beam((+0.42, 0.0, -5.15), (+0.42, 0.0, 5.15), 0.16, 0.16), iron, col, 0.0, smooth=False),
    ]
    _check_budget("SM_FF_LeyLineExtractor_Pitman", parts, limit=1200)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyLineExtractor_Pitman", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=iron,
        cam_loc=Vector((6.0, -6.0, 2.0)), target=Vector((0.0, 0.0, 0.0)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_LeyLineExtractor_Pitman.blend", fbx_out=EXPORT_DIR / "SM_FF_LeyLineExtractor_Pitman.fbx",
        cam_lens=45.0, texels_per_meter=0.45, qa_out=QA_T5_DIR / "QA_SM_FF_LeyLineExtractor_Pitman.png",
    )

    # 4. SM_FF_LeyLineExtractor_Flywheels (pivot at Blender (0.0, 4.25, 5.75), spins around X)
    col, m = _setup_scene()
    brass, iron = m["M_FF_Brass"], m["M_FF_WroughtIron"]
    parts = [
        _p("LLEF_WheelL", mp.bm_spoked_wheel((-1.55, 0.0, 0.0), "X", 1.35, 0.34, 0.32, spoke_count=6, spoke_r=0.075, segs=16), brass, col, 0.0),
        _p("LLEF_WheelR", mp.bm_spoked_wheel((+1.55, 0.0, 0.0), "X", 1.35, 0.34, 0.32, spoke_count=6, spoke_r=0.075, segs=16), brass, col, 0.0),
        _p("LLEF_Axle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.20, 3.50, 10, "X"), iron, col, 0.0),
    ]
    _check_budget("SM_FF_LeyLineExtractor_Flywheels", parts, limit=2500)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_LeyLineExtractor_Flywheels", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=iron,
        cam_loc=Vector((4.8, -4.8, 2.2)), target=Vector((0.0, 0.0, 0.0)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_LeyLineExtractor_Flywheels.blend", fbx_out=EXPORT_DIR / "SM_FF_LeyLineExtractor_Flywheels.fbx",
        cam_lens=45.0, texels_per_meter=0.45, qa_out=QA_T5_DIR / "QA_SM_FF_LeyLineExtractor_Flywheels.png",
    )

    # 5. SM_FF_AlchemicalBottler_Carousel (pivot at Blender (0.0, 0.0, 0.0), rotates around Z)
    col, m = _setup_scene()
    gold, brass, glass, cyan = m["M_FF_SunGold"], m["M_FF_Brass"], m["M_FF_ClearCisternGlass"], m["MI_FF_ArcaneCyanGlow"]
    parts = [
        _p("ABC_Gear", mp.bm_spur_gear((0.0, 0.0, 1.72), 1.85, 1.55, 0.45, 0.24, 14, "Z"), gold, col, 0.0),
        _p("ABC_Table", mp.bm_cylinder((0.0, 0.0, 2.02), 1.65, 0.24, 16, "Z"), brass, col, 0.0),
    ]
    for k in range(6):
        th = math.radians(k * 60.0 + 30.0)
        fx, fy = 1.22 * math.cos(th), 1.22 * math.sin(th)
        parts.append(_p(f"ABC_Cup_{k}", mp.bm_tube_ring((fx, fy, 2.22), 0.28, 0.20, 0.20, 10, "Z"), brass, col, 0.0))
        parts.append(_p(f"ABC_Glass_{k}", mp.bm_cylinder((fx, fy, 2.52), 0.20, 0.56, 10, "Z", radius2=0.14), glass, col, 0.0))
        parts.append(_p(f"ABC_Fill_{k}", mp.bm_cylinder((fx, fy, 2.45), 0.14, 0.36, 8, "Z"), cyan, col, 0.0))
    _check_budget("SM_FF_AlchemicalBottler_Carousel", parts, limit=3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AlchemicalBottler_Carousel", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=brass,
        cam_loc=Vector((4.2, -4.5, 4.0)), target=Vector((0.0, 0.0, 2.2)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AlchemicalBottler_Carousel.blend", fbx_out=EXPORT_DIR / "SM_FF_AlchemicalBottler_Carousel.fbx",
        cam_lens=45.0, texels_per_meter=0.45, qa_out=QA_T5_DIR / "QA_SM_FF_AlchemicalBottler_Carousel.png",
    )

    # 6. SM_FF_AetherCombustionEngine_Flywheels (pivot at Blender (0.0, 0.0, 6.50), spins around X)
    col, m = _setup_scene()
    brass, gold, iron = m["M_FF_Brass"], m["M_FF_SunGold"], m["M_FF_WroughtIron"]
    parts = []
    for sx in (-6.75, 6.75):
        parts.append(_p(f"ACEF_Wheel_{sx:.1f}", mp.bm_spoked_wheel((sx, 0.0, 0.0), "X", 3.15, 0.54, 0.72, spoke_count=8, spoke_r=0.14, segs=20), brass, col, 0.0))
        parts.append(_p(f"ACEF_Gear_{sx:.1f}", mp.bm_spur_gear((sx * 0.90, 0.0, 0.0), 2.15, 1.85, 0.65, 0.34, 14, "X"), gold, col, 0.0))
        parts.append(_p(f"ACEF_Axle_{sx:.1f}", mp.bm_cylinder((sx * 0.78, 0.0, 0.0), 0.38, 3.20, 12, "X"), iron, col, 0.0))
    _check_budget("SM_FF_AetherCombustionEngine_Flywheels", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AetherCombustionEngine_Flywheels", parts=parts, ucx_boxes=[], export_col=col, mat_ucx=iron,
        cam_loc=Vector((14.0, -14.0, 6.0)), target=Vector((0.0, 0.0, 0.0)), lights=MACHINE_LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_AetherCombustionEngine_Flywheels.blend", fbx_out=EXPORT_DIR / "SM_FF_AetherCombustionEngine_Flywheels.fbx",
        cam_lens=45.0, texels_per_meter=0.35, qa_out=QA_T5_DIR / "QA_SM_FF_AetherCombustionEngine_Flywheels.png",
    )


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_T5_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if "--only-alembic" in argv:
        build_distillation_alembic()
        return 0
    if "--only-bottler" in argv:
        build_alchemical_bottler()
        return 0
    if "--only-aether-engine" in argv:
        build_aether_combustion_engine()
        return 0
    if "--only-railed" in argv:
        build_ley_line_extractor()
        build_distillation_alembic()
        build_alchemical_bottler()
        build_aether_combustion_engine()
        build_grand_glass_cistern()
        return 0
    if "--only-wave3" in argv:
        build_ley_line_extractor()
        build_alchemical_bottler()
        build_aether_combustion_engine()
        build_t5_animated_submeshes()
        return 0

    build_hidden_vfx_proxy()
    build_aether_engine_vfx_proxy()
    build_ley_line_extractor()
    build_distillation_alembic()
    build_alchemical_bottler()
    build_aether_combustion_engine()
    build_t5_animated_submeshes()
    build_grand_glass_cistern()
    build_cistern_fluid_meshes()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
