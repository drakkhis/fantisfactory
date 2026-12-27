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
#include "FGActorRepresentation.h"
#include "FGActorRepresentationManager.h"
#include "FGConstructDisqualifier.h"
#include "FGDismantleInterface.h"
#include "FGFactoryConnectionComponent.h"
#include "FGInventoryComponent.h"
#include "FGSwatchGroup.h"
#include "Hologram/FGDockingStationHologram.h"
#include "Hologram/FGHologramBuildModeDescriptor.h"
#include "Hologram/FGVehiclePathSegmentHologram.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CoreMiscDefines.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "Patching/NativeHookManager.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"
#include "WheeledVehicles/FGDockingStationIdentifier.h"
#include "WheeledVehicles/FGVehiclePathNode.h"
#include "WheeledVehicles/FGVehiclePathPreset.h"
#include "WheeledVehicles/FGVehiclePathSegment.h"
#include "WheeledVehicles/FGVehicleSubsystem.h"
#include "WheeledVehicles/FGWheeledVehicle.h"

namespace
{
constexpr TCHAR kWaystationMeshPath[] =
	TEXT("/FantisFactory/Shop/Meshes/SM_FF_AutomatonWaystation.SM_FF_AutomatonWaystation");
constexpr TCHAR kWaystationArmBoomMeshPath[] =
	TEXT("/FantisFactory/Shop/Meshes/SM_FF_WaystationArm_Boom.SM_FF_WaystationArm_Boom");
constexpr TCHAR kWaystationArmForearmMeshPath[] =
	TEXT("/FantisFactory/Shop/Meshes/SM_FF_WaystationArm_Forearm.SM_FF_WaystationArm_Forearm");
constexpr TCHAR kWaystationArmParcelMeshPath[] =
	TEXT("/FantisFactory/Shop/Meshes/SM_FF_WaystationArm_Parcel.SM_FF_WaystationArm_Parcel");
constexpr TCHAR kWaystationMapIconPackagePath[] =
	TEXT("/FantisFactoryIcons/UI/IconsMono/T_Icon_Mono_AutomatonWaystation_256");
constexpr TCHAR kWaystationMapIconPath[] =
	TEXT("/FantisFactoryIcons/UI/IconsMono/T_Icon_Mono_AutomatonWaystation_256.T_Icon_Mono_AutomatonWaystation_256");
constexpr TCHAR kWaystationFallbackMapIconPath[] =
	TEXT("/Game/FactoryGame/Interface/UI/Assets/Map/MapCompass_Icon_truck.MapCompass_Icon_truck");
constexpr TCHAR kCompassIconVehicleStationMatPath[] =
	TEXT("/Game/FactoryGame/Interface/UI/Minimap/IconMaterials/MI_CompassIcon_VehicleStation.MI_CompassIcon_VehicleStation");
constexpr TCHAR kBuildModeDefaultPath[] =
	TEXT("/Game/FactoryGame/Buildable/Factory/-Shared/BuildGunModes/BuildMode_Default.BuildMode_Default_C");
constexpr TCHAR kBuildModeReversedPath[] =
	TEXT("/Game/FactoryGame/Buildable/Factory/-Shared/BuildGunModes/BuildMode_Reversed.BuildMode_Reversed_C");
constexpr TCHAR kDockingPathNodeClassPath[] =
	TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Build_VehiclePathNode_DockingStation.Build_VehiclePathNode_DockingStation_C");
constexpr TCHAR kDockingWidgetPath[] =
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_DockingStation.Widget_DockingStation_C");

TWeakObjectPtr<UStaticMesh> GCachedWaystationMesh;
TWeakObjectPtr<UStaticMesh> GCachedWaystationArmBoomMesh;
TWeakObjectPtr<UStaticMesh> GCachedWaystationArmForearmMesh;
TWeakObjectPtr<UStaticMesh> GCachedWaystationArmParcelMesh;
TWeakObjectPtr<UTexture2D> GCachedWaystationMapIcon;
TWeakObjectPtr<UTexture2D> GCachedWaystationCustomMapIcon;
TWeakObjectPtr<UMaterialInterface> GCachedWaystationCompassMat;
TWeakObjectPtr<UClass> GCachedBuildModeDefault;
TWeakObjectPtr<UClass> GCachedBuildModeReversed;
TWeakObjectPtr<UClass> GCachedDockingPathNodeClass;
TSet<TWeakObjectPtr<AFFBuildableAutomatonWaystation>> GActiveAutomatonWaystations;

bool GbWaystationHooksInstalled = false;
bool GbAttemptedWaystationMapIconLoad = false;
bool GbAttemptedWaystationCustomIconLoad = false;
FDelegateHandle GPathCheckNodeCompatHandle;
FDelegateHandle GPathTrySnapNodeHandle;
FDelegateHandle GDockingStationGetChildDismantleHandle;
FDelegateHandle GDockingStationDismantleHandle;
FDelegateHandle GDockingStationEndPlayHandle;

bool ShouldPreserveVehiclePathForDockingStation(const AFGBuildableDockingStation* Station)
{
	if (!IsValid(Station) || Station->HasAnyFlags(RF_ClassDefaultObject))
	{
		return false;
	}
	if (Station->IsA<AFFBuildableAutomatonWaystation>())
	{
		return true;
	}
	const UClass* StationClass = Station->GetClass();
	if (!IsValid(StationClass))
	{
		return false;
	}
	const FString ClsName = StationClass->GetName();
	return ClsName.Equals(TEXT("Build_TruckStation_C"), ESearchCase::IgnoreCase)
		|| ClsName.Equals(TEXT("Build_FluidTruckStation_C"), ESearchCase::IgnoreCase);
}

void PreserveConnectedVehiclePathForDockingStation(AFGBuildableDockingStation* Station)
{
	if (!IsValid(Station) || !Station->HasAuthority() || Station->HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}
	UWorld* World = Station->GetWorld();
	if (!IsValid(World) || World->bIsTearingDown || Station->GetBlueprintDesigner() != nullptr)
	{
		return;
	}

	TSet<TWeakObjectPtr<AFGWheeledVehicle>> AffectedVehicles;
	AActor* DockedActor = Station->GetDockedActor();
	if (AFGWheeledVehicle* DockedVehicle = Cast<AFGWheeledVehicle>(DockedActor))
	{
		AffectedVehicles.Add(DockedVehicle);
	}
	if (IsValid(DockedActor))
	{
		Station->ForceUndockActor();
	}

	AFGVehiclePathNode* DockNode = Station->GetDockingPathNode();
	if (!IsValid(DockNode) || DockNode->IsActorBeingDestroyed())
	{
		return;
	}

	const TArray<AFGVehiclePathSegment*>& Arriving = DockNode->GetArrivingConnections();
	const TArray<AFGVehiclePathSegment*>& Leaving = DockNode->GetLeavingConnections();
	if (Arriving.Num() == 0 && Leaving.Num() == 0)
	{
		return;
	}

	auto GatherVehicles = [&AffectedVehicles](const TArray<AFGVehiclePathSegment*>& Segments)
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
	GatherVehicles(Arriving);
	GatherVehicles(Leaving);

	AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(Station);
	if (!IsValid(VehicleSys))
	{
		return;
	}

	AFGVehiclePathNode* ReplacementNode = VehicleSys->CreateNewVehiclePathNode(
		DockNode->GetActorLocation(), Station);
	if (!IsValid(ReplacementNode))
	{
		return;
	}

	// Migrate arriving & leaving segments onto the plain non-persistent node (bounded 2-pass loop
	// handles even a single-segment closed self-loop starting and ending at DockNode).
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		if (!IsValid(DockNode) || DockNode->IsActorBeingDestroyed())
		{
			break;
		}
		if (DockNode->GetArrivingConnections().Num() == 0
			&& DockNode->GetLeavingConnections().Num() == 0)
		{
			break;
		}
		DockNode->MoveConnectionsToNode(ReplacementNode);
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

	UE_LOG(LogFantisFactory, Log,
		TEXT("FantisFactory: Migrated connected vehicle path from '%s' (%s) onto plain node '%s' before dismantle (ReboundVehicles=%d)."),
		*GetNameSafe(Station), *GetNameSafe(Station->GetClass()),
		*GetNameSafe(ReplacementNode), AffectedVehicles.Num());
}

UStaticMesh* LoadAndKeepStaticMeshCached(TWeakObjectPtr<UStaticMesh>& CacheSlot, const TCHAR* AssetPath)
{
	if (CacheSlot.IsValid())
	{
		return CacheSlot.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableAutomatonWaystation: Failed to load mesh '%s'."), AssetPath);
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
	CacheSlot = Loaded;
	return Loaded;
}

UStaticMesh* LoadAndKeepWaystationMesh()
{
	return LoadAndKeepStaticMeshCached(GCachedWaystationMesh, kWaystationMeshPath);
}

#if !UE_SERVER
UStaticMesh* LoadAndKeepWaystationArmBoomMesh()
{
	return LoadAndKeepStaticMeshCached(GCachedWaystationArmBoomMesh, kWaystationArmBoomMeshPath);
}

UStaticMesh* LoadAndKeepWaystationArmForearmMesh()
{
	return LoadAndKeepStaticMeshCached(GCachedWaystationArmForearmMesh, kWaystationArmForearmMeshPath);
}

UStaticMesh* LoadAndKeepWaystationArmParcelMesh()
{
	return LoadAndKeepStaticMeshCached(GCachedWaystationArmParcelMesh, kWaystationArmParcelMeshPath);
}
#endif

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

TSubclassOf<UFGHologramBuildModeDescriptor> LoadAndKeepDefaultBuildMode()
{
	if (!GCachedBuildModeDefault.IsValid())
	{
		if (UClass* Loaded = LoadClass<UFGHologramBuildModeDescriptor>(nullptr, kBuildModeDefaultPath))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedBuildModeDefault = Loaded;
		}
	}
	return GCachedBuildModeDefault.Get();
}

TSubclassOf<UFGHologramBuildModeDescriptor> LoadAndKeepReversedBuildMode()
{
	if (!GCachedBuildModeReversed.IsValid())
	{
		if (UClass* Loaded = LoadClass<UFGHologramBuildModeDescriptor>(nullptr, kBuildModeReversedPath))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedBuildModeReversed = Loaded;
		}
	}
	return GCachedBuildModeReversed.Get();
}

