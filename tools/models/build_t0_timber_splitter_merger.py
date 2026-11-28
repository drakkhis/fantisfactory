#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generators for Tier 0/1 Timber Splitter & Timber Merger:
  - SM_FF_TimberSplitter (replaces SM_Splitter_01 on Build_ConveyorAttachmentSplitter_C)
  - SM_FF_TimberMerger   (replaces SM_Merger_01   on Build_ConveyorAttachmentMerger_C)

Verified Coordinate Transform:
  - Build_ConveyorAttachmentSplitter_C LW[0]: loc=(0, 0, -55) cm, rot=(0, -180 deg, 0)
      Actor (0,0,0) Belt Centerline -> Local (0,0,+55) cm -> Blender (0, 0, +0.55) m
      Input1  Actor (-100,0,0)      -> Local (+100,0,+55) -> Blender (+1.00, 0, +0.55)
      Output1 Actor (+100,0,0)      -> Local (-100,0,+55) -> Blender (-1.00, 0, +0.55)
      Output2/3                     -> Blender (0, -+1.00, +0.55)
  - Build_ConveyorAttachmentMerger_C LW[0]:   loc=(0, 0, -55) cm, rot=(0, 0, 0)
      Actor (0,0,0) Belt Centerline -> Local (0,0,+55) cm -> Blender (0, 0, +0.55) m
      Output1 Actor (+100,0,0)      -> Local (+100,0,+55) -> Blender (+1.00, 0, +0.55)
      Input1/2/3                    -> Blender (-1.00,0), (0, -+1.00)

