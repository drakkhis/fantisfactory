# FantisFactory Backlog & TODO

Tracking follow-up polish, lore rebrands, and geometry/socket fixes for upcoming **FantisFactory** releases.

---

## 1. Machine Power-Line Connection Alignment Audit & Fixes
- **Context:** On vanilla Satisfactory buildables, `FGPowerConnectionComponent` is frequently parented directly to `FGColoredInstanceMeshProxy` (mesh-local space: `Blender = (+mx/100, -my/100, +mz/100)`, ignoring proxy Yaw/offset) rather than `RootComponent` (Actor space). Machines modeled against the wrong parent space end up with floating or hull-buried power wires.
- **Tasks:**
  - [ ] Run a headless UE5 `SubobjectDataSubsystem` audit across all overridden Tier 0–9 machines (and custom C++ power buildables) to dump each `FGPowerConnectionComponent`'s real parent and exact Blender-space coordinate.
  - [ ] Cross-check every machine's `SM_FF_*.blend` / `.fbx` geometry against its exact power socket coordinate to flag every machine with floating, misaligned, or buried wire connections.
  - [ ] Update flagged Blender models (reposition brass/copper insulator pylons or conduit brackets onto exact socket coordinates), re-export `.fbx`, run `QA_*.png` visual renders, and re-import into UE5 (maintaining strictly `5` `ShaderMapHash`es across all 4 cooked Windows shader formats).
  - [ ] Verify power-line attachment points in-game on all fixed machines.

---

## 2. Rename "Blade Runners" -> "Wind Riders" *(Descriptors, Schematics, Dialog & Voiceover)*
- **Verified Code & Narrative Locations:**
  - `FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp`:
    - `BP_EquipmentDescriptorJumpingStilts_C` (`L3141–3147`: currently `"Blade Runners"` / `"Greaves"`, mesh `SM_FF_SpringGreaves_Item`, icons `T_Icon_SpringGreaves_{256,512}`)
    - `BPD_ResearchTree_Quartz` descriptions (`L6094–6095`)
    - `Research_Caterium_4_3_C` schematic title & description (`L6190–6191`)
  - `docs/narrative/scripts/wave2_mam_shop.json`:
    - `MSG_Quartz_BladeRunners` (`title: "Scholar's Study - Blade Runners"`, current line starts with `"Spring-curved strider greaves!..."`)
  - `docs/NAME_CHANGES_GLOSSARY.csv` & `docs/NAME_CHANGES_GLOSSARY.json` (generated via `tools/export_name_changes_tab.py`)
- **Tasks:**
  - [ ] Rename `"Blade Runners"` -> `"Wind Riders"` (and update lore descriptions + abbreviation) in `FantisProgressionContent.cpp` across the item descriptor, Quartz MAM research tree description, and `Research_Caterium_4_3` schematic.
  - [ ] Audit all remaining C++ files, UI strings, and `docs/narrative/scripts/wave*.json` for any other `"Blade Runner"` / `"strider greaves"` mentions.
  - [ ] Update `MSG_Quartz_BladeRunners` title & script in `docs/narrative/scripts/wave2_mam_shop.json` to reference **Wind Riders**.
  - [ ] Re-synthesize `VO_MSG_Quartz_BladeRunners` using Master Aldric's voice (`aldric_rsc_baritone` via `tools/audio/build_ada_vo.py`), re-import into `FantisFactory/Content/Audio/VO/`, and regenerate `FantisNarrativeManifestGenerated.inl`.
  - [ ] Regenerate `docs/NAME_CHANGES_GLOSSARY.csv` and `docs/NAME_CHANGES_GLOSSARY.json`, then verify tooltip, MAM, and Codex display in-game.

---

## 3. Rebrand "Power Shard" -> "Alchemy Stone" or "Temporal Fragment" *(Decision Needed)*
- **Open Design Decisions:**
  - [ ] Choose final name: **Alchemy Stone** vs **Temporal Fragment** *(plus plural form & short abbreviation)*.
  - [ ] Decide whether **Power Slugs** (`Blue Power Slug`, `Yellow Power Slug`, `Purple Power Slug`) keep their current name or rename to match, and whether `SM_FF_PowerShard` / `T_Icon_PowerShard_*` need a visual mesh/icon refresh to fit the chosen theme.
