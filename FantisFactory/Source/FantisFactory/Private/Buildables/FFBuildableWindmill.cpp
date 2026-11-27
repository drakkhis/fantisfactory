#include "Buildables/FFBuildableWindmill.h"

#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FGCharacterPlayer.h"
#include "FGFactoryLegsComponent.h"
#include "FGPlayerController.h"
#include "FGPowerConnectionComponent.h"
#include "FGPowerInfoComponent.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "Net/UnrealNetwork.h"
#include "UObject/UObjectGlobals.h"

namespace
{
#if !UE_SERVER
TWeakObjectPtr<UStaticMesh> GCachedWindmillTowerMesh;
TWeakObjectPtr<UStaticMesh> GCachedWindmillSailsMesh;

UStaticMesh* LoadAndKeepWindmillMesh(const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache)
{
	if (OutCache.IsValid())
	{
		return OutCache.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableWindmill: Failed to load mesh '%s'."), AssetPath);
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
#endif
} // namespace

AFFBuildableWindmill::AFFBuildableWindmill()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_TimberWindmill_Name", "Timber Windmill");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_TimberWindmill_Desc",
		"Fuel-free medieval timber windmill harnessing hillside winds. Generates 14-28 MW scaled by altitude, hilltop spacing (28 m clear radius), and gentle gusts. Press [E] to engage or release the wooden brake.");

	mPowerProduction = FantisFactoryCore::kTier1WindmillNominalMW;
	mHologramClass = AFGFactoryHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = nullptr;
	mInteractionRegisterPlayerWithCircuit = true;

	mAllowColoring = false;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = false;
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	mCanChangePotential = false;
	mHasInventoryPotential = false;
	mCanEverMonitorProductivity = false;

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	mIsTickRateManaged = false;

	mTowerMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TowerMesh"));
	mTowerMesh->SetupAttachment(RootComponent);
	mTowerMesh->SetMobility(EComponentMobility::Stationary);
	mTowerMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mSailHubMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SailHubMesh"));
	mSailHubMesh->SetupAttachment(mTowerMesh);
	mSailHubMesh->SetRelativeLocation(FVector(178.0f, 0.0f, 945.0f));
	mSailHubMesh->SetMobility(EComponentMobility::Movable);
	mSailHubMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mSailHubMesh->SetGenerateOverlapEvents(false);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("WindmillCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 520.0f));
	mCollisionBox->InitBoxExtent(FVector(235.0f, 235.0f, 520.0f));
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	// Grounded Power Mast terminal location: Blender (0, -2.45, 3.35) m -> UE (0, +245, +335) cm
	mPowerConnection = CreateDefaultSubobject<UFGPowerConnectionComponent>(TEXT("PowerConnection"));
	mPowerConnection->SetupAttachment(RootComponent);
	mPowerConnection->SetRelativeLocation(FVector(0.0f, 245.0f, 335.0f));

	mFactoryLegs = CreateDefaultSubobject<UFGFactoryLegsComponent>(TEXT("FactoryLegs"));
	mFactoryLegs->SetupAttachment(mTowerMesh);
	mFactoryLegs->SetMobility(EComponentMobility::Stationary);
	mFactoryLegs->mLegSocketNames = {
		FName(TEXT("foot_01")),
		FName(TEXT("foot_02")),
		FName(TEXT("foot_03")),
		FName(TEXT("foot_04")),
	};

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-240.0f, -240.0f, 0.0f), FVector(240.0f, 270.0f, 1400.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableWindmill::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AFFBuildableWindmill, mReplicatedOutputMW);
	DOREPLIFETIME(AFFBuildableWindmill, mReplicatedAltitudeMult);
	DOREPLIFETIME(AFFBuildableWindmill, mReplicatedSpacingMult);
	DOREPLIFETIME(AFFBuildableWindmill, mReplicatedBreezeMult);
}

void AFFBuildableWindmill::ConfigureCDOVisuals()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	UStaticMesh* TowerMesh = LoadAndKeepWindmillMesh(
		TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Tower.SM_FF_TimberWindmill_Tower"),
		GCachedWindmillTowerMesh);
	UStaticMesh* SailsMesh = LoadAndKeepWindmillMesh(
		TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Sails.SM_FF_TimberWindmill_Sails"),
		GCachedWindmillSailsMesh);

	if (AFFBuildableWindmill* WindmillCDO = GetMutableDefault<AFFBuildableWindmill>())
	{
		if (IsValid(TowerMesh) && IsValid(WindmillCDO->mTowerMesh))
		{
			WindmillCDO->mTowerMesh->SetStaticMesh(TowerMesh);
		}
		if (IsValid(SailsMesh) && IsValid(WindmillCDO->mSailHubMesh))
		{
			WindmillCDO->mSailHubMesh->SetStaticMesh(SailsMesh);
		}
	}
	UE_LOG(LogFantisFactory, Log, TEXT("AFFBuildableWindmill: Configured CDO visuals (Tower=%s, Sails=%s)."),
		IsValid(TowerMesh) ? *TowerMesh->GetName() : TEXT("None"),
		IsValid(SailsMesh) ? *SailsMesh->GetName() : TEXT("None"));
