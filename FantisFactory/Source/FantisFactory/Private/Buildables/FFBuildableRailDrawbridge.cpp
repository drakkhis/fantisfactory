#include "Buildables/FFBuildableRailDrawbridge.h"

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
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FactoryGame.h"
#include "FGCharacterPlayer.h"
#include "FGFactoryColoringTypes.h"
#include "FGPlayerController.h"
#include "FGRailroadSubsystem.h"
#include "FGRailroadTrackConnectionComponent.h"
#include "FGRailroadVehicle.h"
#include "FGRailroadVehicleMovementComponent.h"
#include "FGSplineCollisionComponent.h"
#include "FGSwatchGroup.h"
#include "FGTrain.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"

namespace
{
// 16m wide x 24m long Railway Bascule Drawbridge geometry constants (cm)
constexpr float kRailWidthCm = 1600.0f;
constexpr float kRailDepthCm = 2400.0f;
constexpr float kRailHeightCm = 100.0f;
constexpr float kRailTrackSurfaceZCm = 50.0f;

constexpr float kRailPivotXCm = -1060.0f;
constexpr float kRailPivotZCm = 20.0f;
constexpr float kRailWinchXCm = -1100.0f;
constexpr float kRailWinchZCm = 1140.0f;
constexpr float kRailChainYCm = 415.0f;
constexpr float kRailLeafChainAnchorXCm = 1180.0f;
constexpr float kRailLeafChainAnchorZCm = 310.0f;
constexpr float kRailChainBaseLengthCm = 1200.0f;

constexpr const TCHAR* kRailFrameMeshPath =
	TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RailDrawbridge_Frame.SM_FF_RailDrawbridge_Frame");
constexpr const TCHAR* kRailLeafMeshPath =
	TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RailDrawbridge_Leaf.SM_FF_RailDrawbridge_Leaf");
constexpr const TCHAR* kRailWinchMeshPath =
	TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RailDrawbridge_WinchDrum.SM_FF_RailDrawbridge_WinchDrum");
constexpr const TCHAR* kRailChainMeshPath =
	TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RailDrawbridge_Chain.SM_FF_RailDrawbridge_Chain");

constexpr const TCHAR* kVanillaIntegratedTrackClassPath =
	TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Build_RailroadTrackIntegrated.Build_RailroadTrackIntegrated_C");

constexpr const TCHAR* kRailGlowAutoMatPath = TEXT("/FantisFactory/Materials/MI_FF_SunGoldGlow.MI_FF_SunGoldGlow");
constexpr const TCHAR* kRailGlowOpenMatPath = TEXT("/FantisFactory/Materials/MI_FF_EmeraldRuneGlow.MI_FF_EmeraldRuneGlow");
constexpr const TCHAR* kRailGlowClosedMatPath = TEXT("/FantisFactory/Materials/MI_FF_RubyBerryGlow.MI_FF_RubyBerryGlow");

constexpr const TCHAR* kRailSfxWinchPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Winch_01.SW_FF_Drawbridge_Winch_01");
constexpr const TCHAR* kRailSfxThudPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Thud_01.SW_FF_Drawbridge_Thud_01");
constexpr const TCHAR* kRailSfxClickPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Drawbridge_Click_01.SW_FF_Drawbridge_Click_01");

TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedRailDrawbridgeMeshes;
TMap<FString, TWeakObjectPtr<UMaterialInterface>> GCachedRailDrawbridgeMats;

UStaticMesh* LoadAndKeepRailBridgeMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UStaticMesh>* Found = GCachedRailDrawbridgeMeshes.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFBuildableRailDrawbridge: Failed to load mesh '%s'."), AssetPath);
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
	GCachedRailDrawbridgeMeshes.Add(Key, Loaded);
	return Loaded;
}

UMaterialInterface* LoadAndKeepRailBridgeMat(const TCHAR* AssetPath)
{
	if (IsRunningDedicatedServer() || !AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UMaterialInterface>* Found = GCachedRailDrawbridgeMats.Find(Key))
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
		GCachedRailDrawbridgeMats.Add(Key, Loaded);
	}
	return Loaded;
}

void AppendRailSoftClearance(TArray<FFGClearanceData>& OutList, const FVector& MinCm, const FVector& MaxCm)
{
	FFGClearanceData Entry;
	Entry.Type = EClearanceType::CT_Soft;
	Entry.ClearanceBox = FBox(MinCm, MaxCm);
	Entry.RelativeTransform = FTransform::Identity;
	OutList.Add(MoveTemp(Entry));
}

FantisDrawbridgeCore::EDrawbridgeMode DecodeRailMode(uint8 RawValue)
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

void ApplyRailCustomPrimitiveDataToMesh(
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
		// Write strictly indices 0..10 (CDI_LastPlusOne = 11); never touch index 19 (spline data range).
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
} // namespace

// ===========================================================================
// AFFRailDrawbridgeTrack
// ===========================================================================

AFFRailDrawbridgeTrack::AFFRailDrawbridgeTrack()
{
	mMeshLength = 1200.0f;
	mIsOwnedByPlatform = true;
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;
	mSkipBuildEffect = true;

	// Configure vanilla RailroadTrack query collision before Super::BeginPlay() calls
	// SetupCollisionInfo() + mCollisionComponent->RegisterComponent() -> CreatePhysics().
	ApplyInvisibleTrackCollisionPolicy();
}

void AFFRailDrawbridgeTrack::ConfigureCDOFromVanillaIntegratedTrack()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	AFFRailDrawbridgeTrack* TrackCDO = GetMutableDefault<AFFRailDrawbridgeTrack>();
	if (!IsValid(TrackCDO))
	{
		return;
	}

	TrackCDO->mMeshLength = 1200.0f;
	TrackCDO->mIsOwnedByPlatform = true;
	TrackCDO->mCanContainLightweightInstances = false;
	TrackCDO->mManagedByLightweightBuildableSubsystem = false;
	TrackCDO->ApplyInvisibleTrackCollisionPolicy();

	if (UClass* VanillaCls = LoadClass<AFGBuildableRailroadTrack>(nullptr, kVanillaIntegratedTrackClassPath))
	{
		FFantisFactoryModule::KeepAssetAlive(VanillaCls);
		if (const AFGBuildableRailroadTrack* VanillaCDO = Cast<AFGBuildableRailroadTrack>(VanillaCls->GetDefaultObject()))
		{
			if (IsValid(VanillaCDO->mMesh))
			{
				TrackCDO->mMesh = VanillaCDO->mMesh;
				FFantisFactoryModule::KeepAssetAlive(VanillaCDO->mMesh);
			}
			if (IsValid(VanillaCDO->mBlockVisualizationMesh))
			{
				TrackCDO->mBlockVisualizationMesh = VanillaCDO->mBlockVisualizationMesh;
				FFantisFactoryModule::KeepAssetAlive(VanillaCDO->mBlockVisualizationMesh);
			}
			TrackCDO->mBlockVisualizationColorDataStartIndex = VanillaCDO->mBlockVisualizationColorDataStartIndex;
			if (IsValid(VanillaCDO->PhysicalMaterial))
			{
				TrackCDO->PhysicalMaterial = VanillaCDO->PhysicalMaterial;
				FFantisFactoryModule::KeepAssetAlive(VanillaCDO->PhysicalMaterial);
			}
		}
	}
}

