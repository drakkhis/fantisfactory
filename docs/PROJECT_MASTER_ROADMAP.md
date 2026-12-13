# Satisfactory Medieval Fantasy & Magic Overhaul — Master Project Roadmap

## 1. High-Level Vision & Core Pillars
This total overhaul transforms Satisfactory’s futuristic FICSIT industrial aesthetic into a progression from **Medieval Timber & Wrought Iron** through **Clockwork Steampunk & Alchemy** into **High Arcane & Celestial Magic**.

* **The Spire of Ascension (Space Elevator):** Begins as a wooden-scaffolded stone foundation and summoning brazier, physically growing into a towering arcane citadel that pierces the cloud layer as Phases 1–5 are completed.
* **Wood-Driven Early Game:** Tiers 0–1 rely heavily on harvested timber for construction and Mk.1 wooden roller belts. The Chainsaw is removed and replaced with a fuel-free **Woodcutter's Axe** in Tier 0. Manual wood gathering phases out in Tiers 2–3 (replaced by stone and brass) before returning in **Tier 4** via a Constructor recipe (**Conjured Timber**) for infinite automation.
* **Clean Native Power Progression (Base FantisFactory):** Fuel-free **Windmills** scale from a Tier 1 **Timber Windmill** (`14–28 MW`) to a Tier 3 **Masonry Windmill** (`45–75 MW`) and Tier 6 **Aether Wind Spire** (`150–250 MW`), complemented in Tier 3 by a byproduct-free **Pipe-Network Steam Power Plant** (**Firetube Steam Boiler -> High-Pressure Steam gas -> Brass Steam Turbine**); optional byproduct/condenser/cooling complexity is reserved for a future **FantisFactory Extended** addon.
* **Visual & Mechanical Progression:** Every belt tier, pipe, power pole, and machine evolves visually across 10 tiers (Tiers 0–9) on Satisfactory `1.2+`, with live animated sub-meshes on the Spire of Ascension (`Phase 2` Astrolabe Halo; `Phase 3` levitating buttresses, counter-rotating astrolabe rings, and orbiting beacons) and rotating Tier 4 assemblies.

---

## 2. The 50-Step Execution Pipeline
To prevent Unreal Engine / Satisfactory Mod Loader (SML) asset dependency errors, every tier is broken into **5 sequential steps** ordered by data dependency:

1. **Step X.1 — Resources:** Raw ores, wood logs, fluids, and node descriptors (`UFGResourceDescriptor`).
2. **Step X.2 — Items:** Processed parts, ingots, planks, gears, equipment, and UI icons (`UFGItemDescriptor`).
3. **Step X.3 — Machines:** Custom 3D meshes, clearance boxes, input/output ports, and machine Blueprints (`UFGBuildableManufacturer`, `UFGBuildableGenerator`, etc.).
4. **Step X.4 — Belts & Logistics:** Conveyor splines, lifts, pipes, splitters/mergers, and power poles/conduits.
5. **Step X.5 — Recipes & Milestones:** Crafting formulas (`UFGRecipe`), HUB milestones (`UFGSchematic`), and Spire phase payloads.

---

## 3. Master Tier Overview Matrix