#endif
}

void AFFBuildableWindmill::ApplyCachedVisualMeshes()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedWindmillTowerMesh.IsValid() || !GCachedWindmillSailsMesh.IsValid())
	{
		ConfigureCDOVisuals();
	}
	if (IsValid(mTowerMesh) && GCachedWindmillTowerMesh.IsValid())
	{
		if (mTowerMesh->GetStaticMesh() != GCachedWindmillTowerMesh.Get())
		{
			mTowerMesh->SetStaticMesh(GCachedWindmillTowerMesh.Get());
			mTowerMesh->EmptyOverrideMaterials();
		}
		mTowerMesh->SetVisibility(true, false);
		mTowerMesh->SetHiddenInGame(false, false);
	}
	if (IsValid(mSailHubMesh) && GCachedWindmillSailsMesh.IsValid())
	{
		if (mSailHubMesh->GetStaticMesh() != GCachedWindmillSailsMesh.Get())
		{
			mSailHubMesh->SetStaticMesh(GCachedWindmillSailsMesh.Get());
			mSailHubMesh->EmptyOverrideMaterials();
		}
		mSailHubMesh->SetVisibility(true, false);
		mSailHubMesh->SetHiddenInGame(false, false);
	}
#endif
}

void AFFBuildableWindmill::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableWindmill::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableWindmill::BeginPlay()
{
	ApplyCachedVisualMeshes();

	if (IsValid(mPowerConnection))
	{
		mPowerConnection->SetPowerInfo(GetPowerInfo());
	}

	Super::BeginPlay();

	if (IsValid(mPowerConnection) && mPowerConnection->GetPowerInfo() != GetPowerInfo())
	{
		mPowerConnection->SetPowerInfo(GetPowerInfo());
	}

	ApplyCachedVisualMeshes();

	const FVector Loc = GetActorLocation();
	mWindPhaseRad = static_cast<float>(FMath::Fmod(FMath::Abs(Loc.X * 0.0017f + Loc.Y * 0.0029f), UE_TWO_PI));
	mSailAngleDeg = FMath::RadiansToDegrees(mWindPhaseRad);

	RecalculateSiteEfficiencyAndNotifyNeighbors();

	if (IsRunningDedicatedServer())
	{
		PrimaryActorTick.TickInterval = 0.5f;
	}
}

void AFFBuildableWindmill::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	NotifyNearbyWindmillsOfRemoval();
	Super::EndPlay(EndPlayReason);
}

void AFFBuildableWindmill::RecomputeLocalSiteEfficiency()
{
	UWorld* World = GetWorld();
	const FVector MyLoc = GetActorLocation();
	const float AltMult = FantisFactoryCore::ComputeWindmillAltitudeMultiplier(MyLoc.Z);

	float OverlapWeight = 0.0f;
	if (IsValid(World) && World->IsGameWorld())
	{
		for (TActorIterator<AFFBuildableWindmill> It(World); It; ++It)
		{
			AFFBuildableWindmill* Other = *It;
			if (!IsValid(Other) || Other == this || Other->IsActorBeingDestroyed())
			{
				continue;
			}
			const float Dist2D = FVector::Dist2D(MyLoc, Other->GetActorLocation());
			if (Dist2D < FantisFactoryCore::kWindmillSpacingRadiusCm)
			{
				OverlapWeight += (FantisFactoryCore::kWindmillSpacingRadiusCm - Dist2D) / FantisFactoryCore::kWindmillSpacingRadiusCm;
			}
		}
	}

	const float SpaceMult = FantisFactoryCore::ComputeWindmillSpacingMultiplier(OverlapWeight);
	mAtomicAltitudeMult.store(AltMult, std::memory_order_relaxed);
	mAtomicSpacingMult.store(SpaceMult, std::memory_order_relaxed);

	if (HasAuthority())
	{
		const float BreezeMult = mAtomicBreezeMult.load(std::memory_order_relaxed);
		const float OutputMW = IsProductionPaused()
			? 0.0f
			: FantisFactoryCore::ComputeWindmillOutputMW(FantisFactoryCore::kTier1WindmillBaseMW, AltMult, SpaceMult, BreezeMult);
		mAtomicCurrentOutputMW.store(OutputMW, std::memory_order_relaxed);
		mReplicatedAltitudeMult = AltMult;
		mReplicatedSpacingMult = SpaceMult;
		mReplicatedBreezeMult = BreezeMult;
		mReplicatedOutputMW = OutputMW;
	}
}

