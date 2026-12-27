#!/usr/bin/env python3
"""
Modular Blender 5.3.0 assembly & export script for the Clockwork Automaton
(BP_Golfcart_C & BP_GolfcartGold_C overhaul — High-Poly Hero Tier <= 50k tris).

Assembles the 4 Cycles-baked Direct3D-V3 + UltraTex 2K PBR sculpts:
  1. automaton_torso_head_baked.blend     (20,000 tris)
  2. automaton_chassis_saddle_baked.blend (18,000 tris)
  3. automaton_wheel_baked.blend          ( 4,000 tris)
  4. automaton_windup_key_baked.blend     ( 3,000 tris)
plus lightweight procedural brass/mahogany hardware (SteerYoke, Siren, LampPost, Dispenser)
aligned strictly to the verified SK_Golfcart_01 skeleton.

Exports (under assets/exports/shop/meshes/ & assets/exports/shop/icons/):
  - SM_FF_ClockworkAutomaton_Body.fbx       (Torso + Chassis + LampPost in `body`-bone local space, shifted Z=-0.2717m)
  - SM_FF_ClockworkAutomaton_Wheel.fbx      (Spoked wheel centered at (0,0,0), R=0.128m, width=0.092m, axle along Y)
  - SM_FF_ClockworkAutomaton_Key.fbx        (Wind-up key shaft pivot at (0,0,0) extending along -X for X-roll spin)
  - SM_FF_ClockworkAutomaton_SteerYoke.fbx  (Brass & mahogany shoulder steering handles on `steeringwheel` bone)
  - SM_FF_ClockworkAutomaton_Siren.fbx      (Glowing brass-caged arcane honk beacon on `siren` bone)
  - SM_FF_ClockworkAutomaton_Dispenser.fbx  (Mahogany & brass wind-up carrying case for Equip_GolfCartDispenser_C)
  - SM_FF_ClockworkAutomaton_Proxy.fbx      (Full assembled vehicle grounded at Z=0 + T_Icon_ClockworkAutomaton_{256,512})
  - SM_FF_GildedAutomaton_Proxy.fbx         (Gilded Sun-Gold assembled proxy + T_Icon_GildedAutomaton_{256,512})

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_clockwork_automaton.py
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
# Chassis fender centerline sits at Y = +/-0.276 m (offset +/-6.23 cm outward from bone Y = +/-0.2137 m along spin axis Y)
WHEEL_VISUAL_Y = 0.2760
WHEEL_POSITIONS_WORLD = [
    (WHEEL_FRONT_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_FRONT_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, +WHEEL_VISUAL_Y, WHEEL_BONE_Z),
    (WHEEL_BACK_X, -WHEEL_VISUAL_Y, WHEEL_BONE_Z),
]
STEER_BONE_WORLD = Vector((+0.3665, 0.0, +0.8277))
STEER_BONE_PITCH_DEG = 15.0
SIREN_BONE_WORLD = Vector((-0.0570, -0.1266, +1.3946))
KEY_MOUNT_WORLD = Vector((-0.4400, 0.0, +0.3200))

STUDIO_LIGHTS = [
    ("Studio_Key_Light", Vector((2.6, -2.8, 3.0)), 420.0, 2.0),
    ("Studio_Fill_Light", Vector((-2.6, -2.0, 2.0)), 200.0, 2.5),
    ("Studio_Rim_Light", Vector((-2.0, 2.8, 2.6)), 260.0, 2.0),
]

BAKED_PIECES = {
    "torso": (
        RETOPO_DIR / "automaton_torso_head_baked.blend",
        "M_FF_AutomatonTorsoHead",
        "M_FF_GildedAutomatonTorsoHead",
        TEX_CUSTOM_DIR / "automaton_torso_head",
        "AutomatonTorsoHead",
    ),
    "chassis": (
        RETOPO_DIR / "automaton_chassis_saddle_baked.blend",
        "M_FF_AutomatonChassisSaddle",
        "M_FF_GildedAutomatonChassisSaddle",
        TEX_CUSTOM_DIR / "automaton_chassis_saddle",
        "AutomatonChassisSaddle",
    ),
    "wheel": (
        RETOPO_DIR / "automaton_wheel_baked.blend",
        "M_FF_AutomatonWheel",
        "M_FF_GildedAutomatonWheel",
        TEX_CUSTOM_DIR / "automaton_wheel",
        "AutomatonWheel",
    ),
    "key": (
        RETOPO_DIR / "automaton_windup_key_baked.blend",
        "M_FF_AutomatonWindupKey",
        "M_FF_GildedAutomatonWindupKey",
        TEX_CUSTOM_DIR / "automaton_windup_key",
        "AutomatonWindupKey",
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

    # Subtle AO multiply in Blender viewport/Cycles preview (UE5 uses AO pin directly)
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.45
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


def _setup_scene(gilded: bool = False) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()

    gilded_dir = TEX_CUSTOM_DIR / "automaton_gilded"
    for key, (_blend_p, std_mat, gld_mat, tex_dir, stem) in BAKED_PIECES.items():
        ndx_p = tex_dir / f"T_FF_{stem}_NormalDX.png"
        if gilded:
            bc_p = gilded_dir / f"T_FF_Gilded{stem}_BaseColor.png"
            orm_p = gilded_dir / f"T_FF_Gilded{stem}_ORM.png"
            mat = _build_baked_material(gld_mat, bc_p, orm_p, ndx_p)
            mats[key] = mat
        else:
            bc_p = tex_dir / f"T_FF_{stem}_BaseColor.png"
            orm_p = tex_dir / f"T_FF_{stem}_ORM.png"
            mat = _build_baked_material(std_mat, bc_p, orm_p, ndx_p)
            mats[key] = mat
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

    # Replace material slot with freshly wired standard/gilded material
    obj.data.materials.clear()
    obj.data.materials.append(mats[piece_key])

    # Ensure UV layer names are standardized ("UVMap", "Lightmap")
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

    # Setup studio camera & lights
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
# Modular Part Builders (all authored in World Space, then shifted to bone pivot)
# ---------------------------------------------------------------------------

def _make_chassis_world(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Chassis & quilted leather saddle aligned to SK_Golfcart_01 wheelbase & fender clearance."""
    obj = _append_baked_mesh("chassis", "Automaton_Chassis", col, mats)
    # Raw: front axle (-0.275, ±0.295, -0.133), rear axle (+0.253, ±0.295, -0.133), wheelbase 0.528m
    # Target: front (+0.4713, ±0.276, +0.1085), rear (-0.3880, ±0.276, +0.1085), wheelbase 0.8593m
    sx = 0.8593 / 0.528
    sy = 1.20
    sz = 1.28
    dx = WHEEL_FRONT_X - (0.275 * sx)
    dz = WHEEL_BONE_Z - (-0.133 * sz)
    mat4 = (
        Matrix.Translation((dx, 0.0, dz))
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
        @ Matrix.Rotation(math.pi, 4, "Z")
    )
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_torso_world(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Automaton brass/copper bust seated cleanly in front circular torso ring, leaning slightly forward."""
    obj = _append_baked_mesh("torso", "Automaton_Torso", col, mats)
    # Raw: faces -Y, shoulders along X, waist collar Z=-0.333..-0.419, top of head Z=+0.421
    # Rotate +90° around Z so face points +X; pitch +7° forward around Y for dynamic courier pose & rider clearance
    scale = 1.04
    # Chassis front circular torso ring sits at world (+0.375, 0.0, +0.290)
    # Seat waist collar cleanly inside brass ring (+2.5 cm lift keeps hands resting cleanly atop front fenders)
    mat4 = (
        Matrix.Translation((+0.390, 0.0, +0.652))
        @ Matrix.Rotation(math.radians(6.0), 4, "Y")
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
    """Spoked brass clockwork wheel centered at world_pos (R=0.128m, width=0.092m, axle along Y)."""
    obj = _append_baked_mesh("wheel", f"Automaton_Wheel_{tag}", col, mats)
    # Raw: X=0.670, Y=0.229, Z=0.676
    sx = 0.256 / 0.670
    sy = 0.092 / 0.229
    sz = 0.256 / 0.676
    mat4 = Matrix.Translation(world_pos) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_key_local(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    world_pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tag: str = "Single",
) -> bpy.types.Object:
    """Ornate brass wind-up key with shaft pivot at world_pos extending backward along -X."""
    obj = _append_baked_mesh("key", f"Automaton_Key_{tag}", col, mats)
    # Raw: Z=[-0.475, +0.475] (shaft tip at -0.475, wide bow loops along X at +0.475)
    # Shift +0.475 in Z -> shaft tip at 0; rotate -90° around Y -> +Z maps to -X, +X (loops) maps to +Z
    scale = 0.39
    mat4 = (
        Matrix.Translation(world_pos)
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
        @ Matrix.Rotation(-math.pi / 2.0, 4, "Y")
        @ Matrix.Translation((0.0, 0.0, +0.475))
    )
    _bake_transform_into_mesh(obj, mat4)
    return obj


def _make_lamppost_world(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    gilded: bool = False,
) -> list[bpy.types.Object]:
    """Compact, sturdy rear-right brass guild carriage-lantern bracket beside the saddlebag (no tall antenna)."""
    iron = mats["M_FF_WroughtIron"]
    metal = mats["M_FF_SunGold"] if gilded else mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Compact 22 cm arched brass carriage-lamp bracket rising cleanly behind the right saddlebag
    p0 = (-0.345, -0.235, +0.295)
    p1 = (-0.365, -0.245, +0.470)
    p2 = (-0.355, -0.235, +0.525)
    parts.append(mp.create_part("LampPost_Seg_0", mp.bm_beam(p0, p1, 0.022, 0.022), iron, col, 0.0))
    parts.append(mp.create_part("LampPost_Seg_1", mp.bm_beam(p1, p2, 0.019, 0.019), metal, col, 0.0))
    parts.append(mp.create_part("LampPost_Base", mp.bm_cylinder(p0, 0.032, 0.030, 10, "Z"), metal, col, 0.0))
    parts.append(mp.create_part("LampPost_Cradle", mp.bm_cylinder(p2, 0.034, 0.022, 12, "Z"), metal, col, 0.0))
    return parts


SIREN_CARRIAGE_WORLD = Vector((-0.355, -0.235, +0.570))


def _make_goggle_glow_world(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """Baked Direct3D-V3 goggles already carry crisp luminous amber glass lenses; no protruding discs needed."""
    return []


def _make_steeryoke_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    gilded: bool = False,
) -> list[bpy.types.Object]:
    """
    Brass & mahogany shoulder steering handlebar yoke in `steeringwheel` bone local space.
    Pioneer hand sockets (steeringwheelSocket_l/r) are at Blender local:
      Left:  (-0.062, +0.158, -0.042) m
      Right: (-0.075, -0.159, -0.029) m
    """
    metal = mats["M_FF_SunGold"] if gilded else mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    wood = mats["M_FF_Mahogany"]
    parts: list[bpy.types.Object] = []

    # Central brass clockwork steering hub & mini pressure dial at (0, 0, 0)
    parts.append(mp.create_part("Steer_Hub", mp.bm_cylinder((0.0, 0.0, 0.0), 0.048, 0.036, 12, "X"), metal, col, 0.0))
    parts.append(mp.create_part("Steer_DialRing", mp.bm_tube_ring((-0.020, 0.0, 0.0), 0.038, 0.028, 0.012, 12, "X"), iron, col, 0.0))
    # Short brass column down into the Automaton's upper back / neck collar
    parts.append(mp.create_part("Steer_Stem", mp.bm_beam((0.0, 0.0, 0.0), (+0.075, 0.0, -0.085), 0.024, 0.024), iron, col, 0.0))

    # Swept twin brass arms out to the exact Pioneer hand-grip sockets + turned mahogany handles
    for side, gy, gz in (("L", +0.158, -0.036), ("R", -0.159, -0.036)):
        sgn = 1.0 if gy > 0 else -1.0
        elbow = (-0.018, sgn * 0.115, -0.015)
        grip_in = (-0.064, sgn * 0.128, gz)
        grip_out = (-0.074, sgn * 0.215, gz - 0.008)
        parts.append(mp.create_part(f"Steer_ArmA_{side}", mp.bm_beam((0.0, sgn * 0.025, 0.0), elbow, 0.018, 0.018), metal, col, 0.0))
        parts.append(mp.create_part(f"Steer_ArmB_{side}", mp.bm_beam(elbow, grip_in, 0.017, 0.017), metal, col, 0.0))
        # Turned mahogany handlebar grip centered right at Y = +/-0.159m
        parts.append(mp.create_part(f"Steer_Grip_{side}", mp.bm_beam(grip_in, grip_out, 0.024, 0.024), wood, col, 0.0))
        parts.append(mp.create_part(f"Steer_CapIn_{side}", mp.bm_cylinder(grip_in, 0.018, 0.014, 10, "Y"), metal, col, 0.0))
        parts.append(mp.create_part(f"Steer_CapOut_{side}", mp.bm_cylinder(grip_out, 0.020, 0.016, 10, "Y"), metal, col, 0.0))
    return parts


def _make_siren_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    gilded: bool = False,
) -> list[bpy.types.Object]:
    """Ornate brass-caged glowing amber Arcane Honk Beacon centered at `siren` bone origin (0,0,0)."""
    metal = mats["M_FF_SunGold"] if gilded else mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    ember = mats["M_FF_EmberGlow"]
    parts: list[bpy.types.Object] = []

    parts.append(mp.create_part("Siren_Base", mp.bm_cylinder((0.0, 0.0, -0.036), 0.044, 0.026, 12, "Z"), metal, col, 0.0))
    parts.append(mp.create_part("Siren_Core", mp.bm_cylinder((0.0, 0.0, +0.018), 0.032, 0.082, 12, "Z"), ember, col, 0.0))
    parts.append(mp.create_part("Siren_Cap", mp.bm_cylinder((0.0, 0.0, +0.068), 0.046, 0.018, 12, "Z"), metal, col, 0.0))
    parts.append(mp.create_part("Siren_Finial", mp.bm_cylinder((0.0, 0.0, +0.088), 0.014, 0.024, 10, "Z"), metal, col, 0.0))
    # 4 protective vertical brass lantern cage bars
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        bx = 0.039 * math.cos(ang)
        by = 0.039 * math.sin(ang)
        parts.append(mp.create_part(f"Siren_Bar_{k}", mp.bm_beam((bx, by, -0.025), (bx, by, +0.065), 0.008, 0.008), iron, col, 0.0))
    return parts


def _make_dispenser_parts(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    gilded: bool = False,
) -> list[bpy.types.Object]:
    """
    Handheld brass-and-mahogany Wind-Up Automaton Carrying Case replacing SM_GolfcartEquipment_01.
    Matches vanilla SM_GolfcartEquipment_01 envelope: X=[-0.01, +1.20], Y=[-0.38, +0.37], Z=[-0.24, +0.19].
    """
    wood = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    metal = mats["M_FF_SunGold"] if gilded else mats["M_FF_Brass"]
    iron = mats["M_FF_WroughtIron"]
    leather = mats["M_FF_Leather"]
    parts: list[bpy.types.Object] = []

    cx, cy, cz = 0.58, 0.0, -0.02
    # Main latched chest body (0.88 x 0.48 x 0.34 m)
    parts.append(mp.create_part("Disp_Body", mp.bm_box((cx, cy, cz - 0.02), (0.86, 0.46, 0.28)), wood, col, 0.012, bevel_segments=1))
    # Slightly domed/stepped oak lid
    parts.append(mp.create_part("Disp_Lid", mp.bm_box((cx, cy, cz + 0.145), (0.88, 0.48, 0.065)), oak, col, 0.010, bevel_segments=1))
    # Brass corner reinforcement bands & latches
    for sx in (-0.38, 0.0, +0.38):
        parts.append(mp.create_part(f"Disp_Band_{sx:+.2f}", mp.bm_box((cx + sx, cy, cz + 0.01), (0.055, 0.495, 0.365)), metal, col, 0.0))
    for sy in (-0.245, +0.245):
        parts.append(mp.create_part(f"Disp_LatchL_{sy:+.2f}", mp.bm_box((cx - 0.22, sy, cz + 0.095), (0.06, 0.025, 0.09)), iron, col, 0.0))
        parts.append(mp.create_part(f"Disp_LatchR_{sy:+.2f}", mp.bm_box((cx + 0.22, sy, cz + 0.095), (0.06, 0.025, 0.09)), iron, col, 0.0))
    # Embossed clockwork gear medallion on both wide faces
    for sy in (-0.242, +0.242):
        parts.append(mp.create_part(f"Disp_Gear_{sy:+.2f}", mp.bm_spur_gear((cx, sy, cz - 0.01), 0.105, 0.082, 0.022, 0.028, n_teeth=10, axis="Y"), metal, col, 0.0))
    # Leather-wrapped brass carrying handle on top
    parts.append(mp.create_part("Disp_HandleA", mp.bm_beam((cx - 0.14, 0.0, cz + 0.175), (cx - 0.11, 0.0, cz + 0.245), 0.022, 0.022), metal, col, 0.0))
    parts.append(mp.create_part("Disp_HandleB", mp.bm_beam((cx + 0.14, 0.0, cz + 0.175), (cx + 0.11, 0.0, cz + 0.245), 0.022, 0.022), metal, col, 0.0))
    parts.append(mp.create_part("Disp_HandleGrip", mp.bm_beam((cx - 0.12, 0.0, cz + 0.245), (cx + 0.12, 0.0, cz + 0.245), 0.030, 0.030), leather, col, 0.0))
    # Miniature decorative brass wind-up key tucked on the front end
    parts.append(mp.create_part("Disp_KeyShaft", mp.bm_cylinder((cx + 0.455, 0.0, cz), 0.016, 0.07, 10, "X"), metal, col, 0.0))
    parts.append(mp.create_part("Disp_KeyLoopA", mp.bm_tube_ring((cx + 0.495, 0.0, cz + 0.055), 0.055, 0.036, 0.018, 12, "X"), metal, col, 0.0))
    parts.append(mp.create_part("Disp_KeyLoopB", mp.bm_tube_ring((cx + 0.495, 0.0, cz - 0.055), 0.055, 0.036, 0.018, 12, "X"), metal, col, 0.0))
    return parts


# ---------------------------------------------------------------------------
# Export Targets
# ---------------------------------------------------------------------------

def build_body() -> None:
    col, mats = _setup_scene(gilded=False)
    baked = [_make_chassis_world(col, mats), _make_torso_world(col, mats)]
    proc = _make_lamppost_world(col, mats, gilded=False) + _make_goggle_glow_world(col, mats)

    # Shift EVERYTHING down by BODY_BONE_Z so `body` bone origin sits strictly at (0, 0, 0)
    shift = Matrix.Translation((0.0, 0.0, -BODY_BONE_Z))
    for obj in baked + proc:
        _bake_transform_into_mesh(obj, shift)

    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_Body",
        baked_parts=baked,
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((1.85, -1.95, 1.05)),
        target=Vector((0.05, 0.0, 0.35)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_Body.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_Body.fbx",
        budget_tris=50000,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkAutomaton_Body.png",
        cam_lens=44.0,
    )


def build_wheel() -> None:
    col, mats = _setup_scene(gilded=False)
    wheel = _make_wheel_local(col, mats, (0.0, 0.0, 0.0), "Single")
    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_Wheel",
        baked_parts=[wheel],
        proc_parts=[],
        export_col=col,
        cam_loc=Vector((0.42, -0.48, 0.25)),
        target=Vector((0.0, 0.0, 0.0)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_Wheel.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_Wheel.fbx",
        budget_tris=5000,
        cam_lens=48.0,
    )


def build_key() -> None:
    col, mats = _setup_scene(gilded=False)
    key = _make_key_local(col, mats, (0.0, 0.0, 0.0), "Single")
    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_Key",
        baked_parts=[key],
        proc_parts=[],
        export_col=col,
        cam_loc=Vector((-0.65, -0.60, 0.25)),
        target=Vector((-0.18, 0.0, 0.0)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_Key.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_Key.fbx",
        budget_tris=5000,
        cam_lens=46.0,
    )


def build_steeryoke() -> None:
    col, mats = _setup_scene(gilded=False)
    proc = _make_steeryoke_parts(col, mats, gilded=False)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_SteerYoke",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((-0.55, -0.45, 0.22)),
        target=Vector((-0.02, 0.0, -0.02)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_SteerYoke.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_SteerYoke.fbx",
        budget_tris=5000,
        cam_lens=46.0,
        proc_tpm=2.0,
    )


def build_siren() -> None:
    col, mats = _setup_scene(gilded=False)
    proc = _make_siren_parts(col, mats, gilded=False)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_Siren",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((0.25, -0.28, 0.14)),
        target=Vector((0.0, 0.0, 0.02)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_Siren.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_Siren.fbx",
        budget_tris=5000,
        cam_lens=48.0,
        proc_tpm=3.0,
    )


def build_dispenser() -> None:
    col, mats = _setup_scene(gilded=False)
    proc = _make_dispenser_parts(col, mats, gilded=False)
    _finalize_automaton_mesh(
        mesh_name="SM_FF_ClockworkAutomaton_Dispenser",
        baked_parts=[],
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((1.75, -1.65, 0.95)),
        target=Vector((0.58, 0.0, 0.02)),
        blend_out=BLEND_DIR / "SM_FF_ClockworkAutomaton_Dispenser.blend",
        fbx_out=MESH_EXPORT_DIR / "SM_FF_ClockworkAutomaton_Dispenser.fbx",
        budget_tris=5000,
        qa_out=QA_DIR / "QA_SM_FF_ClockworkAutomaton_Dispenser.png",
        cam_lens=45.0,
        proc_tpm=1.5,
    )


def build_proxy(gilded: bool = False) -> None:
    col, mats = _setup_scene(gilded=gilded)
    prefix = "SM_FF_GildedAutomaton" if gilded else "SM_FF_ClockworkAutomaton"
    icon_stem = "T_Icon_GildedAutomaton" if gilded else "T_Icon_ClockworkAutomaton"

    baked = [_make_chassis_world(col, mats), _make_torso_world(col, mats)]
    for idx, wpos in enumerate(WHEEL_POSITIONS_WORLD):
        baked.append(_make_wheel_local(col, mats, wpos, f"P{idx}"))
    baked.append(_make_key_local(col, mats, tuple(KEY_MOUNT_WORLD), "Proxy"))

    proc: list[bpy.types.Object] = []
    proc.extend(_make_lamppost_world(col, mats, gilded=gilded))
    proc.extend(_make_goggle_glow_world(col, mats))

    # Place SteerYoke at exact steeringwheel world transform
    yoke_parts = _make_steeryoke_parts(col, mats, gilded=gilded)
    yoke_mat = Matrix.Translation(STEER_BONE_WORLD) @ Matrix.Rotation(math.radians(STEER_BONE_PITCH_DEG), 4, "Y")
    for p in yoke_parts:
        _bake_transform_into_mesh(p, yoke_mat)
    proc.extend(yoke_parts)

    # Place Siren carriage-lantern right atop the compact rear-right brass bracket
    siren_parts = _make_siren_parts(col, mats, gilded=gilded)
    siren_mat = Matrix.Translation(SIREN_CARRIAGE_WORLD)
    for p in siren_parts:
        _bake_transform_into_mesh(p, siren_mat)
    proc.extend(siren_parts)

    # Total proxy tris = 18k + 20k + 4*4k (16k) + 3k + ~1.5k = ~58.5k ->
    # Wait: decimate proxy wheels slightly (each wheel is 4k, 4*4k = 16k!) so the Proxy stays <= 50k High-Poly Hero Tier!
    for wobj in baked[2:6]:
        mod = wobj.modifiers.new("ProxyWheelDecimate", "DECIMATE")
        mod.ratio = 0.45  # 4000 -> ~1800 tris per wheel on static proxy (saves 8.8k tris -> total ~49k!)
        bpy.context.view_layer.objects.active = wobj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    _finalize_automaton_mesh(
        mesh_name=f"{prefix}_Proxy",
        baked_parts=baked,
        proc_parts=proc,
        export_col=col,
        cam_loc=Vector((1.85, -1.95, 1.15)),
        target=Vector((0.02, 0.0, 0.50)),
        blend_out=BLEND_DIR / f"{prefix}_Proxy.blend",
        fbx_out=MESH_EXPORT_DIR / f"{prefix}_Proxy.fbx",
        budget_tris=50000,
        icon_256=ICON_DIR / f"{icon_stem}_256.png",
        icon_512=ICON_DIR / f"{icon_stem}_512.png",
        qa_out=QA_DIR / f"QA_{prefix}_Proxy.png",
        cam_lens=45.0,
        ucx_boxes=[(f"UCX_{prefix}_Proxy_01", (0.04, 0.0, 0.56), (1.35, 0.82, 1.12))],
        mat_ucx=mats["M_FF_WroughtIron"],
        add_vanilla_ref=(not gilded),
    )


def main() -> int:
    build_body()
    build_wheel()
    build_key()
    build_steeryoke()
    build_siren()
    build_dispenser()
    build_proxy(gilded=False)
    build_proxy(gilded=True)
    print("ALL CLOCKWORK AUTOMATON ASSETS BUILT & EXPORTED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
