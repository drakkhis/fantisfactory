#!/usr/bin/env python3
"""
Modular Blender 5.3.0 assembly & export script for the Ironclad Knight Automaton
(Separate Guild Shop Factory Cart variant — High-Poly Hero Tier <= 50k tris).

Assembles the 4 Cycles-baked Direct3D-V3 + UltraTex 2K PBR sculpts:
  1. medieval_automaton_torso_head_baked.blend     (20,000 tris)
  2. medieval_automaton_chassis_saddle_baked.blend (18,000 tris)
  3. medieval_automaton_wheel_baked.blend          ( 4,000 tris)
  4. medieval_automaton_windup_key_baked.blend     ( 2,998 tris)
plus lightweight procedural wrought-iron & oak hardware (SteerYoke, Siren, LampPost, Dispenser)
aligned strictly to the verified SK_Golfcart_01 skeleton.

Exports (under assets/exports/shop/meshes/ & assets/exports/shop/icons/):
  - SM_FF_MedievalAutomaton_Body.fbx       (Torso + Chassis + Iron LampPost in `body`-bone local space, shifted Z=-0.2717m)
  - SM_FF_MedievalAutomaton_Wheel.fbx      (Oak & iron-cleated wheel centered at (0,0,0), R=0.128m, width=0.092m, axle along Y)
  - SM_FF_MedievalAutomaton_Key.fbx        (Wrought-iron wind-up key shaft pivot at (0,0,0) extending along -X for X-roll spin)
  - SM_FF_MedievalAutomaton_SteerYoke.fbx  (Wrought-iron & oak shoulder steering handles on `steeringwheel` bone)
  - SM_FF_MedievalAutomaton_Siren.fbx      (Blackened wrought-iron Gothic carriage lantern with ember core)
  - SM_FF_MedievalAutomaton_Dispenser.fbx  (Oak & wrought-iron knight's carrying chest for Equip_FF_MedievalAutomatonDispenser)
  - SM_FF_MedievalAutomaton_Proxy.fbx      (Full assembled vehicle grounded at Z=0 + T_Icon_MedievalAutomaton_{256,512})

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_medieval_automaton.py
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
VANILLA_GOLFCART_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Vehicle"
    / "Golfcart"
    / "Mesh"
    / "SK_Golfcart_01.glb"
)

MESH_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "meshes"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop" / "vehicles"
QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"

for d in (MESH_EXPORT_DIR, ICON_DIR, BLEND_DIR, QA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Verified SK_Golfcart_01 bone anchors (World space, Blender meters: +X front, +Y left, +Z up)
BODY_BONE_Z = 0.2717
WHEEL_FRONT_X = +0.4713
WHEEL_BACK_X = -0.3880
WHEEL_BONE_Z = +0.1085
# Wheel visual centerline sits at Y = +/-0.276 m (offset +/-6.23 cm outward from bone Y = +/-0.2137 m along spin axis Y)
WHEEL_VISUAL_Y = 0.2760
WHEEL_POSITIONS_WORLD = [
    (WHEEL_FRONT_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_FRONT_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
]
STEER_BONE_WORLD = Vector((+0.3665, 0.0, +0.8277))
STEER_BONE_PITCH_DEG = 15.0

# Rear carriage-lantern & wind-up key anchors matching the Medieval chassis geometry
# (UE body-local = Blender (+x*100, -y*100, +(z - BODY_BONE_Z)*100))
SIREN_CARRIAGE_WORLD = Vector((-0.565, -0.235, +0.525))
KEY_MOUNT_WORLD = Vector((-0.680, 0.0, +0.280))

STUDIO_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.0)), 480.0, 2.0),
    ("Studio_Fill_Light", Vector((-2.6, -2.0, 2.0)), 240.0, 2.5),
    ("Studio_Rim_Light", Vector((-2.0, 2.8, 2.6)), 320.0, 2.0),
]

BAKED_PIECES = {
    "torso": (
        RETOPO_DIR / "medieval_automaton_torso_head_baked.blend",
        "M_FF_MedievalAutomatonTorsoHead",
        TEX_CUSTOM_DIR / "medieval_automaton_torso_head",
        "MedievalAutomatonTorsoHead",
    ),
    "chassis": (
        RETOPO_DIR / "medieval_automaton_chassis_saddle_baked.blend",
        "M_FF_MedievalAutomatonChassisSaddle",
        TEX_CUSTOM_DIR / "medieval_automaton_chassis_saddle",
        "MedievalAutomatonChassisSaddle",
    ),
    "wheel": (
        RETOPO_DIR / "medieval_automaton_wheel_baked.blend",
        "M_FF_MedievalAutomatonWheel",
        TEX_CUSTOM_DIR / "medieval_automaton_wheel",
        "MedievalAutomatonWheel",
    ),
    "key": (
        RETOPO_DIR / "medieval_automaton_windup_key_baked.blend",
        "M_FF_MedievalAutomatonWindupKey",
        TEX_CUSTOM_DIR / "medieval_automaton_windup_key",
        "MedievalAutomatonWindupKey",
    ),
}


def _build_baked_material(mat_name: str, bc_path: Path, orm_path: Path, ndx_path: Path) -> bpy.types.Material:
    """Create or reuse a Cycles/Eevee Principled PBR material from DirectX 2K maps."""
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

    # BaseColor
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    img_bc = bpy.data.images.load(str(bc_path), check_existing=True)
    img_bc.colorspace_settings.name = "sRGB"
    t_bc.image = img_bc

    # ORM (R=AO, G=Roughness, B=Metallic)
    t_orm = nt.nodes.new("ShaderNodeTexImage")
    img_orm = bpy.data.images.load(str(orm_path), check_existing=True)
    img_orm.colorspace_settings.name = "Non-Color"
    t_orm.image = img_orm

    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep_orm.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.40
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(sep_orm.outputs["Red"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    # NormalDX -> flip Green channel back to OpenGL for Blender preview
    t_n = nt.nodes.new("ShaderNodeTexImage")
    img_n = bpy.data.images.load(str(ndx_path), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    t_n.image = img_n

    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0

    nt.links.new(t_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    for key, (_blend_p, std_mat, tex_dir, stem) in BAKED_PIECES.items():
        bc_p = tex_dir / f"T_FF_{stem}_BaseColor.png"
        orm_p = tex_dir / f"T_FF_{stem}_ORM.png"
        ndx_p = tex_dir / f"T_FF_{stem}_NormalDX.png"
        mats[key] = _build_baked_material(std_mat, bc_p, orm_p, ndx_p)
    return export_col, mats


def _append_baked_mesh(
    piece_key: str,
    obj_name: str,
    export_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Append LowMesh from a Cycles-baked .blend, keeping its UltraTex UVMap & smooth normals intact."""
    blend_path = BAKED_PIECES[piece_key][0]
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        assert "LowMesh" in data_from.objects, f"LowMesh missing in {blend_path}"
        data_to.objects = ["LowMesh"]

    obj = data_to.objects[0]
    obj.name = obj_name
    obj.data.name = f"{obj_name}_Mesh"
    export_col.objects.link(obj)

    obj.data.materials.clear()
    obj.data.materials.append(mats[piece_key])

    while len(obj.data.uv_layers) < 2:
        obj.data.uv_layers.new(name="Lightmap")
    obj.data.uv_layers[0].name = "UVMap"
    obj.data.uv_layers[1].name = "Lightmap"
    obj.data.uv_layers.active_index = 0
    return obj


