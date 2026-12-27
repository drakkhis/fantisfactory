# FantisFactory — Build, Verification & Local Deployment Rules

Always read `AGENTS.md` and `.agents/skills/fantisfactory-asset-pipeline/SKILL.md` (Section 6) before authoring, importing, or building changes in `/mnt/Workspace/Antigravity/fantisfactory`.

## Build & Local Playtest Pipeline (Run in Exact Order)

### 1. UE5 Asset Import (Required Whenever `.fbx`, Icon `.png`, Texture, or Material Changes)
- Validate the master manifest first:
  ```bash
  .venv/bin/python tools/ue_import_pipeline.py --validate-only
  ```
- Import changed assets via headless `UnrealEditor-Cmd` (for faster partial imports, generate a temporary manifest outside the repo with `"materials": []`, resolve every short material target name in each mesh's `"materials"` dict to its full `/FantisFactory/...` UE path so non-default folders like `MI_FF_WoodRollerBelt_Mk1`, `MI_FF_IronRollerBelt_Mk2`, and `MI_FF_PneumaticTube_Glass` load cleanly, and ALWAYS include `"save_dirs": [...]` listing only the modified UE destination folders — e.g. `["/FantisFactory/MAM/Meshes", "/FantisFactory/MAM/Icons"]` — because omitting `"save_dirs"` makes `tools/ue_import_pipeline.py` fall back to `save_directory("/FantisFactory", only_if_is_dirty=False)` and re-save 1,700+ unrelated `.uasset` files):
  ```bash
  source tools/env.sh
  FANTIS_UE_MANIFEST=<manifest.json> \
    "${UE_EDITOR_CMD}" "${UPROJECT}" \
    -DisablePlugins=LaserPointer -unattended -nop4 -nosplash -NullRHI \
    -run=pythonscript -script="${REPO_ROOT}/tools/ue_import_pipeline.py" \
    -- --manifest <manifest.json>
  ```
- Verify `FantisFactory/Content/` stays strictly pure (`.uasset` and `.umap` files only — zero `.png`, `.fbx`, `.md`, or temp files):
  ```bash
  test -z "$(find FantisFactory/Content -type f ! -name '*.uasset' ! -name '*.umap')"
  ```

### 2. Tests, Icon Parity, Editor Compile & Release Packaging
```bash
./tools/run_tests.sh
.venv/bin/python tools/normalize_icons.py --audit --no-qa   # must report violations=0
./tools/build_editor.sh                                    # Linux FactoryEditor C++ compile
./tools/package_release.sh                                 # Shipping Win64 + Win64Server + LinuxServer -> dist/
```

### 3. Shipping Verification Gates
1. **Strictly 5 Cooked `ShaderMapHash`es & 0 Shader Compile Errors:**
   Verify all 4 cooked Windows assetinfo files under `FantisFactory/Saved/Cooked/Windows/FactoryGame/Mods/FantisFactory/Metadata/ShaderLibrarySource/ShaderAssetInfo-FantisFactory-*.assetinfo.json` (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`) have strictly `len(data["ShaderCodeToAssets"]) == 5` and zero shader errors in the package log.
2. **Zero Win64 MSVC `adjustor{` Hook Thunks:**
   Confirm every PDB in `FantisFactory/Binaries/Win64/*.pdb` reports `0` matches for `strings "$pdb" | grep -E "Fantis|FF" | grep -c "adjustor{"`.

### 4. Local Playtest Deployment & Environment Check
```bash
./tools/deploy_local.sh
./tools/check_env.sh   # must end with: ALL CHECKS PASSED.
```

`./tools/deploy_local.sh` automatically extracts `dist/FantisFactory-Windows.zip` into both local playtest targets (and syncs sibling `HudItemTooltips` when present):
- **SatisSwap testing profile:** `/home/drakkhis/.local/share/SatisSwap/profiles/FanyisFactory Testing/FantisFactory`
- **Steam game `Mods/` folder:** `/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/FactoryGame/Mods/FantisFactory`

## Non-Negotiable Guardrails
- Never modify SML core files or sibling mod symlinks inside `tools/reference/sml`.
- Never place non-`.uasset`/`.umap` files inside `FantisFactory/Content/`.
- Never run `ficsit apply` (conflicts with SatisSwap `1.2.5`/`1.2.6` profile syncing).
- Do NOT bump `FantisFactory/FantisFactory.uplugin`, commit, push, upload to `ficsit.app`, or post to Discord unless explicitly asked.
- **Skip Git LFS on GitHub for now:** When explicitly asked to push to `origin`, always use `GIT_LFS_SKIP_PUSH=1 git push ...` (or `git push --no-verify ...`) and never run `git lfs push`, `git lfs pull`, or `git lfs fetch` against `origin`. Keep `.gitattributes` and local `.git/lfs/objects/` intact on disk, and distribute compiled `.smod` / `*Server.zip` releases via GitHub Releases.
