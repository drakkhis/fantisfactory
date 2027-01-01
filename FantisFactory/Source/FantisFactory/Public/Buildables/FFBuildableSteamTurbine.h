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
	static void ConfigureCDOVisualsFor(AFFBuildableSteamTurbine* TargetCDO);
	virtual const TCHAR* GetTurbinePlayEventPath() const;
	virtual const TCHAR* GetTurbineStopEventPath() const;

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

	const TCHAR* mBodyMeshAssetPath = nullptr;
	const TCHAR* mFlywheelMeshAssetPath = nullptr;
	float mTargetFlywheelDegPerSec = 240.0f;
	bool mFlywheelSpinYaw = false;

private:
	void ApplyCachedVisualMeshes();

	float mCurrentFlywheelDegPerSec = 0.0f;
	float mFlywheelAngleDeg = 0.0f;
};

/**
 * Tier 6 Mithril Compound Turbine (AFFBuildableMithrilSteamTurbine).
 * Consumes 96 m^3/min of Superheated Steam (0.25 MJ/L) to produce 400 MW continuously
 * with zero byproducts (pairs 1:1 with Mithril Boiler Mk.2; 240 m^3/min at 250% clock).
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableMithrilSteamTurbine : public AFFBuildableSteamTurbine
{
	GENERATED_BODY()

public:
	AFFBuildableMithrilSteamTurbine();

	static void ConfigureMithrilCDOVisuals();
};

/**
 * Tier 7 Astral Steam Dynamo (AFFBuildableAstralSteamDynamo).
 * Consumes 120 m^3/min of Superheated Steam (0.25 MJ/L) to produce 500 MW cleanly
 * with a levitating vertical-axis spinning runic rotor and zero byproducts
 * (pairs 1:1 with Arcane Boiler Mk.3; 300 m^3/min at 250% clock).
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableAstralSteamDynamo : public AFFBuildableSteamTurbine
{
	GENERATED_BODY()

public:
	AFFBuildableAstralSteamDynamo();

	static void ConfigureAstralCDOVisuals();

protected:
	virtual const TCHAR* GetTurbinePlayEventPath() const override;
	virtual const TCHAR* GetTurbineStopEventPath() const override;
};
