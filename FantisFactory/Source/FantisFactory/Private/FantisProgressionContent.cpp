#include "FantisProgressionContent.h"

#include "Buildables/FFBuildableSteamBoiler.h"
#include "Buildables/FFBuildableSteamTurbine.h"
#include "Buildables/FFBuildableWindmill.h"
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableGeneratorFuel.h"
#include "CoreGlobals.h"
#include "Engine/DataTable.h"
#include "EngineUtils.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "FGCategory.h"
#include "FGConveyorChainSubsystem.h"
#include "FGItemCategory.h"
#include "FGOnboardingStep.h"
#include "FGRecipeManager.h"
#include "FGResearchTree.h"
#include "FGResourceSinkSettings.h"
#include "FGResourceSinkSubsystem.h"
#include "FGSchematicCategory.h"
#include "FGSchematicManager.h"
#include "FGVehicle.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "Misc/CoreMiscDefines.h"
#include "Registry/ModContentRegistry.h"
#include "Resources/FGItemDescriptor.h"
#include "Unlocks/FGUnlock.h"
#include "Unlocks/FGUnlockGiveItem.h"
#include "Unlocks/FGUnlockRecipe.h"
#include "Unlocks/FGUnlockSchematic.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"

#if !UE_SERVER
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Image.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Styling/SlateBrush.h"
#endif

namespace
{
UClass* LoadAndKeepClass(const TCHAR* ClassPath, const TCHAR* Label)
{
	UClass* LoadedClass = LoadClass<UObject>(nullptr, ClassPath);
	if (!IsValid(LoadedClass))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisProgressionPatcher: Failed to load %s '%s'."), Label, ClassPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(LoadedClass);
	return LoadedClass;
}

template <typename AssetType>
AssetType* LoadAndKeepAsset(const TCHAR* AssetPath, const TCHAR* Label)
{
	AssetType* Loaded = LoadObject<AssetType>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisProgressionPatcher: Failed to load %s '%s'."), Label, AssetPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	return Loaded;
}

TSubclassOf<UFGItemDescriptor> LoadItemDescriptor(const TCHAR* ClassPath, const TCHAR* Label)
{
	UClass* Cls = LoadAndKeepClass(ClassPath, Label);
	return (Cls && Cls->IsChildOf(UFGItemDescriptor::StaticClass())) ? TSubclassOf<UFGItemDescriptor>(Cls) : nullptr;
}

void AppendCostEntry(TArray<FItemAmount>& OutList, const TCHAR* DescPath, const TCHAR* Label, const int32 Amount)
{
	TSubclassOf<UFGItemDescriptor> ItemClass;
	if (FCString::Strcmp(DescPath, TEXT("FF_TimberPlanks")) == 0)
	{
		ItemClass = UDesc_FF_TimberPlanks::StaticClass();
	}
	else if (FCString::Strcmp(DescPath, TEXT("FF_Steam")) == 0)
	{
		ItemClass = UDesc_FF_Steam::StaticClass();
	}
	else if (FCString::Strcmp(DescPath, TEXT("FF_BrassIngot")) == 0)
	{
		ItemClass = UDesc_FF_BrassIngot::StaticClass();
	}
	else if (FCString::Strcmp(DescPath, TEXT("FF_BoilerPlate")) == 0)
	{
		ItemClass = UDesc_FF_BoilerPlate::StaticClass();
	}
	else
	{
		ItemClass = LoadItemDescriptor(DescPath, Label);
	}
	if (ItemClass)
	{
		OutList.Emplace(ItemClass, Amount);
	}
}

TSubclassOf<UFGRecipe> LoadRecipeClass(const TCHAR* AssetPath, const TCHAR* Label)
{
	UClass* Loaded = LoadAndKeepClass(AssetPath, Label);
	return (Loaded && Loaded->IsChildOf(UFGRecipe::StaticClass())) ? TSubclassOf<UFGRecipe>(Loaded) : nullptr;
}

UClass* LoadGenericClass(const TCHAR* AssetPath, UClass* BaseClass, const TCHAR* Label)
{
	UClass* Loaded = LoadAndKeepClass(AssetPath, Label);
	return (Loaded && (!BaseClass || Loaded->IsChildOf(BaseClass))) ? Loaded : nullptr;
}

FDelegateHandle GConveyorItemDescriptorsHandle;
} // namespace

UDesc_FF_TimberPlanks::UDesc_FF_TimberPlanks()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_TimberPlanks_Name", "Timber Planks");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_TimberPlanks_Abbr", "Planks");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_TimberPlanks_Desc",
		"Sawn oak and timber planks bound in iron strapping. Foundational lumber for wooden roller belts, chests, walls, and timber joinery.");
	mStackSize = EStackSize::SS_BIG;
	mCachedStackSize = 200;
	mCanBeDiscarded = true;
	mRememberPickUp = true;
	mEnergyValue = 0.0f;
	mForm = EResourceForm::RF_SOLID;
	mMenuPriority = 2.0f;
}

URecipe_FF_TimberPlanks::URecipe_FF_TimberPlanks()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 4.0f;
	mManualManufacturingMultiplier = 0.5f;
	mManufacturingMenuPriority = 2.0f;
}

URecipe_FF_KilnCharcoal::URecipe_FF_KilnCharcoal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_KilnCharcoal_Name", "Anthracite Coal (Kiln Charcoal)");
	mManufactoringDuration = 6.0f;
	mManualManufacturingMultiplier = 0.5f;
	mManufacturingMenuPriority = 2.5f;
}

void FFantisProgressionPatcher::ApplyItemDescriptorMetadata(
	const TCHAR* DescPath,
	const TCHAR* DisplayName,
	const TCHAR* AbbreviatedName,
	const TCHAR* Description,
	const TCHAR* MeshPath,
	const TCHAR* SmallIconPath,
	const TCHAR* BigIconPath,
	const TCHAR* Label)
{
	TSubclassOf<UFGItemDescriptor> DescClass = LoadItemDescriptor(DescPath, Label);
	if (!DescClass)
	{
		return;
	}
	UFGItemDescriptor* CDO = Cast<UFGItemDescriptor>(DescClass->GetDefaultObject());
	if (!CDO)
	{
		return;
	}
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		CDO->mDisplayName = FText::FromString(DisplayName);
	}
	if (AbbreviatedName && AbbreviatedName[0] != TEXT('\0'))
	{
		CDO->mAbbreviatedDisplayName = FText::FromString(AbbreviatedName);
	}
	if (Description && Description[0] != TEXT('\0'))
	{
		CDO->mDescription = FText::FromString(Description);
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (MeshPath && MeshPath[0] != TEXT('\0'))
		{
			if (UStaticMesh* Mesh = LoadAndKeepAsset<UStaticMesh>(MeshPath, Label))
			{
				CDO->mConveyorMesh = Mesh;
			}
		}
		if (SmallIconPath && SmallIconPath[0] != TEXT('\0'))
		{
			if (UTexture2D* SmallIcon = LoadAndKeepAsset<UTexture2D>(SmallIconPath, Label))
			{
				CDO->mSmallIcon = SmallIcon;
			}
		}
		if (BigIconPath && BigIconPath[0] != TEXT('\0'))
		{
			if (UTexture2D* BigIcon = LoadAndKeepAsset<UTexture2D>(BigIconPath, Label))
			{
				CDO->mPersistentBigIcon = BigIcon;
			}
		}
	}
#else
	(void)MeshPath;
	(void)SmallIconPath;
	(void)BigIconPath;
#endif
}

void FFantisProgressionPatcher::ApplyBuildableMetadata(
	const TCHAR* BuildablePath,
	const TCHAR* DisplayName,
	const TCHAR* Description,
	const TCHAR* Label)
{
	UClass* BuildableClass = LoadGenericClass(BuildablePath, AFGBuildable::StaticClass(), Label);
	if (!BuildableClass)
	{
		return;
	}
	AFGBuildable* CDO = Cast<AFGBuildable>(BuildableClass->GetDefaultObject());
	if (!CDO)
	{
		return;
	}
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		CDO->mDisplayName = FText::FromString(DisplayName);
	}
	if (Description && Description[0] != TEXT('\0'))
	{
		CDO->mDescription = FText::FromString(Description);
	}
}

void FFantisProgressionPatcher::SetRecipeIngredients(
	const TCHAR* RecipePath,
	TArrayView<const FRecipeIngredientSpec> Ingredients,
	const TCHAR* Label)
{
	TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RecipePath, Label);
	if (!RecipeClass)
	{
		return;
	}
	UFGRecipe* RecipeCDO = Cast<UFGRecipe>(RecipeClass->GetDefaultObject());
	if (!RecipeCDO)
	{
		return;
	}
	TArray<FItemAmount> NewIngredients;
	NewIngredients.Reserve(Ingredients.Num());
	for (const FRecipeIngredientSpec& Spec : Ingredients)
	{
		AppendCostEntry(NewIngredients, Spec.DescPath, Spec.Label, Spec.Amount);
	}
	if (NewIngredients.Num() > 0)
	{
		RecipeCDO->mIngredients = MoveTemp(NewIngredients);
		if (RecipeCDO->mProduct.Num() > 0)
		{
			RecipeCDO->mDisplayNameOverride = false;
		}
	}
}

void FFantisProgressionPatcher::SetRecipeDefinition(
	const TCHAR* RecipePath,
	TArrayView<const FRecipeIngredientSpec> Ingredients,
	TArrayView<const FRecipeIngredientSpec> Products,
	const float DurationSeconds,
	const TCHAR* Label)
{
	TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RecipePath, Label);
	if (!RecipeClass)
	{
		return;
	}
	UFGRecipe* RecipeCDO = Cast<UFGRecipe>(RecipeClass->GetDefaultObject());
	if (!RecipeCDO)
	{
		return;
	}
	TArray<FItemAmount> NewIngredients;
	NewIngredients.Reserve(Ingredients.Num());
	for (const FRecipeIngredientSpec& Spec : Ingredients)
	{
		AppendCostEntry(NewIngredients, Spec.DescPath, Spec.Label, Spec.Amount);
	}
	if (NewIngredients.Num() > 0)
	{
		RecipeCDO->mIngredients = MoveTemp(NewIngredients);
	}
	TArray<FItemAmount> NewProducts;
	NewProducts.Reserve(Products.Num());
	for (const FRecipeIngredientSpec& Spec : Products)
	{
		AppendCostEntry(NewProducts, Spec.DescPath, Spec.Label, Spec.Amount);
	}
	if (NewProducts.Num() > 0)
	{
		RecipeCDO->mProduct = MoveTemp(NewProducts);
		RecipeCDO->mDisplayNameOverride = false;
	}
	if (DurationSeconds > 0.0f)
	{
		RecipeCDO->mManufactoringDuration = DurationSeconds;
	}
}

void FFantisProgressionPatcher::SetSchematicCostAndMetadata(
	const TCHAR* SchematicPath,
	const TCHAR* DisplayName,
	const TCHAR* Description,
	TArrayView<const FRecipeIngredientSpec> Costs,
	const float TimeToComplete,
	const TCHAR* Label)
{
	UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
	if (!SchemClass)
	{
		return;
	}
	UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject());
	if (!SchemCDO)
	{
		return;
	}
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		SchemCDO->mDisplayName = FText::FromString(DisplayName);
	}
	if (Description && Description[0] != TEXT('\0'))
	{
		SchemCDO->mDescription = FText::FromString(Description);
	}
	if (TimeToComplete >= 0.0f)
	{
		SchemCDO->mTimeToComplete = TimeToComplete;
	}
	TArray<FItemAmount> NewCost;
	NewCost.Reserve(Costs.Num());
	for (const FRecipeIngredientSpec& Spec : Costs)
	{
		AppendCostEntry(NewCost, Spec.DescPath, Spec.Label, Spec.Amount);
	}
	if (NewCost.Num() > 0)
	{
		SchemCDO->mCost = MoveTemp(NewCost);
	}
}

void FFantisProgressionPatcher::AppendRecipeUnlockToSchematic(
	const TCHAR* SchematicPath,
	UClass* UnlockRecipeBPClass,
	const TSubclassOf<UFGRecipe>& RecipeClass,
	const TCHAR* Label)
{
	if (!RecipeClass)
	{
		return;
	}
	UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
	if (!SchemClass)
	{
		return;
	}
	UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject());
	if (!SchemCDO)
	{
		return;
	}
	for (TObjectPtr<UFGUnlock>& Unlock : SchemCDO->mUnlocks)
	{
		if (UFGUnlockRecipe* RecipeUnlock = Cast<UFGUnlockRecipe>(Unlock.Get()))
		{
			RecipeUnlock->mRecipes.AddUnique(RecipeClass);
			return;
		}
	}
	UClass* UnlockClass = IsValid(UnlockRecipeBPClass) ? UnlockRecipeBPClass : UFGUnlockRecipe::StaticClass();
	UFGUnlockRecipe* NewUnlock = NewObject<UFGUnlockRecipe>(SchemCDO, UnlockClass);
	if (NewUnlock)
	{
		NewUnlock->mRecipes.AddUnique(RecipeClass);
		FFantisFactoryModule::KeepAssetAlive(NewUnlock);
		SchemCDO->mUnlocks.Add(NewUnlock);
	}
}

void FFantisProgressionPatcher::RemoveRecipeUnlockFromSchematic(
	const TCHAR* SchematicPath,
	const TCHAR* RecipePath,
	const TCHAR* Label)
{
	UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
	TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RecipePath, Label);
	if (!SchemClass || !RecipeClass)
	{
		return;
	}
	if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
	{
		for (TObjectPtr<UFGUnlock>& Unlock : SchemCDO->mUnlocks)
		{
			if (UFGUnlockRecipe* RecipeUnlock = Cast<UFGUnlockRecipe>(Unlock.Get()))
			{
				RecipeUnlock->mRecipes.Remove(RecipeClass);
			}
		}
	}
}

void FFantisProgressionPatcher::SetSingleRecipeUnlock(
	UFGSchematic* SchematicCDO,
	UClass* UnlockRecipeBPClass,
	const TSubclassOf<UFGRecipe>& RecipeClass)
{
	if (!IsValid(SchematicCDO) || !IsValid(UnlockRecipeBPClass) || !IsValid(RecipeClass))
	{
		return;
	}

	UFGUnlockRecipe* UnlockObj = nullptr;
	if (SchematicCDO->mUnlocks.Num() == 1 && IsValid(SchematicCDO->mUnlocks[0]) && SchematicCDO->mUnlocks[0]->IsA(UnlockRecipeBPClass))
	{
		UnlockObj = Cast<UFGUnlockRecipe>(SchematicCDO->mUnlocks[0]);
	}
	else
	{
		UnlockObj = NewObject<UFGUnlockRecipe>(SchematicCDO, UnlockRecipeBPClass);
	}

	if (IsValid(UnlockObj))
	{
		FFantisFactoryModule::KeepAssetAlive(UnlockObj);
		UnlockObj->mRecipes.Reset();
		UnlockObj->mRecipes.AddUnique(RecipeClass);
		SchematicCDO->mUnlocks.Reset();
		SchematicCDO->mUnlocks.Add(UnlockObj);
	}
}

#if !UE_SERVER
void FFantisProgressionPatcher::ApplySchematicIcons(
	UFGSchematic* SchematicCDO,
	const TCHAR* BigIconPath,
	const TCHAR* SmallIconPath,
	const FVector2f& BrushSize,
	const TCHAR* Label)
{
	if (IsRunningDedicatedServer() || !IsValid(SchematicCDO))
	{
		return;
	}

	if (UTexture2D* BigTex = LoadAndKeepAsset<UTexture2D>(BigIconPath, Label))
	{
		SchematicCDO->mSchematicIcon.SetResourceObject(BigTex);
		SchematicCDO->mSchematicIcon.DrawAs = ESlateBrushDrawType::Image;
		SchematicCDO->mSchematicIcon.SetImageSize(BrushSize);
	}

	if (SmallIconPath != nullptr)
	{
		if (UTexture2D* SmallTex = LoadAndKeepAsset<UTexture2D>(SmallIconPath, Label))
		{
			SchematicCDO->mSmallSchematicIcon = SmallTex;
		}
	}
}
#endif

UDesc_FF_WoodcuttersAxe::UDesc_FF_WoodcuttersAxe()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_WoodcuttersAxe_Name", "Woodcutter's Axe");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_WoodcuttersAxe_Desc",
		"A heavy iron-shod oak felling axe. Chops down trees and clears surrounding brush rapidly with zero fuel required.");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_WoodcuttersAxe_Abbr", "Axe");
	mStackSize = EStackSize::SS_ONE;
	mCachedStackSize = 1;
	mForm = EResourceForm::RF_SOLID;
	mEquipmentClass = AFFWoodcuttersAxe::StaticClass();
	mMenuPriority = -1.0f;
}

URecipe_FF_WoodcuttersAxe::URecipe_FF_WoodcuttersAxe()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 8.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = -1.0f;
}

USchematic_FF_WoodcuttersAxe::USchematic_FF_WoodcuttersAxe()
{
	mType = ESchematicType::EST_Milestone;
	mDisplayName = NSLOCTEXT("FantisFactory", "Schematic_WoodcuttersAxe_Name", "Woodcutter's Axe");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Schematic_WoodcuttersAxe_Desc",
		"Unlocks the fuel-free Woodcutter's Axe at the Equipment Workshop for harvesting timber and clearing frontier brush.");
	mTechTier = 0;
	mMenuPriority = 6.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_MechanizedLogging::USchematic_FF_MechanizedLogging()
{
	mType = ESchematicType::EST_Milestone;
	mDisplayName = NSLOCTEXT("FantisFactory", "Schematic_MechanizedLogging_Name", "Mechanized Logging");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Schematic_MechanizedLogging_Desc",
		"Unlocks the Boiler-Plate Steam-Driven Timber Saw for rapid, wide-area forest clearing.");
	mTechTier = 3;
	mMenuPriority = 5.0f;
	mTimeToComplete = 180.0f;
}

UDesc_FF_TimberWindmill::UDesc_FF_TimberWindmill()
{
	mBuildableClass = AFFBuildableWindmill::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 1.5f;
}

URecipe_FF_TimberWindmill::URecipe_FF_TimberWindmill()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 1.5f;
}

USchematic_FF_WindPower::USchematic_FF_WindPower()
{
	mType = ESchematicType::EST_Milestone;
	mDisplayName = NSLOCTEXT("FantisFactory", "Schematic_WindPower_Name", "Windcraft & Timber Mills");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Schematic_WindPower_Desc",
		"Harnesses hillside winds with fuel-free Timber Windmills to ease early Hearth Burner tending.");
	mTechTier = 1;
	mMenuPriority = 4.0f;
	mTimeToComplete = 90.0f;
}

UDesc_FF_Steam::UDesc_FF_Steam()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_Steam_Name", "High-Pressure Steam");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_Steam_Abbr", "Steam");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_Steam_Desc",
		"Superheated working steam pressurized inside copper boilers. Drives Brass Steam Turbines to generate 150 MW cleanly with zero exhaust byproducts.");
	mForm = EResourceForm::RF_GAS;
	mStackSize = EStackSize::SS_FLUID;
	mCachedStackSize = 50000;
	mCanBeDiscarded = true;
	mRememberPickUp = false;
	mEnergyValue = FantisFactoryCore::kTier3SteamEnergyMJPerLiter;
	mFluidColor = FColor(232, 236, 240, 255);
	mGasColor = FColor(232, 236, 240, 255);
	mMenuPriority = 3.0f;
}

UDesc_FF_BrassIngot::UDesc_FF_BrassIngot()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_BrassIngot_Name", "Brass Ingot");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_BrassIngot_Abbr", "Brass");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_BrassIngot_Desc",
		"Golden copper-rich alloy smelted in a Brass Foundry. Machined into corrosion-proof Brass Tubing and riveted Boiler Plates.");
	mForm = EResourceForm::RF_SOLID;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mRememberPickUp = true;
	mEnergyValue = 0.0f;
	mMenuPriority = 3.1f;
}

UDesc_FF_BoilerPlate::UDesc_FF_BoilerPlate()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_BoilerPlate_Name", "Boiler Plate");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_BoilerPlate_Abbr", "Boiler Plate");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_BoilerPlate_Desc",
		"Heavy riveted brass-and-iron pressure vessel plate stamped for high-head steam fittings and Tier 4 alchemy.");
	mForm = EResourceForm::RF_SOLID;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mRememberPickUp = true;
	mEnergyValue = 0.0f;
	mMenuPriority = 3.2f;
}

UDesc_FF_SteamBoiler::UDesc_FF_SteamBoiler()
{
	mBuildableClass = AFFBuildableSteamBoiler::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.0f;
}

UDesc_FF_SteamTurbine::UDesc_FF_SteamTurbine()
{
	mBuildableClass = AFFBuildableSteamTurbine::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.5f;
}

UDesc_FF_MasonryWindmill::UDesc_FF_MasonryWindmill()
{
	mBuildableClass = AFFBuildableMasonryWindmill::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 1.8f;
}

URecipe_FF_SteamBoiler::URecipe_FF_SteamBoiler()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.0f;
}

URecipe_FF_SteamTurbine::URecipe_FF_SteamTurbine()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.5f;
}

URecipe_FF_MasonryWindmill::URecipe_FF_MasonryWindmill()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 1.8f;
}

URecipe_FF_Steam_Coal::URecipe_FF_Steam_Coal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SteamCoal_Name", "High-Pressure Steam (Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier3BoilerCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.0f;
}

URecipe_FF_Steam_Kindling::URecipe_FF_Steam_Kindling()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SteamKindling_Name", "High-Pressure Steam (Kindling)");
	mManufactoringDuration = FantisFactoryCore::kTier3BoilerKindlingCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.1f;
}

URecipe_FF_Steam_Logs::URecipe_FF_Steam_Logs()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SteamLogs_Name", "High-Pressure Steam (Timber)");
	mManufactoringDuration = FantisFactoryCore::kTier3BoilerCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.2f;
}

URecipe_FF_BrassIngot::URecipe_FF_BrassIngot()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 4.0f;
	mManualManufacturingMultiplier = 0.5f;
	mManufacturingMenuPriority = 3.3f;
}

URecipe_FF_BoilerPlate::URecipe_FF_BoilerPlate()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 4.0f;
	mManualManufacturingMultiplier = 0.5f;
	mManufacturingMenuPriority = 3.4f;
}

URecipe_FF_ConjuredTimber::URecipe_FF_ConjuredTimber()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_ConjuredTimber_Name", "Conjured Timber");
	mManufactoringDuration = FantisFactoryCore::kConjuredTimberCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.0f;
}

void FFantisProgressionPatcher::ApplyAllProgressionOverrides()
{
	if (IsRunningCommandlet())
	{
		return;
	}

	static const TCHAR* kDescWoodPath = TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_Wood.Desc_Wood_C");
	static const TCHAR* kDescIronRodPath = TEXT("/Game/FactoryGame/Resource/Parts/IronRod/Desc_IronRod.Desc_IronRod_C");
	static const TCHAR* kDescIronPlatePath = TEXT("/Game/FactoryGame/Resource/Parts/IronPlate/Desc_IronPlate.Desc_IronPlate_C");
	static const TCHAR* kDescSteelBeamPath = TEXT("/Game/FactoryGame/Resource/Parts/SteelPlate/Desc_SteelPlate.Desc_SteelPlate_C");
	static const TCHAR* kDescSteelPipePath = TEXT("/Game/FactoryGame/Resource/Parts/SteelPipe/Desc_SteelPipe.Desc_SteelPipe_C");
	static const TCHAR* kDescRotorPath = TEXT("/Game/FactoryGame/Resource/Parts/Rotor/Desc_Rotor.Desc_Rotor_C");
	static const TCHAR* kDescBiofuelPath = TEXT("/Game/FactoryGame/Resource/Parts/BioFuel/Desc_Biofuel.Desc_Biofuel_C");

	static const TCHAR* kCatHandsPath = TEXT("/Game/FactoryGame/Resource/ItemCategories/Cat_Hands.Cat_Hands_C");
	static const TCHAR* kWorkshopCompPath = TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BP_WorkshopComponent.BP_WorkshopComponent_C");
	static const TCHAR* kSCLogisticsPath = TEXT("/Game/FactoryGame/Schematics/SchematicCategories/SC_Logistics.SC_Logistics_C");
	static const TCHAR* kUnlockRecipeBPPath = TEXT("/Game/FactoryGame/Unlocks/BP_UnlockRecipe.BP_UnlockRecipe_C");
	static const TCHAR* kRecipeChainsawPath = TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Chainsaw.Recipe_Chainsaw_C");
	static const TCHAR* kSchematic2_2Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-2.Schematic_2-2_C");

	UClass* HandsCatClass = LoadAndKeepClass(kCatHandsPath, TEXT("Cat_Hands"));
	UClass* SCLogisticsClass = LoadAndKeepClass(kSCLogisticsPath, TEXT("SC_Logistics"));
	UClass* UnlockRecipeBPClass = LoadAndKeepClass(kUnlockRecipeBPPath, TEXT("BP_UnlockRecipe"));
	UClass* RecipeChainsawClass = LoadAndKeepClass(kRecipeChainsawPath, TEXT("Recipe_Chainsaw"));

	// 1. Pre-load axe mesh on AFFWoodcuttersAxe CDO
	if (AFFWoodcuttersAxe* AxeCDO = GetMutableDefault<AFFWoodcuttersAxe>())
	{
		AxeCDO->EnsureAxeMeshLoaded();
	}

	// 2. Configure UDesc_FF_WoodcuttersAxe CDO
	if (UDesc_FF_WoodcuttersAxe* DescCDO = GetMutableDefault<UDesc_FF_WoodcuttersAxe>())
	{
		DescCDO->mStackSize = EStackSize::SS_ONE;
		DescCDO->UpdateCachedStackSize();
		if (DescCDO->mCachedStackSize <= 0)
		{
			DescCDO->mCachedStackSize = 1;
		}
		DescCDO->mEquipmentClass = AFFWoodcuttersAxe::StaticClass();
		if (HandsCatClass && HandsCatClass->IsChildOf(UFGCategory::StaticClass()))
		{
			DescCDO->mCategory = HandsCatClass;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (UTexture2D* SmallIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodcuttersAxe_256.T_Icon_WoodcuttersAxe_256"),
				TEXT("T_Icon_WoodcuttersAxe_256")))
			{
				DescCDO->mSmallIcon = SmallIcon;
			}
			if (UTexture2D* BigIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodcuttersAxe_512.T_Icon_WoodcuttersAxe_512"),
				TEXT("T_Icon_WoodcuttersAxe_512")))
			{
				DescCDO->mPersistentBigIcon = BigIcon;
			}
			if (UStaticMesh* AxeMesh = LoadAndKeepAsset<UStaticMesh>(
				TEXT("/FantisFactory/Tier00/Equipment/SM_FF_WoodcuttersAxe.SM_FF_WoodcuttersAxe"),
				TEXT("SM_FF_WoodcuttersAxe")))
			{
				DescCDO->mConveyorMesh = AxeMesh;
			}
		}
