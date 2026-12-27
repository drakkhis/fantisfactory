#pragma once

#include "CoreMinimal.h"
#include "Buildables/FGBuildableFoundation.h"
#include "Buildables/FFDrawbridgeCore.h"
#include "Hologram/FGFoundationHologram.h"
#include "FFBuildableDrawbridge.generated.h"

class AFGCharacterPlayer;
class AFGVehiclePathNode;
class AFGVehiclePathSegment;
class UBoxComponent;
class UFGBuildGunModeDescriptor;
class UFGHologramBuildModeDescriptor;
class UFGVehicleDetectionComponent;
class UMaterialInterface;
class UPointLightComponent;
class UPrimitiveComponent;
class USceneComponent;
class USplineComponent;
class USplineMeshComponent;
class UStaticMeshComponent;
struct FVehiclePathVisualizationHandle;

/**
 * Custom foundation-snapping hologram for 8m x 16m Wooden and Stone Drawbridges.
 * - Snaps flush (Z top aligned) to any 1m/2m/4m foundation edge with 90-degree scroll rotation.
 * - Supports Default (path Outward: Gatehouse -> Far Bank) and Reversed (path Inward: Far Bank -> Gatehouse)
 *   build modes via [R], matching the built-in Universal Vehicle Path direction.
 */
UCLASS()
class FANTISFACTORY_API AFFDrawbridgeHologram : public AFGFoundationHologram
{
	GENERATED_BODY()

public:
	AFFDrawbridgeHologram();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void SetMaterialState(EHologramMaterialState state) override;
	virtual bool TrySnapToActor(const FHitResult& hitResult) override;
	virtual void SetHologramLocationAndRotation(const FHitResult& hitResult) override;
	virtual void GetSupportedBuildModes_Implementation(
		TArray<TSubclassOf<UFGBuildGunModeDescriptor>>& out_buildmodes) const override;
	virtual void OnBuildModeChanged(TSubclassOf<UFGHologramBuildModeDescriptor> buildMode) override;
	virtual TSubclassOf<UFGHologramBuildModeDescriptor> SampleBuildGunMode(AFGBuildable* buildable) const override;
	virtual bool IsInZoopBuildMode() const override { return false; }
	virtual int32 GetRotationStep() const override { return 90; }
	virtual bool CanNudgeHologram() const override { return true; }

protected:
	virtual void ConfigureActor(AFGBuildable* inBuildable) const override;
	virtual void SerializeConstructMessage(FArchive& ar, FNetConstructionID id) override;

	bool ComputeEffectivePreviewReversed() const;
	void RebuildDirectionPreview(bool bForce = false);

	UPROPERTY(Replicated)
	bool mReversedPathDirection = false;

	UPROPERTY(Transient)
	TObjectPtr<USplineComponent> mPathPreviewSpline;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USplineMeshComponent>> mPreviewSplineMeshes;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInterface>> mPreviewOriginalMaterials;

	TSharedPtr<FVehiclePathVisualizationHandle> mActivePathVisualizationHandle;
	bool mLastPreviewReversed = false;
	bool mHasBuiltDirectionPreview = false;
};