void AFFRailDrawbridgeTrack::ConfigureStraightSpan(float LengthCm)
{
	mIsOwnedByPlatform = true;
	mSplineData.Reset(2);
	const FVector EndLoc(LengthCm, 0.0f, 0.0f);
	const FVector Tangent(LengthCm, 0.0f, 0.0f);
	mSplineData.Emplace(FVector::ZeroVector, Tangent, Tangent);
	mSplineData.Emplace(EndLoc, Tangent, Tangent);
}

void AFFRailDrawbridgeTrack::BeginPlay()
{
	mIsOwnedByPlatform = true;
	Super::BeginPlay();
	ApplyInvisibleTrackCollisionAndVisuals();
}

void AFFRailDrawbridgeTrack::PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion)
{
	mIsOwnedByPlatform = true;
	Super::PostLoadGame_Implementation(saveVersion, gameVersion);
	ApplyInvisibleTrackCollisionAndVisuals();
}

void AFFRailDrawbridgeTrack::ApplyInvisibleTrackCollisionPolicy()
{
	// Runs on BOTH Server and Client for Dedicated Server snapping parity.
	// Do NOT modify bAutoRegister (UFGSplineCollisionComponent keeps bAutoRegister=false so
	// AFGBuildableRailroadTrack::BeginPlay registers it once after SetupCollisionInfo()).
	if (IsValid(mCollisionComponent))
	{
		// Vanilla Build_RailroadTrack_C / Build_RailroadTrackIntegrated_C override UFGSplineCollisionComponent's
		// C++ default "OverlapAllDynamic" (which only overlaps BuildGun!) to "RailroadTrack" so
		// AFGBuildGun::TraceForBuilding (TC_BuildGun line trace) actually hits the track.
		mCollisionComponent->SetCollisionProfileName(TEXT("RailroadTrack"));
		mCollisionComponent->SetCollisionObjectType(ECC_WorldStatic);
		mCollisionComponent->SetCollisionEnabled(ECollisionEnabled::QueryOnly);

		// Enforce query-hit channels for BuildGun snapping, track connection overlap, signals & locomotives.
		mCollisionComponent->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel5, ECR_Block);   // BuildGun
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel4, ECR_Overlap); // Clearance
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel10, ECR_Overlap);// ClearanceDetector
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel11, ECR_Block);  // RailroadVehicle

		// Ignore physical, camera, weapon & interact channels so Pioneers never walk on air when raised,
		// projectiles never spark on invisible air, and [E] interact always hits AFFBuildableRailDrawbridge.
		mCollisionComponent->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Ignore);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Ignore);  // Projectile
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel3, ECR_Ignore);  // Resource
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel6, ECR_Ignore);  // WeaponInstantHit
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Ignore);  // VehicleWheelQuery
		mCollisionComponent->SetCollisionResponseToChannel(ECC_GameTraceChannel13, ECR_Ignore); // Interact

		mCollisionComponent->SetHiddenInGame(true);
	}
}

void AFFRailDrawbridgeTrack::ApplyInvisibleTrackCollisionAndVisuals()
{
	ApplyInvisibleTrackCollisionPolicy();

	// Hide any non-block-visualization spline meshes so only the moving drawbridge leaf shows rails.
	TArray<USplineMeshComponent*> SplineMeshes;
	GetComponents<USplineMeshComponent>(SplineMeshes);
	for (USplineMeshComponent* SMC : SplineMeshes)
	{
		if (IsValid(SMC) && !mBlockVisualizationSplineMeshComponents.Contains(SMC))
		{
			SMC->SetVisibility(false, true);
			SMC->SetHiddenInGame(true);
		}
	}
}

// ===========================================================================
// AFFRailDrawbridgeHologram
// ===========================================================================

AFFRailDrawbridgeHologram::AFFRailDrawbridgeHologram()
{
	mOnlyAllowLineZoop = false;
	mFineTuneRotationStep = 90;
	mSnapVerticalHitZoneRatio = 0.0f;
}

void AFFRailDrawbridgeHologram::BeginPlay()
{
	Super::BeginPlay();
	mWidth = kRailWidthCm;
	mDepth = kRailDepthCm;
	mHeight = kRailHeightCm;
	mElevation = 0.0f;
	mIsFrame = false;
}

bool AFFRailDrawbridgeHologram::TrySnapToActor(const FHitResult& hitResult)
{
	AActor* HitActor = hitResult.GetActor();

	// 1. Snap directly onto an open railroad track endpoint so existing railways can extend
	//    straight into a Grand Railway Bascule Drawbridge!
	if (AFGBuildableRailroadTrack* HitTrack = Cast<AFGBuildableRailroadTrack>(HitActor))
	{
		UFGRailroadTrackConnectionComponent* BestConn = nullptr;
		float BestDistSq = 500.0f * 500.0f;
		for (int32 Idx = 0; Idx < 2; ++Idx)
		{
			UFGRailroadTrackConnectionComponent* Conn = HitTrack->GetConnection(Idx);
			if (!IsValid(Conn) || Conn->IsConnected())
			{
				continue;
			}
			const float DistSq = FVector::DistSquared(Conn->GetConnectorLocation(), hitResult.ImpactPoint);
			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				BestConn = Conn;
			}
		}

		if (IsValid(BestConn))
		{
			const FVector ConnLoc = BestConn->GetConnectorLocation();
			const FVector OutwardDir = BestConn->GetConnectorNormal().GetSafeNormal2D();
			if (!OutwardDir.IsNearlyZero())
			{
				// Allow flipping 180 deg with scroll so player can choose which bank holds the counterweight tower
				const int32 ScrollQuarterTurns =
					(((FMath::RoundToInt(static_cast<float>(GetScrollRotateValue()) / 90.0f)) % 4) + 4) % 4;
				const bool bFlipTowerToFarBank = (ScrollQuarterTurns == 2 || ScrollQuarterTurns == 3);
				const FVector BridgeForward = bFlipTowerToFarBank ? -OutwardDir : OutwardDir;
				const float FinalYaw = BridgeForward.Rotation().Yaw;

				// Center is half-depth (+1200 cm) outward from the snapped track end, Z = ConnLoc.Z - 50 cm
				FVector SnapLoc = ConnLoc + OutwardDir * (mDepth * 0.5f);
				SnapLoc.Z = ConnLoc.Z - kRailTrackSurfaceZCm;

				SetActorLocationAndRotation(SnapLoc, FRotator(0.0f, FinalYaw, 0.0f));
				mSnappedBuilding = HitTrack;
				mIsSnappedVertically = false;
				return true;
			}
		}
	}

	// 2. Snap flush to any Foundation or existing Railway Drawbridge (including 48m twin-leaf nose-to-nose!)
	AFGBuildableFoundation* OtherFound = Cast<AFGBuildableFoundation>(HitActor);
	if (!IsValid(OtherFound))
	{
		return false;
	}

	const FTransform OtherXform = OtherFound->GetActorTransform();
	const FVector LocalHit = OtherXform.InverseTransformPosition(hitResult.ImpactPoint);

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

	// Snapping onto the far (+X) landing tip of another Railway Drawbridge defaults immediately
	// to 180-degree nose-to-nose pairing (seamless 48m synchronized double-leaf railway bascule!).
	const bool bSnappingToRailBridgeFarTip =
		OtherFound->IsA<AFFBuildableRailDrawbridge>() && EdgeDirLocal.X > 0.5f;
	const int32 DefaultQuarterTurnOffset = bSnappingToRailBridgeFarTip ? 2 : 0;

	const int32 ScrollQuarterTurns =
		(((FMath::RoundToInt(static_cast<float>(GetScrollRotateValue()) / 90.0f) + DefaultQuarterTurnOffset) % 4) + 4) % 4;
	const float FinalYaw = BaseEdgeRot.Yaw + static_cast<float>(ScrollQuarterTurns * 90);
	const bool bSideBySide = (ScrollQuarterTurns == 1 || ScrollQuarterTurns == 3);
	const float MyHalfAlongEdge = bSideBySide ? (mWidth * 0.5f) : (mDepth * 0.5f);

	FVector SnapLoc = OtherFound->GetActorLocation() + WorldEdgeDir * (EdgeHalfExtent + MyHalfAlongEdge);
	const float OtherTopZ = OtherFound->GetActorLocation().Z + OtherFound->mHeight * 0.5f;
	SnapLoc.Z = OtherTopZ - mHeight * 0.5f;

	SetActorLocationAndRotation(SnapLoc, FRotator(0.0f, FinalYaw, 0.0f));
	mSnappedBuilding = OtherFound;
	mIsSnappedVertically = false;
	return true;
}

