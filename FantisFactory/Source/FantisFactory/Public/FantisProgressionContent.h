#pragma once

#include "CoreMinimal.h"
#include "FGRecipe.h"
#include "FGSchematic.h"
#include "Resources/FGBuildingDescriptor.h"
#include "Resources/FGEquipmentDescriptor.h"
#include "Resources/FGTapeData.h"
#include "FantisProgressionContent.generated.h"

class UWorld;

/**
 * Item descriptor for the Tier 0 fuel-free Woodcutter's Axe equipment.
 */
UCLASS()
class FANTISFACTORY_API UDesc_FF_WoodcuttersAxe : public UFGEquipmentDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_WoodcuttersAxe();
};

/**
 * Equipment Workshop recipe crafting 1x Woodcutter's Axe from Wood, Iron Rods, and Iron Plates.
 */
UCLASS()
class FANTISFACTORY_API URecipe_FF_WoodcuttersAxe : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_WoodcuttersAxe();
};

/**
 * Phase 0 / Tier 0 Milestone unlocking the Woodcutter's Axe recipe.
 */
UCLASS()
class FANTISFACTORY_API USchematic_FF_WoodcuttersAxe : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_WoodcuttersAxe();
};

/**
 * Tier 0 foundational building item crafted from timber logs (1 Wood -> 4 Planks).
 */
UCLASS()
class FANTISFACTORY_API UDesc_FF_TimberPlanks : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_TimberPlanks();
};

/**
 * Starter recipe crafting 4 Timber Planks from 1 Wood at Workbench or Guild Shaping Mill.
 */
UCLASS()
class FANTISFACTORY_API URecipe_FF_TimberPlanks : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_TimberPlanks();
};

/**
 * Tier 2 kilning recipe crafting 8 Coal (charcoal) from 4 Timber Logs in a Stone Bloomery or Workbench.
 */
UCLASS()
class FANTISFACTORY_API URecipe_FF_KilnCharcoal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_KilnCharcoal();
};

/**
 * Tier 3 Milestone ("Mechanized Logging") receiving the relocated vanilla Chainsaw recipe.
 */
UCLASS()
class FANTISFACTORY_API USchematic_FF_MechanizedLogging : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_MechanizedLogging();
};

/**
 * Building descriptor placing AFFBuildableWindmill (Tier 1 Timber Windmill).
 */
UCLASS()
class FANTISFACTORY_API UDesc_FF_TimberWindmill : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_TimberWindmill();
};

/**
 * Build Gun recipe constructing 1x Timber Windmill.
 */
UCLASS()
class FANTISFACTORY_API URecipe_FF_TimberWindmill : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_TimberWindmill();
};

/**
 * Tier 1 Milestone ("Windcraft & Timber Mills") unlocking the fuel-free Timber Windmill.
 */
UCLASS()
class FANTISFACTORY_API USchematic_FF_WindPower : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_WindPower();
};

