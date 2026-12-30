#pragma once

#include "CoreMinimal.h"
#include "Containers/ArrayView.h"
#include "Templates/Function.h"

class AActor;
class AFGBoomBoxPlayer;
class AFGBuildGun;
class AFGBuildable;
class AFGBuildableConveyorLift;
class AFGBuildableElevator;
class AFGBuildableFactory;
class AFGBuildableRailroadSignal;
class AFGBuildableSpaceElevator;
class AFGCrabHatcher;
class AFGCrashSiteDebris;
class AFGCrashSiteDebrisActor;
class AFGCreature;
class AFGDropPod;
class AFGDroneVehicle;
class AFGBuildableDroneHologram;
class AFGElevatorCabin;
class AFGEquipmentStunSpear;
class AFGFlyingBabyCrab;
class AFGGamePhaseManager;
class AFGHologram;
class AFGItemPickup_Spawnable;
class AFGManta;
class AFGObjectScanner;
class AFGPortableMiner;
class AFGPortableMinerDispenser;
class AFGProjectile;
class AFGProjectAssembly;
class AFGRailroadVehicle;
class AFGRailroadVehicleHologram;
class AFGResourceScanner;
class AFGStartingPod;
class AFGWheeledVehicle;
class AFGWheeledVehicleHologram;
class AFGWheeledVehicleProxyActor;
class UClass;
class UFGAmmoType;
class UFGFactoryLegsComponent;
class UFGGamePhase;
class UFGProductionIndicatorInstanceComponent;
class ULevel;
class UObject;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UWorld;
struct FFantisResolvedOverride;
struct FFGClearanceData;
enum class EClearanceOverlapResult : uint8;

/**
 * Data-driven visual override descriptor mapping a vanilla Satisfactory buildable
 * and/or item descriptor to custom FantisFactory meshes and icons.
 */
struct FFantisVisualOverride
{
	FName Id;
	FString TargetBuildableClassPath;
	FString TargetDescriptorClassPath;
	FString PrimaryVanillaMeshName;
	TArray<FString> HideVanillaMeshNames;
	FString ReplacementStaticMeshPath;
	FString ReplacementSmallIconPath;
	FString ReplacementBigIconPath;
	bool bBlockVanillaColoring = false;
	bool bPatchConveyorBeltSplineMesh = false;
	TArray<FString> ReplacementPoleVariationMeshPaths;
	FString HiddenVfxProxyMeshPath;
	bool bSuppressDecoratorFogPlanes = false;
	bool bOverrideProductionIndicatorTransform = false;
	FVector ProductionIndicatorRelativeLocation = FVector::ZeroVector;
	FRotator ProductionIndicatorRelativeRotation = FRotator::ZeroRotator;
	bool bRelocateChimneyVfx = false;
	FVector ChimneyVfxVatLocalLocation = FVector::ZeroVector;
	FVector ChimneyVfxActorLocation = FVector::ZeroVector;
	bool bDisableVatVfx = false;
	TArray<FString> HideVanillaSkeletalMeshNames;
	bool bPatchConveyorLiftMeshes = false;
	FString LiftBottomMeshPath;
	FString LiftMidMeshPath;
	FString LiftHalfMidMeshPath;
	FString LiftTopMeshPath;
	FString LiftBellowMeshPath;
	FString LiftShelfMeshPath;
	bool bHideOtherVanillaStaticMeshes = false;
	bool bPatchTradingPostStages = false;
	bool bUseActorChimneyForVatLocal = false;
	FString ReplacementLegMeshPath;
	FString ReplacementFootMeshPath;
	bool bVerifyLadderOverlap = false;
	TMap<FString, FString> SecondaryMeshReplacements;
	bool bPatchPipelineSplineMesh = false;
	FString ReplacementPipeSupportHeadMeshPath;
	FString PassthroughMidMeshPath;
	bool bOwnClassBlueprintOnly = false;
	bool bDisableVatSfx = false;
	TArray<FString> SuppressVfxPropertyNames;
	bool bPatchRailroadTrackSplineMesh = false;
	FString LeftHandedSignalMeshPath;
	bool bOverrideLadderTransform = false;
	bool bSpawnLadderIfMissing = false;
	FVector LadderRelativeLocation = FVector::ZeroVector;
	FRotator LadderRelativeRotation = FRotator::ZeroRotator;
	FVector LadderBoxExtent = FVector::ZeroVector;
};

