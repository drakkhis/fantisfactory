#include "Buildables/FFBuildableDrawbridge.h"

#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FactoryGame.h"
#include "FGCharacterPlayer.h"
#include "FGDismantleInterface.h"
#include "FGFactoryColoringTypes.h"
#include "FGPlayerController.h"
#include "FGSwatchGroup.h"
#include "FGVehicleDetectionComponent.h"
#include "GameFramework/Pawn.h"
#include "Hologram/FGHologramBuildModeDescriptor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CoreMiscDefines.h"
#include "Net/UnrealNetwork.h"
#include "Patching/NativeHookManager.h"
#include "UI/FFDrawbridgeInteractWidget.h"
#include "WheeledVehicles/FGVehiclePathNode.h"
#include "WheeledVehicles/FGVehiclePathPreset.h"
#include "WheeledVehicles/FGVehiclePathSegment.h"
#include "WheeledVehicles/FGVehicleSubsystem.h"
#include "WheeledVehicles/FGWheeledVehicle.h"

namespace
{
bool GbDrawbridgeHooksInstalled = false;
FDelegateHandle GDrawbridgeCanDismantleHandle;

constexpr float kPivotXCm = -710.0f;
constexpr float kPivotZCm = 15.0f;
constexpr float kWinchXCm = -735.0f;
constexpr float kWinchZCm = 725.0f;
constexpr float kChainYCm = 330.0f;
constexpr float kLeafChainAnchorXCm = 710.0f;
constexpr float kLeafChainAnchorZCm = 45.0f;
constexpr float kChainBaseLengthCm = 1000.0f;

constexpr float kFrontPathNodeXCm = -780.0f;
constexpr float kBackPathNodeXCm = 800.0f;
constexpr float kPathNodeSurfaceZCm = 50.0f;

constexpr const TCHAR* kWinchDrumMeshPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_WinchDrum.SM_FF_Drawbridge_WinchDrum");
constexpr const TCHAR* kChainMeshPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Chain.SM_FF_Drawbridge_Chain");

constexpr const TCHAR* kGlowAutoMatPath = TEXT("/FantisFactory/Materials/MI_FF_SunGoldGlow.MI_FF_SunGoldGlow");
constexpr const TCHAR* kGlowOpenMatPath = TEXT("/FantisFactory/Materials/MI_FF_EmeraldRuneGlow.MI_FF_EmeraldRuneGlow");
constexpr const TCHAR* kGlowClosedMatPath = TEXT("/FantisFactory/Materials/MI_FF_RubyBerryGlow.MI_FF_RubyBerryGlow");

constexpr const TCHAR* kSfxWinchMovePath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Winch_01.SW_FF_Drawbridge_Winch_01");
constexpr const TCHAR* kSfxLandThudPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Thud_01.SW_FF_Drawbridge_Thud_01");
constexpr const TCHAR* kSfxModeClickPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Click_01.SW_FF_Drawbridge_Click_01");

constexpr const TCHAR* kPersistentPathNodeClassPath =
	TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Build_VehiclePathNode_DockingStation.Build_VehiclePathNode_DockingStation_C");
constexpr const TCHAR* kUniversalPathSegmentClassPath =
	TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Build_VehiclePath_Universal.Build_VehiclePath_Universal_C");
constexpr const TCHAR* kDrawbridgeBuildModeDefaultPath =
	TEXT("/Game/FactoryGame/Buildable/Factory/-Shared/BuildGunModes/BuildMode_Default.BuildMode_Default_C");
constexpr const TCHAR* kDrawbridgeBuildModeReversedPath =
	TEXT("/Game/FactoryGame/Buildable/Factory/-Shared/BuildGunModes/BuildMode_Reversed.BuildMode_Reversed_C");

TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedDrawbridgeMeshes;
TMap<FString, TWeakObjectPtr<UMaterialInterface>> GCachedDrawbridgeMats;
TWeakObjectPtr<UClass> GCachedDrawbridgePathNodeClass;
TWeakObjectPtr<UClass> GCachedDrawbridgePathSegmentClass;
TWeakObjectPtr<UClass> GCachedDrawbridgeBuildModeDefault;
TWeakObjectPtr<UClass> GCachedDrawbridgeBuildModeReversed;

UStaticMesh* LoadAndKeepDrawbridgeMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UStaticMesh>* Found = GCachedDrawbridgeMeshes.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFBuildableDrawbridge: Failed to load mesh '%s'."), AssetPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	if (!IsRunningDedicatedServer())
	{
		for (const FStaticMaterial& Slot : Loaded->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
		}
	}
	GCachedDrawbridgeMeshes.Add(Key, Loaded);
	return Loaded;
}

UMaterialInterface* LoadAndKeepDrawbridgeMat(const TCHAR* AssetPath)
{
	if (IsRunningDedicatedServer() || !AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UMaterialInterface>* Found = GCachedDrawbridgeMats.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, AssetPath);
	if (IsValid(Loaded))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GCachedDrawbridgeMats.Add(Key, Loaded);
	}
	return Loaded;
}

TSubclassOf<AFGVehiclePathNode> LoadAndKeepPersistentPathNodeClass()
{
	if (GCachedDrawbridgePathNodeClass.IsValid())
	{
		return GCachedDrawbridgePathNodeClass.Get();
	}
	if (UClass* Loaded = LoadClass<AFGVehiclePathNode>(nullptr, kPersistentPathNodeClassPath))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GCachedDrawbridgePathNodeClass = Loaded;
		return Loaded;
	}
	UE_LOG(LogFantisFactory, Warning, TEXT("FFBuildableDrawbridge: Failed to load persistent path node class '%s'."), kPersistentPathNodeClassPath);
	return nullptr;
}

TSubclassOf<AFGVehiclePathSegment> LoadAndKeepUniversalPathSegmentClass()
{
	if (GCachedDrawbridgePathSegmentClass.IsValid())
	{
		return GCachedDrawbridgePathSegmentClass.Get();
	}
	if (UClass* Loaded = LoadClass<AFGVehiclePathSegment>(nullptr, kUniversalPathSegmentClassPath))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GCachedDrawbridgePathSegmentClass = Loaded;
		return Loaded;
	}
	UE_LOG(LogFantisFactory, Warning, TEXT("FFBuildableDrawbridge: Failed to load Universal Vehicle Path class '%s'."), kUniversalPathSegmentClassPath);
	return nullptr;
}

TSubclassOf<UFGHologramBuildModeDescriptor> LoadAndKeepDrawbridgeDefaultMode()
{
	if (!GCachedDrawbridgeBuildModeDefault.IsValid())
	{
		if (UClass* Loaded = LoadClass<UFGHologramBuildModeDescriptor>(nullptr, kDrawbridgeBuildModeDefaultPath))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDrawbridgeBuildModeDefault = Loaded;
		}
		else
		{
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFBuildableDrawbridge: Failed to load Default build mode '%s'."),
				kDrawbridgeBuildModeDefaultPath);
		}
	}
	return GCachedDrawbridgeBuildModeDefault.Get();
}

TSubclassOf<UFGHologramBuildModeDescriptor> LoadAndKeepDrawbridgeReversedMode()
{
	if (!GCachedDrawbridgeBuildModeReversed.IsValid())
	{
		if (UClass* Loaded = LoadClass<UFGHologramBuildModeDescriptor>(nullptr, kDrawbridgeBuildModeReversedPath))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDrawbridgeBuildModeReversed = Loaded;
		}
		else
		{
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFBuildableDrawbridge: Failed to load Reversed build mode '%s'."),
				kDrawbridgeBuildModeReversedPath);
		}
	}
	return GCachedDrawbridgeBuildModeReversed.Get();
}

void AppendSoftClearance(TArray<FFGClearanceData>& OutList, const FVector& MinCm, const FVector& MaxCm)
{
	FFGClearanceData Entry;
	Entry.Type = EClearanceType::CT_Soft;
	Entry.ClearanceBox = FBox(MinCm, MaxCm);
	Entry.RelativeTransform = FTransform::Identity;
	OutList.Add(MoveTemp(Entry));
}

FantisDrawbridgeCore::EDrawbridgeMode DecodeMode(uint8 RawValue)
{
	switch (RawValue)
	{
	case 1:
		return FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen;
	case 2:
		return FantisDrawbridgeCore::EDrawbridgeMode::AlwaysClosed;
	case 0:
	default:
		return FantisDrawbridgeCore::EDrawbridgeMode::Auto;
	}
}

void ApplyCustomPrimitiveDataToMesh(
	UStaticMeshComponent* MeshComp,
	const FFactoryCustomizationData& EffectiveData,
	uint8 FallbackColorSlot)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(MeshComp))
	{
		return;
	}
	if (EffectiveData.IsInitialized() && EffectiveData.Data.Num() > 0)
	{
		// Write strictly indices 0..10 (CDI_LastPlusOne = 11); never touch index 19 (spline data collision).
		const int32 Count = FMath::Min(EffectiveData.Data.Num(), 11);
		for (int32 Idx = 0; Idx < Count; ++Idx)
		{
			MeshComp->SetCustomPrimitiveDataFloat(Idx, EffectiveData.Data[Idx]);
		}
	}
	else
	{
		FResolvedFactoryCustomizationData Resolved(EffectiveData, static_cast<int32>(FallbackColorSlot));
		Resolved.ApplyToMeshComponent(MeshComp);
	}
#else
	(void)MeshComp;
	(void)EffectiveData;
	(void)FallbackColorSlot;
#endif
}

