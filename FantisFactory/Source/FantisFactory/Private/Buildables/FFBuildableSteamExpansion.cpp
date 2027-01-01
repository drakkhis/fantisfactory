#include "Buildables/FFBuildableSteamExpansion.h"

#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "FantisProgressionContent.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "FGCharacterPlayer.h"
#include "FGFactoryConnectionComponent.h"
#include "FGFactoryLegsComponent.h"
#include "FGFluidIntegrantInterface.h"
#include "FGInventoryComponent.h"
#include "FGPipeConnectionFactory.h"
#include "FGPlayerController.h"
#include "FGPowerConnectionComponent.h"
#include "FGSwatchGroup.h"
#include "Hologram/FGFactoryHologram.h"
#include "Misc/CoreMiscDefines.h"
#include "Net/UnrealNetwork.h"
#include "UObject/UObjectGlobals.h"

namespace
{
TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedSteamExpansionMeshes;

UStaticMesh* LoadAndKeepExpansionMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (const TWeakObjectPtr<UStaticMesh>* Found = GCachedSteamExpansionMeshes.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("AFFBuildableSteamExpansion: Failed to load mesh '%s'."), AssetPath);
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
	GCachedSteamExpansionMeshes.Add(Key, Loaded);
	return Loaded;
}
} // namespace

// ============================================================================
// AFFBuildableSteamExpansionManufacturer (Abstract Base)
// ============================================================================

AFFBuildableSteamExpansionManufacturer::AFFBuildableSteamExpansionManufacturer()
{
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

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("ExpansionCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 400.0f));
	mCollisionBox->InitBoxExtent(FVector(375.0f, 440.0f, 400.0f));
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
}

void AFFBuildableSteamExpansionManufacturer::ConfigureCDOVisualsFor(AFFBuildableSteamExpansionManufacturer* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepExpansionMesh(TargetCDO->mBodyMeshAssetPath);
	if (IsValid(BodyMesh) && IsValid(TargetCDO->mBodyMesh))
	{
		TargetCDO->mBodyMesh->SetStaticMesh(BodyMesh);
	}
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO mesh=%s."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(BodyMesh) ? *BodyMesh->GetName() : TEXT("None"));
}

void AFFBuildableSteamExpansionManufacturer::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepExpansionMesh(mBodyMeshAssetPath);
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
}

void AFFBuildableSteamExpansionManufacturer::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableSteamExpansionManufacturer::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableSteamExpansionManufacturer::BeginPlay()
{
	ApplyCachedVisualMeshes();
	Super::BeginPlay();
	ApplyCachedVisualMeshes();
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyMeshPrimitiveData(GetCustomizationData_Native());
	}
#endif
}

// ============================================================================
// AFFBuildableSteamSuperheater (Tier 4, 0 MW)
// ============================================================================

AFFBuildableSteamSuperheater::AFFBuildableSteamSuperheater()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_SteamSuperheater_Name", "Steam Superheater");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_SteamSuperheater_Desc",
		"Self-fired secondary steam superheater upgrading 150 m3/min High-Pressure Steam plus solid fuel (10/min Coal, 16.67/min Alchemical Cinder, or 4.76/min Compacted Coal) into 72 m3/min Superheated Steam (300 MW thermal) with exact 1.00x fuel conservation, 16.7% water savings, 60% pipe volume reduction, and 0 MW dead-start draw.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SteamSuperheater.SM_FF_SteamSuperheater");
	mPowerConsumption = FantisFactoryCore::kSuperheaterPowerMW;
	OverridePowerConsumption(false);
	mFluidStackSizeMultiplier = 2; // 100 m3 internal pipe buffer (Compacted Coal cycle = 31.5 m3)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 400.0f));
		mCollisionBox->InitBoxExtent(FVector(375.0f, 440.0f, 400.0f));
	}

	mFactoryLegs = CreateDefaultSubobject<UFGFactoryLegsComponent>(TEXT("FactoryLegs"));
	mFactoryLegs->SetupAttachment(mBodyMesh);
	mFactoryLegs->SetMobility(EComponentMobility::Stationary);
	mFactoryLegs->mLegSocketNames = {
		FName(TEXT("foot_01")),
		FName(TEXT("foot_02")),
		FName(TEXT("foot_03")),
		FName(TEXT("foot_04")),
	};

	mFuelInput = CreateDefaultSubobject<UFGFactoryConnectionComponent>(TEXT("FuelInput0"));
	mFuelInput->SetupAttachment(RootComponent);
	mFuelInput->SetRelativeLocation(FVector(-200.0f, 460.0f, 100.0f));
	mFuelInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mFuelInput->SetDirection(EFactoryConnectionDirection::FCD_INPUT);

	mSteamInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamInput0"));
	mSteamInput->SetupAttachment(RootComponent);
	mSteamInput->SetRelativeLocation(FVector(200.0f, 460.0f, 175.0f));
	mSteamInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mSteamInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mSteamInput->SetConnectorClearance(0.0f);

	mSteamOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamOutput0"));
	mSteamOutput->SetupAttachment(RootComponent);
	mSteamOutput->SetRelativeLocation(FVector(0.0f, -460.0f, 175.0f));
	mSteamOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mSteamOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mSteamOutput->SetConnectorClearance(0.0f);

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-380.0f, -465.0f, 0.0f), FVector(380.0f, 465.0f, 920.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableSteamSuperheater::BeginPlay()
{
	Super::BeginPlay();
	// Workaround for vanilla CL520140 AFGBuildableManufacturer::BeginPlay() typo:
	// mHasSolidInput checks mFactoryOutputConnections.Num() instead of mFactoryInputConnections.Num(),
	// leaving belt-input / pipe-only-output manufacturers unable to pull solid fuel off belts.
	mHasSolidInput = (mFactoryInputConnections.Num() > 0) ? 1 : 0;
}

void AFFBuildableSteamSuperheater::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableSteamSuperheater>());
}

