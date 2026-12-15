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
class UFGFactoryConnectionComponent;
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
	virtual void ScrollRotate(int32 delta, int32 step) override;
	virtual bool CanNudgeHologram() const override;
	virtual void GetIgnoredClearanceActors(TSet<AActor*>& ignoredActors) const override;
	virtual bool ShouldActorBeConsideredForGuidelines(AActor* actor) const override;

protected:
	virtual void CheckValidFloor() override;
	virtual void CheckValidPlacement() override;
	virtual void ConfigureComponents(AFGBuildable* inBuildable) const override;
	virtual void SerializeConstructMessage(FArchive& ar, FNetConstructionID id) override;

	UPROPERTY(Replicated)
	TObjectPtr<AFGBuildableConveyorBelt> mSnappedConveyorBelt{nullptr};

	UPROPERTY(Replicated)
	float mSnappedBeltOffset{0.0f};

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

	virtual void PostInitProperties() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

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

	/** Installs/uninstalls SML runtime hooks locking Waystation path nodes to Automaton paths only. */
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

protected:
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

private:
	void ApplyCachedVisualMeshes();
	void ScheduleUndockIfFinishedOnWorkerThread();

	std::atomic<bool> mAwaitingLoadStart{false};
	std::atomic<bool> mPendingUndockOnMainThread{false};
};
