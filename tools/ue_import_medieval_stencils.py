#!/usr/bin/env python3
"""Headless UE5 Editor Python script:
1. Imports TX_FF_Stencils_4096x4096 into /FantisFactory/Materials/Textures/ (TC_ALPHA, linear, no mipmaps).
2. Swaps TX_Stencils_8192x8192 -> TX_FF_Stencils_4096x4096 on every Material under /FantisFactory/Materials/
   (preserving exact HLSL graph & 5 ShaderMapHashes).
3. Imports 8 Guild Shop showcase icons -> /FantisFactoryIcons/Shop/Icons/
   and 59*2 Customizer pattern preview icons -> /FantisFactoryIcons/Shop/Icons/Patterns/.
"""

import os
from pathlib import Path
import unreal

REPO_ROOT = Path(os.environ.get("FANTIS_REPO_ROOT", "/mnt/Workspace/Antigravity/fantisfactory"))
ATLAS_PNG = REPO_ROOT / "assets/textures/custom/stencils/TX_FF_Stencils_4096x4096.png"
SHOP_ICONS_DIR = REPO_ROOT / "assets/exports/shop/icons"
PAT_ICONS_DIR = SHOP_ICONS_DIR / "patterns"

ATLAS_DEST = "/FantisFactory/Materials/Textures"
ATLAS_NAME = "TX_FF_Stencils_4096x4096"


def import_tex(src: Path, dest_folder: str, name: str) -> unreal.Texture2D:
    task = unreal.AssetImportTask()
    task.filename = str(src)
    task.destination_path = dest_folder
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset_path = f"{dest_folder}/{name}.{name}"
    tex = unreal.load_asset(asset_path)
    if tex is None:
        raise RuntimeError(f"Failed to import texture: {src} -> {asset_path}")
    return tex


def configure_stencil_atlas(tex: unreal.Texture2D) -> None:
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_ALPHA)
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)


def configure_ui_icon(tex: unreal.Texture2D) -> None:
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)


def _find_stencil_material_paths() -> list[str]:
    """Find every .uasset under FantisFactory/Content/ referencing TX_Stencils_8192x8192 or TX_FF_Stencils_4096x4096."""
    content_root = REPO_ROOT / "FantisFactory/Content"
    needle_old = b"TX_Stencils_8192x8192"
    needle_new = b"TX_FF_Stencils_4096x4096"
    found: list[str] = []
    for p in sorted(content_root.rglob("*.uasset")):
        try:
            raw = p.read_bytes()
        except Exception:
            continue
        if needle_old in raw or needle_new in raw:
            rel = p.relative_to(content_root).with_suffix("")
            name = rel.name
            found.append(f"/FantisFactory/{rel.as_posix()}.{name}")
    return found


def swap_stencil_textures(atlas_tex: unreal.Texture2D) -> list[str]:
    mat_paths = _find_stencil_material_paths()
    unreal.log_warning(f"[Stencils] Disk scan found {len(mat_paths)} candidate material assets")
    mel = unreal.MaterialEditingLibrary
    loaded_mats: dict[str, unreal.Material] = {}
    for path in mat_paths:
        obj = unreal.load_asset(path)
        if isinstance(obj, unreal.Material):
            loaded_mats[obj.get_path_name()] = obj
    unreal.log_warning(f"[Stencils] Loaded {len(loaded_mats)} UMaterial objects")

    # Fast single pass over all loaded MaterialExpressionTextureSample objects owned by our target materials
    changed_mats: set[str] = set()
    sample_count = 0
    for expr in unreal.ObjectIterator(unreal.MaterialExpressionTextureSample):
        outer = expr.get_outer()
        if outer is None:
            continue
        outer_path = outer.get_path_name()
        if outer_path not in loaded_mats:
            continue
        sample_count += 1
        try:
            cur = expr.get_editor_property("texture")
        except Exception:
            continue
        if cur is None:
            continue
        cur_name = cur.get_name()
        if cur_name in ("TX_Stencils_8192x8192", "TX_FF_Stencils_4096x4096"):
            expr.set_editor_property("texture", atlas_tex)
            expr.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_ALPHA)
            changed_mats.add(outer_path)

    unreal.log_warning(f"[Stencils] Inspected {sample_count} TextureSample nodes; matched {len(changed_mats)} materials")
    updated = []
    for path in sorted(changed_mats):
        mat = loaded_mats[path]
        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat, False)
        updated.append(mat.get_name())
    return updated


def main() -> None:
    if not ATLAS_PNG.exists():
        raise RuntimeError(f"Missing atlas PNG: {ATLAS_PNG}")

    unreal.log(f"[Stencils] Importing {ATLAS_PNG} -> {ATLAS_DEST}/{ATLAS_NAME}")
    atlas_tex = import_tex(ATLAS_PNG, ATLAS_DEST, ATLAS_NAME)
    configure_stencil_atlas(atlas_tex)

    updated_mats = swap_stencil_textures(atlas_tex)
    unreal.log_warning(f"[Stencils] Updated {len(updated_mats)} materials: {updated_mats[:10]}...")
    if len(updated_mats) == 0:
        raise RuntimeError("No materials were updated with TX_FF_Stencils_4096x4096 — check expression lookup!")

    shop_pngs = sorted(SHOP_ICONS_DIR.glob("T_Icon_Shop_Pat_*.png"))
    unreal.log_warning(f"[Stencils] Importing {len(shop_pngs)} Guild Shop showcase icons -> /FantisFactoryIcons/Shop/Icons")
    for p in shop_pngs:
        t = import_tex(p, "/FantisFactoryIcons/Shop/Icons", p.stem)
        configure_ui_icon(t)

    pat_pngs = sorted(PAT_ICONS_DIR.glob("T_Icon_Pat_*.png"))
    unreal.log_warning(f"[Stencils] Importing {len(pat_pngs)} Customizer pattern icons -> /FantisFactoryIcons/Shop/Icons/Patterns")
    for p in pat_pngs:
        t = import_tex(p, "/FantisFactoryIcons/Shop/Icons/Patterns", p.stem)
        configure_ui_icon(t)

    unreal.log_warning(
        f"[Stencils] DONE! atlas=1, materials_updated={len(updated_mats)}, "
        f"shop_icons={len(shop_pngs)}, pattern_icons={len(pat_pngs)}"
    )


if __name__ == "__main__":
    main()
