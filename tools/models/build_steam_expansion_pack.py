#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for FantisFactory Steam Expansion Pathway A/C Assets
(locked to assets/packs/manifests/steam_expansion_models.json):

  1. SM_FF_SteamSuperheater (Tier 4, Pathway A, <= 12,000 tris)
       - Footprint <= 7.60m x 9.30m x 9.20m, 4 SOCKET_foot_01..04 at (+-3.20, +-3.80, 1.00)
       - FuelInput0 (Belt):    (-2.00, -4.60, 1.00) -Y -> UE (-200, +460, 100)
       - SteamInput0 (HP In):  (+2.00, -4.60, 1.75) -Y -> UE (+200, +460, 175)
       - SteamOutput0 (SH Out): (0.00, +4.60, 1.75) +Y -> UE (   0, -460, 175)

  2. SM_FF_Desuperheater (Tier 4, Pathway A, <= 5,000 tris)
       - Grounded low-profile pressure-reduction valve station (Z = 0.00..2.75m, no FactoryLegs)
       - SteamInput0 (SH In):   (0.00, -1.60, 1.20) -Y -> UE (0, +160, 120)
       - SteamOutput0 (HP Out): (0.00, +1.60, 1.20) +Y -> UE (0, -160, 120)

  3. SM_FF_AetherBoiler (Tier 5, Pathway A/C hybrid, <= 12,000 tris)
       - Footprint <= 8.50m x 10.30m x 10.50m, 4 SOCKET_foot_01..04 at (+-3.60, +-4.30, 1.00)
       - WaterInput0 (Water In): (-2.00, -5.10, 1.75) -Y -> UE (-200, +510, 175) [Cool Copper/Cyan Sight Cistern]
       - FuelInput0 (Fuel In):   (+2.00, -5.10, 1.75) -Y -> UE (+200, +510, 175) [Gilded Brass/Amber Sight Cistern]
       - SteamOutput0 (SH Out):   (0.00, +510 -> +5.10, 1.75) +Y -> UE (0, -510, 175)

  4. SM_FF_CondensingMithrilTurbine_Body + SM_FF_CondensingMithrilTurbine_Flywheel (Tier 6, Pathway A/C, <= 12,000 tris)
       - Footprint <= 8.50m x 9.90m x 8.30m, 4 SOCKET_foot_01..04 at (+-3.60, +-4.00, 1.00)
       - SteamInput0 (SH In):       (0.00, -4.90, 1.75) -Y -> UE (   0, +490, 175)
       - CondensateOutput0 (Out):   (0.00, +4.90, 1.75) +Y -> UE (   0, -490, 175) [Ribbed Copper Surface Condenser]
       - PowerConnection:          (+3.10, +3.90, 6.20) +Z -> UE (+310, -390, 620)
       - FlywheelMesh (Roll X):    (-2.60, +0.20, 3.10)    -> UE (-260,  -20, 310)

Strict invariants:
  - Uses ONLY existing cooked shared M_FF_* / MI_FF_* materials (0 new ShaderMapHashes).
  - Bakes deterministic BVH Hemisphere Vertex-Color Contact AO into BYTE_COLOR attribute "Col".
  - Enforces UV0 ("UVMap") + UV1 ("Lightmap"), UCX_*, SOCKET_*, zfighting_fix, and cmd_validate_export.
  - Renders 512/256px icons and 3-angle QA_*.png strips on neutral #2B2E34 backdrop.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_steam_expansion_pack.py
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import zfighting_fix  # noqa: E402

T4_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier04" / "machines"
T4_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "meshes"
T4_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "icons"
T4_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier04" / "qa"

T5_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier05" / "machines"
T5_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "meshes"
T5_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "icons"
T5_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier05" / "qa"

T6_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "machines"
T6_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
T6_ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
T6_QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

SCRATCH_BLEND_DIR = REPO_ROOT / "build" / "icon_scenes"

SUPERHEATER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.20, -3.80, 1.00)),
    ("foot_02", (+3.20, -3.80, 1.00)),
    ("foot_03", (+3.20, +3.80, 1.00)),
    ("foot_04", (-3.20, +3.80, 1.00)),
]

AETHER_BOILER_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.60, -4.30, 1.00)),
    ("foot_02", (+3.60, -4.30, 1.00)),
    ("foot_03", (+3.60, +4.30, 1.00)),
    ("foot_04", (-3.60, +4.30, 1.00)),
]

CONDENSING_MITHRIL_SOCKETS: list[tuple[str, tuple[float, float, float]]] = [
    ("foot_01", (-3.60, -4.00, 1.00)),
    ("foot_02", (+3.60, -4.00, 1.00)),
    ("foot_03", (+3.60, +4.00, 1.00)),
    ("foot_04", (-3.60, +4.00, 1.00)),
]
CONDENSING_MITHRIL_FLYWHEEL_MOUNT = (-2.60, +0.20, 3.10)

MACHINE_LIGHTS = [
    ("Studio_Key_Light", Vector((20.0, -21.0, 23.0)), 6800.0, 11.0),
    ("Studio_Fill_Light", Vector((-19.0, -14.0, 14.0)), 3000.0, 14.0),
    ("Studio_Rim_Light", Vector((-14.0, 20.0, 19.0)), 4000.0, 11.0),
]

VALVE_LIGHTS = [
    ("Studio_Key_Light", Vector((5.8, -6.2, 7.2)), 900.0, 4.2),
    ("Studio_Fill_Light", Vector((-5.5, -4.2, 4.5)), 420.0, 5.0),
    ("Studio_Rim_Light", Vector((-4.2, 6.0, 5.8)), 560.0, 4.2),
]


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
    bevel_segments: int = 1,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=bevel_segments if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _check_budget(label: str, objs: list[bpy.types.Object], limit: int) -> int:
    exact_tris = 0
    for o in objs:
        if o.type != "MESH":
            continue
        o.data.calc_loop_triangles()
        exact_tris += len(o.data.loop_triangles)
    print(f"[BUDGET] {label}: {exact_tris} tris (limit={limit})")
    if exact_tris > limit:
        raise RuntimeError(f"{label} exceeds poly budget: {exact_tris} > {limit}")
    return exact_tris


def _fibonacci_hemisphere_dirs(n_samples: int = 24) -> list[tuple[float, float, float]]:
    """Deterministic cosine-weighted upper hemisphere directions in local tangent space (+Z up)."""
    dirs: list[tuple[float, float, float]] = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_samples):
        # Concentric / cosine-weighted elevation so grazing + mid-angle crevices read accurately
        u = (i + 0.5) / float(n_samples)
        r = math.sqrt(u)
        z = math.sqrt(max(1.0 - u, 0.04))
        theta = i * golden_angle
        dirs.append((r * math.cos(theta), r * math.sin(theta), z))
    return dirs


_HEMI_DIRS_24 = _fibonacci_hemisphere_dirs(24)


def bake_contact_ao_vertex_colors(
    obj: bpy.types.Object,
    attr_name: str = "Col",
    max_dist: float = 1.15,
    include_ground: bool = True,
    ao_floor: float = 0.45,
) -> tuple[float, float, float]:
    """
    Bake deterministic BVH hemisphere contact AO into BYTE_COLOR CORNER attribute `Col`.
    Casts 24 cosine-weighted hemisphere rays per quantized (position, normal) cluster against
    self-geometry + optional virtual ground plane Z=0.0, mapped smoothly into [ao_floor, 1.0].
    """
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bvh = BVHTree.FromBMesh(bm)
    bm.free()

    # Prepare BYTE_COLOR CORNER attribute "Col"
    existing = mesh.color_attributes.get(attr_name)
    if existing is not None:
        mesh.color_attributes.remove(existing)
    col_attr = mesh.color_attributes.new(name=attr_name, type="BYTE_COLOR", domain="CORNER")
    idx_col = list(mesh.color_attributes).index(col_attr)
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.active_color_index = idx_col
    mesh.color_attributes.render_color_index = idx_col

    verts = mesh.vertices
    loops = mesh.loops
    polys = mesh.polygons

    cache: dict[tuple[int, int, int, int, int, int], float] = {}
    ao_min = 1.0
    ao_max = 0.0
    ao_sum = 0.0
    n_loops = len(loops)
    n_rays = float(len(_HEMI_DIRS_24))

    for poly in polys:
        pn = poly.normal
        if pn.length_squared < 1e-8:
            pn = Vector((0.0, 0.0, 1.0))
        else:
            pn = pn.normalized()
        # Orthonormal tangent frame around polygon normal
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(pn.z) > 0.92 else Vector((0.0, 0.0, 1.0))
        tx = up_ref.cross(pn).normalized()
        ty = pn.cross(tx).normalized()
        nx_q, ny_q, nz_q = int(round(pn.x * 20.0)), int(round(pn.y * 20.0)), int(round(pn.z * 20.0))

        for li in poly.loop_indices:
            co = verts[loops[li].vertex_index].co
            key = (
                int(round(co.x * 200.0)),
                int(round(co.y * 200.0)),
                int(round(co.z * 200.0)),
                nx_q,
                ny_q,
                nz_q,
            )
            ao = cache.get(key)
            if ao is None:
                origin = co + pn * 0.008
                occluded = 0.0
                for dx, dy, dz in _HEMI_DIRS_24:
                    rdir = tx * dx + ty * dy + pn * dz
                    hit_dist = None
                    _loc, _norm, _fidx, dist = bvh.ray_cast(origin, rdir, max_dist)
                    if dist is not None:
                        hit_dist = dist
                    if include_ground and rdir.z < -1e-4 and origin.z > 0.002:
                        t_g = -origin.z / rdir.z
                        if 0.0 < t_g <= max_dist and (hit_dist is None or t_g < hit_dist):
                            hit_dist = t_g
                    if hit_dist is not None:
                        # Distance-attenuated occlusion: close contact darkens strongly, far hits fade smoothly
                        occluded += (1.0 - (hit_dist / max_dist)) ** 1.35
                vis = max(0.0, min(1.0, 1.0 - (occluded / n_rays)))
                ao = ao_floor + (1.0 - ao_floor) * (vis ** 0.85)
                cache[key] = ao
            col_attr.data[li].color = (ao, ao, ao, 1.0)
            if ao < ao_min:
                ao_min = ao
            if ao > ao_max:
                ao_max = ao
            ao_sum += ao

    ao_mean = ao_sum / max(n_loops, 1)
    print(f"[AO] {obj.name}: Col baked ({len(cache)} clusters / {n_loops} loops) min={ao_min:.3f} mean={ao_mean:.3f} max={ao_max:.3f}")
    if not (0.35 <= ao_min < ao_max <= 1.001):
        raise RuntimeError(f"Invalid baked AO range on {obj.name}: min={ao_min:.3f} max={ao_max:.3f}")
    return ao_min, ao_mean, ao_max