UTexture2D* LoadAndKeepCustomWaystationMapIconOnly()
{
	if (GCachedWaystationCustomMapIcon.IsValid())
	{
		return GCachedWaystationCustomMapIcon.Get();
	}
	if (GbAttemptedWaystationCustomIconLoad)
	{
		return nullptr;
	}
	GbAttemptedWaystationCustomIconLoad = true;
	if (!FPackageName::MountPointExists(TEXT("/FantisFactoryIcons/"))
		|| !FPackageName::DoesPackageExist(kWaystationMapIconPackagePath))
	{
		return nullptr;
	}
	if (UTexture2D* Loaded = LoadObject<UTexture2D>(nullptr, kWaystationMapIconPath))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GCachedWaystationCustomMapIcon = Loaded;
		return Loaded;
	}
	return nullptr;
}

UTexture2D* LoadAndKeepWaystationMapIcon()
{
	if (GCachedWaystationMapIcon.IsValid())
	{
		return GCachedWaystationMapIcon.Get();
	}
	if (GbAttemptedWaystationMapIconLoad)
	{
		return nullptr;
	}
	GbAttemptedWaystationMapIconLoad = true;
	if (UTexture2D* CustomIcon = LoadAndKeepCustomWaystationMapIconOnly())
	{
		GCachedWaystationMapIcon = CustomIcon;
		return CustomIcon;
	}
	// Dedicated Servers without client-only FantisFactoryIcons still replicate mRepresentationTexture;
	// fall back to a valid vanilla map icon on Authority so clients never receive nullptr, while
	// client-side AFGActorRepresentationManager delegates inject the custom Waystation icon locally.
	if (UTexture2D* Fallback = LoadObject<UTexture2D>(nullptr, kWaystationFallbackMapIconPath))
	{
		FFantisFactoryModule::KeepAssetAlive(Fallback);
		GCachedWaystationMapIcon = Fallback;
		return Fallback;
	}
	return nullptr;
}

