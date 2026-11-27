#include "FantisVisualPatcher.h"

#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"

#if !UE_SERVER
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableConveyorBelt.h"
#include "Buildables/FGBuildableConveyorLift.h"
#include "Buildables/FGBuildableFactory.h"
#include "Buildables/FGBuildablePole.h"
#include "Buildables/FGBuildableSpaceElevator.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/InheritableComponentHandler.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Equipment/FGBuildGun.h"
#include "FGBackgroundThread.h"
#include "FGColoredInstanceMeshProxy.h"
#include "FGDecorationTemplate.h"
#include "FGFactoryLegsComponent.h"
#include "FGFactorySettings.h"
#include "FGGamePhase.h"
#include "FGGamePhaseManager.h"
#include "FGLadderComponent.h"
#include "FGPortableMiner.h"
#include "FGProductionIndicatorInstanceComponent.h"
#include "FGVertexAnimatedMeshComponent.h"
#include "InstanceData.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "Resources/FGItemDescriptor.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectHash.h"
#include "UObject/UnrealType.h"
#endif

struct FFantisResolvedOverride
{
	FName Id;
	FString PrimaryVanillaMeshName;
	TArray<FString> HideVanillaMeshNames;
	TWeakObjectPtr<UStaticMesh> ReplacementMesh;
	TWeakObjectPtr<UStaticMesh> HiddenVfxProxyMesh;
	bool bBlockVanillaColoring = true;
	bool bPatchConveyorBeltSplineMesh = false;
	bool bOverrideProductionIndicatorTransform = false;
	FVector ProductionIndicatorRelativeLocation = FVector::ZeroVector;
	FRotator ProductionIndicatorRelativeRotation = FRotator::ZeroRotator;
	bool bRelocateChimneyVfx = false;
	FVector ChimneyVfxVatLocalLocation = FVector::ZeroVector;
	FVector ChimneyVfxActorLocation = FVector::ZeroVector;
	bool bDisableVatVfx = false;
	TArray<FString> HideVanillaSkeletalMeshNames;
	bool bPatchConveyorLiftMeshes = false;
	TWeakObjectPtr<UStaticMesh> LiftBottomMesh;
	TWeakObjectPtr<UStaticMesh> LiftMidMesh;
	TWeakObjectPtr<UStaticMesh> LiftHalfMidMesh;
	TWeakObjectPtr<UStaticMesh> LiftTopMesh;
	TWeakObjectPtr<UStaticMesh> LiftBellowMesh;
	TWeakObjectPtr<UStaticMesh> LiftShelfMesh;
	bool bHideOtherVanillaStaticMeshes = false;
	bool bPatchTradingPostStages = false;
	bool bUseActorChimneyForVatLocal = false;
	TWeakObjectPtr<UStaticMesh> ReplacementLegMesh;
	TWeakObjectPtr<UStaticMesh> ReplacementFootMesh;
	bool bVerifyLadderOverlap = false;
	TMap<FString, TWeakObjectPtr<UStaticMesh>> SecondaryMeshReplacements;
};