/** Tier 3 gaseous working fluid produced by Firetube Steam Boilers and consumed by Brass Steam Turbines (0.10 MJ/L = 100 MJ/m^3). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Steam : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_Steam();
};

/** Tier 6/7 high-enthalpy gaseous working fluid produced by Mithril and Aether-Core Boilers (0.25 MJ/L = 250 MJ/m^3). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_SuperheatedSteam : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_SuperheatedSteam();
};

/** Tier 6/7 warm liquid steam exhaust returned from Condensing Steam Turbines (0 MJ/L; cooled back to Pure Spring Water in a Condensing Cooling Tower). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Condensate : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_Condensate();
};

/** Tier 3 copper-coal alloy ingot forged in the Brass Foundry. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_BrassIngot : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_BrassIngot();
};

/** Tier 3 heavy riveted brass-clad structural plate stamped from Brass Ingots. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_BoilerPlate : public UFGItemDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_BoilerPlate();
};

/** Building descriptor placing AFFBuildableSteamBoiler. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_SteamBoiler : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_SteamBoiler();
};

/** Building descriptor placing AFFBuildableSteamTurbine. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_SteamTurbine : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_SteamTurbine();
};

/** Building descriptor placing AFFBuildableMasonryWindmill. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_MasonryWindmill : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_MasonryWindmill();
};

/** Building descriptor placing AFFBuildableAetherWindSpire. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_AetherWindSpire : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_AetherWindSpire();
};

/** Building descriptor placing AFFBuildableMithrilBoiler. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_MithrilBoiler : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_MithrilBoiler();
};

/** Building descriptor placing AFFBuildableMithrilSteamTurbine. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_MithrilSteamTurbine : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_MithrilSteamTurbine();
};

/** Building descriptor placing AFFBuildableArcaneBoiler. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_ArcaneBoiler : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_ArcaneBoiler();
};

/** Building descriptor placing AFFBuildableAstralSteamDynamo. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_AstralSteamDynamo : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_AstralSteamDynamo();
};

/** Building descriptor placing AFFBuildableSteamSuperheater (Tier 4). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_SteamSuperheater : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_SteamSuperheater();
};

/** Building descriptor placing AFFBuildableDesuperheater (Tier 4). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Desuperheater : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_Desuperheater();
};

/** Building descriptor placing AFFBuildableAetherBoiler (Tier 5). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_AetherBoiler : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_AetherBoiler();
};

/** Building descriptor placing AFFBuildableCondensingMithrilTurbine (Tier 6). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_CondensingMithrilTurbine : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_CondensingMithrilTurbine();
};

/** Building descriptor placing AFFBuildableCondensingAstralDynamo (Tier 7). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_CondensingAstralDynamo : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_CondensingAstralDynamo();
};

/** Building descriptor placing AFFBuildableCoolingTower (Tier 6). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_CoolingTower : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_CoolingTower();
};

/** Building descriptor placing AFFBuildableAutomatonWaystation (4m x 4m Automaton-only mini courier depot). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_AutomatonWaystation : public UFGBuildingDescriptor
{
	GENERATED_BODY()

public:
	UDesc_FF_AutomatonWaystation();
};

/** BuildGun recipe placing Firetube Steam Boiler. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SteamBoiler : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SteamBoiler();
};

/** BuildGun recipe placing Clockwork Automaton Waystation (unlocked alongside Clockwork Automaton). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AutomatonWaystation : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AutomatonWaystation();
};

/** BuildGun recipe placing Brass Steam Turbine. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SteamTurbine : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SteamTurbine();
};

/** BuildGun recipe placing Masonry Windmill. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_MasonryWindmill : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_MasonryWindmill();
};

/** BuildGun recipe placing Tier 6 Aether Wind Spire. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AetherWindSpire : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AetherWindSpire();
};

/** BuildGun recipe placing Tier 6 Mithril Watertube Boiler Mk.2. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_MithrilBoiler : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_MithrilBoiler();
};

/** BuildGun recipe placing Tier 6 Mithril Compound Turbine (400 MW). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_MithrilSteamTurbine : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_MithrilSteamTurbine();
};

/** BuildGun recipe placing Tier 7 Runic Aether-Core Boiler Mk.3. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_ArcaneBoiler : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_ArcaneBoiler();
};

/** BuildGun recipe placing Tier 7 Astral Steam Dynamo (500 MW). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AstralSteamDynamo : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AstralSteamDynamo();
};

/** BuildGun recipe placing Tier 4 Steam Superheater. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SteamSuperheater : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SteamSuperheater();
};

/** BuildGun recipe placing Tier 4 Desuperheater Valve. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Desuperheater : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Desuperheater();
};

/** BuildGun recipe placing Tier 5 Aether-Fired Boiler. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AetherBoiler : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AetherBoiler();
};

/** BuildGun recipe placing Tier 6 Condensing Mithril Turbine (400 MW + 192 m3/min Condensate). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_CondensingMithrilTurbine : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_CondensingMithrilTurbine();
};

/** BuildGun recipe placing Tier 7 Condensing Astral Dynamo (500 MW + 192 m3/min Condensate). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_CondensingAstralDynamo : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_CondensingAstralDynamo();
};

/** BuildGun recipe placing Tier 6 Condensing Cooling Tower (4 MW, 120 m3/min Condensate -> Water). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_CoolingTower : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_CoolingTower();
};

/** Firetube Steam Boiler recipe: Anthracite Coal/Charcoal + Pure Spring Water -> High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_Coal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_Coal();
};

/** Firetube Steam Boiler recipe: Pressed Kindling + Pure Spring Water -> High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_Kindling : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_Kindling();
};

/** Firetube Steam Boiler recipe: Timber Logs + Pure Spring Water -> High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_Logs : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_Logs();
};

/** Firetube Steam Boiler recipe: Alchemical Cinder + Pure Spring Water -> High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_Cinder : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_Cinder();
};

/** Firetube Steam Boiler recipe: Compacted Coal + Pure Spring Water -> High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_CompactedCoal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_CompactedCoal();
};

/** Mithril Watertube Boiler Mk.2 recipe: Anthracite Coal + Water -> Superheated Steam (96 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk2_Coal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk2_Coal();
};

/** Mithril Watertube Boiler Mk.2 recipe: Alchemical Cinder + Water -> Superheated Steam (96 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk2_Cinder : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk2_Cinder();
};

/** Mithril Watertube Boiler Mk.2 recipe: Compacted Coal + Water -> Superheated Steam (96 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk2_CompactedCoal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk2_CompactedCoal();
};

/** Runic Aether-Core Boiler Mk.3 recipe: Anthracite Coal + Water -> Superheated Steam (120 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk3_Coal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk3_Coal();
};

/** Runic Aether-Core Boiler Mk.3 recipe: Alchemical Cinder + Water -> Superheated Steam (120 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk3_Cinder : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk3_Cinder();
};

/** Runic Aether-Core Boiler Mk.3 recipe: Compacted Coal + Water -> Superheated Steam (120 m3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk3_CompactedCoal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk3_CompactedCoal();
};

/** Runic Aether-Core Boiler Mk.3 recipe: Aether Ley-Cell + Water -> Superheated Steam (120 m3/min, -20% water). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteamMk3_LeyCell : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteamMk3_LeyCell();
};

/** Steam Superheater recipe: 150 m3/min HP Steam + 10/min Coal -> 72 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Superheat_Coal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Superheat_Coal();
};

/** Steam Superheater recipe: 150 m3/min HP Steam + 16.67/min Alchemical Cinder -> 72 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Superheat_Cinder : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Superheat_Cinder();
};

/** Steam Superheater recipe: 150 m3/min HP Steam + 4.76/min Compacted Coal -> 72 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Superheat_CompactedCoal : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Superheat_CompactedCoal();
};

/** Desuperheater Valve recipe: 48 m3/min Superheated Steam -> 120 m3/min High-Pressure Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Desuperheat_Steam : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Desuperheat_Steam();
};

/** Aether-Fired Boiler recipe: 180 m3/min Water + 20 m3/min Distilled Aether Spirits -> 69 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AetherBoiler_Spirits : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AetherBoiler_Spirits();
};

/** Aether-Fired Boiler recipe: 180 m3/min Water + 20 m3/min Verdant Spirits -> 69 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AetherBoiler_Verdant : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AetherBoiler_Verdant();
};

/** Aether-Fired Boiler recipe: 180 m3/min Water + 7.5 m3/min Turbofuel Spirits -> 69 m3/min Superheated Steam. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_AetherBoiler_Turbofuel : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_AetherBoiler_Turbofuel();
};

/** Condensing Cooling Tower recipe: 120 m3/min Warm Condensate -> 120 m3/min Pure Spring Water. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Cool_Condensate : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Cool_Condensate();
};

/** Brass Foundry recipe alloying Copper Ore + Anthracite Coal -> Brass Ingots. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_BrassIngot : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_BrassIngot();
};

/** Guild Shaping Mill recipe pressing Brass Ingots -> Boiler Plates. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_BoilerPlate : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_BoilerPlate();
};

/** Brass Foundry alternate recipe alloying pre-smelted Smelted Copper Bars + Anthracite Coal -> Brass Ingots (60/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_RefinedBrassIngot : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_RefinedBrassIngot();
};

/** Hard Drive / Runic Cipher-Slate Alternate schematic unlocking URecipe_FF_RefinedBrassIngot after Schematic_3-4. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_RefinedBrassIngot : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_RefinedBrassIngot();
};

/** Tier 4 Cobble & Gear Mason recipe conjuring Cut Stone + Sun-Gold Wire -> Timber Planks (120/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_ConjuredTimber : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_ConjuredTimber();
};

/** Tier 5 Distillation Alembic recipe pressing Brass Ingots + High-Pressure Steam -> Boiler Plates (50/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_BoilerPlate : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_BoilerPlate();
};

/** Tier 6 Distillation Alembic recipe extruding Brass Ingots + Superheated Steam -> Brass Tubing (60/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteam_BrassTubing : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteam_BrassTubing();
};

/** Tier 7 Distillation Alembic recipe synthesizing Brimstone + Superheated Steam -> Vitriol Elixir (75 m^3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SuperSteam_Vitriol : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SuperSteam_Vitriol();
};

/** Tier 5 Distillation Alembic alternate curing Alchemical Amber Resin + High-Pressure Steam -> Elastic Resin (30/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamVulcanizedRubber : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamVulcanizedRubber();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamVulcanizedRubber after Schematic_5-1 + Schematic_3-1. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamVulcanizedRubber : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamVulcanizedRubber();
};

/** Tier 5 Distillation Alembic alternate forging Crucible Steel + High-Pressure Steam -> Steel Girders (30/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamSteelGirders : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamSteelGirders();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamSteelGirders after Schematic_5-1 + Schematic_3-1 + Schematic_3-4. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamSteelGirders : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamSteelGirders();
};

/** Tier 6 Distillation Alembic alternate blasting Bog Iron + Superheated Steam -> Crucible Steel Ingots (90/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SuperSteamSteel : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SuperSteamSteel();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SuperSteamSteel after Schematic_6-5 + Schematic_5-1. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SuperSteamSteel : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SuperSteamSteel();
};

/** Tier 6 Distillation Alembic alternate growing Raw Quartz + Superheated Steam -> Quartz Crystals (60/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_HydrothermalQuartz : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_HydrothermalQuartz();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_HydrothermalQuartz after Schematic_6-5 + Schematic_5-1 + Research_Quartz_1_1. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_HydrothermalQuartz : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_HydrothermalQuartz();
};

/** Tier 7 Distillation Alembic alternate digesting Sky-Silver Ore + Superheated Steam -> Sky-Silver Slurry (240 m^3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_AutoclavedSlurry : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_AutoclavedSlurry();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_AutoclavedSlurry after Schematic_7-1 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_AutoclavedSlurry : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_AutoclavedSlurry();
};

/** Tier 7 Calcinator alternate cracking Philosophical Mercury + Superheated Steam -> Distilled Aether Spirits (120 m^3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamCrackedSpirits : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamCrackedSpirits();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamCrackedSpirits after Schematic_7-5 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamCrackedSpirits : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamCrackedSpirits();
};

/** Tier 8 Calcinator alternate catalyzing Wrought Iron Plate + Aether Vapor + Superheated Steam -> Starlight Aqua Regia (45 m^3/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamAquaRegia : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamAquaRegia();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamAquaRegia after Schematic_8-5 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamAquaRegia : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamAquaRegia();
};

/** Tier 9 Calcinator recipe tempering Assembly Director System + Astral Sigil Lattice + Superheated Steam -> The Philosopher's Stone (3.0/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_PhilosophersStone : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_PhilosophersStone();
};

/** Tier 9 Calcinator recipe crystallizing Coal + Silica + Superheated Steam -> Arcane Diamonds (20/min, non-fuel). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Steam_ArcaneDiamonds : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Steam_ArcaneDiamonds();
};

/** Tier 9 Alembic alternate sintering Astral Ingot + Superheated Steam -> Astral Sigil Lattice (60/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamAstralLattice : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamAstralLattice();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamAstralLattice after Schematic_9-1 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamAstralLattice : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamAstralLattice();
};

/** Tier 9 Calcinator alternate annealing Arcane Diamonds + Raw Quartz Crystal + Superheated Steam -> Chrono-Shards (10/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamChronoShard : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamChronoShard();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamChronoShard after Schematic_9-1 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamChronoShard : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamChronoShard();
};

/** Tier 9 Calcinator alternate casting DarkMatter + Starlight Aqua Regia + Superheated Steam -> Singularity Vessels (20/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Alt_SteamSingularityVessel : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_Alt_SteamSingularityVessel();
};

/** Hard Drive Alternate schematic unlocking URecipe_FF_Alt_SteamSingularityVessel after Schematic_9-2 + Schematic_6-5. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Alternate_SteamSingularityVessel : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Alternate_SteamSingularityVessel();
};

/** Free medieval Boombox mixtape featuring CC0 & CC BY 4.0 tavern, bard, and minstrel music. */
UCLASS()
class FANTISFACTORY_API UTape_FF_MedievalMixtape : public UFGTapeData
{
	GENERATED_BODY()

public:
	UTape_FF_MedievalMixtape();
};