// ============================================================================
// AFFBuildableDesuperheater (Tier 4, 0 MW)
// ============================================================================

AFFBuildableDesuperheater::AFFBuildableDesuperheater()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_Desuperheater_Name", "Desuperheater Valve");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_Desuperheater_Desc",
		"Passive brass pressure step-down valve expanding 48 m3/min Superheated Steam (0.25 MJ/L) into 120 m3/min High-Pressure Steam (0.10 MJ/L, exact 1:2.5 ratio; 600 m3/min max at 250% overclock + Somersloop) at 0 MW for Brass Steam Turbines and Tier 5 steam-forging manifolds.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_Desuperheater.SM_FF_Desuperheater");
	mPowerConsumption = FantisFactoryCore::kDesuperheaterPowerMW;
	OverridePowerConsumption(false);
	mFluidStackSizeMultiplier = 1; // 50 m3 internal pipe buffer (5s cycle = 4 m3 -> 10 m3)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 140.0f));
		mCollisionBox->InitBoxExtent(FVector(150.0f, 150.0f, 140.0f));
	}

	mSteamInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamInput0"));
	mSteamInput->SetupAttachment(RootComponent);
	mSteamInput->SetRelativeLocation(FVector(0.0f, 160.0f, 120.0f));
	mSteamInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mSteamInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mSteamInput->SetConnectorClearance(0.0f);

	mSteamOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamOutput0"));
	mSteamOutput->SetupAttachment(RootComponent);
	mSteamOutput->SetRelativeLocation(FVector(0.0f, -160.0f, 120.0f));
	mSteamOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mSteamOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mSteamOutput->SetConnectorClearance(0.0f);

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-160.0f, -165.0f, 0.0f), FVector(160.0f, 165.0f, 290.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableDesuperheater::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority() && !GetCurrentRecipe())
	{
		SetRecipe(URecipe_FF_Desuperheat_Steam::StaticClass());
	}
}

void AFFBuildableDesuperheater::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableDesuperheater>());
}

// ============================================================================
// AFFBuildableAetherBoiler (Tier 5, 0 MW, Water-Only)
// ============================================================================

AFFBuildableAetherBoiler::AFFBuildableAetherBoiler()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_AetherBoiler_Name", "Aether-Fired Boiler");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_AetherBoiler_Desc",
		"Self-fired liquid-fuel boiler converting 180 m3/min Pure Spring Water plus 20 m3/min Distilled Aether Spirits, 20 m3/min Verdant Spirits, or 7.5 m3/min Turbofuel Spirits into 69 m3/min Superheated Steam (287.5 MW thermal, +15% gross over Aether Combustion Engine) with 0 MW dead-start draw.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AetherBoiler.SM_FF_AetherBoiler");
	mPowerConsumption = FantisFactoryCore::kAetherBoilerPowerMW;
	OverridePowerConsumption(false);
	mFluidStackSizeMultiplier = 2; // 100 m3 internal pipe buffer (Turbofuel 8s cycle = 24 m3 water)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 440.0f));
		mCollisionBox->InitBoxExtent(FVector(410.0f, 470.0f, 440.0f));
	}

	mFactoryLegs = CreateDefaultSubobject<UFGFactoryLegsComponent>(TEXT("FactoryLegs"));
	mFactoryLegs->SetupAttachment(mBodyMesh);
	mFactoryLegs->SetMobility(EComponentMobility::Stationary);
	mFactoryLegs->mLegSocketNames = {
		FName(TEXT("foot_01")),
		FName(TEXT("foot_02")),
		FName(TEXT("foot_03")),
		FName(TEXT("foot_04")),
	};

	// Created FIRST so Ingredient 0 (Desc_Water) consistently binds to WaterInput0 across all 3 recipes.
	mWaterInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("WaterInput0"));
	mWaterInput->SetupAttachment(RootComponent);
	mWaterInput->SetRelativeLocation(FVector(-200.0f, 510.0f, 175.0f));
	mWaterInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mWaterInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mWaterInput->SetConnectorClearance(0.0f);

	// Created SECOND so Ingredient 1 (liquid fuel) consistently binds to FuelInput0 across all 3 recipes.
	mFuelPipeInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("FuelInput0"));
	mFuelPipeInput->SetupAttachment(RootComponent);
	mFuelPipeInput->SetRelativeLocation(FVector(200.0f, 510.0f, 175.0f));
	mFuelPipeInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mFuelPipeInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mFuelPipeInput->SetConnectorClearance(0.0f);

	mSteamOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("SteamOutput0"));
	mSteamOutput->SetupAttachment(RootComponent);
	mSteamOutput->SetRelativeLocation(FVector(0.0f, -510.0f, 175.0f));
	mSteamOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mSteamOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mSteamOutput->SetConnectorClearance(0.0f);

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-425.0f, -515.0f, 0.0f), FVector(425.0f, 515.0f, 1050.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableAetherBoiler::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableAetherBoiler>());
}

// ============================================================================
// AFFBuildableCoolingTower (Tier 6, 4 MW)
// ============================================================================

