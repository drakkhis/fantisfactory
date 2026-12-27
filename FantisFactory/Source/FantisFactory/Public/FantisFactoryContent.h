#pragma once

#include "CoreMinimal.h"
#include "Module/GameInstanceModule.h"
#include "Module/GameWorldModule.h"
#include "FantisFactoryContent.generated.h"

/**
 * Root GameWorld module for FantisFactory — registers overhaul schematics,
 * subsystems, and Tier 0-9 progression hooks.
 */
UCLASS()
class FANTISFACTORY_API UFantisFactoryGameWorldModule : public UGameWorldModule
{
	GENERATED_BODY()

public:
	UFantisFactoryGameWorldModule();

	virtual void DispatchLifecycleEvent(ELifecyclePhase Phase) override;

protected:
	UFUNCTION()
	void OnWorldSchematicPurchased(TSubclassOf<class UFGSchematic> PurchasedSchematic);
};

/**
 * Root GameInstance module for FantisFactory — registers multiplayer RCOs,
 * client UI hooks, and global lore overrides.
 */
UCLASS()
class FANTISFACTORY_API UFantisFactoryGameInstanceModule : public UGameInstanceModule
{
	GENERATED_BODY()

public:
	UFantisFactoryGameInstanceModule();

	virtual void DispatchLifecycleEvent(ELifecyclePhase Phase) override;
};
