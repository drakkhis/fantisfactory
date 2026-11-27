# Tier 3 Workflow: Early Steampunk & Brass Alloys

**Theme:** The Industrial Steampunk transition—copper and zinc/coal smelting into gleaming brass, pressurized boilers, steam turbines, and fluid piping.  
**Goal:** Introduce fluid mechanics (Water & Steam) and replace manual biomass/charcoal tending with automated Steam Power.

---

### Step 3.1 — Resources
- [ ] **Pure Spring Water (`Desc_Water`):** Fluid resource pumped from lakes/rivers.
- [ ] **High-Pressure Steam (`Desc_FF_Steam`, `RF_GAS`):** Pressurized steam gas produced by Firetube Boilers, flowing cleanly through Tarnished Copper Pipes and buffering in Stone Cisterns (zero byproducts in base FantisFactory; optional steam condensers/ash reserved for *FantisFactory Extended*).
- [ ] **Deep Anthracite Coal (`Desc_CoalOre`):** Full automation via Mk.1/Mk.2 Augers.
- [ ] **Zinc / Calamine Ore (or Copper+Coal Alloying):** Alloy base for smelting Brass.

### Step 3.2 — Items
- [ ] **Brass Ingot (`Desc_BrassIngot`):** Smelted from Copper Ore + Coal/Zinc in a Foundry.
- [ ] **Riveted Boiler Plate (`Desc_BoilerPlate`):** Heavy curved brass/iron plating (`Brass Ingots + Wrought Iron Plates`).
- [ ] **Copper & Brass Tubing (`Desc_CopperPipeItem`):** Component used to construct fluid pipes.
- [ ] **Crucible Steel Ingot (`Desc_SteelIngot`):** High-carbon iron smelted with Charcoal or Coal.
- [ ] **Steel Girder (`Desc_SteelBeam`):** Heavy structural beam for industrial steampunk frames.

### Step 3.3 — Machines
- [ ] **Brass & Crucible Foundry (Foundry):** Twin-chute brick-and-brass furnace with bellows animations and glowing molten metal taps.
- [ ] **Water Wheel / Archimedean Pump (Water Extractor):** Rotating wooden-and-brass paddlewheel anchored in water that pumps water into pipes.
- [ ] **Firetube Steam Boiler (`AFFBuildableSteamBoiler`):** Pressurized brick-and-brass boiler burning Anthracite Coal, Kiln Charcoal, or Pressed Kindling with Spring Water to produce High-Pressure Steam gas (low/zero starter draw so a Windmill or Hearth Burner can cold-start the boiler house).
- [ ] **Brass Steam Turbine (`AFFBuildableSteamTurbine`):** Fluid-fed steampunk turbine consuming High-Pressure Steam from copper pipes to generate `150 MW` with a spinning brass flywheel and venting white steam plumes (zero byproducts).
- [ ] **Masonry Windmill (Tier 3 Wind Upgrade):** Tall dressed-stone smock windmill generating `45–75 MW` at high altitude.
- [x] **The Spire of Ascension — Phase 2 Visuals:** Copper lightning rods, rotating brass astrolabe rings, and glowing blue mana conduits running up the stone tower *(Completed & hooked in Tier 2 via `SM_FF_SpireOfAscension_Phase2` + `RefreshSpirePhaseVisuals`)*.

### Step 3.4 — Belts & Logistics
- [ ] **Tarnished Copper Fluid Pipe (`Build_PipeMk1`):** Copper pipes with bolted brass flanges and sight-glass gauges showing fluid flow.
- [ ] **Brass Pipe Junction & Valve:** Cast-brass 4-way cross junctions and hand-wheel pressure valves.
- [ ] **Clockwork Pump (`Build_PipelinePump`):** Piston-driven brass booster pump for head lift.
- [ ] **Stone Cistern (Fluid Buffer):** Iron-hooped wooden/stone water tower tank.

### Step 3.5 — Recipes & Milestones
- [ ] **Milestone 3.1 — Steam Power:** Unlocks Archimedean Pump, Firetube Steam Boiler, Brass Steam Turbine, Masonry Windmill, and Tarnished Copper Fluid Pipes.
- [ ] **Milestone 3.2 — Brass & Crucible Metallurgy:** Unlocks Brass & Crucible Foundry, Brass Ingots, and Crucible Steel.
- [ ] **Milestone 3.3 — Heavy Framing:** Unlocks Boiler Plates, Steel Girders, and Stone Cisterns.