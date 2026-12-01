#include "FantisVisualPatcher.h"

#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"

#if !UE_SERVER
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableBlueprintDesigner.h"
#include "Buildables/FGBuildableCalendar.h"
#include "Buildables/FGBuildableConveyorBelt.h"
#include "Buildables/FGBuildableConveyorLift.h"
#include "Buildables/FGBuildableFactory.h"
#include "Buildables/FGBuildablePipeBase.h"
#include "Buildables/FGBuildablePole.h"
#include "Buildables/FGBuildablePowerStorage.h"
#include "Buildables/FGBuildableSpaceElevator.h"
#include "Buildables/FGBuildableTradingPost.h"
#include "Animation/AnimSequence.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "CoreGlobals.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/InheritableComponentHandler.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Equipment/FGBuildGun.h"
#include "Equipment/FGEquipmentStunSpear.h"
#include "FGBackgroundThread.h"
#include "FGBuildableSubsystem.h"
#include "FGBuildablePolePipe.h"
#include "FGColoredInstanceMeshProxy.h"
#include "FGCrashSiteBaseActor.h"
#include "FGCrashSiteDebris.h"
#include "FGCrashSiteDebrisActor.h"
#include "FGCustomizationRecipe.h"
#include "FGDecorationTemplate.h"
#include "FGDropPod.h"
#include "FGEventSubsystem.h"
#include "FGFactoryLegsComponent.h"
#include "FGFactorySettings.h"
#include "FGGamePhase.h"
#include "FGGamePhaseManager.h"
#include "FGLadderComponent.h"
#include "FGManta.h"
#include "FGPortableMiner.h"
#include "Equipment/FGPortableMinerDispenser.h"
#include "FGProductionIndicatorInstanceComponent.h"
#include "FGRecipe.h"
#include "FGStartingPod.h"
#include "FGVertexAnimatedMeshComponent.h"
#include "InstanceData.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CoreMiscDefines.h"
#include "Hologram/FGWheeledVehicleHologram.h"
#include "Patching/NativeHookManager.h"
#include "Resources/FGItemDescriptor.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectHash.h"
#include "UObject/UnrealType.h"
#include "WheeledVehicles/FGWheeledVehicle.h"
#include "WheeledVehicles/FGWheeledVehicleProxyActor.h"
#include "FantisTitleScreenDiorama.inl"
#endif

struct FFantisResolvedOverride
{
	FName Id;
	FString PrimaryVanillaMeshName;
	TArray<FString> HideVanillaMeshNames;
	TWeakObjectPtr<UStaticMesh> ReplacementMesh;
	TWeakObjectPtr<UStaticMesh> HiddenVfxProxyMesh;
	bool bBlockVanillaColoring = true;
	bool bPatchConveyorBeltSplineMesh = false;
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
	TWeakObjectPtr<UStaticMesh> LiftBottomMesh;
	TWeakObjectPtr<UStaticMesh> LiftMidMesh;
	TWeakObjectPtr<UStaticMesh> LiftHalfMidMesh;
	TWeakObjectPtr<UStaticMesh> LiftTopMesh;
	TWeakObjectPtr<UStaticMesh> LiftBellowMesh;
	TWeakObjectPtr<UStaticMesh> LiftShelfMesh;
	bool bHideOtherVanillaStaticMeshes = false;
	bool bPatchTradingPostStages = false;
	bool bUseActorChimneyForVatLocal = false;
	TWeakObjectPtr<UStaticMesh> ReplacementLegMesh;
	TWeakObjectPtr<UStaticMesh> ReplacementFootMesh;
	bool bVerifyLadderOverlap = false;
	TMap<FString, TWeakObjectPtr<UStaticMesh>> SecondaryMeshReplacements;
	bool bPatchPipelineSplineMesh = false;
	TWeakObjectPtr<UStaticMesh> ReplacementPipeSupportHeadMesh;
};

