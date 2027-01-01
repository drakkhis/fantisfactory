#!/usr/bin/env python3
"""
Phase 8 Single-Machine Verification Gate for FantisFactory.

Verifies local Blender/FBX exports, UE5 import manifest entries, imported
.uasset artifacts, FantisFactory/Content/ purity, and (optionally via
--check-cooked) the strict 5-ShaderMapHash invariant across all 4 cooked
Windows shader formats.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[4]

COOKED_SHADER_INFOS = (
    "ShaderAssetInfo-FantisFactory-PCD3D_SM5-PCD3D_SM5.assetinfo.json",
    "ShaderAssetInfo-FantisFactory-PCD3D_SM6-PCD3D_SM6.assetinfo.json",
    "ShaderAssetInfo-FantisFactory-SF_VULKAN_SM5-VULKAN_SM5.assetinfo.json",
    "ShaderAssetInfo-FantisFactory-SF_VULKAN_SM6-VULKAN_SM6.assetinfo.json",
)


def _ue_dest_to_content_dir(repo_root: Path, dest_folder: str) -> Path:
    for plugin in ("FantisFactoryIcons", "FantisFactoryMedia", "FantisFactoryFauna", "FantisFactory"):
        prefix = f"/{plugin}/"
        if dest_folder.startswith(prefix):
            return repo_root / plugin / "Content" / dest_folder[len(prefix) :]
    return repo_root / "FantisFactory" / "Content" / dest_folder.lstrip("/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a single FantisFactory machine asset end-to-end.")
    parser.add_argument("--mesh", required=True, help="StaticMesh asset name, e.g. SM_FF_StoneBloomery.")
    parser.add_argument("--tier", required=True, help="Tier folder name, e.g. tier00 .. tier09.")
    parser.add_argument("--mat", default=None, help="Optional custom material name, e.g. M_FF_ArcaneSmelter.")
    parser.add_argument("--icon", default=None, help="Optional icon base name, e.g. T_Icon_StoneBloomery.")
    parser.add_argument("--manifest", type=Path, default=None, help="Override UE5 import manifest JSON path.")
    parser.add_argument("--check-cooked", action="store_true", help="Verify 5 ShaderMapHashes across cooked Windows shader formats.")
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT, help="FantisFactory repository root.")
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    manifest_path = args.manifest.resolve() if args.manifest else (repo_root / "assets" / "packs" / "manifests" / "ue_import_manifest.json")

    fails = 0
    warns = 0

    def report(level: str, msg: str) -> None:
        nonlocal fails, warns
        if level == "FAIL":
            fails += 1
        elif level == "WARN":
            warns += 1
        print(f"[{level}] {msg}")

    print(f"=== Single-Machine Audit: {args.mesh} ({args.tier}) ===")
    print(f"Repo Root : {repo_root}")
    print(f"Manifest  : {manifest_path}")

    # 1. Blender & FBX files (support both flat tier dirs and machines/meshes subdirs)
    blend_candidates = [
        repo_root / "assets" / "blender" / args.tier / f"{args.mesh}.blend",
        repo_root / "assets" / "blender" / args.tier / "machines" / f"{args.mesh}.blend",
    ]
    blend_path = next((p for p in blend_candidates if p.exists()), blend_candidates[0])
    fbx_candidates = [
        repo_root / "assets" / "exports" / args.tier / f"{args.mesh}.fbx",
        repo_root / "assets" / "exports" / args.tier / "meshes" / f"{args.mesh}.fbx",
    ]
    fbx_path = next((p for p in fbx_candidates if p.exists()), fbx_candidates[0])
    if blend_path.exists():
        report("PASS", f"Blender file exists: {blend_path.relative_to(repo_root)}")
    else:
        report("FAIL", f"Missing Blender file: {blend_path.relative_to(repo_root)}")

    if fbx_path.exists():
        report("PASS", f"FBX export exists: {fbx_path.relative_to(repo_root)} ({fbx_path.stat().st_size:,} B)")
    else:
        report("FAIL", f"Missing FBX export: {fbx_path.relative_to(repo_root)}")

    # 2. Manifest inspection
    if not manifest_path.exists():
        report("FAIL", f"Missing manifest file: {manifest_path}")
        manifest: dict[str, Any] = {}
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        report("PASS", f"Loaded manifest: {manifest_path}")

    meshes_by_name = {m.get("name"): m for m in manifest.get("meshes", [])}
    mesh_entry = meshes_by_name.get(args.mesh)
    if mesh_entry is None:
        report("FAIL", f"Mesh {args.mesh!r} missing from manifest 'meshes'")
    else:
        m_fbx = repo_root / mesh_entry.get("fbx", "")
        if not m_fbx.exists():
            report("FAIL", f"Manifest FBX missing on disk: {m_fbx}")
        else:
            sockets = mesh_entry.get("sockets", [])
            lm_res = mesh_entry.get("lightmap_res", "default")
            mat_map = mesh_entry.get("materials", {})
            report(
                "PASS",
                f"Manifest mesh {args.mesh}: sockets={len(sockets)}, lightmap_res={lm_res}, materials={mat_map}",
            )
        uasset_mesh = _ue_dest_to_content_dir(repo_root, mesh_entry.get("dest_folder", "")) / f"{args.mesh}.uasset"
        if uasset_mesh.exists():
            report("PASS", f"Imported UE5 mesh .uasset exists: {uasset_mesh.relative_to(repo_root)}")
        else:
            report("FAIL", f"Missing imported UE5 mesh .uasset: {uasset_mesh.relative_to(repo_root)}")

    # 3. Optional material check
    if args.mat:
        mats_by_name = {m.get("name"): m for m in manifest.get("materials", [])}
        mat_entry = mats_by_name.get(args.mat)
        if mat_entry is None:
            report("FAIL", f"Material {args.mat!r} missing from manifest 'materials'")
        else:
            missing_tex = []
            for key in ("base_color", "normal_dx", "orm"):
                rel = mat_entry.get(key, "")
                if not rel or not (repo_root / rel).exists():
                    missing_tex.append(f"{key}={rel!r}")
            if missing_tex:
                report("FAIL", f"Material {args.mat} missing texture files: {', '.join(missing_tex)}")
            else:
                report("PASS", f"Manifest material {args.mat}: BaseColor/NormalDX/ORM present on disk")

            anti = mat_entry.get("anti_tiling", {})
            nonzero = [
                k
                for k in ("MacroColorStrength", "MacroRoughnessStrength", "DistanceRoughnessBlend", "DistanceNormalFade")
                if float(anti.get(k, 0.0)) != 0.0
            ]
            if nonzero:
                report(
                    "WARN",
                    f"Unique UV-atlas material {args.mat} has non-zero anti_tiling scalars {nonzero} (expected 0.0 for UV-baked machines)",
                )

            uasset_mat = _ue_dest_to_content_dir(repo_root, mat_entry.get("dest_folder", "")) / f"{args.mat}.uasset"
            if uasset_mat.exists():
                report("PASS", f"Imported UE5 material .uasset exists: {uasset_mat.relative_to(repo_root)}")
            else:
                report("FAIL", f"Missing imported UE5 material .uasset: {uasset_mat.relative_to(repo_root)}")

    # 4. Optional icon check
    if args.icon:
        icons_by_name = {i.get("name"): i for i in manifest.get("icons", [])}
        for size_suffix in ("256", "512"):
            iname = f"{args.icon}_{size_suffix}"
            ientry = icons_by_name.get(iname)
            if ientry is None:
                report("FAIL", f"Icon {iname!r} missing from manifest 'icons'")
            else:
                ipng = repo_root / ientry.get("file", "")
                if ipng.exists():
                    report("PASS", f"Icon PNG exists: {ipng.relative_to(repo_root)}")
                else:
                    report("FAIL", f"Missing icon PNG: {ipng.relative_to(repo_root)}")
                iuasset = _ue_dest_to_content_dir(repo_root, ientry.get("dest_folder", "")) / f"{iname}.uasset"
                if iuasset.exists():
                    report("PASS", f"Imported UE5 icon .uasset exists: {iuasset.relative_to(repo_root)}")
                else:
                    report("FAIL", f"Missing imported UE5 icon .uasset: {iuasset.relative_to(repo_root)}")

    # 5. Content purity check across all 4 plugins
    for plugin in ("FantisFactory", "FantisFactoryMedia", "FantisFactoryIcons", "FantisFactoryFauna"):
        content_dir = repo_root / plugin / "Content"
        if not content_dir.exists():
            report("FAIL", f"Missing Content directory: {content_dir}")
        else:
            bad_files = [
                str(p.relative_to(repo_root))
                for p in content_dir.rglob("*")
                if p.is_file() and p.suffix.lower() not in {".uasset", ".umap"}
            ]
            if bad_files:
                report("FAIL", f"{plugin}/Content/ purity violation ({len(bad_files)} non-uasset files): {bad_files[:5]}")
            else:
                report("PASS", f"{plugin}/Content/ is strictly pure (.uasset/.umap only)")

    # 6. Optional cooked ShaderMapHash check
    if args.check_cooked:
        shader_dir = (
            repo_root
            / "FantisFactory"
            / "Saved"
            / "Cooked"
            / "Windows"
            / "FactoryGame"
            / "Mods"
            / "FantisFactory"
            / "Metadata"
            / "ShaderLibrarySource"
        )
        if not shader_dir.exists():
            report("FAIL", f"Missing cooked ShaderLibrarySource dir (run ./tools/package_release.sh first): {shader_dir}")
        else:
            for fname in COOKED_SHADER_INFOS:
                spath = shader_dir / fname
                if not spath.exists():
                    report("FAIL", f"Missing cooked shader info: {fname}")
                    continue
                sdata = json.loads(spath.read_text(encoding="utf-8"))
                hashes = {entry.get("ShaderMapHash") for entry in sdata.get("ShaderCodeToAssets", []) if entry.get("ShaderMapHash")}
                if len(hashes) == 5:
                    report("PASS", f"{fname}: strictly 5 unique ShaderMapHashes")
                else:
                    report("FAIL", f"{fname}: expected 5 unique ShaderMapHashes, got {len(hashes)} ({sorted(hashes)})")

    print(f"\nSummary: {fails} FAIL, {warns} WARN")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
