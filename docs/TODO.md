# FantisFactory Backlog & TODO

Tracking follow-up polish, lore rebrands, and geometry/socket fixes for upcoming **FantisFactory** releases.

---

## 1. Machine Power-Line Connection Alignment Audit & Fixes
- **Context:** On vanilla Satisfactory buildables, `FGPowerConnectionComponent` is frequently parented directly to `FGColoredInstanceMeshProxy` (mesh-local space: `Blender = (+mx/100, -my/100, +mz/100)`, ignoring proxy Yaw/offset) rather than `RootComponent` (Actor space). Machines modeled against the wrong parent space end up with floating or hull-buried power wires.
- **Tasks:**
  - [x] Run a headless UE5 audit (spawned each buildable, read every `FGPowerConnectionComponent` in replaced-mesh local space) across all 59 powered vanilla overrides + 6 custom turbines/windmills, and measured the gap to each `SM_FF_*.fbx` surface in Blender (2026-12-12).
  - [x] Fixed the 5 floating connections: `SM_FF_HallChandelier` (60 cm → 0), `SM_FF_BeaconMast_Tower` (80 cm → 0), `SM_FF_LanternSwitchboard` downstream (28 cm → 0), `SM_FF_CobbleGearMason` (25 cm → 0; power mast had been placed in Actor space instead of mesh-proxy space), `SM_FF_BeaconWallMount` (12 cm → 0). Re-exported + re-imported.
  - [x] Fixed both Power Towers (`Build_PowerTower_C` and `Build_PowerTowerPlatform_C` via `SM_FF_PowerTower`): `PowerTowerConnection.mWireConnectionLocations` places high-tension wires at `(0, ±6.10, 24.50)` m (`3.20 m` below the top crossbar); added vertical wrought-iron drop-posts, hanging insulators, and brass lugs down to `(0, ±6.10, 24.50)` m so wires and ziplines clear the tower uninterrupted.
  - [x] Verify the 5 fixed machines and both Power Towers in-game.
  - [x] Check `Build_Elevator_C` in-game: its power connection is at the shaft floor centre (Root 0,0,0) where our hollow shaft has no geometry within 3.8 m.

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
  - [x] Rename `"Blade Runners"` -> `"Wind Riders"` (and update lore descriptions + abbreviation) in `FantisProgressionContent.cpp` across the item descriptor, Quartz MAM research tree description, and `Research_Caterium_4_3` schematic.
  - [x] Audit all remaining C++ files, UI strings, and `docs/narrative/scripts/wave*.json` for any other `"Blade Runner"` / `"strider greaves"` mentions.
  - [x] Update `MSG_Quartz_BladeRunners` title & script in `docs/narrative/scripts/wave2_mam_shop.json` to reference **Wind Riders**.
  - [x] Re-synthesize `VO_MSG_Quartz_BladeRunners` using Master Aldric's voice (`aldric_rsc_baritone` via `chatterbox-turbo`), re-import into `FantisFactory/Content/Audio/VO/`, and regenerate `FantisNarrativeManifestGenerated.inl`.
  - [x] Regenerate `docs/NAME_CHANGES_GLOSSARY.csv` and `docs/NAME_CHANGES_GLOSSARY.json`.
  - [x] Verify Wind Riders tooltip, MAM, Codex, and VO playback in-game.

---

## 3. Rebrand "Power Shard" -> "Temporal Fragment" & "Power Slug" -> "Temporal Leech"
- **Decisions Locked:**
  - [x] Final name: **Temporal Fragment** (`Fragment`), plural **Temporal Fragments**.
  - [x] Slugs renamed to match: **Blue / Yellow / Purple Temporal Leech** (`Blue / Yellow / Purple Leech`), research tree **Temporal Leeches & Overclocking**, and **Leech Divining**.
