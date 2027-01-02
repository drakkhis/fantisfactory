# FantisFactory Changelog

## [0.9.27] - 2027-01-02 (Beta)

### ⚡ TL;DR (Plain English)
- **Arcane Singularity Forge (Quantum Encoder) Input Belt Snap Fix:** Fixed a missing collision box on the front stone entry housing that prevented conveyor belts from snapping cleanly to the front and central input ports (making items roll to the port and stop without entering).
- **All 3 Solid Inputs & Output Verified:** All conveyor and pipe port bays now have solid collision matching vanilla coverage—after updating, dismantle and reconnect any affected input belts on existing Forges so they snap cleanly onto the port.
- **100% Save-Safe:** Core-only hotfix (`Media v1.2.9`, `Icons v1.3.3`, `Fauna v1.0.3`, and `Updater v0.2.0` unchanged).

### 📜 Full Details
#### Tier 9 Arcane Singularity Forge (`Build_QuantumEncoder_C`) Port-Bay `UCX` Collision Fix (`SM_FF_ArcaneSingularityForge`)
- Added 4 simple-collision (`UCX`) convex hulls in `tools/models/build_t9_machines_pack.py` (`NorthGateExt`, `In3Bay`, `PipeIn1Bay`, `SouthGateExt`; `6 → 10` hulls total) covering the North/South gate extensions and flank port bays to match vanilla `SM_QuantumEncoder_01` simple-collision coverage.
- Closed the `4.55 m` gap between `UCX_NorthDeck` and `Input1` / central `Input2` (`4.55 m → 0.00 m`) and brought all 6 conveyor/pipe ports within `0.00–0.10 m` of simple collision so `UFGFactoryConnectionComponent::FindOverlappingConnections` snaps cleanly in-game.
- Verified live on Satisfactory `1.2.6` across all 4 conveyor ports (`Input1`, central `Input2`, `InPut3`, `Output0`) on **Chrono-Arcane Matrix** with both `Mk.1 Wooden Roller Belt` and `Astral Conduit Belt Mk.6`, with strictly **5** `ShaderMapHash`es across all 4 cooked Windows shader formats.

## [0.9.26] - 2027-01-01 (Beta)

### ⚡ TL;DR (Plain English)
- **Cleaner Tier 5 Steam Ratios (Free Buff!):** The **Aether-Fired Boiler** now outputs **`72 m³/min`** of Superheated Steam instead of `69 m³/min` (`300 MW` instead of `287.5 MW`) using the exact same fuel and water—giving clean whole-number ratios for **Mithril Turbines** (`4:3`), **Astral Dynamos** (`5:3`), **Steam Superheaters** (`1:1`), and Superheated Steam crafting.
- **Straighter Endgame Power Rows:** Tier 7 **Astral Steam Dynamos** (Open & Condensing) now snap side-by-side cleanly every **2 foundations (`16 m`)**, lining up straight `1:1` with **Runic Aether-Core Boilers Mk.3**.
- **Runic Resonance Monolith Polish:** Aligned portal colliders, piers, roof ribs, and electric arc VFX on the Tier 8 **Runic Resonance Monolith (Alien Power Augmenter)**.
- **100% Save-Safe:** Existing `v0.9.25` worlds keep working with extra steam headroom (`kSteamBalanceVersionSinglePort600` unchanged at `2`), all Tier 3–7 steam ports stay `<= 600 m³/min` at `250%` overclock + Somersloop, and no `Media`/`Icons`/`Fauna` companion pack update is required.

### 📜 Full Details
#### Tier 5 Aether-Fired Boiler Ratio Pass (`FantisFactoryProgressionCore`, `FFBuildableSteamExpansion`, `FantisProgressionContent`)
- Snapped **Aether-Fired Boiler** Superheated Steam output from `69` to **`72 m³/min`** (`kAetherBoilerSpiritsSHSteamLiters` `6900 → 7200`, `kAetherBoilerVerdantSHSteamLiters` `6900 → 7200`, `kAetherBoilerTurbofuelSHSteamLiters` `9200 → 9600`) across **Distilled Aether Spirits** (`20 m³/min`), **Verdant Spirits** (`20 m³/min`), and **Turbofuel Spirits** (`7.5 m³/min`) with `180 m³/min` Pure Spring Water unchanged (`300 MW` gross thermal, `+20%` over the `250 MW` Aether Combustion Engine; `270 MW` open-loop net / `289.2 MW` closed-loop net).
- Locked the Superheated Steam line onto a clean `24 m³/min` grid (`72 / 72 / 96 / 120`): `4` Boilers → `3` Mithril Turbines (`3:4`, `1,200 MW`; `576 m³/min` Warm Condensate on a single Mk.2 pipe), `5` Boilers → `3` Astral Dynamos (`3:5`, `1,500 MW`), `1:1` Steam Superheaters, `2:3` Desuperheater Valves, whole-number Superheated Steam crafting splits, and exact **`80%`** closed-loop water return via **Condensing Mithril Turbines** (`144 / 180 m³/min`, `5` Boilers → `6` Cooling Towers).
- Updated `AFFBuildableAetherBoiler` & `Schematic_5-5` descriptions, expanded `test_progression_core.cpp` (cleaning up stale pre-`v0.9.25` `144`/`300` divisors on `S2–S5` & `A3–A10`), refreshed `README.md`, and registered the 4 steam-expansion producer classes in `tools/export_fantisfactory_recipes_csv.py`.

#### Tier 7 Astral Dynamo `16 m` Grid Snap & Tier 8 Monolith Alignment (`FFBuildableSteamTurbine`, `FFBuildableSteamExpansion`, `FantisVisualPatcher`)
- Tightened `ClearanceBox` X on both **Astral Steam Dynamo** and **Condensing Astral Dynamo** from `±810 cm` (`1620 cm`) to **`±795 cm` (`1590 cm`)** so side-by-side placement snaps at `16 m` (`2` foundations exact) with zero `1:1` manifold drift against **Runic Aether-Core Boiler Mk.3** (`±765 cm`).
- Included commit `99257ad`: aligned **Runic Resonance Monolith** (`SM_FF_RunicResonanceMonolith`) collider portals, piers, roof ribs, and electric arc VFX.

## [0.9.25] - 2027-01-01 (Beta)

### ⚡ TL;DR (Plain English)
- **6 new Steam Expansion buildings & water recycling (`Icons v1.3.3`):** Added **Steam Superheater** & **Desuperheater Valve** (Tier 4), **Aether-Fired Boiler** (Tier 5), **Condensing Mithril Turbine** & **Condensing Cooling Tower** (Tier 6), and **Condensing Astral Dynamo** (Tier 7) returning **80–100%** of water via **Warm Condensate**, with live Condensate gauges & Cooling Tower `NO POWER` alerts.
- **Single-port steam rebalance (`<= 600 m³/min`):** Rebalanced Tier 4–7 steam buildings to strictly **1 pipe per fluid** so Mk.2 pipes never bottleneck even at `250%` overclock + Somersloop, rebuilt **Arcane Boiler Mk.3** as single-water-port, and added a one-time migration notice + auto-unlocked Steam Expansion recipes on existing saves.
- **Tier 9 Arcane Singularity Forge & Hard Drive fixes:** Rebuilt `SM_FF_ArcaneSingularityForge` collars/manifolds/handwheels/collision, clarified **Starlight Condensate** & **Void Essence** lore, and aligned **Alternate: Steamed Copper Sheet** to Tier 5 (`Distillation Alembic`).

### 📜 Full Details
- Added `FFBuildableSteamExpansion`, `FantisCondensingTurbineUIPatcher`, `mSteamBalanceVersion = 2` migration notice (`FantisMaterialFinishes`), steam boiler audio hooks, 40 new/refreshed icons in `FantisFactoryIcons v1.3.3` (`0` shaders), and verified strictly `5` `ShaderMapHash`es across all 4 cooked Windows shader formats.

## [0.9.24] - 2027-01-01 (Beta)

### ⚡ TL;DR (Plain English)
- **Middle-click eyedropper now copies your custom finishes:** Middle-clicking a customized machine, **Mk.1/Mk.2 Pipe** (or **Pipeline Flow Indicator**), foundation, wall, or roof copies its FantisFactory Customizer wood/stone/metal finishes onto every new piece you place—working cleanly in Single-Player and on Dedicated Servers without overwriting Blueprint finishes.
- **Aether Combustion Engine (Fuel-Powered Generator) snaps flat with `Ctrl`:** Fixed an issue where holding `Ctrl` to snap two **Aether Combustion Engines** side-by-side lifted the new generator `2.24 m` into the air on tall stone legs; adjacent engines now sit flush at ground level with a crisp `10 cm` seam.

### 📜 Full Details
#### Middle-Click Sampled Customizer Finishes & Dedicated Server Replication (`FantisMaterialFinishes`, `FantisMaterialFinishCore`, `AccessTransformers.ini`)
- Added replicated ephemeral `UFFMaterialFinishPlayerComponent` on `AFGBuildGun` (`Server_SetSampledFinish`) so middle-click sampled finishes replicate strictly FIFO on the Build Gun actor channel alongside `Server_GotoBuildState` / `Server_ConstructHologram`.
- Hooked `UFGBuildGunStateBuild::OnActorSampled_Implementation`, `OnLightweightBuildableSampled_Implementation` (O(1) `ResolveRuntimeIndexFromLightweightRef`), `SetActiveRecipe`, `EndState_Implementation`, and `AFGBuildableHologram::ConstructInstance`, plus `AFGBuildablePipelineFlowIndicator` -> owning `AFGBuildablePipeline` lookup (`GetOwningPipelineForFlowIndicator`) and automatic finish mirroring on spawned flow indicators.
- Added pure-C++20 `ResolveSampledConstructFinishPacked` and unit tests in `FantisFactory/Tests/test_material_finish_core.cpp` verifying exact-class inheritance, Blueprint finish preservation, and exclusion of auto-spawned child holograms (poles/supports).

#### Aether Combustion Engine (`Build_GeneratorFuel_C`) Side-by-Side Ctrl-Snap Fix (`SM_FF_AetherCombustionEngine`)
- Tightened `ACE_EastWestArm` in `tools/models/build_t5_machines_pack.py` from `±10.40 m` to `±9.95 m` (`hy0 = 3.70 m`, `hy1 = 3.45 m`) and `UCX_SM_FF_AetherCombustionEngine_04`/`_05` from `±10.35 m` to `±9.88 m`, keeping all 8 `Foot_01..Foot_08` leg sockets seated inside solid basalt while eliminating the `-12.9 cm` overlap that caused adjacent `UFGFactoryLegsComponent::TraceFeetOffsets` sweeps to hit `UCX_04`/`UCX_05` at `Z = +224 cm` (`+31.8 cm` mesh / `+38.5 cm` UCX clearance on `±X`).

## [0.9.23] - 2026-12-31 (Beta)

### ⚡ TL;DR (Plain English)
- **Pipe Junctions, Flow Indicators & Pipes now customize cleanly everywhere (including Dedicated Servers):** Restyling **Mk.1 Copper / Mk.2 Mithril Pipes**, **Pipeline Flow Indicators** (Split Cage), and **Brass Pipe Junctions** (Cross & T) in the Customizer (`[X]`) now sticks reliably after clicking—both in Single-Player and on Dedicated Servers.
- **No more bright orange pipe fittings:** Fixed an issue where unpainted **Pipe Junctions**, **Valves**, **Pumps**, **Cisterns**, and **Pipe Supports** were tinted solid FICSIT orange instead of showing their natural iron, brass, and copper finishes (and snapped back to orange when customized).
- **Two-tone Pipe Junctions (`FantisFactoryIcons v1.3.2`):** Rebalanced Cross & T Pipe Junctions into structural **Wrought Iron** bodies (`Primary Metal`) with **Antique Brass** flanges & trim (`Accent Trim`) and refreshed their Build Menu icons.

### 📜 Full Details
#### Dedicated Server Full-Actor Finish Replication & Flow Indicator Mirroring (`FantisMaterialFinishes`, `FantisMaterialFinishCore`, `FantisVisualPatcher`)
- Added replicated-only `FFFActorFinishArray ActorEntries` (`FFastArraySerializer` with authoritative `bStockVanillaPaint` flag) to `AFFMaterialFinishSubsystem` so `DORM_Initial` / `NetUpdateFrequency=0` buildables (Pipe Junctions, Pipe Supports, Flow Indicators) replicate custom finishes reliably without altering `.sav`/`.sbp` persistence on `UFFMaterialFinishComponent`.
- Guarded `FlushNetDormancy()`/`ForceNetUpdate()` with `IsActorInitialized()`, mirrored spline pipeline finishes onto paired `AFGBuildablePipelineFlowIndicator` actors (including dynamically spawned `FF_PipeSight_Ring_0..2` pulse rings), hooked primary-base `AFGBuildable::OnRep_CustomizationData` and `AFGBuildable::EndPlay`, and fixed Dedicated Server spline pipe material selection (`GetPipeBaseSplineMaterial`, `SecondaryBias = -1.0f`, `Data[9] = 0.88f` stock metallic).

#### Satisfactory 1.2 Slot 16 & Slot 17 Stock Swatch Detection (`FantisFactoryProgressionCore`, `tools/ue_import_pipeline.py`, 86 opaque `UMaterial`s)
- Added Satisfactory 1.2's `(0.952941, 0.301961, 0.066667)` / `(0.952941, 0.301961, 0.066667)` (`SwatchDesc_Slot17` Pipeline Swatch) and `(0.109804, 0.109804, 0.109804)` / `(0.109804, 0.109804, 0.109804)` (`SwatchDesc_Slot16` Foundation Swatch) pairs to `IsFantisPaintActive` and all 86 opaque `M_FF_*` / `MM_FF_CustomizerPBR` shaders (keeping strictly **5** cooked `ShaderMapHash`es across all 4 shader formats).

#### Pipe Junction Split-Channel Materials & Icons (`SM_FF_BrassJunction_Cross`, `SM_FF_BrassJunction_T`, `FantisFactoryIcons v1.3.2`)
- Rebalanced structural manifold bodies to `M_FF_WroughtIron` (`PrimaryMetal`) and outer flanges/collars/finials to `M_FF_Brass` (`AccentMetal`), with refreshed `256px`/`512px` icons (`0` shaders) and expanded pure-C++20 tests in `test_material_finish_core.cpp` and `test_progression_core.cpp`.

## [0.9.22] - 2026-12-31 (Beta)

### ⚡ TL;DR (Plain English)
- **Customize your Pipes (`FantisFactoryIcons v1.3.1`):** Restyle **Mk.1 Copper** and **Mk.2 Mithril Pipes** in the Customizer (`[X]`) with separate **Barrel** and **Banding** finishes (automatically matched on Pipeline Flow Indicators), plus smoother dismantling on painted builds and Dedicated Servers.
- **Complete Fantasy UI & Menu Polish:** Finished our dark mahogany, walnut & brass visual pass across **Machines & Guild Shop** (dark recessed Input/Output panels, legible text, clean tab headers, themed Copy/Paste/Standby/Sort/Trash bar), **Coach Depots & Vehicles** (fixed white status box, framed fuel & vehicle controls, matching Take All / Store All buttons, walnut Vehicle Path search), **Spire of Ascension** (clean circular milestone badges, restored phase previews, brass lever mounting plate & clear Load/Seal/Send hierarchy), and **Hearth Burners / Fuse Boxes** (warm ember power bar, recessed walnut & brass fuse lever, crisp power graph).
- **Self-Updating FantisFactory Updater (`updater-v0.2.0`):** One click inside the updater (or `--self-update` via CLI) safely downloads, SHA-256-verifies, swaps, and relaunches the updater automatically.

### 📜 Full Details
#### Pipe Customizer Finishes & Lightweight Dismantle Hardening (`FantisFactoryIcons v1.3.1`)
- **Spline Pipe Finishes (`SM_FF_CopperPipe_Mk1`, `SM_FF_MithrilPipe_Mk2`, `FantisMaterialFinishes`):**
  - Split spline pipe materials into independent **Barrel** vs. **Banding** slots, added the Mk.2 Mithril paint mask, and forwarded Split Cage finishes automatically to attached Pipeline Flow Indicators.
  - Added 96 dedicated `T_FF_PipeFin_*` textures in `FantisFactoryIcons v1.3.1` (`0` shaders) and updated `FantisFactory.uplugin` to depend on `FantisFactoryIcons ^1.3.1`.
- **Customizer & Dedicated Server Stability:**
  - Auto-cleared conflicting vanilla finishes when applying FantisFactory finishes, suppressed broken hover preview actors, and hardened Dedicated Server / cross-HISM lightweight dismantle and snap index collision handling.

#### Full Fantasy Slate/UMG UI Theme & Contrast Overhaul (`FantisUIThemeCore`, `FantisUIThemePatcher`)
- **Manufacturers & Guild Shop (`Widget_Manufacturing_C`, `Widget_SlidingTabs_Button_C`, `Widget_Window_DarkMode_C`):**
  - Themed `InputOverlay`/`OutputOverlay` (`Widget_ManufacturingIOSlot_C`) with dark recessed walnut panels, added backing-aware text contrast (`mRecipeAmount`, `URichTextBlock`), raised content backing alpha to `1.0` to eliminate right-side HUD bleed-through, and guarded `RenderOpacity` lifting on hidden/sliding tabs.
  - Themed `mBottomBar`, `BPW_CopyPasteButtons_C`, `Widget_StandbyButton_C`, and `Widget_PlayerInventoryAddon_C::mTrashBG`; fixed sliding-tab icon/label overlap and top-left counter clipping; polished Guild Shop title/sub-label layout.
- **Vehicles (`Widget_DockingStation_C`, `Widget_VehicleTrunk_C`, `BPW_VehiclePathManager_C`, `Widget_Map_C`):**
  - Registered `Widget_DockingStation_C::mStationBG` (`MI_UI_TruckStBG` / `MI_UI_TruckStFluidBG`) for mahogany chassis theming and fluid-station swap restoration (`GActiveChassisBgImages`), guarded unbound `BPW_TruckStatus_C::mIcon` to eliminate the solid white box, styled `BPW_OnOffSwitch_C`, and added inner walnut/brass borders framing `VEHICLE STATION DATA`, fuel slots, and vehicle settings.
  - Scoped gold ritual button styling strictly to the Phase 5 Ascension Console while routing general `TAKE ALL`/`STORE ALL` buttons to cohesive mahogany/brass styles; added `mDiv` divider handling, `BPW_TrainMenuLabel_C` sub-header bars, walnut `mSearch` input styling, and post-layout map/info backing.
