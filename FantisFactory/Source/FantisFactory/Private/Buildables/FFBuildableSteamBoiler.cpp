#include "Buildables/FFBuildableSteamBoiler.h"

#include "FantisFactoryModule.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "FGFactoryConnectionComponent.h"
#include "FGFactoryLegsComponent.h"
#include "FGPipeConnectionFactory.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "UObject/UObjectGlobals.h"

namespace
{
#if !UE_SERVER
TWeakObjectPtr<UStaticMesh> GCachedSteamBoilerMesh;

UStaticMesh* LoadAndKeepBoilerMesh()
{
	if (GCachedSteamBoilerMesh.IsValid())
	{
		return GCachedSteamBoilerMesh.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(
		nullptr,
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamBoiler.SM_FF_SteamBoiler"));
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableSteamBoiler: Failed to load SM_FF_SteamBoiler."));
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
	{
		FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
	}
	GCachedSteamBoilerMesh = Loaded;
	return Loaded;
}
#endif
} // namespace

AFFBuildableSteamBoiler::AFFBuildableSteamBoiler()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_SteamBoiler_Name", "Firetube Steam Boiler");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_SteamBoiler_Desc",
		"Self-fired copper and masonry firetube boiler that heats 90 m3/min Pure Spring Water into 90 m3/min High-Pressure Steam using Anthracite Coal/Kiln Charcoal (30/min), Pressed Kindling (20/min), or Timber Logs (90/min). Requires 0 MW external power for dead-start recovery and drives one 150 MW Brass Steam Turbine with zero byproducts.");

	mPowerConsumption = 0.0f;
	OverridePowerConsumption(false);
	mManufacturingSpeed = 1.0f;
	mFluidStackSizeDefault = EStackSize::SS_FLUID;
	mFluidStackSizeMultiplier = 1;

	mCanChangePotential = true;
	mHasInventoryPotential = true;
	mCanEverMonitorProductivity = true;

	mHologramClass = AFGFactoryHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = TSoftClassPtr<UFGInteractWidget>(
		FSoftObjectPath(TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Manufacturing.Widget_Manufacturing_C")));

	mAllowColoring = false;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = false;
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	mBodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	mBodyMesh->SetupAttachment(RootComponent);
	mBodyMesh->SetMobility(EComponentMobility::Stationary);
	mBodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("BoilerCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 400.0f));
	mCollisionBox->InitBoxExtent(FVector(330.0f, 440.0f, 400.0f));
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

	// Belt fuel input: Blender (-1.80, -4.60, 1.00) m -> UE (-180, +460, 100) cm facing +Y
	mFuelInput = CreateDefaultSubobject<UFGFactoryConnectionComponent>(TEXT("FuelInput0"));
	mFuelInput->SetupAttachment(RootComponent);
	mFuelInput->SetRelativeLocation(FVector(-180.0f, 460.0f, 100.0f));
	mFuelInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mFuelInput->SetDirection(EFactoryConnectionDirection::FCD_INPUT);

	// Pipe water input: Blender (+1.80, -4.60, 1.75) m -> UE (+180, +460, 175) cm facing +Y
	mWaterInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("WaterInput0"));
	mWaterInput->SetupAttachment(RootComponent);
	mWaterInput->SetRelativeLocation(FVector(180.0f, 460.0f, 175.0f));
	mWaterInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mWaterInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mWaterInput->SetConnectorClearance(0.0f);

	// Pipe steam output: Blender (0.00, +4.60, 1.75) m -> UE (0, -460, 175) cm facing -Y
	mSteamOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamOutput0"));
	mSteamOutput->SetupAttachment(RootComponent);
	mSteamOutput->SetRelativeLocation(FVector(0.0f, -460.0f, 175.0f));
	mSteamOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mSteamOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mSteamOutput->SetConnectorClearance(0.0f);

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-340.0f, -465.0f, 0.0f), FVector(340.0f, 465.0f, 930.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableSteamBoiler::ConfigureCDOVisuals()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepBoilerMesh();
	if (AFFBuildableSteamBoiler* CDO = GetMutableDefault<AFFBuildableSteamBoiler>())
	{
		if (IsValid(Mesh) && IsValid(CDO->mBodyMesh))
		{
			CDO->mBodyMesh->SetStaticMesh(Mesh);
		}
	}
	UE_LOG(LogFantisFactory, Log, TEXT("AFFBuildableSteamBoiler: Configured CDO mesh=%s."),
		IsValid(Mesh) ? *Mesh->GetName() : TEXT("None"));
#endif
}

void AFFBuildableSteamBoiler::ApplyCachedVisualMeshes()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepBoilerMesh();
	if (IsValid(mBodyMesh) && IsValid(Mesh))
	{
		if (mBodyMesh->GetStaticMesh() != Mesh)
		{
			mBodyMesh->SetStaticMesh(Mesh);
			mBodyMesh->EmptyOverrideMaterials();
		}
		mBodyMesh->SetVisibility(true, false);
		mBodyMesh->SetHiddenInGame(false, false);
		if (IsValid(mCollisionBox))
		{
			mCollisionBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
#endif
}

void AFFBuildableSteamBoiler::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableSteamBoiler::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableSteamBoiler::BeginPlay()
{
	ApplyCachedVisualMeshes();
	Super::BeginPlay();
	// Workaround for vanilla CL520140 AFGBuildableManufacturer::BeginPlay() typo:
	// mHasSolidInput checks mFactoryOutputConnections.Num() instead of mFactoryInputConnections.Num(),
	// leaving belt-input / pipe-only-output manufacturers unable to pull items off belts.
	mHasSolidInput = (mFactoryInputConnections.Num() > 0) ? 1 : 0;
	ApplyCachedVisualMeshes();
}