UMaterialInterface* LoadAndKeepWaystationCompassMaterial()
{
	// IMPORTANT: Always return the static cooked UMaterialInstanceConstant (NEVER a transient MID).
	// Both the Map and Compass create their own UMaterialInstanceDynamic from GetRepresentationCompassMaterial()
	// and UFGActorRepresentation::UpdateRepresentationCompassMaterial() automatically injects
	// mActorRepresentationTexture into the "Icon" texture parameter and GetRepresentationColor() into "PrimaryColor".
	if (GCachedWaystationCompassMat.IsValid())
	{
		return GCachedWaystationCompassMat.Get();
	}
	if (UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, kCompassIconVehicleStationMatPath))
	{
		FFantisFactoryModule::KeepAssetAlive(BaseMat);
		GCachedWaystationCompassMat = BaseMat;
		return BaseMat;
	}
	return nullptr;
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
	DOREPLIFETIME(AFFAutomatonWaystationHologram, mBeltSnapFlipped);
	DOREPLIFETIME(AFFAutomatonWaystationHologram, mEffectiveReversedBeltFlow);
}

void AFFAutomatonWaystationHologram::BeginPlay()
{
	if (TSubclassOf<UFGHologramBuildModeDescriptor> DefaultMode = LoadAndKeepDefaultBuildMode())
	{
		mDefaultBuildMode = DefaultMode;
	}
	Super::BeginPlay();
	AddValidHitClass(AFGBuildableConveyorBelt::StaticClass());
	mIsReversedBuildMode = IsCurrentBuildMode(LoadAndKeepReversedBuildMode());
	mEffectiveReversedBeltFlow = mIsReversedBuildMode;
	UpdateHologramBeltFlowVisuals(mEffectiveReversedBeltFlow);
}

void AFFAutomatonWaystationHologram::GetSupportedBuildModes_Implementation(
	TArray<TSubclassOf<UFGBuildGunModeDescriptor>>& out_buildmodes) const
{
	out_buildmodes.Reset();
	if (TSubclassOf<UFGHologramBuildModeDescriptor> DefaultMode = LoadAndKeepDefaultBuildMode())
	{
		out_buildmodes.Add(DefaultMode);
	}
	if (TSubclassOf<UFGHologramBuildModeDescriptor> ReversedMode = LoadAndKeepReversedBuildMode())
	{
		out_buildmodes.Add(ReversedMode);
	}
}

void AFFAutomatonWaystationHologram::OnBuildModeChanged(TSubclassOf<UFGHologramBuildModeDescriptor> buildMode)
{
	Super::OnBuildModeChanged(buildMode);
	const bool bNowReversed = (buildMode == LoadAndKeepReversedBuildMode());
	mIsReversedBuildMode = bNowReversed;
	if (IsValid(mSnappedConveyorBelt))
	{
		mBeltSnapFlipped = bNowReversed;
		mEffectiveReversedBeltFlow = mBeltSnapFlipped;
	}
	else
	{
		mEffectiveReversedBeltFlow = mIsReversedBuildMode;
	}
	UpdateHologramBeltFlowVisuals(mEffectiveReversedBeltFlow);
}

TSubclassOf<UFGHologramBuildModeDescriptor> AFFAutomatonWaystationHologram::SampleBuildGunMode(AFGBuildable* buildable) const
{
	if (const AFFBuildableAutomatonWaystation* Waystation = Cast<AFFBuildableAutomatonWaystation>(buildable))
	{
		if (Waystation->IsBeltFlowReversed())
		{
			return LoadAndKeepReversedBuildMode();
		}
		return LoadAndKeepDefaultBuildMode();
	}
	return Super::SampleBuildGunMode(buildable);
}

