#include "Buildables/FFBuildableAutomatonWaystation.h"

#include "FantisFactoryModule.h"

#include "Buildables/FGBuildableConveyorBelt.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "FGConstructDisqualifier.h"
#include "FGFactoryConnectionComponent.h"
#include "FGInventoryComponent.h"
#include "FGSwatchGroup.h"
#include "Hologram/FGDockingStationHologram.h"
#include "Hologram/FGVehiclePathSegmentHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "Net/UnrealNetwork.h"
#include "Patching/NativeHookManager.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"
#include "WheeledVehicles/FGVehiclePathNode.h"
#include "WheeledVehicles/FGVehiclePathPreset.h"
#include "WheeledVehicles/FGVehiclePathSegment.h"

namespace
{
constexpr TCHAR kWaystationMeshPath[] =
	TEXT("/FantisFactory/Shop/Meshes/SM_FF_AutomatonWaystation.SM_FF_AutomatonWaystation");
constexpr TCHAR kWaystationIcon256Path[] =
	TEXT("/FantisFactory/Shop/Icons/T_Icon_AutomatonWaystation_256.T_Icon_AutomatonWaystation_256");
constexpr TCHAR kDockingPathNodeClassPath[] =
	TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Build_VehiclePathNode_DockingStation.Build_VehiclePathNode_DockingStation_C");
constexpr TCHAR kDockingWidgetPath[] =
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_DockingStation.Widget_DockingStation_C");

TWeakObjectPtr<UStaticMesh> GCachedWaystationMesh;
TWeakObjectPtr<UTexture2D> GCachedWaystationMapIcon;
TWeakObjectPtr<UClass> GCachedDockingPathNodeClass;
TSet<TWeakObjectPtr<AFFBuildableAutomatonWaystation>> GActiveAutomatonWaystations;

bool GbWaystationHooksInstalled = false;
FDelegateHandle GPathCheckNodeCompatHandle;
FDelegateHandle GPathTrySnapNodeHandle;

UStaticMesh* LoadAndKeepWaystationMesh()
{
	if (GCachedWaystationMesh.IsValid())
	{
		return GCachedWaystationMesh.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, kWaystationMeshPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableAutomatonWaystation: Failed to load mesh '%s'."), kWaystationMeshPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	if (!IsRunningDedicatedServer())
	{
		for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	}
	GCachedWaystationMesh = Loaded;
	return Loaded;
}

UClass* LoadAndKeepDockingPathNodeClass()
{
	if (GCachedDockingPathNodeClass.IsValid())
	{
		return GCachedDockingPathNodeClass.Get();
	}
	UClass* Loaded = LoadClass<AFGVehiclePathNode>(nullptr, kDockingPathNodeClassPath);
	if (IsValid(Loaded))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GCachedDockingPathNodeClass = Loaded;
	}
	else
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableAutomatonWaystation: Failed to load docking path node class '%s'."), kDockingPathNodeClassPath);
	}
	return Loaded;
}
} // namespace

// ============================================================================
// AFFAutomatonWaystationHologram
// ============================================================================

AFFAutomatonWaystationHologram::AFFAutomatonWaystationHologram()
{
	AddValidHitClass(AFGBuildableConveyorBelt::StaticClass());
}

void AFFAutomatonWaystationHologram::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFAutomatonWaystationHologram, mSnappedConveyorBelt);
	DOREPLIFETIME(AFFAutomatonWaystationHologram, mSnappedBeltOffset);
}

void AFFAutomatonWaystationHologram::BeginPlay()
{
	Super::BeginPlay();
	AddValidHitClass(AFGBuildableConveyorBelt::StaticClass());
}

bool AFFAutomatonWaystationHologram::IsValidHitResult(const FHitResult& hitResult) const
{
	if (Cast<AFGBuildableConveyorBelt>(hitResult.GetActor()) != nullptr)
	{
		return true;
	}
	return Super::IsValidHitResult(hitResult);
}

void AFFAutomatonWaystationHologram::PreHologramPlacement(const FHitResult& hitResult, bool callForChildren)
{
	mSnappedConveyorBelt = nullptr;
	mSnappedBeltOffset = 0.0f;
	mSnappedBeltDirection = FVector::ForwardVector;
	Super::PreHologramPlacement(hitResult, callForChildren);
}