void DetachAndMigrateExternalNodeConnections(AFGVehiclePathNode* Node, AFGBuildable* OwnerBuildable)
{
	if (!IsValid(Node) || Node->IsActorBeingDestroyed() || !IsValid(OwnerBuildable))
	{
		return;
	}
	if (Node->GetArrivingConnections().Num() == 0 && Node->GetLeavingConnections().Num() == 0)
	{
		return;
	}
	AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(OwnerBuildable);
	if (!IsValid(VehicleSys))
	{
		return;
	}

	TSet<TWeakObjectPtr<AFGWheeledVehicle>> AffectedVehicles;
	auto CollectVehicles = [&AffectedVehicles](const TArray<AFGVehiclePathSegment*>& Segments)
	{
		for (AFGVehiclePathSegment* Seg : Segments)
		{
			if (!IsValid(Seg))
			{
				continue;
			}
			for (AFGWheeledVehicle* Veh : Seg->GetVehicles())
			{
				if (IsValid(Veh))
				{
					AffectedVehicles.Add(Veh);
				}
			}
		}
	};
	CollectVehicles(Node->GetArrivingConnections());
	CollectVehicles(Node->GetLeavingConnections());

	AFGVehiclePathNode* PlainNode = VehicleSys->CreateNewVehiclePathNode(Node->GetActorLocation(), OwnerBuildable);
	if (!IsValid(PlainNode))
	{
		return;
	}
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		if (!IsValid(Node) || Node->IsActorBeingDestroyed())
		{
			break;
		}
		if (Node->GetArrivingConnections().Num() == 0 && Node->GetLeavingConnections().Num() == 0)
		{
			break;
		}
		Node->MoveConnectionsToNode(PlainNode);
	}
	for (const TWeakObjectPtr<AFGWheeledVehicle>& WeakVeh : AffectedVehicles)
	{
		if (AFGWheeledVehicle* Veh = WeakVeh.Get())
		{
			if (AFGVehiclePathSegment* NewSeg = Veh->CalculateCurrentVehiclePathSegmentFromVehicleLocation())
			{
				Veh->SetCurrentVehiclePathSegment(NewSeg, false);
			}
		}
	}
}
} // namespace

// ===========================================================================
// AFFDrawbridgeHologram
// ===========================================================================

AFFDrawbridgeHologram::AFFDrawbridgeHologram()
{
	mOnlyAllowLineZoop = false;
	mFineTuneRotationStep = 90;
	mSnapVerticalHitZoneRatio = 0.0f;
}

void AFFDrawbridgeHologram::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFDrawbridgeHologram, mReversedPathDirection);
}

void AFFDrawbridgeHologram::BeginPlay()
{
	Super::BeginPlay();
	mWidth = 800.0f;
	mDepth = 1600.0f;
	mHeight = 100.0f;
	mElevation = 0.0f;
	mIsFrame = false;

	if (TSubclassOf<UFGHologramBuildModeDescriptor> DefaultMode = LoadAndKeepDrawbridgeDefaultMode())
	{
		mDefaultBuildMode = DefaultMode;
	}
	mReversedPathDirection = IsCurrentBuildMode(LoadAndKeepDrawbridgeReversedMode());

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !IsRunningCommandlet())
	{
		if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(this))
		{
			mActivePathVisualizationHandle = MakeShared<FVehiclePathVisualizationHandle>();
			mActivePathVisualizationHandle->Priority = 10;
			if (TSubclassOf<AFGVehiclePathSegment> SegClass = LoadAndKeepUniversalPathSegmentClass())
			{
				if (const AFGVehiclePathSegment* SegCDO = Cast<AFGVehiclePathSegment>(SegClass->GetDefaultObject()))
				{
					for (UFGVehiclePathPreset* Preset : SegCDO->GetAllowedVehicleTypes())
					{
						if (IsValid(Preset))
						{
							mActivePathVisualizationHandle->VisualizationPresets.AddUnique(Preset);
						}
					}
				}
			}
			VehicleSys->RequestVehiclePathVisualization(mActivePathVisualizationHandle);
		}
		RebuildDirectionPreview(true);
	}
#endif
}

void AFFDrawbridgeHologram::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if !UE_SERVER
	if (mActivePathVisualizationHandle.IsValid())
	{
		if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(this))
		{
			VehicleSys->RemoveVehiclePathVisualization(mActivePathVisualizationHandle);
		}
		mActivePathVisualizationHandle.Reset();
	}
	for (USplineMeshComponent* SMC : mPreviewSplineMeshes)
	{
		if (IsValid(SMC))
		{
			SMC->DestroyComponent();
		}
	}
	mPreviewSplineMeshes.Reset();
	mPreviewOriginalMaterials.Reset();
#endif
	Super::EndPlay(EndPlayReason);
}

void AFFDrawbridgeHologram::SetMaterialState(EHologramMaterialState state)
{
	Super::SetMaterialState(state);
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		const int32 Count = FMath::Min(mPreviewSplineMeshes.Num(), mPreviewOriginalMaterials.Num());
		for (int32 Idx = 0; Idx < Count; ++Idx)
		{
			USplineMeshComponent* SMC = mPreviewSplineMeshes[Idx];
			UMaterialInterface* OrigMat = mPreviewOriginalMaterials[Idx];
			if (IsValid(SMC))
			{
				if (IsValid(OrigMat))
				{
					SMC->SetMaterial(0, OrigMat);
				}
				SMC->SetRenderCustomDepth(false);
			}
		}
	}
#endif
}

bool AFFDrawbridgeHologram::ComputeEffectivePreviewReversed() const
{
	bool bHasFacingPartner = false;
	bool bPartnerReversed = false;
	if (const AFFBuildableDrawbridgeBase* Partner = Cast<AFFBuildableDrawbridgeBase>(mSnappedBuilding))
	{
		const FVector MyLoc = GetActorLocation();
		const FVector MyFwd = GetActorForwardVector().GetSafeNormal2D();
		const FVector OtherLoc = Partner->GetActorLocation();
		const FVector OtherFwd = Partner->GetActorForwardVector().GetSafeNormal2D();
		if (FantisDrawbridgeCore::AreDrawbridgesFacingNoseToNose(
			MyLoc.X, MyLoc.Y, MyLoc.Z, MyFwd.X, MyFwd.Y,
			OtherLoc.X, OtherLoc.Y, OtherLoc.Z, OtherFwd.X, OtherFwd.Y))
		{
			bHasFacingPartner = true;
			bPartnerReversed = Partner->IsPathDirectionReversed();
		}
	}
	return FantisDrawbridgeCore::ResolveHologramPreviewReversed(
		bHasFacingPartner, bPartnerReversed, mReversedPathDirection);
}

void AFFDrawbridgeHologram::RebuildDirectionPreview(bool bForce)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsValid(RootComponent))
	{
		return;
	}

	const bool bPreviewReversed = ComputeEffectivePreviewReversed();
	if (!bForce && mHasBuiltDirectionPreview && bPreviewReversed == mLastPreviewReversed)
	{
		return;
	}

	for (USplineMeshComponent* SMC : mPreviewSplineMeshes)
	{
		if (IsValid(SMC))
		{
			SMC->DestroyComponent();
		}
	}
	mPreviewSplineMeshes.Reset();
	mPreviewOriginalMaterials.Reset();

	if (!IsValid(mPathPreviewSpline))
	{
		mPathPreviewSpline = NewObject<USplineComponent>(this, TEXT("DrawbridgePathPreviewSpline"));
		if (IsValid(mPathPreviewSpline))
		{
			mPathPreviewSpline->SetMobility(EComponentMobility::Movable);
			mPathPreviewSpline->SetupAttachment(RootComponent);
			mPathPreviewSpline->RegisterComponent();
		}
	}
	if (!IsValid(mPathPreviewSpline))
	{
		return;
	}

	const float StartX = bPreviewReversed ? kBackPathNodeXCm : kFrontPathNodeXCm;
	const float EndX = bPreviewReversed ? kFrontPathNodeXCm : kBackPathNodeXCm;
	const FVector LocalStart(StartX, 0.0f, kPathNodeSurfaceZCm);
	const FVector LocalEnd(EndX, 0.0f, kPathNodeSurfaceZCm);
	const FVector LocalTangent(EndX - StartX, 0.0f, 0.0f);

	mPathPreviewSpline->ClearSplinePoints(false);
	mPathPreviewSpline->AddSplinePoint(LocalStart, ESplineCoordinateSpace::Local, false);
	mPathPreviewSpline->AddSplinePoint(LocalEnd, ESplineCoordinateSpace::Local, false);
	mPathPreviewSpline->SetTangentAtSplinePoint(0, LocalTangent, ESplineCoordinateSpace::Local, false);
	mPathPreviewSpline->SetTangentAtSplinePoint(1, LocalTangent, ESplineCoordinateSpace::Local, false);
	mPathPreviewSpline->UpdateSpline();

	if (TSubclassOf<AFGVehiclePathSegment> SegClass = LoadAndKeepUniversalPathSegmentClass())
	{
		if (const AFGVehiclePathSegment* SegCDO = Cast<AFGVehiclePathSegment>(SegClass->GetDefaultObject()))
		{
			FVehiclePathVisualizationInfo VisInfo;
			VisInfo.bIsSegmentRelevant = true;
			VisInfo.bIsSegmentDeadEnd = false;
			VisInfo.bIsSegmentAnIntersection = false;

			SegCDO->CreateSplineMeshComponents(
				mPathPreviewSpline,
				VisInfo,
				mPreviewSplineMeshes,
				[this](UStaticMesh* StaticMesh) -> USplineMeshComponent*
				{
					USplineMeshComponent* SMC = NewObject<USplineMeshComponent>(this);
					if (IsValid(SMC))
					{
						SMC->SetMobility(EComponentMobility::Movable);
						SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						SMC->SetGenerateOverlapEvents(false);
						SMC->SetCastShadow(false);
						if (IsValid(StaticMesh))
						{
							SMC->SetStaticMesh(StaticMesh);
						}
						SMC->SetupAttachment(RootComponent);
						SMC->RegisterComponent();
					}
					return SMC;
				});

			mPreviewOriginalMaterials.Reserve(mPreviewSplineMeshes.Num());
			for (USplineMeshComponent* SMC : mPreviewSplineMeshes)
			{
				UMaterialInterface* Mat = IsValid(SMC) ? SMC->GetMaterial(0) : nullptr;
				mPreviewOriginalMaterials.Add(Mat);
				if (IsValid(SMC))
				{
					SMC->SetRenderCustomDepth(false);
				}
			}
		}
	}

	mLastPreviewReversed = bPreviewReversed;
	mHasBuiltDirectionPreview = true;
