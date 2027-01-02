#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for Tier 9 Ascendant Machines & Animated Assemblies (AAA Pass):
  1. SM_FF_CelestialAltar              + _Astrolabe + _VfxProxy  (Build_Converter_C)
  2. SM_FF_ArcaneSingularityForge      + _NebulaCore + _Rings    (Build_QuantumEncoder_C)
  3. SM_FF_MainAstralGate              + _Halo                   (Build_Portal_C)
  4. SM_FF_SatelliteAstralGate                                   (Build_PortalSatellite_C)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t9_machines_pack.py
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
import build_t5_machines_pack as t5_mach  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BLEND_MACH_DIR = REPO_ROOT / "assets" / "blender" / "tier09" / "machines"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier09" / "qa"

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((36.0, -40.0, 44.0)), 16000.0, 20.0),
    ("Studio_Fill_Light", Vector((-34.0, -26.0, 24.0)), 7200.0, 24.0),
    ("Studio_Rim_Light", Vector((-26.0, 36.0, 36.0)), 9600.0, 20.0),
]

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((12.0, -14.0, 12.0)), 3400.0, 7.0),
    ("Studio_Fill_Light", Vector((-12.0, -10.0, 6.0)), 1500.0, 9.0),
    ("Studio_Rim_Light", Vector((-8.0, 12.0, 10.0)), 2100.0, 7.0),
]


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t9_materials()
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


def _extend_seg(a: tuple[float, float, float], b: tuple[float, float, float], pad_a: float = 0.08, pad_b: float = 0.08) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    va, vb = Vector(a), Vector(b)
    d = vb - va
    ln = d.length
    if ln < 1e-4:
        return a, b
    u = d / ln
    return tuple(va - u * pad_a), tuple(vb + u * pad_b)


def _bm_loft_rect_path(
    pts: list[tuple[float, float, float]],
    widths: list[float] | float,
    heights: list[float] | float,
    side_vec: tuple[float, float, float] = (1.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    """Swept watertight rectangular loft along 3D polyline -> 0 segment overlap & 0 bend notches."""
    n = len(pts)
    ws = [float(widths)] * n if isinstance(widths, (int, float)) else [float(w) for w in widths]
    hs = [float(heights)] * n if isinstance(heights, (int, float)) else [float(h) for h in heights]
    sv = Vector(side_vec).normalized()
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n):
        p = Vector(pts[i])
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(pts[-2])).normalized()
        else:
            t = ((Vector(pts[i + 1]) - p).normalized() + (p - Vector(pts[i - 1])).normalized())
            if t.length < 1e-5:
                t = (Vector(pts[i + 1]) - p).normalized()
            else:
                t.normalize()
        u = sv - sv.dot(t) * t
        if u.length < 1e-5:
            alt = Vector((0.0, 1.0, 0.0)) if abs(t.z) > 0.8 else Vector((0.0, 0.0, 1.0))
            u = alt.cross(t)
        u.normalize()
        v = t.cross(u).normalized()
        hw, hh = 0.5 * ws[i], 0.5 * hs[i]
        c0 = bm.verts.new(p - u * hw - v * hh)
        c1 = bm.verts.new(p + u * hw - v * hh)
        c2 = bm.verts.new(p + u * hw + v * hh)
        c3 = bm.verts.new(p - u * hw + v * hh)
        rings.append([c0, c1, c2, c3])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _add_clean_handwheel_valve(
    parts: list[bpy.types.Object],
    prefix: str,
    center_xyz: tuple[float, float, float],
    face_dir: str,
    radius: float,
    brass: bpy.types.Material,
    iron: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Zero-Z-fighting handwheel valve with axially staggered spokes."""
    cx, cy, cz = center_xyz
    axis = face_dir[-1]
    sign = -1.0 if face_dir.startswith("-") else 1.0
    stem_c = (cx - sign * 0.18 if axis == "X" else cx, cy - sign * 0.18 if axis == "Y" else cy, cz)
    parts.append(_p(f"{prefix}_Stem", mp.bm_cylinder(stem_c, radius * 0.24, 0.28, 8, axis), iron, col, 0.0))
    parts.append(_p(f"{prefix}_Rim", mp.bm_tube_ring(center_xyz, radius, radius * 0.72, 0.10, 12, axis), brass, col, 0.0))
    parts.append(_p(f"{prefix}_Hub", mp.bm_cylinder(center_xyz, radius * 0.28, 0.14, 8, axis), brass, col, 0.0))
    span = radius * 0.80
    off = 0.018
    if axis == "X":
        parts.append(_p(f"{prefix}_SpokeA", mp.bm_beam((cx + off, cy - span, cz), (cx + off, cy + span, cz), 0.022, 0.022), brass, col, 0.0))
        parts.append(_p(f"{prefix}_SpokeB", mp.bm_beam((cx - off, cy, cz - span), (cx - off, cy, cz + span), 0.022, 0.022), brass, col, 0.0))
    else:
        parts.append(_p(f"{prefix}_SpokeA", mp.bm_beam((cx - span, cy + off, cz), (cx + span, cy + off, cz), 0.022, 0.022), brass, col, 0.0))
        parts.append(_p(f"{prefix}_SpokeB", mp.bm_beam((cx, cy - off, cz - span), (cx, cy - off, cz + span), 0.022, 0.022), brass, col, 0.0))


def _add_belt_port_bay_x(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    stone: bpy.types.Material,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    void_depth: float = 0.58,
    is_output: bool = False,
) -> None:
    """Zero-Z-fighting hooded conveyor port facing +/-X with recessed M_FF_PortVoid (Input=Iron, Output=Brass)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    frame_mat = brass if is_output else iron
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((px + d_in * 0.32, py, pz - 0.32), (0.98, 2.38, 0.22)), stone, col, 0.015))
    parts.append(_p(f"{prefix}_Apron", mp.bm_box((px + out_sign * 0.11, py, pz - 0.15), (0.18, 1.80, 0.10)), frame_mat, col, 0.012))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((px + d_in * 0.31, py, pz + 1.11), (0.98, 2.42, 0.24)), frame_mat, col, 0.015))
    parts.append(_p(f"{prefix}_Trim", mp.bm_box((px + out_sign * 0.14, py, pz + 1.12), (0.14, 1.92, 0.14)), frame_mat, col, 0.01))
    for sy in (-1.06, 1.06):
        parts.append(_p(f"{prefix}_Jamb_{sy:+.2f}", mp.bm_box((px + d_in * 0.32, py + sy, pz + 0.39), (0.90, 0.24, 1.16)), frame_mat, col, 0.015))
        parts.append(_p(f"{prefix}_Flange_{sy:+.2f}", mp.bm_box((px + out_sign * 0.10, py + sy, pz + 0.39), (0.14, 0.16, 1.14)), frame_mat, col, 0.01))
    mp.add_port_void_plane(
        parts,
        f"{prefix}_PortVoid",
        (px + d_in * void_depth, py, pz + 0.38),
        1.88,
        1.20,
        "X",
        col,
        thickness=0.06,
        mat_void=void_mat,
    )