- **Spire of Ascension (`BPW_SpaceElevator_C`, `BPW_SpaceEleavtorPhaseScreen_C`, `BPW_SpaceElevatorSlot_C`):**
  - Kept `mCompletedCheckmarkBG` as a circular `AccentBronzeBadge` behind `mCompletedCheckmark`, styled milestone titles (`mName`) in `TextTitleGold()`, harmonized `mCapsule` to aged umber, restored `T_UI_FF_Spire_Phase0..4` phase screen previews with lossless toggle-OFF, toned `mLeverScreen` and subordinate inactive `LOAD`/`SEAL`/`SEND` steps, and injected a recessed 6-layer brass-mounted dispatch backing plaque with track rails and end-stops behind `mLever`.
- **Hearth Burner, Fuse Box & Power Circuit Graph (`Widget_Generator_C`, `Widget_Fusebox_C`, `Widget_PowerCircuitGraph_C`):**
  - Routed generator thermal `mProgress` bars to `BrushTubeFillEmber`, gave `Widget_Fusebox_C::SwitchBackground` a recessed walnut well and brass-tinted `mLever` (`MM_UI_FuseLever`) with animation-safe `OffLight`/`OnLight` `Brush.TintColor` pulsing and guarded alpha-0 `HandleSlider`, added post-layout `mBackground` coverage on generator display modules, and protected `Widget_PowerCircuitGraph_C` (`mGraphFrame` brass bezel + `mWhiteBG` vellum card).
- **Preserved Invariants & Tests:**
  - Preserved all native animations, `MM_UI_InventorySlot` / `MM_UI_CostSlotProgressBar` / `MM_UI_AOClock_SlotBG` / `MM_UI_OverclockingSlider` / `Material_UI_MapFog` / `MM_UI_FuseLever` MIDs, `Widget_AutoButtonHint_*`, strictly **5** cooked `ShaderMapHash`es across all 4 shader formats, and lossless toggle-OFF snapshot/restore, backed by expanded pure-C++20 tests in `FantisFactory/Tests/test_ui_theme_core.cpp`.

#### FantisFactory Updater `v0.2.0` (`updater-v0.2.0`)
- Added built-in in-app GUI and `--self-update` CLI self-updater checking `updater-v*` releases with SHA-256 + PE/ELF magic verification, exclusive lockfile, atomic `.old` backup swap with rollback on failure, and startup cleanup (`31/31` Cargo unit tests).

## [0.9.21] - 2026-12-30 (Beta)

### ⚡ TL;DR (Plain English)
- **A Lovecraftian sky titan breaks through after the final Spire launch!** Completing Phase 5 (Space Elevator) now turns the sky, portal, and lightning deep blood crimson as a colossal **1.2 km Star-Eater Mantle** crawls out of a sky rift, descends directly over the Spire of Ascension wrapped in crackling crimson plasma wisps and sparks, and flies off into the distance.
- **Brand-new voiced finale (`FantisFactoryMedia v1.2.9`):** Master Aldric's victory speech is now interrupted by a haunting, layered **Eldritch Choir** voice with custom emergence, presence, departure, and distant-call sky sound effects—plus matching speaker subtitles.
- **Permanent post-game sky patrol (toggleable):** After the finale finishes, the Star-Eater glides high beyond the map border as a living post-game landmark *(toggle anytime in **Mod Config → Enable Post-Game Eldritch Patrol**; fully Photosensitive Mode safe)*.
- **Replay anytime:** Watch or re-test the full emergence finale in-game anytime with the console command `ff.TestEldritch`.

### 📜 Full Details
#### Post-Launch Eldritch Emergence Finale, Blood-Crimson Sky & Sky-Scale Somersloop VFX
- **Star-Eater Mantle Hero Asset (`FantisFactoryFauna v1.0.3`):**
  - Added rigged hero skeletal mesh `SK_FF_EldritchHorror` (`119,921` tris, `81` bones on `FF_Eldritch_Armature` with exact 1:1 animation scale across RefPose and all 4 sequences, 4× 4K `MM_Creature` PBR maps, `0` shaders, `RemoteVersionRange: ^1.0.3`).
  - Authored 4 custom AnimSequences (`A_FF_Eldritch_Emerge`, `A_FF_Eldritch_Proclaim`, `A_FF_Eldritch_Depart`, `A_FF_Eldritch_PatrolGlide`) with procedural generation/export pipelines (`tools/models/eldritch_horror_mesh.py`, `tools/models/eldritch_textures.py`).
- **Choreography, Blood-Crimson Sky & Bone-Anchored Somersloop VFX (`FantisFactory v0.9.21`):**
  - Added pure-C++20 epilogue timeline (`RiftTearAlpha`, `DescentProgress`, `SpireLoomStartSec = 55.0f`, `DepartEndSec = 91.0f`) and deterministic out-of-bounds horizon patrol (`EvaluateEldritchHorizonPatrol`) in `FantisFactoryProgressionCore.h` with unit test coverage in `FantisFactory/Tests/test_progression_core.cpp`.
  - Built a layered lower-sky distortion rift (`2.15 km` above Spire crown), 3-surge labored emergence crawl, constant `1,200 m` (`Scale = 120.0f`, zero-shrink) Spire descent down to `480 m`, sweeping Cubic Bezier flyoff, and persistent horizon patrol controlled by Mod Option `EnablePostGameEldritchPatrol` (default `true`) plus console commands `ff.TestEldritch`, `ff.TestEldritchPatrol`, and `ff.StopEldritch`.
  - Tuned `SK_FF_EldritchHorror` emissive veins to crisp arterial blood crimson (`EmissiveColor = (0.88, 0.012, 0.025)`, `EmissiveIntensity = 1.85–2.95`, `GlowIntensity = 1.0`) with zero ACES white bloom blowout.
  - Built a distance-immune, bone-anchored sky-scale Somersloop particle system (`0` new shaders — strictly **5** unique `ShaderMapHash`es across all 4 cooked Windows shader formats): 24 pooled camera-facing volumetric crimson plasma wisps (`SM_FF_CisternGasLayer` + `M_FF_CisternGas`), 44 pooled rising spiraling spark motes (`SM_FF_Spell_SparkMote` + `M_FF_EmberGlow`), and 8 crackling wing/body lightning tendrils (`SM_FF_MonolithLightningArc`), all cleanly gated in Photosensitive Mode.
  - Corrupted sky runes (`State.RingGlowMIDs`, `VortexGasMID`), overhead portal layers, lower distortion rift, per-arc lightning MIDs (`RiftArcMIDs[0..5]`), and `SkyMoodPPComp` to pure deep blood crimson (`G = 0, B = 0` linear tints below ACES desaturation knee) with zero pink/lavender/cyan leak.
- **Voiced Finale, Sky SFX & Narrative Switching (`FantisFactoryMedia v1.2.9`, `FantisNarrativePatcher`):**
  - Synthesized and mastered 17-segment `VO_MSG_PA_Outro` (`132.56s`, 9 Master Aldric lines + 5 layered Eldritch Voice lines + 3 dramatic pauses) plus 4 mastered `48 kHz` sky creature SFX (`SW_FF_Eldritch_{Emerge,PresenceLoop,Depart,DistantCall}`, `0` shaders).
  - Upgraded `FantisNarrativePatcher` for multi-sender `Sender_ADA_C` / `Sender_Aliens_C` speaker switching while preserving the active speaker portrait across pauses, added `customTimeline` validation in `tools/audio/validate_narrative_scripts.py`, and aligned `tools/env.sh` default SatisSwap profile path (`FanyisFactory Testing`).

## [0.9.20] - 2026-12-30 (Beta)

### ⚡ TL;DR (Plain English)
- **Swap Wood, Stone & Metal finishes on machines AND architecture!** Open the **Customizer** (`[X]`) → **Finishes & Glamours** to independently restyle **Wood**, **Stone**, **Primary Metal**, and **Accent Trim** on machines, frames, beams, catwalks, walkways, pillars, railings, fences, roofs, doors, windows, poles, and logistics.
- **Paint Foundations, Walls & Metal Roofs freely — and save them in Blueprints!** Any plain foundation, ramp, quarter-pipe, wall, ramp wall, or metal roof can switch directly to any **Wood**, **Stone**, or **Primary Metal** finish while keeping your paint swatches, floor patterns, and aligned textures—and applied finishes now save inside **Blueprints** and persist cleanly across reloads and Dedicated Servers.
- **32 finishes & 6 new Guild Shop packs (`FantisFactoryIcons v1.3.0`):** Free starter finishes and per-channel / full reset tools unlock automatically with the Customizer, with **16 brand-new 2K textures** *(Golden Pine, Silver Maple, Rich Redwood, Pale Birch, Smoked Ebony, Weathered Driftwood, Warm Sandstone, Red Granite, Blue-Grey Slate, Mossy Ancient Stone, Obsidian Ashlar, Forged Bronze, Aged Pewter, Blued Tempered Steel, Blackened Damascus, Orichalcum Rose Gold)* unlockable across 6 AWESOME Shop packs.
- **Snugger Nudging, Walkway Snap & Linux Dedicated Server stability:** Nudging locked (`[H]`) buildings now checks tight mesh collision so machines and architecture can sit snugly without phantom clearance blocks, machine holograms no longer falsely catwalk-snap to each other, and Linux Dedicated Server clearance hooking is hardened against startup crashes.

### 📜 Full Details
#### 4-Channel Customizer Material Finishes (Machines, Logistics & Full Lightweight Architecture)
- **Native `CC_Skin` Finish & Reset Catalog (`FantisMaterialFinishCore`, `FantisMaterialFinishes`):**
  - Added 48 native `UFGFactoryCustomizationDescriptor_Skin` / `UFGCustomizationRecipe` pairs organized into 4 Customizer subcategories (**Timber Finishes**, **Stonework Finishes**, **Primary Metal Finishes**, **Accent Trim Finishes**) plus global **Reset All Finishes** and per-channel resets.
  - Added 1 free starter schematic (`USchematic_FF_CustomizerFinishes_Starter`, auto-granted once the Customizer is unlocked) and 6 AWESOME Shop packs (**Timber I/II**, **Stonework I/II**, **Metals I/II**) under `USC_RSS_FF_MaterialFinishes`.
  - Parameterized master shader `MM_FF_CustomizerPBR` reuses the shared 5-sampler world-space anti-tiling & Customizer tint/pattern graph (`0` new base shaders — strictly **5** unique `ShaderMapHash`es across all 4 cooked Windows shader formats).
  - Preserves protected surfaces (`M_FF_PortVoid`, glows/emissives, clear cistern glass/liquid/gas, belts, pipes, rails, leather, canvas, straw, cloth, unpainted indicator lantern cages).
- **Full Machine, Lightweight Architecture & Blueprint Persistence (`ApplyActorFinishes`, `ApplyLightweightFinishes`, `AFFMaterialFinishSubsystem`, `UFFMaterialFinishComponent`):**
  - Automatically classifies and syncs `mFactorySkinClass` across all buildable CDOs, full Blueprint hierarchies, custom C++ buildables, loaded-save actors, and pooled lightweight temporary buildables (client & Dedicated Server).
  - Fixed lightweight instance re-instancing to preserve `FInstanceOwnershipHandle::Owner` (`TempBuildable` while hovered), `FLightweightBuildableInstanceHandleMetadata`, `CustomPrimitiveData`, and `TempBuildable->mInstanceHandles`, enabling live hover preview, painting, swatch/pattern preservation, SaveGame persistence, and FastArray Dedicated Server replication across foundations, walls, ramps, quarter-pipes, beams, frames, catwalks, walkways, pillars, roofs, stairs, fences, railings, and barriers.
  - Added Blueprint save/load persistence (`UFFMaterialFinishComponent` implementing `IFGSaveInterface`, lightweight `AFGLightweightBuildableSubsystem::AddFromBuildable` transfer, `OnBuildEffectFinished` / `OnLegacyBuildEffectFinished` finish re-application, `World->IsGameWorld()` guards to skip `FactoryBlueprintWorld` preview actors, and full-actor `IsBigOffsetHidden` preservation during build effects), plus server-authority and `AFGRecipeManager::IsRecipeAvailable` validation on `Server_ExecutePaint` and location-proximity reconciliation for saved lightweight finishes on load.
  - Enabled monolithic cross-family Wood / Stone / Primary Metal swaps (`ChannelMask_MonolithicArch`) on single-surface foundations, walls, ramp walls, and Patina Copper roofs (`M_FF_PatinaCopperRoof` moved to `PrimaryMetal`), while preserving independent 4-channel control on multi-material buildings and machines.
  - Added pure-C++20 core unit test suite (`FantisFactory/Tests/test_material_finish_core.cpp`).
- **Companion Pack (`FantisFactoryIcons v1.3.0`):**
  - Added 16 new seamless `2048×2048` PBR texture sets (BaseColor, DirectX Normal, packed ORM) and 47 Cycles-rendered medallion & shop pack icons (`0` shaders).

#### Tight Nudge Clearance, Walkway Snap & Release Hardening
- **Tight Mesh Nudge Clearance (`FantisNudgeClearanceCore`, `FantisVisualPatcher`):**
  - Registered tight mesh collision boxes (`GNudgeTightMeshBoxesByClass`) and downgraded false bounding-box hard blocks (`COR_Block`) to soft clearance (`COR_Soft`) when a hologram is locked (`[H]`) or nudged (never bypassing `CT_BlockEverything`).
  - Hardened Linux Dedicated Server clearance hooking by using `AFGHologram::CheckClearance` post-hook on `#if PLATFORM_LINUX` (avoiding short-jump prologue trampoline corruption on `TestClearanceOverlap`), keeping `TestClearanceOverlap` hooking on Windows.
  - Added pure-C++20 unit test suite (`FantisFactory/Tests/test_nudge_clearance_core.cpp`).
- **Walkway Snap Hologram Isolation (`FantisWalkwaySnapPoints.inl`):**
  - Matched vanilla `EAPU_BuildableOnly` semantics so `APT_Walkway_C` snap points are only exposed on placed `AFGBuildable` actors (not on holograms), preventing non-walkway machine holograms from catwalk-snapping to each other.
- **Manifest & Packaging Guards (`FantisFactoryFauna`, `tools/package_release.sh`, `tools/package_asset_packs.sh`):**
  - Aligned `FantisFactoryFauna.uplugin` `RemoteVersionRange` to `^1.0.2` and `FantisFactory.uplugin` `IsBetaVersion: true`.
  - Added `--force-overwrite` protection against silent `.smod`/server-zip desync and an automated cooked client `ShaderMapHash == 5` verification gate in `tools/package_release.sh`.

## [0.9.19] - 2026-12-29 (Beta)

### ⚡ TL;DR (Plain English)
- **Fixed the Hypertube Branch (Pneumatic Branch Manifold):** Rebuilt it to match the game's true 120° Y-branch shape and direction so all 3 tube ports line up cleanly—with a Sun-Gold & cyan entry collar and top rim arrow clearly marking the single-trunk side where you can split paths.
- **See-through crystal-glass Hypertube Junctions:** Replaced the solid metal covers on both the **Pneumatic 3-Way Junction** and **Pneumatic Branch Manifold** with clear crystal-glass sleeves and open top skylights so you can see the glowing blue direction arrows inside as you approach and press **`[E]`** to cycle travel direction.
- **Clearer Build Menu tooltips & refreshed icons (`FantisFactoryIcons v1.2.8`):** Updated both descriptions to explain pressing **`[E]`** *(plus the one-way single-trunk branching rule on Branches)* and refreshed their Standard, High-Contrast, and Monochrome icons.

### 📜 Full Details
#### Crystal-Glass Hypertube Junctions, True 120° Y-Branch Alignment & Build Menu Clarity
- **Pneumatic Branch Manifold (`SM_FF_PneumaticTube_Branch`, `Build_HypertubeTJunction_C`):**
  - Rebuilt from the legacy misaligned 90° T-shape to match the cooked `Build_HypertubeTJunction` `ColoredInstancedMesh` transform (`Yaw = 0°`, arms at Blender `0° / 180° / 240°` aligned dead-center to `Connection0` `(+229.8, 0, 0)`, `Connection1` `(-252.0, 0, 0)`, and `Connection2` `(-116.1, +201.1, 0)`), with matching `Yaw = 0°` trunk & spur `UCX` collision boxes (`3,904` tris, `0` new shaders).
  - Added a diegetic double Sun-Gold collar with glowing cyan pips on the `+X` entry arm (`Connection0`) and a proud top-rim Y-fork chevron emblem so players can immediately identify the one-way branching entry side.
- **Crystal-Glass Viewing Windows (`SM_FF_PneumaticTube_Junction` & `SM_FF_PneumaticTube_Branch`):**
  - Replaced opaque copper tube barrels and solid iron roof decks across both junctions (`3,712` / `3,904` tris) with single-walled `M_FF_ClearCisternGlass` sleeves, 4 slim diagonal copper spine ribs, and open-ring crystal-glass skylights so vanilla `NS_JunctionOutputSelection` glowing blue active-path chevrons remain clearly visible from both inside approaching tubes and outside.
- **C++ Tooltips & Defensive Hardening (`FantisProgressionContent`, `FantisVisualPatcher`, `FantisUIThemeCore`):**
  - Updated Build Menu descriptions for both `Build_HyperTubeJunction_C` and `Build_HypertubeTJunction_C` with accurate crystal-glass & 120° Y-branch wording, `[E]` direction-cycling hints, and the Branch's one-way single-trunk rule.
  - Set `O.bOwnClassBlueprintOnly = true` on both `Stage4_PneumaticTubeJunction` and `Stage4_PneumaticTubeBranch` overrides to isolate parent/child Blueprint hierarchy walks, and added `Widget_HyperTubePathSelector` to `IsCompactHudOrHintWidgetClass(...)`.
- **Build Menu Icons (`FantisFactoryIcons v1.2.8`):**
  - Regenerated and parity-audited Standard (`256`/`512`), High-Contrast (`T_Icon_HC_*`), and Monochrome (`T_Icon_Mono_*`) icons for both `PneumaticTubeJunction` and `PneumaticTubeBranch` (`0` audit violations, `0` shaders).

## [0.9.18] - 2026-12-28 (Beta)

### ⚡ TL;DR (Plain English)
- **Spinning Arcane Armillary Sphere on Somerslooped machines:** Slotting a Somersloop into any production machine now wraps its Indicator Lantern (Flame Cage) in a counter-rotating brass & violet-rune Armillary Sphere with swirling purple arcane particles in the middle so slooped machines are impossible to miss (even when idle).
- **Fixed red metal Flame Cages & clearer Status Flames:** The metal lantern cage and post now always stay dark wrought iron & brass—only the 3D flame inside changes color (**Green** = running optimal, **White** = Overclocked with Power Shards, **Yellow** = standby or running below 95% efficiency, **Red** = no power / paused / error).
- **Restored Somersloop sparks & faster moving parts:** Restored vanilla Somersloop energy effects across all 10 boostable machines and scaled animated machine gears, wheels, and presses to spin faster with Overclocking and Somersloops *(capped smoothly in Photosensitive Mode)*.
- **Distinct Sky Dragon roars (`FantisFactoryMedia v1.2.8`):** Replaced the Sky Dragon roar sound effects with deep, unmistakable dragon growls so they no longer sound like the Power Cut alarm.