#endif
	}

	// 3. Configure URecipe_FF_WoodcuttersAxe CDO (crafted at Equipment Workshop)
	if (URecipe_FF_WoodcuttersAxe* RecipeCDO = GetMutableDefault<URecipe_FF_WoodcuttersAxe>())
	{
		RecipeCDO->mIngredients.Reset();
		AppendCostEntry(RecipeCDO->mIngredients, kDescWoodPath, TEXT("Desc_Wood"), 6);
		AppendCostEntry(RecipeCDO->mIngredients, kDescIronRodPath, TEXT("Desc_IronRod"), 4);
		AppendCostEntry(RecipeCDO->mIngredients, kDescIronPlatePath, TEXT("Desc_IronPlate"), 6);

		RecipeCDO->mProduct.Reset();
		RecipeCDO->mProduct.Emplace(TSubclassOf<UFGItemDescriptor>(UDesc_FF_WoodcuttersAxe::StaticClass()), 1);

		RecipeCDO->mProducedIn.Reset();
		if (UClass* WorkshopClass = LoadAndKeepClass(kWorkshopCompPath, TEXT("BP_WorkshopComponent")))
		{
			RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkshopClass));
		}
	}

	// 4. Configure Tier 0 Milestone: USchematic_FF_WoodcuttersAxe
	if (USchematic_FF_WoodcuttersAxe* AxeSchemCDO = GetMutableDefault<USchematic_FF_WoodcuttersAxe>())
	{
		if (SCLogisticsClass && SCLogisticsClass->IsChildOf(UFGSchematicCategory::StaticClass()))
		{
			AxeSchemCDO->mSchematicCategory = SCLogisticsClass;
		}
		AxeSchemCDO->mCost.Reset();
		AppendCostEntry(AxeSchemCDO->mCost, kDescIronRodPath, TEXT("Desc_IronRod"), 15);
		AppendCostEntry(AxeSchemCDO->mCost, kDescIronPlatePath, TEXT("Desc_IronPlate"), 10);
		AppendCostEntry(AxeSchemCDO->mCost, kDescWoodPath, TEXT("Desc_Wood"), 20);

		SetSingleRecipeUnlock(AxeSchemCDO, UnlockRecipeBPClass, URecipe_FF_WoodcuttersAxe::StaticClass());

#if WITH_EDITORONLY_DATA
		AxeSchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		ApplySchematicIcons(
			AxeSchemCDO,
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodcuttersAxe_512.T_Icon_WoodcuttersAxe_512"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodcuttersAxe_256.T_Icon_WoodcuttersAxe_256"),
			FVector2f(256.0f, 256.0f),
			TEXT("WoodcuttersAxeSchematicIcon"));
#endif
	}

	// 5. Configure Tier 3 Milestone: USchematic_FF_MechanizedLogging (Relocated Chainsaw -> Steam-Driven Timber Saw)
	if (USchematic_FF_MechanizedLogging* ChainsawSchemCDO = GetMutableDefault<USchematic_FF_MechanizedLogging>())
	{
		if (SCLogisticsClass && SCLogisticsClass->IsChildOf(UFGSchematicCategory::StaticClass()))
		{
			ChainsawSchemCDO->mSchematicCategory = SCLogisticsClass;
		}
		ChainsawSchemCDO->mCost.Reset();
		AppendCostEntry(ChainsawSchemCDO->mCost, TEXT("FF_BoilerPlate"), TEXT("FF_BoilerPlate"), 50);
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 50);
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescSteelPipePath, TEXT("Desc_SteelPipe"), 100);
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescBiofuelPath, TEXT("Desc_Biofuel"), 100);

		if (RecipeChainsawClass && RecipeChainsawClass->IsChildOf(UFGRecipe::StaticClass()))
		{
			SetSingleRecipeUnlock(ChainsawSchemCDO, UnlockRecipeBPClass, TSubclassOf<UFGRecipe>(RecipeChainsawClass));
		}

#if WITH_EDITORONLY_DATA
		ChainsawSchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		ApplySchematicIcons(
			ChainsawSchemCDO,
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_BoilerPlate_512.T_Icon_BoilerPlate_512"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_BoilerPlate_256.T_Icon_BoilerPlate_256"),
			FVector2f(256.0f, 256.0f),
			TEXT("MechanizedLoggingSchematicIcon"));
#endif
	}

	// 6. Patch Tier 2 Schematic_2-2 ("Obstacle Clearing" -> "Charcoal & Fuel Refining"):
	//    Remove Recipe_Chainsaw_C, add URecipe_FF_KilnCharcoal, and keep Pressed Kindling + Inventory Slots intact.
	if (UClass* Schematic2_2Class = LoadAndKeepClass(kSchematic2_2Path, TEXT("Schematic_2-2")))
	{
		if (UFGSchematic* Schem2_2CDO = Cast<UFGSchematic>(Schematic2_2Class->GetDefaultObject()))
		{
			if (RecipeChainsawClass && RecipeChainsawClass->IsChildOf(UFGRecipe::StaticClass()))
			{
				const TSubclassOf<UFGRecipe> ChainsawRecipeSub(RecipeChainsawClass);
				for (UFGUnlock* Unlock : Schem2_2CDO->mUnlocks)
				{
					if (UFGUnlockRecipe* UnlockRecipe = Cast<UFGUnlockRecipe>(Unlock))
					{
						UnlockRecipe->mRecipes.Remove(ChainsawRecipeSub);
					}
				}
			}

			Schem2_2CDO->mDisplayName = NSLOCTEXT(
				"FantisFactory",
				"Schematic_CharcoalFuelRefining_Name",
				"Charcoal & Fuel Refining");

#if !UE_SERVER
			ApplySchematicIcons(
				Schem2_2CDO,
				TEXT("/FantisFactory/Tier02/Icons/T_Icon_KilnCharcoal_512.T_Icon_KilnCharcoal_512"),
				TEXT("/FantisFactory/Tier02/Icons/T_Icon_KilnCharcoal_256.T_Icon_KilnCharcoal_256"),
				FVector2f(256.0f, 256.0f),
				TEXT("CharcoalFuelSchematicIcon"));
#endif
		}
	}
	AppendRecipeUnlockToSchematic(
		kSchematic2_2Path,
		UnlockRecipeBPClass,
		URecipe_FF_KilnCharcoal::StaticClass(),
		TEXT("Schematic_2-2_KilnCharcoal"));

	// 5. Configure UDesc_FF_TimberPlanks, URecipe_FF_TimberPlanks & URecipe_FF_KilnCharcoal
	static const TCHAR* kDescPlanksPath = TEXT("FF_TimberPlanks");
	static const TCHAR* kDescLeavesPath = TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_Leaves.Desc_Leaves_C");
	static const TCHAR* kDescStonePath = TEXT("/Game/FactoryGame/Resource/RawResources/Stone/Desc_Stone.Desc_Stone_C");
	static const TCHAR* kDescOreIronPath = TEXT("/Game/FactoryGame/Resource/RawResources/OreIron/Desc_OreIron.Desc_OreIron_C");
	static const TCHAR* kDescOreCopperPath = TEXT("/Game/FactoryGame/Resource/RawResources/OreCopper/Desc_OreCopper.Desc_OreCopper_C");
	static const TCHAR* kDescCementPath = TEXT("/Game/FactoryGame/Resource/Parts/Cement/Desc_Cement.Desc_Cement_C");
	static const TCHAR* kDescIronIngotPath = TEXT("/Game/FactoryGame/Resource/Parts/IronIngot/Desc_IronIngot.Desc_IronIngot_C");
	static const TCHAR* kDescIronScrewPath = TEXT("/Game/FactoryGame/Resource/Parts/IronScrew/Desc_IronScrew.Desc_IronScrew_C");
	static const TCHAR* kDescCopperIngotPath = TEXT("/Game/FactoryGame/Resource/Parts/CopperIngot/Desc_CopperIngot.Desc_CopperIngot_C");
	static const TCHAR* kDescWirePath = TEXT("/Game/FactoryGame/Resource/Parts/Wire/Desc_Wire.Desc_Wire_C");
	static const TCHAR* kDescCablePath = TEXT("/Game/FactoryGame/Resource/Parts/Cable/Desc_Cable.Desc_Cable_C");
	static const TCHAR* kDescPortableMinerPath = TEXT("/Game/FactoryGame/Resource/Equipment/PortableMiner/BP_ItemDescriptorPortableMiner.BP_ItemDescriptorPortableMiner_C");
	static const TCHAR* kDescCoalPath = TEXT("/Game/FactoryGame/Resource/RawResources/Coal/Desc_Coal.Desc_Coal_C");
	static const TCHAR* kDescReinforcedPlatePath = TEXT("/Game/FactoryGame/Resource/Parts/IronPlateReinforced/Desc_IronPlateReinforced.Desc_IronPlateReinforced_C");
	static const TCHAR* kDescModularFramePath = TEXT("/Game/FactoryGame/Resource/Parts/ModularFrame/Desc_ModularFrame.Desc_ModularFrame_C");
	static const TCHAR* kDescCopperSheetPath = TEXT("/Game/FactoryGame/Resource/Parts/CopperSheet/Desc_CopperSheet.Desc_CopperSheet_C");
	static const TCHAR* kDescPhase1PartPath = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_1.Desc_SpaceElevatorPart_1_C");
	static const TCHAR* kDescPhase2PartPath = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_2.Desc_SpaceElevatorPart_2_C");
	static const TCHAR* kDescCouponPath = TEXT("/Game/FactoryGame/Resource/Parts/ResourceSinkCoupon/Desc_ResourceSinkCoupon.Desc_ResourceSinkCoupon_C");
	static const TCHAR* kDescBiomassPath = TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_GenericBiomass.Desc_GenericBiomass_C");
	static const TCHAR* kDescWaterPath = TEXT("/Game/FactoryGame/Resource/RawResources/Water/Desc_Water.Desc_Water_C");
	static const TCHAR* kDescSteelIngotPath = TEXT("/Game/FactoryGame/Resource/Parts/SteelIngot/Desc_SteelIngot.Desc_SteelIngot_C");
	static const TCHAR* kDescSulfurPath = TEXT("/Game/FactoryGame/Resource/RawResources/Sulfur/Desc_Sulfur.Desc_Sulfur_C");
	static const TCHAR* kDescOreGoldPath = TEXT("/Game/FactoryGame/Resource/RawResources/OreGold/Desc_OreGold.Desc_OreGold_C");
	static const TCHAR* kDescGoldIngotPath = TEXT("/Game/FactoryGame/Resource/Parts/GoldIngot/Desc_GoldIngot.Desc_GoldIngot_C");
	static const TCHAR* kDescHighSpeedWirePath = TEXT("/Game/FactoryGame/Resource/Parts/HighSpeedWire/Desc_HighSpeedWire.Desc_HighSpeedWire_C");
	static const TCHAR* kDescGunpowderPath = TEXT("/Game/FactoryGame/Resource/Parts/GunPowder/Desc_Gunpowder.Desc_Gunpowder_C");
	static const TCHAR* kDescSteelPlateReinforcedPath = TEXT("/Game/FactoryGame/Resource/Parts/SteelPlateReinforced/Desc_SteelPlateReinforced.Desc_SteelPlateReinforced_C");
	static const TCHAR* kDescStatorPath = TEXT("/Game/FactoryGame/Resource/Parts/Stator/Desc_Stator.Desc_Stator_C");
	static const TCHAR* kDescMotorPath = TEXT("/Game/FactoryGame/Resource/Parts/Motor/Desc_Motor.Desc_Motor_C");
	static const TCHAR* kDescCircuitBoardPath = TEXT("/Game/FactoryGame/Resource/Parts/CircuitBoard/Desc_CircuitBoard.Desc_CircuitBoard_C");
	static const TCHAR* kDescPhase3PartPath = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_3.Desc_SpaceElevatorPart_3_C");
	static const TCHAR* kDescModularFrameHeavyPath = TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameHeavy/Desc_ModularFrameHeavy.Desc_ModularFrameHeavy_C");
	static const TCHAR* kDescSteamPath = TEXT("FF_Steam");
	static const TCHAR* kDescBrassIngotPath = TEXT("FF_BrassIngot");
	static const TCHAR* kDescBoilerPlatePath = TEXT("FF_BoilerPlate");

	if (UDesc_FF_TimberPlanks* PlanksCDO = GetMutableDefault<UDesc_FF_TimberPlanks>())
	{
		PlanksCDO->mStackSize = EStackSize::SS_BIG;
		PlanksCDO->UpdateCachedStackSize();
		if (PlanksCDO->mCachedStackSize <= 0)
		{
			PlanksCDO->mCachedStackSize = 200;
		}
		if (UClass* CatStd = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Resource/ItemCategories/Cat_StandardParts.Cat_StandardParts_C"),
			TEXT("Cat_StandardParts"));
			CatStd && CatStd->IsChildOf(UFGCategory::StaticClass()))
		{
			PlanksCDO->mCategory = CatStd;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (UStaticMesh* PlanksMesh = LoadAndKeepAsset<UStaticMesh>(
				TEXT("/FantisFactory/Tier00/Items/SM_FF_TimberPlanks.SM_FF_TimberPlanks"),
				TEXT("SM_FF_TimberPlanks")))
			{
				PlanksCDO->mConveyorMesh = PlanksMesh;
			}
			if (UTexture2D* SmallIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPlanks_256.T_Icon_TimberPlanks_256"),
				TEXT("T_Icon_TimberPlanks_256")))
			{
				PlanksCDO->mSmallIcon = SmallIcon;
			}
			if (UTexture2D* BigIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPlanks_512.T_Icon_TimberPlanks_512"),
				TEXT("T_Icon_TimberPlanks_512")))
			{
				PlanksCDO->mPersistentBigIcon = BigIcon;
			}
		}
#endif
	}

	if (URecipe_FF_TimberPlanks* PlanksRecipeCDO = GetMutableDefault<URecipe_FF_TimberPlanks>())
	{
		PlanksRecipeCDO->mIngredients.Reset();
		AppendCostEntry(PlanksRecipeCDO->mIngredients, kDescWoodPath, TEXT("Desc_Wood"), FantisFactoryCore::kTimberPlanksLogInput);

		PlanksRecipeCDO->mProduct.Reset();
		PlanksRecipeCDO->mProduct.Emplace(UDesc_FF_TimberPlanks::StaticClass(), FantisFactoryCore::kTimberPlanksOutput);

		PlanksRecipeCDO->mProducedIn.Reset();
		if (UClass* ConstructorClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
			TEXT("Build_ConstructorMk1")))
		{
			PlanksRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(ConstructorClass));
		}
		if (UClass* WorkBenchCompClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BP_WorkBenchComponent.BP_WorkBenchComponent_C"),
			TEXT("BP_WorkBenchComponent")))
		{
			PlanksRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkBenchCompClass));
		}
		PlanksRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FSoftObjectPath(
			TEXT("/Script/FactoryGame.FGBuildableAutomatedWorkBench"))));
	}

	AppendRecipeUnlockToSchematic(
		TEXT("/Game/FactoryGame/Schematics/Schematic_StartingRecipes.Schematic_StartingRecipes_C"),
		UnlockRecipeBPClass,
		URecipe_FF_TimberPlanks::StaticClass(),
		TEXT("Schematic_StartingRecipes"));

	if (URecipe_FF_KilnCharcoal* CharcoalRecipeCDO = GetMutableDefault<URecipe_FF_KilnCharcoal>())
	{
		CharcoalRecipeCDO->mIngredients.Reset();
		AppendCostEntry(CharcoalRecipeCDO->mIngredients, kDescWoodPath, TEXT("Desc_Wood"), FantisFactoryCore::kKilnCharcoalLogInput);

		CharcoalRecipeCDO->mProduct.Reset();
		AppendCostEntry(CharcoalRecipeCDO->mProduct, kDescCoalPath, TEXT("Desc_Coal"), FantisFactoryCore::kKilnCharcoalOutput);

		CharcoalRecipeCDO->mProducedIn.Reset();
		if (UClass* SmelterClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
			TEXT("Build_SmelterMk1")))
		{
			CharcoalRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(SmelterClass));
		}
		if (UClass* WorkBenchCompClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BP_WorkBenchComponent.BP_WorkBenchComponent_C"),
			TEXT("BP_WorkBenchComponent")))
		{
			CharcoalRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkBenchCompClass));
		}
		CharcoalRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FSoftObjectPath(
			TEXT("/Script/FactoryGame.FGBuildableAutomatedWorkBench"))));
	}

	// 5b. Configure Tier 1 & Tier 3 Power + Metallurgy Descriptors and Recipes
	AFFBuildableWindmill::ConfigureCDOVisuals();
	AFFBuildableMasonryWindmill::ConfigureMasonryCDOVisuals();
	AFFBuildableSteamBoiler::ConfigureCDOVisuals();
	AFFBuildableSteamTurbine::ConfigureCDOVisuals();

	UClass* BCPowerClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/BC_Power.BC_Power_C"),
		TEXT("BC_Power"));
	UClass* SCGeneratorsClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Power/SC_Generators.SC_Generators_C"),
		TEXT("SC_Generators"));
	UClass* BuildGunClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Equipment/BuildGun/BP_BuildGun.BP_BuildGun_C"),
		TEXT("BP_BuildGun"));
	UClass* CatStdParts = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Resource/ItemCategories/Cat_StandardParts.Cat_StandardParts_C"),
		TEXT("Cat_StandardParts"));

	auto CopyCategoryOrFallback = [&](const TCHAR* SourceDescPath, const TCHAR* Label) -> TSubclassOf<UFGCategory>
	{
		if (TSubclassOf<UFGItemDescriptor> Src = LoadItemDescriptor(SourceDescPath, Label))
		{
			if (const UFGItemDescriptor* SrcCDO = GetDefault<UFGItemDescriptor>(Src))
			{
				if (SrcCDO->mCategory)
				{
					return SrcCDO->mCategory;
				}
			}
		}
		return (CatStdParts && CatStdParts->IsChildOf(UFGCategory::StaticClass()))
			? TSubclassOf<UFGCategory>(CatStdParts)
			: TSubclassOf<UFGCategory>();
	};

	auto ConfigureItemCDO = [&](
		UFGItemDescriptor* DescCDO,
		TSubclassOf<UFGCategory> Category,
		const TCHAR* MeshPath,
		const TCHAR* SmallIconPath,
		const TCHAR* BigIconPath,
		const TCHAR* Label)
	{
		if (!IsValid(DescCDO))
		{
			return;
		}
		if (Category)
		{
			DescCDO->mCategory = Category;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (MeshPath)
			{
				if (UStaticMesh* Mesh = LoadAndKeepAsset<UStaticMesh>(MeshPath, Label))
				{
					DescCDO->mConveyorMesh = Mesh;
				}
			}
			if (UTexture2D* SmallIcon = LoadAndKeepAsset<UTexture2D>(SmallIconPath, Label))
			{
				DescCDO->mSmallIcon = SmallIcon;
			}
			if (UTexture2D* BigIcon = LoadAndKeepAsset<UTexture2D>(BigIconPath, Label))
			{
				DescCDO->mPersistentBigIcon = BigIcon;
			}
		}
#endif
	};

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_Steam>(),
		CopyCategoryOrFallback(TEXT("/Game/FactoryGame/Resource/RawResources/NitrogenGas/Desc_NitrogenGas.Desc_NitrogenGas_C"), TEXT("Desc_NitrogenGas")),
		nullptr,
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_HighPressureSteam_256.T_Icon_HighPressureSteam_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_HighPressureSteam_512.T_Icon_HighPressureSteam_512"),
		TEXT("Desc_FF_Steam"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_BrassIngot>(),
		CopyCategoryOrFallback(kDescSteelIngotPath, TEXT("Desc_SteelIngot")),
		TEXT("/FantisFactory/Tier03/Items/SM_FF_BrassIngot.SM_FF_BrassIngot"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassIngot_256.T_Icon_BrassIngot_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassIngot_512.T_Icon_BrassIngot_512"),
		TEXT("Desc_FF_BrassIngot"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_BoilerPlate>(),
		CopyCategoryOrFallback(kDescSteelBeamPath, TEXT("Desc_SteelPlate")),
		TEXT("/FantisFactory/Tier03/Items/SM_FF_BoilerPlate.SM_FF_BoilerPlate"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BoilerPlate_256.T_Icon_BoilerPlate_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BoilerPlate_512.T_Icon_BoilerPlate_512"),
		TEXT("Desc_FF_BoilerPlate"));

	struct FPowerBuildingSpec
	{
		UFGBuildingDescriptor* DescCDO;
		UFGRecipe* RecipeCDO;
		const TCHAR* SmallIcon;
		const TCHAR* BigIcon;
		float MenuPriority;
		std::initializer_list<FRecipeIngredientSpec> Costs;
	};
	const FPowerBuildingSpec kPowerBuildings[] = {
		{
			GetMutableDefault<UDesc_FF_MasonryWindmill>(),
			GetMutableDefault<URecipe_FF_MasonryWindmill>(),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_MasonryWindmill_256.T_Icon_MasonryWindmill_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_MasonryWindmill_512.T_Icon_MasonryWindmill_512"),
			1.8f,
			{ { kDescCementPath, TEXT("Desc_Cement"), 24 }, { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 12 }, { kDescRotorPath, TEXT("Desc_Rotor"), 10 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 16 } },
		},
		{
			GetMutableDefault<UDesc_FF_SteamBoiler>(),
			GetMutableDefault<URecipe_FF_SteamBoiler>(),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamBoiler_256.T_Icon_SteamBoiler_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamBoiler_512.T_Icon_SteamBoiler_512"),
			2.0f,
			{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 12 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 16 }, { kDescCementPath, TEXT("Desc_Cement"), 20 }, { kDescRotorPath, TEXT("Desc_Rotor"), 6 } },
		},
		{
			GetMutableDefault<UDesc_FF_SteamTurbine>(),
			GetMutableDefault<URecipe_FF_SteamTurbine>(),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamTurbine_256.T_Icon_SteamTurbine_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamTurbine_512.T_Icon_SteamTurbine_512"),
			2.5f,
			{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 16 }, { kDescRotorPath, TEXT("Desc_Rotor"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 20 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 10 } },
		},
	};
	for (const FPowerBuildingSpec& Spec : kPowerBuildings)
	{
		if (IsValid(Spec.DescCDO))
		{
			if (BCPowerClass && BCPowerClass->IsChildOf(UFGCategory::StaticClass()))
			{
				Spec.DescCDO->mCategory = BCPowerClass;
			}
			if (SCGeneratorsClass && SCGeneratorsClass->IsChildOf(UFGCategory::StaticClass()))
			{
				Spec.DescCDO->mSubCategories.Reset();
				Spec.DescCDO->mSubCategories.Add(SCGeneratorsClass);
			}
			Spec.DescCDO->mMenuPriority = Spec.MenuPriority;
			ConfigureItemCDO(Spec.DescCDO, nullptr, nullptr, Spec.SmallIcon, Spec.BigIcon, TEXT("PowerBuildingIcon"));
		}
		if (IsValid(Spec.RecipeCDO) && IsValid(Spec.DescCDO))
		{
			Spec.RecipeCDO->mIngredients.Reset();
			for (const FRecipeIngredientSpec& Ing : Spec.Costs)
			{
				AppendCostEntry(Spec.RecipeCDO->mIngredients, Ing.DescPath, Ing.Label, Ing.Amount);
			}
			Spec.RecipeCDO->mProduct.Reset();
			Spec.RecipeCDO->mProduct.Emplace(Spec.DescCDO->GetClass(), 1);
			Spec.RecipeCDO->mProducedIn.Reset();
			if (BuildGunClass)
			{
				Spec.RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(BuildGunClass));
			}
		}
	}

	struct FBoilerRecipeSpec
	{
		UFGRecipe* RecipeCDO;
		const TCHAR* FuelPath;
		const TCHAR* FuelLabel;
		int32 FuelAmount;
		int32 WaterLiters;
		int32 SteamLiters;
	};
	const FBoilerRecipeSpec kBoilerRecipes[] = {
		{ GetMutableDefault<URecipe_FF_Steam_Coal>(), kDescCoalPath, TEXT("Desc_Coal"),
		  FantisFactoryCore::kTier3BoilerCoalInput, FantisFactoryCore::kTier3BoilerWaterInputLiters, FantisFactoryCore::kTier3BoilerSteamOutputLiters },
		{ GetMutableDefault<URecipe_FF_Steam_Kindling>(), kDescBiofuelPath, TEXT("Desc_Biofuel"),
		  FantisFactoryCore::kTier3BoilerKindlingInput, FantisFactoryCore::kTier3BoilerKindlingWaterInputLiters, FantisFactoryCore::kTier3BoilerKindlingSteamOutputLiters },
		{ GetMutableDefault<URecipe_FF_Steam_Logs>(), kDescWoodPath, TEXT("Desc_Wood"),
		  FantisFactoryCore::kTier3BoilerLogsInput, FantisFactoryCore::kTier3BoilerWaterInputLiters, FantisFactoryCore::kTier3BoilerSteamOutputLiters },
	};
	for (const FBoilerRecipeSpec& BSpec : kBoilerRecipes)
	{
		if (IsValid(BSpec.RecipeCDO))
		{
			BSpec.RecipeCDO->mIngredients.Reset();
			AppendCostEntry(BSpec.RecipeCDO->mIngredients, BSpec.FuelPath, BSpec.FuelLabel, BSpec.FuelAmount);
			AppendCostEntry(BSpec.RecipeCDO->mIngredients, kDescWaterPath, TEXT("Desc_Water"), BSpec.WaterLiters);
			BSpec.RecipeCDO->mProduct.Reset();
			BSpec.RecipeCDO->mProduct.Emplace(UDesc_FF_Steam::StaticClass(), BSpec.SteamLiters);
			BSpec.RecipeCDO->mProducedIn.Reset();
			BSpec.RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AFFBuildableSteamBoiler::StaticClass()));
		}
	}

	// Allow Hearth Burners to burn Kiln Charcoal / Anthracite Coal alongside wood/brush/kindling
	if (TSubclassOf<UFGItemDescriptor> CoalDescClass = LoadItemDescriptor(kDescCoalPath, TEXT("HearthFuel_Coal")))
	{
		const TCHAR* kHearthBurnerPaths[] = {
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
		};
		for (const TCHAR* BurnerPath : kHearthBurnerPaths)
		{
			if (UClass* BurnerClass = LoadAndKeepClass(BurnerPath, TEXT("HearthBurnerFuel")))
			{
				if (AFGBuildableGeneratorFuel* BurnerCDO = Cast<AFGBuildableGeneratorFuel>(BurnerClass->GetDefaultObject()))
				{
					BurnerCDO->mDefaultFuelClasses.AddUnique(TSoftClassPtr<UFGItemDescriptor>(CoalDescClass));
				}
			}
		}
	}

	UClass* FoundryClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
		TEXT("Build_FoundryMk1"));
	UClass* ConstructorClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
		TEXT("Build_ConstructorMk1"));
	UClass* WorkBenchCompClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BP_WorkBenchComponent.BP_WorkBenchComponent_C"),
		TEXT("BP_WorkBenchComponent"));
	if (URecipe_FF_BrassIngot* BrassRecipeCDO = GetMutableDefault<URecipe_FF_BrassIngot>())
	{
		BrassRecipeCDO->mIngredients.Reset();
		AppendCostEntry(BrassRecipeCDO->mIngredients, kDescOreCopperPath, TEXT("Desc_OreCopper"), 3);
		AppendCostEntry(BrassRecipeCDO->mIngredients, kDescCoalPath, TEXT("Desc_Coal"), 3);
		BrassRecipeCDO->mProduct.Reset();
		BrassRecipeCDO->mProduct.Emplace(UDesc_FF_BrassIngot::StaticClass(), 3);
		BrassRecipeCDO->mProducedIn.Reset();
		if (FoundryClass) { BrassRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FoundryClass)); }
		if (WorkBenchCompClass) { BrassRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkBenchCompClass)); }
		BrassRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FSoftObjectPath(TEXT("/Script/FactoryGame.FGBuildableAutomatedWorkBench"))));
	}
	if (URecipe_FF_BoilerPlate* PlateRecipeCDO = GetMutableDefault<URecipe_FF_BoilerPlate>())
	{
		PlateRecipeCDO->mIngredients.Reset();
		AppendCostEntry(PlateRecipeCDO->mIngredients, kDescBrassIngotPath, TEXT("FF_BrassIngot"), 3);
		PlateRecipeCDO->mProduct.Reset();
		PlateRecipeCDO->mProduct.Emplace(UDesc_FF_BoilerPlate::StaticClass(), 2);
		PlateRecipeCDO->mProducedIn.Reset();
		if (ConstructorClass) { PlateRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(ConstructorClass)); }
		if (WorkBenchCompClass) { PlateRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkBenchCompClass)); }
		PlateRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FSoftObjectPath(TEXT("/Script/FactoryGame.FGBuildableAutomatedWorkBench"))));
	}
	UClass* AssemblerClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
		TEXT("Build_AssemblerMk1"));
	if (URecipe_FF_ConjuredTimber* TimberRecipeCDO = GetMutableDefault<URecipe_FF_ConjuredTimber>())
	{
		TimberRecipeCDO->mIngredients.Reset();
		AppendCostEntry(TimberRecipeCDO->mIngredients, kDescCementPath, TEXT("Desc_Cement"), FantisFactoryCore::kConjuredTimberStoneInput);
		AppendCostEntry(TimberRecipeCDO->mIngredients, kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), FantisFactoryCore::kConjuredTimberWireInput);
		TimberRecipeCDO->mProduct.Reset();
		AppendCostEntry(TimberRecipeCDO->mProduct, kDescWoodPath, TEXT("Desc_Wood"), FantisFactoryCore::kConjuredTimberLogOutput);
		TimberRecipeCDO->mProducedIn.Reset();
		if (AssemblerClass) { TimberRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AssemblerClass)); }
	}

	// 5c. Configure Tier 1 Windmill descriptor & recipe (preserved cleanly)
	AFFBuildableWindmill::ConfigureCDOVisuals();

	if (UDesc_FF_TimberWindmill* WindDescCDO = GetMutableDefault<UDesc_FF_TimberWindmill>())
	{
		if (BCPowerClass && BCPowerClass->IsChildOf(UFGCategory::StaticClass()))
		{
			WindDescCDO->mCategory = BCPowerClass;
		}
		if (SCGeneratorsClass && SCGeneratorsClass->IsChildOf(UFGCategory::StaticClass()))
		{
			WindDescCDO->mSubCategories.Reset();
			WindDescCDO->mSubCategories.Add(SCGeneratorsClass);
		}
		WindDescCDO->mMenuPriority = 1.5f;
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (UTexture2D* SmallIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier01/Icons/T_Icon_TimberWindmill_256.T_Icon_TimberWindmill_256"),
				TEXT("T_Icon_TimberWindmill_256")))
			{
				WindDescCDO->mSmallIcon = SmallIcon;
			}
			if (UTexture2D* BigIcon = LoadAndKeepAsset<UTexture2D>(
				TEXT("/FantisFactory/Tier01/Icons/T_Icon_TimberWindmill_512.T_Icon_TimberWindmill_512"),
				TEXT("T_Icon_TimberWindmill_512")))
			{
				WindDescCDO->mPersistentBigIcon = BigIcon;
			}
		}
