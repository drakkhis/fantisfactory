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

import argparse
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

    def _p(name: str, bm, mat, bevel: float = 0.0, smooth: bool = True) -> bpy.types.Object:
        return mp.create_part(name, bm, mat, col, bevel_width=bevel, bevel_segments=1 if bevel > 0.0 else 0, smooth=smooth)

    # 1. Notched Octagonal Basalt Footing & Iron Inner Deck (0.96m-wide x 0.54m-deep notches on all 4 sides)
    slab_z0 = -0.50 if is_lift else -0.48
    parts.append(
        _p(
            f"{prefix}_BaseSlab",
            mp.bm_notched_octagon_slab(slab_z0, 0.04, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            basalt,
            0.018,
        )
    )
    parts.append(
        _p(
            f"{prefix}_InnerBed",
            mp.bm_notched_octagon_slab(0.04, 0.34, outer_x=1.85, outer_y=1.85, chamfer=0.69, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            iron,
            0.014,
        )
    )

    # 2. Four 45-Deg Chamfered Corner Piers + Proud Brass Bands + Glowing Corner Gems
    pier_z_bot = -0.52 if is_lift else -0.48
    pier_z_top = 1.66
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"{prefix}_Corner_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, pier_z_bot, pier_z_top, inner_xy=1.06, outer_xy=1.86, chamfer_sum=3.03), basalt, 0.016))
            parts.append(_p(f"{prefix}_CornerBand_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, 0.79, 1.01, inner_xy=1.04, outer_xy=1.89, chamfer_sum=3.08), brass, 0.012))
            chamfer_yaw = math.degrees(math.atan2(sy, sx))
            parts.append(_p(f"{prefix}_CornerGem_{sx}_{sy}", mp.bm_box((sx * 1.53, sy * 1.53, 1.46), (0.14, 0.32, 0.34), rot_deg=(0.0, 0.0, chamfer_yaw)), accent, 0.008))

    # 3. Central Core Housing (safely behind +-1.29m PortVoid front faces)
    if is_lift:
        parts.append(_p(f"{prefix}_CoreHousing", mp.bm_box((0.0, 0.0, 1.00), (2.44, 2.44, 1.48)), basalt, 0.016))
    else:
        parts.append(_p(f"{prefix}_HubDrum", mp.bm_cylinder((0.0, 0.0, 0.92), 0.96, 1.12, 12, "Z"), iron, 0.015))

    # 4. Notched Port Pockets (+X/-X/+Y/-Y) with Split Shoulders & Recessed +-1.26m M_FF_PortVoid Planes
    # Unified I/O rule: Input = M_FF_WroughtIron, Output = M_FF_Brass (closed/non-port lift sides = M_FF_WroughtIron)
    if is_lift:
        port_defs = [
            ("PX", (+1.0, 0.0), True, iron),
            ("NX", (-1.0, 0.0), True, iron),
            ("PY", (0.0, +1.0), False, brass if is_splitter else iron),
            ("NY", (0.0, -1.0), False, brass if is_splitter else iron),
        ]
    else:
        port_defs = [
            ("PX", (+1.0, 0.0), True, iron if is_splitter else brass),
            ("NX", (-1.0, 0.0), True, brass if is_splitter else iron),
            ("PY", (0.0, +1.0), False, brass if is_splitter else iron),
            ("NY", (0.0, -1.0), False, brass if is_splitter else iron),
        ]
    for pname, (dx, dy), along_x, mat_port in port_defs:
        ax_sh = dx * 1.615
        ax_jb = dx * 1.565
        ax_bk = dx * 1.295
        ay_sh = dy * 1.615
        ay_jb = dy * 1.565
        ay_bk = dy * 1.295
        if along_x:
            parts.append(_p(f"{prefix}_BackLintel_{pname}", mp.bm_box((ax_bk, 0.0, 1.55), (0.11, 1.88, 0.22)), mat_port, 0.01))
            parts.append(_p(f"{prefix}_BackSill_{pname}", mp.bm_box((ax_bk, 0.0, 0.29), (0.11, 1.88, 0.14)), mat_port, 0.008))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_LintelSh_{pname}_{s}", mp.bm_box((ax_sh, s * 0.805, 1.545), (0.57, 0.65, 0.21)), mat_port, 0.012))
                parts.append(_p(f"{prefix}_SillSh_{pname}_{s}", mp.bm_box((dx * 1.61, s * 0.805, 0.29), (0.56, 0.65, 0.14)), mat_port, 0.01))
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((ax_jb, s * 1.02, 1.00), (0.65, 0.20, 1.32)), mat_port, 0.01))
        else:
            parts.append(_p(f"{prefix}_BackLintel_{pname}", mp.bm_box((0.0, ay_bk, 1.55), (1.88, 0.11, 0.22)), mat_port, 0.01))
            parts.append(_p(f"{prefix}_BackSill_{pname}", mp.bm_box((0.0, ay_bk, 0.29), (1.88, 0.11, 0.14)), mat_port, 0.008))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_LintelSh_{pname}_{s}", mp.bm_box((s * 0.805, ay_sh, 1.545), (0.65, 0.57, 0.21)), mat_port, 0.012))
                parts.append(_p(f"{prefix}_SillSh_{pname}_{s}", mp.bm_box((s * 0.805, dy * 1.61, 0.29), (0.65, 0.56, 0.14)), mat_port, 0.01))
                parts.append(_p(f"{prefix}_Jamb_{pname}_{s}", mp.bm_box((s * 1.02, ay_jb, 1.00), (0.20, 0.65, 1.32)), mat_port, 0.01))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        mp.add_port_void_plane(parts, f"{prefix}_PortVoid_{pname}", (dx * 1.26, dy * 1.26, 0.90), 1.86, 1.10, n_axis, col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])

    if is_lift:
        # Notched upper deck + hollow 4-wall lift collar frames strictly inside +-1.34m (Z=-0.74..+2.80)
        parts.append(
            _p(
                f"{prefix}_TopDeck",
                mp.bm_notched_octagon_slab(1.66, 2.02, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                basalt,
                0.018,
            )
        )
        for wx, wy, sx_w, sy_w in (
            (0.0, +1.08, 2.38, 0.22),
            (0.0, -1.08, 2.38, 0.22),
            (+1.08, 0.0, 0.22, 1.94),
            (-1.08, 0.0, 0.22, 1.94),
        ):
            parts.append(_p(f"{prefix}_TopWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, 2.40), (sx_w, sy_w, 0.76)), brass, 0.012))
            parts.append(_p(f"{prefix}_TopGlow_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.05, wy * 1.05, 2.74), (sx_w * 1.04, sy_w * 1.04, 0.12)), accent, 0.0, smooth=False))
            parts.append(_p(f"{prefix}_BotWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, -0.58), (sx_w, sy_w, 0.34)), brass, 0.012))
        parts.append(_p(f"{prefix}_TopLiftVoid", mp.bm_box((0.0, 0.0, 2.66), (1.94, 1.94, 0.06)), mats["M_FF_PortVoid"], 0.0, smooth=False))
        parts.append(_p(f"{prefix}_BotLiftVoid", mp.bm_box((0.0, 0.0, -0.71), (1.94, 1.94, 0.06)), mats["M_FF_PortVoid"], 0.0, smooth=False))
    else:
        # Notched roof deck + compact frustum cap (<= +-1.32m) leaving all 4 notches open to sky
        parts.append(
            _p(
                f"{prefix}_RoofPlate",
                mp.bm_notched_octagon_slab(1.66, 1.98, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                iron,
                0.018,
            )
        )
        parts.append(_p(f"{prefix}_RoofCap", mp.bm_frustum(1.98, 2.26, 1.32, 1.32, 1.14, 1.14), basalt, 0.016))
        parts.append(_p(f"{prefix}_BeaconRing", mp.bm_tube_ring((0.0, 0.0, 2.34), 0.68, 0.46, 0.14, 16, "Z"), gold, 0.0))
        parts.append(_p(f"{prefix}_BeaconCore", mp.bm_cylinder((0.0, 0.0, 2.44), 0.34, 0.24, 8, "Z", radius2=0.14), accent, 0.0, smooth=False))
        if is_splitter:
            parts.append(_p(f"{prefix}_VaneNX_A", mp.bm_beam((-1.08, 0.0, 2.30), (-0.70, 0.34, 2.30), 0.13, 0.11), accent, 0.0))
            parts.append(_p(f"{prefix}_VaneNX_B", mp.bm_beam((-1.08, 0.0, 2.30), (-0.70, -0.34, 2.30), 0.13, 0.11), accent, 0.0))
            for sy in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_VaneY{sy}_A", mp.bm_beam((0.0, sy * 1.08, 2.30), (0.34, sy * 0.70, 2.30), 0.13, 0.11), accent, 0.0))
                parts.append(_p(f"{prefix}_VaneY{sy}_B", mp.bm_beam((0.0, sy * 1.08, 2.30), (-0.34, sy * 0.70, 2.30), 0.13, 0.11), accent, 0.0))
        else:
            parts.append(_p(f"{prefix}_OutPX_A", mp.bm_beam((1.12, 0.0, 2.32), (0.68, 0.40, 2.32), 0.15, 0.13), accent, 0.0))
            parts.append(_p(f"{prefix}_OutPX_B", mp.bm_beam((1.12, 0.0, 2.32), (0.68, -0.40, 2.32), 0.15, 0.13), accent, 0.0))


def build_junction(mesh_name: str, icon_name: str, is_splitter: bool, is_lift: bool) -> None:
    col, mats = _setup_scene()
    parts: list[bpy.types.Object] = []
    _add_junction_ports(parts, mesh_name.replace("SM_FF_", ""), is_splitter, is_lift, mats, col)
    _check_budget(mesh_name, parts, 5000)

    z_ctr = 1.05 if not is_lift else 1.04
    ucx_boxes = mp.build_notched_junction_ucx(
        mesh_name,
        core_z0=-0.74 if is_lift else -0.48,
        core_z1=2.80 if is_lift else 2.56,
        pier_z0=-0.52 if is_lift else -0.48,
        pier_z1=2.02 if is_lift else 1.98,
    )
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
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
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build MAM Tier 0-4 logistics and power meshes.")
    parser.add_argument("--only-junctions", action="store_true", help="Only rebuild the 4 splitter/merger junctions.")
    args, _ = parser.parse_known_args(argv)

    build_junction("SM_FF_RunicSortingJunction", "T_Icon_RunicSortingJunction", is_splitter=True, is_lift=False)
    build_junction("SM_FF_RunicSortingLiftJunction", "T_Icon_RunicSortingLiftJunction", is_splitter=True, is_lift=True)
    build_junction("SM_FF_PrioritySortingConfluence", "T_Icon_PrioritySortingConfluence", is_splitter=False, is_lift=False)
    build_junction("SM_FF_PrioritySortingLiftConfluence", "T_Icon_PrioritySortingLiftConfluence", is_splitter=False, is_lift=True)
    if not args.only_junctions:
        build_conduit_cutoff_pedestal()
        build_conduit_cutoff_handle()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