def _bake_transform_into_mesh(obj: bpy.types.Object, mat4: Matrix) -> None:
    """Apply a 4x4 transform matrix directly to mesh data so origin stays at (0,0,0) and UVs remain untouched."""
    obj.data.transform(mat4)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()


def _prep_procedural_part(obj: bpy.types.Object, texels_per_meter: float = 1.2) -> bpy.types.Object:
    """Box-UV + WeightedNormal a procedural part BEFORE joining with baked Direct3D meshes."""
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    mp.apply_box_uv(obj.data, texels_per_meter=texels_per_meter, strip_tag=True)
    mp.apply_weighted_normals(obj)
    while len(obj.data.uv_layers) < 2:
        obj.data.uv_layers.new(name="Lightmap")
    obj.data.uv_layers[0].name = "UVMap"
    obj.data.uv_layers[1].name = "Lightmap"
    obj.data.uv_layers.active_index = 0
    return obj


def _ensure_vertex_colors_white(mesh: bpy.types.Mesh) -> None:
    """Guarantee a white BYTE_COLOR 'Col' attribute exists for UE5 vertex color parity."""
    attr = mesh.color_attributes.get("Col")
    if attr is None:
        attr = mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    data = [1.0, 1.0, 1.0, 1.0] * len(attr.data)
    attr.data.foreach_set("color", data)