- **Verified Code & Narrative Locations:**
  - `FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp`:
    - `Desc_CrystalShard_C`, `Desc_Crystal_C`, `Desc_Crystal_mk2_C`, `Desc_Crystal_mk3_C`, Dowsing Compass, Miner Mk.3, `BPD_ResearchTree_PowerSlugs`, `Research_PowerSlugs_1..6`, `Recipe_PowerCrystalShard_1..3`, and `Recipe_SyntheticPowerShard`.
  - `docs/narrative/scripts/wave2_mam_shop.json`:
    - `MSG_Slugs_Blue`, `MSG_Slugs_Overclocking`, `MSG_Slugs_Pickup_PostMAM`, `MSG_Slugs_Pickup_PreMAM`, `MSG_Slugs_Purple`, `MSG_Slugs_Scanning`, `MSG_Slugs_SyntheticPowerShard`, `MSG_Slugs_Yellow`.
  - `docs/narrative/scripts/wave3_actions_pelevator_ficsmas_alien.json`:
    - `MSG_PlayerAction_Flush_Powershard_01..03`, `MSG_PlayerAction_Flush_SignItem_01`.
- **Tasks:**
  - [x] Update item descriptors, MAM research tree, schematics, recipes, tooltips, and descriptions in `FantisProgressionContent.cpp` to **Temporal Fragment** & **Temporal Leech**.
  - [x] Update all 12 affected Master Aldric scripts across `wave2_mam_shop.json` and `wave3_actions_pelevator_ficsmas_alien.json`, re-synthesize all 16 modified segments (`aldric_rsc_baritone`), re-import all 12 WAVs into `FantisFactory/Content/Audio/VO/`, and regenerate `FantisNarrativeManifestGenerated.inl`.
  - [ ] Optionally refresh `SM_FF_PowerShard` / `SM_FF_PowerSlug_*` meshes & icons if desired.
  - [x] Regenerate `docs/NAME_CHANGES_GLOSSARY.csv` and `docs/NAME_CHANGES_GLOSSARY.json`.
  - [x] Verify Codex, MAM, machine overclock slots, and flush/pickup VO in-game.

---

## 4. Add Sculpted Ladders on the Side of Constructors & Miners
- **Current State Verified:**
  - `Stage0_TimberSawmill` (`Build_ConstructorMk1_C`), `Stage0_TimberAugerMk1` (`Build_MinerMk1_C`), `Stage4_DeepCoreDrill` (`Build_MinerMk2_C`), and `Stage8_RunedDeepBoreMk3` (`Build_MinerMk3_C`) all set `O.bVerifyLadderOverlap = true` in `FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp`.
- **Tasks:**
  - [x] Probed `BP_LadderComponent_C` exact parent, relative location, rotation, and box extent via headless UE5 (`Build_ConstructorMk1_C`: `(-2.10, +3.40, 0.60..5.80) m`; `Build_MinerMk1_C`: `(+2.50, -3.05, 0.50..8.50) m`; `Build_MinerMk2_C` & `Build_MinerMk3_C`: `(+2.50, -3.10, 0.48..8.48) m`).
  - [x] Confirmed `SM_FF_DeepCoreDrill` already has its sculpted ladder and added sculpted ladders + stand-off brackets/landings to `tools/models/build_t0_timber_sawmill.py` (`SM_FF_TimberSawmill`), `tools/models/build_t0_timber_auger.py` (`SM_FF_TimberAuger_Mk1`), and `tools/models/build_t8_machines_pack.py` (`SM_FF_RunedDeepBoreMk3`).
  - [x] Re-exported `.fbx`, inspected QA contact sheets, passed `normalize_icons.py --audit`, and re-imported into UE5.
  - [x] Verify climbing alignment in-game on Constructor & Miners.

---