### 📜 Full Details
#### Somersloop Arcane Armillary Sphere, Center Niagara VFX, Unpainted Lantern Cage Fix & New Sky Dragon Roars
- **Somersloop Arcane Armillary Sphere (`SM_FF_SloopArmillaryOuter`, `SM_FF_SloopArmillaryInner`):**
  - Modeled and imported a `~2.04 m` outer-diameter hollow-center brass, wrought-iron, and glowing amethyst Armillary Sphere (`3,552` combined tris, zero Z-fighting, strictly `0` new base shaders — preserves `5` `ShaderMapHash`es) attached directly to each slooped machine's Gothic Flame Cage (`UFGProductionIndicatorInstanceComponent` at UE local `(0, -28, 250)` cm, with graceful fallback on machines without an indicator component).
  - Outer shell rotates purely around local Z so its hollow south brass polar collar (`r_inner = 0.11 m`) orbits cleanly around the wrought-iron lamp post; inner crossed gimbal rings counter-rotate with gentle `±8°` precession clear of the roof, finial, and post, accelerating smoothly with production boost & clock speed and staying visible at idle so players can easily spot slooped machines.
- **Swirling Center Arcane Particle Effects & Restored Vanilla `AOP_*` Sockets (`FantisVisualPatcher`):**
  - Attached built-in vanilla Somersloop Niagara VFX directly inside the center of the Armillary Sphere around the Flame Cage (`NS_AO_FlameSparse` constant violet aura while slooped + `NS_AO_Sparks` lively arcane motes while producing, automatically suppressed in Photosensitive Mode and distance-culled beyond `180 m`).
  - Added runtime `CopyAndFitAlienOverclockingSockets()` to copy and proportionally fit vanilla `AOP_*` sockets onto all 10 production-boostable FantisFactory machine meshes (`Smelter`, `Constructor`, `Assembler`, `Foundry`, `Manufacturer`, `Refinery`, `Blender`, `Particle Accelerator`, `Converter`, `Quantum Encoder`) before mesh replacement, restoring native Somersloop energy effects.
  - Wired live boost/overclock updates via `SUBSCRIBE_UOBJECT_METHOD_AFTER` hooks on `AFGBuildableFactory` (`SetPendingProductionBoost`, `SetCurrentProductionBoost`, `OnRep_PendingProductionBoost`, `OnRep_CurrentProductionBoost`, `OnRep_IsAlienOverclocked`) plus game-thread mid-cycle removal cleanup and `AccessTransformers.ini` friendship.
- **Global Lantern Metal Cage Fix & Pure Status Flame (`MI_FF_LanternIron_Unpainted`, `MI_FF_LanternBrass_Unpainted`, `FantisFactoryProgressionCore`):**
  - Resolved a global Customizer bug where `SM_FF_IndicatorLantern`'s `M_FF_WroughtIron` / `M_FF_Brass` slots (`PaintChannel = 2.0`) read `UFGProductionIndicatorInstanceComponent`'s `PerInstanceCustomData[3]` (`Flame.B`) as `SecondaryColor.R`, turning the metal cage bright red whenever a machine was Overclocked or Slooped. Assigned two zero-shader unpainted Material Instances (`PaintChannel = 0.0`, `PaintTintStrength = 0.0`, `PaintFinishInfluence = 0.0`) to `SM_FF_IndicatorLantern` and the Armillary Sphere.
  - Standardized the 3D lantern flame inside the cage strictly to machine status colors: **Green** (running optimal), **White** (Overclocked with Power Shards), **Yellow** (standby / not producing / `< 95%` efficiency when productivity monitoring is active), and **Red** (no power / paused / error).
  - Scaled all factory animated parts in `TickVisualAnimations` smoothly via accumulated `AnimPhase` using `ComputeFactoryAnimSpeedScale()` (with full pure-C++20 unit test coverage in `test_progression_core.cpp`).
- **Sky Dragon Roar SFX Overhaul (`FantisFactoryMedia v1.2.8`):**
  - Replaced `SW_FF_Dragon_Roar_01` and `SW_FF_Dragon_Roar_02` with deeper, distinct dragon growl audio (`ANIMAL_Dragon_Growl_03` / `ANIMAL_Dragon_Growl_04`, `0` shaders) so ambient Sky Dragon roars are immediately distinguishable from the electrical Power Cut alarm.

## [0.9.17] - 2026-12-27 (Beta)

### ⚡ TL;DR (Plain English)
- **Stronger, sturdier Coach & Fluid Coach Depots (Truck Stations):** Rebuilt the vehicle overhang roofs on both depots with heavy stone, timber, and iron support trusses so they look rock-solid instead of flimsy.
- **Clockwork Grand Assembler (Manufacturer) roof access:** Added wrought-iron roof guardrails with 4 walkway snap gates and a working climbing ladder up to the roof deck.
- **Fixed Alchemical Bottler (Packager) & Calcinator (Blender) ladders:** Moved both ladders clear of snapped walkways and deck overhangs and wired up full working climbing from the ground all the way to the top catwalks.
- **Updated Build Menu icons:** Refreshed all 5 building icons across Standard, High-Contrast, and Monochrome styles.

### 📜 Full Details
#### Sturdy Coach Depot Canopies, Grand Assembler Roof Rails & Climbable Machine Ladders
- **Coach Depot (`SM_FF_CoachDepot`, Truck Station) & Fluid Coach Depot (`SM_FF_FluidCoachDepot`, Fluid Truck Station):**
  - Rebuilt both overhanging vehicle canopies with monumental dressed-stone piers, heavy cantilevered mahogany & oak hammer-beam trusses, diagonal knee braces, wrought-iron tension ties, and purlin rafters so both vehicle bays look structurally grounded and heavy.
- **Clockwork Grand Assembler (`SM_FF_ClockworkGrandAssembler`, Manufacturer):**
  - Flushed the rooftop deck to `Z = 7.40 m`, added perimeter wrought-iron guardrails with 4 open `4.08 m` walkway boarding gates (aligned to updated `FantisWalkwaySnapPoints.inl` snap points at `Z = 740 cm`) and brass finial bollards, and added a full-height Rear-East climbing ladder with a `1.21 m` top gate, continuous vertical backstop UCX (`UCX_SM_FF_ClockworkGrandAssembler_LadderWall`), and relocated/rescaled `BP_LadderComponent2` (`FantisVisualPatcher.cpp`).
- **Alchemical Bottler (`SM_FF_AlchemicalBottler`, Packager):**
  - Relocated the ladder off the `-X` walkway/deck-overhang side onto the `+Y` output corner stone pier (clear of both `+/-X` snapped walkways, adjacent Bottlers, and belt/pipe ports), opened a wide rooftop gate in `AB_UpperRailN`, re-anchored `AB_IndStrut` onto the vat hoop for clear `-X` upper-deck walking, added a continuous vertical backstop UCX (`UCX_SM_FF_AlchemicalBottler_LadderWall`), and wired `BP_LadderComponent` in mesh-local space (`FantisVisualPatcher.cpp`).
- **Pressurized Alchemical Calcinator (`SM_FF_AlchemicalCalcinator`, Blender):**
  - Replaced the floating `-X` ladder with a grounded two-stage `-Y` service ladder system (ground `Z = 0` → lower plinth `Z = 1.78 m` → X-braced upper ladder tower to `Z = 7.91 m` catwalk with open `1.20 m` top gate), switched `UCX_SM_FF_AlchemicalCalcinator_CoreTop` to a tapered octagonal dome and raised `AC_FlueBridge_S/N` overhead for unobstructed upper-deck traversal, added continuous vertical backstop UCX walls (`LowLadWall` & `UpLadWall`), and wired `BP_LadderComponent1` & `BP_LadderComponent2` while disabling unused vanilla stubs (`FantisVisualPatcher.cpp`).
- **Build Menu Icons (`FantisFactoryIcons v1.2.7`):**
  - Regenerated and parity-audited Standard (`256`/`512`), High-Contrast (`T_Icon_HC_*`), and Monochrome (`T_Icon_Mono_*`) icons for all 5 updated machines (`0` audit violations, `0` shaders).

## [0.9.16] - 2026-12-27 (Beta)

### ⚡ TL;DR (Plain English)
- **Conveyor Lifts now have real openings!** Items no longer pass straight through solid covers at the top, bottom, or belt connections on any Conveyor Lift (Mk.1–Mk.6).
- **Top decorations moved out of the way** on Mk.3–Mk.6 lifts so items don't poke through them as they go up and down.
- **Updated Build Menu icons** so all 6 lift icons match the new open look.

### 📜 Full Details
#### Conveyor Lift Vertical Eye Slots & Hollow Bellows (Mk.1–Mk.6)
- **Conveyor Lift Vertical Eye Slots (Mk.1–Mk.6):**
  - Added framed `40 cm` deep recessed vertical eye slots with beveled 3-sided perimeter rims, twin mechanical guide cleats, inner throat cheeks, and matte-black `M_FF_PortVoid` shadow wells to both `_Bottom` and `_Top` housings across all 6 conveyor lift tiers (**Mk.1 Wooden Bucket Lift**, **Mk.2 Iron Chain Lift**, **Mk.3 Clockwork Lift**, **Mk.4 Runed Lift**, **Mk.5 Levitation Stream Lift**, and **Mk.6 Astral Light Lift**).
  - Kept full vertical clearance around moving shelves (`X [-0.66, +0.64]`, `Y [-0.62, +0.62]`) and `Mid` rail/rune spines (`X <= -0.395`), and relocated Mk.3–Mk.6 top crests and Mk.6's Aurora beacon strictly onto the front rim lip so carried items emerge and enter smoothly without passing through solid covers.
- **Hollow Conveyor Lift Bellows (Mk.1–Mk.6):**
  - Replaced solid interior collar slabs across all 6 `SM_FF_*Lift_Bellow` meshes with hollow 4-sided perimeter collar frames (`add_lift_hollow_bellow_collar`), matching vanilla `ConveyorLift_Connector` open-through horizontal clearance while extending `_Top` lower eye-slot collars to cleanly cover the bellow lower rim.
- **Build Menu Lift Icons (`FantisFactoryIcons v1.2.6`):**
  - Regenerated and parity-audited all 6 composite lift icons across Standard (`256`/`512`), High-Contrast (`T_Icon_HC_*`), and Monochrome (`T_Icon_Mono_*`) variants to reflect the open vertical eye slots.
- **Build & Packaging Tooling:**
  - Added `--skip-build` to `tools/package_release.sh` for asset-only multi-target repacks.

## [0.9.15] - 2026-12-26 (Beta)

### ⚡ TL;DR (Plain English)
- **One-click sign labels!** Every Sign and Billboard now has an **`Auto Fill Text`** button right under **`Select Icon`** — pick an item picture and click it to automatically fill in the item's name for you.
- **Hands-free auto-fill option:** Check **`Auto-fill on icon change`** once and signs will automatically fill in the name whenever you pick a new icon *(without wiping text you already wrote on existing signs)*.
- **Matching fantasy names in Signs:** Searching or picking icons in Signs now always shows FantisFactory names.

### 📜 Full Details
#### Sign Designer Auto-Fill Text Button, Auto-Fill on Icon Change & Fantasy Icon Name Sync
- **Sign Designer Auto-Fill (`FFantisSignAutoFillPatcher`, `FantisSignAutoFillCore`):**
  - Added a native **`Auto Fill Text`** button and persistent **`Auto-fill on icon change`** checkbox (`GGameUserSettingsIni` -> `[/Script/FantisFactory.SignSettings] bAutoFillTextOnIconChange`) inside the primary **`Icon`** card of Satisfactory's Sign Designer (`BPW_SignInteractWidget_C`), directly underneath **`Select Icon`**, across all 10 sign and billboard types.
  - Resolves live item, building, and icon display names directly from `UFGItemDescriptor::GetItemName` (with `AFGIconDatabaseSubsystem` / `FIconData::IconName` fallback for monochrome, custom, material, and map-stamp icons) and updates the primary `"Name"` text field via `UFGFilteredMultiLineEditableText::InitializeFilteredText` + `BPW_SignSetting_TextField_C::SetText` + `BPW_SignInteractWidget_C::OnTextSettingChanged` for full live preview, Copy/Paste, Save, and Dedicated Server multiplayer parity.
  - Baseline-guarded icon-change detection ensures opening an existing sign, switching layouts, pasting (`Ctrl+V`), or reverting never overwrites custom text; automatically collapses on icon-only layouts, disables on `"None"` icons or restricted text editing, pins the `110×110` square icon preview cleanly, uses `TStrongObjectPtr` GC rooting and dirty-checked idle caching, and seamlessly styles in both Vanilla Dark Mode and Magical Steampunk Wood UI (`FFantisUIThemePatcher::RefreshWidgetTheme`).
  - Added pure-C++20 unit test suite (`FantisFactory/Tests/test_sign_autofill_core.cpp`) wired into `tools/run_tests.sh`.
- **Icon Database Fantasy Name Parity (`FFantisIconPatcher`):**
  - Updated `RefreshIconDatabaseSubsystemInstance()` to sync live FantisFactory descriptor display names into `AFGIconDatabaseSubsystem` even for descriptors whose textures remained vanilla, keeping Sign Image Browser search, icon card labels, and **Auto Fill Text** 100% consistent.

## [0.9.14] - 2026-12-26 (Beta)

### UI Overhaul Hardening, Photosensitive Restore & Crash Fix, Drawbridge DS Parity & Packaging Hygiene
- **Steampunk HUD & Menu Overhaul Hardening (`FantisUIThemeCore`, `FantisUIThemePatcher`):**
  - **Vanilla Tooltip Reference Protection:** Fixed `IsInsideVanillaTooltipAnnotation()` and `RewriteAlwaysOnFantasyUIText()` to protect both parenthesized `(Vanilla: ...)` and unparenthesized line-leading `Vanilla: ...` annotations emitted by `ShowVanillaNamesInTooltips` across Inventory, Build Menu, and `HudItemTooltips`.
  - **`NamedSlot` Owner Attribution:** Updated `NormalizeFantasyTitlesInWidgetTree()` to resolve true `Widget->GetTypedOuter<UUserWidget>()` ownership on leaf text blocks so slotted child widgets inside `Widget_Window_DarkMode` are never rewritten unless their own class is allowlisted and safe.
  - **Compact HUD / Hint / Radial Sizing & Pre-Layout Guards:** Excluded 13 additional compact HUD, hint, notifier, actor-details, and radial menu classes (`Widget_CostSlotWrapperHUD`, `BPW_WorldObjectHUDIndicator`, `Widget_MessageNotifier`, `Widget_WaterNotifier`, `BPW_Build_QuickSwitch`, `BPW_BuildFilter`, `BPW_CostSlotOverflowIndicator`, `Widget_ActorDetails_*`, `BPW_ActorDetails_*`, `Widget_ShortcutRadialMenu`, `Widget_HotbarRadialMenu`, `BPW_ExperimentalLabel`, `BPW_Monochrome_Switch`), preserved `QuickButton` / `ShortcutRadial` radial visuals, applied `MakeSizePreservingBrush()` across `UBorder`, `UButton`, `UEditableTextBox`, `UCheckBox`, `UScrollBox`, `UProgressBar`, `USlider`, and `SyncSlidingTabButtonStyle()`, added one-shot post-layout bounds verification (`bHasVerifiedLayoutBounds`, `GPendingPostLayoutWidgets`, `GPostLayoutRetriedWidgets`), and deferred `UFGGameUI::RequestWidget` pooled theming (`GPendingPooledWidgets` + recursive `InvalidateWidgetTreeCaches`) until parent attachment.
  - **Zero-Opacity & Dynamic/Shader Material Guards:** Tightened `IsReplaceableStaticChassisMaterial()` to exact case-insensitive matching (removed `Material_MenuBackground`, added `MM_UI_BGGrayscale_0`) and enforced `IsImageEffectivelyHidden()` + material guards across `ApplyRoleBrushToImage()`, all 6 sub-widget helpers, early-return `UImage` tint branches, `UBorder` (`RenderOpacity`), all multi-state widget styles, and the 15 Hz chassis refresh tick.
- **Photosensitive Mode Restore & Save-Load Crash Fix (`FantisVisualPatcher`):**
  - Eliminated `BP_ProductionIndicatorInstanced_C` CDO mutation so newly constructed machines always snapshot pristine vanilla flashing patterns and restore cleanly when toggling Photosensitive Mode `ON -> OFF`.
  - Added `GAmmoClassOriginalMuzzleFlash` per-class pristine VFX snapshots so weapons/ammo spawned while Photosensitive Mode is ON restore muzzle flashes cleanly when toggled OFF.
  - Guarded `UFGProductionIndicatorInstanceComponent::ForceUpdateVisuals()` with `HasBegunPlay() && mInstanceHandle.IsInstanced() && IsValid(mInstanceManager) && CustomData.Num() >= RequiredCustomDataFloats`, fixing an `Array.h:1067` out-of-bounds crash in `SetCustomDataById()` when loading saves with Photosensitive Mode enabled.
- **Drawbridge & Rail Drawbridge Dedicated Server Parity & Path Safety (`AFFBuildableDrawbridgeBase`, `AFFBuildableRailDrawbridge`):**
  - Replicated `mPartnerDrawbridge` (`FlushNetDormancy()` / `ForceNetUpdate()`) on both Vehicle and Rail Drawbridges so Dedicated Server clients accurately display `[32m Paired]` / `[48m Paired]` look-at text and Control Panel pairing status.
  - Added `World->bIsTearingDown || GetBlueprintDesigner() != nullptr` guards in path/track creation and teardown, enforced `mBuiltInPathSegment->SetOwner(this)`, and hooked static `IFGDismantleInterface::Execute_CanDismantle` (`ThisAdjustment == 0`) to prevent accidental manual Build Gun deletion of a live drawbridge's built-in road segment.
- **Runtime Cache, Audit & Packaging Hygiene:**
  - Cleared `GResolvedWidgetFlagsCache`, `GTitleNormalizedWidgets`, and deferred queues on `SynchronizeProperties` / `UninstallRuntimeHooks()`, pruned weak references and expanded `ff.UIThemeAudit` (`PhotosensitiveMode`, `DeferredSyncPending`, cache & queue counts), and cleared `GCrashSiteMeshClassifyCache` / `GCrashSiteDebrisMeshMap` on Dedicated Server world cleanup and shutdown.
  - Guarded `FFBuildableAutomatonWaystation`'s custom map icon lookup with `FPackageName::MountPointExists(TEXT("/FantisFactoryIcons/"))`, eliminating `LogPackageName` warnings on icon-pack-free Dedicated Servers.
  - Updated `tools/package_release.sh` to strip `.pdb`/`.debug`/`.sym` debug symbols from all 4 release zips (merged + per-platform) and added non-destructive `-dev.smod` overwrite guards to `tools/package_release.sh` and `tools/package_asset_packs.sh`.