void AFFRailDrawbridgeHologram::SetHologramLocationAndRotation(const FHitResult& hitResult)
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
}

// ===========================================================================
// AFFBuildableRailDrawbridge
// ===========================================================================

AFFBuildableRailDrawbridge::AFFBuildableRailDrawbridge()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_RailDrawbridge_Name", "Grand Railway Bascule Drawbridge");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_RailDrawbridge_Desc",
		"A monumental 16m x 24m iron-truss and dressed-stone railway bascule drawbridge with a built-in Runed Rail Track. Snaps directly onto foundations, existing railway ends, or nose-to-nose with a second Railway Drawbridge for a synchronized 48m twin-leaf crossing. Automatically lowers well ahead of 120 km/h locomotives and approaching Pioneers, and cycles [E] between Auto, Always Open, and Always Closed.");

	mWidth = kRailWidthCm;
	mDepth = kRailDepthCm;
	mHeight = kRailHeightCm;
	mElevation = 0.0f;
	mIsFrame = false;

	mHologramClass = AFFRailDrawbridgeHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = nullptr;
	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;
	mSkipBuildEffect = false;

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	// Keep soft clearance strictly below the Z=+50 cm rail surface so incoming Build_RailroadTrack_C
	// splines and Block/Path Signals snap cleanly onto both ends with zero clearance overlap warnings.
	mClearanceData.Reset();
	AppendRailSoftClearance(mClearanceData, FVector(-1195.0f, -795.0f, -48.0f), FVector(1195.0f, 795.0f, 36.0f));

	// 1. Fixed Dressed-Stone Bastions, Side Catwalks & Iron Counterweight Gantry Arch
	mFrameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RailDrawbridgeFrameMesh"));
	mFrameMesh->SetupAttachment(RootComponent);
	mFrameMesh->SetMobility(EComponentMobility::Stationary);

	// 2. Hinge Pivot + Moving Warren-Truss Railway Leaf + Moving Deck/Barrier Collision
	mLeafPivot = CreateDefaultSubobject<USceneComponent>(TEXT("RailDrawbridgeLeafPivot"));
	mLeafPivot->SetupAttachment(RootComponent);
	mLeafPivot->SetRelativeLocation(FVector(kRailPivotXCm, 0.0f, kRailPivotZCm));
	mLeafPivot->SetMobility(EComponentMobility::Movable);

	mLeafMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RailDrawbridgeLeafMesh"));
	mLeafMesh->SetupAttachment(mLeafPivot);
	mLeafMesh->SetMobility(EComponentMobility::Movable);
	mLeafMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mLeafMesh->SetGenerateOverlapEvents(false);

	mLeafDeckCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("RailDrawbridgeLeafCollision"));
	mLeafDeckCollisionBox->SetupAttachment(mLeafPivot);
	mLeafDeckCollisionBox->SetRelativeLocation(FVector(1130.0f, 0.0f, 15.0f));
	mLeafDeckCollisionBox->InitBoxExtent(FVector(1130.0f, 440.0f, 60.0f));
	mLeafDeckCollisionBox->SetMobility(EComponentMobility::Movable);
	mLeafDeckCollisionBox->SetHiddenInGame(true);
	mLeafDeckCollisionBox->SetVisibility(false, false);

	// 3. Overhead Rotating Counterweight Winch Axle + Dynamically Aimed Iron Lifting Chains
	mWinchDrumMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RailDrawbridgeWinchDrum"));
	mWinchDrumMesh->SetupAttachment(RootComponent);
	mWinchDrumMesh->SetRelativeLocation(FVector(kRailWinchXCm, 0.0f, kRailWinchZCm));
	mWinchDrumMesh->SetMobility(EComponentMobility::Movable);
	mWinchDrumMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mWinchDrumMesh->SetGenerateOverlapEvents(false);

	mChainMeshLeft = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RailDrawbridgeChainLeft"));
	mChainMeshLeft->SetupAttachment(RootComponent);
	mChainMeshLeft->SetRelativeLocation(FVector(kRailWinchXCm, -kRailChainYCm, kRailWinchZCm));
	mChainMeshLeft->SetMobility(EComponentMobility::Movable);
	mChainMeshLeft->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mChainMeshLeft->SetGenerateOverlapEvents(false);

	mChainMeshRight = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RailDrawbridgeChainRight"));
	mChainMeshRight->SetupAttachment(RootComponent);
	mChainMeshRight->SetRelativeLocation(FVector(kRailWinchXCm, kRailChainYCm, kRailWinchZCm));
	mChainMeshRight->SetMobility(EComponentMobility::Movable);
	mChainMeshRight->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mChainMeshRight->SetGenerateOverlapEvents(false);

	// 4. Diegetic Mode Status Semaphore Lights (Left & Right Portal Towers)
	auto InitPortalLight = [](UPointLightComponent* Light, float YCm)
	{
		Light->SetRelativeLocation(FVector(-1030.0f, YCm, 680.0f));
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(45.0f);
		Light->SetAttenuationRadius(1100.0f);
		Light->SetSourceRadius(14.0f);
		Light->SetLightColor(FLinearColor(1.0f, 0.65f, 0.20f), true);
		Light->bUseInverseSquaredFalloff = true;
		Light->SetCastShadows(false);
	};
	mLanternLightLeft = CreateDefaultSubobject<UPointLightComponent>(TEXT("RailDrawbridgeLanternLightL"));
	mLanternLightLeft->SetupAttachment(RootComponent);
	InitPortalLight(mLanternLightLeft, -505.0f);

	mLanternLightRight = CreateDefaultSubobject<UPointLightComponent>(TEXT("RailDrawbridgeLanternLightR"));
	mLanternLightRight->SetupAttachment(RootComponent);
	InitPortalLight(mLanternLightRight, 505.0f);

	// 5. Pawn Overlap Trigger for Pioneers walking along the track or catwalks (+12m lead past each end)
	// NOTE: Never use Satisfactory's "OverlapOnlyPawn" profile here — DefaultEngine.ini edits
	// OverlapOnlyPawn to BLOCK BuildGun, Visibility, WorldStatic, and WeaponInstantHit!
	mPawnDetector = CreateDefaultSubobject<UBoxComponent>(TEXT("RailDrawbridgePawnDetector"));
	mPawnDetector->SetupAttachment(RootComponent);
	mPawnDetector->SetRelativeLocation(FVector(0.0f, 0.0f, 260.0f));
	mPawnDetector->InitBoxExtent(FVector(2400.0f, 820.0f, 340.0f));
	mPawnDetector->SetMobility(EComponentMobility::Movable);
	mPawnDetector->SetHiddenInGame(true);
	mPawnDetector->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	mPawnDetector->SetCollisionObjectType(ECC_WorldDynamic);
	mPawnDetector->SetCollisionResponseToAllChannels(ECR_Ignore);
	mPawnDetector->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	mPawnDetector->SetGenerateOverlapEvents(true);

	ApplyCollisionPolicy();
}

