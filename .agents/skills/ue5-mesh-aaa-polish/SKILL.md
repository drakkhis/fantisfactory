---
name: ue5-mesh-aaa-polish
description: >-
  Audits and upgrades FantisFactory / Unreal Engine 5 static meshes, buildings,
  logistics, vehicles, and props across Blender (.blend), FBX exports, and
  ue_import_manifest.json to AAA quality. Use when batch-auditing Tier 0-9 .blend
  assets, running 4-panel Cycles PBR look-dev contact sheets, refining bevels and
  WeightedNormal split normals, checking UV0/UV1/UCX/SOCKET hygiene, validating
  DirectX (-Y) normals, or planning Tier-by-Tier silhouette upgrades under the
  2-ShaderMap invariant.
---

# ue5-mesh-aaa-polish

Upgrades FantisFactory UE5 StaticMeshes (buildings, machines, logistics, pipes, vehicles, items, and equipment) from blocky/workbench-checked geometry to crisp AAA real-time game assets calibrated for Satisfactory (`UE 5.6.1-CSS`), DirectX PBR textures, `UCX_*` collision hulls, `SOCKET_*` mounts, and FantisFactory's strict **2-`ShaderMapHash`** budget.

> **Companion skills & precedence:** Always activate alongside [`fantisfactory-asset-pipeline`](../fantisfactory-asset-pipeline/SKILL.md), `blender-model-visual-polish`, and [`ue5-material-anti-tiling`](../ue5-material-anti-tiling/SKILL.md). **`fantisfactory-asset-pipeline` always takes strict precedence on engine contracts, vanilla proxy offsets, port coordinates, `SOCKET_*` transforms, and packaging/deploy gates.**

---

## Workflow (Stages 1–4)

### Stage 1 — Batch StaticMesh & Manifest Audit

Before opening individual files or tuning materials, scan `.blend` exports and validate them against `ue_import_manifest.json`:

```bash
/usr/bin/blender --background --python-exit-code 1 \
  --python .agents/skills/ue5-mesh-aaa-polish/scripts/audit_ue5_meshes.py -- \
  --input assets/blender \
  --manifest assets/packs/manifests/ue_import_manifest.json \
  --json-out build/aaa_audit/ue5_mesh_audit_report.json \
  --md-out build/aaa_audit/ue5_mesh_audit_summary.md
```

What Stage 1 catches automatically across all tiers (`tier00`–`tier09`, skipping `templates/`):
- **Export collection & prefix hygiene:** Verifies `Export_Model`, valid `SM_*` / `UCX_*` / `SOCKET_*` / `LOD_*` prefixes, `(1, 1, 1)` unit scale, and matching `UCX_<MeshName>*` convex hulls.
- **Silhouette & bevel fidelity:** Computes interior `15°–68°` bevel-edge ratio vs. un-beveled `85°–95°` raw 90° edges (`raw_90_edge_ratio`), plus n-gon ratio (`> 4` verts).
- **Split-normal & shading discipline:** Checks `has_custom_normals` (`WeightedNormal` / angle-split shading), smooth-polygon ratio, non-manifold edges, degenerate faces, and loose verts.
- **UV0 & UV1 Lightmap readiness:** Confirms `>= 2` UV channels (`UVMap` + `Lightmap`) and scans `UV0` for zero-area UV faces.
- **UE5 Manifest & 2-ShaderMap discipline:** Verifies every hero mesh and material slot maps cleanly to shared `M_FF_*` / `MI_FF_*` shaders in `ue_import_manifest.json` with valid texture files on disk.

Grades: `A` (`>= 90`), `B` (`78–89`), `C` (`62–77`), `D` (`< 62` or any critical failure such as missing `Export_Model`, missing `UV1`, unapplied scale, over poly budget, or unmapped manifest material).

---

### Stage 2 — 4-Panel Calibrated Cycles PBR Look-Dev Contact Sheet

