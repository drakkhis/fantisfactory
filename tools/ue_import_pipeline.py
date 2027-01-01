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
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"


def _resolve_manifest_path(manifest_path: Path) -> Path:
    if not manifest_path.is_absolute() and not manifest_path.exists():
        repo_candidate = REPO_ROOT / manifest_path
        if repo_candidate.exists():
            return repo_candidate
    return manifest_path


def _load_manifest(manifest_path: Path) -> dict[str, Any]:
    resolved = _resolve_manifest_path(manifest_path)
    if not resolved.exists():
        raise FileNotFoundError(f"Manifest file not found: {resolved}")
    return json.loads(resolved.read_text(encoding="utf-8"))


def validate_manifest(manifest_path: Path) -> int:
    manifest_path = _resolve_manifest_path(manifest_path)
    if not manifest_path.exists():
        print(f"[ERROR] Manifest file not found: {manifest_path}", file=sys.stderr)
        return 1
    data = _load_manifest(manifest_path)
    errors: list[str] = []

    macro_path = data.get("shared_macro_texture")
    if macro_path:
        p = REPO_ROOT / macro_path
        if not p.exists():
            errors.append(f"Missing shared_macro_texture file: {p}")

    for mat in data.get("materials", []):
        for key in ("name", "dest_folder"):
            if key not in mat:
                errors.append(f"Material entry missing '{key}': {mat}")
        mat_kind = mat.get("material_kind", "")
        is_emissive_const = "emissive_color" in mat and "base_color" not in mat
        is_procedural_translucent = mat_kind in ("cistern_glass", "cistern_liquid", "cistern_gas")
        if is_procedural_translucent:
            if not macro_path:
                errors.append(f"Material '{mat.get('name')}' requires shared_macro_texture")
        elif not is_emissive_const:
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

    for tex in data.get("textures", []):
        for key in ("name", "dest_folder", "file"):
            if key not in tex:
                errors.append(f"Texture entry missing '{key}': {tex}")
        if "file" in tex and not (REPO_ROOT / tex["file"]).exists():
            errors.append(f"Missing texture file: {REPO_ROOT / tex['file']}")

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

    for sk in data.get("skeletal_meshes", []):
        for key in ("name", "dest_folder", "fbx", "materials"):
            if key not in sk:
                errors.append(f"Skeletal mesh entry missing '{key}': {sk}")
        if "fbx" in sk and not (REPO_ROOT / sk["fbx"]).exists():
            errors.append(f"Missing skeletal FBX file: {REPO_ROOT / sk['fbx']}")
        for sock in sk.get("sockets", []):
            for k in ("name", "bone"):
                if k not in sock:
                    errors.append(f"SkeletalMesh '{sk.get('name')}' socket missing '{k}': {sock}")
            if "location" not in sock and "mesh_location" not in sock:
                errors.append(
                    f"SkeletalMesh '{sk.get('name')}' socket '{sock.get('name')}' must specify 'location' or 'mesh_location'"
                )

    for anim in data.get("anim_sequences", []):
        for key in ("name", "dest_folder", "fbx", "skeleton"):
            if key not in anim:
                errors.append(f"AnimSequence entry missing '{key}': {anim}")
        if "fbx" in anim and not (REPO_ROOT / anim["fbx"]).exists():
            errors.append(f"Missing animation FBX file: {REPO_ROOT / anim['fbx']}")

    for sw in data.get("sound_waves", []):
        for key in ("name", "dest_folder", "wav"):
            if key not in sw:
                errors.append(f"SoundWave entry missing '{key}': {sw}")
        if "wav" in sw and not (REPO_ROOT / sw["wav"]).exists():
            errors.append(f"Missing WAV file for SoundWave {sw.get('name')}: {REPO_ROOT / sw['wav']}")

    icon_lib_spec = data.get("icon_library")
    if icon_lib_spec is not None:
        if not isinstance(icon_lib_spec, dict):
            errors.append(f"'icon_library' must be an object, got: {type(icon_lib_spec).__name__}")
        else:
            for key in ("asset_path", "manifest"):
                if key not in icon_lib_spec:
                    errors.append(f"icon_library missing '{key}': {icon_lib_spec}")
            if "manifest" in icon_lib_spec:
                lib_manifest = REPO_ROOT / icon_lib_spec["manifest"]
                if not lib_manifest.exists():
                    errors.append(f"Missing icon_library manifest file: {lib_manifest}")
                else:
                    lib_data = json.loads(lib_manifest.read_text(encoding="utf-8"))
                    seen_ids: set[int] = set()
                    valid_types = {
                        "ESIT_Building",
                        "ESIT_Part",
                        "ESIT_Equipment",
                        "ESIT_Monochrome",
                        "ESIT_Material",
                        "ESIT_Custom",
                        "ESIT_MapStamp",
                        "ESIT_None",
                    }
                    for row in lib_data.get("entries", []):
                        rid = row.get("id")
                        rtype = row.get("icon_type")
                        if not isinstance(rid, int) or rid < 0 or rid in seen_ids:
                            errors.append(f"icon_library invalid/duplicate id: {row}")
                        else:
                            seen_ids.add(rid)
                        if rtype not in valid_types:
                            errors.append(f"icon_library invalid icon_type '{rtype}' in entry {rid}")

    if errors:
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    resolved_manifest = manifest_path.resolve()
    try:
        manifest_label = str(resolved_manifest.relative_to(REPO_ROOT))
    except ValueError:
        manifest_label = str(resolved_manifest)

    print(
        f"[OK] UE import manifest valid ({manifest_label}): "
        f"{len(data.get('materials', []))} materials, "
        f"{len(data.get('derived_materials', []))} derived materials, "
        f"{len(data.get('material_instances', []))} material instances, "
        f"{len(data.get('textures', []))} textures, "
        f"{len(data.get('icons', []))} icons, "
        f"{len(data.get('meshes', []))} meshes, "
        f"{len(data.get('skeletal_meshes', []))} skeletal meshes, "
        f"{len(data.get('anim_sequences', []))} anim sequences, "
        f"{len(data.get('sound_waves', []))} sound_waves."
    )
    return 0


