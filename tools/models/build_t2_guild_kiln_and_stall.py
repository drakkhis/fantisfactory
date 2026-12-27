#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 guild tribute & commerce buildables:
  1. SM_FF_GuildTributeKiln        (Build_ResourceSink_C, Beehive Brick Kiln + staging yard)
  2. SM_FF_GuildQuartermasterStall (Build_ResourceSinkShop_C, Guild Trade Kiosk)

Verified Coordinates:
  - GuildTributeKiln (loc=0, rot=0):
      * Input0: Actor (0, 500, 100)            -> Blender (0.000, -5.000, 1.000) (Hood -> -5.14)
      * Power:  Actor (-361.1, -320.7, 898.5)  -> Blender (-3.611, +3.207, 8.985)
      * Foot_01..04 (488.9,337.8,69.2), (-489.4,337.8,69.2), (-489.1,-322.3,69.2), (889.9,-321.9,69.2)
  - GuildQuartermasterStall (loc=0, rot=0):
      * Foot_01..04 at (+-1.30, +-1.41, 0.347), Hat at (0, 0, 4.757)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_guild_kiln_and_stall.py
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

REF_DIR = REPO_ROOT / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "FactoryGame" / "Buildable" / "Factory"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"

KILN_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (4.889, -3.378, 0.692)),
    ("Foot_02", (-4.894, -3.378, 0.692)),
    ("Foot_03", (-4.891, 3.223, 0.692)),
    ("Foot_04", (8.899, 3.219, 0.692)),
    ("VFX_Socket_Grinder", (0.000, -1.640, 4.451)),
]

STALL_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("Foot_01", (-1.301, -1.419, 0.347)),
    ("Foot_02", (-1.301, 1.411, 0.347)),
    ("Foot_03", (1.309, 1.401, 0.347)),
    ("Foot_04", (1.299, -1.419, 0.347)),
    ("Hat", (0.000, 0.000, 4.757)),
]