namespace
{
bool MatchesNameList(const FString& CandidateName, const TArray<FString>& Names)
{
	for (const FString& Name : Names)
	{
		if (CandidateName.Equals(Name, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool ShouldHideMeshName(const FString& MeshName, const FFantisResolvedOverride& Resolved)
{
	return MatchesNameList(MeshName, Resolved.HideVanillaMeshNames);
}

#if !UE_SERVER
TSet<FName> GAppliedOverrideIds;
TMap<TWeakObjectPtr<UClass>, FFantisResolvedOverride> GRuntimeOverridesByClass;
FDelegateHandle GBuildableBeginPlayHandle;
FDelegateHandle GStartProductionEffectsHandle;
FDelegateHandle GBuildGunBeginPlayHandle;
FDelegateHandle GBuildGunEquipHandle;
FDelegateHandle GPortableMinerBeginPlayHandle;
FDelegateHandle GGamePhaseBeginPlayHandle;
FDelegateHandle GGamePhaseUpdateHandle;
FDelegateHandle GGamePhaseOnRepHandle;
TWeakObjectPtr<UStaticMesh> GCachedArchitectsStaffMesh;
TWeakObjectPtr<UStaticMesh> GCachedHandDredgeRigMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase1Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase2Mesh;
bool GbHooksInstalled = false;
bool GbAppliedFoundationMaterial = false;
bool GbAppliedWallMaterial = false;
bool GbAppliedDressedStoneFoundationMaterial = false;
bool GbAppliedDressedStoneWallMaterial = false;
bool GbAppliedFactoryLegsSettings = false;
bool GbAppliedEquipmentCaches = false;
bool GbAppliedSpirePhaseCaches = false;

bool HideAndClearWireSkelComponent(USkeletalMeshComponent* SkelComp)
{
	if (!IsValid(SkelComp))
	{
		return false;
	}
	const bool bHadAssetOrVisible = (SkelComp->GetSkeletalMeshAsset() != nullptr)
		|| SkelComp->IsVisible()
		|| !SkelComp->bHiddenInGame
		|| SkelComp->CastShadow;
	SkelComp->SetSkeletalMesh(nullptr);
	SkelComp->SetVisibility(false, true);
	SkelComp->SetHiddenInGame(true, true);
	SkelComp->SetCastShadow(false);
	SkelComp->bCastDynamicShadow = false;
	SkelComp->bCastStaticShadow = false;
	if (!SkelComp->IsTemplate())
	{
		SkelComp->DestroyComponent();
	}
	return bHadAssetOrVisible;
}

bool SuppressVatWireMesh(UStaticMeshComponent* SMC)
{
	if (!IsValid(SMC))
	{
		return false;
	}

	bool bModified = false;
	UClass* CompClass = SMC->GetClass();

	for (const TCHAR* ObjPropName : { TEXT("mWireMesh"), TEXT("mAnimationAsset") })
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(CompClass, ObjPropName))
		{
			if (ObjProp->GetObjectPropertyValue_InContainer(SMC) != nullptr)
			{
				ObjProp->SetObjectPropertyValue_InContainer(SMC, nullptr);
				bModified = true;
			}
		}
	}

	for (const TCHAR* BoolPropName : { TEXT("bHasWire"), TEXT("bNeedsSimulationForWires") })
	{
		if (FBoolProperty* BoolProp = FindFProperty<FBoolProperty>(CompClass, BoolPropName))
		{
			if (BoolProp->GetPropertyValue_InContainer(SMC))
			{
				BoolProp->SetPropertyValue_InContainer(SMC, false);
				bModified = true;
			}
		}
	}

	if (FObjectProperty* SpawnedWireProp = FindFProperty<FObjectProperty>(CompClass, TEXT("mSpawnedWireMeshComponent")))
	{
		if (USkeletalMeshComponent* WireComp = Cast<USkeletalMeshComponent>(SpawnedWireProp->GetObjectPropertyValue_InContainer(SMC)))
		{
			HideAndClearWireSkelComponent(WireComp);
			SpawnedWireProp->SetObjectPropertyValue_InContainer(SMC, nullptr);
			bModified = true;
		}
	}

	const TArray<USceneComponent*> AttachChildren = SMC->GetAttachChildren();
	for (USceneComponent* Child : AttachChildren)
	{
		if (USkeletalMeshComponent* ChildSkel = Cast<USkeletalMeshComponent>(Child))
		{
			if (HideAndClearWireSkelComponent(ChildSkel))
			{
				bModified = true;
			}
		}
	}

	return bModified;
}
#endif
} // namespace

const TArray<FFantisVisualOverride>& FFantisVisualPatcher::GetOverrides()
{
	static const TArray<FFantisVisualOverride> Overrides = {
		{
			FName(TEXT("Stage0_StoneBloomery")),
			TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C"),
			TEXT("SmelterMk1_static"),
			{ TEXT("SM_VAT_Smelter_01") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery.SM_FF_StoneBloomery"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512"),
			true,
			false,
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets"),
			true,
			true,
			FVector(-125.0, -238.0, 245.0),
			FRotator::ZeroRotator,
			true,
			FVector(0.0, 20.0, 820.0),
			FVector(0.0, -50.0, 825.0),
		},
		{
			FName(TEXT("Stage0_WoodRollerBeltMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Build_ConveyorBeltMk1.Build_ConveyorBeltMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Desc_ConveyorBeltMk1.Desc_ConveyorBeltMk1_C"),
			TEXT("SM_ConveyorBelt_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodRollerBelt_Mk1.SM_FF_WoodRollerBelt_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_256.T_Icon_WoodRollerBelt_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
			true,
			true,
			{},
		},
		{
			FName(TEXT("Stage0_WoodConveyorPole")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPole/Build_ConveyorPole.Build_ConveyorPole_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPole/Desc_ConveyorPole.Desc_ConveyorPole_C"),
			TEXT("SM_ConveyorPole_02"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_02.SM_FF_WoodConveyorPole_02"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodConveyorPole_256.T_Icon_WoodConveyorPole_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodConveyorPole_512.T_Icon_WoodConveyorPole_512"),
			true,
			false,
			{
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_01.SM_FF_WoodConveyorPole_01"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_02.SM_FF_WoodConveyorPole_02"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_03.SM_FF_WoodConveyorPole_03"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_04.SM_FF_WoodConveyorPole_04"),
			},
		},
		{
			FName(TEXT("Stage0_TimberSawmill")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Desc_ConstructorMk1.Desc_ConstructorMk1_C"),
			TEXT("ConstructorMk1_static"),
			{ TEXT("SM_VAT_Constructor_MK1") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSawmill.SM_FF_TimberSawmill"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_256.T_Icon_TimberSawmill_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSawmill_512.T_Icon_TimberSawmill_512"),
			true,
			false,
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets"),
			true,
			true,
			FVector(-225.0, -365.0, 455.0),
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			true,
		},
		{
			FName(TEXT("Stage0_HearthBurner")),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Desc_GeneratorBiomass_Automated.Desc_GeneratorBiomass_Automated_C"),
			TEXT("GeneratorBiomass_static"),
			{ TEXT("SM_VA_GeneratorBiomass") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HearthBurner.SM_FF_HearthBurner"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_256.T_Icon_HearthBurner_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HearthBurner_512.T_Icon_HearthBurner_512"),
			true,
			false,
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets"),
			true,
			true,
			FVector(-195.0, 255.0, 365.0),
			FRotator::ZeroRotator,
			true,
			FVector(0.0, 0.0, 635.0),
			FVector(0.0, 0.0, 635.0),
		},
		{
			FName(TEXT("Stage0_TimberPowerPostMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Build_PowerPoleMk1.Build_PowerPoleMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Desc_PowerPoleMk1.Desc_PowerPoleMk1_C"),
			TEXT("SM_PowerPole_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberPowerPost_Mk1.SM_FF_TimberPowerPost_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_256.T_Icon_TimberPowerPost_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_512.T_Icon_TimberPowerPost_Mk1_512"),
			true,
		},
		{
			FName(TEXT("Stage0_TimberAugerMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Build_MinerMk1.Build_MinerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Desc_MinerMk1.Desc_MinerMk1_C"),
			TEXT("MinerMk1_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberAuger_Mk1.SM_FF_TimberAuger_Mk1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_256.T_Icon_TimberAuger_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberAuger_Mk1_512.T_Icon_TimberAuger_Mk1_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_MinerMk1") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
		},
		{
			FName(TEXT("Stage0_TimberStorageChest")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Desc_StorageContainerMk1.Desc_StorageContainerMk1_C"),
			TEXT("StorageContainerMk1_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberStorageChest.SM_FF_TimberStorageChest"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_256.T_Icon_TimberStorageChest_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_TimberSplitter")),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Desc_ConveyorAttachmentSplitter.Desc_ConveyorAttachmentSplitter_C"),
			TEXT("SM_Splitter_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSplitter.SM_FF_TimberSplitter"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_256.T_Icon_TimberSplitter_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberSplitter_512.T_Icon_TimberSplitter_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_TimberMerger")),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Merger/Build_ConveyorAttachmentMerger.Build_ConveyorAttachmentMerger_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Merger/Desc_ConveyorAttachmentMerger.Desc_ConveyorAttachmentMerger_C"),
			TEXT("SM_Merger_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberMerger.SM_FF_TimberMerger"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberMerger_256.T_Icon_TimberMerger_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberMerger_512.T_Icon_TimberMerger_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_WoodConveyorLiftMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Build_ConveyorLiftMk1.Build_ConveyorLiftMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Desc_ConveyorLiftMk1.Desc_ConveyorLiftMk1_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bottom.SM_FF_WoodLift_Bottom"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodLift_Mk1_256.T_Icon_WoodLift_Mk1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodLift_Mk1_512.T_Icon_WoodLift_Mk1_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			true,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bottom.SM_FF_WoodLift_Bottom"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Mid.SM_FF_WoodLift_Mid"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_HalfMid.SM_FF_WoodLift_HalfMid"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Top.SM_FF_WoodLift_Top"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bellow.SM_FF_WoodLift_Bellow"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Shelf.SM_FF_WoodLift_Shelf"),
		},
		{
			FName(TEXT("Stage0_StoneWorkbench")),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBench.Build_WorkBench_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Desc_WorkBench.Desc_WorkBench_C"),
			TEXT("Workbench_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneWorkbench.SM_FF_StoneWorkbench"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneWorkbench_256.T_Icon_StoneWorkbench_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_StoneWorkbench_512.T_Icon_StoneWorkbench_512"),
			true,
		},
		{
			FName(TEXT("Stage0_TimberWorkshop")),
			TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Desc_Workshop.Desc_Workshop_C"),
			TEXT("SM_WorkShop"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberWorkshop.SM_FF_TimberWorkshop"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_ScholarsStudy")),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Build_Mam.Build_Mam_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Desc_Mam.Desc_Mam_C"),
			TEXT("SM_Mam_02"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ScholarsStudy.SM_FF_ScholarsStudy"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_256.T_Icon_ScholarsStudy_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_ScholarsStudy_512.T_Icon_ScholarsStudy_512"),
			true,
			false,
			{},
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_WoodenLookoutTower")),
			TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Build_LookoutTower.Build_LookoutTower_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Desc_LookoutTower.Desc_LookoutTower_C"),
			TEXT("SM_LookOutTower_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodenLookoutTower.SM_FF_WoodenLookoutTower"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodenLookoutTower_256.T_Icon_WoodenLookoutTower_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_WoodenLookoutTower_512.T_Icon_WoodenLookoutTower_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
			true,
		},
		{
			FName(TEXT("Stage0_TheKeepHUB")),
			TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Build_TradingPost.Build_TradingPost_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Desc_TradingPost.Desc_TradingPost_C"),
			TEXT("SM_Hub_Stg_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB.SM_FF_TheKeep_HUB"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_256.T_Icon_TheKeep_HUB_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_TheKeep_HUB_512.T_Icon_TheKeep_HUB_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_Tradingpost") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			true,
			true,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"),
		},
		{
			FName(TEXT("Stage0_HubWorkbench")),
			TEXT("/Game/FactoryGame/Buildable/Factory/WorkBench/Build_WorkBenchIntegrated.Build_WorkBenchIntegrated_C"),
			FString(),
			TEXT("WorkbenchIntegrated_static_LOD0"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubWorkbench.SM_FF_HubWorkbench"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_HubHearthBurner")),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorIntegratedBiomass.Build_GeneratorIntegratedBiomass_C"),
			FString(),
			TEXT("HubBiomass_static_LOD0"),
			{ TEXT("SM_VA_GeneratorBiomass") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubHearthBurner.SM_FF_HubHearthBurner"),
			FString(),
			FString(),
			true,
			false,
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets"),
			true,
			true,
			FVector(120.0, -145.0, 255.0),
			FRotator::ZeroRotator,
			true,
			FVector::ZeroVector,
			FVector(0.0, 0.0, 415.0),
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			true,
		},
		{
			FName(TEXT("Stage0_HubStorageBox")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageIntegrated.Build_StorageIntegrated_C"),
			FString(),
			TEXT("StoragePlayer_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_PersonalStorageBox")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StoragePlayer.Build_StoragePlayer_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Desc_StoragePlayer.Desc_StoragePlayer_C"),
			TEXT("StoragePlayer_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HubStorageBox_256.T_Icon_HubStorageBox_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_HubStorageBox_512.T_Icon_HubStorageBox_512"),
			true,
		},
		{
			FName(TEXT("Stage0_HubTerminal")),
			TEXT("/Game/FactoryGame/Buildable/Factory/HubTerminal/Build_HubTerminal.Build_HubTerminal_C"),
			FString(),
			TEXT("HubTerminalStage1and2_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubTerminal.SM_FF_HubTerminal"),
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage0_SpireOfAscensionPhase1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/Build_SpaceElevator.Build_SpaceElevator_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/Desc_SpaceElevator.Desc_SpaceElevator_C"),
			TEXT("SpaceElevator"),
			{
				TEXT("SM_SpaceElevator_MidPart_01"),
				TEXT("SM_SpaceElevator_MidPart_02"),
				TEXT("SpaceElevator_Elevator_LOD0_static"),
				TEXT("SpaceElevator_UpperLine_LOD0_static"),
				TEXT("InputFogPlane"),
			},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireOfAscension_Phase1.SM_FF_SpireOfAscension_Phase1"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_256.T_Icon_SpireOfAscension_Phase1_256"),
			TEXT("/FantisFactory/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_512.T_Icon_SpireOfAscension_Phase1_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_SpaceElevatorArm_01") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireLeg.SM_FF_SpireLeg"),
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireFoot.SM_FF_SpireFoot"),
		},
		{
			FName(TEXT("Stage2_IronRollerBeltMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Build_ConveyorBeltMk2.Build_ConveyorBeltMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Desc_ConveyorBeltMk2.Desc_ConveyorBeltMk2_C"),
			TEXT("SM_ConveyorBelt_Mk2"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronRollerBelt_Mk2.SM_FF_IronRollerBelt_Mk2"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_256.T_Icon_IronRollerBelt_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_512.T_Icon_IronRollerBelt_Mk2_512"),
			true,
			true,
		},
		{
			FName(TEXT("Stage2_IronConveyorPoleStackable")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Build_ConveyorPoleStackable.Build_ConveyorPoleStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Desc_ConveyorPoleStackable.Desc_ConveyorPoleStackable_C"),
			TEXT("ConveyorPoleMulti_01_static"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronConveyorPole_Stackable.SM_FF_IronConveyorPole_Stackable"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_256.T_Icon_IronConveyorPole_Stackable_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_512.T_Icon_IronConveyorPole_Stackable_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_IronConveyorLiftMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Build_ConveyorLiftMk2.Build_ConveyorLiftMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk2/Desc_ConveyorLiftMk2.Desc_ConveyorLiftMk2_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bottom.SM_FF_IronLift_Bottom"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronLift_Mk2_256.T_Icon_IronLift_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_IronLift_Mk2_512.T_Icon_IronLift_Mk2_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			true,
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bottom.SM_FF_IronLift_Bottom"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Mid.SM_FF_IronLift_Mid"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_HalfMid.SM_FF_IronLift_HalfMid"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Top.SM_FF_IronLift_Top"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Bellow.SM_FF_IronLift_Bellow"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronLift_Shelf.SM_FF_IronLift_Shelf"),
		},
		{
			FName(TEXT("Stage2_StonePowerPostMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk2/Build_PowerPoleMk2.Build_PowerPoleMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk2/Desc_PowerPoleMk2.Desc_PowerPoleMk2_C"),
			TEXT("SM_PowerPole_Mk2"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_StonePowerPost_Mk2.SM_FF_StonePowerPost_Mk2"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_StonePowerPost_Mk2_256.T_Icon_StonePowerPost_Mk2_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_StonePowerPost_Mk2_512.T_Icon_StonePowerPost_Mk2_512"),
			true,
		},
		{
			FName(TEXT("Stage2_CobbleGearMason")),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Desc_AssemblerMk1.Desc_AssemblerMk1_C"),
			TEXT("AssemblerMk1_static"),
			{ TEXT("SM_Assembler_VAT") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason.SM_FF_CobbleGearMason"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_256.T_Icon_CobbleGearMason_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CobbleGearMason_512.T_Icon_CobbleGearMason_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			true,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_CatapultJumpPad")),
			TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Build_JumpPadAdjustable.Build_JumpPadAdjustable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Desc_JumpPadAdjustable.Desc_JumpPadAdjustable_C"),
			TEXT("SM_JumpPad_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CatapultJumpPad_Base.SM_FF_CatapultJumpPad_Base"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_256.T_Icon_CatapultJumpPad_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_CatapultJumpPad_512.T_Icon_CatapultJumpPad_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{},
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			false,
			{ { TEXT("SM_JumpPad_Top_01"), TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CatapultJumpPad_Deck.SM_FF_CatapultJumpPad_Deck") } },
		},
		{
			FName(TEXT("Stage2_HaystackLandingPad")),
			TEXT("/Game/FactoryGame/Buildable/Factory/LandingPad/Build_LandingPad.Build_LandingPad_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/LandingPad/Desc_LandingPad.Desc_LandingPad_C"),
			TEXT("LandingPad_static"),
			{ TEXT("LandingPad_Jelly") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_HaystackLandingPad.SM_FF_HaystackLandingPad"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_HaystackLandingPad_256.T_Icon_HaystackLandingPad_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_HaystackLandingPad_512.T_Icon_HaystackLandingPad_512"),
			true,
			false,
			{},
			FString(),
			false,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("LandingPad_skl") },
		},
		{
			FName(TEXT("Stage2_GuildTributeKiln")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Build_ResourceSink.Build_ResourceSink_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Desc_ResourceSink.Desc_ResourceSink_C"),
			TEXT("SM_ResourceSink"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_GuildTributeKiln.SM_FF_GuildTributeKiln"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_256.T_Icon_GuildTributeKiln_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildTributeKiln_512.T_Icon_GuildTributeKiln_512"),
			true,
			false,
			{},
			FString(),
			true,
			false,
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			false,
			FVector::ZeroVector,
			FVector::ZeroVector,
			false,
			{ TEXT("SK_ResourceSink") },
			false,
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			FString(),
			false,
			false,
			false,
			FString(),
			FString(),
			true,
		},
		{
			FName(TEXT("Stage2_GuildQuartermasterStall")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/Build_ResourceSinkShop.Build_ResourceSinkShop_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/Desc_ResourceSinkShop.Desc_ResourceSinkShop_C"),
			TEXT("SM_ResourceSinkShop_01"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_GuildQuartermasterStall.SM_FF_GuildQuartermasterStall"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildQuartermasterStall_256.T_Icon_GuildQuartermasterStall_256"),
			TEXT("/FantisFactory/Tier02/Icons/T_Icon_GuildQuartermasterStall_512.T_Icon_GuildQuartermasterStall_512"),
			true,
		},
	};
	return Overrides;
}

void FFantisVisualPatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || GbHooksInstalled)
	{
		return;
	}

	GBuildableBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBuildable,
		BeginPlay,
		[](auto& /*Scope*/, AFGBuildable* Self)
		{
			OnBuildableBeginPlay(Self);
		});
	GStartProductionEffectsHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStartProductionLoopEffects,
		[](AFGBuildableFactory* Self, bool bDidStartProducing)
		{
			OnFactoryProductionEffectsStarted(Self, bDidStartProducing);
		});
	GBuildGunBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		BeginPlay,
		[](AFGBuildGun* Self)
		{
			PatchBuildGunVisuals(Self);
		});
	GBuildGunEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		Equip,
		[](AFGBuildGun* Self, AFGCharacterPlayer* /*Character*/)
		{
			PatchBuildGunVisuals(Self);
		});
	GPortableMinerBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGPortableMiner,
		BeginPlay,
		[](AFGPortableMiner* Self)
		{
			OnPortableMinerBeginPlay(Self);
		});
	GGamePhaseBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGGamePhaseManager,
		BeginPlay,
		[](AFGGamePhaseManager* Self)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GGamePhaseUpdateHandle = SUBSCRIBE_METHOD_AFTER(
		AFGGamePhaseManager::UpdateCurrentGamePhase,
		[](const bool& /*bUpdated*/, AFGGamePhaseManager* Self, UFGGamePhase* /*inPhase*/, bool /*bSuppressNarrativeMessages*/)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GGamePhaseOnRepHandle = SUBSCRIBE_METHOD_AFTER(
		AFGGamePhaseManager::OnRep_CurrentGamePhase,
		[](AFGGamePhaseManager* Self)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GbHooksInstalled = true;
	UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher: Runtime buildable, equipment, Spire phase & VFX visual hooks installed."));
#endif
}

void FFantisVisualPatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GbHooksInstalled)
	{
		if (GBuildableBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, BeginPlay, GBuildableBeginPlayHandle);
			GBuildableBeginPlayHandle.Reset();
		}
		if (GStartProductionEffectsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartProductionLoopEffects, GStartProductionEffectsHandle);
			GStartProductionEffectsHandle.Reset();
		}
		if (GBuildGunBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, BeginPlay, GBuildGunBeginPlayHandle);
			GBuildGunBeginPlayHandle.Reset();
		}
		if (GBuildGunEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, Equip, GBuildGunEquipHandle);
			GBuildGunEquipHandle.Reset();
		}
		if (GPortableMinerBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGPortableMiner, BeginPlay, GPortableMinerBeginPlayHandle);
			GPortableMinerBeginPlayHandle.Reset();
		}
		if (GGamePhaseBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGGamePhaseManager, BeginPlay, GGamePhaseBeginPlayHandle);
			GGamePhaseBeginPlayHandle.Reset();
		}
		if (GGamePhaseUpdateHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::UpdateCurrentGamePhase, GGamePhaseUpdateHandle);
			GGamePhaseUpdateHandle.Reset();
		}
		if (GGamePhaseOnRepHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::OnRep_CurrentGamePhase, GGamePhaseOnRepHandle);
			GGamePhaseOnRepHandle.Reset();
		}
	}
	GbHooksInstalled = false;
	GbAppliedFoundationMaterial = false;
	GbAppliedWallMaterial = false;
	GbAppliedDressedStoneFoundationMaterial = false;
	GbAppliedDressedStoneWallMaterial = false;
	GbAppliedFactoryLegsSettings = false;
	GbAppliedEquipmentCaches = false;
	GbAppliedSpirePhaseCaches = false;
	GCachedArchitectsStaffMesh.Reset();
	GCachedHandDredgeRigMesh.Reset();
	GCachedSpirePhase1Mesh.Reset();
	GCachedSpirePhase2Mesh.Reset();
	GAppliedOverrideIds.Reset();
	GRuntimeOverridesByClass.Reset();
#endif
}

void FFantisVisualPatcher::ApplyAllVisualOverrides()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	if (!GbAppliedFactoryLegsSettings && ApplyFactoryLegsSettingsOverride())
	{
		GbAppliedFactoryLegsSettings = true;
	}
	if (!GbAppliedFoundationMaterial && ApplyFoundationMaterialOverrides())
	{
		GbAppliedFoundationMaterial = true;
	}
	if (!GbAppliedWallMaterial && ApplyWallMaterialOverrides())
	{
		GbAppliedWallMaterial = true;
	}
	if (!GbAppliedDressedStoneFoundationMaterial && ApplyDressedStoneFoundationOverrides())
	{
		GbAppliedDressedStoneFoundationMaterial = true;
	}
	if (!GbAppliedDressedStoneWallMaterial && ApplyDressedStoneWallOverrides())
	{
		GbAppliedDressedStoneWallMaterial = true;
	}
	if (!GbAppliedEquipmentCaches && ApplyEquipmentVisualCaches())
	{
		GbAppliedEquipmentCaches = true;
	}
	if (!GbAppliedSpirePhaseCaches && ApplySpirePhaseVisualCaches())
	{
		GbAppliedSpirePhaseCaches = true;
	}

	for (const FFantisVisualOverride& Override : GetOverrides())
	{
		if (GAppliedOverrideIds.Contains(Override.Id))
		{
			continue;
		}
		if (ApplySingleOverride(Override))
		{
			GAppliedOverrideIds.Add(Override.Id);
		}
	}
#endif
}

#if !UE_SERVER
bool FFantisVisualPatcher::ApplySingleOverride(const FFantisVisualOverride& Override)
{
	UStaticMesh* NewMesh = LoadObject<UStaticMesh>(nullptr, *Override.ReplacementStaticMeshPath);
	if (!IsValid(NewMesh))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load replacement StaticMesh '%s'."),
			*Override.Id.ToString(), *Override.ReplacementStaticMeshPath);
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(NewMesh);
	for (const FStaticMaterial& MatSlot : NewMesh->GetStaticMaterials())
	{
		FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
	}

