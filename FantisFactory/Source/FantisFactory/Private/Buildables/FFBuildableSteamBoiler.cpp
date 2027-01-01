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
#include "FGSwatchGroup.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "UObject/UObjectGlobals.h"

namespace
{
TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedSteamBoilerMeshes;

UStaticMesh* LoadAndKeepBoilerMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (const TWeakObjectPtr<UStaticMesh>* Found = GCachedSteamBoilerMeshes.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableSteamBoiler: Failed to load mesh '%s'."), AssetPath);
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
	GCachedSteamBoilerMeshes.Add(Key, Loaded);
	return Loaded;
}
} // namespace

AFFBuildableSteamBoiler::AFFBuildableSteamBoiler()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_SteamBoiler_Name", "Firetube Steam Boiler");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_SteamBoiler_Desc",
		"Self-fired copper and masonry firetube boiler that heats 90 m3/min Pure Spring Water into 90 m3/min High-Pressure Steam using Anthracite Coal/Kiln Charcoal (30/min), Pressed Kindling (20/min), or Timber Logs (90/min). Requires 0 MW external power for dead-start recovery and drives one 150 MW Brass Steam Turbine with zero byproducts.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamBoiler.SM_FF_SteamBoiler");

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

	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	mBodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	mBodyMesh->SetupAttachment(RootComponent);
	mBodyMesh->SetMobility(EComponentMobility::Stationary);
	mBodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("BoilerCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 400.0f));
	mCollisionBox->InitBoxExtent(FVector(375.0f, 440.0f, 400.0f));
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

	// Belt fuel input: Blender (-2.00, -4.60, 1.00) m -> UE (-200, +460, 100) cm facing +Y
	mFuelInput = CreateDefaultSubobject<UFGFactoryConnectionComponent>(TEXT("FuelInput0"));
	mFuelInput->SetupAttachment(RootComponent);
	mFuelInput->SetRelativeLocation(FVector(-200.0f, 460.0f, 100.0f));
	mFuelInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mFuelInput->SetDirection(EFactoryConnectionDirection::FCD_INPUT);

	// Pipe water input: Blender (+2.00, -4.60, 1.75) m -> UE (+200, +460, 175) cm facing +Y
	mWaterInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("WaterInput0"));
	mWaterInput->SetupAttachment(RootComponent);
	mWaterInput->SetRelativeLocation(FVector(200.0f, 460.0f, 175.0f));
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
	Clearance.ClearanceBox = FBox(FVector(-380.0f, -465.0f, 0.0f), FVector(380.0f, 465.0f, 930.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableSteamBoiler::ConfigureCDOVisualsFor(AFFBuildableSteamBoiler* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepBoilerMesh(TargetCDO->mBodyMeshAssetPath);
	if (IsValid(Mesh) && IsValid(TargetCDO->mBodyMesh))
	{
		TargetCDO->mBodyMesh->SetStaticMesh(Mesh);
	}
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO mesh=%s."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(Mesh) ? *Mesh->GetName() : TEXT("None"));
}

void AFFBuildableSteamBoiler::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableSteamBoiler>());
}

void AFFBuildableSteamBoiler::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepBoilerMesh(mBodyMeshAssetPath);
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
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyMeshPrimitiveData(GetCustomizationData_Native());
	}
#endif
}

AFFBuildableMithrilBoiler::AFFBuildableMithrilBoiler()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_MithrilBoiler_Name", "Mithril Watertube Boiler Mk.2");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_MithrilBoiler_Desc",
		"Self-fired riveted mithril twin-drum watertube boiler operating at +14.3% thermal efficiency with 0 MW external draw. Boils 240 m3/min Pure Spring Water into 96 m3/min Superheated Steam (400 MW) using Anthracite Coal (70/min), Alchemical Cinder (116.67/min), or Compacted Coal (33.33/min) with zero byproducts. Single-port <= 600 m3/min compliant at full 250% overclock + Somersloop.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_MithrilBoiler.SM_FF_MithrilBoiler");
	mFluidStackSizeMultiplier = 2; // 100 m3 internal pipe buffer (max cycle volume = 36 m3)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 440.0f));
		mCollisionBox->InitBoxExtent(FVector(410.0f, 470.0f, 440.0f));
	}
	if (IsValid(mFuelInput))
	{
		// Blender (-2.00, -5.10, 1.00) m -> UE (-200, +510, 100) cm
		mFuelInput->SetRelativeLocation(FVector(-200.0f, 510.0f, 100.0f));
	}
	if (IsValid(mWaterInput))
	{
		// Blender (+2.00, -5.10, 1.75) m -> UE (+200, +510, 175) cm
		mWaterInput->SetRelativeLocation(FVector(200.0f, 510.0f, 175.0f));
	}
	if (IsValid(mSteamOutput))
	{
		// Blender (0.00, +5.10, 1.75) m -> UE (0, -510, 175) cm
		mSteamOutput->SetRelativeLocation(FVector(0.0f, -510.0f, 175.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-425.0f, -515.0f, 0.0f), FVector(425.0f, 515.0f, 1050.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableMithrilBoiler::ConfigureMithrilCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableMithrilBoiler>());
}

AFFBuildableArcaneBoiler::AFFBuildableArcaneBoiler()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_ArcaneBoiler_Name", "Runic Aether-Core Boiler Mk.3");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_ArcaneBoiler_Desc",
		"Self-fired crystalline heat-exchanger boiler operating at +25.0% thermal efficiency with 0 MW dead-start draw. Boils 240 m3/min Pure Spring Water into 120 m3/min Superheated Steam (500 MW) from Anthracite Coal (80/min), Alchemical Cinder (133.33/min), or Compacted Coal (38.10/min), or runs 4 Aether Ley-Cells/min with closed-loop 192 m3/min Water. Single-port <= 600 m3/min compliant at full 250% overclock + Somersloop.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_ArcaneBoiler.SM_FF_ArcaneBoiler");
	mFluidStackSizeMultiplier = 2; // 100 m3 internal pipe buffer (max cycle volume = 48 m3)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 1000.0f));
		mCollisionBox->InitBoxExtent(FVector(740.0f, 820.0f, 1000.0f));
	}
	if (IsValid(mFuelInput))
	{
		// Blender (-4.00, -8.60, 1.00) m -> UE (-400, +860, 100) cm
		mFuelInput->SetRelativeLocation(FVector(-400.0f, 860.0f, 100.0f));
	}
	if (IsValid(mWaterInput))
	{
		// Single water intake: Blender (+4.00, -8.60, 1.75) m -> UE (+400, +860, 175) cm facing +Y
		mWaterInput->SetRelativeLocation(FVector(400.0f, 860.0f, 175.0f));
	}
	if (IsValid(mSteamOutput))
	{
		// Blender (0.00, +8.60, 1.75) m -> UE (0, -860, 175) cm
		mSteamOutput->SetRelativeLocation(FVector(0.0f, -860.0f, 175.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-765.0f, -865.0f, 0.0f), FVector(765.0f, 865.0f, 2280.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableArcaneBoiler::ConfigureArcaneCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableArcaneBoiler>());
}
