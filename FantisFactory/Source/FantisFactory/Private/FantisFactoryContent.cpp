#include "FantisFactoryContent.h"

#include "Buildables/FFBuildableShopPacks.h"
#include "Buildables/FFDrawbridgeRCO.h"
#include "FantisAudioPatcher.h"
#include "FFModConfiguration.h"
#include "FantisFactoryModule.h"
#include "FantisMaterialFinishes.h"
#include "FantisNarrativePatcher.h"
#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"
#include "Configuration/ConfigManager.h"
#include "Engine/GameInstance.h"
#include "FGSchematicManager.h"
#include "UI/FantisIconPatcher.h"
#include "UI/FantisMainMenuVideoPatcher.h"
#include "UI/FantisUIThemePatcher.h"

UFantisFactoryGameWorldModule::UFantisFactoryGameWorldModule()
{
	bRootModule = true;
	mSchematics.AddUnique(USchematic_FF_WoodcuttersAxe::StaticClass());
	mSchematics.AddUnique(USchematic_FF_WindPower::StaticClass());
	mSchematics.AddUnique(USchematic_FF_MechanizedLogging::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_RefinedBrassIngot::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamVulcanizedRubber::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamSteelGirders::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SuperSteamSteel::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_HydrothermalQuartz::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_AutoclavedSlurry::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamCrackedSpirits::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamAquaRegia::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamAstralLattice::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamChronoShard::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Alternate_SteamSingularityVessel::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_MedievalMixtape::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_HearthTavernTape::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_ClockworkBrassTape::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_ArcaneSanctumTape::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_TorchlightPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_GuildDecorPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_TownCommonsPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_QuarrySmithyPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_GarrisonTrainingPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_DragonTrophyPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_DragonHeadReward::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_AlchemistSanctumPack::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_MedievalAutomaton::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_FortressDrawbridges::StaticClass());
	mSchematics.AddUnique(USchematic_FF_CustomizerFinishes_Starter::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Timber1::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Timber2::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Stone1::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Stone2::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Metal1::StaticClass());
	mSchematics.AddUnique(USchematic_FF_Shop_Finishes_Metal2::StaticClass());
	ModSubsystems.AddUnique(AFFMaterialFinishSubsystem::StaticClass());
}

void UFantisFactoryGameWorldModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::CONSTRUCTION)
	{
		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisAudioPatcher::ApplyAllAudioOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
		FFantisMaterialFinishRuntime::AssignSkinActorDataBitmasksToAllBuildables();
		FFantisNarrativePatcher::ApplyAllNarrativeOverrides();
	}
	else if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		FFantisProgressionPatcher::RegisterResourceSinkPoints(GetWorld(), GetOwnerModReference());
		UE_LOG(LogFantisFactory, Log, TEXT("FantisFactory GameWorldModule initialized."));
	}

	Super::DispatchLifecycleEvent(Phase);

	if (Phase == ELifecyclePhase::POST_INITIALIZATION)
	{
		FFantisProgressionPatcher::ScrubUnpatchedBuildableTooltips();
		FFantisProgressionPatcher::SyncTooltipConfigFromWorld(GetWorld());
		FFantisIconPatcher::SyncConfigFromWorld(GetWorld());
		FFantisUIThemePatcher::SyncConfigFromWorld(GetWorld());
		FFantisUIThemePatcher::ApplyAllUIThemeOverrides();
		FFantisProgressionPatcher::ReconcileLoadedSaveRecipes(GetWorld());
		FFantisProgressionPatcher::SyncAwesomeShopSchematicsInWorld(GetWorld());
		FFantisMaterialFinishRuntime::EnsureStarterFinishesGranted(GetWorld());
		FFantisMaterialFinishRuntime::SyncSkinClassesForWorld(GetWorld());
		FFantisVisualPatcher::SweepWorldCrashSitesAndPickups(GetWorld());

		if (AFGSchematicManager* SchemMgr = AFGSchematicManager::Get(GetWorld()))
		{
			if (SchemMgr->HasAuthority())
			{
				SchemMgr->PurchasedSchematicDelegate.AddUniqueDynamic(
					this, &UFantisFactoryGameWorldModule::OnWorldSchematicPurchased);
			}
		}
	}
}

void UFantisFactoryGameWorldModule::OnWorldSchematicPurchased(TSubclassOf<UFGSchematic> PurchasedSchematic)
{
	(void)PurchasedSchematic;
	FFantisProgressionPatcher::SyncCompactedCoalBoilerRecipes(GetWorld());
	FFantisMaterialFinishRuntime::EnsureStarterFinishesGranted(GetWorld());
}

UFantisFactoryGameInstanceModule::UFantisFactoryGameInstanceModule()
{
	bRootModule = true;
	RemoteCallObjects.AddUnique(UFFShopPacksRCO::StaticClass());
	RemoteCallObjects.AddUnique(UFFDrawbridgeRCO::StaticClass());
}

void UFantisFactoryGameInstanceModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		UFFModConfiguration::EnsureInitialized();
		ModConfigurations.AddUnique(UFFModConfiguration::StaticClass());
		FFantisIconPatcher::RegisterPrimaryIconLibraryAsset();
	}

	Super::DispatchLifecycleEvent(Phase);

	if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		// Sync saved Mod Options (High-Contrast Icons, Steampunk UI, Main Menu Video, Vanilla Tooltips)
		// BEFORE ApplyAll*Overrides() so High-Contrast mode never double-loads ~900 standard icons on boot.
		if (UGameInstance* GI = GetGameInstance())
		{
			FFantisProgressionPatcher::SyncTooltipConfigFromGameInstance(GI);
			FFantisIconPatcher::SyncConfigFromGameInstance(GI);
			FFantisUIThemePatcher::SyncConfigFromGameInstance(GI);
			FFantisMainMenuVideoPatcher::SyncConfigFromManager(GI->GetSubsystem<UConfigManager>());
		}

		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisAudioPatcher::ApplyAllAudioOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
		FFantisMaterialFinishRuntime::AssignSkinActorDataBitmasksToAllBuildables();
		FFantisNarrativePatcher::ApplyAllNarrativeOverrides();
		FFantisUIThemePatcher::ApplyAllUIThemeOverrides();
	}
}
