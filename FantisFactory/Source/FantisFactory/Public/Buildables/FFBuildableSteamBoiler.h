#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildableManufacturer.h"
#include "FFBuildableSteamBoiler.generated.h"

class UBoxComponent;
class UFGFactoryConnectionComponent;
class UFGFactoryLegsComponent;
class UFGPipeConnectionFactory;
class UStaticMeshComponent;

/**
 * Tier 3 Self-Fired Firetube Steam Boiler (AFFBuildableSteamBoiler).
 * Combines solid fuel (Anthracite Coal, Kiln Charcoal, Pressed Kindling, or Timber Logs)
 * with Pure Spring Water to generate High-Pressure Steam with zero external power draw
 * (Preventing cold-start grid deadlocks) and zero byproducts.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableSteamBoiler : public AFGBuildableManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableSteamBoiler();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	/** Self-fired boiler requires no external electrical grid connection to operate. */
	virtual bool Factory_HasPower() const override { return true; }

	/** Loads and roots Steam Boiler static mesh on the native CDO on non-server clients. */
	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UStaticMeshComponent> mBodyMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UBoxComponent> mCollisionBox;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryLegsComponent> mFactoryLegs;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryConnectionComponent> mFuelInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mWaterInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamOutput;

private:
	void ApplyCachedVisualMeshes();
};
