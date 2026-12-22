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
#include "FGSwatchGroup.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "UObject/UObjectGlobals.h"

namespace
{
TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedTurbineMeshes;

UStaticMesh* LoadAndKeepTurbineMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (const TWeakObjectPtr<UStaticMesh>* Found = GCachedTurbineMeshes.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableSteamTurbine: Failed to load mesh '%s'."), AssetPath);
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
	GCachedTurbineMeshes.Add(Key, Loaded);
	return Loaded;
}
} // namespace

AFFBuildableSteamTurbine::AFFBuildableSteamTurbine()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_SteamTurbine_Name", "Brass Steam Turbine");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_SteamTurbine_Desc",
		"Heavy compound brass and wrought-iron steam turbine dynamo. Consumes 90 m3/min of High-Pressure Steam from a Firetube Steam Boiler to produce 150 MW continuously with zero byproducts.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamTurbine_Body.SM_FF_SteamTurbine_Body");
	mFlywheelMeshAssetPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamTurbine_Flywheel.SM_FF_SteamTurbine_Flywheel");
	mTargetFlywheelDegPerSec = 240.0f;
	mFlywheelSpinYaw = false;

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

	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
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
	mPowerConnection->mAllowDaisyChaining = true;

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-380.0f, -465.0f, 0.0f), FVector(380.0f, 465.0f, 740.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

const TCHAR* AFFBuildableSteamTurbine::GetTurbinePlayEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_Coal/MixDown/Play_B_Generator_Coal_MixDown_TurbineLoop.Play_B_Generator_Coal_MixDown_TurbineLoop");
}

const TCHAR* AFFBuildableSteamTurbine::GetTurbineStopEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_Coal/MixDown/Stop_B_Generator_Coal_MixDown_TurbineLoop.Stop_B_Generator_Coal_MixDown_TurbineLoop");
}

void AFFBuildableSteamTurbine::ConfigureCDOVisualsFor(AFFBuildableSteamTurbine* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepTurbineMesh(TargetCDO->mBodyMeshAssetPath);
	if (IsValid(BodyMesh) && IsValid(TargetCDO->mBodyMesh))
	{
		TargetCDO->mBodyMesh->SetStaticMesh(BodyMesh);
	}

	UStaticMesh* FlyMesh = nullptr;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		FlyMesh = LoadAndKeepTurbineMesh(TargetCDO->mFlywheelMeshAssetPath);
		if (IsValid(FlyMesh) && IsValid(TargetCDO->mFlywheelMesh))
		{
			TargetCDO->mFlywheelMesh->SetStaticMesh(FlyMesh);
		}
	}
#endif
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO visuals (Body=%s, Rotor=%s)."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(BodyMesh) ? *BodyMesh->GetName() : TEXT("None"),
		IsValid(FlyMesh) ? *FlyMesh->GetName() : TEXT("None"));
}

void AFFBuildableSteamTurbine::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableSteamTurbine>());
}

void AFFBuildableSteamTurbine::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepTurbineMesh(mBodyMeshAssetPath);
	if (IsValid(mBodyMesh) && IsValid(BodyMesh))
	{
		if (mBodyMesh->GetStaticMesh() != BodyMesh)
		{
			mBodyMesh->SetStaticMesh(BodyMesh);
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
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		UStaticMesh* FlyMesh = LoadAndKeepTurbineMesh(mFlywheelMeshAssetPath);
		if (IsValid(mFlywheelMesh) && IsValid(FlyMesh))
		{
			if (mFlywheelMesh->GetStaticMesh() != FlyMesh)
			{
				mFlywheelMesh->SetStaticMesh(FlyMesh);
				mFlywheelMesh->EmptyOverrideMaterials();
			}
			mFlywheelMesh->SetVisibility(true, false);
			mFlywheelMesh->SetHiddenInGame(false, false);
		}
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
		mPowerConnection->mAllowDaisyChaining = true;
		mPowerConnection->SetPowerInfo(GetPowerInfo());
	}

	Super::BeginPlay();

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

	if (IsRunningDedicatedServer())
	{
		PrimaryActorTick.SetTickFunctionEnable(false);
	}
}

void AFFBuildableSteamTurbine::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if !UE_SERVER
	FFantisAudioPatcher::StopNativeWwiseLoop(this, GetTurbineStopEventPath());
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
		const float MaxDegPerSec = FMath::Max(mTargetFlywheelDegPerSec, 1.0f);
		const float TargetSpeed = bRunning ? MaxDegPerSec : 0.0f;
		mCurrentFlywheelDegPerSec = FMath::FInterpTo(mCurrentFlywheelDegPerSec, TargetSpeed, DeltaSeconds, bRunning ? 2.5f : 1.4f);
		if (mCurrentFlywheelDegPerSec > 0.05f)
		{
			mFlywheelAngleDeg = static_cast<float>(FMath::Fmod(mFlywheelAngleDeg + mCurrentFlywheelDegPerSec * DeltaSeconds, 360.0));
			mFlywheelMesh->SetRelativeRotation(
				mFlywheelSpinYaw
					? FRotator(0.0f, mFlywheelAngleDeg, 0.0f)
					: FRotator(0.0f, 0.0f, mFlywheelAngleDeg));
		}

		// Active-only native vanilla Wwise turbine loop (100% silent when stopped/idle or out of significance).
		const bool bShouldPlayAudio = GetIsSignificant() && (mCurrentFlywheelDegPerSec > 2.0f);
		FFantisAudioPatcher::UpdateNativeWwiseLoop(
			this,
			mBodyMesh.Get(),
			GetTurbinePlayEventPath(),
			GetTurbineStopEventPath(),
			bShouldPlayAudio);
	}
