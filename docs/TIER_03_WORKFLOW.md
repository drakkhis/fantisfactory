# Tier 3 Workflow: Early Steampunk & Brass Alloys

**Theme:** The Industrial Steampunk transition—copper and zinc/coal smelting into gleaming brass, pressurized boilers, steam turbines, and fluid piping.  
**Goal:** Introduce fluid mechanics (Water & Steam) and replace manual biomass/charcoal tending with automated Steam Power.

---

### Step 3.1 — Resources
- [x] **Pure Spring Water (`Desc_Water`):** Fluid resource pumped from lakes/rivers by the Water Wheel / Archimedean Pump (`SM_FF_WaterWheelPump`, `T_Icon_SpringWater`).
- [x] **High-Pressure Steam (`UDesc_FF_Steam`, `RF_GAS`, `0.10 MJ/L`):** Pressurized steam gas produced by Firetube Boilers (`AFFBuildableSteamBoiler`), flowing cleanly through Tarnished Copper Pipes and buffering in Stone Cisterns (zero byproducts in base FantisFactory; optional steam condensers/ash reserved for *FantisFactory Extended*).
- [x] **Deep Anthracite Coal (`Desc_Coal`):** Full automation via Mk.1/Mk.2 Augers and primary fuel for Firetube Boilers & Brass Foundries.
- [x] **Brass Alloying (Copper Ore + Anthracite Coal):** Copper Ore alloyed with Anthracite Coal inside the Brass & Crucible Foundry (`Build_FoundryMk1_C`).

### Step 3.2 — Items
- [x] **Brass Ingot (`UDesc_FF_BrassIngot`):** Smelted from Copper Ore + Anthracite Coal in the Brass & Crucible Foundry (`SM_FF_BrassIngot`, `T_Icon_BrassIngot`).
- [x] **Riveted Boiler Plate (`UDesc_FF_BoilerPlate`):** Heavy riveted brass/iron plating (`SM_FF_BoilerPlate`, `T_Icon_BoilerPlate`).
- [x] **Brass Tubing (`Desc_SteelPipe`):** Precision copper-and-brass pressure tubing used to construct Tarnished Copper Pipes, fittings, and turbines (`SM_FF_BrassTubing`, `T_Icon_BrassTubing`).
- [x] **Crucible Steel Ingot (`Desc_SteelIngot`):** High-carbon iron smelted with Coal or Charcoal (`SM_FF_CrucibleSteelIngot`, `T_Icon_CrucibleSteelIngot`).
- [x] **Steel Girder (`Desc_SteelPlate`):** Heavy structural beam for industrial steampunk frames (`SM_FF_SteelGirder`, `T_Icon_SteelGirder`).

### Step 3.3 — Machines
- [x] **Brass & Crucible Foundry (`Build_FoundryMk1_C`):** Twin-chute brick-and-brass furnace with glowing molten metal taps (`SM_FF_BrassFoundry`, `3,444` tris, `foot_01..06`).
- [x] **Water Wheel / Archimedean Pump (`Build_WaterPump_C`):** Wooden-and-brass paddlewheel pump extracting Pure Spring Water (`SM_FF_WaterWheelPump`, `3,912` tris).
- [x] **Firetube Steam Boiler (`AFFBuildableSteamBoiler`):** Self-fired pressurized brick-and-brass boiler (`0 MW` external power via `Factory_HasPower() == true` for dead-start recovery) combining `30` Anthracite Coal/min (or Kiln Charcoal / Pressed Kindling / Timber Logs) + `90 m^3/min` Water -> `90 m^3/min` `UDesc_FF_Steam` (zero byproducts; `SM_FF_SteamBoiler`, `6,184` tris, `foot_01..04`).
- [x] **Brass Steam Turbine (`AFFBuildableSteamTurbine`):** `AFGBuildableGeneratorFuel` (`mUsesFluidsAsFuel = true`) consuming `90 m^3/min` `UDesc_FF_Steam` to produce `150 MW` cleanly with a spinning brass flywheel (`SM_FF_SteamTurbine_Body` `8,480` tris + `SM_FF_SteamTurbine_Flywheel` `928` tris = `9,408` tris, `foot_01..04`, zero byproducts).
- [x] **Masonry Windmill (`AFFBuildableMasonryWindmill` : `AFFBuildableWindmill`):** Dressed-stone and oak smock windmill generating `44 MW` sea-level base / `60 MW` nominal / up to `~88.7 MW` peak with `3600 cm` (`36 m`) airspace spacing radius (`SM_FF_MasonryWindmill_Tower` `4,224` tris + `SM_FF_MasonryWindmill_Sails` `1,168` tris = `5,392` tris, `foot_01..04`).
- [x] **The Spire of Ascension — Phase 2 Visuals:** Copper lightning rods, rotating brass astrolabe rings, and glowing blue mana conduits running up the stone tower *(Completed & hooked in Tier 2 via `SM_FF_SpireOfAscension_Phase2` + `RefreshSpirePhaseVisuals`)*.

