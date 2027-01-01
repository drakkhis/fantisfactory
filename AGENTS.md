# FantisFactory — Workspace Rules & Modding Context

**FantisFactory** is a total progression and visual overhaul mod for **Satisfactory `1.2+`** built on **Satisfactory Mod Loader (`SML ^3.12.1`)** and **Unreal Engine `5.6.1-CSS`** (`C++20` + cooked UE5 assets). It transforms Satisfactory across **10 Tiers (Tiers 0–9, 50 sequential steps)** from Medieval Timber & Wrought Iron through Steampunk & Alchemy into High Arcane & Celestial Magic.

Authoritative design & workflow files synced from Google Drive (`18P1IftwCWoui_ztvUtbNm8K4nDyjZCs8`):
- Master Roadmap: [`docs/PROJECT_MASTER_ROADMAP.md`](docs/PROJECT_MASTER_ROADMAP.md)
- Tier Workflows: [`docs/TIER_00_WORKFLOW.md`](docs/TIER_00_WORKFLOW.md) through [`docs/TIER_09_WORKFLOW.md`](docs/TIER_09_WORKFLOW.md)

---

## 1. Verified Local Environment & Paths

- **Workspace Root:** `/mnt/Workspace/Antigravity/fantisfactory`
- **Plugin Roots (4-Plugin Split — Hidden SMR Dependencies):**
  - Core mod (`C++20`, buildings/items/character meshes, materials, `FF_IconLibrary`, logo MIs): `/mnt/Workspace/Antigravity/fantisfactory/FantisFactory` (`/FantisFactory/...`)
  - Hidden media pack (`Content/Audio/*`, `Movies/IntroFrames/*.jpg`, 0 shaders, `RequiredOnRemote: false`): `/mnt/Workspace/Antigravity/fantisfactory/FantisFactoryMedia` (`/FantisFactoryMedia/...`)
  - Hidden icons & UI pack (`{Tier00..09,Shop,MAM}/Icons`, `Tier00/UI`, `UI/{IconsHC,IconsMono,Slides,Theme}`, 0 shaders, `RequiredOnRemote: false`): `/mnt/Workspace/Antigravity/fantisfactory/FantisFactoryIcons` (`/FantisFactoryIcons/...`)
  - Hidden fauna pack (`Content/Creatures/*` skeletal meshes, animations, physics hitboxes, biome MIs on vanilla `MM_Creature`, 0 shaders, `RequiredOnRemote: true`): `/mnt/Workspace/Antigravity/fantisfactory/FantisFactoryFauna` (`/FantisFactoryFauna/...`)
- **Unreal Engine `5.6.1-CSS`:** `/mnt/Workspace/UnrealEngineCSS` (`Build.sh`, `RunUAT.sh`, `UnrealEditor-Cmd`)
- **Shared SML Starter Project (`SML 3.12.1`, `CL520140`):**
  - `/mnt/Workspace/Antigravity/SatisfactorySpaceElevatorMOD/tools/SatisfactoryModLoader` (symlinked at `tools/reference/sml`)
  - Plugins symlinked at `tools/reference/sml/Mods/{FantisFactory,FantisFactoryMedia,FantisFactoryIcons,FantisFactoryFauna}` -> workspace plugin directories
  - **Rule:** Never alter sibling mod symlinks or SML core files inside the shared Starter Project.
- **Windows Cross-Compilation (`msvc-wine`):** `/home/drakkhis/.local/share/msvc-wine` (`UE_WINE_MSVC`, Wine `s:` drive mapped to `SML_ROOT`)
- **Satisfactory Game & Community Resources:** `/mnt/Games/SteamLibrary/steamapps/common/Satisfactory`
  - Vanilla JSON catalog: `CommunityResources/Docs/en-US.json` (UTF-16LE with BOM)
  - Inspection CLI: `.venv/bin/python tools/inspect_vanilla.py tier0-audit`