Vanilla reference bounds (Blender): X,Y in [-2.07, +2.07], Z in [-0.50, +2.50] (4.13x4.13x3.01m).
Both models span X,Y in [-2.02, +2.02], Z in [-0.48, +2.45] with 1.88m clear belt throats
around Z = +0.55m extending cleanly past +-2.00m ports.

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_splitter_merger.py
"""

from __future__ import annotations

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

REF_SPLITTER = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "CA_Splitter"
    / "Mesh"
    / "SM_Splitter_01.glb"
)
REF_MERGER = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "CA_Merger"
    / "Mesh"
    / "SM_Merger_01.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"


def _build_junction_unit(is_splitter: bool) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_SPLITTER if is_splitter else REF_MERGER, ref_col)
    mats = mp.ensure_t0_materials()
    # Cohesive walnut core + warm oak structural framing on both; Splitter features copper output markings,
    # Merger features bright antique brass + copper converged output markings!
    mat_walnut = mats["M_FF_TimberPlanks"]
    mat_oak = mats["M_FF_WarmOak"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_accent = mats["M_FF_Copper"] if is_splitter else mats["M_FF_Brass"]

    mesh_name = "SM_FF_TimberSplitter" if is_splitter else "SM_FF_TimberMerger"
    prefix = "Splitter" if is_splitter else "Merger"

    parts: list[bpy.types.Object] = []

    # 1. Corner Stone Footings, Warm-Oak Structural Corner Posts & Blackened Forged-Iron Corner Bands
    corner_xy = 1.48
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"{prefix}_CornerFoot_{sx}_{sy}", mp.bm_frustum(-0.48, 0.25, 0.54, 0.54, 0.46, 0.46, cx=sx * corner_xy, cy=sy * corner_xy), mat_stone, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_CornerPost_{sx}_{sy}", mp.bm_box((sx * corner_xy, sy * corner_xy, 1.05), (0.86, 0.86, 1.62)), mat_oak, export_col, 0.02, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_CornerIron_{sx}_{sy}", mp.bm_box((sx * corner_xy, sy * corner_xy, 1.72), (0.94, 0.94, 0.24)), mat_iron, export_col, 0.015, bevel_segments=1))
            # Seated cleanly atop CornerFoot (Z=0.25..1.60) so zero wood corner pokes through stone bevel!
            parts.append(mp.create_part(f"{prefix}_PierButtress_{sx}_{sy}", mp.bm_box((sx * 1.56, sy * 1.56, 0.92), (0.80, 0.80, 1.32)), mat_walnut, export_col, 0.018, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_CornerRivet_{sx}_{sy}", mp.bm_cylinder((sx * 1.56, sy * 1.97, 1.72), 0.042, 0.028, 8, "Y"), mat_accent, export_col, 0.0))

    # 2. Central Switching Hub Floor Sill (Z = -0.46 .. +0.34 m) & Interior Chute Core
    parts.append(mp.create_part(f"{prefix}_BaseSlab", mp.bm_box((0.0, 0.0, -0.22), (3.88, 3.88, 0.52)), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_RollerBed", mp.bm_box((0.0, 0.0, 0.19), (4.00, 4.00, 0.30)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_CentralCore", mp.bm_cylinder((0.0, 0.0, 0.92), 1.06, 1.16, 16 if not is_splitter else 12, "Z"), mat_iron, export_col, 0.015, bevel_segments=1))

    # 3. Four Color-Coded Port Collars overlapping past +-2.00m (exact 1.88m clear throat preserved!)
    port_defs = [
        ("PX", (+1.0, 0.0), True, mat_iron if is_splitter else mat_accent),
        ("NX", (-1.0, 0.0), True, mat_accent if is_splitter else mat_iron),
        ("PY", (0.0, +1.0), False, mat_accent if is_splitter else mat_iron),
        ("NY", (0.0, -1.0), False, mat_accent if is_splitter else mat_iron),
    ]
    for pname, (dx, dy), along_x, mat_port in port_defs:
        cx, cy = dx * 1.92, dy * 1.92
        if along_x:
            parts.append(mp.create_part(f"{prefix}_PortLintel_{pname}", mp.bm_box((cx, cy, 1.54), (0.28, 2.28, 0.24)), mat_port, export_col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_PortSill_{pname}", mp.bm_box((cx, cy, 0.30), (0.28, 2.24, 0.14)), mat_port, export_col, 0.012, bevel_segments=1))
            for s in (-1.0, 1.0):
                parts.append(mp.create_part(f"{prefix}_PortJamb_{pname}_{s}", mp.bm_box((cx, s * 1.05, 0.92), (0.26, 0.22, 1.18)), mat_port, export_col, 0.012, bevel_segments=1))
                parts.append(mp.create_part(f"{prefix}_PortBolt_{pname}_{s}", mp.bm_cylinder((cx + dx * 0.145, s * 1.05, 1.54), 0.045, 0.025, 8, "X"), mat_accent, export_col, 0.0))
        else:
            parts.append(mp.create_part(f"{prefix}_PortLintel_{pname}", mp.bm_box((cx, cy, 1.54), (2.28, 0.28, 0.24)), mat_port, export_col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"{prefix}_PortSill_{pname}", mp.bm_box((cx, cy, 0.30), (2.24, 0.28, 0.14)), mat_port, export_col, 0.012, bevel_segments=1))
            for s in (-1.0, 1.0):
                parts.append(mp.create_part(f"{prefix}_PortJamb_{pname}_{s}", mp.bm_box((s * 1.05, cy, 0.92), (0.22, 0.26, 1.18)), mat_port, export_col, 0.012, bevel_segments=1))
                parts.append(mp.create_part(f"{prefix}_PortBolt_{pname}_{s}", mp.bm_cylinder((s * 1.05, cy + dy * 0.145, 1.54), 0.045, 0.025, 8, "Y"), mat_accent, export_col, 0.0))
        n_axis = ("+X" if dx > 0 else "-X") if along_x else ("+Y" if dy > 0 else "-Y")
        mp.add_port_void_plane(
            parts,
            f"{prefix}_PortVoid_{pname}",
            (dx * 1.68, dy * 1.68, 0.895),
            1.88,
            1.02,
            n_axis,
            export_col,
            thickness=0.06,
            mat_void=mats["M_FF_PortVoid"],
        )

    # 4. Upper Timber Deck & Pitched Walnut Cap Roof (Z = 1.66 .. 2.45 m)
    parts.append(mp.create_part(f"{prefix}_RoofPlate", mp.bm_box((0.0, 0.0, 1.82), (4.06, 4.06, 0.34)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_RoofStep", mp.bm_frustum(1.98, 2.28, 1.86, 1.86, 1.38, 1.38), mat_walnut, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_RoofIronRim", mp.bm_box((0.0, 0.0, 2.30), (2.82, 2.82, 0.12)), mat_iron, export_col, 0.012, bevel_segments=1))

    # 5. Sculpted Metallic Directional V-Chevron Relief on Roof Crown (Z = 2.38..2.48 m)
    arrow_mat = mat_accent
    parts.append(mp.create_part(f"{prefix}_ArrowHub", mp.bm_cylinder((0.0, 0.0, 2.42), 0.34, 0.14, 16, "Z"), arrow_mat, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_ArrowSpineX", mp.bm_box((0.0, 0.0, 2.39), (1.84, 0.20, 0.10)), arrow_mat, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part(f"{prefix}_ArrowBarY", mp.bm_box((0.0, 0.0, 2.38), (0.20, 1.84, 0.09)), arrow_mat, export_col, 0.008, bevel_segments=1))
    if is_splitter:
        # True branching V-chevrons pointing OUTWARD toward -X, +Y, -Y
        parts.append(mp.create_part("SplitWing_NX_A", mp.bm_beam((-1.08, 0.0, 2.41), (-0.70, 0.34, 2.41), 0.14, 0.12), mats["M_FF_Copper"], export_col, 0.006, bevel_segments=1))
        parts.append(mp.create_part("SplitWing_NX_B", mp.bm_beam((-1.08, 0.0, 2.41), (-0.70, -0.34, 2.41), 0.14, 0.12), mats["M_FF_Copper"], export_col, 0.006, bevel_segments=1))
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"SplitWing_Y{sy}_A", mp.bm_beam((0.0, sy * 1.08, 2.41), (0.34, sy * 0.70, 2.41), 0.14, 0.12), mats["M_FF_Copper"], export_col, 0.006, bevel_segments=1))
            parts.append(mp.create_part(f"SplitWing_Y{sy}_B", mp.bm_beam((0.0, sy * 1.08, 2.41), (-0.34, sy * 0.70, 2.41), 0.14, 0.12), mats["M_FF_Copper"], export_col, 0.006, bevel_segments=1))
    else:
        # Prominent copper V-chevron pointing OUTWARD toward +X on Merger
        parts.append(mp.create_part("MergeWing_PX_A", mp.bm_beam((1.14, 0.0, 2.42), (0.68, 0.42, 2.42), 0.16, 0.14), mats["M_FF_Copper"], export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part("MergeWing_PX_B", mp.bm_beam((1.14, 0.0, 2.42), (0.68, -0.42, 2.42), 0.16, 0.14), mats["M_FF_Copper"], export_col, 0.008, bevel_segments=1))
        parts.append(mp.create_part("MergeHubCore", mp.bm_cylinder((0.0, 0.0, 2.48), 0.18, 0.08, 16, "Z"), mats["M_FF_Copper"], export_col, 0.006, bevel_segments=1))

    ucx_boxes = [(f"UCX_{mesh_name}_01", (0.0, 0.0, 0.98), (4.04, 4.04, 2.92))]

    lights = [
        ("Studio_Key_Light", Vector((8.5, -8.5, 9.5)), 2200.0, 5.5),
        ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.5)), 950.0, 7.0),
        ("Studio_Rim_Light", Vector((-6.0, 8.5, 9.0)), 1250.0, 5.5),
    ]
    icon_stem = "T_Icon_TimberSplitter" if is_splitter else "T_Icon_TimberMerger"
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((7.2, -7.4, 6.0)),
        target=Vector((0.0, 0.0, 1.05)),
        lights=lights,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=EXPORT_DIR / "icons" / f"{icon_stem}_256.png",
        icon_512=EXPORT_DIR / "icons" / f"{icon_stem}_512.png",
        cam_lens=44.0,
        texels_per_meter=0.45,
    )


def main() -> int:
    _build_junction_unit(is_splitter=True)
    _build_junction_unit(is_splitter=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
