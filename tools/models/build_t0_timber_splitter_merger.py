#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generators for Tier 0/1 Timber Splitters & Timber Mergers:
  - SM_FF_TimberSplitter     (replaces SM_Splitter_01           on Build_ConveyorAttachmentSplitter_C)
  - SM_FF_TimberMerger       (replaces SM_Merger_01             on Build_ConveyorAttachmentMerger_C)
  - SM_FF_TimberLiftSplitter (replaces SM_ConveyorSplitterLift_01 on Build_ConveyorAttachmentSplitterLift_C)
  - SM_FF_TimberLiftMerger   (replaces SM_ConveyorMergerLift_01   on Build_ConveyorAttachmentMergerLift_C)

Verified Coordinate Transforms:
  - Build_ConveyorAttachmentSplitter_C LW[0]:     loc=(0, 0, -55) cm, rot=(0, -180 deg, 0)
  - Build_ConveyorAttachmentMerger_C LW[0]:       loc=(0, 0, -55) cm, rot=(0, 0, 0)
  - Build_ConveyorAttachmentSplitterLift_C LW[0]: loc=(0, 0, -55) cm, rot=(0, 0, 0)
  - Build_ConveyorAttachmentMergerLift_C LW[0]:   loc=(0, 0, -55) cm, rot=(0, 0, 0)

All 4 units share 45-deg chamfered corner piers, 0.96m-wide x 0.54m-deep inspection/upgrade
notches on all 4 sides (+X/-X/+Y/-Y), recessed +-1.26m PortVoid throats, and 5-hull notched UCX
collision so side-by-side belts at 4.00m spacing remain clearly visible and upgradable.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_splitter_merger.py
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

REF_DIR = (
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
REF_SPLITTER = REF_DIR / "CA_Splitter" / "Mesh" / "SM_Splitter_01.glb"
REF_MERGER = REF_DIR / "CA_Merger" / "Mesh" / "SM_Merger_01.glb"
REF_LIFT_SPLITTER = REF_DIR / "CA_SplitterLift" / "Mesh" / "SM_ConveyorSplitterLift_01.glb"
REF_LIFT_MERGER = REF_DIR / "CA_MergerLift" / "Mesh" / "SM_ConveyorMergerLift_01.glb"

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int = 5000) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds budget {limit}!")


