#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildableFoundation.h"
#include "Buildables/FGBuildableRailroadTrack.h"
#include "Buildables/FFDrawbridgeCore.h"
#include "Hologram/FGFoundationHologram.h"
#include "FFBuildableRailDrawbridge.generated.h"

class AFGCharacterPlayer;
class UBoxComponent;
class UMaterialInterface;
class UPointLightComponent;
class UPrimitiveComponent;
class USceneComponent;
class UStaticMeshComponent;
class UFGRailroadTrackConnectionComponent;

/**
 * Invisible native integrated railroad track owned by AFFBuildableRailDrawbridge.
 * - Registers a full 24m straight track segment with AFGRailroadSubsystem so vanilla
 *   Build_RailroadTrack_C splines, switches, third-rail power, Block/Path signals, and
 *   automated Train Timetables snap and route seamlessly across the drawbridge even when raised.
 * - Suppresses lightweight spline instances so zero floating ghost rails appear in midair
 *   while the physical moving bridge leaf carries the visible sleepers & runed rails aloft.
 * - Ignores ECC_Pawn on its spline collision proxy so Pioneers cannot walk on invisible air.
 */
UCLASS()
class FANTISFACTORY_API AFFRailDrawbridgeTrack : public AFGBuildableRailroadTrack
{
	GENERATED_BODY()

public:
	AFFRailDrawbridgeTrack();

	virtual void BeginPlay() override;
	virtual void PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion) override;
	virtual bool CanDismantle_Implementation() const override { return false; }
	virtual int32 GetDismantleRefundReturnsMultiplier() const override { return 0; }
	virtual bool DoesContainLightweightInstances_Native() const override { return false; }
	virtual TArray<FInstanceData> GetActorLightweightInstanceData_Implementation() const override { return {}; }

	/** Initializes spline data in track-local space before FinishSpawning. */
	void ConfigureStraightSpan(float LengthCm);
	void ApplyInvisibleTrackCollisionPolicy();

	/** Copies visual/physics defaults from Build_RailroadTrackIntegrated_C onto the CDO. */
	static void ConfigureCDOFromVanillaIntegratedTrack();

private:
	void ApplyInvisibleTrackCollisionAndVisuals();
};

/**
 * Custom foundation- & track-snapping hologram for the 16m wide x 24m long
 * Grand Railway Bascule Drawbridge.
 * - Snaps flush (Z top aligned) to any 1m/2m/4m foundation edge with 90-degree scroll rotation.
 * - Snapping onto the far (+X) landing tip of another Railway Drawbridge automatically defaults
 *   to 180-degree nose-to-nose placement for an instant 48m synchronized twin-leaf crossing.
 * - Aiming near an open railroad track connection snaps the bridge's track end seamlessly onto it.
 */
UCLASS()
class FANTISFACTORY_API AFFRailDrawbridgeHologram : public AFGFoundationHologram
{
	GENERATED_BODY()

public:
	AFFRailDrawbridgeHologram();

	virtual void BeginPlay() override;
	virtual bool TrySnapToActor(const FHitResult& hitResult) override;
	virtual void SetHologramLocationAndRotation(const FHitResult& hitResult) override;
	virtual bool IsInZoopBuildMode() const override { return false; }
	virtual int32 GetRotationStep() const override { return 90; }
	virtual bool CanNudgeHologram() const override { return true; }
};

/**
 * Monumental 16m wide x 24m long Iron-Truss & Dressed-Stone Railway Bascule Drawbridge.
 * - Spawns an invisible built-in 24m AFFRailDrawbridgeTrack aligned at Z = +50 cm (foundation top)
 *   with standard UFGRailroadTrackConnectionComponent snap points at Front (-1200 cm) and Back (+1200 cm).
 * - Automatically welds onto adjacent tracks and nose-to-nose paired 2nd Railway Drawbridges
 *   (forming a synchronized 48m twin-leaf railway bascule crossing).
 * - Detects approaching trains up to 88m out along the track graph (ensuring full touchdown well
 *   before a 120 km/h locomotive reaches the span) plus approaching Pioneers on foot.
 * - Press [E] to cycle Auto -> Always Open -> Always Closed with diegetic pier semaphore beacons,
 *   rotating overhead gear-winch axle, dynamically aimed iron chains, and heavyweight mechanical SFX.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableRailDrawbridge : public AFGBuildableFoundation
{
	GENERATED_BODY()

public:
	AFFBuildableRailDrawbridge();

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion) override;

	// Begin IFGColorInterface
	virtual void ApplyCustomizationData_Native(const FFactoryCustomizationData& customizationData) override;
	// End IFGColorInterface

	// Begin IFGDismantleInterface
	virtual bool CanDismantle_Implementation() const override;
	virtual void GetChildDismantleActors_Implementation(TArray<AActor*>& out_ChildDismantleActors) const override;
	virtual void Dismantle_Implementation() override;
	// End IFGDismantleInterface

	virtual bool IsUseable_Implementation() const override { return true; }
	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(
		AFGCharacterPlayer* byCharacter,
		const FUseState& state) const override;

	virtual bool CanUseFactoryClipboard_Implementation() override { return false; }

	/** Loads and roots static meshes, vanilla track defaults & status glow materials on CDOs. */
	static void ConfigureCDOVisuals();

	uint8 GetDrawbridgeModeRaw() const { return mDrawbridgeModeRaw; }
	bool IsTargetOpen() const { return mTargetOpen; }
	AFFRailDrawbridgeTrack* GetRailroadTrack() const { return mRailroadTrack; }
	AFFBuildableRailDrawbridge* GetPartnerDrawbridge() const { return mPartnerDrawbridge.Get(); }

	/** True when this bridge's own track graph lookahead or pawn trigger sees an approaching entity. */
	bool IsLocalPresenceDetected() const;
	void LinkFacingPartner(AFFBuildableRailDrawbridge* Partner);
	void UnlinkFacingPartner(AFFBuildableRailDrawbridge* Partner);
	void ApplySyncedModeFromPartner(uint8 NewModeRaw);

