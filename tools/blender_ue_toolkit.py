#!/usr/bin/env python3
"""
Blender 5.3.0 headless & interactive toolkit for FantisFactory -> Unreal Engine 5.6.1-CSS.

Subcommands (after `--`):
  init-template
      Build assets/blender/templates/FantisFactory_UE5_Starter.blend with:
        - Metric units (1m = 100 UE cm, +X forward, +Z up)
        - Reference_NonExport (1.8m Pioneer scale figure + 8m x 8m x 4m Foundation wireframe)
        - Studio_Icon_Rig (512x512 transparent isometric camera, 3-point lights, studio HDRI)
        - Export_Model collection
        - 7 pre-wired CC0 PBR asset-marked materials linked to assets/textures/ue_ready/
  register-asset-library
      Idempotently register <repo>/assets as "FantisFactory Assets" in Blender Asset Libraries.
  validate-export <blend_path> <fbx_out>
      Validate Export_Model objects (SM_*/UCX_*/SOCKET_*, UV0/UV1, unit scale) and export FBX.
  render-icon <blend_path> <out_256> <out_512>
      Headlessly render transparent 512x512 & downsampled 256x256 PNG build-menu icons.
  load-ref <ref_glb> <out_blend>
      Open FantisFactory_UE5_Starter.blend, import a vanilla reference .glb into
      Reference_NonExport as non-rendering wireframe (REF_Vanilla_*), log world size,
      and save <out_blend> ready for modeling.
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
UE_READY_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready"
HDRI_PATH = REPO_ROOT / "assets" / "textures" / "hdri" / "brown_photostudio_02_1k.hdr"
TEMPLATE_PATH = REPO_ROOT / "assets" / "blender" / "templates" / "FantisFactory_UE5_Starter.blend"

STARTER_MATERIALS: list[tuple[str, str]] = [
    ("M_FF_RoughStone", "old_stone_wall"),
    ("M_FF_CastleBrick", "castle_brick_01"),
    ("M_FF_Copper", "Metal047B"),
    ("M_FF_MithrilSteel", "Metal055A"),
    ("M_FF_Leather", "brown_leather"),
    ("M_FF_DressedStone", "monastery_stone_floor"),
    ("M_FF_PatinaCopper", "Metal035"),
    ("M_FF_StoneCobble", "cobblestone_01"),
]

CUSTOM_STARTER_MATERIALS: dict[str, tuple[Path, Path, Path]] = {
    "M_FF_PortVoid": (
        REPO_ROOT / "assets" / "textures" / "custom" / "port_void" / "T_FF_PortVoid_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "port_void" / "T_FF_PortVoid_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "port_void" / "T_FF_PortVoid_ORM.png",
    ),
    "M_FF_TimberPlanks": (
        REPO_ROOT / "assets" / "textures" / "custom" / "timber_planks" / "T_FF_TimberPlanks_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "timber_planks" / "T_FF_TimberPlanks_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "timber_planks" / "T_FF_TimberPlanks_ORM.png",
    ),
    "M_FF_WarmOak": (
        REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt" / "T_FF_WarmOak_BC.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "timber_planks" / "T_FF_TimberPlanks_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "timber_planks" / "T_FF_TimberPlanks_ORM.png",
    ),
    "M_FF_WroughtIron": (
        REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_ORM.png",
    ),
    "M_FF_Brass": (
        REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_ORM.png",
    ),
    "M_FF_DarkBasalt": (
        REPO_ROOT / "assets" / "textures" / "custom" / "dark_basalt" / "T_FF_DarkBasalt_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dark_basalt" / "T_FF_DarkBasalt_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dark_basalt" / "T_FF_DarkBasalt_ORM.png",
    ),
    "M_FF_GoldenStraw": (
        REPO_ROOT / "assets" / "textures" / "custom" / "golden_straw" / "T_FF_GoldenStraw_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "golden_straw" / "T_FF_GoldenStraw_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "golden_straw" / "T_FF_GoldenStraw_ORM.png",
    ),
    "M_FF_ThatchedStraw": (
        REPO_ROOT / "assets" / "textures" / "custom" / "thatched_straw" / "T_FF_ThatchedStraw_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "thatched_straw" / "T_FF_ThatchedStraw_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "thatched_straw" / "T_FF_ThatchedStraw_ORM.png",
    ),
    "M_FF_DressedStoneFoundation": (
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_foundation" / "T_FF_DressedStoneFoundation_ORM.png",
    ),
    "M_FF_DressedStoneWall": (
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_wall" / "T_FF_DressedStoneWall_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_wall" / "T_FF_DressedStoneWall_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "dressed_stone_wall" / "T_FF_DressedStoneWall_ORM.png",
    ),
    "M_FF_SailCanvas": (
        REPO_ROOT / "assets" / "textures" / "custom" / "sail_canvas" / "T_FF_SailCanvas_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "sail_canvas" / "T_FF_SailCanvas_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "sail_canvas" / "T_FF_SailCanvas_ORM.png",
    ),
    "M_FF_QuartzCrystal": (
        REPO_ROOT / "assets" / "textures" / "custom" / "quartz_crystal" / "T_FF_QuartzCrystal_BaseColor.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "quartz_crystal" / "T_FF_QuartzCrystal_NormalDX.png",
        REPO_ROOT / "assets" / "textures" / "custom" / "quartz_crystal" / "T_FF_QuartzCrystal_ORM.png",
    ),
}


def _get_or_create_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
    root = parent or bpy.context.scene.collection
    if col.name not in root.children:
        root.children.link(col)
    return col


def _link_exclusively(obj: bpy.types.Object, target_col: bpy.types.Collection) -> None:
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    target_col.objects.link(obj)


def _load_image(path: Path, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _build_pbr_material_from_paths(
    mat_name: str, bc_path: Path, nx_path: Path, orm_path: Path
) -> bpy.types.Material:
    for p in (bc_path, nx_path, orm_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing PBR texture for '{mat_name}': {p}")

    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.use_fake_user = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-860, 0)

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 260)
    tex_bc.image = _load_image(bc_path, "sRGB")
    nt.links.new(tex_coord.outputs["UV"], tex_bc.inputs["Vector"])
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.location = (-560, -20)
    tex_orm.image = _load_image(orm_path, "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_orm.inputs["Vector"])

    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    sep_orm.location = (-260, -20)
    nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nx = nt.nodes.new("ShaderNodeTexImage")
    tex_nx.location = (-560, -320)
    tex_nx.image = _load_image(nx_path, "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_nx.inputs["Vector"])

    # Flip DX green (-Y) -> OpenGL (+Y) for accurate Blender viewport/icon preview
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -320)
    nt.links.new(tex_nx.outputs["Color"], sep_n.inputs["Color"])

    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-120, -340)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])

    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -320)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])

    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (60, -140)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    mat.asset_mark()
    return mat


def _build_pbr_material(mat_name: str, pack_id: str) -> bpy.types.Material:
    if mat_name in CUSTOM_STARTER_MATERIALS:
        bc_path, nx_path, orm_path = CUSTOM_STARTER_MATERIALS[mat_name]
        return _build_pbr_material_from_paths(mat_name, bc_path, nx_path, orm_path)
    pack_dir = UE_READY_DIR / pack_id
    bc_path = pack_dir / f"T_{pack_id}_BaseColor.png"
    nx_path = pack_dir / f"T_{pack_id}_NormalDX.png"
    orm_path = pack_dir / f"T_{pack_id}_ORM.png"
    return _build_pbr_material_from_paths(mat_name, bc_path, nx_path, orm_path)


def _setup_world_hdri(scene: bpy.types.Scene) -> None:
    if not HDRI_PATH.exists():
        raise FileNotFoundError(f"Missing Studio HDRI at {HDRI_PATH}")
    world = scene.world or bpy.data.worlds.new("FantisFactory_Studio_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (320, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (100, 0)
    bg.inputs["Strength"].default_value = 1.1
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-220, 0)
    env.image = _load_image(HDRI_PATH, "Linear Rec.709")

    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _point_at(obj: bpy.types.Object, target: Vector) -> None:
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def cmd_init_template() -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    _setup_world_hdri(scene)

    ref_col = _get_or_create_collection("Reference_NonExport")
    rig_col = _get_or_create_collection("Studio_Icon_Rig")
    _get_or_create_collection("Export_Model")

    # 1.8m Pioneer scale silhouette at X = -2.2m for quick visual reference
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=1.8, location=(-2.2, 0.0, 0.9))
    pioneer = bpy.context.active_object
    pioneer.name = "REF_Pioneer_180cm"
    pioneer.display_type = "WIRE"
    pioneer.hide_render = True
    _link_exclusively(pioneer, ref_col)

    # 8m x 8m x 4m Satisfactory Foundation wireframe (base sitting at Z = 0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 2.0))
    foundation = bpy.context.active_object
    foundation.name = "REF_Foundation_8x8x4m"
    foundation.scale = (8.0, 8.0, 4.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    foundation.display_type = "WIRE"
    foundation.hide_render = True
    _link_exclusively(foundation, ref_col)

    # Studio Icon Camera (isometric 3-quarter view aimed at Z = 1.0m)
    cam_data = bpy.data.cameras.new("Studio_Icon_Camera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("Studio_Icon_Camera", cam_data)
    cam_obj.location = (5.2, -5.2, 4.2)
    _point_at(cam_obj, Vector((0.0, 0.0, 1.0)))
    _link_exclusively(cam_obj, rig_col)
    scene.camera = cam_obj

    # 3-point studio lighting
    lights = [
        ("Studio_Key_Light", (4.5, -4.0, 5.5), 350.0, 2.5, (1.0, 0.95, 0.88)),
        ("Studio_Fill_Light", (-5.0, -3.0, 3.5), 140.0, 3.5, (0.82, 0.90, 1.0)),
        ("Studio_Rim_Light", (-3.5, 5.0, 4.5), 220.0, 2.0, (0.75, 0.92, 1.0)),
    ]
    for lname, loc, energy, size, color in lights:
        ldata = bpy.data.lights.new(name=lname, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        _point_at(lobj, Vector((0.0, 0.0, 1.0)))
        _link_exclusively(lobj, rig_col)

    for mat_name, pack_id in STARTER_MATERIALS:
        _build_pbr_material(mat_name, pack_id)
    for mat_name, (bc_path, nx_path, orm_path) in CUSTOM_STARTER_MATERIALS.items():
        _build_pbr_material_from_paths(mat_name, bc_path, nx_path, orm_path)

    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(TEMPLATE_PATH))
    print(f"[OK] Saved UE5 starter template -> {TEMPLATE_PATH}")
    return 0


def cmd_register_asset_library() -> int:
    assets_path = str(REPO_ROOT / "assets")
    libs = bpy.context.preferences.filepaths.asset_libraries
    existing = next((lib for lib in libs if lib.name == "FantisFactory Assets"), None)
    if existing is None:
        bpy.ops.preferences.asset_library_add(directory=assets_path)
        libs[-1].name = "FantisFactory Assets"
    else:
        existing.path = assets_path
    bpy.ops.wm.save_userpref()
    print(f"[OK] Registered Blender Asset Library 'FantisFactory Assets' -> {assets_path}")
    return 0


def cmd_validate_export(blend_path: Path, fbx_out: Path) -> int:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    export_col = bpy.data.collections.get("Export_Model")
    if export_col is None or len(export_col.objects) == 0:
        raise RuntimeError(f"Export_Model collection missing or empty in {blend_path}")

    errors: list[str] = []
    bpy.ops.object.select_all(action="DESELECT")

    for obj in export_col.objects:
        if not obj.name.startswith(("SM_", "UCX_", "SOCKET_", "LOD_")):
            errors.append(f"Invalid Export_Model object prefix: {obj.name} (expected SM_*, UCX_*, SOCKET_*, or LOD_*)")
        if any(abs(s - 1.0) > 1e-3 for s in obj.scale):
            errors.append(f"Unapplied non-unit scale on {obj.name}: {tuple(obj.scale)}")
        if obj.type == "MESH" and obj.name.startswith("SM_"):
            uv_count = len(obj.data.uv_layers)
            if uv_count < 2:
                errors.append(f"StaticMesh {obj.name} needs >=2 UV layers (UV0 texture + UV1 lightmap), got {uv_count}")
            if len(obj.data.materials) == 0:
                errors.append(f"StaticMesh {obj.name} has no assigned material slots")
        obj.select_set(True)

    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import zfighting_fix

    moved = zfighting_fix.resolve_zfighting(export_col)
    if moved > 0:
        print(f"[INFO] Resolved Z-fighting ({moved} vertex adjustments) in {blend_path.name}")

    fbx_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_out),
        use_selection=True,
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        colors_type="LINEAR",
        axis_forward="X",
        axis_up="Z",
    )
    print(f"[OK] Validated and exported UE5 FBX -> {fbx_out}")
    return 0


def configure_fast_cycles_device(scene: bpy.types.Scene) -> str:
    """Enable Cycles OptiX/CUDA GPU rendering when available, with CPU fallback."""
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dev_type]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    return dev_type
            except Exception:
                continue
    except Exception:
        pass
    scene.cycles.device = "CPU"
    return "CPU"


def auto_frame_icon_camera(
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    fill_ndc: float = 0.86,
) -> bool:
    """Analytically re-position icon camera along its current view axis to fill [-fill_ndc, +fill_ndc] NDC."""
    if cam is None or cam.data is None:
        return False

    export_col = bpy.data.collections.get("Export_Model")
    pool = list(export_col.objects) if export_col is not None else list(scene.objects)
    mesh_objs = [
        o
        for o in pool
        if o.type == "MESH"
        and not o.hide_render
        and not o.name.startswith(("UCX_", "SOCKET_", "LOD_", "REF_"))
    ]
    if not mesh_objs and export_col is not None:
        mesh_objs = [
            o
            for o in scene.objects
            if o.type == "MESH"
            and not o.hide_render
            and not o.name.startswith(("UCX_", "SOCKET_", "LOD_", "REF_"))
        ]
    if not mesh_objs:
        return False

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    all_pts: list[np.ndarray] = []
    for obj in mesh_objs:
        eval_obj = obj.evaluated_get(depsgraph)
        me = eval_obj.to_mesh()
        try:
            n_verts = len(me.vertices)
            if n_verts == 0:
                continue
            raw = np.empty(n_verts * 3, dtype=np.float64)
            me.vertices.foreach_get("co", raw)
            verts = raw.reshape((n_verts, 3))
            mw = np.asarray(eval_obj.matrix_world, dtype=np.float64)
            all_pts.append(verts @ mw[:3, :3].T + mw[:3, 3])
        finally:
            eval_obj.to_mesh_clear()

    if not all_pts:
        return False
    pts = np.vstack(all_pts)
    if len(pts) < 2:
        return False

    cam_mw = cam.matrix_world.copy()
    rot_quat = cam_mw.to_quaternion()
    for con in cam.constraints:
        con.mute = True

    rot3 = cam_mw.to_3x3()
    right = np.asarray((rot3 @ Vector((1.0, 0.0, 0.0))).normalized(), dtype=np.float64)
    up = np.asarray((rot3 @ Vector((0.0, 1.0, 0.0))).normalized(), dtype=np.float64)
    forward = np.asarray((rot3 @ Vector((0.0, 0.0, -1.0))).normalized(), dtype=np.float64)

    center = (pts.min(axis=0) + pts.max(axis=0)) * 0.5
    rel = pts - center
    u = rel @ right
    v = rel @ up
    w = rel @ forward

    span_uv = max(float(u.max() - u.min()), float(v.max() - v.min()), 1e-4)
    w_min = float(w.min())
    w_max = float(w.max())

    if cam.data.type == "ORTHO":
        cam.data.ortho_scale = span_uv / fill_ndc
        du = 0.5 * float(u.min() + u.max())
        dv = 0.5 * float(v.min() + v.max())
        dist = max(5.0, (w_max - w_min) * 2.0) - w_min
    else:
        sensor = cam.data.sensor_height if cam.data.sensor_fit == "VERTICAL" else cam.data.sensor_width
        tan_half = max((float(sensor) * 0.5) / float(cam.data.lens), 1e-4)

        def eval_ndc_half_span(dist_val: float) -> tuple[float, float, float]:
            depth = np.maximum(w + dist_val, 1e-4)
            inv_z = 1.0 / (depth * tan_half)
            du_v = 0.5 * float(u.min() + u.max())
            dv_v = 0.5 * float(v.min() + v.max())
            mean_inv = float(inv_z.mean())
            for _ in range(8):
                nx = (u - du_v) * inv_z
                ny = (v - dv_v) * inv_z
                du_v += 0.35 * float(nx.min() + nx.max()) / mean_inv
                dv_v += 0.35 * float(ny.min() + ny.max()) / mean_inv
            nx = (u - du_v) * inv_z
            ny = (v - dv_v) * inv_z
            half_span = max(0.5 * float(nx.max() - nx.min()), 0.5 * float(ny.max() - ny.min()))
            return half_span, du_v, dv_v

        d_lo = -w_min + max(0.04, span_uv * 0.02)
        d_hi = max(d_lo * 2.0, -w_min + span_uv / (fill_ndc * tan_half))
        while eval_ndc_half_span(d_hi)[0] > fill_ndc and d_hi < 1e5:
            d_hi *= 2.0

        for _ in range(24):
            d_mid = 0.5 * (d_lo + d_hi)
            hs, _, _ = eval_ndc_half_span(d_mid)
            if hs > fill_ndc:
                d_lo = d_mid
            else:
                d_hi = d_mid

        dist = 0.5 * (d_lo + d_hi)
        _, du, dv = eval_ndc_half_span(dist)

    cam.location = Vector(center - dist * forward + du * right + dv * up)
    if cam.rotation_mode == "QUATERNION":
        cam.rotation_quaternion = rot_quat
    else:
        cam.rotation_euler = rot_quat.to_euler(cam.rotation_mode)

    near_dist = max(0.01, dist + w_min)
    far_dist = max(near_dist + 10.0, dist + w_max)
    cam.data.clip_start = min(float(cam.data.clip_start), max(0.01, near_dist * 0.25))
    cam.data.clip_end = max(float(cam.data.clip_end), far_dist * 4.0)
    return True


def cmd_render_icon(blend_path: Path, out_256: Path, out_512: Path) -> int:
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    from normalize_icons import normalize_icon_pair  # noqa: E402

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    cam = bpy.data.objects.get("Studio_Icon_Camera") or scene.camera
    if cam is not None:
        scene.camera = cam
        auto_frame_icon_camera(scene, cam, fill_ndc=0.86)

    configure_fast_cycles_device(scene)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    out_512.parent.mkdir(parents=True, exist_ok=True)
    out_256.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ff_icon_render_") as tmpdir_str:
        tmp_png = Path(tmpdir_str) / "raw_640.png"
        scene.render.filepath = str(tmp_png)
        try:
            bpy.ops.render.render(write_still=True)
        except Exception:
            scene.cycles.device = "CPU"
            bpy.ops.render.render(write_still=True)
        normalize_icon_pair(tmp_png, out_512, out_256)

    print(f"[OK] Rendered & normalized icons (~92% fill): {out_512} & {out_256}")
    return 0


def cmd_load_ref(ref_glb: Path, out_blend: Path) -> int:
    if not ref_glb.exists():
        raise FileNotFoundError(f"Reference GLB not found: {ref_glb}")
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Starter template not found: {TEMPLATE_PATH}; run init-template first.")

    bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE_PATH))
    ref_col = _get_or_create_collection("Reference_NonExport")

    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(ref_glb))
    new_objs = [o for o in bpy.data.objects if o.as_pointer() not in existing]
    if not new_objs:
        raise RuntimeError(f"No objects imported from reference GLB: {ref_glb}")

    for obj in new_objs:
        if not obj.name.startswith("REF_Vanilla_"):
            obj.name = f"REF_Vanilla_{obj.name}"
        _link_exclusively(obj, ref_col)
        obj.display_type = "WIRE"
        obj.hide_render = True

    bpy.context.view_layer.update()
    pts = [
        obj.matrix_world @ Vector(corner)
        for obj in new_objs
        if obj.type == "MESH"
        for corner in obj.bound_box
    ]
    if pts:
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        sz = [mx[i] - mn[i] for i in range(3)]
        print(f"[OK] Loaded vanilla reference {ref_glb.name} ({len(new_objs)} obj). World size: {sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f} m")
    else:
        print(f"[OK] Loaded vanilla reference {ref_glb.name} ({len(new_objs)} non-mesh obj)")

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"[OK] Saved reference modeling scene -> {out_blend}")
    return 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not argv:
        print("Usage: blender --background --python tools/blender_ue_toolkit.py -- <subcommand> [args]", file=sys.stderr)
        return 1

    cmd = argv[0]
    if cmd == "init-template":
        return cmd_init_template()
    if cmd == "register-asset-library":
        return cmd_register_asset_library()
    if cmd == "validate-export" and len(argv) == 3:
        return cmd_validate_export(Path(argv[1]).resolve(), Path(argv[2]).resolve())
    if cmd == "render-icon" and len(argv) == 4:
        return cmd_render_icon(Path(argv[1]).resolve(), Path(argv[2]).resolve(), Path(argv[3]).resolve())
    if cmd == "load-ref" and len(argv) == 3:
        return cmd_load_ref(Path(argv[1]).resolve(), Path(argv[2]).resolve())

    print(f"Unknown command or invalid arguments: {argv}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