#endif
	}

	if (URecipe_FF_TimberWindmill* WindRecipeCDO = GetMutableDefault<URecipe_FF_TimberWindmill>())
	{
		WindRecipeCDO->mIngredients.Reset();
		AppendCostEntry(WindRecipeCDO->mIngredients, kDescPlanksPath, TEXT("TimberPlanks"), 16);
		AppendCostEntry(WindRecipeCDO->mIngredients, kDescIronPlatePath, TEXT("Desc_IronPlate"), 8);
		AppendCostEntry(WindRecipeCDO->mIngredients, kDescIronRodPath, TEXT("Desc_IronRod"), 12);
		AppendCostEntry(WindRecipeCDO->mIngredients, kDescCablePath, TEXT("Desc_Cable"), 6);
		AppendCostEntry(WindRecipeCDO->mIngredients, kDescCementPath, TEXT("Desc_Cement"), 12);

		WindRecipeCDO->mProduct.Reset();
		WindRecipeCDO->mProduct.Emplace(TSubclassOf<UFGItemDescriptor>(UDesc_FF_TimberWindmill::StaticClass()), 1);

		WindRecipeCDO->mProducedIn.Reset();
		if (BuildGunClass)
		{
			WindRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(BuildGunClass));
		}
	}

	if (USchematic_FF_WindPower* WindSchemCDO = GetMutableDefault<USchematic_FF_WindPower>())
	{
		if (SCLogisticsClass && SCLogisticsClass->IsChildOf(UFGSchematicCategory::StaticClass()))
		{
			WindSchemCDO->mSchematicCategory = SCLogisticsClass;
		}
		WindSchemCDO->mCost.Reset();
		AppendCostEntry(WindSchemCDO->mCost, kDescPlanksPath, TEXT("TimberPlanks"), 60);
		AppendCostEntry(WindSchemCDO->mCost, kDescIronPlatePath, TEXT("Desc_IronPlate"), 40);
		AppendCostEntry(WindSchemCDO->mCost, kDescIronRodPath, TEXT("Desc_IronRod"), 50);
		AppendCostEntry(WindSchemCDO->mCost, kDescCablePath, TEXT("Desc_Cable"), 30);
		AppendCostEntry(WindSchemCDO->mCost, kDescCementPath, TEXT("Desc_Cement"), 40);

		SetSingleRecipeUnlock(WindSchemCDO, UnlockRecipeBPClass, URecipe_FF_TimberWindmill::StaticClass());

#if WITH_EDITORONLY_DATA
		WindSchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		ApplySchematicIcons(
			WindSchemCDO,
			TEXT("/FantisFactory/Tier01/Icons/T_Icon_TimberWindmill_512.T_Icon_TimberWindmill_512"),
			TEXT("/FantisFactory/Tier01/Icons/T_Icon_TimberWindmill_256.T_Icon_TimberWindmill_256"),
			FVector2f(256.0f, 256.0f),
			TEXT("WindPowerSchematicIcon"));
#endif
	}

	// 6. Tier 0-2 fantasy descriptor renames, descriptions, conveyor meshes, and UI icons
	struct FItemOverrideSpec
	{
		const TCHAR* DescPath;
		const TCHAR* DisplayName;
		const TCHAR* Abbrev;
		const TCHAR* Description;
		const TCHAR* MeshPath;
		const TCHAR* SmallIcon;
		const TCHAR* BigIcon;
		const TCHAR* Label;
	};
	static const FItemOverrideSpec kItemOverrides[] = {
		{ kDescWoodPath, TEXT("Timber Logs"), TEXT("Logs"),
		  TEXT("Rough-felled forest oak logs harvested by axe. Fuels Hearth Burners or saws cleanly into Timber Planks."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_TimberLogs.SM_FF_TimberLogs"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberLogs_256.T_Icon_TimberLogs_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberLogs_512.T_Icon_TimberLogs_512"),
		  TEXT("Desc_Wood") },
		{ kDescLeavesPath, TEXT("Brushwood & Herbs"), TEXT("Brush"),
		  TEXT("Dry twigs, forest leaves, and kindling gathered by hand to stoke campfires and hearths."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_BrushwoodHerbs.SM_FF_BrushwoodHerbs"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BrushwoodHerbs_256.T_Icon_BrushwoodHerbs_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BrushwoodHerbs_512.T_Icon_BrushwoodHerbs_512"),
		  TEXT("Desc_Leaves") },
		{ kDescStonePath, TEXT("Rough Fieldstone"), TEXT("Fieldstone"),
		  TEXT("Quarried limestone boulders chipped from surface veins. Dressed into Cut Stone blocks for kilns and masonry."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_RoughFieldstone.SM_FF_RoughFieldstone"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_RoughFieldstone_256.T_Icon_RoughFieldstone_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_RoughFieldstone_512.T_Icon_RoughFieldstone_512"),
		  TEXT("Desc_Stone") },
		{ kDescOreIronPath, TEXT("Bog Iron"), TEXT("Bog Iron"),
		  TEXT("Dark rust-rich bog iron dug from shallow veins, ready for reduction inside a Stone Bloomery."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_BogIronOre.SM_FF_BogIronOre"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BogIronOre_256.T_Icon_BogIronOre_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BogIronOre_512.T_Icon_BogIronOre_512"),
		  TEXT("Desc_OreIron") },
		{ kDescOreCopperPath, TEXT("Malachite"), TEXT("Malachite"),
		  TEXT("Banded green malachite mineral smelted into ductile copper and brass fittings."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_MalachiteCopperOre.SM_FF_MalachiteCopperOre"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_MalachiteCopperOre_256.T_Icon_MalachiteCopperOre_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_MalachiteCopperOre_512.T_Icon_MalachiteCopperOre_512"),
		  TEXT("Desc_OreCopper") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/HUBParts/Desc_HUBParts.Desc_HUBParts_C"), TEXT("Keep Foundation Kit"), TEXT("Keep Kit"),
		  TEXT("Reclaimed keystone timbers and guild charter hardware salvaged from the Arrival Vessel to raise The Keep."),
		  nullptr,
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_256.T_Icon_TheKeep_HUB_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_512.T_Icon_TheKeep_HUB_512"),
		  TEXT("Desc_HUBParts") },
		{ kDescCementPath, TEXT("Cut Stone"), TEXT("Cut Stone"),
		  TEXT("Hand-dressed ashlar stone blocks fitted with iron lifting cramps. Essential for stone bloomeries, augers, and masonry foundations."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CutStone.SM_FF_CutStone"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CutStone_256.T_Icon_CutStone_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CutStone_512.T_Icon_CutStone_512"),
		  TEXT("Desc_Cement") },
		{ kDescIronIngotPath, TEXT("Crude Wrought Iron"), TEXT("Iron Bar"),
		  TEXT("Poured and hammered pig-iron bloom bars drawn from a Stone Bloomery. Forged into plates and fittings."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WroughtIronIngot.SM_FF_WroughtIronIngot"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WroughtIronIngot_256.T_Icon_WroughtIronIngot_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WroughtIronIngot_512.T_Icon_WroughtIronIngot_512"),
		  TEXT("Desc_IronIngot") },
		{ kDescIronPlatePath, TEXT("Wrought Iron Plate"), TEXT("Iron Plate"),
		  TEXT("Hammer-flattened riveted iron plate used for kiln armoring, hoppers, and heavy timber braces."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WroughtIronPlate.SM_FF_WroughtIronPlate"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WroughtIronPlate_256.T_Icon_WroughtIronPlate_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WroughtIronPlate_512.T_Icon_WroughtIronPlate_512"),
		  TEXT("Desc_IronPlate") },
		{ kDescIronRodPath, TEXT("Iron Fittings"), TEXT("Fittings"),
		  TEXT("Collared tie-rods, lock-nuts, and eye-bolts forged to join medieval timber frames and stonework."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_IronFittings.SM_FF_IronFittings"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_IronFittings_256.T_Icon_IronFittings_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_IronFittings_512.T_Icon_IronFittings_512"),
		  TEXT("Desc_IronRod") },
		{ kDescIronScrewPath, TEXT("Iron Rivets & Bolts"), TEXT("Rivets"),
		  TEXT("Small hammered iron rivets, pins, and threaded bolts used in precision timber joinery and mechanisms."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_IronRivets.SM_FF_IronRivets"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_IronRivets_256.T_Icon_IronRivets_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_IronRivets_512.T_Icon_IronRivets_512"),
		  TEXT("Desc_IronScrew") },
		{ kDescCopperIngotPath, TEXT("Smelted Copper Bar"), TEXT("Copper Bar"),
		  TEXT("Purified reddish copper bar cast for drawing wire, boiler piping, and bronze alloys."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CopperIngot.SM_FF_CopperIngot"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CopperIngot_256.T_Icon_CopperIngot_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CopperIngot_512.T_Icon_CopperIngot_512"),
		  TEXT("Desc_CopperIngot") },
		{ kDescWirePath, TEXT("Drawn Copper Wire"), TEXT("Wire"),
		  TEXT("Hammer-drawn conductive copper strand wound into coils for galvanic and arcane conduits."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CopperWire.SM_FF_CopperWire"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CopperWire_256.T_Icon_CopperWire_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CopperWire_512.T_Icon_CopperWire_512"),
		  TEXT("Desc_Wire") },
		{ kDescCablePath, TEXT("Insulated Conduit Braid"), TEXT("Braid"),
		  TEXT("Tarred hemp and braided copper cordage rated for high-load power trunks and workshops."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_ConduitBraid.SM_FF_ConduitBraid"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ConduitBraid_256.T_Icon_ConduitBraid_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ConduitBraid_512.T_Icon_ConduitBraid_512"),
		  TEXT("Desc_Cable") },
		{ kDescPortableMinerPath, TEXT("Hand Dredge Rig"), TEXT("Dredge"),
		  TEXT("Portable oak tripod auger for small-scale manual extraction over surface ore veins."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_HandDredgeRig_Item.SM_FF_HandDredgeRig_Item"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_HandDredgeRig_256.T_Icon_HandDredgeRig_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_HandDredgeRig_512.T_Icon_HandDredgeRig_512"),
		  TEXT("PortableMiner") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/BuildGun/BP_EquipmentDescriptorBuildGun.BP_EquipmentDescriptorBuildGun_C"),
		  TEXT("Architect's Staff"), TEXT("Staff"),
		  TEXT("Brass-and-oak drafting scepter tipped with an ember focus crystal for raising workshops and dismantling structures."),
		  nullptr,
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ArchitectsStaff_256.T_Icon_ArchitectsStaff_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ArchitectsStaff_512.T_Icon_ArchitectsStaff_512"),
		  TEXT("BuildGunDescriptor") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/ShockShank/BP_EquipmentDescriptorShockShank.BP_EquipmentDescriptorShockShank_C"),
		  TEXT("Warding Rod"), TEXT("Ward"),
		  TEXT("Compact oak-and-brass guild spark-rod tipped with forged mithril tines and an ember focus core for warding off hostile frontier beasts."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WardingRod_Item.SM_FF_WardingRod_Item"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WardingRod_256.T_Icon_WardingRod_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WardingRod_512.T_Icon_WardingRod_512"),
		  TEXT("ShockShankDescriptor") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Default.MaterialDesc_Foundation_Default_C"),
		  TEXT("Timber-Framed"), TEXT("Timber"),
		  TEXT("Warm oak framing and dressed fieldstone masonry platform finish."),
		  nullptr,
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Orange.MaterialDesc_Wall_Orange_C"),
		  TEXT("Timber & Plaster"), TEXT("Plaster"),
		  TEXT("Medieval half-timbered oak posts inlaid over whitewashed wattle plaster."),
		  nullptr,
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_256.T_Icon_TimberWall_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("MaterialDesc_Wall_Orange") },
		{ kDescCoalPath, TEXT("Anthracite Coal"), TEXT("Coal"),
		  TEXT("Dense jet-black fossil fuel and kiln charcoal burned for high-heat metallurgy, alchemy, and guild kilns."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_AnthraciteCoal.SM_FF_AnthraciteCoal"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_AnthraciteCoal_256.T_Icon_AnthraciteCoal_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_AnthraciteCoal_512.T_Icon_AnthraciteCoal_512"),
		  TEXT("Desc_Coal") },
		{ kDescRotorPath, TEXT("Iron Gear"), TEXT("Gear"),
		  TEXT("Precision-forged wrought-iron spur gear with keyed steel hub for heavy catapults, presses, and belt drives."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_IronGear.SM_FF_IronGear"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronGear_256.T_Icon_IronGear_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("Desc_Rotor") },
		{ kDescReinforcedPlatePath, TEXT("Riveted Iron Plate"), TEXT("Riveted Plate"),
		  TEXT("Heavy double-layered wrought-iron plate fastened with forged iron rivets for Mk.2 roller tracks, load frames, and heavy machinery."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_RivetedIronPlate.SM_FF_RivetedIronPlate"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_RivetedIronPlate_256.T_Icon_RivetedIronPlate_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_RivetedIronPlate_512.T_Icon_RivetedIronPlate_512"),
		  TEXT("Desc_IronPlateReinforced") },
		{ kDescModularFramePath, TEXT("Dressed Stone Frame"), TEXT("Stone Frame"),
		  TEXT("Cut ashlar stone core encased in riveted iron girders with a forged hoist ring for monumental stonework."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_DressedStoneFrame.SM_FF_DressedStoneFrame"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFrame_256.T_Icon_DressedStoneFrame_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFrame_512.T_Icon_DressedStoneFrame_512"),
		  TEXT("Desc_ModularFrame") },
		{ kDescCopperSheetPath, TEXT("Hammered Copper Sheet"), TEXT("Copper Sheet"),
		  TEXT("Planished copper plating strapped in wrought iron for roofing, boiler jackets, and insulator crowns."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_CopperSheet.SM_FF_CopperSheet"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CopperSheet_256.T_Icon_CopperSheet_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CopperSheet_512.T_Icon_CopperSheet_512"),
		  TEXT("Desc_CopperSheet") },
		{ kDescBiofuelPath, TEXT("Pressed Kindling"), TEXT("Kindling"),
		  TEXT("Tightly bound bale of golden straw and seasoned kindling logs formulated for steady Hearth Burner combustion."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_PressedKindling.SM_FF_PressedKindling"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_PressedKindling_256.T_Icon_PressedKindling_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_PressedKindling_512.T_Icon_PressedKindling_512"),
		  TEXT("Desc_Biofuel") },
		{ kDescPhase1PartPath, TEXT("Clockwork Framing"), TEXT("Clockwork"),
		  TEXT("Oak structural cube braced with iron caps housing an internal brass clockwork gear train for the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_ClockworkFraming.SM_FF_ClockworkFraming"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_ClockworkFraming_256.T_Icon_ClockworkFraming_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_ClockworkFraming_512.T_Icon_ClockworkFraming_512"),
		  TEXT("Desc_SpaceElevatorPart_1") },
		{ kDescCouponPath, TEXT("Guild Writ"), TEXT("Writ"),
		  TEXT("Sealed parchment charter issued by the Guild Tribute Kiln, redeemable for blueprints and stonework at the Quartermaster Stall."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_GuildWrit.SM_FF_GuildWrit"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildWrit_256.T_Icon_GuildWrit_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildWrit_512.T_Icon_GuildWrit_512"),
		  TEXT("Desc_ResourceSinkCoupon") },
		{ kDescBiomassPath, TEXT("Mulched Biomass"), TEXT("Mulch"),
		  TEXT("Shredded woodchips, dried herbs, and organic chaff packed for efficient Hearth Burner firing or pressing into Kindling bales."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_MulchedBiomass.SM_FF_MulchedBiomass"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_MulchedBiomass_256.T_Icon_MulchedBiomass_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_MulchedBiomass_512.T_Icon_MulchedBiomass_512"),
		  TEXT("Desc_GenericBiomass") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerLine/Desc_PowerLine.Desc_PowerLine_C"),
		  TEXT("Conduit Line"), TEXT("Conduit"),
		  TEXT("Tarred hemp and braided copper transmission line linking lantern posts, windmills, and workshops."),
		  nullptr,
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ConduitBraid_256.T_Icon_ConduitBraid_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ConduitBraid_512.T_Icon_ConduitBraid_512"),
		  TEXT("Desc_PowerLine") },
		{ TEXT("/Game/FactoryGame/Equipment/Chainsaw/Desc_Chainsaw.Desc_Chainsaw_C"),
		  TEXT("Steam-Driven Timber Saw"), TEXT("Timber Saw"),
		  TEXT("Boiler-plate steampunk mechanical blade for rapid, wide-area forest clearing."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Chainsaw") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/Desc_Tractor.Desc_Tractor_C"),
		  TEXT("Steam Coach"), TEXT("Coach"),
		  TEXT("Steam-traction iron-shod overland coach built for long-range bulk haulage between outposts and Coach Depots."),
		  nullptr,
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamCoach_256.T_Icon_SteamCoach_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamCoach_512.T_Icon_SteamCoach_512"),
		  TEXT("Desc_Tractor") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Desc_TruckStation.Desc_TruckStation_C"),
		  TEXT("Coach Depot"), TEXT("Depot"),
		  TEXT("Timber-and-brick overland freight depot engineered to load, unload, and fuel motorized Steam Coaches and heavy freight wagons."),
		  nullptr,
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"),
		  TEXT("Desc_TruckStation") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Concrete.MaterialDesc_Foundation_Concrete_C"),
		  TEXT("Dressed Stone Masonry"), TEXT("Dressed Stone"),
		  TEXT("Precision-cut limestone ashlar pavers with chiseled bevel joints and iron corner cramps."),
		  nullptr,
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Concrete.MaterialDesc_Wall_Concrete_C"),
		  TEXT("Dressed Stone Wall"), TEXT("Stone Wall"),
		  TEXT("Coursed fortress limestone wall masonry pointed with lime mortar and iron tie cramps."),
		  nullptr,
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"),
		  TEXT("MaterialDesc_Wall_Concrete") },
		{ kDescWaterPath, TEXT("Pure Spring Water"), TEXT("Spring Water"),
		  TEXT("Cool subterranean and river spring water raised by Waterwheel Pumps for steam boilers and alchemical vats."),
		  nullptr,
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SpringWater_256.T_Icon_SpringWater_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SpringWater_512.T_Icon_SpringWater_512"),
		  TEXT("Desc_Water") },
		{ kDescSteelIngotPath, TEXT("Crucible Steel Ingot"), TEXT("Steel Bar"),
		  TEXT("High-carbon crucible steel smelted from Bog Iron and Anthracite Coal inside a Brass Foundry."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_CrucibleSteelIngot.SM_FF_CrucibleSteelIngot"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CrucibleSteelIngot_256.T_Icon_CrucibleSteelIngot_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CrucibleSteelIngot_512.T_Icon_CrucibleSteelIngot_512"),
		  TEXT("Desc_SteelIngot") },
		{ kDescSteelBeamPath, TEXT("Steel Girder"), TEXT("Girder"),
		  TEXT("Riveted crucible steel I-beam girder bearing fortress trusses, crane gantries, and heavy machinery."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_SteelGirder.SM_FF_SteelGirder"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteelGirder_256.T_Icon_SteelGirder_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteelGirder_512.T_Icon_SteelGirder_512"),
		  TEXT("Desc_SteelPlate") },
		{ kDescSteelPipePath, TEXT("Brass Tubing"), TEXT("Brass Tube"),
		  TEXT("Seamless drawn brass pressure conduit forged from Brass Ingots for steam linkages and heavy framing."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_BrassTubing.SM_FF_BrassTubing"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassTubing_256.T_Icon_BrassTubing_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassTubing_512.T_Icon_BrassTubing_512"),
		  TEXT("Desc_SteelPipe") },
		{ kDescPhase2PartPath, TEXT("Spire Framing Truss"), TEXT("Spire Truss"),
		  TEXT("Heavy crucible-steel and dressed-stone latticework required to elevate the Spire of Ascension into its alchemical age."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_SpireFramingTruss.SM_FF_SpireFramingTruss"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SpireFramingTruss_256.T_Icon_SpireFramingTruss_256"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SpireFramingTruss_512.T_Icon_SpireFramingTruss_512"),
		  TEXT("Desc_SpaceElevatorPart_2") },
		{ kDescSulfurPath, TEXT("Brimstone Ore"), TEXT("Brimstone"),
		  TEXT("Vibrant crystalline sulfur chunk prized by alchemists for blasting powder and volatile catalytics."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_BrimstoneOre.SM_FF_BrimstoneOre"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrimstoneOre_256.T_Icon_BrimstoneOre_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrimstoneOre_512.T_Icon_BrimstoneOre_512"),
		  TEXT("Desc_Sulfur") },
		{ kDescOreGoldPath, TEXT("Sun-Gold Ore"), TEXT("Sun-Gold"),
		  TEXT("Lustrous gold-veined quartz ore resonant with astral current for precision clockwork conduits."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldOre.SM_FF_SunGoldOre"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldOre_256.T_Icon_SunGoldOre_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldOre_512.T_Icon_SunGoldOre_512"),
		  TEXT("Desc_OreGold") },
		{ kDescGoldIngotPath, TEXT("Sun-Gold Ingot"), TEXT("Sun-Gold Bar"),
		  TEXT("Refined radiant Sun-Gold bullion cast for arcane coils, lightning pylons, and grand escapements."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldIngot.SM_FF_SunGoldIngot"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldIngot_256.T_Icon_SunGoldIngot_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldIngot_512.T_Icon_SunGoldIngot_512"),
		  TEXT("Desc_GoldIngot") },
		{ kDescHighSpeedWirePath, TEXT("Sun-Gold Wire"), TEXT("Sun-Gold Wire"),
		  TEXT("Ultra-fine conductive Sun-Gold filament spool used to wind cogitators, capacitors, and conjuring runes."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldWire.SM_FF_SunGoldWire"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldWire_256.T_Icon_SunGoldWire_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldWire_512.T_Icon_SunGoldWire_512"),
		  TEXT("Desc_HighSpeedWire") },
		{ kDescGunpowderPath, TEXT("Blasting Powder"), TEXT("Powder"),
		  TEXT("Stabilized alchemical charge compounded from Brimstone Ore and Anthracite Coal."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_BlastingPowder.SM_FF_BlastingPowder"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("Desc_Gunpowder") },
		{ kDescSteelPlateReinforcedPath, TEXT("Mortared Steel Beam"), TEXT("Mortared Beam"),
		  TEXT("Crucible-steel structural beam jacketed in kiln-cured dressed stone for deep mines and grand spans."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_MortaredSteelBeam.SM_FF_MortaredSteelBeam"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_MortaredSteelBeam_256.T_Icon_MortaredSteelBeam_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_MortaredSteelBeam_512.T_Icon_MortaredSteelBeam_512"),
		  TEXT("Desc_SteelPlateReinforced") },
		{ kDescStatorPath, TEXT("Mainspring Drum"), TEXT("Mainspring"),
		  TEXT("Tightly coiled clockwork mainspring barrel wound with copper field coils inside a cast brass housing."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_MainspringDrum.SM_FF_MainspringDrum"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_MainspringDrum_256.T_Icon_MainspringDrum_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_MainspringDrum_512.T_Icon_MainspringDrum_512"),
		  TEXT("Desc_Stator") },
		{ kDescMotorPath, TEXT("Clockwork Escapement"), TEXT("Escapement"),
		  TEXT("Synchronized brass balance-wheel and spur-gear escapement assembly driving heavy automatons."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_ClockworkEscapement.SM_FF_ClockworkEscapement"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkEscapement_256.T_Icon_ClockworkEscapement_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkEscapement_512.T_Icon_ClockworkEscapement_512"),
		  TEXT("Desc_Motor") },
		{ kDescCircuitBoardPath, TEXT("Clockwork Cogitator"), TEXT("Cogitator"),
		  TEXT("Precision mechanical computing slate etched with Sun-Gold traces over riveted Boiler Plate."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_ClockworkCogitator.SM_FF_ClockworkCogitator"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkCogitator_256.T_Icon_ClockworkCogitator_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkCogitator_512.T_Icon_ClockworkCogitator_512"),
		  TEXT("Desc_CircuitBoard") },
		{ kDescPhase3PartPath, TEXT("Astral Astrolabe"), TEXT("Astrolabe"),
		  TEXT("Gyroscopic brass-and-arcane-crystal celestial instrument crowning Phase 2/3 elevation of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_AstralAstrolabe.SM_FF_AstralAstrolabe"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_AstralAstrolabe_256.T_Icon_AstralAstrolabe_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_AstralAstrolabe_512.T_Icon_AstralAstrolabe_512"),
		  TEXT("Desc_SpaceElevatorPart_3") },
		{ kDescModularFrameHeavyPath, TEXT("Guild Trussing"), TEXT("Guild Truss"),
		  TEXT("Heavy quadruple-braced steel and brass space-frame truss forged inside the Clockwork Grand Assembler."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_GuildTrussing.SM_FF_GuildTrussing"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_GuildTrussing_256.T_Icon_GuildTrussing_256"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_GuildTrussing_512.T_Icon_GuildTrussing_512"),
		  TEXT("Desc_ModularFrameHeavy") },
		// Frosttide (Midwinter Solstice) seasonal parts
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_Gift.Desc_Gift_C"),
		  TEXT("Frosttide Gift"), TEXT("Gift"),
		  TEXT("Festive ribboned parcel drifting down from winter skies or harvested from a Frosttide Gift-Sapling. Foundational reagent for Midwinter Solstice crafts."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Gift") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasDataCartridge1.Desc_XmasDataCartridge1_C"),
		  TEXT("First Day Solstice Scroll"), TEXT("Scroll I"),
		  TEXT("Runic Frosttide research ledger recovered from Day 1 of the Solstice Advent Calendar on The Keep's front porch. Feed into the Scholar's Study to unlock Frosttide research."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasDataCartridge1") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasDataCartridge2.Desc_XmasDataCartridge2_C"),
		  TEXT("Fourth Day Solstice Scroll"), TEXT("Scroll II"),
		  TEXT("Second Frosttide research scroll from Day 4 of the Solstice Advent Calendar. Unlocks First Adornment studies in the Scholar's Study."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasDataCartridge2") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasDataCartridge3.Desc_XmasDataCartridge3_C"),
		  TEXT("Eighth Day Solstice Scroll"), TEXT("Scroll III"),
		  TEXT("Third Frosttide research scroll from Day 8 of the Solstice Advent Calendar. Unlocks Second Adornment metallurgy studies in the Scholar's Study."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasDataCartridge3") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasDataCartridge4.Desc_XmasDataCartridge4_C"),
		  TEXT("Fourteenth Day Solstice Scroll"), TEXT("Scroll IV"),
		  TEXT("Final Frosttide research scroll from Day 14 of the Solstice Advent Calendar. Unlocks Third Adornment wreath and Wonder-Star studies in the Scholar's Study."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasDataCartridge4") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBranch.Desc_XmasBranch_C"),
		  TEXT("Evergreen Bough"), TEXT("Bough"),
		  TEXT("Fragrant pine bough shaped from Frosttide Gifts inside a Timber Sawmill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBranch") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_CandyCane.Desc_CandyCane_C"),
		  TEXT("Sugar-Spun Cane"), TEXT("Candy Cane"),
		  TEXT("Striped peppermint sugar cane turned from Frosttide Gifts inside a Timber Sawmill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_CandyCane") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBow.Desc_XmasBow_C"),
		  TEXT("Frosttide Ribbon"), TEXT("Ribbon"),
		  TEXT("Woven crimson ribbon tied from Frosttide Gifts inside a Timber Sawmill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBow") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBall1.Desc_XmasBall1_C"),
		  TEXT("Crimson Frosttide Bauble"), TEXT("Crimson Bauble"),
		  TEXT("Lacquered red glass ornament fired from Frosttide Gifts inside a Stone Bloomery."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBall1") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBall2.Desc_XmasBall2_C"),
		  TEXT("Cobalt Frosttide Bauble"), TEXT("Cobalt Bauble"),
		  TEXT("Deep winter-blue glass ornament fired from Frosttide Gifts inside a Stone Bloomery."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBall2") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBall3.Desc_XmasBall3_C"),
		  TEXT("Copper Frosttide Bauble"), TEXT("Copper Bauble"),
		  TEXT("Burnished copper holiday ornament cast from Crimson Baubles and Copper Bars inside a Brass Foundry."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBall3") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBall4.Desc_XmasBall4_C"),
		  TEXT("Bog Iron Frosttide Bauble"), TEXT("Iron Bauble"),
		  TEXT("Hammered iron winter ornament cast from Cobalt Baubles and Bog Iron Bars inside a Brass Foundry."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBall4") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBallCluster.Desc_XmasBallCluster_C"),
		  TEXT("Frosttide Bauble Cluster"), TEXT("Bauble Cluster"),
		  TEXT("Matched pair of Copper and Bog Iron Frosttide Baubles assembled inside a Cobble Gear-Mason."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBallCluster") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasWreath.Desc_XmasWreath_C"),
		  TEXT("Frosttide Wreath"), TEXT("Wreath"),
		  TEXT("Festive ring of Evergreen Boughs and Bauble Clusters bound inside a Cobble Gear-Mason."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasWreath") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasStar.Desc_XmasStar_C"),
		  TEXT("Solstice Wonder-Star"), TEXT("Wonder-Star"),
		  TEXT("Gilded pinnacle star crafted from Frosttide Wreaths and Sugar-Spun Canes inside a Cobble Gear-Mason to crown the Great Solstice Evergreen."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasStar") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_Snow.Desc_Snow_C"),
		  TEXT("Conjured Snow"), TEXT("Snow"),
		  TEXT("Crystallized winter ether refined from Frosttide Gifts inside a Timber Sawmill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Snow") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SnowballProjectile/Desc_SnowballProjectile.Desc_SnowballProjectile_C"),
		  TEXT("Packed Snowball"), TEXT("Snowball"),
		  TEXT("Alchemically bound snowball pressed from Conjured Snow inside a Timber Sawmill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_SnowballProjectile") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/StunSpear/BP_EquipmentDescriptorCandyCane.BP_EquipmentDescriptorCandyCane_C"),
		  TEXT("Peppermint Cudgel"), TEXT("Cudgel"),
		  TEXT("Festive peppermint-bound cudgel forged from Warding Rods and Sugar-Spun Canes at the Artisan's Anvil."),
		  nullptr, nullptr, nullptr, TEXT("Desc_CandyCaneBasher") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Desc_Fireworks_Projectile_01.Desc_Fireworks_Projectile_01_C"),
		  TEXT("Sweet Solstice Spark-Rockets"), TEXT("Spark-Rocket"),
		  TEXT("Festive alchemical spark-rockets bundled from Evergreen Boughs and Sugar-Spun Canes."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Fireworks_01") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Desc_Fireworks_Projectile_02.Desc_Fireworks_Projectile_02_C"),
		  TEXT("Fancy Solstice Spark-Rockets"), TEXT("Spark-Rocket"),
		  TEXT("Ornate alchemical spark-rockets bundled from Evergreen Boughs and Frosttide Ribbons."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Fireworks_02") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Desc_Fireworks_Projectile_03.Desc_Fireworks_Projectile_03_C"),
		  TEXT("Sparkly Solstice Spark-Rockets"), TEXT("Spark-Rocket"),
		  TEXT("Glittering winter spark-rockets bundled from Evergreen Boughs and Conjured Snow."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Fireworks_03") },
	};
	for (const FItemOverrideSpec& Spec : kItemOverrides)
	{
		ApplyItemDescriptorMetadata(
			Spec.DescPath, Spec.DisplayName, Spec.Abbrev, Spec.Description,
			Spec.MeshPath, Spec.SmallIcon, Spec.BigIcon, Spec.Label);
	}
	{
		auto ScrubOnboardingTextArray = [](TArray<FText>& Texts)
		{
			for (FText& Entry : Texts)
			{
				FString Str = Entry.ToString();
				Str.ReplaceInline(TEXT("HUB Parts"), TEXT("Keep Foundation Kit"), ESearchCase::IgnoreCase);
				Str.ReplaceInline(TEXT("The HUB"), TEXT("The Keep"), ESearchCase::CaseSensitive);
				Str.ReplaceInline(TEXT("the HUB"), TEXT("The Keep"), ESearchCase::CaseSensitive);
				Str.ReplaceInline(TEXT("HUB"), TEXT("Keep"), ESearchCase::CaseSensitive);
				Str.ReplaceInline(TEXT("Iron Ore"), TEXT("Bog Iron"), ESearchCase::IgnoreCase);
				Str.ReplaceInline(TEXT("Drop Pod"), TEXT("Arrival Vessel"), ESearchCase::IgnoreCase);
				Str.ReplaceInline(TEXT("Xeno-Zapper"), TEXT("Warding Rod"), ESearchCase::IgnoreCase);
				Entry = FText::FromString(MoveTemp(Str));
			}
		};
		struct FOnboardingStepSpec
		{
			const TCHAR* Path;
			const TCHAR* Label;
			const TCHAR* FantasyTitle;
		};
		static const FOnboardingStepSpec kOnboardingSpecs[] = {
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_EquipXenoZapper.OS_EquipXenoZapper"), TEXT("OS_EquipXenoZapper"), TEXT("Equip the Warding Rod") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_DismantleDropPod.OS_DismantleDropPod"), TEXT("OS_DismantleDropPod"), TEXT("Dismantle the Arrival Vessel") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_PickupIronOre.OS_PickupIronOre"), TEXT("OS_PickupIronOre"), TEXT("Gather Bog Iron") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_BuildHub.OS_BuildHub"), TEXT("OS_BuildHub"), TEXT("Build The Keep") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade1.OS_HubUpgrade1"), TEXT("OS_HubUpgrade1"), TEXT("Complete Keep Upgrade 1") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade2.OS_HubUpgrade2"), TEXT("OS_HubUpgrade2"), TEXT("Complete Keep Upgrade 2") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade3.OS_HubUpgrade3"), TEXT("OS_HubUpgrade3"), TEXT("Complete Keep Upgrade 3") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade4.OS_HubUpgrade4"), TEXT("OS_HubUpgrade4"), TEXT("Complete Keep Upgrade 4") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade5.OS_HubUpgrade5"), TEXT("OS_HubUpgrade5"), TEXT("Complete Keep Upgrade 5") },
			{ TEXT("/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade6.OS_HubUpgrade6"), TEXT("OS_HubUpgrade6"), TEXT("Complete Keep Upgrade 6") },
		};
		for (const FOnboardingStepSpec& StepSpec : kOnboardingSpecs)
		{
			if (UFGOnboardingStep* Step = LoadAndKeepAsset<UFGOnboardingStep>(StepSpec.Path, StepSpec.Label))
			{
				Step->Title = FText::FromString(StepSpec.FantasyTitle);
				ScrubOnboardingTextArray(Step->Objectives);
				ScrubOnboardingTextArray(Step->ObjectivesGamepad);
				ScrubOnboardingTextArray(Step->Hints);
				ScrubOnboardingTextArray(Step->HintsGamepad);
			}
		}
	}
	if (TSubclassOf<UFGItemDescriptor> WaterDescClass = LoadItemDescriptor(kDescWaterPath, TEXT("Desc_WaterColor")))
	{
		if (UFGItemDescriptor* WaterCDO = Cast<UFGItemDescriptor>(WaterDescClass->GetDefaultObject()))
		{
			WaterCDO->mFluidColor = FColor(45, 165, 230, 255);
		}
	}

	// 7. Rename and describe Tier 0-1 fantasy buildables
	struct FBuildableOverrideSpec
	{
		const TCHAR* Path;
		const TCHAR* Name;
		const TCHAR* Desc;
		const TCHAR* Label;
	};
	static const FBuildableOverrideSpec kBuildableOverrides[] = {
		{ TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Build_TradingPost.Build_TradingPost_C"),
		  TEXT("The Keep"),
		  TEXT("Stone-and-timber command keep housing the Keeper's Ledger, starter Hearth Burners, and milestone charter desk."),
		  TEXT("Build_TradingPost") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBench.Build_WorkBench_C"),
		  TEXT("Stone Workbench"),
		  TEXT("Masonry and joinery bench for hand-sawing planks, dressing stone, and forging early iron fittings."),
		  TEXT("Build_WorkBench") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBenchIntegrated.Build_WorkBenchIntegrated_C"),
		  TEXT("Stone Workbench"),
		  TEXT("Built-in crafting bench inside The Keep for hand-sawing planks, dressing stone, and forging ironwork."),
		  TEXT("Build_WorkBenchIntegrated") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C"),
		  TEXT("Timber Workshop"),
		  TEXT("Covered smithy and woodshop for assembling handheld tools like the Woodcutter's Axe and Hand Dredge Rig."),
		  TEXT("Build_Workshop") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C"),
		  TEXT("Hearth Burner"),
		  TEXT("Stone-hearth firebox that burns Timber Logs, Brushwood, Mulched Biomass, Pressed Kindling, or Kiln Charcoal to energize early beltworks."),
		  TEXT("Build_GeneratorBiomass_Automated") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
		  TEXT("Hearth Burner"),
		  TEXT("Integrated hearth firebox burning wood, kindling, or Kiln Charcoal to power The Keep's initial workshops."),
		  TEXT("Build_GeneratorIntegratedBiomass") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
		  TEXT("Stone Bloomery"),
		  TEXT("Masonry blast chimney that reduces Bog Iron and Malachite into Crude Wrought Iron and Copper Bars."),
		  TEXT("Build_SmelterMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
		  TEXT("Timber Sawmill"),
		  TEXT("Water-and-line-driven saw and press framing that cuts Timber Planks, dresses Cut Stone, and shapes iron plates."),
		  TEXT("Build_ConstructorMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Build_MinerMk1.Build_MinerMk1_C"),
		  TEXT("Timber-Frame Auger"),
		  TEXT("Heavy oak-framed vertical drill rig mounted over mineral nodes to raise ore or fieldstone continuously."),
		  TEXT("Build_MinerMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Build_ConveyorBeltMk1.Build_ConveyorBeltMk1_C"),
		  TEXT("Mk.1 Wooden Roller Belt"),
		  TEXT("Iron-strapped wooden trough with turning hardwood rollers for moving crates, stone, and ingots across short runs."),
		  TEXT("Build_ConveyorBeltMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPole/Build_ConveyorPole.Build_ConveyorPole_C"),
		  TEXT("Timber Roller Trestle"),
		  TEXT("Adjustable mortised oak support trestle elevating Wooden Roller Belts across uneven terrain."),
		  TEXT("Build_ConveyorPole") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Build_PowerPoleMk1.Build_PowerPoleMk1_C"),
		  TEXT("Timber Lantern Post Mk.1"),
		  TEXT("Copper-capped oak post carrying insulated conduit lines and warm amber forge lanterns."),
		  TEXT("Build_PowerPoleMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Build_ConveyorLiftMk1.Build_ConveyorLiftMk1_C"),
		  TEXT("Wooden Bucket Elevator Mk.1"),
		  TEXT("Enclosed timber chute carrying materials vertically between castle floors and belt trestles."),
		  TEXT("Build_ConveyorLiftMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C"),
		  TEXT("Timber Gate Splitter"),
		  TEXT("Oak junction box with weighted iron diverter gates splitting incoming items across up to three roller belts."),
		  TEXT("Build_ConveyorAttachmentSplitter") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_Merger/Build_ConveyorAttachmentMerger.Build_ConveyorAttachmentMerger_C"),
		  TEXT("Timber Hopper Merger"),
		  TEXT("Sloped oak-and-iron collector hopper merging up to three roller belt feeds into a single trunk."),
		  TEXT("Build_ConveyorAttachmentMerger") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C"),
		  TEXT("Timber Storage Chest"),
		  TEXT("Large iron-banded strongbox chest with front and rear roller-belt ports for bulk stockpiling."),
		  TEXT("Build_StorageContainerMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StoragePlayer.Build_StoragePlayer_C"),
		  TEXT("Ironbound Footlocker"),
		  TEXT("Compact oak chest fastened with forged iron straps for keeping personal tools, timber, and cut stone."),
		  TEXT("Build_StoragePlayer") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageIntegrated.Build_StorageIntegrated_C"),
		  TEXT("Ironbound Footlocker"),
		  TEXT("Integrated strongbox trunk built into The Keep courtyard."),
		  TEXT("Build_StorageIntegrated") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/HubTerminal/Build_HubTerminal.Build_HubTerminal_C"),
		  TEXT("Keeper's Ledger"),
		  TEXT("Guild charter terminal used to ratify Keep Upgrades and dispatch supplies toward Spire milestones."),
		  TEXT("Build_HubTerminal") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Build_LookoutTower.Build_LookoutTower_C"),
		  TEXT("Wooden Lookout Tower"),
		  TEXT("Braced timber watchtower with climbable oak ladder and crenellated gallery for surveying estate layouts."),
		  TEXT("Build_LookoutTower") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Build_Mam.Build_Mam_C"),
		  TEXT("Scholar's Study"),
		  TEXT("Alchemical desk, astrolabe, and field ledger bench for examining unfamiliar relics and botanical specimens."),
		  TEXT("Build_Mam") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/Build_SpaceElevator.Build_SpaceElevator_C"),
		  TEXT("Spire of Ascension"),
		  TEXT("Monumental stone-and-oak guild tower that receives tier shipments to awaken higher ages of craft and arcana."),
		  TEXT("Build_SpaceElevator") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x1_01.Build_Foundation_8x1_01_C"),
		  TEXT("Timber Foundation (1m)"),
		  TEXT("Shallow stone-and-timber courtyard deck that levels ground grids for tidy medieval workshops."),
		  TEXT("Build_Foundation_8x1_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x2_01.Build_Foundation_8x2_01_C"),
		  TEXT("Timber Foundation (2m)"),
		  TEXT("Heavy timber-framed masonry plinth platform for leveling hillside estates and multi-tier workshops."),
		  TEXT("Build_Foundation_8x2_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x4_01.Build_Foundation_8x4_01_C"),
		  TEXT("Timber Foundation (4m)"),
		  TEXT("Deep battered rough-stone bastion block topped with heavy oak decking for uneven terrain."),
		  TEXT("Build_Foundation_8x4_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x1_01.Build_Ramp_8x1_01_C"),
		  TEXT("Timber Ramp (1m)"),
		  TEXT("Gentle timber-planked incline deck for walkways and terraced workshops."),
		  TEXT("Build_Ramp_8x1_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x2_01.Build_Ramp_8x2_01_C"),
		  TEXT("Timber Ramp (2m)"),
		  TEXT("Masonry-and-timber sloped causeway linking stepped factory terraces."),
		  TEXT("Build_Ramp_8x2_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x4_01.Build_Ramp_8x4_01_C"),
		  TEXT("Timber Ramp (4m)"),
		  TEXT("Steep timber-and-stone bastion incline climbing full 4m castle levels."),
		  TEXT("Build_Ramp_8x4_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_8x4_01.Build_Wall_8x4_01_C"),
		  TEXT("Timber-Plaster Wall (4m)"),
		  TEXT("Full-height medieval wattle-and-daub wall framed with dark oak timbers and cross-bracing."),
		  TEXT("Build_Wall_8x4_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x1.Build_Wall_Orange_8x1_C"),
		  TEXT("Timber-Plaster Wall (1m)"),
		  TEXT("Low parapet curb and half-timbered plaster trim course for balconies and workshop bays."),
		  TEXT("Build_Wall_Orange_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
		  TEXT("Cobble & Gear Mason"),
		  TEXT("Heavy timber-gantry workshop and dual-feed iron screw press that joins timber, stone, and ironwork into complex Tier 2 parts."),
		  TEXT("Build_AssemblerMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Build_ConveyorBeltMk2.Build_ConveyorBeltMk2_C"),
		  TEXT("Mk.2 Riveted Iron Belt"),
		  TEXT("Reinforced wrought-iron channel track carrying spun steel rollers at 120 items/min across castle estates."),
		  TEXT("Build_ConveyorBeltMk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Build_ConveyorLiftMk2.Build_ConveyorLiftMk2_C"),
		  TEXT("Mk.2 Iron Chain Lift"),
		  TEXT("Heavy iron vertical hoist shaft and riveted bucket shelves elevating materials at 120 items/min between fortress levels."),
		  TEXT("Build_ConveyorLiftMk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Build_ConveyorPoleStackable.Build_ConveyorPoleStackable_C"),
		  TEXT("Iron Stackable Belt Portal"),
		  TEXT("Climbable wrought-iron gantry frame anchored on dressed stone plinths for stacking multi-tier roller belt corridors."),
		  TEXT("Build_ConveyorPoleStackable") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk2/Build_PowerPoleMk2.Build_PowerPoleMk2_C"),
		  TEXT("Reinforced Power Post Mk.2"),
		  TEXT("Octagonal dressed-stone spire crowned with a seven-spool copper and brass junction wheel."),
		  TEXT("Build_PowerPoleMk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Build_JumpPadAdjustable.Build_JumpPadAdjustable_C"),
		  TEXT("Medieval Catapult Pad"),
		  TEXT("Spring-tensioned oak launch deck on a dressed-stone plinth engineered to vault Pioneers across factory walls."),
		  TEXT("Build_JumpPadAdjustable") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/LandingPad/Build_LandingPad.Build_LandingPad_C"),
		  TEXT("Haystack Landing Cushion"),
		  TEXT("Broad stone-and-timber crib heaped with bound golden straw bales and quilted leather cushions for safe high-altitude drops."),
		  TEXT("Build_LandingPad") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Build_ResourceSink.Build_ResourceSink_C"),
		  TEXT("Guild Tribute Kiln"),
		  TEXT("Beehive brick guild furnace and staging yard that assesses excess wares and issues Guild Writs."),
		  TEXT("Build_ResourceSink") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/Build_ResourceSinkShop.Build_ResourceSinkShop_C"),
		  TEXT("Guild Quartermaster Stall"),
		  TEXT("Roofed masonry and oak trading stall where Guild Writs are exchanged for architectural masonry and artisan tools."),
		  TEXT("Build_ResourceSinkShop") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x1.Build_Foundation_Concrete_8x1_C"),
		  TEXT("Dressed Stone Foundation (1m)"),
		  TEXT("Precision-cut limestone ashlar floor deck (1m) trimmed with riveted wrought-iron corner straps."),
		  TEXT("Build_Foundation_Concrete_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x2.Build_Foundation_Concrete_8x2_C"),
		  TEXT("Dressed Stone Foundation (2m)"),
		  TEXT("Heavy dressed limestone block platform (2m) with chiseled bevel courses and iron cramps."),
		  TEXT("Build_Foundation_Concrete_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x4.Build_Foundation_Concrete_8x4_C"),
		  TEXT("Dressed Stone Foundation (4m)"),
		  TEXT("Monumental ashlar limestone bastion plinth (4m) for tall masonry fortresses and catwalks."),
		  TEXT("Build_Foundation_Concrete_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x1.Build_Wall_Concrete_8x1_C"),
		  TEXT("Dressed Stone Battlement (1m)"),
		  TEXT("Crenellated dressed-limestone castle battlement parapet (1m) with bevelled merlons and iron tie cramps."),
		  TEXT("Build_Wall_Concrete_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4.Build_Wall_Concrete_8x4_C"),
		  TEXT("Dressed Stone Wall (4m)"),
		  TEXT("Full-height coursed limestone fortress wall with iron tie cramps."),
		  TEXT("Build_Wall_Concrete_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
		  TEXT("Brass Foundry"),
		  TEXT("Dual-feed brick blast furnace that alloys Brass Ingots and refines Crucible Steel from ore and Anthracite Coal."),
		  TEXT("Build_FoundryMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Build_WaterPump.Build_WaterPump_C"),
		  TEXT("Waterwheel Pump"),
		  TEXT("Paddled oak waterwheel pump house moored on deep water to draw Pure Spring Water up to 120 m3/min."),
		  TEXT("Build_WaterPump") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline.Build_Pipeline_C"),
		  TEXT("Tarnished Copper Pipe Mk.1"),
		  TEXT("Riveted copper-and-brass conduit with pressure sighting rings rated to 300 m3/min of spring water or steam."),
		  TEXT("Build_Pipeline") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline_NoIndicator.Build_Pipeline_NoIndicator_C"),
		  TEXT("Clean Copper Pipe Mk.1"),
		  TEXT("Smooth uninterrupted copper-and-brass pressure conduit rated to 300 m3/min without sight rings."),
		  TEXT("Build_Pipeline_NoIndicator") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipelineSupport.Build_PipelineSupport_C"),
		  TEXT("Copper Pipe Yoke Support"),
		  TEXT("Dressed-stone plinth and adjustable iron stanchion fitted with a bolted brass pipe cradle."),
		  TEXT("Build_PipelineSupport") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_Cross.Build_PipelineJunction_Cross_C"),
		  TEXT("Brass Four-Way Manifold"),
		  TEXT("Riveted cast-brass cross junction dividing or combining up to four Tarnished Copper Pipes."),
		  TEXT("Build_PipelineJunction_Cross") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_T.Build_PipelineJunction_T_C"),
		  TEXT("Brass T-Manifold"),
		  TEXT("Riveted three-way cast-brass T-junction branching a pressurized line at right angles."),
		  TEXT("Build_PipelineJunction_T") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeValve/Build_Valve.Build_Valve_C"),
		  TEXT("Brass Pressure Valve"),
		  TEXT("Handwheel-actuated brass gate valve that prevents backflow and throttles fluid or steam throughput."),
		  TEXT("Build_Valve") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipePump/Build_PipelinePump.Build_PipelinePump_C"),
		  TEXT("Clockwork Booster Pump"),
		  TEXT("Gear-driven brass volute booster pump restoring up to 20 m of upward vertical head pressure."),
		  TEXT("Build_PipelinePump") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StorageTank/Build_PipeStorageTank.Build_PipeStorageTank_C"),
		  TEXT("Stone Cistern"),
		  TEXT("Hooped ashlar-and-brick pressure vessel buffering up to 400 m3 of Pure Spring Water or High-Pressure Steam."),
		  TEXT("Build_PipeStorageTank") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerLine/Build_PowerLine.Build_PowerLine_C"),
		  TEXT("Conduit Line"),
		  TEXT("Tarred hemp and braided copper power line spanning between Lantern Posts, windmills, and workshops."),
		  TEXT("Build_PowerLine") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_TruckStation.Build_TruckStation_C"),
		  TEXT("Coach Depot"),
		  TEXT("Timber-and-brick overland freight depot engineered to load, unload, and fuel motorized Steam Coaches and heavy freight wagons."),
		  TEXT("Build_TruckStation") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Build_ManufacturerMk1.Build_ManufacturerMk1_C"),
		  TEXT("Clockwork Grand Assembler"),
		  TEXT("Four-input mahogany-and-brass automaton hall driven by an overhead rotating cam shaft to weave complex assemblies."),
		  TEXT("Build_ManufacturerMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Build_MinerMk2.Build_MinerMk2_C"),
		  TEXT("Deep-Core Drill Mk.2"),
		  TEXT("Reinforced derrick excavator driving a counter-weighted brass-and-steel auger into rich mineral seams at double output."),
		  TEXT("Build_MinerMk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Build_StorageContainerMk2.Build_StorageContainerMk2_C"),
		  TEXT("Grand Storage Vault"),
		  TEXT("Double-deck mahogany and brass strongbox vault featuring stacked input/output ports and twin lockwork doors."),
		  TEXT("Build_StorageContainerMk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Build_PowerStorageMk1.Build_PowerStorageMk1_C"),
		  TEXT("Aether Capacitor"),
		  TEXT("Arcane-core fly-coil vessel buffering up to 100 MWh of surplus grid power behind an orbiting levitation rotor."),
		  TEXT("Build_PowerStorageMk1") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTower.Build_PowerTower_C"),
		  TEXT("High-Tension Power Tower"),
		  TEXT("Monumental ashlar stone and wrought-iron transmission pylon carrying twin-circuit Sun-Gold catenaries across valleys."),
		  TEXT("Build_PowerTower") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTowerPlatform.Build_PowerTowerPlatform_C"),
		  TEXT("Power Tower Watch-Platform"),
		  TEXT("High-Tension Power Tower outfitted with a cantilevered oak and brass survey gallery and climbable iron ladder."),
		  TEXT("Build_PowerTowerPlatform") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Build_PowerPoleMk3.Build_PowerPoleMk3_C"),
		  TEXT("Brass Lightning Pylon Mk.3"),
		  TEXT("Tall brass spire crowned with tiered Sun-Gold Tesla rings supporting up to ten high-tension conduit links."),
		  TEXT("Build_PowerPoleMk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner.Build_BlueprintDesigner_C"),
		  TEXT("Guild Drafting Pavilion"),
		  TEXT("Stone-flagged guild design floor anchored by an illuminated basalt Drafting Lectern for recording repeatable blueprints."),
		  TEXT("Build_BlueprintDesigner") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk3/Build_ConveyorBeltMk3.Build_ConveyorBeltMk3_C"),
		  TEXT("Mk.3 Clockwork Track Belt"),
		  TEXT("Interlocking articulated trackway inlaid with glowing arcane chevrons moving cargo at 270 items/min."),
		  TEXT("Build_ConveyorBeltMk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk3/Build_ConveyorLiftMk3.Build_ConveyorLiftMk3_C"),
		  TEXT("Mk.3 Clockwork Chain Lift"),
		  TEXT("Mahogany-and-brass spur-geared vertical chain hoist elevating up to 270 items/min cleanly between floors."),
		  TEXT("Build_ConveyorLiftMk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyper/Build_PipeHyper.Build_PipeHyper_C"),
		  TEXT("Aether-Vane Pneumatic Tube"),
		  TEXT("Ribbed crystal-glass and brass pneumatic transit conduit propelling Pioneers at high speed across the realm."),
		  TEXT("Build_PipeHyper") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Build_PipeHyperStart.Build_PipeHyperStart_C"),
		  TEXT("Pneumatic Intake Bell"),
		  TEXT("Aether-charged flared brass bell mouth accelerating Pioneers seamlessly into Aether-Vane Pneumatic Tubes."),
		  TEXT("Build_PipeHyperStart") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperSupport/Build_PipeHyperSupport.Build_PipeHyperSupport_C"),
		  TEXT("Pneumatic Tube Support"),
		  TEXT("Adjustable ashlar plinth and Sun-Gold circular clamp cradling elevated Pneumatic Tube runs."),
		  TEXT("Build_PipeHyperSupport") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_HyperPoleStackable.Build_HyperPoleStackable_C"),
		  TEXT("Stackable Pneumatic Tube Gantry"),
		  TEXT("Climbable wrought-iron and brass gantry frame for routing multi-tier Pneumatic Tube corridors."),
		  TEXT("Build_HyperPoleStackable") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipeSupportStackable.Build_PipeSupportStackable_C"),
		  TEXT("Stackable Copper Pipe Gantry"),
		  TEXT("Tall climbable iron-and-copper gantry frame stacking Tarnished Copper Pipes in dense manifold corridors."),
		  TEXT("Build_PipeSupportStackable") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperJunction/Build_HyperTubeJunction.Build_HyperTubeJunction_C"),
		  TEXT("Pneumatic 3-Way Junction"),
		  TEXT("Symmetrical three-way cast-brass pneumatic diverter routing transit tubes at 120-degree branches."),
		  TEXT("Build_HyperTubeJunction") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Build_HypertubeTJunction.Build_HypertubeTJunction_C"),
		  TEXT("Pneumatic Branch Manifold"),
		  TEXT("Orthogonal brass-and-basalt T-manifold splitting a lateral transit spur off an existing Pneumatic Tube trunk."),
		  TEXT("Build_HypertubeTJunction") },
		// Frosttide (Midwinter Solstice) seasonal buildables
		{ TEXT("/Game/FactoryGame/Events/Christmas/UI/Calendar/BP_ChristmasCalendar.BP_ChristmasCalendar_C"),
		  TEXT("Solstice Advent Calendar"),
		  TEXT("Daily Midwinter Solstice advent board mounted on The Keep's front porch wall. Open each day's panel to claim Frosttide Scrolls and festive curios."),
		  TEXT("BP_ChristmasCalendar") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/TreeDecor/Build_XmassTree.Build_XmassTree_C"),
		  TEXT("Great Solstice Evergreen"),
		  TEXT("Monumental centerpiece evergreen raised and adorned across four Frosttide research stages in the Scholar's Study."),
		  TEXT("Build_XmassTree") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Holiday/Build_TreeGiftProducer/Build_TreeGiftProducer.Build_TreeGiftProducer_C"),
		  TEXT("Frosttide Gift-Sapling"),
		  TEXT("Enchanted evergreen sapling that automatically produces 15 Frosttide Gifts/min onto an attached roller belt."),
		  TEXT("Build_TreeGiftProducer") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/CandyCaneDecor/Build_CandyCaneDecor.Build_CandyCaneDecor_C"),
		  TEXT("Peppermint Garland"),
		  TEXT("Festive oversized peppermint candy-cane ornament for decorating your workshops."),
		  TEXT("Build_CandyCaneDecor") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/WreathDecor/Build_WreathDecor.Build_WreathDecor_C"),
		  TEXT("Frosttide Wreath Garland"),
		  TEXT("Ornamental evergreen and ribbon wreath for adorning castle walls and halls."),
		  TEXT("Build_WreathDecor") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowmanDecor/Build_Snowman.Build_Snowman_C"),
		  TEXT("Frosttide Snowman"),
		  TEXT("Cheerful conjured-snow companion sculpted to brighten winter workshops."),
		  TEXT("Build_Snowman") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/PowerLineLights/Build_XmassLightsLine.Build_XmassLightsLine_C"),
		  TEXT("Solstice Lantern-Strings"),
		  TEXT("Glowing festive lantern-strung arcane power line connecting pylons and workshops."),
		  TEXT("Build_XmassLightsLine") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowDispenser/Build_SnowDispenser.Build_SnowDispenser_C"),
		  TEXT("Frosttide Snow Dispenser"),
		  TEXT("Enchanted winter emitter that gently blankets nearby workshops in falling snow."),
		  TEXT("Build_SnowDispenser") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowCannon/Build_SnowCannon.Build_SnowCannon_C"),
		  TEXT("Flurry Bombard"),
		  TEXT("Festive winter bombard firing celebratory bursts of conjured snow."),
		  TEXT("Build_SnowCannon") },
	};
	for (const FBuildableOverrideSpec& Spec : kBuildableOverrides)
	{
		ApplyBuildableMetadata(Spec.Path, Spec.Name, Spec.Desc, Spec.Label);
	}
	if (UClass* TractorClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/BP_Tractor.BP_Tractor_C"),
		AFGVehicle::StaticClass(),
		TEXT("BP_Tractor")))
	{
		if (AFGVehicle* TractorCDO = Cast<AFGVehicle>(TractorClass->GetDefaultObject()))
		{
			TractorCDO->mDisplayName = FText::FromString(TEXT("Steam Coach"));
			TractorCDO->mDescription = FText::FromString(TEXT("Steam-traction iron-shod overland coach built for long-range bulk haulage between outposts and Coach Depots."));
		}
	}

	// 8. Timber-and-stone Tier 0-1 building & customizer recipe cost overhaul
	auto ApplyBuildingCost = [](const TCHAR* Path, std::initializer_list<FRecipeIngredientSpec> List, const TCHAR* Label)
	{
		SetRecipeIngredients(Path, TArrayView<const FRecipeIngredientSpec>(List.begin(), List.size()), Label);
	};
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorBeltMk1.Recipe_ConveyorBeltMk1_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), FantisFactoryCore::kBeltMk1PlankCost } },
		TEXT("Recipe_ConveyorBeltMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorPole.Recipe_ConveyorPole_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 1 } },
		TEXT("Recipe_ConveyorPole"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PowerPoleMk1.Recipe_PowerPoleMk1_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 1 }, { kDescWirePath, TEXT("Desc_Wire"), 2 } },
		TEXT("Recipe_PowerPoleMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_WorkBench.Recipe_WorkBench_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescStonePath, TEXT("Desc_Stone"), 6 } },
		TEXT("Recipe_WorkBench"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Workshop.Recipe_Workshop_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } },
		TEXT("Recipe_Workshop"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_StoragePlayer.Recipe_StoragePlayer_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } },
		TEXT("Recipe_StoragePlayer"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_StorageContainerMk1.Recipe_StorageContainerMk1_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } },
		TEXT("Recipe_StorageContainerMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorBiomass_Automated.Recipe_GeneratorBiomass_Automated_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 8 }, { kDescWirePath, TEXT("Desc_Wire"), 8 } },
		TEXT("Recipe_GeneratorBiomass_Automated"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_SmelterBasicMk1.Recipe_SmelterBasicMk1_C"),
		{ { kDescStonePath, TEXT("Desc_Stone"), 12 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescWirePath, TEXT("Desc_Wire"), 4 } },
		TEXT("Recipe_SmelterBasicMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConstructorMk1.Recipe_ConstructorMk1_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescCablePath, TEXT("Desc_Cable"), 4 } },
		TEXT("Recipe_ConstructorMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_MinerMk1.Recipe_MinerMk1_C"),
		{ { kDescPortableMinerPath, TEXT("PortableMiner"), 1 }, { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 } },
		TEXT("Recipe_MinerMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_PortableMiner.Recipe_PortableMiner_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } },
		TEXT("Recipe_PortableMiner"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorLiftMk1.Recipe_ConveyorLiftMk1_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 } },
		TEXT("Recipe_ConveyorLiftMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitter.Recipe_ConveyorAttachmentSplitter_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescCablePath, TEXT("Desc_Cable"), 2 } },
		TEXT("Recipe_ConveyorAttachmentSplitter"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentMerger.Recipe_ConveyorAttachmentMerger_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } },
		TEXT("Recipe_ConveyorAttachmentMerger"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_LookoutTower.Recipe_LookoutTower_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 6 } },
		TEXT("Recipe_LookoutTower"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Mam.Recipe_Mam_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescWirePath, TEXT("Desc_Wire"), 10 } },
		TEXT("Recipe_Mam"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/TowTruck/Recipe_SpaceElevator.Recipe_SpaceElevator_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 250 }, { kDescPlanksPath, TEXT("TimberPlanks"), 200 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 150 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 200 }, { kDescWirePath, TEXT("Desc_Wire"), 400 } },
		TEXT("Recipe_SpaceElevator"));

	// Customizer material finish + structural Timber Foundation/Ramp/Wall recipes
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_Default.Recipe_Material_Foundation_Default_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 } },
		TEXT("Recipe_Material_Foundation_Default"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Wall_Orange.Recipe_Material_Wall_Orange_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 } },
		TEXT("Recipe_Material_Wall_Orange"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x1_01.Recipe_Foundation_8x1_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_Foundation_8x1_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x2_01.Recipe_Foundation_8x2_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 3 } },
		TEXT("Recipe_Foundation_8x2_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Foundations/Recipe_Foundation_8x4_01.Recipe_Foundation_8x4_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 4 } },
		TEXT("Recipe_Foundation_8x4_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Ramps/Recipe_Ramp_8x1_01.Recipe_Ramp_8x1_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_Ramp_8x1_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Ramps/Recipe_Ramp_8x2_01.Recipe_Ramp_8x2_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 3 } },
		TEXT("Recipe_Ramp_8x2_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Ramps/Recipe_Ramp_8x4_01.Recipe_Ramp_8x4_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 4 } },
		TEXT("Recipe_Ramp_8x4_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Walls/Recipe_Wall_8x4_01.Recipe_Wall_8x4_01_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 }, { kDescPlanksPath, TEXT("TimberPlanks"), 2 } },
		TEXT("Recipe_Wall_8x4_01"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Walls/Recipe_Wall_Orange_8x1.Recipe_Wall_Orange_8x1_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 1 } },
		TEXT("Recipe_Wall_Orange_8x1"));

	// 9. Keep Upgrades 1-6 (Schematic_Tutorial1..5) & Tier 1 Milestones (Schematic_1-1..1-3)
	auto ApplyMilestone = [](
		const TCHAR* Path,
		const TCHAR* Name,
		const TCHAR* Desc,
		std::initializer_list<FRecipeIngredientSpec> Costs,
		const float TimeSec,
		const TCHAR* Label)
	{
		SetSchematicCostAndMetadata(
			Path, Name, Desc,
			TArrayView<const FRecipeIngredientSpec>(Costs.begin(), Costs.size()),
			TimeSec, Label);
	};
	auto ApplyMilestoneIcon = [](
		const TCHAR* Path,
		const TCHAR* BigIconPath,
		const TCHAR* SmallIconPath,
		const TCHAR* Label)
	{
#if !UE_SERVER
		if (IsRunningDedicatedServer())
		{
			return;
		}
		if (UClass* SchemClass = LoadGenericClass(Path, UFGSchematic::StaticClass(), Label))
		{
			if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
			{
				ApplySchematicIcons(SchemCDO, BigIconPath, SmallIconPath, FVector2f(256.0f, 256.0f), Label);
			}
		}
#else
		(void)Path;
		(void)BigIconPath;
		(void)SmallIconPath;
		(void)Label;
#endif
	};

	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1.Schematic_Tutorial1_C"),
		TEXT("Keep Upgrade 1: Workshop & Dredging"),
		TEXT("Equips The Keep with the Timber Workshop and Hand Dredge Rig for manual ore sampling."),
		{ { kDescIronRodPath, TEXT("Desc_IronRod"), 10 } },
		0.0f, TEXT("Schematic_Tutorial1"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1_5.Schematic_Tutorial1_5_C"),
		TEXT("Keep Upgrade 2: Bloomery & Copper"),
		TEXT("Equips The Keep with the Stone Bloomery, Malachite reduction, and Drawn Copper Wire craft."),
		{ { kDescIronRodPath, TEXT("Desc_IronRod"), 20 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 10 } },
		0.0f, TEXT("Schematic_Tutorial1_5"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial2.Schematic_Tutorial2_C"),
		TEXT("Keep Upgrade 3: Sawmill & Joinery"),
		TEXT("Equips The Keep with the Timber Sawmill, Cut Stone masonry, Iron Rivets & Bolts, Riveted Iron Plates, and illuminated Lantern Posts."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 20 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 20 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 20 }, { kDescWirePath, TEXT("Desc_Wire"), 20 } },
		0.0f, TEXT("Schematic_Tutorial2"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial3.Schematic_Tutorial3_C"),
		TEXT("Keep Upgrade 4: Timber Rollers"),
		TEXT("Grants access to Wooden Roller Belts and elevated Timber Trestles to link your yard."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 40 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 60 }, { kDescCablePath, TEXT("Desc_Cable"), 20 }, { kDescCementPath, TEXT("Desc_Cement"), 15 } },
		0.0f, TEXT("Schematic_Tutorial3"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial4.Schematic_Tutorial4_C"),
		TEXT("Keep Upgrade 5: Deep Augers & Vaults"),
		TEXT("Unlocks the automated Timber-Frame Auger and iron-strapped Timber Storage Chests."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 60 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 60 }, { kDescCablePath, TEXT("Desc_Cable"), 40 }, { kDescCementPath, TEXT("Desc_Cement"), 25 } },
		0.0f, TEXT("Schematic_Tutorial4"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial5.Schematic_Tutorial5_C"),
		TEXT("Keep Upgrade 6: Charter of Ascension"),
		TEXT("Authorizes construction of the Hearth Burner and the Spire of Ascension."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 100 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 80 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 80 }, { kDescWirePath, TEXT("Desc_Wire"), 100 }, { kDescCementPath, TEXT("Desc_Cement"), 50 } },
		0.0f, TEXT("Schematic_Tutorial5"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-1.Schematic_1-1_C"),
		TEXT("Timber & Masonry Estate"),
		TEXT("Unlocks Timber Foundations, Masonry Ramps, Timber-Plaster Walls, and the Wooden Lookout Tower."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 150 }, { kDescCementPath, TEXT("Desc_Cement"), 150 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 80 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 80 } },
		120.0f, TEXT("Schematic_1-1"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-2.Schematic_1-2_C"),
		TEXT("Timber Roller Logistics"),
		TEXT("Unlocks Timber Gate Splitters, Hopper Mergers, and vertical Bucket Elevators for multi-floor workshops."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 120 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 120 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 120 }, { kDescWirePath, TEXT("Desc_Wire"), 250 } },
		180.0f, TEXT("Schematic_1-2"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-3.Schematic_1-3_C"),
		TEXT("Scholarly Inquiry"),
		TEXT("Unlocks the Scholar's Study, Ironbound Footlocker, and relic cataloguing."),
		{ { kDescWirePath, TEXT("Desc_Wire"), 250 }, { kDescIronScrewPath, TEXT("Desc_IronScrew"), 250 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 100 }, { kDescPlanksPath, TEXT("TimberPlanks"), 80 } },
		180.0f, TEXT("Schematic_1-3"));

	// 10. Tier 2 ("Masonry, Gears & Charcoal") Part Recipes, Building Costs & Milestones
	auto ApplyPartRecipe = [](
		const TCHAR* Path,
		std::initializer_list<FRecipeIngredientSpec> Ingredients,
		std::initializer_list<FRecipeIngredientSpec> Products,
		const float DurationSec,
		const TCHAR* Label)
	{
		SetRecipeDefinition(
			Path,
			TArrayView<const FRecipeIngredientSpec>(Ingredients.begin(), Ingredients.size()),
			TArrayView<const FRecipeIngredientSpec>(Products.begin(), Products.size()),
			DurationSec,
			Label);
	};

	// Cobble & Gear Mason has strictly 2 belt inputs — every Assembler recipe uses 2 inputs.
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_IronPlateReinforced.Recipe_IronPlateReinforced_C"),
		{ { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescIronScrewPath, TEXT("Desc_IronScrew"), 12 } },
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 1 } },
		12.0f,
		TEXT("Recipe_IronPlateReinforced"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_Rotor.Recipe_Rotor_C"),
		{ { kDescIronRodPath, TEXT("Desc_IronRod"), 5 }, { kDescIronScrewPath, TEXT("Desc_IronScrew"), 25 } },
		{ { kDescRotorPath, TEXT("Desc_Rotor"), 1 } },
		15.0f,
		TEXT("Recipe_Rotor"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_ModularFrame.Recipe_ModularFrame_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 3 }, { kDescCementPath, TEXT("Desc_Cement"), 6 } },
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 2 } },
		60.0f,
		TEXT("Recipe_ModularFrame"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_1.Recipe_SpaceElevatorPart_1_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 1 }, { kDescRotorPath, TEXT("Desc_Rotor"), 1 } },
		{ { kDescPhase1PartPath, TEXT("Desc_SpaceElevatorPart_1"), 1 } },
		30.0f,
		TEXT("Recipe_SpaceElevatorPart_1"));

	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorBeltMk2.Recipe_ConveyorBeltMk2_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 1 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 1 } },
		TEXT("Recipe_ConveyorBeltMk2"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorLiftMk2.Recipe_ConveyorLiftMk2_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } },
		TEXT("Recipe_ConveyorLiftMk2"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorPoleStackable.Recipe_ConveyorPoleStackable_C"),
		{ { kDescIronRodPath, TEXT("Desc_IronRod"), 2 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_ConveyorPoleStackable"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_AssemblerMk1.Recipe_AssemblerMk1_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 8 }, { kDescRotorPath, TEXT("Desc_Rotor"), 4 }, { kDescCementPath, TEXT("Desc_Cement"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 10 } },
		TEXT("Recipe_AssemblerMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PowerPoleMk2.Recipe_PowerPoleMk2_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 6 } },
		TEXT("Recipe_PowerPoleMk2"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_JumpPadAdjustable.Recipe_JumpPadAdjustable_C"),
		{ { kDescRotorPath, TEXT("Desc_Rotor"), 2 }, { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 10 } },
		TEXT("Recipe_JumpPadAdjustable"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_UJellyLandingPad.Recipe_UJellyLandingPad_C"),
		{ { kDescRotorPath, TEXT("Desc_Rotor"), 4 }, { kDescBiomassPath, TEXT("Desc_GenericBiomass"), 20 }, { kDescPlanksPath, TEXT("TimberPlanks"), 16 }, { kDescCablePath, TEXT("Desc_Cable"), 10 } },
		TEXT("Recipe_UJellyLandingPad"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ResourceSink.Recipe_ResourceSink_C"),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 15 }, { kDescCementPath, TEXT("Desc_Cement"), 20 }, { kDescCablePath, TEXT("Desc_Cable"), 30 } },
		TEXT("Recipe_ResourceSink"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ResourceSinkShop.Recipe_ResourceSinkShop_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 10 }, { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 10 } },
		TEXT("Recipe_ResourceSinkShop"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_Concrete.Recipe_Material_Foundation_Concrete_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_Material_Foundation_Concrete"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Wall_Concrete.Recipe_Material_Wall_Concrete_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_Material_Wall_Concrete"));

	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-1.Schematic_2-1_C"),
		TEXT("Masonry & Gearworks"),
		TEXT("Unlocks the dual-input Cobble & Gear Mason, Hammered Copper Sheets, Iron Gears, Dressed Stone Frames, and Clockwork Framing."),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 150 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 100 }, { kDescCementPath, TEXT("Desc_Cement"), 150 }, { kDescCablePath, TEXT("Desc_Cable"), 80 } },
		180.0f, TEXT("Schematic_2-1"));
	ApplyMilestone(kSchematic2_2Path,
		TEXT("Charcoal & Fuel Refining"),
		TEXT("Unlocks Kiln Charcoal burning from timber logs in the Stone Bloomery along with Pressed Kindling briquettes and extra inventory pockets."),
		{ { kDescWoodPath, TEXT("TimberLogs"), 40 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 120 }, { kDescCementPath, TEXT("Desc_Cement"), 60 }, { kDescIronScrewPath, TEXT("Desc_IronScrew"), 100 } },
		180.0f, TEXT("Schematic_2-2"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-3.Schematic_2-3_C"),
		TEXT("Catapults & Haystacks"),
		TEXT("Unlocks spring-tensioned Medieval Catapult Pads and bound golden-straw Haystack Landing Cushions."),
		{ { kDescRotorPath, TEXT("Desc_Rotor"), 40 }, { kDescPlanksPath, TEXT("TimberPlanks"), 120 }, { kDescCablePath, TEXT("Desc_Cable"), 80 }, { kDescCementPath, TEXT("Desc_Cement"), 80 } },
		180.0f, TEXT("Schematic_2-3"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-5.Schematic_2-5_C"),
		TEXT("Guild Tribute & Quartermaster"),
		TEXT("Unlocks the Guild Tribute Kiln for minting Guild Writs and the Quartermaster Stall for purchasing Dressed Stone architecture."),
		{ { kDescCementPath, TEXT("Desc_Cement"), 200 }, { kDescWirePath, TEXT("Desc_Wire"), 200 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 100 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 100 } },
		180.0f, TEXT("Schematic_2-5"));
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-2.Schematic_3-2_C"),
		TEXT("Riveted Iron Logistics Mk.2"),
		TEXT("Unlocks 120 items/min Mk.2 Riveted Iron Roller Belts, Mk.2 Iron Chain Lifts, and Iron Stackable Belt Portals."),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 40 }, { kDescCementPath, TEXT("Desc_Cement"), 120 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 150 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 150 } },
		240.0f, TEXT("Schematic_3-2"));

	// 11. Tier 3 ("Early Steampunk & Brass Alloys") Part/Building Recipes & Milestones
	static const TCHAR* kSchematic3_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-1.Schematic_3-1_C");
	static const TCHAR* kSchematic3_4Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-4.Schematic_3-4_C");
	static const TCHAR* kSchematic5_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-1.Schematic_5-1_C");
	static const TCHAR* kRecipeValvePath = TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Valve.Recipe_Valve_C");

	// Re-route Brass Tubing (Desc_SteelPipe) to consume Brass Ingots forged in the Brass Foundry
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_SteelPipe.Recipe_SteelPipe_C"),
		{ { kDescBrassIngotPath, TEXT("FF_BrassIngot"), 3 } },
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 2 } },
		4.0f,
		TEXT("Recipe_SteelPipe_BrassTubing"));

	// Tier 3 Building BuildGun Costs
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_SmelterMk1.Recipe_SmelterMk1_C"),
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 10 }, { kDescRotorPath, TEXT("Desc_Rotor"), 10 }, { kDescCementPath, TEXT("Desc_Cement"), 20 } },
		TEXT("Recipe_Foundry_SmelterMk1"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_WaterPump.Recipe_WaterPump_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 20 }, { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 10 }, { kDescRotorPath, TEXT("Desc_Rotor"), 10 }, { kDescPlanksPath, TEXT("TimberPlanks"), 12 } },
		TEXT("Recipe_WaterPump"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Pipeline.Recipe_Pipeline_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 1 } },
		TEXT("Recipe_Pipeline"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Pipeline_NoIndicator.Recipe_Pipeline_NoIndicator_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 1 } },
		TEXT("Recipe_Pipeline_NoIndicator"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipeSupport.Recipe_PipeSupport_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 } },
		TEXT("Recipe_PipeSupport"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelineJunction_Cross.Recipe_PipelineJunction_Cross_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 5 } },
		TEXT("Recipe_PipelineJunction_Cross"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelineJunction_T.Recipe_PipelineJunction_T_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 5 } },
		TEXT("Recipe_PipelineJunction_T"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelinePump.Recipe_PipelinePump_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 }, { kDescRotorPath, TEXT("Desc_Rotor"), 2 } },
		TEXT("Recipe_PipelinePump"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipeStorageTank.Recipe_PipeStorageTank_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 10 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 5 }, { kDescCementPath, TEXT("Desc_Cement"), 15 } },
		TEXT("Recipe_PipeStorageTank"));
	// Move Brass Pressure Valve down into Tier 3 by removing Rubber & Steel costs
	ApplyBuildingCost(kRecipeValvePath,
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 }, { kDescRotorPath, TEXT("Desc_Rotor"), 2 } },
		TEXT("Recipe_Valve"));

	// Relocate Valve unlock from Tier 5 Oil Processing into Tier 3 Steam Power & Brass Pipes,
	// and swap Coal-Powered Generator out for Steam Boiler + Brass Steam Turbine + Masonry Windmill.
	RemoveRecipeUnlockFromSchematic(kSchematic5_1Path, kRecipeValvePath, TEXT("Schematic_5-1_RemoveValve"));
	RemoveRecipeUnlockFromSchematic(
		kSchematic3_1Path,
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorCoal.Recipe_GeneratorCoal_C"),
		TEXT("Schematic_3-1_RemoveCoalGen"));

	const TSubclassOf<UFGRecipe> ValveRecipeClass = LoadRecipeClass(kRecipeValvePath, TEXT("Recipe_Valve"));
	const TSubclassOf<UFGRecipe> kSchematic3_1Unlocks[] = {
		URecipe_FF_SteamBoiler::StaticClass(),
		URecipe_FF_SteamTurbine::StaticClass(),
		URecipe_FF_MasonryWindmill::StaticClass(),
		URecipe_FF_Steam_Coal::StaticClass(),
		URecipe_FF_Steam_Kindling::StaticClass(),
		URecipe_FF_Steam_Logs::StaticClass(),
		ValveRecipeClass,
	};
	for (const TSubclassOf<UFGRecipe>& UnlockCls : kSchematic3_1Unlocks)
	{
		AppendRecipeUnlockToSchematic(kSchematic3_1Path, UnlockRecipeBPClass, UnlockCls, TEXT("Schematic_3-1_Unlock"));
	}

	// Wire Boiler Plate into Tier 3 Steam-Driven Timber Saw crafting & Warden's Armory milestone
	ApplyBuildingCost(kRecipeChainsawPath,
		{ { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), 10 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 15 }, { kDescRotorPath, TEXT("Desc_Rotor"), 8 }, { kDescCablePath, TEXT("Desc_Cable"), 20 } },
		TEXT("Recipe_Chainsaw"));

	ApplyMilestone(kSchematic3_1Path,
		TEXT("Steam Power & Brass Pipes"),
		TEXT("Unlocks the Firetube Steam Boiler, 150 MW Brass Steam Turbine, tall Masonry Windmill, Waterwheel Pump, Tarnished Copper Pipes, Stone Cisterns, and Brass Pressure Valves."),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 80 }, { kDescRotorPath, TEXT("Desc_Rotor"), 40 }, { kDescCablePath, TEXT("Desc_Cable"), 250 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 120 } },
		240.0f, TEXT("Schematic_3-1"));

	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-3.Schematic_3-3_C"),
		TEXT("Steam Coaches & Coach Depots"),
		TEXT("Unlocks motorized steam-traction Steam Coaches and timber-and-brick Coach Depots for long-range bulk haulage."),
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 25 }, { kDescRotorPath, TEXT("Desc_Rotor"), 80 }, { kDescCablePath, TEXT("Desc_Cable"), 160 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 300 } },
		240.0f, TEXT("Schematic_3-3"));

	AppendRecipeUnlockToSchematic(kSchematic3_4Path, UnlockRecipeBPClass, URecipe_FF_BrassIngot::StaticClass(), TEXT("Schematic_3-4_BrassIngot"));
	AppendRecipeUnlockToSchematic(kSchematic3_4Path, UnlockRecipeBPClass, URecipe_FF_BoilerPlate::StaticClass(), TEXT("Schematic_3-4_BoilerPlate"));
	ApplyMilestone(kSchematic3_4Path,
		TEXT("Brass & Crucible Steel Forging"),
		TEXT("Unlocks the Brass Foundry along with Brass Ingots, Boiler Plates, Brass Tubing, Crucible Steel, Steel Girders, and Spire Framing Trusses."),
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 50 }, { kDescRotorPath, TEXT("Desc_Rotor"), 120 }, { kDescCementPath, TEXT("Desc_Cement"), 400 }, { kDescWirePath, TEXT("Desc_Wire"), 600 } },
		300.0f, TEXT("Schematic_3-4"));

	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-2.Schematic_4-2_C"),
		TEXT("Warden's Armory & Packwork"),
		TEXT("Forges heavy warden weaponry and expands toolbelt and satchel capacity for frontier expeditions."),
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 80 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 500 }, { kDescWirePath, TEXT("Desc_Wire"), 1000 } },
		240.0f, TEXT("Schematic_4-2"));

	// 12. Tier 4 ("High Clockwork & Conjured Timber") Relocations, Re-recipes, Milestones & MAM
	static const TCHAR* kSchematic4_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-1.Schematic_4-1_C");
	static const TCHAR* kSchematic4_3Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-3.Schematic_4-3_C");
	static const TCHAR* kSchematic4_4Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-4.Schematic_4-4_C");
	static const TCHAR* kSchematic4_5Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-5.Schematic_4-5_C");
	static const TCHAR* kSchematic5_2Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-2.Schematic_5-2_C");
	static const TCHAR* kSchematic5_3Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-3.Schematic_5-3_C");
	static const TCHAR* kRecipeManufacturerPath = TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ManufacturerMk1.Recipe_ManufacturerMk1_C");
	static const TCHAR* kRecipeCircuitBoardPath = TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_CircuitBoard.Recipe_CircuitBoard_C");
	static const TCHAR* kRecipePowerPoleMk3Path = TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PowerPoleMk3.Recipe_PowerPoleMk3_C");
	static const TCHAR* kResearchCaterium0Path = TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_0.Research_Caterium_0_C");
	static const TCHAR* kResearchCaterium1Path = TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_1.Research_Caterium_1_C");
	static const TCHAR* kResearchCaterium2Path = TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_2.Research_Caterium_2_C");
	static const TCHAR* kResearchCaterium6_2Path = TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_6_2.Research_Caterium_6_2_C");
	static const TCHAR* kResearchSulfur0Path = TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_0.Research_Sulfur_0_C");
	static const TCHAR* kResearchSulfur1Path = TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_1.Research_Sulfur_1_C");
	static const TCHAR* kResearchSulfur2Path = TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_2.Research_Sulfur_2_C");

	// Pull Clockwork Grand Assembler & Clockwork Cogitator forward into Tier 4 Schematic_4-1 alongside Conjured Timber
	RemoveRecipeUnlockFromSchematic(kSchematic5_2Path, kRecipeManufacturerPath, TEXT("Schematic_5-2_RemoveManufacturer"));
	RemoveRecipeUnlockFromSchematic(kSchematic5_1Path, kRecipeCircuitBoardPath, TEXT("Schematic_5-1_RemoveCircuitBoard"));

	const TSubclassOf<UFGRecipe> ManufacturerRecipeClass = LoadRecipeClass(kRecipeManufacturerPath, TEXT("Recipe_ManufacturerMk1"));
	const TSubclassOf<UFGRecipe> CircuitBoardRecipeClass = LoadRecipeClass(kRecipeCircuitBoardPath, TEXT("Recipe_CircuitBoard"));
	const TSubclassOf<UFGRecipe> kSchematic4_1AddedUnlocks[] = {
		URecipe_FF_ConjuredTimber::StaticClass(),
		ManufacturerRecipeClass,
		CircuitBoardRecipeClass,
	};
	for (const TSubclassOf<UFGRecipe>& UnlockCls : kSchematic4_1AddedUnlocks)
	{
		AppendRecipeUnlockToSchematic(kSchematic4_1Path, UnlockRecipeBPClass, UnlockCls, TEXT("Schematic_4-1_Unlock"));
	}

	// Re-recipe Clockwork Cogitator (Desc_CircuitBoard) to Sun-Gold Wire + Boiler Plates (eliminating Tier 5 Plastic)
	ApplyPartRecipe(
		kRecipeCircuitBoardPath,
		{ { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), FantisFactoryCore::kClockworkCogitatorWireInput },
		  { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), FantisFactoryCore::kClockworkCogitatorBoilerPlateInput } },
		{ { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), FantisFactoryCore::kClockworkCogitatorOutput } },
		FantisFactoryCore::kClockworkCogitatorCycleSeconds,
		TEXT("Recipe_ClockworkCogitator"));

	// Re-price Clockwork Grand Assembler & Brass Lightning Pylon Mk.3 to remove Tier 5 Plastic/Rubber/HighSpeedConnector dependencies
	ApplyBuildingCost(kRecipeManufacturerPath,
		{ { kDescMotorPath, TEXT("Desc_Motor"), 10 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 20 }, { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 50 } },
		TEXT("Recipe_ManufacturerMk1"));
	ApplyBuildingCost(kRecipePowerPoleMk3Path,
		{ { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), 2 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 2 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 10 } },
		TEXT("Recipe_PowerPoleMk3"));

	ApplyMilestone(kSchematic4_1Path,
		TEXT("High Clockwork & Grand Assembly"),
		TEXT("Unlocks the four-input Clockwork Grand Assembler, Conjured Timber automation, Clockwork Cogitators, Deep-Core Drills, Mortared Steel Beams, Mainspring Drums, Clockwork Escapements, and Astral Astrolabes."),
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 100 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 100 }, { kDescRotorPath, TEXT("Desc_Rotor"), 200 }, { kDescCementPath, TEXT("Desc_Cement"), 500 } },
		240.0f, TEXT("Schematic_4-1"));
	ApplyMilestone(kSchematic4_3Path,
		TEXT("Aether Grid & High-Tension Towers"),
		TEXT("Unlocks Aether Capacitor power banks, High-Tension Power Towers, and cantilevered Watch-Platforms for kingdom-wide conduits."),
		{ { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 50 }, { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 100 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 200 }, { kDescWirePath, TEXT("Desc_Wire"), 2000 } },
		240.0f, TEXT("Schematic_4-3"));
	ApplyMilestone(kSchematic4_4Path,
		TEXT("Aether-Vane Pneumatic Tubes"),
		TEXT("Unlocks crystal-and-brass Aether-Vane Pneumatic Tubes, Intake Bells, Yoke Supports, Stackable Gantries, 3-Way Junctions, and Branch Manifolds."),
		{ { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 50 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 300 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 500 } },
		240.0f, TEXT("Schematic_4-4"));
	ApplyMilestone(kSchematic4_5Path,
		TEXT("Guild Drafting Pavilion"),
		TEXT("Unlocks the Guild Drafting Pavilion and basalt Drafting Lectern for recording and replicating modular workshop blueprints."),
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 100 }, { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 200 }, { kDescCablePath, TEXT("Desc_Cable"), 500 }, { kDescCementPath, TEXT("Desc_Cement"), 1000 } },
		300.0f, TEXT("Schematic_4-5"));
	ApplyMilestone(kSchematic5_3Path,
		TEXT("Clockwork Logistics Mk.3"),
		TEXT("Unlocks 270 items/min Mk.3 Clockwork Track Belts, Mk.3 Clockwork Chain Lifts, Grand Storage Vaults, and Stackable Copper Pipe Gantries."),
		{ { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 200 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 200 }, { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 400 } },
		240.0f, TEXT("Schematic_5-3"));

	// Tier 4 MAM Research Nodes (Scholar's Study)
	ApplyMilestone(kResearchCaterium0Path,
		TEXT("Sun-Gold Prospection"),
		TEXT("Registers luminous Sun-Gold Ore seams with your Scholar's Study and arcane surveying compass."),
		{}, -1.0f, TEXT("Research_Caterium_0"));
	ApplyMilestone(kResearchCaterium1Path,
		TEXT("Sun-Gold Refining"),
		TEXT("Refines raw Sun-Gold Ore inside Blast Bloomeries into radiant Sun-Gold Ingots."),
		{}, -1.0f, TEXT("Research_Caterium_1"));
	ApplyMilestone(kResearchCaterium2Path,
		TEXT("Sun-Gold Wire Drawing"),
		TEXT("Draws conductive Sun-Gold Wire essential for Clockwork Cogitators and Conjured Timber alchemy."),
		{}, -1.0f, TEXT("Research_Caterium_2"));
	ApplyMilestone(kResearchCaterium6_2Path,
		TEXT("Brass Lightning Pylons Mk.3"),
		TEXT("Unlocks tall Tesla-crowned Brass Lightning Pylons Mk.3 capable of linking up to ten arcane conduit spans."),
		{ { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), 25 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 200 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 200 } },
		-1.0f, TEXT("Research_Caterium_6_2"));
	ApplyMilestone(kResearchSulfur0Path,
		TEXT("Brimstone Prospection"),
		TEXT("Registers crystalline Brimstone Ore veins on your prospecting compass."),
		{}, -1.0f, TEXT("Research_Sulfur_0"));
	ApplyMilestone(kResearchSulfur1Path,
		TEXT("Blasting Powder"),
		TEXT("Compounds volatile Brimstone Ore with Anthracite Coal to produce Blasting Powder."),
		{}, -1.0f, TEXT("Research_Sulfur_1"));
	ApplyMilestone(kResearchSulfur2Path,
		TEXT("Pyrotechnic Ordnance"),
		TEXT("Adapts Blasting Powder charges for guild siege demolition and alchemical boosters."),
		{}, -1.0f, TEXT("Research_Sulfur_2"));

	// Frosttide (Midwinter Solstice) MAM Research Tree & Nodes
	if (UClass* XmasTreeClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_XMas.BPD_ResearchTree_XMas_C"),
		UFGResearchTree::StaticClass(),
		TEXT("BPD_ResearchTree_XMas")))
	{
		if (UFGResearchTree* TreeCDO = Cast<UFGResearchTree>(XmasTreeClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(TreeCDO);
			auto SetTreeTextProp = [&](const TCHAR* PropName, const TCHAR* TextValue)
			{
				if (FTextProperty* Prop = FindFProperty<FTextProperty>(UFGResearchTree::StaticClass(), PropName))
				{
					Prop->SetPropertyValue_InContainer(TreeCDO, FText::FromString(TextValue));
				}
			};
			SetTreeTextProp(TEXT("mPreUnlockDisplayName"), TEXT("Frosttide (Midwinter Solstice)"));
			SetTreeTextProp(TEXT("mDisplayName"), TEXT("Frosttide (Midwinter Solstice)"));
			SetTreeTextProp(
				TEXT("mPreUnlockDescription"),
				TEXT("Gather a Frosttide Gift or open Day 1 on the Solstice Advent Calendar mounted on The Keep's front porch wall to begin Midwinter Solstice studies."));
			SetTreeTextProp(
				TEXT("mPostUnlockDescription"),
				TEXT("Midwinter Solstice studies in the Scholar's Study. Open Days 1, 4, 8, and 14 on the Solstice Advent Calendar on The Keep's front porch wall to claim the Solstice Scrolls required to unlock each tier."));
		}
	}

	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_1.Research_XMas_1_C"),
		TEXT("Great Solstice Evergreen: Foundation"),
		TEXT("Claim the First Day Solstice Scroll from Panel 1 of the Solstice Advent Calendar on The Keep's front porch wall to begin Frosttide studies and shape Evergreen Boughs in the Timber Sawmill."),
		{}, -1.0f, TEXT("Research_XMas_1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_1-1.Research_XMas_1-1_C"),
		TEXT("Peppermint Cudgel"),
		TEXT("Unlocks Sugar-Spun Cane refining in the Timber Sawmill and the Peppermint Cudgel craft at the Artisan's Anvil."),
		{}, -1.0f, TEXT("Research_XMas_1-1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_1-2.Research_XMas_1-2_C"),
		TEXT("Peppermint Garlands"),
		TEXT("Unlocks Frosttide Ribbon weaving in the Timber Sawmill and oversized Peppermint Garlands."),
		{}, -1.0f, TEXT("Research_XMas_1-2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_2.Research_XMas_2_C"),
		TEXT("Great Solstice Evergreen: First Adornment"),
		TEXT("Adorns the Great Solstice Evergreen and unlocks Crimson and Cobalt Frosttide Bauble firing inside your Stone Bloomery."),
		{}, -1.0f, TEXT("Research_XMas_2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_2-1.Research_XMas_2-1_C"),
		TEXT("A Frosty Companion"),
		TEXT("Unlocks Conjured Snow refining in the Timber Sawmill and Frosttide Snowman sculpting."),
		{}, -1.0f, TEXT("Research_XMas_2-1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_2-2.Research_XMas_2-2_C"),
		TEXT("Frosttide Gift-Sapling"),
		TEXT("Unlocks enchanted Frosttide Gift-Saplings that harvest Frosttide Gifts directly onto your roller belts."),
		{}, -1.0f, TEXT("Research_XMas_2-2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_3.Research_XMas_3_C"),
		TEXT("Great Solstice Evergreen: Second Adornment"),
		TEXT("Elevates the Great Solstice Evergreen and unlocks Copper and Bog Iron Frosttide Baubles cast inside the Brass Foundry."),
		{}, -1.0f, TEXT("Research_XMas_3"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_3-1.Research_XMas_3-1_C"),
		TEXT("Solstice Lantern-Strings"),
		TEXT("Unlocks Frosttide Bauble Clusters in the Cobble Gear-Mason and festive Solstice Lantern-Strings for your power grid."),
		{}, -1.0f, TEXT("Research_XMas_3-1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_3-2.Research_XMas_3-2_C"),
		TEXT("Flurry Bombard & Snow Dispenser"),
		TEXT("Unlocks Frosttide Snow Dispensers and celebratory Flurry Bombards."),
		{}, -1.0f, TEXT("Research_XMas_3-2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_4.Research_XMas_4_C"),
		TEXT("Great Solstice Evergreen: Third Adornment"),
		TEXT("Expands the Great Solstice Evergreen and unlocks Frosttide Wreath assembly inside your Cobble Gear-Mason."),
		{}, -1.0f, TEXT("Research_XMas_4"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_4-1.Research_XMas_4-1_C"),
		TEXT("Frosttide Wreaths & Wonder-Star"),
		TEXT("Unlocks Solstice Wonder-Stars in the Cobble Gear-Mason along with wall-mounted Frosttide Wreath Garlands."),
		{}, -1.0f, TEXT("Research_XMas_4-1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_4-2.Research_XMas_4-2_C"),
		TEXT("Packed Snowballs!"),
		TEXT("Unlocks Packed Snowball pressing in the Timber Sawmill for brisk winter skirmishes."),
		{}, -1.0f, TEXT("Research_XMas_4-2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_5.Research_XMas_5_C"),
		TEXT("Great Solstice Evergreen: Final Adornment"),
		TEXT("Crowns the Great Solstice Evergreen in full glory and unlocks seasonal Wonder-Star glamour trims."),
		{}, -1.0f, TEXT("Research_XMas_5"));

	// Ensure all seasonal Frosttide recipes derive display names from the updated descriptors above
	// without altering any vanilla ingredients, products, or production machines.
	static const TCHAR* kFrosttideRecipePaths[] = {
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasDataCartridge1.Recipe_XmasDataCartridge1_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasDataCartridge2.Recipe_XmasDataCartridge2_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasDataCartridge3.Recipe_XmasDataCartridge3_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasDataCartridge4.Recipe_XmasDataCartridge4_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBranch.Recipe_XmasBranch_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_CandyCane.Recipe_CandyCane_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBow.Recipe_XmasBow_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBall1.Recipe_XmasBall1_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBall2.Recipe_XmasBall2_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBall3.Recipe_XmasBall3_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBall4.Recipe_XmasBall4_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasBallCluster.Recipe_XmasBallCluster_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasWreath.Recipe_XmasWreath_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_XmasStar.Recipe_XmasStar_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Parts/Recipe_Snow.Recipe_Snow_C"),
		TEXT("/Game/FactoryGame/Recipes/Holiday/Recipe_Snowball.Recipe_Snowball_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_CandyCaneBasher.Recipe_CandyCaneBasher_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Recipe_Fireworks_01.Recipe_Fireworks_01_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Recipe_Fireworks_02.Recipe_Fireworks_02_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Fireworks/Recipe_Fireworks_03.Recipe_Fireworks_03_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/TreeDecor/Recipe_XMassTree.Recipe_XMassTree_C"),
		TEXT("/Game/FactoryGame/Recipes/Holiday/Recipe_TreeGiftProducer.Recipe_TreeGiftProducer_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/CandyCaneDecor/Recipe_CandyCaneDecor.Recipe_CandyCaneDecor_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/WreathDecor/Recipe_WreathDecor.Recipe_WreathDecor_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowmanDecor/Recipe_Snowman.Recipe_Snowman_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/PowerLineLights/Recipe_xmassLights.Recipe_xmassLights_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowDispenser/Recipe_SnowDispenser.Recipe_SnowDispenser_C"),
		TEXT("/Game/FactoryGame/Events/Christmas/Buildings/SnowCannon/Recipe_SnowCannon.Recipe_SnowCannon_C"),
	};
	for (const TCHAR* RecipePath : kFrosttideRecipePaths)
	{
		if (TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RecipePath, TEXT("FrosttideRecipe")))
		{
			if (UFGRecipe* RecipeCDO = Cast<UFGRecipe>(RecipeClass->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(RecipeCDO);
				if (RecipeCDO->mProduct.Num() > 0)
				{
					RecipeCDO->mDisplayNameOverride = false;
				}
			}
		}
	}

	struct FMilestoneIconSpec
	{
		const TCHAR* Path;
		const TCHAR* BigIcon;
		const TCHAR* SmallIcon;
		const TCHAR* Label;
	};
	static const FMilestoneIconSpec kMilestoneIcons[] = {
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1.Schematic_Tutorial1_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
		  TEXT("Icon_Tutorial1") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1_5.Schematic_Tutorial1_5_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256"),
		  TEXT("Icon_Tutorial1_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial2.Schematic_Tutorial2_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_512.T_Icon_TimberSawmill_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_256.T_Icon_TimberSawmill_256"),
		  TEXT("Icon_Tutorial2") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial3.Schematic_Tutorial3_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_256.T_Icon_WoodRollerBelt_Mk1_256"),
		  TEXT("Icon_Tutorial3") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial4.Schematic_Tutorial4_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_512.T_Icon_TimberAuger_Mk1_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_256.T_Icon_TimberAuger_Mk1_256"),
		  TEXT("Icon_Tutorial4") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial5.Schematic_Tutorial5_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_512.T_Icon_HearthBurner_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_256.T_Icon_HearthBurner_256"),
		  TEXT("Icon_Tutorial5") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-1.Schematic_1-1_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"),
		  TEXT("Icon_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-2.Schematic_1-2_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_512.T_Icon_TimberSplitter_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_256.T_Icon_TimberSplitter_256"),
		  TEXT("Icon_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-3.Schematic_1-3_C"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_512.T_Icon_ScholarsStudy_512"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_256.T_Icon_ScholarsStudy_256"),
		  TEXT("Icon_1_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-1.Schematic_2-1_C"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_512.T_Icon_CobbleGearMason_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_256.T_Icon_CobbleGearMason_256"),
		  TEXT("Icon_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-3.Schematic_2-3_C"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_512.T_Icon_CatapultJumpPad_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_256.T_Icon_CatapultJumpPad_256"),
		  TEXT("Icon_2_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-5.Schematic_2-5_C"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_512.T_Icon_GuildTributeKiln_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_256.T_Icon_GuildTributeKiln_256"),
		  TEXT("Icon_2_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-2.Schematic_3-2_C"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_512.T_Icon_IronRollerBelt_Mk2_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_256.T_Icon_IronRollerBelt_Mk2_256"),
		  TEXT("Icon_3_2") },
		{ kSchematic3_1Path,
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamTurbine_512.T_Icon_SteamTurbine_512"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamTurbine_256.T_Icon_SteamTurbine_256"),
		  TEXT("Icon_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-3.Schematic_3-3_C"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
		  TEXT("Icon_3_3") },
		{ kSchematic3_4Path,
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassFoundry_512.T_Icon_BrassFoundry_512"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassFoundry_256.T_Icon_BrassFoundry_256"),
		  TEXT("Icon_3_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-2.Schematic_4-2_C"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_RivetedIronPlate_512.T_Icon_RivetedIronPlate_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_RivetedIronPlate_256.T_Icon_RivetedIronPlate_256"),
		  TEXT("Icon_4_2") },
		{ kSchematic4_1Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkGrandAssembler_512.T_Icon_ClockworkGrandAssembler_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkGrandAssembler_256.T_Icon_ClockworkGrandAssembler_256"),
		  TEXT("Icon_4_1") },
		{ kSchematic4_3Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_AetherCapacitor_512.T_Icon_AetherCapacitor_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_AetherCapacitor_256.T_Icon_AetherCapacitor_256"),
		  TEXT("Icon_4_3") },
		{ kSchematic4_4Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTube_512.T_Icon_PneumaticTube_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTube_256.T_Icon_PneumaticTube_256"),
		  TEXT("Icon_4_4") },
		{ kSchematic4_5Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_DraftingPavilion_512.T_Icon_DraftingPavilion_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_DraftingPavilion_256.T_Icon_DraftingPavilion_256"),
		  TEXT("Icon_4_5") },
		{ kSchematic5_3Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_512.T_Icon_ClockworkTrackBelt_Mk3_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_256.T_Icon_ClockworkTrackBelt_Mk3_256"),
		  TEXT("Icon_5_3") },
		{ kResearchCaterium0Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldOre_512.T_Icon_SunGoldOre_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldOre_256.T_Icon_SunGoldOre_256"),
		  TEXT("Icon_Research_Caterium_0") },
		{ kResearchCaterium1Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldIngot_512.T_Icon_SunGoldIngot_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldIngot_256.T_Icon_SunGoldIngot_256"),
		  TEXT("Icon_Research_Caterium_1") },
		{ kResearchCaterium2Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldWire_512.T_Icon_SunGoldWire_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_SunGoldWire_256.T_Icon_SunGoldWire_256"),
		  TEXT("Icon_Research_Caterium_2") },
		{ kResearchCaterium6_2Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_512.T_Icon_BrassLightningPylon_Mk3_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_256.T_Icon_BrassLightningPylon_Mk3_256"),
		  TEXT("Icon_Research_Caterium_6_2") },
		{ kResearchSulfur0Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrimstoneOre_512.T_Icon_BrimstoneOre_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrimstoneOre_256.T_Icon_BrimstoneOre_256"),
		  TEXT("Icon_Research_Sulfur_0") },
		{ kResearchSulfur1Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("Icon_Research_Sulfur_1") },
		{ kResearchSulfur2Path,
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("/FantisFactory/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("Icon_Research_Sulfur_2") },
	};
	for (const FMilestoneIconSpec& ISpec : kMilestoneIcons)
	{
		ApplyMilestoneIcon(ISpec.Path, ISpec.BigIcon, ISpec.SmallIcon, ISpec.Label);
	}

	ApplyAwesomeShopOverrides();

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Configured Tier 0-4 items, Grand Assembler, Cogitator, Conjured Timber, Pneumatic Tubes, Milestones, MAM, and AWESOME Shop (AxeStackSize=%d, PlanksStackSize=%d)."),
		UFGItemDescriptor::GetStackSize(UDesc_FF_WoodcuttersAxe::StaticClass()),
		UFGItemDescriptor::GetStackSize(UDesc_FF_TimberPlanks::StaticClass()));
}

void FFantisProgressionPatcher::ApplyCategoryOverride(
	const TCHAR* CategoryPath,
	const TCHAR* DisplayName,
	const TCHAR* IconPath,
	const TCHAR* Label)
{
	UClass* CatClass = LoadGenericClass(CategoryPath, UFGCategory::StaticClass(), Label);
	if (!CatClass)
	{
		return;
	}
	UFGCategory* CatCDO = Cast<UFGCategory>(CatClass->GetDefaultObject());
	if (!IsValid(CatCDO))
	{
		return;
	}
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		CatCDO->mDisplayName = FText::FromString(DisplayName);
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && IconPath && IconPath[0] != TEXT('\0'))
	{
		if (UTexture2D* IconTex = LoadAndKeepAsset<UTexture2D>(IconPath, Label))
		{
			CatCDO->mCategoryIcon.SetResourceObject(IconTex);
			CatCDO->mCategoryIcon.DrawAs = ESlateBrushDrawType::Image;
			CatCDO->mCategoryIcon.SetImageSize(FVector2f(256.0f, 256.0f));
		}
	}
#else
	(void)IconPath;
#endif
}

bool FFantisProgressionPatcher::SyncShopSchematicFromUnlock(UFGSchematic* SchematicCDO, const bool bSyncDisplayName)
{
	if (!IsValid(SchematicCDO))
	{
		return false;
	}

	TSubclassOf<UFGItemDescriptor> TargetItemClass;
	for (const TObjectPtr<UFGUnlock>& Unlock : SchematicCDO->mUnlocks)
	{
		if (const UFGUnlockGiveItem* GiveItem = Cast<UFGUnlockGiveItem>(Unlock.Get()))
		{
			const TArray<FItemAmount> Items = GiveItem->GetItemsToGive();
			if (Items.Num() == 1 && Items[0].ItemClass)
			{
				TargetItemClass = Items[0].ItemClass;
				break;
			}
		}
		else if (const UFGUnlockRecipe* UnlockRec = Cast<UFGUnlockRecipe>(Unlock.Get()))
		{
			const TArray<TSubclassOf<UFGRecipe>> Recipes = UnlockRec->GetRecipesToUnlock();
			if (Recipes.Num() == 1 && Recipes[0])
			{
				const TArray<FItemAmount> Products = UFGRecipe::GetProducts(Recipes[0]);
				if (Products.Num() >= 1 && Products[0].ItemClass)
				{
					TargetItemClass = Products[0].ItemClass;
					break;
				}
			}
		}
	}

	if (!TargetItemClass)
	{
		return false;
	}

	bool bSynced = false;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		UTexture2D* BigTex = UFGItemDescriptor::GetBigIcon(TargetItemClass);
		UTexture2D* SmallTex = UFGItemDescriptor::GetSmallIcon(TargetItemClass);
		const bool bHasFantisBig = IsValid(BigTex) && BigTex->GetPathName().StartsWith(TEXT("/FantisFactory/"));
		const bool bHasFantisSmall = IsValid(SmallTex) && SmallTex->GetPathName().StartsWith(TEXT("/FantisFactory/"));
		if (!bHasFantisBig && !bHasFantisSmall)
		{
			return false;
		}

		UTexture2D* PrimaryTex = bHasFantisBig ? BigTex : SmallTex;
		UTexture2D* ThumbTex = bHasFantisSmall ? SmallTex : PrimaryTex;
		FFantisFactoryModule::KeepAssetAlive(PrimaryTex);
		FFantisFactoryModule::KeepAssetAlive(ThumbTex);

		SchematicCDO->mSchematicIcon.SetResourceObject(PrimaryTex);
		SchematicCDO->mSchematicIcon.DrawAs = ESlateBrushDrawType::Image;
		SchematicCDO->mSchematicIcon.SetImageSize(FVector2f(256.0f, 256.0f));
		SchematicCDO->mSmallSchematicIcon = ThumbTex;
		bSynced = true;
	}
#endif

	if (bSyncDisplayName)
	{
		const FText ItemName = UFGItemDescriptor::GetItemName(TargetItemClass);
		if (!ItemName.IsEmpty())
		{
			SchematicCDO->mDisplayName = ItemName;
			bSynced = true;
		}
		const FText ItemDesc = UFGItemDescriptor::GetItemDescription(TargetItemClass);
		if (!ItemDesc.IsEmpty())
		{
			SchematicCDO->mDescription = ItemDesc;
		}
	}

	return bSynced;
}

#if !UE_SERVER
void FFantisProgressionPatcher::PatchAwesomeShopWidgetChrome()
{
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	UTexture2D* GuildWritTex = LoadAndKeepAsset<UTexture2D>(
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildWrit_256.T_Icon_GuildWrit_256"),
		TEXT("ShopChrome_GuildWrit"));
	UTexture2D* GuildBannerTex = LoadAndKeepAsset<UTexture2D>(
		TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_GuildCrestBanner.T_Icon_Shop_GuildCrestBanner"),
		TEXT("ShopChrome_GuildBanner"));
	if (!GuildWritTex && !GuildBannerTex)
	{
		return;
	}

	static const TCHAR* kShopWidgetPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop.BPW_ResourceSinkShop_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop_Item.BPW_ResourceSinkShop_Item_C"),
		TEXT("/Game/FactoryGame/BPW_ResourceSinkShop_ProductPage.BPW_ResourceSinkShop_ProductPage_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop_CartItem.BPW_ResourceSinkShop_CartItem_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSink_CartList_Container.BPW_ResourceSink_CartList_Container_C"),
	};

	int32 SwappedCouponImages = 0;
	int32 SwappedLogoImages = 0;
	for (const TCHAR* WidgetPath : kShopWidgetPaths)
	{
		UClass* WidgetCls = LoadAndKeepClass(WidgetPath, TEXT("ShopWidgetBP"));
		UWidgetBlueprintGeneratedClass* WBPGC = Cast<UWidgetBlueprintGeneratedClass>(WidgetCls);
		UWidgetTree* Tree = IsValid(WBPGC) ? WBPGC->GetWidgetTreeArchetype() : nullptr;
		if (!IsValid(Tree))
		{
			continue;
		}

		Tree->ForEachWidget([&](UWidget* Widget)
		{
			UImage* Img = Cast<UImage>(Widget);
			if (!IsValid(Img))
			{
				return;
			}
			const UObject* ResObj = Img->GetBrush().GetResourceObject();
			const FString ResName = ResObj ? ResObj->GetName() : FString();
			const FString WidgetName = Img->GetName();

			if (GuildWritTex && ResName.Contains(TEXT("IconDesc_Ficsit_Coupon")))
			{
				Img->SetBrushResourceObject(GuildWritTex);
				++SwappedCouponImages;
			}
			else if (GuildBannerTex && (ResName.Contains(TEXT("FicsItLogo")) || WidgetName.Contains(TEXT("FicsitAwesomeShopLogo"))))
			{
				Img->SetBrushResourceObject(GuildBannerTex);
				++SwappedLogoImages;
			}
		});
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Patched AWESOME Shop UI chrome (CouponImages=%d, BannerImages=%d)."),
		SwappedCouponImages,
		SwappedLogoImages);
}
#endif

void FFantisProgressionPatcher::ApplyAwesomeShopOverrides()
{
	// 1. All 9 top-level category tabs + Attachment alias + Tier 0-3 visible subcategories
	struct FShopCategorySpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* IconPath;
		const TCHAR* Label;
	};
	static const FShopCategorySpec kCategorySpecs[] = {
		// Top-level tabs & root categories
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		  TEXT("Architecture"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Architecture_512.T_Icon_Shop_Cat_Architecture_512"),
		  TEXT("SC_RSS_Architecture") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Customizer.SC_RSS_Customizer_C"),
		  TEXT("Guild Finishes"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Customizer_512.T_Icon_Shop_Cat_Customizer_512"),
		  TEXT("SC_RSS_Customizer") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Foundations.SC_RSS_Foundations_C"),
		  TEXT("Foundations"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("SC_RSS_Foundations") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Walls.SC_RSS_Walls_C"),
		  TEXT("Walls"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("SC_RSS_Walls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Management.SC_RSS_Management_C"),
		  TEXT("Logistics Mounts"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Management_512.T_Icon_Shop_Cat_Management_512"),
		  TEXT("SC_RSS_Management") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Attachments.SC_RSS_Attachments_C"),
		  TEXT("Logistics Mounts"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Management_512.T_Icon_Shop_Cat_Management_512"),
		  TEXT("SC_RSS_Attachments") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Organization.SC_RSS_Organization_C"),
		  TEXT("Organization"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512"),
		  TEXT("SC_RSS_Organization") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment.SC_RSS_Equipment_C"),
		  TEXT("Guild Gear"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Equipment_512.T_Icon_Shop_Cat_Equipment_512"),
		  TEXT("SC_RSS_Equipment") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment2.SC_RSS_Equipment2_C"),
		  TEXT("Artisan Gear"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Equipment_512.T_Icon_Shop_Cat_Equipment_512"),
		  TEXT("SC_RSS_Equipment2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Parts.SC_RSS_Parts_C"),
		  TEXT("Guild Wares"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("SC_RSS_Parts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Statues.SC_RSS_Statues_C"),
		  TEXT("Guild Curios"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Curios_512.T_Icon_Shop_Cat_Curios_512"),
		  TEXT("SC_RSS_Statues") },

		// Subcategories
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_StandardParts.SC_RSS_StandardParts_C"),
		  TEXT("Standard Wares"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_IronFittings_512.T_Icon_IronFittings_512"),
		  TEXT("SC_RSS_StandardParts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Electronics.SC_RSS_Electronics_C"),
		  TEXT("Conduits & Wire"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CopperWire_512.T_Icon_CopperWire_512"),
		  TEXT("SC_RSS_Electronics") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Biomass.SC_RSS_Biomass_C"),
		  TEXT("Timber & Fuel"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_MulchedBiomass_512.T_Icon_MulchedBiomass_512"),
		  TEXT("SC_RSS_Biomass") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Minerals.SC_RSS_Minerals_C"),
		  TEXT("Stone & Minerals"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_CutStone_512.T_Icon_CutStone_512"),
		  TEXT("SC_RSS_Minerals") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_IndustrialParts.SC_RSS_IndustrialParts_C"),
		  TEXT("Forged Mechanisms"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("SC_RSS_IndustrialParts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Pioneering.SC_RSS_Pioneering_C"),
		  TEXT("Guild Honors"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildWrit_512.T_Icon_GuildWrit_512"),
		  TEXT("SC_RSS_Pioneering") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Massage-2ABb.SC_RSS_Massage-2ABb_C"),
		  TEXT("Frontier Relics"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Curios_512.T_Icon_Shop_Cat_Curios_512"),
		  TEXT("SC_RSS_Massage-2ABb") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Vehicles.SC_RSS_Vehicles_C"),
		  TEXT("Coaches & Carts"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_SteamCoach_512.T_Icon_SteamCoach_512"),
		  TEXT("SC_RSS_Vehicles") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Pipelines.SC_RSS_Pipelines_C"),
		  TEXT("Pipework & Conduits"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"),
		  TEXT("SC_RSS_Pipelines") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Conveyors.SC_RSS_Conveyors_C"),
		  TEXT("Roller Belt Mounts"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
		  TEXT("SC_RSS_Conveyors") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Power.SC_RSS_Power_C"),
		  TEXT("Lanterns & Wall Mounts"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_512.T_Icon_TimberPowerPost_Mk1_512"),
		  TEXT("SC_RSS_Power") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_FoundationMaterials.SC_RSS_FoundationMaterials_C"),
		  TEXT("Foundation Finishes"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("SC_RSS_FoundationMaterials") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_WallMaterials.SC_RSS_WallMaterials_C"),
		  TEXT("Wall Finishes"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("SC_RSS_WallMaterials") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Storage.SC_RSS_Storage_C"),
		  TEXT("Chests & Shelving"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512"),
		  TEXT("SC_RSS_Storage") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Structural.SC_RSS_Structural_C"),
		  TEXT("Beams, Pillars & Roofs"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_Cat_Architecture_512.T_Icon_Shop_Cat_Architecture_512"),
		  TEXT("SC_RSS_Structural") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Traversal.SC_RSS_Traversal_C"),
		  TEXT("Catwalks & Ladders"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodenLookoutTower_512.T_Icon_WoodenLookoutTower_512"),
		  TEXT("SC_RSS_Traversal") },
	};
	for (const FShopCategorySpec& Cat : kCategorySpecs)
	{
		ApplyCategoryOverride(Cat.Path, Cat.DisplayName, Cat.IconPath, Cat.Label);
	}

	// 2. All 16 Foundations & Walls pack schematics + unlocked Desc_* Build Menu product icons
	struct FShopPackSpec
	{
		const TCHAR* SchematicPath;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* BigIconPath;
		const TCHAR* SmallIconPath;
		const TCHAR* Label;
	};
	static const FShopPackSpec kShopPacks[] = {
		// 8 Foundations packs
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_CurvedFoundationPack.ResourceSink_CurvedFoundationPack_C"),
		  TEXT("Timber & Stone Quarter-Vaults"),
		  TEXT("Concave curved timber-and-stone foundation vaults for smooth multi-tier workshop transitions."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipe_512.T_Icon_Shop_QuarterPipe_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipe_256.T_Icon_Shop_QuarterPipe_256"),
		  TEXT("ResourceSink_CurvedFoundationPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_DiagonalRamps.ResourceSink_DiagonalRamps_C"),
		  TEXT("Timber Corner Ramps"),
		  TEXT("Diagonal inner and outer timber bastion corner ramps in 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_CornerRamp_512.T_Icon_Shop_CornerRamp_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_CornerRamp_256.T_Icon_Shop_CornerRamp_256"),
		  TEXT("ResourceSink_DiagonalRamps") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FoundationExpansionPack.ResourceSink_FoundationExpansionPack_C"),
		  TEXT("Timber Double Ramps"),
		  TEXT("Heavy double-sloped timber bridge wedges and tall 8m bastion incline blocks."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_DoubleRamp_512.T_Icon_Shop_DoubleRamp_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_DoubleRamp_256.T_Icon_Shop_DoubleRamp_256"),
		  TEXT("ResourceSink_FoundationExpansionPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FoundationStairs.ResourceSink_FoundationStairs_C"),
		  TEXT("Timber & Masonry Stairways"),
		  TEXT("Stepped oak-and-stone staircases in 1m, 2m, and 4m rises with iron-strapped stringers."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_FoundationStairs_512.T_Icon_Shop_FoundationStairs_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_FoundationStairs_256.T_Icon_Shop_FoundationStairs_256"),
		  TEXT("ResourceSink_FoundationStairs") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_HalfFoundations.ResourceSink_HalfFoundations_C"),
		  TEXT("Half-Width Timber Plinths"),
		  TEXT("Narrow 4m half-span timber foundation decks for tight catwalk alleys and pipeways."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_HalfFoundation_512.T_Icon_Shop_HalfFoundation_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_HalfFoundation_256.T_Icon_Shop_HalfFoundation_256"),
		  TEXT("ResourceSink_HalfFoundations") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_InvertedCornerRamps.ResourceSink_InvertedCornerRamps_C"),
		  TEXT("Inverted Corner Ramps"),
		  TEXT("Cantilevered underside timber corner corbels supporting level courtyard decks above."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvertedCornerRamp_512.T_Icon_Shop_InvertedCornerRamp_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvertedCornerRamp_256.T_Icon_Shop_InvertedCornerRamp_256"),
		  TEXT("ResourceSink_InvertedCornerRamps") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_InvertedRampPack.ResourceSink_InvertedRampPack_C"),
		  TEXT("Inverted Timber Ramps"),
		  TEXT("Overhanging iron-braced soffit ramps for supporting elevated stone bridges and upper bays."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvertedRamp_512.T_Icon_Shop_InvertedRamp_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvertedRamp_256.T_Icon_Shop_InvertedRamp_256"),
		  TEXT("ResourceSink_InvertedRampPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_QuarterPipeExtensions.ResourceSink_QuarterPipeExtensions_C"),
		  TEXT("Quarter-Vault Corner Returns"),
		  TEXT("Inner and outer corner vault extensions to wrap curved masonry seamlessly around castle bays."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipeExt_512.T_Icon_Shop_QuarterPipeExt_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipeExt_256.T_Icon_Shop_QuarterPipeExt_256"),
		  TEXT("ResourceSink_QuarterPipeExtensions") },

		// 8 Walls packs
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveryWalls_Normal.ResourceSink_ConveryWalls_Normal_C"),
		  TEXT("Roller-Port Walls"),
		  TEXT("Timber-and-plaster walls framed with single, double, and triple iron roller-belt ports."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_ConveyorWall_512.T_Icon_Shop_ConveyorWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_ConveyorWall_256.T_Icon_Shop_ConveyorWall_256"),
		  TEXT("ResourceSink_ConveryWalls_Normal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Diagonal_Down_Wallset.ResourceSink_Diagonal_Down_Wallset_C"),
		  TEXT("Inverted Gable Walls"),
		  TEXT("Sloped underside timber-and-plaster spandrel walls matching inverted ramp angles."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvRampWall_512.T_Icon_Shop_InvRampWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_InvRampWall_256.T_Icon_Shop_InvRampWall_256"),
		  TEXT("ResourceSink_Diagonal_Down_Wallset") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Diagonal_Up_WallSet.ResourceSink_Diagonal_Up_WallSet_C"),
		  TEXT("Gable & Ramp Walls"),
		  TEXT("Triangular pitched timber-and-plaster gable walls fitting cleanly alongside fortress ramps."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_RampWall_512.T_Icon_Shop_RampWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_RampWall_256.T_Icon_Shop_RampWall_256"),
		  TEXT("ResourceSink_Diagonal_Up_WallSet") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_DoorWalls_Normal.ResourceSink_DoorWalls_Normal_C"),
		  TEXT("Timber Doorway Walls"),
		  TEXT("Half-timbered workshop walls fitted with centered or offset oak-linteled doorways."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_DoorWall_512.T_Icon_Shop_DoorWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_DoorWall_256.T_Icon_Shop_DoorWall_256"),
		  TEXT("ResourceSink_DoorWalls_Normal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FrameWindows.ResourceSink_FrameWindows_C"),
		  TEXT("Iron-Mullioned Windows"),
		  TEXT("Slender forged-iron tracery casement walls set with broad warm-glazed panes."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_IronFrameWindow_512.T_Icon_Shop_IronFrameWindow_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_IronFrameWindow_256.T_Icon_Shop_IronFrameWindow_256"),
		  TEXT("ResourceSink_FrameWindows") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GateWalls.ResourceSink_GateWalls_C"),
		  TEXT("Fortress Carriage Gates"),
		  TEXT("Wide portcullis arches and tall steam-coach gatehouse portals for walled compounds."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_GateWall_512.T_Icon_Shop_GateWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_GateWall_256.T_Icon_Shop_GateWall_256"),
		  TEXT("ResourceSink_GateWalls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Tilted_Walls.ResourceSink_Tilted_Walls_C"),
		  TEXT("Battered Castle Walls"),
		  TEXT("Angled and corner-battered timber fortification walls with wrought-iron buttresses."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_TiltedWall_512.T_Icon_Shop_TiltedWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_TiltedWall_256.T_Icon_Shop_TiltedWall_256"),
		  TEXT("ResourceSink_Tilted_Walls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_WindowedWalls.ResourceSink_WindowedWalls_C"),
		  TEXT("Casement Window Walls"),
		  TEXT("Triple-mullioned and lantern-lit timber-and-plaster workshop window walls."),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_WindowedWall_512.T_Icon_Shop_WindowedWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_WindowedWall_256.T_Icon_Shop_WindowedWall_256"),
		  TEXT("ResourceSink_WindowedWalls") },

		// Customizer Masonry Materials & Clean Copper Pipe Mk.1
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_Concrete_FoundationMaterial.ResourceSink_Customizer_Concrete_FoundationMaterial_C"),
		  TEXT("Dressed Stone Foundation Material"),
		  TEXT("Allows foundations and ramps to be finished in Dressed Stone Masonry with the Architect's Staff."),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"),
		  TEXT("ResourceSink_Customizer_Concrete_FoundationMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_ConcreteWallMaterial.ResourceSink_Customizer_ConcreteWallMaterial_C"),
		  TEXT("Dressed Stone Wall Material"),
		  TEXT("Allows walls and bastions to be finished in Dressed Stone Wall masonry with the Architect's Staff."),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"),
		  TEXT("ResourceSink_Customizer_ConcreteWallMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_NoIndicator_PipelineMK1.ResourceSink_NoIndicator_PipelineMK1_C"),
		  TEXT("Clean Copper Pipe Mk.1"),
		  TEXT("Smooth uninterrupted copper-and-brass pressure conduit rated to 300 m3/min without sight rings."),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"),
		  TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
		  TEXT("ResourceSink_NoIndicator_PipelineMK1") },
	};

	for (const FShopPackSpec& Pack : kShopPacks)
	{
		UClass* SchemClass = LoadGenericClass(Pack.SchematicPath, UFGSchematic::StaticClass(), Pack.Label);
		UFGSchematic* SchemCDO = IsValid(SchemClass) ? Cast<UFGSchematic>(SchemClass->GetDefaultObject()) : nullptr;
		if (!IsValid(SchemCDO))
		{
			continue;
		}

		SchemCDO->mDisplayName = FText::FromString(Pack.DisplayName);
		SchemCDO->mDescription = FText::FromString(Pack.Description);

#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			ApplySchematicIcons(SchemCDO, Pack.BigIconPath, Pack.SmallIconPath, FVector2f(256.0f, 256.0f), Pack.Label);
			UTexture2D* BigTex = LoadAndKeepAsset<UTexture2D>(Pack.BigIconPath, Pack.Label);
			UTexture2D* SmallTex = LoadAndKeepAsset<UTexture2D>(Pack.SmallIconPath, Pack.Label);

			for (const TObjectPtr<UFGUnlock>& Unlock : SchemCDO->mUnlocks)
			{
				const UFGUnlockRecipe* RecipeUnlock = Cast<UFGUnlockRecipe>(Unlock.Get());
				if (!IsValid(RecipeUnlock))
				{
					continue;
				}
				for (const TSubclassOf<UFGRecipe>& RecipeCls : RecipeUnlock->GetRecipesToUnlock())
				{
					if (!RecipeCls)
					{
						continue;
					}
					for (const FItemAmount& Prod : UFGRecipe::GetProducts(RecipeCls))
					{
						if (!Prod.ItemClass)
						{
							continue;
						}
						const UTexture2D* ExistingBig = UFGItemDescriptor::GetBigIcon(Prod.ItemClass);
						const UTexture2D* ExistingSmall = UFGItemDescriptor::GetSmallIcon(Prod.ItemClass);
						if ((IsValid(ExistingBig) && ExistingBig->GetPathName().StartsWith(TEXT("/FantisFactory/")))
							|| (IsValid(ExistingSmall) && ExistingSmall->GetPathName().StartsWith(TEXT("/FantisFactory/"))))
						{
							continue;
						}
						if (UFGItemDescriptor* ProdCDO = Cast<UFGItemDescriptor>(Prod.ItemClass->GetDefaultObject()))
						{
							if (SmallTex)
							{
								ProdCDO->mSmallIcon = SmallTex;
							}
							if (BigTex)
							{
								ProdCDO->mPersistentBigIcon = BigTex;
							}
						}
					}
				}
			}
		}
#endif
	}

	// 3. Sync all 14 Tier 0-3 Part shop schematics directly from their overhauled Descriptors
	static const TCHAR* kTier0_3PartShopSchematics[] = {
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Plate.ResourceSink_Plate_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Rod.ResourceSink_Rod_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Screw.ResourceSink_Screw_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Wire.ResourceSink_Wire_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Cable.ResourceSink_Cable_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Concrete.ResourceSink_Concrete_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_Biomass.ResourceSink_Biomass_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_Biofuel.ResourceSink_Biofuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_CopperSheet.ResourceSink_CopperSheet_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_ModularFrame.ResourceSink_ModularFrame_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_ReinforcedIronPlate.ResourceSink_ReinforcedIronPlate_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_Rotor.ResourceSink_Rotor_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier3/ResourceSink_SteelBeam.ResourceSink_SteelBeam_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier3/ResourceSink_SteelPipe.ResourceSink_SteelPipe_C"),
	};

	int32 SyncedParts = 0;
	for (const TCHAR* SchemPath : kTier0_3PartShopSchematics)
	{
		if (UClass* SchemClass = LoadGenericClass(SchemPath, UFGSchematic::StaticClass(), TEXT("ShopPartSchematic")))
		{
			if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
			{
				if (SyncShopSchematicFromUnlock(SchemCDO, true))
				{
					++SyncedParts;
				}
			}
		}
	}

#if !UE_SERVER
	PatchAwesomeShopWidgetChrome();
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Applied AWESOME Shop overhaul (Categories=%d, Packs=%d, SyncedParts=%d)."),
		static_cast<int32>(UE_ARRAY_COUNT(kCategorySpecs)),
		static_cast<int32>(UE_ARRAY_COUNT(kShopPacks)),
		SyncedParts);
}

void FFantisProgressionPatcher::SyncAwesomeShopSchematicsInWorld(UWorld* World)
{
	if (IsRunningCommandlet() || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}
	AFGSchematicManager* SchematicManager = AFGSchematicManager::Get(World);
	if (!IsValid(SchematicManager))
	{
		return;
	}

	TArray<TSubclassOf<UFGSchematic>> ShopSchematics;
	SchematicManager->GetAllSchematicsOfType(ESchematicType::EST_ResourceSink, ShopSchematics);

	int32 AutoSyncedCount = 0;
	for (const TSubclassOf<UFGSchematic>& SchemCls : ShopSchematics)
	{
		UFGSchematic* SchemCDO = SchemCls ? Cast<UFGSchematic>(SchemCls->GetDefaultObject()) : nullptr;
		if (!IsValid(SchemCDO))
		{
			continue;
		}
		const UObject* ExistingIcon = SchemCDO->mSchematicIcon.GetResourceObject();
		if (IsValid(ExistingIcon) && ExistingIcon->GetPathName().StartsWith(TEXT("/FantisFactory/")))
		{
			continue;
		}
		if (SyncShopSchematicFromUnlock(SchemCDO, true))
		{
			++AutoSyncedCount;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Checked %d AWESOME Shop schematics in world (AutoSynced=%d)."),
		ShopSchematics.Num(),
		AutoSyncedCount);
#else
	(void)World;
#endif
}

void FFantisProgressionPatcher::RegisterResourceSinkPoints(UWorld* World, const FName ModReference)
{
	if (IsRunningCommandlet() || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	UModContentRegistry* Registry = UModContentRegistry::Get(World);
	if (!IsValid(Registry))
	{
		return;
	}

	UDataTable* Table = NewObject<UDataTable>(GetTransientPackage());
	if (!IsValid(Table))
	{
		return;
	}
	Table->RowStruct = FResourceSinkPointsData::StaticStruct();
	FFantisFactoryModule::KeepAssetAlive(Table);

	struct FSinkPointEntry
	{
		FName RowName;
		TSubclassOf<UFGItemDescriptor> ItemClass;
		int32 Points;
	};
	const FSinkPointEntry kRows[] = {
		{ FName(TEXT("FF_TimberPlanks")), UDesc_FF_TimberPlanks::StaticClass(), 8 },
		{ FName(TEXT("FF_BrassIngot")), UDesc_FF_BrassIngot::StaticClass(), 10 },
		{ FName(TEXT("FF_BoilerPlate")), UDesc_FF_BoilerPlate::StaticClass(), 32 },
		{ FName(TEXT("FF_WoodcuttersAxe")), UDesc_FF_WoodcuttersAxe::StaticClass(), 120 },
	};
	for (const FSinkPointEntry& Entry : kRows)
	{
		FResourceSinkPointsData Row;
		Row.ItemClass = Entry.ItemClass;
		Row.Points = Entry.Points;
		Row.OverriddenResourceSinkPoints = INDEX_NONE;
		Table->AddRow(Entry.RowName, Row);
	}

	Registry->RegisterResourceSinkItemPointTable(ModReference, Table, EResourceSinkTrack::RST_Default);
	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Registered %d custom ResourceSink item point entries for Guild Tribute Kiln."),
		static_cast<int32>(UE_ARRAY_COUNT(kRows)));
}

void FFantisProgressionPatcher::ReconcileLoadedSaveRecipes(UWorld* World)
{
	if (IsRunningCommandlet() || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	AFGSchematicManager* SchematicManager = AFGSchematicManager::Get(World);
	AFGRecipeManager* RecipeManager = AFGRecipeManager::Get(World);
	if (!IsValid(SchematicManager) || !IsValid(RecipeManager) || !SchematicManager->HasAuthority())
	{
		return;
	}

	auto EnsureRecipesForPurchasedSchematic = [&](
		const TCHAR* SchematicPath,
		TArrayView<const TSubclassOf<UFGRecipe>> Recipes,
		const TCHAR* Label)
	{
		UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
		if (!SchemClass || !SchematicManager->IsSchematicPurchased(TSubclassOf<UFGSchematic>(SchemClass)))
		{
			return;
		}
		for (const TSubclassOf<UFGRecipe>& RecipeCls : Recipes)
		{
			if (RecipeCls && !RecipeManager->IsRecipeAvailable(RecipeCls))
			{
				RecipeManager->AddAvailableRecipe(RecipeCls);
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisProgressionPatcher: Granted '%s' on loaded save where '%s' was already purchased."),
					*RecipeCls->GetName(),
					Label);
			}
		}
	};

	if (!RecipeManager->IsRecipeAvailable(URecipe_FF_TimberPlanks::StaticClass()))
	{
		RecipeManager->AddAvailableRecipe(URecipe_FF_TimberPlanks::StaticClass());
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisProgressionPatcher: Granted URecipe_FF_TimberPlanks on loaded save."));
	}

	const TSubclassOf<UFGRecipe> Schem2_2Recipes[] = { URecipe_FF_KilnCharcoal::StaticClass() };
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-2.Schematic_2-2_C"),
		Schem2_2Recipes,
		TEXT("Schematic_2-2"));

	const TSubclassOf<UFGRecipe> Schem3_1Recipes[] = {
		URecipe_FF_SteamBoiler::StaticClass(),
		URecipe_FF_SteamTurbine::StaticClass(),
		URecipe_FF_MasonryWindmill::StaticClass(),
		URecipe_FF_Steam_Coal::StaticClass(),
		URecipe_FF_Steam_Kindling::StaticClass(),
		URecipe_FF_Steam_Logs::StaticClass(),
		LoadRecipeClass(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Valve.Recipe_Valve_C"), TEXT("Reconcile_Valve")),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-1.Schematic_3-1_C"),
		Schem3_1Recipes,
		TEXT("Schematic_3-1"));

	const TSubclassOf<UFGRecipe> Schem3_4Recipes[] = {
		URecipe_FF_BrassIngot::StaticClass(),
		URecipe_FF_BoilerPlate::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-4.Schematic_3-4_C"),
		Schem3_4Recipes,
		TEXT("Schematic_3-4"));

	const TSubclassOf<UFGRecipe> Schem4_1Recipes[] = {
		URecipe_FF_ConjuredTimber::StaticClass(),
		LoadRecipeClass(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ManufacturerMk1.Recipe_ManufacturerMk1_C"), TEXT("Reconcile_Manufacturer")),
		LoadRecipeClass(TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_CircuitBoard.Recipe_CircuitBoard_C"), TEXT("Reconcile_CircuitBoard")),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-1.Schematic_4-1_C"),
		Schem4_1Recipes,
		TEXT("Schematic_4-1"));

	// Ensure legacy Coal-Powered Generator is revoked on loaded saves
	if (TSubclassOf<UFGRecipe> CoalGenRecipeSub = LoadRecipeClass(
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorCoal.Recipe_GeneratorCoal_C"),
		TEXT("Reconcile_RemoveCoalGen")))
	{
		if (RecipeManager->IsRecipeAvailable(CoalGenRecipeSub))
		{
			RecipeManager->RemoveAvailableRecipes({ CoalGenRecipeSub });
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Revoked obsolete Recipe_GeneratorCoal_C on loaded save (replaced by Steam Boiler & Brass Steam Turbine)."));
		}
	}

	// Ensure existing Hearth Burners in loaded saves accept Anthracite Coal / Kiln Charcoal immediately
	if (TSubclassOf<UFGItemDescriptor> CoalDescClass = LoadItemDescriptor(
		TEXT("/Game/FactoryGame/Resource/RawResources/Coal/Desc_Coal.Desc_Coal_C"),
		TEXT("Reconcile_HearthCoal")))
	{
		UClass* AutoBurnerCls = LoadGenericClass(
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C"),
			AFGBuildableGeneratorFuel::StaticClass(),
			TEXT("Reconcile_AutoHearth"));
		UClass* IntBurnerCls = LoadGenericClass(
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
			AFGBuildableGeneratorFuel::StaticClass(),
			TEXT("Reconcile_IntHearth"));
		int32 UpdatedBurners = 0;
		for (TActorIterator<AFGBuildableGeneratorFuel> It(World); It; ++It)
		{
			AFGBuildableGeneratorFuel* Burner = *It;
			if (!IsValid(Burner))
			{
				continue;
			}
			const UClass* BurnerCls = Burner->GetClass();
			if ((AutoBurnerCls && BurnerCls->IsChildOf(AutoBurnerCls))
				|| (IntBurnerCls && BurnerCls->IsChildOf(IntBurnerCls)))
			{
				Burner->mDefaultFuelClasses.AddUnique(TSoftClassPtr<UFGItemDescriptor>(CoalDescClass));
				Burner->mAvailableFuelClasses.AddUnique(CoalDescClass);
				++UpdatedBurners;
			}
		}
		if (UpdatedBurners > 0)
		{
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Enabled Kiln Charcoal / Coal fuel on %d existing Hearth Burner(s)."),
				UpdatedBurners);
		}
	}

	if (!SchematicManager->IsSchematicPurchased(USchematic_FF_MechanizedLogging::StaticClass()))
	{
		UClass* RecipeChainsawClass = LoadClass<UObject>(
			nullptr,
			TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Chainsaw.Recipe_Chainsaw_C"));
		if (IsValid(RecipeChainsawClass) && RecipeChainsawClass->IsChildOf(UFGRecipe::StaticClass()))
		{
			const TSubclassOf<UFGRecipe> ChainsawRecipeSub(RecipeChainsawClass);
			if (RecipeManager->IsRecipeAvailable(ChainsawRecipeSub))
			{
				RecipeManager->RemoveAvailableRecipes({ ChainsawRecipeSub });
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisProgressionPatcher: Revoked premature Recipe_Chainsaw_C on loaded save until Tier 3 Mechanized Logging is unlocked."));
			}
		}
	}
}

void FFantisProgressionPatcher::OnGatherAdditionalConveyorItemDescriptors(
	UWorld* WorldContext,
	TSet<TSubclassOf<UFGItemDescriptor>>& OutItemDescriptors)
{
	(void)WorldContext;

	struct FConveyorItemEntry
	{
		UClass* DescriptorClass;
		const TCHAR* MeshPath;
		const TCHAR* Label;
	};
	const FConveyorItemEntry kConveyorItems[] = {
		{
			UDesc_FF_TimberPlanks::StaticClass(),
			TEXT("/FantisFactory/Tier00/Items/SM_FF_TimberPlanks.SM_FF_TimberPlanks"),
			TEXT("SM_FF_TimberPlanks"),
		},
		{
			UDesc_FF_WoodcuttersAxe::StaticClass(),
			TEXT("/FantisFactory/Tier00/Equipment/SM_FF_WoodcuttersAxe.SM_FF_WoodcuttersAxe"),
			TEXT("SM_FF_WoodcuttersAxe"),
		},
		{
			UDesc_FF_BrassIngot::StaticClass(),
			TEXT("/FantisFactory/Tier03/Items/SM_FF_BrassIngot.SM_FF_BrassIngot"),
			TEXT("SM_FF_BrassIngot"),
		},
		{
			UDesc_FF_BoilerPlate::StaticClass(),
			TEXT("/FantisFactory/Tier03/Items/SM_FF_BoilerPlate.SM_FF_BoilerPlate"),
			TEXT("SM_FF_BoilerPlate"),
		},
	};

	int32 AddedCount = 0;
	for (const FConveyorItemEntry& Entry : kConveyorItems)
	{
		if (!IsValid(Entry.DescriptorClass))
		{
			continue;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && IsInGameThread())
		{
			if (UFGItemDescriptor* DescCDO = Cast<UFGItemDescriptor>(Entry.DescriptorClass->GetDefaultObject()))
			{
				if (!IsValid(DescCDO->mConveyorMesh))
				{
					if (UStaticMesh* Mesh = LoadAndKeepAsset<UStaticMesh>(Entry.MeshPath, Entry.Label))
					{
						DescCDO->mConveyorMesh = Mesh;
					}
				}
			}
		}
#endif
		OutItemDescriptors.Add(TSubclassOf<UFGItemDescriptor>(Entry.DescriptorClass));
		++AddedCount;
	}

	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("FFantisProgressionPatcher: Registered %d custom C++ conveyor item descriptors with AFGConveyorChainSubsystem."),
		AddedCount);
}

void FFantisProgressionPatcher::InstallRuntimeHooks()
{
	if (IsRunningCommandlet() || GConveyorItemDescriptorsHandle.IsValid())
	{
		return;
	}
	GConveyorItemDescriptorsHandle = AFGConveyorChainSubsystem::GetAdditionalItemDescriptors.AddStatic(
		&FFantisProgressionPatcher::OnGatherAdditionalConveyorItemDescriptors);
	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("FFantisProgressionPatcher: Bound AFGConveyorChainSubsystem::GetAdditionalItemDescriptors for custom C++ conveyor items."));
}

void FFantisProgressionPatcher::UninstallRuntimeHooks()
{
	if (GConveyorItemDescriptorsHandle.IsValid())
	{
		AFGConveyorChainSubsystem::GetAdditionalItemDescriptors.Remove(GConveyorItemDescriptorsHandle);
		GConveyorItemDescriptorsHandle.Reset();
	}
}
