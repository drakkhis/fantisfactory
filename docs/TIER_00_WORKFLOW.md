# Tier 0 Workflow: Frontier Timber & The Woodcutter's Axe

**Theme:** Survival arrival, manual timber harvesting, stone campfires, and primitive wooden logistics.  
**Goal:** Establish the core early-game loop where raw wood is required to construct starter foundations, machines, and Mk.1 belts, supported by a fuel-free Tier 0 Axe.

---

### Step 0.1 — Resources
- [ ] **Timber Logs (`Desc_TimberLog`):** Update or wrap vanilla Wood descriptor with fantasy icon/lore; ensure harvesting trees and brush yields reliable log quantities.
- [ ] **Rough Stone (`Desc_RoughStone`):** Reskin/rename Limestone node and raw item as Rough Stone.
- [ ] **Bog Iron Ore (`Desc_BogIronOre`):** Reskin/rename Iron Ore node and raw item as Crude/Bog Iron Ore.
- [ ] **Wild Herbs & Brush (`Desc_WildBrush`):** Reskin Leaves for early hearth kindling.

### Step 0.2 — Items & Equipment
- [ ] **Woodcutter's Axe (`Equip_WoodAxe`):**
  - Clone `FGChainsaw` logic without fuel consumption (`mFuelResource = None`).
  - Swap mesh to a two-handed iron-headed woodcutter's axe with chop animations/SFX.
  - Tune AoE foliage-clearing radius (3.5m–4m) so clearing a single grove yields enough wood for early building.
  - Hide/remove the vanilla Chainsaw schematic from the game.
- [ ] **Timber Planks (`Desc_TimberPlanks`):** Hand-craftable and machine-craftable primary early building material (`1 Timber Log -> 4 Timber Planks`).
- [ ] **Cut Stone (`Desc_CutStone`):** Early foundation and hearth material (`3 Rough Stone -> 1 Cut Stone`).
- [ ] **Crude Wrought Iron (`Desc_WroughtIronIngot`):** Basic hand-smelted/bloomery iron ingot.
- [ ] **Iron Nails & Fittings (`Desc_IronFittings`):** Replaces Iron Rods/Screws for wooden joinery.
- [ ] **Architect's Staff (`Equip_BuildStaff`):** Reskin the vanilla Build Gun into a wooden/iron-capped drafting staff.

### Step 0.3 — Machines & Camp Structures
- [ ] **The Keep / Outpost Camp (HUB Replacement):** Reskin the vanilla HUB into a timber-and-stone timber-framed lodge with a central signal brazier instead of a space pod.
- [ ] **Stone Workbench (Craft Bench):** Timber table with anvil and woodworking vise.
- [ ] **Hearth Burner (Biomass Burner):** Stone-lined firepit/brazier that burns Timber Logs, Wild Brush, and Kindling to generate early kinetic/spark power.
- [ ] **Primitive Hand-Crank / Pit Miner (Portable Miner):** Wooden tripod frame with an iron auger.

### Step 0.4 — Belts & Logistics
- [ ] **Mk.1 Wooden Roller Belt (`Build_ConveyorBeltMk1`):**
  - Custom spline mesh featuring rough-hewn timber side rails and rotating wooden dowel rollers.
  - Build cost: `2 Timber Planks` per segment.
- [ ] **Timber Power Post (`Build_PowerPoleMk1`):** Wooden post with an iron lantern/insulator ring (`2 Timber Planks + 1 Iron Fitting`).
- [ ] **Hemp/Copper Power Line:** Braided copper-core line connecting posts.
- [ ] **Timber Foundations & Walls:** Basic wooden plank floors and palisade walls (`Timber Planks + Cut Stone`).

### Step 0.5 — Recipes & Milestones (HUB Upgrades 1–6)
- [ ] **HUB Upgrade 1:** Unlocks Woodcutter's Axe, Timber Planks, Cut Stone, and Workbench.
- [ ] **HUB Upgrade 2:** Unlocks Hearth Burner, Timber Power Posts, and Bog Iron smelting.
- [ ] **HUB Upgrade 3:** Unlocks Iron Fittings and Timber Storage Chest (Storage Container reskin).
- [ ] **HUB Upgrade 4:** Unlocks Mk.1 Wooden Roller Belts and Timber Foundations.
- [ ] **HUB Upgrade 5:** Unlocks Pit Miner and Hearth Burner automation ports.
- [ ] **HUB Upgrade 6:** Unlocks Tier 1 progression and sets up the Spire of Ascension foundation.