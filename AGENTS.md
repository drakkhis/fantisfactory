# FantisFactory — Workspace Rules & Modding Context

**FantisFactory** is a total progression and visual overhaul mod for **Satisfactory `1.0+`** built on **Satisfactory Mod Loader (`SML ^3.12.1`)** and **Unreal Engine `5.6.1-CSS`** (`C++20` + cooked UE5 assets). It transforms Satisfactory across **10 Tiers (Tiers 0–9, 50 sequential steps)** from Medieval Timber & Wrought Iron through Steampunk & Alchemy into High Arcane & Celestial Magic.

Authoritative design & workflow files synced from Google Drive (`18P1IftwCWoui_ztvUtbNm8K4nDyjZCs8`):
- Master Roadmap: [`docs/PROJECT_MASTER_ROADMAP.md`](docs/PROJECT_MASTER_ROADMAP.md)
- Tier Workflows: [`docs/TIER_00_WORKFLOW.md`](docs/TIER_00_WORKFLOW.md) through [`docs/TIER_09_WORKFLOW.md`](docs/TIER_09_WORKFLOW.md)

---

## 1. Verified Local Environment & Paths

- **Workspace Root:** `/mnt/Workspace/Antigravity/fantisfactory`
- **Plugin Root:** `/mnt/Workspace/Antigravity/fantisfactory/FantisFactory`
- **Unreal Engine `5.6.1-CSS`:** `/mnt/Workspace/UnrealEngineCSS` (`Build.sh`, `RunUAT.sh`, `UnrealEditor-Cmd`)
- **Shared SML Starter Project (`SML 3.12.1`, `CL520140`):**
  - `/mnt/Workspace/Antigravity/SatisfactorySpaceElevatorMOD/tools/SatisfactoryModLoader` (symlinked at `tools/reference/sml`)
  - Plugin symlinked at `tools/reference/sml/Mods/FantisFactory` -> `/mnt/Workspace/Antigravity/fantisfactory/FantisFactory`
  - **Rule:** Never alter sibling mod symlinks or SML core files inside the shared Starter Project.
- **Windows Cross-Compilation (`msvc-wine`):** `/home/drakkhis/.local/share/msvc-wine` (`UE_WINE_MSVC`, Wine `s:` drive mapped to `SML_ROOT`)
- **Satisfactory Game & Community Resources:** `/mnt/Games/SteamLibrary/steamapps/common/Satisfactory`
  - Vanilla JSON catalog: `CommunityResources/Docs/en-US.json` (UTF-16LE with BOM)
  - Inspection CLI: `.venv/bin/python tools/inspect_vanilla.py tier0-audit`
- **Local Playtest Mod Install Targets (always run `./tools/deploy_local.sh` after every mod change):**
  - Primary SatisSwap testing profile: `/home/drakkhis/.local/share/SatisSwap/profiles/FanyisFactory Testing/FantisFactory`
  - Live game `Mods/` folder (when present): `/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/FactoryGame/Mods/FantisFactory`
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
2. **Keep `FantisFactory/Content/` Strictly Pure:**
   - Only valid Unreal `.uasset` / `.umap` files cooked/imported by Unreal Editor may reside under `FantisFactory/Content/`. Never put `.gitkeep`, `.md`, `.png`, or `.fbx` inside `Content/`.
3. **SML Hooking & `AccessTransformers.ini` Rules:**
   - Guard all runtime hooks with `if (!WITH_EDITOR && !GIsEditor && !IsRunningCommandlet())`.
   - Terminate `SUBSCRIBE_UOBJECT_METHOD(...);` and `UNSUBSCRIBE_UOBJECT_METHOD(...);` with a trailing semicolon.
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
   - **Geometry & Poly Budgets (`tools/models/mesh_primitives.py`):** Route parts through `create_part()` (bevels, smooth-by-angle + `WeightedNormal`) and `bm_beam()` (`FF_PRESERVE_UV` axis-aligned UVs), keep studio rigs outside `Export_Model`, and stay within real-time budgets (`<= 25k` tris Keep/Spire, `<= 12k` machines/chests, `<= 5k` logistics/props).
   - **Textures & 2-ShaderMap Rule:** Reuse `T_FF_MacroVariation_Linear` and the shared 5-sampler world-space anti-tiling graph for opaque PBR materials so cooked builds maintain **strictly 2 `ShaderMapHash`es** (1 shared opaque PBR + 1 `M_FF_EmberGlow`) and zero custom `BLEND_Masked` belt shaders; verify DirectX normal orientation (`+Y` = `Green` down in DX) on any rotated procedural textures.
   - **Inset Conveyor & Pipe Port Void Rule:** Every machine or logistics container with conveyor input/output ports must recess a matte-black `M_FF_PortVoid` inset plane via `mp.add_port_void_plane(...)` inside each port hood (`0.32–1.15 m` behind the port mouth, never lit stone/iron/ember backplates) and set `bSuppressDecoratorFogPlanes = true` on vanilla overrides. Likewise, every fluid/steam pipe input or output port on static machines, cisterns, pumps, valves, and manifolds must recess a matte-black `M_FF_PortVoid` disc via `mp.add_pipe_port_void_disc(...)` inside its flange collar, while spline pipe meshes (`SM_FF_CopperPipe_Mk1`) must recess matte-black bore end caps across all LODs via the single spline material atlas (never adding a second slot to `MF_SplineDeform` meshes).
   - **Visual QA Inspection:** Render both `512px` icons and 3-angle `QA_*.png` strips (Hero / Rear / Close-Up on neutral `#2B2E34` backdrop) and inspect every PNG via `read_file` before running UE5 import and packaging.
