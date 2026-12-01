# FantisFactory Changelog

## [0.3.0] - 2026-12-01

### Audio Overhaul & Medieval Boombox Mixtape
- **Native Acoustic SFX Engine (`FFantisAudioPatcher` / `FantisAudioCore`):** Replaced vanilla sci-fi machine, logistics, and tool audio with 47 mastered CC0/CC-BY acoustic SFX assets, Woodcutter's Axe harvesting foley, dynamic Windmill & Steam Turbine RPM pitch/volume scaling across Tiers 0–4, and Keep rocket SFX silencing paired with a distant Guild Bell launch toll.
- **"Bard's Guild: Songs of the Realm" Boombox Mixtape:** Added a 7-track medieval & fantasy Boombox cassette (by RandomMind & Kevin MacLeod) with custom cassette artwork and full licensing in `assets/audio/LICENSES.md`.

### Scholar's Study (MAM) Tier 0–4 & Runic Cipher-Slate Overhaul
- **Scholar's Study Item, Node & Equipment Overhaul:** Rebuilt meshes, 256/512px icons, lore, and recipes across all Tier 0–4 Scholar's Study research nodes and field equipment — including the hand-crossbow **Iron-Bolt Launcher** (with Iron, Shatter, and Shock-Ward Bolts), **Dowsing Compass**, **Nobelisk Trigger**, **Conduit-Glide Hook**, **Restorative Elixir**, **Breath-Ward Mask**, **Blade Runners**, **Silk Parachute**, and the **Clockwork Explorer** off-road carriage.
- **Runic Cipher-Slates & Alternate Recipes:** Re-themed Hard Drives into **Runic Cipher-Slates** and overhauled 30+ Tier 0–4 Alternate Recipes with automatic save-game reconciliation (`ReconcileLoadedSaveRecipes`), bringing **Alternate: Quartz-Faced Cogitator** down into Tier 4.

### Quartermaster Stall (AWESOME Shop) Structural, Logistics & Architecture Sweep
- **92 Custom Meshes & 83 Icon Pairs:** Overhauled conveyor/pipe/hypertube floor & wall pass-throughs, power outlets/switches/storage, lanterns/floodlights/gates, clockwork iron catwalks, structural beams/pillars/cross-trusses, timber roofs, and framed display signs, plus 39 Shop pack metadata & category overrides (`ResourceSink_HeavyModularFrame` Tier 6 gating included).
- **Clockwork Personnel Elevator:** Replaced all 9 Elevator modular parts with framed mullioned crystal-glass & dressed-stone shafts, a 4-way open-doorway mahogany cabin with brass handrails and non-blocking collision, a corner clockwork button lectern (`ConsoleMeshComp`), and an outward-facing glowing call button & escutcheon.

### HUD & Dependencies
- Split hover item tooltips into the standalone `HudItemTooltips` (`^1.0.0`) dependency alongside `SML` (`^3.12.1`).

### Technical
- Maintained **strictly 2 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`.
- All C++20 standalone progression/audio tests, Python tooling checks, and environment checks pass.

## [0.2.5] - 2026-12-01

### Bug Fixes
- **Firetube Steam Boiler:** Fixed solid fuel (Anthracite Coal / Pressed Kindling / Timber Logs) stopping at the belt input port due to a vanilla `AFGBuildableManufacturer::BeginPlay()` flag check on belt-input / pipe-only-output manufacturers.
- **Timber & Masonry Windmills:** Fixed crash when placing a second Windmill via middle-click sampling (`AFGBuildableGenerator::PasteSettings_Implementation` assert on windmills without overclock slots), while keeping middle-click sampling/building fully functional.
- **Frosttide (FICSMAS) Solstice Advent Calendar:** Fixed the Advent Calendar being hidden on The Keep's South front porch wall so players can open Day 1 and unlock the Frosttide research tree in the Scholar's Study while keeping the sci-fi HUB MiniGame hidden.

### Visual, Architecture & UI Improvements
- **Dressed Stone Battlement (1m):** Replaced the 1m concrete wall (`Build_Wall_Concrete_8x1_C`) with a custom crenellated castle battlement mesh (`SM_FF_DressedStoneBattlement_1m`, 4 bevelled merlons with seamless 80 cm embrasure spacing across snapped 8m wall joints, wrought-iron tie cramps, 5 convex collision hulls) and dedicated build-menu icon; updated the 4m Dressed Stone Wall icon to be flat-topped to match in-game 4m walls.
- **Power Tower with Platform Icon:** Updated the build-menu icon to show the complete Power Tower with its elevated oak-and-iron gallery platform and climbable ladder.
- **Kiln Charcoal Recipe Naming:** Renamed the recipe from `Kiln Charcoal` to `Anthracite Coal (Kiln Charcoal)` so its shared output with mined Anthracite Coal is clear.
- **Frosttide Seasonal Naming:** Aligned Frosttide items, buildables, recipes, and the Scholar's Study research tree (`BPD_ResearchTree_XMas`) with Master Aldric's voiced Solstice narrative (all seasonal recipes work natively with Tiers 0–3 workshops and materials).

### Technical
- Maintained **strictly 2 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`.

