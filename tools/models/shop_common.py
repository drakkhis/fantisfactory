#!/usr/bin/env python3
"""
Shared modeling, material, camera, budget-check, and composite-icon helpers
for the FantisFactory Awesome Shop Overhaul (Waves S1-S6).

All outputs live under:
  - assets/blender/shop/<wave>/
  - assets/exports/shop/meshes/
  - assets/exports/shop/icons/
  - assets/exports/shop/qa/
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
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes" / "shop"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((7.5, -7.5, 9.5)), 2400.0, 5.5),
    ("Studio_Fill_Light", Vector((-7.5, -5.5, 5.5)), 1100.0, 6.5),
    ("Studio_Rim_Light", Vector((-5.5, 8.5, 7.5)), 1350.0, 5.0),
]


def wave_blend_dir(wave: str) -> Path:
    return REPO_ROOT / "assets" / "blender" / "shop" / wave


def part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.008,
    smooth: bool = True,
    sharp_angle_deg: float = 42.0,
) -> bpy.types.Object:
    """Create a beveled, angle-smoothed mesh part in col using single-segment bevels."""
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_angle_deg,
    )


def ensure_shop_materials() -> dict[str, bpy.types.Material]:
    """Load all existing cooked FantisFactory materials (including Tier 9 emissives) plus local glass preview."""
    mats = mp.ensure_t9_materials()
    glass_mat = bpy.data.materials.get("MI_FF_PneumaticTube_Glass")
    if glass_mat is None:
        glass_mat = bpy.data.materials.new("MI_FF_PneumaticTube_Glass")
        glass_mat.use_nodes = True
        nt = glass_mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.38, 0.74, 0.88, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Transmission Weight"].default_value = 0.72
        bsdf.inputs["Alpha"].default_value = 0.44
        bsdf.inputs["IOR"].default_value = 1.45
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["MI_FF_PneumaticTube_Glass"] = glass_mat

    arch_glass = bpy.data.materials.get("MI_GlassBuilding")
    if arch_glass is None:
        arch_glass = bpy.data.materials.new("MI_GlassBuilding")
        arch_glass.use_nodes = True
        nt = arch_glass.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.62, 0.78, 0.88, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.78
        bsdf.inputs["Alpha"].default_value = 0.34
        bsdf.inputs["IOR"].default_value = 1.45
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.72, 0.86, 0.96, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.05
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["MI_GlassBuilding"] = arch_glass

    timber_wall_dir = REPO_ROOT / "assets" / "textures" / "custom" / "timber_wall"
    if (timber_wall_dir / "T_FF_TimberWall_BaseColor.png").exists():
        mats["M_FF_TimberWall"] = bpy.data.materials.get("M_FF_TimberWall") or toolkit._build_pbr_material_from_paths(
            "M_FF_TimberWall",
            timber_wall_dir / "T_FF_TimberWall_BaseColor.png",
            timber_wall_dir / "T_FF_TimberWall_NormalDX.png",
            timber_wall_dir / "T_FF_TimberWall_ORM.png",
        )
    return mats


def bm_wedge_prism(
    corners_xz: list[tuple[float, float]],
    y_min: float,
    y_max: float,
) -> bmesh.types.BMesh:
    """Extrude a 2D convex polygon in XZ along Y in [y_min, y_max] with valid outward normals."""
    bm = bmesh.new()
    v_lo = [bm.verts.new((x, y_min, z)) for x, z in corners_xz]
    v_hi = [bm.verts.new((x, y_max, z)) for x, z in corners_xz]
    n = len(corners_xz)
    bm.faces.new(list(reversed(v_lo)))
    bm.faces.new(v_hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_lo[i], v_lo[j], v_hi[j], v_hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_sloped_quad(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_nn: float,
    z_pn: float,
    z_pp: float,
    z_np: float,
    thickness: float,
) -> bmesh.types.BMesh:
    """Create a closed slab whose top surface interpolates exact corner Z heights and bottom is offset -thickness."""
    bm = bmesh.new()
    top = [
        bm.verts.new((x0, y0, z_nn)),
        bm.verts.new((x1, y0, z_pn)),
        bm.verts.new((x1, y1, z_pp)),
        bm.verts.new((x0, y1, z_np)),
    ]
    bot = [
        bm.verts.new((x0, y0, z_nn - thickness)),
        bm.verts.new((x1, y0, z_pn - thickness)),
        bm.verts.new((x1, y1, z_pp - thickness)),
        bm.verts.new((x0, y1, z_np - thickness)),
    ]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_glass_sheet(
    center: tuple[float, float, float],
    width: float,
    height: float,
    normal_axis: str = "X",
    uv_scale: tuple[float, float] = (2.0, 1.0),
) -> bmesh.types.BMesh:
    """Create a single-sheet planar glass quad for Two-Sided MI_GlassBuilding with preserved UVs."""
    bm = bmesh.new()
    cx, cy, cz = center
    hw, hh = width * 0.5, height * 0.5
    ax = normal_axis.upper()
    if ax == "Z":
        pts = [
            (cx - hw, cy - hh, cz),
            (cx + hw, cy - hh, cz),
            (cx + hw, cy + hh, cz),
            (cx - hw, cy + hh, cz),
        ]
    elif ax == "Y":
        pts = [
            (cx + hw, cy, cz - hh),
            (cx - hw, cy, cz - hh),
            (cx - hw, cy, cz + hh),
            (cx + hw, cy, cz + hh),
        ]
    else:
        pts = [
            (cx, cy - hw, cz - hh),
            (cx, cy + hw, cz - hh),
            (cx, cy + hw, cz + hh),
            (cx, cy - hw, cz + hh),
        ]
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    verts = [bm.verts.new(p) for p in pts]
    face = bm.faces.new(verts)
    face[tag_layer] = 1
    su, sv = uv_scale
    for loop, uv in zip(face.loops, ((0.0, 0.0), (su, 0.0), (su, sv), (0.0, sv))):
        loop[uv_layer].uv = uv
    return bm


def add_perimeter_ring_ucx(
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    mesh_name: str,
    center: tuple[float, float, float],
    axis: str,
    r_inner: float,
    r_outer: float,
    length: float,
    start_idx: int = 1,
) -> None:
    """Append 4 non-blocking perimeter UCX boxes framing a hollow circular aperture along axis (X, Y, or Z)."""
    cx, cy, cz = center
    rim = max(r_outer - r_inner, 0.08)
    span = r_outer * 1.92
    off = r_inner + rim * 0.5
    idx = start_idx
    ax = axis.upper()
    if ax == "X":
        specs = [
            ((cx, cy - off, cz), (length, rim, span)),
            ((cx, cy + off, cz), (length, rim, span)),
            ((cx, cy, cz - off), (length, span, rim)),
            ((cx, cy, cz + off), (length, span, rim)),
        ]
    elif ax == "Y":
        specs = [
            ((cx - off, cy, cz), (rim, length, span)),
            ((cx + off, cy, cz), (rim, length, span)),
            ((cx, cy, cz - off), (span, length, rim)),
            ((cx, cy, cz + off), (span, length, rim)),
        ]
    else:
        specs = [
            ((cx - off, cy, cz), (rim, span, length)),
            ((cx + off, cy, cz), (rim, span, length)),
            ((cx, cy - off, cz), (span, rim, length)),
            ((cx, cy + off, cz), (span, rim, length)),
        ]
    for loc, sz in specs:
        ucx_boxes.append((f"UCX_{mesh_name}_{idx:02d}", loc, sz))
        idx += 1


def count_tris(objs: list[bpy.types.Object]) -> int:
    """Count total evaluated triangles across a list of mesh objects."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in objs:
        if obj.type != "MESH" or obj.name.startswith("UCX_"):
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        me = eval_obj.to_mesh()
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
        eval_obj.to_mesh_clear()
    return total


