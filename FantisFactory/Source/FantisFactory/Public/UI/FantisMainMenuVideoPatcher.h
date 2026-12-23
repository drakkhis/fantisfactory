#pragma once

#include "CoreMinimal.h"

class UConfigManager;

/**
 * Client-only, zero-shader Main Menu looped video backdrop streamer.
 * Decodes JPEG frame sequences from FantisFactoryMedia/Movies/MainMenuFrames/
 * on a background worker thread and uploads them directly into a transient
 * UTexture2D bound to a fullscreen Slate SImage at viewport ZOrder = -100.
 */
class FANTISFACTORY_API FFantisMainMenuVideoPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	static bool IsMainMenuVideoEnabled();
	static void SetMainMenuVideoEnabled(bool bEnabled);
	static void SyncConfigFromManager(const UConfigManager* ConfigManager);
};