	FFantisResolvedOverride Resolved;
	Resolved.Id = Override.Id;
	Resolved.PrimaryVanillaMeshName = Override.PrimaryVanillaMeshName;
	Resolved.HideVanillaMeshNames = Override.HideVanillaMeshNames;
	Resolved.ReplacementMesh = NewMesh;
	Resolved.bBlockVanillaColoring = Override.bBlockVanillaColoring;
	Resolved.bPatchConveyorBeltSplineMesh = Override.bPatchConveyorBeltSplineMesh;
	Resolved.bOverrideProductionIndicatorTransform = Override.bOverrideProductionIndicatorTransform;
	Resolved.ProductionIndicatorRelativeLocation = Override.ProductionIndicatorRelativeLocation;
	Resolved.ProductionIndicatorRelativeRotation = Override.ProductionIndicatorRelativeRotation;
	Resolved.bRelocateChimneyVfx = Override.bRelocateChimneyVfx;
	Resolved.ChimneyVfxVatLocalLocation = Override.ChimneyVfxVatLocalLocation;
	Resolved.ChimneyVfxActorLocation = Override.ChimneyVfxActorLocation;
	Resolved.bDisableVatVfx = Override.bDisableVatVfx;
	Resolved.HideVanillaSkeletalMeshNames = Override.HideVanillaSkeletalMeshNames;
	Resolved.bPatchConveyorLiftMeshes = Override.bPatchConveyorLiftMeshes;
	Resolved.bHideOtherVanillaStaticMeshes = Override.bHideOtherVanillaStaticMeshes;
	Resolved.bPatchTradingPostStages = Override.bPatchTradingPostStages;
	Resolved.bUseActorChimneyForVatLocal = Override.bUseActorChimneyForVatLocal;
	Resolved.bVerifyLadderOverlap = Override.bVerifyLadderOverlap;

	auto LoadAndKeepStaticMesh = [&](const FString& AssetPath, const TCHAR* FieldLabel) -> UStaticMesh*
	{
		if (AssetPath.IsEmpty())
		{
			return nullptr;
		}
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *AssetPath);
		if (!IsValid(Mesh))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load %s '%s'."),
				*Override.Id.ToString(), FieldLabel, *AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		return Mesh;
	};

	if (!Override.HiddenVfxProxyMeshPath.IsEmpty())
	{
		Resolved.HiddenVfxProxyMesh = LoadAndKeepStaticMesh(Override.HiddenVfxProxyMeshPath, TEXT("HiddenVfxProxyMesh"));
	}

	if (!Override.ReplacementLegMeshPath.IsEmpty())
	{
		Resolved.ReplacementLegMesh = LoadAndKeepStaticMesh(Override.ReplacementLegMeshPath, TEXT("ReplacementLegMesh"));
	}

	if (!Override.ReplacementFootMeshPath.IsEmpty())
	{
		Resolved.ReplacementFootMesh = LoadAndKeepStaticMesh(Override.ReplacementFootMeshPath, TEXT("ReplacementFootMesh"));
	}

	for (const TPair<FString, FString>& SecPair : Override.SecondaryMeshReplacements)
	{
		if (UStaticMesh* SecMesh = LoadAndKeepStaticMesh(SecPair.Value, TEXT("SecondaryMesh")))
		{
			Resolved.SecondaryMeshReplacements.Add(SecPair.Key, SecMesh);
		}
	}

	if (Override.bPatchConveyorLiftMeshes)
	{
		struct FLiftLoadBinding
		{
			const FString& Path;
			TWeakObjectPtr<UStaticMesh>& OutMesh;
			const TCHAR* Label;
		} LiftBindings[] = {
			{ Override.LiftBottomMeshPath, Resolved.LiftBottomMesh, TEXT("LiftBottomMesh") },
			{ Override.LiftMidMeshPath, Resolved.LiftMidMesh, TEXT("LiftMidMesh") },
			{ Override.LiftHalfMidMeshPath, Resolved.LiftHalfMidMesh, TEXT("LiftHalfMidMesh") },
			{ Override.LiftTopMeshPath, Resolved.LiftTopMesh, TEXT("LiftTopMesh") },
			{ Override.LiftBellowMeshPath, Resolved.LiftBellowMesh, TEXT("LiftBellowMesh") },
			{ Override.LiftShelfMeshPath, Resolved.LiftShelfMesh, TEXT("LiftShelfMesh") },
		};
		for (const FLiftLoadBinding& Binding : LiftBindings)
		{
			Binding.OutMesh = LoadAndKeepStaticMesh(Binding.Path, Binding.Label);
		}
	}

	int32 PatchedComponents = 0;
	int32 PatchedInstances = 0;
	int32 PatchedFogPlanes = 0;

	if (!Override.TargetBuildableClassPath.IsEmpty())
	{
		UClass* BuildableClass = LoadClass<UObject>(nullptr, *Override.TargetBuildableClassPath);
		if (!IsValid(BuildableClass))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load target buildable class '%s'."),
				*Override.Id.ToString(), *Override.TargetBuildableClassPath);
			return false;
		}

		FFantisFactoryModule::KeepAssetAlive(BuildableClass);
		AFGBuildable* BuildableCDO = Cast<AFGBuildable>(BuildableClass->GetDefaultObject());
		FFantisFactoryModule::KeepAssetAlive(BuildableCDO);

		PatchedComponents = PatchBlueprintHierarchy(BuildableClass, Resolved);
		PatchedInstances = PatchLightweightInstances(BuildableCDO, Resolved);
		if (Override.bSuppressDecoratorFogPlanes)
		{
			PatchedFogPlanes = PatchDecoratorFogPlanes(BuildableCDO, Resolved);
		}

		if (Override.bPatchConveyorBeltSplineMesh)
		{
			if (AFGBuildableConveyorBelt* BeltCDO = Cast<AFGBuildableConveyorBelt>(BuildableCDO))
			{
				BeltCDO->mMesh = NewMesh;
				BeltCDO->mMeshLength = 200.0f;
				++PatchedComponents;
			}
		}

		if (Override.ReplacementPoleVariationMeshPaths.Num() > 0)
		{
			if (AFGBuildablePole* PoleCDO = Cast<AFGBuildablePole>(BuildableCDO))
			{
				const int32 VarCount = FMath::Min(PoleCDO->mPoleVariations.Num(), Override.ReplacementPoleVariationMeshPaths.Num());
				for (int32 Idx = 0; Idx < VarCount; ++Idx)
				{
					if (UStaticMesh* PoleMesh = LoadAndKeepStaticMesh(Override.ReplacementPoleVariationMeshPaths[Idx], TEXT("PoleVariation")))
					{
						PoleCDO->mPoleVariations[Idx].StaticMesh = PoleMesh;
						++PatchedComponents;
					}
				}
			}
		}

		if (Override.bPatchConveyorLiftMeshes)
		{
			if (AFGBuildableConveyorLift* LiftCDO = Cast<AFGBuildableConveyorLift>(BuildableCDO))
			{
				PatchedComponents += PatchConveyorLiftMeshes(LiftCDO, Resolved);
			}
		}

		if (Override.bPatchTradingPostStages)
		{
			PatchedComponents += PatchTradingPostStages(BuildableCDO, NewMesh);
		}

		GRuntimeOverridesByClass.Add(BuildableClass, Resolved);
	}

	const bool bPatchedIcons = PatchDescriptorIcons(Override);

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[%s]: Applied visual override (Components=%d, AbstractInstances=%d, FogPlanesRemoved=%d, Icons=%s)."),
		*Override.Id.ToString(), PatchedComponents, PatchedInstances, PatchedFogPlanes, bPatchedIcons ? TEXT("OK") : TEXT("Skipped"));

	return PatchedComponents > 0 || PatchedInstances > 0 || PatchedFogPlanes > 0 || bPatchedIcons;
}

bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	UStaticMesh* NewMesh = Resolved.ReplacementMesh.Get();
	if (!IsValid(SMC) || !IsValid(NewMesh))
	{
		return false;
	}

	const UStaticMesh* CurrentMesh = SMC->GetStaticMesh();
	if (CurrentMesh == NewMesh)
	{
		SMC->EmptyOverrideMaterials();
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
		{
			Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
			Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
		}
		return false;
	}

	auto DisableMeshRenderingAndCollision = [](UStaticMeshComponent* TargetSMC)
	{
		TargetSMC->SetVisibility(false, true);
		TargetSMC->SetHiddenInGame(true, true);
		TargetSMC->SetCastShadow(false);
		TargetSMC->bCastDynamicShadow = false;
		TargetSMC->bCastStaticShadow = false;
		TargetSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(TargetSMC))
		{
			Proxy->mBlockInstancing = true;
			Proxy->mBlockBuildableCustomizationUpdates = true;
		}
	};

	const FString MeshName = CurrentMesh ? CurrentMesh->GetName() : FString();
	if (CurrentMesh && Resolved.SecondaryMeshReplacements.Num() > 0)
	{
		for (const TPair<FString, TWeakObjectPtr<UStaticMesh>>& SecPair : Resolved.SecondaryMeshReplacements)
		{
			UStaticMesh* SecMesh = SecPair.Value.Get();
			if (!IsValid(SecMesh))
			{
				continue;
			}
			if (CurrentMesh == SecMesh)
			{
				SMC->EmptyOverrideMaterials();
				if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
				{
					Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
					Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
				}
				return false;
			}
			if (!MeshName.IsEmpty() && MeshName.Equals(SecPair.Key, ESearchCase::IgnoreCase))
			{
				SMC->SetStaticMesh(SecMesh);
				SMC->EmptyOverrideMaterials();
				if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
				{
					Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
					Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
				}
				return true;
			}
		}
	}

	const bool bIsPrimaryVanilla = !MeshName.IsEmpty()
		&& (MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase)
			|| (Resolved.bPatchTradingPostStages && MeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase)));
	if (bIsPrimaryVanilla)
	{
		SMC->SetStaticMesh(NewMesh);
		SMC->EmptyOverrideMaterials();
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
		{
			Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
			Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
		}
		return true;
	}

	const bool bIsHiddenProxyMesh = Resolved.HiddenVfxProxyMesh.IsValid() && CurrentMesh == Resolved.HiddenVfxProxyMesh.Get();
	if ((!MeshName.IsEmpty() && ShouldHideMeshName(MeshName, Resolved)) || bIsHiddenProxyMesh)
	{
		UStaticMesh* TargetProxyMesh = Resolved.HiddenVfxProxyMesh.Get();
		bool bChanged = (CurrentMesh != TargetProxyMesh);
		SMC->SetStaticMesh(TargetProxyMesh);
		SMC->EmptyOverrideMaterials();
		DisableMeshRenderingAndCollision(SMC);
		if (!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx)
		{
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
		}
		if (SuppressVatWireMesh(SMC))
		{
			bChanged = true;
		}
		RelocateVatVfxNotifies(SMC, Resolved);
		return bChanged;
	}

	if (Resolved.bOverrideProductionIndicatorTransform
		&& (SMC->IsA<UFGProductionIndicatorInstanceComponent>() || MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase)))
	{
		const bool bNeedsMove = !SMC->GetRelativeLocation().Equals(Resolved.ProductionIndicatorRelativeLocation, 0.1f)
			|| !SMC->GetRelativeRotation().Equals(Resolved.ProductionIndicatorRelativeRotation, 0.1f);
		if (bNeedsMove)
		{
			SMC->SetRelativeLocationAndRotation(
				Resolved.ProductionIndicatorRelativeLocation,
				Resolved.ProductionIndicatorRelativeRotation,
				false,
				nullptr,
				ETeleportType::TeleportPhysics);
			return true;
		}
		return false;
	}

	if (Resolved.bHideOtherVanillaStaticMeshes && CurrentMesh != nullptr)
	{
		const bool bIsIndicator = SMC->IsA<UFGProductionIndicatorInstanceComponent>()
			|| MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase);
		if (!bIsIndicator)
		{
			const bool bNeedsHide = SMC->IsVisible()
				|| !SMC->bHiddenInGame
				|| SMC->CastShadow
				|| !SMC->GetRelativeScale3D().IsNearlyZero(0.001f);
			DisableMeshRenderingAndCollision(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			return bNeedsHide;
		}
	}

	return false;
}

int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass* BuildableClass, const FFantisResolvedOverride& Resolved)
{
	int32 PatchedCount = 0;
	UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(BuildableClass);

	auto PatchComponentTemplate = [&](UObject* CompObj) -> bool
	{
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj))
		{
			return PatchStaticMeshComponent(SMC, Resolved);
		}
		if (USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(CompObj))
		{
			return PatchSkeletalMeshComponent(SkelComp, Resolved);
		}
		if (UFGFactoryLegsComponent* LegsComp = Cast<UFGFactoryLegsComponent>(CompObj))
		{
			return PatchFactoryLegsComponent(LegsComp, Resolved);
		}
		return false;
	};

	UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(BuildableClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
	{
		UBlueprintGeneratedClass* BPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
		if (!IsValid(BPGC))
		{
			return true;
		}

		bool bClearedCookedData = false;

		// 1. Native/CDO subobjects attached to this Blueprint's default object
		if (UObject* ClassCDO = BPGC->GetDefaultObject(false))
		{
			TArray<UObject*> Subobjects;
			GetObjectsWithOuter(ClassCDO, Subobjects, true);
			for (UObject* Sub : Subobjects)
			{
				if (PatchComponentTemplate(Sub))
				{
					++PatchedCount;
				}
			}
		}

		// 2. SimpleConstructionScript nodes & cooked instancing cache
		if (BPGC->SimpleConstructionScript)
		{
			for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
			{
				if (!IsValid(Node))
				{
					continue;
				}
				bool bNodePatched = false;
				if (MostDerivedBPGC && PatchComponentTemplate(Node->GetActualComponentTemplate(MostDerivedBPGC)))
				{
					++PatchedCount;
					bNodePatched = true;
				}
				if (PatchComponentTemplate(Node->ComponentTemplate))
				{
					++PatchedCount;
					bNodePatched = true;
				}
				if (bNodePatched)
				{
					Node->CookedComponentInstancingData.bHasValidCookedData = false;
					bClearedCookedData = true;
				}
			}
		}

		// 3. InheritableComponentHandler overrides & cooked instancing cache
		if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
		{
			for (auto It = ICH->CreateRecordIterator(); It; ++It)
			{
				if (PatchComponentTemplate(It->ComponentTemplate))
				{
					++PatchedCount;
					It->CookedComponentInstancingData.bHasValidCookedData = false;
					bClearedCookedData = true;
				}
			}
		}

		// 4. BPGC-level cooked component instancing table
		if (bClearedCookedData || PatchedCount > 0)
		{
			for (auto& Pair : BPGC->CookedComponentInstancingData)
			{
				Pair.Value.bHasValidCookedData = false;
			}
		}

		return true;
	});

	return PatchedCount;
}

int32 FFantisVisualPatcher::PatchLightweightInstances(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(BuildableCDO) || !Resolved.ReplacementMesh.IsValid())
	{
		return 0;
	}

	UAbstractInstanceDataObject* DataObj = BuildableCDO->GetLightweightInstanceData();
	if (!IsValid(DataObj))
	{
		return 0;
	}

	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	if (!InstancesProp)
	{
		return 0;
	}

	TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj);
	if (!InstancesPtr)
	{
		return 0;
	}

	int32 PatchedCount = 0;
	for (int32 i = InstancesPtr->Num() - 1; i >= 0; --i)
	{
		FInstanceData& Entry = (*InstancesPtr)[i];
		if (!Entry.StaticMesh)
		{
			continue;
		}
		const FString MeshName = Entry.StaticMesh->GetName();
		if (MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase))
		{
			Entry.StaticMesh = Resolved.ReplacementMesh.Get();
			Entry.OverridenMaterials.Empty();
			++PatchedCount;
		}
		else
		{
			bool bMatchedSecondary = false;
			for (const TPair<FString, TWeakObjectPtr<UStaticMesh>>& SecPair : Resolved.SecondaryMeshReplacements)
			{
				if (SecPair.Value.IsValid() && MeshName.Equals(SecPair.Key, ESearchCase::IgnoreCase))
				{
					Entry.StaticMesh = SecPair.Value.Get();
					Entry.OverridenMaterials.Empty();
					++PatchedCount;
					bMatchedSecondary = true;
					break;
				}
			}
			if (!bMatchedSecondary && ShouldHideMeshName(MeshName, Resolved))
			{
				InstancesPtr->RemoveAt(i);
				++PatchedCount;
			}
		}
	}

	return PatchedCount;
}

int32 FFantisVisualPatcher::PatchDecoratorFogPlanes(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& /*Resolved*/)
{
	if (!IsValid(BuildableCDO))
	{
		return 0;
	}

	int32 RemovedCount = 0;

	if (UFGBuildableSparseDataObject* SparseData = BuildableCDO->GetBuildableSparseData())
	{
		if (SparseData->mFogPlaneLocations.Num() > 0 || SparseData->FogPlaneMesh != nullptr)
		{
			RemovedCount += FMath::Max(1, SparseData->mFogPlaneLocations.Num());
			SparseData->mFogPlaneLocations.Empty();
			SparseData->FogPlaneMesh = nullptr;
		}
	}

	TSubclassOf<AFGDecorationTemplate> DecoClass = BuildableCDO->GetDecorationTemplate();
	if (!IsValid(DecoClass))
	{
		return RemovedCount;
	}

	FFantisFactoryModule::KeepAssetAlive(DecoClass);
	UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(DecoClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
	{
		UBlueprintGeneratedClass* DecoBPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
		if (!IsValid(DecoBPGC) || !DecoBPGC->SimpleConstructionScript)
		{
			return true;
		}

		bool bModifiedDeco = false;
		const TArray<USCS_Node*> NodesCopy = DecoBPGC->SimpleConstructionScript->GetAllNodes();
		for (USCS_Node* Node : NodesCopy)
		{
			if (!IsValid(Node))
			{
				continue;
			}

			const FString VarName = Node->GetVariableName().ToString();
			const bool bIsPoolableProxy = Node->ComponentClass && Node->ComponentClass->IsChildOf(UFGPoolableProxyComponentBase::StaticClass());
			bool bMatchesFogMesh = false;
			if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
			{
				const UStaticMesh* Mesh = SMC->GetStaticMesh();
				if (Mesh && Mesh->GetName().Contains(TEXT("InputFog"), ESearchCase::IgnoreCase))
				{
					bMatchesFogMesh = true;
				}
			}

			if (bIsPoolableProxy || VarName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase) || bMatchesFogMesh)
			{
				if (USceneComponent* SceneTpl = Cast<USceneComponent>(Node->ComponentTemplate))
				{
					SceneTpl->SetVisibility(false, true);
					SceneTpl->SetHiddenInGame(true, true);
					SceneTpl->SetRelativeScale3D(FVector::ZeroVector);
				}
				if (UStaticMeshComponent* SMCTpl = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
				{
					SMCTpl->SetStaticMesh(nullptr);
					SMCTpl->EmptyOverrideMaterials();
				}
				Node->CookedComponentInstancingData.bHasValidCookedData = false;
				DecoBPGC->SimpleConstructionScript->RemoveNode(Node, false);
				bModifiedDeco = true;
				++RemovedCount;
			}
		}

		if (bModifiedDeco)
		{
			for (auto& Pair : DecoBPGC->CookedComponentInstancingData)
			{
				Pair.Value.bHasValidCookedData = false;
			}
		}
		return true;
	});

	return RemovedCount;
}