## 5. Discord Bug Reports (Unaddressed — Triage & Fixes)
- [x] **Fluid Transfer Tube Animation Misplaced / Floating** *(Reported `2026-12-11` by `babyjeus` in `#bug-reports` → `Thats Not suppose to go there.`, Thread `1578252842408616068`, Msg `1580852846260256948`)*
  - Fixed: Realigned `SM_FF_FluidCoachDepot` filling bell to `Hose Starting Point (0.00, 0.00, 8.71) m`, patched `SK_TruckStation_Fluid_nozzle` to `M_FF_Brass`, and gave `SM_FF_FluidCoachDepot` an AAA coach-house & cantilevered timber/slate canopy overhaul (open ground drive lane for players' own foundations).
- [x] **Top-Right HUD Objective Text Still Says `"Space Elevator"`** *(Reported `2026-12-07` by `babyjeus` in `#bug-reports` → `Thats Not suppose to go there.`, Thread `1578252842408616068`, Msg `1579624846998904952`)*
  - Fixed: Added `BPW_GamePhaseInfo` and `BPW_Onboarding` to `ShouldAlwaysNormalizeFantasyTitlesClass()` in `FantisUIThemeCore.h` and preserved `"Build the Spire of Ascension"` / `"Objective: Build the Spire of Ascension"` (plus rich-text tag preservation in `FantisUIThemePatcher.cpp`) even with Steampunk UI off.

---

## 6. Discord Community Suggestions (Unaddressed — For Review)
- [x] **Astral Ley-Line Augmenter — Upper Blue Beam** *(`2026-12-10` by `babyjeus` in `#suggestion-box` → `Astral Aug`, Thread `1580666305231458364`)*
  - Fixed: Added an AAA 8-ribbed arched Gothic-Arcane octagonal collector cupola, underside glowing focal bell + `M_FF_PortVoid` receiver socket (`Z = 20.55–23.86 m`, catching both unfueled `~21.8 m` and fueled `~22.8 m` beams cleanly), and crowning double-terminated radiant Arcane Cyan Beacon Crystal (`Z = 23.90–26.25 m`) to `SM_FF_AstralPowerAugmenter` (`11,936` tris), plus updated standard/HC/Mono icons.
- [ ] **Factory Cart & Cyber Wagon Medieval Reskins** *(`2026-12-11` by `babyjeus` in `#suggestion-box` → `Factory cart ideas`, Thread `1580813235337044090`)*
  - Hovering/floating arcane style for the Factory Cart + medieval reskin concept for the Cyber Wagon (reference images posted in thread).
- [ ] **New Guild Shop Decor & Interactive Prop Pack** *(`2026-12-11` by `babyjeus` in `#suggestion-box` → `Prop Ideas`, Thread `1580819243535171624`)*
  - **Dragon Head** trophy *(possibly unlocked/awarded when petting the Manta Dragon)*
  - **Guild Notice Board**
  - **Medieval Water Well**
  - **Ore & Stone Cart** *(wooden cart filled with Bog Iron ore and Field Stone)*
  - **Workable Training Dummy** *(interactive target for melee/weapons)*
- [ ] **Pioneer Apprentice Skin / Outfits & PSW Mod Review** *(`2026-12-01` & `2026-12-12` by `babyjeus` in `#suggestion-box` → `Pioneer skin` `1577357796549206209` & `Partner Mod ideas` `1581105383689297970`)*
  - Full 3P Pioneer medieval apprentice outfit (planned for late-Beta / `1.0`), plus check the **PSW** mod for outfit/compatibility ideas.
- [ ] **Manta Dragon Fire Breath, Rare Dragon SFX & Train VO Callback** *(`2026-12-08` & `2026-12-10` by `babyjeus` in `#suggestion-box` → `Dragon Fire`, Thread `1579681211083915424`)*
  - Occasional fire-breath VFX from the flying Manta Dragon.
  - Very rare ambient dragon roar / comedic Master Aldric reaction (optional/low-frequency so it stays fun).
  - Review whether to add a subtle Master Aldric callback to the vanilla *"Choo choo"* easter egg on the Trains unlock VO.
- [ ] **Additional Medieval Boombox Mixtapes / Longer Tracks** *(`2026-12-08` by `babyjeus` in `#suggestion-box` → `Medeival music tape`, Thread `1577350611408658464`, Msg `1579878544127959051`)*
  - Add more royalty-free medieval/fantasy mixtapes or longer tracks for the **Bardic Soundbox**.
- [ ] **Optional Future Machine Silhouette Polish** *(`2026-12-01` by `babyjeus` in `#suggestion-box` → `Polished buildings`, Thread `1577361767053660260`)*
  - Low-priority / deferred visual ideas for future machine silhouette passes (current machine looks approved for now).