void AFFAutomatonWaystationHologram::UpdateHologramBeltFlowVisuals(bool bReversed)
{
	if (bReversed == mAppliedVisualReversedFlow)
	{
		return;
	}

	const FVector InputLoc = bReversed ? FVector(200.0f, 0.0f, 100.0f) : FVector(-200.0f, 0.0f, 100.0f);
	const FRotator InputRot = bReversed ? FRotator(0.0f, 0.0f, 0.0f) : FRotator(0.0f, 180.0f, 0.0f);
	const FVector OutputLoc = bReversed ? FVector(-200.0f, 0.0f, 100.0f) : FVector(200.0f, 0.0f, 100.0f);
	const FRotator OutputRot = bReversed ? FRotator(0.0f, 180.0f, 0.0f) : FRotator(0.0f, 0.0f, 0.0f);

	for (UFGFactoryConnectionComponent* Conn : mCachedFactoryConnectionComponents)
	{
		if (!IsValid(Conn))
		{
			continue;
		}
		if (Conn->GetDirection() == EFactoryConnectionDirection::FCD_INPUT)
		{
			Conn->SetRelativeLocationAndRotation(InputLoc, InputRot);
		}
		else if (Conn->GetDirection() == EFactoryConnectionDirection::FCD_OUTPUT)
		{
			Conn->SetRelativeLocationAndRotation(OutputLoc, OutputRot);
		}
	}

	// If vanilla SetupFactoryConnectionMesh attached green/orange arrow meshes directly to RootComponent
	// (rather than to the UFGFactoryConnectionComponent), rotate their relative XY+Yaw by 180 deg around Z.
	TArray<UStaticMeshComponent*> StaticMeshes;
	GetComponents<UStaticMeshComponent>(StaticMeshes);
	for (UStaticMeshComponent* SMC : StaticMeshes)
	{
		if (!IsValid(SMC) || SMC->GetAttachParent() != RootComponent)
		{
			continue;
		}
		const bool bIsConnIndicator =
			SMC->ComponentHasTag(AFGBuildableHologram::mInputConnectionMeshTag)
			|| SMC->ComponentHasTag(AFGBuildableHologram::mOutputConnectionMeshTag);
		if (bIsConnIndicator)
		{
			const FVector CurLoc = SMC->GetRelativeLocation();
			const FRotator CurRot = SMC->GetRelativeRotation();
			SMC->SetRelativeLocationAndRotation(
				FVector(-CurLoc.X, -CurLoc.Y, CurLoc.Z),
				FRotator(CurRot.Pitch, FRotator::NormalizeAxis(CurRot.Yaw + 180.0f), CurRot.Roll));
		}
	}

	mAppliedVisualReversedFlow = bReversed;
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
	mEffectiveReversedBeltFlow = mIsReversedBuildMode;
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

			// Waystation ports sit at local Z = +100 cm (exact Splitter/Merger height on a foundation).
			// Scrolling while snapped to a belt flips the entire kiosk 180 deg so the awning & Automaton
			// lane switch to the opposite side of the belt, while swapping Input0/Output0 so belt flow stays aligned!
			mEffectiveReversedBeltFlow = mBeltSnapFlipped;
			const FVector TargetLoc = BeltLoc - FVector(0.0f, 0.0f, 100.0f);
			const float BaseYaw = BeltDir.Rotation().Yaw;
			const float TargetYaw = mBeltSnapFlipped ? FRotator::NormalizeAxis(BaseYaw + 180.0f) : BaseYaw;
			const FRotator TargetRot(0.0f, TargetYaw, 0.0f);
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

void AFFAutomatonWaystationHologram::PostHologramPlacement(const FHitResult& hitResult, bool callForChildren)
{
	Super::PostHologramPlacement(hitResult, callForChildren);
	UpdateHologramBeltFlowVisuals(mEffectiveReversedBeltFlow);
}

void AFFAutomatonWaystationHologram::ScrollRotate(int32 delta, int32 step)
{
	if (IsValid(mSnappedConveyorBelt))
	{
		if (delta != 0)
		{
			mBeltSnapFlipped = !mBeltSnapFlipped;
			mEffectiveReversedBeltFlow = mBeltSnapFlipped;
			// Rotate hologram 180 deg immediately so locked-hologram (H) mode stays aligned with port arrows.
			FRotator NewRot = GetActorRotation();
			NewRot.Yaw = FRotator::NormalizeAxis(NewRot.Yaw + 180.0f);
			SetActorRotation(NewRot);
			UpdateHologramBeltFlowVisuals(mEffectiveReversedBeltFlow);
		}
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
		FVector BeltLoc, BeltDir;
		mSnappedConveyorBelt->GetLocationAndDirectionAtOffset(FMath::Clamp(mSnappedBeltOffset, 0.0f, BeltLen), BeltLoc, BeltDir);
		if (BeltLen < 400.0f || FMath::Abs(BeltDir.Z) > 0.15f)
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

void AFFAutomatonWaystationHologram::ConfigureActor(AFGBuildable* inBuildable) const
{
	Super::ConfigureActor(inBuildable);
	if (AFFBuildableAutomatonWaystation* Waystation = Cast<AFFBuildableAutomatonWaystation>(inBuildable))
	{
		Waystation->SetReversedBeltFlow(mEffectiveReversedBeltFlow);
	}
}

void AFFAutomatonWaystationHologram::ConfigureComponents(AFGBuildable* inBuildable) const
{
	Super::ConfigureComponents(inBuildable);

	AFFBuildableAutomatonWaystation* Waystation = Cast<AFFBuildableAutomatonWaystation>(inBuildable);
	if (IsValid(Waystation))
	{
		Waystation->SetReversedBeltFlow(mEffectiveReversedBeltFlow);
		Waystation->ApplyBeltFlowOrientation();
	}

	if (!HasAuthority() || !IsValid(mSnappedConveyorBelt) || mSnappedConveyorBelt->IsActorBeingDestroyed() || !IsValid(Waystation))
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
	ar << mBeltSnapFlipped;
	ar << mEffectiveReversedBeltFlow;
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

	// Articulated clockwork courier arm mounted inside the front +Y recessed dispatch hatch (Z = 166 cm).
	// Subobjects are constructed identically on server & client for NetGUID parity; meshes & animation tick are client-only.
	mArmRoot = CreateDefaultSubobject<USceneComponent>(TEXT("CourierArmRoot"));
	mArmRoot->SetupAttachment(RootComponent);
	mArmRoot->SetRelativeLocation(FVector(0.0f, 126.0f, 166.0f));
	mArmRoot->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mArmRoot->SetMobility(EComponentMobility::Movable);

	mArmBoomMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CourierArmBoom"));
	mArmBoomMesh->SetupAttachment(mArmRoot);
	mArmBoomMesh->SetRelativeLocation(FVector(-72.0f, 0.0f, 0.0f));
	mArmBoomMesh->SetMobility(EComponentMobility::Movable);
	mArmBoomMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mArmBoomMesh->SetGenerateOverlapEvents(false);
	mArmBoomMesh->SetVisibility(false, false);
	mArmBoomMesh->SetHiddenInGame(true, false);

	mArmForearmMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CourierArmForearm"));
	mArmForearmMesh->SetupAttachment(mArmBoomMesh);
	mArmForearmMesh->SetRelativeLocation(FVector::ZeroVector);
	mArmForearmMesh->SetMobility(EComponentMobility::Movable);
	mArmForearmMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mArmForearmMesh->SetGenerateOverlapEvents(false);
	mArmForearmMesh->SetVisibility(false, false);
	mArmForearmMesh->SetHiddenInGame(true, false);

	mArmParcelMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CourierArmParcel"));
	mArmParcelMesh->SetupAttachment(mArmForearmMesh);
	mArmParcelMesh->SetRelativeLocation(FVector(54.0f, 0.0f, -6.5f));
	mArmParcelMesh->SetMobility(EComponentMobility::Movable);
	mArmParcelMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mArmParcelMesh->SetGenerateOverlapEvents(false);
	mArmParcelMesh->SetVisibility(false, false);
	mArmParcelMesh->SetHiddenInGame(true, false);

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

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
	if (UTexture2D* MapIcon = LoadAndKeepWaystationMapIcon())
	{
		TargetCDO->mActorRepresentationTexture = MapIcon;
	}
	LoadAndKeepWaystationCompassMaterial();
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		LoadAndKeepWaystationArmBoomMesh();
		LoadAndKeepWaystationArmForearmMesh();
		LoadAndKeepWaystationArmParcelMesh();
	}
#endif
	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFBuildableAutomatonWaystation: Configured CDO mesh=%s, dockingNodeClass=%s."),
		IsValid(Mesh) ? *Mesh->GetName() : TEXT("None"),
		IsValid(TargetCDO->mDockingTargetNodeClass) ? *TargetCDO->mDockingTargetNodeClass->GetName() : TEXT("None"));
}

void AFFBuildableAutomatonWaystation::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFBuildableAutomatonWaystation, mReversedBeltFlow);
}