void AFFBuildableRailDrawbridge::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFBuildableRailDrawbridge, mRailroadTrack);
	DOREPLIFETIME(AFFBuildableRailDrawbridge, mDrawbridgeModeRaw);
	DOREPLIFETIME(AFFBuildableRailDrawbridge, mTargetOpen);
	DOREPLIFETIME(AFFBuildableRailDrawbridge, mPartnerDrawbridge);
}

void AFFBuildableRailDrawbridge::ConfigureCDOVisuals()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	AFFRailDrawbridgeTrack::ConfigureCDOFromVanillaIntegratedTrack();

	AFFBuildableRailDrawbridge* TargetCDO = GetMutableDefault<AFFBuildableRailDrawbridge>();
	if (!IsValid(TargetCDO))
	{
		return;
	}

	UStaticMesh* FrameMesh = LoadAndKeepRailBridgeMesh(kRailFrameMeshPath);
	if (IsValid(FrameMesh) && IsValid(TargetCDO->mFrameMesh))
	{
		TargetCDO->mFrameMesh->SetStaticMesh(FrameMesh);
	}

	UStaticMesh* LeafMesh = LoadAndKeepRailBridgeMesh(kRailLeafMeshPath);
	if (IsValid(LeafMesh) && IsValid(TargetCDO->mLeafMesh))
	{
		TargetCDO->mLeafMesh->SetStaticMesh(LeafMesh);
	}

	if (!IsRunningDedicatedServer())
	{
		UStaticMesh* WinchMesh = LoadAndKeepRailBridgeMesh(kRailWinchMeshPath);
		if (IsValid(WinchMesh) && IsValid(TargetCDO->mWinchDrumMesh))
		{
			TargetCDO->mWinchDrumMesh->SetStaticMesh(WinchMesh);
		}
		UStaticMesh* ChainMesh = LoadAndKeepRailBridgeMesh(kRailChainMeshPath);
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

		LoadAndKeepRailBridgeMat(kRailGlowAutoMatPath);
		LoadAndKeepRailBridgeMat(kRailGlowOpenMatPath);
		LoadAndKeepRailBridgeMat(kRailGlowClosedMatPath);

		// Pose CDO lowered flat (Alpha = 1.0) so placement hologram shows exact 16x24m span!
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

	UE_LOG(LogFantisFactory, Log, TEXT("AFFBuildableRailDrawbridge: Configured CDO visuals (Frame=%s, Leaf=%s)."),
		IsValid(FrameMesh) ? *FrameMesh->GetName() : TEXT("None"),
		IsValid(LeafMesh) ? *LeafMesh->GetName() : TEXT("None"));
}

void AFFBuildableRailDrawbridge::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}

	if (UStaticMesh* FrameMesh = LoadAndKeepRailBridgeMesh(kRailFrameMeshPath))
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

	if (UStaticMesh* LeafMesh = LoadAndKeepRailBridgeMesh(kRailLeafMeshPath))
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
		if (UStaticMesh* WinchMesh = LoadAndKeepRailBridgeMesh(kRailWinchMeshPath))
		{
			if (IsValid(mWinchDrumMesh) && mWinchDrumMesh->GetStaticMesh() != WinchMesh)
			{
				mWinchDrumMesh->SetStaticMesh(WinchMesh);
				mWinchDrumMesh->EmptyOverrideMaterials();
			}
		}
		if (UStaticMesh* ChainMesh = LoadAndKeepRailBridgeMesh(kRailChainMeshPath))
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

void AFFBuildableRailDrawbridge::PushCustomizationToMeshes(const FFactoryCustomizationData& CustomizationData)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	const FFactoryCustomizationData& EffectiveData =
		CustomizationData.IsInitialized() ? CustomizationData : GetCustomizationData_Native();

	ApplyRailCustomPrimitiveDataToMesh(mFrameMesh, EffectiveData, mColorSlot);
	ApplyRailCustomPrimitiveDataToMesh(mLeafMesh, EffectiveData, mColorSlot);
#else
	(void)CustomizationData;
#endif
}

void AFFBuildableRailDrawbridge::ApplyCustomizationData_Native(const FFactoryCustomizationData& customizationData)
{
	Super::ApplyCustomizationData_Native(customizationData);
	PushCustomizationToMeshes(customizationData);
}