#else
	(void)bForce;
#endif
}

void AFFDrawbridgeHologram::GetSupportedBuildModes_Implementation(
	TArray<TSubclassOf<UFGBuildGunModeDescriptor>>& out_buildmodes) const
{
	out_buildmodes.Reset();
	if (TSubclassOf<UFGHologramBuildModeDescriptor> DefaultMode = LoadAndKeepDrawbridgeDefaultMode())
	{
		out_buildmodes.Add(DefaultMode);
	}
	else if (IsValid(GetDefaultBuildGunMode()))
	{
		out_buildmodes.Add(GetDefaultBuildGunMode());
	}
	if (TSubclassOf<UFGHologramBuildModeDescriptor> ReversedMode = LoadAndKeepDrawbridgeReversedMode())
	{
		out_buildmodes.Add(ReversedMode);
	}
}

void AFFDrawbridgeHologram::OnBuildModeChanged(TSubclassOf<UFGHologramBuildModeDescriptor> buildMode)
{
	Super::OnBuildModeChanged(buildMode);
	mReversedPathDirection = (buildMode == LoadAndKeepDrawbridgeReversedMode());
	RebuildDirectionPreview(false);
}

TSubclassOf<UFGHologramBuildModeDescriptor> AFFDrawbridgeHologram::SampleBuildGunMode(AFGBuildable* buildable) const
{
	if (const AFFBuildableDrawbridgeBase* Bridge = Cast<AFFBuildableDrawbridgeBase>(buildable))
	{
		return Bridge->IsPathDirectionReversed()
			? LoadAndKeepDrawbridgeReversedMode()
			: LoadAndKeepDrawbridgeDefaultMode();
	}
	return Super::SampleBuildGunMode(buildable);
}

void AFFDrawbridgeHologram::ConfigureActor(AFGBuildable* inBuildable) const
{
	Super::ConfigureActor(inBuildable);
	if (AFFBuildableDrawbridgeBase* Bridge = Cast<AFFBuildableDrawbridgeBase>(inBuildable))
	{
		Bridge->SetPathDirectionReversed(mReversedPathDirection);
	}
}

void AFFDrawbridgeHologram::SerializeConstructMessage(FArchive& ar, FNetConstructionID id)
{
	Super::SerializeConstructMessage(ar, id);
	ar << mReversedPathDirection;
}

bool AFFDrawbridgeHologram::TrySnapToActor(const FHitResult& hitResult)
{
	AActor* HitActor = hitResult.GetActor();
	AFGBuildableFoundation* OtherFound = Cast<AFGBuildableFoundation>(HitActor);
	if (!IsValid(OtherFound))
	{
		return false;
	}

	const FTransform OtherXform = OtherFound->GetActorTransform();
	const FVector LocalHit = OtherXform.InverseTransformPosition(hitResult.ImpactPoint);

	// Standard foundations are 800x800; another Drawbridge is 1600 along X and 800 along Y.
	const float OtherHalfX = FMath::Max(OtherFound->mDepth * 0.5f, 400.0f);
	const float OtherHalfY = FMath::Max(OtherFound->mWidth * 0.5f, 400.0f);

	const float NormX = FMath::Abs(LocalHit.X) / OtherHalfX;
	const float NormY = FMath::Abs(LocalHit.Y) / OtherHalfY;

	FVector EdgeDirLocal = FVector::ForwardVector;
	float EdgeHalfExtent = OtherHalfX;
	if (NormX >= NormY)
	{
		EdgeDirLocal = (LocalHit.X >= 0.0f) ? FVector(1.0f, 0.0f, 0.0f) : FVector(-1.0f, 0.0f, 0.0f);
		EdgeHalfExtent = OtherHalfX;
	}
	else
	{
		EdgeDirLocal = (LocalHit.Y >= 0.0f) ? FVector(0.0f, 1.0f, 0.0f) : FVector(0.0f, -1.0f, 0.0f);
		EdgeHalfExtent = OtherHalfY;
	}

	const FVector WorldEdgeDir = OtherXform.TransformVectorNoScale(EdgeDirLocal).GetSafeNormal2D();
	const FRotator BaseEdgeRot = WorldEdgeDir.Rotation();

	// If snapping onto the far (+X) landing tip of an existing Drawbridge, default to 180 deg
	// (nose-to-nose facing pair for a seamless 32m double-leaf bascule crossing!) with zero scrolling needed.
	const bool bSnappingToDrawbridgeFarTip =
		OtherFound->IsA<AFFBuildableDrawbridgeBase>() && EdgeDirLocal.X > 0.5f;
	const int32 DefaultQuarterTurnOffset = bSnappingToDrawbridgeFarTip ? 2 : 0;

	// Snap scroll rotation to 90-degree increments:
	//   Normal foundation default (0): Gatehouse (-X) against foundation, spans outward (+X)
	//   Drawbridge far tip default (+2): Facing nose-to-nose (+X tip meets +X tip), gatehouse on far bank
	//   Odd quarter turns (1/3): Side-by-side parallel placement for double-lane 16m bridges
	const int32 ScrollQuarterTurns =
		(((FMath::RoundToInt(static_cast<float>(GetScrollRotateValue()) / 90.0f) + DefaultQuarterTurnOffset) % 4) + 4) % 4;
	const float FinalYaw = BaseEdgeRot.Yaw + static_cast<float>(ScrollQuarterTurns * 90);
	const bool bSideBySide = (ScrollQuarterTurns == 1 || ScrollQuarterTurns == 3);
	const float MyHalfAlongEdge = bSideBySide ? (mWidth * 0.5f) : (mDepth * 0.5f);

	FVector SnapLoc = OtherFound->GetActorLocation() + WorldEdgeDir * (EdgeHalfExtent + MyHalfAlongEdge);
	// Align deck top surface flush with 1m, 2m, and 4m foundations alike!
	const float OtherTopZ = OtherFound->GetActorLocation().Z + OtherFound->mHeight * 0.5f;
	SnapLoc.Z = OtherTopZ - mHeight * 0.5f;

	SetActorLocationAndRotation(SnapLoc, FRotator(0.0f, FinalYaw, 0.0f));
	mSnappedBuilding = OtherFound;
	mIsSnappedVertically = false;
	RebuildDirectionPreview(false);
	return true;
}

void AFFDrawbridgeHologram::SetHologramLocationAndRotation(const FHitResult& hitResult)
{
	if (TrySnapToActor(hitResult))
	{
		return;
	}

	mSnappedBuilding = nullptr;
	FVector PlaceLoc = hitResult.ImpactPoint;
	PlaceLoc.Z += mHeight * 0.5f;
	float BaseYaw = 0.0f;
	if (const APawn* InstigatorPawn = GetConstructionInstigator())
	{
		BaseYaw = InstigatorPawn->GetActorRotation().Yaw;
	}
	const float Yaw = ApplyScrollRotationTo(BaseYaw, false);
	SetActorLocationAndRotation(PlaceLoc, FRotator(0.0f, Yaw, 0.0f));
	RebuildDirectionPreview(false);
}

// ===========================================================================
// AFFBuildableDrawbridgeBase
// ===========================================================================

AFFBuildableDrawbridgeBase::AFFBuildableDrawbridgeBase()
{
	mWidth = 800.0f;
	mDepth = 1600.0f;
	mHeight = 100.0f;
	mElevation = 0.0f;
	mIsFrame = false;

	mHologramClass = AFFDrawbridgeHologram::StaticClass();
	mIsUseable = true;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		mInteractWidgetSoftClass = TSoftClassPtr<UFGInteractWidget>(UFFDrawbridgeInteractWidget::StaticClass());
	}
#else
	mInteractWidgetSoftClass = nullptr;
