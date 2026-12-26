#include "Buildables/FFBuildableDecor.h"

#include "FantisFactoryModule.h"
#include "FantisVisualPatcher.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "FGCharacterPlayer.h"
#include "FGPlayerController.h"
#include "FGSwatchGroup.h"
#include "Net/UnrealNetwork.h"

namespace
{
TMap<FString, TWeakObjectPtr<UStaticMesh>> GCachedDecorMeshesByPath;

UStaticMesh* LoadAndKeepDecorMesh(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (TWeakObjectPtr<UStaticMesh>* Found = GCachedDecorMeshesByPath.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFBuildableDecor: Failed to load mesh '%s'."), AssetPath);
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
	GCachedDecorMeshesByPath.Add(Key, Loaded);
	return Loaded;
}

void AddClearanceBox(TArray<FFGClearanceData>& ClearanceList, const FVector& MinCm, const FVector& MaxCm)
{
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(MinCm, MaxCm);
	Clearance.RelativeTransform = FTransform::Identity;
	ClearanceList.Add(MoveTemp(Clearance));
}
} // namespace

// ---------------------------------------------------------------------------
// Holograms
// ---------------------------------------------------------------------------

AFFWallTorchHologram::AFFWallTorchHologram()
{
	mSnapAxis = EAxis::X;
	mCanSnapToWalls = true;
	mCanSnapToAngularWalls = true;
	mCanSnapToFoundationSide = true;
	mCanSnapToFoundationFloor = false;
	mCanSnapToFoundationCeiling = false;
	mIsWallRotationAllowed = false;
	mPillarSnappingMode = EPillarSnappingMode::PSM_KeepUpright;
	mBeamSnappingMode = EBeamSnappingMode::BSM_KeepUpright;
	mWallSnapOffset = FVector::ZeroVector;
}

AFFDecorFloorHologram::AFFDecorFloorHologram()
{
	mCanSnapToFoundationFloor = true;
	mCanSnapToWalls = false;
	mCanSnapToAngularWalls = false;
	mCanSnapToFoundationSide = false;
	mCanSnapToFoundationCeiling = false;
	mAllowGranularRotation = true;
	mRotationStep = 15;
}

// ---------------------------------------------------------------------------
// AFFBuildableTorchBase & Concrete Torch/Brazier Subclasses
// ---------------------------------------------------------------------------

AFFBuildableTorchBase::AFFBuildableTorchBase()
{
	mHologramClass = AFFWallTorchHologram::StaticClass();
	mIsUseable = true;
	mInteractWidgetSoftClass = nullptr;
	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	mBodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TorchBodyMesh"));
	mBodyMesh->SetupAttachment(RootComponent);
	mBodyMesh->SetMobility(EComponentMobility::Stationary);
	mBodyMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mFlameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TorchFlameMesh"));
	mFlameMesh->SetupAttachment(mBodyMesh);
	mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
	mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
	mFlameMesh->SetMobility(EComponentMobility::Movable);
	mFlameMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	mFlameMesh->SetGenerateOverlapEvents(false);
	mFlameMesh->SetCastShadow(false);

	mTorchLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("TorchPointLight"));
	mTorchLight->SetupAttachment(mBodyMesh);
	mTorchLight->SetRelativeLocation(mFlameOffsetCm + FVector(0.0f, 0.0f, 18.0f));
	mTorchLight->SetMobility(EComponentMobility::Movable);
	mTorchLight->SetIntensityUnits(ELightUnits::Candelas);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetSourceRadius(12.0f);
	mTorchLight->SetSoftSourceRadius(18.0f);
	mTorchLight->SetLightColor(FLinearColor(1.0f, 0.56f, 0.22f), true);
	mTorchLight->bUseInverseSquaredFalloff = true;
	mTorchLight->SetCastShadows(false);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("TorchFallbackCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
}

void AFFBuildableTorchBase::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFBuildableTorchBase, mIsLit);
}