bool AFFAutomatonWaystationHologram::TrySnapToActor(const FHitResult& hitResult)
{
	mSnappedConveyorBelt = nullptr;
	mSnappedBeltOffset = 0.0f;
	mSnappedBeltDirection = FVector::ForwardVector;

	AActor* HitActor = hitResult.GetActor();

	// 1. Splitter/Merger-style inline snapping onto existing Conveyor Belts
	if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(HitActor))
	{
		if (!Belt->IsActorBeingDestroyed())
		{
			const float BeltLen = Belt->GetLength();
			float Offset = Belt->FindOffsetClosestToLocation(hitResult.Location);

			FVector BeltLoc = FVector::ZeroVector;
			FVector BeltDir = FVector::ForwardVector;
			Belt->GetLocationAndDirectionAtOffset(Offset, BeltLoc, BeltDir);

			// Align smoothly to the 1 m (100 cm) foundation/world grid on straight axis-aligned belts
			const FVector2D Dir2D(BeltDir.X, BeltDir.Y);
			const float Dir2DLen = Dir2D.Size();
			if (Dir2DLen > 0.01f)
			{
				const FVector2D Unit2D = Dir2D / Dir2DLen;
				if (FMath::Abs(Unit2D.X) > 0.99f)
				{
					const float TargetX = FMath::RoundToFloat(BeltLoc.X / 100.0f) * 100.0f;
					Offset += (TargetX - BeltLoc.X) * FMath::Sign(Unit2D.X);
				}
				else if (FMath::Abs(Unit2D.Y) > 0.99f)
				{
					const float TargetY = FMath::RoundToFloat(BeltLoc.Y / 100.0f) * 100.0f;
					Offset += (TargetY - BeltLoc.Y) * FMath::Sign(Unit2D.Y);
				}
				else
				{
					Offset = FMath::RoundToFloat(Offset / 100.0f) * 100.0f;
				}
			}

			if (BeltLen >= 400.0f)
			{
				Offset = FMath::Clamp(Offset, 200.0f, BeltLen - 200.0f);
			}
			else
			{
				Offset = BeltLen * 0.5f;
			}

			Belt->GetLocationAndDirectionAtOffset(Offset, BeltLoc, BeltDir);

			mSnappedConveyorBelt = Belt;
			mSnappedBeltOffset = Offset;
			mSnappedBeltDirection = BeltDir;
			mSnappedBuilding = Belt;

			// Waystation ports sit at local Z = +100 cm (exact Splitter/Merger height on a foundation),
			// Input0 at -X and Output0 at +X, with front awning + Automaton lane at +Y parallel to the belt.
			const FVector TargetLoc = BeltLoc - FVector(0.0f, 0.0f, 100.0f);
			const FRotator TargetRot(0.0f, BeltDir.Rotation().Yaw, 0.0f);
			SetActorLocationAndRotation(TargetLoc, TargetRot);
			return true;
		}
	}

	// 2. Automaton-only vehicle path snapping (reject Tractor/Truck/Explorer/Wagon/Universal paths)
	if (IsValid(HitActor) && HitActor->IsA<AFGVehiclePathSegment>()
		&& !AFFBuildableAutomatonWaystation::IsAutomatonPathSegmentActor(HitActor))
	{
		return false;
	}

	return Super::TrySnapToActor(hitResult);
}

void AFFAutomatonWaystationHologram::ScrollRotate(int32 delta, int32 step)
{
	if (IsValid(mSnappedConveyorBelt))
	{
		return;
	}
	Super::ScrollRotate(delta, step);
}

bool AFFAutomatonWaystationHologram::CanNudgeHologram() const
{
	if (IsValid(mSnappedConveyorBelt))
	{
		return false;
	}
	return Super::CanNudgeHologram();
}

void AFFAutomatonWaystationHologram::GetIgnoredClearanceActors(TSet<AActor*>& ignoredActors) const
{
	Super::GetIgnoredClearanceActors(ignoredActors);
	if (IsValid(mSnappedConveyorBelt))
	{
		ignoredActors.Add(mSnappedConveyorBelt.Get());
	}
}

bool AFFAutomatonWaystationHologram::ShouldActorBeConsideredForGuidelines(AActor* actor) const
{
	if (IsValid(mSnappedConveyorBelt) && actor == mSnappedConveyorBelt.Get())
	{
		return false;
	}
	return Super::ShouldActorBeConsideredForGuidelines(actor);
}