def auto_camera_for_parts(
    parts: list[bpy.types.Object],
    az_deg: float = -42.0,
    el_deg: float = 24.0,
    fov_lens: float = 42.0,
    pad: float = 1.32,
) -> tuple[Vector, Vector]:
    """Compute crisp 3/4 framing (cam_loc, target) from bounding sphere of parts."""
    xs, ys, zs = [], [], []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for o in parts:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(depsgraph)
        for corner in eo.bound_box:
            w = eo.matrix_world @ Vector(corner)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    target = (bmin + bmax) * 0.5
    half_diag = max((bmax - bmin).length * 0.5, 0.35)
    # 50mm-style FOV factor with 36mm sensor -> half_fov ~ atan(18 / fov_lens)
    half_fov = math.atan(18.0 / fov_lens)
    dist = (half_diag * pad) / max(math.sin(half_fov), 0.15)
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    offset = Vector((
        dist * math.cos(el) * math.cos(az),
        dist * math.cos(el) * math.sin(az),
        dist * math.sin(el),
    ))
    return target + offset, target


def scaled_lights_for(cam_loc: Vector, target: Vector) -> list[tuple[str, Vector, float, float]]:
    """Scale studio 3-point rig distance and power proportionally to the framing radius."""
    d = max((cam_loc - target).length, 2.5)
    k = d / 6.0
    p = max(k * k, 0.25)
    return [
        ("Studio_Key_Light", target + Vector((4.8 * k, -4.8 * k, 6.2 * k)), 2200.0 * p, 3.8 * k),
        ("Studio_Fill_Light", target + Vector((-4.8 * k, -3.6 * k, 3.5 * k)), 980.0 * p, 4.5 * k),
        ("Studio_Rim_Light", target + Vector((-3.5 * k, 5.2 * k, 4.8 * k)), 1250.0 * p, 3.5 * k),
    ]