def run_ue_import(manifest_path: Path) -> None:
    import unreal  # type: ignore[import-not-found]

    manifest_path = _resolve_manifest_path(manifest_path)
    data = _load_manifest(manifest_path)
    unreal.log(
        f"[FantisFactory] Using manifest: {manifest_path} "
        f"(icons={len(data.get('icons', []))}, icon_library={bool(data.get('icon_library'))})"
    )
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        ["/FantisFactory", "/FantisFactoryIcons", "/FantisFactoryMedia", "/FantisFactoryFauna"], True
    )

    reuse_existing_textures = bool(data.get("reuse_existing_textures", False))

    def import_texture(src_file: Path, dest_folder: str, asset_name: str, kind: str) -> Any:
        asset_path = f"{dest_folder}/{asset_name}"
        if reuse_existing_textures:
            existing_tex = unreal.EditorAssetLibrary.load_asset(asset_path)
            if isinstance(existing_tex, unreal.Texture2D):
                return existing_tex
        task = unreal.AssetImportTask()
        task.filename = str(src_file)
        task.destination_path = dest_folder
        task.destination_name = asset_name
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False

        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        imported = task.get_objects()
        tex = imported[0] if imported else unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(tex, unreal.Texture2D):
            raise RuntimeError(f"Failed to load imported Texture2D at {asset_path}")

        if kind == "normal":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif kind == "orm":
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_no_alpha", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        elif kind == "icon":
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("compression_no_alpha", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        elif kind == "icon_compressed":
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        elif kind == "ui_clamp":
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        else:
            tex.set_editor_property("srgb", True)
            tex.set_editor_property("compression_no_alpha", False)

        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        return tex

    materials_by_name: dict[str, Any] = {}
    mel = unreal.MaterialEditingLibrary

    macro_rel = data.get("shared_macro_texture")
    macro_tex = None
    if macro_rel:
        macro_tex = import_texture(
            REPO_ROOT / macro_rel,
            "/FantisFactory/Materials/Textures",
            "T_FF_MacroVariation_Linear",
            "orm",
        )
    elif data.get("materials"):
        raise RuntimeError("Manifest missing required 'shared_macro_texture' for shared PBR anti-tiling.")

    needs_stencil_atlas = any(
        bool(m.get("base_color")) and not m.get("material_kind")
        for m in data.get("materials", [])
    )
    stencil_atlas_tex = None
    if needs_stencil_atlas:
        stencil_atlas_tex = unreal.EditorAssetLibrary.load_asset(
            "/FantisFactory/Materials/Textures/TX_FF_Stencils_4096x4096"
        )
        if stencil_atlas_tex is None:
            stencil_atlas_tex = unreal.EditorAssetLibrary.load_asset(
                "/Game/FactoryGame/Buildable/Building/Foundation/Stencils/TX_Stencils_8192x8192"
            )
            if stencil_atlas_tex is not None:
                unreal.log_warning(
                    "TX_FF_Stencils_4096x4096 not found; falling back to vanilla TX_Stencils_8192x8192"
                )
        if stencil_atlas_tex is None:
            raise RuntimeError(
                "Failed to load stencil atlas TX_FF_Stencils_4096x4096 or vanilla fallback TX_Stencils_8192x8192"
            )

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
        mat.set_editor_property("used_with_skeletal_mesh", True)

        def _connect_expr(src: Any, src_pin: str, dst: Any, dst_pin: str) -> None:
            if not mel.connect_material_expressions(src, src_pin, dst, dst_pin):
                raise RuntimeError(
                    f"[{mat_name}] Failed to wire {src.get_name()}.{src_pin!r} -> {dst.get_name()}.{dst_pin!r}"
                )

        def _connect_prop(src: Any, src_pin: str, prop: Any) -> None:
            if not mel.connect_material_property(src, src_pin, prop):
                raise RuntimeError(f"[{mat_name}] Failed to wire {src.get_name()}.{src_pin!r} -> {prop}")

        def _scalar_param(
            param_name: str,
            default_val: float,
            x: int,
            y: int,
            group: str = "AntiTiling",
        ) -> Any:
            p_node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
            p_node.set_editor_property("parameter_name", param_name)
            p_node.set_editor_property("default_value", float(default_val))
            p_node.set_editor_property("group", group)
            return p_node

        def _const_val(val: float, x: int, y: int) -> Any:
            c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
            c.set_editor_property("r", float(val))
            return c

        def _const2(r: float, g: float, x: int, y: int) -> Any:
            c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, x, y)
            c.set_editor_property("r", float(r))
            c.set_editor_property("g", float(g))
            return c

        def _bin_op(expr_cls: Any, a: Any, pin_a: str, b: Any, pin_b: str, x: int, y: int) -> Any:
            node = mel.create_material_expression(mat, expr_cls, x, y)
            _connect_expr(a, pin_a, node, "A")
            _connect_expr(b, pin_b, node, "B")
            return node

        def _un_op(expr_cls: Any, src: Any, pin: str, x: int, y: int) -> Any:
            node = mel.create_material_expression(mat, expr_cls, x, y)
            _connect_expr(src, pin, node, "")
            return node

        def _vector_param(
            param_name: str,
            default_rgba: list[float],
            x: int,
            y: int,
            group: str = "Emissive",
        ) -> Any:
            p_node = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
            p_node.set_editor_property("parameter_name", param_name)
            alpha = float(default_rgba[3]) if len(default_rgba) >= 4 else 1.0
            p_node.set_editor_property(
                "default_value",
                unreal.LinearColor(float(default_rgba[0]), float(default_rgba[1]), float(default_rgba[2]), alpha),
            )
            p_node.set_editor_property("group", group)
            return p_node

        mat_kind = mat_spec.get("material_kind", "")
        if mat_kind == "cistern_glass":
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL)
            mat.set_editor_property("two_sided", False)
            mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_NONE)

            p_glass_col = _vector_param("GlassColor", [0.86, 0.94, 0.98, 1.0], -420, -240, "Glass")
            p_rough = _scalar_param("Roughness", 0.06, -420, -60, "Glass")
            p_spec = _scalar_param("Specular", 0.85, -420, 60, "Glass")
            c_metal = _const_val(0.05, -420, 160)
            p_center_op = _scalar_param("CenterOpacity", 0.06, -420, 260, "Glass")
            p_edge_op = _scalar_param("EdgeOpacity", 0.46, -420, 360, "Glass")
            p_edge_glow = _scalar_param("EdgeGlow", 0.18, -420, 480, "Glass")

            fres = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -420, 600)
            fres.set_editor_property("exponent", 3.2)
            fres.set_editor_property("base_reflect_fraction", 0.04)

            lerp_op = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -120, 340)
            _connect_expr(p_center_op, "", lerp_op, "A")
            _connect_expr(p_edge_op, "", lerp_op, "B")
            _connect_expr(fres, "", lerp_op, "Alpha")
            sat_op = _un_op(unreal.MaterialExpressionSaturate, lerp_op, "", 80, 340)

            glow_w = _bin_op(unreal.MaterialExpressionMultiply, fres, "", p_edge_glow, "", -120, 540)
            em_col = _bin_op(unreal.MaterialExpressionMultiply, p_glass_col, "", glow_w, "", 80, 500)

            _connect_prop(p_glass_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
            _connect_prop(p_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
            _connect_prop(p_spec, "", unreal.MaterialProperty.MP_SPECULAR)
            _connect_prop(c_metal, "", unreal.MaterialProperty.MP_METALLIC)
            _connect_prop(sat_op, "", unreal.MaterialProperty.MP_OPACITY)
            _connect_prop(em_col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        elif mat_kind == "cistern_liquid":
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL)
            mat.set_editor_property("two_sided", True)
            mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_NONE)

            p_fluid_col = _vector_param("FluidColor", [0.12, 0.52, 0.82, 1.0], -420, -340, "Fluid")
            p_opacity = _scalar_param("FluidOpacity", 0.78, -420, -140, "Fluid")
            p_rough = _scalar_param("Roughness", 0.08, -420, -20, "Fluid")
            p_metal = _scalar_param("Metallic", 0.04, -420, 80, "Fluid")
            p_emissive = _scalar_param("EmissiveBoost", 0.14, -420, 180, "Fluid")
            p_wave_spd = _scalar_param("WaveSpeed", 0.18, -1100, 120, "Fluid")
            p_ripple_scl = _scalar_param("RippleScale", 0.0045, -1100, 220, "Fluid")
            p_norm_str = _scalar_param("NormalStrength", 0.28, -420, 520, "Fluid")
            p_wave_amp = _scalar_param("WaveAmplitude", 0.0, -780, 820, "Fluid")

            wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1480, 320)
            wp_xy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1260, 280)
            wp_xy.set_editor_property("r", True)
            wp_xy.set_editor_property("g", True)
            wp_xy.set_editor_property("b", False)
            wp_xy.set_editor_property("a", False)
            _connect_expr(wp, "", wp_xy, "")

            tm = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1260, 80)
            tm_spd = _bin_op(unreal.MaterialExpressionMultiply, tm, "", p_wave_spd, "", -940, 100)

            uv1_base = _bin_op(unreal.MaterialExpressionMultiply, wp_xy, "", p_ripple_scl, "", -940, 260)
            uv1_off = _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const2(1.0, 0.6, -1080, -40), "", -760, 80)
            uv1 = _bin_op(unreal.MaterialExpressionAdd, uv1_base, "", uv1_off, "", -620, 220)

            uv2_scl = _bin_op(unreal.MaterialExpressionMultiply, p_ripple_scl, "", _const_val(1.7, -1080, 380), "", -940, 420)
            uv2_base = _bin_op(unreal.MaterialExpressionMultiply, wp_xy, "", uv2_scl, "", -780, 420)
            uv2_off = _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const2(-0.7, 0.85, -1080, 40), "", -760, 320)
            uv2 = _bin_op(unreal.MaterialExpressionAdd, uv2_base, "", uv2_off, "", -620, 420)

            ma = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 220)
            ma.set_editor_property("texture", macro_tex)
            ma.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            ma.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(uv1, "", ma, "UVs")

            mb = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 460)
            mb.set_editor_property("texture", macro_tex)
            mb.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            mb.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(uv2, "", mb, "UVs")

            w_avg = _bin_op(
                unreal.MaterialExpressionMultiply,
                _bin_op(unreal.MaterialExpressionAdd, ma, "R", mb, "G", -180, 240),
                "",
                _const_val(0.5, -180, 340),
                "",
                -40,
                240,
            )

            fres = mel.create_material_expression(mat, unreal.MaterialExpressionFresnel, -420, -480)
            fres.set_editor_property("exponent", 2.6)
            fres.set_editor_property("base_reflect_fraction", 0.04)

            bc_dark = _bin_op(unreal.MaterialExpressionMultiply, p_fluid_col, "", _const_val(0.72, -180, -460), "", -20, -420)
            bc_lit = _bin_op(unreal.MaterialExpressionMultiply, p_fluid_col, "", _const_val(1.35, -180, -340), "", -20, -320)
            bc_alpha = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(
                    unreal.MaterialExpressionAdd,
                    w_avg,
                    "",
                    _bin_op(unreal.MaterialExpressionMultiply, fres, "", _const_val(0.40, -180, -560), "", -20, -520),
                    "",
                    120,
                    -200,
                ),
                "",
                260,
                -220,
            )
            bc_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 400, -340)
            _connect_expr(bc_dark, "", bc_lerp, "A")
            _connect_expr(bc_lit, "", bc_lerp, "B")
            _connect_expr(bc_alpha, "", bc_lerp, "Alpha")

            em_fres = _bin_op(unreal.MaterialExpressionMultiply, fres, "", _const_val(0.22, -40, 220), "", 40, 200)
            em_gain = _bin_op(unreal.MaterialExpressionAdd, p_emissive, "", em_fres, "", 140, 140)
            em_out = _bin_op(unreal.MaterialExpressionMultiply, p_fluid_col, "", em_gain, "", 280, 120)

            # Animated tangent-space normal from dual-scrolled noise
            c_half = _const_val(0.5, -300, 560)
            nx = _bin_op(
                unreal.MaterialExpressionMultiply,
                _bin_op(unreal.MaterialExpressionSubtract, ma, "R", c_half, "", -160, 480),
                "",
                p_norm_str,
                "",
                0,
                480,
            )
            ny = _bin_op(
                unreal.MaterialExpressionMultiply,
                _bin_op(unreal.MaterialExpressionSubtract, mb, "G", c_half, "", -160, 620),
                "",
                p_norm_str,
                "",
                0,
                620,
            )
            n_xy = _bin_op(unreal.MaterialExpressionAppendVector, nx, "", ny, "", 160, 520)
            n_xyz = _bin_op(unreal.MaterialExpressionAppendVector, n_xy, "", _const_val(1.0, 160, 640), "", 320, 540)

            # Opacity: slightly richer at grazing angles
            op_hi = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionAdd, p_opacity, "", _const_val(0.16, -160, -100), "", 0, -100),
                "",
                140,
                -100,
            )
            op_lerp = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 320, -100)
            _connect_expr(p_opacity, "", op_lerp, "A")
            _connect_expr(op_hi, "", op_lerp, "B")
            _connect_expr(fres, "", op_lerp, "Alpha")

            # Gentle WPO meniscus ripple along World Z (Period=1 -> sin(2*pi*x))
            wp_x = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1260, 680)
            wp_x.set_editor_property("r", True)
            wp_x.set_editor_property("g", False)
            wp_x.set_editor_property("b", False)
            wp_x.set_editor_property("a", False)
            _connect_expr(wp, "", wp_x, "")

            wp_y = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1260, 820)
            wp_y.set_editor_property("r", False)
            wp_y.set_editor_property("g", True)
            wp_y.set_editor_property("b", False)
            wp_y.set_editor_property("a", False)
            _connect_expr(wp, "", wp_y, "")

            wx_phase = _bin_op(
                unreal.MaterialExpressionAdd,
                _bin_op(unreal.MaterialExpressionMultiply, wp_x, "", _const_val(0.004, -1060, 720), "", -900, 680),
                "",
                _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const_val(1.4, -900, 580), "", -740, 600),
                "",
                -580,
                680,
            )
            wy_phase = _bin_op(
                unreal.MaterialExpressionSubtract,
                _bin_op(unreal.MaterialExpressionMultiply, wp_y, "", _const_val(0.004, -1060, 860), "", -900, 820),
                "",
                _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const_val(1.1, -900, 920), "", -740, 920),
                "",
                -580,
                820,
            )
            wx_s = _un_op(unreal.MaterialExpressionSine, wx_phase, "", -420, 680)
            wy_c = _un_op(unreal.MaterialExpressionCosine, wy_phase, "", -420, 820)
            wz_val = _bin_op(
                unreal.MaterialExpressionMultiply,
                _bin_op(unreal.MaterialExpressionMultiply, wx_s, "", wy_c, "", -240, 740),
                "",
                p_wave_amp,
                "",
                -80,
                760,
            )
            wpo_vec = _bin_op(unreal.MaterialExpressionAppendVector, _const2(0.0, 0.0, -80, 900), "", wz_val, "", 120, 820)

            _connect_prop(bc_lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
            _connect_prop(em_out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            _connect_prop(p_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
            _connect_prop(_const_val(0.90, 160, 20), "", unreal.MaterialProperty.MP_SPECULAR)
            _connect_prop(p_metal, "", unreal.MaterialProperty.MP_METALLIC)
            _connect_prop(n_xyz, "", unreal.MaterialProperty.MP_NORMAL)
            _connect_prop(op_lerp, "", unreal.MaterialProperty.MP_OPACITY)
            _connect_prop(wpo_vec, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        elif mat_kind == "cistern_gas":
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
            mat.set_editor_property("two_sided", True)
            mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_NONE)

            p_gas_col = _vector_param("GasColor", [0.78, 0.88, 0.96, 1.0], -420, -240, "Gas")
            p_gas_dens = _scalar_param("GasDensity", 0.35, -420, -40, "Gas")
            p_gas_spd = _scalar_param("GasSpeed", 0.12, -1080, 120, "Gas")
            p_gas_em = _scalar_param("GasEmissive", 0.22, -420, 80, "Gas")
            p_layer_off = _scalar_param("LayerOffset", 0.0, -1080, 220, "Gas")

            uv0 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1380, 320)
            uv_cent = _bin_op(unreal.MaterialExpressionSubtract, uv0, "", _const2(0.5, 0.5, -1380, 480), "", -1160, 420)
            r_dot = _bin_op(unreal.MaterialExpressionDotProduct, uv_cent, "", uv_cent, "", -960, 460)
            r2 = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionMultiply, r_dot, "", _const_val(4.0, -960, 580), "", -780, 480),
                "",
                -600,
                480,
            )
            inv_r2 = _un_op(unreal.MaterialExpressionOneMinus, r2, "", -420, 480)
            radial_mask = _bin_op(unreal.MaterialExpressionMultiply, inv_r2, "", inv_r2, "", -240, 480)

            tm = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1260, 20)
            tm_spd = _bin_op(unreal.MaterialExpressionMultiply, tm, "", p_gas_spd, "", -920, 40)

            g_uv1 = _bin_op(
                unreal.MaterialExpressionAdd,
                _bin_op(
                    unreal.MaterialExpressionAdd,
                    _bin_op(unreal.MaterialExpressionMultiply, uv0, "", _const_val(1.4, -1080, 300), "", -900, 260),
                    "",
                    _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const2(0.6, 0.4, -920, -80), "", -720, 40),
                    "",
                    -700,
                    200,
                ),
                "",
                p_layer_off,
                "",
                -540,
                200,
            )
            g_uv2 = _bin_op(
                unreal.MaterialExpressionAdd,
                _bin_op(
                    unreal.MaterialExpressionAdd,
                    _bin_op(unreal.MaterialExpressionMultiply, uv0, "", _const_val(2.3, -1080, 360), "", -900, 340),
                    "",
                    _bin_op(unreal.MaterialExpressionMultiply, tm_spd, "", _const2(-0.5, 0.7, -920, 140), "", -720, 120),
                    "",
                    -700,
                    320,
                ),
                "",
                _bin_op(unreal.MaterialExpressionMultiply, p_layer_off, "", _const_val(1.7, -700, 400), "", -540, 340),
                "",
                -520,
                320,
            )

            ga = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -340, 180)
            ga.set_editor_property("texture", macro_tex)
            ga.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            ga.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(g_uv1, "", ga, "UVs")

            gb = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -340, 340)
            gb.set_editor_property("texture", macro_tex)
            gb.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            gb.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(g_uv2, "", gb, "UVs")

            cloud = _bin_op(
                unreal.MaterialExpressionMultiply,
                _bin_op(unreal.MaterialExpressionAdd, ga, "R", gb, "G", -100, 220),
                "",
                _const_val(0.5, -100, 320),
                "",
                60,
                220,
            )
            gas_op = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(
                    unreal.MaterialExpressionMultiply,
                    _bin_op(unreal.MaterialExpressionMultiply, radial_mask, "", cloud, "", 200, 360),
                    "",
                    p_gas_dens,
                    "",
                    340,
                    300,
                ),
                "",
                480,
                300,
            )
            gas_em = _bin_op(unreal.MaterialExpressionMultiply, p_gas_col, "", p_gas_em, "", -120, 40)

            _connect_prop(p_gas_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
            _connect_prop(gas_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            _connect_prop(gas_op, "", unreal.MaterialProperty.MP_OPACITY)
        elif mat_spec.get("base_color"):
            at = mat_spec.get("anti_tiling", {})
            bc_tex = import_texture(REPO_ROOT / mat_spec["base_color"], tex_folder, f"T_{mat_name}_BaseColor", "srgb")
            nx_tex = import_texture(REPO_ROOT / mat_spec["normal_dx"], tex_folder, f"T_{mat_name}_NormalDX", "normal")
            orm_tex = import_texture(REPO_ROOT / mat_spec["orm"], tex_folder, f"T_{mat_name}_ORM", "orm")

            uv0_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1520, -260)
            u_mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1360, -340)
            u_mask.set_editor_property("r", True)
            u_mask.set_editor_property("g", False)
            u_mask.set_editor_property("b", False)
            u_mask.set_editor_property("a", False)
            _connect_expr(uv0_node, "", u_mask, "")

            v_mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1360, -180)
            v_mask.set_editor_property("r", False)
            v_mask.set_editor_property("g", True)
            v_mask.set_editor_property("b", False)
            v_mask.set_editor_property("a", False)
            _connect_expr(uv0_node, "", v_mask, "")

            p_uv_uu = _scalar_param("UV_UU", at.get("UV_UU", 1.0), -1360, -560)
            p_uv_uv = _scalar_param("UV_UV", at.get("UV_UV", 0.0), -1360, -440)
            p_uv_vu = _scalar_param("UV_VU", at.get("UV_VU", 0.0), -1360, -60)
            p_uv_vv = _scalar_param("UV_VV", at.get("UV_VV", 1.0), -1360, 40)

            mul_u_uu = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1180, -440)
            _connect_expr(u_mask, "", mul_u_uu, "A")
            _connect_expr(p_uv_uu, "", mul_u_uu, "B")
            mul_v_uv = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1180, -320)
            _connect_expr(v_mask, "", mul_v_uv, "A")
            _connect_expr(p_uv_uv, "", mul_v_uv, "B")
            add_u_out = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -1020, -380)
            _connect_expr(mul_u_uu, "", add_u_out, "A")
            _connect_expr(mul_v_uv, "", add_u_out, "B")

            mul_u_vu = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1180, -160)
            _connect_expr(u_mask, "", mul_u_vu, "A")
            _connect_expr(p_uv_vu, "", mul_u_vu, "B")
            mul_v_vv = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1180, -40)
            _connect_expr(v_mask, "", mul_v_vv, "A")
            _connect_expr(p_uv_vv, "", mul_v_vv, "B")
            add_v_out = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -1020, -100)
            _connect_expr(mul_u_vu, "", add_v_out, "A")
            _connect_expr(mul_v_vv, "", add_v_out, "B")

            uv_xform = mel.create_material_expression(mat, unreal.MaterialExpressionAppendVector, -880, -240)
            _connect_expr(add_u_out, "", uv_xform, "A")
            _connect_expr(add_v_out, "", uv_xform, "B")

            param_tex = bool(mat_spec.get("parameterize_textures", False))
            tex_expr_cls = (
                unreal.MaterialExpressionTextureSampleParameter2D
                if param_tex
                else unreal.MaterialExpressionTextureSample
            )

            bc_node = mel.create_material_expression(mat, tex_expr_cls, -720, -340)
            bc_node.set_editor_property("texture", bc_tex)
            bc_node.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            if param_tex:
                bc_node.set_editor_property("parameter_name", "BaseColorTex")
                bc_node.set_editor_property("group", "BasePBR")
            _connect_expr(uv_xform, "", bc_node, "UVs")

            nx_node = mel.create_material_expression(mat, tex_expr_cls, -720, -20)
            nx_node.set_editor_property("texture", nx_tex)
            nx_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            nx_node.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            if param_tex:
                nx_node.set_editor_property("parameter_name", "NormalTex")
                nx_node.set_editor_property("group", "BasePBR")
            _connect_expr(uv_xform, "", nx_node, "UVs")

            orm_node = mel.create_material_expression(mat, tex_expr_cls, -720, 300)
            orm_node.set_editor_property("texture", orm_tex)
            orm_node.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            orm_node.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            if param_tex:
                orm_node.set_editor_property("parameter_name", "ORMTex")
                orm_node.set_editor_property("group", "BasePBR")
            _connect_expr(uv_xform, "", orm_node, "UVs")

            # 3D-safe world-space diagonal UV projection for multi-scale seamless macro variation
            wp_node = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1480, 560)
            mask_xy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1280, 520)
            mask_xy.set_editor_property("r", True)
            mask_xy.set_editor_property("g", True)
            mask_xy.set_editor_property("b", False)
            mask_xy.set_editor_property("a", False)
            _connect_expr(wp_node, "", mask_xy, "")

            mask_z = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1280, 660)
            mask_z.set_editor_property("r", False)
            mask_z.set_editor_property("g", False)
            mask_z.set_editor_property("b", True)
            mask_z.set_editor_property("a", False)
            _connect_expr(wp_node, "", mask_z, "")

            z_proj_const = mel.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -1280, 780)
            z_proj_const.set_editor_property("r", 0.618)
            z_proj_const.set_editor_property("g", 0.382)
            z_proj_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1100, 680)
            _connect_expr(mask_z, "", z_proj_mul, "A")
            _connect_expr(z_proj_const, "", z_proj_mul, "B")

            macro_uv = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -940, 580)
            _connect_expr(mask_xy, "", macro_uv, "A")
            _connect_expr(z_proj_mul, "", macro_uv, "B")

            p_scale_a = _scalar_param("MacroScaleA", at.get("MacroScaleA", 0.00095), -940, 440)
            uv_a = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -780, 520)
            _connect_expr(macro_uv, "", uv_a, "A")
            _connect_expr(p_scale_a, "", uv_a, "B")

            p_scale_b = _scalar_param("MacroScaleB", at.get("MacroScaleB", 0.0024), -940, 760)
            uv_b_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -780, 720)
            _connect_expr(macro_uv, "", uv_b_mul, "A")
            _connect_expr(p_scale_b, "", uv_b_mul, "B")
            uv_b_off = mel.create_material_expression(mat, unreal.MaterialExpressionConstant2Vector, -780, 860)
            uv_b_off.set_editor_property("r", 0.37)
            uv_b_off.set_editor_property("g", 0.71)
            uv_b = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -620, 740)
            _connect_expr(uv_b_mul, "", uv_b, "A")
            _connect_expr(uv_b_off, "", uv_b, "B")

            macro_a = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 520)
            macro_a.set_editor_property("texture", macro_tex)
            macro_a.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            macro_a.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(uv_a, "", macro_a, "UVs")

            macro_b = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -440, 760)
            macro_b.set_editor_property("texture", macro_tex)
            macro_b.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
            macro_b.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(uv_b, "", macro_b, "UVs")

            one_const = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -260, 420)
            one_const.set_editor_property("r", 1.0)

            # Macro Albedo modulation: BC * (1 + ((MacroA.R + MacroB.G) - 1) * MacroColorStrength)
            c_sum = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -220, 520)
            _connect_expr(macro_a, "R", c_sum, "A")
            _connect_expr(macro_b, "G", c_sum, "B")
            c_sig = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -80, 520)
            _connect_expr(c_sum, "", c_sig, "A")
            _connect_expr(one_const, "", c_sig, "B")
            p_c_str = _scalar_param("MacroColorStrength", at.get("MacroColorStrength", 0.10), -80, 380)
            c_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 80, 460)
            _connect_expr(c_sig, "", c_scaled, "A")
            _connect_expr(p_c_str, "", c_scaled, "B")
            bc_mul = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 220, 420)
            _connect_expr(one_const, "", bc_mul, "A")
            _connect_expr(c_scaled, "", bc_mul, "B")
            bc_out = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 380, -240)
            _connect_expr(bc_node, "RGB", bc_out, "A")
            _connect_expr(bc_mul, "", bc_out, "B")

            # Macro Roughness + clamp + PixelDepth distance stabilization
            r_sum = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -220, 740)
            _connect_expr(macro_a, "G", r_sum, "A")
            _connect_expr(macro_b, "B", r_sum, "B")
            r_sig = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -80, 740)
            _connect_expr(r_sum, "", r_sig, "A")
            _connect_expr(one_const, "", r_sig, "B")
            p_r_str = _scalar_param("MacroRoughnessStrength", at.get("MacroRoughnessStrength", 0.12), -80, 620)
            r_scaled = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 80, 680)
            _connect_expr(r_sig, "", r_scaled, "A")
            _connect_expr(p_r_str, "", r_scaled, "B")
            r_raw = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, 220, 640)
            _connect_expr(orm_node, "G", r_raw, "A")
            _connect_expr(r_scaled, "", r_raw, "B")

            p_r_min = _scalar_param("RoughnessMin", at.get("RoughnessMin", 0.42), 220, 760)
            p_r_max = _scalar_param("RoughnessMax", at.get("RoughnessMax", 0.92), 220, 860)
            r_clamp = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 380, 680)
            _connect_expr(r_raw, "", r_clamp, "")
            _connect_expr(p_r_min, "", r_clamp, "Min")
            _connect_expr(p_r_max, "", r_clamp, "Max")

            # PixelDepth distance mask
            px_depth = mel.create_material_expression(mat, unreal.MaterialExpressionPixelDepth, -220, 960)
            p_d_start = _scalar_param("DistanceBlendStart", at.get("DistanceBlendStart", 2500.0), -220, 1060)
            p_d_range = _scalar_param("DistanceBlendRange", at.get("DistanceBlendRange", 5500.0), -220, 1160)
            d_sub = mel.create_material_expression(mat, unreal.MaterialExpressionSubtract, -40, 1000)
            _connect_expr(px_depth, "", d_sub, "A")
            _connect_expr(p_d_start, "", d_sub, "B")
            d_div = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, 120, 1020)
            _connect_expr(d_sub, "", d_div, "A")
            _connect_expr(p_d_range, "", d_div, "B")
            dist_alpha = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, 280, 1020)
            _connect_expr(d_div, "", dist_alpha, "")

            p_far_r = _scalar_param("FarRoughness", at.get("FarRoughness", 0.78), 380, 820)
            p_dr_blend = _scalar_param("DistanceRoughnessBlend", at.get("DistanceRoughnessBlend", 0.35), 380, 940)
            r_dist_w = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 540, 940)
            _connect_expr(dist_alpha, "", r_dist_w, "A")
            _connect_expr(p_dr_blend, "", r_dist_w, "B")
            r_out = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 700, 740)
            _connect_expr(r_clamp, "", r_out, "A")
            _connect_expr(p_far_r, "", r_out, "B")
            _connect_expr(r_dist_w, "", r_out, "Alpha")

            # Distance normal calming toward flat tangent normal (0, 0, 1)
            flat_n = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, 380, 120)
            flat_n.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
            p_dn_fade = _scalar_param("DistanceNormalFade", at.get("DistanceNormalFade", 0.25), 380, 240)
            n_dist_w = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 540, 220)
            _connect_expr(dist_alpha, "", n_dist_w, "A")
            _connect_expr(p_dn_fade, "", n_dist_w, "B")
            n_out = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 700, 40)
            _connect_expr(nx_node, "RGB", n_out, "A")
            _connect_expr(flat_n, "", n_out, "B")
            _connect_expr(n_dist_w, "", n_out, "Alpha")

            # Customizer support (zero StaticSwitch permutations -> shared opaque ShaderMapHash):
            # Reads PerInstanceCustomData on ISM/HISM with CustomPrimitiveData fallback for non-ISM meshes.
            def _read_custom_float(data_index: int, param_name: str, default_val: float, x: int, y: int) -> Any:
                sp = _scalar_param(param_name, default_val, x - 380, y + 40, group="Customization")
                sp.set_editor_property("use_custom_primitive_data", True)
                sp.set_editor_property("primitive_data_index", int(data_index))
                picd = mel.create_material_expression(
                    mat, unreal.MaterialExpressionPerInstanceCustomData, x - 180, y
                )
                picd.set_editor_property("data_index", int(data_index))
                picd.set_editor_property("const_default_value", float(default_val))
                _connect_expr(sp, "", picd, "DefaultValue")
                vi = mel.create_material_expression(
                    mat, unreal.MaterialExpressionVertexInterpolator, x, y - 40
                )
                _connect_expr(picd, "", vi, "")
                ssw = mel.create_material_expression(
                    mat, unreal.MaterialExpressionShaderStageSwitch, x + 160, y
                )
                _connect_expr(vi, "", ssw, "PixelShader")
                _connect_expr(picd, "", ssw, "VertexShader")
                nanite_rep = mel.create_material_expression(
                    mat, unreal.MaterialExpressionNaniteReplace, x + 320, y
                )
                _connect_expr(ssw, "", nanite_rep, "Default")
                _connect_expr(picd, "", nanite_rep, "Nanite")
                return nanite_rep

            cust = mat_spec.get("customization", {})
            p_r = _read_custom_float(0, "FF_PrimaryR", 0.0, -900, 1280)
            p_g = _read_custom_float(1, "FF_PrimaryG", 0.0, -900, 1420)
            p_b = _read_custom_float(2, "FF_PrimaryB", 0.0, -900, 1560)
            p_rg = _bin_op(unreal.MaterialExpressionAppendVector, p_r, "", p_g, "", -400, 1340)
            primary_rgb = _bin_op(unreal.MaterialExpressionAppendVector, p_rg, "", p_b, "", -240, 1420)

            s_r = _read_custom_float(3, "FF_SecondaryR", 0.0, -900, 1740)
            s_g = _read_custom_float(4, "FF_SecondaryG", 0.0, -900, 1880)
            s_b = _read_custom_float(5, "FF_SecondaryB", 0.0, -900, 2020)
            s_rg = _bin_op(unreal.MaterialExpressionAppendVector, s_r, "", s_g, "", -400, 1800)
            secondary_rgb = _bin_op(unreal.MaterialExpressionAppendVector, s_rg, "", s_b, "", -240, 1880)

            cdi_metal = _read_custom_float(9, "FF_PaintMetallic", 0.0, -900, 2200)
            cdi_rough = _read_custom_float(10, "FF_PaintRoughness", 1.0, -900, 2340)

            # Pure in-shader stock-default detection from indices 0..5, 9, 10 (no index-19 overwrite
            # -> zero collision with AFGBuildableRailroadTrack::mSplineInstanceStartDataIndex = 15).
            stock_pairs = (
                ((0.952941, 0.301961, 0.066667), (0.113725, 0.133333, 0.262745)),  # Slot 0 / 27
                ((0.109804, 0.109804, 0.109804), (0.952941, 0.301961, 0.066667)),  # Slot 16 Foundation
                ((0.109804, 0.109804, 0.109804), (0.188235, 0.188235, 0.188235)),  # Slot 16 legacy
                ((0.109804, 0.109804, 0.109804), (0.109804, 0.109804, 0.109804)),  # Slot 16 Foundation (Satisfactory 1.2)
                ((0.952941, 0.301961, 0.066667), (0.952941, 0.301961, 0.066667)),  # Slot 17 Pipeline (Satisfactory 1.2)
                ((0.952941, 0.301961, 0.066667), (1.0, 0.0, 0.929412)),            # Slot 17 legacy
                ((1.0, 1.0, 1.0), (0.952941, 0.301961, 0.066667)),                 # Slot 18 Concrete
                ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),                                # Uninit / shader default
                ((1.0, 1.0, 1.0), (0.0, 0.0, 0.0)),                                # Resolved ctor default
            )
            min_stock_dist = None
            for idx_sp, (sp_pri, sp_sec) in enumerate(stock_pairs):
                sy = 2480 + idx_sp * 140
                cp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -900, sy)
                cp.set_editor_property("constant", unreal.LinearColor(sp_pri[0], sp_pri[1], sp_pri[2], 1.0))
                cs = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -900, sy + 70)
                cs.set_editor_property("constant", unreal.LinearColor(sp_sec[0], sp_sec[1], sp_sec[2], 1.0))
                dp = _bin_op(unreal.MaterialExpressionSubtract, primary_rgb, "", cp, "", -740, sy)
                ds = _bin_op(unreal.MaterialExpressionSubtract, secondary_rgb, "", cs, "", -740, sy + 70)
                dp2 = _bin_op(unreal.MaterialExpressionDotProduct, dp, "", dp, "", -600, sy)
                ds2 = _bin_op(unreal.MaterialExpressionDotProduct, ds, "", ds, "", -600, sy + 70)
                dsum = _bin_op(unreal.MaterialExpressionAdd, dp2, "", ds2, "", -460, sy + 30)
                min_stock_dist = dsum if min_stock_dist is None else _bin_op(
                    unreal.MaterialExpressionMin, min_stock_dist, "", dsum, "", -320, sy + 30
                )

            c_eps_col = _const_val(0.002, -320, 2480)
            c_col_gain = _const_val(1000.0, -180, 2560)
            col_margin = _bin_op(unreal.MaterialExpressionSubtract, c_eps_col, "", min_stock_dist, "", -180, 2480)
            is_color_stock = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionMultiply, col_margin, "", c_col_gain, "", -40, 2480),
                "",
                100,
                2480,
            )

            fin_m_abs = _un_op(unreal.MaterialExpressionAbs, cdi_metal, "", -460, 2320)
            fin_r_sub = _bin_op(unreal.MaterialExpressionSubtract, cdi_rough, "", one_const, "", -460, 2400)
            fin_r_abs = _un_op(unreal.MaterialExpressionAbs, fin_r_sub, "", -320, 2400)
            fin_diff = _bin_op(unreal.MaterialExpressionAdd, fin_m_abs, "", fin_r_abs, "", -180, 2360)
            fin_margin = _bin_op(
                unreal.MaterialExpressionSubtract,
                _const_val(0.02, -180, 2280),
                "",
                fin_diff,
                "",
                -40,
                2340,
            )
            is_finish_default = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(
                    unreal.MaterialExpressionMultiply,
                    fin_margin,
                    "",
                    _const_val(200.0, -40, 2260),
                    "",
                    100,
                    2340,
                ),
                "",
                240,
                2340,
            )

            is_untouched = _bin_op(unreal.MaterialExpressionMultiply, is_color_stock, "", is_finish_default, "", 380, 2400)
            paint_active = _un_op(unreal.MaterialExpressionOneMinus, is_untouched, "", 520, 2400)

            p_channel = _scalar_param("PaintChannel", float(cust.get("PaintChannel", 0.0)), -400, 1140, "Customization")
            p_tint = _scalar_param("PaintTintStrength", float(cust.get("PaintTintStrength", 0.0)), 140, 1140, "Customization")
            p_luma = _scalar_param("PaintNeutralLuma", float(cust.get("PaintNeutralLuma", 0.35)), -240, 1140, "Customization")
            p_finish = _scalar_param("PaintFinishInfluence", float(cust.get("PaintFinishInfluence", 0.0)), 140, 2140, "Customization")

            pri_diff = _bin_op(unreal.MaterialExpressionSubtract, p_channel, "", one_const, "", -220, 1220)
            pri_abs = _un_op(unreal.MaterialExpressionAbs, pri_diff, "", -80, 1220)
            primary_mask = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionSubtract, one_const, "", pri_abs, "", 60, 1220),
                "",
                200,
                1220,
            )

            sec_diff = _bin_op(
                unreal.MaterialExpressionSubtract, p_channel, "", _const_val(2.0, -400, 1280), "", -220, 1620
            )
            sec_abs = _un_op(unreal.MaterialExpressionAbs, sec_diff, "", -80, 1620)
            secondary_mask = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionSubtract, one_const, "", sec_abs, "", 60, 1620),
                "",
                200,
                1620,
            )

            channel_active = _un_op(
                unreal.MaterialExpressionSaturate,
                _bin_op(unreal.MaterialExpressionAdd, primary_mask, "", secondary_mask, "", 340, 1420),
                "",
                480,
                1420,
            )
            swatch_pri = _bin_op(unreal.MaterialExpressionMultiply, primary_rgb, "", primary_mask, "", 340, 1280)
            swatch_sec = _bin_op(unreal.MaterialExpressionMultiply, secondary_rgb, "", secondary_mask, "", 340, 1740)
            swatch_rgb = _bin_op(unreal.MaterialExpressionAdd, swatch_pri, "", swatch_sec, "", 500, 1560)

            luma_weights = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, 340, -140)
            luma_weights.set_editor_property("constant", unreal.LinearColor(0.299, 0.587, 0.114, 1.0))
            bc_luma = _bin_op(unreal.MaterialExpressionDotProduct, bc_out, "", luma_weights, "", 520, -160)
            safe_luma_ref = _bin_op(
                unreal.MaterialExpressionMax, p_luma, "", _const_val(0.08, -80, 1140), "", 520, -20
            )
            detail_raw = _bin_op(unreal.MaterialExpressionDivide, bc_luma, "", safe_luma_ref, "", 680, -100)
            detail_factor = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 820, -100)
            _connect_expr(detail_raw, "", detail_factor, "")
            _connect_expr(_const_val(0.30, 680, 10), "", detail_factor, "Min")
            _connect_expr(_const_val(1.60, 680, 90), "", detail_factor, "Max")

            painted_bc = _bin_op(unreal.MaterialExpressionMultiply, swatch_rgb, "", detail_factor, "", 820, 420)
            paint_gate = _bin_op(unreal.MaterialExpressionMultiply, paint_active, "", channel_active, "", 640, 1500)
            paint_alpha = _bin_op(unreal.MaterialExpressionMultiply, paint_gate, "", p_tint, "", 820, 1280)
            final_bc = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 1020, -140)
            _connect_expr(bc_out, "", final_bc, "A")
            _connect_expr(painted_bc, "", final_bc, "B")
            _connect_expr(paint_alpha, "", final_bc, "Alpha")

            finish_alpha = _bin_op(unreal.MaterialExpressionMultiply, paint_gate, "", p_finish, "", 820, 2080)
            metal_mask = _un_op(unreal.MaterialExpressionSaturate, cdi_metal, "", -400, 2200)

            rough_mul = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 860, 740)
            _connect_expr(_bin_op(unreal.MaterialExpressionMultiply, r_out, "", cdi_rough, "", 720, 860), "", rough_mul, "")
            _connect_expr(_const_val(0.12, 720, 980), "", rough_mul, "Min")
            _connect_expr(_const_val(0.98, 720, 1060), "", rough_mul, "Max")

            orm_g_var = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 540, 2260)
            _connect_expr(_const_val(0.85, 360, 2200), "", orm_g_var, "A")
            _connect_expr(_const_val(1.15, 360, 2300), "", orm_g_var, "B")
            _connect_expr(orm_node, "G", orm_g_var, "Alpha")

            rough_metal_target = mel.create_material_expression(mat, unreal.MaterialExpressionClamp, 860, 2260)
            _connect_expr(
                _bin_op(unreal.MaterialExpressionMultiply, cdi_rough, "", orm_g_var, "", 700, 2260),
                "",
                rough_metal_target,
                "",
            )
            _connect_expr(_const_val(0.14, 700, 2380), "", rough_metal_target, "Min")
            _connect_expr(_const_val(0.95, 700, 2460), "", rough_metal_target, "Max")

            rough_target = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 1020, 1980)
            _connect_expr(rough_mul, "", rough_target, "A")
            _connect_expr(rough_metal_target, "", rough_target, "B")
            _connect_expr(metal_mask, "", rough_target, "Alpha")

            final_rough = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 1180, 1100)
            _connect_expr(r_out, "", final_rough, "A")
            _connect_expr(rough_target, "", final_rough, "B")
            _connect_expr(finish_alpha, "", final_rough, "Alpha")

            final_metal = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 1180, 1800)
            _connect_expr(orm_node, "B", final_metal, "A")
            _connect_expr(metal_mask, "", final_metal, "B")
            _connect_expr(finish_alpha, "", final_metal, "Alpha")

            # Native 4-orientation foundation stencil patterns (Option 4B):
            # Gated by scalar EnablePatterns (1.0 on foundations, 0.0 elsewhere) with zero StaticSwitch permutations.
            raw_pattern_id = _read_custom_float(7, "FF_PatternID", 0.0, -900, 2660)
            p_enable_patterns = _scalar_param(
                "EnablePatterns", float(cust.get("EnablePatterns", 0.0)), 140, 2620, "Customization"
            )
            p_default_stencil_col = _vector_param(
                "DefaultStencilColor",
                list(cust.get("DefaultStencilColor", [0.86, 0.81, 0.70])),
                140,
                2760,
                "Customization",
            )

            hp_add = _bin_op(
                unreal.MaterialExpressionAdd,
                raw_pattern_id,
                "",
                _const_val(0.5, -520, 2720),
                "",
                -400,
                2660,
            )
            hp_floor = _un_op(unreal.MaterialExpressionFloor, hp_add, "", -260, 2660)
            has_pattern = _un_op(unreal.MaterialExpressionSaturate, hp_floor, "", -120, 2660)

            # Float32 safety epsilon (-0.88 instead of -0.90) prevents PatternID=9,rot=0 underflow while encoding rot in {0.02..0.32}.
            cur_sub = _bin_op(
                unreal.MaterialExpressionSubtract,
                raw_pattern_id,
                "",
                _const_val(0.88, -520, 2860),
                "",
                -400,
                2820,
            )
            cur_id = _bin_op(
                unreal.MaterialExpressionMax,
                cur_sub,
                "",
                _const_val(0.0, -400, 2920),
                "",
                -260,
                2820,
            )
            tile_idx = _un_op(unreal.MaterialExpressionFloor, cur_id, "", -120, 2820)
            tile_col = _bin_op(
                unreal.MaterialExpressionFmod,
                tile_idx,
                "",
                _const_val(8.0, -120, 2940),
                "",
                20,
                2820,
            )
            tile_row_scaled = _bin_op(
                unreal.MaterialExpressionMultiply,
                tile_idx,
                "",
                _const_val(0.125, -120, 3040),
                "",
                20,
                2980,
            )
            tile_row = _un_op(unreal.MaterialExpressionFloor, tile_row_scaled, "", 160, 2980)
            tile_col_row = _bin_op(unreal.MaterialExpressionAppendVector, tile_col, "", tile_row, "", 300, 2900)
            c_inv8 = _const_val(0.125, 300, 3040)
            uv_offset = _bin_op(unreal.MaterialExpressionMultiply, tile_col_row, "", c_inv8, "", 440, 2920)

            rot_frac = _un_op(unreal.MaterialExpressionFrac, cur_id, "", -120, 3140)
            rot_scaled = _bin_op(
                unreal.MaterialExpressionMultiply,
                rot_frac,
                "",
                _const_val(10.0, -120, 3240),
                "",
                20,
                3160,
            )
            rot_idx = _un_op(unreal.MaterialExpressionFloor, rot_scaled, "", 160, 3160)
            rot_angle = _bin_op(
                unreal.MaterialExpressionMultiply,
                rot_idx,
                "",
                _const_val(0.25, 160, 3260),
                "",
                300,
                3160,
            )
            sin_a = _un_op(unreal.MaterialExpressionSine, rot_angle, "", 440, 3120)
            sin_a.set_editor_property("period", 1.0)
            cos_a = _un_op(unreal.MaterialExpressionCosine, rot_angle, "", 440, 3240)
            cos_a.set_editor_property("period", 1.0)

            uv1 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -260, 3400)
            uv1.set_editor_property("coordinate_index", 1)
            uv1_u = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -80, 3360)
            uv1_u.set_editor_property("r", True)
            uv1_u.set_editor_property("g", False)
            uv1_u.set_editor_property("b", False)
            uv1_u.set_editor_property("a", False)
            _connect_expr(uv1, "", uv1_u, "")
            uv1_v = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -80, 3460)
            uv1_v.set_editor_property("r", False)
            uv1_v.set_editor_property("g", True)
            uv1_v.set_editor_property("b", False)
            uv1_v.set_editor_property("a", False)
            _connect_expr(uv1, "", uv1_v, "")

            c_half = _const_val(0.5, -80, 3560)
            du = _bin_op(unreal.MaterialExpressionSubtract, uv1_u, "", c_half, "", 100, 3360)
            dv = _bin_op(unreal.MaterialExpressionSubtract, uv1_v, "", c_half, "", 100, 3480)
            du_cos = _bin_op(unreal.MaterialExpressionMultiply, du, "", cos_a, "", 580, 3280)
            dv_sin = _bin_op(unreal.MaterialExpressionMultiply, dv, "", sin_a, "", 580, 3380)
            du_rot = _bin_op(unreal.MaterialExpressionSubtract, du_cos, "", dv_sin, "", 720, 3320)
            du_sin = _bin_op(unreal.MaterialExpressionMultiply, du, "", sin_a, "", 580, 3480)
            dv_cos = _bin_op(unreal.MaterialExpressionMultiply, dv, "", cos_a, "", 580, 3580)
            dv_rot = _bin_op(unreal.MaterialExpressionAdd, du_sin, "", dv_cos, "", 720, 3520)

            d_vec = _bin_op(unreal.MaterialExpressionAppendVector, du_rot, "", dv_rot, "", 860, 3420)
            d_inset = _bin_op(
                unreal.MaterialExpressionMultiply,
                d_vec,
                "",
                _const_val(0.90, 720, 3660),
                "",
                1000,
                3420,
            )
            tile_uv = _bin_op(unreal.MaterialExpressionAdd, d_inset, "", c_half, "", 1140, 3420)
            tile_uv_scaled = _bin_op(unreal.MaterialExpressionMultiply, tile_uv, "", c_inv8, "", 1280, 3360)
            atlas_uv = _bin_op(unreal.MaterialExpressionAdd, tile_uv_scaled, "", uv_offset, "", 1420, 3160)

            stencil_sample = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, 1580, 3160)
            stencil_sample.set_editor_property("texture", stencil_atlas_tex)
            stencil_sample.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_ALPHA)
            stencil_sample.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
            _connect_expr(atlas_uv, "", stencil_sample, "UVs")

            st_sub = _bin_op(unreal.MaterialExpressionSubtract, stencil_sample, "R", c_half, "", 1760, 3160)
            st_mul = _bin_op(
                unreal.MaterialExpressionMultiply,
                st_sub,
                "",
                _const_val(2.0, 1760, 3260),
                "",
                1900,
                3160,
            )
            smooth_stencil = _un_op(unreal.MaterialExpressionSaturate, st_mul, "", 2040, 3160)

            vn_ws = mel.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, 860, 2760)
            vn_z = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, 1020, 2760)
            vn_z.set_editor_property("r", False)
            vn_z.set_editor_property("g", False)
            vn_z.set_editor_property("b", True)
            vn_z.set_editor_property("a", False)
            _connect_expr(vn_ws, "", vn_z, "")
            vn_sub = _bin_op(
                unreal.MaterialExpressionSubtract,
                vn_z,
                "",
                _const_val(0.01, 1020, 2860),
                "",
                1180,
                2760,
            )
            up_mask = _un_op(
                unreal.MaterialExpressionSaturate,
                _un_op(unreal.MaterialExpressionCeil, vn_sub, "", 1320, 2760),
                "",
                1460,
                2760,
            )
            vc_node = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, 860, 2940)
            vc_r = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, 1020, 2940)
            vc_r.set_editor_property("r", True)
            vc_r.set_editor_property("g", False)
            vc_r.set_editor_property("b", False)
            vc_r.set_editor_property("a", False)
            _connect_expr(vc_node, "", vc_r, "")

            top_raw = _bin_op(unreal.MaterialExpressionMultiply, up_mask, "", vc_r, "", 1600, 2840)
            top_vi = mel.create_material_expression(mat, unreal.MaterialExpressionVertexInterpolator, 1760, 2820)
            _connect_expr(top_raw, "", top_vi, "")
            top_mask = mel.create_material_expression(mat, unreal.MaterialExpressionNaniteReplace, 1920, 2840)
            _connect_expr(top_vi, "", top_mask, "Default")
            _connect_expr(top_raw, "", top_mask, "Nanite")

            st_m1 = _bin_op(unreal.MaterialExpressionMultiply, smooth_stencil, "", top_mask, "", 2180, 2980)
            st_m2 = _bin_op(unreal.MaterialExpressionMultiply, has_pattern, "", p_enable_patterns, "", 2180, 2660)
            stencil_mask = _bin_op(unreal.MaterialExpressionMultiply, st_m1, "", st_m2, "", 2340, 2840)

            stencil_color = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 1180, 2480)
            _connect_expr(p_default_stencil_col, "", stencil_color, "A")
            _connect_expr(secondary_rgb, "", stencil_color, "B")
            _connect_expr(paint_active, "", stencil_color, "Alpha")

            out_bc = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 2500, -140)
            _connect_expr(final_bc, "", out_bc, "A")
            _connect_expr(stencil_color, "", out_bc, "B")
            _connect_expr(stencil_mask, "", out_bc, "Alpha")

            stencil_rough = _bin_op(
                unreal.MaterialExpressionMultiply,
                final_rough,
                "",
                _const_val(0.72, 2340, 1280),
                "",
                2480,
                1220,
            )
            out_rough = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 2660, 1100)
            _connect_expr(final_rough, "", out_rough, "A")
            _connect_expr(stencil_rough, "", out_rough, "B")
            _connect_expr(stencil_mask, "", out_rough, "Alpha")

            out_metal = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 2660, 1800)
            _connect_expr(final_metal, "", out_metal, "A")
            _connect_expr(_const_val(0.0, 2480, 1920), "", out_metal, "B")
            _connect_expr(stencil_mask, "", out_metal, "Alpha")

            n_flat_alpha = _bin_op(
                unreal.MaterialExpressionMultiply,
                stencil_mask,
                "",
                _const_val(0.45, 2340, 220),
                "",
                2480,
                180,
            )
            out_normal = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, 2660, 40)
            _connect_expr(n_out, "", out_normal, "A")
            _connect_expr(flat_n, "", out_normal, "B")
            _connect_expr(n_flat_alpha, "", out_normal, "Alpha")

            _connect_prop(out_bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
            _connect_prop(out_normal, "", unreal.MaterialProperty.MP_NORMAL)
            _connect_prop(orm_node, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
            _connect_prop(out_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
            _connect_prop(out_metal, "", unreal.MaterialProperty.MP_METALLIC)
        else:
            bc_rgb = mat_spec.get("base_color_rgb", [0.08, 0.03, 0.01])
            bc_param = _vector_param("BaseColor", list(bc_rgb), -420, -200, "Emissive")
            rough_param = _scalar_param("Roughness", float(mat_spec.get("roughness", 0.65)), -420, 80, "Emissive")
            _connect_prop(bc_param, "", unreal.MaterialProperty.MP_BASE_COLOR)
            _connect_prop(rough_param, "", unreal.MaterialProperty.MP_ROUGHNESS)

        if mat_spec.get("emissive"):
            em_tex = import_texture(REPO_ROOT / mat_spec["emissive"], tex_folder, f"T_{mat_name}_Emissive", "srgb")
            em_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 600)
            em_node.set_editor_property("texture", em_tex)
            _connect_prop(em_node, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        elif mat_spec.get("emissive_color"):
            ec = mat_spec["emissive_color"]
            ec_param = _vector_param("EmissiveColor", list(ec), -420, 560, "Emissive")
            es_param = _scalar_param("EmissiveStrength", float(mat_spec.get("emissive_strength", 1.0)), -420, 740, "Emissive")
            mul_node = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -180, 620)
            _connect_expr(ec_param, "", mul_node, "A")
            _connect_expr(es_param, "", mul_node, "B")
            _connect_prop(mul_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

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
        mat.set_editor_property("used_with_skeletal_mesh", True)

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
        else:
            if hasattr(mel, "clear_all_material_instance_parameters"):
                mel.clear_all_material_instance_parameters(mic)
            else:
                mic.set_editor_property("scalar_parameter_values", [])
                mic.set_editor_property("vector_parameter_values", [])
                mic.set_editor_property("texture_parameter_values", [])
        mel.set_material_instance_parent(mic, parent_obj)

        for param_name, tex_spec in mi_spec.get("textures", {}).items():
            tex_kind = tex_spec.get("kind", "srgb")
            safe_param = param_name.replace(" ", "_")
            tex_obj = import_texture(
                REPO_ROOT / tex_spec["file"],
                tex_folder,
                f"T_{mi_name}_{safe_param}",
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
        actual_scalars = len(mic.get_editor_property("scalar_parameter_values"))
        expected_scalars = len(mi_spec.get("scalars", {}))
        if actual_scalars != expected_scalars:
            raise RuntimeError(
                f"Expected {expected_scalars} scalar override(s) on MaterialInstance '{mi_name}', got {actual_scalars}"
            )
        materials_by_name[mi_name] = mic
        unreal.log(f"[FantisFactory] Built UE MaterialInstance: {mic.get_path_name()}")

    standalone_textures = data.get("textures", [])
    total_textures = len(standalone_textures)
    for idx, tex_spec in enumerate(standalone_textures, start=1):
        import_texture(
            REPO_ROOT / tex_spec["file"],
            tex_spec["dest_folder"],
            tex_spec["name"],
            tex_spec.get("kind", "srgb"),
        )
        if idx % 24 == 0 or idx == total_textures:
            unreal.log(f"[FantisFactory] Imported {idx}/{total_textures} standalone textures")

    icons = data.get("icons", [])
    total_icons = len(icons)
    for idx, icon_spec in enumerate(icons, start=1):
        import_texture(
            REPO_ROOT / icon_spec["file"],
            icon_spec["dest_folder"],
            icon_spec["name"],
            icon_spec.get("kind", "icon"),
        )
        if idx % 200 == 0 or idx == total_icons:
            unreal.log(f"[FantisFactory] Imported {idx}/{total_icons} icons")

    icon_lib_spec = data.get("icon_library")
    if isinstance(icon_lib_spec, dict):
        lib_manifest_path = str(REPO_ROOT / icon_lib_spec["manifest"])
        target_lib_asset = str(icon_lib_spec["asset_path"])
        ok = unreal.FantisIconLibraryEditorHelper.build_or_update_icon_library_from_json(
            lib_manifest_path,
            target_lib_asset,
        )
        if not ok:
            raise RuntimeError(
                f"FantisIconLibraryEditorHelper.build_or_update_icon_library_from_json failed for {target_lib_asset}"
            )

    for mesh_spec in data.get("meshes", []):
        import_lods = bool(mesh_spec.get("import_lods", False))
        lod_screen_sizes = mesh_spec.get("lod_screen_sizes")
        target_asset_path = f"{mesh_spec['dest_folder']}/{mesh_spec['name']}"
        slot_map = mesh_spec.get("materials", {})

        clean_reimport = import_lods
        if not clean_reimport and unreal.EditorAssetLibrary.does_asset_exist(target_asset_path):
            existing_mesh = unreal.EditorAssetLibrary.load_asset(target_asset_path)
            if isinstance(existing_mesh, unreal.StaticMesh):
                # Check if any /FantisFactory Blueprint hard-references this mesh; if not (all C++-loaded meshes),
                # always clean-reimport so UE5 never preserves a stale OriginalSectionInfoMap on LOD1..N!
                ar = unreal.AssetRegistryHelpers.get_asset_registry()
                refs = ar.get_referencers(target_asset_path, unreal.AssetRegistryDependencyOptions()) or []
                bp_refs = [str(r) for r in refs if str(r).startswith("/FantisFactory")]
                if not bp_refs:
                    clean_reimport = True
                elif slot_map:
                    existing_slots = {str(s.material_slot_name) for s in existing_mesh.get_editor_property("static_materials")}
                    if any(s not in slot_map for s in existing_slots):
                        unreal.log(
                            f"[FantisFactory] Clean-reimporting {mesh_spec['name']}: slot list changed "
                            f"({sorted(existing_slots)} -> {sorted(slot_map.keys())})"
                        )
                        clean_reimport = True

        # Clean-reimport custom FBX LodGroup or changed-slot meshes so stale UE slots/LODs never persist
        if clean_reimport and unreal.EditorAssetLibrary.does_asset_exist(target_asset_path):
            unreal.EditorAssetLibrary.delete_asset(target_asset_path)

        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)

        if isinstance(lod_screen_sizes, list) and len(lod_screen_sizes) > 0:
            options.set_editor_property("auto_compute_lod_distances", False)
            for lod_i, ss_val in enumerate(lod_screen_sizes[:8]):
                options.set_editor_property(f"lod_distance{lod_i}", float(ss_val))
        else:
            options.set_editor_property("auto_compute_lod_distances", True)

        sm_data = options.get_editor_property("static_mesh_import_data")
        if import_lods:
            sm_data.set_editor_property("import_mesh_lods", True)
            sm_data.set_editor_property("static_mesh_lod_group", "None")
        else:
            sm_data.set_editor_property("import_mesh_lods", False)
            sm_data.set_editor_property("static_mesh_lod_group", mesh_spec.get("lod_group", "LargeProp"))
        sm_data.set_editor_property("combine_meshes", True)
        sm_data.set_editor_property("auto_generate_collision", bool(mesh_spec.get("auto_generate_collision", False)))
        sm_data.set_editor_property("one_convex_hull_per_ucx", True)
        sm_data.set_editor_property("generate_lightmap_u_vs", False)
        sm_data.set_editor_property("convert_scene_unit", False)
        sm_data.set_editor_property("import_uniform_scale", float(mesh_spec.get("scale", 1.0)))
        sm_data.set_editor_property("remove_degenerates", True)
        if bool(mesh_spec.get("import_vertex_colors", False)):
            sm_data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)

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
        mesh = unreal.EditorAssetLibrary.load_asset(target_asset_path)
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
            if mat_obj is None and not target_mat_name.startswith("/"):
                mat_obj = unreal.load_asset(f"/FantisFactory/Materials/{target_mat_name}")
            if mat_obj is None:
                raise RuntimeError(f"Unmatched material slot '{slot_name}' on {mesh_spec['name']}")
            mesh.set_material(idx, mat_obj)

        mesh.set_editor_property("light_map_coordinate_index", 1)
        mesh.set_editor_property("light_map_resolution", int(mesh_spec.get("lightmap_res", 128)))

        # Always rebuild auto-generated LOD1..N fresh from LOD0 on re-import so UE5 never preserves
        # stale LOD1..N SectionInfoMap material slot indices when Blender slot order changes!
        if not import_lods:
            sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            target_lod_group = str(mesh_spec.get("lod_group", "LargeProp"))
            if sm_sub is not None:
                if target_lod_group != "None":
                    sm_sub.set_lod_group(mesh, "None", rebuild_immediately=False)
                    sm_sub.remove_lods(mesh)
                    sm_sub.set_lod_group(mesh, target_lod_group, rebuild_immediately=True)
                else:
                    s0_slots = [sm_sub.get_lod_material_slot(mesh, 0, s) for s in range(mesh.get_num_sections(0))]
                    for lod_i in range(1, mesh.get_num_lods()):
                        if mesh.get_num_sections(lod_i) == len(s0_slots):
                            for sec_i, slot_i in enumerate(s0_slots):
                                if sm_sub.get_lod_material_slot(mesh, lod_i, sec_i) != slot_i:
                                    sm_sub.set_lod_material_slot(mesh, slot_i, lod_i, sec_i)
            elif target_lod_group != "None":
                try:
                    mesh.set_editor_property("lod_group", target_lod_group)
                except Exception:
                    pass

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
        allow_planar = bool(mesh_spec.get("allow_planar", False))
        nonzero_axes = sum(1 for d in (size.x, size.y, size.z) if d > 0.0)
        if (allow_planar and nonzero_axes < 2) or (not allow_planar and nonzero_axes < 3):
            raise RuntimeError(f"Degenerate bounding box on {mesh_spec['name']}: {size}")

        b_ext = mesh_spec.get("bounds_extension")
        if isinstance(b_ext, list) and len(b_ext) == 3:
            ext_vec = unreal.Vector(float(b_ext[0]), float(b_ext[1]), float(b_ext[2]))
            mesh.set_editor_property("positive_bounds_extension", ext_vec)
            mesh.set_editor_property("negative_bounds_extension", ext_vec)

        num_lods = mesh.get_num_lods()
        lod_tris = [mesh.get_num_triangles(i) for i in range(num_lods)]
        auto_ss = mesh.is_lod_screen_size_auto_computed()
        if import_lods and isinstance(lod_screen_sizes, list) and len(lod_screen_sizes) > 0:
            if num_lods != len(lod_screen_sizes):
                raise RuntimeError(
                    f"Expected {len(lod_screen_sizes)} custom FBX LODs on {mesh_spec['name']}, got {num_lods} (tris={lod_tris})"
                )
            if auto_ss:
                raise RuntimeError(
                    f"Expected manual LOD screen sizes (AutoSS=False) on {mesh_spec['name']}, got AutoSS=True"
                )

        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        unreal.log(
            f"[FantisFactory] Imported StaticMesh {mesh_spec['name']}: "
            f"Size=({size.x:.1f}, {size.y:.1f}, {size.z:.1f}) cm, LODs={num_lods}, AutoSS={auto_ss}, Tris={lod_tris}, Sockets={socket_count}"
        )

    for sk_spec in data.get("skeletal_meshes", []):
        target_asset_path = f"{sk_spec['dest_folder']}/{sk_spec['name']}"
        for suffix in ("", "_Anim", "_PhysicsAsset", "_Skeleton"):
            ap = f"{target_asset_path}{suffix}"
            if unreal.EditorAssetLibrary.does_asset_exist(ap):
                unreal.EditorAssetLibrary.delete_asset(ap)
        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("import_animations", bool(sk_spec.get("import_animations", True)))
        options.set_editor_property("create_physics_asset", bool(sk_spec.get("create_physics_asset", True)))
        skel_path = sk_spec.get("skeleton")
        if skel_path:
            skel_asset = unreal.EditorAssetLibrary.load_asset(skel_path)
            if skel_asset is None:
                raise RuntimeError(f"Failed to load target skeleton '{skel_path}' for {sk_spec['name']}")
            options.set_editor_property("skeleton", skel_asset)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        sk_data = options.get_editor_property("skeletal_mesh_import_data")
        sk_data.set_editor_property("import_morph_targets", False)
        sk_data.set_editor_property("import_mesh_lo_ds", False)
        sk_data.set_editor_property("convert_scene_unit", False)
        sk_data.set_editor_property("import_uniform_scale", float(sk_spec.get("scale", 1.0)))
        rot = sk_spec.get("import_rotation", [0.0, 0.0, 0.0])
        sk_data.set_editor_property("import_rotation", unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])))
        anim_data = options.get_editor_property("anim_sequence_import_data")
        anim_data.set_editor_property("import_bone_tracks", True)
        anim_data.set_editor_property("convert_scene_unit", False)
        anim_data.set_editor_property("import_uniform_scale", float(sk_spec.get("scale", 1.0)))
        anim_data.set_editor_property("import_rotation", unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])))

        task = unreal.AssetImportTask()
        task.filename = str(REPO_ROOT / sk_spec["fbx"])
        task.destination_path = sk_spec["dest_folder"]
        task.destination_name = sk_spec["name"]
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False
        task.options = options
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

        skm = unreal.EditorAssetLibrary.load_asset(target_asset_path)
        if not isinstance(skm, unreal.SkeletalMesh):
            raise RuntimeError(f"Failed to import SkeletalMesh {sk_spec['name']}")

        slot_map = sk_spec.get("materials", {})
        new_mats = []
        for slot in skm.get_editor_property("materials"):
            slot_name = str(slot.material_slot_name)
            target_mat_name = slot_map.get(slot_name, slot_name)
            mat_obj = materials_by_name.get(target_mat_name) or unreal.load_asset(target_mat_name)
            if mat_obj is None:
                raise RuntimeError(f"Unmatched material slot '{slot_name}' on {sk_spec['name']}")
            slot.set_editor_property("material_interface", mat_obj)
            new_mats.append(slot)
        skm.set_editor_property("materials", new_mats)

        bbox = skm.get_bounds()
        ext = bbox.box_extent
        bone_names: list[str] = []
        modifier = None
        try:
            modifier = unreal.SkeletonModifier()
            modifier.set_skeletal_mesh(skm)
            bone_names = [str(b) for b in modifier.get_all_bone_names()]
        except Exception as exc:  # noqa: BLE001 - diagnostic only
            unreal.log_warning(f"[FantisFactory] Could not list bones on {sk_spec['name']}: {exc}")

        added_sockets: list[str] = []
        for sock_spec in sk_spec.get("sockets", []):
            sock_name = str(sock_spec["name"])
            bone_name = str(sock_spec["bone"])
            if bone_names and bone_name not in bone_names:
                raise RuntimeError(
                    f"Socket '{sock_name}' on {sk_spec['name']} references missing bone '{bone_name}'"
                )
            if "mesh_location" in sock_spec:
                if modifier is None:
                    raise RuntimeError(
                        f"Cannot resolve mesh_location for socket '{sock_name}' on {sk_spec['name']}: SkeletonModifier unavailable"
                    )
                bone_tf = modifier.get_bone_transform(bone_name, True)
                inv_tf = bone_tf.inverse()
                ml = sock_spec["mesh_location"]
                rel_loc = inv_tf.transform_location(unreal.Vector(float(ml[0]), float(ml[1]), float(ml[2])))
                mr = sock_spec.get("mesh_rotation", [0.0, 0.0, 0.0])
                mesh_rot = unreal.Rotator(pitch=float(mr[0]), yaw=float(mr[1]), roll=float(mr[2]))
                rel_rot = inv_tf.transform_rotation(mesh_rot)
            else:
                loc = sock_spec["location"]
                rot = sock_spec.get("rotation", [0.0, 0.0, 0.0])
                rel_loc = unreal.Vector(float(loc[0]), float(loc[1]), float(loc[2]))
                rel_rot = unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2]))
            scl = sock_spec.get("scale", [1.0, 1.0, 1.0])
            rel_tf = unreal.Transform(
                location=rel_loc,
                rotation=rel_rot,
                scale=unreal.Vector(float(scl[0]), float(scl[1]), float(scl[2])),
            )
            if modifier is None:
                raise RuntimeError(f"SkeletonModifier unavailable while adding socket bone '{sock_name}' on {sk_spec['name']}")
            if not modifier.add_bone(sock_name, bone_name, rel_tf):
                raise RuntimeError(f"SkeletonModifier.add_bone failed for '{sock_name}' under '{bone_name}' on {sk_spec['name']}")
            added_sockets.append(
                f"{sock_name}@{bone_name}=({rel_loc.x:.1f},{rel_loc.y:.1f},{rel_loc.z:.1f})"
            )
        if added_sockets and modifier is not None:
            if not modifier.commit_skeleton_to_skeletal_mesh():
                raise RuntimeError(f"SkeletonModifier.commit_skeleton_to_skeletal_mesh failed on {sk_spec['name']}")
            bone_names = [str(b) for b in modifier.get_all_bone_names()]
            unreal.log(f"[FantisFactory] Added SkeletalMesh socket bones on {sk_spec['name']}: {', '.join(added_sockets)}")
        anims = [
            str(a.asset_name)
            for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(sk_spec["dest_folder"], recursive=False)
            if str(a.asset_class_path.asset_name) == "AnimSequence"
        ]
        sk_asset = skm.get_editor_property("skeleton")
        if sk_asset is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(sk_asset)
        phys_asset = skm.get_editor_property("physics_asset")
        if phys_asset is not None:
            unreal.EditorAssetLibrary.save_loaded_asset(phys_asset)
        unreal.EditorAssetLibrary.save_loaded_asset(skm)
        unreal.log(
            f"[FantisFactory] Imported SkeletalMesh {sk_spec['name']}: BoxExtent=({ext.x:.1f}, {ext.y:.1f}, {ext.z:.1f}) cm, "
            f"Skeleton={sk_asset.get_path_name() if sk_asset else None}, Bones={len(bone_names)} {bone_names[:12]}, AnimSequences={anims}"
        )

    for anim_spec in data.get("anim_sequences", []):
        target_asset_path = f"{anim_spec['dest_folder']}/{anim_spec['name']}"
        if unreal.EditorAssetLibrary.does_asset_exist(target_asset_path):
            unreal.EditorAssetLibrary.delete_asset(target_asset_path)
        skel_path = anim_spec["skeleton"]
        skel_asset = unreal.EditorAssetLibrary.load_asset(skel_path)
        if skel_asset is None:
            raise RuntimeError(f"Failed to load target skeleton '{skel_path}' for AnimSequence {anim_spec['name']}")

        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", False)
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("import_animations", True)
        options.set_editor_property("create_physics_asset", False)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        options.set_editor_property("skeleton", skel_asset)
        anim_data = options.get_editor_property("anim_sequence_import_data")
        anim_data.set_editor_property("import_bone_tracks", True)
        anim_data.set_editor_property("convert_scene_unit", False)
        anim_data.set_editor_property("import_uniform_scale", float(anim_spec.get("scale", 1.0)))
        rot = anim_spec.get("import_rotation", [0.0, 0.0, 0.0])
        anim_data.set_editor_property(
            "import_rotation",
            unreal.Rotator(pitch=float(rot[0]), yaw=float(rot[1]), roll=float(rot[2])),
        )
        anim_data.set_editor_property(
            "animation_length",
            unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME,
        )

        task = unreal.AssetImportTask()
        task.filename = str(REPO_ROOT / anim_spec["fbx"])
        task.destination_path = anim_spec["dest_folder"]
        task.destination_name = anim_spec["name"]
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False
        task.options = options
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

        imported = task.get_objects()
        anim = imported[0] if imported else unreal.EditorAssetLibrary.load_asset(target_asset_path)
        if not isinstance(anim, unreal.AnimSequence):
            raise RuntimeError(f"Failed to import AnimSequence {anim_spec['name']} from {anim_spec['fbx']}")
        if anim.get_name() != anim_spec["name"]:
            old_path = anim.get_path_name().rsplit(".", 1)[0]
            unreal.EditorAssetLibrary.rename_asset(old_path, target_asset_path)
            anim = unreal.EditorAssetLibrary.load_asset(target_asset_path)
        unreal.EditorAssetLibrary.save_loaded_asset(anim)
        play_len = float(anim.get_play_length())
        unreal.log(
            f"[FantisFactory] Imported AnimSequence {anim_spec['name']}: "
            f"PlayLength={play_len:.3f}s, Skeleton={skel_path}"
        )

    for sw_spec in data.get("sound_waves", []):
        target_asset_path = f"{sw_spec['dest_folder']}/{sw_spec['name']}"
        task = unreal.AssetImportTask()
        task.filename = str(REPO_ROOT / sw_spec["wav"])
        task.destination_path = sw_spec["dest_folder"]
        task.destination_name = sw_spec["name"]
        task.replace_existing = True
        task.replace_existing_settings = True
        task.automated = True
        task.save = False

        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        imported = task.get_objects()
        sw = imported[0] if imported else unreal.EditorAssetLibrary.load_asset(target_asset_path)
        if not isinstance(sw, unreal.SoundWave):
            raise RuntimeError(f"Failed to import SoundWave at {target_asset_path}")

        dur = float(sw.get_editor_property("duration"))
        if dur <= 0.0:
            raise RuntimeError(f"Imported SoundWave {sw_spec['name']} has non-positive duration: {dur}")

        try:
            sw.set_editor_property("compression_quality", int(sw_spec.get("compression_quality", 50)))
        except Exception as exc:
            unreal.log_warning(f"[FantisFactory] Could not set compression_quality on {sw_spec['name']}: {exc}")

        if "looping" in sw_spec:
            sw.set_editor_property("looping", bool(sw_spec["looping"]))

        if "sound_group" in sw_spec:
            sg_name = str(sw_spec["sound_group"]).strip().upper()
            sg_val = getattr(unreal.SoundGroup, sg_name, None)
            if sg_val is None and not sg_name.startswith("SOUNDGROUP_"):
                sg_val = getattr(unreal.SoundGroup, f"SOUNDGROUP_{sg_name}", None)
            if sg_val is not None:
                sw.set_editor_property("sound_group", sg_val)
            else:
                unreal.log_warning(f"[FantisFactory] Unknown SoundGroup '{sg_name}' for {sw_spec['name']}")

        unreal.EditorAssetLibrary.save_loaded_asset(sw)
        unreal.log(
            f"[FantisFactory] Imported SoundWave {sw_spec['name']}: duration={dur:.3f}s, "
            f"looping={bool(sw.get_editor_property('looping'))}"
        )

    save_dirs = data.get("save_dirs")
    if isinstance(save_dirs, list):
        for save_dir in save_dirs:
            unreal.EditorAssetLibrary.save_directory(str(save_dir), only_if_is_dirty=False, recursive=True)
    elif data.get("skip_full_save"):
        # Partial manifest (e.g. dragon): assets were saved individually; don't re-save every existing mod asset.
        unreal.EditorAssetLibrary.save_directory("/FantisFactoryFauna/Creatures", only_if_is_dirty=False, recursive=True)
    else:
        unreal.EditorAssetLibrary.save_directory("/FantisFactory", only_if_is_dirty=False, recursive=True)
        unreal.EditorAssetLibrary.save_directory("/FantisFactoryIcons", only_if_is_dirty=False, recursive=True)
        unreal.EditorAssetLibrary.save_directory("/FantisFactoryMedia", only_if_is_dirty=False, recursive=True)
        unreal.EditorAssetLibrary.save_directory("/FantisFactoryFauna", only_if_is_dirty=False, recursive=True)


def main() -> int:
    env_manifest = os.environ.get("FANTIS_UE_MANIFEST", "").strip()
    default_manifest = Path(env_manifest) if env_manifest else DEFAULT_MANIFEST
    parser = argparse.ArgumentParser(description="FantisFactory UE5 headless asset import pipeline.")
    parser.add_argument("--manifest", type=Path, default=default_manifest, help="Path to import manifest JSON.")
    parser.add_argument("--validate-only", action="store_true", help="Validate manifest paths outside UE5.")
    args, _unknown = parser.parse_known_args()
    args.manifest = _resolve_manifest_path(args.manifest)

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