void AFFBuildableRailDrawbridge::ApplyCollisionPolicy()
{
	if (IsValid(mFrameMesh))
	{
		mFrameMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		mFrameMesh->SetCollisionObjectType(ECC_WorldDynamic);
		mFrameMesh->SetCollisionResponseToAllChannels(ECR_Block);
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel3, ECR_Ignore);  // Resource
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel4, ECR_Ignore);  // Clearance
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Ignore);  // VehicleWheelQuery
		mFrameMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel10, ECR_Ignore); // ClearanceDetector
	}

	if (IsValid(mLeafDeckCollisionBox))
	{
		mLeafDeckCollisionBox->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		mLeafDeckCollisionBox->SetCollisionObjectType(ECC_WorldDynamic);
		mLeafDeckCollisionBox->SetCollisionResponseToAllChannels(ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Block);  // Projectile
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel6, ECR_Block);  // WeaponInstantHit
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel13, ECR_Block); // Interact
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel7, ECR_Ignore);
		mLeafDeckCollisionBox->SetCollisionResponseToChannel(ECC_GameTraceChannel5, ECR_Ignore);
	}

	if (IsValid(mPawnDetector))
	{
		mPawnDetector->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		mPawnDetector->SetCollisionObjectType(ECC_WorldDynamic);
		mPawnDetector->SetCollisionResponseToAllChannels(ECR_Ignore);
		mPawnDetector->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
		mPawnDetector->SetGenerateOverlapEvents(true);
	}
}

AFFBuildableRailDrawbridge* AFFBuildableRailDrawbridge::FindFacingPartnerDrawbridge() const
{
	UWorld* World = GetWorld();
	if (!IsValid(World))
	{
		return nullptr;
	}
	const FVector MyLoc = GetActorLocation();
	const FVector MyFwd = GetActorForwardVector().GetSafeNormal2D();
	for (TActorIterator<AFFBuildableRailDrawbridge> It(World); It; ++It)
	{
		AFFBuildableRailDrawbridge* Other = *It;
		if (!IsValid(Other) || Other == this || Other->IsActorBeingDestroyed())
		{
			continue;
		}
		const FVector OtherLoc = Other->GetActorLocation();
		const FVector OtherFwd = Other->GetActorForwardVector().GetSafeNormal2D();
		if (FantisDrawbridgeCore::AreDrawbridgesFacingNoseToNose(
			MyLoc.X, MyLoc.Y, MyLoc.Z, MyFwd.X, MyFwd.Y,
			OtherLoc.X, OtherLoc.Y, OtherLoc.Z, OtherFwd.X, OtherFwd.Y,
			FantisDrawbridgeCore::kRailHalfSpanCm))
		{
			return Other;
		}
	}
	return nullptr;
}

void AFFBuildableRailDrawbridge::RefreshPartnerLink()
{
	if (!HasAuthority() || IsRunningCommandlet())
	{
		return;
	}
	AFFBuildableRailDrawbridge* CurrentPartner = mPartnerDrawbridge.Get();
	if (CurrentPartner && (!IsValid(CurrentPartner) || CurrentPartner->IsActorBeingDestroyed()))
	{
		mPartnerDrawbridge.Reset();
		CurrentPartner = nullptr;
	}
	if (!IsValid(CurrentPartner))
	{
		if (AFFBuildableRailDrawbridge* Found = FindFacingPartnerDrawbridge())
		{
			LinkFacingPartner(Found);
			Found->LinkFacingPartner(this);
			UE_LOG(LogFantisFactory, Log,
				TEXT("%s: Paired nose-to-nose with partner railway drawbridge '%s' (48m synchronized bascule crossing)."),
				*GetName(), *Found->GetName());
		}
	}
}

bool AFFBuildableRailDrawbridge::HasApproachingOrPresentTrain() const
{
	if (!IsValid(mRailroadTrack))
	{
		return false;
	}

	// 1. Instant O(1) check while any locomotive or freight wagon is occupying our span
	if (mRailroadTrack->IsOccupied())
	{
		return true;
	}

	// 2. Native track-graph curve-aware proximity check (35m outward along connected splines at each end)
	for (int32 Idx = 0; Idx < 2; ++Idx)
	{
		if (UFGRailroadTrackConnectionComponent* Conn = mRailroadTrack->GetConnection(Idx))
		{
			if (mRailroadTrack->IsConnectionOccupied(Conn, 3500.0f, nullptr))
			{
				return true;
			}
		}
	}

	// 3. Velocity-aware 88m high-speed train lookahead on our connected track graph
	//    (guarantees full 1.60s leaf touchdown >1s ahead of a 120 km/h locomotive!)
	const int32 GraphID = mRailroadTrack->GetTrackGraphID();
	if (GraphID == INDEX_NONE)
	{
		return false;
	}
	AFGRailroadSubsystem* RailSys = AFGRailroadSubsystem::Get(const_cast<AFFBuildableRailDrawbridge*>(this));
	if (!IsValid(RailSys))
	{
		return false;
	}

	TArray<AFGTrain*> Trains;
	RailSys->GetTrains(GraphID, Trains);
	if (Trains.Num() == 0)
	{
		return false;
	}

	const FVector MyLoc = GetActorLocation();
	const FVector MyFwd = GetActorForwardVector().GetSafeNormal2D();

	auto CheckRailVehicle = [&](AFGRailroadVehicle* Veh) -> bool
	{
		if (!IsValid(Veh) || Veh->IsDerailed())
		{
			return false;
		}
		const FVector VLoc = Veh->GetActorLocation();
		FVector VVel = Veh->GetVelocity();
		if (const UFGRailroadVehicleMovementComponent* MoveComp = Veh->GetRailroadVehicleMovementComponent())
		{
			const float RelSpeed = MoveComp->GetRelativeForwardSpeed();
			VVel = Veh->GetActorForwardVector() * RelSpeed;
		}
		return FantisDrawbridgeCore::ShouldTrainTriggerRailDrawbridge(
			MyLoc.X, MyLoc.Y, MyLoc.Z,
			MyFwd.X, MyFwd.Y,
			VLoc.X, VLoc.Y, VLoc.Z,
			VVel.X, VVel.Y);
	};

	for (AFGTrain* Train : Trains)
	{
		if (!IsValid(Train) || Train->IsDerailed())
		{
			continue;
		}
		// Layer 3 full-consist check: iterate every locomotive AND every freight car so
		// extra-long trains (20+ cars) never have any blind spot between head and tail cars.
		if (Train->mConsistData.Vehicles.Num() > 0)
		{
			for (AFGRailroadVehicle* Veh : Train->mConsistData.Vehicles)
			{
				if (CheckRailVehicle(Veh))
				{
					return true;
				}
			}
		}
		else
		{
			int32 CarGuard = 0;
			for (AFGRailroadSubsystem::TTrainIterator It(Train->GetFirstVehicle()); It && CarGuard < 256; ++It, ++CarGuard)
			{
				if (CheckRailVehicle(*It))
				{
					return true;
				}
			}
			if (AFGRailroadVehicle* LastVeh = Train->GetLastVehicle())
			{
				if (CheckRailVehicle(LastVeh))
				{
					return true;
				}
			}
		}
	}

	return false;
}

