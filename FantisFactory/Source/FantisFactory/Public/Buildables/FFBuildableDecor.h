#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildable.h"
#include "Hologram/FGGenericBuildableHologram.h"
#include "Hologram/FGWallAttachmentHologram.h"
#include "FFBuildableDecor.generated.h"

class AFGCharacterPlayer;
class UBoxComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Wall-snapping hologram forcing +X outward perpendicular alignment for Wall Torches.
 */
UCLASS()
class FANTISFACTORY_API AFFWallTorchHologram : public AFGWallAttachmentHologram
{
	GENERATED_BODY()

public:
	AFFWallTorchHologram();
};

/**
 * Floor-snapping hologram with granular 15-degree rotation for courtyard braziers and decor props.
 */
UCLASS()
class FANTISFACTORY_API AFFDecorFloorHologram : public AFGGenericBuildableHologram
{
	GENERATED_BODY()

public:
	AFFDecorFloorHologram();
};

/**
 * Base class for medieval torch & brazier buildables with sculpted ember flames,
 * warm flickering client-side PointLightComponent illumination, and persistent [E] snuff/relight toggle.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildableTorchBase : public AFGBuildable
{
	GENERATED_BODY()

public:
	AFFBuildableTorchBase();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion) override;

	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

	virtual bool CanUseFactoryClipboard_Implementation() override { return false; }

	/** Loads and roots static meshes on all concrete torch/brazier CDOs on both Server and Client. */
	static void ConfigureCDOVisuals();
	static void ConfigureCDOVisualsFor(AFFBuildableTorchBase* TargetCDO);

protected:
	void ApplyCachedVisualMeshes();
	void ApplyLitState();

	UFUNCTION()
	void OnRep_IsLit();

	const TCHAR* mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_WallTorch.SM_FF_WallTorch");
	const TCHAR* mFlameMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_TorchFlame.SM_FF_TorchFlame");
	const TCHAR* mTorchLabel = TEXT("Wall Torch");
	FVector mFlameOffsetCm = FVector(38.0f, 0.0f, 24.0f);
	FVector mLightOffsetCm = FVector::ZeroVector;
	bool mHasExplicitLightOffset = false;
	float mFlameScale = 1.0f;
	float mBaseLightIntensity = 55.0f;
	float mLightAttenuationRadius = 1400.0f;
	FVector mFallbackBoxCenterCm = FVector(24.0f, 0.0f, 4.0f);
	FVector mFallbackBoxExtentCm = FVector(24.0f, 14.0f, 36.0f);

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UStaticMeshComponent> mBodyMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UStaticMeshComponent> mFlameMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UPointLightComponent> mTorchLight;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UBoxComponent> mCollisionBox;

	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_IsLit)
	bool mIsLit = true;

private:
	float mFlickerPhase = 0.0f;
};

/**
 * Wall-mounted wrought-iron torch sconce with warm flickering candlelight.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableWallTorch : public AFFBuildableTorchBase
{
	GENERATED_BODY()

public:
	AFFBuildableWallTorch();
};

/**
 * Stone-and-wrought-iron standing courtyard brazier with flickering firelight.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableStandingBrazier : public AFFBuildableTorchBase
{
	GENERATED_BODY()

public:
	AFFBuildableStandingBrazier();
};

/**
 * Lightweight zero-tick static decorative buildable base for monuments and medieval courtyard props.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildableDecorProp : public AFGBuildable
{
	GENERATED_BODY()

public:
	AFFBuildableDecorProp();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

	virtual bool CanUseFactoryClipboard_Implementation() override { return false; }

	/** Loads and roots static meshes on all concrete decor prop CDOs on both Server and Client. */
	static void ConfigureCDOVisuals();
	static void ConfigureCDOVisualsFor(AFFBuildableDecorProp* TargetCDO);

protected:
	void ApplyCachedVisualMeshes();
	void SetDecorUseable(bool bUseable);

	const TCHAR* mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_HayBale.SM_FF_Prop_HayBale");
	FVector mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 64.0f);
	FVector mFallbackBoxExtentCm = FVector(90.0f, 70.0f, 64.0f);

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UStaticMeshComponent> mPropMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Decor")
	TObjectPtr<UBoxComponent> mCollisionBox;
};

/** Decorative Arrival Vessel Memorial on octagonal Guild stone plinth. */
UCLASS()
class FANTISFACTORY_API AFFBuildableArrivalVesselDecor : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildableArrivalVesselDecor();
};

/** Decorative stacked thatched straw bales on an oak farm pallet. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropHayBale : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropHayBale();
};

/** Decorative timber stillage rack with iron-banded oak barrels & brass spigots. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropOakKegs : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropOakKegs();
};

/** Decorative tall stone-and-iron Guild Heraldic Courtyard Banner standard. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropGuildBanner : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropGuildBanner();
};

/** Decorative medieval workshop supply crates, strongbox & canvas sacks. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropCrateStack : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropCrateStack();
};
