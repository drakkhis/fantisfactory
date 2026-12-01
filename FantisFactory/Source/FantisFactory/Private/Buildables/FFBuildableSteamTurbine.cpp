#include "Buildables/FFBuildableSteamTurbine.h"

#include "FantisAudioCore.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "FantisProgressionContent.h"

#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "FGFactoryLegsComponent.h"
#include "FGPipeConnectionFactory.h"
#include "FGPowerConnectionComponent.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "UObject/UObjectGlobals.h"

namespace
{
#if !UE_SERVER
TWeakObjectPtr<UStaticMesh> GCachedTurbineBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedTurbineFlywheelMesh;

UStaticMesh* LoadAndKeepTurbineMesh(const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache)
{
	if (OutCache.IsValid())
	{
		return OutCache.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableSteamTurbine: Failed to load mesh '%s'."), AssetPath);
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

AFFBuildableSteamTurbine::AFFBuildableSteamTurbine()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_SteamTurbine_Name", "Brass Steam Turbine");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_SteamTurbine_Desc",
		"Heavy compound brass and wrought-iron steam turbine dynamo. Consumes 90 m3/min of High-Pressure Steam from a Firetube Steam Boiler to produce 150 MW continuously with zero byproducts.");

	mPowerProduction = FantisFactoryCore::kTier3SteamTurbineOutputMW;
	mUsesFluidsAsFuel = true;
	mFuelLoadAmount = 1000;
	mRequiresSupplementalResource = false;
	mIsFullBlast = true;

	mFluidStackSizeDefault = EStackSize::SS_FLUID;
	mFluidStackSizeMultiplier = 1;
	mDefaultFuelClasses.Reset();
	mDefaultFuelClasses.Add(TSoftClassPtr<UFGItemDescriptor>(UDesc_FF_Steam::StaticClass()));

	mCanChangePotential = true;
	mHasInventoryPotential = true;
	mCanEverMonitorProductivity = true;

	mHologramClass = AFGFactoryHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = TSoftClassPtr<UFGInteractWidget>(
		FSoftObjectPath(TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Generator.Widget_Generator_C")));

	mAllowColoring = false;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = false;
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	mIsTickRateManaged = false;

	mBodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	mBodyMesh->SetupAttachment(RootComponent);
	mBodyMesh->SetMobility(EComponentMobility::Stationary);
	mBodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	// Flywheel mount: Blender (-2.35, +0.20, 2.85) m -> UE (-235, -20, 285) cm, spins around X (Roll)
	mFlywheelMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FlywheelMesh"));
	mFlywheelMesh->SetupAttachment(mBodyMesh);
	mFlywheelMesh->SetRelativeLocation(FVector(-235.0f, -20.0f, 285.0f));
	mFlywheelMesh->SetMobility(EComponentMobility::Movable);
	mFlywheelMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mFlywheelMesh->SetGenerateOverlapEvents(false);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("TurbineCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 350.0f));
	mCollisionBox->InitBoxExtent(FVector(375.0f, 450.0f, 350.0f));
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mFactoryLegs = CreateDefaultSubobject<UFGFactoryLegsComponent>(TEXT("FactoryLegs"));
	mFactoryLegs->SetupAttachment(mBodyMesh);
	mFactoryLegs->SetMobility(EComponentMobility::Stationary);
	mFactoryLegs->mLegSocketNames = {
		FName(TEXT("foot_01")),
		FName(TEXT("foot_02")),
		FName(TEXT("foot_03")),
		FName(TEXT("foot_04")),
	};

	// Pipe steam input: Blender (0.00, -4.60, 1.75) m -> UE (0, +460, 175) cm facing +Y
	mSteamInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamInput0"));
	mSteamInput->SetupAttachment(RootComponent);
	mSteamInput->SetRelativeLocation(FVector(0.0f, 460.0f, 175.0f));
	mSteamInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mSteamInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mSteamInput->SetConnectorClearance(0.0f);

	// Grounded Power Mast terminal: Blender (+2.80, +3.60, 5.40) m -> UE (+280, -360, 540) cm
	mPowerConnection = CreateDefaultSubobject<UFGPowerConnectionComponent>(TEXT("PowerConnection"));
	mPowerConnection->SetupAttachment(RootComponent);
	mPowerConnection->SetRelativeLocation(FVector(280.0f, -360.0f, 540.0f));

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-380.0f, -465.0f, 0.0f), FVector(380.0f, 465.0f, 740.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableSteamTurbine::ConfigureCDOVisuals()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepTurbineMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamTurbine_Body.SM_FF_SteamTurbine_Body"),
		GCachedTurbineBodyMesh);
	UStaticMesh* FlyMesh = LoadAndKeepTurbineMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamTurbine_Flywheel.SM_FF_SteamTurbine_Flywheel"),
		GCachedTurbineFlywheelMesh);

	if (AFFBuildableSteamTurbine* CDO = GetMutableDefault<AFFBuildableSteamTurbine>())
	{
		if (IsValid(BodyMesh) && IsValid(CDO->mBodyMesh))
		{
			CDO->mBodyMesh->SetStaticMesh(BodyMesh);
		}
		if (IsValid(FlyMesh) && IsValid(CDO->mFlywheelMesh))
		{
			CDO->mFlywheelMesh->SetStaticMesh(FlyMesh);
		}
	}
	UE_LOG(LogFantisFactory, Log, TEXT("AFFBuildableSteamTurbine: Configured CDO visuals (Body=%s, Flywheel=%s)."),
		IsValid(BodyMesh) ? *BodyMesh->GetName() : TEXT("None"),
		IsValid(FlyMesh) ? *FlyMesh->GetName() : TEXT("None"));
#endif
}

void AFFBuildableSteamTurbine::ApplyCachedVisualMeshes()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedTurbineBodyMesh.IsValid() || !GCachedTurbineFlywheelMesh.IsValid())
	{
		ConfigureCDOVisuals();
	}
	if (IsValid(mBodyMesh) && GCachedTurbineBodyMesh.IsValid())
	{
		if (mBodyMesh->GetStaticMesh() != GCachedTurbineBodyMesh.Get())
		{
			mBodyMesh->SetStaticMesh(GCachedTurbineBodyMesh.Get());
			mBodyMesh->EmptyOverrideMaterials();
		}
		mBodyMesh->SetVisibility(true, false);
		mBodyMesh->SetHiddenInGame(false, false);
		if (IsValid(mCollisionBox))
		{
			mCollisionBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	if (IsValid(mFlywheelMesh) && GCachedTurbineFlywheelMesh.IsValid())
	{
		if (mFlywheelMesh->GetStaticMesh() != GCachedTurbineFlywheelMesh.Get())
		{
			mFlywheelMesh->SetStaticMesh(GCachedTurbineFlywheelMesh.Get());
			mFlywheelMesh->EmptyOverrideMaterials();
		}
		mFlywheelMesh->SetVisibility(true, false);
		mFlywheelMesh->SetHiddenInGame(false, false);
	}
#endif
}

void AFFBuildableSteamTurbine::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableSteamTurbine::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableSteamTurbine::BeginPlay()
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

	if (IsRunningDedicatedServer())
	{
		PrimaryActorTick.SetTickFunctionEnable(false);
	}
}

void AFFBuildableSteamTurbine::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if !UE_SERVER
	if (IsValid(mTurbineAudioComp))
	{
		FFantisAudioPatcher::StopTrackedLoop(mTurbineAudioComp.Get(), 0.1f);
		mTurbineAudioComp = nullptr;
	}
#endif
	Super::EndPlay(EndPlayReason);
}

