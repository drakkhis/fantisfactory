#pragma once

#include "CoreMinimal.h"
#include "Configuration/ModConfiguration.h"
#include "FFModConfiguration.generated.h"

UENUM(BlueprintType)
enum class EFFPioneerOutfitStyle : uint8
{
	GuildApprentice UMETA(DisplayName = "Guild Apprentice"),
	SteampunkArtificer UMETA(DisplayName = "Steampunk Artificer"),
	IroncladKnight UMETA(DisplayName = "Ironclad Guild Knight"),
	ArcaneArchmage UMETA(DisplayName = "High Arcane Archmage (Default)"),
	SleekTunicOnly UMETA(DisplayName = "Classic Pioneer Suit (No 3D Armor)")
};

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
	static constexpr const TCHAR* kEnablePhotosensitiveModeKey = TEXT("EnablePhotosensitiveMode");
	static constexpr const TCHAR* kEnableTemporalLeechFieldKey = TEXT("EnableTemporalLeechField");
	static constexpr const TCHAR* kPioneerOutfitStyleKey = TEXT("PioneerOutfitStyle");
	static constexpr const TCHAR* kShowOutfitCloakKey = TEXT("ShowOutfitCloak");
	static constexpr const TCHAR* kEnableCustomMainMenuVideoKey = TEXT("EnableCustomMainMenuVideo");
	static constexpr const TCHAR* kEnablePostGameEldritchPatrolKey = TEXT("EnablePostGameEldritchPatrol");

	/** Ensures the CDO RootSection and all configuration properties are constructed idempotently. */
	static void EnsureInitialized();
};