void AFFBuildableWindmill::RecalculateSiteEfficiencyAndNotifyNeighbors()
{
	RecomputeLocalSiteEfficiency();
	UWorld* World = GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	for (TActorIterator<AFFBuildableWindmill> It(World); It; ++It)
	{
		AFFBuildableWindmill* Other = *It;
		if (IsValid(Other) && Other != this && !Other->IsActorBeingDestroyed())
		{
			Other->RecomputeLocalSiteEfficiency();
		}
	}
}

void AFFBuildableWindmill::NotifyNearbyWindmillsOfRemoval()
{
	UWorld* World = GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	const FVector MyLoc = GetActorLocation();
	for (TActorIterator<AFFBuildableWindmill> It(World); It; ++It)
	{
		AFFBuildableWindmill* Other = *It;
		if (!IsValid(Other) || Other == this || Other->IsActorBeingDestroyed())
		{
			continue;
		}
		if (FVector::Dist2D(MyLoc, Other->GetActorLocation()) < FantisFactoryCore::kWindmillSpacingRadiusCm)
		{
			Other->RecomputeLocalSiteEfficiency();
		}
	}
}

bool AFFBuildableWindmill::CanStartPowerProduction_Implementation() const
{
	return !IsProductionPaused();
}

void AFFBuildableWindmill::Factory_StartPowerProduction_Implementation()
{
	const float AltMult = mAtomicAltitudeMult.load(std::memory_order_relaxed);
	const float SpaceMult = mAtomicSpacingMult.load(std::memory_order_relaxed);
	const float WrappedTime = static_cast<float>(FMath::Fmod(mWindTimeSeconds, 1430.0));
	const float BreezeMult = FantisFactoryCore::ComputeWindmillBreezeMultiplier(WrappedTime, mWindPhaseRad);
	const float OutputMW = IsProductionPaused()
		? 0.0f
		: FantisFactoryCore::ComputeWindmillOutputMW(FantisFactoryCore::kTier1WindmillBaseMW, AltMult, SpaceMult, BreezeMult);

	mAtomicBreezeMult.store(BreezeMult, std::memory_order_relaxed);
	mAtomicCurrentOutputMW.store(OutputMW, std::memory_order_relaxed);

	if (HasAuthority())
	{
		if (UFGPowerInfoComponent* PowerInfo = GetPowerInfo())
		{
			PowerInfo->SetDynamicProductionCapacity(0.0f);
			PowerInfo->SetBaseProduction(OutputMW);
		}
	}
}

void AFFBuildableWindmill::Factory_TickPowerProduction_Implementation(float dt)
{
	mWindTimeSeconds += static_cast<double>(FMath::Max(dt, 0.0f));
	const float WrappedTime = static_cast<float>(FMath::Fmod(mWindTimeSeconds, 1430.0));

	const float AltMult = mAtomicAltitudeMult.load(std::memory_order_relaxed);
	const float SpaceMult = mAtomicSpacingMult.load(std::memory_order_relaxed);
	const float BreezeMult = FantisFactoryCore::ComputeWindmillBreezeMultiplier(WrappedTime, mWindPhaseRad);
	const float OutputMW = IsProductionPaused()
		? 0.0f
		: FantisFactoryCore::ComputeWindmillOutputMW(FantisFactoryCore::kTier1WindmillBaseMW, AltMult, SpaceMult, BreezeMult);

	mAtomicBreezeMult.store(BreezeMult, std::memory_order_relaxed);
	mAtomicCurrentOutputMW.store(OutputMW, std::memory_order_relaxed);

	if (HasAuthority())
	{
		if (UFGPowerInfoComponent* PowerInfo = GetPowerInfo())
		{
			PowerInfo->SetDynamicProductionCapacity(0.0f);
			PowerInfo->SetBaseProduction(OutputMW);
		}
	}
}

void AFFBuildableWindmill::Factory_StopPowerProduction_Implementation()
{
	mAtomicCurrentOutputMW.store(0.0f, std::memory_order_relaxed);
	if (HasAuthority())
	{
		if (UFGPowerInfoComponent* PowerInfo = GetPowerInfo())
		{
			PowerInfo->SetDynamicProductionCapacity(0.0f);
			PowerInfo->SetBaseProduction(0.0f);
		}
	}
}