void AFFAutomatonWaystationHologram::CheckValidFloor()
{
	if (IsValid(mSnappedConveyorBelt))
	{
		return;
	}
	Super::CheckValidFloor();
}

void AFFAutomatonWaystationHologram::CheckValidPlacement()
{
	Super::CheckValidPlacement();

	if (IsValid(mSnappedConveyorBelt))
	{
		const float BeltLen = mSnappedConveyorBelt->GetLength();
		if (BeltLen < 400.0f || FMath::Abs(mSnappedBeltDirection.Z) > 0.15f)
		{
			AddConstructDisqualifier(UFGCDInvalidPlacement::StaticClass());
			return;
		}

		// Reject snapping onto sharp belt turns (same safety guard as Splitters/Mergers)
		FVector LocA, DirA, LocB, DirB;
		mSnappedConveyorBelt->GetLocationAndDirectionAtOffset(FMath::Max(0.0f, mSnappedBeltOffset - 150.0f), LocA, DirA);
		mSnappedConveyorBelt->GetLocationAndDirectionAtOffset(FMath::Min(BeltLen, mSnappedBeltOffset + 150.0f), LocB, DirB);
		const float CosAngle = FVector::DotProduct(DirA.GetSafeNormal(), DirB.GetSafeNormal());
		if (CosAngle < FMath::Cos(FMath::DegreesToRadians(22.0f)))
		{
			AddConstructDisqualifier(UFGCDInvalidPlacement::StaticClass());
		}
	}
}

void AFFAutomatonWaystationHologram::ConfigureComponents(AFGBuildable* inBuildable) const
{
	Super::ConfigureComponents(inBuildable);

	if (!HasAuthority() || !IsValid(mSnappedConveyorBelt) || mSnappedConveyorBelt->IsActorBeingDestroyed())
	{
		return;
	}

	AFFBuildableAutomatonWaystation* Waystation = Cast<AFFBuildableAutomatonWaystation>(inBuildable);
	if (!IsValid(Waystation))
	{
		return;
	}

	UFGFactoryConnectionComponent* WaystationInput = Waystation->GetStorageInput();
	UFGFactoryConnectionComponent* WaystationOutput = Waystation->GetStorageOutput();
	if (!IsValid(WaystationInput) || !IsValid(WaystationOutput))
	{
		return;
	}

	const float BeltLen = mSnappedConveyorBelt->GetLength();
	const float SplitOffset = FMath::Clamp(mSnappedBeltOffset, 100.0f, FMath::Max(100.0f, BeltLen - 100.0f));
	TArray<AFGBuildableConveyorBelt*> SplitBelts =
		AFGBuildableConveyorBelt::Split(mSnappedConveyorBelt.Get(), SplitOffset, false);

	if (SplitBelts.Num() == 2 && IsValid(SplitBelts[0]) && IsValid(SplitBelts[1]))
	{
		UFGFactoryConnectionComponent* UpstreamOut = SplitBelts[0]->GetConnection1();
		UFGFactoryConnectionComponent* DownstreamIn = SplitBelts[1]->GetConnection0();
		if (IsValid(UpstreamOut) && !UpstreamOut->IsConnected() && !WaystationInput->IsConnected())
		{
			UpstreamOut->SetConnection(WaystationInput);
		}
		if (IsValid(DownstreamIn) && !DownstreamIn->IsConnected() && !WaystationOutput->IsConnected())
		{
			WaystationOutput->SetConnection(DownstreamIn);
		}
		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFAutomatonWaystationHologram: Split belt at offset %.1f/%.1f cm and connected Waystation Input0/Output0."),
			SplitOffset, BeltLen);
	}
}

void AFFAutomatonWaystationHologram::SerializeConstructMessage(FArchive& ar, FNetConstructionID id)
{
	Super::SerializeConstructMessage(ar, id);
	ar << mSnappedConveyorBelt;
	ar << mSnappedBeltOffset;
}

// ============================================================================
// AFFBuildableAutomatonWaystation
// ============================================================================

bool AFFBuildableAutomatonWaystation::IsAutomatonPathSegmentActor(const AActor* Actor)
{
	if (!IsValid(Actor))
	{
		return false;
	}
	const FString ClsName = Actor->GetClass()->GetName();
	return ClsName.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase)
		|| ClsName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase);
}

