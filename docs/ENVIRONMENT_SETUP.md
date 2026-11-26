# FantisFactory — Environment Setup & Tooling Guide

This guide documents the complete working environment, modding binaries, CC0 asset packs, Blender 5.3.0 pipeline, and Unreal Engine 5.6.1-CSS build workflow configured at `/mnt/Workspace/Antigravity/fantisfactory`.

---

## 1. Software & Toolchain Inventory

| Component | Path / Command | Purpose |
| :--- | :--- | :--- |
| **Unreal Engine `5.6.1-CSS`** | `/mnt/Workspace/UnrealEngineCSS` | `Build.sh`, `RunUAT.sh`, headless `UnrealEditor-Cmd` asset cooking |
| **SML `3.12.0` (`CL517554`)** | `tools/reference/sml` | Shared Starter Project (`FactoryGame.uproject`, `Mods/FantisFactory` symlink) |
| **`msvc-wine`** | `/home/drakkhis/.local/share/msvc-wine` | Cross-compile Shipping `Win64` client & `WindowsServer` builds from Linux |
| **`ficsit-cli` (`v0.7.1`)** | `tools/bin/ficsit` | CLI mod installation & profile management |
| **`retoc` + `oo2core`** | `tools/bin/retoc` | Inspect/unpack UE5 `.utoc`/`.ucas` game asset containers |
| **`wwise-cli`** | `tools/bin/wwise-cli` | Wwise audio authoring/packaging for custom SFX |
| **SatisfactoryModManager** | `/usr/bin/SatisfactoryModManager` | GUI profile & mod testing |
| **Blender `5.3.0`** | `/usr/bin/blender` + `blender` MCP server | 3D modeling, UV lightmaps, collision (`UCX_*`), icon rendering |
| **Python `.venv` (`uv`)** | `.venv/bin/python` | `pillow`, `numpy`, `trimesh`, `pygltflib`, `requests`, `pyyaml`, `pydantic` |
| **ComfyUI** | `/mnt/Workspace/Comfy-Desktop` | Concept art & fantasy UI icon / emissive rune generation (`launch_comfyui.sh`) |
| **Google Drive CLI** | `gdrive` (`tools/sync_gdrive_docs.sh`) | Syncs roadmap & `TIER_00`–`TIER_09` workflow docs from Drive |

---

## 2. Syncing Docs & Querying Vanilla Satisfactory Data

```bash
# Re-sync roadmap and Tier 0-9 workflow specs from Google Drive
./tools/sync_gdrive_docs.sh

# Audit Tier 0-1 vanilla Satisfactory descriptors, machines, and schematics
.venv/bin/python tools/inspect_vanilla.py tier0-audit

# Search any vanilla class in CommunityResources/Docs/en-US.json
.venv/bin/python tools/inspect_vanilla.py search smelter --class FGBuildableManufacturer
```

---

## 3. CC0 Asset Packs & Unreal Engine Texture Packing

Curated CC0 textures, 3D prop kitbash models, and studio HDRI live under `assets/`:

```bash
# Re-download all 11 Poly Haven textures, 7 AmbientCG packs, 10 3D glTF models & HDRI
.venv/bin/python tools/download_asset_packs.py

# Pack all source textures into UE5-ready BaseColor + NormalDX + ORM sets
.venv/bin/python tools/pack_pbr_for_ue.py
```

Packed textures land in `assets/textures/ue_ready/<pack_id>/`:
- `T_<id>_BaseColor.png` (`sRGB = True`)
- `T_<id>_NormalDX.png` (`TC_Normalmap`, `sRGB = False`, DirectX `-Y` preserved)
- `T_<id>_ORM.png` (`TC_Masks`, `sRGB = False`: `R = AO`, `G = Roughness`, `B = Metallic`)

See [`docs/ASSET_PACKS_INVENTORY.md`](ASSET_PACKS_INVENTORY.md) for the full asset table.

---

## 4. Blender 5.3.0 Modeling & UE5 Asset Import Workflow

Starter template: [`assets/blender/templates/FantisFactory_UE5_Starter.blend`](../assets/blender/templates/FantisFactory_UE5_Starter.blend)
- Metric scale (`1.0` Blender meter = `100` UE centimeters on FBX import, `+X` forward, `+Z` up)
- `Reference_NonExport`: `REF_Pioneer_180cm` and `REF_Foundation_8x8x4m`
- `Studio_Icon_Rig`: isometric `512x512` transparent studio camera, 3-point lights, and HDRI world
- `Export_Model`: place `SM_*`, `UCX_*`, and `SOCKET_*` meshes here
- 7 asset-marked CC0 PBR materials (`M_FF_TimberPlanks`, `M_FF_RoughStone`, `M_FF_CastleBrick`, `M_FF_WroughtIron`, `M_FF_Copper`, `M_FF_Brass`, `M_FF_MithrilSteel`)
- Enabled Blender 5.3.0 modeling extensions: `node_wrangler`, `extra_mesh_objects`, `boltfactory`, `looptools`, `bool_tool`, `archimesh`, `sapling_tree_gen`, `f2`, and `mio3_uv` (plus `bl_ext.user_default.mcp`)

Toolkit commands:
```bash
# Regenerate starter template or register Blender Asset Library ("FantisFactory Assets")
blender --background --python tools/blender_ue_toolkit.py -- init-template
blender --background --python tools/blender_ue_toolkit.py -- register-asset-library

# Validate Export_Model naming, UV0+UV1, unit scale & export UE5 FBX
blender --background --python tools/blender_ue_toolkit.py -- validate-export <file.blend> <out.fbx>

# Render transparent 256x256 and 512x512 Build Menu PNG icons
blender --background --python tools/blender_ue_toolkit.py -- render-icon <file.blend> <out_256.png> <out_512.png>
```

To batch-import FBX meshes, PBR textures, and UI icons into `/FantisFactory/...` (`.uasset` inside `FantisFactory/Content/`):
```bash
# Validate manifest paths first
.venv/bin/python tools/ue_import_pipeline.py --validate-only --manifest <manifest.json>

# Execute inside headless UnrealEditor-Cmd
/mnt/Workspace/UnrealEngineCSS/Engine/Binaries/Linux/UnrealEditor-Cmd \
  /mnt/Workspace/Antigravity/SatisfactorySpaceElevatorMOD/tools/SatisfactoryModLoader/FactoryGame.uproject \
  -run=pythonscript -script=/mnt/Workspace/Antigravity/fantisfactory/tools/ue_import_pipeline.py \
  -- --manifest <manifest.json>
```

---

## 5. Build, Test, Package & Local Playtest

```bash
# Run pure C++20 progression core tests & Python tooling checks
./tools/run_tests.sh

# Compile FantisFactory inside FactoryEditor (Linux Development)
./tools/build_editor.sh

# Package multi-target Shipping release (Windows, WindowsServer, LinuxServer) -> dist/
./tools/package_release.sh

# Deploy packaged Windows build to Satisfactory/FactoryGame/Mods/FantisFactory
./tools/deploy_local.sh

# Run full workspace health check
./tools/check_env.sh
```