/** Standalone free (0 Coupon) AWESOME Shop schematic granting the Bard's Guild medieval Boombox mixtape. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_MedievalMixtape : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Shop_MedievalMixtape();
};

/** Bard's Guild: Hearth & Tavern Ballads Boombox mixtape (7 lively medieval tavern & Celtic tracks). */
UCLASS()
class FANTISFACTORY_API UTape_FF_HearthTavern : public UFGTapeData
{
	GENERATED_BODY()

public:
	UTape_FF_HearthTavern();
};

/** Quartermaster Stall schematic unlocking UTape_FF_HearthTavern for 2 Guild Coupons. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_HearthTavernTape : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Shop_HearthTavernTape();
};

/** Artificer's Guild: Clockwork & Brassworks Boombox mixtape (6 steampunk brass & kinetic machine tracks). */
UCLASS()
class FANTISFACTORY_API UTape_FF_ClockworkBrass : public UFGTapeData
{
	GENERATED_BODY()

public:
	UTape_FF_ClockworkBrass();
};

/** Quartermaster Stall schematic unlocking UTape_FF_ClockworkBrass for 2 Guild Coupons. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_ClockworkBrassTape : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Shop_ClockworkBrassTape();
};

/** Collegium Arcana: Sanctum & Starfire Boombox mixtape (6 atmospheric arcane & medieval fantasy tracks). */
UCLASS()
class FANTISFACTORY_API UTape_FF_ArcaneSanctum : public UFGTapeData
{
	GENERATED_BODY()

public:
	UTape_FF_ArcaneSanctum();
};

