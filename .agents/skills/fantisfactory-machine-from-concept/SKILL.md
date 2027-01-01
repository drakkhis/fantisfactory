---
name: fantisfactory-machine-from-concept
description: >-
  Complete 1-machine-at-a-time end-to-end production runbook for FantisFactory
  (Satisfactory 1.2+, UE 5.6.1-CSS, SML 3.12.1): takes a machine name from
  concept art generation (via image-generator and Tier lore) or an
  exact-dimension Blender blockout through headless ComfyUI REST API
  execution (Qwen Image 2.1 Clay -> Direct3D-V3 -> UltraTex PBR), Blender
  Cycles high-to-low DirectX baking, procedural port/hood/socket assembly,
  icon normalization, UE5 manifest import, C++ registration, cooked
  5-ShaderMapHash verification, and local playtest deployment. Use this skill
  whenever building, reskinning, or prototyping a single FantisFactory machine
  from name/concept to in-game.
---

# FantisFactory Single-Machine Concept-to-In-Game Pipeline

> **Companion skills & strict precedence:** Always respect [`fantisfactory-asset-pipeline`](../fantisfactory-asset-pipeline/SKILL.md) (UE5 contracts, SCS coordinates, 5-`ShaderMapHash` rule, packaging/deploy) alongside [`ue5-mesh-aaa-polish`](../ue5-mesh-aaa-polish/SKILL.md), [`ue5-material-anti-tiling`](../ue5-material-anti-tiling/SKILL.md), and global `blender-model-visual-polish`. Run **one machine at a time** cleanly from Phase 0 to Phase 9.

---

## Helper Scripts & References

- **Phase 0 Inspector:** [`scripts/inspect_target_machine.py`](./scripts/inspect_target_machine.py)
- **Phase 2 Headless ComfyUI API Runner:** [`scripts/run_comfy_machine_pipeline.py`](./scripts/run_comfy_machine_pipeline.py)
- **Phase 3 Cycles High→Low Baker:** [`scripts/bake_direct3d_pbr_maps.py`](./scripts/bake_direct3d_pbr_maps.py)
- **Phase 8 Verification Gate:** [`scripts/audit_single_machine.py`](./scripts/audit_single_machine.py)
- **Concept Prompting & ComfyUI Guide:** [`references/comfyui-blockout-vs-concept-guide.md`](./references/comfyui-blockout-vs-concept-guide.md)
- **Code & Manifest Templates:** [`references/phase-details-and-templates.md`](./references/phase-details-and-templates.md)

---

## Phase 0 — Vanilla Target & UE5 SCS Coordinate Contract

Inspect offline bounds/ports first, then verify SCS parent-space (`RootComponent` vs `FGColoredInstanceMeshProxy`) in headless UE5:

```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/inspect_target_machine.py \
  <Build_TargetClass_C> \
  --write-ue-probe /tmp/probe_<machine_slug>.py

source tools/env.sh && "${UE_EDITOR_CMD}" "${UPROJECT}" \
  -DisablePlugins=LaserPointer -unattended -nop4 -nosplash -NullRHI \
  -run=pythonscript -script=/tmp/probe_<machine_slug>.py
```

**Exit Gate:** Recorded exact target `X × Y × Z` meters, `FGColoredInstanceMeshProxy` offset/rotation, every `Input*`/`Output*`/`Pipe*`/`Power*`/Indicator parent component, `foot_01..0N` socket names, VAT/LW meshes to hide, and whether `mDecoratorClass` has `FogPlane`s. *(For a brand-new C++ machine without a vanilla counterpart, define your own target footprint & ports in meters on an `8×8 m` foundation grid.)*

---

## Phase 1 — Concept Art Generation & Optional Blender Blockout

### Phase 1A — Concept Image (with User Approval Gate)
If the user gave only a machine name (or no clean studio image yet):
1. Read the machine's Tier art direction & lore (`docs/ART_DIRECTION_T0_T2.md`, `docs/TIER_XX_WORKFLOW.md`).
2. Invoke **`image-generator`** using the **Concept Art Prompt Template** in [`references/comfyui-blockout-vs-concept-guide.md`](./references/comfyui-blockout-vs-concept-guide.md) (elevated 3/4 view, isolated single machine on a pure neutral/white studio backdrop, exact Tier materials, matching port layout, **zero text, arrows, or dimension labels**).
3. Save to `assets/concepts/<tier>/<machine_slug>_concept.png` and inspect via `read_file`.
4. **Pause for quick user approval** of the concept silhouette before spending GPU minutes on 3D generation (skip pausing only if the user explicitly asked for autonomous non-stop execution).