bool AFFBuildableAutomatonWaystation::IsAutomatonPathHologram(const AFGVehiclePathSegmentHologram* Hologram)
{
	if (!IsValid(Hologram))
	{
		return false;
	}
	const FString HoloClassName = Hologram->GetClass()->GetName();
	if (HoloClassName.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase)
		|| HoloClassName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase))
	{
		return true;
	}
	if (IsValid(Hologram->mCurrentPathValidationVehicleClass))
	{
		const FString PresetName = Hologram->mCurrentPathValidationVehicleClass->GetName();
		if (PresetName.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase)
			|| PresetName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase))
		{
			return true;
		}
		const FString VehPath = Hologram->mCurrentPathValidationVehicleClass->mPathValidationConfig.VehicleClass.ToString();
		if (VehPath.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase)
			|| VehPath.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

AFFBuildableAutomatonWaystation::AFFBuildableAutomatonWaystation()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_AutomatonWaystation_Name", "Clockwork Automaton Waystation");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_AutomatonWaystation_Desc",
		"Compact splitter-sized brass-and-oak guild courier post exclusively for Clockwork Automatons. Houses 5 cargo slots with 1 inline belt input, 1 inline belt output, 0 MW mechanical clockwork operation, and no fuel port required.");

	// 5-slot compact storage, quick 3-second clockwork transfer cycle, 0 MW mechanical operation
	mStorageInventorySize = 5;
	mFuelInventorySize = 1; // Kept at 1 with zero fuel belt ports so vanilla Widget_DockingStation stays valid
	mIsFluidStorageInventory = false;
	mLoadUnloadCycleLength = 3.0f;
	mForceVehicleFuelType = false;

	mPowerConsumption = 0.0f;
	OverridePowerConsumption(false);

	mHologramClass = AFFAutomatonWaystationHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = TSoftClassPtr<UFGInteractWidget>(FSoftObjectPath(kDockingWidgetPath));

	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	// Visual static mesh (4m x 4m splitter-sized brass-and-oak kiosk, grounded at Z=0).
	// Rotated +90 deg Yaw so:
	//   - Belt Input (-X) & Output (+X) match exact Splitter/Merger convention
	//   - Front copper awning / lantern / dispatch chute face +Y
	//   - Automaton docking lane at (0, +300, 0) runs parallel to +/-X (exact Build_TruckStation convention)
	mBodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	mBodyMesh->SetupAttachment(RootComponent);
	mBodyMesh->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mBodyMesh->SetMobility(EComponentMobility::Stationary);
	mBodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	// Fallback collision box strictly within 4m x 4m footprint (disabled once mesh UCX loads)
	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("WaystationCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 165.0f));
	mCollisionBox->InitBoxExtent(FVector(194.0f, 194.0f, 165.0f));
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	// Drive-Past Inline Belt Input (-X side, exact Splitter/Merger axis & foundation height Z = 100 cm)
	mStorageInput = CreateDefaultSubobject<UFGFactoryConnectionComponent>(TEXT("Input0"));
	mStorageInput->SetupAttachment(RootComponent);
	mStorageInput->SetRelativeLocation(FVector(-200.0f, 0.0f, 100.0f));
	mStorageInput->SetRelativeRotation(FRotator(0.0f, 180.0f, 0.0f));
	mStorageInput->SetDirection(EFactoryConnectionDirection::FCD_INPUT);
	mStorageInput->SetConnectorClearance(0.0f);

	// Drive-Past Inline Belt Output (+X side, exact Splitter/Merger axis & foundation height Z = 100 cm)
	mStorageOutput = CreateDefaultSubobject<UFGFactoryConnectionComponent>(TEXT("Output0"));
	mStorageOutput->SetupAttachment(RootComponent);
	mStorageOutput->SetRelativeLocation(FVector(200.0f, 0.0f, 100.0f));
	mStorageOutput->SetRelativeRotation(FRotator(0.0f, 0.0f, 0.0f));
	mStorageOutput->SetDirection(EFactoryConnectionDirection::FCD_OUTPUT);
	mStorageOutput->SetConnectorClearance(0.0f);

	// Automaton docking target directly in front of the +Y dispatch chute/awning,
	// aligned parallel along +X (matching vanilla AFGDockingStationHologram's +/-X path snap axis,
	// keeping the 4m x 4m kiosk 3.0 m clear to the side of the vehicle path so it never blocks the track!)
	if (!IsValid(mDockingTargetNodeLocation))
	{
		mDockingTargetNodeLocation = CreateDefaultSubobject<USceneComponent>(TEXT("DockingTarget"));
		mDockingTargetNodeLocation->SetupAttachment(RootComponent);
	}
	mDockingTargetNodeLocation->SetRelativeLocation(FVector(0.0f, 300.0f, 0.0f));
	mDockingTargetNodeLocation->SetRelativeRotation(FRotator(0.0f, 0.0f, 0.0f));

	// Warm amber shadowless carriage lantern light beneath the +Y front copper awning
	mLanternLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("LanternLight"));
	mLanternLight->SetupAttachment(RootComponent);
	mLanternLight->SetRelativeLocation(FVector(0.0f, 215.0f, 225.0f));
	mLanternLight->SetIntensity(3.0f);
	mLanternLight->SetLightColor(FLinearColor(1.0f, 0.72f, 0.34f));
	mLanternLight->SetAttenuationRadius(520.0f);
	mLanternLight->SetCastShadows(false);
	mLanternLight->SetMobility(EComponentMobility::Stationary);

	// Strict 4m x 4m splitter clearance (leaves +X Automaton driving lane completely unobstructed)
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-198.0f, -198.0f, 0.0f), FVector(198.0f, 198.0f, 360.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableAutomatonWaystation::ConfigureCDOVisuals()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}
	AFFBuildableAutomatonWaystation* TargetCDO = GetMutableDefault<AFFBuildableAutomatonWaystation>();
	if (!IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepWaystationMesh();
	if (IsValid(Mesh) && IsValid(TargetCDO->mBodyMesh))
	{
		TargetCDO->mBodyMesh->SetStaticMesh(Mesh);
	}
	if (UClass* NodeClass = LoadAndKeepDockingPathNodeClass())
	{
		TargetCDO->mDockingTargetNodeClass = NodeClass;
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GCachedWaystationMapIcon.IsValid())
		{
			if (UTexture2D* MapIcon = LoadObject<UTexture2D>(nullptr, kWaystationIcon256Path))
			{
				FFantisFactoryModule::KeepAssetAlive(MapIcon);
				GCachedWaystationMapIcon = MapIcon;
			}
		}
		if (GCachedWaystationMapIcon.IsValid())
		{
			TargetCDO->mActorRepresentationTexture = GCachedWaystationMapIcon.Get();
		}
	}
