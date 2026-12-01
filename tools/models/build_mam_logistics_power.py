#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Scholar's Study (MAM) Tier 0-4 Logistics & Power Buildables (Wave 4a):
  - SM_FF_RunicSortingJunction             -> Build_ConveyorAttachmentSplitterSmart_C (SM_SplitterSmart_01)
  - SM_FF_RunicSortingLiftJunction         -> Build_ConveyorAttachmentSplitterSmartLift_C (SM_SplitterSmartLift_01)
  - SM_FF_PrioritySortingConfluence        -> Build_ConveyorAttachmentMergerPriority_C (SM_PriorityMerger_01)
  - SM_FF_PrioritySortingLiftConfluence    -> Build_ConveyorAttachmentMergerPriorityLift_C (SM_ConveyorPrioLift_01)
  - SM_FF_ConduitCutOffPedestal            -> Build_PowerSwitch_C (SM_PowerSwitch_01 + SOCKET_socket_front/back)
  - SM_FF_ConduitCutOffHandle              -> Build_PowerSwitch_C (Handle_GEN_VARIABLE / SM_PowerSwitch_Handle_01)

Coordinate & Invariant Rules:
  - NEVER call center_xy_and_ground_z0 on buildables or Handle (preserve exact vanilla pivot/ports).
  - Every horizontal conveyor port hood includes a recessed matte-black M_FF_PortVoid inset plane.
  - Strictly <= 5,000 tris for junctions & <= 6,000 tris for switch pedestal; only existing M_FF_* / MI_FF_* materials.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_mam_logistics_power.py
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

MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "mam" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "mam" / "qa"

MESH_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ICON_DIR.mkdir(parents=True, exist_ok=True)
BLEND_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -8.5, 9.5)), 2200.0, 5.5),
    ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.5)), 950.0, 7.0),
    ("Studio_Rim_Light", Vector((-6.0, 8.5, 9.0)), 1250.0, 5.5),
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


