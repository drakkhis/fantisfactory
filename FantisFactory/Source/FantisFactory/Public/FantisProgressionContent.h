#pragma once

#include "CoreMinimal.h"
#include "FGRecipe.h"
#include "FGSchematic.h"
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
 * Populates FantisFactory equipment/recipe/schematic CDOs, moves Recipe_Chainsaw
 * from Tier 2 Schematic_2-2 into Tier 3 USchematic_FF_MechanizedLogging, and
 * reconciles existing saves on authority load.
 */
class FANTISFACTORY_API FFantisProgressionPatcher
{
public:
	static void ApplyAllProgressionOverrides();
	static void ReconcileLoadedSaveRecipes(UWorld* World);

private:
	static void SetSingleRecipeUnlock(
		UFGSchematic* SchematicCDO,
		UClass* UnlockRecipeBPClass,
		const TSubclassOf<UFGRecipe>& RecipeClass);
#if !UE_SERVER
	static void ApplySchematicIcons(
		UFGSchematic* SchematicCDO,
		const TCHAR* BigIconPath,
		const TCHAR* SmallIconPath,
		const FVector2f& BrushSize,
		const TCHAR* Label);
#endif
};
