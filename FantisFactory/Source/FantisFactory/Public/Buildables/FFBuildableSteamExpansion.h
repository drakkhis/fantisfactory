#pragma once

#include "CoreMinimal.h"
#include "Buildables/FFBuildableSteamTurbine.h"
#include "Buildables/FGBuildableManufacturer.h"
#include <atomic>
#include "FFBuildableSteamExpansion.generated.h"

class AFGCharacterPlayer;
class UBoxComponent;
class UFGFactoryConnectionComponent;
class UFGFactoryLegsComponent;
class UFGInventoryComponent;
class UFGPipeConnectionFactory;
class UFGPowerConnectionComponent;
class UStaticMeshComponent;

/**
 * Shared abstract manufacturer base for additive Steam Expansion buildables.
 * Provides placeholder mesh caching, collision, and customization primitive data
 * without coupling to or altering existing AFFBuildableSteamBoiler layouts.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildableSteamExpansionManufacturer : public AFGBuildableManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableSteamExpansionManufacturer();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

protected:
	static void ConfigureCDOVisualsFor(AFFBuildableSteamExpansionManufacturer* TargetCDO);

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UStaticMeshComponent> mBodyMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UBoxComponent> mCollisionBox;

	const TCHAR* mBodyMeshAssetPath = nullptr;

private:
	void ApplyCachedVisualMeshes();
};

/**
 * Tier 4 Self-Fired Steam Superheater (AFFBuildableSteamSuperheater).
 * Upgrades 150 m3/min High-Pressure Steam + solid fuel (10/min Coal, 16.67/min Cinder,
 * or 4.76/min Compacted Coal) into 72 m3/min Superheated Steam (300 MW thermal) with
 * exact 1.00x fuel-energy conservation, -16.7% water, -60% pipe volume, and 0 MW dead-start draw.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableSteamSuperheater : public AFFBuildableSteamExpansionManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableSteamSuperheater();

	virtual void BeginPlay() override;

	/** Self-fired superheater requires 0 MW external power for dead-start safety. */
	virtual bool Factory_HasPower() const override { return true; }

	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryLegsComponent> mFactoryLegs;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryConnectionComponent> mFuelInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamOutput;
};

/**
 * Tier 4 Desuperheater Valve (AFFBuildableDesuperheater).
 * Steps down 48 m3/min Superheated Steam (0.25 MJ/L) into 120 m3/min High-Pressure Steam
 * (0.10 MJ/L, exact 1:2.5 pressure expansion; 600 m3/min max at 250% OC + 200% Sloop) at 0 MW.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableDesuperheater : public AFFBuildableSteamExpansionManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableDesuperheater();

	virtual void BeginPlay() override;

	/** Passive pressure step-down valve requires 0 MW external power. */
	virtual bool Factory_HasPower() const override { return true; }

	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamOutput;
};

/**
 * Tier 5 Liquid-Fired Aether-Fired Boiler (AFFBuildableAetherBoiler).
 * Combines 180 m3/min Pure Spring Water with Distilled Aether Spirits (20 m3/min),
 * Verdant Spirits (20 m3/min), or Turbofuel Spirits (7.5 m3/min) to produce 69 m3/min
 * Superheated Steam (287.5 MW thermal, +15% gross over Aether Combustion Engine) at 0 MW dead-start draw.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableAetherBoiler : public AFFBuildableSteamExpansionManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableAetherBoiler();

	/** Self-fired liquid boiler requires 0 MW external power for dead-start safety. */
	virtual bool Factory_HasPower() const override { return true; }

	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGFactoryLegsComponent> mFactoryLegs;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mWaterInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mFuelPipeInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mSteamOutput;
};