bool AFFBuildableRailDrawbridge::IsLocalPresenceDetected() const
{
	if (HasApproachingOrPresentTrain())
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

void AFFBuildableRailDrawbridge::LinkFacingPartner(AFFBuildableRailDrawbridge* Partner)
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

void AFFBuildableRailDrawbridge::UnlinkFacingPartner(AFFBuildableRailDrawbridge* Partner)
{
	if (mPartnerDrawbridge.Get() == Partner)
	{
		if (HasAuthority())
		{
			FlushNetDormancy();
		}
		mPartnerDrawbridge.Reset();
		if (HasAuthority())
		{
			ForceNetUpdate();
		}
	}
}

void AFFBuildableRailDrawbridge::ApplySyncedModeFromPartner(uint8 NewModeRaw)
{
	if (!HasAuthority() || mDrawbridgeModeRaw == NewModeRaw)
	{
		return;
	}
	FlushNetDormancy();
	mDrawbridgeModeRaw = NewModeRaw;
	const auto NextMode = DecodeRailMode(mDrawbridgeModeRaw);

	AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get();
	const bool bAnyPresent = IsLocalPresenceDetected()
		|| (IsValid(Partner) && !Partner->IsActorBeingDestroyed() && Partner->IsLocalPresenceDetected());
	mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
		NextMode, bAnyPresent, 0.0f, mAutoState, FantisDrawbridgeCore::kRailAutoCloseGraceSec);

	const bool bTargetChanged = (mTargetOpen != mAutoState.bDesiredOpen);
	mTargetOpen = mAutoState.bDesiredOpen;
	OnRep_DrawbridgeMode();
	if (bTargetChanged)
	{
		OnRep_TargetOpen();
	}
	ForceNetUpdate();
}

void AFFBuildableRailDrawbridge::EnsureBuiltInRailroadTrack()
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

	// Discover & bidirectionally link any nose-to-nose facing partner (48m twin-leaf railway bascule)
	RefreshPartnerLink();

	if (!IsValid(mRailroadTrack))
	{
		const FTransform MyXform = GetActorTransform();
		const FVector FrontWorldLoc = MyXform.TransformPosition(
			FVector(-FantisDrawbridgeCore::kRailHalfSpanCm, 0.0f, kRailTrackSurfaceZCm));
		const FTransform TrackXform(MyXform.GetRotation(), FrontWorldLoc);

		if (AFFRailDrawbridgeTrack* NewTrack = World->SpawnActorDeferred<AFFRailDrawbridgeTrack>(
			AFFRailDrawbridgeTrack::StaticClass(),
			TrackXform,
			this,
			nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			NewTrack->ConfigureStraightSpan(kRailDepthCm);
			NewTrack->FinishSpawning(TrackXform);
			mRailroadTrack = NewTrack;
			OnRep_RailroadTrack();
			ForceNetUpdate();

			UE_LOG(LogFantisFactory, Log,
				TEXT("%s: Spawned invisible built-in 24m AFFRailDrawbridgeTrack '%s'."),
				*GetName(), *NewTrack->GetName());
		}
	}
	else
	{
		OnRep_RailroadTrack();
	}

	TryConnectTrackEndpoints();
}

void AFFBuildableRailDrawbridge::TryConnectTrackEndpoints()
{
	if (!HasAuthority() || !IsValid(mRailroadTrack))
	{
		return;
	}

	TSet<UFGRailroadTrackConnectionComponent*> Ignored;
	if (UFGRailroadTrackConnectionComponent* C0 = mRailroadTrack->GetConnection(0))
	{
		Ignored.Add(C0);
	}
	if (UFGRailroadTrackConnectionComponent* C1 = mRailroadTrack->GetConnection(1))
	{
		Ignored.Add(C1);
	}

	for (int32 Idx = 0; Idx < 2; ++Idx)
	{
		UFGRailroadTrackConnectionComponent* Conn = mRailroadTrack->GetConnection(Idx);
		if (!IsValid(Conn) || Conn->IsConnected())
		{
			continue;
		}
		UFGRailroadTrackConnectionComponent* OtherConn =
			UFGRailroadTrackConnectionComponent::FindClosestOverlappingConnection(
				Conn, Conn->GetConnectorLocation(), 120.0f, Ignored);
		if (IsValid(OtherConn) && Conn->CanConnectTo(OtherConn))
		{
			Conn->AddConnection(OtherConn);
			UE_LOG(LogFantisFactory, Log,
				TEXT("%s: Auto-welded track endpoint %d to '%s'."),
				*GetName(), Idx, *GetNameSafe(OtherConn->GetOwner()));
		}
	}
}

void AFFBuildableRailDrawbridge::CleanupBuiltInTrackOnDismantle()
{
	if (!HasAuthority() || mCleanedUpTrackOnDismantle || GetBlueprintDesigner() != nullptr)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!IsValid(World) || World->bIsTearingDown)
	{
		return;
	}
	mCleanedUpTrackOnDismantle = true;

	if (AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get())
	{
		Partner->UnlinkFacingPartner(this);
	}
	mPartnerDrawbridge.Reset();

	if (IsValid(mRailroadTrack) && !mRailroadTrack->IsActorBeingDestroyed())
	{
		for (int32 Idx = 0; Idx < 2; ++Idx)
		{
			if (UFGRailroadTrackConnectionComponent* Conn = mRailroadTrack->GetConnection(Idx))
			{
				const TArray<UFGRailroadTrackConnectionComponent*> Connected = Conn->GetConnections();
				for (UFGRailroadTrackConnectionComponent* Other : Connected)
				{
					if (IsValid(Other))
					{
						Conn->RemoveConnection(Other);
					}
				}
			}
		}
		mRailroadTrack->Destroy();
	}
	mRailroadTrack = nullptr;
}

bool AFFBuildableRailDrawbridge::CanDismantle_Implementation() const
{
	if (IsValid(mRailroadTrack) && mRailroadTrack->IsOccupied())
	{
		return false;
	}
	return Super::CanDismantle_Implementation();
}

void AFFBuildableRailDrawbridge::GetChildDismantleActors_Implementation(TArray<AActor*>& out_ChildDismantleActors) const
{
	Super::GetChildDismantleActors_Implementation(out_ChildDismantleActors);
	// Built-in track is dismantled cleanly in CleanupBuiltInTrackOnDismantle().
}

void AFFBuildableRailDrawbridge::Dismantle_Implementation()
{
	CleanupBuiltInTrackOnDismantle();
	Super::Dismantle_Implementation();
}

void AFFBuildableRailDrawbridge::ApplyModeVisualFeedback()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}

	const auto Mode = DecodeRailMode(mDrawbridgeModeRaw);
	const TCHAR* MatPath = kRailGlowAutoMatPath;
	FLinearColor LightColor(1.0f, 0.65f, 0.20f);
	float Intensity = 45.0f;

	switch (Mode)
	{
	case FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen:
		MatPath = kRailGlowOpenMatPath;
		LightColor = FLinearColor(0.20f, 1.0f, 0.45f);
		Intensity = 52.0f;
		break;
	case FantisDrawbridgeCore::EDrawbridgeMode::AlwaysClosed:
		MatPath = kRailGlowClosedMatPath;
		LightColor = FLinearColor(1.0f, 0.22f, 0.16f);
		Intensity = 52.0f;
		break;
	case FantisDrawbridgeCore::EDrawbridgeMode::Auto:
	default:
		break;
	}

	if (IsValid(mFrameMesh) && mLanternMaterialSlotIndex != INDEX_NONE)
	{
		if (UMaterialInterface* GlowMat = LoadAndKeepRailBridgeMat(MatPath))
		{
			mFrameMesh->SetMaterial(mLanternMaterialSlotIndex, GlowMat);
		}
	}
	if (IsValid(mLanternLightLeft))
	{
		mLanternLightLeft->SetLightColor(LightColor, true);
		mLanternLightLeft->SetIntensity(Intensity);
	}
	if (IsValid(mLanternLightRight))
	{
		mLanternLightRight->SetLightColor(LightColor, true);
		mLanternLightRight->SetIntensity(Intensity);
	}
