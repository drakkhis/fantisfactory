#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildableGeneratorGeoThermal.h"
#include <atomic>
#include "FFBuildableWindmill.generated.h"

class AFGCharacterPlayer;
class UAudioComponent;
class UBoxComponent;
class UFGFactoryLegsComponent;
class UFGPowerConnectionComponent;
class UStaticMeshComponent;

/**
 * Tier 1 fuel-free medieval timber windmill generator (AFFBuildableWindmill).
 * Produces 14-28 MW scaled smoothly by world altitude, hilltop neighbor spacing,
 * and gentle wind-breeze gusts, with an interactive [E] wooden brake toggle.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableWindmill : public AFGBuildableGeneratorGeoThermal
{
	GENERATED_BODY()

public:
	AFFBuildableWindmill();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Destroyed() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion) override;
	virtual void Tick(float DeltaSeconds) override;

	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

	//~ Begin IFGFactoryClipboardInterface
	// Windmills do not use overclock/potential slots (mHasInventoryPotential = false),
	// so disable generator clipboard copy/paste to prevent AFGBuildableGenerator::PasteSettings_Implementation
	// from asserting on an uninitialized potential map during middle-click sample placement.
	// Middle-click sampling/building itself continues working normally via BuiltWithRecipe.
	virtual bool CanUseFactoryClipboard_Implementation() override { return false; }
	virtual UFGFactoryClipboardSettings* CopySettings_Implementation() override { return nullptr; }
	virtual bool PasteSettings_Implementation(UFGFactoryClipboardSettings* factoryClipboard, class AFGPlayerController* player) override { return false; }
	//~ End IFGFactoryClipboardInterface

	/** Loads and roots Timber Windmill tower & sail meshes on the native CDO on non-server clients. */
	static void ConfigureCDOVisuals();

	/** Returns this windmill's horizontal wind interference radius in cm (28 m / 36 m / 45 m). */
	FORCEINLINE float GetWindmillSpacingRadiusCm() const { return mWindmillSpacingRadiusCm; }

protected:
	static void ConfigureCDOVisualsFor(AFFBuildableWindmill* TargetCDO);
	virtual void Factory_Tick(float dt) override;
	virtual void OnRep_IsProducing() override;
	virtual bool CanStartPowerProduction_Implementation() const override;
	virtual void Factory_StartPowerProduction_Implementation() override;
	virtual void Factory_TickPowerProduction_Implementation(float dt) override;
	virtual void Factory_StopPowerProduction_Implementation() override;

	float mWindmillBaseMW = 14.0f;
	float mWindmillSpacingRadiusCm = 2800.0f;
	const TCHAR* mWindmillDisplayLabel = TEXT("Timber Windmill");
	const TCHAR* mTowerMeshAssetPath = TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Tower.SM_FF_TimberWindmill_Tower");
	const TCHAR* mSailsMeshAssetPath = TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Sails.SM_FF_TimberWindmill_Sails");
	float mSpinSpeedScale = 2.8f;

	virtual const TCHAR* GetWindmillLoopAudioAssetPath() const;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Windmill")
	TObjectPtr<UStaticMeshComponent> mTowerMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Windmill")
	TObjectPtr<UStaticMeshComponent> mSailHubMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Windmill")
	TObjectPtr<UBoxComponent> mCollisionBox;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Windmill")
	TObjectPtr<UFGPowerConnectionComponent> mPowerConnection;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Windmill")
	TObjectPtr<UFGFactoryLegsComponent> mFactoryLegs;

	UPROPERTY(Replicated)
	float mReplicatedOutputMW = 0.0f;

	UPROPERTY(Replicated)
	float mReplicatedAltitudeMult = 1.0f;

	UPROPERTY(Replicated)
	float mReplicatedSpacingMult = 1.0f;

	UPROPERTY(Replicated)
	float mReplicatedBreezeMult = 1.0f;

private:
	void RecalculateSiteEfficiencyAndNotifyNeighbors();
	void RecomputeLocalSiteEfficiency();
	void NotifyNearbyWindmillsOfRemoval();
	void ApplyCachedVisualMeshes();

	std::atomic<float> mAtomicAltitudeMult{1.0f};
	std::atomic<float> mAtomicSpacingMult{1.0f};
	std::atomic<float> mAtomicBreezeMult{1.0f};
	std::atomic<float> mAtomicCurrentOutputMW{0.0f};

	float mWindPhaseRad = 0.0f;
	double mWindTimeSeconds = 0.0;
	float mReplicationSyncTimer = 0.0f;
	float mCurrentSpinDegPerSec = 0.0f;
	float mSailAngleDeg = 0.0f;
	bool bPrevWindmillPausedForAudio = false;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> mWindmillAudioComp;
};

/**
 * Tier 3 Tall Dressed-Stone Masonry Windmill (AFFBuildableMasonryWindmill).
 * Produces 44-75+ MW scaled by world altitude, 36 m hilltop spacing radius,
 * and gentle gusts with an interactive [E] iron brake toggle.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableMasonryWindmill : public AFFBuildableWindmill
{
	GENERATED_BODY()

public:
	AFFBuildableMasonryWindmill();

	/** Loads and roots Masonry Windmill tower & sail meshes on the native CDO on non-server clients. */
	static void ConfigureMasonryCDOVisuals();

protected:
	virtual const TCHAR* GetWindmillLoopAudioAssetPath() const override;
};

/**
 * Tier 6 Grand Wind Generator ("Aether Wind Spire") - 140-252 MW altitude-scaled fuel-free generation (45 m spacing).
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableAetherWindSpire : public AFFBuildableWindmill
{
	GENERATED_BODY()

public:
	AFFBuildableAetherWindSpire();

	/** Loads and roots Aether Wind Spire tower & sail meshes on the native CDO on non-server clients. */
	static void ConfigureAetherSpireCDOVisuals();

protected:
	virtual const TCHAR* GetWindmillLoopAudioAssetPath() const override;
};