/**
 * Tier 6 Condensing Cooling Tower (AFFBuildableCoolingTower).
 * Cools 120 m3/min Warm Condensate back into 120 m3/min Pure Spring Water for 4 MW
 * (600 m3/min max at 250% OC + 200% Sloop) to close condensing steam turbine water loops.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableCoolingTower : public AFFBuildableSteamExpansionManufacturer
{
	GENERATED_BODY()

public:
	AFFBuildableCoolingTower();

	virtual void BeginPlay() override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;
	virtual EProductionStatus GetProductionIndicatorStatus() const override;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	bool IsCoolingTowerPowered() const;

	static void ConfigureCDOVisuals();

protected:
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mCondensateInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mWaterOutput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPowerConnectionComponent> mPowerConnection;
};

/**
 * Abstract base for closed-loop Condensing Steam Turbines (Option A: AFGBuildableGeneratorFuel).
 * Preserves native Generator UI, linear overclocking, flywheel animation, and turbine Wwise audio,
 * while converting exact burned fuel energy (MWs) into Warm Condensate pushed out of a dedicated
 * producer pipe port with automatic backpressure stall when the condensate buffer fills.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildableCondensingSteamTurbine : public AFFBuildableSteamTurbine
{
	GENERATED_BODY()

public:
	AFFBuildableCondensingSteamTurbine();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void Factory_Tick(float dt) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;
	virtual EProductionStatus GetProductionIndicatorStatus() const override;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	FORCEINLINE UFGInventoryComponent* GetCondensateInventory() const { return mCondensateInventory; }

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	float GetCondensateStoredM3() const;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	float GetCondensateCapacityM3() const;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	float GetCondensateStallThresholdM3() const;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	float GetCondensateFlowM3PerMin() const;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	float GetCondensateMaxFlowM3PerMin() const;

	UFUNCTION(BlueprintPure, Category = "FantisFactory|SteamPower")
	bool IsCondensateBackpressured() const;

protected:
	virtual bool CanProduce_Implementation() const override;
	virtual bool CanStartPowerProduction_Implementation() const override;
	virtual void LoadFuel() override;
	virtual void Factory_TickPowerProduction_Implementation(float dt) override;

	bool HasCondensateSpace() const;
	float ComputeTargetCondensateFlowM3PerMin() const;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|SteamPower")
	TObjectPtr<UFGPipeConnectionFactory> mCondensateOutput;

	UPROPERTY(SaveGame)
	TObjectPtr<UFGInventoryComponent> mCondensateInventory;

	UPROPERTY(SaveGame)
	float mPendingCondensateLiters = 0.0f;

	/** Transient replicated telemetry (non-SaveGame; synced from Factory_Tick atomics on Game Thread). */
	UPROPERTY(Replicated)
	int32 mReplicatedCondensateLiters = 0;

	UPROPERTY(Replicated)
	float mReplicatedCondensateFlowM3PerMin = 0.0f;

	UPROPERTY(Replicated)
	float mReplicatedCondensateTargetFlowM3PerMin = 0.0f;

	UPROPERTY(Replicated)
	bool mReplicatedCondensateBackpressured = false;

	float mCondensateLitersPerMWs = 0.0f;
	int32 mCondensateBufferCapacityLiters = 50000;
	int32 mCondensateStallThresholdLiters = 48000;

private:
	void LogCondensateDiagnostics(const TCHAR* Reason) const;

	std::atomic<int32> mAtomicCondensateLiters{0};
	std::atomic<float> mAtomicCondensateFlowM3PerMin{0.0f};
	std::atomic<float> mAtomicCondensateTargetFlowM3PerMin{0.0f};
	std::atomic<bool> mAtomicCondensateBackpressured{false};

	float mFuelLoadedThisTickMWs = 0.0f;
	float mCondensateProducedThisTickLiters = 0.0f;
	float mCondensateRepSyncTimer = 0.0f;
	float mCondensateDiagLogTimer = 0.0f;
	bool mLastLoggedCondensateBackpressured = false;
};

/**
 * Tier 6 Condensing Mithril Turbine (AFFBuildableCondensingMithrilTurbine).
 * Consumes 96 m3/min Superheated Steam (0.25 MJ/L) to generate 400 MW while returning
 * 192 m3/min Warm Condensate (80% of Mithril Boiler Mk.2 water; 480 m3/min at 250% OC).
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableCondensingMithrilTurbine : public AFFBuildableCondensingSteamTurbine
{
	GENERATED_BODY()

public:
	AFFBuildableCondensingMithrilTurbine();

	static void ConfigureCondensingMithrilCDOVisuals();
};

/**
 * Tier 7 Condensing Astral Dynamo (AFFBuildableCondensingAstralDynamo).
 * Consumes 120 m3/min Superheated Steam through a single centered steam intake to generate 500 MW
 * while returning 192 m3/min Warm Condensate (80% of Arcane Boiler Mk.3 solid-fuel water,
 * 100% of Ley-Cell water; 300 SH / 480 Condensate at 250% OC on single Mk.2 pipes).
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableCondensingAstralDynamo : public AFFBuildableCondensingSteamTurbine
{
	GENERATED_BODY()

public:
	AFFBuildableCondensingAstralDynamo();

	static void ConfigureCondensingAstralCDOVisuals();

protected:
	virtual const TCHAR* GetTurbinePlayEventPath() const override;
	virtual const TCHAR* GetTurbineStopEventPath() const override;
};