## [0.9.13] - 2026-12-26 (Beta)

### Live Photosensitive Mode Accessibility Option & Color-Coded Machine/Pipe I/O Ports
- **Live Photosensitive Mode (`EnablePhotosensitiveMode`, `ff.PhotosensitiveMode`):**
  - Added a live-toggleable `Photosensitive Mode (Reduce Flashes & Strobing)` Mod Option (`false` by default) and console command (`ff.PhotosensitiveMode [on|off]`) that smoothly suppresses strobing production indicator flashes, weapon muzzle flash VFX, high-intensity spell detonation/Grimoire flashes, Sky Rune & Phase 5 Spire surge bursts, and flicker modulation while keeping full factory readability and lossless OFF restore.
- **Unified Color-Coded Conveyor & Pipe I/O Ports (`50` StaticMeshes across Tiers 0–9, MAM & Guild Shop):**
  - Standardized metallic framing across all port-bearing machines, splitters, mergers, lift junctions, valves, pumps, boilers, turbines, freight platforms, and the Automaton Waystation (while preserving strictly `5` `ShaderMapHash`es and `0` companion-pack changes):
    - **Input ports (`FCD_INPUT` / `PCT_CONSUMER`):** Dark Wrought Iron (`M_FF_WroughtIron`) across full hood collars and pipe flange/clamp rings.
    - **Output ports (`FCD_OUTPUT` / `PCT_PRODUCER`):** Bright Brass (`M_FF_Brass`) across full hood collars and pipe flange/clamp rings.
    - **Bidirectional cisterns** (Stone Cistern, Grand Glass Cistern) preserved neutral.

## [0.9.12] - 2026-12-25 (Beta)

### Tier 6 Grand Railway Bascule Drawbridge, Vehicle Drawbridge Control Panel & Storage Sign Snapping Fix (+ `FantisFactoryIcons v1.2.5`)
- **Tier 6 Grand Railway Bascule Drawbridge (`AFFBuildableRailDrawbridge`, `AFFRailDrawbridgeTrack`, `AFFRailDrawbridgeHologram`):**
  - Added a monumental `16 m × 24 m` iron-truss and dressed-stone railway bascule drawbridge with an invisible integrated `24 m` native railroad track (`AFFRailDrawbridgeTrack`) registered with `AFGRailroadSubsystem` so vanilla tracks, switches, signals, third-rail power, and automated Train Timetables route seamlessly even while raised.
  - Supports automatic `180°` nose-to-nose snapping for a synchronized `48 m` twin-leaf railway crossing, `88 m` track-graph train lookahead + Pioneer foot detection, pier semaphore beacons, overhead gear-winch kinematics, and full Standard/High-Contrast/Monochrome icons (`FantisFactoryIcons v1.2.5`) + `FF_IconLibrary` registration.
- **Vehicle Drawbridge Control Panel & RCO (`UFFDrawbridgeInteractWidget`, `UFFDrawbridgeRCO`):**
  - Added a custom `[E]` Drawbridge Control Panel for Timber & Fortress Stone Drawbridges supporting authoritative multiplayer mode selection (`Auto` / `Always Open` / `Always Closed`) and live built-in Vehicle Path direction reversal (`Outward` / `Reversed`), synchronized across paired `32 m` crossings.
- **Grand Storage Vault Sign Snapping & Walkway Snap Points:**
  - Updated `SM_FF_GrandStorageVault` and `FantisWalkwaySnapPoints.inl` so storage signs snap cleanly without clipping into facade trim.

## [0.9.11] - 2026-12-24 (Beta)

### Dedicated Server Drake/Hydra Crash Fix & Major Frame-Time / Stutter Optimization (+ `FantisFactoryFauna v1.0.2`)
- **Dedicated Server Multiplayer Crash Fix (`FantisFactoryFauna v1.0.2` + `FantisVisualPatcher`):**
  - Replaced the 6 runtime-created transient Wingless Drake and 3-Headed Hydra attack montages with real cooked `UAnimMontage` `.uasset`s in `FantisFactoryFauna/Content/Creatures/Drakes/Animations/` (`AM_FF_Drake_{Spit,Rapid,Melee}` and `AM_FF_Hydra_{SpitCombo,SpreadBreath,Melee}`, `0` shaders) so UE5 replicates stable NetGUIDs over `NetMulticast_StartActionAnimation` across Clients and Dedicated Servers with zero `FNetGUIDCache::SupportsObject` warnings.
  - Added defensive null-guard + local `mActionMontage` fallback hooks on `UFGCreatureActionAnimatedBase::StartActionAnimation_Internal` and `StopActionAnimation_Internal` (with `AccessTransformers.ini` friend grants) so a null montage RPC can never trigger a `0x160` access violation in `BindAnimNotifyDelegate`, even across mismatched client/server Fauna pack versions.
- **Game-Thread Frame-Time & Streaming Stutter Elimination:**
  - Replaced the per-frame (`90 Hz`) full-world `TActorIterator<AFGHologram>` inside `TickWindmillRangeSpheres()` with an **O(1)** `AFGBuildGun` → `UFGBuildGunStateBuild::GetHologram()` lookup.
  - Cached per-widget ancestor flags (`GResolvedWidgetFlagsCache`) and skipped Slate parent walks unless `UClass` flags match in `FFantisUIThemePatcher`'s live `UTextBlock::SetText` / `URichTextBlock::SetText` hooks, throttled the fallback `TObjectIterator<UUserWidget>` sweep from `0.25s` → `1.50s` (skipping already-normalized/themed widgets), and throttled the fallback HUD tree walk from `30 Hz` → `4 Hz`.
  - Eliminated periodic full-world actor sweeps for Wyvern Brood-Nests (`0.75s` `TActorIterator<AFGCrabHatcher>`), Sky Dragons (`2.0s` `TActorIterator<AFGManta>`), and Temporal Leeches (`2.5s` `TActorIterator<AFGItemPickup>`).
  - Optimized World Partition streaming (`SweepLevelCrashSitesAndPickups` / `PatchCrashSiteStaticMeshesOnActor`) with fast class-skipping, stack `TInlineComponentArray`, and a per-`UStaticMesh` classification cache (`GCrashSiteMeshClassifyCache`) so `GetPathName()` runs at most once per unique mesh.
  - Added camera distance culling (`180 m` factory machines / `1500 m` Spire landmarks) to `GAnimatedAttachments`, throttled static-building maintenance (`2 Hz`) and non-animated equipment syncs (`10 Hz`), kept **Arcane Grimoire** (`SyncSingleNobeliskWeapon`) at **full native FPS** with cached component pointers and holstered early-out, and smoothed **Spell Orb** (`TickSpellVfx`) projectile comet-trail velocity across Dedicated Server tick intervals.

## [0.9.10] - 2026-12-23 (Beta)

### Opt-In Steampunk HUD & Menu Overhaul Hardening (Graduated from Experimental)
- **Promoted from Experimental (Still Off by Default):** Removed the `(Experimental)` label from the Mod Options `Steampunk HUD & Menu Overhaul` toggle (`EnableMagicalSteampunkUI` remains `false` by default and live-toggleable `ON <-> OFF` with full lossless snapshot/restore).
- **Strict Mod Isolation, Zero Archetype Mutation & Live Toggle Hygiene:**
  - Removed all destructive `WidgetBlueprintGeneratedClass` archetype mutation from `FFantisUIThemePatcher`; all opt-in theming now operates exclusively on live in-game `/Game/FactoryGame/` widget instances with `FGCObject`-backed `GSnapshotStore` restoration (`RemainingSnapshots=0` on `ON -> OFF`, inspectable via `ff.UIThemeAudit`).
  - Added strict package, class, and Slate-host exclusion boundaries for SML, Mod Options, Main/Pause/Options Menus (`/Game/FactoryGame/Interface/UI/Menu/`), `HudItemTooltips` (`SHudItemTooltipOverlay` / `SHudItemContextMenuOverlay`), and third-party mods, plus zero-opacity hidden-text guards (`A <= 0.05f`), protected user-text classes, and `(Vanilla: ...)` reference protection.
  - Bound `UFGBaseWidget::NativeConstruct`, `UUserWidget::SynchronizeProperties`, `UFGInteractWidget::Native_Init`, `UFGGameUI::RequestWidget`, and `UConfigManager::ReloadModConfigurations` (`ThisAdjustment == 0x0`) for instant, O(1)-idempotent live theming and High-Contrast icon toggling (`FFantisIconPatcher`).
- **Menu-Wide Backing, Glare, Contrast & Chrome Cohesion (12 Menu Families):**
  - Fixed `NamedSlot` owner misattribution (`GetTypedOuter<UUserWidget>()`), `Tiling=Both` chassis shrink races (`Widget_VehicleTrunk::bg`, `Widget_ManualManufacturing::bg`, `Widget_Manufacturing::mManufacturingBG`), near-black `Widget_Window_ContentBackground_DarkMode` / `AlternateContentBackground` voids, and allowlisted `16` verified static chassis materials while strictly preserving all animated/functional shaders (`MM_UI_InventorySlot`, `Radial_Circle_Material`, `MM_UI_CompassLine`, `Material_UI_MapFog`, `MM_UI_OverclockingSlider`, `MM_UI_FilledGraph`, `MM_UI_FluidOrb`, `MM_UI_AOClock_*`, `MM_UI_MAMResearching`, `MM_UI_BlueprintGrid`, vehicle gauges, and world signs).
  - Softened blown-out light bars/glare (`mLights`, `mShine`, `mScreenShade`), fixed `"Can't afford Recipe"` parchment warning contrast and progress-bar overlap on `Widget_SmallManufacturingScreen`, unified `Widget_SlidingTabs_Button`, `Widget_Label`, `Widget_GlowingFactoryButton`, `Widget_InputBox`, `Widget_CraftBench_Category`, divider hairlines, bronze inventory stack badges, and strictly in-game-nested `BPW_OptionsCheckbox`.