#endif
	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;
	mSkipBuildEffect = false;

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	// Keep soft clearance strictly beneath the Z=+50 cm roadway plane so Vehicle Paths
	// running across the deck never show "Overlapping another object's clearance".
	mClearanceData.Reset();
	AppendSoftClearance(mClearanceData, FVector(-795.0f, -395.0f, -48.0f), FVector(795.0f, 395.0f, 36.0f));

	// 1. Fixed Gatehouse Arch & Hinge Apron
	// ObjectType = ECC_WorldDynamic (applied in ApplyCollisionPolicy) so WheeledVehicle path
	// obstacle sweeps ignore the 8m gatehouse piers while still physically blocking Pawns & Vehicles.
	mFrameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrawbridgeFrameMesh"));
	mFrameMesh->SetupAttachment(RootComponent);
	mFrameMesh->SetMobility(EComponentMobility::Stationary);

	// 2. Permanent Invisible WorldStatic Roadway Floor for Satisfactory 1.2 Vehicle Paths & Wheel Traces
	mVehiclePathFloorBox = CreateDefaultSubobject<UBoxComponent>(TEXT("VehiclePathInvisibleFloor"));
	mVehiclePathFloorBox->SetupAttachment(RootComponent);
	mVehiclePathFloorBox->SetRelativeLocation(FVector::ZeroVector);
	mVehiclePathFloorBox->InitBoxExtent(FVector(800.0f, 400.0f, 50.0f));
	mVehiclePathFloorBox->SetMobility(EComponentMobility::Static);
	mVehiclePathFloorBox->SetHiddenInGame(true);
	mVehiclePathFloorBox->SetVisibility(false, false);
	mVehiclePathFloorBox->SetCanEverAffectNavigation(true);

	// 3. Hinge Pivot + Moving Visual Leaf + Moving WorldDynamic Deck/Barrier Collider
	mLeafPivot = CreateDefaultSubobject<USceneComponent>(TEXT("DrawbridgeLeafPivot"));
	mLeafPivot->SetupAttachment(RootComponent);
	mLeafPivot->SetRelativeLocation(FVector(kPivotXCm, 0.0f, kPivotZCm));
	mLeafPivot->SetMobility(EComponentMobility::Movable);

	mLeafMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrawbridgeLeafMesh"));
	mLeafMesh->SetupAttachment(mLeafPivot);
	mLeafMesh->SetMobility(EComponentMobility::Movable);
	mLeafMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mLeafMesh->SetGenerateOverlapEvents(false);

	mLeafDeckCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("DrawbridgeLeafCollision"));
	mLeafDeckCollisionBox->SetupAttachment(mLeafPivot);
	mLeafDeckCollisionBox->SetRelativeLocation(FVector(755.0f, 0.0f, -8.0f));
	mLeafDeckCollisionBox->InitBoxExtent(FVector(755.0f, 336.0f, 43.0f));
	mLeafDeckCollisionBox->SetMobility(EComponentMobility::Movable);
	mLeafDeckCollisionBox->SetHiddenInGame(true);
	mLeafDeckCollisionBox->SetVisibility(false, false);

	// 4. Overhead Rotating Winch Drum + Dynamically Aimed Iron Lifting Chains
	mWinchDrumMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrawbridgeWinchDrum"));
	mWinchDrumMesh->SetupAttachment(RootComponent);
	mWinchDrumMesh->SetRelativeLocation(FVector(kWinchXCm, 0.0f, kWinchZCm));
	mWinchDrumMesh->SetMobility(EComponentMobility::Movable);
	mWinchDrumMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mWinchDrumMesh->SetGenerateOverlapEvents(false);

	mChainMeshLeft = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrawbridgeChainLeft"));
	mChainMeshLeft->SetupAttachment(RootComponent);
	mChainMeshLeft->SetRelativeLocation(FVector(kWinchXCm, -kChainYCm, kWinchZCm));
	mChainMeshLeft->SetMobility(EComponentMobility::Movable);
	mChainMeshLeft->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mChainMeshLeft->SetGenerateOverlapEvents(false);

	mChainMeshRight = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DrawbridgeChainRight"));
	mChainMeshRight->SetupAttachment(RootComponent);
	mChainMeshRight->SetRelativeLocation(FVector(kWinchXCm, kChainYCm, kWinchZCm));
	mChainMeshRight->SetMobility(EComponentMobility::Movable);
	mChainMeshRight->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mChainMeshRight->SetGenerateOverlapEvents(false);

	// 5. Subtle Diegetic Mode Status Lantern Lights (Left & Right Gatehouse Piers)
	auto InitPierLight = [](UPointLightComponent* Light, float YCm)
	{
		Light->SetRelativeLocation(FVector(-664.0f, YCm, 385.0f));
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(28.0f);
		Light->SetAttenuationRadius(700.0f);
		Light->SetSourceRadius(10.0f);
		Light->SetLightColor(FLinearColor(1.0f, 0.65f, 0.20f), true);
		Light->bUseInverseSquaredFalloff = true;
		Light->SetCastShadows(false);
	};
	mLanternLightLeft = CreateDefaultSubobject<UPointLightComponent>(TEXT("DrawbridgeLanternLightL"));
	mLanternLightLeft->SetupAttachment(RootComponent);
	InitPierLight(mLanternLightLeft, -372.0f);

	mLanternLightRight = CreateDefaultSubobject<UPointLightComponent>(TEXT("DrawbridgeLanternLightR"));
	mLanternLightRight->SetupAttachment(RootComponent);
	InitPierLight(mLanternLightRight, 372.0f);

	// 6. Dual Proximity Detection (Satisfactory 1.2 VehicleSubsystem Detector + Pawn Overlap)
	// 16.0m vehicle approach lead & 9.0m Pioneer lead past EACH end ensure full touchdown ahead of fast traffic.
	mVehicleDetector = CreateDefaultSubobject<UFGVehicleDetectionComponent>(TEXT("DrawbridgeVehicleDetector"));
	mVehicleDetector->SetupAttachment(RootComponent);
	mVehicleDetector->SetRelativeLocation(FVector(0.0f, 0.0f, 220.0f));
	mVehicleDetector->InitBoxExtent(FVector(2400.0f, 500.0f, 420.0f));
	mVehicleDetector->SetMobility(EComponentMobility::Movable);
	mVehicleDetector->SetHiddenInGame(true);

	// NOTE: Never use Satisfactory's "OverlapOnlyPawn" profile here — DefaultEngine.ini edits
	// OverlapOnlyPawn to BLOCK BuildGun, Visibility, WorldStatic, and WeaponInstantHit!
	mPawnDetector = CreateDefaultSubobject<UBoxComponent>(TEXT("DrawbridgePawnDetector"));
	mPawnDetector->SetupAttachment(RootComponent);
	mPawnDetector->SetRelativeLocation(FVector(0.0f, 0.0f, 180.0f));
	mPawnDetector->InitBoxExtent(FVector(1700.0f, 440.0f, 240.0f));
	mPawnDetector->SetMobility(EComponentMobility::Movable);
	mPawnDetector->SetHiddenInGame(true);
	mPawnDetector->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	mPawnDetector->SetCollisionObjectType(ECC_WorldDynamic);
	mPawnDetector->SetCollisionResponseToAllChannels(ECR_Ignore);
	mPawnDetector->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	mPawnDetector->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Overlap);
	mPawnDetector->SetGenerateOverlapEvents(true);

	ApplyCollisionPolicy();
}

void AFFBuildableDrawbridgeBase::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mFrontPathNode);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mBackPathNode);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mBuiltInPathSegment);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mReversedPathDirection);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mDrawbridgeModeRaw);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mTargetOpen);
	DOREPLIFETIME(AFFBuildableDrawbridgeBase, mPartnerDrawbridge);
}

void AFFBuildableDrawbridgeBase::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || GbDrawbridgeHooksInstalled)
	{
		return;
	}
	GbDrawbridgeHooksInstalled = true;

	// Prevent accidental manual BuildGun dismantling of a drawbridge's owned built-in road segment
	// (static IFGDismantleInterface::Execute_CanDismantle has 0 ThisAdjustment on Win64 MSVC & LinuxServer).
	GDrawbridgeCanDismantleHandle = SUBSCRIBE_METHOD(
		IFGDismantleInterface::Execute_CanDismantle,
		[](auto& Scope, const UObject* Obj)
		{
			if (const AFGVehiclePathSegment* Seg = Cast<AFGVehiclePathSegment>(Obj))
			{
				if (const AFFBuildableDrawbridgeBase* OwnerBridge = Cast<AFFBuildableDrawbridgeBase>(Seg->GetOwner()))
				{
					if (IsValid(OwnerBridge)
						&& !OwnerBridge->IsActorBeingDestroyed()
						&& OwnerBridge->GetBuiltInPathSegment() == Seg)
					{
						Scope.Override(false);
					}
				}
			}
		});
}

void AFFBuildableDrawbridgeBase::UninstallRuntimeHooks()
{
	if (!GbDrawbridgeHooksInstalled)
	{
		return;
	}
	GbDrawbridgeHooksInstalled = false;
	if (GDrawbridgeCanDismantleHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(IFGDismantleInterface::Execute_CanDismantle, GDrawbridgeCanDismantleHandle);
		GDrawbridgeCanDismantleHandle.Reset();
	}
}

void AFFBuildableDrawbridgeBase::ConfigureCDOVisualsFor(AFFBuildableDrawbridgeBase* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}

	// Pre-load & root path node, path segment, and build mode classes on both Server & Client
	LoadAndKeepPersistentPathNodeClass();
	LoadAndKeepUniversalPathSegmentClass();
	LoadAndKeepDrawbridgeDefaultMode();
	LoadAndKeepDrawbridgeReversedMode();

	UStaticMesh* FrameMesh = LoadAndKeepDrawbridgeMesh(TargetCDO->mFrameMeshAssetPath);
	if (IsValid(FrameMesh) && IsValid(TargetCDO->mFrameMesh))
	{
		TargetCDO->mFrameMesh->SetStaticMesh(FrameMesh);
	}

	UStaticMesh* LeafMesh = LoadAndKeepDrawbridgeMesh(TargetCDO->mLeafMeshAssetPath);
	if (IsValid(LeafMesh) && IsValid(TargetCDO->mLeafMesh))
	{
		TargetCDO->mLeafMesh->SetStaticMesh(LeafMesh);
	}

	if (!IsRunningDedicatedServer())
	{
		UStaticMesh* WinchMesh = LoadAndKeepDrawbridgeMesh(kWinchDrumMeshPath);
		if (IsValid(WinchMesh) && IsValid(TargetCDO->mWinchDrumMesh))
		{
			TargetCDO->mWinchDrumMesh->SetStaticMesh(WinchMesh);
		}
		UStaticMesh* ChainMesh = LoadAndKeepDrawbridgeMesh(kChainMeshPath);
		if (IsValid(ChainMesh))
		{
			if (IsValid(TargetCDO->mChainMeshLeft))
			{
				TargetCDO->mChainMeshLeft->SetStaticMesh(ChainMesh);
			}
			if (IsValid(TargetCDO->mChainMeshRight))
			{
				TargetCDO->mChainMeshRight->SetStaticMesh(ChainMesh);
			}
		}

		// Pre-root the 3 status glow materials
		LoadAndKeepDrawbridgeMat(kGlowAutoMatPath);
		LoadAndKeepDrawbridgeMat(kGlowOpenMatPath);
		LoadAndKeepDrawbridgeMat(kGlowClosedMatPath);

		// Pose CDO lowered flat (Alpha = 1.0) so placement hologram shows exact 8x16m span!
		TargetCDO->ApplyKinematics(1.0f, true);
	}
	else
	{
		if (IsValid(TargetCDO->mLanternLightLeft))
		{
			TargetCDO->mLanternLightLeft->SetVisibility(false, false);
			TargetCDO->mLanternLightLeft->SetIntensity(0.0f);
		}
		if (IsValid(TargetCDO->mLanternLightRight))
		{
			TargetCDO->mLanternLightRight->SetVisibility(false, false);
			TargetCDO->mLanternLightRight->SetIntensity(0.0f);
		}
	}

	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO drawbridge visuals (Frame=%s, Leaf=%s)."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(FrameMesh) ? *FrameMesh->GetName() : TEXT("None"),
		IsValid(LeafMesh) ? *LeafMesh->GetName() : TEXT("None"));
}