#endif
	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFBuildableAutomatonWaystation: Configured CDO mesh=%s, dockingNodeClass=%s."),
		IsValid(Mesh) ? *Mesh->GetName() : TEXT("None"),
		IsValid(TargetCDO->mDockingTargetNodeClass) ? *TargetCDO->mDockingTargetNodeClass->GetName() : TEXT("None"));
}

void AFFBuildableAutomatonWaystation::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}
	if (!IsValid(mDockingTargetNodeClass))
	{
		if (UClass* NodeClass = LoadAndKeepDockingPathNodeClass())
		{
			mDockingTargetNodeClass = NodeClass;
		}
	}
	UStaticMesh* Mesh = LoadAndKeepWaystationMesh();
	if (IsValid(mBodyMesh) && IsValid(Mesh))
	{
		if (mBodyMesh->GetStaticMesh() != Mesh)
		{
			mBodyMesh->SetStaticMesh(Mesh);
			if (!IsRunningDedicatedServer())
			{
				mBodyMesh->EmptyOverrideMaterials();
			}
		}
		if (!IsRunningDedicatedServer())
		{
			mBodyMesh->SetVisibility(true, false);
			mBodyMesh->SetHiddenInGame(false, false);
		}
		if (IsValid(mCollisionBox))
		{
			mCollisionBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
#if UE_SERVER
	if (IsValid(mLanternLight))
	{
		mLanternLight->SetVisibility(false);
	}
#else
	if (IsRunningDedicatedServer() && IsValid(mLanternLight))
	{
		mLanternLight->SetVisibility(false);
	}
#endif
}

void AFFBuildableAutomatonWaystation::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableAutomatonWaystation::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableAutomatonWaystation::BeginPlay()
{
	ApplyCachedVisualMeshes();
	if (!IsValid(mDockingTargetNodeClass))
	{
		if (UClass* NodeClass = LoadAndKeepDockingPathNodeClass())
		{
			mDockingTargetNodeClass = NodeClass;
		}
	}
	Super::BeginPlay();

	// 0 MW mechanical clockwork: always powered, zero external wire required
	mPowerConsumption = 0.0f;
	mHasPower = 1;

	// Enforce exact 5-slot storage inventory and wire Output0 / Input0 cleanly (zero fuel connections)
	if (IsValid(mInventory))
	{
		if (HasAuthority() && mInventory->GetSizeLinear() != 5)
		{
			mInventory->Resize(5);
		}
		if (IsValid(mStorageOutput) && mStorageOutput->GetInventory() != mInventory)
		{
			mStorageOutput->SetInventory(mInventory);
		}
	}
	mFuelConnections.Reset();
	if (IsValid(mStorageInput) && !mStorageInputConnections.Contains(mStorageInput))
	{
		mStorageInputConnections.Add(mStorageInput);
	}

	GActiveAutomatonWaystations.Add(this);
	ApplyCachedVisualMeshes();

	// Recover any Automaton left docked from a save where loading already finished
	if (HasAuthority() && IsValid(mDockedActor) && !mIsLoadUnloading)
	{
		if (UWorld* World = GetWorld())
		{
			TWeakObjectPtr<AFFBuildableAutomatonWaystation> WeakSelf(this);
			World->GetTimerManager().SetTimerForNextTick([WeakSelf]()
			{
				if (AFFBuildableAutomatonWaystation* Self = WeakSelf.Get())
				{
					if (Self->HasAuthority() && IsValid(Self->mDockedActor) && !Self->mIsLoadUnloading)
					{
						UE_LOG(LogFantisFactory, Log,
							TEXT("AFFBuildableAutomatonWaystation::BeginPlay: Recovering finished dock for %s."),
							*GetNameSafe(Self->mDockedActor));
						Self->ForceUndockActor();
					}
				}
			});
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyMeshPrimitiveData(GetCustomizationData_Native());
	}
#endif
}

void AFFBuildableAutomatonWaystation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GActiveAutomatonWaystations.Remove(this);
	Super::EndPlay(EndPlayReason);
}

bool AFFBuildableAutomatonWaystation::CanProduce_Implementation() const
{
	// Pure mechanical 0 MW kiosk: produce ONLY while actively loading/unloading a docked Automaton.
	// Once Factory_LoadUnloadVehicleComplete() clears mIsLoadUnloading, returning false lets
	// AFGBuildableFactory::Factory_Tick() transition to Factory_StopProducing() and undock cleanly.
	return !IsProductionPaused()
		&& IsValid(mDockedActor)
		&& (mIsLoadUnloading || mAwaitingLoadStart.load(std::memory_order_acquire));
}

void AFFBuildableAutomatonWaystation::ScheduleUndockIfFinishedOnWorkerThread()
{
	if (!HasAuthority() || !IsValid(mDockedActor) || mIsLoadUnloading
		|| mAwaitingLoadStart.load(std::memory_order_acquire))
	{
		return;
	}
	if (mPendingUndockOnMainThread.exchange(true, std::memory_order_acq_rel))
	{
		return;
	}
	TWeakObjectPtr<AFFBuildableAutomatonWaystation> WeakSelf(this);
	ScheduleTaskOnMainThread(FSimpleDelegate::CreateLambda([WeakSelf]()
	{
		if (AFFBuildableAutomatonWaystation* Self = WeakSelf.Get())
		{
			Self->mPendingUndockOnMainThread.store(false, std::memory_order_release);
			if (Self->HasAuthority() && IsValid(Self->mDockedActor) && !Self->mIsLoadUnloading
				&& !Self->mAwaitingLoadStart.load(std::memory_order_acquire))
			{
				UE_LOG(LogFantisFactory, Log,
					TEXT("AFFBuildableAutomatonWaystation: Releasing completed dock for %s."),
					*GetNameSafe(Self->mDockedActor));
				Self->ForceUndockActor();
			}
		}
	}));
}

void AFFBuildableAutomatonWaystation::Factory_Tick(float dt)
{
	if (mIsLoadUnloading)
	{
		mAwaitingLoadStart.store(false, std::memory_order_release);
	}
	Super::Factory_Tick(dt);
	if (mIsLoadUnloading)
	{
		mAwaitingLoadStart.store(false, std::memory_order_release);
	}
	ScheduleUndockIfFinishedOnWorkerThread();
}

void AFFBuildableAutomatonWaystation::Factory_StopProducing()
{
	Super::Factory_StopProducing();
	ScheduleUndockIfFinishedOnWorkerThread();
}

bool AFFBuildableAutomatonWaystation::IsAutomatonVehicleActor(const AActor* Actor)
{
	if (!IsValid(Actor))
	{
		return false;
	}
	const FString ClsName = Actor->GetClass()->GetName();
	return ClsName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase)
		|| ClsName.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase);
}