namespace
{
bool MatchesNameList(const FString& CandidateName, const TArray<FString>& Names)
{
	for (const FString& Name : Names)
	{
		if (CandidateName.Equals(Name, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool ShouldHideMeshName(const FString& MeshName, const FFantisResolvedOverride& Resolved)
{
	return MatchesNameList(MeshName, Resolved.HideVanillaMeshNames);
}

#if !UE_SERVER
TSet<FName> GAppliedOverrideIds;
TMap<TWeakObjectPtr<UClass>, FFantisResolvedOverride> GRuntimeOverridesByClass;
FDelegateHandle GBuildableBeginPlayHandle;
FDelegateHandle GStartProductionEffectsHandle;
FDelegateHandle GBuildGunBeginPlayHandle;
FDelegateHandle GBuildGunEquipHandle;
FDelegateHandle GBuildGunUnEquipHandle;
FDelegateHandle GBuildGunGotoDismantleHandle;
FDelegateHandle GBuildGunGotoBuildHandle;
FDelegateHandle GBuildGunGotoPaintHandle;
FDelegateHandle GBuildGunGotoMenuHandle;
FDelegateHandle GEquipmentBeginPlayHandle;
FDelegateHandle GStunSpearEquipHandle;
FDelegateHandle GStunSpearUnEquipHandle;
FDelegateHandle GEquipmentSetVisHandle;
FDelegateHandle GEquipmentPostCamModeHandle;
FDelegateHandle GPortableMinerBeginPlayHandle;
FDelegateHandle GGamePhaseBeginPlayHandle;
FDelegateHandle GGamePhaseUpdateHandle;
FDelegateHandle GGamePhaseOnRepHandle;
FDelegateHandle GWheeledVehicleBeginPlayHandle;
FDelegateHandle GWheeledVehicleProxyBeginPlayHandle;
FDelegateHandle GWheeledVehicleHologramBeginPlayHandle;
FDelegateHandle GStartingPodBeginPlayHandle;
FDelegateHandle GVisualStartingPodSetupAfterHandle;
FDelegateHandle GStartingPodEndAfterHandle;
FDelegateHandle GDropPodBeginPlayHandle;
FDelegateHandle GCrashSiteDebrisActorBeginPlayHandle;
FDelegateHandle GCrashSiteDebrisBeginPlayHandle;
FDelegateHandle GMantaBeginPlayHandle;
TWeakObjectPtr<UStaticMesh> GCachedArchitectsStaffMesh;
TWeakObjectPtr<UStaticMesh> GCachedWardingRodMesh;
TWeakObjectPtr<UStaticMesh> GCachedHandDredgeRigMesh;
TWeakObjectPtr<UStaticMesh> GCachedHandDredgeRigItemMesh;
TWeakObjectPtr<USkeletalMesh> GCachedDragonMesh;
TWeakObjectPtr<UAnimSequence> GCachedDragonGlideAnim;
TWeakObjectPtr<UStaticMesh> GCachedDragonHatchMesh;
TWeakObjectPtr<USkeletalMesh> GCachedDragonHatchSkelMesh;
TWeakObjectPtr<UAnimSequence> GCachedDragonHatchAnim;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase1Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase2Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase3Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP2AstrolabeMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3ButtressesMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3AstrolabeOuterMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3AstrolabeInnerMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3BeaconsMesh;
TWeakObjectPtr<UStaticMesh> GCachedGrandAssemblerCamsMesh;
TWeakObjectPtr<UStaticMesh> GCachedDeepCoreDrillBitMesh;
TWeakObjectPtr<UStaticMesh> GCachedAetherCapacitorRotorMesh;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselDoorMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselScreenMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselSeatMesh;
TWeakObjectPtr<UStaticMesh> GCachedStartingPodCrateMesh;
TWeakObjectPtr<UStaticMesh> GCachedCrashSiteVesselMesh;
TWeakObjectPtr<UStaticMesh> GCachedWreckDebrisMeshes[4];
bool GbHooksInstalled = false;
bool GbAppliedFoundationMaterial = false;
bool GbAppliedWallMaterial = false;
bool GbAppliedDressedStoneFoundationMaterial = false;
bool GbAppliedDressedStoneWallMaterial = false;
bool GbAppliedFactoryLegsSettings = false;
bool GbAppliedEquipmentCaches = false;
bool GbAppliedSpirePhaseCaches = false;
bool GbAppliedVehicleCaches = false;
bool GbAppliedDropPodCaches = false;
bool GbAppliedMantaDragon = false;
bool GbAppliedShopTierSkins = false;

enum class EAnimatedVisualKind : uint8
{
	SpireP2Halo,
	SpireP3Buttresses,
	SpireP3AstroOuter,
	SpireP3AstroInner,
	SpireP3Beacons,
	GrandAssemblerCams,
	DeepCoreDrillBit,
	AetherCapacitorRotor,
};

struct FFantisAnimatedAttachment
{
	TWeakObjectPtr<AActor> Owner;
	TWeakObjectPtr<UStaticMeshComponent> Comp;
	EAnimatedVisualKind Kind = EAnimatedVisualKind::SpireP2Halo;
	FVector BaseLocation = FVector::ZeroVector;
	float PhaseSec = 0.0f;
	float AngleDeg = 0.0f;
	float SpeedBlend = 0.0f;
};

TArray<FFantisAnimatedAttachment> GAnimatedAttachments;
FTSTicker::FDelegateHandle GAnimTickerHandle;

int32 PatchBlueprintDesignerMeshes(AFGBuildable* Buildable, const FFantisResolvedOverride& Resolved)
{
	AFGBuildableBlueprintDesigner* Designer = Cast<AFGBuildableBlueprintDesigner>(Buildable);
	if (!IsValid(Designer))
	{
		return 0;
	}

	int32 Patched = 0;
	if (const TWeakObjectPtr<UStaticMesh>* FoundFloorTile = Resolved.SecondaryMeshReplacements.Find(TEXT("SM_BlueprintDesigner_BaseCenter_01")))
	{
		if (UStaticMesh* FloorTileMesh = FoundFloorTile->Get())
		{
			if (Designer->mFloorMeshTile != FloorTileMesh)
			{
				Designer->mFloorMeshTile = FloorTileMesh;
				++Patched;
			}
			if (IsValid(Designer->mFloorMeshComponent))
			{
				if (Designer->mFloorMeshComponent->GetStaticMesh() != FloorTileMesh)
				{
					Designer->mFloorMeshComponent->SetStaticMesh(FloorTileMesh);
					++Patched;
				}
				Designer->mFloorMeshComponent->EmptyOverrideMaterials();
			}
		}
	}

	if (IsValid(Designer->mTerminalMesh))
	{
		if (UStaticMesh* LecternMesh = Resolved.ReplacementMesh.Get())
		{
			if (Designer->mTerminalMesh->GetStaticMesh() != LecternMesh)
			{
				Designer->mTerminalMesh->SetStaticMesh(LecternMesh);
				++Patched;
			}
			Designer->mTerminalMesh->EmptyOverrideMaterials();
			Designer->mTerminalMesh->mBlockColoring = Resolved.bBlockVanillaColoring;
			Designer->mTerminalMesh->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
		}
	}

	return Patched;
}

void DestroyAnimatedComponentsByPrefix(AActor* Owner, const TCHAR* Prefix)
{
	if (!IsValid(Owner))
	{
		return;
	}
	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* SMC : MeshComps)
	{
		if (IsValid(SMC) && SMC->GetName().StartsWith(Prefix, ESearchCase::IgnoreCase))
		{
			for (int32 i = GAnimatedAttachments.Num() - 1; i >= 0; --i)
			{
				if (GAnimatedAttachments[i].Comp.Get() == SMC)
				{
					GAnimatedAttachments.RemoveAtSwap(i);
				}
			}
			SMC->DestroyComponent();
		}
	}
}

void AttachOrSyncAnimatedComponent(
	AActor* Owner,
	const FName CompName,
	UStaticMesh* Mesh,
	const FVector& BaseLocalLoc,
	const EAnimatedVisualKind Kind)
{
	if (!IsValid(Owner) || !IsValid(Mesh) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}
	USceneComponent* RootComp = Owner->GetRootComponent();
	UWorld* World = Owner->GetWorld();
	if (!IsValid(RootComp) || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	UStaticMeshComponent* TargetSMC = nullptr;
	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* Existing : MeshComps)
	{
		if (IsValid(Existing) && Existing->GetFName() == CompName)
		{
			TargetSMC = Existing;
			break;
		}
	}

	if (!IsValid(TargetSMC))
	{
		TargetSMC = NewObject<UStaticMeshComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(TargetSMC))
		{
			return;
		}
		TargetSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		TargetSMC->SetGenerateOverlapEvents(false);
		TargetSMC->SetCastShadow(true);
		TargetSMC->bCastStaticShadow = false;
		TargetSMC->SetComponentTickEnabled(false);
		TargetSMC->SetupAttachment(RootComp);
		TargetSMC->SetRelativeLocationAndRotation(BaseLocalLoc, FRotator::ZeroRotator);
		TargetSMC->RegisterComponent();
	}
	else if (TargetSMC->GetAttachParent() != RootComp)
	{
		TargetSMC->AttachToComponent(RootComp, FAttachmentTransformRules::KeepRelativeTransform);
		TargetSMC->SetRelativeLocationAndRotation(BaseLocalLoc, FRotator::ZeroRotator);
	}

	if (TargetSMC->GetStaticMesh() != Mesh)
	{
		TargetSMC->SetStaticMesh(Mesh);
	}
	TargetSMC->EmptyOverrideMaterials();
	TargetSMC->SetVisibility(true, false);
	TargetSMC->SetHiddenInGame(false, false);
	TargetSMC->MarkRenderStateDirty();

	for (FFantisAnimatedAttachment& Entry : GAnimatedAttachments)
	{
		if (Entry.Comp.Get() == TargetSMC)
		{
			Entry.Owner = Owner;
			Entry.Kind = Kind;
			Entry.BaseLocation = BaseLocalLoc;
			return;
		}
	}

	FFantisAnimatedAttachment NewEntry;
	NewEntry.Owner = Owner;
	NewEntry.Comp = TargetSMC;
	NewEntry.Kind = Kind;
	NewEntry.BaseLocation = BaseLocalLoc;
	NewEntry.PhaseSec = FMath::Abs(FMath::Fmod(Owner->GetActorLocation().X * 0.0017f + Owner->GetActorLocation().Y * 0.0023f, 6.283185f));
	GAnimatedAttachments.Add(MoveTemp(NewEntry));
}

bool TickVisualAnimations(float DeltaTime)
{
	if (!IsInGameThread() || IsRunningDedicatedServer())
	{
		return true;
	}

	const float Dt = FMath::Clamp(DeltaTime, 0.0f, 0.1f);
	if (Dt <= 0.0f)
	{
		return true;
	}

	for (int32 i = GAnimatedAttachments.Num() - 1; i >= 0; --i)
	{
		FFantisAnimatedAttachment& Entry = GAnimatedAttachments[i];
		AActor* Owner = Entry.Owner.Get();
		UStaticMeshComponent* Comp = Entry.Comp.Get();
		if (!IsValid(Owner) || !IsValid(Comp) || !Comp->IsRegistered() || !IsValid(Owner->GetWorld()))
		{
			GAnimatedAttachments.RemoveAtSwap(i);
			continue;
		}

		Entry.PhaseSec += Dt;
		FVector NewLoc = Entry.BaseLocation;
		FRotator NewRot = FRotator::ZeroRotator;

		switch (Entry.Kind)
		{
		case EAnimatedVisualKind::SpireP2Halo:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 9.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;

		case EAnimatedVisualKind::SpireP3Buttresses:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 4.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 55.0f * FMath::Sin(0.65f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3AstroOuter:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 14.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 8.0f * FMath::Sin(0.45f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3AstroInner:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 24.0f * Dt + 360.0f, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Roll = 12.0f * FMath::Cos(0.70f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3Beacons:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 18.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 25.0f * FMath::Sin(1.10f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::GrandAssemblerCams:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 110.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::DeepCoreDrillBit:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 240.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 18.0f * Entry.SpeedBlend * FMath::Sin(3.2f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::AetherCapacitorRotor:
		{
			const AFGBuildablePowerStorage* Storage = Cast<AFGBuildablePowerStorage>(Owner);
			float TargetBlend = 0.25f;
			if (Storage)
			{
				const EBatteryStatus Status = Storage->GetBatteryStatus();
				if (Status == EBatteryStatus::BS_PowerIn
					|| Status == EBatteryStatus::BS_PowerOut
					|| Storage->GetPowerStorePercent() > 0.01f)
				{
					TargetBlend = 1.0f;
				}
			}
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 110.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;
		}
		}

		Comp->SetRelativeLocationAndRotation(NewLoc, NewRot, false, nullptr, ETeleportType::None);
	}

	return true;
}

UStaticMesh* LoadAndKeepStaticMeshAsset(const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache, const TCHAR* ContextLabel)
{
	if (OutCache.IsValid())
	{
		return OutCache.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load %s mesh '%s'."), ContextLabel, AssetPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
	{
		FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
	}
	OutCache = Loaded;
	return Loaded;
}

void HideMeshRenderPassOnly(UMeshComponent* MeshComp)
{
	if (!IsValid(MeshComp))
	{
		return;
	}
	MeshComp->SetRenderInMainPass(false);
	MeshComp->SetRenderInDepthPass(false);
	MeshComp->SetRenderCustomDepth(false);
	MeshComp->SetCastShadow(false);
	MeshComp->bCastDynamicShadow = false;
	MeshComp->bCastStaticShadow = false;
	MeshComp->bAffectDynamicIndirectLighting = false;
	MeshComp->bAffectDistanceFieldLighting = false;
	MeshComp->bVisibleInRayTracing = false;
	MeshComp->bVisibleInReflectionCaptures = false;
	MeshComp->SetVisibility(false, false);
	MeshComp->SetHiddenInGame(true, false);
}

UStaticMeshComponent* AttachOrRefreshVehicleStaticPart(
	AActor* OwnerActor,
	USceneComponent* ParentComp,
	const FName SocketName,
	const FName PartTag,
	UStaticMesh* MeshAsset)
{
	if (!IsValid(OwnerActor) || !IsValid(ParentComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}

	const FString TagPrefix = PartTag.ToString();
	UStaticMeshComponent* PartSMC = nullptr;
	for (USceneComponent* Child : ParentComp->GetAttachChildren())
	{
		if (UStaticMeshComponent* Candidate = Cast<UStaticMeshComponent>(Child))
		{
			if (Candidate->ComponentTags.Contains(PartTag) || Candidate->GetName().StartsWith(TagPrefix))
			{
				PartSMC = Candidate;
				break;
			}
		}
	}

	if (!IsValid(PartSMC))
	{
		const FName CompName = MakeUniqueObjectName(OwnerActor, UStaticMeshComponent::StaticClass(), PartTag);
		PartSMC = NewObject<UStaticMeshComponent>(OwnerActor, CompName);
		if (!IsValid(PartSMC))
		{
			return nullptr;
		}
		PartSMC->ComponentTags.AddUnique(PartTag);
		PartSMC->SetStaticMesh(MeshAsset);
		PartSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PartSMC->SetGenerateOverlapEvents(false);
		PartSMC->SetupAttachment(ParentComp, SocketName);
		PartSMC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		PartSMC->SetRelativeScale3D(FVector::OneVector);
		PartSMC->RegisterComponent();
	}
	else
	{
		if (PartSMC->GetStaticMesh() != MeshAsset)
		{
			PartSMC->SetStaticMesh(MeshAsset);
		}
		PartSMC->SetVisibility(true, false);
		PartSMC->SetHiddenInGame(false, false);
	}
	return PartSMC;
}

FTransform ComputeBoneRefComponentTransform(const USkeletalMesh* SkelMesh, const FName BoneName)
{
	if (!IsValid(SkelMesh) || BoneName.IsNone())
	{
		return FTransform::Identity;
	}
	const FReferenceSkeleton& RefSkel = SkelMesh->GetRefSkeleton();
	int32 BoneIdx = RefSkel.FindBoneIndex(BoneName);
	if (BoneIdx == INDEX_NONE)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Ref bone '%s' not found on skeletal mesh '%s'."), *BoneName.ToString(), *SkelMesh->GetName());
		return FTransform::Identity;
	}
	const TArray<FTransform>& RefPoses = RefSkel.GetRefBonePose();
	FTransform CompTransform = FTransform::Identity;
	while (BoneIdx != INDEX_NONE && RefPoses.IsValidIndex(BoneIdx))
	{
		CompTransform = CompTransform * RefPoses[BoneIdx];
		BoneIdx = RefSkel.GetParentIndex(BoneIdx);
	}
	return CompTransform;
}

UStaticMeshComponent* AttachPartToRefBoneSpace(
	AActor* OwnerActor,
	USkeletalMeshComponent* SkelComp,
	const FName BoneName,
	const FName PartTag,
	UStaticMesh* MeshAsset)
{
	if (!IsValid(OwnerActor) || !IsValid(SkelComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}
	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	const FTransform RelTransform = ComputeBoneRefComponentTransform(SkelAsset, BoneName).Inverse();
	UStaticMeshComponent* PartSMC = AttachOrRefreshVehicleStaticPart(
		OwnerActor,
		SkelComp,
		BoneName,
		PartTag,
		MeshAsset);
	if (IsValid(PartSMC))
	{
		PartSMC->SetRelativeTransform(RelTransform);
	}
	return PartSMC;
}

UStaticMeshComponent* ReplaceWeaponSkelWithStaticMesh(
	AActor* OwnerActor,
	USkeletalMeshComponent* SkelComp,
	const FName BoneName,
	const FName PartTag,
	UStaticMesh* MeshAsset,
	const bool bEnsureReplacementVisible)
{
	if (!IsValid(OwnerActor) || !IsValid(SkelComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}

	// Keep skeletal bone transforms ticking through montages while hiding vanilla render/depth passes.
	SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(SkelComp);

	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	UStaticMeshComponent* PartSMC = (IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(BoneName) != INDEX_NONE)
		? AttachPartToRefBoneSpace(OwnerActor, SkelComp, BoneName, PartTag, MeshAsset)
		: AttachOrRefreshVehicleStaticPart(OwnerActor, SkelComp, NAME_None, PartTag, MeshAsset);
	if (IsValid(PartSMC))
	{
		PartSMC->SetOnlyOwnerSee(SkelComp->bOnlyOwnerSee);
		PartSMC->SetOwnerNoSee(SkelComp->bOwnerNoSee);
		PartSMC->SetVisibility(bEnsureReplacementVisible, false);
		PartSMC->SetHiddenInGame(!bEnsureReplacementVisible, false);
	}
	return PartSMC;
}

bool HideAndClearWireSkelComponent(USkeletalMeshComponent* SkelComp)
{
	if (!IsValid(SkelComp))
	{
		return false;
	}
	const bool bHadAssetOrVisible = (SkelComp->GetSkeletalMeshAsset() != nullptr)
		|| SkelComp->IsVisible()
		|| !SkelComp->bHiddenInGame
		|| SkelComp->CastShadow;
	SkelComp->SetSkeletalMesh(nullptr);
	SkelComp->SetVisibility(false, true);
	SkelComp->SetHiddenInGame(true, true);
	SkelComp->SetCastShadow(false);
	SkelComp->bCastDynamicShadow = false;
	SkelComp->bCastStaticShadow = false;
	if (!SkelComp->IsTemplate())
	{
		SkelComp->DestroyComponent();
	}
	return bHadAssetOrVisible;
}

bool SuppressVatWireMesh(UStaticMeshComponent* SMC)
{
	if (!IsValid(SMC))
	{
		return false;
	}

	bool bModified = false;
	UClass* CompClass = SMC->GetClass();

	for (const TCHAR* ObjPropName : { TEXT("mWireMesh"), TEXT("mAnimationAsset") })
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(CompClass, ObjPropName))
		{
			if (ObjProp->GetObjectPropertyValue_InContainer(SMC) != nullptr)
			{
				ObjProp->SetObjectPropertyValue_InContainer(SMC, nullptr);
				bModified = true;
			}
		}
	}

	for (const TCHAR* BoolPropName : { TEXT("bHasWire"), TEXT("bNeedsSimulationForWires") })
	{
		if (FBoolProperty* BoolProp = FindFProperty<FBoolProperty>(CompClass, BoolPropName))
		{
			if (BoolProp->GetPropertyValue_InContainer(SMC))
			{
				BoolProp->SetPropertyValue_InContainer(SMC, false);
				bModified = true;
			}
		}
	}

	if (FObjectProperty* SpawnedWireProp = FindFProperty<FObjectProperty>(CompClass, TEXT("mSpawnedWireMeshComponent")))
	{
		if (USkeletalMeshComponent* WireComp = Cast<USkeletalMeshComponent>(SpawnedWireProp->GetObjectPropertyValue_InContainer(SMC)))
		{
			HideAndClearWireSkelComponent(WireComp);
			SpawnedWireProp->SetObjectPropertyValue_InContainer(SMC, nullptr);
			bModified = true;
		}
	}

	const TArray<USceneComponent*> AttachChildren = SMC->GetAttachChildren();
	for (USceneComponent* Child : AttachChildren)
	{
		if (USkeletalMeshComponent* ChildSkel = Cast<USkeletalMeshComponent>(Child))
		{
			if (HideAndClearWireSkelComponent(ChildSkel))
			{
				bModified = true;
			}
		}
	}

	return bModified;
}
#endif
} // namespace

const TArray<FFantisVisualOverride>& FFantisVisualPatcher::GetOverrides()
{
	static const TArray<FFantisVisualOverride> Overrides = []()
	{
		TArray<FFantisVisualOverride> Items = {
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_StoneBloomery"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C");
			O.PrimaryVanillaMeshName = TEXT("SmelterMk1_static");
			O.HideVanillaMeshNames = { TEXT("SM_VAT_Smelter_01") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery.SM_FF_StoneBloomery");
			O.ReplacementSmallIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512");
			O.bBlockVanillaColoring = true;
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-125.0, -238.0, 245.0);
			O.bRelocateChimneyVfx = true;
			O.ChimneyVfxVatLocalLocation = FVector(0.0, 20.0, 820.0);
			O.ChimneyVfxActorLocation = FVector(0.0, -50.0, 825.0);
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_WoodRollerBeltMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Build_ConveyorBeltMk1.Build_ConveyorBeltMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Desc_ConveyorBeltMk1.Desc_ConveyorBeltMk1_C"),
			TEXT("SM_ConveyorBelt_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodRollerBelt_Mk1.SM_FF_WoodRollerBelt_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_256.T_Icon_WoodRollerBelt_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
			true,
			true,
			{},
		},
		{
			FName(TEXT("Stage0_WoodConveyorPole")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPole/Build_ConveyorPole.Build_ConveyorPole_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPole/Desc_ConveyorPole.Desc_ConveyorPole_C"),
			TEXT("SM_ConveyorPole_02"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_02.SM_FF_WoodConveyorPole_02"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodConveyorPole_256.T_Icon_WoodConveyorPole_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodConveyorPole_512.T_Icon_WoodConveyorPole_512"),
			true,
			false,
			{
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_01.SM_FF_WoodConveyorPole_01"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_02.SM_FF_WoodConveyorPole_02"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_03.SM_FF_WoodConveyorPole_03"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_04.SM_FF_WoodConveyorPole_04"),
			},
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberSawmill"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Desc_ConstructorMk1.Desc_ConstructorMk1_C");
			O.PrimaryVanillaMeshName = TEXT("ConstructorMk1_static");
			O.HideVanillaMeshNames = { TEXT("SM_VAT_Constructor_MK1") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSawmill.SM_FF_TimberSawmill");
			O.ReplacementSmallIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_256.T_Icon_TimberSawmill_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_512.T_Icon_TimberSawmill_512");
			O.bBlockVanillaColoring = true;
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-225.0, -365.0, 455.0);
			O.bDisableVatVfx = true;
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_HearthBurner"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Desc_GeneratorBiomass_Automated.Desc_GeneratorBiomass_Automated_C");
			O.PrimaryVanillaMeshName = TEXT("GeneratorBiomass_static");
			O.HideVanillaMeshNames = { TEXT("SM_VA_GeneratorBiomass") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HearthBurner.SM_FF_HearthBurner");
			O.ReplacementSmallIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_256.T_Icon_HearthBurner_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_512.T_Icon_HearthBurner_512");
			O.bBlockVanillaColoring = true;
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-195.0, 255.0, 365.0);
			O.bRelocateChimneyVfx = true;
			O.ChimneyVfxVatLocalLocation = FVector(0.0, 0.0, 635.0);
			O.ChimneyVfxActorLocation = FVector(0.0, 0.0, 635.0);
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_TimberPowerPostMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Build_PowerPoleMk1.Build_PowerPoleMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Desc_PowerPoleMk1.Desc_PowerPoleMk1_C"),
			TEXT("SM_PowerPole_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberPowerPost_Mk1.SM_FF_TimberPowerPost_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_256.T_Icon_TimberPowerPost_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_512.T_Icon_TimberPowerPost_Mk1_512"),
			true,
		},
		{
			FName(TEXT("Stage0_TimberAugerMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Build_MinerMk1.Build_MinerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Desc_MinerMk1.Desc_MinerMk1_C"),
			TEXT("MinerMk1_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberAuger_Mk1.SM_FF_TimberAuger_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_256.T_Icon_TimberAuger_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_512.T_Icon_TimberAuger_Mk1_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_MinerMk1") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
			true,
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberStorageChest"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Desc_StorageContainerMk1.Desc_StorageContainerMk1_C");
			O.PrimaryVanillaMeshName = TEXT("StorageContainerMk1_static");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberStorageChest.SM_FF_TimberStorageChest");
			O.ReplacementSmallIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_256.T_Icon_TimberStorageChest_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512");
			O.bBlockVanillaColoring = true;
			O.bSuppressDecoratorFogPlanes = true;
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_TimberSplitter")),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Desc_ConveyorAttachmentSplitter.Desc_ConveyorAttachmentSplitter_C"),
			TEXT("SM_Splitter_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSplitter.SM_FF_TimberSplitter"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_256.T_Icon_TimberSplitter_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_512.T_Icon_TimberSplitter_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_TimberMerger")),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Merger/Build_ConveyorAttachmentMerger.Build_ConveyorAttachmentMerger_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Merger/Desc_ConveyorAttachmentMerger.Desc_ConveyorAttachmentMerger_C"),
			TEXT("SM_Merger_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberMerger.SM_FF_TimberMerger"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberMerger_256.T_Icon_TimberMerger_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberMerger_512.T_Icon_TimberMerger_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_WoodConveyorLiftMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Build_ConveyorLiftMk1.Build_ConveyorLiftMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Desc_ConveyorLiftMk1.Desc_ConveyorLiftMk1_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bottom.SM_FF_WoodLift_Bottom"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodLift_Mk1_256.T_Icon_WoodLift_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodLift_Mk1_512.T_Icon_WoodLift_Mk1_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			true,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bottom.SM_FF_WoodLift_Bottom"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Mid.SM_FF_WoodLift_Mid"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_HalfMid.SM_FF_WoodLift_HalfMid"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Top.SM_FF_WoodLift_Top"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bellow.SM_FF_WoodLift_Bellow"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Shelf.SM_FF_WoodLift_Shelf"),
		},
		{
			FName(TEXT("Stage0_StoneWorkbench")),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBench.Build_WorkBench_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Desc_WorkBench.Desc_WorkBench_C"),
			TEXT("Workbench_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneWorkbench.SM_FF_StoneWorkbench"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneWorkbench_256.T_Icon_StoneWorkbench_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneWorkbench_512.T_Icon_StoneWorkbench_512"),
			true,
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberWorkshop"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Desc_Workshop.Desc_Workshop_C");
			O.PrimaryVanillaMeshName = TEXT("SM_WorkShop");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberWorkshop.SM_FF_TimberWorkshop");
			O.ReplacementSmallIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512");
			O.bBlockVanillaColoring = true;
			O.bSuppressDecoratorFogPlanes = true;
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_ScholarsStudy")),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Build_Mam.Build_Mam_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Desc_Mam.Desc_Mam_C"),
			TEXT("SM_Mam_02"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ScholarsStudy.SM_FF_ScholarsStudy"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_256.T_Icon_ScholarsStudy_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_512.T_Icon_ScholarsStudy_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_WoodenLookoutTower")),
			TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Build_LookoutTower.Build_LookoutTower_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Desc_LookoutTower.Desc_LookoutTower_C"),
			TEXT("SM_LookOutTower_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodenLookoutTower.SM_FF_WoodenLookoutTower"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodenLookoutTower_256.T_Icon_WoodenLookoutTower_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodenLookoutTower_512.T_Icon_WoodenLookoutTower_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
			true,
		},
		{
			FName(TEXT("Stage0_TheKeepHUB")),
			TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Build_TradingPost.Build_TradingPost_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Desc_TradingPost.Desc_TradingPost_C"),
			TEXT("SM_Hub_Stg_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB.SM_FF_TheKeep_HUB"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_256.T_Icon_TheKeep_HUB_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_512.T_Icon_TheKeep_HUB_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_Tradingpost") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			true,
			true,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
			true,
		},
		{
			FName(TEXT("Stage0_HubWorkbench")),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBenchIntegrated.Build_WorkBenchIntegrated_C"),
			FString(),
			TEXT("WorkbenchIntegrated_static_LOD0"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubWorkbench.SM_FF_HubWorkbench"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_HubHearthBurner")),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
			FString(),
			TEXT("HubBiomass_static_LOD0"),
			{ TEXT("SM_VA_GeneratorBiomass") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubHearthBurner.SM_FF_HubHearthBurner"),
			FString(),
			FString(),
			true,
			false,
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets"),
			true,
			true,
			FVector(120.0, -145.0, 255.0),
			FRotator::ZeroRotator,
			true,
			FVector::ZeroVector,
			FVector(0.0, 0.0, 415.0),
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			true,
		},
		{
			FName(TEXT("Stage0_HubStorageBox")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageIntegrated.Build_StorageIntegrated_C"),
			FString(),
			TEXT("StoragePlayer_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_PersonalStorageBox")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StoragePlayer.Build_StoragePlayer_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Desc_StoragePlayer.Desc_StoragePlayer_C"),
			TEXT("StoragePlayer_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HubStorageBox_256.T_Icon_HubStorageBox_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HubStorageBox_512.T_Icon_HubStorageBox_512"),
			true,
		},
		{
			FName(TEXT("Stage0_HubTerminal")),
			TEXT("/Game/FactoryGame/Buildable/Factory/HubTerminal/Build_HubTerminal.Build_HubTerminal_C"),
			FString(),
			TEXT("HubTerminalStage1and2_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubTerminal.SM_FF_HubTerminal"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_SpireOfAscensionPhase1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/Build_SpaceElevator.Build_SpaceElevator_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/Desc_SpaceElevator.Desc_SpaceElevator_C"),
			TEXT("SpaceElevator"),
			{
				TEXT("SM_SpaceElevator_MidPart_01"),
				TEXT("SM_SpaceElevator_MidPart_02"),
				TEXT("SpaceElevator_Elevator_LOD0_static"),
				TEXT("SpaceElevator_UpperLine_LOD0_static"),
				TEXT("InputFogPlane"),
			},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireOfAscension_Phase1.SM_FF_SpireOfAscension_Phase1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_256.T_Icon_SpireOfAscension_Phase1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_512.T_Icon_SpireOfAscension_Phase1_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_SpaceElevatorArm_01") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireLeg.SM_FF_SpireLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireFoot.SM_FF_SpireFoot"),
			true,
		},
		{
			FName(TEXT("Stage2_IronRollerBeltMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Build_ConveyorBeltMk2.Build_ConveyorBeltMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Desc_ConveyorBeltMk2.Desc_ConveyorBeltMk2_C"),
			TEXT("SM_ConveyorBelt_Mk2"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronRollerBelt_Mk2.SM_FF_IronRollerBelt_Mk2"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_256.T_Icon_IronRollerBelt_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_512.T_Icon_IronRollerBelt_Mk2_512"),
			true,
			true,
		},
		{
			FName(TEXT("Stage2_IronConveyorPoleStackable")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Build_ConveyorPoleStackable.Build_ConveyorPoleStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Desc_ConveyorPoleStackable.Desc_ConveyorPoleStackable_C"),
			TEXT("ConveyorPoleMulti_01_static"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronConveyorPole_Stackable.SM_FF_IronConveyorPole_Stackable"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_256.T_Icon_IronConveyorPole_Stackable_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_512.T_Icon_IronConveyorPole_Stackable_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_IronConveyorLiftMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Build_ConveyorLiftMk2.Build_ConveyorLiftMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Desc_ConveyorLiftMk2.Desc_ConveyorLiftMk2_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bottom.SM_FF_IronLift_Bottom"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronLift_Mk2_256.T_Icon_IronLift_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronLift_Mk2_512.T_Icon_IronLift_Mk2_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			true,
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bottom.SM_FF_IronLift_Bottom"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Mid.SM_FF_IronLift_Mid"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_HalfMid.SM_FF_IronLift_HalfMid"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Top.SM_FF_IronLift_Top"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bellow.SM_FF_IronLift_Bellow"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Shelf.SM_FF_IronLift_Shelf"),
		},
		{
			FName(TEXT("Stage2_StonePowerPostMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk2/Build_PowerPoleMk2.Build_PowerPoleMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk2/Desc_PowerPoleMk2.Desc_PowerPoleMk2_C"),
			TEXT("SM_PowerPole_Mk2"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_StonePowerPost_Mk2.SM_FF_StonePowerPost_Mk2"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_StonePowerPost_Mk2_256.T_Icon_StonePowerPost_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_StonePowerPost_Mk2_512.T_Icon_StonePowerPost_Mk2_512"),
			true,
		},
		{
			FName(TEXT("Stage2_CobbleGearMason")),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Desc_AssemblerMk1.Desc_AssemblerMk1_C"),
			TEXT("AssemblerMk1_static"),
			{ TEXT("SM_Assembler_VAT") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason.SM_FF_CobbleGearMason"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_256.T_Icon_CobbleGearMason_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_512.T_Icon_CobbleGearMason_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			true,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_CatapultJumpPad")),
			TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Build_JumpPadAdjustable.Build_JumpPadAdjustable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Desc_JumpPadAdjustable.Desc_JumpPadAdjustable_C"),
			TEXT("SM_JumpPad_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CatapultJumpPad_Base.SM_FF_CatapultJumpPad_Base"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_256.T_Icon_CatapultJumpPad_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_512.T_Icon_CatapultJumpPad_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			false,
			{ { TEXT("SM_JumpPad_Top_01"), TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CatapultJumpPad_Deck.SM_FF_CatapultJumpPad_Deck") } },
		},
		{
			FName(TEXT("Stage2_HaystackLandingPad")),
			TEXT("/Game/FactoryGame/Buildable/Factory/LandingPad/Build_LandingPad.Build_LandingPad_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/LandingPad/Desc_LandingPad.Desc_LandingPad_C"),
			TEXT("LandingPad_static"),
			{ TEXT("LandingPad_Jelly") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_HaystackLandingPad.SM_FF_HaystackLandingPad"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_HaystackLandingPad_256.T_Icon_HaystackLandingPad_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_HaystackLandingPad_512.T_Icon_HaystackLandingPad_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("LandingPad_skl") },
		},
		{
			FName(TEXT("Stage2_GuildTributeKiln")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Build_ResourceSink.Build_ResourceSink_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Desc_ResourceSink.Desc_ResourceSink_C"),
			TEXT("SM_ResourceSink"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_GuildTributeKiln.SM_FF_GuildTributeKiln"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_256.T_Icon_GuildTributeKiln_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_512.T_Icon_GuildTributeKiln_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_ResourceSink") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_GuildQuartermasterStall")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/Build_ResourceSinkShop.Build_ResourceSinkShop_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/Desc_ResourceSinkShop.Desc_ResourceSinkShop_C"),
			TEXT("SM_ResourceSinkShop_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_GuildQuartermasterStall.SM_FF_GuildQuartermasterStall"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildQuartermasterStall_256.T_Icon_GuildQuartermasterStall_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildQuartermasterStall_512.T_Icon_GuildQuartermasterStall_512"),
			true,
		},
	};

	auto MakeTier3Override = [](
		const TCHAR* IdName,
		const TCHAR* BuildPath,
		const TCHAR* DescPath,
		const TCHAR* PrimaryMeshName,
		const TCHAR* MeshPath,
		const TCHAR* SmallIconPath,
		const TCHAR* BigIconPath) -> FFantisVisualOverride
	{
		FFantisVisualOverride O;
		O.Id = FName(IdName);
		O.TargetBuildableClassPath = BuildPath;
		O.TargetDescriptorClassPath = DescPath;
		O.PrimaryVanillaMeshName = PrimaryMeshName;
		O.ReplacementStaticMeshPath = MeshPath;
		O.ReplacementSmallIconPath = SmallIconPath;
		O.ReplacementBigIconPath = BigIconPath;
		return O;
	};

	// Tier 3 Early Steampunk & Brass Alloys visual overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_BrassFoundry"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Desc_FoundryMk1.Desc_FoundryMk1_C"),
			TEXT("FoundryMk1_static"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassFoundry.SM_FF_BrassFoundry"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassFoundry_256.T_Icon_BrassFoundry_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassFoundry_512.T_Icon_BrassFoundry_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_Foundry") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_WaterWheelPump"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Build_WaterPump.Build_WaterPump_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Desc_WaterPump.Desc_WaterPump_C"),
			TEXT("SM_WaterPump_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_WaterWheelPump.SM_FF_WaterWheelPump"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_WaterWheelPump_256.T_Icon_WaterWheelPump_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_WaterWheelPump_512.T_Icon_WaterWheelPump_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VA_WaterPump") };
		O.bDisableVatVfx = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeMk1"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline.Build_Pipeline_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Desc_Pipeline.Desc_Pipeline_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipe_Mk1.SM_FF_CopperPipe_Mk1"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeMk1Clean"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline_NoIndicator.Build_Pipeline_NoIndicator_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Desc_Pipeline_NoIndicator.Desc_Pipeline_NoIndicator_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipe_Mk1.SM_FF_CopperPipe_Mk1"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeSupport"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipelineSupport.Build_PipelineSupport_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_PipelineSupport.Desc_PipelineSupport_C"),
			TEXT("SM_HyperTubePole_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_01.SM_FF_CopperPipePole_01"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipeSupport_256.T_Icon_CopperPipeSupport_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CopperPipeSupport_512.T_Icon_CopperPipeSupport_512"));
		O.ReplacementPoleVariationMeshPaths = {
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_01.SM_FF_CopperPipePole_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_02.SM_FF_CopperPipePole_02"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_03.SM_FF_CopperPipePole_03"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_04.SM_FF_CopperPipePole_04"),
		};
		O.ReplacementPipeSupportHeadMeshPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipeSupport_Head.SM_FF_CopperPipeSupport_Head");
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassJunctionCross"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_Cross.Build_PipelineJunction_Cross_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Desc_PipelineJunction_Cross.Desc_PipelineJunction_Cross_C"),
		TEXT("SM_Pipe_Junction_Cross_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassJunction_Cross.SM_FF_BrassJunction_Cross"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassJunction_Cross_256.T_Icon_BrassJunction_Cross_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassJunction_Cross_512.T_Icon_BrassJunction_Cross_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassJunctionT"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_T.Build_PipelineJunction_T_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Desc_PipelineJunction_T.Desc_PipelineJunction_T_C"),
		TEXT("SM_PipeJunction_T_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassJunction_T.SM_FF_BrassJunction_T"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassJunction_T_256.T_Icon_BrassJunction_T_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassJunction_T_512.T_Icon_BrassJunction_T_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassValve"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeValve/Build_Valve.Build_Valve_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeValve/Desc_Valve.Desc_Valve_C"),
		TEXT("SM_PipeValve_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassValve.SM_FF_BrassValve"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassValve_256.T_Icon_BrassValve_256"),
		TEXT("/FantisFactory/Tier03/Icons/T_Icon_BrassValve_512.T_Icon_BrassValve_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_ClockworkPump"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePump/Build_PipelinePump.Build_PipelinePump_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePump/Desc_PipelinePump.Desc_PipelinePump_C"),
			TEXT("SM_PipePump"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_ClockworkPump.SM_FF_ClockworkPump"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_ClockworkPump_256.T_Icon_ClockworkPump_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_ClockworkPump_512.T_Icon_ClockworkPump_512"));
		O.HideVanillaMeshNames = { TEXT("SM_PowerPoleWall_MK1") };
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_StoneCistern"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageTank/Build_PipeStorageTank.Build_PipeStorageTank_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageTank/Desc_PipeStorageTank.Desc_PipeStorageTank_C"),
			TEXT("SM_FluidContainer_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_StoneCistern.SM_FF_StoneCistern"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_StoneCistern_256.T_Icon_StoneCistern_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_StoneCistern_512.T_Icon_StoneCistern_512"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CoachDepot"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_TruckStation.Build_TruckStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Desc_TruckStation.Desc_TruckStation_C"),
			TEXT("TruckStation_static"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CoachDepot.SM_FF_CoachDepot"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
			TEXT("/FantisFactory/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_TruckStation") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = false;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}

	// Tier 4 High Clockwork & Conjured Timber visual overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkGrandAssembler"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Build_ManufacturerMk1.Build_ManufacturerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Desc_ManufacturerMk1.Desc_ManufacturerMk1_C"),
			TEXT("SM_Manufacturer"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkGrandAssembler.SM_FF_ClockworkGrandAssembler"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkGrandAssembler_256.T_Icon_ClockworkGrandAssembler_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkGrandAssembler_512.T_Icon_ClockworkGrandAssembler_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_Manufacturer") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_DeepCoreDrill"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Build_MinerMk2.Build_MinerMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Desc_MinerMk2.Desc_MinerMk2_C"),
			TEXT("MinerMk2_static"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DeepCoreDrill.SM_FF_DeepCoreDrill"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_DeepCoreDrill_256.T_Icon_DeepCoreDrill_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_DeepCoreDrill_512.T_Icon_DeepCoreDrill_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_MinerMk2") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_GrandStorageVault"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Build_StorageContainerMk2.Build_StorageContainerMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Desc_StorageContainerMk2.Desc_StorageContainerMk2_C"),
			TEXT("StorageContainerMk2_static"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_GrandStorageVault.SM_FF_GrandStorageVault"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_GrandStorageVault_256.T_Icon_GrandStorageVault_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_GrandStorageVault_512.T_Icon_GrandStorageVault_512"));
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_AetherCapacitor"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Build_PowerStorageMk1.Build_PowerStorageMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Desc_PowerStorageMk1.Desc_PowerStorageMk1_C"),
			TEXT("SM_PowerStorage_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_AetherCapacitor.SM_FF_AetherCapacitor"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_AetherCapacitor_256.T_Icon_AetherCapacitor_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_AetherCapacitor_512.T_Icon_AetherCapacitor_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_PowerStorage_01") };
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PowerTower"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTower.Build_PowerTower_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Desc_PowerTower.Desc_PowerTower_C"),
			TEXT("SM_PowerTower_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower.SM_FF_PowerTower"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PowerTower_256.T_Icon_PowerTower_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PowerTower_512.T_Icon_PowerTower_512"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PowerTowerPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTowerPlatform.Build_PowerTowerPlatform_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Desc_PowerTowerPlatform.Desc_PowerTowerPlatform_C"),
			TEXT("SM_PowerTower_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower.SM_FF_PowerTower"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PowerTowerPlatform_256.T_Icon_PowerTowerPlatform_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PowerTowerPlatform_512.T_Icon_PowerTowerPlatform_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_PowerTower_Platform_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower_Platform.SM_FF_PowerTower_Platform"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_BrassLightningPylonMk3"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Build_PowerPoleMk3.Build_PowerPoleMk3_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Desc_PowerPoleMk3.Desc_PowerPoleMk3_C"),
		TEXT("SM_PowerPole_Mk3"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_BrassLightningPylon_Mk3.SM_FF_BrassLightningPylon_Mk3"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_256.T_Icon_BrassLightningPylon_Mk3_256"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_512.T_Icon_BrassLightningPylon_Mk3_512")));
	auto AddDraftingPavilionOverride = [&](const TCHAR* IdName, const TCHAR* BuildPath, const TCHAR* DescPath)
	{
		FFantisVisualOverride O = MakeTier3Override(
			IdName,
			BuildPath,
			DescPath,
			TEXT("SM_BluerpintDesigner_Computer"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingLectern.SM_FF_DraftingLectern"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_DraftingPavilion_256.T_Icon_DraftingPavilion_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_DraftingPavilion_512.T_Icon_DraftingPavilion_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseCorner_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCorner.SM_FF_DraftingPavilion_BaseCorner"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseBetween_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseBetween.SM_FF_DraftingPavilion_BaseBetween"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseCenter_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCenter.SM_FF_DraftingPavilion_BaseCenter"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_Foundation_Concrete_8x1"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCenter.SM_FF_DraftingPavilion_BaseCenter"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_TopCorner_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_TopCorner.SM_FF_DraftingPavilion_TopCorner"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_Beam_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_Beam.SM_FF_DraftingPavilion_Beam"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	};
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilion"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner.Build_BlueprintDesigner_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner.Desc_BlueprintDesigner_C"));
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilionMk2"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_MK2.Build_BlueprintDesigner_MK2_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner_MK2.Desc_BlueprintDesigner_MK2_C"));
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilionMk3"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_Mk3.Build_BlueprintDesigner_Mk3_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner_MK3.Desc_BlueprintDesigner_MK3_C"));
	Items.Add(MakeTier3Override(
		TEXT("Stage4_DraftingSupplyChest"),
		TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageBlueprint.Build_StorageBlueprint_C"),
		TEXT(""),
		TEXT("StoragePlayer_static"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
		TEXT(""),
		TEXT("")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkTrackBeltMk3"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk3/Build_ConveyorBeltMk3.Build_ConveyorBeltMk3_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk3/Desc_ConveyorBeltMk3.Desc_ConveyorBeltMk3_C"),
			TEXT("SM_ConveyorBelt_Mk3"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkTrackBelt_Mk3.SM_FF_ClockworkTrackBelt_Mk3"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_256.T_Icon_ClockworkTrackBelt_Mk3_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_512.T_Icon_ClockworkTrackBelt_Mk3_512"));
		O.bPatchConveyorBeltSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkLiftMk3"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk3/Build_ConveyorLiftMk3.Build_ConveyorLiftMk3_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk3/Desc_ConveyorLiftMk3.Desc_ConveyorLiftMk3_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bottom.SM_FF_ClockworkLift_Bottom"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkLift_Mk3_256.T_Icon_ClockworkLift_Mk3_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_ClockworkLift_Mk3_512.T_Icon_ClockworkLift_Mk3_512"));
		O.bPatchConveyorLiftMeshes = true;
		O.LiftBottomMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bottom.SM_FF_ClockworkLift_Bottom");
		O.LiftMidMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Mid.SM_FF_ClockworkLift_Mid");
		O.LiftHalfMidMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_HalfMid.SM_FF_ClockworkLift_HalfMid");
		O.LiftTopMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Top.SM_FF_ClockworkLift_Top");
		O.LiftBellowMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bellow.SM_FF_ClockworkLift_Bellow");
		O.LiftShelfMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Shelf.SM_FF_ClockworkLift_Shelf");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeMk1"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyper/Build_PipeHyper.Build_PipeHyper_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyper/Desc_PipeHyper.Desc_PipeHyper_C"),
			TEXT("SM_HyperTube_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Mk1.SM_FF_PneumaticTube_Mk1"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTube_256.T_Icon_PneumaticTube_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTube_512.T_Icon_PneumaticTube_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_PneumaticTubeIntake"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Build_PipeHyperStart.Build_PipeHyperStart_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Desc_PipeHyperStart.Desc_PipeHyperStart_C"),
		TEXT("SM_HyperTubeStart_01"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Intake.SM_FF_PneumaticTube_Intake"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeIntake_256.T_Icon_PneumaticTubeIntake_256"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeIntake_512.T_Icon_PneumaticTubeIntake_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeSupport"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperSupport/Build_PipeHyperSupport.Build_PipeHyperSupport_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperSupport/Desc_PipeHyperSupport.Desc_PipeHyperSupport_C"),
			TEXT("SM_HyperTubePole_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_01.SM_FF_PneumaticTubePole_01"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeSupport_256.T_Icon_PneumaticTubeSupport_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeSupport_512.T_Icon_PneumaticTubeSupport_512"));
		O.ReplacementPoleVariationMeshPaths = {
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_01.SM_FF_PneumaticTubePole_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_02.SM_FF_PneumaticTubePole_02"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_03.SM_FF_PneumaticTubePole_03"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_04.SM_FF_PneumaticTubePole_04"),
		};
		O.ReplacementPipeSupportHeadMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_SupportHead.SM_FF_PneumaticTube_SupportHead");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeStackable"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_HyperPoleStackable.Build_HyperPoleStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_HyperPoleStackable.Desc_HyperPoleStackable_C"),
			TEXT("SM_HyperTubePoleMulti_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_Stackable.SM_FF_PneumaticTubePole_Stackable"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeStackable_256.T_Icon_PneumaticTubeStackable_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeStackable_512.T_Icon_PneumaticTubeStackable_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_CopperPipeStackable"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipeSupportStackable.Build_PipeSupportStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_PipeSupportStackable.Desc_PipeSupportStackable_C"),
			TEXT("SM_PipePoleMulti_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_CopperPipePole_Stackable.SM_FF_CopperPipePole_Stackable"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_CopperPipeStackable_256.T_Icon_CopperPipeStackable_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_CopperPipeStackable_512.T_Icon_CopperPipeStackable_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_PneumaticTubeJunction"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperJunction/Build_HyperTubeJunction.Build_HyperTubeJunction_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperJunction/Desc_HyperTubeJunction.Desc_HyperTubeJunction_C"),
		TEXT("SM_HyperTubeJunction_01"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Junction.SM_FF_PneumaticTube_Junction"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeJunction_256.T_Icon_PneumaticTubeJunction_256"),
		TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeJunction_512.T_Icon_PneumaticTubeJunction_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeBranch"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Build_HypertubeTJunction.Build_HypertubeTJunction_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Desc_HypertubeTJunction.Desc_HypertubeTJunction_C"),
			TEXT("SM_HyperJunction_02"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Branch.SM_FF_PneumaticTube_Branch"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeBranch_256.T_Icon_PneumaticTubeBranch_256"),
			TEXT("/FantisFactory/Tier04/Icons/T_Icon_PneumaticTubeBranch_512.T_Icon_PneumaticTubeBranch_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_HyperTubeJunction_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Branch.SM_FF_PneumaticTube_Branch"));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage2_Ladder"),
			TEXT("/Game/FactoryGame/Buildable/Building/Ladder/Build_Ladder.Build_Ladder_C"),
			TEXT("/Game/FactoryGame/Buildable/Building/Ladder/Desc_Ladder.Desc_Ladder_C"),
			TEXT("SM_Ladder_2m_01"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Ladder.SM_FF_Ladder"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_Ladder_256.T_Icon_Ladder_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_Ladder_512.T_Icon_Ladder_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayStraight"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayStraight.Build_WalkwayStraight_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayStraight.Desc_WalkwayStraight_C"),
		TEXT("SM_Catwalk_Straight_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Straight.SM_FF_Walkway_Straight"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Straight_256.T_Icon_Walkway_Straight_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Straight_512.T_Icon_Walkway_Straight_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayTurn"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayTrun.Build_WalkwayTrun_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayTurn.Desc_WalkwayTurn_C"),
		TEXT("SM_Catwalk_Turn_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Turn.SM_FF_Walkway_Turn"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Turn_256.T_Icon_Walkway_Turn_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Turn_512.T_Icon_Walkway_Turn_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayT"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayT.Build_WalkwayT_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayT.Desc_WalkwayT_C"),
		TEXT("SM_Catwalk_T_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_T.SM_FF_Walkway_T"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_T_256.T_Icon_Walkway_T_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_T_512.T_Icon_Walkway_T_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayCross"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayCross.Build_WalkwayCross_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayCross.Desc_WalkwayCross_C"),
		TEXT("SM_Catwalk_Cross_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Cross.SM_FF_Walkway_Cross"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Cross_256.T_Icon_Walkway_Cross_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Cross_512.T_Icon_Walkway_Cross_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayRamp"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayRamp.Build_WalkwayRamp_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayRamp.Desc_WalkwayRamp_C"),
		TEXT("SM_Catwalk_Ramp_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Ramp.SM_FF_Walkway_Ramp"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Ramp_256.T_Icon_Walkway_Ramp_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_Walkway_Ramp_512.T_Icon_Walkway_Ramp_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_DressedStoneBattlement1m"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x1.Build_Wall_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x1.Desc_Wall_Concrete_8x1_C"),
		TEXT("SM_WallSetConcrete_8x1_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_DressedStoneBattlement_1m.SM_FF_DressedStoneBattlement_1m"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneBattlement_1m_256.T_Icon_DressedStoneBattlement_1m_256"),
		TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneBattlement_1m_512.T_Icon_DressedStoneBattlement_1m_512")));
	return Items;
	}();
	return Overrides;
}

#if !UE_SERVER
static IConsoleObject* GSpawnTitleScreenCmd = nullptr;

static void SpawnTitleScreenDiorama(const TArray<FString>& Args, UWorld* World)
{
	if (!World)
	{
		return;
	}
	AFGBuildableSubsystem* Subsystem = AFGBuildableSubsystem::Get(World);
	if (!Subsystem)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("ff.SpawnTitleScreen: AFGBuildableSubsystem unavailable (load into a playable save first)."));
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Yellow, TEXT("Load into a playable save first, then run ff.SpawnTitleScreen"));
		}
		return;
	}

	const bool bUseWorldCoords = Args.ContainsByPredicate([](const FString& Arg)
	{
		return Arg.Equals(TEXT("world"), ESearchCase::IgnoreCase);
	});

	APlayerController* PC = World->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const FVector Origin = bUseWorldCoords
		? FVector(446.4059, -174416.67, 395.50705)
		: (Pawn ? Pawn->GetActorLocation() : FVector(0.0, 0.0, 2000.0));

	TArray<TSubclassOf<AFGBuildable>> LoadedClasses;
	LoadedClasses.SetNum(UE_ARRAY_COUNT(GTitleDioramaClasses));
	for (int32 i = 0; i < UE_ARRAY_COUNT(GTitleDioramaClasses); ++i)
	{
		LoadedClasses[i] = LoadClass<AFGBuildable>(nullptr, GTitleDioramaClasses[i]);
		if (!LoadedClasses[i])
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("ff.SpawnTitleScreen: Failed to load class %s"), GTitleDioramaClasses[i]);
		}
	}

	int32 Spawned = 0;
	for (const FTitleDioramaItem& Item : GTitleDioramaItems)
	{
		if (Item.ClassIdx >= LoadedClasses.Num() || !LoadedClasses[Item.ClassIdx])
		{
			continue;
		}
		const FTransform Xform(
			FRotator(Item.Pitch, Item.Yaw, Item.Roll).Quaternion(),
			Origin + FVector(Item.X, Item.Y, Item.Z));
		if (AFGBuildable* Buildable = Subsystem->BeginSpawnBuildable(LoadedClasses[Item.ClassIdx], Xform))
		{
			Buildable->FinishSpawning(Xform);
			++Spawned;
		}
	}

	if (!bUseWorldCoords && PC)
	{
		PC->SetControlRotation(FRotator(18.16f, 66.62f, 0.0f));
	}

	const FString Msg = FString::Printf(
		TEXT("ff.SpawnTitleScreen: Spawned %d buildables at (%.0f, %.0f, %.0f). Press P for Photo Mode or Esc -> Save."),
		Spawned, Origin.X, Origin.Y, Origin.Z);
	UE_LOG(LogFantisFactory, Log, TEXT("%s"), *Msg);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(-1, 8.0f, FColor::Green, Msg);
	}
}
#endif

void FFantisVisualPatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || GbHooksInstalled)
	{
		return;
	}

	GBuildableBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBuildable,
		BeginPlay,
		[](auto& /*Scope*/, AFGBuildable* Self)
		{
			OnBuildableBeginPlay(Self);
		});
	GStartProductionEffectsHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStartProductionLoopEffects,
		[](AFGBuildableFactory* Self, bool bDidStartProducing)
		{
			OnFactoryProductionEffectsStarted(Self, bDidStartProducing);
		});
	GBuildGunBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		BeginPlay,
		[](AFGBuildGun* Self)
		{
			if (IsValid(Self))
			{
				PatchBuildGunVisuals(Self, Self->IsEquipped());
			}
		});
	GBuildGunEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		Equip,
		[](AFGBuildGun* Self, AFGCharacterPlayer* /*Character*/)
		{
			PatchBuildGunVisuals(Self, true);
		});
	GBuildGunUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		UnEquip,
		[](AFGBuildGun* Self)
		{
			PatchBuildGunVisuals(Self, false);
		});
	GBuildGunGotoDismantleHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		GotoDismantleState,
		[](AFGBuildGun* Self)
		{
			PatchBuildGunVisuals(Self, true);
		});
	GBuildGunGotoBuildHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		GotoBuildState,
		[](AFGBuildGun* Self, TSubclassOf<UFGRecipe> /*Recipe*/)
		{
			PatchBuildGunVisuals(Self, true);
		});
	GBuildGunGotoPaintHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		GotoPaintState,
		[](AFGBuildGun* Self, TSubclassOf<UFGCustomizationRecipe> /*CustomizationRecipe*/, bool /*bClearCache*/)
		{
			PatchBuildGunVisuals(Self, true);
		});
	GBuildGunGotoMenuHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		GotoMenuState,
		[](AFGBuildGun* Self)
		{
			PatchBuildGunVisuals(Self, true);
		});
	GEquipmentBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGEquipment,
		BeginPlay,
		[](AFGEquipment* Self)
		{
			if (AFGEquipmentStunSpear* StunSpear = Cast<AFGEquipmentStunSpear>(Self))
			{
				PatchWardingRodVisuals(StunSpear, StunSpear->IsEquipped());
			}
			else if (AFGPortableMinerDispenser* MinerDispenser = Cast<AFGPortableMinerDispenser>(Self))
			{
				PatchHandheldPortableMiner(MinerDispenser, MinerDispenser->IsEquipped());
			}
		});
	GStunSpearEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGEquipmentStunSpear,
		Equip,
		[](AFGEquipmentStunSpear* Self, AFGCharacterPlayer* /*Character*/)
		{
			PatchWardingRodVisuals(Self, true);
		});
	GStunSpearUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGEquipmentStunSpear,
		UnEquip,
		[](AFGEquipmentStunSpear* Self)
		{
			PatchWardingRodVisuals(Self, false);
		});
	GEquipmentSetVisHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGEquipment,
		SetEquipmentVisibility_Implementation,
		[](AFGEquipment* Self, bool bNewEquipmentVisible)
		{
			if (AFGBuildGun* BuildGun = Cast<AFGBuildGun>(Self))
			{
				PatchBuildGunVisuals(BuildGun, bNewEquipmentVisible && BuildGun->IsEquipped());
			}
			else if (AFGEquipmentStunSpear* StunSpear = Cast<AFGEquipmentStunSpear>(Self))
			{
				PatchWardingRodVisuals(StunSpear, bNewEquipmentVisible && StunSpear->IsEquipped());
			}
			else if (AFGPortableMinerDispenser* MinerDispenser = Cast<AFGPortableMinerDispenser>(Self))
			{
				PatchHandheldPortableMiner(MinerDispenser, bNewEquipmentVisible && MinerDispenser->IsEquipped());
			}
		});
	GEquipmentPostCamModeHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGEquipment,
		OnPostCameraModeChanged_Implementation,
		[](AFGEquipment* Self, ECameraMode /*NewCameraMode*/)
		{
			if (AFGBuildGun* BuildGun = Cast<AFGBuildGun>(Self))
			{
				PatchBuildGunVisuals(BuildGun, BuildGun->IsEquipped());
			}
			else if (AFGEquipmentStunSpear* StunSpear = Cast<AFGEquipmentStunSpear>(Self))
			{
				PatchWardingRodVisuals(StunSpear, StunSpear->IsEquipped());
			}
			else if (AFGPortableMinerDispenser* MinerDispenser = Cast<AFGPortableMinerDispenser>(Self))
			{
				PatchHandheldPortableMiner(MinerDispenser, MinerDispenser->IsEquipped());
			}
		});
	GPortableMinerBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGPortableMiner,
		BeginPlay,
		[](AFGPortableMiner* Self)
		{
			OnPortableMinerBeginPlay(Self);
		});
	GGamePhaseBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGGamePhaseManager,
		BeginPlay,
		[](AFGGamePhaseManager* Self)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GGamePhaseUpdateHandle = SUBSCRIBE_METHOD_AFTER(
		AFGGamePhaseManager::UpdateCurrentGamePhase,
		[](const bool& /*bUpdated*/, AFGGamePhaseManager* Self, UFGGamePhase* /*inPhase*/, bool /*bSuppressNarrativeMessages*/)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GGamePhaseOnRepHandle = SUBSCRIBE_METHOD_AFTER(
		AFGGamePhaseManager::OnRep_CurrentGamePhase,
		[](AFGGamePhaseManager* Self)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GWheeledVehicleBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGWheeledVehicle,
		BeginPlay,
		[](AFGWheeledVehicle* Self)
		{
			OnWheeledVehicleBeginPlay(Self);
		});
	GWheeledVehicleProxyBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGWheeledVehicleProxyActor,
		BeginPlay,
		[](AFGWheeledVehicleProxyActor* Self)
		{
			OnWheeledVehicleProxyBeginPlay(Self);
		});
	GWheeledVehicleHologramBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGWheeledVehicleHologram,
		BeginPlay,
		[](AFGWheeledVehicleHologram* Self)
		{
			OnWheeledVehicleHologramBeginPlay(Self);
		});
	GStartingPodBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGStartingPod,
		BeginPlay,
		[](AFGStartingPod* Self)
		{
			OnStartingPodBeginPlay(Self);
		});
	GVisualStartingPodSetupAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGStartingPod,
		Local_SetupIntroSequence_Implementation,
		[](AFGStartingPod* Self)
		{
			OnStartingPodIntroEvent(Self);
		});
	GStartingPodEndAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGStartingPod,
		Local_EndIntroSequence_Implementation,
		[](AFGStartingPod* Self)
		{
			OnStartingPodIntroEvent(Self);
		});
	GDropPodBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGDropPod,
		BeginPlay,
		[](AFGDropPod* Self)
		{
			OnDropPodBeginPlay(Self);
		});
	GCrashSiteDebrisActorBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGCrashSiteDebrisActor,
		BeginPlay,
		[](AFGCrashSiteDebrisActor* Self)
		{
			OnCrashSiteDebrisActorBeginPlay(Self);
		});
	GCrashSiteDebrisBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGCrashSiteBaseActor,
		BeginPlay,
		[](AFGCrashSiteBaseActor* Self)
		{
			if (AFGCrashSiteDebris* Debris = Cast<AFGCrashSiteDebris>(Self))
			{
				OnCrashSiteDebrisBeginPlay(Debris);
			}
		});
	GMantaBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGManta,
		BeginPlay,
		[](AFGManta* Self)
		{
			OnMantaBeginPlay(Self);
		});
	GAnimTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		TEXT("FF_VisualAnim"),
		0.0f,
		[](float DeltaTime) -> bool
		{
			return TickVisualAnimations(DeltaTime);
		});
	GSpawnTitleScreenCmd = IConsoleManager::Get().RegisterConsoleCommand(
		TEXT("ff.SpawnTitleScreen"),
		TEXT("Spawn the 1.2 main title screen factory diorama with FantisFactory assets at your location (or pass 'world' for original Map_Menu_1_02 coordinates)."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SpawnTitleScreenDiorama),
		ECVF_Default);
	GbHooksInstalled = true;
	UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher: Runtime buildable, equipment, vehicle, DropPod/CrashSite, Spire phase & animation hooks installed."));
#endif
}

void FFantisVisualPatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GbHooksInstalled)
	{
		if (GBuildableBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, BeginPlay, GBuildableBeginPlayHandle);
			GBuildableBeginPlayHandle.Reset();
		}
		if (GStartProductionEffectsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartProductionLoopEffects, GStartProductionEffectsHandle);
			GStartProductionEffectsHandle.Reset();
		}
		if (GBuildGunBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, BeginPlay, GBuildGunBeginPlayHandle);
			GBuildGunBeginPlayHandle.Reset();
		}
		if (GBuildGunEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, Equip, GBuildGunEquipHandle);
			GBuildGunEquipHandle.Reset();
		}
		if (GBuildGunUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, UnEquip, GBuildGunUnEquipHandle);
			GBuildGunUnEquipHandle.Reset();
		}
		if (GBuildGunGotoDismantleHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoDismantleState, GBuildGunGotoDismantleHandle);
			GBuildGunGotoDismantleHandle.Reset();
		}
		if (GBuildGunGotoBuildHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoBuildState, GBuildGunGotoBuildHandle);
			GBuildGunGotoBuildHandle.Reset();
		}
		if (GBuildGunGotoPaintHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoPaintState, GBuildGunGotoPaintHandle);
			GBuildGunGotoPaintHandle.Reset();
		}
		if (GBuildGunGotoMenuHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoMenuState, GBuildGunGotoMenuHandle);
			GBuildGunGotoMenuHandle.Reset();
		}
		if (GEquipmentBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, BeginPlay, GEquipmentBeginPlayHandle);
			GEquipmentBeginPlayHandle.Reset();
		}
		if (GStunSpearEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentStunSpear, Equip, GStunSpearEquipHandle);
			GStunSpearEquipHandle.Reset();
		}
		if (GStunSpearUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentStunSpear, UnEquip, GStunSpearUnEquipHandle);
			GStunSpearUnEquipHandle.Reset();
		}
		if (GEquipmentSetVisHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, SetEquipmentVisibility_Implementation, GEquipmentSetVisHandle);
			GEquipmentSetVisHandle.Reset();
		}
		if (GEquipmentPostCamModeHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, OnPostCameraModeChanged_Implementation, GEquipmentPostCamModeHandle);
			GEquipmentPostCamModeHandle.Reset();
		}
		if (GPortableMinerBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGPortableMiner, BeginPlay, GPortableMinerBeginPlayHandle);
			GPortableMinerBeginPlayHandle.Reset();
		}
		if (GGamePhaseBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGGamePhaseManager, BeginPlay, GGamePhaseBeginPlayHandle);
			GGamePhaseBeginPlayHandle.Reset();
		}
		if (GGamePhaseUpdateHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::UpdateCurrentGamePhase, GGamePhaseUpdateHandle);
			GGamePhaseUpdateHandle.Reset();
		}
		if (GGamePhaseOnRepHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::OnRep_CurrentGamePhase, GGamePhaseOnRepHandle);
			GGamePhaseOnRepHandle.Reset();
		}
		if (GWheeledVehicleBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicle, BeginPlay, GWheeledVehicleBeginPlayHandle);
			GWheeledVehicleBeginPlayHandle.Reset();
		}
		if (GWheeledVehicleProxyBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicleProxyActor, BeginPlay, GWheeledVehicleProxyBeginPlayHandle);
			GWheeledVehicleProxyBeginPlayHandle.Reset();
		}
		if (GWheeledVehicleHologramBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicleHologram, BeginPlay, GWheeledVehicleHologramBeginPlayHandle);
			GWheeledVehicleHologramBeginPlayHandle.Reset();
		}
		if (GStartingPodBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, BeginPlay, GStartingPodBeginPlayHandle);
			GStartingPodBeginPlayHandle.Reset();
		}
		if (GVisualStartingPodSetupAfterHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_SetupIntroSequence_Implementation, GVisualStartingPodSetupAfterHandle);
			GVisualStartingPodSetupAfterHandle.Reset();
		}
		if (GStartingPodEndAfterHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_EndIntroSequence_Implementation, GStartingPodEndAfterHandle);
			GStartingPodEndAfterHandle.Reset();
		}
		if (GDropPodBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGDropPod, BeginPlay, GDropPodBeginPlayHandle);
			GDropPodBeginPlayHandle.Reset();
		}
		if (GCrashSiteDebrisActorBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGCrashSiteDebrisActor, BeginPlay, GCrashSiteDebrisActorBeginPlayHandle);
			GCrashSiteDebrisActorBeginPlayHandle.Reset();
		}
		if (GCrashSiteDebrisBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGCrashSiteBaseActor, BeginPlay, GCrashSiteDebrisBeginPlayHandle);
			GCrashSiteDebrisBeginPlayHandle.Reset();
		}
		if (GMantaBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGManta, BeginPlay, GMantaBeginPlayHandle);
			GMantaBeginPlayHandle.Reset();
		}
	}
	if (GAnimTickerHandle.IsValid())
	{
		FTSTicker::RemoveTicker(GAnimTickerHandle);
		GAnimTickerHandle.Reset();
	}
	if (GSpawnTitleScreenCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GSpawnTitleScreenCmd);
		GSpawnTitleScreenCmd = nullptr;
	}
	GAnimatedAttachments.Reset();
	GbHooksInstalled = false;
	GbAppliedFoundationMaterial = false;
	GbAppliedWallMaterial = false;
	GbAppliedDressedStoneFoundationMaterial = false;
	GbAppliedDressedStoneWallMaterial = false;
	GbAppliedFactoryLegsSettings = false;
	GbAppliedEquipmentCaches = false;
	GbAppliedSpirePhaseCaches = false;
	GbAppliedVehicleCaches = false;
	GbAppliedDropPodCaches = false;
	GbAppliedMantaDragon = false;
	GbAppliedShopTierSkins = false;
	GCachedArchitectsStaffMesh.Reset();
	GCachedWardingRodMesh.Reset();
	GCachedHandDredgeRigMesh.Reset();
	GCachedHandDredgeRigItemMesh.Reset();
	GCachedDragonMesh.Reset();
	GCachedDragonGlideAnim.Reset();
	GCachedDragonHatchMesh.Reset();
	GCachedDragonHatchSkelMesh.Reset();
	GCachedDragonHatchAnim.Reset();
	GCachedSpirePhase1Mesh.Reset();
	GCachedSpirePhase2Mesh.Reset();
	GCachedSpirePhase3Mesh.Reset();
	GCachedSpireP2AstrolabeMesh.Reset();
	GCachedSpireP3ButtressesMesh.Reset();
	GCachedSpireP3AstrolabeOuterMesh.Reset();
	GCachedSpireP3AstrolabeInnerMesh.Reset();
	GCachedSpireP3BeaconsMesh.Reset();
	GCachedGrandAssemblerCamsMesh.Reset();
	GCachedDeepCoreDrillBitMesh.Reset();
	GCachedAetherCapacitorRotorMesh.Reset();
	GCachedSteamCoachBodyMesh.Reset();
	GCachedSteamCoachWheelMesh.Reset();
	GCachedSteamCoachProxyMesh.Reset();
	GCachedArrivalVesselBodyMesh.Reset();
	GCachedArrivalVesselDoorMesh.Reset();
	GCachedArrivalVesselScreenMesh.Reset();
	GCachedArrivalVesselSeatMesh.Reset();
	GCachedStartingPodCrateMesh.Reset();
	GCachedCrashSiteVesselMesh.Reset();
	for (TWeakObjectPtr<UStaticMesh>& DebrisCache : GCachedWreckDebrisMeshes)
	{
		DebrisCache.Reset();
	}
	GAppliedOverrideIds.Reset();
	GRuntimeOverridesByClass.Reset();
#endif
}

#if !UE_SERVER
namespace
{
// Dragon replacement for the vanilla wildlife Manta (BP_Manta): one skeletal adult + 8 small static "baby" components.
// BP_Manta is client-local (RemoteRole=ROLE_None) so this is a pure client-side template swap.
// Tuning knobs (mesh space of SK_FF_Dragon: nose = +Y, wing axis = X, up = Z; applied before the adult scale).
constexpr float kDragonAdultScale = 1.6f;      // ~19 m wingspan mesh -> ~30 m in the sky
constexpr float kDragonYawFixDeg = -90.0f;     // mesh nose is +Y; Manta forward is +X
constexpr float kHatchlingBaseScale = 0.20f;   // hatchling mesh is the full dragon pose; shrink it

struct FHatchSlot { FVector Loc; float Scale; float YawDeg; float RollDeg; };
// Loose V-formation trailing the adult (cm, adult mesh space).
const FHatchSlot GHatchSlots[8] = {
	{ FVector(-1500.f, -1700.f,  120.f), 1.00f,   8.f,   6.f },
	{ FVector( 1500.f, -1900.f, -140.f), 0.95f,  -6.f,  -8.f },
	{ FVector(-2400.f, -3000.f,  260.f), 0.85f,  14.f,   4.f },
	{ FVector( 2300.f, -3400.f,  -60.f), 0.90f, -12.f,  -5.f },
	{ FVector(-3300.f, -4600.f, -220.f), 0.80f,   5.f,  10.f },
	{ FVector( 3200.f, -4900.f,  180.f), 0.75f,  -9.f,  -9.f },
	{ FVector(-1000.f, -6200.f,  300.f), 0.70f,  10.f,   3.f },
	{ FVector( 1100.f, -6600.f, -280.f), 0.65f, -14.f,  -3.f },
};

bool EnsureDragonAssetsLoaded(
	USkeletalMesh*& OutDragonMesh,
	UAnimSequence*& OutGlideAnim,
	UStaticMesh*& OutHatchMesh,
	USkeletalMesh*& OutHatchSkelMesh,
	UAnimSequence*& OutHatchAnim)
{
	if (!GCachedDragonMesh.IsValid())
	{
		if (USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_Dragon.SK_FF_Dragon")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FSkeletalMaterial& Slot : Loaded->GetMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonMesh = Loaded;
		}
	}
	if (!GCachedDragonGlideAnim.IsValid())
	{
		if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_Dragon_Anim.SK_FF_Dragon_Anim")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDragonGlideAnim = Loaded;
		}
	}
	if (!GCachedDragonHatchMesh.IsValid())
	{
		if (UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SM_FF_DragonHatchling.SM_FF_DragonHatchling")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FStaticMaterial& Slot : Loaded->GetStaticMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonHatchMesh = Loaded;
		}
	}
	if (!GCachedDragonHatchSkelMesh.IsValid())
	{
		if (USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_DragonHatchling.SK_FF_DragonHatchling")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FSkeletalMaterial& Slot : Loaded->GetMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonHatchSkelMesh = Loaded;
		}
	}
	if (!GCachedDragonHatchAnim.IsValid())
	{
		if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_DragonHatchling_Anim.SK_FF_DragonHatchling_Anim")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDragonHatchAnim = Loaded;
		}
	}
	OutDragonMesh = GCachedDragonMesh.Get();
	OutGlideAnim = GCachedDragonGlideAnim.Get();
	OutHatchMesh = GCachedDragonHatchMesh.Get();
	OutHatchSkelMesh = GCachedDragonHatchSkelMesh.Get();
	OutHatchAnim = GCachedDragonHatchAnim.Get();
	return IsValid(OutDragonMesh) && IsValid(OutGlideAnim) && IsValid(OutHatchMesh);
}