void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	if ((!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx) || !IsValid(SMC))
	{
		return;
	}

	UFGVertexAnimatedMeshComponent* VAT = Cast<UFGVertexAnimatedMeshComponent>(SMC);
	if (!IsValid(VAT))
	{
		return;
	}

	FMapProperty* StateMapProp = FindFProperty<FMapProperty>(UFGVertexAnimatedMeshComponent::StaticClass(), TEXT("mAnimationStateData"));
	if (!StateMapProp)
	{
		return;
	}

	TMap<EVTXAnimProductionStatus, FVTXAnimationStates>* StateMap =
		StateMapProp->ContainerPtrToValuePtr<TMap<EVTXAnimProductionStatus, FVTXAnimationStates>>(VAT);
	if (!StateMap)
	{
		return;
	}

	for (TPair<EVTXAnimProductionStatus, FVTXAnimationStates>& Pair : *StateMap)
	{
		for (FVTXAnimationStateEntry& Entry : Pair.Value.mStateEntries)
		{
			for (TObjectPtr<UFGNotifyBase>& NotifyPtr : Entry.mNotifiesCDO)
			{
				UFGNotifyBase* Notify = NotifyPtr.Get();
				if (!IsValid(Notify))
				{
					continue;
				}
				if (UFGStaticVFXNotify* StaticVfx = Cast<UFGStaticVFXNotify>(Notify))
				{
					if (Resolved.bDisableVatVfx)
					{
						StaticVfx->bEnabled = false;
					}
					else if (Resolved.bUseActorChimneyForVatLocal)
					{
						StaticVfx->LocalTransform.SetLocation(
							SMC->GetRelativeTransform().InverseTransformPosition(Resolved.ChimneyVfxActorLocation));
						StaticVfx->LocalTransform.SetRotation(
							SMC->GetRelativeTransform().InverseTransformRotation(FQuat::Identity));
					}
					else
					{
						StaticVfx->LocalTransform.SetLocation(Resolved.ChimneyVfxVatLocalLocation);
						StaticVfx->LocalTransform.SetRotation(FQuat::Identity);
					}
				}
				else if (UFGAnimatedVFXNotify* AnimVfx = Cast<UFGAnimatedVFXNotify>(Notify))
				{
					AnimVfx->bEnabled = false;
				}
			}
		}
	}
}

void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory* Factory, bool /*bDidStartProducing*/)
{
	if (!IsValid(Factory) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	const FFantisResolvedOverride* Resolved = GRuntimeOverridesByClass.Find(Factory->GetClass());
	if (!Resolved || !Resolved->bRelocateChimneyVfx)
	{
		return;
	}

	const FVector ChimneyWorldLoc = Factory->GetActorTransform().TransformPosition(Resolved->ChimneyVfxActorLocation);
	const FRotator ChimneyWorldRot = Factory->GetActorRotation();

	auto FindSceneComp = [&](const TCHAR* PropName) -> USceneComponent*
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(Factory->GetClass(), PropName))
		{
			return Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(Factory));
		}
		return nullptr;
	};

	static const TCHAR* ParticlePropNames[] = { TEXT("mBurnerParticle"), TEXT("mHeatParticle"), TEXT("mBioGenVfx01") };
	for (const TCHAR* PropName : ParticlePropNames)
	{
		if (USceneComponent* Comp = FindSceneComp(PropName))
		{
			Comp->SetWorldLocationAndRotation(ChimneyWorldLoc, ChimneyWorldRot, false, nullptr, ETeleportType::TeleportPhysics);
			Comp->SetWorldScale3D(FVector::OneVector);
		}
	}

	static const TCHAR* SuppressedParticlePropNames[] = { TEXT("mBioGenVfx02"), TEXT("mFunnelVfx") };
	for (const TCHAR* PropName : SuppressedParticlePropNames)
	{
		if (USceneComponent* Comp = FindSceneComp(PropName))
		{
			Comp->Deactivate();
			Comp->SetVisibility(false, true);
			Comp->SetHiddenInGame(true, true);
		}
	}
}

bool FFantisVisualPatcher::ApplyDescriptorIconsByPath(
	const FString& DescPath,
	const FString& SmallIconPath,
	const FString& BigIconPath,
	const FString& ContextLabel)
{
	if (DescPath.IsEmpty())
	{
		return false;
	}

	UClass* DescClass = LoadClass<UObject>(nullptr, *DescPath);
	UFGItemDescriptor* DescCDO = DescClass ? Cast<UFGItemDescriptor>(DescClass->GetDefaultObject()) : nullptr;
	if (!IsValid(DescCDO))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load Descriptor CDO '%s'."),
			*ContextLabel, *DescPath);
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(DescClass);
	FFantisFactoryModule::KeepAssetAlive(DescCDO);

	bool bModified = false;
	if (!SmallIconPath.IsEmpty())
	{
		if (UTexture2D* SmallIcon = LoadObject<UTexture2D>(nullptr, *SmallIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(SmallIcon);
			DescCDO->mSmallIcon = SmallIcon;
			bModified = true;
		}
	}

	if (!BigIconPath.IsEmpty())
	{
		if (UTexture2D* BigIcon = LoadObject<UTexture2D>(nullptr, *BigIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(BigIcon);
			DescCDO->mPersistentBigIcon = BigIcon;
			bModified = true;
		}
	}

	return bModified;
}

bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride& Override)
{
	return ApplyDescriptorIconsByPath(
		Override.TargetDescriptorClassPath,
		Override.ReplacementSmallIconPath,
		Override.ReplacementBigIconPath,
		Override.Id.ToString());
}

bool FFantisVisualPatcher::PatchSkeletalMeshComponent(USkeletalMeshComponent* SkelComp, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(SkelComp) || Resolved.HideVanillaSkeletalMeshNames.Num() == 0)
	{
		return false;
	}

	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
	if (SkelName.IsEmpty() || !MatchesNameList(SkelName, Resolved.HideVanillaSkeletalMeshNames))
	{
		return false;
	}

	const bool bNeedsHide = SkelComp->IsVisible()
		|| !SkelComp->bHiddenInGame
		|| SkelComp->CastShadow
		|| !SkelComp->GetRelativeScale3D().IsNearlyZero(0.001f);

	SkelComp->SetVisibility(false, true);
	SkelComp->SetHiddenInGame(true, true);
	SkelComp->SetCastShadow(false);
	SkelComp->bCastDynamicShadow = false;
	SkelComp->bCastStaticShadow = false;
	SkelComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkelComp->SetRelativeScale3D(FVector::ZeroVector);
	return bNeedsHide;
}

int32 FFantisVisualPatcher::PatchConveyorLiftMeshes(AFGBuildableConveyorLift* Lift, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(Lift) || !Resolved.bPatchConveyorLiftMeshes)
	{
		return 0;
	}

	int32 PatchedCount = 0;
	UFGBuildableConveyorLiftSparseData* SparseData = Lift->mConveyorLiftSparesDataCDO.Get();
	if (IsValid(SparseData))
	{
		FFantisFactoryModule::KeepAssetAlive(SparseData);
	}

	const struct FLiftMeshPair
	{
		TObjectPtr<UStaticMesh>* DirectPtr;
		TObjectPtr<UStaticMesh>* SparsePtr;
		const TWeakObjectPtr<UStaticMesh>& Replacement;
		const TCHAR* VanillaName;
		const TCHAR* AltVanillaName;
	} Pairs[] = {
		{ &Lift->mBottomMesh, SparseData ? &SparseData->mBottomMesh : nullptr, Resolved.LiftBottomMesh, TEXT("SM_ConveyorLift_Bottom_01"), nullptr },
		{ &Lift->mMidMesh, SparseData ? &SparseData->mMidMesh : nullptr, Resolved.LiftMidMesh, TEXT("SM_ConveyorLiftMid_MK1_01"), TEXT("ConveyorLiftMid_Mk2_static_LOD0") },
		{ &Lift->mHalfMidMesh, SparseData ? &SparseData->mHalfMidMesh : nullptr, Resolved.LiftHalfMidMesh, TEXT("SM_ConveyorLiftMid_HalfSize_MK1_01"), nullptr },
		{ &Lift->mTopMesh, SparseData ? &SparseData->mTopMesh : nullptr, Resolved.LiftTopMesh, TEXT("SM_ConveyorLift_Top_01"), nullptr },
		{ &Lift->mBellowMesh, SparseData ? &SparseData->mBellowMesh : nullptr, Resolved.LiftBellowMesh, TEXT("ConveyorLift_Connector"), nullptr },
		{ &Lift->mShelfMesh, SparseData ? &SparseData->mShelfMesh : nullptr, Resolved.LiftShelfMesh, TEXT("SM_ConveyorLift_Lift_01"), nullptr },
	};

	for (const FLiftMeshPair& Pair : Pairs)
	{
		UStaticMesh* NewMesh = Pair.Replacement.Get();
		if (!IsValid(NewMesh))
		{
			continue;
		}
		if (Pair.DirectPtr && Pair.DirectPtr->Get() != NewMesh)
		{
			*Pair.DirectPtr = NewMesh;
			++PatchedCount;
		}
		if (Pair.SparsePtr && Pair.SparsePtr->Get() != NewMesh)
		{
			*Pair.SparsePtr = NewMesh;
			++PatchedCount;
		}
	}

	if (!Lift->IsTemplate())
	{
		TArray<UStaticMeshComponent*> MeshComponents;
		Lift->GetComponents<UStaticMeshComponent>(MeshComponents);
		for (UStaticMeshComponent* SMC : MeshComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* CurMesh = SMC->GetStaticMesh();
			const FString CurName = CurMesh ? CurMesh->GetName() : FString();
			if (CurName.IsEmpty())
			{
				continue;
			}
			for (const FLiftMeshPair& Pair : Pairs)
			{
				UStaticMesh* NewMesh = Pair.Replacement.Get();
				if (!IsValid(NewMesh))
				{
					continue;
				}
				if (CurName.Equals(Pair.VanillaName, ESearchCase::IgnoreCase)
					|| (Pair.AltVanillaName != nullptr && CurName.Equals(Pair.AltVanillaName, ESearchCase::IgnoreCase))
					|| CurMesh == NewMesh)
				{
					const bool bChanged = (CurMesh != NewMesh);
					if (bChanged)
					{
						SMC->SetStaticMesh(NewMesh);
						++PatchedCount;
					}
					SMC->EmptyOverrideMaterials();
					if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
					{
						Proxy->mBlockColoring = Resolved.bBlockVanillaColoring;
						Proxy->mBlockBuildableCustomizationUpdates = Resolved.bBlockVanillaColoring;
					}
					break;
				}
			}
		}
	}

	return PatchedCount;
}

int32 FFantisVisualPatcher::PatchTradingPostStages(UObject* TargetObj, UStaticMesh* ReplacementMesh)
{
	if (!IsValid(TargetObj) || !IsValid(ReplacementMesh))
	{
		return 0;
	}

	FArrayProperty* StagesProp = FindFProperty<FArrayProperty>(TargetObj->GetClass(), TEXT("mStages"));
	FObjectPropertyBase* InnerObjProp = StagesProp ? CastField<FObjectPropertyBase>(StagesProp->Inner) : nullptr;
	if (!StagesProp || !InnerObjProp)
	{
		return 0;
	}

	FScriptArrayHelper ArrayHelper(StagesProp, StagesProp->ContainerPtrToValuePtr<void>(TargetObj));
	int32 PatchedCount = 0;
	for (int32 i = 0; i < ArrayHelper.Num(); ++i)
	{
		void* ElementPtr = ArrayHelper.GetRawPtr(i);
		if (InnerObjProp->GetObjectPropertyValue(ElementPtr) != ReplacementMesh)
		{
			InnerObjProp->SetObjectPropertyValue(ElementPtr, ReplacementMesh);
			++PatchedCount;
		}
	}
	return PatchedCount;
}

