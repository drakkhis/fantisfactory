#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 9 The Spire of Ascension — Phase 5 Final Form:
  1. SM_FF_SpireOfAscension_Phase5         (monolithic cathedral tower, Z=0..162m, <= 24,500 tris)
  2. SM_FF_SpireP5_FloatingSanctuaries     (3 orbiting floating sanctum islands, Z=108m attach)
  3. SM_FF_SpireP5_CelestialCrown          (triple tilted celestial astrolabe crown, Z=146m attach)
  4. SM_FF_SpireP5_AuroraRibbons           (ascending helical aurora/starlight arcs, Z=165m attach)
  5. Composite Showcase Icon & QA Sheet    (T_Icon_SpireOfAscension_Phase5_{256,512}.png + QA_SM_FF_SpireOfAscension_Phase5.png)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t9_spire_phase5.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import build_t0_spire_phase1 as spire1  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "spire"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SPIRE_LIGHTS = [
    ("Studio_Key_Light", Vector((120.0, -145.0, 175.0)), 650000.0, 68.0),
    ("Studio_Fill_Light", Vector((-115.0, -90.0, 110.0)), 280000.0, 82.0),
    ("Studio_Rim_Light", Vector((-85.0, 145.0, 160.0)), 420000.0, 72.0),
]

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((42.0, -52.0, 56.0)), 42000.0, 24.0),
    ("Studio_Fill_Light", Vector((-42.0, -34.0, 26.0)), 18000.0, 30.0),
    ("Studio_Rim_Light", Vector((-30.0, 48.0, 46.0)), 26000.0, 24.0),
]


def _setup() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")
    return col, mp.ensure_t9_materials()


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.0,
    smooth: bool = True,
    sharp_deg: float = 42.0,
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
    )


def _check_budget(name: str, parts: list[bpy.types.Object], limit: int) -> None:
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[{name}] Pre-export tris={tris} (budget {limit})")
    if tris > limit:
        raise RuntimeError(f"{name} pre-export tri count {tris} exceeds {limit}!")


