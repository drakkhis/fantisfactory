#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildableGeneratorFuel.h"
#include "FFBuildableSteamTurbine.generated.h"

class UAudioComponent;
class UBoxComponent;
class UFGFactoryLegsComponent;
class UFGPipeConnectionFactory;
class UFGPowerConnectionComponent;
class UStaticMeshComponent;

/**
 * Tier 3 Brass Steam Turbine (AFFBuildableSteamTurbine).
 * Consumes 90 m3/min of High-Pressure Steam from a Firetube Steam Boiler to
 * generate 150 MW cleanly with zero exhaust byproducts and a spinning brass flywheel.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableSteamTurbine : public AFGBuildableGeneratorFuel
{
	GENERATED_BODY()

public:
	AFFBuildableSteamTurbine();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Loads and roots Steam Turbine body & flywheel meshes on the native CDO on non-server clients. */
	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UStaticMeshComponent> mBodyMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UStaticMeshComponent> mFlywheelMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UBoxComponent> mCollisionBox;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPowerConnectionComponent> mPowerConnection;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryLegsComponent> mFactoryLegs;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamInput;

private:
	void ApplyCachedVisualMeshes();

	float mCurrentFlywheelDegPerSec = 0.0f;
	float mFlywheelAngleDeg = 0.0f;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> mTurbineAudioComp;
};