- **Verified Code & Narrative Locations:**
  - `FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp`:
    - `Desc_CrystalShard_C` (`L2902–2908`: currently `"Power Shard"` / `"Shard"`, mesh `SM_FF_PowerShard`, icons `T_Icon_PowerShard_{256,512}`)
    - Slug descriptions (`L2952–2970`), Miner Mk.3 description (`L5125`), and `BPD_ResearchTree_PowerSlugs` (`L6104–6109`)
    - MAM schematics `Research_PowerSlugs_1..6` (`L6242–6259`, including `Overclocking` and `Conjured Power Shards`)
    - Recipes `Recipe_PowerCrystalShard_1..3` (`L6702–6707`) and `Recipe_SyntheticPowerShard` (`L6747–6748`)
  - `docs/narrative/scripts/wave2_mam_shop.json`:
    - `MSG_Slugs_Overclocking`, `MSG_Slugs_Yellow`, `MSG_Slugs_Purple`, `MSG_Slugs_SyntheticPowerShard` *(plus review `MSG_Slugs_Blue`, `MSG_Slugs_Scanning`, `MSG_Slugs_Pickup_PreMAM`, `MSG_Slugs_Pickup_PostMAM`)*
  - `docs/narrative/scripts/wave3_actions_pelevator_ficsmas_alien.json`:
    - `MSG_PlayerAction_Flush_Powershard_01`, `MSG_PlayerAction_Flush_Powershard_02`, `MSG_PlayerAction_Flush_Powershard_03` *(plus review `MSG_PlayerAction_Flush_SignItem_01`)*
- **Tasks:**
  - [ ] Update item descriptor, MAM research tree, schematics, recipes, tooltips, and UI text (`FantisProgressionContent.cpp`, and `FantisUIThemePatcher` if applicable) to the chosen name.
  - [ ] Update affected Master Aldric scripts across `wave2_mam_shop.json` and `wave3_actions_pelevator_ficsmas_alien.json`, re-synthesize affected `VO_MSG_*` lines (`aldric_rsc_baritone`), re-import WAVs, and regenerate `FantisNarrativeManifestGenerated.inl`.
  - [ ] Optionally refresh `SM_FF_PowerShard` mesh & icons (standard, High-Contrast, Monochrome) if switching to an alchemical stone or temporal relic aesthetic.
  - [ ] Regenerate `docs/NAME_CHANGES_GLOSSARY.csv` and `docs/NAME_CHANGES_GLOSSARY.json`, and verify Codex, MAM, machine overclock slots, and flush VO in-game.

---

## 4. Add Sculpted Ladders on the Side of Constructors (`Build_ConstructorMk1` / `SM_FF_TimberSawmill`)
- **Current State Verified:**
  - `Stage0_TimberSawmill` (`Build_ConstructorMk1_C`) sets `O.bVerifyLadderOverlap = true` in `FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp` (`L5044`), keeping the vanilla `FGLadderComponent` climbable on the side, while `tools/models/build_t0_timber_sawmill.py` currently has no sculpted ladder geometry (leaving an invisible climbable ladder volume on the side).
- **Tasks:**
  - [ ] Probe `Build_ConstructorMk1_C`'s `FGLadderComponent` exact parent, relative location, rotation, and box extent via headless UE5 (`SubobjectDataSubsystem`) to obtain exact Blender-space coordinates.
  - [ ] Add a sculpted timber-and-wrought-iron ladder (side rails, rungs, stand-off mounting brackets) to `tools/models/build_t0_timber_sawmill.py` aligned cleanly with the climbable `FGLadderComponent` volume and clear of `UCX_SM_FF_TimberSawmill_*` collision hulls.
  - [ ] Re-export `SM_FF_TimberSawmill.fbx`, render updated QA contact sheets + `256`/`512` icons (`normalize_icons.py --audit`), re-import into UE5 (preserving strictly `5` `ShaderMapHash`es), and verify climbing alignment in-game.
  - [ ] Optionally audit other `bVerifyLadderOverlap = true` machines (e.g., Smelter/Bloomery, Foundry, Assembler, Manufacturer) to confirm no other active climb volumes lack visual ladders.