void AFFBuildableDrawbridgeBase::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableWoodDrawbridge>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableStoneDrawbridge>());
}

void AFFBuildableDrawbridgeBase::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}

	if (UStaticMesh* FrameMesh = LoadAndKeepDrawbridgeMesh(mFrameMeshAssetPath))
	{
		if (IsValid(mFrameMesh) && mFrameMesh->GetStaticMesh() != FrameMesh)
		{
			mFrameMesh->SetStaticMesh(FrameMesh);
			if (!IsRunningDedicatedServer())
			{
				mFrameMesh->EmptyOverrideMaterials();
			}
		}
		if (!IsRunningDedicatedServer())
		{
			mLanternMaterialSlotIndex = INDEX_NONE;
			const TArray<FStaticMaterial>& Slots = FrameMesh->GetStaticMaterials();
			for (int32 Idx = 0; Idx < Slots.Num(); ++Idx)
			{
				const FString SlotName = Slots[Idx].MaterialSlotName.ToString();
				const FString MatName = IsValid(Slots[Idx].MaterialInterface) ? Slots[Idx].MaterialInterface->GetName() : FString();
				if (SlotName.Contains(TEXT("EmberGlow")) || MatName.Contains(TEXT("EmberGlow")))
				{
					mLanternMaterialSlotIndex = Idx;
					break;
				}
			}
		}
	}

	if (UStaticMesh* LeafMesh = LoadAndKeepDrawbridgeMesh(mLeafMeshAssetPath))
	{
		if (IsValid(mLeafMesh) && mLeafMesh->GetStaticMesh() != LeafMesh)
		{
			mLeafMesh->SetStaticMesh(LeafMesh);
			if (!IsRunningDedicatedServer())
			{
				mLeafMesh->EmptyOverrideMaterials();
			}
		}
	}

	if (!IsRunningDedicatedServer())
	{
		if (UStaticMesh* WinchMesh = LoadAndKeepDrawbridgeMesh(kWinchDrumMeshPath))
		{
			if (IsValid(mWinchDrumMesh) && mWinchDrumMesh->GetStaticMesh() != WinchMesh)
			{
				mWinchDrumMesh->SetStaticMesh(WinchMesh);
				mWinchDrumMesh->EmptyOverrideMaterials();
			}
		}
		if (UStaticMesh* ChainMesh = LoadAndKeepDrawbridgeMesh(kChainMeshPath))
		{
			if (IsValid(mChainMeshLeft) && mChainMeshLeft->GetStaticMesh() != ChainMesh)
			{
				mChainMeshLeft->SetStaticMesh(ChainMesh);
				mChainMeshLeft->EmptyOverrideMaterials();
			}
			if (IsValid(mChainMeshRight) && mChainMeshRight->GetStaticMesh() != ChainMesh)
			{
				mChainMeshRight->SetStaticMesh(ChainMesh);
				mChainMeshRight->EmptyOverrideMaterials();
			}
		}
	}
	else
	{
		if (IsValid(mWinchDrumMesh)) { mWinchDrumMesh->SetVisibility(false, false); }
		if (IsValid(mChainMeshLeft)) { mChainMeshLeft->SetVisibility(false, false); }
		if (IsValid(mChainMeshRight)) { mChainMeshRight->SetVisibility(false, false); }
		if (IsValid(mLanternLightLeft)) { mLanternLightLeft->SetVisibility(false, false); mLanternLightLeft->SetIntensity(0.0f); }
		if (IsValid(mLanternLightRight)) { mLanternLightRight->SetVisibility(false, false); mLanternLightRight->SetIntensity(0.0f); }
	}
}

void AFFBuildableDrawbridgeBase::PushCustomizationToMeshes(const FFactoryCustomizationData& CustomizationData)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	const FFactoryCustomizationData& EffectiveData =
		CustomizationData.IsInitialized() ? CustomizationData : GetCustomizationData_Native();

	ApplyMeshPrimitiveData(EffectiveData);
	ApplyCustomPrimitiveDataToMesh(mFrameMesh, EffectiveData, mColorSlot);
	ApplyCustomPrimitiveDataToMesh(mLeafMesh, EffectiveData, mColorSlot);
#else
	(void)CustomizationData;
#endif
}

void AFFBuildableDrawbridgeBase::ApplyCustomizationData_Native(const FFactoryCustomizationData& customizationData)
{
	Super::ApplyCustomizationData_Native(customizationData);
	PushCustomizationToMeshes(customizationData);
}

void AFFBuildableDrawbridgeBase::ApplyCollisionPolicy()
{
	const auto Policy = FantisDrawbridgeCore::ComputeCollisionPolicy(DecodeMode(mDrawbridgeModeRaw));

	// Fixed gatehouse frame: ECC_WorldDynamic so Satisfactory 1.2's WheeledVehicle path obstacle
	// sweeps (which block only ECC_WorldStatic) never reject paths passing through the 8m arch,
	// while still 100% blocking Pioneers, live vehicles, weapons, BuildGun, and [E] interaction.
	if (IsValid(mFrameMesh))
	{
		mFrameMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		mFrameMesh->SetCollisionObjectType(ECC_WorldDynamic);
		mFrameMesh->SetCollisionResponseToAllChannels(ECR_Block);
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel3, ECR_Ignore); // Resource
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel4, ECR_Ignore); // Clearance
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Ignore); // VehicleWheelQuery
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel10, ECR_Ignore); // ClearanceDetector
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel15, ECR_Ignore); // VehiclePath
	}

	if (IsValid(mVehiclePathFloorBox))
	{
		mVehiclePathFloorBox->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		mVehiclePathFloorBox->SetCollisionObjectType(ECC_WorldStatic);
		mVehiclePathFloorBox->SetCollisionResponseToAllChannels(ECR_Ignore);
		// Permanent invisible roadway floor for Satisfactory 1.2 Vehicle Path projection & validation
		mVehiclePathFloorBox->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		mVehiclePathFloorBox->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Block); // VehicleWheelQuery
		mVehiclePathFloorBox->SetCollisionResponseToChannel(ECC_GameTraceChannel5, ECR_Block); // BuildGun
		mVehiclePathFloorBox->SetCollisionResponseToChannel(ECC_GameTraceChannel9, ECR_Block); // WorldGrid
		mVehiclePathFloorBox->SetCollisionResponseToChannel(
			ECC_Vehicle, Policy.bInvisibleFloorBlocksVehicle ? ECR_Block : ECR_Ignore);
		// Never block Pawns so Pioneers cannot walk on invisible air when raised!
		mVehiclePathFloorBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	}

	if (IsValid(mLeafDeckCollisionBox))
	{
		mLeafDeckCollisionBox->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		mLeafDeckCollisionBox->SetCollisionObjectType(ECC_WorldDynamic);
		mLeafDeckCollisionBox->SetCollisionResponseToAllChannels(ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Pawn, Policy.bLeafBlocksPawn ? ECR_Block : ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Block);  // Projectile
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel6, ECR_Block);  // WeaponInstantHit
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel13, ECR_Block); // Interact
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(
			ECC_Vehicle, Policy.bLeafBlocksVehicle ? ECR_Block : ECR_Ignore);
		// Never trigger VehiclePath StaticObstacle or block BuildGun aiming at invisible floor
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel5, ECR_Ignore);
	}

	// Pawn/Vehicle Overlap Trigger: strictly overlap-only on Pawn + Vehicle so it NEVER
	// blocks BuildGun, Visibility, WorldStatic, or WeaponInstantHit traces!
	if (IsValid(mPawnDetector))
	{
		mPawnDetector->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		mPawnDetector->SetCollisionObjectType(ECC_WorldDynamic);
		mPawnDetector->SetCollisionResponseToAllChannels(ECR_Ignore);
		mPawnDetector->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
		mPawnDetector->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Overlap);
		mPawnDetector->SetGenerateOverlapEvents(true);
	}
}

AFFBuildableDrawbridgeBase* AFFBuildableDrawbridgeBase::FindFacingPartnerDrawbridge() const
{
	UWorld* World = GetWorld();
	if (!IsValid(World))
	{
		return nullptr;
	}
	const FVector MyLoc = GetActorLocation();
	const FVector MyFwd = GetActorForwardVector().GetSafeNormal2D();
	for (TActorIterator<AFFBuildableDrawbridgeBase> It(World); It; ++It)
	{
		AFFBuildableDrawbridgeBase* Other = *It;
		if (!IsValid(Other) || Other == this || Other->IsActorBeingDestroyed())
		{
			continue;
		}
		const FVector OtherLoc = Other->GetActorLocation();
		const FVector OtherFwd = Other->GetActorForwardVector().GetSafeNormal2D();
		if (FantisDrawbridgeCore::AreDrawbridgesFacingNoseToNose(
			MyLoc.X, MyLoc.Y, MyLoc.Z, MyFwd.X, MyFwd.Y,
			OtherLoc.X, OtherLoc.Y, OtherLoc.Z, OtherFwd.X, OtherFwd.Y))
		{
			return Other;
		}
	}
	return nullptr;
}

void AFFBuildableDrawbridgeBase::RefreshPartnerLink()
{
	if (!HasAuthority() || IsRunningCommandlet())
	{
		return;
	}
	AFFBuildableDrawbridgeBase* CurrentPartner = mPartnerDrawbridge.Get();
	if (CurrentPartner && (!IsValid(CurrentPartner) || CurrentPartner->IsActorBeingDestroyed()))
	{
		mPartnerDrawbridge.Reset();
		CurrentPartner = nullptr;
	}
	if (!IsValid(CurrentPartner))
	{
		if (AFFBuildableDrawbridgeBase* Found = FindFacingPartnerDrawbridge())
		{
			LinkFacingPartner(Found);
			Found->LinkFacingPartner(this);
			UE_LOG(LogFantisFactory, Log,
				TEXT("%s: Paired nose-to-nose with partner drawbridge '%s' (32m synchronized bascule crossing)."),
				*GetName(), *Found->GetName());
		}
	}
}