bool FFantisVisualPatcher::ApplyMaterialSetOverride(
	const TCHAR* CustomMatPath,
	TArrayView<const TCHAR* const> MeshPaths,
	TArrayView<const TCHAR* const> BuildClassPaths,
	TFunctionRef<bool(const FString&)> MeshNamePredicate,
	const TCHAR* LogLabel,
	int32& OutPatchedStaticMeshes,
	int32& OutPatchedLightweightEntries)
{
	UMaterialInterface* CustomMat = LoadObject<UMaterialInterface>(nullptr, CustomMatPath);
	if (!IsValid(CustomMat))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load '%s'."), LogLabel, CustomMatPath);
		return false;
	}
	FFantisFactoryModule::KeepAssetAlive(CustomMat);

	auto PatchStaticMeshSlot0 = [&](UStaticMesh* Mesh) -> bool
	{
		if (!IsValid(Mesh))
		{
			return false;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		TArray<FStaticMaterial>& StaticMats = Mesh->GetStaticMaterials();
		if (StaticMats.Num() > 0 && StaticMats[0].MaterialInterface != CustomMat)
		{
			StaticMats[0].MaterialInterface = CustomMat;
			return true;
		}
		return false;
	};

	OutPatchedStaticMeshes = 0;
	for (const TCHAR* MeshPath : MeshPaths)
	{
		if (PatchStaticMeshSlot0(LoadObject<UStaticMesh>(nullptr, MeshPath)))
		{
			++OutPatchedStaticMeshes;
		}
	}

	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	OutPatchedLightweightEntries = 0;

	for (const TCHAR* BuildClassPath : BuildClassPaths)
	{
		UClass* BuildClass = LoadClass<UObject>(nullptr, BuildClassPath);
		AFGBuildable* BuildCDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(BuildCDO))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(BuildCDO);

		UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData();
		if (!IsValid(DataObj) || !InstancesProp)
		{
			continue;
		}
		TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj);
		if (!InstancesPtr)
		{
			continue;
		}
		for (FInstanceData& Entry : *InstancesPtr)
		{
			if (!Entry.StaticMesh)
			{
				continue;
			}
			if (MeshNamePredicate(Entry.StaticMesh->GetName()))
			{
				if (PatchStaticMeshSlot0(Entry.StaticMesh))
				{
					++OutPatchedStaticMeshes;
				}
				Entry.OverridenMaterials.Reset();
				Entry.OverridenMaterials.Add(CustomMat);
				++OutPatchedLightweightEntries;
			}
		}
	}

	return OutPatchedStaticMeshes > 0 || OutPatchedLightweightEntries > 0;
}

bool FFantisVisualPatcher::ApplyFoundationMaterialOverrides()
{
	static const TCHAR* FicsitMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x1_01.SM_Foundation_FicsitSet_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x2_01.SM_Foundation_FicsitSet_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_8x4_01.SM_Foundation_FicsitSet_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x1_01.SM_Foundation_FicsitSet_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x2_01.SM_Foundation_FicsitSet_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Corner_8x4_01.SM_Foundation_FicsitSet_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x1_01.SM_Foundation_FicsitSet_Ramp_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x2_01.SM_Foundation_FicsitSet_Ramp_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Ramp_8x4_01.SM_Foundation_FicsitSet_Ramp_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x1_01.SM_Foundation_FicsitSet_RampCorner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x2_01.SM_Foundation_FicsitSet_RampCorner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_RampCorner_8x4_01.SM_Foundation_FicsitSet_RampCorner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x1_01.SM_Foundation_FicsitSet_Stair_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x2_01.SM_Foundation_FicsitSet_Stair_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/SM_Foundation_FicsitSet_Stair_8x4_01.SM_Foundation_FicsitSet_Stair_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_01.SM_QuarterPipe_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_InCorner_01.SM_QuarterPipe_InCorner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipe_OutCorner_01.SM_QuarterPipe_OutCorner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x1.SM_QuarterPipeMiddle_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x2.SM_QuarterPipeMiddle_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_Ficsit_8x4.SM_QuarterPipeMiddle_Ficsit_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x1.SM_QuarterPipeMiddleInCorner_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x2.SM_QuarterPipeMiddleInCorner_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddleInCorner_Ficsit_8x4.SM_QuarterPipeMiddleInCorner_Ficsit_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x1.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x2.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Meshes/SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x4.SM_QuarterPipeMiddle_CornerOuter_Ficsit_8x4"),
	};

	static const TCHAR* FicsitBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x1_01.Build_Foundation_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x2_01.Build_Foundation_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_8x4_01.Build_Foundation_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x1_01.Build_Ramp_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x2_01.Build_Ramp_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x4_01.Build_Ramp_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampDouble_8x1.Build_RampDouble_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampDouble.Build_RampDouble_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x8x8.Build_Ramp_8x8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1.Build_RampInverted_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_01.Build_RampInverted_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_8x4_Inverted_01.Build_Ramp_8x4_Inverted_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x1_01.Build_Ramp_Diagonal_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x1_02.Build_Ramp_Diagonal_8x1_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x2_01.Build_Ramp_Diagonal_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x2_02.Build_Ramp_Diagonal_8x2_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x4_01.Build_Ramp_Diagonal_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Diagonal_8x4_02.Build_Ramp_Diagonal_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1_Corner_01.Build_RampInverted_8x1_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x1_Corner_02.Build_RampInverted_8x1_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_Corner_01.Build_RampInverted_8x2_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x2_Corner_02.Build_RampInverted_8x2_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x4_Corner_01.Build_RampInverted_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_RampInverted_8x4_Corner_02.Build_RampInverted_8x4_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipe.Build_QuarterPipe_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipe_02.Build_QuarterPipe_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipeCorner_01.Build_QuarterPipeCorner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_QuarterPipeCorner_04.Build_QuarterPipeCorner_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x1.Build_QuarterPipeMiddle_Ficsit_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x2.Build_QuarterPipeMiddle_Ficsit_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddle_Ficsit_8x4.Build_QuarterPipeMiddle_Ficsit_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x1.Build_QuarterPipeMiddleInCorner_Ficsit_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x2.Build_QuarterPipeMiddleInCorner_Ficsit_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleInCorner_Ficsit_8x4.Build_QuarterPipeMiddleInCorner_Ficsit_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x1.Build_QuarterPipeMiddleOutCorner_Ficsit_4x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x2.Build_QuarterPipeMiddleOutCorner_Ficsit_4x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_QuarterPipeMiddleOutCorner_Ficsit_4x4.Build_QuarterPipeMiddleOutCorner_Ficsit_4x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x1_01.Build_Stair_FicsitSet_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x2_01.Build_Stair_FicsitSet_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/FicsitSet/Build_Stair_FicsitSet_8x4_01.Build_Stair_FicsitSet_8x4_01_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_TimberFoundation.M_FF_TimberFoundation"),
		MakeArrayView(FicsitMeshPaths),
		MakeArrayView(FicsitBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_Foundation_FicsitSet"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_QuarterPipe"), ESearchCase::IgnoreCase);
		},
		TEXT("TimberFicsitFoundations"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString FoundSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256"));
	const FString FoundBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512"));
	const FString RampSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberRamp_256.T_Icon_TimberRamp_256"));
	const FString RampBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberRamp_512.T_Icon_TimberRamp_512"));

	static const TCHAR* FoundationIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Default.MaterialDesc_Foundation_Default_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x1_01.Desc_Foundation_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x2_01.Desc_Foundation_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x4_01.Desc_Foundation_8x4_01_C"),
	};
	for (const TCHAR* DescPath : FoundationIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, FoundSmall, FoundBig, TEXT("TimberFicsitFoundations")))
		{
			++IconsPatched;
		}
	}

	static const TCHAR* RampIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x1_01.Desc_Ramp_8x1_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x2_01.Desc_Ramp_8x2_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x4_01.Desc_Ramp_8x4_01_C"),
	};
	for (const TCHAR* DescPath : RampIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, RampSmall, RampBig, TEXT("TimberFicsitRamps")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[TimberFicsitFoundations]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyWallMaterialOverrides()
{
	static const TCHAR* WallOrangeMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x1_01.SM_WallSet_Orange_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x2_Tris_01.SM_WallSet_Orange_8x2_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4.SM_WallSet_Orange_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4_Corner_01.SM_WallSet_Orange_8x4_Corner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x4_Tris_01.SM_WallSet_Orange_8x4_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x8_Corner_01.SM_WallSet_Orange_8x8_Corner_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_8x8_Tris_01.SM_WallSet_Orange_8x8_Tris_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x4.SM_WallSet_Orange_Angular_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x4_Inwards.SM_WallSet_Orange_Angular_8x4_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x8.SM_WallSet_Orange_Angular_8x8"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x8_Inwards.SM_WallSet_Orange_Angular_8x8_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CDoor_8x4.SM_WallSet_Orange_CDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole1_8x4_01.SM_WallSet_Orange_CHole1_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole2_8x4.SM_WallSet_Orange_CHole2_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_CHole3_8x4.SM_WallSet_Orange_CHole3_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Gate_8x4.SM_WallSet_Orange_Gate_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_SDoor_8x4.SM_WallSet_Orange_SDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Window_8x4_01.SM_WallSet_Orange_Window_8x4_01"),
	};

	static const TCHAR* WallBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_8x4_01.Build_Wall_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_01.Build_Wall_Conveyor_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_02.Build_Wall_Conveyor_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_03.Build_Wall_Conveyor_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_04.Build_Wall_Conveyor_8x4_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_01.Build_Wall_Door_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_03.Build_Wall_Door_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Frame_01.Build_Wall_Frame_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Gate_8x4_01.Build_Wall_Gate_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_01.Build_Wall_Window_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_02.Build_Wall_Window_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_03.Build_Wall_Window_8x4_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_04.Build_Wall_Window_8x4_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_05.Build_Wall_Window_8x4_05_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_06.Build_Wall_Window_8x4_06_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_07.Build_Wall_Window_8x4_07_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_01.Build_Wall_Window_Thin_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_02.Build_Wall_Window_Thin_8x4_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x1.Build_Wall_Orange_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x4_Corner_01.Build_Wall_Orange_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x4_Corner_02.Build_Wall_Orange_8x4_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x8_Corner_01.Build_Wall_Orange_8x8_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x8_Corner_02.Build_Wall_Orange_8x8_Corner_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Angular_8x4.Build_Wall_Orange_Angular_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Angular_8x8.Build_Wall_Orange_Angular_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x1.Build_Wall_Orange_FlipTris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x2.Build_Wall_Orange_FlipTris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x4.Build_Wall_Orange_FlipTris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x8.Build_Wall_Orange_FlipTris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x1.Build_Wall_Orange_Tris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x2.Build_Wall_Orange_Tris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x4.Build_Wall_Orange_Tris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x8.Build_Wall_Orange_Tris_8x8_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_TimberWall.M_FF_TimberWall"),
		MakeArrayView(WallOrangeMeshPaths),
		MakeArrayView(WallBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_WallSet_Orange"), ESearchCase::IgnoreCase);
		},
		TEXT("TimberFicsitWalls"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString WallSmall(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_256.T_Icon_TimberWall_256"));
	const FString WallBig(TEXT("/FantisFactory/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512"));
	static const TCHAR* WallIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Orange.MaterialDesc_Wall_Orange_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_8x4_01.Desc_Wall_8x4_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Desc_Wall_Orange_8x1.Desc_Wall_Orange_8x1_C"),
	};
	for (const TCHAR* DescPath : WallIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, WallSmall, WallBig, TEXT("TimberFicsitWalls")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[TimberFicsitWalls]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyDressedStoneFoundationOverrides()
{
	static const TCHAR* ConcreteMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcaveConcreteFoundation_8x1_01.SM_ConcaveConcreteFoundation_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Convex_8x4_01.SM_ConcreteFoundation_Convex_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x1_01.SM_ConcreteFoundation_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x2_01.SM_ConcreteFoundation_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Corner_8x4_01.SM_ConcreteFoundation_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe.SM_ConcreteQuarterPipe"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x1.SM_ConcreteQuarterPipeMiddle_CornerInner_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x2.SM_ConcreteQuarterPipeMiddle_CornerInner_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerInner_8x4.SM_ConcreteQuarterPipeMiddle_CornerInner_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x1.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x2.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeMiddle_CornerOuter_8x4.SM_ConcreteQuarterPipeMiddle_CornerOuter_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x1.SM_ConcreteQuarterPipeStraight_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x2.SM_ConcreteQuarterPipeStraight_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipeStraight_8x4.SM_ConcreteQuarterPipeStraight_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe_CornerInner.SM_ConcreteQuarterPipe_CornerInner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteQuarterPipe_CornerOuter.SM_ConcreteQuarterPipe_CornerOuter"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x1_01.SM_ConcreteRamp_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x2_01.SM_ConcreteRamp_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_8x4_01.SM_ConcreteRamp_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x1_01.SM_ConcreteRamp_Corner_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x2_01.SM_ConcreteRamp_Corner_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteRamp_Corner_8x4_01.SM_ConcreteRamp_Corner_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x1.SM_Foundation_Concrete_8x1"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x2.SM_Foundation_Concrete_8x2"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_Foundation_Concrete_8x4.SM_Foundation_Concrete_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x1_01.SM_ConcreteStair_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x2_01.SM_ConcreteStair_8x2_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteStair_8x4_01.SM_ConcreteStair_8x4_01"),
	};

	static const TCHAR* ConcreteBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_ConcreteConcaveRoundFoundation_8x1.Build_ConcreteConcaveRoundFoundation_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipeInCorner_Concrete_8x4.Build_DownQuarterPipeInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipeOutCorner_Concrete_8x4.Build_DownQuarterPipeOutCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_DownQuarterPipe_Concrete_8x4.Build_DownQuarterPipe_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x1.Build_Foundation_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x2.Build_Foundation_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x4.Build_Foundation_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x1.Build_InvertedRamp_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x2.Build_InvertedRamp_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_Concrete_8x4.Build_InvertedRamp_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x1.Build_InvertedRamp_DCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x2.Build_InvertedRamp_DCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_DCorner_Concrete_8x4.Build_InvertedRamp_DCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x1.Build_InvertedRamp_UCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x2.Build_InvertedRamp_UCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_InvertedRamp_UCorner_Concrete_8x4.Build_InvertedRamp_UCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Inverted_ConcreteFoundation_Convex_8x4.Build_Inverted_ConcreteFoundation_Convex_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeInCorner_Concrete_8x4.Build_QuarterPipeInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x1.Build_QuarterPipeMiddleInCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x2.Build_QuarterPipeMiddleInCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x4.Build_QuarterPipeMiddleInCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x1.Build_QuarterPipeMiddleOutCorner_Concrete_4x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x2.Build_QuarterPipeMiddleOutCorner_Concrete_4x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x4.Build_QuarterPipeMiddleOutCorner_Concrete_4x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x1.Build_QuarterPipeMiddle_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x2.Build_QuarterPipeMiddle_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x4.Build_QuarterPipeMiddle_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeOutCorner_Concrete_8x4.Build_QuarterPipeOutCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipe_Concrete_8x4.Build_QuarterPipe_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x1.Build_RampDouble_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x2.Build_RampDouble_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_RampDouble_Concrete_8x4.Build_RampDouble_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x1.Build_Ramp_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x2.Build_Ramp_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_Concrete_8x4.Build_Ramp_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x1.Build_Ramp_DownCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x2.Build_Ramp_DownCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_DownCorner_Concrete_8x4.Build_Ramp_DownCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x1.Build_Ramp_UpCorner_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x2.Build_Ramp_UpCorner_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Ramp_UpCorner_Concrete_8x4.Build_Ramp_UpCorner_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x1.Build_Stair_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x2.Build_Stair_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x4.Build_Stair_Concrete_8x4_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_DressedStoneFoundation.M_FF_DressedStoneFoundation"),
		MakeArrayView(ConcreteMeshPaths),
		MakeArrayView(ConcreteBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase);
		},
		TEXT("DressedStoneFoundations"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString StoneSmall(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256"));
	const FString StoneBig(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512"));
	static const TCHAR* StoneFoundationIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Concrete.MaterialDesc_Foundation_Concrete_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x1.Desc_Foundation_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x2.Desc_Foundation_Concrete_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x4.Desc_Foundation_Concrete_8x4_C"),
	};
	for (const TCHAR* DescPath : StoneFoundationIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, StoneSmall, StoneBig, TEXT("DressedStoneFoundations")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[DressedStoneFoundations]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyDressedStoneWallOverrides()
{
	static const TCHAR* ConcreteWallMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x1_01.SM_WallSetConcrete_8x1_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x2_Tris.SM_WallSetConcrete_8x2_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x4_Tris.SM_WallSetConcrete_8x4_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSetConcrete_8x8_Tris.SM_WallSetConcrete_8x8_Tris"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x4.SM_WallSet_Concrete_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x4_Corner.SM_WallSet_Concrete_8x4_Corner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_8x8_Corner.SM_WallSet_Concrete_8x8_Corner"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x4.SM_WallSet_Concrete_Angular_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x4_Inwards.SM_WallSet_Concrete_Angular_8x4_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x8.SM_WallSet_Concrete_Angular_8x8"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x8_Inwards.SM_WallSet_Concrete_Angular_8x8_Inwards"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CDoor_8x4.SM_WallSet_Concrete_CDoor_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole1_8x4_01.SM_WallSet_Concrete_CHole1_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole2_8x4_01.SM_WallSet_Concrete_CHole2_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_CHole3_8x4_01.SM_WallSet_Concrete_CHole3_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Gate_8x4.SM_WallSet_Concrete_Gate_8x4"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_SDoor_8x4_01.SM_WallSet_Concrete_SDoor_8x4_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Window_8x4_01.SM_WallSet_Concrete_Window_8x4_01"),
	};

	static const TCHAR* ConcreteWallBuildableClassPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x1.Build_Wall_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4.Build_Wall_Concrete_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_01.Build_Wall_Concrete_8x4_ConveyorHole_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_02.Build_Wall_Concrete_8x4_ConveyorHole_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_ConveyorHole_03.Build_Wall_Concrete_8x4_ConveyorHole_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Corner_01.Build_Wall_Concrete_8x4_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Corner_2.Build_Wall_Concrete_8x4_Corner_2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_01.Build_Wall_Concrete_8x4_Window_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_02.Build_Wall_Concrete_8x4_Window_02_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_03.Build_Wall_Concrete_8x4_Window_03_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_04.Build_Wall_Concrete_8x4_Window_04_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x8_Corner_01.Build_Wall_Concrete_8x8_Corner_01_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x8_Corner_2.Build_Wall_Concrete_8x8_Corner_2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Angular_8x4.Build_Wall_Concrete_Angular_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Angular_8x8.Build_Wall_Concrete_Angular_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_CDoor_8x4.Build_Wall_Concrete_CDoor_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x1.Build_Wall_Concrete_FlipTris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x2.Build_Wall_Concrete_FlipTris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x4.Build_Wall_Concrete_FlipTris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x8.Build_Wall_Concrete_FlipTris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Gate_8x4.Build_Wall_Concrete_Gate_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_SDoor_8x4.Build_Wall_Concrete_SDoor_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x1.Build_Wall_Concrete_Tris_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x2.Build_Wall_Concrete_Tris_8x2_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x4.Build_Wall_Concrete_Tris_8x4_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x8.Build_Wall_Concrete_Tris_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Curved_8x8.Build_Wall_Concrete_Tris_Curved_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Glass_8x8.Build_Wall_Concrete_Tris_Glass_8x8_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Inverted_Concrete_Tris_Curved_8x8.Build_Wall_Inverted_Concrete_Tris_Curved_8x8_C"),
	};

	int32 PatchedStaticMeshes = 0;
	int32 PatchedLightweightEntries = 0;
	const bool bPatchedMeshes = ApplyMaterialSetOverride(
		TEXT("/FantisFactory/Materials/M_FF_DressedStoneWall.M_FF_DressedStoneWall"),
		MakeArrayView(ConcreteWallMeshPaths),
		MakeArrayView(ConcreteWallBuildableClassPaths),
		[](const FString& MeshName) -> bool
		{
			return MeshName.StartsWith(TEXT("SM_WallSet"), ESearchCase::IgnoreCase)
				&& MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase);
		},
		TEXT("DressedStoneWalls"),
		PatchedStaticMeshes,
		PatchedLightweightEntries);

	int32 IconsPatched = 0;
	const FString WallSmall(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256"));
	const FString WallBig(TEXT("/FantisFactory/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512"));
	static const TCHAR* StoneWallIconDescPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Concrete.MaterialDesc_Wall_Concrete_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x1.Desc_Wall_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4.Desc_Wall_Concrete_8x4_C"),
	};
	for (const TCHAR* DescPath : StoneWallIconDescPaths)
	{
		if (ApplyDescriptorIconsByPath(DescPath, WallSmall, WallBig, TEXT("DressedStoneWalls")))
		{
			++IconsPatched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[DressedStoneWalls]: PatchedStaticMeshes=%d, PatchedLightweightEntries=%d, IconsPatched=%d."),
		PatchedStaticMeshes, PatchedLightweightEntries, IconsPatched);

	return bPatchedMeshes || IconsPatched > 0;
}

bool FFantisVisualPatcher::ApplySpirePhaseVisualCaches()
{
	auto LoadKeepSpireMesh = [](const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache) -> UStaticMesh*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load Spire mesh '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		OutCache = Loaded;
		return Loaded;
	};

	UStaticMesh* Phase1Mesh = LoadKeepSpireMesh(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireOfAscension_Phase1.SM_FF_SpireOfAscension_Phase1"),
		GCachedSpirePhase1Mesh);
	UStaticMesh* Phase2Mesh = LoadKeepSpireMesh(
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_SpireOfAscension_Phase2.SM_FF_SpireOfAscension_Phase2"),
		GCachedSpirePhase2Mesh);
	return IsValid(Phase1Mesh) && IsValid(Phase2Mesh);
}