- **Local Playtest & Dedicated Server Mod Install Targets (always run `./tools/deploy_local.sh` after every mod change — deploys `FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`, `FantisFactoryFauna`, and `HudItemTooltips` locally AND syncs all 4 `LinuxServer` packs + restarts the dedicated server):**
  - Primary SatisSwap testing profile: `/home/drakkhis/.local/share/SatisSwap/profiles/FanyisFactory Testing/`
  - Live game `Mods/` folder (when present): `/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/FactoryGame/Mods/`
  - Remote Linux Dedicated Server (`LinuxServer` builds, user systemd unit `satisfactory.service`): `drakkhis@192.168.50.187:/home/drakkhis/SatisfactoryDedicatedServer/FactoryGame/Mods/` (pass `--no-server` only to skip remote sync)
- **Modding CLI Tools (`tools/bin/`):** `ficsit`, `retoc` (+ `liboo2corelinux64.so.9`), `wwise-cli`, plus `/usr/bin/SatisfactoryModManager`
- **3D Modeling & Textures:** Blender `5.3.0` (`/usr/bin/blender`, `tools/blender_ue_toolkit.py`), CC0 PBR & prop packs (`assets/textures/ue_ready/`, `assets/packs/polyhaven_models/`), and ComfyUI (`/mnt/Workspace/Comfy-Desktop`).

---

## 2. Execution Strategy — Vertical Slice & 50-Step Dependency Order

