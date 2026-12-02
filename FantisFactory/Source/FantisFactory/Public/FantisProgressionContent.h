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
 * Starter recipe crafting 4 Timber Planks from 1 Wood at Workbench or Timber Sawmill.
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

/** BuildGun recipe placing Firetube Steam Boiler. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_SteamBoiler : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_SteamBoiler();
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

/** Brass Foundry recipe alloying Copper Ore + Anthracite Coal -> Brass Ingots. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_BrassIngot : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_BrassIngot();
};

/** Timber Sawmill recipe pressing Brass Ingots -> Boiler Plates. */
UCLASS()
class FANTISFACTORY_API URecipe_FF_BoilerPlate : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_BoilerPlate();
};

/** Tier 4 Cobble & Gear Mason recipe transmuting Dressed Stone + Sun-Gold Wire -> Timber Logs (60/min). */
UCLASS()
class FANTISFACTORY_API URecipe_FF_ConjuredTimber : public UFGRecipe
{
	GENERATED_BODY()

public:
	URecipe_FF_ConjuredTimber();
};

/** Free medieval Boombox mixtape featuring CC0 & CC BY 4.0 tavern, bard, and minstrel music. */
UCLASS()
class FANTISFACTORY_API UTape_FF_MedievalMixtape : public UFGTapeData
{
	GENERATED_BODY()

public:
	UTape_FF_MedievalMixtape();
};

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
	static void RegisterResourceSinkPoints(UWorld* World, FName ModReference);
	static void ReconcileLoadedSaveRecipes(UWorld* World);
	static void SyncAwesomeShopSchematicsInWorld(UWorld* World);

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
