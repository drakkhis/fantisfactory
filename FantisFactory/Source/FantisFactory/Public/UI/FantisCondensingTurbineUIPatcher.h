#pragma once

#include "CoreMinimal.h"

/**
 * Runtime UMG patcher that injects:
 * 1) A compact Warm Condensate exhaust gauge card into live Widget_Generator_C instances
 *    whenever the inspected generator is an AFFBuildableCondensingSteamTurbine
 *    (Condensing Mithril Turbine / Condensing Astral Dynamo).
 * 2) A compact amber/red NO POWER badge into live Widget_Manufacturing_C instances
 *    whenever the inspected building is an unpowered AFFBuildableCoolingTower.
 *
 * Strictly client-only (#if !UE_SERVER), never mutates cooked widget archetypes,
 * and collapses injected elements whenever Satisfactory reuses cached widgets
 * for other buildings or once power is restored.
 */
class FANTISFACTORY_API FFantisCondensingTurbineUIPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
};