AFFBuildableCoolingTower::AFFBuildableCoolingTower()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_CoolingTower_Name", "Condensing Cooling Tower");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_CoolingTower_Desc",
		"Evaporative heat-rejection tower cooling 120 m3/min Warm Condensate back into 120 m3/min Pure Spring Water for 4 MW (600 m3/min max at 250% overclock + Somersloop) to close condensing turbine steam loops.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_CoolingTower.SM_FF_CoolingTower");
	mPowerConsumption = FantisFactoryCore::kCoolingTowerPowerMW;
	mPowerConsumptionExponent = 1.321928f;
	OverridePowerConsumption(false);
	mFluidStackSizeMultiplier = 2; // 100 m3 internal pipe buffer (5s cycle = 10 m3 in/out)

	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 400.0f));
		mCollisionBox->InitBoxExtent(FVector(380.0f, 440.0f, 400.0f));
	}

	mCondensateInput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("CondensateInput0"));
	mCondensateInput->SetupAttachment(RootComponent);
	mCondensateInput->SetRelativeLocation(FVector(0.0f, 460.0f, 175.0f));
	mCondensateInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	mCondensateInput->SetPipeConnectionType(EPipeConnectionType::PCT_CONSUMER);
	mCondensateInput->SetConnectorClearance(0.0f);

	mWaterOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("WaterOutput0"));
	mWaterOutput->SetupAttachment(RootComponent);
	mWaterOutput->SetRelativeLocation(FVector(0.0f, -460.0f, 175.0f));
	mWaterOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mWaterOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mWaterOutput->SetConnectorClearance(0.0f);

	// Align power terminal onto SM_FF_CoolingTower's sculpted brass/gold insulator post:
	// Blender (0.00, +3.215, 11.50) m -> UE (0, -321.5, 1150) cm.
	mPowerConnection = CreateDefaultSubobject<UFGPowerConnectionComponent>(TEXT("PowerConnection"));
	mPowerConnection->SetupAttachment(RootComponent);
	mPowerConnection->SetRelativeLocation(FVector(0.0f, -321.5f, 1150.0f));
	mPowerConnection->mAllowDaisyChaining = true;

	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-400.0f, -470.0f, 0.0f), FVector(400.0f, 470.0f, 1180.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableCoolingTower::BeginPlay()
{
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

	if (HasAuthority() && !GetCurrentRecipe())
	{
		SetRecipe(URecipe_FF_Cool_Condensate::StaticClass());
	}

	mHasPipeInput = (mPipeInputConnections.Num() > 0) ? 1 : 0;
	mHasPipeOutput = (mPipeOutputConnections.Num() > 0) ? 1 : 0;

	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (HasAuthority() && !bIsEditorBuild && !GIsEditor && !IsRunningCommandlet())
	{
		const bool bInConn = IsValid(mCondensateInput) && mCondensateInput->IsConnected();
		const int32 InNetID = IsValid(mCondensateInput) ? mCondensateInput->GetPipeNetworkID() : INDEX_NONE;
		const int32 InAccessIdx = IsValid(mCondensateInput) ? mCondensateInput->GetInventoryAccessIndex() : INDEX_NONE;
		const TSubclassOf<UFGItemDescriptor> InDesc = IsValid(mCondensateInput) ? mCondensateInput->GetFluidDescriptor() : nullptr;
		const FFluidBox* InBox = IsValid(mCondensateInput) ? mCondensateInput->GetFluidBox() : nullptr;

		const bool bOutConn = IsValid(mWaterOutput) && mWaterOutput->IsConnected();
		const int32 OutNetID = IsValid(mWaterOutput) ? mWaterOutput->GetPipeNetworkID() : INDEX_NONE;
		const int32 OutAccessIdx = IsValid(mWaterOutput) ? mWaterOutput->GetInventoryAccessIndex() : INDEX_NONE;

		const int32 PowerWires = IsValid(mPowerConnection) ? mPowerConnection->GetNumConnections() : -1;
		const int32 CircuitID = IsValid(mPowerConnection) ? mPowerConnection->GetCircuitID() : INDEX_NONE;

		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFBuildableCoolingTower[%s] BeginPlay: Recipe=%s HasPower=%d PowerWires=%d CircuitID=%d HasPipeIn=%d HasPipeOut=%d In(Conn=%d NetID=%d Idx=%d Desc=%s Box=%.2f/%.2f) Out(Conn=%d NetID=%d Idx=%d)."),
			*GetName(),
			GetCurrentRecipe() ? *GetCurrentRecipe()->GetName() : TEXT("None"),
			HasPower() ? 1 : 0,
			PowerWires,
			CircuitID,
			static_cast<int32>(mHasPipeInput),
			static_cast<int32>(mHasPipeOutput),
			bInConn ? 1 : 0,
			InNetID,
			InAccessIdx,
			InDesc ? *InDesc->GetName() : TEXT("None"),
			InBox ? InBox->Content : 0.0f,
			InBox ? InBox->MaxContent : 0.0f,
			bOutConn ? 1 : 0,
			OutNetID,
			OutAccessIdx);
	}
}

void AFFBuildableCoolingTower::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableCoolingTower>());
}

bool AFFBuildableCoolingTower::IsCoolingTowerPowered() const
{
	return HasAuthority() ? Factory_HasPower() : HasPower();
}