/** Quartermaster Stall schematic unlocking UTape_FF_ArcaneSanctum for 2 Guild Coupons. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_ArcaneSanctumTape : public UFGSchematic
{
	GENERATED_BODY()

public:
	USchematic_FF_Shop_ArcaneSanctumTape();
};

// ---------------------------------------------------------------------------
// Phase 3 Buildables, Recipes & Quartermaster Stall Shop Packs
// ---------------------------------------------------------------------------

/** Build descriptor for the Wrought-Iron Wall Torch (Organization -> Guild Lanterns). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_WallTorch : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_WallTorch();
};

/** Recipe for Wrought-Iron Wall Torch. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_WallTorch : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_WallTorch();
};

/** Build descriptor for the Standing Iron Brazier (Organization -> Guild Lanterns). */
UCLASS()
class FANTISFACTORY_API UDesc_FF_StandingBrazier : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_StandingBrazier();
};

/** Recipe for Standing Iron Brazier. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_StandingBrazier : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_StandingBrazier();
};

/** Quartermaster Stall shop pack unlocking Wall Torch & Standing Iron Brazier. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_TorchlightPack : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_TorchlightPack();
};

/** Build descriptor for Decorative Arrival Vessel Monument. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_ArrivalVesselDecor : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_ArrivalVesselDecor();
};

/** Recipe for Decorative Arrival Vessel Monument. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_ArrivalVesselDecor : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_ArrivalVesselDecor();
};

/** Build descriptor for Thatched Straw Bale Stack prop. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Prop_HayBale : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_Prop_HayBale();
};

/** Recipe for Thatched Straw Bale Stack prop. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Prop_HayBale : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_Prop_HayBale();
};

/** Build descriptor for Guild Stillage & Oak Kegs prop. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Prop_OakKegs : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_Prop_OakKegs();
};

/** Recipe for Guild Stillage & Oak Kegs prop. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Prop_OakKegs : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_Prop_OakKegs();
};

/** Build descriptor for Guild Heraldic Banner prop. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Prop_GuildBanner : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_Prop_GuildBanner();
};

/** Recipe for Guild Heraldic Banner prop. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Prop_GuildBanner : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_Prop_GuildBanner();
};

/** Build descriptor for Supply Crates & Grain Sacks prop. */
UCLASS()
class FANTISFACTORY_API UDesc_FF_Prop_CrateStack : public UFGBuildingDescriptor
{
	GENERATED_BODY()
public:
	UDesc_FF_Prop_CrateStack();
};

