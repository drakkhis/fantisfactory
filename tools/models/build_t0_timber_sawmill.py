#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 Guild Shaping Mill (SM_FF_TimberSawmill),
replacing vanilla Constructor Mk.1 (Build_ConstructorMk1_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,0,0), rot=(0,0,0)):
  - UE Local = Actor = (+100*bx, -100*by, +100*bz) cm
  - Input0:              Actor (0, -300, 100)       -> Blender (0.00, +3.00, 1.00)
  - Output0:             Actor (0, +300, 100)       -> Blender (0.00, -3.00, 1.00)
  - PowerInput:          Actor (+210, -470, 687.2)  -> Blender (+2.10, +4.70, 6.872)
  - ProductionIndicator: Actor (-225, -365, 455)    -> Blender (-2.25, +3.65, 4.55)
  - Sockets:             4x foot_01..foot_04 under corner plinths at Z = 1.00 m

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_timber_sawmill.py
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

REF_STATIC_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "ConstructorMk1"
    / "Mesh"
    / "ConstructorMk1_static.glb"
)
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_TimberSawmill.blend"
FBX_OUT = EXPORT_DIR / "SM_FF_TimberSawmill.fbx"
ICON_256 = EXPORT_DIR / "icons" / "T_Icon_TimberSawmill_256.png"
ICON_512 = EXPORT_DIR / "icons" / "T_Icon_TimberSawmill_512.png"


