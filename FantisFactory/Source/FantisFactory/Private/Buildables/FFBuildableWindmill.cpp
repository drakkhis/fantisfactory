#include "Buildables/FFBuildableWindmill.h"

#include "FantisAudioCore.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"

#include "Components/AudioComponent.h"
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
#include "FGSwatchGroup.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "Net/UnrealNetwork.h"
#include "UObject/UObjectGlobals.h"

namespace
{
TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedWindmillMeshesByPath;

UStaticMesh* LoadAndKeepWindmillMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UStaticMesh>* Found = GCachedWindmillMeshesByPath.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableWindmill: Failed to load mesh '%s'."), AssetPath);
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
	GCachedWindmillMeshesByPath.Add(Key, Loaded);
	return Loaded;
}
} // namespace

AFFBuildableWindmill::AFFBuildableWindmill()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_TimberWindmill_Name", "Timber Windmill");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_TimberWindmill_Desc",
		"Fuel-free medieval timber windmill harnessing hillside winds. Generates 14-28 MW scaled by altitude, hilltop spacing (28 m clear radius), and gentle gusts. Press [E] to inspect wind output or engage the brake. Press [R] while placing to toggle wind interference spheres.");

	mWindmillBaseMW = FantisFactoryCore::kTier1WindmillBaseMW;
	mWindmillSpacingRadiusCm = FantisFactoryCore::kWindmillSpacingRadiusCm;
	mWindmillDisplayLabel = TEXT("Timber Windmill");
	mTowerMeshAssetPath = TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Tower.SM_FF_TimberWindmill_Tower");
	mSailsMeshAssetPath = TEXT("/FantisFactory/Tier01/Meshes/SM_FF_TimberWindmill_Sails.SM_FF_TimberWindmill_Sails");
	mSpinSpeedScale = 2.8f;

	mPowerProduction = FantisFactoryCore::kTier1WindmillNominalMW;
	mHologramClass = AFGFactoryHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = TSoftClassPtr<UFGInteractWidget>(
		FSoftObjectPath(TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_GeoThermal_Generator.Widget_GeoThermal_Generator_C")));
	mInteractionRegisterPlayerWithCircuit = true;

	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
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
	mPowerConnection->mAllowDaisyChaining = true;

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
	Clearance.ClearanceBox = FBox(FVector(-245.0f, -245.0f, 0.0f), FVector(245.0f, 295.0f, 1400.0f));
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

void AFFBuildableWindmill::ConfigureCDOVisualsFor(AFFBuildableWindmill* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}

	UStaticMesh* TowerMesh = LoadAndKeepWindmillMesh(TargetCDO->mTowerMeshAssetPath);
	if (IsValid(TowerMesh) && IsValid(TargetCDO->mTowerMesh))
	{
		TargetCDO->mTowerMesh->SetStaticMesh(TowerMesh);
	}

	UStaticMesh* SailsMesh = nullptr;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		SailsMesh = LoadAndKeepWindmillMesh(TargetCDO->mSailsMeshAssetPath);
		if (IsValid(SailsMesh) && IsValid(TargetCDO->mSailHubMesh))
		{
			TargetCDO->mSailHubMesh->SetStaticMesh(SailsMesh);
		}
	}
#endif
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO visuals (Tower=%s, Sails=%s)."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(TowerMesh) ? *TowerMesh->GetName() : TEXT("None"),
		IsValid(SailsMesh) ? *SailsMesh->GetName() : TEXT("None"));
}

void AFFBuildableWindmill::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableWindmill>());
}