void AFFBuildableTorchBase::ConfigureCDOVisualsFor(AFFBuildableTorchBase* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepDecorMesh(TargetCDO->mBodyMeshAssetPath);
	if (IsValid(BodyMesh) && IsValid(TargetCDO->mBodyMesh))
	{
		TargetCDO->mBodyMesh->SetStaticMesh(BodyMesh);
	}
	UStaticMesh* FlameMesh = nullptr;
	if (!IsRunningDedicatedServer())
	{
		FlameMesh = LoadAndKeepDecorMesh(TargetCDO->mFlameMeshAssetPath);
		if (IsValid(FlameMesh) && IsValid(TargetCDO->mFlameMesh))
		{
			TargetCDO->mFlameMesh->SetStaticMesh(FlameMesh);
		}
	}
	else if (IsValid(TargetCDO->mTorchLight))
	{
		TargetCDO->mTorchLight->SetVisibility(false, false);
		TargetCDO->mTorchLight->SetIntensity(0.0f);
	}
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO torch visuals (Body=%s, Flame=%s)."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(BodyMesh) ? *BodyMesh->GetName() : TEXT("None"),
		IsValid(FlameMesh) ? *FlameMesh->GetName() : TEXT("None"));
}

void AFFBuildableTorchBase::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableWallTorch>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableStandingBrazier>());
}

void AFFBuildableTorchBase::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* BodyMesh = LoadAndKeepDecorMesh(mBodyMeshAssetPath);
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

	if (!IsRunningDedicatedServer())
	{
		const bool bHasFlame = (mFlameMeshAssetPath != nullptr && mFlameScale > KINDA_SMALL_NUMBER);
		if (IsValid(mFlameMesh))
		{
			if (bHasFlame)
			{
				UStaticMesh* FlameMesh = LoadAndKeepDecorMesh(mFlameMeshAssetPath);
				mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
				mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
				if (IsValid(FlameMesh) && mFlameMesh->GetStaticMesh() != FlameMesh)
				{
					mFlameMesh->SetStaticMesh(FlameMesh);
					mFlameMesh->EmptyOverrideMaterials();
				}
			}
			else
			{
				// Keep a non-singular unit scale and permanently hide unused flame mesh components.
				mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
				mFlameMesh->SetRelativeScale3D(FVector(1.0f));
				mFlameMesh->SetStaticMesh(nullptr);
				mFlameMesh->SetVisibility(false, false);
				mFlameMesh->SetHiddenInGame(true, false);
			}
		}
		if (IsValid(mTorchLight))
		{
			const FVector LightLoc = mHasExplicitLightOffset
				? mLightOffsetCm
				: (mFlameOffsetCm + FVector(0.0f, 0.0f, 18.0f * mFlameScale));
			mTorchLight->SetRelativeLocation(LightLoc);
			mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
		}
		ApplyLitState();
	}
	else if (IsValid(mTorchLight))
	{
		mTorchLight->SetVisibility(false, false);
		mTorchLight->SetIntensity(0.0f);
	}
}

void AFFBuildableTorchBase::ApplyLitState()
{
	if (IsRunningDedicatedServer())
	{
		return;
	}
	const bool bShowFlame = mIsLit && (mFlameMeshAssetPath != nullptr && mFlameScale > KINDA_SMALL_NUMBER);
	if (IsValid(mFlameMesh))
	{
		mFlameMesh->SetVisibility(bShowFlame, false);
		mFlameMesh->SetHiddenInGame(!bShowFlame, false);
	}
	if (IsValid(mTorchLight))
	{
		mTorchLight->SetVisibility(mIsLit, false);
		mTorchLight->SetIntensity(mIsLit ? mBaseLightIntensity : 0.0f);
	}
}

void AFFBuildableTorchBase::OnRep_IsLit()
{
	ApplyLitState();
}

void AFFBuildableTorchBase::PostLoadGame_Implementation(int32 saveVersion, int32 gameVersion)
{
	Super::PostLoadGame_Implementation(saveVersion, gameVersion);
	ApplyLitState();
}