FText AFFBuildableCoolingTower::GetLookAtDecription_Implementation(
	AFGCharacterPlayer* byCharacter,
	const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));

	const FantisFactoryCore::ECoolingTowerPowerStatus Status =
		FantisFactoryCore::ClassifyCoolingTowerPowerStatus(IsCoolingTowerPowered(), IsProductionPaused());
	const int32 NominalMW = FMath::RoundToInt(FantisFactoryCore::kCoolingTowerPowerMW);

	switch (Status)
	{
	case FantisFactoryCore::ECoolingTowerPowerStatus::NoPowerError:
		return FText::FromString(FString::Printf(
			TEXT("Press [%s] to Configure %s \u2014 NO POWER (0 / %d MW \u2014 Connect Power Wire)"),
			*KeyText.ToString(),
			*mDisplayName.ToString(),
			NominalMW));
	case FantisFactoryCore::ECoolingTowerPowerStatus::StandbyPaused:
		return FText::FromString(FString::Printf(
			TEXT("Press [%s] to Configure %s \u2014 STANDBY (%d MW | Paused)"),
			*KeyText.ToString(),
			*mDisplayName.ToString(),
			NominalMW));
	case FantisFactoryCore::ECoolingTowerPowerStatus::PoweredCooling:
	default:
		return FText::FromString(FString::Printf(
			TEXT("Press [%s] to Configure %s \u2014 OK (%d MW | Cooling)"),
			*KeyText.ToString(),
			*mDisplayName.ToString(),
			NominalMW));
	}
}

EProductionStatus AFFBuildableCoolingTower::GetProductionIndicatorStatus() const
{
	if (!IsCoolingTowerPowered())
	{
		return EProductionStatus::IS_ERROR;
	}
	return Super::GetProductionIndicatorStatus();
}

// ============================================================================
// AFFBuildableCondensingSteamTurbine (Abstract Option A Base)
// ============================================================================

AFFBuildableCondensingSteamTurbine::AFFBuildableCondensingSteamTurbine()
{
	mCondensateOutput = CreateDefaultSubobject<UFGPipeConnectionFactory>(TEXT("CondensateOutput0"));
	mCondensateOutput->SetupAttachment(RootComponent);
	mCondensateOutput->SetRelativeLocation(FVector(0.0f, -490.0f, 175.0f));
	mCondensateOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	mCondensateOutput->SetPipeConnectionType(EPipeConnectionType::PCT_PRODUCER);
	mCondensateOutput->SetConnectorClearance(0.0f);

	mCondensateInventory = CreateDefaultSubobject<UFGInventoryComponent>(TEXT("CondensateInventory"));
	mCondensateInventory->SetDefaultSize(1);
}

void AFFBuildableCondensingSteamTurbine::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AFFBuildableCondensingSteamTurbine, mReplicatedCondensateLiters);
	DOREPLIFETIME(AFFBuildableCondensingSteamTurbine, mReplicatedCondensateFlowM3PerMin);
	DOREPLIFETIME(AFFBuildableCondensingSteamTurbine, mReplicatedCondensateTargetFlowM3PerMin);
	DOREPLIFETIME(AFFBuildableCondensingSteamTurbine, mReplicatedCondensateBackpressured);
}

void AFFBuildableCondensingSteamTurbine::BeginPlay()
{
	Super::BeginPlay();

	// Push condensate explicitly inside Factory_Tick so pushing runs even when stalled/paused and never double-pushes.
	mHasPipeOutput = 0;

	if (IsValid(mCondensateOutput))
	{
		mCachedPipeInputConnections.Remove(mCondensateOutput);
		mCondensateOutput->SetInventoryAccessIndex(0);
	}
	if (IsValid(mSteamInput))
	{
		mCachedPipeInputConnections.AddUnique(mSteamInput);
		mSteamInput->SetInventoryAccessIndex(GetFuelInventoryIndex());
	}

	if (IsValid(mCondensateInventory))
	{
		if (mCondensateInventory->GetSizeLinear() < 1)
		{
			mCondensateInventory->Resize(1);
		}
		mCondensateInventory->SetAllowedItemOnIndex(0, UDesc_FF_Condensate::StaticClass());
		mCondensateInventory->AddArbitrarySlotSize(0, mCondensateBufferCapacityLiters);
		mCondensateInventory->SetReplicationRelevancyOwner(this);
	}

	if (HasAuthority())
	{
		const int32 InitialLiters = (IsValid(mCondensateInventory) && mCondensateInventory->GetSizeLinear() > 0)
			? mCondensateInventory->GetNumItems(UDesc_FF_Condensate::StaticClass())
			: 0;
		const bool bInitialBackpressured = FantisFactoryCore::IsCondensateBufferStalled(
			InitialLiters, mCondensateStallThresholdLiters);
		const float InitialTargetFlow = ComputeTargetCondensateFlowM3PerMin();

		mAtomicCondensateLiters.store(InitialLiters, std::memory_order_relaxed);
		mAtomicCondensateFlowM3PerMin.store(0.0f, std::memory_order_relaxed);
		mAtomicCondensateTargetFlowM3PerMin.store(InitialTargetFlow, std::memory_order_relaxed);
		mAtomicCondensateBackpressured.store(bInitialBackpressured, std::memory_order_relaxed);

		mReplicatedCondensateLiters = InitialLiters;
		mReplicatedCondensateFlowM3PerMin = 0.0f;
		mReplicatedCondensateTargetFlowM3PerMin = InitialTargetFlow;
		mReplicatedCondensateBackpressured = bInitialBackpressured;
		mLastLoggedCondensateBackpressured = bInitialBackpressured;
		mCondensateDiagLogTimer = 0.0f;

		// Parent AFFBuildableSteamTurbine::BeginPlay() disables PrimaryActorTick on Dedicated Server.
		// Re-enable at 0.15s cadence so Factory_Tick atomics are safely published to replicated UProperties on Game Thread.
		if (IsRunningDedicatedServer())
		{
			PrimaryActorTick.SetTickFunctionEnable(true);
			SetActorTickInterval(0.15f);
		}

		LogCondensateDiagnostics(TEXT("BeginPlay"));
	}
}

