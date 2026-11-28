#pragma once

#include "CoreMinimal.h"

/**
 * Patches vanilla Satisfactory ADA senders, UFGMessage assets, and UFGAudioMessage
 * playback at runtime with Master Aldric fantasy texts and synthesized voiceovers.
 */
class FANTISFACTORY_API FFantisNarrativePatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllNarrativeOverrides();
};