protected:
	void ApplyCachedVisualMeshes();
	void ApplyCollisionPolicy();
	void ApplyModeVisualFeedback();
	void PushCustomizationToMeshes(const FFactoryCustomizationData& CustomizationData);
	void ApplyKinematics(float SmoothedAlpha, bool bUpdateClientCosmetics);

	void RefreshPartnerLink();
	void EnsureBuiltInRailroadTrack();
	void TryConnectTrackEndpoints();
	void CleanupBuiltInTrackOnDismantle();
	AFFBuildableRailDrawbridge* FindFacingPartnerDrawbridge() const;
	bool HasApproachingOrPresentTrain() const;

	UFUNCTION()
	void HandlePawnOverlapBegin(
		UPrimitiveComponent* OverlappedComp,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex,
		bool bFromSweep,
		const FHitResult& SweepResult);

	UFUNCTION()
	void HandlePawnOverlapEnd(
		UPrimitiveComponent* OverlappedComp,
		AActor* OtherActor,
		UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex);

	UFUNCTION()
	void OnRep_RailroadTrack();

	UFUNCTION()
	void OnRep_DrawbridgeMode();

	UFUNCTION()
	void OnRep_TargetOpen();

	/** Fixed masonry bastions, side catwalks & iron counterweight gantry arch. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UStaticMeshComponent> mFrameMesh;

	/** Hinge pivot at (-1060, 0, +20) cm; positive Pitch rotates +X leaf upward toward +Z. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<USceneComponent> mLeafPivot;

	/** Moving Warren-truss railway bridge leaf carrying visible sleepers & runed rails. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UStaticMeshComponent> mLeafMesh;

	/** Rotating WorldDynamic deck/barrier collision box (blocks Pawns; never interferes with trains). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UBoxComponent> mLeafDeckCollisionBox;

	/** Rotating overhead gear-winch axle at (-1100, 0, +1140) cm. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UStaticMeshComponent> mWinchDrumMesh;

	/** Dynamically aimed & scaled heavy forged-iron lifting chains (Left & Right at Y = +-415 cm). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UStaticMeshComponent> mChainMeshLeft;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UStaticMeshComponent> mChainMeshRight;

	/** Diegetic mode status semaphore lights on the left and right masonry portal towers. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UPointLightComponent> mLanternLightLeft;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UPointLightComponent> mLanternLightRight;

	/** Pawn overlap trigger for Pioneers approaching on foot along tracks or catwalks. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|RailDrawbridge")
	TObjectPtr<UBoxComponent> mPawnDetector;

	/** Built-in invisible 24m native railroad track registered with AFGRailroadSubsystem. */
	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_RailroadTrack)
	TObjectPtr<AFFRailDrawbridgeTrack> mRailroadTrack;

	/** Replicated & saved mode: 0 = Auto, 1 = Always Open, 2 = Always Closed. */
	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_DrawbridgeMode)
	uint8 mDrawbridgeModeRaw = 0;

	/** Replicated desired open state (true = lowered flat, false = raised upright). */
	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_TargetOpen)
	bool mTargetOpen = false;

private:
	FantisDrawbridgeCore::FDrawbridgeAutoState mAutoState{};
	float mOpenProgress = 0.0f;
	bool mInitializedPose = false;
	bool mCleanedUpTrackOnDismantle = false;
	int32 mLanternMaterialSlotIndex = INDEX_NONE;
	double mLastWinchSfxSec = -10.0;

	/** Replicated runtime link to a directly facing nose-to-nose partner (48m double-leaf railway bascule). */
	UPROPERTY(Replicated)
	TWeakObjectPtr<AFFBuildableRailDrawbridge> mPartnerDrawbridge;

	UPROPERTY(Transient)
	TSet<TWeakObjectPtr<APawn>> mOverlappingPawns;
};
