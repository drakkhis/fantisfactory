#!/usr/bin/env python3
"""
Blender 5.3.0 Option A Railway Pack Builder (TRELLIS.2 img2mesh + Hybrid Spline Track).

Assembles aligned, decimated, UV1-lightmapped, UCX-ready meshes & packed 2K DX PBR maps:
  1. SM_FF_RunedLocomotive_Body         (BP_Locomotive_C, <= 12k tris)
  2. SM_FF_FreightCarriage_Body          (BP_FreightWagon_C flatcar, <= 6k tris)
  3. SM_FF_FreightCargoCrate             (SM_Freight_Cargo: Z[+2.54..+7.10], <= 7k tris)
  4. SM_FF_FreightCargoTank              (SM_Freight_Fuel:  Z[+2.58..+7.74], <= 7k tris)
  5. SM_FF_ArcaneBlockSemaphore_{R,L}    (Build_RailroadBlockSignal_C, M_FF_EmberGlow crystal slot, <= 5k tris)
  6. SM_FF_ArcanePathSemaphore_{R,L}     (Build_RailroadPathSignal_C, astrolabe crown + M_FF_EmberGlow crystal, <= 5k tris)
  7. SM_FF_RunedRailTrack                (Build_RailroadTrack_C LOD0..LOD2, gauge Y=+-0.78m Z=1.35m, <= 5k tris)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t6_railways_img2mesh.py
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

PILOT_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "temp" / "tier06_railways" / "pilot"
TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "tier06_railways"
RAIL_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "runed_rail_track"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier06" / "railways"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "tier06" / "qa"

REF_RAIL_DIR = REPO_ROOT / "assets" / "reference_models" / "by_tier" / "tier06" / "Transportation_Traversal"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((22.0, -24.0, 26.0)), 18000.0, 14.0),
    ("Studio_Fill_Light", Vector((-20.0, -16.0, 14.0)), 8000.0, 16.0),
    ("Studio_Rim_Light", Vector((-16.0, 22.0, 20.0)), 11000.0, 14.0),
]


# ---------------------------------------------------------------------------
# Texture Packing Helpers
# ---------------------------------------------------------------------------

def pack_img2mesh_pbr_sets() -> dict[str, tuple[Path, Path, Path]]:
    """Convert raw img2mesh PNG outputs into UE-ready 2048x2048 BaseColor, NormalDX, ORM(R=AO,G=Rough,B=Metal)."""
    TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = {
        "M_FF_RailLoco": ("01_locomotive_trellis2", "T_FF_RailLoco"),
        "M_FF_RailFreight": ("02_freight_car_trellis2", "T_FF_RailFreight"),
        "M_FF_RailFluidTank": ("03_fluid_car_trellis2", "T_FF_RailFluidTank"),
        "M_FF_RailSignal": ("04_signal_trellis2", "T_FF_RailSignal"),
    }
    resolved: dict[str, tuple[Path, Path, Path]] = {}
    for mat_name, (src_stem, tex_prefix) in specs.items():
        bc_src = PILOT_DIR / f"{src_stem}_BaseColor.png"
        nx_src = PILOT_DIR / f"{src_stem}_Normal.png"
        rg_src = PILOT_DIR / f"{src_stem}_Roughness.png"
        mt_src = PILOT_DIR / f"{src_stem}_Metallic.png"
        ao_src = PILOT_DIR / f"{src_stem}_AO.png"
        for p in (bc_src, nx_src, rg_src, mt_src, ao_src):
            if not p.exists():
                raise FileNotFoundError(f"Missing extracted img2mesh texture: {p}")

        bc_out = TEX_OUT_DIR / f"{tex_prefix}_BaseColor.png"
        nx_out = TEX_OUT_DIR / f"{tex_prefix}_NormalDX.png"
        orm_out = TEX_OUT_DIR / f"{tex_prefix}_ORM.png"

        with Image.open(bc_src) as im_bc:
            im_bc = im_bc.convert("RGB")
            w, h = im_bc.size
            im_bc.save(bc_out, format="PNG")
        with Image.open(nx_src) as im_nx:
            im_nx.convert("RGB").resize((w, h), Image.Resampling.LANCZOS).save(nx_out, format="PNG")
        with (
            Image.open(ao_src) as im_ao,
            Image.open(rg_src) as im_rg,
            Image.open(mt_src) as im_mt,
        ):
            r_ao = np.asarray(im_ao.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            g_rg = np.asarray(im_rg.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            b_mt = np.asarray(im_mt.convert("L").resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)
            orm = np.stack([r_ao, g_rg, b_mt], axis=-1)
            Image.fromarray(orm, mode="RGB").save(orm_out, format="PNG")

        resolved[mat_name] = (bc_out, nx_out, orm_out)
        print(f"[OK] Packed 2K DX PBR set {tex_prefix} -> {TEX_OUT_DIR}")
    return resolved


def regenerate_runed_rail_track_textures() -> None:
    """Refresh 1024x1024 periodic track atlas with dark basalt ballast + weathered oak ties + cyan conduit."""
    from PIL import ImageFilter  # noqa: F401

    size = 1024
    tex_ue = REPO_ROOT / "assets" / "textures" / "ue_ready"
    tex_custom = REPO_ROOT / "assets" / "textures" / "custom"

    def _load(path: Path) -> np.ndarray:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGB").resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0

    # Rich dark basalt cobblestone ballast matching 09_straight_rail_segment
    st_bc = _load(tex_ue / "cobblestone_01" / "T_cobblestone_01_BaseColor.png")
    st_n = _load(tex_ue / "cobblestone_01" / "T_cobblestone_01_NormalDX.png")
    st_orm = _load(tex_ue / "cobblestone_01" / "T_cobblestone_01_ORM.png")

    oak_bc = _load(tex_custom / "wood_roller_belt" / "T_FF_WarmOak_BC.png")
    oak_n = _load(tex_custom / "timber_planks" / "T_FF_TimberPlanks_NormalDX.png")
    oak_orm = _load(tex_custom / "timber_planks" / "T_FF_TimberPlanks_ORM.png")
    # 90 deg CCW rotation with DX (-Y) vector transform
    oak_bc = np.rot90(oak_bc, k=1)
    oak_orm = np.rot90(oak_orm, k=1)
    oak_nr = np.rot90(oak_n, k=1).copy()
    nx_p = oak_nr[..., 1].copy()
    ny_p = 1.0 - oak_nr[..., 0]
    oak_nr[..., 0], oak_nr[..., 1] = nx_p, ny_p
    oak_n = oak_nr

    mi_bc = _load(tex_ue / "Metal055A" / "T_Metal055A_BaseColor.png")
    mi_n = _load(tex_ue / "Metal055A" / "T_Metal055A_NormalDX.png")
    mi_orm = _load(tex_ue / "Metal055A" / "T_Metal055A_ORM.png")

    ir_bc = _load(tex_custom / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png")
    ir_n = _load(tex_custom / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png")
    ir_orm = _load(tex_custom / "wrought_iron" / "T_FF_WroughtIron_ORM.png")

    br_bc = _load(tex_custom / "brass" / "T_FF_Brass_BaseColor.png")
    br_n = _load(tex_custom / "brass" / "T_FF_Brass_NormalDX.png")
    br_orm = _load(tex_custom / "brass" / "T_FF_Brass_ORM.png")

    xx = np.arange(size, dtype=np.float32)[None, :]
    yy = np.arange(size, dtype=np.float32)[:, None]
    u = xx / float(size)
    v_uv = 1.0 - (yy / float(size))

    # V in [0.00..0.25]: Dark crushed basalt ballast
    bc_rgb = np.clip(st_bc * 0.56, 0.04, 0.42)
    ndx = st_n.copy()
    ao = np.clip(st_orm[..., 0], 0.45, 1.0)
    rough = np.clip(st_orm[..., 1], 0.62, 0.94)
    metal = np.clip(st_orm[..., 2], 0.0, 0.04)
    emissive = np.zeros((size, size), dtype=np.float32)

    # V in [0.25..0.45]: Aged dark timber cross-ties
    m_oak = (v_uv >= 0.25) & (v_uv < 0.45)
    bc_rgb = np.where(m_oak[:, :, None], np.clip(oak_bc * 0.58, 0.04, 0.42), bc_rgb)
    ndx = np.where(m_oak[:, :, None], oak_n, ndx)
    ao = np.where(m_oak, np.clip(oak_orm[..., 0], 0.48, 1.0), ao)
    rough = np.where(m_oak, np.clip(oak_orm[..., 1], 0.52, 0.90), rough)
    metal = np.where(m_oak, 0.02, metal)

    # V in [0.45..0.62]: Burnished mithril-steel rail head
    m_rail = (v_uv >= 0.45) & (v_uv < 0.62)
    rail_tint = np.clip(mi_bc * np.array([0.82, 0.88, 0.96], dtype=np.float32)[None, None, :], 0.16, 0.78)
    bc_rgb = np.where(m_rail[:, :, None], rail_tint, bc_rgb)
    ndx = np.where(m_rail[:, :, None], mi_n, ndx)
    ao = np.where(m_rail, np.clip(mi_orm[..., 0], 0.65, 1.0), ao)
    rough = np.where(m_rail, np.clip(0.18 + (mi_orm[..., 1] - 0.4) * 0.14, 0.12, 0.30), rough)
    metal = np.where(m_rail, 0.95, metal)

    # V in [0.62..0.78]: Dark forged iron rail web & tie plates
    m_iron = (v_uv >= 0.62) & (v_uv < 0.78)
    bc_rgb = np.where(m_iron[:, :, None], np.clip(ir_bc * 0.74, 0.04, 0.30), bc_rgb)
    ndx = np.where(m_iron[:, :, None], ir_n, ndx)
    ao = np.where(m_iron, np.clip(ir_orm[..., 0], 0.55, 1.0), ao)
    rough = np.where(m_iron, np.clip(ir_orm[..., 1], 0.34, 0.62), rough)
    metal = np.where(m_iron, 0.88, metal)

    # V in [0.78..0.90]: Aged bronze-brass rail clamps & sleepers straps
    m_brass = (v_uv >= 0.78) & (v_uv < 0.90)
    bc_rgb = np.where(m_brass[:, :, None], np.clip(br_bc * np.array([0.92, 0.84, 0.66]), 0.14, 0.74), bc_rgb)
    ndx = np.where(m_brass[:, :, None], br_n, ndx)
    ao = np.where(m_brass, np.clip(br_orm[..., 0], 0.62, 1.0), ao)
    rough = np.where(m_brass, np.clip(0.24 + (br_orm[..., 1] - 0.4) * 0.18, 0.16, 0.36), rough)
    metal = np.where(m_brass, 0.92, metal)

    # V in [0.90..1.00]: Arcane Third-Rail conduit (forged iron borders + glowing cyan core strip)
    m_third = v_uv >= 0.90
    bc_rgb = np.where(m_third[:, :, None], np.clip(ir_bc * 0.58, 0.03, 0.24), bc_rgb)
    ndx = np.where(m_third[:, :, None], ir_n, ndx)
    rough = np.where(m_third, 0.42, rough)
    metal = np.where(m_third, 0.86, metal)

    m_rune_strip = (v_uv >= 0.925) & (v_uv <= 0.975)
    u_glyph = (np.sin(2.0 * np.pi * u * 6.0) > -0.35) | (np.abs(v_uv - 0.950) < 0.010)
    m_rune = m_rune_strip & u_glyph
    bc_rgb = np.where(m_rune[:, :, None], np.array([0.08, 0.74, 1.00], dtype=np.float32), bc_rgb)
    ndx = np.where(m_rune[:, :, None], np.array([0.5, 0.5, 1.0], dtype=np.float32), ndx)
    rough = np.where(m_rune, 0.18, rough)
    metal = np.where(m_rune, 0.25, metal)
    emissive = np.where(m_rune, 0.72, emissive)

    RAIL_TEX_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(np.round(bc_rgb * 255.0), 0, 255).astype(np.uint8), mode="RGB").save(RAIL_TEX_DIR / "T_FF_RunedRailTrack_BC.png")
    Image.fromarray(np.clip(np.round(ndx * 255.0), 0, 255).astype(np.uint8), mode="RGB").save(RAIL_TEX_DIR / "T_FF_RunedRailTrack_N.png")
    mreo = np.stack([
        np.clip(np.round(metal * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(rough * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(emissive * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(ao * 255.0), 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(mreo, mode="RGBA").save(RAIL_TEX_DIR / "T_FF_RunedRailTrack_MREO.png")
    print(f"[OK] Refreshed 1024x1024 dark basalt Runed Rail Track atlas -> {RAIL_TEX_DIR}")


# ---------------------------------------------------------------------------
# Blender Mesh & Scene Helpers
# ---------------------------------------------------------------------------

def _mesh_verts_np(obj: bpy.types.Object) -> np.ndarray:
    n = len(obj.data.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", arr)
    return arr.reshape((n, 3))


def _bounds(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    v = _mesh_verts_np(obj)
    return Vector(v.min(axis=0).tolist()), Vector(v.max(axis=0).tolist())


def _open_clean_scene(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> tuple[bpy.types.Collection, bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    export_col = toolkit._get_or_create_collection("Export_Model")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    rig_col = toolkit._get_or_create_collection("Studio_Icon_Rig")

    scene = bpy.context.scene
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.view_settings.view_transform = "AgX"

    cam_data = bpy.data.cameras.new("Studio_Icon_Camera")
    cam = bpy.data.objects.new("Studio_Icon_Camera", cam_data)
    toolkit._link_exclusively(cam, rig_col)
    scene.camera = cam

    for lname, loc, energy, lsize in STD_LIGHTS:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = lsize
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        toolkit._point_at(lo, Vector((0, 0, 3.0)))
        toolkit._link_exclusively(lo, rig_col)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.35, 0.37, 0.40, 1.0)
        bg.inputs["Strength"].default_value = 0.95

    mats: dict[str, bpy.types.Material] = {}
    for mat_name, (bc, nx, orm) in pbr_sets.items():
        mats[mat_name] = toolkit._build_pbr_material_from_paths(mat_name, bc, nx, orm)
    for base_name in ("M_FF_WroughtIron", "M_FF_Brass", "M_FF_DarkBasalt"):
        if base_name in toolkit.CUSTOM_STARTER_MATERIALS:
            bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS[base_name]
            mats[base_name] = toolkit._build_pbr_material_from_paths(base_name, bc, nx, orm)
    sg_dir = REPO_ROOT / "assets" / "textures" / "custom" / "sungold"
    mats["M_FF_SunGold"] = toolkit._build_pbr_material_from_paths(
        "M_FF_SunGold",
        sg_dir / "T_FF_SunGold_BaseColor.png",
        sg_dir / "T_FF_SunGold_NormalDX.png",
        sg_dir / "T_FF_SunGold_ORM.png",
    )
    mats.update(mp.ensure_cistern_fluid_materials())
    mats["MI_FF_ArcaneCyanGlow"] = mp._ensure_emissive_material(
        "MI_FF_ArcaneCyanGlow", (0.02, 0.09, 0.14, 1.0), 0.24, (0.06, 0.62, 0.98, 1.0), 3.6
    )
    mats["M_FF_EmberGlow"] = mp._ensure_emissive_material(
        "M_FF_EmberGlow", (0.08, 0.025, 0.008, 1.0), 0.72, (0.12, 0.90, 0.30, 1.0), 6.0
    )
    return export_col, ref_col, mats


def _import_glb_baked(glb_path: Path, name: str, col: bpy.types.Collection) -> bpy.types.Object:
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    bpy.context.view_layer.update()
    not_exp = bpy.data.collections.get("glTF_not_exported")
    not_exp_objs = set(not_exp.objects) if not_exp else set()
    new_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    meshes = [
        o for o in new_objs
        if o.type == "MESH" and o not in not_exp_objs and not o.name.startswith("Icosphere")
    ]
    if not meshes:
        raise RuntimeError(f"No scene meshes imported from {glb_path}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.hide_set(False)
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.convert(target="MESH")
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()

    obj = meshes[0]
    obj.name = name
    obj.data.name = name
    for o in new_objs:
        if o != obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()
    toolkit._link_exclusively(obj, col)
    return obj


def _assign_single_material(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0


def _pca_yaw_and_level(obj: bpy.types.Object, force_upright: bool = True) -> None:
    """Align major horizontal XY axis -> X, and flatten bottom-wheel/base plane to Z=const."""
    v = _mesh_verts_np(obj)
    xy = v[:, :2] - v[:, :2].mean(axis=0)
    _, evecs = np.linalg.eigh(np.cov(xy.T))
    ang = float(np.arctan2(evecs[1, 1], evecs[0, 1]))
    obj.data.transform(Matrix.Rotation(-ang, 4, "Z"))

    if not force_upright:
        return
    v = _mesh_verts_np(obj)
    x0, x1 = float(v[:, 0].min()), float(v[:, 0].max())
    bx, bz = [], []
    for i in range(1, 9):
        xa = x0 + (x1 - x0) * (i / 10.0)
        xb = x0 + (x1 - x0) * ((i + 1) / 10.0)
        sub = v[(v[:, 0] >= xa) & (v[:, 0] < xb)]
        if len(sub) > 30:
            bx.append(0.5 * (xa + xb))
            bz.append(float(np.percentile(sub[:, 2], 2)))
    if len(bx) >= 3:
        slope_x = float(np.polyfit(bx, bz, 1)[0])
        pitch = math.atan(slope_x)
        obj.data.transform(Matrix.Rotation(pitch, 4, "Y"))

    v = _mesh_verts_np(obj)
    yspan = float(v[:, 1].max() - v[:, 1].min())
    ny = v[v[:, 1] < -0.15 * yspan]
    py = v[v[:, 1] > +0.15 * yspan]
    if len(ny) > 50 and len(py) > 50:
        roll = math.atan2(float(np.percentile(py[:, 2], 2)) - float(np.percentile(ny[:, 2], 2)), max(0.5 * yspan, 1e-4))
        obj.data.transform(Matrix.Rotation(-roll, 4, "X"))


def _decimate_preserve_uv(obj: bpy.types.Object, target_tris: int) -> int:
    cur_tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if cur_tris <= target_tris:
        return cur_tris
    dec = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = float(target_tris) / float(cur_tris)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def _bisect_keep_half(
    obj: bpy.types.Object,
    z_split: float,
    keep_upper: bool,
    cap_uv: tuple[float, float],
) -> None:
    """Slice mesh cleanly along Z = z_split, cap cut face with dark-iron UV coordinates, preserve existing UVs."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.active
    orig_faces = set(bm.faces)

    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res = bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        dist=1e-5,
        plane_co=(0.0, 0.0, z_split),
        plane_no=(0.0, 0.0, 1.0),
        clear_inner=keep_upper,
        clear_outer=not keep_upper,
    )
    cut_edges = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)

    # Set clean dark-iron UV on newly created fill faces so no texture stretch occurs on underside/deck
    if uv_layer is not None:
        for f in bm.faces:
            if f not in orig_faces:
                f.smooth = False
                for lp in f.loops:
                    lp[uv_layer].uv = cap_uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _create_uv_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    smooth: bool = True,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    obj = mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=0.0,
        bevel_segments=0,
        smooth=smooth,
        sharp_angle_deg=45.0,
        recalc_normals=recalc_normals,
    )
    if len(obj.data.uv_layers) == 0:
        uv0 = obj.data.uv_layers.new(name="UVMap")
        uv0.active = True
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    else:
        obj.data.uv_layers[0].name = "UVMap"
    return obj