void ConfigureDragonSkeletalComponent(USkeletalMeshComponent* Skel, USkeletalMesh* DragonMesh, UAnimSequence* GlideAnim, const bool bLiveInstance)
{
	if (!IsValid(Skel) || !IsValid(DragonMesh) || !IsValid(GlideAnim))
	{
		return;
	}
	Skel->SetSkeletalMesh(DragonMesh, true);
	Skel->EmptyOverrideMaterials();
	if (bLiveInstance)
	{
		Skel->SetAnimInstanceClass(nullptr);
		Skel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Skel->PlayAnimation(GlideAnim, true);
	}
	else
	{
		Skel->AnimClass = nullptr; // BP_MantaAnim is bound to the Manta skeleton
		Skel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Skel->AnimationData.AnimToPlay = GlideAnim;
		Skel->AnimationData.bSavedLooping = true;
		Skel->AnimationData.bSavedPlaying = true;
	}
	Skel->SetRelativeRotation(FRotator(0.f, kDragonYawFixDeg, 0.f));
	Skel->SetRelativeScale3D(FVector(kDragonAdultScale));
}

void ConfigureDragonHatchlingComponent(UStaticMeshComponent* Baby, UStaticMesh* HatchMesh, const FString& CompName)
{
	if (!IsValid(Baby) || !IsValid(HatchMesh))
	{
		return;
	}
	const FString Digits = CompName.RightChop(FString(TEXT("StaticMesh")).Len());
	const int32 SlotIdx = FMath::Clamp(Digits.IsEmpty() ? 0 : FCString::Atoi(*Digits), 0, 7);
	const FHatchSlot& Slot = GHatchSlots[SlotIdx];
	Baby->SetStaticMesh(HatchMesh);
	Baby->EmptyOverrideMaterials();
	Baby->SetRelativeLocation(Slot.Loc);
	Baby->SetRelativeRotation(FRotator(0.f, Slot.YawDeg, Slot.RollDeg));
	Baby->SetRelativeScale3D(FVector(kHatchlingBaseScale * Slot.Scale));
}

void OnMantaBeginPlayInternal(AFGManta* Manta)
{
	if (!IsValid(Manta) || IsRunningDedicatedServer())
	{
		return;
	}
	USkeletalMesh* DragonMesh = nullptr;
	UAnimSequence* GlideAnim = nullptr;
	UStaticMesh* HatchMesh = nullptr;
	USkeletalMesh* HatchSkelMesh = nullptr;
	UAnimSequence* HatchAnim = nullptr;
	if (!EnsureDragonAssetsLoaded(DragonMesh, GlideAnim, HatchMesh, HatchSkelMesh, HatchAnim))
	{
		return;
	}

	const FName HatchTag(TEXT("FF_DragonHatchlingSkel"));
	int32 SkeletalPatched = 0;
	int32 BabiesPatched = 0;
	USkeletalMeshComponent* AdultSkel = nullptr;
	TArray<USkeletalMeshComponent*> SkelComponents;
	Manta->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* Skel : SkelComponents)
	{
		if (IsValid(Skel) && !Skel->ComponentTags.Contains(HatchTag))
		{
			ConfigureDragonSkeletalComponent(Skel, DragonMesh, GlideAnim, true);
			AdultSkel = Skel;
			++SkeletalPatched;
		}
	}

	const bool bUseSkeletalHatchlings = IsValid(HatchSkelMesh) && IsValid(HatchAnim);
	TArray<UStaticMeshComponent*> StaticComponents;
	Manta->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* Baby : StaticComponents)
	{
		if (!IsValid(Baby))
		{
			continue;
		}
		if (bUseSkeletalHatchlings)
		{
			const FString CompName = Baby->GetName();
			const FString Digits = CompName.RightChop(FString(TEXT("StaticMesh")).Len());
			const int32 SlotIdx = FMath::Clamp(Digits.IsEmpty() ? 0 : FCString::Atoi(*Digits), 0, 7);
			const FHatchSlot& Slot = GHatchSlots[SlotIdx];

			HideMeshRenderPassOnly(Baby);
			Baby->SetCollisionEnabled(ECollisionEnabled::NoCollision);

			const FName HatchCompName(*FString::Printf(TEXT("FF_DragonHatchling_%d"), SlotIdx));
			USkeletalMeshComponent* HatchSkel = nullptr;
			for (USkeletalMeshComponent* Existing : SkelComponents)
			{
				if (IsValid(Existing) && Existing->GetFName() == HatchCompName)
				{
					HatchSkel = Existing;
					break;
				}
			}
			if (!IsValid(HatchSkel))
			{
				HatchSkel = NewObject<USkeletalMeshComponent>(Manta, HatchCompName);
				if (IsValid(HatchSkel))
				{
					HatchSkel->ComponentTags.AddUnique(HatchTag);
					USceneComponent* AttachTarget = IsValid(AdultSkel) ? static_cast<USceneComponent*>(AdultSkel) : Manta->GetRootComponent();
					if (IsValid(AttachTarget))
					{
						HatchSkel->AttachToComponent(AttachTarget, FAttachmentTransformRules::KeepRelativeTransform, NAME_None);
					}
					HatchSkel->RegisterComponent();
				}
			}
			if (IsValid(HatchSkel))
			{
				HatchSkel->SetSkeletalMesh(HatchSkelMesh, true);
				HatchSkel->EmptyOverrideMaterials();
				HatchSkel->SetAnimInstanceClass(nullptr);
				HatchSkel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				HatchSkel->PlayAnimation(HatchAnim, true);
				HatchSkel->SetPosition(FMath::Fmod(SlotIdx * 0.67f, 4.5f), false);
				HatchSkel->SetPlayRate(0.88f + (SlotIdx % 4) * 0.08f);
				HatchSkel->SetRelativeLocation(Slot.Loc);
				HatchSkel->SetRelativeRotation(FRotator(0.f, Slot.YawDeg, Slot.RollDeg));
				HatchSkel->SetRelativeScale3D(FVector(kHatchlingBaseScale * Slot.Scale));
				HatchSkel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				HatchSkel->SetGenerateOverlapEvents(false);
				++BabiesPatched;
			}
		}
		else
		{
			if (Baby->GetAttachSocketName() != NAME_None && Baby->GetAttachParent())
			{
				Baby->AttachToComponent(Baby->GetAttachParent(), FAttachmentTransformRules::KeepRelativeTransform, NAME_None);
			}
			ConfigureDragonHatchlingComponent(Baby, HatchMesh, Baby->GetName());
			++BabiesPatched;
		}
	}
	UE_LOG(LogFantisFactory, Log, TEXT("MantaDragon: OnMantaBeginPlay patched '%s' (adult skeletal=%d, hatchlings=%d, skelHatch=%d)."),
		*Manta->GetName(), SkeletalPatched, BabiesPatched, bUseSkeletalHatchlings ? 1 : 0);
}

bool ApplyMantaDragonOverride()
{
	USkeletalMesh* DragonMesh = nullptr;
	UAnimSequence* GlideAnim = nullptr;
	UStaticMesh* HatchMesh = nullptr;
	USkeletalMesh* HatchSkelMesh = nullptr;
	UAnimSequence* HatchAnim = nullptr;
	UClass* MantaClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Character/Creature/Wildlife/Manta/BP_Manta.BP_Manta_C"));
	UBlueprintGeneratedClass* MantaBPGC = Cast<UBlueprintGeneratedClass>(MantaClass);
	if (!EnsureDragonAssetsLoaded(DragonMesh, GlideAnim, HatchMesh, HatchSkelMesh, HatchAnim) || !IsValid(MantaBPGC) || !MantaBPGC->SimpleConstructionScript)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("MantaDragon: assets/class not ready (mesh=%d anim=%d hatch=%d manta=%d); will retry."),
			IsValid(DragonMesh), IsValid(GlideAnim), IsValid(HatchMesh), IsValid(MantaBPGC));
		return false;
	}

	int32 SkeletalPatched = 0;
	int32 BabiesPatched = 0;
	for (USCS_Node* Node : MantaBPGC->SimpleConstructionScript->GetAllNodes())
	{
		if (!IsValid(Node))
		{
			continue;
		}
		UActorComponent* Template = Node->GetActualComponentTemplate(MantaBPGC);
		if (!Template)
		{
			Template = Node->ComponentTemplate;
		}
		if (USkeletalMeshComponent* Skel = Cast<USkeletalMeshComponent>(Template))
		{
			ConfigureDragonSkeletalComponent(Skel, DragonMesh, GlideAnim, false);
			Node->CookedComponentInstancingData.bHasValidCookedData = false;
			++SkeletalPatched;
		}
		else if (UStaticMeshComponent* Baby = Cast<UStaticMeshComponent>(Template))
		{
			ConfigureDragonHatchlingComponent(Baby, HatchMesh, Node->GetVariableName().ToString());
			// Manta babies hang on spine_01/spine_02; the dragon skeleton has no such bones -> attach to the component origin.
			Node->AttachToName = NAME_None;
			Node->CookedComponentInstancingData.bHasValidCookedData = false;
			++BabiesPatched;
		}
	}
	for (auto& Pair : MantaBPGC->CookedComponentInstancingData)
	{
		Pair.Value.bHasValidCookedData = false;
	}
	UE_LOG(LogFantisFactory, Log, TEXT("MantaDragon: patched BP_Manta templates (adult skeletal=%d, hatchlings=%d)."), SkeletalPatched, BabiesPatched);
	return SkeletalPatched > 0;
}
} // namespace

void FFantisVisualPatcher::OnMantaBeginPlay(AFGManta* Manta)
{
	OnMantaBeginPlayInternal(Manta);
}

namespace
{
// ---- AWESOME Shop tier skins (Lane A: material-only re-skin) -------------------------------------------------
// Rule table is generated by tools/generate_shop_skin_rules.py from docs/tier_buildables_registry.json.
// Unlike ApplyMaterialSetOverride (which edits shared mesh slot 0), these rules are *per buildable class*, so a mesh shared with a
// differently-tiered item is not affected. Applied after the Timber / Dressed Stone sets so they win for the listed classes.
struct FShopSkinRule
{
	const TCHAR* ClassPath;
	const TCHAR* MaterialPath;
	const TCHAR* Label;
};

const FShopSkinRule GShopSkinRules[] = {
#include "FantisShopSkinRulesGenerated.inl"
};

// Slots whose current material looks like glass/light/screen/decal keep their look (windows, lamps).
bool ShouldKeepShopSlotMaterial(const UMaterialInterface* Existing)
{
	if (!Existing)
	{
		return false;
	}
	const FString Name = Existing->GetName();
	for (const TCHAR* Needle : { TEXT("glass"), TEXT("emissive"), TEXT("lamp"), TEXT("light"), TEXT("screen"), TEXT("hologram"), TEXT("transparent"), TEXT("decal") })
	{
		if (Name.Contains(Needle, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool ApplyShopTierSkins()
{
	const double StartTime = FPlatformTime::Seconds();
	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	TMap<FString, UMaterialInterface*> MaterialCache;

	int32 ClassesTouched = 0;
	int32 ClassesMissing = 0;
	int32 LightweightEntries = 0;
	int32 TemplateComponents = 0;

	for (const FShopSkinRule& Rule : GShopSkinRules)
	{
		UMaterialInterface*& Mat = MaterialCache.FindOrAdd(Rule.MaterialPath);
		if (!Mat)
		{
			Mat = LoadObject<UMaterialInterface>(nullptr, Rule.MaterialPath);
			if (!IsValid(Mat))
			{
				UE_LOG(LogFantisFactory, Warning, TEXT("ShopTierSkins: failed to load material '%s'."), Rule.MaterialPath);
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(Mat);
		}

		UClass* BuildClass = LoadClass<UObject>(nullptr, Rule.ClassPath);
		AFGBuildable* CDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(CDO))
		{
			++ClassesMissing;
			UE_LOG(LogFantisFactory, Verbose, TEXT("ShopTierSkins: class not found for '%s' (%s)."), Rule.Label, Rule.ClassPath);
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(CDO);
		bool bTouched = false;

		// 1. Lightweight (instanced) buildables: per-entry material overrides on this class's data object only.
		UAbstractInstanceDataObject* DataObj = CDO->GetLightweightInstanceData();
		if (IsValid(DataObj) && InstancesProp)
		{
			if (TArray<FInstanceData>* Instances = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
			{
				for (FInstanceData& Entry : *Instances)
				{
					if (!Entry.StaticMesh)
					{
						continue;
					}
					FFantisFactoryModule::KeepAssetAlive(Entry.StaticMesh);
					TArray<FStaticMaterial>& MeshMats = Entry.StaticMesh->GetStaticMaterials();
					TArray<TObjectPtr<UMaterialInterface>> NewMats;
					for (int32 SlotIdx = 0; SlotIdx < MeshMats.Num(); ++SlotIdx)
					{
						UMaterialInterface* Base = (Entry.OverridenMaterials.IsValidIndex(SlotIdx) && Entry.OverridenMaterials[SlotIdx])
							? Entry.OverridenMaterials[SlotIdx].Get()
							: MeshMats[SlotIdx].MaterialInterface.Get();
						UMaterialInterface* Chosen = ShouldKeepShopSlotMaterial(Base) ? Base : Mat;
						NewMats.Add(Chosen);
						if (!ShouldKeepShopSlotMaterial(MeshMats[SlotIdx].MaterialInterface))
						{
							MeshMats[SlotIdx].MaterialInterface = Chosen;
						}
					}
					Entry.OverridenMaterials = MoveTemp(NewMats);
					++LightweightEntries;
					bTouched = true;
				}
			}
		}

		// 2. Static mesh component templates owned by this class (CDO subobjects, own SCS nodes, ICH overrides).
		auto PatchTemplate = [&](UObject* CompObj) -> bool
		{
			UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj);
			if (!SMC || !SMC->GetStaticMesh())
			{
				return false;
			}
			bool bChanged = false;
			const int32 NumSlots = SMC->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
			{
				if (!ShouldKeepShopSlotMaterial(SMC->GetMaterial(SlotIdx)))
				{
					SMC->SetMaterial(SlotIdx, Mat);
					bChanged = true;
				}
			}
			return bChanged;
		};
		TArray<UObject*> Subobjects;
		GetObjectsWithOuter(CDO, Subobjects, true);
		for (UObject* Sub : Subobjects)
		{
			if (PatchTemplate(Sub))
			{
				++TemplateComponents;
				bTouched = true;
			}
		}
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (IsValid(Node) && PatchTemplate(Node->ComponentTemplate))
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++TemplateComponents;
						bTouched = true;
					}
				}
			}
			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (PatchTemplate(It->ComponentTemplate))
					{
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						++TemplateComponents;
						bTouched = true;
					}
				}
			}
			if (bTouched)
			{
				for (auto& Pair : BPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}
		if (bTouched)
		{
			++ClassesTouched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("ShopTierSkins: rules=%d, classes patched=%d, class not found=%d, lightweight entries=%d, template components=%d (%.2fs)."),
		UE_ARRAY_COUNT(GShopSkinRules), ClassesTouched, ClassesMissing, LightweightEntries, TemplateComponents, FPlatformTime::Seconds() - StartTime);
	return ClassesTouched > 0;
}
} // namespace
#endif // !UE_SERVER

void FFantisVisualPatcher::ApplyAllVisualOverrides()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	if (!GbAppliedFactoryLegsSettings && ApplyFactoryLegsSettingsOverride())
	{
		GbAppliedFactoryLegsSettings = true;
	}
	if (!GbAppliedFoundationMaterial && ApplyFoundationMaterialOverrides())
	{
		GbAppliedFoundationMaterial = true;
	}
	if (!GbAppliedWallMaterial && ApplyWallMaterialOverrides())
	{
		GbAppliedWallMaterial = true;
	}
	if (!GbAppliedDressedStoneFoundationMaterial && ApplyDressedStoneFoundationOverrides())
	{
		GbAppliedDressedStoneFoundationMaterial = true;
	}
	if (!GbAppliedDressedStoneWallMaterial && ApplyDressedStoneWallOverrides())
	{
		GbAppliedDressedStoneWallMaterial = true;
	}
	if (!GbAppliedShopTierSkins && ApplyShopTierSkins())
	{
		GbAppliedShopTierSkins = true;
	}
	if (!GbAppliedEquipmentCaches && ApplyEquipmentVisualCaches())
	{
		GbAppliedEquipmentCaches = true;
	}
	if (!GbAppliedSpirePhaseCaches && ApplySpirePhaseVisualCaches())
	{
		GbAppliedSpirePhaseCaches = true;
	}
	if (!GbAppliedVehicleCaches && ApplyVehicleVisualCaches())
	{
		GbAppliedVehicleCaches = true;
	}
	if (!GbAppliedDropPodCaches && ApplyDropPodVisualCaches())
	{
		GbAppliedDropPodCaches = true;
	}
	if (!GbAppliedMantaDragon && ApplyMantaDragonOverride())
	{
		GbAppliedMantaDragon = true;
	}

	for (const FFantisVisualOverride& Override : GetOverrides())
	{
		if (GAppliedOverrideIds.Contains(Override.Id))
		{
			continue;
		}
		if (ApplySingleOverride(Override))
		{
			GAppliedOverrideIds.Add(Override.Id);
		}
	}
#endif
}

#if !UE_SERVER
int32 SuppressTradingPostSciFiProps(UObject* TargetObj);

bool FFantisVisualPatcher::ApplySingleOverride(const FFantisVisualOverride& Override)
{
	UStaticMesh* NewMesh = LoadObject<UStaticMesh>(nullptr, *Override.ReplacementStaticMeshPath);
	if (!IsValid(NewMesh))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load replacement StaticMesh '%s'."),
			*Override.Id.ToString(), *Override.ReplacementStaticMeshPath);
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(NewMesh);
	for (const FStaticMaterial& MatSlot : NewMesh->GetStaticMaterials())
	{
		FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
	}

	FFantisResolvedOverride Resolved;
	Resolved.Id = Override.Id;
	Resolved.PrimaryVanillaMeshName = Override.PrimaryVanillaMeshName;
	Resolved.HideVanillaMeshNames = Override.HideVanillaMeshNames;
	Resolved.ReplacementMesh = NewMesh;
	Resolved.bBlockVanillaColoring = Override.bBlockVanillaColoring;
	Resolved.bPatchConveyorBeltSplineMesh = Override.bPatchConveyorBeltSplineMesh;
	Resolved.bPatchPipelineSplineMesh = Override.bPatchPipelineSplineMesh;
	Resolved.bSuppressDecoratorFogPlanes = Override.bSuppressDecoratorFogPlanes;
	Resolved.bOverrideProductionIndicatorTransform = Override.bOverrideProductionIndicatorTransform;
	Resolved.ProductionIndicatorRelativeLocation = Override.ProductionIndicatorRelativeLocation;
	Resolved.ProductionIndicatorRelativeRotation = Override.ProductionIndicatorRelativeRotation;
	Resolved.bRelocateChimneyVfx = Override.bRelocateChimneyVfx;
	Resolved.ChimneyVfxVatLocalLocation = Override.ChimneyVfxVatLocalLocation;
	Resolved.ChimneyVfxActorLocation = Override.ChimneyVfxActorLocation;
	Resolved.bDisableVatVfx = Override.bDisableVatVfx;
	Resolved.HideVanillaSkeletalMeshNames = Override.HideVanillaSkeletalMeshNames;
	Resolved.bPatchConveyorLiftMeshes = Override.bPatchConveyorLiftMeshes;
	Resolved.bHideOtherVanillaStaticMeshes = Override.bHideOtherVanillaStaticMeshes;
	Resolved.bPatchTradingPostStages = Override.bPatchTradingPostStages;
	Resolved.bUseActorChimneyForVatLocal = Override.bUseActorChimneyForVatLocal;
	Resolved.bVerifyLadderOverlap = Override.bVerifyLadderOverlap;

	auto LoadAndKeepStaticMesh = [&](const FString& AssetPath, const TCHAR* FieldLabel) -> UStaticMesh*
	{
		if (AssetPath.IsEmpty())
		{
			return nullptr;
		}
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *AssetPath);
		if (!IsValid(Mesh))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load %s '%s'."),
				*Override.Id.ToString(), FieldLabel, *AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		return Mesh;
	};

	if (!Override.HiddenVfxProxyMeshPath.IsEmpty())
	{
		Resolved.HiddenVfxProxyMesh = LoadAndKeepStaticMesh(Override.HiddenVfxProxyMeshPath, TEXT("HiddenVfxProxyMesh"));
	}

	if (!Override.ReplacementLegMeshPath.IsEmpty())
	{
		Resolved.ReplacementLegMesh = LoadAndKeepStaticMesh(Override.ReplacementLegMeshPath, TEXT("ReplacementLegMesh"));
	}

	if (!Override.ReplacementFootMeshPath.IsEmpty())
	{
		Resolved.ReplacementFootMesh = LoadAndKeepStaticMesh(Override.ReplacementFootMeshPath, TEXT("ReplacementFootMesh"));
	}

	if (!Override.ReplacementPipeSupportHeadMeshPath.IsEmpty())
	{
		Resolved.ReplacementPipeSupportHeadMesh = LoadAndKeepStaticMesh(
			Override.ReplacementPipeSupportHeadMeshPath,
			TEXT("ReplacementPipeSupportHeadMesh"));
	}

	for (const TPair<FString, FString>& SecPair : Override.SecondaryMeshReplacements)
	{
		if (UStaticMesh* SecMesh = LoadAndKeepStaticMesh(SecPair.Value, TEXT("SecondaryMesh")))
		{
			Resolved.SecondaryMeshReplacements.Add(SecPair.Key, SecMesh);
		}
	}

	if (Override.bPatchConveyorLiftMeshes)
	{
		struct FLiftLoadBinding
		{
			const FString& Path;
			TWeakObjectPtr<UStaticMesh>& OutMesh;
			const TCHAR* Label;
		} LiftBindings[] = {
			{ Override.LiftBottomMeshPath, Resolved.LiftBottomMesh, TEXT("LiftBottomMesh") },
			{ Override.LiftMidMeshPath, Resolved.LiftMidMesh, TEXT("LiftMidMesh") },
			{ Override.LiftHalfMidMeshPath, Resolved.LiftHalfMidMesh, TEXT("LiftHalfMidMesh") },
			{ Override.LiftTopMeshPath, Resolved.LiftTopMesh, TEXT("LiftTopMesh") },
			{ Override.LiftBellowMeshPath, Resolved.LiftBellowMesh, TEXT("LiftBellowMesh") },
			{ Override.LiftShelfMeshPath, Resolved.LiftShelfMesh, TEXT("LiftShelfMesh") },
		};
		for (const FLiftLoadBinding& Binding : LiftBindings)
		{
			Binding.OutMesh = LoadAndKeepStaticMesh(Binding.Path, Binding.Label);
		}
	}

	int32 PatchedComponents = 0;
	int32 PatchedInstances = 0;
	int32 PatchedFogPlanes = 0;

	if (!Override.TargetBuildableClassPath.IsEmpty())
	{
		UClass* BuildableClass = LoadClass<UObject>(nullptr, *Override.TargetBuildableClassPath);
		if (!IsValid(BuildableClass))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load target buildable class '%s'."),
				*Override.Id.ToString(), *Override.TargetBuildableClassPath);
			return false;
		}

		FFantisFactoryModule::KeepAssetAlive(BuildableClass);
		AFGBuildable* BuildableCDO = Cast<AFGBuildable>(BuildableClass->GetDefaultObject());
		FFantisFactoryModule::KeepAssetAlive(BuildableCDO);

		PatchedComponents = PatchBlueprintHierarchy(BuildableClass, Resolved);
		PatchedInstances = PatchLightweightInstances(BuildableCDO, Resolved);
		PatchedComponents += PatchBlueprintDesignerMeshes(BuildableCDO, Resolved);
		if (Override.bSuppressDecoratorFogPlanes)
		{
			PatchedFogPlanes = PatchDecoratorFogPlanes(BuildableCDO, Resolved);
		}

		if (Override.bPatchConveyorBeltSplineMesh)
		{
			if (AFGBuildableConveyorBelt* BeltCDO = Cast<AFGBuildableConveyorBelt>(BuildableCDO))
			{
				BeltCDO->mMesh = NewMesh;
				BeltCDO->mMeshLength = 200.0f;
				++PatchedComponents;
			}
		}

		if (Override.bPatchPipelineSplineMesh)
		{
			if (AFGBuildablePipeBase* PipeCDO = Cast<AFGBuildablePipeBase>(BuildableCDO))
			{
				PipeCDO->mMesh = NewMesh;
				++PatchedComponents;
			}
		}

		if (Override.ReplacementPoleVariationMeshPaths.Num() > 0)
		{
			if (AFGBuildablePole* PoleCDO = Cast<AFGBuildablePole>(BuildableCDO))
			{
				const int32 VarCount = FMath::Min(PoleCDO->mPoleVariations.Num(), Override.ReplacementPoleVariationMeshPaths.Num());
				for (int32 Idx = 0; Idx < VarCount; ++Idx)
				{
					if (UStaticMesh* PoleMesh = LoadAndKeepStaticMesh(Override.ReplacementPoleVariationMeshPaths[Idx], TEXT("PoleVariation")))
					{
						PoleCDO->mPoleVariations[Idx].StaticMesh = PoleMesh;
						++PatchedComponents;
					}
				}
			}
		}

		if (Resolved.ReplacementPipeSupportHeadMesh.IsValid())
		{
			if (AFGBuildablePolePipe* PipePoleCDO = Cast<AFGBuildablePolePipe>(BuildableCDO))
			{
				PipePoleCDO->mSupportMeshInstanceData.StaticMesh = Resolved.ReplacementPipeSupportHeadMesh.Get();
				++PatchedComponents;
			}
		}

		if (Override.bPatchConveyorLiftMeshes)
		{
			if (AFGBuildableConveyorLift* LiftCDO = Cast<AFGBuildableConveyorLift>(BuildableCDO))
			{
				PatchedComponents += PatchConveyorLiftMeshes(LiftCDO, Resolved);
			}
		}

		if (Override.bPatchTradingPostStages)
		{
			PatchedComponents += PatchTradingPostStages(BuildableCDO, NewMesh);
			PatchedComponents += SuppressTradingPostSciFiProps(BuildableClass);
		}
		if (Override.Id == FName(TEXT("Stage2_Ladder")))
		{
			if (FObjectProperty* SegProp = FindFProperty<FObjectProperty>(BuildableCDO->GetClass(), TEXT("mLadderSegmentMesh")))
			{
				SegProp->SetObjectPropertyValue_InContainer(BuildableCDO, NewMesh);
				++PatchedComponents;
			}
		}

		GRuntimeOverridesByClass.Add(BuildableClass, Resolved);
	}

	const bool bPatchedIcons = PatchDescriptorIcons(Override);

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[%s]: Applied visual override (Components=%d, AbstractInstances=%d, FogPlanesRemoved=%d, Icons=%s)."),
		*Override.Id.ToString(), PatchedComponents, PatchedInstances, PatchedFogPlanes, bPatchedIcons ? TEXT("OK") : TEXT("Skipped"));

	return PatchedComponents > 0 || PatchedInstances > 0 || PatchedFogPlanes > 0 || bPatchedIcons;
}

bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	UStaticMesh* NewMesh = Resolved.ReplacementMesh.Get();
	if (!IsValid(SMC) || !IsValid(NewMesh))
	{
		return false;
	}

	const UStaticMesh* CurrentMesh = SMC->GetStaticMesh();
	if (CurrentMesh == NewMesh)
	{
		SMC->EmptyOverrideMaterials();
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
		{
			Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
			Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
		}
		return false;
	}

	auto DisableMeshRenderingAndCollision = [](UStaticMeshComponent* TargetSMC)
	{
		TargetSMC->SetVisibility(false, true);
		TargetSMC->SetHiddenInGame(true, true);
		TargetSMC->SetCastShadow(false);
		TargetSMC->bCastDynamicShadow = false;
		TargetSMC->bCastStaticShadow = false;
		TargetSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(TargetSMC))
		{
			Proxy->mBlockInstancing = true;
			Proxy->mBlockBuildableCustomizationUpdates = true;
		}
	};

	const FString MeshName = CurrentMesh ? CurrentMesh->GetName() : FString();
	if (Resolved.bSuppressDecoratorFogPlanes)
	{
		const FString CompName = SMC->GetName();
		const FString CompClassName = SMC->GetClass() ? SMC->GetClass()->GetName() : FString();
		const bool bIsFogPlane = SMC->IsA<UFGPoolableProxyComponentBase>()
			|| CompName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase)
			|| CompClassName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase)
			|| MeshName.Contains(TEXT("InputFog"), ESearchCase::IgnoreCase);
		if (bIsFogPlane)
		{
			const bool bNeedsSuppress = (CurrentMesh != nullptr)
				|| SMC->IsVisible()
				|| !SMC->bHiddenInGame
				|| !SMC->GetRelativeScale3D().IsNearlyZero(0.001f);
			SMC->SetStaticMesh(nullptr);
			SMC->EmptyOverrideMaterials();
			DisableMeshRenderingAndCollision(SMC);
			HideMeshRenderPassOnly(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
			return bNeedsSuppress;
		}
	}

	if (CurrentMesh && Resolved.SecondaryMeshReplacements.Num() > 0)
	{
		for (const TPair<FString, TWeakObjectPtr<UStaticMesh>>& SecPair : Resolved.SecondaryMeshReplacements)
		{
			UStaticMesh* SecMesh = SecPair.Value.Get();
			if (!IsValid(SecMesh))
			{
				continue;
			}
			if (CurrentMesh == SecMesh)
			{
				SMC->EmptyOverrideMaterials();
				if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
				{
					Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
					Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
				}
				return false;
			}
			if (!MeshName.IsEmpty() && MeshName.Equals(SecPair.Key, ESearchCase::IgnoreCase))
			{
				SMC->SetStaticMesh(SecMesh);
				SMC->EmptyOverrideMaterials();
				if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
				{
					Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
					Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
				}
				return true;
			}
		}
	}

	const bool bIsPrimaryVanilla = !MeshName.IsEmpty()
		&& (MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase)
			|| (Resolved.bPatchTradingPostStages && MeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase)));
	if (bIsPrimaryVanilla)
	{
		SMC->SetStaticMesh(NewMesh);
		SMC->EmptyOverrideMaterials();
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
		{
			Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
			Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
		}
		return true;
	}

	const bool bIsHiddenProxyMesh = Resolved.HiddenVfxProxyMesh.IsValid() && CurrentMesh == Resolved.HiddenVfxProxyMesh.Get();
	if ((!MeshName.IsEmpty() && ShouldHideMeshName(MeshName, Resolved)) || bIsHiddenProxyMesh)
	{
		UStaticMesh* TargetProxyMesh = Resolved.HiddenVfxProxyMesh.Get();
		bool bChanged = (CurrentMesh != TargetProxyMesh);
		SMC->SetStaticMesh(TargetProxyMesh);
		SMC->EmptyOverrideMaterials();
		DisableMeshRenderingAndCollision(SMC);
		if (!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx)
		{
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
		}
		if (SuppressVatWireMesh(SMC))
		{
			bChanged = true;
		}
		RelocateVatVfxNotifies(SMC, Resolved);
		return bChanged;
	}

	if (Resolved.bOverrideProductionIndicatorTransform
		&& (SMC->IsA<UFGProductionIndicatorInstanceComponent>() || MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase)))
	{
		const bool bNeedsMove = !SMC->GetRelativeLocation().Equals(Resolved.ProductionIndicatorRelativeLocation, 0.1f)
			|| !SMC->GetRelativeRotation().Equals(Resolved.ProductionIndicatorRelativeRotation, 0.1f);
		if (bNeedsMove)
		{
			SMC->SetRelativeLocationAndRotation(
				Resolved.ProductionIndicatorRelativeLocation,
				Resolved.ProductionIndicatorRelativeRotation,
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			return true;
		}
		return false;
	}

	if (Resolved.bHideOtherVanillaStaticMeshes && CurrentMesh != nullptr)
	{
		const bool bIsIndicator = SMC->IsA<UFGProductionIndicatorInstanceComponent>()
			|| MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase);
		if (!bIsIndicator)
		{
			const bool bNeedsHide = SMC->IsVisible()
				|| !SMC->bHiddenInGame
				|| SMC->CastShadow
				|| !SMC->GetRelativeScale3D().IsNearlyZero(0.001f);
			DisableMeshRenderingAndCollision(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			return bNeedsHide;
		}
	}

	return false;
}

int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass* BuildableClass, const FFantisResolvedOverride& Resolved)
{
	int32 PatchedCount = 0;
	UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(BuildableClass);

	auto PatchComponentTemplate = [&](UObject* CompObj) -> bool
	{
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj))
		{
			return PatchStaticMeshComponent(SMC, Resolved);
		}
		if (USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(CompObj))
		{
			return PatchSkeletalMeshComponent(SkelComp, Resolved);
		}
		if (UFGFactoryLegsComponent* LegsComp = Cast<UFGFactoryLegsComponent>(CompObj))
		{
			return PatchFactoryLegsComponent(LegsComp, Resolved);
		}
		return false;
	};

	UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(BuildableClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
	{
		UBlueprintGeneratedClass* BPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
		if (!IsValid(BPGC))
		{
			return true;
		}

		bool bClearedCookedData = false;

		// 1. Native/CDO subobjects attached to this Blueprint's default object
		if (UObject* ClassCDO = BPGC->GetDefaultObject(false))
		{
			TArray<UObject*> Subobjects;
			GetObjectsWithOuter(ClassCDO, Subobjects, true);
			for (UObject* Sub : Subobjects)
			{
				if (PatchComponentTemplate(Sub))
				{
					++PatchedCount;
				}
			}
		}

		// 2. SimpleConstructionScript nodes & cooked instancing cache
		if (BPGC->SimpleConstructionScript)
		{
			for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
			{
				if (!IsValid(Node))
				{
					continue;
				}
				bool bNodePatched = false;
				if (MostDerivedBPGC && PatchComponentTemplate(Node->GetActualComponentTemplate(MostDerivedBPGC)))
				{
					++PatchedCount;
					bNodePatched = true;
				}
				if (PatchComponentTemplate(Node->ComponentTemplate))
				{
					++PatchedCount;
					bNodePatched = true;
				}
				if (bNodePatched)
				{
					Node->CookedComponentInstancingData.bHasValidCookedData = false;
					bClearedCookedData = true;
				}
			}
		}

		// 3. InheritableComponentHandler overrides & cooked instancing cache
		if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
		{
			for (auto It = ICH->CreateRecordIterator(); It; ++It)
			{
				if (PatchComponentTemplate(It->ComponentTemplate))
				{
					++PatchedCount;
					It->CookedComponentInstancingData.bHasValidCookedData = false;
					bClearedCookedData = true;
				}
			}
		}

		// 4. BPGC-level cooked component instancing table
		if (bClearedCookedData || PatchedCount > 0)
		{
			for (auto& Pair : BPGC->CookedComponentInstancingData)
			{
				Pair.Value.bHasValidCookedData = false;
			}
		}

		return true;
	});

	return PatchedCount;
}

int32 FFantisVisualPatcher::PatchLightweightInstances(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(BuildableCDO) || !Resolved.ReplacementMesh.IsValid())
	{
		return 0;
	}

	UAbstractInstanceDataObject* DataObj = BuildableCDO->GetLightweightInstanceData();
	if (!IsValid(DataObj))
	{
		return 0;
	}

	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	if (!InstancesProp)
	{
		return 0;
	}

	TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj);
	if (!InstancesPtr)
	{
		return 0;
	}

	int32 PatchedCount = 0;
	for (int32 i = InstancesPtr->Num() - 1; i >= 0; --i)
	{
		FInstanceData& Entry = (*InstancesPtr)[i];
		if (!Entry.StaticMesh)
		{
			continue;
		}
		const FString MeshName = Entry.StaticMesh->GetName();
		if (MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase))
		{
			Entry.StaticMesh = Resolved.ReplacementMesh.Get();
			Entry.OverridenMaterials.Empty();
			++PatchedCount;
		}
		else
		{
			bool bMatchedSecondary = false;
			for (const TPair<FString, TWeakObjectPtr<UStaticMesh>>& SecPair : Resolved.SecondaryMeshReplacements)
			{
				if (SecPair.Value.IsValid() && MeshName.Equals(SecPair.Key, ESearchCase::IgnoreCase))
				{
					Entry.StaticMesh = SecPair.Value.Get();
					Entry.OverridenMaterials.Empty();
					++PatchedCount;
					bMatchedSecondary = true;
					break;
				}
			}
			if (!bMatchedSecondary && ShouldHideMeshName(MeshName, Resolved))
			{
				InstancesPtr->RemoveAt(i);
				++PatchedCount;
			}
		}
	}

	return PatchedCount;
}

int32 FFantisVisualPatcher::PatchDecoratorFogPlanes(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& /*Resolved*/)
{
	if (!IsValid(BuildableCDO))
	{
		return 0;
	}

	int32 RemovedCount = 0;

	if (UFGBuildableSparseDataObject* SparseData = BuildableCDO->GetBuildableSparseData())
	{
		if (SparseData->mFogPlaneLocations.Num() > 0 || SparseData->FogPlaneMesh != nullptr)
		{
			RemovedCount += FMath::Max(1, SparseData->mFogPlaneLocations.Num());
			SparseData->mFogPlaneLocations.Empty();
			SparseData->FogPlaneMesh = nullptr;
		}
	}

	auto StripFogPlanesFromClassHierarchy = [&](UClass* TargetClass)
	{
		if (!IsValid(TargetClass))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(TargetClass);
		UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(TargetClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
		{
			UBlueprintGeneratedClass* TargetBPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
			if (!IsValid(TargetBPGC) || !TargetBPGC->SimpleConstructionScript)
			{
				return true;
			}

			bool bModifiedSCS = false;
			const TArray<USCS_Node*> NodesCopy = TargetBPGC->SimpleConstructionScript->GetAllNodes();
			for (USCS_Node* Node : NodesCopy)
			{
				if (!IsValid(Node))
				{
					continue;
				}

				const FString VarName = Node->GetVariableName().ToString();
				const FString CompClassName = Node->ComponentClass ? Node->ComponentClass->GetName() : FString();
				const bool bIsPoolableProxy = (Node->ComponentClass && Node->ComponentClass->IsChildOf(UFGPoolableProxyComponentBase::StaticClass()))
					|| CompClassName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase);
				bool bMatchesFogMesh = false;
				if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
				{
					const UStaticMesh* Mesh = SMC->GetStaticMesh();
					if (Mesh && Mesh->GetName().Contains(TEXT("InputFog"), ESearchCase::IgnoreCase))
					{
						bMatchesFogMesh = true;
					}
				}

				if (bIsPoolableProxy || VarName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase) || bMatchesFogMesh)
				{
					if (USceneComponent* SceneTpl = Cast<USceneComponent>(Node->ComponentTemplate))
					{
						SceneTpl->SetVisibility(false, true);
						SceneTpl->SetHiddenInGame(true, true);
						SceneTpl->SetRelativeScale3D(FVector::ZeroVector);
					}
					if (UStaticMeshComponent* SMCTpl = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
					{
						SMCTpl->SetStaticMesh(nullptr);
						SMCTpl->EmptyOverrideMaterials();
					}
					Node->CookedComponentInstancingData.bHasValidCookedData = false;
					TargetBPGC->SimpleConstructionScript->RemoveNode(Node, false);
					bModifiedSCS = true;
					++RemovedCount;
				}
			}

			if (bModifiedSCS)
			{
				for (auto& Pair : TargetBPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
			return true;
		});
	};

	StripFogPlanesFromClassHierarchy(BuildableCDO->GetClass());
	if (TSubclassOf<AFGDecorationTemplate> DecoClass = BuildableCDO->GetDecorationTemplate(); IsValid(DecoClass))
	{
		StripFogPlanesFromClassHierarchy(DecoClass);
	}

	return RemovedCount;
}

void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	if ((!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx) || !IsValid(SMC))
	{
		return;
	}

	UFGVertexAnimatedMeshComponent* VAT = Cast<UFGVertexAnimatedMeshComponent>(SMC);
	if (!IsValid(VAT))
	{
		return;
	}

	FMapProperty* StateMapProp = FindFProperty<FMapProperty>(UFGVertexAnimatedMeshComponent::StaticClass(), TEXT("mAnimationStateData"));
	if (!StateMapProp)
	{
		return;
	}

	TMap<EVTXAnimProductionStatus, FVTXAnimationStates>* StateMap =
		StateMapProp->ContainerPtrToValuePtr<TMap<EVTXAnimProductionStatus, FVTXAnimationStates>>(VAT);
	if (!StateMap)
	{
		return;
	}

	for (TPair<EVTXAnimProductionStatus, FVTXAnimationStates>& Pair : *StateMap)
	{
		for (FVTXAnimationStateEntry& Entry : Pair.Value.mStateEntries)
		{
			for (TObjectPtr<UFGNotifyBase>& NotifyPtr : Entry.mNotifiesCDO)
			{
				UFGNotifyBase* Notify = NotifyPtr.Get();
				if (!IsValid(Notify))
				{
					continue;
				}
				if (UFGStaticVFXNotify* StaticVfx = Cast<UFGStaticVFXNotify>(Notify))
				{
					if (Resolved.bDisableVatVfx)
					{
						StaticVfx->bEnabled = false;
					}
					else if (Resolved.bUseActorChimneyForVatLocal)
					{
						StaticVfx->LocalTransform.SetLocation(
							SMC->GetRelativeTransform().InverseTransformPosition(Resolved.ChimneyVfxActorLocation));
						StaticVfx->LocalTransform.SetRotation(
							SMC->GetRelativeTransform().InverseTransformRotation(FQuat::Identity));
					}
					else
					{
						StaticVfx->LocalTransform.SetLocation(Resolved.ChimneyVfxVatLocalLocation);
						StaticVfx->LocalTransform.SetRotation(FQuat::Identity);
					}
				}
				else if (UFGAnimatedVFXNotify* AnimVfx = Cast<UFGAnimatedVFXNotify>(Notify))
				{
					AnimVfx->bEnabled = false;
				}
			}
		}
	}
}

void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory* Factory, bool /*bDidStartProducing*/)
{
	if (!IsValid(Factory) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	const FFantisResolvedOverride* Resolved = GRuntimeOverridesByClass.Find(Factory->GetClass());
	if (!Resolved || !Resolved->bRelocateChimneyVfx)
	{
		return;
	}

	const FVector ChimneyWorldLoc = Factory->GetActorTransform().TransformPosition(Resolved->ChimneyVfxActorLocation);
	const FRotator ChimneyWorldRot = Factory->GetActorRotation();

	auto FindSceneComp = [&](const TCHAR* PropName) -> USceneComponent*
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(Factory->GetClass(), PropName))
		{
			return Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(Factory));
		}
		return nullptr;
	};

	static const TCHAR* ParticlePropNames[] = { TEXT("mBurnerParticle"), TEXT("mHeatParticle"), TEXT("mBioGenVfx01") };
	for (const TCHAR* PropName : ParticlePropNames)
	{
		if (USceneComponent* Comp = FindSceneComp(PropName))
		{
			Comp->SetWorldLocationAndRotation(ChimneyWorldLoc, ChimneyWorldRot, false, nullptr, ETeleportType::TeleportPhysics);
			Comp->SetWorldScale3D(FVector::OneVector);
		}
	}

	static const TCHAR* SuppressedParticlePropNames[] = { TEXT("mBioGenVfx02"), TEXT("mFunnelVfx") };
	for (const TCHAR* PropName : SuppressedParticlePropNames)
	{
		if (USceneComponent* Comp = FindSceneComp(PropName))
		{
			Comp->Deactivate();
			Comp->SetVisibility(false, true);
			Comp->SetHiddenInGame(true, true);
		}
	}
}

bool FFantisVisualPatcher::ApplyDescriptorIconsByPath(
	const FString& DescPath,
	const FString& SmallIconPath,
	const FString& BigIconPath,
	const FString& ContextLabel)
{
	if (DescPath.IsEmpty())
	{
		return false;
	}

	UClass* DescClass = LoadClass<UObject>(nullptr, *DescPath);
	UFGItemDescriptor* DescCDO = DescClass ? Cast<UFGItemDescriptor>(DescClass->GetDefaultObject()) : nullptr;
	if (!IsValid(DescCDO))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load Descriptor CDO '%s'."),
			*ContextLabel, *DescPath);
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(DescClass);
	FFantisFactoryModule::KeepAssetAlive(DescCDO);

	bool bModified = false;
	if (!SmallIconPath.IsEmpty())
	{
		if (UTexture2D* SmallIcon = LoadObject<UTexture2D>(nullptr, *SmallIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(SmallIcon);
			DescCDO->mSmallIcon = SmallIcon;
			bModified = true;
		}
	}

	if (!BigIconPath.IsEmpty())
	{
		if (UTexture2D* BigIcon = LoadObject<UTexture2D>(nullptr, *BigIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(BigIcon);
			DescCDO->mPersistentBigIcon = BigIcon;
			bModified = true;
		}
	}

	return bModified;
}

bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride& Override)
{
	return ApplyDescriptorIconsByPath(
		Override.TargetDescriptorClassPath,
		Override.ReplacementSmallIconPath,
		Override.ReplacementBigIconPath,
		Override.Id.ToString());
}

bool FFantisVisualPatcher::PatchSkeletalMeshComponent(USkeletalMeshComponent* SkelComp, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(SkelComp) || Resolved.HideVanillaSkeletalMeshNames.Num() == 0)
	{
		return false;
	}

	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
	if (SkelName.IsEmpty() || !MatchesNameList(SkelName, Resolved.HideVanillaSkeletalMeshNames))
	{
		return false;
	}

	const bool bNeedsHide = SkelComp->IsVisible()
		|| !SkelComp->bHiddenInGame
		|| SkelComp->CastShadow
		|| !SkelComp->GetRelativeScale3D().IsNearlyZero(0.001f);

	SkelComp->SetVisibility(false, true);
	SkelComp->SetHiddenInGame(true, true);
	SkelComp->SetCastShadow(false);
	SkelComp->bCastDynamicShadow = false;
	SkelComp->bCastStaticShadow = false;
	SkelComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkelComp->SetRelativeScale3D(FVector::ZeroVector);
	return bNeedsHide;
}

int32 FFantisVisualPatcher::PatchConveyorLiftMeshes(AFGBuildableConveyorLift* Lift, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(Lift) || !Resolved.bPatchConveyorLiftMeshes)
	{
		return 0;
	}

	int32 PatchedCount = 0;
	UFGBuildableConveyorLiftSparseData* SparseData = Lift->mConveyorLiftSparesDataCDO.Get();
	if (IsValid(SparseData))
	{
		FFantisFactoryModule::KeepAssetAlive(SparseData);
	}

	const struct FLiftMeshPair
	{
		TObjectPtr<UStaticMesh>* DirectPtr;
		TObjectPtr<UStaticMesh>* SparsePtr;
		const TWeakObjectPtr<UStaticMesh>& Replacement;
		const TCHAR* VanillaName;
		const TCHAR* AltVanillaName;
		const TCHAR* AltVanillaName2;
	} Pairs[] = {
		{ &Lift->mBottomMesh, SparseData ? &SparseData->mBottomMesh : nullptr, Resolved.LiftBottomMesh, TEXT("SM_ConveyorLift_Bottom_01"), nullptr, nullptr },
		{ &Lift->mMidMesh, SparseData ? &SparseData->mMidMesh : nullptr, Resolved.LiftMidMesh, TEXT("SM_ConveyorLiftMid_MK1_01"), TEXT("ConveyorLiftMid_Mk2_static_LOD0"), TEXT("ConveyorLiftMid_Mk3_static_LOD0") },
		{ &Lift->mHalfMidMesh, SparseData ? &SparseData->mHalfMidMesh : nullptr, Resolved.LiftHalfMidMesh, TEXT("SM_ConveyorLiftMid_HalfSize_MK1_01"), nullptr, nullptr },
		{ &Lift->mTopMesh, SparseData ? &SparseData->mTopMesh : nullptr, Resolved.LiftTopMesh, TEXT("SM_ConveyorLift_Top_01"), nullptr, nullptr },
		{ &Lift->mBellowMesh, SparseData ? &SparseData->mBellowMesh : nullptr, Resolved.LiftBellowMesh, TEXT("ConveyorLift_Connector"), nullptr, nullptr },
		{ &Lift->mShelfMesh, SparseData ? &SparseData->mShelfMesh : nullptr, Resolved.LiftShelfMesh, TEXT("SM_ConveyorLift_Lift_01"), nullptr, nullptr },
	};

	for (const FLiftMeshPair& Pair : Pairs)
	{
		UStaticMesh* NewMesh = Pair.Replacement.Get();
		if (!IsValid(NewMesh))
		{
			continue;
		}
		if (Pair.DirectPtr && Pair.DirectPtr->Get() != NewMesh)
		{
			*Pair.DirectPtr = NewMesh;
			++PatchedCount;
		}
		if (Pair.SparsePtr && Pair.SparsePtr->Get() != NewMesh)
		{
			*Pair.SparsePtr = NewMesh;
			++PatchedCount;
		}
	}

	if (!Lift->IsTemplate())
	{
		TArray<UStaticMeshComponent*> MeshComponents;
		Lift->GetComponents<UStaticMeshComponent>(MeshComponents);
		for (UStaticMeshComponent* SMC : MeshComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* CurMesh = SMC->GetStaticMesh();
			const FString CurName = CurMesh ? CurMesh->GetName() : FString();
			if (CurName.IsEmpty())
			{
				continue;
			}
			for (const FLiftMeshPair& Pair : Pairs)
			{
				UStaticMesh* NewMesh = Pair.Replacement.Get();
				if (!IsValid(NewMesh))
				{
					continue;
				}
				if (CurName.Equals(Pair.VanillaName, ESearchCase::IgnoreCase)
					|| (Pair.AltVanillaName != nullptr && CurName.Equals(Pair.AltVanillaName, ESearchCase::IgnoreCase))
					|| (Pair.AltVanillaName2 != nullptr && CurName.Equals(Pair.AltVanillaName2, ESearchCase::IgnoreCase))
					|| CurMesh == NewMesh)
				{
					const bool bChanged = (CurMesh != NewMesh);
					if (bChanged)
					{
						SMC->SetStaticMesh(NewMesh);
						++PatchedCount;
					}
					SMC->EmptyOverrideMaterials();
					if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
					{
						Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
						Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
					}
					break;
				}
			}
		}
	}

	return PatchedCount;
}