void AFFBuildableAutomatonWaystation::ProcessEvent(UFunction* Function, void* Parameters)
{
	if (Function && Parameters)
	{
		static const FName NAME_GetDefaultCompassMaterial(TEXT("GetDefaultCompassMaterial"));
		static const FName NAME_GetDefaultRepresentationColor(TEXT("GetDefaultRepresentationColor"));
		const FName FuncName = Function->GetFName();
		if (FuncName == NAME_GetDefaultCompassMaterial)
		{
			if (FProperty* RetProp = Function->GetReturnProperty())
			{
				*RetProp->ContainerPtrToValuePtr<UMaterialInterface*>(Parameters) = LoadAndKeepWaystationCompassMaterial();
			}
			return;
		}
		if (FuncName == NAME_GetDefaultRepresentationColor)
		{
			if (FProperty* RetProp = Function->GetReturnProperty())
			{
				// Match vanilla Build_TruckStation (BP_SatisfactoryColorFunctions::GetSatisfactoryDarkGray)
				// so the white Waystation silhouette renders crisply on the dark charcoal map/compass diamond.
				*RetProp->ContainerPtrToValuePtr<FLinearColor>(Parameters) =
					FLinearColor(0.095307f, 0.095307f, 0.095307f, 1.0f);
			}
			return;
		}
	}
	Super::ProcessEvent(Function, Parameters);
}

void AFFBuildableAutomatonWaystation::SetReversedBeltFlow(bool bReversed)
{
	if (mReversedBeltFlow != bReversed)
	{
		mReversedBeltFlow = bReversed;
	}
	ApplyBeltFlowOrientation();
}

void AFFBuildableAutomatonWaystation::OnRep_ReversedBeltFlow()
{
	ApplyBeltFlowOrientation();
}

void AFFBuildableAutomatonWaystation::ApplyBeltFlowOrientation()
{
	const FVector InputLoc = mReversedBeltFlow ? FVector(200.0f, 0.0f, 100.0f) : FVector(-200.0f, 0.0f, 100.0f);
	const FRotator InputRot = mReversedBeltFlow ? FRotator(0.0f, 0.0f, 0.0f) : FRotator(0.0f, 180.0f, 0.0f);
	const FVector OutputLoc = mReversedBeltFlow ? FVector(-200.0f, 0.0f, 100.0f) : FVector(200.0f, 0.0f, 100.0f);
	const FRotator OutputRot = mReversedBeltFlow ? FRotator(0.0f, 180.0f, 0.0f) : FRotator(0.0f, 0.0f, 0.0f);

	if (IsValid(mStorageInput))
	{
		mStorageInput->SetRelativeLocationAndRotation(InputLoc, InputRot);
	}
	if (IsValid(mStorageOutput))
	{
		mStorageOutput->SetRelativeLocationAndRotation(OutputLoc, OutputRot);
	}
}

void AFFBuildableAutomatonWaystation::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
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
	if (UTexture2D* MapIcon = LoadAndKeepWaystationMapIcon())
	{
		mActorRepresentationTexture = MapIcon;
	}
	LoadAndKeepWaystationCompassMaterial();
#if UE_SERVER
	if (IsValid(mLanternLight))
	{
		mLanternLight->SetVisibility(false);
	}
#else
	if (IsRunningDedicatedServer())
	{
		if (IsValid(mLanternLight))
		{
			mLanternLight->SetVisibility(false);
		}
	}
	else
	{
		if (IsValid(mArmBoomMesh))
		{
			if (UStaticMesh* BoomMesh = LoadAndKeepWaystationArmBoomMesh())
			{
				if (mArmBoomMesh->GetStaticMesh() != BoomMesh)
				{
					mArmBoomMesh->SetStaticMesh(BoomMesh);
				}
			}
		}
		if (IsValid(mArmForearmMesh))
		{
			if (UStaticMesh* ForearmMesh = LoadAndKeepWaystationArmForearmMesh())
			{
				if (mArmForearmMesh->GetStaticMesh() != ForearmMesh)
				{
					mArmForearmMesh->SetStaticMesh(ForearmMesh);
				}
			}
		}
		if (IsValid(mArmParcelMesh))
		{
			if (UStaticMesh* ParcelMesh = LoadAndKeepWaystationArmParcelMesh())
			{
				if (mArmParcelMesh->GetStaticMesh() != ParcelMesh)
				{
					mArmParcelMesh->SetStaticMesh(ParcelMesh);
				}
			}
		}
	}
#endif
}

