#pragma once

#include "CoreMinimal.h"

class UConfigManager;
class UGameInstance;
class UUserWidget;
class UWorld;

/**
 * Runtime Magical Steampunk Wood UI/UX Overhaul patcher for Satisfactory 1.2+.
 * Patches vanilla UWidgetTree archetypes and live UUserWidget instances on the
 * client with 9-slice Mahogany/AgedOak/Vellum/Brass brushes, glass vacuum-tube
 * progress bars, notched wood/brass sliders, and tactile HUD/menu styling.
 */
class FANTISFACTORY_API FFantisUIThemePatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllUIThemeOverrides();

	static void SetSteampunkUIEnabled(bool bEnable);
	static bool IsSteampunkUIEnabled();
	static void RefreshWidgetTheme(UUserWidget* Widget);
	static void SyncConfigFromManager(const UConfigManager* ConfigManager);
	static void SyncConfigFromGameInstance(UGameInstance* GameInstance);
	static void SyncConfigFromWorld(UWorld* World);

	/**
	 * Renders an offscreen Slate showcase of the Magical Steampunk Wood UI kit
	 * using UE5 FWidgetRenderer (when Vulkan RHI is active) for visual QA.
	 */
	static bool RunUIThemeVisualQA(const FString& OutputPngPath);
};