### Phase 1B — Optional Exact-Dimension Blockout (`--coarse blockout`)
For multi-port machines (`Assembler`, `Manufacturer`, `Foundry`, `Refinery`) where conveyor/pipe bay spacing must lock tightly to Phase 0 coordinates:
- Author a quick Blender primitive blockout at exact target meters (`Z = 0` ground), export `.glb` via `bpy.ops.export_scene.gltf(..., export_format="GLB")` (default Y-up matches Direct3D-V3), and save as `pipeline/ai_refinement/blockouts/<machine_slug>_blockout.glb`.

**Exit Gate:** Approved clean `assets/concepts/<tier>/<machine_slug>_concept.png` with zero dimension text/arrows (plus optional `_blockout.glb`).

---

## Phase 2 — Headless ComfyUI 3D Sculpt & 50k UltraTex Dual-Pass PBR

Validate or run **Clay Render -> `/free` -> Coarse Mesh + Direct3D-V3 (2M) -> 50k QEM Decimate (sharp edges preserved) + UltraTex PBR -> `/free`** automatically via ComfyUI's REST API:

```bash
# Optional health/model check (zero GPU usage):
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py --validate-only

# Run Path A (TRELLIS.2 hard-surface default) or Path B (Exact Blender Blockout):
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <machine_slug> \
  --concept assets/concepts/<tier>/<machine_slug>_concept.png \
  --coarse trellis2 \
  --tex-faces 50000
# Or for Blockout-first: replace `--coarse trellis2` with `--coarse blockout --blockout pipeline/ai_refinement/blockouts/<machine_slug>_blockout.glb`
```

- Uses **`--tex-faces 50000`** with sharp-edge QEM weights (`line_quadric_weight=1.0`, `feature_edge_quadric_weight=2.0`) so UltraTex unwraps and paints crisp 2K PBR onto intact gears, filigree cages, and thin pipes (crushing `2M -> 10k` *before* UltraTex destroys thin details!).
- Unloads Qwen Image 2.1 (`POST /free`) between Clay and 3D stages and unloads Direct3D-V3/UltraTex afterward to prevent `systemd-oomd` RAM exhaustion.
- Saves exact artifact paths into `pipeline/ai_refinement/temp/<machine_slug>_comfy_outputs.json` and prints the Phase 3 command.
- *(Manual UI inspection fallback: `07_Clay_Image.json`, `08_FantisFactory_PBR.json`, and `09_FantisFactory_Blockout_PBR.json` remain in ComfyUI under `Direct3D-V3-Linux/`.)*

**Exit Gate:** `clay_png`, `highpoly_glb` (`2M`), `textured_glb` (`50k`), `basecolor_png`, `roughness_png`, and `metallic_png` written under `/mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/output/FantisFactory/<machine_slug>/` and ComfyUI `/free` completed.

---

## Phase 3 — Headless Blender Decimate + Cycles High→Low Bake

In Blender `5.3.0`, Collapse-decimate a clean copy of the `2M` sculpt down to the asset's LOD0 target (**`40,000–50,000` tris** High-Poly Hero Tier for hero vehicles, Keep/Spire landmarks, and centerpiece Direct3D-V3 sculpts with UE5 auto-LODs; **`25,000` tris** for intricate gear/cage/pipe hero machines matching vanilla Satisfactory `21.8k–44.5k`; **`12,000` tris** for simple boxy buildings; **`5,000` tris** for spammable props/logistics), bake **`NormalDX (-Y)` + `AO` from `2M`**, transfer **`BaseColor` + `Roughness` (`0.25` min floor) + `Metallic` from the pristine `50k` UltraTex mesh**, add `UV1 Lightmap` + white `Col`, and render an HDRI QA check:

```bash
/usr/bin/blender --background --python-exit-code 1 --python \
  .agents/skills/fantisfactory-machine-from-concept/scripts/bake_direct3d_pbr_maps.py -- \
  --high <highpoly_glb from Phase 2> \
  --textured <textured_glb from Phase 2> \
  --basecolor <basecolor_png> --roughness <roughness_png> --metallic <metallic_png> \
  --target-faces 25000 \
  --out-tex-dir assets/textures/custom/<machine_slug> \
  --tex-prefix T_FF_<AssetName> \
  --mat-name M_FF_<AssetName> \
  --out-blend pipeline/ai_refinement/clean_retopo/<machine_slug>_baked.blend \
  --qa-render assets/qa_renders/QA_<machine_slug>_baked.png
```