void AFFBuildableAutomatonWaystation::UpdateCourierArmPose(
	float ExtendAlpha,
	float DipAlpha,
	bool bShowArm,
	bool bShowParcel)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}

	if (IsValid(mArmBoomMesh))
	{
		const float BoomX = FMath::Lerp(-72.0f, 128.0f, FMath::Clamp(ExtendAlpha, 0.0f, 1.0f));
		mArmBoomMesh->SetRelativeLocation(FVector(BoomX, 0.0f, 0.0f));
		if (mArmLastVisible != bShowArm || mArmBoomMesh->bHiddenInGame == bShowArm)
		{
			mArmBoomMesh->SetVisibility(bShowArm, false);
			mArmBoomMesh->SetHiddenInGame(!bShowArm, false);
		}
	}
	if (IsValid(mArmForearmMesh))
	{
		const float ForearmPitch = FMath::Lerp(-4.0f, -38.0f, FMath::Clamp(DipAlpha, 0.0f, 1.0f));
		mArmForearmMesh->SetRelativeRotation(FRotator(ForearmPitch, 0.0f, 0.0f));
		if (mArmLastVisible != bShowArm || mArmForearmMesh->bHiddenInGame == bShowArm)
		{
			mArmForearmMesh->SetVisibility(bShowArm, false);
			mArmForearmMesh->SetHiddenInGame(!bShowArm, false);
		}
	}
	if (IsValid(mArmParcelMesh))
	{
		const bool bVisibleParcel = bShowArm && bShowParcel;
		if (mArmLastParcelVisible != bVisibleParcel || mArmLastVisible != bShowArm || mArmParcelMesh->bHiddenInGame == bVisibleParcel)
		{
			mArmParcelMesh->SetVisibility(bVisibleParcel, false);
			mArmParcelMesh->SetHiddenInGame(!bVisibleParcel, false);
			mArmLastParcelVisible = bVisibleParcel;
		}
	}
	mArmLastVisible = bShowArm;
#else
	(void)ExtendAlpha;
	(void)DipAlpha;
	(void)bShowArm;
	(void)bShowParcel;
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
	ApplyBeltFlowOrientation();
	Super::OnConstruction(Transform);
}

void AFFBuildableAutomatonWaystation::BeginPlay()
{
	ApplyCachedVisualMeshes();
	ApplyBeltFlowOrientation();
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

	// Refresh map & compass representation on Authority (AFGDockingStationIdentifier::UpdateRepresentation
	// requires ROLE_Authority and replicates texture + compass material + color to all clients).
	if (HasAuthority())
	{
		if (IsValid(mStationIdentifier))
		{
			mStationIdentifier->UpdateRepresentation();
		}
		if (UWorld* World = GetWorld())
		{
			TWeakObjectPtr<AFFBuildableAutomatonWaystation> WeakSelf(this);
			World->GetTimerManager().SetTimerForNextTick([WeakSelf]()
			{
				if (AFFBuildableAutomatonWaystation* Self = WeakSelf.Get())
				{
					if (Self->HasAuthority() && IsValid(Self->mStationIdentifier))
					{
						Self->mStationIdentifier->UpdateRepresentation();
					}
				}
			});
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyMeshPrimitiveData(GetCustomizationData_Native());
		mWasArmLoadUnloading = false;
		mArmCycleTime = 0.0f;
		mArmExtendAlpha = 0.0f;
		mArmDipAlpha = 0.0f;
		mArmLastVisible = true;
		mArmLastParcelVisible = true;
		UpdateCourierArmPose(0.0f, 0.0f, false, false);
		SetActorTickEnabled(true);

		if (!HasAuthority())
		{
			if (UWorld* World = GetWorld())
			{
				if (AFGActorRepresentationManager* RepMgr = AFGActorRepresentationManager::Get(World))
				{
					RepMgr->mOnActorRepresentationAdded.AddUniqueDynamic(
						this, &AFFBuildableAutomatonWaystation::HandleClientRepresentationChanged);
					RepMgr->mOnActorRepresentationUpdated.AddUniqueDynamic(
						this, &AFFBuildableAutomatonWaystation::HandleClientRepresentationChanged);
				}
				PatchClientRepresentationTexture();
				TWeakObjectPtr<AFFBuildableAutomatonWaystation> WeakSelf(this);
				World->GetTimerManager().SetTimerForNextTick([WeakSelf]()
				{
					if (AFFBuildableAutomatonWaystation* Self = WeakSelf.Get())
					{
						Self->PatchClientRepresentationTexture();
					}
				});
			}
		}
	}
#endif
}

void AFFBuildableAutomatonWaystation::ApplyCustomIconToRepresentationIfMatches(UFGActorRepresentation* Representation)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Representation)
		|| Representation->GetRepresentationType() != ERepresentationType::RT_VehicleDockingStation)
	{
		return;
	}
	AActor* RealActor = Representation->GetRealActor();
	const FGuid RepId = Representation->GetRepresentationID();
	const bool bMatchesActor =
		(RealActor == this)
		|| (IsValid(mStationIdentifier) && RealActor == mStationIdentifier)
		|| (Cast<AFGDockingStationIdentifier>(RealActor) != nullptr
			&& Cast<AFGDockingStationIdentifier>(RealActor)->GetStation() == this);
	const bool bMatchesId = mClientTrackedRepId.IsValid() && RepId == mClientTrackedRepId;
	if (!bMatchesActor && !bMatchesId)
	{
		return;
	}
	if (RepId.IsValid())
	{
		mClientTrackedRepId = RepId;
	}
	UTexture2D* CustomIcon = LoadAndKeepCustomWaystationMapIconOnly();
	if (!IsValid(CustomIcon) || Representation->GetRepresentationTexture() == CustomIcon)
	{
		return;
	}
	static FObjectProperty* RepTexProp = CastField<FObjectProperty>(
		UFGActorRepresentation::StaticClass()->FindPropertyByName(TEXT("mRepresentationTexture")));
	if (RepTexProp != nullptr)
	{
		RepTexProp->SetObjectPropertyValue_InContainer(Representation, CustomIcon);
	}