bool IsUnwantedHubSciFiProp(const UPrimitiveComponent* Prim)
{
	if (!IsValid(Prim))
	{
		return false;
	}
	const FString CompName = Prim->GetName();
	FString AssetName;
	if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Prim))
	{
		if (const UStaticMesh* Mesh = SMC->GetStaticMesh())
		{
			AssetName = Mesh->GetName();
		}
	}
	for (const TCHAR* Needle : {
		TEXT("HubCamera"), TEXT("Disco"), TEXT("HubComputer"), TEXT("HubMonitor"),
		TEXT("Newton"), TEXT("Cradle"), TEXT("Spotlight"), TEXT("SmokeMachine"),
		TEXT("Speaker"), TEXT("Joystick"), TEXT("LavaLamp"), TEXT("Meseeks"),
		TEXT("MicroWave"), TEXT("CoffeeMachine"), TEXT("Blender"), TEXT("RubiksCube"),
		TEXT("FicsitManual"), TEXT("SnusDosa"), TEXT("FicsitMug"), TEXT("FicssitCola") })
	{
		if (CompName.Contains(Needle, ESearchCase::IgnoreCase) || AssetName.Contains(Needle, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool HideHubSciFiPrimitive(UPrimitiveComponent* Prim)
{
	if (!IsValid(Prim))
	{
		return false;
	}
	const bool bWasActive = Prim->IsVisible() || !Prim->bHiddenInGame || Prim->IsActive();
	Prim->SetVisibility(false, true);
	Prim->SetHiddenInGame(true, true);
	Prim->SetCastShadow(false);
	Prim->bCastDynamicShadow = false;
	Prim->bCastStaticShadow = false;
	Prim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prim->SetGenerateOverlapEvents(false);
	Prim->SetRelativeScale3D(FVector::ZeroVector);
	Prim->Deactivate();
	Prim->SetComponentTickEnabled(false);
	return bWasActive;
}

int32 SuppressTradingPostSciFiProps(UObject* TargetObj)
{
	if (!IsValid(TargetObj))
	{
		return 0;
	}
	int32 HiddenCount = 0;

	if (AActor* Actor = Cast<AActor>(TargetObj))
	{
		TArray<UPrimitiveComponent*> PrimComps;
		Actor->GetComponents<UPrimitiveComponent>(PrimComps);
		for (UPrimitiveComponent* Prim : PrimComps)
		{
			if (IsUnwantedHubSciFiProp(Prim) && HideHubSciFiPrimitive(Prim))
			{
				++HiddenCount;
			}
		}
		if (AFGBuildableTradingPost* TradingPost = Cast<AFGBuildableTradingPost>(Actor))
		{
			if (IsValid(TradingPost->mMiniGame))
			{
				TArray<UPrimitiveComponent*> MiniPrims;
				TradingPost->mMiniGame->GetComponents<UPrimitiveComponent>(MiniPrims);
				for (UPrimitiveComponent* MiniPrim : MiniPrims)
				{
					HideHubSciFiPrimitive(MiniPrim);
				}
				TradingPost->mMiniGame->SetActorHiddenInGame(true);
				TradingPost->mMiniGame->SetActorEnableCollision(false);
				++HiddenCount;
			}
			TArray<AActor*> AttachedActors;
			TradingPost->GetAttachedActors(AttachedActors, true, true);
			for (AActor* Attached : AttachedActors)
			{
				if (!IsValid(Attached) || Cast<AFGBuildableCalendar>(Attached))
				{
					continue;
				}
				const FString AttachedClassName = Attached->GetClass()->GetName();
				if (AttachedClassName.Contains(TEXT("NewtonsCradle"), ESearchCase::IgnoreCase)
					|| AttachedClassName.Contains(TEXT("TetrominoGame"), ESearchCase::IgnoreCase)
					|| AttachedClassName.Contains(TEXT("MiniGame"), ESearchCase::IgnoreCase))
				{
					TArray<UPrimitiveComponent*> PropPrims;
					Attached->GetComponents<UPrimitiveComponent>(PropPrims);
					for (UPrimitiveComponent* PropPrim : PropPrims)
					{
						HideHubSciFiPrimitive(PropPrim);
					}
					Attached->SetActorHiddenInGame(true);
					Attached->SetActorEnableCollision(false);
					++HiddenCount;
				}
			}
		}
		return HiddenCount;
	}

	if (UClass* BuildClass = Cast<UClass>(TargetObj))
	{
		auto HideBlueprintActorClass = [&](const TCHAR* ClassPath)
		{
			if (UClass* ActorClass = LoadClass<UObject>(nullptr, ClassPath))
			{
				FFantisFactoryModule::KeepAssetAlive(ActorClass);
				if (AActor* ActorCDO = Cast<AActor>(ActorClass->GetDefaultObject()))
				{
					ActorCDO->SetActorHiddenInGame(true);
					ActorCDO->SetActorEnableCollision(false);
				}
				if (UBlueprintGeneratedClass* ActorBPGC = Cast<UBlueprintGeneratedClass>(ActorClass))
				{
					if (ActorBPGC->SimpleConstructionScript)
					{
						for (USCS_Node* Node : ActorBPGC->SimpleConstructionScript->GetAllNodes())
						{
							if (!IsValid(Node))
							{
								continue;
							}
							UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(Node->GetActualComponentTemplate(ActorBPGC));
							if (!Prim)
							{
								Prim = Cast<UPrimitiveComponent>(Node->ComponentTemplate);
							}
							if (Prim)
							{
								HideHubSciFiPrimitive(Prim);
								Node->CookedComponentInstancingData.bHasValidCookedData = false;
								++HiddenCount;
							}
						}
					}
					for (auto& Pair : ActorBPGC->CookedComponentInstancingData)
					{
						Pair.Value.bHasValidCookedData = false;
					}
				}
			}
		};
		HideBlueprintActorClass(TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/InteractableProps/BP_NewtonsCradle.BP_NewtonsCradle_C"));
		HideBlueprintActorClass(TEXT("/Game/FactoryGame/Prototype/TetrominoRecipeDesigner/Build_TetrominoGame_Computer.Build_TetrominoGame_Computer_C"));
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!IsValid(Node))
					{
						continue;
					}
					UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(Node->GetActualComponentTemplate(BPGC));
					if (!Prim)
					{
						Prim = Cast<UPrimitiveComponent>(Node->ComponentTemplate);
					}
					if (IsUnwantedHubSciFiProp(Prim))
					{
						HideHubSciFiPrimitive(Prim);
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++HiddenCount;
					}
				}
			}
		}
	}
	return HiddenCount;
}

int32 FFantisVisualPatcher::PatchTradingPostStages(UObject* TargetObj, UStaticMesh* ReplacementMesh)
{
	if (!IsValid(TargetObj) || !IsValid(ReplacementMesh))
	{
		return 0;
	}

	FArrayProperty* StagesProp = FindFProperty<FArrayProperty>(TargetObj->GetClass(), TEXT("mStages"));
	FObjectPropertyBase* InnerObjProp = StagesProp ? CastField<FObjectPropertyBase>(StagesProp->Inner) : nullptr;
	if (!StagesProp || !InnerObjProp)
	{
		return 0;
	}

	FScriptArrayHelper ArrayHelper(StagesProp, StagesProp->ContainerPtrToValuePtr<void>(TargetObj));
	int32 PatchedCount = 0;
	for (int32 i = 0; i < ArrayHelper.Num(); ++i)
	{
		void* ElementPtr = ArrayHelper.GetRawPtr(i);
		if (InnerObjProp->GetObjectPropertyValue(ElementPtr) != ReplacementMesh)
		{
			InnerObjProp->SetObjectPropertyValue(ElementPtr, ReplacementMesh);
			++PatchedCount;
		}
	}
	return PatchedCount;
}

bool FFantisVisualPatcher::ApplyMaterialSetOverride(
	const TCHAR* CustomMatPath,
	TArrayView<const TCHAR* const> MeshPaths,
	TArrayView<const TCHAR* const> BuildClassPaths,
	TFunctionRef<bool(const FString&)> MeshNamePredicate,
	const TCHAR* LogLabel,
	int32& OutPatchedStaticMeshes,
	int32& OutPatchedLightweightEntries)
{
	UMaterialInterface* CustomMat = LoadObject<UMaterialInterface>(nullptr, CustomMatPath);
	if (!IsValid(CustomMat))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load '%s'."), LogLabel, CustomMatPath);
		return false;
	}
	FFantisFactoryModule::KeepAssetAlive(CustomMat);

	auto PatchStaticMeshSlot0 = [&](UStaticMesh* Mesh) -> bool
	{
		if (!IsValid(Mesh))
		{
			return false;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		TArray<FStaticMaterial>& StaticMats = Mesh->GetStaticMaterials();
		if (StaticMats.Num() > 0 && StaticMats[0].MaterialInterface != CustomMat)
		{
			StaticMats[0].MaterialInterface = CustomMat;
			return true;
		}
		return false;
	};

	OutPatchedStaticMeshes = 0;
	for (const TCHAR* MeshPath : MeshPaths)
	{
		if (PatchStaticMeshSlot0(LoadObject<UStaticMesh>(nullptr, MeshPath)))
		{
			++OutPatchedStaticMeshes;
		}
	}

	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	OutPatchedLightweightEntries = 0;

	for (const TCHAR* BuildClassPath : BuildClassPaths)
	{
		UClass* BuildClass = LoadClass<UObject>(nullptr, BuildClassPath);
		AFGBuildable* BuildCDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(BuildCDO))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(BuildCDO);

		UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData();
		if (!IsValid(DataObj) || !InstancesProp)
		{
			continue;
		}
		TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj);
		if (!InstancesPtr)
		{
			continue;
		}
		for (FInstanceData& Entry : *InstancesPtr)
		{
			if (!Entry.StaticMesh)
			{
				continue;
			}
			if (MeshNamePredicate(Entry.StaticMesh->GetName()))
			{
				if (PatchStaticMeshSlot0(Entry.StaticMesh))
				{
					++OutPatchedStaticMeshes;
				}
				Entry.OverridenMaterials.Reset();
				Entry.OverridenMaterials.Add(CustomMat);
				++OutPatchedLightweightEntries;
			}
		}
	}

	return OutPatchedStaticMeshes > 0 || OutPatchedLightweightEntries > 0;
}

bool FFantisVisualPatcher::ApplyFoundationMaterialOverrides()
{
	static const TCHAR* FicsitMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x1_01.SM_Foundation_FicsitSet_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x2_01.SM_Foundation_FicsitSet_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x4_01.SM_Foundation_FicsitSet_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x1_01.SM_Foundation_FicsitSet_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x2_01.SM_Foundation_FicsitSet_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x4_01.SM_Foundation_FicsitSet_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x1_01.SM_Foundation_FicsitSet_Ramp_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x2_01.SM_Foundation_FicsitSet_Ramp_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x4_01.SM_Foundation_FicsitSet_Ramp_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x1_01.SM_Foundation_FicsitSet_RampCorner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x2_01.SM_Foundation_FicsitSet_RampCorner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x4_01.SM_Foundation_FicsitSet_RampCorner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x1_01.SM_Foundation_FicsitSet_Stair_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x2_01.SM_Foundation_FicsitSet_Stair_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x4_01.SM_Foundation_FicsitSet_Stair_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_01.SM_QuarterPipe_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_InCorner_01.SM_QuarterPipe_InCorner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_OutCorner_01.SM_QuarterPipe_OutCorner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x1.SM_QuarterPipeMiddle_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x2.SM_QuarterPipeMiddle_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x4.SM_QuarterPipeMiddle_Ficsit_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x1.SM_QuarterPipeMiddleInCorner_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x2.SM_QuarterPipeMiddleInCorner_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x4.SM_QuarterPipeMiddleInCorner_Ficsit_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x1.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x2.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x4.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x4"),
	};

	static const TCHAR* FicsitBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x1_01.Build_Foundation_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x2_01.Build_Foundation_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x4_01.Build_Foundation_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x1_01.Build_Ramp_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x2_01.Build_Ramp_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x4_01.Build_Ramp_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampDouble_8x1.Build_RampDouble_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampDouble.Build_RampDouble_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x8x8.Build_Ramp_8x8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1.Build_RampInverted_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_01.Build_RampInverted_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x4_Inverted_01.Build_Ramp_8x4_Inverted_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x1_01.Build_Ramp_Diagonal_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x1_02.Build_Ramp_Diagonal_8x1_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x2_01.Build_Ramp_Diagonal_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x2_02.Build_Ramp_Diagonal_8x2_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x4_01.Build_Ramp_Diagonal_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x4_02.Build_Ramp_Diagonal_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1_Corner_01.Build_RampInverted_8x1_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1_Corner_02.Build_RampInverted_8x1_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_Corner_01.Build_RampInverted_8x2_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_Corner_02.Build_RampInverted_8x2_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x4_Corner_01.Build_RampInverted_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x4_Corner_02.Build_RampInverted_8x4_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipe.Build_QuarterPipe_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipe_02.Build_QuarterPipe_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipeCorner_01.Build_QuarterPipeCorner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipeCorner_04.Build_QuarterPipeCorner_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x1.Build_QuarterPipeMiddle_Ficsit_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x2.Build_QuarterPipeMiddle_Ficsit_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x4.Build_QuarterPipeMiddle_Ficsit_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x1.Build_QuarterPipeMiddleInCorner_Ficsit_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x2.Build_QuarterPipeMiddleInCorner_Ficsit_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x4.Build_QuarterPipeMiddleInCorner_Ficsit_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x1.Build_QuarterPipeMiddleOutCorner_Ficsit_4x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x2.Build_QuarterPipeMiddleOutCorner_Ficsit_4x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x4.Build_QuarterPipeMiddleOutCorner_Ficsit_4x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x1_01.Build_Stair_FicsitSet_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x2_01.Build_Stair_FicsitSet_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x4_01.Build_Stair_FicsitSet_8x4_01_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_TimberFoundation.M_FF_TimberFoundation"),
		MakeArrayView(FicsitMeshPaths),
		MakeArrayView(FicsitBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_Foundation_FicsitSet"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_QuarterPipe"), ESearchCase::IgnoreCase);
		},
		TEXT("TimberFicsitFoundations"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString FoundSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"));
	const FString FoundBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"));
	const FString RampSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberRamp_256.T_Icon_TimberRamp_256"));
	const FString RampBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberRamp_512.T_Icon_TimberRamp_512"));

	static const TCHAR* FoundationIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Default.MaterialDesc_Foundation_Default_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x1_01.Desc_Foundation_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x2_01.Desc_Foundation_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x4_01.Desc_Foundation_8x4_01_C"),
	};
	for (const TCHAR* DescPath : FoundationIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, FoundSmall, FoundBig, TEXT("TimberFicsitFoundations")))
		{
			++IconsPatched;
		}
	}

	static const TCHAR* RampIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x1_01.Desc_Ramp_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x2_01.Desc_Ramp_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x4_01.Desc_Ramp_8x4_01_C"),
	};
	for (const TCHAR* DescPath : RampIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, RampSmall, RampBig, TEXT("TimberFicsitRamps")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[TimberFicsitFoundations]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyWallMaterialOverrides()
{
	static const TCHAR* WallOrangeMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x1_01.SM_WallSet_Orange_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x2_Tris_01.SM_WallSet_Orange_8x2_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4.SM_WallSet_Orange_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4_Corner_01.SM_WallSet_Orange_8x4_Corner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4_Tris_01.SM_WallSet_Orange_8x4_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x8_Corner_01.SM_WallSet_Orange_8x8_Corner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x8_Tris_01.SM_WallSet_Orange_8x8_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x4.SM_WallSet_Orange_Angular_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x4_Inwards.SM_WallSet_Orange_Angular_8x4_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x8.SM_WallSet_Orange_Angular_8x8"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x8_Inwards.SM_WallSet_Orange_Angular_8x8_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CDoor_8x4.SM_WallSet_Orange_CDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole1_8x4_01.SM_WallSet_Orange_CHole1_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole2_8x4.SM_WallSet_Orange_CHole2_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole3_8x4.SM_WallSet_Orange_CHole3_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Gate_8x4.SM_WallSet_Orange_Gate_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_SDoor_8x4.SM_WallSet_Orange_SDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Window_8x4_01.SM_WallSet_Orange_Window_8x4_01"),
	};

	static const TCHAR* WallBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_8x4_01.Build_Wall_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_01.Build_Wall_Conveyor_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_02.Build_Wall_Conveyor_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_03.Build_Wall_Conveyor_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_04.Build_Wall_Conveyor_8x4_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_01.Build_Wall_Door_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_03.Build_Wall_Door_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Frame_01.Build_Wall_Frame_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Gate_8x4_01.Build_Wall_Gate_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_01.Build_Wall_Window_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_02.Build_Wall_Window_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_03.Build_Wall_Window_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_04.Build_Wall_Window_8x4_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_05.Build_Wall_Window_8x4_05_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_06.Build_Wall_Window_8x4_06_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_07.Build_Wall_Window_8x4_07_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_01.Build_Wall_Window_Thin_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_02.Build_Wall_Window_Thin_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x1.Build_Wall_Orange_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x4_Corner_01.Build_Wall_Orange_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x4_Corner_02.Build_Wall_Orange_8x4_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x8_Corner_01.Build_Wall_Orange_8x8_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x8_Corner_02.Build_Wall_Orange_8x8_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Angular_8x4.Build_Wall_Orange_Angular_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Angular_8x8.Build_Wall_Orange_Angular_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x1.Build_Wall_Orange_FlipTris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x2.Build_Wall_Orange_FlipTris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x4.Build_Wall_Orange_FlipTris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x8.Build_Wall_Orange_FlipTris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x1.Build_Wall_Orange_Tris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x2.Build_Wall_Orange_Tris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x4.Build_Wall_Orange_Tris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x8.Build_Wall_Orange_Tris_8x8_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_TimberWall.M_FF_TimberWall"),
		MakeArrayView(WallOrangeMeshPaths),
		MakeArrayView(WallBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_WallSet_Orange"), ESearchCase::IgnoreCase);
		},
		TEXT("TimberFicsitWalls"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString WallSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_256.T_Icon_TimberWall_256"));
	const FString WallBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"));
	static const TCHAR* WallIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Orange.MaterialDesc_Wall_Orange_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_8x4_01.Desc_Wall_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Desc_Wall_Orange_8x1.Desc_Wall_Orange_8x1_C"),
	};
	for (const TCHAR* DescPath : WallIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, WallSmall, WallBig, TEXT("TimberFicsitWalls")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[TimberFicsitWalls]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyDressedStoneFoundationOverrides()
{
	static const TCHAR* ConcreteMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcaveConcreteFoundation_8x1_01.SM_ConcaveConcreteFoundation_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Convex_8x4_01.SM_ConcreteFoundation_Convex_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x1_01.SM_ConcreteFoundation_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x2_01.SM_ConcreteFoundation_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x4_01.SM_ConcreteFoundation_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe.SM_ConcreteQuarterPipe"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x1.SM_ConcreteQuarterPipeMiddle_CornerInner_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x2.SM_ConcreteQuarterPipeMiddle_CornerInner_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x4.SM_ConcreteQuarterPipeMiddle_CornerInner_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x1.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x2.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x4.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x1.SM_ConcreteQuarterPipeStraight_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x2.SM_ConcreteQuarterPipeStraight_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x4.SM_ConcreteQuarterPipeStraight_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe_CornerInner.SM_ConcreteQuarterPipe_CornerInner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe_CornerOuter.SM_ConcreteQuarterPipe_CornerOuter"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x1_01.SM_ConcreteRamp_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x2_01.SM_ConcreteRamp_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x4_01.SM_ConcreteRamp_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x1_01.SM_ConcreteRamp_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x2_01.SM_ConcreteRamp_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x4_01.SM_ConcreteRamp_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x1.SM_Foundation_Concrete_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x2.SM_Foundation_Concrete_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x4.SM_Foundation_Concrete_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x1_01.SM_ConcreteStair_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x2_01.SM_ConcreteStair_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x4_01.SM_ConcreteStair_8x4_01"),
	};

	static const TCHAR* ConcreteBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_ConcreteConcaveRoundFoundation_8x1.Build_ConcreteConcaveRoundFoundation_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipeInCorner_Concrete_8x4.Build_DownQuarterPipeInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipeOutCorner_Concrete_8x4.Build_DownQuarterPipeOutCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipe_Concrete_8x4.Build_DownQuarterPipe_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x1.Build_Foundation_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x2.Build_Foundation_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x4.Build_Foundation_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x1.Build_InvertedRamp_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x2.Build_InvertedRamp_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x4.Build_InvertedRamp_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x1.Build_InvertedRamp_DCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x2.Build_InvertedRamp_DCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x4.Build_InvertedRamp_DCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x1.Build_InvertedRamp_UCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x2.Build_InvertedRamp_UCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x4.Build_InvertedRamp_UCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Inverted_ConcreteFoundation_Convex_8x4.Build_Inverted_ConcreteFoundation_Convex_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeInCorner_Concrete_8x4.Build_QuarterPipeInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x1.Build_QuarterPipeMiddleInCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x2.Build_QuarterPipeMiddleInCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x4.Build_QuarterPipeMiddleInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x1.Build_QuarterPipeMiddleOutCorner_Concrete_4x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x2.Build_QuarterPipeMiddleOutCorner_Concrete_4x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x4.Build_QuarterPipeMiddleOutCorner_Concrete_4x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x1.Build_QuarterPipeMiddle_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x2.Build_QuarterPipeMiddle_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x4.Build_QuarterPipeMiddle_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeOutCorner_Concrete_8x4.Build_QuarterPipeOutCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipe_Concrete_8x4.Build_QuarterPipe_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x1.Build_RampDouble_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x2.Build_RampDouble_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x4.Build_RampDouble_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x1.Build_Ramp_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x2.Build_Ramp_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x4.Build_Ramp_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x1.Build_Ramp_DownCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x2.Build_Ramp_DownCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x4.Build_Ramp_DownCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x1.Build_Ramp_UpCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x2.Build_Ramp_UpCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x4.Build_Ramp_UpCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x1.Build_Stair_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x2.Build_Stair_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x4.Build_Stair_Concrete_8x4_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_DressedStoneFoundation.M_FF_DressedStoneFoundation"),
		MakeArrayView(ConcreteMeshPaths),
		MakeArrayView(ConcreteBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase);
		},
		TEXT("DressedStoneFoundations"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString StoneSmall(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"));
	const FString StoneBig(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"));
	static const TCHAR* StoneFoundationIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Concrete.MaterialDesc_Foundation_Concrete_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x1.Desc_Foundation_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x2.Desc_Foundation_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x4.Desc_Foundation_Concrete_8x4_C"),
	};
	for (const TCHAR* DescPath : StoneFoundationIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, StoneSmall, StoneBig, TEXT("DressedStoneFoundations")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[DressedStoneFoundations]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyDressedStoneWallOverrides()
{
	static const TCHAR* ConcreteWallMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x2_Tris.SM_WallSetConcrete_8x2_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x4_Tris.SM_WallSetConcrete_8x4_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x8_Tris.SM_WallSetConcrete_8x8_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x4.SM_WallSet_Concrete_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x4_Corner.SM_WallSet_Concrete_8x4_Corner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x8_Corner.SM_WallSet_Concrete_8x8_Corner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x4.SM_WallSet_Concrete_Angular_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x4_Inwards.SM_WallSet_Concrete_Angular_8x4_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x8.SM_WallSet_Concrete_Angular_8x8"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x8_Inwards.SM_WallSet_Concrete_Angular_8x8_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CDoor_8x4.SM_WallSet_Concrete_CDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole1_8x4_01.SM_WallSet_Concrete_CHole1_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole2_8x4_01.SM_WallSet_Concrete_CHole2_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole3_8x4_01.SM_WallSet_Concrete_CHole3_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Gate_8x4.SM_WallSet_Concrete_Gate_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_SDoor_8x4_01.SM_WallSet_Concrete_SDoor_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Window_8x4_01.SM_WallSet_Concrete_Window_8x4_01"),
	};

	static const TCHAR* ConcreteWallBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4.Build_Wall_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_01.Build_Wall_Concrete_8x4_ConveyorHole_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_02.Build_Wall_Concrete_8x4_ConveyorHole_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_03.Build_Wall_Concrete_8x4_ConveyorHole_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Corner_01.Build_Wall_Concrete_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Corner_2.Build_Wall_Concrete_8x4_Corner_2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_01.Build_Wall_Concrete_8x4_Window_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_02.Build_Wall_Concrete_8x4_Window_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_03.Build_Wall_Concrete_8x4_Window_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_04.Build_Wall_Concrete_8x4_Window_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x8_Corner_01.Build_Wall_Concrete_8x8_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x8_Corner_2.Build_Wall_Concrete_8x8_Corner_2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Angular_8x4.Build_Wall_Concrete_Angular_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Angular_8x8.Build_Wall_Concrete_Angular_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_CDoor_8x4.Build_Wall_Concrete_CDoor_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x1.Build_Wall_Concrete_FlipTris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x2.Build_Wall_Concrete_FlipTris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x4.Build_Wall_Concrete_FlipTris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x8.Build_Wall_Concrete_FlipTris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Gate_8x4.Build_Wall_Concrete_Gate_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_SDoor_8x4.Build_Wall_Concrete_SDoor_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x1.Build_Wall_Concrete_Tris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x2.Build_Wall_Concrete_Tris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x4.Build_Wall_Concrete_Tris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x8.Build_Wall_Concrete_Tris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Curved_8x8.Build_Wall_Concrete_Tris_Curved_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Glass_8x8.Build_Wall_Concrete_Tris_Glass_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Inverted_Concrete_Tris_Curved_8x8.Build_Wall_Inverted_Concrete_Tris_Curved_8x8_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_DressedStoneWall.M_FF_DressedStoneWall"),
		MakeArrayView(ConcreteWallMeshPaths),
		MakeArrayView(ConcreteWallBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_WallSet"), ESearchCase::IgnoreCase)
				&& MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase)
				&& !MeshName.Equals(TEXT("SM_WallSetConcrete_8x1_01"), ESearchCase::IgnoreCase);
		},
		TEXT("DressedStoneWalls"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString WallSmall(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"));
	const FString WallBig(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"));
	static const TCHAR* StoneWallIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Concrete.MaterialDesc_Wall_Concrete_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4.Desc_Wall_Concrete_8x4_C"),
	};
	for (const TCHAR* DescPath : StoneWallIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, WallSmall, WallBig, TEXT("DressedStoneWalls")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[DressedStoneWalls]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplySpirePhaseVisualCaches()
{
	UStaticMesh* Phase1Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireOfAscension_Phase1.SM_FF_SpireOfAscension_Phase1"),
		GCachedSpirePhase1Mesh,
		TEXT("SpirePhase1"));
	UStaticMesh* Phase2Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_SpireOfAscension_Phase2.SM_FF_SpireOfAscension_Phase2"),
		GCachedSpirePhase2Mesh,
		TEXT("SpirePhase2"));
	UStaticMesh* Phase3Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireOfAscension_Phase3.SM_FF_SpireOfAscension_Phase3"),
		GCachedSpirePhase3Mesh,
		TEXT("SpirePhase3"));

	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP2_AstrolabeRing.SM_FF_SpireP2_AstrolabeRing"),
		GCachedSpireP2AstrolabeMesh,
		TEXT("SpireP2AstrolabeRing"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_FloatingButtresses.SM_FF_SpireP3_FloatingButtresses"),
		GCachedSpireP3ButtressesMesh,
		TEXT("SpireP3FloatingButtresses"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_AstrolabeOuter.SM_FF_SpireP3_AstrolabeOuter"),
		GCachedSpireP3AstrolabeOuterMesh,
		TEXT("SpireP3AstrolabeOuter"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_AstrolabeInner.SM_FF_SpireP3_AstrolabeInner"),
		GCachedSpireP3AstrolabeInnerMesh,
		TEXT("SpireP3AstrolabeInner"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_ArcaneBeacons.SM_FF_SpireP3_ArcaneBeacons"),
		GCachedSpireP3BeaconsMesh,
		TEXT("SpireP3ArcaneBeacons"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkGrandAssembler_Cams.SM_FF_ClockworkGrandAssembler_Cams"),
		GCachedGrandAssemblerCamsMesh,
		TEXT("GrandAssemblerCams"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DeepCoreDrill_Bit.SM_FF_DeepCoreDrill_Bit"),
		GCachedDeepCoreDrillBitMesh,
		TEXT("DeepCoreDrillBit"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_AetherCapacitor_Rotor.SM_FF_AetherCapacitor_Rotor"),
		GCachedAetherCapacitorRotorMesh,
		TEXT("AetherCapacitorRotor"));

	return IsValid(Phase1Mesh) && IsValid(Phase2Mesh) && IsValid(Phase3Mesh);
}

bool FFantisVisualPatcher::ApplySpirePhaseVisual(AFGBuildableSpaceElevator* Elevator, const UFGGamePhase* CurrentPhase)
{
	if (!IsValid(Elevator) || IsRunningDedicatedServer())
	{
		return false;
	}

	if (!GCachedSpirePhase1Mesh.IsValid() || !GCachedSpirePhase2Mesh.IsValid() || !GCachedSpirePhase3Mesh.IsValid())
	{
		ApplySpirePhaseVisualCaches();
	}

	const uint8 VisualPhase = CurrentPhase
		? FantisFactoryCore::ComputeSpireVisualPhase(CurrentPhase->mLastTierOfPhase)
		: 1;
	UStaticMesh* TargetMesh = GCachedSpirePhase1Mesh.Get();
	if (VisualPhase >= 3 && GCachedSpirePhase3Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase3Mesh.Get();
	}
	else if (VisualPhase >= 2 && GCachedSpirePhase2Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase2Mesh.Get();
	}
	if (!IsValid(TargetMesh))
	{
		return false;
	}

	bool bSwapped = false;
	TArray<UStaticMeshComponent*> MeshComponents;
	Elevator->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		if (SMC->GetName().StartsWith(TEXT("FF_SpireAnim_"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		const UStaticMesh* CurMesh = SMC->GetStaticMesh();
		const FString CurName = CurMesh ? CurMesh->GetName() : FString();
		if (CurMesh == TargetMesh)
		{
			SMC->EmptyOverrideMaterials();
			continue;
		}
		if (CurName.Equals(TEXT("SpaceElevator"), ESearchCase::IgnoreCase)
			|| CurName.StartsWith(TEXT("SM_FF_SpireOfAscension_Phase"), ESearchCase::IgnoreCase))
		{
			SMC->SetStaticMesh(TargetMesh);
			SMC->EmptyOverrideMaterials();
			SMC->MarkRenderStateDirty();
			if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
			{
				Proxy->mBlockColoring = true;
				Proxy->mBlockBuildableCustomizationUpdates = true;
			}
			bSwapped = true;
		}
	}

	// Synchronize live animated orbital & levitating Spire sub-meshes
	if (VisualPhase <= 1)
	{
		DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_"));
	}
	else if (VisualPhase == 2)
	{
		DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P3"));
		AttachOrSyncAnimatedComponent(
			Elevator,
			FName(TEXT("FF_SpireAnim_P2Halo")),
			GCachedSpireP2AstrolabeMesh.Get(),
			FVector(0.0, 0.0, 3280.0),
			EAnimatedVisualKind::SpireP2Halo);
	}
	else
	{
		DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P2"));
		AttachOrSyncAnimatedComponent(
			Elevator,
			FName(TEXT("FF_SpireAnim_P3Buttresses")),
			GCachedSpireP3ButtressesMesh.Get(),
			FVector(0.0, 0.0, 3100.0),
			EAnimatedVisualKind::SpireP3Buttresses);
		AttachOrSyncAnimatedComponent(
			Elevator,
			FName(TEXT("FF_SpireAnim_P3AstroOuter")),
			GCachedSpireP3AstrolabeOuterMesh.Get(),
			FVector(0.0, 0.0, 4600.0),
			EAnimatedVisualKind::SpireP3AstroOuter);
		AttachOrSyncAnimatedComponent(
			Elevator,
			FName(TEXT("FF_SpireAnim_P3AstroInner")),
			GCachedSpireP3AstrolabeInnerMesh.Get(),
			FVector(0.0, 0.0, 4600.0),
			EAnimatedVisualKind::SpireP3AstroInner);
		AttachOrSyncAnimatedComponent(
			Elevator,
			FName(TEXT("FF_SpireAnim_P3Beacons")),
			GCachedSpireP3BeaconsMesh.Get(),
			FVector(0.0, 0.0, 5850.0),
			EAnimatedVisualKind::SpireP3Beacons);
	}

	if (bSwapped)
	{
		const TCHAR* PhaseLabel = (VisualPhase >= 3)
			? TEXT("Phase 3 Clockwork Citadel & Arcane Beacons")
			: ((VisualPhase == 2) ? TEXT("Phase 2 Dark Stone Keep & Astrolabe") : TEXT("Phase 1 Scaffolding"));
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisVisualPatcher: Updated Spire of Ascension visual to %s (mLastTierOfPhase=%d)."),
			PhaseLabel,
			CurrentPhase ? CurrentPhase->mLastTierOfPhase : -1);
	}
	return bSwapped;
}

void FFantisVisualPatcher::RefreshSpirePhaseVisuals(AFGGamePhaseManager* Manager)
{
	if (!IsValid(Manager) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	UWorld* World = Manager->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	const UFGGamePhase* CurrentPhase = Manager->GetCurrentGamePhase();
	for (TActorIterator<AFGBuildableSpaceElevator> It(World); It; ++It)
	{
		ApplySpirePhaseVisual(*It, CurrentPhase);
	}
}

bool FFantisVisualPatcher::ApplyFactoryLegsSettingsOverride()
{
	UStaticMesh* StoneLegMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"));
	UStaticMesh* StoneFootMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"));
	if (!IsValid(StoneLegMesh) || !IsValid(StoneFootMesh))
	{
		UE_LOG(LogFantisFactory, Warning,
			TEXT("FFantisVisualPatcher[FactoryLegsSettings]: Failed to load stone leg/foot meshes (Leg=%s, Foot=%s)."),
			StoneLegMesh ? TEXT("OK") : TEXT("NULL"), StoneFootMesh ? TEXT("OK") : TEXT("NULL"));
		return false;
	}

	auto KeepStaticMeshWithMaterials = [](UStaticMesh* Mesh)
	{
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	};
	KeepStaticMeshWithMaterials(StoneLegMesh);
	KeepStaticMeshWithMaterials(StoneFootMesh);

	int32 PatchedTargets = 0;
	auto ApplyToSettingsObj = [&](UFGFactorySettings* SettingsObj)
	{
		if (!IsValid(SettingsObj))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(SettingsObj);
		bool bChanged = false;
		if (SettingsObj->mLegMesh != StoneLegMesh)
		{
			SettingsObj->mLegMesh = StoneLegMesh;
			bChanged = true;
		}
		if (SettingsObj->mFootMesh != StoneFootMesh)
		{
			SettingsObj->mFootMesh = StoneFootMesh;
			bChanged = true;
		}
		if (bChanged)
		{
			++PatchedTargets;
		}
	};

	ApplyToSettingsObj(UFGFactorySettings::Get());

	if (UClass* BpSettingsClass = LoadClass<UObject>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/BP_FactorySettings.BP_FactorySettings_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(BpSettingsClass);
		ApplyToSettingsObj(Cast<UFGFactorySettings>(BpSettingsClass->GetDefaultObject()));
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[FactoryLegsSettings]: Patched %d FactorySettings objects with SM_FF_StoneFactoryLeg / SM_FF_StoneFactoryFoot."),
		PatchedTargets);
	return PatchedTargets > 0;
}

bool FFantisVisualPatcher::PatchFactoryLegsComponent(UFGFactoryLegsComponent* LegsComp, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(LegsComp))
	{
		return false;
	}

	bool bModified = false;
	if (Resolved.ReplacementLegMesh.IsValid() && LegsComp->mLegMeshOverride != Resolved.ReplacementLegMesh.Get())
	{
		LegsComp->mLegMeshOverride = Resolved.ReplacementLegMesh.Get();
		bModified = true;
	}
	if (Resolved.ReplacementFootMesh.IsValid() && LegsComp->mFootMeshOverride != Resolved.ReplacementFootMesh.Get())
	{
		LegsComp->mFootMeshOverride = Resolved.ReplacementFootMesh.Get();
		bModified = true;
	}
	return bModified;
}

void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!Cast<AFGBuildableCalendar>(Buildable))
	{
		const FString BuildableClassName = Buildable->GetClass()->GetName();
		bool bIsHubMiniGame = BuildableClassName.Contains(TEXT("TetrominoGame"), ESearchCase::IgnoreCase)
			|| BuildableClassName.Contains(TEXT("MiniGame"), ESearchCase::IgnoreCase);
		if (!bIsHubMiniGame)
		{
			if (AFGEventSubsystem* EventSub = AFGEventSubsystem::Get(Buildable->GetWorld()))
			{
				if (UClass* MiniGameClass = EventSub->GetHubMiniGameClassForCurrentEvent())
				{
					bIsHubMiniGame = Buildable->IsA(MiniGameClass);
				}
			}
		}
		if (bIsHubMiniGame)
		{
			TArray<UPrimitiveComponent*> MiniPrims;
			Buildable->GetComponents<UPrimitiveComponent>(MiniPrims);
			for (UPrimitiveComponent* MiniPrim : MiniPrims)
			{
				HideHubSciFiPrimitive(MiniPrim);
			}
			Buildable->SetActorHiddenInGame(true);
			Buildable->SetActorEnableCollision(false);
			return;
		}
	}

	const FFantisResolvedOverride* Resolved = GRuntimeOverridesByClass.Find(Buildable->GetClass());
	if (!Resolved || !Resolved->ReplacementMesh.IsValid())
	{
		return;
	}

	if (Resolved->bPatchConveyorBeltSplineMesh)
	{
		if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(Buildable))
		{
			Belt->mMesh = Resolved->ReplacementMesh.Get();
			Belt->mMeshLength = 200.0f;
		}
	}

	if (Resolved->bPatchPipelineSplineMesh)
	{
		if (AFGBuildablePipeBase* Pipe = Cast<AFGBuildablePipeBase>(Buildable))
		{
			Pipe->mMesh = Resolved->ReplacementMesh.Get();
		}
	}

	if (Resolved->ReplacementPipeSupportHeadMesh.IsValid())
	{
		if (AFGBuildablePolePipe* PipePole = Cast<AFGBuildablePolePipe>(Buildable))
		{
			PipePole->mSupportMeshInstanceData.StaticMesh = Resolved->ReplacementPipeSupportHeadMesh.Get();
		}
	}

	if (Resolved->bPatchConveyorLiftMeshes)
	{
		if (AFGBuildableConveyorLift* Lift = Cast<AFGBuildableConveyorLift>(Buildable))
		{
			PatchConveyorLiftMeshes(Lift, *Resolved);
		}
	}

	if (Resolved->bPatchTradingPostStages)
	{
		PatchTradingPostStages(Buildable, Resolved->ReplacementMesh.Get());
		SuppressTradingPostSciFiProps(Buildable);
	}

	if (Resolved->ReplacementLegMesh.IsValid() || Resolved->ReplacementFootMesh.IsValid())
	{
		TArray<UFGFactoryLegsComponent*> LegsComponents;
		Buildable->GetComponents<UFGFactoryLegsComponent>(LegsComponents);
		for (UFGFactoryLegsComponent* LegsComp : LegsComponents)
		{
			PatchFactoryLegsComponent(LegsComp, *Resolved);
		}
	}

	if (Resolved->bVerifyLadderOverlap)
	{
		if (Resolved->Id == FName(TEXT("Stage2_Ladder")) && Resolved->ReplacementMesh.IsValid())
		{
			if (FObjectProperty* SegProp = FindFProperty<FObjectProperty>(Buildable->GetClass(), TEXT("mLadderSegmentMesh")))
			{
				SegProp->SetObjectPropertyValue_InContainer(Buildable, Resolved->ReplacementMesh.Get());
			}
		}
		TArray<UFGLadderComponent*> LadderComponents;
		Buildable->GetComponents<UFGLadderComponent>(LadderComponents);
		for (UFGLadderComponent* LadderComp : LadderComponents)
		{
			if (IsValid(LadderComp))
			{
				LadderComp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				LadderComp->SetGenerateOverlapEvents(true);
			}
		}
	}

	TArray<UStaticMeshComponent*> MeshComponents;
	Buildable->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		PatchStaticMeshComponent(SMC, *Resolved);
	}

	if (Resolved->HideVanillaMeshNames.Num() > 0 || Resolved->HideVanillaSkeletalMeshNames.Num() > 0)
	{
		TArray<USkeletalMeshComponent*> SkelComponents;
		Buildable->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp))
			{
				continue;
			}
			PatchSkeletalMeshComponent(SkelComp, *Resolved);
			if (Resolved->HideVanillaMeshNames.Num() > 0)
			{
				const bool bAttachedToVat = SkelComp->GetAttachParent() && SkelComp->GetAttachParent()->IsA<UFGVertexAnimatedMeshComponent>();
				const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
				const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
				const bool bIsWireSkelAsset = !SkelName.IsEmpty()
					&& (SkelName.Contains(TEXT("Cable"), ESearchCase::IgnoreCase) || SkelName.Contains(TEXT("Wire"), ESearchCase::IgnoreCase));
				if (bAttachedToVat || bIsWireSkelAsset)
				{
					HideAndClearWireSkelComponent(SkelComp);
				}
			}
		}
	}

	if (AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Buildable))
	{
		OnFactoryProductionEffectsStarted(Factory, false);
	}

	if (!Buildable->IsTemplate())
	{
		static const FName kGrandAssemblerId(TEXT("Stage4_ClockworkGrandAssembler"));
		static const FName kDeepCoreDrillId(TEXT("Stage4_DeepCoreDrill"));
		static const FName kAetherCapacitorId(TEXT("Stage4_AetherCapacitor"));
		if (Resolved->Id == kGrandAssemblerId || Resolved->Id == kDeepCoreDrillId || Resolved->Id == kAetherCapacitorId)
		{
			if (!GCachedGrandAssemblerCamsMesh.IsValid() || !GCachedDeepCoreDrillBitMesh.IsValid() || !GCachedAetherCapacitorRotorMesh.IsValid())
			{
				ApplySpirePhaseVisualCaches();
			}
			if (Resolved->Id == kGrandAssemblerId)
			{
				AttachOrSyncAnimatedComponent(
					Buildable,
					FName(TEXT("FF_Anim_GrandAssemblerCams")),
					GCachedGrandAssemblerCamsMesh.Get(),
					FVector(0.0, 0.0, 740.0),
					EAnimatedVisualKind::GrandAssemblerCams);
			}
			else if (Resolved->Id == kDeepCoreDrillId)
			{
				AttachOrSyncAnimatedComponent(
					Buildable,
					FName(TEXT("FF_Anim_DeepCoreDrillBit")),
					GCachedDeepCoreDrillBitMesh.Get(),
					FVector(0.0, 0.0, 260.0),
					EAnimatedVisualKind::DeepCoreDrillBit);
			}
			else if (Resolved->Id == kAetherCapacitorId)
			{
				AttachOrSyncAnimatedComponent(
					Buildable,
					FName(TEXT("FF_Anim_AetherCapacitorRotor")),
					GCachedAetherCapacitorRotorMesh.Get(),
					FVector(0.0, 0.0, 560.0),
					EAnimatedVisualKind::AetherCapacitorRotor);
			}
		}
	}

	PatchBlueprintDesignerMeshes(Buildable, *Resolved);

	if (AFGBuildableSpaceElevator* Elevator = Cast<AFGBuildableSpaceElevator>(Buildable))
	{
		if (AFGGamePhaseManager* PhaseMgr = AFGGamePhaseManager::Get(Elevator->GetWorld()))
		{
			ApplySpirePhaseVisual(Elevator, PhaseMgr->GetCurrentGamePhase());
		}
	}
}

