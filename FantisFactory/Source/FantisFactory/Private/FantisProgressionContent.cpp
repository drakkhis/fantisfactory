#include "FantisProgressionContent.h"

#include "Buildables/FFBuildableWindmill.h"
#include "Buildables/FGBuildable.h"
#include "CoreGlobals.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "FGCategory.h"
#include "FGItemCategory.h"
#include "FGRecipeManager.h"
#include "FGSchematicCategory.h"
#include "FGSchematicManager.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "Misc/CoreMiscDefines.h"
#include "Resources/FGItemDescriptor.h"
#include "Unlocks/FGUnlock.h"
#include "Unlocks/FGUnlockRecipe.h"
#include "UObject/UObjectGlobals.h"

#if !UE_SERVER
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
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_KilnCharcoal_Name", "Kiln Charcoal");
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
		"Harness motorized steampunk cutting power with the Chainsaw for rapid, wide-area forest clearing.");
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

	// 5. Configure Tier 3 Milestone: USchematic_FF_MechanizedLogging (Relocated Chainsaw)
	if (USchematic_FF_MechanizedLogging* ChainsawSchemCDO = GetMutableDefault<USchematic_FF_MechanizedLogging>())
	{
		if (SCLogisticsClass && SCLogisticsClass->IsChildOf(UFGSchematicCategory::StaticClass()))
		{
			ChainsawSchemCDO->mSchematicCategory = SCLogisticsClass;
		}
		ChainsawSchemCDO->mCost.Reset();
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 50);
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescSteelPipePath, TEXT("Desc_SteelPipe"), 100);
		AppendCostEntry(ChainsawSchemCDO->mCost, kDescRotorPath, TEXT("Desc_Rotor"), 50);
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
			TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/SchematicIcons/TXUI_SIcon_Chainsaw.TXUI_SIcon_Chainsaw"),
			TEXT("/Game/FactoryGame/Equipment/Chainsaw/UI/IconDesc_Chainsaw_64.IconDesc_Chainsaw_64"),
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
	static const TCHAR* kDescCouponPath = TEXT("/Game/FactoryGame/Resource/Parts/ResourceSinkCoupon/Desc_ResourceSinkCoupon.Desc_ResourceSinkCoupon_C");
	static const TCHAR* kDescBiomassPath = TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_GenericBiomass.Desc_GenericBiomass_C");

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

	// 5b. Configure Tier 1 Power: AFFBuildableWindmill CDO, UDesc_FF_TimberWindmill, URecipe_FF_TimberWindmill & USchematic_FF_WindPower
	AFFBuildableWindmill::ConfigureCDOVisuals();

	if (UDesc_FF_TimberWindmill* WindDescCDO = GetMutableDefault<UDesc_FF_TimberWindmill>())
	{
		if (UClass* BCPowerClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/BC_Power.BC_Power_C"),
			TEXT("BC_Power"));
			BCPowerClass && BCPowerClass->IsChildOf(UFGCategory::StaticClass()))
		{
			WindDescCDO->mCategory = BCPowerClass;
		}
		if (UClass* SCGeneratorsClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Power/SC_Generators.SC_Generators_C"),
			TEXT("SC_Generators"));
			SCGeneratorsClass && SCGeneratorsClass->IsChildOf(UFGCategory::StaticClass()))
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
		if (UClass* BuildGunClass = LoadAndKeepClass(
			TEXT("/Game/FactoryGame/Equipment/BuildGun/BP_BuildGun.BP_BuildGun_C"),
			TEXT("BP_BuildGun")))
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
		{ kDescOreIronPath, TEXT("Bog Iron Ore"), TEXT("Iron Ore"),
		  TEXT("Dark rust-rich iron ore dug from shallow veins, ready for reduction inside a Stone Bloomery."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_BogIronOre.SM_FF_BogIronOre"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BogIronOre_256.T_Icon_BogIronOre_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_BogIronOre_512.T_Icon_BogIronOre_512"),
		  TEXT("Desc_OreIron") },
		{ kDescOreCopperPath, TEXT("Malachite Copper Ore"), TEXT("Copper Ore"),
		  TEXT("Green-veined copper ore smelted into ductile copper and brass fittings."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_MalachiteCopperOre.SM_FF_MalachiteCopperOre"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_MalachiteCopperOre_256.T_Icon_MalachiteCopperOre_256"),
		  TEXT("/FantisFactory/Tier00/Icons/T_Icon_MalachiteCopperOre_512.T_Icon_MalachiteCopperOre_512"),
		  TEXT("Desc_OreCopper") },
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
		{ kDescReinforcedPlatePath, TEXT("Reinforced Timber"), TEXT("Reinf. Timber"),
		  TEXT("Heavy hardwood beams laminated with riveted wrought-iron straps for Mk.2 roller tracks and load frames."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_ReinforcedTimber.SM_FF_ReinforcedTimber"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_ReinforcedTimber_256.T_Icon_ReinforcedTimber_256"),
		  TEXT("/FantisFactory/Tier02/Icons/T_Icon_ReinforcedTimber_512.T_Icon_ReinforcedTimber_512"),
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
		  TEXT("Sealed parchment bond issued by the Guild Tribute Kiln, redeemable for blueprints and stonework at the Quartermaster Stall."),
		  nullptr,
		  nullptr,
		  nullptr,
		  TEXT("Desc_ResourceSinkCoupon") },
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
	};
	for (const FItemOverrideSpec& Spec : kItemOverrides)
	{
		ApplyItemDescriptorMetadata(
			Spec.DescPath, Spec.DisplayName, Spec.Abbrev, Spec.Description,
			Spec.MeshPath, Spec.SmallIcon, Spec.BigIcon, Spec.Label);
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
		  TEXT("The Keep (HUB)"),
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
		  TEXT("Stone-hearth firebox that burns Timber Logs, Brushwood, or refined wood fuel to energize early beltworks."),
		  TEXT("Build_GeneratorBiomass_Automated") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
		  TEXT("Hearth Burner"),
		  TEXT("Integrated hearth firebox powering The Keep's initial workshops."),
		  TEXT("Build_GeneratorIntegratedBiomass") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
		  TEXT("Stone Bloomery"),
		  TEXT("Masonry blast chimney that reduces Bog Iron Ore and Malachite Copper into Crude Wrought Iron and Copper Bars."),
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
		  TEXT("Dressed Stone Wall (1m)"),
		  TEXT("Low dressed-limestone parapet course for fortifying factory decks and walkways."),
		  TEXT("Build_Wall_Concrete_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4.Build_Wall_Concrete_8x4_C"),
		  TEXT("Dressed Stone Wall (4m)"),
		  TEXT("Full-height coursed limestone fortress wall with iron tie cramps."),
		  TEXT("Build_Wall_Concrete_8x4") },
	};
	for (const FBuildableOverrideSpec& Spec : kBuildableOverrides)
	{
		ApplyBuildableMetadata(Spec.Path, Spec.Name, Spec.Desc, Spec.Label);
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
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescCementPath, TEXT("Desc_Cement"), 3 } },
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
		{ { kDescCementPath, TEXT("Desc_Cement"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescWirePath, TEXT("Desc_Wire"), 4 } },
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

	// 9. Keep Upgrades 3-6 (Schematic_Tutorial2..5) & Tier 1 Milestones (Schematic_1-1..1-3)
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
	ApplyMilestone(TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial2.Schematic_Tutorial2_C"),
		TEXT("Keep Upgrade 3: Sawmill & Joinery"),
		TEXT("Equips The Keep with the Timber Sawmill, Cut Stone masonry, and illuminated Lantern Posts."),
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
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 } },
		{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 2 } },
		6.0f,
		TEXT("Recipe_IronPlateReinforced"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_Rotor.Recipe_Rotor_C"),
		{ { kDescIronRodPath, TEXT("Desc_IronRod"), 5 }, { kDescIronScrewPath, TEXT("Desc_IronScrew"), 25 } },
		{ { kDescRotorPath, TEXT("Desc_Rotor"), 1 } },
		15.0f,
		TEXT("Recipe_Rotor"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_ModularFrame.Recipe_ModularFrame_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 4 }, { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 3 } },
		{ { kDescModularFramePath, TEXT("Desc_ModularFrame"), 2 } },
		30.0f,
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
		TEXT("Unlocks the dual-input Cobble & Gear Mason, Reinforced Timber, Iron Gears, Dressed Stone Frames, and Clockwork Framing."),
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

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Configured Tier 0-2 items, Masons/Kilns/Belts Mk.2, Kiln Charcoal, and Keep/Milestone charters (AxeStackSize=%d, PlanksStackSize=%d)."),
		UFGItemDescriptor::GetStackSize(UDesc_FF_WoodcuttersAxe::StaticClass()),
		UFGItemDescriptor::GetStackSize(UDesc_FF_TimberPlanks::StaticClass()));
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

	if (!RecipeManager->IsRecipeAvailable(URecipe_FF_TimberPlanks::StaticClass()))
	{
		RecipeManager->AddAvailableRecipe(URecipe_FF_TimberPlanks::StaticClass());
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisProgressionPatcher: Granted URecipe_FF_TimberPlanks on loaded save."));
	}

	if (UClass* Schematic2_2Class = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-2.Schematic_2-2_C"),
		UFGSchematic::StaticClass(),
		TEXT("Reconcile_Schematic_2-2")))
	{
		if (SchematicManager->IsSchematicPurchased(TSubclassOf<UFGSchematic>(Schematic2_2Class))
			&& !RecipeManager->IsRecipeAvailable(URecipe_FF_KilnCharcoal::StaticClass()))
		{
			RecipeManager->AddAvailableRecipe(URecipe_FF_KilnCharcoal::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Granted URecipe_FF_KilnCharcoal on loaded save where Schematic_2-2 was already purchased."));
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