def finalize_ao_and_export(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    lights: list[tuple[str, Vector, float, float]],
    blend_out: Path,
    fbx_out: Path,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    cam_lens: float = 44.0,
    texels_per_meter: float = 0.40,
    sockets: list[tuple[str, tuple[float, float, float]]] | None = None,
    qa_out: Path | None = None,
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] | None = None,
    include_ground_ao: bool = True,
    ao_max_dist: float = 1.15,
) -> bpy.types.Object:
    """Join parts, build UV0/UV1 + WeightedNormals, attach UCX/SOCKET, fix Z-fighting, bake Col AO, validate & export."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    mp.apply_box_uv(hero.data, texels_per_meter=texels_per_meter, strip_tag=True)
    mp.apply_weighted_normals(hero)

    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    for ucx_name, center, size in ucx_boxes:
        ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_ucx, export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    if ucx_bmeshes:
        prefix = f"UCX_{mesh_name}_"
        for ucx_name, ucx_bm in ucx_bmeshes:
            if not ucx_name.startswith(prefix) or "_" in ucx_name[len(prefix):]:
                raise ValueError(f"Invalid UCX name '{ucx_name}' for '{mesh_name}'")
            ucx = mp.create_part(ucx_name, ucx_bm, mat_ucx, export_col, bevel_width=0.0, smooth=False)
            ucx.display_type = "WIRE"
            ucx.hide_render = True

    if sockets:
        mp.add_socket_empties(export_col, sockets)

    # Resolve any coplanar Z-fighting BEFORE baking AO & saving .blend so .blend/.fbx/QA stay identical
    moved = zfighting_fix.resolve_zfighting(export_col)
    if moved > 0:
        print(f"[ZFIX] {mesh_name}: resolved {moved} coplanar vertex adjustments pre-AO")

    bake_contact_ao_vertex_colors(
        hero,
        attr_name="Col",
        max_dist=ao_max_dist,
        include_ground=include_ground_ao,
        ao_floor=0.45,
    )

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    hero.data.calc_loop_triangles()
    tris = len(hero.data.loop_triangles)
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f}) m, "
        f"min=({mn[0]:.2f}, {mn[1]:.2f}, {mn[2]:.2f}), max=({mx[0]:.2f}, {mx[1]:.2f}, {mx[2]:.2f}), "
        f"tris={tris}, mats={len(hero.data.materials)}, uvs={len(hero.data.uv_layers)}, "
        f"col={'Col' in hero.data.color_attributes}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        raise RuntimeError(f"cmd_validate_export failed for {mesh_name}: rc={rc}")
    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
    if qa_out is not None:
        mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=cam_lens)
    return hero


def _add_pipe_port(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    dir_y: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    neck_mat: bpy.types.Material,
    flange_mat: bpy.types.Material,
    ped_mat: bpy.types.Material | None = None,
    ped_w: float = 1.38,
    flange_r: float = 0.84,
) -> None:
    """Grounded pipe port pedestal + bolted flange collar + recessed M_FF_PortVoid bore disc."""
    basalt = ped_mat or mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    px, py, pz = loc
    ym_ped = py - dir_y * 0.58
    ped_h = max(0.36, pz - 0.54)
    parts.append(_p(f"{prefix}_Pedestal", mp.bm_box((px, ym_ped, ped_h * 0.5), (ped_w, 0.62, ped_h)), basalt, col, 0.02))
    parts.append(_p(f"{prefix}_CradleBand", mp.bm_box((px, ym_ped, pz - 0.55), (ped_w + 0.14, 0.40, 0.22)), iron, col, 0.012))
    parts.append(_p(f"{prefix}_Neck", mp.bm_cylinder((px, py - dir_y * 0.50, pz), 0.60, 0.74, 16, "Y"), neck_mat, col, 0.0, sharp_deg=45.0))
    parts.append(_p(f"{prefix}_FlangeRing", mp.bm_tube_ring((px, py - dir_y * 0.10, pz), flange_r, 0.54, 0.22, 16, "Y"), flange_mat, col, 0.006, sharp_deg=45.0))
    parts.append(_p(f"{prefix}_FlangeRim", mp.bm_tube_ring((px, py - dir_y * 0.28, pz), flange_r - 0.10, 0.56, 0.15, 16, "Y"), flange_mat, col, 0.005, sharp_deg=45.0))
    mp.add_pipe_port_void_disc(
        parts,
        f"{prefix}_Void",
        (px, py - dir_y * 0.12, pz),
        radius=0.57,
        normal_axis="+Y" if dir_y > 0 else "-Y",
        col=col,
        thickness=0.04,
        segments=16,
        mat_void=mats["M_FF_PortVoid"],
    )


def _add_fuel_belt_hood(
    parts: list[bpy.types.Object],
    prefix: str,
    loc: tuple[float, float, float],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    void_offset: float = 0.94,
) -> None:
    """Conveyor belt input hood facing -Y with 1.88m clear interior, 14cm overlap, and recessed M_FF_PortVoid."""
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    fx, fy, _fz = loc
    yc = fy + 0.48
    parts.append(_p(f"{prefix}_Sill", mp.bm_box((fx, yc, 0.45), (2.36, 1.24, 0.90)), basalt, col, 0.02))
    parts.append(_p(f"{prefix}_Bed", mp.bm_box((fx, yc, 0.94), (1.92, 1.26, 0.08)), iron, col, 0.008))
    for sx in (-1.0, 1.0):
        parts.append(_p(f"{prefix}_Cheek_{sx:+.0f}", mp.bm_box((fx + sx * 1.06, yc, 1.58), (0.24, 1.24, 1.28)), iron, col, 0.014))
    parts.append(_p(f"{prefix}_Lintel", mp.bm_box((fx, yc, 2.26), (2.46, 1.30, 0.24)), iron, col, 0.014))
    mp.add_port_void_plane(
        parts,
        f"{prefix}_ThroatVoid",
        (fx, fy + void_offset, 1.56),
        1.88,
        1.10,
        "-Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )


# ===========================================================================
# 1. SM_FF_SteamSuperheater (Tier 4, Pathway A, <= 12,000 tris)
# ===========================================================================

def build_steam_superheater(skip_icons: bool = False) -> None:
    """Compact Tier 4 Furnace & Exposed Serpentine Superheater Coil Manifold (7.6 x 9.3 x 9.1 m)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    brick = mats["M_FF_CastleBrick"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []

    # 1. Corner Piers over foot_01..04 ((+-3.20, +-3.80, 1.00)) + Stepped Firebox Plinth (Z = 0.0..3.15m)
    for sname, (fx, fy, _fz) in SUPERHEATER_SOCKETS:
        parts.append(_p(f"SH_Pier_{sname}", mp.bm_frustum(0.0, 2.95, 0.56, 0.56, 0.44, 0.44, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"SH_PierCap_{sname}", mp.bm_box((fx, fy, 3.04), (0.96, 0.96, 0.20)), brass, col, 0.012))

    parts.append(_p("SH_BaseSlab", mp.bm_box((0.0, 0.0, 0.48), (7.10, 8.20, 0.96)), basalt, col, 0.025))
    parts.append(_p("SH_FireboxCore", mp.bm_box((0.0, 0.15, 1.92), (6.10, 7.20, 1.96)), brick, col, 0.02))
    parts.append(_p("SH_GalleryDeck", mp.bm_box((0.0, 0.0, 3.02), (7.20, 8.20, 0.24)), stone, col, 0.02))
    parts.append(_p("SH_DeckTrim", mp.bm_box((0.0, 0.0, 3.16), (6.80, 7.80, 0.10)), iron, col, 0.008))

    # Open-gate wrought-iron catwalk handrails along East/West edges (4.08m open center gate)
    for sx in (-1.0, 1.0):
        mp.add_catwalk_railing(
            parts,
            f"SH_RailS_{sx:+.0f}",
            [(sx * 3.44, -3.90, 3.14), (sx * 3.44, -2.04, 3.14)],
            iron,
            col,
            height=0.86,
            closed=False,
            ucx_out=ucx_bmeshes,
            ucx_mesh_name="SM_FF_SteamSuperheater",
        )
        mp.add_catwalk_railing(
            parts,
            f"SH_RailN_{sx:+.0f}",
            [(sx * 3.44, +2.04, 3.14), (sx * 3.44, +3.90, 3.14)],
            iron,
            col,
            height=0.86,
            closed=False,
            ucx_out=ucx_bmeshes,
            ucx_mesh_name="SM_FF_SteamSuperheater",
        )

    # 3 Proud Blazing Furnace Grates per flank (X = +-3.05, ember outer face 7cm proud -> zero Z-fighting!)
    for sx in (-1.0, 1.0):
        wx = sx * 3.05
        for fy in (-2.05, 0.15, +2.35):
            parts.append(_p(f"SH_GrateFrame_{sx:+.0f}_{fy:+.1f}", mp.bm_box((wx + sx * 0.05, fy, 1.88), (0.20, 1.48, 1.10)), iron, col, 0.01))
            parts.append(_p(f"SH_GrateEmber_{sx:+.0f}_{fy:+.1f}", mp.bm_box((wx + sx * 0.16, fy, 1.88), (0.10, 1.16, 0.80)), ember, col, 0.0))
            for gy in (-0.34, 0.0, +0.34):
                parts.append(_p(f"SH_GrateBar_{sx:+.0f}_{fy:+.1f}_{gy:+.2f}", mp.bm_box((wx + sx * 0.24, fy + gy, 1.88), (0.06, 0.07, 0.88)), brass, col, 0.0))

    # 2. Ports: FuelInput0 (-2.00, -4.60, 1.00), SteamInput0 (+2.00, -4.60, 1.75), SteamOutput0 (0.00, +4.60, 1.75)
    _add_fuel_belt_hood(parts, "SH_FuelIn", (-2.00, -4.60, 1.00), mats, col, void_offset=0.92)
    parts.append(_p("SH_CoalHopper", mp.bm_frustum(2.34, 3.45, 0.96, 0.72, 0.72, 0.54, cx=-2.00, cy=-3.40), iron, col, 0.012))
    parts.append(_p("SH_HopperRim", mp.bm_box((-2.00, -3.40, 3.52), (1.58, 1.24, 0.16)), brass, col, 0.01))

    _add_pipe_port(parts, "SH_SteamIn", (+2.00, -4.60, 1.75), -1.0, mats, col, copper, iron, ped_w=1.34)
    parts.append(_p("SH_InValveChest", mp.bm_box((+2.00, -3.55, 1.80), (1.02, 0.94, 0.88)), brass, col, 0.012))
    mp.add_handwheel_valve(parts, "SH_InValveWheel", (+2.68, -3.55, 1.80), "+X", 0.36, brass, iron, col)
    parts.append(_p(
        "SH_InRiser",
        mp.bm_curved_pipe(
            [(+2.00, -3.55, 2.20), (+2.00, -3.20, 3.85), (+1.55, -2.85, 4.15)],
            0.28,
            segs=10,
            collar_indices=[1],
        ),
        copper,
        col,
        0.0,
        sharp_deg=45.0,
    ))

    _add_pipe_port(parts, "SH_SteamOut", (0.00, +4.60, 1.75), +1.0, mats, col, brass, brass, ped_w=1.46)

    # 3. Open Wrought-Iron Radiant Flue Cage & Dual-Bank Serpentine Copper Superheater Coils (Z = 3.2..7.0m)
    # Recessed radiant brick/ember baffle bed under the exposed coils
    parts.append(_p("SH_HearthBedWall", mp.bm_box((0.0, +0.20, 3.52), (4.50, 5.80, 0.64)), brick, col, 0.015))
    parts.append(_p("SH_RadiantBedGlow", mp.bm_box((0.0, +0.20, 3.88), (3.80, 5.00, 0.14)), ember, col, 0.0))

    # 6 Structural Iron Portal Columns + Top Tie-Girders framing the coil bay
    for sx in (-1.0, 1.0):
        for py in (-2.70, +0.20, +3.10):
            parts.append(_p(f"SH_Col_{sx:+.0f}_{py:+.1f}", mp.bm_box((sx * 2.48, py, 5.35), (0.34, 0.34, 4.30)), iron, col, 0.01))
            parts.append(_p(f"SH_ColCollar_{sx:+.0f}_{py:+.1f}", mp.bm_box((sx * 2.48, py, 5.35), (0.44, 0.44, 0.22)), brass, col, 0.008))
        parts.append(_p(f"SH_TopBeam_{sx:+.0f}", mp.bm_box((sx * 2.48, +0.20, 7.45), (0.40, 6.20, 0.34)), iron, col, 0.012))
        # Diagonal iron X-bracing on outer cage bays (cleanly outside coils at X=+-2.48)
        parts.append(_p(f"SH_BraceF_{sx:+.0f}", mp.bm_beam((sx * 2.48, -2.55, 3.55), (sx * 2.48, +0.05, 7.15), 0.14, 0.14), iron, col, 0.0))
        parts.append(_p(f"SH_BraceR_{sx:+.0f}", mp.bm_beam((sx * 2.48, +2.95, 3.55), (sx * 2.48, +0.35, 7.15), 0.14, 0.14), iron, col, 0.0))
    for py in (-2.70, +0.20, +3.10):
        parts.append(_p(f"SH_CrossBeam_{py:+.1f}", mp.bm_box((0.0, py, 7.45), (5.30, 0.34, 0.32)), iron, col, 0.01))

    # Front & Rear Brass Header Manifolds linking the serpentine superheater tube banks
    parts.append(_p("SH_FrontLowerHeader", mp.bm_cylinder((0.0, -2.85, 4.25), 0.42, 4.30, 14, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("SH_RearMidHeader", mp.bm_cylinder((0.0, +3.20, 5.45), 0.44, 4.30, 14, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("SH_FrontUpperHeader", mp.bm_cylinder((0.0, -2.85, 6.55), 0.42, 4.30, 14, "X"), brass, col, 0.0, sharp_deg=45.0))

    # 5 Serpentine High-Temp Copper Superheater Tubes sweeping front -> rear -> front across the furnace
    for tx in (-1.60, -0.80, 0.00, +0.80, +1.60):
        # Lower pass: Front Lower Header -> Rear Mid Header (rising through radiant flue)
        parts.append(_p(f"SH_TubeLo_{tx:+.2f}", mp.bm_beam((tx, -2.75, 4.30), (tx, +3.10, 5.30), 0.24, 0.24), copper, col, 0.0))
        # Upper pass: Rear Mid Header -> Front Upper Header
        parts.append(_p(f"SH_TubeHi_{tx:+.2f}", mp.bm_beam((tx, +3.10, 5.65), (tx, -2.75, 6.55), 0.24, 0.24), copper, col, 0.0))
        # Rear copper U-bend loop outside RearMidHeader
        parts.append(_p(
            f"SH_UBend_{tx:+.2f}",
            mp.bm_curved_pipe([(tx, +3.15, 5.20), (tx, +3.65, 5.45), (tx, +3.15, 5.75)], 0.16, segs=8),
            brass,
            col,
            0.0,
            sharp_deg=45.0,
        ))
    # Mid-span cast-iron tube support baffle comb
    parts.append(_p("SH_TubeComb", mp.bm_box((0.0, +0.20, 5.45), (4.60, 0.26, 2.75)), iron, col, 0.01))

    # 4. Twin Upper Brass Collector Drums + Front Bourdon Pressure Dials + Squat Louvered Draft Hood (Z = 7.4..9.08m)
    for sx in (-1.0, 1.0):
        parts.append(_p(f"SH_UpperDrum_{sx:+.0f}", mp.bm_cylinder((sx * 1.45, +0.20, 7.85), 0.72, 5.70, 16, "Y"), brass, col, 0.0, sharp_deg=45.0))
        for hy in (-2.00, +0.20, +2.40):
            parts.append(_p(f"SH_DrumBand_{sx:+.0f}_{hy:+.1f}", mp.bm_tube_ring((sx * 1.45, hy, 7.85), 0.80, 0.68, 0.18, 14, "Y"), iron, col, 0.0, sharp_deg=45.0))
        # Riser from FrontUpperHeader into twin upper collector drums
        parts.append(_p(f"SH_HeaderRiser_{sx:+.0f}", mp.bm_cylinder((sx * 1.45, -2.55, 7.18), 0.28, 1.15, 12, "Z"), copper, col, 0.0, sharp_deg=45.0))
        # Front Bourdon pressure dial on each upper drum face
        mp.add_pressure_gauge(parts, f"SH_Dial_{sx:+.0f}", (sx * 1.45, -2.74, 7.85), "-Y", 0.44, brass, ember, iron, col)

    # Squat rectangular louvered clockwork flue draft hood centered between the twin drums (Z = 7.5..9.06m)
    parts.append(_p("SH_FlueHoodBase", mp.bm_frustum(7.55, 8.65, 0.92, 2.35, 0.68, 1.85, cx=0.0, cy=+0.20), iron, col, 0.015))
    parts.append(_p("SH_FlueHoodCap", mp.bm_box((0.0, +0.20, 8.92), (1.76, 4.10, 0.28)), brass, col, 0.012))
    for ly in (-1.35, -0.45, +0.45, +1.35):
        parts.append(_p(f"SH_FlueFin_{ly:+.2f}", mp.bm_box((0.0, +0.20 + ly, 8.74), (1.58, 0.12, 0.18)), copper, col, 0.0))

    # Rear twin-to-single Superheated Steam Downcomer sweeping cleanly to SteamOutput0 (0.00, +4.60, 1.75)
    for sx in (-1.0, 1.0):
        parts.append(_p(
            f"SH_OutMerge_{sx:+.0f}",
            mp.bm_curved_pipe(
                [(sx * 1.45, +3.05, 7.85), (sx * 1.15, +3.75, 7.35), (0.0, +3.95, 6.20)],
                0.28,
                segs=10,
                collar_indices=[1],
            ),
            brass,
            col,
            0.0,
            sharp_deg=45.0,
        ))
    parts.append(_p("SH_OutJunction", mp.bm_cylinder((0.0, +3.95, 6.15), 0.46, 0.68, 14, "Z"), iron, col, 0.008))
    parts.append(_p(
        "SH_OutDrop",
        mp.bm_curved_pipe(
            [(0.0, +3.95, 5.95), (0.0, +4.02, 2.35), (0.0, +4.12, 1.75)],
            0.34,
            segs=12,
            collar_indices=[1],
        ),
        brass,
        col,
        0.0,
        sharp_deg=45.0,
    ))

    _check_budget("SM_FF_SteamSuperheater", parts, 12000)

    ucx_boxes = [
        ("UCX_SM_FF_SteamSuperheater_01", (0.0, 0.0, 1.58), (7.20, 8.20, 3.16)),
        ("UCX_SM_FF_SteamSuperheater_02", (0.0, +0.20, 5.55), (5.40, 6.40, 4.80)),
        ("UCX_SM_FF_SteamSuperheater_03", (0.0, +0.20, 8.35), (4.50, 5.80, 1.45)),
    ]
    cam_loc = Vector((14.2, -15.0, 10.6))
    target = Vector((0.0, 0.0, 4.2))
    finalize_ao_and_export(
        mesh_name="SM_FF_SteamSuperheater",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=T4_BLEND_DIR / "SM_FF_SteamSuperheater.blend",
        fbx_out=T4_EXPORT_DIR / "SM_FF_SteamSuperheater.fbx",
        icon_256=None if skip_icons else (T4_ICON_DIR / "T_Icon_SteamSuperheater_256.png"),
        icon_512=None if skip_icons else (T4_ICON_DIR / "T_Icon_SteamSuperheater_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=SUPERHEATER_SOCKETS,
        qa_out=T4_QA_DIR / "QA_SM_FF_SteamSuperheater.png",
        include_ground_ao=True,
    )


# ===========================================================================
# 2. SM_FF_Desuperheater (Tier 4, Pathway A, <= 5,000 tris, grounded Z=0)
# ===========================================================================

def build_desuperheater(skip_icons: bool = False) -> None:
    """Grounded Tier 4 Pressure-Reduction Valve Station (3.0 x 3.2 x 2.75 m, ports at (0, +-1.60, 1.20))."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    mithril = mats["M_FF_MithrilSteel"]
    glass = mats["M_FF_ClearCisternGlass"]
    gold_glow = mats["MI_FF_SunGoldGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Grounded Beveled Basalt & Riveted Cast-Iron Floor Skid (Z = 0.00..0.38m)
    parts.append(_p("DS_BasePlinth", mp.bm_box((0.0, 0.0, 0.14), (2.40, 2.70, 0.28)), basalt, col, 0.02))
    parts.append(_p("DS_SkidPlate", mp.bm_box((0.0, 0.0, 0.33), (2.10, 2.40, 0.10)), iron, col, 0.01))
    for sx in (-0.95, +0.95):
        for sy in (-1.12, +1.12):
            parts.append(_p(f"DS_AnchorBolt_{sx:+.2f}_{sy:+.2f}", mp.bm_cylinder((sx, sy, 0.42), 0.09, 0.12, 8, "Z"), brass, col, 0.0))

    # Dual Grounded Cradle Pedestals supporting pipe axis at Z = 1.20m
    for sy in (-0.88, +0.88):
        parts.append(_p(f"DS_SaddlePier_{sy:+.2f}", mp.bm_box((0.0, sy, 0.62), (1.28, 0.44, 0.56)), iron, col, 0.012))
        parts.append(_p(f"DS_SaddleStrap_{sy:+.2f}", mp.bm_box((0.0, sy, 0.90), (1.36, 0.32, 0.14)), brass, col, 0.008))

    # 2. Exact Save-Locked Ports at (0, -1.60, 1.20) -Y (SH Steam In) and (0, +1.60, 1.20) +Y (HP Steam Out)
    # High-pressure narrow Mithril/Iron intake side (-Y); neck terminates at Y=-1.41 cleanly behind M_FF_PortVoid at Y=-1.48
    parts.append(_p("DS_InNeck", mp.bm_cylinder((0.0, -1.14, 1.20), 0.52, 0.54, 14, "Y"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_InFlange", mp.bm_tube_ring((0.0, -1.50, 1.20), 0.78, 0.50, 0.20, 14, "Y"), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_InFlangeRim", mp.bm_tube_ring((0.0, -1.34, 1.20), 0.68, 0.52, 0.12, 14, "Y"), mithril, col, 0.0, sharp_deg=45.0))
    mp.add_pipe_port_void_disc(
        parts, "DS_InVoid", (0.0, -1.48, 1.20), radius=0.52, normal_axis="-Y", col=col, thickness=0.04, segments=12, mat_void=mats["M_FF_PortVoid"]
    )

    # Expanded Brass outlet bell (+Y) signaling 1:2.5 pressure expansion; neck terminates at Y=+1.41 behind M_FF_PortVoid at Y=+1.48
    parts.append(_p("DS_OutNeck", mp.bm_cylinder((0.0, +1.14, 1.20), 0.60, 0.54, 14, "Y"), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_OutFlange", mp.bm_tube_ring((0.0, +1.50, 1.20), 0.84, 0.54, 0.20, 14, "Y"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_OutFlangeRim", mp.bm_tube_ring((0.0, +1.34, 1.20), 0.74, 0.56, 0.12, 14, "Y"), brass, col, 0.0, sharp_deg=45.0))
    mp.add_pipe_port_void_disc(
        parts, "DS_OutVoid", (0.0, +1.48, 1.20), radius=0.56, normal_axis="+Y", col=col, thickness=0.04, segments=12, mat_void=mats["M_FF_PortVoid"]
    )

    # 3. Stepped Venturi Pressure-Reduction Chamber + Cooling Fins (Y in [-0.95..+0.95], Z = 1.20m)
    parts.append(_p("DS_VenturiThroat", mp.bm_cylinder((0.0, -0.58, 1.20), 0.44, 0.72, 14, "Y", radius2=0.68), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_ExpansionDrum", mp.bm_cylinder((0.0, +0.26, 1.20), 0.76, 1.12, 16, "Y"), copper, col, 0.0, sharp_deg=45.0))
    for fy in (-0.18, +0.08, +0.34, +0.60):
        parts.append(_p(f"DS_CoolFin_{fy:+.2f}", mp.bm_tube_ring((0.0, fy, 1.20), 0.88, 0.74, 0.08, 14, "Y"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_CenterCollar", mp.bm_tube_ring((0.0, -0.26, 1.20), 0.84, 0.66, 0.16, 14, "Y"), iron, col, 0.0, sharp_deg=45.0))

    # 4. Vertical Regulating Bonnet + Spoked Brass Handwheel (Z = 1.75..2.65m)
    parts.append(_p("DS_BonnetBase", mp.bm_cylinder((0.0, -0.22, 1.88), 0.40, 0.56, 12, "Z", radius2=0.30), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_BonnetFlange", mp.bm_tube_ring((0.0, -0.22, 1.72), 0.48, 0.36, 0.14, 12, "Z"), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_ValveStem", mp.bm_cylinder((0.0, -0.22, 2.34), 0.09, 0.46, 10, "Z"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_Handwheel", mp.bm_spoked_wheel((0.0, -0.22, 2.58), "Z", 0.62, 0.14, 0.10, spoke_count=6, spoke_r=0.04, segs=12), brass, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("DS_HandwheelCap", mp.bm_cylinder((0.0, -0.22, 2.66), 0.12, 0.08, 8, "Z"), iron, col, 0.0))

    # 5. Twin Pressure Gauges (Upstream HP on -X, Downstream LP on +X) with single-walled ClearCisternGlass bezels
    for sx, gy, tag in ((-1.0, -0.35, "Hi"), (+1.0, +0.35, "Lo")):
        gx = sx * 0.92
        gz = 1.88
        parts.append(_p(f"DS_GaugeStem_{tag}", mp.bm_beam((sx * 0.56, gy, 1.48), (gx, gy, gz - 0.24), 0.09, 0.09), copper, col, 0.0))
        mp.add_pressure_gauge(parts, f"DS_Gauge_{tag}", (gx, gy, gz), "-X" if sx < 0 else "+X", 0.28, brass, gold_glow, iron, col)
        # Single-walled M_FF_ClearCisternGlass bezel lens ring (recalc_normals=False)
        parts.append(_p(
            f"DS_GaugeLens_{tag}",
            mp.bm_open_cylinder((gx + sx * 0.06, gy, gz), 0.24, 0.04, 12, "X"),
            glass,
            col,
            bevel=0.0,
            smooth=True,
            sharp_deg=60.0,
            recalc_normals=False,
        ))

    # 6. Side Copper Pilot Bypass Loop (+X flank) with compact trim cap
    parts.append(_p(
        "DS_BypassPipe",
        mp.bm_curved_pipe(
            [(+0.36, -0.78, 1.20), (+1.02, -0.78, 1.20), (+1.02, +0.72, 1.20), (+0.54, +0.72, 1.20)],
            0.12,
            segs=8,
            collar_indices=[1, 2],
        ),
        copper,
        col,
        0.0,
        sharp_deg=45.0,
    ))
    parts.append(_p("DS_BypassValveBody", mp.bm_cylinder((+1.02, -0.02, 1.28), 0.18, 0.26, 10, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("DS_BypassValveKnob", mp.bm_tube_ring((+1.02, -0.02, 1.50), 0.18, 0.11, 0.06, 10, "Z"), iron, col, 0.0, sharp_deg=45.0))

    _check_budget("SM_FF_Desuperheater", parts, 5000)

    ucx_boxes = [
        ("UCX_SM_FF_Desuperheater_01", (0.0, 0.0, 0.72), (2.40, 2.90, 1.44)),
        ("UCX_SM_FF_Desuperheater_02", (0.0, -0.10, 2.05), (1.80, 1.50, 1.32)),
    ]
    cam_loc = Vector((4.8, -5.0, 3.6))
    target = Vector((0.0, 0.0, 1.25))
    finalize_ao_and_export(
        mesh_name="SM_FF_Desuperheater",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=VALVE_LIGHTS,
        blend_out=T4_BLEND_DIR / "SM_FF_Desuperheater.blend",
        fbx_out=T4_EXPORT_DIR / "SM_FF_Desuperheater.fbx",
        icon_256=None if skip_icons else (T4_ICON_DIR / "T_Icon_Desuperheater_256.png"),
        icon_512=None if skip_icons else (T4_ICON_DIR / "T_Icon_Desuperheater_512.png"),
        cam_lens=44.0,
        texels_per_meter=0.52,
        sockets=None,
        qa_out=T4_QA_DIR / "QA_SM_FF_Desuperheater.png",
        include_ground_ao=True,
        ao_max_dist=0.85,
    )


# ===========================================================================
# 3. SM_FF_AetherBoiler (Tier 5, Pathway A/C Hybrid, <= 12,000 tris)
# ===========================================================================

def build_aether_boiler(skip_icons: bool = False) -> None:
    """Alchemical Liquid-Fired Boiler with Contrasting Water (-X) vs Aether Fuel (+X) Sight Cisterns (8.4 x 10.2 x 10.3m)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    mithril = mats["M_FF_MithrilSteel"]
    glass = mats["M_FF_ClearCisternGlass"]
    liquid = mats["M_FF_CisternLiquid"]
    ember = mats["M_FF_EmberGlow"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    gold_glow = mats["MI_FF_SunGoldGlow"]

    parts: list[bpy.types.Object] = []
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []

    # 1. Corner Piers over foot_01..04 ((+-3.60, +-4.30, 1.00)) + Stepped Alchemical Foundation (Z = 0..3.30m)
    for sname, (fx, fy, _fz) in AETHER_BOILER_SOCKETS:
        parts.append(_p(f"AB5_Pier_{sname}", mp.bm_frustum(0.0, 3.12, 0.62, 0.62, 0.48, 0.48, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"AB5_PierCap_{sname}", mp.bm_box((fx, fy, 3.22), (1.02, 1.02, 0.20)), gold, col, 0.012))

    parts.append(_p("AB5_BaseSlab", mp.bm_box((0.0, 0.0, 0.50), (7.80, 9.00, 1.00)), basalt, col, 0.025))
    parts.append(_p("AB5_BurnerVault", mp.bm_box((0.0, +0.35, 2.02), (6.50, 7.20, 2.08)), stone, col, 0.02))
    parts.append(_p("AB5_GalleryDeck", mp.bm_box((0.0, 0.0, 3.18), (7.90, 9.00, 0.24)), basalt, col, 0.02))
    parts.append(_p("AB5_DeckGoldTrim", mp.bm_box((0.0, 0.0, 3.33), (7.50, 8.60, 0.08)), brass, col, 0.008))

    # Open-gate side catwalks
    for sx in (-1.0, 1.0):
        mp.add_catwalk_railing(
            parts,
            f"AB5_RailS_{sx:+.0f}",
            [(sx * 3.78, -4.35, 3.30), (sx * 3.78, -2.04, 3.30)],
            iron,
            col,
            height=0.88,
            closed=False,
            ucx_out=ucx_bmeshes,
            ucx_mesh_name="SM_FF_AetherBoiler",
        )
        mp.add_catwalk_railing(
            parts,
            f"AB5_RailN_{sx:+.0f}",
            [(sx * 3.78, +2.04, 3.30), (sx * 3.78, +4.35, 3.30)],
            iron,
            col,
            height=0.88,
            closed=False,
            ucx_out=ucx_bmeshes,
            ucx_mesh_name="SM_FF_AetherBoiler",
        )

    # Central Front Alchemical Liquid-Burner Arch (between WaterInput0 -2.00 and FuelInput0 +2.00, proud >=6cm!)
    parts.append(_p("AB5_FrontBurnerFrame", mp.bm_box((0.0, -3.28, 2.05), (1.72, 0.26, 1.48)), iron, col, 0.012))
    parts.append(_p("AB5_FrontBurnerGlow", mp.bm_box((0.0, -3.38, 2.05), (1.30, 0.14, 1.12)), gold_glow, col, 0.0))
    for nx in (-0.42, 0.0, +0.42):
        parts.append(_p(f"AB5_Nozzle_{nx:+.2f}", mp.bm_cylinder((nx, -3.48, 2.05), 0.10, 0.18, 10, "Y"), brass, col, 0.0))

    # Side Radiant Burner Ports (2 per flank, proud >=6cm)
    for sx in (-1.0, 1.0):
        wx = sx * 3.25
        for fy in (-1.15, +1.85):
            parts.append(_p(f"AB5_SidePortFrame_{sx:+.0f}_{fy:+.1f}", mp.bm_box((wx + sx * 0.05, fy, 2.05), (0.20, 1.56, 1.10)), iron, col, 0.01))
            parts.append(_p(f"AB5_SidePortGlow_{sx:+.0f}_{fy:+.1f}", mp.bm_box((wx + sx * 0.16, fy, 2.05), (0.10, 1.24, 0.78)), ember, col, 0.0))
            for gy in (-0.36, 0.0, +0.36):
                parts.append(_p(f"AB5_SidePortBar_{sx:+.0f}_{fy:+.1f}_{gy:+.2f}", mp.bm_box((wx + sx * 0.24, fy + gy, 2.05), (0.06, 0.08, 0.86)), gold, col, 0.0))

    # 2. Clearly Distinct Front Liquid Manifolds: WaterInput0 (-2.00, -5.10, 1.75) vs FuelInput0 (+2.00, -5.10, 1.75)
    # LEFT (-X): Cool Water Intake (Mithril/Copper flange + Tall Water Sight Cistern with CisternLiquid + Cyan indicator)
    _add_pipe_port(parts, "AB5_WaterIn", (-2.00, -5.10, 1.75), -1.0, mats, col, copper, mithril, ped_w=1.42)
    parts.append(_p("AB5_WaterValveBox", mp.bm_box((-2.00, -3.95, 1.80), (1.06, 0.96, 0.92)), mithril, col, 0.012))
    mp.add_handwheel_valve(parts, "AB5_WaterWheel", (-2.70, -3.95, 1.80), "-X", 0.36, copper, iron, col)

    wx_c, wy_c = -2.35, -3.65
    parts.append(_p("AB5_WaterCisternBase", mp.bm_cylinder((wx_c, wy_c, 3.65), 0.78, 0.68, 14, "Z"), mithril, col, 0.008))
    parts.append(_p("AB5_WaterCisternRingBot", mp.bm_tube_ring((wx_c, wy_c, 4.04), 0.82, 0.62, 0.16, 14, "Z"), cyan, col, 0.0))
    parts.append(_p("AB5_WaterCisternLiquid", mp.bm_cylinder((wx_c, wy_c, 5.20), 0.56, 2.15, 14, "Z"), liquid, col, 0.0, sharp_deg=60.0))
    parts.append(_p(
        "AB5_WaterCisternGlass",
        mp.bm_open_cylinder((wx_c, wy_c, 5.35), 0.68, 2.50, 16, "Z"),
        glass,
        col,
        bevel=0.0,
        smooth=True,
        sharp_deg=60.0,
        recalc_normals=False,
    ))
    parts.append(_p("AB5_WaterCisternCap", mp.bm_cylinder((wx_c, wy_c, 6.72), 0.80, 0.36, 14, "Z", radius2=0.44), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_WaterCisternFeed", mp.bm_curved_pipe([(-2.00, -3.95, 2.25), (wx_c, wy_c, 3.35)], 0.24, segs=8), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_WaterCisternOut", mp.bm_curved_pipe([(wx_c, wy_c, 6.78), (-1.75, -2.55, 6.65), (-1.35, -1.60, 6.25)], 0.22, segs=8), copper, col, 0.0, sharp_deg=45.0))

    # RIGHT (+X): Alchemical Fuel Spirits Intake (Gilded Brass/SunGold flange + Glowing Amber Spirit Atomizer Cistern)
    _add_pipe_port(parts, "AB5_FuelIn", (+2.00, -5.10, 1.75), -1.0, mats, col, brass, gold, ped_w=1.42)
    parts.append(_p("AB5_FuelValveBox", mp.bm_box((+2.00, -3.95, 1.80), (1.06, 0.96, 0.92)), brass, col, 0.012))
    mp.add_handwheel_valve(parts, "AB5_FuelWheel", (+2.70, -3.95, 1.80), "+X", 0.36, gold, brass, col)

    fx_c, fy_c = +2.35, -3.65
    parts.append(_p("AB5_FuelCisternBase", mp.bm_cylinder((fx_c, fy_c, 3.65), 0.78, 0.68, 14, "Z"), brass, col, 0.008))
    parts.append(_p("AB5_FuelCisternRingBot", mp.bm_tube_ring((fx_c, fy_c, 4.04), 0.82, 0.62, 0.16, 14, "Z"), gold, col, 0.0))
    parts.append(_p("AB5_FuelCisternCore", mp.bm_cylinder((fx_c, fy_c, 5.20), 0.50, 2.15, 14, "Z"), gold_glow, col, 0.0, sharp_deg=60.0))
    parts.append(_p(
        "AB5_FuelCisternGlass",
        mp.bm_open_cylinder((fx_c, fy_c, 5.35), 0.68, 2.50, 16, "Z"),
        glass,
        col,
        bevel=0.0,
        smooth=True,
        sharp_deg=60.0,
        recalc_normals=False,
    ))
    parts.append(_p("AB5_FuelCisternCap", mp.bm_cylinder((fx_c, fy_c, 6.72), 0.80, 0.36, 14, "Z", radius2=0.44), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_FuelCisternFeed", mp.bm_curved_pipe([(+2.00, -3.95, 2.25), (fx_c, fy_c, 3.35)], 0.24, segs=8), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_FuelInjectorPipe", mp.bm_curved_pipe([(fx_c, fy_c, 4.30), (+1.50, -3.45, 3.20), (+0.55, -3.30, 2.35)], 0.18, segs=8), gold, col, 0.0, sharp_deg=45.0))

    # Rear SH Steam Output Port (0.00, +5.10, 1.75) +Y
    _add_pipe_port(parts, "AB5_SteamOut", (0.00, +5.10, 1.75), +1.0, mats, col, brass, gold, ped_w=1.52)

    # 3. Main Domed Pressurized Alchemical Boiler Vessel (Z = 4.6..8.4m) + Side Heat-Recovery Tubes
    for sy in (-1.40, +0.60, +2.60):
        parts.append(_p(f"AB5_DrumSaddle_{sy:+.1f}", mp.bm_box((0.0, sy, 4.05), (4.50, 0.56, 1.35)), basalt, col, 0.018))

    parts.append(_p("AB5_MainVessel", mp.bm_cylinder((0.0, +0.65, 6.15), 2.15, 6.20, 20, "Y"), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_VesselFrontDome", mp.bm_cylinder((0.0, -2.65, 6.15), 2.08, 0.56, 18, "Y", radius2=1.42), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_VesselRearDome", mp.bm_cylinder((0.0, +3.95, 6.15), 1.42, 0.56, 18, "Y", radius2=2.08), mithril, col, 0.0, sharp_deg=45.0))
    for hy in (-2.25, -0.65, +0.95, +2.55, +3.65):
        parts.append(_p(f"AB5_VesselBand_{hy:+.2f}", mp.bm_tube_ring((0.0, hy, 6.15), 2.28, 2.12, 0.24, 18, "Y"), gold, col, 0.0, sharp_deg=45.0))

    # Front central pressure gauge + sight medallion on VesselFrontDome
    mp.add_pressure_gauge(parts, "AB5_MainGauge", (0.0, -2.96, 6.15), "-Y", 0.62, gold, cyan, iron, col)

    # Flanking Copper Thermal Recirculation Tubes (left & right flanks of main drum)
    for sx in (-1.0, 1.0):
        for ty in (-0.85, +0.65, +2.15):
            parts.append(_p(f"AB5_RecircTube_{sx:+.0f}_{ty:+.2f}", mp.bm_beam((sx * 2.45, ty, 3.35), (sx * 2.10, ty, 5.75), 0.20, 0.20), copper, col, 0.0))

    # 4. Ornate Central Brass Steam Dome + Twin Slender Fluted Exhaust Vents (Z = 8.3..10.25m) + Rear Downcomer
    parts.append(_p("AB5_SteamDome", mp.bm_cylinder((0.0, +0.85, 8.65), 1.08, 1.15, 16, "Z"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_SteamDomeCap", mp.bm_cylinder((0.0, +0.85, 9.42), 1.10, 0.44, 16, "Z", radius2=0.48), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("AB5_SteamDomeFinial", mp.bm_cylinder((0.0, +0.85, 9.88), 0.22, 0.56, 10, "Z", radius2=0.06), gold, col, 0.0))

    for sx in (-1.0, 1.0):
        parts.append(_p(f"AB5_VentBase_{sx:+.0f}", mp.bm_cylinder((sx * 1.85, +2.45, 7.65), 0.56, 1.20, 12, "Z", radius2=0.44), iron, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB5_VentShaft_{sx:+.0f}", mp.bm_cylinder((sx * 1.85, +2.45, 9.15), 0.42, 1.95, 12, "Z", radius2=0.36), mithril, col, 0.0, sharp_deg=45.0))
        parts.append(_p(f"AB5_VentCrown_{sx:+.0f}", mp.bm_tube_ring((sx * 1.85, +2.45, 10.18), 0.54, 0.30, 0.22, 12, "Z"), gold, col, 0.0, sharp_deg=45.0))

    # Rear SH Steam Collector Downcomer from SteamDome down to SteamOutput0 (0.00, +5.10, 1.75)
    parts.append(_p(
        "AB5_SteamCollector",
        mp.bm_curved_pipe(
            [(0.0, +0.85, 9.25), (0.0, +3.95, 8.85), (0.0, +4.48, 5.80), (0.0, +4.55, 1.75)],
            0.34,
            segs=12,
            collar_indices=[1, 2],
        ),
        brass,
        col,
        0.0,
        sharp_deg=45.0,
    ))

    _check_budget("SM_FF_AetherBoiler", parts, 12000)

    ucx_boxes = [
        ("UCX_SM_FF_AetherBoiler_01", (0.0, 0.0, 1.66), (7.90, 9.00, 3.32)),
        ("UCX_SM_FF_AetherBoiler_02", (0.0, +0.25, 5.90), (6.00, 8.20, 5.20)),
        ("UCX_SM_FF_AetherBoiler_03", (0.0, +1.60, 9.15), (4.60, 3.40, 2.20)),
    ]
    cam_loc = Vector((15.4, -16.6, 10.8))
    target = Vector((0.0, -0.1, 4.6))
    finalize_ao_and_export(
        mesh_name="SM_FF_AetherBoiler",
        parts=parts,
        ucx_boxes=ucx_boxes,
        ucx_bmeshes=ucx_bmeshes,
        export_col=col,
        mat_ucx=iron,
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=T5_BLEND_DIR / "SM_FF_AetherBoiler.blend",
        fbx_out=T5_EXPORT_DIR / "SM_FF_AetherBoiler.fbx",
        icon_256=None if skip_icons else (T5_ICON_DIR / "T_Icon_AetherBoiler_256.png"),
        icon_512=None if skip_icons else (T5_ICON_DIR / "T_Icon_AetherBoiler_512.png"),
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=AETHER_BOILER_SOCKETS,
        qa_out=T5_QA_DIR / "QA_SM_FF_AetherBoiler.png",
        include_ground_ao=True,
    )


# ===========================================================================
# 4. SM_FF_CondensingMithrilTurbine_Body + _Flywheel (Tier 6, Pathway A/C, <= 12,000 tris)
# ===========================================================================

def _make_condensing_mithril_body_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    ucx_out: list[tuple[str, bmesh.types.BMesh]] | None = None,
) -> list[bpy.types.Object]:
    basalt = mats["M_FF_DarkBasalt"]
    stone = mats["M_FF_DressedStone"]
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    copper = mats["M_FF_Copper"]
    patina = mats["M_FF_PatinaCopper"]
    gold = mats["M_FF_SunGold"]
    gold_glow = mats["MI_FF_SunGoldGlow"]
    cyan = mats["MI_FF_ArcaneCyanGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Corner Basalt Piers over foot_01..04 + Stepped Bedplate (matches Mithril footprint)
    for sname, (fx, fy, _fz) in CONDENSING_MITHRIL_SOCKETS:
        parts.append(_p(f"CMT_Pier_{sname}", mp.bm_frustum(0.0, 2.35, 0.60, 0.60, 0.46, 0.46, cx=fx, cy=fy), basalt, col, 0.02))
        parts.append(_p(f"CMT_PierCap_{sname}", mp.bm_box((fx, fy, 2.44), (0.98, 0.98, 0.20)), gold, col, 0.01))

    parts.append(_p("CMT_BasePlinth", mp.bm_box((0.0, 0.0, 0.48), (7.80, 8.70, 0.96)), basalt, col, 0.025))
    parts.append(_p("CMT_UpperDeck", mp.bm_box((0.0, 0.0, 1.06), (7.35, 8.25, 0.24)), stone, col, 0.02))

    # East catwalk railing (clear of flywheel at X=-2.60 and power mast at +3.10, +3.90)
    mp.add_catwalk_railing(
        parts,
        "CMT_Rail_EastS",
        [(+3.52, -3.95, 1.18), (+3.52, -2.04, 1.18)],
        iron,
        col,
        height=0.86,
        closed=False,
        ucx_out=ucx_out,
        ucx_mesh_name="SM_FF_CondensingMithrilTurbine_Body",
    )

    # 2. Front Steam Pipe Intake (0.00, -4.90, 1.75) -> Throttle Valve -> Overhead Steam Chest
    _add_pipe_port(parts, "CMT_SteamIn", (0.00, -4.90, 1.75), -1.0, mats, col, mithril, iron, ped_w=1.42)
    parts.append(_p("CMT_ThrottlePed", mp.bm_box((0.00, -2.65, 1.38), (1.14, 1.14, 0.56)), iron, col, 0.014))
    parts.append(_p("CMT_ThrottleBody", mp.bm_cylinder((0.00, -2.65, 1.85), 0.54, 1.08, 16, "Z"), brass, col, 0.008))
    parts.append(_p("CMT_ThrottleInRun", mp.bm_cylinder((0.00, -3.55, 1.75), 0.40, 1.85, 14, "Y"), mithril, col, 0.0, sharp_deg=45.0))
    mp.add_handwheel_valve(parts, "CMT_ThrottleWheel", (+0.76, -2.65, 1.85), "+X", 0.38, gold, brass, col)
    mp.add_pressure_gauge(parts, "CMT_ThrottleGauge", (-0.62, -2.65, 2.15), "-X", 0.34, gold, gold_glow, iron, col)

    parts.append(_p(
        "CMT_RiserPipe",
        mp.bm_curved_pipe(
            [(0.00, -2.65, 2.30), (0.00, -2.65, 4.15), (0.00, -1.55, 4.30), (0.00, -0.82, 4.25)],
            0.32,
            segs=10,
            collar_indices=[1, 2],
        ),
        brass,
        col,
        0.0,
        sharp_deg=45.0,
    ))
    parts.append(_p("CMT_SteamChest", mp.bm_box((0.00, -0.90, 4.15), (0.86, 0.88, 0.84)), gold, col, 0.014))

    # 3. Compound Horizontal Mithril Turbine Barrel + Dynamo along X (Y=+0.20, Z=3.10)
    ax_y, ax_z = +0.20, 3.10
    parts.append(_p("CMT_LPCasing", mp.bm_cylinder((-0.65, ax_y, ax_z), 1.82, 2.20, 20, "X"), mithril, col, 0.0, sharp_deg=45.0))
    for rx in (-1.52, -0.65, +0.22):
        parts.append(_p(f"CMT_LPRib_{rx:.2f}", mp.bm_tube_ring((rx, ax_y, ax_z), 1.95, 1.76, 0.20, 18, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_HPCasing", mp.bm_cylinder((+1.00, ax_y, ax_z), 1.30, 1.32, 18, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_HPBand", mp.bm_tube_ring((+1.00, ax_y, ax_z), 1.42, 1.26, 0.20, 16, "X"), gold, col, 0.0, sharp_deg=45.0))

    # Dynamo Stator Hall (+X end)
    parts.append(_p("CMT_DynamoShell", mp.bm_cylinder((+2.48, ax_y, ax_z), 1.44, 1.62, 18, "X"), iron, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_DynamoBand", mp.bm_tube_ring((+2.48, ax_y, ax_z), 1.54, 1.40, 0.26, 16, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_DynamoCopperBand", mp.bm_tube_ring((+2.02, ax_y, ax_z), 1.50, 1.38, 0.30, 16, "X"), copper, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_DynamoCoreGlow", mp.bm_tube_ring((+3.28, ax_y, ax_z), 1.08, 0.70, 0.14, 16, "X"), gold_glow, col, 0.0))
    parts.append(_p("CMT_DynamoEndRim", mp.bm_tube_ring((+3.32, ax_y, ax_z), 1.38, 1.08, 0.14, 16, "X"), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_DynamoEndHub", mp.bm_cylinder((+3.34, ax_y, ax_z), 0.70, 0.20, 14, "X", radius2=0.44), mithril, col, 0.0, sharp_deg=45.0))

    parts.append(_p("CMT_Cradle_LP", mp.bm_box((-0.65, ax_y, 1.42), (1.92, 2.50, 0.62)), basalt, col, 0.02))
    parts.append(_p("CMT_Cradle_Dyn", mp.bm_box((+2.48, ax_y, 1.48), (1.40, 2.06, 0.74)), basalt, col, 0.02))

    # Drive Shaft through Flywheel Mount (-2.60, +0.20, 3.10) to outboard bearing at X=-3.45
    parts.append(_p("CMT_DriveShaft", mp.bm_cylinder((-2.50, ax_y, ax_z), 0.28, 2.25, 14, "X"), mithril, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_OutboardPier", mp.bm_box((-3.45, ax_y, 2.02), (0.62, 1.42, 1.75)), stone, col, 0.02))
    parts.append(_p("CMT_OutboardBearing", mp.bm_cylinder((-3.45, ax_y, ax_z), 0.44, 0.60, 12, "X"), gold, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_InboardBearing", mp.bm_cylinder((-1.78, ax_y, ax_z), 0.48, 0.42, 12, "X"), gold, col, 0.0, sharp_deg=45.0))

    # 4. DISTINCT CLOSED-LOOP RIBBED SURFACE CONDENSER HOUSING on UE -Y / Blender +Y side feeding CondensateOutput0 (0, +4.90, 1.75)
    cy_cond, cz_cond = +2.85, 2.95
    # Heavy basalt saddles supporting the horizontal copper condenser drum
    for sx in (-1.65, 0.0, +1.25):
        parts.append(_p(f"CMT_CondSaddle_{sx:+.2f}", mp.bm_box((sx, cy_cond, 1.48), (0.52, 2.15, 0.64)), basalt, col, 0.015))
    # Main horizontal surface condenser shell (PatinaCopper body + 8 proud Copper/Brass cooling radiator ribs)
    parts.append(_p("CMT_CondShell", mp.bm_cylinder((-0.25, cy_cond, cz_cond), 1.24, 4.45, 18, "X"), patina, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_CondEndW", mp.bm_cylinder((-2.56, cy_cond, cz_cond), 1.18, 0.24, 16, "X", radius2=0.82), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_CondEndE", mp.bm_cylinder((+2.06, cy_cond, cz_cond), 0.82, 0.24, 16, "X", radius2=1.18), brass, col, 0.0, sharp_deg=45.0))
    for rx in (-2.05, -1.55, -1.05, -0.55, -0.05, +0.45, +0.95, +1.45):
        parts.append(_p(f"CMT_CondFin_{rx:+.2f}", mp.bm_tube_ring((rx, cy_cond, cz_cond), 1.46, 1.20, 0.10, 18, "X"), copper, col, 0.0, sharp_deg=45.0))

    # Glowing Cyan Condensate Sight-Level Strip on the rear (+Y) condenser face (proud of shell, zero Z-fighting!)
    parts.append(_p("CMT_CondLevelFrame", mp.bm_box((-0.25, cy_cond + 1.26, cz_cond + 0.10), (1.90, 0.18, 0.42)), iron, col, 0.008))
    parts.append(_p("CMT_CondLevelGlow", mp.bm_box((-0.25, cy_cond + 1.35, cz_cond + 0.10), (1.62, 0.08, 0.20)), cyan, col, 0.0))

    # Twin Sweeping Overhead Exhaust Crossover Ducts ducting spent steam from LP Turbine Barrel into Condenser Shell
    for sx in (-1.15, +0.25):
        parts.append(_p(
            f"CMT_ExhaustDuct_{sx:+.2f}",
            mp.bm_curved_pipe(
                [(sx, ax_y + 0.45, ax_z + 1.55), (sx, +1.45, 5.45), (sx, cy_cond, 4.95), (sx, cy_cond, cz_cond + 1.12)],
                0.42,
                segs=12,
                collar_indices=[1, 2],
            ),
            copper,
            col,
            0.0,
            sharp_deg=45.0,
        ))
    # Top brass condensate deaerator dome & twin relief valves above condenser drum (Z = 4.2..5.5m)
    parts.append(_p("CMT_CondDome", mp.bm_cylinder((-0.45, cy_cond, 4.45), 0.62, 0.72, 14, "Z", radius2=0.44), brass, col, 0.0, sharp_deg=45.0))
    parts.append(_p("CMT_CondDomeCap", mp.bm_tube_ring((-0.45, cy_cond, 4.86), 0.56, 0.34, 0.16, 14, "Z"), gold, col, 0.0, sharp_deg=45.0))

    # Rear Condensate Sump & Discharge Port at exact CondensateOutput0 (0.00, +4.90, 1.75) +Y
    parts.append(_p("CMT_CondSump", mp.bm_box((0.0, +3.72, 1.82), (1.42, 0.96, 1.10)), brass, col, 0.012))
    _add_pipe_port(parts, "CMT_CondOut", (0.00, +4.90, 1.75), +1.0, mats, col, copper, brass, ped_w=1.46)

    # 5. Grounded Mithril & Gold Power Mast at exact (+3.10, +3.90, 6.20)
    px, py, pz = +3.10, +3.90, 6.20
    parts.append(_p("CMT_PowPlinth", mp.bm_frustum(0.0, 1.80, 0.56, 0.56, 0.42, 0.42, cx=px, cy=py), basalt, col, 0.02))
    parts.append(_p("CMT_PowMast", mp.bm_box((px, py, 3.75), (0.34, 0.34, 4.30)), mithril, col, 0.014))
    parts.append(_p("CMT_PowBrace", mp.bm_beam((+2.48, +1.30, 3.10), (px, py, 3.45), 0.22, 0.22), iron, col, 0.01))
    parts.append(_p("CMT_PowCollar", mp.bm_box((px, py, pz - 0.34), (0.56, 0.56, 0.16)), gold, col, 0.01))
    parts.append(_p("CMT_PowInsulator", mp.bm_cylinder((px, py, pz - 0.14), 0.26, 0.26, 12, "Z"), gold_glow, col, 0.0))
    parts.append(_p("CMT_PowTerminal", mp.bm_cylinder((px, py, pz + 0.06), 0.16, 0.24, 10, "Z"), gold, col, 0.0))

    return parts


def _make_condensing_mithril_flywheel_parts(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Build SM_FF_CondensingMithrilTurbine_Flywheel centered at (0,0,0), Roll spin around X."""
    mithril = mats["M_FF_MithrilSteel"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    parts: list[bpy.types.Object] = []

    parts.append(_p("CMFT_WheelCore", mp.bm_spoked_wheel((0.0, 0.0, 0.0), "X", 2.02, 0.36, 0.46, spoke_count=8, spoke_r=0.08, segs=18), mithril, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CMFT_CopperTire", mp.bm_tube_ring((0.0, 0.0, 0.0), 2.10, 1.92, 0.28, 18, "X"), copper, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CMFT_GoldInnerRing", mp.bm_tube_ring((0.0, 0.0, 0.0), 1.48, 1.36, 0.18, 16, "X"), gold, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CMFT_BrassHubCollar", mp.bm_tube_ring((0.0, 0.0, 0.0), 0.62, 0.36, 0.42, 14, "X"), brass, col, bevel=0.0, sharp_deg=45.0))
    parts.append(_p("CMFT_CounterWeight", mp.bm_box((0.0, 0.0, -1.32), (0.30, 0.90, 0.46)), iron, col, bevel=0.012))
    parts.append(_p("CMFT_CrankPin", mp.bm_cylinder((-0.24, +0.96, 0.0), 0.18, 0.30, 12, "X"), gold, col, bevel=0.0, sharp_deg=45.0))
    return parts


def build_condensing_mithril_turbine(skip_icons: bool = False) -> None:
    """Condensing Mithril Turbine (Body + Flywheel, 600 MW + 288 m3/min Warm Condensate)."""
    # 1. Body
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_body = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    ucx_bmeshes: list[tuple[str, bmesh.types.BMesh]] = []
    body_parts = _make_condensing_mithril_body_parts(mats, col_body, ucx_out=ucx_bmeshes)
    body_tris = _check_budget("SM_FF_CondensingMithrilTurbine_Body", body_parts, 10200)

    ucx_body = [
        ("UCX_SM_FF_CondensingMithrilTurbine_Body_01", (0.0, 0.0, 0.59), (7.80, 8.70, 1.18)),
        ("UCX_SM_FF_CondensingMithrilTurbine_Body_02", (0.0, +0.20, 3.15), (6.40, 4.40, 4.00)),
        ("UCX_SM_FF_CondensingMithrilTurbine_Body_03", (-0.25, +2.90, 3.05), (5.20, 3.20, 3.70)),
        ("UCX_SM_FF_CondensingMithrilTurbine_Body_04", (+3.10, +3.90, 3.10), (0.95, 0.95, 6.20)),
    ]
    cam_loc = Vector((14.6, -15.0, 10.0))
    target = Vector((-0.1, +0.3, 3.2))
    finalize_ao_and_export(
        mesh_name="SM_FF_CondensingMithrilTurbine_Body",
        parts=body_parts,
        ucx_boxes=ucx_body,
        ucx_bmeshes=ucx_bmeshes,
        export_col=col_body,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=cam_loc,
        target=target,
        lights=MACHINE_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_CondensingMithrilTurbine_Body.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_CondensingMithrilTurbine_Body.fbx",
        cam_lens=40.0,
        texels_per_meter=0.38,
        sockets=CONDENSING_MITHRIL_SOCKETS,
        include_ground_ao=True,
    )

    # 2. Flywheel
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_fly = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    fly_parts = _make_condensing_mithril_flywheel_parts(mats, col_fly)
    fly_tris = _check_budget("SM_FF_CondensingMithrilTurbine_Flywheel", fly_parts, 2500)
    if body_tris + fly_tris > 12000:
        raise RuntimeError(f"Condensing Mithril Turbine combined tris exceed 12k: {body_tris + fly_tris}")
    finalize_ao_and_export(
        mesh_name="SM_FF_CondensingMithrilTurbine_Flywheel",
        parts=fly_parts,
        ucx_boxes=[],
        export_col=col_fly,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((5.8, -5.8, 3.0)),
        target=Vector((0.0, 0.0, 0.0)),
        lights=MACHINE_LIGHTS,
        blend_out=T6_BLEND_DIR / "SM_FF_CondensingMithrilTurbine_Flywheel.blend",
        fbx_out=T6_EXPORT_DIR / "SM_FF_CondensingMithrilTurbine_Flywheel.fbx",
        cam_lens=42.0,
        texels_per_meter=0.50,
        include_ground_ao=False,
        ao_max_dist=0.75,
    )

    # 3. Composite scene for icon + 3-angle QA strip showing Body + Flywheel mounted at exact (-2.60, +0.20, 3.10)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_comp = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    for o in _make_condensing_mithril_body_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.38, True)
        mp.apply_weighted_normals(o)
        o.name = f"SM_Comp_Body_{o.name}"
    for o in _make_condensing_mithril_flywheel_parts(mats, col_comp):
        mp.apply_box_uv(o.data, 0.50, True)
        mp.apply_weighted_normals(o)
        o.rotation_euler.x = math.radians(18.0)
        o.location = CONDENSING_MITHRIL_FLYWHEEL_MOUNT
        o.name = f"SM_Comp_Fly_{o.name}"

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 40.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in MACHINE_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    SCRATCH_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    comp_blend = SCRATCH_BLEND_DIR / "Composite_CondensingMithrilTurbine.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(comp_blend))
    if not skip_icons:
        toolkit.cmd_render_icon(
            comp_blend,
            T6_ICON_DIR / "T_Icon_CondensingMithrilTurbine_256.png",
            T6_ICON_DIR / "T_Icon_CondensingMithrilTurbine_512.png",
        )
    mp.render_qa_sheet(comp_blend, T6_QA_DIR / "QA_SM_FF_CondensingMithrilTurbine.png", cam_loc, target, cam_lens=40.0)


BUILDERS = {
    "steam_superheater": build_steam_superheater,
    "desuperheater": build_desuperheater,
    "aether_boiler": build_aether_boiler,
    "condensing_mithril_turbine": build_condensing_mithril_turbine,
}


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in raw_argv:
        raw_argv = raw_argv[raw_argv.index("--") + 1 :]
    else:
        raw_argv = []

    ap = argparse.ArgumentParser(description="Build FantisFactory Steam Expansion Pathway A/C assets.")
    ap.add_argument("--only", nargs="+", choices=sorted(BUILDERS.keys()), help="Build only specified asset IDs")
    ap.add_argument("--skip-icons", action="store_true", help="Skip 256/512 icon renders")
    args = ap.parse_args(raw_argv)

    targets = args.only if args.only else list(BUILDERS.keys())
    for key in targets:
        print(f"\n=== Building Steam Expansion Asset: {key} ===")
        BUILDERS[key](skip_icons=args.skip_icons)
    print("\nAll requested Steam Expansion Pathway A/C assets built, AO-baked, validated, and exported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