/**
 * Applies non-destructive visual, material, and icon overrides to vanilla
 * Satisfactory CDOs, Blueprint SCS/ICH templates, AbstractInstances, and live
 * spawned buildables without altering recipes, sockets, or clearances.
 */
class FANTISFACTORY_API FFantisVisualPatcher
{
public:
	static const TArray<FFantisVisualOverride>& GetOverrides();

	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllVisualOverrides();
	static bool ReadReservoirIndicatorData(const class AFGBuildablePipeReservoir* Reservoir, float& OutContentPct, float& OutFlowPct);
	static bool ReadFactorySloopStatusFlags(const AFGBuildableFactory* Factory, bool& OutIsAlienOverclocked, bool& OutIsOverclocked, bool& OutProductivityMonitorEnabled);
	static void SyncFactorySomersloopVisuals(class AFGBuildableFactory* Factory);
	static void PatchProjectAssemblyVisuals(AFGProjectAssembly* ProjectAssembly);
	static void RefreshSkyRunicCircles(class UWorld* World, const UFGGamePhase* CurrentPhase);
	static void TriggerSkyRuneImpactSurge(class UWorld* World, float DurationSec);
	static void TriggerSpireBifrostSequence(AFGBuildableSpaceElevator* Elevator, float DurationSec, bool bPhaseTurnIn, float StartDelaySec = 0.0f);
	static void StartPhase5GrandFinale(class UWorld* World, float StartAtSec = 0.0f, bool bIsTestRun = false);
	static void StopPhase5GrandFinale();
	static void StartEldritchEpilogue(class UWorld* World, float StartAtSec = 0.0f, bool bIsTestRun = false);
	static void StopEldritchEpilogue();
	static void SetPostGameEldritchPatrolEnabled(bool bEnable);
	static bool IsPostGameEldritchPatrolEnabled();
	static void OnSpaceElevatorBuildFinished(AFGBuildableSpaceElevator* Elevator);
	static void SyncSingleBoomBoxPlayer(AFGBoomBoxPlayer* BoomBoxPlayer);
	static void SyncSingleNobeliskWeapon(class AFGWeapon* Weapon);
	static void NotifyGrimoireDetonateFlash(class AActor* InstigatorOrWeapon);
	static void OnNobeliskProjectileExploded(AFGProjectile* Projectile);
	static void SweepWorldCrashSitesAndPickups(UWorld* World);
	static bool TriggerNearestSkyDragonFireBreath(UWorld* World, bool bForceAldricQuip = false);
	static void SetTemporalLeechFieldEnabled(bool bEnable);
	static bool IsTemporalLeechFieldEnabled();
	static void SetPhotosensitiveModeEnabled(bool bEnable);
	static bool IsPhotosensitiveModeEnabled();
	static void SetPioneerOutfitConfig(int32 OutfitStyleIndex, bool bShowCloak);
	static class UStaticMeshComponent* GetPlayerHelmetComponent(class AFGCharacterPlayer* Player);

private:
	static bool ApplySingleOverride(const FFantisVisualOverride& Override);
	static bool ApplyMaterialSetOverride(
		const TCHAR* CustomMatPath,
		TArrayView<const TCHAR* const> MeshPaths,
		TArrayView<const TCHAR* const> BuildClassPaths,
		TFunctionRef<bool(const FString&)> MeshNamePredicate,
		const TCHAR* LogLabel,
		int32& OutPatchedStaticMeshes,
		int32& OutPatchedLightweightEntries,
		bool bPatchStaticMeshSlot0 = true);
	static bool ApplySeamlessStoneFoundationMeshes();
	static bool ApplyCustomizerArchitecturalMaterialOverrides();
	static bool ApplyRoofVanillaMeshFallbackMaterials();
	static bool ApplyFactoryLegsSettingsOverride();
	static bool ApplyProductionIndicatorGlobalOverride();
	static bool ApplyEquipmentVisualCaches();
	static bool EnsureObjectScannerReskinMaterials();
	static bool EnsurePioneerGloveReskinMaterials();
	static bool ApplyPioneerHelmetOverrides();
	static bool ApplyPioneerTrinketAndSkinOverrides();
	static bool EnsureHoverGrip1PMaterial();
	static bool EnsureArcaneArquebusMaterials();
	static bool ApplySpirePhaseVisualCaches();
	static bool ApplyVehicleAuthorityOverrides();
	static bool ApplyVehicleVisualCaches();
	static bool ApplyDropPodVisualCaches();
	static bool ApplyElevatorVisualOverrides();
	static bool ApplyFluidVisualCaches();
	static void AttachFluidVisualsIfApplicable(AFGBuildable* Buildable, FName OverrideId);
	static void PatchElevatorSparseData(AFGBuildableElevator* Elevator);
	static void PatchElevatorCabinVisuals(AFGElevatorCabin* Cabin);
	static void OnElevatorCabinBeginPlay(AFGElevatorCabin* Cabin);
	static bool ApplySpirePhaseVisual(AFGBuildableSpaceElevator* Elevator, const UFGGamePhase* CurrentPhase);
	static void RefreshSpirePhaseVisuals(AFGGamePhaseManager* Manager);
	static void PatchBuildGunVisuals(AFGBuildGun* BuildGun, bool bEnsureReplacementVisible = true);
	/** Replaces Equip_ShockShank (Warding Rod dagger) and Equip_StunSpear (Thunder-Maul mace), skipping CandyCaneBasher. */
	static void PatchWardingRodVisuals(AFGEquipmentStunSpear* StunSpear, bool bEnsureReplacementVisible = true);
	static void PatchObjectScannerVisuals(AFGObjectScanner* Scanner, bool bEnsureReplacementVisible = true);
	static void PatchResourceScannerVisuals(AFGResourceScanner* ResourceScanner);
	static void PatchMamEquipmentVisuals(class AFGEquipment* Equipment, bool bEnsureReplacementVisible = true);
	static void PatchMamEquipmentChildVisuals(class AFGEquipmentChild* EquipChild, bool bEnsureReplacementVisible = true);
	static void PatchPioneerHandsVisuals(class AFGCharacterPlayer* Player);
	static void PatchHoverPack1PVisuals(class AFGHoverPack* HoverPack);
	static void PatchBoomBoxPlayerVisuals(AFGBoomBoxPlayer* BoomBoxPlayer);
	static void ApplyNobeliskProjectileOverrides();
	static void PatchNobeliskProjectileActor(AFGProjectile* Projectile);
	static void OnPortableMinerBeginPlay(AFGPortableMiner* Miner);
	static void PatchHandheldPortableMiner(AFGPortableMinerDispenser* Dispenser, bool bEnsureReplacementVisible = true);
	static void OnWheeledVehicleBeginPlay(AFGWheeledVehicle* Vehicle);
	static void OnWheeledVehicleBeginPlayClientVisuals(AFGWheeledVehicle* Vehicle);
	static void OnWheeledVehicleProxyBeginPlay(AFGWheeledVehicleProxyActor* Proxy);
	static void OnWheeledVehicleHologramBeginPlay(AFGWheeledVehicleHologram* Hologram);
	static void PatchRailroadSignalVisuals(AFGBuildableRailroadSignal* Signal);
	static void OnRailroadVehicleBeginPlay(AFGRailroadVehicle* Vehicle);
	static void OnRailroadVehicleHologramBeginPlay(AFGRailroadVehicleHologram* Hologram);
	static void OnDroneVehicleBeginPlay(AFGDroneVehicle* Drone);
	static void OnDroneHologramBeginPlay(AFGBuildableDroneHologram* Hologram);
	static void OnStartingPodBeginPlay(AFGStartingPod* StartingPod);
	static void OnStartingPodIntroEvent(AFGStartingPod* StartingPod);
	static void PatchStartingPodVisuals(AFGStartingPod* StartingPod, int32 RetryAttempt = 0);
	static void PatchStartingPodCrates(AFGStartingPod* StartingPod);
	static void PatchStartingPodBuildGun(AFGStartingPod* StartingPod);
	static void OnDropPodBeginPlay(AFGDropPod* DropPod);
	static void OnCrashSiteDebrisActorBeginPlay(AFGCrashSiteDebrisActor* DebrisActor);
	static void OnCrashSiteDebrisBeginPlay(AFGCrashSiteDebris* CrashDebris);
	static void OnItemPickupSpawnableBeginPlay(AFGItemPickup_Spawnable* Pickup);
	static void SweepLevelCrashSitesAndPickups(ULevel* Level, UWorld* World);
	static void OnMantaBeginPlay(AFGManta* Manta);
	static void OnCreatureBeginPlay(AFGCreature* Creature);
	static void OnCrabHatcherSpawnBaby(AFGCrabHatcher* Hatcher);
	static void OnFlyingBabyCrabBeginPlay(AFGFlyingBabyCrab* BabyCrab);
	static void OnFlyingBabyCrabCleanup(AFGFlyingBabyCrab* BabyCrab);
	static bool PatchFactoryLegsComponent(UFGFactoryLegsComponent* LegsComp, const FFantisResolvedOverride& Resolved);
	static bool PatchStaticMeshComponent(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved);
	static bool PatchSkeletalMeshComponent(USkeletalMeshComponent* SkelComp, const FFantisResolvedOverride& Resolved);
	static int32 PatchConveyorLiftMeshes(AFGBuildableConveyorLift* Lift, const FFantisResolvedOverride& Resolved);
	static int32 PatchTradingPostStages(UObject* TargetObj, UStaticMesh* ReplacementMesh);
	static int32 PatchTradingPostHologramClass(UStaticMesh* FallbackReplacementMesh);
	static void OnTradingPostHologramBeginPlay(class AFGTradingPostHologram* Hologram);
	static int32 PatchBlueprintHierarchy(UClass* BuildableClass, const FFantisResolvedOverride& Resolved);
	static int32 PatchLightweightInstances(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved);
	static void RegisterNudgeTightMeshBoxes(UClass* BuildableClass, AFGBuildable* BuildableCDO, const FFantisVisualOverride& Override, const FFantisResolvedOverride& Resolved);
	static bool ShouldDowngradeNudgeClearanceToSoft(const AFGHologram* Hologram, const FFGClearanceData& ClearanceData, const FFGClearanceData& OtherClearanceData, AActor* OtherActor, EClearanceOverlapResult BaseResult);
	static void DowngradeNudgeClearanceDisqualifiersAfterCheck(AFGHologram* Hologram);
	static int32 PatchDecoratorFogPlanes(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved);
	static void RelocateVatVfxNotifies(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved);
	static bool PatchDescriptorIcons(const FFantisVisualOverride& Override);
	static bool ApplyDescriptorIconsByPath(const FString& DescPath, const FString& SmallIconPath, const FString& BigIconPath, const FString& ContextLabel);
	static void OnBuildableBeginPlay(AFGBuildable* Buildable);
	static void OnBuildableAfterBeginPlay(AFGBuildable* Buildable);
	static void OnFactoryProductionEffectsStarted(AFGBuildableFactory* Factory, bool bDidStartProducing);
	static void ApplyPhotosensitiveFlashingToIndicator(UFGProductionIndicatorInstanceComponent* IndComp);
	static void SyncAllProductionIndicatorFlashing();
	static void SyncAllFactorySomersloopVisuals();
	static void ApplyPhotosensitiveToAmmoType(UFGAmmoType* Ammo);
	static void SyncAllWeaponMuzzleFlashes();
};