bool AFFBuildableDrawbridgeBase::IsLocalPresenceDetected() const
{
	const bool bVehicleNow =
		mVehicleOverlappingFlag || (IsValid(mVehicleDetector) && mVehicleDetector->IsOverlappingAnyVehicles());
	if (bVehicleNow)
	{
		return true;
	}
	for (const TWeakObjectPtr<APawn>& WeakPawn : mOverlappingPawns)
	{
		if (WeakPawn.IsValid())
		{
			return true;
		}
	}
	return false;
}

void AFFBuildableDrawbridgeBase::LinkFacingPartner(AFFBuildableDrawbridgeBase* Partner)
{
	if (!IsValid(Partner) || Partner == this || Partner->IsActorBeingDestroyed())
	{
		return;
	}
	if (mPartnerDrawbridge.Get() == Partner)
	{
		return;
	}
	if (HasAuthority())
	{
		FlushNetDormancy();
	}
	mPartnerDrawbridge = Partner;
	if (HasAuthority())
	{
		ForceNetUpdate();
	}
}

void AFFBuildableDrawbridgeBase::UnlinkFacingPartner(AFFBuildableDrawbridgeBase* Partner, bool bTransferBackNodeOwnership)
{
	bool bChanged = false;
	if (mPartnerDrawbridge.Get() == Partner)
	{
		if (HasAuthority())
		{
			FlushNetDormancy();
		}
		mPartnerDrawbridge.Reset();
		bChanged = true;
	}
	if (bTransferBackNodeOwnership && IsValid(mBackPathNode))
	{
		mOwnsBackPathNode = true;
	}
	if (bChanged && HasAuthority())
	{
		ForceNetUpdate();
	}
}

void AFFBuildableDrawbridgeBase::ApplySyncedModeFromPartner(uint8 NewModeRaw)
{
	if (!HasAuthority() || mDrawbridgeModeRaw == NewModeRaw)
	{
		return;
	}
	FlushNetDormancy();
	mDrawbridgeModeRaw = NewModeRaw;
	const auto NextMode = DecodeMode(mDrawbridgeModeRaw);

	AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get();
	const bool bAnyPresent = IsLocalPresenceDetected()
		|| (IsValid(Partner) && !Partner->IsActorBeingDestroyed() && Partner->IsLocalPresenceDetected());
	mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(NextMode, bAnyPresent, 0.0f, mAutoState);

	const bool bTargetChanged = (mTargetOpen != mAutoState.bDesiredOpen);
	mTargetOpen = mAutoState.bDesiredOpen;
	OnRep_DrawbridgeMode();
	if (bTargetChanged)
	{
		OnRep_TargetOpen();
	}
	ForceNetUpdate();
}

void AFFBuildableDrawbridgeBase::EnsureBuiltInVehiclePath()
{
	if (!HasAuthority() || IsRunningCommandlet() || GetBlueprintDesigner() != nullptr)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!IsValid(World) || World->bIsTearingDown)
	{
		return;
	}

	// Discover & bidirectionally link any nose-to-nose facing partner drawbridge (32m double-leaf span)
	RefreshPartnerLink();
	AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get();

	TSubclassOf<AFGVehiclePathNode> NodeClass = LoadAndKeepPersistentPathNodeClass();
	if (!IsValid(NodeClass))
	{
		return;
	}

	const FTransform MyXform = GetActorTransform();
	const FVector FrontWorldLoc = MyXform.TransformPosition(FVector(kFrontPathNodeXCm, 0.0f, kPathNodeSurfaceZCm));
	const FVector BackWorldLoc = MyXform.TransformPosition(FVector(kBackPathNodeXCm, 0.0f, kPathNodeSurfaceZCm));

	auto SpawnPersistentNode = [&](const FVector& WorldLoc) -> AFGVehiclePathNode*
	{
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		SpawnParams.Owner = this;
		const FTransform NodeXform(MyXform.GetRotation(), WorldLoc);
		return World->SpawnActor<AFGVehiclePathNode>(NodeClass, NodeXform, SpawnParams);
	};

	bool bSpawnedAnyNode = false;
	if (!IsValid(mFrontPathNode))
	{
		mFrontPathNode = SpawnPersistentNode(FrontWorldLoc);
		bSpawnedAnyNode = IsValid(mFrontPathNode);
	}
	if (!IsValid(mBackPathNode))
	{
		// If a facing partner already has a center node at the seam, weld directly onto it
		// so both halves share one unbroken 32m Universal Vehicle Path!
		if (IsValid(Partner) && IsValid(Partner->GetBackPathNode()))
		{
			mBackPathNode = Partner->GetBackPathNode();
			mOwnsBackPathNode = false;
			// Ensure continuous traffic flow through the shared center node (never head-on)
			mReversedPathDirection = FantisDrawbridgeCore::ResolvePairedPathReversed(
				Partner->IsPathDirectionReversed(), mReversedPathDirection);
		}
		else
		{
			mBackPathNode = SpawnPersistentNode(BackWorldLoc);
			mOwnsBackPathNode = true;
			bSpawnedAnyNode = bSpawnedAnyNode || IsValid(mBackPathNode);
		}
	}

	if (!IsValid(mFrontPathNode) || !IsValid(mBackPathNode))
	{
		return;
	}

	if (!IsValid(mBuiltInPathSegment))
	{
		CreateOrAdoptBuiltInSegment(false);
	}
	else if (mBuiltInPathSegment->GetOwner() != this)
	{
		mBuiltInPathSegment->SetOwner(this);
	}

	if (bSpawnedAnyNode || IsValid(mBuiltInPathSegment))
	{
		ForceNetUpdate();
	}
}

void AFFBuildableDrawbridgeBase::CreateOrAdoptBuiltInSegment(bool bRefreshVisualization)
{
	if (!HasAuthority() || !IsValid(mFrontPathNode) || !IsValid(mBackPathNode))
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!IsValid(World))
	{
		return;
	}

	AFGVehiclePathNode* DesiredStart = mReversedPathDirection ? mBackPathNode.Get() : mFrontPathNode.Get();
	AFGVehiclePathNode* DesiredEnd = mReversedPathDirection ? mFrontPathNode.Get() : mBackPathNode.Get();

	if (AFGVehiclePathSegment* ExistingDesired = DesiredStart->FindConnectionArrivingToNode(DesiredEnd))
	{
		mBuiltInPathSegment = ExistingDesired;
	}
	else if (!bRefreshVisualization)
	{
		// On initial load / adoption, respect an opposite manually-redrawn segment if one already exists
		if (AFGVehiclePathSegment* ExistingOpposite = DesiredEnd->FindConnectionArrivingToNode(DesiredStart))
		{
			mBuiltInPathSegment = ExistingOpposite;
			mReversedPathDirection = !mReversedPathDirection;
		}
	}

	if (!IsValid(mBuiltInPathSegment))
	{
		if (TSubclassOf<AFGVehiclePathSegment> SegClass = LoadAndKeepUniversalPathSegmentClass())
		{
			const FVector StartLoc = DesiredStart->GetActorLocation();
			const FVector EndLoc = DesiredEnd->GetActorLocation();
			const FVector WorldDelta = EndLoc - StartLoc;

			// Unrotated segment transform with spline points in local (= world offset) space
			const FTransform SegTransform(FQuat::Identity, StartLoc);
			if (AFGVehiclePathSegment* NewSeg = World->SpawnActorDeferred<AFGVehiclePathSegment>(
				SegClass, SegTransform, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
			{
				TArray<FSplinePointData> Points;
				Points.Reserve(2);
				Points.Emplace(FVector::ZeroVector, WorldDelta, WorldDelta);
				Points.Emplace(WorldDelta, WorldDelta, WorldDelta);

				NewSeg->SetNodeConnections(DesiredStart, DesiredEnd);
				NewSeg->SetSplinePointsAndValidatePath(Points);
				NewSeg->FinishSpawning(SegTransform);
				mBuiltInPathSegment = NewSeg;

				UE_LOG(LogFantisFactory, Log,
					TEXT("%s: Created built-in Universal Vehicle Path segment (Reversed=%d, SharedCenter=%d)."),
					*GetName(), mReversedPathDirection ? 1 : 0, mOwnsBackPathNode ? 0 : 1);
			}
		}
	}

	if (IsValid(mBuiltInPathSegment) && mBuiltInPathSegment->GetOwner() != this)
	{
		mBuiltInPathSegment->SetOwner(this);
	}

	if (bRefreshVisualization)
	{
		if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(this))
		{
			VehicleSys->RequestFullVisualizationUpdate();
		}
	}
}

void AFFBuildableDrawbridgeBase::SetDrawbridgeModeAuthoritative(uint8 NewModeRaw, bool bSyncPartner)
{
	if (!HasAuthority())
	{
		return;
	}
	const uint8 ClampedRaw = static_cast<uint8>(DecodeMode(NewModeRaw));
	if (mDrawbridgeModeRaw != ClampedRaw)
	{
		FlushNetDormancy();
		mDrawbridgeModeRaw = ClampedRaw;
		const auto NextMode = DecodeMode(mDrawbridgeModeRaw);

		AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get();
		const bool bPartnerPresent = IsValid(Partner) && !Partner->IsActorBeingDestroyed() && Partner->IsLocalPresenceDetected();
		const bool bAnyPresent = IsLocalPresenceDetected() || bPartnerPresent;
		mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(NextMode, bAnyPresent, 0.0f, mAutoState);

		const bool bTargetChanged = (mTargetOpen != mAutoState.bDesiredOpen);
		mTargetOpen = mAutoState.bDesiredOpen;

		OnRep_DrawbridgeMode();
		if (bTargetChanged)
		{
			OnRep_TargetOpen();
		}
		ForceNetUpdate();
	}

	if (bSyncPartner)
	{
		RefreshPartnerLink();
		if (AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get())
		{
			if (IsValid(Partner) && !Partner->IsActorBeingDestroyed())
			{
				Partner->SetDrawbridgeModeAuthoritative(ClampedRaw, false);
			}
		}
	}
}

