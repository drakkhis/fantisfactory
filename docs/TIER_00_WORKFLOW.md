# Tier 0 Workflow: Frontier Timber & The Woodcutter's Axe

**Theme:** Survival arrival, manual timber harvesting, stone campfires, and primitive wooden logistics.  
**Goal:** Establish the core early-game loop where raw wood is required to construct starter foundations, machines, and Mk.1 belts, supported by a fuel-free Tier 0 Axe.

---

### Step 0.1 — Resources
- [x] **Timber Logs (`Desc_TimberLog`):** Update or wrap vanilla Wood descriptor with fantasy icon/lore; ensure harvesting trees and brush yields reliable log quantities.
- [x] **Rough Stone (`Desc_RoughStone`):** Reskin/rename Limestone node and raw item as Rough Stone.
- [x] **Bog Iron (`Desc_OreIron`):** Reskin/rename Iron Ore node and raw item as Bog Iron.
- [x] **Malachite (`Desc_OreCopper`):** Reskin/rename Copper Ore node and raw item as Malachite.
- [x] **Wild Herbs & Brush (`Desc_WildBrush`):** Reskin Leaves for early hearth kindling.

### Step 0.2 — Items & Equipment
- [x] **Woodcutter's Axe (`Equip_WoodAxe`):**
  - Clone `FGChainsaw` logic without fuel consumption (`mFuelResource = None`).
  - Swap mesh to a two-handed iron-headed woodcutter's axe with chop animations/SFX.
  - Tune AoE foliage-clearing radius (3.5m–4m) so clearing a single grove yields enough wood for early building.
  - Hide/remove the vanilla Chainsaw schematic from the game.
- [x] **Timber Planks (`Desc_TimberPlanks`):** Hand-craftable and machine-craftable primary early building material (`1 Timber Log -> 4 Timber Planks`).
- [x] **Cut Stone (`Desc_CutStone`):** Early foundation and hearth material (`3 Rough Stone -> 1 Cut Stone`).
- [x] **Crude Wrought Iron (`Desc_WroughtIronIngot`):** Basic hand-smelted/bloomery iron ingot.
- [x] **Iron Nails & Fittings (`Desc_IronFittings`):** Replaces Iron Rods/Screws for wooden joinery.
- [x] **Architect's Staff (`Equip_BuildStaff`):** Reskin the vanilla Build Gun into a wooden/iron-capped drafting staff.

### Step 0.3 — Machines & Camp Structures
- [x] **The Keep (TradingPost Replacement):** Reskin `Build_TradingPost` (`mStages` and `OS_*` onboarding strings) into a timber-and-stone Keep with sealed `18`-hull collision around the lodge, palisade walls, posts, parapets, chimney, and courtyard Signal Brazier.
- [x] **Stone Workbench (Craft Bench):** Timber table with anvil and woodworking vise.
- [x] **Hearth Burner (Biomass Burner):** Stone-lined firepit/brazier that burns Timber Logs, Wild Brush, and Kindling to generate early kinetic/spark power.
- [x] **Primitive Hand-Crank / Pit Miner (Portable Miner):** Wooden tripod frame with an iron auger.

### Step 0.4 — Belts & Logistics
- [x] **Mk.1 Wooden Roller Belt (`Build_ConveyorBeltMk1`):**
  - Custom spline mesh featuring rough-hewn timber side rails and rotating wooden dowel rollers.
  - Build cost: `2 Timber Planks` per segment.
- [x] **Timber Power Post (`Build_PowerPoleMk1`):** Wooden post with an iron lantern/insulator ring (`2 Timber Planks + 1 Iron Fitting`).
- [x] **Hemp/Copper Power Line:** Braided copper-core line connecting posts.
- [x] **Timber Foundations & Walls:** Basic wooden plank floors and palisade walls (`Timber Planks + Cut Stone`).

### Step 0.5 — Recipes & Milestones (Keep Upgrades 1–6)
- [x] **Keep Upgrade 1:** Unlocks Woodcutter's Axe, Timber Planks, Cut Stone, and Workbench.
- [x] **Keep Upgrade 2:** Unlocks Hearth Burner, Timber Power Posts, Malachite reduction, and Bog Iron smelting.
- [x] **Keep Upgrade 3:** Unlocks Iron Fittings and Timber Storage Chest (Storage Container reskin).
- [x] **Keep Upgrade 4:** Unlocks Mk.1 Wooden Roller Belts and Timber Foundations.
- [x] **Keep Upgrade 5:** Unlocks Pit Miner and Hearth Burner automation ports.
- [x] **Keep Upgrade 6:** Unlocks Tier 1 progression and sets up the Spire of Ascension foundation.