1. **Vertical Slice First:** Complete and validate **Tiers 0–1 (Steps 0.1–1.5)** in-game (fuel-free Woodcutter's Axe, Timber Planks build costs, Mk.1 Wooden Rollers, Hearth Burner, Stone Bloomery, Timber Sawmill, and Spire Phase 1 foundation) before scaling to Tiers 2–9.
2. **Strict 5-Step Per-Tier Data Dependency Order:**
   1. `Step X.1` — Resources (`UFGResourceDescriptor`)
   2. `Step X.2` — Items & Equipment (`UFGItemDescriptor`, `AFGEquipment`)
   3. `Step X.3` — Machines (`UFGBuildableManufacturer`, `UFGBuildableGenerator`, etc.)
   4. `Step X.4` — Belts, Pipes & Logistics (`AFGBuildableConveyorBelt`, lifts, poles, pipes)
   5. `Step X.5` — Recipes & Milestones (`UFGRecipe`, `UFGSchematic`, Spire phases)
3. **Wood Progression Invariant:** Tiers 0–1 depend on manual Timber harvesting (`RequiresManualWoodGathering`); Tiers 2–3 transition to stone/iron/brass; Tier 4 restores infinite automated wood via `Recipe_ConjuredTimber` (`HasAutomatedWoodRecipe`).

---

## 3. Strict Coding & Asset Rules for Agents

1. **Always Inspect Local Headers First:**
   - Read actual Satisfactory and SML headers under `tools/reference/sml/Source/FactoryGame/Public/` and `tools/reference/sml/Mods/SML/Source/SML/Public/` before writing `#include`s or hooking APIs. Never guess class names or asset paths.
2. **Keep the 4-Plugin Asset Split & `Content/` Purity Strict (Under 1 GB SMR Cap):**
   - **Never** import new icons, UI slides/themes, audio, intro movies, or creature meshes/animations into `FantisFactory/Content/`. Route assets strictly by plugin ownership:
     - **`FantisFactory`** (`/FantisFactory/...`): C++ runtime, building/item/character Static & Skeletal Meshes, Materials & PBR Textures (`5` `ShaderMapHash`es), `UI/IconLibrary/FF_IconLibrary.uasset` (stays in main mod to avoid circular `/Script/FantisFactory` dependencies), and `UI/MI_FF_UI_*Logo` + `UI/Textures/`.
     - **`FantisFactoryMedia`** (`/FantisFactoryMedia/...`, content-only hidden SMR dependency, `0` shaders, `RequiredOnRemote: false`): `Content/Audio/{VO,Boombox,SFX}` and `Movies/IntroFrames/*.jpg`.
     - **`FantisFactoryIcons`** (`/FantisFactoryIcons/...`, content-only hidden SMR dependency, `0` shaders, `RequiredOnRemote: false`): `Content/{Tier00..09,Shop,MAM}/Icons`, `Content/Tier00/UI`, and `Content/UI/{IconsHC,IconsMono,Slides,Theme}`.
     - **`FantisFactoryFauna`** (`/FantisFactoryFauna/...`, content-only hidden SMR dependency, `0` shaders, `RequiredOnRemote: true`): `Content/Creatures/*` (Sky Dragons, Cyclops, Drakes, Hydras, and future fantasy fauna meshes, skeletons, physics assets, animations, and `MM_Creature` biome MIs).
   - Whenever adding/modifying assets in `FantisFactoryMedia`, `FantisFactoryIcons`, or `FantisFactoryFauna`, run `./tools/package_asset_packs.sh [--media|--icons|--fauna|--all]` before `./tools/deploy_local.sh` (only bump & re-upload a companion `.smod` on `ficsit.app` when that pack's assets actually changed; keep all companion packs `0` shaders).
   - Only valid Unreal `.uasset` / `.umap` files cooked/imported by Unreal Editor may reside under `Content/` of **all 4 plugins** (`FantisFactory/Content/`, `FantisFactoryMedia/Content/`, `FantisFactoryIcons/Content/`, `FantisFactoryFauna/Content/`). Never put `.gitkeep`, `.md`, `.png`, or `.fbx` inside any `Content/` directory.
3. **SML Hooking & `AccessTransformers.ini` Rules:**
   - Guard all runtime hooks with `if (!WITH_EDITOR && !GIsEditor && !IsRunningCommandlet())`.
   - Terminate `SUBSCRIBE_UOBJECT_METHOD(...);` and `UNSUBSCRIBE_UOBJECT_METHOD(...);` with a trailing semicolon.
   - Never hook secondary-base `UINTERFACE` `_Implementation` methods (e.g., `IFGSignificanceInterface::GainedSignificance_Implementation` / `LostSignificance_Implementation`) via `SUBSCRIBE_UOBJECT_METHOD` / `SUBSCRIBE_METHOD` — on Win64 MSVC, non-zero `ThisAdjustment` hooks the adjustor thunk before `rcx` adjustment and passes a misaligned `Self` pointer.
   - Never edit `FactoryGame` headers directly. In `FantisFactory/Config/AccessTransformers.ini`, strip the `U`/`A`/`F` prefix in `Class="..."` and keep the full C++ class name in `FriendClass="..."`.
4. **Factory Tick Thread Safety:**
   - Factory Tick (`Factory_CollectInput_Implementation`, production ticks) runs on **worker threads**. Never mutate `UObject` state, Game Thread `TMap`s, replicated arrays, or Slate widgets off the Game Thread; queue events via lock-free MPSC `TQueue` and drain in `Tick()`.
5. **UE 5.6 `CloseDisregardForGC` CDO Rooting:**
   - Register any post-startup `LoadObject`/`LoadClass` asset or dynamic subobject held by a native CDO using `FFantisFactoryModule::KeepAssetAlive(...)` (`FGCObject`-backed rooter).
6. **Linux Dedicated Server Portability:**
   - Use exact case-sensitive `#include` paths, avoid Windows-only headers, and guard UI/Slate/texture client logic behind `#if !UE_SERVER` and `!IsRunningDedicatedServer()`.
7. **Pure-C++20 Core Tests:**
   - Keep `FantisFactoryProgressionCore.h` decoupled from Unreal headers so `./tools/run_tests.sh` compiles and passes directly with `g++ -std=c++20 -Wall -Wextra -Werror`.
8. **Mandatory Visual Polish & Anti-Tiling Quality Gate:**
   - Whenever authoring or revising any 3D model, belt, icon, material, or tiling texture across Tiers 0–9, activate **all three skills together**: `fantisfactory-asset-pipeline`, `blender-model-visual-polish`, and `ue5-material-anti-tiling` (`fantisfactory-asset-pipeline` takes strict precedence on engine/gameplay invariants).
   - **Geometry & Poly Budgets (`tools/models/mesh_primitives.py`):** Route procedural parts through `create_part()` (bevels, smooth-by-angle + `WeightedNormal`) and `bm_beam()` (`FF_PRESERVE_UV` axis-aligned UVs), keep studio rigs outside `Export_Model`, and stay within real-time LOD0 budgets (with UE5 auto-LODs): **`<= 50k` tris** High-Poly Hero Tier (hero vehicles, Keep/Spire landmarks, and intricate Direct3D-V3 hero sculpts), **`<= 25k` tris** intricate hero machines, **`<= 12k` tris** standard procedural machines/chests, **`<= 5k` tris** spammable logistics/props.
   - **Textures & 5-`ShaderMapHash` Rule:** Reuse `T_FF_MacroVariation_Linear` and the shared 5-sampler world-space anti-tiling graph for opaque PBR materials alongside `M_FF_EmberGlow` and the 3 shared translucent fluid/glass shaders (`M_FF_ClearCisternGlass`, `M_FF_CisternLiquid`, `M_FF_CisternGas` — all `RM_NONE` + `TLM_VOLUMETRIC_*`, strictly zero `TLM_SURFACE`, zero custom `BLEND_Masked` belt shaders, and never `MI_FF_PneumaticTube_Glass` on static machine glass/lanterns/siphons) so cooked Windows builds maintain **strictly 5 `ShaderMapHash`es** across all 4 shader formats (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`); verify DirectX normal orientation (`+Y` = `Green` down in DX) on any rotated procedural textures.
   - **Inset Conveyor & Pipe Port Void Rule:** Every machine or logistics container with conveyor input/output ports must recess a matte-black `M_FF_PortVoid` inset plane via `mp.add_port_void_plane(...)` inside each port hood (`0.32–1.15 m` behind the port mouth, never lit stone/iron/ember backplates) and set `bSuppressDecoratorFogPlanes = true` on vanilla overrides. Likewise, every fluid/steam pipe input or output port on static machines, cisterns, pumps, valves, and manifolds must recess a matte-black `M_FF_PortVoid` disc via `mp.add_pipe_port_void_disc(...)` inside its flange collar, while spline pipe meshes (`SM_FF_CopperPipe_Mk1`) must recess matte-black bore end caps across all LODs via the single spline material atlas (never adding a second slot to `MF_SplineDeform` meshes).
   - **Visual QA Inspection & Icon Parity:** Render both auto-framed `512px`/`256px` icons and 3-angle `QA_*.png` strips (Hero / Rear / Close-Up on neutral `#2B2E34` backdrop), verify all square icons via `.venv/bin/python tools/normalize_icons.py --audit` (`0.89–0.95` fill, `cy = 0.46`, `0` edge clipping), and inspect `QA_*.png` and sampled icons via `read_file` before running UE5 import and packaging.
9. **Mandatory Post-Tier Generation Hardening Pass (Tiers 6–9):**
   After generating each new tier, execute all 8 hardening gates before shipping:
   1. **Vanilla Moving/VAT/Skeletal Suppression:** Audit every overridden machine's Blueprint SCS + `mInstanceDataCDO` and suppress all vanilla moving, VAT, and dangling wire skeletal parts (`HideVanillaMeshNames`, `HideVanillaSkeletalMeshNames`, `HiddenVfxProxyMeshPath`, `bSuppressDecoratorFogPlanes = true`).
   2. **AAA Silhouette, Zero Z-Fighting & Port Clearance:** Maintain AAA detailing (`<= 50k` High-Poly Hero vehicles/Direct3D-V3 heroes, `<= 25k` intricate machines, `<= 12k` standard procedural machines, `<= 5k` logistics); keep all exterior trim, furnace grates, and emissives strictly proud (`>= 2–6 cm`, zero coplanar Z-fighting); verify every pipe and belt port sits clear of plinths, walls, and stairs (`>= 0.15 m` open approach corridor) with recessed `M_FF_PortVoid` insets.
   3. **SCS Parent-Space Power & Port Alignment:** Probe every new buildable in headless UE5 via `SubobjectDataSubsystem` to check each component's real parent: `FGPowerConnectionComponent` is commonly parented directly to `FGColoredInstanceMeshProxy` (mesh-local space: `Blender = (+mx/100, -my/100, +mz/100)`, ignoring proxy Yaw/offset), whereas `Conveyor*`, `Pipe*`, and `BP_ProductionIndicatorInstanced` are parented to `RootComponent` (Actor space: apply the inverse proxy transform).
   4. **Clear Glass, Unobstructed Lanterns & Save-Load-Safe Fluid Visuals:** Use single-walled `M_FF_ClearCisternGlass` (`mp.bm_open_cylinder(..., recalc_normals=False)`) instead of `MI_FF_PneumaticTube_Glass` on static machine glass; split solid stack/pipe segments around any illuminated lantern bay; for fluid reservoirs and indicators, reuse `M_FF_ClearCisternGlass`/`Liquid`/`Gas` (`TLM_VOLUMETRIC_*`) and defer initial fluid reads past `Super::BeginPlay()` (`bNeedsInitialSync` + `HasActorBegunPlay()` + guarded `mPipeConnections` access).
   5. **Complete Chimney VFX Suppression & Crown-Only Sockets:** Relocate all secondary vent sockets (`BigVent_*`, `SideVent_*`, `BurnerVent_*`) onto the fantasy chimney crowns, configure `SuppressVfxPropertyNames` + Actor-space `ChimneyVfxActorLocation`, and rely on `FantisVisualPatcher`'s 3 safe `TryStart*/TryStop*` factory VFX hooks (`TryStartProductionLoopEffects`, `TryStartIdlingLoopEffects`, `TryStopProductionLoopEffects`) plus `AFGBuildable::BeginPlay` (`ThisAdjustment == 0`).
   6. **Vanilla-Parity Icon Sizing Audit:** Ensure every new square icon passes `.venv/bin/python tools/normalize_icons.py --audit` (`0.89–0.95` fill, `cy = 0.46`, `0` edge clipping; run headless `--batch-blender --normalize-remaining --audit` if needed) and inspect `/tmp/qa_icons_grid.png` via `read_file`.
   7. **UE5 Clean Import & Content Purity:** Validate manifests (`--validate-only`), route icons/UI to `/FantisFactoryIcons/...`, audio to `/FantisFactoryMedia/...`, and fauna to `/FantisFactoryFauna/...`, import via `UnrealEditor-Cmd` with `-DisablePlugins=LaserPointer` and `FANTIS_UE_MANIFEST=...`, and confirm `Content/` across all 4 plugins (`FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`, `FantisFactoryFauna`) remains strictly `.uasset`/`.umap` only.
   8. **Full Verification & Local Deploy Gate:** Run `./tools/run_tests.sh`, `./tools/build_editor.sh`, `./tools/package_asset_packs.sh` (when Media or Icons changed), and `./tools/package_release.sh`, verify strictly `5` `ShaderMapHash`es across all 4 cooked Windows shader formats (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`) on `FantisFactory` (`0` shaders on companion packs) with `0` shader compile errors, then run `./tools/deploy_local.sh` and `./tools/check_env.sh` (`ALL CHECKS PASSED.`).
10. **GitHub Push Policy — Skip Git LFS Uploads for Now:**
    - Do **not** run `git lfs push`, `git lfs pull`, or `git lfs fetch` against `origin` (`drakkhis/fantisfactory`) for now — GitHub LFS uploads are intentionally skipped to keep GitHub LFS storage usage at `0 B`.
    - Whenever explicitly asked to push commits or tags to `origin`, always bypass the LFS pre-push hook using **`GIT_LFS_SKIP_PUSH=1 git push ...`** (or **`git push --no-verify ...`**) so only lightweight Git objects (code, scripts, docs, manifests, and LFS pointer stubs) are uploaded.
    - Keep `.gitattributes` and the local `.git/lfs/objects/` store intact on disk (do **not** remove binary patterns from `.gitattributes` and commit raw `.uasset`/`.blend`/`.png` blobs into `.git/objects`, and do **not** run `git lfs prune` against `origin`).
    - Distribute compiled/playable mod archives exclusively via **GitHub Releases** (`gh release create`/`upload` with all 4 `.smod` packs + lightweight `*Server.zip` archives, plus `updater-v0.1.0`), not Git LFS.