def _finalize_automaton_mesh(
    mesh_name: str,
    baked_parts: list[bpy.types.Object],
    proc_parts: list[bpy.types.Object],
    export_col: bpy.types.Collection,
    cam_loc: Vector,
    target: Vector,
    blend_out: Path,
    fbx_out: Path,
    budget_tris: int = 50000,
    icon_256: Path | None = None,
    icon_512: Path | None = None,
    qa_out: Path | None = None,
    cam_lens: float = 45.0,
    proc_tpm: float = 1.25,
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]] | None = None,
    mat_ucx: bpy.types.Material | None = None,
    add_vanilla_ref: bool = False,
) -> None:
    """Join baked (UV-preserved) + procedural (box-UVed) parts, populate UV1 Lightmap, export FBX, render QA/icons."""
    for p in proc_parts:
        _prep_procedural_part(p, texels_per_meter=proc_tpm)

    all_parts = list(baked_parts) + list(proc_parts)
    assert all_parts, f"No parts supplied for {mesh_name}"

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

    # Standardize UV0 (NEVER overwrite UV0!) and pack UV1 Lightmap cleanly across the joined mesh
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

    if ucx_boxes and mat_ucx is not None:
        for ucx_name, center, size in ucx_boxes:
            ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mat_ucx, export_col, bevel_width=0.0, smooth=False)
            ucx.display_type = "WIRE"
            ucx.hide_render = True

    if add_vanilla_ref and VANILLA_GOLFCART_GLB.exists():
        ref_col = toolkit._get_or_create_collection("Reference_NonExport")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(VANILLA_GOLFCART_GLB))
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
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris}, mats={[m.name for m in hero.data.materials]}, uvs={[u.name for u in hero.data.uv_layers]}"
    )

    blend_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    if icon_256 is not None and icon_512 is not None:
        toolkit.cmd_render_icon(blend_out, icon_256, icon_512)
    if qa_out is not None:
        mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=cam_lens)


# ---------------------------------------------------------------------------
# Modular Part Builders (World Space, then shifted to bone pivot)
# ---------------------------------------------------------------------------

