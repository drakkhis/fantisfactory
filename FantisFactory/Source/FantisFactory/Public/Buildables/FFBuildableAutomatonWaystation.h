#pragma once

#include <atomic>

#include "CoreMinimal.h"
#include "Buildables/FGBuildableDockingStation.h"
#include "Hologram/FGDockingStationHologram.h"
#include "FFBuildableAutomatonWaystation.generated.h"

class AFGBuildableConveyorBelt;
class AFGVehiclePathNode;
class AFGVehiclePathSegmentHologram;
class UBoxComponent;
class UFGActorRepresentation;
class UFGBuildGunModeDescriptor;
class UFGFactoryConnectionComponent;
class UFGHologramBuildModeDescriptor;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Custom hologram for the Clockwork Automaton Waystation.
 * Combines AFGDockingStationHologram (snapping cleanly parallel to Clockwork Automaton vehicle paths)
 * with Splitter/Merger-style conveyor belt snapping and inline belt splitting on placement.
 */
UCLASS()
class FANTISFACTORY_API AFFAutomatonWaystationHologram : public AFGDockingStationHologram
{
	GENERATED_BODY()

public:
	AFFAutomatonWaystationHologram();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual bool IsValidHitResult(const FHitResult& hitResult) const override;
	virtual void PreHologramPlacement(const FHitResult& hitResult, bool callForChildren = true) override;
	virtual bool TrySnapToActor(const FHitResult& hitResult) override;
	virtual void PostHologramPlacement(const FHitResult& hitResult, bool callForChildren = true) override;
	virtual void ScrollRotate(int32 delta, int32 step) override;
	virtual bool CanNudgeHologram() const override;
	virtual void GetIgnoredClearanceActors(TSet<AActor*>& ignoredActors) const override;
	virtual bool ShouldActorBeConsideredForGuidelines(AActor* actor) const override;
	virtual void GetSupportedBuildModes_Implementation(TArray<TSubclassOf<UFGBuildGunModeDescriptor>>& out_buildmodes) const override;
	virtual void OnBuildModeChanged(TSubclassOf<UFGHologramBuildModeDescriptor> buildMode) override;
	virtual TSubclassOf<UFGHologramBuildModeDescriptor> SampleBuildGunMode(AFGBuildable* buildable) const override;

protected:
	virtual void CheckValidFloor() override;
	virtual void CheckValidPlacement() override;
	virtual void ConfigureActor(AFGBuildable* inBuildable) const override;
	virtual void ConfigureComponents(AFGBuildable* inBuildable) const override;
	virtual void SerializeConstructMessage(FArchive& ar, FNetConstructionID id) override;

	void UpdateHologramBeltFlowVisuals(bool bReversed);

	UPROPERTY(Replicated)
	TObjectPtr<AFGBuildableConveyorBelt> mSnappedConveyorBelt{nullptr};

	UPROPERTY(Replicated)
	float mSnappedBeltOffset{0.0f};

	UPROPERTY(Replicated)
	bool mBeltSnapFlipped{false};

	UPROPERTY(Replicated)
	bool mEffectiveReversedBeltFlow{false};

	bool mIsReversedBuildMode{false};
	bool mAppliedVisualReversedFlow{false};

	FVector mSnappedBeltDirection{FVector::ForwardVector};
};

/**
 * Compact 4m x 4m (Splitter-sized) brass-and-oak Clockwork Automaton Waystation.
 * - 0 MW pure mechanical clockwork operation (no electrical grid required).
 * - 5 cargo storage slots, 1 inline belt input (-Y), 1 inline belt output (+Y), zero fuel port.
 * - Automaton-only docking & path snapping: only Clockwork Automaton paths (FactoryCart preset)
 *   can connect to its docking node, and only Clockwork / Gilded Automatons can dock.
 * - Automatically unlocked alongside the Clockwork Automaton in the Guild Shop.
 */
