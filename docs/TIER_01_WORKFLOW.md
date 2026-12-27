# Tier 1 Workflow: Wrought Iron & Early Automation

**Theme:** Transitioning from hand-crafting to automated waterwheel/hearth-driven sawmills, bloomeries, and vertical wooden logistics.  
**Goal:** Complete the vertical slice (Tiers 0–1) so players can automate Timber Planks, Wrought Iron, and Copper Wire.

---

### Step 1.1 — Resources
- [x] **Native Copper Ore (`Desc_CopperOre`):** Reskin vanilla Copper Ore nodes with oxidized green/orange mineral veins.
- [ ] **Clay & River Silt (`Desc_RiverClay`):** Secondary gatherable/node resource for bloomery linings and pottery molds.

### Step 1.2 — Items
- [x] **Wrought Iron Plate (`Desc_WroughtIronPlate`):** Hammered iron plates for early machinery (`3 Wrought Iron Ingots -> 2 Plates`).
- [x] **Copper Ingot (`Desc_CopperIngot`):** Smelted from Native Copper Ore.
- [x] **Drawn Copper Wire (`Desc_CopperWire`):** Spools of hand/machine-drawn copper wire.
- [x] **Braided Copper Cable (`Desc_CopperCable`):** Twisted wire bundles for power lines and runes.
- [ ] **Mortar & Brick (`Desc_FireBrick`):** Crafted from Cut Stone + Clay for furnace construction.

### Step 1.3 — Machines
- [x] **The Spire of Ascension — Phase 1 (Space Elevator):**
  - Stone foundation ring with wooden scaffolding, pulley cranes, and a central arcane summoning brazier.
  - Submitting Phase 1 payloads triggers an upward sky-beam animation.
- [x] **Stone Bloomery (Smelter):** Brick-and-stone chimney furnace with glowing coals and dark smoke VFX. Build cost requires `Fire Brick + Timber Planks + Wrought Iron Plates`.
- [x] **Guild Shaping Mill (Constructor):** Timber-and-iron mechanical workshop with an overhead cam-driven drop-hammer press, forged anvil bolster, geared drive train, and belt-driven flywheel. Build cost requires `Timber Planks + Wrought Iron Plates + Iron Fittings`.
- [x] **Timber-Frame Auger (Miner Mk.1):** Heavy wooden derrick with an iron drill head.
- [x] **Timber Windmill (`AFFBuildableWindmill`):** Fuel-free medieval post-and-smock timber windmill (`14–28 MW` scaled by world altitude, wind-shadow spacing, and gentle breeze gusts) with spinning woven-linen sails and an interactive `[E]` wooden brake.

### Step 1.4 — Belts & Logistics
- [x] **Mk.1 Wooden Bucket Lift (`Build_ConveyorLiftMk1`):** Vertical wooden shaft with chain-driven wooden scoops/platforms (`Timber Planks + Iron Fittings`).
- [x] **Timber Splitter & Merger:** Wooden junction boxes with iron directional chutes (`Timber Planks + Wrought Iron Plates`).
- [x] **Wooden Lookout Tower:** Timber watchtower with ladder.

### Step 1.5 — Recipes & Milestones
- [x] **Milestone 1.1 — Base Building:** Unlocks Timber Foundations, Ramps, Palisade Walls, and Lookout Tower (costs `Timber Planks + Cut Stone`).
- [x] **Milestone 1.2 — Logistics:** Unlocks Timber Splitters, Mergers, and Mk.1 Wooden Bucket Lifts (costs `Timber Planks + Wrought Iron Plates + Iron Fittings`).
- [x] **Milestone 1.3 — Field Research & Alchemy Bench (MAM):** Unlocks the **Scholar's Study / Alchemist's Desk** (MAM replacement) for researching flora, crystals, and ore samples.
- [x] **Milestone 1.4 — Windcraft & Timber Mills (`USchematic_FF_WindPower`):** Unlocks the Timber Windmill (`Timber Planks + Wrought Iron Plates + Iron Fittings + Conduit Braid + Cut Stone`).