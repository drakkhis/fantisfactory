#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 2 The Spire of Ascension — Phase 2
(SM_FF_SpireOfAscension_Phase2), upgrading Build_SpaceElevator_C from wooden
scaffolding to Dark Stone Gothic Masonry & Patina Copper Lightning Rods.

Preserves exact vanilla gatehouse bays (X=12,15,18m, Y=+-20.0m, Z=1.0m),
front ladders (+22.35, +-12.80), and all 15 Foot sockets imported from
build_t0_spire_phase1.SPIRE_SOCKETS.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t2_spire_phase2.py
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
import build_t0_spire_phase1 as spire1  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier02"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier02"


def build_spire_phase2() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_Vanilla")
    ref_col.hide_viewport = True
    ref_col.hide_render = True
    mp.import_vanilla_ref(spire1.REF_GLB, ref_col)

    mats = mp.ensure_t2_materials()
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    patina = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]
    brick = mats["M_FF_CastleBrick"]
    oak = mats["M_FF_WarmOak"]

    parts: list[bpy.types.Object] = []

    # 1. Gothic Dark Basalt & Dressed-Stone Citadel Ring + Battlement Parapets (Z = 0..6.4m)
    parts.append(mp.create_part("Spire2_CoreDeck", mp.bm_cylinder((0.0, 0.0, 2.91), 18.20, 5.82, 24, "Z"), basalt, export_col, 0.04, True, 1))
    parts.append(mp.create_part("Spire2_DeckSlab", mp.bm_cylinder((0.0, 0.0, 5.96), 19.35, 0.44, 24, "Z"), stone, export_col, 0.04, True, 1))
    n_seg = 16
    for k in range(n_seg):
        th = 2.0 * math.pi * (k + 0.5) / float(n_seg)
        yaw = math.degrees(th)
        parts.append(mp.create_part(f"Spire2_RingWall_{k}", mp.bm_box((15.60 * math.cos(th), 15.60 * math.sin(th), 2.86), (6.60, 6.20, 5.72), (0.0, 0.0, yaw)), basalt, export_col, 0.04, True, 1))
        parts.append(mp.create_part(f"Spire2_Buttress_{k}", mp.bm_box((19.35 * math.cos(th), 19.35 * math.sin(th), 3.30), (1.85, 1.65, 6.60), (0.0, 0.0, yaw)), stone, export_col, 0.03, True, 1))

    # 2. All 15 Leg Socket Plinths & Spurs (identical socket geometry!)
    for idx, (sname, (fx, fy, _fz)) in enumerate(spire1.SPIRE_SOCKETS):
        parts.append(mp.create_part(f"Spire2_SocketPlinth_{sname}", mp.bm_frustum(0.0, 1.15, 1.35, 1.35, 1.05, 1.05, cx=fx, cy=fy), stone, export_col, 0.03, True, 1))
        r_foot = math.hypot(fx, fy)
        if r_foot > 19.5:
            parts.append(mp.create_part(f"Spire2_SocketSpur_{idx}", mp.bm_beam((fx, fy, 0.65), (fx * (18.2 / r_foot), fy * (18.2 / r_foot), 2.40), 1.45, 1.25), basalt, export_col, 0.03, True, 1))

    # 3. Twin Upgraded Dressed-Stone Conveyor Gatehouses (reuse exact bays, Dark Masonry finish) + Front Ladders
    spire1._add_conveyor_gatehouse(+1.0, basalt, stone, iron, stone, copper, export_col, parts)
    spire1._add_conveyor_gatehouse(-1.0, basalt, stone, iron, stone, copper, export_col, parts)
    for side_y in (-1.0, 1.0):
        ly = side_y * 12.80
        parts.append(mp.create_part(f"Spire2_Stair_{side_y}", mp.bm_box((20.80, ly, 2.65), (4.20, 2.80, 5.30)), stone, export_col, 0.03, True, 1))
        for sy_rail in (-1.0, 1.0):
            parts.append(mp.create_part(f"Spire2_LadRail_{side_y}_{sy_rail}", mp.bm_box((22.35, ly + sy_rail * 0.36, 3.05), (0.14, 0.14, 6.10)), iron, export_col, 0.01, True, 1))
        for r in range(14):
            parts.append(mp.create_part(f"Spire2_LadRung_{side_y}_{r}", mp.bm_cylinder((22.35, ly, 0.45 + r * 0.42), 0.045, 0.72, 8, "Y"), oak, export_col, 0.0, False))

    # 4. Monumental Gothic Dark Stone Keep Core (3 stepped octagonal tiers Z = 6.1..28.5m)
    keep_tiers = [
        (6.10, 14.50, 9.20, 8.40, basalt),
        (14.50, 22.80, 7.60, 6.75, stone),
        (22.80, 29.80, 5.90, 4.95, basalt),
    ]
    for idx, (z0, z1, r0, r1, tmat) in enumerate(keep_tiers):
        parts.append(mp.create_part(f"Spire2_KeepTier_{idx}", mp.bm_cylinder((0.0, 0.0, (z0 + z1) * 0.5), r0, z1 - z0, 8, "Z", radius2=r1), tmat, export_col, 0.04, True, 1))
        parts.append(mp.create_part(f"Spire2_KeepCornice_{idx}", mp.bm_cylinder((0.0, 0.0, z1), r1 + 0.55, 0.65, 8, "Z", radius2=r1 + 0.35), stone, export_col, 0.03, True, 1))

    # Recessed glowing arched lancet windows around Tier 1 & Tier 2
    for idx in range(8):
        th = math.radians(idx * 45.0 + 22.5)
        cx, cy = 8.45 * math.cos(th), 8.45 * math.sin(th)
        yaw = math.degrees(th)
        parts.append(mp.create_part(f"Spire2_LancetGlow_{idx}", mp.bm_box((cx, cy, 10.60), (0.45, 1.35, 4.80), (0.0, 0.0, yaw)), ember, export_col, 0.02, True, 1))
        parts.append(mp.create_part(f"Spire2_LancetFrame_{idx}", mp.bm_box((cx * 1.02, cy * 1.02, 13.15), (0.65, 1.75, 0.55), (0.0, 0.0, yaw)), iron, export_col, 0.02, True, 1))

    # 5. 8 Sweeping Gothic Flying Buttresses + Turret Pinnacles + Oxidized Copper Lightning Rods (matching T2_01!)
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        # Outer Gothic Buttress Pier (R=15.8m, Z=6..15.2m) crowned with Patina Copper Lightning Rod
        px, py = 15.80 * c, 15.80 * s
        parts.append(mp.create_part(f"Spire2_Pier_{idx}", mp.bm_frustum(6.10, 14.80, 1.55, 1.55, 1.15, 1.15, px, py), basalt, export_col, 0.04, True, 1))
        parts.append(mp.create_part(f"Spire2_Pinnacle_{idx}", mp.bm_frustum(14.80, 18.80, 1.05, 1.05, 0.16, 0.16, px, py), stone, export_col, 0.03, True, 1))
        parts.append(mp.create_part(f"Spire2_RodShaft_{idx}", mp.bm_cylinder((px, py, 20.80), 0.14, 4.20, 8, "Z", radius2=0.05), patina, export_col, 0.008, True, 1))
        parts.append(mp.create_part(f"Spire2_RodTip_{idx}", mp.bm_cylinder((px, py, 23.25), 0.22, 0.90, 8, "Z", radius2=0.03), copper, export_col, 0.008, True, 1))

        # Double-tier flying buttress stone flyers bracing pier to central tower
        parts.append(mp.create_part(f"Spire2_FlyerBot_{idx}", mp.bm_beam((px, py, 10.20), (8.20 * c, 8.20 * s, 14.40), 1.05, 1.35), stone, export_col, 0.03, True, 1))
        parts.append(mp.create_part(f"Spire2_FlyerTop_{idx}", mp.bm_beam((px, py, 14.20), (6.50 * c, 6.50 * s, 21.80), 0.92, 1.20), basalt, export_col, 0.03, True, 1))

    # 6. Upper Spire Pinnacle Crown, Rotating Brass Astrolabe Collar & Tall Lightning Needle (Z = 29.8..44.5m)
    parts.append(mp.create_part("Spire2_NeedleBase", mp.bm_cylinder((0.0, 0.0, 34.00), 4.65, 8.40, 8, "Z", radius2=1.95), basalt, export_col, 0.04, True, 1))
    parts.append(mp.create_part("Spire2_BrassCollar", mp.bm_tube_ring((0.0, 0.0, 32.80), 5.60, 4.10, 0.85, 24, "Z"), brass, export_col, 0.025, True, 1))
    parts.append(mp.create_part("Spire2_PatinaCone", mp.bm_cylinder((0.0, 0.0, 40.50), 1.95, 5.20, 12, "Z", radius2=0.28), patina, export_col, 0.02, True, 1))
    parts.append(mp.create_part("Spire2_ApexBeacon", mp.bm_cylinder((0.0, 0.0, 43.80), 0.72, 1.80, 12, "Z", radius2=0.14), ember, export_col, 0.015, True, 1))
    parts.append(mp.create_part("Spire2_ApexNeedle", mp.bm_cylinder((0.0, 0.0, 45.40), 0.16, 2.40, 8, "Z", radius2=0.02), copper, export_col, 0.008, True, 1))

    mesh_name = "SM_FF_SpireOfAscension_Phase2"
    phase2_upper_ucx: list[tuple[str, bmesh.types.BMesh]] = [
        (f"UCX_{mesh_name}_KeepTier0", mp.bm_cylinder((0.0, 0.0, 10.30), 9.25, 8.40, 8, "Z", radius2=8.45)),
        (f"UCX_{mesh_name}_KeepTier1", mp.bm_cylinder((0.0, 0.0, 18.65), 7.65, 8.30, 8, "Z", radius2=6.80)),
        (f"UCX_{mesh_name}_KeepTier2", mp.bm_cylinder((0.0, 0.0, 26.30), 5.95, 7.00, 8, "Z", radius2=5.00)),
        (f"UCX_{mesh_name}_NeedleBase", mp.bm_cylinder((0.0, 0.0, 34.00), 4.70, 8.40, 8, "Z", radius2=2.00)),
        (f"UCX_{mesh_name}_ApexCone", mp.bm_cylinder((0.0, 0.0, 42.00), 2.00, 8.00, 8, "Z", radius2=0.25)),
    ]
    for idx in range(8):
        th = math.radians(idx * 45.0)
        c, s = math.cos(th), math.sin(th)
        px, py = 15.80 * c, 15.80 * s
        phase2_upper_ucx.extend([
            (f"UCX_{mesh_name}_Pier{idx}", mp.bm_frustum(6.10, 18.80, 1.58, 1.58, 0.35, 0.35, px, py)),
            (f"UCX_{mesh_name}_FlyerBot{idx}", mp.bm_beam((px, py, 10.20), (8.20 * c, 8.20 * s, 14.40), 1.08, 1.38)),
            (f"UCX_{mesh_name}_FlyerTop{idx}", mp.bm_beam((px, py, 14.20), (6.50 * c, 6.50 * s, 21.80), 0.95, 1.24)),
        ])
    ucx_bmeshes = spire1.build_spire_base_ucx(mesh_name) + phase2_upper_ucx

    lights = [
        ("Studio_Key_Light", Vector((-45.0, -52.0, 58.0)), 110000.0, 28.0),
        ("Studio_Fill_Light", Vector((45.0, -38.0, 36.0)), 48000.0, 32.0),
        ("Studio_Rim_Light", Vector((32.0, 52.0, 52.0)), 62000.0, 28.0),
    ]
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=iron,
        cam_loc=Vector((46.0, -52.0, 36.0)),
        target=Vector((1.0, 0.0, 17.0)),
        lights=lights,
        blend_out=BLEND_DIR / "SM_FF_SpireOfAscension_Phase2.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SpireOfAscension_Phase2.fbx",
        icon_256=EXPORT_DIR / "icons" / "T_Icon_SpireOfAscension_Phase2_256.png",
        icon_512=EXPORT_DIR / "icons" / "T_Icon_SpireOfAscension_Phase2_512.png",
        cam_lens=34.0,
        texels_per_meter=0.18,
        sockets=spire1.SPIRE_SOCKETS,
        qa_out=mp.QA_T2_DIR / "QA_SM_FF_SpireOfAscension_Phase2.png",
        ucx_bmeshes=ucx_bmeshes,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(build_spire_phase2())