/**
 * Base class for 8m wide x 16m long single-leaf medieval castle Drawbridges.
 * - Permanent invisible WorldStatic roadway floor blocks VehicleWheelQuery & BuildGun so
 *   Satisfactory 1.2 Vehicle Paths validate and route cleanly even while the bridge is raised,
 *   while ignoring Pawns so Pioneers never walk on invisible air.
 * - Spawns persistent Front & Back AFGVehiclePathNode snap points connected by a built-in
 *   straight Universal Vehicle Path segment (direction selectable with [R] Default/Reversed).
 * - Server-side UFGVehicleDetectionComponent + Pawn trigger lower the bridge automatically
 *   on vehicle or Pioneer approach in Auto mode, then raise it after a 1.5s grace period.
 * - Press [E] to cycle Auto -> Always Open -> Always Closed with diegetic pier status lanterns,
 *   rotating windlass drum, dynamically aimed iron chains, and spatial winch/thud SFX.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildableDrawbridgeBase : public AFGBuildableFoundation
{
	GENERATED_BODY()

public:
	AFFBuildableDrawbridgeBase();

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
	virtual void GetChildDismantleActors_Implementation(TArray<AActor*>& out_ChildDismantleActors) const override;
	virtual void Dismantle_Implementation() override;
	// End IFGDismantleInterface

	virtual bool IsUseable_Implementation() const override { return true; }
	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(
		AFGCharacterPlayer* byCharacter,
		const FUseState& state) const override;

	virtual bool CanUseFactoryClipboard_Implementation() override { return false; }

	/** Loads and roots static meshes, path classes & glow materials on both Drawbridge CDOs. */
	static void ConfigureCDOVisuals();
	static void ConfigureCDOVisualsFor(AFFBuildableDrawbridgeBase* TargetCDO);
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	uint8 GetDrawbridgeModeRaw() const { return mDrawbridgeModeRaw; }
	bool IsTargetOpen() const { return mTargetOpen; }
	bool IsPathDirectionReversed() const { return mReversedPathDirection; }
	void SetPathDirectionReversed(bool bReversed) { mReversedPathDirection = bReversed; }
	const TCHAR* GetDrawbridgeLabel() const { return mDrawbridgeLabel; }

	void SetDrawbridgeModeAuthoritative(uint8 NewModeRaw, bool bSyncPartner = true);
	void ReverseRoadDirectionAuthoritative(bool bSyncPartner = true);

	AFGVehiclePathNode* GetFrontPathNode() const { return mFrontPathNode; }
	AFGVehiclePathNode* GetBackPathNode() const { return mBackPathNode; }
	AFGVehiclePathSegment* GetBuiltInPathSegment() const { return mBuiltInPathSegment; }
	AFFBuildableDrawbridgeBase* GetPartnerDrawbridge() const { return mPartnerDrawbridge.Get(); }

	/** True when this bridge's own local vehicle or pawn detector sees an approaching entity (non-recursive). */
	bool IsLocalPresenceDetected() const;
	/** Called by a newly linked nose-to-nose partner to register bidirectional pairing & mode sync. */
	void LinkFacingPartner(AFFBuildableDrawbridgeBase* Partner);
	void UnlinkFacingPartner(AFFBuildableDrawbridgeBase* Partner, bool bTransferBackNodeOwnership);
	void ApplySyncedModeFromPartner(uint8 NewModeRaw);

