#!/usr/bin/env python3
"""
Batch-render crisp 3D Cycles PBR icons (512px & 256px) for ALL Satisfactory
Foundation, Ramp, Quarter-Pipe, Stair, Wall, Tilted-Wall, Conveyor-Wall,
Gate, Frame-Wall, and Coach-House-Gate variants across FantisFactory's
5 Foundation materials (Timber, Stone, Cobble, Iron, Marble) and
3 Wall materials (Timber, Stone, Iron).

Usage:
  /usr/bin/blender --background --python-exit-code 1 \
    --python tools/models/build_arch_variant_icons.py
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
MODELS_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(MODELS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
from normalize_icons import measure_icon  # noqa: E402

OUT_ICONS = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
TEX_CUSTOM = REPO_ROOT / "assets" / "textures" / "custom"
QA_SHEET = Path("/tmp/qa_arch_variant_icons.png")


def _configure_cycles_gpu(samples: int = 32) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == dev_type]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    scene.cycles.device = "GPU"
                    print(f"[INFO] Cycles GPU enabled: {dev_type} ({len(gpus)} device(s))")
                    break
            except Exception:
                continue
    except Exception as exc:
        print(f"[WARN] GPU setup fallback to CPU: {exc}")


def _ensure_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for name in (
        "M_FF_StoneCobble",
        "M_FF_WroughtIron",
        "M_FF_Brass",
        "M_FF_WarmOak",
        "M_FF_TimberPlanks",
        "M_FF_DressedStone",
        "M_FF_PortVoid",
    ):
        mat = bpy.data.materials.get(name)
        if mat is not None:
            mats[name] = mat

    custom_specs = {
        "M_FF_DressedStoneFoundation": (
            TEX_CUSTOM / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_BaseColor.png",
            TEX_CUSTOM / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_NormalDX.png",
            TEX_CUSTOM / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_ORM.png",
        ),
        "M_FF_DressedStoneWall": (
            TEX_CUSTOM / "dressed_stone_wall" / "T_FF_DressedStoneWall_BaseColor.png",
            TEX_CUSTOM / "dressed_stone_wall" / "T_FF_DressedStoneWall_NormalDX.png",
            TEX_CUSTOM / "dressed_stone_wall" / "T_FF_DressedStoneWall_ORM.png",
        ),
        "M_FF_PolishedMarble": (
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_BaseColor.png",
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_NormalDX.png",
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_ORM.png",
        ),
        "M_FF_RivetedIronDeck": (
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_BaseColor.png",
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_NormalDX.png",
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_ORM.png",
        ),
        "M_FF_IronBastionWall": (
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_BaseColor.png",
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_NormalDX.png",
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_ORM.png",
        ),
    }
    for mname, (bc, nx, orm) in custom_specs.items():
        if bc.exists() and nx.exists() and orm.exists():
            mats[mname] = toolkit._build_pbr_material_from_paths(mname, bc, nx, orm)

    if "M_FF_PortVoid" not in mats:
        pv = bpy.data.materials.new("M_FF_PortVoid")
        pv.use_nodes = True
        bsdf = pv.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.018, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.95
        mats["M_FF_PortVoid"] = pv

    # Fallback aliases if any texture missing
    if "M_FF_DressedStoneFoundation" not in mats:
        mats["M_FF_DressedStoneFoundation"] = mats["M_FF_DressedStone"]
    if "M_FF_DressedStoneWall" not in mats:
        mats["M_FF_DressedStoneWall"] = mats["M_FF_DressedStone"]
    if "M_FF_TimberPlanks" not in mats:
        mats["M_FF_TimberPlanks"] = mats["M_FF_WarmOak"]

    return mats


def _clear_col(col: bpy.types.Collection) -> None:
    for obj in list(col.objects):
        mesh = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _setup_camera_and_lights(cam_loc: Vector, cam_target: Vector, lens: float = 45.0) -> None:
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.data.lens = lens
        cam.location = cam_loc
        toolkit._point_at(cam, cam_target)
        bpy.context.scene.camera = cam

    light_specs = [
        ("Studio_Key_Light", Vector((12.0, -11.0, 12.0)), 2300.0, 4.5),
        ("Studio_Fill_Light", Vector((-12.5, -8.0, 7.5)), 950.0, 5.5),
        ("Studio_Rim_Light", Vector((-9.0, 12.5, 10.5)), 1500.0, 3.8),
    ]
    for lname, loc, energy, size in light_specs:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None and lobj.type == "LIGHT":
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = size
            toolkit._point_at(lobj, cam_target)


def _bm_from_verts_faces(verts: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bverts = [bm.verts.new(v) for v in verts]
    bm.verts.ensure_lookup_table()
    for f in faces:
        try:
            bm.faces.new([bverts[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    role: str,
    bevel: float = 0.04,
) -> bpy.types.Object:
    obj = mp.create_part(name, bm, mat, col, bevel_width=bevel)
    obj["ff_role"] = role
    mp.apply_box_uv(obj.data, texels_per_meter=0.25)
    mp.apply_weighted_normals(obj)
    return obj


# ============================================================================
# FOUNDATION SHAPE BUILDERS (returns list of parts tagged ff_role in {body, trim, dado})
# All built around 8x8m footprint, Z in [0..4m] (or [0..2m] for HalfFound).
# ============================================================================

def _shape_half_foundation(col, m_body, m_trim, m_dado):
    parts = []
    parts.append(_make_part("Core", mp.bm_box((0, 0, 1.0), (7.86, 3.86, 1.88)), m_body, col, "body", 0.05))
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.00, 4.00, 0.28)), m_trim, col, "trim", 0.03))
    parts.append(_make_part("Rim", mp.bm_box((0, 0, 1.88), (8.02, 4.02, 0.16)), m_body, col, "body", 0.035))
    parts.append(_make_part("Dado", mp.bm_box((0, 0, 1.02), (7.94, 3.94, 0.14)), m_dado, col, "dado", 0.02))
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(_make_part(f"Pier_{sx}_{sy}", mp.bm_box((sx * 3.84, sy * 1.84, 1.02), (0.42, 0.42, 1.98)), m_trim, col, "trim", 0.025))
    return parts, Vector((12.0, -12.0, 8.8)), Vector((0.0, 0.0, 1.0))


def _shape_ramp(col, m_body, m_trim, m_dado):
    # Wedge sloping up from +X (low, Z=0.25) to -X (high, Z=3.8)
    s, h, h0 = 3.95, 3.8, 0.26
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h0), (s, s, h0), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    parts = [_make_part("Wedge", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.045)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.03))
    for sy in (-1.0, 1.0):
        parts.append(_make_part(f"HighPier_{sy}", mp.bm_box((-3.84, sy * 3.84, h * 0.5), (0.42, 0.42, h + 0.06)), m_trim, col, "trim", 0.025))
        parts.append(_make_part(f"LowCap_{sy}", mp.bm_box((3.84, sy * 3.84, h0 * 0.5 + 0.06), (0.42, 0.42, h0 + 0.16)), m_trim, col, "trim", 0.02))
    return parts, Vector((13.0, -12.5, 9.8)), Vector((0.0, 0.0, 1.5))


def _shape_double_ramp(col, m_body, m_trim, m_dado):
    # Symmetric pitched ramp: low at -X and +X (Z=0.3), peak at X=0 (Z=3.8)
    s, h, h0 = 3.95, 3.8, 0.30
    verts = [
        (-s, -s, 0), (0, -s, 0), (s, -s, 0),
        (-s, s, 0), (0, s, 0), (s, s, 0),
        (-s, -s, h0), (0, -s, h), (s, -s, h0),
        (-s, s, h0), (0, s, h), (s, s, h0),
    ]
    faces = [
        (0, 3, 4, 1), (1, 4, 5, 2),
        (6, 7, 10, 9), (7, 8, 11, 10),
        (0, 1, 7, 6), (1, 2, 8, 7),
        (4, 3, 9, 10), (5, 4, 10, 11),
        (0, 6, 9, 3), (2, 5, 11, 8),
    ]
    parts = [_make_part("DoubleWedge", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.04)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.03))
    parts.append(_make_part("Ridge", mp.bm_box((0, 0, h - 0.02), (0.34, 8.04, 0.26)), m_dado, col, "dado", 0.025))
    return parts, Vector((13.0, -12.5, 9.8)), Vector((0.0, 0.0, 1.5))


def _shape_inv_ramp(col, m_body, m_trim, m_dado):
    # Inverted overhanging wedge: flat top Z=3.8, underside rises from -X (Z=0.0) to +X (Z=3.48)
    s, h, h_under = 3.95, 3.8, 3.48
    verts = [
        (-s, -s, 0), (s, -s, h_under), (s, s, h_under), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    parts = [_make_part("InvWedge", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.045)]
    parts.append(_make_part("TopRim", mp.bm_box((0, 0, h - 0.08), (8.04, 8.04, 0.20)), m_trim, col, "trim", 0.03))
    for sy in (-1.0, 1.0):
        parts.append(_make_part(f"BackPier_{sy}", mp.bm_box((-3.84, sy * 3.84, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.5, -12.5, 8.2)), Vector((0.0, 0.0, 2.0))


def _shape_ramp_up_corner(col, m_body, m_trim, m_dado):
    # Pyramid up-corner: back-left (-s, +s) is high (Z=3.8), other 3 corners low (Z=0.28)
    s, h, h0 = 3.95, 3.8, 0.28
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h0), (s, -s, h0), (s, s, h0), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 7), (5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [_make_part("UpCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.04)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.03))
    parts.append(_make_part("PeakPier", mp.bm_box((-3.84, 3.84, h * 0.5), (0.44, 0.44, h + 0.06)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.0, -13.0, 9.8)), Vector((0.0, 0.0, 1.4))


def _shape_ramp_down_corner(col, m_body, m_trim, m_dado):
    # Outer down-corner: 3 corners high (Z=3.8), front-right (+s, -s) low (Z=0.28)
    s, h, h0 = 3.95, 3.8, 0.28
    verts = [
        (-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h0), (s, s, h), (-s, s, h),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [_make_part("DownCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.04)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.03))
    for cx, cy in ((-3.84, -3.84), (-3.84, 3.84), (3.84, 3.84)):
        parts.append(_make_part(f"Pier_{cx}_{cy}", mp.bm_box((cx, cy, h * 0.5), (0.42, 0.42, h + 0.06)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.2, -13.2, 9.8)), Vector((0.0, 0.0, 1.7))


def _shape_inv_up_corner(col, m_body, m_trim, m_dado):
    # Inverted up-corner: flat top Z=3.8, back-left corner descends to Z=0, other 3 corners stay at Z=3.45
    s, h, hu = 3.95, 3.8, 3.45
    verts = [
        (-s, -s, hu), (s, -s, hu), (s, s, hu), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (4, 5, 6, 7),
        (0, 3, 1), (1, 3, 2),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [_make_part("InvUpCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.04)]
    parts.append(_make_part("TopRim", mp.bm_box((0, 0, h - 0.08), (8.04, 8.04, 0.20)), m_trim, col, "trim", 0.03))
    parts.append(_make_part("CornerPier", mp.bm_box((-3.84, 3.84, h * 0.5), (0.44, 0.44, h + 0.04)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.5, -13.0, 8.2)), Vector((0.0, 0.0, 2.1))


def _shape_inv_down_corner(col, m_body, m_trim, m_dado):
    # Inverted down-corner: flat top Z=3.8, 3 corners descend to Z=0, front-right (+s,-s) lifted to Z=3.45
    s, h, hu = 3.95, 3.8, 3.45
    verts = [
        (-s, -s, 0), (s, -s, hu), (s, s, 0), (-s, s, 0),
        (-s, -s, h), (s, -s, h), (s, s, h), (-s, s, h),
    ]
    faces = [
        (4, 5, 6, 7),
        (0, 2, 1), (0, 3, 2),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    parts = [_make_part("InvDownCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.04)]
    parts.append(_make_part("TopRim", mp.bm_box((0, 0, h - 0.08), (8.04, 8.04, 0.20)), m_trim, col, "trim", 0.03))
    for cx, cy in ((-3.84, -3.84), (-3.84, 3.84), (3.84, 3.84)):
        parts.append(_make_part(f"Pier_{cx}_{cy}", mp.bm_box((cx, cy, h * 0.5), (0.42, 0.42, h + 0.04)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.5, -13.2, 8.2)), Vector((0.0, 0.0, 2.0))


def _shape_quarter_pipe(col, m_body, m_trim, m_dado, inverted: bool = False):
    # Smooth concave quarter-pipe along X (profile extruded along Y in [-3.95..+3.95])
    s, h, segs = 3.95, 3.9, 14
    r = 3.6
    # Cross section in XZ: high wall at -s, low lip at +s, concave circular scoop
    prof = []
    if not inverted:
        prof.append((-s, 0.0))
        prof.append((s, 0.0))
        prof.append((s, 0.30))
        # Arc centered at (s - 0.0, h) curving from (s, 0.3) to (-s + 0.3, h)
        # Use elliptical arc from (s, 0.30) to (-s+0.30, h) centered at (s, h)
        rx = 2 * s - 0.30
        rz = h - 0.30
        for i in range(1, segs + 1):
            ang = -math.pi * 0.5 - (math.pi * 0.5) * (i / segs)  # -90 deg -> -180 deg
            x = s + rx * math.cos(ang)
            z = h + rz * math.sin(ang)
            prof.append((x, z))
        prof.append((-s, h))
    else:
        # Inverted quarter pipe: flat top at Z=h, concave scoop underneath
        prof.append((-s, h))
        prof.append((s, h))
        prof.append((s, h - 0.30))
        rx = 2 * s - 0.30
        rz = h - 0.30
        for i in range(1, segs + 1):
            ang = math.pi * 0.5 + (math.pi * 0.5) * (i / segs)  # +90 deg -> +180 deg
            x = s + rx * math.cos(ang)
            z = 0.0 + rz * math.sin(ang)
            prof.append((x, z))
        prof.append((-s, 0.0))

    n = len(prof)
    verts = [(x, -s, z) for (x, z) in prof] + [(x, s, z) for (x, z) in prof]
    faces = [
        tuple(range(n)),
        tuple(reversed(range(n, 2 * n))),
    ]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))

    parts = [_make_part("QP", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.03)]
    if not inverted:
        parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.025))
        return parts, Vector((13.0, -12.5, 9.6)), Vector((0.0, 0.0, 1.5))
    else:
        parts.append(_make_part("TopRim", mp.bm_box((0, 0, h - 0.10), (8.04, 8.04, 0.22)), m_trim, col, "trim", 0.025))
        return parts, Vector((13.5, -12.5, 8.2)), Vector((0.0, 0.0, 2.0))


def _shape_qp_in_corner(col, m_body, m_trim, m_dado):
    # Inner quarter-pipe corner: curved concave bowl wrapping back-left (-X, +Y) walls!
    s, h, segs = 3.95, 3.9, 12
    # Build two intersecting curved ramps / revolved quarter-torus corner cleanly via grid surface
    # Param u, v in [0..segs]: max(ramp_x, ramp_y) height gives a super clean inner quarter-pipe corner!
    verts = []
    # Top grid (segs+1)^2 + bottom corners
    def qp_z(t: float) -> float:
        # t in [0..1] from low edge (0) to high wall (1)
        t = max(0.0, min(1.0, t))
        return 0.30 + (h - 0.30) * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    grid = []
    for iy in range(segs + 1):
        row = []
        y = -s + (2.0 * s) * (iy / segs)
        ty = (y + s) / (2.0 * s)  # 0 at front (-s), 1 at back (+s)
        for ix in range(segs + 1):
            x = -s + (2.0 * s) * (ix / segs)
            tx = (s - x) / (2.0 * s)  # 0 at right (+s), 1 at left (-s)
            z = max(qp_z(tx), qp_z(ty))
            row.append(len(verts))
            verts.append((x, y, z))
        grid.append(row)

    # Bottom grid on perimeter
    b_start = len(verts)
    for iy in range(segs + 1):
        y = -s + (2.0 * s) * (iy / segs)
        for ix in range(segs + 1):
            x = -s + (2.0 * s) * (ix / segs)
            verts.append((x, y, 0.0))

    def bidx(ix, iy):
        return b_start + iy * (segs + 1) + ix

    faces = []
    for iy in range(segs):
        for ix in range(segs):
            faces.append((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            faces.append((bidx(ix, iy), bidx(ix, iy + 1), bidx(ix + 1, iy + 1), bidx(ix + 1, iy)))
    # 4 side walls
    for ix in range(segs):
        faces.append((bidx(ix, 0), bidx(ix + 1, 0), grid[0][ix + 1], grid[0][ix]))
        faces.append((bidx(ix + 1, segs), bidx(ix, segs), grid[segs][ix], grid[segs][ix + 1]))
    for iy in range(segs):
        faces.append((bidx(0, iy + 1), bidx(0, iy), grid[iy][0], grid[iy + 1][0]))
        faces.append((bidx(segs, iy), bidx(segs, iy + 1), grid[iy + 1][segs], grid[iy][segs]))

    parts = [_make_part("QPInCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.0)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.0, -13.0, 9.6)), Vector((0.0, 0.0, 1.5))


def _shape_qp_out_corner(col, m_body, m_trim, m_dado):
    # Outer quarter-pipe corner: rounded convex pillar/corner curving down radially from (-s, +s)!
    s, h, segs = 3.95, 3.9, 12
    def qp_z(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 0.30 + (h - 0.30) * (1.0 - math.sqrt(max(0.0, 1.0 - t * t)))

    verts = []
    grid = []
    for iy in range(segs + 1):
        row = []
        y = -s + (2.0 * s) * (iy / segs)
        for ix in range(segs + 1):
            x = -s + (2.0 * s) * (ix / segs)
            # Distance from back-left corner (-s, +s)
            d = math.hypot(x - (-s), y - s) / (2.0 * s)
            t = max(0.0, 1.0 - d)
            z = qp_z(t)
            row.append(len(verts))
            verts.append((x, y, z))
        grid.append(row)

    b_start = len(verts)
    for iy in range(segs + 1):
        y = -s + (2.0 * s) * (iy / segs)
        for ix in range(segs + 1):
            x = -s + (2.0 * s) * (ix / segs)
            verts.append((x, y, 0.0))

    def bidx(ix, iy):
        return b_start + iy * (segs + 1) + ix

    faces = []
    for iy in range(segs):
        for ix in range(segs):
            faces.append((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            faces.append((bidx(ix, iy), bidx(ix, iy + 1), bidx(ix + 1, iy + 1), bidx(ix + 1, iy)))
    for ix in range(segs):
        faces.append((bidx(ix, 0), bidx(ix + 1, 0), grid[0][ix + 1], grid[0][ix]))
        faces.append((bidx(ix + 1, segs), bidx(ix, segs), grid[segs][ix], grid[segs][ix + 1]))
    for iy in range(segs):
        faces.append((bidx(0, iy + 1), bidx(0, iy), grid[iy][0], grid[iy + 1][0]))
        faces.append((bidx(segs, iy), bidx(segs, iy + 1), grid[iy + 1][segs], grid[iy][segs]))

    parts = [_make_part("QPOutCorner", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.0)]
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.14), (8.02, 8.02, 0.28)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.0, -13.0, 9.6)), Vector((0.0, 0.0, 1.5))


def _shape_stairs(col, m_body, m_trim, m_dado):
    # Solid 8x8x4m medieval stepped staircase rising from +X to -X (8 crisp treads + side stringers)
    parts = []
    n_steps = 8
    step_d = 7.9 / n_steps
    step_h = 3.9 / n_steps
    for i in range(n_steps):
        # Step i from front (+X) to back (-X)
        x_center = 3.95 - (i + 0.5) * step_d
        h_cur = (i + 1) * step_h
        parts.append(_make_part(f"Step_{i}", mp.bm_box((x_center, 0.0, h_cur * 0.5), (step_d + 0.02, 7.64, h_cur)), m_body, col, "body", 0.025))
        # Subtle tread nosing
        parts.append(_make_part(f"Nose_{i}", mp.bm_box((x_center + step_d * 0.42, 0.0, h_cur - 0.05), (0.14, 7.68, 0.10)), m_dado, col, "dado", 0.015))
    # Forged side stringer walls along Y = +/-3.90
    s, h, h0 = 3.95, 3.95, 0.55
    for sy in (-1.0, 1.0):
        y0, y1 = sy * 3.96 - 0.16 * sy, sy * 3.96 + 0.04 * sy
        ymin, ymax = min(y0, y1), max(y0, y1)
        verts = [
            (-s, ymin, 0), (s, ymin, 0), (s, ymax, 0), (-s, ymax, 0),
            (-s, ymin, h), (s, ymin, h0), (s, ymax, h0), (-s, ymax, h),
        ]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
        parts.append(_make_part(f"Stringer_{sy}", _bm_from_verts_faces(verts, faces), m_trim, col, "trim", 0.02))
    parts.append(_make_part("Base", mp.bm_box((0, 0, 0.12), (8.02, 8.02, 0.24)), m_trim, col, "trim", 0.025))
    return parts, Vector((13.0, -12.5, 9.8)), Vector((0.0, 0.0, 1.6))


# ============================================================================
# WALL & DOOR SHAPE BUILDERS (8m wide x 4m tall x 0.44m thick)
# ============================================================================

def _shape_wall_ramp(col, m_body, m_trim, m_void, inverted: bool = False):
    w, t, h, h0 = 3.96, 0.22, 3.92, 0.26
    if not inverted:
        verts = [
            (-w, -t, 0), (w, -t, 0), (w, t, 0), (-w, t, 0),
            (-w, -t, h), (w, -t, h0), (w, t, h0), (-w, t, h),
        ]
    else:
        verts = [
            (-w, -t, 0), (w, -t, h - h0), (w, t, h - h0), (-w, t, 0),
            (-w, -t, h), (w, -t, h), (w, t, h), (-w, t, h),
        ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    parts = [_make_part("TriWall", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.03)]
    parts.append(_make_part("HighPost", mp.bm_box((-3.82, 0, h * 0.5), (0.36, 0.54, h + 0.06)), m_trim, col, "trim", 0.02))
    if not inverted:
        parts.append(_make_part("BaseSill", mp.bm_box((0, 0, 0.14), (8.02, 0.56, 0.28)), m_trim, col, "trim", 0.02))
    else:
        parts.append(_make_part("TopCap", mp.bm_box((0, 0, h - 0.12), (8.02, 0.56, 0.26)), m_trim, col, "trim", 0.02))
    return parts, Vector((10.5, -12.0, 4.8)), Vector((0.0, 0.0, 2.0))


def _shape_wall_tilted(col, m_body, m_trim, m_void, corner: bool = False):
    w, t, h = 3.96, 0.22, 3.92
    lean = 1.65  # tilted back along +Y as Z rises
    if not corner:
        verts = [
            (-w, -t, 0), (w, -t, 0), (w, t, 0), (-w, t, 0),
            (-w, lean - t, h), (w, lean - t, h), (w, lean + t, h), (-w, lean + t, h),
        ]
    else:
        # Triangular tilted corner wall (narrower at top)
        verts = [
            (-w, -t, 0), (w, -t, 0), (w, t, 0), (-w, t, 0),
            (-w, lean - t, h), (-w + 0.35, lean - t, h), (-w + 0.35, lean + t, h), (-w, lean + t, h),
        ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    parts = [_make_part("TiltedWall", _bm_from_verts_faces(verts, faces), m_body, col, "body", 0.03)]
    parts.append(_make_part("BaseSill", mp.bm_box((0, 0, 0.14), (8.02, 0.56, 0.28)), m_trim, col, "trim", 0.02))
    if not corner:
        parts.append(_make_part("TopCap", mp.bm_box((0, lean, h - 0.10), (8.04, 0.56, 0.24)), m_trim, col, "trim", 0.02))
    return parts, Vector((11.0, -12.2, 5.4)), Vector((0.0, 0.6, 2.0))


def _shape_wall_conveyor(col, m_body, m_trim, m_void, n_holes: int):
    # 8x4m wall with 1, 2, or 3 framed conveyor openings (each 1.9m wide x 1.55m tall at Z=1.85)
    parts = []
    if n_holes == 1:
        holes = [0.0]
    elif n_holes == 2:
        holes = [-1.95, 1.95]
    else:
        holes = [-2.55, 0.0, 2.55]
    hw = 0.88 if n_holes < 3 else 0.78
    z_bot, z_top = 1.05, 2.55

    # Bottom solid band & top solid band
    parts.append(_make_part("BotWall", mp.bm_box((0, 0, z_bot * 0.5), (7.92, 0.42, z_bot)), m_body, col, "body", 0.025))
    parts.append(_make_part("TopWall", mp.bm_box((0, 0, (z_top + 3.92) * 0.5), (7.92, 0.42, 3.92 - z_top)), m_body, col, "body", 0.025))

    # Solid piers between holes
    edges = [-3.96]
    for hx in holes:
        edges.append(hx - hw)
        edges.append(hx + hw)
    edges.append(3.96)
    for i in range(0, len(edges), 2):
        x0, x1 = edges[i], edges[i + 1]
        if x1 - x0 > 0.08:
            parts.append(_make_part(f"Pier_{i}", mp.bm_box(((x0 + x1) * 0.5, 0, (z_bot + z_top) * 0.5), (x1 - x0, 0.42, z_top - z_bot)), m_body, col, "body", 0.02))

    # Iron frames around each conveyor port + recessed dark hood shadow
    for idx, hx in enumerate(holes):
        parts.append(_make_part(f"FrameT_{idx}", mp.bm_box((hx, 0, z_top + 0.08), (hw * 2 + 0.28, 0.58, 0.18)), m_trim, col, "trim", 0.015))
        parts.append(_make_part(f"FrameB_{idx}", mp.bm_box((hx, 0, z_bot - 0.08), (hw * 2 + 0.28, 0.58, 0.18)), m_trim, col, "trim", 0.015))
        for sx in (-1.0, 1.0):
            parts.append(_make_part(f"FrameS_{idx}_{sx}", mp.bm_box((hx + sx * (hw + 0.07), 0, (z_bot + z_top) * 0.5), (0.16, 0.58, z_top - z_bot + 0.12)), m_trim, col, "trim", 0.015))

    parts.append(_make_part("BaseSill", mp.bm_box((0, 0, 0.14), (8.02, 0.56, 0.28)), m_trim, col, "trim", 0.025))
    parts.append(_make_part("TopCap", mp.bm_box((0, 0, 3.86), (8.04, 0.58, 0.28)), m_trim, col, "trim", 0.025))
    for sx in (-3.80, 3.80):
        parts.append(_make_part(f"EndPost_{sx}", mp.bm_box((sx, 0, 2.0), (0.40, 0.54, 3.96)), m_trim, col, "trim", 0.02))
    return parts, Vector((10.5, -12.0, 4.8)), Vector((0.0, 0.0, 2.0))


def _shape_wall_gate(col, m_body, m_trim, m_void):
    # 8x4m wall with wide central arched carriage/factory opening (4.0m wide x 3.0m tall)
    parts = []
    parts.append(_make_part("LeftPillar", mp.bm_box((-2.98, 0, 2.0), (1.96, 0.44, 3.92)), m_body, col, "body", 0.03))
    parts.append(_make_part("RightPillar", mp.bm_box((2.98, 0, 2.0), (1.96, 0.44, 3.92)), m_body, col, "body", 0.03))
    parts.append(_make_part("Lintel", mp.bm_box((0, 0, 3.46), (4.10, 0.44, 0.92)), m_body, col, "body", 0.03))
    # Heavy forged gate surround + corner gussets
    parts.append(_make_part("GateLintelTrim", mp.bm_box((0, 0, 3.00), (4.30, 0.60, 0.22)), m_trim, col, "trim", 0.02))
    for sx in (-1.0, 1.0):
        parts.append(_make_part(f"GateJamb_{sx}", mp.bm_box((sx * 2.02, 0, 1.50), (0.24, 0.60, 3.04)), m_trim, col, "trim", 0.02))
        parts.append(_make_part(f"EndPost_{sx}", mp.bm_box((sx * 3.80, 0, 2.0), (0.40, 0.56, 3.96)), m_trim, col, "trim", 0.02))
    parts.append(_make_part("TopCap", mp.bm_box((0, 0, 3.86), (8.04, 0.58, 0.28)), m_trim, col, "trim", 0.025))
    return parts, Vector((10.5, -12.0, 4.8)), Vector((0.0, 0.0, 2.0))


def _shape_wall_frame(col, m_body, m_trim, m_void):
    # Open wrought-iron/timber lattice frame wall (8x4m)
    parts = []
    parts.append(_make_part("BotBeam", mp.bm_box((0, 0, 0.16), (8.00, 0.44, 0.32)), m_trim, col, "trim", 0.02))
    parts.append(_make_part("TopBeam", mp.bm_box((0, 0, 3.84), (8.00, 0.44, 0.32)), m_trim, col, "trim", 0.02))
    parts.append(_make_part("MidBeam", mp.bm_box((0, 0, 2.00), (7.80, 0.32, 0.20)), m_trim, col, "trim", 0.015))
    for px in (-3.82, -1.90, 0.0, 1.90, 3.82):
        w = 0.36 if abs(px) > 3.0 else 0.22
        parts.append(_make_part(f"Post_{px}", mp.bm_box((px, 0, 2.0), (w, 0.44, 3.96)), m_trim, col, "trim", 0.02))
    # X cross braces in left and right bays
    for bx in (-2.86, -0.95, 0.95, 2.86):
        for sgn in (-1.0, 1.0):
            bm = mp.bm_box((0, 0, 0), (0.14, 0.22, 4.05))
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(sgn * math.radians(28.0), 3, "Y"))
            bmesh.ops.translate(bm, verts=bm.verts, vec=(bx, 0, 2.0))
            parts.append(_make_part(f"Brace_{bx}_{sgn}", bm, m_body, col, "body", 0.012))
    return parts, Vector((10.5, -12.0, 4.8)), Vector((0.0, 0.0, 2.0))


def _shape_garage_door(col, m_body, m_trim, m_void):
    # 16x8m grand double coach-house gate (scaled to 8x4.5m visual proportion for crisp framing)
    parts = []
    parts.append(_make_part("LeftWing", mp.bm_box((-3.30, 0, 2.35), (1.36, 0.50, 4.65)), m_body, col, "body", 0.03))
    parts.append(_make_part("RightWing", mp.bm_box((3.30, 0, 2.35), (1.36, 0.50, 4.65)), m_body, col, "body", 0.03))
    parts.append(_make_part("Header", mp.bm_box((0, 0, 4.10), (7.96, 0.52, 1.15)), m_body, col, "body", 0.03))
    # Double studded gate leaves slightly recessed
    for sx in (-1.0, 1.0):
        parts.append(_make_part(f"Leaf_{sx}", mp.bm_box((sx * 1.28, 0.04, 1.80), (2.46, 0.22, 3.45)), m_trim, col, "trim", 0.02))
        parts.append(_make_part(f"StrapT_{sx}", mp.bm_box((sx * 1.28, -0.09, 2.85), (2.30, 0.08, 0.18)), m_body, col, "body", 0.012))
        parts.append(_make_part(f"StrapB_{sx}", mp.bm_box((sx * 1.28, -0.09, 0.85), (2.30, 0.08, 0.18)), m_body, col, "body", 0.012))
    parts.append(_make_part("TopCornice", mp.bm_box((0, 0, 4.68), (8.16, 0.68, 0.30)), m_trim, col, "trim", 0.025))
    parts.append(_make_part("LintelBar", mp.bm_box((0, 0, 3.55), (5.50, 0.64, 0.24)), m_trim, col, "trim", 0.02))
    return parts, Vector((11.2, -12.6, 5.6)), Vector((0.0, 0.0, 2.35))


def _swap_materials(parts: list[bpy.types.Object], m_body, m_trim, m_dado) -> None:
    role_map = {"body": m_body, "trim": m_trim, "dado": m_dado}
    for obj in parts:
        target = role_map.get(obj.get("ff_role", "body"), m_body)
        if obj.data.materials:
            obj.data.materials[0] = target
        else:
            obj.data.materials.append(target)


def _normalize_and_save(raw_png: Path, out_512: Path, out_256: Path) -> None:
    """Crop & center rendered alpha silhouette to exact 0.92 fill, cy=0.46, 0 clipping."""
    with Image.open(raw_png) as im:
        rgba = im.convert("RGBA")
    arr = np.asarray(rgba)
    ys, xs = np.where(arr[:, :, 3] > 10)
    if len(xs) == 0:
        raise RuntimeError(f"Empty transparent render: {raw_png}")
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = rgba.crop((x0, y0, x1, y1))
    cw, ch = crop.size
    target_fill = 0.915
    scale = (512.0 * target_fill) / max(cw, ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    px = (512 - nw) // 2
    # Optical upward bias cy ~ 0.46 while guaranteeing >= 4% margin on top/bottom
    margin = int(round(512 * 0.04))
    ideal_py = int(round(512 * 0.46 - nh * 0.5))
    py = max(margin, min(512 - margin - nh, ideal_py))
    canvas.paste(resized, (px, py), resized)

    out_512.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_512)
    canvas.resize((256, 256), Image.Resampling.LANCZOS).save(out_256)


def main() -> int:
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    _configure_cycles_gpu(samples=32)
    col = toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_materials()

    found_sets = [
        ("Timber", mats["M_FF_TimberPlanks"], mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"]),
        ("Stone", mats["M_FF_DressedStoneFoundation"], mats["M_FF_WroughtIron"], mats["M_FF_WroughtIron"]),
        ("Cobble", mats["M_FF_StoneCobble"], mats["M_FF_WroughtIron"], mats["M_FF_WroughtIron"]),
        ("Iron", mats["M_FF_RivetedIronDeck"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"]),
        ("Marble", mats["M_FF_PolishedMarble"], mats["M_FF_Brass"], mats["M_FF_Brass"]),
    ]

    found_shapes = [
        ("HalfFound", _shape_half_foundation),
        ("Ramp", _shape_ramp),
        ("DoubleRamp", _shape_double_ramp),
        ("InvRamp", _shape_inv_ramp),
        ("RampUpCorner", _shape_ramp_up_corner),
        ("RampDownCorner", _shape_ramp_down_corner),
        ("InvUpCorner", _shape_inv_up_corner),
        ("InvDownCorner", _shape_inv_down_corner),
        ("QuarterPipe", lambda c, b, t, d: _shape_quarter_pipe(c, b, t, d, False)),
        ("DownQuarterPipe", lambda c, b, t, d: _shape_quarter_pipe(c, b, t, d, True)),
        ("QuarterPipeInCorner", _shape_qp_in_corner),
        ("QuarterPipeOutCorner", _shape_qp_out_corner),
        ("Stairs", _shape_stairs),
    ]

    wall_sets = [
        ("Timber", mats["M_FF_TimberPlanks"], mats["M_FF_WarmOak"], mats["M_FF_PortVoid"]),
        ("Stone", mats["M_FF_DressedStoneWall"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"]),
        ("Iron", mats["M_FF_IronBastionWall"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"]),
    ]

    wall_shapes = [
        ("WallRamp", lambda c, b, t, v: _shape_wall_ramp(c, b, t, v, False)),
        ("WallInvRamp", lambda c, b, t, v: _shape_wall_ramp(c, b, t, v, True)),
        ("WallTilted", lambda c, b, t, v: _shape_wall_tilted(c, b, t, v, False)),
        ("WallTiltedCorner", lambda c, b, t, v: _shape_wall_tilted(c, b, t, v, True)),
        ("WallConv1", lambda c, b, t, v: _shape_wall_conveyor(c, b, t, v, 1)),
        ("WallConv2", lambda c, b, t, v: _shape_wall_conveyor(c, b, t, v, 2)),
        ("WallConv3", lambda c, b, t, v: _shape_wall_conveyor(c, b, t, v, 3)),
        ("WallGate", _shape_wall_gate),
    ]

    rendered: list[tuple[str, Path]] = []
    failed: list[str] = []

    with tempfile.TemporaryDirectory(prefix="ff_arch_icons_") as tmpdir:
        raw_png = Path(tmpdir) / "raw.png"
        bpy.context.scene.render.filepath = str(raw_png)

        # 1. Foundation shape x 5 materials (65 icons)
        for shape_name, builder in found_shapes:
            _clear_col(col)
            m0 = found_sets[0]
            parts, cam_loc, cam_target = builder(col, m0[1], m0[2], m0[3])
            _setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
            for mat_name, mb, mt, md in found_sets:
                stem = f"T_Icon_{mat_name}_{shape_name}"
                _swap_materials(parts, mb, mt, md)
                bpy.ops.render.render(write_still=True)
                out_512 = OUT_ICONS / f"{stem}_512.png"
                out_256 = OUT_ICONS / f"{stem}_256.png"
                _normalize_and_save(raw_png, out_512, out_256)
                mf, fw, fh, cy, clipped, _, _ = measure_icon(out_256)
                if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                    failed.append(f"{stem} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")
                rendered.append((stem, out_256))
            print(f"[OK] Rendered {shape_name} x 5 materials ({len(rendered)} total)")

        # 2. Wall shape x 3 materials (24 icons)
        for shape_name, builder in wall_shapes:
            _clear_col(col)
            m0 = wall_sets[0]
            parts, cam_loc, cam_target = builder(col, m0[1], m0[2], m0[3])
            _setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
            for mat_name, mb, mt, mv in wall_sets:
                stem = f"T_Icon_{mat_name}_{shape_name}"
                _swap_materials(parts, mb, mt, mv)
                bpy.ops.render.render(write_still=True)
                out_512 = OUT_ICONS / f"{stem}_512.png"
                out_256 = OUT_ICONS / f"{stem}_256.png"
                _normalize_and_save(raw_png, out_512, out_256)
                mf, fw, fh, cy, clipped, _, _ = measure_icon(out_256)
                if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                    failed.append(f"{stem} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")
                rendered.append((stem, out_256))
            print(f"[OK] Rendered {shape_name} x 3 materials ({len(rendered)} total)")

        # 3. Frame Wall (1 icon) + Stone & Iron Garage Doors (2 icons)
        _clear_col(col)
        parts, cam_loc, cam_target = _shape_wall_frame(col, mats["M_FF_WarmOak"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"])
        _setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
        bpy.ops.render.render(write_still=True)
        stem = "T_Icon_WallFrame_Iron"
        _normalize_and_save(raw_png, OUT_ICONS / f"{stem}_512.png", OUT_ICONS / f"{stem}_256.png")
        rendered.append((stem, OUT_ICONS / f"{stem}_256.png"))

        _clear_col(col)
        parts, cam_loc, cam_target = _shape_garage_door(col, mats["M_FF_DressedStoneWall"], mats["M_FF_WroughtIron"], mats["M_FF_PortVoid"])
        _setup_camera_and_lights(cam_loc, cam_target, lens=45.0)
        for mat_name, mb, mt in (
            ("Stone", mats["M_FF_DressedStoneWall"], mats["M_FF_WroughtIron"]),
            ("Iron", mats["M_FF_IronBastionWall"], mats["M_FF_WroughtIron"]),
        ):
            stem = f"T_Icon_{mat_name}_CoachHouseGate_16x8"
            _swap_materials(parts, mb, mt, mats["M_FF_PortVoid"])
            bpy.ops.render.render(write_still=True)
            _normalize_and_save(raw_png, OUT_ICONS / f"{stem}_512.png", OUT_ICONS / f"{stem}_256.png")
            rendered.append((stem, OUT_ICONS / f"{stem}_256.png"))

    # Build QA contact sheet (10 columns x ceil(N/10) rows at 160px cell)
    cols = 10
    rows = math.ceil(len(rendered) / cols)
    cell = 160
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (43, 46, 52, 255))
    draw = ImageDraw.Draw(sheet)
    for idx, (stem, p256) in enumerate(rendered):
        r, c = divmod(idx, cols)
        with Image.open(p256) as im:
            thumb = im.convert("RGBA").resize((132, 132), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (c * cell + 14, r * cell + 6), thumb)
        label = stem.replace("T_Icon_", "")[:22]
        draw.text((c * cell + 6, r * cell + 142), label, fill=(230, 230, 235, 255))
    sheet.save(QA_SHEET)

    elapsed = time.time() - t0
    print(f"[DONE] Rendered {len(rendered)} icon pairs ({len(rendered)*2} PNGs) in {elapsed:.1f}s -> QA sheet: {QA_SHEET}")
    if failed:
        print(f"[WARN] Framing audit issues ({len(failed)}): {failed[:10]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