void AFFBuildableTorchBase::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableTorchBase::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableTorchBase::BeginPlay()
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

	const FVector Loc = GetActorLocation();
	mFlickerPhase = static_cast<float>(FMath::Fmod(FMath::Abs(Loc.X * 0.013f + Loc.Y * 0.029f + Loc.Z * 0.007f), UE_TWO_PI));

	if (IsRunningDedicatedServer())
	{
		PrimaryActorTick.bCanEverTick = false;
		SetActorTickEnabled(false);
	}
}

void AFFBuildableTorchBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

#if !UE_SERVER
	if (!mIsLit || IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	if (FFantisVisualPatcher::IsPhotosensitiveModeEnabled())
	{
		if (IsValid(mTorchLight))
		{
			mTorchLight->SetIntensity(mBaseLightIntensity);
		}
		if (mFlameScale > KINDA_SMALL_NUMBER && IsValid(mFlameMesh))
		{
			mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
		}
		return;
	}
	const float T = (GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f) + mFlickerPhase;
	const float WaveA = FMath::Sin(T * 7.3f) * 0.06f;
	const float WaveB = FMath::Sin(T * 13.7f + 1.4f) * 0.04f;
	const float WaveC = FMath::Cos(T * 3.1f) * 0.03f;
	const float Mult = FMath::Clamp(1.0f + WaveA + WaveB + WaveC, 0.86f, 1.14f);

	if (IsValid(mTorchLight))
	{
		mTorchLight->SetIntensity(mBaseLightIntensity * Mult);
	}
	if (mFlameScale > KINDA_SMALL_NUMBER && IsValid(mFlameMesh))
	{
		const float ZScale = mFlameScale * (0.94f + 0.14f * ((Mult - 0.86f) / 0.28f));
		const float XYScale = mFlameScale * (0.97f + 0.06f * (1.0f - (Mult - 0.86f) / 0.28f));
		mFlameMesh->SetRelativeScale3D(FVector(XYScale, XYScale, ZScale));
	}
#endif
}

void AFFBuildableTorchBase::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	(void)byCharacter;
	(void)state;
	if (HasAuthority())
	{
		FlushNetDormancy();
		mIsLit = !mIsLit;
		ApplyLitState();
		ForceNetUpdate();
	}
}

FText AFFBuildableTorchBase::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
	const FString Desc = mIsLit
		? FString::Printf(TEXT("Press [%s] to Snuff %s"), *KeyText.ToString(), mTorchLabel)
		: FString::Printf(TEXT("Press [%s] to Relight %s"), *KeyText.ToString(), mTorchLabel);
	return FText::FromString(Desc);
}

AFFBuildableWallTorch::AFFBuildableWallTorch()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_WallTorch_Name", "Wrought-Iron Wall Torch");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_WallTorch_Desc",
		"Forged wrought-iron wall sconce burning resinous pine-pitch coals with warm flickering candlelight. No power conduits required. Press [E] to snuff or relight.");

	mHologramClass = AFFWallTorchHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_WallTorch.SM_FF_WallTorch");
	mTorchLabel = TEXT("Wall Torch");
	mFlameOffsetCm = FVector(38.0f, 0.0f, 24.0f);
	mFlameScale = 1.05f;
	mBaseLightIntensity = 52.0f;
	mLightAttenuationRadius = 1350.0f;
	mFallbackBoxCenterCm = FVector(24.0f, 0.0f, 4.0f);
	mFallbackBoxExtentCm = FVector(24.0f, 14.0f, 36.0f);

	mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
	mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
	mTorchLight->SetRelativeLocation(mFlameOffsetCm + FVector(0.0f, 0.0f, 18.0f * mFlameScale));
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);

	mClearanceData.Empty();
	AddClearanceBox(mClearanceData, FVector(0.0f, -18.0f, -35.0f), FVector(55.0f, 18.0f, 58.0f));
}