#endif
}

AFFBuildableMithrilSteamTurbine::AFFBuildableMithrilSteamTurbine()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_MithrilSteamTurbine_Name", "Mithril Compound Turbine");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_MithrilSteamTurbine_Desc",
		"Two-stage compound mithril and brass turbine dynamo. Consumes 144 m3/min Superheated Steam (0.25 MJ/L) to generate 600 MW continuously with zero byproducts. Four turbines saturate a single 600 m3/min Mithril Pipe Mk.2 trunk (2,400 MW).");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_MithrilSteamTurbine_Body.SM_FF_MithrilSteamTurbine_Body");
	mFlywheelMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_MithrilSteamTurbine_Flywheel.SM_FF_MithrilSteamTurbine_Flywheel");
	mTargetFlywheelDegPerSec = 300.0f;
	mFlywheelSpinYaw = false;

	mPowerProduction = FantisFactoryCore::kTier6MithrilTurbineOutputMW;
	mFluidStackSizeMultiplier = 2; // 100 m3 internal fluid buffer
	mDefaultFuelClasses.Reset();
	mDefaultFuelClasses.Add(TSoftClassPtr<UFGItemDescriptor>(UDesc_FF_SuperheatedSteam::StaticClass()));

	if (IsValid(mFlywheelMesh))
	{
		// Blender (-2.60, +0.20, 3.10) m -> UE (-260, -20, 310) cm
		mFlywheelMesh->SetRelativeLocation(FVector(-260.0f, -20.0f, 310.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 385.0f));
		mCollisionBox->InitBoxExtent(FVector(410.0f, 480.0f, 385.0f));
	}
	if (IsValid(mSteamInput))
	{
		// Blender (0.00, -4.90, 1.75) m -> UE (0, +490, 175) cm
		mSteamInput->SetRelativeLocation(FVector(0.0f, 490.0f, 175.0f));
	}
	if (IsValid(mPowerConnection))
	{
		// Blender (+3.10, +3.90, 6.20) m -> UE (+310, -390, 620) cm
		mPowerConnection->SetRelativeLocation(FVector(310.0f, -390.0f, 620.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-425.0f, -495.0f, 0.0f), FVector(425.0f, 495.0f, 830.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableMithrilSteamTurbine::ConfigureMithrilCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableMithrilSteamTurbine>());
}

AFFBuildableAstralSteamDynamo::AFFBuildableAstralSteamDynamo()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_AstralSteamDynamo_Name", "Astral Steam Dynamo");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_AstralSteamDynamo_Desc",
		"High-arcane vertical-rotor steam dynamo harnessing a levitating crystalline armature. Consumes 300 m3/min Superheated Steam (0.25 MJ/L) to generate 1,250 MW cleanly with zero byproducts (two dynamos saturate one 600 m3/min Mithril Pipe Mk.2 trunk = 2,500 MW).");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_AstralSteamDynamo_Body.SM_FF_AstralSteamDynamo_Body");
	mFlywheelMeshAssetPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_AstralSteamDynamo_Rotor.SM_FF_AstralSteamDynamo_Rotor");
	mTargetFlywheelDegPerSec = 140.0f;
	mFlywheelSpinYaw = true; // Vertical-axis spinning rotor (Yaw around Z)

	mPowerProduction = FantisFactoryCore::kTier7AstralDynamoOutputMW;
	mFluidStackSizeMultiplier = 2; // 100 m3 internal fluid buffer
	mDefaultFuelClasses.Reset();
	mDefaultFuelClasses.Add(TSoftClassPtr<UFGItemDescriptor>(UDesc_FF_SuperheatedSteam::StaticClass()));

	if (IsValid(mFlywheelMesh))
	{
		// Blender (0.00, +0.20, 9.60) m -> UE (0, -20, 960) cm
		mFlywheelMesh->SetRelativeLocation(FVector(0.0f, -20.0f, 960.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 1050.0f));
		mCollisionBox->InitBoxExtent(FVector(780.0f, 820.0f, 1050.0f));
	}
	if (IsValid(mSteamInput))
	{
		// Blender (0.00, -8.20, 1.75) m -> UE (0, +820, 175) cm
		mSteamInput->SetRelativeLocation(FVector(0.0f, 820.0f, 175.0f));
	}
	if (IsValid(mPowerConnection))
	{
		// Blender (+6.00, +6.40, 13.00) m -> UE (+600, -640, 1300) cm
		mPowerConnection->SetRelativeLocation(FVector(600.0f, -640.0f, 1300.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-810.0f, -830.0f, 0.0f), FVector(810.0f, 830.0f, 2340.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableAstralSteamDynamo::ConfigureAstralCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableAstralSteamDynamo>());
}

const TCHAR* AFFBuildableAstralSteamDynamo::GetTurbinePlayEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_GeoThermal/Play_GeoThermal_Turbine_Loop.Play_GeoThermal_Turbine_Loop");
}

const TCHAR* AFFBuildableAstralSteamDynamo::GetTurbineStopEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_GeoThermal/Stop_GeoThermal_Turbine_Loop.Stop_GeoThermal_Turbine_Loop");
}
