#!/usr/bin/env python3
"""
Modular Blender 5.3.0 assembly & export script for the Guild Timber Wagon
(Cyber Wagon `Testa_BP_WB_C` overhaul — High-Poly Hero Tier <= 50k tris).

Assembles the 2 Cycles-baked Direct3D-V3 + UltraTex 2K PBR sculpts:
  1. guild_wagon_body_baked.blend   (34,000 tris — oak box, linen arched canopy, crates, bench, lanterns, leaf-spring axles)
  2. guild_wagon_wheel_baked.blend  ( 3,798 tris — 12-spoke iron-rimmed oak carriage wheel with brass hub cap)
plus twin warm M_FF_EmberGlow lantern flame cores inside the front brass carriage lanterns,
aligned strictly to the verified SK_Cyberwagon_01 skeleton.

Exports (under assets/exports/shop/meshes/ & assets/exports/shop/icons/):
  - SM_FF_GuildTimberWagon_Body.fbx   (Wagon body in `root` local space, axle spindles at X=+2.195/-1.926, Z=+0.437m)
  - SM_FF_GuildTimberWagon_Wheel.fbx  (Spoked carriage wheel centered at (0,0,0), R=0.560m, width=0.240m, spin axis Y)
  - SM_FF_GuildTimberWagon_Proxy.fbx  (Full assembled wagon grounded at Z=0 + T_Icon_GuildTimberWagon_{256,512})

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_guild_timber_wagon.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

RETOPO_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo"
TEX_CUSTOM_DIR = REPO_ROOT / "assets" / "textures" / "custom"
VANILLA_CYBERWAGON_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Vehicle"
    / "Cyberwagon"
    / "SK_Cyberwagon_01.glb"
)

MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop" / "vehicles"
QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"

for d in (MESH_EXPORT_DIR, ICON_DIR, BLEND_DIR, QA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Verified SK_Cyberwagon_01 bone anchors (Blender meters: +X front, +Y left, +Z up)
WHEEL_FRONT_X = +2.1950
WHEEL_BACK_X = -1.9260
WHEEL_BONE_Y = 0.7390
WHEEL_BONE_Z = +0.4370
# Visual wheel hub sits 0.50 m outboard of wheel_* bone (Y = +/-1.239 m), purely along spin axis Y
WHEEL_OUTBOARD_OFFSET_Y = 0.5000
WHEEL_VISUAL_Y = WHEEL_BONE_Y + WHEEL_OUTBOARD_OFFSET_Y  # 1.239 m
# Stately tall Amish spoked carriage wheels: R = 0.64 m (1.28 m diameter)
# In Chaos, WheelRadius=64cm on Z=43.7cm bones raises the chassis by +20.3cm so wheels touch ground at Z=0.
WHEEL_RADIUS = 0.6400
WHEEL_WIDTH = 0.2700
PROXY_GROUND_LIFT_Z = WHEEL_RADIUS - WHEEL_BONE_Z  # +0.203 m

# Exact baked body spindle measurements (raw guild_wagon_body_baked.blend)
RAW_FRONT_SPINDLE_X = +0.2297
RAW_BACK_SPINDLE_X = -0.2649
RAW_SPINDLE_Z = -0.2360  # aligns front & rear axle bolsters directly into wheel hubs
BODY_SCALE_X = (WHEEL_FRONT_X - WHEEL_BACK_X) / (RAW_FRONT_SPINDLE_X - RAW_BACK_SPINDLE_X)  # ~8.3320
BODY_SCALE_Y = 6.3500  # spindles terminate at +/-1.21 m -> seated cleanly INSIDE wheel hubs at +/-1.239 m
BODY_SCALE_Z = 6.4500  # preserves graceful circular canopy arch
BODY_OFFSET_X = WHEEL_FRONT_X - RAW_FRONT_SPINDLE_X * BODY_SCALE_X  # ~+0.2811 m
BODY_OFFSET_Z_ROOT = WHEEL_BONE_Z - RAW_SPINDLE_Z * BODY_SCALE_Z    # ~+1.9592 m

WHEEL_POSITIONS_ROOT = [
    (WHEEL_FRONT_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_FRONT_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
]

STUDIO_LIGHTS = [
    ("Studio_Key_Light", Vector((8.5, -9.5, 8.5)), 2400.0, 5.0),
    ("Studio_Fill_Light", Vector((-8.5, -6.5, 6.0)), 1100.0, 6.0),
    ("Studio_Rim_Light", Vector((-7.0, 9.5, 7.5)), 1500.0, 5.0),
]


def _build_baked_material(mat_name: str, bc_path: Path, orm_path: Path, ndx_path: Path) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_bc = nt.nodes.new("ShaderNodeTexImage")
    img_bc = bpy.data.images.load(str(bc_path), check_existing=True)
    img_bc.colorspace_settings.name = "sRGB"
    t_bc.image = img_bc

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    img_orm = bpy.data.images.load(str(orm_path), check_existing=True)
    img_orm.colorspace_settings.name = "Non-Color"
    t_orm.image = img_orm

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.35
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    img_nrm = bpy.data.images.load(str(ndx_path), check_existing=True)
    img_nrm.colorspace_settings.name = "Non-Color"
    t_nrm.image = img_nrm

    n_sep = nt.nodes.new("ShaderNodeSeparateColor")
    n_inv = nt.nodes.new("ShaderNodeMath")
    n_inv.operation = "SUBTRACT"
    n_inv.inputs[0].default_value = 1.0
    n_cmb = nt.nodes.new("ShaderNodeCombineColor")
    n_map = nt.nodes.new("ShaderNodeNormalMap")
    n_map.inputs["Strength"].default_value = 1.0

    nt.links.new(t_nrm.outputs["Color"], n_sep.inputs["Color"])
    nt.links.new(n_sep.outputs["Red"], n_cmb.inputs["Red"])
    nt.links.new(n_sep.outputs["Green"], n_inv.inputs[1])
    nt.links.new(n_inv.outputs["Value"], n_cmb.inputs["Green"])
    nt.links.new(n_sep.outputs["Blue"], n_cmb.inputs["Blue"])
    nt.links.new(n_cmb.outputs["Color"], n_map.inputs["Color"])
    nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats["M_FF_GuildWagonBody"] = _build_baked_material(
        "M_FF_GuildWagonBody",
        TEX_CUSTOM_DIR / "guild_wagon_body" / "T_FF_GuildWagonBody_BaseColor.png",
        TEX_CUSTOM_DIR / "guild_wagon_body" / "T_FF_GuildWagonBody_ORM.png",
        TEX_CUSTOM_DIR / "guild_wagon_body" / "T_FF_GuildWagonBody_NormalDX.png",
    )
    mats["M_FF_GuildWagonWheel"] = _build_baked_material(
        "M_FF_GuildWagonWheel",
        TEX_CUSTOM_DIR / "guild_wagon_wheel" / "T_FF_GuildWagonWheel_BaseColor.png",
        TEX_CUSTOM_DIR / "guild_wagon_wheel" / "T_FF_GuildWagonWheel_ORM.png",
        TEX_CUSTOM_DIR / "guild_wagon_wheel" / "T_FF_GuildWagonWheel_NormalDX.png",
    )
    return export_col, mats


def _append_baked_mesh(blend_path: Path, mat: bpy.types.Material, name: str, col: bpy.types.Collection) -> bpy.types.Object:
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        assert "LowMesh" in data_from.objects, f"LowMesh not found in {blend_path}"
        data_to.objects = ["LowMesh"]
    obj = data_to.objects[0]
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if obj.data.uv_layers:
        obj.data.uv_layers[0].name = "UVMap"
        obj.data.uv_layers.active_index = 0
    return obj


def _bake_transform(obj: bpy.types.Object, mat4: Matrix) -> None:
    obj.data.transform(mat4)
    obj.data.update()
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)


def _make_body_root(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    obj = _append_baked_mesh(
        RETOPO_DIR / "guild_wagon_body_baked.blend",
        mats["M_FF_GuildWagonBody"],
        "WagonBody_Baked",
        col,
    )
    mat4 = (
        Matrix.Translation((BODY_OFFSET_X, 0.0, BODY_OFFSET_Z_ROOT))
        @ Matrix.Diagonal((BODY_SCALE_X, BODY_SCALE_Y, BODY_SCALE_Z, 1.0))
    )
    _bake_transform(obj, mat4)
    return obj


def _make_wheel_local(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    pos: tuple[float, float, float],
    tag: str,
    flip_y: bool = False,
) -> bpy.types.Object:
    obj = _append_baked_mesh(
        RETOPO_DIR / "guild_wagon_wheel_baked.blend",
        mats["M_FF_GuildWagonWheel"],
        f"WagonWheel_{tag}",
        col,
    )
    yaw = math.radians(-90.0 if flip_y else 90.0)
    _bake_transform(obj, Matrix.Rotation(yaw, 4, "Z"))

    verts = [v.co for v in obj.data.vertices]
    cx = 0.5 * (min(v.x for v in verts) + max(v.x for v in verts))
    cy = 0.5 * (min(v.y for v in verts) + max(v.y for v in verts))
    cz = 0.5 * (min(v.z for v in verts) + max(v.z for v in verts))
    raw_r = 0.25 * ((max(v.x for v in verts) - min(v.x for v in verts)) + (max(v.z for v in verts) - min(v.z for v in verts)))
    raw_w = max(v.y for v in verts) - min(v.y for v in verts)

    sr = WHEEL_RADIUS / max(raw_r, 1e-4)
    sw = WHEEL_WIDTH / max(raw_w, 1e-4)
    fit_m = (
        Matrix.Translation(pos)
        @ Matrix.Diagonal((sr, sw, sr, 1.0))
        @ Matrix.Translation((-cx, -cy, -cz))
    )
    _bake_transform(obj, fit_m)
    return obj


def _make_lantern_glows(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    body_obj: bpy.types.Object,
) -> list[bpy.types.Object]:
    """Seat subtle warm M_FF_EmberGlow lantern flame cores inside the twin front brass carriage lanterns."""
    verts = [v.co for v in body_obj.data.vertices]
    parts: list[bpy.types.Object] = []
    for side_lbl, sign_y in (("L", +1.0), ("R", -1.0)):
        cands = [
            v for v in verts
            if 1.85 <= v.x <= 3.10 and 2.15 <= v.z <= 3.25 and (v.y * sign_y) >= 1.00
        ]
        if cands:
            lx = sum(v.x for v in cands) / len(cands)
            ly = sum(v.y for v in cands) / len(cands)
            lz = sum(v.z for v in cands) / len(cands) - 0.04
        else:
            lx, ly, lz = 2.45, sign_y * 1.24, 2.68
        print(f"  [Lantern {side_lbl}] flame wick at ({lx:.3f}, {ly:.3f}, {lz:.3f}) m (cands={len(cands)})")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(
            bm,
            subdivisions=2,
            radius=0.052,
            matrix=Matrix.Translation((lx, ly, lz)) @ Matrix.Diagonal((1.0, 1.0, 1.35, 1.0)),
        )
        parts.append(mp.create_part(f"LanternGlow_{side_lbl}", bm, mats["M_FF_EmberGlow"], col, bevel_width=0.0))
    return parts


def _ensure_vertex_colors_white(mesh: bpy.types.Mesh) -> None:
    if "Col" not in mesh.color_attributes:
        mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    col_attr = mesh.color_attributes["Col"]
    for item in col_attr.data:
        item.color = (1.0, 1.0, 1.0, 1.0)
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(col_attr)


def _finalize_mesh(
    mesh_name: str,
    baked_parts: list[bpy.types.Object],
    proc_parts: list[bpy.types.Object],
    export_col: bpy.types.Collection,
    blend_out: Path,
    fbx_out: Path,
    budget_tris: int,
    cam_loc: Vector,
    target: Vector,
    cam_lens: float = 42.0,
    qa_out: Path | None = None,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] | None = None,
    mat_ucx: bpy.types.Material | None = None,
    add_vanilla_ref: bool = False,
) -> None:
    for p in proc_parts:
        mp.apply_box_uv(p.data, texels_per_meter=2.0)

    all_parts = list(baked_parts) + list(proc_parts)
    for o in all_parts:
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
            o.data.uv_layers.active_index = 0

    pre_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in all_parts)
    print(f"[{mesh_name}] Pre-export tris={pre_tris} (budget {budget_tris})")
    if pre_tris > budget_tris:
        raise RuntimeError(f"{mesh_name} tri count {pre_tris} exceeds budget {budget_tris}!")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in all_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = all_parts[0]
    if len(all_parts) > 1:
        bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = mesh_name
    hero.data.name = mesh_name
    _ensure_vertex_colors_white(hero.data)

    # Preserve UV0 UltraTex map; pack clean UV1 Lightmap
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    bm = bmesh.new()
    bm.from_mesh(hero.data)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    be = sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    if be > 0:
        raise RuntimeError(f"{mesh_name} has open boundary edges: {be}")

    if ucx_boxes and mat_ucx is not None:
        for ucx_name, center, size in ucx_boxes:
            ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_ucx, export_col, bevel_width=0.0, smooth=False)
            ucx.display_type = "WIRE"
            ucx.hide_render = True

    if add_vanilla_ref and VANILLA_CYBERWAGON_GLB.exists():
        ref_col = toolkit._get_or_create_collection("Reference_NonExport")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(VANILLA_CYBERWAGON_GLB))
        for new_obj in set(bpy.data.objects) - before:
            for c in list(new_obj.users_collection):
                c.objects.unlink(new_obj)
            ref_col.objects.link(new_obj)
            new_obj.display_type = "WIRE"
            new_obj.hide_render = True

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STUDIO_LIGHTS:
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
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris}, be={be}, mats={[m.name for m in hero.data.materials]}, uvs={[u.name for u in hero.data.uv_layers]}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
    if qa_out is not None:
        mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=cam_lens)


def build_body() -> None:
    col, mats = _setup_scene()
    body = _make_body_root(col, mats)
    glows = _make_lantern_glows(col, mats, body)
    _finalize_mesh(
        mesh_name="SM_FF_GuildTimberWagon_Body",
        baked_parts=[body],
        proc_parts=glows,
        export_col=col,
        blend_out=BLEND_DIR / "SM_FF_GuildTimberWagon_Body.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_GuildTimberWagon_Body.fbx",
        budget_tris=50000,
        cam_loc=Vector((7.2, -7.2, 4.2)),
        target=Vector((0.2, 0.0, 1.9)),
        cam_lens=44.0,
        qa_out=QA_DIR / "QA_SM_FF_GuildTimberWagon_Body.png",
    )


def build_wheel() -> None:
    col, mats = _setup_scene()
    wheel = _make_wheel_local(col, mats, (0.0, 0.0, 0.0), "Single", flip_y=False)
    _finalize_mesh(
        mesh_name="SM_FF_GuildTimberWagon_Wheel",
        baked_parts=[wheel],
        proc_parts=[],
        export_col=col,
        blend_out=BLEND_DIR / "SM_FF_GuildTimberWagon_Wheel.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_GuildTimberWagon_Wheel.fbx",
        budget_tris=5000,
        cam_loc=Vector((1.4, -1.7, 0.7)),
        target=Vector((0.0, 0.0, 0.0)),
        cam_lens=46.0,
    )


def build_proxy() -> None:
    col, mats = _setup_scene()
    body = _make_body_root(col, mats)
    glows = _make_lantern_glows(col, mats, body)

    lift = Matrix.Translation((0.0, 0.0, PROXY_GROUND_LIFT_Z))
    _bake_transform(body, lift)
    for g in glows:
        _bake_transform(g, lift)

    wheels: list[bpy.types.Object] = []
    for idx, (wx, wy, wz) in enumerate(WHEEL_POSITIONS_ROOT):
        wheels.append(_make_wheel_local(col, mats, (wx, wy, wz + PROXY_GROUND_LIFT_Z), f"P{idx}", flip_y=(wy < 0)))

    _finalize_mesh(
        mesh_name="SM_FF_GuildTimberWagon_Proxy",
        baked_parts=[body] + wheels,
        proc_parts=glows,
        export_col=col,
        blend_out=BLEND_DIR / "SM_FF_GuildTimberWagon_Proxy.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_GuildTimberWagon_Proxy.fbx",
        budget_tris=50000,
        cam_loc=Vector((7.5, -7.4, 4.1)),
        target=Vector((0.15, 0.0, 1.85)),
        cam_lens=44.0,
        qa_out=QA_DIR / "QA_SM_FF_GuildTimberWagon_Proxy.png",
        icon_256=ICON_DIR / "T_Icon_GuildTimberWagon_256.png",
        icon_512=ICON_DIR / "T_Icon_GuildTimberWagon_512.png",
        ucx_boxes=[("UCX_SM_FF_GuildTimberWagon_Proxy_01", (0.15, 0.0, 1.95), (6.40, 2.75, 3.85))],
        mat_ucx=mats["M_FF_WroughtIron"],
        add_vanilla_ref=True,
    )


def main() -> int:
    build_body()
    build_wheel()
    build_proxy()
    print("ALL GUILD TIMBER WAGON ASSETS BUILT & EXPORTED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