bool AFFBuildableAutomatonWaystation::IsAutomatonWaystationPathNode(const AFGVehiclePathNode* PathNode)
{
	if (!IsValid(PathNode))
	{
		return false;
	}
	for (auto It = GActiveAutomatonWaystations.CreateIterator(); It; ++It)
	{
		AFFBuildableAutomatonWaystation* Station = It->Get();
		if (!IsValid(Station) || Station->IsActorBeingDestroyed())
		{
			It.RemoveCurrent();
			continue;
		}
		if (Station->GetDockingPathNode() == PathNode)
		{
			return true;
		}
	}
	return false;
}

bool AFFBuildableAutomatonWaystation::DockActor(AActor* actor)
{
	if (!IsAutomatonVehicleActor(actor))
	{
		return false;
	}
	mHasPower = 1;
	const bool bDocked = Super::DockActor(actor);
	if (bDocked)
	{
		mAwaitingLoadStart.store(!mIsLoadUnloading, std::memory_order_release);
		mPendingUndockOnMainThread.store(false, std::memory_order_release);
		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFBuildableAutomatonWaystation::DockActor(%s): docked=1 mIsLoadUnloading=%d mHasDockedActor=%d"),
			*GetNameSafe(actor), mIsLoadUnloading ? 1 : 0, mHasDockedActor ? 1 : 0);
	}
	return bDocked;
}