def _make_chassis_world(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Oak & wrought-iron chassis + leather warhorse saddle aligned to SK_Golfcart_01 wheelbase."""
    obj = _append_baked_mesh("chassis", "MedievalAutomaton_Chassis", col, mats)
    # After RotZ(+90 deg):
    #   Front axle center: (+0.2325, +/-0.3255, -0.1241)
    #   Rear axle center:  (-0.2558, +/-0.3260, -0.1230)
    #   Raw wheelbase: 0.4883 m -> target 0.8593 m
    sx = 0.8593 / 0.4883
    sy = 1.06  # Stout oak deck cradling the Knight's bolted turret collar with fenders arching cleanly over the wheels
    sz = 1.55  # Height ~0.483 m, ground clearance +5.8 cm, front deck Z=+0.329 m, saddle top Z=+0.541 m
    dx = WHEEL_FRONT_X - (0.2325 * sx)
    dz = WHEEL_BONE_Z - (-0.1235 * sz)
    mat4 = (
        Matrix.Translation((dx, 0.0, dz))
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
        @ Matrix.Rotation(math.pi / 2.0, 4, "Z")
    )
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_torso_world(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Blackened wrought-iron Knight bust seated cleanly atop the front oak-and-iron turret socket."""
    obj = _append_baked_mesh("torso", "MedievalAutomaton_Torso", col, mats)
    # After RotZ(+90 deg): Knight faces +X, shoulders along Y, waist collar Z_min=-0.3041, hands Z_min=-0.4158, helm top Z=+0.4150
    scale = 1.04
    # X=+0.445 keeps the Pioneer's steering yoke grips emerging cleanly behind the shoulders/backpack and gauntlets clear of front wheels
    # Z=+0.665 lifts gauntlets cleanly above front fenders while a wrought-iron turret riser bolts the collar to the oak deck
    mat4 = (
        Matrix.Translation((+0.445, 0.0, +0.665))
        @ Matrix.Rotation(math.radians(5.0), 4, "Y")
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
        @ Matrix.Rotation(math.pi / 2.0, 4, "Z")
    )
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_wheel_local(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    world_pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tag: str = "Single",
) -> bpy.types.Object:
    """8-spoke oak & iron-cleated medieval cart wheel centered at world_pos (R=0.128m, width=0.092m, axle along Y)."""
    obj = _append_baked_mesh("wheel", f"MedievalAutomaton_Wheel_{tag}", col, mats)
    # Raw: X=0.9503, Y=0.3125, Z=0.9520
    sx = 0.256 / 0.9503
    sy = 0.092 / 0.3125
    sz = 0.256 / 0.9520
    mat4 = Matrix.Translation(world_pos) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_key_local(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    world_pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tag: str = "Single",
) -> bpy.types.Object:
    """Forged blackened wrought-iron wind-up key with shaft pivot at world_pos extending backward along -X."""
    obj = _append_baked_mesh("key", f"MedievalAutomaton_Key_{tag}", col, mats)
    # Raw: Z=[-0.4759, +0.4753] (shaft tip at -0.4759, wide Gothic bow loops along X at +0.4753)
    # Shift +0.4759 in Z -> shaft tip at 0; rotate -90° around Y -> +Z maps to -X, +X (loops) maps to +Z
    scale = 0.39
    mat4 = (
        Matrix.Translation(world_pos)
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
        @ Matrix.Rotation(-math.pi / 2.0, 4, "Y")
        @ Matrix.Translation((0.0, 0.0, +0.4759))
    )
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_lamppost_world(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Sturdy blackened wrought-iron Gothic carriage-lantern bracket beside the rear-right saddlebag."""
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    parts: list[bpy.types.Object] = []

    p0 = (-0.550, -0.235, +0.265)
    p1 = (-0.578, -0.246, +0.430)
    p2 = (-0.565, -0.235, +0.480)
    parts.append(mp.create_part("LampPost_Seg_0", mp.bm_beam(p0, p1, 0.024, 0.024), iron, col, 0.0))
    parts.append(mp.create_part("LampPost_Seg_1", mp.bm_beam(p1, p2, 0.020, 0.020), iron, col, 0.0))
    parts.append(mp.create_part("LampPost_Brace", mp.bm_beam((-0.515, -0.220, +0.320), p1, 0.014, 0.014), iron, col, 0.0))
    parts.append(mp.create_part("LampPost_Base", mp.bm_cylinder(p0, 0.036, 0.032, 8, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("LampPost_Collar", mp.bm_cylinder(p1, 0.022, 0.024, 8, "Z"), oak, col, 0.0))
    parts.append(mp.create_part("LampPost_Cradle", mp.bm_cylinder(p2, 0.036, 0.022, 8, "Z"), iron, col, 0.0))
    # Bolted wrought-iron turret riser ring anchoring the Knight's waist collar firmly to the oak deck
    parts.append(mp.create_part("Turret_Riser", mp.bm_cylinder((+0.455, 0.0, +0.340), 0.205, 0.058, 16, "Z"), iron, col, 0.0))
    return parts


def _make_steeryoke_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """
    Wrought-iron & oak medieval tiller/reins steering yoke in `steeringwheel` bone local space.
    Pioneer hand sockets (steeringwheelSocket_l/r) are at Blender local:
      Left:  (-0.062, +0.158, -0.042) m
      Right: (-0.075, -0.159, -0.029) m
    """
    iron = mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    # Forged octagonal wrought-iron central boss & heraldic crest plate
    parts.append(mp.create_part("Steer_Hub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.050, 0.038, 8, "X"), iron, col, 0.0))
    parts.append(mp.create_part("Steer_BossRing", mp.bm_tube_ring((-0.022, 0.0, 0.0), 0.040, 0.026, 0.014, 8, "X"), iron, col, 0.0))
    parts.append(mp.create_part("Steer_Stem", mp.bm_beam((0.0, 0.0, 0.0), (+0.075, 0.0, -0.085), 0.026, 0.026), iron, col, 0.0))

    # Twin forged wrought-iron tiller arms out to exact Pioneer hand sockets + oak/leather wrapped grips
    for side, gy, gz in (("L", +0.158, -0.036), ("R", -0.159, -0.036)):
        sgn = 1.0 if gy > 0 else -1.0
        elbow = (-0.018, sgn * 0.115, -0.015)
        grip_in = (-0.064, sgn * 0.128, gz)
        grip_out = (-0.074, sgn * 0.215, gz - 0.008)
        parts.append(mp.create_part(f"Steer_ArmA_{side}", mp.bm_beam((0.0, sgn * 0.025, 0.0), elbow, 0.020, 0.020), iron, col, 0.0))
        parts.append(mp.create_part(f"Steer_ArmB_{side}", mp.bm_beam(elbow, grip_in, 0.019, 0.019), iron, col, 0.0))
        parts.append(mp.create_part(f"Steer_Grip_{side}", mp.bm_beam(grip_in, grip_out, 0.025, 0.025), oak, col, 0.0))
        parts.append(mp.create_part(f"Steer_Wrap_{side}", mp.bm_cylinder((-0.069, sgn * 0.172, gz - 0.004), 0.018, 0.052, 10, "Y"), leather, col, 0.0))
        parts.append(mp.create_part(f"Steer_CapIn_{side}", mp.bm_cylinder(grip_in, 0.020, 0.014, 8, "Y"), iron, col, 0.0))
        parts.append(mp.create_part(f"Steer_CapOut_{side}", mp.bm_cylinder(grip_out, 0.022, 0.018, 8, "Y"), iron, col, 0.0))
    return parts


def _make_siren_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Blackened wrought-iron medieval Gothic carriage lantern with glowing hearth-ember core."""
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Siren_Base", mp.bm_cylinder((0.0, 0.0, -0.036), 0.046, 0.026, 8, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("Siren_Core", mp.bm_cylinder((0.0, 0.0, +0.018), 0.031, 0.082, 8, "Z"), ember, col, 0.0))
    parts.append(mp.create_part("Siren_Cap", mp.bm_cylinder((0.0, 0.0, +0.068), 0.052, 0.020, 8, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("Siren_Spire", mp.bm_cylinder((0.0, 0.0, +0.088), 0.028, 0.022, 8, "Z"), iron, col, 0.0))
    parts.append(mp.create_part("Siren_Finial", mp.bm_cylinder((0.0, 0.0, +0.106), 0.012, 0.020, 8, "Z"), iron, col, 0.0))
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        bx = 0.041 * math.cos(ang)
        by = 0.041 * math.sin(ang)
        parts.append(mp.create_part(f"Siren_Bar_{k}", mp.bm_beam((bx, by, -0.025), (bx, by, +0.066), 0.009, 0.009), iron, col, 0.0))
    return parts


def _make_dispenser_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """
    Handheld weathered oak & riveted wrought-iron Knight Automaton Carrying Chest
    replacing SM_GolfcartEquipment_01 on Equip_FF_MedievalAutomatonDispenser.
    Matches vanilla SM_GolfcartEquipment_01 envelope: X=[-0.01, +1.20], Y=[-0.38, +0.37], Z=[-0.24, +0.19].
    """
    oak = mats["M_FF_WarmOak"]
    mahog = mats["M_FF_Mahogany"]
    iron = mats["M_FF_WroughtIron"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    cx, cy, cz = 0.58, 0.0, -0.02
    # Main stout medieval oak chest body (0.86 x 0.46 x 0.28 m)
    parts.append(mp.create_part("Disp_Body", mp.bm_box((cx, cy, cz - 0.02), (0.86, 0.46, 0.28)), oak, col, 0.012, bevel_segments=1))
    # Slightly domed dark-timber lid
    parts.append(mp.create_part("Disp_Lid", mp.bm_box((cx, cy, cz + 0.145), (0.88, 0.48, 0.065)), mahog, col, 0.010, bevel_segments=1))
    # Heavy hammered wrought-iron reinforcement straps & corner clasps
    for sx in (-0.38, 0.0, +0.38):
        parts.append(mp.create_part(f"Disp_Band_{sx:+.2f}", mp.bm_box((cx + sx, cy, cz + 0.01), (0.060, 0.496, 0.366)), iron, col, 0.0))
    for sy in (-0.245, +0.245):
        parts.append(mp.create_part(f"Disp_LatchL_{sy:+.2f}", mp.bm_box((cx - 0.22, sy, cz + 0.095), (0.065, 0.026, 0.095)), iron, col, 0.0))
        parts.append(mp.create_part(f"Disp_LatchR_{sy:+.2f}", mp.bm_box((cx + 0.22, sy, cz + 0.095), (0.065, 0.026, 0.095)), iron, col, 0.0))
        # Embossed wrought-iron knight's heater shield emblem on both wide chest faces (seamless overlapping plates)
        parts.append(mp.create_part(f"Disp_ShieldTop_{sy:+.2f}", mp.bm_box((cx, sy, cz + 0.020), (0.145, 0.026, 0.115)), iron, col, 0.004, bevel_segments=1))
        parts.append(mp.create_part(f"Disp_ShieldPt_{sy:+.2f}", mp.bm_box((cx, sy, cz - 0.042), (0.096, 0.026, 0.085)), iron, col, 0.004, bevel_segments=1))
    # Leather-wrapped forged wrought-iron carrying handle on top
    parts.append(mp.create_part("Disp_HandleA", mp.bm_beam((cx - 0.14, 0.0, cz + 0.175), (cx - 0.11, 0.0, cz + 0.245), 0.024, 0.024), iron, col, 0.0))
    parts.append(mp.create_part("Disp_HandleB", mp.bm_beam((cx + 0.14, 0.0, cz + 0.175), (cx + 0.11, 0.0, cz + 0.245), 0.024, 0.024), iron, col, 0.0))
    parts.append(mp.create_part("Disp_HandleGrip", mp.bm_beam((cx - 0.12, 0.0, cz + 0.245), (cx + 0.12, 0.0, cz + 0.245), 0.032, 0.032), leather, col, 0.0))
    # Miniature forged wrought-iron Gothic wind-up key tucked on the front end
    parts.append(mp.create_part("Disp_KeyShaft", mp.bm_cylinder((cx + 0.455, 0.0, cz), 0.017, 0.072, 8, "X"), iron, col, 0.0))
    parts.append(mp.create_part("Disp_KeyLoopA", mp.bm_tube_ring((cx + 0.495, 0.0, cz + 0.055), 0.055, 0.036, 0.019, 10, "X"), iron, col, 0.0))
    parts.append(mp.create_part("Disp_KeyLoopB", mp.bm_tube_ring((cx + 0.495, 0.0, cz - 0.055), 0.055, 0.036, 0.019, 10, "X"), iron, col, 0.0))
    return parts


# ---------------------------------------------------------------------------
# Export Targets
# ---------------------------------------------------------------------------

def build_body() -> None:
    col, mats = _setup_scene()
    baked = [_make_chassis_world(col, mats), _make_torso_world(col, mats)]
    proc = _make_lamppost_world(col, mats)

    # Shift EVERYTHING down by BODY_BONE_Z so `body` bone origin sits strictly at (0, 0, 0)
    shift = Matrix.Translation((0.0, 0.0, -BODY_BONE_Z))
    for obj in baked + proc:
        _bake_transform_into_mesh(obj, shift)

    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_Body",
        baked_parts=baked,
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((1.95, -2.05, 1.10)),
        target=Vector((0.05, 0.0, 0.35)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_Body.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_Body.fbx",
        budget_tris=50000,
        qa_out=QA_DIR / "QA_SM_FF_MedievalAutomaton_Body.png",
        cam_lens=44.0,
    )


def build_wheel() -> None:
    col, mats = _setup_scene()
    wheel = _make_wheel_local(col, mats, (0.0, 0.0, 0.0), "Single")
    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_Wheel",
        baked_parts=[wheel],
        proc_parts=[],
        export_col=col,
        cam_loc=Vector((0.42, -0.48, 0.25)),
        target=Vector((0.0, 0.0, 0.0)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_Wheel.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_Wheel.fbx",
        budget_tris=5000,
        cam_lens=48.0,
    )


def build_key() -> None:
    col, mats = _setup_scene()
    key = _make_key_local(col, mats, (0.0, 0.0, 0.0), "Single")
    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_Key",
        baked_parts=[key],
        proc_parts=[],
        export_col=col,
        cam_loc=Vector((-0.65, -0.60, 0.25)),
        target=Vector((-0.18, 0.0, 0.0)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_Key.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_Key.fbx",
        budget_tris=5000,
        cam_lens=46.0,
    )


def build_steeryoke() -> None:
    col, mats = _setup_scene()
    proc = _make_steeryoke_parts(col, mats)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_SteerYoke",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((-0.55, -0.45, 0.22)),
        target=Vector((-0.02, 0.0, -0.02)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_SteerYoke.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_SteerYoke.fbx",
        budget_tris=5000,
        cam_lens=46.0,
        proc_tpm=2.0,
    )


def build_siren() -> None:
    col, mats = _setup_scene()
    proc = _make_siren_parts(col, mats)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_Siren",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((0.25, -0.28, 0.14)),
        target=Vector((0.0, 0.0, 0.02)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_Siren.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_Siren.fbx",
        budget_tris=5000,
        cam_lens=48.0,
        proc_tpm=3.0,
    )


def build_dispenser() -> None:
    col, mats = _setup_scene()
    proc = _make_dispenser_parts(col, mats)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_MedievalAutomaton_Dispenser",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((1.75, -1.65, 0.95)),
        target=Vector((0.58, 0.0, 0.02)),
        blend_out=BLEND_DIR / "SM_FF_MedievalAutomaton_Dispenser.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_MedievalAutomaton_Dispenser.fbx",
        budget_tris=5000,
        qa_out=QA_DIR / "QA_SM_FF_MedievalAutomaton_Dispenser.png",
        cam_lens=45.0,
        proc_tpm=1.5,
    )


def build_proxy() -> None:
    col, mats = _setup_scene()
    prefix = "SM_FF_MedievalAutomaton"
    icon_stem = "T_Icon_MedievalAutomaton"

    baked = [_make_chassis_world(col, mats), _make_torso_world(col, mats)]
    for idx, wpos in enumerate(WHEEL_POSITIONS_WORLD):
        baked.append(_make_wheel_local(col, mats, wpos, f"P{idx}"))
    baked.append(_make_key_local(col, mats, tuple(KEY_MOUNT_WORLD), "Proxy"))

    proc: list[bpy.types.Object] = []
    proc.extend(_make_lamppost_world(col, mats))

    yoke_parts = _make_steeryoke_parts(col, mats)
    yoke_mat = Matrix.Translation(STEER_BONE_WORLD) @ Matrix.Rotation(math.radians(STEER_BONE_PITCH_DEG), 4, "Y")
    for p in yoke_parts:
        _bake_transform_into_mesh(p, yoke_mat)
    proc.extend(yoke_parts)

    siren_parts = _make_siren_parts(col, mats)
    siren_mat = Matrix.Translation(SIREN_CARRIAGE_WORLD)
    for p in siren_parts:
        _bake_transform_into_mesh(p, siren_mat)
    proc.extend(siren_parts)

    # Decimate proxy wheels slightly (4000 -> ~1800 tris each) so full Proxy stays <= 50k High-Poly Hero Tier
    for wobj in baked[2:6]:
        mod = wobj.modifiers.new("ProxyWheelDecimate", "DECIMATE")
        mod.ratio = 0.45
        bpy.context.view_layer.objects.active = wobj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    _finalize_automaton_mesh(
        mesh_name=f"{prefix}_Proxy",
        baked_parts=baked,
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((2.05, -2.15, 1.20)),
        target=Vector((-0.02, 0.0, 0.50)),
        blend_out=BLEND_DIR / f"{prefix}_Proxy.blend",
        fbx_out=MESH_EXPORT_DIR / f"{prefix}_Proxy.fbx",
        budget_tris=50000,
        icon_256=ICON_DIR / f"{icon_stem}_256.png",
        icon_512=ICON_DIR / f"{icon_stem}_512.png",
        qa_out=QA_DIR / f"QA_{prefix}_Proxy.png",
        cam_lens=45.0,
        ucx_boxes=[(f"UCX_{prefix}_Proxy_01", (0.04, 0.0, 0.56), (1.45, 0.82, 1.12))],
        mat_ucx=mats["M_FF_WroughtIron"],
        add_vanilla_ref=True,
    )


def main() -> int:
    build_body()
    build_wheel()
    build_key()
    build_steeryoke()
    build_siren()
    build_dispenser()
    build_proxy()
    print("ALL MEDIEVAL KNIGHT AUTOMATON ASSETS BUILT & EXPORTED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
