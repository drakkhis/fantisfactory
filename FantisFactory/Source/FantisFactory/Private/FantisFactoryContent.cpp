#include "FantisFactoryContent.h"

#include "FantisFactoryModule.h"
#include "FantisVisualPatcher.h"

UFantisFactoryGameWorldModule::UFantisFactoryGameWorldModule()
{
	bRootModule = true;
}

void UFantisFactoryGameWorldModule::DispatchLifecycleEvent(ELifecyclePhase Phase)
{
	if (Phase == ELifecyclePhase::CONSTRUCTION)
	{
		FFantisVisualPatcher::ApplyAllVisualOverrides();
	}
	else if (Phase == ELifecyclePhase::INITIALIZATION)
	{
		UE_LOG(LogFantisFactory, Log, TEXT("FantisFactory GameWorldModule initialized."));
	}

	Super::DispatchLifecycleEvent(Phase);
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
	}

	Super::DispatchLifecycleEvent(Phase);
}
