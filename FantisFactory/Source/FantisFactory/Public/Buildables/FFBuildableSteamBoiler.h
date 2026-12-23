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
	static void ConfigureCDOVisualsFor(AFFBuildableSteamBoiler* TargetCDO);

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

	const TCHAR* mBodyMeshAssetPath = nullptr;

private:
	void ApplyCachedVisualMeshes();
};

/**
 * Tier 6 Self-Fired Mithril Watertube Boiler Mk.2 (AFFBuildableMithrilBoiler).
 * Superheats 360 m^3/min Pure Spring Water into 144 m^3/min Superheated Steam (0.25 MJ/L = 600 MW)
 * with +14.3% (8/7x) thermal recovery, 0 MW external power draw, and zero byproducts.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableMithrilBoiler : public AFFBuildableSteamBoiler
{
	GENERATED_BODY()

public:
	AFFBuildableMithrilBoiler();

	static void ConfigureMithrilCDOVisuals();
};

/**
 * Tier 7 Self-Fired Runic Aether-Core Boiler Mk.3 (AFFBuildableArcaneBoiler).
 * Concentrates solid fuels or Aether Ley-Cells with Pure Spring Water to generate 300 m^3/min
 * Superheated Steam (0.25 MJ/L = 1,250 MW) with +25.0% (5/4x) thermal recovery and 0 MW dead-start draw.
 * Exposes twin water feed ports (WaterInput0 + WaterInput1, up to 1,200 m^3/min combined intake)
 * so overclocking above 100% is not bottlenecked by a single Mk.2 pipe ceiling.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableArcaneBoiler : public AFFBuildableSteamBoiler
{
	GENERATED_BODY()

public:
	AFFBuildableArcaneBoiler();

	virtual void BeginPlay() override;

	static void ConfigureArcaneCDOVisuals();

protected:
	virtual bool AssignInputAccessIndices(TSubclassOf<UFGRecipe> recipe) override;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mWaterInput2;

private:
	void SyncDualWaterInputAccessIndices();
};