AFFBuildableStandingBrazier::AFFBuildableStandingBrazier()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_StandingBrazier_Name", "Standing Iron Brazier");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_StandingBrazier_Desc",
		"Stepped carved-stone pedestal and forged-iron tripod fire bowl casting a wide hearth glow across workshop courtyards and halls. Press [E] to snuff or relight.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_StandingBrazier.SM_FF_StandingBrazier");
	mTorchLabel = TEXT("Standing Brazier");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 136.0f);
	mFlameScale = 2.1f;
	mBaseLightIntensity = 96.0f;
	mLightAttenuationRadius = 2200.0f;
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 72.0f);
	mFallbackBoxExtentCm = FVector(49.0f, 49.0f, 72.0f);

	mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
	mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
	mTorchLight->SetRelativeLocation(mFlameOffsetCm + FVector(0.0f, 0.0f, 18.0f * mFlameScale));
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);

	mClearanceData.Empty();
	AddClearanceBox(mClearanceData, FVector(-54.0f, -54.0f, 0.0f), FVector(54.0f, 54.0f, 195.0f));
}

// ---------------------------------------------------------------------------
// AFFBuildableDecorProp & Courtyard Decor Subclasses
// ---------------------------------------------------------------------------

AFFBuildableDecorProp::AFFBuildableDecorProp()
{
	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mIsUseable = false;
	mAllowColoring = true;
	mAllowPatterning = false;
	mShouldApplyCustomizationData = true;
	mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();
	mCanContainLightweightInstances = false;
	mManagedByLightweightBuildableSubsystem = false;

	PrimaryActorTick.bCanEverTick = false;
	PrimaryActorTick.bStartWithTickEnabled = false;

	mPropMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DecorPropMesh"));
	mPropMesh->SetupAttachment(RootComponent);
	mPropMesh->SetMobility(EComponentMobility::Stationary);
	mPropMesh->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	mCollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("DecorFallbackCollision"));
	mCollisionBox->SetupAttachment(RootComponent);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	mCollisionBox->SetMobility(EComponentMobility::Static);
	mCollisionBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
}

void AFFBuildableDecorProp::ConfigureCDOVisualsFor(AFFBuildableDecorProp* TargetCDO)
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsValid(TargetCDO))
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepDecorMesh(TargetCDO->mPropMeshAssetPath);
	if (IsValid(Mesh) && IsValid(TargetCDO->mPropMesh))
	{
		TargetCDO->mPropMesh->SetStaticMesh(Mesh);
	}
	UE_LOG(LogFantisFactory, Log, TEXT("%s: Configured CDO decor mesh (%s)."),
		*TargetCDO->GetClass()->GetName(),
		IsValid(Mesh) ? *Mesh->GetName() : TEXT("None"));
}

void AFFBuildableDecorProp::ConfigureCDOVisuals()
{
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildableArrivalVesselDecor>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropHayBale>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropOakKegs>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropGuildBanner>());
	ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropCrateStack>());
}

void AFFBuildableDecorProp::SetDecorUseable(bool bUseable)
{
	mIsUseable = bUseable;
	mInteractWidgetSoftClass = nullptr;
}

