#pragma once

#include "CoreMinimal.h"

/**
 * Client-only runtime HUD hover tooltip controller that surfaces vanilla Widget_Tooltip_C
 * popups when hovering Space Elevator (Spire Phase), Active Milestone, and To-Do List item icons.
 */
class FANTISFACTORY_API FFantisHudTooltipPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
};