def _build_junction_unit(is_splitter: bool, is_lift: bool) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    if is_lift:
        ref_path = REF_LIFT_SPLITTER if is_splitter else REF_LIFT_MERGER
    else:
        ref_path = REF_SPLITTER if is_splitter else REF_MERGER
    mp.import_vanilla_ref(ref_path, ref_col)

    mats = mp.ensure_t0_materials()
    mat_walnut = mats["M_FF_TimberPlanks"]
    mat_oak = mats["M_FF_WarmOak"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]
    mat_accent = mat_copper if is_splitter else mat_brass
    mat_void = mats["M_FF_PortVoid"]

    if is_lift:
        mesh_name = "SM_FF_TimberLiftSplitter" if is_splitter else "SM_FF_TimberLiftMerger"
        icon_stem = "T_Icon_TimberLiftSplitter" if is_splitter else "T_Icon_TimberLiftMerger"
        prefix = "LiftSplitter" if is_splitter else "LiftMerger"
    else:
        mesh_name = "SM_FF_TimberSplitter" if is_splitter else "SM_FF_TimberMerger"
        icon_stem = "T_Icon_TimberSplitter" if is_splitter else "T_Icon_TimberMerger"
        prefix = "Splitter" if is_splitter else "Merger"

    parts: list[bpy.types.Object] = []

    def _p(name: str, bm, mat, bevel: float = 0.0) -> bpy.types.Object:
        return mp.create_part(name, bm, mat, export_col, bevel_width=bevel, bevel_segments=1 if bevel > 0.0 else 0)

    # 1. Notched Octagonal Stone Footing & Warm-Oak Roller Bed (openings +-0.48m back to +-1.34m on all 4 sides)
    parts.append(
        _p(
            f"{prefix}_BaseSlab",
            mp.bm_notched_octagon_slab(-0.48, 0.04, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            mat_stone,
            0.02,
        )
    )
    parts.append(
        _p(
            f"{prefix}_RollerBed",
            mp.bm_notched_octagon_slab(0.04, 0.34, outer_x=1.85, outer_y=1.85, chamfer=0.69, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
            mat_oak,
            0.015,
        )
    )

    # 2. Four 45-Deg Chamfered Corner Piers opening wide V-funnels between adjacent stacked units
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_p(f"{prefix}_CornerFoot_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, -0.48, 0.26, inner_xy=1.08, outer_xy=1.90, chamfer_sum=3.09), mat_stone, 0.018))
            parts.append(_p(f"{prefix}_CornerPost_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, 0.26, 1.66, inner_xy=1.05, outer_xy=1.84, chamfer_sum=3.00), mat_oak, 0.015))
            parts.append(_p(f"{prefix}_PierButtress_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, 0.28, 1.56, inner_xy=1.09, outer_xy=1.86, chamfer_sum=3.03), mat_walnut, 0.014))
            parts.append(_p(f"{prefix}_CornerIron_{sx}_{sy}", mp.bm_chamfered_corner_pier(sx, sy, 1.50, 1.66, inner_xy=1.04, outer_xy=1.89, chamfer_sum=3.08), mat_iron, 0.012))
            chamfer_yaw = math.degrees(math.atan2(sy, sx))
            parts.append(_p(f"{prefix}_CornerRivet_{sx}_{sy}", mp.bm_box((sx * 1.55, sy * 1.55, 1.58), (0.04, 0.14, 0.08), rot_deg=(0.0, 0.0, chamfer_yaw)), mat_accent, 0.0))

    # 3. Inner Core Housing (safely behind +-1.29m PortVoid front faces)
    if is_lift:
        parts.append(_p(f"{prefix}_LiftCore", mp.bm_box((0.0, 0.0, 1.00), (2.44, 2.44, 1.48)), mat_walnut, 0.015))
        parts.append(_p(f"{prefix}_LiftCoreBand", mp.bm_box((0.0, 0.0, 0.96), (2.47, 2.47, 0.22)), mat_iron, 0.01))
    else:
        parts.append(_p(f"{prefix}_CentralCore", mp.bm_cylinder((0.0, 0.0, 0.92), 1.04, 1.16, 16 if not is_splitter else 12, "Z"), mat_iron, 0.015))

    # 4. Four Notched Port Pockets (+X/-X/+Y/-Y) with Split Lintel/Sill Shoulders & +-1.26m PortVoids
    # Unified I/O rule: Input = M_FF_WroughtIron, Output = M_FF_Brass (closed/non-port lift sides = M_FF_WroughtIron)
    if is_lift:
        port_defs = [
            ("PX", (+1.0, 0.0), True, mat_iron),
            ("NX", (-1.0, 0.0), True, mat_iron),
            ("PY", (0.0, +1.0), False, mat_brass if is_splitter else mat_iron),
            ("NY", (0.0, -1.0), False, mat_brass if is_splitter else mat_iron),
        ]
    else:
        port_defs = [
            ("PX", (+1.0, 0.0), True, mat_iron if is_splitter else mat_brass),
            ("NX", (-1.0, 0.0), True, mat_brass if is_splitter else mat_iron),
            ("PY", (0.0, +1.0), False, mat_brass if is_splitter else mat_iron),
            ("NY", (0.0, -1.0), False, mat_brass if is_splitter else mat_iron),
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
                parts.append(_p(f"{prefix}_PortJamb_{pname}_{s}", mp.bm_box((ax_jb, s * 1.02, 1.00), (0.65, 0.20, 1.32)), mat_port, 0.01))
                parts.append(_p(f"{prefix}_PortBolt_{pname}_{s}", mp.bm_cylinder((dx * 1.905, s * 0.94, 1.545), 0.042, 0.024, 8, "X"), mat_accent, 0.0))
        else:
            parts.append(_p(f"{prefix}_BackLintel_{pname}", mp.bm_box((0.0, ay_bk, 1.55), (1.88, 0.11, 0.22)), mat_port, 0.01))
            parts.append(_p(f"{prefix}_BackSill_{pname}", mp.bm_box((0.0, ay_bk, 0.29), (1.88, 0.11, 0.14)), mat_port, 0.008))
            for s in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_LintelSh_{pname}_{s}", mp.bm_box((s * 0.805, ay_sh, 1.545), (0.65, 0.57, 0.21)), mat_port, 0.012))
                parts.append(_p(f"{prefix}_SillSh_{pname}_{s}", mp.bm_box((s * 0.805, dy * 1.61, 0.29), (0.65, 0.56, 0.14)), mat_port, 0.01))
                parts.append(_p(f"{prefix}_PortJamb_{pname}_{s}", mp.bm_box((s * 1.02, ay_jb, 1.00), (0.20, 0.65, 1.32)), mat_port, 0.01))
                parts.append(_p(f"{prefix}_PortBolt_{pname}_{s}", mp.bm_cylinder((s * 0.94, dy * 1.905, 1.545), 0.042, 0.024, 8, "Y"), mat_accent, 0.0))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        mp.add_port_void_plane(
            parts,
            f"{prefix}_PortVoid_{pname}",
            (dx * 1.26, dy * 1.26, 0.90),
            1.86,
            1.10,
            n_axis,
            export_col,
            thickness=0.06,
            mat_void=mat_void,
        )

    # 5. Upper Deck & Crown (kept strictly inside +-1.34m above Z=1.98/2.02 so all 4 notches open to sky)
    if is_lift:
        parts.append(
            _p(
                f"{prefix}_TopDeck",
                mp.bm_notched_octagon_slab(1.66, 2.02, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                mat_oak,
                0.018,
            )
        )
        for wx, wy, sx_w, sy_w in (
            (0.0, +1.08, 2.38, 0.22),
            (0.0, -1.08, 2.38, 0.22),
            (+1.08, 0.0, 0.22, 1.94),
            (-1.08, 0.0, 0.22, 1.94),
        ):
            parts.append(_p(f"{prefix}_TopWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, 2.39), (sx_w, sy_w, 0.72)), mat_walnut, 0.012))
            parts.append(_p(f"{prefix}_TopRim_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.03, wy * 1.03, 2.74), (sx_w * 1.04, sy_w * 1.04, 0.12)), mat_accent, 0.008))
            parts.append(_p(f"{prefix}_BotWall_{wx:.2f}_{wy:.2f}", mp.bm_box((wx, wy, -0.59), (sx_w, sy_w, 0.30)), mat_iron, 0.01))
            parts.append(_p(f"{prefix}_BotRim_{wx:.2f}_{wy:.2f}", mp.bm_box((wx * 1.02, wy * 1.02, -0.69), (sx_w * 1.03, sy_w * 1.03, 0.10)), mat_accent, 0.0))
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(_p(f"{prefix}_CollarPost_{sx}_{sy}", mp.bm_box((sx * 1.11, sy * 1.11, 2.38), (0.24, 0.24, 0.68)), mat_iron, 0.01))
        for sy in (-1.0, 1.0):
            tip_y = sy * 1.225
            parts.append(_p(f"{prefix}_SideWingA_{sy}", mp.bm_beam((0.0, tip_y, 2.30), (-0.28, tip_y, 2.52), 0.08, 0.06), mat_copper, 0.0))
            parts.append(_p(f"{prefix}_SideWingB_{sy}", mp.bm_beam((0.0, tip_y, 2.30), (+0.28, tip_y, 2.52), 0.08, 0.06), mat_copper, 0.0))
        parts.append(_p(f"{prefix}_TopLiftVoid", mp.bm_box((0.0, 0.0, 2.66), (1.94, 1.94, 0.06)), mat_void, 0.0))
        parts.append(_p(f"{prefix}_BotLiftVoid", mp.bm_box((0.0, 0.0, -0.71), (1.94, 1.94, 0.06)), mat_void, 0.0))
        ucx_boxes = mp.build_notched_junction_ucx(mesh_name, core_z0=-0.74, core_z1=2.80, pier_z0=-0.48, pier_z1=2.02)
        target_z = 1.04
    else:
        parts.append(
            _p(
                f"{prefix}_RoofPlate",
                mp.bm_notched_octagon_slab(1.66, 1.98, outer_x=1.88, outer_y=1.88, chamfer=0.70, notch_half=0.48, notch_back_x=1.34, notch_back_y=1.34),
                mat_oak,
                0.018,
            )
        )
        parts.append(_p(f"{prefix}_RoofStep", mp.bm_frustum(1.98, 2.28, 1.32, 1.32, 1.14, 1.14), mat_walnut, 0.018))
        parts.append(_p(f"{prefix}_RoofIronRim", mp.bm_box((0.0, 0.0, 2.30), (2.36, 2.36, 0.12)), mat_iron, 0.012))

        arrow_mat = mat_accent
        parts.append(_p(f"{prefix}_ArrowHub", mp.bm_cylinder((0.0, 0.0, 2.42), 0.30, 0.14, 16, "Z"), arrow_mat, 0.01))
        parts.append(_p(f"{prefix}_ArrowSpineX", mp.bm_box((0.0, 0.0, 2.39), (1.68, 0.18, 0.10)), arrow_mat, 0.008))
        parts.append(_p(f"{prefix}_ArrowBarY", mp.bm_box((0.0, 0.0, 2.38), (0.18, 1.68, 0.09)), arrow_mat, 0.008))
        if is_splitter:
            parts.append(_p("SplitWing_NX_A", mp.bm_beam((-1.02, 0.0, 2.41), (-0.68, 0.32, 2.41), 0.13, 0.11), mat_copper, 0.006))
            parts.append(_p("SplitWing_NX_B", mp.bm_beam((-1.02, 0.0, 2.41), (-0.68, -0.32, 2.41), 0.13, 0.11), mat_copper, 0.006))
            for sy in (-1.0, 1.0):
                parts.append(_p(f"SplitWing_Y{sy}_A", mp.bm_beam((0.0, sy * 1.02, 2.41), (0.32, sy * 0.68, 2.41), 0.13, 0.11), mat_copper, 0.006))
                parts.append(_p(f"SplitWing_Y{sy}_B", mp.bm_beam((0.0, sy * 1.02, 2.41), (-0.32, sy * 0.68, 2.41), 0.13, 0.11), mat_copper, 0.006))
        else:
            parts.append(_p("MergeWing_PX_A", mp.bm_beam((1.06, 0.0, 2.42), (0.64, 0.38, 2.42), 0.15, 0.13), mat_copper, 0.008))
            parts.append(_p("MergeWing_PX_B", mp.bm_beam((1.06, 0.0, 2.42), (0.64, -0.38, 2.42), 0.15, 0.13), mat_copper, 0.008))
            parts.append(_p("MergeHubCore", mp.bm_cylinder((0.0, 0.0, 2.48), 0.17, 0.08, 16, "Z"), mat_copper, 0.006))
        ucx_boxes = mp.build_notched_junction_ucx(mesh_name, core_z0=-0.48, core_z1=2.45, pier_z0=-0.48, pier_z1=1.98)
        target_z = 1.05

    _check_budget(mesh_name, parts, 5000)
    lights = [
        ("Studio_Key_Light", Vector((8.5, -8.5, 9.5)), 2200.0, 5.5),
        ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.5)), 950.0, 7.0),
        ("Studio_Rim_Light", Vector((-6.0, 8.5, 9.0)), 1250.0, 5.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((7.2, -7.4, 6.0)),
        target=Vector((0.0, 0.0, target_z)),
        lights=lights,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=EXPORT_DIR / "icons" / f"{icon_stem}_256.png",
        icon_512=EXPORT_DIR / "icons" / f"{icon_stem}_512.png",
        cam_lens=44.0,
        texels_per_meter=0.45,
    )


def main() -> int:
    _build_junction_unit(is_splitter=True, is_lift=False)
    _build_junction_unit(is_splitter=False, is_lift=False)
    _build_junction_unit(is_splitter=True, is_lift=True)
    _build_junction_unit(is_splitter=False, is_lift=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