def _add_hood_portal(
    parts: list[bpy.types.Object],
    tag: str,
    sy: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_output: bool = False,
) -> None:
    """Build 1.88 m interior-clear conveyor hood extending 12 cm past Input0/Output0 (Y = +-3.00) (Input=Iron, Output=Brass)."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    stone = mats["M_FF_RoughStone"]
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]

    y_center = sy * 2.70
    y_len = 0.84  # Spans [2.28, 3.12], 12 cm overlap past Y = +-3.00
    parts.append(
        mp.create_part(
            f"PortStoneBase_{tag}",
            mp.bm_frustum(0.0, 0.47, 1.38, 0.46, 1.30, 0.42, cx=0.0, cy=y_center),
            stone,
            col,
            0.02,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            f"PortSill_{tag}",
            mp.bm_box((0.0, y_center, 0.59), (2.70, y_len, 0.30)),
            oak,
            col,
            0.015,
            bevel_segments=1,
        )
    )
    parts.append(
        mp.create_part(
            f"PortBedPlate_{tag}",
            mp.bm_box((0.0, sy * 2.66, 0.78), (1.88, y_len - 0.08, 0.14)),
            frame_mat,
            col,
            0.0,
        )
    )
    parts.append(
        mp.create_part(
            f"PortMouthRoller_{tag}",
            mp.bm_cylinder((0.0, sy * 2.90, 0.89), 0.065, 1.66, 10, "X"),
            planks,
            col,
            0.0,
        )
    )
    for sx in (-1.0, 1.0):
        parts.append(
            mp.create_part(
                f"PortCheek_{tag}_{sx}",
                mp.bm_box((sx * 1.15, y_center, 1.42), (0.42, y_len, 1.48)),
                frame_mat,
                col,
                0.015,
                bevel_segments=1,
            )
        )
        mp.add_riveted_iron_strap(
            parts,
            f"PortCheekStrap_{tag}_{sx}",
            (sx * 1.385, y_center, 1.40),
            (0.06, 0.44, 1.08),
            frame_mat,
            col,
            rivet_count=2,
            rivet_axis="Z",
            rivet_face="+X" if sx > 0 else "-X",
            bevel=0.0,
        )
        parts.append(
            mp.create_part(
                f"PortTie_{tag}_{sx}",
                mp.bm_box((sx * 1.70, sy * 2.52, 1.98), (1.12, 0.32, 0.26)),
                oak,
                col,
                0.0,
            )
        )
    parts.append(
        mp.create_part(
            f"PortLintel_{tag}",
            mp.bm_box((0.0, y_center, 1.98), (2.92, y_len + 0.08, 0.24)),
            frame_mat,
            col,
            0.01,
            bevel_segments=1,
        )
    )
    # Solid oak gable pediment + pitched dark-walnut portal gable cap + ridge strip
    parts.append(
        mp.create_part(
            f"PortHoodGable_{tag}",
            mp.bm_frustum(2.06, 2.52, 1.42, y_len * 0.46, 0.08, y_len * 0.44, cx=0.0, cy=y_center),
            oak,
            col,
            0.0,
        )
    )
    for sx in (-1.0, 1.0):
        parts.append(
            mp.create_part(
                f"PortHoodSlope_{tag}_{sx}",
                mp.bm_box((sx * 0.78, y_center, 2.34), (1.66, y_len + 0.16, 0.14), rot_deg=(0.0, sx * 16.0, 0.0)),
                planks,
                col,
                0.012,
                bevel_segments=1,
            )
        )
    parts.append(
        mp.create_part(
            f"PortHoodRidge_{tag}",
            mp.bm_box((0.0, y_center, 2.57), (0.28, y_len + 0.20, 0.14)),
            frame_mat,
            col,
            0.0,
        )
    )
    mp.add_port_void_plane(
        parts,
        f"PortVoid_{tag}",
        (0.0, sy * 2.38, 1.36),
        1.86,
        0.98,
        "+Y" if sy > 0 else "-Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )


def _add_tool_and_lamp_bay(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build +X Guild die & wire-spool workbench plus post-anchored caged warm-amber work lamp."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]

    # Timber workbench along +X flank (X in [1.46, 2.12], Y in [-1.52, +1.52], top Z = 1.24)
    parts.append(mp.create_part("ToolBenchTop", mp.bm_box((1.79, 0.0, 1.18), (0.66, 3.04, 0.12)), oak, col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("ToolBenchShelf", mp.bm_box((1.79, 0.0, 0.76), (0.56, 2.86, 0.09)), planks, col, 0.0))
    for lx in (1.53, 2.04):
        for ly in (-1.38, 0.0, 1.38):
            parts.append(mp.create_part(f"ToolBenchLeg_{lx:.2f}_{ly:.2f}", mp.bm_box((lx, ly, 0.74), (0.11, 0.11, 0.88)), oak, col, 0.0))

    # Slotted shaping-die rack holding 3 spare wrought-iron & brass forging/extrusion dies
    parts.append(mp.create_part("DieRackBase", mp.bm_box((1.84, 0.88, 1.29), (0.42, 0.96, 0.14)), planks, col, 0.0))
    for idx, dy in enumerate((0.58, 0.88, 1.18)):
        d_mat = brass if idx == 1 else iron
        parts.append(mp.create_part(f"SpareDieBody_{idx}", mp.bm_box((1.84, dy, 1.49), (0.28, 0.14, 0.30)), d_mat, col, 0.0))
        parts.append(mp.create_part(f"SpareDieTenon_{idx}", mp.bm_cylinder((1.84, dy, 1.66), 0.055, 0.08, 8, "Z"), brass if idx != 1 else iron, col, 0.0))

    # Wound Copper Wire Reel on A-frame cradle (shows wire-drawing craft alongside metal stamping)
    spool_y = -0.88
    spool_z = 1.54
    for sy_s in (-0.22, 0.22):
        parts.append(mp.create_part(f"SpoolCradle_{sy_s}", mp.bm_beam((1.66, spool_y + sy_s, 1.22), (1.84, spool_y + sy_s, spool_z), 0.075, 0.075), oak, col, 0.0))
        parts.append(mp.create_part(f"SpoolCradleBack_{sy_s}", mp.bm_beam((2.02, spool_y + sy_s, 1.22), (1.84, spool_y + sy_s, spool_z), 0.075, 0.075), oak, col, 0.0))
        parts.append(mp.create_part(f"SpoolFlange_{sy_s}", mp.bm_cylinder((1.84, spool_y + sy_s * 0.72, spool_z), 0.24, 0.04, 12, "Y"), iron, col, 0.0))
    parts.append(mp.create_part("SpoolAxle", mp.bm_cylinder((1.84, spool_y, spool_z), 0.038, 0.56, 8, "Y"), iron, col, 0.0))
    parts.append(mp.create_part("SpoolCopperCoil", mp.bm_cylinder((1.84, spool_y, spool_z), 0.18, 0.26, 12, "Y"), copper, col, 0.0))

    # Compact smithing bench anvil block & oak mallet between die rack and copper spool
    parts.append(mp.create_part("BenchBlockBase", mp.bm_box((1.80, -0.02, 1.29), (0.34, 0.36, 0.14)), iron, col, 0.0))
    parts.append(mp.create_part("BenchMalletHead", mp.bm_cylinder((1.80, -0.02, 1.42), 0.065, 0.18, 10, "X"), iron, col, 0.0))
    parts.append(mp.create_part("BenchMalletHandle", mp.bm_beam((1.80, -0.02, 1.42), (1.76, 0.22, 1.39), 0.035, 0.035), oak, col, 0.0))

    # Grounded Wrought-Iron Lamp Standard bolted directly atop SideMidBeam (+X = +2.20, Z = 2.55) -> no floating parts!
    lx, ly, lz = 1.76, 1.15, 3.16
    parts.append(mp.create_part("WorkLampBeamCollar", mp.bm_box((2.20, ly, 2.55), (0.34, 0.34, 0.34)), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampPost", mp.bm_box((2.20, ly, 3.14), (0.12, 0.12, 0.96)), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampArm", mp.bm_beam((2.20, ly, 3.54), (lx, ly, 3.54), 0.10, 0.10), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampBrace", mp.bm_beam((2.20, ly, 3.04), (lx + 0.08, ly, 3.52), 0.075, 0.075), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampRod", mp.bm_cylinder((lx, ly, 3.40), 0.032, 0.28, 8, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampHood", mp.bm_cylinder((lx, ly, lz + 0.18), 0.24, 0.16, 10, "Z", radius2=0.08), copper, col, 0.0))
    parts.append(mp.create_part("WorkLampCore", mp.bm_cylinder((lx, ly, lz - 0.03), 0.10, 0.22, 10, "Z"), ember, col, 0.0))
    parts.append(mp.create_part("WorkLampBotRing", mp.bm_tube_ring((lx, ly, lz - 0.17), 0.16, 0.10, 0.055, 10, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("WorkLampFinial", mp.bm_cylinder((lx, ly, lz - 0.22), 0.02, 0.10, 8, "Z", radius2=0.09), brass, col, 0.0))
    for k in range(4):
        ang = k * (math.pi * 0.5) + math.pi * 0.25
        parts.append(
            mp.create_part(
                f"WorkLampCage_{k}",
                mp.bm_cylinder((lx + 0.14 * math.cos(ang), ly + 0.14 * math.sin(ang), lz - 0.03), 0.018, 0.28, 6, "Z"),
                iron,
                col,
                0.0,
            )
        )


def build_guild_shaping_mill() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_brick = mats["M_FF_CastleBrick"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_brass = mats["M_FF_Brass"]
    mat_leather = mats["M_FF_Leather"]

    parts: list[bpy.types.Object] = []

    # 1. Grounded Rough-Stone Corner Plinths, Castle-Brick Pedestal & Heavy Timber Gantry Frame
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"StonePlinth_{sx}_{sy}",
                    mp.bm_frustum(0.0, 0.54, 0.56, 0.56, 0.44, 0.44, cx=sx * 2.20, cy=sy * 2.45),
                    mat_stone,
                    export_col,
                    0.022,
                    bevel_segments=1,
                )
            )
            parts.append(
                mp.create_part(
                    f"PostCollar_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 0.64), (0.50, 0.50, 0.26)),
                    mat_iron,
                    export_col,
                    0.0,
                )
            )
            parts.append(
                mp.create_part(
                    f"CornerPost_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 2.95), (0.42, 0.42, 4.86)),
                    mat_oak,
                    export_col,
                    0.018,
                    bevel_segments=1,
                )
            )
            parts.append(
                mp.create_part(
                    f"MidPostCollar_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 2.55), (0.49, 0.49, 0.32)),
                    mat_iron,
                    export_col,
                    0.0,
                )
            )
            parts.append(
                mp.create_part(
                    f"TopIronCap_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 5.40), (0.50, 0.50, 0.44)),
                    mat_iron,
                    export_col,
                    0.0,
                )
            )
            parts.append(
                mp.create_part(
                    f"KneeY_{sx}_{sy}",
                    mp.bm_beam((sx * 2.20, sy * 2.35, 3.92), (sx * 2.20, sy * 1.15, 5.34), 0.22, 0.22),
                    mat_oak,
                    export_col,
                    0.0,
                )
            )
            parts.append(
                mp.create_part(
                    f"KneeX_{sx}_{sy}",
                    mp.bm_beam((sx * 2.10, sy * 2.45, 4.08), (sx * 0.95, sy * 2.45, 5.34), 0.22, 0.22),
                    mat_oak,
                    export_col,
                    0.0,
                )
            )
        # Side oak perimeter sills & upper tie rails
        parts.append(mp.create_part(f"SideSill_{sx}", mp.bm_box((sx * 2.20, 0.0, 0.42), (0.34, 4.48, 0.34)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"SideMidBeam_{sx}", mp.bm_box((sx * 2.20, 0.0, 2.55), (0.28, 4.50, 0.28)), mat_oak, export_col, 0.014, bevel_segments=1))
        # Proud exterior side masonry apron trim on -X/+X flanks (Z = 0..0.44)
        parts.append(mp.create_part(f"PedestalButtress_{sx}", mp.bm_box((sx * 1.78, 0.0, 0.40), (0.36, 1.35, 0.72)), mat_stone, export_col, 0.018, bevel_segments=1))
        mp.add_riveted_iron_strap(
            parts,
            f"PedestalCramp_{sx}",
            (sx * 1.98, 0.0, 0.56),
            (0.08, 1.05, 0.14),
            mat_iron,
            export_col,
            rivet_count=3,
            rivet_axis="Y",
            rivet_face="+X" if sx > 0 else "-X",
            bevel=0.0,
        )

    # Central Stepped Rough-Stone & Castle-Brick Machine Pedestal (cleanly overlapped layers)
    parts.append(mp.create_part("MasonryBaseSkirt", mp.bm_frustum(0.0, 0.38, 1.72, 1.82, 1.62, 1.72), mat_stone, export_col, 0.025, bevel_segments=1))
    parts.append(mp.create_part("MasonryBrickCore", mp.bm_box((0.0, 0.0, 0.56), (3.16, 3.36, 0.42)), mat_brick, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("MasonryStoneTopRim", mp.bm_box((0.0, 0.0, 0.75), (3.24, 3.44, 0.12)), mat_stone, export_col, 0.012, bevel_segments=1))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(mp.create_part(f"PedestalCornerIron_{sx}_{sy}", mp.bm_box((sx * 1.56, sy * 1.66, 0.56), (0.18, 0.18, 0.38)), mat_iron, export_col, 0.0))

    # 2. Full Timber Gable Workshop Canopy (spans Y = -2.45..+2.45 with overhanging eaves & battens)
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TopBeamX_{sy}", mp.bm_box((0.0, sy * 2.45, 5.40), (4.00, 0.36, 0.36)), mat_oak, export_col, 0.016, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"TopBeamY_{sx}", mp.bm_box((sx * 2.20, 0.0, 5.40), (0.36, 4.50, 0.36)), mat_oak, export_col, 0.016, bevel_segments=1))
    parts.append(mp.create_part("CenterCrossBeam", mp.bm_box((0.0, 0.0, 5.40), (4.04, 0.40, 0.40)), mat_oak, export_col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("RidgeBeam", mp.bm_box((0.0, 0.0, 6.32), (0.30, 5.18, 0.30)), mat_oak, export_col, 0.0))
    for gy_end in (-2.44, 2.44):
        parts.append(mp.create_part(f"GableTympanum_{gy_end:.2f}", mp.bm_frustum(5.46, 6.34, 2.26, 0.07, 0.14, 0.05, cx=0.0, cy=gy_end), mat_planks, export_col, 0.0))
        parts.append(mp.create_part(f"GablePeakClamp_{gy_end:.2f}", mp.bm_box((0.0, gy_end, 6.46), (0.48, 0.42, 0.38)), mat_iron, export_col, 0.0))
        parts.append(mp.create_part(f"RidgeFinial_{gy_end:.2f}", mp.bm_cylinder((0.0, gy_end * 1.03, 6.74), 0.09, 0.32, 8, "Z", radius2=0.02), mat_copper, export_col, 0.0))
    for ry in (-2.45, -0.82, 0.82, 2.45):
        is_end = abs(ry) > 2.0
        kp_y = 0.28 if is_end else 0.18
        parts.append(mp.create_part(f"KingPost_{ry:.2f}", mp.bm_box((0.0, ry, 5.92), (0.24, kp_y, 0.80)), mat_oak, export_col, 0.0))
        parts.append(mp.create_part(f"CollarTie_{ry:.2f}", mp.bm_box((0.0, ry, 5.78), (2.25, kp_y * 0.85, 0.16)), mat_oak, export_col, 0.0))
        for sx in (-1.0, 1.0):
            bw = 0.22 if is_end else 0.16
            by_w = 0.24 if is_end else 0.14
            parts.append(mp.create_part(f"Rafter_{ry:.2f}_{sx}", mp.bm_beam((sx * 0.13, ry, 6.28), (sx * 2.52, ry, 5.42), bw, by_w), mat_oak, export_col, 0.0))
    for sx in (-1.0, 1.0):
        slope = sx * 20.5
        parts.append(mp.create_part(f"CanopyPlanks_{sx}", mp.bm_box((sx * 1.32, 0.0, 6.02), (2.78, 5.24, 0.14), rot_deg=(0.0, slope, 0.0)), mat_planks, export_col, 0.014, bevel_segments=1))
        for by_b in (-2.05, -1.02, 0.0, 1.02, 2.05):
            parts.append(mp.create_part(f"RoofBatten_{sx}_{by_b:.2f}", mp.bm_box((sx * 1.34, by_b, 6.10), (2.74, 0.09, 0.08), rot_deg=(0.0, slope, 0.0)), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("CanopyIronCap", mp.bm_box((0.0, 0.0, 6.52), (0.38, 5.26, 0.14)), mat_iron, export_col, 0.0))

    # 3. Hooded Conveyor Portals at Input0 (Y = +3.00 -> +3.12) & Output0 (Y = -3.00 -> -3.12)
    _add_hood_portal(parts, "In", +1.0, mats, export_col, is_output=False)
    _add_hood_portal(parts, "Out", -1.0, mats, export_col, is_output=True)

    # 4. Iron-Plated Feed Trough, Turned Rollers, Work Clamps & Central Anvil-Die Shaping Bed
    parts.append(mp.create_part("FeedBedOakFloor", mp.bm_box((0.0, 0.0, 0.78), (1.74, 6.08, 0.16)), mat_oak, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("FeedBedIronWear", mp.bm_box((0.0, 0.0, 0.87), (1.36, 4.42, 0.07)), mat_iron, export_col, 0.0))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"FeedCheekOak_{sx}", mp.bm_box((sx * 0.80, 0.0, 1.04), (0.18, 4.44, 0.38)), mat_oak, export_col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"FeedCheekIronRail_{sx}", mp.bm_box((sx * 0.80, 0.0, 1.24), (0.20, 4.40, 0.09)), mat_iron, export_col, 0.0))
    for ry in (1.88, 1.30, -1.30, -1.88):
        parts.append(mp.create_part(f"FeedRollerDrum_{ry:.2f}", mp.bm_cylinder((0.0, ry, 0.92), 0.085, 1.38, 10, "X"), mat_planks, export_col, 0.0))
        parts.append(mp.create_part(f"FeedRollerAxle_{ry:.2f}", mp.bm_cylinder((0.0, ry, 0.92), 0.036, 1.84, 8, "X"), mat_iron, export_col, 0.0))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"RollerBearing_{ry:.2f}_{sx}", mp.bm_box((sx * 0.92, ry, 0.93), (0.12, 0.16, 0.18)), mat_brass, export_col, 0.0))

    # Central Forged Anvil / Shaping Bolster & Side Brass Clamp Handwheels
    parts.append(mp.create_part("AnvilBasePlate", mp.bm_box((0.0, 0.0, 0.94), (1.42, 1.22, 0.18)), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("AnvilDieBolster", mp.bm_box((0.0, 0.0, 1.08), (1.16, 0.88, 0.18)), mat_iron, export_col, 0.012, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"AnvilDieGuide_{sx}", mp.bm_box((sx * 0.44, 0.0, 1.20), (0.18, 0.74, 0.12)), mat_brass, export_col, 0.0))
    mp.add_handwheel_valve(parts, "WorkClampWheelL", (-1.14, 0.36, 1.08), "-X", 0.22, mat_brass, mat_iron, export_col)
    mp.add_handwheel_valve(parts, "WorkClampWheelR", (-1.14, -0.36, 1.08), "-X", 0.22, mat_brass, mat_iron, export_col)

    # 5. Overhead Cam-Driven Drop-Hammer / Screw-Press Assembly & Meshed Gear Train
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"PressStanchion_{sx}", mp.bm_box((sx * 1.14, 0.0, 2.72), (0.30, 0.40, 3.92)), mat_oak, export_col, 0.014, bevel_segments=1))
        parts.append(mp.create_part(f"PressStanchionBase_{sx}", mp.bm_box((sx * 1.14, 0.0, 0.88), (0.42, 0.54, 0.24)), mat_iron, export_col, 0.0))
        parts.append(mp.create_part(f"PressStanchionPlate_{sx}", mp.bm_box((sx * 1.30, 0.0, 2.70), (0.06, 0.30, 3.40)), mat_iron, export_col, 0.0))
        parts.append(mp.create_part(f"PressGuideRod_{sx}", mp.bm_cylinder((sx * 0.84, 0.0, 2.66), 0.055, 3.22, 10, "Z"), mat_iron, export_col, 0.0))
        parts.append(mp.create_part(f"PressCrownBraceY_{sx}", mp.bm_beam((sx * 1.14, 0.0, 4.38), (sx * 1.14, 1.45, 5.36), 0.16, 0.16), mat_oak, export_col, 0.0))
        parts.append(mp.create_part(f"PressCrownBraceYBack_{sx}", mp.bm_beam((sx * 1.14, 0.0, 4.38), (sx * 1.14, -1.45, 5.36), 0.16, 0.16), mat_oak, export_col, 0.0))

    # Moving drop-hammer ram, crosshead & screw spindle split to SM_FF_TimberSawmill_PressRam!
    parts.append(mp.create_part("PressThrustNut", mp.bm_cylinder((0.0, 0.0, 4.02), 0.24, 0.34, 8, "Z"), mat_brass, export_col, 0.0))

    parts.append(mp.create_part("PressCrownBeam", mp.bm_box((0.0, 0.0, 4.24), (4.06, 0.44, 0.36)), mat_oak, export_col, 0.014, bevel_segments=1))
    parts.append(mp.create_part("PressCrownSaddle", mp.bm_box((0.0, 0.0, 4.26), (1.26, 0.56, 0.44)), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("CamShaftAxle", mp.bm_cylinder((-0.65, 0.0, 4.42), 0.095, 3.22, 12, "X"), mat_iron, export_col, 0.0))

    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"CamLobe_{sx}", mp.bm_cylinder((sx * 0.42, 0.04, 4.42), 0.24, 0.16, 12, "X"), mat_brass, export_col, 0.0))

    parts.append(mp.create_part("BullGear", mp.bm_spur_gear((-1.58, 0.0, 4.42), 0.76, 0.62, 0.12, 0.22, n_teeth=14, axis="X"), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("BullGearBrassHub", mp.bm_cylinder((-1.58, 0.0, 4.42), 0.26, 0.28, 12, "X"), mat_brass, export_col, 0.0))
    parts.append(mp.create_part("PinionGear", mp.bm_spur_gear((-1.58, 0.0, 3.25), 0.50, 0.39, 0.11, 0.22, n_teeth=10, axis="X"), mat_brass, export_col, 0.0))
    parts.append(mp.create_part("CamBearingCapLeft", mp.bm_box((-2.20, 0.0, 4.42), (0.34, 0.38, 0.32)), mat_brass, export_col, 0.0))
    parts.append(mp.create_part("CamBearingPostLeft", mp.bm_box((-2.20, 0.0, 3.84), (0.34, 0.38, 0.96)), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("FlywheelBearingPost", mp.bm_box((-2.20, 0.0, 2.90), (0.36, 0.44, 0.80)), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("FlywheelPillowCap", mp.bm_box((-2.20, 0.0, 3.25), (0.38, 0.48, 0.34)), mat_brass, export_col, 0.0))

    # 6. Static Drive Axle & Leather Belt Transmission (8-spoked flywheel split to SM_FF_TimberSawmill_Flywheel!)
    fw_x, fw_z, fw_r = -2.56, 3.25, 1.32
    parts.append(mp.create_part("DriveAxleShaft", mp.bm_cylinder((-2.02, 0.0, fw_z), 0.10, 1.62, 12, "X"), mat_iron, export_col, 0.0))

    pul_y, pul_z, pul_r = -1.70, 1.25, 0.44
    parts.append(mp.create_part("LowerPulleyStonePed", mp.bm_box((-2.20, pul_y, 0.42), (0.56, 0.64, 0.84)), mat_stone, export_col, 0.015, bevel_segments=1))
    parts.append(mp.create_part("LowerPulleyOakBlock", mp.bm_box((-2.20, pul_y, 1.04), (0.44, 0.52, 0.44)), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("LowerPulleyPillow", mp.bm_box((-2.20, pul_y, pul_z), (0.36, 0.42, 0.28)), mat_brass, export_col, 0.0))
    parts.append(mp.create_part("LowerPulleyRim", mp.bm_tube_ring((fw_x, pul_y, pul_z), pul_r, pul_r - 0.10, 0.22, segments=16, axis="X"), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("LowerPulleyHub", mp.bm_cylinder((fw_x + 0.15, pul_y, pul_z), 0.14, 0.58, 12, "X"), mat_copper, export_col, 0.0))
    parts.append(mp.create_part("LeatherBeltUpper", mp.bm_beam((fw_x, -1.27, 3.73), (fw_x, -2.15, 1.42), 0.16, 0.05), mat_leather, export_col, 0.0))
    parts.append(mp.create_part("LeatherBeltLower", mp.bm_beam((fw_x, 0.68, 2.07), (fw_x, -1.46, 0.83), 0.16, 0.05), mat_leather, export_col, 0.0))
    parts.append(mp.create_part("BeltTensionWheel", mp.bm_cylinder((fw_x, -1.89, 2.64), 0.16, 0.20, 12, "X"), mat_brass, export_col, 0.0))
    parts.append(mp.create_part("BeltTensionArm", mp.bm_beam((-2.20, -2.45, 2.55), (fw_x, -1.89, 2.64), 0.09, 0.09), mat_iron, export_col, 0.0))

    # 7. Right-Side (+X) Guild Tool, Die & Copper Wire-Spool Bay + Post-Anchored Work Lamp
    _add_tool_and_lamp_bay(parts, mats, export_col)

    # 8. Power Mast anchored to exact PowerInput = Blender (+2.10, +4.70, 6.872)
    pm_x, pm_y, pm_z = 2.10, 4.70, 6.872
    parts.append(mp.create_part("PowerMast_Plinth", mp.bm_frustum(0.0, 0.50, 0.42, 0.42, 0.32, 0.32, cx=pm_x, cy=pm_y), mat_stone, export_col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_Collar", mp.bm_box((pm_x, pm_y, 0.58), (0.34, 0.34, 0.22)), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("PowerMast_Shaft", mp.bm_box((pm_x, pm_y, (0.50 + pm_z - 0.14) * 0.5), (0.26, 0.26, pm_z - 0.64)), mat_oak, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("PowerMast_StrutDiag", mp.bm_beam((2.20, 2.45, 3.65), (pm_x, pm_y, 5.20), 0.18, 0.18), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("PowerMast_StrutTop", mp.bm_beam((2.20, 2.45, 5.40), (pm_x, pm_y, 5.40), 0.18, 0.18), mat_oak, export_col, 0.0))
    parts.append(mp.create_part("PowerMast_InsulatorRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.28, 0.19, 0.18, segments=14, axis="Z"), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("PowerMast_CopperCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.12, 0.28, 10, "Z"), mat_copper, export_col, 0.0))
    parts.append(mp.create_part("PowerMast_Finial", mp.bm_box((pm_x, pm_y, pm_z + 0.18), (0.20, 0.20, 0.14)), mat_iron, export_col, 0.0))

    # 9. Wrought-Iron Bracket anchored at exact BP_ProductionIndicator = Blender (-2.25, +3.65, 4.55)
    ind_x, ind_y, ind_z = -2.25, 3.65, 4.55
    parts.append(mp.create_part("Indicator_PostCollar", mp.bm_box((-2.20, 2.45, ind_z), (0.48, 0.48, 0.26)), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("Indicator_Arm", mp.bm_beam((-2.20, 2.45, ind_z), (ind_x, ind_y, ind_z), 0.14, 0.16), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("Indicator_Brace", mp.bm_beam((-2.20, 2.45, ind_z - 0.68), (ind_x, ind_y - 0.15, ind_z), 0.10, 0.10), mat_iron, export_col, 0.0))
    parts.append(mp.create_part("Indicator_Pad", mp.bm_box((ind_x, ind_y, ind_z - 0.04), (0.32, 0.32, 0.12)), mat_iron, export_col, 0.0))

    # 10. Sculpted Timber & Wrought-Iron Maintenance Ladder on +X side = Blender (+2.52, -1.95, 0.45..5.70)
    #     Aligned to relocated BP_LadderComponent_C at UE (+265, +195, 310) cm, Yaw=180 (clear of flywheel & indicator light).
    lad_x, lad_y = 2.52, -1.95
    lad_z0, lad_z1 = 0.45, 5.70
    lad_h = lad_z1 - lad_z0
    lad_cz = 0.5 * (lad_z0 + lad_z1)
    for sy_r in (-0.24, 0.24):
        parts.append(mp.create_part(f"Sawmill_LadRail_{sy_r:.2f}", mp.bm_box((lad_x, lad_y + sy_r, lad_cz), (0.08, 0.08, lad_h)), mat_oak, export_col, 0.008))
    n_rungs = 13
    for ri in range(n_rungs):
        rz = lad_z0 + 0.22 + ri * 0.42
        parts.append(mp.create_part(f"Sawmill_LadRung_{ri}", mp.bm_cylinder((lad_x, lad_y, rz), 0.032, 0.48, 8, "Y"), mat_iron, export_col, 0.0))
    for bz in (0.45, 2.55, 5.40):
        for sy_r in (-0.24, 0.24):
            parts.append(mp.create_part(f"Sawmill_LadBracket_{bz:.1f}_{sy_r:.2f}", mp.bm_beam((lad_x - 0.04, lad_y + sy_r, bz), (2.20, lad_y + sy_r, bz), 0.10, 0.10), mat_iron, export_col, 0.006))
    parts.append(mp.create_part("Sawmill_LadTopStep", mp.bm_box((2.32, lad_y, 5.42), (0.46, 0.68, 0.14)), mat_oak, export_col, 0.01))

    ucx_boxes = [
        ("UCX_SM_FF_TimberSawmill_01", (0.0, 0.0, 2.85), (4.85, 5.20, 5.70)),
        ("UCX_SM_FF_TimberSawmill_02", (0.0, 0.0, 1.20), (2.80, 6.24, 2.40)),
        ("UCX_SM_FF_TimberSawmill_03", (pm_x, pm_y, pm_z * 0.5), (0.60, 0.60, pm_z + 0.25)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-10.5, 10.5, 13.0)), 2800.0, 6.5),
        ("Studio_Fill_Light", Vector((10.0, 8.5, 8.5)), 1150.0, 8.0),
        ("Studio_Rim_Light", Vector((8.0, -10.5, 11.0)), 1450.0, 5.5),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberSawmill",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        cam_loc=Vector((-11.2, 11.4, 8.6)),
        target=Vector((0.0, 0.35, 3.15)),
        lights=lights,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        icon_256=ICON_256,
        icon_512=ICON_512,
        cam_lens=44.0,
        texels_per_meter=0.40,
        sockets=[
            ("foot_01", (2.20, 2.45, 1.00)),
            ("foot_02", (2.20, -2.45, 1.00)),
            ("foot_03", (-2.20, 2.45, 1.00)),
            ("foot_04", (-2.20, -2.45, 1.00)),
        ],
    )

    # Export animated Flywheel & PressRam sub-meshes for Guild Shaping Mill!
    sub_lights = [
        ("Studio_Key_Light", Vector((-5.5, 5.5, 6.0)), 1800.0, 5.0),
        ("Studio_Fill_Light", Vector((5.0, 4.5, 4.5)), 900.0, 6.0),
        ("Studio_Rim_Light", Vector((4.0, -5.5, 5.5)), 1100.0, 5.0),
    ]
    blend_dir = BLEND_OUT.parent
    fbx_dir = FBX_OUT.parent

    # 1. SM_FF_TimberSawmill_Flywheel (pivot=(-2.56, 0.0, 3.25), spins around X)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t0_materials()
    sp = [
        mp.create_part("SMF_Rim", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.32, 1.15, 0.24, segments=20, axis="X"), ms["M_FF_WroughtIron"], col_s, 0.0),
        mp.create_part("SMF_Hub", mp.bm_cylinder((0.04, 0.0, 0.0), 0.27, 0.44, 16, "X"), ms["M_FF_Copper"], col_s, 0.0),
    ]
    for k in range(8):
        ang = k * (math.pi / 4.0)
        sp.append(mp.create_part(f"SMF_Spoke_{k}", mp.bm_beam((0.0, 0.22 * math.cos(ang), 0.22 * math.sin(ang)), (0.0, 1.17 * math.cos(ang), 1.17 * math.sin(ang)), 0.095, 0.095), ms["M_FF_WroughtIron"], col_s, 0.0))
        if k % 2 == 0:
            sp.append(mp.create_part(f"SMF_Boss_{k}", mp.bm_cylinder((-0.13, 1.28 * math.cos(ang), 1.28 * math.sin(ang)), 0.045, 0.05, 6, "X"), ms["M_FF_Brass"], col_s, 0.0))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberSawmill_Flywheel", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((-4.2, 3.2, 2.2)), target=Vector((0.0, 0.0, 0.0)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_TimberSawmill_Flywheel.blend", fbx_out=fbx_dir / "SM_FF_TimberSawmill_Flywheel.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_DIR / "QA_SM_FF_TimberSawmill_Flywheel.png",
    )

    # 2. SM_FF_TimberSawmill_PressRam (pivot=(0.0, 0.0, 2.08), strokes vertically along Z)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_s = toolkit._get_or_create_collection("Export_Model")
    ms = mp.ensure_t0_materials()
    sp = [
        mp.create_part("SMR_UpperDieBrass", mp.bm_box((0.0, 0.0, -0.30), (0.94, 0.56, 0.18)), ms["M_FF_Brass"], col_s, 0.0),
        mp.create_part("SMR_HammerBlock", mp.bm_box((0.0, 0.0, 0.0), (1.30, 0.70, 0.44)), ms["M_FF_WroughtIron"], col_s, 0.014, bevel_segments=1),
        mp.create_part("SMR_CrossheadBar", mp.bm_box((0.0, 0.0, 0.38), (1.92, 0.44, 0.30)), ms["M_FF_WroughtIron"], col_s, 0.012, bevel_segments=1),
        mp.create_part("SMR_ScrewSpindle", mp.bm_cylinder((0.0, 0.0, 1.34), 0.11, 1.98, 12, "Z"), ms["M_FF_WroughtIron"], col_s, 0.0),
    ]
    for sx in (-1.0, 1.0):
        sp.append(mp.create_part(f"SMR_Bushing_{sx}", mp.bm_cylinder((sx * 0.84, 0.0, 0.40), 0.125, 0.38, 10, "Z"), ms["M_FF_Brass"], col_s, 0.0))
    for tz in range(6):
        sp.append(mp.create_part(f"SMR_Collar_{tz}", mp.bm_cylinder((0.0, 0.0, 0.70 + tz * 0.18), 0.145, 0.055, 10, "Z"), ms["M_FF_WroughtIron"], col_s, 0.0))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_TimberSawmill_PressRam", parts=sp, ucx_boxes=[], export_col=col_s, mat_ucx=ms["M_FF_WroughtIron"],
        cam_loc=Vector((-4.2, 4.2, 2.8)), target=Vector((0.0, 0.0, 0.6)), lights=sub_lights,
        blend_out=blend_dir / "SM_FF_TimberSawmill_PressRam.blend", fbx_out=fbx_dir / "SM_FF_TimberSawmill_PressRam.fbx",
        cam_lens=45.0, texels_per_meter=0.50, qa_out=mp.QA_DIR / "QA_SM_FF_TimberSawmill_PressRam.png",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_guild_shaping_mill())
