#pragma once

#include "CoreMinimal.h"
#include "FGRecipe.h"
#include "FGSchematic.h"
#include "Resources/FGBuildingDescriptor.h"
#include "Resources/FGEquipmentDescriptor.h"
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

/**
 * Populates FantisFactory equipment/recipe/schematic CDOs, configures Tier 0-1
 * item/buildable identities and build costs, moves Recipe_Chainsaw from Tier 2
 * Schematic_2-2 into Tier 3 USchematic_FF_MechanizedLogging, and reconciles
 * existing saves on authority load.
 */
class FANTISFACTORY_API FFantisProgressionPatcher
{
public:
	static void ApplyAllProgressionOverrides();
	static void ReconcileLoadedSaveRecipes(UWorld* World);

	struct FRecipeIngredientSpec
	{
		const TCHAR* DescPath;
		const TCHAR* Label;
		int32 Amount;
	};

private:
	static void SetSingleRecipeUnlock(
		UFGSchematic* SchematicCDO,
		UClass* UnlockRecipeBPClass,
		const TSubclassOf<UFGRecipe>& RecipeClass);
	static void AppendRecipeUnlockToSchematic(
		const TCHAR* SchematicPath,
		UClass* UnlockRecipeBPClass,
		const TSubclassOf<UFGRecipe>& RecipeClass,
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
#if !UE_SERVER
	static void ApplySchematicIcons(
		UFGSchematic* SchematicCDO,
		const TCHAR* BigIconPath,
		const TCHAR* SmallIconPath,
		const FVector2f& BrushSize,
		const TCHAR* Label);
#endif
};