/** Recipe for Supply Crates & Grain Sacks prop. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_Prop_CrateStack : public UFGRecipe
{
	GENERATED_BODY()
public:
	URecipe_FF_Prop_CrateStack();
};

/** Quartermaster Stall shop pack unlocking the Arrival Vessel Monument and Medieval Courtyard Decor props. */
UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_GuildDecorPack : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_GuildDecorPack();
};

// --- Pack 1: Guild Square & Town Commons Pack ---
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_StoneWell : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_StoneWell(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_StoneWell : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_StoneWell(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_GuildNoticeBoard : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_GuildNoticeBoard(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_GuildNoticeBoard : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_GuildNoticeBoard(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_MarketStall : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_MarketStall(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_MarketStall : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_MarketStall(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_CourtyardBench : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_CourtyardBench(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_CourtyardBench : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_CourtyardBench(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_GuildSignpost : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_GuildSignpost(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_GuildSignpost : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_GuildSignpost(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_TownCommonsPack : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_TownCommonsPack(); };

// --- Pack 2: Quarry, Mine & Smithy Yard Pack ---
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_OreStoneCart : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_OreStoneCart(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_OreStoneCart : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_OreStoneCart(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_AnvilQuench : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_AnvilQuench(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_AnvilQuench : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_AnvilQuench(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_FirewoodRack : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_FirewoodRack(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_FirewoodRack : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_FirewoodRack(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_QuarryWinch : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_QuarryWinch(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_QuarryWinch : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_QuarryWinch(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_CoalBunker : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_CoalBunker(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_CoalBunker : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_CoalBunker(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_QuarrySmithyPack : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_QuarrySmithyPack(); };

// --- Pack 3: Guild Garrison & Training Yard Pack ---
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_TrainingDummy : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_TrainingDummy(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_TrainingDummy : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_TrainingDummy(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_ArcheryTarget : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_ArcheryTarget(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_ArcheryTarget : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_ArcheryTarget(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_WeaponRack : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_WeaponRack(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_WeaponRack : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_WeaponRack(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_SentryBell : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_SentryBell(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_SentryBell : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_SentryBell(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_WallShield : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_WallShield(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_WallShield : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_WallShield(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_GarrisonTrainingPack : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_GarrisonTrainingPack(); };

// --- Pack 4: Dragon Trophies & Sky-Hunter Relics Pack + Free Dragon Pet Bonus ---
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_DragonHeadTrophy : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_DragonHeadTrophy(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_DragonHeadTrophy : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_DragonHeadTrophy(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_DragonSkullPedestal : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_DragonSkullPedestal(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_DragonSkullPedestal : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_DragonSkullPedestal(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_DragonClawUrn : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_DragonClawUrn(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_DragonClawUrn : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_DragonClawUrn(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_SkySpyglass : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_SkySpyglass(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_SkySpyglass : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_SkySpyglass(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_DragonTapestry : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_DragonTapestry(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_DragonTapestry : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_DragonTapestry(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_DragonTrophyPack : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_DragonTrophyPack(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_DragonHeadReward : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_DragonHeadReward(); };

// --- Pack 5: Alchemist's Sanctum & Arcane Study Pack ---
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_PotionCabinet : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_PotionCabinet(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_PotionCabinet : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_PotionCabinet(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_GrimoireLectern : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_GrimoireLectern(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_GrimoireLectern : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_GrimoireLectern(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_CelestialOrrery : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_CelestialOrrery(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_CelestialOrrery : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_CelestialOrrery(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_ArcaneCrystalPlinth : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_ArcaneCrystalPlinth(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_ArcaneCrystalPlinth : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_ArcaneCrystalPlinth(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_Prop_AlchemicalCauldron : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_Prop_AlchemicalCauldron(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Prop_AlchemicalCauldron : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_Prop_AlchemicalCauldron(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_AlchemistSanctumPack : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_AlchemistSanctumPack(); };

// --- Ironclad Knight Automaton (Separate Medieval Factory Cart Variant) ---
/** Equipment descriptor dispensing BP_FF_MedievalAutomaton via Equip_FF_MedievalAutomatonDispenser. */
UCLASS() class FANTISFACTORY_API UDesc_FF_MedievalAutomaton : public UFGEquipmentDescriptor { GENERATED_BODY() public: UDesc_FF_MedievalAutomaton(); };
/** Equipment Workshop recipe crafting the Ironclad Knight Automaton. */
UCLASS() class FANTISFACTORY_API URecipe_FF_MedievalAutomaton : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_MedievalAutomaton(); };
/** Guild Shop schematic unlocking the Ironclad Knight Automaton + Automaton Waystation. */
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_MedievalAutomaton : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_MedievalAutomaton(); };

// --- Fortress Drawbridges Pack (Wooden & Stone 8m x 16m Automated Drawbridges) ---
UCLASS() class FANTISFACTORY_API UDesc_FF_WoodDrawbridge : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_WoodDrawbridge(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_WoodDrawbridge : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_WoodDrawbridge(); };
UCLASS() class FANTISFACTORY_API UDesc_FF_StoneDrawbridge : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_StoneDrawbridge(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_StoneDrawbridge : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_StoneDrawbridge(); };
UCLASS() class FANTISFACTORY_API USchematic_FF_Shop_FortressDrawbridges : public UFGSchematic { GENERATED_BODY() public: USchematic_FF_Shop_FortressDrawbridges(); };

// --- Tier 6 Grand Railway Bascule Drawbridge (16m x 24m Iron-Truss Railway Drawbridge) ---
UCLASS() class FANTISFACTORY_API UDesc_FF_RailDrawbridge : public UFGBuildingDescriptor { GENERATED_BODY() public: UDesc_FF_RailDrawbridge(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_RailDrawbridge : public UFGRecipe { GENERATED_BODY() public: URecipe_FF_RailDrawbridge(); };

/**
 * Populates FantisFactory equipment/recipe/schematic CDOs, configures Tier 0-1
 * item/buildable identities and build costs, moves Recipe_Chainsaw from Tier 2
 * Schematic_2-2 into Tier 3 USchematic_FF_MechanizedLogging, and reconciles
 * existing saves on authority load.
 */
class FANTISFACTORY_API FFantisProgressionPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllProgressionOverrides();
	static void SetShowVanillaNamesInTooltips(bool bEnable);
	static bool GetShowVanillaNamesInTooltips();
	static void SyncTooltipConfigFromManager(const class UConfigManager* ConfigManager);
	static void SyncTooltipConfigFromGameInstance(class UGameInstance* GameInstance);
	static void SyncTooltipConfigFromWorld(UWorld* World);
	static void ScrubUnpatchedBuildableTooltips();
	static void RegisterResourceSinkPoints(UWorld* World, FName ModReference);
	static void ReconcileLoadedSaveRecipes(UWorld* World);
	static void SyncCompactedCoalBoilerRecipes(UWorld* World);
	static void SyncAwesomeShopSchematicsInWorld(UWorld* World);
	static void InitCustomSteamRecipeCDO(UFGRecipe* RecipeCDO, const FText& DisplayName, float DurationSec, float Priority);
	static void InitCustomAlternateSchematicCDO(UFGSchematic* SchemCDO, const FText& DisplayName, const FText& Desc, int32 TechTier);
	static void InitShopTapeSchematicCDO(UFGSchematic* SchemCDO);
	static void InitCustomShopTapeSchematicCDO(
		UFGSchematic* SchemCDO,
		const FText& DisplayName,
		const FText& Description,
		float MenuPriority);

	struct FRecipeIngredientSpec
	{
		const TCHAR* DescPath;
		const TCHAR* Label;
		int32 Amount;
	};

private:
	static void OnGatherAdditionalConveyorItemDescriptors(
		UWorld* WorldContext,
		TSet<TSubclassOf<UFGItemDescriptor>>& OutItemDescriptors);
	static void SetSingleRecipeUnlock(
		UFGSchematic* SchematicCDO,
		UClass* UnlockRecipeBPClass,
		const TSubclassOf<UFGRecipe>& RecipeClass);
	static void AppendRecipeUnlockToSchematic(
		const TCHAR* SchematicPath,
		UClass* UnlockRecipeBPClass,
		const TSubclassOf<UFGRecipe>& RecipeClass,
		const TCHAR* Label);
	static void AppendScannableResourceUnlockToSchematic(
		const TCHAR* SchematicPath,
		UClass* UnlockScannableBPClass,
		const TCHAR* ResourceDescPath,
		const TCHAR* Label);
	static void RemoveRecipeUnlockFromSchematic(
		const TCHAR* SchematicPath,
		const TCHAR* RecipePath,
		const TCHAR* Label);
	static void ApplyItemDescriptorMetadata(
		const TCHAR* DescPath,
		const TCHAR* DisplayName,
		const TCHAR* AbbreviatedName,
		const TCHAR* Description,
		const TCHAR* MeshPath,
		const TCHAR* SmallIconPath,
		const TCHAR* BigIconPath,
		const TCHAR* Label);
	static void ApplyBuildableMetadata(
		const TCHAR* BuildablePath,
		const TCHAR* DisplayName,
		const TCHAR* Description,
		const TCHAR* Label);
	static void SetRecipeIngredients(
		const TCHAR* RecipePath,
		TArrayView<const FRecipeIngredientSpec> Ingredients,
		const TCHAR* Label);
	static void SetRecipeDefinition(
		const TCHAR* RecipePath,
		TArrayView<const FRecipeIngredientSpec> Ingredients,
		TArrayView<const FRecipeIngredientSpec> Products,
		float DurationSeconds,
		const TCHAR* Label);
	static void SetSchematicCostAndMetadata(
		const TCHAR* SchematicPath,
		const TCHAR* DisplayName,
		const TCHAR* Description,
		TArrayView<const FRecipeIngredientSpec> Costs,
		float TimeToComplete,
		const TCHAR* Label);
	static void ApplyCategoryOverride(
		const TCHAR* CategoryPath,
		const TCHAR* DisplayName,
		const TCHAR* IconPath,
		const TCHAR* Label);
	static bool SyncShopSchematicFromUnlock(UFGSchematic* SchematicCDO, bool bSyncDisplayName);
	static void ApplyAwesomeShopOverrides();
	static void ApplyCustomizerPhase4Overrides();
#if !UE_SERVER
	static void ApplySchematicIcons(
		UFGSchematic* SchematicCDO,
		const TCHAR* BigIconPath,
		const TCHAR* SmallIconPath,
		const FVector2f& BrushSize,
		const TCHAR* Label);
	static void PatchAwesomeShopWidgetChrome();
	static void PatchHubLaunchButtonWidgetChrome();
#endif
};
