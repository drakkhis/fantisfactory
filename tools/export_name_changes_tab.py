#!/usr/bin/env python3
"""Extract all FantisFactory vanilla-to-fantasy name changes and prepare the Name_Changes Google Sheet tab."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
EN_US_PATH = Path("/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/CommunityResources/Docs/en-US.json")
SHOP_COV_PATH = REPO_ROOT / "docs" / "AWESOME_SHOP_COVERAGE.json"
REGISTRY_PATH = REPO_ROOT / "docs" / "tier_buildables_registry.json"
CUSTOMIZER_SETS_PATH = REPO_ROOT / "docs" / "customizer_material_sets.json"
LORE_GLOSSARY_PATH = REPO_ROOT / "docs" / "narrative" / "LORE_GLOSSARY.md"
PROG_CPP_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisProgressionContent.cpp"
UI_CORE_H_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Public" / "UI" / "FantisUIThemeCore.h"

OUT_JSON_PATH = REPO_ROOT / "docs" / "NAME_CHANGES_GLOSSARY.json"
OUT_CSV_PATH = REPO_ROOT / "docs" / "NAME_CHANGES_GLOSSARY.csv"
BUILD_DIR = REPO_ROOT / "build" / "arrogant_slices"
OPS_NAME_CHANGES_PATH = BUILD_DIR / "ops_name_changes.json"
RESIZE_RAW_PATH = BUILD_DIR / "name_changes_resize_raw.json"
FORMAT_RAW_PATH = BUILD_DIR / "name_changes_format_raw.json"

CATEGORY_ORDER = [
    "World & Lore Terms",
    "Resources & Parts",
    "Equipment & Tools",
    "Buildings & Machines",
    "Logistics & Power",
    "Vehicles & World Props",
    "Onboarding",
    "Milestones (Tiers 1–9)",
    "MAM / Scholar's Study",
    "Alternate Recipes",
    "AWESOME Shop",
    "Customizer & Cosmetics",
    "UI & Console Labels",
    "New FantisFactory Additions",
]
CAT_RANK = {c: i for i, c in enumerate(CATEGORY_ORDER)}

# Explicit vanilla display names for classes not present in Satisfactory's exported CommunityResources/Docs/en-US.json
VANILLA_OVERRIDES: dict[str, str] = {
    # Vehicles & crash/drop actors
    "BP_Locomotive_C": "Electric Locomotive",
    "BP_FreightWagon_C": "Freight Car",
    "BP_Tractor_C": "Tractor",
    "BP_Explorer_C": "Explorer",
    "BP_DroneTransport_C": "Drone",
    "BP_StartingPod_C": "Drop Pod",
    "BP_DropPod_C": "Drop Pod (Crash Site)",
    "DropPodDebris": "Drop Pod Debris",
    # Schematics & MAM trees missing from en-US.json
    "Schematic_5-1-1_C": "Oil Processing (Alternate)",
    "Schematic_5-4-1_C": "Fluid Packaging (Alternate)",
    "Schematic_5-5-1_C": "Fuel Power (Alternate)",
    "Schematic_7-1-1_C": "Bauxite Refinement (Alternate)",
    "Schematic_7-4-1_C": "Aeronautical Engineering (Alternate)",
    "Schematic_8-2-1_C": "Advanced Aluminum Production (Alternate)",
    "Schematic_8-5-1_C": "Particle Enrichment (Alternate)",
    "Schematic_9-1-1_C": "Matter Conversion (Alternate)",
    "Schematic_2-2_C": "Obstacle Clearing",
    "Schematic_Alternate_InventorySlots1_C": "Alternate: Inflated Pocket Dimension",
    "Schematic_Alternate_InventorySlots2_C": "Alternate: Additional Hand Slot / Pocket Dimension",
    "Schematic_Alternate_TurboBlendFuel_C": "Alternate: Turbo Blend Fuel",
    "BPD_ResearchTree_Caterium_C": "Caterium (MAM Research Tree)",
    "BPD_ResearchTree_Quartz_C": "Quartz (MAM Research Tree)",
    "BPD_ResearchTree_Sulfur_C": "Sulfur (MAM Research Tree)",
    "BPD_ResearchTree_Mycelia_C": "Mycelia (MAM Research Tree)",
    "BPD_ResearchTree_Nutrients_C": "Nutrients (MAM Research Tree)",
    "BPD_ResearchTree_PowerSlugs_C": "Power Slugs (MAM Research Tree)",
    "BPD_ResearchTree_AlienOrganisms_C": "Alien Organisms (MAM Research Tree)",
    "BPD_ResearchTree_AlienTechnology_C": "Alien Technology (MAM Research Tree)",
    "BPD_ResearchTree_AlienTech_C": "Alien Technology (MAM Research Tree)",
    "BPD_ResearchTree_XMas_C": "FICSMAS Holiday Event (MAM Research Tree)",
    "BPD_ResearchTree_HardDrive_C": "Hard Drives (MAM Research Tree)",
    "Research_HardDrive_0_C": "Hard Drives",
    "Research_Caterium_6_2_C": "Power Poles Mk.3",
    "Research_Sulfur_compactedCoal_C": "Compacted Coal",
    "Research_Alien_Ficsmas_C": "FICSMAS Wonder",
    # HUB & Buildables missing from en-US.json
    "Desc_HUBParts_C": "HUB Parts",
    "Desc_ResourceSinkCoupon_C": "FICSIT Coupon",
    "Desc_HardDrive_C": "Hard Drive",
    "Desc_VehiclePath_Explorer_C": "Explorer Vehicle Path",
    "Desc_VehiclePath_Truck_C": "Truck Vehicle Path",
    "Desc_UraniumPellet_C": "Uranium Pellet",
    "Build_WorkBenchIntegrated_C": "Crafting Bench (HUB)",
    "Build_GeneratorIntegratedBiomass_C": "Biomass Burner (HUB)",
    "Build_ConveyorAttachmentSplitterLift_C": "Conveyor Splitter (Floor-Hole / Lift)",
    "Build_ConveyorAttachmentMergerLift_C": "Conveyor Merger (Floor-Hole / Lift)",
    "Build_ConveyorAttachmentSplitterSmartLift_C": "Smart Splitter (Lift)",
    "Build_ConveyorAttachmentMergerPriorityLift_C": "Priority Merger (Lift)",
    "Build_ConveyorAttachmentSplitterProgrammableLift_C": "Programmable Splitter (Lift)",
    "Build_StorageIntegrated_C": "Personal Storage Box (HUB)",
    "Build_HubTerminal_C": "HUB Terminal",
    "BP_ChristmasCalendar_C": "FICSMAS Advent Calendar",
    "Build_FenceRamp_8x1_R_C": "Industrial Railing (Sloped 1m Right)",
    "Build_FenceRamp_8x1_L_C": "Industrial Railing (Sloped 1m Left)",
    "Build_FenceRamp_8x2_R_C": "Industrial Railing (Sloped 2m Right)",
    "Build_FenceRamp_8x2_L_C": "Industrial Railing (Sloped 2m Left)",
    "Build_FenceRamp_8x4_R_C": "Industrial Railing (Sloped 4m Right)",
    "Build_FenceRamp_8x4_L_C": "Industrial Railing (Sloped 4m Left)",
    "Build_SM_RailingRamp_8x1_01_C": "Modern Railing (Sloped 1m)",
    "Build_SM_RailingRamp_8x2_01_C": "Modern Railing (Sloped 2m)",
    "Build_SM_RailingRamp_8x4_01_C": "Modern Railing (Sloped 4m)",
    # Recipes with N/A or internal-only names in en-US.json
    "Recipe_Biomass_Leaves_C": "Biomass (Leaves)",
    "Recipe_Biomass_Wood_C": "Biomass (Wood)",
    "Recipe_Biomass_Mycelia_C": "Biomass (Mycelia)",
    "Recipe_Biomass_AlienProtein_C": "Biomass (Alien Protein)",
    "Recipe_Protein_Hog_C": "Hog Protein",
    "Recipe_Protein_Spitter_C": "Spitter Protein",
    "Recipe_Protein_Stinger_C": "Stinger Protein",
    "Recipe_Protein_Crab_C": "Hatcher Protein",
    "Recipe_PowerCrystalShard_1_C": "Power Shard (1)",
    "Recipe_PowerCrystalShard_2_C": "Power Shard (2)",
    "Recipe_PowerCrystalShard_3_C": "Power Shard (5)",
    "Recipe_PureCateriumIngot_C": "Alternate: Pure Caterium Ingot",
    "Recipe_CrystalOscillator_C": "Crystal Oscillator",
    # Onboarding step labels
    "OS_EquipXenoZapper_C": "Equip the Xeno-Zapper",
    "OS_DismantleDropPod_C": "Dismantle the Drop Pod",
    "OS_PickupIronOre_C": "Gather Iron Ore",
    "OS_BuildHUB_C": "Build the HUB",
    "OS_HUB_Upgrade1_C": "HUB Upgrade 1",
    "OS_HUB_Upgrade2_C": "HUB Upgrade 2",
    "OS_HUB_Upgrade3_C": "HUB Upgrade 3",
    "OS_HUB_Upgrade4_C": "HUB Upgrade 4",
    "OS_HUB_Upgrade5_C": "HUB Upgrade 5",
    "OS_OnboardingComplete_C": "Onboarding Complete",
    "OS_BuildHub_C": "Build the HUB",
    "OS_HubUpgrade1_C": "HUB Upgrade 1",
    "OS_HubUpgrade2_C": "HUB Upgrade 2",
    "OS_HubUpgrade3_C": "HUB Upgrade 3",
    "OS_HubUpgrade4_C": "HUB Upgrade 4",
    "OS_HubUpgrade5_C": "HUB Upgrade 5",
    "OS_HubUpgrade6_C": "HUB Upgrade 6",
    # Shop Categories & Subcategories (SC_RSS_*)
    "SC_RSS_Architecture_C": "Architecture",
    "SC_RSS_Customizer_C": "Customizer",
    "SC_RSS_FoundationPatterns_C": "Patterns",
    "SC_RSS_CarbonSteelPaintFinish_C": "Paint Finishes",
    "SC_RSS_Foundations_C": "Foundations",
    "SC_RSS_Walls_C": "Walls",
    "SC_RSS_Management_C": "Management",
    "SC_RSS_Parts_C": "Parts",
    "SC_RSS_Equipment_C": "Equipment",
    "SC_RSS_Equipment2_C": "Equipment (Subcategory)",
    "SC_RSS_Organisation_C": "Organisation",
    "SC_RSS_Organization_C": "Organization",
    "SC_RSS_StandardParts_C": "Standard Parts",
    "SC_RSS_Electronics_C": "Electronics",
    "SC_RSS_Biomass_C": "Biomass",
    "SC_RSS_Minerals_C": "Minerals",
    "SC_RSS_IndustrialParts_C": "Industrial Parts",
    "SC_RSS_Pioneering_C": "Pioneering",
    "SC_RSS_Massage-2ABb_C": "MASSAGE-2(AB)b Statues",
    "SC_RSS_FoundationMaterials_C": "Foundation Materials",
    "SC_RSS_WallMaterials_C": "Wall Materials",
    "SC_RSS_RoofMaterials_C": "Roof Materials",
    "SC_RSS_Storage_C": "Storage",
    "SC_RSS_Containers_C": "Containers",
    "SC_RSS_Structural_C": "Structural",
    "SC_RSS_Traversal_C": "Traversal",
    "SC_RSS_Lighting_C": "Lighting",
    "SC_RSS_HyperTube_C": "Hypertube",
    "SC_RSS_Accessories_C": "Accessories",
    "SC_RSS_Boombox_C": "Boom Box Tapes",
    "SC_RSS_Special_C": "Special",
    "SC_RSS_WallSupports_C": "Wall Supports",
    "SC_RSS_Supports_C": "Supports",
    "SC_RSS_Signs_C": "Signs",
    "SC_RSS_Lights_C": "Lights",
    "SC_RSS_Beams_C": "Beams",
    "SC_RSS_Walkways_C": "Walkways",
    "SC_RSS_Pillars_C": "Pillars",
    "SC_RSS_Railings_C": "Railings",
    "SC_RSS_Roofs_C": "Roofs",
    "SC_RSS_Floors_C": "Floors",
    "SC_RSS_Attachments_C": "Attachments",
    "SC_RSS_WallAttachments_C": "Wall Attachments",
    "SC_RSS_Conveyors_C": "Conveyors",
    "SC_RSS_Pipelines_C": "Pipelines",
    "SC_RSS_Hypertubes_C": "Hypertubes",
    "SC_RSS_Power_C": "Power",
    "SC_RSS_Ammunition_C": "Ammunition",
    "SC_RSS_BoomBox_C": "Boom Box Tapes",
    "SC_RSS_Vehicles_C": "Vehicles",
    "SC_RSS_Statues_C": "Statues",
    "SC_RSS_Custom_C": "Customizer Materials",
    "SC_RSS_Concrete_C": "Concrete Finishes",
    "SC_RSS_FICSIT_C": "FICSIT",
    "SC_RSS_Steel_C": "Steel",
    "SC_RSS_QuarterPipes_C": "Quarter Pipes",
    "SC_RSS_Ramps_C": "Ramps",
    "SC_RSS_InvertedRamps_C": "Inverted Ramps",
    "SC_RSS_Stairs_C": "Stairs",
    "SC_RSS_Windows_C": "Windows",
    "SC_RSS_Doors_C": "Doors",
    "SC_RSS_Other_C": "Other",
    # Customizer categories & subcategories
    "CC_Swatch_C": "Colors (Customizer Tab)",
    "CC_Material_C": "Materials (Customizer Tab)",
    "CC_Pattern_C": "Patterns (Customizer Tab)",
    "CC_Skin_C": "Skins (Customizer Tab)",
    "CSC_Swatch_Default_C": "Regular (Default Colors)",
    "CSC_Swatch_Regular_C": "Regular Swatches",
    "CSC_Swatch_Custom_C": "Custom Swatch",
    "CSC_FinishRegular_C": "Paint Finishes",
    "CSC_Material_Foundations_C": "Foundation Materials",
    "CSC_Material_Walls_C": "Wall Materials",
    "CSC_Material_Roofs_C": "Roof Materials",
    "CSC_Pattern_Default_C": "Pattern Remover",
    "CSC_Pattern_Arrows_C": "Arrows (Patterns)",
    "CSC_Pattern_Lines_C": "Lines (Patterns)",
    "CSC_Pattern_Paths_C": "Pathways (Patterns)",
    "CSC_Pattern_Zones_C": "Zones (Patterns)",
    "CSC_Pattern_Numbers_C": "Numbers (Patterns)",
    "CSC_Pattern_Icons_C": "Icons (Patterns)",
    "CSC_Pattern_Images_C": "Images (Patterns)",
    "CSC_Pattern_Info_C": "Signage / Info (Patterns)",
    "CSC_SkinTest_C": "Seasonal Skins",
    # Customizer Finishes
    "PaintFinishDesc_Default_C": "Default Paint Finish",
    "PaintFinishDesc_Unpainted_C": "Unpainted Finish",
    "PaintFinishDesc_UnPainted_C": "Unpainted Finish",
    "PaintFinishDesc_Matte_C": "Matte Paint Finish",
    "PaintFinishDesc_Shiny_C": "Shiny Paint Finish",
    "PaintFinishDesc_Copper_C": "Copper Finish",
    "PaintFinishDesc_Caterium_C": "Caterium Finish",
    "PaintFinishDesc_Chrome_C": "Chrome Finish",
    "PaintFinishDesc_CarbonSteel_C": "Carbon Steel Finish",
    "PaintFinishDesc_Concrete_C": "Concrete Finish",
    "PaintFinishDesc_Polymer_C": "Polymer Finish",
    # Customizer Swatches
    "SwatchDesc_Custom_C": "Custom Swatch",
    "SwatchDesc_Slot0_C": "FICSIT Factory Swatch",
    "SwatchDesc_Slot16_C": "FICSIT Foundation Swatch",
    "SwatchDesc_FoundationOverride_C": "Foundation Default Swatch",
    "SwatchDesc_Slot17_C": "FICSIT Pipeline Swatch",
    "SwatchDesc_Concrete_C": "Concrete Structure Swatch",
    "SwatchDesc_ProjectAssembly_C": "Project Assembly / Space Elevator Swatch",
    **{f"SwatchDesc_Slot{i}_C": f"Color Swatch {i}" for i in range(1, 21) if i not in (16, 17)},
    # Misc Shop / Descriptors
    "ResourceSink_GoldenCart_C": "Factory Cart (Golden)",
    "ResourceSink_BoomBox_C": "Boom Box",
    "BP_EquipmentDescriptorBuildGun_C": "Build Gun",
    "BP_EquipmentDescriptorObjectScanner_C": "Object Scanner",
    "BP_EquipmentDescriptorResourceScanner_C": "Resource Scanner",
    "BP_EquipmentDescriptorStunSpear_C": "Xeno-Basher",
    "BP_EquipmentDescriptorShockShank_C": "Xeno-Zapper",
    "BP_EquipmentDescriptorChainsaw_C": "Chainsaw",
    "BP_EquipmentDescriptorJetPack_C": "Jetpack",
    "BP_EquipmentDescriptorHoverPack_C": "Hoverpack",
    "BP_EquipmentDescriptorHazmatSuit_C": "Hazmat Suit",
    "BP_EquipmentDescriptorGasmask_C": "Gas Mask",
    "BP_EquipmentDescriptorZipline_C": "Zipline",
    "BP_EquipmentDescriptorParachute_C": "Parachute",
    "BP_EquipmentDescriptorPortableMiner_C": "Portable Miner",
    "BP_EquipmentDescriptorJumpingStilts_C": "Blade Runners",
    "BP_EquipmentDescriptorCandyCane_C": "Candy Cane Basher",
    "BP_EquipmentDescriptorSnowballProjectile_C": "Snowball",
    "BP_EquipmentDescriptorCup_C": "FICSIT Coffee Cup",
    "BP_EquipmentDescriptorCupGold_C": "'Employee of the Planet' Cup",
    "Desc_Chainsaw_C": "Chainsaw",
    "Desc_PortableMiner_C": "Portable Miner",
    "Desc_BoomBox_C": "Boom Box",
    "Desc_Gasmask_C": "Gas Mask",
    "Desc_HazmatSuit_C": "Hazmat Suit",
    "Desc_JetPack_C": "Jetpack",
    "Desc_HoverPack_C": "Hoverpack",
    "Desc_Zipline_C": "Zipline",
    "Desc_Parachute_C": "Parachute",
    "Desc_JumpingStilts_C": "Blade Runners",
    "Desc_StunSpear_C": "Xeno-Basher",
    "Desc_ShockShank_C": "Xeno-Zapper",
}


def strip_cpp_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def unescape_cpp_str(s: str) -> str:
    return (
        s.replace('\\"', '"')
        .replace("\\n", "\n")
        .replace("\\r", "")
        .replace("\\t", " ")
        .replace("\\\\", "\\")
    )


def extract_c_tokens(args_block: str, const_map: dict[str, str]) -> list[str | None]:
    """Parse comma-separated C++ initializer/call arguments into resolved strings or None."""
    args_block = strip_cpp_comments(args_block)
    tokens: list[str | None] = []
    i = 0
    n = len(args_block)
    depth = 0
    cur_parts: list[str | None] = []
    saw_token = False

    def flush():
        nonlocal cur_parts, saw_token
        if not saw_token:
            return
        if all(p is None for p in cur_parts):
            tokens.append(None)
        else:
            joined = "".join(p for p in cur_parts if p is not None)
            tokens.append(joined)
        cur_parts = []
        saw_token = False

    while i < n:
        ch = args_block[i]
        if ch.isspace():
            i += 1
            continue
        if args_block.startswith('TEXT("', i):
            i += 6
            buf = []
            while i < n:
                if args_block[i] == "\\" and i + 1 < n:
                    buf.append(args_block[i : i + 2])
                    i += 2
                    continue
                if args_block[i] == '"':
                    i += 1
                    break
                buf.append(args_block[i])
                i += 1
            if i < n and args_block[i] == ")":
                i += 1
            cur_parts.append(unescape_cpp_str("".join(buf)))
            saw_token = True
            continue
        if ch == '"':
            i += 1
            buf = []
            while i < n:
                if args_block[i] == "\\" and i + 1 < n:
                    buf.append(args_block[i : i + 2])
                    i += 2
                    continue
                if args_block[i] == '"':
                    i += 1
                    break
                buf.append(args_block[i])
                i += 1
            cur_parts.append(unescape_cpp_str("".join(buf)))
            saw_token = True
            continue
        if ch in "{(":
            depth += 1
            cur_parts.append("<COMPLEX>")
            saw_token = True
            i += 1
            continue
        if ch in "})":
            if depth > 0:
                depth -= 1
            i += 1
            continue
        if ch == "," and depth == 0:
            flush()
            i += 1
            continue
        m_id = re.match(r"[A-Za-z_][A-Za-z0-9_]*", args_block[i:])
        if m_id:
            ident = m_id.group(0)
            i += len(ident)
            saw_token = True
            if ident == "nullptr":
                cur_parts.append(None)
            elif ident in const_map:
                cur_parts.append(const_map[ident])
            else:
                cur_parts.append(f"<{ident}>")
            continue
        i += 1
    flush()
    return tokens


def extract_brace_array_items(cpp_text: str, var_name: str, const_map: dict[str, str]) -> list[list[str | None]]:
    m = re.search(rf"\b{re.escape(var_name)}(?:\[\])?\s*=\s*\{{\{{?", cpp_text)
    if not m:
        raise RuntimeError(f"Could not find array {var_name}")
    pos = m.end()
    depth = 1
    items: list[list[str | None]] = []
    item_start: int | None = None
    in_str = False
    while pos < len(cpp_text) and depth > 0:
        ch = cpp_text[pos]
        if in_str:
            if ch == "\\" and pos + 1 < len(cpp_text):
                pos += 2
                continue
            if ch == '"':
                in_str = False
            pos += 1
            continue
        if cpp_text.startswith("//", pos):
            nl = cpp_text.find("\n", pos)
            pos = len(cpp_text) if nl == -1 else nl + 1
            continue
        if cpp_text.startswith("/*", pos):
            endc = cpp_text.find("*/", pos + 2)
            pos = len(cpp_text) if endc == -1 else endc + 2
            continue
        if ch == '"':
            in_str = True
            pos += 1
            continue
        if ch == "{":
            depth += 1
            if depth == 2:
                item_start = pos + 1
            pos += 1
            continue
        if ch == "}":
            if depth == 2 and item_start is not None:
                items.append(extract_c_tokens(cpp_text[item_start:pos], const_map))
                item_start = None
            depth -= 1
            pos += 1
            continue
        pos += 1
    return items


def extract_function_calls(cpp_text: str, fn_name: str, const_map: dict[str, str]) -> list[list[str | None]]:
    results: list[list[str | None]] = []
    for m in re.finditer(rf"\b{re.escape(fn_name)}\s*\(", cpp_text):
        pos = m.end()
        depth = 1
        in_str = False
        while pos < len(cpp_text) and depth > 0:
            ch = cpp_text[pos]
            if in_str:
                if ch == "\\" and pos + 1 < len(cpp_text):
                    pos += 2
                    continue
                if ch == '"':
                    in_str = False
                pos += 1
                continue
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            elif ch == '"':
                in_str = True
            pos += 1
        block = cpp_text[m.end() : pos]
        if "const TCHAR*" in block:
            continue
        results.append(extract_c_tokens(block, const_map))
    return results


def build_vanilla_lookup() -> dict[str, str]:
    lookup: dict[str, str] = {}
    if EN_US_PATH.exists():
        en_us = json.loads(EN_US_PATH.read_text(encoding="utf-16"))
        for nc in en_us:
            for c in nc.get("Classes", []):
                cn = c.get("ClassName") or ""
                dn = (c.get("mDisplayName") or "").strip()
                if cn and dn and dn != "N/A":
                    lookup[cn] = dn
                    # Also index Alternate schematics from their Recipe_Alternate counterpart if missing
                    if cn.startswith("Recipe_Alternate_"):
                        schem_cn = cn.replace("Recipe_Alternate_", "Schematic_Alternate_", 1)
                        lookup.setdefault(schem_cn, dn)
                    if cn.startswith("Recipe_PaintFinish_"):
                        pf = cn.replace("Recipe_PaintFinish_", "PaintFinishDesc_", 1)
                        lookup.setdefault(pf, dn)
                    if cn.startswith("ResourceSink_") and "_PaintFinish_" in cn:
                        pf = "PaintFinishDesc_" + cn[len("ResourceSink_") :].replace("_PaintFinish", "")
                        lookup.setdefault(pf, dn)

    if REGISTRY_PATH.exists():
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        for b in reg.get("buildables", []):
            dn = (b.get("display_name") or "").strip()
            for key_field in ("product_class", "build_class"):
                cls_name = b.get(key_field) or ""
                if cls_name and dn:
                    lookup.setdefault(cls_name, dn)
            rc = b.get("recipe_class") or ""
            if rc.startswith("Recipe_") and dn:
                lookup.setdefault("Build_" + rc[len("Recipe_") :], dn)

    if CUSTOMIZER_SETS_PATH.exists():
        cms = json.loads(CUSTOMIZER_SETS_PATH.read_text(encoding="utf-8")).get("sets", {})
        for key, spec in cms.items():
            dn = (spec.get("vanilla_display_name") or "").strip()
            if dn:
                lookup.setdefault(f"{key}_C", dn)
                lookup.setdefault(key, dn)

    if SHOP_COV_PATH.exists():
        shop = json.loads(SHOP_COV_PATH.read_text(encoding="utf-8"))
        for item in shop:
            name = (item.get("name") or "").strip()
            bc = item.get("build_class") or ""
            if bc and name:
                lookup.setdefault(bc, name)

    lookup.update(VANILLA_OVERRIDES)
    return lookup


def resolve_vanilla_name(
    raw_path: str | None,
    label: str | None,
    lookup: dict[str, str],
    fallback_log: list[tuple[str, str]],
) -> str:
    candidates: list[str] = []
    if raw_path and "/" in raw_path:
        cls_id = raw_path.split("/")[-1].split(".")[-1]
        candidates.append(cls_id)
        if not cls_id.endswith("_C"):
            candidates.append(cls_id + "_C")
    if label:
        candidates.append(label if label.endswith("_C") else label + "_C")
        candidates.append(label)
        if label.startswith("Shop_"):
            rs = "ResourceSink_" + label[len("Shop_") :]
            candidates.extend([rs + "_C", rs])
        if label.startswith("Alternate_"):
            alt = label[len("Alternate_") :]
            candidates.extend([
                f"Schematic_Alternate_{alt}_C",
                f"Recipe_Alternate_{alt}_C",
                f"Recipe_Alternate_{alt.replace('Wire1', 'Wire_1').replace('Wire2', 'Wire_2')}_C",
            ])

    for c in candidates:
        if c in lookup:
            return lookup[c]
        # Normalized key variations
        c_no_dash = re.sub(r"([a-zA-Z])(\d+)$", r"\1_\2", c)
        if c_no_dash in lookup:
            return lookup[c_no_dash]

    # Clean humanizer for PatternDesc_* or remaining Shop_* items
    leaf = candidates[0] if candidates else (label or "")
    leaf_clean = re.sub(r"_C$", "", leaf)
    if leaf_clean.startswith("PatternDesc_"):
        stem = leaf_clean[len("PatternDesc_") :]
        stem = re.sub(r"^Number(\d+)$", r"Number \1", stem)
        stem = stem.replace("NO_", "No ").replace("Icon_", "").replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = f"{stem.strip()} (Pattern)"
    elif leaf_clean.startswith("ResourceSink_"):
        stem = leaf_clean[len("ResourceSink_") :].replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = f"{stem.strip()} (Shop Pack)"
    elif leaf_clean.startswith("Desc_"):
        stem = leaf_clean[len("Desc_") :].replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = stem.strip()
    elif leaf_clean.startswith("Build_"):
        stem = leaf_clean[len("Build_") :].replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = stem.strip()
    elif leaf_clean.startswith("Schematic_Alternate_"):
        stem = leaf_clean[len("Schematic_Alternate_") :].replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = f"Alternate: {stem.strip()}"
    else:
        stem = leaf_clean.replace("_", " ")
        stem = re.sub(r"([a-z])([A-Z])", r"\1 \2", stem)
        human = stem.strip()

    fallback_log.append((leaf, human))
    return human


def class_id_of(raw_path: str | None, fallback: str | None = None) -> str:
    if raw_path and "/" in raw_path:
        return raw_path.split("/")[-1].split(".")[-1]
    return fallback or (raw_path or "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract FantisFactory name changes and build Name_Changes sheet.")
    parser.add_argument("--emit-format", type=int, metavar="SHEET_ID", help="Emit resize_raw & format_raw for Name_Changes sheetId.")
    args = parser.parse_args()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    if args.emit_format is not None:
        if not OUT_JSON_PATH.exists():
            raise RuntimeError(f"Missing {OUT_JSON_PATH}; run without --emit-format first.")
        n_rows = json.loads(OUT_JSON_PATH.read_text(encoding="utf-8"))["count"]
        sid = args.emit_format

        def hex_rgb(hx: str) -> dict[str, float]:
            h = hx.lstrip("#")
            return {"red": int(h[0:2], 16) / 255.0, "green": int(h[2:4], 16) / 255.0, "blue": int(h[4:6], 16) / 255.0}

        resize_req = {
            "requests": [
                {
                    "updateSheetProperties": {
                        "properties": {
                            "sheetId": sid,
                            "gridProperties": {
                                "rowCount": max(200, n_rows + 50),
                                "columnCount": 6,
                                "frozenRowCount": 1,
                                "frozenColumnCount": 1,
                            },
                        },
                        "fields": "gridProperties(rowCount,columnCount,frozenRowCount,frozenColumnCount)",
                    }
                }
            ]
        }
        RESIZE_RAW_PATH.write_text(json.dumps(resize_req, indent=2) + "\n", encoding="utf-8")

        widths = [220, 320, 340, 140, 300, 210]
        fmt_reqs: list[dict[str, Any]] = [
            {
                "repeatCell": {
                    "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 6},
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": hex_rgb("#2E1A47"),
                            "textFormat": {"foregroundColor": hex_rgb("#F7E8C8"), "bold": True, "fontSize": 10},
                            "horizontalAlignment": "CENTER",
                            "verticalAlignment": "MIDDLE",
                            "wrapStrategy": "WRAP",
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,wrapStrategy)",
                }
            },
            {
                "repeatCell": {
                    "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 0, "endColumnIndex": 6},
                    "cell": {"userEnteredFormat": {"verticalAlignment": "TOP", "wrapStrategy": "WRAP"}},
                    "fields": "userEnteredFormat(verticalAlignment,wrapStrategy)",
                }
            },
            {
                "repeatCell": {
                    "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 1, "endColumnIndex": 2},
                    "cell": {"userEnteredFormat": {"backgroundColor": hex_rgb("#F5F5F5")}},
                    "fields": "userEnteredFormat.backgroundColor",
                }
            },
            {
                "repeatCell": {
                    "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 2, "endColumnIndex": 3},
                    "cell": {"userEnteredFormat": {"backgroundColor": hex_rgb("#F7F2FF")}},
                    "fields": "userEnteredFormat.backgroundColor",
                }
            },
            *[
                {
                    "updateDimensionProperties": {
                        "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": idx, "endIndex": idx + 1},
                        "properties": {"pixelSize": px},
                        "fields": "pixelSize",
                    }
                }
                for idx, px in enumerate(widths)
            ],
            {
                "setBasicFilter": {
                    "filter": {"range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": n_rows + 1, "startColumnIndex": 0, "endColumnIndex": 6}}
                }
            },
        ]
        FORMAT_RAW_PATH.write_text(json.dumps({"requests": fmt_reqs}, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote resize/format payloads for sheetId={sid} ({n_rows} rows).")
        return 0

    cpp = PROG_CPP_PATH.read_text(encoding="utf-8")
    const_map: dict[str, str] = {}
    for m in re.finditer(r'static\s+const\s+TCHAR\*\s+(k\w+)\s*=\s*TEXT\("([^"]+)"\)', cpp):
        const_map[m.group(1)] = m.group(2)

    lookup = build_vanilla_lookup()
    fallback_log: list[tuple[str, str]] = []
    entries: list[dict[str, str]] = []

    def add_entry(cat: str, orig: str, new: str, abbrev: str, asset_id: str, source: str) -> None:
        orig_c = " ".join((orig or "").split())
        new_c = " ".join((new or "").split())
        abbr_c = " ".join((abbrev or "").split())
        if not orig_c or not new_c:
            return
        if "<" in orig_c or "<" in new_c or "<" in asset_id:
            return
        assert "/Game/" not in orig_c and "/FantisFactory/" not in orig_c, f"Raw path in orig: {orig_c}"
        assert "/Game/" not in new_c and "/FantisFactory/" not in new_c, f"Raw path in new: {new_c}"
        if orig_c.lower() == new_c.lower():
            return
        entries.append({
            "category": cat,
            "original": orig_c,
            "new": new_c,
            "abbrev": abbr_c,
            "assetId": asset_id,
            "source": source,
        })

    # 1. World & Lore Terms from LORE_GLOSSARY.md
    for line in LORE_GLOSSARY_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith("| **"):
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) >= 2:
                orig = re.sub(r"\*\*", "", cols[0]).strip()
                new = re.sub(r"\*\*", "", cols[1]).strip()
                add_entry("World & Lore Terms", orig, new, "", "Lore Glossary Term", "LORE_GLOSSARY.md")
    add_entry("World & Lore Terms", "FICSMAS", "Frosttide", "", "EEvents::EV_Christmas", "FantisNarrativePatcher / LORE")

    # 2. Items, Resources, Equipment, Customizer Materials (kItemOverrides[])
    for row in extract_brace_array_items(cpp, "kItemOverrides", const_map):
        if len(row) < 8:
            continue
        desc_path, new_name, abbrev, _desc, _m, _s, _b, label = row[:8]
        if not new_name:
            continue
        orig_name = resolve_vanilla_name(desc_path, label, lookup, fallback_log)
        cid = class_id_of(desc_path, label)
        if cid.startswith("MaterialDesc_"):
            cat = "Customizer & Cosmetics"
        elif "Equipment" in (desc_path or "") or any(k in cid for k in ("Chainsaw", "Zipline", "Parachute", "JetPack", "HoverPack", "Hazmat", "Gasmask", "StunSpear", "ShockShank", "Stilts", "Miner", "ObjectScanner", "ResourceScanner", "CandyCane", "Snowball", "BoomBox", "ColorGun", "BuildGun")):
            cat = "Equipment & Tools"
        elif cid.startswith("Desc_GolfCart"):
            cat = "Vehicles & World Props"
        else:
            cat = "Resources & Parts"
        add_entry(cat, orig_name, new_name, abbrev or "", cid, "FantisProgressionContent.cpp (kItemOverrides)")

    # Custom Tier 0/3 entries parsed/listed in section 12 ("New FantisFactory Additions") below

    # 3. Buildings, Machines & Logistics (kBuildableOverrides[])
    for row in extract_brace_array_items(cpp, "kBuildableOverrides", const_map):
        if len(row) < 4:
            continue
        bpath, new_name, _desc, label = row[:4]
        if not new_name:
            continue
        orig_name = resolve_vanilla_name(bpath, label, lookup, fallback_log)
        cid = class_id_of(bpath, label)
        is_log = any(k in cid for k in ("Conveyor", "Belt", "Lift", "Pipe", "Pump", "Power", "Rail", "Catwalk", "Hypertube", "Storage", "Splitter", "Merger", "TrainStation", "DroneStation", "TruckStation", "JumpPad", "RadarTower", "Portal", "Elevator"))
        cat = "Logistics & Power" if is_log else "Buildings & Machines"
        add_entry(cat, orig_name, new_name, "", cid, "FantisProgressionContent.cpp (kBuildableOverrides)")

    # Custom mod-added power/wind buildings listed in section 12 ("New FantisFactory Additions") below

    # 4. Vehicles & World Props
    for row in extract_function_calls(cpp, "ApplyVehicleMetadata", const_map):
        if len(row) < 4:
            continue
        vpath, new_name, _desc, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(vpath, label, lookup, fallback_log)
            add_entry("Vehicles & World Props", orig_name, new_name, "", class_id_of(vpath, label), "FantisProgressionContent.cpp (ApplyVehicleMetadata)")
    add_entry("Vehicles & World Props", "Drone", "Clockwork Owl Familiar", "", "BP_DroneTransport_C", "FantisVisualPatcher.cpp")
    add_entry("Vehicles & World Props", "Drop Pod (Player Arrival)", "Arrival Vessel", "", "BP_StartingPod_C", "FantisVisualPatcher.cpp")
    add_entry("Vehicles & World Props", "Drop Pod (Crash Site)", "Fallen Guild Vessel", "", "BP_DropPod_C", "FantisVisualPatcher.cpp")
    add_entry("Vehicles & World Props", "Drop Pod Debris", "Guild Vessel Wreckage", "", "BP_DropPodDebris_*", "FantisVisualPatcher.cpp")

    # 5. Onboarding (kOnboardingSpecs[])
    for row in extract_brace_array_items(cpp, "kOnboardingSpecs", const_map):
        if len(row) < 3:
            continue
        spath, label, new_title = row[:3]
        if new_title:
            orig_name = resolve_vanilla_name(spath, label, lookup, fallback_log)
            add_entry("Onboarding", orig_name, new_title, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kOnboardingSpecs)")

    # 6. Milestones & Schematic_2-2
    for row in extract_function_calls(cpp, "ApplyMilestone", const_map):
        if len(row) < 6:
            continue
        mpath, new_name, _desc, _cost, _t, label = row[:6]
        if not new_name:
            continue
        orig_name = resolve_vanilla_name(mpath, label, lookup, fallback_log)
        cid = class_id_of(mpath, label)
        if "Research_XMas" in cid or "Research_HardDrive" in cid or "Research_Caterium" in cid:
            cat = "MAM / Scholar's Study"
        elif "Alternate" in cid:
            cat = "Alternate Recipes"
        else:
            cat = "Milestones (Tiers 1–9)"
        add_entry(cat, orig_name, new_name, "", cid, "FantisProgressionContent.cpp (ApplyMilestone)")

    # 7. MAM / Scholar's Study (kMamTrees[], kMamNodes[], kMamNamedRecipes[])
    for row in extract_brace_array_items(cpp, "kMamTrees", const_map):
        if len(row) < 6:
            continue
        tpath, new_name, _p, _po, _ic, label = row[:6]
        if new_name:
            orig_name = resolve_vanilla_name(tpath, label, lookup, fallback_log)
            add_entry("MAM / Scholar's Study", orig_name, new_name, "", class_id_of(tpath, label), "FantisProgressionContent.cpp (kMamTrees)")
    for row in extract_brace_array_items(cpp, "kMamNodes", const_map):
        if len(row) < 4:
            continue
        npath, new_name, _d, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(npath, label, lookup, fallback_log)
            add_entry("MAM / Scholar's Study", orig_name, new_name, "", class_id_of(npath, label), "FantisProgressionContent.cpp (kMamNodes)")
    for row in extract_brace_array_items(cpp, "kMamNamedRecipes", const_map):
        if len(row) < 3:
            continue
        rpath, new_name, label = row[:3]
        if new_name:
            orig_name = resolve_vanilla_name(rpath, label, lookup, fallback_log)
            add_entry("MAM / Scholar's Study", orig_name, new_name, "", class_id_of(rpath, label), "FantisProgressionContent.cpp (kMamNamedRecipes)")

    # 8. Alternate Recipes (kAlternateOverrides[])
    for row in extract_brace_array_items(cpp, "kAlternateOverrides", const_map):
        if len(row) < 5:
            continue
        spath, rpath, new_name, _d, label = row[:5]
        if new_name:
            orig_name = resolve_vanilla_name(rpath or spath, label, lookup, fallback_log)
            add_entry("Alternate Recipes", orig_name, new_name, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kAlternateOverrides)")

    # 9. AWESOME Shop (kCategorySpecs[], kShopPacks[], kShopNoveltyTexts[], Boombox)
    for row in extract_brace_array_items(cpp, "kCategorySpecs", const_map):
        if len(row) < 4:
            continue
        cpath, new_name, _ic, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(cpath, label, lookup, fallback_log)
            add_entry("AWESOME Shop", orig_name, new_name, "", class_id_of(cpath, label), "FantisProgressionContent.cpp (kCategorySpecs)")
    for row in extract_brace_array_items(cpp, "kShopPacks", const_map):
        if len(row) < 6:
            continue
        spath, new_name, _d, _b, _s, label = row[:6]
        if new_name:
            orig_name = resolve_vanilla_name(spath, label, lookup, fallback_log)
            add_entry("AWESOME Shop", orig_name, new_name, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kShopPacks)")
    for row in extract_brace_array_items(cpp, "kShopNoveltyTexts", const_map):
        if len(row) < 4:
            continue
        spath, new_name, _d, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(spath, label, lookup, fallback_log)
            add_entry("AWESOME Shop", orig_name, new_name, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kShopNoveltyTexts)")
    add_entry("AWESOME Shop", "Boom Box", "Bardic Soundbox", "", "ResourceSink_BoomBox_C", "FantisProgressionContent.cpp")

    # 10. Customizer (kCustomizerCategories[], kPaintFinishes[], kPatternSchematics[], kPatternDescs[], kSwatchDescs[])
    for row in extract_brace_array_items(cpp, "kCustomizerCategories", const_map):
        if len(row) < 3:
            continue
        cpath, new_name, label = row[:3]
        if new_name:
            orig_name = resolve_vanilla_name(cpath, label, lookup, fallback_log)
            add_entry("Customizer & Cosmetics", orig_name, new_name, "", class_id_of(cpath, label), "FantisProgressionContent.cpp (kCustomizerCategories)")
    for row in extract_brace_array_items(cpp, "kPaintFinishes", const_map):
        if len(row) < 8:
            continue
        ppath, spath, new_name, _pd, _sd, _i1, _i2, label = row[:8]
        if new_name:
            orig_name = resolve_vanilla_name(ppath, label, lookup, fallback_log)
            add_entry("Customizer & Cosmetics", orig_name, new_name, "", class_id_of(ppath, label), "FantisProgressionContent.cpp (kPaintFinishes)")
    for row in extract_brace_array_items(cpp, "kPatternSchematics", const_map):
        if len(row) < 4:
            continue
        spath, new_name, _d, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(spath, label, lookup, fallback_log)
            add_entry("Customizer & Cosmetics", orig_name, new_name, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kPatternSchematics)")
    for row in extract_brace_array_items(cpp, "kPatternDescs", const_map):
        if len(row) < 4:
            continue
        ppath, new_name, _d, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(ppath, label, lookup, fallback_log)
            add_entry("Customizer & Cosmetics", orig_name, new_name, "", class_id_of(ppath, label), "FantisProgressionContent.cpp (kPatternDescs)")
    for row in extract_brace_array_items(cpp, "kSwatchDescs", const_map):
        if len(row) < 4:
            continue
        spath, new_name, _d, label = row[:4]
        if new_name:
            orig_name = resolve_vanilla_name(spath, label, lookup, fallback_log)
            add_entry("Customizer & Cosmetics", orig_name, new_name, "", class_id_of(spath, label), "FantisProgressionContent.cpp (kSwatchDescs)")

    # 11. UI & Console Labels (FantisUIThemeCore.h + ScrubUnpatchedBuildableTooltips)
    ui_h = UI_CORE_H_PATH.read_text(encoding="utf-8")
    for row in extract_brace_array_items(ui_h, "kExactRules", {}):
        if len(row) >= 2 and row[0] and row[1]:
            add_entry("UI & Console Labels", row[0], row[1], "", "PA Launcher UI Rule", "FantisUIThemeCore.h (kExactRules)")
    for m in re.finditer(r'ReplacePhraseCaseInsensitive\([^,]+,\s*"([^"]+)"\s*,\s*"([^"]+)"', ui_h):
        add_entry("UI & Console Labels", m.group(1), m.group(2), "", "PA Launcher Phrase", "FantisUIThemeCore.h")
    ui_header_extras = [
        ("M.A.M. / Molecular Analysis Machine", "Scholar's Study"),
        ("Hard Drive Library", "Cipher-Slate Archive"),
        ("Hard Drive Scanner / Scan Hard Drive", "Decipher Cipher-Slate"),
        ("Project Assembly", "The Great Work"),
        ("Space Elevator", "Spire of Ascension"),
        ("FICSIT Toilet / HUB Toilet", "Void Privy"),
        ("HUB Terminal / The HUB", "The Keep"),
        ("AWESOME Sink", "Guild Tribute Kiln"),
        ("FICSIT AWESOME / AWESOME Shop", "Guild Shop"),
        ("Printable Coupons / Print Coupon / FICSIT Coupon", "Printable Writs / Issue Writ / Guild Writ"),
        ("Throughput Monitor", "Brass Tally Chronometer"),
        ("Dimensional Depot Uploader", "Dimensional Rift Vault"),
        ("Drop Pod / Crash Site", "Fallen Guild Vessel"),
        ("Lights Control Panel", "Lantern Dimming Switchboard"),
        ("Power Pole", "Lantern Conduit Post"),
        ("FICSMAS Calendar", "Solstice Advent Calendar"),
        ("Pioneer (Generic Tooltip Term)", "Artificer / Apprentice"),
        ("Blueprints (Generic Tooltip Term)", "Drafting Plans"),
    ]
    for orig, new in ui_header_extras:
        add_entry("UI & Console Labels", orig, new, "", "NormalizeFantasyHeaderText", "FantisUIThemeCore.h / FantisProgressionContent.cpp")

    # Spire of Ascension 5 visual build phases (from FantisVisualPatcher.cpp)
    spire_phases = [
        ("Project Assembly — Phase 1 (Scaffolding)", "Phase 1 Scaffolding", "SpirePhase1"),
        ("Project Assembly — Phase 2 (Distribution Platform)", "Phase 2 Dark Stone Keep & Astrolabe", "SpirePhase2"),
        ("Project Assembly — Phase 3 (Orbital Lift)", "Phase 3 Clockwork Citadel & Arcane Beacons", "SpirePhase3"),
        ("Project Assembly — Phase 4 (Orbital Frame)", "Phase 4 Archmage Observatory Spire & Constellation Halo", "SpirePhase4"),
        ("Project Assembly — Phase 5 (Grand Launch)", "Phase 5 Ascendant Celestial Sanctuary & Aurora Crown", "SpirePhase5"),
    ]
    for orig, new, pid in spire_phases:
        add_entry("UI & Console Labels", orig, new, "", pid, "FantisVisualPatcher.cpp")

    # 12. New FantisFactory Additions (brand-new mod items, fluids, machines, decor, milestones, shop packs, & recipes)
    custom_cpp_files = [
        PROG_CPP_PATH,
        REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "Buildables" / "FFBuildableDecor.cpp",
        REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "Buildables" / "FFBuildableSteamBoiler.cpp",
        REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "Buildables" / "FFBuildableSteamTurbine.cpp",
        REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "Buildables" / "FFBuildableWindmill.cpp",
    ]
    # Extract exact NSLOCTEXT mDisplayName / mAbbreviatedDisplayName / mTitle from C++ constructors
    parsed_custom: dict[str, tuple[str, str, str]] = {}
    ctor_pat = re.compile(r"^\s*((?:UDesc_FF|URecipe_FF|USchematic_FF|UTape_FF|AFFBuildable)\w+)::\1\(\)\s*$", re.M)
    for cp in custom_cpp_files:
        text = cp.read_text(encoding="utf-8")
        matches = list(ctor_pat.finditer(text))
        for idx_m, mm in enumerate(matches):
            cls_name = mm.group(1)
            start = mm.end()
            end = matches[idx_m + 1].start() if (idx_m + 1 < len(matches)) else min(len(text), start + 1500)
            body = text[start:end]
            # Find first mDisplayName = NSLOCTEXT(...) or mTitle = NSLOCTEXT(...) or first DEFINE_FF_* name arg
            dn = ""
            m_dn = re.search(r'(?:mDisplayName|mTitle)\s*=\s*NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+"\s*,\s*"([^"]+)"\s*\)', body)
            if m_dn:
                dn = m_dn.group(1)
            else:
                m_mac = re.search(r'InitNamedCDO\([^,]+,\s*[^,]+,\s*NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+"\s*,\s*"([^"]+)"\s*\)', body)
                if m_mac:
                    dn = m_mac.group(1)
                else:
                    # DEFINE_FF_STEAM_ALT_* macros pass 3 NSLOCTEXT args; first or second NSLOCTEXT is Name
                    m_alt = re.search(r'NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+_Name"\s*,\s*"([^"]+)"\s*\)', body)
                    if m_alt:
                        dn = m_alt.group(1)
            m_ab = re.search(r'mAbbreviatedDisplayName\s*=\s*NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+"\s*,\s*"([^"]+)"\s*\)', body)
            ab = m_ab.group(1) if m_ab else ""
            if dn:
                parsed_custom[cls_name] = (dn, ab, cp.name)

    # Also grab Shop_MedievalMixtape name from InitShopTapeSchematicCDO
    if m_tape_schem := re.search(r'Shop_MedievalMixtape_Name"\s*,\s*"([^"]+)"', cpp):
        parsed_custom["USchematic_FF_Shop_MedievalMixtape"] = (m_tape_schem.group(1), "", "FantisProgressionContent.cpp")

    role_labels: dict[str, tuple[str, str]] = {
        "UDesc_FF_WoodcuttersAxe": ("(New Mod Addition — Tier 0 Forestry Axe replacing Chainsaw)", "Desc_FF_WoodcuttersAxe_C"),
        "USchematic_FF_WoodcuttersAxe": ("(New Mod Addition — Tier 0 Milestone)", "Schematic_FF_WoodcuttersAxe_C"),
        "USchematic_FF_MechanizedLogging": ("(New Mod Addition — Relocated Tier 3 Logging Milestone)", "Schematic_FF_MechanizedLogging_C"),
        "USchematic_FF_WindPower": ("(New Mod Addition — Wind Power Milestone)", "Schematic_FF_WindPower_C"),
        "UDesc_FF_TimberPlanks": ("(New Mod Addition — Tier 0/1 Construction Lumber)", "Desc_FF_TimberPlanks_C"),
        "UDesc_FF_BrassIngot": ("(New Mod Addition — Tier 3 Alloy Ingot)", "Desc_FF_BrassIngot_C"),
        "UDesc_FF_BoilerPlate": ("(New Mod Addition — Tier 3 Pressure Component)", "Desc_FF_BoilerPlate_C"),
        "UDesc_FF_Steam": ("(New Mod Addition — Tier 3 Pressurized Gas)", "Desc_FF_Steam_C"),
        "UDesc_FF_SuperheatedSteam": ("(New Mod Addition — Tier 5+ High-Temp Gas)", "Desc_FF_SuperheatedSteam_C"),
        "AFFBuildableSteamBoiler": ("(New Mod Addition — Biomass/Coal Firetube Steam Boiler)", "Build_FF_SteamBoiler_C"),
        "AFFBuildableMithrilBoiler": ("(New Mod Addition — Tier 5 Watertube Steam Boiler Mk.2)", "Build_FF_MithrilBoiler_C"),
        "AFFBuildableArcaneBoiler": ("(New Mod Addition — Tier 8 Arcane Steam Boiler Mk.3)", "Build_FF_ArcaneBoiler_C"),
        "AFFBuildableSteamTurbine": ("(New Mod Addition — Tier 3 Brass Steam Generator)", "Build_FF_SteamTurbine_C"),
        "AFFBuildableMithrilSteamTurbine": ("(New Mod Addition — Tier 6 Mithril Steam Generator)", "Build_FF_MithrilSteamTurbine_C"),
        "AFFBuildableAstralSteamDynamo": ("(New Mod Addition — Tier 8 Astral Steam Generator)", "Build_FF_AstralSteamDynamo_C"),
        "AFFBuildableWindmill": ("(New Mod Addition — Tier 2 Timber Wind Generator)", "Build_FF_TimberWindmill_C"),
        "AFFBuildableMasonryWindmill": ("(New Mod Addition — Tier 4 Masonry Wind Generator)", "Build_FF_MasonryWindmill_C"),
        "AFFBuildableAetherWindSpire": ("(New Mod Addition — Tier 7 Aether Wind Generator)", "Build_FF_AetherWindSpire_C"),
        "AFFBuildableWallTorch": ("(New Mod Addition — Shop Decor Wall Torch)", "Build_FF_WallTorch_C"),
        "AFFBuildableStandingBrazier": ("(New Mod Addition — Shop Decor Standing Brazier)", "Build_FF_StandingBrazier_C"),
        "AFFBuildableArrivalVesselDecor": ("(New Mod Addition — Shop Decor Vessel Monument)", "Build_FF_ArrivalVesselDecor_C"),
        "AFFBuildablePropHayBale": ("(New Mod Addition — Shop Decor Straw Bales)", "Build_FF_Prop_HayBale_C"),
        "AFFBuildablePropOakKegs": ("(New Mod Addition — Shop Decor Oak Kegs)", "Build_FF_Prop_OakKegs_C"),
        "AFFBuildablePropGuildBanner": ("(New Mod Addition — Shop Decor Guild Banner)", "Build_FF_Prop_GuildBanner_C"),
        "AFFBuildablePropCrateStack": ("(New Mod Addition — Shop Decor Supply Crates)", "Build_FF_Prop_CrateStack_C"),
        "USchematic_FF_Shop_TorchlightPack": ("(New Mod Addition — Guild Shop Lighting Pack)", "Schematic_FF_Shop_TorchlightPack_C"),
        "USchematic_FF_Shop_GuildDecorPack": ("(New Mod Addition — Guild Shop Decor Pack)", "Schematic_FF_Shop_GuildDecorPack_C"),
        "UTape_FF_MedievalMixtape": ("(New Mod Addition — Free Royalty-Free Bardic Soundbox Tape)", "Tape_FF_MedievalMixtape"),
        "USchematic_FF_Shop_MedievalMixtape": ("(New Mod Addition — Guild Shop Mixtape Unlock)", "Schematic_FF_Shop_MedievalMixtape_C"),
    }

    for cls_name, (dn, ab, src_file) in parsed_custom.items():
        if cls_name in role_labels:
            orig_label, asset_id = role_labels[cls_name]
        elif cls_name.startswith("USchematic_FF_Alternate_"):
            orig_label = "(New Mod Addition — Custom Alternate Schematic)"
            asset_id = cls_name[1:] + "_C"
        elif cls_name.startswith("URecipe_FF_"):
            orig_label = "(New Mod Addition — Custom Fantasy / Steam Recipe)"
            asset_id = cls_name[1:] + "_C"
        else:
            orig_label = "(New Mod Addition)"
            asset_id = cls_name[1:] + "_C"
        add_entry("New FantisFactory Additions", orig_label, dn, ab, asset_id, src_file)

    # Deduplicate identical (category, original.lower(), new.lower()), merging Asset IDs & Sources
    dedup: dict[tuple[str, str, str], dict[str, Any]] = {}
    for e in entries:
        key = (e["category"], e["original"].lower(), e["new"].lower())
        if key not in dedup:
            dedup[key] = {
                "category": e["category"],
                "original": e["original"],
                "new": e["new"],
                "abbrev": e["abbrev"],
                "assetIds": [e["assetId"]] if e["assetId"] else [],
                "sources": [e["source"]] if e["source"] else [],
            }
        else:
            if not dedup[key]["abbrev"] and e["abbrev"]:
                dedup[key]["abbrev"] = e["abbrev"]
            if e["assetId"] and e["assetId"] not in dedup[key]["assetIds"]:
                dedup[key]["assetIds"].append(e["assetId"])
            if e["source"] and e["source"] not in dedup[key]["sources"]:
                dedup[key]["sources"].append(e["source"])

    final_rows = sorted(
        dedup.values(),
        key=lambda x: (CAT_RANK.get(x["category"], 999), x["original"].lower(), x["new"].lower()),
    )

    OUT_JSON_PATH.write_text(
        json.dumps({"count": len(final_rows), "entries": final_rows}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    sheet_rows: list[list[Any]] = [[
        "Category",
        "Original Vanilla Name",
        "New FantisFactory Name",
        "Abbreviation",
        "Asset / Rule ID",
        "Source",
    ]]
    for item in final_rows:
        sheet_rows.append([
            item["category"],
            item["original"],
            item["new"],
            item["abbrev"],
            ", ".join(item["assetIds"]),
            ", ".join(item["sources"]),
        ])

    with OUT_CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerows(sheet_rows)

    ops: list[dict[str, Any]] = []
    chunk_size = 250
    for start in range(0, len(sheet_rows), chunk_size):
        chunk = sheet_rows[start : start + chunk_size]
        r1 = start + 1
        r2 = start + len(chunk)
        ops.append({
            "op": "write",
            "range": f"Name_Changes!A{r1}:F{r2}",
            "data": chunk,
            "value_input": "RAW",
        })
    OPS_NAME_CHANGES_PATH.write_text(json.dumps(ops, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    counts = Counter(item["category"] for item in final_rows)
    print(f"Extracted {len(final_rows)} unique actual name changes:")
    for cat in CATEGORY_ORDER:
        print(f"  {cat:28s}: {counts[cat]}")
    print(f"Fallback-humanized vanilla names used ({len(fallback_log)}):")
    for raw_k, human in fallback_log[:40]:
        print(f"  {raw_k:42s} -> {human}")
    if len(fallback_log) > 40:
        print(f"  ... plus {len(fallback_log) - 40} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
