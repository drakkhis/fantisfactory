#include "FantisFactoryContent.h"

#include "FantisAudioPatcher.h"
#include "FFModConfiguration.h"
#include "FantisFactoryModule.h"
#include "FantisNarrativePatcher.h"
#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"
#include "UI/FantisIconPatcher.h"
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
}

void UFantisFactoryGameWorldModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::CONSTRUCTION)
	{
		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisAudioPatcher::ApplyAllAudioOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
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
		FFantisVisualPatcher::SweepWorldCrashSitesAndPickups(GetWorld());
	}
}

UFantisFactoryGameInstanceModule::UFantisFactoryGameInstanceModule()
{
	bRootModule = true;
}

void UFantisFactoryGameInstanceModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		UFFModConfiguration::EnsureInitialized();
		ModConfigurations.AddUnique(UFFModConfiguration::StaticClass());
		FFantisIconPatcher::RegisterPrimaryIconLibraryAsset();

		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisAudioPatcher::ApplyAllAudioOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
		FFantisNarrativePatcher::ApplyAllNarrativeOverrides();
	}

	Super::DispatchLifecycleEvent(Phase);

	if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		FFantisProgressionPatcher::SyncTooltipConfigFromGameInstance(GetGameInstance());
		FFantisIconPatcher::SyncConfigFromGameInstance(GetGameInstance());
		FFantisUIThemePatcher::SyncConfigFromGameInstance(GetGameInstance());
		FFantisUIThemePatcher::ApplyAllUIThemeOverrides();
	}
}