void AFFBuildableWindmill::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* TowerMesh = LoadAndKeepWindmillMesh(mTowerMeshAssetPath);
	if (IsValid(mTowerMesh) && IsValid(TowerMesh))
	{
		if (mTowerMesh->GetStaticMesh() != TowerMesh)
		{
			mTowerMesh->SetStaticMesh(TowerMesh);
			if (!IsRunningDedicatedServer())
			{
				mTowerMesh->EmptyOverrideMaterials();
			}
		}
		if (!IsRunningDedicatedServer())
		{
			mTowerMesh->SetVisibility(true, false);
			mTowerMesh->SetHiddenInGame(false, false);
		}
		if (IsValid(mCollisionBox))
		{
			mCollisionBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		UStaticMesh* SailsMesh = LoadAndKeepWindmillMesh(mSailsMeshAssetPath);
		if (IsValid(mSailHubMesh) && IsValid(SailsMesh))
		{
			if (mSailHubMesh->GetStaticMesh() != SailsMesh)
			{
				mSailHubMesh->SetStaticMesh(SailsMesh);
				mSailHubMesh->EmptyOverrideMaterials();
			}
			mSailHubMesh->SetVisibility(true, false);
			mSailHubMesh->SetHiddenInGame(false, false);
		}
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
		mPowerConnection->mAllowDaisyChaining = true;
		mPowerConnection->SetPowerInfo(GetPowerInfo());
	}

	// Bypass AFGBuildableGeneratorGeoThermal::BeginPlay (geyser node binding) and run AFGBuildableGenerator::BeginPlay.
	AFGBuildableGenerator::BeginPlay();

	if (IsValid(mPowerConnection) && mPowerConnection->GetPowerInfo() != GetPowerInfo())
	{
		mPowerConnection->SetPowerInfo(GetPowerInfo());
	}

	ApplyCachedVisualMeshes();
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyMeshPrimitiveData(GetCustomizationData_Native());
	}
#endif

	const FVector Loc = GetActorLocation();
	mWindPhaseRad = static_cast<float>(FMath::Fmod(FMath::Abs(Loc.X * 0.0017f + Loc.Y * 0.0029f), UE_TWO_PI));
	mSailAngleDeg = FMath::RadiansToDegrees(mWindPhaseRad);

	RecalculateSiteEfficiencyAndNotifyNeighbors();

	if (IsRunningDedicatedServer())
	{
		PrimaryActorTick.TickInterval = 0.5f;
	}
#if !UE_SERVER
	else
	{
		bPrevWindmillPausedForAudio = IsProductionPaused();
	}
#endif
}

void AFFBuildableWindmill::Destroyed()
{
	AFGBuildableGenerator::Destroyed();
}

void AFFBuildableWindmill::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if !UE_SERVER
	if (IsValid(mWindmillAudioComp))
	{
		FFantisAudioPatcher::StopTrackedLoop(mWindmillAudioComp.Get(), 0.1f);
		mWindmillAudioComp = nullptr;
	}
#endif
	if (EndPlayReason == EEndPlayReason::Destroyed && IsValid(GetWorld()) && !GetWorld()->bIsTearingDown)
	{
		NotifyNearbyWindmillsOfRemoval();
	}
	AFGBuildableGenerator::EndPlay(EndPlayReason);
}

void AFFBuildableWindmill::PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion)
{
	AFGBuildableGenerator::PostLoadGame_Implementation(saveVersion, gameVersion);
}

void AFFBuildableWindmill::Factory_Tick(float dt)
{
	AFGBuildableGenerator::Factory_Tick(dt);
}

