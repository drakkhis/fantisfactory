# FantisFactory — Master Tier-by-Tier Buildables Registry (Satisfactory 1.2+)

Exhaustive inventory of every player-placeable buildable extracted from Satisfactory `CL517554` (`CommunityResources/Docs/en-US.json`), grouped strictly by the **earliest Tier (`0–9`) where it is first accessed** (accounting for HUB Milestones, MAM research cost/recipe chains, and AWESOME Shop dependencies), then categorized by functional role and cross-referenced against [`TIER_00_WORKFLOW.md`](TIER_00_WORKFLOW.md)–[`TIER_09_WORKFLOW.md`](TIER_09_WORKFLOW.md).

- **Total Functional & Architectural Buildables Indexed:** **282** *(plus 252 Customizer Material Variants & 8 Seasonal FICSMAS items in appendices)*
- **Machine-Readable Catalog:** [`docs/tier_buildables_registry.json`](tier_buildables_registry.json)
- **Generator Script:** [`tools/generate_buildables_registry.py`](../tools/generate_buildables_registry.py)

---

## Summary Counts by First-Accessed Tier

| Tier | Total Buildables | HUB / Starting | MAM Research | AWESOME Shop | Mapped (Match) | Mapped (Tier Mismatch) | Unmapped |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tier 0** | **14** | 14 | 0 | 0 | 9 | 4 | 1 |
| **Tier 1** | **15** | 14 | 1 | 0 | 13 | 1 | 1 |
| **Tier 2** | **133** | 8 | 2 | 123 | 5 | 0 | 128 |
| **Tier 3** | **43** | 11 | 3 | 29 | 7 | 2 | 34 |
| **Tier 4** | **25** | 15 | 1 | 9 | 9 | 1 | 15 |
| **Tier 5** | **16** | 11 | 3 | 2 | 6 | 3 | 7 |
| **Tier 6** | **19** | 15 | 3 | 1 | 11 | 4 | 4 |
| **Tier 7** | **3** | 3 | 0 | 0 | 2 | 1 | 0 |
| **Tier 8** | **7** | 7 | 0 | 0 | 0 | 4 | 3 |
| **Tier 9** | **7** | 7 | 0 | 0 | 1 | 5 | 1 |

---

## Tier 0 — First-Accessed Buildables (14)

### Machines & Production (4)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Constructor` (`Recipe_ConstructorMk1_C`) | HUB Milestone: HUB Upgrade 3 | **Guild Shaping Mill** | Mapped (Tier Mismatch — Workflow Tier 1) |
| `Crafting Bench` (`Recipe_WorkBench_C`) | Starting Blueprint (Tier 0) | **Stone Workbench** | Mapped (Tier Match) |
| `Equipment Workshop` (`Recipe_Workshop_C`) | HUB Milestone: HUB Upgrade 1 | — | Unmapped (Needs Fantasy Design) |
| `Smelter` (`Recipe_SmelterBasicMk1_C`) | HUB Milestone: HUB Upgrade 2 | **Stone Bloomery** | Mapped (Tier Mismatch — Workflow Tier 1) |

### Extractors & Miners (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Miner Mk.1` (`Recipe_MinerMk1_C`) | HUB Milestone: HUB Upgrade 5 | **Timber-Frame Auger** | Mapped (Tier Mismatch — Workflow Tier 1) |
| `Portable Miner (Workshop Placeable)` (`Recipe_PortableMiner_C`) | HUB Milestone: HUB Upgrade 1 | **Primitive Hand-Crank / Pit Miner** | Mapped (Tier Match) |

### Power Generation & Distribution (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Biomass Burner` (`Recipe_GeneratorBiomass_Automated_C`) | HUB Milestone: HUB Upgrade 6 | **Hearth Burner** | Mapped (Tier Match) |
| `Power Line` (`Recipe_PowerLine_C`) | HUB Milestone: HUB Upgrade 2 | **Hemp/Copper Power Line** | Mapped (Tier Match) |
| `Power Pole Mk.1` (`Recipe_PowerPoleMk1_C`) | HUB Milestone: HUB Upgrade 3 | **Timber Power Post** | Mapped (Tier Match) |

### Conveyors, Belts & Item Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.1` (`Recipe_ConveyorBeltMk1_C`) | HUB Milestone: HUB Upgrade 4 | **Mk.1 Wooden Roller Belt** | Mapped (Tier Match) |
| `Conveyor Pole` (`Recipe_ConveyorPole_C`) | HUB Milestone: HUB Upgrade 4 | **Wooden Conveyor Support (implicit with Mk.1 Belt)** | Mapped (Tier Match) |

### Storage, Special & Progression (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Space Elevator` (`Recipe_SpaceElevator_C`) | HUB Milestone: HUB Upgrade 6 | **The Spire of Ascension (Phase 1)** | Mapped (Tier Mismatch — Workflow Tier 1) |
| `Storage Container` (`Recipe_StorageContainerMk1_C`) | HUB Milestone: HUB Upgrade 5 | **Timber Storage Chest** | Mapped (Tier Match) |
| `The HUB` (`Recipe_TradingPost_C`) | Starting Blueprint (Tier 0) | **The Keep / Outpost Camp** | Mapped (Tier Match) |

---

## Tier 1 — First-Accessed Buildables (15)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `MAM` (`Recipe_Mam_C`) | HUB Milestone: Field Research | **Scholar's Study / Alchemist's Desk** | Mapped (Tier Match) |

### Power Generation & Distribution (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Power Pole Mk.2` (`Recipe_PowerPoleMk2_C`) | MAM (Caterium): Power Poles Mk.2 | **Reinforced Power Post Mk.2** | Mapped (Tier Mismatch — Workflow Tier 2) |

### Conveyors, Belts & Item Logistics (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Lift Mk.1` (`Recipe_ConveyorLiftMk1_C`) | HUB Milestone: Logistics | **Mk.1 Wooden Bucket Lift** | Mapped (Tier Match) |
| `Conveyor Merger` (`Recipe_ConveyorAttachmentMerger_C`) | HUB Milestone: Logistics | **Timber Merger** | Mapped (Tier Match) |
| `Conveyor Splitter` (`Recipe_ConveyorAttachmentSplitter_C`) | HUB Milestone: Logistics | **Timber Splitter** | Mapped (Tier Match) |

### Storage, Special & Progression (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Personal Storage Box` (`Recipe_StoragePlayer_C`) | HUB Milestone: Field Research | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Lookout Tower` (`Recipe_LookoutTower_C`) | HUB Milestone: Base Building | **Wooden Lookout Tower** | Mapped (Tier Match) |

### Architecture, Lighting & Signs (8)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Basic Wall (1 m)` (`Recipe_Wall_Orange_8x1_C`) | HUB Milestone: Base Building | **Palisade Wall (1m)** | Mapped (Tier Match) |
| `Basic Wall (4 m)` (`Recipe_Wall_8x4_01_C`) | HUB Milestone: Base Building | **Palisade Wall (4m)** | Mapped (Tier Match) |
| `Foundation (1 m)` (`Recipe_Foundation_8x1_01_C`) | HUB Milestone: Base Building | **Timber Foundation (1m)** | Mapped (Tier Match) |
| `Foundation (2 m)` (`Recipe_Foundation_8x2_01_C`) | HUB Milestone: Base Building | **Timber Foundation (2m)** | Mapped (Tier Match) |
| `Foundation (4 m)` (`Recipe_Foundation_8x4_01_C`) | HUB Milestone: Base Building | **Timber Foundation (4m)** | Mapped (Tier Match) |
| `Ramp (1 m)` (`Recipe_Ramp_8x1_01_C`) | HUB Milestone: Base Building | **Timber Ramp (1m)** | Mapped (Tier Match) |
| `Ramp (2 m)` (`Recipe_Ramp_8x2_01_C`) | HUB Milestone: Base Building | **Timber Ramp (2m)** | Mapped (Tier Match) |
| `Ramp (4 m)` (`Recipe_Ramp_8x4_01_C`) | HUB Milestone: Base Building | **Timber Ramp (4m)** | Mapped (Tier Match) |

---

## Tier 2 — First-Accessed Buildables (133)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Assembler` (`Recipe_AssemblerMk1_C`) | HUB Milestone: Part Assembly | **Cobble & Gear Mason** | Mapped (Tier Match) |

