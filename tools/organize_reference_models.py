#!/usr/bin/env python3
"""
Organize extracted vanilla Satisfactory .glb meshes into Tier 0-9 reference folders,
enrich specs with trimesh bounding boxes and triangle counts, and generate
docs/VANILLA_REFERENCE_MODELS.md.
"""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import trimesh

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_JSON = REPO_ROOT / "docs" / "tier_buildables_registry.json"
SPECS_JSON = REPO_ROOT / "docs" / "vanilla_buildable_specs.json"
REF_ROOT = REPO_ROOT / "assets" / "reference_models"
RAW_GLBS_DIR = REF_ROOT / "raw_glbs"
BY_TIER_DIR = REF_ROOT / "by_tier"
BY_CAT_DIR = REF_ROOT / "by_category"
OUT_MD = REPO_ROOT / "docs" / "VANILLA_REFERENCE_MODELS.md"


def _slug(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    return cleaned or "Unnamed"


def _normalize_mesh_ref(mesh_path: str) -> str:
    # Example CUE4Parse GetPathName():
    #   "/Game/FactoryGame/Buildable/Factory/SmelterMk1/Mesh/SmelterMk1_static.SmelterMk1_static"
    #   or "FactoryGame/Content/FactoryGame/..."
    p = mesh_path.split(".")[0].lstrip("/")
    if p.startswith("Game/"):
        p = "FactoryGame/Content/" + p[len("Game/") :]
    return p


def _measure_glb(glb_path: Path) -> dict[str, Any]:
    """Measure mesh triangle count and bounding box in UE5/Blender Z-up meters.

    glTF 2.0 stores coordinates as Y-up (+X right, +Y up, +Z forward), so convert
    to Z-up (+X, -Z_gltf, +Y_gltf) to match Blender and Blueprint RelativeLocationCm.
    """
    try:
        scene = trimesh.load(glb_path, force="scene")
        bounds = scene.bounds
        if bounds is not None:
            mn_g, mx_g = bounds[0], bounds[1]
            mn = [round(float(mn_g[0]), 3), round(float(-mx_g[2]), 3), round(float(mn_g[1]), 3)]
            mx = [round(float(mx_g[0]), 3), round(float(-mn_g[2]), 3), round(float(mx_g[1]), 3)]
            sz = [round(mx[i] - mn[i], 3) for i in range(3)]
        else:
            mn, mx, sz = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
        tris = sum(len(m.faces) for m in scene.geometry.values())
        return {
            "glb_rel": str(glb_path.relative_to(REPO_ROOT)),
            "size_m": sz,
            "size_cm": [round(v * 100.0, 1) for v in sz],
            "bounds_min_m": mn,
            "bounds_max_m": mx,
            "triangles": int(tris),
            "bytes": int(glb_path.stat().st_size),
        }
    except Exception as exc:
        return {
            "glb_rel": str(glb_path.relative_to(REPO_ROOT)),
            "error": str(exc),
        }


def _make_rel_symlink(link_path: Path, target_path: Path) -> None:
    link_path.parent.mkdir(parents=True, exist_ok=True)
    if link_path.is_symlink() or link_path.exists():
        link_path.unlink()
    rel_target = os.path.relpath(target_path, link_path.parent)
    link_path.symlink_to(rel_target)


def main() -> int:
    if not REGISTRY_JSON.exists():
        raise FileNotFoundError(f"Missing {REGISTRY_JSON}; run generate_buildables_registry.py first.")
    if not SPECS_JSON.exists():
        raise FileNotFoundError(f"Missing {SPECS_JSON}; run extract_vanilla_models.sh --dump-specs first.")
    if not RAW_GLBS_DIR.exists():
        raise FileNotFoundError(f"Missing {RAW_GLBS_DIR}; run extract_vanilla_models.sh --extract-all first.")

    registry = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    specs_doc = json.loads(SPECS_JSON.read_text(encoding="utf-8"))

    # Index all extracted GLBs by normalized package stem (without extension)
    def _compact(s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", s.lower())

    all_glbs = sorted(RAW_GLBS_DIR.rglob("*.glb"))
    glb_by_stem: dict[str, Path] = {}
    glb_by_filename_compact: dict[str, list[Path]] = defaultdict(list)
    glbs_by_dir: dict[str, list[Path]] = defaultdict(list)
    for g in all_glbs:
        rel_no_ext = g.relative_to(RAW_GLBS_DIR).with_suffix("").as_posix()
        glb_by_stem[rel_no_ext.lower()] = g
        glb_by_filename_compact[_compact(g.stem)].append(g)
        glbs_by_dir[g.parent.relative_to(RAW_GLBS_DIR).as_posix().lower()].append(g)

    # Index Blueprint specs by normalized class/stem and underscore-stripped compact key
    specs_by_key: dict[str, dict[str, Any]] = {}
    specs_by_compact: dict[str, dict[str, Any]] = {}
    for sp in specs_doc.get("buildables", []):
        bp = sp.get("BlueprintClass", "")
        stem = bp[:-2] if bp.endswith("_C") else bp
        specs_by_key[bp.lower()] = sp
        specs_by_key[stem.lower()] = sp
        specs_by_compact[_compact(bp)] = sp
        specs_by_compact[_compact(stem)] = sp

    # Clear old symlinks cleanly before regenerating
    for folder in (BY_TIER_DIR, BY_CAT_DIR):
        if folder.exists():
            for p in sorted(folder.rglob("*"), reverse=True):
                if p.is_symlink() or p.is_file():
                    p.unlink()
                elif p.is_dir():
                    try:
                        p.rmdir()
                    except OSError:
                        pass

    mesh_metrics_cache: dict[Path, dict[str, Any]] = {}

    def get_metrics(p: Path) -> dict[str, Any]:
        if p not in mesh_metrics_cache:
            mesh_metrics_cache[p] = _measure_glb(p)
        return mesh_metrics_cache[p]

    # Map every registry buildable -> Blueprint spec -> GLB files
    bp_aliases = {
        "GolfCart_C": "BP_GolfCart_C",
        "FactoryCart_C": "BP_GolfCart_C",
        "GolfCartGold_C": "BP_GolfCart_C",
        "Tractor_C": "BP_Tractor_C",
        "Truck_C": "BP_Truck_C",
        "Explorer_C": "BP_Explorer_C",
        "CyberWagon_C": "BP_CyberWagon_C",
        "Locomotive_C": "BP_Locomotive_C",
        "FreightWagon_C": "BP_FreightWagon_C",
        "DroneTransport_C": "BP_DroneTransport_C",
        "PortableMiner_C": "BP_ItemDescriptorPortableMiner_C",
    }
    recipe_aliases = {
        "SmelterBasicMk1_C": "Build_SmelterMk1_C",
        "SmelterMk1_C": "Build_FoundryMk1_C",
        "PortableMiner_C": "BP_ItemDescriptorPortableMiner_C",
        "FactoryCart_C": "BP_GolfCart_C",
    }
    mesh_name_hints: dict[str, str] = {
        "FoundationPassthrough_Lift_C": "SM_FloorHole_01",
        "FoundationPassthrough_Pipe_C": "SM_FloorHole_01",
        "FoundationPassthrough_Hypertube_C": "SM_FloorHole_01",
        "StackableShelf_C": "SM_StorageShelf_01",
        "LargeVent_C": "SM_LargeVent_01",
        "RailroadEndStop_C": "SM_RailwayEndStop_01",
        "DroneTransport_C": "SK_DroneTransport_01",
        "CatwalkTurn_C": "SM_Catwalk_Turn_01",
        "CatwalkCross_C": "SM_Catwalk_Cross_01",
        "CatwalkRamp_C": "SM_Catwalk_Ramp_01",
        "CatwalkT_C": "SM_Catwalk_T_01",
        "CatwalkStraight_C": "SM_Catwalk_Straight_01",
        "CatwalkStairs_C": "SM_Stair_01",
        "Beam_C": "SM_Beam_01",
        "Beam_Painted_C": "SM_BeamPainted_01",
        "Beam_Cable_C": "SM_BeamCable_01",
        "Beam_Cable_Cluster_C": "SM_BeamCable_02",
        "Wall_Conveyor_8x4_04_C": "Wall_Conveyor_8x4_04",
        "Wall_Conveyor_8x4_03_C": "Wall_Conveyor_8x4_04",
        "Wall_Conveyor_8x4_02_C": "Wall_Conveyor_8x4_04",
        "Wall_Conveyor_8x4_01_C": "Wall_Conveyor_8x4_04",
    }

    matched_count = 0
    tier_counts: dict[int, tuple[int, int]] = defaultdict(lambda: (0, 0))
    matched_examples: list[tuple[int, dict[str, Any], dict[str, Any] | None, list[dict[str, Any]]]] = []
    unmatched_t0_t2: list[tuple[int, str, str, str, str]] = []

    for rec in registry.get("buildables", []):
        tier = int(rec["tier"])
        cat = rec["category"]
        disp = rec["display_name"]
        rcn = rec["recipe_class"]
        pcn = rec.get("product_class", "")

        prod_core = pcn[len("Desc_") :] if pcn.startswith("Desc_") else pcn
        rec_core = rcn[len("Recipe_") :] if rcn.startswith("Recipe_") else rcn

        # Match product_class FIRST (Desc_<X>_C -> Build_<X>_C / BP_<X>_C), then recipe_class
        cand_keys: list[str] = []
        if prod_core:
            if prod_core in bp_aliases:
                cand_keys.append(bp_aliases[prod_core])
            cand_keys.extend([f"Build_{prod_core}", f"BP_{prod_core}", prod_core])
        if rec_core:
            if rec_core in recipe_aliases:
                cand_keys.append(recipe_aliases[rec_core])
            if rec_core in bp_aliases:
                cand_keys.append(bp_aliases[rec_core])
            cand_keys.extend([f"Build_{rec_core}", f"BP_{rec_core}", rec_core])

        spec = None
        for ck in cand_keys:
            spec = specs_by_key.get(ck.lower()) or specs_by_compact.get(_compact(ck))
            if spec is not None:
                break

        # Fallback: match against Build_* Blueprints by stem
        if spec is None:
            for core in (prod_core, rec_core):
                if not core:
                    continue
                core_stem = core[:-2].lower() if core.endswith("_C") else core.lower()
                spec = (
                    specs_by_key.get(f"build_{core_stem}")
                    or specs_by_key.get(f"bp_{core_stem}")
                    or specs_by_compact.get(_compact(f"build_{core_stem}"))
                    or specs_by_compact.get(_compact(f"bp_{core_stem}"))
                )
                if spec is not None:
                    break

        matched_glbs: list[Path] = []

        # Explicit mesh hint takes precedence when Blueprint uses AbstractInstance / empty static meshes
        hint = mesh_name_hints.get(prod_core) or mesh_name_hints.get(rec_core)
        if hint:
            for g in glb_by_filename_compact.get(_compact(hint), []):
                if g not in matched_glbs:
                    matched_glbs.append(g)

        if spec is not None:
            for mref in spec.get("Meshes", []):
                norm = _normalize_mesh_ref(mref).lower()
                g = glb_by_stem.get(norm)
                if g and g not in matched_glbs:
                    matched_glbs.append(g)
            # Also gather companion meshes from same Blueprint folder ONLY when focused (not giant shared Wall/Foundation folders)
            if not matched_glbs:
                bp_dir = Path(spec["PackagePath"]).parent.as_posix().lower()
                core_tokens = [
                    tok for tok in re.split(r"[_\W]+", (prod_core[:-2] if prod_core.endswith("_C") else prod_core).lower())
                    if len(tok) >= 3 and tok not in {"orange", "ficsit", "steel", "concrete"}
                ]
                for cand_dir in (f"{bp_dir}/mesh", f"{bp_dir}/meshes", bp_dir):
                    dir_glbs = glbs_by_dir.get(cand_dir, [])
                    if not dir_glbs:
                        continue
                    filtered = [g for g in dir_glbs if core_tokens and all(tok in g.stem.lower() for tok in core_tokens[:2])]
                    chosen = filtered if filtered else (dir_glbs if len(dir_glbs) <= 8 else [])
                    for g in chosen:
                        if g not in matched_glbs:
                            matched_glbs.append(g)

        # Direct folder or filename match for Equipment / Workshop / abstract-instanced items
        if not matched_glbs:
            for core in (prod_core, rec_core):
                if not core:
                    continue
                core_stem = core[:-2].lower() if core.endswith("_C") else core.lower()
                for stem, g in glb_by_stem.items():
                    if f"/{core_stem}/" in stem or stem.endswith(f"/{core_stem}"):
                        if g not in matched_glbs:
                            matched_glbs.append(g)
                if not matched_glbs:
                    for prefix in ("sm_", "sk_", ""):
                        for g in glb_by_filename_compact.get(_compact(prefix + core_stem), []):
                            if g not in matched_glbs:
                                matched_glbs.append(g)
                if matched_glbs:
                    break

        dest_dir = BY_TIER_DIR / f"tier{tier:02d}" / _slug(cat) / _slug(disp)
        glb_infos: list[dict[str, Any]] = []
        for g in matched_glbs:
            _make_rel_symlink(dest_dir / g.name, g)
            glb_infos.append(get_metrics(g))

        total_t, ok_t = tier_counts[tier]
        if matched_glbs:
            matched_count += 1
            tier_counts[tier] = (total_t + 1, ok_t + 1)
        else:
            tier_counts[tier] = (total_t + 1, ok_t)
            if tier <= 2:
                unmatched_t0_t2.append((tier, cat, disp, pcn, rcn))

        if spec is not None:
            spec["tier"] = tier
            spec["display_name"] = disp
            spec["category"] = cat
            spec["extracted_glbs"] = glb_infos

        if len(glb_infos) > 0 and tier <= 2 and cat != "Architecture, Lighting & Signs":
            matched_examples.append((tier, rec, spec, glb_infos))

    if unmatched_t0_t2:
        print(f"Unmatched Tier 0-2 buildables ({len(unmatched_t0_t2)}):")
        for tier, cat, disp, pcn, rcn in unmatched_t0_t2:
            print(f"  T{tier} [{cat}] {disp} (prod={pcn}, rec={rcn})")

    # Populate Equipment & Resources category symlink folders
    equip_count = 0
    res_count = 0
    for g in all_glbs:
        rel = g.relative_to(RAW_GLBS_DIR).as_posix()
        if rel.startswith("FactoryGame/Content/FactoryGame/Equipment/"):
            sub = rel[len("FactoryGame/Content/FactoryGame/Equipment/") :]
            _make_rel_symlink(BY_CAT_DIR / "equipment" / sub, g)
            equip_count += 1
        elif rel.startswith("FactoryGame/Content/FactoryGame/Resource/"):
            sub = rel[len("FactoryGame/Content/FactoryGame/Resource/") :]
            _make_rel_symlink(BY_CAT_DIR / "resources" / sub, g)
            res_count += 1

    # Enrich remaining specs that weren't matched to registry items (variants, internal bps)
    for sp in specs_doc.get("buildables", []):
        if "extracted_glbs" not in sp:
            infos = []
            for mref in sp.get("Meshes", []):
                g = glb_by_stem.get(_normalize_mesh_ref(mref).lower())
                if g:
                    infos.append(get_metrics(g))
            sp["extracted_glbs"] = infos

    specs_doc["total_raw_glbs"] = len(all_glbs)
    specs_doc["matched_registry_buildables"] = matched_count
    SPECS_JSON.write_text(json.dumps(specs_doc, indent=2) + "\n", encoding="utf-8")

    # Compute raw_glbs disk usage
    total_bytes = sum(g.stat().st_size for g in all_glbs)
    total_gb = total_bytes / (1024 ** 3)

    lines = [
        "# FantisFactory — Vanilla Satisfactory Reference Models & Specs",
        "",
        "> [!CAUTION]",
        "> **Copyright & Clean-Room Rule:** Files under `assets/reference_models/` are extracted locally from your own Satisfactory installation (`Coffee Stain Studios` copyright) for **Blender scale/silhouette reference only**. `assets/reference_models/` is gitignored — never commit these meshes or copy them into `FantisFactory/Content/`.",
        "",
        "---",
        "",
        "## 1. Extraction Summary",
        "",
        f"- **Total `.glb` Meshes Extracted (`Buildable` + `Equipment` + `Resource`):** **{len(all_glbs)}** (`{total_gb:.2f} GB` under `assets/reference_models/raw_glbs/`)",
        f"- **Equipment Meshes Linked (`by_category/equipment/`):** **{equip_count}**",
        f"- **Resource & Part Meshes Linked (`by_category/resources/`):** **{res_count}**",
        f"- **Blueprint Specs & Connector Coordinates Dumped:** **{len(specs_doc.get('buildables', []))}** (`docs/vanilla_buildable_specs.json`)",
        f"- **Registry Buildables Matched to Extracted `.glb`s:** **{matched_count} / {len(registry.get('buildables', []))}**",
        "",
        "| Tier | Matched / Total Registry Buildables | Reference Folder |",
        "| :--- | :---: | :--- |",
    ]
    for t in range(10):
        tot, ok = tier_counts[t]
        lines.append(f"| **Tier {t}** | {ok} / {tot} | `assets/reference_models/by_tier/tier{t:02d}/` |")

    lines.extend([
        "",
        "---",
        "",
        "## 2. Verified Tier 0–2 Functional Dimensions & Connector Counts",
        "",
        "| Tier | Buildable | Mesh Size (`X × Y × Z` m) | Triangles | Conveyor / Pipe / Power Ports | Reference `.glb` |",
        "| :---: | :--- | :--- | :---: | :---: | :--- |",
    ])

    for tier, rec, spec, glbs in sorted(matched_examples, key=lambda x: (x[0], x[1]["display_name"])):
        primary = max(glbs, key=lambda x: x.get("triangles", 0))
        sz = primary.get("size_m", [0, 0, 0])
        tris = primary.get("triangles", 0)
        cc = len(spec.get("ConveyorConnections", [])) if spec else 0
        pc = len(spec.get("PipeConnections", [])) if spec else 0
        ec = len(spec.get("PowerConnections", [])) if spec else 0
        lines.append(
            f"| Tier {tier} | **{rec['display_name']}** | `{sz[0]:.2f} × {sz[1]:.2f} × {sz[2]:.2f}` | {tris:,} | {cc} / {pc} / {ec} | `{primary['glb_rel']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Daily Modeling & Re-Extraction Commands",
        "",
        "```bash",
        "# Spawn a Blender modeling file with the vanilla wireframe reference inside Reference_NonExport:",
        "blender --background --python tools/blender_ue_toolkit.py -- \\",
        "  load-ref assets/reference_models/by_tier/tier00/Machines_Production/Smelter/SmelterMk1_static.glb \\",
        "  assets/blender/tier01/SM_StoneBloomery.blend",
        "",
        "# Re-export any single vanilla asset WITH its original materials & textures if needed for study:",
        "./tools/extract_vanilla_models.sh --filter SmelterMk1 --with-materials",
        "```",
        "",
    ])

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Organized {matched_count}/{len(registry.get('buildables', []))} buildables across Tiers 0-9 -> {OUT_MD.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