void AFFBuildableDecorProp::ApplyCachedVisualMeshes()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}
	UStaticMesh* Mesh = LoadAndKeepDecorMesh(mPropMeshAssetPath);
	if (IsValid(mPropMesh) && IsValid(Mesh))
	{
		if (mPropMesh->GetStaticMesh() != Mesh)
		{
			mPropMesh->SetStaticMesh(Mesh);
			if (!IsRunningDedicatedServer())
			{
				mPropMesh->EmptyOverrideMaterials();
			}
		}
		if (!IsRunningDedicatedServer())
		{
			mPropMesh->SetVisibility(true, false);
			mPropMesh->SetHiddenInGame(false, false);
		}
		if (IsValid(mCollisionBox))
		{
			mCollisionBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
}

void AFFBuildableDecorProp::PostInitProperties()
{
	Super::PostInitProperties();
	if (!HasAnyFlags(RF_ClassDefaultObject))
	{
		ApplyCachedVisualMeshes();
	}
}

void AFFBuildableDecorProp::OnConstruction(const FTransform& Transform)
{
	ApplyCachedVisualMeshes();
	Super::OnConstruction(Transform);
}

void AFFBuildableDecorProp::BeginPlay()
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

AFFBuildableArrivalVesselDecor::AFFBuildableArrivalVesselDecor()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_ArrivalVesselDecor_Name", "Arrival Vessel Monument");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_ArrivalVesselDecor_Desc",
		"Commemorative Guild Monument mounting Master Aldric's timber-and-iron arrival capsule atop an octagonal dressed-stone memorial plinth with brass dedication plaque.");

	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_ArrivalVessel_Monument.SM_FF_ArrivalVessel_Monument");
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 220.0f);
	mFallbackBoxExtentCm = FVector(220.0f, 220.0f, 220.0f);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	AddClearanceBox(mClearanceData, FVector(-245.0f, -255.0f, 0.0f), FVector(245.0f, 255.0f, 495.0f));
}

AFFBuildablePropHayBale::AFFBuildablePropHayBale()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropHayBale_Name", "Thatched Straw Bale Stack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropHayBale_Desc",
		"Three rustic leather-lashed straw bales stacked on a slatted oak farm pallet for stables, timber yards, and frontier outposts.");

	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_HayBale.SM_FF_Prop_HayBale");
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 64.0f);
	mFallbackBoxExtentCm = FVector(89.0f, 68.0f, 64.0f);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	AddClearanceBox(mClearanceData, FVector(-94.0f, -72.0f, 0.0f), FVector(94.0f, 72.0f, 134.0f));
}

AFFBuildablePropOakKegs::AFFBuildablePropOakKegs()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropOakKegs_Name", "Guild Stillage & Oak Kegs");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropOakKegs_Desc",
		"Timber stillage rack holding iron-banded mahogany and oak reagent casks with cast brass tap spigots.");

	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_OakKegs.SM_FF_Prop_OakKegs");
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 72.0f);
	mFallbackBoxExtentCm = FVector(98.0f, 52.0f, 72.0f);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	AddClearanceBox(mClearanceData, FVector(-104.0f, -58.0f, 0.0f), FVector(104.0f, 58.0f, 150.0f));
}

AFFBuildablePropGuildBanner::AFFBuildablePropGuildBanner()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropGuildBanner_Name", "Guild Heraldic Banner");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropGuildBanner_Desc",
		"Tall fluted wrought-iron standard mounted on dressed ashlar stone, flying the golden-crested swallowtail banner of the Artificer's Guild.");

	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_GuildBanner.SM_FF_Prop_GuildBanner");
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 192.0f);
	mFallbackBoxExtentCm = FVector(46.0f, 66.0f, 192.0f);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	AddClearanceBox(mClearanceData, FVector(-50.0f, -74.0f, 0.0f), FVector(50.0f, 74.0f, 396.0f));
}

AFFBuildablePropCrateStack::AFFBuildablePropCrateStack()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropCrateStack_Name", "Supply Crates & Grain Sacks");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropCrateStack_Desc",
		"Workshop freight cluster of cross-braced timber shipping crates, a brass-clasped strongbox, and tied canvas grain sacks.");

	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_CrateStack.SM_FF_Prop_CrateStack");
	mFallbackBoxCenterCm = FVector(0.0f, 0.0f, 68.0f);
	mFallbackBoxExtentCm = FVector(98.0f, 69.0f, 68.0f);
	mCollisionBox->SetRelativeLocation(mFallbackBoxCenterCm);
	mCollisionBox->InitBoxExtent(mFallbackBoxExtentCm);
	AddClearanceBox(mClearanceData, FVector(-104.0f, -74.0f, 0.0f), FVector(104.0f, 74.0f, 142.0f));
}