void AFFBuildableAutomatonWaystation::ForceUndockActor()
{
	mAwaitingLoadStart.store(false, std::memory_order_release);
	mPendingUndockOnMainThread.store(false, std::memory_order_release);
	Super::ForceUndockActor();
}

void AFFBuildableAutomatonWaystation::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || GbWaystationHooksInstalled)
	{
		return;
	}
	GbWaystationHooksInstalled = true;

	// 1. Block non-Automaton vehicle path holograms (Tractor, Truck, Explorer, Wagon, Universal)
	//    from passing compatibility checks against any Clockwork Automaton Waystation docking node.
	GPathCheckNodeCompatHandle = SUBSCRIBE_METHOD(
		AFGVehiclePathSegmentHologram::CheckNodeCompatibility,
		[](auto& Scope, const AFGVehiclePathSegmentHologram* Self, const AFGVehiclePathNode* PathNode, bool /*bIsArriving*/)
		{
			if (IsAutomatonWaystationPathNode(PathNode) && !IsAutomatonPathHologram(Self))
			{
				Scope.Override(false);
			}
		});

	// 2. Also prevent non-Automaton path holograms from snapping directly onto a Waystation docking node.
	GPathTrySnapNodeHandle = SUBSCRIBE_METHOD(
		AFGVehiclePathSegmentHologram::TrySnapToPathNode,
		[](auto& Scope, AFGVehiclePathSegmentHologram* Self, AFGVehiclePathNode* PathNode)
		{
			if (IsAutomatonWaystationPathNode(PathNode) && !IsAutomatonPathHologram(Self))
			{
				Scope.Override(false);
			}
		});

	UE_LOG(LogFantisFactory, Log, TEXT("AFFBuildableAutomatonWaystation: Installed Automaton-only vehicle path hooks."));
}

void AFFBuildableAutomatonWaystation::UninstallRuntimeHooks()
{
	if (!GbWaystationHooksInstalled)
	{
		return;
	}
	GbWaystationHooksInstalled = false;
	GActiveAutomatonWaystations.Reset();

	if (GPathCheckNodeCompatHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGVehiclePathSegmentHologram::CheckNodeCompatibility, GPathCheckNodeCompatHandle);
		GPathCheckNodeCompatHandle.Reset();
	}
	if (GPathTrySnapNodeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGVehiclePathSegmentHologram::TrySnapToPathNode, GPathTrySnapNodeHandle);
		GPathTrySnapNodeHandle.Reset();
	}
}