### Step 3.4 — Belts & Logistics
- [x] **Tarnished Copper Fluid Pipe (`Build_Pipeline_C`, `Build_Pipeline_NoIndicator_C`, `Build_PipelineSupport_C`):** Patinated copper pipe spline (`SM_FF_CopperPipe_Mk1`, `576` tris) shaded via `MI_FF_CopperPipe_Mk1` (`T_FF_CopperPipe_BC/N/MREO` `2048x2048` parented to vanilla `/Game/FactoryGame/Buildable/Factory/Pipeline/Material/MI_PipelineBase`, 0 extra mod `ShaderMapHash`es), plus modular support poles `01..04` (`416–704` tris) and `SM_FF_CopperPipeSupport_Head` (`772` tris).
- [x] **Brass Pipe Junction & Valve (`Build_PipelineJunction_Cross_C`, `Build_PipelineJunction_T_C`, `Build_Valve_C`):** Cast-brass cross/tee junctions (`SM_FF_BrassJunction_Cross`, `SM_FF_BrassJunction_T`) and relocated hand-wheel Valve (`Recipe_Valve_C` moved from `Schematic_5-1_C` into `Schematic_3-1_C` using `4` Copper Sheets + `2` Iron Gears, `SM_FF_BrassValve`).
- [x] **Clockwork Pump (`Build_PipelinePump_C`):** Piston-driven brass booster pump for head lift (`SM_FF_ClockworkPump`, `1,448` tris).
- [x] **Stone Cistern (`Build_PipeStorageTank_C`):** Dressed-stone and brass-hooped fluid buffer tank with proud sight-glass and capital `Foot_01..04` sockets (`SM_FF_StoneCistern`, `2,972` tris).
- [x] **Coach Depot (`Build_TruckStation_C`):** Dressed-stone, castle-brick, and timber overland freight station with Truck-safe cantilevered overhead gantry crane (`>= 7.50 m` clearance for Heavy Trucks), `5` rear conveyor chutes, stacked dock cargo, donkey boiler, and `foot_01..06` stone piers (`SM_FF_CoachDepot`, `10,180` tris, `T_Icon_CoachDepot`).
- [x] **Steam Coach (`BP_Tractor_C` / `BP_Tractor_Proxy_C`):** Renamed from `Steam Dray`; riveted copper boiler, enclosed oak-and-leather stagecoach cabin with mullioned side windows, rear-right standing engineer footplate aligned to `driverSocket` with brass helm wheel & throttle, rear-left workbench trunk + exhaust flue stack, and 4 widened iron-cleated oak wheels attached cleanly to `SK_Tractor` `BodyJoint` + `wheel_*` bones (`SM_FF_SteamCoach_Body` `4,492` tris, `SM_FF_SteamCoach_Wheel` `652` tris, `SM_FF_SteamCoach_Proxy` `7,100` tris, `T_Icon_SteamCoach`).

### Step 3.5 — Recipes & Milestones
- [x] **Milestone 3.1 (`Schematic_3-1_C`) — Steam Power:** Unlocks Water Wheel Pump, Firetube Steam Boiler (`UDesc_FF_Steam` steam-generation recipes), Brass Steam Turbine, Masonry Windmill, Tarnished Copper Fluid Pipes, Pipe Supports, Junctions, Clockwork Pump, and relocated Valve (`Recipe_Valve_C`).
- [x] **Milestone 3.2 (`Schematic_3-3_C` renamed to *Steam Coaches & Coach Depots*):** Unlocks motorized **Steam Coach** (`Desc_Tractor`) and overland **Coach Depot** (`Build_TruckStation`, `T_Icon_CoachDepot` milestone icon).
- [x] **Milestone 3.3 (`Schematic_3-4_C`) — Brass & Crucible Steel Forging:** Unlocks Brass & Crucible Foundry, Brass Ingot, Boiler Plate, Brass Tubing, Crucible Steel Ingot, and Steel Girders.