#else
	(void)Representation;
#endif
}

void AFFBuildableAutomatonWaystation::PatchClientRepresentationTexture()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || HasAuthority())
	{
		return;
	}
	UWorld* World = GetWorld();
	AFGActorRepresentationManager* RepMgr = IsValid(World) ? AFGActorRepresentationManager::Get(World) : nullptr;
	if (!IsValid(RepMgr))
	{
		return;
	}
	if (IsValid(mStationIdentifier))
	{
		if (UFGActorRepresentation* Rep = RepMgr->FindActorRepresentation(mStationIdentifier))
		{
			ApplyCustomIconToRepresentationIfMatches(Rep);
			return;
		}
	}
	if (UFGActorRepresentation* Rep = RepMgr->FindActorRepresentation(this))
	{
		ApplyCustomIconToRepresentationIfMatches(Rep);
	}
#endif
}

void AFFBuildableAutomatonWaystation::HandleClientRepresentationChanged(UFGActorRepresentation* Representation)
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !HasAuthority())
	{
		ApplyCustomIconToRepresentationIfMatches(Representation);
	}
#else
	(void)Representation;
#endif
}

void AFFBuildableAutomatonWaystation::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}

	const bool bActive = mIsLoadUnloading;
	if (!bActive && mArmExtendAlpha <= 0.001f && !mArmLastVisible)
	{
		mWasArmLoadUnloading = false;
		mArmCycleTime = 0.0f;
		return;
	}

	const float CycleLen = FMath::Max(mLoadUnloadCycleLength, 0.5f);
	if (bActive)
	{
		if (!mWasArmLoadUnloading)
		{
			// Start fresh smooth local clock (or pick up mid-cycle on late-join)
			mArmCycleTime = FMath::Clamp(mLoadUnloadCycleProgress, 0.0f, 0.95f) * CycleLen;
		}
		else
		{
			mArmCycleTime += DeltaSeconds;
			const float RepTime = FMath::Clamp(mLoadUnloadCycleProgress, 0.0f, 1.0f) * CycleLen;
			if (RepTime > mArmCycleTime + 0.35f)
			{
				mArmCycleTime = RepTime;
			}
		}
		mWasArmLoadUnloading = true;

		const float t = FMath::Clamp(mArmCycleTime / CycleLen, 0.0f, 1.0f);
		float TargetExtend = 1.0f;
		if (t < 0.28f)
		{
			TargetExtend = FMath::SmoothStep(0.0f, 0.28f, t);
		}
		else if (t > 0.72f)
		{
			TargetExtend = 1.0f - FMath::SmoothStep(0.72f, 1.0f, t);
		}

		float TargetDip = 0.0f;
		if (t >= 0.26f && t < 0.46f)
		{
			TargetDip = FMath::SmoothStep(0.26f, 0.46f, t);
		}
		else if (t >= 0.46f && t <= 0.54f)
		{
			TargetDip = 1.0f;
		}
		else if (t > 0.54f && t <= 0.74f)
		{
			TargetDip = 1.0f - FMath::SmoothStep(0.54f, 0.74f, t);
		}

		mArmExtendAlpha = TargetExtend;
		mArmDipAlpha = TargetDip;

		const bool bShowArm = (mArmExtendAlpha > 0.015f);
		// Load mode: carry parcel OUT and drop off at mid-dip (t < 0.50).
		// Unload mode: reach out empty, grab parcel at mid-dip, carry BACK inside (t >= 0.50).
		const bool bShowParcel = mIsInLoadMode ? (t < 0.50f) : (t >= 0.50f);
		UpdateCourierArmPose(mArmExtendAlpha, mArmDipAlpha, bShowArm, bShowParcel);
	}
	else
	{
		mWasArmLoadUnloading = false;
		mArmDipAlpha = FMath::FInterpConstantTo(mArmDipAlpha, 0.0f, DeltaSeconds, 5.0f);
		mArmExtendAlpha = FMath::FInterpConstantTo(mArmExtendAlpha, 0.0f, DeltaSeconds, 3.5f);
		const bool bShowArm = (mArmExtendAlpha > 0.015f);
		// While retracting after unload, keep parcel tucked in claw until hidden inside hatch.
		const bool bShowParcel = bShowArm && !mIsInLoadMode;
		UpdateCourierArmPose(mArmExtendAlpha, mArmDipAlpha, bShowArm, bShowParcel);
	}
#endif
}

void AFFBuildableAutomatonWaystation::GetChildDismantleActors_Implementation(
	TArray<AActor*>& out_ChildDismantleActors) const
{
	// Skip AFGBuildableDockingStation::GetChildDismantleActors_Implementation so mDockingPathNode
	// is not added to UFGBuildGunStateDismantle's transitive BFS (which would cascade into
	// AFGVehiclePathNode::GetChildDismantleActors_Implementation and dismantle every arriving/leaving
	// AFGVehiclePathSegment attached to this inline Waystation).
	AFGBuildableFactory::GetChildDismantleActors_Implementation(out_ChildDismantleActors);
}

void AFFBuildableAutomatonWaystation::PreserveConnectedVehiclePathOnDismantle()
{
	PreserveConnectedVehiclePathForDockingStation(this);
}

void AFFBuildableAutomatonWaystation::Dismantle_Implementation()
{
	PreserveConnectedVehiclePathOnDismantle();
	Super::Dismantle_Implementation();
}

void AFFBuildableAutomatonWaystation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !HasAuthority())
	{
		if (UWorld* World = GetWorld())
		{
			if (AFGActorRepresentationManager* RepMgr = AFGActorRepresentationManager::Get(World))
			{
				RepMgr->mOnActorRepresentationAdded.RemoveDynamic(
					this, &AFFBuildableAutomatonWaystation::HandleClientRepresentationChanged);
				RepMgr->mOnActorRepresentationUpdated.RemoveDynamic(
					this, &AFFBuildableAutomatonWaystation::HandleClientRepresentationChanged);
			}
		}
	}