def _add_junction_ports(
    parts: list[bpy.types.Object],
    prefix: str,
    is_splitter: bool,
    is_lift: bool,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    accent = mats["MI_FF_ArcaneCyanGlow"] if is_splitter else mats["MI_FF_SunGoldGlow"]

    x_outer = 1.84 if is_lift else 1.92
    # 4 corner piers
    pier_z_bot = -0.58 if is_lift else -0.48
    pier_z_top = 2.02 if is_lift else 1.72
    pier_cz = 0.5 * (pier_z_bot + pier_z_top)
    pier_hz = pier_z_top - pier_z_bot
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"{prefix}_Corner_{sx}_{sy}", mp.bm_box((sx * 1.48, sy * 1.48, pier_cz), (0.76, 0.76, pier_hz)), basalt, col, 0.018, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_CornerBand_{sx}_{sy}", mp.bm_box((sx * 1.48, sy * 1.48, 0.90), (0.80, 0.80, 0.22)), brass, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_CornerGem_{sx}_{sy}", mp.bm_box((sx * 1.56, sy * 1.56, 1.50), (0.28, 0.28, 0.34)), accent, col, 0.01))

    # Floor slab & central gear drum
    slab_z = -0.34 if is_lift else -0.22
    slab_h = 0.68 if is_lift else 0.52
    parts.append(mp.create_part(f"{prefix}_BaseSlab", mp.bm_box((0.0, 0.0, slab_z), (3.56 if is_lift else 3.84, 3.84, slab_h)), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_InnerBed", mp.bm_box((0.0, 0.0, 0.20), (3.50 if is_lift else 3.92, 3.92, 0.28)), iron, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_HubDrum", mp.bm_cylinder((0.0, 0.0, 0.92), 0.96, 1.12, 12, "Z"), iron, col, 0.015, bevel_segments=1))

    # Port hoods (+X/-X/+Y/-Y) with recessed matte-black M_FF_PortVoid planes
    port_defs = [
        ("PX", (+1.0, 0.0), True, iron if is_splitter else gold),
        ("NX", (-1.0, 0.0), True, brass if is_splitter else iron),
        ("PY", (0.0, +1.0), False, brass if is_splitter else iron),
        ("NY", (0.0, -1.0), False, brass if is_splitter else iron),
    ]
    for pname, (dx, dy), along_x, mat_port in port_defs:
        px = dx * x_outer
        py = dy * 1.92
        if along_x:
            parts.append(mp.create_part(f"{prefix}_Lintel_{pname}", mp.bm_box((px, py, 1.54), (0.26, 2.24, 0.22)), mat_port, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_Sill_{pname}", mp.bm_box((px, py, 0.30), (0.26, 2.20, 0.14)), mat_port, col, 0.01))
            for s in (-1.0, 1.0):
                parts.append(mp.create_part(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((px, s * 1.04, 0.92), (0.24, 0.20, 1.16)), mat_port, col, 0.01))
        else:
            parts.append(mp.create_part(f"{prefix}_Lintel_{pname}", mp.bm_box((px, py, 1.54), (2.24, 0.26, 0.22)), mat_port, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_Sill_{pname}", mp.bm_box((px, py, 0.30), (2.20, 0.26, 0.14)), mat_port, col, 0.01))
            for s in (-1.0, 1.0):
                parts.append(mp.create_part(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((s * 1.04, py, 0.92), (0.20, 0.24, 1.16)), mat_port, col, 0.01))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        vx = dx * (x_outer - 0.22)
        vy = dy * 1.68
        mp.add_port_void_plane(parts, f"{prefix}_PortVoid_{pname}", (vx, vy, 0.895), 1.84, 1.02, n_axis, col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])

    if is_lift:
        # Solid inner core block behind hoods so zero daylight gaps appear under the upper deck
        parts.append(mp.create_part(f"{prefix}_CoreHousing", mp.bm_box((0.0, 0.0, 1.08), (3.54, 3.68, 1.68)), basalt, col, 0.018, bevel_segments=1))
        # Upper and lower square lift collar frames matching SM_SplitterSmartLift_01 / SM_ConveyorPrioLift_01 (Z=-0.74..+2.80)
        parts.append(mp.create_part(f"{prefix}_TopDeck", mp.bm_box((0.0, 0.0, 1.88), (3.58, 3.86, 0.56)), basalt, col, 0.018, bevel_segments=1))
        # Hollow 4-wall upper lift collar + perimeter glowing rune ring + recessed horizontal M_FF_PortVoid floor
        for wx, wy, sx, sy in (
            (0.0, +1.08, 2.38, 0.22),
            (0.0, -1.08, 2.38, 0.22),
            (+1.08, 0.0, 0.22, 1.94),
            (-1.08, 0.0, 0.22, 1.94),
        ):
            parts.append(mp.create_part(f"{prefix}_TopWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, 2.46), (sx, sy, 0.64)), brass, col, 0.012, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_TopGlow_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.05, wy * 1.05, 2.74), (sx * 1.04, sy * 1.04, 0.12)), accent, col, 0.006))
            parts.append(mp.create_part(f"{prefix}_BotWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, -0.58), (sx, sy, 0.34)), brass, col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"{prefix}_TopLiftVoid", mp.bm_box((0.0, 0.0, 2.66), (1.94, 1.94, 0.06)), mats["M_FF_PortVoid"], col, 0.0))
        parts.append(mp.create_part(f"{prefix}_BotLiftVoid", mp.bm_box((0.0, 0.0, -0.71), (1.94, 1.94, 0.06)), mats["M_FF_PortVoid"], col, 0.0))
    else:
        # Standard Smart Splitter / Priority Merger ornate roof deck + glowing arcane logic prism & chevrons
        parts.append(mp.create_part(f"{prefix}_RoofPlate", mp.bm_box((0.0, 0.0, 1.84), (3.92, 3.92, 0.32)), iron, col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"{prefix}_RoofCap", mp.bm_frustum(1.98, 2.26, 1.72, 1.72, 1.24, 1.24), basalt, col, 0.018, bevel_segments=1))
        parts.append(mp.create_part(f"{prefix}_BeaconRing", mp.bm_tube_ring((0.0, 0.0, 2.34), 0.72, 0.50, 0.14, 16, "Z"), gold, col, 0.01))
        parts.append(mp.create_part(f"{prefix}_BeaconCore", mp.bm_cylinder((0.0, 0.0, 2.44), 0.36, 0.24, 8, "Z", radius2=0.14), accent, col, 0.008))
        if is_splitter:
            parts.append(mp.create_part(f"{prefix}_VaneNX_A", mp.bm_beam((-1.15, 0.0, 2.30), (-0.72, 0.36, 2.30), 0.13, 0.11), accent, col, 0.006))
            parts.append(mp.create_part(f"{prefix}_VaneNX_B", mp.bm_beam((-1.15, 0.0, 2.30), (-0.72, -0.36, 2.30), 0.13, 0.11), accent, col, 0.006))
            for sy in (-1.0, 1.0):
                parts.append(mp.create_part(f"{prefix}_VaneY{sy}_A", mp.bm_beam((0.0, sy * 1.15, 2.30), (0.36, sy * 0.72, 2.30), 0.13, 0.11), accent, col, 0.006))
                parts.append(mp.create_part(f"{prefix}_VaneY{sy}_B", mp.bm_beam((0.0, sy * 1.15, 2.30), (-0.36, sy * 0.72, 2.30), 0.13, 0.11), accent, col, 0.006))
        else:
            parts.append(mp.create_part(f"{prefix}_OutPX_A", mp.bm_beam((1.22, 0.0, 2.32), (0.72, 0.44, 2.32), 0.16, 0.13), accent, col, 0.008))
            parts.append(mp.create_part(f"{prefix}_OutPX_B", mp.bm_beam((1.22, 0.0, 2.32), (0.72, -0.44, 2.32), 0.16, 0.13), accent, col, 0.008))


def build_junction(mesh_name: str, icon_name: str, is_splitter: bool, is_lift: bool) -> None:
    col, mats = _setup_scene()
    parts: list[bpy.types.Object] = []
    _add_junction_ports(parts, mesh_name.replace("SM_FF_", ""), is_splitter, is_lift, mats, col)
    _check_budget(mesh_name, parts, 5000)

    z_ctr = 1.05 if not is_lift else 1.04
    ucx_s = (3.88, 3.88, 2.94) if not is_lift else (3.64, 3.88, 3.48)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[(f"UCX_{mesh_name}_01", (0.0, 0.0, z_ctr), ucx_s)],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((7.2, -7.4, 6.2)),
        target=Vector((0.0, 0.0, z_ctr)),
        lights=LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=MESH_EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=44.0,
        texels_per_meter=0.45,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
    )


def _add_socket_empty(name: str, loc: tuple[float, float, float], col: bpy.types.Collection) -> None:
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    empty.empty_display_size = 0.25
    empty.location = Vector(loc)
    empty.hide_render = True
    col.objects.link(empty)


def build_conduit_cutoff_pedestal() -> None:
    """
    Dressed-Stone & Brass Conduit Cut-Off Lever Pedestal (Build_PowerSwitch_C / SM_PowerSwitch_01).
    Envelope: X=[-1.01..1.01], Y=[-0.51..0.50], Z=[0..3.19].
    Sockets: SOCKET_socket_front (0,+0.355,2.125), SOCKET_socket_back (0,-0.355,2.125).
    """
    col, mats = _setup_scene()
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    gold = mats["MI_FF_SunGoldGlow"]
    parts: list[bpy.types.Object] = []

    # Stepped dressed stone & dark basalt plinth base
    parts.append(mp.create_part("Sw_Base", mp.bm_frustum(0.0, 0.34, 0.98, 0.48, 0.90, 0.42), basalt, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Sw_Body", mp.bm_box((0.0, 0.0, 1.18), (1.72, 0.80, 1.72)), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Sw_MidTrim", mp.bm_box((0.0, 0.0, 2.08), (1.84, 0.88, 0.16)), brass, col, 0.015, bevel_segments=1))

    # Recessed brass & iron lever box aligned behind Handle_GEN_VARIABLE (UE +47.2 Y = Blender -0.472 Y, Z=1.512)
    parts.append(mp.create_part("Sw_SwitchBezel", mp.bm_box((0.0, -0.38, 1.52), (0.62, 0.16, 0.68)), brass, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Sw_SwitchWell", mp.bm_box((0.0, -0.42, 1.52), (0.46, 0.10, 0.52)), basalt, col, 0.008))
    parts.append(mp.create_part("Sw_PivotPin", mp.bm_cylinder((0.0, -0.45, 1.512), 0.055, 0.40, 12, "X"), iron, col, 0.005))
    parts.append(mp.create_part("Sw_StatusLamp", mp.bm_cylinder((0.0, -0.42, 1.92), 0.095, 0.08, 12, "Y"), gold, col, 0.006))
    parts.append(mp.create_part("Sw_BackPlate", mp.bm_box((0.0, 0.40, 1.38), (0.95, 0.10, 0.95)), iron, col, 0.01))

    # Twin tall copper-and-iron lightning insulator masts reaching PowerConnection1/2 at (±0.85, 0.0, 3.01)
    for sx in (-0.85, 0.85):
        parts.append(mp.create_part(f"Sw_MastBase_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.28), 0.16, 0.28, 10, "Z"), iron, col, 0.0))
        parts.append(mp.create_part(f"Sw_MastCore_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 2.72), 0.095, 0.62, 10, "Z"), copper, col, 0.0))
        for rz in (2.52, 2.74):
            parts.append(mp.create_part(f"Sw_Skirt_{sx:.2f}_{rz:.2f}", mp.bm_tube_ring((sx, 0.0, rz), 0.155, 0.088, 0.055, 10, "Z"), stone, col, 0.0))
        parts.append(mp.create_part(f"Sw_Cap_{sx:.2f}", mp.bm_cylinder((sx, 0.0, 3.06), 0.12, 0.18, 10, "Z", radius2=0.065), brass, col, 0.0))

    _add_socket_empty("SOCKET_socket_front", (0.0, 0.355, 2.125), col)
    _add_socket_empty("SOCKET_socket_back", (0.0, -0.355, 2.125), col)
    _check_budget("SM_FF_ConduitCutOffPedestal", parts, 6000)

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ConduitCutOffPedestal",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ConduitCutOffPedestal_01", (0.0, 0.0, 1.58), (1.96, 0.96, 3.14))],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((4.6, -5.2, 3.8)),
        target=Vector((0.0, 0.0, 1.55)),
        lights=LIGHTS,
        blend_out=BLEND_DIR / "SM_FF_ConduitCutOffPedestal.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ConduitCutOffPedestal.fbx",
        icon_256=ICON_DIR / "T_Icon_ConduitCutOffLever_256.png",
        icon_512=ICON_DIR / "T_Icon_ConduitCutOffLever_512.png",
        cam_lens=46.0,
        texels_per_meter=0.5,
        qa_out=QA_DIR / "QA_SM_FF_ConduitCutOffPedestal.png",
    )


def build_conduit_cutoff_handle() -> None:
    """
    Brass & Mahogany Knife-Switch Throw Handle (Build_PowerSwitch_C Handle_GEN_VARIABLE).
    Exact match to SM_PowerSwitch_Handle_01: pivot (0,0,0), X=[-0.137..0.137], Y=[-0.197..0.024], Z=[-0.072..0.026].
    """
    col, mats = _setup_scene()
    brass, mahogany, iron = mats["M_FF_Brass"], mats["M_FF_Mahogany"], mats["M_FF_WroughtIron"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("SwH_Axle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.024, 0.255, 12, "X"), iron, col, 0.002))
    for sx in (-0.115, 0.115):
        parts.append(mp.create_part(f"SwH_Arm_{sx:.2f}", mp.bm_beam((sx, 0.0, 0.0), (sx, -0.168, -0.045), 0.024, 0.024), brass, col, 0.002, bevel_segments=1))
    parts.append(mp.create_part("SwH_GripBar", mp.bm_cylinder((0.0, -0.172, -0.046), 0.024, 0.265, 12, "X"), mahogany, col, 0.003, bevel_segments=1))
    for sx in (-0.130, 0.130):
        parts.append(mp.create_part(f"SwH_Cap_{sx:.2f}", mp.bm_cylinder((sx, -0.172, -0.046), 0.026, 0.016, 12, "X"), brass, col, 0.002))

    _check_budget("SM_FF_ConduitCutOffHandle", parts, 3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ConduitCutOffHandle",
        parts=parts,
        ucx_boxes=[("UCX_SM_FF_ConduitCutOffHandle_01", (0.0, -0.086, -0.022), (0.27, 0.22, 0.10))],
        export_col=col,
        mat_ucx=brass,
        cam_loc=Vector((0.46, -0.48, 0.24)),
        target=Vector((0.0, -0.08, -0.02)),
        lights=[
            ("Studio_Key_Light", Vector((0.8, -0.9, 1.0)), 120.0, 0.9),
            ("Studio_Fill_Light", Vector((-0.9, -0.7, 0.6)), 60.0, 1.4),
            ("Studio_Rim_Light", Vector((-0.5, 0.9, 0.9)), 90.0, 1.0),
        ],
        blend_out=BLEND_DIR / "SM_FF_ConduitCutOffHandle.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ConduitCutOffHandle.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=52.0,
        texels_per_meter=2.0,
        qa_out=QA_DIR / "QA_SM_FF_ConduitCutOffHandle.png",
    )


def main() -> int:
    build_junction("SM_FF_RunicSortingJunction", "T_Icon_RunicSortingJunction", is_splitter=True, is_lift=False)
    build_junction("SM_FF_RunicSortingLiftJunction", "T_Icon_RunicSortingLiftJunction", is_splitter=True, is_lift=True)
    build_junction("SM_FF_PrioritySortingConfluence", "T_Icon_PrioritySortingConfluence", is_splitter=False, is_lift=False)
    build_junction("SM_FF_PrioritySortingLiftConfluence", "T_Icon_PrioritySortingLiftConfluence", is_splitter=False, is_lift=True)
    build_conduit_cutoff_pedestal()
    build_conduit_cutoff_handle()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