void AFFBuildableSteamTurbine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !IsRunningCommandlet() && IsValid(mFlywheelMesh))
	{
		const bool bRunning = IsProducing() && !IsProductionPaused();
		const float TargetSpeed = bRunning ? 240.0f : 0.0f;
		mCurrentFlywheelDegPerSec = FMath::FInterpTo(mCurrentFlywheelDegPerSec, TargetSpeed, DeltaSeconds, bRunning ? 2.5f : 1.4f);
		if (mCurrentFlywheelDegPerSec > 0.05f)
		{
			mFlywheelAngleDeg = static_cast<float>(FMath::Fmod(mFlywheelAngleDeg + mCurrentFlywheelDegPerSec * DeltaSeconds, 360.0));
			mFlywheelMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, mFlywheelAngleDeg));
		}

		float VolScale = 0.0f;
		float PitchScale = 1.0f;
		FantisAudioCore::ComputeTurbineAudioParams(mCurrentFlywheelDegPerSec, 240.0f, VolScale, PitchScale);
		if (VolScale > 0.01f)
		{
			if (!IsValid(mTurbineAudioComp))
			{
				mTurbineAudioComp = FFantisAudioPatcher::CreateTrackedLoop(
					this,
					mBodyMesh.Get(),
					TEXT("/FantisFactory/Audio/SFX/Machines/SW_FF_SteamTurbine_Active_Loop.SW_FF_SteamTurbine_Active_Loop"),
					EFantisAudioBus::GeneratorCoal,
					EFantisAttenuationPreset::MachineLarge,
					0.90f,
					false);
			}
			if (IsValid(mTurbineAudioComp))
			{
				FFantisAudioPatcher::UpdateTrackedLoop(mTurbineAudioComp.Get(), VolScale, PitchScale);
			}
		}
		else if (IsValid(mTurbineAudioComp))
		{
			FFantisAudioPatcher::StopTrackedLoop(mTurbineAudioComp.Get(), 0.40f);
			mTurbineAudioComp = nullptr;
		}
	}
#endif
}