def _bm_tilted_ring(
    center: tuple[float, float, float],
    r_out: float,
    r_in: float,
    depth: float,
    rot_deg: tuple[float, float, float],
    segs: int = 28,
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_out, r_in, depth, segs, "Z")
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _add_ascendant_gatehouse(
    sign_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parts: list[bpy.types.Object],
) -> None:
    """Twin 3-bay conveyor intake gatehouses straddling X=12,15,18 at Y=+-20.0m, Z=1.0m."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    mithril = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    aurora = mats["MI_FF_AuroraTealGlow"]
    star = mats["MI_FF_CelestialStarlightGlow"]
    void_m = mats["M_FF_PortVoid"]

    tag = "North" if sign_y > 0 else "South"
    cy = sign_y * 17.60
    face_y = sign_y * 20.00

    parts.append(_p(f"GateSill_{tag}", mp.bm_box((15.0, cy, 0.23), (10.64, 5.56, 0.38)), basalt, col, 0.03))
    for idx, px in enumerate((10.25, 13.50, 16.50, 19.75)):
        parts.append(_p(f"GatePier_{tag}_{idx}", mp.bm_box((px, cy, 1.44), (1.04, 5.14, 1.96)), basalt, col, 0.03))
        parts.append(
            _p(
                f"GatePierFin_{tag}_{idx}",
                mp.bm_box((px, face_y + sign_y * 0.14, 1.48), (0.46, 0.24, 1.84)),
                mithril,
                col,
                0.015,
            )
        )
        parts.append(_p(f"GatePierPin_{tag}_{idx}", mp.bm_frustum(2.62, 3.85, 0.34, 0.34, 0.08, 0.08, px, face_y + sign_y * 0.14), gold, col, 0.01))

    for idx, bx in enumerate((12.0, 15.0, 18.0)):
        parts.append(_p(f"GateCollar_{tag}_{idx}", mp.bm_box((bx, face_y, 2.26), (2.22, 0.60, 0.24)), iron, col, 0.015))
        parts.append(_p(f"GateKeystone_{tag}_{idx}", mp.bm_octa_crystal((bx, face_y + sign_y * 0.34, 2.50), 0.24, 0.48), aurora, col, smooth=False))
        parts.append(_p(f"GateChuteL_{tag}_{idx}", mp.bm_box((bx - 0.98, face_y - sign_y * 0.65, 1.32), (0.16, 1.60, 1.66)), iron, col, 0.01))
        parts.append(_p(f"GateChuteR_{tag}_{idx}", mp.bm_box((bx + 0.98, face_y - sign_y * 0.65, 1.32), (0.16, 1.60, 1.66)), iron, col, 0.01))
        mp.add_port_void_plane(
            parts,
            f"GatePortVoid_{tag}_{idx}",
            (bx, face_y - sign_y * 1.15, 1.28),
            1.78,
            1.66,
            "+Y" if sign_y > 0 else "-Y",
            col,
            thickness=0.08,
            mat_void=void_m,
        )

    parts.append(_p(f"GateUpperVault_{tag}", mp.bm_box((15.0, cy, 4.06), (10.64, 5.38, 3.04)), mithril, col, 0.03))
    parts.append(_p(f"GateCornice_{tag}", mp.bm_box((15.0, cy, 5.78), (11.18, 5.82, 0.30)), gold, col, 0.025))
    parts.append(_p(f"GateCrestRoof_{tag}", mp.bm_frustum(6.00, 8.20, 5.36, 2.86, 0.65, 2.15, 15.0, cy), basalt, col, 0.025))
    parts.append(_p(f"GateApexBeacon_{tag}", mp.bm_octa_crystal((15.0, cy, 8.75), 0.38, 0.85), star, col, smooth=False))


def _assemble_spire_monolith(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build SM_FF_SpireOfAscension_Phase5 monolith cleanly without Z-fighting (<= 24,500 tris)."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    brass = mats["M_FF_Brass"]
    star = mats["MI_FF_CelestialStarlightGlow"]
    aurora = mats["MI_FF_AuroraTealGlow"]
    void_g = mats["MI_FF_VoidAbyssGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Ground Citadel Base, 15 Anchor Buttresses, Twin Gatehouses & Entry Stairs (Z=0..8.5m)
    parts.append(_p("P5_CitadelDrum", mp.bm_cylinder((0.0, 0.0, 3.05), 19.35, 6.10, 12, "Z", radius2=18.20), basalt, col, 0.04))
    parts.append(_p("P5_GrandParapet", mp.bm_tube_ring((0.0, 0.0, 6.45), 19.55, 17.50, 0.62, 12, "Z"), gold, col, 0.02))
    parts.append(_p("P5_SanctuaryCourt", mp.bm_cylinder((0.0, 0.0, 6.26), 17.20, 0.24, 12, "Z"), mithril, col, 0.02))
    parts.append(_p("P5_CourtAuroraRing", mp.bm_tube_ring((0.0, 0.0, 6.46), 15.60, 14.95, 0.14, 16, "Z"), aurora, col))

    for sy, tag in ((1.0, "N"), (-1.0, "S")):
        _add_ascendant_gatehouse(sy, mats, col, parts)
        y0, y1 = (11.40, 14.20) if sy > 0 else (-14.20, -11.40)
        parts.append(_p(f"P5_EntryStair_{tag}", spire1._bm_stair_wedge(y0, y1), stone, col, 0.02))
        yb = sy * 12.80
        parts.append(_p(f"P5_StairFlankLantern_{tag}", mp.bm_cylinder((22.40, yb + sy * 1.65, 1.40), 0.36, 2.80, 8, "Z", radius2=0.24), mithril, col))
        parts.append(_p(f"P5_StairBeacon_{tag}", mp.bm_octa_crystal((22.40, yb + sy * 1.65, 3.25), 0.28, 0.62), star, col, smooth=False))

    for idx, (sname, (fx, fy, _fz)) in enumerate(spire1.SPIRE_SOCKETS):
        r_f = math.hypot(fx, fy)
        parts.append(_p(f"P5_SocketShoe_{idx}", mp.bm_cylinder((fx, fy, 0.58), 1.42, 1.08, 8, "Z", radius2=1.18), basalt, col, 0.02))
        parts.append(_p(f"P5_SocketCap_{idx}", mp.bm_cylinder((fx, fy, 1.18), 1.24, 0.24, 8, "Z", radius2=1.08), gold, col, 0.015))
        if r_f > 18.2:
            ix, iy = fx * (15.8 / r_f), fy * (15.8 / r_f)
            parts.append(_p(f"P5_FootRib_{idx}", mp.bm_beam((fx * 0.96, fy * 0.96, 1.30), (ix, iy, 9.20), 0.92, 0.98), mithril, col, 0.02))
            parts.append(_p(f"P5_FootGem_{idx}", mp.bm_octa_crystal((fx * 0.95, fy * 0.95, 2.15), 0.28, 0.56), void_g, col, smooth=False))

    # 2. Sanctuary Terrace & 8 Flying Buttress Bastions (Z=6.4..34m)
    parts.append(_p("P5_TerraceDrum", mp.bm_cylinder((0.0, 0.0, 20.15), 14.35, 27.30, 10, "Z", radius2=11.35), mithril, col, 0.04))
    parts.append(_p("P5_TerraceBelt", mp.bm_tube_ring((0.0, 0.0, 34.15), 12.20, 10.55, 0.86, 10, "Z"), gold, col, 0.025))
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        cx, cy = math.cos(th), math.sin(th)
        ang_deg = math.degrees(th)
        parts.append(
            _p(
                f"P5_BastionPier_{k}",
                mp.bm_box((16.50 * cx, 16.50 * cy, 13.80), (2.50, 1.62, 15.00), (0.0, 0.0, ang_deg)),
                basalt,
                col,
                0.03,
            )
        )
        parts.append(
            _p(
                f"P5_BastionCap_{k}",
                mp.bm_frustum(21.45, 25.40, 1.25, 0.85, 0.24, 0.24, 16.50 * cx, 16.50 * cy),
                gold,
                col,
                0.015,
            )
        )
        parts.append(_p(f"P5_BastionOrb_{k}", mp.bm_octa_crystal((16.50 * cx, 16.50 * cy, 26.30), 0.58, 1.35), aurora, col, smooth=False))
        # Upper flying arch springing cleanly into Nave
        parts.append(
            _p(
                f"P5_FlyArch_{k}",
                mp.bm_beam((16.05 * cx, 16.05 * cy, 20.40), (11.55 * cx, 11.55 * cy, 32.75), 0.78, 1.12),
                mithril,
                col,
                0.02,
            )
        )
        parts.append(
            _p(
                f"P5_FlyArchTrim_{k}",
                mp.bm_beam((16.05 * cx, 16.05 * cy, 21.45), (11.55 * cx, 11.55 * cy, 33.65), 0.34, 0.34),
                gold,
                col,
                0.015,
            )
        )

    for k in range(10):
        th = math.radians(k * 36.0)
        cx, cy = math.cos(th), math.sin(th)
        parts.append(
            _p(
                f"P5_TerraceRib_{k}",
                mp.bm_beam((14.70 * cx, 14.70 * cy, 7.10), (11.75 * cx, 11.75 * cy, 33.45), 0.56, 0.62),
                gold,
                col,
                0.015,
            )
        )
        th_w = math.radians(k * 36.0 + 18.0)
        wx, wy = math.cos(th_w), math.sin(th_w)
        parts.append(
            _p(
                f"P5_TerraceLancet_{k}",
                mp.bm_beam((13.45 * wx, 13.45 * wy, 12.60), (12.15 * wx, 12.15 * wy, 26.80), 0.55, 1.25),
                void_g,
                col,
                0.012,
            )
        )

    # 3. Gilded Celestial Nave & Cardinal Balcony Chapels (Z=34.5..84m)
    parts.append(_p("P5_NaveCore", mp.bm_cylinder((0.0, 0.0, 59.25), 10.95, 49.00, 10, "Z", radius2=7.25), basalt, col, 0.04))
    parts.append(_p("P5_NaveCrownRing", mp.bm_tube_ring((0.0, 0.0, 84.35), 8.25, 6.70, 1.05, 10, "Z"), gold, col, 0.025))
    parts.append(_p("P5_NaveMidBelt", mp.bm_tube_ring((0.0, 0.0, 58.00), 10.20, 8.55, 0.82, 10, "Z"), gold, col, 0.02))

    for k in range(10):
        th = math.radians(k * 36.0)
        cx, cy = math.cos(th), math.sin(th)
        parts.append(
            _p(
                f"P5_NaveRib_{k}",
                mp.bm_beam((11.25 * cx, 11.25 * cy, 34.70), (7.60 * cx, 7.60 * cy, 83.60), 0.52, 0.58),
                mithril,
                col,
                0.015,
            )
        )
        th_l = math.radians(k * 36.0 + 18.0)
        lx, ly = math.cos(th_l), math.sin(th_l)
        parts.append(
            _p(
                f"P5_NaveStarStrip_{k}",
                mp.bm_beam((10.15 * lx, 10.15 * ly, 38.00), (7.80 * lx, 7.80 * ly, 80.50), 0.24, 0.48),
                star,
                col,
                0.01,
            )
        )

    # 4 Cardinal Cantilevered Chapel Galleries at Z=56m & Z=78m
    for z_gal, r_gal, tag in ((56.0, 11.90, "Low"), (78.0, 9.65, "High")):
        for k in range(4):
            th = math.radians(k * 90.0 + 45.0)
            cx, cy = math.cos(th), math.sin(th)
            parts.append(
                _p(
                    f"P5_ChapelDeck_{tag}_{k}",
                    mp.bm_cylinder((r_gal * cx, r_gal * cy, z_gal), 2.15, 0.68, 8, "Z", radius2=1.45),
                    mithril,
                    col,
                    0.02,
                )
            )
            parts.append(_p(f"P5_ChapelRim_{tag}_{k}", mp.bm_tube_ring((r_gal * cx, r_gal * cy, z_gal + 0.52), 2.25, 1.80, 0.24, 8, "Z"), gold, col, 0.01))
            parts.append(_p(f"P5_ChapelBeacon_{tag}_{k}", mp.bm_octa_crystal((r_gal * cx, r_gal * cy, z_gal + 2.35), 0.65, 1.55), star, col, smooth=False))

    # 4. Open Starlight Filigree Belfry & Singularity Core Column (Z=84.5..128m)
    parts.append(_p("P5_BelfryVoidCore", mp.bm_cylinder((0.0, 0.0, 106.50), 2.15, 42.60, 12, "Z", radius2=1.45), void_g, col))
    for cz in (91.0, 101.0, 111.0, 121.0):
        r_c = 2.65 - (cz - 91.0) * 0.025
        parts.append(_p(f"P5_CoreCollar_{cz:.0f}", mp.bm_tube_ring((0.0, 0.0, cz), r_c, r_c - 0.55, 0.62, 12, "Z"), gold, col, 0.015))

    for k in range(6):
        th = math.radians(k * 60.0)
        th_next = math.radians((k + 1) * 60.0)
        cx, cy = math.cos(th), math.sin(th)
        nx, ny = math.cos(th_next), math.sin(th_next)
        mx, my = math.cos(th + math.radians(30.0)), math.sin(th + math.radians(30.0))
        parts.append(
            _p(
                f"P5_BelfryPier_{k}",
                mp.bm_beam((7.00 * cx, 7.00 * cy, 84.90), (4.70 * cx, 4.70 * cy, 127.40), 0.68, 0.68),
                mithril,
                col,
                0.015,
            )
        )
        # Gothic pointed lancet arches bridging neighboring Belfry piers at crown & midgallery
        parts.append(_p(f"P5_BelfryArchL_{k}", mp.bm_beam((5.10 * cx, 5.10 * cy, 119.50), (5.05 * mx, 5.05 * my, 124.20), 0.40, 0.42), gold, col, 0.012))
        parts.append(_p(f"P5_BelfryArchR_{k}", mp.bm_beam((5.10 * nx, 5.10 * ny, 119.50), (5.05 * mx, 5.05 * my, 124.20), 0.40, 0.42), gold, col, 0.012))
        parts.append(
            _p(
                f"P5_BelfrySpire_{k}",
                mp.bm_cylinder((8.25 * cx, 8.25 * cy, 98.00), 1.05, 30.00, 6, "Z", radius2=0.14),
                basalt,
                col,
                0.015,
            )
        )
        parts.append(_p(f"P5_BelfryPinGem_{k}", mp.bm_octa_crystal((8.25 * cx, 8.25 * cy, 114.20), 0.55, 1.30), aurora, col, smooth=False))

    parts.append(_p("P5_BelfryCap", mp.bm_cylinder((0.0, 0.0, 128.40), 5.65, 1.40, 12, "Z", radius2=4.55), gold, col, 0.02))

    # 5. Celestial Apex Pinnacle & Hovering Octa-Crystal Beacon (Z=129..162m)
    parts.append(_p("P5_ApexNeedle", mp.bm_cylinder((0.0, 0.0, 142.50), 3.60, 27.00, 8, "Z", radius2=0.72), mithril, col, 0.02))
    parts.append(_p("P5_ApexGoldFlange", mp.bm_cylinder((0.0, 0.0, 149.00), 2.15, 1.15, 8, "Z", radius2=1.65), brass, col))
    for k in range(4):
        th = math.radians(k * 90.0)
        cx, cy = math.cos(th), math.sin(th)
        parts.append(
            _p(
                f"P5_ApexTalon_{k}",
                mp.bm_beam((3.20 * cx, 3.20 * cy, 134.00), (2.40 * cx, 2.40 * cy, 159.00), 0.42, 0.48),
                gold,
                col,
                0.015,
            )
        )
    parts.append(_p("P5_ApexStarCrystal", mp.bm_octa_crystal((0.0, 0.0, 159.50), 2.45, 5.80), star, col, smooth=False))

    _check_budget("SM_FF_SpireOfAscension_Phase5", parts, 24500)
    return parts


def _assemble_floating_sanctuaries(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """3 orbiting arcane sky-sanctums at R=23m around local origin (0,0,0)."""
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    aurora = mats["MI_FF_AuroraTealGlow"]
    void_g = mats["MI_FF_VoidAbyssGlow"]
    star = mats["MI_FF_CelestialStarlightGlow"]

    parts: list[bpy.types.Object] = []
    for k in range(3):
        th = math.radians(k * 120.0 + 30.0)
        rx, ry = 23.0 * math.cos(th), 23.0 * math.sin(th)
        z_off = (k - 1) * 3.8

        parts.append(_p(f"Sanct_RootCone_{k}", mp.bm_cylinder((rx, ry, z_off - 4.20), 0.40, 8.40, 8, "Z", radius2=4.60), basalt, col, 0.04))
        parts.append(_p(f"Sanct_Deck_{k}", mp.bm_cylinder((rx, ry, z_off + 0.55), 4.95, 1.04, 8, "Z", radius2=5.20), stone, col, 0.025))
        parts.append(_p(f"Sanct_GoldRim_{k}", mp.bm_tube_ring((rx, ry, z_off + 1.18), 5.38, 4.75, 0.30, 8, "Z"), gold, col, 0.015))
        parts.append(_p(f"Sanct_AuroraTail_{k}", mp.bm_octa_crystal((rx, ry, z_off - 9.40), 0.85, 2.20), aurora, col, smooth=False))
        parts.append(_p(f"Sanct_VoidOrb_{k}", mp.bm_octa_crystal((rx, ry, z_off + 4.20), 1.25, 2.40), void_g, col, smooth=False))

        for p in range(4):
            ap = math.radians(p * 90.0 + 45.0)
            px, py = rx + 3.45 * math.cos(ap), ry + 3.45 * math.sin(ap)
            parts.append(_p(f"Sanct_Pillar_{k}_{p}", mp.bm_cylinder((px, py, z_off + 4.30), 0.36, 6.20, 8, "Z", radius2=0.28), mithril, col, 0.015))
        parts.append(_p(f"Sanct_EaveTrim_{k}", mp.bm_tube_ring((rx, ry, z_off + 7.42), 4.10, 3.20, 0.32, 8, "Z"), gold, col, 0.015))
        parts.append(_p(f"Sanct_PavilionCap_{k}", mp.bm_frustum(z_off + 7.62, z_off + 12.25, 3.85, 3.85, 0.40, 0.40, rx, ry), mithril, col, 0.02))
        parts.append(_p(f"Sanct_ApexGem_{k}", mp.bm_octa_crystal((rx, ry, z_off + 13.35), 0.65, 1.45), star, col, smooth=False))

    _check_budget("SM_FF_SpireP5_FloatingSanctuaries", parts, 4800)
    return parts


def _assemble_celestial_crown(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Triple counter-tilted Sun-Gold & Mithril celestial astrolabe crown rings at local origin."""
    mithril = mats["M_FF_MithrilSteel"]
    gold = mats["M_FF_SunGold"]
    star = mats["MI_FF_CelestialStarlightGlow"]
    aurora = mats["MI_FF_AuroraTealGlow"]
    void_g = mats["MI_FF_VoidAbyssGlow"]

    parts = [
        _p("Crown_OuterRing", _bm_tilted_ring((0.0, 0.0, 0.0), 12.20, 11.20, 0.92, (16.0, -10.0, 0.0), 44), gold, col, 0.03),
        _p("Crown_MidRing", _bm_tilted_ring((0.0, 0.0, 0.0), 9.40, 8.55, 0.78, (-20.0, 14.0, 30.0), 40), mithril, col, 0.03),
        _p("Crown_InnerRing", _bm_tilted_ring((0.0, 0.0, 0.0), 6.60, 5.90, 0.64, (24.0, 18.0, -25.0), 36), void_g, col, 0.025),
    ]

    for idx, rot_deg, radius, crystal_mat, count in (
        (0, (16.0, -10.0, 0.0), 11.70, star, 8),
        (1, (-20.0, 14.0, 30.0), 8.98, aurora, 6),
    ):
        rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
        for k in range(count):
            th = math.radians(k * (360.0 / count))
            pt = rot_m @ Vector((radius * math.cos(th), radius * math.sin(th), 0.0))
            parts.append(
                _p(
                    f"Crown_Gem_{idx}_{k}",
                    mp.bm_octa_crystal((pt.x, pt.y, pt.z), 0.68, 1.50),
                    crystal_mat,
                    col,
                    smooth=False,
                )
            )

    _check_budget("SM_FF_SpireP5_CelestialCrown", parts, 4800)
    return parts