def build_guild_tribute_kiln() -> None:
    """Beehive Domed Castle Brick Kiln + East Staging Terrace matching Build_ResourceSink_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_DIR / "ResourceSink" / "Mesh" / "SM_ResourceSink.glb", ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]
    basalt = mats["M_FF_DarkBasalt"]
    parts: list[bpy.types.Object] = []

    # 1. Main Kiln Masonry Plinth + East Staging Terrace covering Foot_01..Foot_04 (X = -5.10..+9.10, Y = -3.70..+3.70)
    parts.append(mp.create_part("Kiln_MainPlinth", mp.bm_frustum(0.0, 1.30, 5.15, 3.90, 4.90, 3.65, cx=0.0, cy=0.0), stone, col, 0.03, bevel_segments=1))
    parts.append(mp.create_part("Kiln_EastTerrace", mp.bm_frustum(0.0, 1.05, 2.35, 3.65, 2.20, 3.45, cx=6.85, cy=0.0), stone, col, 0.03, bevel_segments=1))
    for sname, (fx, fy, _fz) in KILN_SOCKETS:
        parts.append(mp.create_part(f"Kiln_FootPier_{sname}", mp.bm_frustum(0.0, 1.15, 0.52, 0.52, 0.42, 0.42, fx, fy), stone, col, 0.025, bevel_segments=1))
        parts.append(mp.create_part(f"Kiln_FootCollar_{sname}", mp.bm_box((fx, fy, 1.18), (0.90, 0.90, 0.16)), iron, col, 0.012, bevel_segments=1))

    # Stacked charcoal & brick yard pallets atop East Staging Terrace (fills +X footprint richly!)
    for idx, (px, py, pmat) in enumerate([(6.40, -1.65, brick), (7.55, 1.55, basalt), (5.80, 1.80, oak)]):
        parts.append(mp.create_part(f"Kiln_YardPallet_{idx}", mp.bm_box((px, py, 1.15), (1.75, 1.45, 0.22)), oak, col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"Kiln_YardCargo_{idx}", mp.bm_box((px, py, 1.65), (1.42, 1.18, 0.80), (0.0, 0.0, idx * 14.0)), pmat, col, 0.025, bevel_segments=1))
    # Iron safety railing bordering the staging terrace + vertical stanchion posts grounded at Z=1.05m
    parts.append(mp.create_part("Kiln_YardRailN", mp.bm_box((6.85, 3.35, 1.82), (4.20, 0.12, 0.12)), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Kiln_YardRailE", mp.bm_box((8.95, 0.0, 1.82), (0.12, 6.80, 0.12)), iron, col, 0.01, bevel_segments=1))
    for p_idx, (rx, ry) in enumerate([(4.82, 3.35), (6.85, 3.35), (8.95, 3.35), (8.95, 0.0), (8.95, -3.35)]):
        parts.append(mp.create_part(f"Kiln_YardPost_{p_idx}", mp.bm_box((rx, ry, 1.44), (0.14, 0.14, 0.84)), iron, col, 0.01, bevel_segments=1))

    # 2. Iconic Stepped Castle Brick Beehive Dome matching T2_02 Center Study (Z = 1.30..10.80m)
    dome_tiers = [
        (1.30, 3.80, 4.15, 4.05),
        (3.80, 5.90, 4.05, 3.72),
        (5.90, 7.80, 3.72, 3.05),
        (7.80, 9.45, 3.05, 2.05),
        (9.45, 10.80, 2.05, 1.25),
    ]
    for i, (z0, z1, r0, r1) in enumerate(dome_tiers):
        parts.append(mp.create_part(f"Kiln_DomeTier_{i}", mp.bm_cylinder((0.0, 0.0, (z0 + z1) * 0.5), r0, z1 - z0, 20, "Z", radius2=r1), brick, col, 0.025, bevel_segments=1))
    # Riveted wrought-iron tension bands & chimney crown (Z = 10.8..13.9m)
    for bz, br in ((2.10, 4.22), (4.65, 3.96), (7.10, 3.44)):
        parts.append(mp.create_part(f"Kiln_IronHoop_{bz:.1f}", mp.bm_cylinder((0.0, 0.0, bz), br, 0.34, 20, "Z", radius2=br), iron, col, 0.012, bevel_segments=1))

    parts.append(mp.create_part("Kiln_ChimneyCollar", mp.bm_cylinder((0.0, 0.0, 11.00), 1.48, 0.52, 16, "Z", radius2=1.28), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Kiln_ChimneyStack", mp.bm_cylinder((0.0, 0.0, 12.50), 1.18, 2.65, 16, "Z", radius2=0.98), brick, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Kiln_ChimneyCrown", mp.bm_tube_ring((0.0, 0.0, 13.85), 1.18, 0.72, 0.38, 16, "Z"), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Kiln_ChimneyHeatCore", mp.bm_cylinder((0.0, 0.0, 13.50), 0.66, 0.25, 12, "Z"), ember, col, 0.01, bevel_segments=1))

    # 3. Arched Glowing Firebox Doorway protruding past dome rim on +X / Front-Right Side
    parts.append(mp.create_part("Kiln_FireboxFrame", mp.bm_box((4.15, -1.85, 2.35), (1.35, 1.95, 2.10), (0.0, 0.0, -24.0)), stone, col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("Kiln_FireboxGlow", mp.bm_box((4.68, -2.08, 2.15), (0.42, 1.32, 1.42), (0.0, 0.0, -24.0)), ember, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Kiln_GrateDoor", mp.bm_box((4.88, -2.80, 2.15), (0.14, 1.15, 1.48), (0.0, 0.0, 42.0)), iron, col, 0.012, bevel_segments=1))

    # 4. Exact Input0 Conveyor Port Hood at Blender (0.000, -5.000, 1.000) -> extends 14cm to Y = -5.14m
    #    1.88m clear interior width, sill Z = 0.80m, lintel Z = 1.98m
    parts.append(mp.create_part("Kiln_InSill", mp.bm_box((0.0, -4.42, 0.40), (2.42, 1.44, 0.80)), stone, col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("Kiln_InBed", mp.bm_box((0.0, -4.42, 0.82), (1.92, 1.46, 0.12)), iron, col, 0.01, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"Kiln_InCheek_{sx}", mp.bm_box((sx * 1.10, -4.42, 1.42), (0.32, 1.44, 1.18)), iron, col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("Kiln_InLintel", mp.bm_box((0.0, -4.42, 2.04), (2.54, 1.48, 0.22)), iron, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("Kiln_InRoof", mp.bm_box((0.0, -4.35, 2.30), (2.48, 1.42, 0.30)), stone, col, 0.02, bevel_segments=1))
    mp.add_port_void_plane(parts, "Kiln_InPortVoid", (0.0, -4.22, 1.40), 1.86, 1.02, "-Y", col, thickness=0.06, mat_void=mats["M_FF_PortVoid"])

    # 5. Corner Power Mast & Bracing to exact FGPowerConnection = Blender (-3.611, +3.207, 8.985)
    pm_x, pm_y, pm_z = -3.611, 3.207, 8.985
    parts.append(mp.create_part("Kiln_PowPier", mp.bm_frustum(0.0, 1.35, 0.56, 0.56, 0.42, 0.42, pm_x, pm_y), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Kiln_PowMast", mp.bm_box((pm_x, pm_y, 5.05), (0.32, 0.32, 7.60)), iron, col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("Kiln_PowTieMid", mp.bm_beam((-2.80, 2.35, 4.65), (pm_x, pm_y, 4.65), 0.22, 0.22), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Kiln_PowTieTop", mp.bm_beam((-1.85, 1.55, 8.10), (pm_x, pm_y, 8.25), 0.20, 0.20), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Kiln_PowRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.28, 0.19, 0.18, 16, "Z"), iron, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Kiln_PowCoil", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.13, 0.30, 14, "Z"), copper, col, 0.008, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_GuildTributeKiln_02", (6.85, 0.0, 0.90), (4.50, 7.00, 1.80)),
        ("UCX_SM_FF_GuildTributeKiln_03", (pm_x, pm_y, 4.50), (0.70, 0.70, 9.00)),
        ("UCX_SM_FF_GuildTributeKiln_InHood", (0.0, -4.45, 1.22), (2.52, 1.44, 2.44)),
    ]
    ucx_bmeshes = [
        ("UCX_SM_FF_GuildTributeKiln_DomeBot", mp.bm_cylinder((0.0, 0.0, 2.95), 4.20, 5.90, 10, "Z")),
        ("UCX_SM_FF_GuildTributeKiln_DomeMid", mp.bm_cylinder((0.0, 0.0, 7.05), 3.45, 2.30, 10, "Z")),
        ("UCX_SM_FF_GuildTributeKiln_DomeTop", mp.bm_cylinder((0.0, 0.0, 9.70), 2.15, 3.00, 10, "Z")),
        ("UCX_SM_FF_GuildTributeKiln_Chimney", mp.bm_cylinder((0.0, 0.0, 12.60), 1.22, 2.80, 10, "Z")),
    ]
    lights = [
        ("Studio_Key_Light", Vector((16.5, -18.5, 18.0)), 6200.0, 9.0),
        ("Studio_Fill_Light", Vector((-16.5, -13.0, 12.5)), 2600.0, 11.0),
        ("Studio_Rim_Light", Vector((-11.0, 18.0, 15.0)), 3400.0, 9.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GuildTributeKiln",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((21.5, -23.5, 15.2)),
        target=Vector((1.6, 0.0, 6.4)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_GuildTributeKiln.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GuildTributeKiln.fbx",
        icon_256=EXPORT_DIR / "icons" / "T_Icon_GuildTributeKiln_256.png",
        icon_512=EXPORT_DIR / "icons" / "T_Icon_GuildTributeKiln_512.png",
        cam_lens=36.0,
        texels_per_meter=0.32,
        sockets=KILN_SOCKETS,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_GuildTributeKiln.png",
        ucx_bmeshes=ucx_bmeshes,
    )


def build_guild_quartermaster_stall() -> None:
    """Dressed-Stone & Oak Guild Quartermaster Stall matching Build_ResourceSinkShop_C."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_DIR / "ResourceSinkShop" / "Mesh" / "SM_ResourceSinkShop_01.glb", ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # 1. Dressed-Stone Platform Base (X in [-1.42,+1.42], Y in [-2.36,+2.36], Z in [0.0,0.44])
    parts.append(mp.create_part("Stall_Plinth", mp.bm_frustum(0.0, 0.42, 1.42, 2.36, 1.34, 2.26, 0.0, 0.0), stone, col, 0.02, bevel_segments=1))
    # Rear stone masonry booth wall slotted inside corner posts (Y in [-1.78, +1.78], zero coplanar z-fighting)
    parts.append(mp.create_part("Stall_BackWall", mp.bm_box((-1.16, 0.0, 1.72), (0.22, 3.58, 2.60)), stone, col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("Stall_CounterBody", mp.bm_box((0.55, 0.0, 0.88), (0.86, 3.80, 0.92)), oak, col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("Stall_CounterTop", mp.bm_box((0.60, 0.0, 1.38), (1.08, 4.02, 0.14)), stone, col, 0.016, bevel_segments=1))

    # 4 corner oak booth columns + upper timber lintels (Z = 0.42..3.35)
    for px in (-1.18, 1.05):
        for py in (-1.92, 1.92):
            parts.append(mp.create_part(f"Stall_Post_{px:.1f}_{py:.1f}", mp.bm_box((px, py, 1.88), (0.26, 0.26, 2.95)), oak, col, 0.015, bevel_segments=1))
            parts.append(mp.create_part(f"Stall_Collar_{px:.1f}_{py:.1f}", mp.bm_box((px, py, 3.28), (0.32, 0.32, 0.18)), iron, col, 0.01, bevel_segments=1))
    for py in (-1.92, 1.92):
        parts.append(mp.create_part(f"Stall_HeaderX_{py:.1f}", mp.bm_box((-0.06, py, 3.28), (2.52, 0.26, 0.26)), oak, col, 0.014, bevel_segments=1))
    for px in (-1.18, 1.05):
        parts.append(mp.create_part(f"Stall_HeaderY_{px:.1f}", mp.bm_box((px, 0.0, 3.28), (0.26, 4.10, 0.26)), oak, col, 0.014, bevel_segments=1))

    # 2. Pitched Gable Plank Canopy Roof (Z = 3.35..4.78m, ridge along Y)
    for gy_end in (-2.05, 2.05):
        parts.append(mp.create_part(f"Stall_GableTymp_{gy_end:.1f}", mp.bm_frustum(3.38, 4.62, 1.24, 0.10, 0.14, 0.08, -0.06, gy_end), planks, col, 0.012, bevel_segments=1))
    for sx, tilt in ((-1.0, -34.0), (1.0, 34.0)):
        parts.append(mp.create_part(f"Stall_Roof_{sx}", mp.bm_box((-0.06 + sx * 0.72, 0.0, 4.02), (1.72, 4.65, 0.14), (0.0, tilt, 0.0)), planks, col, 0.015, bevel_segments=1))
    mp.add_gable_roof_details(parts, "Stall_RoofDetail", (-0.06, 0.0), 3.38, 4.68, 2.68, 4.65, "Y", oak, iron, col, n_rafters=3, beam_t=0.14)
    parts.append(mp.create_part("Stall_HatPost", mp.bm_cylinder((0.0, 0.0, 4.78), 0.10, 0.28, 12, "Z"), brass, col, 0.008, bevel_segments=1))

    # 3. Counter Props: Brass Trade Balance Scale, Guild Ledger & Hanging Medallion Sign
    parts.append(mp.create_part("Stall_ScaleStem", mp.bm_cylinder((0.68, -0.95, 1.72), 0.04, 0.56, 10, "Z"), brass, col, 0.005, bevel_segments=1))
    parts.append(mp.create_part("Stall_ScaleArm", mp.bm_box((0.68, -0.95, 1.98), (0.05, 0.54, 0.04)), brass, col, 0.004, bevel_segments=1))
    for dy in (-0.24, 0.24):
        parts.append(mp.create_part(f"Stall_ScalePan_{dy:.2f}", mp.bm_cylinder((0.68, -0.95 + dy, 1.78), 0.12, 0.04, 12, "Z"), brass, col, 0.004, bevel_segments=1))
    parts.append(mp.create_part("Stall_LedgerBook", mp.bm_box((0.62, 0.85, 1.50), (0.42, 0.56, 0.10), (0.0, 0.0, 12.0)), leather, col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("Stall_SignBracket", mp.bm_box((1.24, 0.0, 2.98), (0.36, 0.10, 0.10)), iron, col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("Stall_GuildCoin", mp.bm_cylinder((1.34, 0.0, 2.66), 0.28, 0.08, 16, "X"), brass, col, 0.008, bevel_segments=1))

    ucx_boxes = [
        ("UCX_SM_FF_GuildQuartermasterStall_01", (0.0, 0.0, 2.35), (2.84, 4.70, 4.70)),
    ]
    lights = [
        ("Studio_Key_Light", Vector((6.8, -6.8, 6.4)), 1400.0, 4.2),
        ("Studio_Fill_Light", Vector((-6.2, -5.0, 4.4)), 650.0, 5.5),
        ("Studio_Rim_Light", Vector((-4.5, 6.8, 5.8)), 900.0, 4.2),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_GuildQuartermasterStall",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((6.4, -6.2, 4.2)),
        target=Vector((0.0, 0.0, 2.25)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_GuildQuartermasterStall.blend",
        fbx_out=EXPORT_DIR / "SM_FF_GuildQuartermasterStall.fbx",
        icon_256=EXPORT_DIR / "icons" / "T_Icon_GuildQuartermasterStall_256.png",
        icon_512=EXPORT_DIR / "icons" / "T_Icon_GuildQuartermasterStall_512.png",
        cam_lens=45.0,
        texels_per_meter=0.45,
        sockets=STALL_SOCKETS,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_GuildQuartermasterStall.png",
    )


def main() -> int:
    build_guild_tribute_kiln()
    build_guild_quartermaster_stall()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