void AFFBuildableCondensingSteamTurbine::LogCondensateDiagnostics(const TCHAR* Reason) const
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (!HasAuthority() || bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	const int32 StoredLiters = mAtomicCondensateLiters.load(std::memory_order_relaxed);
	const float TargetFlowM3 = ComputeTargetCondensateFlowM3PerMin();
	const bool bBackpressured = mAtomicCondensateBackpressured.load(std::memory_order_relaxed);

	UFGPipeConnectionFactory* OutConn = mCondensateOutput.Get();
	const bool bConnected = IsValid(OutConn) && OutConn->IsConnected();
	const int32 NetID = IsValid(OutConn) ? OutConn->GetPipeNetworkID() : INDEX_NONE;
	const bool bHasIntegrant = IsValid(OutConn) && OutConn->HasFluidIntegrant();
	const int32 AccessIdx = IsValid(OutConn) ? OutConn->GetInventoryAccessIndex() : INDEX_NONE;
	const TSubclassOf<UFGItemDescriptor> FluidDesc = IsValid(OutConn) ? OutConn->GetFluidDescriptor() : nullptr;
	const FFluidBox* OwnBox = IsValid(OutConn) ? OutConn->GetFluidBox() : nullptr;

	UFGPipeConnectionComponent* PeerConn = IsValid(OutConn) ? OutConn->GetPipeConnection() : nullptr;
	IFGFluidIntegrantInterface* PeerIntegrant = IsValid(PeerConn) ? PeerConn->GetFluidIntegrant() : nullptr;
	const FFluidBox* PeerBox = PeerIntegrant ? PeerIntegrant->GetFluidBox() : nullptr;
	const FString PeerOwnerName = (IsValid(PeerConn) && IsValid(PeerConn->GetOwner()))
		? PeerConn->GetOwner()->GetName()
		: TEXT("None");

	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFBuildableCondensingSteamTurbine[%s] (%s): Stored=%dL Pending=%.2fL Target=%.1fm3/m Producing=%d Paused=%d Backpressured=%d Out(Conn=%d NetID=%d Integrant=%d Idx=%d Desc=%s OwnBox=%.2f/%.2f Peer=%s PeerBox=%.2f/%.2f)."),
		*GetName(),
		Reason ? Reason : TEXT("Diag"),
		StoredLiters,
		mPendingCondensateLiters,
		TargetFlowM3,
		IsProducing() ? 1 : 0,
		IsProductionPaused() ? 1 : 0,
		bBackpressured ? 1 : 0,
		bConnected ? 1 : 0,
		NetID,
		bHasIntegrant ? 1 : 0,
		AccessIdx,
		FluidDesc ? *FluidDesc->GetName() : TEXT("None"),
		OwnBox ? OwnBox->Content : 0.0f,
		OwnBox ? OwnBox->MaxContent : 0.0f,
		*PeerOwnerName,
		PeerBox ? PeerBox->Content : 0.0f,
		PeerBox ? PeerBox->MaxContent : 0.0f);
}

void AFFBuildableCondensingSteamTurbine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (HasAuthority())
	{
		mCondensateRepSyncTimer += DeltaSeconds;
		const int32 LatestLiters = mAtomicCondensateLiters.load(std::memory_order_relaxed);
		const float LatestFlow = mAtomicCondensateFlowM3PerMin.load(std::memory_order_relaxed);
		const float LatestTargetFlow = mAtomicCondensateTargetFlowM3PerMin.load(std::memory_order_relaxed);
		const bool LatestBackpressured = mAtomicCondensateBackpressured.load(std::memory_order_relaxed);

		const bool bBackpressureEdge = (LatestBackpressured != mReplicatedCondensateBackpressured);
		const bool bActiveEdge = ((LatestFlow > 0.1f) != (mReplicatedCondensateFlowM3PerMin > 0.1f));
		const bool bTargetChanged = !FMath::IsNearlyEqual(LatestTargetFlow, mReplicatedCondensateTargetFlowM3PerMin, 0.05f);
		const bool bPeriodicDelta = (mCondensateRepSyncTimer >= 0.15f)
			&& (FMath::Abs(LatestLiters - mReplicatedCondensateLiters) >= 100
				|| !FMath::IsNearlyEqual(LatestFlow, mReplicatedCondensateFlowM3PerMin, 0.1f));

		if (bBackpressureEdge || bActiveEdge || bTargetChanged || bPeriodicDelta)
		{
			mCondensateRepSyncTimer = 0.0f;
			mReplicatedCondensateLiters = LatestLiters;
			mReplicatedCondensateFlowM3PerMin = LatestFlow;
			mReplicatedCondensateTargetFlowM3PerMin = LatestTargetFlow;
			mReplicatedCondensateBackpressured = LatestBackpressured;

			// AFGBuildable defaults to DORM_DormantAll; explicitly flush dormancy on server/multiplayer
			// so remote clients see real-time backpressure enter/exit and buffer fill immediately.
			if (GetNetMode() != NM_Standalone)
			{
				FlushNetDormancy();
				ForceNetUpdate();
			}
		}

		if (LatestBackpressured != mLastLoggedCondensateBackpressured)
		{
			mLastLoggedCondensateBackpressured = LatestBackpressured;
			mCondensateDiagLogTimer = 0.0f;
			LogCondensateDiagnostics(LatestBackpressured ? TEXT("EnterBackpressure") : TEXT("ExitBackpressure"));
		}
		else if (LatestBackpressured)
		{
			mCondensateDiagLogTimer += DeltaSeconds;
			if (mCondensateDiagLogTimer >= 60.0f)
			{
				mCondensateDiagLogTimer = 0.0f;
				LogCondensateDiagnostics(TEXT("StillBackpressured"));
			}
		}
		else
		{
			mCondensateDiagLogTimer = 0.0f;
		}
	}
}