void AFFBuildableWindmill::OnRep_IsProducing()
{
	AFGBuildableGenerator::OnRep_IsProducing();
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
			const float RadiusCm = FMath::Max(mWindmillSpacingRadiusCm, Other->mWindmillSpacingRadiusCm);
			if (Dist2D < RadiusCm)
			{
				OverlapWeight += (RadiusCm - Dist2D) / RadiusCm;
			}
		}
	}

	const float SpaceMult = FantisFactoryCore::ComputeWindmillSpacingMultiplier(OverlapWeight);
	mAtomicAltitudeMult.store(AltMult, std::memory_order_relaxed);
	mAtomicSpacingMult.store(SpaceMult, std::memory_order_relaxed);

	if (HasAuthority())
	{
		const float MinOutputMW = FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, 0.88f);
		const float MaxOutputMW = FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, 1.12f);
		const float NominalOutputMW = FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, 1.0f);
		mMinPowerProduction = MinOutputMW;
		mMaxPowerProduction = MaxOutputMW;
		mPowerProduction = NominalOutputMW;

		const float BreezeMult = mAtomicBreezeMult.load(std::memory_order_relaxed);
		const float OutputMW = IsProductionPaused()
			? 0.0f
			: FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, BreezeMult);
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
	const FVector MyLoc = GetActorLocation();
	for (TActorIterator<AFFBuildableWindmill> It(World); It; ++It)
	{
		AFFBuildableWindmill* Other = *It;
		if (!IsValid(Other) || Other == this || Other->IsActorBeingDestroyed())
		{
			continue;
		}
		if (FVector::Dist2D(MyLoc, Other->GetActorLocation()) < FMath::Max(mWindmillSpacingRadiusCm, Other->mWindmillSpacingRadiusCm))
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
		if (FVector::Dist2D(MyLoc, Other->GetActorLocation()) < FMath::Max(mWindmillSpacingRadiusCm, Other->mWindmillSpacingRadiusCm))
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
		: FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, BreezeMult);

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
		: FantisFactoryCore::ComputeWindmillOutputMW(mWindmillBaseMW, AltMult, SpaceMult, BreezeMult);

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
		const float LatestMW = mAtomicCurrentOutputMW.load(std::memory_order_relaxed);
		mPowerProduction = LatestMW;
		mReplicationSyncTimer += DeltaSeconds;
		const bool bStandbyEdge = ((LatestMW == 0.0f) != (mReplicatedOutputMW == 0.0f));
		if (bStandbyEdge || mReplicationSyncTimer >= 0.45f)
		{
			mReplicationSyncTimer = 0.0f;
			mReplicatedOutputMW = LatestMW;
			mReplicatedAltitudeMult = mAtomicAltitudeMult.load(std::memory_order_relaxed);
			mReplicatedSpacingMult = mAtomicSpacingMult.load(std::memory_order_relaxed);
			mReplicatedBreezeMult = mAtomicBreezeMult.load(std::memory_order_relaxed);
		}
	}
	else
	{
		mPowerProduction = mReplicatedOutputMW;
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !IsRunningCommandlet() && IsValid(mSailHubMesh))
	{
		const bool bNowPaused = IsProductionPaused();
		if (bNowPaused != bPrevWindmillPausedForAudio)
		{
			bPrevWindmillPausedForAudio = bNowPaused;
			FFantisAudioPatcher::PlayOneShotAtLocation(
				GetWorld(),
				TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Windmill_Brake.SW_FF_Windmill_Brake"),
				GetActorLocation(),
				EFantisAudioBus::GeneratorBiomass,
				EFantisAttenuationPreset::MachineSmall,
				0.95f,
				1.0f);
		}

		const float DisplayMW = HasAuthority()
			? mAtomicCurrentOutputMW.load(std::memory_order_relaxed)
			: mReplicatedOutputMW;
		const float TargetSpeed = bNowPaused
			? 0.0f
			: FMath::Clamp(DisplayMW * mSpinSpeedScale, 20.0f, 85.0f);
		mCurrentSpinDegPerSec = FMath::FInterpTo(mCurrentSpinDegPerSec, TargetSpeed, DeltaSeconds, 2.2f);
		if (mCurrentSpinDegPerSec > 0.05f)
		{
			mSailAngleDeg = static_cast<float>(FMath::Fmod(mSailAngleDeg + mCurrentSpinDegPerSec * DeltaSeconds, 360.0));
			mSailHubMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, mSailAngleDeg));
		}

		float VolScale = 0.0f;
		float PitchScale = 1.0f;
		FantisAudioCore::ComputeWindmillAudioParams(mCurrentSpinDegPerSec, 85.0f, VolScale, PitchScale);
		if (GetIsSignificant() && VolScale > 0.01f)
		{
			if (!IsValid(mWindmillAudioComp))
			{
				mWindmillAudioComp = FFantisAudioPatcher::CreateTrackedLoop(
					this,
					mTowerMesh.Get(),
					GetWindmillLoopAudioAssetPath(),
					EFantisAudioBus::GeneratorBiomass,
					EFantisAttenuationPreset::MachineMedium,
					0.72f,
					false);
			}
			if (IsValid(mWindmillAudioComp))
			{
				FFantisAudioPatcher::UpdateTrackedLoop(mWindmillAudioComp.Get(), VolScale, PitchScale);
			}
		}
		else if (IsValid(mWindmillAudioComp))
		{
			FFantisAudioPatcher::StopTrackedLoop(mWindmillAudioComp.Get(), 0.35f);
			mWindmillAudioComp = nullptr;
		}
	}
#endif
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
			TEXT("Press [%s] to Inspect %s (Standby | 0.0 MW | %s)"),
			*KeyText.ToString(),
			mWindmillDisplayLabel,
			GridStr)
		: FString::Printf(
			TEXT("Press [%s] to Inspect %s (%.1f MW | Alt +%d%% | %s | Breeze %s | %s)"),
			*KeyText.ToString(),
			mWindmillDisplayLabel,
			OutputMW,
			AltPct,
			*AirspaceStr,
			*BreezeStr,
			GridStr);

	return FText::FromString(DescStr);
}