**Exit Gate:** `T_FF_<AssetName>_{BaseColor,NormalDX,ORM}.png` written (`2048×2048`); inspect `QA_<machine_slug>_baked.png` via `read_file`; `<machine_slug>_baked.blend` has `LowMesh` in `Export_Model` with `UVMap`, `Lightmap`, and white `Col` `BYTE_COLOR`.

---

## Phase 4 — Blender Sizing, Ports, Sockets, Collisions & FBX Export

Create and run `tools/models/build_<tier>_<machine_slug>.py` using the template in [`references/phase-details-and-templates.md`](./references/phase-details-and-templates.md):
1. Import vanilla `REF_Vanilla_*` wireframe inside `Reference_NonExport`, scale `LowMesh` to exact Phase 0 footprint, and ground bottom at `Z = 0`.
2. Add procedural hardware using `mesh_primitives.py` (**Box-UV each new procedural piece *before* joining so UltraTex `UVMap` is NEVER overwritten!**):
   - Conveyor hoods (`1.88 m` clear width, `Z = 0.80..1.98 m`, `10–14 cm` port overlap) + `mp.add_port_void_plane(...)` (`0.32–1.15 m` inside mouth).
   - Pipe flanges + `mp.add_pipe_port_void_disc(...)` with `>= 0.15 m` clear approach corridor.
   - Power mast/insulator centered at exact verified `Power*` coord (mesh-local if parented to `FGColoredInstanceMeshProxy`), plus production indicator L-bracket.
3. **Collisions & Sockets ("Rigging" Note):** Standard FantisFactory machines are StaticMeshes (`SM_FF_*`, no skeletal armature): attach convex **`UCX_<SM_Name>_01..N`** collision hulls, **`SOCKET_foot_01..0N`** empties (`Z = +1.00 m`) if `UFGFactoryLegsComponent` exists, and crown-only VFX/audio **`SOCKET_*`** empties. If a machine requires animated moving parts (windmill sails, waterwheels, flywheels), author those as separate sub-meshes or custom C++ components rather than skinning the AI shell.
4. Export via `toolkit.cmd_validate_export(OUT_BLEND, OUT_FBX)` (also runs `zfighting_fix.resolve_zfighting`) and generate icons + 3-angle `QA_*.png` sheet (`mp.render_qa_sheet`). *(Export a `2 cm` buried `<SM_Name>_VfxSockets.fbx` if suppressing/relocating vanilla VAT VFX.)*

**Exit Gate:** Total tris within tier/complexity target (`<= 50,000` High-Poly Hero vehicles/Direct3D-V3 heroes / `<= 28,000` intricate hero machines / `<= 12,000` simple machines / `<= 5,000` spammable props), `validate-export` exits `0`, `Export_Model` contains only `SM_*`, `UCX_*`, `SOCKET_*`, `LOD_*`.

---

## Phase 5 — Visual QA & Icon Parity Gate

1. Run `.venv/bin/python tools/normalize_icons.py --audit` (and `--batch-blender --normalize-remaining --audit` if the new icon falls outside `0.89–0.95` fill or clips an edge).
2. Inspect both `assets/exports/<tier>/icons/T_Icon_<AssetName>_512.png` and `assets/qa_renders/QA_<SM_Name>.png` directly with `read_file`. Check:
   - Belts/pipes align cleanly with hoods/flanges and clear plinths/stairs.
   - Zero Z-fighting, zero bright flat port backs (`M_FF_PortVoid` dark inside), no floating power insulator or indicator bracket.
   - Crisp metallic vs matte response and uninverted DirectX normal bevels.

**Exit Gate:** `normalize_icons.py --audit` passes and visual inspection shows zero geometry, clipping, or material defects.

---

## Phase 6 — UE5 Partial Manifest Test Import (Strict 5-`ShaderMapHash` Invariant)