float AFFBuildableCondensingSteamTurbine::GetCondensateStoredM3() const
{
	const int32 Liters = HasAuthority()
		? mAtomicCondensateLiters.load(std::memory_order_relaxed)
		: mReplicatedCondensateLiters;
	return FMath::Max(0.0f, static_cast<float>(Liters) / 1000.0f);
}

float AFFBuildableCondensingSteamTurbine::GetCondensateCapacityM3() const
{
	return static_cast<float>(FMath::Max(mCondensateBufferCapacityLiters, 1)) / 1000.0f;
}

float AFFBuildableCondensingSteamTurbine::GetCondensateStallThresholdM3() const
{
	return static_cast<float>(FMath::Max(mCondensateStallThresholdLiters, 1)) / 1000.0f;
}

float AFFBuildableCondensingSteamTurbine::GetCondensateFlowM3PerMin() const
{
	return FMath::Max(0.0f, HasAuthority()
		? mAtomicCondensateFlowM3PerMin.load(std::memory_order_relaxed)
		: mReplicatedCondensateFlowM3PerMin);
}

float AFFBuildableCondensingSteamTurbine::ComputeTargetCondensateFlowM3PerMin() const
{
	float TargetMW = GetPowerProductionCapacity();
	if (TargetMW <= SMALL_NUMBER)
	{
		const float Potential = (GetCurrentPotential() > SMALL_NUMBER)
			? GetCurrentPotential()
			: ((GetPendingPotential() > SMALL_NUMBER) ? GetPendingPotential() : 1.0f);
		TargetMW = mPowerProduction * Potential;
	}
	return FantisFactoryCore::ComputeCondensateTargetFlowM3PerMin(TargetMW, mCondensateLitersPerMWs);
}

float AFFBuildableCondensingSteamTurbine::GetCondensateMaxFlowM3PerMin() const
{
	if (!HasAuthority() && mReplicatedCondensateTargetFlowM3PerMin > 0.01f)
	{
		return mReplicatedCondensateTargetFlowM3PerMin;
	}
	const float Computed = ComputeTargetCondensateFlowM3PerMin();
	if (Computed > 0.01f)
	{
		return Computed;
	}
	return FMath::Max(0.0f, mAtomicCondensateTargetFlowM3PerMin.load(std::memory_order_relaxed));
}

bool AFFBuildableCondensingSteamTurbine::IsCondensateBackpressured() const
{
	return HasAuthority()
		? mAtomicCondensateBackpressured.load(std::memory_order_relaxed)
		: mReplicatedCondensateBackpressured;
}

FText AFFBuildableCondensingSteamTurbine::GetLookAtDecription_Implementation(
	AFGCharacterPlayer* byCharacter,
	const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));

	const float StoredM3 = GetCondensateStoredM3();
	const float CapacityM3 = GetCondensateCapacityM3();
	const float FlowM3 = GetCondensateFlowM3PerMin();
	const bool bBackpressured = IsCondensateBackpressured();

	const TCHAR* StatusStr = TEXT("Idle");
	if (IsProductionPaused())
	{
		StatusStr = TEXT("Standby");
	}
	else if (bBackpressured)
	{
		StatusStr = TEXT("BACKPRESSURE STALL");
	}
	else if (IsProducing() || FlowM3 > 0.1f)
	{
		StatusStr = TEXT("OK");
	}

	return FText::FromString(FString::Printf(
		TEXT("Press [%s] to Configure %s (Condensate: %.1f / %.0f m3 | %.1f m3/min | %s)"),
		*KeyText.ToString(),
		*mDisplayName.ToString(),
		StoredM3,
		CapacityM3,
		FlowM3,
		StatusStr));
}

EProductionStatus AFFBuildableCondensingSteamTurbine::GetProductionIndicatorStatus() const
{
	if (!IsProductionPaused() && IsCondensateBackpressured())
	{
		return EProductionStatus::IS_ERROR;
	}
	return Super::GetProductionIndicatorStatus();
}

bool AFFBuildableCondensingSteamTurbine::HasCondensateSpace() const
{
	if (!IsValid(mCondensateInventory) || mCondensateInventory->GetSizeLinear() < 1)
	{
		return true;
	}
	const int32 StoredLiters = mCondensateInventory->GetNumItems(UDesc_FF_Condensate::StaticClass());
	return !FantisFactoryCore::IsCondensateBufferStalled(StoredLiters, mCondensateStallThresholdLiters);
}

bool AFFBuildableCondensingSteamTurbine::CanProduce_Implementation() const
{
	return Super::CanProduce_Implementation() && HasCondensateSpace();
}

bool AFFBuildableCondensingSteamTurbine::CanStartPowerProduction_Implementation() const
{
	return Super::CanStartPowerProduction_Implementation() && HasCondensateSpace();
}