### Power Generation & Distribution (4)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Double Wall Outlet Mk.1` (`Recipe_PowerPoleWallDouble_C`) | AWESOME Shop: Wall Power Outlets Mk.1 | — | Unmapped (Needs Fantasy Design) |
| `Double Wall Outlet Mk.2` (`Recipe_PowerPoleWallDoubleMk2_C`) | AWESOME Shop: Wall Power Outlets Mk.2 [req: Power Poles Mk.2] | — | Unmapped (Needs Fantasy Design) |
| `Wall Outlet Mk.1` (`Recipe_PowerPoleWall_C`) | AWESOME Shop: Wall Power Outlets Mk.1 | — | Unmapped (Needs Fantasy Design) |
| `Wall Outlet Mk.2` (`Recipe_PowerPoleWallMk2_C`) | AWESOME Shop: Wall Power Outlets Mk.2 [req: Power Poles Mk.2] | — | Unmapped (Needs Fantasy Design) |

### Conveyors, Belts & Item Logistics (13)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.2` (`Recipe_ConveyorBeltMk2_C`) | HUB Milestone: Logistics Mk.2 | **Mk.2 Riveted Iron Belt** | Mapped (Tier Match) |
| `Conveyor Ceiling Mount` (`Recipe_ConveyorCeilingAttachment_C`) | AWESOME Shop: Conveyor Ceiling Mount | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Lift Floor Hole` (`Recipe_FoundationPassthrough_Lift_C`) | AWESOME Shop: Conveyor Lift Floor Hole | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Lift Mk.2` (`Recipe_ConveyorLiftMk2_C`) | HUB Milestone: Logistics Mk.2 | **Mk.2 Iron Chain Lift** | Mapped (Tier Match) |
| `Conveyor Throughput Monitor` (`Recipe_ConveyorMonitor_C`) | AWESOME Shop: Conveyor Throughput Monitor [req: Crystal Oscillator] | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Wall Hole` (`Recipe_ConveyorWallHole_C`) | AWESOME Shop: Conveyor Wall Hole | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Wall Mount` (`Recipe_ConveyorPoleWall_C`) | AWESOME Shop: Conveyor Wall Mount | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Wall x 1` (`Recipe_Wall_Conveyor_8x4_03_C`) | AWESOME Shop: Conveyor Walls | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Wall x 2` (`Recipe_Wall_Conveyor_8x4_02_C`) | AWESOME Shop: Conveyor Walls | — | Unmapped (Needs Fantasy Design) |
| `Conveyor Wall x 3` (`Recipe_Wall_Conveyor_8x4_01_C`) | AWESOME Shop: Conveyor Walls | — | Unmapped (Needs Fantasy Design) |
| `Priority Merger` (`Recipe_ConveyorAttachmentMergerPriority_C`) | MAM (Quartz): Material Resonance Screening | — | Unmapped (Needs Fantasy Design) |
| `Smart Splitter` (`Recipe_ConveyorAttachmentSplitterSmart_C`) | MAM (Caterium): Smart Splitter | — | Unmapped (Needs Fantasy Design) |
| `Stackable Conveyor Pole` (`Recipe_ConveyorPoleStackable_C`) | HUB Milestone: Logistics Mk.2 | — | Unmapped (Needs Fantasy Design) |

