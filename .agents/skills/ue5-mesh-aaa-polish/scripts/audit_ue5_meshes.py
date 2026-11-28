#!/usr/bin/env python3
"""Headless Blender 5.3+ batch AAA mesh & UE5 manifest auditor for FantisFactory.

Recursively scans .blend files (skipping templates/), evaluates geometry hygiene,
bevel vs raw-90 edge ratio, custom split normals, UV0/UV1 channels, UCX convex
collision, SOCKET_* transforms, shared M_FF_* shader compliance, and cross-checks
ue_import_manifest.json.

Usage:
  /usr/bin/blender --background --python-exit-code 1 \
    --python .agents/skills/ue5-mesh-aaa-polish/scripts/audit_ue5_meshes.py -- \
    --input assets/blender \
    --manifest assets/packs/manifests/ue_import_manifest.json \
    --json-out build/aaa_audit/ue5_mesh_audit_report.json \
    --md-out build/aaa_audit/ue5_mesh_audit_summary.md
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[4]

SPLINE_OR_HELPER_HINTS = (
    "belt",
    "pipe_mk",
    "copperpipe_mk",
    "conveyorpole",
    "pipepole",
    "support_head",
    "powerpost",
    "factoryfoot",
    "factoryleg",
    "spirefoot",
    "spireleg",
    "vfxsockets",
)

SUBPART_SUFFIXES = (
    "_wheel",
    "_body",
    "_door",
    "_screen",
    "_seat",
    "_proxy",
    "_flywheel",
    "_sails",
    "_bellow",
    "_halfmid",
    "_mid",
    "_top",
    "_bottom",
    "_shelf",
    "_head",
    "_foot",
    "_leg",
    "_deck",
    "_item",
    "_vfxsockets",
)

EQUIPMENT_OR_ITEM_HINTS = (
    "ore",
    "herbs",
    "braid",
    "ingot",
    "wire",
    "stone",
    "fittings",
    "rivets",
    "logs",
    "planks",
    "plate",
    "coal",
    "framing",
    "sheet",
    "frame",
    "writ",
    "gear",
    "charcoal",
    "biomass",
    "kindling",
    "reinforcedtimber",
    "tubing",
    "steam",
    "truss",
    "flask",
    "girder",
    "staff",
    "dredgerig",
    "axe",
)


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Audit FantisFactory UE5 .blend assets.")
    parser.add_argument("--input", default="assets/blender", help="Input .blend file or directory")
    parser.add_argument(
        "--manifest",
        default="assets/packs/manifests/ue_import_manifest.json",
        help="Path to ue_import_manifest.json",
    )
    parser.add_argument("--json-out", required=True, help="Output JSON report path")
    parser.add_argument("--md-out", required=True, help="Output Markdown summary path")
    return parser.parse_args(argv)


def _classify_asset(stem: str, rel_path: str) -> tuple[str, int, bool]:
    """Return (category, tri_budget, expects_ucx)."""
    low = stem.lower()
    rel = rel_path.lower()

    if "thekeep_hub" in low or "spireofascension" in low:
        return "mega", 25000, True

    if low.endswith(SUBPART_SUFFIXES):
        if low.endswith("_proxy"):
            return "machine", 12000, False
        if low.endswith(("_body", "_flywheel", "_sails", "_deck")):
            return "machine", 12000, False
        return "logistics", 5000, False

    if any(k in rel for k in ("/items/", "/tier03/pipes/")):
        if "cistern" in low:
            return "machine", 12000, True
        if any(k in low for k in ("junction", "valve", "clockworkpump")):
            return "logistics", 5000, True
        if "pipe" in low:
            return "logistics", 5000, False
        return "item", 5000, False

    if any(k in low for k in EQUIPMENT_OR_ITEM_HINTS) and "mason" not in low and "stonebloomery" not in low and "stonecistern" not in low and "stoneworkbench" not in low and "stonefactory" not in low and "stonepowerpost" not in low and "dressedstoneframe" in low:
        return "item", 5000, False

    if any(
        k in low
        for k in (
            "bogiron",
            "brushwood",
            "conduitbraid",
            "copperingot",
            "copperwire",
            "cutstone",
            "handdredgerig",
            "architectsstaff",
            "woodcuttersaxe",
            "ironfittings",
            "ironrivets",
            "malachite",
            "roughfieldstone",
            "timberlogs",
            "timberplanks",
            "wroughtironingot",
            "wroughtironplate",
        )
    ):
        return "item", 5000, False

    if any(
        k in low
        for k in (
            "rollerbelt",
            "woodlift",
            "ironlift",
            "conveyorpole",
            "pipepole",
            "pipeline",
            "copperpipe",
            "powerpost",
            "splitter",
            "merger",
            "junction",
            "valve",
            "clockworkpump",
            "spirefoot",
            "spireleg",
            "factoryfoot",
            "factoryleg",
        )
    ):
        expects_ucx = not any(h in low for h in SPLINE_OR_HELPER_HINTS) and not low.endswith(("_bellow", "_mid", "_halfmid", "_top", "_bottom", "_shelf", "_head"))
        return "logistics", 5000, expects_ucx

    return "machine", 12000, True


def _extract_tier(rel_path: str) -> str:
    parts = Path(rel_path).parts
    for part in parts:
        if part.lower().startswith("tier"):
            return part.lower()
    return "unknown"


def _inspect_material(mat: bpy.types.Material | None) -> dict:
    if mat is None:
        return {"name": None, "is_shared": False, "missing_textures": [], "is_emissive": False}

    missing_tex: list[str] = []
    has_emission = "emberglow" in mat.name.lower()
    if mat.use_nodes and mat.node_tree:
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image is not None:
                img = node.image
                if img.source == "FILE" and img.packed_file is None and img.filepath:
                    resolved = bpy.path.abspath(img.filepath, library=img.library)
                    if not os.path.exists(resolved):
                        missing_tex.append(resolved)
            elif node.type == "BSDF_PRINCIPLED":
                em_str = node.inputs.get("Emission Strength")
                if em_str and float(em_str.default_value) > 0.1:
                    has_emission = True

    return {
        "name": mat.name,
        "is_shared": mat.name.startswith(("M_FF_", "MI_FF_")),
        "missing_textures": missing_tex,
        "is_emissive": has_emission,
    }


def _check_bmesh_stats(mesh_obj: bpy.types.Object) -> dict:
    me = mesh_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)

    non_manifold = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    zero_len_edges = sum(1 for e in bm.edges if e.calc_length() < 1e-5)
    degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    loose_verts = sum(1 for v in bm.verts if not v.link_edges)

    total_faces = max(len(bm.faces), 1)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)

    interior_edges = 0
    bevel_edges = 0
    raw_90_edges = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            interior_edges += 1
            deg = math.degrees(e.calc_face_angle(0.0))
            if 15.0 <= deg <= 68.0:
                bevel_edges += 1
            elif 85.0 <= deg <= 95.0:
                raw_90_edges += 1

    uv_layer = bm.loops.layers.uv[0] if len(bm.loops.layers.uv) > 0 else None
    zero_uv_faces = 0
    if uv_layer is not None:
        for f in bm.faces:
            loops = f.loops
            area2 = 0.0
            n_l = len(loops)
            for idx in range(n_l):
                u0, v0 = loops[idx][uv_layer].uv
                u1, v1 = loops[(idx + 1) % n_l][uv_layer].uv
                area2 += u0 * v1 - u1 * v0
            if abs(area2) * 0.5 < 1e-10:
                zero_uv_faces += 1

    bm.free()

    tris = sum(max(1, len(p.vertices) - 2) for p in me.polygons)
    smooth_polys = sum(1 for p in me.polygons if p.use_smooth)
    poly_count = max(len(me.polygons), 1)

    return {
        "verts": len(me.vertices),
        "polys": len(me.polygons),
        "tris": tris,
        "non_manifold_edges": non_manifold,
        "zero_length_edges": zero_len_edges,
        "degenerate_faces": degenerate_faces,
        "loose_verts": loose_verts,
        "ngon_ratio": round(ngons / total_faces, 3),
        "interior_edges": interior_edges,
        "bevel_edge_ratio": round(bevel_edges / max(interior_edges, 1), 3),
        "raw_90_edge_ratio": round(raw_90_edges / max(interior_edges, 1), 3),
        "has_custom_normals": bool(getattr(me, "has_custom_normals", False)),
        "smooth_ratio": round(smooth_polys / poly_count, 3),
        "uv_layers": len(me.uv_layers),
        "has_uv1_lightmap": len(me.uv_layers) >= 2,
        "zero_area_uv0_ratio": round(zero_uv_faces / total_faces, 3) if uv_layer is not None else 1.0,
        "color_attr_count": len(me.color_attributes),
    }


def _audit_single_blend(
    blend_path: Path,
    rel_path: str,
    manifest_meshes: dict[str, dict],
    manifest_icons: set[str],
) -> dict:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    bpy.context.view_layer.update()

    stem = blend_path.stem
    tier = _extract_tier(rel_path)
    category, budget, expects_ucx = _classify_asset(stem, rel_path)
    is_socket_only_helper = "vfxsockets" in stem.lower()

    export_col = bpy.data.collections.get("Export_Model")
    missing_export_model = export_col is None or len(export_col.objects) == 0

    col_objs = list(export_col.objects) if export_col is not None else [o for o in bpy.data.objects if o.name.startswith(("SM_", "UCX_", "SOCKET_"))]
    invalid_prefixes = [o.name for o in col_objs if not o.name.startswith(("SM_", "UCX_", "SOCKET_", "LOD_"))]
    unapplied_scale_objs = [o.name for o in col_objs if any(abs(s - 1.0) > 1e-3 for s in o.scale)]

    sm_all = [o for o in col_objs if o.type == "MESH" and o.name.startswith("SM_")]
    lod0_objs = [o for o in sm_all if o.name.endswith("_LOD0")]
    sm_objs = lod0_objs if lod0_objs else sm_all
    ucx_objs = [o for o in col_objs if o.type == "MESH" and o.name.startswith("UCX_")]
    socket_objs = [o for o in col_objs if o.name.startswith("SOCKET_")]

    no_sm_mesh = len(sm_objs) == 0
    primary_sm = sm_objs[0] if sm_objs else None
    mesh_name = primary_sm.name[:-5] if (primary_sm and primary_sm.name.endswith("_LOD0")) else (primary_sm.name if primary_sm else stem)

    # Aggregate geometry metrics across SM_* objects
    if sm_objs:
        per_sm = [_check_bmesh_stats(o) for o in sm_objs]
        verts = sum(s["verts"] for s in per_sm)
        polys = sum(s["polys"] for s in per_sm)
        tris = sum(s["tris"] for s in per_sm)
        non_manifold = sum(s["non_manifold_edges"] for s in per_sm)
        zero_len = sum(s["zero_length_edges"] for s in per_sm)
        degen = sum(s["degenerate_faces"] for s in per_sm)
        loose = sum(s["loose_verts"] for s in per_sm)
        interior_total = max(sum(s["interior_edges"] for s in per_sm), 1)
        bevel_ratio = round(sum(s["bevel_edge_ratio"] * s["interior_edges"] for s in per_sm) / interior_total, 3)
        raw90_ratio = round(sum(s["raw_90_edge_ratio"] * s["interior_edges"] for s in per_sm) / interior_total, 3)
        ngon_ratio = round(max(s["ngon_ratio"] for s in per_sm), 3)
        has_custom_normals = all(s["has_custom_normals"] for s in per_sm)
        smooth_ratio = round(min(s["smooth_ratio"] for s in per_sm), 3)
        uv_layers = min(s["uv_layers"] for s in per_sm)
        has_uv1 = all(s["has_uv1_lightmap"] for s in per_sm)
        zero_uv_ratio = round(max(s["zero_area_uv0_ratio"] for s in per_sm), 3)
        color_attr_count = min(s["color_attr_count"] for s in per_sm)

        mins = Vector((float("inf"), float("inf"), float("inf")))
        maxs = Vector((float("-inf"), float("-inf"), float("-inf")))
        for o in sm_objs:
            for c in o.bound_box:
                wc = o.matrix_world @ Vector(c)
                mins.x, mins.y, mins.z = min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)
                maxs.x, maxs.y, maxs.z = max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)
        size_xyz = [round(maxs[i] - mins[i], 3) for i in range(3)]
        min_xyz = [round(mins[i], 3) for i in range(3)]
        max_xyz = [round(maxs[i], 3) for i in range(3)]
    else:
        verts = polys = tris = non_manifold = zero_len = degen = loose = uv_layers = color_attr_count = 0
        bevel_ratio = raw90_ratio = ngon_ratio = smooth_ratio = 0.0
        zero_uv_ratio = 1.0
        has_custom_normals = False
        has_uv1 = False
        size_xyz = [0.0, 0.0, 0.0]
        min_xyz = [0.0, 0.0, 0.0]
        max_xyz = [0.0, 0.0, 0.0]

    # Material + Manifest verification
    mat_names: list[str] = []
    non_shared_mats: list[str] = []
    missing_tex_files: list[str] = []
    has_emissive = False
    has_metal = False
    for o in sm_objs:
        for slot in o.material_slots:
            minfo = _inspect_material(slot.material)
            mname = minfo["name"]
            if not mname:
                non_shared_mats.append("<EMPTY_SLOT>")
                continue
            if mname not in mat_names:
                mat_names.append(mname)
            if not minfo["is_shared"] and mname not in non_shared_mats:
                non_shared_mats.append(mname)
            missing_tex_files.extend(minfo["missing_textures"])
            if minfo["is_emissive"]:
                has_emissive = True
            if any(k in mname.lower() for k in ("iron", "brass", "copper", "steel")):
                has_metal = True

    manifest_entry = manifest_meshes.get(mesh_name) or manifest_meshes.get(stem)
    base_stem = stem[6:] if stem.startswith("SM_FF_") else stem
    is_icon_only_asset = (
        manifest_entry is None
        and category == "item"
        and (f"T_Icon_{base_stem}_512" in manifest_icons or f"T_Icon_{base_stem}_256" in manifest_icons)
    )
    in_manifest = (manifest_entry is not None) or is_icon_only_asset
    unmapped_manifest_mats: list[str] = []
    if manifest_entry is not None:
        manifest_mats = set(manifest_entry.get("materials", {}).keys())
        if manifest_mats:
            unmapped_manifest_mats = [m for m in mat_names if m not in manifest_mats]

    # UCX topology & naming
    bad_ucx: list[str] = []
    expected_ucx_prefix = f"UCX_{mesh_name}"
    for uo in ucx_objs:
        if not uo.name.startswith(expected_ucx_prefix):
            bad_ucx.append(f"{uo.name} (prefix != {expected_ucx_prefix})")
        ustats = _check_bmesh_stats(uo)
        if ustats["non_manifold_edges"] > 0 or ustats["degenerate_faces"] > 0:
            bad_ucx.append(f"{uo.name} (non_manifold={ustats['non_manifold_edges']}, degen={ustats['degenerate_faces']})")

    over_budget = tris > budget
    missing_ucx = expects_ucx and len(ucx_objs) == 0 and not is_socket_only_helper
    monochrome_hero = category in ("mega", "machine") and max(size_xyz) >= 2.0 and len(mat_names) <= 2 and not is_socket_only_helper

    # Deterministic AAA score & findings
    score = 100
    findings: list[str] = []
    has_critical = False

    if missing_export_model:
        score -= 35
        has_critical = True
        findings.append("CRIT: Missing or empty Export_Model collection")
    if no_sm_mesh:
        score -= 40
        has_critical = True
        findings.append("CRIT: No SM_* mesh inside Export_Model")
    if unapplied_scale_objs:
        score -= 25
        has_critical = True
        findings.append(f"CRIT: Non-unit scale on {', '.join(unapplied_scale_objs[:3])}")
    if invalid_prefixes:
        score -= 20
        has_critical = True
        findings.append(f"CRIT: Invalid object prefix inside Export_Model ({', '.join(invalid_prefixes[:3])})")
    if sm_objs and not has_uv1 and not is_socket_only_helper:
        score -= 25
        has_critical = True
        findings.append(f"CRIT: Missing UV1 Lightmap channel (uv_layers={uv_layers})")
    if over_budget:
        score -= 25
        has_critical = True
        findings.append(f"CRIT: Over poly budget ({tris} > {budget})")
    if not is_socket_only_helper and (not in_manifest or unmapped_manifest_mats):
        score -= 15
        has_critical = True
        if not in_manifest:
            findings.append("CRIT: Missing entry in ue_import_manifest.json")
        else:
            findings.append(f"CRIT: Unmapped manifest materials: {', '.join(unmapped_manifest_mats)}")

    if not is_socket_only_helper:
        if sm_objs and not has_custom_normals:
            score -= 10
            findings.append("Missing WeightedNormal / custom split normals")
        if raw90_ratio > 0.55 and bevel_ratio < 0.08:
            score -= 16
            findings.append(f"Blocky un-beveled geometry (90deg={raw90_ratio:.0%}, bevel={bevel_ratio:.0%})")
        elif raw90_ratio > 0.35 and bevel_ratio < 0.14:
            score -= 8
            findings.append(f"Low bevel edge coverage (90deg={raw90_ratio:.0%}, bevel={bevel_ratio:.0%})")
        if monochrome_hero:
            score -= 10
            findings.append(f"Low material variety for large hero ({len(mat_names)} mat slots, size={size_xyz})")
        if missing_ucx:
            score -= 12
            findings.append("Buildable lacks UCX_* convex collision hull")
        if bad_ucx:
            score -= 10
            findings.append(f"UCX issue: {'; '.join(bad_ucx[:2])}")
        if non_shared_mats:
            score -= 15
            findings.append(f"Non-shared material slot(s): {', '.join(non_shared_mats[:3])}")
        if missing_tex_files:
            score -= 15
            findings.append(f"Broken texture link(s): {len(missing_tex_files)}")
        if non_manifold > 0:
            score -= 6
            findings.append(f"Non-manifold edges ({non_manifold})")
        if degen > 0:
            score -= 5
            findings.append(f"Degenerate faces ({degen})")
        if loose > 0:
            score -= 4
            findings.append(f"Loose vertices ({loose})")
        if ngon_ratio > 0.08:
            score -= 6
            findings.append(f"High n-gon ratio ({ngon_ratio:.0%})")
        if zero_uv_ratio > 0.05:
            score -= 6
            findings.append(f"Zero-area UV0 faces ({zero_uv_ratio:.0%})")

    score = max(0, min(100, score))
    if has_critical or score < 62:
        grade = "D"
    elif score >= 90:
        grade = "A"
    elif score >= 78:
        grade = "B"
    else:
        grade = "C"

    return {
        "file": rel_path,
        "tier": tier,
        "mesh_name": mesh_name,
        "category": category,
        "budget_limit": budget,
        "grade": grade,
        "score": score,
        "has_critical": has_critical,
        "tris": tris,
        "verts": verts,
        "polys": polys,
        "size_xyz": size_xyz,
        "min_xyz": min_xyz,
        "max_xyz": max_xyz,
        "has_custom_normals": has_custom_normals,
        "smooth_ratio": smooth_ratio,
        "bevel_edge_ratio": bevel_ratio,
        "raw_90_edge_ratio": raw90_ratio,
        "ngon_ratio": ngon_ratio,
        "non_manifold_edges": non_manifold,
        "zero_length_edges": zero_len,
        "degenerate_faces": degen,
        "loose_verts": loose,
        "uv_layers": uv_layers,
        "has_uv1_lightmap": has_uv1,
        "zero_area_uv0_ratio": zero_uv_ratio,
        "color_attr_count": color_attr_count,
        "ucx_count": len(ucx_objs),
        "socket_count": len(socket_objs),
        "material_count": len(mat_names),
        "materials": mat_names,
        "has_metal_mat": has_metal,
        "has_emissive_mat": has_emissive,
        "in_manifest": in_manifest,
        "unmapped_manifest_mats": unmapped_manifest_mats,
        "findings": findings,
    }


def _write_markdown_summary(md_path: Path, report: dict) -> None:
    assets = report["assets"]
    tier_counts: dict[str, Counter] = {}
    issue_counts: Counter = Counter()

    for item in assets:
        t = item["tier"]
        tier_counts.setdefault(t, Counter())
        tier_counts[t][item["grade"]] += 1
        for f in item["findings"]:
            key = f.split("(")[0].strip()
            issue_counts[key] += 1

    overall = Counter(a["grade"] for a in assets)
    lines = [
        "# FantisFactory UE5 Mesh AAA Batch Audit Summary",
        "",
        f"- **Scanned `.blend` Assets:** `{len(assets)}`",
        f"- **Overall Grades:** `A={overall['A']}`, `B={overall['B']}`, `C={overall['C']}`, `D={overall['D']}`",
        f"- **Manifest Meshes Verified:** `{report['manifest_mesh_count']}`",
        "",
        "## Tier Breakdown",
        "",
        "| Tier | Total | Grade A | Grade B | Grade C | Grade D |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for t in sorted(tier_counts.keys()):
        c = tier_counts[t]
        tot = sum(c.values())
        lines.append(f"| `{t}` | {tot} | {c['A']} | {c['B']} | {c['C']} | {c['D']} |")

    lines.extend([
        "",
        "## Most Frequent Findings",
        "",
        "| Finding | Asset Count |",
        "| :--- | ---: |",
    ])
    for issue, cnt in issue_counts.most_common(15):
        lines.append(f"| {issue} | {cnt} |")

    worst = sorted(assets, key=lambda x: (x["grade"] != "D", x["score"], -x["tris"]))
    lines.extend([
        "",
        "## Priority Polish Backlog (Worst 25 First)",
        "",
        "| Grade | Score | Tier | Mesh | Cat | Tris / Limit | 90deg% / Bevel% | Mats | Findings |",
        "| :---: | ---: | :--- | :--- | :--- | ---: | ---: | ---: | :--- |",
    ])
    for item in worst[:25]:
        fstr = "; ".join(item["findings"][:3]) if item["findings"] else "Clean"
        lines.append(
            f"| **{item['grade']}** | {item['score']} | `{item['tier']}` | `{item['mesh_name']}` | `{item['category']}` "
            f"| {item['tris']} / {item['budget_limit']} | {item['raw_90_edge_ratio']:.0%} / {item['bevel_edge_ratio']:.0%} "
            f"| {item['material_count']} | {fstr} |"
        )

    lines.extend([
        "",
        "## Vertex Color & Shared Shader Readiness",
        f"- Meshes with baked Vertex-Color Contact AO (`color_attr_count > 0`): `{sum(1 for a in assets if a['color_attr_count'] > 0)} / {len(assets)}`",
        "",
    ])
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = _parse_args()
    in_path = Path(args.input)
    if not in_path.is_absolute():
        in_path = REPO_ROOT / in_path
    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        manifest_path = REPO_ROOT / manifest_path

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest_meshes = {m["name"]: m for m in manifest_data.get("meshes", []) if "name" in m}
    manifest_icons = {i["name"] for i in manifest_data.get("icons", []) if "name" in i}

    if in_path.is_file():
        blend_files = [in_path]
    else:
        blend_files = sorted(
            p for p in in_path.rglob("*.blend") if "templates" not in [x.lower() for x in p.parts]
        )

    results = []
    for bp in blend_files:
        try:
            rel = str(bp.relative_to(REPO_ROOT))
        except ValueError:
            rel = str(bp)
        results.append(_audit_single_blend(bp, rel, manifest_meshes, manifest_icons))

    report = {
        "input": str(in_path),
        "manifest": str(manifest_path),
        "manifest_mesh_count": len(manifest_meshes),
        "asset_count": len(results),
        "assets": results,
    }

    json_out = Path(args.json_out)
    if not json_out.is_absolute():
        json_out = REPO_ROOT / json_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_out = Path(args.md_out)
    if not md_out.is_absolute():
        md_out = REPO_ROOT / md_out
    _write_markdown_summary(md_out, report)

    counts = Counter(r["grade"] for r in results)
    print(
        f"UE5_AUDIT_OK: scanned={len(results)} A={counts['A']} B={counts['B']} C={counts['C']} D={counts['D']} "
        f"json={json_out} md={md_out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
