# FantisFactory — Tiers 0–2 Art Direction & Modeling Reference

This document locks the visual style, material palette mapping, and Satisfactory modular scale guidelines for **Tier 0 (Frontier Timber)**, **Tier 1 (Wrought Iron)**, and **Tier 2 (Masonry, Gears & Charcoal)** ahead of 3D modeling in Blender `5.3.0`.

---

## 1. Locked Visual Pillars

1. **Stylized-Realistic PBR (Satisfactory Native Match):**
   - Chunky, readable factory silhouettes built for clear recognition at gameplay distance.
   - Grounded UE5 PBR surface fidelity using weathered wood, hand-forged wrought iron, rough/dressed stone, fired clay brick, and oxidized copper — no FICSIT orange plastics, no sci-fi screens.
2. **Controlled Firelight-to-Arcane Escalation (Tiers 0–2):**
   - **Tier 0:** Warm hearth firelight & orange embers only, plus a subtle faint cyan-amber etched rune spark on the tip of the **Architect's Drafting Staff**.
   - **Tier 1:** Warm forge coals in the **Stone Bloomery** + golden firelight and a pale-cyan vertical spark beam rising from **The Spire of Ascension — Phase 1** summoning brazier.
   - **Tier 2:** Warm charcoal embers inside the **Charcoal & Brick Kiln** + faint cyan-blue arcane arcs along the oxidized copper lightning rods of the **Dark Stone Masonry Spire**.
3. **Standardized Satisfactory Grid & Port Rules:**
   - **Starter Template:** [`assets/blender/templates/FantisFactory_UE5_Starter.blend`](../assets/blender/templates/FantisFactory_UE5_Starter.blend) (`1.0m` Blender = `100` UE `cm`, `+X` forward, `+Z` up).
   - **Scale Anchors:** `REF_Pioneer_180cm` (`1.8m` Pioneer figure) and `REF_Foundation_8x8x4m` (`8m × 8m × 4m` grid snap block).
   - **Conveyor Port Hoods:** Uniform rectangular dark-iron/timber belt hoods across all machines, chests, splitters, mergers, and lifts so Mk.1 Wooden Roller Belts and Mk.2 Riveted Iron Belts snap cleanly without visual seams.
   - **UE5 Asset Rules:** Separate `SM_*` (UV0 texture + UV1 non-overlapping lightmap), `UCX_*` convex collisions, and `SOCKET_*` port transforms inside `Export_Model`.

---

## 2. Material & CC0 Texture Progression (Tiers 0–2)

All materials map directly to UE5-ready BaseColor / NormalDX / ORM sets under `assets/textures/ue_ready/` (packed by [`tools/pack_pbr_for_ue.py`](../tools/pack_pbr_for_ue.py)):

| Tier | Architectural & Machine Focus | Primary CC0 Texture Packs (`assets/textures/ue_ready/`) | Accent & Visual Cues |
| :--- | :--- | :--- | :--- |
| **Tier 0** | Frontier Timber, The Keep, Hearth Burners, Mk.1 Rollers | `brown_planks_03`, `bark_brown_01`, `old_stone_wall`, `clay_roof_tiles`, `brown_leather` | Rough-hewn oak planks, rough fieldstone footings, leather tool wraps, warm wood embers |
| **Tier 1** | Wrought Iron, Stone Bloomery, Sawmill, Spire Phase 1, Scholar's Study | `castle_brick_01`, `clay_plaster`, `metal_plate`, `metal_grate_rusty`, `Metal047B` (Copper) | Hammered wrought-iron strapping & bevel gears, fired clay brick flues, raw green-patina copper ore |
| **Tier 2** | Dressed Stone Masonry, Cobble Mason, Beehive Kiln, Mk.2 Iron Belts | `cobblestone_01`, `monastery_stone_floor`, `metal_plate`, `Rock064` (Basalt/Coal), `Metal035` (Patina Copper) | Cut limestone & dark masonry battlements, riveted wrought-iron belt side plates, oxidized copper spire rods |

---

## 3. Tier 0–2 Concept Reference Index

All 9 concept reference sheets live under `assets/concepts/`:

### Tier 0 — Frontier Timber (`assets/concepts/tier00/`)
- [`T0_01_Outpost_Keep_Moodboard.png`](../assets/concepts/tier00/T0_01_Outpost_Keep_Moodboard.png) — Sunlit starter outpost: The Keep (HUB), Timber Foundations, Palisades, Hearth Burners, Timber Power Posts, and Mk.1 Wooden Roller Belts.
- [`T0_02_Tools_And_Camp_Sheet.png`](../assets/concepts/tier00/T0_02_Tools_And_Camp_Sheet.png) — Woodcutter's Axe, Architect's Drafting Staff, Stone Workbench (anvil & vise), and Pit Miner (wooden tripod auger).
- [`T0_03_Logistics_And_Hearth_Sheet.png`](../assets/concepts/tier00/T0_03_Logistics_And_Hearth_Sheet.png) — Mk.1 Wooden Roller Belt curve, Timber Power Post, Hearth Burner, and Timber Storage Chest.

### Tier 1 — Wrought Iron & Early Automation (`assets/concepts/tier01/`)
- [`T1_01_Machines_Bloomery_Sawmill.png`](../assets/concepts/tier01/T1_01_Machines_Bloomery_Sawmill.png) — Stone Bloomery (Smelter), Guild Shaping Mill (Constructor), and Timber-Frame Auger (Miner Mk.1).
- [`T1_02_Spire_Phase1_And_Study.png`](../assets/concepts/tier01/T1_02_Spire_Phase1_And_Study.png) — The Spire of Ascension — Phase 1 (timber scaffolding, pulley cranes, summoning brazier) + Scholar's Study (MAM) inset.
- [`T1_03_Logistics_And_Materials_Sheet.png`](../assets/concepts/tier01/T1_03_Logistics_And_Materials_Sheet.png) — Mk.1 Wooden Bucket Lift, Timber Splitter & Merger, Wooden Lookout Tower, plus Wrought Iron Plate, Copper Ore, Copper Ingot, Drawn Copper Wire, and Fired Brick studies.

### Tier 2 — Masonry, Gears & Charcoal (`assets/concepts/tier02/`)
- [`T2_01_Masonry_Factory_Moodboard.png`](../assets/concepts/tier02/T2_01_Masonry_Factory_Moodboard.png) — Dressed Stone Foundations, Arched Walls, Battlements, Mk.2 Riveted Iron Belts, Power Posts Mk.2, and Dark Stone Spire with Copper Lightning Rods.
- [`T2_02_Mason_Kiln_Catapult_Sheet.png`](../assets/concepts/tier02/T2_02_Mason_Kiln_Catapult_Sheet.png) — Cobble & Gear Mason (Assembler), Charcoal & Brick Kiln, and Medieval Catapult Jump Pad & Haystack Cushion.
- [`T2_03_Mk2_Logistics_And_Parts_Sheet.png`](../assets/concepts/tier02/T2_03_Mk2_Logistics_And_Parts_Sheet.png) — Mk.2 Riveted Iron Belt, Mk.2 Iron Chain Lift, Reinforced Stone Power Post Mk.2, plus Iron Gear, Reinforced Timber Plate, Kiln Charcoal, and Clockwork Framing.