bool FFantisVisualPatcher::ApplySpirePhaseVisual(AFGBuildableSpaceElevator* Elevator, const UFGGamePhase* CurrentPhase)
{
	if (!IsValid(Elevator) || IsRunningDedicatedServer())
	{
		return false;
	}

	if (!GCachedSpirePhase1Mesh.IsValid() || !GCachedSpirePhase2Mesh.IsValid())
	{
		ApplySpirePhaseVisualCaches();
	}

	const bool bUnlockPhase2 = CurrentPhase != nullptr
		&& FantisFactoryCore::IsSpirePhase2UnlockedForLastTier(CurrentPhase->mLastTierOfPhase);
	UStaticMesh* TargetMesh = bUnlockPhase2 ? GCachedSpirePhase2Mesh.Get() : GCachedSpirePhase1Mesh.Get();
	if (!IsValid(TargetMesh))
	{
		return false;
	}

	bool bSwapped = false;
	TArray<UStaticMeshComponent*> MeshComponents;
	Elevator->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const UStaticMesh* CurMesh = SMC->GetStaticMesh();
		const FString CurName = CurMesh ? CurMesh->GetName() : FString();
		if (CurMesh == TargetMesh)
		{
			SMC->EmptyOverrideMaterials();
			continue;
		}
		if (CurName.Equals(TEXT("SpaceElevator"), ESearchCase::IgnoreCase)
			|| CurName.StartsWith(TEXT("SM_FF_SpireOfAscension_Phase"), ESearchCase::IgnoreCase))
		{
			SMC->SetStaticMesh(TargetMesh);
			SMC->EmptyOverrideMaterials();
			SMC->MarkRenderStateDirty();
			if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
			{
				Proxy->mBlockColoring = true;
				Proxy->mBlockBuildableCustomizationUpdates = true;
			}
			bSwapped = true;
		}
	}

	if (bSwapped)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisVisualPatcher: Updated Spire of Ascension visual to %s (mLastTierOfPhase=%d)."),
			bUnlockPhase2 ? TEXT("Phase 2 Dark Stone Keep") : TEXT("Phase 1 Scaffolding"),
			CurrentPhase ? CurrentPhase->mLastTierOfPhase : -1);
	}
	return bSwapped;
}

