#!/usr/bin/env python3
"""
Extract every player-placeable buildable from Satisfactory's CommunityResources/Docs/en-US.json,
compute the exact earliest Tier (0-9) at which it is first accessed via a fixed-point progression
DAG solver, categorize it, and cross-reference against FantisFactory's TIER_00..TIER_09_WORKFLOW.md.

Outputs:
  - docs/tier_buildables_registry.json
  - docs/TIER_BUILDABLES_REGISTRY.md
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_JSON = Path(
    "/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/CommunityResources/Docs/en-US.json"
)
OUT_JSON = REPO_ROOT / "docs" / "tier_buildables_registry.json"
OUT_MD = REPO_ROOT / "docs" / "TIER_BUILDABLES_REGISTRY.md"

CATEGORY_ORDER = [
    "Machines & Production",
    "Extractors & Miners",
    "Power Generation & Distribution",
    "Conveyors, Belts & Item Logistics",
    "Pipelines & Fluid Logistics",
    "Storage, Special & Progression",
    "Transportation & Traversal",
    "Architecture, Lighting & Signs",
]

MACHINE_TIER_OVERRIDE: dict[str, int] = {
    "BP_WorkBenchComponent_C": 0,
    "BP_WorkshopComponent_C": 0,
    "Build_AutomatedWorkBench_C": 0,
}

# Raw resources gatherable in the world before specialized fluid/gas extractors.
WORLD_GATHERABLE_ITEMS: dict[str, int] = {
    "Desc_OreIron_C": 0,
    "Desc_OreCopper_C": 0,
    "Desc_Stone_C": 0,
    "Desc_Wood_C": 0,
    "Desc_Leaves_C": 0,
    "Desc_Mycelia_C": 0,
    "Desc_Coal_C": 0,
    "Desc_OreGold_C": 0,
    "Desc_RawQuartz_C": 0,
    "Desc_Sulfur_C": 0,
    "Desc_OreBauxite_C": 0,
    "Desc_OreUranium_C": 0,
    "Desc_SAM_C": 0,
    "Desc_WAT1_C": 0,  # Somersloop
    "Desc_WAT2_C": 0,  # Mercer Sphere
    "Desc_Crystal_C": 0,
    "Desc_Crystal_mk2_C": 0,
    "Desc_Crystal_mk3_C": 0,
    "Desc_Berry_C": 0,
    "Desc_Nut_C": 0,
    "Desc_Shroom_C": 0,
    "Desc_HogParts_C": 0,
    "Desc_SpitterParts_C": 0,
    "Desc_HatcherParts_C": 0,
    "Desc_StingerParts_C": 0,
    "Desc_HardDrive_C": 0,
    "Desc_Water_C": 3,
    "Desc_LiquidOil_C": 5,
    "Desc_NitrogenGas_C": 8,
}

# Maps BuildGun recipe ClassName -> (Fantasy Replacement Name, Workflow Tier or None, Notes)
FANTIS_WORKFLOW_MAP: dict[str, tuple[str, int | None, str]] = {
    # Tier 0 workflow
    "Recipe_TradingPost_C": ("The Keep / Outpost Camp", 0, "HUB replacement"),
    "Recipe_WorkBench_C": ("Stone Workbench", 0, "Craft Bench"),
    "Recipe_PortableMiner_C": ("Primitive Hand-Crank / Pit Miner", 0, "HUB Upgrade 5 / Equipment Workshop"),
    "Recipe_GeneratorBiomass_Automated_C": ("Hearth Burner", 0, "HUB Upgrade 2"),
    "Recipe_ConveyorBeltMk1_C": ("Mk.1 Wooden Roller Belt", 0, "HUB Upgrade 4"),
    "Recipe_PowerPoleMk1_C": ("Timber Power Post", 0, "HUB Upgrade 2"),
    "Recipe_PowerLine_C": ("Hemp/Copper Power Line", 0, "HUB Upgrade 2"),
    "Recipe_StorageContainerMk1_C": ("Timber Storage Chest", 0, "HUB Upgrade 3"),
    "Recipe_ConveyorPole_C": ("Wooden Conveyor Support (implicit with Mk.1 Belt)", 0, "Grouped with Mk.1 Belt"),
    # Tier 1 workflow
    "Recipe_SmelterBasicMk1_C": ("Stone Bloomery", 1, "Vanilla unlocks Tier 0 HUB Upgrade 2; Workflow places in Step 1.3"),
    "Recipe_ConstructorMk1_C": ("Guild Shaping Mill", 1, "Vanilla unlocks Tier 0 HUB Upgrade 3; Workflow places in Step 1.3"),
    "Recipe_MinerMk1_C": ("Timber-Frame Auger", 1, "Vanilla unlocks Tier 0 HUB Upgrade 5; Workflow places in Step 1.3"),
    "Recipe_SpaceElevator_C": ("The Spire of Ascension (Phase 1)", 1, "Vanilla unlocks Tier 0 HUB Upgrade 6; Workflow places in Step 1.3"),
    "Recipe_ConveyorLiftMk1_C": ("Mk.1 Wooden Bucket Lift", 1, "Milestone 1.2"),
    "Recipe_ConveyorAttachmentSplitter_C": ("Timber Splitter", 1, "Milestone 1.2"),
    "Recipe_ConveyorAttachmentMerger_C": ("Timber Merger", 1, "Milestone 1.2"),
    "Recipe_LookoutTower_C": ("Wooden Lookout Tower", 1, "Milestone 1.1"),
    "Recipe_Mam_C": ("Scholar's Study / Alchemist's Desk", 1, "Milestone 1.3"),
    "Recipe_Foundation_8x1_01_C": ("Timber Foundation (1m)", 1, "Tier 0 HUB 4 & Milestone 1.1"),
    "Recipe_Foundation_8x2_01_C": ("Timber Foundation (2m)", 1, "Tier 0 HUB 4 & Milestone 1.1"),
    "Recipe_Foundation_8x4_01_C": ("Timber Foundation (4m)", 1, "Tier 0 HUB 4 & Milestone 1.1"),
    "Recipe_Ramp_8x1_01_C": ("Timber Ramp (1m)", 1, "Milestone 1.1"),
    "Recipe_Ramp_8x2_01_C": ("Timber Ramp (2m)", 1, "Milestone 1.1"),
    "Recipe_Ramp_8x4_01_C": ("Timber Ramp (4m)", 1, "Milestone 1.1"),
    "Recipe_Wall_8x4_01_C": ("Palisade Wall (4m)", 1, "Tier 0 HUB 4 & Milestone 1.1"),
    "Recipe_Wall_Orange_8x1_C": ("Palisade Wall (1m)", 1, "Tier 0 HUB 4 & Milestone 1.1"),
    # Tier 2 workflow
    "Recipe_AssemblerMk1_C": ("Cobble & Gear Mason", 2, "Milestone 2.1"),
    "Recipe_JumpPadAdjustable_C": ("Heavy Stone Jump Pad (Catapult)", 2, "Step 2.3"),
    "Recipe_UJellyLandingPad_C": ("Haystack / Feather Gel Landing", 2, "Step 2.3"),
    "Recipe_ConveyorBeltMk2_C": ("Mk.2 Riveted Iron Belt", 2, "Step 2.4"),
    "Recipe_ConveyorLiftMk2_C": ("Mk.2 Iron Chain Lift", 2, "Step 2.4"),
    "Recipe_PowerPoleMk2_C": ("Reinforced Power Post Mk.2", 2, "Vanilla unlocks Tier 1 MAM Caterium; Workflow places in Step 2.4"),
    # Tier 3 workflow
    "Recipe_SmelterMk1_C": ("Brass & Crucible Foundry", 3, "Milestone 3.2"),
    "Recipe_WaterPump_C": ("Water Wheel / Archimedean Pump", 3, "Milestone 3.1"),
    "Recipe_GeneratorCoal_C": ("Steam Boiler & Turbine", 3, "Milestone 3.1"),
    "Recipe_Pipeline_C": ("Tarnished Copper Fluid Pipe", 3, "Milestone 3.1"),
    "Recipe_PipelineJunction_Cross_C": ("Brass Pipe Junction", 3, "Step 3.4"),
    "Recipe_PipelinePump_C": ("Clockwork Pump", 3, "Step 3.4"),
    "Recipe_PipeStorageTank_C": ("Stone Cistern", 3, "Milestone 3.3"),
    "Recipe_Tractor_C": ("Steam Tractor / Carriage", 4, "Vanilla unlocks Tier 3 Vehicular Transport; Workflow notes in Milestone 4.3"),
    # Tier 4 workflow
    "Recipe_MinerMk2_C": ("Deep-Core Drill", 4, "Step 4.3"),
    "Recipe_PipeHyper_C": ("Aether-Vane Pneumatic Tube", 4, "Milestone 4.3"),
    "Recipe_PipeHyperStart_C": ("Aether-Vane Pneumatic Intake", 4, "Milestone 4.3"),
    "Recipe_PipeHyperSupport_C": ("Aether-Vane Tube Support", 4, "Milestone 4.3"),
    "Recipe_HyperTubeJunction_C": ("Aether-Vane Tube Junction", 4, "Milestone 4.3"),
    "Recipe_HyperTubeTJunction_C": ("Aether-Vane Tube Branch", 4, "Milestone 4.3"),
    "Recipe_HyperPoleStackable_C": ("Stackable Pneumatic Support", 4, "Milestone 4.3"),
    "Recipe_ConveyorBeltMk3_C": ("Mk.3 Clockwork Track Belt", 4, "Step 4.4"),
    "Recipe_ConveyorLiftMk3_C": ("Mk.3 Clockwork Lift", 4, "Step 4.4"),
    "Recipe_PowerPoleMk3_C": ("Brass Lightning Pylon", 4, "Vanilla unlocks Tier 5 MAM Caterium; Workflow places in Step 4.4"),
    "Recipe_ManufacturerMk1_C": ("Clockwork Grand Assembler", 4, "Vanilla unlocks Tier 6; Workflow places in Milestone 4.2"),
    # Tier 5 workflow
    "Recipe_OilRefinery_C": ("Distillation Alembic", 5, "Milestone 5.1"),
    "Recipe_OilPump_C": ("Ley-Line Extractor", 5, "Milestone 5.1"),
    "Recipe_GeneratorFuel_C": ("Aether Combustion Engine", 5, "Milestone 5.2"),
    "Recipe_Packager_C": ("Alchemical Bottler", 5, "Milestone 5.2"),
    "Recipe_PipelineMK2_C": ("Glass-Lined Alchemical Pipe", 5, "Vanilla unlocks Tier 6; Workflow places in Step 5.4"),
    "Recipe_IndustrialTank_C": ("Industrial Glass Cistern", 5, "Step 5.4"),
    "Recipe_Valve_C": ("Alchemical Valve", 5, "Step 5.4"),
    "Recipe_PipelinePumpMK2_C": ("Alchemical Pump Mk.2", 5, "Vanilla unlocks Tier 6; Workflow places in Step 5.4"),
    # Tier 6 workflow
    "Recipe_Blender_C": ("Pressurized Alchemical Cauldron", 6, "Vanilla unlocks Tier 7; Workflow places in Milestone 6.2"),
    "Recipe_Locomotive_C": ("Runed Steam-Rail Locomotive", 6, "Milestone 6.3"),
    "Recipe_FreightWagon_C": ("Runed Freight Car", 6, "Milestone 6.3"),
    "Recipe_RailroadTrack_C": ("Rune-Etched Iron Rail", 6, "Milestone 6.3"),
    "Recipe_TrainStation_C": ("Grand Stone & Brass Railway Depot", 6, "Milestone 6.3"),
    "Recipe_TrainDockingStation_C": ("Arcane Freight Platform", 6, "Milestone 6.3"),
    "Recipe_TrainDockingStationLiquid_C": ("Arcane Fluid Freight Platform", 6, "Milestone 6.3"),
    "Recipe_TrainPlatformEmpty_C": ("Arcane Empty Platform", 6, "Milestone 6.3"),
    "Recipe_TrainPlatformEmpty_02_C": ("Arcane Platform w/ Catwalk", 6, "Milestone 6.3"),
    "Recipe_RailroadEndStop_C": ("Arcane Rail Buffer Stop", 6, "Milestone 6.3"),
    "Recipe_RailroadBlockSignal_C": ("Arcane Semaphore Block Signal", 6, "Step 6.4"),
    "Recipe_RailroadPathSignal_C": ("Arcane Semaphore Path Signal", 6, "Step 6.4"),
    "Recipe_ConveyorBeltMk4_C": ("Mk.4 Runed Brass & Mithril Belt", 6, "Vanilla unlocks Tier 5; Workflow places in Milestone 6.3"),
    "Recipe_ConveyorLiftMk4_C": ("Mk.4 Runed Lift", 6, "Vanilla unlocks Tier 5; Workflow places in Step 6.4"),
    # Tier 7 workflow
    "Recipe_GeneratorNuclear_C": ("Mana Core Reactor", 7, "Vanilla unlocks Tier 8; Workflow places in Milestone 7.3"),
    "Recipe_DroneStation_C": ("Arcane Familiar Rookery", 7, "Vanilla unlocks Tier 8; Workflow places in Milestone 7.2"),
    "Recipe_DroneTransport_C": ("Enchanted Clockwork Owl / Familiar", 7, "Vanilla unlocks Tier 8; Workflow places in Milestone 7.2"),
    "Recipe_HadronCollider_C": ("Runic Resonance Monolith", 7, "Vanilla unlocks Tier 8; Workflow places in Step 7.3"),
    "Recipe_ConveyorBeltMk5_C": ("Mk.5 Levitation Stream Belt", 7, "Milestone 7.1"),
    "Recipe_ConveyorLiftMk5_C": ("Mk.5 Levitation Lift", 7, "Step 7.4"),
    "Recipe_PowerTower_C": ("Crystal Conduit Pylon", 7, "Vanilla unlocks Tier 4; Workflow places in Step 7.4"),
    # Tier 8 workflow
    "Recipe_Converter_C": ("Celestial Transmutation Altar", 8, "Vanilla unlocks Tier 9; Workflow places in Milestone 8.1"),
    "Recipe_Portal_C": ("Astral Gate (Main)", 8, "Vanilla unlocks Tier 9; Workflow places in Milestone 8.3"),
    "Recipe_PortalSatellite_C": ("Astral Gate (Satellite)", 8, "Vanilla unlocks Tier 9; Workflow places in Milestone 8.3"),
    "Recipe_ConveyorBeltMk6_C": ("Mk.6 Astral Light Conduit", 8, "Vanilla unlocks Tier 9; Workflow places in Milestone 8.2"),
    "Recipe_ConveyorLiftMk6_C": ("Mk.6 Astral Lift", 8, "Vanilla unlocks Tier 9; Workflow places in Step 8.4"),
    # Tier 9 workflow
    "Recipe_QuantumEncoder_C": ("Arcane Singularity Forge", 9, "Milestone 9.1"),
    "Recipe_AlienPowerBuilding_C": ("Void-Rift Nexus", 9, "Vanilla unlocks Tier 6 MAM Alien; Workflow places in Step 9.3"),
    "Recipe_CentralStorage_C": ("Dimensional Rift Chest", 9, "Vanilla unlocks Tier 3 MAM Alien; Workflow places in Milestone 9.2"),
}


def load_docs(path: Path) -> list[dict[str, Any]]:
    raw = path.read_bytes()
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return json.loads(raw.decode(encoding))


def parse_item_amounts(field: str) -> list[tuple[str, int]]:
    return [
        (m.group(1), int(m.group(2)))
        for m in re.finditer(r"\.([A-Za-z0-9_]+_C)'.*?Amount=(\d+)", field or "")
    ]


def parse_class_refs(field: str) -> list[str]:
    return re.findall(r"\.([A-Za-z0-9_-]+_C)", field or "")


def classify_buildable(recipe_cn: str, display_name: str, native_class: str) -> str:
    n = display_name.lower()
    rcn = recipe_cn.lower()
    nc = native_class.lower()

    if any(
        k in rcn
        for k in (
            "miner",
            "waterpump",
            "oilpump",
            "fracking",
        )
    ):
        return "Extractors & Miners"

    if any(
        k in rcn
        for k in (
            "smelter",
            "constructor",
            "assembler",
            "manufacturer",
            "oilrefinery",
            "packager",
            "blender",
            "hadroncollider",
            "converter",
            "quantumencoder",
            "workbench",
            "workshop",
            "mam",
        )
    ):
        return "Machines & Production"

    if (
        "power" in rcn
        or "generator" in rcn
        or "alienpowerbuilding" in rcn
        or "lightcontrol" in rcn
    ):
        return "Power Generation & Distribution"

    if any(
        k in rcn
        for k in (
            "conveyor",
            "wall_conveyor",
        )
    ) or "conveyor" in nc or "conveyor" in n:
        return "Conveyors, Belts & Item Logistics"

    if any(
        k in rcn
        for k in (
            "pipeline",
            "pipesupport",
            "pipestoragetank",
            "industrialtank",
            "valve",
        )
    ) or "pipeline" in n:
        return "Pipelines & Fluid Logistics"

    if any(
        k in rcn
        for k in (
            "tradingpost",
            "spaceelevator",
            "storage",
            "centralstorage",
            "resourcesink",
            "blueprintdesigner",
            "radartower",
            "portalpotty",
        )
    ):
        return "Storage, Special & Progression"

    if any(
        k in rcn
        for k in (
            "tractor",
            "truck",
            "explorer",
            "factorycart",
            "goldencart",
            "cyberwagon",
            "locomotive",
            "freightwagon",
            "railroad",
            "train",
            "drone",
            "hyper",
            "jumppad",
            "ujelly",
            "portal",
            "elevator",
            "ladder",
            "lookouttower",
        )
    ):
        return "Transportation & Traversal"

    if any(k in n for k in ("sign", "light", "billboard", "rail", "catwalk", "walkway")):
        return "Architecture, Lighting & Signs"

    return "Architecture, Lighting & Signs"


def main() -> int:
    groups = load_docs(DOCS_JSON)

    schematics: dict[str, dict[str, Any]] = {}
    recipes: dict[str, dict[str, Any]] = {}
    buildables: dict[str, tuple[str, dict[str, Any]]] = {}
    items: dict[str, tuple[str, dict[str, Any]]] = {}

    for g in groups:
        nc = g.get("NativeClass", "").split(".")[-1].rstrip("'")
        for c in g.get("Classes", []):
            cn = c.get("ClassName", "")
            if nc == "FGSchematic":
                schematics[cn] = c
            elif nc == "FGRecipe":
                recipes[cn] = c
            elif "FGBuildable" in nc:
                buildables[cn] = (nc, c)
            else:
                items[cn] = (nc, c)

    # Map recipe ClassName -> list of unlocking schematics (excluding Discontinued/Alternate/FICSMAS)
    recipe_unlocks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for scn, s in schematics.items():
        stype = s.get("mType", "")
        sname = s.get("mDisplayName", "")
        if "Discontinued" in sname or "XMas" in scn:
            continue
        if stype == "EST_Alternate":
            continue
        for u in s.get("mUnlocks", []):
            recs = u.get("mRecipes", "")
            if recs:
                for rcn in parse_class_refs(recs):
                    recipe_unlocks[rcn].append(s)

    # Fixed-point item & machine tier propagation
    item_tier: dict[str, int] = dict(WORLD_GATHERABLE_ITEMS)
    machine_tier: dict[str, int] = dict(MACHINE_TIER_OVERRIDE)

    # Track HUB base tiers of buildable machines directly
    for scn, s in schematics.items():
        stype = s.get("mType", "")
        if stype not in ("EST_Tutorial", "EST_Milestone") and scn != "Schematic_StartingRecipes_C":
            continue
        stier = 0 if scn == "Schematic_StartingRecipes_C" else int(s.get("mTechTier", 0))
        for u in s.get("mUnlocks", []):
            for rcn in parse_class_refs(u.get("mRecipes", "")):
                r = recipes.get(rcn)
                if not r:
                    continue
                for prod_cn, _ in parse_item_amounts(r.get("mProduct", "")):
                    # Map recipe name / product name to buildable class if applicable
                    b_guess = rcn.replace("Recipe_", "Build_")
                    if b_guess in buildables:
                        machine_tier[b_guess] = min(machine_tier.get(b_guess, 99), stier)
                    # Special Vanilla naming divergences
                    alias = {
                        "Recipe_SmelterBasicMk1_C": "Build_SmelterMk1_C",
                        "Recipe_SmelterMk1_C": "Build_FoundryMk1_C",
                        "Recipe_GeneratorBiomass_Automated_C": "Build_GeneratorBiomass_Automated_C",
                    }.get(rcn)
                    if alias:
                        machine_tier[alias] = min(machine_tier.get(alias, 99), stier)
                    if "BuildGun" not in r.get("mProducedIn", ""):
                        continue
                    item_tier[prod_cn] = min(item_tier.get(prod_cn, 99), stier)

    # Known exact recipe->machine overrides where recipe name differs from Build_ class
    machine_tier.setdefault("Build_SmelterMk1_C", 0)
    machine_tier.setdefault("Build_ConstructorMk1_C", 0)
    machine_tier.setdefault("Build_AssemblerMk1_C", 2)
    machine_tier.setdefault("Build_FoundryMk1_C", 3)
    machine_tier.setdefault("Build_OilRefinery_C", 5)
    machine_tier.setdefault("Build_Packager_C", 5)
    machine_tier.setdefault("Build_ManufacturerMk1_C", 6)
    machine_tier.setdefault("Build_Blender_C", 7)
    machine_tier.setdefault("Build_HadronCollider_C", 8)
    machine_tier.setdefault("Build_Converter_C", 9)
    machine_tier.setdefault("Build_QuantumEncoder_C", 9)

    def schematic_base_tier(s: dict[str, Any]) -> int | None:
        scn = s.get("ClassName", "")
        stype = s.get("mType", "")
        if scn == "Schematic_StartingRecipes_C":
            return 0
        if stype in ("EST_Tutorial", "EST_Milestone"):
            return int(s.get("mTechTier", 0))
        if stype == "EST_MAM":
            t = 1  # MAM unlocks at Tier 1 (Schematic_1-3_C)
            for item_cn, _ in parse_item_amounts(s.get("mCost", "")):
                if item_cn not in item_tier:
                    return None
                t = max(t, item_tier[item_cn])
            for dep_scn in parse_class_refs(str(s.get("mSchematicDependencies", ""))):
                dep = schematics.get(dep_scn)
                if dep:
                    dt = schematic_base_tier(dep)
                    if dt is None:
                        return None
                    t = max(t, dt)
            return t
        if stype == "EST_ResourceSink":
            t = 2  # AWESOME Shop unlocks at Tier 2 (Schematic_2-5_C)
            for dep_scn in parse_class_refs(str(s.get("mSchematicDependencies", ""))):
                dep = schematics.get(dep_scn)
                if dep:
                    dt = schematic_base_tier(dep)
                    if dt is None:
                        return None
                    t = max(t, dt)
            return t
        return None

    # Fixed-point iteration for all non-BuildGun item recipes
    for _ in range(25):
        changed = False
        for rcn, r in recipes.items():
            if "BuildGun" in r.get("mProducedIn", ""):
                continue
            schs = [
                s
                for s in recipe_unlocks.get(rcn, [])
                if s.get("mType") in ("EST_Tutorial", "EST_Milestone", "EST_MAM")
                or s.get("ClassName") == "Schematic_StartingRecipes_C"
            ]
            if not schs:
                continue
            sch_tiers = [t for s in schs if (t := schematic_base_tier(s)) is not None]
            if not sch_tiers:
                continue
            min_sch_t = min(sch_tiers)

            prods_in = parse_class_refs(r.get("mProducedIn", ""))
            mach_tiers = [machine_tier[m] for m in prods_in if m in machine_tier]
            if not mach_tiers:
                continue
            min_mach_t = min(mach_tiers)

            ings = parse_item_amounts(r.get("mIngredients", ""))
            if any(ic not in item_tier for ic, _ in ings):
                continue
            ing_t = max((item_tier[ic] for ic, _ in ings), default=0)

            cand_t = max(min_sch_t, min_mach_t, ing_t)
            for prod_cn, _ in parse_item_amounts(r.get("mProduct", "")):
                if cand_t < item_tier.get(prod_cn, 99):
                    item_tier[prod_cn] = cand_t
                    changed = True
        if not changed:
            break

    # Collect all player-placeable buildables
    records: list[dict[str, Any]] = []
    ficsmas_records: list[dict[str, Any]] = []
    customizer_count = 0

    for rcn, r in sorted(recipes.items()):
        prod_in = r.get("mProducedIn", "")
        is_workshop_placeable = rcn in ("Recipe_PortableMiner_C", "Recipe_FactoryCart_C")
        if "BuildGun" not in prod_in and not is_workshop_placeable:
            continue
        if rcn.startswith("Recipe_VehiclePath_"):
            continue

        # Check all schematics unlocking this recipe (including XMas / CBG for classification)
        all_unlocking = []
        for scn, s in schematics.items():
            for u in s.get("mUnlocks", []):
                if rcn in parse_class_refs(u.get("mRecipes", "")):
                    all_unlocking.append(s)

        if not all_unlocking:
            continue

        # Exclude Save Compatibility legacy items & CBG customizer material variants
        if all(s.get("ClassName") == "Schematic_SaveCompatibility_C" for s in all_unlocking):
            continue
        if all(s.get("ClassName", "").startswith("CBG_") for s in all_unlocking):
            customizer_count += 1
            continue
        if all("XMas" in s.get("ClassName", "") for s in all_unlocking):
            ficsmas_records.append(
                {
                    "recipe": rcn,
                    "display_name": r.get("mDisplayName", rcn),
                    "schematic": all_unlocking[0].get("mDisplayName", ""),
                }
            )
            continue

        # Determine earliest schematic and effective first-access tier
        candidates: list[tuple[int, dict[str, Any], str]] = []
        ings = parse_item_amounts(r.get("mIngredients", ""))
        build_ing_tier = max((item_tier.get(ic, 99) for ic, _ in ings), default=0)

        for s in all_unlocking:
            scn = s.get("ClassName", "")
            stype = s.get("mType", "")
            if "Discontinued" in s.get("mDisplayName", "") or "XMas" in scn or scn.startswith("CBG_"):
                continue
            if stype == "EST_Alternate" or scn == "Schematic_SaveCompatibility_C":
                continue

            base_t = schematic_base_tier(s)
            if base_t is None:
                continue

            eff_t = max(base_t, build_ing_tier) if stype in ("EST_MAM", "EST_ResourceSink") else base_t

            reason = ""
            if scn == "Schematic_StartingRecipes_C":
                reason = "Starting Blueprint (Tier 0)"
            elif stype in ("EST_Tutorial", "EST_Milestone"):
                reason = f"HUB Milestone: {s.get('mDisplayName', scn)}"
            elif stype == "EST_MAM":
                branch = "Alien" if "Alien" in scn else ("Caterium" if "Caterium" in scn else ("Quartz" if "Quartz" in scn else "MAM"))
                reason = f"MAM ({branch}): {s.get('mDisplayName', scn)}"
            elif stype == "EST_ResourceSink":
                deps = [schematics[d].get("mDisplayName", d) for d in parse_class_refs(str(s.get("mSchematicDependencies", ""))) if d in schematics]
                dep_txt = f" [req: {', '.join(deps)}]" if deps else ""
                reason = f"AWESOME Shop: {s.get('mDisplayName', scn)}{dep_txt}"

            candidates.append((eff_t, s, reason))

        if not candidates:
            continue

        candidates.sort(key=lambda x: (x[0], 0 if x[1].get("mType") in ("EST_Tutorial", "EST_Milestone") else 1, x[1].get("ClassName", "")))
        first_tier, best_sch, reason = candidates[0]

        prod_refs = parse_item_amounts(r.get("mProduct", ""))
        prod_cn = prod_refs[0][0] if prod_refs else ""
        disp_name = r.get("mDisplayName") or prod_cn
        if is_workshop_placeable:
            disp_name = f"{disp_name} (Workshop Placeable)"

        # Infer native buildable class if present
        build_cn = rcn.replace("Recipe_", "Build_")
        nc_name = buildables[build_cn][0] if build_cn in buildables else "FGBuildable"

        cat = classify_buildable(rcn, disp_name, nc_name)

        # Cross-reference with FantisFactory workflow docs
        wf_entry = FANTIS_WORKFLOW_MAP.get(rcn)
        if wf_entry:
            ff_name, wf_tier, wf_note = wf_entry
            if wf_tier == first_tier:
                wf_status = "Mapped (Tier Match)"
            else:
                wf_status = f"Mapped (Tier Mismatch — Workflow Tier {wf_tier})"
        else:
            ff_name = "—"
            wf_tier = None
            wf_note = ""
            wf_status = "Unmapped (Needs Fantasy Design)"

        records.append(
            {
                "tier": first_tier,
                "category": cat,
                "display_name": disp_name,
                "recipe_class": rcn,
                "product_class": prod_cn,
                "unlock_source": best_sch.get("mType", ""),
                "unlock_schematic": best_sch.get("ClassName", ""),
                "unlock_reason": reason,
                "build_cost": [{"item": ic, "amount": amt} for ic, amt in ings],
                "fantis_replacement": ff_name,
                "fantis_workflow_tier": wf_tier,
                "fantis_status": wf_status,
                "fantis_notes": wf_note,
            }
        )

    records.sort(key=lambda x: (x["tier"], CATEGORY_ORDER.index(x["category"]), x["display_name"]))

    # Save JSON
    OUT_JSON.write_text(
        json.dumps(
            {
                "source_docs": str(DOCS_JSON),
                "total_buildables": len(records),
                "customizer_material_variants_excluded": customizer_count,
                "ficsmas_seasonal_excluded": len(ficsmas_records),
                "buildables": records,
                "ficsmas_appendix": ficsmas_records,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Render Markdown Report
    lines: list[str] = [
        "# FantisFactory — Master Tier-by-Tier Buildables Registry (Satisfactory 1.2+)",
        "",
        "Exhaustive inventory of every player-placeable buildable extracted from Satisfactory `CL517554` (`CommunityResources/Docs/en-US.json`), grouped strictly by the **earliest Tier (`0–9`) where it is first accessed** (accounting for HUB Milestones, MAM research cost/recipe chains, and AWESOME Shop dependencies), then categorized by functional role and cross-referenced against [`TIER_00_WORKFLOW.md`](TIER_00_WORKFLOW.md)–[`TIER_09_WORKFLOW.md`](TIER_09_WORKFLOW.md).",
        "",
        f"- **Total Functional & Architectural Buildables Indexed:** **{len(records)}** *(plus {customizer_count} Customizer Material Variants & {len(ficsmas_records)} Seasonal FICSMAS items in appendices)*",
        "- **Machine-Readable Catalog:** [`docs/tier_buildables_registry.json`](tier_buildables_registry.json)",
        "- **Generator Script:** [`tools/generate_buildables_registry.py`](../tools/generate_buildables_registry.py)",
        "",
        "---",
        "",
        "## Summary Counts by First-Accessed Tier",
        "",
        "| Tier | Total Buildables | HUB / Starting | MAM Research | AWESOME Shop | Mapped (Match) | Mapped (Tier Mismatch) | Unmapped |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for t in range(10):
        t_recs = [r for r in records if r["tier"] == t]
        hub_c = sum(1 for r in t_recs if r["unlock_source"] in ("EST_Tutorial", "EST_Milestone", "EST_Custom"))
        mam_c = sum(1 for r in t_recs if r["unlock_source"] == "EST_MAM")
        shop_c = sum(1 for r in t_recs if r["unlock_source"] == "EST_ResourceSink")
        m_ok = sum(1 for r in t_recs if r["fantis_status"] == "Mapped (Tier Match)")
        m_mis = sum(1 for r in t_recs if r["fantis_status"].startswith("Mapped (Tier Mismatch"))
        unm = sum(1 for r in t_recs if r["fantis_status"].startswith("Unmapped"))
        lines.append(
            f"| **Tier {t}** | **{len(t_recs)}** | {hub_c} | {mam_c} | {shop_c} | {m_ok} | {m_mis} | {unm} |"
        )

    lines.extend(["", "---", ""])

    for t in range(10):
        t_recs = [r for r in records if r["tier"] == t]
        lines.append(f"## Tier {t} — First-Accessed Buildables ({len(t_recs)})")
        lines.append("")

        for cat in CATEGORY_ORDER:
            c_recs = [r for r in t_recs if r["category"] == cat]
            if not c_recs:
                continue
            lines.append(f"### {cat} ({len(c_recs)})")
            lines.append("")
            lines.append("| Vanilla Buildable | Unlock Source / Requirement | FantisFactory Replacement | Workflow Status |")
            lines.append("| :--- | :--- | :--- | :--- |")
            for r in c_recs:
                ff = r["fantis_replacement"]
                if r["fantis_notes"] and ff != "—":
                    ff_disp = f"**{ff}**"
                else:
                    ff_disp = ff
                lines.append(
                    f"| `{r['display_name']}` (`{r['recipe_class']}`) | {r['unlock_reason']} | {ff_disp} | {r['fantis_status']} |"
                )
            lines.append("")

        lines.extend(["---", ""])

    # Tier Alignment & Gap Summary
    mismatches = [r for r in records if r["fantis_status"].startswith("Mapped (Tier Mismatch")]
    lines.extend([
        "## FantisFactory Workflow Alignment & Gap Summary",
        "",
        "### 1. Tier Mismatches Between Vanilla Satisfactory 1.2+ and `TIER_00`–`TIER_09_WORKFLOW.md`",
        "",
        "| Vanilla Buildable | Vanilla First-Access | Workflow Doc Tier | FantisFactory Replacement | Notes |",
        "| :--- | :---: | :---: | :--- | :--- |",
    ])
    for r in mismatches:
        lines.append(
            f"| **{r['display_name']}** (`{r['recipe_class']}`) | Tier {r['tier']} | Tier {r['fantis_workflow_tier']} | {r['fantis_replacement']} | {r['fantis_notes']} |"
        )

    # Highlight unmapped non-architecture / core functional buildables
    unmapped_core = [
        r for r in records
        if r["fantis_status"].startswith("Unmapped") and r["category"] != "Architecture, Lighting & Signs"
    ]
    unmapped_arch = [
        r for r in records
        if r["fantis_status"].startswith("Unmapped") and r["category"] == "Architecture, Lighting & Signs"
    ]

    lines.extend([
        "",
        f"### 2. Unmapped Functional / Non-Architectural Buildables ({len(unmapped_core)})",
        "",
        "| Vanilla Buildable | First-Access Tier | Category | Unlock Source |",
        "| :--- | :---: | :--- | :--- |",
    ])
    for r in unmapped_core:
        lines.append(
            f"| **{r['display_name']}** (`{r['recipe_class']}`) | Tier {r['tier']} | {r['category']} | {r['unlock_reason']} |"
        )

    lines.extend([
        "",
        "### 3. Appendices",
        "",
        f"- **Unmapped Architecture, Lighting & Signs ({len(unmapped_arch)}):** Mostly AWESOME Shop cosmetic/structural packs unlocked at Tier 2+ (Foundations/Half-Foundations/Ramps/Roofs/Walls/Windows/Doors/Gates/Railings/Catwalks/Walkways/Pillars/Beams/Ladders/Signs/Flood & Street Lights/Wall Power Outlets) — these can be reskinned via shared medieval Timber, Dressed Stone, Brass, and Runed Mithril material kits.",
        f"- **Customizer Material Variants Excluded ({customizer_count}):** Concrete, Asphalt, Coated Concrete, Grip Metal, and Steel foundation/wall/roof skin variants (`CBG_*`).",
        f"- **Seasonal FICSMAS Buildables Excluded ({len(ficsmas_records)}):** " + ", ".join(x["display_name"] for x in ficsmas_records) + ".",
        "",
    ])

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {OUT_MD.relative_to(REPO_ROOT)} ({len(records)} buildables)")
    print(f"Generated {OUT_JSON.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