void AFFBuildableDrawbridgeBase::ReverseRoadDirectionAuthoritative(bool bSyncPartner)
{
	if (!HasAuthority())
	{
		return;
	}
	RefreshPartnerLink();
	if (!IsValid(mFrontPathNode) || !IsValid(mBackPathNode))
	{
		EnsureBuiltInVehiclePath();
	}
	if (!IsValid(mFrontPathNode) || !IsValid(mBackPathNode))
	{
		return;
	}

	TArray<TWeakObjectPtr<AFGWheeledVehicle>> AffectedVehicles;
	if (IsValid(mBuiltInPathSegment) && !mBuiltInPathSegment->IsActorBeingDestroyed())
	{
		for (AFGWheeledVehicle* Veh : mBuiltInPathSegment->GetVehicles())
		{
			if (IsValid(Veh))
			{
				AffectedVehicles.AddUnique(Veh);
			}
		}
		mBuiltInPathSegment->Destroy();
	}
	mBuiltInPathSegment = nullptr;

	FlushNetDormancy();
	mReversedPathDirection = !mReversedPathDirection;
	CreateOrAdoptBuiltInSegment(true);

	for (const TWeakObjectPtr<AFGWheeledVehicle>& WeakVeh : AffectedVehicles)
	{
		if (AFGWheeledVehicle* Veh = WeakVeh.Get())
		{
			if (AFGVehiclePathSegment* NewSeg = Veh->CalculateCurrentVehiclePathSegmentFromVehicleLocation())
			{
				Veh->SetCurrentVehiclePathSegment(NewSeg, false);
			}
		}
	}

	OnRep_ReversedPathDirection();
	ForceNetUpdate();

	UE_LOG(LogFantisFactory, Log,
		TEXT("%s: Reversed built-in Vehicle Path direction (Reversed=%d, SyncPartner=%d)."),
		*GetName(), mReversedPathDirection ? 1 : 0, bSyncPartner ? 1 : 0);

	if (bSyncPartner)
	{
		if (AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get())
		{
			if (IsValid(Partner) && !Partner->IsActorBeingDestroyed())
			{
				Partner->ReverseRoadDirectionAuthoritative(false);
			}
		}
	}
}

void AFFBuildableDrawbridgeBase::CleanupBuiltInVehiclePathOnDismantle()
{
	if (!HasAuthority() || mCleanedUpPathOnDismantle || GetBlueprintDesigner() != nullptr)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!IsValid(World) || World->bIsTearingDown)
	{
		return;
	}
	mCleanedUpPathOnDismantle = true;

	// Destroy our built-in bridge segment first so it detaches cleanly from both nodes
	if (IsValid(mBuiltInPathSegment) && !mBuiltInPathSegment->IsActorBeingDestroyed())
	{
		mBuiltInPathSegment->Destroy();
	}
	mBuiltInPathSegment = nullptr;

	// Preserve any external player-built road segments snapped to our front node
	DetachAndMigrateExternalNodeConnections(mFrontPathNode, this);
	if (IsValid(mFrontPathNode) && !mFrontPathNode->IsActorBeingDestroyed())
	{
		mFrontPathNode->Destroy();
	}
	mFrontPathNode = nullptr;

	// Handle shared center node cleanly if paired with a living nose-to-nose partner
	AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get();
	const bool bPartnerSharesBackNode =
		IsValid(Partner) && !Partner->IsActorBeingDestroyed() && (Partner->GetBackPathNode() == mBackPathNode);
	if (IsValid(Partner))
	{
		Partner->UnlinkFacingPartner(this, bPartnerSharesBackNode && mOwnsBackPathNode);
	}
	mPartnerDrawbridge.Reset();

	if (!bPartnerSharesBackNode && mOwnsBackPathNode)
	{
		DetachAndMigrateExternalNodeConnections(mBackPathNode, this);
		if (IsValid(mBackPathNode) && !mBackPathNode->IsActorBeingDestroyed())
		{
			mBackPathNode->Destroy();
		}
	}
	mBackPathNode = nullptr;
}

void AFFBuildableDrawbridgeBase::GetChildDismantleActors_Implementation(TArray<AActor*>& out_ChildDismantleActors) const
{
	Super::GetChildDismantleActors_Implementation(out_ChildDismantleActors);
	// Built-in bridge segment is protected against manual dismantle (CanDismantle=false) and
	// both the segment and path nodes are cleaned up safely in Dismantle_Implementation.
}

void AFFBuildableDrawbridgeBase::Dismantle_Implementation()
{
	CleanupBuiltInVehiclePathOnDismantle();
	Super::Dismantle_Implementation();
}

void AFFBuildableDrawbridgeBase::ApplyModeVisualFeedback()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}

	const auto Mode = DecodeMode(mDrawbridgeModeRaw);
	const TCHAR* MatPath = kGlowAutoMatPath;
	FLinearColor LightColor(1.0f, 0.68f, 0.22f); // Warm Amber/Gold = Auto
	if (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen)
	{
		MatPath = kGlowOpenMatPath;
		LightColor = FLinearColor(0.18f, 0.96f, 0.42f); // Emerald = Always Open
	}
	else if (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysClosed)
	{
		MatPath = kGlowClosedMatPath;
		LightColor = FLinearColor(1.0f, 0.16f, 0.14f); // Crimson = Always Closed
	}

	if (mLanternMaterialSlotIndex != INDEX_NONE && IsValid(mFrameMesh))
	{
		if (UMaterialInterface* GlowMat = LoadAndKeepDrawbridgeMat(MatPath))
		{
			mFrameMesh->SetMaterial(mLanternMaterialSlotIndex, GlowMat);
		}
	}
	if (IsValid(mLanternLightLeft))
	{
		mLanternLightLeft->SetLightColor(LightColor, true);
	}
	if (IsValid(mLanternLightRight))
	{
		mLanternLightRight->SetLightColor(LightColor, true);
	}
#endif
}

void AFFBuildableDrawbridgeBase::ApplyKinematics(float SmoothedAlpha, bool bUpdateClientCosmetics)
{
	const float LeafPitchDeg = FantisDrawbridgeCore::ComputeLeafPitchDeg(SmoothedAlpha);
	if (IsValid(mLeafPivot))
	{
		mLeafPivot->SetRelativeRotation(FRotator(LeafPitchDeg, 0.0f, 0.0f));
	}

	if (!bUpdateClientCosmetics || IsRunningDedicatedServer())
	{
		return;
	}

	const float WinchAngleDeg = FantisDrawbridgeCore::ComputeWinchAngleDeg(SmoothedAlpha);
	if (IsValid(mWinchDrumMesh))
	{
		mWinchDrumMesh->SetRelativeRotation(FRotator(WinchAngleDeg, 0.0f, 0.0f));
	}

	const auto ChainPose = FantisDrawbridgeCore::ComputeChainPoseXZ(
		kPivotXCm,
		kPivotZCm,
		kLeafChainAnchorXCm,
		kLeafChainAnchorZCm,
		kWinchXCm,
		kWinchZCm,
		LeafPitchDeg,
		kChainBaseLengthCm);

	const FRotator ChainRot(ChainPose.PitchDeg, 0.0f, 0.0f);
	const FVector ChainScale(ChainPose.ScaleX, 1.0f, 1.0f);
	if (IsValid(mChainMeshLeft))
	{
		mChainMeshLeft->SetRelativeLocationAndRotation(FVector(kWinchXCm, -kChainYCm, kWinchZCm), ChainRot);
		mChainMeshLeft->SetRelativeScale3D(ChainScale);
	}
	if (IsValid(mChainMeshRight))
	{
		mChainMeshRight->SetRelativeLocationAndRotation(FVector(kWinchXCm, kChainYCm, kWinchZCm), ChainRot);
		mChainMeshRight->SetRelativeScale3D(ChainScale);
	}
}

void AFFBuildableDrawbridgeBase::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
		ApplyCollisionPolicy();
	}
}

void AFFBuildableDrawbridgeBase::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
}

void AFFBuildableDrawbridgeBase::BeginPlay()
{
	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();

	Super::BeginPlay();

	// Re-apply after Super::BeginPlay in case base foundation init adjusted materials/collision
	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
	PushCustomizationToMeshes(GetCustomizationData_Native());

	if (HasAuthority())
	{
		if (IsValid(mVehicleDetector))
		{
			mVehicleDetector->OnOverlappingAnyVehiclesChanged.AddUObject(
				this, &AFFBuildableDrawbridgeBase::HandleVehicleOverlapChanged);
			mVehicleOverlappingFlag = mVehicleDetector->IsOverlappingAnyVehicles();
		}
		if (IsValid(mPawnDetector))
		{
			mPawnDetector->OnComponentBeginOverlap.AddDynamic(
				this, &AFFBuildableDrawbridgeBase::HandlePawnOverlapBegin);
			mPawnDetector->OnComponentEndOverlap.AddDynamic(
				this, &AFFBuildableDrawbridgeBase::HandlePawnOverlapEnd);

			TArray<AActor*> InitialActors;
			mPawnDetector->GetOverlappingActors(InitialActors, APawn::StaticClass());
			for (AActor* Overlapping : InitialActors)
			{
				if (APawn* Pawn = Cast<APawn>(Overlapping))
				{
					mOverlappingPawns.Add(Pawn);
				}
			}
		}

		const bool bAnyPresent = mVehicleOverlappingFlag || (mOverlappingPawns.Num() > 0);
		mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
			DecodeMode(mDrawbridgeModeRaw), bAnyPresent, 0.0f, mAutoState);
		mTargetOpen = mAutoState.bDesiredOpen;

		// Spawn persistent Front & Back snap nodes + built-in Universal Vehicle Path segment
		EnsureBuiltInVehiclePath();
	}

	if (!mInitializedPose)
	{
		const auto Mode = DecodeMode(mDrawbridgeModeRaw);
		mOpenProgress = (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen || mTargetOpen) ? 1.0f : 0.0f;
		mInitializedPose = true;
	}
	ApplyKinematics(FantisDrawbridgeCore::SmoothStep01(mOpenProgress), !IsRunningDedicatedServer());
}