AFFBuildableMasonryWindmill::AFFBuildableMasonryWindmill()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_MasonryWindmill_Name", "Masonry Windmill");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_MasonryWindmill_Desc",
		"Tall dressed-stone smock windmill with brass fantail vane. Fuel-free generation of 44-88 MW scaled by altitude, hilltop spacing (36 m clear radius), and gentle gusts. Press [E] to inspect wind output or engage the brake. Press [R] while placing to toggle wind interference spheres.");

	mWindmillBaseMW = FantisFactoryCore::kTier3MasonryWindmillBaseMW;
	mWindmillSpacingRadiusCm = FantisFactoryCore::kTier3MasonryWindmillSpacingRadiusCm;
	mWindmillDisplayLabel = TEXT("Masonry Windmill");
	mTowerMeshAssetPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_MasonryWindmill_Tower.SM_FF_MasonryWindmill_Tower");
	mSailsMeshAssetPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_MasonryWindmill_Sails.SM_FF_MasonryWindmill_Sails");
	mSpinSpeedScale = 1.15f;

	mPowerProduction = FantisFactoryCore::kTier3MasonryWindmillNominalMW;

	if (IsValid(mSailHubMesh))
	{
		mSailHubMesh->SetRelativeLocation(FVector(225.0f, 0.0f, 1360.0f));
	}
	if (IsValid(mPowerConnection))
	{
		mPowerConnection->SetRelativeLocation(FVector(0.0f, 310.0f, 440.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 750.0f));
		mCollisionBox->InitBoxExtent(FVector(285.0f, 285.0f, 750.0f));
	}
	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-340.0f, -340.0f, 0.0f), FVector(340.0f, 370.0f, 1700.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

const TCHAR* AFFBuildableWindmill::GetWindmillLoopAudioAssetPath() const
{
	return TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Windmill_Timber_Loop.SW_FF_Windmill_Timber_Loop");
}

void AFFBuildableMasonryWindmill::ConfigureMasonryCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableMasonryWindmill>());
}

const TCHAR* AFFBuildableMasonryWindmill::GetWindmillLoopAudioAssetPath() const
{
	return TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Windmill_Masonry_Loop.SW_FF_Windmill_Masonry_Loop");
}

AFFBuildableAetherWindSpire::AFFBuildableAetherWindSpire()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_AetherWindSpire_Name", "Aether Wind Spire");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_AetherWindSpire_Desc",
		"Monumental mithril-trussed arcane spire with glowing aether-vein sails. Fuel-free generation of 140-252 MW scaled by elevation, clear tower spacing (45 m radius), and mountain gusts. Press [E] to inspect wind output or engage the brake. Press [R] while placing to toggle wind interference spheres.");

	mWindmillBaseMW = FantisFactoryCore::kTier6AetherWindSpireBaseMW;
	mWindmillSpacingRadiusCm = FantisFactoryCore::kTier6AetherWindSpireSpacingRadiusCm;
	mWindmillDisplayLabel = TEXT("Aether Wind Spire");
	mTowerMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_AetherWindSpire_Tower.SM_FF_AetherWindSpire_Tower");
	mSailsMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_AetherWindSpire_Sails.SM_FF_AetherWindSpire_Sails");
	mSpinSpeedScale = 1.30f;

	mPowerProduction = FantisFactoryCore::kTier6AetherWindSpireBaseMW;

	if (IsValid(mSailHubMesh))
	{
		mSailHubMesh->SetRelativeLocation(FVector(280.0f, 0.0f, 1780.0f));
	}
	if (IsValid(mPowerConnection))
	{
		mPowerConnection->SetRelativeLocation(FVector(0.0f, 370.0f, 520.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 1050.0f));
		mCollisionBox->InitBoxExtent(FVector(360.0f, 360.0f, 1050.0f));
	}
	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-400.0f, -400.0f, 0.0f), FVector(400.0f, 440.0f, 2250.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableAetherWindSpire::ConfigureAetherSpireCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableAetherWindSpire>());
}

const TCHAR* AFFBuildableAetherWindSpire::GetWindmillLoopAudioAssetPath() const
{
	return TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Windmill_Masonry_Loop.SW_FF_Windmill_Masonry_Loop");
}