void AFFBuildableCondensingSteamTurbine::LoadFuel()
{
	const float PrevFuel = mCurrentFuelAmount;
	Super::LoadFuel();
	const float Delta = mCurrentFuelAmount - PrevFuel;
	if (Delta > 0.0f)
	{
		mFuelLoadedThisTickMWs += Delta;
	}
}

void AFFBuildableCondensingSteamTurbine::Factory_TickPowerProduction_Implementation(float dt)
{
	const float PrevFuel = mCurrentFuelAmount;
	mFuelLoadedThisTickMWs = 0.0f;

	Super::Factory_TickPowerProduction_Implementation(dt);

	const float FuelBurnedMWs = FMath::Max(0.0f, (PrevFuel + mFuelLoadedThisTickMWs) - mCurrentFuelAmount);
	mFuelLoadedThisTickMWs = 0.0f;

	if (HasAuthority() && FuelBurnedMWs > 0.0f && mCondensateLitersPerMWs > 0.0f && IsValid(mCondensateInventory))
	{
		const float ProducedLiters = FuelBurnedMWs * mCondensateLitersPerMWs;
		mCondensateProducedThisTickLiters += ProducedLiters;
		mPendingCondensateLiters += ProducedLiters;
		const int32 WholeLiters = FMath::FloorToInt(mPendingCondensateLiters);
		if (WholeLiters > 0)
		{
			const int32 Added = mCondensateInventory->AddStackToIndex(
				0,
				FInventoryStack(WholeLiters, UDesc_FF_Condensate::StaticClass()),
				true);
			if (Added > 0)
			{
				mPendingCondensateLiters = FMath::Max(0.0f, mPendingCondensateLiters - static_cast<float>(Added));
			}
		}
	}
}

void AFFBuildableCondensingSteamTurbine::Factory_Tick(float dt)
{
	mCondensateProducedThisTickLiters = 0.0f;
	const bool bPreTickBackpressured = HasAuthority() && !HasCondensateSpace();

	Super::Factory_Tick(dt);

	if (HasAuthority() && IsValid(mCondensateInventory) && IsValid(mCondensateOutput))
	{
		if (mCondensateInventory->GetSizeLinear() > 0 && !mCondensateInventory->IsEmpty())
		{
			PushFluidFromInventorySlotToConnection(mCondensateInventory, 0, mCondensateOutput, dt);
		}
	}

	if (HasAuthority())
	{
		const int32 StoredLiters = (IsValid(mCondensateInventory) && mCondensateInventory->GetSizeLinear() > 0)
			? mCondensateInventory->GetNumItems(UDesc_FF_Condensate::StaticClass())
			: 0;
		const bool bPostTickBackpressured = FantisFactoryCore::IsCondensateBufferStalled(
			StoredLiters, mCondensateStallThresholdLiters);
		const float TargetFlowM3 = ComputeTargetCondensateFlowM3PerMin();
		const bool bPaused = IsProductionPaused();
		const bool bActivelyBurning = !bPaused && IsProducing() && (mCondensateProducedThisTickLiters > 0.0f);
		const bool bBackpressuredNow = !bPaused
			&& (bPostTickBackpressured || (bPreTickBackpressured && !bActivelyBurning));

		float ActiveFlowM3 = 0.0f;
		if (bActivelyBurning && !bPostTickBackpressured)
		{
			const float RawInstantFlow = (dt > SMALL_NUMBER)
				? (mCondensateProducedThisTickLiters / dt) * (60.0f / 1000.0f)
				: TargetFlowM3;
			if (TargetFlowM3 > 0.01f && FMath::IsNearlyEqual(RawInstantFlow, TargetFlowM3, TargetFlowM3 * 0.05f))
			{
				ActiveFlowM3 = TargetFlowM3;
			}
			else
			{
				ActiveFlowM3 = FMath::Max(0.0f, RawInstantFlow);
			}
		}

		// Publish zero-lag telemetry atomically from Factory_Tick worker thread; Tick() replicates on Game Thread.
		mAtomicCondensateLiters.store(StoredLiters, std::memory_order_relaxed);
		mAtomicCondensateFlowM3PerMin.store(ActiveFlowM3, std::memory_order_relaxed);
		mAtomicCondensateTargetFlowM3PerMin.store(TargetFlowM3, std::memory_order_relaxed);
		mAtomicCondensateBackpressured.store(bBackpressuredNow, std::memory_order_relaxed);
	}
}

// ============================================================================
// AFFBuildableCondensingMithrilTurbine (Tier 6, 400 MW + 192 m3/min Condensate)
// ============================================================================