1. Author a single-machine partial manifest `build/manifest_<machine_slug>.json` from the template in [`references/phase-details-and-templates.md`](./references/phase-details-and-templates.md) (`"shared_macro_texture"` set; all `MacroColorStrength` / `MacroRoughnessStrength` / `Distance*` = `0.0` on unique UV atlases; route meshes/materials to `/FantisFactory/...`, icons to `/FantisFactoryIcons/<Tier>/Icons`, audio to `/FantisFactoryMedia/Audio/...`, and fauna to `/FantisFactoryFauna/Creatures/...`).
2. Validate & import into UE5 (`UnrealEditor-Cmd` + `-DisablePlugins=LaserPointer` + `FANTIS_UE_MANIFEST=...`):
   ```bash
   .venv/bin/python tools/ue_import_pipeline.py --validate-only --manifest build/manifest_<machine_slug>.json
   source tools/env.sh && FANTIS_UE_MANIFEST="${REPO_ROOT}/build/manifest_<machine_slug>.json" \
     "${UE_EDITOR_CMD}" "${UPROJECT}" -DisablePlugins=LaserPointer \
     -unattended -nop4 -nosplash -NullRHI -run=pythonscript -script="${REPO_ROOT}/tools/ue_import_pipeline.py"
   ```
3. Once clean, merge the entries into `assets/packs/manifests/ue_import_manifest.json` and run `.venv/bin/python tools/ue_import_pipeline.py --validate-only`.

**Exit Gate:** Zero errors in UE5 import; mesh/material `.uasset`s exist under `FantisFactory/Content/` and icon `.uasset`s under `FantisFactoryIcons/Content/`; `Content/` across all 4 plugins (`FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`, `FantisFactoryFauna`) remains strictly `.uasset`/`.umap` only.

---

## Phase 7 — C++ Wiring (`FantisVisualPatcher.cpp` or Custom Buildable)

Wire the imported `/FantisFactory/...` mesh & `/FantisFactoryIcons/...` icons (and `/FantisFactoryMedia/Audio/...` if any) in C++ (see templates in [`references/phase-details-and-templates.md`](./references/phase-details-and-templates.md)):
- **Vanilla visual overhaul:** Add an `FFantisVisualOverride` block in `FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp` (`bSuppressDecoratorFogPlanes = true`, `HideVanillaMeshNames`, `HiddenVfxProxyMeshPath`, relocated indicator/chimney VFX if needed).
- **New custom buildable:** Add `AFGBuildable*` subclass + register descriptor/recipe/schematic in `FantisFactoryContent.cpp` & `FantisProgressionContent.cpp`; root dynamic CDO assets with `FFantisFactoryModule::KeepAssetAlive(...)`.

**Exit Gate:** `./tools/run_tests.sh` and `./tools/build_editor.sh` pass with 0 errors/warnings.

---

## Phase 8 — Package, Audit & Deploy Locally

1. Run single-machine audit before packaging:
   ```bash
   .venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/audit_single_machine.py \
     --mesh <SM_FF_Name> --tier <tierXX> --mat <M_FF_Name> --icon <T_Icon_Base>
   ```
2. Build & cook Windows/Linux Shipping release (plus updated companion packs if icons/audio/fauna were added):
   `./tools/package_asset_packs.sh --icons` *(or `--media`, `--fauna`, `--all` if those packs changed)*
   `./tools/package_release.sh`
3. Re-run audit with **`--check-cooked`** to confirm **strictly 5 unique `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`:
   ```bash
   .venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/audit_single_machine.py \
     --mesh <SM_FF_Name> --tier <tierXX> --mat <M_FF_Name> --icon <T_Icon_Base> --check-cooked
   ```
4. Deploy locally & run full env gate:
   `./tools/deploy_local.sh && ./tools/check_env.sh`

**Exit Gate:** `audit_single_machine.py --check-cooked` reports `0 FAIL` (strictly 5 `ShaderMapHash`es across all 4 cooked formats) and `./tools/check_env.sh` outputs `ALL CHECKS PASSED.`.

- **Git / GitHub Push Note (Skip LFS for Now):** If explicitly asked to commit and push afterward, always bypass Git LFS uploads (`GIT_LFS_SKIP_PUSH=1 git push ...` or `git push --no-verify ...`; never run `git lfs push`/`pull`/`fetch` against `origin`), keep `.gitattributes` and local `.git/lfs/objects/` intact, and publish compiled `.smod`/`*Server.zip` builds via GitHub Releases.

---

## Phase 9 — In-Game Playtest Verification

Launch Satisfactory with the `FanyisFactory Testing` profile and walk through the 4-part checklist in [`references/phase-details-and-templates.md`](./references/phase-details-and-templates.md) (flat + sloped placement/legs, belts/pipes + `M_FF_PortVoid` + clearances, power wire + indicator + VFX + save/reload, Customizer color gun + flashlight normals + collision).