void AFFBuildableWindmill::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (HasAuthority())
	{
		mReplicationSyncTimer += DeltaSeconds;
		if (mReplicationSyncTimer >= 0.5f)
		{
			mReplicationSyncTimer = 0.0f;
			mReplicatedOutputMW = mAtomicCurrentOutputMW.load(std::memory_order_relaxed);
			mReplicatedAltitudeMult = mAtomicAltitudeMult.load(std::memory_order_relaxed);
			mReplicatedSpacingMult = mAtomicSpacingMult.load(std::memory_order_relaxed);
			mReplicatedBreezeMult = mAtomicBreezeMult.load(std::memory_order_relaxed);
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && IsValid(mSailHubMesh))
	{
		const float DisplayMW = HasAuthority()
			? mAtomicCurrentOutputMW.load(std::memory_order_relaxed)
			: mReplicatedOutputMW;
		const float TargetSpeed = IsProductionPaused()
			? 0.0f
			: FMath::Clamp(DisplayMW * 2.8f, 22.0f, 85.0f);
		mCurrentSpinDegPerSec = FMath::FInterpTo(mCurrentSpinDegPerSec, TargetSpeed, DeltaSeconds, 2.2f);
		if (mCurrentSpinDegPerSec > 0.05f)
		{
			mSailAngleDeg = static_cast<float>(FMath::Fmod(mSailAngleDeg + mCurrentSpinDegPerSec * DeltaSeconds, 360.0));
			mSailHubMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, mSailAngleDeg));
		}
	}
#endif
}

void AFFBuildableWindmill::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	if (HasAuthority())
	{
		const bool bNowPaused = !IsProductionPaused();
		SetIsProductionPaused(bNowPaused);
		if (bNowPaused)
		{
			mAtomicCurrentOutputMW.store(0.0f, std::memory_order_relaxed);
			mReplicatedOutputMW = 0.0f;
			if (UFGPowerInfoComponent* PowerInfo = GetPowerInfo())
			{
				PowerInfo->SetDynamicProductionCapacity(0.0f);
				PowerInfo->SetBaseProduction(0.0f);
			}
		}
	}
	Super::OnUse_Implementation(byCharacter, state);
}

FText AFFBuildableWindmill::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));

	const float OutputMW = HasAuthority() ? mAtomicCurrentOutputMW.load(std::memory_order_relaxed) : mReplicatedOutputMW;
	const float AltMult = HasAuthority() ? mAtomicAltitudeMult.load(std::memory_order_relaxed) : mReplicatedAltitudeMult;
	const float SpaceMult = HasAuthority() ? mAtomicSpacingMult.load(std::memory_order_relaxed) : mReplicatedSpacingMult;
	const float BreezeMult = HasAuthority() ? mAtomicBreezeMult.load(std::memory_order_relaxed) : mReplicatedBreezeMult;

	const int32 AltPct = FMath::RoundToInt((AltMult - 1.0f) * 100.0f);
	const int32 CrowdPenaltyPct = FMath::RoundToInt((1.0f - SpaceMult) * 100.0f);
	const int32 BreezePct = FMath::RoundToInt((BreezeMult - 1.0f) * 100.0f);
	const bool bGridConnected = (IsValid(mPowerConnection) && mPowerConnection->IsConnected())
		|| (GetPowerInfo() && GetPowerInfo()->IsConnected());

	const FString AirspaceStr = (CrowdPenaltyPct <= 1)
		? TEXT("Clear")
		: FString::Printf(TEXT("Crowded -%d%%"), CrowdPenaltyPct);
	const FString BreezeStr = (BreezePct >= 0)
		? FString::Printf(TEXT("+%d%%"), BreezePct)
		: FString::Printf(TEXT("%d%%"), BreezePct);
	const TCHAR* GridStr = bGridConnected ? TEXT("Grid OK") : TEXT("No Wire");

	const FString DescStr = IsProductionPaused()
		? FString::Printf(
			TEXT("Press [%s] to Release Brake — Timber Windmill (Braked | 0.0 MW | %s)"),
			*KeyText.ToString(),
			GridStr)
		: FString::Printf(
			TEXT("Press [%s] to Brake Timber Windmill (%.1f MW | Alt +%d%% | %s | Breeze %s | %s)"),
			*KeyText.ToString(),
			OutputMW,
			AltPct,
			*AirspaceStr,
			*BreezeStr,
			GridStr);

	return FText::FromString(DescStr);
}