| Tier | Era / Theme | Core Mechanics & Unlocks | Dedicated Workflow File |
| :--- | :--- | :--- | :--- |
| **Tier 0** | Frontier Timber | Woodcutter's Axe (no fuel), Timber Planks, Hearth Burner, Mk.1 Wooden Rollers, HUB Upgrades 1–6 | `TIER_00_WORKFLOW.md` |
| **Tier 1** | Wrought Iron | Bloomery (Smelter), Sawmill (Constructor), Timber Windmill (Tier 1 Wind Power), Wooden Lifts, Basic Splitters/Mergers | `TIER_01_WORKFLOW.md` |
| **Tier 2** | Masonry & Gears | Stone Brick, Iron Gears, Cobble Mason (Assembler), Charcoal Kiln, Mk.2 Riveted Iron Belts | `TIER_02_WORKFLOW.md` |
| **Tier 3** | Early Steampunk | Brass Alloys, Pipe-Network Steam Power (Boiler -> Steam -> Turbine), Masonry Windmill, Copper/Brass Fluid Pipes | `TIER_03_WORKFLOW.md` |
| **Tier 4** | High Clockwork | **Conjured Timber (`Cobble & Gear Mason`)**, pulled-forward Clockwork Grand Assembler & Cogitators, Mk.3 Clockwork Belts, Pneumatic Tubes, Animated Spire Phase 2/3 | `TIER_04_WORKFLOW.md` |
| **Tier 5** | Alchemical Era | Crude Aether/Oil, Distillation Alembics (Refineries), Glassware, Alchemical Spirits | `TIER_05_WORKFLOW.md` |
| **Tier 6** | Aether-Tech | Mithril/Sky-Silver, Pressurized Alembics (Blenders), Aether Wind Spire, Mk.4 Runed Brass Belts, Arcane Skiffs | `TIER_06_WORKFLOW.md` |
| **Tier 7** | High Arcane | Void-Shards (Uranium), Mana Reactors, Runic Monoliths, Mk.5 Levitation Stream Belts | `TIER_07_WORKFLOW.md` |
| **Tier 8** | Celestial Magic | Astral Ore (SAM), Celestial Converters, Starlight Condensate, Mk.6 Astral Conduits | `TIER_08_WORKFLOW.md` |
| **Tier 9** | Ascendant | Void Essence, Philosopher's Stone, Arcane Singularity Forge, Final Spire Ascension | `TIER_09_WORKFLOW.md` |
| **Post-Tiers** | Artisan's Palette | Full Customizer Painting (Swatches, Custom Colors, Paint Finishes), all 14 Architectural Materials, Foundation Patterns & Machine Skins (Unpainted = handcrafted default) | `CUSTOMIZER_PAINT_PLAN.md` |

---

## 4. Technical Guidelines for Unreal Engine & SML
* **Vertical Slice Strategy:** Complete and package **Tiers 0 and 1 (Steps 0.1–1.5)** first to validate the custom Axe harvesting, wood build costs, and belt spline shaders in-game before scaling up to Tiers 2–9.
* **Parent/Child Machine Classes:** Create reusable base Blueprints per machine archetype (e.g., `BP_FantasySmelter`, `BP_FantasyConstructor`) with standardized input/output port sockets so swapping meshes across tiers does not require rewriting factory logic.
* **FICSIT Lore Scrub:** Replace vanilla ADA subtitles, HUD icons, and build-gun meshes (turning the Build Gun into an **Architect's Runic Staff**) progressively alongside each tier's milestone overhaul.

---

## 5. Master Progress Checklist
- [x] **Tier 0 Complete** (Steps 0.1 – 0.5)
- [x] **Tier 1 Complete** (Steps 1.1 – 1.5) — *Milestone: Playable Vertical Slice*
- [x] **Tier 2 Complete** (Steps 2.1 – 2.5)
- [x] **Tier 3 Complete** (Steps 3.1 – 3.5)
- [x] **Tier 4 Complete** (Steps 4.1 – 4.5) — *Milestone: Infinite Automated Wood, High Clockwork & Animated Spire Phase 2/3*
- [x] **Tier 5 Complete** (Steps 5.1 – 5.5) — *Milestone: Alchemical Distillation, Aether Combustion Power, Mk.4 Runed Belts, Heavy Wagons & Tier 5 MAM*
- [x] **Tier 6 Complete** (Steps 6.1 – 6.5)
- [x] **Tier 7 Complete** (Steps 7.1 – 7.5)
- [x] **Tier 8 Complete** (Steps 8.1 – 8.5)
- [x] **Tier 9 Complete** (Steps 9.1 – 9.5) — *Milestone: Ascendant Arcana, Superheated Steam Integration, Animated Celestial Altar / Singularity Forge / Astral Gates, Mk.6 Astral Conduits & Spire Phase 5 Final Ascension*
- [x] **Post-Tiers: Customizer, Swatches, Materials & Skins Overhaul** (Phases 1 – 5) — *Shipped in `v0.6.5`–`v0.6.7` (full painting, all 14 architectural material sets, native 4-orientation foundation stencils, heraldic palette, and 4-way seamless foundations); see [CUSTOMIZER_PAINT_PLAN.md](CUSTOMIZER_PAINT_PLAN.md)*