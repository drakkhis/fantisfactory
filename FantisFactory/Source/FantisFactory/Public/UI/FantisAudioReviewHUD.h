#pragma once

#include "CoreMinimal.h"

/**
 * In-game Slate HUD for browsing, filtering, sorting, playing, and flagging
 * Master Aldric & 2-way Alien narrative audio clips for review.
 *
 * Toggle in-game with F9 or console command `ff.AudioReview`.
 * Flags and notes auto-save to `<Saved>/FantisFactory_AudioReviewFlags.{json,csv}`.
 */
class FANTISFACTORY_API FFantisAudioReviewHUD
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	static void ToggleHUD(class UWorld* World = nullptr);
	static void OpenHUD(class UWorld* World = nullptr);
	static void CloseHUD();
	static bool IsHUDOpen();
};