void FFantisVisualPatcher::RefreshSpirePhaseVisuals(AFGGamePhaseManager* Manager)
{
	if (!IsValid(Manager) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	UWorld* World = Manager->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	const UFGGamePhase* CurrentPhase = Manager->GetCurrentGamePhase();
	for (TActorIterator<AFGBuildableSpaceElevator> It(World); It; ++It)
	{
		ApplySpirePhaseVisual(*It, CurrentPhase);
	}
}

bool FFantisVisualPatcher::ApplyFactoryLegsSettingsOverride()
{
	UStaticMesh* StoneLegMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"));
	UStaticMesh* StoneFootMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"));
	if (!IsValid(StoneLegMesh) || !IsValid(StoneFootMesh))
	{
		UE_LOG(LogFantisFactory, Warning,
			TEXT("FFantisVisualPatcher[FactoryLegsSettings]: Failed to load stone leg/foot meshes (Leg=%s, Foot=%s)."),
			StoneLegMesh ? TEXT("OK") : TEXT("NULL"), StoneFootMesh ? TEXT("OK") : TEXT("NULL"));
		return false;
	}

	auto KeepStaticMeshWithMaterials = [](UStaticMesh* Mesh)
	{
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	};
	KeepStaticMeshWithMaterials(StoneLegMesh);
	KeepStaticMeshWithMaterials(StoneFootMesh);

	int32 PatchedTargets = 0;
	auto ApplyToSettingsObj = [&](UFGFactorySettings* SettingsObj)
	{
		if (!IsValid(SettingsObj))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(SettingsObj);
		bool bChanged = false;
		if (SettingsObj->mLegMesh != StoneLegMesh)
		{
			SettingsObj->mLegMesh = StoneLegMesh;
			bChanged = true;
		}
		if (SettingsObj->mFootMesh != StoneFootMesh)
		{
			SettingsObj->mFootMesh = StoneFootMesh;
			bChanged = true;
		}
		if (bChanged)
		{
			++PatchedTargets;
		}
	};

	ApplyToSettingsObj(UFGFactorySettings::Get());

	if (UClass* BpSettingsClass = LoadClass<UObject>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/BP_FactorySettings.BP_FactorySettings_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(BpSettingsClass);
		ApplyToSettingsObj(Cast<UFGFactorySettings>(BpSettingsClass->GetDefaultObject()));
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[FactoryLegsSettings]: Patched %d FactorySettings objects with SM_FF_StoneFactoryLeg / SM_FF_StoneFactoryFoot."),
		PatchedTargets);
	return PatchedTargets > 0;
}

bool FFantisVisualPatcher::PatchFactoryLegsComponent(UFGFactoryLegsComponent* LegsComp, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(LegsComp))
	{
		return false;
	}

	bool bModified = false;
	if (Resolved.ReplacementLegMesh.IsValid() && LegsComp->mLegMeshOverride != Resolved.ReplacementLegMesh.Get())
	{
		LegsComp->mLegMeshOverride = Resolved.ReplacementLegMesh.Get();
		bModified = true;
	}
	if (Resolved.ReplacementFootMesh.IsValid() && LegsComp->mFootMeshOverride != Resolved.ReplacementFootMesh.Get())
	{
		LegsComp->mFootMeshOverride = Resolved.ReplacementFootMesh.Get();
		bModified = true;
	}
	return bModified;
}

void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable) || IsRunningDedicatedServer())
	{
		return;
	}

	const FFantisResolvedOverride* Resolved = GRuntimeOverridesByClass.Find(Buildable->GetClass());
	if (!Resolved || !Resolved->ReplacementMesh.IsValid())
	{
		return;
	}

	if (Resolved->bPatchConveyorBeltSplineMesh)
	{
		if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(Buildable))
		{
			Belt->mMesh = Resolved->ReplacementMesh.Get();
			Belt->mMeshLength = 200.0f;
		}
	}

	if (Resolved->bPatchConveyorLiftMeshes)
	{
		if (AFGBuildableConveyorLift* Lift = Cast<AFGBuildableConveyorLift>(Buildable))
		{
			PatchConveyorLiftMeshes(Lift, *Resolved);
		}
	}

	if (Resolved->bPatchTradingPostStages)
	{
		PatchTradingPostStages(Buildable, Resolved->ReplacementMesh.Get());
	}

	if (Resolved->ReplacementLegMesh.IsValid() || Resolved->ReplacementFootMesh.IsValid())
	{
		TArray<UFGFactoryLegsComponent*> LegsComponents;
		Buildable->GetComponents<UFGFactoryLegsComponent>(LegsComponents);
		for (UFGFactoryLegsComponent* LegsComp : LegsComponents)
		{
			PatchFactoryLegsComponent(LegsComp, *Resolved);
		}
	}

	if (Resolved->bVerifyLadderOverlap)
	{
		TArray<UFGLadderComponent*> LadderComponents;
		Buildable->GetComponents<UFGLadderComponent>(LadderComponents);
		for (UFGLadderComponent* LadderComp : LadderComponents)
		{
			if (IsValid(LadderComp))
			{
				LadderComp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				LadderComp->SetGenerateOverlapEvents(true);
			}
		}
	}

	TArray<UStaticMeshComponent*> MeshComponents;
	Buildable->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		PatchStaticMeshComponent(SMC, *Resolved);
	}

	if (Resolved->HideVanillaMeshNames.Num() > 0 || Resolved->HideVanillaSkeletalMeshNames.Num() > 0)
	{
		TArray<USkeletalMeshComponent*> SkelComponents;
		Buildable->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp))
			{
				continue;
			}
			PatchSkeletalMeshComponent(SkelComp, *Resolved);
			if (Resolved->HideVanillaMeshNames.Num() > 0)
			{
				const bool bAttachedToVat = SkelComp->GetAttachParent() && SkelComp->GetAttachParent()->IsA<UFGVertexAnimatedMeshComponent>();
				const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
				const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
				const bool bIsWireSkelAsset = !SkelName.IsEmpty()
					&& (SkelName.Contains(TEXT("Cable"), ESearchCase::IgnoreCase) || SkelName.Contains(TEXT("Wire"), ESearchCase::IgnoreCase));
				if (bAttachedToVat || bIsWireSkelAsset)
				{
					HideAndClearWireSkelComponent(SkelComp);
				}
			}
		}
	}

	if (AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Buildable))
	{
		OnFactoryProductionEffectsStarted(Factory, false);
	}

	if (AFGBuildableSpaceElevator* Elevator = Cast<AFGBuildableSpaceElevator>(Buildable))
	{
		if (AFGGamePhaseManager* PhaseMgr = AFGGamePhaseManager::Get(Elevator->GetWorld()))
		{
			ApplySpirePhaseVisual(Elevator, PhaseMgr->GetCurrentGamePhase());
		}
	}
}

bool FFantisVisualPatcher::ApplyEquipmentVisualCaches()
{
	auto LoadKeepEquipmentMesh = [](const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache) -> UStaticMesh*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load equipment mesh '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		for (const FStaticMaterial& MatSlot : Loaded->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		OutCache = Loaded;
		return Loaded;
	};

	UStaticMesh* StaffMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_ArchitectsStaff.SM_FF_ArchitectsStaff"),
		GCachedArchitectsStaffMesh);
	UStaticMesh* DredgeMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_HandDredgeRig.SM_FF_HandDredgeRig"),
		GCachedHandDredgeRigMesh);
	return IsValid(StaffMesh) && IsValid(DredgeMesh);
}

void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun* BuildGun)
{
	if (!IsValid(BuildGun) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedArchitectsStaffMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* StaffMesh = GCachedArchitectsStaffMesh.Get();
	if (!IsValid(StaffMesh))
	{
		return;
	}

	TArray<USkeletalMeshComponent*> SkelComponents;
	BuildGun->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (!SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| SkelName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase))
		{
			continue;
		}

		// Hide only the vanilla pistol mesh without propagating to attached replacement children
		SkelComp->SetVisibility(false, false);
		SkelComp->SetHiddenInGame(true, false);
		SkelComp->SetCastShadow(false);

		UStaticMeshComponent* StaffSMC = nullptr;
		for (USceneComponent* Child : SkelComp->GetAttachChildren())
		{
			if (UStaticMeshComponent* Candidate = Cast<UStaticMeshComponent>(Child))
			{
				if (Candidate->ComponentTags.Contains(FName(TEXT("FF_ArchitectsStaffMesh")))
					|| Candidate->GetName().StartsWith(TEXT("FF_ArchitectsStaffMesh")))
				{
					StaffSMC = Candidate;
					break;
				}
			}
		}

		if (!IsValid(StaffSMC))
		{
			const FName CompName = MakeUniqueObjectName(
				BuildGun,
				UStaticMeshComponent::StaticClass(),
				TEXT("FF_ArchitectsStaffMesh"));
			StaffSMC = NewObject<UStaticMeshComponent>(BuildGun, CompName);
			if (!IsValid(StaffSMC))
			{
				continue;
			}
			StaffSMC->ComponentTags.AddUnique(FName(TEXT("FF_ArchitectsStaffMesh")));
			StaffSMC->SetStaticMesh(StaffMesh);
			StaffSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			StaffSMC->SetGenerateOverlapEvents(false);
			StaffSMC->SetOnlyOwnerSee(SkelComp->bOnlyOwnerSee);
			StaffSMC->SetOwnerNoSee(SkelComp->bOwnerNoSee);
			StaffSMC->SetupAttachment(SkelComp);
			StaffSMC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
			StaffSMC->SetRelativeScale3D(FVector::OneVector);
			StaffSMC->RegisterComponent();
		}
		else
		{
			StaffSMC->SetOnlyOwnerSee(SkelComp->bOnlyOwnerSee);
			StaffSMC->SetOwnerNoSee(SkelComp->bOwnerNoSee);
			StaffSMC->SetVisibility(true, false);
			StaffSMC->SetHiddenInGame(false, false);
		}
	}
}

void FFantisVisualPatcher::OnPortableMinerBeginPlay(AFGPortableMiner* Miner)
{
	if (!IsValid(Miner) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedHandDredgeRigMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* DredgeMesh = GCachedHandDredgeRigMesh.Get();
	if (!IsValid(DredgeMesh))
	{
		return;
	}

	// Hide vanilla skeletal miner visuals while leaving collision/use boxes active for E-interact
	TArray<USkeletalMeshComponent*> SkelComponents;
	Miner->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		SkelComp->SetVisibility(false, false);
		SkelComp->SetHiddenInGame(true, false);
		SkelComp->SetCastShadow(false);
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Miner->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* Existing : StaticComponents)
	{
		if (IsValid(Existing)
			&& (Existing->GetFName() == FName(TEXT("FF_HandDredgeRigMesh"))
				|| Existing->ComponentTags.Contains(FName(TEXT("FF_HandDredgeRigMesh")))))
		{
			Existing->SetVisibility(true, false);
			Existing->SetHiddenInGame(false, false);
			return;
		}
	}

	USceneComponent* Root = Miner->GetRootComponent();
	if (!IsValid(Root))
	{
		return;
	}

	if (UStaticMeshComponent* DredgeSMC = NewObject<UStaticMeshComponent>(Miner, TEXT("FF_HandDredgeRigMesh")))
	{
		DredgeSMC->ComponentTags.AddUnique(FName(TEXT("FF_HandDredgeRigMesh")));
		DredgeSMC->SetStaticMesh(DredgeMesh);
		DredgeSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		DredgeSMC->SetGenerateOverlapEvents(false);
		DredgeSMC->SetupAttachment(Root);
		DredgeSMC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		DredgeSMC->SetRelativeScale3D(FVector::OneVector);
		DredgeSMC->RegisterComponent();
	}
}
#else
bool FFantisVisualPatcher::ApplySingleOverride(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::ApplyMaterialSetOverride(const TCHAR*, TArrayView<const TCHAR* const>, TArrayView<const TCHAR* const>, TFunctionRef<bool(const FString&)>, const TCHAR*, int32&, int32&) { return false; }
bool FFantisVisualPatcher::ApplyFoundationMaterialOverrides() { return false; }
bool FFantisVisualPatcher::ApplyWallMaterialOverrides() { return false; }
bool FFantisVisualPatcher::ApplyDressedStoneFoundationOverrides() { return false; }
bool FFantisVisualPatcher::ApplyDressedStoneWallOverrides() { return false; }
bool FFantisVisualPatcher::ApplyFactoryLegsSettingsOverride() { return false; }
bool FFantisVisualPatcher::PatchFactoryLegsComponent(UFGFactoryLegsComponent*, const FFantisResolvedOverride&) { return false; }
bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent*, const FFantisResolvedOverride&) { return false; }
bool FFantisVisualPatcher::PatchSkeletalMeshComponent(USkeletalMeshComponent*, const FFantisResolvedOverride&) { return false; }
int32 FFantisVisualPatcher::PatchConveyorLiftMeshes(AFGBuildableConveyorLift*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchTradingPostStages(UObject*, UStaticMesh*) { return 0; }
int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchLightweightInstances(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchDecoratorFogPlanes(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent*, const FFantisResolvedOverride&) {}
bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::ApplyDescriptorIconsByPath(const FString&, const FString&, const FString&, const FString&) { return false; }
void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable*) {}
void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory*, bool) {}
bool FFantisVisualPatcher::ApplyEquipmentVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplySpirePhaseVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplySpirePhaseVisual(AFGBuildableSpaceElevator*, const UFGGamePhase*) { return false; }
void FFantisVisualPatcher::RefreshSpirePhaseVisuals(AFGGamePhaseManager*) {}
void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun*) {}
void FFantisVisualPatcher::OnPortableMinerBeginPlay(AFGPortableMiner*) {}
#endif
