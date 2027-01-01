#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"
#if !UE_SERVER
#include "FantisAwesomeShopIcons.inl"
#endif

#include "Animation/AnimSequence.h"
#include "AvailabilityDependencies/FGSchematicPurchasedDependency.h"
#include "Buildables/FFBuildableAutomatonWaystation.h"
#include "Buildables/FFBuildableDecor.h"
#include "Buildables/FFBuildableDrawbridge.h"
#include "Buildables/FFBuildableRailDrawbridge.h"
#include "Buildables/FFBuildableShopPacks.h"
#include "Buildables/FFBuildableSteamBoiler.h"
#include "Buildables/FFBuildableSteamExpansion.h"
#include "Buildables/FFBuildableSteamTurbine.h"
#include "Buildables/FFBuildableWindmill.h"
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableGeneratorFuel.h"
#include "Configuration/ConfigManager.h"
#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertyInteger.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "CoreGlobals.h"
#include "Engine/DataTable.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkeletalMeshSocket.h"
#include "EngineUtils.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "FFModConfiguration.h"
#include "FGBuildableSubsystem.h"
#include "FGCategory.h"
#include "FGConveyorChainSubsystem.h"
#include "FGFactoryColoringTypes.h"
#include "FGItemCategory.h"
#include "FGOnboardingStep.h"
#include "FGRecipeManager.h"
#include "FGResearchTree.h"
#include "FGResourceSinkSettings.h"
#include "FGResourceSinkSubsystem.h"
#include "FGSchematicCategory.h"
#include "FGSchematicManager.h"
#include "FGUnlockSubsystem.h"
#include "FGUnlockTape.h"
#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Curves/CurveFloat.h"
#include "FGInventoryComponent.h"
#include "FGVehicle.h"
#include "WheeledVehicles/FGWheeledVehicle.h"
#include "WheeledVehicles/FGWheeledVehicleMovementComponent.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "UI/FantisIconPatcher.h"
#include "UI/FantisMainMenuVideoPatcher.h"
#include "UI/FantisUIThemePatcher.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "Registry/ModContentRegistry.h"
#include "Resources/FGItemDescriptor.h"
#include "Resources/FGResourceDescriptor.h"
#include "Unlocks/FGUnlock.h"
#include "Unlocks/FGUnlockGiveItem.h"
#include "Unlocks/FGUnlockInfoOnly.h"
#include "Unlocks/FGUnlockRecipe.h"
#include "Unlocks/FGUnlockScannableResource.h"
#include "Unlocks/FGUnlockSchematic.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"
#include "UObject/UnrealType.h"

#if !UE_SERVER
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Image.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateColor.h"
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
	else if (FCString::Strcmp(DescPath, TEXT("FF_SuperheatedSteam")) == 0)
	{
		ItemClass = UDesc_FF_SuperheatedSteam::StaticClass();
	}
	else if (FCString::Strcmp(DescPath, TEXT("FF_Condensate")) == 0)
	{
		ItemClass = UDesc_FF_Condensate::StaticClass();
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
FDelegateHandle GConfigDirtyHookHandle;
FDelegateHandle GConfigReloadHookHandle;
bool GShowVanillaNamesInTooltips = false;

enum class EFFTooltipTargetKind : uint8
{
	ItemDescriptor,
	Buildable,
	Vehicle,
};

struct FFFTollTipEntry
{
	EFFTooltipTargetKind Kind = EFFTooltipTargetKind::ItemDescriptor;
	FString BaseDescription;
	FString FantasyName;
	FString VanillaName;
};

TMap<TWeakObjectPtr<UObject>, FFFTollTipEntry> GTooltipEntries;
TSet<TWeakObjectPtr<UFGSchematic>> GPatchedSchematics;
TMap<TWeakObjectPtr<UFGSchematic>, TWeakObjectPtr<UClass>> GShopSyncedSchematics;

FText FormatTooltipText(const FFFTollTipEntry& Entry, const bool bShowVanillaNames)
{
	const FTCHARToUTF8 BaseUtf8(*Entry.BaseDescription);
	const FTCHARToUTF8 FantasyUtf8(*Entry.FantasyName);
	const FTCHARToUTF8 VanillaUtf8(*Entry.VanillaName);
	const std::string Formatted = FantisFactoryCore::FormatTooltipDescription(
		std::string_view(BaseUtf8.Get(), BaseUtf8.Length()),
		std::string_view(FantasyUtf8.Get(), FantasyUtf8.Length()),
		std::string_view(VanillaUtf8.Get(), VanillaUtf8.Length()),
		bShowVanillaNames);
	return FText::FromString(FString(UTF8_TO_TCHAR(Formatted.c_str())));
}

void ApplyFormattedDescriptionToCDO(UObject* CDO, const FFFTollTipEntry& Entry, const bool bShowVanillaNames)
{
	const FText Formatted = FormatTooltipText(Entry, bShowVanillaNames);
	switch (Entry.Kind)
	{
	case EFFTooltipTargetKind::ItemDescriptor:
		if (UFGItemDescriptor* ItemCDO = Cast<UFGItemDescriptor>(CDO))
		{
			ItemCDO->mDescription = Formatted;
		}
		break;
	case EFFTooltipTargetKind::Buildable:
		if (AFGBuildable* BuildCDO = Cast<AFGBuildable>(CDO))
		{
			BuildCDO->mDescription = Formatted;
		}
		break;
	case EFFTooltipTargetKind::Vehicle:
		if (AFGVehicle* VehCDO = Cast<AFGVehicle>(CDO))
		{
			VehCDO->mDescription = Formatted;
		}
		break;
	}
}

void RegisterAndApplyTooltipEntry(
	UObject* CDO,
	const EFFTooltipTargetKind Kind,
	const FString& InitialVanillaName,
	const FString& NewFantasyName,
	const FString& NewBaseDescription)
{
	if (!IsValid(CDO))
	{
		return;
	}
	FFFTollTipEntry& Entry = GTooltipEntries.FindOrAdd(CDO);
	if (Entry.VanillaName.IsEmpty() && !InitialVanillaName.IsEmpty())
	{
		Entry.Kind = Kind;
		Entry.VanillaName = InitialVanillaName;
	}
	else if (GTooltipEntries.Num() > 0 && Entry.Kind != Kind)
	{
		Entry.Kind = Kind;
	}
	if (!NewFantasyName.IsEmpty())
	{
		Entry.FantasyName = NewFantasyName;
	}
	if (!NewBaseDescription.IsEmpty())
	{
		Entry.BaseDescription = NewBaseDescription;
	}
	ApplyFormattedDescriptionToCDO(CDO, Entry, GShowVanillaNamesInTooltips);
}

void FFNoOpZeroArgBpEvent(UObject* /*Context*/, FFrame& Stack, RESULT_DECL)
{
	P_FINISH;
}

void ApplyVehicleMetadata(
	const TCHAR* VehiclePath,
	const TCHAR* DisplayName,
	const TCHAR* Description,
	const TCHAR* Label)
{
	if (UClass* VehicleClass = LoadGenericClass(VehiclePath, AFGVehicle::StaticClass(), Label))
	{
		if (AFGVehicle* VehCDO = Cast<AFGVehicle>(VehicleClass->GetDefaultObject()))
		{
			const FString InitialVanillaName = VehCDO->mDisplayName.ToString();
			const FString NewName = (DisplayName && DisplayName[0] != TEXT('\0')) ? FString(DisplayName) : InitialVanillaName;
			const FString NewDesc = (Description && Description[0] != TEXT('\0')) ? FString(Description) : VehCDO->mDescription.ToString();
			if (DisplayName && DisplayName[0] != TEXT('\0'))
			{
				VehCDO->mDisplayName = FText::FromString(DisplayName);
			}
			RegisterAndApplyTooltipEntry(VehCDO, EFFTooltipTargetKind::Vehicle, InitialVanillaName, NewName, NewDesc);
		}
	}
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
	const FString InitialVanillaName = CDO->mDisplayName.ToString();
	const FString EffectiveFantasyName = (DisplayName && DisplayName[0] != TEXT('\0')) ? FString(DisplayName) : InitialVanillaName;
	const FString EffectiveDescription = (Description && Description[0] != TEXT('\0')) ? FString(Description) : CDO->mDescription.ToString();
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		CDO->mDisplayName = FText::FromString(DisplayName);
	}
	if (AbbreviatedName && AbbreviatedName[0] != TEXT('\0'))
	{
		CDO->mAbbreviatedDisplayName = FText::FromString(AbbreviatedName);
	}
	RegisterAndApplyTooltipEntry(
		CDO,
		EFFTooltipTargetKind::ItemDescriptor,
		InitialVanillaName,
		EffectiveFantasyName,
		EffectiveDescription);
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
		FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
			CDO,
			(SmallIconPath && SmallIconPath[0] != TEXT('\0')) ? FString(SmallIconPath) : FString(),
			(BigIconPath && BigIconPath[0] != TEXT('\0')) ? FString(BigIconPath) : FString(),
			Label ? FString(Label) : FString(TEXT("ItemMetadata")));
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
	const FString InitialVanillaName = CDO->mDisplayName.ToString();
	const FString EffectiveFantasyName = (DisplayName && DisplayName[0] != TEXT('\0')) ? FString(DisplayName) : InitialVanillaName;
	const FString EffectiveDescription = (Description && Description[0] != TEXT('\0')) ? FString(Description) : CDO->mDescription.ToString();
	if (DisplayName && DisplayName[0] != TEXT('\0'))
	{
		CDO->mDisplayName = FText::FromString(DisplayName);
	}
	RegisterAndApplyTooltipEntry(
		CDO,
		EFFTooltipTargetKind::Buildable,
		InitialVanillaName,
		EffectiveFantasyName,
		EffectiveDescription);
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
		GPatchedSchematics.Add(SchemCDO);
	}
	if (Description && Description[0] != TEXT('\0'))
	{
		SchemCDO->mDescription = FText::FromString(Description);
		GPatchedSchematics.Add(SchemCDO);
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

void FFantisProgressionPatcher::AppendScannableResourceUnlockToSchematic(
	const TCHAR* SchematicPath,
	UClass* UnlockScannableBPClass,
	const TCHAR* ResourceDescPath,
	const TCHAR* Label)
{
	UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
	UClass* ResClass = LoadGenericClass(ResourceDescPath, UFGResourceDescriptor::StaticClass(), Label);
	if (!SchemClass || !ResClass)
	{
		return;
	}
	UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject());
	if (!SchemCDO)
	{
		return;
	}
	const TSubclassOf<UFGResourceDescriptor> ResSub(ResClass);
	const FScannableResourcePair Pair(ResSub, EResourceNodeType::Node);

	auto AddPairUnique = [&](UFGUnlockScannableResource* ScanUnlock)
	{
		bool bFoundPair = false;
		for (const FScannableResourcePair& Existing : ScanUnlock->mResourcePairsToAddToScanner)
		{
			if (Existing.ResourceDescriptor == Pair.ResourceDescriptor
				&& Existing.ResourceNodeType == Pair.ResourceNodeType)
			{
				bFoundPair = true;
				break;
			}
		}
		if (!bFoundPair)
		{
			ScanUnlock->mResourcePairsToAddToScanner.Add(Pair);
		}
		ScanUnlock->mResourcesToAddToScanner.AddUnique(ResSub);
	};

	for (TObjectPtr<UFGUnlock>& Unlock : SchemCDO->mUnlocks)
	{
		if (UFGUnlockScannableResource* ScanUnlock = Cast<UFGUnlockScannableResource>(Unlock.Get()))
		{
			AddPairUnique(ScanUnlock);
			return;
		}
	}
	UClass* UnlockClass = IsValid(UnlockScannableBPClass)
		? UnlockScannableBPClass
		: UFGUnlockScannableResource::StaticClass();
	UFGUnlockScannableResource* NewUnlock = NewObject<UFGUnlockScannableResource>(SchemCDO, UnlockClass);
	if (NewUnlock)
	{
		AddPairUnique(NewUnlock);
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

	FFantisIconPatcher::RegisterAndApplySchematicIcons(
		SchematicCDO,
		(BigIconPath && BigIconPath[0] != TEXT('\0')) ? FString(BigIconPath) : FString(),
		(SmallIconPath && SmallIconPath[0] != TEXT('\0')) ? FString(SmallIconPath) : FString(),
		BrushSize,
		Label ? FString(Label) : FString(TEXT("SchematicIcon")));
}
#endif

UDesc_FF_WoodcuttersAxe::UDesc_FF_WoodcuttersAxe()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_WoodcuttersAxe_Name", "Woodcutter's Axe");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_WoodcuttersAxe_Desc",
		"A heavy iron-shod oak felling axe. Fells individual trees and clears brush one target at a time with zero fuel required.");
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
		"Pressurized working steam generated inside copper Firetube Steam Boilers (0.10 MJ/L = 100 MJ/m3). Drives 150 MW Brass Steam Turbines with zero byproducts and powers Tier 5-6 steam-forging recipes in workshops and alembics.");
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

UDesc_FF_SuperheatedSteam::UDesc_FF_SuperheatedSteam()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_SuperheatedSteam_Name", "Superheated Steam");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_SuperheatedSteam_Abbr", "S.Steam");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_SuperheatedSteam_Desc",
		"High-enthalpy superheated arcane working steam pressurized inside Mithril and Aether-Core Boilers (0.25 MJ/L = 250 MJ/m3). Powers 400 MW Mithril Compound Turbines, 500 MW Astral Steam Dynamos, and Tier 6-7 superheated alembic synthesis with zero byproducts.");
	mForm = EResourceForm::RF_GAS;
	mStackSize = EStackSize::SS_FLUID;
	mCachedStackSize = 50000;
	mCanBeDiscarded = true;
	mRememberPickUp = false;
	mEnergyValue = FantisFactoryCore::kTier6SuperheatedSteamEnergyMJPerLiter;
	mFluidColor = FColor(255, 240, 198, 255);
	mGasColor = FColor(255, 240, 198, 255);
	mMenuPriority = 6.0f;
}

UDesc_FF_Condensate::UDesc_FF_Condensate()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_Condensate_Name", "Warm Condensate");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_Condensate_Abbr", "Condensate");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_Condensate_Desc",
		"Warm liquid steam exhaust returned from Condensing Steam Turbines (0 MJ/L). Pipe into a Condensing Cooling Tower to reclaim Pure Spring Water for closed-loop boilers.");
	mForm = EResourceForm::RF_LIQUID;
	mStackSize = EStackSize::SS_FLUID;
	mCachedStackSize = 50000;
	mCanBeDiscarded = true;
	mRememberPickUp = false;
	mEnergyValue = FantisFactoryCore::kCondensateEnergyMJPerLiter;
	mFluidColor = FColor(168, 214, 226, 255);
	mGasColor = FColor(168, 214, 226, 255);
	mMenuPriority = 6.1f;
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

UDesc_FF_AetherWindSpire::UDesc_FF_AetherWindSpire()
{
	mBuildableClass = AFFBuildableAetherWindSpire::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.8f;
}

UDesc_FF_MithrilBoiler::UDesc_FF_MithrilBoiler()
{
	mBuildableClass = AFFBuildableMithrilBoiler::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.1f;
}

UDesc_FF_MithrilSteamTurbine::UDesc_FF_MithrilSteamTurbine()
{
	mBuildableClass = AFFBuildableMithrilSteamTurbine::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.3f;
}

UDesc_FF_ArcaneBoiler::UDesc_FF_ArcaneBoiler()
{
	mBuildableClass = AFFBuildableArcaneBoiler::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.6f;
}

UDesc_FF_AstralSteamDynamo::UDesc_FF_AstralSteamDynamo()
{
	mBuildableClass = AFFBuildableAstralSteamDynamo::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.8f;
}

UDesc_FF_SteamSuperheater::UDesc_FF_SteamSuperheater()
{
	mBuildableClass = AFFBuildableSteamSuperheater::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.2f;
}

UDesc_FF_Desuperheater::UDesc_FF_Desuperheater()
{
	mBuildableClass = AFFBuildableDesuperheater::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.3f;
}

UDesc_FF_AetherBoiler::UDesc_FF_AetherBoiler()
{
	mBuildableClass = AFFBuildableAetherBoiler::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.9f;
}

UDesc_FF_CondensingMithrilTurbine::UDesc_FF_CondensingMithrilTurbine()
{
	mBuildableClass = AFFBuildableCondensingMithrilTurbine::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.4f;
}

UDesc_FF_CondensingAstralDynamo::UDesc_FF_CondensingAstralDynamo()
{
	mBuildableClass = AFFBuildableCondensingAstralDynamo::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.9f;
}

UDesc_FF_CoolingTower::UDesc_FF_CoolingTower()
{
	mBuildableClass = AFFBuildableCoolingTower::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 3.2f;
}

UDesc_FF_AutomatonWaystation::UDesc_FF_AutomatonWaystation()
{
	mBuildableClass = AFFBuildableAutomatonWaystation::StaticClass();
	mUseDisplayNameAndDescription = false;
	mStackSize = EStackSize::SS_MEDIUM;
	mCachedStackSize = 100;
	mCanBeDiscarded = true;
	mMenuPriority = 2.5f;
}

URecipe_FF_AutomatonWaystation::URecipe_FF_AutomatonWaystation()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.5f;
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

URecipe_FF_AetherWindSpire::URecipe_FF_AetherWindSpire()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.8f;
}

URecipe_FF_MithrilBoiler::URecipe_FF_MithrilBoiler()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.1f;
}

URecipe_FF_MithrilSteamTurbine::URecipe_FF_MithrilSteamTurbine()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.3f;
}

URecipe_FF_ArcaneBoiler::URecipe_FF_ArcaneBoiler()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.6f;
}

URecipe_FF_AstralSteamDynamo::URecipe_FF_AstralSteamDynamo()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.8f;
}

URecipe_FF_SteamSuperheater::URecipe_FF_SteamSuperheater()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.2f;
}

URecipe_FF_Desuperheater::URecipe_FF_Desuperheater()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.3f;
}

URecipe_FF_AetherBoiler::URecipe_FF_AetherBoiler()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 2.9f;
}

URecipe_FF_CondensingMithrilTurbine::URecipe_FF_CondensingMithrilTurbine()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.4f;
}

URecipe_FF_CondensingAstralDynamo::URecipe_FF_CondensingAstralDynamo()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.9f;
}

URecipe_FF_CoolingTower::URecipe_FF_CoolingTower()
{
	mDisplayNameOverride = false;
	mManufactoringDuration = 1.0f;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.2f;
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

URecipe_FF_Steam_Cinder::URecipe_FF_Steam_Cinder()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SteamCinder_Name", "High-Pressure Steam (Alchemical Cinder)");
	mManufactoringDuration = FantisFactoryCore::kTier5BoilerCinderCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.25f;
}

URecipe_FF_Steam_CompactedCoal::URecipe_FF_Steam_CompactedCoal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SteamCompactedCoal_Name", "High-Pressure Steam (Compacted Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier5BoilerCompactedCoalCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 3.28f;
}

URecipe_FF_SuperSteamMk2_Coal::URecipe_FF_SuperSteamMk2_Coal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk2Coal_Name", "Superheated Steam (Anthracite Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier6BoilerMk2CoalCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 6.10f;
}

URecipe_FF_SuperSteamMk2_Cinder::URecipe_FF_SuperSteamMk2_Cinder()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk2Cinder_Name", "Superheated Steam (Alchemical Cinder)");
	mManufactoringDuration = FantisFactoryCore::kTier6BoilerMk2CinderCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 6.15f;
}

URecipe_FF_SuperSteamMk2_CompactedCoal::URecipe_FF_SuperSteamMk2_CompactedCoal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk2CompactedCoal_Name", "Superheated Steam (Compacted Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier6BoilerMk2CompactedCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 6.20f;
}

URecipe_FF_SuperSteamMk3_Coal::URecipe_FF_SuperSteamMk3_Coal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk3Coal_Name", "Arcane Superheated Steam (Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier7BoilerMk3CoalCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 7.10f;
}

URecipe_FF_SuperSteamMk3_Cinder::URecipe_FF_SuperSteamMk3_Cinder()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk3Cinder_Name", "Arcane Superheated Steam (Cinder)");
	mManufactoringDuration = FantisFactoryCore::kTier7BoilerMk3CinderCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 7.15f;
}

URecipe_FF_SuperSteamMk3_CompactedCoal::URecipe_FF_SuperSteamMk3_CompactedCoal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk3CompactedCoal_Name", "Arcane Superheated Steam (Compacted Coal)");
	mManufactoringDuration = FantisFactoryCore::kTier7BoilerMk3CompactedCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 7.20f;
}

URecipe_FF_SuperSteamMk3_LeyCell::URecipe_FF_SuperSteamMk3_LeyCell()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperSteamMk3LeyCell_Name", "Arcane Superheated Steam (Aether Ley-Cell)");
	mManufactoringDuration = FantisFactoryCore::kTier7BoilerMk3LeyCellCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 7.25f;
}

URecipe_FF_Superheat_Coal::URecipe_FF_Superheat_Coal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperheatCoal_Name", "Superheated Steam (Coal Reheat)");
	mManufactoringDuration = FantisFactoryCore::kSuperheaterCoalCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.10f;
}

URecipe_FF_Superheat_Cinder::URecipe_FF_Superheat_Cinder()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperheatCinder_Name", "Superheated Steam (Cinder Reheat)");
	mManufactoringDuration = FantisFactoryCore::kSuperheaterCinderCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.15f;
}

URecipe_FF_Superheat_CompactedCoal::URecipe_FF_Superheat_CompactedCoal()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_SuperheatCompactedCoal_Name", "Superheated Steam (Compacted Coal Reheat)");
	mManufactoringDuration = FantisFactoryCore::kSuperheaterCompactedCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.20f;
}

URecipe_FF_Desuperheat_Steam::URecipe_FF_Desuperheat_Steam()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_DesuperheatSteam_Name", "High-Pressure Steam (Desuperheat)");
	mManufactoringDuration = FantisFactoryCore::kDesuperheaterCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.30f;
}

URecipe_FF_AetherBoiler_Spirits::URecipe_FF_AetherBoiler_Spirits()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_AetherBoilerSpirits_Name", "Superheated Steam (Aether Spirits)");
	mManufactoringDuration = FantisFactoryCore::kAetherBoilerSpiritsCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 5.10f;
}

URecipe_FF_AetherBoiler_Verdant::URecipe_FF_AetherBoiler_Verdant()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_AetherBoilerVerdant_Name", "Superheated Steam (Verdant Spirits)");
	mManufactoringDuration = FantisFactoryCore::kAetherBoilerVerdantCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 5.15f;
}

URecipe_FF_AetherBoiler_Turbofuel::URecipe_FF_AetherBoiler_Turbofuel()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_AetherBoilerTurbofuel_Name", "Superheated Steam (Turbofuel Spirits)");
	mManufactoringDuration = FantisFactoryCore::kAetherBoilerTurbofuelCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 5.20f;
}

URecipe_FF_Cool_Condensate::URecipe_FF_Cool_Condensate()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_CoolCondensate_Name", "Pure Spring Water (Condensate Cooling)");
	mManufactoringDuration = FantisFactoryCore::kCoolingTowerCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 6.30f;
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

URecipe_FF_RefinedBrassIngot::URecipe_FF_RefinedBrassIngot()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_RefinedBrassIngot_Name", "Alternate: Refined Brass Ingot");
	mManufactoringDuration = FantisFactoryCore::kRefinedBrassCycleSeconds;
	mManualManufacturingMultiplier = 0.5f;
	mManufacturingMenuPriority = 3.15f;
}

USchematic_FF_Alternate_RefinedBrassIngot::USchematic_FF_Alternate_RefinedBrassIngot()
{
	mType = ESchematicType::EST_Alternate;
	mDisplayName = NSLOCTEXT("FantisFactory", "Schematic_Alternate_RefinedBrassIngot_Name", "Alternate: Refined Brass Ingot");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Schematic_Alternate_RefinedBrassIngot_Desc",
		"Alloys pre-smelted Smelted Copper Bars with Anthracite Coal inside a Brass Foundry for 50% greater Brass Ingot yield.");
	mTechTier = 4;
	mMenuPriority = 0.0f;
	mTimeToComplete = 0.0f;
}

URecipe_FF_ConjuredTimber::URecipe_FF_ConjuredTimber()
{
	mDisplayNameOverride = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_ConjuredTimber_Name", "Conjured Timber Planks");
	mManufactoringDuration = FantisFactoryCore::kConjuredTimberCycleSeconds;
	mManualManufacturingMultiplier = 1.0f;
	mManufacturingMenuPriority = 4.0f;
}

void FFantisProgressionPatcher::InitCustomSteamRecipeCDO(UFGRecipe* RecipeCDO, const FText& DisplayName, float DurationSec, float Priority)
{
	RecipeCDO->mDisplayNameOverride = true;
	RecipeCDO->mDisplayName = DisplayName;
	RecipeCDO->mManufactoringDuration = DurationSec;
	RecipeCDO->mManualManufacturingMultiplier = 1.0f;
	RecipeCDO->mManufacturingMenuPriority = Priority;
}

void FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(UFGSchematic* SchemCDO, const FText& DisplayName, const FText& Desc, int32 TechTier)
{
	SchemCDO->mType = ESchematicType::EST_Alternate;
	SchemCDO->mDisplayName = DisplayName;
	SchemCDO->mDescription = Desc;
	SchemCDO->mTechTier = TechTier;
	SchemCDO->mMenuPriority = 0.0f;
	SchemCDO->mTimeToComplete = 0.0f;
}

void FFantisProgressionPatcher::InitShopTapeSchematicCDO(UFGSchematic* SchemCDO)
{
	InitCustomShopTapeSchematicCDO(
		SchemCDO,
		NSLOCTEXT(
			"FantisFactory",
			"Shop_MedievalMixtape_Name",
			"Bard's Guild Mixtape: Songs of the Realm"),
		NSLOCTEXT(
			"FantisFactory",
			"Shop_MedievalMixtape_Desc",
			"Free guild-commissioned Bardic Soundbox scroll featuring seven royalty-free tavern airs, bardic lute ballads, and minstrel dances."),
		999.0f);
}

void FFantisProgressionPatcher::InitCustomShopTapeSchematicCDO(
	UFGSchematic* SchemCDO,
	const FText& DisplayName,
	const FText& Description,
	const float MenuPriority)
{
	SchemCDO->mType = ESchematicType::EST_ResourceSink;
	SchemCDO->mDisplayName = DisplayName;
	SchemCDO->mDescription = Description;
	SchemCDO->mTechTier = 0;
	SchemCDO->mMenuPriority = MenuPriority;
	SchemCDO->mTimeToComplete = 0.0f;
	SchemCDO->mCost.Empty();
}

URecipe_FF_Steam_BoilerPlate::URecipe_FF_Steam_BoilerPlate()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_SteamBoilerPlate_Name", "Steam-Forged Boiler Plate"),
		FantisFactoryCore::kSteamBoilerPlateCycleSeconds, 5.10f);
}

URecipe_FF_SuperSteam_BrassTubing::URecipe_FF_SuperSteam_BrassTubing()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_SuperSteamBrassTubing_Name", "Superheated Extruded Brass Tubing"),
		FantisFactoryCore::kSuperSteamTubingCycleSeconds, 6.30f);
}

URecipe_FF_SuperSteam_Vitriol::URecipe_FF_SuperSteam_Vitriol()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_SuperSteamVitriol_Name", "Superheated Vitriol Synthesis"),
		FantisFactoryCore::kSuperSteamVitriolCycleSeconds, 7.30f);
}

URecipe_FF_Alt_SteamVulcanizedRubber::URecipe_FF_Alt_SteamVulcanizedRubber()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamVulcanizedRubber_Name", "Alternate: Steam-Cured Elastic Resin"),
		FantisFactoryCore::kAltSteamRubberCycleSeconds, 5.20f);
}

USchematic_FF_Alternate_SteamVulcanizedRubber::USchematic_FF_Alternate_SteamVulcanizedRubber()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamVulcanizedRubber_Name", "Alternate: Steam-Cured Elastic Resin"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamVulcanizedRubber_Desc",
			"Cures Alchemical Amber Resin directly under High-Pressure Steam inside a Distillation Alembic for heightened Elastic Resin yield."),
		5);
}

URecipe_FF_Alt_SteamSteelGirders::URecipe_FF_Alt_SteamSteelGirders()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamSteelGirders_Name", "Alternate: Steam-Pressed Steel Girders"),
		FantisFactoryCore::kAltSteamSteelGirdersCycleSeconds, 5.25f);
}

USchematic_FF_Alternate_SteamSteelGirders::USchematic_FF_Alternate_SteamSteelGirders()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamSteelGirders_Name", "Alternate: Steam-Pressed Steel Girders"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamSteelGirders_Desc",
			"Forges Crucible Steel Ingots under High-Pressure Steam hammers inside a Distillation Alembic, reducing Steel per Girder without Cut Stone."),
		5);
}

URecipe_FF_Alt_SuperSteamSteel::URecipe_FF_Alt_SuperSteamSteel()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSuperSteamSteel_Name", "Alternate: Superheated Steam-Blast Steel"),
		FantisFactoryCore::kAltSuperSteamSteelCycleSeconds, 6.35f);
}

USchematic_FF_Alternate_SuperSteamSteel::USchematic_FF_Alternate_SuperSteamSteel()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SuperSteamSteel_Name", "Alternate: Superheated Steam-Blast Steel"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SuperSteamSteel_Desc",
			"Carburizes Bog Iron directly with Superheated Steam inside a Distillation Alembic, smelting 90 Crucible Steel/min without Anthracite Coal belts."),
		6);
}

URecipe_FF_Alt_HydrothermalQuartz::URecipe_FF_Alt_HydrothermalQuartz()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltHydrothermalQuartz_Name", "Alternate: Hydrothermal Quartz Crystal"),
		FantisFactoryCore::kAltHydrothermalQuartzCycleSeconds, 6.40f);
}

USchematic_FF_Alternate_HydrothermalQuartz::USchematic_FF_Alternate_HydrothermalQuartz()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_HydrothermalQuartz_Name", "Alternate: Hydrothermal Quartz Crystal"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_HydrothermalQuartz_Desc",
			"Grows luminous Quartz Crystals hydrothermally from Raw Quartz and Superheated Steam inside a pressurized Distillation Alembic autoclave."),
		6);
}

URecipe_FF_Alt_AutoclavedSlurry::URecipe_FF_Alt_AutoclavedSlurry()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltAutoclavedSlurry_Name", "Alternate: Autoclaved Sky-Silver Slurry"),
		FantisFactoryCore::kAltAutoclavedSlurryCycleSeconds, 7.35f);
}

USchematic_FF_Alternate_AutoclavedSlurry::USchematic_FF_Alternate_AutoclavedSlurry()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_AutoclavedSlurry_Name", "Alternate: Autoclaved Sky-Silver Slurry"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_AutoclavedSlurry_Desc",
			"Digests raw Sky-Silver Ore under Superheated Steam pressure inside a Distillation Alembic for peak Slurry recovery and zero Silica byproduct."),
		7);
}

URecipe_FF_Alt_SteamCrackedSpirits::URecipe_FF_Alt_SteamCrackedSpirits()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamCrackedSpirits_Name", "Alternate: Steam-Cracked Aether Spirits"),
		FantisFactoryCore::kAltSteamSpiritsCycleSeconds, 7.40f);
}

USchematic_FF_Alternate_SteamCrackedSpirits::USchematic_FF_Alternate_SteamCrackedSpirits()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamCrackedSpirits_Name", "Alternate: Steam-Cracked Aether Spirits"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamCrackedSpirits_Desc",
			"Hydro-cracks Philosophical Mercury with zero-head-lift Superheated Steam inside a Pressurized Alchemical Calcinator for 120 m3/min Aether Spirits."),
		7);
}

URecipe_FF_Alt_SteamAquaRegia::URecipe_FF_Alt_SteamAquaRegia()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamAquaRegia_Name", "Alternate: Steam-Catalyzed Aqua Regia"),
		FantisFactoryCore::kAltSteamAquaRegiaCycleSeconds, 8.20f);
}

USchematic_FF_Alternate_SteamAquaRegia::USchematic_FF_Alternate_SteamAquaRegia()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamAquaRegia_Name", "Alternate: Steam-Catalyzed Aqua Regia"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamAquaRegia_Desc",
			"Catalyzes Aether Vapor over Wrought Iron Plates with Superheated Steam inside a Calcinator to multiply Starlight Aqua Regia yield by 50%."),
		8);
}

URecipe_FF_Steam_PhilosophersStone::URecipe_FF_Steam_PhilosophersStone()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_SteamPhilosophersStone_Name", "Steam-Tempered Philosopher's Stone"),
		FantisFactoryCore::kSteamPhilosophersStoneCycleSeconds, 9.10f);
}

URecipe_FF_Steam_ArcaneDiamonds::URecipe_FF_Steam_ArcaneDiamonds()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_SteamArcaneDiamonds_Name", "Hydrothermal Arcane Diamonds"),
		FantisFactoryCore::kSteamArcaneDiamondsCycleSeconds, 9.05f);
}

URecipe_FF_Alt_SteamAstralLattice::URecipe_FF_Alt_SteamAstralLattice()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamAstralLattice_Name", "Alternate: Steam-Sintered Astral Lattice"),
		FantisFactoryCore::kAltSteamAstralLatticeCycleSeconds, 9.15f);
}

USchematic_FF_Alternate_SteamAstralLattice::USchematic_FF_Alternate_SteamAstralLattice()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamAstralLattice_Name", "Alternate: Steam-Sintered Astral Lattice"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamAstralLattice_Desc",
			"Sinters Astral Ingots under Superheated Steam inside an Alchemical Alembic to draw four Astral Sigil Lattices per ingot at 60/min."),
		9);
}

URecipe_FF_Alt_SteamChronoShard::URecipe_FF_Alt_SteamChronoShard()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamChronoShard_Name", "Alternate: Steam-Annealed Chrono-Shard"),
		FantisFactoryCore::kAltSteamChronoShardCycleSeconds, 9.20f);
}

USchematic_FF_Alternate_SteamChronoShard::USchematic_FF_Alternate_SteamChronoShard()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamChronoShard_Name", "Alternate: Steam-Annealed Chrono-Shard"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamChronoShard_Desc",
			"Anneals Arcane Diamonds with Quartz Crystals under Superheated Steam inside a Calcinator into crystalline Chrono-Shards at 10/min."),
		9);
}

URecipe_FF_Alt_SteamSingularityVessel::URecipe_FF_Alt_SteamSingularityVessel()
{
	FFantisProgressionPatcher::InitCustomSteamRecipeCDO(this,
		NSLOCTEXT("FantisFactory", "Recipe_AltSteamSingularityVessel_Name", "Alternate: Steam-Cast Singularity Vessel"),
		FantisFactoryCore::kAltSteamSingularityVesselCycleSeconds, 9.25f);
}

USchematic_FF_Alternate_SteamSingularityVessel::USchematic_FF_Alternate_SteamSingularityVessel()
{
	FFantisProgressionPatcher::InitCustomAlternateSchematicCDO(this,
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamSingularityVessel_Name", "Alternate: Steam-Cast Singularity Vessel"),
		NSLOCTEXT("FantisFactory", "Schematic_Alternate_SteamSingularityVessel_Desc",
			"Pressurizes Condensed Star-Matter Cores and Crystallized Void Spheres under Superheated Steam and Starlight Aqua Regia in a Calcinator into ten Singularity Vessels at 20/min."),
		9);
}

UTape_FF_MedievalMixtape::UTape_FF_MedievalMixtape()
{
	mTitle = NSLOCTEXT("FantisFactory", "Tape_Medieval_Title", "Bard's Guild: Songs of the Realm");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Tape_Medieval_Desc",
		"Seven royalty-free tavern airs, bardic lute ballads, and minstrel dances for your frontier workshop. Music by RandomMind (CC0 1.0) and Kevin MacLeod / incompetech.com (CC BY 4.0).");

	mSmallIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon")));
	mBigIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon")));
	mTapeTexture = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Albedo.T_FF_Tape_Medieval_Albedo")));

	struct FMixtapeMetadata
	{
		const TCHAR* SongName;
		const TCHAR* ArtistName;
	};
	static const FMixtapeMetadata kTrackMeta[] = {
		{ TEXT("The Old Tower Inn"), TEXT("RandomMind (CC0)") },
		{ TEXT("Market Day"), TEXT("RandomMind (CC0)") },
		{ TEXT("The Bard's Tale"), TEXT("RandomMind (CC0)") },
		{ TEXT("Minstrel Dance"), TEXT("RandomMind (CC0)") },
		{ TEXT("Minstrel Guild"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("The Britons"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Midnight Tale"), TEXT("Kevin MacLeod (CC BY 4.0)") },
	};

	const int32 TrackCount = FMath::Min(
		static_cast<int32>(UE_ARRAY_COUNT(kTrackMeta)),
		FFantisAudioPatcher::GetMedievalTapeTrackCount());
	mPlaylist.Reserve(TrackCount);
	for (int32 i = 0; i < TrackCount; ++i)
	{
		FSongData Entry;
		Entry.Song = nullptr;
		Entry.SongName = FName(kTrackMeta[i].SongName);
		Entry.ArtistName = FName(kTrackMeta[i].ArtistName);
		Entry.CachedMaximumSongDuration = FFantisAudioPatcher::GetMedievalTapeTrackDuration(i);
		mPlaylist.Add(MoveTemp(Entry));
	}
}

USchematic_FF_Shop_MedievalMixtape::USchematic_FF_Shop_MedievalMixtape()
{
	FFantisProgressionPatcher::InitShopTapeSchematicCDO(this);
}

UTape_FF_HearthTavern::UTape_FF_HearthTavern()
{
	mTitle = NSLOCTEXT("FantisFactory", "Tape_HearthTavern_Title", "Bard's Guild: Hearth & Tavern Ballads");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Tape_HearthTavern_Desc",
		"Seven lively medieval tavern jigs, feast hall ballads, and Celtic folk airs for bustling workshops. Music by Kevin MacLeod / incompetech.com (CC BY 4.0) and RandomMind (CC0 1.0).");

	mSmallIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Icon.T_FF_Tape_HearthTavern_Icon")));
	mBigIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Icon.T_FF_Tape_HearthTavern_Icon")));
	mTapeTexture = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Albedo.T_FF_Tape_HearthTavern_Albedo")));

	struct FMixtapeMetadata
	{
		const TCHAR* SongName;
		const TCHAR* ArtistName;
	};
	static const FMixtapeMetadata kTrackMeta[] = {
		{ TEXT("Master of the Feast"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Village Consort"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Folk Round"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("King's Feast"), TEXT("RandomMind (CC0)") },
		{ TEXT("Harvest Season"), TEXT("RandomMind (CC0)") },
		{ TEXT("Pippin the Hunchback"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Celtic Impulse"), TEXT("Kevin MacLeod (CC BY 4.0)") },
	};

	const int32 TrackCount = FMath::Min(
		static_cast<int32>(UE_ARRAY_COUNT(kTrackMeta)),
		FFantisAudioPatcher::GetCustomTapeTrackCount(EFantisMixtapeId::HearthTavern));
	mPlaylist.Reserve(TrackCount);
	for (int32 i = 0; i < TrackCount; ++i)
	{
		FSongData Entry;
		Entry.Song = nullptr;
		Entry.SongName = FName(kTrackMeta[i].SongName);
		Entry.ArtistName = FName(kTrackMeta[i].ArtistName);
		Entry.CachedMaximumSongDuration = FFantisAudioPatcher::GetCustomTapeTrackDuration(EFantisMixtapeId::HearthTavern, i);
		mPlaylist.Add(MoveTemp(Entry));
	}
}

USchematic_FF_Shop_HearthTavernTape::USchematic_FF_Shop_HearthTavernTape()
{
	FFantisProgressionPatcher::InitCustomShopTapeSchematicCDO(
		this,
		NSLOCTEXT("FantisFactory", "Shop_HearthTavernTape_Name", "Bard's Guild Mixtape: Hearth & Tavern Ballads"),
		NSLOCTEXT(
			"FantisFactory",
			"Shop_HearthTavernTape_Desc",
			"Unlock the Hearth & Tavern Ballads soundbox scroll — seven lively medieval tavern jigs, feast hall ballads, and Celtic folk airs (22 minutes)."),
		998.0f);
}

UTape_FF_ClockworkBrass::UTape_FF_ClockworkBrass()
{
	mTitle = NSLOCTEXT("FantisFactory", "Tape_ClockworkBrass_Title", "Artificer's Guild: Clockwork & Brassworks");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Tape_ClockworkBrass_Desc",
		"Six rhythmic steampunk marches, whimsical clockwork suites, and kinetic brassworks anthems for busy foundries. Music by Kevin MacLeod / incompetech.com (CC BY 4.0) and Scott Buckley / scottbuckley.com.au (CC BY 4.0).");

	mSmallIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Icon.T_FF_Tape_ClockworkBrass_Icon")));
	mBigIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Icon.T_FF_Tape_ClockworkBrass_Icon")));
	mTapeTexture = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Albedo.T_FF_Tape_ClockworkBrass_Albedo")));

	struct FMixtapeMetadata
	{
		const TCHAR* SongName;
		const TCHAR* ArtistName;
	};
	static const FMixtapeMetadata kTrackMeta[] = {
		{ TEXT("Industrial Revolution"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Gaslamp Funworks"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Professor Umlaut"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Theory of Machines"), TEXT("Scott Buckley (CC BY 4.0)") },
		{ TEXT("Juggernaut"), TEXT("Scott Buckley (CC BY 4.0)") },
		{ TEXT("Three Sheets to the Wind"), TEXT("Scott Buckley (CC BY 4.0)") },
	};

	const int32 TrackCount = FMath::Min(
		static_cast<int32>(UE_ARRAY_COUNT(kTrackMeta)),
		FFantisAudioPatcher::GetCustomTapeTrackCount(EFantisMixtapeId::ClockworkBrass));
	mPlaylist.Reserve(TrackCount);
	for (int32 i = 0; i < TrackCount; ++i)
	{
		FSongData Entry;
		Entry.Song = nullptr;
		Entry.SongName = FName(kTrackMeta[i].SongName);
		Entry.ArtistName = FName(kTrackMeta[i].ArtistName);
		Entry.CachedMaximumSongDuration = FFantisAudioPatcher::GetCustomTapeTrackDuration(EFantisMixtapeId::ClockworkBrass, i);
		mPlaylist.Add(MoveTemp(Entry));
	}
}

USchematic_FF_Shop_ClockworkBrassTape::USchematic_FF_Shop_ClockworkBrassTape()
{
	FFantisProgressionPatcher::InitCustomShopTapeSchematicCDO(
		this,
		NSLOCTEXT("FantisFactory", "Shop_ClockworkBrassTape_Name", "Artificer's Guild Mixtape: Clockwork & Brassworks"),
		NSLOCTEXT(
			"FantisFactory",
			"Shop_ClockworkBrassTape_Desc",
			"Unlock the Clockwork & Brassworks soundbox scroll — six steampunk marches, kinetic brassworks anthems, and Victorian artificer suites (19 minutes)."),
		997.0f);
}

UTape_FF_ArcaneSanctum::UTape_FF_ArcaneSanctum()
{
	mTitle = NSLOCTEXT("FantisFactory", "Tape_ArcaneSanctum_Title", "Collegium Arcana: Sanctum & Starfire");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Tape_ArcaneSanctum_Desc",
		"Six sweeping medieval chamber pieces, mystical forest nocturnes, and starlit arcane themes for late-tier spires. Music by Kevin MacLeod / incompetech.com (CC BY 4.0) and RandomMind (CC0 1.0).");

	mSmallIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Icon.T_FF_Tape_ArcaneSanctum_Icon")));
	mBigIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Icon.T_FF_Tape_ArcaneSanctum_Icon")));
	mTapeTexture = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(
		TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Albedo.T_FF_Tape_ArcaneSanctum_Albedo")));

	struct FMixtapeMetadata
	{
		const TCHAR* SongName;
		const TCHAR* ArtistName;
	};
	static const FMixtapeMetadata kTrackMeta[] = {
		{ TEXT("Angevin"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Lord of the Land"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Magic Forest"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Enchanted Valley"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Teller of the Tales"), TEXT("Kevin MacLeod (CC BY 4.0)") },
		{ TEXT("Rising Moon"), TEXT("RandomMind (CC0)") },
	};

	const int32 TrackCount = FMath::Min(
		static_cast<int32>(UE_ARRAY_COUNT(kTrackMeta)),
		FFantisAudioPatcher::GetCustomTapeTrackCount(EFantisMixtapeId::ArcaneSanctum));
	mPlaylist.Reserve(TrackCount);
	for (int32 i = 0; i < TrackCount; ++i)
	{
		FSongData Entry;
		Entry.Song = nullptr;
		Entry.SongName = FName(kTrackMeta[i].SongName);
		Entry.ArtistName = FName(kTrackMeta[i].ArtistName);
		Entry.CachedMaximumSongDuration = FFantisAudioPatcher::GetCustomTapeTrackDuration(EFantisMixtapeId::ArcaneSanctum, i);
		mPlaylist.Add(MoveTemp(Entry));
	}
}

USchematic_FF_Shop_ArcaneSanctumTape::USchematic_FF_Shop_ArcaneSanctumTape()
{
	FFantisProgressionPatcher::InitCustomShopTapeSchematicCDO(
		this,
		NSLOCTEXT("FantisFactory", "Shop_ArcaneSanctumTape_Name", "Collegium Arcana Mixtape: Sanctum & Starfire"),
		NSLOCTEXT(
			"FantisFactory",
			"Shop_ArcaneSanctumTape_Desc",
			"Unlock the Sanctum & Starfire soundbox scroll — six atmospheric arcane nocturnes, medieval strings, and starlit sanctum themes (22 minutes)."),
		996.0f);
}

#define DEFINE_FF_DECOR_DESC_RECIPE(ClassSuffix, BuildableCls, PriorityVal) \
	UDesc_FF_##ClassSuffix::UDesc_FF_##ClassSuffix() \
	{ \
		mBuildableClass = BuildableCls::StaticClass(); \
		mUseDisplayNameAndDescription = false; \
		mStackSize = EStackSize::SS_MEDIUM; \
		mCachedStackSize = 100; \
		mCanBeDiscarded = true; \
		mMenuPriority = PriorityVal; \
	} \
	URecipe_FF_##ClassSuffix::URecipe_FF_##ClassSuffix() \
	{ \
		mDisplayNameOverride = false; \
		mManufactoringDuration = 1.0f; \
		mManualManufacturingMultiplier = 1.0f; \
		mManufacturingMenuPriority = PriorityVal; \
	}

DEFINE_FF_DECOR_DESC_RECIPE(WallTorch, AFFBuildableWallTorch, 2.1f)
DEFINE_FF_DECOR_DESC_RECIPE(StandingBrazier, AFFBuildableStandingBrazier, 2.2f)
DEFINE_FF_DECOR_DESC_RECIPE(ArrivalVesselDecor, AFFBuildableArrivalVesselDecor, 10.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_HayBale, AFFBuildablePropHayBale, 10.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_OakKegs, AFFBuildablePropOakKegs, 10.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_GuildBanner, AFFBuildablePropGuildBanner, 10.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_CrateStack, AFFBuildablePropCrateStack, 10.4f)
// Pack 1 — Guild Square & Town Commons
DEFINE_FF_DECOR_DESC_RECIPE(Prop_StoneWell, AFFBuildablePropStoneWell, 11.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_GuildNoticeBoard, AFFBuildablePropGuildNoticeBoard, 11.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_MarketStall, AFFBuildablePropMarketStall, 11.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_CourtyardBench, AFFBuildablePropCourtyardBench, 11.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_GuildSignpost, AFFBuildablePropGuildSignpost, 11.4f)
// Pack 2 — Quarry, Mine & Smithy Yard
DEFINE_FF_DECOR_DESC_RECIPE(Prop_OreStoneCart, AFFBuildablePropOreStoneCart, 12.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_AnvilQuench, AFFBuildablePropAnvilQuench, 12.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_FirewoodRack, AFFBuildablePropFirewoodRack, 12.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_QuarryWinch, AFFBuildablePropQuarryWinch, 12.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_CoalBunker, AFFBuildablePropCoalBunker, 12.4f)
// Pack 3 — Guild Garrison & Training Yard
DEFINE_FF_DECOR_DESC_RECIPE(Prop_TrainingDummy, AFFBuildablePropTrainingDummy, 13.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_ArcheryTarget, AFFBuildablePropArcheryTarget, 13.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_WeaponRack, AFFBuildablePropWeaponRack, 13.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_SentryBell, AFFBuildablePropSentryBell, 13.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_WallShield, AFFBuildablePropWallShield, 13.4f)
// Pack 4 — Dragon Trophies & Sky-Hunter Relics
DEFINE_FF_DECOR_DESC_RECIPE(Prop_DragonHeadTrophy, AFFBuildablePropDragonHeadTrophy, 14.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_DragonSkullPedestal, AFFBuildablePropDragonSkullPedestal, 14.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_DragonClawUrn, AFFBuildablePropDragonClawUrn, 14.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_SkySpyglass, AFFBuildablePropSkySpyglass, 14.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_DragonTapestry, AFFBuildablePropDragonTapestry, 14.4f)
// Pack 5 — Alchemist's Sanctum & Arcane Study
DEFINE_FF_DECOR_DESC_RECIPE(Prop_PotionCabinet, AFFBuildablePropPotionCabinet, 15.0f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_GrimoireLectern, AFFBuildablePropGrimoireLectern, 15.1f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_CelestialOrrery, AFFBuildablePropCelestialOrrery, 15.2f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_ArcaneCrystalPlinth, AFFBuildablePropArcaneCrystalPlinth, 15.3f)
DEFINE_FF_DECOR_DESC_RECIPE(Prop_AlchemicalCauldron, AFFBuildablePropAlchemicalCauldron, 15.4f)
// Fortress Drawbridges Pack
DEFINE_FF_DECOR_DESC_RECIPE(WoodDrawbridge, AFFBuildableWoodDrawbridge, 105.0f)
DEFINE_FF_DECOR_DESC_RECIPE(StoneDrawbridge, AFFBuildableStoneDrawbridge, 105.1f)
// Tier 6 Grand Railway Bascule Drawbridge
DEFINE_FF_DECOR_DESC_RECIPE(RailDrawbridge, AFFBuildableRailDrawbridge, 14.0f)

#undef DEFINE_FF_DECOR_DESC_RECIPE

USchematic_FF_Shop_TorchlightPack::USchematic_FF_Shop_TorchlightPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_TorchlightPack_Name", "Guild Torches & Braziers");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_TorchlightPack_Desc",
		"Fuel-free wrought-iron wall torches and stepped stone standing braziers casting warm flickering firelight across halls and courtyards. Press [E] to snuff or relight.");
	mTechTier = 0;
	mMenuPriority = 50.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_GuildDecorPack::USchematic_FF_Shop_GuildDecorPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_GuildDecorPack_Name", "Guild Courtyard & Relics Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_GuildDecorPack_Desc",
		"Unlocks Master Aldric's Arrival Vessel Memorial Monument along with thatched straw bales, oak stillage kegs, heraldic guild banners, and supply crates.");
	mTechTier = 0;
	mMenuPriority = 55.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_TownCommonsPack::USchematic_FF_Shop_TownCommonsPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_TownCommonsPack_Name", "Guild Square & Town Commons Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_TownCommonsPack_Desc",
		"Unlocks 5 medieval town square centerpieces: interactive FantisFactory Stone Well, interactive Guild Notice Board, Market Provision Stall, Courtyard Oak Bench, and Guild Directional Signpost.");
	mTechTier = 0;
	mMenuPriority = 56.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_QuarrySmithyPack::USchematic_FF_Shop_QuarrySmithyPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_QuarrySmithyPack_Name", "Quarry, Mine & Smithy Yard Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_QuarrySmithyPack_Desc",
		"Unlocks 5 industrial-medieval yard props: Ore & Stone Handcart, Blacksmith's Anvil & Quench Trough, Covered Firewood Rack, Quarry Winch & Stone Pallet, and Forge Coal Bunker.");
	mTechTier = 0;
	mMenuPriority = 57.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_GarrisonTrainingPack::USchematic_FF_Shop_GarrisonTrainingPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_GarrisonTrainingPack_Name", "Guild Garrison & Training Yard Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_GarrisonTrainingPack_Desc",
		"Unlocks 5 garrison & combat props: workable Training Dummy, interactive Crossbow Archery Target, Garrison Weapon & Shield Rack, ringable Guardhouse Sentry Bell, and Wall-Mounted Heraldic Shield.");
	mTechTier = 0;
	mMenuPriority = 58.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_DragonTrophyPack::USchematic_FF_Shop_DragonTrophyPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_DragonTrophyPack_Name", "Dragon Trophies & Sky-Hunter Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_DragonTrophyPack_Desc",
		"Unlocks 5 majestic dragon & sky-watcher relics: Mounted Dragon Head Wall Trophy, Dragon Skull Pedestal Monument, Dragon-Claw Ember Urn, Sky-Hunter's Spyglass Stand, and Heraldic Dragon Wall Tapestry.");
	mTechTier = 0;
	mMenuPriority = 59.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_DragonHeadReward::USchematic_FF_Shop_DragonHeadReward()
{
	mType = ESchematicType::EST_Custom;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_DragonHeadReward_Name", "Sky Dragon's Blessing");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_DragonHeadReward_Desc",
		"Special Guild honor awarded for petting the soaring Sky Dragon, granting free early access to the Mounted Dragon Head Wall Trophy.");
	mTechTier = 0;
	mMenuPriority = 59.5f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_AlchemistSanctumPack::USchematic_FF_Shop_AlchemistSanctumPack()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_AlchemistSanctumPack_Name", "Alchemist's Sanctum & Arcane Study Pack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_AlchemistSanctumPack_Desc",
		"Unlocks 5 arcane workshop & library props: Alchemist's Potion Cabinet, Candlelit Grimoire Lectern, Clockwork Celestial Orrery, Radiant Arcane Crystal Plinth, and Bubbling Alchemical Cauldron.");
	mTechTier = 0;
	mMenuPriority = 60.0f;
	mTimeToComplete = 0.0f;
}

UDesc_FF_MedievalAutomaton::UDesc_FF_MedievalAutomaton()
{
	mUseDisplayNameAndDescription = true;
	mDisplayName = NSLOCTEXT("FantisFactory", "Desc_MedievalAutomaton_Name", "Ironclad Knight Automaton");
	mAbbreviatedDisplayName = NSLOCTEXT("FantisFactory", "Desc_MedievalAutomaton_Abbr", "Knight Bot");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Desc_MedievalAutomaton_Desc",
		"A medieval wrought-iron and weathered oak knight automaton on four iron-cleated cart wheels, featuring a blackened sallet helm with glowing ember visor, warhorse leather saddle, and forged iron wind-up key. Fully compatible with Automaton Paths and Automaton Waystations.");
	mStackSize = EStackSize::SS_ONE;
	mForm = EResourceForm::RF_SOLID;
	mRememberPickUp = true;
	mCanBeDiscarded = true;
}

URecipe_FF_MedievalAutomaton::URecipe_FF_MedievalAutomaton()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Recipe_MedievalAutomaton_Name", "Ironclad Knight Automaton");
	mDisplayNameOverride = true;
	mManufactoringDuration = 20.0f;
	mManualManufacturingMultiplier = 1.0f;
}

USchematic_FF_Shop_MedievalAutomaton::USchematic_FF_Shop_MedievalAutomaton()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_MedievalAutomaton_Name", "Ironclad Knight Automaton & Waystation");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_MedievalAutomaton_Desc",
		"A blackened wrought-iron and oak medieval knight variant of the Automaton with warhorse leather saddle, glowing ember-slit sallet helm, and forged iron wind-up key — plus the 0 MW Automaton Waystation for indoor courier logistics.");
	mTechTier = 0;
	mMenuPriority = 2.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_FortressDrawbridges::USchematic_FF_Shop_FortressDrawbridges()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_FortressDrawbridges_Name", "Fortress Drawbridges");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Shop_FortressDrawbridges_Desc",
		"Unlocks 8m x 16m Wooden and Stone single-leaf castle drawbridges with rotating chain windlasses, status lanterns, and reversible built-in Universal Vehicle Paths (press [R] while placing to reverse direction). Snaps nose-to-nose for synchronized 32m crossings; press [E] anytime to configure Mode or Reverse Road Direction.");
	mTechTier = 0;
	mMenuPriority = 48.0f;
	mTimeToComplete = 0.0f;
}

void FFantisProgressionPatcher::ApplyAllProgressionOverrides()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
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

	// 1. Pre-load axe mesh on AFFWoodcuttersAxe CDO and register mixtape icon swapping
	if (AFFWoodcuttersAxe* AxeCDO = GetMutableDefault<AFFWoodcuttersAxe>())
	{
		AxeCDO->EnsureAxeMeshLoaded();
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (UTape_FF_MedievalMixtape* TapeCDO = GetMutableDefault<UTape_FF_MedievalMixtape>())
		{
			FFantisIconPatcher::RegisterAndApplyTapeIcons(
				TapeCDO,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon"),
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon"),
				TEXT("Tape_FF_MedievalMixtape"));
		}
		if (UTape_FF_HearthTavern* TapeCDO = GetMutableDefault<UTape_FF_HearthTavern>())
		{
			FFantisIconPatcher::RegisterAndApplyTapeIcons(
				TapeCDO,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Icon.T_FF_Tape_HearthTavern_Icon"),
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Icon.T_FF_Tape_HearthTavern_Icon"),
				TEXT("Tape_FF_HearthTavern"));
		}
		if (UTape_FF_ClockworkBrass* TapeCDO = GetMutableDefault<UTape_FF_ClockworkBrass>())
		{
			FFantisIconPatcher::RegisterAndApplyTapeIcons(
				TapeCDO,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Icon.T_FF_Tape_ClockworkBrass_Icon"),
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Icon.T_FF_Tape_ClockworkBrass_Icon"),
				TEXT("Tape_FF_ClockworkBrass"));
		}
		if (UTape_FF_ArcaneSanctum* TapeCDO = GetMutableDefault<UTape_FF_ArcaneSanctum>())
		{
			FFantisIconPatcher::RegisterAndApplyTapeIcons(
				TapeCDO,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Icon.T_FF_Tape_ArcaneSanctum_Icon"),
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Icon.T_FF_Tape_ArcaneSanctum_Icon"),
				TEXT("Tape_FF_ArcaneSanctum"));
		}
	}
#endif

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
			FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
				DescCDO,
				TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodcuttersAxe_256.T_Icon_WoodcuttersAxe_256"),
				TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodcuttersAxe_512.T_Icon_WoodcuttersAxe_512"),
				TEXT("Desc_FF_WoodcuttersAxe"));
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

	// 3b. Configure UDesc_FF_MedievalAutomaton & URecipe_FF_MedievalAutomaton (Separate Medieval Factory Cart variant)
	if (UDesc_FF_MedievalAutomaton* KnightDescCDO = GetMutableDefault<UDesc_FF_MedievalAutomaton>())
	{
		KnightDescCDO->mStackSize = EStackSize::SS_ONE;
		KnightDescCDO->UpdateCachedStackSize();
		if (KnightDescCDO->mCachedStackSize <= 0)
		{
			KnightDescCDO->mCachedStackSize = 1;
		}
		if (UClass* DispClass = LoadAndKeepClass(
			TEXT("/FantisFactory/Shop/Vehicles/Equip_FF_MedievalAutomatonDispenser.Equip_FF_MedievalAutomatonDispenser_C"),
			TEXT("Equip_FF_MedievalAutomatonDispenser")))
		{
			KnightDescCDO->mEquipmentClass = DispClass;
		}
		if (HandsCatClass && HandsCatClass->IsChildOf(UFGCategory::StaticClass()))
		{
			KnightDescCDO->mCategory = HandsCatClass;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
				KnightDescCDO,
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MedievalAutomaton_256.T_Icon_MedievalAutomaton_256"),
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MedievalAutomaton_512.T_Icon_MedievalAutomaton_512"),
				TEXT("Desc_FF_MedievalAutomaton"));
			if (UStaticMesh* KnightProxyMesh = LoadAndKeepAsset<UStaticMesh>(
				TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Proxy.SM_FF_MedievalAutomaton_Proxy"),
				TEXT("SM_FF_MedievalAutomaton_Proxy")))
			{
				KnightDescCDO->mConveyorMesh = KnightProxyMesh;
			}
		}
#endif
		FFantisFactoryModule::KeepAssetAlive(KnightDescCDO);
	}
	if (URecipe_FF_MedievalAutomaton* KnightRecipeCDO = GetMutableDefault<URecipe_FF_MedievalAutomaton>())
	{
		KnightRecipeCDO->mIngredients.Reset();
		AppendCostEntry(
			KnightRecipeCDO->mIngredients,
			TEXT("/Game/FactoryGame/Resource/Parts/IronPlateReinforced/Desc_IronPlateReinforced.Desc_IronPlateReinforced_C"),
			TEXT("Desc_IronPlateReinforced"),
			4);
		AppendCostEntry(KnightRecipeCDO->mIngredients, kDescIronRodPath, TEXT("Desc_IronRod"), 4);
		AppendCostEntry(KnightRecipeCDO->mIngredients, kDescRotorPath, TEXT("Desc_Rotor"), 2);
		KnightRecipeCDO->mIngredients.Emplace(TSubclassOf<UFGItemDescriptor>(UDesc_FF_TimberPlanks::StaticClass()), 8);

		KnightRecipeCDO->mProduct.Reset();
		KnightRecipeCDO->mProduct.Emplace(TSubclassOf<UFGItemDescriptor>(UDesc_FF_MedievalAutomaton::StaticClass()), 1);

		KnightRecipeCDO->mProducedIn.Reset();
		if (UClass* WorkshopClass = LoadAndKeepClass(kWorkshopCompPath, TEXT("BP_WorkshopComponent")))
		{
			KnightRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(WorkshopClass));
		}
		FFantisFactoryModule::KeepAssetAlive(KnightRecipeCDO);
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodcuttersAxe_512.T_Icon_WoodcuttersAxe_512"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodcuttersAxe_256.T_Icon_WoodcuttersAxe_256"),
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
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BoilerPlate_512.T_Icon_BoilerPlate_512"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BoilerPlate_256.T_Icon_BoilerPlate_256"),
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
				TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_KilnCharcoal_512.T_Icon_KilnCharcoal_512"),
				TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_KilnCharcoal_256.T_Icon_KilnCharcoal_256"),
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
	static const TCHAR* kDescComputerPath = TEXT("/Game/FactoryGame/Resource/Parts/Computer/Desc_Computer.Desc_Computer_C");
	static const TCHAR* kDescPlasticPath = TEXT("/Game/FactoryGame/Resource/Parts/Plastic/Desc_Plastic.Desc_Plastic_C");
	static const TCHAR* kDescRubberPath = TEXT("/Game/FactoryGame/Resource/Parts/Rubber/Desc_Rubber.Desc_Rubber_C");
	static const TCHAR* kDescPhase4PartPath = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_4.Desc_SpaceElevatorPart_4_C");
	static const TCHAR* kDescPhase5PartPath = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_5.Desc_SpaceElevatorPart_5_C");
	static const TCHAR* kDescSteamPath = TEXT("FF_Steam");
	static const TCHAR* kDescSuperheatedSteamPath = TEXT("FF_SuperheatedSteam");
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
			FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
				PlanksCDO,
				TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberPlanks_256.T_Icon_TimberPlanks_256"),
				TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberPlanks_512.T_Icon_TimberPlanks_512"),
				TEXT("Desc_FF_TimberPlanks"));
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

	// 5b. Configure Tier 1, Tier 3, Tier 6 & Tier 7 Power + Metallurgy Descriptors and Recipes
	AFFBuildableWindmill::ConfigureCDOVisuals();
	AFFBuildableMasonryWindmill::ConfigureMasonryCDOVisuals();
	AFFBuildableAetherWindSpire::ConfigureAetherSpireCDOVisuals();
	AFFBuildableSteamBoiler::ConfigureCDOVisuals();
	AFFBuildableMithrilBoiler::ConfigureMithrilCDOVisuals();
	AFFBuildableArcaneBoiler::ConfigureArcaneCDOVisuals();
	AFFBuildableSteamTurbine::ConfigureCDOVisuals();
	AFFBuildableMithrilSteamTurbine::ConfigureMithrilCDOVisuals();
	AFFBuildableAstralSteamDynamo::ConfigureAstralCDOVisuals();
	AFFBuildableSteamSuperheater::ConfigureCDOVisuals();
	AFFBuildableDesuperheater::ConfigureCDOVisuals();
	AFFBuildableAetherBoiler::ConfigureCDOVisuals();
	AFFBuildableCoolingTower::ConfigureCDOVisuals();
	AFFBuildableCondensingMithrilTurbine::ConfigureCondensingMithrilCDOVisuals();
	AFFBuildableCondensingAstralDynamo::ConfigureCondensingAstralCDOVisuals();
	AFFBuildableAutomatonWaystation::ConfigureCDOVisuals();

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
			FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
				DescCDO,
				(SmallIconPath && SmallIconPath[0] != TEXT('\0')) ? FString(SmallIconPath) : FString(),
				(BigIconPath && BigIconPath[0] != TEXT('\0')) ? FString(BigIconPath) : FString(),
				Label ? FString(Label) : FString(TEXT("ConfigureItemCDO")));
		}
#endif
	};

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_Steam>(),
		CopyCategoryOrFallback(TEXT("/Game/FactoryGame/Resource/RawResources/NitrogenGas/Desc_NitrogenGas.Desc_NitrogenGas_C"), TEXT("Desc_NitrogenGas")),
		nullptr,
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_HighPressureSteam_256.T_Icon_HighPressureSteam_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_HighPressureSteam_512.T_Icon_HighPressureSteam_512"),
		TEXT("Desc_FF_Steam"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_SuperheatedSteam>(),
		CopyCategoryOrFallback(TEXT("/Game/FactoryGame/Resource/RawResources/NitrogenGas/Desc_NitrogenGas.Desc_NitrogenGas_C"), TEXT("Desc_NitrogenGas")),
		nullptr,
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_SuperheatedSteam_256.T_Icon_SuperheatedSteam_256"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_SuperheatedSteam_512.T_Icon_SuperheatedSteam_512"),
		TEXT("Desc_FF_SuperheatedSteam"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_Condensate>(),
		CopyCategoryOrFallback(kDescWaterPath, TEXT("Desc_Water")),
		nullptr,
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_WarmCondensate_256.T_Icon_WarmCondensate_256"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_WarmCondensate_512.T_Icon_WarmCondensate_512"),
		TEXT("Desc_FF_Condensate"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_BrassIngot>(),
		CopyCategoryOrFallback(kDescSteelIngotPath, TEXT("Desc_SteelIngot")),
		TEXT("/FantisFactory/Tier03/Items/SM_FF_BrassIngot.SM_FF_BrassIngot"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassIngot_256.T_Icon_BrassIngot_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassIngot_512.T_Icon_BrassIngot_512"),
		TEXT("Desc_FF_BrassIngot"));

	ConfigureItemCDO(
		GetMutableDefault<UDesc_FF_BoilerPlate>(),
		CopyCategoryOrFallback(kDescSteelBeamPath, TEXT("Desc_SteelPlate")),
		TEXT("/FantisFactory/Tier03/Items/SM_FF_BoilerPlate.SM_FF_BoilerPlate"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BoilerPlate_256.T_Icon_BoilerPlate_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BoilerPlate_512.T_Icon_BoilerPlate_512"),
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
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_MasonryWindmill_256.T_Icon_MasonryWindmill_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_MasonryWindmill_512.T_Icon_MasonryWindmill_512"),
			1.8f,
			{ { kDescCementPath, TEXT("Desc_Cement"), 24 }, { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 12 }, { kDescRotorPath, TEXT("Desc_Rotor"), 10 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 16 } },
		},
		{
			GetMutableDefault<UDesc_FF_AetherWindSpire>(),
			GetMutableDefault<URecipe_FF_AetherWindSpire>(),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_AetherWindSpire_256.T_Icon_AetherWindSpire_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_AetherWindSpire_512.T_Icon_AetherWindSpire_512"),
			2.8f,
			{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 4 }, { kDescMotorPath, TEXT("Desc_Motor"), 8 }, { kDescComputerPath, TEXT("Desc_Computer"), 4 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 20 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 40 } },
		},
		{
			GetMutableDefault<UDesc_FF_SteamBoiler>(),
			GetMutableDefault<URecipe_FF_SteamBoiler>(),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamBoiler_256.T_Icon_SteamBoiler_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamBoiler_512.T_Icon_SteamBoiler_512"),
			2.0f,
			{ { kDescReinforcedPlatePath, TEXT("Desc_IronPlateReinforced"), 12 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 16 }, { kDescCementPath, TEXT("Desc_Cement"), 20 }, { kDescRotorPath, TEXT("Desc_Rotor"), 6 } },
		},
		{
			GetMutableDefault<UDesc_FF_SteamTurbine>(),
			GetMutableDefault<URecipe_FF_SteamTurbine>(),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTurbine_256.T_Icon_SteamTurbine_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTurbine_512.T_Icon_SteamTurbine_512"),
			2.5f,
			{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 16 }, { kDescRotorPath, TEXT("Desc_Rotor"), 12 }, { kDescCablePath, TEXT("Desc_Cable"), 20 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 10 } },
		},
		{
			GetMutableDefault<UDesc_FF_MithrilBoiler>(),
			GetMutableDefault<URecipe_FF_MithrilBoiler>(),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilBoiler_256.T_Icon_MithrilBoiler_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilBoiler_512.T_Icon_MithrilBoiler_512"),
			3.1f,
			{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 8 }, { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 16 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 24 }, { kDescRubberPath, TEXT("Desc_Rubber"), 20 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 24 } },
		},
		{
			GetMutableDefault<UDesc_FF_MithrilSteamTurbine>(),
			GetMutableDefault<URecipe_FF_MithrilSteamTurbine>(),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilSteamTurbine_256.T_Icon_MithrilSteamTurbine_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilSteamTurbine_512.T_Icon_MithrilSteamTurbine_512"),
			3.3f,
			{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 8 }, { kDescMotorPath, TEXT("Desc_Motor"), 16 }, { kDescComputerPath, TEXT("Desc_Computer"), 8 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 24 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 60 } },
		},
		{
			GetMutableDefault<UDesc_FF_ArcaneBoiler>(),
			GetMutableDefault<URecipe_FF_ArcaneBoiler>(),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneBoiler_256.T_Icon_ArcaneBoiler_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneBoiler_512.T_Icon_ArcaneBoiler_512"),
			3.6f,
			{ { TEXT("/Game/FactoryGame/Resource/Parts/AluminumPlate/Desc_AluminumPlate.Desc_AluminumPlate_C"), TEXT("Desc_AluminumPlate"), 24 }, { TEXT("/Game/FactoryGame/Resource/Parts/AluminumCasing/Desc_AluminumCasing.Desc_AluminumCasing_C"), TEXT("Desc_AluminumCasing"), 24 }, { TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameLightweight/Desc_ModularFrameLightweight.Desc_ModularFrameLightweight_C"), TEXT("Desc_ModularFrameLightweight"), 8 }, { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 20 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 30 } },
		},
		{
			GetMutableDefault<UDesc_FF_AstralSteamDynamo>(),
			GetMutableDefault<URecipe_FF_AstralSteamDynamo>(),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralSteamDynamo_256.T_Icon_AstralSteamDynamo_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralSteamDynamo_512.T_Icon_AstralSteamDynamo_512"),
			3.8f,
			{ { TEXT("/Game/FactoryGame/Resource/Parts/AluminumCasing/Desc_AluminumCasing.Desc_AluminumCasing_C"), TEXT("Desc_AluminumCasing"), 24 }, { TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameLightweight/Desc_ModularFrameLightweight.Desc_ModularFrameLightweight_C"), TEXT("Desc_ModularFrameLightweight"), 12 }, { TEXT("/Game/FactoryGame/Resource/Parts/ComputerSuper/Desc_ComputerSuper.Desc_ComputerSuper_C"), TEXT("Desc_ComputerSuper"), 6 }, { kDescMotorPath, TEXT("Desc_Motor"), 16 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 80 } },
		},
		{
			GetMutableDefault<UDesc_FF_SteamSuperheater>(),
			GetMutableDefault<URecipe_FF_SteamSuperheater>(),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SteamSuperheater_256.T_Icon_SteamSuperheater_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SteamSuperheater_512.T_Icon_SteamSuperheater_512"),
			2.2f,
			{ { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), 16 }, { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 12 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 24 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 20 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 8 } },
		},
		{
			GetMutableDefault<UDesc_FF_Desuperheater>(),
			GetMutableDefault<URecipe_FF_Desuperheater>(),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_Desuperheater_256.T_Icon_Desuperheater_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_Desuperheater_512.T_Icon_Desuperheater_512"),
			2.3f,
			{ { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), 6 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 10 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 12 }, { kDescRotorPath, TEXT("Desc_Rotor"), 4 } },
		},
		{
			GetMutableDefault<UDesc_FF_AetherBoiler>(),
			GetMutableDefault<URecipe_FF_AetherBoiler>(),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherBoiler_256.T_Icon_AetherBoiler_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherBoiler_512.T_Icon_AetherBoiler_512"),
			2.9f,
			{ { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), 16 }, { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 12 }, { kDescRubberPath, TEXT("Desc_Rubber"), 20 }, { kDescPlasticPath, TEXT("Desc_Plastic"), 20 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 24 } },
		},
		{
			GetMutableDefault<UDesc_FF_CoolingTower>(),
			GetMutableDefault<URecipe_FF_CoolingTower>(),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CoolingTower_256.T_Icon_CoolingTower_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CoolingTower_512.T_Icon_CoolingTower_512"),
			3.2f,
			{ { kDescCementPath, TEXT("Desc_Cement"), 20 }, { kDescPlasticPath, TEXT("Desc_Plastic"), 16 }, { kDescRubberPath, TEXT("Desc_Rubber"), 16 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 24 }, { kDescMotorPath, TEXT("Desc_Motor"), 8 } },
		},
		{
			GetMutableDefault<UDesc_FF_CondensingMithrilTurbine>(),
			GetMutableDefault<URecipe_FF_CondensingMithrilTurbine>(),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CondensingMithrilTurbine_256.T_Icon_CondensingMithrilTurbine_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CondensingMithrilTurbine_512.T_Icon_CondensingMithrilTurbine_512"),
			3.4f,
			{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 10 }, { kDescMotorPath, TEXT("Desc_Motor"), 16 }, { kDescComputerPath, TEXT("Desc_Computer"), 8 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 36 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 24 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 60 } },
		},
		{
			GetMutableDefault<UDesc_FF_CondensingAstralDynamo>(),
			GetMutableDefault<URecipe_FF_CondensingAstralDynamo>(),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_CondensingAstralDynamo_256.T_Icon_CondensingAstralDynamo_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_CondensingAstralDynamo_512.T_Icon_CondensingAstralDynamo_512"),
			3.9f,
			{ { TEXT("/Game/FactoryGame/Resource/Parts/AluminumCasing/Desc_AluminumCasing.Desc_AluminumCasing_C"), TEXT("Desc_AluminumCasing"), 30 }, { TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameLightweight/Desc_ModularFrameLightweight.Desc_ModularFrameLightweight_C"), TEXT("Desc_ModularFrameLightweight"), 14 }, { TEXT("/Game/FactoryGame/Resource/Parts/ComputerSuper/Desc_ComputerSuper.Desc_ComputerSuper_C"), TEXT("Desc_ComputerSuper"), 6 }, { kDescMotorPath, TEXT("Desc_Motor"), 16 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 32 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 80 } },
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

	// Configure Clockwork Automaton Waystation descriptor & BuildGun recipe (Transport -> Vehicles)
	{
		UClass* BCVehiclesClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/BC_Vehicles.BC_Vehicles_C"),
			UFGCategory::StaticClass(),
			TEXT("BC_Vehicles"));
		UClass* SCVehiclesClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Transport/SC_Vehicles.SC_Vehicles_C"),
			UFGCategory::StaticClass(),
			TEXT("SC_Vehicles"));

		if (UDesc_FF_AutomatonWaystation* WayDesc = GetMutableDefault<UDesc_FF_AutomatonWaystation>())
		{
			if (BCVehiclesClass && BCVehiclesClass->IsChildOf(UFGCategory::StaticClass()))
			{
				WayDesc->mCategory = BCVehiclesClass;
			}
			if (SCVehiclesClass && SCVehiclesClass->IsChildOf(UFGCategory::StaticClass()))
			{
				WayDesc->mSubCategories.Reset();
				WayDesc->mSubCategories.Add(SCVehiclesClass);
			}
			WayDesc->mMenuPriority = 2.5f;
			ConfigureItemCDO(
				WayDesc,
				nullptr,
				nullptr,
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_AutomatonWaystation_256.T_Icon_AutomatonWaystation_256"),
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_AutomatonWaystation_512.T_Icon_AutomatonWaystation_512"),
				TEXT("AutomatonWaystationIcon"));
		}
		if (URecipe_FF_AutomatonWaystation* WayRecipe = GetMutableDefault<URecipe_FF_AutomatonWaystation>())
		{
			WayRecipe->mIngredients.Reset();
			AppendCostEntry(WayRecipe->mIngredients, kDescPlanksPath, TEXT("TimberPlanks"), 6);
			AppendCostEntry(WayRecipe->mIngredients, kDescIronPlatePath, TEXT("Desc_IronPlate"), 8);
			AppendCostEntry(WayRecipe->mIngredients, kDescIronRodPath, TEXT("Desc_IronRod"), 6);
			AppendCostEntry(WayRecipe->mIngredients, kDescWirePath, TEXT("Desc_Wire"), 4);
			WayRecipe->mProduct.Reset();
			WayRecipe->mProduct.Emplace(UDesc_FF_AutomatonWaystation::StaticClass(), 1);
			WayRecipe->mProducedIn.Reset();
			if (BuildGunClass)
			{
				WayRecipe->mProducedIn.Add(TSoftClassPtr<UObject>(BuildGunClass));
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
		{ GetMutableDefault<URecipe_FF_Steam_Cinder>(), TEXT("/Game/FactoryGame/Resource/Parts/PetroleumCoke/Desc_PetroleumCoke.Desc_PetroleumCoke_C"), TEXT("Desc_PetroleumCoke"),
		  FantisFactoryCore::kTier5BoilerCinderInput, FantisFactoryCore::kTier5BoilerCinderWaterLiters, FantisFactoryCore::kTier5BoilerCinderSteamLiters },
		{ GetMutableDefault<URecipe_FF_Steam_CompactedCoal>(), TEXT("/Game/FactoryGame/Resource/Parts/CompactedCoal/Desc_CompactedCoal.Desc_CompactedCoal_C"), TEXT("Desc_CompactedCoal"),
		  FantisFactoryCore::kTier5BoilerCompactedCoalInput, FantisFactoryCore::kTier5BoilerCompactedCoalWaterLiters, FantisFactoryCore::kTier5BoilerCompactedCoalSteamLiters },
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

	struct FSuperSteamRecipeSpec
	{
		UFGRecipe* RecipeCDO;
		UClass* MachineClass;
		const TCHAR* FuelPath;
		const TCHAR* FuelLabel;
		int32 FuelAmount;
		int32 WaterLiters;
		int32 SteamLiters;
	};
	const FSuperSteamRecipeSpec kSuperSteamRecipes[] = {
		{ GetMutableDefault<URecipe_FF_SuperSteamMk2_Coal>(), AFFBuildableMithrilBoiler::StaticClass(),
		  kDescCoalPath, TEXT("Desc_Coal"),
		  FantisFactoryCore::kTier6BoilerMk2CoalInput, FantisFactoryCore::kTier6BoilerMk2CoalWaterLiters, FantisFactoryCore::kTier6BoilerMk2CoalSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk2_Cinder>(), AFFBuildableMithrilBoiler::StaticClass(),
		  TEXT("/Game/FactoryGame/Resource/Parts/PetroleumCoke/Desc_PetroleumCoke.Desc_PetroleumCoke_C"), TEXT("Desc_PetroleumCoke"),
		  FantisFactoryCore::kTier6BoilerMk2CinderInput, FantisFactoryCore::kTier6BoilerMk2CinderWaterLiters, FantisFactoryCore::kTier6BoilerMk2CinderSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk2_CompactedCoal>(), AFFBuildableMithrilBoiler::StaticClass(),
		  TEXT("/Game/FactoryGame/Resource/Parts/CompactedCoal/Desc_CompactedCoal.Desc_CompactedCoal_C"), TEXT("Desc_CompactedCoal"),
		  FantisFactoryCore::kTier6BoilerMk2CompactedInput, FantisFactoryCore::kTier6BoilerMk2CompactedWaterLiters, FantisFactoryCore::kTier6BoilerMk2CompactedSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk3_Coal>(), AFFBuildableArcaneBoiler::StaticClass(),
		  kDescCoalPath, TEXT("Desc_Coal"),
		  FantisFactoryCore::kTier7BoilerMk3CoalInput, FantisFactoryCore::kTier7BoilerMk3CoalWaterLiters, FantisFactoryCore::kTier7BoilerMk3CoalSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk3_Cinder>(), AFFBuildableArcaneBoiler::StaticClass(),
		  TEXT("/Game/FactoryGame/Resource/Parts/PetroleumCoke/Desc_PetroleumCoke.Desc_PetroleumCoke_C"), TEXT("Desc_PetroleumCoke"),
		  FantisFactoryCore::kTier7BoilerMk3CinderInput, FantisFactoryCore::kTier7BoilerMk3CinderWaterLiters, FantisFactoryCore::kTier7BoilerMk3CinderSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk3_CompactedCoal>(), AFFBuildableArcaneBoiler::StaticClass(),
		  TEXT("/Game/FactoryGame/Resource/Parts/CompactedCoal/Desc_CompactedCoal.Desc_CompactedCoal_C"), TEXT("Desc_CompactedCoal"),
		  FantisFactoryCore::kTier7BoilerMk3CompactedInput, FantisFactoryCore::kTier7BoilerMk3CompactedWaterLiters, FantisFactoryCore::kTier7BoilerMk3CompactedSteamLiters },
		{ GetMutableDefault<URecipe_FF_SuperSteamMk3_LeyCell>(), AFFBuildableArcaneBoiler::StaticClass(),
		  TEXT("/Game/FactoryGame/Resource/Parts/Battery/Desc_Battery.Desc_Battery_C"), TEXT("Desc_Battery"),
		  FantisFactoryCore::kTier7BoilerMk3LeyCellInput, FantisFactoryCore::kTier7BoilerMk3LeyCellWaterLiters, FantisFactoryCore::kTier7BoilerMk3LeyCellSteamLiters },
	};
	for (const FSuperSteamRecipeSpec& SSpec : kSuperSteamRecipes)
	{
		if (IsValid(SSpec.RecipeCDO) && SSpec.MachineClass)
		{
			SSpec.RecipeCDO->mIngredients.Reset();
			AppendCostEntry(SSpec.RecipeCDO->mIngredients, SSpec.FuelPath, SSpec.FuelLabel, SSpec.FuelAmount);
			AppendCostEntry(SSpec.RecipeCDO->mIngredients, kDescWaterPath, TEXT("Desc_Water"), SSpec.WaterLiters);
			SSpec.RecipeCDO->mProduct.Reset();
			SSpec.RecipeCDO->mProduct.Emplace(UDesc_FF_SuperheatedSteam::StaticClass(), SSpec.SteamLiters);
			SSpec.RecipeCDO->mProducedIn.Reset();
			SSpec.RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(SSpec.MachineClass));
		}
	}

	// Steam Expansion production recipes (Superheater, Desuperheater, Aether-Fired Boiler, Cooling Tower)
	struct FSuperheaterRecipeSpec
	{
		UFGRecipe* RecipeCDO;
		const TCHAR* FuelPath;
		const TCHAR* FuelLabel;
		int32 FuelAmount;
		int32 HPSteamLiters;
		int32 SHSteamLiters;
	};
	const FSuperheaterRecipeSpec kSuperheaterRecipes[] = {
		{ GetMutableDefault<URecipe_FF_Superheat_Coal>(), kDescCoalPath, TEXT("Desc_Coal"),
		  FantisFactoryCore::kSuperheaterCoalInput, FantisFactoryCore::kSuperheaterCoalHPSteamLiters, FantisFactoryCore::kSuperheaterCoalSHSteamLiters },
		{ GetMutableDefault<URecipe_FF_Superheat_Cinder>(), TEXT("/Game/FactoryGame/Resource/Parts/PetroleumCoke/Desc_PetroleumCoke.Desc_PetroleumCoke_C"), TEXT("Desc_PetroleumCoke"),
		  FantisFactoryCore::kSuperheaterCinderInput, FantisFactoryCore::kSuperheaterCinderHPSteamLiters, FantisFactoryCore::kSuperheaterCinderSHSteamLiters },
		{ GetMutableDefault<URecipe_FF_Superheat_CompactedCoal>(), TEXT("/Game/FactoryGame/Resource/Parts/CompactedCoal/Desc_CompactedCoal.Desc_CompactedCoal_C"), TEXT("Desc_CompactedCoal"),
		  FantisFactoryCore::kSuperheaterCompactedInput, FantisFactoryCore::kSuperheaterCompactedHPSteamLiters, FantisFactoryCore::kSuperheaterCompactedSHSteamLiters },
	};
	for (const FSuperheaterRecipeSpec& SHSpec : kSuperheaterRecipes)
	{
		if (IsValid(SHSpec.RecipeCDO))
		{
			SHSpec.RecipeCDO->mIngredients.Reset();
			AppendCostEntry(SHSpec.RecipeCDO->mIngredients, SHSpec.FuelPath, SHSpec.FuelLabel, SHSpec.FuelAmount);
			SHSpec.RecipeCDO->mIngredients.Emplace(UDesc_FF_Steam::StaticClass(), SHSpec.HPSteamLiters);
			SHSpec.RecipeCDO->mProduct.Reset();
			SHSpec.RecipeCDO->mProduct.Emplace(UDesc_FF_SuperheatedSteam::StaticClass(), SHSpec.SHSteamLiters);
			SHSpec.RecipeCDO->mProducedIn.Reset();
			SHSpec.RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AFFBuildableSteamSuperheater::StaticClass()));
		}
	}

	if (UFGRecipe* DesuperheatCDO = GetMutableDefault<URecipe_FF_Desuperheat_Steam>())
	{
		DesuperheatCDO->mIngredients.Reset();
		DesuperheatCDO->mIngredients.Emplace(UDesc_FF_SuperheatedSteam::StaticClass(), FantisFactoryCore::kDesuperheaterSHSteamLiters);
		DesuperheatCDO->mProduct.Reset();
		DesuperheatCDO->mProduct.Emplace(UDesc_FF_Steam::StaticClass(), FantisFactoryCore::kDesuperheaterHPSteamLiters);
		DesuperheatCDO->mProducedIn.Reset();
		DesuperheatCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AFFBuildableDesuperheater::StaticClass()));
	}

	struct FAetherBoilerRecipeSpec
	{
		UFGRecipe* RecipeCDO;
		const TCHAR* FuelPath;
		const TCHAR* FuelLabel;
		int32 WaterLiters;
		int32 FuelLiters;
		int32 SHSteamLiters;
	};
	const FAetherBoilerRecipeSpec kAetherBoilerRecipes[] = {
		{ GetMutableDefault<URecipe_FF_AetherBoiler_Spirits>(),
		  TEXT("/Game/FactoryGame/Resource/Parts/Fuel/Desc_LiquidFuel.Desc_LiquidFuel_C"), TEXT("Desc_LiquidFuel"),
		  FantisFactoryCore::kAetherBoilerSpiritsWaterLiters, FantisFactoryCore::kAetherBoilerSpiritsFuelLiters, FantisFactoryCore::kAetherBoilerSpiritsSHSteamLiters },
		{ GetMutableDefault<URecipe_FF_AetherBoiler_Verdant>(),
		  TEXT("/Game/FactoryGame/Resource/Parts/BioFuel/Desc_LiquidBiofuel.Desc_LiquidBiofuel_C"), TEXT("Desc_LiquidBiofuel"),
		  FantisFactoryCore::kAetherBoilerVerdantWaterLiters, FantisFactoryCore::kAetherBoilerVerdantFuelLiters, FantisFactoryCore::kAetherBoilerVerdantSHSteamLiters },
		{ GetMutableDefault<URecipe_FF_AetherBoiler_Turbofuel>(),
		  TEXT("/Game/FactoryGame/Resource/Parts/Turbofuel/Desc_LiquidTurboFuel.Desc_LiquidTurboFuel_C"), TEXT("Desc_LiquidTurboFuel"),
		  FantisFactoryCore::kAetherBoilerTurbofuelWaterLiters, FantisFactoryCore::kAetherBoilerTurbofuelFuelLiters, FantisFactoryCore::kAetherBoilerTurbofuelSHSteamLiters },
	};
	for (const FAetherBoilerRecipeSpec& ABSpec : kAetherBoilerRecipes)
	{
		if (IsValid(ABSpec.RecipeCDO))
		{
			ABSpec.RecipeCDO->mIngredients.Reset();
			// Always Water as Ingredient 0 and liquid fuel as Ingredient 1 to match WaterInput0 / FuelInput0 port order.
			AppendCostEntry(ABSpec.RecipeCDO->mIngredients, kDescWaterPath, TEXT("Desc_Water"), ABSpec.WaterLiters);
			AppendCostEntry(ABSpec.RecipeCDO->mIngredients, ABSpec.FuelPath, ABSpec.FuelLabel, ABSpec.FuelLiters);
			ABSpec.RecipeCDO->mProduct.Reset();
			ABSpec.RecipeCDO->mProduct.Emplace(UDesc_FF_SuperheatedSteam::StaticClass(), ABSpec.SHSteamLiters);
			ABSpec.RecipeCDO->mProducedIn.Reset();
			ABSpec.RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AFFBuildableAetherBoiler::StaticClass()));
		}
	}

	if (UFGRecipe* CoolCondensateCDO = GetMutableDefault<URecipe_FF_Cool_Condensate>())
	{
		CoolCondensateCDO->mIngredients.Reset();
		CoolCondensateCDO->mIngredients.Emplace(UDesc_FF_Condensate::StaticClass(), FantisFactoryCore::kCoolingTowerCondensateLiters);
		CoolCondensateCDO->mProduct.Reset();
		AppendCostEntry(CoolCondensateCDO->mProduct, kDescWaterPath, TEXT("Desc_Water"), FantisFactoryCore::kCoolingTowerWaterLiters);
		CoolCondensateCDO->mProducedIn.Reset();
		CoolCondensateCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AFFBuildableCoolingTower::StaticClass()));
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
	if (URecipe_FF_RefinedBrassIngot* RefinedBrassRecipeCDO = GetMutableDefault<URecipe_FF_RefinedBrassIngot>())
	{
		RefinedBrassRecipeCDO->mIngredients.Reset();
		AppendCostEntry(RefinedBrassRecipeCDO->mIngredients, kDescCopperIngotPath, TEXT("Desc_CopperIngot"), FantisFactoryCore::kRefinedBrassCopperIngotInput);
		AppendCostEntry(RefinedBrassRecipeCDO->mIngredients, kDescCoalPath, TEXT("Desc_Coal"), FantisFactoryCore::kRefinedBrassCoalInput);
		RefinedBrassRecipeCDO->mProduct.Reset();
		RefinedBrassRecipeCDO->mProduct.Emplace(UDesc_FF_BrassIngot::StaticClass(), FantisFactoryCore::kRefinedBrassOutput);
		RefinedBrassRecipeCDO->mProducedIn.Reset();
		if (FoundryClass) { RefinedBrassRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(FoundryClass)); }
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
		TimberRecipeCDO->mProduct.Emplace(UDesc_FF_TimberPlanks::StaticClass(), FantisFactoryCore::kConjuredTimberPlanksOutput);
		TimberRecipeCDO->mProducedIn.Reset();
		if (AssemblerClass) { TimberRecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(AssemblerClass)); }
	}

	// Configure Steam Crafting Standard & Hard Drive Alternate Recipe CDOs (Alembic & Calcinator)
	UClass* OilRefineryClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C"),
		TEXT("Build_OilRefinery"));
	UClass* BlenderClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Build_Blender.Build_Blender_C"),
		TEXT("Build_Blender"));

	static const TCHAR* kDescPolymerResinPath = TEXT("/Game/FactoryGame/Resource/Parts/PolymerResin/Desc_PolymerResin.Desc_PolymerResin_C");
	static const TCHAR* kDescRawQuartzPath = TEXT("/Game/FactoryGame/Resource/RawResources/RawQuartz/Desc_RawQuartz.Desc_RawQuartz_C");
	static const TCHAR* kDescQuartzCrystalPath = TEXT("/Game/FactoryGame/Resource/Parts/QuartzCrystal/Desc_QuartzCrystal.Desc_QuartzCrystal_C");
	static const TCHAR* kDescOreBauxitePath = TEXT("/Game/FactoryGame/Resource/RawResources/OreBauxite/Desc_OreBauxite.Desc_OreBauxite_C");
	static const TCHAR* kDescAluminaSolutionPath = TEXT("/Game/FactoryGame/Resource/Parts/Alumina/Desc_AluminaSolution.Desc_AluminaSolution_C");
	static const TCHAR* kDescHeavyOilResiduePath = TEXT("/Game/FactoryGame/Resource/Parts/HeavyOilResidue/Desc_HeavyOilResidue.Desc_HeavyOilResidue_C");
	static const TCHAR* kDescLiquidFuelPath = TEXT("/Game/FactoryGame/Resource/Parts/Fuel/Desc_LiquidFuel.Desc_LiquidFuel_C");
	static const TCHAR* kDescSulfuricAcidPath = TEXT("/Game/FactoryGame/Resource/Parts/SulfuricAcid/Desc_SulfuricAcid.Desc_SulfuricAcid_C");
	static const TCHAR* kDescNitrogenGasPath = TEXT("/Game/FactoryGame/Resource/RawResources/NitrogenGas/Desc_NitrogenGas.Desc_NitrogenGas_C");
	static const TCHAR* kDescNitricAcidPath = TEXT("/Game/FactoryGame/Resource/Parts/NitricAcid/Desc_NitricAcid.Desc_NitricAcid_C");

	auto ConfigureFluidRecipe = [&](
		UFGRecipe* RecipeCDO,
		UClass* MachineClass,
		std::initializer_list<FRecipeIngredientSpec> Ingredients,
		std::initializer_list<FRecipeIngredientSpec> Products)
	{
		if (!IsValid(RecipeCDO) || !MachineClass)
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(RecipeCDO);
		RecipeCDO->mIngredients.Reset();
		for (const FRecipeIngredientSpec& Ing : Ingredients)
		{
			AppendCostEntry(RecipeCDO->mIngredients, Ing.DescPath, Ing.Label, Ing.Amount);
		}
		RecipeCDO->mProduct.Reset();
		for (const FRecipeIngredientSpec& Prod : Products)
		{
			AppendCostEntry(RecipeCDO->mProduct, Prod.DescPath, Prod.Label, Prod.Amount);
		}
		RecipeCDO->mProducedIn.Reset();
		RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(MachineClass));
	};

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Steam_BoilerPlate>(), OilRefineryClass,
		{ { kDescBrassIngotPath, TEXT("FF_BrassIngot"), FantisFactoryCore::kSteamBoilerPlateBrassInput },
		  { kDescSteamPath, TEXT("FF_Steam"), FantisFactoryCore::kSteamBoilerPlateSteamLiters } },
		{ { kDescBoilerPlatePath, TEXT("FF_BoilerPlate"), FantisFactoryCore::kSteamBoilerPlateOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_SuperSteam_BrassTubing>(), OilRefineryClass,
		{ { kDescBrassIngotPath, TEXT("FF_BrassIngot"), FantisFactoryCore::kSuperSteamTubingBrassInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kSuperSteamTubingSteamLiters } },
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), FantisFactoryCore::kSuperSteamTubingOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_SuperSteam_Vitriol>(), OilRefineryClass,
		{ { kDescSulfurPath, TEXT("Desc_Sulfur"), FantisFactoryCore::kSuperSteamVitriolSulfurInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kSuperSteamVitriolSteamLiters } },
		{ { kDescSulfuricAcidPath, TEXT("Desc_SulfuricAcid"), FantisFactoryCore::kSuperSteamVitriolOutputLiters } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamVulcanizedRubber>(), OilRefineryClass,
		{ { kDescPolymerResinPath, TEXT("Desc_PolymerResin"), FantisFactoryCore::kAltSteamRubberResinInput },
		  { kDescSteamPath, TEXT("FF_Steam"), FantisFactoryCore::kAltSteamRubberSteamLiters } },
		{ { kDescRubberPath, TEXT("Desc_Rubber"), FantisFactoryCore::kAltSteamRubberOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamSteelGirders>(), OilRefineryClass,
		{ { kDescSteelIngotPath, TEXT("Desc_SteelIngot"), FantisFactoryCore::kAltSteamSteelGirdersIngotInput },
		  { kDescSteamPath, TEXT("FF_Steam"), FantisFactoryCore::kAltSteamSteelGirdersSteamLiters } },
		{ { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), FantisFactoryCore::kAltSteamSteelGirdersOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SuperSteamSteel>(), OilRefineryClass,
		{ { kDescOreIronPath, TEXT("Desc_OreIron"), FantisFactoryCore::kAltSuperSteamSteelIronInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSuperSteamSteelSteamLiters } },
		{ { kDescSteelIngotPath, TEXT("Desc_SteelIngot"), FantisFactoryCore::kAltSuperSteamSteelOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_HydrothermalQuartz>(), OilRefineryClass,
		{ { kDescRawQuartzPath, TEXT("Desc_RawQuartz"), FantisFactoryCore::kAltHydrothermalQuartzOreInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltHydrothermalQuartzSteamLiters } },
		{ { kDescQuartzCrystalPath, TEXT("Desc_QuartzCrystal"), FantisFactoryCore::kAltHydrothermalQuartzOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_AutoclavedSlurry>(), OilRefineryClass,
		{ { kDescOreBauxitePath, TEXT("Desc_OreBauxite"), FantisFactoryCore::kAltAutoclavedSlurryBauxiteInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltAutoclavedSlurrySteamLiters } },
		{ { kDescAluminaSolutionPath, TEXT("Desc_AluminaSolution"), FantisFactoryCore::kAltAutoclavedSlurryOutputLiters } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamCrackedSpirits>(), BlenderClass,
		{ { kDescHeavyOilResiduePath, TEXT("Desc_HeavyOilResidue"), FantisFactoryCore::kAltSteamSpiritsHorLiters },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSteamSpiritsSteamLiters } },
		{ { kDescLiquidFuelPath, TEXT("Desc_LiquidFuel"), FantisFactoryCore::kAltSteamSpiritsOutputLiters } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamAquaRegia>(), BlenderClass,
		{ { kDescIronPlatePath, TEXT("Desc_IronPlate"), FantisFactoryCore::kAltSteamAquaRegiaIronPlateInput },
		  { kDescNitrogenGasPath, TEXT("Desc_NitrogenGas"), FantisFactoryCore::kAltSteamAquaRegiaNitrogenLiters },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSteamAquaRegiaSteamLiters } },
		{ { kDescNitricAcidPath, TEXT("Desc_NitricAcid"), FantisFactoryCore::kAltSteamAquaRegiaOutputLiters } });

	static const TCHAR* kDescSilicaPath = TEXT("/Game/FactoryGame/Resource/Parts/Silica/Desc_Silica.Desc_Silica_C");
	static const TCHAR* kDescDiamondPath = TEXT("/Game/FactoryGame/Resource/Parts/Diamond/Desc_Diamond.Desc_Diamond_C");
	static const TCHAR* kDescTimeCrystalPath = TEXT("/Game/FactoryGame/Resource/Parts/TimeCrystal/Desc_TimeCrystal.Desc_TimeCrystal_C");
	static const TCHAR* kDescFicsiteIngotPath = TEXT("/Game/FactoryGame/Resource/Parts/FicsiteIngot/Desc_FicsiteIngot.Desc_FicsiteIngot_C");
	static const TCHAR* kDescFicsiteMeshPath = TEXT("/Game/FactoryGame/Resource/Parts/FicsiteMesh/Desc_FicsiteMesh.Desc_FicsiteMesh_C");
	static const TCHAR* kDescDarkMatterPath = TEXT("/Game/FactoryGame/Resource/Parts/DarkMatter/Desc_DarkMatter.Desc_DarkMatter_C");
	static const TCHAR* kDescSingularityCellPath = TEXT("/Game/FactoryGame/Resource/Parts/SingularityCell/Desc_SingularityCell.Desc_SingularityCell_C");
	static const TCHAR* kDescSpacePart7Path = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_7.Desc_SpaceElevatorPart_7_C");
	static const TCHAR* kDescSpacePart9Path = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_9.Desc_SpaceElevatorPart_9_C");
	static const TCHAR* kDescSpacePart10Path = TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_10.Desc_SpaceElevatorPart_10_C");

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Steam_PhilosophersStone>(), BlenderClass,
		{ { kDescSpacePart7Path, TEXT("Desc_SpaceElevatorPart_7"), FantisFactoryCore::kSteamPhilosophersStonePart7Input },
		  { kDescFicsiteMeshPath, TEXT("Desc_FicsiteMesh"), FantisFactoryCore::kSteamPhilosophersStoneTrigonInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kSteamPhilosophersStoneSteamLiters } },
		{ { kDescSpacePart10Path, TEXT("Desc_SpaceElevatorPart_10"), FantisFactoryCore::kSteamPhilosophersStoneOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Steam_ArcaneDiamonds>(), BlenderClass,
		{ { kDescCoalPath, TEXT("Desc_Coal"), FantisFactoryCore::kSteamArcaneDiamondsCoalInput },
		  { kDescSilicaPath, TEXT("Desc_Silica"), FantisFactoryCore::kSteamArcaneDiamondsSilicaInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kSteamArcaneDiamondsSteamLiters } },
		{ { kDescDiamondPath, TEXT("Desc_Diamond"), FantisFactoryCore::kSteamArcaneDiamondsOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamAstralLattice>(), OilRefineryClass,
		{ { kDescFicsiteIngotPath, TEXT("Desc_FicsiteIngot"), FantisFactoryCore::kAltSteamAstralLatticeIngotInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSteamAstralLatticeSteamLiters } },
		{ { kDescFicsiteMeshPath, TEXT("Desc_FicsiteMesh"), FantisFactoryCore::kAltSteamAstralLatticeOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamChronoShard>(), BlenderClass,
		{ { kDescDiamondPath, TEXT("Desc_Diamond"), FantisFactoryCore::kAltSteamChronoShardDiamondInput },
		  { kDescQuartzCrystalPath, TEXT("Desc_QuartzCrystal"), FantisFactoryCore::kAltSteamChronoShardQuartzInput },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSteamChronoShardSteamLiters } },
		{ { kDescTimeCrystalPath, TEXT("Desc_TimeCrystal"), FantisFactoryCore::kAltSteamChronoShardOutput } });

	ConfigureFluidRecipe(
		GetMutableDefault<URecipe_FF_Alt_SteamSingularityVessel>(), BlenderClass,
		{ { kDescSpacePart9Path, TEXT("Desc_SpaceElevatorPart_9"), FantisFactoryCore::kAltSteamSingularityVesselPart9Input },
		  { kDescDarkMatterPath, TEXT("Desc_DarkMatter"), FantisFactoryCore::kAltSteamSingularityVesselDarkMatterIn },
		  { kDescSuperheatedSteamPath, TEXT("FF_SuperheatedSteam"), FantisFactoryCore::kAltSteamSingularityVesselSteamLiters },
		  { kDescNitricAcidPath, TEXT("Desc_NitricAcid"), FantisFactoryCore::kAltSteamSingularityVesselAcidLiters } },
		{ { kDescSingularityCellPath, TEXT("Desc_SingularityCell"), FantisFactoryCore::kAltSteamSingularityVesselOutput } });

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
			FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
				WindDescCDO,
				TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_TimberWindmill_256.T_Icon_TimberWindmill_256"),
				TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_TimberWindmill_512.T_Icon_TimberWindmill_512"),
				TEXT("Desc_FF_TimberWindmill"));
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
			TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_TimberWindmill_512.T_Icon_TimberWindmill_512"),
			TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_TimberWindmill_256.T_Icon_TimberWindmill_256"),
			FVector2f(256.0f, 256.0f),
			TEXT("WindPowerSchematicIcon"));
#endif
	}

	// 5d. Configure Phase 3 Torches, Braziers, Arrival Vessel Monument & Courtyard Decor Props
	AFFBuildableTorchBase::ConfigureCDOVisuals();
	AFFBuildableDecorProp::ConfigureCDOVisuals();
	AFFBuildableDrawbridgeBase::ConfigureCDOVisuals();
	AFFBuildableRailDrawbridge::ConfigureCDOVisuals();
	FFantisShopPacksRuntime::ConfigureAllCDOVisuals();

	UClass* BCOrganizationClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/BC_Organization.BC_Organization_C"),
		TEXT("BC_Organization"));
	UClass* SCLightsClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Organisation/SC_Lights.SC_Lights_C"),
		TEXT("SC_Lights"));
	UClass* SCUtilityClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Organisation/SC_Utility.SC_Utility_C"),
		TEXT("SC_Utility"));

	auto ConfigureDecorDescAndRecipe = [&](
		UClass* DescCls,
		UClass* RecipeCls,
		UClass* SubCatCls,
		float PriorityVal,
		const TCHAR* Icon256Path,
		const TCHAR* Icon512Path,
		const TCHAR* IconLabel,
		std::initializer_list<FRecipeIngredientSpec> Costs)
	{
		if (UFGBuildDescriptor* DescCDO = DescCls ? Cast<UFGBuildDescriptor>(DescCls->GetDefaultObject()) : nullptr)
		{
			if (BCOrganizationClass && BCOrganizationClass->IsChildOf(UFGCategory::StaticClass()))
			{
				DescCDO->mCategory = BCOrganizationClass;
			}
			if (SubCatCls && SubCatCls->IsChildOf(UFGCategory::StaticClass()))
			{
				DescCDO->mSubCategories.Reset();
				DescCDO->mSubCategories.Add(SubCatCls);
			}
			DescCDO->mMenuPriority = PriorityVal;
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
					DescCDO,
					Icon256Path,
					Icon512Path,
					IconLabel);
			}
#endif
		}
		if (UFGRecipe* RecipeCDO = RecipeCls ? Cast<UFGRecipe>(RecipeCls->GetDefaultObject()) : nullptr)
		{
			RecipeCDO->mIngredients.Reset();
			for (const FRecipeIngredientSpec& Cost : Costs)
			{
				AppendCostEntry(RecipeCDO->mIngredients, Cost.DescPath, Cost.Label, Cost.Amount);
			}
			RecipeCDO->mProduct.Reset();
			if (DescCls)
			{
				RecipeCDO->mProduct.Emplace(TSubclassOf<UFGItemDescriptor>(DescCls), 1);
			}
			RecipeCDO->mProducedIn.Reset();
			if (BuildGunClass)
			{
				RecipeCDO->mProducedIn.Add(TSoftClassPtr<UObject>(BuildGunClass));
			}
			RecipeCDO->mManufacturingMenuPriority = PriorityVal;
		}
	};

	ConfigureDecorDescAndRecipe(
		UDesc_FF_WallTorch::StaticClass(),
		URecipe_FF_WallTorch::StaticClass(),
		SCLightsClass,
		2.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallTorch_256.T_Icon_WallTorch_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallTorch_512.T_Icon_WallTorch_512"),
		TEXT("Desc_FF_WallTorch"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 1 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_StandingBrazier::StaticClass(),
		URecipe_FF_StandingBrazier::StaticClass(),
		SCLightsClass,
		2.2f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StandingBrazier_256.T_Icon_StandingBrazier_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StandingBrazier_512.T_Icon_StandingBrazier_512"),
		TEXT("Desc_FF_StandingBrazier"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescWoodPath, TEXT("Desc_Wood"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_ArrivalVesselDecor::StaticClass(),
		URecipe_FF_ArrivalVesselDecor::StaticClass(),
		SCUtilityClass,
		10.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ArrivalVesselMonument_256.T_Icon_ArrivalVesselMonument_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ArrivalVesselMonument_512.T_Icon_ArrivalVesselMonument_512"),
		TEXT("Desc_FF_ArrivalVesselDecor"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 20 }, { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 12 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 8 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_HayBale::StaticClass(),
		URecipe_FF_Prop_HayBale::StaticClass(),
		SCUtilityClass,
		10.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_HayBale_256.T_Icon_Prop_HayBale_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_HayBale_512.T_Icon_Prop_HayBale_512"),
		TEXT("Desc_FF_Prop_HayBale"),
		{ { kDescLeavesPath, TEXT("Desc_Leaves"), 12 }, { kDescPlanksPath, TEXT("TimberPlanks"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_OakKegs::StaticClass(),
		URecipe_FF_Prop_OakKegs::StaticClass(),
		SCUtilityClass,
		10.2f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OakKegs_256.T_Icon_Prop_OakKegs_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OakKegs_512.T_Icon_Prop_OakKegs_512"),
		TEXT("Desc_FF_Prop_OakKegs"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 2 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_GuildBanner::StaticClass(),
		URecipe_FF_Prop_GuildBanner::StaticClass(),
		SCUtilityClass,
		10.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildBanner_256.T_Icon_Prop_GuildBanner_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildBanner_512.T_Icon_Prop_GuildBanner_512"),
		TEXT("Desc_FF_Prop_GuildBanner"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 4 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 8 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_CrateStack::StaticClass(),
		URecipe_FF_Prop_CrateStack::StaticClass(),
		SCUtilityClass,
		10.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CrateStack_256.T_Icon_Prop_CrateStack_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CrateStack_512.T_Icon_Prop_CrateStack_512"),
		TEXT("Desc_FF_Prop_CrateStack"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 10 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 6 } });

	// Pack 1 — Guild Square & Town Commons Pack
	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_StoneWell::StaticClass(),
		URecipe_FF_Prop_StoneWell::StaticClass(),
		SCUtilityClass,
		11.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_StoneWell_256.T_Icon_Prop_StoneWell_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_StoneWell_512.T_Icon_Prop_StoneWell_512"),
		TEXT("Desc_FF_Prop_StoneWell"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 12 }, { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_GuildNoticeBoard::StaticClass(),
		URecipe_FF_Prop_GuildNoticeBoard::StaticClass(),
		SCUtilityClass,
		11.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildNoticeBoard_256.T_Icon_Prop_GuildNoticeBoard_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildNoticeBoard_512.T_Icon_Prop_GuildNoticeBoard_512"),
		TEXT("Desc_FF_Prop_GuildNoticeBoard"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_MarketStall::StaticClass(),
		URecipe_FF_Prop_MarketStall::StaticClass(),
		SCUtilityClass,
		11.2f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_MarketStall_256.T_Icon_Prop_MarketStall_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_MarketStall_512.T_Icon_Prop_MarketStall_512"),
		TEXT("Desc_FF_Prop_MarketStall"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 10 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_CourtyardBench::StaticClass(),
		URecipe_FF_Prop_CourtyardBench::StaticClass(),
		SCUtilityClass,
		11.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CourtyardBench_256.T_Icon_Prop_CourtyardBench_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CourtyardBench_512.T_Icon_Prop_CourtyardBench_512"),
		TEXT("Desc_FF_Prop_CourtyardBench"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_GuildSignpost::StaticClass(),
		URecipe_FF_Prop_GuildSignpost::StaticClass(),
		SCUtilityClass,
		11.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildSignpost_256.T_Icon_Prop_GuildSignpost_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildSignpost_512.T_Icon_Prop_GuildSignpost_512"),
		TEXT("Desc_FF_Prop_GuildSignpost"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 5 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } });

	// Pack 2 — Quarry, Mine & Smithy Yard Pack
	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_OreStoneCart::StaticClass(),
		URecipe_FF_Prop_OreStoneCart::StaticClass(),
		SCUtilityClass,
		12.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OreStoneCart_256.T_Icon_Prop_OreStoneCart_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OreStoneCart_512.T_Icon_Prop_OreStoneCart_512"),
		TEXT("Desc_FF_Prop_OreStoneCart"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescStonePath, TEXT("Desc_Stone"), 8 }, { kDescOreIronPath, TEXT("Desc_OreIron"), 8 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_AnvilQuench::StaticClass(),
		URecipe_FF_Prop_AnvilQuench::StaticClass(),
		SCUtilityClass,
		12.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AnvilQuench_256.T_Icon_Prop_AnvilQuench_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AnvilQuench_512.T_Icon_Prop_AnvilQuench_512"),
		TEXT("Desc_FF_Prop_AnvilQuench"),
		{ { kDescIronPlatePath, TEXT("Desc_IronPlate"), 10 }, { kDescWoodPath, TEXT("Desc_Wood"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_FirewoodRack::StaticClass(),
		URecipe_FF_Prop_FirewoodRack::StaticClass(),
		SCUtilityClass,
		12.2f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_FirewoodRack_256.T_Icon_Prop_FirewoodRack_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_FirewoodRack_512.T_Icon_Prop_FirewoodRack_512"),
		TEXT("Desc_FF_Prop_FirewoodRack"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescWoodPath, TEXT("Desc_Wood"), 12 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_QuarryWinch::StaticClass(),
		URecipe_FF_Prop_QuarryWinch::StaticClass(),
		SCUtilityClass,
		12.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_QuarryWinch_256.T_Icon_Prop_QuarryWinch_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_QuarryWinch_512.T_Icon_Prop_QuarryWinch_512"),
		TEXT("Desc_FF_Prop_QuarryWinch"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 10 }, { kDescCementPath, TEXT("Desc_Cement"), 10 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 8 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_CoalBunker::StaticClass(),
		URecipe_FF_Prop_CoalBunker::StaticClass(),
		SCUtilityClass,
		12.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CoalBunker_256.T_Icon_Prop_CoalBunker_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CoalBunker_512.T_Icon_Prop_CoalBunker_512"),
		TEXT("Desc_FF_Prop_CoalBunker"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescCoalPath, TEXT("Desc_Coal"), 10 } });

	// Pack 3 — Guild Garrison & Training Yard Pack
	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_TrainingDummy::StaticClass(),
		URecipe_FF_Prop_TrainingDummy::StaticClass(),
		SCUtilityClass,
		13.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_TrainingDummy_256.T_Icon_Prop_TrainingDummy_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_TrainingDummy_512.T_Icon_Prop_TrainingDummy_512"),
		TEXT("Desc_FF_Prop_TrainingDummy"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 10 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_ArcheryTarget::StaticClass(),
		URecipe_FF_Prop_ArcheryTarget::StaticClass(),
		SCUtilityClass,
		13.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcheryTarget_256.T_Icon_Prop_ArcheryTarget_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcheryTarget_512.T_Icon_Prop_ArcheryTarget_512"),
		TEXT("Desc_FF_Prop_ArcheryTarget"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 12 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_WeaponRack::StaticClass(),
		URecipe_FF_Prop_WeaponRack::StaticClass(),
		SCUtilityClass,
		13.2f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WeaponRack_256.T_Icon_Prop_WeaponRack_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WeaponRack_512.T_Icon_Prop_WeaponRack_512"),
		TEXT("Desc_FF_Prop_WeaponRack"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 6 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_SentryBell::StaticClass(),
		URecipe_FF_Prop_SentryBell::StaticClass(),
		SCUtilityClass,
		13.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SentryBell_256.T_Icon_Prop_SentryBell_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SentryBell_512.T_Icon_Prop_SentryBell_512"),
		TEXT("Desc_FF_Prop_SentryBell"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 6 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_WallShield::StaticClass(),
		URecipe_FF_Prop_WallShield::StaticClass(),
		SCUtilityClass,
		13.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WallShield_256.T_Icon_Prop_WallShield_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WallShield_512.T_Icon_Prop_WallShield_512"),
		TEXT("Desc_FF_Prop_WallShield"),
		{ { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 }, { kDescPlanksPath, TEXT("TimberPlanks"), 4 } });

	// Pack 4 — Dragon Trophies & Sky-Hunter Relics Pack
	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_DragonHeadTrophy::StaticClass(),
		URecipe_FF_Prop_DragonHeadTrophy::StaticClass(),
		SCUtilityClass,
		14.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_256.T_Icon_Prop_DragonHeadTrophy_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_512.T_Icon_Prop_DragonHeadTrophy_512"),
		TEXT("Desc_FF_Prop_DragonHeadTrophy"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 6 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_DragonSkullPedestal::StaticClass(),
		URecipe_FF_Prop_DragonSkullPedestal::StaticClass(),
		SCUtilityClass,
		14.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonSkullPedestal_256.T_Icon_Prop_DragonSkullPedestal_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonSkullPedestal_512.T_Icon_Prop_DragonSkullPedestal_512"),
		TEXT("Desc_FF_Prop_DragonSkullPedestal"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 14 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 6 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_DragonClawUrn::StaticClass(),
		URecipe_FF_Prop_DragonClawUrn::StaticClass(),
		SCLightsClass,
		2.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonClawUrn_256.T_Icon_Prop_DragonClawUrn_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonClawUrn_512.T_Icon_Prop_DragonClawUrn_512"),
		TEXT("Desc_FF_Prop_DragonClawUrn"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 8 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_SkySpyglass::StaticClass(),
		URecipe_FF_Prop_SkySpyglass::StaticClass(),
		SCUtilityClass,
		14.3f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SkySpyglass_256.T_Icon_Prop_SkySpyglass_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SkySpyglass_512.T_Icon_Prop_SkySpyglass_512"),
		TEXT("Desc_FF_Prop_SkySpyglass"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 8 }, { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_DragonTapestry::StaticClass(),
		URecipe_FF_Prop_DragonTapestry::StaticClass(),
		SCUtilityClass,
		14.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonTapestry_256.T_Icon_Prop_DragonTapestry_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonTapestry_512.T_Icon_Prop_DragonTapestry_512"),
		TEXT("Desc_FF_Prop_DragonTapestry"),
		{ { kDescLeavesPath, TEXT("Desc_Leaves"), 12 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 2 } });

	// Pack 5 — Alchemist's Sanctum & Arcane Study Pack
	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_PotionCabinet::StaticClass(),
		URecipe_FF_Prop_PotionCabinet::StaticClass(),
		SCUtilityClass,
		15.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_PotionCabinet_256.T_Icon_Prop_PotionCabinet_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_PotionCabinet_512.T_Icon_Prop_PotionCabinet_512"),
		TEXT("Desc_FF_Prop_PotionCabinet"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 6 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 8 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_GrimoireLectern::StaticClass(),
		URecipe_FF_Prop_GrimoireLectern::StaticClass(),
		SCLightsClass,
		2.4f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GrimoireLectern_256.T_Icon_Prop_GrimoireLectern_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GrimoireLectern_512.T_Icon_Prop_GrimoireLectern_512"),
		TEXT("Desc_FF_Prop_GrimoireLectern"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 4 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_CelestialOrrery::StaticClass(),
		URecipe_FF_Prop_CelestialOrrery::StaticClass(),
		SCLightsClass,
		2.5f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CelestialOrrery_256.T_Icon_Prop_CelestialOrrery_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CelestialOrrery_512.T_Icon_Prop_CelestialOrrery_512"),
		TEXT("Desc_FF_Prop_CelestialOrrery"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 8 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 12 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 6 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_ArcaneCrystalPlinth::StaticClass(),
		URecipe_FF_Prop_ArcaneCrystalPlinth::StaticClass(),
		SCLightsClass,
		2.6f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcaneCrystalPlinth_256.T_Icon_Prop_ArcaneCrystalPlinth_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcaneCrystalPlinth_512.T_Icon_Prop_ArcaneCrystalPlinth_512"),
		TEXT("Desc_FF_Prop_ArcaneCrystalPlinth"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 10 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 } });

	ConfigureDecorDescAndRecipe(
		UDesc_FF_Prop_AlchemicalCauldron::StaticClass(),
		URecipe_FF_Prop_AlchemicalCauldron::StaticClass(),
		SCLightsClass,
		2.7f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AlchemicalCauldron_256.T_Icon_Prop_AlchemicalCauldron_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AlchemicalCauldron_512.T_Icon_Prop_AlchemicalCauldron_512"),
		TEXT("Desc_FF_Prop_AlchemicalCauldron"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 8 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 10 }, { kDescPlanksPath, TEXT("TimberPlanks"), 6 }, { kDescLeavesPath, TEXT("Desc_Leaves"), 6 } });

	// Fortress Drawbridges Pack — routed into Transportation -> Vehicle Paths right next to the 5 Vehicle Paths
	UClass* SCVehiclePathsClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Transport/SC_VehiclePaths.SC_VehiclePaths_C"),
		TEXT("SC_VehiclePaths"));
	UClass* BCVehiclePathsClass = nullptr;
	if (UClass* VehiclePathDescCls = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Desc_VehiclePath_Universal.Desc_VehiclePath_Universal_C"),
		TEXT("Desc_VehiclePath_Universal")))
	{
		if (const UFGBuildDescriptor* PathDescCDO = Cast<UFGBuildDescriptor>(VehiclePathDescCls->GetDefaultObject()))
		{
			BCVehiclePathsClass = PathDescCDO->mCategory;
			if (!SCVehiclePathsClass && PathDescCDO->mSubCategories.Num() > 0)
			{
				SCVehiclePathsClass = PathDescCDO->mSubCategories[0];
			}
		}
	}
	auto ConfigureDrawbridgeDescAndRecipe = [&](
		UClass* DescCls,
		UClass* RecipeCls,
		float PriorityVal,
		const TCHAR* Icon256Path,
		const TCHAR* Icon512Path,
		const TCHAR* IconLabel,
		std::initializer_list<FRecipeIngredientSpec> Costs)
	{
		ConfigureDecorDescAndRecipe(DescCls, RecipeCls, SCVehiclePathsClass ? SCVehiclePathsClass : SCUtilityClass, PriorityVal, Icon256Path, Icon512Path, IconLabel, Costs);
		if (UFGBuildDescriptor* DescCDO = DescCls ? Cast<UFGBuildDescriptor>(DescCls->GetDefaultObject()) : nullptr)
		{
			if (BCVehiclePathsClass && BCVehiclePathsClass->IsChildOf(UFGCategory::StaticClass()))
			{
				DescCDO->mCategory = BCVehiclePathsClass;
			}
			else if (SCVehiclePathsClass)
			{
				// Vanilla Vehicle Paths leave mCategory null and resolve Transportation from SC_VehiclePaths
				DescCDO->mCategory = nullptr;
			}
		}
	};

	ConfigureDrawbridgeDescAndRecipe(
		UDesc_FF_WoodDrawbridge::StaticClass(),
		URecipe_FF_WoodDrawbridge::StaticClass(),
		105.0f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WoodDrawbridge_256.T_Icon_WoodDrawbridge_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WoodDrawbridge_512.T_Icon_WoodDrawbridge_512"),
		TEXT("Desc_FF_WoodDrawbridge"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 24 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 12 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 8 } });

	ConfigureDrawbridgeDescAndRecipe(
		UDesc_FF_StoneDrawbridge::StaticClass(),
		URecipe_FF_StoneDrawbridge::StaticClass(),
		105.1f,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneDrawbridge_256.T_Icon_StoneDrawbridge_256"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneDrawbridge_512.T_Icon_StoneDrawbridge_512"),
		TEXT("Desc_FF_StoneDrawbridge"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 24 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 16 }, { kDescPlanksPath, TEXT("TimberPlanks"), 12 }, { kDescRotorPath, TEXT("Desc_Rotor"), 8 } });

	// Tier 6 Grand Railway Bascule Drawbridge — routed into Transportation -> Railway alongside Runed Rail Track
	UClass* SCTrainsClass = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/BuildCategories/Sub_Transport/SC_Trains.SC_Trains_C"),
		TEXT("SC_Trains"));
	UClass* BCTransportClass = nullptr;
	if (UClass* RailTrackDescCls = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Desc_RailroadTrack.Desc_RailroadTrack_C"),
		TEXT("Desc_RailroadTrack")))
	{
		if (const UFGBuildDescriptor* RailDescCDO = Cast<UFGBuildDescriptor>(RailTrackDescCls->GetDefaultObject()))
		{
			BCTransportClass = RailDescCDO->mCategory;
			if (!SCTrainsClass && RailDescCDO->mSubCategories.Num() > 0)
			{
				SCTrainsClass = RailDescCDO->mSubCategories[0];
			}
		}
	}
	ConfigureDecorDescAndRecipe(
		UDesc_FF_RailDrawbridge::StaticClass(),
		URecipe_FF_RailDrawbridge::StaticClass(),
		SCTrainsClass ? SCTrainsClass : SCUtilityClass,
		14.0f,
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RailDrawbridge_256.T_Icon_RailDrawbridge_256"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RailDrawbridge_512.T_Icon_RailDrawbridge_512"),
		TEXT("Desc_FF_RailDrawbridge"),
		{
			{ kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 16 },
			{ kDescSteelPipePath, TEXT("Desc_SteelPipe"), 16 },
			{ kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 8 },
			{ kDescCementPath, TEXT("Desc_Cement"), 24 },
			{ kDescMotorPath, TEXT("Desc_Motor"), 4 }
		});
	if (UFGBuildDescriptor* RailBridgeDescCDO = GetMutableDefault<UDesc_FF_RailDrawbridge>())
	{
		if (BCTransportClass && BCTransportClass->IsChildOf(UFGCategory::StaticClass()))
		{
			RailBridgeDescCDO->mCategory = BCTransportClass;
		}
		else if (SCTrainsClass)
		{
			RailBridgeDescCDO->mCategory = nullptr;
		}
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
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLogs_256.T_Icon_TimberLogs_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLogs_512.T_Icon_TimberLogs_512"),
		  TEXT("Desc_Wood") },
		{ kDescLeavesPath, TEXT("Brushwood & Herbs"), TEXT("Brush"),
		  TEXT("Dry twigs, forest leaves, and kindling gathered by hand to stoke campfires and hearths."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_BrushwoodHerbs.SM_FF_BrushwoodHerbs"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_BrushwoodHerbs_256.T_Icon_BrushwoodHerbs_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_BrushwoodHerbs_512.T_Icon_BrushwoodHerbs_512"),
		  TEXT("Desc_Leaves") },
		{ kDescStonePath, TEXT("Rough Fieldstone"), TEXT("Fieldstone"),
		  TEXT("Quarried limestone boulders chipped from surface veins. Dressed into Cut Stone blocks for kilns and masonry."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_RoughFieldstone.SM_FF_RoughFieldstone"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_RoughFieldstone_256.T_Icon_RoughFieldstone_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_RoughFieldstone_512.T_Icon_RoughFieldstone_512"),
		  TEXT("Desc_Stone") },
		{ kDescOreIronPath, TEXT("Bog Iron"), TEXT("Bog Iron"),
		  TEXT("Dark rust-rich bog iron dug from shallow veins, ready for reduction inside a Stone Bloomery."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_BogIronOre.SM_FF_BogIronOre"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_BogIronOre_256.T_Icon_BogIronOre_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_BogIronOre_512.T_Icon_BogIronOre_512"),
		  TEXT("Desc_OreIron") },
		{ kDescOreCopperPath, TEXT("Malachite"), TEXT("Malachite"),
		  TEXT("Banded green malachite mineral smelted into ductile copper and brass fittings."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_MalachiteCopperOre.SM_FF_MalachiteCopperOre"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_MalachiteCopperOre_256.T_Icon_MalachiteCopperOre_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_MalachiteCopperOre_512.T_Icon_MalachiteCopperOre_512"),
		  TEXT("Desc_OreCopper") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/HUBParts/Desc_HUBParts.Desc_HUBParts_C"), TEXT("Keep Foundation Kit"), TEXT("Keep Kit"),
		  TEXT("Reclaimed keystone timbers and guild charter hardware salvaged from the Arrival Vessel to raise The Keep."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TheKeep_HUB_256.T_Icon_TheKeep_HUB_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TheKeep_HUB_512.T_Icon_TheKeep_HUB_512"),
		  TEXT("Desc_HUBParts") },
		{ kDescCementPath, TEXT("Cut Stone"), TEXT("Cut Stone"),
		  TEXT("Hand-dressed ashlar stone blocks fitted with iron lifting cramps. Essential for stone bloomeries, augers, and masonry foundations."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CutStone.SM_FF_CutStone"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CutStone_256.T_Icon_CutStone_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CutStone_512.T_Icon_CutStone_512"),
		  TEXT("Desc_Cement") },
		{ kDescIronIngotPath, TEXT("Crude Wrought Iron"), TEXT("Iron Bar"),
		  TEXT("Poured and hammered pig-iron bloom bars drawn from a Stone Bloomery. Forged into plates and fittings."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WroughtIronIngot.SM_FF_WroughtIronIngot"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WroughtIronIngot_256.T_Icon_WroughtIronIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WroughtIronIngot_512.T_Icon_WroughtIronIngot_512"),
		  TEXT("Desc_IronIngot") },
		{ kDescIronPlatePath, TEXT("Wrought Iron Plate"), TEXT("Iron Plate"),
		  TEXT("Hammer-flattened riveted iron plate used for kiln armoring, hoppers, and heavy timber braces."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WroughtIronPlate.SM_FF_WroughtIronPlate"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WroughtIronPlate_256.T_Icon_WroughtIronPlate_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WroughtIronPlate_512.T_Icon_WroughtIronPlate_512"),
		  TEXT("Desc_IronPlate") },
		{ kDescIronRodPath, TEXT("Iron Fittings"), TEXT("Fittings"),
		  TEXT("Collared tie-rods, lock-nuts, and eye-bolts forged to join medieval timber frames and stonework."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_IronFittings.SM_FF_IronFittings"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_IronFittings_256.T_Icon_IronFittings_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_IronFittings_512.T_Icon_IronFittings_512"),
		  TEXT("Desc_IronRod") },
		{ kDescIronScrewPath, TEXT("Iron Rivets & Bolts"), TEXT("Rivets"),
		  TEXT("Small hammered iron rivets, pins, and threaded bolts used in precision timber joinery and mechanisms."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_IronRivets.SM_FF_IronRivets"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_IronRivets_256.T_Icon_IronRivets_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_IronRivets_512.T_Icon_IronRivets_512"),
		  TEXT("Desc_IronScrew") },
		{ kDescCopperIngotPath, TEXT("Smelted Copper Bar"), TEXT("Copper Bar"),
		  TEXT("Purified reddish copper bar cast for drawing wire, boiler piping, and bronze alloys."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CopperIngot.SM_FF_CopperIngot"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CopperIngot_256.T_Icon_CopperIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CopperIngot_512.T_Icon_CopperIngot_512"),
		  TEXT("Desc_CopperIngot") },
		{ kDescWirePath, TEXT("Drawn Copper Wire"), TEXT("Wire"),
		  TEXT("Hammer-drawn conductive copper strand wound into coils for galvanic and arcane conduits."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_CopperWire.SM_FF_CopperWire"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CopperWire_256.T_Icon_CopperWire_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CopperWire_512.T_Icon_CopperWire_512"),
		  TEXT("Desc_Wire") },
		{ kDescCablePath, TEXT("Insulated Conduit Braid"), TEXT("Braid"),
		  TEXT("Tarred hemp and braided copper cordage rated for high-load power trunks and workshops."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_ConduitBraid.SM_FF_ConduitBraid"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ConduitBraid_256.T_Icon_ConduitBraid_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ConduitBraid_512.T_Icon_ConduitBraid_512"),
		  TEXT("Desc_Cable") },
		{ kDescPortableMinerPath, TEXT("Hand Dredge Rig"), TEXT("Dredge"),
		  TEXT("Portable oak tripod auger for small-scale manual extraction over surface ore veins."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_HandDredgeRig_Item.SM_FF_HandDredgeRig_Item"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HandDredgeRig_256.T_Icon_HandDredgeRig_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HandDredgeRig_512.T_Icon_HandDredgeRig_512"),
		  TEXT("PortableMiner") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/BuildGun/BP_EquipmentDescriptorBuildGun.BP_EquipmentDescriptorBuildGun_C"),
		  TEXT("Architect's Staff"), TEXT("Staff"),
		  TEXT("Brass-and-oak drafting scepter tipped with an ember focus crystal for raising workshops and dismantling structures."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ArchitectsStaff_256.T_Icon_ArchitectsStaff_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ArchitectsStaff_512.T_Icon_ArchitectsStaff_512"),
		  TEXT("BuildGunDescriptor") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/ShockShank/BP_EquipmentDescriptorShockShank.BP_EquipmentDescriptorShockShank_C"),
		  TEXT("Warding Rod"), TEXT("Ward"),
		  TEXT("Compact forged-iron warding dagger bound in stitched leather and etched with spark-runes for fending off hostile frontier beasts."),
		  TEXT("/FantisFactory/Tier00/Items/SM_FF_WardingRod_Item.SM_FF_WardingRod_Item"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WardingRod_256.T_Icon_WardingRod_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WardingRod_512.T_Icon_WardingRod_512"),
		  TEXT("ShockShankDescriptor") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Default.MaterialDesc_Foundation_Default_C"),
		  TEXT("Timber-Framed"), TEXT("Timber"),
		  TEXT("Warm oak framing and dressed fieldstone masonry platform finish."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Orange.MaterialDesc_Wall_Orange_C"),
		  TEXT("Timber & Plaster"), TEXT("Plaster"),
		  TEXT("Medieval half-timbered oak posts inlaid over whitewashed wattle plaster."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_256.T_Icon_TimberWall_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("MaterialDesc_Wall_Orange") },
		{ kDescCoalPath, TEXT("Anthracite Coal"), TEXT("Coal"),
		  TEXT("Dense jet-black fossil fuel and kiln charcoal burned for high-heat metallurgy, alchemy, and guild kilns."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_AnthraciteCoal.SM_FF_AnthraciteCoal"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_AnthraciteCoal_256.T_Icon_AnthraciteCoal_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_AnthraciteCoal_512.T_Icon_AnthraciteCoal_512"),
		  TEXT("Desc_Coal") },
		{ kDescRotorPath, TEXT("Iron Gear"), TEXT("Gear"),
		  TEXT("Precision-forged wrought-iron spur gear with keyed steel hub for heavy catapults, presses, and belt drives."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_IronGear.SM_FF_IronGear"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronGear_256.T_Icon_IronGear_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("Desc_Rotor") },
		{ kDescReinforcedPlatePath, TEXT("Riveted Iron Plate"), TEXT("Riveted Plate"),
		  TEXT("Heavy double-layered wrought-iron plate fastened with forged iron rivets for Mk.2 roller tracks, load frames, and heavy machinery."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_RivetedIronPlate.SM_FF_RivetedIronPlate"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_RivetedIronPlate_256.T_Icon_RivetedIronPlate_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_RivetedIronPlate_512.T_Icon_RivetedIronPlate_512"),
		  TEXT("Desc_IronPlateReinforced") },
		{ kDescModularFramePath, TEXT("Dressed Stone Frame"), TEXT("Stone Frame"),
		  TEXT("Cut ashlar stone core encased in riveted iron girders with a forged hoist ring for monumental stonework."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_DressedStoneFrame.SM_FF_DressedStoneFrame"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFrame_256.T_Icon_DressedStoneFrame_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFrame_512.T_Icon_DressedStoneFrame_512"),
		  TEXT("Desc_ModularFrame") },
		{ kDescCopperSheetPath, TEXT("Hammered Copper Sheet"), TEXT("Copper Sheet"),
		  TEXT("Planished copper plating strapped in wrought iron for roofing, boiler jackets, and insulator crowns."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_CopperSheet.SM_FF_CopperSheet"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CopperSheet_256.T_Icon_CopperSheet_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CopperSheet_512.T_Icon_CopperSheet_512"),
		  TEXT("Desc_CopperSheet") },
		{ kDescBiofuelPath, TEXT("Pressed Kindling"), TEXT("Kindling"),
		  TEXT("Tightly bound bale of golden straw and seasoned kindling logs formulated for steady Hearth Burner combustion."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_PressedKindling.SM_FF_PressedKindling"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_PressedKindling_256.T_Icon_PressedKindling_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_PressedKindling_512.T_Icon_PressedKindling_512"),
		  TEXT("Desc_Biofuel") },
		{ kDescPhase1PartPath, TEXT("Clockwork Framing"), TEXT("Clockwork"),
		  TEXT("Oak structural cube braced with iron caps housing an internal brass clockwork gear train for the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_ClockworkFraming.SM_FF_ClockworkFraming"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_ClockworkFraming_256.T_Icon_ClockworkFraming_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_ClockworkFraming_512.T_Icon_ClockworkFraming_512"),
		  TEXT("Desc_SpaceElevatorPart_1") },
		{ kDescCouponPath, TEXT("Guild Writ"), TEXT("Writ"),
		  TEXT("Sealed parchment charter issued by the Guild Tribute Kiln, redeemable for blueprints and stonework at the Quartermaster Stall."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_GuildWrit.SM_FF_GuildWrit"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildWrit_256.T_Icon_GuildWrit_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildWrit_512.T_Icon_GuildWrit_512"),
		  TEXT("Desc_ResourceSinkCoupon") },
		{ kDescBiomassPath, TEXT("Mulched Biomass"), TEXT("Mulch"),
		  TEXT("Shredded woodchips, dried herbs, and organic chaff packed for efficient Hearth Burner firing or pressing into Kindling bales."),
		  TEXT("/FantisFactory/Tier02/Items/SM_FF_MulchedBiomass.SM_FF_MulchedBiomass"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_MulchedBiomass_256.T_Icon_MulchedBiomass_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_MulchedBiomass_512.T_Icon_MulchedBiomass_512"),
		  TEXT("Desc_GenericBiomass") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerLine/Desc_PowerLine.Desc_PowerLine_C"),
		  TEXT("Conduit Line"), TEXT("Conduit"),
		  TEXT("Tarred hemp and braided copper transmission line linking lantern posts, windmills, and workshops."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ConduitBraid_256.T_Icon_ConduitBraid_256"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ConduitBraid_512.T_Icon_ConduitBraid_512"),
		  TEXT("Desc_PowerLine") },
		{ TEXT("/Game/FactoryGame/Equipment/Chainsaw/Desc_Chainsaw.Desc_Chainsaw_C"),
		  TEXT("Steam-Driven Timber Saw"), TEXT("Timber Saw"),
		  TEXT("Boiler-plate steampunk mechanical blade for rapid, wide-area forest clearing."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_SteamTimberSaw_Item.SM_FF_SteamTimberSaw_Item"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTimberSaw_256.T_Icon_SteamTimberSaw_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTimberSaw_512.T_Icon_SteamTimberSaw_512"),
		  TEXT("Desc_Chainsaw") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/Desc_Tractor.Desc_Tractor_C"),
		  TEXT("Steam Coach"), TEXT("Coach"),
		  TEXT("Steam-traction iron-shod overland coach built for long-range bulk haulage between outposts and Coach Depots."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamCoach_256.T_Icon_SteamCoach_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamCoach_512.T_Icon_SteamCoach_512"),
		  TEXT("Desc_Tractor") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Desc_TruckStation.Desc_TruckStation_C"),
		  TEXT("Coach Depot"), TEXT("Depot"),
		  TEXT("Timber-and-brick overland freight depot engineered to load, unload, and fuel motorized Steam Coaches and heavy freight wagons."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"),
		  TEXT("Desc_TruckStation") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Concrete.MaterialDesc_Foundation_Concrete_C"),
		  TEXT("Dressed Stone Masonry"), TEXT("Dressed Stone"),
		  TEXT("Precision-cut limestone ashlar pavers with chiseled bevel joints and iron corner cramps."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Concrete.MaterialDesc_Wall_Concrete_C"),
		  TEXT("Dressed Stone Wall"), TEXT("Stone Wall"),
		  TEXT("Coursed fortress limestone wall masonry pointed with lime mortar and iron tie cramps."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"),
		  TEXT("MaterialDesc_Wall_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Ficsit.MaterialDesc_Roof_Ficsit_C"),
		  TEXT("Timber & Slate Roof"), TEXT("Slate Roof"),
		  TEXT("Hand-split dark basalt slate courses framed in warm oak rafters and brass eave gutters."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_256.T_Icon_TimberRoof_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_512.T_Icon_TimberRoof_2m_512"),
		  TEXT("MaterialDesc_Roof_Ficsit") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Tar.MaterialDesc_Roof_Tar_C"),
		  TEXT("Thatched Straw Roof"), TEXT("Thatched"),
		  TEXT("Hand-combed golden reed thatch bound tightly in overlapping weather-shedding courses over warm oak rafters."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_256.T_Icon_ThatchRoof_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_512.T_Icon_ThatchRoof_2m_512"),
		  TEXT("MaterialDesc_Roof_Tar") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Asphalt.MaterialDesc_Foundation_Asphalt_C"),
		  TEXT("Basalt Cobblestone"), TEXT("Cobble"),
		  TEXT("Heavy dark basalt cobble pavers set in mossy mortar with riveted wrought-iron corner brackets."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_256.T_Icon_CobbleFoundation_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_512.T_Icon_CobbleFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Asphalt") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_GripMetal.MaterialDesc_Foundation_GripMetal_C"),
		  TEXT("Riveted Iron Decking"), TEXT("Iron Deck"),
		  TEXT("Diamond-tread forged iron deck plating framed in riveted structural steel girders and brass dado bands."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_256.T_Icon_IronDeckFoundation_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_512.T_Icon_IronDeckFoundation_512"),
		  TEXT("MaterialDesc_Foundation_GripMetal") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_PolishedConcrete.MaterialDesc_Foundation_PolishedConcrete_C"),
		  TEXT("Burnished Marble Flagstone"), TEXT("Marble"),
		  TEXT("Honed palace marble flagstone slabs veined in smoky grey and bordered by gilded brass trim."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_256.T_Icon_MarbleFoundation_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_512.T_Icon_MarbleFoundation_512"),
		  TEXT("MaterialDesc_Foundation_PolishedConcrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Glass.MaterialDesc_Foundation_Glass_C"),
		  TEXT("Leaded Crystal Skylight"), TEXT("Skylight"),
		  TEXT("Transmissive beveled crystal floor panes leaded into a heavy wrought-iron grid frame."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SkylightFoundation_256.T_Icon_SkylightFoundation_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SkylightFoundation_512.T_Icon_SkylightFoundation_512"),
		  TEXT("MaterialDesc_Foundation_Glass") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Steel.MaterialDesc_Wall_Steel_C"),
		  TEXT("Iron-Clad Bastion Wall"), TEXT("Iron Wall"),
		  TEXT("Lap-riveted wrought-iron bastion armor plates reinforced with vertical pilasters and forged coping."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_256.T_Icon_IronBastionWall_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_512.T_Icon_IronBastionWall_512"),
		  TEXT("MaterialDesc_Wall_Steel") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Glass.MaterialDesc_Wall_Glass_C"),
		  TEXT("Leaded Casement Wall"), TEXT("Casement"),
		  TEXT("Tall arched oak-and-iron window mullions housing leaded crystal panes for bright workshop halls."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Timber_01_256.T_Icon_Window_Timber_01_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Timber_01_512.T_Icon_Window_Timber_01_512"),
		  TEXT("MaterialDesc_Wall_Glass") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Metal.MaterialDesc_Roof_Metal_C"),
		  TEXT("Patina Copper Roof"), TEXT("Copper Roof"),
		  TEXT("Standing-seam sheet copper roofing weathered with natural verdigris patina over oak rafters and brass eaves."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_256.T_Icon_CopperRoof_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_512.T_Icon_CopperRoof_512"),
		  TEXT("MaterialDesc_Roof_Metal") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Glass.MaterialDesc_Roof_Glass_C"),
		  TEXT("Leaded Conservatory Roof"), TEXT("Glass Roof"),
		  TEXT("Crystal greenhouse skylight panes set in leaded wrought-iron rafters with brass ridge finials."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_256.T_Icon_ConservatoryRoof_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_512.T_Icon_ConservatoryRoof_2m_512"),
		  TEXT("MaterialDesc_Roof_Glass") },
		{ kDescWaterPath, TEXT("Pure Spring Water"), TEXT("Spring Water"),
		  TEXT("Cool subterranean and river spring water raised by Waterwheel Pumps for steam boilers and alchemical vats."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SpringWater_256.T_Icon_SpringWater_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SpringWater_512.T_Icon_SpringWater_512"),
		  TEXT("Desc_Water") },
		{ kDescSteelIngotPath, TEXT("Crucible Steel Ingot"), TEXT("Steel Bar"),
		  TEXT("High-carbon crucible steel smelted from Bog Iron and Anthracite Coal inside a Brass Foundry."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_CrucibleSteelIngot.SM_FF_CrucibleSteelIngot"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CrucibleSteelIngot_256.T_Icon_CrucibleSteelIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CrucibleSteelIngot_512.T_Icon_CrucibleSteelIngot_512"),
		  TEXT("Desc_SteelIngot") },
		{ kDescSteelBeamPath, TEXT("Steel Girder"), TEXT("Girder"),
		  TEXT("Riveted crucible steel I-beam girder bearing fortress trusses, crane gantries, and heavy machinery."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_SteelGirder.SM_FF_SteelGirder"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteelGirder_256.T_Icon_SteelGirder_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteelGirder_512.T_Icon_SteelGirder_512"),
		  TEXT("Desc_SteelPlate") },
		{ kDescSteelPipePath, TEXT("Brass Tubing"), TEXT("Brass Tube"),
		  TEXT("Seamless drawn brass pressure conduit forged from Brass Ingots for steam linkages and heavy framing."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_BrassTubing.SM_FF_BrassTubing"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassTubing_256.T_Icon_BrassTubing_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassTubing_512.T_Icon_BrassTubing_512"),
		  TEXT("Desc_SteelPipe") },
		{ kDescPhase2PartPath, TEXT("Spire Framing Truss"), TEXT("Spire Truss"),
		  TEXT("Heavy crucible-steel and dressed-stone latticework required to elevate the Spire of Ascension into its alchemical age."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_SpireFramingTruss.SM_FF_SpireFramingTruss"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SpireFramingTruss_256.T_Icon_SpireFramingTruss_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SpireFramingTruss_512.T_Icon_SpireFramingTruss_512"),
		  TEXT("Desc_SpaceElevatorPart_2") },
		{ kDescSulfurPath, TEXT("Brimstone Ore"), TEXT("Brimstone"),
		  TEXT("Vibrant crystalline sulfur chunk prized by alchemists for blasting powder and volatile catalytics."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_BrimstoneOre.SM_FF_BrimstoneOre"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrimstoneOre_256.T_Icon_BrimstoneOre_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrimstoneOre_512.T_Icon_BrimstoneOre_512"),
		  TEXT("Desc_Sulfur") },
		{ kDescOreGoldPath, TEXT("Sun-Gold Ore"), TEXT("Sun-Gold"),
		  TEXT("Lustrous gold-veined quartz ore resonant with astral current for precision clockwork conduits."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldOre.SM_FF_SunGoldOre"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldOre_256.T_Icon_SunGoldOre_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldOre_512.T_Icon_SunGoldOre_512"),
		  TEXT("Desc_OreGold") },
		{ kDescGoldIngotPath, TEXT("Sun-Gold Ingot"), TEXT("Sun-Gold Bar"),
		  TEXT("Refined radiant Sun-Gold bullion cast for arcane coils, lightning pylons, and grand escapements."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldIngot.SM_FF_SunGoldIngot"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldIngot_256.T_Icon_SunGoldIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldIngot_512.T_Icon_SunGoldIngot_512"),
		  TEXT("Desc_GoldIngot") },
		{ kDescHighSpeedWirePath, TEXT("Sun-Gold Wire"), TEXT("Sun-Gold Wire"),
		  TEXT("Ultra-fine conductive Sun-Gold filament spool used to wind cogitators, capacitors, and conjuring runes."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_SunGoldWire.SM_FF_SunGoldWire"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_256.T_Icon_SunGoldWire_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_512.T_Icon_SunGoldWire_512"),
		  TEXT("Desc_HighSpeedWire") },
		{ kDescGunpowderPath, TEXT("Blasting Powder"), TEXT("Powder"),
		  TEXT("Stabilized alchemical charge compounded from Brimstone Ore and Anthracite Coal."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_BlastingPowder.SM_FF_BlastingPowder"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("Desc_Gunpowder") },
		{ kDescSteelPlateReinforcedPath, TEXT("Mortared Steel Beam"), TEXT("Mortared Beam"),
		  TEXT("Crucible-steel structural beam jacketed in kiln-cured dressed stone for deep mines and grand spans."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_MortaredSteelBeam.SM_FF_MortaredSteelBeam"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_MortaredSteelBeam_256.T_Icon_MortaredSteelBeam_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_MortaredSteelBeam_512.T_Icon_MortaredSteelBeam_512"),
		  TEXT("Desc_SteelPlateReinforced") },
		{ kDescStatorPath, TEXT("Mainspring Drum"), TEXT("Mainspring"),
		  TEXT("Tightly coiled clockwork mainspring barrel wound with copper field coils inside a cast brass housing."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_MainspringDrum.SM_FF_MainspringDrum"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_MainspringDrum_256.T_Icon_MainspringDrum_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_MainspringDrum_512.T_Icon_MainspringDrum_512"),
		  TEXT("Desc_Stator") },
		{ kDescMotorPath, TEXT("Clockwork Escapement"), TEXT("Escapement"),
		  TEXT("Synchronized brass balance-wheel and spur-gear escapement assembly driving heavy automatons."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_ClockworkEscapement.SM_FF_ClockworkEscapement"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkEscapement_256.T_Icon_ClockworkEscapement_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkEscapement_512.T_Icon_ClockworkEscapement_512"),
		  TEXT("Desc_Motor") },
		{ kDescCircuitBoardPath, TEXT("Clockwork Cogitator"), TEXT("Cogitator"),
		  TEXT("Precision mechanical computing slate etched with Sun-Gold traces over riveted Boiler Plate."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_ClockworkCogitator.SM_FF_ClockworkCogitator"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkCogitator_256.T_Icon_ClockworkCogitator_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkCogitator_512.T_Icon_ClockworkCogitator_512"),
		  TEXT("Desc_CircuitBoard") },
		{ kDescPhase3PartPath, TEXT("Astral Astrolabe"), TEXT("Astrolabe"),
		  TEXT("Gyroscopic brass-and-arcane-crystal celestial instrument crowning Phase 2/3 elevation of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_AstralAstrolabe.SM_FF_AstralAstrolabe"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AstralAstrolabe_256.T_Icon_AstralAstrolabe_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AstralAstrolabe_512.T_Icon_AstralAstrolabe_512"),
		  TEXT("Desc_SpaceElevatorPart_3") },
		{ kDescModularFrameHeavyPath, TEXT("Guild Trussing"), TEXT("Guild Truss"),
		  TEXT("Heavy quadruple-braced steel and brass space-frame truss forged inside the Clockwork Grand Assembler."),
		  TEXT("/FantisFactory/Tier04/Items/SM_FF_GuildTrussing.SM_FF_GuildTrussing"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_GuildTrussing_256.T_Icon_GuildTrussing_256"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_GuildTrussing_512.T_Icon_GuildTrussing_512"),
		  TEXT("Desc_ModularFrameHeavy") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/CrashSites/Desc_HardDrive.Desc_HardDrive_C"),
		  TEXT("Runic Cipher-Slate"), TEXT("Cipher-Slate"),
		  TEXT("Ancient basalt-and-brass guild rune-tablet salvaged from fallen Arrival Vessels. Decipher inside the Scholar's Study to recover alternate workshop formulas and satchel expansions."),
		  TEXT("/FantisFactory/Tier01/Items/SM_FF_RunicCipherSlate.SM_FF_RunicCipherSlate"),
		  TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_RunicCipherSlate_256.T_Icon_RunicCipherSlate_256"),
		  TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_RunicCipherSlate_512.T_Icon_RunicCipherSlate_512"),
		  TEXT("Desc_HardDrive") },
		// Scholar's Study (MAM) Tier 0-4 Items (Wave 2)
		{ TEXT("/Game/FactoryGame/Resource/RawResources/RawQuartz/Desc_RawQuartz.Desc_RawQuartz_C"),
		  TEXT("Raw Quartz"), TEXT("Quartz"),
		  TEXT("Pale hexagonal crystalline vein clusters quarried from resonant stone outcrops. Ground into Silica or facetted into Quartz Crystals."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_RawQuartz.SM_FF_RawQuartz"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RawQuartz_256.T_Icon_RawQuartz_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RawQuartz_512.T_Icon_RawQuartz_512"),
		  TEXT("Desc_RawQuartz") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/QuartzCrystal/Desc_QuartzCrystal.Desc_QuartzCrystal_C"),
		  TEXT("Quartz Crystal"), TEXT("Q-Crystal"),
		  TEXT("Optically clear cut quartz prism bound in brass end-caps for arcane harmonic tuning and resonant guild instrumentation."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_QuartzCrystal.SM_FF_QuartzCrystal"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_256.T_Icon_QuartzCrystal_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_512.T_Icon_QuartzCrystal_512"),
		  TEXT("Desc_QuartzCrystal") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Silica/Desc_Silica.Desc_Silica_C"),
		  TEXT("Silica"), TEXT("Silica"),
		  TEXT("Finely milled snow-white mineral sand stored in timber-staved powder sacks for stained-glass smelting, crystal work, and kiln fluxes."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_Silica.SM_FF_Silica"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Silica_256.T_Icon_Silica_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Silica_512.T_Icon_Silica_512"),
		  TEXT("Desc_Silica") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CrystalOscillator/Desc_CrystalOscillator.Desc_CrystalOscillator_C"),
		  TEXT("Crystal Oscillator"), TEXT("Oscillator"),
		  TEXT("Mahogany-housed resonant quartz pendulum in a gimbaled brass tuning ring. Synchronizes arcane signal conduits and relic compasses."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_CrystalOscillator.SM_FF_CrystalOscillator"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_256.T_Icon_CrystalOscillator_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_512.T_Icon_CrystalOscillator_512"),
		  TEXT("Desc_CrystalOscillator") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CompactedCoal/Desc_CompactedCoal.Desc_CompactedCoal_C"),
		  TEXT("Compacted Coal"), TEXT("Comp. Coal"),
		  TEXT("Iron-strapped briquette of hard kiln-coal milled with brimstone dust for hotter furnace drafts and alchemical blasting charges."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_CompactedCoal.SM_FF_CompactedCoal"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_256.T_Icon_CompactedCoal_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_512.T_Icon_CompactedCoal_512"),
		  TEXT("Desc_CompactedCoal") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CircuitBoardHighSpeed/Desc_CircuitBoardHighSpeed.Desc_CircuitBoardHighSpeed_C"),
		  TEXT("Runic Limiter"), TEXT("Limiter"),
		  TEXT("Inlaid slate rune-tablet wound with fine Sun-Gold coils to govern high-throughput sorting gates and arcane switchgear."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_RunicLimiter.SM_FF_RunicLimiter"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicLimiter_256.T_Icon_RunicLimiter_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicLimiter_512.T_Icon_RunicLimiter_512"),
		  TEXT("Desc_CircuitBoardHighSpeed") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Crystal/Desc_CrystalShard.Desc_CrystalShard_C"),
		  TEXT("Temporal Fragment"), TEXT("Fragment"),
		  TEXT("Crystalline leech-essence core set in a brass filigree collet. Insert into guild workshops to bend temporal flow and overdrive gearwork tempo."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PowerShard.SM_FF_PowerShard"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_256.T_Icon_PowerShard_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_512.T_Icon_PowerShard_512"),
		  TEXT("Desc_CrystalShard") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_Mycelia.Desc_Mycelia_C"),
		  TEXT("Mycelia"), TEXT("Mycelia"),
		  TEXT("Bundled pale subterranean fungal hyphae tied cleanly for apothecary brewing and fibrous weaving."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_Mycelia.SM_FF_Mycelia"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Mycelia_256.T_Icon_Mycelia_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Mycelia_512.T_Icon_Mycelia_512"),
		  TEXT("Desc_Mycelia") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/GenericBiomass/Desc_Fabric.Desc_Fabric_C"),
		  TEXT("Fungal Fabric"), TEXT("Fabric"),
		  TEXT("Tightly woven bolt of tough mushroom-silk felt, prized for breath-warding filters, explorer garments, and glider canopies."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_FungalFabric.SM_FF_FungalFabric"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_256.T_Icon_FungalFabric_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_512.T_Icon_FungalFabric_512"),
		  TEXT("Desc_Fabric") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Filter/Desc_Filter.Desc_Filter_C"),
		  TEXT("Breath-Ward Filter"), TEXT("Ward Filter"),
		  TEXT("Pierced iron canister packed with fungal fabric, kiln charcoal, and herbal wards to neutralize noxious spores inside a Breath-Ward Mask."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_BreathWardFilter.SM_FF_BreathWardFilter"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BreathWardFilter_256.T_Icon_BreathWardFilter_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BreathWardFilter_512.T_Icon_BreathWardFilter_512"),
		  TEXT("Desc_Filter") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Berry/Desc_Berry.Desc_Berry_C"),
		  TEXT("Paleberry"), TEXT("Paleberry"),
		  TEXT("Cluster of sweet crimson wildwood berries gathered cleanly into a wicker punnet for field rations and restorative infusions."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_Paleberry.SM_FF_Paleberry"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Paleberry_256.T_Icon_Paleberry_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Paleberry_512.T_Icon_Paleberry_512"),
		  TEXT("Desc_Berry") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Nut/Desc_Nut.Desc_Nut_C"),
		  TEXT("Beryl Nut"), TEXT("Beryl Nut"),
		  TEXT("Nutritious hard-shelled woodland kernel prized by trail scouts and apothecaries alike."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_BerylNut.SM_FF_BerylNut"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BerylNut_256.T_Icon_BerylNut_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BerylNut_512.T_Icon_BerylNut_512"),
		  TEXT("Desc_Nut") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/DesertShroom/Desc_Shroom.Desc_Shroom_C"),
		  TEXT("Bacon Agaric"), TEXT("Agaric"),
		  TEXT("Savory spotted forest toadstool prized as a potent restorative fungus for hearty field sustenance and elixirs."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_BaconAgaric.SM_FF_BaconAgaric"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BaconAgaric_256.T_Icon_BaconAgaric_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BaconAgaric_512.T_Icon_BaconAgaric_512"),
		  TEXT("Desc_Shroom") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Crystal/Desc_Crystal.Desc_Crystal_C"),
		  TEXT("Blue Temporal Leech"), TEXT("Blue Leech"),
		  TEXT("Luminous azure temporal leech preserved inside a brass-capped crystal specimen jar. Refines into a single Temporal Fragment."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PowerSlug_Blue.SM_FF_PowerSlug_Blue"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Blue_256.T_Icon_PowerSlug_Blue_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Blue_512.T_Icon_PowerSlug_Blue_512"),
		  TEXT("Desc_Crystal") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Crystal/Desc_Crystal_mk2.Desc_Crystal_mk2_C"),
		  TEXT("Yellow Temporal Leech"), TEXT("Yellow Leech"),
		  TEXT("Radiant sun-gold temporal leech kept inside a field specimen jar. Refines into two Temporal Fragments."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PowerSlug_Yellow.SM_FF_PowerSlug_Yellow"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Yellow_256.T_Icon_PowerSlug_Yellow_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Yellow_512.T_Icon_PowerSlug_Yellow_512"),
		  TEXT("Desc_Crystal_mk2") },
		{ TEXT("/Game/FactoryGame/Resource/Environment/Crystal/Desc_Crystal_mk3.Desc_Crystal_mk3_C"),
		  TEXT("Purple Temporal Leech"), TEXT("Purple Leech"),
		  TEXT("Rare astral-violet temporal leech housed safely in a brass-ribbed specimen jar. Refines into five Temporal Fragments."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PowerSlug_Purple.SM_FF_PowerSlug_Purple"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Purple_256.T_Icon_PowerSlug_Purple_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Purple_512.T_Icon_PowerSlug_Purple_512"),
		  TEXT("Desc_Crystal_mk3") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AnimalParts/Desc_HogParts.Desc_HogParts_C"),
		  TEXT("Hog Remains"), TEXT("Hog Parts"),
		  TEXT("Rigid armored beast carapace plates salvaged from frontier hogs. Renders into Beast Protein or sharpens early crossbow bolts."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_HogRemains.SM_FF_HogRemains"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HogRemains_256.T_Icon_HogRemains_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HogRemains_512.T_Icon_HogRemains_512"),
		  TEXT("Desc_HogParts") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AnimalParts/Desc_SpitterParts.Desc_SpitterParts_C"),
		  TEXT("Drake Remains"), TEXT("Drake Parts"),
		  TEXT("Incandescent fire-glands salvaged from wingless Drakes and three-headed Hydras on a brass apothecary plate. Yields potent Beast Protein and medicinal distillates."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_SpitterRemains.SM_FF_SpitterRemains"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpitterRemains_256.T_Icon_SpitterRemains_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpitterRemains_512.T_Icon_SpitterRemains_512"),
		  TEXT("Desc_SpitterParts") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AnimalParts/Desc_HatcherParts.Desc_HatcherParts_C"),
		  TEXT("Wyvern Remains"), TEXT("Wyvern Parts"),
		  TEXT("Ember-veined Wyvern eggshells and scorched nest briars recovered from shattered Wyvern brood-nests. Processed cleanly into concentrated Beast Protein."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_HatcherRemains.SM_FF_HatcherRemains"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HatcherRemains_256.T_Icon_HatcherRemains_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HatcherRemains_512.T_Icon_HatcherRemains_512"),
		  TEXT("Desc_HatcherParts") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AnimalParts/Desc_StingerParts.Desc_StingerParts_C"),
		  TEXT("Stinger Remains"), TEXT("Stinger Parts"),
		  TEXT("Barbed chitinous mandibles and venomous sacs collected from cavern stingers for bestiary study and high-yield rendering."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_StingerRemains.SM_FF_StingerRemains"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_StingerRemains_256.T_Icon_StingerRemains_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_StingerRemains_512.T_Icon_StingerRemains_512"),
		  TEXT("Desc_StingerParts") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AlienProtein/Desc_AlienProtein.Desc_AlienProtein_C"),
		  TEXT("Beast Protein"), TEXT("Protein"),
		  TEXT("Rendered alchemical essence loaf pressed from frontier creature remains into a brass-banded reagent tray."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_BeastProtein.SM_FF_BeastProtein"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastProtein_256.T_Icon_BeastProtein_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastProtein_512.T_Icon_BeastProtein_512"),
		  TEXT("Desc_AlienProtein") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AlienDNACapsule/Desc_AlienDNACapsule.Desc_AlienDNACapsule_C"),
		  TEXT("Beast Essence Phial"), TEXT("Essence"),
		  TEXT("Luminous emerald reagent distilled from Beast Protein and stored in an oak-and-brass guild vial for Guild Writ titration."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_BeastEssencePhial.SM_FF_BeastEssencePhial"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastEssencePhial_256.T_Icon_BeastEssencePhial_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastEssencePhial_512.T_Icon_BeastEssencePhial_512"),
		  TEXT("Desc_AlienDNACapsule") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpikedRebar/Desc_SpikedRebar.Desc_SpikedRebar_C"),
		  TEXT("Iron Bolt"), TEXT("Iron Bolt"),
		  TEXT("Heavy broadhead iron crossbow quarry with brass-collared wooden shaft tailored for the Iron-Bolt Launcher."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_IronBolt.SM_FF_IronBolt"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBolt_256.T_Icon_IronBolt_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBolt_512.T_Icon_IronBolt_512"),
		  TEXT("Desc_SpikedRebar") },
		{ TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Desc_Rebar_Spreadshot.Desc_Rebar_Spreadshot_C"),
		  TEXT("Shatter Bolt"), TEXT("Shatter Bolt"),
		  TEXT("Brittle quartz-packed scatter cartridge loaded into a short iron crossbow case to shred close-range quarry."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_ShatterBolt.SM_FF_ShatterBolt"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShatterBolt_256.T_Icon_ShatterBolt_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShatterBolt_512.T_Icon_ShatterBolt_512"),
		  TEXT("Desc_Rebar_Spreadshot") },
		{ TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Desc_Rebar_Stunshot.Desc_Rebar_Stunshot_C"),
		  TEXT("Shock-Ward Bolt"), TEXT("Shock Bolt"),
		  TEXT("Sun-Gold wire-coiled lightning bolt crowned with a glowing arcane tip that stuns rampaging beasts on impact."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_ShockWardBolt.SM_FF_ShockWardBolt"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShockWardBolt_256.T_Icon_ShockWardBolt_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShockWardBolt_512.T_Icon_ShockWardBolt_512"),
		  TEXT("Desc_Rebar_Stunshot") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NobeliskExplosive/Desc_NobeliskExplosive.Desc_NobeliskExplosive_C"),
		  TEXT("Fireball Orb"), TEXT("Fireball"),
		  TEXT("Volatile molten-amber elemental spell orb caged in forged iron meridian ribs. Cast by hand and detonated via an Arcane Grimoire."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_Nobelisk.SM_FF_Nobelisk"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Nobelisk_256.T_Icon_Nobelisk_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Nobelisk_512.T_Icon_Nobelisk_512"),
		  TEXT("Desc_NobeliskExplosive") },
		{ TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Desc_NobeliskGas.Desc_NobeliskGas_C"),
		  TEXT("Venom Miasma Orb"), TEXT("Venom Orb"),
		  TEXT("Emerald alchemical miasma sphere bound in forged iron bands that releases lingering poison clouds upon detonation."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_NoxiousSporeFlask.SM_FF_NoxiousSporeFlask"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_NoxiousSporeFlask_256.T_Icon_NoxiousSporeFlask_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_NoxiousSporeFlask_512.T_Icon_NoxiousSporeFlask_512"),
		  TEXT("Desc_NobeliskGas") },
		{ TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Desc_NobeliskShockwave.Desc_NobeliskShockwave_C"),
		  TEXT("Aether Tempest Orb"), TEXT("Tempest Orb"),
		  TEXT("Spinning crystalline cyan shockwave orb encased in twin brass harmonic rings to scatter brush and clear caverns cleanly."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PulseNobelisk.SM_FF_PulseNobelisk"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PulseNobelisk_256.T_Icon_PulseNobelisk_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PulseNobelisk_512.T_Icon_PulseNobelisk_512"),
		  TEXT("Desc_NobeliskShockwave") },
		{ TEXT("/Game/FactoryGame/Resource/RawResources/SAM/Desc_SAM.Desc_SAM_C"),
		  TEXT("Astral Ore"), TEXT("Astral Ore"),
		  TEXT("Veined obsidian ore shot through with humming Astral Violet crystal veins that subtly distort nearby matter."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_AstralOre.SM_FF_AstralOre"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralOre_256.T_Icon_AstralOre_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralOre_512.T_Icon_AstralOre_512"),
		  TEXT("Desc_SAM") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SAMIngot/Desc_SAMIngot.Desc_SAMIngot_C"),
		  TEXT("Awakened Astral Matter"), TEXT("Astral Matter"),
		  TEXT("Refined planar-violet core suspended in a wrought-iron and brass containment armature."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_AwakenedAstralMatter.SM_FF_AwakenedAstralMatter"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AwakenedAstralMatter_256.T_Icon_AwakenedAstralMatter_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AwakenedAstralMatter_512.T_Icon_AwakenedAstralMatter_512"),
		  TEXT("Desc_SAMIngot") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SAMFluctuator/Desc_SAMFluctuator.Desc_SAMFluctuator_C"),
		  TEXT("Astral Fluctuator"), TEXT("Fluctuator"),
		  TEXT("Nested brass armillary rings turning freely around an Astral Violet core for dimensional rift anchoring."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_AstralFluctuator.SM_FF_AstralFluctuator"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralFluctuator_256.T_Icon_AstralFluctuator_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralFluctuator_512.T_Icon_AstralFluctuator_512"),
		  TEXT("Desc_SAMFluctuator") },
		{ TEXT("/Game/FactoryGame/Prototype/WAT/Desc_WAT1.Desc_WAT1_C"),
		  TEXT("Somersloop"), TEXT("Somersloop"),
		  TEXT("Curious ancient endless-ribbon relic pulsing with crimson-violet resonance. Amplifies arcane workshop output when socketed."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_Somersloop.SM_FF_Somersloop"),
		  nullptr,
		  nullptr,
		  TEXT("Desc_WAT1") },
		{ TEXT("/Game/FactoryGame/Prototype/WAT/Desc_WAT2.Desc_WAT2_C"),
		  TEXT("Mercer Sphere"), TEXT("Mercer Sphere"),
		  TEXT("Seamless alien obsidian-violet orb embraced by brass harmonic meridians. Powers Dimensional Rift Vaults."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_MercerSphere.SM_FF_MercerSphere"),
		  nullptr,
		  nullptr,
		  TEXT("Desc_WAT2") },
		// Scholar's Study (MAM) Tier 0-4 Equipment & Explorer Vehicle (Waves 3 & 4)
		{ TEXT("/Game/FactoryGame/Resource/Equipment/NailGun/Desc_RebarGunProjectile.Desc_RebarGunProjectile_C"),
		  TEXT("Iron-Bolt Launcher"), TEXT("Crossbow"),
		  TEXT("Heavy carved-walnut and tempered steel hand crossbow with horn-tipped prod and brass stirrup. Fires Iron, Shatter, and Shock-Ward Bolts."),
		  TEXT("/FantisFactory/MAM/Equipment/SM_FF_IronBoltLauncher.SM_FF_IronBoltLauncher"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBoltLauncher_256.T_Icon_IronBoltLauncher_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBoltLauncher_512.T_Icon_IronBoltLauncher_512"),
		  TEXT("Desc_RebarGunProjectile") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/GemstoneScanner/BP_EquipmentDescriptorObjectScanner.BP_EquipmentDescriptorObjectScanner_C"),
		  TEXT("Dowsing Compass"), TEXT("Compass"),
		  TEXT("Carved mahogany-and-brass arcane dowsing compass with twin copper antennae and a scrying glass attuned to relics, temporal leeches, and wild botanicals."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_256.T_Icon_DowsingCompass_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_512.T_Icon_DowsingCompass_512"),
		  TEXT("BP_EquipmentDescriptorObjectScanner") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/NobeliskDetonator/BP_EquipmentDescriptorNobeliskDetonator.BP_EquipmentDescriptorNobeliskDetonator_C"),
		  TEXT("Arcane Grimoire"), TEXT("Grimoire"),
		  TEXT("Gilded leather-bound spellbook radiating a hovering arcane casting sigil to conjure and detonate Elemental Spell Orbs from safe distance."),
		  TEXT("/FantisFactory/MAM/Equipment/SM_FF_AlchemicalDetonator.SM_FF_AlchemicalDetonator"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AlchemicalDetonator_256.T_Icon_AlchemicalDetonator_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AlchemicalDetonator_512.T_Icon_AlchemicalDetonator_512"),
		  TEXT("BP_EquipmentDescriptorNobeliskDetonator") },
		{ TEXT("/Game/FactoryGame/Equipment/BoomBox/Desc_BoomBox.Desc_BoomBox_C"),
		  TEXT("Bardic Soundbox"), TEXT("Soundbox"),
		  TEXT("Mahogany-and-brass acoustic scroll box with twin flared horn speakers and hand-wound parchment tapes. Playable in hand or placed in courtyard workshops."),
		  TEXT("/FantisFactory/Shop/Items/SM_FF_BardicBoombox_Item.SM_FF_BardicBoombox_Item"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox_256.T_Icon_BardicBoombox_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox_512.T_Icon_BardicBoombox_512"),
		  TEXT("Desc_BoomBox") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/Zipline/BP_EqDescZipLine.BP_EqDescZipLine_C"),
		  TEXT("Conduit-Glide Hook"), TEXT("Glide Hook"),
		  TEXT("Forged iron shepherd's grip crowned with twin Sun-Gold trolley sheaves for sliding cleanly along overhead arcane power conduits."),
		  TEXT("/FantisFactory/MAM/Equipment/SM_FF_BrassPulleyZipline.SM_FF_BrassPulleyZipline"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BrassPulleyZipline_256.T_Icon_BrassPulleyZipline_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BrassPulleyZipline_512.T_Icon_BrassPulleyZipline_512"),
		  TEXT("BP_EqDescZipLine") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/Medkit/Desc_Medkit.Desc_Medkit_C"),
		  TEXT("Restorative Elixir"), TEXT("Elixir"),
		  TEXT("Brass-caged leather apothecary decanter brimming with ruby restorative cordial to rapidly mend wounds in the field."),
		  TEXT("/FantisFactory/MAM/Equipment/SM_FF_HerbalElixirFlask.SM_FF_HerbalElixirFlask"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("Desc_Medkit") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/GasMask/BP_EquipmentDescriptorGasmask.BP_EquipmentDescriptorGasmask_C"),
		  TEXT("Breath-Ward Mask"), TEXT("Ward Mask"),
		  TEXT("Leather-and-brass plague physician's beaked mask housing scented herbal & charcoal wards against poison spore clouds."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_PlagueDoctorMask_Item.SM_FF_PlagueDoctorMask_Item"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PlagueDoctorMask_256.T_Icon_PlagueDoctorMask_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PlagueDoctorMask_512.T_Icon_PlagueDoctorMask_512"),
		  TEXT("BP_EquipmentDescriptorGasmask") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/JumpingStilts/BP_EquipmentDescriptorJumpingStilts.BP_EquipmentDescriptorJumpingStilts_C"),
		  TEXT("Wind Riders"), TEXT("Wind Riders"),
		  TEXT("Tempered clockwork spring-leaf Wind Riders strapped in saddle leather and brass to amplify sprint stride, vault height, and safe drop distance."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_SpringGreaves_Item.SM_FF_SpringGreaves_Item"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpringGreaves_256.T_Icon_SpringGreaves_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpringGreaves_512.T_Icon_SpringGreaves_512"),
		  TEXT("BP_EquipmentDescriptorJumpingStilts") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/Beacon/Desc_Parachute.Desc_Parachute_C"),
		  TEXT("Silk Parachute"), TEXT("Parachute"),
		  TEXT("Stitched Fungal-Fabric glider wing rigged cleanly in a brass-buckled leather flight pack for slow, steerable high-altitude descents."),
		  TEXT("/FantisFactory/MAM/Items/SM_FF_GliderCanopy_Item.SM_FF_GliderCanopy_Item"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_GliderCanopy_256.T_Icon_GliderCanopy_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_GliderCanopy_512.T_Icon_GliderCanopy_512"),
		  TEXT("Desc_Parachute") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Explorer/Desc_Explorer.Desc_Explorer_C"),
		  TEXT("Clockwork Explorer"), TEXT("Explorer"),
		  TEXT("Nimble four-wheel clockwork-and-mahogany scout buggy fitted with a brass roll-cage, off-road iron-cleated tires, and an integrated rear crafting chest."),
		  TEXT("/FantisFactory/MAM/Meshes/SM_FF_ClockworkExplorer_Proxy.SM_FF_ClockworkExplorer_Proxy"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_256.T_Icon_ClockworkExplorer_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_512.T_Icon_ClockworkExplorer_512"),
		  TEXT("Desc_Explorer") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Explorer/Desc_VehiclePath_Explorer.Desc_VehiclePath_Explorer_C"),
		  TEXT("Clockwork Explorer Path"), TEXT("Exp. Path"),
		  TEXT("Recorded guild scouting route marker for automated Clockwork Explorer runs."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_256.T_Icon_ClockworkExplorer_256"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_512.T_Icon_ClockworkExplorer_512"),
		  TEXT("Desc_VehiclePath_Explorer") },
		// Tier 5 (The Alchemical Era) Fluids, Parts, Flasks, Munitions, Equipment & Vehicles
		{ TEXT("/Game/FactoryGame/Resource/RawResources/CrudeOil/Desc_LiquidOil.Desc_LiquidOil_C"),
		  TEXT("Crude Aether"), TEXT("Aether"),
		  TEXT("Dense iridescent mineral-oil aether drawn from deep subterranean ley-line wells for alchemical distillation."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_CrudeAether.SM_FF_CrudeAether"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_CrudeAether_256.T_Icon_CrudeAether_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_CrudeAether_512.T_Icon_CrudeAether_512"),
		  TEXT("Desc_LiquidOil") },
		{ TEXT("/Game/FactoryGame/Resource/RawResources/Geyser/Desc_Geyser.Desc_Geyser_C"),
		  TEXT("Geothermal Ley-Vent"), TEXT("Ley-Vent"),
		  TEXT("Pressurized volcanic steam fissure tapped by Geothermal Vent Taps for perpetual fuel-free power."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_256.T_Icon_GeothermalVentTap_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_512.T_Icon_GeothermalVentTap_512"),
		  TEXT("Desc_Geyser") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/HeavyOilResidue/Desc_HeavyOilResidue.Desc_HeavyOilResidue_C"),
		  TEXT("Philosophical Mercury"), TEXT("Mercury"),
		  TEXT("Lustrous violet-silver alchemical residue separated during primary distillation. Refined into volatile spirits or kiln-fired cinder."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_PhilosophicalMercury.SM_FF_PhilosophicalMercury"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_256.T_Icon_PhilosophicalMercury_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_512.T_Icon_PhilosophicalMercury_512"),
		  TEXT("Desc_HeavyOilResidue") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Fuel/Desc_LiquidFuel.Desc_LiquidFuel_C"),
		  TEXT("Distilled Aether Spirits"), TEXT("Spirits"),
		  TEXT("Volatile golden spirits condensed atop the Distillation Alembic to drive Aether Combustion Engines and overland wagons."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_DistilledAetherSpirits.SM_FF_DistilledAetherSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistilledAetherSpirits_256.T_Icon_DistilledAetherSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistilledAetherSpirits_512.T_Icon_DistilledAetherSpirits_512"),
		  TEXT("Desc_LiquidFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/BioFuel/Desc_LiquidBiofuel.Desc_LiquidBiofuel_C"),
		  TEXT("Verdant Spirits"), TEXT("V-Spirits"),
		  TEXT("Clarified botanical spirits fermented from pressed Kindling and Pure Spring Water inside an Alchemical Bottler."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_VerdantSpirits.SM_FF_VerdantSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_VerdantSpirits_256.T_Icon_VerdantSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_VerdantSpirits_512.T_Icon_VerdantSpirits_512"),
		  TEXT("Desc_LiquidBiofuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Turbofuel/Desc_LiquidTurboFuel.Desc_LiquidTurboFuel_C"),
		  TEXT("Turbofuel Spirits"), TEXT("T-Spirits"),
		  TEXT("Crimson brimstone-enriched aether spirits releasing extraordinary combustion impulse in engines and flight harnesses."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_TurbofuelSpirits.SM_FF_TurbofuelSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TurbofuelSpirits_256.T_Icon_TurbofuelSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TurbofuelSpirits_512.T_Icon_TurbofuelSpirits_512"),
		  TEXT("Desc_LiquidTurboFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Plastic/Desc_Plastic.Desc_Plastic_C"),
		  TEXT("Tempered Alchemical Glass"), TEXT("Alch. Glass"),
		  TEXT("High-tensile brass-banded arcane crystal glass cast from Crude Aether inside the Distillation Alembic."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_TemperedAlchemicalGlass.SM_FF_TemperedAlchemicalGlass"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TemperedAlchemicalGlass_256.T_Icon_TemperedAlchemicalGlass_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TemperedAlchemicalGlass_512.T_Icon_TemperedAlchemicalGlass_512"),
		  TEXT("Desc_Plastic") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Rubber/Desc_Rubber.Desc_Rubber_C"),
		  TEXT("Elastic Resin"), TEXT("Resin"),
		  TEXT("Supple vulcanized botanical-aether resin molded for airtight pipe gaskets, heavy wain tires, and electrical insulation."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_ElasticResin.SM_FF_ElasticResin"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ElasticResin_256.T_Icon_ElasticResin_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ElasticResin_512.T_Icon_ElasticResin_512"),
		  TEXT("Desc_Rubber") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PolymerResin/Desc_PolymerResin.Desc_PolymerResin_C"),
		  TEXT("Alchemical Amber Resin"), TEXT("Amber Resin"),
		  TEXT("Solidified amber distillation sediment washed with Pure Spring Water to synthesize residual glass, elastic seals, and cloth."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_AlchemicalAmberResin.SM_FF_AlchemicalAmberResin"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalAmberResin_256.T_Icon_AlchemicalAmberResin_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalAmberResin_512.T_Icon_AlchemicalAmberResin_512"),
		  TEXT("Desc_PolymerResin") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PetroleumCoke/Desc_PetroleumCoke.Desc_PetroleumCoke_C"),
		  TEXT("Alchemical Cinder"), TEXT("Cinder"),
		  TEXT("Porous carbon-rich clinker calcined from Philosophical Mercury. Burns cleanly in Firetube Steam Boilers and Blast Furnaces."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_AlchemicalCinder.SM_FF_AlchemicalCinder"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalCinder_256.T_Icon_AlchemicalCinder_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalCinder_512.T_Icon_AlchemicalCinder_512"),
		  TEXT("Desc_PetroleumCoke") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/FluidCanister/Desc_FluidCanister.Desc_FluidCanister_C"),
		  TEXT("Empty Alchemical Flask"), TEXT("Flask"),
		  TEXT("Tempered borosilicate bottle collared in riveted brass for corking and transporting volatile liquids on belts."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_EmptyAlchemicalFlask.SM_FF_EmptyAlchemicalFlask"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_EmptyAlchemicalFlask_256.T_Icon_EmptyAlchemicalFlask_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_EmptyAlchemicalFlask_512.T_Icon_EmptyAlchemicalFlask_512"),
		  TEXT("Desc_FluidCanister") },
		{ TEXT("/Game/FactoryGame/Resource/RawResources/CrudeOil/Desc_PackagedOil.Desc_PackagedOil_C"),
		  TEXT("Bottled Crude Aether"), TEXT("Btl. Aether"),
		  TEXT("Sealed alchemical flask containing raw Crude Aether ready for belt transport, wain fuel, or remote unbottling."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledCrudeAether.SM_FF_BottledCrudeAether"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledCrudeAether_256.T_Icon_BottledCrudeAether_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledCrudeAether_512.T_Icon_BottledCrudeAether_512"),
		  TEXT("Desc_PackagedOil") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/HeavyOilResidue/Desc_PackagedOilResidue.Desc_PackagedOilResidue_C"),
		  TEXT("Bottled Philosophical Mercury"), TEXT("Btl. Mercury"),
		  TEXT("Corked alchemical flask filled with dense violet Philosophical Mercury."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledPhilosophicalMercury.SM_FF_BottledPhilosophicalMercury"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledPhilosophicalMercury_256.T_Icon_BottledPhilosophicalMercury_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledPhilosophicalMercury_512.T_Icon_BottledPhilosophicalMercury_512"),
		  TEXT("Desc_PackagedOilResidue") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Fuel/Desc_Fuel.Desc_Fuel_C"),
		  TEXT("Bottled Aether Spirits"), TEXT("Btl. Spirits"),
		  TEXT("Corked flask of Distilled Aether Spirits powering heavy coaches and Aether-Wing Harnesses."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledAetherSpirits.SM_FF_BottledAetherSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledAetherSpirits_256.T_Icon_BottledAetherSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledAetherSpirits_512.T_Icon_BottledAetherSpirits_512"),
		  TEXT("Desc_Fuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/BioFuel/Desc_PackagedBiofuel.Desc_PackagedBiofuel_C"),
		  TEXT("Bottled Verdant Spirits"), TEXT("Btl. Verdant"),
		  TEXT("Corked flask of clarified Verdant Spirits burning cleanly inside overland vehicles and flight packs."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledVerdantSpirits.SM_FF_BottledVerdantSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledVerdantSpirits_256.T_Icon_BottledVerdantSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledVerdantSpirits_512.T_Icon_BottledVerdantSpirits_512"),
		  TEXT("Desc_PackagedBiofuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Turbofuel/Desc_TurboFuel.Desc_TurboFuel_C"),
		  TEXT("Bottled Turbofuel Spirits"), TEXT("Btl. Turbo"),
		  TEXT("Pressurized crimson flask of Turbofuel Spirits delivering peak acceleration in engines and Aether-Wing Harnesses."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledTurbofuelSpirits.SM_FF_BottledTurbofuelSpirits"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledTurbofuelSpirits_256.T_Icon_BottledTurbofuelSpirits_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledTurbofuelSpirits_512.T_Icon_BottledTurbofuelSpirits_512"),
		  TEXT("Desc_TurboFuel") },
		{ TEXT("/Game/FactoryGame/Resource/RawResources/Water/Desc_PackagedWater.Desc_PackagedWater_C"),
		  TEXT("Bottled Spring Water"), TEXT("Btl. Water"),
		  TEXT("Sealed alchemical flask filled with Pure Spring Water for elevated cooling or Diluted Spirit synthesis."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BottledSpringWater.SM_FF_BottledSpringWater"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledSpringWater_256.T_Icon_BottledSpringWater_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BottledSpringWater_512.T_Icon_BottledSpringWater_512"),
		  TEXT("Desc_PackagedWater") },
		// Tier 5 Scholar's Study (MAM) Companion Items & Munitions
		{ TEXT("/Game/FactoryGame/Resource/Parts/HighSpeedConnector/Desc_HighSpeedConnector.Desc_HighSpeedConnector_C"),
		  TEXT("Swift-Weave Conduit"), TEXT("Conduit"),
		  TEXT("Dense multi-bus Sun-Gold filament loom seated in Tempered Alchemical Glass for high-tier cogitators and Geothermal Taps."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_SwiftWeaveConduit.SM_FF_SwiftWeaveConduit"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SwiftWeaveConduit_256.T_Icon_SwiftWeaveConduit_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SwiftWeaveConduit_512.T_Icon_SwiftWeaveConduit_512"),
		  TEXT("Desc_HighSpeedConnector") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/GunPowder/Desc_GunpowderMK2.Desc_GunpowderMK2_C"),
		  TEXT("Smokeless Powder"), TEXT("Smokeless"),
		  TEXT("Granulated high-brisance nitro-alchemical propellant milled from Blasting Powder and Crude Aether spirits."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_SmokelessPowder.SM_FF_SmokelessPowder"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SmokelessPowder_256.T_Icon_SmokelessPowder_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SmokelessPowder_512.T_Icon_SmokelessPowder_512"),
		  TEXT("Desc_GunpowderMK2") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CartridgeStandard/Desc_CartridgeStandard.Desc_CartridgeStandard_C"),
		  TEXT("Runic Shot"), TEXT("Runic Shot"),
		  TEXT("Brass-cased copper-jacketed arcane arquebus rounds primed with Smokeless Powder."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_RunicShot.SM_FF_RunicShot"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunicShot_256.T_Icon_RunicShot_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunicShot_512.T_Icon_RunicShot_512"),
		  TEXT("Desc_CartridgeStandard") },
		{ TEXT("/Game/FactoryGame/Equipment/Rifle/Ammo/Desc_CartridgeSmartProjectile.Desc_CartridgeSmartProjectile_C"),
		  TEXT("Seeker Shot"), TEXT("Seeker Shot"),
		  TEXT("Sun-Gold vane-guided arquebus rounds attuned to lock onto moving frontier beasts mid-flight."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_SeekerShot.SM_FF_SeekerShot"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SeekerShot_256.T_Icon_SeekerShot_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SeekerShot_512.T_Icon_SeekerShot_512"),
		  TEXT("Desc_CartridgeSmartProjectile") },
		{ TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Desc_Rebar_Explosive.Desc_Rebar_Explosive_C"),
		  TEXT("Blasting Iron Bolt"), TEXT("Blast Bolt"),
		  TEXT("Crossbow quarrels tipped with Smokeless Powder percussion charges that detonate on heavy impact."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_BlastingIronBolt.SM_FF_BlastingIronBolt"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BlastingIronBolt_256.T_Icon_BlastingIronBolt_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BlastingIronBolt_512.T_Icon_BlastingIronBolt_512"),
		  TEXT("Desc_Rebar_Explosive") },
		{ TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Desc_NobeliskCluster.Desc_NobeliskCluster_C"),
		  TEXT("Cinder Swarm Orb"), TEXT("Cinder Orb"),
		  TEXT("Unstable crimson spell orb ringed by six orbiting fiery sub-spheres that scatter secondary fireballs across the impact zone."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_ClusterNobelisk.SM_FF_ClusterNobelisk"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ClusterNobelisk_256.T_Icon_ClusterNobelisk_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ClusterNobelisk_512.T_Icon_ClusterNobelisk_512"),
		  TEXT("Desc_NobeliskCluster") },
		// Tier 5 Equipment & Vehicles
		{ TEXT("/Game/FactoryGame/Resource/Equipment/JetPack/BP_EquipmentDescriptorJetPack.BP_EquipmentDescriptorJetPack_C"),
		  TEXT("Aether-Wing Harness"), TEXT("Aether-Wing"),
		  TEXT("Twin-thruster brass-and-oak dorsal flight harness burning liquid spirits to lift Artificers across tall keeps and cliffs."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_AetherWingHarness_Item.SM_FF_AetherWingHarness_Item"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherWingHarness_256.T_Icon_AetherWingHarness_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherWingHarness_512.T_Icon_AetherWingHarness_512"),
		  TEXT("Desc_JetPack") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/Rifle/BP_EquipmentDescriptorRifle.BP_EquipmentDescriptorRifle_C"),
		  TEXT("Arcane Arquebus"), TEXT("Arquebus"),
		  TEXT("Rotary drum-fed brass-and-walnut repeating arquebus firing Runic Shot and guided Seeker Shot charges."),
		  TEXT("/FantisFactory/Tier05/Items/SM_FF_ArcaneArquebus_Item.SM_FF_ArcaneArquebus_Item"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ArcaneArquebus_256.T_Icon_ArcaneArquebus_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ArcaneArquebus_512.T_Icon_ArcaneArquebus_512"),
		  TEXT("Desc_Rifle") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/Desc_Truck.Desc_Truck_C"),
		  TEXT("Heavy Steam-Wain"), TEXT("Steam-Wain"),
		  TEXT("Six-wheeled armored oak-and-brass guild cargo wagon hauling massive forty-eight-slot freight loads overland."),
		  TEXT("/FantisFactory/Tier05/Meshes/SM_FF_HeavySteamWain_Proxy.SM_FF_HeavySteamWain_Proxy"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_HeavySteamWain_256.T_Icon_HeavySteamWain_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_HeavySteamWain_512.T_Icon_HeavySteamWain_512"),
		  TEXT("Desc_Truck") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/Desc_FluidTruck.Desc_FluidTruck_C"),
		  TEXT("Tanker Coach"), TEXT("Tanker"),
		  TEXT("Six-wheeled blown-glass and brass cistern carriage transporting pressurized bulk fluids between Fluid Coach Depots."),
		  TEXT("/FantisFactory/Tier05/Meshes/SM_FF_TankerCoach_Proxy.SM_FF_TankerCoach_Proxy"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TankerCoach_256.T_Icon_TankerCoach_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TankerCoach_512.T_Icon_TankerCoach_512"),
		  TEXT("Desc_FluidTruck") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/Desc_VehiclePath_Truck.Desc_VehiclePath_Truck_C"),
		  TEXT("Heavy Steam-Wain Path"), TEXT("Wain Path"),
		  TEXT("Recorded overland guild haulage route marker for automated Heavy Steam-Wains and Tanker Coaches."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_HeavySteamWain_256.T_Icon_HeavySteamWain_256"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_HeavySteamWain_512.T_Icon_HeavySteamWain_512"),
		  TEXT("Desc_VehiclePath_Truck") },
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
		  TEXT("Fragrant pine bough shaped from Frosttide Gifts inside a Guild Shaping Mill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_XmasBranch") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_CandyCane.Desc_CandyCane_C"),
		  TEXT("Sugar-Spun Cane"), TEXT("Candy Cane"),
		  TEXT("Striped peppermint sugar cane turned from Frosttide Gifts inside a Guild Shaping Mill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_CandyCane") },
		{ TEXT("/Game/FactoryGame/Events/Christmas/Parts/Desc_XmasBow.Desc_XmasBow_C"),
		  TEXT("Frosttide Ribbon"), TEXT("Ribbon"),
		  TEXT("Woven crimson ribbon tied from Frosttide Gifts inside a Guild Shaping Mill."),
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
		  TEXT("Crystallized winter ether refined from Frosttide Gifts inside a Guild Shaping Mill."),
		  nullptr, nullptr, nullptr, TEXT("Desc_Snow") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SnowballProjectile/Desc_SnowballProjectile.Desc_SnowballProjectile_C"),
		  TEXT("Packed Snowball"), TEXT("Snowball"),
		  TEXT("Alchemically bound snowball pressed from Conjured Snow inside a Guild Shaping Mill."),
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
		// Tier 6 & Phase 3 Spire Items & Rail Rolling Stock
		{ kDescComputerPath,
		  TEXT("Arcane Computing Matrix"), TEXT("Matrix"),
		  TEXT("Mahogany-housed mithril and clockwork tally matrix balancing multi-shaft logical cams behind a scrying aperture."),
		  TEXT("/FantisFactory/Tier06/Items/SM_FF_ArcaneComputingMatrix.SM_FF_ArcaneComputingMatrix"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneComputingMatrix_256.T_Icon_ArcaneComputingMatrix_256"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneComputingMatrix_512.T_Icon_ArcaneComputingMatrix_512"),
		  TEXT("Desc_Computer") },
		{ kDescPhase4PartPath,
		  TEXT("Clockwork Drive Engine"), TEXT("Drive Engine"),
		  TEXT("Heavy twin-piston mithril, brass, and wrought-iron traction core driving Grand Railway mechanisms and completing Phase 3 of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier06/Items/SM_FF_ClockworkDriveEngine.SM_FF_ClockworkDriveEngine"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ClockworkDriveEngine_256.T_Icon_ClockworkDriveEngine_256"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ClockworkDriveEngine_512.T_Icon_ClockworkDriveEngine_512"),
		  TEXT("Desc_SpaceElevatorPart_4") },
		{ kDescPhase5PartPath,
		  TEXT("Celestial Gyroscope"), TEXT("Gyroscope"),
		  TEXT("Tri-axial gimbaled Sun-Gold and mithril astral harmonizer stabilizing the Phase 3 crown of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier06/Items/SM_FF_CelestialGyroscope.SM_FF_CelestialGyroscope"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CelestialGyroscope_256.T_Icon_CelestialGyroscope_256"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CelestialGyroscope_512.T_Icon_CelestialGyroscope_512"),
		  TEXT("Desc_SpaceElevatorPart_5") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Train/Locomotive/Desc_Locomotive.Desc_Locomotive_C"),
		  TEXT("Runed Steam Locomotive"), TEXT("Locomotive"),
		  TEXT("Articulated mithril-and-copper traction engine drawing power from electrified Runed Rail Tracks to haul massive guild freight consists."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedLocomotive_256.T_Icon_RunedLocomotive_256"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedLocomotive_512.T_Icon_RunedLocomotive_512"),
		  TEXT("Desc_Locomotive") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Train/Wagon/Desc_FreightWagon.Desc_FreightWagon_C"),
		  TEXT("Guild Freight Carriage"), TEXT("Freight Car"),
		  TEXT("Heavy oak-and-mithril flatcar bogie automatically cradling either bound oak crates for solid wares or glass cistern tanks for bulk fluids."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_FreightCarriage_256.T_Icon_FreightCarriage_256"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_FreightCarriage_512.T_Icon_FreightCarriage_512"),
		  TEXT("Desc_FreightWagon") },
		// Tier 7 Sky-Silver Metallurgy, High Alchemy & Hover-Flight
		{ TEXT("/Game/FactoryGame/Resource/RawResources/OreBauxite/Desc_OreBauxite.Desc_OreBauxite_C"),
		  TEXT("Sky-Silver Ore"), TEXT("Sky-Silver Ore"),
		  TEXT("Gleaming celestial mineral cluster prized for featherweight arcane alloys forged inside high-heat alchemical vessels."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_SkySilverOre.SM_FF_SkySilverOre"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverOre_256.T_Icon_SkySilverOre_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverOre_512.T_Icon_SkySilverOre_512"),
		  TEXT("Desc_OreBauxite") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AluminumScrap/Desc_AluminumScrap.Desc_AluminumScrap_C"),
		  TEXT("Sky-Silver Shards"), TEXT("Shards"),
		  TEXT("Pure crystalline Sky-Silver precipitated from alchemical slurry and ready to cast into bright ingots."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_SkySilverShards.SM_FF_SkySilverShards"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverShards_256.T_Icon_SkySilverShards_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverShards_512.T_Icon_SkySilverShards_512"),
		  TEXT("Desc_AluminumScrap") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AluminumIngot/Desc_AluminumIngot.Desc_AluminumIngot_C"),
		  TEXT("Sky-Silver Ingot"), TEXT("Sky-Silver"),
		  TEXT("Featherlight, lustrous Sky-Silver bar quenched from purified shards for soaring spires and enchanted frames."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_SkySilverIngot.SM_FF_SkySilverIngot"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverIngot_256.T_Icon_SkySilverIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverIngot_512.T_Icon_SkySilverIngot_512"),
		  TEXT("Desc_AluminumIngot") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AluminumPlate/Desc_AluminumPlate.Desc_AluminumPlate_C"),
		  TEXT("Gilded Sky-Silver Plate"), TEXT("Gilded Plate"),
		  TEXT("Copper-clad laminated Sky-Silver armor plating uniting featherweight strength with rapid heat conduction."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_GildedSkySilverPlate.SM_FF_GildedSkySilverPlate"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_GildedSkySilverPlate_256.T_Icon_GildedSkySilverPlate_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_GildedSkySilverPlate_512.T_Icon_GildedSkySilverPlate_512"),
		  TEXT("Desc_AluminumPlate") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AluminumCasing/Desc_AluminumCasing.Desc_AluminumCasing_C"),
		  TEXT("Runed Sky-Silver Casing"), TEXT("Casing"),
		  TEXT("Machined octagonal Sky-Silver arcane pressure housing studded with gilded retaining bosses."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_RunedSkySilverCasing.SM_FF_RunedSkySilverCasing"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_RunedSkySilverCasing_256.T_Icon_RunedSkySilverCasing_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_RunedSkySilverCasing_512.T_Icon_RunedSkySilverCasing_512"),
		  TEXT("Desc_AluminumCasing") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Alumina/Desc_AluminaSolution.Desc_AluminaSolution_C"),
		  TEXT("Sky-Silver Slurry"), TEXT("Slurry"),
		  TEXT("Dissolved Sky-Silver suspension digested in Pure Spring Water inside high-pressure Distillation Alembics."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverSlurry_256.T_Icon_SkySilverSlurry_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverSlurry_512.T_Icon_SkySilverSlurry_512"),
		  TEXT("Desc_AluminaSolution") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Alumina/Desc_PackagedAlumina.Desc_PackagedAlumina_C"),
		  TEXT("Bottled Sky-Silver Slurry"), TEXT("Bottled Slurry"),
		  TEXT("Sky-Silver Slurry sealed inside a brass-stoppered alchemical flask for tidy guild transport."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_FlaskSkySilverSlurry.SM_FF_FlaskSkySilverSlurry"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskSkySilverSlurry_256.T_Icon_FlaskSkySilverSlurry_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskSkySilverSlurry_512.T_Icon_FlaskSkySilverSlurry_512"),
		  TEXT("Desc_PackagedAlumina") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SulfuricAcid/Desc_SulfuricAcid.Desc_SulfuricAcid_C"),
		  TEXT("Vitriol Elixir"), TEXT("Vitriol"),
		  TEXT("Caustic brimstone reagent brewed in Distillation Alembics to purge exotic ores and charge mana vessels."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_VitriolElixir_256.T_Icon_VitriolElixir_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_VitriolElixir_512.T_Icon_VitriolElixir_512"),
		  TEXT("Desc_SulfuricAcid") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SulfuricAcid/Desc_PackagedSulfuricAcid.Desc_PackagedSulfuricAcid_C"),
		  TEXT("Bottled Vitriol Elixir"), TEXT("Bottled Vitriol"),
		  TEXT("Concentrated Vitriol Elixir safely stoppered inside a thick alchemical glass flask."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_FlaskVitriolElixir.SM_FF_FlaskVitriolElixir"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskVitriolElixir_256.T_Icon_FlaskVitriolElixir_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskVitriolElixir_512.T_Icon_FlaskVitriolElixir_512"),
		  TEXT("Desc_PackagedSulfuricAcid") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Battery/Desc_Battery.Desc_Battery_C"),
		  TEXT("Aether Ley-Cell"), TEXT("Ley-Cell"),
		  TEXT("Portable vitriol-and-sky-silver arcane power vessel energizing Clockwork Owls and heavy field engines."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_AetherLeyCell.SM_FF_AetherLeyCell"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AetherLeyCell_256.T_Icon_AetherLeyCell_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AetherLeyCell_512.T_Icon_AetherLeyCell_512"),
		  TEXT("Desc_Battery") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameLightweight/Desc_ModularFrameLightweight.Desc_ModularFrameLightweight_C"),
		  TEXT("Astral Resonator"), TEXT("Resonator"),
		  TEXT("Precision harmonic guidance module uniting Crystal Oscillators and Astral Casings to direct high-tier craft."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_AstralResonator.SM_FF_AstralResonator"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralResonator_256.T_Icon_AstralResonator_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralResonator_512.T_Icon_AstralResonator_512"),
		  TEXT("Desc_ModularFrameLightweight") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/ComputerSuper/Desc_ComputerSuper.Desc_ComputerSuper_C"),
		  TEXT("Archmage Grimoire"), TEXT("Grimoire"),
		  TEXT("Gold-bound spell-tome and sapphire focus gem orchestrating vast automated enchantments across Elderglen."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_ArchmageGrimoire.SM_FF_ArchmageGrimoire"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArchmageGrimoire_256.T_Icon_ArchmageGrimoire_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArchmageGrimoire_512.T_Icon_ArchmageGrimoire_512"),
		  TEXT("Desc_ComputerSuper") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_7.Desc_SpaceElevatorPart_7_C"),
		  TEXT("Astral Chronometer Core"), TEXT("Chrono Core"),
		  TEXT("Interlocking Sun-Gold armillary timekeeper directing Phase 4 harmonization atop the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_AstralChronometerCore.SM_FF_AstralChronometerCore"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralChronometerCore_256.T_Icon_AstralChronometerCore_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralChronometerCore_512.T_Icon_AstralChronometerCore_512"),
		  TEXT("Desc_SpaceElevatorPart_7") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/IodineInfusedFilter/Desc_HazmatFilter.Desc_HazmatFilter_C"),
		  TEXT("Void-Ward Filter"), TEXT("Ward Filter"),
		  TEXT("Runed brassward charcoal filter cartridge consumed by Arcane Warding Vestments to neutralize Void blight."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_VoidWardFilter.SM_FF_VoidWardFilter"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_VoidWardFilter_256.T_Icon_VoidWardFilter_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_VoidWardFilter_512.T_Icon_VoidWardFilter_512"),
		  TEXT("Desc_HazmatFilter") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/HazmatSuit/BP_EquipmentDescriptorHazmatSuit.BP_EquipmentDescriptorHazmatSuit_C"),
		  TEXT("Arcane Warding Vestments"), TEXT("Ward Robes"),
		  TEXT("Reinforced alchemical cuirass and Sun-Gold sigil mantle protecting Artificers from Void-Shard blight."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_ArcaneWardingVestments.SM_FF_ArcaneWardingVestments"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneWardingVestments_256.T_Icon_ArcaneWardingVestments_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneWardingVestments_512.T_Icon_ArcaneWardingVestments_512"),
		  TEXT("BP_EquipmentDescriptorHazmatSuit") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/HoverPack/BP_EquipmentDescriptorHoverPack.BP_EquipmentDescriptorHoverPack_C"),
		  TEXT("Arcane Hover-Cloak"), TEXT("Hover-Cloak"),
		  TEXT("Gilded ley-tethered mantle drawing mana directly from nearby power pylons for effortless hovering while building."),
		  TEXT("/FantisFactory/Tier07/Items/SM_FF_ArcaneHoverCloak_Item.SM_FF_ArcaneHoverCloak_Item"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneHoverCloak_256.T_Icon_ArcaneHoverCloak_256"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneHoverCloak_512.T_Icon_ArcaneHoverCloak_512"),
		  TEXT("BP_EquipmentDescriptorHoverPack") },
		// Tier 8 Mana Core Reactors, Aether Vapor, Familiar Couriers & Sulfur Endgame
		{ TEXT("/Game/FactoryGame/Resource/RawResources/OreUranium/Desc_OreUranium.Desc_OreUranium_C"),
		  TEXT("Void-Shard Ore"), TEXT("Void-Shard"),
		  TEXT("Potent, perilously glowing basalt crystal radiating Void blight. Handle only under Arcane Warding Vestments."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_VoidShardOre.SM_FF_VoidShardOre"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidShardOre_256.T_Icon_VoidShardOre_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidShardOre_512.T_Icon_VoidShardOre_512"),
		  TEXT("Desc_OreUranium") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/UraniumCell/Desc_UraniumCell.Desc_UraniumCell_C"),
		  TEXT("Runed Void-Cell"), TEXT("Void-Cell"),
		  TEXT("Vitriol-leached Void-Shard crystal sealed in Cut Stone containment prior to Mana Rod bounding."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_RunedVoidCell.SM_FF_RunedVoidCell"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedVoidCell_256.T_Icon_RunedVoidCell_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedVoidCell_512.T_Icon_RunedVoidCell_512"),
		  TEXT("Desc_UraniumCell") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NuclearFuelRod/Desc_NuclearFuelRod.Desc_NuclearFuelRod_C"),
		  TEXT("Enriched Mana Rod"), TEXT("Mana Rod"),
		  TEXT("Tri-bundled brass and mithril reactor staves yielding vast Mana Core Reactor power alongside Spent Void-Ash."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_EnrichedManaRod.SM_FF_EnrichedManaRod"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_EnrichedManaRod_256.T_Icon_EnrichedManaRod_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_EnrichedManaRod_512.T_Icon_EnrichedManaRod_512"),
		  TEXT("Desc_NuclearFuelRod") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NuclearWaste/Desc_NuclearWaste.Desc_NuclearWaste_C"),
		  TEXT("Spent Void-Ash"), TEXT("Void-Ash"),
		  TEXT("Harshly blighted reactor cinder either vaulted far from workshops or purified inside Pressurized Calcinators."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_SpentVoidAsh.SM_FF_SpentVoidAsh"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_SpentVoidAsh_256.T_Icon_SpentVoidAsh_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_SpentVoidAsh_512.T_Icon_SpentVoidAsh_512"),
		  TEXT("Desc_NuclearWaste") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Non-FissibleUranium/Desc_NonFissibleUranium.Desc_NonFissibleUranium_C"),
		  TEXT("Purified Void-Dust"), TEXT("Void-Dust"),
		  TEXT("Starlight Aqua Regia-treated Void-Ash distillate stripped of light residue for Astral transmutation."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_PurifiedVoidDust.SM_FF_PurifiedVoidDust"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_256.T_Icon_PurifiedVoidDust_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_512.T_Icon_PurifiedVoidDust_512"),
		  TEXT("Desc_NonFissibleUranium") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/UraniumPellet/Desc_UraniumPellet.Desc_UraniumPellet_C"),
		  TEXT("Refined Void Pellets"), TEXT("Void Pellets"),
		  TEXT("Compacted Void-Shard powder pellets stabilized for specialty high-yield Void-Cell forging."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_PurifiedVoidDust.SM_FF_PurifiedVoidDust"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_256.T_Icon_PurifiedVoidDust_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_512.T_Icon_PurifiedVoidDust_512"),
		  TEXT("Desc_UraniumPellet") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PlutoniumPellet/Desc_PlutoniumPellet.Desc_PlutoniumPellet_C"),
		  TEXT("Astral Slag Pellet"), TEXT("Astral Pellet"),
		  TEXT("Violently compressed astral-violet pellets transmuted from Purified Void-Dust in a Runic Resonance Monolith."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AstralSlagPellet.SM_FF_AstralSlagPellet"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralSlagPellet_256.T_Icon_AstralSlagPellet_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralSlagPellet_512.T_Icon_AstralSlagPellet_512"),
		  TEXT("Desc_PlutoniumPellet") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PlutoniumCell/Desc_PlutoniumCell.Desc_PlutoniumCell_C"),
		  TEXT("Cased Astral Cell"), TEXT("Astral Cell"),
		  TEXT("Astral Slag encased cleanly in mithril and Cut Stone cladding for high-output fuel stave assembly."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_CasedAstralCell.SM_FF_CasedAstralCell"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CasedAstralCell_256.T_Icon_CasedAstralCell_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CasedAstralCell_512.T_Icon_CasedAstralCell_512"),
		  TEXT("Desc_PlutoniumCell") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PlutoniumFuelRods/Desc_PlutoniumFuelRod.Desc_PlutoniumFuelRod_C"),
		  TEXT("Astral Mana Rod"), TEXT("Astral Rod"),
		  TEXT("Twin gilded astral scepter rods burning twice as long in Mana Core Reactors or fueling Clockwork Owls."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AstralManaRod.SM_FF_AstralManaRod"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralManaRod_256.T_Icon_AstralManaRod_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralManaRod_512.T_Icon_AstralManaRod_512"),
		  TEXT("Desc_PlutoniumFuelRod") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NuclearWaste/Desc_PlutoniumWaste.Desc_PlutoniumWaste_C"),
		  TEXT("Astral Ash Cinder"), TEXT("Astral Ash"),
		  TEXT("Smoldering violet byproduct cinder discharged after burning Astral Mana Rods inside Mana Core Reactors."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AstralAshCinder.SM_FF_AstralAshCinder"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralAshCinder_256.T_Icon_AstralAshCinder_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AstralAshCinder_512.T_Icon_AstralAshCinder_512"),
		  TEXT("Desc_PlutoniumWaste") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/ElectromagneticControlRod/Desc_ElectromagneticControlRod.Desc_ElectromagneticControlRod_C"),
		  TEXT("Aetheric Control Rod"), TEXT("Control Rod"),
		  TEXT("Copper-wound harmonic damper rod regulating both Mana Core Reactors and Runic Resonance Monoliths."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AethericControlRod.SM_FF_AethericControlRod"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AethericControlRod_256.T_Icon_AethericControlRod_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AethericControlRod_512.T_Icon_AethericControlRod_512"),
		  TEXT("Desc_ElectromagneticControlRod") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/GasTank/Desc_GasTank.Desc_GasTank_C"),
		  TEXT("Empty Aether Vessel"), TEXT("Empty Vessel"),
		  TEXT("Heavy riveted copper-and-brass pressure cylinder forged from Gilded Sky-Silver to bottle volatile vapors."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_EmptyAetherVessel.SM_FF_EmptyAetherVessel"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_EmptyAetherVessel_256.T_Icon_EmptyAetherVessel_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_EmptyAetherVessel_512.T_Icon_EmptyAetherVessel_512"),
		  TEXT("Desc_GasTank") },
		{ TEXT("/Game/FactoryGame/Resource/RawResources/NitrogenGas/Desc_NitrogenGas.Desc_NitrogenGas_C"),
		  TEXT("Aether Vapor"), TEXT("Aether Vapor"),
		  TEXT("Buoyant crystalline gas harvested from subterranean Ley-Wells, rising effortlessly through pipes without pumps."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherMist_256.T_Icon_AetherMist_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherMist_512.T_Icon_AetherMist_512"),
		  TEXT("Desc_NitrogenGas") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PackagedNitrogen/Desc_PackagedNitrogenGas.Desc_PackagedNitrogenGas_C"),
		  TEXT("Pressurized Aether Vessel"), TEXT("Bottled Vapor"),
		  TEXT("Sealed mithril and crystal-glass pressure tank brimming with luminescent compressed Aether Vapor."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_PressurizedAetherVessel.SM_FF_PressurizedAetherVessel"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PressurizedAetherVessel_256.T_Icon_PressurizedAetherVessel_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PressurizedAetherVessel_512.T_Icon_PressurizedAetherVessel_512"),
		  TEXT("Desc_PackagedNitrogenGas") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NitricAcid/Desc_NitricAcid.Desc_NitricAcid_C"),
		  TEXT("Starlight Aqua Regia"), TEXT("Aqua Regia"),
		  TEXT("Smoking golden alchemical solvent brewed from Aether Vapor, Iron Plates, and Pure Spring Water inside a Calcinator."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarlightAquaRegia_256.T_Icon_StarlightAquaRegia_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarlightAquaRegia_512.T_Icon_StarlightAquaRegia_512"),
		  TEXT("Desc_NitricAcid") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/NitricAcid/Desc_PackagedNitricAcid.Desc_PackagedNitricAcid_C"),
		  TEXT("Bottled Starlight Aqua Regia"), TEXT("Bottled Aqua Regia"),
		  TEXT("Glowing golden Starlight Aqua Regia sealed safely inside a crystal-stoppered alchemical flask."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_FlaskStarlightAquaRegia.SM_FF_FlaskStarlightAquaRegia"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskStarlightAquaRegia_256.T_Icon_FlaskStarlightAquaRegia_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskStarlightAquaRegia_512.T_Icon_FlaskStarlightAquaRegia_512"),
		  TEXT("Desc_PackagedNitricAcid") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AluminumPlateReinforced/Desc_AluminumPlateReinforced.Desc_AluminumPlateReinforced_C"),
		  TEXT("Copper Heat-Vane"), TEXT("Heat-Vane"),
		  TEXT("Brazed stack of hammered Sky-Silver and copper cooling fins dissipating fierce alchemical reactor heat."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_CopperHeatVane.SM_FF_CopperHeatVane"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CopperHeatVane_256.T_Icon_CopperHeatVane_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CopperHeatVane_512.T_Icon_CopperHeatVane_512"),
		  TEXT("Desc_AluminumPlateReinforced") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CoolingSystem/Desc_CoolingSystem.Desc_CoolingSystem_C"),
		  TEXT("Frost-Rune Condenser"), TEXT("Condenser"),
		  TEXT("Aether-chilled triple-coil mithril exchanger stabilizing Runic Resonance Monoliths and Arcane Turbines."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_FrostRuneCondenser.SM_FF_FrostRuneCondenser"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FrostRuneCondenser_256.T_Icon_FrostRuneCondenser_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FrostRuneCondenser_512.T_Icon_FrostRuneCondenser_512"),
		  TEXT("Desc_CoolingSystem") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/ModularFrameFused/Desc_ModularFrameFused.Desc_ModularFrameFused_C"),
		  TEXT("Sky-Silver Lattice Frame"), TEXT("Lattice Frame"),
		  TEXT("Aether-vapor-forged octa-truss uniting Guild Trussing and Runed Casings into peerless load-bearing armor."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_SkySilverLatticeFrame.SM_FF_SkySilverLatticeFrame"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_SkySilverLatticeFrame_256.T_Icon_SkySilverLatticeFrame_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_SkySilverLatticeFrame_512.T_Icon_SkySilverLatticeFrame_512"),
		  TEXT("Desc_ModularFrameFused") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/MotorLightweight/Desc_MotorLightweight.Desc_MotorLightweight_C"),
		  TEXT("Aether-Vortex Turbine"), TEXT("Vortex Turbine"),
		  TEXT("Eight-blade gilded brass whirl-turbine inside a frost-cooled copper stator driving celestial machinery."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AetherVortexTurbine.SM_FF_AetherVortexTurbine"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherVortexTurbine_256.T_Icon_AetherVortexTurbine_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherVortexTurbine_512.T_Icon_AetherVortexTurbine_512"),
		  TEXT("Desc_MotorLightweight") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/CopperDust/Desc_CopperDust.Desc_CopperDust_C"),
		  TEXT("Conductive Copper Dust"), TEXT("Copper Dust"),
		  TEXT("Finely milled glittering copper-and-gold reagent dust ready for high-pressure arcane containment sintering."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_ConductiveCopperDust.SM_FF_ConductiveCopperDust"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ConductiveCopperDust_256.T_Icon_ConductiveCopperDust_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ConductiveCopperDust_512.T_Icon_ConductiveCopperDust_512"),
		  TEXT("Desc_CopperDust") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/PressureConversionCube/Desc_PressureConversionCube.Desc_PressureConversionCube_C"),
		  TEXT("Arcane Containment Cube"), TEXT("Containment Cube"),
		  TEXT("Basalt-and-Sun-Gold structural prism trapping a levitating astral crystal within immovable force lines."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_ArcaneContainmentCube.SM_FF_ArcaneContainmentCube"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneContainmentCube_256.T_Icon_ArcaneContainmentCube_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneContainmentCube_512.T_Icon_ArcaneContainmentCube_512"),
		  TEXT("Desc_PressureConversionCube") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_6.Desc_SpaceElevatorPart_6_C"),
		  TEXT("Aether Flux Core"), TEXT("Flux Core"),
		  TEXT("Massive triple-coiled copper arcane induction cage harmonizing Phase 4 offerings to the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_AetherFluxCore.SM_FF_AetherFluxCore"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherFluxCore_256.T_Icon_AetherFluxCore_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_AetherFluxCore_512.T_Icon_AetherFluxCore_512"),
		  TEXT("Desc_SpaceElevatorPart_6") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_8.Desc_SpaceElevatorPart_8_C"),
		  TEXT("Starfire Propulsion Engine"), TEXT("Starfire Engine"),
		  TEXT("Triple-bell brass and copper celestial thruster array forged to crown Phase 4 of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_StarfirePropulsionEngine.SM_FF_StarfirePropulsionEngine"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfirePropulsionEngine_256.T_Icon_StarfirePropulsionEngine_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfirePropulsionEngine_512.T_Icon_StarfirePropulsionEngine_512"),
		  TEXT("Desc_SpaceElevatorPart_8") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_9.Desc_SpaceElevatorPart_9_C"),
		  TEXT("Condensed Star-Matter Core"), TEXT("Star-Matter"),
		  TEXT("Triple-ringed Sun-Gold armillary vault compressing Void matter into dense crystalline star-matter for Spire Phase 4."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_CondensedStarCore.SM_FF_CondensedStarCore"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CondensedStarCore_256.T_Icon_CondensedStarCore_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CondensedStarCore_512.T_Icon_CondensedStarCore_512"),
		  TEXT("Desc_SpaceElevatorPart_9") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/Desc_DroneTransport.Desc_DroneTransport_C"),
		  TEXT("Clockwork Owl Familiar"), TEXT("Clockwork Owl"),
		  TEXT("Enchanted mahogany-and-brass mechanical owl courier flying bulk light wares directly between paired Familiar Rookeries."),
		  TEXT("/FantisFactory/Tier08/Meshes/SM_FF_ClockworkOwlFamiliar.SM_FF_ClockworkOwlFamiliar"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ClockworkOwlFamiliar_256.T_Icon_ClockworkOwlFamiliar_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ClockworkOwlFamiliar_512.T_Icon_ClockworkOwlFamiliar_512"),
		  TEXT("Desc_DroneTransport") },
		// Sulfur MAM High-Alchemical Fuels & Munitions
		{ TEXT("/Game/FactoryGame/Resource/Parts/RocketFuel/Desc_RocketFuel.Desc_RocketFuel_C"),
		  TEXT("Starfire Elixir"), TEXT("Starfire"),
		  TEXT("Crimson hyper-condensed alchemical spirit gas distilled from Turbofuel and Starlight Aqua Regia."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfireElixir_256.T_Icon_StarfireElixir_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfireElixir_512.T_Icon_StarfireElixir_512"),
		  TEXT("Desc_RocketFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/RocketFuel/Desc_PackagedRocketFuel.Desc_PackagedRocketFuel_C"),
		  TEXT("Bottled Starfire Elixir"), TEXT("Bottled Starfire"),
		  TEXT("Bottled crimson Starfire Elixir fueling Clockwork Owls, coaches, and high-thrust Sky-Pack ascents."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_FlaskStarfireElixir.SM_FF_FlaskStarfireElixir"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskStarfireElixir_256.T_Icon_FlaskStarfireElixir_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskStarfireElixir_512.T_Icon_FlaskStarfireElixir_512"),
		  TEXT("Desc_PackagedRocketFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/IonizedFuel/Desc_IonizedFuel.Desc_IonizedFuel_C"),
		  TEXT("Celestial Plasma"), TEXT("Celestial Plasma"),
		  TEXT("Shimmering cyan-violet Shard-charged alchemical fuel — the pinnacle propellant of the Scholar's Study."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CelestialPlasma_256.T_Icon_CelestialPlasma_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CelestialPlasma_512.T_Icon_CelestialPlasma_512"),
		  TEXT("Desc_IonizedFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/IonizedFuel/Desc_PackagedIonizedFuel.Desc_PackagedIonizedFuel_C"),
		  TEXT("Bottled Celestial Plasma"), TEXT("Bottled Plasma"),
		  TEXT("Radiant blue-cyan Celestial Plasma sealed inside an alchemical crystal-stoppered vessel."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_FlaskCelestialPlasma.SM_FF_FlaskCelestialPlasma"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskCelestialPlasma_256.T_Icon_FlaskCelestialPlasma_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_FlaskCelestialPlasma_512.T_Icon_FlaskCelestialPlasma_512"),
		  TEXT("Desc_PackagedIonizedFuel") },
		{ TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Desc_NobeliskNuke.Desc_NobeliskNuke_C"),
		  TEXT("Solar Nova Orb"), TEXT("Nova Orb"),
		  TEXT("Cataclysmic sun-gold and astral-violet celestial orb releasing a blinding arcane nova blast upon ignition."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_VoidBurstSatchel.SM_FF_VoidBurstSatchel"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidBurstSatchel_256.T_Icon_VoidBurstSatchel_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidBurstSatchel_512.T_Icon_VoidBurstSatchel_512"),
		  TEXT("Desc_NobeliskNuke") },
		{ TEXT("/Game/FactoryGame/Equipment/Rifle/Ammo/Desc_CartridgeChaos.Desc_CartridgeChaos_C"),
		  TEXT("Runic Volley Shot"), TEXT("Volley Shot"),
		  TEXT("Gilded six-shot astral drum cartridges accelerating the Arcane Arquebus to torrential firing speed."),
		  TEXT("/FantisFactory/Tier08/Items/SM_FF_RunicVolleyShot.SM_FF_RunicVolleyShot"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicVolleyShot_256.T_Icon_RunicVolleyShot_256"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicVolleyShot_512.T_Icon_RunicVolleyShot_512"),
		  TEXT("Desc_CartridgeChaos") },
		// Tier 9 Ascendant Arcana Fluids, Components, End-Game Fuel & Spire Phase 5 Payloads
		{ TEXT("/Game/FactoryGame/Resource/Parts/DarkEnergy/Desc_DarkEnergy.Desc_DarkEnergy_C"),
		  TEXT("Void Essence"), TEXT("Void Essence"),
		  TEXT("Dense abyssal amethyst-crimson essence released as a byproduct of Arcane Singularity Forges, or directly transmuted from Awakened Astral Matter on the Celestial Transmutation Altar."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_VoidEssence_256.T_Icon_VoidEssence_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_VoidEssence_512.T_Icon_VoidEssence_512"),
		  TEXT("Desc_DarkEnergy") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/QuantumEnergy/Desc_QuantumEnergy.Desc_QuantumEnergy_C"),
		  TEXT("Starlight Condensate"), TEXT("Starlight"),
		  TEXT("Luminous aurora-gold celestial gas distilled on the Celestial Transmutation Altar from pure arcane power — required as a fluid catalyst for all recipes in the Arcane Singularity Forge."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_StarlightCondensate_256.T_Icon_StarlightCondensate_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_StarlightCondensate_512.T_Icon_StarlightCondensate_512"),
		  TEXT("Desc_QuantumEnergy") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Diamond/Desc_Diamond.Desc_Diamond_C"),
		  TEXT("Arcane Diamonds"), TEXT("Diamonds"),
		  TEXT("Flawless faceted mithril-clear diamonds compressed under extreme thermal alchemy in Resonance Monoliths or Calcinators."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_ArcaneDiamond.SM_FF_ArcaneDiamond"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneDiamond_256.T_Icon_ArcaneDiamond_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneDiamond_512.T_Icon_ArcaneDiamond_512"),
		  TEXT("Desc_Diamond") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/TimeCrystal/Desc_TimeCrystal.Desc_TimeCrystal_C"),
		  TEXT("Chrono-Shard"), TEXT("Chrono-Shard"),
		  TEXT("Temporally locked starlight prism suspended inside a twin Sun-Gold gimbal to stabilize high-order spacetime matrices."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_ChronoShard.SM_FF_ChronoShard"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoShard_256.T_Icon_ChronoShard_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoShard_512.T_Icon_ChronoShard_512"),
		  TEXT("Desc_TimeCrystal") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/FicsiteIngot/Desc_FicsiteIngot.Desc_FicsiteIngot_C"),
		  TEXT("Astral Ingot"), TEXT("Astral Ingot"),
		  TEXT("Tri-alloyed celestial bullion transmuted from Awakened Astral Matter and gilded ores on the Celestial Transmutation Altar."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AstralIngot.SM_FF_AstralIngot"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralIngot_256.T_Icon_AstralIngot_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralIngot_512.T_Icon_AstralIngot_512"),
		  TEXT("Desc_FicsiteIngot") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/FicsiteMesh/Desc_FicsiteMesh.Desc_FicsiteMesh_C"),
		  TEXT("Astral Sigil Lattice"), TEXT("Sigil Lattice"),
		  TEXT("Hexagonal filigree rune-mesh stamped from Astral Ingots to weave Mk.6 conduits and grand alchemical artefacts."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AstralSigilLattice.SM_FF_AstralSigilLattice"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralSigilLattice_256.T_Icon_AstralSigilLattice_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralSigilLattice_512.T_Icon_AstralSigilLattice_512"),
		  TEXT("Desc_FicsiteMesh") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/DarkMatter/Desc_DarkMatter.Desc_DarkMatter_C"),
		  TEXT("Crystallized Void Sphere"), TEXT("Void Sphere"),
		  TEXT("Miniaturized abyssal singularity condensed and bound inside an interlocking Sun-Gold rune cage."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_CrystallizedVoidSphere.SM_FF_CrystallizedVoidSphere"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CrystallizedVoidSphere_256.T_Icon_CrystallizedVoidSphere_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CrystallizedVoidSphere_512.T_Icon_CrystallizedVoidSphere_512"),
		  TEXT("Desc_DarkMatter") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/QuantumOscillator/Desc_QuantumOscillator.Desc_QuantumOscillator_C"),
		  TEXT("Reality Anchor"), TEXT("Reality Anchor"),
		  TEXT("Resonant tri-axis gyroscope anchoring spatial frequencies across Arcane Singularity Forges and Rift Gates."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_RealityAnchor.SM_FF_RealityAnchor"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_RealityAnchor_256.T_Icon_RealityAnchor_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_RealityAnchor_512.T_Icon_RealityAnchor_512"),
		  TEXT("Desc_QuantumOscillator") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/TemporalProcessor/Desc_TemporalProcessor.Desc_TemporalProcessor_C"),
		  TEXT("Chrono-Arcane Matrix"), TEXT("Chrono Matrix"),
		  TEXT("Pinnacle arcane cogitator weaving Chrono-Shards and Reality Anchors for spacetime-grade calculations."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_ChronoArcaneMatrix.SM_FF_ChronoArcaneMatrix"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoArcaneMatrix_256.T_Icon_ChronoArcaneMatrix_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoArcaneMatrix_512.T_Icon_ChronoArcaneMatrix_512"),
		  TEXT("Desc_TemporalProcessor") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SingularityCell/Desc_SingularityCell.Desc_SingularityCell_C"),
		  TEXT("Singularity Vessel"), TEXT("Singularity"),
		  TEXT("Hermetically warded crystal vessel cradling a captive void point — sustains linked Astral Gates for instantaneous travel."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_SingularityVessel.SM_FF_SingularityVessel"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SingularityVessel_256.T_Icon_SingularityVessel_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SingularityVessel_512.T_Icon_SingularityVessel_512"),
		  TEXT("Desc_SingularityCell") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/Ficsonium/Desc_Ficsonium.Desc_Ficsonium_C"),
		  TEXT("Ascendant Aetherium"), TEXT("Aetherium"),
		  TEXT("Dawn-gold & aurora-teal noble metal reclaimed cleanly by transmuting Spent Void-Ash with Starlight Condensate."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AscendantAetherium.SM_FF_AscendantAetherium"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AscendantAetherium_256.T_Icon_AscendantAetherium_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AscendantAetherium_512.T_Icon_AscendantAetherium_512"),
		  TEXT("Desc_Ficsonium") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/FicsoniumFuelRod/Desc_FicsoniumFuelRod.Desc_FicsoniumFuelRod_C"),
		  TEXT("Aetherium Mana Rod"), TEXT("Aetherium Rod"),
		  TEXT("Waste-free zenith reactor core machined from Ascendant Aetherium and Reality Anchors to drive Mana Core Reactors."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AetheriumManaRod.SM_FF_AetheriumManaRod"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AetheriumManaRod_256.T_Icon_AetheriumManaRod_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AetheriumManaRod_512.T_Icon_AetheriumManaRod_512"),
		  TEXT("Desc_FicsoniumFuelRod") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/AlienPowerFuel/Desc_AlienPowerFuel.Desc_AlienPowerFuel_C"),
		  TEXT("Astral Power Matrix"), TEXT("Power Matrix"),
		  TEXT("Radiant arcane prism matrix burned in Astral Ley-Line Augmenters to triple their realm-wide power amplification to 30%."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AstralPowerMatrix.SM_FF_AstralPowerMatrix"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralPowerMatrix_256.T_Icon_AstralPowerMatrix_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralPowerMatrix_512.T_Icon_AstralPowerMatrix_512"),
		  TEXT("Desc_AlienPowerFuel") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_10.Desc_SpaceElevatorPart_10_C"),
		  TEXT("The Philosopher's Stone"), TEXT("Phil. Stone"),
		  TEXT("The Grand Magnum Opus: a crimson-and-gold perfection crystal tempered from Chronometers and Sigil Lattices for Phase 5 of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_PhilosophersStone.SM_FF_PhilosophersStone"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_PhilosophersStone_256.T_Icon_PhilosophersStone_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_PhilosophersStone_512.T_Icon_PhilosophersStone_512"),
		  TEXT("Desc_SpaceElevatorPart_10") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_11.Desc_SpaceElevatorPart_11_C"),
		  TEXT("Astral Warp Vessel"), TEXT("Warp Vessel"),
		  TEXT("Sun-Gold celestial sky-ark cradling a captive Singularity Vessel and Star-Matter Core to crown Phase 5 of the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_AstralWarpVessel.SM_FF_AstralWarpVessel"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralWarpVessel_256.T_Icon_AstralWarpVessel_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralWarpVessel_512.T_Icon_AstralWarpVessel_512"),
		  TEXT("Desc_SpaceElevatorPart_11") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/SpaceElevatorParts/Desc_SpaceElevatorPart_12.Desc_SpaceElevatorPart_12_C"),
		  TEXT("Grand Grimoire Nexus"), TEXT("Grimoire Nexus"),
		  TEXT("Levitated tome-codex inscribed in Chrono-Arcane glyphs — final scholarly keystone uniting all nine realms atop the Spire of Ascension."),
		  TEXT("/FantisFactory/Tier09/Items/SM_FF_GrandGrimoireNexus.SM_FF_GrandGrimoireNexus"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_GrandGrimoireNexus_256.T_Icon_GrandGrimoireNexus_256"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_GrandGrimoireNexus_512.T_Icon_GrandGrimoireNexus_512"),
		  TEXT("Desc_SpaceElevatorPart_12") },
		// Additional Tier 0-8 Equipment, Alchemical Fluids & Vehicle Descriptors
		{ TEXT("/Game/FactoryGame/Resource/Equipment/StunSpear/BP_EquipmentDescriptorStunSpear.BP_EquipmentDescriptorStunSpear_C"),
		  TEXT("Thunder-Maul"), TEXT("Maul"),
		  TEXT("Heavy forged-steel flanged war-mace with a twisted iron haft that channels crackling arcane discharges on impact."),
		  TEXT("/FantisFactory/Tier03/Items/SM_FF_ThunderMaul_Item.SM_FF_ThunderMaul_Item"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_ThunderMaul_256.T_Icon_ThunderMaul_256"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_ThunderMaul_512.T_Icon_ThunderMaul_512"),
		  TEXT("BP_EquipmentDescriptorStunSpear") },
		{ TEXT("/Game/FactoryGame/Resource/Parts/DissolvedSilica/Desc_DissolvedSilica.Desc_DissolvedSilica_C"),
		  TEXT("Dissolved Silica"), TEXT("Liquid Silica"),
		  TEXT("Fine crystalline Silica suspended in Pure Spring Water during pressurized alchemical quartz refinement."),
		  nullptr, nullptr, nullptr, TEXT("Desc_DissolvedSilica") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/GolfCart/Desc_GolfCart.Desc_GolfCart_C"),
		  TEXT("Clockwork Automaton"), TEXT("Automaton"),
		  TEXT("A brass-and-copper wind-up guild automaton built on four spoked clockwork wheels with a quilted leather piggyback saddle and shoulder steering handles."),
		  TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Proxy.SM_FF_ClockworkAutomaton_Proxy"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_256.T_Icon_ClockworkAutomaton_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_512.T_Icon_ClockworkAutomaton_512"),
		  TEXT("Desc_GolfCart") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/GolfCart/Desc_GolfCartGold.Desc_GolfCartGold_C"),
		  TEXT("Gilded Clockwork Automaton"), TEXT("Gilded Bot"),
		  TEXT("A masterwork Sun-Gold-plated clockwork automaton upholstered in crimson guild leather, awarded only to the realm's most accomplished Grand Artificers."),
		  TEXT("/FantisFactory/Shop/Meshes/SM_FF_GildedAutomaton_Proxy.SM_FF_GildedAutomaton_Proxy"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton_256.T_Icon_GildedAutomaton_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton_512.T_Icon_GildedAutomaton_512"),
		  TEXT("Desc_GolfCartGold") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/Desc_VehiclePath_FactoryCart.Desc_VehiclePath_FactoryCart_C"),
		  TEXT("Clockwork Automaton Path"), TEXT("Automaton Path"),
		  TEXT("Recorded guild route marker guiding automated Clockwork Automatons through workshops and courtyards."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_256.T_Icon_ClockworkAutomaton_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_512.T_Icon_ClockworkAutomaton_512"),
		  TEXT("Desc_VehiclePath_FactoryCart") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/Desc_CyberWagon.Desc_CyberWagon_C"),
		  TEXT("Guild Timber Wagon"), TEXT("Wagon"),
		  TEXT("A sturdy oak-and-canvas guild freight wagon on four tall iron-rimmed spoked wheels, outfitted with a massive 48-slot cargo bed equal to an Industrial Storage Container."),
		  TEXT("/FantisFactory/Shop/Meshes/SM_FF_GuildTimberWagon_Proxy.SM_FF_GuildTimberWagon_Proxy"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_256.T_Icon_GuildTimberWagon_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_512.T_Icon_GuildTimberWagon_512"),
		  TEXT("Desc_CyberWagon") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/Cup/BP_EquipmentDescriptorCup.BP_EquipmentDescriptorCup_C"),
		  TEXT("Guild Artificer's Tankard"), TEXT("Tankard"),
		  TEXT("Sturdy pewter-and-oak guild tankard brewed to keep tireless artificers sharp through long nights at the forge."),
		  nullptr, nullptr, nullptr, TEXT("BP_EquipmentDescriptorCup") },
		{ TEXT("/Game/FactoryGame/Resource/Equipment/GoldenCup/BP_EquipmentDescriptorCupGold.BP_EquipmentDescriptorCupGold_C"),
		  TEXT("'Grand Artificer of the Realm' Chalice"), TEXT("Chalice"),
		  TEXT("Heavy gilded goblet commemorating full mastery of Elderglen's guild workshops and the Spire of Ascension."),
		  nullptr, nullptr, nullptr, TEXT("BP_EquipmentDescriptorCupGold") },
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
		  TEXT("Guild Shaping Mill"),
		  TEXT("Belt-driven timber-and-iron press, shear, and shaping mill that crafts Timber Planks, Wrought Iron Plates and Rods, Copper Wire, Cut Stone, and single-input guild fittings."),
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
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLift/Build_ConveyorAttachmentSplitterLift.Build_ConveyorAttachmentSplitterLift_C"),
		  TEXT("Timber Lift Splitter"),
		  TEXT("Vertical-shaft oak diverter box snapping directly onto Wooden Bucket Elevators to split items onto side roller belts."),
		  TEXT("Build_ConveyorAttachmentSplitterLift") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLift/Build_ConveyorAttachmentMergerLift.Build_ConveyorAttachmentMergerLift_C"),
		  TEXT("Timber Lift Merger"),
		  TEXT("Vertical-shaft oak-and-iron collector snapping directly onto Wooden Bucket Elevators to merge incoming side roller belts."),
		  TEXT("Build_ConveyorAttachmentMergerLift") },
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
		  TEXT("Braced timber watchtower with climbable oak ladder and open observation platform for surveying and building."),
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
		  TEXT("Tall timber-framed platform with heavy oak decking anchored over a light dressed-stone footing for uneven terrain."),
		  TEXT("Build_Foundation_8x4_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x1_01.Build_Ramp_8x1_01_C"),
		  TEXT("Timber Ramp (1m)"),
		  TEXT("Gentle timber-planked incline deck for walkways and terraced workshops."),
		  TEXT("Build_Ramp_8x1_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x2_01.Build_Ramp_8x2_01_C"),
		  TEXT("Timber Ramp (2m)"),
		  TEXT("Masonry-and-timber sloped causeway linking stepped workshop terraces."),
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
		  TEXT("Spring-tensioned oak launch deck on a dressed-stone plinth engineered to vault Artificers across workshop walls."),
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
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x1.Build_Foundation_Asphalt_8x1_C"),
		  TEXT("Basalt Cobblestone Foundation (1m)"),
		  TEXT("Heavy dark basalt cobble pavers set in mossy mortar (1m) with forged-iron corner brackets."),
		  TEXT("Build_Foundation_Asphalt_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x2.Build_Foundation_Asphalt_8x2_C"),
		  TEXT("Basalt Cobblestone Foundation (2m)"),
		  TEXT("Coursed basalt cobblestone foundry deck (2m) bound with riveted wrought-iron corner straps."),
		  TEXT("Build_Foundation_Asphalt_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x4.Build_Foundation_Asphalt_8x4_C"),
		  TEXT("Basalt Cobblestone Foundation (4m)"),
		  TEXT("Monumental dark basalt cobble bastion plinth (4m) for industrial yards and tramways."),
		  TEXT("Build_Foundation_Asphalt_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Build_Foundation_Metal_8x1.Build_Foundation_Metal_8x1_C"),
		  TEXT("Riveted Iron Decking (1m)"),
		  TEXT("Diamond-tread forged iron deck plate (1m) trimmed with riveted girders and brass dado bands."),
		  TEXT("Build_Foundation_Metal_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Build_Foundation_Metal_8x2.Build_Foundation_Metal_8x2_C"),
		  TEXT("Riveted Iron Decking (2m)"),
		  TEXT("Heavy diamond-tread wrought-iron platform (2m) built for heavy steamworks and forging floors."),
		  TEXT("Build_Foundation_Metal_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Build_Foundation_Metal_8x4.Build_Foundation_Metal_8x4_C"),
		  TEXT("Riveted Iron Decking (4m)"),
		  TEXT("Deep riveted iron industrial bulkhead plinth (4m) supporting high-mass arcane engines."),
		  TEXT("Build_Foundation_Metal_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x1.Build_Foundation_ConcretePolished_8x1_C"),
		  TEXT("Burnished Marble Flagstone (1m)"),
		  TEXT("Honed palace marble paver deck (1m) trimmed with gilded brass edge inlays."),
		  TEXT("Build_Foundation_ConcretePolished_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x2_2.Build_Foundation_ConcretePolished_8x2_2_C"),
		  TEXT("Burnished Marble Flagstone (2m)"),
		  TEXT("Thick honed marble courtyard slab (2m) inlaid with brushed brass dado bands."),
		  TEXT("Build_Foundation_ConcretePolished_8x2_2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x4.Build_Foundation_ConcretePolished_8x4_C"),
		  TEXT("Burnished Marble Flagstone (4m)"),
		  TEXT("Grand citadel plinth of veined honed marble (4m) with burnished brass corner piers."),
		  TEXT("Build_Foundation_ConcretePolished_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x1.Build_SteelWall_8x1_C"),
		  TEXT("Iron-Clad Bastion Wall (1m)"),
		  TEXT("Low riveted wrought-iron parapet plate (1m) with forged coping and vertical pilasters."),
		  TEXT("Build_SteelWall_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_8x4_02.Build_Wall_8x4_02_C"),
		  TEXT("Iron-Clad Bastion Wall (4m)"),
		  TEXT("Full-height lap-riveted iron bastion armor wall braced by forged structural pilasters."),
		  TEXT("Build_Wall_8x4_02") },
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
		  TEXT("Ribbed crystal-glass and brass pneumatic transit conduit propelling Artificers at high speed across the realm."),
		  TEXT("Build_PipeHyper") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Build_PipeHyperStart.Build_PipeHyperStart_C"),
		  TEXT("Pneumatic Intake Bell"),
		  TEXT("Aether-charged flared brass bell mouth accelerating Artificers seamlessly into Aether-Vane Pneumatic Tubes."),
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
		  TEXT("Symmetrical three-way crystal-glass and brass pneumatic junction routing transit tubes in all directions. Press [E] while approaching to cycle travel direction."),
		  TEXT("Build_HyperTubeJunction") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Build_HypertubeTJunction.Build_HypertubeTJunction_C"),
		  TEXT("Pneumatic Branch Manifold"),
		  TEXT("One-way 120-degree crystal-glass and brass pneumatic branch splitting a spur off an existing tube. Press [E] to choose a branch when entering from the single-trunk side; entering from either split end merges back onto the trunk."),
		  TEXT("Build_HypertubeTJunction") },
		// Tier 5 (The Alchemical Era) + Tier 5 MAM Companion Buildables
		{ TEXT("/Game/FactoryGame/Buildable/Factory/OilPump/Build_OilPump.Build_OilPump_C"),
		  TEXT("Ley-Line Extractor"),
		  TEXT("Timber-and-brass ley-line drilling derrick driving arcane siphons deep into Crude Aether reservoirs."),
		  TEXT("Build_OilPump") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C"),
		  TEXT("Distillation Alembic"),
		  TEXT("Towering wrought-iron, copper, and blown-glass distillation column separating Crude Aether into glass, resin, mercury, and spirits."),
		  TEXT("Build_OilRefinery") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Packager/Build_Packager.Build_Packager_C"),
		  TEXT("Alchemical Bottler"),
		  TEXT("Automated glass-flask filling, corking, and decanting station linking belted bottles with pressurized fluid pipes."),
		  TEXT("Build_Packager") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorFuel/Build_GeneratorFuel.Build_GeneratorFuel_C"),
		  TEXT("Aether Combustion Engine"),
		  TEXT("Heavy brass-and-glass arcane turbine burning Distilled Aether Spirits, Verdant Spirits, or Turbofuel Spirits to generate 250 MW."),
		  TEXT("Build_GeneratorFuel") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/IndustrialFluidContainer/Build_IndustrialTank.Build_IndustrialTank_C"),
		  TEXT("Grand Glass Cistern"),
		  TEXT("Monumental domed borosilicate and brass reservoir storing up to 2,400 m3 of distilled fluids and pressurized gases."),
		  TEXT("Build_IndustrialTank") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk4/Build_ConveyorBeltMk4.Build_ConveyorBeltMk4_C"),
		  TEXT("Mk.4 Runed Mithril-Inlaid Belt"),
		  TEXT("Alchemically cushioned indigo-slate and mithril trackway transporting up to 480 items/min."),
		  TEXT("Build_ConveyorBeltMk4") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk4/Build_ConveyorLiftMk4.Build_ConveyorLiftMk4_C"),
		  TEXT("Runed Mithril Lift Mk.4"),
		  TEXT("Indigo-slate and brass high-speed vertical conveyor elevating up to 480 items/min between workshop levels."),
		  TEXT("Build_ConveyorLiftMk4") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_FluidTruckStation.Build_FluidTruckStation_C"),
		  TEXT("Fluid Coach Depot"),
		  TEXT("Stone-and-copper overland tanker dock transferring pressurized liquids to and from Tanker Coaches alongside automated refueling."),
		  TEXT("Build_FluidTruckStation") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/Build_VehiclePath_Truck.Build_VehiclePath_Truck_C"),
		  TEXT("Heavy Steam-Wain Path"),
		  TEXT("Recorded guild route marker guiding automated Heavy Steam-Wains and Tanker Coaches between depots."),
		  TEXT("Build_VehiclePath_Truck") },
		{ TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/Build_VehiclePath_FactoryCart.Build_VehiclePath_FactoryCart_C"),
		  TEXT("Clockwork Automaton Path"),
		  TEXT("Recorded guild route marker guiding automated Clockwork Automatons through workshops and courtyards."),
		  TEXT("Build_VehiclePath_FactoryCart") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PriorityPowerSwitch/Build_PriorityPowerSwitch.Build_PriorityPowerSwitch_C"),
		  TEXT("Priority Cut-Off Lever"),
		  TEXT("Runic priority relay pedestal with an indexed bronze selector dial that sheds lower-priority circuits automatically before overloading."),
		  TEXT("Build_PriorityPowerSwitch") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorGeoThermal/Build_GeneratorGeoThermal.Build_GeneratorGeoThermal_C"),
		  TEXT("Geothermal Vent Tap"),
		  TEXT("Basalt-and-copper subterranean steam-vent harness drawing fluctuating heat directly from geyser fissures without fuel."),
		  TEXT("Build_GeneratorGeoThermal") },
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
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterSmart/Build_ConveyorAttachmentSplitterSmart.Build_ConveyorAttachmentSplitterSmart_C"),
		  TEXT("Runed Sorting Gate"),
		  TEXT("Arcane-governed three-way junction with programmable Runic Limiters directing specific wares onto designated left, center, or right belts."),
		  TEXT("Build_ConveyorAttachmentSplitterSmart") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLiftSmart/Build_ConveyorAttachmentSplitterSmartLift.Build_ConveyorAttachmentSplitterSmartLift_C"),
		  TEXT("Runed Lift Sorting Gate"),
		  TEXT("Vertical-shaft runed sorting junction snapping directly onto Conveyor Lifts to branch sorted items across elevations."),
		  TEXT("Build_ConveyorAttachmentSplitterSmartLift") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerPriority/Build_ConveyorAttachmentMergerPriority.Build_ConveyorAttachmentMergerPriority_C"),
		  TEXT("Priority Merger"),
		  TEXT("Sun-Gold-tuned belt confluence letting high-priority supply lines feed freely before secondary intakes draw down."),
		  TEXT("Build_ConveyorAttachmentMergerPriority") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLiftPriority/Build_ConveyorAttachmentMergerPriorityLift.Build_ConveyorAttachmentMergerPriorityLift_C"),
		  TEXT("Priority Lift Merger"),
		  TEXT("Vertical-shaft priority confluence uniting incoming conveyor lanes cleanly into a Conveyor Lift column."),
		  TEXT("Build_ConveyorAttachmentMergerPriorityLift") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerSwitch/Build_PowerSwitch.Build_PowerSwitch_C"),
		  TEXT("Conduit Cut-Off Lever"),
		  TEXT("Masonry-and-brass circuit isolator with a manual throw handle for separating named arcane power grids at will."),
		  TEXT("Build_PowerSwitch") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CentralStorage/Build_CentralStorage.Build_CentralStorage_C"),
		  TEXT("Dimensional Rift Vault"),
		  TEXT("Mercer-powered basalt reliquary continuously uploading belt-fed wares directly into the Guild Master's extra-planar Pocket Vault."),
		  TEXT("Build_CentralStorage") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PortalPotty/Build_PortalPotty.Build_PortalPotty_C"),
		  TEXT("Void Privy"),
		  TEXT("Discreet oak-and-iron guild field privy rigged to a miniature planar siphon. Keep your boots dry during long expeditions."),
		  TEXT("Build_PortalPotty") },

		// Awesome Shop Full Structural, Logistics & Architecture Sweep (Waves S1-S6)
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Build_ConveyorPoleWall.Build_ConveyorPoleWall_C"),
		  TEXT("Timber & Iron Wall Bracket"),
		  TEXT("Bolt-anchored wall corbel with brass roller saddle for running conveyor lanes flush along masonry walls."),
		  TEXT("Build_ConveyorPoleWall") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Build_ConveyorCeilingAttachment.Build_ConveyorCeilingAttachment_C"),
		  TEXT("Hanging Conveyor Cradle"),
		  TEXT("Overhead forged-iron ceiling hanger suspending roller belts neatly beneath vaulted halls."),
		  TEXT("Build_ConveyorCeilingAttachment") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/ConveyorHole/Build_ConveyorWallHole.Build_ConveyorWallHole_C"),
		  TEXT("Masonry Belt Aperture"),
		  TEXT("Chamfered stone-and-iron wall pass-through frame sealing belt penetrations across workshop walls."),
		  TEXT("Build_ConveyorWallHole") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Lift.Build_FoundationPassthrough_Lift_C"),
		  TEXT("Lift Shaft Floor Hatch"),
		  TEXT("Iron-collared floor hatchway routing Bucket and Clockwork Lifts cleanly through multi-story stone decks."),
		  TEXT("Build_FoundationPassthrough_Lift") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorMonitor/Build_ConveyorMonitor.Build_ConveyorMonitor_C"),
		  TEXT("Brass Tally Chronometer"),
		  TEXT("Clockwork flow counter with illuminated emerald readout dial measuring items per minute along any belt."),
		  TEXT("Build_ConveyorMonitor") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWall/Build_PipelineSupportWall.Build_PipelineSupportWall_C"),
		  TEXT("Brass Wall Pipe Corbel"),
		  TEXT("Wall-mounted wrought-iron bracket cradling copper fluid pipes securely against masonry elevations."),
		  TEXT("Build_PipelineSupportWall") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWallHole/Build_PipelineSupportWallHole.Build_PipelineSupportWallHole_C"),
		  TEXT("Brass Flange Wall Aperture"),
		  TEXT("Seated brass wall gland sealing copper conduits cleanly from room to room without leakage."),
		  TEXT("Build_PipelineSupportWallHole") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Pipe.Build_FoundationPassthrough_Pipe_C"),
		  TEXT("Copper Pipe Floor Collar"),
		  TEXT("Brass-rimmed floor bushing guiding vertical pressurized pipes straight through masonry foundations."),
		  TEXT("Build_FoundationPassthrough_Pipe") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Build_HyperTubeWallSupport.Build_HyperTubeWallSupport_C"),
		  TEXT("Aether Tube Wall Cradle"),
		  TEXT("Cantilevered wrought-iron and brass ring corbel carrying pneumatic transit tubes along exterior walls."),
		  TEXT("Build_HyperTubeWallSupport") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Build_HyperTubeWallHole.Build_HyperTubeWallHole_C"),
		  TEXT("Aether Tube Wall Ring"),
		  TEXT("Gilded basalt portal collar sealing pneumatic courier tubes where they breach workshop walls."),
		  TEXT("Build_HyperTubeWallHole") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Hypertube.Build_FoundationPassthrough_Hypertube_C"),
		  TEXT("Aether Tube Floor Seal"),
		  TEXT("Vertical brass-bound deck aperture guiding high-speed pneumatic tubes cleanly between floors."),
		  TEXT("Build_FoundationPassthrough_Hypertube") },

		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall.Build_PowerPoleWall_C"),
		  TEXT("Wall Conduit Sconce Mk.1"),
		  TEXT("Wrought-iron and amber-glass wall insulator distributing guild current across four copper leads."),
		  TEXT("Build_PowerPoleWall") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall_Mk2.Build_PowerPoleWall_Mk2_C"),
		  TEXT("Brass Conduit Sconce Mk.2"),
		  TEXT("Twin-collar brass wall insulator with Azure Quartz core supporting seven high-capacity leads."),
		  TEXT("Build_PowerPoleWall_Mk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall_Mk3.Build_PowerPoleWall_Mk3_C"),
		  TEXT("Sun-Gold Conduit Sconce Mk.3"),
		  TEXT("Gilded arcane-ruby wall insulator handling ten heavy grid leads across citadel stonework."),
		  TEXT("Build_PowerPoleWall_Mk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble.Build_PowerPoleWallDouble_C"),
		  TEXT("Twin-Side Wall Sconce Mk.1"),
		  TEXT("Through-wall double-headed iron sconce passing power grids cleanly from exterior to interior bays."),
		  TEXT("Build_PowerPoleWallDouble") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble_Mk2.Build_PowerPoleWallDouble_Mk2_C"),
		  TEXT("Twin-Side Brass Sconce Mk.2"),
		  TEXT("Through-wall double brass insulator routing seven-lead circuits across structural walls."),
		  TEXT("Build_PowerPoleWallDouble_Mk2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble_Mk3.Build_PowerPoleWallDouble_Mk3_C"),
		  TEXT("Twin-Side Sun-Gold Sconce Mk.3"),
		  TEXT("Double-ended gilded Sun-Gold wall conduit bridging ten high-load arcane lines through walls."),
		  TEXT("Build_PowerPoleWallDouble_Mk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/StackableShelf/Build_StackableShelf.Build_StackableShelf_C"),
		  TEXT("Oak Workshop Rack"),
		  TEXT("Stackable oak-and-iron guild shelving bay built to organize tools, parts, and reagent chests."),
		  TEXT("Build_StackableShelf") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageMedkit.Build_StorageMedkit_C"),
		  TEXT("Apothecary Supply Chest"),
		  TEXT("Emerald-crested oak-and-brass guild chest reserved for curatives, elixirs, and field kits."),
		  TEXT("Build_StorageMedkit") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageHazard.Build_StorageHazard_C"),
		  TEXT("Alchemist's Reagent Chest"),
		  TEXT("Sun-Gold-trimmed volatile reagent coffer safeguarding blasting charges and reactive stores."),
		  TEXT("Build_StorageHazard") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Vent/Build_LargeFan.Build_LargeFan_C"),
		  TEXT("Timber Draft Wheel"),
		  TEXT("Belt-driven oak-bladed exhaust fan drawing forge heat and alchemy fumes out of stone halls."),
		  TEXT("Build_LargeFan") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Vent/Build_LargeVent.Build_LargeVent_C"),
		  TEXT("Iron Louvre Grate"),
		  TEXT("Riveted wrought-iron facade louver admitting cool valley air while keeping rain and embers out."),
		  TEXT("Build_LargeVent") },

		{ TEXT("/Game/FactoryGame/Buildable/Factory/StreetLight/Build_StreetLight.Build_StreetLight_C"),
		  TEXT("Wrought-Iron Street Lantern"),
		  TEXT("Crooked wrought-iron lamp standard cradling a dual-ember guild lantern along workshop roads."),
		  TEXT("Build_StreetLight") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CeilingLight/Build_CeilingLight.Build_CeilingLight_C"),
		  TEXT("Hall Brass Chandelier"),
		  TEXT("Suspended wrought-iron and brass pendant rig bathing grand foundry ceilings in warm lantern light."),
		  TEXT("Build_CeilingLight") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Build_FloodlightPole.Build_FloodlightPole_C"),
		  TEXT("Watchtower Beacon Mast"),
		  TEXT("Tall iron-braced beacon tower mounting twin directional guild lanterns over open quarry yards."),
		  TEXT("Build_FloodlightPole") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Build_FloodlightWall.Build_FloodlightWall_C"),
		  TEXT("Wall Beacon Sconce"),
		  TEXT("Wall-mounted twin spotlight lantern casting bright directional beams from keep battlements."),
		  TEXT("Build_FloodlightWall") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/LightsControlPanel/Build_LightsControlPanel.Build_LightsControlPanel_C"),
		  TEXT("Lantern Dimming Switchboard"),
		  TEXT("Brass dial-and-lever console governing brightness, tint, and night timers for connected lamps."),
		  TEXT("Build_LightsControlPanel") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_Gate_Automated_8x4.Build_Gate_Automated_8x4_C"),
		  TEXT("Iron-Bound Keep Gate"),
		  TEXT("Tall stone archway fitted with twin oak-and-iron carriageway doors opening for approaching carts."),
		  TEXT("Build_Gate_Automated_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_BigGarageDoor_16x8.Build_BigGarageDoor_16x8_C"),
		  TEXT("Grand Coach-House Arch"),
		  TEXT("Massive 16x8m fortified oak-and-masonry portcullis archway sizing wide depots for Steam Coaches."),
		  TEXT("Build_BigGarageDoor_16x8") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_BigGarageDoor_16x8_Concrete.Build_BigGarageDoor_16x8_Concrete_C"),
		  TEXT("Ashlar Grand Coach-House Arch"),
		  TEXT("Cut-stone reinforced 16x8m grand coachway archway matching dressed stone fortresses."),
		  TEXT("Build_BigGarageDoor_16x8_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_BigGarageDoor_16x8_Steel.Build_BigGarageDoor_16x8_Steel_C"),
		  TEXT("Ironclad Grand Coach-House Arch"),
		  TEXT("Heavy wrought-iron trimmed 16x8m foundry portal for rolling coach and rail depots."),
		  TEXT("Build_BigGarageDoor_16x8_Steel") },

		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkStraight.Build_CatwalkStraight_C"),
		  TEXT("Wrought-Iron Catwalk Straight"),
		  TEXT("Narrow riveted iron-and-oak inspection walkway with raised brass-tipped safety balustrades."),
		  TEXT("Build_CatwalkStraight") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkCorner.Build_CatwalkCorner_C"),
		  TEXT("Wrought-Iron Catwalk Corner"),
		  TEXT("Ninety-degree elevated iron inspection catwalk turning neatly around tall furnace stacks."),
		  TEXT("Build_CatwalkCorner") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkT.Build_CatwalkT_C"),
		  TEXT("Wrought-Iron Catwalk T-Junction"),
		  TEXT("Three-way elevated iron catwalk branching gallery walkways along multi-bay halls."),
		  TEXT("Build_CatwalkT") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkCross.Build_CatwalkCross_C"),
		  TEXT("Wrought-Iron Catwalk Crossing"),
		  TEXT("Four-way elevated iron gantry intersection uniting overhead inspection galleries."),
		  TEXT("Build_CatwalkCross") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkRamp.Build_CatwalkRamp_C"),
		  TEXT("Wrought-Iron Catwalk Ramp"),
		  TEXT("Sloped oak-slatted iron ramp climbing smoothly across half-floor machinery elevations."),
		  TEXT("Build_CatwalkRamp") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkStairs.Build_CatwalkStairs_C"),
		  TEXT("Wrought-Iron Catwalk Stairs"),
		  TEXT("Steep oak-tread wrought-iron staircase linking elevated catwalk decks."),
		  TEXT("Build_CatwalkStairs") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Build_Elevator.Build_Elevator_C"),
		  TEXT("Clockwork Personnel Lift"),
		  TEXT("Dressed-stone lift tower housing a brass-grilled mahogany passenger cab between floors."),
		  TEXT("Build_Elevator") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Build_ElevatorFloorStop.Build_ElevatorFloorStop_C"),
		  TEXT("Clockwork Lift Landing"),
		  TEXT("Masonry elevator landing vestibule with sliding glazed doors, sconces, and ember call button."),
		  TEXT("Build_ElevatorFloorStop") },

		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Fence_01.Build_Fence_01_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts marking safe walkways around workshops."),
		  TEXT("Build_Fence_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x1_R.Build_FenceRamp_8x1_R_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 1m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x1_R") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x1_L.Build_FenceRamp_8x1_L_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 1m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x1_L") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x2_R.Build_FenceRamp_8x2_R_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 2m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x2_R") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x2_L.Build_FenceRamp_8x2_L_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 2m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x2_L") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x4_R.Build_FenceRamp_8x4_R_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 4m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x4_R") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x4_L.Build_FenceRamp_8x4_L_C"),
		  TEXT("Timber & Iron Fence"),
		  TEXT("Chamfered oak rails strapped to iron posts sloped neatly along 4m stone and timber ramps."),
		  TEXT("Build_FenceRamp_8x4_L") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Stair/Build_Stairs_Left_01.Build_Stairs_Left_01_C"),
		  TEXT("Timber Switchback Stairs (Left)"),
		  TEXT("Oak-tread switchback staircase framed in wrought-iron stringers and dressed stone landings, turning left."),
		  TEXT("Build_Stairs_Left_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Stair/Build_Stairs_Right_01.Build_Stairs_Right_01_C"),
		  TEXT("Timber Switchback Stairs (Right)"),
		  TEXT("Oak-tread switchback staircase framed in wrought-iron stringers and dressed stone landings, turning right."),
		  TEXT("Build_Stairs_Right_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Railing_01.Build_Railing_01_C"),
		  TEXT("Wrought-Iron Guard Railing"),
		  TEXT("Picket-iron balustrade topped by a broad oak handrail along elevated decks and cliffs."),
		  TEXT("Build_Railing_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x1_01.Build_SM_RailingRamp_8x1_01_C"),
		  TEXT("Wrought-Iron Guard Railing"),
		  TEXT("Picket-iron balustrade topped by a broad oak handrail sloped cleanly along 1m ramps."),
		  TEXT("Build_SM_RailingRamp_8x1_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x2_01.Build_SM_RailingRamp_8x2_01_C"),
		  TEXT("Wrought-Iron Guard Railing"),
		  TEXT("Picket-iron balustrade topped by a broad oak handrail sloped cleanly along 2m ramps."),
		  TEXT("Build_SM_RailingRamp_8x2_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x4_01.Build_SM_RailingRamp_8x4_01_C"),
		  TEXT("Wrought-Iron Guard Railing"),
		  TEXT("Picket-iron balustrade topped by a broad oak handrail sloped cleanly along 4m ramps."),
		  TEXT("Build_SM_RailingRamp_8x4_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Build_TarpFence.Build_TarpFence_C"),
		  TEXT("Canvas Palisade Screen"),
		  TEXT("Sail-cloth stretched taut across braced oak frames shielding workyards from crosswinds."),
		  TEXT("Build_TarpFence") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Build_ChainLinkFence.Build_ChainLinkFence_C"),
		  TEXT("Spiked Iron Picket Fence"),
		  TEXT("Close-set wrought-iron spear-tipped palisade anchored into a dressed stone curb."),
		  TEXT("Build_ChainLinkFence") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Concrete_Barrier_01.Build_Concrete_Barrier_01_C"),
		  TEXT("Carved Stone Coachway Barrier"),
		  TEXT("Heavy beveled ashlar traffic block with brass cap protecting colonnades from stray coaches."),
		  TEXT("Build_Concrete_Barrier_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Build_Barrier_Low_01.Build_Barrier_Low_01_C"),
		  TEXT("Low Ashlar Parapet"),
		  TEXT("Knee-high cut-stone parapet wall edging open balconies and loading terraces."),
		  TEXT("Build_Barrier_Low_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Build_Barrier_Tall_01.Build_Barrier_Tall_01_C"),
		  TEXT("Crenellated Keep Battlement"),
		  TEXT("Shoulder-high stone battlement topped with wrought-iron copings for fortress parapets."),
		  TEXT("Build_Barrier_Tall_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Barrier_Corner.Build_Barrier_Corner_C"),
		  TEXT("Corner Bollard Pier"),
		  TEXT("Brass-capped rubble stone corner post anchoring barrier runs and gate approaches."),
		  TEXT("Build_Barrier_Corner") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Flat_Frame_01.Build_Flat_Frame_01_C"),
		  TEXT("Iron-Trimmed Joist Deck"),
		  TEXT("Open oak-and-iron structural grid platform letting conduits and pipes pass cleanly through."),
		  TEXT("Build_Flat_Frame_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_Frame_01.Build_Foundation_Frame_01_C"),
		  TEXT("Braced Timber-Iron Scaffolding 4m"),
		  TEXT("Four-meter open timber-and-iron lattice bay supporting heavy aqueducts and elevated halls."),
		  TEXT("Build_Foundation_Frame_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_FoundationGlass_01.Build_FoundationGlass_01_C"),
		  TEXT("Mullioned Skylight Deck"),
		  TEXT("Dressed stone border framing heavy leaded skylight glass panes across workshop floors."),
		  TEXT("Build_FoundationGlass_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Frame_01.Build_Ramp_Frame_01_C"),
		  TEXT("Open-Truss Bridge Ramp 4m"),
		  TEXT("Sloped oak-rung wrought-iron trestle ramp bridging elevation changes cleanly."),
		  TEXT("Build_Ramp_Frame_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Frame_Inverted_01.Build_Ramp_Frame_Inverted_01_C"),
		  TEXT("Inverted Truss Bracket Ramp 4m"),
		  TEXT("Inverted open-lattice truss under-brace supporting overhanging keep galleries."),
		  TEXT("Build_Ramp_Frame_Inverted_01") },

		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarBase.Build_PillarBase_C"),
		  TEXT("Grand Masonry Plinth Base"),
		  TEXT("Flared castle-brick plinth on a dark basalt footing seating colossal 4m structural columns."),
		  TEXT("Build_PillarBase") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarTop.Build_PillarTop_C"),
		  TEXT("Grand Corbel Capital"),
		  TEXT("Flared cut-stone column capital topped by a broad basalt abacus for vaulted spans."),
		  TEXT("Build_PillarTop") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle.Build_PillarMiddle_C"),
		  TEXT("Forged Iron Column 4m"),
		  TEXT("Box-flanged wrought-iron column bound in brass bands for heavy foundry bays."),
		  TEXT("Build_PillarMiddle") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle_Concrete.Build_PillarMiddle_Concrete_C"),
		  TEXT("Dressed Ashlar Column 4m"),
		  TEXT("Cut-limestone pier column banded in brass over a castle-brick socle."),
		  TEXT("Build_PillarMiddle_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle_Frame.Build_PillarMiddle_Frame_C"),
		  TEXT("Braced Lattice Pier 4m"),
		  TEXT("Open wrought-iron diagonal truss column framed with oak and brass bearing plates."),
		  TEXT("Build_PillarMiddle_Frame") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Metal.Build_Pillar_Small_Metal_C"),
		  TEXT("Small Iron Pier 2m"),
		  TEXT("Slender two-meter flanged wrought-iron column accented with brass tie-plates."),
		  TEXT("Build_Pillar_Small_Metal") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Concrete.Build_Pillar_Small_Concrete_C"),
		  TEXT("Small Ashlar Pier 2m"),
		  TEXT("Compact dressed-stone pier column trimmed with wrought-iron caps and brass belly band."),
		  TEXT("Build_Pillar_Small_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Frame.Build_Pillar_Small_Frame_C"),
		  TEXT("Small Lattice Pier 2m"),
		  TEXT("Slender cross-braced iron-and-oak lattice column for upper catwalk supports."),
		  TEXT("Build_Pillar_Small_Frame") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_PillarBase_Small.Build_PillarBase_Small_C"),
		  TEXT("Small Masonry Plinth Base"),
		  TEXT("Chamfered basalt-and-stone pedestal anchoring slender 2m guild columns."),
		  TEXT("Build_PillarBase_Small") },

		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam.Build_Beam_C"),
		  TEXT("Wrought-Iron Girder Beam"),
		  TEXT("Free-placed structural H-iron girder reinforced with riveted brass web stiffeners."),
		  TEXT("Build_Beam") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Painted.Build_Beam_Painted_C"),
		  TEXT("Banded Heavy Oak Timber"),
		  TEXT("Rough-hewn structural oak beam strapped in wrought iron and brass collar bands."),
		  TEXT("Build_Beam_Painted") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Concrete.Build_Beam_Concrete_C"),
		  TEXT("Cut Stone Lintel Beam"),
		  TEXT("Iron-strapped dressed stone beam for spanning grand workshop openings and bridges."),
		  TEXT("Build_Beam_Concrete") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cross.Build_Beam_Cross_C"),
		  TEXT("Lattice Cross-Truss Beam"),
		  TEXT("Open X-braced wrought-iron box truss centered with forged brass gusset plates."),
		  TEXT("Build_Beam_Cross") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_H.Build_Beam_H_C"),
		  TEXT("Heavy Forged H-Beam"),
		  TEXT("Stout wrought-iron H-section structural beam fitted with an inner brass web rib."),
		  TEXT("Build_Beam_H") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Shelf.Build_Beam_Shelf_C"),
		  TEXT("Oak-Inlaid Wall Cornice"),
		  TEXT("Iron C-channel corbel beam inlaid with warm oak backing and brass key strap."),
		  TEXT("Build_Beam_Shelf") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cable.Build_Beam_Cable_C"),
		  TEXT("Heavy Iron Mooring Chain"),
		  TEXT("Free-span forged-iron suspension chain dotted with brass master links for hanging cranes."),
		  TEXT("Build_Beam_Cable") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cable_Cluster.Build_Beam_Cable_Cluster_C"),
		  TEXT("Tri-Strand Suspension Chains"),
		  TEXT("Bundled triple iron mooring chains bound through heavy brass spreader collars."),
		  TEXT("Build_Beam_Cable_Cluster") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Connector.Build_Beam_Connector_C"),
		  TEXT("Forged Beam Joinery Block"),
		  TEXT("Iron-and-oak corner junction cube strapping intersecting beams tightly with a brass band."),
		  TEXT("Build_Beam_Connector") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Connector_Double.Build_Beam_Connector_Double_C"),
		  TEXT("Twin Beam Joinery Block"),
		  TEXT("Double-width iron-and-oak truss hub joining parallel girder spans cleanly."),
		  TEXT("Build_Beam_Connector_Double") },
		{ TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Support.Build_Beam_Support_C"),
		  TEXT("Plinth Beam Pedestal"),
		  TEXT("Compact basalt-and-iron anchor shoe terminating free beams into floors or walls."),
		  TEXT("Build_Beam_Support") },

		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_01.Build_Roof_Orange_01_C"),
		  TEXT("Flat Slate & Oak Roof"),
		  TEXT("Low-profile basalt slate roof deck trimmed with proud oak verges and brass gutter fascia."),
		  TEXT("Build_Roof_Orange_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_02.Build_Roof_Orange_02_C"),
		  TEXT("Shallow Slate Roof 1m"),
		  TEXT("Gentle 1m pitch basalt-slate roof framed over exposed oak rafters."),
		  TEXT("Build_Roof_Orange_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_03.Build_Roof_Orange_03_C"),
		  TEXT("Workshop Slate Roof 2m"),
		  TEXT("Medium 2m pitch guild hall slate roof trimmed in warm oak and brass eaves."),
		  TEXT("Build_Roof_Orange_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_04.Build_Roof_Orange_04_C"),
		  TEXT("Steep Gable Slate Roof 4m"),
		  TEXT("Steep medieval 4m pitch slate roof with heavy iron ridge cap and exposed rafters."),
		  TEXT("Build_Roof_Orange_04") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_01.Build_Roof_Orange_InCorner_01_C"),
		  TEXT("Shallow Slate Valley Corner 1m"),
		  TEXT("Inward valley-gutter roof transition seamlessly uniting perpendicular 1m slate roofs."),
		  TEXT("Build_Roof_Orange_InCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_02.Build_Roof_Orange_InCorner_02_C"),
		  TEXT("Workshop Slate Valley Corner 2m"),
		  TEXT("Diagonal brass-lined valley roof corner uniting meeting 2m hall gables."),
		  TEXT("Build_Roof_Orange_InCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_03.Build_Roof_Orange_InCorner_03_C"),
		  TEXT("Steep Slate Valley Corner 4m"),
		  TEXT("High-pitch diagonal valley roof module joining towering 4m keep wings."),
		  TEXT("Build_Roof_Orange_InCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_01.Build_Roof_Orange_OutCorner_01_C"),
		  TEXT("Shallow Slate Hip Corner 1m"),
		  TEXT("Outward hipped roof corner with iron ridge seam turning 1m slate eaves around corners."),
		  TEXT("Build_Roof_Orange_OutCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_02.Build_Roof_Orange_OutCorner_02_C"),
		  TEXT("Workshop Slate Hip Corner 2m"),
		  TEXT("Hipped basalt-slate outer corner capped with an iron seam and brass finial."),
		  TEXT("Build_Roof_Orange_OutCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_03.Build_Roof_Orange_OutCorner_03_C"),
		  TEXT("Steep Slate Hip Corner 4m"),
		  TEXT("Steep hipped turret roof corner turning 4m workshop gables cleanly."),
		  TEXT("Build_Roof_Orange_OutCorner_03") },

		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_01.Build_Roof_Tar_01_C"),
		  TEXT("Flat Thatched Roof"),
		  TEXT("Thick hand-combed reed thatch roof deck lashed down beneath mahogany battens over warm oak rafters."),
		  TEXT("Build_Roof_Tar_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_02.Build_Roof_Tar_02_C"),
		  TEXT("Shallow Thatched Roof 1m"),
		  TEXT("Gentle 1m pitch golden-straw thatched roof framed with exposed oak rafters and lashed ridge poles."),
		  TEXT("Build_Roof_Tar_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_03.Build_Roof_Tar_03_C"),
		  TEXT("Cottage Thatched Roof 2m"),
		  TEXT("Classic 2m pitch medieval combed-reed thatch roof with thick overhanging eaves and crossed ridge poles."),
		  TEXT("Build_Roof_Tar_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_04.Build_Roof_Tar_04_C"),
		  TEXT("Steep Gable Thatched Roof 4m"),
		  TEXT("Steep high-peaked 4m reed thatch gable shedding heavy mountain rains off deep cottage eaves."),
		  TEXT("Build_Roof_Tar_04") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_01.Build_Roof_Tar_InCorner_01_C"),
		  TEXT("Shallow Thatch Valley Corner 1m"),
		  TEXT("Inward valley-gutter thatched roof transition joining perpendicular 1m straw roof slopes cleanly."),
		  TEXT("Build_Roof_Tar_InCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_02.Build_Roof_Tar_InCorner_02_C"),
		  TEXT("Cottage Thatch Valley Corner 2m"),
		  TEXT("Forged-iron lined valley gutter uniting converging 2m combed-reed cottage roofs."),
		  TEXT("Build_Roof_Tar_InCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_03.Build_Roof_Tar_InCorner_03_C"),
		  TEXT("Steep Thatch Valley Corner 4m"),
		  TEXT("Steep diagonal valley-channel thatched corner uniting intersecting 4m inn gables."),
		  TEXT("Build_Roof_Tar_InCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_01.Build_Roof_Tar_OutCorner_01_C"),
		  TEXT("Shallow Thatch Hip Corner 1m"),
		  TEXT("Braided-straw outer hip corner wrapping 1m thatched eaves smoothly around building corners."),
		  TEXT("Build_Roof_Tar_OutCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_02.Build_Roof_Tar_OutCorner_02_C"),
		  TEXT("Cottage Thatch Hip Corner 2m"),
		  TEXT("Hipped golden-reed outer corner capped with lashed mahogany poles and iron finial."),
		  TEXT("Build_Roof_Tar_OutCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_03.Build_Roof_Tar_OutCorner_03_C"),
		  TEXT("Steep Thatch Hip Corner 4m"),
		  TEXT("Steep hipped cottage turret corner turning 4m thatched gables seamlessly around towers."),
		  TEXT("Build_Roof_Tar_OutCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_A_01.Build_Roof_A_01_C"),
		  TEXT("Patina Copper Roof (Flat)"),
		  TEXT("Flat standing-seam copper terrace deck weathered with verdigris over oak beams and brass flashing."),
		  TEXT("Build_Roof_A_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_A_02.Build_Roof_A_02_C"),
		  TEXT("Patina Copper Roof 1m"),
		  TEXT("Gentle 1m standing-seam patina copper slope with warm oak rafters and brass drip edge."),
		  TEXT("Build_Roof_A_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_A_03.Build_Roof_A_03_C"),
		  TEXT("Patina Copper Roof 2m"),
		  TEXT("Classic 2m pitched copper hall roof with burnished standing seams and verdigris weathering."),
		  TEXT("Build_Roof_A_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_A_04.Build_Roof_A_04_C"),
		  TEXT("Patina Copper Roof 4m"),
		  TEXT("Steep 4m cathedral-grade copper gable bay shed with rainwater-patinated green oxidation."),
		  TEXT("Build_Roof_A_04") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_InCorner_01.Build_Roof_Metal_InCorner_01_C"),
		  TEXT("Shallow Copper Valley Corner 1m"),
		  TEXT("Soldered copper valley gutter connecting intersecting 1m patina copper roof slopes."),
		  TEXT("Build_Roof_Metal_InCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_InCorner_02.Build_Roof_Metal_InCorner_02_C"),
		  TEXT("Pitched Copper Valley Corner 2m"),
		  TEXT("Reinforced copper-and-brass valley gutter uniting converging 2m hall gables."),
		  TEXT("Build_Roof_Metal_InCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_InCorner_03.Build_Roof_Metal_InCorner_03_C"),
		  TEXT("Steep Copper Valley Corner 4m"),
		  TEXT("Deep diagonal copper valley flashing linking intersecting 4m copper spire gables."),
		  TEXT("Build_Roof_Metal_InCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_OutCorner_01.Build_Roof_Metal_OutCorner_01_C"),
		  TEXT("Shallow Copper Hip Corner 1m"),
		  TEXT("Crimped standing-seam copper hip corner wrapping 1m roof eaves smoothly around corners."),
		  TEXT("Build_Roof_Metal_OutCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_OutCorner_02.Build_Roof_Metal_OutCorner_02_C"),
		  TEXT("Pitched Copper Hip Corner 2m"),
		  TEXT("Ribbed verdigris copper hip corner turning 2m pitched roofs cleanly around wings."),
		  TEXT("Build_Roof_Metal_OutCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Metal_OutCorner_03.Build_Roof_Metal_OutCorner_03_C"),
		  TEXT("Steep Copper Hip Corner 4m"),
		  TEXT("Towering 4m patina copper pavilion corner with standing-seam ribs and brass cap trim."),
		  TEXT("Build_Roof_Metal_OutCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_01.Build_Roof_Window_01_C"),
		  TEXT("Leaded Conservatory Roof (Flat)"),
		  TEXT("Flat overhead crystal skylight grid framed in wrought-iron transoms and oak fascia."),
		  TEXT("Build_Roof_Window_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_02.Build_Roof_Window_02_C"),
		  TEXT("Leaded Conservatory Roof 1m"),
		  TEXT("Low-pitch leaded glass atrium roof bathing workshops in natural daylight."),
		  TEXT("Build_Roof_Window_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_03.Build_Roof_Window_03_C"),
		  TEXT("Leaded Conservatory Roof 2m"),
		  TEXT("Arched botanical glasshouse roof bay leaded into heavy wrought-iron rafters."),
		  TEXT("Build_Roof_Window_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_04.Build_Roof_Window_04_C"),
		  TEXT("Leaded Conservatory Roof 4m"),
		  TEXT("Steep crystal observatory roof gable letting high-altitude light flood forge halls."),
		  TEXT("Build_Roof_Window_04") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_01.Build_Roof_Window_InCorner_01_C"),
		  TEXT("Shallow Conservatory Valley Corner 1m"),
		  TEXT("Forged iron valley mullion joining intersecting 1m leaded glasshouse roof slopes."),
		  TEXT("Build_Roof_Window_InCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_02.Build_Roof_Window_InCorner_02_C"),
		  TEXT("Pitched Conservatory Valley Corner 2m"),
		  TEXT("Heavy leaded-iron valley hip glazing converging 2m conservatory skylight bays."),
		  TEXT("Build_Roof_Window_InCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_03.Build_Roof_Window_InCorner_03_C"),
		  TEXT("Steep Conservatory Valley Corner 4m"),
		  TEXT("Soaring wrought-iron valley mullion uniting intersecting 4m crystal roof gables."),
		  TEXT("Build_Roof_Window_InCorner_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_01.Build_Roof_Window_OutCorner_01_C"),
		  TEXT("Shallow Conservatory Hip Corner 1m"),
		  TEXT("Glazed corner hip wrapping 1m leaded skylight eaves seamlessly around bays."),
		  TEXT("Build_Roof_Window_OutCorner_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_02.Build_Roof_Window_OutCorner_02_C"),
		  TEXT("Pitched Conservatory Hip Corner 2m"),
		  TEXT("Mitred wrought-iron and crystal hip turning 2m conservatory roofs around wings."),
		  TEXT("Build_Roof_Window_OutCorner_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_03.Build_Roof_Window_OutCorner_03_C"),
		  TEXT("Steep Conservatory Hip Corner 4m"),
		  TEXT("Octagonal glass pavilion corner crowning 4m botanical conservatory towers."),
		  TEXT("Build_Roof_Window_OutCorner_03") },

		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Huge.Build_StandaloneWidgetSign_Huge_C"),
		  TEXT("Grand Guild Hoarding 16x8"),
		  TEXT("Carved mahogany, iron, and corner-brass grand guild billboard displaying illuminated crests and notices."),
		  TEXT("Build_StandaloneWidgetSign_Huge") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Large.Build_StandaloneWidgetSign_Large_C"),
		  TEXT("Guild Hall Billboard 8x4"),
		  TEXT("Wide mahogany-framed guild notice board capped with corner brass escutcheons."),
		  TEXT("Build_StandaloneWidgetSign_Large") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Medium.Build_StandaloneWidgetSign_Medium_C"),
		  TEXT("Shopfront Hanging Board 2x1"),
		  TEXT("Compact mahogany and wrought-iron signboard with bracket mount for workshop bays."),
		  TEXT("Build_StandaloneWidgetSign_Medium") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Portrait.Build_StandaloneWidgetSign_Portrait_C"),
		  TEXT("Tall Banner Signboard 2x3"),
		  TEXT("Vertical mahogany guild banner frame displaying upright sigils and tallies."),
		  TEXT("Build_StandaloneWidgetSign_Portrait") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Small.Build_StandaloneWidgetSign_Small_C"),
		  TEXT("Vault Label Plaque 2x0.5"),
		  TEXT("Narrow mahogany-and-brass shelf nameplate labeling chests and conveyor lines."),
		  TEXT("Build_StandaloneWidgetSign_Small") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_SmallWide.Build_StandaloneWidgetSign_SmallWide_C"),
		  TEXT("Long Ledger Plaque 3x0.5"),
		  TEXT("Wide mahogany shelf plaque clearly lettering multi-bin storage aisles."),
		  TEXT("Build_StandaloneWidgetSign_SmallWide") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_SmallVeryWide.Build_StandaloneWidgetSign_SmallVeryWide_C"),
		  TEXT("Grand Hall Frieze Plaque 4x0.5"),
		  TEXT("Extra-wide mahogany nameplate spanning broad bloomery banks and depot doors."),
		  TEXT("Build_StandaloneWidgetSign_SmallVeryWide") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Square.Build_StandaloneWidgetSign_Square_C"),
		  TEXT("Heraldic Square Crest 2x2"),
		  TEXT("Two-meter square carved mahogany emblem board for machine facades and vaults."),
		  TEXT("Build_StandaloneWidgetSign_Square") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Square_Small.Build_StandaloneWidgetSign_Square_Small_C"),
		  TEXT("Workshop Crest Board 1x1"),
		  TEXT("One-meter square mahogany-and-brass heraldic marker for wall and column mounts."),
		  TEXT("Build_StandaloneWidgetSign_Square_Small") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Square_Tiny.Build_StandaloneWidgetSign_Square_Tiny_C"),
		  TEXT("Compact Sigil Medallion 0.5x0.5"),
		  TEXT("Half-meter mahogany-and-brass marker plate for labeling single pipes or hoppers."),
		  TEXT("Build_StandaloneWidgetSign_Square_Tiny") },
		// Tier 6 (Grand Railways, High-Pressure Conduits, Grand Drafting & MAM)
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Build_PipelineMK2.Build_PipelineMK2_C"),
		  TEXT("Mithril-Banded Pipe Mk.2"),
		  TEXT("High-pressure mithril-hooped pressure conduit rated to 600 m3/min of spring water, spirits, or steam, fitted with crystal flow sight rings."),
		  TEXT("Build_PipelineMK2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Build_PipelineMK2_NoIndicator.Build_PipelineMK2_NoIndicator_C"),
		  TEXT("Clean Mithril Pipe Mk.2"),
		  TEXT("Seamless mithril-banded high-pressure conduit rated to 600 m3/min without external flow sight rings."),
		  TEXT("Build_PipelineMK2_NoIndicator") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/PipePumpMk2/Build_PipelinePumpMK2.Build_PipelinePumpMK2_C"),
		  TEXT("Arcane Pressure Pump Mk.2"),
		  TEXT("Mithril-and-crystal pressure booster restoring up to 50 m of upward head pressure along high-flow pipelines."),
		  TEXT("Build_PipelinePumpMK2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_MK2.Build_BlueprintDesigner_MK2_C"),
		  TEXT("Grand Drafting Hall Mk.2"),
		  TEXT("Expanded 5x5x5 foundation guild design floor anchored by an illuminated Drafting Lectern for recording larger modular workshops."),
		  TEXT("Build_BlueprintDesigner_MK2") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Build_RailroadTrack.Build_RailroadTrack_C"),
		  TEXT("Runed Rail Track"),
		  TEXT("Heavy timber sleepers and glowing runic mithril-shod rails conducting arcane grid power smoothly across continents for trains."),
		  TEXT("Build_RailroadTrack") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainStation.Build_TrainStation_C"),
		  TEXT("Grand Railway Terminal"),
		  TEXT("Timber-gabled brick and mithril locomotive hall anchoring automated timetable stops and feeding power into connected rail networks."),
		  TEXT("Build_TrainStation") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStation.Build_TrainDockingStation_C"),
		  TEXT("Solid Freight Platform"),
		  TEXT("Overhead mithril gantry crane and brick cargo hall transferring belted solid wares rapidly into or out of Guild Freight Carriages."),
		  TEXT("Build_TrainDockingStation") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStationLiquid.Build_TrainDockingStationLiquid_C"),
		  TEXT("Fluid Freight Platform"),
		  TEXT("Elevated copper-domed glass cistern dock pumping bulk liquids and gases cleanly to and from tanker Freight Carriages."),
		  TEXT("Build_TrainDockingStationLiquid") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty.Build_TrainPlatformEmpty_C"),
		  TEXT("Stone Rail Platform"),
		  TEXT("Dressed-stone trackside foundation bay spacing out long freight consists alongside terminals and docks."),
		  TEXT("Build_TrainPlatformEmpty") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty_02.Build_TrainPlatformEmpty_02_C"),
		  TEXT("Catwalk Rail Platform"),
		  TEXT("Trackside oak-and-iron inspection catwalk platform allowing Artificers to walk safely along parked rail consists."),
		  TEXT("Build_TrainPlatformEmpty_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Build_RailroadBlockSignal.Build_RailroadBlockSignal_C"),
		  TEXT("Arcane Block Semaphore"),
		  TEXT("Wrought-iron railway post crowned with an illuminated crystal semaphore dividing tracks into safe single-train blocks."),
		  TEXT("Build_RailroadBlockSignal") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Build_RailroadPathSignal.Build_RailroadPathSignal_C"),
		  TEXT("Arcane Path Semaphore"),
		  TEXT("Sun-Gold and mithril multi-route semaphore reserving collision-free junction paths for approaching Runed Locomotives."),
		  TEXT("Build_RailroadPathSignal") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Train/EndStop/Build_RailroadEndStop.Build_RailroadEndStop_C"),
		  TEXT("Iron Buffer Stop"),
		  TEXT("Heavy timber and forged-iron track terminus capped with twin brass warning lanterns."),
		  TEXT("Build_RailroadEndStop") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterProgrammable/Build_ConveyorAttachmentSplitterProgrammable.Build_ConveyorAttachmentSplitterProgrammable_C"),
		  TEXT("Arcane Programmable Splitter"),
		  TEXT("Mithril-and-Sun-Gold sorting manifold supporting multiple simultaneous item rules and overflow channels per belt exit."),
		  TEXT("Build_ConveyorAttachmentSplitterProgrammable") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLiftProgrammable/Build_ConveyorAttachmentSplitterProgrammableLift.Build_ConveyorAttachmentSplitterProgrammableLift_C"),
		  TEXT("Arcane Programmable Lift Splitter"),
		  TEXT("Vertical lift-mounted arcane sorting manifold branching multiple filtered item rules directly out of a Conveyor Lift."),
		  TEXT("Build_ConveyorAttachmentSplitterProgrammableLift") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/RadarTower/Build_RadarTower.Build_RadarTower_C"),
		  TEXT("Astral Scrying Spire"),
		  TEXT("Monumental lattice-iron watchtower crowned with a rotating celestial astrolabe that charts nearby resource seams, relics, and terrain across the realm."),
		  TEXT("Build_RadarTower") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/Build_AlienPowerBuilding.Build_AlienPowerBuilding_C"),
		  TEXT("Astral Ley-Line Augmenter"),
		  TEXT("Octagonal scrying dais amplifying total kingdom power capacity by 10% plus 500 MW around a levitating Somersloop crystal core."),
		  TEXT("Build_AlienPowerBuilding") },
		// Tier 7–8 Production, Logistics & Extraction Buildings
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Build_Blender.Build_Blender_C"),
		  TEXT("Pressurized Alchemical Calcinator"),
		  TEXT("Four-port basalt-and-brass twin-alembic cauldron fusing solids, volatile liquids, and vapors into refined Sky-Silver, Starlight Aqua Regia, and high reagents."),
		  TEXT("Build_Blender") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk5/Build_ConveyorBeltMk5.Build_ConveyorBeltMk5_C"),
		  TEXT("Levitation Stream Belt Mk.5"),
		  TEXT("Sky-Silver and cyan ley-channel conveyor gliding up to 780 wares per minute along frictionless levitating rollers."),
		  TEXT("Build_ConveyorBeltMk5") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk5/Build_ConveyorLiftMk5.Build_ConveyorLiftMk5_C"),
		  TEXT("Levitation Stream Lift Mk.5"),
		  TEXT("Vertical Sky-Silver levitation shaft hoisting up to 780 wares per minute effortlessly between terraced guild decks."),
		  TEXT("Build_ConveyorLiftMk5") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorNuclear/Build_GeneratorNuclear.Build_GeneratorNuclear_C"),
		  TEXT("Mana Core Reactor"),
		  TEXT("Cathedral-scale hyperbolic containment spire drawing Pure Spring Water and Void-Shard Fuel Rods to weave 2,500 MW into the kingdom's arcane grid."),
		  TEXT("Build_GeneratorNuclear") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/Build_DroneStation.Build_DroneStation_C"),
		  TEXT("Arcane Familiar Rookery"),
		  TEXT("Bastion courtyard landing platform dispatching fuel-fed Clockwork Owl Familiars across distant mountain sanctuaries."),
		  TEXT("Build_DroneStation") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FrackingSmasher/Build_FrackingSmasher.Build_FrackingSmasher_C"),
		  TEXT("Ley-Well Resonator"),
		  TEXT("Rune-crowned seismic temple hammer awakening dormant subterranean Ley-Wells to feed surrounding Tap Spouts."),
		  TEXT("Build_FrackingSmasher") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/FrackingExtractor/Build_FrackingExtractor.Build_FrackingExtractor_C"),
		  TEXT("Ley-Well Tap"),
		  TEXT("Brass siphon spout tapping pressurized Aether Vapor, Crude Aether, or Pure Spring Water from activated Ley-Well vents."),
		  TEXT("Build_FrackingExtractor") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk3/Build_MinerMk3.Build_MinerMk3_C"),
		  TEXT("Runed Deep-Bore Mk.3"),
		  TEXT("Masterwork siege derrick boring deep veins at 240 items per minute on normal deposits, expandable up to 600 with Temporal Fragments."),
		  TEXT("Build_MinerMk3") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/HadronCollider/Build_HadronCollider.Build_HadronCollider_C"),
		  TEXT("Runic Resonance Monolith"),
		  TEXT("Observatory basilica and sweeping helical ley-ring forging Condensed Star-Matter, Purified Astral Pellets, and Conductive Copper Dust under surging mana loads."),
		  TEXT("Build_HadronCollider") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ladder/Build_Ladder.Build_Ladder_C"),
		  TEXT("Timber & Iron Wall Ladder"),
		  TEXT("Sturdy wrought-iron and oak climbing ladder snapping flush to masonry walls and foundations. Extends vertically to scale tall workshop towers."),
		  TEXT("Build_Ladder") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_Mk3.Build_BlueprintDesigner_Mk3_C"),
		  TEXT("Grand Drafting Basilica Mk.3"),
		  TEXT("Monumental 6x6x6 masterwork stone-and-brass drafting hall for designing, saving, and replicating sprawling multi-machine guild plans."),
		  TEXT("Build_BlueprintDesigner_Mk3") },
		// Tier 9 Ascendant Arcana Buildings, Gates & Conduits
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Converter/Build_Converter.Build_Converter_C"),
		  TEXT("Celestial Transmutation Altar"),
		  TEXT("Sanctified white-marble cathedral altar crowned with a hovering Sun-Gold astrolabe that transmutes raw ores, Awakened Astral Matter, and Arcane Diamonds, and distills Starlight Condensate and Void Essence."),
		  TEXT("Build_Converter") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/QuantumEncoder/Build_QuantumEncoder.Build_QuantumEncoder_C"),
		  TEXT("Arcane Singularity Forge"),
		  TEXT("Eight-ribbed celestial observatory cradling a captured cosmic nebula inside spinning armillary rings, channeling Starlight Condensate to weave Reality Anchors, Chrono-Arcane Matrices, and Grand Grimoire Nexuses (emitting Void Essence as a byproduct)."),
		  TEXT("Build_QuantumEncoder") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Build_Portal.Build_Portal_C"),
		  TEXT("Main Astral Gate"),
		  TEXT("Primary runestone teleportation arch fed with Singularity Vessels to bind instantaneous arcane gateways across distant Satellite Astral Gates."),
		  TEXT("Build_Portal") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Build_PortalSatellite.Build_PortalSatellite_C"),
		  TEXT("Satellite Astral Gate"),
		  TEXT("Linked destination arch resonating with a Main Astral Gate to fold travel across mountains and realms into a single step."),
		  TEXT("Build_PortalSatellite") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk6/Build_ConveyorBeltMk6.Build_ConveyorBeltMk6_C"),
		  TEXT("Astral Conduit Belt Mk.6"),
		  TEXT("Zenith white-marble and starlight-gold freight channel gliding up to 1,200 items per minute along radiant celestial ley-lines."),
		  TEXT("Build_ConveyorBeltMk6") },
		{ TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk6/Build_ConveyorLiftMk6.Build_ConveyorLiftMk6_C"),
		  TEXT("Astral Light Lift Mk.6"),
		  TEXT("Vertical marble-and-starlight conduit shaft elevating 1,200 items per minute smoothly across cathedral spire levels."),
		  TEXT("Build_ConveyorLiftMk6") },
	};
	for (const FBuildableOverrideSpec& Spec : kBuildableOverrides)
	{
		ApplyBuildableMetadata(Spec.Path, Spec.Name, Spec.Desc, Spec.Label);
	}
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Train/Locomotive/BP_Locomotive.BP_Locomotive_C"),
		TEXT("Runed Steam Locomotive"),
		TEXT("Articulated mithril-and-copper traction engine drawing power from electrified Runed Rail Tracks to haul massive guild freight consists."),
		TEXT("BP_Locomotive"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Train/Wagon/BP_FreightWagon.BP_FreightWagon_C"),
		TEXT("Guild Freight Carriage"),
		TEXT("Heavy oak-and-mithril flatcar bogie automatically cradling either bound oak crates for solid wares or glass cistern tanks for bulk fluids."),
		TEXT("BP_FreightWagon"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/BP_Tractor.BP_Tractor_C"),
		TEXT("Steam Coach"),
		TEXT("Steam-traction iron-shod overland coach built for long-range bulk haulage between outposts and Coach Depots."),
		TEXT("BP_Tractor"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Explorer/BP_Explorer.BP_Explorer_C"),
		TEXT("Clockwork Explorer"),
		TEXT("High-traction clockwork-and-mahogany scout buggy engineered for steep mountain trails and frontier relic surveys."),
		TEXT("BP_Explorer"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/BP_Truck.BP_Truck_C"),
		TEXT("Heavy Steam-Wain"),
		TEXT("Six-wheeled armored steam freight wain hauling heavy guild cargoes across long overland routes."),
		TEXT("BP_Truck"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/BP_FluidTruck.BP_FluidTruck_C"),
		TEXT("Tanker Coach"),
		TEXT("Pressurized copper-and-oak overland tanker hauling bulk alchemical fluids between Fluid Coach Depots."),
		TEXT("BP_FluidTruck"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_Golfcart.BP_Golfcart_C"),
		TEXT("Clockwork Automaton"),
		TEXT("A brass-and-copper wind-up guild automaton built on four spoked clockwork wheels with a quilted leather piggyback saddle and shoulder steering handles."),
		TEXT("BP_Golfcart"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_GolfcartGold.BP_GolfcartGold_C"),
		TEXT("Gilded Clockwork Automaton"),
		TEXT("A masterwork Sun-Gold-plated clockwork automaton upholstered in crimson guild leather, awarded only to the realm's most accomplished Grand Artificers."),
		TEXT("BP_GolfcartGold"));
	ApplyVehicleMetadata(
		TEXT("/FantisFactory/Shop/Vehicles/BP_FF_MedievalAutomaton.BP_FF_MedievalAutomaton_C"),
		TEXT("Ironclad Knight Automaton"),
		TEXT("A medieval blackened wrought-iron and weathered oak knight automaton on four iron-cleated cart wheels with a leather warhorse saddle, glowing ember-slit sallet helm, and forged wind-up key."),
		TEXT("BP_FF_MedievalAutomaton"));
	ApplyVehicleMetadata(
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/Testa_BP_WB.Testa_BP_WB_C"),
		TEXT("Guild Timber Wagon"),
		TEXT("A sturdy oak-and-canvas guild freight wagon on four tall iron-rimmed spoked wheels, outfitted with a massive 48-slot cargo bed equal to an Industrial Storage Container."),
		TEXT("Testa_BP_WB"));

	// 7b. Guild Timber Wagon (Cyber Wagon) Drivability & 48-Slot Industrial Storage Overhaul
	{
		if (UClass* WagonClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/Testa_BP_WB.Testa_BP_WB_C"),
			AFGWheeledVehicle::StaticClass(),
			TEXT("Testa_BP_WB_Overhaul")))
		{
			// Neutralize all 6 vanilla Cyber Wagon joke sabotages:
			// right-turn-only lock, off-road impulses, spaceship bump impulses, sticky throttle, and throttle drop.
			static const TCHAR* kSabotageEventNames[] = {
				TEXT("CheckSteeringInput"),
				TEXT("OffRoadingFeature"),
				TEXT("SpaceShipFeature"),
				TEXT("StickyThrottleFailure"),
				TEXT("StickThrottleToFloor"),
				TEXT("DecreaseThrottleInput"),
			};
			int32 NeutralizedEvents = 0;
			for (const TCHAR* EvName : kSabotageEventNames)
			{
				if (UFunction* Fn = WagonClass->FindFunctionByName(FName(EvName), EIncludeSuperFlag::ExcludeSuper))
				{
					if (Fn->GetOuter() == WagonClass && Fn->ParmsSize == 0)
					{
						Fn->SetNativeFunc(&FFNoOpZeroArgBpEvent);
						Fn->FunctionFlags |= FUNC_Native;
						Fn->EventGraphFunction = nullptr;
						++NeutralizedEvents;
					}
					else
					{
						UE_LOG(LogFantisFactory, Warning,
							TEXT("FFantisProgressionPatcher: Testa_BP_WB sabotage event '%s' had unexpected ParmsSize=%u"),
							EvName, static_cast<uint32>(Fn->ParmsSize));
					}
				}
			}

			if (AFGWheeledVehicle* WagonCDO = Cast<AFGWheeledVehicle>(WagonClass->GetDefaultObject()))
			{
				// Empty BumpLocArray on CDO so no impulse anchor points exist even if referenced
				if (FArrayProperty* BumpArrProp = CastField<FArrayProperty>(WagonClass->FindPropertyByName(TEXT("BumpLocArray"))))
				{
					FScriptArrayHelper ArrHelper(BumpArrProp, BumpArrProp->ContainerPtrToValuePtr<void>(WagonCDO));
					ArrHelper.EmptyValues();
				}
				// Upgrade trunk storage from 1 slot to 48 slots (Industrial Storage Container parity) & sensible fuel burn
				if (FIntProperty* InvSizeProp = CastField<FIntProperty>(WagonClass->FindPropertyByName(TEXT("mInventorySize"))))
				{
					InvSizeProp->SetPropertyValue_InContainer(WagonCDO, 48);
				}
				if (FFloatProperty* FuelProp = CastField<FFloatProperty>(WagonClass->FindPropertyByName(TEXT("mManualFuelConsumption"))))
				{
					FuelProp->SetPropertyValue_InContainer(WagonCDO, 65.0f);
				}

				// Replace cramped Golfcart crouch (`CartDriving_01`) with custom Guild Timber Wagon seated pose
				// (`Anim_FF_GuildWagon_Driving`: ExplorerDriving_01 seated legs + forward arms, upright chest, snug neck, level road gaze)
				UAnimSequence* SeatedDriveAnim = LoadObject<UAnimSequence>(
					nullptr, TEXT("/FantisFactory/Shop/Animations/Anim_FF_GuildWagon_Driving.Anim_FF_GuildWagon_Driving"));
				if (!IsValid(SeatedDriveAnim))
				{
					SeatedDriveAnim = LoadObject<UAnimSequence>(
						nullptr, TEXT("/Game/FactoryGame/Character/Player/Animation/ThirdPerson/ExplorerDriving_01.ExplorerDriving_01"));
				}
				if (IsValid(SeatedDriveAnim))
				{
					FFantisFactoryModule::KeepAssetAlive(SeatedDriveAnim);
					if (FObjectPropertyBase* SeatAnimProp = CastField<FObjectPropertyBase>(WagonClass->FindPropertyByName(TEXT("mDriverSeatAnimation"))))
					{
						SeatAnimProp->SetObjectPropertyValue_InContainer(WagonCDO, SeatedDriveAnim);
					}
				}

				// Add `driverSocket` plus `steeringwheelSocket_l` / `steeringwheelSocket_r` onto SK_Cyberwagon_01:
				// - Vanilla SK_Cyberwagon_01 has NO `driverSocket` (falling back to root (0,0,0) under the wagon).
				// - Pioneer 3P AnimBP also runs Two-Bone Hand IK targeting `steeringwheelSocket_l` & `steeringwheelSocket_r`;
				//   without those sockets, IK yanks both arms backward toward Root (0,0,0) behind the seat!
				if (USkeletalMesh* WagonSkelMesh = LoadObject<USkeletalMesh>(
					nullptr, TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/SK_Cyberwagon_01.SK_Cyberwagon_01")))
				{
					FFantisFactoryModule::KeepAssetAlive(WagonSkelMesh);
					const FName RootBone = (WagonSkelMesh->GetRefSkeleton().GetNum() > 0)
						? WagonSkelMesh->GetRefSkeleton().GetBoneName(0)
						: FName(TEXT("Root"));

					auto UpsertWagonSocket = [&](const TCHAR* SocketNameStr, const FVector& Loc)
					{
						const FName SockName(SocketNameStr);
						USkeletalMeshSocket* Sock = WagonSkelMesh->FindSocket(SockName);
						if (!IsValid(Sock))
						{
							Sock = NewObject<USkeletalMeshSocket>(WagonSkelMesh);
							Sock->SocketName = SockName;
							Sock->BoneName = RootBone;
							WagonSkelMesh->GetMeshOnlySocketList().Add(Sock);
						}
						Sock->RelativeLocation = Loc;
						Sock->RelativeRotation = FRotator::ZeroRotator;
						Sock->RelativeScale = FVector::OneVector;
						FFantisFactoryModule::KeepAssetAlive(Sock);
					};

					// Bench cushion top sits at Z=+184 cm; ExplorerDriving_01 pelvis sits 102 cm below driverSocket.Z -> Z=+286 cm.
					// Hand IK targets sit (+32 cm forward, +/-19 cm wide, -52 cm below driverSocket) matching SK_Explorer ergonomics.
					UpsertWagonSocket(TEXT("driverSocket"), FVector(264.0f, 0.0f, 286.0f));
					UpsertWagonSocket(TEXT("steeringwheelSocket_l"), FVector(296.0f, -19.0f, 234.0f));
					UpsertWagonSocket(TEXT("steeringwheelSocket_r"), FVector(296.0f, +19.0f, 234.0f));
					WagonSkelMesh->RebuildSocketMap();
				}

				// Retune front & rear wheels (round 64 cm spoked wooden wheels, high grip, plush leaf-spring travel)
				auto RetuneWheelCDO = [](const TCHAR* WheelPath, const bool bIsFront)
				{
					if (UClass* WheelCls = LoadGenericClass(WheelPath, UChaosVehicleWheel::StaticClass(), TEXT("GuildWagonWheel")))
					{
						if (UChaosVehicleWheel* WheelCDO = Cast<UChaosVehicleWheel>(WheelCls->GetDefaultObject()))
						{
							WheelCDO->WheelRadius = 64.0f;
							WheelCDO->WheelWidth = 30.0f;
							WheelCDO->WheelMass = 140.0f;
							WheelCDO->MaxSteerAngle = bIsFront ? 36.0f : -6.0f;
							WheelCDO->bAffectedBySteering = true;
							WheelCDO->bAffectedByEngine = true;
							WheelCDO->bAffectedByBrake = true;
							WheelCDO->bAffectedByHandbrake = !bIsFront;
							WheelCDO->FrictionForceMultiplier = bIsFront ? 10.5f : 7.5f;
							WheelCDO->CorneringStiffness = bIsFront ? 850.0f : 1000.0f;
							WheelCDO->SideSlipModifier = bIsFront ? 0.85f : 1.0f;
							WheelCDO->SpringRate = bIsFront ? 70.0f : 80.0f;
							WheelCDO->SuspensionMaxRaise = 35.0f;
							WheelCDO->SuspensionMaxDrop = 35.0f;
							WheelCDO->SuspensionDampingRatio = 0.55f;
							WheelCDO->WheelLoadRatio = 0.5f;
						}
					}
				};
				RetuneWheelCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/BP_Wheel_Cyberwagon_Front.BP_Wheel_Cyberwagon_Front_C"), true);
				RetuneWheelCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/BP_Wheel_Cyberwagon_Back.BP_Wheel_Cyberwagon_Back_C"), false);

				// Retune Chaos movement component: smooth torque curve, 4-speed gearbox, clean monotonic steering curve
				if (UFGWheeledVehicleMovementComponent* MoveCDO = WagonCDO->GetVehicleMovementComponent())
				{
					MoveCDO->Mass = 1600.0f;
					MoveCDO->DragCoefficient = 0.55f;
					MoveCDO->bEnableCenterOfMassOverride = true;
					MoveCDO->CenterOfMassOverride = FVector(-10.0f, 0.0f, 15.0f);

					MoveCDO->EngineSetup.TorqueCurve.ExternalCurve = LoadObject<UCurveFloat>(
						nullptr, TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/Tractor_TorqueCurve.Tractor_TorqueCurve"));
					if (MoveCDO->EngineSetup.TorqueCurve.ExternalCurve)
					{
						FFantisFactoryModule::KeepAssetAlive(MoveCDO->EngineSetup.TorqueCurve.ExternalCurve);
					}
					FRichCurve& TorqueRich = MoveCDO->EngineSetup.TorqueCurve.EditorCurveData;
					TorqueRich.Reset();
					TorqueRich.AddKey(0.0f, 0.85f);
					TorqueRich.AddKey(2200.0f, 1.0f);
					TorqueRich.AddKey(4200.0f, 0.65f);
					MoveCDO->EngineSetup.MaxTorque = 580.0f;
					MoveCDO->EngineSetup.MaxRPM = 4200.0f;
					MoveCDO->EngineSetup.EngineIdleRPM = 700.0f;
					MoveCDO->EngineSetup.EngineBrakeEffect = 0.35f;
					MoveCDO->EngineSetup.EngineRevUpMOI = 1.2f;
					MoveCDO->EngineSetup.EngineRevDownRate = 2000.0f;

					MoveCDO->DifferentialSetup.DifferentialType = EVehicleDifferential::AllWheelDrive;
					MoveCDO->DifferentialSetup.FrontRearSplit = 0.55f;

					MoveCDO->TransmissionSetup.bUseAutomaticGears = true;
					MoveCDO->TransmissionSetup.bUseAutoReverse = true;
					MoveCDO->TransmissionSetup.FinalRatio = 12.5f;
					MoveCDO->TransmissionSetup.ForwardGearRatios = { 2.60f, 1.65f, 1.15f, 0.88f };
					MoveCDO->TransmissionSetup.ReverseGearRatios = { 3.20f };
					MoveCDO->TransmissionSetup.ChangeUpRPM = 3600.0f;
					MoveCDO->TransmissionSetup.ChangeDownRPM = 2200.0f;
					MoveCDO->TransmissionSetup.GearChangeTime = 0.15f;
					MoveCDO->TransmissionSetup.TransmissionEfficiency = 0.90f;

					MoveCDO->SteeringSetup.SteeringType = ESteeringType::Ackermann;
					MoveCDO->SteeringSetup.AngleRatio = 0.65f;
					MoveCDO->SteeringSetup.SteeringCurve.ExternalCurve = nullptr;
					FRichCurve& SteerRich = MoveCDO->SteeringSetup.SteeringCurve.EditorCurveData;
					SteerRich.Reset();
					SteerRich.AddKey(0.0f, 0.90f);
					SteerRich.AddKey(25.0f, 0.72f);
					SteerRich.AddKey(50.0f, 0.55f);
					SteerRich.AddKey(80.0f, 0.44f);
					SteerRich.AddKey(120.0f, 0.36f);

					for (FChaosWheelSetup& WS : MoveCDO->WheelSetups)
					{
						const FString BoneStr = WS.BoneName.ToString();
						const bool bIsLeft = BoneStr.EndsWith(TEXT("_l"), ESearchCase::IgnoreCase);
						const bool bIsRight = BoneStr.EndsWith(TEXT("_r"), ESearchCase::IgnoreCase);
						if (bIsLeft || bIsRight)
						{
							WS.AdditionalOffset = FVector(0.0f, bIsLeft ? -50.0f : +50.0f, 0.0f);
						}
					}
				}
			}

			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Overhauled Guild Timber Wagon (Testa_BP_WB_C): 48-slot storage, retuned Chaos physics, neutralized %d/6 sabotage events."),
				NeutralizedEvents);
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
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitterLift.Recipe_ConveyorAttachmentSplitterLift_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescCablePath, TEXT("Desc_Cable"), 2 } },
		TEXT("Recipe_ConveyorAttachmentSplitterLift"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentMergerLift.Recipe_ConveyorAttachmentMergerLift_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 4 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } },
		TEXT("Recipe_ConveyorAttachmentMergerLift"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_LookoutTower.Recipe_LookoutTower_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 6 } },
		TEXT("Recipe_LookoutTower"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Mam.Recipe_Mam_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 8 }, { kDescCementPath, TEXT("Desc_Cement"), 6 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 4 }, { kDescWirePath, TEXT("Desc_Wire"), 10 } },
		TEXT("Recipe_Mam"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Recipes/Buildings/TowTruck/Recipe_SpaceElevator.Recipe_SpaceElevator_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 250 }, { kDescPlanksPath, TEXT("TimberPlanks"), 200 }, { kDescIronPlatePath, TEXT("Desc_IronPlate"), 150 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 200 }, { kDescWirePath, TEXT("Desc_Wire"), 400 } },
		TEXT("Recipe_SpaceElevator"));

	// Customizer material finishes (1x each) + uniform size-scaled foundation/ramp/stair/quarter-pipe recipes
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_Default.Recipe_Material_Foundation_Default_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 1 } },
		TEXT("Recipe_Material_Foundation_Default"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_Concrete.Recipe_Material_Foundation_Concrete_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 1 } },
		TEXT("Recipe_Material_Foundation_Concrete"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_Asphalt.Recipe_Material_Foundation_Asphalt_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 1 } },
		TEXT("Recipe_Material_Foundation_Asphalt"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_GripMetal.Recipe_Material_Foundation_GripMetal_C"),
		{ { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 1 } },
		TEXT("Recipe_Material_Foundation_GripMetal"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Foundation_PolishedConcrete.Recipe_Material_Foundation_PolishedConcrete_C"),
		{ { kDescPlasticPath, TEXT("Desc_Plastic"), 1 } },
		TEXT("Recipe_Material_Foundation_PolishedConcrete"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Wall_Orange.Recipe_Material_Wall_Orange_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 } },
		TEXT("Recipe_Material_Wall_Orange"));
	enum class EFoundationCostSet : uint8
	{
		Ficsit,
		Concrete,
		Asphalt,
		GripMetal,
		PolishedConcrete,
	};
	struct FFoundationCostSpec
	{
		const TCHAR* RecipePath;
		const TCHAR* Label;
		EFoundationCostSet Set;
		int32 StoneBase;
		int32 ExtraPrimary;
	};
	static const FFoundationCostSpec kFoundationCosts[] = {
#include "FantisFoundationCostsGenerated.inl"
	};
	for (const FFoundationCostSpec& Spec : kFoundationCosts)
	{
		if (Spec.ExtraPrimary > 0)
		{
			const TCHAR* PrimaryPath = nullptr;
			const TCHAR* PrimaryLabel = nullptr;
			switch (Spec.Set)
			{
			case EFoundationCostSet::Ficsit:
				PrimaryPath = kDescPlanksPath;
				PrimaryLabel = TEXT("TimberPlanks");
				break;
			case EFoundationCostSet::GripMetal:
				PrimaryPath = kDescSteelBeamPath;
				PrimaryLabel = TEXT("Desc_SteelPlate");
				break;
			case EFoundationCostSet::PolishedConcrete:
				PrimaryPath = kDescPlasticPath;
				PrimaryLabel = TEXT("Desc_Plastic");
				break;
			default:
				break;
			}
			if (PrimaryPath)
			{
				ApplyBuildingCost(
					Spec.RecipePath,
					{ { kDescCementPath, TEXT("Desc_Cement"), Spec.StoneBase }, { PrimaryPath, PrimaryLabel, Spec.ExtraPrimary } },
					Spec.Label);
				continue;
			}
		}
		ApplyBuildingCost(Spec.RecipePath, { { kDescCementPath, TEXT("Desc_Cement"), Spec.StoneBase } }, Spec.Label);
	}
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
		TEXT("Keep Upgrade 3: Shaping & Joinery"),
		TEXT("Equips The Keep with the Guild Shaping Mill, Cut Stone masonry, Iron Rivets & Bolts, Riveted Iron Plates, and illuminated Lantern Posts."),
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
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Wall_Concrete.Recipe_Material_Wall_Concrete_C"),
		{ { kDescCementPath, TEXT("Desc_Cement"), 2 } },
		TEXT("Recipe_Material_Wall_Concrete"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Wall_Steel.Recipe_Material_Wall_Steel_C"),
		{ { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 2 } },
		TEXT("Recipe_Material_Wall_Steel"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Roof_Ficsit.Recipe_Material_Roof_Ficsit_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 2 }, { kDescCementPath, TEXT("Desc_Cement"), 1 } },
		TEXT("Recipe_Material_Roof_Ficsit"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Roof_Tar.Recipe_Material_Roof_Tar_C"),
		{ { kDescPlanksPath, TEXT("TimberPlanks"), 3 } },
		TEXT("Recipe_Material_Roof_Tar"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Roof_Metal.Recipe_Material_Roof_Metal_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 2 } },
		TEXT("Recipe_Material_Roof_Metal"));
	ApplyBuildingCost(TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/Recipe_Material_Roof_Glass.Recipe_Material_Roof_Glass_C"),
		{ { kDescSilicaPath, TEXT("Desc_Silica"), 2 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 1 } },
		TEXT("Recipe_Material_Roof_Glass"));

	static const TCHAR* kCopperRoofBuildRecipes[] = {
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_A_01.Recipe_Roof_A_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_A_02.Recipe_Roof_A_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_A_03.Recipe_Roof_A_03_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_A_04.Recipe_Roof_A_04_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_InCorner_01.Recipe_Roof_Metal_InCorner_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_InCorner_02.Recipe_Roof_Metal_InCorner_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_InCorner_03.Recipe_Roof_Metal_InCorner_03_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_OutCorner_01.Recipe_Roof_Metal_OutCorner_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_OutCorner_02.Recipe_Roof_Metal_OutCorner_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Metal_OutCorner_03.Recipe_Roof_Metal_OutCorner_03_C"),
	};
	for (const TCHAR* RecipePath : kCopperRoofBuildRecipes)
	{
		ApplyBuildingCost(RecipePath,
			{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 3 }, { kDescPlanksPath, TEXT("TimberPlanks"), 2 } },
			TEXT("CopperRoofBuild"));
	}

	static const TCHAR* kConservatoryRoofBuildRecipes[] = {
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_01.Recipe_Roof_Window_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_02.Recipe_Roof_Window_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_03.Recipe_Roof_Window_03_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_04.Recipe_Roof_Window_04_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_InCorner_01.Recipe_Roof_Window_InCorner_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_InCorner_02.Recipe_Roof_Window_InCorner_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_InCorner_03.Recipe_Roof_Window_InCorner_03_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_OutCorner_01.Recipe_Roof_Window_OutCorner_01_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_OutCorner_02.Recipe_Roof_Window_OutCorner_02_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Roof/Recipe_Roof_Window_OutCorner_03.Recipe_Roof_Window_OutCorner_03_C"),
	};
	for (const TCHAR* RecipePath : kConservatoryRoofBuildRecipes)
	{
		ApplyBuildingCost(RecipePath,
			{ { kDescSilicaPath, TEXT("Desc_Silica"), 3 }, { kDescIronRodPath, TEXT("Desc_IronRod"), 2 } },
			TEXT("ConservatoryRoofBuild"));
	}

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
		{ { kDescBrassIngotPath, TEXT("FF_BrassIngot"), FantisFactoryCore::kTier3BrassTubingBrassInput } },
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), FantisFactoryCore::kTier3BrassTubingOutput } },
		FantisFactoryCore::kTier3BrassTubingCycleSeconds,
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

	if (USchematic_FF_Alternate_RefinedBrassIngot* RefinedBrassSchemCDO = GetMutableDefault<USchematic_FF_Alternate_RefinedBrassIngot>())
	{
		FFantisFactoryModule::KeepAssetAlive(RefinedBrassSchemCDO);
		SetSingleRecipeUnlock(RefinedBrassSchemCDO, UnlockRecipeBPClass, URecipe_FF_RefinedBrassIngot::StaticClass());

		UClass* DepBPClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/AvailabilityDependencies/BP_SchematicPurchasedDependency.BP_SchematicPurchasedDependency_C"),
			UFGSchematicPurchasedDependency::StaticClass(),
			TEXT("BP_SchematicPurchasedDependency"));
		UClass* Schem3_4Class = LoadGenericClass(
			kSchematic3_4Path,
			UFGSchematic::StaticClass(),
			TEXT("Schematic_3-4_RefinedBrassDep"));

		UFGSchematicPurchasedDependency* DepObj = nullptr;
		if (RefinedBrassSchemCDO->mSchematicDependencies.Num() == 1
			&& IsValid(RefinedBrassSchemCDO->mSchematicDependencies[0])
			&& (!IsValid(DepBPClass) || RefinedBrassSchemCDO->mSchematicDependencies[0]->IsA(DepBPClass)))
		{
			DepObj = Cast<UFGSchematicPurchasedDependency>(RefinedBrassSchemCDO->mSchematicDependencies[0]);
		}
		else
		{
			UClass* DepClass = IsValid(DepBPClass) ? DepBPClass : UFGSchematicPurchasedDependency::StaticClass();
			DepObj = NewObject<UFGSchematicPurchasedDependency>(RefinedBrassSchemCDO, DepClass);
		}
		if (IsValid(DepObj))
		{
			FFantisFactoryModule::KeepAssetAlive(DepObj);
			DepObj->mSchematics.Reset();
			if (Schem3_4Class)
			{
				DepObj->mSchematics.Add(TSubclassOf<UFGSchematic>(Schem3_4Class));
			}
			DepObj->mRequireAllSchematicsToBePurchased = true;
			RefinedBrassSchemCDO->mSchematicDependencies.Reset();
			RefinedBrassSchemCDO->mSchematicDependencies.Add(DepObj);
		}
#if WITH_EDITORONLY_DATA
		RefinedBrassSchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		ApplySchematicIcons(
			RefinedBrassSchemCDO,
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassIngot_512.T_Icon_BrassIngot_512"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassIngot_256.T_Icon_BrassIngot_256"),
			FVector2f(256.0f, 256.0f),
			TEXT("AlternateRefinedBrassSchematicIcon"));
#endif
	}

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
	const TSubclassOf<UFGRecipe> IngotCateriumRecipeClass = LoadRecipeClass(
		TEXT("/Game/FactoryGame/Recipes/Smelter/Recipe_IngotCaterium.Recipe_IngotCaterium_C"),
		TEXT("Recipe_IngotCaterium"));
	const TSubclassOf<UFGRecipe> QuickwireRecipeClass = LoadRecipeClass(
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Quickwire.Recipe_Quickwire_C"),
		TEXT("Recipe_Quickwire"));
	const TSubclassOf<UFGRecipe> kSchematic4_1AddedUnlocks[] = {
		URecipe_FF_ConjuredTimber::StaticClass(),
		ManufacturerRecipeClass,
		CircuitBoardRecipeClass,
		IngotCateriumRecipeClass,
		QuickwireRecipeClass,
	};
	for (const TSubclassOf<UFGRecipe>& UnlockCls : kSchematic4_1AddedUnlocks)
	{
		AppendRecipeUnlockToSchematic(kSchematic4_1Path, UnlockRecipeBPClass, UnlockCls, TEXT("Schematic_4-1_Unlock"));
	}
	UClass* UnlockScannableBPClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Unlocks/BP_UnlockScannableResource.BP_UnlockScannableResource_C"),
		UFGUnlockScannableResource::StaticClass(),
		TEXT("BP_UnlockScannableResource"));
	AppendScannableResourceUnlockToSchematic(
		kSchematic4_1Path,
		UnlockScannableBPClass,
		TEXT("/Game/FactoryGame/Resource/RawResources/OreGold/Desc_OreGold.Desc_OreGold_C"),
		TEXT("Schematic_4-1_UnlockSunGoldScan"));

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
		TEXT("Attunes your Dowsing Compass to Sun-Gold Ore and unlocks Sun-Gold Ingots, Sun-Gold Wire, the four-input Clockwork Grand Assembler, Conjured Timber Planks automation, Clockwork Cogitators, Deep-Core Drills, Mortared Steel Beams, Mainspring Drums, Clockwork Escapements, and Astral Astrolabes."),
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 100 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 100 }, { kDescRotorPath, TEXT("Desc_Rotor"), 200 }, { kDescCementPath, TEXT("Desc_Cement"), 500 } },
		240.0f, TEXT("Schematic_4-1"));
	ApplyMilestone(kSchematic4_3Path,
		TEXT("Aether Grid & High-Tension Towers"),
		TEXT("Unlocks Aether Capacitor power banks, High-Tension Power Towers, cantilevered Watch-Platforms, the 0 MW Steam Superheater, and the Desuperheater Valve for high-density steam trunk distribution."),
		{ { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 50 }, { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 100 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 200 }, { kDescWirePath, TEXT("Desc_Wire"), 2000 } },
		240.0f, TEXT("Schematic_4-3"));
	for (UClass* RecipeCls : {
		URecipe_FF_SteamSuperheater::StaticClass(),
		URecipe_FF_Desuperheater::StaticClass(),
		URecipe_FF_Superheat_Coal::StaticClass(),
		URecipe_FF_Desuperheat_Steam::StaticClass() })
	{
		AppendRecipeUnlockToSchematic(
			kSchematic4_3Path,
			UnlockRecipeBPClass,
			TSubclassOf<UFGRecipe>(RecipeCls),
			TEXT("Schematic_4-3_UnlockSteamBridge"));
	}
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

	// 13. Tier 5 ("The Alchemical Era") Milestones, Boiler Fuels, Recipes & MAM Companions
	static const TCHAR* kSchematic5_1_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-1-1.Schematic_5-1-1_C");
	static const TCHAR* kSchematic5_4Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-4.Schematic_5-4_C");
	static const TCHAR* kSchematic5_4_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-4-1.Schematic_5-4-1_C");
	static const TCHAR* kSchematic5_5Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-5.Schematic_5-5_C");
	static const TCHAR* kSchematic5_5_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-5-1.Schematic_5-5-1_C");
	static const TCHAR* kSchematic6_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-1.Schematic_6-1_C");
	static const TCHAR* kSchematic6_2Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-2.Schematic_6-2_C");

	ApplyMilestone(kSchematic5_1Path,
		TEXT("Alchemical Distillation"),
		TEXT("Attunes your Dowsing Compass to underground Crude Aether wells and unlocks the Ley-Line Extractor, Distillation Alembic, Tempered Alchemical Glass, Elastic Resin, Distilled Aether Spirits, Philosophical Mercury, Alchemical Cinder steam firing, and Steam-Forged Boiler Plates."),
		{}, -1.0f, TEXT("Schematic_5-1"));

	// Patch UFGUnlockInfoOnly cards on milestones & research schematics so Heavy Oil Residue,
	// Polymer Resin, New Shop Products, and Build Gun upgrade cards display fantasy icons & text.
	{
		auto PatchSchematicInfoOnlyUnlocks = [](const TCHAR* SchemPath, const TCHAR* Label)
		{
			UClass* SchemCls = LoadGenericClass(SchemPath, UFGSchematic::StaticClass(), Label);
			UFGSchematic* SchemCDO = SchemCls ? Cast<UFGSchematic>(SchemCls->GetDefaultObject()) : nullptr;
			if (!SchemCDO)
			{
				return;
			}
			for (const TObjectPtr<UFGUnlock>& Unlock : SchemCDO->mUnlocks)
			{
				UFGUnlockInfoOnly* Info = Cast<UFGUnlockInfoOnly>(Unlock.Get());
				if (!IsValid(Info))
				{
					continue;
				}
				const FString OrigName = Info->mUnlockName.ToString();
				if (OrigName.Contains(TEXT("Heavy Oil Residue"), ESearchCase::IgnoreCase))
				{
					Info->mUnlockName = FText::FromString(TEXT("Philosophical Mercury"));
					Info->mUnlockDescription = FText::FromString(TEXT(
						"Lustrous violet-silver alchemical byproduct of Tempered Alchemical Glass and Elastic Resin distillation. Refined into Distilled Aether Spirits or kiln-fired Alchemical Cinder."));
#if !UE_SERVER
					FFantisIconPatcher::RegisterAndApplyUnlockInfoIcons(
						Info,
						TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_512.T_Icon_PhilosophicalMercury_512"),
						TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_256.T_Icon_PhilosophicalMercury_256"),
						TEXT("UnlockInfo_PhilosophicalMercury"));
#endif
				}
				else if (OrigName.Contains(TEXT("Polymer Resin"), ESearchCase::IgnoreCase))
				{
					Info->mUnlockName = FText::FromString(TEXT("Alchemical Amber Resin"));
					Info->mUnlockDescription = FText::FromString(TEXT(
						"Solidified amber distillation sediment produced alongside Distilled Aether Spirits. Washed with Pure Spring Water to synthesize residual Tempered Alchemical Glass and Elastic Resin."));
#if !UE_SERVER
					FFantisIconPatcher::RegisterAndApplyUnlockInfoIcons(
						Info,
						TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalAmberResin_512.T_Icon_AlchemicalAmberResin_512"),
						TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalAmberResin_256.T_Icon_AlchemicalAmberResin_256"),
						TEXT("UnlockInfo_AlchemicalAmberResin"));
#endif
				}
				else if (OrigName.Contains(TEXT("New Shop Products"), ESearchCase::IgnoreCase))
				{
					Info->mUnlockName = FText::FromString(TEXT("New Quartermaster Wares!"));
					Info->mUnlockDescription = FText::FromString(TEXT(
						"New guild blueprints, materials, and supplies are now available in the Quartermaster Stall upon completing this milestone."));
				}
				else if (OrigName.Contains(TEXT("Customizer"), ESearchCase::IgnoreCase))
				{
					Info->mUnlockName = FText::FromString(TEXT("Artificer's Wand Upgrade: Guild Customizer"));
					Info->mUnlockDescription = FText::FromString(TEXT(
						"Adds the Guild Customizer tab to your Build Menu, granting access to timber, masonry, iron, marble, and heraldic finishes acquired from the Quartermaster Stall."));
				}
				else if (OrigName.Contains(TEXT("Blueprints"), ESearchCase::IgnoreCase))
				{
					Info->mUnlockName = FText::FromString(TEXT("Artificer's Wand Upgrade: Guild Blueprints"));
					Info->mUnlockDescription = FText::FromString(TEXT(
						"Adds the Blueprints tab to your Build Menu so apprentices can organize and stamp workshop layouts drafted in the Drafting Pavilion."));
				}
			}
		};

		PatchSchematicInfoOnlyUnlocks(kSchematic5_1Path, TEXT("InfoOnly_5-1"));
		PatchSchematicInfoOnlyUnlocks(kSchematic3_4Path, TEXT("InfoOnly_3-4"));
		PatchSchematicInfoOnlyUnlocks(TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-5.Schematic_2-5_C"), TEXT("InfoOnly_2-5"));
		PatchSchematicInfoOnlyUnlocks(kSchematic4_5Path, TEXT("InfoOnly_4-5"));
		PatchSchematicInfoOnlyUnlocks(TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_2.Research_Caterium_2_C"), TEXT("InfoOnly_Cat2"));
		PatchSchematicInfoOnlyUnlocks(TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_1.Research_Quartz_1_1_C"), TEXT("InfoOnly_Qtz11"));
		PatchSchematicInfoOnlyUnlocks(TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_2.Research_Quartz_1_2_C"), TEXT("InfoOnly_Qtz12"));
	}
	AppendRecipeUnlockToSchematic(
		kSchematic5_1Path,
		UnlockRecipeBPClass,
		URecipe_FF_Steam_BoilerPlate::StaticClass(),
		TEXT("Schematic_5-1_UnlockSteamBoilerPlate"));
	ApplyMilestone(kSchematic5_1_1Path,
		TEXT("Alchemical Distillation (Residuals)"),
		TEXT("Reclaims Alchemical Amber Resin and Philosophical Mercury byproducts inside Distillation Alembics into extra Tempered Alchemical Glass, Elastic Resin, and Distilled Aether Spirits."),
		{}, -1.0f, TEXT("Schematic_5-1-1"));
	ApplyMilestone(kSchematic5_4Path,
		TEXT("Alchemical Bottling"),
		TEXT("Unlocks the Alchemical Bottler, Empty Alchemical Flasks, corked fluid bottling, and Verdant Spirits fermentation."),
		{}, -1.0f, TEXT("Schematic_5-4"));
	ApplyMilestone(kSchematic5_4_1Path,
		TEXT("Alchemical Unbottling"),
		TEXT("Unlocks Alchemical Bottler decanting formulas to empty Bottled Crude Aether, Mercury, Spirits, and Spring Water back into fluid conduits."),
		{}, -1.0f, TEXT("Schematic_5-4-1"));
	ApplyMilestone(kSchematic5_5Path,
		TEXT("Aether Combustion Power"),
		TEXT("Unlocks the 250 MW Aether Combustion Engine, the liquid-fired Aether-Fired Boiler (287.5 MW thermal Superheated Steam), Grand Glass Cistern reservoir, and fallback Sun-Gold Ore attunement."),
		{}, -1.0f, TEXT("Schematic_5-5"));
	for (UClass* RecipeCls : {
		URecipe_FF_AetherBoiler::StaticClass(),
		URecipe_FF_AetherBoiler_Spirits::StaticClass() })
	{
		AppendRecipeUnlockToSchematic(
			kSchematic5_5Path,
			UnlockRecipeBPClass,
			TSubclassOf<UFGRecipe>(RecipeCls),
			TEXT("Schematic_5-5_UnlockAetherBoiler"));
	}
	ApplyMilestone(kSchematic5_5_1Path,
		TEXT("Aether Combustion Power (Sun-Gold)"),
		TEXT("Ensures Sun-Gold Ingot and Sun-Gold Wire refinement are available alongside Aether Combustion Power."),
		{}, -1.0f, TEXT("Schematic_5-5-1"));
	ApplyMilestone(kSchematic6_1Path,
		TEXT("Runed Logistics Mk.4 & Heavy Wagons"),
		TEXT("Unlocks 480 items/min Mk.4 Runed Mithril-Inlaid Belts, Runed Mithril Lifts Mk.4, six-wheeled Heavy Steam-Wains, Tanker Coaches, and Fluid Coach Depots."),
		{}, -1.0f, TEXT("Schematic_6-1"));
	ApplyMilestone(kSchematic6_2Path,
		TEXT("Aether-Wing Harness"),
		TEXT("Unlocks the twin-thruster Aether-Wing Harness burning bottled spirits for sustained vertical flight and expands your frontier satchel by three slots."),
		{}, -1.0f, TEXT("Schematic_6-2"));

	// 14. Tier 6 ("Grand Railways, High-Pressure Conduits & Arcane Matrices") Milestones
	static const TCHAR* kSchematic6_3Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-3.Schematic_6-3_C");
	static const TCHAR* kSchematic6_5Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-5.Schematic_6-5_C");
	static const TCHAR* kSchematic6_6Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-6.Schematic_6-6_C");
	static const TCHAR* kSchematic6_7Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-7.Schematic_6-7_C");

	ApplyMilestone(kSchematic5_2Path,
		TEXT("Arcane Engineering & Wind Spires"),
		TEXT("Unlocks Arcane Computing Matrices, Aether Wind Spires (140-252 MW), Clockwork Drive Engines, Celestial Gyroscopes, and Phase 3 of the Spire of Ascension."),
		{ { kDescMotorPath, TEXT("Desc_Motor"), 200 }, { kDescModularFramePath, TEXT("Desc_ModularFrame"), 200 }, { kDescPlasticPath, TEXT("Desc_Plastic"), 400 }, { kDescCablePath, TEXT("Desc_Cable"), 1000 } },
		300.0f, TEXT("Schematic_5-2"));
	AppendRecipeUnlockToSchematic(
		kSchematic5_2Path,
		UnlockRecipeBPClass,
		URecipe_FF_AetherWindSpire::StaticClass(),
		TEXT("Schematic_5-2_UnlockAetherWindSpire"));

	ApplyMilestone(kSchematic6_3Path,
		TEXT("Grand Rail Network"),
		TEXT("Unlocks electrified Runed Rail Tracks, Runed Steam Locomotives, Guild Freight Carriages, Grand Railway Terminals, Freight Platforms, and the 16m x 24m Grand Railway Bascule Drawbridge."),
		{ { kDescMotorPath, TEXT("Desc_Motor"), 250 }, { kDescSteelPlateReinforcedPath, TEXT("Desc_SteelPlateReinforced"), 500 }, { kDescSteelBeamPath, TEXT("Desc_SteelPlate"), 1000 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 1000 } },
		360.0f, TEXT("Schematic_6-3"));
	AppendRecipeUnlockToSchematic(
		kSchematic6_3Path,
		UnlockRecipeBPClass,
		URecipe_FF_RailDrawbridge::StaticClass(),
		TEXT("Schematic_6-3_UnlockRailDrawbridge"));
	ApplyMilestone(kSchematic6_5Path,
		TEXT("High-Pressure Mithril Conduits"),
		TEXT("Unlocks 600 m3/min Mithril-Banded Pipes Mk.2, 50 m head Arcane Pressure Pumps Mk.2, the Mithril Watertube Boiler Mk.2, Superheated Extruded Brass Tubing, the 400 MW Mithril Compound Turbine, the closed-loop Condensing Mithril Turbine, and the Condensing Cooling Tower."),
		{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 50 }, { kDescPlasticPath, TEXT("Desc_Plastic"), 1000 }, { kDescRubberPath, TEXT("Desc_Rubber"), 1000 } },
		300.0f, TEXT("Schematic_6-5"));
	for (UClass* RecipeCls : {
		URecipe_FF_MithrilBoiler::StaticClass(),
		URecipe_FF_MithrilSteamTurbine::StaticClass(),
		URecipe_FF_CondensingMithrilTurbine::StaticClass(),
		URecipe_FF_CoolingTower::StaticClass(),
		URecipe_FF_Cool_Condensate::StaticClass(),
		URecipe_FF_SuperSteamMk2_Coal::StaticClass(),
		URecipe_FF_SuperSteamMk2_Cinder::StaticClass(),
		URecipe_FF_SuperSteam_BrassTubing::StaticClass() })
	{
		AppendRecipeUnlockToSchematic(
			kSchematic6_5Path,
			UnlockRecipeBPClass,
			TSubclassOf<UFGRecipe>(RecipeCls),
			TEXT("Schematic_6-5_UnlockSuperSteamMk2"));
	}
	ApplyMilestone(kSchematic6_6Path,
		TEXT("Grand Drafting Hall Mk.2"),
		TEXT("Expands the Guild Drafting Pavilion into a spacious 5x5x5 Grand Drafting Hall Mk.2 alongside extra artificer toolbelt pockets."),
		{ { kDescModularFrameHeavyPath, TEXT("Desc_ModularFrameHeavy"), 100 }, { kDescComputerPath, TEXT("Desc_Computer"), 100 }, { kDescRubberPath, TEXT("Desc_Rubber"), 400 }, { kDescCementPath, TEXT("Desc_Cement"), 1500 } },
		300.0f, TEXT("Schematic_6-6"));
	ApplyMilestone(kSchematic6_7Path,
		TEXT("Arcane Rail Signaling"),
		TEXT("Unlocks Arcane Block Semaphores and Arcane Path Semaphores for automated multi-train signaling across busy rail junctions."),
		{ { kDescComputerPath, TEXT("Desc_Computer"), 50 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 400 }, { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), 1000 } },
		300.0f, TEXT("Schematic_6-7"));

	// 15. Tier 7 ("Sky-Silver Metallurgy, High Alchemy & Hover-Flight") & Tier 8 ("Mana Core Reactors, Familiar Couriers & Runic Monoliths") Milestones
	static const TCHAR* kSchematic7_1Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-1.Schematic_7-1_C");
	static const TCHAR* kSchematic7_1_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-1-1.Schematic_7-1-1_C");
	static const TCHAR* kSchematic7_2Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-2.Schematic_7-2_C");
	static const TCHAR* kSchematic7_3Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-3.Schematic_7-3_C");
	static const TCHAR* kSchematic8_3Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-3.Schematic_8-3_C");
	static const TCHAR* kSchematic7_5Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-5.Schematic_7-5_C");
	static const TCHAR* kSchematic7_4_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-4-1.Schematic_7-4-1_C");
	static const TCHAR* kSchematic7_4Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-4.Schematic_7-4_C");
	static const TCHAR* kSchematic8_1Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-1.Schematic_8-1_C");
	static const TCHAR* kSchematic8_2Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-2.Schematic_8-2_C");
	static const TCHAR* kSchematic8_2_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-2-1.Schematic_8-2-1_C");
	static const TCHAR* kSchematic8_4Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-4.Schematic_8-4_C");
	static const TCHAR* kSchematic8_5Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-5.Schematic_8-5_C");
	static const TCHAR* kSchematic8_5_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_8-5-1.Schematic_8-5-1_C");

	ApplyMilestone(kSchematic7_1Path,
		TEXT("Sky-Silver & Mithril Refining"),
		TEXT("Attunes your Dowsing Compass to Sky-Silver Ore and unlocks the Pressurized Alchemical Calcinator, Sky-Silver Slurry digestion, and Gilded Sky-Silver Plates."),
		{}, -1.0f, TEXT("Schematic_7-1"));
	ApplyMilestone(kSchematic7_1_1Path,
		TEXT("Sky-Silver & Mithril Refining II"),
		TEXT("Completes secondary Sky-Silver Runed Casings, Astral Resonators, and Vitriol Elixir catalyst synthesis recipes."),
		{}, -1.0f, TEXT("Schematic_7-1-1"));
	ApplyMilestone(kSchematic7_2Path,
		TEXT("Levitation Stream Logistics Mk.5"),
		TEXT("Unlocks frictionless 780 items/min Levitation Stream Belts Mk.5 and vertical Levitation Stream Lifts Mk.5."),
		{}, -1.0f, TEXT("Schematic_7-2"));
	ApplyMilestone(kSchematic7_3Path,
		TEXT("Void-Ward Vestments"),
		TEXT("Unlocks Arcane Warding Vestments and Void-Ward Filters to shield Artificers from hazardous Void-Shard deposits."),
		{}, -1.0f, TEXT("Schematic_7-3"));
	ApplyMilestone(kSchematic8_3Path,
		TEXT("The Arcane Hover-Cloak"),
		TEXT("Unlocks the Arcane Hover-Cloak drawing ley-mana directly from nearby power pylons and outlets for sustained aerial construction."),
		{}, -1.0f, TEXT("Schematic_8-3"));
	ApplyMilestone(kSchematic7_5Path,
		TEXT("High Arcane Matrices"),
		TEXT("Unlocks Archmage Grimoires, Astral Resonators, Aether Ley-Cells, the Runic Aether-Core Boiler Mk.3, Superheated Vitriol Synthesis, the 500 MW Astral Steam Dynamo, the closed-loop Condensing Astral Dynamo, and the Astral Chronometer Core toward Phase 4 of the Spire of Ascension."),
		{}, -1.0f, TEXT("Schematic_7-5"));
	for (UClass* RecipeCls : {
		URecipe_FF_ArcaneBoiler::StaticClass(),
		URecipe_FF_AstralSteamDynamo::StaticClass(),
		URecipe_FF_CondensingAstralDynamo::StaticClass(),
		URecipe_FF_SuperSteamMk3_Coal::StaticClass(),
		URecipe_FF_SuperSteamMk3_Cinder::StaticClass(),
		URecipe_FF_SuperSteamMk3_LeyCell::StaticClass(),
		URecipe_FF_SuperSteam_Vitriol::StaticClass() })
	{
		AppendRecipeUnlockToSchematic(
			kSchematic7_5Path,
			UnlockRecipeBPClass,
			TSubclassOf<UFGRecipe>(RecipeCls),
			TEXT("Schematic_7-5_UnlockSuperSteamMk3"));
	}
	ApplyMilestone(kSchematic7_4_1Path,
		TEXT("High Arcane Matrices II"),
		TEXT("Unlocks Bottled Vitriol Elixir and Vitriol-based Aether Ley-Cell synthesis in the Pressurized Alchemical Calcinator."),
		{}, -1.0f, TEXT("Schematic_7-4-1"));
	ApplyMilestone(kSchematic7_4Path,
		TEXT("Arcane Familiar Rookeries"),
		TEXT("Unlocks Arcane Familiar Rookeries, Aether Ley-Cells, and enchanted Clockwork Owl Familiars for long-range aerial cargo routes."),
		{}, -1.0f, TEXT("Schematic_7-4"));
	ApplyMilestone(kSchematic8_1Path,
		TEXT("Mana Core Reactors"),
		TEXT("Attunes your Dowsing Compass to Void-Shard Ore and unlocks the 2,500 MW Mana Core Reactor, Aetheric Control Rods, Runed Void-Cells, and Aether Flux Cores."),
		{}, -1.0f, TEXT("Schematic_8-1"));
	ApplyMilestone(kSchematic8_2Path,
		TEXT("Deep-Well Aether Extraction"),
		TEXT("Unlocks the Ley-Well Resonator and Ley-Well Tap to harvest deep Aether Vapor alongside Frost-Rune Condensers and Sky-Silver Lattice Frames."),
		{}, -1.0f, TEXT("Schematic_8-2"));
	ApplyMilestone(kSchematic8_2_1Path,
		TEXT("Deep-Well Aether Extraction II"),
		TEXT("Unlocks Pressurized Aether Vessels and Bottled Starlight Aqua Regia handling formulas across the Alchemical Bottler."),
		{}, -1.0f, TEXT("Schematic_8-2-1"));
	ApplyMilestone(kSchematic8_4Path,
		TEXT("Runed Deep-Bore Mk.3"),
		TEXT("Unlocks the towering Runed Deep-Bore Mk.3 extractor, Aether-Vortex Turbines, and Starfire Propulsion Engines."),
		{}, -1.0f, TEXT("Schematic_8-4"));
	ApplyMilestone(kSchematic8_5Path,
		TEXT("Runic Resonance & Transmutation"),
		TEXT("Unlocks the Runic Resonance Monolith, Arcane Containment Cubes, Astral Mana Rod recycling, and Condensed Star-Matter Cores."),
		{}, -1.0f, TEXT("Schematic_8-5"));
	ApplyMilestone(kSchematic8_5_1Path,
		TEXT("Runic Resonance & Transmutation II"),
		TEXT("Ensures Purified Void-Dust digestion and Astral Ash disposal pathways are sealed cleanly into the Runic Resonance guild codex."),
		{}, -1.0f, TEXT("Schematic_8-5-1"));

	// 16. Tier 9 ("Ascendant Arcana, Astral Gates & Final Spire Ascension") Milestones
	static const TCHAR* kSchematic9_1Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-1.Schematic_9-1_C");
	static const TCHAR* kSchematic9_1_1Path = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-1-1.Schematic_9-1-1_C");
	static const TCHAR* kSchematic9_2Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-2.Schematic_9-2_C");
	static const TCHAR* kSchematic9_3Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-3.Schematic_9-3_C");
	static const TCHAR* kSchematic9_4Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-4.Schematic_9-4_C");
	static const TCHAR* kSchematic9_5Path   = TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-5.Schematic_9-5_C");

	ApplyMilestone(kSchematic9_1Path,
		TEXT("Celestial Transmutation"),
		TEXT("Unlocks the Celestial Transmutation Altar, Astral Ingots, Astral Sigil Lattices, Arcane Diamonds, Hydrothermal Arcane Diamonds (Superheated Steam), Chrono-Shards, and The Philosopher's Stone toward Phase 5 of the Spire of Ascension."),
		{}, -1.0f, TEXT("Schematic_9-1"));
	AppendRecipeUnlockToSchematic(
		kSchematic9_1Path,
		UnlockRecipeBPClass,
		URecipe_FF_Steam_ArcaneDiamonds::StaticClass(),
		TEXT("Schematic_9-1_UnlockHydrothermalDiamonds"));
	ApplyMilestone(kSchematic9_1_1Path,
		TEXT("Celestial Transmutation - Arcane Equivalencies"),
		TEXT("Attunes the Celestial Transmutation Altar to transmute base ores, Sky-Silver, Sun-Gold, Aether Vapor, and Void-Shard Ore from Awakened Astral Matter."),
		{}, -1.0f, TEXT("Schematic_9-1-1"));
	ApplyMilestone(kSchematic9_2Path,
		TEXT("Singularity Weaving"),
		TEXT("Unlocks the Arcane Singularity Forge, Starlight Condensate & Void Essence distillation (on the Celestial Transmutation Altar), Crystallized Void Spheres, Reality Anchors, Chrono-Arcane Matrices, Grand Grimoire Nexus, and Steam-Tempered Philosopher's Stones."),
		{}, -1.0f, TEXT("Schematic_9-2"));
	AppendRecipeUnlockToSchematic(
		kSchematic9_2Path,
		UnlockRecipeBPClass,
		URecipe_FF_Steam_PhilosophersStone::StaticClass(),
		TEXT("Schematic_9-2_UnlockSteamPhilosophersStone"));
	ApplyMilestone(kSchematic9_3Path,
		TEXT("Grand Drafting Basilica Mk.3"),
		TEXT("Unlocks the towering 6x6x6 Grand Drafting Basilica Mk.3 for preserving and replicating monumental cathedral workshops across Elderglen."),
		{}, -1.0f, TEXT("Schematic_9-3"));
	ApplyMilestone(kSchematic9_4Path,
		TEXT("Astral Rift Gateways"),
		TEXT("Unlocks paired Main and Satellite Astral Gates alongside Singularity Vessels and Astral Warp Vessels to crown Phase 5 of the Spire of Ascension."),
		{}, -1.0f, TEXT("Schematic_9-4"));
	ApplyMilestone(kSchematic9_5Path,
		TEXT("Ascendant Mastery"),
		TEXT("Unlocks 1,200/min Astral Conduit Belts Mk.6, Astral Light Lifts Mk.6, Ascendant Aetherium reclamation, and waste-free Aetherium Mana Rods."),
		{}, -1.0f, TEXT("Schematic_9-5"));

	AppendRecipeUnlockToSchematic(kSchematic5_1Path, UnlockRecipeBPClass, URecipe_FF_Steam_Cinder::StaticClass(), TEXT("Schematic_5-1_UnlockCinderSteam"));
	AppendRecipeUnlockToSchematic(
		TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_compactedCoal.Research_Sulfur_compactedCoal_C"),
		UnlockRecipeBPClass, URecipe_FF_Steam_CompactedCoal::StaticClass(), TEXT("Research_Sulfur_CompactedCoal_UnlockSteam"));
	AppendRecipeUnlockToSchematic(
		TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_EnrichedCoal.Schematic_Alternate_EnrichedCoal_C"),
		UnlockRecipeBPClass, URecipe_FF_Steam_CompactedCoal::StaticClass(), TEXT("Schematic_Alternate_EnrichedCoal_UnlockSteam"));
	AppendRecipeUnlockToSchematic(
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryCart.ResourceSink_FactoryCart_C"),
		UnlockRecipeBPClass, URecipe_FF_AutomatonWaystation::StaticClass(), TEXT("ResourceSink_FactoryCart_UnlockWaystation"));
	AppendRecipeUnlockToSchematic(
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GoldenCart.ResourceSink_GoldenCart_C"),
		UnlockRecipeBPClass, URecipe_FF_AutomatonWaystation::StaticClass(), TEXT("ResourceSink_GoldenCart_UnlockWaystation"));

	// Tier 4 MAM Research Trees, 75 Tier 0-4 MAM Nodes & Recipes (Scholar's Study)
	auto ApplyResearchTreeMetadata = [](
		const TCHAR* TreePath,
		const TCHAR* DisplayName,
		const TCHAR* PreDesc,
		const TCHAR* PostDesc,
		const TCHAR* IconPath,
		const TCHAR* Label)
	{
		UClass* TreeClass = LoadGenericClass(TreePath, UFGResearchTree::StaticClass(), Label);
		UFGResearchTree* TreeCDO = TreeClass ? Cast<UFGResearchTree>(TreeClass->GetDefaultObject()) : nullptr;
		if (!IsValid(TreeCDO))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(TreeCDO);
		const FText NameTxt = FText::FromString(DisplayName);
		TreeCDO->mPreUnlockDisplayName = NameTxt;
		TreeCDO->mDisplayName = NameTxt;
		TreeCDO->mPreUnlockDescription = FText::FromString(PreDesc);
		TreeCDO->mPostUnlockDescription = FText::FromString(PostDesc);
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && IconPath && IconPath[0] != TEXT('\0'))
		{
			if (UTexture2D* IconTex = LoadAndKeepAsset<UTexture2D>(IconPath, Label))
			{
				TreeCDO->mResearchTreeIcon.SetResourceObject(IconTex);
				TreeCDO->mResearchTreeIcon.DrawAs = ESlateBrushDrawType::Image;
				TreeCDO->mResearchTreeIcon.SetImageSize(FVector2f(256.0f, 256.0f));
			}
		}
#else
		(void)IconPath;
#endif
	};

	struct FMamTreeMetaSpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* PreDesc;
		const TCHAR* PostDesc;
		const TCHAR* IconPath;
		const TCHAR* Label;
	};
	static const FMamTreeMetaSpec kMamTrees[] = {
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_Caterium.BPD_ResearchTree_Caterium_C"),
		  TEXT("Sun-Gold Artifice"),
		  TEXT("Recover gilded Sun-Gold Ore seams across Elderglen to begin Sun-Gold conductivity and precision clockwork studies."),
		  TEXT("Master Aldric's studies in Sun-Gold refining, Runic Limiters, Runed Sorting Gates, Conduit Cut-Off Levers, and Brass Lightning Pylons."),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldOre_512.T_Icon_SunGoldOre_512"),
		  TEXT("BPD_ResearchTree_Caterium") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_Quartz.BPD_ResearchTree_Quartz_C"),
		  TEXT("Crystalline Artifice"),
		  TEXT("Sample translucent Raw Quartz outcrops to unlock crystalline optics, Silica, Clockwork Explorers, Wind Riders, and Priority Mergers."),
		  TEXT("Scholar's Study treatises on Raw Quartz cutting, Silica, Crystal Oscillators, Wind Riders, Priority Mergers, and Clockwork Explorers."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RawQuartz_512.T_Icon_RawQuartz_512"),
		  TEXT("BPD_ResearchTree_Quartz") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_Sulfur.BPD_ResearchTree_Sulfur_C"),
		  TEXT("Brimstone Alchemy"),
		  TEXT("Gather pungent yellow Brimstone Ore to open pyrotechnic studies in Blasting Powder, the Arcane Grimoire, Elemental Spell Orbs, and Compacted Coal."),
		  TEXT("Alchemical studies in Brimstone Sulfur, Blasting Powder, the Arcane Grimoire, Fireball & Solar Nova Orbs, and high-heat Compacted Coal."),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrimstoneOre_512.T_Icon_BrimstoneOre_512"),
		  TEXT("BPD_ResearchTree_Sulfur") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_PowerSlugs.BPD_ResearchTree_PowerSlugs_C"),
		  TEXT("Temporal Leeches & Overclocking"),
		  TEXT("Collect luminous Temporal Leeches sipping ambient chrono-aether across the wilds to distill Temporal Fragments that quicken your workshops."),
		  TEXT("Master Aldric's arcana for rendering Blue, Yellow, and Purple Temporal Leeches into Temporal Fragments and attuning your Dowsing Compass."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_512.T_Icon_PowerShard_512"),
		  TEXT("BPD_ResearchTree_PowerSlugs") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_Mycelia.BPD_ResearchTree_Mycelia_C"),
		  TEXT("Fungal & Herbal Alchemy"),
		  TEXT("Harvest fibrous forest Mycelia caps to weave featherlight Fungal Fabric, Breath-Ward Masks, Silk Parachutes, and Elixirs."),
		  TEXT("Guild apothecary and weaving formulas drawn from Mycelia fibers, Fungal Fabric, Restorative Elixirs, and Breath-Ward gear."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Mycelia_512.T_Icon_Mycelia_512"),
		  TEXT("BPD_ResearchTree_Mycelia") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_Nutrients.BPD_ResearchTree_Nutrients_C"),
		  TEXT("Elderglen Herbarium"),
		  TEXT("Bring unverified Paleberries, Beryl Nuts, and Bacon Agarics to the Scholar's Study before trusting your apprentice stomach to them."),
		  TEXT("Master Aldric's field herbarium certifying Elderglen's wild edibles and distilling wholesome Nutritional Restorative Elixirs."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Paleberry_512.T_Icon_Paleberry_512"),
		  TEXT("BPD_ResearchTree_Nutrients") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_AlienOrganisms.BPD_ResearchTree_AlienOrganisms_C"),
		  TEXT("Elderglen Bestiary"),
		  TEXT("Study beast trophies felled in defense of the Guild to extract Beast Essence Phials, Iron-Bolt Launchers, and satchel enchantments."),
		  TEXT("Bestiary assays on Elderglen wildlife yielding Beast Protein, Beast Essence Phials, the Iron-Bolt Launcher, and satchel expansions."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastEssencePhial_512.T_Icon_BeastEssencePhial_512"),
		  TEXT("BPD_ResearchTree_AlienOrganisms") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_AlienTech.BPD_ResearchTree_AlienTech_C"),
		  TEXT("Eldritch Relics & Astral Arcana"),
		  TEXT("Inspect Dormant Astral Ore, Mercer Spheres, and Somersloops cautiously inside warded circles in the Scholar's Study."),
		  TEXT("Collegium arcana binding Astral Ore, Mercer Spheres, and Somersloops into Dimensional Rift Vaults and Workshop Amplifiers."),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralFluctuator_512.T_Icon_AstralFluctuator_512"),
		  TEXT("BPD_ResearchTree_AlienTech") },
	};
	for (const FMamTreeMetaSpec& TSpec : kMamTrees)
	{
		ApplyResearchTreeMetadata(TSpec.Path, TSpec.DisplayName, TSpec.PreDesc, TSpec.PostDesc, TSpec.IconPath, TSpec.Label);
	}

	struct FMamNodeTextSpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
	};
	static const FMamNodeTextSpec kMamNodes[] = {
		// Caterium (Sun-Gold)
		{ kResearchCaterium0Path, TEXT("Sun-Gold Ore"),
		  TEXT("Certifies gilded Sun-Gold Ore seams on your Dowsing Compass, prized across the Guild for its unmatched astral conductivity."),
		  TEXT("Research_Caterium_0") },
		{ kResearchCaterium1Path, TEXT("Sun-Gold Refining"),
		  TEXT("Refines raw Sun-Gold Ore inside Stone Bloomeries into radiant Sun-Gold Ingots."),
		  TEXT("Research_Caterium_1") },
		{ kResearchCaterium2Path, TEXT("Sun-Gold Wire"),
		  TEXT("Draws conductive Sun-Gold Wire essential for Clockwork Cogitators, arcane windings, and Conjured Timber."),
		  TEXT("Research_Caterium_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_2_1.Research_Caterium_2_1_C"), TEXT("Conduit-Glide Hook"),
		  TEXT("Forges the handheld Conduit-Glide Hook pulley for skimming swiftly across overhead power conduit lines."),
		  TEXT("Research_Caterium_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3.Research_Caterium_3_C"), TEXT("Caterium Artifice"),
		  TEXT("Opens higher Sun-Gold clockwork and conductive control treatises in the Scholar's Study."),
		  TEXT("Research_Caterium_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3_2.Research_Caterium_3_2_C"), TEXT("Shock-Ward Bolt"),
		  TEXT("Arms crossbow quarrels with wound Sun-Gold induction coils that deliver a stunning lightning jolt on impact."),
		  TEXT("Research_Caterium_3_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1.Research_Caterium_4_1_C"), TEXT("Runic Limiter"),
		  TEXT("Binds Hammered Copper Sheets and Sun-Gold Wire into Runic Limiters that discipline unruly clockwork currents."),
		  TEXT("Research_Caterium_4_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1_1.Research_Caterium_4_1_1_C"), TEXT("Runed Sorting Gate"),
		  TEXT("Unlocks Runed Sorting Gates and Lift Sorting Gates able to filter distinct items along specific belt exits."),
		  TEXT("Research_Caterium_4_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1_2.Research_Caterium_4_1_2_C"), TEXT("Conduit Cut-Off Lever"),
		  TEXT("Unlocks the dressed-stone Conduit Cut-Off Lever pedestal to isolate grid wings with a brisk throw."),
		  TEXT("Research_Caterium_4_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_2.Research_Caterium_4_2_C"), TEXT("Reinforced Power Post Mk.2"),
		  TEXT("Unlocks Stone Power Posts Mk.2 bearing seven conduit anchor lugs for busier guild yards."),
		  TEXT("Research_Caterium_4_2") },

		// Quartz (including Satchel & Wind Riders housed on Quartz tree)
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_0.Research_Quartz_0_C"), TEXT("Raw Quartz"),
		  TEXT("Registers towering translucent Raw Quartz crystal veins with your Dowsing Compass."),
		  TEXT("Research_Quartz_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_1.Research_Quartz_1_1_C"), TEXT("Quartz Crystals"),
		  TEXT("Cuts Raw Quartz into resonant twin Quartz Crystal prisms for optics and clockwork resonators."),
		  TEXT("Research_Quartz_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_2.Research_Quartz_1_2_C"), TEXT("Silica"),
		  TEXT("Grinds Raw Quartz into fine Silica mineral powder for crystal smelting, mortar blends, and quartz-faced cogitators."),
		  TEXT("Research_Quartz_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_3.Research_Caterium_4_3_C"), TEXT("Wind Riders"),
		  TEXT("Forges spring-tempered mithril and brass Wind Riders that boost sprint speed and leaping range."),
		  TEXT("Research_Caterium_4_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3_1.Research_Caterium_3_1_C"), TEXT("Expanded Satchel"),
		  TEXT("Enchants your frontier satchel with six additional carry pockets stabilized by Silica dust."),
		  TEXT("Research_Caterium_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_2_1.Research_Quartz_2_1_C"), TEXT("Shatter Bolts"),
		  TEXT("Flets Iron Bolts with crystalline Quartz clusters that burst into a broad volley of jagged splinters."),
		  TEXT("Research_Quartz_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_2.Research_Quartz_2_C"), TEXT("Crystal Oscillator"),
		  TEXT("Tunes cut Quartz Crystals inside a brass fork assembly to generate steady harmonic pulses."),
		  TEXT("Research_Quartz_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3_1.Research_Quartz_3_1_C"), TEXT("Clockwork Explorer"),
		  TEXT("Unlocks the sprung brass-and-mahogany Clockwork Explorer carriage built for steep crags and rugged trails."),
		  TEXT("Research_Quartz_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_PriorityMerger.Research_Quartz_PriorityMerger_C"), TEXT("Priority Merger"),
		  TEXT("Unlocks Priority Mergers and Lift Mergers calibrated to favor primary supply trunks over side feeds."),
		  TEXT("Research_Quartz_PriorityMerger") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3_4.Research_Quartz_3_4_C"), TEXT("Aether Tempest Orb"),
		  TEXT("Tunes crystalline Spell Orbs with harmonic brass rings to hurl boulders, brush, and brutes skyward via shockwave."),
		  TEXT("Research_Quartz_3_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3.Research_Quartz_3_C"), TEXT("Signal Systems"),
		  TEXT("Combines Crystal Oscillators with Clockwork Cogitators to open long-range arcane scrying studies."),
		  TEXT("Research_Quartz_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_4_1.Research_Quartz_4_1_C"), TEXT("Relic Resonance Scanning"),
		  TEXT("Attunes your Dowsing Compass to detect battered Runic Cipher-Slates resting beside fallen Arrival Vessels."),
		  TEXT("Research_Quartz_4_1") },

		// Sulfur (Brimstone Alchemy)
		{ kResearchSulfur0Path, TEXT("Brimstone Sulfur"),
		  TEXT("Attunes your Dowsing Compass to bright crystalline Brimstone Ore veins across Elderglen."),
		  TEXT("Research_Sulfur_0") },
		{ kResearchSulfur1Path, TEXT("Blasting Powder"),
		  TEXT("Compounds Brimstone Ore with Anthracite Coal inside a Cobble Gear-Mason to brew Blasting Powder."),
		  TEXT("Research_Sulfur_1") },
		{ kResearchSulfur2Path, TEXT("Volatile Applications"),
		  TEXT("Prepares stabilized blasting ordnance formulas for boulder clearing and siege demolition."),
		  TEXT("Research_Sulfur_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_3_1.Research_Sulfur_3_1_C"), TEXT("Arcane Grimoire & Fireball Orb"),
		  TEXT("Binds the gilded Arcane Grimoire casting spellbook and volatile molten-amber Fireball Orbs for clearing boulders and briars."),
		  TEXT("Research_Sulfur_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5.Research_Sulfur_5_C"), TEXT("Expanded Apprentice Belt"),
		  TEXT("Folds brimstone pocket wards into your belt to carry an additional handheld tool slot."),
		  TEXT("Research_Sulfur_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_ExperimentalPower.Research_Sulfur_ExperimentalPower_C"), TEXT("Experimental Power Arts"),
		  TEXT("Opens dense high-heat alchemical fuel combinations for steam boilers and overland coaches."),
		  TEXT("Research_Sulfur_ExperimentalPower") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_compactedCoal.Research_Sulfur_compactedCoal_C"), TEXT("Compacted Coal"),
		  TEXT("Compresses Anthracite Coal and Brimstone Ore in a Cobble Gear-Mason into dense Compacted Coal briquettes for Firetube, Mithril, and Aether-Core Steam Boilers."),
		  TEXT("Research_Sulfur_compactedCoal") },

		// Temporal Leeches & Overclocking
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_1.Research_PowerSlugs_1_C"), TEXT("Blue Temporal Leeches"),
		  TEXT("Distills modest azure Blue Temporal Leeches into crystalline Temporal Fragments."),
		  TEXT("Research_PowerSlugs_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_2.Research_PowerSlugs_2_C"), TEXT("Overclocking"),
		  TEXT("Unlocks workshop Overclocking and Underclocking using socketed Temporal Fragments."),
		  TEXT("Research_PowerSlugs_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_3.Research_PowerSlugs_3_C"), TEXT("Leech Divining"),
		  TEXT("Attunes your Dowsing Compass to trace wild Temporal Leeches sipping ambient chrono-aether in the frontier."),
		  TEXT("Research_PowerSlugs_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_4.Research_PowerSlugs_4_C"), TEXT("Yellow Temporal Leeches"),
		  TEXT("Refines golden mature Yellow Temporal Leeches into twin crystalline Temporal Fragments."),
		  TEXT("Research_PowerSlugs_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_5.Research_PowerSlugs_5_C"), TEXT("Purple Temporal Leeches"),
		  TEXT("Refines elder violet Purple Temporal Leeches into five radiant Temporal Fragments apiece."),
		  TEXT("Research_PowerSlugs_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_6.Research_PowerSlugs_6_C"), TEXT("Conjured Temporal Fragments"),
		  TEXT("Synthesizes radiant Temporal Fragments directly from Chrono-Shards and Starlight Condensate inside the Arcane Singularity Forge, liberating overclocking from wild leeches."),
		  TEXT("Research_PowerSlugs_6") },

		// Mycelia (Fungal & Herbal Alchemy)
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_1.Research_Mycelia_1_C"), TEXT("Mycelia"),
		  TEXT("Renders fibrous forest Mycelia caps into slow-burning Mulched Biomass."),
		  TEXT("Research_Mycelia_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_2.Research_Mycelia_2_C"), TEXT("Fungal Fabric"),
		  TEXT("Weaves Mycelia and Mulched Biomass into tough, featherlight Fungal Fabric bolts."),
		  TEXT("Research_Mycelia_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_3.Research_Mycelia_3_C"), TEXT("Silk Parachute"),
		  TEXT("Stitches a reusable fungal-silk glide canopy for descending cliffs intact."),
		  TEXT("Research_Mycelia_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_4.Research_Mycelia_4_C"), TEXT("Restorative Virtues"),
		  TEXT("Confirms the curative potency of Elderglen Mycelia for apprentice healing elixirs."),
		  TEXT("Research_Mycelia_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_5.Research_Mycelia_5_C"), TEXT("Vitamin Inhaler"),
		  TEXT("Brews Mycelia and Paleberries into a crisp Vitamin Restorative Elixir draught."),
		  TEXT("Research_Mycelia_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_6.Research_Mycelia_6_C"), TEXT("Therapeutic Inhaler"),
		  TEXT("Compounds Mycelia, Bacon Agaric, and Beast Protein into a potent Therapeutic Restorative Elixir."),
		  TEXT("Research_Mycelia_6") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_7.Research_Mycelia_7_C"), TEXT("Expanded Toolbelt"),
		  TEXT("Sews reinforced Fungal Fabric harness loops to add an extra handheld equipment slot."),
		  TEXT("Research_Mycelia_7") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_8.Research_Mycelia_8_C"), TEXT("Venom Miasma Orb"),
		  TEXT("Infuses caged Spell Orbs with emerald fungal toxins to blanket unruly beasts beneath a stinging alchemical cloud."),
		  TEXT("Research_Mycelia_8") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_GasMask.Research_Mycelia_GasMask_C"), TEXT("Breath-Ward Mask"),
		  TEXT("Fashions a stitched leather-and-brass Breath-Ward Mask with charcoal filters against swamp miasma."),
		  TEXT("Research_Mycelia_GasMask") },

		// Nutrients (Elderglen Herbarium)
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_0.Research_Nutrients_0_C"), TEXT("Paleberry"),
		  TEXT("Certifies wild Paleberries as wholesome mortal fare and scribes them onto your Dowsing Compass."),
		  TEXT("Research_Nutrients_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_1.Research_Nutrients_1_C"), TEXT("Beryl Nut"),
		  TEXT("Certifies crunchy emerald-shelled Beryl Nuts for digestion and attunes your Dowsing Compass."),
		  TEXT("Research_Nutrients_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_2.Research_Nutrients_2_C"), TEXT("Bacon Agaric"),
		  TEXT("Certifies striped woodland Bacon Agarics as safe foraging nourishment on your Dowsing Compass."),
		  TEXT("Research_Nutrients_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_3.Research_Nutrients_3_C"), TEXT("Herbal Distillation"),
		  TEXT("Adapts herbarium alchemy to concentrate wild Elderglen flora into soothing healing draughts."),
		  TEXT("Research_Nutrients_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_4.Research_Nutrients_4_C"), TEXT("Nutritional Inhaler"),
		  TEXT("Distills Paleberries, Beryl Nuts, and Bacon Agaric into a revitalizing Herbal Restorative Elixir."),
		  TEXT("Research_Nutrients_4") },

		// Alien Organisms (Elderglen Bestiary)
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_0.Research_ACarapace_0_C"), TEXT("Hog Bestiary"),
		  TEXT("Catalogs Fluffy-Tailed Hog anatomy and distills Hog Remains into dense Beast Protein."),
		  TEXT("Research_ACarapace_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_0.Research_AOrgans_0_C"), TEXT("Drake & Hydra Bestiary"),
		  TEXT("Examines fire-spitting Drakes and three-headed Hydras, rendering Drake Remains into Beast Protein."),
		  TEXT("Research_AOrgans_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Hatcher.Research_AO_Hatcher_C"), TEXT("Wyvern Bestiary"),
		  TEXT("Studies thorny Wyvern brood-nests and ember-veined eggshells so Wyvern Remains may be distilled cleanly into Beast Protein."),
		  TEXT("Research_AO_Hatcher") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Stinger.Research_AO_Stinger_C"), TEXT("Stinger Bestiary"),
		  TEXT("Dissects subterranean Stinger fangs and converts Stinger Remains into Beast Protein."),
		  TEXT("Research_AO_Stinger") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_DNACapsule.Research_AO_DNACapsule_C"), TEXT("Beast Essence Alchemy"),
		  TEXT("Renders Beast Protein into abundant Mulched Biomass or corked Beast Essence Phials prized by the Guild Tribute Kiln."),
		  TEXT("Research_AO_DNACapsule") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Pre_Rebar.Research_AO_Pre_Rebar_C"), TEXT("Bolt-Launcher Blueprints"),
		  TEXT("Drafts torsion-prod blueprints for a rugged apprentice hand crossbow suited to frontier defense."),
		  TEXT("Research_AO_Pre_Rebar") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_2.Research_ACarapace_2_C"), TEXT("Iron-Bolt Launcher"),
		  TEXT("Forges the oak-and-steel Iron-Bolt Launcher hand crossbow along with forged Iron Bolts."),
		  TEXT("Research_ACarapace_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_2.Research_AOrgans_2_C"), TEXT("Protein Inhaler"),
		  TEXT("Blends Beast Protein with Beryl Nuts to restore vigor after bruising encounters in the wilds."),
		  TEXT("Research_AOrgans_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_3.Research_AOrgans_3_C"), TEXT("Expanded Satchel"),
		  TEXT("Stitches six extra dimensional carry pockets into your satchel using bottled Beast Essence."),
		  TEXT("Research_AOrgans_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_3.Research_ACarapace_3_C"), TEXT("Expanded Toolbelt"),
		  TEXT("Wards an extra handheld weapon or tool holster onto your belt using Beast Essence Phials."),
		  TEXT("Research_ACarapace_3") },

		// Alien Tech (Eldritch Relics & Astral Arcana)
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_SAM.Research_Alien_SAM_C"), TEXT("Astral Ore"),
		  TEXT("Registers Dormant Astral Ore veins with your Dowsing Compass while keeping its matter safely quiet."),
		  TEXT("Research_Alien_SAM") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_ActiveSAM.Research_Alien_ActiveSAM_C"), TEXT("Awakened Astral Matter"),
		  TEXT("Rouses Dormant Astral Ore inside warded runic cages into Awakened Astral Matter."),
		  TEXT("Research_Alien_ActiveSAM") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_SAMFluctuator.Research_Alien_SAMFluctuator_C"), TEXT("Astral Fluctuator"),
		  TEXT("Forges resonant brass tuning forks that command Awakened Astral Matter through rhythmic spark-pulses."),
		  TEXT("Research_Alien_SAMFluctuator") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_MercerSphere.Research_Alien_MercerSphere_C"), TEXT("Mercer Sphere"),
		  TEXT("Charts Sage Mercer's chain-wrought eldritch spheres across Elderglen on your Dowsing Compass."),
		  TEXT("Research_Alien_MercerSphere") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_Somersloop.Research_Alien_Somersloop_C"), TEXT("Somersloop"),
		  TEXT("Scribes Archivist Somerville's impossible twisted relics onto your Dowsing Compass."),
		  TEXT("Research_Alien_Somersloop") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStorage.Research_Alien_CentralStorage_C"), TEXT("Dimensional Rift Vault"),
		  TEXT("Unlocks the Dimensional Rift Vault reliquary that dissolves supplied goods across the veil into shared guild storage."),
		  TEXT("Research_Alien_CentralStorage") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_01.Research_Alien_CentralStackExpansion_01_C"), TEXT("Rift Vault Expansion (200%)"),
		  TEXT("Doubles the Dimensional Rift Vault stack capacity to 200% by condensing stored essence into primal motes."),
		  TEXT("Research_Alien_CentralStackExpansion_01") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_02.Research_Alien_CentralStackExpansion_02_C"), TEXT("Rift Vault Expansion (300%)"),
		  TEXT("Expands Dimensional Rift Vault stack capacity to 300% through deeper astral compression spells."),
		  TEXT("Research_Alien_CentralStackExpansion_02") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_03.Research_Alien_CentralStackExpansion_03_C"), TEXT("Rift Vault Expansion (400%)"),
		  TEXT("Expands Dimensional Rift Vault stack capacity to 400%, packing entire stockpiles beyond mortal space."),
		  TEXT("Research_Alien_CentralStackExpansion_03") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_04.Research_Alien_CentralStackExpansion_04_C"), TEXT("Rift Vault Expansion (500%)"),
		  TEXT("Perfects Dimensional Rift Vault stack capacity to 500% at the utmost density eldritch wards permit."),
		  TEXT("Research_Alien_CentralStackExpansion_04") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_01.Research_Alien_CentralUploadBoost_01_C"), TEXT("Rift Transfer: 30/min"),
		  TEXT("Quickens Dimensional Rift Vault dissolution speed to 30 items per minute using recovered heat-motion."),
		  TEXT("Research_Alien_CentralUploadBoost_01") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_02.Research_Alien_CentralUploadBoost_02_C"), TEXT("Rift Transfer: 60/min"),
		  TEXT("Quickens Dimensional Rift Vault dissolution speed to 60 items per minute by nudging neighboring motes."),
		  TEXT("Research_Alien_CentralUploadBoost_02") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_03.Research_Alien_CentralUploadBoost_03_C"), TEXT("Rift Transfer: 120/min"),
		  TEXT("Quickens Dimensional Rift Vault dissolution speed to 120 items per minute via clustered sigil memory."),
		  TEXT("Research_Alien_CentralUploadBoost_03") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_04.Research_Alien_CentralUploadBoost_04_C"), TEXT("Rift Transfer: 240/min"),
		  TEXT("Perfects Dimensional Rift Vault transfer speed to 240 items per minute with instantaneous astral recall."),
		  TEXT("Research_Alien_CentralUploadBoost_04") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_PortalPotty.Research_Alien_PortalPotty_C"), TEXT("Astral Privy Network"),
		  TEXT("Unlocks the guild's enchanted privy booth, transmuting mortal waste harmlessly into kindling across the veil."),
		  TEXT("Research_Alien_PortalPotty") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_BoosterBlocker.Research_Alien_BoosterBlocker_C"), TEXT("Eldritch Energy Binding"),
		  TEXT("Charts safe arcane containment wards for channeling living Somersloop loops inside your workshops."),
		  TEXT("Research_Alien_BoosterBlocker") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_ProductionBooster.Research_Alien_ProductionBooster_C"), TEXT("Arcane Workshop Amplifier"),
		  TEXT("Attunes Somersloop amplification sockets across every bloomery, shaping mill, mason, and forge you construct."),
		  TEXT("Research_Alien_ProductionBooster") },
		// Tier 5 Scholar's Study (MAM) Nodes
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5.Research_Caterium_5_C"), TEXT("Swift-Weave Conduit"),
		  TEXT("Looms dense Sun-Gold filament buses in Tempered Alchemical Glass to assemble Swift-Weave Conduits in the Clockwork Grand Assembler."),
		  TEXT("Research_Caterium_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5_1.Research_Caterium_5_1_C"), TEXT("Priority Cut-Off Lever"),
		  TEXT("Unlocks the dial-indexed Priority Cut-Off Lever for automatic circuit shedding across prioritized kingdom power grids."),
		  TEXT("Research_Caterium_5_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_6_3.Research_Caterium_6_3_C"), TEXT("Seeker Shot Guidance"),
		  TEXT("Inscribes Sun-Gold tracking runes onto Smokeless Powder cartridges, unlocking guided Seeker Shot rounds for the Arcane Arquebus."),
		  TEXT("Research_Caterium_6_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_7_2.Research_Caterium_7_2_C"), TEXT("Geothermal Vent Tap"),
		  TEXT("Unlocks the towering Geothermal Vent Tap to harvest steady subterranean geyser heat cleanly with zero fuel."),
		  TEXT("Research_Caterium_7_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_3.Research_Sulfur_3_C"), TEXT("Smokeless Powder"),
		  TEXT("Refines Blasting Powder with Crude Aether inside the Distillation Alembic to mill potent Smokeless Powder."),
		  TEXT("Research_Sulfur_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4_1.Research_Sulfur_4_1_C"), TEXT("Arcane Arquebus"),
		  TEXT("Unlocks the repeating rotary-drum Arcane Arquebus and Runic Shot ammunition at the Timber Workshop."),
		  TEXT("Research_Sulfur_4_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4_2.Research_Sulfur_4_2_C"), TEXT("Blasting Iron Bolt"),
		  TEXT("Forwards Smokeless Powder charges into explosive Blasting Iron Bolts for heavy armor-breaking crossbow volleys."),
		  TEXT("Research_Sulfur_4_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4.Research_Sulfur_4_C"), TEXT("Cinder Swarm Orb"),
		  TEXT("Compounds multi-orb crimson Cinder Swarm spheres inside the Cobble Gear-Mason that burst into six orbiting fireballs."),
		  TEXT("Research_Sulfur_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_TurboFuel.Research_Sulfur_TurboFuel_C"), TEXT("Turbofuel Spirits"),
		  TEXT("Infuses Distilled Aether Spirits with Compacted Coal in the Distillation Alembic to brew volatile Turbofuel Spirits."),
		  TEXT("Research_Sulfur_TurboFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_2_1.Research_Mycelia_2_1_C"), TEXT("Alchemical Fabric"),
		  TEXT("Unlocks an alchemical Distillation Alembic method weaving Fungal Fabric cleanly from Alchemical Amber Resin and Pure Spring Water."),
		  TEXT("Research_Mycelia_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrganisms_2.Research_AOrganisms_2_C"), TEXT("Hostile Bestiary Attunement"),
		  TEXT("Attunes your Dowsing Compass to detect Hostile Beasts and frontier creature spoor."),
		  TEXT("Research_AOrganisms_2") },
		// Tier 6 Scholar's Study (MAM) Nodes
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_7_1.Research_Caterium_7_1_C"), TEXT("Arcane Programmable Splitter"),
		  TEXT("Unlocks Arcane Programmable Splitters and Lift Splitters sorting complex multi-item streams by stacked rune filters."),
		  TEXT("Research_Caterium_7_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5_2.Research_Caterium_5_2_C"), TEXT("Daisy-Chain Conduit"),
		  TEXT("Enhances arcane power poles and relay sconces with an extra Sun-Gold daisy-chain binding for clean grid expansion."),
		  TEXT("Research_Caterium_5_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_4.Research_Quartz_4_C"), TEXT("Astral Scrying Spire"),
		  TEXT("Unlocks the towering Astral Scrying Spire to chart distant mineral seams, relics, and surrounding Elderglen topography."),
		  TEXT("Research_Quartz_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_6.Research_Sulfur_6_C"), TEXT("Master Alchemist's Satchel"),
		  TEXT("Wards six additional frontier carry pockets directly into your alchemical leather satchel."),
		  TEXT("Research_Sulfur_6") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralInventory.Research_Alien_CentralInventory_C"), TEXT("Manual Rift Uploader"),
		  TEXT("Enables instantaneous manual transference of satchel wares directly into your Dimensional Rift Vault from anywhere."),
		  TEXT("Research_Alien_CentralInventory") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_PowerBooster.Research_Alien_PowerBooster_C"), TEXT("Astral Ley-Line Augmenter"),
		  TEXT("Unlocks the monumental Astral Ley-Line Augmenter multiplying total realm power generation by 10% plus 500 MW."),
		  TEXT("Research_Alien_PowerBooster") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_BoosterFuel.Research_Alien_BoosterFuel_C"), TEXT("Astral Power Matrix"),
		  TEXT("Synthesizes glowing Astral Power Matrices inside the Arcane Singularity Forge to boost Astral Ley-Line Augmenters from 10% to 30% realm power multiplication."),
		  TEXT("Research_Alien_BoosterFuel") },
		// Tier 7–8 Scholar's Study (MAM) Sulfur Endgame Nodes
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5_1.Research_Sulfur_5_1_C"), TEXT("Solar Nova Orb"),
		  TEXT("Fuses Enriched Runed Void-Cells with Archmage starfire in the Clockwork Grand Assembler to forge the cataclysmic Solar Nova Orb."),
		  TEXT("Research_Sulfur_5_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5_2.Research_Sulfur_5_2_C"), TEXT("Runic Volley Shot"),
		  TEXT("Bottles Turbofuel Spirits around Runed Shot inside a Pressurized Alchemical Calcinator to empower rapid-fire Runic Volley Shot."),
		  TEXT("Research_Sulfur_5_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5_2_Hidden.Research_Sulfur_5_2_Hidden_C"), TEXT("Packaged Runic Volley Shot"),
		  TEXT("Alternately brews Runic Volley Shot cleanly using Bottled Turbofuel Spirits inside the Clockwork Grand Assembler."),
		  TEXT("Research_Sulfur_5_2_Hidden") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_RocketFuel.Research_Sulfur_RocketFuel_C"), TEXT("Starfire Elixir"),
		  TEXT("Synthesizes crimson Starfire Elixir in a Pressurized Alchemical Calcinator for apex thermal generators, Clockwork Owls, and coaches."),
		  TEXT("Research_Sulfur_RocketFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_IonizedFuel.Research_Sulfur_IonizedFuel_C"), TEXT("Celestial Plasma"),
		  TEXT("Charges Starfire Elixir with Radiant Shards inside a Distillation Alembic into glowing Celestial Plasma — the Study's zenith propellant."),
		  TEXT("Research_Sulfur_IonizedFuel") },
	};
	for (const FMamNodeTextSpec& MSpec : kMamNodes)
	{
		ApplyMilestone(MSpec.Path, MSpec.DisplayName, MSpec.Description, {}, -1.0f, MSpec.Label);
	}

	// Preserve Tier 4 cost override on Brass Lightning Pylons Mk.3 (Research_Caterium_6_2)
	ApplyMilestone(kResearchCaterium6_2Path,
		TEXT("Brass Lightning Pylons Mk.3"),
		TEXT("Unlocks tall Tesla-crowned Brass Lightning Pylons Mk.3 capable of linking up to ten arcane conduit spans."),
		{ { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), 25 }, { kDescSteelPipePath, TEXT("Desc_SteelPipe"), 200 }, { kDescHighSpeedWirePath, TEXT("Desc_HighSpeedWire"), 200 } },
		-1.0f, TEXT("Research_Caterium_6_2"));

	// Align Compacted Coal alternate schematic & all Tier 0-4 MAM recipe display names with FantisFactory vocabulary
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_EnrichedCoal.Schematic_Alternate_EnrichedCoal_C"),
		TEXT("Compacted Coal"),
		TEXT("Compresses Anthracite Coal and Brimstone Ore into dense, clean-burning Compacted Coal fuel briquettes."),
		{}, -1.0f, TEXT("Schematic_Alternate_EnrichedCoal"));

	static const TCHAR* kMamInheritRecipePaths[] = {
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_AILimiter.Recipe_AILimiter_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_AlienDNACapsule.Recipe_AlienDNACapsule_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_BladeRunners.Recipe_BladeRunners_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_CentralStorage.Recipe_CentralStorage_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentMergerPriority.Recipe_ConveyorAttachmentMergerPriority_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentMergerPriorityLift.Recipe_ConveyorAttachmentMergerPriorityLift_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitterLift.Recipe_ConveyorAttachmentSplitterLift_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentMergerLift.Recipe_ConveyorAttachmentMergerLift_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitterSmart.Recipe_ConveyorAttachmentSplitterSmart_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitterSmartLift.Recipe_ConveyorAttachmentSplitterSmartLift_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_CrystalOscillator.Recipe_CrystalOscillator_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_Explorer.Recipe_Explorer_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Fabric.Recipe_Fabric_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_FilterGasMask.Recipe_FilterGasMask_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Gasmask.Recipe_Gasmask_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Gunpowder.Recipe_Gunpowder_C"),
		TEXT("/Game/FactoryGame/Recipes/Smelter/Recipe_IngotCaterium.Recipe_IngotCaterium_C"),
		TEXT("/Game/FactoryGame/Recipes/Smelter/Recipe_IngotSAM.Recipe_IngotSAM_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Nobelisk.Recipe_Nobelisk_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_NobeliskDetonator.Recipe_NobeliskDetonator_C"),
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Recipe_NobeliskGas.Recipe_NobeliskGas_C"),
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Recipe_NobeliskShockwave.Recipe_NobeliskShockwave_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_ObjectScanner.Recipe_ObjectScanner_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Parachute.Recipe_Parachute_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PortalPotty/Recipe_PortalPotty.Recipe_PortalPotty_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PowerPoleMk2.Recipe_PowerPoleMk2_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PowerSwitch.Recipe_PowerSwitch_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_QuartzCrystal.Recipe_QuartzCrystal_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Quickwire.Recipe_Quickwire_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_RebarGun.Recipe_RebarGun_C"),
		TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Recipe_Rebar_Spreadshot.Recipe_Rebar_Spreadshot_C"),
		TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Recipe_Rebar_Stunshot.Recipe_Rebar_Stunshot_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_SAMFluctuator.Recipe_SAMFluctuator_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Silica.Recipe_Silica_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_SpikedRebar.Recipe_SpikedRebar_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_ZipLine.Recipe_ZipLine_C"),
		// Tier 5 & Tier 5 MAM Standard / Bottling Recipes (inherit display names from Tier 5 Descriptors)
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_Plastic.Recipe_Plastic_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_Rubber.Recipe_Rubber_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_LiquidFuel.Recipe_LiquidFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_LiquidBiofuel.Recipe_LiquidBiofuel_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PetroleumCoke.Recipe_PetroleumCoke_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_FluidCanister.Recipe_FluidCanister_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_OilPump.Recipe_OilPump_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_OilRefinery.Recipe_OilRefinery_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Packager.Recipe_Packager_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorFuel.Recipe_GeneratorFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_IndustrialTank.Recipe_IndustrialTank_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorBeltMk4.Recipe_ConveyorBeltMk4_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorLiftMk4.Recipe_ConveyorLiftMk4_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_Truck.Recipe_Truck_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_FluidTruck.Recipe_FluidTruck_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_FluidTruckStation.Recipe_FluidTruckStation_C"),
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/Recipe_VehiclePath_Truck.Recipe_VehiclePath_Truck_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_FactoryCart.Recipe_FactoryCart_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_GoldenCart.Recipe_GoldenCart_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Recipe_CyberWagon.Recipe_CyberWagon_C"),
		TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/Recipe_VehiclePath_FactoryCart.Recipe_VehiclePath_FactoryCart_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_JetPack.Recipe_JetPack_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_HighSpeedConnector.Recipe_HighSpeedConnector_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_GunpowderMK2.Recipe_GunpowderMK2_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Cartridge.Recipe_Cartridge_C"),
		TEXT("/Game/FactoryGame/Equipment/Rifle/Ammo/Recipe_CartridgeSmart.Recipe_CartridgeSmart_C"),
		TEXT("/Game/FactoryGame/Equipment/RebarGun/Ammo/Recipe_Rebar_Explosive.Recipe_Rebar_Explosive_C"),
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Recipe_NobeliskCluster.Recipe_NobeliskCluster_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_SpaceRifleMk1.Recipe_SpaceRifleMk1_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PriorityPowerSwitch.Recipe_PriorityPowerSwitch_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorGeoThermal.Recipe_GeneratorGeoThermal_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PackagedWater.Recipe_PackagedWater_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PackagedCrudeOil.Recipe_PackagedCrudeOil_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PackagedOilResidue.Recipe_PackagedOilResidue_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_Fuel.Recipe_Fuel_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PackagedBiofuel.Recipe_PackagedBiofuel_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_PackagedTurboFuel.Recipe_PackagedTurboFuel_C"),
		// Tier 6, Phase 3 & Tier 6 MAM Recipes (inherit display names from Tier 6 Descriptors)
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_Computer.Recipe_Computer_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_4.Recipe_SpaceElevatorPart_4_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_5.Recipe_SpaceElevatorPart_5_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelineMK2.Recipe_PipelineMK2_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelineMK2_NoIndicator.Recipe_PipelineMK2_NoIndicator_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PipelinePumpMK2.Recipe_PipelinePumpMK2_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_BlueprintDesigner_Mk2.Recipe_BlueprintDesigner_Mk2_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_RailroadTrack.Recipe_RailroadTrack_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Recipe_TrainStation.Recipe_TrainStation_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Recipe_TrainDockingStation.Recipe_TrainDockingStation_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Recipe_TrainDockingStationLiquid.Recipe_TrainDockingStationLiquid_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Recipe_TrainPlatformEmpty.Recipe_TrainPlatformEmpty_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Recipe_TrainPlatformEmpty_02.Recipe_TrainPlatformEmpty_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Recipe_RailroadBlockSignal.Recipe_RailroadBlockSignal_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Recipe_RailroadPathSignal.Recipe_RailroadPathSignal_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/EndStop/Recipe_RailroadEndStop.Recipe_RailroadEndStop_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Train/Recipe_Locomotive.Recipe_Locomotive_C"),
		TEXT("/Game/FactoryGame/Recipes/Vehicle/Train/Recipe_FreightWagon.Recipe_FreightWagon_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorAttachmentSplitterProgrammable.Recipe_ConveyorAttachmentSplitterProgrammable_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_RadarTower.Recipe_RadarTower_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_AlienPowerBuilding.Recipe_AlienPowerBuilding_C"),
		// Tier 7–8 Items, Equipment, Buildings & Sulfur Endgame Recipes (inherit display names from Descriptors)
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_AluminaSolution.Recipe_AluminaSolution_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_AluminumScrap.Recipe_AluminumScrap_C"),
		TEXT("/Game/FactoryGame/Recipes/Smelter/Recipe_IngotAluminum.Recipe_IngotAluminum_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_AluminumSheet.Recipe_AluminumSheet_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_AluminumCasing.Recipe_AluminumCasing_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_SulfuricAcid.Recipe_SulfuricAcid_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedAlumina.Recipe_PackagedAlumina_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedSulfuricAcid.Recipe_PackagedSulfuricAcid_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_Battery.Recipe_Battery_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_RadioControlUnit.Recipe_RadioControlUnit_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_ComputerSuper.Recipe_ComputerSuper_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_7.Recipe_SpaceElevatorPart_7_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_FilterHazmat.Recipe_FilterHazmat_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_HazmatSuit.Recipe_HazmatSuit_C"),
		TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_Hoverpack.Recipe_Hoverpack_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Blender.Recipe_Blender_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorBeltMk5.Recipe_ConveyorBeltMk5_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorLiftMk5.Recipe_ConveyorLiftMk5_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_UraniumCell.Recipe_UraniumCell_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_NuclearFuelRod.Recipe_NuclearFuelRod_C"),
		TEXT("/Game/FactoryGame/Recipes/Blender/Recipe_NonFissileUranium.Recipe_NonFissileUranium_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_PlutoniumCell.Recipe_PlutoniumCell_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_PlutoniumFuelRod.Recipe_PlutoniumFuelRod_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_ElectromagneticControlRod.Recipe_ElectromagneticControlRod_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_GasTank.Recipe_GasTank_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedNitrogen.Recipe_PackagedNitrogen_C"),
		TEXT("/Game/FactoryGame/Recipes/Blender/Recipe_NitricAcid.Recipe_NitricAcid_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedNitricAcid.Recipe_PackagedNitricAcid_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_HeatSink.Recipe_HeatSink_C"),
		TEXT("/Game/FactoryGame/Recipes/Blender/Recipe_CoolingSystem.Recipe_CoolingSystem_C"),
		TEXT("/Game/FactoryGame/Recipes/Blender/Recipe_FusedModularFrame.Recipe_FusedModularFrame_C"),
		TEXT("/Game/FactoryGame/Recipes/Manufacturer/Recipe_MotorTurbo.Recipe_MotorTurbo_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_CopperDust.Recipe_CopperDust_C"),
		TEXT("/Game/FactoryGame/Recipes/Assembler/Recipe_PressureConversionCube.Recipe_PressureConversionCube_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_6.Recipe_SpaceElevatorPart_6_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_8.Recipe_SpaceElevatorPart_8_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_9.Recipe_SpaceElevatorPart_9_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_GeneratorNuclear.Recipe_GeneratorNuclear_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_DroneStation.Recipe_DroneStation_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_DroneTransport.Recipe_DroneTransport_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_FrackingSmasher.Recipe_FrackingSmasher_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_FrackingExtractor.Recipe_FrackingExtractor_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_MinerMk3.Recipe_MinerMk3_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_HadronCollider.Recipe_HadronCollider_C"),
		TEXT("/Game/FactoryGame/Recipes/Blender/Recipe_RocketFuel.Recipe_RocketFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedRocketFuel.Recipe_PackagedRocketFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_IonizedFuel.Recipe_IonizedFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_PackagedIonizedFuel.Recipe_PackagedIonizedFuel_C"),
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/Recipe_NobeliskNuke.Recipe_NobeliskNuke_C"),
		TEXT("/Game/FactoryGame/Equipment/Rifle/Ammo/Recipe_CartridgeChaos.Recipe_CartridgeChaos_C"),
		// Tier 9 Ascendant Arcana Buildings, Transmutations & Zenith Components
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Converter.Recipe_Converter_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_QuantumEncoder.Recipe_QuantumEncoder_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_Portal.Recipe_Portal_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_PortalSatellite.Recipe_PortalSatellite_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorBeltMk6.Recipe_ConveyorBeltMk6_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_ConveyorLiftMk6.Recipe_ConveyorLiftMk6_C"),
		TEXT("/Game/FactoryGame/Recipes/Buildings/Recipe_BlueprintDesigner_Mk3.Recipe_BlueprintDesigner_Mk3_C"),
		TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_DarkEnergy.Recipe_DarkEnergy_C"),
		TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_QuantumEnergy.Recipe_QuantumEnergy_C"),
		TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_TimeCrystal.Recipe_TimeCrystal_C"),
		TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_Ficsonium.Recipe_Ficsonium_C"),
		TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_FicsiteMesh.Recipe_FicsiteMesh_C"),
		TEXT("/Game/FactoryGame/Recipes/HadronCollider/Recipe_Diamond.Recipe_Diamond_C"),
		TEXT("/Game/FactoryGame/Recipes/HadronCollider/Recipe_DarkMatter.Recipe_DarkMatter_C"),
		TEXT("/Game/FactoryGame/Recipes/HadronCollider/Recipe_SingularityCell.Recipe_SingularityCell_C"),
		TEXT("/Game/FactoryGame/Recipes/HadronCollider/Recipe_FicsoniumFuelRod.Recipe_FicsoniumFuelRod_C"),
		TEXT("/Game/FactoryGame/Recipes/QuantumEncoder/Recipe_SuperpositionOscillator.Recipe_SuperpositionOscillator_C"),
		TEXT("/Game/FactoryGame/Recipes/QuantumEncoder/Recipe_TemporalProcessor.Recipe_TemporalProcessor_C"),
		TEXT("/Game/FactoryGame/Recipes/QuantumEncoder/Recipe_AlienPowerFuel.Recipe_AlienPowerFuel_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_10.Recipe_SpaceElevatorPart_10_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_11.Recipe_SpaceElevatorPart_11_C"),
		TEXT("/Game/FactoryGame/Recipes/SpaceElevatorParts/Recipe_SpaceElevatorPart_12.Recipe_SpaceElevatorPart_12_C"),
	};
	for (const TCHAR* RecipePath : kMamInheritRecipePaths)
	{
		if (TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RecipePath, TEXT("MamInheritRecipe")))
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

	struct FMamNamedRecipeSpec
	{
		const TCHAR* RecipePath;
		const TCHAR* DisplayName;
		const TCHAR* Label;
	};
	static const FMamNamedRecipeSpec kMamNamedRecipes[] = {
		{ TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_EnrichedCoal.Recipe_Alternate_EnrichedCoal_C"),
		  TEXT("Compacted Coal"), TEXT("Recipe_CompactedCoal") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Biomass_Leaves.Recipe_Biomass_Leaves_C"),
		  TEXT("Mulched Biomass (Brushwood)"), TEXT("Recipe_Biomass_Leaves") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Biomass_Wood.Recipe_Biomass_Wood_C"),
		  TEXT("Mulched Biomass (Timber Logs)"), TEXT("Recipe_Biomass_Wood") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Biomass_Mycelia.Recipe_Biomass_Mycelia_C"),
		  TEXT("Mulched Biomass (Mycelia)"), TEXT("Recipe_Biomass_Mycelia") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Biomass_AlienProtein.Recipe_Biomass_AlienProtein_C"),
		  TEXT("Mulched Biomass (Beast Protein)"), TEXT("Recipe_Biomass_AlienProtein") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Protein_Hog.Recipe_Protein_Hog_C"),
		  TEXT("Beast Protein (Hog)"), TEXT("Recipe_Protein_Hog") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Protein_Spitter.Recipe_Protein_Spitter_C"),
		  TEXT("Beast Protein (Drake)"), TEXT("Recipe_Protein_Spitter") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Protein_Crab.Recipe_Protein_Crab_C"),
		  TEXT("Beast Protein (Wyvern)"), TEXT("Recipe_Protein_Crab") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Protein_Stinger.Recipe_Protein_Stinger_C"),
		  TEXT("Beast Protein (Stinger)"), TEXT("Recipe_Protein_Stinger") },
		{ TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_MedicinalInhaler.Recipe_MedicinalInhaler_C"),
		  TEXT("Restorative Elixir (Vitamin)"), TEXT("Recipe_MedicinalInhaler") },
		{ TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_TherapeuticInhaler.Recipe_TherapeuticInhaler_C"),
		  TEXT("Restorative Elixir (Therapeutic)"), TEXT("Recipe_TherapeuticInhaler") },
		{ TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_NutritionalInhaler.Recipe_NutritionalInhaler_C"),
		  TEXT("Restorative Elixir (Nutritional)"), TEXT("Recipe_NutritionalInhaler") },
		{ TEXT("/Game/FactoryGame/Recipes/Equipment/Recipe_MedicinalInhalerAlienOrgans.Recipe_MedicinalInhalerAlienOrgans_C"),
		  TEXT("Restorative Elixir (Protein)"), TEXT("Recipe_MedicinalInhalerAlienOrgans") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_PowerCrystalShard_1.Recipe_PowerCrystalShard_1_C"),
		  TEXT("Temporal Fragment (Blue Leech)"), TEXT("Recipe_PowerCrystalShard_1") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_PowerCrystalShard_2.Recipe_PowerCrystalShard_2_C"),
		  TEXT("Temporal Fragment (Yellow Leech)"), TEXT("Recipe_PowerCrystalShard_2") },
		{ TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_PowerCrystalShard_3.Recipe_PowerCrystalShard_3_C"),
		  TEXT("Temporal Fragment (Purple Leech)"), TEXT("Recipe_PowerCrystalShard_3") },
		// Tier 5 Residual, Unbottling & Alchemical Fabric Named Recipes
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_ResidualPlastic.Recipe_ResidualPlastic_C"),
		  TEXT("Residual Alchemical Glass"), TEXT("Recipe_ResidualPlastic") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_ResidualRubber.Recipe_ResidualRubber_C"),
		  TEXT("Residual Elastic Resin"), TEXT("Recipe_ResidualRubber") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_ResidualFuel.Recipe_ResidualFuel_C"),
		  TEXT("Residual Aether Spirits"), TEXT("Recipe_ResidualFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageWater.Recipe_UnpackageWater_C"),
		  TEXT("Unbottle Spring Water"), TEXT("Recipe_UnpackageWater") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageOil.Recipe_UnpackageOil_C"),
		  TEXT("Unbottle Crude Aether"), TEXT("Recipe_UnpackageOil") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageOilResidue.Recipe_UnpackageOilResidue_C"),
		  TEXT("Unbottle Philosophical Mercury"), TEXT("Recipe_UnpackageOilResidue") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageFuel.Recipe_UnpackageFuel_C"),
		  TEXT("Unbottle Aether Spirits"), TEXT("Recipe_UnpackageFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageBioFuel.Recipe_UnpackageBioFuel_C"),
		  TEXT("Unbottle Verdant Spirits"), TEXT("Recipe_UnpackageBioFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_UnpackageTurboFuel.Recipe_UnpackageTurboFuel_C"),
		  TEXT("Unbottle Turbofuel Spirits"), TEXT("Recipe_UnpackageTurboFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PolyesterFabric.Recipe_Alternate_PolyesterFabric_C"),
		  TEXT("Alchemical Fabric"), TEXT("Recipe_Alternate_PolyesterFabric") },
		// Tier 7–8 Unbottling & Special Named Recipes
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageAlumina.Recipe_UnpackageAlumina_C"),
		  TEXT("Unbottle Sky-Silver Slurry"), TEXT("Recipe_UnpackageAlumina") },
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageSulfuricAcid.Recipe_UnpackageSulfuricAcid_C"),
		  TEXT("Unbottle Vitriol Elixir"), TEXT("Recipe_UnpackageSulfuricAcid") },
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageNitrogen.Recipe_UnpackageNitrogen_C"),
		  TEXT("Release Aether Vapor"), TEXT("Recipe_UnpackageNitrogen") },
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageNitricAcid.Recipe_UnpackageNitricAcid_C"),
		  TEXT("Unbottle Starlight Aqua Regia"), TEXT("Recipe_UnpackageNitricAcid") },
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageRocketFuel.Recipe_UnpackageRocketFuel_C"),
		  TEXT("Unbottle Starfire Elixir"), TEXT("Recipe_UnpackageRocketFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/Packager/Recipe_UnpackageIonizedFuel.Recipe_UnpackageIonizedFuel_C"),
		  TEXT("Unbottle Celestial Plasma"), TEXT("Recipe_UnpackageIonizedFuel") },
		{ TEXT("/Game/FactoryGame/Recipes/HadronCollider/Recipe_Plutonium.Recipe_Plutonium_C"),
		  TEXT("Astral Slag Pellet"), TEXT("Recipe_Plutonium") },
		{ TEXT("/Game/FactoryGame/Equipment/Rifle/Ammo/Recipe_CartridgeChaos_Packaged.Recipe_CartridgeChaos_Packaged_C"),
		  TEXT("Runic Volley Shot (Bottled)"), TEXT("Recipe_CartridgeChaos_Packaged") },
		// Tier 9 Ascendant Arcana Named Converter, Ingot & Conjured Temporal Fragment Recipes
		{ TEXT("/Game/FactoryGame/Recipes/QuantumEncoder/Recipe_SyntheticPowerShard.Recipe_SyntheticPowerShard_C"),
		  TEXT("Conjured Temporal Fragment"), TEXT("Recipe_SyntheticPowerShard") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_FicsiteIngot_Iron.Recipe_FicsiteIngot_Iron_C"),
		  TEXT("Astral Ingot (Wrought Iron)"), TEXT("Recipe_FicsiteIngot_Iron") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_FicsiteIngot_AL.Recipe_FicsiteIngot_AL_C"),
		  TEXT("Astral Ingot (Sky-Silver)"), TEXT("Recipe_FicsiteIngot_AL") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/Recipe_FicsiteIngot_CAT.Recipe_FicsiteIngot_CAT_C"),
		  TEXT("Astral Ingot (Sun-Gold)"), TEXT("Recipe_FicsiteIngot_CAT") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Limestone_Sulfur.Recipe_Limestone_Sulfur_C"),
		  TEXT("Rough Fieldstone (Brimstone)"), TEXT("Recipe_Limestone_Sulfur") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Iron_Limestone.Recipe_Iron_Limestone_C"),
		  TEXT("Bog Iron (Fieldstone)"), TEXT("Recipe_Iron_Limestone") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Coal_Iron.Recipe_Coal_Iron_C"),
		  TEXT("Anthracite Coal (Bog Iron)"), TEXT("Recipe_Coal_Iron") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Coal_Limestone.Recipe_Coal_Limestone_C"),
		  TEXT("Anthracite Coal (Fieldstone)"), TEXT("Recipe_Coal_Limestone") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Sulfur_Coal.Recipe_Sulfur_Coal_C"),
		  TEXT("Brimstone Ore (Coal)"), TEXT("Recipe_Sulfur_Coal") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Sulfur_Iron.Recipe_Sulfur_Iron_C"),
		  TEXT("Brimstone Ore (Bog Iron)"), TEXT("Recipe_Sulfur_Iron") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Quartz_Bauxite.Recipe_Quartz_Bauxite_C"),
		  TEXT("Raw Quartz (Sky-Silver)"), TEXT("Recipe_Quartz_Bauxite") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Quartz_Coal.Recipe_Quartz_Coal_C"),
		  TEXT("Raw Quartz (Coal)"), TEXT("Recipe_Quartz_Coal") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Copper_Quartz.Recipe_Copper_Quartz_C"),
		  TEXT("Malachite (Quartz)"), TEXT("Recipe_Copper_Quartz") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Copper_Sulfur.Recipe_Copper_Sulfur_C"),
		  TEXT("Malachite (Brimstone)"), TEXT("Recipe_Copper_Sulfur") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Caterium_Copper.Recipe_Caterium_Copper_C"),
		  TEXT("Sun-Gold Ore (Malachite)"), TEXT("Recipe_Caterium_Copper") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Caterium_Quartz.Recipe_Caterium_Quartz_C"),
		  TEXT("Sun-Gold Ore (Quartz)"), TEXT("Recipe_Caterium_Quartz") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Bauxite_Caterium.Recipe_Bauxite_Caterium_C"),
		  TEXT("Sky-Silver Ore (Sun-Gold)"), TEXT("Recipe_Bauxite_Caterium") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Bauxite_Copper.Recipe_Bauxite_Copper_C"),
		  TEXT("Sky-Silver Ore (Malachite)"), TEXT("Recipe_Bauxite_Copper") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Nitrogen_Bauxite.Recipe_Nitrogen_Bauxite_C"),
		  TEXT("Aether Vapor (Sky-Silver)"), TEXT("Recipe_Nitrogen_Bauxite") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Nitrogen_Caterium.Recipe_Nitrogen_Caterium_C"),
		  TEXT("Aether Vapor (Sun-Gold)"), TEXT("Recipe_Nitrogen_Caterium") },
		{ TEXT("/Game/FactoryGame/Recipes/Converter/ResourceConversion/Recipe_Uranium_Bauxite.Recipe_Uranium_Bauxite_C"),
		  TEXT("Void-Shard Ore (Sky-Silver)"), TEXT("Recipe_Uranium_Bauxite") },
	};
	for (const FMamNamedRecipeSpec& RSpec : kMamNamedRecipes)
	{
		if (TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(RSpec.RecipePath, RSpec.Label))
		{
			if (UFGRecipe* RecipeCDO = Cast<UFGRecipe>(RecipeClass->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(RecipeCDO);
				RecipeCDO->mDisplayName = FText::FromString(RSpec.DisplayName);
				RecipeCDO->mDisplayNameOverride = true;
			}
		}
	}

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
		TEXT("Claim the First Day Solstice Scroll from Panel 1 of the Solstice Advent Calendar on The Keep's front porch wall to begin Frosttide studies and shape Evergreen Boughs in the Guild Shaping Mill."),
		{}, -1.0f, TEXT("Research_XMas_1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_1-1.Research_XMas_1-1_C"),
		TEXT("Peppermint Cudgel"),
		TEXT("Unlocks Sugar-Spun Cane refining in the Guild Shaping Mill and the Peppermint Cudgel craft at the Artisan's Anvil."),
		{}, -1.0f, TEXT("Research_XMas_1-1"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_1-2.Research_XMas_1-2_C"),
		TEXT("Peppermint Garlands"),
		TEXT("Unlocks Frosttide Ribbon weaving in the Guild Shaping Mill and oversized Peppermint Garlands."),
		{}, -1.0f, TEXT("Research_XMas_1-2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_2.Research_XMas_2_C"),
		TEXT("Great Solstice Evergreen: First Adornment"),
		TEXT("Adorns the Great Solstice Evergreen and unlocks Crimson and Cobalt Frosttide Bauble firing inside your Stone Bloomery."),
		{}, -1.0f, TEXT("Research_XMas_2"));
	ApplyMilestone(
		TEXT("/Game/FactoryGame/Schematics/Research/XMas_RS/Research_XMas_2-1.Research_XMas_2-1_C"),
		TEXT("A Frosty Companion"),
		TEXT("Unlocks Conjured Snow refining in the Guild Shaping Mill and Frosttide Snowman sculpting."),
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
		TEXT("Unlocks Packed Snowball pressing in the Guild Shaping Mill for brisk winter skirmishes."),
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

	// Runic Cipher-Slate Research Tree & Tier 0-4 Alternate Recipes (Scholar's Study)
	static const TCHAR* kResearchHardDrive0Path =
		TEXT("/Game/FactoryGame/Schematics/Research/HardDrive_RS/Research_HardDrive_0.Research_HardDrive_0_C");
	if (UClass* HardDriveTreeClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Research/BPD_ResearchTree_HardDrive.BPD_ResearchTree_HardDrive_C"),
		UFGResearchTree::StaticClass(),
		TEXT("BPD_ResearchTree_HardDrive")))
	{
		if (UFGResearchTree* TreeCDO = Cast<UFGResearchTree>(HardDriveTreeClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(TreeCDO);
			TreeCDO->mPreUnlockDisplayName = FText::FromString(TEXT("Runic Cipher-Slates"));
			TreeCDO->mDisplayName = FText::FromString(TEXT("Runic Cipher-Slates"));
			TreeCDO->mPreUnlockDescription = FText::FromString(
				TEXT("Recover a Runic Cipher-Slate from a fallen Arrival Vessel across the realm to decipher forgotten Guild workshop formulas in the Scholar's Study."));
			TreeCDO->mPostUnlockDescription = FText::FromString(
				TEXT("Decipher salvaged Runic Cipher-Slates in the Scholar's Study to uncover alternate forge, shaping mill, masonry, and clockwork formulas."));
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				if (UTexture2D* SlateIconTex = LoadAndKeepAsset<UTexture2D>(
					TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_RunicCipherSlate_512.T_Icon_RunicCipherSlate_512"),
					TEXT("T_Icon_RunicCipherSlate_512_Tree")))
				{
					TreeCDO->mResearchTreeIcon.SetResourceObject(SlateIconTex);
					TreeCDO->mResearchTreeIcon.DrawAs = ESlateBrushDrawType::Image;
					TreeCDO->mResearchTreeIcon.SetImageSize(FVector2f(256.0f, 256.0f));
				}
			}
#endif
		}
	}

	ApplyMilestone(
		kResearchHardDrive0Path,
		TEXT("Runic Cipher-Slates"),
		TEXT("Submit a salvaged Runic Cipher-Slate to the Scholar's Study to unlock a pair of alternate workshop formulas or an Arcane Satchel Expansion."),
		{}, -1.0f, TEXT("Research_HardDrive_0"));

	// Apply alternate recipe ratios before kAlternateOverrides restores their mDisplayNameOverride = true titles.
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelPipe_Molded.Recipe_Alternate_SteelPipe_Molded_C"),
		{ { kDescBrassIngotPath, TEXT("FF_BrassIngot"), FantisFactoryCore::kMoldedBrassTubingBrassInput },
		  { kDescCementPath, TEXT("Desc_Cement"), FantisFactoryCore::kMoldedBrassTubingStoneInput } },
		{ { kDescSteelPipePath, TEXT("Desc_SteelPipe"), FantisFactoryCore::kMoldedBrassTubingOutput } },
		FantisFactoryCore::kMoldedBrassTubingCycleSeconds,
		TEXT("Recipe_Alternate_SteelPipe_Molded"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Coal_1.Recipe_Alternate_Coal_1_C"),
		{ { kDescWoodPath, TEXT("Desc_Wood"), FantisFactoryCore::kAltMasterKilnWoodInput } },
		{ { kDescCoalPath, TEXT("Desc_Coal"), FantisFactoryCore::kAltMasterKilnCoalOutput } },
		FantisFactoryCore::kAltMasterKilnCycleSeconds,
		TEXT("Recipe_Alternate_Coal_1"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Coal_2.Recipe_Alternate_Coal_2_C"),
		{ { kDescBiomassPath, TEXT("Desc_GenericBiomass"), FantisFactoryCore::kAltPeatCoalBiomassInput } },
		{ { kDescCoalPath, TEXT("Desc_Coal"), FantisFactoryCore::kAltPeatCoalOutput } },
		FantisFactoryCore::kAltPeatCoalCycleSeconds,
		TEXT("Recipe_Alternate_Coal_2"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_CircuitBoard_1.Recipe_Alternate_CircuitBoard_1_C"),
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), FantisFactoryCore::kAltQuartzCogitatorCopperSheetInput },
		  { TEXT("/Game/FactoryGame/Resource/Parts/Silica/Desc_Silica.Desc_Silica_C"), TEXT("Desc_Silica"), FantisFactoryCore::kAltQuartzCogitatorSilicaInput } },
		{ { kDescCircuitBoardPath, TEXT("Desc_CircuitBoard"), FantisFactoryCore::kAltQuartzCogitatorOutput } },
		FantisFactoryCore::kAltQuartzCogitatorCycleSeconds,
		TEXT("Recipe_Alternate_CircuitBoard_1"));
	ApplyPartRecipe(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_SteamedCopperSheet.Recipe_Alternate_SteamedCopperSheet_C"),
		{ { kDescCopperIngotPath, TEXT("Desc_CopperIngot"), FantisFactoryCore::kAltSteamedCopperSheetCopperInput },
		  { kDescSteamPath, TEXT("FF_Steam"), FantisFactoryCore::kAltSteamedCopperSheetSteamLiters } },
		{ { kDescCopperSheetPath, TEXT("Desc_CopperSheet"), FantisFactoryCore::kAltSteamedCopperSheetOutput } },
		FantisFactoryCore::kAltSteamedCopperSheetCycleSeconds,
		TEXT("Recipe_Alternate_SteamedCopperSheet"));

	struct FAlternateRecipeOverrideSpec
	{
		const TCHAR* SchematicPath;
		const TCHAR* RecipePath;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
	};
	static const FAlternateRecipeOverrideSpec kAlternateOverrides[] = {
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Upgrades/Schematic_Alternate_InventorySlots1.Schematic_Alternate_InventorySlots1_C"),
		  nullptr,
		  TEXT("Arcane Satchel Expansion"),
		  TEXT("Expands your frontier satchel by six additional carry slots through woven guild pocket-runes."),
		  TEXT("Alternate_InventorySlots1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Upgrades/Schematic_Alternate_InventorySlots2.Schematic_Alternate_InventorySlots2_C"),
		  nullptr,
		  TEXT("Arcane Satchel Expansion"),
		  TEXT("Further expands your frontier satchel by six additional carry slots through master-grade pocket-runes."),
		  TEXT("Alternate_InventorySlots2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Screw.Schematic_Alternate_Screw_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Screw.Recipe_Alternate_Screw_C"),
		  TEXT("Alternate: Cast Iron Rivets"),
		  TEXT("Casts Iron Rivets & Bolts directly from Crude Wrought Iron bars in the Guild Shaping Mill, skipping Iron Fittings."),
		  TEXT("Alternate_Screw") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Wire1.Schematic_Alternate_Wire1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Wire_1.Recipe_Alternate_Wire_1_C"),
		  TEXT("Alternate: Iron-Drawn Wire"),
		  TEXT("Draws conductive wire directly from Crude Wrought Iron bars in the Guild Shaping Mill without requiring Malachite."),
		  TEXT("Alternate_Wire1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_IngotIron.Schematic_Alternate_IngotIron_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_IngotIron.Recipe_Alternate_IngotIron_C"),
		  TEXT("Alternate: Copper-Fluxed Wrought Iron"),
		  TEXT("Smelts Bog Iron with a Malachite flux inside a Brass Foundry to yield substantially more Crude Wrought Iron."),
		  TEXT("Alternate_IngotIron") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_ReinforcedIronPlate1.Schematic_Alternate_ReinforcedIronPlate1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_ReinforcedIronPlate_1.Recipe_Alternate_ReinforcedIronPlate_1_C"),
		  TEXT("Alternate: All-Iron Riveted Strapping"),
		  TEXT("Rapidly fastens Riveted Iron Plates at triple output speed from Wrought Iron Plates and Iron Rivets & Bolts inside a Cobble Gear-Mason."),
		  TEXT("Alternate_ReinforcedIronPlate1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_ReinforcedIronPlate2.Schematic_Alternate_ReinforcedIronPlate2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_ReinforcedIronPlate_2.Recipe_Alternate_ReinforcedIronPlate_2_C"),
		  TEXT("Alternate: Wire-Bound Iron Plating"),
		  TEXT("Laces Wrought Iron Plates with Drawn Copper Wire inside a Cobble Gear-Mason to forge Riveted Iron Plates without Iron Rivets & Bolts."),
		  TEXT("Alternate_ReinforcedIronPlate2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_BoltedFrame.Schematic_Alternate_BoltedFrame_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_BoltedFrame.Recipe_Alternate_BoltedFrame_C"),
		  TEXT("Alternate: Riveted Stone Frame"),
		  TEXT("Assembles Dressed Stone Frames at high speed using Riveted Iron Plates and Iron Rivets & Bolts in a Cobble Gear-Mason."),
		  TEXT("Alternate_BoltedFrame") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CopperRotor.Schematic_Alternate_CopperRotor_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CopperRotor.Recipe_Alternate_CopperRotor_C"),
		  TEXT("Alternate: Copper-Bushed Gear"),
		  TEXT("Forges Iron Gears from Hammered Copper Sheets and Iron Rivets & Bolts at higher output inside a Cobble Gear-Mason."),
		  TEXT("Alternate_CopperRotor") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Coal1.Schematic_Alternate_Coal1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Coal_1.Recipe_Alternate_Coal_1_C"),
		  TEXT("Alternate: Master-Kiln Anthracite (Timber)"),
		  TEXT("Slow-chars Timber Logs inside a Guild Shaping Mill at a steady four-to-one yield of Anthracite Coal."),
		  TEXT("Alternate_Coal1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Coal2.Schematic_Alternate_Coal2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Coal_2.Recipe_Alternate_Coal_2_C"),
		  TEXT("Alternate: Compressed Peat-Coal (Biomass)"),
		  TEXT("Presses and chars Mulched Biomass into Anthracite Coal inside a Guild Shaping Mill."),
		  TEXT("Alternate_Coal2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Wire2.Schematic_Alternate_Wire2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Wire_2.Recipe_Alternate_Wire_2_C"),
		  TEXT("Alternate: Sun-Gold Drawn Wire"),
		  TEXT("Draws abundant conductive wire from a single Sun-Gold Ingot inside the Guild Shaping Mill."),
		  TEXT("Alternate_Wire2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Quickwire.Schematic_Alternate_Quickwire_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Quickwire.Recipe_Alternate_Quickwire_C"),
		  TEXT("Alternate: Alloyed Sun-Gold Wire"),
		  TEXT("Stretches precious Sun-Gold Ingots with Smelted Copper Bars inside a Cobble Gear-Mason to wind far more Sun-Gold Wire."),
		  TEXT("Alternate_Quickwire") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_FusedWire.Schematic_Alternate_FusedWire_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_FusedWire.Recipe_Alternate_FusedWire_C"),
		  TEXT("Alternate: Sun-Gilded Copper Wire"),
		  TEXT("Blends Smelted Copper Bars with a Sun-Gold Ingot in a Cobble Gear-Mason to draw massive coils of Drawn Copper Wire."),
		  TEXT("Alternate_FusedWire") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_IronIngot_Basic.Schematic_Alternate_IronIngot_Basic_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_IronIngot_Basic.Recipe_Alternate_IronIngot_Basic_C"),
		  TEXT("Alternate: Limestone-Fluxed Wrought Iron"),
		  TEXT("Fluxes Bog Iron with Rough Fieldstone inside a Brass Foundry to double Crude Wrought Iron output per ore."),
		  TEXT("Alternate_IronIngot_Basic") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CopperAlloyIngot.Schematic_Alternate_CopperAlloyIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CopperAlloyIngot.Recipe_Alternate_CopperAlloyIngot_C"),
		  TEXT("Alternate: Iron-Fluxed Copper Bar"),
		  TEXT("Alloys Malachite with Bog Iron inside a Brass Foundry to double Smelted Copper Bar yield."),
		  TEXT("Alternate_CopperAlloyIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_IngotSteel1.Schematic_Alternate_IngotSteel1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_IngotSteel_1.Recipe_Alternate_IngotSteel_1_C"),
		  TEXT("Alternate: Refined Crucible Steel"),
		  TEXT("Carburizes pre-smelted Crude Wrought Iron with Anthracite Coal in a Brass Foundry for 50% greater Crucible Steel Ingot yield."),
		  TEXT("Alternate_IngotSteel1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_IngotSteel2.Schematic_Alternate_IngotSteel2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_IngotSteel_2.Recipe_Alternate_IngotSteel_2_C"),
		  TEXT("Alternate: Compacted Crucible Steel"),
		  TEXT("Fires Bog Iron with high-energy Compacted Coal inside a Brass Foundry to conserve fuel per Crucible Steel Ingot."),
		  TEXT("Alternate_IngotSteel2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_SteelRod.Schematic_Alternate_SteelRod_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_SteelRod.Recipe_Alternate_SteelRod_C"),
		  TEXT("Alternate: Steel-Forged Fittings"),
		  TEXT("Turns Crucible Steel Ingots directly into four Iron Fittings apiece inside the Guild Shaping Mill."),
		  TEXT("Alternate_SteelRod") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Screw2.Schematic_Alternate_Screw2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Screw_2.Recipe_Alternate_Screw_2_C"),
		  TEXT("Alternate: Girder-Cut Iron Rivets"),
		  TEXT("Shears a single Steel Girder into fifty-two Iron Rivets & Bolts per cycle inside the Guild Shaping Mill."),
		  TEXT("Alternate_Screw2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_SteelCastedPlate.Schematic_Alternate_SteelCastedPlate_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelCastedPlate.Recipe_Alternate_SteelCastedPlate_C"),
		  TEXT("Alternate: Steel-Cast Iron Plate"),
		  TEXT("Pours blended Crude Wrought Iron and Crucible Steel Ingots in a Brass Foundry to cast Wrought Iron Plates at rapid pace."),
		  TEXT("Alternate_SteelCastedPlate") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_SteelBeam_Molded.Schematic_Alternate_SteelBeam_Molded_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelBeam_Molded.Recipe_Alternate_SteelBeam_Molded_C"),
		  TEXT("Alternate: Stone-Molded Steel Girder"),
		  TEXT("Casts Crucible Steel Ingots in Cut Stone molds inside a Brass Foundry to stretch steel into extra Steel Girders."),
		  TEXT("Alternate_SteelBeam_Molded") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_SteelPipe_Molded.Schematic_Alternate_SteelPipe_Molded_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelPipe_Molded.Recipe_Alternate_SteelPipe_Molded_C"),
		  TEXT("Alternate: Stone-Molded Brass Tubing"),
		  TEXT("Casts Brass Ingots in Cut Stone cores inside a Brass Foundry for higher-yield Brass Tubing."),
		  TEXT("Alternate_SteelPipe_Molded") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_SteelPipe_Iron.Schematic_Alternate_SteelPipe_Iron_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelPipe_Iron.Recipe_Alternate_SteelPipe_Iron_C"),
		  TEXT("Alternate: Wrought-Iron Tubing"),
		  TEXT("Rolls Crude Wrought Iron directly into heavy Brass Tubing inside the Guild Shaping Mill without consuming Anthracite Coal."),
		  TEXT("Alternate_SteelPipe_Iron") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Rotor.Schematic_Alternate_Rotor_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Rotor.Recipe_Alternate_Rotor_C"),
		  TEXT("Alternate: Tubing-Hubbed Gear"),
		  TEXT("Builds Iron Gears from Brass Tubing and Drawn Copper Wire in a Cobble Gear-Mason, matching Mainspring Drum inputs with zero rivets."),
		  TEXT("Alternate_Rotor") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_ModularFrame.Schematic_Alternate_ModularFrame_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_ModularFrame.Recipe_Alternate_ModularFrame_C"),
		  TEXT("Alternate: Tubing-Braced Stone Frame"),
		  TEXT("Reinforces Dressed Stone Frames using Riveted Iron Plates and Brass Tubing inside a Cobble Gear-Mason."),
		  TEXT("Alternate_ModularFrame") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_AutomatedMiner.Schematic_Alternate_AutomatedMiner_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_AutomatedMiner.Recipe_Alternate_AutomatedMiner_C"),
		  TEXT("Alternate: Automated Hand Dredge"),
		  TEXT("Automates Hand Dredge Rig assembly inside a Cobble Gear-Mason using Brass Tubing and Wrought Iron Plates."),
		  TEXT("Alternate_AutomatedMiner") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_ReinforcedSteelPlate.Schematic_Alternate_ReinforcedSteelPlate_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_EncasedIndustrialBeam.Recipe_Alternate_EncasedIndustrialBeam_C"),
		  TEXT("Alternate: Mortared Tubing Beam"),
		  TEXT("Sets Brass Tubing inside Cut Stone mortar inside a Cobble Gear-Mason to cast Mortared Steel Beams using less steel."),
		  TEXT("Alternate_ReinforcedSteelPlate") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Stator.Schematic_Alternate_Stator_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Stator.Recipe_Alternate_Stator_C"),
		  TEXT("Alternate: Sun-Gold Mainspring Drum"),
		  TEXT("Winds Mainspring Drums with Sun-Gold Wire and Brass Tubing inside a Cobble Gear-Mason for faster throughput."),
		  TEXT("Alternate_Stator") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Motor1.Schematic_Alternate_Motor1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Motor_1.Recipe_Alternate_Motor_1_C"),
		  TEXT("Alternate: Crystal-Regulated Escapement"),
		  TEXT("Regulates Iron Gears and Mainspring Drums with a Crystal Oscillator in the Clockwork Grand Assembler to double Clockwork Escapement output."),
		  TEXT("Alternate_Motor1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_CircuitBoard1.Schematic_Alternate_CircuitBoard1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_CircuitBoard_1.Recipe_Alternate_CircuitBoard_1_C"),
		  TEXT("Alternate: Quartz-Faced Cogitator"),
		  TEXT("Etches Clockwork Cogitators from Hammered Copper Sheets and Silica inside a Cobble Gear-Mason, bypassing Sun-Gold Wire and Boiler Plates."),
		  TEXT("Alternate_CircuitBoard1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_HeavyModularFrame.Schematic_Alternate_HeavyModularFrame_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_ModularFrameHeavy.Recipe_Alternate_ModularFrameHeavy_C"),
		  TEXT("Alternate: Mortared Guild Trussing"),
		  TEXT("Assembles Guild Trussing from Dressed Stone Frames, Mortared Steel Beams, Brass Tubing, and Cut Stone in the Clockwork Grand Assembler without Iron Rivets & Bolts."),
		  TEXT("Alternate_HeavyModularFrame") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Concrete.Schematic_Alternate_Concrete_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Concrete.Recipe_Alternate_Concrete_C"),
		  TEXT("Alternate: Silica-Dressed Cut Stone"),
		  TEXT("Binds Rough Fieldstone with Silica inside a Cobble Gear-Mason to dramatically boost Cut Stone masonry yield."),
		  TEXT("Alternate_Concrete") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Silica.Schematic_Alternate_Silica_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Silica.Recipe_Alternate_Silica_C"),
		  TEXT("Alternate: Fieldstone-Extended Silica"),
		  TEXT("Grinds Raw Quartz together with Rough Fieldstone inside a Cobble Gear-Mason to increase Silica yield."),
		  TEXT("Alternate_Silica") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_Quartz_Fused.Schematic_Alternate_Quartz_Fused_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_Quartz_Fused.Recipe_Alternate_Quartz_Fused_C"),
		  TEXT("Alternate: Kiln-Fused Quartz Crystal"),
		  TEXT("Fuses Raw Quartz with Anthracite Coal inside a Brass Foundry for higher Quartz Crystal recovery."),
		  TEXT("Alternate_Quartz_Fused") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Gunpowder1.Schematic_Alternate_Gunpowder1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Gunpowder_1.Recipe_Alternate_Gunpowder_1_C"),
		  TEXT("Alternate: Fine Blasting Powder"),
		  TEXT("Mills Brimstone Ore with Compacted Coal inside a Cobble Gear-Mason for high-yield Blasting Powder."),
		  TEXT("Alternate_Gunpowder1") },
		// Tier 5 Alternate Recipes (29 schematics)
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Plastic1.Schematic_Alternate_Plastic1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Plastic_1.Recipe_Alternate_Plastic_1_C"),
		  TEXT("Alternate: Recycled Alchemical Glass"),
		  TEXT("Circulates Elastic Resin and Distilled Aether Spirits inside a Distillation Alembic to multiply Tempered Alchemical Glass yield."),
		  TEXT("Alternate_Plastic1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_RecycledRubber.Schematic_Alternate_RecycledRubber_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_RecycledRubber.Recipe_Alternate_RecycledRubber_C"),
		  TEXT("Alternate: Recycled Elastic Resin"),
		  TEXT("Re-plasticizes Tempered Alchemical Glass with Distilled Aether Spirits inside a Distillation Alembic to double Elastic Resin output."),
		  TEXT("Alternate_RecycledRubber") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PolymerResin.Schematic_Alternate_PolymerResin_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PolymerResin.Recipe_Alternate_PolymerResin_C"),
		  TEXT("Alternate: Alchemical Amber Resin"),
		  TEXT("Fractions Crude Aether heavily toward solid Alchemical Amber Resin with Philosophical Mercury as a secondary distillate."),
		  TEXT("Alternate_PolymerResin") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_HeavyOilResidue.Schematic_Alternate_HeavyOilResidue_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_HeavyOilResidue.Recipe_Alternate_HeavyOilResidue_C"),
		  TEXT("Alternate: Philosophical Mercury"),
		  TEXT("Maximizes Philosophical Mercury condensation from Crude Aether inside the Distillation Alembic alongside trace Amber Resin."),
		  TEXT("Alternate_HeavyOilResidue") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_DilutedPackagedFuel.Schematic_Alternate_DilutedPackagedFuel_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_DilutedPackagedFuel.Recipe_Alternate_DilutedPackagedFuel_C"),
		  TEXT("Alternate: Diluted Bottled Spirits"),
		  TEXT("Combines Philosophical Mercury and Bottled Spring Water inside a Distillation Alembic for abundant Bottled Aether Spirits."),
		  TEXT("Alternate_DilutedPackagedFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_DilutedFuel.Schematic_Alternate_DilutedFuel_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_DilutedFuel.Recipe_Alternate_DilutedFuel_C"),
		  TEXT("Alternate: Diluted Aether Spirits"),
		  TEXT("Hydrates Philosophical Mercury directly with Pure Spring Water in an advanced pressurized vessel for pure Distilled Aether Spirits."),
		  TEXT("Alternate_DilutedFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_TurboFuel.Schematic_Alternate_TurboFuel_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Turbofuel.Recipe_Alternate_Turbofuel_C"),
		  TEXT("Turbofuel Spirits"),
		  TEXT("Enriches Distilled Aether Spirits with Compacted Coal inside the Distillation Alembic to brew high-energy Turbofuel Spirits."),
		  TEXT("Alternate_TurboFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_TurboHeavyFuel.Schematic_Alternate_TurboHeavyFuel_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_TurboHeavyFuel.Recipe_Alternate_TurboHeavyFuel_C"),
		  TEXT("Alternate: Mercury Turbofuel Spirits"),
		  TEXT("Synthesizes Turbofuel Spirits directly from unrefined Philosophical Mercury and Compacted Coal inside a Distillation Alembic."),
		  TEXT("Alternate_TurboHeavyFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_TurboBlendFuel.Schematic_Alternate_TurboBlendFuel_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_TurboBlendFuel.Recipe_Alternate_TurboBlendFuel_C"),
		  TEXT("Alternate: Blended Turbofuel Spirits"),
		  TEXT("Blends Distilled Aether Spirits, Philosophical Mercury, Brimstone Ore, and Alchemical Cinder cleanly without Compacted Coal."),
		  TEXT("Alternate_TurboBlendFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CokeSteelIngot.Schematic_Alternate_CokeSteelIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CokeSteelIngot.Recipe_Alternate_CokeSteelIngot_C"),
		  TEXT("Alternate: Cinder-Smelted Crucible Steel"),
		  TEXT("Reduces Bog Iron with calcined Alchemical Cinder inside a Brass Foundry for surging Crucible Steel output."),
		  TEXT("Alternate_CokeSteelIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_ElectrodeCircuitBoard.Schematic_Alternate_ElectrodeCircuitBoard_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_ElectrodeCircuitBoard.Recipe_Alternate_ElectrodeCircuitBoard_C"),
		  TEXT("Alternate: Cinder-Etched Cogitator"),
		  TEXT("Etches Clockwork Cogitators inside a Cobble Gear-Mason using Elastic Resin sheets and Alchemical Cinder electrodes."),
		  TEXT("Alternate_ElectrodeCircuitBoard") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PlasticSmartPlating.Schematic_Alternate_PlasticSmartPlating_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PlasticSmartPlating.Recipe_Alternate_PlasticSmartPlating_C"),
		  TEXT("Alternate: Glass-Clad Spire Masonry"),
		  TEXT("Reinforces Riveted Iron Plates and Iron Gears with Tempered Alchemical Glass in the Clockwork Grand Assembler for Spire Masonry."),
		  TEXT("Alternate_PlasticSmartPlating") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_AdheredIronPlate.Schematic_Alternate_AdheredIronPlate_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_AdheredIronPlate.Recipe_Alternate_AdheredIronPlate_C"),
		  TEXT("Alternate: Resin-Bonded Iron Plate"),
		  TEXT("Bonds Wrought Iron Plates seamlessly with warm Elastic Resin in a Cobble Gear-Mason to forge Riveted Iron Plates without bolts."),
		  TEXT("Alternate_AdheredIronPlate") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CoatedIronPlate.Schematic_Alternate_CoatedIronPlate_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CoatedIronPlate.Recipe_Alternate_CoatedIronPlate_C"),
		  TEXT("Alternate: Glazed Wrought Iron Plate"),
		  TEXT("Tempers Crude Wrought Iron and Tempered Alchemical Glass inside a Cobble Gear-Mason for high-rate Wrought Iron Plates."),
		  TEXT("Alternate_CoatedIronPlate") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CoatedIronCanister.Schematic_Alternate_CoatedIronCanister_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CoatedIronCanister.Recipe_Alternate_CoatedIronCanister_C"),
		  TEXT("Alternate: Iron-Clad Alchemical Flask"),
		  TEXT("Forms sealed Empty Alchemical Flasks from Wrought Iron Plates and Copper Sheets without spending Tempered Alchemical Glass."),
		  TEXT("Alternate_CoatedIronCanister") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_SteelCanister.Schematic_Alternate_SteelCanister_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_SteelCanister.Recipe_Alternate_SteelCanister_C"),
		  TEXT("Alternate: Steel-Spun Alchemical Flask"),
		  TEXT("Turns pure Crucible Steel Ingots inside the Guild Shaping Mill into durable Empty Alchemical Flasks."),
		  TEXT("Alternate_SteelCanister") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_CoatedCable.Schematic_Alternate_CoatedCable_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_CoatedCable.Recipe_Alternate_CoatedCable_C"),
		  TEXT("Alternate: Mercury-Coated Braided Wire"),
		  TEXT("Lacquers Drawn Copper Wire inside a Distillation Alembic bath of Philosophical Mercury for swift Braided Wire production."),
		  TEXT("Alternate_CoatedCable") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_RubberConcrete.Schematic_Alternate_RubberConcrete_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_RubberConcrete.Recipe_Alternate_RubberConcrete_C"),
		  TEXT("Alternate: Resin-Bound Cut Stone"),
		  TEXT("Mortars Rough Fieldstone with Elastic Resin inside a Cobble Gear-Mason for dense, fast-cured Cut Stone masonry."),
		  TEXT("Alternate_RubberConcrete") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_CircuitBoard2.Schematic_Alternate_CircuitBoard2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_CircuitBoard_2.Recipe_Alternate_CircuitBoard_2_C"),
		  TEXT("Alternate: Sun-Gold Clockwork Cogitator"),
		  TEXT("Bonds Tempered Alchemical Glass backings to Sun-Gold Wire inside a Cobble Gear-Mason for compact Clockwork Cogitators."),
		  TEXT("Alternate_CircuitBoard2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Computer1.Schematic_Alternate_Computer1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Computer_1.Recipe_Alternate_Computer_1_C"),
		  TEXT("Alternate: Sun-Gold Arcane Matrix"),
		  TEXT("Weaves Clockwork Cogitators, Sun-Gold Wire, and Elastic Resin inside a Clockwork Grand Assembler for high-yield Arcane Computing Matrices."),
		  TEXT("Alternate_Computer1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Computer2.Schematic_Alternate_Computer2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Computer_2.Recipe_Alternate_Computer_2_C"),
		  TEXT("Alternate: Crystal Arcane Matrix"),
		  TEXT("Crafts arcane computing matrices directly inside a Cobble Gear-Mason from Clockwork Cogitators and Crystal Oscillators."),
		  TEXT("Alternate_Computer2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_CrystalOscillator.Schematic_Alternate_CrystalOscillator_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_CrystalOscillator.Recipe_Alternate_CrystalOscillator_C"),
		  TEXT("Alternate: Insulated Crystal Oscillator"),
		  TEXT("Houses tuned Quartz Crystals inside Elastic Resin and Runic Limiters in the Clockwork Grand Assembler for boosted oscillator yields."),
		  TEXT("Alternate_CrystalOscillator") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Cable1.Schematic_Alternate_Cable1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Cable_1.Recipe_Alternate_Cable_1_C"),
		  TEXT("Alternate: Resin-Insulated Braided Wire"),
		  TEXT("Sheathes Drawn Copper Wire in supple Elastic Resin inside a Cobble Gear-Mason to multiply Braided Wire length."),
		  TEXT("Alternate_Cable1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_Cable2.Schematic_Alternate_Cable2_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Cable_2.Recipe_Alternate_Cable_2_C"),
		  TEXT("Alternate: Sun-Gold Braided Wire"),
		  TEXT("Braids Sun-Gold Wire and Elastic Resin in a Cobble Gear-Mason into high-capacity conduit cable."),
		  TEXT("Alternate_Cable2") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_HighSpeedConnector.Schematic_Alternate_HighSpeedConnector_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_HighSpeedConnector.Recipe_Alternate_HighSpeedConnector_C"),
		  TEXT("Alternate: Quartz Swift-Weave Conduit"),
		  TEXT("Embeds Sun-Gold Wire and Silica into a Clockwork Cogitator inside a Clockwork Grand Assembler for rapid Swift-Weave Conduits."),
		  TEXT("Alternate_HighSpeedConnector") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_AILimiter_Plastic.Schematic_Alternate_AILimiter_Plastic_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_AILimiter_Plastic.Recipe_Alternate_AILimiter_Plastic_C"),
		  TEXT("Alternate: Glass-Cased Runic Limiter"),
		  TEXT("Encases Sun-Gold Wire in Tempered Alchemical Glass inside a Cobble Gear-Mason to regulate Runic Limiters without copper sheets."),
		  TEXT("Alternate_AILimiter_Plastic") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_FlexibleFramework.Schematic_Alternate_FlexibleFramework_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_FlexibleFramework.Recipe_Alternate_FlexibleFramework_C"),
		  TEXT("Alternate: Resin-Jointed Spire Truss"),
		  TEXT("Locks Dressed Stone Frames, Steel Girders, and Elastic Resin together in the Clockwork Grand Assembler for resilient Spire Framing Trusses."),
		  TEXT("Alternate_FlexibleFramework") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_HeavyFlexibleFrame.Schematic_Alternate_HeavyFlexibleFrame_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_HeavyFlexibleFrame.Recipe_Alternate_HeavyFlexibleFrame_C"),
		  TEXT("Alternate: Resin-Jointed Guild Trussing"),
		  TEXT("Compresses Dressed Stone Frames, Mortared Steel Beams, Elastic Resin, and Iron Rivets into rapid Guild Trussing."),
		  TEXT("Alternate_HeavyFlexibleFrame") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_HighSpeedWiring.Schematic_Alternate_HighSpeedWiring_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_HighSpeedWiring.Recipe_Alternate_HighSpeedWiring_C"),
		  TEXT("Alternate: Sun-Gold Astral Astrolabe"),
		  TEXT("Strings Mainspring Drums, Drawn Copper Wire, Swift-Weave Conduits, and Braided Wire in the Clockwork Grand Assembler for boosted Astral Astrolabe yields."),
		  TEXT("Alternate_HighSpeedWiring") },
		// Missed <= Tier 6 Refinery & Tempered Foundry Alternates
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_CateriumIngot_Tempered.Schematic_Alternate_CateriumIngot_Tempered_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_CateriumIngot_Tempered.Recipe_Alternate_CateriumIngot_Tempered_C"),
		  TEXT("Alternate: Tempered Sun-Gold Ingot"),
		  TEXT("Alloys Sun-Gold Ore with crisp Alchemical Cinder inside a Brass Foundry to double bullion yield per vein."),
		  TEXT("Alternate_CateriumIngot_Tempered") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_CopperIngot_Tempered.Schematic_Alternate_CopperIngot_Tempered_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_CopperIngot_Tempered.Recipe_Alternate_CopperIngot_Tempered_C"),
		  TEXT("Alternate: Tempered Copper Ingot"),
		  TEXT("Smelts Copper Ore directly with Alchemical Cinder in a Brass Foundry for swift, high-yield Copper Ingot casting."),
		  TEXT("Alternate_CopperIngot_Tempered") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PureCateriumIngot.Schematic_Alternate_PureCateriumIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PureCateriumIngot.Recipe_Alternate_PureCateriumIngot_C"),
		  TEXT("Alternate: Pure Sun-Gold Ingot"),
		  TEXT("Washes crushed Sun-Gold Ore in Pure Spring Water inside a Distillation Alembic for maximum gold recovery."),
		  TEXT("Alternate_PureCateriumIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PureCopperIngot.Schematic_Alternate_PureCopperIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PureCopperIngot.Recipe_Alternate_PureCopperIngot_C"),
		  TEXT("Alternate: Pure Copper Ingot"),
		  TEXT("Leaches raw Copper Ore with Pure Spring Water in a Distillation Alembic to yield abundant pure Copper Ingots."),
		  TEXT("Alternate_PureCopperIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PureIronIngot.Schematic_Alternate_PureIronIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PureIronIngot.Recipe_Alternate_PureIronIngot_C"),
		  TEXT("Alternate: Pure Iron Ingot"),
		  TEXT("Refines Bog Iron Ore through a Pure Spring Water wash inside a Distillation Alembic for nearly doubled iron yields."),
		  TEXT("Alternate_PureIronIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PureQuartzCrystal.Schematic_Alternate_PureQuartzCrystal_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_PureQuartzCrystal.Recipe_Alternate_PureQuartzCrystal_C"),
		  TEXT("Alternate: Pure Quartz Crystal"),
		  TEXT("Hydrothermally recrystallizes Raw Quartz inside Pure Spring Water in a Distillation Alembic for zero-waste crystal harvests."),
		  TEXT("Alternate_PureQuartzCrystal") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_SteamedCopperSheet.Schematic_Alternate_SteamedCopperSheet_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_SteamedCopperSheet.Recipe_Alternate_SteamedCopperSheet_C"),
		  TEXT("Alternate: Steamed Copper Sheet"),
		  TEXT("Anneals drawn Copper Ingots under High-Pressure Steam inside a Distillation Alembic for brisk, zero-waste Copper Sheets."),
		  TEXT("Alternate_SteamedCopperSheet") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_WetConcrete.Schematic_Alternate_WetConcrete_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_WetConcrete.Recipe_Alternate_WetConcrete_C"),
		  TEXT("Alternate: Wet-Slaked Cut Stone"),
		  TEXT("Slakes Rough Fieldstone in abundant Pure Spring Water inside a Distillation Alembic for rapid mortar and stone casting."),
		  TEXT("Alternate_WetConcrete") },
		// Tier 7 & Tier 8 Alternate Recipes (30 schematics)
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_ElectroAluminumScrap.Schematic_Alternate_ElectroAluminumScrap_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_ElectroAluminumScrap.Recipe_Alternate_ElectroAluminumScrap_C"),
		  TEXT("Alternate: Ley-Charged Sky-Silver Shards"),
		  TEXT("Precipitates Sky-Silver Shards cleanly from Sky-Silver Slurry and Alchemical Cinder inside a Distillation Alembic with zero anthracite."),
		  TEXT("Alternate_ElectroAluminumScrap") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_PureAluminumIngot.Schematic_Alternate_PureAluminumIngot_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_PureAluminumIngot.Recipe_PureAluminumIngot_C"),
		  TEXT("Alternate: Pure Sky-Silver Ingot"),
		  TEXT("Casts Sky-Silver Ingots directly from Sky-Silver Shards inside a Stone Bloomery without Silica flux."),
		  TEXT("Alternate_PureAluminumIngot") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_InstantScrap.Schematic_Alternate_InstantScrap_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_InstantScrap.Recipe_Alternate_InstantScrap_C"),
		  TEXT("Alternate: Instant Vitriol Shards"),
		  TEXT("Digests raw Sky-Silver Ore directly with Vitriol Elixir and Coal in a Pressurized Alchemical Calcinator, skipping Slurry entirely."),
		  TEXT("Alternate_InstantScrap") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_SloppyAlumina.Schematic_Alternate_SloppyAlumina_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_SloppyAlumina.Recipe_Alternate_SloppyAlumina_C"),
		  TEXT("Alternate: Heavy Sky-Silver Slurry"),
		  TEXT("Digests rich Sky-Silver Ore with Pure Spring Water in a Distillation Alembic for higher Slurry flow and zero Silica byproduct."),
		  TEXT("Alternate_SloppyAlumina") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_AlcladCasing.Schematic_Alternate_AlcladCasing_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_AlcladCasing.Recipe_Alternate_AlcladCasing_C"),
		  TEXT("Alternate: Copper-Clad Sky-Silver Casing"),
		  TEXT("Reinforces Runed Sky-Silver Casings with Copper Ingots in a Clockwork Assemblage for doubled output."),
		  TEXT("Alternate_AlcladCasing") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_AluminumRod.Schematic_Alternate_AluminumRod_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_AluminumRod.Recipe_Alternate_AluminumRod_C"),
		  TEXT("Alternate: Sky-Silver Iron Rods"),
		  TEXT("Draws lightweight Sky-Silver Ingots through a Guild Shaping Mill die to flood workshops with Wrought Iron Rods."),
		  TEXT("Alternate_AluminumRod") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9/Schematic_Alternate_SteelBeam_Aluminum.Schematic_Alternate_SteelBeam_Aluminum_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9/Recipe_Alternate_SteelBeam_Aluminum.Recipe_Alternate_SteelBeam_Aluminum_C"),
		  TEXT("Alternate: Sky-Silver Trussed Beams"),
		  TEXT("Alloys Sky-Silver Ingots with Crucible Steel inside a Guild Shaping Mill for brisk Forged Steel Beam output."),
		  TEXT("Alternate_SteelBeam_Aluminum") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_CateriumIngot_Leached.Schematic_Alternate_CateriumIngot_Leached_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_CateriumIngot_Leached.Recipe_Alternate_CateriumIngot_Leached_C"),
		  TEXT("Alternate: Vitriol-Leached Sun-Gold"),
		  TEXT("Purifies Sun-Gold Ore in caustic Vitriol Elixir inside a Distillation Alembic for peak Sun-Gold yield."),
		  TEXT("Alternate_CateriumIngot_Leached") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_CopperIngot_Leached.Schematic_Alternate_CopperIngot_Leached_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_CopperIngot_Leached.Recipe_Alternate_CopperIngot_Leached_C"),
		  TEXT("Alternate: Vitriol-Leached Copper"),
		  TEXT("Extracts abundant Copper Ingots from Copper Ore using Vitriol Elixir inside a Distillation Alembic."),
		  TEXT("Alternate_CopperIngot_Leached") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_IronIngot_Leached.Schematic_Alternate_IronIngot_Leached_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_IronIngot_Leached.Recipe_Alternate_IronIngot_Leached_C"),
		  TEXT("Alternate: Vitriol-Leached Bog Iron"),
		  TEXT("Dissolves Bog Iron Ore in Vitriol Elixir inside a Distillation Alembic to yield maximal Wrought Iron Ingots."),
		  TEXT("Alternate_IronIngot_Leached") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_Quartz_Purified.Schematic_Alternate_Quartz_Purified_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_Quartz_Purified.Recipe_Alternate_Quartz_Purified_C"),
		  TEXT("Alternate: Starlight Purified Quartz"),
		  TEXT("Washes Raw Quartz with Starlight Aqua Regia in a Distillation Alembic for elevated Quartz Crystal yield alongside Quartz Solution byproduct."),
		  TEXT("Alternate_Quartz_Purified") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update9_Ingots/Schematic_Alternate_Silica_Distilled.Schematic_Alternate_Silica_Distilled_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update9_Ingots/Recipe_Alternate_Silica_Distilled.Recipe_Alternate_Silica_Distilled_C"),
		  TEXT("Alternate: Steam-Distilled Silica"),
		  TEXT("Distills Silica directly from Quartz Solution and Rough Fieldstone inside a Pressurized Alchemical Calcinator."),
		  TEXT("Alternate_Silica_Distilled") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_ClassicBattery.Schematic_Alternate_ClassicBattery_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_ClassicBattery.Recipe_Alternate_ClassicBattery_C"),
		  TEXT("Alternate: Dry-Cell Ley Capacitor"),
		  TEXT("Builds Aether Ley-Cells from Tempered Glass, Sun-Gold Wire, Gilded Plates, and Drawn Wire in the Clockwork Grand Assembler without Vitriol Elixir."),
		  TEXT("Alternate_ClassicBattery") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_RadioControlSystem.Schematic_Alternate_RadioControlSystem_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_RadioControlSystem.Recipe_Alternate_RadioControlSystem_C"),
		  TEXT("Alternate: Crystal-Matrix Resonator"),
		  TEXT("Assembles Astral Resonators from Crystal Oscillators, Clockwork Cogitators, and Runed Casings inside the Clockwork Grand Assembler."),
		  TEXT("Alternate_RadioControlSystem") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_RadioControlUnit1.Schematic_Alternate_RadioControlUnit1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_RadioControlUnit_1.Recipe_Alternate_RadioControlUnit_1_C"),
		  TEXT("Alternate: Grimoire-Coupled Resonator"),
		  TEXT("Links Arcane Computing Matrices, Astral Enchanters, and Copper Heat-Vanes inside the Clockwork Grand Assembler for boosted Resonator yields."),
		  TEXT("Alternate_RadioControlUnit1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_OCSupercomputer.Schematic_Alternate_OCSupercomputer_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_OCSupercomputer.Recipe_Alternate_OCSupercomputer_C"),
		  TEXT("Alternate: Overclocked Archmage Grimoire"),
		  TEXT("Binds Archmage Grimoires directly from Astral Resonators and Copper Heat-Vanes inside a Cobble Gear-Mason with zero cogitators."),
		  TEXT("Alternate_OCSupercomputer") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_SuperStateComputer.Schematic_Alternate_SuperStateComputer_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_SuperStateComputer.Recipe_Alternate_SuperStateComputer_C"),
		  TEXT("Alternate: Sovereign Ley-Bound Grimoire"),
		  TEXT("Fuses Aether Ley-Cells, Arcane Computing Matrices, Electromagnetic Control Rods, and Wire into peak Archmage Grimoires."),
		  TEXT("Alternate_SuperStateComputer") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_ElectromagneticControlRod1.Schematic_Alternate_ElectromagneticControlRod1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_ElectromagneticControlRod_1.Recipe_Alternate_ElectromagneticControlRod_1_C"),
		  TEXT("Alternate: Harmonic Enchanter Control Rod"),
		  TEXT("Pairs Mainspring Drums directly with Astral Enchanters inside the Clockwork Assemblage for denser Aetheric Control Rod yield."),
		  TEXT("Alternate_ElectromagneticControlRod1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_HeatSink1.Schematic_Alternate_HeatSink1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_HeatSink_1.Recipe_Alternate_HeatSink_1_C"),
		  TEXT("Alternate: Braided Copper Heat-Vane"),
		  TEXT("Winds Gilded Sky-Silver Plates with Elastic Resin in a Clockwork Assemblage so zero copper sheets are spent."),
		  TEXT("Alternate_HeatSink1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_CoolingDevice.Schematic_Alternate_CoolingDevice_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_CoolingDevice.Recipe_Alternate_CoolingDevice_C"),
		  TEXT("Alternate: Sun-Gold Frost Condenser"),
		  TEXT("Assembles Frost-Rune Condensers in a Pressurized Calcinator with Clockwork Escapements, Elastic Resin, and Aether Vapor."),
		  TEXT("Alternate_CoolingDevice") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_HeatFusedFrame.Schematic_Alternate_HeatFusedFrame_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_HeatFusedFrame.Recipe_Alternate_HeatFusedFrame_C"),
		  TEXT("Alternate: Vapor-Annealed Lattice Frame"),
		  TEXT("Forges Sky-Silver Lattice Frames at accelerated rate inside a Pressurized Alchemical Calcinator using Starlight Aqua Regia and Distilled Aether Spirits instead of Aether Vapor."),
		  TEXT("Alternate_HeatFusedFrame") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_ElectricMotor.Schematic_Alternate_ElectricMotor_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_ElectricMotor.Recipe_Alternate_ElectricMotor_C"),
		  TEXT("Alternate: Electromagnetic Clockwork Escapement"),
		  TEXT("Fuses Iron Gears and Aetheric Control Rods in a Clockwork Assemblage to output double Clockwork Escapements."),
		  TEXT("Alternate_ElectricMotor") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_TurboMotor1.Schematic_Alternate_TurboMotor1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_TurboMotor_1.Recipe_Alternate_TurboMotor_1_C"),
		  TEXT("Alternate: Mainspring Vortex Turbine"),
		  TEXT("Combines Clockwork Escapements, Elastic Resin, Runed Casings, and Mainspring Drums inside a Grand Assembler."),
		  TEXT("Alternate_TurboMotor1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_TurboPressureMotor.Schematic_Alternate_TurboPressureMotor_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_TurboPressureMotor.Recipe_Alternate_TurboPressureMotor_C"),
		  TEXT("Alternate: Pressurized Aether-Vortex Turbine"),
		  TEXT("Assembles Aether-Vortex Turbines from Clockwork Escapements, Mainspring Drums, Arcane Containment Cubes, and Pressurized Aether Vessels inside a Clockwork Grand Assembler."),
		  TEXT("Alternate_TurboPressureMotor") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_UraniumCell1.Schematic_Alternate_UraniumCell1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_UraniumCell_1.Recipe_Alternate_UraniumCell_1_C"),
		  TEXT("Alternate: Infused Runed Void-Cell"),
		  TEXT("Stabilizes Void-Shard Ore in Silica and Brimstone Ore inside the Clockwork Grand Assembler without Vitriol Elixir."),
		  TEXT("Alternate_UraniumCell1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_NuclearFuelRod1.Schematic_Alternate_NuclearFuelRod1_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_NuclearFuelRod_1.Recipe_Alternate_NuclearFuelRod_1_C"),
		  TEXT("Alternate: Crystal-Warded Mana Rod"),
		  TEXT("Encases Runed Void-Cells with Aetheric Control Rods, Crystal Oscillators, and Iron Gears inside a Clockwork Grand Assembler for superior Mana Rod efficiency."),
		  TEXT("Alternate_NuclearFuelRod1") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_FertileUranium.Schematic_Alternate_FertileUranium_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_FertileUranium.Recipe_Alternate_FertileUranium_C"),
		  TEXT("Alternate: Fertile Void-Shard Transmutation"),
		  TEXT("Reacts Void-Shard Ore, Spent Void-Ash, Starlight Aqua Regia, and Vitriol Elixir cleanly in a Calcinator for surging Purified Void-Dust."),
		  TEXT("Alternate_FertileUranium") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_InstantPlutoniumCell.Schematic_Alternate_InstantPlutoniumCell_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_InstantPlutoniumCell.Recipe_Alternate_InstantPlutoniumCell_C"),
		  TEXT("Alternate: Instant Astral Void Cell"),
		  TEXT("Collapses Purified Void-Dust and Runed Casings inside a Runic Resonance Monolith to yield Cased Astral Cells in one stroke."),
		  TEXT("Alternate_InstantPlutoniumCell") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_PlutoniumFuelUnit.Schematic_Alternate_PlutoniumFuelUnit_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_PlutoniumFuelUnit.Recipe_Alternate_PlutoniumFuelUnit_C"),
		  TEXT("Alternate: Arcane Containment Mana Rod"),
		  TEXT("Pairs Cased Astral Cells cleanly with Arcane Containment Cubes inside a Clockwork Assemblage for doubled Astral Mana Rods."),
		  TEXT("Alternate_PlutoniumFuelUnit") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_RocketFuel_Nitro.Schematic_Alternate_RocketFuel_Nitro_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_RocketFuel_Nitro.Recipe_Alternate_RocketFuel_Nitro_C"),
		  TEXT("Alternate: Nitro Starfire Elixir"),
		  TEXT("Brews pure Starfire Elixir directly from Aether Vapor, Aether Spirits, Anthracite Coal, and Brimstone inside a Calcinator."),
		  TEXT("Alternate_RocketFuel_Nitro") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_IonizedFuel_Dark.Schematic_Alternate_IonizedFuel_Dark_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_IonizedFuel_Dark.Recipe_Alternate_IonizedFuel_Dark_C"),
		  TEXT("Alternate: Void-Infused Celestial Plasma"),
		  TEXT("Charges Bottled Starfire Elixir with Crystallized Void Spheres on a Celestial Transmutation Altar to distill Celestial Plasma with Compacted Coal byproduct."),
		  TEXT("Alternate_IonizedFuel_Dark") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_Diamond_Turbo.Schematic_Alternate_Diamond_Turbo_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_Diamond_Turbo.Recipe_Alternate_Diamond_Turbo_C"),
		  TEXT("Alternate: Turbofuel Arcane Diamonds"),
		  TEXT("Condenses Anthracite Coal bathed in Bottled Turbofuel Spirits inside a Runic Resonance Monolith into three Arcane Diamonds at 60/min."),
		  TEXT("Alternate_Diamond_Turbo") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_Diamond_Pink.Schematic_Alternate_Diamond_Pink_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_Diamond_Pink.Recipe_Alternate_Diamond_Pink_C"),
		  TEXT("Alternate: Rose-Quartz Arcane Diamonds"),
		  TEXT("Fuses Anthracite Coal with faceted Quartz Crystals on a Celestial Transmutation Altar into radiant Arcane Diamonds without petroleum."),
		  TEXT("Alternate_Diamond_Pink") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_Diamond_Petroleum.Schematic_Alternate_Diamond_Petroleum_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_Diamond_Petroleum.Recipe_Alternate_Diamond_Petroleum_C"),
		  TEXT("Alternate: Cinder Arcane Diamonds"),
		  TEXT("Crushes pure Alchemical Cinder inside a Runic Resonance Monolith to crystallize Arcane Diamonds without coal or quartz."),
		  TEXT("Alternate_Diamond_Petroleum") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_Diamond_OilBased.Schematic_Alternate_Diamond_OilBased_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_Diamond_OilBased.Recipe_Alternate_Diamond_OilBased_C"),
		  TEXT("Alternate: Crude Aether Diamonds"),
		  TEXT("Compresses dense Crude Aether directly inside a Runic Resonance Monolith to precipitate twin Arcane Diamonds at 40/min."),
		  TEXT("Alternate_Diamond_OilBased") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_Diamond_Cloudy.Schematic_Alternate_Diamond_Cloudy_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_Diamond_Cloudy.Recipe_Alternate_Diamond_Cloudy_C"),
		  TEXT("Alternate: Fieldstone Arcane Diamonds"),
		  TEXT("Vitrifies Rough Fieldstone and Anthracite Coal together inside a Runic Resonance Monolith for rapid Arcane Diamond crystal growth."),
		  TEXT("Alternate_Diamond_Cloudy") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_DarkMatter_Trap.Schematic_Alternate_DarkMatter_Trap_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_DarkMatter_Trap.Recipe_Alternate_DarkMatter_Trap_C"),
		  TEXT("Alternate: Chrono-Bound Void Sphere"),
		  TEXT("Locks Void Essence around a stabilized Chrono-Shard inside a Runic Resonance Monolith to double Crystallized Void Sphere output."),
		  TEXT("Alternate_DarkMatter_Trap") },
		{ TEXT("/Game/FactoryGame/Schematics/Alternate/Alt_Tier9/Schematic_Alternate_DarkMatter_Crystallization.Schematic_Alternate_DarkMatter_Crystallization_C"),
		  TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Alt_Tier9/Recipe_Alternate_DarkMatter_Crystallization.Recipe_Alternate_DarkMatter_Crystallization_C"),
		  TEXT("Alternate: Pure Void Crystallization"),
		  TEXT("Condenses pure Void Essence without Arcane Diamonds inside a Runic Resonance Monolith for dedicated singularity containment."),
		  TEXT("Alternate_DarkMatter_Crystallization") },
	};

	int32 PatchedAltSchematics = 0;
	int32 PatchedAltRecipes = 0;
	for (const FAlternateRecipeOverrideSpec& Alt : kAlternateOverrides)
	{
		if (UClass* SchemClass = LoadGenericClass(Alt.SchematicPath, UFGSchematic::StaticClass(), Alt.Label))
		{
			if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(SchemCDO);
				SchemCDO->mDisplayName = FText::FromString(Alt.DisplayName);
				SchemCDO->mDescription = FText::FromString(Alt.Description);
				GPatchedSchematics.Add(SchemCDO);
				++PatchedAltSchematics;
			}
		}
		if (Alt.RecipePath != nullptr)
		{
			if (TSubclassOf<UFGRecipe> RecipeClass = LoadRecipeClass(Alt.RecipePath, Alt.Label))
			{
				if (UFGRecipe* RecipeCDO = Cast<UFGRecipe>(RecipeClass->GetDefaultObject()))
				{
					FFantisFactoryModule::KeepAssetAlive(RecipeCDO);
					RecipeCDO->mDisplayName = FText::FromString(Alt.DisplayName);
					RecipeCDO->mDisplayNameOverride = true;
					++PatchedAltRecipes;
				}
			}
		}
	}

	// Pull Alternate: Quartz-Faced Cogitator (Silicon Circuit Board) down from Tier 5 -> Tier 4
	bool bPromotedQuartzCogitatorToTier4 = false;
	if (UClass* CircuitAltSchemClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_CircuitBoard1.Schematic_Alternate_CircuitBoard1_C"),
		UFGSchematic::StaticClass(),
		TEXT("Schematic_Alternate_CircuitBoard1")))
	{
		if (UFGSchematic* CircuitAltCDO = Cast<UFGSchematic>(CircuitAltSchemClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(CircuitAltCDO);
			CircuitAltCDO->mTechTier = 4;

			UClass* Schem4_1Class = LoadGenericClass(kSchematic4_1Path, UFGSchematic::StaticClass(), TEXT("Schematic_4-1_CogitatorDep"));
			UClass* Quartz1_2Class = LoadGenericClass(
				TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_2.Research_Quartz_1_2_C"),
				UFGSchematic::StaticClass(),
				TEXT("Research_Quartz_1_2_CogitatorDep"));

			for (const TObjectPtr<UFGAvailabilityDependency>& DepObj : CircuitAltCDO->mSchematicDependencies)
			{
				if (UFGSchematicPurchasedDependency* PurchasedDep = Cast<UFGSchematicPurchasedDependency>(DepObj.Get()))
				{
					FFantisFactoryModule::KeepAssetAlive(PurchasedDep);
					PurchasedDep->mSchematics.Reset();
					if (Schem4_1Class)
					{
						PurchasedDep->mSchematics.Add(TSubclassOf<UFGSchematic>(Schem4_1Class));
					}
					if (Quartz1_2Class)
					{
						PurchasedDep->mSchematics.Add(TSubclassOf<UFGSchematic>(Quartz1_2Class));
					}
					PurchasedDep->mRequireAllSchematicsToBePurchased = true;
					bPromotedQuartzCogitatorToTier4 = true;
				}
			}
		}
	}

	// Align Alternate: Steamed Copper Sheet dependencies with Distillation Alembic (Tier 5 Schematic_5-1 + Tier 3 Schematic_3-1)
	if (UClass* SteamedCopperSchemClass = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_SteamedCopperSheet.Schematic_Alternate_SteamedCopperSheet_C"),
		UFGSchematic::StaticClass(),
		TEXT("Schematic_Alternate_SteamedCopperSheet_DepFix")))
	{
		if (UFGSchematic* SteamedCopperCDO = Cast<UFGSchematic>(SteamedCopperSchemClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(SteamedCopperCDO);
			SteamedCopperCDO->mTechTier = 5;

			UClass* Schem5_1Class = LoadGenericClass(kSchematic5_1Path, UFGSchematic::StaticClass(), TEXT("Schematic_5-1_SteamedCopperDep"));
			UClass* Schem3_1Class = LoadGenericClass(kSchematic3_1Path, UFGSchematic::StaticClass(), TEXT("Schematic_3-1_SteamedCopperDep"));

			UFGSchematicPurchasedDependency* PurchasedDep = nullptr;
			for (const TObjectPtr<UFGAvailabilityDependency>& DepObj : SteamedCopperCDO->mSchematicDependencies)
			{
				if (UFGSchematicPurchasedDependency* ExistingDep = Cast<UFGSchematicPurchasedDependency>(DepObj.Get()))
				{
					PurchasedDep = ExistingDep;
					break;
				}
			}
			if (!IsValid(PurchasedDep))
			{
				UClass* DepBPClass = LoadGenericClass(
					TEXT("/Game/FactoryGame/AvailabilityDependencies/BP_SchematicPurchasedDependency.BP_SchematicPurchasedDependency_C"),
					UFGSchematicPurchasedDependency::StaticClass(),
					TEXT("BP_SchematicPurchasedDependency_SteamedCopper"));
				UClass* DepSpawnClass = IsValid(DepBPClass) ? DepBPClass : UFGSchematicPurchasedDependency::StaticClass();
				PurchasedDep = NewObject<UFGSchematicPurchasedDependency>(SteamedCopperCDO, DepSpawnClass);
				if (IsValid(PurchasedDep))
				{
					SteamedCopperCDO->mSchematicDependencies.Reset();
					SteamedCopperCDO->mSchematicDependencies.Add(PurchasedDep);
				}
			}
			if (IsValid(PurchasedDep))
			{
				FFantisFactoryModule::KeepAssetAlive(PurchasedDep);
				PurchasedDep->mSchematics.Reset();
				if (Schem5_1Class)
				{
					PurchasedDep->mSchematics.Add(TSubclassOf<UFGSchematic>(Schem5_1Class));
				}
				if (Schem3_1Class)
				{
					PurchasedDep->mSchematics.Add(TSubclassOf<UFGSchematic>(Schem3_1Class));
				}
				PurchasedDep->mRequireAllSchematicsToBePurchased = true;
			}
		}
	}
	// Configure all 7 new Steam Crafting Hard Drive Alternate Schematics
	{
		UClass* DepBPClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/AvailabilityDependencies/BP_SchematicPurchasedDependency.BP_SchematicPurchasedDependency_C"),
			UFGSchematicPurchasedDependency::StaticClass(),
			TEXT("BP_SchematicPurchasedDependency_SteamAlts"));
		static const TCHAR* kResearchQuartz1_1Path =
			TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_1.Research_Quartz_1_1_C");

		struct FCustomSteamAltSpec
		{
			UFGSchematic* SchemCDO;
			TSubclassOf<UFGRecipe> RecipeClass;
			const TCHAR* Dep0;
			const TCHAR* Dep1;
			const TCHAR* Dep2;
			const TCHAR* BigIcon;
			const TCHAR* SmallIcon;
			const TCHAR* Label;
		};
		const FCustomSteamAltSpec kCustomSteamAlts[] = {
			{ GetMutableDefault<USchematic_FF_Alternate_SteamVulcanizedRubber>(),
			  URecipe_FF_Alt_SteamVulcanizedRubber::StaticClass(),
			  kSchematic5_1Path, kSchematic3_1Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ElasticResin_512.T_Icon_ElasticResin_512"),
			  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ElasticResin_256.T_Icon_ElasticResin_256"),
			  TEXT("AltSteamRubber") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamSteelGirders>(),
			  URecipe_FF_Alt_SteamSteelGirders::StaticClass(),
			  kSchematic5_1Path, kSchematic3_1Path, kSchematic3_4Path,
			  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteelGirder_512.T_Icon_SteelGirder_512"),
			  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteelGirder_256.T_Icon_SteelGirder_256"),
			  TEXT("AltSteamSteelGirders") },
			{ GetMutableDefault<USchematic_FF_Alternate_SuperSteamSteel>(),
			  URecipe_FF_Alt_SuperSteamSteel::StaticClass(),
			  kSchematic6_5Path, kSchematic5_1Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CrucibleSteelIngot_512.T_Icon_CrucibleSteelIngot_512"),
			  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CrucibleSteelIngot_256.T_Icon_CrucibleSteelIngot_256"),
			  TEXT("AltSuperSteamSteel") },
			{ GetMutableDefault<USchematic_FF_Alternate_HydrothermalQuartz>(),
			  URecipe_FF_Alt_HydrothermalQuartz::StaticClass(),
			  kSchematic6_5Path, kSchematic5_1Path, kResearchQuartz1_1Path,
			  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_512.T_Icon_QuartzCrystal_512"),
			  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_256.T_Icon_QuartzCrystal_256"),
			  TEXT("AltHydrothermalQuartz") },
			{ GetMutableDefault<USchematic_FF_Alternate_AutoclavedSlurry>(),
			  URecipe_FF_Alt_AutoclavedSlurry::StaticClass(),
			  kSchematic7_1Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverSlurry_512.T_Icon_SkySilverSlurry_512"),
			  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_SkySilverSlurry_256.T_Icon_SkySilverSlurry_256"),
			  TEXT("AltAutoclavedSlurry") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamCrackedSpirits>(),
			  URecipe_FF_Alt_SteamCrackedSpirits::StaticClass(),
			  kSchematic7_5Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistilledAetherSpirits_512.T_Icon_DistilledAetherSpirits_512"),
			  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistilledAetherSpirits_256.T_Icon_DistilledAetherSpirits_256"),
			  TEXT("AltSteamCrackedSpirits") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamAquaRegia>(),
			  URecipe_FF_Alt_SteamAquaRegia::StaticClass(),
			  kSchematic8_5Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarlightAquaRegia_512.T_Icon_StarlightAquaRegia_512"),
			  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarlightAquaRegia_256.T_Icon_StarlightAquaRegia_256"),
			  TEXT("AltSteamAquaRegia") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamAstralLattice>(),
			  URecipe_FF_Alt_SteamAstralLattice::StaticClass(),
			  kSchematic9_1Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralSigilLattice_512.T_Icon_AstralSigilLattice_512"),
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralSigilLattice_256.T_Icon_AstralSigilLattice_256"),
			  TEXT("AltSteamAstralLattice") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamChronoShard>(),
			  URecipe_FF_Alt_SteamChronoShard::StaticClass(),
			  kSchematic9_1Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoShard_512.T_Icon_ChronoShard_512"),
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ChronoShard_256.T_Icon_ChronoShard_256"),
			  TEXT("AltSteamChronoShard") },
			{ GetMutableDefault<USchematic_FF_Alternate_SteamSingularityVessel>(),
			  URecipe_FF_Alt_SteamSingularityVessel::StaticClass(),
			  kSchematic9_2Path, kSchematic6_5Path, nullptr,
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SingularityVessel_512.T_Icon_SingularityVessel_512"),
			  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SingularityVessel_256.T_Icon_SingularityVessel_256"),
			  TEXT("AltSteamSingularityVessel") },
		};

		for (const FCustomSteamAltSpec& Spec : kCustomSteamAlts)
		{
			if (!IsValid(Spec.SchemCDO))
			{
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(Spec.SchemCDO);
			SetSingleRecipeUnlock(Spec.SchemCDO, UnlockRecipeBPClass, Spec.RecipeClass);

			UFGSchematicPurchasedDependency* DepObj = nullptr;
			if (Spec.SchemCDO->mSchematicDependencies.Num() == 1
				&& IsValid(Spec.SchemCDO->mSchematicDependencies[0])
				&& (!IsValid(DepBPClass) || Spec.SchemCDO->mSchematicDependencies[0]->IsA(DepBPClass)))
			{
				DepObj = Cast<UFGSchematicPurchasedDependency>(Spec.SchemCDO->mSchematicDependencies[0]);
			}
			else
			{
				UClass* DepClass = IsValid(DepBPClass) ? DepBPClass : UFGSchematicPurchasedDependency::StaticClass();
				DepObj = NewObject<UFGSchematicPurchasedDependency>(Spec.SchemCDO, DepClass);
			}
			if (IsValid(DepObj))
			{
				FFantisFactoryModule::KeepAssetAlive(DepObj);
				DepObj->mSchematics.Reset();
				for (const TCHAR* DepPath : { Spec.Dep0, Spec.Dep1, Spec.Dep2 })
				{
					if (DepPath != nullptr)
					{
						if (UClass* ReqSchemClass = LoadGenericClass(DepPath, UFGSchematic::StaticClass(), Spec.Label))
						{
							DepObj->mSchematics.Add(TSubclassOf<UFGSchematic>(ReqSchemClass));
						}
					}
				}
				DepObj->mRequireAllSchematicsToBePurchased = true;
				Spec.SchemCDO->mSchematicDependencies.Reset();
				Spec.SchemCDO->mSchematicDependencies.Add(DepObj);
			}
#if WITH_EDITORONLY_DATA
			Spec.SchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
			ApplySchematicIcons(Spec.SchemCDO, Spec.BigIcon, Spec.SmallIcon, FVector2f(256.0f, 256.0f), Spec.Label);
#endif
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Overhauled Runic Cipher-Slate tree and Tier 0-4 Alternates (Schematics=%d, Recipes=%d, QuartzCogitatorTier4=%s)."),
		PatchedAltSchematics,
		PatchedAltRecipes,
		bPromotedQuartzCogitatorToTier4 ? TEXT("true") : TEXT("false"));

	struct FMilestoneIconSpec
	{
		const TCHAR* Path;
		const TCHAR* BigIcon;
		const TCHAR* SmallIcon;
		const TCHAR* Label;
	};
	static const FMilestoneIconSpec kMilestoneIcons[] = {
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1.Schematic_Tutorial1_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
		  TEXT("Icon_Tutorial1") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial1_5.Schematic_Tutorial1_5_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256"),
		  TEXT("Icon_Tutorial1_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial2.Schematic_Tutorial2_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSawmill_512.T_Icon_TimberSawmill_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSawmill_256.T_Icon_TimberSawmill_256"),
		  TEXT("Icon_Tutorial2") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial3.Schematic_Tutorial3_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_256.T_Icon_WoodRollerBelt_Mk1_256"),
		  TEXT("Icon_Tutorial3") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial4.Schematic_Tutorial4_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberAuger_Mk1_512.T_Icon_TimberAuger_Mk1_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberAuger_Mk1_256.T_Icon_TimberAuger_Mk1_256"),
		  TEXT("Icon_Tutorial4") },
		{ TEXT("/Game/FactoryGame/Schematics/Tutorial/Schematic_Tutorial5.Schematic_Tutorial5_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HearthBurner_512.T_Icon_HearthBurner_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HearthBurner_256.T_Icon_HearthBurner_256"),
		  TEXT("Icon_Tutorial5") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-1.Schematic_1-1_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"),
		  TEXT("Icon_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-2.Schematic_1-2_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSplitter_512.T_Icon_TimberSplitter_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSplitter_256.T_Icon_TimberSplitter_256"),
		  TEXT("Icon_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_1-3.Schematic_1-3_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ScholarsStudy_512.T_Icon_ScholarsStudy_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ScholarsStudy_256.T_Icon_ScholarsStudy_256"),
		  TEXT("Icon_1_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-1.Schematic_2-1_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CobbleGearMason_512.T_Icon_CobbleGearMason_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CobbleGearMason_256.T_Icon_CobbleGearMason_256"),
		  TEXT("Icon_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-3.Schematic_2-3_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CatapultJumpPad_512.T_Icon_CatapultJumpPad_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CatapultJumpPad_256.T_Icon_CatapultJumpPad_256"),
		  TEXT("Icon_2_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_2-5.Schematic_2-5_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildTributeKiln_512.T_Icon_GuildTributeKiln_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildTributeKiln_256.T_Icon_GuildTributeKiln_256"),
		  TEXT("Icon_2_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-2.Schematic_3-2_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_512.T_Icon_IronRollerBelt_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_256.T_Icon_IronRollerBelt_Mk2_256"),
		  TEXT("Icon_3_2") },
		{ kSchematic3_1Path,
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTurbine_512.T_Icon_SteamTurbine_512"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTurbine_256.T_Icon_SteamTurbine_256"),
		  TEXT("Icon_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_3-3.Schematic_3-3_C"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
		  TEXT("Icon_3_3") },
		{ kSchematic3_4Path,
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassFoundry_512.T_Icon_BrassFoundry_512"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassFoundry_256.T_Icon_BrassFoundry_256"),
		  TEXT("Icon_3_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-2.Schematic_4-2_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_RivetedIronPlate_512.T_Icon_RivetedIronPlate_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_RivetedIronPlate_256.T_Icon_RivetedIronPlate_256"),
		  TEXT("Icon_4_2") },
		{ kSchematic4_1Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkGrandAssembler_512.T_Icon_ClockworkGrandAssembler_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkGrandAssembler_256.T_Icon_ClockworkGrandAssembler_256"),
		  TEXT("Icon_4_1") },
		{ kSchematic4_3Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AetherCapacitor_512.T_Icon_AetherCapacitor_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AetherCapacitor_256.T_Icon_AetherCapacitor_256"),
		  TEXT("Icon_4_3") },
		{ kSchematic4_4Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTube_512.T_Icon_PneumaticTube_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTube_256.T_Icon_PneumaticTube_256"),
		  TEXT("Icon_4_4") },
		{ kSchematic4_5Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_512.T_Icon_DraftingPavilion_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_256.T_Icon_DraftingPavilion_256"),
		  TEXT("Icon_4_5") },
		{ kSchematic5_3Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_512.T_Icon_ClockworkTrackBelt_Mk3_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_256.T_Icon_ClockworkTrackBelt_Mk3_256"),
		  TEXT("Icon_5_3") },
		// Tier 5 Milestones
		{ kSchematic5_1Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistillationAlembic_512.T_Icon_DistillationAlembic_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistillationAlembic_256.T_Icon_DistillationAlembic_256"),
		  TEXT("Icon_5_1") },
		{ kSchematic5_1_1Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_512.T_Icon_PhilosophicalMercury_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PhilosophicalMercury_256.T_Icon_PhilosophicalMercury_256"),
		  TEXT("Icon_5_1_1") },
		{ kSchematic5_4Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalBottler_512.T_Icon_AlchemicalBottler_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalBottler_256.T_Icon_AlchemicalBottler_256"),
		  TEXT("Icon_5_4") },
		{ kSchematic5_4_1Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_EmptyAlchemicalFlask_512.T_Icon_EmptyAlchemicalFlask_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_EmptyAlchemicalFlask_256.T_Icon_EmptyAlchemicalFlask_256"),
		  TEXT("Icon_5_4_1") },
		{ kSchematic5_5Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherCombustionEngine_512.T_Icon_AetherCombustionEngine_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherCombustionEngine_256.T_Icon_AetherCombustionEngine_256"),
		  TEXT("Icon_5_5") },
		{ kSchematic5_5_1Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GrandGlassCistern_512.T_Icon_GrandGlassCistern_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GrandGlassCistern_256.T_Icon_GrandGlassCistern_256"),
		  TEXT("Icon_5_5_1") },
		{ kSchematic6_1Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedBelt_Mk4_512.T_Icon_RunedBelt_Mk4_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedBelt_Mk4_256.T_Icon_RunedBelt_Mk4_256"),
		  TEXT("Icon_6_1") },
		{ kSchematic6_2Path,
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherWingHarness_512.T_Icon_AetherWingHarness_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherWingHarness_256.T_Icon_AetherWingHarness_256"),
		  TEXT("Icon_6_2") },
		// Tier 6 Milestones
		{ kSchematic5_2Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneComputingMatrix_512.T_Icon_ArcaneComputingMatrix_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneComputingMatrix_256.T_Icon_ArcaneComputingMatrix_256"),
		  TEXT("Icon_5_2") },
		{ kSchematic6_3Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedLocomotive_512.T_Icon_RunedLocomotive_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedLocomotive_256.T_Icon_RunedLocomotive_256"),
		  TEXT("Icon_6_3") },
		{ kSchematic6_5Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_512.T_Icon_MithrilPipe_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_256.T_Icon_MithrilPipe_Mk2_256"),
		  TEXT("Icon_6_5") },
		{ kSchematic6_6Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_512.T_Icon_GrandDraftingHall_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_256.T_Icon_GrandDraftingHall_Mk2_256"),
		  TEXT("Icon_6_6") },
		{ kSchematic6_7Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePathSemaphore_512.T_Icon_ArcanePathSemaphore_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePathSemaphore_256.T_Icon_ArcanePathSemaphore_256"),
		  TEXT("Icon_6_7") },
		{ kResearchCaterium0Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldOre_512.T_Icon_SunGoldOre_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldOre_256.T_Icon_SunGoldOre_256"),
		  TEXT("Icon_Research_Caterium_0") },
		{ kResearchCaterium1Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldIngot_512.T_Icon_SunGoldIngot_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldIngot_256.T_Icon_SunGoldIngot_256"),
		  TEXT("Icon_Research_Caterium_1") },
		{ kResearchCaterium2Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_512.T_Icon_SunGoldWire_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_256.T_Icon_SunGoldWire_256"),
		  TEXT("Icon_Research_Caterium_2") },
		{ kResearchCaterium6_2Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_512.T_Icon_BrassLightningPylon_Mk3_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_256.T_Icon_BrassLightningPylon_Mk3_256"),
		  TEXT("Icon_Research_Caterium_6_2") },
		{ kResearchSulfur0Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrimstoneOre_512.T_Icon_BrimstoneOre_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrimstoneOre_256.T_Icon_BrimstoneOre_256"),
		  TEXT("Icon_Research_Sulfur_0") },
		{ kResearchSulfur1Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("Icon_Research_Sulfur_1") },
		{ kResearchSulfur2Path,
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_512.T_Icon_BlastingPowder_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BlastingPowder_256.T_Icon_BlastingPowder_256"),
		  TEXT("Icon_Research_Sulfur_2") },
		{ kResearchHardDrive0Path,
		  TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_RunicCipherSlate_512.T_Icon_RunicCipherSlate_512"),
		  TEXT("/FantisFactoryIcons/Tier01/Icons/T_Icon_RunicCipherSlate_256.T_Icon_RunicCipherSlate_256"),
		  TEXT("Icon_Research_HardDrive_0") },

		// Scholar's Study (MAM) Tier 0-4 Research Node Icons (69 remaining non-XMas nodes)
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_2_1.Research_Caterium_2_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BrassPulleyZipline_512.T_Icon_BrassPulleyZipline_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BrassPulleyZipline_256.T_Icon_BrassPulleyZipline_256"),
		  TEXT("Icon_Research_Caterium_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3.Research_Caterium_3_C"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_512.T_Icon_SunGoldWire_512"),
		  TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_SunGoldWire_256.T_Icon_SunGoldWire_256"),
		  TEXT("Icon_Research_Caterium_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3_1.Research_Caterium_3_1_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_512.T_Icon_HubStorageBox_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_256.T_Icon_HubStorageBox_256"),
		  TEXT("Icon_Research_Caterium_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_3_2.Research_Caterium_3_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShockWardBolt_512.T_Icon_ShockWardBolt_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShockWardBolt_256.T_Icon_ShockWardBolt_256"),
		  TEXT("Icon_Research_Caterium_3_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1.Research_Caterium_4_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicLimiter_512.T_Icon_RunicLimiter_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicLimiter_256.T_Icon_RunicLimiter_256"),
		  TEXT("Icon_Research_Caterium_4_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1_1.Research_Caterium_4_1_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingJunction_512.T_Icon_RunicSortingJunction_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingJunction_256.T_Icon_RunicSortingJunction_256"),
		  TEXT("Icon_Research_Caterium_4_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_1_2.Research_Caterium_4_1_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ConduitCutOffLever_512.T_Icon_ConduitCutOffLever_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ConduitCutOffLever_256.T_Icon_ConduitCutOffLever_256"),
		  TEXT("Icon_Research_Caterium_4_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_2.Research_Caterium_4_2_C"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_StonePowerPost_Mk2_512.T_Icon_StonePowerPost_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_StonePowerPost_Mk2_256.T_Icon_StonePowerPost_Mk2_256"),
		  TEXT("Icon_Research_Caterium_4_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_4_3.Research_Caterium_4_3_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpringGreaves_512.T_Icon_SpringGreaves_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpringGreaves_256.T_Icon_SpringGreaves_256"),
		  TEXT("Icon_Research_Caterium_4_3") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_0.Research_Quartz_0_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RawQuartz_512.T_Icon_RawQuartz_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RawQuartz_256.T_Icon_RawQuartz_256"),
		  TEXT("Icon_Research_Quartz_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_1.Research_Quartz_1_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_512.T_Icon_QuartzCrystal_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_QuartzCrystal_256.T_Icon_QuartzCrystal_256"),
		  TEXT("Icon_Research_Quartz_1_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_1_2.Research_Quartz_1_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Silica_512.T_Icon_Silica_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Silica_256.T_Icon_Silica_256"),
		  TEXT("Icon_Research_Quartz_1_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_2.Research_Quartz_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_512.T_Icon_CrystalOscillator_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_256.T_Icon_CrystalOscillator_256"),
		  TEXT("Icon_Research_Quartz_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_2_1.Research_Quartz_2_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShatterBolt_512.T_Icon_ShatterBolt_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ShatterBolt_256.T_Icon_ShatterBolt_256"),
		  TEXT("Icon_Research_Quartz_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3.Research_Quartz_3_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_512.T_Icon_CrystalOscillator_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CrystalOscillator_256.T_Icon_CrystalOscillator_256"),
		  TEXT("Icon_Research_Quartz_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3_1.Research_Quartz_3_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_512.T_Icon_ClockworkExplorer_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ClockworkExplorer_256.T_Icon_ClockworkExplorer_256"),
		  TEXT("Icon_Research_Quartz_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_PriorityMerger.Research_Quartz_PriorityMerger_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingConfluence_512.T_Icon_PrioritySortingConfluence_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingConfluence_256.T_Icon_PrioritySortingConfluence_256"),
		  TEXT("Icon_Research_Quartz_PriorityMerger") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_3_4.Research_Quartz_3_4_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PulseNobelisk_512.T_Icon_PulseNobelisk_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PulseNobelisk_256.T_Icon_PulseNobelisk_256"),
		  TEXT("Icon_Research_Quartz_3_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_4_1.Research_Quartz_4_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_512.T_Icon_DowsingCompass_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_256.T_Icon_DowsingCompass_256"),
		  TEXT("Icon_Research_Quartz_4_1") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_3_1.Research_Sulfur_3_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AlchemicalDetonator_512.T_Icon_AlchemicalDetonator_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AlchemicalDetonator_256.T_Icon_AlchemicalDetonator_256"),
		  TEXT("Icon_Research_Sulfur_3_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5.Research_Sulfur_5_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
		  TEXT("Icon_Research_Sulfur_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_ExperimentalPower.Research_Sulfur_ExperimentalPower_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_512.T_Icon_CompactedCoal_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_256.T_Icon_CompactedCoal_256"),
		  TEXT("Icon_Research_Sulfur_ExperimentalPower") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_compactedCoal.Research_Sulfur_compactedCoal_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_512.T_Icon_CompactedCoal_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_CompactedCoal_256.T_Icon_CompactedCoal_256"),
		  TEXT("Icon_Research_Sulfur_compactedCoal") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_1.Research_PowerSlugs_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Blue_512.T_Icon_PowerSlug_Blue_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Blue_256.T_Icon_PowerSlug_Blue_256"),
		  TEXT("Icon_Research_PowerSlugs_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_2.Research_PowerSlugs_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_512.T_Icon_PowerShard_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_256.T_Icon_PowerShard_256"),
		  TEXT("Icon_Research_PowerSlugs_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_3.Research_PowerSlugs_3_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_512.T_Icon_DowsingCompass_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_256.T_Icon_DowsingCompass_256"),
		  TEXT("Icon_Research_PowerSlugs_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_4.Research_PowerSlugs_4_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Yellow_512.T_Icon_PowerSlug_Yellow_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Yellow_256.T_Icon_PowerSlug_Yellow_256"),
		  TEXT("Icon_Research_PowerSlugs_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_5.Research_PowerSlugs_5_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Purple_512.T_Icon_PowerSlug_Purple_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerSlug_Purple_256.T_Icon_PowerSlug_Purple_256"),
		  TEXT("Icon_Research_PowerSlugs_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/PowerSlugs_RS/Research_PowerSlugs_6.Research_PowerSlugs_6_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_512.T_Icon_PowerShard_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PowerShard_256.T_Icon_PowerShard_256"),
		  TEXT("Icon_Research_PowerSlugs_6") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_1.Research_Mycelia_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Mycelia_512.T_Icon_Mycelia_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Mycelia_256.T_Icon_Mycelia_256"),
		  TEXT("Icon_Research_Mycelia_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_2.Research_Mycelia_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_512.T_Icon_FungalFabric_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_256.T_Icon_FungalFabric_256"),
		  TEXT("Icon_Research_Mycelia_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_3.Research_Mycelia_3_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_GliderCanopy_512.T_Icon_GliderCanopy_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_GliderCanopy_256.T_Icon_GliderCanopy_256"),
		  TEXT("Icon_Research_Mycelia_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_4.Research_Mycelia_4_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_Mycelia_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_5.Research_Mycelia_5_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_Mycelia_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_6.Research_Mycelia_6_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_Mycelia_6") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_7.Research_Mycelia_7_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
		  TEXT("Icon_Research_Mycelia_7") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_8.Research_Mycelia_8_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_NoxiousSporeFlask_512.T_Icon_NoxiousSporeFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_NoxiousSporeFlask_256.T_Icon_NoxiousSporeFlask_256"),
		  TEXT("Icon_Research_Mycelia_8") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_GasMask.Research_Mycelia_GasMask_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PlagueDoctorMask_512.T_Icon_PlagueDoctorMask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PlagueDoctorMask_256.T_Icon_PlagueDoctorMask_256"),
		  TEXT("Icon_Research_Mycelia_GasMask") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_0.Research_Nutrients_0_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Paleberry_512.T_Icon_Paleberry_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Paleberry_256.T_Icon_Paleberry_256"),
		  TEXT("Icon_Research_Nutrients_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_1.Research_Nutrients_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BerylNut_512.T_Icon_BerylNut_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BerylNut_256.T_Icon_BerylNut_256"),
		  TEXT("Icon_Research_Nutrients_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_2.Research_Nutrients_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BaconAgaric_512.T_Icon_BaconAgaric_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BaconAgaric_256.T_Icon_BaconAgaric_256"),
		  TEXT("Icon_Research_Nutrients_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_3.Research_Nutrients_3_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_Nutrients_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Nutrients_RS/Research_Nutrients_4.Research_Nutrients_4_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_Nutrients_4") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_0.Research_ACarapace_0_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HogRemains_512.T_Icon_HogRemains_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HogRemains_256.T_Icon_HogRemains_256"),
		  TEXT("Icon_Research_ACarapace_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_0.Research_AOrgans_0_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpitterRemains_512.T_Icon_SpitterRemains_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_SpitterRemains_256.T_Icon_SpitterRemains_256"),
		  TEXT("Icon_Research_AOrgans_0") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Hatcher.Research_AO_Hatcher_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HatcherRemains_512.T_Icon_HatcherRemains_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HatcherRemains_256.T_Icon_HatcherRemains_256"),
		  TEXT("Icon_Research_AO_Hatcher") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Stinger.Research_AO_Stinger_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_StingerRemains_512.T_Icon_StingerRemains_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_StingerRemains_256.T_Icon_StingerRemains_256"),
		  TEXT("Icon_Research_AO_Stinger") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_DNACapsule.Research_AO_DNACapsule_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastEssencePhial_512.T_Icon_BeastEssencePhial_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_BeastEssencePhial_256.T_Icon_BeastEssencePhial_256"),
		  TEXT("Icon_Research_AO_DNACapsule") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AO_Pre_Rebar.Research_AO_Pre_Rebar_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBolt_512.T_Icon_IronBolt_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBolt_256.T_Icon_IronBolt_256"),
		  TEXT("Icon_Research_AO_Pre_Rebar") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_2.Research_ACarapace_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBoltLauncher_512.T_Icon_IronBoltLauncher_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_IronBoltLauncher_256.T_Icon_IronBoltLauncher_256"),
		  TEXT("Icon_Research_ACarapace_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_2.Research_AOrgans_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_512.T_Icon_HerbalElixirFlask_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_HerbalElixirFlask_256.T_Icon_HerbalElixirFlask_256"),
		  TEXT("Icon_Research_AOrgans_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrgans_3.Research_AOrgans_3_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_512.T_Icon_HubStorageBox_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_256.T_Icon_HubStorageBox_256"),
		  TEXT("Icon_Research_AOrgans_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_ACarapace_3.Research_ACarapace_3_C"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
		  TEXT("Icon_Research_ACarapace_3") },

		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_SAM.Research_Alien_SAM_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralOre_512.T_Icon_AstralOre_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralOre_256.T_Icon_AstralOre_256"),
		  TEXT("Icon_Research_Alien_SAM") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_ActiveSAM.Research_Alien_ActiveSAM_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AwakenedAstralMatter_512.T_Icon_AwakenedAstralMatter_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AwakenedAstralMatter_256.T_Icon_AwakenedAstralMatter_256"),
		  TEXT("Icon_Research_Alien_ActiveSAM") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_SAMFluctuator.Research_Alien_SAMFluctuator_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralFluctuator_512.T_Icon_AstralFluctuator_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralFluctuator_256.T_Icon_AstralFluctuator_256"),
		  TEXT("Icon_Research_Alien_SAMFluctuator") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_MercerSphere.Research_Alien_MercerSphere_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_MercerSphere_512.T_Icon_MercerSphere_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_MercerSphere_256.T_Icon_MercerSphere_256"),
		  TEXT("Icon_Research_Alien_MercerSphere") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_Somersloop.Research_Alien_Somersloop_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_512.T_Icon_Somersloop_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_256.T_Icon_Somersloop_256"),
		  TEXT("Icon_Research_Alien_Somersloop") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStorage.Research_Alien_CentralStorage_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralStorage") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_01.Research_Alien_CentralStackExpansion_01_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralStackExpansion_01") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_02.Research_Alien_CentralStackExpansion_02_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralStackExpansion_02") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_03.Research_Alien_CentralStackExpansion_03_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralStackExpansion_03") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralStackExpansion_04.Research_Alien_CentralStackExpansion_04_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralStackExpansion_04") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_01.Research_Alien_CentralUploadBoost_01_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralUploadBoost_01") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_02.Research_Alien_CentralUploadBoost_02_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralUploadBoost_02") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_03.Research_Alien_CentralUploadBoost_03_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralUploadBoost_03") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralUploadBoost_04.Research_Alien_CentralUploadBoost_04_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
		  TEXT("Icon_Research_Alien_CentralUploadBoost_04") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_PortalPotty.Research_Alien_PortalPotty_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_VoidPrivy_512.T_Icon_VoidPrivy_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_VoidPrivy_256.T_Icon_VoidPrivy_256"),
		  TEXT("Icon_Research_Alien_PortalPotty") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_BoosterBlocker.Research_Alien_BoosterBlocker_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_512.T_Icon_Somersloop_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_256.T_Icon_Somersloop_256"),
		  TEXT("Icon_Research_Alien_BoosterBlocker") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_ProductionBooster.Research_Alien_ProductionBooster_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_512.T_Icon_Somersloop_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_Somersloop_256.T_Icon_Somersloop_256"),
		  TEXT("Icon_Research_Alien_ProductionBooster") },
		// Tier 5 Scholar's Study (MAM) Research Node Icons
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5.Research_Caterium_5_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SwiftWeaveConduit_512.T_Icon_SwiftWeaveConduit_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SwiftWeaveConduit_256.T_Icon_SwiftWeaveConduit_256"),
		  TEXT("Icon_Research_Caterium_5") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5_1.Research_Caterium_5_1_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PriorityCutOffLever_512.T_Icon_PriorityCutOffLever_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PriorityCutOffLever_256.T_Icon_PriorityCutOffLever_256"),
		  TEXT("Icon_Research_Caterium_5_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_6_3.Research_Caterium_6_3_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SeekerShot_512.T_Icon_SeekerShot_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SeekerShot_256.T_Icon_SeekerShot_256"),
		  TEXT("Icon_Research_Caterium_6_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_7_2.Research_Caterium_7_2_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_512.T_Icon_GeothermalVentTap_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_256.T_Icon_GeothermalVentTap_256"),
		  TEXT("Icon_Research_Caterium_7_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_3.Research_Sulfur_3_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SmokelessPowder_512.T_Icon_SmokelessPowder_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_SmokelessPowder_256.T_Icon_SmokelessPowder_256"),
		  TEXT("Icon_Research_Sulfur_3") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4_1.Research_Sulfur_4_1_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ArcaneArquebus_512.T_Icon_ArcaneArquebus_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ArcaneArquebus_256.T_Icon_ArcaneArquebus_256"),
		  TEXT("Icon_Research_Sulfur_4_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4_2.Research_Sulfur_4_2_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BlastingIronBolt_512.T_Icon_BlastingIronBolt_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_BlastingIronBolt_256.T_Icon_BlastingIronBolt_256"),
		  TEXT("Icon_Research_Sulfur_4_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_4.Research_Sulfur_4_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ClusterNobelisk_512.T_Icon_ClusterNobelisk_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_ClusterNobelisk_256.T_Icon_ClusterNobelisk_256"),
		  TEXT("Icon_Research_Sulfur_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_TurboFuel.Research_Sulfur_TurboFuel_C"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TurbofuelSpirits_512.T_Icon_TurbofuelSpirits_512"),
		  TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_TurbofuelSpirits_256.T_Icon_TurbofuelSpirits_256"),
		  TEXT("Icon_Research_Sulfur_TurboFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Mycelia_RS/Research_Mycelia_2_1.Research_Mycelia_2_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_512.T_Icon_FungalFabric_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_FungalFabric_256.T_Icon_FungalFabric_256"),
		  TEXT("Icon_Research_Mycelia_2_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienOrganisms_RS/Research_AOrganisms_2.Research_AOrganisms_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_512.T_Icon_DowsingCompass_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DowsingCompass_256.T_Icon_DowsingCompass_256"),
		  TEXT("Icon_Research_AOrganisms_2") },
		// Tier 6 Scholar's Study (MAM) Research Node Icons
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_7_1.Research_Caterium_7_1_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableSplitter_512.T_Icon_ArcaneProgrammableSplitter_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableSplitter_256.T_Icon_ArcaneProgrammableSplitter_256"),
		  TEXT("Icon_Research_Caterium_7_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Caterium_RS/Research_Caterium_5_2.Research_Caterium_5_2_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DaisyChainConduit_512.T_Icon_DaisyChainConduit_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DaisyChainConduit_256.T_Icon_DaisyChainConduit_256"),
		  TEXT("Icon_Research_Caterium_5_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Quartz_RS/Research_Quartz_4.Research_Quartz_4_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralScryingSpire_512.T_Icon_AstralScryingSpire_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralScryingSpire_256.T_Icon_AstralScryingSpire_256"),
		  TEXT("Icon_Research_Quartz_4") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_6.Research_Sulfur_6_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_MasterAlchemistSatchel_512.T_Icon_MasterAlchemistSatchel_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_MasterAlchemistSatchel_256.T_Icon_MasterAlchemistSatchel_256"),
		  TEXT("Icon_Research_Sulfur_6") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_CentralInventory.Research_Alien_CentralInventory_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ManualRiftUploader_512.T_Icon_ManualRiftUploader_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ManualRiftUploader_256.T_Icon_ManualRiftUploader_256"),
		  TEXT("Icon_Research_Alien_CentralInventory") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_PowerBooster.Research_Alien_PowerBooster_C"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralPowerAugmenter_512.T_Icon_AstralPowerAugmenter_512"),
		  TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralPowerAugmenter_256.T_Icon_AstralPowerAugmenter_256"),
		  TEXT("Icon_Research_Alien_PowerBooster") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/AlienTech_RS/Research_Alien_BoosterFuel.Research_Alien_BoosterFuel_C"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralPowerMatrix_512.T_Icon_AstralPowerMatrix_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralPowerMatrix_256.T_Icon_AstralPowerMatrix_256"),
		  TEXT("Icon_Research_Alien_BoosterFuel") },
		// Tier 7 & Tier 8 Milestones & Sub-Schematics
		{ kSchematic7_1Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AlchemicalCalcinator_512.T_Icon_AlchemicalCalcinator_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AlchemicalCalcinator_256.T_Icon_AlchemicalCalcinator_256"),
		  TEXT("Icon_7_1") },
		{ kSchematic7_1_1Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_GildedSkySilverPlate_512.T_Icon_GildedSkySilverPlate_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_GildedSkySilverPlate_256.T_Icon_GildedSkySilverPlate_256"),
		  TEXT("Icon_7_1_1") },
		{ kSchematic7_2Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationBelt_Mk5_512.T_Icon_LevitationBelt_Mk5_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationBelt_Mk5_256.T_Icon_LevitationBelt_Mk5_256"),
		  TEXT("Icon_7_2") },
		{ kSchematic7_3Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneWardingVestments_512.T_Icon_ArcaneWardingVestments_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneWardingVestments_256.T_Icon_ArcaneWardingVestments_256"),
		  TEXT("Icon_7_3") },
		{ kSchematic8_3Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneHoverCloak_512.T_Icon_ArcaneHoverCloak_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneHoverCloak_256.T_Icon_ArcaneHoverCloak_256"),
		  TEXT("Icon_8_3") },
		{ kSchematic7_5Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArchmageGrimoire_512.T_Icon_ArchmageGrimoire_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_ArchmageGrimoire_256.T_Icon_ArchmageGrimoire_256"),
		  TEXT("Icon_7_5") },
		{ kSchematic7_4_1Path,
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskVitriolElixir_512.T_Icon_FlaskVitriolElixir_512"),
		  TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_FlaskVitriolElixir_256.T_Icon_FlaskVitriolElixir_256"),
		  TEXT("Icon_7_4_1") },
		{ kSchematic7_4Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneFamiliarRookery_512.T_Icon_ArcaneFamiliarRookery_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneFamiliarRookery_256.T_Icon_ArcaneFamiliarRookery_256"),
		  TEXT("Icon_7_4") },
		{ kSchematic8_1Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ManaCoreReactor_512.T_Icon_ManaCoreReactor_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ManaCoreReactor_256.T_Icon_ManaCoreReactor_256"),
		  TEXT("Icon_8_1") },
		{ kSchematic8_2Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellResonator_512.T_Icon_LeyWellResonator_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellResonator_256.T_Icon_LeyWellResonator_256"),
		  TEXT("Icon_8_2") },
		{ kSchematic8_2_1Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PressurizedAetherVessel_512.T_Icon_PressurizedAetherVessel_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PressurizedAetherVessel_256.T_Icon_PressurizedAetherVessel_256"),
		  TEXT("Icon_8_2_1") },
		{ kSchematic8_4Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedDeepBoreMk3_512.T_Icon_RunedDeepBoreMk3_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedDeepBoreMk3_256.T_Icon_RunedDeepBoreMk3_256"),
		  TEXT("Icon_8_4") },
		{ kSchematic8_5Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicResonanceMonolith_512.T_Icon_RunicResonanceMonolith_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicResonanceMonolith_256.T_Icon_RunicResonanceMonolith_256"),
		  TEXT("Icon_8_5") },
		{ kSchematic8_5_1Path,
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_512.T_Icon_PurifiedVoidDust_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_PurifiedVoidDust_256.T_Icon_PurifiedVoidDust_256"),
		  TEXT("Icon_8_5_1") },
		// Tier 7–8 Scholar's Study (MAM) Sulfur Endgame Node Icons
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5_1.Research_Sulfur_5_1_C"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidBurstSatchel_512.T_Icon_VoidBurstSatchel_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_VoidBurstSatchel_256.T_Icon_VoidBurstSatchel_256"),
		  TEXT("Icon_Research_Sulfur_5_1") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_5_2.Research_Sulfur_5_2_C"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicVolleyShot_512.T_Icon_RunicVolleyShot_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicVolleyShot_256.T_Icon_RunicVolleyShot_256"),
		  TEXT("Icon_Research_Sulfur_5_2") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_RocketFuel.Research_Sulfur_RocketFuel_C"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfireElixir_512.T_Icon_StarfireElixir_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_StarfireElixir_256.T_Icon_StarfireElixir_256"),
		  TEXT("Icon_Research_Sulfur_RocketFuel") },
		{ TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_IonizedFuel.Research_Sulfur_IonizedFuel_C"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CelestialPlasma_512.T_Icon_CelestialPlasma_512"),
		  TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_CelestialPlasma_256.T_Icon_CelestialPlasma_256"),
		  TEXT("Icon_Research_Sulfur_IonizedFuel") },
		// Tier 9 Milestones & Sub-Schematics
		{ kSchematic9_1Path,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CelestialAltar_512.T_Icon_CelestialAltar_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CelestialAltar_256.T_Icon_CelestialAltar_256"),
		  TEXT("Icon_9_1") },
		{ kSchematic9_1_1Path,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralIngot_512.T_Icon_AstralIngot_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralIngot_256.T_Icon_AstralIngot_256"),
		  TEXT("Icon_9_1_1") },
		{ kSchematic9_2Path,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneSingularityForge_512.T_Icon_ArcaneSingularityForge_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneSingularityForge_256.T_Icon_ArcaneSingularityForge_256"),
		  TEXT("Icon_9_2") },
		{ kSchematic9_3Path,
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_512.T_Icon_GrandDraftingHall_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_256.T_Icon_GrandDraftingHall_Mk2_256"),
		  TEXT("Icon_9_3") },
		{ kSchematic9_4Path,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_MainAstralGate_512.T_Icon_MainAstralGate_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_MainAstralGate_256.T_Icon_MainAstralGate_256"),
		  TEXT("Icon_9_4") },
		{ kSchematic9_5Path,
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralConduitBelt_Mk6_512.T_Icon_AstralConduitBelt_Mk6_512"),
		  TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralConduitBelt_Mk6_256.T_Icon_AstralConduitBelt_Mk6_256"),
		  TEXT("Icon_9_5") },
	};
	for (const FMilestoneIconSpec& ISpec : kMilestoneIcons)
	{
		ApplyMilestoneIcon(ISpec.Path, ISpec.BigIcon, ISpec.SmallIcon, ISpec.Label);
	}

	ApplyAwesomeShopOverrides();
	ApplyCustomizerPhase4Overrides();
#if !UE_SERVER
	PatchHubLaunchButtonWidgetChrome();
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Configured Tier 0-5 items, Alembics, Aether Power, Heavy Wagons, Milestones, MAM, Alternates, and AWESOME Shop (AxeStackSize=%d, PlanksStackSize=%d)."),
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
		FFantisIconPatcher::RegisterAndApplyCategoryIcon(
			CatCDO,
			FString(IconPath),
			FVector2f(256.0f, 256.0f),
			Label ? FString(Label) : FString(TEXT("CategoryIcon")));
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
			else if (Recipes.Num() > 1 && !bSyncDisplayName)
			{
				for (const TSubclassOf<UFGRecipe>& Rec : Recipes)
				{
					if (!Rec)
					{
						continue;
					}
					const TArray<FItemAmount> Products = UFGRecipe::GetProducts(Rec);
					if (Products.Num() >= 1 && Products[0].ItemClass)
					{
						TargetItemClass = Products[0].ItemClass;
						break;
					}
				}
				if (TargetItemClass)
				{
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
		bSynced = FFantisIconPatcher::RegisterAndApplySchematicFromDescriptor(
			SchematicCDO,
			TargetItemClass,
			FVector2f(256.0f, 256.0f),
			SchematicCDO->GetName());
		if (!bSynced)
		{
			return false;
		}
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
			GShopSyncedSchematics.Add(SchematicCDO, TargetItemClass.Get());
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

	const FString GuildWritIconPath(TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildWrit_256.T_Icon_GuildWrit_256"));
	const FString GuildBannerIconPath(TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_GuildCrestBanner.T_Icon_Shop_GuildCrestBanner"));
	UTexture2D* GuildWritTex = FFantisIconPatcher::LoadActiveIconTexture(GuildWritIconPath, true, TEXT("ShopChrome_GuildWrit"));
	UTexture2D* GuildBannerTex = FFantisIconPatcher::LoadActiveIconTexture(GuildBannerIconPath, false, TEXT("ShopChrome_GuildBanner"));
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
				if (FFantisIconPatcher::RegisterAndApplyWidgetImageIcon(Img, GuildWritIconPath, TEXT("ShopChrome_GuildWrit")))
				{
					++SwappedCouponImages;
				}
			}
			else if (GuildBannerTex && (ResName.Contains(TEXT("FicsItLogo")) || WidgetName.Contains(TEXT("FicsitAwesomeShopLogo"))))
			{
				if (FFantisIconPatcher::RegisterAndApplyWidgetImageIcon(Img, GuildBannerIconPath, TEXT("ShopChrome_GuildBanner")))
				{
					++SwappedLogoImages;
				}
			}
		});
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Patched AWESOME Shop UI chrome (CouponImages=%d, BannerImages=%d)."),
		SwappedCouponImages,
		SwappedLogoImages);
}

void FFantisProgressionPatcher::PatchHubLaunchButtonWidgetChrome()
{
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	auto LoadKeepResidentTex = [](const TCHAR* AssetPath, const TCHAR* Label) -> UTexture2D*
	{
		UTexture2D* Tex = LoadAndKeepAsset<UTexture2D>(AssetPath, Label);
		if (IsValid(Tex))
		{
			Tex->bForceMiplevelsToBeResident = true;
			Tex->bIgnoreStreamingMipBias = true;
		}
		return Tex;
	};

	UTexture2D* CrystalInactiveTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubCrystal_Inactive.T_UI_HubCrystal_Inactive"),
		TEXT("HubCrystal_Inactive"));
	UTexture2D* CrystalActiveTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubCrystal_Active.T_UI_HubCrystal_Active"),
		TEXT("HubCrystal_Active"));
	UTexture2D* CrystalHoverTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubCrystal_Hover.T_UI_HubCrystal_Hover"),
		TEXT("HubCrystal_Hover"));
	UTexture2D* TutOffTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubTutorialCrystal_Off.T_UI_HubTutorialCrystal_Off"),
		TEXT("HubTutorialCrystal_Off"));
	UTexture2D* TutInactiveTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubTutorialCrystal_Inactive.T_UI_HubTutorialCrystal_Inactive"),
		TEXT("HubTutorialCrystal_Inactive"));
	UTexture2D* TutActiveTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubTutorialCrystal_Active.T_UI_HubTutorialCrystal_Active"),
		TEXT("HubTutorialCrystal_Active"));
	UTexture2D* TutHoverTex = LoadKeepResidentTex(
		TEXT("/FantisFactoryIcons/Tier00/UI/T_UI_HubTutorialCrystal_Hover.T_UI_HubTutorialCrystal_Hover"),
		TEXT("HubTutorialCrystal_Hover"));

	if (!CrystalInactiveTex && !CrystalActiveTex && !CrystalHoverTex && !TutOffTex && !TutInactiveTex && !TutActiveTex && !TutHoverTex)
	{
		return;
	}

	int32 SwappedImages = 0;
	int32 RecoloredGlows = 0;
	int32 PatchedLiveInstances = 0;

	auto SwapImageKeepSize = [&SwappedImages](UImage* Img, UTexture2D* Tex)
	{
		if (IsValid(Img) && IsValid(Tex))
		{
			Img->SetBrushFromTexture(Tex, /*bMatchSize=*/false);
			++SwappedImages;
		}
	};

	auto PatchLaunchButtonTree = [&](UWidgetTree* Tree)
	{
		if (!IsValid(Tree))
		{
			return;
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

			if (WidgetName.Equals(TEXT("ButtonImageHovered"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_ButtonActive_Hover")))
			{
				SwapImageKeepSize(Img, CrystalHoverTex);
			}
			else if (WidgetName.Equals(TEXT("ButtonImage"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_ButtonActive")))
			{
				SwapImageKeepSize(Img, CrystalActiveTex);
			}
			else if (WidgetName.Equals(TEXT("Image_1"), ESearchCase::IgnoreCase)
				|| WidgetName.Equals(TEXT("Image_171"), ESearchCase::IgnoreCase))
			{
				Img->SetBrushTintColor(FSlateColor(FLinearColor(0.10f, 0.74f, 1.0f, 0.85f)));
				Img->SetColorAndOpacity(FLinearColor(0.10f, 0.74f, 1.0f, 1.0f));
				++RecoloredGlows;
			}
			else if (WidgetName.Equals(TEXT("Image_172"), ESearchCase::IgnoreCase)
				|| WidgetName.Equals(TEXT("Image_2"), ESearchCase::IgnoreCase))
			{
				Img->SetBrushTintColor(FSlateColor(FLinearColor(0.70f, 0.96f, 1.0f, 0.90f)));
				++RecoloredGlows;
			}
		});
	};

	auto PatchPlatformTree = [&](UWidgetTree* Tree)
	{
		if (!IsValid(Tree))
		{
			return;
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

			if (WidgetName.Equals(TEXT("Image_189"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_ButtonInactive")))
			{
				SwapImageKeepSize(Img, CrystalInactiveTex);
			}
			else if (WidgetName.Equals(TEXT("ButtonGlow"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("Gradient_SmallCircle")))
			{
				Img->SetBrushTintColor(FSlateColor(FLinearColor(0.12f, 0.78f, 1.0f, 0.85f)));
				++RecoloredGlows;
			}
			else if (WidgetName.Equals(TEXT("TutorialButtonHover"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_TutorialUpgradeButton_Hovered")))
			{
				SwapImageKeepSize(Img, TutHoverTex);
			}
			else if (WidgetName.Equals(TEXT("TutorialButtonActive"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_TutorialUpgradeButton_Active")))
			{
				SwapImageKeepSize(Img, TutActiveTex);
			}
			else if (WidgetName.Equals(TEXT("TutorialButtonOff"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_TutorialUpgradeButton_Off")))
			{
				SwapImageKeepSize(Img, TutOffTex);
			}
			else if (WidgetName.Equals(TEXT("TutorialButton"), ESearchCase::IgnoreCase)
				|| ResName.Contains(TEXT("HubPayoff_TutorialUpgradeButton_Inactive")))
			{
				SwapImageKeepSize(Img, TutInactiveTex);
			}
		});
	};

	UClass* LaunchBtnCls = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_LaunchButton.Widget_TradingPost_LaunchButton_C"),
		TEXT("HubLaunchButtonWidgetBP"));
	if (UWidgetBlueprintGeneratedClass* LaunchWBPGC = Cast<UWidgetBlueprintGeneratedClass>(LaunchBtnCls))
	{
		PatchLaunchButtonTree(LaunchWBPGC->GetWidgetTreeArchetype());
	}

	UClass* PlatformCls = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_LanuchButtonPlatform.Widget_TradingPost_LanuchButtonPlatform_C"),
		TEXT("HubLaunchButtonPlatformWidgetBP"));
	if (UWidgetBlueprintGeneratedClass* PlatformWBPGC = Cast<UWidgetBlueprintGeneratedClass>(PlatformCls))
	{
		PatchPlatformTree(PlatformWBPGC->GetWidgetTreeArchetype());
	}

	if (LaunchBtnCls || PlatformCls)
	{
		for (TObjectIterator<UUserWidget> It; It; ++It)
		{
			UUserWidget* WidgetInst = *It;
			if (!IsValid(WidgetInst) || WidgetInst->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
			{
				continue;
			}
			if (LaunchBtnCls && WidgetInst->IsA(LaunchBtnCls))
			{
				PatchLaunchButtonTree(WidgetInst->WidgetTree);
				++PatchedLiveInstances;
			}
			else if (PlatformCls && WidgetInst->IsA(PlatformCls))
			{
				PatchPlatformTree(WidgetInst->WidgetTree);
				++PatchedLiveInstances;
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Patched HUB Crystal Launch Button UI (SwappedImages=%d, RecoloredGlows=%d, LiveInstances=%d)."),
		SwappedImages,
		RecoloredGlows,
		PatchedLiveInstances);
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
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Architecture_512.T_Icon_Shop_Cat_Architecture_512"),
		  TEXT("SC_RSS_Architecture") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Customizer.SC_RSS_Customizer_C"),
		  TEXT("Artisan's Palette"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Customizer_512.T_Icon_Shop_Cat_Customizer_512"),
		  TEXT("SC_RSS_Customizer") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_FoundationPatterns.SC_RSS_FoundationPatterns_C"),
		  TEXT("Mason's Stencils"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Customizer_512.T_Icon_Shop_Cat_Customizer_512"),
		  TEXT("SC_RSS_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_CarbonSteelPaintFinish.SC_RSS_CarbonSteelPaintFinish_C"),
		  TEXT("Metallurgy Finishes"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_WroughtIron_512.T_Icon_Finish_WroughtIron_512"),
		  TEXT("SC_RSS_CarbonSteelPaintFinish") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Foundations.SC_RSS_Foundations_C"),
		  TEXT("Foundations"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("SC_RSS_Foundations") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Walls.SC_RSS_Walls_C"),
		  TEXT("Walls"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("SC_RSS_Walls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Management.SC_RSS_Management_C"),
		  TEXT("Logistics Mounts"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Management_512.T_Icon_Shop_Cat_Management_512"),
		  TEXT("SC_RSS_Management") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Attachments.SC_RSS_Attachments_C"),
		  TEXT("Logistics Mounts"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Management_512.T_Icon_Shop_Cat_Management_512"),
		  TEXT("SC_RSS_Attachments") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Organization.SC_RSS_Organization_C"),
		  TEXT("Organization"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512"),
		  TEXT("SC_RSS_Organization") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment.SC_RSS_Equipment_C"),
		  TEXT("Guild Gear"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Equipment_512.T_Icon_Shop_Cat_Equipment_512"),
		  TEXT("SC_RSS_Equipment") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment2.SC_RSS_Equipment2_C"),
		  TEXT("Artisan Gear"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Equipment_512.T_Icon_Shop_Cat_Equipment_512"),
		  TEXT("SC_RSS_Equipment2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Parts.SC_RSS_Parts_C"),
		  TEXT("Guild Wares"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("SC_RSS_Parts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Statues.SC_RSS_Statues_C"),
		  TEXT("Guild Curios"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Curios_512.T_Icon_Shop_Cat_Curios_512"),
		  TEXT("SC_RSS_Statues") },

		// Subcategories
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_StandardParts.SC_RSS_StandardParts_C"),
		  TEXT("Standard Wares"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_IronFittings_512.T_Icon_IronFittings_512"),
		  TEXT("SC_RSS_StandardParts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Electronics.SC_RSS_Electronics_C"),
		  TEXT("Conduits & Wire"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CopperWire_512.T_Icon_CopperWire_512"),
		  TEXT("SC_RSS_Electronics") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Biomass.SC_RSS_Biomass_C"),
		  TEXT("Timber & Fuel"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_MulchedBiomass_512.T_Icon_MulchedBiomass_512"),
		  TEXT("SC_RSS_Biomass") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Minerals.SC_RSS_Minerals_C"),
		  TEXT("Stone & Minerals"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_CutStone_512.T_Icon_CutStone_512"),
		  TEXT("SC_RSS_Minerals") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_IndustrialParts.SC_RSS_IndustrialParts_C"),
		  TEXT("Forged Mechanisms"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronGear_512.T_Icon_IronGear_512"),
		  TEXT("SC_RSS_IndustrialParts") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Pioneering.SC_RSS_Pioneering_C"),
		  TEXT("Guild Honors"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildWrit_512.T_Icon_GuildWrit_512"),
		  TEXT("SC_RSS_Pioneering") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Massage-2ABb.SC_RSS_Massage-2ABb_C"),
		  TEXT("Frontier Relics"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_Cat_Curios_512.T_Icon_Shop_Cat_Curios_512"),
		  TEXT("SC_RSS_Massage-2ABb") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Vehicles.SC_RSS_Vehicles_C"),
		  TEXT("Coaches & Carts"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamCoach_512.T_Icon_SteamCoach_512"),
		  TEXT("SC_RSS_Vehicles") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Pipelines.SC_RSS_Pipelines_C"),
		  TEXT("Pipework & Conduits"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"),
		  TEXT("SC_RSS_Pipelines") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Conveyors.SC_RSS_Conveyors_C"),
		  TEXT("Roller Belt Mounts"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallMount_512.T_Icon_ConveyorWallMount_512"),
		  TEXT("SC_RSS_Conveyors") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Power.SC_RSS_Power_C"),
		  TEXT("Conduit Sconces"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk1_512.T_Icon_WallConduitSconce_Mk1_512"),
		  TEXT("SC_RSS_Power") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_FoundationMaterials.SC_RSS_FoundationMaterials_C"),
		  TEXT("Foundation Finishes"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"),
		  TEXT("SC_RSS_FoundationMaterials") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_WallMaterials.SC_RSS_WallMaterials_C"),
		  TEXT("Wall Finishes"),
		  TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"),
		  TEXT("SC_RSS_WallMaterials") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Storage.SC_RSS_Storage_C"),
		  TEXT("Chests & Shelving"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WorkshopShelf_512.T_Icon_WorkshopShelf_512"),
		  TEXT("SC_RSS_Storage") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Structural.SC_RSS_Structural_C"),
		  TEXT("Beams, Pillars & Roofs"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_PillarBase_Big_512.T_Icon_PillarBase_Big_512"),
		  TEXT("SC_RSS_Structural") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Traversal.SC_RSS_Traversal_C"),
		  TEXT("Catwalks & Lifts"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronCatwalk_Straight_512.T_Icon_IronCatwalk_Straight_512"),
		  TEXT("SC_RSS_Traversal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Lighting.SC_RSS_Lighting_C"),
		  TEXT("Guild Lanterns"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StreetLantern_512.T_Icon_StreetLantern_512"),
		  TEXT("SC_RSS_Lighting") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Signs.SC_RSS_Signs_C"),
		  TEXT("Guild Signboards"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignDisplayFrame_512.T_Icon_SignDisplayFrame_512"),
		  TEXT("SC_RSS_Signs") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_HyperTube.SC_RSS_HyperTube_C"),
		  TEXT("Aether Tube Mounts"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TubeWallSupport_512.T_Icon_TubeWallSupport_512"),
		  TEXT("SC_RSS_HyperTube") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_RoofMaterials.SC_RSS_RoofMaterials_C"),
		  TEXT("Roof Finishes"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_512.T_Icon_TimberRoof_2m_512"),
		  TEXT("SC_RSS_RoofMaterials") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Containers.SC_RSS_Containers_C"),
		  TEXT("Guild Vaults & Chests"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ApothecaryChest_512.T_Icon_ApothecaryChest_512"),
		  TEXT("SC_RSS_Containers") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Accessories.SC_RSS_Accessories_C"),
		  TEXT("Architectural Fixtures"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberDraftWheel_512.T_Icon_TimberDraftWheel_512"),
		  TEXT("SC_RSS_Accessories") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Boombox.SC_RSS_Boombox_C"),
		  TEXT("Bardic Soundbox"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox_512.T_Icon_BardicBoombox_512"),
		  TEXT("SC_RSS_Boombox") },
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
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipe_512.T_Icon_Shop_QuarterPipe_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipe_256.T_Icon_Shop_QuarterPipe_256"),
		  TEXT("ResourceSink_CurvedFoundationPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_DiagonalRamps.ResourceSink_DiagonalRamps_C"),
		  TEXT("Timber Corner Ramps"),
		  TEXT("Diagonal inner and outer timber bastion corner ramps in 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_CornerRamp_512.T_Icon_Shop_CornerRamp_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_CornerRamp_256.T_Icon_Shop_CornerRamp_256"),
		  TEXT("ResourceSink_DiagonalRamps") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FoundationExpansionPack.ResourceSink_FoundationExpansionPack_C"),
		  TEXT("Timber Double Ramps"),
		  TEXT("Heavy double-sloped timber bridge wedges and tall 8m bastion incline blocks."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_DoubleRamp_512.T_Icon_Shop_DoubleRamp_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_DoubleRamp_256.T_Icon_Shop_DoubleRamp_256"),
		  TEXT("ResourceSink_FoundationExpansionPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FoundationStairs.ResourceSink_FoundationStairs_C"),
		  TEXT("Timber & Masonry Stairways"),
		  TEXT("Stepped oak-and-stone staircases in 1m, 2m, and 4m rises with iron-strapped stringers."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_FoundationStairs_512.T_Icon_Shop_FoundationStairs_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_FoundationStairs_256.T_Icon_Shop_FoundationStairs_256"),
		  TEXT("ResourceSink_FoundationStairs") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_HalfFoundations.ResourceSink_HalfFoundations_C"),
		  TEXT("Half-Width Timber Plinths"),
		  TEXT("Narrow 4m half-span timber foundation decks for tight catwalk alleys and pipeways."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_HalfFoundation_512.T_Icon_Shop_HalfFoundation_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_HalfFoundation_256.T_Icon_Shop_HalfFoundation_256"),
		  TEXT("ResourceSink_HalfFoundations") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_InvertedCornerRamps.ResourceSink_InvertedCornerRamps_C"),
		  TEXT("Inverted Corner Ramps"),
		  TEXT("Cantilevered underside timber corner corbels supporting level courtyard decks above."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvertedCornerRamp_512.T_Icon_Shop_InvertedCornerRamp_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvertedCornerRamp_256.T_Icon_Shop_InvertedCornerRamp_256"),
		  TEXT("ResourceSink_InvertedCornerRamps") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_InvertedRampPack.ResourceSink_InvertedRampPack_C"),
		  TEXT("Inverted Timber Ramps"),
		  TEXT("Overhanging iron-braced soffit ramps for supporting elevated stone bridges and upper bays."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvertedRamp_512.T_Icon_Shop_InvertedRamp_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvertedRamp_256.T_Icon_Shop_InvertedRamp_256"),
		  TEXT("ResourceSink_InvertedRampPack") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_QuarterPipeExtensions.ResourceSink_QuarterPipeExtensions_C"),
		  TEXT("Quarter-Vault Corner Returns"),
		  TEXT("Inner and outer corner vault extensions to wrap curved masonry seamlessly around castle bays."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipeExt_512.T_Icon_Shop_QuarterPipeExt_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_QuarterPipeExt_256.T_Icon_Shop_QuarterPipeExt_256"),
		  TEXT("ResourceSink_QuarterPipeExtensions") },

		// 8 Walls packs
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveryWalls_Normal.ResourceSink_ConveryWalls_Normal_C"),
		  TEXT("Roller-Port Walls"),
		  TEXT("Timber-and-plaster walls framed with single, double, and triple iron roller-belt ports."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_ConveyorWall_512.T_Icon_Shop_ConveyorWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_ConveyorWall_256.T_Icon_Shop_ConveyorWall_256"),
		  TEXT("ResourceSink_ConveryWalls_Normal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Diagonal_Down_Wallset.ResourceSink_Diagonal_Down_Wallset_C"),
		  TEXT("Inverted Gable Walls"),
		  TEXT("Sloped underside timber-and-plaster spandrel walls matching inverted ramp angles."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvRampWall_512.T_Icon_Shop_InvRampWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_InvRampWall_256.T_Icon_Shop_InvRampWall_256"),
		  TEXT("ResourceSink_Diagonal_Down_Wallset") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Diagonal_Up_WallSet.ResourceSink_Diagonal_Up_WallSet_C"),
		  TEXT("Gable & Ramp Walls"),
		  TEXT("Triangular pitched timber-and-plaster gable walls fitting cleanly alongside fortress ramps."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_RampWall_512.T_Icon_Shop_RampWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_RampWall_256.T_Icon_Shop_RampWall_256"),
		  TEXT("ResourceSink_Diagonal_Up_WallSet") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_DoorWalls_Normal.ResourceSink_DoorWalls_Normal_C"),
		  TEXT("Timber Doorway Walls"),
		  TEXT("Half-timbered workshop walls fitted with centered or offset oak-linteled doorways."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_DoorWall_512.T_Icon_Shop_DoorWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_DoorWall_256.T_Icon_Shop_DoorWall_256"),
		  TEXT("ResourceSink_DoorWalls_Normal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FrameWindows.ResourceSink_FrameWindows_C"),
		  TEXT("Iron-Mullioned Windows"),
		  TEXT("Slender forged-iron tracery casement walls set with broad warm-glazed panes."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_IronFrameWindow_512.T_Icon_Shop_IronFrameWindow_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_IronFrameWindow_256.T_Icon_Shop_IronFrameWindow_256"),
		  TEXT("ResourceSink_FrameWindows") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GateWalls.ResourceSink_GateWalls_C"),
		  TEXT("Fortress Carriage Gates"),
		  TEXT("Wide portcullis arches and tall steam-coach gatehouse portals for walled compounds."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_GateWall_512.T_Icon_Shop_GateWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_GateWall_256.T_Icon_Shop_GateWall_256"),
		  TEXT("ResourceSink_GateWalls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Tilted_Walls.ResourceSink_Tilted_Walls_C"),
		  TEXT("Battered Castle Walls"),
		  TEXT("Angled and corner-battered timber fortification walls with wrought-iron buttresses."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_TiltedWall_512.T_Icon_Shop_TiltedWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_TiltedWall_256.T_Icon_Shop_TiltedWall_256"),
		  TEXT("ResourceSink_Tilted_Walls") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_WindowedWalls.ResourceSink_WindowedWalls_C"),
		  TEXT("Casement Window Walls"),
		  TEXT("Triple-mullioned and lantern-lit timber-and-plaster workshop window walls."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_WindowedWall_512.T_Icon_Shop_WindowedWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/Shop/T_Icon_Shop_WindowedWall_256.T_Icon_Shop_WindowedWall_256"),
		  TEXT("ResourceSink_WindowedWalls") },

		// Customizer Masonry Materials & Clean Copper Pipe Mk.1
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_Concrete_FoundationMaterial.ResourceSink_Customizer_Concrete_FoundationMaterial_C"),
		  TEXT("Dressed Stone Foundation Material"),
		  TEXT("Allows foundations and ramps to be finished in Dressed Stone Masonry with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"),
		  TEXT("ResourceSink_Customizer_Concrete_FoundationMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_ConcreteWallMaterial.ResourceSink_Customizer_ConcreteWallMaterial_C"),
		  TEXT("Dressed Stone Wall Material"),
		  TEXT("Allows walls and bastions to be finished in Dressed Stone Wall masonry with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"),
		  TEXT("ResourceSink_Customizer_ConcreteWallMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_TarRoofMaterial.ResourceSink_Customizer_TarRoofMaterial_C"),
		  TEXT("Thatched Straw Roof Material"),
		  TEXT("Allows roofs and gables to be re-thatched in hand-combed Golden Straw over oak rafters with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_512.T_Icon_ThatchRoof_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_256.T_Icon_ThatchRoof_2m_256"),
		  TEXT("ResourceSink_Customizer_TarRoofMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_Asphalt_FoundationMaterial.ResourceSink_Customizer_Asphalt_FoundationMaterial_C"),
		  TEXT("Basalt Cobblestone Foundation Material"),
		  TEXT("Allows foundations, ramps, and stairs to be refinished in heavy Basalt Cobblestone with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_512.T_Icon_CobbleFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_256.T_Icon_CobbleFoundation_256"),
		  TEXT("ResourceSink_Customizer_Asphalt_FoundationMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_GripMetal_FoundationMaterial.ResourceSink_Customizer_GripMetal_FoundationMaterial_C"),
		  TEXT("Riveted Iron Decking Foundation Material"),
		  TEXT("Allows foundations, ramps, and stairs to be plated in Riveted Iron Decking with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_512.T_Icon_IronDeckFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_256.T_Icon_IronDeckFoundation_256"),
		  TEXT("ResourceSink_Customizer_GripMetal_FoundationMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_PolishedConcrete_FoundationMaterial.ResourceSink_Customizer_PolishedConcrete_FoundationMaterial_C"),
		  TEXT("Burnished Marble Flagstone Material"),
		  TEXT("Allows foundations, ramps, and stairs to be honed into Burnished Marble Flagstone with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_512.T_Icon_MarbleFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_256.T_Icon_MarbleFoundation_256"),
		  TEXT("ResourceSink_Customizer_PolishedConcrete_FoundationMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_SteelWallMaterial.ResourceSink_Customizer_SteelWallMaterial_C"),
		  TEXT("Iron-Clad Bastion Wall Material"),
		  TEXT("Allows structural walls, gates, and bastions to be armored in Iron-Clad Bastion plates with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_512.T_Icon_IronBastionWall_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_256.T_Icon_IronBastionWall_256"),
		  TEXT("ResourceSink_Customizer_SteelWallMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_SteelRoofMaterial.ResourceSink_Customizer_SteelRoofMaterial_C"),
		  TEXT("Patina Copper Roof Material"),
		  TEXT("Allows roofs and corner valleys to be clad in verdigris Patina Copper standing-seam sheets with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_512.T_Icon_CopperRoof_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_256.T_Icon_CopperRoof_256"),
		  TEXT("ResourceSink_Customizer_SteelRoofMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer/ResourceSink_Customizer_GlassRoofMaterial.ResourceSink_Customizer_GlassRoofMaterial_C"),
		  TEXT("Leaded Conservatory Roof Material"),
		  TEXT("Allows roofs and gables to be glazed in crystal Leaded Conservatory skylights with the Architect's Staff."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_512.T_Icon_ConservatoryRoof_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_256.T_Icon_ConservatoryRoof_2m_256"),
		  TEXT("ResourceSink_Customizer_GlassRoofMaterial") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_NoIndicator_PipelineMK1.ResourceSink_NoIndicator_PipelineMK1_C"),
		  TEXT("Clean Copper Pipe Mk.1"),
		  TEXT("Smooth uninterrupted copper-and-brass pressure conduit rated to 300 m3/min without sight rings."),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"),
		  TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
		  TEXT("ResourceSink_NoIndicator_PipelineMK1") },

		// Full Awesome Shop Sweep Packs (Waves S1-S6)
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveyorWallMount.ResourceSink_ConveyorWallMount_C"),
		  TEXT("Timber & Iron Wall Bracket"),
		  TEXT("Wrought-iron and oak wall corbel carrying roller belts neatly along masonry facades."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallMount_512.T_Icon_ConveyorWallMount_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallMount_256.T_Icon_ConveyorWallMount_256"),
		  TEXT("ResourceSink_ConveyorWallMount") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveyorCeilingMount.ResourceSink_ConveyorCeilingMount_C"),
		  TEXT("Hanging Conveyor Cradle"),
		  TEXT("Overhead forged-iron ceiling hanger suspending roller belts beneath timber trusses and arches."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorCeilingMount_512.T_Icon_ConveyorCeilingMount_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorCeilingMount_256.T_Icon_ConveyorCeilingMount_256"),
		  TEXT("ResourceSink_ConveyorCeilingMount") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveyorWallHole.ResourceSink_ConveyorWallHole_C"),
		  TEXT("Masonry Belt Aperture"),
		  TEXT("Chamfered dressed-stone and wrought-iron wall portal sealing conveyor penetrations cleanly."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallHole_512.T_Icon_ConveyorWallHole_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallHole_256.T_Icon_ConveyorWallHole_256"),
		  TEXT("ResourceSink_ConveyorWallHole") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveyorLiftHole.ResourceSink_ConveyorLiftHole_C"),
		  TEXT("Lift Shaft Floor Hatch"),
		  TEXT("Iron-collared floor hatchways letting vertical Conveyor Lifts pierce multi-story masonry decks."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_LiftFloorHole_512.T_Icon_LiftFloorHole_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_LiftFloorHole_256.T_Icon_LiftFloorHole_256"),
		  TEXT("ResourceSink_ConveyorLiftHole") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConveyorMonitor.ResourceSink_ConveyorMonitor_C"),
		  TEXT("Brass Tally Chronometer"),
		  TEXT("Illuminated clockwork throughput gauge clocking belt speed in items per minute."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorMonitor_512.T_Icon_ConveyorMonitor_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorMonitor_256.T_Icon_ConveyorMonitor_256"),
		  TEXT("ResourceSink_ConveyorMonitor") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_PipelineWallAttachments.ResourceSink_PipelineWallAttachments_C"),
		  TEXT("Pipe Wall Brackets & Wall Gland"),
		  TEXT("Matching wall pipe corbels and brass-seated wall apertures for tidy stone boiler rooms."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_PipeWallSupport_512.T_Icon_PipeWallSupport_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_PipeWallSupport_256.T_Icon_PipeWallSupport_256"),
		  TEXT("ResourceSink_PipelineWallAttachments") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_PipelineFloorHole.ResourceSink_PipelineFloorHole_C"),
		  TEXT("Copper Pipe Floor Collar"),
		  TEXT("Brass-flanged floor bushings routing vertical copper conduits seamlessly across stone floors."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_PipeFloorHole_512.T_Icon_PipeFloorHole_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_PipeFloorHole_256.T_Icon_PipeFloorHole_256"),
		  TEXT("ResourceSink_PipelineFloorHole") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_HyperTubeWallAttachements.ResourceSink_HyperTubeWallAttachements_C"),
		  TEXT("Aether Tube Wall Mounts"),
		  TEXT("Cantilevered wrought-iron cradles and gilded wall rings guiding Pneumatic Tubes across walls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TubeWallSupport_512.T_Icon_TubeWallSupport_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TubeWallSupport_256.T_Icon_TubeWallSupport_256"),
		  TEXT("ResourceSink_HyperTubeWallAttachements") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_HyperTubeFloorHole.ResourceSink_HyperTubeFloorHole_C"),
		  TEXT("Aether Tube Floor Seal"),
		  TEXT("Brass-bound basalt deck glands letting Pneumatic Tubes plunge cleanly through floors."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TubeFloorHole_512.T_Icon_TubeFloorHole_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TubeFloorHole_256.T_Icon_TubeFloorHole_256"),
		  TEXT("ResourceSink_HyperTubeFloorHole") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_WallPowerPoles.ResourceSink_WallPowerPoles_C"),
		  TEXT("Wall Conduit Sconces Mk.1"),
		  TEXT("Single and twin-sided iron-and-amber wall insulators keeping grid wiring neat on walls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk1_512.T_Icon_WallConduitSconce_Mk1_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk1_256.T_Icon_WallConduitSconce_Mk1_256"),
		  TEXT("ResourceSink_WallPowerPoles") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_WallPowerPolesMK2.ResourceSink_WallPowerPolesMK2_C"),
		  TEXT("Brass Conduit Sconces Mk.2"),
		  TEXT("Seven-lead Azure-Quartz brass wall sconces in single and double-sided configurations."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk2_512.T_Icon_WallConduitSconce_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk2_256.T_Icon_WallConduitSconce_Mk2_256"),
		  TEXT("ResourceSink_WallPowerPolesMK2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_WallPowerPolesMK3.ResourceSink_WallPowerPolesMK3_C"),
		  TEXT("Sun-Gold Conduit Sconces Mk.3"),
		  TEXT("Ten-lead gilded Sun-Gold wall sconces for high-capacity citadel workshops."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk3_512.T_Icon_WallConduitSconce_Mk3_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk3_256.T_Icon_WallConduitSconce_Mk3_256"),
		  TEXT("ResourceSink_WallPowerPolesMK3") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StackableShelf.ResourceSink_StackableShelf_C"),
		  TEXT("Oak Workshop Rack"),
		  TEXT("Stackable oak-and-iron workshop shelving bay organizing guild reagent chests and tools."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WorkshopShelf_512.T_Icon_WorkshopShelf_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WorkshopShelf_256.T_Icon_WorkshopShelf_256"),
		  TEXT("ResourceSink_StackableShelf") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_MedicalBoxSkin.ResourceSink_MedicalBoxSkin_C"),
		  TEXT("Apothecary Supply Chest"),
		  TEXT("Emerald-crested oak curatives chest for herbal tonics and field bandages."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ApothecaryChest_512.T_Icon_ApothecaryChest_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ApothecaryChest_256.T_Icon_ApothecaryChest_256"),
		  TEXT("ResourceSink_MedicalBoxSkin") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_HazardBoxSkin.ResourceSink_HazardBoxSkin_C"),
		  TEXT("Alchemist's Reagent Chest"),
		  TEXT("Sun-Gold clasped ironwood coffer for volatile charges and powder flasks."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_AlchemistChest_512.T_Icon_AlchemistChest_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_AlchemistChest_256.T_Icon_AlchemistChest_256"),
		  TEXT("ResourceSink_HazardBoxSkin") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_VentilationBundle.ResourceSink_VentilationBundle_C"),
		  TEXT("Timber Draft Wheel & Louvres"),
		  TEXT("Belt-driven oak blower fans and riveted iron louver grates ventilating enclosed forges."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberDraftWheel_512.T_Icon_TimberDraftWheel_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberDraftWheel_256.T_Icon_TimberDraftWheel_256"),
		  TEXT("ResourceSink_VentilationBundle") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StreetLight.ResourceSink_StreetLight_C"),
		  TEXT("Wrought-Iron Street Lantern"),
		  TEXT("Crooked wrought-iron lamp standard illuminating cobbled courtyards and coach roads."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StreetLantern_512.T_Icon_StreetLantern_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StreetLantern_256.T_Icon_StreetLantern_256"),
		  TEXT("ResourceSink_StreetLight") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_CeilingLight.ResourceSink_CeilingLight_C"),
		  TEXT("Hall Brass Chandelier"),
		  TEXT("Suspended wrought-iron and brass pendant fixture brightening high workshop vaults."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_HallChandelier_512.T_Icon_HallChandelier_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_HallChandelier_256.T_Icon_HallChandelier_256"),
		  TEXT("ResourceSink_CeilingLight") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_LightTower.ResourceSink_LightTower_C"),
		  TEXT("Watchtower & Wall Beacons"),
		  TEXT("Mast-mounted and wall-bracketed twin beacon lanterns sweeping quarries and keep walls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconMast_512.T_Icon_BeaconMast_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconMast_256.T_Icon_BeaconMast_256"),
		  TEXT("ResourceSink_LightTower") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_LightControlPanel.ResourceSink_LightControlPanel_C"),
		  TEXT("Lantern Dimming Switchboard"),
		  TEXT("Brass-dial switchboard controlling intensity, warmth, and dusk schedules across light banks."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_LanternSwitchboard_512.T_Icon_LanternSwitchboard_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_LanternSwitchboard_256.T_Icon_LanternSwitchboard_256"),
		  TEXT("ResourceSink_LightControlPanel") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Catwalks.ResourceSink_Catwalks_C"),
		  TEXT("Wrought-Iron Catwalk Set"),
		  TEXT("Elevated oak-decked wrought-iron inspection galleries, corners, junctions, ramps, and stairs."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronCatwalk_Straight_512.T_Icon_IronCatwalk_Straight_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronCatwalk_Straight_256.T_Icon_IronCatwalk_Straight_256"),
		  TEXT("ResourceSink_Catwalks") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_PersonnelElevator.ResourceSink_PersonnelElevator_C"),
		  TEXT("Clockwork Personnel Elevator"),
		  TEXT("Tall stone shaftway, mahogany passenger cabin, and landing vestibules linking multi-story halls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkElevator_512.T_Icon_ClockworkElevator_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkElevator_256.T_Icon_ClockworkElevator_256"),
		  TEXT("ResourceSink_PersonnelElevator") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Fences.ResourceSink_Fences_C"),
		  TEXT("Canvas Palisades & Picket Fences"),
		  TEXT("Wind-breaking canvas workyard screens and spike-topped wrought-iron palisade sections."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberPalisade_Canvas_512.T_Icon_TimberPalisade_Canvas_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberPalisade_Canvas_256.T_Icon_TimberPalisade_Canvas_256"),
		  TEXT("ResourceSink_Fences") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryRailing.ResourceSink_FactoryRailing_C"),
		  TEXT("Wrought-Iron Guard Railings"),
		  TEXT("Oak-capped wrought-iron balustrades keeping engineers steady on elevated foundation ledges."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Railing_WroughtIron_512.T_Icon_Railing_WroughtIron_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Railing_WroughtIron_256.T_Icon_Railing_WroughtIron_256"),
		  TEXT("ResourceSink_FactoryRailing") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		  TEXT("Timber & Iron Fencing"),
		  TEXT("Traditional pegged oak rail fences framing paths and courtyard machinery."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Fence_WoodIron_512.T_Icon_Fence_WoodIron_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Fence_WoodIron_256.T_Icon_Fence_WoodIron_256"),
		  TEXT("ResourceSink_FactoryFence") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryBarrier.ResourceSink_FactoryBarrier_C"),
		  TEXT("Carved Stone Coachway Barriers"),
		  TEXT("Ashlar traffic barriers and brass-capped corner bollards protecting depot yards."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneRoadBarrier_512.T_Icon_StoneRoadBarrier_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneRoadBarrier_256.T_Icon_StoneRoadBarrier_256"),
		  TEXT("ResourceSink_FactoryBarrier") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryBarrier2.ResourceSink_FactoryBarrier2_C"),
		  TEXT("Keep Parapets & Battlements"),
		  TEXT("Low dressed-stone terrace parapets and tall iron-capped fortress battlements."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TallBattlementBarrier_512.T_Icon_TallBattlementBarrier_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TallBattlementBarrier_256.T_Icon_TallBattlementBarrier_256"),
		  TEXT("ResourceSink_FactoryBarrier2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FrameworkFoundations.ResourceSink_FrameworkFoundations_C"),
		  TEXT("Lattice Scaffolding & Skylights"),
		  TEXT("Open-grid joist floors, 4m braced lattice bays, truss ramps, and leaded skylight foundations."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_FrameFoundation_4m_512.T_Icon_FrameFoundation_4m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_FrameFoundation_4m_256.T_Icon_FrameFoundation_4m_256"),
		  TEXT("ResourceSink_FrameworkFoundations") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FoudationPillar.ResourceSink_FoudationPillar_C"),
		  TEXT("Forged Iron Pillar Set"),
		  TEXT("Grand 4m & 2m flanged wrought-iron columns, castle-brick bases, and corbel capitals."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Iron_512.T_Icon_Pillar_Iron_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Iron_256.T_Icon_Pillar_Iron_256"),
		  TEXT("ResourceSink_FoudationPillar") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_ConcretePillarSet.ResourceSink_ConcretePillarSet_C"),
		  TEXT("Ashlar Stone Pillar Set"),
		  TEXT("Monumental dressed-limestone piers banded in brass over heavy castle-brick socles."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Stone_512.T_Icon_Pillar_Stone_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Stone_256.T_Icon_Pillar_Stone_256"),
		  TEXT("ResourceSink_ConcretePillarSet") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FramePillarSet.ResourceSink_FramePillarSet_C"),
		  TEXT("Braced Lattice Pillar Set"),
		  TEXT("Open X-braced wrought-iron lattice piers with timber mid-decks in 4m and 2m gauges."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Frame_512.T_Icon_Pillar_Frame_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Frame_256.T_Icon_Pillar_Frame_256"),
		  TEXT("ResourceSink_FramePillarSet") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_BeamSet.ResourceSink_BeamSet_C"),
		  TEXT("Guild Timber & Iron Beam Pack"),
		  TEXT("Free-span forged H-iron girders, banded heavy oak timbers, plinth shoes, and joinery hubs."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_Iron_512.T_Icon_Beam_Iron_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_Iron_256.T_Icon_Beam_Iron_256"),
		  TEXT("ResourceSink_BeamSet") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_BeamSet2.ResourceSink_BeamSet2_C"),
		  TEXT("Lattice & Stone Beam Expansion"),
		  TEXT("Cut-stone lintels, open X-truss girders, heavy H-beams, and oak-inlaid cornice brackets."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_CrossTruss_512.T_Icon_Beam_CrossTruss_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_CrossTruss_256.T_Icon_Beam_CrossTruss_256"),
		  TEXT("ResourceSink_BeamSet2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_BeamSet_Cables.ResourceSink_BeamSet_Cables_C"),
		  TEXT("Suspension Chains Pack"),
		  TEXT("Single and tri-strand forged-iron suspension chains braced with brass spreader collars."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_IronChain_512.T_Icon_Beam_IronChain_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_IronChain_256.T_Icon_Beam_IronChain_256"),
		  TEXT("ResourceSink_BeamSet_Cables") },

		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Roofs_Basic.ResourceSink_Roofs_Basic_C"),
		  TEXT("Timber & Slate Roofs"),
		  TEXT("Basalt slate roofs with proud oak verges and brass gutter eaves in flat, 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_512.T_Icon_TimberRoof_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_256.T_Icon_TimberRoof_2m_256"),
		  TEXT("ResourceSink_Roofs_Basic") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Roofs_Corners.ResourceSink_Roofs_Corners_C"),
		  TEXT("Slate Hip & Valley Roof Corners"),
		  TEXT("Seamless inward valley gutters and hipped outer roof corners for complex hall gables."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_OutCorner_2m_512.T_Icon_TimberRoof_OutCorner_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_OutCorner_2m_256.T_Icon_TimberRoof_OutCorner_2m_256"),
		  TEXT("ResourceSink_Roofs_Corners") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Basic_Tar.CBG_Roofs_Basic_Tar_C"),
		  TEXT("Thatched Roofs Basic"),
		  TEXT("Hand-combed straw thatch roof slopes in flat, 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_512.T_Icon_ThatchRoof_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_256.T_Icon_ThatchRoof_2m_256"),
		  TEXT("CBG_Roofs_Basic_Tar") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Corners_Tar.CBG_Roofs_Corners_Tar_C"),
		  TEXT("Thatched Roof Corners"),
		  TEXT("Valley gutters and braided-straw hipped corners for L-shaped thatched cottages and halls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_OutCorner_2m_512.T_Icon_ThatchRoof_OutCorner_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_OutCorner_2m_256.T_Icon_ThatchRoof_OutCorner_2m_256"),
		  TEXT("CBG_Roofs_Corners_Tar") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Basic_Steel.CBG_Roofs_Basic_Steel_C"),
		  TEXT("Patina Copper Roofs Basic"),
		  TEXT("Standing-seam verdigris copper roof slopes in flat, 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_512.T_Icon_CopperRoof_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_256.T_Icon_CopperRoof_256"),
		  TEXT("CBG_Roofs_Basic_Steel") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Corners_Steel.CBG_Roofs_Corners_Steel_C"),
		  TEXT("Patina Copper Roof Corners"),
		  TEXT("Soldered copper valley gutters and crimped standing-seam hip corners."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_512.T_Icon_CopperRoof_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_256.T_Icon_CopperRoof_256"),
		  TEXT("CBG_Roofs_Corners_Steel") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Basic_Glass.CBG_Roofs_Basic_Glass_C"),
		  TEXT("Leaded Conservatory Roofs Basic"),
		  TEXT("Overhead wrought-iron skylight conservatory bays in flat, 1m, 2m, and 4m pitches."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_512.T_Icon_ConservatoryRoof_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_256.T_Icon_ConservatoryRoof_2m_256"),
		  TEXT("CBG_Roofs_Basic_Glass") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Roofs_Corners_Glass.CBG_Roofs_Corners_Glass_C"),
		  TEXT("Leaded Conservatory Roof Corners"),
		  TEXT("Glazed iron-mullion valley and pavilion hip corners for bright glasshouse halls."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_OutCorner_2m_512.T_Icon_ConservatoryRoof_OutCorner_2m_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_OutCorner_2m_256.T_Icon_ConservatoryRoof_OutCorner_2m_256"),
		  TEXT("CBG_Roofs_Corners_Glass") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Foundations_Asphalt.CBG_Foundations_Asphalt_C"),
		  TEXT("Basalt Cobblestone Foundations & Ramps"),
		  TEXT("Heavy dark basalt cobble decks and graded ramps with wrought-iron straps."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_512.T_Icon_CobbleFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_256.T_Icon_CobbleFoundation_256"),
		  TEXT("CBG_Foundations_Asphalt") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Foundations_Metal.CBG_Foundations_Metal_C"),
		  TEXT("Riveted Iron Decking Foundations & Ramps"),
		  TEXT("Diamond-tread forged iron deck platforms and heavy structural ramps."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_512.T_Icon_IronDeckFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_256.T_Icon_IronDeckFoundation_256"),
		  TEXT("CBG_Foundations_Metal") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Foundations_Coated.CBG_Foundations_Coated_C"),
		  TEXT("Burnished Marble Foundations & Ramps"),
		  TEXT("Honed palace marble flagstone platforms and brass-inlaid approach ramps."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_512.T_Icon_MarbleFoundation_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_256.T_Icon_MarbleFoundation_256"),
		  TEXT("CBG_Foundations_Coated") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Steel_Walls_Basic.CBG_Steel_Walls_Basic_C"),
		  TEXT("Basic Iron-Clad Bastion Walls"),
		  TEXT("Lap-riveted wrought-iron bastion armor walls reinforced with forged pilasters."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_512.T_Icon_IronBastionWall_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_256.T_Icon_IronBastionWall_256"),
		  TEXT("CBG_Steel_Walls_Basic") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_BillboardSigns.ResourceSink_BillboardSigns_C"),
		  TEXT("Grand Guild Hoardings"),
		  TEXT("Massive 8x4m and 16x8m carved mahogany guild hoardings with brass corner escutcheons."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignBillboardFrame_512.T_Icon_SignBillboardFrame_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignBillboardFrame_256.T_Icon_SignBillboardFrame_256"),
		  TEXT("ResourceSink_BillboardSigns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_DisplaySigns.ResourceSink_DisplaySigns_C"),
		  TEXT("Guild Signboards & Crests"),
		  TEXT("Medium, portrait, and square carved mahogany heraldic signboards on brass pole clamps."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignDisplayFrame_512.T_Icon_SignDisplayFrame_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignDisplayFrame_256.T_Icon_SignDisplayFrame_256"),
		  TEXT("ResourceSink_DisplaySigns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_LabelSigns.ResourceSink_LabelSigns_C"),
		  TEXT("Mahogany Label Plaques"),
		  TEXT("Compact shelf and workshop mahogany nameplates in standard, wide, and frieze lengths."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignLabelFrame_512.T_Icon_SignLabelFrame_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SignLabelFrame_256.T_Icon_SignLabelFrame_256"),
		  TEXT("ResourceSink_LabelSigns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_NoIndicator_PipelineMK2.ResourceSink_NoIndicator_PipelineMK2_C"),
		  TEXT("Clean Mithril Pipe Mk.2"),
		  TEXT("Seamless mithril-banded high-pressure pipes rated to 600 m3/min without sight rings."),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_512.T_Icon_MithrilPipe_Mk2_512"),
		  TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_256.T_Icon_MithrilPipe_Mk2_256"),
		  TEXT("ResourceSink_NoIndicator_PipelineMK2") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Ladders.ResourceSink_Ladders_C"),
		  TEXT("Guild Iron Ladders"),
		  TEXT("Stackable wrought-iron climbing ladders reaching lofty tower galleries and roof peaks."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Ladder_512.T_Icon_Ladder_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Ladder_256.T_Icon_Ladder_256"),
		  TEXT("ResourceSink_Ladders") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Walkways.ResourceSink_Walkways_C"),
		  TEXT("Timber & Iron Walkways"),
		  TEXT("Modular oak-and-iron inspection catwalks, corners, ramps, and stairs spanning tall workshop bays."),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Straight_512.T_Icon_Walkway_Straight_512"),
		  TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Straight_256.T_Icon_Walkway_Straight_256"),
		  TEXT("ResourceSink_Walkways") },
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
		GPatchedSchematics.Add(SchemCDO);

#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			ApplySchematicIcons(SchemCDO, Pack.BigIconPath, Pack.SmallIconPath, FVector2f(256.0f, 256.0f), Pack.Label);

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
						auto IsFantisIconObjPath = [](const UObject* Obj) -> bool
						{
							if (!IsValid(Obj))
							{
								return false;
							}
							const FString Path = Obj->GetPathName();
							return Path.StartsWith(TEXT("/FantisFactoryIcons/"))
								|| Path.StartsWith(TEXT("/FantisFactoryMedia/"))
								|| Path.StartsWith(TEXT("/FantisFactory/"));
						};
						if (IsFantisIconObjPath(ExistingBig) || IsFantisIconObjPath(ExistingSmall))
						{
							continue;
						}
						if (UFGItemDescriptor* ProdCDO = Cast<UFGItemDescriptor>(Prod.ItemClass->GetDefaultObject()))
						{
							FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
								ProdCDO,
								Pack.SmallIconPath ? FString(Pack.SmallIconPath) : FString(),
								Pack.BigIconPath ? FString(Pack.BigIconPath) : FString(),
								Pack.Label ? FString(Pack.Label) : FString(TEXT("ShopPackProd")));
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
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier3/ResourceSink_BlackPowder.ResourceSink_BlackPowder_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier4/ResourceSink_CompactedCoal.ResourceSink_CompactedCoal_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier4/ResourceSink_EncasedIndustrialBeam.ResourceSink_EncasedIndustrialBeam_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier4/ResourceSink_Stator.ResourceSink_Stator_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_HeavyModularFrame.ResourceSink_HeavyModularFrame_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_Computer.ResourceSink_Computer_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_CircuitBoard.ResourceSink_CircuitBoard_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_CrystalOscillator.ResourceSink_CrystalOscillator_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_Motor.ResourceSink_Motor_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_Silica.ResourceSink_Silica_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier1/ResourceSink_QuartzCrystal.ResourceSink_QuartzCrystal_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_AILimiter.ResourceSink_AILimiter_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_Fabric.ResourceSink_Fabric_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier2/ResourceSink_Quickwire.ResourceSink_Quickwire_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_AmmoPack.ResourceSink_AmmoPack_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_Explosives.ResourceSink_Explosives_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_GasFilters.ResourceSink_GasFilters_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_HealthPack.ResourceSink_HealthPack_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_NobeliskGas.ResourceSink_NobeliskGas_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_NobeliskPulse.ResourceSink_NobeliskPulse_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RebarShatter.ResourceSink_RebarShatter_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RebarStun.ResourceSink_RebarStun_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/ResourceSink_Purchasable_HardDrive.ResourceSink_Purchasable_HardDrive_C"),
		// Tier 5 & Tier 5 MAM AWESOME Shop Part Packs
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_EmptyCanister.ResourceSink_EmptyCanister_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_HighSpeedConnector.ResourceSink_HighSpeedConnector_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_PetroleumCoke.ResourceSink_PetroleumCoke_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_Plastic.ResourceSink_Plastic_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_Rubber.ResourceSink_Rubber_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier5/ResourceSink_SmokelessPowder.ResourceSink_SmokelessPowder_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_PackagedBiofuel.ResourceSink_PackagedBiofuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_PackagedFuel.ResourceSink_PackagedFuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_PackagedTurboFuel.ResourceSink_PackagedTurboFuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier6/ResourceSink_PolymerResin.ResourceSink_PolymerResin_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_AdvancedAmmoPack.ResourceSink_AdvancedAmmoPack_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_NobeliskCluster.ResourceSink_NobeliskCluster_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RebarExplosive.ResourceSink_RebarExplosive_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RifleAmmoHoming.ResourceSink_RifleAmmoHoming_C"),
		// Tier 7 & Tier 8 AWESOME Shop Part Packs
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_AlcladSheet.ResourceSink_AlcladSheet_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_AluminumCasing.ResourceSink_AluminumCasing_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_Battery.ResourceSink_Battery_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_HeatSink.ResourceSink_HeatSink_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_RadioControlUnit.ResourceSink_RadioControlUnit_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_SuperComputer.ResourceSink_SuperComputer_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier7/ResourceSink_TurboMotor.ResourceSink_TurboMotor_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_CoolingSystem.ResourceSink_CoolingSystem_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_CopperPowder.ResourceSink_CopperPowder_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_ElectromagneticControlRod.ResourceSink_ElectromagneticControlRod_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_EmptyFluidTank.ResourceSink_EmptyFluidTank_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_FusedModularFrame.ResourceSink_FusedModularFrame_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier8/ResourceSink_PressureConversionCube.ResourceSink_PressureConversionCube_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_FicsiteTrigon.ResourceSink_FicsiteTrigon_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_NeuralQuantumProcessor.ResourceSink_NeuralQuantumProcessor_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_RocketFuel.ResourceSink_RocketFuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_IonizedFuel.ResourceSink_IonizedFuel_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_SuperPositionOscillator.ResourceSink_SuperPositionOscillator_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_SyntheticPowerShard.ResourceSink_SyntheticPowerShard_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Tier9/ResourceSink_TimeCrystal.ResourceSink_TimeCrystal_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RadiationFilters.ResourceSink_RadiationFilters_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_RifleAmmoTurbo.ResourceSink_RifleAmmoTurbo_C"),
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

	struct FShopNoveltyTextSpec
	{
		const TCHAR* SchematicPath;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
		const TCHAR* BigIconPath = nullptr;
		const TCHAR* SmallIconPath = nullptr;
	};
	static const FShopNoveltyTextSpec kShopNoveltyTexts[] = {
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryCart.ResourceSink_FactoryCart_C"),
		  TEXT("Clockwork Automaton & Waystation"),
		  TEXT("A brass-and-copper wind-up guild automaton on four spoked clockwork wheels with a quilted leather piggyback saddle, plus its compact 0 MW Clockwork Automaton Waystation for indoor courier logistics."),
		  TEXT("Shop_FactoryCart"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_512.T_Icon_ClockworkAutomaton_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton_256.T_Icon_ClockworkAutomaton_256") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GoldenCart.ResourceSink_GoldenCart_C"),
		  TEXT("Gilded Clockwork Automaton"),
		  TEXT("How did you accumulate this many Guild Writs? Regardless, Grand Artificer, you have earned this Sun-Gold-plated clockwork automaton."),
		  TEXT("Shop_GoldenCart"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton_512.T_Icon_GildedAutomaton_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton_256.T_Icon_GildedAutomaton_256") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_CyberWagon.ResourceSink_CyberWagon_C"),
		  TEXT("Guild Timber Wagon"),
		  TEXT("A sturdy oak-and-canvas guild freight wagon on four tall iron-rimmed spoked wheels, outfitted with a massive 48-slot cargo bed equal to an Industrial Storage Container."),
		  TEXT("Shop_CyberWagon"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_512.T_Icon_GuildTimberWagon_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_256.T_Icon_GuildTimberWagon_256") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_CyberWagon_Unlock.ResourceSink_CyberWagon_Unlock_C"),
		  TEXT("Guild Timber Wagon available in the Guild Shop"),
		  TEXT("Unlocks the Guild Timber Wagon schematic for purchase in the Guild Shop."),
		  TEXT("Shop_CyberWagon_Unlock"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_512.T_Icon_GuildTimberWagon_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon_256.T_Icon_GuildTimberWagon_256") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Parts/Equipment/ResourceSink_CoffeeCup.ResourceSink_CoffeeCup_C"),
		  TEXT("Guild Artificer's Tankard"),
		  TEXT("Worried about fatigue interrupting your workshop craft? The Guild proudly supplies its artificers with a hearty pewter tankard worthy of the forge."),
		  TEXT("Shop_CoffeeCup") },
		{ TEXT("/Game/FactoryGame/Schematics/Tapes/Schematic_AbsoluteFicsit.Schematic_AbsoluteFicsit_C"),
		  TEXT("Guild Anthem Soundbox Scroll"),
		  TEXT("The finest guild march across the realm.\n\nSoundbox Scrolls are automatically added to the Bardic Soundbox when obtained."),
		  TEXT("Shop_Tape_AbsoluteGuild") },
		{ TEXT("/Game/FactoryGame/Schematics/Tapes/Schematic_Ficsday2025.Schematic_Ficsday2025_C"),
		  TEXT("Guild Anniversary Soundbox Scroll"),
		  TEXT("Commemorative festive compositions celebrating the founding of Elderglen's Guild.\n\nSoundbox Scrolls are automatically added to the Bardic Soundbox when obtained."),
		  TEXT("Shop_Tape_GuildAnniversary") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Checkmark.ResourceSink_Checkmark_C"),
		  TEXT("Guildmaster's Seal"),
		  TEXT("A gleaming brass-and-enamel Quartermaster emblem signifying exemplary guild craftsmanship."),
		  TEXT("Shop_Checkmark") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GoldenCup.ResourceSink_GoldenCup_C"),
		  TEXT("'Grand Artificer of the Realm' Chalice"),
		  TEXT("Heavy gilded goblet commemorating full mastery of Elderglen's guild workshops and the Spire of Ascension."),
		  TEXT("Shop_GoldenCup") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueBronzePioneer.ResourceSink_StatueBronzePioneer_C"),
		  TEXT("Adequate Artificing Trophy"),
		  TEXT("Cast bronze Guild Artificer trophy honoring steady workshop production across the frontier."),
		  TEXT("Shop_StatueBronze") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueSilverPioneer.ResourceSink_StatueSilverPioneer_C"),
		  TEXT("Pretty Good Artificing Trophy"),
		  TEXT("Show your mastery of mechanical logistics with this finely chased silver Guild Artificer statue."),
		  TEXT("Shop_StatueSilver") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueGoldPioneer.ResourceSink_StatueGoldPioneer_C"),
		  TEXT("Exemplary Artificing Trophy"),
		  TEXT("Lustrous Sun-Gold statuette honoring peerless guild engineering and unflagging workshop craft."),
		  TEXT("Shop_StatueGold") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueLizardDoggo.ResourceSink_StatueLizardDoggo_C"),
		  TEXT("Lizard Doggo Trophy"),
		  TEXT("Fond of Elderglen's playful Lizard Doggos without the berry upkeep? Commission a gilded bronze keepsake today."),
		  TEXT("Shop_StatueDoggo") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Statue_Hoggo.ResourceSink_Statue_Hoggo_C"),
		  TEXT("Silver Boar Trophy"),
		  TEXT("Hefty chased-silver trophy capturing the charging stance of Elderglen's wild tusked hogs."),
		  TEXT("Shop_StatueHog") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueSpaceGiraffe.ResourceSink_StatueSpaceGiraffe_C"),
		  TEXT("Tall Strider Trophy"),
		  TEXT("Tall bronze keepsake honoring Elderglen's famously awkward yet oddly endearing towering stilt-strider."),
		  TEXT("Shop_StatueGiraffe") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StatueGoldenNut.ResourceSink_StatueGoldenNut_C"),
		  TEXT("Golden Beryl Nut"),
		  TEXT("It is a solid gilded Beryl Nut. It shines brilliantly and its writ cost is wholly justified. Display it with pride."),
		  TEXT("Shop_StatueGoldenNut") },
	};
	for (const FShopNoveltyTextSpec& Nov : kShopNoveltyTexts)
	{
		if (UClass* SchemClass = LoadGenericClass(Nov.SchematicPath, UFGSchematic::StaticClass(), Nov.Label))
		{
			if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
			{
				SchemCDO->mDisplayName = FText::FromString(Nov.DisplayName);
				SchemCDO->mDescription = FText::FromString(Nov.Description);
				GPatchedSchematics.Add(SchemCDO);
#if !UE_SERVER
				if (!IsRunningDedicatedServer() && Nov.BigIconPath && Nov.SmallIconPath)
				{
					FFantisIconPatcher::RegisterAndApplySchematicIcons(
						SchemCDO,
						Nov.BigIconPath,
						Nov.SmallIconPath,
						FVector2f(256.0f, 256.0f),
						Nov.Label);
				}
#endif
			}
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		int32 ShopPackIconsPatched = 0;
		for (const FAwesomeShopIconSpec& ShopIcon : kFantisAwesomeShopIcons)
		{
			if (UClass* SchemClass = LoadGenericClass(ShopIcon.SchematicPath, UFGSchematic::StaticClass(), ShopIcon.Label))
			{
				if (UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject()))
				{
					if (FFantisIconPatcher::RegisterAndApplySchematicIcons(
						SchemCDO,
						ShopIcon.BigIconPath,
						ShopIcon.SmallIconPath,
						FVector2f(256.0f, 256.0f),
						ShopIcon.Label))
					{
						++ShopPackIconsPatched;
					}
				}
			}
		}
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisProgressionPatcher: Patched %d/%d AWESOME Shop pack & Customizer schematic icons."),
			ShopPackIconsPatched,
			static_cast<int32>(UE_ARRAY_COUNT(kFantisAwesomeShopIcons)));
	}
#endif

	// Populate all 4 Quartermaster Stall mixtape schematics (Tape 1 free; Tapes 2-4 cost 2 Guild Coupons each).
	// Note: Leave ResourceSink_Boombox_C->mUnlocks untouched so the Boombox remains repeatable in the shop.
	{
		static const TCHAR* kDescCouponPath = TEXT("/Game/FactoryGame/Resource/Parts/ResourceSinkCoupon/Desc_ResourceSinkCoupon.Desc_ResourceSinkCoupon_C");
		const TSubclassOf<UFGItemDescriptor> CouponClass = LoadItemDescriptor(kDescCouponPath, TEXT("Shop_Mixtapes_Coupon"));
		UClass* BoomboxSchemClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Boombox.ResourceSink_Boombox_C"),
			UFGSchematic::StaticClass(),
			TEXT("Shop_Boombox_CategoryRef"));
		const UFGSchematic* BoomboxCatRefCDO = BoomboxSchemClass ? Cast<UFGSchematic>(BoomboxSchemClass->GetDefaultObject()) : nullptr;
		UClass* BoomboxCat = LoadGenericClass(
			TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Boombox.SC_RSS_Boombox_C"),
			UFGSchematicCategory::StaticClass(),
			TEXT("Shop_Mixtapes_BoomboxCat"));
		UClass* EquipCat = LoadGenericClass(
			TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment.SC_RSS_Equipment_C"),
			UFGSchematicCategory::StaticClass(),
			TEXT("Shop_Mixtapes_EquipCat"));
		UClass* EquipSub = LoadGenericClass(
			TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Equipment2.SC_RSS_Equipment2_C"),
			UFGSchematicCategory::StaticClass(),
			TEXT("Shop_Mixtapes_EquipSub"));

		struct FShopMixtapeConfig
		{
			UClass* SchematicClass;
			UClass* TapeClass;
			int32 CouponCost;
			const TCHAR* IconPath;
			const TCHAR* Label;
		};
		const FShopMixtapeConfig kShopMixtapes[] = {
			{
				USchematic_FF_Shop_MedievalMixtape::StaticClass(),
				UTape_FF_MedievalMixtape::StaticClass(),
				0,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon"),
				TEXT("Shop_MedievalMixtape")
			},
			{
				USchematic_FF_Shop_HearthTavernTape::StaticClass(),
				UTape_FF_HearthTavern::StaticClass(),
				2,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_HearthTavern_Icon.T_FF_Tape_HearthTavern_Icon"),
				TEXT("Shop_HearthTavernTape")
			},
			{
				USchematic_FF_Shop_ClockworkBrassTape::StaticClass(),
				UTape_FF_ClockworkBrass::StaticClass(),
				2,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ClockworkBrass_Icon.T_FF_Tape_ClockworkBrass_Icon"),
				TEXT("Shop_ClockworkBrassTape")
			},
			{
				USchematic_FF_Shop_ArcaneSanctumTape::StaticClass(),
				UTape_FF_ArcaneSanctum::StaticClass(),
				2,
				TEXT("/FantisFactoryMedia/Audio/Boombox/T_FF_Tape_ArcaneSanctum_Icon.T_FF_Tape_ArcaneSanctum_Icon"),
				TEXT("Shop_ArcaneSanctumTape")
			},
		};

		for (const FShopMixtapeConfig& Cfg : kShopMixtapes)
		{
			UFGSchematic* TapeShopCDO = Cfg.SchematicClass ? Cast<UFGSchematic>(Cfg.SchematicClass->GetDefaultObject()) : nullptr;
			if (!TapeShopCDO || !Cfg.TapeClass)
			{
				continue;
			}
			TapeShopCDO->mType = ESchematicType::EST_ResourceSink;
			TapeShopCDO->mCost.Empty();
			if (CouponClass)
			{
				TapeShopCDO->mCost = { FItemAmount(CouponClass, Cfg.CouponCost) };
			}
			TapeShopCDO->mTechTier = 0;

			if (BoomboxCatRefCDO)
			{
				TapeShopCDO->mSchematicCategory = BoomboxCatRefCDO->mSchematicCategory;
				TapeShopCDO->mSubCategories = BoomboxCatRefCDO->mSubCategories;
			}
			if (BoomboxCat)
			{
				TapeShopCDO->mSubCategories.AddUnique(BoomboxCat);
			}
			if (TapeShopCDO->mSubCategories.Num() == 0)
			{
				if (!TapeShopCDO->mSchematicCategory && EquipCat)
				{
					TapeShopCDO->mSchematicCategory = EquipCat;
				}
				if (EquipSub)
				{
					TapeShopCDO->mSubCategories.AddUnique(EquipSub);
				}
			}

			bool bHasTapeUnlock = false;
			for (const TObjectPtr<UFGUnlock>& Unlock : TapeShopCDO->mUnlocks)
			{
				if (const UFGUnlockTape* TapeUnlock = Cast<UFGUnlockTape>(Unlock.Get()))
				{
					if (TapeUnlock->mTapeUnlocks.Contains(Cfg.TapeClass))
					{
						bHasTapeUnlock = true;
						break;
					}
				}
			}
			if (!bHasTapeUnlock)
			{
				UFGUnlockTape* TapeUnlock = NewObject<UFGUnlockTape>(TapeShopCDO);
				if (IsValid(TapeUnlock))
				{
					TapeUnlock->mTapeUnlocks.AddUnique(Cfg.TapeClass);
					FFantisFactoryModule::KeepAssetAlive(TapeUnlock);
					TapeShopCDO->mUnlocks.Add(TapeUnlock);
				}
			}

#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				ApplySchematicIcons(
					TapeShopCDO,
					Cfg.IconPath,
					Cfg.IconPath,
					FVector2f(256.0f, 256.0f),
					Cfg.Label);
			}
#endif

			FFantisFactoryModule::KeepAssetAlive(TapeShopCDO);
		}

		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisProgressionPatcher: Configured 4 Quartermaster Stall Soundbox mixtape schematics (1 free + 3 Guild Coupon packs)."));
	}

	// Update repeatable ResourceSink_Boombox_C metadata & icon to Bardic Soundbox (leaving mUnlocks intact).
	if (UClass* BoomboxSchemCls = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_Boombox.ResourceSink_Boombox_C"),
		UFGSchematic::StaticClass(),
		TEXT("Shop_Boombox")))
	{
		if (UFGSchematic* BoomboxCDO = Cast<UFGSchematic>(BoomboxSchemCls->GetDefaultObject()))
		{
			BoomboxCDO->mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Boombox_Name", "Bardic Soundbox");
			BoomboxCDO->mDescription = NSLOCTEXT(
				"FantisFactory",
				"Shop_Boombox_Desc",
				"Boost workshop morale with the handcrafted mahogany-and-brass Bardic Soundbox! Play tavern scrolls in hand or set it down across guild courtyards.");
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				ApplySchematicIcons(
					BoomboxCDO,
					TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox_512.T_Icon_BardicBoombox_512"),
					TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox_256.T_Icon_BardicBoombox_256"),
					FVector2f(256.0f, 256.0f),
					TEXT("Shop_BardicBoombox"));
			}
#endif
		}
	}

	// Populate Quartermaster Stall schematics for Phase 3 Torches & Guild Courtyard Decor Pack
	UClass* UnlockRecipeBPCls = LoadAndKeepClass(
		TEXT("/Game/FactoryGame/Unlocks/BP_UnlockRecipe.BP_UnlockRecipe_C"),
		TEXT("Shop_UnlockRecipe"));
	auto ConfigureShopRecipePack = [&](
		UFGSchematic* SchemCDO,
		const int32 CouponCost,
		const TCHAR* CategoryTemplateSchemPath,
		const TCHAR* FallbackCatPath,
		const TCHAR* FallbackSubCatPath,
		const TCHAR* Icon512Path,
		const TCHAR* Icon256Path,
		std::initializer_list<TSubclassOf<UFGRecipe>> Recipes,
		const TCHAR* Label)
	{
		if (!IsValid(SchemCDO))
		{
			return;
		}
		SchemCDO->mType = ESchematicType::EST_ResourceSink;
		SchemCDO->mTechTier = 0;
		SchemCDO->mCost.Empty();
		static const TCHAR* kCouponDescPath = TEXT("/Game/FactoryGame/Resource/Parts/ResourceSinkCoupon/Desc_ResourceSinkCoupon.Desc_ResourceSinkCoupon_C");
		if (TSubclassOf<UFGItemDescriptor> CouponCls = LoadItemDescriptor(kCouponDescPath, Label))
		{
			SchemCDO->mCost.Add(FItemAmount(CouponCls, CouponCost));
		}

		SchemCDO->mSubCategories.Reset();
		if (UClass* TemplateCls = LoadGenericClass(CategoryTemplateSchemPath, UFGSchematic::StaticClass(), Label))
		{
			if (const UFGSchematic* TemplateCDO = Cast<UFGSchematic>(TemplateCls->GetDefaultObject()))
			{
				SchemCDO->mSchematicCategory = TemplateCDO->mSchematicCategory;
				SchemCDO->mSubCategories = TemplateCDO->mSubCategories;
			}
		}
		if (!SchemCDO->mSchematicCategory && FallbackCatPath)
		{
			if (UClass* CatCls = LoadGenericClass(FallbackCatPath, UFGSchematicCategory::StaticClass(), Label))
			{
				SchemCDO->mSchematicCategory = CatCls;
			}
		}
		if (SchemCDO->mSubCategories.Num() == 0 && FallbackSubCatPath)
		{
			if (UClass* SubCls = LoadGenericClass(FallbackSubCatPath, UFGSchematicCategory::StaticClass(), Label))
			{
				SchemCDO->mSubCategories.AddUnique(SubCls);
			}
		}

		UClass* UnlockCls = IsValid(UnlockRecipeBPCls) ? UnlockRecipeBPCls : UFGUnlockRecipe::StaticClass();
		UFGUnlockRecipe* UnlockObj = nullptr;
		if (SchemCDO->mUnlocks.Num() == 1 && IsValid(SchemCDO->mUnlocks[0]) && SchemCDO->mUnlocks[0]->IsA(UnlockCls))
		{
			UnlockObj = Cast<UFGUnlockRecipe>(SchemCDO->mUnlocks[0]);
		}
		else
		{
			UnlockObj = NewObject<UFGUnlockRecipe>(SchemCDO, UnlockCls);
		}
		if (IsValid(UnlockObj))
		{
			FFantisFactoryModule::KeepAssetAlive(UnlockObj);
			UnlockObj->mRecipes.Reset();
			for (const TSubclassOf<UFGRecipe>& R : Recipes)
			{
				if (R)
				{
					UnlockObj->mRecipes.AddUnique(R);
				}
			}
			SchemCDO->mUnlocks.Reset();
			SchemCDO->mUnlocks.Add(UnlockObj);
		}

#if WITH_EDITORONLY_DATA
		SchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			ApplySchematicIcons(SchemCDO, Icon512Path, Icon256Path, FVector2f(256.0f, 256.0f), Label);
		}
#endif
		FFantisFactoryModule::KeepAssetAlive(SchemCDO);
	};

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_TorchlightPack>(),
		2,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_StreetLight.ResourceSink_StreetLight_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Organization.SC_RSS_Organization_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Lighting.SC_RSS_Lighting_C"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallTorch_512.T_Icon_WallTorch_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_WallTorch_256.T_Icon_WallTorch_256"),
		{ URecipe_FF_WallTorch::StaticClass(), URecipe_FF_StandingBrazier::StaticClass() },
		TEXT("Shop_TorchlightPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_GuildDecorPack>(),
		3,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ArrivalVesselMonument_512.T_Icon_ArrivalVesselMonument_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ArrivalVesselMonument_256.T_Icon_ArrivalVesselMonument_256"),
		{
			URecipe_FF_ArrivalVesselDecor::StaticClass(),
			URecipe_FF_Prop_HayBale::StaticClass(),
			URecipe_FF_Prop_OakKegs::StaticClass(),
			URecipe_FF_Prop_GuildBanner::StaticClass(),
			URecipe_FF_Prop_CrateStack::StaticClass(),
		},
		TEXT("Shop_GuildDecorPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_TownCommonsPack>(),
		4,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_StoneWell_512.T_Icon_Prop_StoneWell_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_StoneWell_256.T_Icon_Prop_StoneWell_256"),
		{
			URecipe_FF_Prop_StoneWell::StaticClass(),
			URecipe_FF_Prop_GuildNoticeBoard::StaticClass(),
			URecipe_FF_Prop_MarketStall::StaticClass(),
			URecipe_FF_Prop_CourtyardBench::StaticClass(),
			URecipe_FF_Prop_GuildSignpost::StaticClass(),
		},
		TEXT("Shop_TownCommonsPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_QuarrySmithyPack>(),
		4,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OreStoneCart_512.T_Icon_Prop_OreStoneCart_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OreStoneCart_256.T_Icon_Prop_OreStoneCart_256"),
		{
			URecipe_FF_Prop_OreStoneCart::StaticClass(),
			URecipe_FF_Prop_AnvilQuench::StaticClass(),
			URecipe_FF_Prop_FirewoodRack::StaticClass(),
			URecipe_FF_Prop_QuarryWinch::StaticClass(),
			URecipe_FF_Prop_CoalBunker::StaticClass(),
		},
		TEXT("Shop_QuarrySmithyPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_GarrisonTrainingPack>(),
		5,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_TrainingDummy_512.T_Icon_Prop_TrainingDummy_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_TrainingDummy_256.T_Icon_Prop_TrainingDummy_256"),
		{
			URecipe_FF_Prop_TrainingDummy::StaticClass(),
			URecipe_FF_Prop_ArcheryTarget::StaticClass(),
			URecipe_FF_Prop_WeaponRack::StaticClass(),
			URecipe_FF_Prop_SentryBell::StaticClass(),
			URecipe_FF_Prop_WallShield::StaticClass(),
		},
		TEXT("Shop_GarrisonTrainingPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_DragonTrophyPack>(),
		6,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_512.T_Icon_Prop_DragonHeadTrophy_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_256.T_Icon_Prop_DragonHeadTrophy_256"),
		{
			URecipe_FF_Prop_DragonHeadTrophy::StaticClass(),
			URecipe_FF_Prop_DragonSkullPedestal::StaticClass(),
			URecipe_FF_Prop_DragonClawUrn::StaticClass(),
			URecipe_FF_Prop_SkySpyglass::StaticClass(),
			URecipe_FF_Prop_DragonTapestry::StaticClass(),
		},
		TEXT("Shop_DragonTrophyPack"));

	// Configure hidden free bonus reward schematic granted by petting the Sky Dragon
	if (USchematic_FF_Shop_DragonHeadReward* RewardCDO = GetMutableDefault<USchematic_FF_Shop_DragonHeadReward>())
	{
		RewardCDO->mType = ESchematicType::EST_Custom;
		RewardCDO->mCost.Reset();
		UClass* UnlockCls = IsValid(UnlockRecipeBPCls) ? UnlockRecipeBPCls : UFGUnlockRecipe::StaticClass();
		UFGUnlockRecipe* UnlockObj = nullptr;
		if (RewardCDO->mUnlocks.Num() == 1 && IsValid(RewardCDO->mUnlocks[0]) && RewardCDO->mUnlocks[0]->IsA(UnlockCls))
		{
			UnlockObj = Cast<UFGUnlockRecipe>(RewardCDO->mUnlocks[0]);
		}
		else
		{
			UnlockObj = NewObject<UFGUnlockRecipe>(RewardCDO, UnlockCls);
		}
		if (IsValid(UnlockObj))
		{
			FFantisFactoryModule::KeepAssetAlive(UnlockObj);
			UnlockObj->mRecipes.Reset();
			UnlockObj->mRecipes.AddUnique(URecipe_FF_Prop_DragonHeadTrophy::StaticClass());
			RewardCDO->mUnlocks.Reset();
			RewardCDO->mUnlocks.Add(UnlockObj);
		}
#if WITH_EDITORONLY_DATA
		RewardCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			ApplySchematicIcons(
				RewardCDO,
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_512.T_Icon_Prop_DragonHeadTrophy_512"),
				TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_256.T_Icon_Prop_DragonHeadTrophy_256"),
				FVector2f(256.0f, 256.0f),
				TEXT("Shop_DragonHeadReward"));
		}
#endif
		FFantisFactoryModule::KeepAssetAlive(RewardCDO);
	}

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_AlchemistSanctumPack>(),
		6,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryFence.ResourceSink_FactoryFence_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CelestialOrrery_512.T_Icon_Prop_CelestialOrrery_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CelestialOrrery_256.T_Icon_Prop_CelestialOrrery_256"),
		{
			URecipe_FF_Prop_PotionCabinet::StaticClass(),
			URecipe_FF_Prop_GrimoireLectern::StaticClass(),
			URecipe_FF_Prop_CelestialOrrery::StaticClass(),
			URecipe_FF_Prop_ArcaneCrystalPlinth::StaticClass(),
			URecipe_FF_Prop_AlchemicalCauldron::StaticClass(),
		},
		TEXT("Shop_AlchemistSanctumPack"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_MedievalAutomaton>(),
		10,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryCart.ResourceSink_FactoryCart_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Vehicles.SC_RSS_Vehicles_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Vehicles.SC_RSS_Vehicles_C"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MedievalAutomaton_512.T_Icon_MedievalAutomaton_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MedievalAutomaton_256.T_Icon_MedievalAutomaton_256"),
		{
			URecipe_FF_MedievalAutomaton::StaticClass(),
			URecipe_FF_AutomatonWaystation::StaticClass(),
		},
		TEXT("Shop_MedievalAutomaton"));

	ConfigureShopRecipePack(
		GetMutableDefault<USchematic_FF_Shop_FortressDrawbridges>(),
		4,
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GateWalls.ResourceSink_GateWalls_C"),
		TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Architecture.SC_RSS_Architecture_C"),
		nullptr,
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneDrawbridge_512.T_Icon_StoneDrawbridge_512"),
		TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_StoneDrawbridge_256.T_Icon_StoneDrawbridge_256"),
		{
			URecipe_FF_WoodDrawbridge::StaticClass(),
			URecipe_FF_StoneDrawbridge::StaticClass(),
		},
		TEXT("Shop_FortressDrawbridges"));

#if !UE_SERVER
	PatchAwesomeShopWidgetChrome();
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Applied AWESOME Shop overhaul (Categories=%d, Packs=%d, SyncedParts=%d)."),
		static_cast<int32>(UE_ARRAY_COUNT(kCategorySpecs)),
		static_cast<int32>(UE_ARRAY_COUNT(kShopPacks)),
		SyncedParts);
}

void FFantisProgressionPatcher::ApplyCustomizerPhase4Overrides()
{
	// A. Customizer UI Categories & Subcategories (keep native tab/folder icons when IconPath == nullptr)
	struct FCustomizerCategorySpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* Label;
	};
	static const FCustomizerCategorySpec kCustomizerCategories[] = {
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CC_Swatch.CC_Swatch_C"), TEXT("Pigments"), TEXT("CC_Swatch") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CC_Material.CC_Material_C"), TEXT("Materials"), TEXT("CC_Material") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CC_Pattern.CC_Pattern_C"), TEXT("Stencils"), TEXT("CC_Pattern") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CC_Skin.CC_Skin_C"), TEXT("Finishes & Glamours"), TEXT("CC_Skin") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Swatch_Default.CSC_Swatch_Default_C"), TEXT("Guild Defaults"), TEXT("CSC_Swatch_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Swatch_Regular.CSC_Swatch_Regular_C"), TEXT("Heraldic Swatches"), TEXT("CSC_Swatch_Regular") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Swatch_Custom.CSC_Swatch_Custom_C"), TEXT("Artisan's Custom"), TEXT("CSC_Swatch_Custom") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_FinishRegular.CSC_FinishRegular_C"), TEXT("Metallic Finishes"), TEXT("CSC_FinishRegular") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Material_Foundations.CSC_Material_Foundations_C"), TEXT("Foundation Masonry"), TEXT("CSC_Material_Foundations") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Material_Walls.CSC_Material_Walls_C"), TEXT("Wall Masonry"), TEXT("CSC_Material_Walls") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Material_Roofs.CSC_Material_Roofs_C"), TEXT("Roofing"), TEXT("CSC_Material_Roofs") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Default.CSC_Pattern_Default_C"), TEXT("Stencil Eraser"), TEXT("CSC_Pattern_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Arrows.CSC_Pattern_Arrows_C"), TEXT("Wayfinder Arrows"), TEXT("CSC_Pattern_Arrows") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Lines.CSC_Pattern_Lines_C"), TEXT("Surveyor's Lines"), TEXT("CSC_Pattern_Lines") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Paths.CSC_Pattern_Paths_C"), TEXT("Guild Pathways"), TEXT("CSC_Pattern_Paths") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Zones.CSC_Pattern_Zones_C"), TEXT("Yard Wards"), TEXT("CSC_Pattern_Zones") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Numbers.CSC_Pattern_Numbers_C"), TEXT("Guild Numerals"), TEXT("CSC_Pattern_Numbers") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Icons.CSC_Pattern_Icons_C"), TEXT("Guild Marks"), TEXT("CSC_Pattern_Icons") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Images.CSC_Pattern_Images_C"), TEXT("Emblems"), TEXT("CSC_Pattern_Images") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_Pattern_Info.CSC_Pattern_Info_C"), TEXT("Notices"), TEXT("CSC_Pattern_Info") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CSC_SkinTest.CSC_SkinTest_C"), TEXT("Frosttide Glamours"), TEXT("CSC_SkinTest") },
	};
	for (const FCustomizerCategorySpec& Cat : kCustomizerCategories)
	{
		ApplyCategoryOverride(Cat.Path, Cat.DisplayName, nullptr, Cat.Label);
	}

	auto PatchShopSchematicMetadata = [](
		const TCHAR* SchematicPath,
		const TCHAR* DisplayName,
		const TCHAR* Description,
		const TCHAR* BigIconPath,
		const TCHAR* SmallIconPath,
		const TCHAR* Label) -> bool
	{
		UClass* SchemClass = LoadGenericClass(SchematicPath, UFGSchematic::StaticClass(), Label);
		if (!SchemClass)
		{
			return false;
		}
		UFGSchematic* SchemCDO = Cast<UFGSchematic>(SchemClass->GetDefaultObject());
		if (!IsValid(SchemCDO))
		{
			return false;
		}
		if (DisplayName && DisplayName[0] != TEXT('\0'))
		{
			SchemCDO->mDisplayName = FText::FromString(DisplayName);
			GPatchedSchematics.Add(SchemCDO);
		}
		if (Description && Description[0] != TEXT('\0'))
		{
			SchemCDO->mDescription = FText::FromString(Description);
			GPatchedSchematics.Add(SchemCDO);
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && BigIconPath && BigIconPath[0] != TEXT('\0'))
		{
			ApplySchematicIcons(SchemCDO, BigIconPath, SmallIconPath, FVector2f(256.0f, 256.0f), Label);
		}
#else
		(void)BigIconPath;
		(void)SmallIconPath;
#endif
		return true;
	};

	// B. Paint Finish Descriptors & Shop Schematics (preserve vanilla coupon mCost)
	struct FPaintFinishSpec
	{
		const TCHAR* DescPath;
		const TCHAR* SchematicPath;
		const TCHAR* DisplayName;
		const TCHAR* DescDescription;
		const TCHAR* SchemDescription;
		const TCHAR* BigIconPath;
		const TCHAR* SmallIconPath;
		const TCHAR* Label;
	};
	static const FPaintFinishSpec kPaintFinishes[] = {
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/PaintFinishDesc_Default.PaintFinishDesc_Default_C"),
		  nullptr,
		  TEXT("Natural Artisan Finish"),
		  TEXT("Applied with the Architect's Staff to clear metallic paint finishes and restore natural timber, stone, and wrought-iron luster."),
		  nullptr,
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Natural_512.T_Icon_Finish_Natural_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Natural_256.T_Icon_Finish_Natural_256"),
		  TEXT("PaintFinishDesc_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/Metals/PaintFinishDesc_Copper.PaintFinishDesc_Copper_C"),
		  TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Copper_PaintFinish.ResourceSink_Copper_PaintFinish_C"),
		  TEXT("Burnished Copper Finish"),
		  TEXT("Applied to workshops and metalwork with the Architect's Staff to bestow a warm burnished copper sheen."),
		  TEXT("Unlocks the Burnished Copper Finish in the Artisan's Palette for gilding workshops and fixtures with warm hammered copper."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Copper_512.T_Icon_Finish_Copper_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Copper_256.T_Icon_Finish_Copper_256"),
		  TEXT("PaintFinishDesc_Copper") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/Metals/PaintFinishDesc_Caterium.PaintFinishDesc_Caterium_C"),
		  TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Caterium_PaintFinish.ResourceSink_Caterium_PaintFinish_C"),
		  TEXT("Gilded Sun-Gold Finish"),
		  TEXT("Applied to workshops and metalwork with the Architect's Staff to clad surfaces in radiant Guild Sun-Gold leaf."),
		  TEXT("Unlocks the Gilded Sun-Gold Finish in the Artisan's Palette for ornamenting royal workshops with luminous Sun-Gold."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_SunGold_512.T_Icon_Finish_SunGold_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_SunGold_256.T_Icon_Finish_SunGold_256"),
		  TEXT("PaintFinishDesc_Caterium") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/Metals/PaintFinishDesc_Chrome.PaintFinishDesc_Chrome_C"),
		  TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Chrome_PaintFinish.ResourceSink_Chrome_PaintFinish_C"),
		  TEXT("Polished Mithril Finish"),
		  TEXT("Applied to workshops and metalwork with the Architect's Staff for a mirror-bright elven Mithril gleam."),
		  TEXT("Unlocks the Polished Mithril Finish in the Artisan's Palette for finishing structures in mirror-bright silvered Mithril."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Mithril_512.T_Icon_Finish_Mithril_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Mithril_256.T_Icon_Finish_Mithril_256"),
		  TEXT("PaintFinishDesc_Chrome") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/Metals/PaintFinishDesc_CarbonSteel.PaintFinishDesc_CarbonSteel_C"),
		  TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_CarbonSteel_PaintFinish.ResourceSink_CarbonSteel_PaintFinish_C"),
		  TEXT("Dark Wrought Iron Finish"),
		  TEXT("Applied to workshops and metalwork with the Architect's Staff for a deep forge-blackened wrought-iron satin patina."),
		  TEXT("Unlocks the Dark Wrought Iron Finish in the Artisan's Palette for armoring workshops in blackened forge iron."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_WroughtIron_512.T_Icon_Finish_WroughtIron_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_WroughtIron_256.T_Icon_Finish_WroughtIron_256"),
		  TEXT("PaintFinishDesc_CarbonSteel") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/Metals/PaintFinishDesc_Unpainted.PaintFinishDesc_Unpainted_C"),
		  TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_UnPainted_PaintFinish.ResourceSink_UnPainted_PaintFinish_C"),
		  TEXT("Raw Forged Finish"),
		  TEXT("Applied to structures with the Architect's Staff to impart raw brushed anvil-tempered steel texture."),
		  TEXT("Unlocks the Raw Forged Finish in the Artisan's Palette, imparting honest brushed blacksmith steel without colored lacquer."),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_RawForged_512.T_Icon_Finish_RawForged_512"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_RawForged_256.T_Icon_Finish_RawForged_256"),
		  TEXT("PaintFinishDesc_Unpainted") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/PaintFinishDesc_Matte.PaintFinishDesc_Matte_C"),
		  nullptr,
		  TEXT("Matte Chalk Finish"),
		  TEXT("Applies a soft non-reflective limewash chalk surface texture."),
		  nullptr,
		  nullptr,
		  nullptr,
		  TEXT("PaintFinishDesc_Matte") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/PaintFinishDesc_Shiny.PaintFinishDesc_Shiny_C"),
		  nullptr,
		  TEXT("Lacquered Finish"),
		  TEXT("Applies a glossy alchemical varnish coat."),
		  nullptr,
		  nullptr,
		  nullptr,
		  TEXT("PaintFinishDesc_Shiny") },
	};
	for (const FPaintFinishSpec& Finish : kPaintFinishes)
	{
		ApplyItemDescriptorMetadata(
			Finish.DescPath,
			Finish.DisplayName,
			TEXT(""),
			Finish.DescDescription,
			nullptr,
			Finish.SmallIconPath,
			Finish.BigIconPath,
			Finish.Label);
		if (Finish.SchematicPath && Finish.SchematicPath[0] != TEXT('\0'))
		{
			PatchShopSchematicMetadata(
				Finish.SchematicPath,
				Finish.DisplayName,
				Finish.SchemDescription,
				Finish.BigIconPath,
				Finish.SmallIconPath,
				Finish.Label);
		}
	}

	// C. Foundation Stencil Shop Schematics & Background Unlocks (preserve native pattern icons & coupon mCost)
	struct FPatternSchematicSpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
	};
	static const FPatternSchematicSpec kPatternSchematics[] = {
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Arrows_FoundationPatterns.ResourceSink_Arrows_FoundationPatterns_C"),
		  TEXT("Wayfinder Arrow Stencils"),
		  TEXT("Guild Mason's Wayfinder arrow stencils for chalking belt lanes and carriage routes across foundation courtyards."),
		  TEXT("ResourceSink_Arrows_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_DotLines_FoundationPatterns.ResourceSink_DotLines_FoundationPatterns_C"),
		  TEXT("Dashed Survey Line Stencils"),
		  TEXT("Chalked dashed surveyor lines for dividing mason courtyards and staging aisles on foundation decks."),
		  TEXT("ResourceSink_DotLines_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_FullLines_FoundationPatterns.ResourceSink_FullLines_FoundationPatterns_C"),
		  TEXT("Solid Boundary Line Stencils"),
		  TEXT("Crisp solid chalk boundary lines for framing workshop bays and main avenues across foundations."),
		  TEXT("ResourceSink_FullLines_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Pathways_FoundationPatterns.ResourceSink_Pathways_FoundationPatterns_C"),
		  TEXT("Courtyard Pathway Stencils"),
		  TEXT("Flagstone lane, handcart track, and crossing stencils for guiding foot traffic through bustling Guild yards."),
		  TEXT("ResourceSink_Pathways_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Zones_FoundationPatterns.ResourceSink_Zones_FoundationPatterns_C"),
		  TEXT("Workshop Yard Ward Stencils"),
		  TEXT("Quarter, half, and full ward markings crafted by Guild surveyors to demarcate crafting districts."),
		  TEXT("ResourceSink_Zones_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_Number_FoundationPatterns.ResourceSink_Number_FoundationPatterns_C"),
		  TEXT("Guild Numeral Stencils"),
		  TEXT("Boldly inked numerals zero through nine for numbering storage bays, blast furnaces, and airship berths."),
		  TEXT("ResourceSink_Number_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_IconsFactory_FoundationPatterns.ResourceSink_IconsFactory_FoundationPatterns_C"),
		  TEXT("Workshop Trade Mark Stencils"),
		  TEXT("Heraldic workshop emblems depicting power conduits, cisterns, vaults, arcane hazard wards, and smithy marks."),
		  TEXT("ResourceSink_IconsFactory_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/ResourceSink_IconsTransport_FoundationPatterns.ResourceSink_IconsTransport_FoundationPatterns_C"),
		  TEXT("Carriage & Roadway Stencils"),
		  TEXT("Roadway emblems for marking steam coach stops, cargo wain bays, handcart lanes, and halts."),
		  TEXT("ResourceSink_IconsTransport_FoundationPatterns") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Patterns/CBG_PatternRemoval.CBG_PatternRemoval_C"),
		  TEXT("Mason's Stencil Eraser"),
		  TEXT("Standard mason's brush unlocked alongside any stencil pack to scrub chalk markings cleanly from stonework."),
		  TEXT("CBG_PatternRemoval") },
		{ TEXT("/Game/FactoryGame/Schematics/ResourceSink/Customizer_Background/CBG_Colour_ConcreteSwatch.CBG_Colour_ConcreteSwatch_C"),
		  TEXT("Dressed Stone Swatch"),
		  TEXT("Default pigment preset unlocked for Dressed Stone and Burnished Marble Masonry."),
		  TEXT("CBG_Colour_ConcreteSwatch") },
	};
	for (const FPatternSchematicSpec& Schem : kPatternSchematics)
	{
		const bool bIsRemover = (FCString::Strcmp(Schem.Label, TEXT("CBG_PatternRemoval")) == 0);
		const TCHAR* BigIco = bIsRemover
			? TEXT("/FantisFactoryIcons/Shop/Icons/Patterns/T_Icon_Pat_Remover_512.T_Icon_Pat_Remover_512")
			: nullptr;
		const TCHAR* SmallIco = bIsRemover
			? TEXT("/FantisFactoryIcons/Shop/Icons/Patterns/T_Icon_Pat_Remover_256.T_Icon_Pat_Remover_256")
			: nullptr;
		PatchShopSchematicMetadata(Schem.Path, Schem.DisplayName, Schem.Description, BigIco, SmallIco, Schem.Label);
	}

	// D. All 65 Pattern Descriptors (58 active + 7 removers, wired to medieval stencil preview icons)
	struct FPatternDescSpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
		const TCHAR* IconStem;
	};
	static const TCHAR* kPatternDescBody = TEXT("Applied to foundation stonework with the Architect's Staff to chalk Guild survey lanes and heraldic bay markings.");
	static const TCHAR* kPatternRemoverBody = TEXT("Scrubs chalked Guild Mason's Stencils cleanly from foundation stonework.");
	static const FPatternDescSpec kPatternDescs[] = {
		// Removers (7)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/PatternDesc_Remover.PatternDesc_Remover_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_Remover_Arrows.PatternDesc_Remover_Arrows_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Arrows"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Remover_Icons.PatternDesc_Remover_Icons_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Icons"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_Remover_Lines.PatternDesc_Remover_Lines_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Lines"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Remover_Numbers.PatternDesc_Remover_Numbers_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Numbers"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_Remover_Paths.PatternDesc_Remover_Paths_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Paths"), TEXT("Remover") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Zones/PatternDesc_Remover_Zones.PatternDesc_Remover_Zones_C"), TEXT("Clear Stencil"), kPatternRemoverBody, TEXT("PatternDesc_Remover_Zones"), TEXT("Remover") },

		// Wayfinder Arrows (7)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_ArrowStraight.PatternDesc_ArrowStraight_C"), TEXT("Straight Wayfinder"), kPatternDescBody, TEXT("PatternDesc_ArrowStraight"), TEXT("ArrowStraight") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_ArrowLeft.PatternDesc_ArrowLeft_C"), TEXT("Left Wayfinder"), kPatternDescBody, TEXT("PatternDesc_ArrowLeft"), TEXT("ArrowLeft") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_ArrowRight.PatternDesc_ArrowRight_C"), TEXT("Right Wayfinder"), kPatternDescBody, TEXT("PatternDesc_ArrowRight"), TEXT("ArrowRight") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_ArrowBack.PatternDesc_ArrowBack_C"), TEXT("Turnabout Wayfinder"), kPatternDescBody, TEXT("PatternDesc_ArrowBack"), TEXT("ArrowBack") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_NO_ArrowStraight.PatternDesc_NO_ArrowStraight_C"), TEXT("No Straight Passage"), kPatternDescBody, TEXT("PatternDesc_NO_ArrowStraight"), TEXT("NO_ArrowStraight") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_NO_ArrowLeft.PatternDesc_NO_ArrowLeft_C"), TEXT("No Left Passage"), kPatternDescBody, TEXT("PatternDesc_NO_ArrowLeft"), TEXT("NO_ArrowLeft") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Arrows/PatternDesc_NO_ArrowRight.PatternDesc_NO_ArrowRight_C"), TEXT("No Right Passage"), kPatternDescBody, TEXT("PatternDesc_NO_ArrowRight"), TEXT("NO_ArrowRight") },

		// Surveyor Solid Lines (7)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineCentre.PatternDesc_LineCentre_C"), TEXT("Center Survey Line"), kPatternDescBody, TEXT("PatternDesc_LineCentre"), TEXT("LineCentre") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineSide.PatternDesc_LineSide_C"), TEXT("Edge Survey Line"), kPatternDescBody, TEXT("PatternDesc_LineSide"), TEXT("LineSide") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineDouble.PatternDesc_LineDouble_C"), TEXT("Double Survey Line"), kPatternDescBody, TEXT("PatternDesc_LineDouble"), TEXT("LineDouble") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineCross.PatternDesc_LineCross_C"), TEXT("Cross Survey Line"), kPatternDescBody, TEXT("PatternDesc_LineCross"), TEXT("LineCross") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineSplit.PatternDesc_LineSplit_C"), TEXT("Forked Survey Line"), kPatternDescBody, TEXT("PatternDesc_LineSplit"), TEXT("LineSplit") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineCentreCorner.PatternDesc_LineCentreCorner_C"), TEXT("Center Corner Line"), kPatternDescBody, TEXT("PatternDesc_LineCentreCorner"), TEXT("LineCentreCorner") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_LineSideCorner.PatternDesc_LineSideCorner_C"), TEXT("Edge Corner Line"), kPatternDescBody, TEXT("PatternDesc_LineSideCorner"), TEXT("LineSideCorner") },

		// Surveyor Dashed Lines (7)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedCentre.PatternDesc_DottedCentre_C"), TEXT("Center Dashed Line"), kPatternDescBody, TEXT("PatternDesc_DottedCentre"), TEXT("DottedCentre") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedSide.PatternDesc_DottedSide_C"), TEXT("Edge Dashed Line"), kPatternDescBody, TEXT("PatternDesc_DottedSide"), TEXT("DottedSide") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedDouble.PatternDesc_DottedDouble_C"), TEXT("Double Dashed Line"), kPatternDescBody, TEXT("PatternDesc_DottedDouble"), TEXT("DottedDouble") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedCross.PatternDesc_DottedCross_C"), TEXT("Cross Dashed Line"), kPatternDescBody, TEXT("PatternDesc_DottedCross"), TEXT("DottedCross") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedSplit.PatternDesc_DottedSplit_C"), TEXT("Forked Dashed Line"), kPatternDescBody, TEXT("PatternDesc_DottedSplit"), TEXT("DottedSplit") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedCentreCorner.PatternDesc_DottedCentreCorner_C"), TEXT("Center Corner Dashed"), kPatternDescBody, TEXT("PatternDesc_DottedCentreCorner"), TEXT("DottedCentreCorner") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Lines/PatternDesc_DottedSideCorner.PatternDesc_DottedSideCorner_C"), TEXT("Edge Corner Dashed"), kPatternDescBody, TEXT("PatternDesc_DottedSideCorner"), TEXT("DottedSideCorner") },

		// Courtyard Pathways (8)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathStraight.PatternDesc_PathStraight_C"), TEXT("Straight Pathway"), kPatternDescBody, TEXT("PatternDesc_PathStraight"), TEXT("PathStraight") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathCorner.PatternDesc_PathCorner_C"), TEXT("Corner Pathway"), kPatternDescBody, TEXT("PatternDesc_PathCorner"), TEXT("PathCorner") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathCross.PatternDesc_PathCross_C"), TEXT("Crossroads Pathway"), kPatternDescBody, TEXT("PatternDesc_PathCross"), TEXT("PathCross") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathSplit.PatternDesc_PathSplit_C"), TEXT("Branching Pathway"), kPatternDescBody, TEXT("PatternDesc_PathSplit"), TEXT("PathSplit") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathCart.PatternDesc_PathCart_C"), TEXT("Handcart Lane"), kPatternDescBody, TEXT("PatternDesc_PathCart"), TEXT("PathCart") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathPioneer.PatternDesc_PathPioneer_C"), TEXT("Artificer's Footpath"), kPatternDescBody, TEXT("PatternDesc_PathPioneer"), TEXT("PathPioneer") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_PathZebra.PatternDesc_PathZebra_C"), TEXT("Narrow Crossing"), kPatternDescBody, TEXT("PatternDesc_PathZebra"), TEXT("PathZebra") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Pathways/PatternDesc_FullZebra.PatternDesc_FullZebra_C"), TEXT("Broad Crossing"), kPatternDescBody, TEXT("PatternDesc_FullZebra"), TEXT("FullZebra") },

		// Yard Wards (4)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Zones/PatternDesc_ZoneFull.PatternDesc_ZoneFull_C"), TEXT("Full Yard Ward"), kPatternDescBody, TEXT("PatternDesc_ZoneFull"), TEXT("ZoneFull") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Zones/PatternDesc_ZoneHalf.PatternDesc_ZoneHalf_C"), TEXT("Half Yard Ward"), kPatternDescBody, TEXT("PatternDesc_ZoneHalf"), TEXT("ZoneHalf") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Zones/PatternDesc_ZoneQuarter.PatternDesc_ZoneQuarter_C"), TEXT("Quarter Yard Ward"), kPatternDescBody, TEXT("PatternDesc_ZoneQuarter"), TEXT("ZoneQuarter") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Zones/PatternDesc_ZoneLine.PatternDesc_ZoneLine_C"), TEXT("Yard Ward Border"), kPatternDescBody, TEXT("PatternDesc_ZoneLine"), TEXT("ZoneLine") },

		// Guild Marks & Transport Emblems (15)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Nuclear.PatternDesc_Icon_Nuclear_C"), TEXT("Arcane Hazard Sigil"), kPatternDescBody, TEXT("PatternDesc_Icon_Nuclear"), TEXT("Icon_Nuclear") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Cart.PatternDesc_Icon_Cart_C"), TEXT("Handcart Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Cart"), TEXT("Icon_Cart") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_NO_Cart.PatternDesc_NO_Cart_C"), TEXT("No Handcarts Emblem"), kPatternDescBody, TEXT("PatternDesc_NO_Cart"), TEXT("NO_Cart") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Pioneer.PatternDesc_Icon_Pioneer_C"), TEXT("Artificer Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Pioneer"), TEXT("Icon_Pioneer") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_NO_Pioneer.PatternDesc_NO_Pioneer_C"), TEXT("No Foot Traffic Emblem"), kPatternDescBody, TEXT("PatternDesc_NO_Pioneer"), TEXT("NO_Pioneer") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Factory.PatternDesc_Icon_Factory_C"), TEXT("Guild Workshop Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Factory"), TEXT("Icon_Factory") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Tractor.PatternDesc_Icon_Tractor_C"), TEXT("Steam Coach Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Tractor"), TEXT("Icon_Tractor") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Truck.PatternDesc_Icon_Truck_C"), TEXT("Cargo Wain Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Truck"), TEXT("Icon_Truck") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Explorer.PatternDesc_Icon_Explorer_C"), TEXT("Scout Carriage Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Explorer"), TEXT("Icon_Explorer") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Parking.PatternDesc_Icon_Parking_C"), TEXT("Coach Bay Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Parking"), TEXT("Icon_Parking") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_NO_Parking.PatternDesc_NO_Parking_C"), TEXT("No Coach Halting Emblem"), kPatternDescBody, TEXT("PatternDesc_NO_Parking"), TEXT("NO_Parking") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Power.PatternDesc_Icon_Power_C"), TEXT("Aether Power Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Power"), TEXT("Icon_Power") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Liquid.PatternDesc_Icon_Liquid_C"), TEXT("Cistern & Fluid Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Liquid"), TEXT("Icon_Liquid") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_Storage.PatternDesc_Icon_Storage_C"), TEXT("Vault & Chest Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_Storage"), TEXT("Icon_Storage") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Icons/PatternDesc_Icon_StopCross.PatternDesc_Icon_StopCross_C"), TEXT("Halt Cross Emblem"), kPatternDescBody, TEXT("PatternDesc_Icon_StopCross"), TEXT("Icon_StopCross") },

		// Guild Numerals (10)
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number0.PatternDesc_Number0_C"), TEXT("Guild Numeral 0"), kPatternDescBody, TEXT("PatternDesc_Number0"), TEXT("Number0") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number1.PatternDesc_Number1_C"), TEXT("Guild Numeral 1"), kPatternDescBody, TEXT("PatternDesc_Number1"), TEXT("Number1") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number2.PatternDesc_Number2_C"), TEXT("Guild Numeral 2"), kPatternDescBody, TEXT("PatternDesc_Number2"), TEXT("Number2") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number3.PatternDesc_Number3_C"), TEXT("Guild Numeral 3"), kPatternDescBody, TEXT("PatternDesc_Number3"), TEXT("Number3") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number4.PatternDesc_Number4_C"), TEXT("Guild Numeral 4"), kPatternDescBody, TEXT("PatternDesc_Number4"), TEXT("Number4") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number5.PatternDesc_Number5_C"), TEXT("Guild Numeral 5"), kPatternDescBody, TEXT("PatternDesc_Number5"), TEXT("Number5") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number6.PatternDesc_Number6_C"), TEXT("Guild Numeral 6"), kPatternDescBody, TEXT("PatternDesc_Number6"), TEXT("Number6") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number7.PatternDesc_Number7_C"), TEXT("Guild Numeral 7"), kPatternDescBody, TEXT("PatternDesc_Number7"), TEXT("Number7") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number8.PatternDesc_Number8_C"), TEXT("Guild Numeral 8"), kPatternDescBody, TEXT("PatternDesc_Number8"), TEXT("Number8") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Patterns/Numbers/PatternDesc_Number9.PatternDesc_Number9_C"), TEXT("Guild Numeral 9"), kPatternDescBody, TEXT("PatternDesc_Number9"), TEXT("Number9") },
	};
	for (const FPatternDescSpec& Pat : kPatternDescs)
	{
		const FString SmallPath = FString::Printf(
			TEXT("/FantisFactoryIcons/Shop/Icons/Patterns/T_Icon_Pat_%s_256.T_Icon_Pat_%s_256"), Pat.IconStem, Pat.IconStem);
		const FString BigPath = FString::Printf(
			TEXT("/FantisFactoryIcons/Shop/Icons/Patterns/T_Icon_Pat_%s_512.T_Icon_Pat_%s_512"), Pat.IconStem, Pat.IconStem);
		ApplyItemDescriptorMetadata(Pat.Path, Pat.DisplayName, TEXT(""), Pat.Description, nullptr, *SmallPath, *BigPath, Pat.Label);
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (TSubclassOf<UFGItemDescriptor> DescClass = LoadItemDescriptor(Pat.Path, Pat.Label))
			{
				if (UFGFactoryCustomizationDescriptor* CustomCDO = Cast<UFGFactoryCustomizationDescriptor>(DescClass->GetDefaultObject()))
				{
					if (UTexture2D* IconTex = LoadAndKeepAsset<UTexture2D>(*BigPath, Pat.Label))
					{
						CustomCDO->mIcon = IconTex;
						FFantisFactoryModule::KeepAssetAlive(CustomCDO);
					}
				}
			}
		}
#endif
	}

	// E. All 25 Swatch Descriptors (preserve 01_White UI color swatch tile by passing nullptr icons)
	struct FSwatchDescSpec
	{
		const TCHAR* Path;
		const TCHAR* DisplayName;
		const TCHAR* Description;
		const TCHAR* Label;
	};
	static const TCHAR* kHeraldicSwatchDesc = TEXT(
		"Guild heraldic pigment swatch from the Artisan's Palette.\n\n"
		"Warning: Editing this swatch repaints every structure in the realm currently bearing it.");
	static const FSwatchDescSpec kSwatchDescs[] = {
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot0.SwatchDesc_Slot0_C"),
		  TEXT("Guild Masterwork (Natural)"),
		  TEXT("Applied to workshops by default. Leaving its pigments at stock preserves handcrafted Guild timber, stone, and wrought iron; editing tints unpainted workshops across the realm."),
		  TEXT("SwatchDesc_Slot0") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot16.SwatchDesc_Slot16_C"),
		  TEXT("Masonry Foundation Swatch"),
		  TEXT("Applied to Timber & Masonry Foundations by default. Untouched stock preserves natural Guild stonework and oak planks."),
		  TEXT("SwatchDesc_Slot16") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_FoundationOverride.SwatchDesc_FoundationOverride_C"),
		  TEXT("Masonry Foundation Swatch"),
		  TEXT("Applied to Timber & Masonry Foundations by default. Untouched stock preserves natural Guild stonework and oak planks."),
		  TEXT("SwatchDesc_FoundationOverride") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot17.SwatchDesc_Slot17_C"),
		  TEXT("Copper Pipework Swatch"),
		  TEXT("Applied to Copper & Mithril Pipework by default. Untouched stock preserves natural hammered metal."),
		  TEXT("SwatchDesc_Slot17") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Concrete.SwatchDesc_Concrete_C"),
		  TEXT("Dressed Stone Swatch"),
		  TEXT("Applied to Dressed Stone & Burnished Marble Masonry by default. Untouched stock preserves natural quarry stone."),
		  TEXT("SwatchDesc_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_ProjectAssembly.SwatchDesc_ProjectAssembly_C"),
		  TEXT("Astral Spire Swatch"),
		  TEXT("Applied to the Astral Spire by default. Untouched stock preserves sacred Guild masonry and gilded brass."),
		  TEXT("SwatchDesc_ProjectAssembly") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Custom.SwatchDesc_Custom_C"),
		  TEXT("Artisan's Freehand Swatch"),
		  TEXT("Mix bespoke pigments freely in the Artisan's Palette without altering previously painted workshops."),
		  TEXT("SwatchDesc_Custom") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot1.SwatchDesc_Slot1_C"), TEXT("Royal Crimson & Sun-Gold"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot1") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot2.SwatchDesc_Slot2_C"), TEXT("Guild Forest & Burnished Oak"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot2") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot3.SwatchDesc_Slot3_C"), TEXT("Cobalt Keep & Mithril Silver"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot3") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot4.SwatchDesc_Slot4_C"), TEXT("Obsidian Forge & Clockwork Brass"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot4") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot5.SwatchDesc_Slot5_C"), TEXT("Aether Teal & Pale Mithril"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot5") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot6.SwatchDesc_Slot6_C"), TEXT("Amethyst Spire & Antique Gold"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot6") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot7.SwatchDesc_Slot7_C"), TEXT("Parchment Ivory & Mahogany"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot7") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot8.SwatchDesc_Slot8_C"), TEXT("Verdigris Patina & Copper"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot8") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot9.SwatchDesc_Slot9_C"), TEXT("Saffron Guild & Iron Slate"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot9") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot10.SwatchDesc_Slot10_C"), TEXT("Terracotta Kiln & Limestone"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot10") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot11.SwatchDesc_Slot11_C"), TEXT("Midnight Indigo & Starlight"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot11") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot12.SwatchDesc_Slot12_C"), TEXT("Emerald Alchemist & Brass"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot12") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot13.SwatchDesc_Slot13_C"), TEXT("Burgundy Velvet & Rose Copper"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot13") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot14.SwatchDesc_Slot14_C"), TEXT("Glacier Frost & Sapphire"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot14") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot15.SwatchDesc_Slot15_C"), TEXT("Charcoal Basalt & Ember Ochre"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot15") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot18.SwatchDesc_Slot18_C"), TEXT("Heraldic Banner I"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot18") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot19.SwatchDesc_Slot19_C"), TEXT("Heraldic Banner II"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot19") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot20.SwatchDesc_Slot20_C"), TEXT("Heraldic Banner III"), kHeraldicSwatchDesc, TEXT("SwatchDesc_Slot20") },
	};
	for (const FSwatchDescSpec& Swatch : kSwatchDescs)
	{
		ApplyItemDescriptorMetadata(Swatch.Path, Swatch.DisplayName, TEXT(""), Swatch.Description, nullptr, nullptr, nullptr, Swatch.Label);
	}

	// F. Seed New Saves' Player Swatches 1..15 on BP_BuildableSubsystem CDO (Slots 0, 16, 17, 18, 19..27 remain strictly stock)
	int32 SeededSlots = 0;
	if (UClass* BSClass = LoadGenericClass(
			TEXT("/Game/FactoryGame/-Shared/Blueprint/BP_BuildableSubsystem.BP_BuildableSubsystem_C"),
			AFGBuildableSubsystem::StaticClass(),
			TEXT("BP_BuildableSubsystem")))
	{
		if (AFGBuildableSubsystem* BSCDO = Cast<AFGBuildableSubsystem>(BSClass->GetDefaultObject()))
		{
			struct FHeraldicPaletteSlot
			{
				uint8 SlotIndex;
				FLinearColor Primary;
				FLinearColor Secondary;
			};
			static const FHeraldicPaletteSlot kHeraldicPalette[] = {
				{  1, FLinearColor(0.42f, 0.035f, 0.045f, 1.0f), FLinearColor(0.76f, 0.50f, 0.09f, 1.0f) },  // Royal Crimson & Sun-Gold
				{  2, FLinearColor(0.045f, 0.20f, 0.08f, 1.0f),  FLinearColor(0.42f, 0.25f, 0.09f, 1.0f) },  // Guild Forest & Burnished Oak
				{  3, FLinearColor(0.04f, 0.13f, 0.42f, 1.0f),   FLinearColor(0.58f, 0.64f, 0.72f, 1.0f) },  // Cobalt Keep & Mithril Silver
				{  4, FLinearColor(0.035f, 0.035f, 0.045f, 1.0f),FLinearColor(0.66f, 0.44f, 0.12f, 1.0f) },  // Obsidian Forge & Clockwork Brass
				{  5, FLinearColor(0.03f, 0.34f, 0.38f, 1.0f),   FLinearColor(0.62f, 0.74f, 0.78f, 1.0f) },  // Aether Teal & Pale Mithril
				{  6, FLinearColor(0.22f, 0.055f, 0.36f, 1.0f),  FLinearColor(0.72f, 0.52f, 0.14f, 1.0f) },  // Amethyst Spire & Antique Gold
				{  7, FLinearColor(0.78f, 0.72f, 0.56f, 1.0f),   FLinearColor(0.24f, 0.075f, 0.045f, 1.0f) },// Parchment Ivory & Mahogany
				{  8, FLinearColor(0.09f, 0.32f, 0.26f, 1.0f),   FLinearColor(0.64f, 0.24f, 0.09f, 1.0f) },  // Verdigris Patina & Hammered Copper
				{  9, FLinearColor(0.74f, 0.46f, 0.05f, 1.0f),   FLinearColor(0.11f, 0.13f, 0.17f, 1.0f) },  // Saffron Guild & Iron Slate
				{ 10, FLinearColor(0.52f, 0.14f, 0.065f, 1.0f),  FLinearColor(0.68f, 0.62f, 0.48f, 1.0f) },  // Terracotta Kiln & Warm Limestone
				{ 11, FLinearColor(0.035f, 0.055f, 0.20f, 1.0f), FLinearColor(0.70f, 0.75f, 0.86f, 1.0f) },  // Midnight Indigo & Starlight Silver
				{ 12, FLinearColor(0.035f, 0.34f, 0.15f, 1.0f),  FLinearColor(0.55f, 0.38f, 0.10f, 1.0f) },  // Emerald Alchemist & Tarnished Brass
				{ 13, FLinearColor(0.26f, 0.025f, 0.085f, 1.0f), FLinearColor(0.62f, 0.28f, 0.20f, 1.0f) },  // Burgundy Velvet & Rose Copper
				{ 14, FLinearColor(0.48f, 0.68f, 0.80f, 1.0f),   FLinearColor(0.05f, 0.14f, 0.34f, 1.0f) },  // Glacier Frost & Deep Sapphire
				{ 15, FLinearColor(0.085f, 0.085f, 0.095f, 1.0f),FLinearColor(0.72f, 0.24f, 0.04f, 1.0f) },  // Charcoal Basalt & Ember Ochre
			};
			if (BSCDO->mColorSlots_Data.Num() > 15)
			{
				for (const FHeraldicPaletteSlot& Entry : kHeraldicPalette)
				{
					const int32 Idx = static_cast<int32>(Entry.SlotIndex);
					BSCDO->mColorSlots_Data[Idx].PrimaryColor = Entry.Primary;
					BSCDO->mColorSlots_Data[Idx].SecondaryColor = Entry.Secondary;
					if (BSCDO->mColorSlotsPrimary_Linear.IsValidIndex(Idx))
					{
						BSCDO->mColorSlotsPrimary_Linear[Idx] = Entry.Primary;
					}
					if (BSCDO->mColorSlotsSecondary_Linear.IsValidIndex(Idx))
					{
						BSCDO->mColorSlotsSecondary_Linear[Idx] = Entry.Secondary;
					}
					++SeededSlots;
				}
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Applied Phase 4 Customizer overhaul (Categories=%d, Finishes=%d, PatternSchems=%d, Patterns=%d, Swatches=%d, SeededPaletteSlots=%d)."),
		static_cast<int32>(UE_ARRAY_COUNT(kCustomizerCategories)),
		static_cast<int32>(UE_ARRAY_COUNT(kPaintFinishes)),
		static_cast<int32>(UE_ARRAY_COUNT(kPatternSchematics)),
		static_cast<int32>(UE_ARRAY_COUNT(kPatternDescs)),
		static_cast<int32>(UE_ARRAY_COUNT(kSwatchDescs)),
		SeededSlots);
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
		if (IsValid(ExistingIcon)
			&& (ExistingIcon->GetPathName().StartsWith(TEXT("/FantisFactoryIcons/"))
				|| ExistingIcon->GetPathName().StartsWith(TEXT("/FantisFactoryMedia/"))
				|| ExistingIcon->GetPathName().StartsWith(TEXT("/FantisFactory/"))))
		{
			continue;
		}
		if (SyncShopSchematicFromUnlock(SchemCDO, true) || SyncShopSchematicFromUnlock(SchemCDO, false))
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
		{ FName(TEXT("FF_MedievalAutomaton")), UDesc_FF_MedievalAutomaton::StaticClass(), 1500 },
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
		LoadRecipeClass(TEXT("/Game/FactoryGame/Recipes/Smelter/Recipe_IngotCaterium.Recipe_IngotCaterium_C"), TEXT("Reconcile_IngotCaterium")),
		LoadRecipeClass(TEXT("/Game/FactoryGame/Recipes/Constructor/Recipe_Quickwire.Recipe_Quickwire_C"), TEXT("Reconcile_Quickwire")),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-1.Schematic_4-1_C"),
		Schem4_1Recipes,
		TEXT("Schematic_4-1"));

	// On existing saves where Schematic_4-1 was already purchased without MAM Caterium, also unlock Sun-Gold Ore scanning.
	if (UClass* Schem4_1Cls = LoadGenericClass(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-1.Schematic_4-1_C"),
		UFGSchematic::StaticClass(),
		TEXT("Reconcile_Schematic_4-1_Scan")))
	{
		if (SchematicManager->IsSchematicPurchased(TSubclassOf<UFGSchematic>(Schem4_1Cls)))
		{
			if (AFGUnlockSubsystem* UnlockSub = AFGUnlockSubsystem::Get(World))
			{
				if (UClass* OreGoldCls = LoadGenericClass(
					TEXT("/Game/FactoryGame/Resource/RawResources/OreGold/Desc_OreGold.Desc_OreGold_C"),
					UFGResourceDescriptor::StaticClass(),
					TEXT("Reconcile_OreGold_Scan")))
				{
					const FScannableResourcePair SunGoldPair(TSubclassOf<UFGResourceDescriptor>(OreGoldCls), EResourceNodeType::Node);
					if (!UnlockSub->IsNodeScannable(SunGoldPair))
					{
						UnlockSub->UnlockScannableResource(SunGoldPair);
						UE_LOG(LogFantisFactory, Log,
							TEXT("FFantisProgressionPatcher: Unlocked Sun-Gold Ore scanning on loaded save where Schematic_4-1 was already purchased."));
					}
				}
			}
		}
	}

	const TSubclassOf<UFGRecipe> Schem4_3Recipes[] = {
		URecipe_FF_SteamSuperheater::StaticClass(),
		URecipe_FF_Desuperheater::StaticClass(),
		URecipe_FF_Superheat_Coal::StaticClass(),
		URecipe_FF_Desuperheat_Steam::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-3.Schematic_4-3_C"),
		Schem4_3Recipes,
		TEXT("Schematic_4-3"));

	const TSubclassOf<UFGRecipe> Schem5_1Recipes[] = {
		URecipe_FF_Steam_Cinder::StaticClass(),
		URecipe_FF_Steam_BoilerPlate::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-1.Schematic_5-1_C"),
		Schem5_1Recipes,
		TEXT("Schematic_5-1"));

	const TSubclassOf<UFGRecipe> Schem5_2Recipes[] = {
		URecipe_FF_AetherWindSpire::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-2.Schematic_5-2_C"),
		Schem5_2Recipes,
		TEXT("Schematic_5-2"));

	const TSubclassOf<UFGRecipe> Schem5_5Recipes[] = {
		URecipe_FF_AetherBoiler::StaticClass(),
		URecipe_FF_AetherBoiler_Spirits::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-5.Schematic_5-5_C"),
		Schem5_5Recipes,
		TEXT("Schematic_5-5"));

	const TSubclassOf<UFGRecipe> Schem6_3Recipes[] = {
		URecipe_FF_RailDrawbridge::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-3.Schematic_6-3_C"),
		Schem6_3Recipes,
		TEXT("Schematic_6-3"));

	const TSubclassOf<UFGRecipe> Schem6_5Recipes[] = {
		URecipe_FF_MithrilBoiler::StaticClass(),
		URecipe_FF_MithrilSteamTurbine::StaticClass(),
		URecipe_FF_CondensingMithrilTurbine::StaticClass(),
		URecipe_FF_CoolingTower::StaticClass(),
		URecipe_FF_Cool_Condensate::StaticClass(),
		URecipe_FF_SuperSteamMk2_Coal::StaticClass(),
		URecipe_FF_SuperSteamMk2_Cinder::StaticClass(),
		URecipe_FF_SuperSteam_BrassTubing::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-5.Schematic_6-5_C"),
		Schem6_5Recipes,
		TEXT("Schematic_6-5"));

	const TSubclassOf<UFGRecipe> Schem7_5Recipes[] = {
		URecipe_FF_ArcaneBoiler::StaticClass(),
		URecipe_FF_AstralSteamDynamo::StaticClass(),
		URecipe_FF_CondensingAstralDynamo::StaticClass(),
		URecipe_FF_SuperSteamMk3_Coal::StaticClass(),
		URecipe_FF_SuperSteamMk3_Cinder::StaticClass(),
		URecipe_FF_SuperSteamMk3_LeyCell::StaticClass(),
		URecipe_FF_SuperSteam_Vitriol::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-5.Schematic_7-5_C"),
		Schem7_5Recipes,
		TEXT("Schematic_7-5"));

	const TSubclassOf<UFGRecipe> Schem9_1Recipes[] = {
		URecipe_FF_Steam_ArcaneDiamonds::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-1.Schematic_9-1_C"),
		Schem9_1Recipes,
		TEXT("Schematic_9-1"));

	const TSubclassOf<UFGRecipe> Schem9_2Recipes[] = {
		URecipe_FF_Steam_PhilosophersStone::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_9-2.Schematic_9-2_C"),
		Schem9_2Recipes,
		TEXT("Schematic_9-2"));

	const TSubclassOf<UFGRecipe> AutomatonWaystationRecipes[] = {
		URecipe_FF_AutomatonWaystation::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_FactoryCart.ResourceSink_FactoryCart_C"),
		AutomatonWaystationRecipes,
		TEXT("ResourceSink_FactoryCart"));
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/ResourceSink/ResourceSink_GoldenCart.ResourceSink_GoldenCart_C"),
		AutomatonWaystationRecipes,
		TEXT("ResourceSink_GoldenCart"));

	const TSubclassOf<UFGRecipe> CompactedCoalSteamRecipes[] = {
		URecipe_FF_Steam_CompactedCoal::StaticClass(),
	};
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_compactedCoal.Research_Sulfur_compactedCoal_C"),
		CompactedCoalSteamRecipes,
		TEXT("Research_Sulfur_compactedCoal"));
	EnsureRecipesForPurchasedSchematic(
		TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_EnrichedCoal.Schematic_Alternate_EnrichedCoal_C"),
		CompactedCoalSteamRecipes,
		TEXT("Schematic_Alternate_EnrichedCoal"));

	// Gate Tier 6 & Tier 7 Compacted Coal boiler recipes consistently on Compacted Coal unlock
	// without revoking recipes already granted on existing saves.
	SyncCompactedCoalBoilerRecipes(World);

	auto EnsureNativeSchematicRecipes = [&](
		TSubclassOf<UFGSchematic> NativeSchemCls,
		TArrayView<const TSubclassOf<UFGRecipe>> Recipes,
		const TCHAR* Label)
	{
		if (!NativeSchemCls || !SchematicManager->IsSchematicPurchased(NativeSchemCls))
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

	const TSubclassOf<UFGRecipe> TorchShopRecipes[] = {
		URecipe_FF_WallTorch::StaticClass(),
		URecipe_FF_StandingBrazier::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_TorchlightPack::StaticClass(),
		TorchShopRecipes,
		TEXT("USchematic_FF_Shop_TorchlightPack"));

	const TSubclassOf<UFGRecipe> DecorShopRecipes[] = {
		URecipe_FF_ArrivalVesselDecor::StaticClass(),
		URecipe_FF_Prop_HayBale::StaticClass(),
		URecipe_FF_Prop_OakKegs::StaticClass(),
		URecipe_FF_Prop_GuildBanner::StaticClass(),
		URecipe_FF_Prop_CrateStack::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_GuildDecorPack::StaticClass(),
		DecorShopRecipes,
		TEXT("USchematic_FF_Shop_GuildDecorPack"));

	const TSubclassOf<UFGRecipe> TownCommonsRecipes[] = {
		URecipe_FF_Prop_StoneWell::StaticClass(),
		URecipe_FF_Prop_GuildNoticeBoard::StaticClass(),
		URecipe_FF_Prop_MarketStall::StaticClass(),
		URecipe_FF_Prop_CourtyardBench::StaticClass(),
		URecipe_FF_Prop_GuildSignpost::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_TownCommonsPack::StaticClass(),
		TownCommonsRecipes,
		TEXT("USchematic_FF_Shop_TownCommonsPack"));

	const TSubclassOf<UFGRecipe> QuarrySmithyRecipes[] = {
		URecipe_FF_Prop_OreStoneCart::StaticClass(),
		URecipe_FF_Prop_AnvilQuench::StaticClass(),
		URecipe_FF_Prop_FirewoodRack::StaticClass(),
		URecipe_FF_Prop_QuarryWinch::StaticClass(),
		URecipe_FF_Prop_CoalBunker::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_QuarrySmithyPack::StaticClass(),
		QuarrySmithyRecipes,
		TEXT("USchematic_FF_Shop_QuarrySmithyPack"));

	const TSubclassOf<UFGRecipe> GarrisonTrainingRecipes[] = {
		URecipe_FF_Prop_TrainingDummy::StaticClass(),
		URecipe_FF_Prop_ArcheryTarget::StaticClass(),
		URecipe_FF_Prop_WeaponRack::StaticClass(),
		URecipe_FF_Prop_SentryBell::StaticClass(),
		URecipe_FF_Prop_WallShield::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_GarrisonTrainingPack::StaticClass(),
		GarrisonTrainingRecipes,
		TEXT("USchematic_FF_Shop_GarrisonTrainingPack"));

	const TSubclassOf<UFGRecipe> DragonTrophyRecipes[] = {
		URecipe_FF_Prop_DragonHeadTrophy::StaticClass(),
		URecipe_FF_Prop_DragonSkullPedestal::StaticClass(),
		URecipe_FF_Prop_DragonClawUrn::StaticClass(),
		URecipe_FF_Prop_SkySpyglass::StaticClass(),
		URecipe_FF_Prop_DragonTapestry::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_DragonTrophyPack::StaticClass(),
		DragonTrophyRecipes,
		TEXT("USchematic_FF_Shop_DragonTrophyPack"));

	const TSubclassOf<UFGRecipe> DragonRewardRecipes[] = {
		URecipe_FF_Prop_DragonHeadTrophy::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_DragonHeadReward::StaticClass(),
		DragonRewardRecipes,
		TEXT("USchematic_FF_Shop_DragonHeadReward"));

	const TSubclassOf<UFGRecipe> AlchemistSanctumRecipes[] = {
		URecipe_FF_Prop_PotionCabinet::StaticClass(),
		URecipe_FF_Prop_GrimoireLectern::StaticClass(),
		URecipe_FF_Prop_CelestialOrrery::StaticClass(),
		URecipe_FF_Prop_ArcaneCrystalPlinth::StaticClass(),
		URecipe_FF_Prop_AlchemicalCauldron::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_AlchemistSanctumPack::StaticClass(),
		AlchemistSanctumRecipes,
		TEXT("USchematic_FF_Shop_AlchemistSanctumPack"));

	const TSubclassOf<UFGRecipe> MedievalAutomatonShopRecipes[] = {
		URecipe_FF_MedievalAutomaton::StaticClass(),
		URecipe_FF_AutomatonWaystation::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_MedievalAutomaton::StaticClass(),
		MedievalAutomatonShopRecipes,
		TEXT("USchematic_FF_Shop_MedievalAutomaton"));

	const TSubclassOf<UFGRecipe> FortressDrawbridgeRecipes[] = {
		URecipe_FF_WoodDrawbridge::StaticClass(),
		URecipe_FF_StoneDrawbridge::StaticClass(),
	};
	EnsureNativeSchematicRecipes(
		USchematic_FF_Shop_FortressDrawbridges::StaticClass(),
		FortressDrawbridgeRecipes,
		TEXT("USchematic_FF_Shop_FortressDrawbridges"));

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

	// Unconditionally unlock the free Bard's Guild medieval mixtape on loaded saves,
	// and ensure any purchased paid Soundbox mixtape schematics grant their tapes cleanly.
	if (AFGUnlockSubsystem* UnlockSub = AFGUnlockSubsystem::Get(World))
	{
		TArray<TSubclassOf<UFGTapeData>> UnlockedTapes;
		UnlockSub->GetUnlockedTapes(UnlockedTapes);
		if (!UnlockedTapes.Contains(UTape_FF_MedievalMixtape::StaticClass()))
		{
			UnlockSub->UnlockTape(UTape_FF_MedievalMixtape::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Unlocked free Bard's Guild medieval mixtape on loaded save."));
		}

		struct FPurchasedTapePair
		{
			UClass* SchematicClass;
			UClass* TapeClass;
		};
		const FPurchasedTapePair kPaidTapes[] = {
			{ USchematic_FF_Shop_HearthTavernTape::StaticClass(), UTape_FF_HearthTavern::StaticClass() },
			{ USchematic_FF_Shop_ClockworkBrassTape::StaticClass(), UTape_FF_ClockworkBrass::StaticClass() },
			{ USchematic_FF_Shop_ArcaneSanctumTape::StaticClass(), UTape_FF_ArcaneSanctum::StaticClass() },
		};
		for (const FPurchasedTapePair& Pair : kPaidTapes)
		{
			if (SchematicManager->IsSchematicPurchased(Pair.SchematicClass)
				&& !UnlockedTapes.Contains(Pair.TapeClass))
			{
				UnlockSub->UnlockTape(Pair.TapeClass);
			}
		}
	}
}

void FFantisProgressionPatcher::SyncCompactedCoalBoilerRecipes(UWorld* World)
{
	if (!IsValid(World))
	{
		return;
	}
	AFGSchematicManager* SchematicManager = AFGSchematicManager::Get(World);
	AFGRecipeManager* RecipeManager = AFGRecipeManager::Get(World);
	if (!IsValid(SchematicManager) || !IsValid(RecipeManager) || !SchematicManager->HasAuthority())
	{
		return;
	}

	auto IsPurchasedByPath = [&](const TCHAR* Path, const TCHAR* Label) -> bool
	{
		UClass* Cls = LoadGenericClass(Path, UFGSchematic::StaticClass(), Label);
		return Cls && SchematicManager->IsSchematicPurchased(TSubclassOf<UFGSchematic>(Cls));
	};

	const TSubclassOf<UFGRecipe> EnrichedCoalRecipe = LoadRecipeClass(
		TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_EnrichedCoal.Recipe_Alternate_EnrichedCoal_C"),
		TEXT("SyncCompactedCoal_Recipe"));
	const bool bHasCompactedCoal =
		IsPurchasedByPath(
			TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_compactedCoal.Research_Sulfur_compactedCoal_C"),
			TEXT("SyncCompactedCoal_MAM"))
		|| IsPurchasedByPath(
			TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_EnrichedCoal.Schematic_Alternate_EnrichedCoal_C"),
			TEXT("SyncCompactedCoal_Alt"))
		|| (EnrichedCoalRecipe && RecipeManager->IsRecipeAvailable(EnrichedCoalRecipe));

	// Never revoke recipes already granted on existing saves; only grant when both prerequisites are met.
	const bool bHasSchem4_3 = IsPurchasedByPath(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_4-3.Schematic_4-3_C"),
		TEXT("SyncSteamExpansion_Schem4_3"));

	if (bHasCompactedCoal)
	{
		if (bHasSchem4_3 && !RecipeManager->IsRecipeAvailable(URecipe_FF_Superheat_CompactedCoal::StaticClass()))
		{
			RecipeManager->AddAvailableRecipe(URecipe_FF_Superheat_CompactedCoal::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Granted URecipe_FF_Superheat_CompactedCoal (Compacted Coal + Schematic_4-3 unlocked)."));
		}

		if (IsPurchasedByPath(
			TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_6-5.Schematic_6-5_C"),
			TEXT("SyncCompactedCoal_Schem6_5")))
		{
			if (!RecipeManager->IsRecipeAvailable(URecipe_FF_SuperSteamMk2_CompactedCoal::StaticClass()))
			{
				RecipeManager->AddAvailableRecipe(URecipe_FF_SuperSteamMk2_CompactedCoal::StaticClass());
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisProgressionPatcher: Granted URecipe_FF_SuperSteamMk2_CompactedCoal (Compacted Coal + Schematic_6-5 unlocked)."));
			}
		}

		if (IsPurchasedByPath(
			TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_7-5.Schematic_7-5_C"),
			TEXT("SyncCompactedCoal_Schem7_5")))
		{
			if (!RecipeManager->IsRecipeAvailable(URecipe_FF_SuperSteamMk3_CompactedCoal::StaticClass()))
			{
				RecipeManager->AddAvailableRecipe(URecipe_FF_SuperSteamMk3_CompactedCoal::StaticClass());
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisProgressionPatcher: Granted URecipe_FF_SuperSteamMk3_CompactedCoal (Compacted Coal + Schematic_7-5 unlocked)."));
			}
		}
	}

	// Gate Steam Superheater Alchemical Cinder recipe on Schematic_4-3 + Schematic_5-1 (Distillation Alembic).
	if (bHasSchem4_3 && IsPurchasedByPath(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-1.Schematic_5-1_C"),
		TEXT("SyncSteamExpansion_Schem5_1")))
	{
		if (!RecipeManager->IsRecipeAvailable(URecipe_FF_Superheat_Cinder::StaticClass()))
		{
			RecipeManager->AddAvailableRecipe(URecipe_FF_Superheat_Cinder::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Granted URecipe_FF_Superheat_Cinder (Schematic_4-3 + Schematic_5-1 unlocked)."));
		}
	}

	// Gate Aether-Fired Boiler Verdant Spirits (Schematic_5-4) and Turbofuel Spirits (Turbofuel research/alts) on Schematic_5-5.
	if (IsPurchasedByPath(
		TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-5.Schematic_5-5_C"),
		TEXT("SyncSteamExpansion_Schem5_5")))
	{
		const TSubclassOf<UFGRecipe> LiquidBiofuelRecipe = LoadRecipeClass(
			TEXT("/Game/FactoryGame/Recipes/OilRefinery/Recipe_LiquidBiofuel.Recipe_LiquidBiofuel_C"),
			TEXT("SyncSteamExpansion_VerdantRecipe"));
		const bool bHasVerdantSpirits =
			IsPurchasedByPath(
				TEXT("/Game/FactoryGame/Schematics/Progression/Schematic_5-4.Schematic_5-4_C"),
				TEXT("SyncSteamExpansion_Schem5_4"))
			|| (LiquidBiofuelRecipe && RecipeManager->IsRecipeAvailable(LiquidBiofuelRecipe));

		if (bHasVerdantSpirits && !RecipeManager->IsRecipeAvailable(URecipe_FF_AetherBoiler_Verdant::StaticClass()))
		{
			RecipeManager->AddAvailableRecipe(URecipe_FF_AetherBoiler_Verdant::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Granted URecipe_FF_AetherBoiler_Verdant (Schematic_5-5 + Schematic_5-4 unlocked)."));
		}

		const TSubclassOf<UFGRecipe> TurbofuelRecipe = LoadRecipeClass(
			TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/Parts/Recipe_Alternate_Turbofuel.Recipe_Alternate_Turbofuel_C"),
			TEXT("SyncSteamExpansion_TurbofuelRecipe"));
		const TSubclassOf<UFGRecipe> TurboHeavyRecipe = LoadRecipeClass(
			TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update3/Recipe_Alternate_TurboHeavyFuel.Recipe_Alternate_TurboHeavyFuel_C"),
			TEXT("SyncSteamExpansion_TurboHeavyRecipe"));
		const TSubclassOf<UFGRecipe> TurboBlendRecipe = LoadRecipeClass(
			TEXT("/Game/FactoryGame/Recipes/AlternateRecipes/New_Update4/Recipe_Alternate_TurboBlendFuel.Recipe_Alternate_TurboBlendFuel_C"),
			TEXT("SyncSteamExpansion_TurboBlendRecipe"));
		const bool bHasTurbofuel =
			IsPurchasedByPath(
				TEXT("/Game/FactoryGame/Schematics/Research/Sulfur_RS/Research_Sulfur_TurboFuel.Research_Sulfur_TurboFuel_C"),
				TEXT("SyncSteamExpansion_TurboMAM"))
			|| IsPurchasedByPath(
				TEXT("/Game/FactoryGame/Schematics/Alternate/Parts/Schematic_Alternate_TurboFuel.Schematic_Alternate_TurboFuel_C"),
				TEXT("SyncSteamExpansion_TurboAlt"))
			|| IsPurchasedByPath(
				TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update3/Schematic_Alternate_TurboHeavyFuel.Schematic_Alternate_TurboHeavyFuel_C"),
				TEXT("SyncSteamExpansion_TurboHeavyAlt"))
			|| IsPurchasedByPath(
				TEXT("/Game/FactoryGame/Schematics/Alternate/New_Update4/Schematic_Alternate_TurboBlendFuel.Schematic_Alternate_TurboBlendFuel_C"),
				TEXT("SyncSteamExpansion_TurboBlendAlt"))
			|| (TurbofuelRecipe && RecipeManager->IsRecipeAvailable(TurbofuelRecipe))
			|| (TurboHeavyRecipe && RecipeManager->IsRecipeAvailable(TurboHeavyRecipe))
			|| (TurboBlendRecipe && RecipeManager->IsRecipeAvailable(TurboBlendRecipe));

		if (bHasTurbofuel && !RecipeManager->IsRecipeAvailable(URecipe_FF_AetherBoiler_Turbofuel::StaticClass()))
		{
			RecipeManager->AddAvailableRecipe(URecipe_FF_AetherBoiler_Turbofuel::StaticClass());
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisProgressionPatcher: Granted URecipe_FF_AetherBoiler_Turbofuel (Schematic_5-5 + Turbofuel unlocked)."));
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
		{
			UDesc_FF_MedievalAutomaton::StaticClass(),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Proxy.SM_FF_MedievalAutomaton_Proxy"),
			TEXT("SM_FF_MedievalAutomaton_Proxy"),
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

void FFantisProgressionPatcher::SetShowVanillaNamesInTooltips(const bool bEnable)
{
	if (GShowVanillaNamesInTooltips == bEnable && GTooltipEntries.Num() == 0)
	{
		return;
	}
	GShowVanillaNamesInTooltips = bEnable;

	for (auto It = GTooltipEntries.CreateIterator(); It; ++It)
	{
		UObject* CDO = It.Key().Get();
		if (!IsValid(CDO))
		{
			It.RemoveCurrent();
			continue;
		}
		ApplyFormattedDescriptionToCDO(CDO, It.Value(), bEnable);
	}

	for (auto It = GShopSyncedSchematics.CreateIterator(); It; ++It)
	{
		UFGSchematic* SchemCDO = It.Key().Get();
		UClass* ItemClass = It.Value().Get();
		if (!IsValid(SchemCDO) || !IsValid(ItemClass))
		{
			It.RemoveCurrent();
			continue;
		}
		const FText ItemDesc = UFGItemDescriptor::GetItemDescription(TSubclassOf<UFGItemDescriptor>(ItemClass));
		if (!ItemDesc.IsEmpty())
		{
			SchemCDO->mDescription = ItemDesc;
		}
	}

	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("FFantisProgressionPatcher: ShowVanillaNamesInTooltips=%s (refreshed %d tooltip entries, %d shop schematics)."),
		bEnable ? TEXT("true") : TEXT("false"),
		GTooltipEntries.Num(),
		GShopSyncedSchematics.Num());
}

bool FFantisProgressionPatcher::GetShowVanillaNamesInTooltips()
{
	return GShowVanillaNamesInTooltips;
}

void FFantisProgressionPatcher::SyncTooltipConfigFromManager(const UConfigManager* ConfigManager)
{
	if (!IsValid(ConfigManager))
	{
		return;
	}
	const FConfigId ConfigId{ TEXT("FantisFactory"), TEXT("") };
	UConfigPropertySection* RootSection = ConfigManager->GetConfigurationRootSection(ConfigId);
	if (!IsValid(RootSection))
	{
		return;
	}
	bool bShowVanillaNames = false;
	if (const TObjectPtr<UConfigProperty>* FoundProp = RootSection->SectionProperties.Find(UFFModConfiguration::kShowVanillaNamesKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundProp->Get()))
		{
			bShowVanillaNames = BoolProp->Value;
		}
	}
	SetShowVanillaNamesInTooltips(bShowVanillaNames);
	bool bTemporalLeechField = true;
	if (const TObjectPtr<UConfigProperty>* FoundTemporal = RootSection->SectionProperties.Find(UFFModConfiguration::kEnableTemporalLeechFieldKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundTemporal->Get()))
		{
			bTemporalLeechField = BoolProp->Value;
		}
	}
	FFantisVisualPatcher::SetTemporalLeechFieldEnabled(bTemporalLeechField);
	bool bPhotosensitiveMode = false;
	if (const TObjectPtr<UConfigProperty>* FoundPhotosensitive = RootSection->SectionProperties.Find(UFFModConfiguration::kEnablePhotosensitiveModeKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundPhotosensitive->Get()))
		{
			bPhotosensitiveMode = BoolProp->Value;
		}
	}
	FFantisVisualPatcher::SetPhotosensitiveModeEnabled(bPhotosensitiveMode);
	bool bEnableEldritchPatrol = true;
	if (const TObjectPtr<UConfigProperty>* FoundEldritch = RootSection->SectionProperties.Find(UFFModConfiguration::kEnablePostGameEldritchPatrolKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundEldritch->Get()))
		{
			bEnableEldritchPatrol = BoolProp->Value;
		}
	}
	FFantisVisualPatcher::SetPostGameEldritchPatrolEnabled(bEnableEldritchPatrol);
	int32 OutfitStyleIndex = static_cast<int32>(EFFPioneerOutfitStyle::ArcaneArchmage);
	if (const TObjectPtr<UConfigProperty>* FoundOutfit = RootSection->SectionProperties.Find(UFFModConfiguration::kPioneerOutfitStyleKey))
	{
		if (const UConfigPropertyInteger* IntProp = Cast<UConfigPropertyInteger>(FoundOutfit->Get()))
		{
			OutfitStyleIndex = IntProp->Value;
		}
	}
	bool bShowOutfitCloak = true;
	if (const TObjectPtr<UConfigProperty>* FoundCloak = RootSection->SectionProperties.Find(UFFModConfiguration::kShowOutfitCloakKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundCloak->Get()))
		{
			bShowOutfitCloak = BoolProp->Value;
		}
	}
	FFantisVisualPatcher::SetPioneerOutfitConfig(OutfitStyleIndex, bShowOutfitCloak);
	FFantisIconPatcher::SyncConfigFromManager(ConfigManager);
	FFantisUIThemePatcher::SyncConfigFromManager(ConfigManager);
	FFantisMainMenuVideoPatcher::SyncConfigFromManager(ConfigManager);
}

void FFantisProgressionPatcher::SyncTooltipConfigFromGameInstance(UGameInstance* GameInstance)
{
	if (!IsValid(GameInstance))
	{
		return;
	}
	SyncTooltipConfigFromManager(GameInstance->GetSubsystem<UConfigManager>());
}

void FFantisProgressionPatcher::SyncTooltipConfigFromWorld(UWorld* World)
{
	if (!IsValid(World))
	{
		return;
	}
	SyncTooltipConfigFromGameInstance(World->GetGameInstance());
}

void FFantisProgressionPatcher::ScrubUnpatchedBuildableTooltips()
{
	auto ScrubSciFiText = [](FString& Text) -> bool
	{
		const FString Original = Text;
		Text.ReplaceInline(TEXT("FICSIT\u2122"), TEXT("Guild"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("FICSIT"), TEXT("Guild"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("AWESOME Shop"), TEXT("Guild Shop"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("AWESOME Sink"), TEXT("Guild Tribute Kiln"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Boombox Tapes"), TEXT("Soundbox Scrolls"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Boombox Tape"), TEXT("Soundbox Scroll"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Boombox"), TEXT("Bardic Soundbox"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Somersloop"), TEXT("Astral Relic"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Nuclear Waste"), TEXT("Void Waste"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Pioneers"), TEXT("Artificers"), ESearchCase::CaseSensitive);
		Text.ReplaceInline(TEXT("pioneers"), TEXT("artificers"), ESearchCase::CaseSensitive);
		Text.ReplaceInline(TEXT("Pioneer"), TEXT("Artificer"), ESearchCase::CaseSensitive);
		Text.ReplaceInline(TEXT("pioneer"), TEXT("artificer"), ESearchCase::CaseSensitive);
		Text.ReplaceInline(TEXT("your factory"), TEXT("your workshops"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("a factory"), TEXT("a workshop"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("factory designs"), TEXT("guild designs"), ESearchCase::IgnoreCase);
		Text.ReplaceInline(TEXT("Blueprints"), TEXT("Drafting Plans"), ESearchCase::CaseSensitive);
		Text.ReplaceInline(TEXT("Blueprint"), TEXT("Drafting Plan"), ESearchCase::CaseSensitive);
		return Text != Original;
	};

	int32 ScrubbedCount = 0;
	int32 ScrubbedSchematicsCount = 0;
	for (TObjectIterator<UClass> It; It; ++It)
	{
		UClass* Cls = *It;
		if (!IsValid(Cls)
			|| Cls->HasAnyClassFlags(CLASS_Abstract | CLASS_NewerVersionExists))
		{
			continue;
		}
		const FString ClassName = Cls->GetName();
		if (ClassName.StartsWith(TEXT("SKEL_")) || ClassName.StartsWith(TEXT("REINST_")))
		{
			continue;
		}
		const FString PathName = Cls->GetPathName();

		if (Cls->IsChildOf(AFGBuildable::StaticClass()) && PathName.StartsWith(TEXT("/Game/FactoryGame/Buildable/")))
		{
			AFGBuildable* CDO = Cast<AFGBuildable>(Cls->GetDefaultObject(false));
			if (!IsValid(CDO) || GTooltipEntries.Contains(CDO))
			{
				continue;
			}

			FString DescStr = CDO->mDescription.ToString();
			FString NameStr = CDO->mDisplayName.ToString();
			const FString VanillaNameStr = NameStr;
			const bool bDescChanged = !DescStr.IsEmpty() && ScrubSciFiText(DescStr);
			const bool bNameChanged = !NameStr.IsEmpty() && ScrubSciFiText(NameStr);
			if (!bDescChanged && !bNameChanged)
			{
				continue;
			}

			if (bNameChanged)
			{
				CDO->mDisplayName = FText::FromString(NameStr);
			}
			RegisterAndApplyTooltipEntry(CDO, EFFTooltipTargetKind::Buildable, VanillaNameStr, NameStr, DescStr);
			++ScrubbedCount;
			continue;
		}

		if (Cls->IsChildOf(UFGSchematic::StaticClass()) && PathName.StartsWith(TEXT("/Game/FactoryGame/Schematics/")))
		{
			UFGSchematic* SchemCDO = Cast<UFGSchematic>(Cls->GetDefaultObject(false));
			if (!IsValid(SchemCDO) || GPatchedSchematics.Contains(SchemCDO) || GShopSyncedSchematics.Contains(SchemCDO))
			{
				continue;
			}
			FString NameStr = SchemCDO->mDisplayName.ToString();
			FString DescStr = SchemCDO->mDescription.ToString();
			const bool bNameChanged = !NameStr.IsEmpty() && ScrubSciFiText(NameStr);
			const bool bDescChanged = !DescStr.IsEmpty() && ScrubSciFiText(DescStr);
			if (bNameChanged)
			{
				SchemCDO->mDisplayName = FText::FromString(NameStr);
			}
			if (bDescChanged)
			{
				SchemCDO->mDescription = FText::FromString(DescStr);
			}
			if (bNameChanged || bDescChanged)
			{
				++ScrubbedSchematicsCount;
			}
		}
	}

	if (ScrubbedCount > 0 || ScrubbedSchematicsCount > 0)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisProgressionPatcher: Scrubbed %d unpatched vanilla buildable tooltips and %d unpatched vanilla schematics."),
			ScrubbedCount, ScrubbedSchematicsCount);
	}
}

void FFantisProgressionPatcher::InstallRuntimeHooks()
{
	if (!WITH_EDITOR && !GIsEditor && !IsRunningCommandlet())
	{
		if (!GConveyorItemDescriptorsHandle.IsValid())
		{
			GConveyorItemDescriptorsHandle = AFGConveyorChainSubsystem::GetAdditionalItemDescriptors.AddStatic(
				&FFantisProgressionPatcher::OnGatherAdditionalConveyorItemDescriptors);
			UE_LOG(
				LogFantisFactory,
				Log,
				TEXT("FFantisProgressionPatcher: Bound AFGConveyorChainSubsystem::GetAdditionalItemDescriptors for custom C++ conveyor items."));
		}

		if (!GConfigDirtyHookHandle.IsValid())
		{
			GConfigDirtyHookHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
				UConfigManager,
				MarkConfigurationDirty,
				[](UConfigManager* Self, const FConfigId& ConfigId)
				{
					if (ConfigId.ModReference == TEXT("FantisFactory"))
					{
						FFantisProgressionPatcher::SyncTooltipConfigFromManager(Self);
					}
				});
			UE_LOG(
				LogFantisFactory,
				Log,
				TEXT("FFantisProgressionPatcher: Bound UConfigManager::MarkConfigurationDirty for live tooltip config updates."));
		}

		if (!GConfigReloadHookHandle.IsValid())
		{
			GConfigReloadHookHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
				UConfigManager,
				ReloadModConfigurations,
				[](UConfigManager* Self)
				{
					FFantisProgressionPatcher::SyncTooltipConfigFromManager(Self);
				});
			UE_LOG(
				LogFantisFactory,
				Log,
				TEXT("FFantisProgressionPatcher: Bound UConfigManager::ReloadModConfigurations for live config reload sync."));
		}
	}
}

void FFantisProgressionPatcher::UninstallRuntimeHooks()
{
	if (GConveyorItemDescriptorsHandle.IsValid())
	{
		AFGConveyorChainSubsystem::GetAdditionalItemDescriptors.Remove(GConveyorItemDescriptorsHandle);
		GConveyorItemDescriptorsHandle.Reset();
	}
	if (GConfigDirtyHookHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UConfigManager, MarkConfigurationDirty, GConfigDirtyHookHandle);
		GConfigDirtyHookHandle.Reset();
	}
	if (GConfigReloadHookHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UConfigManager, ReloadModConfigurations, GConfigReloadHookHandle);
		GConfigReloadHookHandle.Reset();
	}
}