## [0.2.4] - 2026-11-30

### Added & Changed
- **Sky Dragon & Hatchlings (Manta Replacement):**
  - Replaced the vanilla ambient Manta (`BP_Manta`) and its 8 trailing baby birds with a black Mountain Dragon (`SK_FF_Dragon`, 12k tris) and 8 animated skeletal hatchlings (`SK_FF_DragonHatchling`, 3k tris) using `MI_FF_BlackDragon` (parented to vanilla `MM_Creature` — zero extra mod ShaderMaps).
  - Authored seamless, zero-pop composite Fly+Glide flight loops (`8.00s` adult, `4.80s` staggered hatchlings) with streamlined swept-back limbs in flight.
  - Hooked `AFGManta::BeginPlay` (`OnMantaBeginPlay`) in `FantisVisualPatcher` so world-placed `BP_Manta` actors swap cleanly on load.
- **Handheld Portable Miner:**
  - Hooked `AFGPortableMinerDispenser` (`PatchHandheldPortableMiner`) to hide the vanilla first/third-person `SK_1PportableMiner_01` mesh and attach `SM_FF_HandDredgeRig_Item`.
- **The Keep (HUB) Sci-Fi Prop Cleanup:**
  - Suppressed remaining vanilla sci-fi HUB props (`HubCamera` / `HubCamera1` Niagara spheres, `SM_HubComputer_01`, `SM_HubMonitor_01`, `mMiniGame`, and `BP_NewtonsCradle` interactable actor) on `Build_TradingPost_C` and live `AFGBuildableTradingPost` instances.
- **AWESOME Shop Tier Overhaul (Phase 1 + Ladder & Walkways):**
  - Added data-driven per-class `ApplyShopTierSkins()` engine (`tools/generate_shop_skin_rules.py` -> `FantisShopSkinRulesGenerated.inl`, 100 Tier 2/3 rules) converting architecture families (ramps, stairs, quarter pipes, walls, roofs, pillars, barriers, fences, and all 6 `Build_Catwalk*` variants in `M_FF_WroughtIron`) to tier-appropriate materials.
  - Built custom Tier 2 medieval `SM_FF_Ladder` (oak rungs + wrought-iron side rails/brackets, 1,048 tris) and 5 `SM_FF_Walkway_{Straight,Turn,T,Cross,Ramp}` meshes (timber plank decks + wrought-iron railings, 660–1,452 tris) with 256/512px icons, wired to `Build_Ladder` and `Build_Walkway*` (`SM_Catwalk_*_01` instances).
- **Tooling:**
  - Added `tools/audit_shop_coverage.py`, `tools/generate_shop_skin_rules.py`, `tools/unity_unpack.py`, `tools/inspect_fbx.py`, `tools/render_clay.py`, `tools/models/dragon_textures.py`, `tools/models/dragon_mesh.py`, and `tools/models/build_t2_ladder_and_walkways.py`.
  - Extended `tools/ue_import_pipeline.py` with `skeletal_meshes` import + `skip_full_save`, and `FantisExtractor` with `--dump-assets`.

### Technical
- Maintained **strictly 2 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`.
- All C++20 progression core tests, Python tooling checks, and `./tools/check_env.sh` pass.
