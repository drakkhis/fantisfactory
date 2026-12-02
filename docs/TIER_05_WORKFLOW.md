# Tier 5 Workflow: The Alchemical Era

**Theme:** Bubbling glass alembics, distilled volatile spirits, enchanted resins, and alchemical combustion engines.  
**Goal:** Transition from pure mechanical steampunk into liquid alchemy (replacing Crude Oil, Heavy Oil Residue, Plastic, and Rubber with magical equivalents).

---

### Step 5.1 — Resources
- [x] **Crude Aether (`Desc_LiquidOil_C`):** Dark iridescent mineral-oil aether extracted from underground ley-line wells (`SM_FF_CrudeAether`, `T_Icon_CrudeAether`).
- [x] **Raw Quartz (`Desc_RawQuartz_C`) & Silica (`Desc_Silica_C`):** Clear quartz clusters & fine Silica ground for alchemical crystal work (overhauled in Scholar's Study MAM Wave 2).

### Step 5.2 — Items, Fluids, Flasks & MAM Companion Parts
- [x] **Tempered Alchemical Glass (`Desc_Plastic_C`):** High-tensile brass-banded arcane crystal glass (`SM_FF_TemperedAlchemicalGlass`, `T_Icon_TemperedAlchemicalGlass`).
- [x] **Elastic Resin (`Desc_Rubber_C`) & Alchemical Amber Resin (`Desc_PolymerResin_C`):** Supple vulcanized seals & gaskets (`SM_FF_ElasticResin`) and Amber Resin distillation sediment (`SM_FF_AlchemicalAmberResin`).
- [x] **Distilled Aether Spirits (`Desc_LiquidFuel_C`), Verdant Spirits (`Desc_LiquidBiofuel_C`) & Turbofuel Spirits (`Desc_LiquidTurboFuel_C`):** Volatile liquid fuels refined for Aether Combustion Engines, vehicles, and Aether-Wing Harnesses (`SM_FF_*`, `T_Icon_*`).
- [x] **Philosophical Mercury (`Desc_HeavyOilResidue_C`) & Alchemical Cinder (`Desc_PetroleumCoke_C`):** Lustrous violet-silver distillate and calcined porous carbon clinker burnable inside Firetube Steam Boilers via `URecipe_FF_Steam_Cinder`.
- [x] **Empty Alchemical Flask (`Desc_FluidCanister_C`) & 6 Bottled Fluids:** Borosilicate flask plus `Bottled Crude Aether`, `Bottled Philosophical Mercury`, `Bottled Aether Spirits`, `Bottled Verdant Spirits`, `Bottled Turbofuel Spirits`, and `Bottled Spring Water`.
- [x] **Tier 5 MAM Companion Parts & Munitions (`Wave 5D`):** `Swift-Weave Conduit` (`Desc_HighSpeedConnector_C`), `Smokeless Powder` (`Desc_GunpowderMK2_C`), `Runic Shot` (`Desc_CartridgeStandard_C`), `Seeker Shot` (`Desc_CartridgeSmartProjectile_C`), `Blasting Iron Bolt` (`Desc_Rebar_Explosive_C`), `Cluster Nobelisk` (`Desc_NobeliskCluster_C`), `Aether-Wing Harness` (`BP_EquipmentDescriptorJetPack_C`), and `Arcane Arquebus` (`BP_EquipmentDescriptorRifle_C`).
- [ ] **Arcane Computing Matrix (`Desc_Computer_C`):** Unlocked in `Schematic_5-2_C` (Tier 6 in Satisfactory `1.2+`; deferred to Tier 6 workflow).

### Step 5.3 — Machines & Vehicles
- [x] **Distillation Alembic (`Build_OilRefinery_C`):** Towering wrought-iron, copper, and blown-glass distillation column (`SM_FF_DistillationAlembic`, `8,420` tris) with matte-black `M_FF_PortVoid` belt hood & pipe flanges, hidden VAT VFX proxy (`SM_FF_T5_HiddenVfxProxy`), and stone foundation legs.
- [x] **Ley-Line Extractor (`Build_OilPump_C`):** Timber-and-brass ley-line drilling derrick (`SM_FF_LeyLineExtractor`, `9,260` tris) with pipe flange void disc.
- [x] **Aether Combustion Engine (`Build_GeneratorFuel_C`):** Heavy brass-and-glass arcane turbine (`SM_FF_AetherCombustionEngine`, `6,128` tris) generating `250 MW` (`kTier5FuelGeneratorOutputMW`).
- [x] **Alchemical Bottler (`Build_Packager_C`):** Automated flask filling, corking, and decanting station (`SM_FF_AlchemicalBottler`, `7,712` tris) with hidden vanilla skeletal mesh and `M_FF_PortVoid` input/output belts & pipes.
- [x] **Heavy Steam-Wain (`BP_Truck_C`), Tanker Coach (`BP_FluidTruck_C`) & Fluid Coach Depot (`Build_FluidTruckStation_C`):** Six-wheeled overland cargo & cistern wagons (`SM_FF_HeavySteamWain_{Body,Wheel,Proxy}`, `SM_FF_TankerCoach_{Body,Proxy}` with `SOCKET_HoseAttachLocation`) and stone-and-copper tanker depot (`SM_FF_FluidCoachDepot`).
- [x] **Tier 5 MAM Companion Buildables:** `Priority Cut-Off Lever` (`Build_PriorityPowerSwitch_C` with `SM_FF_PriorityCutOffDial`) and `Geothermal Vent Tap` (`Build_GeneratorGeoThermal_C` / `SM_FF_GeothermalVentTap`).

### Step 5.4 — Belts & Logistics
- [x] **Mk.4 Runed Mithril-Inlaid Belt (`Build_ConveyorBeltMk4_C`, `480/min`) & Runed Mithril Lift Mk.4 (`Build_ConveyorLiftMk4_C`):** Custom procedural indigo-slate & mithril textures (`T_FF_RunedBeltMk4_{BC,N,MREO}`), `MI_FF_RunedBelt_Mk4` (parented to vanilla `MI_ConveyorBelt_Mk3_01`, `0` extra `ShaderMapHash`es), `SM_FF_RunedBelt_Mk4` (4 LODs), and 6-piece lift (`SM_FF_RunedLift_{Bottom,Top,Mid,HalfMid,Bellow,Shelf}`).
- [x] **Grand Glass Cistern (`Build_IndustrialTank_C`):** Monumental `2,400 m3` domed borosilicate and brass reservoir (`SM_FF_GrandGlassCistern`, `5,088` tris).
- [ ] **Alchemical Pipe Mk.2 & Pipeline Pump Mk.2 (`Build_PipeMk2_C`, `Build_PipelinePumpMk2_C`):** Unlocked in `Schematic_6-5_C` (Tier 6 in Satisfactory `1.2+`; Brass Pressure Valve already unlocked in Tier 3, and Pipe Mk.2 / Pump Mk.2 deferred to Tier 6 workflow).

### Step 5.5 — Recipes, Milestones, Alternates, Shop, Build & Shader Verification
- [x] **Tier 5 Milestones & Steam Boiler Progression (`FantisProgressionContent.cpp`):** Overhauled `Schematic_5-1_C`, `5-1-1_C`, `5-4_C`, `5-4-1_C`, `5-5_C`, `5-5-1_C`, `6-1_C`, and `6-2_C` (preserving vanilla costs), wired `URecipe_FF_Steam_Cinder` (`150 MW` parity in Boiler) and `URecipe_FF_Steam_CompactedCoal`, all 43 standard/bottling/Residual recipes, 11 Tier 5 MAM nodes, 29 Tier 5 Alternate schematics/recipes, 14 AWESOME Shop part packs, and loaded-save reconciliation.
- [x] **Verification & Shader Gate (`123` Tier 5 `.uasset`s, `1827` total pure `.uasset`/`.umap`s):** Passed `./tools/build_editor.sh`, `./tools/run_tests.sh`, `./tools/package_release.sh` (Windows, WindowsServer, LinuxServer), confirmed **strictly `2` unique `ShaderMapHash`es** across all 4 cooked shader libraries (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`), deployed locally via `./tools/deploy_local.sh`, and passed `./tools/check_env.sh`.