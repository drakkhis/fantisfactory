#include "FantisFactoryContent.h"

#include "FantisFactoryModule.h"
#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"

UFantisFactoryGameWorldModule::UFantisFactoryGameWorldModule()
{
	bRootModule = true;
	mSchematics.AddUnique(USchematic_FF_WoodcuttersAxe::StaticClass());
	mSchematics.AddUnique(USchematic_FF_WindPower::StaticClass());
	mSchematics.AddUnique(USchematic_FF_MechanizedLogging::StaticClass());
}

void UFantisFactoryGameWorldModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::CONSTRUCTION)
	{
		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
	}
	else if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		UE_LOG(LogFantisFactory, Log, TEXT("FantisFactory GameWorldModule initialized."));
	}

	Super::DispatchLifecycleEvent(Phase);

	if (Phase == ELifecyclePhase::POST_INITIALIZATION)
	{
		FFantisProgressionPatcher::ReconcileLoadedSaveRecipes(GetWorld());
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
		FFantisVisualPatcher::ApplyAllVisualOverrides();
		FFantisProgressionPatcher::ApplyAllProgressionOverrides();
	}

	Super::DispatchLifecycleEvent(Phase);
}
