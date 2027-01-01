#include "FantisFactoryModule.h"

#include "CoreGlobals.h"
#include "Buildables/FFBuildableAutomatonWaystation.h"
#include "Buildables/FFBuildableDrawbridge.h"
#include "Buildables/FFBuildableShopPacks.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "FantisAudioPatcher.h"
#include "FantisMaterialFinishes.h"
#include "FantisNarrativePatcher.h"
#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"
#include "UI/FantisCondensingTurbineUIPatcher.h"
#include "UI/FantisIconPatcher.h"
#include "UI/FantisMainMenuVideoPatcher.h"
#include "UI/FantisSignAutoFillPatcher.h"
#include "UI/FantisUIThemePatcher.h"
#include "Misc/CoreMiscDefines.h"
#include "UObject/GCObject.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY(LogFantisFactory);

namespace
{
class FFantisFactoryAssetRooter final : public FGCObject
{
public:
	void Add(UObject* Object)
	{
		if (IsValid(Object))
		{
			KeepAliveObjects.AddUnique(Object);
		}
	}

	void Reset()
	{
		KeepAliveObjects.Reset();
	}

	virtual void AddReferencedObjects(FReferenceCollector& Collector) override
	{
		Collector.AddReferencedObjects(KeepAliveObjects);
	}

	virtual FString GetReferencerName() const override
	{
		return TEXT("FFantisFactoryAssetRooter");
	}

private:
	TArray<TObjectPtr<UObject>> KeepAliveObjects;
};

TUniquePtr<FFantisFactoryAssetRooter> GFantisFactoryAssetRooter;
} // namespace

void FFantisFactoryModule::StartupModule()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (!bIsEditorBuild && !GIsEditor && !IsRunningCommandlet())
	{
		FFantisProgressionPatcher::InstallRuntimeHooks();
		AFFBuildableAutomatonWaystation::InstallRuntimeHooks();
		AFFBuildableDrawbridgeBase::InstallRuntimeHooks();
		FFantisShopPacksRuntime::InstallRuntimeHooks();
		AFFWoodcuttersAxe::InstallRuntimeHooks();
		FFantisVisualPatcher::InstallRuntimeHooks();
		FFantisMaterialFinishRuntime::InstallRuntimeHooks();
		FFantisAudioPatcher::InstallRuntimeHooks();
		FFantisNarrativePatcher::InstallRuntimeHooks();
		FFantisIconPatcher::InstallRuntimeHooks();
		FFantisUIThemePatcher::InstallRuntimeHooks();
		FFantisSignAutoFillPatcher::InstallRuntimeHooks();
		FFantisCondensingTurbineUIPatcher::InstallRuntimeHooks();
		FFantisMainMenuVideoPatcher::InstallRuntimeHooks();
		UE_LOG(LogFantisFactory, Log, TEXT("FantisFactory runtime module initialized."));
	}
	else
	{
		UE_LOG(LogFantisFactory, Log, TEXT("FantisFactory module initialized (Editor/Commandlet; runtime hooks skipped)."));
	}
}

void FFantisFactoryModule::KeepAssetAlive(UObject* Object)
{
	if (!IsValid(Object) || IsRunningCommandlet() || IsEngineExitRequested() || !IsInGameThread())
	{
		return;
	}
	if (!GFantisFactoryAssetRooter)
	{
		GFantisFactoryAssetRooter = MakeUnique<FFantisFactoryAssetRooter>();
	}
	GFantisFactoryAssetRooter->Add(Object);
}

void FFantisFactoryModule::ShutdownModule()
{
	FFantisMainMenuVideoPatcher::UninstallRuntimeHooks();
	FFantisCondensingTurbineUIPatcher::UninstallRuntimeHooks();
	FFantisSignAutoFillPatcher::UninstallRuntimeHooks();
	FFantisUIThemePatcher::UninstallRuntimeHooks();
	FFantisIconPatcher::UninstallRuntimeHooks();
	FFantisNarrativePatcher::UninstallRuntimeHooks();
	FFantisAudioPatcher::UninstallRuntimeHooks();
	FFantisMaterialFinishRuntime::UninstallRuntimeHooks();
	FFantisVisualPatcher::UninstallRuntimeHooks();
	AFFWoodcuttersAxe::UninstallRuntimeHooks();
	FFantisShopPacksRuntime::UninstallRuntimeHooks();
	AFFBuildableDrawbridgeBase::UninstallRuntimeHooks();
	AFFBuildableAutomatonWaystation::UninstallRuntimeHooks();
	FFantisProgressionPatcher::UninstallRuntimeHooks();
	if (GFantisFactoryAssetRooter)
	{
		GFantisFactoryAssetRooter->Reset();
		GFantisFactoryAssetRooter.Reset();
	}
}

IMPLEMENT_MODULE(FFantisFactoryModule, FantisFactory)