UCLASS()
class FANTISFACTORY_API AFFBuildableAutomatonWaystation : public AFGBuildableDockingStation
{
	GENERATED_BODY()

public:
	AFFBuildableAutomatonWaystation();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ProcessEvent(UFunction* Function, void* Parameters) override;
	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	// Begin IFGDismantleInterface
	virtual void GetChildDismantleActors_Implementation(TArray<AActor*>& out_ChildDismantleActors) const override;
	virtual void Dismantle_Implementation() override;
	// End IFGDismantleInterface

	/** Pure mechanical clockwork kiosk requires 0 MW external power. */
	virtual bool Factory_HasPower() const override { return true; }
	virtual bool CanProduce_Implementation() const override;
	virtual void Factory_Tick(float dt) override;
	virtual void Factory_StopProducing() override;

	/** Restrict docking strictly to Clockwork Automaton & Gilded Clockwork Automaton. */
	virtual bool DockActor(class AActor* actor) override;
	virtual void ForceUndockActor() override;

	/** Loads and roots Waystation mesh, docking node class, and map icon on the native CDO. */
	static void ConfigureCDOVisuals();

	/** Installs/uninstalls SML runtime hooks locking Waystation path nodes to Automaton paths and preserving vehicle paths on depot/waystation dismantle. */
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	/** True only for Clockwork Automaton (BP_Golfcart_C) & Gilded Clockwork Automaton (BP_GolfcartGold_C). */
	static bool IsAutomatonVehicleActor(const AActor* Actor);

	/** True when PathNode is the docking node owned by any active AFFBuildableAutomatonWaystation. */
	static bool IsAutomatonWaystationPathNode(const AFGVehiclePathNode* PathNode);

	/** True when Hologram is building a Clockwork Automaton (FactoryCart) vehicle path. */
	static bool IsAutomatonPathHologram(const AFGVehiclePathSegmentHologram* Hologram);

	/** True when Actor is a Clockwork Automaton (FactoryCart) vehicle path segment. */
	static bool IsAutomatonPathSegmentActor(const AActor* Actor);

	UFGFactoryConnectionComponent* GetStorageInput() const { return mStorageInput; }
	UFGFactoryConnectionComponent* GetStorageOutput() const { return mStorageOutput; }

	bool IsBeltFlowReversed() const { return mReversedBeltFlow; }
	void SetReversedBeltFlow(bool bReversed);
	void ApplyBeltFlowOrientation();

protected:
	UFUNCTION()
	void OnRep_ReversedBeltFlow();

	UFUNCTION()
	void HandleClientRepresentationChanged(UFGActorRepresentation* Representation);

	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_ReversedBeltFlow)
	bool mReversedBeltFlow{false};

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UStaticMeshComponent> mBodyMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UBoxComponent> mCollisionBox;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UFGFactoryConnectionComponent> mStorageInput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UFGFactoryConnectionComponent> mStorageOutput;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UPointLightComponent> mLanternLight;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<USceneComponent> mArmRoot;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UStaticMeshComponent> mArmBoomMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UStaticMeshComponent> mArmForearmMesh;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|AutomatonWaystation")
	TObjectPtr<UStaticMeshComponent> mArmParcelMesh;

private:
	void ApplyCachedVisualMeshes();
	void PreserveConnectedVehiclePathOnDismantle();
	void UpdateCourierArmPose(float ExtendAlpha, float DipAlpha, bool bShowArm, bool bShowParcel);
	void ScheduleUndockIfFinishedOnWorkerThread();
	void PatchClientRepresentationTexture();
	void ApplyCustomIconToRepresentationIfMatches(UFGActorRepresentation* Representation);

	std::atomic<int32> mAwaitingLoadStartTicks{0};
	std::atomic<bool> mPendingUndockOnMainThread{false};

	FGuid mClientTrackedRepId;
	bool mWasArmLoadUnloading{false};
	float mArmCycleTime{0.0f};
	float mArmExtendAlpha{0.0f};
	float mArmDipAlpha{0.0f};
	bool mArmLastVisible{false};
	bool mArmLastParcelVisible{false};
};