void AFFBuildableDrawbridgeBase::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		CleanupBuiltInVehiclePathOnDismantle();
	}
	else if (AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get())
	{
		Partner->UnlinkFacingPartner(this, false);
		mPartnerDrawbridge.Reset();
	}
	if (IsValid(mVehicleDetector))
	{
		mVehicleDetector->OnOverlappingAnyVehiclesChanged.RemoveAll(this);
	}
	mOverlappingPawns.Reset();
	Super::EndPlay(EndPlayReason);
}

void AFFBuildableDrawbridgeBase::PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion)
{
	Super::PostLoadGame_Implementation(saveVersion, gameVersion);
	const auto Mode = DecodeMode(mDrawbridgeModeRaw);
	if (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen)
	{
		mTargetOpen = true;
		mOpenProgress = 1.0f;
	}
	else if (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysClosed)
	{
		mTargetOpen = false;
		mOpenProgress = 0.0f;
	}
	else
	{
		mOpenProgress = mTargetOpen ? 1.0f : 0.0f;
	}
	mInitializedPose = true;

	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
	PushCustomizationToMeshes(GetCustomizationData_Native());
	ApplyKinematics(FantisDrawbridgeCore::SmoothStep01(mOpenProgress), !IsRunningDedicatedServer());

	if (HasAuthority())
	{
		RefreshPartnerLink();
		EnsureBuiltInVehiclePath();
	}
}

void AFFBuildableDrawbridgeBase::HandleVehicleOverlapChanged(bool bIsOverlapping)
{
	mVehicleOverlappingFlag = bIsOverlapping;
}

void AFFBuildableDrawbridgeBase::HandlePawnOverlapBegin(
	UPrimitiveComponent* OverlappedComp,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex,
	bool bFromSweep,
	const FHitResult& SweepResult)
{
	(void)OverlappedComp;
	(void)OtherComp;
	(void)OtherBodyIndex;
	(void)bFromSweep;
	(void)SweepResult;
	if (APawn* Pawn = Cast<APawn>(OtherActor))
	{
		mOverlappingPawns.Add(Pawn);
	}
}

void AFFBuildableDrawbridgeBase::HandlePawnOverlapEnd(
	UPrimitiveComponent* OverlappedComp,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex)
{
	(void)OverlappedComp;
	(void)OtherComp;
	(void)OtherBodyIndex;
	if (APawn* Pawn = Cast<APawn>(OtherActor))
	{
		mOverlappingPawns.Remove(Pawn);
	}
}

void AFFBuildableDrawbridgeBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (HasAuthority())
	{
		// Prune any destroyed or invalidated pawn references
		for (auto It = mOverlappingPawns.CreateIterator(); It; ++It)
		{
			if (!It->IsValid())
			{
				It.RemoveCurrent();
			}
		}

		// Combine local detection with any nose-to-nose partner drawbridge so both halves lower/raise in unison!
		AFFBuildableDrawbridgeBase* Partner = mPartnerDrawbridge.Get();
		if (mPartnerDrawbridge.IsStale() || (Partner && Partner->IsActorBeingDestroyed()))
		{
			mPartnerDrawbridge.Reset();
			Partner = nullptr;
		}
		const bool bPartnerPresent = IsValid(Partner) && Partner->IsLocalPresenceDetected();
		const bool bAnyPresent = IsLocalPresenceDetected() || bPartnerPresent;

		mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
			DecodeMode(mDrawbridgeModeRaw), bAnyPresent, DeltaSeconds, mAutoState);

		if (mTargetOpen != mAutoState.bDesiredOpen)
		{
			FlushNetDormancy();
			mTargetOpen = mAutoState.bDesiredOpen;
			OnRep_TargetOpen();
			ForceNetUpdate();
		}
	}

	const float PrevProgress = mOpenProgress;
	mOpenProgress = FantisDrawbridgeCore::StepOpenProgress(mOpenProgress, mTargetOpen, DeltaSeconds);

	if (!FMath::IsNearlyEqual(PrevProgress, mOpenProgress, KINDA_SMALL_NUMBER))
	{
		ApplyKinematics(FantisDrawbridgeCore::SmoothStep01(mOpenProgress), !IsRunningDedicatedServer());

#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			// Play heavy mechanical landing thud when the bridge seats onto the far-bank sill
			if (PrevProgress < 0.99f && mOpenProgress >= 0.99f)
			{
				const FVector FarSillWorld = GetActorTransform().TransformPosition(FVector(760.0f, 0.0f, 50.0f));
				FFantisAudioPatcher::PlayOneShotAtLocation(
					GetWorld(),
					kSfxLandThudPath,
					FarSillWorld,
					EFantisAudioBus::Foley,
					EFantisAttenuationPreset::MachineLarge,
					0.92f,
					1.0f);
			}
		}
#endif
	}
}

void AFFBuildableDrawbridgeBase::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	// Opens the compact Fortress Drawbridge Control Panel (UFFDrawbridgeInteractWidget)
	// so players can set Mode or Reverse Road Direction anytime (standing, crouched, or flying).
	Super::OnUse_Implementation(byCharacter, state);
}

void AFFBuildableDrawbridgeBase::OnRep_ReversedPathDirection()
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && mInitializedPose && GetWorld())
	{
		if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(this))
		{
			VehicleSys->RequestFullVisualizationUpdate();
		}
		const FVector WinchWorld = GetActorTransform().TransformPosition(FVector(kWinchXCm, 0.0f, 220.0f));
		FFantisAudioPatcher::PlayOneShotAtLocation(
			GetWorld(),
			kSfxModeClickPath,
			WinchWorld,
			EFantisAudioBus::Foley,
			EFantisAttenuationPreset::MachineSmall,
			0.88f,
			0.92f);
	}
#endif
}

void AFFBuildableDrawbridgeBase::OnRep_DrawbridgeMode()
{
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && mInitializedPose && GetWorld())
	{
		const FVector WinchWorld = GetActorTransform().TransformPosition(FVector(kWinchXCm, 0.0f, 220.0f));
		FFantisAudioPatcher::PlayOneShotAtLocation(
			GetWorld(),
			kSfxModeClickPath,
			WinchWorld,
			EFantisAudioBus::Foley,
			EFantisAttenuationPreset::MachineSmall,
			0.88f,
			1.0f);
	}
#endif
}

void AFFBuildableDrawbridgeBase::OnRep_TargetOpen()
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && mInitializedPose && GetWorld())
	{
		const double Now = FPlatformTime::Seconds();
		if ((Now - mLastWinchSfxSec) > 0.35)
		{
			mLastWinchSfxSec = Now;
			const FVector WinchWorld = GetActorTransform().TransformPosition(FVector(kWinchXCm, 0.0f, 520.0f));
			const float Pitch = mTargetOpen ? 0.94f : 1.06f;
			FFantisAudioPatcher::PlayOneShotAtLocation(
				GetWorld(),
				kSfxWinchMovePath,
				WinchWorld,
				EFantisAudioBus::Foley,
				EFantisAttenuationPreset::MachineLarge,
				0.90f,
				Pitch);
		}
	}
#endif
}

FText AFFBuildableDrawbridgeBase::GetLookAtDecription_Implementation(
	AFGCharacterPlayer* byCharacter,
	const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));

	const auto CurMode = DecodeMode(mDrawbridgeModeRaw);
	const TCHAR* PairSuffix = mPartnerDrawbridge.IsValid() ? TEXT(" [32m Paired]") : TEXT("");
	const TCHAR* RoadDirLabel = mReversedPathDirection ? TEXT("Reversed") : TEXT("Outward");

	// Single-line formatting required by Satisfactory's 3-column Look-At HorizontalBox
	const FString Desc = FString::Printf(
		TEXT("Press [%s] to Configure (%s%s — Mode: %s | Road: %s)"),
		*KeyText.ToString(),
		mDrawbridgeLabel,
		PairSuffix,
		UTF8_TO_TCHAR(FantisDrawbridgeCore::ModeDisplayName(CurMode)),
		RoadDirLabel);
	return FText::FromString(Desc);
}

// ===========================================================================
// Concrete Drawbridge Variants
// ===========================================================================

AFFBuildableWoodDrawbridge::AFFBuildableWoodDrawbridge()
{
	mFrameMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Wood_Frame.SM_FF_Drawbridge_Wood_Frame");
	mLeafMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Wood_Leaf.SM_FF_Drawbridge_Wood_Leaf");
	mDrawbridgeLabel = TEXT("Timber Moat Drawbridge");

	mDisplayName = NSLOCTEXT("FantisFactory", "Build_WoodDrawbridge_Name", "Timber Moat Drawbridge");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_WoodDrawbridge_Desc",
		"An 8m x 16m oak-and-wrought-iron castle drawbridge with rotating chain windlass and reversible built-in Universal Vehicle Path (press [R] while placing to reverse road direction). Snaps nose-to-nose for a synchronized 32m crossing; press [E] anytime to configure Mode or Reverse Road Direction.");
}

AFFBuildableStoneDrawbridge::AFFBuildableStoneDrawbridge()
{
	mFrameMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Stone_Frame.SM_FF_Drawbridge_Stone_Frame");
	mLeafMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Drawbridge_Stone_Leaf.SM_FF_Drawbridge_Stone_Leaf");
	mDrawbridgeLabel = TEXT("Fortress Stone Drawbridge");

	mDisplayName = NSLOCTEXT("FantisFactory", "Build_StoneDrawbridge_Name", "Fortress Stone Drawbridge");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_StoneDrawbridge_Desc",
		"A monumental 8m x 16m crenellated ashlar-stone and iron-armored castle drawbridge with rotating chain windlass and reversible built-in Universal Vehicle Path (press [R] while placing to reverse road direction). Snaps nose-to-nose for a synchronized 32m crossing; press [E] anytime to configure Mode or Reverse Road Direction.");
}
