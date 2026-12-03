#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 0/1 Timber Sawmill (SM_FF_TimberSawmill),
replacing vanilla Constructor Mk.1 (Build_ConstructorMk1_C).

Verified Coordinate Transform (FGColoredInstanceMeshProxy loc=(0,0,0), rot=(0,0,0)):
  - UE Local = Actor = (+100*bx, -100*by, +100*bz) cm
  - Input0:              Actor (0, -300, 100)       -> Blender (0.00, +3.00, 1.00)
  - Output0:             Actor (0, +300, 100)       -> Blender (0.00, -3.00, 1.00)
  - PowerInput:          Actor (+210, -470, 687.2)  -> Blender (+2.10, +4.70, 6.872)
  - ProductionIndicator: Actor (-225, -365, 455)    -> Blender (-2.25, +3.65, 4.55)

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_timber_sawmill.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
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


def _add_serrated_saw_blade(
    name: str,
    x_pos: float,
    mat_iron: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Vertical reciprocating gang-saw blade with carved saw teeth silhouette."""
    bm = bmesh.new()
    # Spine bar + 9 triangular teeth facing +Y (oncoming logs)
    y_back = -0.11
    y_tooth_base = 0.08
    y_tooth_tip = 0.21
    hx = 0.022
    z_bot = 1.42
    z_top = 3.25
    n_teeth = 9
    dz = (z_top - z_bot) / float(n_teeth)

    # Solid blade back plate
    bmesh.ops.create_cube(bm, size=1.0)
    from mathutils import Matrix

    bmesh.ops.transform(
        bm,
        matrix=Matrix.Translation((x_pos, (y_back + y_tooth_base) * 0.5, (z_bot + z_top) * 0.5))
        @ Matrix.Diagonal((hx * 2.0, y_tooth_base - y_back, z_top - z_bot, 1.0)),
        verts=bm.verts,
    )

    for t in range(n_teeth):
        z0 = z_bot + t * dz
        z_tip = z0 + dz * 0.35
        z1 = z0 + dz * 0.92
        v_bl = bm.verts.new((x_pos - hx, y_tooth_base, z0))
        v_br = bm.verts.new((x_pos + hx, y_tooth_base, z0))
        v_tl = bm.verts.new((x_pos - hx, y_tooth_tip, z_tip))
        v_tr = bm.verts.new((x_pos + hx, y_tooth_tip, z_tip))
        v_ul = bm.verts.new((x_pos - hx, y_tooth_base, z1))
        v_ur = bm.verts.new((x_pos + hx, y_tooth_base, z1))
        bm.faces.new((v_bl, v_tl, v_ul))
        bm.faces.new((v_br, v_ur, v_tr))
        bm.faces.new((v_bl, v_br, v_tr, v_tl))
        bm.faces.new((v_tl, v_tr, v_ur, v_ul))
        bm.faces.new((v_ul, v_ur, v_br, v_bl))

    return mp.create_part(name, bm, mat_iron, col, bevel_width=0.002, bevel_segments=1)


def build_timber_sawmill() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col)
    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_stone = mats["M_FF_RoughStone"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]
    mat_leather = mats["M_FF_Leather"]

    parts: list[bpy.types.Object] = []

    # 1. Rough-Stone Corner Plinths & Horizontal Oak Gantry Sill Beams
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"StonePlinth_{sx}_{sy}",
                    mp.bm_frustum(0.0, 0.52, 0.56, 0.56, 0.44, 0.44, cx=sx * 2.20, cy=sy * 2.45),
                    mat_stone,
                    export_col,
                    bevel_width=0.025,
                )
            )
            parts.append(
                mp.create_part(
                    f"PostCollar_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 0.62), (0.50, 0.50, 0.24)),
                    mat_iron,
                    export_col,
                    bevel_width=0.015,
                )
            )
        # Side oak ground sills along Y (spanning between outer corner posts cleanly!)
        parts.append(mp.create_part(f"SideSill_{sx}", mp.bm_box((sx * 2.20, 0.0, 0.42), (0.34, 6.20, 0.34)), mat_oak, export_col, 0.02))
        parts.append(mp.create_part(f"SideMidBeam_{sx}", mp.bm_box((sx * 2.20, 0.0, 2.55), (0.28, 5.10, 0.28)), mat_oak, export_col, 0.018))
        # Main vertical corner posts (Z = 0.52..5.37m, tucked inside TopBeam/TopIronCap)
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"CornerPost_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 2.945), (0.42, 0.42, 4.85)),
                    mat_oak,
                    export_col,
                    0.022,
                )
            )
            # Top iron corner tie straps (>=4cm proud of posts and top beams!)
            parts.append(
                mp.create_part(
                    f"TopIronCap_{sx}_{sy}",
                    mp.bm_box((sx * 2.20, sy * 2.45, 5.38), (0.50, 0.50, 0.44)),
                    mat_iron,
                    export_col,
                    0.012,
                )
            )
            # Diagonal knee braces inward along Y and X
            parts.append(
                mp.create_part(
                    f"KneeY_{sx}_{sy}",
                    mp.bm_beam((sx * 2.20, sy * 2.35, 3.95), (sx * 2.20, sy * 1.15, 5.32), 0.22, 0.22),
                    mat_oak,
                    export_col,
                    0.015,
                    bevel_segments=1,
                )
            )
            parts.append(
                mp.create_part(
                    f"KneeX_{sx}_{sy}",
                    mp.bm_beam((sx * 2.10, sy * 2.45, 4.10), (sx * 0.95, sy * 2.45, 5.32), 0.22, 0.22),
                    mat_oak,
                    export_col,
                    0.015,
                    bevel_segments=1,
                )
            )

    # 2. Top Oak Gantry Ring Beams & Pitched Central Saw-Frame Gable Canopy
    for sy in (-1.0, 1.0):
        parts.append(mp.create_part(f"TopBeamX_{sy}", mp.bm_box((0.0, sy * 2.45, 5.38), (3.98, 0.36, 0.36)), mat_oak, export_col, 0.02, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"TopBeamY_{sx}", mp.bm_box((sx * 2.20, 0.0, 5.38), (0.36, 4.48, 0.36)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("CenterCrossBeam", mp.bm_box((0.0, 0.0, 5.38), (4.04, 0.42, 0.42)), mat_oak, export_col, 0.02, bevel_segments=1))
    # Gable truss rafters, bargeboards & solid walnut gable tympanums over center bay (closing open gable!)
    parts.append(mp.create_part("RidgeBeam", mp.bm_box((0.0, 0.0, 6.24), (0.30, 3.56, 0.30)), mat_oak, export_col, 0.015, bevel_segments=1))
    for gy_end in (-1.62, 1.62):
        parts.append(mp.create_part(f"GableTympanum_{gy_end:.2f}", mp.bm_frustum(5.42, 6.26, 2.22, 0.07, 0.14, 0.05, cx=0.0, cy=gy_end), mat_planks, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"GablePeakClamp_{gy_end:.2f}", mp.bm_box((0.0, gy_end, 6.38), (0.46, 0.42, 0.38)), mat_iron, export_col, 0.01, bevel_segments=1))
    for ry in (-1.62, -0.55, 0.55, 1.62):
        is_end = abs(ry) > 1.5
        kp_y = 0.28 if is_end else 0.18
        parts.append(mp.create_part(f"KingPost_{ry:.2f}", mp.bm_box((0.0, ry, 5.86), (0.24, kp_y, 0.76)), mat_oak, export_col, 0.012, bevel_segments=1))
        for sx in (-1.0, 1.0):
            bw = 0.20 if is_end else 0.17
            by_w = 0.22 if is_end else 0.14
            parts.append(mp.create_part(f"Rafter_{ry:.2f}_{sx}", mp.bm_beam((sx * 0.13, ry, 6.20), (sx * 2.40, ry, 5.44), bw, by_w), mat_oak, export_col, 0.01, bevel_segments=1))
    # Heavy walnut roof sheathing cleanly seated >=4cm above rafters (ridge along Y)
    for sx in (-1.0, 1.0):
        slope = sx * 19.0
        parts.append(mp.create_part(f"CanopyPlanks_{sx}", mp.bm_box((sx * 1.24, 0.0, 6.00), (2.64, 3.60, 0.14), rot_deg=(0.0, slope, 0.0)), mat_planks, export_col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("CanopyIronCap", mp.bm_box((0.0, 0.0, 6.45), (0.36, 2.86, 0.14)), mat_iron, export_col, 0.01, bevel_segments=1))

    # 3. Hooded Timber Belt Portals at Input0 (Y = +3.00, 12cm overlap -> Y=+3.12) and Output0 (Y = -3.00, -> -3.12)
    for tag, sy in (("In", 1.0), ("Out", -1.0)):
        # Outer Y = sy * 3.12, inner clear X = 1.88m (Cheek inner faces at +-0.94m)
        y_center = sy * 2.70
        y_len = 0.84  # spans [2.28, 3.12]
        parts.append(mp.create_part(f"PortSill_{tag}", mp.bm_box((0.0, y_center, 0.36), (2.68, y_len, 0.72)), mat_oak, export_col, 0.02, bevel_segments=1))
        for sx in (-1.0, 1.0):
            parts.append(mp.create_part(f"PortCheek_{tag}_{sx}", mp.bm_box((sx * 1.15, y_center, 1.48), (0.42, y_len, 1.42)), mat_oak, export_col, 0.018, bevel_segments=1))
            parts.append(mp.create_part(f"PortPostStrap_{tag}_{sx}", mp.bm_box((sx * 1.39, y_center, 1.42), (0.06, 0.44, 1.06)), mat_iron, export_col, 0.008, bevel_segments=1))
            # Tie beam from portal cheek back to main corner post
            parts.append(mp.create_part(f"PortTie_{tag}_{sx}", mp.bm_box((sx * 1.70, sy * 2.55, 1.98), (1.15, 0.34, 0.28)), mat_oak, export_col, 0.015, bevel_segments=1))
        # Forged iron port lintel at Z = 1.98m + timber apron hood above
        parts.append(mp.create_part(f"PortLintel_{tag}", mp.bm_box((0.0, y_center, 1.98), (2.90, y_len + 0.08, 0.24)), mat_iron, export_col, 0.012, bevel_segments=1))
        parts.append(mp.create_part(f"PortHoodRoof_{tag}", mp.bm_box((0.0, y_center, 2.26), (2.98, y_len + 0.16, 0.34)), mat_oak, export_col, 0.02, bevel_segments=1))
        mp.add_port_void_plane(
            parts,
            f"PortVoid_{tag}",
            (0.0, sy * 2.38, 1.36),
            1.86,
            0.98,
            "+Y" if sy > 0 else "-Y",
            export_col,
            thickness=0.06,
            mat_void=mats["M_FF_PortVoid"],
        )

    # 4. Log-Feed Trough Cradle, Sawdust Bin, Crosshead & 3-Blade Gang-Saw Frame
    # Continuous timber feed trough running Y = -3.05..+3.05 at Z = 0.72..1.25m (cleanly atop Z=0.72 PortSill)
    parts.append(mp.create_part("LogBedFloor", mp.bm_box((0.0, 0.0, 0.79), (1.72, 6.10, 0.14)), mat_oak, export_col, 0.015, bevel_segments=1))
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"LogBedCheek_{sx}", mp.bm_box((sx * 0.80, 0.0, 1.06), (0.18, 4.46, 0.44)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"LogIronRail_{sx}", mp.bm_box((sx * 0.70, 0.0, 1.28), (0.08, 4.36, 0.12)), mat_iron, export_col, 0.008, bevel_segments=1))
    # Sawdust catch box & iron-reinforced workbench belly beneath feed trough
    parts.append(mp.create_part("SawdustBinBox", mp.bm_box((0.0, 0.0, 0.36), (1.85, 2.15, 0.68)), mat_oak, export_col, 0.02, bevel_segments=1))
    parts.append(mp.create_part("SawdustMound", mp.bm_frustum(0.65, 0.88, 0.75, 0.85, 0.45, 0.55), mat_planks, export_col, 0.03, bevel_segments=1))

    # Vertical iron guide rods & timber reciprocating crosshead for the gang-saw
    for sx in (-1.0, 1.0):
        parts.append(mp.create_part(f"SawGuidePost_{sx}", mp.bm_box((sx * 1.18, 0.0, 3.05), (0.24, 0.32, 4.50)), mat_oak, export_col, 0.015, bevel_segments=1))
        parts.append(mp.create_part(f"SawGuideRod_{sx}", mp.bm_cylinder((sx * 1.02, 0.0, 3.10), 0.055, 4.25, 12, "Z"), mat_iron, export_col, 0.006, bevel_segments=1))
    parts.append(mp.create_part("SawCrosshead", mp.bm_box((0.0, 0.0, 3.45), (2.25, 0.38, 0.32)), mat_oak, export_col, 0.018, bevel_segments=1))
    parts.append(mp.create_part("SawSashTopBar", mp.bm_box((0.0, 0.0, 3.24), (1.42, 0.28, 0.16)), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("SawSashBotBar", mp.bm_box((0.0, 0.0, 1.40), (1.42, 0.26, 0.12)), mat_iron, export_col, 0.008, bevel_segments=1))
    parts.append(mp.create_part("PitmanCrankRod", mp.bm_beam((-1.80, 0.0, 3.25), (-1.10, 0.0, 3.46), 0.12, 0.12), mat_iron, export_col, 0.008, bevel_segments=1))
    for bx in (-0.36, 0.0, 0.36):
        parts.append(_add_serrated_saw_blade(f"SawBlade_{bx:.2f}", bx, mat_iron, export_col))

    # 5. Large 8-Spoked Wrought-Iron Flywheel & Leather Drive Belt (-X Side, X = -2.55)
    fw_x = -2.56
    fw_z = 3.25
    fw_r = 1.32
    parts.append(mp.create_part("FlywheelRim", mp.bm_tube_ring((fw_x, 0.0, fw_z), fw_r, fw_r - 0.16, 0.22, segments=24, axis="X"), mat_iron, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("FlywheelHub", mp.bm_cylinder((fw_x + 0.05, 0.0, fw_z), 0.26, 0.42, 24, "X"), mat_copper, export_col, 0.012, bevel_segments=1))
    parts.append(mp.create_part("DriveAxleShaft", mp.bm_cylinder((-2.05, 0.0, fw_z), 0.10, 1.55, 16, "X"), mat_iron, export_col, 0.008, bevel_segments=1))
    for k in range(8):
        ang = k * (math.pi / 4.0)
        py0, pz0 = 0.22 * math.cos(ang), fw_z + 0.22 * math.sin(ang)
        py, pz = (fw_r - 0.14) * math.cos(ang), fw_z + (fw_r - 0.14) * math.sin(ang)
        parts.append(mp.create_part(f"FlywheelSpoke_{k}", mp.bm_beam((fw_x, py0, pz0), (fw_x, py, pz), 0.09, 0.09), mat_iron, export_col, 0.008, bevel_segments=1))

    # Lower pulley & taut M_FF_Leather drive belt spans
    pul_y = -1.70
    pul_z = 1.25
    pul_r = 0.44
    parts.append(mp.create_part("LowerPulleyRim", mp.bm_tube_ring((fw_x, pul_y, pul_z), pul_r, pul_r - 0.10, 0.22, segments=24, axis="X"), mat_iron, export_col, 0.01, bevel_segments=1))
    parts.append(mp.create_part("LowerPulleyHub", mp.bm_cylinder((fw_x + 0.15, pul_y, pul_z), 0.14, 0.55, 16, "X"), mat_copper, export_col, 0.008, bevel_segments=1))
    # Two true exterior-tangent leather belt runs (r_belt_fw=1.36m > 1.32m rim, r_belt_pul=0.48m > 0.44m rim -> zero rim overlap)
    parts.append(mp.create_part("LeatherBeltUpper", mp.bm_beam((fw_x, -1.27, 3.73), (fw_x, -2.15, 1.42), 0.15, 0.05), mat_leather, export_col, 0.006))
    parts.append(mp.create_part("LeatherBeltLower", mp.bm_beam((fw_x, 0.68, 2.07), (fw_x, -1.46, 0.83), 0.15, 0.05), mat_leather, export_col, 0.006))

    # 6. Power Mast anchored to exact PowerInput = Blender (+2.10, +4.70, 6.872)
    pm_x, pm_y, pm_z = 2.10, 4.70, 6.872
    parts.append(mp.create_part("PowerMast_Plinth", mp.bm_frustum(0.0, 0.48, 0.42, 0.42, 0.32, 0.32, cx=pm_x, cy=pm_y), mat_stone, export_col, 0.02))
    parts.append(mp.create_part("PowerMast_Shaft", mp.bm_box((pm_x, pm_y, (0.48 + pm_z - 0.14) * 0.5), (0.26, 0.26, pm_z - 0.62)), mat_oak, export_col, 0.015))
    parts.append(mp.create_part("PowerMast_StrutDiag", mp.bm_beam((2.20, 2.45, 3.65), (pm_x, pm_y, 5.20), 0.18, 0.18), mat_oak, export_col, 0.012))
    parts.append(mp.create_part("PowerMast_StrutTop", mp.bm_beam((2.20, 2.45, 5.38), (pm_x, pm_y, 5.38), 0.18, 0.18), mat_oak, export_col, 0.012))
    parts.append(mp.create_part("PowerMast_InsulatorRing", mp.bm_tube_ring((pm_x, pm_y, pm_z), 0.28, 0.19, 0.18, segments=14, axis="Z"), mat_iron, export_col, 0.01))
    parts.append(mp.create_part("PowerMast_CopperCore", mp.bm_cylinder((pm_x, pm_y, pm_z), 0.12, 0.28, 12, "Z"), mat_copper, export_col, 0.008))
    parts.append(mp.create_part("PowerMast_Finial", mp.bm_box((pm_x, pm_y, pm_z + 0.18), (0.20, 0.20, 0.14)), mat_iron, export_col, 0.01))

    # 7. Solid Wrought-Iron Mounting Bracket at BP_ProductionIndicator = Blender (-2.25, +3.65, 4.55)
    ind_x, ind_y, ind_z = -2.25, 3.65, 4.55
    parts.append(mp.create_part("Indicator_Arm", mp.bm_beam((-2.20, 2.45, ind_z), (ind_x, ind_y, ind_z), 0.14, 0.16), mat_iron, export_col, 0.01))
    parts.append(mp.create_part("Indicator_Brace", mp.bm_beam((-2.20, 2.45, ind_z - 0.65), (ind_x, ind_y - 0.15, ind_z), 0.10, 0.10), mat_iron, export_col, 0.008))
    parts.append(mp.create_part("Indicator_Pad", mp.bm_box((ind_x, ind_y, ind_z - 0.04), (0.30, 0.30, 0.12)), mat_iron, export_col, 0.01))

    ucx_boxes = [
        ("UCX_SM_FF_TimberSawmill_01", (0.0, 0.0, 2.85), (4.85, 5.20, 5.70)),
        ("UCX_SM_FF_TimberSawmill_02", (0.0, 0.0, 1.20), (2.80, 6.24, 2.40)),
        ("UCX_SM_FF_TimberSawmill_03", (pm_x, pm_y, pm_z * 0.5), (0.60, 0.60, pm_z + 0.25)),
    ]

    lights = [
        ("Studio_Key_Light", Vector((-10.5, 10.5, 13.0)), 2800.0, 6.5),
        ("Studio_Fill_Light", Vector((10.0, 8.5, 8.5)), 1100.0, 8.0),
        ("Studio_Rim_Light", Vector((8.0, -10.5, 11.0)), 1400.0, 5.5),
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
    return 0


if __name__ == "__main__":
    raise SystemExit(build_timber_sawmill())