### Storage, Special & Progression (4)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `AWESOME Shop` (`Recipe_ResourceSinkShop_C`) | HUB Milestone: Resource Sink Bonus Program | — | Unmapped (Needs Fantasy Design) |
| `AWESOME Sink` (`Recipe_ResourceSink_C`) | HUB Milestone: Resource Sink Bonus Program | — | Unmapped (Needs Fantasy Design) |
| `Hazard Storage Box` (`Recipe_StorageHazard_C`) | AWESOME Shop: Hazard Box - Personal Storage Skin | — | Unmapped (Needs Fantasy Design) |
| `Medical Storage Box` (`Recipe_StorageMedkit_C`) | AWESOME Shop: Medical Box - Personal Storage Skin | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (4)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Factory Cart™ (Workshop Placeable)` (`Recipe_FactoryCart_C`) | AWESOME Shop: FICSIT Factory Cart™ | — | Unmapped (Needs Fantasy Design) |
| `Jump Pad` (`Recipe_JumpPadAdjustable_C`) | HUB Milestone: Jump Pads | **Heavy Stone Jump Pad (Catapult)** | Mapped (Tier Match) |
| `Ladder` (`Recipe_Ladder_C`) | AWESOME Shop: Factory Ladder | — | Unmapped (Needs Fantasy Design) |
| `U-Jelly Landing Pad` (`Recipe_UJellyLandingPad_C`) | HUB Milestone: Jump Pads | **Haystack / Feather Gel Landing** | Mapped (Tier Match) |

### Architecture, Lighting & Signs (107)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Automated Gate` (`Recipe_Gate_Automated_8x4_C`) | AWESOME Shop: Gates | — | Unmapped (Needs Fantasy Design) |
| `Basic Shelf Unit` (`Recipe_StackableShelf_C`) | AWESOME Shop: Basic Shelf Unit | — | Unmapped (Needs Fantasy Design) |
| `Big Concrete Pillar` (`Recipe_PillarMiddle_Concrete_C`) | AWESOME Shop: Concrete Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Big Metal Pillar` (`Recipe_PillarMiddle_C`) | AWESOME Shop: Metal Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Big Pillar Support` (`Recipe_PillarBase_C`) | AWESOME Shop: Concrete Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Catwalk Corner` (`Recipe_Catwalk_Turn_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Catwalk Intersection` (`Recipe_Catwalk_Cross_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Catwalk Ramp` (`Recipe_Catwalk_Ramp_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Catwalk Stairs` (`Recipe_Catwalk_Stairs_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Catwalk T-Junction` (`Recipe_Catwalk_T_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Center Door Wall` (`Recipe_Wall_Door_8x4_01_C`) | AWESOME Shop: Door Walls | — | Unmapped (Needs Fantasy Design) |
| `Construction Fence` (`Recipe_ChainLinkFence_C`) | AWESOME Shop: Construction Fences | — | Unmapped (Needs Fantasy Design) |
| `Corner Road Barrier` (`Recipe_Barrier_Corner_C`) | AWESOME Shop: Road Barriers | — | Unmapped (Needs Fantasy Design) |
| `Display Sign` (`Recipe_StandaloneWidgetSign_Medium_C`) | AWESOME Shop: Display Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Double Ramp (2 m)` (`Recipe_RampDouble_8x1_C`) | AWESOME Shop: Double Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Double Ramp (4 m)` (`Recipe_RampDouble_C`) | AWESOME Shop: Double Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Double Ramp (8 m)` (`Recipe_Ramp_8x8x8_C`) | AWESOME Shop: Double Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Down Corner Ramp (1 m)` (`Recipe_Ramp_Diagonal_8x1_01_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Down Corner Ramp (2 m)` (`Recipe_Ramp_Diagonal_8x2_01_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Down Corner Ramp (4 m)` (`Recipe_Ramp_Diagonal_8x4_01_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Flat Roof` (`Recipe_Roof_Orange_01_C`) | AWESOME Shop: FICSIT Roofs | — | Unmapped (Needs Fantasy Design) |
| `Foundation Stairs (1 m)` (`Recipe_Stair_FicsitSet_8x1_01_C`) | AWESOME Shop: Foundation Stairs Set | — | Unmapped (Needs Fantasy Design) |
| `Foundation Stairs (2 m)` (`Recipe_Stair_FicsitSet_8x2_01_C`) | AWESOME Shop: Foundation Stairs Set | — | Unmapped (Needs Fantasy Design) |
| `Foundation Stairs (4 m)` (`Recipe_Stair_FicsitSet_8x4_01_C`) | AWESOME Shop: Foundation Stairs Set | — | Unmapped (Needs Fantasy Design) |
| `Frame Window` (`Recipe_Wall_Window_8x4_02_C`) | AWESOME Shop: Windowed Walls [req: Silica] | — | Unmapped (Needs Fantasy Design) |
| `Gate Hole Wall` (`Recipe_Wall_Gate_8x4_01_C`) | AWESOME Shop: Gates | — | Unmapped (Needs Fantasy Design) |
| `Half Foundation (1 m)` (`Recipe_QuarterPipeMiddle_Ficsit_4x1_C`) | AWESOME Shop: Half Foundation Set | — | Unmapped (Needs Fantasy Design) |
| `Half Foundation (2 m)` (`Recipe_QuarterPipeMiddle_Ficsit_4x2_C`) | AWESOME Shop: Half Foundation Set | — | Unmapped (Needs Fantasy Design) |
| `Half Foundation (4 m)` (`Recipe_QuarterPipeMiddle_Ficsit_4x4_C`) | AWESOME Shop: Half Foundation Set | — | Unmapped (Needs Fantasy Design) |
| `High Barrier` (`Recipe_Barrier_Tall_01_C`) | AWESOME Shop: Metal Barriers | — | Unmapped (Needs Fantasy Design) |
| `Industrial Railing` (`Recipe_Fence_01_C`) | AWESOME Shop: Industrial Railing | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Extension (1 m)` (`Recipe_QuarterPipeMiddleInCorner_Ficsit_8x1_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Extension (2 m)` (`Recipe_QuarterPipeMiddleInCorner_Ficsit_8x2_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Extension (4 m)` (`Recipe_QuarterPipeMiddleInCorner_Ficsit_8x4_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Quarter Pipe` (`Recipe_QuarterPipeCorner_01_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Roof (1 m)` (`Recipe_Roof_Orange_InCorner_01_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Roof (2 m)` (`Recipe_Roof_Orange_InCorner_02_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Inner Corner Roof (4 m)` (`Recipe_Roof_Orange_InCorner_03_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Inverted Down Corner (1 m)` (`Recipe_RampInverted_8x1_Corner_02_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Down Corner (2 m)` (`Recipe_RampInverted_8x2_Corner_02_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Down Corner (4 m)` (`Recipe_RampInverted_8x4_Corner_02_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Inner Corner Quarter Pipe` (`Recipe_QuarterPipeCorner_02_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Outer Corner Quarter Pipe` (`Recipe_QuarterPipeCorner_04_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Quarter Pipe` (`Recipe_QuarterPipe_02_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp (1 m)` (`Recipe_RampInverted_8x1_C`) | AWESOME Shop: Inverted Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp (2 m)` (`Recipe_RampInverted_8x2_01_C`) | AWESOME Shop: Inverted Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp (4 m)` (`Recipe_Ramp_8x4_Inverted_01_C`) | AWESOME Shop: Inverted Ramp Set | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp Wall (1 m)` (`Recipe_Wall_Orange_FlipTris_8x1_C`) | AWESOME Shop: Inverted Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp Wall (2 m)` (`Recipe_Wall_Orange_FlipTris_8x2_C`) | AWESOME Shop: Inverted Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp Wall (4 m)` (`Recipe_Wall_Orange_FlipTris_8x4_C`) | AWESOME Shop: Inverted Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Inverted Ramp Wall (8 m)` (`Recipe_Wall_Orange_FlipTris_8x8_C`) | AWESOME Shop: Inverted Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Inverted Up Corner (1 m)` (`Recipe_RampInverted_8x1_Corner_01_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Up Corner (2 m)` (`Recipe_RampInverted_8x2_Corner_01_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Inverted Up Corner (4 m)` (`Recipe_RampInverted_8x4_Corner_01_C`) | AWESOME Shop: Inverted Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Label Sign (2 m)` (`Recipe_StandaloneWidgetSign_Small_C`) | AWESOME Shop: Label Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Label Sign (3 m)` (`Recipe_StandaloneWidgetSign_SmallWide_C`) | AWESOME Shop: Label Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Label Sign (4 m)` (`Recipe_StandaloneWidgetSign_SmallVeryWide_C`) | AWESOME Shop: Label Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Large Fan` (`Recipe_LargeFan_C`) | AWESOME Shop: Ventilation Bundle | — | Unmapped (Needs Fantasy Design) |
| `Large Vent` (`Recipe_LargeVent_C`) | AWESOME Shop: Ventilation Bundle | — | Unmapped (Needs Fantasy Design) |
| `Light Control Panel` (`Recipe_LightsControlPanel_C`) | AWESOME Shop: Light Control Panel [req: Quickwire] | — | Unmapped (Needs Fantasy Design) |
| `Low Barrier` (`Recipe_Barrier_Low_01_C`) | AWESOME Shop: Metal Barriers | — | Unmapped (Needs Fantasy Design) |
| `Modern Railing` (`Recipe_Railing_01_C`) | AWESOME Shop: Modern Railing | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Extension (1 m)` (`Recipe_QuarterPipeMiddleOutCorner_Ficsit_4x1_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Extension (2 m)` (`Recipe_QuarterPipeMiddleOutCorner_Ficsit_4x2_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Extension (4 m)` (`Recipe_QuarterPipeMiddleOutCorner_Ficsit_4x4_C`) | AWESOME Shop: Quarter Pipe Extensions Pack | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Quarter Pipe` (`Recipe_QuarterPipeCorner_03_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Roof (1 m)` (`Recipe_Roof_Orange_OutCorner_01_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Roof (2 m)` (`Recipe_Roof_Orange_OutCorner_02_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Outer Corner Roof (4 m)` (`Recipe_Roof_Orange_OutCorner_03_C`) | AWESOME Shop: FICSIT Roof Corners | — | Unmapped (Needs Fantasy Design) |
| `Panel Window` (`Recipe_Wall_Window_8x4_03_C`) | AWESOME Shop: Windowed Walls [req: Silica] | — | Unmapped (Needs Fantasy Design) |
| `Portrait Sign` (`Recipe_StandaloneWidgetSign_Portrait_C`) | AWESOME Shop: Display Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Quarter Pipe` (`Recipe_QuarterPipe_C`) | AWESOME Shop: Quarter Pipes Pack | — | Unmapped (Needs Fantasy Design) |
| `Ramp Wall (1 m)` (`Recipe_Wall_Orange_Tris_8x1_C`) | AWESOME Shop: Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Ramp Wall (2 m)` (`Recipe_Wall_Orange_Tris_8x2_C`) | AWESOME Shop: Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Ramp Wall (4 m)` (`Recipe_Wall_Orange_Tris_8x4_C`) | AWESOME Shop: Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Ramp Wall (8 m)` (`Recipe_Wall_Orange_Tris_8x8_C`) | AWESOME Shop: Ramp Wall Bundle | — | Unmapped (Needs Fantasy Design) |
| `Reinforced Window` (`Recipe_Wall_Window_8x4_04_C`) | AWESOME Shop: Windowed Walls [req: Silica] | — | Unmapped (Needs Fantasy Design) |
| `Road Barrier` (`Recipe_Concrete_Barrier_01_C`) | AWESOME Shop: Road Barriers | — | Unmapped (Needs Fantasy Design) |
| `Roll-Up Gate` (`Recipe_BigGarageDoor_16x8_C`) | AWESOME Shop: Gates | — | Unmapped (Needs Fantasy Design) |
| `Roof (1 m)` (`Recipe_Roof_Orange_02_C`) | AWESOME Shop: FICSIT Roofs | — | Unmapped (Needs Fantasy Design) |
| `Roof (2 m)` (`Recipe_Roof_Orange_03_C`) | AWESOME Shop: FICSIT Roofs | — | Unmapped (Needs Fantasy Design) |
| `Roof (4 m)` (`Recipe_Roof_Orange_04_C`) | AWESOME Shop: FICSIT Roofs | — | Unmapped (Needs Fantasy Design) |
| `Side Door Wall` (`Recipe_Wall_Door_8x4_03_C`) | AWESOME Shop: Door Walls | — | Unmapped (Needs Fantasy Design) |
| `Single Window` (`Recipe_Wall_Window_8x4_01_C`) | AWESOME Shop: Windowed Walls [req: Silica] | — | Unmapped (Needs Fantasy Design) |
| `Small Concrete Pillar` (`Recipe_Pillar_Small_Concrete_C`) | AWESOME Shop: Concrete Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Small Metal Pillar` (`Recipe_Pillar_Small_Metal_C`) | AWESOME Shop: Metal Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Small Pillar Support` (`Recipe_PillarBase_Small_C`) | AWESOME Shop: Concrete Pillar Set | — | Unmapped (Needs Fantasy Design) |
| `Square Sign (0.5 m)` (`Recipe_StandaloneWidgetSign_Square_Tiny_C`) | AWESOME Shop: Label Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Square Sign (1 m)` (`Recipe_StandaloneWidgetSign_Square_Small_C`) | AWESOME Shop: Display Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Square Sign (2 m)` (`Recipe_StandaloneWidgetSign_Square_C`) | AWESOME Shop: Display Sign Bundle [req: Quartz Crystals] | — | Unmapped (Needs Fantasy Design) |
| `Straight Catwalk` (`Recipe_Catwalk_Straight_C`) | AWESOME Shop: Modern Catwalks | — | Unmapped (Needs Fantasy Design) |
| `Straight Walkway` (`Recipe_Walkway_Straight_C`) | AWESOME Shop: Industrial Walkways | — | Unmapped (Needs Fantasy Design) |
| `Street Light` (`Recipe_StreetLight_C`) | AWESOME Shop: Street Light [req: Quickwire] | — | Unmapped (Needs Fantasy Design) |
| `Tarp Construction Fence` (`Recipe_TarpFence_C`) | AWESOME Shop: Construction Fences | — | Unmapped (Needs Fantasy Design) |
| `Tilted Concave Wall (4 m)` (`Recipe_Wall_Orange_8x4_Corner_02_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Tilted Concave Wall (8 m)` (`Recipe_Wall_Orange_8x8_Corner_02_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Tilted Corner Wall (4 m)` (`Recipe_Wall_Orange_8x4_Corner_01_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Tilted Corner Wall (8 m)` (`Recipe_Wall_Orange_8x8_Corner_01_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Tilted Wall (4 m)` (`Recipe_Wall_Orange_Angular_8x4_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Tilted Wall (8 m)` (`Recipe_Wall_Orange_Angular_8x8_C`) | AWESOME Shop: Tilted Walls | — | Unmapped (Needs Fantasy Design) |
| `Up Corner Ramp (1 m)` (`Recipe_Ramp_Diagonal_8x1_02_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Up Corner Ramp (2 m)` (`Recipe_Ramp_Diagonal_8x2_02_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Up Corner Ramp (4 m)` (`Recipe_Ramp_Diagonal_8x4_02_C`) | AWESOME Shop: Corner Ramp Pack | — | Unmapped (Needs Fantasy Design) |
| `Walkway Corner` (`Recipe_Walkway_Turn_C`) | AWESOME Shop: Industrial Walkways | — | Unmapped (Needs Fantasy Design) |
| `Walkway Intersection` (`Recipe_Walkway_Cross_C`) | AWESOME Shop: Industrial Walkways | — | Unmapped (Needs Fantasy Design) |
| `Walkway Ramp` (`Recipe_Walkway_Ramp_C`) | AWESOME Shop: Industrial Walkways | — | Unmapped (Needs Fantasy Design) |
| `Walkway T-Junction` (`Recipe_Walkway_T_C`) | AWESOME Shop: Industrial Walkways | — | Unmapped (Needs Fantasy Design) |

---

## Tier 3 — First-Accessed Buildables (43)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Foundry` (`Recipe_SmelterMk1_C`) | HUB Milestone: Basic Steel Production | **Brass & Crucible Foundry** | Mapped (Tier Match) |

### Extractors & Miners (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Water Extractor` (`Recipe_WaterPump_C`) | HUB Milestone: Coal Power | **Water Wheel / Archimedean Pump** | Mapped (Tier Match) |

### Power Generation & Distribution (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Coal-Powered Generator` (`Recipe_GeneratorCoal_C`) | HUB Milestone: Coal Power | **Steam Boiler & Turbine** | Mapped (Tier Match) |
| `Power Switch` (`Recipe_PowerSwitch_C`) | MAM (Caterium): Power Switch | — | Unmapped (Needs Fantasy Design) |

### Pipelines & Fluid Logistics (10)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Clean Pipeline Mk.1` (`Recipe_Pipeline_NoIndicator_C`) | AWESOME Shop: Clean Pipeline Mk.1 [req: Coal Power] | — | Unmapped (Needs Fantasy Design) |
| `Fluid Buffer` (`Recipe_PipeStorageTank_C`) | HUB Milestone: Coal Power | **Stone Cistern** | Mapped (Tier Match) |
| `Pipeline Floor Hole` (`Recipe_FoundationPassthrough_Pipe_C`) | AWESOME Shop: Pipeline Floor Hole [req: Coal Power] | — | Unmapped (Needs Fantasy Design) |
| `Pipeline Junction` (`Recipe_PipelineJunction_Cross_C`) | HUB Milestone: Coal Power | **Brass Pipe Junction** | Mapped (Tier Match) |
| `Pipeline Mk.1` (`Recipe_Pipeline_C`) | HUB Milestone: Coal Power | **Tarnished Copper Fluid Pipe** | Mapped (Tier Match) |
| `Pipeline Pump Mk.1` (`Recipe_PipelinePump_C`) | HUB Milestone: Coal Power | **Clockwork Pump** | Mapped (Tier Match) |
| `Pipeline Support` (`Recipe_PipeSupport_C`) | HUB Milestone: Coal Power | — | Unmapped (Needs Fantasy Design) |
| `Pipeline T-Junction` (`Recipe_PipelineJunction_T_C`) | HUB Milestone: Coal Power | — | Unmapped (Needs Fantasy Design) |
| `Pipeline Wall Hole` (`Recipe_PipeSupportWallHole_C`) | AWESOME Shop: Pipeline Wall Attachments [req: Coal Power] | — | Unmapped (Needs Fantasy Design) |
| `Pipeline Wall Support` (`Recipe_PipeSupportWall_C`) | AWESOME Shop: Pipeline Wall Attachments [req: Coal Power] | — | Unmapped (Needs Fantasy Design) |

### Storage, Special & Progression (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Dimensional Depot Uploader` (`Recipe_CentralStorage_C`) | MAM (Alien): Dimensional Depot | **Dimensional Rift Chest** | Mapped (Tier Mismatch — Workflow Tier 9) |
| `SPWN` (`Recipe_PortalPotty_C`) | MAM (Alien): SPWN | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Tractor` (`Recipe_Tractor_C`) | HUB Milestone: Vehicular Transport | **Steam Tractor / Carriage** | Mapped (Tier Mismatch — Workflow Tier 4) |
| `Truck Station` (`Recipe_TruckStation_C`) | HUB Milestone: Vehicular Transport | — | Unmapped (Needs Fantasy Design) |

### Architecture, Lighting & Signs (25)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Angled Frame Window` (`Recipe_Wall_Window_8x4_05_C`) | AWESOME Shop: Steel-Framed Windows [req: Silica, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Beam Connector` (`Recipe_Beam_Connector_C`) | AWESOME Shop: Structural Beam Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Beam Support` (`Recipe_Beam_Support_C`) | AWESOME Shop: Structural Beam Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Big Frame Pillar` (`Recipe_PillarMiddle_Frame_C`) | AWESOME Shop: Frame Pillar Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Braided Cable` (`Recipe_Beam_Cable_C`) | AWESOME Shop: Structural Cable Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Braided Cable Cluster` (`Recipe_Beam_Cable_Cluster_C`) | AWESOME Shop: Structural Cable Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Ceiling Light` (`Recipe_CeilingLight_C`) | AWESOME Shop: Indoor Lighting [req: Quickwire, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Cross Beam` (`Recipe_Beam_Cross_C`) | AWESOME Shop: Beam Expansion Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Double Beam Connector` (`Recipe_Beam_Connector_Double_C`) | AWESOME Shop: Structural Beam Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Frame Floor` (`Recipe_Flat_Frame_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Frame Foundation` (`Recipe_Foundation_Frame_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Frame Ramp` (`Recipe_Ramp_Frame_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Frame Wall` (`Recipe_Wall_Frame_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Full Frame Window` (`Recipe_Wall_Window_Thin_8x4_01_C`) | AWESOME Shop: Steel-Framed Windows [req: Silica, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Glass Frame Foundation` (`Recipe_FoundationGlass_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `H-Beam` (`Recipe_Beam_H_C`) | AWESOME Shop: Beam Expansion Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Hex Frame Window` (`Recipe_Wall_Window_Thin_8x4_02_C`) | AWESOME Shop: Steel-Framed Windows [req: Silica, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Honeycomb Frame Window` (`Recipe_Wall_Window_8x4_06_C`) | AWESOME Shop: Steel-Framed Windows [req: Silica, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Inverted Frame Ramp` (`Recipe_Ramp_Frame_Inverted_01_C`) | AWESOME Shop: Structural Frame Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Metal Beam` (`Recipe_Beam_C`) | AWESOME Shop: Structural Beam Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Painted Beam` (`Recipe_Beam_Painted_C`) | AWESOME Shop: Structural Beam Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Round Concrete Beam` (`Recipe_Beam_Concrete_C`) | AWESOME Shop: Beam Expansion Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Shelf Beam` (`Recipe_Beam_Shelf_C`) | AWESOME Shop: Beam Expansion Pack [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Small Frame Pillar` (`Recipe_Pillar_Small_Frame_C`) | AWESOME Shop: Frame Pillar Set [req: Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Triple Frame Window` (`Recipe_Wall_Window_8x4_07_C`) | AWESOME Shop: Steel-Framed Windows [req: Silica, Basic Steel Production] | — | Unmapped (Needs Fantasy Design) |

---

## Tier 4 — First-Accessed Buildables (25)

### Extractors & Miners (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Miner Mk.2` (`Recipe_MinerMk2_C`) | HUB Milestone: Advanced Steel Production | **Deep-Core Drill** | Mapped (Tier Match) |

### Power Generation & Distribution (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Power Storage` (`Recipe_PowerStorageMk1_C`) | HUB Milestone: Expanded Power Infrastructure | — | Unmapped (Needs Fantasy Design) |
| `Power Tower` (`Recipe_PowerTower_C`) | HUB Milestone: Expanded Power Infrastructure | **Crystal Conduit Pylon** | Mapped (Tier Mismatch — Workflow Tier 7) |
| `Power Tower Platform` (`Recipe_PowerTowerPlatform_C`) | HUB Milestone: Expanded Power Infrastructure | — | Unmapped (Needs Fantasy Design) |

### Conveyors, Belts & Item Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.3` (`Recipe_ConveyorBeltMk3_C`) | HUB Milestone: Logistics Mk.3 | **Mk.3 Clockwork Track Belt** | Mapped (Tier Match) |
| `Conveyor Lift Mk.3` (`Recipe_ConveyorLiftMk3_C`) | HUB Milestone: Logistics Mk.3 | **Mk.3 Clockwork Lift** | Mapped (Tier Match) |

### Pipelines & Fluid Logistics (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Stackable Pipeline Support` (`Recipe_PipeSupportStackable_C`) | HUB Milestone: Logistics Mk.3 | — | Unmapped (Needs Fantasy Design) |

### Storage, Special & Progression (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Blueprint Designer Mk.1` (`Recipe_BlueprintDesigner_C`) | HUB Milestone: FICSIT Blueprints | — | Unmapped (Needs Fantasy Design) |
| `Industrial Storage Container` (`Recipe_StorageContainerMk2_C`) | HUB Milestone: Logistics Mk.3 | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (12)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Elevator Floor Stop` (`Recipe_ElevatorFloorStop_C`) | AWESOME Shop: Personnel Elevator [req: Silica, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Explorer` (`Recipe_Explorer_C`) | MAM (Quartz): The Explorer | — | Unmapped (Needs Fantasy Design) |
| `Hypertube` (`Recipe_PipeHyper_C`) | HUB Milestone: Hypertubes | **Aether-Vane Pneumatic Tube** | Mapped (Tier Match) |
| `Hypertube Branch` (`Recipe_HyperTubeTJunction_C`) | HUB Milestone: Hypertubes | **Aether-Vane Tube Branch** | Mapped (Tier Match) |
| `Hypertube Entrance` (`Recipe_PipeHyperStart_C`) | HUB Milestone: Hypertubes | **Aether-Vane Pneumatic Intake** | Mapped (Tier Match) |
| `Hypertube Floor Hole` (`Recipe_FoundationPassthrough_Hypertube_C`) | AWESOME Shop: Hypertube Floor Hole [req: Hypertubes] | — | Unmapped (Needs Fantasy Design) |
| `Hypertube Junction` (`Recipe_HyperTubeJunction_C`) | HUB Milestone: Hypertubes | **Aether-Vane Tube Junction** | Mapped (Tier Match) |
| `Hypertube Support` (`Recipe_PipeHyperSupport_C`) | HUB Milestone: Hypertubes | **Aether-Vane Tube Support** | Mapped (Tier Match) |
| `Hypertube Wall Hole` (`Recipe_HyperTubeWallHole_C`) | AWESOME Shop: Hypertube Wall Attachments [req: Hypertubes] | — | Unmapped (Needs Fantasy Design) |
| `Hypertube Wall Support` (`Recipe_HyperTubeWallSupport_C`) | AWESOME Shop: Hypertube Wall Attachments [req: Hypertubes] | — | Unmapped (Needs Fantasy Design) |
| `Personnel Elevator` (`Recipe_Elevator_C`) | AWESOME Shop: Personnel Elevator [req: Silica, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Stackable Hypertube Support` (`Recipe_HyperPoleStackable_C`) | HUB Milestone: Hypertubes | **Stackable Pneumatic Support** | Mapped (Tier Match) |

### Architecture, Lighting & Signs (4)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Flood Light Tower` (`Recipe_FloodlightPole_C`) | AWESOME Shop: Flood Lights [req: Quickwire, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Large Billboard` (`Recipe_StandaloneWidgetSign_Huge_C`) | AWESOME Shop: Billboard Set [req: Quartz Crystals, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Small Billboard` (`Recipe_StandaloneWidgetSign_Large_C`) | AWESOME Shop: Billboard Set [req: Quartz Crystals, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |
| `Wall-Mounted Flood Light` (`Recipe_FloodlightWall_C`) | AWESOME Shop: Flood Lights [req: Quickwire, Advanced Steel Production] | — | Unmapped (Needs Fantasy Design) |

---

## Tier 5 — First-Accessed Buildables (16)

### Machines & Production (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Packager` (`Recipe_Packager_C`) | HUB Milestone: Fluid Packaging | **Alchemical Bottler** | Mapped (Tier Match) |
| `Refinery` (`Recipe_OilRefinery_C`) | HUB Milestone: Oil Processing | **Distillation Alembic** | Mapped (Tier Match) |

### Extractors & Miners (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Oil Extractor` (`Recipe_OilPump_C`) | HUB Milestone: Oil Processing | **Ley-Line Extractor** | Mapped (Tier Match) |

### Power Generation & Distribution (6)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Double Wall Outlet Mk.3` (`Recipe_PowerPoleWallDoubleMk3_C`) | AWESOME Shop: Wall Power Outlets Mk.3 [req: Power Poles Mk.3] | — | Unmapped (Needs Fantasy Design) |
| `Fuel-Powered Generator` (`Recipe_GeneratorFuel_C`) | HUB Milestone: Petroleum Power | **Aether Combustion Engine** | Mapped (Tier Match) |
| `Geothermal Generator` (`Recipe_GeneratorGeoThermal_C`) | MAM (Caterium): Geothermal Generator | — | Unmapped (Needs Fantasy Design) |
| `Power Pole Mk.3` (`Recipe_PowerPoleMk3_C`) | MAM (Caterium): Power Poles Mk.3 | **Brass Lightning Pylon** | Mapped (Tier Mismatch — Workflow Tier 4) |
| `Priority Power Switch` (`Recipe_PriorityPowerSwitch_C`) | MAM (Caterium): Priority Power Switch | — | Unmapped (Needs Fantasy Design) |
| `Wall Outlet Mk.3` (`Recipe_PowerPoleWallMk3_C`) | AWESOME Shop: Wall Power Outlets Mk.3 [req: Power Poles Mk.3] | — | Unmapped (Needs Fantasy Design) |

### Conveyors, Belts & Item Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.4` (`Recipe_ConveyorBeltMk4_C`) | HUB Milestone: Logistics Mk.4 | **Mk.4 Runed Brass & Mithril Belt** | Mapped (Tier Mismatch — Workflow Tier 6) |
| `Conveyor Lift Mk.4` (`Recipe_ConveyorLiftMk4_C`) | HUB Milestone: Logistics Mk.4 | **Mk.4 Runed Lift** | Mapped (Tier Mismatch — Workflow Tier 6) |

### Pipelines & Fluid Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Industrial Fluid Buffer` (`Recipe_IndustrialTank_C`) | HUB Milestone: Petroleum Power | **Industrial Glass Cistern** | Mapped (Tier Match) |
| `Valve` (`Recipe_Valve_C`) | HUB Milestone: Oil Processing | **Alchemical Valve** | Mapped (Tier Match) |

### Transportation & Traversal (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Fluid Truck` (`Recipe_FluidTruck_C`) | HUB Milestone: Logistics Mk.4 | — | Unmapped (Needs Fantasy Design) |
| `Fluid Truck Station` (`Recipe_FluidTruckStation_C`) | HUB Milestone: Logistics Mk.4 | — | Unmapped (Needs Fantasy Design) |
| `Truck` (`Recipe_Truck_C`) | HUB Milestone: Logistics Mk.4 | — | Unmapped (Needs Fantasy Design) |

---

## Tier 6 — First-Accessed Buildables (19)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Manufacturer` (`Recipe_ManufacturerMk1_C`) | HUB Milestone: Industrial Manufacturing | **Clockwork Grand Assembler** | Mapped (Tier Mismatch — Workflow Tier 4) |

### Power Generation & Distribution (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Alien Power Augmenter` (`Recipe_AlienPowerBuilding_C`) | MAM (Alien): Power Augmenter | **Void-Rift Nexus** | Mapped (Tier Mismatch — Workflow Tier 9) |

### Conveyors, Belts & Item Logistics (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Programmable Splitter` (`Recipe_ConveyorAttachmentSplitterProgrammable_C`) | MAM (Caterium): Programmable Splitter | — | Unmapped (Needs Fantasy Design) |

### Pipelines & Fluid Logistics (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Clean Pipeline Mk.2` (`Recipe_PipelineMK2_NoIndicator_C`) | AWESOME Shop: Clean Pipeline Mk.2 [req: Pipeline Engineering Mk.2] | — | Unmapped (Needs Fantasy Design) |
| `Pipeline Mk.2` (`Recipe_PipelineMK2_C`) | HUB Milestone: Pipeline Engineering Mk.2 | **Glass-Lined Alchemical Pipe** | Mapped (Tier Mismatch — Workflow Tier 5) |
| `Pipeline Pump Mk.2` (`Recipe_PipelinePumpMK2_C`) | HUB Milestone: Pipeline Engineering Mk.2 | **Alchemical Pump Mk.2** | Mapped (Tier Mismatch — Workflow Tier 5) |

### Storage, Special & Progression (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Blueprint Designer Mk.2` (`Recipe_BlueprintDesigner_Mk2_C`) | HUB Milestone: FICSIT Blueprints Mk.2 | — | Unmapped (Needs Fantasy Design) |
| `Radar Tower` (`Recipe_RadarTower_C`) | MAM (Quartz): Radar Technology | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (11)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Block Signal` (`Recipe_RailroadBlockSignal_C`) | HUB Milestone: Railway Signalling | **Arcane Semaphore Block Signal** | Mapped (Tier Match) |
| `Buffer Stop` (`Recipe_RailroadEndStop_C`) | HUB Milestone: Monorail Train Technology | **Arcane Rail Buffer Stop** | Mapped (Tier Match) |
| `Electric Locomotive` (`Recipe_Locomotive_C`) | HUB Milestone: Monorail Train Technology | **Runed Steam-Rail Locomotive** | Mapped (Tier Match) |
| `Empty Platform` (`Recipe_TrainPlatformEmpty_C`) | HUB Milestone: Monorail Train Technology | **Arcane Empty Platform** | Mapped (Tier Match) |
| `Empty Platform With Catwalk` (`Recipe_TrainPlatformEmpty_02_C`) | HUB Milestone: Monorail Train Technology | **Arcane Platform w/ Catwalk** | Mapped (Tier Match) |
| `Fluid Freight Platform` (`Recipe_TrainDockingStationLiquid_C`) | HUB Milestone: Monorail Train Technology | **Arcane Fluid Freight Platform** | Mapped (Tier Match) |
| `Freight Car` (`Recipe_FreightWagon_C`) | HUB Milestone: Monorail Train Technology | **Runed Freight Car** | Mapped (Tier Match) |
| `Freight Platform` (`Recipe_TrainDockingStation_C`) | HUB Milestone: Monorail Train Technology | **Arcane Freight Platform** | Mapped (Tier Match) |
| `Path Signal` (`Recipe_RailroadPathSignal_C`) | HUB Milestone: Railway Signalling | **Arcane Semaphore Path Signal** | Mapped (Tier Match) |
| `Railway` (`Recipe_RailroadTrack_C`) | HUB Milestone: Monorail Train Technology | **Rune-Etched Iron Rail** | Mapped (Tier Match) |
| `Train Station` (`Recipe_TrainStation_C`) | HUB Milestone: Monorail Train Technology | **Grand Stone & Brass Railway Depot** | Mapped (Tier Match) |

---

## Tier 7 — First-Accessed Buildables (3)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Blender` (`Recipe_Blender_C`) | HUB Milestone: Control System Development | **Pressurized Alchemical Cauldron** | Mapped (Tier Mismatch — Workflow Tier 6) |

### Conveyors, Belts & Item Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.5` (`Recipe_ConveyorBeltMk5_C`) | HUB Milestone: Logistics Mk.5 | **Mk.5 Levitation Stream Belt** | Mapped (Tier Match) |
| `Conveyor Lift Mk.5` (`Recipe_ConveyorLiftMk5_C`) | HUB Milestone: Logistics Mk.5 | **Mk.5 Levitation Lift** | Mapped (Tier Match) |

---

## Tier 8 — First-Accessed Buildables (7)

### Machines & Production (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Particle Accelerator` (`Recipe_HadronCollider_C`) | HUB Milestone: Particle Enrichment | **Runic Resonance Monolith** | Mapped (Tier Mismatch — Workflow Tier 7) |

### Extractors & Miners (3)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Miner Mk.3` (`Recipe_MinerMk3_C`) | HUB Milestone: Leading-Edge Production | — | Unmapped (Needs Fantasy Design) |
| `Resource Well Extractor` (`Recipe_FrackingExtractor_C`) | HUB Milestone: Advanced Aluminum Production | — | Unmapped (Needs Fantasy Design) |
| `Resource Well Pressurizer` (`Recipe_FrackingSmasher_C`) | HUB Milestone: Advanced Aluminum Production | — | Unmapped (Needs Fantasy Design) |

### Power Generation & Distribution (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Nuclear Power Plant` (`Recipe_GeneratorNuclear_C`) | HUB Milestone: Nuclear Power | **Mana Core Reactor** | Mapped (Tier Mismatch — Workflow Tier 7) |

### Transportation & Traversal (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Drone` (`Recipe_DroneTransport_C`) | HUB Milestone: Aeronautical Engineering | **Enchanted Clockwork Owl / Familiar** | Mapped (Tier Mismatch — Workflow Tier 7) |
| `Drone Port` (`Recipe_DroneStation_C`) | HUB Milestone: Aeronautical Engineering | **Arcane Familiar Rookery** | Mapped (Tier Mismatch — Workflow Tier 7) |

---

## Tier 9 — First-Accessed Buildables (7)

### Machines & Production (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Converter` (`Recipe_Converter_C`) | HUB Milestone: Matter Conversion | **Celestial Transmutation Altar** | Mapped (Tier Mismatch — Workflow Tier 8) |
| `Quantum Encoder` (`Recipe_QuantumEncoder_C`) | HUB Milestone: Quantum Encoding | **Arcane Singularity Forge** | Mapped (Tier Match) |

### Conveyors, Belts & Item Logistics (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Conveyor Belt Mk.6` (`Recipe_ConveyorBeltMk6_C`) | HUB Milestone: Peak Efficiency | **Mk.6 Astral Light Conduit** | Mapped (Tier Mismatch — Workflow Tier 8) |
| `Conveyor Lift Mk.6` (`Recipe_ConveyorLiftMk6_C`) | HUB Milestone: Peak Efficiency | **Mk.6 Astral Lift** | Mapped (Tier Mismatch — Workflow Tier 8) |

### Storage, Special & Progression (1)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Blueprint Designer Mk.3` (`Recipe_BlueprintDesigner_Mk3_C`) | HUB Milestone: FICSIT Blueprints Mk.3 | — | Unmapped (Needs Fantasy Design) |

### Transportation & Traversal (2)

| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |
| :--- | :--- | :--- | :--- |
| `Main Portal` (`Recipe_Portal_C`) | HUB Milestone: Spatial Energy Regulation | **Astral Gate (Main)** | Mapped (Tier Mismatch — Workflow Tier 8) |
| `Satellite Portal` (`Recipe_PortalSatellite_C`) | HUB Milestone: Spatial Energy Regulation | **Astral Gate (Satellite)** | Mapped (Tier Mismatch — Workflow Tier 8) |

---

## FantisFactory Workflow Alignment & Gap Summary

### 1. Tier Mismatches Between Vanilla Satisfactory 1.2+ and `TIER_00`–`TIER_09_WORKFLOW.md`

| Vanilla Buildable | Vanilla First-Access | Workflow Doc Tier | FantisFactory Replacement | Notes |
| :--- | :---: | :---: | :--- | :--- |
| **Constructor** (`Recipe_ConstructorMk1_C`) | Tier 0 | Tier 1 | Guild Shaping Mill | Vanilla unlocks Tier 0 HUB Upgrade 3; Workflow places in Step 1.3 |
| **Smelter** (`Recipe_SmelterBasicMk1_C`) | Tier 0 | Tier 1 | Stone Bloomery | Vanilla unlocks Tier 0 HUB Upgrade 2; Workflow places in Step 1.3 |
| **Miner Mk.1** (`Recipe_MinerMk1_C`) | Tier 0 | Tier 1 | Timber-Frame Auger | Vanilla unlocks Tier 0 HUB Upgrade 5; Workflow places in Step 1.3 |
| **Space Elevator** (`Recipe_SpaceElevator_C`) | Tier 0 | Tier 1 | The Spire of Ascension (Phase 1) | Vanilla unlocks Tier 0 HUB Upgrade 6; Workflow places in Step 1.3 |
| **Power Pole Mk.2** (`Recipe_PowerPoleMk2_C`) | Tier 1 | Tier 2 | Reinforced Power Post Mk.2 | Vanilla unlocks Tier 1 MAM Caterium; Workflow places in Step 2.4 |
| **Dimensional Depot Uploader** (`Recipe_CentralStorage_C`) | Tier 3 | Tier 9 | Dimensional Rift Chest | Vanilla unlocks Tier 3 MAM Alien; Workflow places in Milestone 9.2 |
| **Tractor** (`Recipe_Tractor_C`) | Tier 3 | Tier 4 | Steam Tractor / Carriage | Vanilla unlocks Tier 3 Vehicular Transport; Workflow notes in Milestone 4.3 |
| **Power Tower** (`Recipe_PowerTower_C`) | Tier 4 | Tier 7 | Crystal Conduit Pylon | Vanilla unlocks Tier 4; Workflow places in Step 7.4 |
| **Power Pole Mk.3** (`Recipe_PowerPoleMk3_C`) | Tier 5 | Tier 4 | Brass Lightning Pylon | Vanilla unlocks Tier 5 MAM Caterium; Workflow places in Step 4.4 |
| **Conveyor Belt Mk.4** (`Recipe_ConveyorBeltMk4_C`) | Tier 5 | Tier 6 | Mk.4 Runed Brass & Mithril Belt | Vanilla unlocks Tier 5; Workflow places in Milestone 6.3 |
| **Conveyor Lift Mk.4** (`Recipe_ConveyorLiftMk4_C`) | Tier 5 | Tier 6 | Mk.4 Runed Lift | Vanilla unlocks Tier 5; Workflow places in Step 6.4 |
| **Manufacturer** (`Recipe_ManufacturerMk1_C`) | Tier 6 | Tier 4 | Clockwork Grand Assembler | Vanilla unlocks Tier 6; Workflow places in Milestone 4.2 |
| **Alien Power Augmenter** (`Recipe_AlienPowerBuilding_C`) | Tier 6 | Tier 9 | Void-Rift Nexus | Vanilla unlocks Tier 6 MAM Alien; Workflow places in Step 9.3 |
| **Pipeline Mk.2** (`Recipe_PipelineMK2_C`) | Tier 6 | Tier 5 | Glass-Lined Alchemical Pipe | Vanilla unlocks Tier 6; Workflow places in Step 5.4 |
| **Pipeline Pump Mk.2** (`Recipe_PipelinePumpMK2_C`) | Tier 6 | Tier 5 | Alchemical Pump Mk.2 | Vanilla unlocks Tier 6; Workflow places in Step 5.4 |
| **Blender** (`Recipe_Blender_C`) | Tier 7 | Tier 6 | Pressurized Alchemical Cauldron | Vanilla unlocks Tier 7; Workflow places in Milestone 6.2 |
| **Particle Accelerator** (`Recipe_HadronCollider_C`) | Tier 8 | Tier 7 | Runic Resonance Monolith | Vanilla unlocks Tier 8; Workflow places in Step 7.3 |
| **Nuclear Power Plant** (`Recipe_GeneratorNuclear_C`) | Tier 8 | Tier 7 | Mana Core Reactor | Vanilla unlocks Tier 8; Workflow places in Milestone 7.3 |
| **Drone** (`Recipe_DroneTransport_C`) | Tier 8 | Tier 7 | Enchanted Clockwork Owl / Familiar | Vanilla unlocks Tier 8; Workflow places in Milestone 7.2 |
| **Drone Port** (`Recipe_DroneStation_C`) | Tier 8 | Tier 7 | Arcane Familiar Rookery | Vanilla unlocks Tier 8; Workflow places in Milestone 7.2 |
| **Converter** (`Recipe_Converter_C`) | Tier 9 | Tier 8 | Celestial Transmutation Altar | Vanilla unlocks Tier 9; Workflow places in Milestone 8.1 |
| **Conveyor Belt Mk.6** (`Recipe_ConveyorBeltMk6_C`) | Tier 9 | Tier 8 | Mk.6 Astral Light Conduit | Vanilla unlocks Tier 9; Workflow places in Milestone 8.2 |
| **Conveyor Lift Mk.6** (`Recipe_ConveyorLiftMk6_C`) | Tier 9 | Tier 8 | Mk.6 Astral Lift | Vanilla unlocks Tier 9; Workflow places in Step 8.4 |
| **Main Portal** (`Recipe_Portal_C`) | Tier 9 | Tier 8 | Astral Gate (Main) | Vanilla unlocks Tier 9; Workflow places in Milestone 8.3 |
| **Satellite Portal** (`Recipe_PortalSatellite_C`) | Tier 9 | Tier 8 | Astral Gate (Satellite) | Vanilla unlocks Tier 9; Workflow places in Milestone 8.3 |

### 2. Unmapped Functional / Non-Architectural Buildables (58)

| Vanilla Buildable | First-Access Tier | Category | Unlock Source |
| :--- | :---: | :--- | :--- |
| **Equipment Workshop** (`Recipe_Workshop_C`) | Tier 0 | Machines & Production | HUB Milestone: HUB Upgrade 1 |
| **Personal Storage Box** (`Recipe_StoragePlayer_C`) | Tier 1 | Storage, Special & Progression | HUB Milestone: Field Research |
| **Double Wall Outlet Mk.1** (`Recipe_PowerPoleWallDouble_C`) | Tier 2 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.1 |
| **Double Wall Outlet Mk.2** (`Recipe_PowerPoleWallDoubleMk2_C`) | Tier 2 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.2 [req: Power Poles Mk.2] |
| **Wall Outlet Mk.1** (`Recipe_PowerPoleWall_C`) | Tier 2 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.1 |
| **Wall Outlet Mk.2** (`Recipe_PowerPoleWallMk2_C`) | Tier 2 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.2 [req: Power Poles Mk.2] |
| **Conveyor Ceiling Mount** (`Recipe_ConveyorCeilingAttachment_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Ceiling Mount |
| **Conveyor Lift Floor Hole** (`Recipe_FoundationPassthrough_Lift_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Lift Floor Hole |
| **Conveyor Throughput Monitor** (`Recipe_ConveyorMonitor_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Throughput Monitor [req: Crystal Oscillator] |
| **Conveyor Wall Hole** (`Recipe_ConveyorWallHole_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Wall Hole |
| **Conveyor Wall Mount** (`Recipe_ConveyorPoleWall_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Wall Mount |
| **Conveyor Wall x 1** (`Recipe_Wall_Conveyor_8x4_03_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Walls |
| **Conveyor Wall x 2** (`Recipe_Wall_Conveyor_8x4_02_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Walls |
| **Conveyor Wall x 3** (`Recipe_Wall_Conveyor_8x4_01_C`) | Tier 2 | Conveyors, Belts & Item Logistics | AWESOME Shop: Conveyor Walls |
| **Priority Merger** (`Recipe_ConveyorAttachmentMergerPriority_C`) | Tier 2 | Conveyors, Belts & Item Logistics | MAM (Quartz): Material Resonance Screening |
| **Smart Splitter** (`Recipe_ConveyorAttachmentSplitterSmart_C`) | Tier 2 | Conveyors, Belts & Item Logistics | MAM (Caterium): Smart Splitter |
| **Stackable Conveyor Pole** (`Recipe_ConveyorPoleStackable_C`) | Tier 2 | Conveyors, Belts & Item Logistics | HUB Milestone: Logistics Mk.2 |
| **AWESOME Shop** (`Recipe_ResourceSinkShop_C`) | Tier 2 | Storage, Special & Progression | HUB Milestone: Resource Sink Bonus Program |
| **AWESOME Sink** (`Recipe_ResourceSink_C`) | Tier 2 | Storage, Special & Progression | HUB Milestone: Resource Sink Bonus Program |
| **Hazard Storage Box** (`Recipe_StorageHazard_C`) | Tier 2 | Storage, Special & Progression | AWESOME Shop: Hazard Box - Personal Storage Skin |
| **Medical Storage Box** (`Recipe_StorageMedkit_C`) | Tier 2 | Storage, Special & Progression | AWESOME Shop: Medical Box - Personal Storage Skin |
| **Factory Cart™ (Workshop Placeable)** (`Recipe_FactoryCart_C`) | Tier 2 | Transportation & Traversal | AWESOME Shop: FICSIT Factory Cart™ |
| **Ladder** (`Recipe_Ladder_C`) | Tier 2 | Transportation & Traversal | AWESOME Shop: Factory Ladder |
| **Power Switch** (`Recipe_PowerSwitch_C`) | Tier 3 | Power Generation & Distribution | MAM (Caterium): Power Switch |
| **Clean Pipeline Mk.1** (`Recipe_Pipeline_NoIndicator_C`) | Tier 3 | Pipelines & Fluid Logistics | AWESOME Shop: Clean Pipeline Mk.1 [req: Coal Power] |
| **Pipeline Floor Hole** (`Recipe_FoundationPassthrough_Pipe_C`) | Tier 3 | Pipelines & Fluid Logistics | AWESOME Shop: Pipeline Floor Hole [req: Coal Power] |
| **Pipeline Support** (`Recipe_PipeSupport_C`) | Tier 3 | Pipelines & Fluid Logistics | HUB Milestone: Coal Power |
| **Pipeline T-Junction** (`Recipe_PipelineJunction_T_C`) | Tier 3 | Pipelines & Fluid Logistics | HUB Milestone: Coal Power |
| **Pipeline Wall Hole** (`Recipe_PipeSupportWallHole_C`) | Tier 3 | Pipelines & Fluid Logistics | AWESOME Shop: Pipeline Wall Attachments [req: Coal Power] |
| **Pipeline Wall Support** (`Recipe_PipeSupportWall_C`) | Tier 3 | Pipelines & Fluid Logistics | AWESOME Shop: Pipeline Wall Attachments [req: Coal Power] |
| **SPWN** (`Recipe_PortalPotty_C`) | Tier 3 | Storage, Special & Progression | MAM (Alien): SPWN |
| **Truck Station** (`Recipe_TruckStation_C`) | Tier 3 | Transportation & Traversal | HUB Milestone: Vehicular Transport |
| **Power Storage** (`Recipe_PowerStorageMk1_C`) | Tier 4 | Power Generation & Distribution | HUB Milestone: Expanded Power Infrastructure |
| **Power Tower Platform** (`Recipe_PowerTowerPlatform_C`) | Tier 4 | Power Generation & Distribution | HUB Milestone: Expanded Power Infrastructure |
| **Stackable Pipeline Support** (`Recipe_PipeSupportStackable_C`) | Tier 4 | Pipelines & Fluid Logistics | HUB Milestone: Logistics Mk.3 |
| **Blueprint Designer Mk.1** (`Recipe_BlueprintDesigner_C`) | Tier 4 | Storage, Special & Progression | HUB Milestone: FICSIT Blueprints |
| **Industrial Storage Container** (`Recipe_StorageContainerMk2_C`) | Tier 4 | Storage, Special & Progression | HUB Milestone: Logistics Mk.3 |
| **Elevator Floor Stop** (`Recipe_ElevatorFloorStop_C`) | Tier 4 | Transportation & Traversal | AWESOME Shop: Personnel Elevator [req: Silica, Advanced Steel Production] |
| **Explorer** (`Recipe_Explorer_C`) | Tier 4 | Transportation & Traversal | MAM (Quartz): The Explorer |
| **Hypertube Floor Hole** (`Recipe_FoundationPassthrough_Hypertube_C`) | Tier 4 | Transportation & Traversal | AWESOME Shop: Hypertube Floor Hole [req: Hypertubes] |
| **Hypertube Wall Hole** (`Recipe_HyperTubeWallHole_C`) | Tier 4 | Transportation & Traversal | AWESOME Shop: Hypertube Wall Attachments [req: Hypertubes] |
| **Hypertube Wall Support** (`Recipe_HyperTubeWallSupport_C`) | Tier 4 | Transportation & Traversal | AWESOME Shop: Hypertube Wall Attachments [req: Hypertubes] |
| **Personnel Elevator** (`Recipe_Elevator_C`) | Tier 4 | Transportation & Traversal | AWESOME Shop: Personnel Elevator [req: Silica, Advanced Steel Production] |
| **Double Wall Outlet Mk.3** (`Recipe_PowerPoleWallDoubleMk3_C`) | Tier 5 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.3 [req: Power Poles Mk.3] |
| **Geothermal Generator** (`Recipe_GeneratorGeoThermal_C`) | Tier 5 | Power Generation & Distribution | MAM (Caterium): Geothermal Generator |
| **Priority Power Switch** (`Recipe_PriorityPowerSwitch_C`) | Tier 5 | Power Generation & Distribution | MAM (Caterium): Priority Power Switch |
| **Wall Outlet Mk.3** (`Recipe_PowerPoleWallMk3_C`) | Tier 5 | Power Generation & Distribution | AWESOME Shop: Wall Power Outlets Mk.3 [req: Power Poles Mk.3] |
| **Fluid Truck** (`Recipe_FluidTruck_C`) | Tier 5 | Transportation & Traversal | HUB Milestone: Logistics Mk.4 |
| **Fluid Truck Station** (`Recipe_FluidTruckStation_C`) | Tier 5 | Transportation & Traversal | HUB Milestone: Logistics Mk.4 |
| **Truck** (`Recipe_Truck_C`) | Tier 5 | Transportation & Traversal | HUB Milestone: Logistics Mk.4 |
| **Programmable Splitter** (`Recipe_ConveyorAttachmentSplitterProgrammable_C`) | Tier 6 | Conveyors, Belts & Item Logistics | MAM (Caterium): Programmable Splitter |
| **Clean Pipeline Mk.2** (`Recipe_PipelineMK2_NoIndicator_C`) | Tier 6 | Pipelines & Fluid Logistics | AWESOME Shop: Clean Pipeline Mk.2 [req: Pipeline Engineering Mk.2] |
| **Blueprint Designer Mk.2** (`Recipe_BlueprintDesigner_Mk2_C`) | Tier 6 | Storage, Special & Progression | HUB Milestone: FICSIT Blueprints Mk.2 |
| **Radar Tower** (`Recipe_RadarTower_C`) | Tier 6 | Storage, Special & Progression | MAM (Quartz): Radar Technology |
| **Miner Mk.3** (`Recipe_MinerMk3_C`) | Tier 8 | Extractors & Miners | HUB Milestone: Leading-Edge Production |
| **Resource Well Extractor** (`Recipe_FrackingExtractor_C`) | Tier 8 | Extractors & Miners | HUB Milestone: Advanced Aluminum Production |
| **Resource Well Pressurizer** (`Recipe_FrackingSmasher_C`) | Tier 8 | Extractors & Miners | HUB Milestone: Advanced Aluminum Production |
| **Blueprint Designer Mk.3** (`Recipe_BlueprintDesigner_Mk3_C`) | Tier 9 | Storage, Special & Progression | HUB Milestone: FICSIT Blueprints Mk.3 |

### 3. Appendices

- **Unmapped Architecture, Lighting & Signs (136):** Mostly AWESOME Shop cosmetic/structural packs unlocked at Tier 2+ (Foundations/Half-Foundations/Ramps/Roofs/Walls/Windows/Doors/Gates/Railings/Catwalks/Walkways/Pillars/Beams/Ladders/Signs/Flood & Street Lights/Wall Power Outlets) — these can be reskinned via shared medieval Timber, Dressed Stone, Brass, and Runed Mithril material kits.
- **Customizer Material Variants Covered via Phase 3 Table (252):** Concrete, Asphalt (Basalt Cobblestone), Coated Concrete (Burnished Marble Flagstone), Grip Metal (Riveted Iron Decking), Steel Wall/Roof (Iron-Clad Bastion & Patina Copper), and Glass architectural finish variants (`CBG_*`) — tracked across all 14 `MaterialDesc_*` sets in [`docs/customizer_material_sets.json`](customizer_material_sets.json) and `FantisCustomizerMaterialsGenerated.inl`.
- **Seasonal FICSMAS Buildables Excluded (8):** FICSMAS Candy Cane, FICSMAS Snow Cannon, FICSMAS Snow Dispenser, FICSMAS Snowman, FICSMAS Gift Tree, FICSMAS Decoration, Giant FICSMAS Tree, FICSMAS Power Light.
