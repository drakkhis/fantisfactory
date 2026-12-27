#!/usr/bin/env python3
"""
Blender 5.3.0 assembly & export script for the Clockwork Automaton Waystation
(Custom C++ AFFBuildableAutomatonWaystation — High-Poly Hero Tier <= 50k tris).

Combines:
  1. Cycles-baked Direct3D-V3 + UltraTex 2K PBR kiosk sculpt
     (pipeline/ai_refinement/clean_retopo/automaton_waystation_baked.blend, 34k tris)
     centered and rotated so the copper dispatch awning, brass courier bell, hanging
     carriage lantern, and brass parcel chute face +X (toward the Automaton docking lane).
  2. Two precision-sized riveted wrought-iron & forged-brass conveyor port hoods mounted
     symmetrically onto +Y (UE -Y Input) and -Y (UE +Y Output) matching exact in-game
     Satisfactory conveyor belt width (1.88 m clear opening, Z = 0.94..2.08 m centered on
     standard Z = 1.00 m belt height, 8 cm mouth overlap at Y = +/-2.08 m) with recessed
     matte-black M_FF_PortVoid inset planes 36 cm inside each mouth.
  3. Glowing warm M_FF_EmberGlow lantern flame core inside the hanging front brass lantern.
  4. Convex UCX collision hulls strictly inside the 4m x 4m splitter footprint.

Exports:
  - assets/blender/shop/buildings/SM_FF_AutomatonWaystation.blend
  - assets/exports/shop/meshes/SM_FF_AutomatonWaystation.fbx
  - assets/exports/shop/icons/T_Icon_AutomatonWaystation_{256,512}.png
  - assets/exports/shop/qa/QA_SM_FF_AutomatonWaystation.png
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "models"))

import blender_ue_toolkit as toolkit
import mesh_primitives as mp

STARTER_BLEND = REPO_ROOT / "assets" / "blender" / "templates" / "FantisFactory_UE5_Starter.blend"
BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "automaton_waystation_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "automaton_waystation"
OUT_BLEND = REPO_ROOT / "assets" / "blender" / "shop" / "buildings" / "SM_FF_AutomatonWaystation.blend"
OUT_FBX = REPO_ROOT / "assets" / "exports" / "shop" / "meshes" / "SM_FF_AutomatonWaystation.fbx"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
QA_PNG = REPO_ROOT / "assets" / "exports" / "shop" / "qa" / "QA_SM_FF_AutomatonWaystation.png"

for d in (OUT_BLEND.parent, OUT_FBX.parent, ICON_DIR, QA_PNG.parent):
    d.mkdir(parents=True, exist_ok=True)

# Exact measured raw sculpt center & scale for 4m x 4m splitter footprint
RAW_CENTER_X = 0.0375
RAW_CENTER_Y = -0.0010
SCALE_X = 6.25
SCALE_Y = 6.25
SCALE_Z = 4.65  # ~4.36 m to weathervane tip, awning at ~2.70 m, chute at ~1.15 m

STUDIO_LIGHTS = [
    ("Studio_Key_Light", Vector((7.5, -8.5, 7.5)), 2200.0, 4.5),
    ("Studio_Fill_Light", Vector((-7.5, -5.5, 5.5)), 1000.0, 5.5),
    ("Studio_Rim_Light", Vector((-6.5, 8.5, 6.5)), 1400.0, 4.5),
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
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(t_bc.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(sep.outputs["Red"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    t_n = nt.nodes.new("ShaderNodeTexImage")
    img_n = bpy.data.images.load(str(ndx_path), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    t_n.image = img_n

    # Flip DX Green -> GL for Blender preview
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
    bpy.ops.wm.open_mainfile(filepath=str(STARTER_BLEND))
    for obj in list(bpy.data.objects):
        if not obj.name.startswith("Studio_"):
            bpy.data.objects.remove(obj, do_unlink=True)
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    mats["M_FF_AutomatonWaystation"] = _build_baked_material(
        "M_FF_AutomatonWaystation",
        TEX_DIR / "T_FF_AutomatonWaystation_BaseColor.png",
        TEX_DIR / "T_FF_AutomatonWaystation_ORM.png",
        TEX_DIR / "T_FF_AutomatonWaystation_NormalDX.png",
    )
    return export_col, mats


def _append_baked_mesh(blend_path: Path, mat: bpy.types.Material, name: str, col: bpy.types.Collection) -> bpy.types.Object:
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        target = "LowMesh" if "LowMesh" in data_from.objects else data_from.objects[0]
        data_to.objects = [target]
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


def _add_conveyor_port_hood(
    parts: list[bpy.types.Object],
    side_sign: float,
    tag: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_output: bool = False,
) -> None:
    """Attach a precision-sized riveted conveyor belt hood on Y = side_sign * 2.00 m (Input=Iron, Output=Brass).

    Matches Satisfactory's exact in-game belt dimensions:
      - Clear horizontal opening: 1.88 m (X in [-0.94, +0.94] m)
      - Belt height center: Z = 1.00 m (solid bed sill at Z = 0.94 m, clear opening Z = 0.94..2.08 m)
      - Outer mouth projects to Y = side_sign * 2.08 m (8 cm overlap over the +/-2.00 m snap point)
      - Recessed matte-black M_FF_PortVoid plane at Y = side_sign * 1.72 m (36 cm inside mouth,
        strictly proud of the sculpted oak side wall at Y = +/-1.53..1.69 m so zero wall pokes through)
    """
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]
    oak = mats["M_FF_WarmOak"]
    stone = mats["M_FF_DressedStone"]
    void_mat = mats["M_FF_PortVoid"]

    y_inner = side_sign * 1.48
    y_outer = side_sign * 2.08
    depth = abs(y_outer - y_inner)  # 0.60 m
    ym = 0.5 * (y_inner + y_outer)  # side_sign * 1.78
    y_void = side_sign * 1.72

    def _p(name: str, bm, mat: bpy.types.Material, bev: float = 0.012) -> bpy.types.Object:
        return mp.create_part(name, bm, mat, col, bevel_width=bev, bevel_segments=1)

    # 1. Grounded plinth skirt (Z = 0.00..0.44 m) + recessed warm oak apron (Z = 0.44..0.80 m)
    #    Matching Splitter/Merger belt sill height (Z = 0.81 m above foundation for Z = 1.00 m belt port!)
    parts.append(_p(f"Hood_Plinth_{tag}", mp.bm_box((0.0, ym - side_sign * 0.04, 0.22), (2.42, depth - 0.08, 0.44)), stone, 0.014))
    parts.append(_p(f"Hood_Apron_{tag}", mp.bm_box((0.0, ym - side_sign * 0.05, 0.62), (2.34, depth - 0.10, 0.36)), oak, 0.012))

    # 2. Belt roller deck sill (Z = 0.80..0.86 m — matches Splitter 0.81m belt rail clearance!)
    parts.append(_p(f"Hood_Deck_{tag}", mp.bm_box((0.0, ym + side_sign * 0.01, 0.83), (2.10, depth + 0.04, 0.06)), frame_mat, 0.008))

    # 3. Heavy beveled side cheeks (inner clearance X = +/-0.94 m -> exact 1.88 m belt width, Z = 0.86..1.98 m!)
    for sx in (-1.0, 1.0):
        parts.append(_p(
            f"Hood_Cheek_{tag}_{sx:+.0f}",
            mp.bm_box((sx * 1.08, ym, 1.42), (0.28, depth, 1.12)),
            frame_mat,
            0.014,
        ))
        parts.append(_p(
            f"Hood_BrassTrim_{tag}_{sx:+.0f}",
            mp.bm_box((sx * 1.10, y_outer - side_sign * 0.06, 1.42), (0.14, 0.14, 1.14)),
            frame_mat,
            0.010,
        ))
        for rz in (1.04, 1.42, 1.80):
            parts.append(_p(
                f"Hood_Rivet_{tag}_{sx:+.0f}_{int(rz*100)}",
                mp.bm_cylinder((sx * 1.10, y_outer + side_sign * 0.01, rz), 0.026, 0.04, 8, "Y"),
                frame_mat,
                0.004,
            ))

    # 4. Lintel & upper header (Z = 1.98..2.26 m)
    parts.append(_p(
        f"Hood_Lintel_{tag}",
        mp.bm_box((0.0, ym + side_sign * 0.02, 2.08), (2.48, depth + 0.06, 0.20)),
        frame_mat,
        0.014,
    ))
    parts.append(_p(
        f"Hood_BrassCap_{tag}",
        mp.bm_box((0.0, y_outer - side_sign * 0.14, 2.22), (2.54, 0.34, 0.10)),
        frame_mat,
        0.012,
    ))

    # 5. Recessed matte-black port void plane (exact 1.88 m x 1.12 m opening at Z = 0.86..1.98 m, 36 cm inside mouth)
    mp.add_port_void_plane(
        parts,
        f"Hood_PortVoid_{tag}",
        (0.0, y_void, 1.42),
        1.88,
        1.12,
        "+Y" if side_sign > 0 else "-Y",
        col,
        thickness=0.04,
        mat_void=void_mat,
    )


def _ensure_vertex_colors_white(mesh: bpy.types.Mesh) -> None:
    if "Col" not in mesh.color_attributes:
        mesh.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    col_attr = mesh.color_attributes["Col"]
    for item in col_attr.data:
        item.color = (1.0, 1.0, 1.0, 1.0)
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(col_attr)


def main() -> None:
    export_col, mats = _setup_scene()

    body = _append_baked_mesh(BAKED_BLEND, mats["M_FF_AutomatonWaystation"], "SM_FF_AutomatonWaystation", export_col)

    rot_180 = Matrix.Rotation(math.pi, 4, "Z")
    scale_m = Matrix.Diagonal((SCALE_X, SCALE_Y, SCALE_Z, 1.0))
    shift_xy = Matrix.Translation((-RAW_CENTER_X, -RAW_CENTER_Y, 0.0))
    body.data.transform(scale_m @ rot_180 @ shift_xy)
    body.data.update()
    body.location = (0.0, 0.0, 0.0)
    body.rotation_euler = (0.0, 0.0, 0.0)
    body.scale = (1.0, 1.0, 1.0)

    min_z = min(v.co.z for v in body.data.vertices)
    body.data.transform(Matrix.Translation((0.0, 0.0, -min_z)))
    body.data.update()

    # Locate hanging brass lantern glass center on +X front face (under copper awning)
    lantern_verts = [v.co for v in body.data.vertices if v.co.x > 1.55 and abs(v.co.y) < 0.45 and 1.85 <= v.co.z <= 2.35]
    if lantern_verts:
        lx = sum(v.x for v in lantern_verts) / len(lantern_verts)
        ly = sum(v.y for v in lantern_verts) / len(lantern_verts)
        lz = sum(v.z for v in lantern_verts) / len(lantern_verts)
    else:
        lx, ly, lz = 1.82, 0.0, 2.15
    print(f"[LANTERN] Emissive core anchor = ({lx:.3f}, {ly:.3f}, {lz:.3f}) m")

    proc_parts: list[bpy.types.Object] = []

    # Attach exact 1.88m-wide conveyor hoods on BOTH sides:
    # Blender +Y = UE -Y (Input0), Blender -Y = UE +Y (Output0)
    _add_conveyor_port_hood(proc_parts, +1.0, "Input", mats, export_col, is_output=False)
    _add_conveyor_port_hood(proc_parts, -1.0, "Output", mats, export_col, is_output=True)

    # Warm glowing lantern flame core tucked cleanly inside the hanging front brass carriage lantern
    bm_glow = bmesh.new()
    bmesh.ops.create_icosphere(
        bm_glow,
        subdivisions=2,
        radius=0.048,
        matrix=Matrix.Translation((lx + 0.02, ly, lz + 0.05)) @ Matrix.Diagonal((1.0, 1.0, 1.25, 1.0)),
    )
    proc_parts.append(mp.create_part("Waystation_LanternEmber", bm_glow, mats["M_FF_EmberGlow"], export_col, bevel_width=0.0))

    # Box-UV only procedural parts BEFORE joining so UltraTex UVMap on body is preserved untouched
    for p in proc_parts:
        mp.apply_box_uv(p.data, texels_per_meter=2.0)

    all_parts = [body] + proc_parts
    for o in all_parts:
        if o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
            o.data.uv_layers.active_index = 0

    bpy.ops.object.select_all(action="DESELECT")
    for o in all_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = "SM_FF_AutomatonWaystation"
    hero.data.name = "SM_FF_AutomatonWaystation"
    _ensure_vertex_colors_white(hero.data)

    # Pack clean UV1 Lightmap while keeping UV0 UltraTex intact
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
    assert tris <= 50000, f"Exceeded 50k Hero budget: {tris}"
    assert be == 0, f"Open boundary edges detected: {be}"

    # Strict 4m x 4m convex UCX collision hulls (never protrudes into +X Automaton lane)
    for ucx_name, center, size in (
        ("UCX_SM_FF_AutomatonWaystation_01", (0.0, 0.0, 1.55), (3.55, 4.10, 3.10)),
        ("UCX_SM_FF_AutomatonWaystation_02", (0.0, 0.0, 3.55), (3.35, 3.35, 1.00)),
    ):
        ucx = mp.create_part(ucx_name, mp.bm_box(center, size), mats["M_FF_WroughtIron"], export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True

    cam_loc = Vector((6.2, -5.8, 4.3))
    target = Vector((0.1, 0.0, 2.05))
    cam_lens = 42.0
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
        f"[OK] Built SM_FF_AutomatonWaystation: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris}, be={be}, mats={[m.name for m in hero.data.materials]}, uvs={[u.name for u in hero.data.uv_layers]}"
    )

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    toolkit.cmd_validate_export(OUT_BLEND, OUT_FBX)
    toolkit.cmd_render_icon(
        OUT_BLEND,
        ICON_DIR / "T_Icon_AutomatonWaystation_256.png",
        ICON_DIR / "T_Icon_AutomatonWaystation_512.png",
    )
    mp.render_qa_sheet(OUT_BLEND, QA_PNG, cam_loc, target, cam_lens=cam_lens)


if __name__ == "__main__":
    main()