#endif
}

void AFFBuildableRailDrawbridge::ApplyKinematics(float SmoothedAlpha, bool bUpdateClientCosmetics)
{
	const float LeafPitchDeg = FantisDrawbridgeCore::ComputeLeafPitchDeg(
		SmoothedAlpha, FantisDrawbridgeCore::kRailClosedLeafPitchDeg);
	if (IsValid(mLeafPivot))
	{
		mLeafPivot->SetRelativeRotation(FRotator(LeafPitchDeg, 0.0f, 0.0f));
	}

	if (!bUpdateClientCosmetics || IsRunningDedicatedServer())
	{
		return;
	}

	if (IsValid(mWinchDrumMesh))
	{
		const float WinchAngleDeg = FantisDrawbridgeCore::ComputeWinchAngleDeg(
			SmoothedAlpha, FantisDrawbridgeCore::kRailWinchTotalTurnsDeg);
		mWinchDrumMesh->SetRelativeRotation(FRotator(WinchAngleDeg, 0.0f, 0.0f));
	}

	const auto ChainPose = FantisDrawbridgeCore::ComputeChainPoseXZ(
		kRailPivotXCm,
		kRailPivotZCm,
		kRailLeafChainAnchorXCm,
		kRailLeafChainAnchorZCm,
		kRailWinchXCm,
		kRailWinchZCm,
		LeafPitchDeg,
		kRailChainBaseLengthCm);

	const FRotator ChainRot(ChainPose.PitchDeg, 0.0f, 0.0f);
	const FVector ChainScale(ChainPose.ScaleX, 1.0f, 1.0f);

	if (IsValid(mChainMeshLeft))
	{
		mChainMeshLeft->SetRelativeRotation(ChainRot);
		mChainMeshLeft->SetRelativeScale3D(ChainScale);
	}
	if (IsValid(mChainMeshRight))
	{
		mChainMeshRight->SetRelativeRotation(ChainRot);
		mChainMeshRight->SetRelativeScale3D(ChainScale);
	}
}

void AFFBuildableRailDrawbridge::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
		ApplyCollisionPolicy();
	}
}

void AFFBuildableRailDrawbridge::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
}

void AFFBuildableRailDrawbridge::BeginPlay()
{
	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();

	Super::BeginPlay();

	ApplyCachedVisualMeshes();
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();
	PushCustomizationToMeshes(GetCustomizationData_Native());

	if (HasAuthority())
	{
		EnsureBuiltInRailroadTrack();

		if (IsValid(mPawnDetector))
		{
			mPawnDetector->OnComponentBeginOverlap.AddUniqueDynamic(this, &AFFBuildableRailDrawbridge::HandlePawnOverlapBegin);
			mPawnDetector->OnComponentEndOverlap.AddUniqueDynamic(this, &AFFBuildableRailDrawbridge::HandlePawnOverlapEnd);

			TArray<AActor*> InitialPawns;
			mPawnDetector->GetOverlappingActors(InitialPawns, APawn::StaticClass());
			for (AActor* PawnActor : InitialPawns)
			{
				if (APawn* P = Cast<APawn>(PawnActor))
				{
					mOverlappingPawns.Add(P);
				}
			}
		}

		const auto Mode = DecodeRailMode(mDrawbridgeModeRaw);
		AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get();
		const bool bAnyPresent = IsLocalPresenceDetected()
			|| (IsValid(Partner) && !Partner->IsActorBeingDestroyed() && Partner->IsLocalPresenceDetected());
		mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
			Mode, bAnyPresent, 0.0f, mAutoState, FantisDrawbridgeCore::kRailAutoCloseGraceSec);
		mTargetOpen = mAutoState.bDesiredOpen;
	}

	if (!mInitializedPose)
	{
		const auto Mode = DecodeRailMode(mDrawbridgeModeRaw);
		mOpenProgress = (Mode == FantisDrawbridgeCore::EDrawbridgeMode::AlwaysOpen || mTargetOpen) ? 1.0f : 0.0f;
		mInitializedPose = true;
	}
	ApplyKinematics(FantisDrawbridgeCore::SmoothStep01(mOpenProgress), !IsRunningDedicatedServer());
}

void AFFBuildableRailDrawbridge::PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion)
{
	Super::PostLoadGame_Implementation(saveVersion, gameVersion);
	const auto Mode = DecodeRailMode(mDrawbridgeModeRaw);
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
		EnsureBuiltInRailroadTrack();
	}
}

void AFFBuildableRailDrawbridge::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		CleanupBuiltInTrackOnDismantle();
	}
	else if (AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get())
	{
		Partner->UnlinkFacingPartner(this);
		mPartnerDrawbridge.Reset();
	}
	mOverlappingPawns.Reset();
	Super::EndPlay(EndPlayReason);
}

void AFFBuildableRailDrawbridge::HandlePawnOverlapBegin(
	UPrimitiveComponent* /*OverlappedComp*/,
	AActor* OtherActor,
	UPrimitiveComponent* /*OtherComp*/,
	int32 /*OtherBodyIndex*/,
	bool /*bFromSweep*/,
	const FHitResult& /*SweepResult*/)
{
	if (APawn* Pawn = Cast<APawn>(OtherActor))
	{
		if (!Pawn->IsA<AFGRailroadVehicle>())
		{
			mOverlappingPawns.Add(Pawn);
		}
	}
}

void AFFBuildableRailDrawbridge::HandlePawnOverlapEnd(
	UPrimitiveComponent* /*OverlappedComp*/,
	AActor* OtherActor,
	UPrimitiveComponent* /*OtherComp*/,
	int32 /*OtherBodyIndex*/)
{
	if (APawn* Pawn = Cast<APawn>(OtherActor))
	{
		mOverlappingPawns.Remove(Pawn);
	}
}