bool FFantisVisualPatcher::ApplyEquipmentVisualCaches()
{
	auto LoadKeepEquipmentMesh = [](const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache) -> UStaticMesh*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load equipment mesh '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		OutCache = Loaded;
		return Loaded;
	};

	UStaticMesh* StaffMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_ArchitectsStaff.SM_FF_ArchitectsStaff"),
		GCachedArchitectsStaffMesh);
	UStaticMesh* WardingRodMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_WardingRod.SM_FF_WardingRod"),
		GCachedWardingRodMesh);
	UStaticMesh* DredgeMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_HandDredgeRig.SM_FF_HandDredgeRig"),
		GCachedHandDredgeRigMesh);
	// Hand-held (first/third person) Portable Miner uses the smaller item-scale rig; optional, never blocks the cache flag.
	LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Items/SM_FF_HandDredgeRig_Item.SM_FF_HandDredgeRig_Item"),
		GCachedHandDredgeRigItemMesh);
	return IsValid(StaffMesh) && IsValid(WardingRodMesh) && IsValid(DredgeMesh);
}

void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun* BuildGun, bool bEnsureReplacementVisible)
{
	if (!IsValid(BuildGun) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedArchitectsStaffMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* StaffMesh = GCachedArchitectsStaffMesh.Get();
	if (!IsValid(StaffMesh))
	{
		return;
	}

	const FName StaffTag(TEXT("FF_ArchitectsStaffMesh"));

	TArray<USkeletalMeshComponent*> SkelComponents;
	BuildGun->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();

		if (SkelName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
			continue;
		}

		if (SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("BuildGun_Skl"), ESearchCase::IgnoreCase))
		{
			ReplaceWeaponSkelWithStaticMesh(
				BuildGun,
				SkelComp,
				FName(TEXT("handle")),
				StaffTag,
				StaffMesh,
				bEnsureReplacementVisible);
		}
	}

	// Hide vanilla BuildGun floating hologram screen meshes (HoloFP / Holo3P) across Build & Dismantle states
	TArray<UStaticMeshComponent*> StaticComponents;
	BuildGun->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC) || SMC->ComponentTags.Contains(StaffTag))
		{
			continue;
		}
		const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
		const FString CompName = SMC->GetName();
		const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
		if (CompName.Contains(TEXT("Holo"), ESearchCase::IgnoreCase)
			|| StaticName.Contains(TEXT("BuildgunHolo"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SMC);
		}
	}
}

void FFantisVisualPatcher::PatchWardingRodVisuals(AFGEquipmentStunSpear* StunSpear, bool bEnsureReplacementVisible)
{
	if (!IsValid(StunSpear) || IsRunningDedicatedServer())
	{
		return;
	}

	// Filter strictly to Xeno-Zapper (Equip_ShockShank); never alter Xeno-Basher (Equip_StunSpear) or CandyCaneBasher.
	const bool bIsShockShankClass = StunSpear->GetClass()->GetName().Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase);

	if (!GCachedWardingRodMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* RodMesh = GCachedWardingRodMesh.Get();
	if (!IsValid(RodMesh))
	{
		return;
	}

	const FName RodTag(TEXT("FF_WardingRodMesh"));

	TArray<USkeletalMeshComponent*> SkelComponents;
	StunSpear->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();

		if (bIsShockShankClass
			|| SkelName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase))
		{
			ReplaceWeaponSkelWithStaticMesh(
				StunSpear,
				SkelComp,
				FName(TEXT("handle")),
				RodTag,
				RodMesh,
				bEnsureReplacementVisible);
		}
	}
}

void FFantisVisualPatcher::PatchHandheldPortableMiner(AFGPortableMinerDispenser* Dispenser, bool bEnsureReplacementVisible)
{
	if (!IsValid(Dispenser) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedHandDredgeRigItemMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* ItemMesh = GCachedHandDredgeRigItemMesh.Get();
	if (!IsValid(ItemMesh))
	{
		return;
	}

	// Tuning (component space of SK_1PportableMiner_01, cm): vanilla folded miner is centred at (30.4, 11.7, -18) and is ~75 cm tall,
	// so the item rig (origin at the base centre, 72 cm tall) sits with its base at z = -54.
	const FVector HeldOffsetCm(30.4f, 11.7f, -54.0f);
	const FRotator HeldRotation(0.0f, 0.0f, 0.0f);
	const FName PartTag(TEXT("FF_HandDredgeItemMesh"));

	TArray<USkeletalMeshComponent*> SkelComponents;
	Dispenser->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp) || SkelComp->GetName().Contains(TEXT("Hologram"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString AssetName = SkelAsset ? SkelAsset->GetName() : FString();
		if (!AssetName.Contains(TEXT("1PportableMiner"), ESearchCase::IgnoreCase) && !SkelComp->GetName().Equals(TEXT("PortableMiner")))
		{
			continue;
		}
		if (UStaticMeshComponent* Part = ReplaceWeaponSkelWithStaticMesh(Dispenser, SkelComp, FName(TEXT("base")), PartTag, ItemMesh, bEnsureReplacementVisible))
		{
			Part->SetRelativeTransform(FTransform(HeldRotation, HeldOffsetCm) * Part->GetRelativeTransform());
		}
	}
}

void FFantisVisualPatcher::OnPortableMinerBeginPlay(AFGPortableMiner* Miner)
{
	if (!IsValid(Miner) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedHandDredgeRigMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* DredgeMesh = GCachedHandDredgeRigMesh.Get();
	if (!IsValid(DredgeMesh))
	{
		return;
	}

	// Hide vanilla skeletal miner visuals while leaving collision/use boxes active for E-interact
	TArray<USkeletalMeshComponent*> SkelComponents;
	Miner->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		SkelComp->SetVisibility(false, false);
		SkelComp->SetHiddenInGame(true, false);
		SkelComp->SetCastShadow(false);
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Miner->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* Existing : StaticComponents)
	{
		if (IsValid(Existing)
			&& (Existing->GetFName() == FName(TEXT("FF_HandDredgeRigMesh"))
				|| Existing->ComponentTags.Contains(FName(TEXT("FF_HandDredgeRigMesh")))))
		{
			Existing->SetVisibility(true, false);
			Existing->SetHiddenInGame(false, false);
			return;
		}
	}

	USceneComponent* Root = Miner->GetRootComponent();
	if (!IsValid(Root))
	{
		return;
	}

	if (UStaticMeshComponent* DredgeSMC = NewObject<UStaticMeshComponent>(Miner, TEXT("FF_HandDredgeRigMesh")))
	{
		DredgeSMC->ComponentTags.AddUnique(FName(TEXT("FF_HandDredgeRigMesh")));
		DredgeSMC->SetStaticMesh(DredgeMesh);
		DredgeSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		DredgeSMC->SetGenerateOverlapEvents(false);
		DredgeSMC->SetupAttachment(Root);
		DredgeSMC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		DredgeSMC->SetRelativeScale3D(FVector::OneVector);
		DredgeSMC->RegisterComponent();
	}
}

bool FFantisVisualPatcher::ApplyVehicleVisualCaches()
{
	UStaticMesh* BodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Body.SM_FF_SteamCoach_Body"),
		GCachedSteamCoachBodyMesh,
		TEXT("vehicle"));
	UStaticMesh* WheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Wheel.SM_FF_SteamCoach_Wheel"),
		GCachedSteamCoachWheelMesh,
		TEXT("vehicle"));
	UStaticMesh* ProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Proxy.SM_FF_SteamCoach_Proxy"),
		GCachedSteamCoachProxyMesh,
		TEXT("vehicle"));

	if (IsValid(ProxyMesh))
	{
		if (UClass* ProxyClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/BP_Tractor_Proxy.BP_Tractor_Proxy_C")))
		{
			if (AFGWheeledVehicleProxyActor* ProxyCDO = Cast<AFGWheeledVehicleProxyActor>(ProxyClass->GetDefaultObject()))
			{
				if (UStaticMeshComponent* ProxySMC = ProxyCDO->GetStaticMeshComponent())
				{
					ProxySMC->SetStaticMesh(ProxyMesh);
					ProxySMC->EmptyOverrideMaterials();
				}
			}
		}
	}

	return IsValid(BodyMesh) && IsValid(WheelMesh) && IsValid(ProxyMesh);
}

void FFantisVisualPatcher::OnWheeledVehicleBeginPlay(AFGWheeledVehicle* Vehicle)
{
	if (!IsValid(Vehicle) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!Vehicle->GetClass()->GetName().Contains(TEXT("Tractor"), ESearchCase::IgnoreCase))
	{
		return;
	}
	Vehicle->mDisplayName = FText::FromString(TEXT("Steam Coach"));

	if (!GCachedSteamCoachBodyMesh.IsValid() || !GCachedSteamCoachWheelMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* BodyMesh = GCachedSteamCoachBodyMesh.Get();
	UStaticMesh* WheelMesh = GCachedSteamCoachWheelMesh.Get();
	USkeletalMeshComponent* VehicleMesh = Vehicle->GetMesh();
	if (!IsValid(BodyMesh) || !IsValid(WheelMesh) || !IsValid(VehicleMesh))
	{
		return;
	}

	// Keep skeletal pose/wheel bones ticking cleanly while hiding the vanilla mesh draw pass
	VehicleMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(VehicleMesh);

	TArray<USkeletalMeshComponent*> SkelComponents;
	Vehicle->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp) || SkelComp == VehicleMesh)
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (SkelName.Contains(TEXT("SK_Tractor"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
		}
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Vehicle->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC)
			|| SMC->GetName().StartsWith(TEXT("FF_SteamCoach"))
			|| SMC->ComponentTags.Contains(FName(TEXT("FF_SteamCoach_Body"))))
		{
			continue;
		}
		if (IsValid(SMC->GetStaticMesh()))
		{
			HideMeshRenderPassOnly(SMC);
		}
	}

	struct FCoachPartMount
	{
		FName BoneSocket;
		FName CompTag;
		UStaticMesh* Mesh;
	};
	const FCoachPartMount Mounts[] = {
		{ FName(TEXT("BodyJoint")),     FName(TEXT("FF_SteamCoach_Body")),     BodyMesh },
		{ FName(TEXT("wheel_front_l")), FName(TEXT("FF_SteamCoach_Wheel_FL")), WheelMesh },
		{ FName(TEXT("wheel_front_r")), FName(TEXT("FF_SteamCoach_Wheel_FR")), WheelMesh },
		{ FName(TEXT("wheel_back_l")),  FName(TEXT("FF_SteamCoach_Wheel_BL")), WheelMesh },
		{ FName(TEXT("wheel_back_r")),  FName(TEXT("FF_SteamCoach_Wheel_BR")), WheelMesh },
	};
	for (const FCoachPartMount& Mount : Mounts)
	{
		AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, Mount.BoneSocket, Mount.CompTag, Mount.Mesh);
	}
}

