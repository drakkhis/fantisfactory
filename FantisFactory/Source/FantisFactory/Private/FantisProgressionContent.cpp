#include "FantisProgressionContent.h"

#include "CoreGlobals.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "FGCategory.h"
#include "FGItemCategory.h"
#include "FGRecipeManager.h"
#include "FGSchematicCategory.h"
#include "FGSchematicManager.h"
#include "FantisFactoryModule.h"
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
	if (TSubclassOf<UFGItemDescriptor> ItemClass = LoadItemDescriptor(DescPath, Label))
	{
		OutList.Emplace(ItemClass, Amount);
	}
}
} // namespace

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

	// 6. Patch Tier 2 Schematic_2-2 ("Obstacle Clearing" -> "Solid Biofuel Refinement"):
	//    Remove Recipe_Chainsaw_C while keeping Solid Biofuel (Recipe_Biofuel_C) and Inventory Slots intact.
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
				"Schematic_SolidBiofuelRefinement_Name",
				"Solid Biofuel Refinement");

#if !UE_SERVER
			ApplySchematicIcons(
				Schem2_2CDO,
				TEXT("/Game/FactoryGame/Resource/Parts/SolidBiofuel/UI/IconDesc_SolidBiofuel_256.IconDesc_SolidBiofuel_256"),
				TEXT("/Game/FactoryGame/Resource/Parts/SolidBiofuel/UI/IconDesc_SolidBiofuel_64.IconDesc_SolidBiofuel_64"),
				FVector2f(256.0f, 256.0f),
				TEXT("SolidBiofuelSchematicIcon"));
#endif
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisProgressionPatcher: Configured Woodcutter's Axe (Tier 0, AxeStackSize=%d), renamed Schematic_2-2 to Solid Biofuel Refinement, and moved Chainsaw to Mechanized Logging (Tier 3)."),
		UFGItemDescriptor::GetStackSize(UDesc_FF_WoodcuttersAxe::StaticClass()));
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