protected:
	void ApplyCachedVisualMeshes();
	void ApplyCollisionPolicy();
	void ApplyModeVisualFeedback();
	void PushCustomizationToMeshes(const FFactoryCustomizationData& CustomizationData);
	void ApplyKinematics(float SmoothedAlpha, bool bUpdateClientCosmetics);

	void RefreshPartnerLink();
	void EnsureBuiltInVehiclePath();
	void CreateOrAdoptBuiltInSegment(bool bRefreshVisualization);
	void CleanupBuiltInVehiclePathOnDismantle();
	AFFBuildableDrawbridgeBase* FindFacingPartnerDrawbridge() const;

	void HandleVehicleOverlapChanged(bool bIsOverlapping);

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
	void OnRep_DrawbridgeMode();

	UFUNCTION()
	void OnRep_TargetOpen();

	UFUNCTION()
	void OnRep_ReversedPathDirection();

	const TCHAR* mFrameMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Wood_Frame.SM_FF_Drawbridge_Wood_Frame");
	const TCHAR* mLeafMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Wood_Leaf.SM_FF_Drawbridge_Wood_Leaf");
	const TCHAR* mDrawbridgeLabel = TEXT("Timber Moat Drawbridge");

	/** Fixed gatehouse arch, hinge apron & far landing sill (WorldDynamic so piers never fail VehiclePath StaticObstacle). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UStaticMeshComponent> mFrameMesh;

	/** Permanent invisible WorldStatic roadway floor for Vehicle Paths & wheels (never blocks Pawns). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UBoxComponent> mVehiclePathFloorBox;

	/** Hinge pivot at (-710, 0, +15) cm; positive Pitch rotates +X leaf upward toward +Z. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<USceneComponent> mLeafPivot;

	/** Visual bridge leaf mesh attached to mLeafPivot (collision handled by mLeafDeckCollisionBox). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UStaticMeshComponent> mLeafMesh;

	/** Rotating WorldDynamic deck/barrier collision box (blocks Pawns, ignores VehicleWheelQuery). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UBoxComponent> mLeafDeckCollisionBox;

	/** Rotating overhead oak-and-iron windlass barrel at (-735, 0, +725) cm. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UStaticMeshComponent> mWinchDrumMesh;

	/** Dynamically aimed & scaled forged iron lifting chains (Left & Right at Y = +-330 cm). */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UStaticMeshComponent> mChainMeshLeft;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UStaticMeshComponent> mChainMeshRight;

	/** Subtle diegetic mode status point lights on the left and right gatehouse piers. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UPointLightComponent> mLanternLightLeft;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UPointLightComponent> mLanternLightRight;

	/** Satisfactory 1.2 vehicle proximity trigger registered with AFGVehicleSubsystem on Server. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UFGVehicleDetectionComponent> mVehicleDetector;

	/** Pawn overlap trigger for Pioneers approaching on foot in Auto mode. */
	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Drawbridge")
	TObjectPtr<UBoxComponent> mPawnDetector;

	/** Persistent vehicle path snap node at gatehouse threshold (-780, 0, +50) cm. */
	UPROPERTY(SaveGame, Replicated)
	TObjectPtr<AFGVehiclePathNode> mFrontPathNode;

	/** Persistent vehicle path snap node at far abutment threshold (+800, 0, +50) cm (shared when nose-to-nose paired). */
	UPROPERTY(SaveGame, Replicated)
	TObjectPtr<AFGVehiclePathNode> mBackPathNode;

	/** True if this drawbridge owns and is responsible for destroying mBackPathNode on dismantle. */
	UPROPERTY(SaveGame)
	bool mOwnsBackPathNode = true;

	/** Built-in Universal Vehicle Path segment spanning across the drawbridge deck. */
	UPROPERTY(SaveGame, Replicated)
	TObjectPtr<AFGVehiclePathSegment> mBuiltInPathSegment;

	/** Built-in path direction: false = Gatehouse (-X) -> Far Bank (+X); true = Far Bank (+X) -> Gatehouse (-X). */
	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_ReversedPathDirection)
	bool mReversedPathDirection = false;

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
	bool mVehicleOverlappingFlag = false;
	bool mCleanedUpPathOnDismantle = false;
	int32 mLanternMaterialSlotIndex = INDEX_NONE;
	double mLastWinchSfxSec = -10.0;

	/** Replicated runtime link to a directly facing nose-to-nose partner drawbridge (32m double-leaf bascule). */
	UPROPERTY(Replicated)
	TWeakObjectPtr<AFFBuildableDrawbridgeBase> mPartnerDrawbridge;

	UPROPERTY(Transient)
	TSet<TWeakObjectPtr<APawn>> mOverlappingPawns;
};

/**
 * 8m x 16m Timber & Wrought-Iron Automated Castle Drawbridge.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableWoodDrawbridge : public AFFBuildableDrawbridgeBase
{
	GENERATED_BODY()

public:
	AFFBuildableWoodDrawbridge();
};

/**
 * 8m x 16m Crenellated Dressed-Stone & Iron-Armored Automated Castle Drawbridge.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableStoneDrawbridge : public AFFBuildableDrawbridgeBase
{
	GENERATED_BODY()

public:
	AFFBuildableStoneDrawbridge();
};