def _assemble_aurora_ribbons(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """3 ascending helical Aurora Teal & Starlight crystal ribbon arcs framing the Spire summit."""
    gold = mats["M_FF_SunGold"]
    aurora = mats["MI_FF_AuroraTealGlow"]
    star = mats["MI_FF_CelestialStarlightGlow"]

    parts: list[bpy.types.Object] = []
    n_steps = 12
    for arm in range(3):
        base_th = arm * (2.0 * math.pi / 3.0)
        pts_aurora: list[tuple[float, float, float]] = []
        pts_rail: list[tuple[float, float, float]] = []
        for i in range(n_steps + 1):
            t = i / float(n_steps)
            ang = base_th + t * 2.25
            r = 12.60 - t * 6.80
            z = -8.50 + t * 32.50
            pts_aurora.append((r * math.cos(ang), r * math.sin(ang), z))
            pts_rail.append(((r + 0.55) * math.cos(ang), (r + 0.55) * math.sin(ang), z - 0.14))
        for i in range(n_steps):
            parts.append(_p(f"Aurora_Seg_{arm}_{i}", mp.bm_beam(pts_aurora[i], pts_aurora[i + 1], 0.56, 0.24), aurora, col, 0.04))
            parts.append(_p(f"Aurora_Rail_{arm}_{i}", mp.bm_beam(pts_rail[i], pts_rail[i + 1], 0.22, 0.18), gold, col, 0.03))
        top_pt = pts_aurora[-1]
        parts.append(_p(f"Aurora_ApexGem_{arm}", mp.bm_octa_crystal((top_pt[0], top_pt[1], top_pt[2] + 1.35), 0.72, 1.75), star, col, smooth=False))

    _check_budget("SM_FF_SpireP5_AuroraRibbons", parts, 4800)
    return parts


def _export_phase5_monolith() -> None:
    col, mats = _setup()
    parts = _assemble_spire_monolith(mats, col)
    mesh_name = "SM_FF_SpireOfAscension_Phase5"
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mats["M_FF_DarkBasalt"],
        cam_loc=Vector((108.0, -124.0, 96.0)),
        target=Vector((0.0, 0.0, 74.0)),
        lights=SPIRE_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=32.0,
        texels_per_meter=0.14,
        sockets=spire1.SPIRE_SOCKETS,
        qa_out=None,
        ucx_bmeshes=spire1.build_spire_base_ucx(mesh_name),
    )


