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

	static void PatchOutroSequence();
	static float GetOutroVoiceLeadInSec();
	static bool StartOutroVoice(class UWorld* World, float StartOffsetSec = 0.0f);
	static void StopOutroVoice();
	static bool IsOutroVoiceActive();
};
