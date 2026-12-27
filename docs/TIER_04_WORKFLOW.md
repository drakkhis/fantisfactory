# Tier 4 Workflow: High Clockwork & Conjured Timber

**Theme:** Precision clockwork engineering, brass & Sun-Gold gearworks, automated timber alchemy, and kinetic Spire elevation.  
**Goal:** Pull the **Clockwork Grand Assembler** and **Clockwork Cogitator** forward into Tier 4 alongside **Conjured Timber** (`URecipe_FF_ConjuredTimber`) in the **Cobble & Gear Mason**, unlock Mk.3 Clockwork Track Belts, Deep-Core Drills, Aether Grid storage/towers, Aether-Vane Pneumatic Tubes, and upgrade **The Spire of Ascension** with live rotating & levitating sub-meshes across Phase 2 and Phase 3.

---

### Step 4.1 — Resources
- [x] **Brimstone Ore (`Desc_Sulfur_C`):** Crystalline sulfur clusters mined for alchemical reactions and Blasting Powder (`SM_FF_BrimstoneOre`, `T_Icon_BrimstoneOre`, MAM `Research_Sulfur_0_C`).
- [x] **Sun-Gold Ore (`Desc_OreGold_C`):** Luminous gold-veined quartz ore conductive enough for arcane wiring and clockwork cogitators (`SM_FF_SunGoldOre`, `T_Icon_SunGoldOre`, MAM `Research_Caterium_0_C`).

### Step 4.2 — Items
- [x] **Sun-Gold Ingot (`Desc_GoldIngot_C`) & Sun-Gold Wire (`Desc_HighSpeedWire_C`):** Refined radiant Sun-Gold bullion and fine conductive filament (`SM_FF_SunGoldIngot`, `SM_FF_SunGoldWire`).
- [x] **Conjured Timber (`URecipe_FF_ConjuredTimber` -> `Desc_Wood_C`):** Automated 2-input recipe in **Cobble & Gear Mason** (`Build_AssemblerMk1_C`): `2 Dressed Stone (Desc_Cement_C) + 1 Sun-Gold Wire (Desc_HighSpeedWire_C)` -> `4 Timber Logs (Desc_Wood_C)` every `4.0s` (`60 Timber Logs/min`), eliminating manual logging for Tier 4+ progression.
- [x] **Blasting Powder (`Desc_Gunpowder_C`):** Alchemical charge from Brimstone Ore + Anthracite Coal (`SM_FF_BlastingPowder`, `T_Icon_BlastingPowder`).
- [x] **Mortared Steel Beam (`Desc_SteelPlateReinforced_C`):** Crucible steel girder encased in kiln-cured dressed stone (`SM_FF_MortaredSteelBeam`, `T_Icon_MortaredSteelBeam`).
- [x] **Mainspring Drum (`Desc_Stator_C`) & Clockwork Escapement (`Desc_Motor_C`):** Copper-wound mainspring barrel and synchronized brass spur-gear escapement (`SM_FF_MainspringDrum`, `SM_FF_ClockworkEscapement`).
- [x] **Clockwork Cogitator (`Desc_CircuitBoard_C`):** Pulled forward from Tier 5 into Tier 4 (`Schematic_4-1_C`) and re-recipied to `6 Sun-Gold Wire + 2 Boiler Plates (UDesc_FF_BoilerPlate)` in `8.0s` (`7.5/min`) (`SM_FF_ClockworkCogitator`, `T_Icon_ClockworkCogitator`).
- [x] **Astral Astrolabe (`Desc_SpaceElevatorPart_3_C`) & Guild Trussing (`Desc_ModularFrameHeavy_C`):** Spire elevation payload (`SM_FF_AstralAstrolabe`, `T_Icon_AstralAstrolabe`) and quadruple-braced trussing (`SM_FF_GuildTrussing`, `T_Icon_GuildTrussing`).