def _add_belt_port_bay_y(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    stone: bpy.types.Material,
    iron: bpy.types.Material,
    brass: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    void_depth: float = 0.58,
    is_output: bool = False,
) -> None:
    """Zero-Z-fighting hooded conveyor port facing +/-Y with recessed M_FF_PortVoid (Input=Iron, Output=Brass)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    frame_mat = brass if is_output else iron
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((px, py + d_in * 0.32, pz - 0.32), (2.34, 0.98, 0.22)), stone, col, 0.015))
    parts.append(_p(f"{prefix}_Apron", mp.bm_box((px, py + out_sign * 0.11, pz - 0.15), (1.80, 0.18, 0.10)), frame_mat, col, 0.012))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((px, py + d_in * 0.31, pz + 1.11), (2.38, 0.98, 0.24)), frame_mat, col, 0.015))
    parts.append(_p(f"{prefix}_Trim", mp.bm_box((px, py + out_sign * 0.14, pz + 1.12), (1.92, 0.14, 0.14)), frame_mat, col, 0.01))
    for sx in (-1.04, 1.04):
        parts.append(_p(f"{prefix}_Jamb_{sx:+.2f}", mp.bm_box((px + sx, py + d_in * 0.32, pz + 0.39), (0.24, 0.90, 1.16)), frame_mat, col, 0.015))
        parts.append(_p(f"{prefix}_Flange_{sx:+.2f}", mp.bm_box((px + sx, py + out_sign * 0.10, pz + 0.39), (0.16, 0.14, 1.14)), frame_mat, col, 0.01))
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


def _add_pipe_port_collar_y(
    parts: list[bpy.types.Object],
    prefix: str,
    port_xyz: tuple[float, float, float],
    out_sign: float,
    copper: bpy.types.Material,
    brass: bpy.types.Material,
    iron: bpy.types.Material,
    void_mat: bpy.types.Material,
    col: bpy.types.Collection,
    neck_len: float = 0.72,
    is_output: bool = False,
) -> None:
    """Zero-Z-fighting fluid/gas pipe port collar facing +/-Y with recessed bore disc (Input=Iron, Output=Brass)."""
    px, py, pz = port_xyz
    d_in = -out_sign
    flange_mat = brass if is_output else iron
    if pz <= 2.60:
        ped_h = max(0.20, pz - 0.56)
        parts.append(_p(f"{prefix}_Plinth", mp.bm_box((px, py + d_in * 0.52, ped_h * 0.5), (1.12, 0.58, ped_h)), iron, col, 0.015))
        parts.append(_p(f"{prefix}_Saddle", mp.bm_box((px, py + d_in * 0.52, pz - 0.48), (1.20, 0.36, 0.16)), flange_mat, col, 0.0))
    else:
        parts.append(_p(f"{prefix}_WallBolster", mp.bm_tube_ring((px, py + d_in * 0.48, pz), 0.64, 0.35, 0.20, 14, "Y"), flange_mat, col, 0.0))
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px, py + d_in * (0.10 + neck_len * 0.5), pz), 0.36, neck_len, 14, "Y"), copper, col, 0.0))
    parts.append(_p(f"{prefix}_Flange", mp.bm_tube_ring((px, py + d_in * 0.06, pz), 0.56, 0.35, 0.14, 14, "Y"), flange_mat, col, 0.0))
    mp.add_pipe_port_void_disc(
        parts,
        f"{prefix}_PipeVoid",
        (px, py + d_in * 0.11, pz),
        0.365,
        "Y",
        col,
        thickness=0.04,
        segments=14,
        mat_void=void_mat,
    )


def _add_gilded_power_spire(
    parts: list[bpy.types.Object],
    prefix: str,
    tip_xyz: tuple[float, float, float],
    base_z: float,
    anchor_xyz: tuple[float, float, float],
    mithril: bpy.types.Material,
    gold: bpy.types.Material,
    star: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Grounded Tier 9 Mithril & Sun-Gold power insulator mast centered on verified PowerInput coordinate."""
    tx, ty, tz = tip_xyz
    h_post = max(0.80, tz - base_z)
    parts.append(_p(f"{prefix}_Mast", mp.bm_cylinder((tx, ty, base_z + h_post * 0.50), 0.22, h_post, 10, "Z", radius2=0.14), mithril, col, 0.0))
    parts.append(_p(f"{prefix}_TipKnob", mp.bm_cylinder((tx, ty, tz - 0.04), 0.20, 0.24, 10, "Z"), gold, col, 0.0))
    parts.append(_p(f"{prefix}_CrownGem", mp.bm_octa_crystal((tx, ty, tz + 0.18), 0.16, 0.32), star, col, 0.0, smooth=False))
    for k in range(3):
        rz = tz - 0.26 - k * 0.22
        if rz > base_z + 0.15:
            parts.append(_p(f"{prefix}_Ring_{k}", mp.bm_tube_ring((tx, ty, rz), 0.34, 0.15, 0.08, 12, "Z"), gold, col, 0.0))
    parts.append(_p(f"{prefix}_Brace", mp.bm_beam((tx, ty, base_z + 0.35), anchor_xyz, 0.24, 0.24), mithril, col, 0.012))


# ---------------------------------------------------------------------------
# 1. SM_FF_CelestialAltar (Build_Converter_C) + Astrolabe + VfxProxy
# ---------------------------------------------------------------------------

def build_celestial_altar_vfx_proxy() -> None:
    """Buried 4cm chamfered basalt proxy replacing SM_VAT_Converter to prevent Missing Mesh log spam."""
    col, m = _setup_scene()
    parts = [_p("CA_HiddenVfxProxy", mp.bm_box((0.0, 0.0, 2.20), (0.04, 0.04, 0.04)), m["M_FF_DarkBasalt"], col, bevel=0.005, smooth=True)]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CelestialAltar_VfxProxy",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=m["M_FF_DarkBasalt"],
        cam_loc=Vector((2.0, -2.0, 3.0)),
        target=Vector((0.0, 0.0, 2.2)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_CelestialAltar_VfxProxy.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CelestialAltar_VfxProxy.fbx",
        texels_per_meter=1.0,
    )


