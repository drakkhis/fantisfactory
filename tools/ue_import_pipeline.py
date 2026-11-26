"""
Manifest-driven headless Unreal Editor 5.6.1-CSS Python importer for FantisFactory.

Supports:
  - PBR texture sets (BaseColor sRGB, NormalDX TC_Normalmap, ORM TC_Masks, optional Emissive)
    auto-wired into compiled UMaterials (BaseColor, Normal, AO=R, Roughness=G, Metallic=B).
  - UI icons (TEXTUREGROUP_UI, TMGS_NO_MIPMAPS, TC_EDITOR_ICON).
  - FBX StaticMeshes (default scale 1.0 when exported from Blender with apply_unit_scale=True,
    one convex hull per UCX, Lightmap UV1, LargeProp LODs), slot assignment, and validation.
  - Standalone `--validate-only` check outside UnrealEditor-Cmd.

Usage inside UE5:
  UnrealEditor-Cmd <FactoryGame.uproject> -run=pythonscript -script=<this_file> -- --manifest <manifest.json>
Usage outside UE5:
  .venv/bin/python tools/ue_import_pipeline.py --validate-only [--manifest <manifest.json>]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"


def _load_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.exists():
        return {"materials": [], "derived_materials": [], "material_instances": [], "icons": [], "meshes": []}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def validate_manifest(manifest_path: Path) -> int:
    data = _load_manifest(manifest_path)
    errors: list[str] = []

    for mat in data.get("materials", []):
        for key in ("name", "dest_folder"):
            if key not in mat:
                errors.append(f"Material entry missing '{key}': {mat}")
        is_emissive_const = "emissive_color" in mat and "base_color" not in mat
        if not is_emissive_const:
            for key in ("base_color", "normal_dx", "orm"):
                if key not in mat:
                    errors.append(f"Material entry missing '{key}': {mat}")
        else:
            ec = mat.get("emissive_color")
            if not (isinstance(ec, list) and len(ec) == 3 and all(isinstance(v, (int, float)) for v in ec)):
                errors.append(f"Material '{mat.get('name')}' emissive_color must be [R, G, B], got: {ec}")
        for tex_key in ("base_color", "normal_dx", "orm", "emissive"):
            if tex_key in mat and mat[tex_key]:
                p = REPO_ROOT / mat[tex_key]
                if not p.exists():
                    errors.append(f"Missing texture file for {mat.get('name')}: {p}")

    for dm in data.get("derived_materials", []):
        for key in ("name", "dest_folder", "source"):
            if key not in dm:
                errors.append(f"Derived material entry missing '{key}': {dm}")

    for mi in data.get("material_instances", []):
        for key in ("name", "dest_folder", "parent"):
            if key not in mi:
                errors.append(f"MaterialInstance entry missing '{key}': {mi}")
        for param_name, tex_spec in mi.get("textures", {}).items():
            if not isinstance(tex_spec, dict) or "file" not in tex_spec:
                errors.append(f"MaterialInstance '{mi.get('name')}' texture '{param_name}' missing 'file'")
            elif not (REPO_ROOT / tex_spec["file"]).exists():
                errors.append(f"Missing MI texture for {mi.get('name')}.{param_name}: {REPO_ROOT / tex_spec['file']}")

    for icon in data.get("icons", []):
        for key in ("name", "dest_folder", "file"):
            if key not in icon:
                errors.append(f"Icon entry missing '{key}': {icon}")
        if "file" in icon and not (REPO_ROOT / icon["file"]).exists():
            errors.append(f"Missing icon file: {REPO_ROOT / icon['file']}")

    for mesh in data.get("meshes", []):
        for key in ("name", "dest_folder", "fbx", "materials"):
            if key not in mesh:
                errors.append(f"Mesh entry missing '{key}': {mesh}")
        if "fbx" in mesh and not (REPO_ROOT / mesh["fbx"]).exists():
            errors.append(f"Missing FBX file: {REPO_ROOT / mesh['fbx']}")
        for sock in mesh.get("sockets", []):
            if "name" not in sock:
                errors.append(f"Mesh '{mesh.get('name')}' socket entry missing 'name': {sock}")
            loc = sock.get("location")
            if not (isinstance(loc, list) and len(loc) == 3 and all(isinstance(v, (int, float)) for v in loc)):
                errors.append(f"Mesh '{mesh.get('name')}' socket '{sock.get('name')}' location must be [x, y, z], got: {loc}")

    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print(
        f"[OK] UE import manifest valid ({manifest_path.relative_to(REPO_ROOT)}): "
        f"{len(data.get('materials', []))} materials, "
        f"{len(data.get('derived_materials', []))} derived materials, "
        f"{len(data.get('material_instances', []))} material instances, "
        f"{len(data.get('icons', []))} icons, "
        f"{len(data.get('meshes', []))} meshes."
    )
    return 0


def run_ue_import(manifest_path: Path) -> None:
    import unreal  # type: ignore[import-not-found]

    data = _load_manifest(manifest_path)
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/FantisFactory"], True)

    def import_texture(src_file: Path, dest_folder: str, asset_name: str, kind: str) -> Any:
        task = unreal.AssetImportTask()
        task.filename = str(src_file)
        task.destination_path = dest_folder
        task.destination_name = asset_name
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False

        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        asset_path = f"{dest_folder}/{asset_name}"
        imported = task.get_objects()
        tex = imported[0] if imported else unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(tex, unreal.Texture2D):
            raise RuntimeError(f"Failed to load imported Texture2D at {asset_path}")

        if kind == "normal":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif kind == "orm":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        elif kind == "icon":
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_no_alpha", False)

        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        return tex

    materials_by_name: dict[str, Any] = {}
    mel = unreal.MaterialEditingLibrary

    for mat_spec in data.get("materials", []):
        mat_name = mat_spec["name"]
        dest_folder = mat_spec["dest_folder"]
        tex_folder = mat_spec.get("texture_folder", f"{dest_folder}/Textures")

        mat_path = f"{dest_folder}/{mat_name}.{mat_name}"
        mat = unreal.load_asset(mat_path)
        if mat is None:
            mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                asset_name=mat_name,
                package_path=dest_folder,
                asset_class=unreal.Material,
                factory=unreal.MaterialFactoryNew(),
            )
        mel.delete_all_material_expressions(mat)
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        mat.set_editor_property("used_with_spline_meshes", True)

        if mat_spec.get("base_color"):
            bc_tex = import_texture(REPO_ROOT / mat_spec["base_color"], tex_folder, f"T_{mat_name}_BaseColor", "srgb")
            nx_tex = import_texture(REPO_ROOT / mat_spec["normal_dx"], tex_folder, f"T_{mat_name}_NormalDX", "normal")
            orm_tex = import_texture(REPO_ROOT / mat_spec["orm"], tex_folder, f"T_{mat_name}_ORM", "orm")

            bc_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -240)
            bc_node.set_editor_property("texture", bc_tex)

            nx_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 40)
            nx_node.set_editor_property("texture", nx_tex)
            nx_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

            orm_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 320)
            orm_node.set_editor_property("texture", orm_tex)
            orm_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

            mel.connect_material_property(bc_node, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
            mel.connect_material_property(nx_node, "RGB", unreal.MaterialProperty.MP_NORMAL)
            mel.connect_material_property(orm_node, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
            mel.connect_material_property(orm_node, "G", unreal.MaterialProperty.MP_ROUGHNESS)
            mel.connect_material_property(orm_node, "B", unreal.MaterialProperty.MP_METALLIC)
        else:
            bc_rgb = mat_spec.get("base_color_rgb", [0.08, 0.03, 0.01])
            bc_const = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -420, -200)
            bc_const.set_editor_property(
                "constant",
                unreal.LinearColor(float(bc_rgb[0]), float(bc_rgb[1]), float(bc_rgb[2]), 1.0),
            )
            rough_const = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -420, 80)
            rough_const.set_editor_property("r", float(mat_spec.get("roughness", 0.65)))
            mel.connect_material_property(bc_const, "", unreal.MaterialProperty.MP_BASE_COLOR)
            mel.connect_material_property(rough_const, "", unreal.MaterialProperty.MP_ROUGHNESS)

        if mat_spec.get("emissive"):
            em_tex = import_texture(REPO_ROOT / mat_spec["emissive"], tex_folder, f"T_{mat_name}_Emissive", "srgb")
            em_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 600)
            em_node.set_editor_property("texture", em_tex)
            mel.connect_material_property(em_node, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        elif mat_spec.get("emissive_color"):
            ec = mat_spec["emissive_color"]
            ec_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -420, 560)
            ec_node.set_editor_property("constant", unreal.LinearColor(float(ec[0]), float(ec[1]), float(ec[2]), 1.0))
            es_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -420, 740)
            es_node.set_editor_property("r", float(mat_spec.get("emissive_strength", 1.0)))
            mul_node = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 620)
            mel.connect_material_expressions(ec_node, "", mul_node, "A")
            mel.connect_material_expressions(es_node, "", mul_node, "B")
            mel.connect_material_property(mul_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        mel.layout_material_expressions(mat)
        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
        materials_by_name[mat_name] = mat
        unreal.log(f"[FantisFactory] Built UE Material: {mat.get_path_name()}")

    blend_mode_map = {
        "BLEND_Opaque": unreal.BlendMode.BLEND_OPAQUE,
        "BLEND_Masked": unreal.BlendMode.BLEND_MASKED,
        "BLEND_Translucent": unreal.BlendMode.BLEND_TRANSLUCENT,
    }
    for dm_spec in data.get("derived_materials", []):
        dm_name = dm_spec["name"]
        dest_folder = dm_spec["dest_folder"]
        source_path = dm_spec["source"]
        target_asset_path = f"{dest_folder}/{dm_name}"

        if unreal.EditorAssetLibrary.does_asset_exist(target_asset_path):
            unreal.EditorAssetLibrary.delete_asset(target_asset_path)

        mat = unreal.EditorAssetLibrary.duplicate_asset(source_path, target_asset_path)
        if not isinstance(mat, unreal.Material):
            raise RuntimeError(f"Failed to duplicate derived material '{dm_name}' from '{source_path}'")

        blend_key = dm_spec.get("blend_mode", "BLEND_Masked")
        if blend_key not in blend_mode_map:
            raise RuntimeError(f"Unsupported blend_mode '{blend_key}' on derived material '{dm_name}'")
        mat.set_editor_property("blend_mode", blend_mode_map[blend_key])
        mat.set_editor_property("two_sided", bool(dm_spec.get("two_sided", False)))
        mat.set_editor_property("opacity_mask_clip_value", float(dm_spec.get("opacity_mask_clip_value", 0.3333)))
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        mat.set_editor_property("used_with_spline_meshes", True)

        make_ma = unreal.find_object(mat, "MaterialExpressionMakeMaterialAttributes_0")
        bc_node = unreal.find_object(mat, "MaterialExpressionTextureSampleParameter2D_0")
        relf_node = unreal.find_object(mat, "MaterialExpressionTextureSampleParameter2D_1")
        if not all((make_ma, bc_node, relf_node)):
            raise RuntimeError(
                f"Expected expression nodes missing on derived material '{dm_name}' from '{source_path}': "
                f"make_ma={make_ma}, bc_node={bc_node}, relf_node={relf_node}"
            )

        def _connect(src_expr: Any, src_pin: str, dst_expr: Any, dst_pin: str) -> None:
            if not mel.connect_material_expressions(src_expr, src_pin, dst_expr, dst_pin):
                raise RuntimeError(
                    f"Failed connecting {src_expr.get_name()}.{src_pin} -> {dst_expr.get_name()}.{dst_pin} on '{dm_name}'"
                )

        if dm_spec.get("wire_basecolour_alpha_to_opacity_mask", False):
            _connect(bc_node, "A", make_ma, "OpacityMask")

        if dm_spec.get("bypass_paint_tint", False):
            _connect(bc_node, "RGB", make_ma, "BaseColor")
            _connect(relf_node, "R", make_ma, "Metallic")
            _connect(relf_node, "G", make_ma, "Roughness")
            _connect(relf_node, "A", make_ma, "AmbientOcclusion")

        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
        materials_by_name[dm_name] = mat
        unreal.log(f"[FantisFactory] Built derived UE Material: {mat.get_path_name()}")

    for mi_spec in data.get("material_instances", []):
        mi_name = mi_spec["name"]
        dest_folder = mi_spec["dest_folder"]
        tex_folder = mi_spec.get("texture_folder", f"{dest_folder}/Textures")
        parent_obj = unreal.load_asset(mi_spec["parent"])
        if parent_obj is None:
            raise RuntimeError(f"Missing parent asset for MaterialInstance '{mi_name}': {mi_spec['parent']}")

        mi_path = f"{dest_folder}/{mi_name}.{mi_name}"
        mic = unreal.load_asset(mi_path)
        if mic is None:
            mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                asset_name=mi_name,
                package_path=dest_folder,
                asset_class=unreal.MaterialInstanceConstant,
                factory=unreal.MaterialInstanceConstantFactoryNew(),
            )
        mel.set_material_instance_parent(mic, parent_obj)

        for param_name, tex_spec in mi_spec.get("textures", {}).items():
            tex_kind = tex_spec.get("kind", "srgb")
            tex_obj = import_texture(
                REPO_ROOT / tex_spec["file"],
                tex_folder,
                f"T_{mi_name}_{param_name}",
                tex_kind,
            )
            mel.set_material_instance_texture_parameter_value(mic, param_name, tex_obj)
            if mel.get_material_instance_texture_parameter_value(mic, param_name) != tex_obj:
                unreal.log_warning(f"[FantisFactory] Texture parameter '{param_name}' not matched on {mi_name}")

        for param_name, val in mi_spec.get("scalars", {}).items():
            mel.set_material_instance_scalar_parameter_value(mic, param_name, float(val))

        for param_name, rgba in mi_spec.get("vectors", {}).items():
            lc = unreal.LinearColor(float(rgba[0]), float(rgba[1]), float(rgba[2]), float(rgba[3]))
            mel.set_material_instance_vector_parameter_value(mic, param_name, lc)

        mel.update_material_instance(mic)
        unreal.EditorAssetLibrary.save_loaded_asset(mic)
        materials_by_name[mi_name] = mic
        unreal.log(f"[FantisFactory] Built UE MaterialInstance: {mic.get_path_name()}")

    for icon_spec in data.get("icons", []):
        import_texture(
            REPO_ROOT / icon_spec["file"],
            icon_spec["dest_folder"],
            icon_spec["name"],
            "icon",
        )

    for mesh_spec in data.get("meshes", []):
        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)

        sm_data = options.get_editor_property("static_mesh_import_data")
        sm_data.set_editor_property("static_mesh_lod_group", mesh_spec.get("lod_group", "LargeProp"))
        sm_data.set_editor_property("combine_meshes", True)
        sm_data.set_editor_property("auto_generate_collision", False)
        sm_data.set_editor_property("one_convex_hull_per_ucx", True)
        sm_data.set_editor_property("generate_lightmap_u_vs", False)
        sm_data.set_editor_property("convert_scene_unit", False)
        sm_data.set_editor_property("import_uniform_scale", float(mesh_spec.get("scale", 1.0)))
        sm_data.set_editor_property("remove_degenerates", True)

        task = unreal.AssetImportTask()
        task.filename = str(REPO_ROOT / mesh_spec["fbx"])
        task.destination_path = mesh_spec["dest_folder"]
        task.destination_name = mesh_spec["name"]
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False
        task.options = options

        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = unreal.EditorAssetLibrary.load_asset(f"{mesh_spec['dest_folder']}/{mesh_spec['name']}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Failed to import StaticMesh {mesh_spec['name']}")

        slot_map = mesh_spec.get("materials", {})
        static_materials = mesh.get_editor_property("static_materials")
        for idx, slot in enumerate(static_materials):
            slot_name = str(slot.material_slot_name)
            target_mat_name = slot_map.get(slot_name, slot_name)
            mat_obj = materials_by_name.get(target_mat_name)
            if mat_obj is None:
                mat_obj = unreal.load_asset(target_mat_name)
            if mat_obj is None:
                raise RuntimeError(f"Unmatched material slot '{slot_name}' on {mesh_spec['name']}")
            mesh.set_material(idx, mat_obj)

        mesh.set_editor_property("light_map_coordinate_index", 1)
        mesh.set_editor_property("light_map_resolution", int(mesh_spec.get("lightmap_res", 128)))

        for existing_sock in mesh.get_sockets_by_tag(""):
            existing_sock.set_editor_property("relative_scale", unreal.Vector(1.0, 1.0, 1.0))

        socket_count = 0
        for sock_spec in mesh_spec.get("sockets", []):
            sock_name = str(sock_spec["name"])
            sock = mesh.find_socket(sock_name)
            if sock is None:
                raise RuntimeError(
                    f"Missing FBX-imported StaticMeshSocket '{sock_name}' on {mesh_spec['name']}. "
                    f"Ensure SOCKET_{sock_name} Empty exists in Blender Export_Model."
                )
            loc = sock_spec["location"]
            rot = sock_spec.get("rotation", [0.0, 0.0, 0.0])
            scl = sock_spec.get("scale", [1.0, 1.0, 1.0])
            sock.set_editor_property("relative_location", unreal.Vector(float(loc[0]), float(loc[1]), float(loc[2])))
            sock.set_editor_property(
                "relative_rotation",
                unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])),
            )
            sock.set_editor_property("relative_scale", unreal.Vector(float(scl[0]), float(scl[1]), float(scl[2])))
            socket_count += 1

        bbox = mesh.get_bounding_box()
        size = bbox.max - bbox.min
        if size.x <= 0.0 or size.y <= 0.0 or size.z <= 0.0:
            raise RuntimeError(f"Degenerate bounding box on {mesh_spec['name']}: {size}")

        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        unreal.log(
            f"[FantisFactory] Imported StaticMesh {mesh_spec['name']}: "
            f"Size=({size.x:.1f}, {size.y:.1f}, {size.z:.1f}) cm, LODs={mesh.get_num_lods()}, Sockets={socket_count}"
        )

    unreal.EditorAssetLibrary.save_directory("/FantisFactory", only_if_is_dirty=False, recursive=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="FantisFactory UE5 headless asset import pipeline.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to import manifest JSON.")
    parser.add_argument("--validate-only", action="store_true", help="Validate manifest paths outside UE5.")
    args, _unknown = parser.parse_known_args()

    if args.validate_only:
        return validate_manifest(args.manifest)

    try:
        import unreal  # type: ignore[import-not-found]  # noqa: F401
    except ImportError:
        print("ERROR: 'unreal' module not found. Run via UnrealEditor-Cmd or pass --validate-only.", file=sys.stderr)
        return 1

    if validate_manifest(args.manifest) != 0:
        return 1

    run_ue_import(args.manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