### Step 4.3 — Machines & Live Animated Assemblies
- [x] **Clockwork Grand Assembler (`Build_ManufacturerMk1_C`):** Pulled forward from Tier 6 into Tier 4 (`Schematic_4-1_C`), re-priced without Tier 5 Plastic (`10 Escapements + 20 Dressed Stone Frames + 12 Cogitators + 50 Conduit Braids`), four-input mahogany-and-brass automaton hall (`SM_FF_ClockworkGrandAssembler`) with live production-driven overhead cam shaft (`SM_FF_ClockworkGrandAssembler_Cams` animated via `FTSTicker`).
- [x] **Deep-Core Drill Mk.2 (`Build_MinerMk2_C`):** Reinforced derrick extractor (`SM_FF_DeepCoreDrill`) with live spinning/thrusting drill bit (`SM_FF_DeepCoreDrill_Bit` when `IsProducing()`).
- [x] **Grand Storage Vault (`Build_StorageContainerMk2_C`):** Double-deck mahogany & brass strongbox (`SM_FF_GrandStorageVault`) with matte-black `M_FF_PortVoid` recesses in all 4 ports.
- [x] **Aether Capacitor (`Build_PowerStorageMk1_C`):** Arcane energy buffer (`SM_FF_AetherCapacitor`) with continuous orbiting levitation rotor (`SM_FF_AetherCapacitor_Rotor`, accelerating when `BS_PowerIn` / `BS_PowerOut` / stored charge > 1%).
- [x] **High-Tension Power Tower (`Build_PowerTower_C`), Watch-Platform (`Build_PowerTowerPlatform_C`) & Guild Drafting Pavilion (`Build_BlueprintDesigner_C`):** Ashlar stone & wrought-iron pylons (`SM_FF_PowerTower`, `SM_FF_PowerTower_Platform`) and basalt Drafting Lectern (`SM_FF_DraftingLectern`).
- [x] **The Spire of Ascension — Phase 2 Halo & Phase 3 Animated Citadel (`Build_SpaceElevator_C`):**
  - **Phase 2 (`ComputeSpireVisualPhase == 2`, `mLastTierOfPhase >= 4`):** `SM_FF_SpireOfAscension_Phase2` + live rotating `SM_FF_SpireP2_AstrolabeRing` (`FF_SpireAnim_P2Halo`).
  - **Phase 3 (`ComputeSpireVisualPhase == 3`, `mLastTierOfPhase >= 6`):** Seamless live upgrade to `SM_FF_SpireOfAscension_Phase3` + 4 live animated components (`SM_FF_SpireP3_FloatingButtresses`, `SM_FF_SpireP3_AstrolabeOuter`, `SM_FF_SpireP3_AstrolabeInner`, `SM_FF_SpireP3_ArcaneBeacons`).

### Step 4.4 — Belts, Power & Pneumatic Logistics
- [x] **Mk.3 Clockwork Track Belt (`Build_ConveyorBeltMk3_C`, `270/min`):** Articulated scrolling track ribbon inlaid with glowing cyan chevrons (`SM_FF_ClockworkTrackBelt_Mk3`, 4 LODs, `MI_FF_ClockworkTrackBelt_Mk3` parented to vanilla `MI_ConveyorBelt_Mk3_01` — 0 extra `ShaderMapHash`es).
- [x] **Mk.3 Clockwork Chain Lift (`Build_ConveyorLiftMk3_C`):** All 6 modular lift meshes (`SM_FF_ClockworkLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf}`) with `M_FF_PortVoid` hoods.
- [x] **Brass Lightning Pylon Mk.3 (`Build_PowerPoleMk3_C`):** Sun-Gold Tesla-coil spire (`SM_FF_BrassLightningPylon_Mk3`), re-priced without Tier 5 parts (`2 Cogitators + 2 Brass Tubing + 10 Sun-Gold Wire`).
- [x] **Aether-Vane Pneumatic Tubes (`Build_PipeHyper_C`, `Start`, `Support`, `HyperPoleStackable`, `PipeSupportStackable`, `Junction`, `TJunction`):** Ribbed crystal-glass & brass spline (`SM_FF_PneumaticTube_Mk1`, 3 LODs, `MI_FF_PneumaticTube_Glass` + `MI_FF_PneumaticTube_Ribs` parented to vanilla `MI_HyperTube_Glass` / `MI_HyperTube`), open flared `SM_FF_PneumaticTube_Intake` (`VFX_Socket_01`), poles `01..04` + `SupportHead`, stackable tube & copper pipe gantries, 3-way junction, and T-branch manifold.

### Step 4.5 — Recipes, Milestones, Verification & Build
- [x] **Milestones & MAM Overhaul (`FantisProgressionContent.cpp`):** Renamed, re-described, re-iconed, and re-balanced `Schematic_4-1_C` (*High Clockwork & Grand Assembly* + `URecipe_FF_ConjuredTimber` + `Recipe_ManufacturerMk1_C` + `Recipe_CircuitBoard_C`), `Schematic_4-3_C` (*Aether Grid & High-Tension Towers*), `Schematic_4-4_C` (*Aether-Vane Pneumatic Tubes*), `Schematic_4-5_C` (*Guild Drafting Pavilion*), `Schematic_5-3_C` (*Clockwork Logistics Mk.3*), plus `Research_Caterium_0/1/2/6_2` and `Research_Sulfur_0/1/2`, with save-load recipe reconciliation in `ReconcileLoadedSaveRecipes`.
- [x] **Verification & Shader Gate (Satisfactory `1.2+`):** Passed `./tools/run_tests.sh`, `./tools/build_editor.sh`, `./tools/package_release.sh` (Windows, WindowsServer, LinuxServer), confirmed **strictly `2` unique `ShaderMapHash`es** across all 4 cooked shader libraries (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`), deployed locally via `./tools/deploy_local.sh`, and passed `./tools/check_env.sh` (`1187` pure `.uasset`/`.umap` files).