void AFFBuildableRailDrawbridge::OnUse_Implementation(AFGCharacterPlayer* /*byCharacter*/, const FUseState& /*state*/)
{
	if (!HasAuthority())
	{
		return;
	}

	FlushNetDormancy();
	const auto NextMode = FantisDrawbridgeCore::CycleDrawbridgeMode(DecodeRailMode(mDrawbridgeModeRaw));
	mDrawbridgeModeRaw = static_cast<uint8>(NextMode);

	AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get();
	const bool bAnyPresent = IsLocalPresenceDetected()
		|| (IsValid(Partner) && !Partner->IsActorBeingDestroyed() && Partner->IsLocalPresenceDetected());
	mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
		NextMode, bAnyPresent, 0.0f, mAutoState, FantisDrawbridgeCore::kRailAutoCloseGraceSec);

	const bool bTargetChanged = (mTargetOpen != mAutoState.bDesiredOpen);
	mTargetOpen = mAutoState.bDesiredOpen;

	OnRep_DrawbridgeMode();
	if (bTargetChanged)
	{
		OnRep_TargetOpen();
	}
	ForceNetUpdate();

	if (IsValid(Partner) && !Partner->IsActorBeingDestroyed())
	{
		Partner->ApplySyncedModeFromPartner(mDrawbridgeModeRaw);
	}
}

FText AFFBuildableRailDrawbridge::GetLookAtDecription_Implementation(
	AFGCharacterPlayer* byCharacter,
	const FUseState& /*state*/) const
{
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));

	const auto CurMode = DecodeRailMode(mDrawbridgeModeRaw);
	const auto NextMode = FantisDrawbridgeCore::CycleDrawbridgeMode(CurMode);
	const TCHAR* PairSuffix = mPartnerDrawbridge.IsValid() ? TEXT(" [48m Paired]") : TEXT("");

	return FText::FromString(FString::Printf(
		TEXT("Press [%s] to Set %s (Grand Railway Bascule Drawbridge%s — Currently: %s)"),
		*KeyText.ToString(),
		UTF8_TO_TCHAR(FantisDrawbridgeCore::ModeDisplayName(NextMode)),
		PairSuffix,
		UTF8_TO_TCHAR(FantisDrawbridgeCore::ModeDisplayName(CurMode))));
}

void AFFBuildableRailDrawbridge::OnRep_RailroadTrack()
{
	if (IsValid(mRailroadTrack))
	{
		mRailroadTrack->SetIsOwnedByPlatform(true);
		mRailroadTrack->SetParentBuildableActor(this);
	}
}

void AFFBuildableRailDrawbridge::OnRep_DrawbridgeMode()
{
	ApplyCollisionPolicy();
	ApplyModeVisualFeedback();

	if (!IsRunningDedicatedServer() && mInitializedPose)
	{
#if !UE_SERVER
		if (UWorld* World = GetWorld())
		{
			const FVector SfxLoc = GetActorTransform().TransformPosition(FVector(-1030.0f, 0.0f, 400.0f));
			FFantisAudioPatcher::PlayOneShotAtLocation(
				World, kRailSfxClickPath, SfxLoc,
				EFantisAudioBus::Foley, EFantisAttenuationPreset::MachineLarge, 0.95f, 0.85f);
		}
#endif
	}
}

void AFFBuildableRailDrawbridge::OnRep_TargetOpen()
{
	if (!IsRunningDedicatedServer() && mInitializedPose)
	{
#if !UE_SERVER
		if (UWorld* World = GetWorld())
		{
			const double Now = World->GetTimeSeconds();
			if ((Now - mLastWinchSfxSec) >= 0.45)
			{
				mLastWinchSfxSec = Now;
				const FVector WinchWorld = GetActorTransform().TransformPosition(FVector(kRailWinchXCm, 0.0f, kRailWinchZCm));
				// Deeper pitch (0.74x / 0.80x) for heavy steel railway truss & counterweight gears
				const float Pitch = mTargetOpen ? 0.74f : 0.80f;
				FFantisAudioPatcher::PlayOneShotAtLocation(
					World, kRailSfxWinchPath, WinchWorld,
					EFantisAudioBus::Foley, EFantisAttenuationPreset::MachineLarge, 1.15f, Pitch);
			}
		}
#endif
	}
}

void AFFBuildableRailDrawbridge::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (HasAuthority())
	{
		// Prune stale weak pawn references
		for (auto It = mOverlappingPawns.CreateIterator(); It; ++It)
		{
			if (!It->IsValid())
			{
				It.RemoveCurrent();
			}
		}

		// Immediately clear any stale or destroyed partner pointer
		AFFBuildableRailDrawbridge* Partner = mPartnerDrawbridge.Get();
		if (mPartnerDrawbridge.IsStale() || (Partner && Partner->IsActorBeingDestroyed()))
		{
			mPartnerDrawbridge.Reset();
			Partner = nullptr;
		}
		const bool bAnyPresent = IsLocalPresenceDetected() || (IsValid(Partner) && Partner->IsLocalPresenceDetected());

		const auto Mode = DecodeRailMode(mDrawbridgeModeRaw);
		mAutoState = FantisDrawbridgeCore::EvaluateDrawbridgeTarget(
			Mode, bAnyPresent, DeltaSeconds, mAutoState, FantisDrawbridgeCore::kRailAutoCloseGraceSec);

		if (mTargetOpen != mAutoState.bDesiredOpen)
		{
			FlushNetDormancy();
			mTargetOpen = mAutoState.bDesiredOpen;
			OnRep_TargetOpen();
			ForceNetUpdate();
		}
	}

	const float PrevProgress = mOpenProgress;
	mOpenProgress = FantisDrawbridgeCore::StepOpenProgress(
		mOpenProgress,
		mTargetOpen,
		DeltaSeconds,
		FantisDrawbridgeCore::kRailLowerDurationSec,
		FantisDrawbridgeCore::kRailRaiseDurationSec);

	if (!FMath::IsNearlyEqual(mOpenProgress, PrevProgress, 1e-5f))
	{
		const float Smoothed = FantisDrawbridgeCore::SmoothStep01(mOpenProgress);
		ApplyKinematics(Smoothed, !IsRunningDedicatedServer());

		if (!IsRunningDedicatedServer())
		{
#if !UE_SERVER
			if (PrevProgress < 1.0f && mOpenProgress >= 1.0f)
			{
				if (UWorld* World = GetWorld())
				{
					const FVector SillWorld = GetActorTransform().TransformPosition(FVector(1100.0f, 0.0f, 50.0f));
					FFantisAudioPatcher::PlayOneShotAtLocation(
						World, kRailSfxThudPath, SillWorld,
						EFantisAudioBus::Foley, EFantisAttenuationPreset::MachineLarge, 1.25f, 0.76f);
				}
			}
			else if (PrevProgress > 0.0f && mOpenProgress <= 0.0f)
			{
				if (UWorld* World = GetWorld())
				{
					const FVector LatchWorld = GetActorTransform().TransformPosition(FVector(kRailWinchXCm, 0.0f, 650.0f));
					FFantisAudioPatcher::PlayOneShotAtLocation(
						World, kRailSfxClickPath, LatchWorld,
						EFantisAudioBus::Foley, EFantisAttenuationPreset::MachineLarge, 0.90f, 0.78f);
				}
			}
#endif
		}
	}
}