#endif
	GActiveAutomatonWaystations.Remove(this);
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		PreserveConnectedVehiclePathOnDismantle();
	}
	Super::EndPlay(EndPlayReason);
}

bool AFFBuildableAutomatonWaystation::CanProduce_Implementation() const
{
	// Pure mechanical 0 MW kiosk: produce ONLY while actively loading/unloading a docked Automaton.
	// Once Factory_LoadUnloadVehicleComplete() clears mIsLoadUnloading, returning false lets
	// AFGBuildableFactory::Factory_Tick() transition to Factory_StopProducing() and undock cleanly.
	return !IsProductionPaused()
		&& IsValid(mDockedActor)
		&& (mIsLoadUnloading || mAwaitingLoadStartTicks.load(std::memory_order_acquire) > 0);
}

void AFFBuildableAutomatonWaystation::ScheduleUndockIfFinishedOnWorkerThread()
{
	if (!HasAuthority() || !IsValid(mDockedActor) || mIsLoadUnloading
		|| mAwaitingLoadStartTicks.load(std::memory_order_acquire) > 0)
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
				&& Self->mAwaitingLoadStartTicks.load(std::memory_order_acquire) <= 0)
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
	if (mIsLoadUnloading || IsProductionPaused())
	{
		mAwaitingLoadStartTicks.store(0, std::memory_order_release);
	}
	Super::Factory_Tick(dt);
	if (mIsLoadUnloading || IsProductionPaused())
	{
		mAwaitingLoadStartTicks.store(0, std::memory_order_release);
	}
	else
	{
		// Decrement bounded grace counter so a single-tick catchup / skipped transfer cannot deadlock docking.
		int32 Remaining = mAwaitingLoadStartTicks.load(std::memory_order_acquire);
		while (Remaining > 0 && !mAwaitingLoadStartTicks.compare_exchange_weak(
			Remaining, Remaining - 1, std::memory_order_acq_rel))
		{
		}
	}
	ScheduleUndockIfFinishedOnWorkerThread();
}

void AFFBuildableAutomatonWaystation::Factory_StopProducing()
{
	mAwaitingLoadStartTicks.store(0, std::memory_order_release);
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
		|| ClsName.Contains(TEXT("FactoryCart"), ESearchCase::IgnoreCase)
		|| ClsName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);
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
		mAwaitingLoadStartTicks.store((mIsLoadUnloading || IsProductionPaused()) ? 0 : 3, std::memory_order_release);
		mPendingUndockOnMainThread.store(false, std::memory_order_release);
		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFBuildableAutomatonWaystation::DockActor(%s): docked=1 mIsLoadUnloading=%d mHasDockedActor=%d"),
			*GetNameSafe(actor), mIsLoadUnloading ? 1 : 0, mHasDockedActor ? 1 : 0);
	}
	return bDocked;
}

void AFFBuildableAutomatonWaystation::ForceUndockActor()
{
	mAwaitingLoadStartTicks.store(0, std::memory_order_release);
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

	// 3. Preserve connected vehicle paths on dismantle for Coach Depot (Build_TruckStation_C),
	//    Fluid Coach Depot (Build_FluidTruckStation_C), and Clockwork Automaton Waystation.
	//    Hooks only static IFGDismantleInterface::Execute_* helpers and primary-base
	//    AFGBuildableDockingStation::EndPlay (0 ThisAdjustment on Win64 MSVC & LinuxServer).
	GDockingStationGetChildDismantleHandle = SUBSCRIBE_METHOD_AFTER(
		IFGDismantleInterface::Execute_GetChildDismantleActors,
		[](const UObject* Obj, TArray<AActor*>& OutChildren)
		{
			const AFGBuildableDockingStation* Station = Cast<AFGBuildableDockingStation>(Obj);
			if (!ShouldPreserveVehiclePathForDockingStation(Station))
			{
				return;
			}
			if (AFGVehiclePathNode* DockNode = Station->GetDockingPathNode())
			{
				OutChildren.Remove(DockNode);
			}
		});

	GDockingStationDismantleHandle = SUBSCRIBE_METHOD(
		IFGDismantleInterface::Execute_Dismantle,
		[](auto& /*Scope*/, UObject* Obj)
		{
			if (AFGBuildableDockingStation* Station = Cast<AFGBuildableDockingStation>(Obj))
			{
				if (ShouldPreserveVehiclePathForDockingStation(Station))
				{
					PreserveConnectedVehiclePathForDockingStation(Station);
				}
			}
		});

	GDockingStationEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBuildableDockingStation,
		EndPlay,
		[](auto& /*Scope*/, AFGBuildableDockingStation* Self, const EEndPlayReason::Type EndPlayReason)
		{
			if (EndPlayReason == EEndPlayReason::Destroyed && ShouldPreserveVehiclePathForDockingStation(Self))
			{
				PreserveConnectedVehiclePathForDockingStation(Self);
			}
		});

	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFBuildableAutomatonWaystation: Installed Automaton path and Coach Depot / Fluid Coach Depot / Waystation dismantle path-preservation hooks."));
}

void AFFBuildableAutomatonWaystation::UninstallRuntimeHooks()
{
	GbAttemptedWaystationMapIconLoad = false;
	GbAttemptedWaystationCustomIconLoad = false;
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
	if (GDockingStationGetChildDismantleHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(IFGDismantleInterface::Execute_GetChildDismantleActors, GDockingStationGetChildDismantleHandle);
		GDockingStationGetChildDismantleHandle.Reset();
	}
	if (GDockingStationDismantleHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(IFGDismantleInterface::Execute_Dismantle, GDockingStationDismantleHandle);
		GDockingStationDismantleHandle.Reset();
	}
	if (GDockingStationEndPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableDockingStation, EndPlay, GDockingStationEndPlayHandle);
		GDockingStationEndPlayHandle.Reset();
	}
}
