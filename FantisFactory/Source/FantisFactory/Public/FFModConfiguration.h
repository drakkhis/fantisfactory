#pragma once

#include "CoreMinimal.h"
#include "Configuration/ModConfiguration.h"
#include "FFModConfiguration.generated.h"

/**
 * Pure-C++ SML ModConfiguration definition for FantisFactory.
 * Exposes opt-in tooltip reference aids and display settings in Mod Options.
 */
UCLASS()
class FANTISFACTORY_API UFFModConfiguration : public UModConfiguration
{
	GENERATED_BODY()

public:
	UFFModConfiguration();

	static constexpr const TCHAR* kShowVanillaNamesKey = TEXT("ShowVanillaNamesInTooltips");
	static constexpr const TCHAR* kEnableSteampunkUIKey = TEXT("EnableMagicalSteampunkUI");
	static constexpr const TCHAR* kEnableHighContrastIconsKey = TEXT("EnableHighContrastIcons");
	static constexpr const TCHAR* kEnableTemporalLeechFieldKey = TEXT("EnableTemporalLeechField");

	/** Ensures the CDO RootSection and all configuration properties are constructed idempotently. */
	static void EnsureInitialized();
};