AFFBuildableCondensingMithrilTurbine::AFFBuildableCondensingMithrilTurbine()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_CondensingMithrilTurbine_Name", "Condensing Mithril Turbine");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_CondensingMithrilTurbine_Desc",
		"Closed-loop two-stage mithril turbine dynamo. Consumes 96 m3/min Superheated Steam (0.25 MJ/L) to generate 400 MW while returning 192 m3/min Warm Condensate (80% of Mithril Boiler Mk.2 water; 480 m3/min at 250% overclock on a single Mk.2 pipe). Stalls if condensate exhaust backs up.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_CondensingMithrilTurbine_Body.SM_FF_CondensingMithrilTurbine_Body");
	mFlywheelMeshAssetPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_CondensingMithrilTurbine_Flywheel.SM_FF_CondensingMithrilTurbine_Flywheel");
	mTargetFlywheelDegPerSec = 300.0f;
	mFlywheelSpinYaw = false;

	mPowerProduction = FantisFactoryCore::kTier6MithrilTurbineOutputMW;
	mCondensateLitersPerMWs = FantisFactoryCore::kCondensingMithrilLitersPerMWs;
	mCondensateBufferCapacityLiters = 50000;
	mCondensateStallThresholdLiters = 48000;
	mFluidStackSizeMultiplier = 2; // 100 m3 internal steam fuel buffer
	mDefaultFuelClasses.Reset();
	mDefaultFuelClasses.Add(TSoftClassPtr<UFGItemDescriptor>(UDesc_FF_SuperheatedSteam::StaticClass()));

	if (IsValid(mFlywheelMesh))
	{
		mFlywheelMesh->SetRelativeLocation(FVector(-260.0f, -20.0f, 310.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 385.0f));
		mCollisionBox->InitBoxExtent(FVector(410.0f, 480.0f, 385.0f));
	}
	if (IsValid(mSteamInput))
	{
		mSteamInput->SetRelativeLocation(FVector(0.0f, 490.0f, 175.0f));
	}
	if (IsValid(mCondensateOutput))
	{
		mCondensateOutput->SetRelativeLocation(FVector(0.0f, -490.0f, 175.0f));
		mCondensateOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	}
	if (IsValid(mPowerConnection))
	{
		mPowerConnection->SetRelativeLocation(FVector(310.0f, -390.0f, 620.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-425.0f, -495.0f, 0.0f), FVector(425.0f, 495.0f, 830.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableCondensingMithrilTurbine::ConfigureCondensingMithrilCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableCondensingMithrilTurbine>());
}

// ============================================================================
// AFFBuildableCondensingAstralDynamo (Tier 7, 500 MW + 192 m3/min Condensate)
// ============================================================================

AFFBuildableCondensingAstralDynamo::AFFBuildableCondensingAstralDynamo()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_CondensingAstralDynamo_Name", "Condensing Astral Dynamo");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_CondensingAstralDynamo_Desc",
		"Closed-loop vertical-rotor astral steam dynamo. Consumes 120 m3/min Superheated Steam (0.25 MJ/L) to generate 500 MW while returning 192 m3/min Warm Condensate (80% of Arcane Boiler Mk.3 solid water, 100% of Ley-Cell water; full 250% overclock = 1,250 MW / 480 m3/min on a single Mk.2 pipe). Stalls if condensate exhaust backs up.");

	mBodyMeshAssetPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_CondensingAstralDynamo_Body.SM_FF_CondensingAstralDynamo_Body");
	mFlywheelMeshAssetPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_CondensingAstralDynamo_Rotor.SM_FF_CondensingAstralDynamo_Rotor");
	mTargetFlywheelDegPerSec = 140.0f;
	mFlywheelSpinYaw = true;

	mPowerProduction = FantisFactoryCore::kTier7AstralDynamoOutputMW;
	mCondensateLitersPerMWs = FantisFactoryCore::kCondensingAstralLitersPerMWs;
	mCondensateBufferCapacityLiters = 100000;
	mCondensateStallThresholdLiters = 96000;
	mFluidStackSizeMultiplier = 2; // 100 m3 internal steam fuel buffer
	mDefaultFuelClasses.Reset();
	mDefaultFuelClasses.Add(TSoftClassPtr<UFGItemDescriptor>(UDesc_FF_SuperheatedSteam::StaticClass()));

	if (IsValid(mFlywheelMesh))
	{
		mFlywheelMesh->SetRelativeLocation(FVector(0.0f, -20.0f, 960.0f));
	}
	if (IsValid(mCollisionBox))
	{
		mCollisionBox->SetRelativeLocation(FVector(0.0f, 0.0f, 1050.0f));
		mCollisionBox->InitBoxExtent(FVector(780.0f, 820.0f, 1050.0f));
	}
	if (IsValid(mSteamInput))
	{
		// Single centered SH Steam intake: Blender (0.00, -8.20, 1.75) m -> UE (0, +820, 175) cm
		mSteamInput->SetRelativeLocation(FVector(0.0f, 820.0f, 175.0f));
		mSteamInput->SetRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
	}
	if (IsValid(mCondensateOutput))
	{
		mCondensateOutput->SetRelativeLocation(FVector(0.0f, -820.0f, 175.0f));
		mCondensateOutput->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	}
	if (IsValid(mPowerConnection))
	{
		mPowerConnection->SetRelativeLocation(FVector(600.0f, -640.0f, 1300.0f));
	}

	mClearanceData.Reset();
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(FVector(-810.0f, -830.0f, 0.0f), FVector(810.0f, 830.0f, 2340.0f));
	Clearance.RelativeTransform = FTransform::Identity;
	mClearanceData.Add(MoveTemp(Clearance));
}

void AFFBuildableCondensingAstralDynamo::ConfigureCondensingAstralCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableCondensingAstralDynamo>());
}

const TCHAR* AFFBuildableCondensingAstralDynamo::GetTurbinePlayEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_GeoThermal/Play_GeoThermal_Turbine_Loop.Play_GeoThermal_Turbine_Loop");
}

const TCHAR* AFFBuildableCondensingAstralDynamo::GetTurbineStopEventPath() const
{
	return TEXT("/Game/WwiseAudio/Events/Buildable/Factory/Generator/Generator_GeoThermal/Stop_GeoThermal_Turbine_Loop.Stop_GeoThermal_Turbine_Loop");
}
