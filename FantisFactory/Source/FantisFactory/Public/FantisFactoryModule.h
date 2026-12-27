#pragma once

#include "CoreMinimal.h"
#include "Logging/LogMacros.h"
#include "Modules/ModuleManager.h"

class UObject;

FANTISFACTORY_API DECLARE_LOG_CATEGORY_EXTERN(LogFantisFactory, Log, All);

/**
 * Runtime module interface for FantisFactory — Medieval Fantasy & Magic Overhaul.
 */
class FFantisFactoryModule : public IModuleInterface
{
public:
	virtual void StartupModule() override;
	virtual void ShutdownModule() override;

	/** Roots a runtime-loaded asset via FGCObject so Disregard-for-GC CDO references are never collected. */
	static void KeepAssetAlive(UObject* Object);
};