def build_celestial_altar(skip_icons: bool = False) -> None:
    """
    Celestial Transmutation Altar (Build_Converter_C / SM_Converter_01):
      AAA Gothic Cathedral Observatory with curved flying buttresses, zodiac pylons, hanging censers,
      staggered luminous crucible rings, radial socket causeways, and zero Z-fighting.
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, star, void_g, aurora, glass, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Copper"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"], m["MI_FF_AuroraTealGlow"],
        m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Obsidian-Basalt & Mithril Sanctuary Dais + Staggered Crucible Basin (strict >= 4cm vertical steps)
    parts.append(_p("CA_DaisLow", mp.bm_cylinder((0.0, 0.0, 0.70), 6.50, 1.40, 8, "Z", radius2=6.15), basalt, col, 0.025))
    parts.append(_p("CA_DaisMid", mp.bm_cylinder((0.0, 0.0, 1.82), 5.82, 0.76, 8, "Z", radius2=5.42), stone, col, 0.02))
    parts.append(_p("CA_DaisGoldRim", mp.bm_tube_ring((0.0, 0.0, 2.34), 5.64, 5.04, 0.24, 16, "Z"), gold, col, 0.015))
    parts.append(_p("CA_CauldronBowl", mp.bm_cylinder((0.0, 0.0, 2.86), 3.45, 1.24, 16, "Z", radius2=3.88), mithril, col, 0.02))
    parts.append(_p("CA_CauldronRim", mp.bm_tube_ring((0.0, 0.0, 3.64), 4.08, 3.24, 0.28, 16, "Z"), gold, col, 0.015))
    parts.append(_p("CA_CrucibleFloor", mp.bm_cylinder((0.0, 0.0, 3.52), 3.18, 0.14, 16, "Z"), basalt, col, 0.01))
    parts.append(_p("CA_CrucibleVoid", mp.bm_cylinder((0.0, 0.0, 3.66), 2.95, 0.10, 16, "Z"), void_g, col, 0.0))
    parts.append(_p("CA_CrucibleAurora", mp.bm_tube_ring((0.0, 0.0, 3.79), 2.38, 2.02, 0.10, 20, "Z"), aurora, col, 0.0))
    parts.append(_p("CA_CrucibleStar", mp.bm_tube_ring((0.0, 0.0, 3.91), 1.38, 1.08, 0.08, 16, "Z"), star, col, 0.0))

    # 8 Zodiac Rune Pylons circling the sanctuary gallery between the 4 main corner piers
    for k in range(8):
        th = math.radians(k * 45.0 + 22.5)
        zx, zy = 4.65 * math.cos(th), 4.65 * math.sin(th)
        parts.append(_p(f"CA_ZodiacBase_{k}", mp.bm_cylinder((zx, zy, 2.66), 0.36, 0.72, 6, "Z", radius2=0.28), basalt, col, 0.0))
        parts.append(_p(f"CA_ZodiacSpire_{k}", mp.bm_cylinder((zx, zy, 3.38), 0.22, 0.68, 6, "Z", radius2=0.10), mithril, col, 0.0))
        parts.append(_p(f"CA_ZodiacGem_{k}", mp.bm_octa_crystal((zx, zy, 3.96), 0.16, 0.42), aurora if k % 2 == 0 else star, col, 0.0, smooth=False))

    # 10 Exact Foot Sockets (foot_01..foot_10) united via broad obsidian/mithril radial causeways
    foot_coords = [
        (4.001, -7.599, 1.00), (-4.005, -7.607, 1.00),
        (-7.521, -5.179, 1.00), (-7.518, 0.000, 1.00),
        (-7.511, 5.175, 1.00), (-4.011, 7.601, 1.00),
        (4.009, 7.599, 1.00), (7.504, 5.190, 1.00),
        (7.464, -0.008, 1.00), (7.528, -5.180, 1.00),
    ]
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        parts.append(_p(f"CA_FootPad_{idx:02d}", mp.bm_frustum(0.02, 1.06, 0.92, 0.92, 0.68, 0.68, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"CA_FootCap_{idx:02d}", mp.bm_box((fx, fy, 1.18), (1.34, 1.34, 0.18)), mithril, col, 0.015))
        parts.append(_p(f"CA_FootCauseway_{idx:02d}", mp.bm_beam((fx * 0.92, fy * 0.92, 0.88), (fx * 0.56, fy * 0.56, 1.48), 0.62, 0.46), stone, col, 0.0))
        parts.append(_p(f"CA_FootTrim_{idx:02d}", mp.bm_beam((fx * 0.90, fy * 0.90, 1.24), (fx * 0.58, fy * 0.58, 1.80), 0.24, 0.22), gold, col, 0.0))

    # 2. All 4 Verified Logistics Ports (+Y Inputs, -Y Output & Fluid Producer)
    _add_belt_port_bay_y(parts, "CA_BeltIn0", (-2.00, 6.80, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    _add_belt_port_bay_y(parts, "CA_BeltIn1", (2.00, 6.80, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    _add_belt_port_bay_y(parts, "CA_BeltOut0", (2.00, -6.60, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)
    _add_pipe_port_collar_y(parts, "CA_PipeOut", (-2.00, -7.00, 1.75), -1.0, copper, brass, iron, void, col, neck_len=0.72, is_output=True)

    parts.append(_p("CA_ChuteIn0", mp.bm_beam((-2.00, 5.95, 1.50), (-1.45, 3.65, 2.75), 0.88, 0.62), mithril, col, 0.0))
    parts.append(_p("CA_ChuteIn1", mp.bm_beam((2.00, 5.95, 1.50), (1.45, 3.65, 2.75), 0.88, 0.62), mithril, col, 0.0))
    parts.append(_p("CA_ChuteOut0", mp.bm_beam((2.00, -5.75, 1.50), (1.45, -3.65, 2.75), 0.88, 0.62), mithril, col, 0.0))
    pout_pts = mp.sample_cubic_bezier((-1.80, -3.50, 2.85), (-2.00, -4.70, 2.35), (-2.00, -5.80, 1.85), (-2.00, -6.25, 1.75), steps=4)
    parts.append(_p("CA_PipeRun", mp.bm_curved_pipe(pout_pts, 0.34, segs=10, collar_indices=[0, 4]), copper, col, 0.0))
    _add_clean_handwheel_valve(parts, "CA_Valve", (-2.68, -5.65, 1.75), "-X", 0.32, brass, iron, col)

    # 3. 4 Curved Multi-Segment Gothic Flying-Buttress Cathedral Arches & Hanging Crystal Censers (Z=2.1..16.5m)
    for idx, (px, py) in enumerate(((5.15, -5.15), (5.15, 5.15), (-5.15, 5.15), (-5.15, -5.15))):
        yaw = math.degrees(math.atan2(py, px))
        parts.append(_p(f"CA_PylonBase_{idx}", mp.bm_frustum(1.90, 4.35, 1.38, 1.38, 1.06, 1.06, cx=px, cy=py), basalt, col, 0.02))
        parts.append(_p(f"CA_PylonCollar_{idx}", mp.bm_box((px * 0.94, py * 0.94, 4.55), (1.42, 1.42, 0.28), (0.0, 0.0, yaw)), gold, col, 0.015))
        # Illuminated Void Relic Chamber perched on each bastion corner
        parts.append(_p(f"CA_PylonGlass_{idx}", mp.bm_open_cylinder((px * 0.94, py * 0.94, 5.75), 0.56, 1.85, 12, "Z"), glass, col, 0.0, recalc_normals=False))
        parts.append(_p(f"CA_PylonGem_{idx}", mp.bm_octa_crystal((px * 0.94, py * 0.94, 5.75), 0.34, 1.25), void_g, col, 0.0, smooth=False))
        parts.append(_p(f"CA_PylonTopCap_{idx}", mp.bm_cylinder((px * 0.94, py * 0.94, 6.85), 0.72, 0.32, 8, "Z", radius2=0.58), gold, col, 0.015))

        # Continuous lofted Curved Flying Cathedral Rib + Gold Spine (0 segment overlap & 0 V-notches!)
        rib_pts = mp.sample_cubic_bezier((px * 0.92, py * 0.92, 6.95), (px * 0.88, py * 0.88, 10.60), (px * 0.62, py * 0.62, 13.40), (px * 0.25, py * 0.25, 13.90), steps=5)
        n_rib = len(rib_pts)
        tang_side = (-py, px, 0.0)
        parts.append(_p(
            f"CA_FlyRib_{idx}",
            _bm_loft_rect_path(
                rib_pts,
                [0.78 - 0.16 * (i / (n_rib - 1)) for i in range(n_rib)],
                [0.86 - 0.16 * (i / (n_rib - 1)) for i in range(n_rib)],
                side_vec=tang_side,
            ),
            mithril,
            col,
            0.0,
        ))
        gold_rib_pts = [(p[0] * 1.04, p[1] * 1.04, p[2] + 0.42) for p in rib_pts]
        parts.append(_p(
            f"CA_FlyGoldRib_{idx}",
            _bm_loft_rect_path(
                gold_rib_pts,
                [0.32 - 0.06 * (i / (n_rib - 1)) for i in range(n_rib)],
                0.28,
                side_vec=tang_side,
            ),
            gold,
            col,
            0.0,
        ))
        for j_i in (1, 3):
            jp = rib_pts[j_i]
            parts.append(_p(f"CA_FlyBoss_{idx}_{j_i}", mp.bm_cylinder(jp, 0.56, 0.42, 8, "Z"), gold, col))

        # Flanking pinnacle spire & hanging censer crystal inside each arch corner
        parts.append(_p(f"CA_CornerPin_{idx}", mp.bm_cylinder((px * 1.06, py * 1.06, 6.60), 0.44, 4.60, 8, "Z", radius2=0.10), basalt, col, 0.015))
        parts.append(_p(f"CA_CornerStar_{idx}", mp.bm_octa_crystal((px * 1.06, py * 1.06, 9.25), 0.36, 1.05), star, col, 0.0, smooth=False))
        parts.append(_p(f"CA_ArchFinial_{idx}", mp.bm_octa_crystal((px * 0.68, py * 0.68, 13.40), 0.36, 1.15), aurora, col, 0.0, smooth=False))
        parts.append(_p(f"CA_CenserDrop_{idx}", mp.bm_cylinder((px * 0.45, py * 0.45, 12.60), 0.08, 1.40, 8, "Z"), gold, col))
        parts.append(_p(f"CA_CenserGem_{idx}", mp.bm_octa_crystal((px * 0.45, py * 0.45, 11.65), 0.26, 0.62), star, col, 0.0, smooth=False))

    # Apex Keystone Canopy floating at Z=13.9..16.8m (strictly clear above Astrolabe Z=7.6m)
    parts.append(_p("CA_CrownRing", mp.bm_tube_ring((0.0, 0.0, 14.00), 2.75, 1.72, 0.56, 20, "Z"), gold, col, 0.02))
    parts.append(_p("CA_CrownHalo", mp.bm_tube_ring((0.0, 0.0, 13.55), 3.15, 2.85, 0.18, 24, "Z"), aurora, col, 0.0))
    parts.append(_p("CA_CrownDome", mp.bm_cylinder((0.0, 0.0, 14.90), 1.95, 1.45, 12, "Z", radius2=0.62), mithril, col, 0.02))
    parts.append(_p("CA_CrownGem", mp.bm_octa_crystal((0.0, 0.0, 16.25), 0.55, 1.65), star, col, 0.0, smooth=False))

    # 4. Verified Power Spire (+5.25, +7.67, 5.08) & Indicator Bracket (-6.9934, +5.5233, 3.8477)
    parts.append(_p("CA_PowerPier", mp.bm_frustum(0.0, 2.40, 0.82, 0.82, 0.62, 0.62, cx=5.25, cy=7.67), stone, col, 0.02))
    _add_gilded_power_spire(parts, "CA_Power", (5.25, 7.67, 5.08), 2.35, (4.80, 5.10, 4.10), mithril, gold, star, col)
    parts.append(_p("CA_IndPier", mp.bm_frustum(0.0, 3.72, 0.55, 0.55, 0.36, 0.36, cx=-6.9934, cy=5.5233), stone, col, 0.015))
    parts.append(_p("CA_IndPad", mp.bm_cylinder((-6.9934, 5.5233, 3.76), 0.32, 0.16, 10, "Z"), gold, col, 0.0))
    parts.append(_p("CA_IndBrace", mp.bm_beam((-6.9934, 5.5233, 3.70), (-4.90, 4.80, 3.20), 0.24, 0.24), iron, col, 0.01))

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_CelestialAltar_01", (0.0, 0.0, 1.10), (13.0, 13.0, 2.20)),
        ("UCX_SM_FF_CelestialAltar_02", (0.0, 0.0, 8.20), (8.2, 8.2, 12.0)),
    ]
    _check_budget("SM_FF_CelestialAltar", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CelestialAltar",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((26.0, -28.0, 22.0)),
        target=Vector((0.0, 0.0, 7.2)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_CelestialAltar.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CelestialAltar.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_CelestialAltar_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_CelestialAltar_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.28,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_CelestialAltar.png",
    )


def build_celestial_altar_astrolabe() -> None:
    """Animated double-ring Sun-Gold & Mithril transmutation astrolabe orbiting a Starlight octahedron."""
    col, m = _setup_scene()
    gold, mithril, star, void_g, aurora = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"], m["MI_FF_AuroraTealGlow"],
    )
    parts = [
        _p("CAA_RingOuter", _bm_tilted_ring((0.0, 0.0, 0.0), 3.15, 2.75, 0.34, (22.0, -14.0, 0.0), 32), gold, col, 0.0),
        _p("CAA_RingMid", _bm_tilted_ring((0.0, 0.0, 0.0), 2.48, 2.15, 0.28, (-30.0, 22.0, 40.0), 28), mithril, col, 0.0),
        _p("CAA_RingInner", _bm_tilted_ring((0.0, 0.0, 0.0), 1.82, 1.55, 0.22, (48.0, -32.0, 80.0), 24), gold, col, 0.0),
        _p("CAA_CoreGem", mp.bm_octa_crystal((0.0, 0.0, 0.0), 0.95, 2.25), void_g, col, 0.0, smooth=False),
        _p("CAA_CoreHalo", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.25, 1.05, 0.16, 20, "Z"), star, col, 0.0, smooth=False),
    ]
    rot_m = Euler((math.radians(22.0), math.radians(-14.0), 0.0), "XYZ").to_matrix()
    for k in range(6):
        th = math.radians(k * 60.0)
        p_out = rot_m @ Vector((3.22 * math.cos(th), 3.22 * math.sin(th), 0.0))
        gmat = star if k % 2 == 0 else aurora
        parts.append(_p(f"CAA_StarNode_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.26, 0.62), gmat, col, 0.0, smooth=False))
    _check_budget("SM_FF_CelestialAltar_Astrolabe", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_CelestialAltar_Astrolabe",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mithril,
        cam_loc=Vector((7.5, -8.0, 4.8)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_CelestialAltar_Astrolabe.blend",
        fbx_out=EXPORT_DIR / "SM_FF_CelestialAltar_Astrolabe.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_CelestialAltar_Astrolabe.png",
    )


# ---------------------------------------------------------------------------
# 2. SM_FF_ArcaneSingularityForge (Build_QuantumEncoder_C) + NebulaCore + Rings
# ---------------------------------------------------------------------------

def build_arcane_singularity_forge(skip_icons: bool = False) -> None:
    """
    Monumental Floating Runestone & Sun-Gold Singularity Cathedral (Build_QuantumEncoder_C):
      - Input1 (+2.00,+24.60,1.00) +Y   - Input2 (-2.00,+24.60,1.00) +Y   - InPut3 (-6.00,+21.00,1.00) +Y
      - PipeInput1 (+6.00,+20.90,1.75) +Y
      - Output0 (-2.00,-21.00,1.00) -Y  - PipeOutput1 (+2.00,-21.60,1.75) -Y
      - Power (+8.5754,+20.2969,4.7923) - Indicator (-6.2484,+17.1800,4.8617)
      - Ladder (+8.6988,+19.0162,2.1411)
      - 16 Foot sockets (foot_01..foot_16) at Z=0.80m
      - Open central sanctuary around (0,0,10.5m) housing animated NebulaCore + Rings
    """
    col, m = _setup_scene()
    basalt, stone, iron, copper, brass, mithril, gold, patina, mahog, star, void_g, aurora, glass, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_Copper"],
        m["M_FF_Brass"], m["M_FF_MithrilSteel"], m["M_FF_SunGold"], m["M_FF_PatinaCopper"], m["M_FF_Mahogany"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"], m["MI_FF_AuroraTealGlow"],
        m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    # 1. Stepped Cathedral Plinth & Flying Nave Platform (staggered heights >= 6cm off Z=0 -> 0 Z-fighting)
    parts.append(_p("SF_NorthPlinth", mp.bm_frustum(0.06, 1.50, 8.20, 5.65, 7.80, 5.35, cx=0.0, cy=14.40), basalt, col, 0.03))
    parts.append(_p("SF_NorthDeck", mp.bm_box((0.0, 14.40, 2.38), (15.10, 11.30, 1.60)), stone, col, 0.025))
    parts.append(_p("SF_SouthPlinth", mp.bm_frustum(0.06, 1.50, 8.00, 6.20, 7.60, 5.80, cx=0.0, cy=-13.80), basalt, col, 0.03))
    parts.append(_p("SF_SouthDeck", mp.bm_box((0.0, -13.80, 2.38), (14.70, 11.30, 1.60)), stone, col, 0.025))
    parts.append(_p("SF_CenterBridge", mp.bm_box((0.0, 0.40, 1.65), (18.40, 17.60, 3.24)), basalt, col, 0.03))
    parts.append(_p("SF_CenterSlab", mp.bm_box((0.0, 0.40, 3.58), (19.20, 18.40, 0.48)), mithril, col, 0.025))

    # 16 Exact Foot Sockets (foot_01..foot_16)
    foot_coords = [
        (10.508, 0.000, 0.80), (-10.508, 0.000, 0.80),
        (-8.951, -6.173, 0.80), (-5.519, -12.019, 0.80),
        (-5.532, -18.031, 0.80), (5.532, -18.031, 0.80),
        (5.519, -12.019, 0.80), (8.951, -6.173, 0.80),
        (-8.955, 6.150, 0.80), (8.955, 6.150, 0.80),
        (-5.505, 12.000, 0.80), (5.505, 12.000, 0.80),
        (-8.316, 17.760, 0.80), (8.316, 17.760, 0.80),
        (-4.334, 23.416, 0.80), (4.334, 23.416, 0.80),
    ]
    foot_bm = bmesh.new()
    for idx, (fx, fy, _fz) in enumerate(foot_coords, start=1):
        if idx in (15, 16):
            mp._append_bm(foot_bm, mp.bm_frustum(0.0, 0.82, 0.46, 0.46, 0.34, 0.34, cx=fx, cy=fy))
        else:
            mp._append_bm(foot_bm, mp.bm_frustum(0.0, 1.05, 0.92, 0.92, 0.68, 0.68, cx=fx, cy=fy))
    bmesh.ops.recalc_face_normals(foot_bm, faces=foot_bm.faces)
    parts.append(_p("SF_FootPads", foot_bm, stone, col, 0.0))

    # 2. All 6 Verified Logistics Bays (North +Y Inputs, South -Y Outputs) — Obsidian & Mithril Portal Hood
    parts.append(_p("SF_NorthGateExt", mp.bm_box((0.0, 21.96, 1.60), (7.90, 4.00, 3.10)), basalt, col, 0.025))
    parts.append(_p("SF_NorthVaultLow", mp.bm_frustum(3.10, 4.14, 4.00, 2.00, 2.70, 1.80, cx=0.0, cy=21.96), mithril, col, 0.02))
    parts.append(_p("SF_NorthVaultCap", mp.bm_frustum(4.08, 5.10, 2.50, 1.65, 0.55, 1.40, cx=0.0, cy=21.96), gold, col, 0.015))
    parts.append(_p("SF_In3Pier", mp.bm_box((-6.00, 20.16, 1.40), (2.76, 0.48, 2.70)), basalt, col, 0.02))
    parts.append(_p("SF_In3Cap", mp.bm_box((-6.00, 20.22, 2.86), (2.88, 0.56, 0.16)), gold, col, 0.015))
    parts.append(_p("SF_SouthGateExt", mp.bm_box((0.0, -19.48, 1.48), (8.00, 1.76, 2.84)), basalt, col, 0.025))
    parts.append(_p("SF_SouthVaultLow", mp.bm_frustum(2.94, 3.68, 4.05, 0.90, 2.85, 0.78, cx=0.0, cy=-19.48), mithril, col, 0.02))
    parts.append(_p("SF_SouthVaultCap", mp.bm_frustum(3.70, 4.30, 2.70, 0.72, 0.70, 0.56, cx=0.0, cy=-19.48), gold, col, 0.015))
    _add_belt_port_bay_y(parts, "SF_BeltIn1", (2.00, 24.60, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    _add_belt_port_bay_y(parts, "SF_BeltIn2", (-2.00, 24.60, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=False)
    _add_belt_port_bay_y(parts, "SF_BeltIn3", (-6.00, 21.00, 1.00), +1.0, stone, iron, brass, void, col, void_depth=0.56, is_output=False)
    _add_pipe_port_collar_y(parts, "SF_PipeIn1", (6.00, 20.90, 1.75), +1.0, copper, brass, iron, void, col, neck_len=0.96, is_output=False)
    parts.append(_p("SF_PipeIn1_WallRing", mp.bm_tube_ring((6.00, 20.11, 1.75), 0.62, 0.37, 0.12, 14, "Y"), gold, col, 0.0))

    _add_belt_port_bay_y(parts, "SF_BeltOut0", (-2.00, -21.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.58, is_output=True)
    _add_pipe_port_collar_y(parts, "SF_PipeOut1", (2.00, -21.60, 1.75), -1.0, copper, brass, iron, void, col, neck_len=1.32, is_output=True)
    parts.append(_p("SF_PipeOut1_WallRing", mp.bm_tube_ring((2.00, -20.42, 1.75), 0.62, 0.37, 0.12, 14, "Y"), gold, col, 0.0))

    pin_pts = mp.sample_cubic_bezier((6.00, 19.95, 1.75), (6.00, 18.20, 2.40), (5.60, 13.50, 4.20), (4.80, 8.80, 4.80), steps=5)
    parts.append(_p("SF_PipeInManifold", mp.bm_curved_pipe(pin_pts, 0.36, segs=10, collar_indices=[0, 5]), copper, col, 0.0))
    pout_pts = mp.sample_cubic_bezier((4.80, -8.20, 4.60), (3.80, -13.50, 3.40), (2.20, -18.50, 1.95), (2.00, -20.25, 1.75), steps=5)
    parts.append(_p("SF_PipeOutManifold", mp.bm_curved_pipe(pout_pts, 0.36, segs=10, collar_indices=[0, 5]), copper, col, 0.0))
    _add_clean_handwheel_valve(parts, "SF_ValveIn", (6.54, 20.42, 1.75), "+X", 0.32, brass, iron, col)
    _add_clean_handwheel_valve(parts, "SF_ValveOut", (2.54, -20.90, 1.75), "+X", 0.34, brass, iron, col)

    # 3. Twin Vaulted Gothic Obsidian & Mithril Cathedral Choirs (NO plain copper barn roofs!)
    for tag, cy, sign in (("North", 13.80, 1.0), ("South", -13.40, -1.0)):
        parts.append(_p(f"SF_NaveBody_{tag}", mp.bm_box((0.0, cy, 5.45), (11.50, 9.50, 5.50)), basalt, col, 0.025))
        parts.append(_p(f"SF_NaveCornice_{tag}", mp.bm_box((0.0, cy, 8.32), (12.10, 9.95, 0.24)), gold, col, 0.015))
        # Stepped Chased Mithril vaulted clerestory tier + crest (strict vertical gaps >= 4cm -> 0 Z-fighting)
        parts.append(_p(f"SF_NaveVaultA_{tag}", mp.bm_frustum(8.48, 9.95, 5.85, 4.85, 3.80, 4.60, cx=0.0, cy=cy), mithril, col, 0.025))
        parts.append(_p(f"SF_NaveVaultB_{tag}", mp.bm_frustum(10.02, 11.45, 3.70, 4.55, 0.90, 4.20, cx=0.0, cy=cy), basalt, col, 0.02))
        parts.append(_p(f"SF_NaveCrest_{tag}", mp.bm_box((0.0, cy, 11.68), (0.44, 8.90, 0.38)), gold, col, 0.015))
        parts.append(_p(f"SF_NaveCrestGem_{tag}", mp.bm_octa_crystal((0.0, cy + sign * 4.55, 11.45), 0.36, 0.95), aurora, col, 0.0, smooth=False))
        # 3 External Proud Sun-Gold Gothic Rib Arches wrapping each Choir wing cleanly proud
        for wy_off in (-3.20, 0.0, 3.20):
            parts.append(_p(f"SF_ChoirRibL_{tag}_{wy_off:+.0f}", mp.bm_beam((-5.92, cy + wy_off, 3.40), (-5.92, cy + wy_off, 8.30), 0.36, 0.42), mithril, col, 0.0))
            parts.append(_p(f"SF_ChoirRibR_{tag}_{wy_off:+.0f}", mp.bm_beam((+5.92, cy + wy_off, 3.40), (+5.92, cy + wy_off, 8.30), 0.36, 0.42), mithril, col, 0.0))
            parts.append(_p(f"SF_ChoirArchL_{tag}_{wy_off:+.0f}", mp.bm_beam((-5.92, cy + wy_off, 8.40), (-0.18, cy + wy_off, 11.82), 0.34, 0.28), gold, col, 0.0))
            parts.append(_p(f"SF_ChoirArchR_{tag}_{wy_off:+.0f}", mp.bm_beam((+5.92, cy + wy_off, 8.40), (+0.18, cy + wy_off, 11.82), 0.34, 0.28), gold, col, 0.0))
        # Outer gable Rose/Lancet portal on North/South outer wall
        g_y = cy + sign * 4.86
        parts.append(_p(f"SF_GableRoseFrame_{tag}", mp.bm_tube_ring((0.0, g_y, 6.20), 1.65, 1.25, 0.22, 16, "Y"), gold, col, 0.0))
        parts.append(_p(f"SF_GableRoseCore_{tag}", mp.bm_cylinder((0.0, g_y - sign * 0.04, 6.20), 1.22, 0.14, 16, "Y"), void_g, col))
        # Twin flanking corner bell spires on each choir wing
        for sx in (-6.35, 6.35):
            parts.append(_p(f"SF_Tower_{tag}_{sx:+.0f}", mp.bm_frustum(3.25, 12.20, 1.55, 1.55, 1.15, 1.15, cx=sx, cy=cy - sign * 2.20), basalt, col, 0.015))
            parts.append(_p(f"SF_TowerBelt_{tag}_{sx:+.0f}", mp.bm_box((sx, cy - sign * 2.20, 12.38), (2.52, 2.52, 0.28)), gold, col, 0.012))
            parts.append(_p(f"SF_TowerSpire_{tag}_{sx:+.0f}", mp.bm_frustum(12.56, 17.20, 1.20, 1.20, 0.16, 0.16, cx=sx, cy=cy - sign * 2.20), mithril, col, 0.0))
            parts.append(_p(f"SF_TowerGem_{tag}_{sx:+.0f}", mp.bm_octa_crystal((sx, cy - sign * 2.20, 17.95), 0.38, 1.15), star, col, 0.0, smooth=False))
        # Illuminated lancet clerestory windows cleanly recessed inside stone surrounds
        for wx, fa, ox in ((-5.82, "-X", -0.14), (5.82, "+X", 0.14)):
            for wy_off in (-1.65, 1.65):
                parts.append(_p(f"SF_WinArch_{tag}_{wx:+.0f}_{wy_off:+.0f}", mp.bm_arched_alcove_frame((wx + ox, cy + wy_off, 5.70), 1.75, 2.85, 0.34, 0.24, fa, 6), gold, col, 0.0))
                parts.append(_p(f"SF_WinGlow_{tag}_{wx:+.0f}_{wy_off:+.0f}", mp.bm_box((wx + ox * 0.45, cy + wy_off, 5.65), (0.12, 1.38, 2.20)), aurora, col, 0.0, smooth=False))

    # 4. Central 8-Ribbed Celestial Observatory Dome Cage (leaving R<5.5m around Z=10.5m open for NebulaCore + Rings!)
    parts.append(_p("SF_SanctumWell", mp.bm_tube_ring((0.0, 0.0, 4.18), 5.75, 3.85, 0.68, 20, "Z"), gold, col, 0.0))
    parts.append(_p("SF_SanctumVoid", mp.bm_cylinder((0.0, 0.0, 3.92), 3.75, 0.18, 16, "Z"), void_g, col, 0.0))
    for k in range(4):
        sx = -7.75 if k in (1, 2) else 7.75
        sy = -6.95 if k in (0, 1) else 6.95
        parts.append(_p(f"SF_GrandPier_{k}", mp.bm_frustum(3.85, 11.40, 1.65, 1.65, 1.15, 1.15, cx=sx, cy=sy), mithril, col, 0.015))
        parts.append(_p(f"SF_GrandCollar_{k}", mp.bm_box((sx, sy, 11.58), (2.45, 2.45, 0.30)), gold, col, 0.012))
        # Curved 2-segment Gothic Fly-Arch sweeping upward into CanopyHalo (0 coplanar interfaces)
        parts.append(_p(f"SF_GrandFlyLo_{k}", mp.bm_beam((sx, sy, 11.76), (sx * 0.78, sy * 0.78, 15.65), 0.74, 0.74), mithril, col, 0.0))
        parts.append(_p(f"SF_GrandFlyHi_{k}", mp.bm_beam((sx * 0.78, sy * 0.78, 15.65), (sx * 0.48, sy * 0.48, 18.05), 0.64, 0.64), gold, col, 0.0))
        parts.append(_p(f"SF_PierGlass_{k}", mp.bm_open_cylinder((sx, sy, 8.00), 0.78, 2.50, 14, "Z"), glass, col, 0.0, recalc_normals=False))
        parts.append(_p(f"SF_PierCore_{k}", mp.bm_octa_crystal((sx, sy, 8.00), 0.44, 1.85), void_g, col, 0.0, smooth=False))
        parts.append(_p(f"SF_PierPin_{k}", mp.bm_octa_crystal((sx * 0.82, sy * 0.82, 16.55), 0.36, 1.05), star, col, 0.0, smooth=False))
    parts.append(_p("SF_CanopyHalo", mp.bm_tube_ring((0.0, 0.0, 18.25), 5.35, 4.15, 0.62, 24, "Z"), gold, col, 0.02))
    parts.append(_p("SF_CanopyLantern", mp.bm_cylinder((0.0, 0.0, 19.35), 2.35, 1.55, 12, "Z", radius2=0.82), basalt, col, 0.02))
    parts.append(_p("SF_CanopyStar", mp.bm_octa_crystal((0.0, 0.0, 20.85), 0.68, 2.05), star, col, 0.0, smooth=False))

    # 5. Verified Power (+8.5754,+20.2969,4.7923), Indicator (-6.2484,+17.1800,4.8617), Ladder (+8.6988,+19.0162,2.1411)
    parts.append(_p("SF_PowerPier", mp.bm_frustum(0.04, 2.60, 0.82, 0.82, 0.58, 0.58, cx=8.5754, cy=20.2969), stone, col, 0.02))
    _add_gilded_power_spire(parts, "SF_Power", (8.5754, 20.2969, 4.7923), 2.55, (6.80, 18.60, 2.85), mithril, gold, star, col)
    parts.append(_p("SF_IndPier", mp.bm_frustum(0.04, 4.75, 0.55, 0.55, 0.36, 0.36, cx=-6.2484, cy=17.1800), stone, col, 0.015))
    parts.append(_p("SF_IndPad", mp.bm_cylinder((-6.2484, 17.1800, 4.79), 0.32, 0.16, 10, "Z"), gold, col, 0.0))
    parts.append(_p("SF_IndBrace", mp.bm_beam((-6.2484, 17.1800, 4.72), (-5.40, 16.00, 3.80), 0.22, 0.22), iron, col, 0.01))
    t5_mach._add_ladder_run(parts, "SF_Ladder", (8.6988, 19.0162, 0.20), 4.30, "+X", iron, col)

    sockets = [(f"foot_{i:02d}", coord) for i, coord in enumerate(foot_coords, start=1)]
    ucx_boxes = [
        ("UCX_SM_FF_ArcaneSingularityForge_01", (0.0, 0.4, 1.91), (19.2, 18.4, 3.82)),
        ("UCX_SM_FF_ArcaneSingularityForge_NorthDeck", (0.0, 14.4, 1.59), (15.1, 11.3, 3.18)),
        ("UCX_SM_FF_ArcaneSingularityForge_NorthGateExt", (0.0, 22.35, 1.60), (7.90, 4.70, 3.10)),
        ("UCX_SM_FF_ArcaneSingularityForge_In3Bay", (-6.00, 20.55, 1.40), (2.76, 1.10, 2.70)),
        ("UCX_SM_FF_ArcaneSingularityForge_PipeIn1Bay", (6.00, 20.45, 1.75), (1.80, 1.10, 1.80)),
        ("UCX_SM_FF_ArcaneSingularityForge_SouthDeck", (0.0, -13.8, 1.59), (14.7, 11.3, 3.18)),
        ("UCX_SM_FF_ArcaneSingularityForge_SouthGateExt", (0.0, -20.20, 1.48), (8.00, 2.60, 2.84)),
        ("UCX_SM_FF_ArcaneSingularityForge_02", (0.0, 13.8, 7.6), (13.6, 11.4, 7.4)),
        ("UCX_SM_FF_ArcaneSingularityForge_03", (0.0, -13.4, 7.6), (13.6, 11.4, 7.4)),
        ("UCX_SM_FF_ArcaneSingularityForge_04", (0.0, 0.0, 11.8), (14.4, 14.4, 15.6)),
    ]
    _check_budget("SM_FF_ArcaneSingularityForge", parts, limit=12000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_ArcaneSingularityForge",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((38.0, -44.0, 28.0)),
        target=Vector((0.0, 1.0, 7.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_ArcaneSingularityForge.blend",
        fbx_out=EXPORT_DIR / "SM_FF_ArcaneSingularityForge.fbx",
        icon_256=None if skip_icons else (ICON_DIR / "T_Icon_ArcaneSingularityForge_256.png"),
        icon_512=None if skip_icons else (ICON_DIR / "T_Icon_ArcaneSingularityForge_512.png"),
        cam_lens=38.0,
        texels_per_meter=0.20,
        sockets=sockets,
        qa_out=QA_DIR / "QA_SM_FF_ArcaneSingularityForge.png",
    )


def build_singularity_forge_nebula_core() -> None:
    """Captured swirling cosmic nebula core inside single-walled clear crystal sphere (origin=(0,0,0))."""
    col, m = _setup_scene()
    void_g, star, aurora, glass = (
        m["MI_FF_VoidAbyssGlow"], m["MI_FF_CelestialStarlightGlow"],
        m["MI_FF_AuroraTealGlow"], m["M_FF_ClearCisternGlass"],
    )
    parts = [
        _p("SFN_BlazingHeart", mp.bm_octa_crystal((0.0, 0.0, 0.0), 1.35, 2.75), star, col, 0.0, smooth=False),
        _p("SFN_VoidHelixA", mp.bm_coil_spring((0.0, 0.0, -1.55), 2.15, 0.22, 3.10, turns=2.5, steps_per_turn=14, wire_sides=6, axis="Z"), void_g, col, 0.0),
        _p("SFN_AuroraHelixB", mp.bm_coil_spring((0.0, 0.0, -1.35), 1.75, 0.18, 2.70, turns=-2.5, steps_per_turn=14, wire_sides=6, axis="Z"), aurora, col, 0.0),
        _p("SFN_GlassShell", mp.bm_open_cylinder((0.0, 0.0, 0.0), 2.85, 4.40, 20, "Z"), glass, col, 0.0, recalc_normals=False),
    ]
    for k in range(6):
        th = math.radians(k * 60.0)
        parts.append(_p(f"SFN_NebulaShard_{k}", mp.bm_octa_crystal((2.35 * math.cos(th), 2.35 * math.sin(th), 0.45 * math.sin(k * 2.1)), 0.34, 0.85), aurora if k % 2 else void_g, col, 0.0, smooth=False))
    _check_budget("SM_FF_SingularityForge_NebulaCore", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SingularityForge_NebulaCore",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=star,
        cam_loc=Vector((7.5, -8.2, 5.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_SingularityForge_NebulaCore.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SingularityForge_NebulaCore.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_SingularityForge_NebulaCore.png",
    )


def build_singularity_forge_rings() -> None:
    """3-Axis Sun-Gold & Mithril rune containment armillary gyroscope orbiting the NebulaCore (origin=(0,0,0))."""
    col, m = _setup_scene()
    gold, mithril, star, void_g = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"], m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"],
    )
    parts = [
        _p("SFR_Outer", _bm_tilted_ring((0.0, 0.0, 0.0), 4.75, 4.30, 0.38, (18.0, 24.0, 0.0), 32), gold, col, 0.0),
        _p("SFR_Mid", _bm_tilted_ring((0.0, 0.0, 0.0), 4.10, 3.72, 0.32, (-36.0, 16.0, 48.0), 28), mithril, col, 0.0),
        _p("SFR_Inner", _bm_tilted_ring((0.0, 0.0, 0.0), 3.48, 3.16, 0.26, (52.0, -34.0, 82.0), 26), gold, col, 0.0),
    ]
    rot_m = Euler((math.radians(18.0), math.radians(24.0), 0.0), "XYZ").to_matrix()
    for k in range(8):
        th = math.radians(k * 45.0)
        p_out = rot_m @ Vector((4.88 * math.cos(th), 4.88 * math.sin(th), 0.0))
        parts.append(_p(f"SFR_Beacon_{k}", mp.bm_octa_crystal((p_out.x, p_out.y, p_out.z), 0.32, 0.78), star if k % 2 == 0 else void_g, col, 0.0, smooth=False))
    _check_budget("SM_FF_SingularityForge_Rings", parts, limit=4000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SingularityForge_Rings",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=gold,
        cam_loc=Vector((10.5, -11.5, 7.2)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_SingularityForge_Rings.blend",
        fbx_out=EXPORT_DIR / "SM_FF_SingularityForge_Rings.fbx",
        cam_lens=44.0,
        texels_per_meter=0.35,
        qa_out=QA_DIR / "QA_SM_FF_SingularityForge_Rings.png",
    )


# ---------------------------------------------------------------------------
# 3. Main & Satellite Astral Gates (Build_Portal_C / Build_PortalSatellite_C) + Halo
# ---------------------------------------------------------------------------

def _build_astral_gate_arch(is_main: bool) -> None:
    """
    Monumental Gothic Runestone & Sun-Gold Astral Waygate (Build_Portal_C / Build_PortalSatellite_C):
      - Matches exact vanilla PortalCollisionBox (X=1.174+-0.16, Y in [-0.96,+0.96], Z in [2.04, 5.72])
        and Niagara Portal vortex (loc=(1.25, 0, 3.95), ~1.96m wide x 3.60m tall).
      - Grand walkable ceremonial staircase climbs smoothly from X=+4.35m (Z=0.00) up to raised
        sanctuary dais at X=+1.75m (Z=2.12m, gentle 39.2deg slope -> zero snagging).
      - Carved inner stone jambs (|Y|=0.92m) and stepped tympanum header (Z=5.64m) seal flush around
        all 4 edges of the glowing portal vortex, backed by a matte-black M_FF_PortVoid alcove and
        solid rear basalt sanctuary monolith (eliminating floating portal gaps and rear power bars).
      - Exports all 11 exact SM_Portal_{A,B}_01 sockets for lightning & PortalEntrance.
    """
    mesh_name = "SM_FF_MainAstralGate" if is_main else "SM_FF_SatelliteAstralGate"
    icon_name = "T_Icon_MainAstralGate" if is_main else "T_Icon_SatelliteAstralGate"

    col, m = _setup_scene()
    basalt, stone, iron, mithril, gold, brass, star, void_g, aurora, glass, void = (
        m["M_FF_DarkBasalt"], m["M_FF_DressedStone"], m["M_FF_WroughtIron"], m["M_FF_MithrilSteel"],
        m["M_FF_SunGold"], m["M_FF_Brass"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_VoidAbyssGlow"], m["MI_FF_AuroraTealGlow"],
        m["M_FF_ClearCisternGlass"], m["M_FF_PortVoid"],
    )
    parts: list[bpy.types.Object] = []

    arch_h = 9.05 if is_main else 8.15

    # 1. Grounded Foundation Apron & Raised Sanctuary Dais (Z=0.00..2.12m)
    parts.append(_p("AG_BaseApron", mp.bm_box((1.10, 0.0, -0.06), (6.50, 7.80, 0.20)), basalt, col, 0.02))
    parts.append(_p("AG_DaisCore", mp.bm_box((0.92, 0.0, 1.06), (1.78, 5.90, 2.12)), basalt, col, 0.02))
    parts.append(_p("AG_DaisTopDeck", mp.bm_box((0.96, 0.0, 2.04), (1.88, 5.70, 0.16)), stone, col, 0.015))
    parts.append(_p("AG_ThresholdGold", mp.bm_box((1.48, 0.0, 2.14), (0.34, 2.20, 0.05)), gold, col, 0.008))
    parts.append(_p("AG_ThresholdGlow", mp.bm_box((1.48, 0.0, 2.175), (0.14, 1.96, 0.03)), aurora, col, 0.0, smooth=False))

    # 2. Grand Ceremonial Front Staircase (X=+4.35 -> +1.75m, Z=0.00 -> 2.12m, 8 crisp dressed-stone steps)
    n_steps = 8
    step_run = 2.60 / float(n_steps)
    step_rise = 2.12 / float(n_steps)
    stairs_stone_bm = bmesh.new()
    stairs_gold_bm = bmesh.new()
    for si in range(n_steps):
        sx_front = 4.35 - si * step_run
        sz_top = (si + 1) * step_rise
        s_depth = sx_front - 1.72
        s_cx = 0.5 * (sx_front + 1.72)
        mp._append_bm(stairs_stone_bm, mp.bm_box((s_cx, 0.0, sz_top - 0.5 * step_rise), (s_depth, 3.24, step_rise)))
        mp._append_bm(stairs_gold_bm, mp.bm_box((sx_front - 0.03, 0.0, sz_top - 0.025), (0.08, 3.16, 0.05)))
    bmesh.ops.recalc_face_normals(stairs_stone_bm, faces=stairs_stone_bm.faces)
    bmesh.ops.recalc_face_normals(stairs_gold_bm, faces=stairs_gold_bm.faces)
    parts.append(_p("AG_StairsStone", stairs_stone_bm, stone, col, 0.012))
    parts.append(_p("AG_StairsGoldNosings", stairs_gold_bm, gold, col, 0.0))

    # Flanking Stepped Stair Balustrades & Front Wayfinder Lanterns (end cleanly at X=1.96m so spinning halo at X=1.71m clears 100%!)
    for sy in (-1.0, 1.0):
        by = sy * 1.92
        parts.append(_p(f"AG_StairRail_{sy:+.0f}", mp.bm_beam((4.30, by, 0.52), (1.96, by, 2.48), 0.50, 0.58), basalt, col, 0.018))
        parts.append(_p(f"AG_StairCap_{sy:+.0f}", mp.bm_beam((4.34, by, 0.84), (1.94, by, 2.80), 0.58, 0.14), brass, col, 0.012))
        parts.append(_p(f"AG_StairPost_{sy:+.0f}", mp.bm_box((4.18, by, 0.62), (0.68, 0.68, 1.24)), basalt, col, 0.018))
        parts.append(_p(f"AG_StairPostCap_{sy:+.0f}", mp.bm_box((4.18, by, 1.28), (0.76, 0.76, 0.14)), gold, col, 0.01))
        parts.append(_p(f"AG_StairPostGem_{sy:+.0f}", mp.bm_octa_crystal((4.18, by, 1.66), 0.20, 0.54), aurora, col, 0.0, smooth=False))

    # 3. Tightly Framed Gothic Portal Jambs (|Y|=0.92..2.45m, front face X<=1.62m behind spinning halo at X=1.71m!)
    # Seals flush around the 1.96m x 3.60m Niagara portal vortex at (1.25, 0, 3.95) with ZERO air gaps!
    for sy in (-1.0, 1.0):
        # Inner stone jambs (inner face cleanly at |Y| = 0.92m, front face at X = 1.60m)
        parts.append(_p(f"AG_JambWall_{sy:+.0f}", mp.bm_box((1.04, sy * 1.92, 4.92), (1.12, 2.00, 5.60)), stone, col, 0.02))
        parts.append(_p(f"AG_JambTrimGold_{sy:+.0f}", mp.bm_box((1.50, sy * 0.96, 3.92), (0.24, 0.18, 3.64)), gold, col, 0.012))
        parts.append(_p(f"AG_JambMithril_{sy:+.0f}", mp.bm_box((1.54, sy * 1.18, 3.92), (0.16, 0.24, 3.74)), mithril, col, 0.012))
        parts.append(_p(f"AG_JambRune_{sy:+.0f}", mp.bm_box((1.62, sy * 1.48, 3.92), (0.06, 0.14, 3.30)), star, col, 0.0, smooth=False))
        parts.append(_p(f"AG_JambCorbel_{sy:+.0f}", mp.bm_box((1.38, sy * 1.02, 5.68), (0.50, 0.42, 0.34)), brass, col, 0.012))

    # Portal Lintel & Solid Gothic Tympanum Spandrel (bottom at Z=5.64m sealing portal top!)
    parts.append(_p("AG_PortalLintelGold", mp.bm_box((1.50, 0.0, 5.70), (0.26, 2.26, 0.22)), gold, col, 0.012))
    parts.append(_p("AG_PortalLintelBeam", mp.bm_box((1.04, 0.0, 6.08), (1.20, 5.80, 0.72)), basalt, col, 0.02))
    parts.append(_p("AG_TympanumLower", mp.bm_box((1.04, 0.0, 7.12), (1.10, 5.20, 1.46)), stone, col, 0.02))
    parts.append(_p("AG_TympanumUpper", mp.bm_frustum(7.80, arch_h + 1.45, 0.54, 2.45, 0.50, 0.35, cx=1.04, cy=0.0), stone, col, 0.02))
    parts.append(_p("AG_TympanumCrestRing", mp.bm_tube_ring((1.62, 0.0, 7.15), 0.86, 0.64, 0.14, 16, "X"), gold, col, 0.0))
    parts.append(_p("AG_TympanumCrestGem", mp.bm_octa_crystal((1.66, 0.0, 7.15), 0.36, 0.92), void_g, col, 0.0, smooth=False))

    # Recessed Matte-Black Dimensional Alcove Backdrop (X=+0.56m, 69cm behind portal vortex)
    parts.append(_p("AG_PortalBackVoid", mp.bm_box((0.56, 0.0, 3.92), (0.10, 2.16, 3.68)), void, col, 0.0, smooth=False))

    # 4. Outer Monumental Twin Obsidian-Basalt & Mithril Gothic Piers + Swept Pointed Arch
    for sy in (-1.0, 1.0):
        py = sy * 3.35
        parts.append(_p(f"AG_PierPlinth_{sy:+.0f}", mp.bm_frustum(0.0, 1.32, 2.05, 1.05, 1.75, 0.88, cx=1.15, cy=py), basalt, col, 0.025))
        parts.append(_p(f"AG_PierShaft_{sy:+.0f}", mp.bm_box((1.15, py, 4.50), (2.75, 1.28, 6.20)), basalt, col, 0.025))
        parts.append(_p(f"AG_PierFrontRib_{sy:+.0f}", mp.bm_box((2.58, py, 4.50), (0.22, 0.56, 5.95)), mithril, col, 0.015))
        parts.append(_p(f"AG_PierFrontGem_{sy:+.0f}", mp.bm_octa_crystal((2.74, py, 7.15), 0.18, 0.48), void_g, col, 0.0, smooth=False))
        parts.append(_p(f"AG_PierCap_{sy:+.0f}", mp.bm_box((1.15, py, 7.82), (3.15, 1.62, 0.42)), gold, col, 0.02))
        parts.append(_p(f"AG_OutSpire_{sy:+.0f}", mp.bm_frustum(1.36, 6.45, 0.68, 0.68, 0.20, 0.20, cx=1.15, cy=sy * 4.22), mithril, col, 0.015))
        parts.append(_p(f"AG_OutGem_{sy:+.0f}", mp.bm_octa_crystal((1.15, sy * 4.22, 7.05), 0.28, 0.85), void_g, col, 0.0, smooth=False))

        # Continuous lofted Swept Pointed Gothic Arch per side
        n_aseg = 8
        arc_pts: list[tuple[float, float, float]] = []
        m_pts: list[tuple[float, float, float]] = []
        g_pts: list[tuple[float, float, float]] = []
        w_ribs: list[float] = []
        w_molds: list[float] = []
        w_trims: list[float] = []
        for si in range(n_aseg + 1):
            t = si / float(n_aseg)
            ay = sy * (0.08 + 3.27 * (1.0 - t) ** 1.15)
            az = 7.95 + (arch_h + 2.02 - 7.95) * math.sin(t * math.pi * 0.5)
            w_r = 2.24 - t * 0.42
            arc_pts.append((1.15, ay, az))
            m_pts.append((1.15, ay * 0.96, az + 0.30))
            g_pts.append((1.15, ay * 0.88, az - 0.36))
            w_ribs.append(w_r)
            w_molds.append(w_r + 0.24)
            w_trims.append(w_r + 0.34)
        parts.append(_p(f"AG_GothicVoussoir_{sy:+.0f}", _bm_loft_rect_path(arc_pts, w_ribs, 0.82, side_vec=(1.0, 0.0, 0.0)), basalt, col, 0.02))
        parts.append(_p(f"AG_GothicMolding_{sy:+.0f}", _bm_loft_rect_path(m_pts, w_molds, 0.24, side_vec=(1.0, 0.0, 0.0)), mithril, col, 0.015))
        parts.append(_p(f"AG_GothicGoldTrim_{sy:+.0f}", _bm_loft_rect_path(g_pts, w_trims, 0.16, side_vec=(1.0, 0.0, 0.0)), gold, col, 0.010))

    # Apex Pointed Keystone Pinnacle Spire
    parts.append(_p("AG_KeystoneCollar", mp.bm_frustum(arch_h + 1.55, arch_h + 2.68, 1.34, 0.92, 0.70, 0.50, cx=1.15, cy=0.0), gold, col, 0.02))
    parts.append(_p("AG_KeystoneSpire", mp.bm_frustum(arch_h + 2.60, arch_h + 4.35, 0.62, 0.62, 0.14, 0.14, cx=1.15, cy=0.0), mithril, col, 0.015))
    parts.append(_p("AG_KeystoneStar", mp.bm_octa_crystal((1.15, 0.0, arch_h + 4.85), 0.34, 0.95), star, col, 0.0, smooth=False))

    # 5. Sculpted Sun-Gold & Crystal Arcane Lightning Horns matching ALL 10 Lightning sockets
    horn_coords = [
        (0.75, -2.20 if is_main else -2.00, 5.00),
        (0.75, +2.00, 5.00),
        (1.00, +2.00, 8.45 if is_main else 7.45),
        (1.00, -2.00, 8.45 if is_main else 7.45),
        (1.65, 0.00, 8.45 if is_main else 7.45),
    ]
    for idx, (hx, hy, hz) in enumerate(horn_coords):
        anchor_y = max(-3.10, min(3.10, hy * 1.25))
        anchor_z = min(hz, 7.90) if abs(hy) > 1.0 else min(hz + 0.50, arch_h + 0.90)
        parts.append(_p(f"AG_HornArm_{idx}", mp.bm_beam((1.15, anchor_y, anchor_z), (hx, hy, hz), 0.20, 0.20), gold, col, 0.01))
        parts.append(_p(f"AG_HornGem_{idx}", mp.bm_octa_crystal((hx, hy, hz), 0.18, 0.42), aurora, col, 0.0, smooth=False))

    # 6. Rear Sanctuary Monolith / Main Fuel Chamber (-X side) + Power Mast (-1.57, 0, 9.83 / 8.2827)
    # Cleanly grounded behind the solid tympanum (X <= +0.52m) — ZERO hanging bars inside the arch!
    if is_main:
        parts.append(_p("AG_FuelChamber", mp.bm_box((-1.15, 0.0, 2.85), (3.30, 3.80, 5.70)), basalt, col, 0.025))
        parts.append(_p("AG_FuelCornice", mp.bm_box((-1.15, 0.0, 5.78), (3.52, 4.02, 0.22)), gold, col, 0.015))
        parts.append(_p("AG_FuelRoof", mp.bm_frustum(5.90, 7.15, 1.55, 1.85, 0.55, 1.45, cx=-1.45, cy=0.0), mithril, col, 0.02))
        parts.append(_p("AG_FuelGlass", mp.bm_open_cylinder((-1.57, 0.0, 7.95), 0.68, 1.55, 14, "Z"), glass, col, 0.0, recalc_normals=False))
        parts.append(_p("AG_FuelOrb", mp.bm_octa_crystal((-1.57, 0.0, 7.95), 0.40, 1.15), void_g, col, 0.0, smooth=False))
        parts.append(_p("AG_FuelSpine", mp.bm_beam((-1.57, 0.0, 8.75), (0.55, 0.0, 8.75), 0.46, 0.44), gold, col, 0.015))
        _add_belt_port_bay_x(parts, "AG_BeltFuelIn", (-3.00, 0.00, 1.00), -1.0, stone, iron, brass, void, col, void_depth=0.26, is_output=False)
        _add_gilded_power_spire(parts, "AG_Power", (-1.57, 0.00, 9.83), 8.65, (0.45, 0.0, 9.10), mithril, gold, star, col)
    else:
        parts.append(_p("AG_SatBackVault", mp.bm_box((-0.62, 0.0, 3.10), (2.28, 3.60, 6.20)), basalt, col, 0.025))
        parts.append(_p("AG_SatBackCornice", mp.bm_box((-0.62, 0.0, 6.26), (2.48, 3.82, 0.22)), gold, col, 0.015))
        parts.append(_p("AG_SatBackRoof", mp.bm_frustum(6.38, 7.55, 1.18, 1.82, 0.42, 1.18, cx=-0.72, cy=0.0), mithril, col, 0.02))
        parts.append(_p("AG_SatBackButtress", mp.bm_beam((-1.57, 0.0, 6.25), (-1.57, 0.0, 7.65), 0.56, 0.56), basalt, col, 0.015))
        _add_gilded_power_spire(parts, "AG_Power", (-1.57, 0.00, 8.2827), 7.45, (0.45, 0.0, 7.55), mithril, gold, star, col)

    # All 11 exact sockets (Blender coords converted from UE5 cm: (+ux/100, -uy/100, +uz/100))
    sockets = [
        ("PortalEntrance", (1.276 if is_main else 1.00, 0.00, 4.00)),
        ("LightningStartLocSocket", (1.45, 0.00, 5.80)),
        ("LightningEndLocSocket", (1.65, 0.00, 8.45 if is_main else 7.45)),
        ("LightningStartLocSocketL", (1.10, 1.05, 4.00)),
        ("LightningEndLocSocketL", (0.75, 2.20 if is_main else 2.00, 5.00)),
        ("LightningStartLocSocketR", (1.10, -1.05, 4.00)),
        ("LightningEndLocSocketR", (0.75, -2.00, 5.00)),
        ("LightningStartLocSocketA", (0.50, -1.05, 6.00)),
        ("LightningEndLocSocketA", (1.00, -2.00, 8.45 if is_main else 7.45)),
        ("LightningStartLocSocketB", (0.50, 1.05, 6.00)),
        ("LightningEndLocSocketB", (1.00, 2.00, 8.45 if is_main else 7.45)),
    ]

    # Split UCX hulls: smooth walkable front ramp + raised dais + open 1.84m x 3.55m portal doorway!
    ucx_boxes = [
        (f"UCX_{mesh_name}_Dais", (0.96, 0.0, 1.06), (1.84, 5.60, 2.12)),
        (f"UCX_{mesh_name}_PierL", (1.15, -2.55, 4.40), (2.80, 3.10, 8.60)),
        (f"UCX_{mesh_name}_PierR", (1.15, +2.55, 4.40), (2.80, 3.10, 8.60)),
        (f"UCX_{mesh_name}_Crown", (1.15, 0.0, 7.65), (2.40, 5.80, 4.00)),
        (f"UCX_{mesh_name}_Rear", (-0.85 if not is_main else -1.25, 0.0, 3.15), (2.60 if not is_main else 3.40, 3.80, 6.30)),
    ]
    # Add true sloped walkable ramp hull for the front stairs (39.2deg pitch from X=4.35,Z=0 to X=1.75,Z=2.12)
    ramp_bm = bmesh.new()
    v0 = ramp_bm.verts.new((4.35, -1.62, 0.00))
    v1 = ramp_bm.verts.new((4.35, +1.62, 0.00))
    v2 = ramp_bm.verts.new((1.75, +1.62, 0.00))
    v3 = ramp_bm.verts.new((1.75, -1.62, 0.00))
    v4 = ramp_bm.verts.new((1.75, +1.62, 2.12))
    v5 = ramp_bm.verts.new((1.75, -1.62, 2.12))
    ramp_bm.faces.new((v0, v3, v2, v1))
    ramp_bm.faces.new((v0, v1, v4, v5))
    ramp_bm.faces.new((v3, v5, v4, v2))
    ramp_bm.faces.new((v0, v5, v3))
    ramp_bm.faces.new((v1, v2, v4))
    bmesh.ops.recalc_face_normals(ramp_bm, faces=ramp_bm.faces)

    _check_budget(mesh_name, parts, limit=12000 if is_main else 10000)
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((15.5, -14.5, 9.5)),
        target=Vector((0.8, 0.0, 4.8)),
        lights=MACHINE_LIGHTS,
        blend_out=BLEND_MACH_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=ICON_DIR / f"{icon_name}_256.png",
        icon_512=ICON_DIR / f"{icon_name}_512.png",
        cam_lens=40.0,
        texels_per_meter=0.30,
        sockets=sockets,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
        ucx_bmeshes=[(f"UCX_{mesh_name}_StairRamp", ramp_bm)],
    )


def build_astral_gate_halo() -> None:
    """
    Spinning YZ-plane Sun-Gold Stargate rune halo tightly hugging the 1.84m x 3.56m portal doorway
    (mounted at Actor (1.25, 0, 3.95), offset X=+0.52m proud of doorway stonework at X=1.68m).
    r_inner=1.96m, r_outer=2.24m -> matches doorway corner radius 2.00m and tucks cleanly into the Z=2.12m dais!
    """
    col, m = _setup_scene()
    gold, mithril, star, aurora, void_g = (
        m["M_FF_SunGold"], m["M_FF_MithrilSteel"],
        m["MI_FF_CelestialStarlightGlow"], m["MI_FF_AuroraTealGlow"], m["MI_FF_VoidAbyssGlow"],
    )
    hx = 0.48
    parts = [
        _p("AGH_OuterRing", mp.bm_tube_ring((hx, 0.0, 0.0), 2.24, 2.08, 0.12, 36, "X"), gold, col, 0.008),
        _p("AGH_InnerRing", mp.bm_tube_ring((hx, 0.0, 0.0), 2.04, 1.94, 0.08, 32, "X"), mithril, col, 0.006),
    ]
    for k in range(8):
        th = math.radians(k * 45.0)
        py, pz = 2.15 * math.cos(th), 2.15 * math.sin(th)
        gmat = star if k % 2 == 0 else (aurora if k % 4 == 1 else void_g)
        parts.append(_p(f"AGH_RuneSpoke_{k}", mp.bm_beam((hx, 1.96 * math.cos(th), 1.96 * math.sin(th)), (hx, 2.28 * math.cos(th), 2.28 * math.sin(th)), 0.06, 0.09), gold, col, 0.006))
        parts.append(_p(f"AGH_Prism_{k}", mp.bm_octa_crystal((hx + 0.03, py * 1.07, pz * 1.07), 0.13, 0.34), gmat, col, 0.0, smooth=False))
    _check_budget("SM_FF_AstralGate_Halo", parts, limit=3000)
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_AstralGate_Halo",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=gold,
        cam_loc=Vector((6.8, -5.8, 3.2)),
        target=Vector((0.52, 0.0, 0.0)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_MACH_DIR / "SM_FF_AstralGate_Halo.blend",
        fbx_out=EXPORT_DIR / "SM_FF_AstralGate_Halo.fbx",
        cam_lens=44.0,
        texels_per_meter=0.40,
        qa_out=QA_DIR / "QA_SM_FF_AstralGate_Halo.png",
    )


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_MACH_DIR.mkdir(parents=True, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only_portals = "--only-portals" in argv
    only_fixes = "--only-fixes" in argv
    only_altar_forge = "--only-altar-forge" in argv
    only_singularity_forge = "--only-singularity-forge" in argv
    skip_icons = "--skip-icons" in argv

    if only_singularity_forge:
        build_arcane_singularity_forge(skip_icons=skip_icons)
        return 0

    if only_altar_forge:
        build_celestial_altar(skip_icons=skip_icons)
        build_arcane_singularity_forge(skip_icons=skip_icons)
        return 0

    if only_fixes:
        build_arcane_singularity_forge(skip_icons=skip_icons)
        _build_astral_gate_arch(is_main=True)
        _build_astral_gate_arch(is_main=False)
        return 0

    if not only_portals:
        build_celestial_altar_vfx_proxy()
        build_celestial_altar()
        build_celestial_altar_astrolabe()
        build_arcane_singularity_forge()
        build_singularity_forge_nebula_core()
        build_singularity_forge_rings()
    _build_astral_gate_arch(is_main=True)
    _build_astral_gate_arch(is_main=False)
    build_astral_gate_halo()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