Do **not** rely on flat Viewport/Workbench shading to judge PBR response. Run headless **Cycles (`AgX`)** look-dev with dynamic inverse-square light scaling across any item (`0.3 m`) or hero building (`16 m+`):

```bash
/usr/bin/blender --background --python \
  .agents/skills/ue5-mesh-aaa-polish/scripts/ue5_aaa_lookdev_check.py -- \
  --input assets/blender/tier00/SM_FF_StoneBloomery.blend \
  --out-dir build/aaa_audit/lookdev \
  --samples 20 \
  --res 512
```

Generates `<stem>_ue5_lookdev.png` (`2x2` contact sheet):
1. **Daylight 3/4:** Warm outdoor directional sun + sky bounce (exposes albedo contrast & shadow anchoring).
2. **Torch / Rim 3/4 (PBR Stress):** Warm accent key + cool specular rim against reflective world horizon strip (exposes plastic roughness, missing normal relief, or dim emissives).
3. **Rear 3/4:** Back/port inspection (checks conveyor/pipe hood clearance, ladder walls, and un-detailed rear facades).
4. **Hero Detail Close-Up:** Tighter framing on primary structural focal zone (checks bevel highlights, timber grain orientation, and metal trim crispness).

Inspect every `<stem>_ue5_lookdev.png` directly with `read_file`.

---

### Stage 3 — Geometry, Silhouette, Bevel & Vertex-Color Polish

Follow [`references/ue5-aaa-mesh-checklist.md`](./references/ue5-aaa-mesh-checklist.md) when upgrading Grade `C`/`D` assets or authoring new Tier 4–9 builds:
- Route boxes/frames through `mp.create_part(..., bevel_width=..., bevel_segments=1..2)` and beams through `mp.bm_beam(...)` (`FF_PRESERVE_UV` axis-aligned grain).
- Break large flat facades (`>= 2.0 m`) with secondary depth: stone plinth skirts, buttress pilasters, forged iron straps/rivets, mullioned ember windows, gauge bezels, pipe flanges, and timber framing.
- Apply `WeightedNormal` (`has_custom_normals == True`) and angle-split smoothing (`35°–45°`) so bevels never pillow-shade across flat faces.
- *(Optional future master-material upgrade)* Bake crevice **Contact AO (`R`)** + convex **Edge Wear (`G`)** into vertex colors at export time for zero extra `ShaderMapHash`es.

---

### Stage 4 — UE5 Manifest Validation, 2-ShaderMap Audit & Content Purity Gate

Before shipping any polished mesh:
1. Validate manifest: `.venv/bin/python tools/ue_import_pipeline.py --validate-only`
2. Import into UE5 cleanly (no `--manifest` override, `-run=pythonscript -script=...`).
3. Keep `FantisFactory/Content/` strictly pure (`.uasset` / `.umap` only).
4. Verify cooked `ShaderAssetInfo-FantisFactory-*.assetinfo.json` maintains **strictly `2` unique `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `VULKAN_SM5`, and `VULKAN_SM6`.

---

## References & Scripts
- [`references/ue5-aaa-mesh-checklist.md`](./references/ue5-aaa-mesh-checklist.md) — Poly budgets, bevel/normal hygiene, UV0/UV1, `UCX_*` collision, `SOCKET_*`, and origin preservation contracts.
- [`references/ue5-pbr-calibration.md`](./references/ue5-pbr-calibration.md) — UE5 `NormalDX` (`-Y`), `ORM` channel packing, surface reflectance targets, and 2-ShaderMap vertex-color AO spec.
- [`scripts/audit_ue5_meshes.py`](./scripts/audit_ue5_meshes.py) — Headless Blender batch auditor & priority backlog generator.
- [`scripts/ue5_aaa_lookdev_check.py`](./scripts/ue5_aaa_lookdev_check.py) — Scale-aware 4-panel Cycles PBR look-dev contact sheet renderer.