def _export_subassembly(mesh_name: str, builder, cam_loc: Vector) -> None:
    col, mats = _setup()
    parts = builder(mats, col)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mats["M_FF_DarkBasalt"],
        cam_loc=cam_loc,
        target=Vector((0.0, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=38.0,
        texels_per_meter=0.28,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
    )


def _render_composite_phase5_showcase() -> None:
    col, mats = _setup()

    def _place(objs: list[bpy.types.Object], z_off: float) -> None:
        for o in objs:
            mp.apply_box_uv(o.data, 0.14, True)
            mp.apply_weighted_normals(o)
            o.location = (o.location.x, o.location.y, o.location.z + z_off)

    _place(_assemble_spire_monolith(mats, col), 0.0)
    _place(_assemble_floating_sanctuaries(mats, col), 108.0)
    _place(_assemble_celestial_crown(mats, col), 146.0)
    _place(_assemble_aurora_ribbons(mats, col), 165.0)

    cam_loc = Vector((138.0, -158.0, 128.0))
    target = Vector((0.0, 0.0, 88.0))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 30.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in SPIRE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / "Icon_SpireOfAscension_Phase5.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(
        comp,
        ICON_DIR / "T_Icon_SpireOfAscension_Phase5_256.png",
        ICON_DIR / "T_Icon_SpireOfAscension_Phase5_512.png",
    )
    mp.render_qa_sheet(comp, QA_DIR / "QA_SM_FF_SpireOfAscension_Phase5.png", cam_loc, target, cam_lens=30.0)


def main() -> int:
    _export_phase5_monolith()
    _export_subassembly("SM_FF_SpireP5_FloatingSanctuaries", _assemble_floating_sanctuaries, Vector((42.0, -48.0, 26.0)))
    _export_subassembly("SM_FF_SpireP5_CelestialCrown", _assemble_celestial_crown, Vector((22.0, -25.0, 16.0)))
    _export_subassembly("SM_FF_SpireP5_AuroraRibbons", _assemble_aurora_ribbons, Vector((26.0, -30.0, 22.0)))
    _render_composite_phase5_showcase()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