def _finalize_img2mesh_hero(
    mesh_name: str,
    parts: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    cam_loc: Vector,
    target: Vector,
    blend_out: Path,
    fbx_out: Path,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    cam_lens: float = 42.0,
    qa_out: Path | None = None,
    ghost_obj: bpy.types.Object | None = None,
    extra_context_objs: list[bpy.types.Object] | None = None,
) -> None:
    """Join parts PRESERVING UVMap (UV0), create Lightmap UV1, add UCX, export FBX, render icons & QA."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.data.uv_layers[0].name = "UVMap"
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    hero.data.transform(hero.matrix_world)
    hero.matrix_world = Matrix.Identity(4)

    # Keep UVMap (UV0) untouched; add & unwrap Lightmap (UV1)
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

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    bmin, bmax = _bounds(hero)
    ext = bmax - bmin
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(
        f"[OK] {mesh_name}: tris={tris}, size=({ext.x:.2f} x {ext.y:.2f} x {ext.z:.2f}), "
        f"min=({bmin.x:.2f}, {bmin.y:.2f}, {bmin.z:.2f}), max=({bmax.x:.2f}, {bmax.y:.2f}, {bmax.z:.2f}), "
        f"mats={len(hero.data.materials)}, uvs={[u.name for u in hero.data.uv_layers]}",
        flush=True,
    )

    ghost_name = ghost_obj.name if ghost_obj is not None else None
    extra_names = [eo.name for eo in extra_context_objs] if extra_context_objs else None

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    if toolkit.cmd_validate_export(blend_out, fbx_out) != 0:
        raise RuntimeError(f"FBX export validation failed for {mesh_name}")

    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)

    if qa_out is not None:
        _render_4panel_with_overlay(blend_out, qa_out, cam_loc, target, cam_lens, ghost_name=ghost_name, extra_names=extra_names)


def _render_4panel_with_overlay(
    blend_path: Path,
    qa_out: Path,
    cam_loc: Vector,
    target: Vector,
    cam_lens: float,
    ghost_name: str | None = None,
    extra_names: list[str] | None = None,
) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False
    cam = bpy.data.objects["Studio_Icon_Camera"]
    scene.camera = cam

    world = scene.world
    if world and world.use_nodes:
        nt = world.node_tree
        bg = nt.nodes.get("Background")
        out_w = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        if bg is not None and out_w is not None:
            lp = nt.nodes.new("ShaderNodeLightPath")
            cam_bg = nt.nodes.new("ShaderNodeBackground")
            cam_bg.inputs["Color"].default_value = (0.045, 0.050, 0.058, 1.0)
            cam_bg.inputs["Strength"].default_value = 1.0
            mix_s = nt.nodes.new("ShaderNodeMixShader")
            for lk in list(out_w.inputs["Surface"].links):
                nt.links.remove(lk)
            nt.links.new(lp.outputs["Is Camera Ray"], mix_s.inputs["Fac"])
            nt.links.new(bg.outputs["Background"], mix_s.inputs[1])
            nt.links.new(cam_bg.outputs["Background"], mix_s.inputs[2])
            nt.links.new(mix_s.outputs["Shader"], out_w.inputs["Surface"])

    ghost_obj = bpy.data.objects.get(ghost_name) if ghost_name else None
    extra_objs = [bpy.data.objects[n] for n in (extra_names or []) if n in bpy.data.objects]

    off = cam_loc - target
    side_dist = math.hypot(off.x, off.y)
    rot_rear = Matrix.Rotation(math.radians(145.0), 3, "Z") @ off
    views = [
        ("hero", cam_loc, target, cam_lens, False),
        ("side", Vector((target.x, target.y - side_dist * 0.92, target.z + 0.4)), target, cam_lens, False),
        ("rear", target + rot_rear, target, cam_lens, False),
        ("overlay", cam_loc, target, cam_lens, True),
    ]
    panels: list[np.ndarray] = []
    with tempfile.TemporaryDirectory() as tmp:
        for vname, loc, tgt, lens, show_ctx in views:
            if ghost_obj is not None:
                ghost_obj.hide_render = not show_ctx
            for eo in extra_objs:
                eo.hide_render = not show_ctx
            cam.location = loc
            cam.data.lens = lens
            toolkit._point_at(cam, tgt)
            p = Path(tmp) / f"{vname}.png"
            scene.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(p), check_existing=False)
            panels.append(np.array(im.pixels[:], dtype=np.float32).reshape((512, 512, 4))[::-1, :, :])
            bpy.data.images.remove(im)

    div = np.full((512, 4, 4), (0.16, 0.17, 0.19, 1.0), dtype=np.float32)
    strip = np.concatenate([panels[0], div, panels[1], div, panels[2], div, panels[3]], axis=1)
    qa_out.parent.mkdir(parents=True, exist_ok=True)
    h, w, _ = strip.shape
    out_im = bpy.data.images.new("QA_Strip", width=w, height=h, alpha=True)
    out_im.pixels[:] = strip[::-1, :, :].ravel().tolist()
    out_im.filepath_raw = str(qa_out)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print(f"[OK] Rendered 4-panel QA -> {qa_out}", flush=True)


def _attach_vanilla_ghost(glb_path: Path, ref_col: bpy.types.Collection, name: str, ensure_x_long: bool = True) -> tuple[bpy.types.Object, tuple[Vector, Vector]]:
    ghost = _import_glb_baked(glb_path, name, ref_col)
    bmin, bmax = _bounds(ghost)
    if ensure_x_long and (bmax.y - bmin.y) > (bmax.x - bmin.x):
        ghost.data.transform(Matrix.Rotation(math.radians(90.0), 4, "Z"))
        ghost.data.update()
        bmin, bmax = _bounds(ghost)
    gmat = bpy.data.materials.new(f"Mat_{name}")
    gmat.use_nodes = True
    nt = gmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.12, 0.85, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.10, 0.70, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.1
    bsdf.inputs["Alpha"].default_value = 0.20
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _assign_single_material(ghost, gmat)
    ghost.display_type = "WIRE"
    ghost.hide_render = True
    return ghost, (bmin, bmax)


# ---------------------------------------------------------------------------
# 1. SM_FF_RunedLocomotive_Body
# ---------------------------------------------------------------------------

def build_locomotive(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, mats = _open_clean_scene(pbr_sets)
    ghost, (v_bmin, v_bmax) = _attach_vanilla_ghost(
        REF_RAIL_DIR / "Electric_Locomotive" / "SK_Locomotive.glb", ref_col, "Vanilla_SK_Locomotive"
    )
    loco = _import_glb_baked(PILOT_DIR / "01_locomotive_trellis2.glb", "Loco_Shell", export_col)
    _assign_single_material(loco, mats["M_FF_RailLoco"])
    _pca_yaw_and_level(loco, force_upright=True)

    v = _mesh_verts_np(loco)
    xmin, xmax = float(v[:, 0].min()), float(v[:, 0].max())
    span = max(xmax - xmin, 1e-4)
    if np.percentile(v[v[:, 0] > xmax - 0.30 * span][:, 2], 95) > np.percentile(v[v[:, 0] < xmin + 0.30 * span][:, 2], 95):
        loco.data.transform(Matrix.Rotation(math.pi, 4, "Z"))

    bmin, bmax = _bounds(loco)
    ext = bmax - bmin
    t_ext = v_bmax - v_bmin
    sc = min(t_ext.x / max(ext.x, 1e-4), (t_ext.z + 0.35) / max(ext.z, 1e-4))
    loco.data.transform(Matrix.Diagonal((sc, sc, sc, 1.0)))
    bmin, bmax = _bounds(loco)
    loco.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), v_bmin.z - bmin.z)))
    loco.data.update()

    _decimate_preserve_uv(loco, 11300)

    # Emissive cyan headlamp lens disc seated cleanly on +X front headlamp rim
    headlamp = _create_uv_part(
        "Loco_HeadlampGlow",
        mp.bm_cylinder((5.78, -0.01, 6.09), 0.22, 0.08, 12, "X"),
        mats["MI_FF_ArcaneCyanGlow"],
        export_col,
        smooth=False,
    )

    _finalize_img2mesh_hero(
        mesh_name="SM_FF_RunedLocomotive_Body",
        parts=[loco, headlamp],
        ucx_boxes=[("UCX_SM_FF_RunedLocomotive_Body_01", (0.0, 0.0, 3.85), (15.60, 5.40, 7.10))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((16.5, -18.5, 11.5)),
        target=Vector((0.0, 0.0, 3.7)),
        blend_out=BLEND_DIR / "SM_FF_RunedLocomotive_Body.blend",
        fbx_out=EXPORT_DIR / "SM_FF_RunedLocomotive_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_RunedLocomotive_256.png",
        icon_512=ICON_DIR / "T_Icon_RunedLocomotive_512.png",
        cam_lens=42.0,
        qa_out=QA_DIR / "QA_SM_FF_RunedLocomotive_Body.png",
        ghost_obj=ghost,
    )


# ---------------------------------------------------------------------------
# 2-4. Freight Carriage Flatcar, Solid Cargo Vault & Alchemical Tank Cargo
# ---------------------------------------------------------------------------

def _split_and_fit_freight_parts(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> tuple[Path, tuple[Vector, Vector]]:
    # Step A: SM_FF_FreightCarriage_Body (lower flatcar & bogies, Z in [0.25..2.54])
    export_col, ref_col, mats = _open_clean_scene(pbr_sets)
    ghost, (v_bmin, v_bmax) = _attach_vanilla_ghost(
        REF_RAIL_DIR / "Freight_Car" / "SK_Freight_Wagon.glb", ref_col, "Vanilla_SK_Freight_Wagon"
    )
    chassis = _import_glb_baked(PILOT_DIR / "02_freight_car_trellis2.glb", "Freight_Chassis", export_col)
    _assign_single_material(chassis, mats["M_FF_RailFreight"])
    _pca_yaw_and_level(chassis, force_upright=True)

    # Exact raw deck split plane (-0.068 separates buffers/flatbed cleanly from railings/crate above)
    _bisect_keep_half(chassis, z_split=-0.068, keep_upper=False, cap_uv=(0.1678, 0.8868))
    bmin, bmax = _bounds(chassis)
    ext = bmax - bmin
    # Fit vanilla SK_Freight_Wagon chassis footprint: 16.0m x 5.20m, Z[0.25..2.54]
    sx = 16.05 / max(ext.x, 1e-4)
    sy = 5.20 / max(ext.y, 1e-4)
    sz = (2.54 - 0.25) / max(ext.z, 1e-4)
    chassis.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
    bmin, bmax = _bounds(chassis)
    chassis.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), 0.25 - bmin.z)))
    chassis.data.update()
    _decimate_preserve_uv(chassis, 5600)

    # Cap hollow central flatcar pit with solid wrought-iron deck plate (Z<=2.50, clear below Crate 2.54 / Tank 2.58)
    deck_plate = _create_uv_part(
        "Freight_DeckPlate",
        mp.bm_box((0.0, 0.0, 2.38), (15.10, 4.45, 0.24)),
        mats["M_FF_WroughtIron"],
        export_col,
        smooth=False,
    )

    carriage_blend = BLEND_DIR / "SM_FF_FreightCarriage_Body.blend"
    _finalize_img2mesh_hero(
        mesh_name="SM_FF_FreightCarriage_Body",
        parts=[chassis, deck_plate],
        ucx_boxes=[("UCX_SM_FF_FreightCarriage_Body_01", (0.0, 0.0, 1.40), (15.90, 5.10, 2.28))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((14.5, -16.5, 9.2)),
        target=Vector((0.0, 0.0, 1.8)),
        blend_out=carriage_blend,
        fbx_out=EXPORT_DIR / "SM_FF_FreightCarriage_Body.fbx",
        icon_256=ICON_DIR / "T_Icon_FreightCarriage_256.png",
        icon_512=ICON_DIR / "T_Icon_FreightCarriage_512.png",
        cam_lens=44.0,
        qa_out=QA_DIR / "QA_SM_FF_FreightCarriage_Body.png",
        ghost_obj=ghost,
    )

    # Step B: SM_FF_FreightCargoCrate (upper vault cut above Z=-0.045, strip detached end grab-rails |X|>0.375, fit Z[+2.54..+7.10])
    export_col, ref_col, mats = _open_clean_scene(pbr_sets)
    ghost_c, (vc_min, vc_max) = _attach_vanilla_ghost(
        REF_RAIL_DIR / "Freight_Car" / "SM_Freight_Cargo.glb", ref_col, "Vanilla_SM_Freight_Cargo"
    )
    # Also attach completed flatcar carriage as semi-context mesh inside overlay view
    flat_preview = _import_glb_baked(PILOT_DIR / "02_freight_car_trellis2.glb", "Deck_Preview", ref_col)
    _assign_single_material(flat_preview, mats["M_FF_RailFreight"])
    _pca_yaw_and_level(flat_preview, force_upright=True)
    _bisect_keep_half(flat_preview, z_split=-0.068, keep_upper=False, cap_uv=(0.1678, 0.8868))
    fp_min, fp_max = _bounds(flat_preview)
    fp_ext = fp_max - fp_min
    flat_preview.data.transform(Matrix.Diagonal((16.05 / fp_ext.x, 5.20 / fp_ext.y, 2.29 / fp_ext.z, 1.0)))
    fp_min, fp_max = _bounds(flat_preview)
    flat_preview.data.transform(Matrix.Translation((-0.5 * (fp_min.x + fp_max.x), -0.5 * (fp_min.y + fp_max.y), 0.25 - fp_min.z)))
    flat_preview.data.update()
    flat_preview.hide_render = True

    crate = _import_glb_baked(PILOT_DIR / "02_freight_car_trellis2.glb", "Freight_CargoVault", export_col)
    _assign_single_material(crate, mats["M_FF_RailFreight"])
    _pca_yaw_and_level(crate, force_upright=True)
    # Trim cleanly at Z=-0.045 and strip detached end handrails outside |X| > 0.375 so clean vault crate sits squarely!
    _bisect_keep_half(crate, z_split=-0.045, keep_upper=True, cap_uv=(0.1678, 0.8868))
    cbm = bmesh.new()
    cbm.from_mesh(crate.data)
    end_rail_verts = [v for v in cbm.verts if abs(v.co.x) > 0.375]
    if end_rail_verts:
        bmesh.ops.delete(cbm, geom=end_rail_verts, context="VERTS")
    cbm.to_mesh(crate.data)
    cbm.free()
    crate.data.update()
    bmin, bmax = _bounds(crate)
    ext = bmax - bmin
    # Exact vanilla SM_Freight_Cargo envelope: X[-6.70..+6.70], Y[-2.10..+2.10], Z[+2.54..+7.10]
    crate.data.transform(Matrix.Diagonal((13.38 / ext.x, 4.20 / ext.y, (7.10 - 2.54) / ext.z, 1.0)))
    bmin, bmax = _bounds(crate)
    crate.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), 2.54 - bmin.z)))
    crate.data.update()
    _decimate_preserve_uv(crate, 6600)

    _finalize_img2mesh_hero(
        mesh_name="SM_FF_FreightCargoCrate",
        parts=[crate],
        ucx_boxes=[("UCX_SM_FF_FreightCargoCrate_01", (0.0, 0.0, 4.82), (13.30, 4.16, 4.54))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((14.0, -15.5, 9.5)),
        target=Vector((0.0, 0.0, 4.5)),
        blend_out=BLEND_DIR / "SM_FF_FreightCargoCrate.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoCrate.fbx",
        cam_lens=44.0,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoCrate.png",
        ghost_obj=ghost_c,
        extra_context_objs=[flat_preview],
    )

    # Step C: SM_FF_FreightCargoTank (upper tank from 03_fluid_car, Z[+2.58..+7.74])
    export_col, ref_col, mats = _open_clean_scene(pbr_sets)
    ghost_t, (vt_min, vt_max) = _attach_vanilla_ghost(
        REF_RAIL_DIR / "Fluid_Freight_Platform" / "SM_Freight_Fuel.glb", ref_col, "Vanilla_SM_Freight_Fuel"
    )
    flat_preview2 = _import_glb_baked(PILOT_DIR / "02_freight_car_trellis2.glb", "Deck_Preview2", ref_col)
    _assign_single_material(flat_preview2, mats["M_FF_RailFreight"])
    _pca_yaw_and_level(flat_preview2, force_upright=True)
    _bisect_keep_half(flat_preview2, z_split=-0.068, keep_upper=False, cap_uv=(0.1678, 0.8868))
    fp_min, fp_max = _bounds(flat_preview2)
    fp_ext = fp_max - fp_min
    flat_preview2.data.transform(Matrix.Diagonal((16.05 / fp_ext.x, 5.20 / fp_ext.y, 2.29 / fp_ext.z, 1.0)))
    fp_min, fp_max = _bounds(flat_preview2)
    flat_preview2.data.transform(Matrix.Translation((-0.5 * (fp_min.x + fp_max.x), -0.5 * (fp_min.y + fp_max.y), 0.25 - fp_min.z)))
    flat_preview2.data.update()
    flat_preview2.hide_render = True

    tank = _import_glb_baked(PILOT_DIR / "03_fluid_car_trellis2.glb", "Freight_CargoTank", export_col)
    _assign_single_material(tank, mats["M_FF_RailFluidTank"])
    _pca_yaw_and_level(tank, force_upright=True)
    # Z=-0.088 sits right above flatcar deck, preserving copper manifold pipes, valves & tank saddles
    _bisect_keep_half(tank, z_split=-0.088, keep_upper=True, cap_uv=(0.6936, 0.1712))
    bmin, bmax = _bounds(tank)
    ext = bmax - bmin
    tank.data.transform(Matrix.Diagonal((14.40 / ext.x, 5.00 / ext.y, (7.74 - 2.58) / ext.z, 1.0)))
    bmin, bmax = _bounds(tank)
    tank.data.transform(Matrix.Translation((-0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), 2.58 - bmin.z)))
    tank.data.update()
    _decimate_preserve_uv(tank, 6800)

    _finalize_img2mesh_hero(
        mesh_name="SM_FF_FreightCargoTank",
        parts=[tank],
        ucx_boxes=[("UCX_SM_FF_FreightCargoTank_01", (0.0, 0.0, 5.16), (14.20, 4.90, 5.12))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((14.5, -16.0, 10.2)),
        target=Vector((0.0, 0.0, 4.8)),
        blend_out=BLEND_DIR / "SM_FF_FreightCargoTank.blend",
        fbx_out=EXPORT_DIR / "SM_FF_FreightCargoTank.fbx",
        cam_lens=44.0,
        qa_out=QA_DIR / "QA_SM_FF_FreightCargoTank.png",
        ghost_obj=ghost_t,
        extra_context_objs=[flat_preview2],
    )
    return carriage_blend, (v_bmin, v_bmax)


# ---------------------------------------------------------------------------
# 5-6. Arcane Block & Path Semaphores (R & L, Trackside Clear, Live Aspect Crystal)
# ---------------------------------------------------------------------------

def _build_semaphore(
    pbr_sets: dict[str, tuple[Path, Path, Path]],
    mesh_name: str,
    is_path: bool,
    is_left: bool,
    icon_stem: str | None,
) -> None:
    export_col, ref_col, mats = _open_clean_scene(pbr_sets)
    ref_glb = REF_RAIL_DIR / ("Path_Signal/SM_TrainSignalType02_01.glb" if is_path else "Block_Signal/SM_TrainSignalType01_01.glb")
    ghost, (v_bmin, v_bmax) = _attach_vanilla_ghost(ref_glb, ref_col, f"Vanilla_{mesh_name}", ensure_x_long=False)

    sig = _import_glb_baked(PILOT_DIR / "04_signal_trellis2.glb", "Sig_Post", export_col)
    _assign_single_material(sig, mats["M_FF_RailSignal"])
    _pca_yaw_and_level(sig, force_upright=False)

    # Remove opaque inner crystal vertices inside cage cavity (Z in [0.255..0.398], r_xy < 0.078)
    bm = bmesh.new()
    bm.from_mesh(sig.data)
    del_verts = [
        v for v in bm.verts
        if 0.255 <= v.co.z <= 0.398 and math.hypot(v.co.x, v.co.y) < 0.078
    ]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
    bm.to_mesh(sig.data)
    bm.free()
    sig.data.update()

    # Scale upright post to Z in [-0.30..+9.80] m, X trackside mast at X = -0.12 (R) / +0.12 (L)
    bmin, bmax = _bounds(sig)
    ext = bmax - bmin
    target_h = 10.10
    sc_z = target_h / max(ext.z, 1e-4)
    # Match slight chunkier lateral scale capped at <= 1.7m width so passing trains stay clear
    sc_xy = min(sc_z * 0.72, 1.65 / max(ext.x, ext.y, 1e-4))
    sig.data.transform(Matrix.Diagonal((sc_xy, sc_xy, sc_z, 1.0)))

    bmin, bmax = _bounds(sig)
    # Shift mast outward to -0.45 (R) / +0.45 after flip (L) for >0.54m lateral clearance vs locomotives
    post_x = -0.45
    sig.data.transform(Matrix.Translation((post_x - 0.5 * (bmin.x + bmax.x), -0.5 * (bmin.y + bmax.y), -0.30 - bmin.z)))
    sig.data.update()

    _decimate_preserve_uv(sig, 4100)

    # Compute exact cage vertical midpoint cleanly around 8.0m above ground
    sbmin, sbmax = _bounds(sig)
    z_mid_crystal = sbmin.z + (sbmax.z - sbmin.z) * 0.815

    # Sole M_FF_EmberGlow slot: glowing diamond crystal inside the open lantern cage
    crystal_bm = bmesh.new()
    bmesh.ops.create_icosphere(crystal_bm, subdivisions=1, radius=0.42)
    bmesh.ops.scale(crystal_bm, vec=(1.0, 1.0, 1.55 if not is_path else 1.75), verts=crystal_bm.verts)
    bmesh.ops.translate(crystal_bm, vec=(post_x, 0.0, z_mid_crystal), verts=crystal_bm.verts)
    crystal = _create_uv_part("Sig_AspectCrystal", crystal_bm, mats["M_FF_EmberGlow"], export_col, smooth=False)

    # Translucent clear glass faceted prism jacket around crystal
    glass = _create_uv_part(
        "Sig_LanternGlass",
        mp.bm_open_cylinder((post_x, 0.0, z_mid_crystal), 0.56, 1.32, 6),
        mats["M_FF_ClearCisternGlass"],
        export_col,
        smooth=False,
        recalc_normals=False,
    )

    parts = [sig, crystal, glass]
    if is_path:
        # Distinct gilded astrolabe ring halo facing approaching trains along track axis Y + crown spire
        parts.append(_create_uv_part(
            "Sig_PathHalo",
            mp.bm_tube_ring((post_x, 0.0, z_mid_crystal), 1.05, 0.88, 0.16, 18, "Y"),
            mats["M_FF_SunGold"],
            export_col,
        ))
        parts.append(_create_uv_part(
            "Sig_PathCrown",
            mp.bm_cylinder((post_x, 0.0, sbmax.z + 0.38), 0.24, 0.90, 8, "Z", radius2=0.04),
            mats["M_FF_Brass"],
            export_col,
        ))

    if is_left:
        # Mirror cleanly on X for left-handed track side
        for pt in parts:
            pt.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
            pt.data.update()

    final_x = -post_x if is_left else post_x
    _finalize_img2mesh_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[(f"UCX_{mesh_name}_01", (final_x, 0.0, 4.9), (1.70, 1.70, 10.40))],
        export_col=export_col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((7.5 + final_x, -10.5, 8.0)),
        target=Vector((final_x, 0.0, 5.2)),
        blend_out=BLEND_DIR / f"{mesh_name}.blend",
        fbx_out=EXPORT_DIR / f"{mesh_name}.fbx",
        icon_256=(ICON_DIR / f"{icon_stem}_256.png") if icon_stem else None,
        icon_512=(ICON_DIR / f"{icon_stem}_512.png") if icon_stem else None,
        cam_lens=44.0,
        qa_out=QA_DIR / f"QA_{mesh_name}.png",
        ghost_obj=ghost,
    )


# ---------------------------------------------------------------------------
# 7. SM_FF_RunedRailTrack (Spline-Exact Y=+-0.78m Z=1.35m, 1 Slot MI_FF_RunedRailTrack)
# ---------------------------------------------------------------------------

def _ensure_rail_track_preview_material() -> bpy.types.Material:
    name = "MI_FF_RunedRailTrack"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _load(fname: str, cs: str) -> bpy.types.Node:
        tn = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(RAIL_TEX_DIR / fname), check_existing=False)
        img.colorspace_settings.name = cs
        tn.image = img
        return tn

    bc_n = _load("T_FF_RunedRailTrack_BC.png", "sRGB")
    nt.links.new(bc_n.outputs["Color"], bsdf.inputs["Base Color"])

    mreo_n = _load("T_FF_RunedRailTrack_MREO.png", "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(mreo_n.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    bsdf.inputs["Emission Color"].default_value = (0.08, 0.74, 1.0, 1.0)
    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 3.8
    nt.links.new(sep.outputs["Blue"], mul_em.inputs[0])
    nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    n_n = _load("T_FF_RunedRailTrack_N.png", "Non-Color")
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_rail_track_bmesh(lod_level: int = 0) -> bmesh.types.BMesh:
    """
    12m Runed Railway spline matching EXACT vanilla SM_TrainTrack_02 gauge:
      X in [0.00, 12.00] m, Y in [-2.83, +2.83] m, Z in [0.00, +1.35] m,
      Running rail crowns EXACTLY at Y = +-0.78 m, Z = 1.35 m!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)

    n_x = 24 if lod_level == 0 else (12 if lod_level == 1 else 6)
    xs = [12.0 * i / float(n_x) for i in range(n_x + 1)]

    def _extrude(profile_yz: list[tuple[float, float]], v_range: tuple[float, float], u_scale: float = 1.0 / 3.0, smooth: bool = False) -> None:
        rings = [[bm.verts.new((x, y, z)) for y, z in profile_yz] for x in xs]
        m = len(profile_yz)
        v0, v1 = v_range
        for ix in range(n_x):
            u0, u1 = xs[ix] * u_scale, xs[ix + 1] * u_scale
            r0, r1 = rings[ix], rings[ix + 1]
            for j in range(m):
                jn = (j + 1) % m
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.smooth = smooth
                f[tag_layer] = 1
                t0, t1 = j / float(m), (j + 1) / float(m)
                va = v0 + (v1 - v0) * (t0 * 0.8 + 0.1)
                vb = v0 + (v1 - v0) * (t1 * 0.8 + 0.1)
                for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                    lp[uv_layer].uv = uv
        for cf in (bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])):
            cf.smooth = False
            cf[tag_layer] = 1
            for lp in cf.loops:
                lp[uv_layer].uv = (0.5, 0.5 * (v0 + v1))

    # 1. Dark Crushed Basalt Ballast Embankment (Z=0.00..0.46, Y[-2.82..+2.82]) with unstretched square stone UVs
    ballast_prof = [(-2.82, 0.00), (+2.82, 0.00), (+2.18, 0.46), (-2.18, 0.46)]
    ballast_rings = [[bm.verts.new((x, y, z)) for y, z in ballast_prof] for x in xs]
    ballast_v_ranges = ((0.02, 0.22), (0.03, 0.21), (0.02, 0.22), (0.03, 0.21))
    u_scale_b = 1.0 / 6.0
    for ix in range(n_x):
        u0, u1 = xs[ix] * u_scale_b, xs[ix + 1] * u_scale_b
        r0, r1 = ballast_rings[ix], ballast_rings[ix + 1]
        for j, (va, vb) in enumerate(ballast_v_ranges):
            jn = (j + 1) % 4
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = False
            f[tag_layer] = 1
            for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                lp[uv_layer].uv = uv
    for cf in (bm.faces.new(list(reversed(ballast_rings[0]))), bm.faces.new(ballast_rings[-1])):
        cf.smooth = False
        cf[tag_layer] = 1
        for lp in cf.loops:
            lp[uv_layer].uv = (0.5, 0.12)

    # 2. Central Glowing Arcane Ley-Line Conduit Strip (Y[-0.22..+0.22], Z=0.46..1.05)
    rings_tr = [[bm.verts.new((x, y, z)) for y, z in ((-0.22, 0.46), (+0.22, 0.46), (+0.16, 1.05), (-0.16, 1.05))] for x in xs]
    for ix in range(n_x):
        u0, u1 = xs[ix] / 4.0, xs[ix + 1] / 4.0
        r0, r1 = rings_tr[ix], rings_tr[ix + 1]
        for j, (va, vb) in ((0, (0.66, 0.72)), (1, (0.66, 0.74)), (2, (0.935, 0.970)), (3, (0.66, 0.74))):
            jn = (j + 1) % 4
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.smooth = False
            f[tag_layer] = 1
            for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                lp[uv_layer].uv = uv

    # 3. Left & Right Running Rails at EXACT Vanilla Gauge Y = +-0.78m, crown Z = 1.35m!
    for ry in (-0.78, +0.78):
        _extrude(
            [(ry - 0.18, 0.68), (ry + 0.18, 0.68), (ry + 0.07, 0.84), (ry + 0.07, 1.12), (ry - 0.07, 1.12), (ry - 0.07, 0.84)],
            (0.65, 0.75),
        )
        _extrude(
            [(ry - 0.12, 1.12), (ry + 0.12, 1.12), (ry + 0.10, 1.35), (ry - 0.10, 1.35)],
            (0.48, 0.59),
            smooth=True,
        )
        if lod_level <= 1:
            _extrude([(ry - 0.28, 0.66), (ry - 0.18, 0.66), (ry - 0.18, 0.76), (ry - 0.28, 0.76)], (0.80, 0.88))
            _extrude([(ry + 0.18, 0.66), (ry + 0.28, 0.66), (ry + 0.28, 0.76), (ry + 0.18, 0.76)], (0.80, 0.88))

    # 4. Aged Timber Cross-Sleepers + Iron End Straps (Z=0.45..0.68, Y[-1.85..+1.85])
    n_ties = 16 if lod_level == 0 else (8 if lod_level == 1 else 0)
    for it in range(n_ties):
        tx = (it + 0.5) * (12.0 / float(n_ties))
        tie_bm = mp.bm_box((tx, 0.0, 0.565), (0.36, 3.70, 0.23))
        vmap = {v: bm.verts.new(v.co) for v in tie_bm.verts}
        for src_f in tie_bm.faces:
            nf = bm.faces.new([vmap[v] for v in src_f.verts])
            nf.smooth = False
            nf[tag_layer] = 1
            for lp in nf.loops:
                co = lp.vert.co
                lp[uv_layer].uv = (co.y * 0.28 + 0.5, 0.35 + (co.x - tx) * 0.12)
        tie_bm.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_rail_track(pbr_sets: dict[str, tuple[Path, Path, Path]]) -> None:
    export_col, ref_col, _ = _open_clean_scene(pbr_sets)
    ghost, _ = _attach_vanilla_ghost(REF_RAIL_DIR / "Railway" / "SM_TrainTrack_02.glb", ref_col, "Vanilla_SM_TrainTrack_02", ensure_x_long=False)
    rail_mat = _ensure_rail_track_preview_material()

    lod_root = bpy.data.objects.new("LOD_SM_FF_RunedRailTrack", None)
    lod_root.empty_display_type = "PLAIN_AXES"
    lod_root["fbx_type"] = "LodGroup"
    toolkit._link_exclusively(lod_root, export_col)

    lod_objs: list[bpy.types.Object] = []
    for lod_level in range(3):
        ro = mp.create_part(f"SM_FF_RunedRailTrack_LOD{lod_level}", _build_rail_track_bmesh(lod_level), rail_mat, export_col, bevel_width=0.0, smooth=False)
        bpy.context.view_layer.objects.active = ro
        bpy.ops.object.select_all(action="DESELECT")
        ro.select_set(True)
        mp.apply_weighted_normals(ro)
        mesh = ro.data
        while len(mesh.uv_layers) < 2:
            mesh.uv_layers.new(name="Lightmap")
        mesh.uv_layers[0].name = "UVMap"
        mesh.uv_layers[1].name = "Lightmap"
        mesh.uv_layers.active_index = 1
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh.uv_layers.active_index = 0
        ro.parent = lod_root
        if lod_level > 0:
            ro.hide_render = True
        lod_objs.append(ro)

    cam_loc = Vector((11.5, -8.5, 5.2))
    target = Vector((6.0, 0.0, 0.60))
    cam_lens = 42.0
    cam = bpy.data.objects["Studio_Icon_Camera"]
    cam.location = cam_loc
    cam.data.lens = cam_lens
    toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    lod_tris = [sum(len(p.vertices) - 2 for p in lo.data.polygons) for lo in lod_objs]
    print(f"[OK] SM_FF_RunedRailTrack lod_tris={lod_tris}", flush=True)
    if max(lod_tris) > 5000:
        raise RuntimeError(f"Track LOD0 exceeded 5000 tris: {lod_tris}")

    ghost_name = ghost.name
    blend_out = BLEND_DIR / "SM_FF_RunedRailTrack.blend"
    fbx_out = EXPORT_DIR / "SM_FF_RunedRailTrack.fbx"
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)

    toolkit.cmd_render_icon(blend_out, ICON_DIR / "T_Icon_RunedRailTrack_256.png", ICON_DIR / "T_Icon_RunedRailTrack_512.png")
    _render_4panel_with_overlay(blend_out, QA_DIR / "QA_SM_FF_RunedRailTrack.png", cam_loc, target, cam_lens, ghost_name=ghost_name)


def main() -> int:
    pbr_sets = pack_img2mesh_pbr_sets()
    regenerate_runed_rail_track_textures()
    build_locomotive(pbr_sets)
    _split_and_fit_freight_parts(pbr_sets)
    _build_semaphore(pbr_sets, "SM_FF_ArcaneBlockSemaphore_R", False, False, "T_Icon_ArcaneBlockSemaphore")
    _build_semaphore(pbr_sets, "SM_FF_ArcaneBlockSemaphore_L", False, True, None)
    _build_semaphore(pbr_sets, "SM_FF_ArcanePathSemaphore_R", True, False, "T_Icon_ArcanePathSemaphore")
    _build_semaphore(pbr_sets, "SM_FF_ArcanePathSemaphore_L", True, True, None)
    build_rail_track(pbr_sets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