def export_shop_mesh(
    wave: str,
    mesh_name: str,
    builder,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    *,
    icon_name: str | None = None,
    qa_name: str | None = None,
    az_deg: float = -42.0,
    el_deg: float = 24.0,
    cam_lens: float = 42.0,
    pad: float = 1.32,
    texels: float = 0.45,
    tri_budget: int = 5000,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> tuple[int, tuple[tuple[float, ...], tuple[float, ...]]]:
    """Open template, build parts, verify tri budget, finalize, export FBX, and render optional icon + QA strip."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = ensure_shop_materials()
    parts = builder(mats, col)
    tris = count_tris(parts)
    if tris > tri_budget:
        raise RuntimeError(f"{mesh_name}: {tris} tris exceeds budget {tri_budget}")

    cam_loc, target = auto_camera_for_parts(parts, az_deg=az_deg, el_deg=el_deg, fov_lens=cam_lens, pad=pad)
    lights = scaled_lights_for(cam_loc, target)
    bdir = wave_blend_dir(wave)
    bdir.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    i256 = (ICON_DIR / f"{icon_name}_256.png") if icon_name else None
    i512 = (ICON_DIR / f"{icon_name}_512.png") if icon_name else None
    qa_out = (QA_DIR / f"QA_{qa_name}.png") if qa_name else None

    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=lights,
        blend_out=bdir / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=i256,
        icon_512=i512,
        cam_lens=cam_lens,
        texels_per_meter=texels,
        sockets=sockets,
        qa_out=qa_out,
        ucx_bmeshes=ucx_bmeshes,
    )
    hero = bpy.data.objects.get(mesh_name)
    xs, ys, zs = [], [], []
    for c in hero.bound_box:
        xs.append(c[0])
        ys.append(c[1])
        zs.append(c[2])
    bmin = (round(min(xs), 3), round(min(ys), 3), round(min(zs), 3))
    bmax = (round(max(xs), 3), round(max(ys), 3), round(max(zs), 3))
    print(f"[SHOP OK] {mesh_name}: {tris}/{tri_budget} tris, bounds min={bmin} max={bmax}")
    return tris, (bmin, bmax)


def render_composite_shop_icon(
    icon_name: str,
    qa_name: str,
    piece_specs: list[tuple[callable, tuple[float, float, float], tuple[float, float, float]]],
    *,
    az_deg: float = -42.0,
    el_deg: float = 24.0,
    cam_lens: float = 42.0,
    pad: float = 1.32,
    texels: float = 0.45,
) -> None:
    """Assemble multiple builders with relative (loc, rot_deg) transforms and render composite icon + QA sheet."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = ensure_shop_materials()
    all_objs: list[bpy.types.Object] = []
    for builder, loc, rot_deg in piece_specs:
        objs = builder(mats, col)
        rot_eul = Euler([math.radians(a) for a in rot_deg], "XYZ")
        rot_m = rot_eul.to_matrix().to_4x4()
        loc_m = Matrix.Translation(Vector(loc))
        xf = loc_m @ rot_m
        for o in objs:
            mp.apply_box_uv(o.data, texels, True)
            mp.apply_weighted_normals(o)
            o.matrix_world = xf @ o.matrix_world
            all_objs.append(o)

    bpy.context.view_layer.update()
    cam_loc, target = auto_camera_for_parts(all_objs, az_deg=az_deg, el_deg=el_deg, fov_lens=cam_lens, pad=pad)
    lights = scaled_lights_for(cam_loc, target)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    comp = SCRATCH_BLEND_DIR / f"{icon_name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp))
    toolkit.cmd_render_icon(comp, ICON_DIR / f"{icon_name}_256.png", ICON_DIR / f"{icon_name}_512.png")
    mp.render_qa_sheet(comp, QA_DIR / f"QA_{qa_name}.png", cam_loc, target, cam_lens=cam_lens)
    print(f"[SHOP COMPOSITE ICON] {icon_name} + QA_{qa_name}.png")