void FFantisVisualPatcher::OnWheeledVehicleProxyBeginPlay(AFGWheeledVehicleProxyActor* Proxy)
{
	if (!IsValid(Proxy) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!Proxy->GetClass()->GetName().Contains(TEXT("Tractor"), ESearchCase::IgnoreCase))
	{
		return;
	}
	if (!GCachedSteamCoachProxyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* ProxyMesh = GCachedSteamCoachProxyMesh.Get();
	UStaticMeshComponent* ProxySMC = Proxy->GetStaticMeshComponent();
	if (IsValid(ProxyMesh) && IsValid(ProxySMC))
	{
		ProxySMC->SetStaticMesh(ProxyMesh);
		ProxySMC->EmptyOverrideMaterials();
	}
}

void FFantisVisualPatcher::OnWheeledVehicleHologramBeginPlay(AFGWheeledVehicleHologram* Hologram)
{
	if (!IsValid(Hologram) || IsRunningDedicatedServer())
	{
		return;
	}

	bool bIsTractorHolo = Hologram->GetClass()->GetName().Contains(TEXT("Tractor"), ESearchCase::IgnoreCase);
	TArray<UMeshComponent*> VanillaMeshes;
	USceneComponent* TargetParent = Hologram->GetRootComponent();
	UMaterialInterface* HoloMat = nullptr;

	TArray<USkeletalMeshComponent*> SkelComponents;
	Hologram->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (bIsTractorHolo || SkelName.Contains(TEXT("SK_Tractor"), ESearchCase::IgnoreCase))
		{
			bIsTractorHolo = true;
			VanillaMeshes.Add(SkelComp);
			if (!IsValid(HoloMat))
			{
				HoloMat = SkelComp->GetMaterial(0);
			}
		}
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Hologram->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC) || SMC->GetName().StartsWith(TEXT("FF_SteamCoach")))
		{
			continue;
		}
		const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
		const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
		if (StaticName.Contains(TEXT("SM_Tractor"), ESearchCase::IgnoreCase)
			|| StaticName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase))
		{
			bIsTractorHolo = true;
			VanillaMeshes.Add(SMC);
			if (!IsValid(HoloMat))
			{
				HoloMat = SMC->GetMaterial(0);
			}
		}
	}

	if (!bIsTractorHolo)
	{
		return;
	}
	if (!GCachedSteamCoachProxyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* ProxyMesh = GCachedSteamCoachProxyMesh.Get();
	if (!IsValid(ProxyMesh) || !IsValid(TargetParent))
	{
		return;
	}

	for (UMeshComponent* VanillaComp : VanillaMeshes)
	{
		HideMeshRenderPassOnly(VanillaComp);
	}

	if (UStaticMeshComponent* HoloSMC = AttachOrRefreshVehicleStaticPart(
		Hologram,
		TargetParent,
		NAME_None,
		FName(TEXT("FF_SteamCoach_HoloMesh")),
		ProxyMesh))
	{
		if (IsValid(HoloMat))
		{
			const int32 NumMats = FMath::Max(HoloSMC->GetNumMaterials(), ProxyMesh->GetStaticMaterials().Num());
			for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
			{
				HoloSMC->SetMaterial(SlotIdx, HoloMat);
			}
		}
	}
}

namespace
{
UStaticMesh* SelectWreckDebrisMesh(const FString& VanillaMeshName)
{
	int32 Index = -1;
	if (VanillaMeshName.Contains(TEXT("01")) || VanillaMeshName.Contains(TEXT("05")))
	{
		Index = 0;
	}
	else if (VanillaMeshName.Contains(TEXT("02")) || VanillaMeshName.Contains(TEXT("06")))
	{
		Index = 1;
	}
	else if (VanillaMeshName.Contains(TEXT("03")) || VanillaMeshName.Contains(TEXT("07")))
	{
		Index = 2;
	}
	else if (VanillaMeshName.Contains(TEXT("04")) || VanillaMeshName.Contains(TEXT("08")))
	{
		Index = 3;
	}
	else
	{
		Index = static_cast<int32>(GetTypeHash(VanillaMeshName) % 4u);
	}
	return GCachedWreckDebrisMeshes[Index].Get();
}
} // namespace

void FFantisVisualPatcher::PatchStartingPodVisuals(AFGStartingPod* Pod, int32 RetryAttempt)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
	{
		return;
	}

	Pod->mDisplayName = FText::FromString(TEXT("Arrival Vessel"));

	// Warm amber lantern-gold tint for cabin & exterior pod lights
	TArray<ULightComponent*> Lights;
	Pod->GetComponents<ULightComponent>(Lights);
	for (ULightComponent* LightComp : Lights)
	{
		if (IsValid(LightComp))
		{
			LightComp->SetLightColor(FLinearColor(1.0f, 0.72f, 0.36f), true);
		}
	}

	if (!GCachedArrivalVesselBodyMesh.IsValid()
		|| !GCachedArrivalVesselDoorMesh.IsValid()
		|| !GCachedArrivalVesselScreenMesh.IsValid()
		|| !GCachedArrivalVesselSeatMesh.IsValid())
	{
		FFantisVisualPatcher::ApplyDropPodVisualCaches();
	}

	USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent;
	if (!IsValid(PodSkel))
	{
		return;
	}

	if (!IsValid(PodSkel->GetSkeletalMeshAsset()) && !Pod->mDropModSkeletalMesh.IsNull())
	{
		if (USkeletalMesh* LoadedSkel = Pod->mDropModSkeletalMesh.LoadSynchronous())
		{
			PodSkel->SetSkeletalMeshAsset(LoadedSkel);
		}
	}

	if (!IsValid(PodSkel->GetSkeletalMeshAsset()))
	{
		if (RetryAttempt < 30 && IsValid(Pod->GetWorld()))
		{
			const TWeakObjectPtr<AFGStartingPod> WeakPod(Pod);
			FTimerHandle RetryHandle;
			Pod->GetWorld()->GetTimerManager().SetTimer(
				RetryHandle,
				[WeakPod, NextAttempt = RetryAttempt + 1]()
				{
					if (AFGStartingPod* ResolvedPod = WeakPod.Get())
					{
						FFantisVisualPatcher::PatchStartingPodVisuals(ResolvedPod, NextAttempt);
					}
				},
				0.1f,
				false);
		}
		return;
	}

	// Capture live Cutscene_Video_Mat before hiding vanilla skeletal render passes
	UMaterialInterface* VideoMat = nullptr;
	const TArray<FName> SlotNames = PodSkel->GetMaterialSlotNames();
	const int32 NumPodMats = PodSkel->GetNumMaterials();
	for (int32 SlotIdx = 0; SlotIdx < NumPodMats; ++SlotIdx)
	{
		const FName SlotName = SlotNames.IsValidIndex(SlotIdx)
			? SlotNames[SlotIdx]
			: NAME_None;
		UMaterialInterface* CandidateMat = PodSkel->GetMaterial(SlotIdx);
		const FString SlotStr = SlotName.ToString();
		const FString MatStr = IsValid(CandidateMat) ? CandidateMat->GetName() : FString();
		if (SlotStr.Contains(TEXT("Cutscene_Video"), ESearchCase::IgnoreCase)
			|| SlotStr.Contains(TEXT("Video"), ESearchCase::IgnoreCase)
			|| MatStr.Contains(TEXT("Cutscene_Video"), ESearchCase::IgnoreCase)
			|| MatStr.Contains(TEXT("Video"), ESearchCase::IgnoreCase))
		{
			if (IsValid(CandidateMat))
			{
				FFantisFactoryModule::KeepAssetAlive(CandidateMat);
				VideoMat = CandidateMat;
				break;
			}
		}
	}

	// Keep bone animations & collision ticking cleanly while hiding vanilla render/depth passes
	PodSkel->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(PodSkel);

	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("droppodmoveable")),
		FName(TEXT("FF_ArrivalVessel_Body")),
		GCachedArrivalVesselBodyMesh.Get());
	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("door_04")),
		FName(TEXT("FF_ArrivalVessel_Door")),
		GCachedArrivalVesselDoorMesh.Get());
	UStaticMeshComponent* ScreenSMC = AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("screen_rotation")),
		FName(TEXT("FF_ArrivalVessel_Screen")),
		GCachedArrivalVesselScreenMesh.Get());
	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("droppod")),
		FName(TEXT("FF_ArrivalVessel_Seat")),
		GCachedArrivalVesselSeatMesh.Get());

	if (IsValid(ScreenSMC) && IsValid(VideoMat))
	{
		UStaticMesh* ScreenSM = ScreenSMC->GetStaticMesh();
		int32 VideoSlotIdx = INDEX_NONE;
		if (IsValid(ScreenSM))
		{
			const TArray<FStaticMaterial>& StaticMats = ScreenSM->GetStaticMaterials();
			for (int32 SlotIdx = 0; SlotIdx < StaticMats.Num(); ++SlotIdx)
			{
				const FString SlotName = StaticMats[SlotIdx].MaterialSlotName.ToString();
				const FString MatName = IsValid(StaticMats[SlotIdx].MaterialInterface)
					? StaticMats[SlotIdx].MaterialInterface->GetName()
					: FString();
				if (SlotName.Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase)
					|| MatName.Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase))
				{
					VideoSlotIdx = SlotIdx;
					break;
				}
			}
		}
		if (VideoSlotIdx == INDEX_NONE)
		{
			const int32 NumScreenMats = ScreenSMC->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumScreenMats; ++SlotIdx)
			{
				UMaterialInterface* Mat = ScreenSMC->GetMaterial(SlotIdx);
				if (IsValid(Mat) && Mat->GetName().Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase))
				{
					VideoSlotIdx = SlotIdx;
					break;
				}
			}
		}
		if (VideoSlotIdx != INDEX_NONE)
		{
			ScreenSMC->SetMaterial(VideoSlotIdx, VideoMat);
		}
	}

	PatchStartingPodCrates(Pod);
	PatchStartingPodBuildGun(Pod);

	// Blueprint Local_SetupIntroSequence / ReceiveBeginPlay spawns the 6 interior crates & wall BuildGun after C++ Super returns
	if (IsValid(Pod->GetWorld()))
	{
		const TWeakObjectPtr<AFGStartingPod> WeakPod(Pod);
		FTimerManager& TimerMgr = Pod->GetWorld()->GetTimerManager();
		TimerMgr.SetTimerForNextTick([WeakPod]()
		{
			if (AFGStartingPod* ResolvedPod = WeakPod.Get())
			{
				FFantisVisualPatcher::PatchStartingPodCrates(ResolvedPod);
				FFantisVisualPatcher::PatchStartingPodBuildGun(ResolvedPod);
			}
		});
		for (const float DelaySec : { 0.25f, 1.0f, 2.5f })
		{
			FTimerHandle SweepHandle;
			TimerMgr.SetTimer(
				SweepHandle,
				[WeakPod]()
				{
					if (AFGStartingPod* ResolvedPod = WeakPod.Get())
					{
						FFantisVisualPatcher::PatchStartingPodCrates(ResolvedPod);
						FFantisVisualPatcher::PatchStartingPodBuildGun(ResolvedPod);
					}
				},
				DelaySec,
				false);
		}
	}
}

void FFantisVisualPatcher::PatchStartingPodCrates(AFGStartingPod* Pod)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedStartingPodCrateMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMesh* CrateMesh = GCachedStartingPodCrateMesh.Get();
	if (!IsValid(CrateMesh))
	{
		return;
	}

	TSet<UStaticMeshComponent*> CandidateSMCs;
	TArray<UStaticMeshComponent*> OwnedSMCs;
	Pod->GetComponents<UStaticMeshComponent>(OwnedSMCs);
	for (UStaticMeshComponent* SMC : OwnedSMCs)
	{
		CandidateSMCs.Add(SMC);
	}
	if (USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent)
	{
		TArray<USceneComponent*> ChildComps;
		PodSkel->GetChildrenComponents(true, ChildComps);
		for (USceneComponent* Child : ChildComps)
		{
			if (UStaticMeshComponent* ChildSMC = Cast<UStaticMeshComponent>(Child))
			{
				CandidateSMCs.Add(ChildSMC);
			}
		}
	}

	for (UStaticMeshComponent* SMC : CandidateSMCs)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		bool bIsArrivalVesselPart = false;
		for (const FName& Tag : SMC->ComponentTags)
		{
			if (Tag.ToString().StartsWith(TEXT("FF_ArrivalVessel_")))
			{
				bIsArrivalVesselPart = true;
				break;
			}
		}
		if (bIsArrivalVesselPart)
		{
			continue;
		}

		const UStaticMesh* CurrentSM = SMC->GetStaticMesh();
		const FString MeshName = CurrentSM ? CurrentSM->GetName() : FString();
		const FString SocketName = SMC->GetAttachSocketName().ToString();
		if (CurrentSM != CrateMesh
			&& (MeshName.Contains(TEXT("StoragePlayer"), ESearchCase::IgnoreCase)
				|| SocketName.Contains(TEXT("Box0"), ESearchCase::IgnoreCase)))
		{
			SMC->SetStaticMesh(CrateMesh);
			SMC->EmptyOverrideMaterials();
		}
	}
}

void FFantisVisualPatcher::PatchStartingPodBuildGun(AFGStartingPod* Pod)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedArchitectsStaffMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* StaffMesh = GCachedArchitectsStaffMesh.Get();
	if (!IsValid(StaffMesh))
	{
		return;
	}

	TSet<USkeletalMeshComponent*> CandidateSkels;
	TArray<USkeletalMeshComponent*> OwnedSkels;
	Pod->GetComponents<USkeletalMeshComponent>(OwnedSkels);
	for (USkeletalMeshComponent* SkelComp : OwnedSkels)
	{
		CandidateSkels.Add(SkelComp);
	}
	if (USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent)
	{
		TArray<USceneComponent*> ChildComps;
		PodSkel->GetChildrenComponents(true, ChildComps);
		for (USceneComponent* Child : ChildComps)
		{
			if (USkeletalMeshComponent* ChildSkel = Cast<USkeletalMeshComponent>(Child))
			{
				CandidateSkels.Add(ChildSkel);
			}
		}
	}

	for (USkeletalMeshComponent* SkelComp : CandidateSkels)
	{
		if (!IsValid(SkelComp) || SkelComp == Pod->mDropPodMeshComponent)
		{
			continue;
		}

		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		const FString SocketName = SkelComp->GetAttachSocketName().ToString();

		if (SkelName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
			continue;
		}

		if (SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| SocketName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase))
		{
			// Keep handle bone animating through intro spin/landing while hiding vanilla pistol render passes
			SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			HideMeshRenderPassOnly(SkelComp);

			const FName StaffTag(TEXT("FF_ArrivalVessel_ArchitectsStaff"));
			if (IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(FName(TEXT("handle"))) != INDEX_NONE)
			{
				AttachPartToRefBoneSpace(
					Pod,
					SkelComp,
					FName(TEXT("handle")),
					StaffTag,
					StaffMesh);
			}
			else
			{
				AttachOrRefreshVehicleStaticPart(
					Pod,
					SkelComp,
					NAME_None,
					StaffTag,
					StaffMesh);
			}
		}
	}
}

bool FFantisVisualPatcher::ApplyDropPodVisualCaches()
{
	UStaticMesh* BodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Body.SM_FF_ArrivalVessel_Body"),
		GCachedArrivalVesselBodyMesh,
		TEXT("arrival_vessel"));
	UStaticMesh* DoorMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Door.SM_FF_ArrivalVessel_Door"),
		GCachedArrivalVesselDoorMesh,
		TEXT("arrival_vessel"));
	UStaticMesh* ScreenMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Screen.SM_FF_ArrivalVessel_Screen"),
		GCachedArrivalVesselScreenMesh,
		TEXT("arrival_vessel"));
	UStaticMesh* SeatMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Seat.SM_FF_ArrivalVessel_Seat"),
		GCachedArrivalVesselSeatMesh,
		TEXT("arrival_vessel"));
	UStaticMesh* CrateMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
		GCachedStartingPodCrateMesh,
		TEXT("arrival_vessel_crate"));
	UStaticMesh* CrashVesselMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_CrashSite_Vessel.SM_FF_CrashSite_Vessel"),
		GCachedCrashSiteVesselMesh,
		TEXT("crash_site"));

	const TCHAR* DebrisPaths[4] = {
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_01.SM_FF_WreckDebris_01"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_02.SM_FF_WreckDebris_02"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_03.SM_FF_WreckDebris_03"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_04.SM_FF_WreckDebris_04"),
	};
	bool bDebrisOk = true;
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMesh* Loaded = LoadAndKeepStaticMeshAsset(DebrisPaths[i], GCachedWreckDebrisMeshes[i], TEXT("crash_debris"));
		bDebrisOk = bDebrisOk && IsValid(Loaded);
	}

	if (UClass* StartPodClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/BP_StartingPod.BP_StartingPod_C")))
	{
		if (AFGStartingPod* StartPodCDO = Cast<AFGStartingPod>(StartPodClass->GetDefaultObject()))
		{
			StartPodCDO->mDisplayName = FText::FromString(TEXT("Arrival Vessel"));
		}
	}
	if (UClass* DropPodClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DropPod.BP_DropPod_C")))
	{
		if (AFGCrashSiteBaseActor* CrashCDO = Cast<AFGCrashSiteBaseActor>(DropPodClass->GetDefaultObject()))
		{
			CrashCDO->mDisplayName = FText::FromString(TEXT("Fallen Guild Vessel"));
		}
	}
	for (const TCHAR* DebrisBPPath : {
		TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_01.BP_DebrisActor_01_C"),
		TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_02.BP_DebrisActor_02_C"),
		TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_03.BP_DebrisActor_03_C") })
	{
		if (UClass* DebrisClass = LoadObject<UClass>(nullptr, DebrisBPPath))
		{
			if (AFGCrashSiteBaseActor* DebrisCDO = Cast<AFGCrashSiteBaseActor>(DebrisClass->GetDefaultObject()))
			{
				DebrisCDO->mDisplayName = FText::FromString(TEXT("Guild Vessel Wreckage"));
			}
		}
	}

	return IsValid(BodyMesh)
		&& IsValid(DoorMesh)
		&& IsValid(ScreenMesh)
		&& IsValid(SeatMesh)
		&& IsValid(CrateMesh)
		&& IsValid(CrashVesselMesh)
		&& bDebrisOk;
}

void FFantisVisualPatcher::OnStartingPodBeginPlay(AFGStartingPod* StartingPod)
{
	PatchStartingPodVisuals(StartingPod, 0);
}

void FFantisVisualPatcher::OnStartingPodIntroEvent(AFGStartingPod* StartingPod)
{
	PatchStartingPodVisuals(StartingPod, 0);
}

void FFantisVisualPatcher::OnDropPodBeginPlay(AFGDropPod* DropPod)
{
	if (!IsValid(DropPod) || IsRunningDedicatedServer())
	{
		return;
	}
	DropPod->mDisplayName = FText::FromString(TEXT("Fallen Guild Vessel"));

	if (!GCachedCrashSiteVesselMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMesh* CrashVesselMesh = GCachedCrashSiteVesselMesh.Get();
	if (IsValid(CrashVesselMesh))
	{
		TArray<UStaticMeshComponent*> StaticComponents;
		DropPod->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* VanillaSM = SMC->GetStaticMesh();
			const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
			if (VanillaSM != CrashVesselMesh && MeshName.Contains(TEXT("DropPod"), ESearchCase::IgnoreCase))
			{
				SMC->SetStaticMesh(CrashVesselMesh);
				SMC->EmptyOverrideMaterials();
			}
		}
	}

	if (AFGCrashSiteDebris* LinkedDebris = DropPod->GetCrashSiteDebrisActor())
	{
		OnCrashSiteDebrisBeginPlay(LinkedDebris);
	}
}

void FFantisVisualPatcher::OnCrashSiteDebrisActorBeginPlay(AFGCrashSiteDebrisActor* DebrisActor)
{
	if (!IsValid(DebrisActor) || IsRunningDedicatedServer())
	{
		return;
	}
	DebrisActor->mDisplayName = FText::FromString(TEXT("Guild Vessel Wreckage"));

	if (!GCachedWreckDebrisMeshes[0].IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMeshComponent* MeshComp = DebrisActor->GetMeshComponent();
	if (!IsValid(MeshComp))
	{
		return;
	}
	const UStaticMesh* VanillaSM = MeshComp->GetStaticMesh();
	const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
	if (!MeshName.Contains(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase)
		&& !MeshName.Contains(TEXT("Debris"), ESearchCase::IgnoreCase))
	{
		return;
	}
	if (UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName))
	{
		if (VanillaSM != Replacement)
		{
			MeshComp->SetStaticMesh(Replacement);
			MeshComp->EmptyOverrideMaterials();
		}
	}
}

void FFantisVisualPatcher::OnCrashSiteDebrisBeginPlay(AFGCrashSiteDebris* CrashDebris)
{
	if (!IsValid(CrashDebris) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedWreckDebrisMeshes[0].IsValid())
	{
		ApplyDropPodVisualCaches();
	}

	for (const TSoftObjectPtr<AActor>& SoftActor : CrashDebris->mSavedSimulatedDebrisActors)
	{
		// Only inspect already-loaded actors; never stall World Partition streaming with LoadSynchronous()
		AActor* LoadedActor = SoftActor.Get();
		if (!IsValid(LoadedActor))
		{
			continue;
		}
		TArray<UStaticMeshComponent*> StaticComponents;
		LoadedActor->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* VanillaSM = SMC->GetStaticMesh();
			const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
			if (!MeshName.Contains(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase))
			{
				continue;
			}
			UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName);
			if (IsValid(Replacement) && VanillaSM != Replacement)
			{
				const float OldRadius = FMath::Max(1.0f, VanillaSM->GetBounds().SphereRadius);
				const float NewRadius = FMath::Max(1.0f, Replacement->GetBounds().SphereRadius);
				SMC->SetStaticMesh(Replacement);
				SMC->EmptyOverrideMaterials();
				// Keep smaller simulated debris chunks (e.g., Spaceship_Debris_05..08) physically scaled
				if (NewRadius > 1.35f * OldRadius)
				{
					const float ScaleRatio = FMath::Clamp(OldRadius / NewRadius, 0.08f, 1.0f);
					SMC->SetRelativeScale3D(SMC->GetRelativeScale3D() * ScaleRatio);
				}
			}
		}
	}
}
#else
bool FFantisVisualPatcher::ApplySingleOverride(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::ApplyMaterialSetOverride(const TCHAR*, TArrayView<const TCHAR* const>, TArrayView<const TCHAR* const>, TFunctionRef<bool(const FString&)>, const TCHAR*, int32&, int32&) { return false; }
bool FFantisVisualPatcher::ApplyFoundationMaterialOverrides() { return false; }
bool FFantisVisualPatcher::ApplyWallMaterialOverrides() { return false; }
bool FFantisVisualPatcher::ApplyDressedStoneFoundationOverrides() { return false; }
bool FFantisVisualPatcher::ApplyDressedStoneWallOverrides() { return false; }
bool FFantisVisualPatcher::ApplyFactoryLegsSettingsOverride() { return false; }
bool FFantisVisualPatcher::PatchFactoryLegsComponent(UFGFactoryLegsComponent*, const FFantisResolvedOverride&) { return false; }
bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent*, const FFantisResolvedOverride&) { return false; }
bool FFantisVisualPatcher::PatchSkeletalMeshComponent(USkeletalMeshComponent*, const FFantisResolvedOverride&) { return false; }
int32 FFantisVisualPatcher::PatchConveyorLiftMeshes(AFGBuildableConveyorLift*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchTradingPostStages(UObject*, UStaticMesh*) { return 0; }
int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchLightweightInstances(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchDecoratorFogPlanes(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent*, const FFantisResolvedOverride&) {}
bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::ApplyDescriptorIconsByPath(const FString&, const FString&, const FString&, const FString&) { return false; }
void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable*) {}
void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory*, bool) {}
bool FFantisVisualPatcher::ApplyEquipmentVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplySpirePhaseVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplyVehicleVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplyDropPodVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplySpirePhaseVisual(AFGBuildableSpaceElevator*, const UFGGamePhase*) { return false; }
void FFantisVisualPatcher::RefreshSpirePhaseVisuals(AFGGamePhaseManager*) {}
void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun*, bool) {}
void FFantisVisualPatcher::PatchWardingRodVisuals(AFGEquipmentStunSpear*, bool) {}
void FFantisVisualPatcher::OnPortableMinerBeginPlay(AFGPortableMiner*) {}
void FFantisVisualPatcher::PatchHandheldPortableMiner(AFGPortableMinerDispenser*, bool) {}
void FFantisVisualPatcher::OnWheeledVehicleBeginPlay(AFGWheeledVehicle*) {}
void FFantisVisualPatcher::OnWheeledVehicleProxyBeginPlay(AFGWheeledVehicleProxyActor*) {}
void FFantisVisualPatcher::OnWheeledVehicleHologramBeginPlay(AFGWheeledVehicleHologram*) {}
void FFantisVisualPatcher::OnStartingPodBeginPlay(AFGStartingPod*) {}
void FFantisVisualPatcher::OnStartingPodIntroEvent(AFGStartingPod*) {}
void FFantisVisualPatcher::PatchStartingPodVisuals(AFGStartingPod*, int32) {}
void FFantisVisualPatcher::PatchStartingPodCrates(AFGStartingPod*) {}
void FFantisVisualPatcher::PatchStartingPodBuildGun(AFGStartingPod*) {}
void FFantisVisualPatcher::OnDropPodBeginPlay(AFGDropPod*) {}
void FFantisVisualPatcher::OnCrashSiteDebrisActorBeginPlay(AFGCrashSiteDebrisActor*) {}
void FFantisVisualPatcher::OnCrashSiteDebrisBeginPlay(AFGCrashSiteDebris*) {}
void FFantisVisualPatcher::OnMantaBeginPlay(AFGManta*) {}
#endif
