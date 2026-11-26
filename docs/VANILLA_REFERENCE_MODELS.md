# FantisFactory — Vanilla Satisfactory Reference Models & Specs

> [!CAUTION]
> **Copyright & Clean-Room Rule:** Files under `assets/reference_models/` are extracted locally from your own Satisfactory installation (`Coffee Stain Studios` copyright) for **Blender scale/silhouette reference only**. `assets/reference_models/` is gitignored — never commit these meshes or copy them into `FantisFactory/Content/`.

---

## 1. Extraction Summary

- **Total `.glb` Meshes Extracted (`Buildable` + `Equipment` + `Resource`):** **862** (`0.58 GB` under `assets/reference_models/raw_glbs/`)
- **Equipment Meshes Linked (`by_category/equipment/`):** **104**
- **Resource & Part Meshes Linked (`by_category/resources/`):** **146**
- **Blueprint Specs & Connector Coordinates Dumped:** **609** (`docs/vanilla_buildable_specs.json`)
- **Registry Buildables Matched to Extracted `.glb`s:** **260 / 282**

| Tier | Matched / Total Registry Buildables | Reference Folder |
| :--- | :---: | :--- |
| **Tier 0** | 14 / 14 | `assets/reference_models/by_tier/tier00/` |
| **Tier 1** | 15 / 15 | `assets/reference_models/by_tier/tier01/` |
| **Tier 2** | 119 / 133 | `assets/reference_models/by_tier/tier02/` |
| **Tier 3** | 35 / 43 | `assets/reference_models/by_tier/tier03/` |
| **Tier 4** | 25 / 25 | `assets/reference_models/by_tier/tier04/` |
| **Tier 5** | 16 / 16 | `assets/reference_models/by_tier/tier05/` |
| **Tier 6** | 19 / 19 | `assets/reference_models/by_tier/tier06/` |
| **Tier 7** | 3 / 3 | `assets/reference_models/by_tier/tier07/` |
| **Tier 8** | 7 / 7 | `assets/reference_models/by_tier/tier08/` |
| **Tier 9** | 7 / 7 | `assets/reference_models/by_tier/tier09/` |

---

## 2. Verified Tier 0–2 Functional Dimensions & Connector Counts