- **Compact HUD Size/Role Guard & Unified Interaction Prompt:**
  - Preserved vanilla `FSlateBrush::ImageSize` on replaced brushes (eliminating `256×256` layout inflation on `Auto`-sized slots and Inventory's `Sort` footer), excluded compact HUD shortcut tiles (`Widget_KeyShortcuts`), bottom interaction-hint cards (`Widget_Hint*`, `Widget_ButtonHint*`), ammo/equipment HUD slots (`BPW_HUD_ESlot_*`, `Widget_HUDBox*`), hotbar badges (`Widget_Hotbar*`), and `Widget_PlayerHealthBar::BG` from large brass card brushes, added a universal size/role guard (`ShouldBlockLargeCardBrushForLayout`), and gave `Widget_PlayerInteraction` (`Press [E] to ...`) a single compact smoked-walnut strip with a slim `16×16` brass keycap.
  - Expanded pure-C++20 unit coverage in `test_ui_theme_core.cpp`.

## [0.9.9] - 2026-12-23 (Beta)

### Automated Fortress Drawbridges & Synchronized 32m Twin-Leaf Crossings
- **Timber Moat Drawbridge & Fortress Stone Drawbridge (`AFFBuildableWoodDrawbridge`, `AFFBuildableStoneDrawbridge`, Guild Shop Pack *Fortress Drawbridges* — 4 Coupons):**
  - Added two custom native C++ hinged castle drawbridges (`8 m × 16 m` flush with `1m/2m/4m` foundation tops) featuring fixed gatehouse arches, rotating overhead winch drums, dynamically aimed iron chains, and diegetic pier status lanterns (`Amber` = Auto, `Emerald` = Always Open, `Crimson` = Always Closed).
  - **Built-In Universal Vehicle Path & Persistent Snap Nodes:** Every drawbridge automatically spawns persistent Front & Back `AFGVehiclePathNode` snap points (`[R]` toggles Default/Reversed flow) connected by a straight built-in `AFGVehiclePathSegment` over a permanent invisible `WorldStatic` vehicle roadway floor—allowing Satisfactory 1.2 Vehicle Paths to validate and route smoothly even while the leaf is raised (`0` `NoFloor`/`StaticObstacle`/`Clearance` warnings), while Pioneers cannot walk on invisible air when raised.
  - **Synchronized 32m Twin-Leaf Bascule Pairing:** Snapping a second drawbridge onto the far `+X` tip defaults immediately to `180°` nose-to-nose placement (zero scrolling required), auto-pairs both halves bidirectionally, welds their center `AFGVehiclePathNode` into one unbroken `32 m` Vehicle Path, synchronizes `[E]` mode cycling across the pair, and lowers/hoists both leaves in unison with generous approach leads (`16 m` vehicles / `9 m` Pioneers) and hysteresis grace timing.
  - **Dedicated Assets & SFX (`FantisFactoryIcons v1.2.4`, `FantisFactoryMedia v1.2.7`):** Added 6 custom Blender/UE5 meshes (`SM_FF_Drawbridge_*`), Standard/High-Contrast/Monochrome icons + `FF_IconLibrary` entries, 3 mastered 48 kHz mechanical winch/thud/click SFX (`SW_FF_Drawbridge_*`), and pure-C++20 unit tests (`test_drawbridge_core.cpp`).

## [0.9.8] - 2026-12-23 (Beta)

### Full Audit Hardening (Waves 1–4), Wyvern Nest Fix & Asset Hygiene
- **Wyvern Brood-Nest Spawning & Death Fix (`UFFHatcherAnimInstance`):** Bound all 4 `Char_CrabHatcher` Blueprint multicast delegates (`OnSpawnedBaby`, `OnDeath`, `OnHit`, `OnRespawned`) onto the custom Wyvern Brood-Nest animation instance so hatchlings properly spawn when nests open and slain nests vanish and stop ticking across Single Player and Dedicated Servers.
- **Progression, Balance & Save-Safe Fixes:**
  - Unblocked Tier 4 `Schematic_4-1` without requiring unannounced MAM Caterium while preserving already-unlocked recipes on existing saves, and consistently gated late-tier Compacted Coal Boiler unlocks without revoking existing unlocks.
  - Upgraded the **Arcane Boiler** (`AFFBuildableArcaneBoiler` + `SM_FF_ArcaneBoiler`) with a second physical and logical water input port so overclocking is no longer bottlenecked at `600 m³/min`.
  - Resolved the MAM node override collision, stopped `ScrubUnpatchedBuildableTooltips()` from clobbering already-patched schematics, corrected `7` inaccurate alternate-recipe descriptions, and registered `UDesc_FF_MedievalAutomaton` for conveyor rendering (`SM_FF_MedievalAutomaton_Proxy`).
- **Runtime C++, Multiplayer & Equipment Stability:**
  - Hardened `TickSkyRuneAnimations` against array reallocation, fixed **Tanker Coach** (`BP_FluidTruck`) and **Gilded Clockwork Automaton** (`BP_GolfcartGold`) hologram class/build-class matching, fixed **Automaton Waystation** belt-snap direction and immediate `180°` scroll rotation, preserved connected vehicle paths when dismantling **Coach Depot**, **Fluid Coach Depot**, or **Automaton Waystation** (bypassing docking-node BFS teardown and migrating arriving/leaving segments onto a plain non-persistent path node while cleanly undocking and removing only the station stop), scoped Guild Shop archery target & wishing well chat toasts to the instigating player, fixed **Woodcutter's Axe** overlap-only foliage traces, fixed Shop Pack decor flame scaling & explicit light offsets, and exposed clean Shipping display names for `EFFPioneerOutfitStyle`.
  - Fixed save-load crash conditions, tightened GC rooting and null guards, preserved per-class `ApplyShopTierSkins` material isolation (no shared-mesh mutation), and hardened Dedicated Server sync/deploy scripts.
- **UI, Icon Library, Main Menu Video & Audio Polish:**
  - Rebuilt `FF_IconLibrary.uasset` (`841` entries covering all `49/49` `Desc_FF_*` descriptors with soft references and zero hard imports to `FantisFactoryIcons`), added missing-texture negative caching with safe High-Contrast Boombox tape fallbacks, and synced Mod Options before override passes so High-Contrast mode no longer double-loads Standard + HC icons on boot.
  - Added vanilla typo `BPW_SpaceEleavtorPhaseScreen` title matching, excluded Always-On Launch/Credits overlays and dynamic text labels from UI theme snapshot/restore, skipped Main Menu video decode thread/texture allocation when disabled while keeping the title logo active, and updated the Main Menu loop frames (`FantisFactoryMedia v1.2.6`).
  - Fixed **Jump Pad** and **Shock Shank** SFX event matching, fixed Wwise loop map cleanup on stopped/destroyed factories, and fixed Alien VO fallback seek & Outro pause synchronization.
- **Plugin Boundaries, 165-Asset Purge & Packaging Hygiene (`FantisFactoryMedia v1.2.6`, `FantisFactoryIcons v1.2.3`, `FantisFactoryFauna v1.0.1`):**
  - Permanently purged `165` orphaned `.uasset` files (`217 MiB` raw) across all 4 plugins and cleaned `5` UE import manifests; added an automated `.smod` size gate (`850 MiB` warn / `950 MiB` hard ceiling) in `tools/package_release.sh`.
  - Marked `FantisFactoryMedia` and `FantisFactoryIcons` `"Optional": true` (`TargetDenyList: ["Server"]`) so Dedicated Servers only require `SML`, `FantisFactory`, and `FantisFactoryFauna`, flipped the `HudItemTooltips` dependency onto `HudItemTooltips.uplugin`, added `Config/PluginSettings.ini` (`[StageSettings]` `+AdditionalNonUSFDirectories=Resources`) so `Resources/Icon128.png` ships in all 4 `.smod` archives, and documented `0.9.x` compatibility scope (SF+/PEP unsupported) in `README.md`.

## [0.8.2] - 2026-12-17 (Beta)

### Runtime Concurrency, Multiplayer & UI Audit Hardening
- **Windmill Worker-Thread & Teardown Safety (`AFFBuildableWindmill`):** Isolated Factory-Tick worker threads strictly to `std::atomic` stores + `UFGPowerInfoComponent::SetBaseProduction`, moved `mPowerProduction` UI capacity and replication sync exclusively to Game-Thread `Tick()` with immediate standby transition flushes, distance-filtered neighbor efficiency recalculation (`O(N)`), and skipped redundant neighbor sweeps during world teardown.
- **Multiplayer Interaction, Client VO & Waystation Server Hygiene:**
  - Replicated Master Aldric's `7` Guild Shop Pack / Sky Dragon Trophy unlock VO lines and celebratory `TriggerNearestSkyDragonFireBreath` to Dedicated-Server clients and Listen-Server guests via `AFGSchematicManager::ReceivePurchasedSchematics`.
  - Prevented accidental Sky Dragon petting / duplicate `Server_OnUse` RPCs while targeting usable machines (`GetBestUsableActor()`), restricted Guild Notice Board cycling and repeat Dragon-pet chimes to the locally controlled player, and pruned stale weak player cooldown entries.
  - Added a one-shot `FPackageName::DoesPackageExist` negative cache on Waystation map icons (`0` `LogLinker` warnings on minimal Dedicated Servers while preserving server-to-client `UFGActorRepresentation` replication).
- **Slate, GC, Audio & Save-Reload Hardening:**
  - Wrapped Spire presentation slides (`UFFPresentationSlideWidget`) in a brush-owning root `SCompoundWidget` with safe `ReleaseSlateResources` ordering and positive Euclidean modulo on ember motes.
  - Converted `FFantisIconPatcher` and `FFantisUIThemePatcher` texture caches to `TWeakObjectPtr<UTexture2D>`, restricted `FFantisIconPatcher::KeepAssetAlive` on widgets to templates/archetypes, added `uint16` icon ID bounds validation, and hardened `UFFModConfiguration` class/property checks.
  - Merged `OnUIAnimTick`'s `TObjectIterator<UUserWidget>` sweeps into a single class-cached `0.25s` pass while keeping HUD hover normalization at `30 Hz` (zero flicker), preserved full `FWidgetTransform` and `URichTextBlock` styles on UI theme restore, and preserved semantic emerald/cyan/crimson text indicators on mahogany panels while mapping white/grey/FICSIT-orange text to Ivory Gold.
  - Bound `FWorldDelegates::OnWorldCleanup` handlers across Narrative and Audio patchers, switched `StopTrackedLoop` to smooth `FadeOut` during gameplay with immediate `Stop()`/`DestroyComponent()` on `EndPlay` or `bIsTearingDown`, guarded `ApplyCachedVisualMeshes()` and `ApplyAllProgressionOverrides()` for Game-Thread/Editor safety, moved client-only `.inl` icon tables under `#if !UE_SERVER`, and fixed `8` vanilla train `MamInheritRecipe` cooked asset paths.

## [0.8.1] - 2026-12-17 (Beta)

### Sky Dragon Fire Breath, Roars & Manta Whale Silence
- **Volumetric HDR Sky Dragon Fire Breath (`ff.DragonFireBreath`):** Added a multi-layer fire breath torrent on gliding Sky Dragons (`AFGManta`) featuring `44` camera-billboarded `M_FF_CisternGas` flame clouds, twin counter-rotating helical inner flame lances, streaking embers, and dual sky firelights (`0` new shaders, strictly `5` `ShaderMapHash`es, zero black smoke).
- **Sky Dragon Roars & Master Aldric Overhead Reactions (`FantisFactoryMedia v1.1.0`):** Added rare Sky Dragon roar and fire-breath soundscapes plus `4` comedic Master Aldric overhead voiceover quips when a Sky Dragon passes near the Pioneer.
- **Complete Vanilla Manta Whale Silencing:** Eliminated remaining sci-fi Manta whale calls via Wwise event interception combined with runtime and SCS `UAkComponent` silencing.

### Master Aldric Guild Shop VO & Inventory Icon Readability Overhaul
- **7 Voiced Guild Shop & Sky Dragon Reactions:** Added `7` custom voiced Master Aldric reactions across all Guild Shop decoration pack unlocks and the "Pet the Sky Dragon" bonus trophy unlock.
- **Inventory Icon Readability Overhaul (`FantisFactoryIcons v1.1.0`):** Re-rendered `48` core inventory icons without oversized tan platters/crates using color-coded PBR materials, silhouette-graded all `788` Standard / High-Contrast / Monochrome icon pairs for crisp dark-background contrast, and restored vanilla **Mercer Sphere** and **Somersloop** icons.

## [0.8.0] - 2026-12-16 (Beta)

### 3-Plugin SMR Architecture Split & UI Texture Optimization
- **3-Plugin Split Under the 1 GB SMR Cap (`FantisFactory` + `FantisFactoryMedia` + `FantisFactoryIcons`):**
  - **`FantisFactory`** (`482 MiB` `.smod`, strictly `5` `ShaderMapHash`es): Core `C++20` runtime, Static/Skeletal Meshes, PBR Materials & Textures, `FF_IconLibrary.uasset`, and UI logo material instances.
  - **`FantisFactoryMedia`** (`214 MiB` `.smod`, `0` shaders, hidden SMR dependency): `748` voiced Master Aldric VO, *Bard's Guild* Boombox, and acoustic SFX `.uasset`s plus `1,582` `Movies/IntroFrames/*.jpg` frames.
  - **`FantisFactoryIcons`** (`126 MiB` `.smod`, `0` shaders, hidden SMR dependency): `4,020` Standard, High-Contrast, and Monochrome icons, Spire slide artwork, and Magical Steampunk UI theme textures.
- **BC3/DXT5 UI Texture Compression:** Switched `3,064` UI `UTexture2D` assets from uncompressed `TC_EDITOR_ICON` to `BC3/DXT5` (`TC_DEFAULT`), reducing total packaged UI size by `163 MB`.

### 5 Guild Shop Decoration Packs (25 High-Poly Props) & Sky Dragon Pet Reward
- **Pack 1 — Guild Square & Town Commons:** Interactive **Stone Wishing Well** (`[E]` draws water with splash SFX), interactive **Guild Notice Board** (`[E]` cycles Guild bulletins), **Market Provision Stall**, **Courtyard Plaza Bench**, and **Guild Directional Signpost**.
- **Pack 2 — Quarry, Mine & Smithy Yard:** **Ore & Fieldstone Handcart**, **Forged Horn Anvil & Quench Barrel**, **Timber Firewood Rack**, **Quarry Derrick Winch**, and **Forge Coal Bunker**.
- **Pack 3 — Guild Garrison & Training Yard:** Interactive **Combat Training Dummy** & **Crossbow Archery Target** (spring-damped hit recoil + strike damage feedback), **Garrison Weapon Rack**, interactive **Guardhouse Sentry Bell** (`[E]` tolls across the yard), and wall-mounted **Guild Heater Shield**.
- **Pack 4 — Dragon Trophies & Sky-Hunter Relics:** Wall-mounted **Sky Dragon Head Trophy**, **Ancient Dragon Skull Pedestal**, toggleable **Dragon-Talon Brazier Urn**, **Sky-Hunter's Brass Spyglass**, and wall-mounted **Heraldic Dragon Tapestry**.
- **Pack 5 — Alchemist's Sanctum & Arcane Study:** **Apothecary Potion Cabinet**, candlelight **Grimoire Scholar's Lectern**, glowing **Clockwork Celestial Orrery**, **Arcane Crystal Plinth**, and hearth-lit **Alchemical Cauldron**.
- **"Pet the Sky Dragon" Bonus Unlock:** Pressing `[E]` near (or while riding) a gliding **Sky Dragon** (`AFGManta`) pets the Dragon and unlocks the bonus **Sky Dragon Head Trophy** schematic (`USchematic_FF_Shop_DragonHeadReward`).

## [0.7.5] - 2026-12-16 (Beta)

### 4-Sided Walkway Snapping, Architecture Icons & Single-Target Axe
- **4-Sided Walkway & Catwalk Snapping (`FantisWalkwaySnapPoints.inl`):** Expanded walkway and catwalk attachment points across multi-story and platform buildings for clean 4-sided alignment.
- **356 Height & Material-Specific Build Menu / AWESOME Shop Icons:** Generated and wired `269` height- and material-accurate 3D Cycles PBR icons across Build Menu Foundations, Ramps, Quarter-Pipes, Stairs, Walls, Doors, and Signs (`FantisArchVariantIcons.inl`) plus `87` AWESOME Shop pack and Customizer schematic icons (`FantisAwesomeShopIcons.inl`) with High-Contrast parity.
- **Seamless Cobble & Quarter-Pipe Foundation Extensions:** Added seamless Basalt Cobblestone and quarter-pipe foundation extensions (`build_seamless_quarter_extensions.py`) matching local `UV0` rotational tiling.
- **Single-Target Woodcutter's Axe (`AFFWoodcuttersAxe`):** Focused Woodcutter's Axe harvesting onto the single targeted tree or shrub (`FGChainsaw` area-clear suppression) so early-game timber cutting feels deliberate without stripping surrounding forest props.

## [0.7.4] - 2026-12-15 (Beta)

### Clockwork Automaton Waystation Upgrades
- **Articulated Clockwork Courier Arm (`SM_FF_WaystationArm_Boom`, `Forearm`, `Parcel`):** Added an animated wrought-iron and brass mechanical courier arm with twin pincer claws and a riveted oak-and-brass guild parcel crate that glides out of the recessed front dispatch window when a Clockwork Automaton docks, dips over the parked Automaton to deliver (Load mode) or pick up (Unload mode) cargo, and retracts cleanly back inside.
- **Belt-Snap 180° Side Flip & `R` Reversed Build Mode:** Scrolling the mouse wheel (or pressing `R`) while snapped to a conveyor belt flips the Waystation 180° so the copper awning and Automaton docking lane switch to the opposite side while keeping Input/Output aligned with belt flow. Pressing `R` during free placement or path snapping toggles `Default` / `Reversed` belt flow direction (saved and replicated, with middle-click build-mode sampling).
- **Map & Compass Icon Fix:** Fixed the Waystation's Map and Compass marker so it displays our crisp monochrome Waystation silhouette (`T_Icon_Mono_AutomatonWaystation_256`) on the matching dark charcoal Vehicle Station diamond across both Single Player and Dedicated Servers.

### Building Walkway & Catwalk Snapping + Boarding Gates
- **34 Walkway-Snappable Buildings (`FantisWalkwaySnapPoints.inl`):** Aligned walkway/catwalk snap points across all 20 vanilla walkway-snappable buildings and added new walkway/catwalk snapping to 14 additional buildings (Waterwheel Pump, Assembler, Manufacturer, Coach Depot, Smelter, Packager, Empty Rail Platform, Converter, Quantum Encoder, and all 6 Steam Boilers/Turbines).
- **10 Gated Railed Meshes:** Added clean walkway boarding gates to `SM_FF_PowerTower_Platform`, `SM_FF_BrassFoundry`, `SM_FF_SteamBoiler`, `SM_FF_LeyLineExtractor`, `SM_FF_DistillationAlembic`, `SM_FF_AetherCombustionEngine`, `SM_FF_GeothermalVentTap`, `SM_FF_AlchemicalCalcinator`, `SM_FF_MithrilBoiler`, and `SM_FF_ArcaneBoiler`.

### Waterwheel Ladder, Collision & AWESOME Shop Polish
- **Waterwheel Pump Front Boarding Ladder:** Added a front climb-out ladder to the right of the outlet pipe on the Waterwheel Pump so Pioneers can climb straight out of the water.
- **Server/Client UCX Roof & Platform Collision Fixes:** Patched UCX roof/platform collision gaps on 5 buildings (including the Assembler ladder landing) so Pioneers no longer fall through upper walkways on Dedicated Servers.
- **AWESOME Shop Vehicle Icons:** Updated the AWESOME Shop schematic icons for the **Clockwork Automaton**, **Gilded Clockwork Automaton**, and **Guild Timber Wagon** (with High-Contrast icon library support).

## [0.7.3] - 2026-12-15 (Beta)

### Clockwork Automaton Waystation (New Buildable)
- **Compact Splitter-Sized Mini Vehicle Station (`AFFBuildableAutomatonWaystation`):** Added a High-Poly Hero brass-and-oak courier kiosk (`SM_FF_AutomatonWaystation`, `4 m × 4 m` footprint) designed exclusively for **Clockwork Automatons** (`BP_Golfcart_C` / `BP_GolfcartGold_C`).
- **0 MW Mechanical Operation & 5-Slot Storage:** Pure clockwork mechanism requires `0 MW` external power and no fuel port, featuring `5` cargo slots and a rapid `3.0 s` load/unload transfer cycle.
- **Drive-Past Inline Layout & Exact Splitter/Merger Belt Snapping (`AFFAutomatonWaystationHologram`):**
  - `1` inline Belt Input (`-X`) and `1` inline Belt Output (`+X`) at exact Splitter/Merger belt width (`1.88 m` clear opening) and foundation height (`Z = +100 cm`).
  - Snaps directly onto existing straight level conveyor belts on the `1 m` grid and splits/reconnects the belt automatically on placement (Single Player & Dedicated Server compatible).
  - Snaps parallel alongside Automaton vehicle paths (`3.0 m` offset, never blocking the track) with scroll-wheel side flipping.
- **Automaton-Only Path & Docking Lock:** Only Clockwork Automaton (`FactoryCart`) paths can connect to a Waystation, and only Clockwork / Gilded Clockwork Automatons can dock.
- **Automatic Guild Shop Unlock:** Unlocks automatically alongside the **Clockwork Automaton** in the Guild Shop (with automatic backfill on existing saves) under **Transport → Vehicles**, complete with standard, High-Contrast, Monochrome, and `FF_IconLibrary` icons.

## [0.7.2] - 2026-12-15 (Beta)

### Guild Timber Wagon (Cyber Wagon Complete Overhaul)
- **High-Poly Covered Freight Wagon (`Testa_BP_WB_C` / `Desc_CyberWagon_C`):** Replaced the vanilla Cyber Wagon with a High-Poly Hero oak-and-canvas Guild Timber Wagon (`SM_FF_GuildTimberWagon_Body`, `SM_FF_GuildTimberWagon_Wheel`, `SM_FF_GuildTimberWagon_Proxy`) featuring a weathered oak cargo box, arched cream-linen canvas canopy with rolled side flap revealing crates and sacks, quilted leather driver bench, twin glowing brass carriage lanterns, and four tall 1.28 m spoked wooden carriage wheels.
- **Actually Drivable & Smooth Suspension:** Retuned Chaos vehicle wheels, engine torque, 4-speed gearbox, Ackermann steering curve, and center of mass, and neutralized all 6 vanilla Cyber Wagon driving sabotages (`CheckSteeringInput`, `OffRoadingFeature`, `SpaceShipFeature`, `StickyThrottleFailure`, `StickThrottleToFloor`, `DecreaseThrottleInput`) plus cleared `BumpLocArray` so random bumping, locked steering, and sticky throttle are completely eliminated.
- **48-Slot Industrial Storage Trunk:** Upgraded the wagon trunk from 1 slot to 48 slots (Industrial Storage Container parity) on both newly built wagons and existing saves across Single Player and Dedicated Servers.
- **Custom Seated Driving Pose & Hand IK:** Added `driverSocket`, `steeringwheelSocket_l`, and `steeringwheelSocket_r` onto `SK_Cyberwagon_01` and authored [Anim_FF_GuildWagon_Driving](FantisFactory/Content/Shop/Animations/Anim_FF_GuildWagon_Driving.uasset) so the Pioneer sits naturally upright on the quilted leather bench with boots on the footboard and hands forward.
- **Custom Acoustic Wagon Audio:** Replaced the electric Cybertruck engine, gear shift, tire, and horn sounds with a speed-reactive iron-rimmed wooden wheel rolling loop (`SW_FF_GuildWagon_RollLoop`, silent when parked) and a vintage brass carriage bulb horn (`SW_FF_GuildWagon_Horn`).

### Clockwork Automaton & High-Poly Keep Courtyard Overhaul
- **Clockwork Automaton & Gilded Clockwork Automaton (`BP_Golfcart_C` / `BP_GolfcartGold_C`):** Complete High-Poly Hero brass-and-oak wheeled clockwork automaton overhaul for both standard and golden variants, plus fixed hover text and HUD naming so `"Factory Cart"` no longer leaks into UI labels.
- **High-Poly Keep / HUB Interior & Courtyard:** Upgraded the HUB workbench, twin burners, and milestone kiosk to High-Poly Hero sculpts, added a roaring Courtyard Brazier with live fire and smoke VFX, and replaced courtyard lamp posts with 4 High-Poly clear-glass wrought-iron lanterns with live flickering flames.

## [0.7.1] - 2026-12-14 (Beta)

### Minor Audio Fix & Cleanup
- **Minor Audio Fix:** Updated Master Aldric milestone voiceover audio.
- **Dev Tools Removed:** Removed the internal `F9` audio testing developer menu from Shipping builds.

## [0.7.0] - 2026-12-14 (Beta)

### All-Building Kinetic Animation & Arcane VFX Overhaul (Tiers 0–9 + MAM)
- **17 New Animated Sub-Meshes Across Early, Mid & Late Tiers:** Split and wired kinetic moving parts directly onto production and power machines driven by live power/production state:
  - **Guild Shaping Mill** (`SM_FF_TimberSawmill_Flywheel` + `PressRam`), **Cobble & Gear Mason** (`TopWheel`, `Flywheel`, `GearBig`, `PressRam`), **Timber-Frame Auger** (`Bit`), **Stone Bloomery** (`Bellows`), and **Brass Foundry** (`Bellows`).
  - **Ley-Line Extractor** (`Beam`, `Rod`, `Pitman`, `Flywheels`), **Alchemical Bottler** (`Carousel`), **Aether Combustion Engine** (`Flywheels`), **Geothermal Vent Tap** (`Flywheels`), and **Ley-Well Resonator** (`Plunger`).
- **13 Bespoke Building VFX Shows (`EBuildingVfxKind`):**
  - **Arcane Singularity Forge:** Cycle-reactive arcane lightning arcs and climax discharge shockwave.
  - **Celestial Transmutation Altar:** Converging astral arcs and rising resonance halo.
  - **Mana Core Reactor:** Ascending emerald mana rings and obelisk lightning arcs.
  - **Ley-Well Resonator:** Synced 3.2 s hammer charge arcs and ground impact shockwave.
  - **Astral Scrying Spire:** 6 s sweeping astral radar halo.
  - **Dynamic Hearth & Machine Lighting:** Pulsing/flickering shadowless furnace and arcane lights on **Hearth Burner**, **Stone Bloomery**, **Brass Foundry**, **Guild Tribute Kiln**, **Ley-Line Extractor**, **Distillation Alembic**, **Aether Combustion Engine**, and **Geothermal Vent Tap**.
- **All-58-Building Geometry & Grounding Cleanup:** Eliminated every unintended floating structural piece and clipping detail across Tiers 0–9:
  - **Runic Resonance Monolith:** Added an octagonal stone cathedral crossing plinth, basalt collar, gilded ring, and four diagonal corner buttresses to seat the central tower cleanly into the peaked roof ridge.
  - **Clearance & Structural Fixes:** Fixed ladder-gear clearance on **Cobble & Gear Mason**, ladder eaves on **Timber-Frame Auger**, freight platform hoist cables and poly budget (`11,684` tris), pipe collars, power spires, vault caps, gate spires, rookery beacons, **High-Tension Power Tower** insulators, combustion engine gauge bosses, brass foundry valve, and coach depot lantern rods.

### Full Stable Audio Open 1.0 Soundscape Overhaul
- **97 Newly Crafted Bespoke SFX (`109` Total Custom SoundWaves):** Generated and mastered Vanilla-level (`48 kHz` mono PCM, seamless loops) fantasy soundscapes for **every** Tier 0–9 + MAM machine (active & idle loops), **Mk.1–6 Belts** (including the **Mk.6 Arcane Conveyor Belt**), and handheld equipment (**Woodcutter's Axe**, **Warding Rod**, **Thunder Maul**, **Steam Timber-Saw**, **Arcane Arquebus**, **Arcane Grimoire & all 5 Spell Orbs**, **Divining Compass**, **Herbal Elixir Flask**, **Brass Pulley Zipline**, and **Silk Glider**).
- **Playtest-Tuned Audio Balance:** Preserved vanilla audio on **Jetpack (`Aether Wing Harness`)**, **Crossbow (`Iron Bolt-Launcher`)**, and **Arcane Hover Cloak (`HoverPack`)**, kept **Woodcutter's Axe** swing silent, and kept **Spell Orb** throws bell-free.

### Critical Bug Fixes & Runtime Polish
- **Built Train Signals Visible Again (`AFGBuildableRailroadSignal`):** Fixed Block and Path Semaphores disappearing after the build animation finished by rendering built signals via a dedicated non-instanced visual mesh sibling matching the exact Left/Right-handed semaphore transform with live glowing aspect lights (`Green` Clear, `Red` Stop, `Cyan` Dock, `Amber` Error).
- **Alchemical Calcinator (`Build_Blender_C`) Log Cleanup:** Switched suppressed vanilla subcomponents to `Movable` before clearing their meshes, eliminating per-frame `Static` mobility warning spam in game logs.
- **Shader & Content Purity:** Maintained strictly `5` cooked `ShaderMapHash`es across all 4 Windows shader formats (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`) with `0` shader compile errors.

## [0.6.8] - 2026-12-13 (Beta)

### Runic Resonance Monolith — Cycle-Reactive Arcane Electric Show
- **6-Layer Particle Accelerator Spectacle (`Build_HadronCollider_C`):** Added a full cycle-reactive arcane storm driven by live production progress (`0% → 100%`) and power state:
  - Counter-racing cyan & violet plasma comets (`SM_FF_Spell_CometTrail`) + dynamic sweeping light accelerating along the 8-yoke Catmull-Rom track (`0.45 → 4.2 rev/s`).
  - Sequential pulsing runic induction coil halos (`SM_FF_Spell_RuneHalo`) flashing around all 8 gilded yokes as the beams pass.
  - 5 escalating jagged forked lightning arcs (`SM_FF_Monolith_LightningArc`) crackling at `10–24 Hz` between yokes, across the open center of the loop, up to the Observatory Lantern, and across the Astrolabe Halo and Apex Crystal.
  - Observatory Lantern overload point light, cycle-completion climax discharge shockwave (`SM_FF_Bifrost_Shockwave`), and speed-ramping Astrolabe Halo spin (`28 → 440 deg/s`), all distance-culled (`<= 280 m`) and keeping strictly `5` cooked `ShaderMapHash`es.

### Monumental Machine & Logistics Polish
- **Main & Satellite Astral Gates (`Build_Portal` / `Build_PortalSatellite`):** Added walkable ceremonial stone stairs with sloped ramp collision up to the raised dais, tight gilded jambs & solid tympanum sealing the portal veil cleanly on all four edges, recessed dark backing alcove, and resized spinning `SM_FF_AstralGate_Halo`.
- **Astral Ley-Line Augmenter (`Build_AlienPowerBuilding`):** Added an arched wrought-iron and ribbed dark-basalt collector cupola with underside focal receiver and crowning Arcane Cyan Beacon Crystal to terminate the vertical energy beam cleanly.
- **Arcane Familiar Rookery (Drone Port):** Fixed Clockwork Owl Familiar bone-space attachment (`drone` bone) so familiars land and take off squarely in the center of the landing rune circle.
- **Fluid Coach Depot (Fluid Freight Platform):** Overhauled the overhead timber-and-copper canopy, loading gantry, fluid nozzle alignment, and UI icons.
- **Ladder, Power-Line & Fixture Polish:** Refined power-line connections, ladders, and High-Contrast/Monochrome icons across Tier 0–8 machines (`Timber Sawmill`, `Timber Auger`, `Cobble Gear Mason`, `Power Tower`, `Runed Deep Bore Mk.3`) and Guild Shop lighting fixtures.

### Audio, Lore & Customizer Refinements
- **Arcane Grimoire & Spell Orbs:** Removed the handbell chime when throwing and sticking Spell Orbs so only clean elemental cast audio plays on throw and chime/blast audio plays on detonation.
- **Woodcutter's Axe:** Kept swing sound silent while retaining crisp wood chop, brush clear, stone hit, and tree-fell audio.
- **Wind Riders, Temporal Fragments & HUD Polish:** Rebranded Blade Runners to **Wind Riders** and Power Slugs/Shards to **Temporal Leeches / Temporal Fragments** with `21` refreshed Master Aldric VO lines; fixed Space Elevator HUD objective text, scrubbed remaining Shop trophy/cup items and schematics, and added Customizer Steel Conveyor Wall (`Build_Wall_Conveyor_8x4_04_Steel_C`) material coverage.

## [0.6.7] - 2026-12-11 (Beta)

### Seamless 4-Way Rotational Foundations
- **Dressed Stone Masonry (`M_FF_DressedStoneFoundation`):** Replaced the 1-way staggered brick layout with a `4×4`-bay (`2m×1m` limestone blocks) basketweave ashlar texture that tiles seamlessly across all `0°`, `90°`, `180°`, and `270°` foundation rotations while staying bound to local part UVs.
- **Basalt Cobblestone (`M_FF_CobbleFoundation`):** Added a dedicated `8×8` hand-split basalt cobblestone foundation material (`T_FF_CobbleFoundation`) wired to the Asphalt / Basalt Cobblestone Customizer set so rotated cobble foundations join cleanly without cutting stones along edges (leaving `M_FF_StoneCobble` on existing buildings untouched).
- **Burnished Marble Flagstone (`M_FF_PolishedMarble`):** Aligned the marble flagstone tile grid (`4×4`) with flat perimeter bevels for seamless `0°/90°/180°/270°` tiling on rotated foundations.
- **Local `UV0` Parity:** Kept all foundation materials bound to local `UV0` coordinates so textures move and rotate naturally with placed foundations rather than locking to world space, while maintaining strictly `5` cooked `ShaderMapHash`es across all four Windows shader formats.

## [0.6.6] - 2026-12-10 (Beta)

### Master Aldric Voiceover Overhaul & Illuminated Spire Slides
- **Full Master Aldric Re-Voice (`628` Lines):** Re-voiced all `628` Master Aldric narrative messages (`aldric_rsc_baritone` via `chatterbox-turbo`) with updated scripts across all four narrative waves (`wave0`–`wave3`) and refreshed intro/outro timing alignment.
- **Illuminated Spire Presentation Slides (Phases 1–5):** Upgraded the Spire of Ascension phase presentation slides with full-bleed illuminated parchment artwork backdrops and smooth pan animations synchronized to the new Phase 1–5 Master Aldric voiceovers.

### Architecture & Visual Polish
- **Leaded Conservatory Roofs (10 Pieces + Icons):** Added all `10` custom **Leaded Conservatory Roof** meshes (`Flat`, `1m/2m/4m`, and inner/outer corners) in wrought iron, warm oak, brass bosses, and leaded skylight crystal, plus matching standard, High-Contrast, and Monochrome icons.
- **Seamless Stone, Cobble & Marble Foundations:** Added flush square-top `8x1`, `8x2`, and `8x4` seamless foundation meshes for **Dressed Stone Masonry**, **Basalt Cobblestone**, and **Burnished Marble Flagstone** (eliminating 8m chamfer V-groove hairline seams while preserving Customizer Mason's Stencils), and softened Dressed Stone block tones for smoother tiling.
- **Masonry Windmill Sail Clearance:** Lowered the Masonry Windmill reefing gallery deck and extended the windshaft hub forward so rotating sails clear the walkway cleanly.

### World Crash Sites & Ground Parts Fix
- **Drop Pods, Ship Wrecks & Scattered Debris:** Fixed `EComponentMobility::Static` runtime mesh replacement via `FComponentReregisterContext` and added World Partition cell-streaming sweeps (`FWorldDelegates::LevelAddedToWorld`) so **Fallen Guild Vessels** (`BP_DropPod`), **Fallen Guild Hulls** (`BP_Ship`, with sci-fi crash/soil decals hidden), **Guild Vessel Wreckage** (`BP_DebrisActor_01..03`), and scattered `Spaceship_Debris_01..08` pieces remesh reliably across the map and Dune Desert.
- **Ground Item Pickups (`AFGItemPickup_Spawnable`):** Added runtime `BeginPlay` and post-init world sweeps so lootable ground items around crash sites display their FantisFactory meshes even on existing saves.

## [0.6.5] - 2026-12-09 (Beta)

### Artisan's Palette — Full Customizer Painting & Paint Finishes
- **Zero-Collision Customizer Painting (`Phases 1–2`):** Enabled native Customizer swatch and finish painting, eyedropper copy, and Blueprint Designer persistence across buildable machines, native C++ power buildings, belts, pipes, and Hyper Tubes while preserving untouched handcrafted textures by default.
- **Pure In-Shader `paint_active` Detection (Railroad & Spline Fix):** Replaced index-`19` (`CDI_Max`) primitive-data writes with pure in-shader detection using standard indices `0..5, 9, 10` (`CDI_LastPlusOne = 11`), eliminating `mSplineInstanceStartDataIndex` collisions on railroad track splines (`15..26`) and conveyor/pipe splines (`20..31`).
- **Protected Port Voids & Emissives:** Kept matte-black `M_FF_PortVoid` conveyor/pipe insets and glowing hearth/rune emissives (`M_FF_EmberGlow`) isolated from swatch tinting.

### All 14 Architectural Material Sets, Foundation Stencils & Heraldic Palette
- **Complete Architectural Material Coverage (`Phase 3`):** Reskinned all remaining Foundation (`Asphalt`, `GripMetal`, `PolishedConcrete`, `Glass`), Wall (`Steel`, `Glass`), and Roof (`Ficsit`, `Tar`, `Metal`, `Glass`) material sets to join Timber-Framed and Dressed Stone Masonry, including fixing the slate roof texture fallback.
- **Native 4-Orientation Foundation Stencils (`Phase 4`):** Integrated 4-orientation foundation pattern projection directly inside the shared opaque PBR graph so arrows, pathways, zones, and markings render cleanly over fantasy foundations within the strict `5`-`ShaderMapHash` budget (`42` opaque PBR materials sharing 1 hash + `M_FF_EmberGlow` + 3 translucent fluid/glass shaders).
- **Icons, Heraldic Swatches & Lore Scrub (`Phase 4`):** Added 6 Paint Finish medallion icons (`505` entries in `FF_IconLibrary`, `483` HC/Mono icon stems), added a 15-slot heraldic default palette, and scrubbed AWESOME Shop, Customizer pattern, and swatch names/descriptions for medieval fantasy lore consistency.

### Equipment & Mesh Polish
- **Hover Pack & Arcane Arquebus:** Fixed first-person Hover Pack controller grip alignment and Arcane Arquebus hand positioning/material alignment.

## [0.6.4] - 2026-12-08 (Beta)

### Arcane Grimoire & Elemental Spell Orbs (Equipment, VFX & 11 SFX)
- **Arcane Grimoire & 5 Elemental Spell Orbs (`Equip_NobeliskDetonator_C` / `Nobelisk` Ammo):** Replaced the vanilla Nobelisk Detonator with the open left-hand **Arcane Grimoire** (`SM_FF_AlchemicalDetonator`) and all 5 Nobelisk explosives with held and thrown **Elemental Spell Orbs** (`Fireball`, `Venom`, `Tempest`, `Cluster`, and `Nova` — `SM_FF_Orb_{Fireball,Venom,Tempest,Cluster,Nova}` plus updated grounded item meshes and icons).
- **Dynamic Spellcasting VFX (`FantisVisualPatcher` — `0` New ShaderMaps):** Added 3 lightweight VFX meshes (`SM_FF_Spell_CometTrail`, `SM_FF_Spell_RuneHalo`, `SM_FF_Spell_SparkMote`), a charge-reactive spinning runic sigil (`FF_GrimoireCastSigil`) + glow light (`FF_GrimoireCastLight`) on the Grimoire pages, a counter-rotating `FF_HandOrbHalo` on held orbs, oriented speed-stretched comet wakes + pooled spark motes (`kMaxActiveSpellMotes = 48`) in flight, pulsing stuck halos on landing, and dual counter-rotating elemental shockwave rune rings + burst lighting on detonation (`OnExplode_Implementation`, including dual Sun-Gold / Astral-Violet supernova rings on `Nova`).
- **11 Custom Spell & Grimoire SFX (`FantisAudioPatcher`):** Synthesized and integrated `11` mastered `48 kHz` mono SoundWaves (`SW_FF_Grimoire_{Equip,Charge,Detonate}`, `SW_FF_Spell_{Fireball,Venom,Tempest,Cluster,Nova}_Cast`, `SW_FF_Spell_Orb_Stick`, and `SW_FF_Spell_Detonate_{Elemental,Nova}`) with Wwise interception (`EFantisAudioBus::Spell`, concurrency `8`) and Dedicated Server `#else` stubs.

### Bardic Soundbox & Guild Shop Decor Packs
- **Bardic Soundbox (`AFGBoomBoxPlayer`):** Replaced vanilla Boombox held, placed, and item visuals with the medieval **Bardic Soundbox** (`SM_FF_BardicBoombox`, `SM_FF_BardicBoombox_Item`, `T_Icon_BardicBoombox_{256,512}`) and updated display/Codex text.
- **Guild Torches & Braziers (`USchematic_FF_Shop_TorchlightPack`):** Added wall-mounted torches (`SM_FF_WallTorch`) and standing braziers (`SM_FF_StandingBrazier`) in `FFBuildableDecor` featuring sculpted flickering ember flames (`SM_FF_TorchFlame`), warm dynamic point lights, and custom wall/floor holograms.
- **Guild Courtyard & Relics Pack (`USchematic_FF_Shop_GuildDecorPack`):** Added 5 medieval Guild Shop courtyard decor buildables: **Fallen Arrival Vessel Monument** (`SM_FF_ArrivalVessel_Monument`), **Hay Bale** (`SM_FF_Prop_HayBale`), **Oak Kegs** (`SM_FF_Prop_OakKegs`), **Guild Banner** (`SM_FF_Prop_GuildBanner`), and **Crate Stack** (`SM_FF_Prop_CrateStack`).

### Master Aldric VO, Narrative & Icon Parity
- **Master Aldric Voiceovers & Lore:** Rewrote and re-synthesized `6` Master Aldric VO lines (`VO_MSG_Sulfur_NobeliskDetonator`, `VO_MSG_Mycelia_GasNobelisk`, `VO_MSG_Quartz_PulseNobelisk`, `VO_MSG_Sulfur_ClusterNobelisk`, `VO_MSG_Sulfur_NukeNobelisk`, `VO_MSG_Shop_Boombox`) and narrative manifests for the Arcane Grimoire, Elemental Orbs, and Bardic Soundbox.
- **Icon Parity Update:** Updated High-Contrast (`471` pairs), Monochrome (`471` icons), and `FF_IconLibrary` (`493` entries) with all new Spell Orb, Grimoire, Bardic Soundbox, Torch, and Courtyard Decor icons.

### Verification
- Verified C++20 unit tests (`run_tests.sh`), Linux Editor build, Win64 + Win64Server + LinuxServer Shipping packaging (`0` shader compile errors), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, pure `FantisFactory/Content/`, local deployment, and `check_env.sh`.

## [0.6.3] - 2026-12-08 (Beta)

### Architecture & Roofs
- **Thatched / Hay Roofs (`Build_Roof_Tar_*` & `MaterialDesc_Roof_Tar`):** Added seamless combed straw material `M_FF_ThatchedStraw` (`T_M_FF_ThatchedStraw_{BaseColor,NormalDX,ORM}`) and all 10 custom thatched roof meshes (`SM_FF_ThatchRoof_{Flat,1m,2m,4m,InCorner_1m/2m/4m,OutCorner_1m/2m/4m}`) replacing the vanilla Tar Roof set, plus `MaterialDesc_Roof_Tar` Customizer swatch icons (`T_Icon_ThatchRoof_*`) and medieval descriptor names.

### Equipment & First-Person Visuals
- **Artificer 1P/3P Gauntlets (`AFGCharacterPlayer`):** Baked `2048x2048` leather/brass/iron/arcane-rune gauntlet textures (`T_FF_ArtificerGlove_{BC,N,MREA,IDMask}`) overriding `PioneerGlove_01` across both first-person (`GetMesh1P()`) and third-person (`Get3PMesh()`) pioneer meshes.
- **Hover Pack 1P Arcane Control Grips:** Added left and right `SM_FF_HoverGrip_L` and `SM_FF_HoverGrip_R` static meshes attached to `controller_l` / `controller_r` on `Hoverpack_1P_GEN_VARIABLE` (`SK_1pHoverPack_01`), dynamically tracking equipped/first-person/hover visibility states.
- **Steam-Driven Timber Saw (`Equip_Chainsaw_C` / `Desc_Chainsaw_C`):** Replaced vanilla Chainsaw held/item visuals with `SM_FF_SteamTimberSaw`, grounded `SM_FF_SteamTimberSaw_Item`, and `T_Icon_SteamTimberSaw_{256,512}` (strictly preserving `AFFWoodcuttersAxe` unchanged).

### Bugfixes (Void Privy, Pipe Sight Ring, Clockwork Elevator & Building Menu Headers)
- **Always-On Building & Terminal Menu Headers (`FantisUIThemePatcher` / `FantisUIThemeCore`):** Normalized vanilla sci-fi window titles and tab headers unconditionally across all modes (even when the experimental Steampunk UI option is off), fixing `Molecular Analysis Machine` / `MAM` -> **Scholar's Study**, **Hard Drive Library** -> **Cipher-Slate Archive**, **Space Elevator** -> **Spire of Ascension**, **HUB Terminal** -> **The Keep**, **AWESOME Sink/Shop** -> **Guild Tribute Kiln** / **Guild Shop**, **Dimensional Depot** -> **Dimensional Rift Vault**, **Blueprint Designer** -> **Guild Drafting Pavilion / Grand Drafting Hall / Basilica**, **Drop Pod** -> **Fallen Guild Vessel**, and all remaining building/station/vehicle menus.
- **Void Privy (`Build_FF_VoidPrivy`):** Fixed interior doorway collision and geometry so pioneers can walk cleanly inside, respawn, and use the basin to wash hands.
- **Copper Pipe Sight Ring (`SM_FF_PipeSightRing`):** Restored standard pipeline click-through interaction and added `3` animated pulsing brass fullness and flow-wave collars (`SM_FF_PipeSightPulseRing`).
- **Clockwork Elevator (`SM_FF_Elevator_FloorStop` / `SM_FF_Elevator_Button`):** Restored visible and interactive floor-stop Call buttons.

### UI Icons & Verification
- **Icon Parity Update:** Regenerated High-Contrast (`463` pairs), Monochrome (`463` icons), and `FF_IconLibrary` (`478` entries, `violations=0`) including all 11 new `ThatchRoof_*` and `SteamTimberSaw` icons.
- **Technical:** Verified C++20 unit tests (`run_tests.sh`), Linux Editor build, Win64 + Win64Server + LinuxServer Shipping packaging (`0` shader compile errors), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, pure `FantisFactory/Content/`, and local deployment (`check_env.sh`).

## [0.6.2] - 2026-12-07 (Beta)

### UI & Sign Icons
- **High-Contrast Item & Build Icons *(Opt-In)*:** Added a **High-Contrast Item & Build Icons** option in Mod Options (`452` high-contrast icon pairs across items, machines, and Shop pieces).
- **Monochrome Sign / Blueprint IconLibrary:** Added `467` monochrome medieval icons registered in `FF_IconLibrary` for Vanilla Signs and Blueprint icons.

### HUB, Spire & Architecture Polish
- **Spire Blueprint Table & Direct3D HUB Upgrades:** Added the **Spire Blueprint Table** (`SM_FF_SpireBlueprintTable`) beside the Spire of Ascension and upgraded the **HUB Terminal**, **HUB Workbench**, and outward-facing (`+Y`) twin **HUB Hearth Burners** with clean ambient-occlusion bakes.
- **Timber Switchback Stairs (Left & Right):** Added `SM_FF_Stairs_Left` and `SM_FF_Stairs_Right` with sloped walkable collision, Warm Oak treads and handrails, Wrought-Iron stringers/pickets, Brass finials, Dressed Stone plinths, build menu/HC/mono icons, and medieval descriptor names.
- **Sloped Ramp Railings & Fences:** Added sloped Ramp Fence & Guard Railing variants (`1m`, `2m`, and `4m` Left/Right).
- **Ramp Wall & Inverted Ramp Wall UV Fix:** Added a `2x2` UV transform matrix across the shared opaque PBR graph plus 8 Ramp Wall material instances (`1m`, `2m`, `4m`, `8m`) so both **Timber-Plaster** and **Dressed Stone** Ramp Walls and Inverted Ramp Walls match regular `8x4` wall tile scale and upright plank/brick orientation.
- **Spiked Iron Picket Fence (`Build_ChainLinkFence_C`) & Shop Skin Rules:** Lowered the fence top rail and raised taller forged brass spear spikes + pillar finials for clear eye-level silhouette visibility, and excluded custom-mesh Shop classes from `ApplyShopTierSkins()` in `FantisShopSkinRulesGenerated.inl`.

### Items, Poles & World Polish
- **Smokeless Powder (`SM_FF_SmokelessPowder`):** Fixed lid transform clipping through the barrel side and replaced the solid top wood cap with a recessed charcoal propellant bed, extruded pellets, and brass/copper measuring scoop.
- **Quartz Crystal Material (`M_FF_QuartzCrystal`):** Created seamless `2048x2048` crystalline mineral PBR maps replacing the sail-canvas grid texture on **Raw Quartz** (`SM_FF_RawQuartz`) and **Quartz Crystal** (`SM_FF_QuartzCrystal`).
- **Aether Wing Harness & Poles Compatibility:** Polished Tier 5 **Aether Wing Harness** visuals, and expanded `FantisVisualPatcher` pole patching across all `mPoleVariations` indices and `AFGBuildablePole` subclasses (ensuring compatibility with mods such as *Longer Conveyor/Pipe Supports*).
- **Fallen Guild Vessel (`BP_DropPod_C`) Hardening:** Patched the Blueprint SCS static-mesh template, hid FICSIT decal components, invalidated stale cooked component instancing data, and added an existing-actor world sweep.

### Verification
- Verified clean C++20 unit tests (`run_tests.sh`), Linux Editor build, Win64 + Win64Server + LinuxServer Shipping packaging (`0` shader errors), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, pure `FantisFactory/Content/`, and local deployment (`check_env.sh`).

## [0.6.1] - 2026-12-06 (Beta)

### Dedicated Server Movement & Collision Parity Fix
- **Dedicated Server Static-Mesh & Collider Sync (`FantisVisualPatcher`):** Enabled CDO, Blueprint SCS/ICH, `AbstractInstance`, factory legs, HUB (`TradingPost`) stages, Spire phases `1–5`, Elevator shaft/cabin/console, Railroad signal, and DropPod/CrashSite static-mesh and collision overrides — plus vanilla collider and decorator fog-plane suppression — on Dedicated Server (`UE_SERVER` / `IsRunningDedicatedServer()`), eliminating movement desync ("stuck in glue" / rubber-banding between adjacent buildings) while keeping materials, MIDs, VFX, SFX, UI, and icons strictly client-only.
- **Custom C++ Buildables Server Collision (9 Buildings):** Updated `AFFBuildableWindmill` / `MasonryWindmill` / `AetherWindSpire`, `AFFBuildableSteamBoiler` / `MithrilBoiler` / `ArcaneBoiler`, and `AFFBuildableSteamTurbine` / `MithrilSteamTurbine` / `AstralSteamDynamo` so Dedicated Server loads and assigns `mTowerMesh` / `mBodyMesh` and disables the fallback `mCollisionBox` (`ECollisionEnabled::NoCollision`), keeping decorative/animated sub-meshes (`mSailHubMesh`, `mFlywheelMesh`) and material GC rooting client-only.
- **Walkway Ramp Convex Hull (`SM_FF_Walkway_Ramp`):** Added sloped `UCX_SM_FF_Walkway_Ramp_01` convex collision (`rot_deg=(0.0, pitch, 0.0)`), re-exported from Blender, and reimported into UE5 (`BodySetup` / `KConvexElem`).

### Tooling & Technical
- **Local Dedicated Server Deploy Script:** Added `SERVER_ROOT` to `tools/env.sh` and `tools/deploy_server_local.sh` for deploying `FantisFactory-LinuxServer.zip` + `HudItemTooltips-LinuxServer.zip`.
- **Verification:** Verified live on a Linux Dedicated Server (`SML` `3.12.1`, `237` visual overrides, all 9 custom buildable CDOs configured) with client test pass, strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6` (`0` shader errors), pure `FantisFactory/Content/`, and passing C++20 unit tests and `./tools/check_env.sh`.

## [0.6.0] - 2026-12-06 (Beta)

### Beta Milestone — Complete 10-Tier Progression (Tiers 0–9) & Phase 5 Grand Finale
- **Tier 9 — Celestial Overhaul:** Added custom AAA Tier 9 assets, icons, and progression for **Arcane Singularity Forge** (rotating rings & Nebula Core), **Celestial Altar** (animated astrolabe & clear pipe clearance), **Main & Satellite Astral Gates** with Halos, **Mk.6 Astral Conduit Belts & Astral Light Lifts**, **Spire of Ascension (Phase 5)** with **Aurora Ribbons**, **Celestial Crown**, and **Floating Sanctuaries**, plus full Tier 9 items and normalized icons (**Philosopher's Stone**, **Arcane Diamond**, **Ascendant Aetherium**, **Aetherium Mana Rod**, **Astral Ingot**, **Astral Power Matrix**, **Astral Sigil Lattice**, **Astral Warp Vessel**, **Chrono Arcane Matrix**, **Chrono Shard**, **Crystallized Void Sphere**, **Grand Grimoire Nexus**, and **Reality Anchor**).
- **Phase 5 Grand Finale & Arcane Spire Ascension Console:** Overhauled the Phase 5 Launch Console with an always-on `1546×1024` mahogany & brass panel, high-contrast obsidian scrying monitor, true circular `1..7` Astrolabe Dial, `10..0` Ley-Line Stabilizer sliders, Ascension Lever, ritual buttons (*Dust the Grimoires* / *Feed the Familiar* / *Warm the Wizard's Tea*), complete fantasy status/log rewrites (`> Familiar Fed.....Completed!`, etc.), custom arcane UI SFX, and fantasy-themed End Credits.
- **Choreographed 125s Sky Finale, Master Aldric VO & Astral Portal:** Added progressive Sky Runic Circles (`Stage 0–5`), Spire Bifrost beam VFX, and a 5-act 125-second Grand Finale synced to Master Aldric's `VO_MSG_OutroSequence` (`112.35s`) and `SW_FF_Bifrost_Finale` (silencing all 13 vanilla ADA outro VO tracks on `Sequence_PA_Launch` and suppressing sci-fi launch VFX/audio), culminating in a permanent overhead **Golden-Prismatic Astral Portal** (`SM_FF_SkyPortal_ArchCrown`, `SM_FF_SkyPortal_EventHorizon`, `SM_FF_SkyPortal_Starburst`).

### Machines, Railways, Architecture & World Polish (Tiers 0–8)
- **Guild Shaping Mill Redesign:** Renamed **Timber Sawmill** → **Guild Shaping Mill** (`Build_ConstructorMk1_C`) with a complete AAA workshop press/flywheel/anvil rebuild, remixed mechanical SFX loop, and regenerated Master Aldric VO lines.
- **Tier 6 Grand Railways Overhaul:** Rebuilt the Tier 6 Locomotive, Freight Carriages & Cargo Containers, Buffer Stop, Block/Path Semaphores, and Railway Stations/Platforms on the shared AAA material set with walkable catwalk/platform physics, exterior station indicator lanterns, and aligned roof sign frames.
- **Doors, Windows, Glass Floor, Indicator Lantern & Port Voids:** Added the global Arcane **Indicator Lantern** (`SM_FF_IndicatorLantern`) and grounded Miner indicators; overhauled fantasy doors, inset doorways, 9 window/frame styles + 23 icon pairs, and skylight glass floor glazing; enforced recessed matte-black `M_FF_PortVoid` planes/discs across conveyor/pipe ports and floor/wall holes.
- **Ores & Sky Fauna Polish:** Uniformly scaled up all 10 raw mined ores plus 4 mineral derivatives (`1.45×–2.80×` to `0.71–1.12 m` width) with refreshed icons for conveyor belt parity, and refined Manta Dragon adult & hatchling flight animation and altitude alignment.

### Technical
- Strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6` (`0` shader compile errors), pure `FantisFactory/Content/` (`2542 .uasset/.umap` files, `0` stray files), Linux Editor build, multi-target Shipping packaging (Win64 Client, Win64 Server, Linux Server), and passing C++20 unit tests (`ProgressionCore`, `AudioCore`, `UIThemeCore`) and environment checks.

## [0.5.6] - 2026-12-05

### Foundations, Walls & Build Cost Polish
- **Timber-Framed Foundation & Timber-Plaster Wall Material Fix:** Stopped `ApplyShopTierSkins()` from overwriting 33 AWESOME Shop Timber-Framed (`FicsitSet`) foundation pieces (Foundation Stairs 1m/2m/4m, Double Ramps, Corner Ramps, Inverted Ramps & Corners, Quarter Pipes, and Corner Extensions) and 20 Timber & Plaster (`FicsitWallSet`) wall/door/window pieces with Dressed Stone, and added missing `Build_QuarterPipeCorner_02_C` / `Build_QuarterPipeCorner_03_C` coverage to `ApplyFoundationMaterialOverrides()`.
- **Pure-Timber Foundation Stairs Icon:** Updated `T_Icon_Shop_FoundationStairs_{256,512}` to pure timber planks with warm oak stringers and wrought-iron brackets (removing alternating stone riser blocks).
- **Uniform Size-Scaled Foundation Costs (All 5 Material Sets, 210 Recipes):** Standardized build costs across `Timber-Framed`, `Dressed Stone`, `Asphalt`, `Grip Metal`, and `Polished Concrete` (`1x` finish material + size-scaled shape costs) so every material scales consistently by thickness:
  - **1m** (and 2m Double Ramps): `1` primary + `1` Cut Stone (`2` Cut Stone for pure-stone sets)
  - **2m** (and 4m Double Ramps): `2` primary + `1` Cut Stone (`3` Cut Stone for pure-stone sets)
  - **4m** (8m Double Ramps & Quarter Pipes): `4` primary + `2` Cut Stone (`6` Cut Stone for pure-stone sets)

### Technical
- Verified `403` square icon pairs (`violations=0`), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6` with `0` shader compile errors, pure `FantisFactory/Content/`, Linux Editor build, and passing C++20 unit tests and environment checks.

## [0.5.5] - 2026-12-05

### UI & Visual Overhauls
- **Steampunk HUD & Menu Overhaul (Opt-In / Experimental):** Added the `EnableMagicalSteampunkUI` Mod Options toggle (off by default, live toggleable with full widget snapshot & restore across world cleanup and GC) theming the HUD, Build Menu, Radial Wheel, Codex, Shop, Equipment, Workbench/Machines, Keep Milestones, Spire of Ascension (`Phase 0–4`), Woodcutter's Axe HUD, and Overclock Lock Cover (`T_UI_FF_Cover_BrassHatch`) with 43 handcrafted mahogany, brass, walnut, parchment, and aether-tube 9-slice textures while keeping vanilla UI audio intact.
- **Wooden Lookout Tower Open-Platform Redesign:** Rebuilt `SM_FF_WoodenLookoutTower` with an open cantilevered observation deck (`Z = 19.62 m`), split top west girt around the ladder hatch corridor, low exit grab rails, high center-supported canopy (`22.84 m` eaves / `24.16 m` finial), updated `256`/`512px` icons, and updated buildable description.

### Collision & Stability Fixes
- **Conveyor Lift Front Connector (`mBellowMesh`) Collision Fix (Mk.1–Mk.5):** Added vanilla-parity `UCX` simple collision (`1.00 × 1.94 × 1.92 m`) to `SM_FF_WoodLift_Bellow`, `SM_FF_IronLift_Bellow`, `SM_FF_ClockworkLift_Bellow`, `SM_FF_RunedLift_Bellow`, and `SM_FF_LevitationLift_Bellow` so the front sleeve where conveyor lifts connect to machines is solid rather than walkthrough (applies retroactively to existing saves on reload).

### Technical
- Verified `403` square icon pairs (`violations=0`), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6` with `0` shader compile errors, pure `FantisFactory/Content/`, Linux Editor build, and passing C++20 unit tests (`ProgressionCore`, `AudioCore`, `UIThemeCore`) and environment checks.

## [0.5.4] - 2026-12-04

### Machines, Pipes & VFX Fixes
- **Astral Ley-Line Augmenter AAA Overhaul & Live Vortex Tracking:** Rebuilt `SM_FF_AstralPowerAugmenter` (`10,040` tris) and `SM_FF_AstralPowerAugmenter_Core` (`2,352` tris) with a stepped octagonal plinth, radial conduits, pier alcoves, dual wrought-iron/brass ribs, `11.30 m` tension ring with 8 focusing lenses, emitter spire, and collimator halo. Added Game-Thread live VFX tracking so the floating crystal follows the active Somersloop vortex cleanly across idle/unfueled/fueled states while suppressing `mVFX_VentSmoke`.
- **Clockwork Booster Pump & Pipe Seam Fixes:** Rescaled `SM_FF_ClockworkPump` (`2,436` tris) to compensate for `PumpMesh` `0.76` scale so it wraps cleanly outside pipelines with a grounded power mast and indicator bracket; eliminated side UV seams on **Copper Pipe Mk.1** (`SM_FF_CopperPipe_Mk1`) and **Mithril Pipe Mk.2** (`SM_FF_MithrilPipe_Mk2`).
- **Guild Tribute Kiln (`Build_ResourceSink_C`) Debris VFX Fix:** Hid `SM_ResourceSink_VFX_01` and suppressed vanilla debris/dust `UFXSystemComponent`s across begin play, production/idle hooks, and active ticks so ash/gravel particles no longer spill out of the brick dome.

### Equipment, Mixtape, Icons & Naming Fixes
- **Arcane Hover Cloak Alignment & Polish:** Re-aligned `SM_FF_ArcaneHoverCloak` (`2,548` tris) to `SK_3pHoverPack_01` dorsal component space (`+Y` outward, `Z = 1.07–1.66 m`) so it mounts cleanly on the pioneer's back instead of under their feet, and seated wing crystal gems flush onto the upper gold spars.
- **Free Medieval Boombox Mixtape (*Bard's Guild: Songs of the Realm*):** Added a standalone `0`-Coupon AWESOME Shop schematic (`USchematic_FF_Shop_MedievalMixtape`) in the Boombox Tapes category (`SC_RSS_Boombox_C`), kept `ResourceSink_Boombox_C` repeatable, and unconditionally unlocked the free tape on loaded saves.
- **Crossbow Bolts, Silk Parachute Icon & Recipe Naming:** Fixed the 45° sideways arrowhead tilt on **Iron Bolt**, **Shock-Ward Bolt**, and **Shatter Bolt**; redesigned **Silk Parachute** (`SM_FF_GliderCanopy_Item` / `T_Icon_GliderCanopy`) as an open billowing parachute canopy over a harness pack so it no longer resembles Alclad Aluminum Sheets; renamed `Alternate: Fine Alchemical Powder` -> `Alternate: Fine Blasting Powder`.
- **Global Z-Fighting Cleanup & Melee Weapons:** Eliminated near-coplanar Z-fighting across 263 static meshes and included updated **Warding Rod** & **Thunder-Maul** melee weapon assets.

### Technical
- Verified `403` square icon pairs (`violations=0`), strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6` with `0` shader errors, `0` Win64 PDB `adjustor` thunk hits, pure `FantisFactory/Content/`, and passing C++20 unit tests and environment checks.

## [0.5.3] - 2026-12-04

### Machine Redesigns, Wire & Grid Alignment
- **Brass Foundry AAA Overhaul & Power Wire Fix:** Rebuilt `SM_FF_BrassFoundry` (`7,596` tris, Grade `A`) with unified West/East masonry wing walls and upper deck tying all six foundation piers together, a ribbed brass cupola with copper bustle pipe and 4 tuyeres, tapered brick smokestack, twin Great Bellows on timber trestles, refractory pouring trough into a tilting brass ladle & jib hoist, Bourdon pressure gauge/valve, and clear East ladder landing. Fixed `PowerConnection` pylon placement to exact mesh-local `(-4.20, -3.20, 5.55)` (`UCX_SM_FF_BrassFoundry_03` aligned), relocated chimney smoke VFX to the smokestack crown, and suppressed vanilla `mHeatParticle01`/`mHeatParticle02`.
- **Waterwheel Pump Redesign & Rotating Wheel:** Redesigned `SM_FF_WaterWheelPump` with an open starboard flume housing a separate animated rotating timber waterwheel (`SM_FF_WaterWheelPump_Wheel`), rerouted the aqueduct pipe cleanly down the centerline away from the wheel, and suppressed floating vanilla extractor particles.
- **Steam Boiler Width Parity & Grid-Aligned Inputs (Mk.1–Mk.3):** Widened **Firetube Steam Boiler (Mk.1)** and **Mithril Pressure Boiler (Mk.2)** meshes and collision/clearance boxes to match their companion Steam Turbines (`Mk.3` width preserved), and aligned fuel and water input ports to the build grid across Mk.1 (`±200 cm`), Mk.2 (`±200 cm`), and Mk.3 (`±400 cm`) boilers.

### Logistics — Timber Lift Attachments & Notched Splitters/Mergers
- **New Timber Lift Splitter & Timber Lift Merger:** Added medieval oak-and-iron `SM_FF_TimberLiftSplitter` and `SM_FF_TimberLiftMerger` meshes, `256`/`512px` icons, Timber Planks build costs, and localized tooltips for vertical bucket-elevator attachments.
- **Notched Octagonal Splitters & Mergers (All 10 Units):** Redesigned **Timber Splitter/Merger** (ground & lift), **Runic Sorting Junction** (ground & lift), **Priority Sorting Confluence** (ground & lift), and **Arcane Programmable Splitter** (ground & lift) with 45° chamfered corner piers, `0.96 m`-wide × `0.54 m`-deep side inspection/upgrade notches, recessed `PortVoid` throats, and 5-hull notched UCX collision so side-by-side belts at `4.00 m` spacing stay visible and easy to target/upgrade.

### Technical
- Re-imported all updated meshes and buildable icons (`402` square icon pairs, `violations=0`); maintained strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, `0` shader compile errors, `0` `Fantis`/`FF` `adjustor` thunk hits in Win64 Shipping PDBs, pure `FantisFactory/Content/` (`.uasset`/`.umap` only), and passing C++20 unit tests and environment checks.

## [0.5.2] - 2026-12-03

### Tooltips, Mod Options & Equipment Polish
- **Tooltip Overhaul & Opt-In Mod Options (`UFFModConfiguration`):** Added SML Mod Options toggle **Show Vanilla Names in Tooltips** (`ShowVanillaNamesInTooltips`, default off) to optionally append original Satisfactory names (e.g., `Vanilla: Circuit Board`) across inventories, Craft Bench, machines, Build Menu, Codex, and HUD trackers, expanded Tier 0–8 equipment/fluid/vehicle tooltips, and added `ScrubUnpatchedBuildableTooltips()` cleanup.
- **Dowsing Compass (Object Scanner) Live Reskin:** Replaced the static `SM_FF_DowsingCompass` mesh override with a body-only fantasy brass-and-wood texture reskin (`T_FF_ObjectScanner_{BC,N,AOMasks,Refl}`) on the native animated Object Scanner skeletal mesh (`Slot 0` only, keeping `GlassMat` and live `ScreenMat` intact in 1P/3P and dropped/conveyor views) along with updated `T_Icon_DowsingCompass_{256,512}` icons.
- **Woodcutter's Axe Audio Polish:** Removed the whistling wind swing sound (`SW_FF_Axe_Swing_01`–`03`) from `AFFWoodcuttersAxe::PlayChopMontage()` while preserving all wood chop, tree fell, brush clear, stone/surface impact, and equip/unequip sounds.

### Tier 0 & Tier 3 Z-Fighting Fixes
- Eliminated near-coplanar Z-fighting across **The Keep (HUB)** (`Stg01`–`Stg06`: courtyard entry stairs, west handrail/stringer/apron, staggered Tudor walls/corner posts/doorway headers, outward-shifted windows/calendar frame, bargeboards, ridge iron, and roof slate), **Hearth Burner**, **Stone Bloomery (Smelter)** (shaft frustums, quoins, iron bands, bellows tuyeres), **Stone Workbench** (vise jaw, anvil, pier collars, canopy), **Stone Cistern** (piers, hoops, pipe saddle), **Stone Factory Foot/Leg**, **Spire Foot/Leg**, **Timber Sawmill** (gable tympanums/rafters/peak clamps and exterior-tangent flywheel leather belts), and **Timber Workshop** (roof slope & rear brace).

### Technical
- Re-imported all updated meshes, Object Scanner reskin textures, and buildable icons (`400` square icon pairs, `violations=0`); maintained strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, `0` `Fantis`/`FF` `adjustor` thunk hits in Win64 Shipping PDBs, pure `FantisFactory/Content/` (`.uasset`/`.umap` only), and passing C++20 unit tests and environment checks.

## [0.5.1] - 2026-12-03

### Visual & UI Polish
- **Workshop & Stone Bloomery Z-Fighting Fixes:** Separated coplanar side-wall, framing, hearth grate/ember core, chimney flue, conveyor sill, and indicator bracket planes on `SM_FF_TimberWorkshop` and `SM_FF_StoneBloomery` by `>= 2–6 cm` to eliminate exterior distance Z-fighting.
- **HUB Milestone Send Crystal Push-Button:** Redesigned all `T_UI_HubCrystal_{Inactive,Active,Hover}` and `T_UI_HubTutorialCrystal_{Off,Inactive,Active,Hover}` textures into an overhead jewel-cut faceted sapphire push-button seated in an arcane brass-and-obsidian socket while preserving the luminous glow palette and crisp hover facet legibility.
- **Stack-Aligned Storage Container Ladders (Mk.1 & Mk.2):** Aligned all 4 exterior ladders on both `SM_FF_TimberStorageChest` (`6,660` tris, `4.00 m` stack height) and `SM_FF_GrandStorageVault` (`9,624` tris, `8.00 m` stack height) to matching `(X = ±2.52, Y = ±3.70)` rails and a continuous `0.40 m` rung cadence (`0.20 + k × 0.40 m`) across Mk.1+Mk.1, Mk.2+Mk.1, and Mk.2+Mk.2 stacks.

### Technical
- Re-imported all updated meshes, buildable icons (`400` square icon pairs, `violations=0`), and HUB crystal UI textures cleanly (`0` errors); maintained strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, `0` `Fantis`/`FF` `adjustor` thunk hits in Win64 Shipping PDBs, pure `FantisFactory/Content/` (`.uasset`/`.umap` only), and passing C++20 unit tests and environment checks.

## [0.5.0] - 2026-12-03

### Tier 7 — Sky-Silver Metallurgy, High Alchemy & Hover-Flight
- **Sky-Silver & High Alchemy Chains:** Added Sky-Silver Ore/Ingot/Shards/Slurry, Vitriol Elixir, Gilded Sky-Silver Plate, Runed Sky-Silver Casing, Aether-Ley Cell, Void-Ward Filter, Astral Resonator, and Astral Chronometer Core with full 256/512px icons and custom meshes.
- **Machines, Logistics & Equipment:** Added **Alchemical Calcinator** (with vanilla floating-liquid suppression), **Levitation Conveyors & Lifts Mk.5** (`780`/min), **Arcane Hover Cloak**, **Arcane Warding Vestments**, and **Archmage's Grimoire**.

### Tier 8 — Mana Core Reactors, Familiar Couriers, Runic Monoliths & Spire Phase 4
- **Power, Conversion & Extraction:** Added **Mana Core Reactor** (`2,500 MW`), **Runic Resonance Monolith** (with foundation/uneven-surface placement and bar geometry fixes), **Arcane Familiar Rookery** & **Clockwork Owl Familiar** aerial couriers, **Runed Deep-Bore Mk.3**, and **Ley-Well Resonator & Tap**.
- **Sulfur Endgame & Spire Phase 4:** Added full Tier 8 items/fluids (Aether-Flux Core, Starfire Propulsion Engine, Condensed Star-Core, Celestial Plasma, Starfire Elixir, Starlight Aqua Regia, Void-Shard/Astral Ash chains), **Spire of Ascension (Phase 4)** + Constellation Halo & Floating Islands, Tier 7–8 Milestones, Scholar's Study (MAM) nodes, Quartermaster Stall packs, and `30` Tier 7–8 Runic Cipher-Slate Alternates.

### Tier 6–7 Steam Power Overhaul & Steam Crafting System
- **Mk.2 & Monumental Mk.3 Steam Power:** Added **Superheated Steam** (`250 MJ/m³`), Tier 6 **Mithril Pressure Boiler Mk.2** & **Mithril Steam Turbine Mk.2** (`600 MW`), and redesigned Tier 7 **Runic Aether-Core Boiler Mk.3** & **Astral Steam Dynamo** (`1,250 MW`, ~2×2-foundation cathedral chassis, twin copper condenser towers, corner arcane obelisks/pylon, and 3-stage vertical spinning gyroscope).
- **Steam Crafting & Hard Drive Alternates:** Added `3` baseline steam crafting recipes (**Steam-Forged Boiler Plate**, **Superheated Extruded Brass Tubing**, **Superheated Vitriol Synthesis**), upgraded **Steamed Copper Sheet**, and added `7` steam-powered Runic Cipher-Slate Alternates (**Steam-Cured Elastic Resin**, **Steam-Pressed Steel Girders**, **Superheated Steam-Blast Steel**, **Hydrothermal Quartz Crystal**, **Autoclaved Sky-Silver Slurry**, **Steam-Cracked Aether Spirits**, and **Steam-Catalyzed Aqua Regia**).

### Master Aldric Animated Parchment Proclamations
- Replaced all Space Elevator ADA slideshows (Phases 1–5) with native `UFFPresentationSlideWidget` + `21` `UFFSlide_*` Slate widgets across `43` subtitle routes using `111` medieval parchment layers synced to Master Aldric voiceover and phase-matched *Bard's Guild* Boombox music (`ff.PlaySpireSlide`).

### Recipe Balance & Acoustic Audio
- Rebalanced Tier 3–4 Brass Tubing (`20/min`), Refined Brass (`60/min`), Molded Brass Tubing (`50/min`), **Alternate: Master Kiln** (`4:1`), **Alternate: Peat Coal** (`3:1`), **Alternate: Quartz-Faced Cogitator** (`10/min`), and **Conjured Timber** (`120/min`), plus added Tier 6–8 acoustic SFX profiles in `FantisAudioPatcher`.

### Technical
- Maintained strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, `0` `Fantis`/`FF` `adjustor` thunk hits in Win64 Shipping PDBs, `400` square icon pairs (`violations=0`), pure `FantisFactory/Content/` (`.uasset`/`.umap` only), and passing C++20 unit tests, editor build, and environment checks.

## [0.4.2] - 2026-12-02

### Mesh Solidification & 2K PBR Re-Bake (The Keep HUB & Tier 6 Railways)
- Re-solidified and re-baked all 16 TRELLIS.2 img2mesh assets across **The Keep (HUB)** (`SM_FF_TheKeep_HUB_Stg01`–`05`, `SM_FF_TheKeep_HUB`, `SM_FF_HubWorkbench`, `SM_FF_HubTerminal`, `SM_FF_HubHearthBurner`) and **Tier 6 Grand Railways & Stations** (14 meshes) via GPU solid dual-contouring and FA-QEM (`be=0`, `nm=0`, `back_hits=0`), eliminating torn UV seams, dark interior backface poke-through, and the octagonal corner lamp post pedestal notch.

### The Keep (HUB) Collision Overhaul
- Disabled the leftover vanilla `4.6 m × 1.6 m × 2.7 m` solid pawn blocker (`Box_GEN_VARIABLE`) on `Build_WorkBenchIntegrated` while preserving tight mesh collision and E-key crafting on `SM_FF_HubWorkbench`.
- Replaced the vertical monolith roof UCX on `SM_FF_TheKeep_HUB` (`Stg04`–`06`) with sloped `RoofWest`/`RoofEast` slabs, triangular gables, and flat interior `Ceiling` while shifting the exterior roof ladder (`X = -5.54 m`) and relocating `HubLadderComponent` so players can climb cleanly onto the roof.
- Replaced oversized brazier and corner lamp post box colliders with tight 8-sided octagonal convex hulls (`BrazierBase`/`BrazierBowl`, `Lamp*Base`/`Lamp*Post`), split the tapered chimney collider, added sloped `PorchAwning` collision, closed courtyard/side-step micro-gaps, and hardened vanilla HUB prop/skeletal collision suppression (`SetStaticMesh(nullptr)` + `NoCollision`).

### Technical
- Maintained strictly **5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`, verified `nonzero_this_adjustment=0` across all `685` Win64 Shipping SML hook symbols, and passed all C++20 tests, icon parity (`338` pairs, `violations=0`), content purity (`2,011` `.uasset`/`.umap`, `0` stray files), and environment checks.

## [0.4.1] - 2026-12-02

### Bug Fixes & Stability
- **Critical Crash Fix (Save Load & HUB Placement on Satisfactory `1.2.6` / `CL-523335`):** Removed all 5 secondary-base `IFGSignificanceInterface` (`ThisAdjustment = 1552`) SML hooks across `FantisAudioPatcher` and `FantisVisualPatcher` that caused `EXCEPTION_ACCESS_VIOLATION` (`AActor::GetNetOwningPlayerAnyRole`) when loading saves with factories or placing the HUB; replaced with safe primary-vtable (`ThisAdjustment == 0`) `BeginPlay` + `TryStart*`/`TryStop*` hooks and `GetIsSignificant()` polling in `OnAudioRefreshTick`.

### The Keep (HUB) Overhaul & UI
- **Redesigned Courtyard & Progressive Phase 0 Construction:** Rebuilt **The Keep (HUB)** with an open timber-and-stone courtyard, half-timbered lodge, walkable staircase collision, interior arcane toilet and medieval guild wardrobe, stone hearth burners, forge workbench, lectern terminal, and integrated stone platform curb.
- **Progressive Stages & Build Hologram (`Holo_TradingPost_C`):** Added progressive 6-stage Phase 0 construction (`SM_FF_TheKeep_HUB_Stg01`–`Stg05` + `SM_FF_TheKeep_HUB`) and matching **`Holo_TradingPost_C`** build hologram stages while suppressing the vanilla freighter silhouette (`SM_TradingPostMeshBF_01`).
- **Arcane Aether Crystal Terminal Button:** Replaced the HUB terminal's red milestone launch button and Tier 0 upgrade button with 3D-rendered glowing **Arcane Aether Crystal** UI graphics.

### Tier 6 — Grand Railways Visual Pass (Early Testing)
- Added custom meshes, PBR materials, and build/inventory icons for **Runed Rail Track**, **Runed Steam Locomotive**, **Guild Freight Carriage**, **Grand Railway Terminal**, **Solid & Fluid Freight Platforms**, **Stone & Catwalk Rail Platforms**, **Arcane Block & Path Semaphores**, and **Iron Buffer Stop** *(further railway polish planned for the next release)*.

### Technical
- Verified `0` non-zero `ThisAdjustment` hooks across all 68 Win64 Shipping hooks and maintained **strictly 5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`.
- All C++20 standalone progression/audio tests, UE5 packaging, content purity, and environment checks pass.

## [0.4.0] - 2026-12-02

### Tier 5 — The Alchemical Era
- **New Alchemical Machines, Logistics, Vehicles & Equipment:** Added **Ley-Line Extractor**, **Distillation Alembic**, **Alchemical Bottler**, **Aether Combustion Engine**, **Grand Glass Cistern**, **Mk.4 Runed Mithril-Inlaid Conveyors & Lifts**, **Heavy Steam-Wain**, **Tanker Coach**, **Fluid Coach Depot**, **Priority Cut-Off Lever**, **Geothermal Vent Tap**, **Aether-Wing Harness**, and **Arcane Arquebus** (with **Runic Shot**, **Seeker Shot**, **Blasting Iron Bolts**, **Cluster Nobelisk**, **Smokeless Powder**, and full Tier 5 fluids, resins, and flasks).
- **Tier 5 Progression:** Added Tier 5 Milestones, Scholar's Study (MAM) research and equipment unlocks, and Alchemical Alternate Recipes.

### Live Clear-Glass Volumetric Fluid Visuals
- **Shared Translucent Fluid & Glass Shaders:** Added `M_FF_ClearCisternGlass`, `M_FF_CisternLiquid`, and `M_FF_CisternGas` powering real-time animated liquid slosh, wave surface, and rising gas plumes inside the **Grand Glass Cistern**, **Stone Cistern**, and **Pipe Flow Sight Rings**.

### Tier 6 — Grand Railways Progression, High-Pressure Mithril Conduits & Phase 3 Spire
- **Aether Wind Spire (`AFFBuildableAetherWindSpire`):** Native Tier 6 wind turbine delivering 140–252 MW of altitude-scaled power with animated wooden sails and dynamic acoustic audio.
- **High-Pressure Mithril Pipelines:** Added **Mithril-Banded Pipe Mk.2** (600 m³/min) and **Arcane Pressure Pump Mk.2** (50 m head lift) with full spline material replacement, plus **Grand Drafting Hall Mk.2**.
- **Grand Railways Progression:** Added all Tier 6 railway recipes, milestones, and fantasy display names/descriptions (**Runed Rail Track**, **Runed Steam Locomotive**, **Guild Freight Carriage**, **Grand Railway Terminal**, **Solid & Fluid Freight Platforms**, **Stone & Catwalk Rail Platforms**, **Arcane Block & Path Semaphores**, and **Iron Buffer Stop**). Railway tracks, trains, stations, platforms, and signals temporarily use vanilla meshes/icons pending a full custom railway mesh overhaul.
- **Phase 3 Spire Payloads, Milestones, MAM & Shop:** Added **Arcane Computing Matrix**, **Clockwork Drive Engine**, **Celestial Gyroscope**, all 5 Tier 6 Milestones, 6 Tier 6 Scholar's Study unlocks (**Arcane Programmable Splitter & Lift**, **Astral Scrying Spire**, **Astral Ley-Line Augmenter**, **Master Alchemist's Satchel**, **Manual Rift Uploader**, **Daisy-Chain Conduit**), 8 additional Alternate Recipes (plus `Computer1` description fix), Quartermaster Stall additions, and new Tier 6 acoustic audio profiles.

### Visual Polish, Hardening & Bug Fixes
- **Vanilla-Parity Icon Sizing:** Normalized all 313 square icon pairs (626 PNGs and `.uasset` imports) to `0.89–0.92` frame fill (`violations=0`) so inventory, hotbar, and build-menu icons match vanilla Satisfactory readability above stack numbers.
- **Save-Load Crash Fix:** Deferred initial fluid cistern and flow-indicator synchronization past `Super::BeginPlay()` with guarded pipe connection reads.
- **Distillation Alembic Polish:** Fixed furnace grate Z-fighting, relocated all chimney and vent VFX sockets cleanly onto the chimney crowns (with runtime production, idling, and significance VFX hooks), and aligned the power wire connection to the SCS mesh-local attachment point.
- **Arcane Arquebus Magazine Fix:** Hooked `AFGWeapon::Equip` and `AFGWeapon::InitializeMagazineObject` so magazine sub-meshes never spawn duplicate weapon attachments and vanilla FICSIT rifle magazine clips are hidden cleanly on the Arcane Arquebus.

### Technical
- Maintained **strictly 5 `ShaderMapHash`es** across `PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, and `SF_VULKAN_SM6`.
- All C++20 standalone progression/audio tests, UE5 packaging, content purity, and environment checks pass.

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