| Tier | Buildable | Mesh Size (`X × Y × Z` m) | Triangles | Conveyor / Pipe / Power Ports | Reference `.glb` |
| :---: | :--- | :--- | :---: | :---: | :--- |
| Tier 0 | **Biomass Burner** | `8.33 × 7.52 × 6.72` | 34,738 | 1 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/GeneratorBiomass/Mesh/GeneratorBiomass_static.glb` |
| Tier 0 | **Constructor** | `7.57 × 9.63 × 7.22` | 21,831 | 2 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConstructorMk1/Mesh/ConstructorMk1_static.glb` |
| Tier 0 | **Conveyor Belt Mk.1** | `2.00 × 1.78 × 0.28` | 708 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Mesh/SM_ConveyorBelt_Mk1.glb` |
| Tier 0 | **Conveyor Pole** | `0.90 × 1.79 × 2.90` | 1,224 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorPole/Mesh/SM_ConveyorPole_02.glb` |
| Tier 0 | **Crafting Bench** | `6.09 × 3.75 × 3.02` | 13,057 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/WorkBench/Mesh/Workbench_static.glb` |
| Tier 0 | **Equipment Workshop** | `9.86 × 5.43 × 5.36` | 51,817 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/Workshop/Mesh/SM_WorkShop.glb` |
| Tier 0 | **Miner Mk.1** | `6.63 × 14.28 × 19.98` | 38,540 | 1 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/MinerMK1/Mesh/MinerMk1_static.glb` |
| Tier 0 | **Portable Miner (Workshop Placeable)** | `1.95 × 2.05 × 2.07` | 31,862 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Equipment/PortableMiner/Mesh/SK_PortableMiner_01.glb` |
| Tier 0 | **Power Line** | `1.00 × 0.09 × 0.08` | 110 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerLine/Mesh/PowerLine_static.glb` |
| Tier 0 | **Power Pole Mk.1** | `0.81 × 0.81 × 8.00` | 1,756 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleMk1/Mesh/SM_PowerPole_Mk1.glb` |
| Tier 0 | **Smelter** | `4.74 × 9.04 × 5.25` | 11,559 | 2 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/SmelterMk1/Mesh/SmelterMk1_static.glb` |
| Tier 0 | **Space Elevator** | `48.46 × 53.06 × 8.59` | 65,652 | 6 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/SpaceElevator/Mesh/SpaceElevator.glb` |
| Tier 0 | **Storage Container** | `4.98 × 10.27 × 4.34` | 18,239 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/StorageContainerMk1/Mesh/StorageContainerMk1_static.glb` |
| Tier 0 | **The HUB** | `17.66 × 23.85 × 15.15` | 79,355 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/TradingPost/Mesh/SK_Tradingpost.glb` |
| Tier 1 | **Conveyor Lift Mk.1** | `2.13 × 2.16 × 2.90` | 3,557 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Mesh/SM_ConveyorLift_Bottom_01.glb` |
| Tier 1 | **Conveyor Merger** | `4.56 × 2.55 × 2.71` | 11,700 | 4 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/CA_Merger/Mesh/ConveyorAttachmentMerger_static.glb` |
| Tier 1 | **Conveyor Splitter** | `4.51 × 2.43 × 2.62` | 7,452 | 4 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/CA_Splitter/Mesh/ConveyorAttachmentSplitter_static.glb` |
| Tier 1 | **Lookout Tower** | `8.18 × 8.14 × 23.92` | 15,124 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/LookoutTower/Mesh/SM_LookOutTower_01.glb` |
| Tier 1 | **MAM** | `8.33 × 4.61 × 4.62` | 40,318 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/Mam/Mesh/SM_Mam_02.glb` |
| Tier 1 | **Personal Storage Box** | `1.53 × 1.00 × 0.78` | 4,004 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/StoragePlayer/Mesh/StoragePlayer_static.glb` |
| Tier 1 | **Power Pole Mk.2** | `0.92 × 0.92 × 8.59` | 2,556 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleMk2/Mesh/SM_PowerPole_Mk2.glb` |
| Tier 2 | **AWESOME Shop** | `2.92 × 4.86 × 4.97` | 10,627 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ResourceSinkShop/Mesh/SM_ResourceSinkShop_01.glb` |
| Tier 2 | **AWESOME Sink** | `14.45 × 13.05 × 23.44` | 30,704 | 1 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ResourceSink/Mesh/SM_ResourceSink.glb` |
| Tier 2 | **Assembler** | `9.59 × 14.52 × 8.50` | 44,505 | 3 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/AssemblerMk1/Mesh/AssemblerMk1_static.glb` |
| Tier 2 | **Conveyor Belt Mk.2** | `2.00 × 1.78 × 0.28` | 708 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Mesh/SM_ConveyorBelt_Mk1.glb` |
| Tier 2 | **Conveyor Ceiling Mount** | `2.00 × 0.90 × 2.50` | 988 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorPoleWall/Mesh/SM_CeilingConveyorAttachment_01.glb` |
| Tier 2 | **Conveyor Lift Floor Hole** | `2.28 × 2.28 × 0.51` | 178 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorFloorHole/Mesh/SM_FloorHole_01.glb` |
| Tier 2 | **Conveyor Lift Mk.2** | `0.65 × 1.78 × 2.20` | 460 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Mesh/ConveyorLiftMid_Mk2_static_LOD0.glb` |
| Tier 2 | **Conveyor Throughput Monitor** | `1.50 × 2.28 × 0.81` | 948 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorThroughputDisplay/Mesh/SM_ThroughputDisplay_01.glb` |
| Tier 2 | **Conveyor Wall Hole** | `1.23 × 2.41 × 2.21` | 1,336 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Building/ConveyorHole/SM_ConveyorWallHole.glb` |
| Tier 2 | **Conveyor Wall Mount** | `2.77 × 0.90 × 0.95` | 846 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorPoleWall/Mesh/SM_CPWall.glb` |
| Tier 2 | **Conveyor Wall x 1** | `2.79 × 8.00 × 4.02` | 1,402 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Building/Wall/Mesh/Wall_Conveyor_8x4_04.glb` |
| Tier 2 | **Conveyor Wall x 2** | `2.79 × 8.00 × 4.02` | 1,402 | 2 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Building/Wall/Mesh/Wall_Conveyor_8x4_04.glb` |
| Tier 2 | **Conveyor Wall x 3** | `2.79 × 8.00 × 4.02` | 1,402 | 3 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Building/Wall/Mesh/Wall_Conveyor_8x4_04.glb` |
| Tier 2 | **Double Wall Outlet Mk.1** | `2.00 × 0.57 × 0.57` | 2,304 | 0 / 0 / 2 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Mesh/SM_PowerPoleWallDouble_MK1.glb` |
| Tier 2 | **Double Wall Outlet Mk.2** | `2.00 × 0.69 × 0.69` | 2,812 | 0 / 0 / 2 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Mesh/SM_PowerPoleWallDouble_MK2.glb` |
| Tier 2 | **Factory Cart™ (Workshop Placeable)** | `1.21 × 0.94 × 1.52` | 12,126 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Vehicle/Golfcart/Mesh/SK_Golfcart_01.glb` |
| Tier 2 | **Hazard Storage Box** | `1.53 × 1.00 × 0.78` | 4,004 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/StoragePlayer/Mesh/StoragePlayer_static.glb` |
| Tier 2 | **Jump Pad** | `5.05 × 5.21 × 1.87` | 5,059 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/JumpPad/Mesh/SM_JumpPad_01.glb` |
| Tier 2 | **Ladder** | `0.78 × 0.12 × 2.81` | 288 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Building/Ladder/Mesh/SM_Ladder_2m_01.glb` |
| Tier 2 | **Medical Storage Box** | `1.53 × 1.00 × 0.78` | 4,004 | 0 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/StoragePlayer/Mesh/StoragePlayer_static.glb` |
| Tier 2 | **Priority Merger** | `4.13 × 4.13 × 3.13` | 7,043 | 4 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/CA_MergerPriority/Mesh/SM_PriorityMerger_01.glb` |
| Tier 2 | **Smart Splitter** | `4.13 × 4.13 × 3.01` | 9,472 | 4 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/CA_SplitterSmart/Mesh/SM_SplitterSmart_01.glb` |
| Tier 2 | **Stackable Conveyor Pole** | `0.86 × 2.49 × 3.17` | 1,176 | 1 / 0 / 0 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Mesh/ConveyorPoleMulti_01_static.glb` |
| Tier 2 | **U-Jelly Landing Pad** | `9.49 × 10.81 × 6.08` | 8,334 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/LandingPad/Mesh/LandingPad_static.glb` |
| Tier 2 | **Wall Outlet Mk.1** | `0.90 × 0.57 × 0.57` | 1,152 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleWall/Mesh/SM_PowerPoleWall_MK1.glb` |
| Tier 2 | **Wall Outlet Mk.2** | `0.90 × 0.69 × 0.69` | 1,406 | 0 / 0 / 1 | `assets/reference_models/raw_glbs/FactoryGame/Content/FactoryGame/Buildable/Factory/PowerPoleWall/Mesh/SM_PowerPoleWall_MK2.glb` |

---

## 3. Daily Modeling & Re-Extraction Commands

```bash
# Spawn a Blender modeling file with the vanilla wireframe reference inside Reference_NonExport:
blender --background --python tools/blender_ue_toolkit.py -- \
  load-ref assets/reference_models/by_tier/tier00/Machines_Production/Smelter/SmelterMk1_static.glb \
  assets/blender/tier01/SM_StoneBloomery.blend

# Re-export any single vanilla asset WITH its original materials & textures if needed for study:
./tools/extract_vanilla_models.sh --filter SmelterMk1 --with-materials
```
