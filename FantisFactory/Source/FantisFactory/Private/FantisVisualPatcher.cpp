#include "FantisVisualPatcher.h"

#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "FantisProgressionContent.h"
#include "UI/FantisIconPatcher.h"

#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableBlueprintDesigner.h"
#include "Buildables/FGBuildableCalendar.h"
#include "Buildables/FGBuildableConveyorBelt.h"
#include "Buildables/FGBuildableConveyorLift.h"
#include "Buildables/FGBuildableElevator.h"
#include "Buildables/FGBuildableElevatorFloorStop.h"
#include "Buildables/FGBuildableFactory.h"
#include "Buildables/FGBuildablePassthroughBase.h"
#include "Buildables/FGBuildablePipeBase.h"
#include "Buildables/FGBuildablePole.h"
#include "Buildables/FGBuildableRailroadSignal.h"
#include "Buildables/FGBuildableRailroadTrack.h"
#include "Buildables/FGBuildableSpaceElevator.h"
#include "Buildables/FGBuildableTradingPost.h"
#include "Buildables/FGBuildableWallPassthrough.h"
#include "FGElevatorCabin.h"
#include "FGElevatorTypes.h"
#include "FGRailroadSignalBlock.h"
#include "ComponentReregisterContext.h"
#include "Components/BoxComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/CollisionProfile.h"
#include "Engine/InheritableComponentHandler.h"
#include "Engine/Level.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FGBackgroundThread.h"
#include "FGBuildablePipelineFlowIndicator.h"
#include "FGBuildablePolePipe.h"
#include "FGColoredInstanceMeshProxy.h"
#include "FGFactoryColoringTypes.h"
#include "FGCrashSiteBaseActor.h"
#include "FGCrashSiteDebris.h"
#include "FGCrashSiteDebrisActor.h"
#include "FGDecorationTemplate.h"
#include "FGDropPod.h"
#include "FGEventSubsystem.h"
#include "FGFactoryLegsComponent.h"
#include "FGFactorySettings.h"
#include "FGGamePhase.h"
#include "FGGamePhaseManager.h"
#include "FGLadderComponent.h"
#include "FGProductionIndicatorInstanceComponent.h"
#include "FGVertexAnimatedMeshComponent.h"
#include "InstanceData.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectHash.h"
#include "UObject/UObjectIterator.h"
#include "UObject/UnrealType.h"

#if !UE_SERVER
#include "AkAudioEvent.h"
#include "AkComponent.h"
#include "FantisAudioPatcher.h"
#include "FantisNarrativeCore.h"
#include "FantisNarrativePatcher.h"
#include "FGProjectAssembly.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Buildables/FGBuildablePipeReservoir.h"
#include "Buildables/FGBuildablePortalBase.h"
#include "Buildables/FGBuildablePowerStorage.h"
#include "FGFreightWagon.h"
#include "FGLocomotive.h"
#include "FGRailroadVehicle.h"
#include "Animation/AnimSequence.h"
#include "Components/AudioComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Equipment/FGBuildGun.h"
#include "Equipment/FGChargedWeapon.h"
#include "Equipment/FGEquipmentStunSpear.h"
#include "Equipment/FGHoverPack.h"
#include "Equipment/FGObjectScanner.h"
#include "Equipment/FGResourceScanner.h"
#include "Equipment/FGWeapon.h"
#include "Equipment/FGWeaponState.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "Components/SceneComponent.h"
#include "FGBoomBoxPlayer.h"
#include "FGEquipmentChild.h"
#include "FGCharacterPlayer.h"
#include "FGDroneVehicle.h"
#include "Hologram/FGBuildableDroneHologram.h"
#include "FGBuildableSubsystem.h"
#include "FGBuildablePowerBooster.h"
#include "FGCustomizationRecipe.h"
#include "Buildables/FFBuildableWindmill.h"
#include "Components/PostProcessComponent.h"
#include "FGItemPickup.h"
#include "FGItemPickup_Spawnable.h"
#include "Hologram/FGHologram.h"
#include "InputCoreTypes.h"
#include "FGManta.h"
#include "FGPipeConnectionComponent.h"
#include "FGPortableMiner.h"
#include "Equipment/FGPortableMinerDispenser.h"
#include "FGProjectile.h"
#include "FGRecipe.h"
#include "FGStartingPod.h"
#include "FGTextRenderer.h"
#include "Particles/ParticleSystem.h"
#include "Particles/ParticleSystemComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Hologram/FGRailroadVehicleHologram.h"
#include "Hologram/FGTradingPostHologram.h"
#include "Hologram/FGWheeledVehicleHologram.h"
#include "Resources/FGItemDescriptor.h"
#include "TimerManager.h"
#include "FGInventoryComponent.h"
#include "WheeledVehicles/FGWheeledVehicle.h"
#include "WheeledVehicles/FGWheeledVehicleIdentifier.h"
#include "WheeledVehicles/FGWheeledVehicleProxyActor.h"
#include "FantisTitleScreenDiorama.inl"
#include "FantisArchVariantIcons.inl"
#endif
#include "FGAttachmentPoint.h"
#include "FantisWalkwaySnapPoints.inl"

struct FFantisResolvedOverride
{
	FName Id;
	FString PrimaryVanillaMeshName;
	TArray<FString> HideVanillaMeshNames;
	TWeakObjectPtr<UStaticMesh> ReplacementMesh;
	TWeakObjectPtr<UStaticMesh> HiddenVfxProxyMesh;
	bool bBlockVanillaColoring = false;
	bool bPatchConveyorBeltSplineMesh = false;
	bool bSuppressDecoratorFogPlanes = false;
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
	bool bOverrideLadderTransform = false;
	bool bSpawnLadderIfMissing = false;
	FVector LadderRelativeLocation = FVector::ZeroVector;
	FRotator LadderRelativeRotation = FRotator::ZeroRotator;
	FVector LadderBoxExtent = FVector::ZeroVector;
	TMap<FString, TWeakObjectPtr<UStaticMesh>> SecondaryMeshReplacements;
	bool bPatchPipelineSplineMesh = false;
	TWeakObjectPtr<UStaticMesh> ReplacementPipeSupportHeadMesh;
	TWeakObjectPtr<UStaticMesh> PassthroughMidMesh;
	bool bOwnClassBlueprintOnly = false;
	bool bDisableVatSfx = false;
	TArray<FString> SuppressVfxPropertyNames;
	bool bPatchRailroadTrackSplineMesh = false;
	TWeakObjectPtr<UStaticMesh> LeftHandedSignalMesh;
	TArray<TWeakObjectPtr<UStaticMesh>> PoleVariationMeshes;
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

void ConfigureColorProxy(UStaticMeshComponent* SMC, bool bBlockColoring)
{
	if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
	{
		Proxy->mBlockColoring = bBlockColoring;
		Proxy->mBlockBuildableCustomizationUpdates = bBlockColoring;
		constexpr int32 kMinColorDataFloats = static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne);
		if (!bBlockColoring && Proxy->GetNumCustomDataFloats() < kMinColorDataFloats)
		{
			Proxy->SetNumCustomDataFloats(kMinColorDataFloats);
		}
	}
}

TSet<FName> GAppliedOverrideIds;
TMap<TWeakObjectPtr<UClass>, FFantisResolvedOverride> GRuntimeOverridesByClass;

const FFantisResolvedOverride* FindResolvedPoleOverride(UClass* BuildClass)
{
	for (UClass* Cls = BuildClass; Cls && Cls->IsChildOf(AFGBuildablePole::StaticClass()); Cls = Cls->GetSuperClass())
	{
		if (const FFantisResolvedOverride* Found = GRuntimeOverridesByClass.Find(Cls))
		{
			if (Found->PoleVariationMeshes.Num() > 0)
			{
				return Found;
			}
		}
	}
	return nullptr;
}

int32 PatchPoleVariationsOnObject(AFGBuildablePole* PoleObj, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(PoleObj))
	{
		return 0;
	}
	int32 Patched = 0;
	if (Resolved.PoleVariationMeshes.Num() > 0)
	{
		for (int32 Idx = 0; Idx < PoleObj->mPoleVariations.Num(); ++Idx)
		{
			const int32 SrcIdx = FMath::Min(Idx, Resolved.PoleVariationMeshes.Num() - 1);
			if (UStaticMesh* PoleMesh = Resolved.PoleVariationMeshes[SrcIdx].Get())
			{
				if (PoleObj->mPoleVariations[Idx].StaticMesh != PoleMesh)
				{
					PoleObj->mPoleVariations[Idx].StaticMesh = PoleMesh;
					++Patched;
				}
			}
		}
	}
	if (Resolved.ReplacementPipeSupportHeadMesh.IsValid())
	{
		if (AFGBuildablePolePipe* PipePole = Cast<AFGBuildablePolePipe>(PoleObj))
		{
			UStaticMesh* HeadMesh = Resolved.ReplacementPipeSupportHeadMesh.Get();
			if (PipePole->mSupportMeshInstanceData.StaticMesh != HeadMesh)
			{
				PipePole->mSupportMeshInstanceData.StaticMesh = HeadMesh;
				++Patched;
			}
		}
	}
	return Patched;
}

void PatchPoleComponentsOnActor(AActor* Actor, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(Actor) || Resolved.PoleVariationMeshes.Num() == 0)
	{
		return;
	}
	TArray<UStaticMeshComponent*> StaticComps;
	Actor->GetComponents<UStaticMeshComponent>(StaticComps);
	for (UStaticMeshComponent* SMC : StaticComps)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const UStaticMesh* CurSM = SMC->GetStaticMesh();
		const FString MeshName = CurSM ? CurSM->GetName() : FString();
		if (MeshName.StartsWith(TEXT("SM_ConveyorPole"), ESearchCase::IgnoreCase)
			|| MeshName.StartsWith(TEXT("SM_HyperTubePole"), ESearchCase::IgnoreCase))
		{
			int32 VarIdx = Resolved.PoleVariationMeshes.Num() - 1;
			if (MeshName.EndsWith(TEXT("_01")))
			{
				VarIdx = 0;
			}
			else if (MeshName.EndsWith(TEXT("_02")))
			{
				VarIdx = 1;
			}
			else if (MeshName.EndsWith(TEXT("_03")))
			{
				VarIdx = 2;
			}
			VarIdx = FMath::Clamp(VarIdx, 0, Resolved.PoleVariationMeshes.Num() - 1);
			if (UStaticMesh* CustomPoleMesh = Resolved.PoleVariationMeshes[VarIdx].Get())
			{
				if (CurSM != CustomPoleMesh)
				{
					SMC->SetStaticMesh(CustomPoleMesh);
					if (!IsRunningDedicatedServer())
					{
						SMC->EmptyOverrideMaterials();
					}
				}
			}
		}
		else if (Resolved.ReplacementPipeSupportHeadMesh.IsValid()
			&& (MeshName.Contains(TEXT("PipeSupport"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("HyperTubeSupport"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("PipelineSupport"), ESearchCase::IgnoreCase)))
		{
			UStaticMesh* HeadMesh = Resolved.ReplacementPipeSupportHeadMesh.Get();
			if (CurSM != HeadMesh)
			{
				SMC->SetStaticMesh(HeadMesh);
				if (!IsRunningDedicatedServer())
				{
					SMC->EmptyOverrideMaterials();
				}
			}
		}
	}
}

void RefreshAllPoleVariationOverrides()
{
	TArray<TPair<UClass*, const FFantisResolvedOverride*>> BasePoleOverrides;
	for (const TPair<TWeakObjectPtr<UClass>, FFantisResolvedOverride>& Pair : GRuntimeOverridesByClass)
	{
		if (Pair.Key.IsValid() && Pair.Value.PoleVariationMeshes.Num() > 0)
		{
			BasePoleOverrides.Add({ Pair.Key.Get(), &Pair.Value });
		}
	}
	if (BasePoleOverrides.Num() == 0)
	{
		return;
	}

	int32 CdosPatched = 0;
	for (const TPair<UClass*, const FFantisResolvedOverride*>& Entry : BasePoleOverrides)
	{
		if (AFGBuildablePole* BaseCDO = Cast<AFGBuildablePole>(Entry.Key->GetDefaultObject()))
		{
			if (PatchPoleVariationsOnObject(BaseCDO, *Entry.Value) > 0)
			{
				++CdosPatched;
			}
		}
	}

	for (TObjectIterator<UClass> It; It; ++It)
	{
		UClass* Cls = *It;
		if (!IsValid(Cls) || Cls->HasAnyClassFlags(CLASS_Abstract) || !Cls->IsChildOf(AFGBuildablePole::StaticClass()))
		{
			continue;
		}
		if (GRuntimeOverridesByClass.Contains(Cls))
		{
			continue;
		}
		if (const FFantisResolvedOverride* BaseResolved = FindResolvedPoleOverride(Cls))
		{
			if (AFGBuildablePole* SubCDO = Cast<AFGBuildablePole>(Cls->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(Cls);
				FFantisFactoryModule::KeepAssetAlive(SubCDO);
				if (PatchPoleVariationsOnObject(SubCDO, *BaseResolved) > 0)
				{
					++CdosPatched;
				}
			}
		}
	}

	if (CdosPatched > 0)
	{
		UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher[Poles]: Refreshed %d pole CDO variation tables."), CdosPatched);
	}
}

void HideDropPodDecals(AActor* DropPod)
{
	if (!IsValid(DropPod))
	{
		return;
	}
	TArray<UDecalComponent*> Decals;
	DropPod->GetComponents<UDecalComponent>(Decals);
	for (UDecalComponent* Decal : Decals)
	{
		if (IsValid(Decal))
		{
			Decal->SetVisibility(false);
			Decal->SetHiddenInGame(true);
		}
	}
}
FDelegateHandle GBuildableBeginPlayHandle;
FDelegateHandle GBuildableAfterBeginPlayHandle;
FDelegateHandle GCreateAttachmentPointsHandle;
FDelegateHandle GGamePhaseBeginPlayHandle;
FDelegateHandle GGamePhaseUpdateHandle;
FDelegateHandle GGamePhaseCompletedHandle;
FDelegateHandle GDropPodBeginPlayHandle;
FDelegateHandle GCrashSiteDebrisActorBeginPlayHandle;
FDelegateHandle GCrashSiteDebrisBeginPlayHandle;
FDelegateHandle GLevelAddedToWorldHandle;
FDelegateHandle GElevatorCabinBeginPlayHandle;
TWeakObjectPtr<UStaticMesh> GTradingPostStageMeshes[6];
TWeakObjectPtr<UStaticMesh> GCachedElevatorShaft1mMesh;
TWeakObjectPtr<UStaticMesh> GCachedElevatorShaft4mMesh;
TWeakObjectPtr<UStaticMesh> GCachedElevatorCapMesh;
TWeakObjectPtr<UStaticMesh> GCachedElevatorCabinMesh;
TWeakObjectPtr<UStaticMesh> GCachedElevatorConsoleMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase1Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase2Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase3Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase4Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpirePhase5Mesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireBlueprintTableMesh;
TWeakObjectPtr<UStaticMesh> GCachedCrashSiteVesselMesh;
TWeakObjectPtr<UStaticMesh> GCachedWreckDebrisMeshes[4];
bool GbHooksInstalled = false;
bool GbAppliedFactoryLegsSettings = false;
bool GbAppliedSeamlessStoneFoundations = false;
bool GbAppliedSpirePhaseCaches = false;
bool GbAppliedDropPodCaches = false;
bool GbAppliedElevatorVisuals = false;

UStaticMesh* LoadAndKeepStaticMeshAsset(const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache, const TCHAR* ContextLabel)
{
	if (OutCache.IsValid())
	{
		return OutCache.Get();
	}
	UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load %s mesh '%s'."), ContextLabel, AssetPath);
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
	OutCache = Loaded;
	return Loaded;
}

void HideMeshRenderPassKeepVisibility(UMeshComponent* MeshComp)
{
	if (!IsValid(MeshComp))
	{
		return;
	}
	MeshComp->SetRenderInMainPass(false);
	MeshComp->SetRenderInDepthPass(false);
	MeshComp->SetRenderCustomDepth(false);
	MeshComp->SetCastShadow(false);
	MeshComp->bCastDynamicShadow = false;
	MeshComp->bCastStaticShadow = false;
	MeshComp->bAffectDynamicIndirectLighting = false;
	MeshComp->bAffectDistanceFieldLighting = false;
	MeshComp->bVisibleInRayTracing = false;
	MeshComp->bVisibleInReflectionCaptures = false;
}

void HideMeshRenderPassOnly(UMeshComponent* MeshComp)
{
	if (!IsValid(MeshComp))
	{
		return;
	}
	HideMeshRenderPassKeepVisibility(MeshComp);
	MeshComp->SetVisibility(false, false);
	MeshComp->SetHiddenInGame(true, false);
}

int32 PatchBlueprintDesignerMeshes(AFGBuildable* Buildable, const FFantisResolvedOverride& Resolved)
{
	AFGBuildableBlueprintDesigner* Designer = Cast<AFGBuildableBlueprintDesigner>(Buildable);
	if (!IsValid(Designer))
	{
		return 0;
	}

	int32 Patched = 0;
	if (const TWeakObjectPtr<UStaticMesh>* FoundFloorTile = Resolved.SecondaryMeshReplacements.Find(TEXT("SM_BlueprintDesigner_BaseCenter_01")))
	{
		if (UStaticMesh* FloorTileMesh = FoundFloorTile->Get())
		{
			if (Designer->mFloorMeshTile != FloorTileMesh)
			{
				Designer->mFloorMeshTile = FloorTileMesh;
				++Patched;
			}
			if (IsValid(Designer->mFloorMeshComponent))
			{
				if (Designer->mFloorMeshComponent->GetStaticMesh() != FloorTileMesh)
				{
					Designer->mFloorMeshComponent->SetStaticMesh(FloorTileMesh);
					++Patched;
				}
				if (!IsRunningDedicatedServer())
				{
					Designer->mFloorMeshComponent->EmptyOverrideMaterials();
				}
			}
		}
	}

	if (IsValid(Designer->mTerminalMesh))
	{
		if (UStaticMesh* LecternMesh = Resolved.ReplacementMesh.Get())
		{
			if (Designer->mTerminalMesh->GetStaticMesh() != LecternMesh)
			{
				Designer->mTerminalMesh->SetStaticMesh(LecternMesh);
				++Patched;
			}
			if (!IsRunningDedicatedServer())
			{
				Designer->mTerminalMesh->EmptyOverrideMaterials();
			}
			ConfigureColorProxy(Designer->mTerminalMesh, Resolved.bBlockVanillaColoring);
		}
	}

	return Patched;
}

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

void EnsureTradingPostStageMeshesLoaded(UStaticMesh* Stage6Fallback)
{
	static const TCHAR* kStageMeshPaths[6] = {
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB_Stg01.SM_FF_TheKeep_HUB_Stg01"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB_Stg02.SM_FF_TheKeep_HUB_Stg02"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB_Stg03.SM_FF_TheKeep_HUB_Stg03"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB_Stg04.SM_FF_TheKeep_HUB_Stg04"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB_Stg05.SM_FF_TheKeep_HUB_Stg05"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB.SM_FF_TheKeep_HUB"),
	};

	for (int32 i = 0; i < 6; ++i)
	{
		if (GTradingPostStageMeshes[i].IsValid())
		{
			continue;
		}
		UStaticMesh* LoadedMesh = (i == 5 && IsValid(Stage6Fallback))
			? Stage6Fallback
			: LoadObject<UStaticMesh>(nullptr, kStageMeshPaths[i]);
		if (IsValid(LoadedMesh))
		{
			FFantisFactoryModule::KeepAssetAlive(LoadedMesh);
			if (!IsRunningDedicatedServer())
			{
				for (const FStaticMaterial& MatSlot : LoadedMesh->GetStaticMaterials())
				{
					FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
				}
			}
			GTradingPostStageMeshes[i] = LoadedMesh;
		}
		else if (IsValid(Stage6Fallback))
		{
			GTradingPostStageMeshes[i] = Stage6Fallback;
		}
	}
}

UStaticMesh* ResolveTradingPostStageMeshForLevel(int32 Level, UStaticMesh* Fallback)
{
	EnsureTradingPostStageMeshesLoaded(Fallback);
	int32 SlotIdx = 0;
	if (Level <= 0)
	{
		SlotIdx = 0;
	}
	else if (Level == 1)
	{
		SlotIdx = 1;
	}
	else if (Level == 2)
	{
		SlotIdx = 2;
	}
	else if (Level == 3)
	{
		SlotIdx = 3;
	}
	else if (Level == 4 || Level == 5)
	{
		SlotIdx = 4;
	}
	else
	{
		SlotIdx = 5;
	}
	return GTradingPostStageMeshes[SlotIdx].IsValid() ? GTradingPostStageMeshes[SlotIdx].Get() : Fallback;
}

UStaticMesh* ResolveTradingPostStageMeshFromVanillaName(const FString& MeshName, UStaticMesh* Fallback)
{
	EnsureTradingPostStageMeshesLoaded(Fallback);
	int32 StageNum = 6;
	for (int32 n = 1; n <= 6; ++n)
	{
		const FString Token = FString::Printf(TEXT("SM_Hub_Stg_0%d"), n);
		if (MeshName.StartsWith(Token, ESearchCase::IgnoreCase))
		{
			StageNum = n;
			break;
		}
	}
	const int32 SlotIdx = FMath::Clamp(StageNum - 1, 0, 5);
	return GTradingPostStageMeshes[SlotIdx].IsValid() ? GTradingPostStageMeshes[SlotIdx].Get() : Fallback;
}

UStaticMesh* SelectWreckDebrisMesh(const FString& VanillaMeshName)
{
	int32 Index = -1;
	if (VanillaMeshName.Contains(TEXT("01")) || VanillaMeshName.Contains(TEXT("05")))
	{
		Index = 0;
	}
	else if (VanillaMeshName.Contains(TEXT("02")) || VanillaMeshName.Contains(TEXT("06")))
	{
		Index = 1;
	}
	else if (VanillaMeshName.Contains(TEXT("03")) || VanillaMeshName.Contains(TEXT("07")))
	{
		Index = 2;
	}
	else if (VanillaMeshName.Contains(TEXT("04")) || VanillaMeshName.Contains(TEXT("08")))
	{
		Index = 3;
	}
	else
	{
		Index = static_cast<int32>(GetTypeHash(VanillaMeshName) % 4u);
	}
	return GCachedWreckDebrisMeshes[Index].Get();
}

/**
 * Replaces a StaticMeshComponent's mesh even when its Mobility is Static by
 * temporarily unregistering via FComponentReregisterContext.
 */
bool ForceReplaceStaticMesh(
	UStaticMeshComponent* SMC,
	UStaticMesh* NewMesh,
	const bool bClearOverrideMaterials,
	const bool bRescaleIfSmaller = false)
{
	if (!IsValid(SMC) || !IsValid(NewMesh))
	{
		return false;
	}
	const UStaticMesh* OldMesh = SMC->GetStaticMesh();
	if (OldMesh == NewMesh)
	{
		return false;
	}
	{
		FComponentReregisterContext ReregisterContext(SMC);
		SMC->SetStaticMesh(NewMesh);
		if (bClearOverrideMaterials && !IsRunningDedicatedServer())
		{
			SMC->EmptyOverrideMaterials();
		}
		if (bRescaleIfSmaller && IsValid(OldMesh) && !SMC->IsA<UInstancedStaticMeshComponent>())
		{
			const float OldRadius = FMath::Max(1.0f, OldMesh->GetBounds().SphereRadius);
			const float NewRadius = FMath::Max(1.0f, NewMesh->GetBounds().SphereRadius);
			if (NewRadius > 1.35f * OldRadius)
			{
				const float ScaleRatio = FMath::Clamp(OldRadius / NewRadius, 0.08f, 1.0f);
				SMC->SetRelativeScale3D(SMC->GetRelativeScale3D() * ScaleRatio);
			}
		}
	}
	return SMC->GetStaticMesh() == NewMesh;
}

int32 PatchCrashSiteStaticMeshesOnActor(AActor* Actor, UStaticMesh* CrashVesselMesh)
{
	if (!IsValid(Actor))
	{
		return 0;
	}
	int32 Patched = 0;
	TArray<UStaticMeshComponent*> StaticComponents;
	Actor->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const UStaticMesh* VanillaSM = SMC->GetStaticMesh();
		if (!IsValid(VanillaSM))
		{
			continue;
		}
		const FString MeshPath = VanillaSM->GetPathName();
		if (MeshPath.StartsWith(TEXT("/FantisFactory/")))
		{
			continue;
		}
		const FString MeshName = VanillaSM->GetName();
		if (MeshName.Equals(TEXT("DropPod"), ESearchCase::IgnoreCase)
			&& MeshPath.Contains(TEXT("/DropPod/"), ESearchCase::IgnoreCase))
		{
			if (IsValid(CrashVesselMesh) && ForceReplaceStaticMesh(SMC, CrashVesselMesh, true, false))
			{
				++Patched;
			}
		}
		else if (MeshName.StartsWith(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase))
		{
			if (UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName))
			{
				if (ForceReplaceStaticMesh(SMC, Replacement, true, true))
				{
					++Patched;
				}
			}
		}
	}
	return Patched;
}

#if !UE_SERVER
FDelegateHandle GStartProductionEffectsHandle;
FDelegateHandle GStartIdlingEffectsHandle;
FDelegateHandle GStopProductionEffectsHandle;
FDelegateHandle GBuildGunBeginPlayHandle;
FDelegateHandle GItemPickupSpawnableBeginPlayHandle;
FDelegateHandle GItemPickupBeginPlayHandle;
FDelegateHandle GBuildGunEquipHandle;
FDelegateHandle GBuildGunUnEquipHandle;
FDelegateHandle GBuildGunGotoDismantleHandle;
FDelegateHandle GBuildGunGotoBuildHandle;
FDelegateHandle GBuildGunGotoPaintHandle;
FDelegateHandle GBuildGunGotoMenuHandle;
FDelegateHandle GEquipmentBeginPlayHandle;
FDelegateHandle GEquipmentEquipHandle;
FDelegateHandle GEquipmentUnEquipHandle;
FDelegateHandle GWeaponEquipHandle;
FDelegateHandle GWeaponInitMagHandle;
FDelegateHandle GWeaponOnRepMagObjHandle;
FDelegateHandle GBoomBoxBeginPlayHandle;
FDelegateHandle GBoomBoxSetModeHandle;
FDelegateHandle GBoomBoxModeChangedHandle;
FDelegateHandle GBoomBoxUpdateCamMatsHandle;
FDelegateHandle GProjectilePostInitHandle;
FDelegateHandle GProjectileExplodeHandle;
FDelegateHandle GChargedWeaponSecFireHandle;
FDelegateHandle GStunSpearEquipHandle;
FDelegateHandle GStunSpearUnEquipHandle;
FDelegateHandle GEquipmentSetVisHandle;
FDelegateHandle GEquipmentPostCamModeHandle;
FDelegateHandle GEquipChildBeginPlayHandle;
FDelegateHandle GEquipChildEquipHandle;
FDelegateHandle GEquipChildUnEquipHandle;
FDelegateHandle GEquipChildSetVisHandle;
FDelegateHandle GPortableMinerBeginPlayHandle;
FDelegateHandle GGamePhaseOnRepHandle;
FDelegateHandle GGamePhaseCompletedOnRepHandle;
FDelegateHandle GWheeledVehicleBeginPlayHandle;
FDelegateHandle GWheeledVehicleProxyBeginPlayHandle;
FDelegateHandle GWheeledVehicleHologramBeginPlayHandle;
FDelegateHandle GRailroadSignalApplyStateHandle;
FDelegateHandle GRailroadSignalBuildFinishedHandle;
FDelegateHandle GRailroadSignalLegacyBuildFinishedHandle;
FDelegateHandle GRailroadVehicleBeginPlayHandle;
FDelegateHandle GRailroadVehicleHologramBeginPlayHandle;
FDelegateHandle GDroneVehicleBeginPlayHandle;
FDelegateHandle GDroneHologramBeginPlayHandle;
FDelegateHandle GTradingPostHologramBeginPlayHandle;
FDelegateHandle GStartingPodBeginPlayHandle;
FDelegateHandle GVisualStartingPodSetupAfterHandle;
FDelegateHandle GStartingPodEndAfterHandle;
FDelegateHandle GMantaBeginPlayHandle;
FDelegateHandle GProjectAssemblyBeginPlayHandle;
FDelegateHandle GProjectAssemblyEndPlayHandle;
FDelegateHandle GProjectAssemblyPhaseChangedHandle;
FDelegateHandle GProjectAssemblyRepMovingHandle;
FDelegateHandle GFactoryLegacyBuildFinishedHandle;
FDelegateHandle GFactoryBuildFinishedHandle;
FDelegateHandle GSpaceElevatorSetStateHandle;
FDelegateHandle GSpaceElevatorRepStateHandle;
FDelegateHandle GSpaceElevatorUpgradeTimerHandle;
FDelegateHandle GPlayerBeginPlayHandle;
FDelegateHandle GBeltSetupAbstractInstancesHandle;
FDelegateHandle GPipeSetupAbstractInstancesHandle;

float ComputePaintActiveFromArray(const TArray<float>& Data)
{
	if (Data.Num() < 11)
	{
		return 0.0f;
	}
	return FantisFactoryCore::IsFantisPaintActive(
		Data[0],
		Data[1],
		Data[2],
		Data[3],
		Data[4],
		Data[5],
		Data[10],
		Data[9])
		? 1.0f
		: 0.0f;
}

void NeutralizeUnpaintedSplineInstances(const FFactoryCustomizationData& CustomizationData, TArray<FInstanceData>& Instances)
{
	for (FInstanceData& Inst : Instances)
	{
		const float Active = (Inst.DefaultPerInstanceCustomData.Num() >= 11)
			? ComputePaintActiveFromArray(Inst.DefaultPerInstanceCustomData)
			: ComputePaintActiveFromArray(CustomizationData.Data);
		if (Active < 0.5f && Inst.DefaultPerInstanceCustomData.Num() >= 11)
		{
			Inst.DefaultPerInstanceCustomData[0] = 1.0f;
			Inst.DefaultPerInstanceCustomData[1] = 1.0f;
			Inst.DefaultPerInstanceCustomData[2] = 1.0f;
			Inst.DefaultPerInstanceCustomData[3] = 1.0f;
			Inst.DefaultPerInstanceCustomData[4] = 1.0f;
			Inst.DefaultPerInstanceCustomData[5] = 1.0f;
			Inst.DefaultPerInstanceCustomData[9] = 0.0f;
			Inst.DefaultPerInstanceCustomData[10] = 1.0f;
		}
	}
}
TWeakObjectPtr<UStaticMesh> GCachedArchitectsStaffMesh;
TWeakObjectPtr<UStaticMesh> GCachedWardingRodMesh;
TWeakObjectPtr<UStaticMesh> GCachedThunderMaulMesh;
TWeakObjectPtr<UStaticMesh> GCachedHandDredgeRigMesh;
TWeakObjectPtr<UStaticMesh> GCachedHandDredgeRigItemMesh;
TWeakObjectPtr<UStaticMesh> GCachedIronBoltLauncherMesh;
TWeakObjectPtr<UTexture2D> GCachedObjectScannerBC;
TWeakObjectPtr<UTexture2D> GCachedObjectScannerN;
TWeakObjectPtr<UTexture2D> GCachedObjectScannerAOMasks;
TWeakObjectPtr<UTexture2D> GCachedObjectScannerRefl;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedObjectScannerReskinMID_3P;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedObjectScannerReskinMID_1P;
TWeakObjectPtr<UTexture2D> GCachedPioneerGloveBC;
TWeakObjectPtr<UTexture2D> GCachedPioneerGloveN;
TWeakObjectPtr<UTexture2D> GCachedPioneerGloveMREA;
TWeakObjectPtr<UTexture2D> GCachedPioneerGloveIDMask;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedPioneerGloveReskinMID_3P;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedPioneerGloveReskinMID_1P;
TWeakObjectPtr<UStaticMesh> GCachedAlchemicalDetonatorMesh;
TWeakObjectPtr<UStaticMesh> GCachedBrassPulleyZiplineMesh;
TWeakObjectPtr<UStaticMesh> GCachedHerbalElixirFlaskMesh;
TWeakObjectPtr<UStaticMesh> GCachedPlagueDoctorMaskMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpringGreaveMesh;
TWeakObjectPtr<UStaticMesh> GCachedAetherWingHarnessMesh;
TWeakObjectPtr<UStaticMesh> GCachedArcaneArquebusMesh;
TWeakObjectPtr<UStaticMesh> GCachedArcaneHoverCloakMesh;
TWeakObjectPtr<UStaticMesh> GCachedHoverGripLeftMesh;
TWeakObjectPtr<UStaticMesh> GCachedHoverGripRightMesh;
TWeakObjectPtr<UTexture2D> GCachedHoverGripBC;
TWeakObjectPtr<UTexture2D> GCachedHoverGripN;
TWeakObjectPtr<UTexture2D> GCachedHoverGripAOMasks;
TWeakObjectPtr<UTexture2D> GCachedHoverGripRefl;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedHoverGrip1PMID;
TWeakObjectPtr<UTexture2D> GCachedArcaneArquebusBC;
TWeakObjectPtr<UTexture2D> GCachedArcaneArquebusN;
TWeakObjectPtr<UTexture2D> GCachedArcaneArquebusAOMasks;
TWeakObjectPtr<UTexture2D> GCachedArcaneArquebusRefl;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedArcaneArquebusMID_1P;
TWeakObjectPtr<UMaterialInstanceDynamic> GCachedArcaneArquebusMID_3P;
TWeakObjectPtr<UStaticMesh> GCachedSteamTimberSawMesh;
TWeakObjectPtr<UStaticMesh> GCachedBardicBoomboxMesh;
TWeakObjectPtr<UStaticMesh> GCachedOrbFireballMesh;
TWeakObjectPtr<UStaticMesh> GCachedOrbVenomMesh;
TWeakObjectPtr<UStaticMesh> GCachedOrbTempestMesh;
TWeakObjectPtr<UStaticMesh> GCachedOrbClusterMesh;
TWeakObjectPtr<UStaticMesh> GCachedOrbNovaMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpellCometTrailMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpellRuneHaloMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpellSparkMoteMesh;
TWeakObjectPtr<UMaterialInterface> GCachedMatEmberGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatEmeraldGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatArcaneCyanGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatRubyBerryGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatSunGoldGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatAstralVioletGlow;
TWeakObjectPtr<UMaterialInterface> GCachedMatStarlightGlow;
TWeakObjectPtr<USkeletalMesh> GCachedDragonMesh;
TWeakObjectPtr<UAnimSequence> GCachedDragonGlideAnim;
TWeakObjectPtr<UStaticMesh> GCachedDragonHatchMesh;
TWeakObjectPtr<USkeletalMesh> GCachedDragonHatchSkelMesh;
TWeakObjectPtr<UAnimSequence> GCachedDragonHatchAnim;
TWeakObjectPtr<UStaticMesh> GCachedSpireP2AstrolabeMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3ButtressesMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3AstrolabeOuterMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3AstrolabeInnerMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP3BeaconsMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP4FloatingIslandsMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP4ConstellationHaloMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP5FloatingSanctuariesMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP5CelestialCrownMesh;
TWeakObjectPtr<UStaticMesh> GCachedSpireP5AuroraRibbonsMesh;
TWeakObjectPtr<UStaticMesh> GCachedWaterWheelPumpWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedGrandAssemblerCamsMesh;
TWeakObjectPtr<UStaticMesh> GCachedDeepCoreDrillBitMesh;
TWeakObjectPtr<UStaticMesh> GCachedAetherCapacitorRotorMesh;
TWeakObjectPtr<UStaticMesh> GCachedScryingSpireCrownMesh;
TWeakObjectPtr<UStaticMesh> GCachedPowerAugmenterCoreMesh;
TWeakObjectPtr<UStaticMesh> GCachedCalcinatorAgitatorMesh;
TWeakObjectPtr<UStaticMesh> GCachedManaCoreReactorRingMesh;
TWeakObjectPtr<UStaticMesh> GCachedDeepBoreMk3BitMesh;
TWeakObjectPtr<UStaticMesh> GCachedMonolithRingMesh;
TWeakObjectPtr<UStaticMesh> GCachedMonolithLightningArcMesh;
TWeakObjectPtr<UStaticMesh> GCachedCelestialAltarAstrolabeMesh;
TWeakObjectPtr<UStaticMesh> GCachedSingularityForgeNebulaCoreMesh;
TWeakObjectPtr<UStaticMesh> GCachedSingularityForgeRingsMesh;
TWeakObjectPtr<UStaticMesh> GCachedAstralGateHaloMesh;
TWeakObjectPtr<UStaticMesh> GCachedLeyWellResonatorPlungerMesh;
TWeakObjectPtr<UStaticMesh> GCachedLeyLineExtractorBeamMesh;
TWeakObjectPtr<UStaticMesh> GCachedLeyLineExtractorRodMesh;
TWeakObjectPtr<UStaticMesh> GCachedLeyLineExtractorPitmanMesh;
TWeakObjectPtr<UStaticMesh> GCachedLeyLineExtractorFlywheelsMesh;
TWeakObjectPtr<UStaticMesh> GCachedAlchemicalBottlerCarouselMesh;
TWeakObjectPtr<UStaticMesh> GCachedAetherCombustionEngineFlywheelsMesh;
TWeakObjectPtr<UStaticMesh> GCachedGeothermalVentTapFlywheelsMesh;
TWeakObjectPtr<UStaticMesh> GCachedBrassFoundryBellowsMesh;
TWeakObjectPtr<UStaticMesh> GCachedCobbleGearMasonTopWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedCobbleGearMasonFlywheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedCobbleGearMasonGearBigMesh;
TWeakObjectPtr<UStaticMesh> GCachedCobbleGearMasonPressRamMesh;
TWeakObjectPtr<UStaticMesh> GCachedTimberSawmillFlywheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedTimberSawmillPressRamMesh;
TWeakObjectPtr<UStaticMesh> GCachedTimberAugerMk1BitMesh;
TWeakObjectPtr<UStaticMesh> GCachedStoneBloomeryBellowsMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage0SeedMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage1HexagramMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage2AstrolabeMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage3StarWebMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage4GyroRingsMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage4VortexMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneStage5CrownMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyRuneImpactFlareMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyPortalArchCrownMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyPortalEventHorizonMesh;
TWeakObjectPtr<UStaticMesh> GCachedSkyPortalStarburstMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostGroundRuneMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostShockwaveMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostCoreMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostHelixAMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostHelixBMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostSheathMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostPulseRingMesh;
TWeakObjectPtr<UStaticMesh> GCachedBifrostSparkStreamMesh;
TWeakObjectPtr<UMaterialInterface> GCachedStarlightGlowMat;
TWeakObjectPtr<UMaterialInterface> GCachedSunGoldGlowMat;
TWeakObjectPtr<UMaterialInterface> GCachedArcaneCyanGlowMat;
TWeakObjectPtr<UMaterialInterface> GCachedAstralVioletGlowMat;
TWeakObjectPtr<UMaterialInterface> GCachedEmeraldRuneGlowMat;
TWeakObjectPtr<UMaterialInterface> GCachedRubyBerryGlowMat;
int32 GForcedSkyRuneStageOverride = -1;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedSteamCoachProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkExplorerBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkExplorerWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkExplorerProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedHeavySteamWainBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedHeavySteamWainWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedHeavySteamWainProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedTankerCoachBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedTankerCoachProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedRunedLocomotiveBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedRunedLocomotiveCoreMesh;
TWeakObjectPtr<UStaticMesh> GCachedFreightCarriageBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedFreightCargoCrateMesh;
TWeakObjectPtr<UStaticMesh> GCachedFreightCargoTankMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkOwlMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonKeyMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonSteerYokeMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonSirenMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonDispenserMesh;
TWeakObjectPtr<UStaticMesh> GCachedClockworkAutomatonProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedGildedAutomatonProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonKeyMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonSteerYokeMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonSirenMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonDispenserMesh;
TWeakObjectPtr<UStaticMesh> GCachedMedievalAutomatonProxyMesh;
TWeakObjectPtr<UStaticMesh> GCachedGuildTimberWagonBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedGuildTimberWagonWheelMesh;
TWeakObjectPtr<UStaticMesh> GCachedGuildTimberWagonProxyMesh;
TWeakObjectPtr<UMaterialInterface> GCachedGildedAutomatonTorsoMat;
TWeakObjectPtr<UMaterialInterface> GCachedGildedAutomatonChassisMat;
TWeakObjectPtr<UMaterialInterface> GCachedGildedAutomatonWheelMat;
TWeakObjectPtr<UMaterialInterface> GCachedGildedAutomatonKeyMat;
TWeakObjectPtr<UMaterialInterface> GCachedGildedSunGoldMat;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselDoorMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselScreenMesh;
TWeakObjectPtr<UStaticMesh> GCachedArrivalVesselSeatMesh;
TWeakObjectPtr<UStaticMesh> GCachedStartingPodCrateMesh;
TWeakObjectPtr<UStaticMesh> GCachedIndicatorLanternMesh;
TWeakObjectPtr<UStaticMesh> GCachedTorchFlameVfxMesh;
TWeakObjectPtr<UStaticMesh> GCachedHubLanternPostMesh;
TWeakObjectPtr<UNiagaraSystem> GCachedVanillaBrazierFireVfx;
TWeakObjectPtr<UNiagaraSystem> GCachedVanillaBrazierSmokeVfx;
bool GbAppliedCustomizerArchMaterials = false;
bool GbAppliedIndicatorLanternOverride = false;
bool GbAppliedEquipmentCaches = false;
bool GbAppliedVehicleCaches = false;
bool GbAppliedMantaDragon = false;
bool GbAppliedShopTierSkins = false;
bool GbAppliedThatchRoofMatIcon = false;
bool GbAppliedSlateRoofMatIcon = false;
bool GbAppliedRoofFallbackMaterials = false;
bool GbAppliedFluidVisualCaches = false;
TWeakObjectPtr<UStaticMesh> GCachedGrandGlassCisternGlassMesh;
TWeakObjectPtr<UStaticMesh> GCachedStoneCisternGlassMesh;
TWeakObjectPtr<UStaticMesh> GCachedCisternLiquidBodyMesh;
TWeakObjectPtr<UStaticMesh> GCachedCisternWaveSurfaceMesh;
TWeakObjectPtr<UStaticMesh> GCachedCisternGasLayerMesh;
TWeakObjectPtr<UStaticMesh> GCachedPipeSightFluidMesh;
TWeakObjectPtr<UStaticMesh> GCachedPipeSightGlassMesh;
TWeakObjectPtr<UStaticMesh> GCachedPipeSightPulseRingMesh;
TWeakObjectPtr<UMaterialInterface> GCachedClearCisternGlassMat;
TWeakObjectPtr<UMaterialInterface> GCachedCisternLiquidMat;
TWeakObjectPtr<UMaterialInterface> GCachedCisternGasMat;

enum class EAnimatedVisualKind : uint8
{
	SpireP2Halo,
	SpireP3Buttresses,
	SpireP3AstroOuter,
	SpireP3AstroInner,
	SpireP3Beacons,
	WaterWheelPumpWheel,
	GrandAssemblerCams,
	DeepCoreDrillBit,
	AetherCapacitorRotor,
	ScryingSpireCrown,
	PowerAugmenterCore,
	SpireP4Islands,
	SpireP4Halo,
	CalcinatorAgitator,
	ManaCoreRing,
	DeepBoreMk3Bit,
	MonolithRing,
	CelestialAltarAstrolabe,
	SingularityForgeNebulaCore,
	SingularityForgeRings,
	AstralGateHalo,
	SpireP5Sanctuaries,
	SpireP5Crown,
	SpireP5Aurora,
	LocomotiveAetherCore,
	LeyWellResonatorPlunger,
	LeyLineExtractorBeam,
	LeyLineExtractorRod,
	LeyLineExtractorPitman,
	LeyLineExtractorFlywheels,
	AlchemicalBottlerCarousel,
	AetherCombustionEngineFlywheels,
	GeothermalVentTapFlywheels,
	BrassFoundryBellows,
	CobbleGearMasonTopWheel,
	CobbleGearMasonFlywheel,
	CobbleGearMasonGearBig,
	CobbleGearMasonPressRam,
	TimberSawmillFlywheel,
	TimberSawmillPressRam,
	TimberAugerMk1Bit,
	StoneBloomeryBellows,
	AutomatonWindupKey,
};

struct FFantisAnimatedAttachment
{
	TWeakObjectPtr<AActor> Owner;
	TWeakObjectPtr<UStaticMeshComponent> Comp;
	EAnimatedVisualKind Kind = EAnimatedVisualKind::SpireP2Halo;
	FVector BaseLocation = FVector::ZeroVector;
	FRotator BaseRotation = FRotator::ZeroRotator;
	float PhaseSec = 0.0f;
	float AngleDeg = 0.0f;
	float SpeedBlend = 0.0f;
};

TArray<FFantisAnimatedAttachment> GAnimatedAttachments;

struct FFantisMonolithElectricState
{
	TWeakObjectPtr<AActor> Owner;
	TWeakObjectPtr<UStaticMeshComponent> CometA;
	TWeakObjectPtr<UStaticMeshComponent> CometB;
	TWeakObjectPtr<UStaticMeshComponent> CoilRingA;
	TWeakObjectPtr<UStaticMeshComponent> CoilRingB;
	TWeakObjectPtr<UStaticMeshComponent> ShockwaveComp;
	TWeakObjectPtr<UStaticMeshComponent> LightningArcs[5];
	TWeakObjectPtr<UPointLightComponent> CometLight;
	TWeakObjectPtr<UPointLightComponent> LanternLight;
	float PhaseA = 0.0f;
	float PhaseB = 0.5f;
	float PrevProgress = 0.0f;
	float ClimaxTimer = 0.0f;
	float SmoothedCharge = 0.0f;
	float TimeSec = 0.0f;
	float ArcCooldown[5] = { 0.0f, 0.02f, 0.04f, 0.06f, 0.08f };
	float ArcLife[5] = { 0.0f, 0.0f, 0.0f, 0.0f, 0.0f };
	uint32 RngState = 0x9E3779B9u;
	bool bHiddenForDistance = false;
};

TArray<FFantisMonolithElectricState> GTrackedMonolithElectricShows;

enum class EBuildingVfxKind : uint8
{
	SingularityForge,
	CelestialAltar,
	ManaCoreReactor,
	LeyWellResonator,
	ScryingSpire,
	LeyLineExtractor,
	DistillationAlembic,
	AetherCombustionEngine,
	GeothermalVentTap,
	StoneBloomery,
	BrassFoundry,
	HearthBurner,
	GuildTributeKiln,
	TheKeepBrazier,
};

struct FFantisBuildingVfxState
{
	TWeakObjectPtr<AActor> Owner;
	EBuildingVfxKind Kind = EBuildingVfxKind::SingularityForge;
	FTransform MeshToActor = FTransform::Identity;
	TWeakObjectPtr<UStaticMeshComponent> Arcs[4];
	TWeakObjectPtr<UStaticMeshComponent> HaloA;
	TWeakObjectPtr<UStaticMeshComponent> HaloB;
	TWeakObjectPtr<UStaticMeshComponent> Shockwave;
	TWeakObjectPtr<UPointLightComponent> GlowLight;
	TWeakObjectPtr<UNiagaraComponent> NiagaraA;
	TWeakObjectPtr<UNiagaraComponent> NiagaraB;
	TWeakObjectPtr<UStaticMeshComponent> LampPosts[4];
	TWeakObjectPtr<UStaticMeshComponent> LampFlames[4];
	TWeakObjectPtr<UPointLightComponent> LampLights[4];
	float TimeSec = 0.0f;
	float PrevProgress = 0.0f;
	float ClimaxTimer = 0.0f;
	float SmoothedCharge = 0.0f;
	float SeedPhase = 0.0f;
	float ArcCooldown[4] = { 0.0f, 0.04f, 0.08f, 0.12f };
	float ArcLife[4] = { 0.0f, 0.0f, 0.0f, 0.0f };
	uint32 RngState = 0x9E3779B9u;
	bool bHiddenForDistance = false;
};

TArray<FFantisBuildingVfxState> GTrackedBuildingVfxShows;
TArray<TWeakObjectPtr<AActor>> GActiveResourceSinks;
TArray<TWeakObjectPtr<AActor>> GTrackedRailroadStations;
TArray<TWeakObjectPtr<AFGObjectScanner>> GTrackedObjectScanners;
TArray<TWeakObjectPtr<AFGResourceScanner>> GTrackedResourceScanners;
TArray<TWeakObjectPtr<AFGCharacterPlayer>> GTrackedPlayerCharacters;
TArray<TWeakObjectPtr<AFGHoverPack>> GTrackedHoverPacks;
TArray<TWeakObjectPtr<AFGBoomBoxPlayer>> GTrackedBoomBoxPlayers;
TArray<TWeakObjectPtr<AFGWeapon>> GTrackedNobeliskWeapons;
TArray<TWeakObjectPtr<AFGWeapon>> GTrackedArcaneArquebusWeapons;

struct FGrimoireVfxState
{
	double LastDetonateFlashSec = -100.0;
	double LastTickSec = 0.0;
	float SpinPhase = 0.0f;
	float PulsePhaseRad = 0.0f;
};

struct FTrackedSpellProjectile
{
	TWeakObjectPtr<AFGProjectile> Projectile;
	TWeakObjectPtr<UStaticMeshComponent> CometTrailSMC;
	TWeakObjectPtr<UStaticMeshComponent> StuckHaloSMC;
	TWeakObjectPtr<UPointLightComponent> GlowLight;
	EFantisSpellElement Element = EFantisSpellElement::Fireball;
	bool bIsClusterSub = false;
	bool bIsStuck = false;
	bool bExplodedHandled = false;
	FVector PrevLocation = FVector::ZeroVector;
	float AgeSec = 0.0f;
	float MoteAccumSec = 0.0f;
};

struct FActiveSpellMote
{
	TWeakObjectPtr<UStaticMeshComponent> Comp;
	FVector Location = FVector::ZeroVector;
	FVector Velocity = FVector::ZeroVector;
	float AgeSec = 0.0f;
	float LifetimeSec = 0.45f;
	float StartScale = 1.0f;
	FRotator SpinRate = FRotator::ZeroRotator;
};

struct FActiveSpellBurst
{
	TWeakObjectPtr<UStaticMeshComponent> PrimaryRing;
	TWeakObjectPtr<UStaticMeshComponent> SecondaryRing;
	TWeakObjectPtr<UPointLightComponent> BurstLight;
	float AgeSec = 0.0f;
	float DurationSec = 0.55f;
	float StartScale = 0.6f;
	float EndScale = 5.0f;
	float StartLightIntensity = 18.0f;
};

constexpr int32 kMaxActiveSpellMotes = 48;
constexpr int32 kMaxActiveSpellBursts = 16;

TMap<TWeakObjectPtr<AFGWeapon>, FGrimoireVfxState> GGrimoireVfxStates;
TArray<FTrackedSpellProjectile> GTrackedSpellProjectiles;
TArray<FActiveSpellMote> GActiveSpellMotes;
TArray<FActiveSpellBurst> GActiveSpellBursts;
TSet<TWeakObjectPtr<AFGProjectile>> GExplodedSpellProjectiles;
TWeakObjectPtr<AActor> GSpellVfxHostActor;
TWeakObjectPtr<UWorld> GSpellVfxHostWorld;

FTSTicker::FDelegateHandle GAnimTickerHandle;

struct FFantisReservoirFluidVisual
{
	TWeakObjectPtr<AFGBuildablePipeReservoir> Reservoir;
	TWeakObjectPtr<UStaticMeshComponent> LiquidBodyComp;
	TWeakObjectPtr<UStaticMeshComponent> WaveSurfaceComp;
	TArray<TWeakObjectPtr<UStaticMeshComponent>, TFixedAllocator<4>> GasLayerComps;
	TWeakObjectPtr<UMaterialInstanceDynamic> LiquidBodyMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> WaveSurfaceMID;
	TArray<TWeakObjectPtr<UMaterialInstanceDynamic>, TFixedAllocator<4>> GasLayerMIDs;
	float BaseZCm = 286.0f;
	float MaxHeightCm = 674.0f;
	float RadiusScale = 4.78f;
	float MaxWaveAmpCm = 7.5f;
	float SmoothedFill = 0.0f;
	float PhaseSec = 0.0f;
	float SloshRollDeg = 0.0f;
	float SloshPitchDeg = 0.0f;
	bool bNeedsInitialSync = true;
};

struct FFantisFlowIndicatorVisual
{
	TWeakObjectPtr<AFGBuildablePipelineFlowIndicator> FlowInd;
	TWeakObjectPtr<UStaticMeshComponent> FluidComp;
	TWeakObjectPtr<UMaterialInstanceDynamic> FluidMID;
	TWeakObjectPtr<UStaticMeshComponent> PulseRingComps[3];
	float SmoothedFill = 0.0f;
	float SmoothedFlow = 0.0f;
	float FlowPhase = 0.0f;
	bool bNeedsInitialSync = true;
};

TArray<FFantisReservoirFluidVisual> GReservoirFluidVisuals;
TArray<FFantisFlowIndicatorVisual> GFlowIndicatorVisuals;

FLinearColor ResolveFluidTintColor(TSubclassOf<UFGItemDescriptor> FluidClass, bool bIsGas, float& OutEmissiveBoost, bool& OutDarkFluid)
{
	OutDarkFluid = false;
	if (!FluidClass)
	{
		OutEmissiveBoost = 0.0f;
		return FLinearColor(0.12f, 0.52f, 0.82f, 1.0f);
	}
	FLinearColor Col = bIsGas
		? UFGItemDescriptor::GetGasColorLinear(FluidClass)
		: UFGItemDescriptor::GetFluidColorLinear(FluidClass);
	if (Col.R + Col.G + Col.B <= KINDA_SMALL_NUMBER)
	{
		Col = UFGItemDescriptor::GetFluidColorLinear(FluidClass);
	}
	const float LumaSum = Col.R + Col.G + Col.B;
	if (!bIsGas && LumaSum < 0.06f)
	{
		// Lift near-black Crude Oil just enough to catch glossy specular reflections inside the tank.
		Col.R = FMath::Max(Col.R, 0.025f);
		Col.G = FMath::Max(Col.G, 0.020f);
		Col.B = FMath::Max(Col.B, 0.022f);
		OutEmissiveBoost = 0.04f;
		OutDarkFluid = true;
	}
	else
	{
		OutEmissiveBoost = bIsGas ? 0.22f : 0.14f;
	}
	Col.A = 1.0f;
	return Col;
}

bool UpdateReservoirFluidVisual(FFantisReservoirFluidVisual& Entry, float Dt)
{
	AFGBuildablePipeReservoir* Reservoir = Entry.Reservoir.Get();
	if (!IsValid(Reservoir) || !Reservoir->HasActorBegunPlay())
	{
		return false;
	}

	const float MaxCap = Reservoir->GetFluidContentMax();
	float QuantContentPct = 0.0f;
	float QuantFlow = 0.0f;
	if (!FFantisVisualPatcher::ReadReservoirIndicatorData(Reservoir, QuantContentPct, QuantFlow))
	{
		return false;
	}

	float TargetFill = (MaxCap > KINDA_SMALL_NUMBER)
		? FMath::Clamp(Reservoir->GetFluidContent() / MaxCap, 0.0f, 1.0f)
		: FMath::Clamp(QuantContentPct, 0.0f, 1.0f);
	if (TargetFill <= KINDA_SMALL_NUMBER)
	{
		TargetFill = FMath::Clamp(QuantContentPct, 0.0f, 1.0f);
	}

	Entry.SmoothedFill = (Dt > KINDA_SMALL_NUMBER)
		? FMath::FInterpTo(Entry.SmoothedFill, TargetFill, Dt, 4.0f)
		: TargetFill;
	Entry.PhaseSec += Dt;

	const float FlowLimit = FMath::Max(Reservoir->GetFlowLimit(), 1.0f);
	const float RawFlow = (Reservoir->GetFlowFill() + Reservoir->GetFlowDrain()) / FlowLimit;
	const float FlowActivity = FMath::Clamp(FMath::Max(RawFlow, QuantFlow), 0.0f, 1.5f);

	const TSubclassOf<UFGItemDescriptor> FluidClass = Reservoir->GetFluidDescriptor();
	const bool bHasFluid = (FluidClass != nullptr) && (Entry.SmoothedFill > 0.005f);
	const bool bIsGas = (FluidClass != nullptr) && (UFGItemDescriptor::GetForm(FluidClass) == EResourceForm::RF_GAS);

	auto SetCompVis = [](UStaticMeshComponent* Comp, bool bShow)
	{
		if (IsValid(Comp) && Comp->IsVisible() != bShow)
		{
			Comp->SetVisibility(bShow, false);
		}
	};

	if (!bHasFluid)
	{
		SetCompVis(Entry.LiquidBodyComp.Get(), false);
		SetCompVis(Entry.WaveSurfaceComp.Get(), false);
		for (const TWeakObjectPtr<UStaticMeshComponent>& GasPtr : Entry.GasLayerComps)
		{
			SetCompVis(GasPtr.Get(), false);
		}
		return true;
	}

	float EmissiveBoost = 0.14f;
	bool bDarkFluid = false;
	const FLinearColor TintCol = ResolveFluidTintColor(FluidClass, bIsGas, EmissiveBoost, bDarkFluid);

	if (!bIsGas)
	{
		for (const TWeakObjectPtr<UStaticMeshComponent>& GasPtr : Entry.GasLayerComps)
		{
			SetCompVis(GasPtr.Get(), false);
		}

		const float LiquidHeightCm = FMath::Max(Entry.SmoothedFill * Entry.MaxHeightCm, 4.0f);
		if (UStaticMeshComponent* BodyComp = Entry.LiquidBodyComp.Get())
		{
			SetCompVis(BodyComp, true);
			BodyComp->SetRelativeLocation(FVector(0.0, 0.0, Entry.BaseZCm));
			BodyComp->SetRelativeScale3D(FVector(Entry.RadiusScale, Entry.RadiusScale, LiquidHeightCm / 100.0f));
			if (UMaterialInstanceDynamic* BodyMID = Entry.LiquidBodyMID.Get())
			{
				BodyMID->SetVectorParameterValue(FName(TEXT("FluidColor")), TintCol);
				BodyMID->SetScalarParameterValue(FName(TEXT("FluidOpacity")), bDarkFluid ? 0.90f : FMath::Lerp(0.72f, 0.84f, Entry.SmoothedFill));
				BodyMID->SetScalarParameterValue(FName(TEXT("EmissiveBoost")), EmissiveBoost);
				BodyMID->SetScalarParameterValue(FName(TEXT("WaveSpeed")), FMath::Lerp(0.10f, 0.42f, FMath::Clamp(FlowActivity, 0.0f, 1.0f)));
				BodyMID->SetScalarParameterValue(FName(TEXT("WaveAmplitude")), 0.0f);
			}
		}

		if (UStaticMeshComponent* WaveComp = Entry.WaveSurfaceComp.Get())
		{
			const bool bShowWave = (Entry.SmoothedFill < 0.992f);
			SetCompVis(WaveComp, bShowWave);
			if (bShowWave)
			{
				const float EdgeFade = FMath::Clamp(FMath::Min(Entry.SmoothedFill * 5.0f, (1.0f - Entry.SmoothedFill) * 5.0f), 0.0f, 1.0f);
				const float SloshAmpDeg = FMath::Lerp(0.45f, 2.2f, FMath::Clamp(FlowActivity, 0.0f, 1.0f)) * EdgeFade;
				Entry.SloshRollDeg = SloshAmpDeg * FMath::Sin(2.1f * Entry.PhaseSec);
				Entry.SloshPitchDeg = SloshAmpDeg * FMath::Cos(1.7f * Entry.PhaseSec);
				WaveComp->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, Entry.BaseZCm + Entry.SmoothedFill * Entry.MaxHeightCm + 0.5f),
					FRotator(Entry.SloshPitchDeg, 0.0f, Entry.SloshRollDeg));
				WaveComp->SetRelativeScale3D(FVector(Entry.RadiusScale, Entry.RadiusScale, 1.0f));
				if (UMaterialInstanceDynamic* WaveMID = Entry.WaveSurfaceMID.Get())
				{
					const float WaveAmpCm = FMath::Lerp(1.5f, Entry.MaxWaveAmpCm, FMath::Clamp(FlowActivity, 0.0f, 1.0f)) * EdgeFade;
					WaveMID->SetVectorParameterValue(FName(TEXT("FluidColor")), TintCol);
					WaveMID->SetScalarParameterValue(FName(TEXT("FluidOpacity")), bDarkFluid ? 0.92f : 0.82f);
					WaveMID->SetScalarParameterValue(FName(TEXT("EmissiveBoost")), EmissiveBoost * 1.15f);
					WaveMID->SetScalarParameterValue(FName(TEXT("WaveSpeed")), FMath::Lerp(0.14f, 0.55f, FMath::Clamp(FlowActivity, 0.0f, 1.0f)));
					WaveMID->SetScalarParameterValue(FName(TEXT("WaveAmplitude")), WaveAmpCm);
				}
			}
		}
	}
	else
	{
		SetCompVis(Entry.LiquidBodyComp.Get(), false);
		SetCompVis(Entry.WaveSurfaceComp.Get(), false);

		const float BottomZ = Entry.BaseZCm + 0.12f * Entry.MaxHeightCm;
		const float TopZ = Entry.BaseZCm + (0.20f + 0.72f * Entry.SmoothedFill) * Entry.MaxHeightCm;
		const float GasDensity = FMath::Lerp(0.16f, 0.48f, Entry.SmoothedFill);
		const float GasSpeed = FMath::Lerp(0.10f, 0.38f, FMath::Clamp(FlowActivity, 0.0f, 1.0f));
		static constexpr float LayerYawRates[4] = { 14.0f, -18.0f, 22.0f, -15.0f };
		static constexpr float LayerOffsets[4] = { 0.0f, 0.27f, 0.54f, 0.81f };

		for (int32 i = 0; i < Entry.GasLayerComps.Num(); ++i)
		{
			if (UStaticMeshComponent* GasComp = Entry.GasLayerComps[i].Get())
			{
				const float LayerT = static_cast<float>(i) / 3.0f;
				const float LayerZ = FMath::Lerp(BottomZ, TopZ, LayerT);
				const float Yaw = FMath::Fmod(Entry.PhaseSec * LayerYawRates[i] + i * 73.0f, 360.0f);
				SetCompVis(GasComp, true);
				GasComp->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, LayerZ),
					FRotator(0.0f, Yaw, 0.0f));
				GasComp->SetRelativeScale3D(FVector(Entry.RadiusScale * 0.96f, Entry.RadiusScale * 0.96f, 1.0f));
				if (Entry.GasLayerMIDs.IsValidIndex(i))
				{
					if (UMaterialInstanceDynamic* GasMID = Entry.GasLayerMIDs[i].Get())
					{
						GasMID->SetVectorParameterValue(FName(TEXT("GasColor")), TintCol);
						GasMID->SetScalarParameterValue(FName(TEXT("GasDensity")), GasDensity);
						GasMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), GasSpeed);
						GasMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), EmissiveBoost);
						GasMID->SetScalarParameterValue(FName(TEXT("LayerOffset")), LayerOffsets[i]);
					}
				}
			}
		}
	}
	return true;
}

bool UpdateFlowIndicatorVisual(FFantisFlowIndicatorVisual& Entry, float Dt)
{
	AFGBuildablePipelineFlowIndicator* FlowInd = Entry.FlowInd.Get();
	UStaticMeshComponent* FluidComp = Entry.FluidComp.Get();
	if (!IsValid(FlowInd) || !FlowInd->HasActorBegunPlay() || !IsValid(FluidComp))
	{
		return false;
	}

	const TSubclassOf<UFGItemDescriptor> FluidClass = FlowInd->GetFluidDescriptor();
	const float ContentPct = FMath::Clamp(FlowInd->GetIndicatorContentPct(), 0.0f, 1.0f);
	const float FlowPct = FMath::Clamp(FlowInd->GetIndicatorFlowPct(), -1.0f, 1.0f);
	Entry.SmoothedFill = (Dt > KINDA_SMALL_NUMBER)
		? FMath::FInterpTo(Entry.SmoothedFill, ContentPct, Dt, 5.0f)
		: ContentPct;
	Entry.SmoothedFlow = (Dt > KINDA_SMALL_NUMBER)
		? FMath::FInterpTo(Entry.SmoothedFlow, FlowPct, Dt, 5.0f)
		: FlowPct;

	// Update 3 expanding/pulsing mechanical collars (matches vanilla SM_StatusInd_01 fullness rings + directional flow wave)
	const float AbsFlow = FMath::Abs(Entry.SmoothedFlow);
	const float BaseRingScale = FMath::Lerp(1.00f, 1.15f, Entry.SmoothedFill);
	if (AbsFlow > 0.015f && Entry.SmoothedFill > 0.01f && Dt > KINDA_SMALL_NUMBER)
	{
		Entry.FlowPhase = FMath::Fmod(Entry.FlowPhase + Dt * Entry.SmoothedFlow * 2.2f, 1000.0f);
	}
	static constexpr float kRingBaseX[3] = { -75.0f, 0.0f, 75.0f };
	const float FlowAmp = (Entry.SmoothedFill > 0.01f && AbsFlow > 0.015f)
		? FMath::Clamp(AbsFlow * 1.35f, 0.20f, 1.0f)
		: 0.0f;
	const float FlowDirSign = (Entry.SmoothedFlow >= 0.0f) ? 1.0f : -1.0f;
	for (int32 i = 0; i < 3; ++i)
	{
		if (UStaticMeshComponent* RingComp = Entry.PulseRingComps[i].Get())
		{
			const float WaveRad = (Entry.FlowPhase - static_cast<float>(i) * 0.30f) * UE_TWO_PI;
			const float SinVal = FMath::Sin(WaveRad);
			const float Pulse = FMath::Pow(0.5f + 0.5f * SinVal, 3.0f);
			const float RingScaleYZ = BaseRingScale + Pulse * 0.13f * FlowAmp;
			const float RingOffsetX = kRingBaseX[i] + SinVal * 5.0f * FlowAmp * FlowDirSign;
			RingComp->SetRelativeLocation(FVector(RingOffsetX, 0.0f, 0.0f));
			RingComp->SetRelativeScale3D(FVector(1.0f, RingScaleYZ, RingScaleYZ));
		}
	}

	const bool bShow = (FluidClass != nullptr) && (Entry.SmoothedFill > 0.005f);
	if (FluidComp->IsVisible() != bShow)
	{
		FluidComp->SetVisibility(bShow, false);
	}
	if (!bShow)
	{
		return true;
	}

	const bool bIsGas = (UFGItemDescriptor::GetForm(FluidClass) == EResourceForm::RF_GAS);
	float EmissiveBoost = 0.14f;
	bool bDarkFluid = false;
	const FLinearColor TintCol = ResolveFluidTintColor(FluidClass, bIsGas, EmissiveBoost, bDarkFluid);
	const float RadialScale = FMath::Lerp(0.89f, 1.01f, Entry.SmoothedFill);
	FluidComp->SetRelativeScale3D(FVector(1.0f, RadialScale, RadialScale));

	if (UMaterialInstanceDynamic* FluidMID = Entry.FluidMID.Get())
	{
		const float FlowOpacity = bIsGas
			? FMath::Lerp(0.20f, 0.55f, Entry.SmoothedFill)
			: (bDarkFluid ? FMath::Lerp(0.55f, 0.94f, Entry.SmoothedFill) : FMath::Lerp(0.45f, 0.92f, Entry.SmoothedFill));
		const float WaveSpd = (AbsFlow > 0.02f) ? (Entry.SmoothedFlow * 2.2f) : 0.06f;
		FluidMID->SetVectorParameterValue(FName(TEXT("FluidColor")), TintCol);
		FluidMID->SetScalarParameterValue(FName(TEXT("FluidOpacity")), FlowOpacity);
		FluidMID->SetScalarParameterValue(FName(TEXT("WaveSpeed")), WaveSpd);
		FluidMID->SetScalarParameterValue(FName(TEXT("RippleScale")), 0.012f);
		FluidMID->SetScalarParameterValue(FName(TEXT("NormalStrength")), 0.35f);
		FluidMID->SetScalarParameterValue(FName(TEXT("EmissiveBoost")), bDarkFluid ? 0.06f : FMath::Lerp(0.14f, 0.36f, AbsFlow));
		FluidMID->SetScalarParameterValue(FName(TEXT("WaveAmplitude")), 0.0f);
	}
	return true;
}

void TickFluidVisuals(float DeltaTime)
{
	if (GReservoirFluidVisuals.Num() == 0 && GFlowIndicatorVisuals.Num() == 0)
	{
		return;
	}
	const float Dt = FMath::Clamp(DeltaTime, 0.0f, 0.1f);

	bool bHasCam = false;
	FVector CamLoc = FVector::ZeroVector;
	if (GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (UWorld* World = Ctx.World())
			{
				if (APlayerController* PC = World->GetFirstPlayerController())
				{
					if (PC->PlayerCameraManager)
					{
						CamLoc = PC->PlayerCameraManager->GetCameraLocation();
						bHasCam = true;
						break;
					}
				}
			}
		}
	}

	constexpr double MaxReservoirDistSq = 25000.0 * 25000.0;
	for (int32 i = GReservoirFluidVisuals.Num() - 1; i >= 0; --i)
	{
		FFantisReservoirFluidVisual& Entry = GReservoirFluidVisuals[i];
		AFGBuildablePipeReservoir* Reservoir = Entry.Reservoir.Get();
		if (!IsValid(Reservoir))
		{
			GReservoirFluidVisuals.RemoveAtSwap(i);
			continue;
		}
		if (!Entry.bNeedsInitialSync && bHasCam && FVector::DistSquared(CamLoc, Reservoir->GetActorLocation()) > MaxReservoirDistSq)
		{
			continue;
		}
		if (UpdateReservoirFluidVisual(Entry, Entry.bNeedsInitialSync ? 0.0f : Dt))
		{
			Entry.bNeedsInitialSync = false;
		}
	}

	constexpr double MaxFlowIndDistSq = 18000.0 * 18000.0;
	for (int32 i = GFlowIndicatorVisuals.Num() - 1; i >= 0; --i)
	{
		FFantisFlowIndicatorVisual& Entry = GFlowIndicatorVisuals[i];
		AFGBuildablePipelineFlowIndicator* FlowInd = Entry.FlowInd.Get();
		if (!IsValid(FlowInd))
		{
			GFlowIndicatorVisuals.RemoveAtSwap(i);
			continue;
		}
		if (!Entry.bNeedsInitialSync && bHasCam && FVector::DistSquared(CamLoc, FlowInd->GetActorLocation()) > MaxFlowIndDistSq)
		{
			continue;
		}
		if (UpdateFlowIndicatorVisual(Entry, Entry.bNeedsInitialSync ? 0.0f : Dt))
		{
			Entry.bNeedsInitialSync = false;
		}
	}
}

void DestroyAnimatedComponentsByPrefix(AActor* Owner, const TCHAR* Prefix)
{
	if (!IsValid(Owner))
	{
		return;
	}
	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* SMC : MeshComps)
	{
		if (IsValid(SMC) && SMC->GetName().StartsWith(Prefix, ESearchCase::IgnoreCase))
		{
			for (int32 i = GAnimatedAttachments.Num() - 1; i >= 0; --i)
			{
				if (GAnimatedAttachments[i].Comp.Get() == SMC)
				{
					GAnimatedAttachments.RemoveAtSwap(i);
				}
			}
			SMC->DestroyComponent();
		}
	}
}

void EnsureVisualAnimTickerStarted();
void RegisterSkyDragonFireShowInternalImpl(AFGManta* Manta, USkeletalMeshComponent* AdultSkel);
void TickSkyDragonFireShows(const float Dt);
void ClearSkyDragonFireShows(UWorld* CleanupWorld);
void RegisterWildTemporalLeechIfApplicable(AFGItemPickup* Pickup);
void TickTemporalLeechField();
void ClearTemporalLeechField(UWorld* CleanupWorld);
void TickWindmillRangeSpheres();
void ClearWindmillRangeSpheres(UWorld* CleanupWorld);
void HandleDragonFireBreathCommand(const TArray<FString>& Args, UWorld* World);
static IConsoleObject* GTestDragonFireCmd = nullptr;

FTransform GetMainMeshLocalToActorTransform(AActor* Owner, const UStaticMesh* ExpectedMainMesh)
{
	if (!IsValid(Owner))
	{
		return FTransform::Identity;
	}
	USceneComponent* RootComp = Owner->GetRootComponent();
	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* SMC : MeshComps)
	{
		if (!IsValid(SMC) || SMC->GetName().StartsWith(TEXT("FF_"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		if (ExpectedMainMesh && SMC->GetStaticMesh() == ExpectedMainMesh)
		{
			if (SMC->GetAttachParent() == RootComp)
			{
				return SMC->GetRelativeTransform();
			}
			return SMC->GetComponentTransform().GetRelativeTransform(Owner->GetActorTransform());
		}
	}
	if (const AFGBuildable* Buildable = Cast<AFGBuildable>(Owner))
	{
		if (UAbstractInstanceDataObject* DataObj = Buildable->GetLightweightInstanceData(); IsValid(DataObj))
		{
			if (FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances")))
			{
				if (const TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
				{
					for (const FInstanceData& Entry : *InstancesPtr)
					{
						if (ExpectedMainMesh && Entry.StaticMesh == ExpectedMainMesh)
						{
							return Entry.RelativeTransform;
						}
					}
				}
			}
		}
	}
	return FTransform::Identity;
}

void AttachOrSyncAnimatedComponent(
	AActor* Owner,
	const FName CompName,
	UStaticMesh* Mesh,
	const FVector& BaseLocalLoc,
	const EAnimatedVisualKind Kind,
	USceneComponent* AttachParentOverride = nullptr,
	const FRotator& BaseLocalRot = FRotator::ZeroRotator)
{
	if (!IsValid(Owner) || !IsValid(Mesh) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}
	USceneComponent* RootComp = Owner->GetRootComponent();
	USceneComponent* AttachParent = IsValid(AttachParentOverride) ? AttachParentOverride : RootComp;
	UWorld* World = Owner->GetWorld();
	if (!IsValid(AttachParent) || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	UStaticMeshComponent* TargetSMC = nullptr;
	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* Existing : MeshComps)
	{
		if (IsValid(Existing) && Existing->GetFName() == CompName)
		{
			TargetSMC = Existing;
			break;
		}
	}

	if (!IsValid(TargetSMC))
	{
		TargetSMC = NewObject<UStaticMeshComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(TargetSMC))
		{
			return;
		}
		TargetSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		TargetSMC->SetGenerateOverlapEvents(false);
		TargetSMC->SetCastShadow(true);
		TargetSMC->bCastStaticShadow = false;
		TargetSMC->SetComponentTickEnabled(false);
		TargetSMC->SetupAttachment(AttachParent);
		TargetSMC->SetRelativeLocationAndRotation(BaseLocalLoc, BaseLocalRot);
		TargetSMC->RegisterComponent();
	}
	else if (TargetSMC->GetAttachParent() != AttachParent)
	{
		TargetSMC->AttachToComponent(AttachParent, FAttachmentTransformRules::KeepRelativeTransform);
		TargetSMC->SetRelativeLocationAndRotation(BaseLocalLoc, BaseLocalRot);
	}

	if (TargetSMC->GetStaticMesh() != Mesh)
	{
		TargetSMC->SetStaticMesh(Mesh);
	}
	TargetSMC->EmptyOverrideMaterials();
	TargetSMC->SetVisibility(true, false);
	TargetSMC->SetHiddenInGame(false, false);
	TargetSMC->MarkRenderStateDirty();

	for (FFantisAnimatedAttachment& Entry : GAnimatedAttachments)
	{
		if (Entry.Comp.Get() == TargetSMC)
		{
			Entry.Owner = Owner;
			Entry.Kind = Kind;
			Entry.BaseLocation = BaseLocalLoc;
			Entry.BaseRotation = BaseLocalRot;
			EnsureVisualAnimTickerStarted();
			return;
		}
	}

	FFantisAnimatedAttachment NewEntry;
	NewEntry.Owner = Owner;
	NewEntry.Comp = TargetSMC;
	NewEntry.Kind = Kind;
	NewEntry.BaseLocation = BaseLocalLoc;
	NewEntry.BaseRotation = BaseLocalRot;
	NewEntry.PhaseSec = FMath::Abs(FMath::Fmod(Owner->GetActorLocation().X * 0.0017f + Owner->GetActorLocation().Y * 0.0023f, 6.283185f));
	GAnimatedAttachments.Add(MoveTemp(NewEntry));
	EnsureVisualAnimTickerStarted();
}

void AttachAnimatedPartInMeshSpace(
	AActor* Owner,
	const FName CompName,
	UStaticMesh* SubMesh,
	const FVector& BlenderMetersPivot,
	const EAnimatedVisualKind Kind,
	const UStaticMesh* ExpectedMainMesh)
{
	if (!IsValid(Owner) || !IsValid(SubMesh))
	{
		return;
	}
	const FTransform MeshToActor = GetMainMeshLocalToActorTransform(Owner, ExpectedMainMesh);
	const FVector MeshLocalCm(BlenderMetersPivot.X * 100.0, -BlenderMetersPivot.Y * 100.0, BlenderMetersPivot.Z * 100.0);
	const FVector ActorLocalLoc = MeshToActor.TransformPosition(MeshLocalCm);
	const FRotator ActorLocalRot = MeshToActor.GetRotation().Rotator();
	AttachOrSyncAnimatedComponent(Owner, CompName, SubMesh, ActorLocalLoc, Kind, nullptr, ActorLocalRot);
}

void HideMeshRenderPassOnly(UMeshComponent* MeshComp);
void SuppressBlenderLiquidAndVfx(AActor* Owner);
void SuppressWaterPumpFloatingVfx(AActor* Owner);
void SuppressResourceSinkDebrisVfx(AActor* Owner);
void SyncSinglePlayerHands(AFGCharacterPlayer* Player);
void SyncSingleHoverPack1P(AFGHoverPack* HoverPack);

void SyncGrandTerminalSignRenderers(AActor* Station)
{
	if (!IsValid(Station) || Station->IsTemplate() || Station->IsActorBeingDestroyed())
	{
		return;
	}

	constexpr double kSignOffsetX = 12.0;
	constexpr double kSignCenterZ = 2155.0;
	constexpr double kMaxSignWidthY = 1156.0;
	constexpr double kMaxSignHeightZ = 218.0;

	UClass* StationClass = Station->GetClass();
	const FObjectProperty* FrontProp = StationClass ? FindFProperty<FObjectProperty>(StationClass, TEXT("mFrontTextRenderer")) : nullptr;
	const FObjectProperty* BackProp = StationClass ? FindFProperty<FObjectProperty>(StationClass, TEXT("mBackTextRenderer")) : nullptr;
	const UObject* FrontObj = FrontProp ? FrontProp->GetObjectPropertyValue_InContainer(Station) : nullptr;
	const UObject* BackObj = BackProp ? BackProp->GetObjectPropertyValue_InContainer(Station) : nullptr;

	const FTransform ActorToWorld = Station->GetActorTransform();
	auto ComputeRelLocInParent = [&](const USceneComponent* Comp, const FVector& ActorLoc) -> FVector
	{
		const USceneComponent* Parent = Comp ? Comp->GetAttachParent() : nullptr;
		const FTransform ParentToActor = Parent ? Parent->GetComponentTransform().GetRelativeTransform(ActorToWorld) : FTransform::Identity;
		return ParentToActor.InverseTransformPosition(ActorLoc);
	};

	TInlineComponentArray<UFGTextRenderer*> TextComps;
	Station->GetComponents<UFGTextRenderer>(TextComps);
	for (UFGTextRenderer* TextComp : TextComps)
	{
		if (!IsValid(TextComp) || TextComp->IsTemplate())
		{
			continue;
		}

		// Shape_Plane's visible face points along local +Z after BP_TextRendererComponent_Default::ReceiveBeginPlay stands it upright.
		const FVector ActorFaceNormal = ActorToWorld.InverseTransformVectorNoScale(TextComp->GetComponentQuat().GetUpVector());
		double SignX = 0.0;
		if (FMath::Abs(ActorFaceNormal.X) > 0.25)
		{
			SignX = (ActorFaceNormal.X >= 0.0) ? 1.0 : -1.0;
		}
		else if (!TextComp->HasBegunPlay())
		{
			continue;
		}
		else if (TextComp == FrontObj)
		{
			SignX = 1.0;
		}
		else if (TextComp == BackObj)
		{
			SignX = -1.0;
		}
		else
		{
			SignX = (TextComp->GetRelativeLocation().X >= -366.0) ? 1.0 : -1.0;
		}

		if (TextComp->Mobility != EComponentMobility::Movable)
		{
			TextComp->SetMobility(EComponentMobility::Movable);
		}

		const FBoxSphereBounds LocalBounds = TextComp->CalcLocalBounds();
		const FTransform CompToActor = TextComp->GetComponentTransform().GetRelativeTransform(ActorToWorld);
		const FVector BoxSize = LocalBounds.GetBox().TransformBy(CompToActor).GetSize();
		if (BoxSize.Y > kMaxSignWidthY + 1.0 || BoxSize.Z > kMaxSignHeightZ + 1.0)
		{
			const double Shrink = FMath::Min(
				kMaxSignWidthY / FMath::Max(BoxSize.Y, 1.0),
				kMaxSignHeightZ / FMath::Max(BoxSize.Z, 1.0));
			if (Shrink > 0.01 && Shrink < 0.999)
			{
				TextComp->SetRelativeScale3D(TextComp->GetRelativeScale3D() * Shrink);
			}
		}

		const FVector DesiredRelLoc = ComputeRelLocInParent(TextComp, FVector(SignX * kSignOffsetX, 0.0, kSignCenterZ));
		if (!TextComp->GetRelativeLocation().Equals(DesiredRelLoc, 0.5))
		{
			TextComp->SetRelativeLocation(DesiredRelLoc, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}

	TInlineComponentArray<UTextRenderComponent*> LegacyComps;
	Station->GetComponents<UTextRenderComponent>(LegacyComps);
	for (UTextRenderComponent* LegacyComp : LegacyComps)
	{
		if (!IsValid(LegacyComp) || LegacyComp->IsTemplate())
		{
			continue;
		}

		const FString CompName = LegacyComp->GetName();
		double SignX = 0.0;
		if (CompName.Contains(TEXT("Name_back"), ESearchCase::IgnoreCase))
		{
			SignX = -1.0;
		}
		else if (CompName.Contains(TEXT("Name"), ESearchCase::IgnoreCase))
		{
			SignX = 1.0;
		}
		else
		{
			continue;
		}

		if (LegacyComp->Mobility != EComponentMobility::Movable)
		{
			LegacyComp->SetMobility(EComponentMobility::Movable);
		}
		const FVector DesiredRelLoc = ComputeRelLocInParent(LegacyComp, FVector(SignX * kSignOffsetX, 0.0, kSignCenterZ));
		if (!LegacyComp->GetRelativeLocation().Equals(DesiredRelLoc, 0.5))
		{
			LegacyComp->SetRelativeLocation(DesiredRelLoc, false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
}

struct FFantisGlowMidEntry
{
	TWeakObjectPtr<UMaterialInstanceDynamic> MID;
	float BaseEmissive = 4.0f;
	FLinearColor BaseColor = FLinearColor(1.0f, 0.85f, 0.55f, 1.0f);
};

struct FFantisSkyRuneState
{
	TWeakObjectPtr<AFGProjectAssembly> ProjectAssembly;
	uint8 Stage = 0;
	float AnimTimeSec = 0.0f;
	float SurgeRemainingSec = 0.0f;
	float SurgeTotalSec = 0.0f;
	bool bWasPlayingLaunchSequence = false;
	bool bFinaleTriggeredForCurrentLaunch = false;
	bool bPreIgnitionTriggeredForCurrentLaunch = false;
	float PreLaunchSweepAccumSec = 0.0f;
	TWeakObjectPtr<UStaticMeshComponent> StageComps[8];
	TWeakObjectPtr<UMaterialInstanceDynamic> VortexGasMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ImpactGasMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ImpactStarMID;
	TArray<FFantisGlowMidEntry> RingGlowMIDs;
	TWeakObjectPtr<UStaticMeshComponent> PortalArchComp;
	TWeakObjectPtr<UStaticMeshComponent> PortalHorizonComp;
	TWeakObjectPtr<UStaticMeshComponent> PortalStarburstComp;
	TWeakObjectPtr<UMaterialInstanceDynamic> PortalHorizonGasMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> PortalHorizonGlassMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> PortalStarburstGasMID;
	TArray<FFantisGlowMidEntry> PortalGlowMIDs;
};

struct FFantisBifrostSequence
{
	TWeakObjectPtr<AFGBuildableSpaceElevator> Elevator;
	bool bPhaseTurnIn = false;
	bool bImpactTriggered = false;
	bool bAudioPlayed = false;
	bool bFinaleMode = false;
	float StartDelaySec = 0.0f;
	float ElapsedSec = 0.0f;
	float DurationSec = 16.0f;
	float ExternalWidthMul = 1.0f;
	float ExternalIntensity = 1.0f;
	double LastTriggerWallSec = -100.0;
	FVector LastKnownElevLoc = FVector::ZeroVector;
	TWeakObjectPtr<USceneComponent> BeamAnchor;
	TWeakObjectPtr<UPointLightComponent> CrownLight;
	TWeakObjectPtr<UStaticMeshComponent> GroundRuneComp;
	TWeakObjectPtr<UStaticMeshComponent> ShockwaveBaseComp;
	TWeakObjectPtr<UStaticMeshComponent> ShockwaveCrownComp;
	TWeakObjectPtr<UStaticMeshComponent> CoreComp;
	TWeakObjectPtr<UStaticMeshComponent> SheathComp;
	TWeakObjectPtr<UStaticMeshComponent> HelixAComp;
	TWeakObjectPtr<UStaticMeshComponent> HelixBComp;
	TWeakObjectPtr<UStaticMeshComponent> HelixUpperComp;
	TWeakObjectPtr<UStaticMeshComponent> PulseRingComps[3];
	TWeakObjectPtr<UStaticMeshComponent> SparkStreamComps[2];
	TWeakObjectPtr<UMaterialInstanceDynamic> CoreMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> SheathMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ShockwaveBaseGasMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ShockwaveBaseStarMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ShockwaveCrownGasMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> ShockwaveCrownStarMID;
	TArray<FFantisGlowMidEntry> HelixGlowMIDs;
	TArray<FFantisGlowMidEntry> AccentGlowMIDs;
};

struct FFantisPhase5FinaleState
{
	bool bActive = false;
	bool bIsTestRun = false;
	bool bAscensionAudioFallbackPlayed = false;
	float ElapsedSec = 0.0f;
	float VanillaSweepAccumSec = 0.0f;
	int32 LastBeatMark = -1;
	TWeakObjectPtr<UWorld> World;
	TWeakObjectPtr<UAudioComponent> FinaleAudioComp;
};

TArray<FFantisSkyRuneState> GActiveSkyRunes;
TArray<FFantisBifrostSequence> GBifrostSequences;
TMap<TWeakObjectPtr<AFGBuildableSpaceElevator>, bool> GTrackedSpireBuildEffects;
FFantisPhase5FinaleState GActiveFinale;
FDelegateHandle GVisualWorldCleanupHandle;
float GSkyDiscoveryAccumSec = 0.0f;
bool GHasLastSyncedSkyPhase = false;
TWeakObjectPtr<const UFGGamePhase> GLastSyncedSkyPhase;
bool GLastSyncedSkyCompleted = false;
int32 GLastSyncedSkyForcedStage = -1;

FLinearColor EvalThorPrismaticColor(float PhaseSec)
{
	static constexpr FLinearColor Palette[5] = {
		FLinearColor(1.00f, 0.78f, 0.22f, 1.0f), // Sun Gold
		FLinearColor(0.18f, 0.88f, 1.00f, 1.0f), // Arcane Cyan
		FLinearColor(0.70f, 0.28f, 1.00f, 1.0f), // Astral Violet
		FLinearColor(0.18f, 0.96f, 0.52f, 1.0f), // Emerald
		FLinearColor(1.00f, 0.30f, 0.16f, 1.0f), // Ruby Amber
	};
	const float Wrapped = FMath::Fmod(FMath::Abs(PhaseSec), 5.0f);
	const int32 IdxA = FMath::FloorToInt(Wrapped) % 5;
	const int32 IdxB = (IdxA + 1) % 5;
	const float Alpha = Wrapped - static_cast<float>(FMath::FloorToInt(Wrapped));
	return FLinearColor::LerpUsingHSV(Palette[IdxA], Palette[IdxB], Alpha);
}

void ConfigureFarVfxMeshComp(UStaticMeshComponent* Comp, int32 TranslucentSortPriority)
{
	if (!IsValid(Comp))
	{
		return;
	}
	Comp->bNeverDistanceCull = true;
	Comp->SetBoundsScale(100.0f);
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCastShadow(false);
	Comp->bCastStaticShadow = false;
	Comp->bAffectDistanceFieldLighting = false;
	Comp->SetComponentTickEnabled(false);
	Comp->bRenderInMainPass = true;
	Comp->SetTranslucentSortPriority(TranslucentSortPriority);
}

UStaticMeshComponent* SpawnFarVfxMeshComp(
	AActor* Owner,
	USceneComponent* Parent,
	const TCHAR* NamePrefix,
	UStaticMesh* MeshAsset,
	int32 TranslucentSortPriority,
	bool bInitialVisible)
{
	if (!IsValid(Owner) || !IsValid(Parent) || !IsValid(MeshAsset))
	{
		return nullptr;
	}
	const FName UniqueName = MakeUniqueObjectName(Owner, UStaticMeshComponent::StaticClass(), FName(NamePrefix));
	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner, UniqueName, RF_Transient);
	if (!IsValid(Comp))
	{
		return nullptr;
	}
	Comp->SetStaticMesh(MeshAsset);
	ConfigureFarVfxMeshComp(Comp, TranslucentSortPriority);
	Comp->SetupAttachment(Parent);
	Comp->SetVisibility(bInitialVisible, false);
	Comp->SetHiddenInGame(!bInitialVisible, false);
	Comp->RegisterComponent();
	return Comp;
}

void CaptureGlowSlotMIDs(UStaticMeshComponent* Comp, TArray<FFantisGlowMidEntry>& OutEntries, bool bOnlyGlowNamedSlots)
{
	if (!IsValid(Comp))
	{
		return;
	}
	const int32 NumMats = Comp->GetNumMaterials();
	for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
	{
		UMaterialInterface* Mat = Comp->GetMaterial(SlotIdx);
		if (!IsValid(Mat))
		{
			continue;
		}
		if (bOnlyGlowNamedSlots && !Mat->GetName().Contains(TEXT("Glow"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Mat);
		if (!IsValid(MID))
		{
			MID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(SlotIdx, Mat);
		}
		if (IsValid(MID))
		{
			FFantisGlowMidEntry Entry;
			Entry.MID = MID;
			const float ReadEmissive = MID->K2_GetScalarParameterValue(FName(TEXT("EmissiveStrength")));
			Entry.BaseEmissive = (ReadEmissive > 0.05f) ? ReadEmissive : 4.0f;
			const FLinearColor ReadColor = MID->K2_GetVectorParameterValue(FName(TEXT("EmissiveColor")));
			Entry.BaseColor = (ReadColor.R + ReadColor.G + ReadColor.B > KINDA_SMALL_NUMBER)
				? ReadColor
				: FLinearColor(1.0f, 0.85f, 0.55f, 1.0f);
			OutEntries.Add(Entry);
		}
	}
}

void ApplyGlowEntryScale(const FFantisGlowMidEntry& Entry, float ScaleMul, const FLinearColor& PrismaticTint, float TintBlend)
{
	if (UMaterialInstanceDynamic* MID = Entry.MID.Get())
	{
		MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), Entry.BaseEmissive * ScaleMul);
		if (TintBlend > 0.001f)
		{
			const FLinearColor Blended = FLinearColor::LerpUsingHSV(Entry.BaseColor, PrismaticTint, FMath::Clamp(TintBlend, 0.0f, 1.0f));
			MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), Blended);
		}
		else
		{
			MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), Entry.BaseColor);
		}
	}
}

void HideVanillaProjectAssemblyMeshes(AFGProjectAssembly* PA)
{
	if (!IsValid(PA))
	{
		return;
	}
	USceneComponent* RootComp = PA->GetRootComponent();
	TInlineComponentArray<UPrimitiveComponent*> PrimComps;
	PA->GetComponents<UPrimitiveComponent>(PrimComps);
	for (UPrimitiveComponent* Prim : PrimComps)
	{
		if (!IsValid(Prim) || Prim == RootComp)
		{
			continue;
		}
		const FString PrimName = Prim->GetName();
		if (PrimName.StartsWith(TEXT("FF_SkyRune_"), ESearchCase::IgnoreCase)
			|| PrimName.StartsWith(TEXT("FF_SkyPortal_"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		if (Prim->IsVisible())
		{
			Prim->SetVisibility(false, false);
		}
		if (!Prim->bHiddenInGame)
		{
			Prim->SetHiddenInGame(true, false);
		}
	}
}

bool MatchesVanillaLaunchVfxName(const FString& Candidate)
{
	if (Candidate.IsEmpty()
		|| Candidate.StartsWith(TEXT("FF_SkyRune_"), ESearchCase::IgnoreCase)
		|| Candidate.StartsWith(TEXT("FF_SkyPortal_"), ESearchCase::IgnoreCase)
		|| Candidate.StartsWith(TEXT("FF_Bifrost_"), ESearchCase::IgnoreCase)
		|| Candidate.StartsWith(TEXT("FF_Spire"), ESearchCase::IgnoreCase))
	{
		return false;
	}
	return Candidate.Contains(TEXT("SM_PA_"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("SK_PA"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("M_PA_"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("Wormhole"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("LightningShell"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("ShockwaveShell"), ESearchCase::IgnoreCase)
		|| Candidate.Contains(TEXT("ProjectAssembly"), ESearchCase::IgnoreCase);
}

void SuppressVanillaPhase5LaunchActors(UWorld* World)
{
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* Actor = *It;
		if (!IsValid(Actor)
			|| Actor->IsActorBeingDestroyed()
			|| Actor->IsA<AFGBuildable>()
			|| Actor->IsA<AFGBuildableSpaceElevator>()
			|| Actor->IsA<AFGCharacterPlayer>()
			|| Actor->IsA<APlayerController>())
		{
			continue;
		}

		if (AFGProjectAssembly* PA = Cast<AFGProjectAssembly>(Actor))
		{
			HideVanillaProjectAssemblyMeshes(PA);
			continue;
		}

		const FString ActorName = Actor->GetName();
		const FString ClassName = Actor->GetClass() ? Actor->GetClass()->GetName() : FString();
		const bool bActorLooksVanillaPA = MatchesVanillaLaunchVfxName(ActorName) || MatchesVanillaLaunchVfxName(ClassName);

		TInlineComponentArray<UPrimitiveComponent*> Prims;
		Actor->GetComponents<UPrimitiveComponent>(Prims);
		for (UPrimitiveComponent* Prim : Prims)
		{
			if (!IsValid(Prim))
			{
				continue;
			}
			const FString CompName = Prim->GetName();
			if (CompName.StartsWith(TEXT("FF_"), ESearchCase::IgnoreCase))
			{
				continue;
			}
			bool bHide = bActorLooksVanillaPA || MatchesVanillaLaunchVfxName(CompName);
			if (!bHide)
			{
				if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Prim))
				{
					if (const UStaticMesh* SM = SMC->GetStaticMesh())
					{
						bHide = MatchesVanillaLaunchVfxName(SM->GetName());
					}
				}
				else if (const USkeletalMeshComponent* SkMC = Cast<USkeletalMeshComponent>(Prim))
				{
					if (const USkeletalMesh* SkM = SkMC->GetSkeletalMeshAsset())
					{
						bHide = MatchesVanillaLaunchVfxName(SkM->GetName());
					}
				}
			}
			if (!bHide)
			{
				const int32 NumMats = Prim->GetNumMaterials();
				for (int32 MIdx = 0; MIdx < NumMats; ++MIdx)
				{
					if (const UMaterialInterface* Mat = Prim->GetMaterial(MIdx))
					{
						if (MatchesVanillaLaunchVfxName(Mat->GetName()))
						{
							bHide = true;
							break;
						}
					}
				}
			}
			if (bHide)
			{
				if (Prim->IsVisible())
				{
					Prim->SetVisibility(false, false);
				}
				if (!Prim->bHiddenInGame)
				{
					Prim->SetHiddenInGame(true, false);
				}
			}
		}
	}
}

void SetSkyRuneCompVisibility(UStaticMeshComponent* Comp, bool bShow)
{
	if (!IsValid(Comp))
	{
		return;
	}
	if (Comp->IsVisible() != bShow)
	{
		Comp->SetVisibility(bShow, false);
	}
	if (Comp->bHiddenInGame == bShow)
	{
		Comp->SetHiddenInGame(!bShow, false);
	}
}

uint8 ResolveCurrentSkyCircleStage(UWorld* World, const UFGGamePhase* Phase, uint8& OutVisualPhase)
{
	bool bIsGameCompleted = false;
	if (const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World))
	{
		bIsGameCompleted = GPM->GetGameIsCompleted();
	}
	const int32 LastTier = Phase ? Phase->mLastTierOfPhase : 0;
	const float Priority = Phase ? Phase->mPriority : 0.0f;
	OutVisualPhase = FantisFactoryCore::ComputeSpireVisualPhase(LastTier, Priority, bIsGameCompleted);
	if (GForcedSkyRuneStageOverride >= 0)
	{
		return static_cast<uint8>(FMath::Clamp(GForcedSkyRuneStageOverride, 0, 5));
	}
	return FantisFactoryCore::ComputeSkyRunicCircleStage(LastTier, Priority, bIsGameCompleted);
}

void ApplySkyRuneStageVisibility(FFantisSkyRuneState& State, uint8 TargetStage, bool bShowPortal)
{
	State.Stage = TargetStage;
	static constexpr uint8 MinStages[8] = { 0, 1, 2, 3, 4, 4, 5, 0 };
	for (int32 SlotIdx = 0; SlotIdx < 7; ++SlotIdx)
	{
		const bool bVisible = (TargetStage >= MinStages[SlotIdx]);
		SetSkyRuneCompVisibility(State.StageComps[SlotIdx].Get(), bVisible);
	}
	SetSkyRuneCompVisibility(State.StageComps[7].Get(), State.SurgeRemainingSec > 0.0f);
	SetSkyRuneCompVisibility(State.PortalArchComp.Get(), bShowPortal);
	SetSkyRuneCompVisibility(State.PortalHorizonComp.Get(), bShowPortal);
	SetSkyRuneCompVisibility(State.PortalStarburstComp.Get(), bShowPortal);
}

void DestroyBifrostSequenceComps(FFantisBifrostSequence& Seq)
{
	auto DestroyComp = [](auto& WeakPtr)
	{
		if (auto* Comp = WeakPtr.Get())
		{
			if (IsValid(Comp) && !Comp->IsBeingDestroyed())
			{
				Comp->DestroyComponent();
			}
		}
		WeakPtr.Reset();
	};
	DestroyComp(Seq.GroundRuneComp);
	DestroyComp(Seq.ShockwaveBaseComp);
	DestroyComp(Seq.ShockwaveCrownComp);
	DestroyComp(Seq.CoreComp);
	DestroyComp(Seq.SheathComp);
	DestroyComp(Seq.HelixAComp);
	DestroyComp(Seq.HelixBComp);
	DestroyComp(Seq.HelixUpperComp);
	for (int32 RingIdx = 0; RingIdx < 3; ++RingIdx)
	{
		DestroyComp(Seq.PulseRingComps[RingIdx]);
	}
	for (int32 SparkIdx = 0; SparkIdx < 2; ++SparkIdx)
	{
		DestroyComp(Seq.SparkStreamComps[SparkIdx]);
	}
	DestroyComp(Seq.CrownLight);
	DestroyComp(Seq.BeamAnchor);
	Seq.CoreMID.Reset();
	Seq.SheathMID.Reset();
	Seq.ShockwaveBaseGasMID.Reset();
	Seq.ShockwaveBaseStarMID.Reset();
	Seq.ShockwaveCrownGasMID.Reset();
	Seq.ShockwaveCrownStarMID.Reset();
	Seq.HelixGlowMIDs.Reset();
	Seq.AccentGlowMIDs.Reset();
}

FVector ResolveActiveSkyImpactLocation(UWorld* World, const FVector& FallbackCrownLoc)
{
	for (const FFantisSkyRuneState& Rune : GActiveSkyRunes)
	{
		if (AFGProjectAssembly* PA = Rune.ProjectAssembly.Get())
		{
			if (IsValid(PA) && PA->GetWorld() == World)
			{
				return PA->GetActorLocation() + FVector(0.0, 0.0, -175000.0);
			}
		}
	}
	if (IsValid(World))
	{
		for (TActorIterator<AFGProjectAssembly> It(World); It; ++It)
		{
			if (IsValid(*It))
			{
				return (*It)->GetActorLocation() + FVector(0.0, 0.0, -175000.0);
			}
		}
	}
	return FallbackCrownLoc + FVector(0.0, 0.0, 2350000.0);
}

/**
 * Resolves an actively playing Sequence_PA_Launch LevelSequencePlayer from PA's
 * Blueprint PALevelSequenceReference property or by scanning live LevelSequenceActors.
 */
ULevelSequencePlayer* FindActiveProjectAssemblyLaunchPlayer(
	AFGProjectAssembly* PA,
	UWorld* World,
	float& OutSeqTimeSec)
{
	OutSeqTimeSec = 0.0f;
	auto TryExtractPlayingPlayer = [&OutSeqTimeSec](ALevelSequenceActor* SeqActor) -> ULevelSequencePlayer*
	{
		if (!IsValid(SeqActor))
		{
			return nullptr;
		}
		ULevelSequencePlayer* Player = SeqActor->GetSequencePlayer();
		if (IsValid(Player) && Player->IsPlaying())
		{
			OutSeqTimeSec = static_cast<float>(Player->GetCurrentTime().AsSeconds());
			return Player;
		}
		return nullptr;
	};

	if (IsValid(PA) && PA->GetClass())
	{
		if (const FObjectPropertyBase* SeqActorProp = CastField<FObjectPropertyBase>(
			PA->GetClass()->FindPropertyByName(TEXT("PALevelSequenceReference"))))
		{
			if (ALevelSequenceActor* SeqActor = Cast<ALevelSequenceActor>(SeqActorProp->GetObjectPropertyValue_InContainer(PA)))
			{
				if (ULevelSequencePlayer* Player = TryExtractPlayingPlayer(SeqActor))
				{
					return Player;
				}
			}
		}
	}

	if (IsValid(World))
	{
		for (TActorIterator<ALevelSequenceActor> It(World); It; ++It)
		{
			ALevelSequenceActor* SeqActor = *It;
			if (!IsValid(SeqActor))
			{
				continue;
			}
			ULevelSequence* Seq = SeqActor->GetSequence();
			if (!IsValid(Seq) || !Seq->GetName().Contains(TEXT("Sequence_PA_Launch"), ESearchCase::IgnoreCase))
			{
				continue;
			}
			if (ULevelSequencePlayer* Player = TryExtractPlayingPlayer(SeqActor))
			{
				return Player;
			}
		}
	}

	return nullptr;
}

void TickSkyRuneAnimations(float Dt)
{
	GSkyDiscoveryAccumSec += Dt;
	if (GSkyDiscoveryAccumSec >= 0.5f)
	{
		GSkyDiscoveryAccumSec = 0.0f;
		if (GEngine)
		{
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				UWorld* World = Ctx.World();
				if (!IsValid(World) || !World->IsGameWorld())
				{
					continue;
				}
				const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
				const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
				const bool bCompleted = GPM ? GPM->GetGameIsCompleted() : false;
				if (!GHasLastSyncedSkyPhase
					|| GLastSyncedSkyPhase.Get() != CurPhase
					|| GLastSyncedSkyCompleted != bCompleted
					|| GLastSyncedSkyForcedStage != GForcedSkyRuneStageOverride)
				{
					GHasLastSyncedSkyPhase = true;
					GLastSyncedSkyPhase = CurPhase;
					GLastSyncedSkyCompleted = bCompleted;
					GLastSyncedSkyForcedStage = GForcedSkyRuneStageOverride;
					FFantisVisualPatcher::RefreshSkyRunicCircles(World, CurPhase);
				}
				else
				{
					for (TActorIterator<AFGProjectAssembly> It(World); It; ++It)
					{
						AFGProjectAssembly* PA = *It;
						if (!IsValid(PA))
						{
							continue;
						}
						const bool bTracked = GActiveSkyRunes.ContainsByPredicate([PA](const FFantisSkyRuneState& Item)
						{
							return Item.ProjectAssembly.Get() == PA;
						});
						if (!bTracked)
						{
							FFantisVisualPatcher::PatchProjectAssemblyVisuals(PA);
						}
					}
				}
			}
		}
	}

	FantisFactoryCore::FFantisFinaleVisualState FinaleVisual;
	UWorld* FinaleWorld = GActiveFinale.World.Get();
	if (GActiveFinale.bActive)
	{
		if (!IsValid(FinaleWorld) || !FinaleWorld->IsGameWorld())
		{
			FFantisVisualPatcher::StopPhase5GrandFinale();
			FinaleWorld = nullptr;
		}
		else
		{
			GActiveFinale.ElapsedSec += Dt;
			GActiveFinale.VanillaSweepAccumSec += Dt;
			FinaleVisual = FantisFactoryCore::EvaluatePhase5FinaleTimeline(GActiveFinale.ElapsedSec);

			if (GActiveFinale.VanillaSweepAccumSec >= 0.15f)
			{
				GActiveFinale.VanillaSweepAccumSec = 0.0f;
				SuppressVanillaPhase5LaunchActors(FinaleWorld);
			}

			if (GActiveFinale.bIsTestRun
				&& !GActiveFinale.bAscensionAudioFallbackPlayed
				&& GActiveFinale.ElapsedSec >= 107.4f)
			{
				GActiveFinale.bAscensionAudioFallbackPlayed = true;
				FFantisAudioPatcher::PlayOneShot2D(
					FinaleWorld,
					TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bifrost_Ascension.SW_FF_Bifrost_Ascension"),
					EFantisAudioBus::FactoryGeneric,
					1.15f,
					1.0f);
			}

			// Signature narrative impact surges synchronized to VO_MSG_OutroSequence timestamps
			const float ET = GActiveFinale.ElapsedSec;
			auto CheckBeat = [FinaleWorld](int32 BeatId, float AtSec, float SurgeDur)
			{
				if (GActiveFinale.LastBeatMark < BeatId && GActiveFinale.ElapsedSec >= AtSec)
				{
					GActiveFinale.LastBeatMark = BeatId;
					FFantisVisualPatcher::TriggerSkyRuneImpactSurge(FinaleWorld, SurgeDur);
				}
			};
			CheckBeat(0, 26.0f, 3.2f);
			CheckBeat(1, 56.0f, 4.0f);
			CheckBeat(2, 72.0f, 3.5f);
			CheckBeat(3, 85.0f, 3.5f);
			for (int32 Sec = 100; Sec <= 108; ++Sec)
			{
				CheckBeat(4 + (Sec - 100), static_cast<float>(Sec), 1.15f);
			}
			CheckBeat(13, 108.95f, 8.5f);

			for (FFantisBifrostSequence& Seq : GBifrostSequences)
			{
				if (Seq.bFinaleMode)
				{
					Seq.ExternalWidthMul = FinaleVisual.BeamWidthMul;
					Seq.ExternalIntensity = FinaleVisual.BeamIntensity;
				}
			}

			if (FinaleVisual.bComplete)
			{
				FFantisVisualPatcher::StopPhase5GrandFinale();
			}
		}
	}

	static constexpr float SpinRates[7] = { 4.5f, -3.2f, 2.4f, -1.8f, 6.0f, -8.0f, 1.4f };
	static constexpr float BaseZOffsets[8] = {
		0.0f, -35000.0f, -70000.0f, -105000.0f, 50000.0f, 18000.0f, -140000.0f, -175000.0f
	};

	for (int32 RuneIdx = GActiveSkyRunes.Num() - 1; RuneIdx >= 0; --RuneIdx)
	{
		FFantisSkyRuneState& State = GActiveSkyRunes[RuneIdx];
		AFGProjectAssembly* PA = State.ProjectAssembly.Get();
		if (!IsValid(PA) || PA->IsActorBeingDestroyed() || !IsValid(PA->GetWorld()))
		{
			GActiveSkyRunes.RemoveAtSwap(RuneIdx);
			continue;
		}

		UWorld* PAWorld = PA->GetWorld();
		HideVanillaProjectAssemblyMeshes(PA);

		float SeqTimeSec = 0.0f;
		ULevelSequencePlayer* LaunchPlayer = FindActiveProjectAssemblyLaunchPlayer(PA, PAWorld, SeqTimeSec);
		const bool bNowLaunchSeq = (LaunchPlayer != nullptr) || PA->IsPlayingLaunchSequence();
		if (bNowLaunchSeq)
		{
			if (!State.bWasPlayingLaunchSequence)
			{
				FFantisNarrativePatcher::PatchOutroSequence();
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("FFantisVisualPatcher: Detected Phase 5 Sequence_PA_Launch playback (seqTime=%.2fs, leadIn=%.2fs, fallbackFlag=%d)."),
					SeqTimeSec,
					FFantisNarrativePatcher::GetOutroVoiceLeadInSec(),
					LaunchPlayer ? 0 : 1);
				State.PreLaunchSweepAccumSec = 0.0f;
				SuppressVanillaPhase5LaunchActors(PAWorld);
			}

			if (!GActiveFinale.bActive)
			{
				State.PreLaunchSweepAccumSec += Dt;
				if (State.PreLaunchSweepAccumSec >= 0.15f)
				{
					State.PreLaunchSweepAccumSec = 0.0f;
					SuppressVanillaPhase5LaunchActors(PAWorld);
				}

				const float LeadInSec = (LaunchPlayer != nullptr) ? FFantisNarrativePatcher::GetOutroVoiceLeadInSec() : 0.0f;
				const float OutroElapsed = (LaunchPlayer != nullptr)
					? FantisNarrativeCore::ComputeOutroVoiceStartOffset(SeqTimeSec, LeadInSec)
					: 0.0f;

				if (OutroElapsed < 0.0f)
				{
					if (!State.bPreIgnitionTriggeredForCurrentLaunch)
					{
						State.bPreIgnitionTriggeredForCurrentLaunch = true;
						for (TActorIterator<AFGBuildableSpaceElevator> ElevIt(PAWorld); ElevIt; ++ElevIt)
						{
							if (IsValid(*ElevIt) && !(*ElevIt)->IsActorBeingDestroyed())
							{
								FFantisVisualPatcher::TriggerSpireBifrostSequence(*ElevIt, FMath::Max(16.0f, LeadInSec + 3.0f), false, 0.0f);
							}
						}
					}
				}
				else if (OutroElapsed < 120.0f && !State.bFinaleTriggeredForCurrentLaunch)
				{
					State.bFinaleTriggeredForCurrentLaunch = true;
					FFantisVisualPatcher::StartPhase5GrandFinale(PAWorld, OutroElapsed, false);
					FinaleWorld = GActiveFinale.World.Get();
					FinaleVisual = FantisFactoryCore::EvaluatePhase5FinaleTimeline(GActiveFinale.ElapsedSec);
				}
			}
		}
		else
		{
			State.bFinaleTriggeredForCurrentLaunch = false;
			State.bPreIgnitionTriggeredForCurrentLaunch = false;
			State.PreLaunchSweepAccumSec = 0.0f;
		}
		State.bWasPlayingLaunchSequence = bNowLaunchSeq;

		float SurgeEnvelope = 0.0f;
		float SurgeProgress = 0.0f;
		if (State.SurgeRemainingSec > 0.0f)
		{
			State.SurgeRemainingSec = FMath::Max(0.0f, State.SurgeRemainingSec - Dt);
			const float SafeTotal = FMath::Max(0.5f, State.SurgeTotalSec);
			SurgeProgress = 1.0f - (State.SurgeRemainingSec / SafeTotal);
			if (SurgeProgress < 0.12f)
			{
				SurgeEnvelope = SurgeProgress / 0.12f;
			}
			else if (SurgeProgress > 0.72f)
			{
				SurgeEnvelope = (1.0f - SurgeProgress) / 0.28f;
			}
			else
			{
				SurgeEnvelope = 1.0f;
			}
			SurgeEnvelope = FMath::Clamp(SurgeEnvelope, 0.0f, 1.0f);
		}

		const bool bInFinaleForWorld = GActiveFinale.bActive && (FinaleWorld == PAWorld);
		const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(PAWorld);
		const bool bCompleted = GPM ? GPM->GetGameIsCompleted() : false;

		const uint8 EffectiveStage = bInFinaleForWorld
			? FMath::Max(State.Stage, FinaleVisual.ActiveSkyStage)
			: State.Stage;
		const bool bPortalActive = FantisFactoryCore::ShouldShowPermanentSkyPortal(bCompleted, GForcedSkyRuneStageOverride)
			|| (bInFinaleForWorld && FinaleVisual.PortalOpenAlpha > 0.001f);

		static constexpr uint8 kSlotMinStages[7] = { 0, 1, 2, 3, 4, 4, 5 };
		for (int32 SlotIdx = 0; SlotIdx < 7; ++SlotIdx)
		{
			SetSkyRuneCompVisibility(State.StageComps[SlotIdx].Get(), EffectiveStage >= kSlotMinStages[SlotIdx]);
		}

		const float SpeedMul = bInFinaleForWorld
			? FinaleVisual.RingSpinMul
			: (1.0f + 2.2f * SurgeEnvelope);
		State.AnimTimeSec += Dt * SpeedMul;

		for (int32 SlotIdx = 0; SlotIdx < 7; ++SlotIdx)
		{
			UStaticMeshComponent* Comp = State.StageComps[SlotIdx].Get();
			if (!IsValid(Comp) || !Comp->IsVisible())
			{
				continue;
			}
			const float YawDeg = FMath::Fmod(State.AnimTimeSec * SpinRates[SlotIdx] + SlotIdx * 23.0f, 360.0f);
			FRotator Rot(0.0f, YawDeg, 0.0f);
			if (SlotIdx == 4)
			{
				const float TiltAmp = bInFinaleForWorld ? 14.0f : 4.0f;
				Rot.Pitch = TiltAmp * FMath::Sin(0.22f * State.AnimTimeSec);
				Rot.Roll = TiltAmp * FMath::Cos(0.18f * State.AnimTimeSec);
			}
			float ZPos = BaseZOffsets[SlotIdx];
			float ScaleXY = 6350.0f;
			if (bInFinaleForWorld)
			{
				if (SlotIdx <= 3)
				{
					ScaleXY *= (1.0f - 0.14f * FinaleVisual.CountdownCompression);
				}
				else if (SlotIdx == 6)
				{
					ZPos = FMath::Lerp(45000.0f, BaseZOffsets[6], FinaleVisual.CrownDescendAlpha);
				}
			}
			Comp->SetRelativeLocationAndRotation(FVector(0.0, 0.0, ZPos), Rot);
			Comp->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, 6350.0f));
		}

		const FLinearColor PrismaticCol = EvalThorPrismaticColor(State.AnimTimeSec * 1.45f);
		if (UMaterialInstanceDynamic* VortexMID = State.VortexGasMID.Get())
		{
			const FLinearColor CalmVortexCol(0.32f, 0.68f, 1.00f, 1.0f);
			const float MixAlpha = bInFinaleForWorld ? FMath::Max(SurgeEnvelope, 0.45f) : SurgeEnvelope;
			const FLinearColor CurVortexCol = FLinearColor::LerpUsingHSV(CalmVortexCol, PrismaticCol, MixAlpha);
			VortexMID->SetVectorParameterValue(FName(TEXT("GasColor")), CurVortexCol);
			VortexMID->SetScalarParameterValue(FName(TEXT("GasDensity")), FMath::Lerp(0.42f, 0.72f, MixAlpha));
			VortexMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), FMath::Lerp(0.20f, 1.15f, MixAlpha));
			VortexMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), FMath::Lerp(1.8f, 14.0f, MixAlpha));
		}

		for (const FFantisGlowMidEntry& Entry : State.RingGlowMIDs)
		{
			const float GlowBoost = bInFinaleForWorld
				? FMath::Max(1.0f + 4.5f * SurgeEnvelope, 1.25f + 2.8f * FinaleVisual.SupernovaBurstAlpha)
				: (1.0f + 4.5f * SurgeEnvelope);
			ApplyGlowEntryScale(Entry, GlowBoost, PrismaticCol, 0.55f * SurgeEnvelope);
		}

		if (UStaticMeshComponent* ImpactComp = State.StageComps[7].Get())
		{
			const bool bShowImpact = (State.SurgeRemainingSec > 0.0f);
			SetSkyRuneCompVisibility(ImpactComp, bShowImpact);
			if (bShowImpact)
			{
				const float BurstMul = bInFinaleForWorld ? (1.0f + 0.65f * FinaleVisual.SupernovaBurstAlpha) : 1.0f;
				const float BloomXY = 6350.0f * FMath::Lerp(0.65f, 1.45f, FMath::Clamp(SurgeProgress * 1.3f, 0.0f, 1.0f)) * BurstMul;
				const float ImpactYaw = FMath::Fmod(-14.0f * State.AnimTimeSec, 360.0f);
				ImpactComp->SetRelativeLocationAndRotation(FVector(0.0, 0.0, BaseZOffsets[7]), FRotator(0.0f, ImpactYaw, 0.0f));
				ImpactComp->SetRelativeScale3D(FVector(BloomXY, BloomXY, 6350.0f));
				if (UMaterialInstanceDynamic* ImpactGasMID = State.ImpactGasMID.Get())
				{
					ImpactGasMID->SetVectorParameterValue(FName(TEXT("GasColor")), PrismaticCol);
					ImpactGasMID->SetScalarParameterValue(FName(TEXT("GasDensity")), 0.68f * SurgeEnvelope);
					ImpactGasMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), 1.4f);
					ImpactGasMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), 16.0f * SurgeEnvelope);
				}
				if (UMaterialInstanceDynamic* ImpactStarMID = State.ImpactStarMID.Get())
				{
					ImpactStarMID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), PrismaticCol);
					ImpactStarMID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 18.0f * SurgeEnvelope);
				}
			}
		}

		// Golden-Prismatic Astral Portal overhead (permanent once open / Stage 5 complete)
		SetSkyRuneCompVisibility(State.PortalArchComp.Get(), bPortalActive);
		SetSkyRuneCompVisibility(State.PortalHorizonComp.Get(), bPortalActive);
		SetSkyRuneCompVisibility(State.PortalStarburstComp.Get(), bPortalActive);
		if (bPortalActive)
		{
			const float PortalAlpha = bInFinaleForWorld ? FinaleVisual.PortalOpenAlpha : 1.0f;
			const float BurstAlpha = bInFinaleForWorld ? FinaleVisual.SupernovaBurstAlpha : 0.0f;
			const float PortalBaseXY = 6350.0f * FMath::Lerp(0.05f, 1.0f, PortalAlpha);
			const float Breath = 0.90f + 0.10f * FMath::Sin(State.AnimTimeSec * 0.85f);
			const FLinearColor GoldPortalCol(1.00f, 0.82f, 0.28f, 1.0f);
			const FLinearColor ShimmerCol = FLinearColor::LerpUsingHSV(GoldPortalCol, PrismaticCol, 0.35f + 0.40f * BurstAlpha);

			if (UStaticMeshComponent* Arch = State.PortalArchComp.Get())
			{
				Arch->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, 95000.0),
					FRotator(0.0f, FMath::Fmod(State.AnimTimeSec * 1.6f, 360.0f), 0.0f));
				Arch->SetRelativeScale3D(FVector(PortalBaseXY, PortalBaseXY, 6350.0f));
			}
			if (UStaticMeshComponent* Horizon = State.PortalHorizonComp.Get())
			{
				Horizon->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, 105000.0),
					FRotator(0.0f, FMath::Fmod(-State.AnimTimeSec * 4.2f + 360.0f, 360.0f), 0.0f));
				Horizon->SetRelativeScale3D(FVector(PortalBaseXY, PortalBaseXY, 6350.0f));
				if (UMaterialInstanceDynamic* HorizonGasMID = State.PortalHorizonGasMID.Get())
				{
					HorizonGasMID->SetVectorParameterValue(FName(TEXT("GasColor")), ShimmerCol);
					HorizonGasMID->SetScalarParameterValue(FName(TEXT("GasDensity")), 0.62f * PortalAlpha);
					HorizonGasMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), FMath::Lerp(0.32f, 1.45f, BurstAlpha));
					HorizonGasMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), (5.5f * Breath + 18.0f * BurstAlpha) * PortalAlpha);
				}
				if (UMaterialInstanceDynamic* HorizonGlassMID = State.PortalHorizonGlassMID.Get())
				{
					HorizonGlassMID->SetVectorParameterValue(FName(TEXT("GlassColor")), ShimmerCol);
					HorizonGlassMID->SetScalarParameterValue(FName(TEXT("EdgeGlow")), (6.0f + 16.0f * BurstAlpha) * PortalAlpha);
					HorizonGlassMID->SetScalarParameterValue(FName(TEXT("EdgeOpacity")), 0.68f * PortalAlpha);
					HorizonGlassMID->SetScalarParameterValue(FName(TEXT("CenterOpacity")), 0.18f * PortalAlpha);
				}
			}
			if (UStaticMeshComponent* Starburst = State.PortalStarburstComp.Get())
			{
				const float BurstXY = PortalBaseXY * (1.0f + 0.85f * BurstAlpha);
				Starburst->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, 115000.0),
					FRotator(0.0f, FMath::Fmod(State.AnimTimeSec * 2.4f, 360.0f), 0.0f));
				Starburst->SetRelativeScale3D(FVector(BurstXY, BurstXY, 6350.0f));
				if (UMaterialInstanceDynamic* SBGasMID = State.PortalStarburstGasMID.Get())
				{
					SBGasMID->SetVectorParameterValue(FName(TEXT("GasColor")), ShimmerCol);
					SBGasMID->SetScalarParameterValue(FName(TEXT("GasDensity")), (0.36f + 0.45f * BurstAlpha) * PortalAlpha);
					SBGasMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), FMath::Lerp(0.25f, 1.35f, BurstAlpha));
					SBGasMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), (4.5f + 18.0f * BurstAlpha) * PortalAlpha);
				}
			}
			const float PortalGlowScale = (2.6f * Breath + 8.5f * BurstAlpha) * PortalAlpha;
			for (const FFantisGlowMidEntry& Entry : State.PortalGlowMIDs)
			{
				ApplyGlowEntryScale(Entry, PortalGlowScale, ShimmerCol, 0.42f + 0.38f * BurstAlpha);
			}
		}
	}
}

void TickBifrostSequences(float Dt)
{
	TArray<AFGBuildableSpaceElevator*> NewlyFinishedSpires;
	for (auto It = GTrackedSpireBuildEffects.CreateIterator(); It; ++It)
	{
		AFGBuildableSpaceElevator* TrackedElev = It.Key().Get();
		if (!IsValid(TrackedElev) || TrackedElev->IsActorBeingDestroyed() || !IsValid(TrackedElev->GetWorld()))
		{
			It.RemoveCurrent();
			continue;
		}
		if (TrackedElev->IsPlayingBuildEffect())
		{
			It.Value() = true;
		}
		else if (It.Value())
		{
			It.Value() = false;
			NewlyFinishedSpires.Add(TrackedElev);
		}
	}
	for (AFGBuildableSpaceElevator* FinishedElev : NewlyFinishedSpires)
	{
		FFantisVisualPatcher::OnSpaceElevatorBuildFinished(FinishedElev);
	}

	for (int32 SeqIdx = GBifrostSequences.Num() - 1; SeqIdx >= 0; --SeqIdx)
	{
		FFantisBifrostSequence& Seq = GBifrostSequences[SeqIdx];
		AFGBuildableSpaceElevator* Elev = Seq.Elevator.Get();
		if (!IsValid(Elev) || Elev->IsActorBeingDestroyed() || !IsValid(Elev->GetWorld()))
		{
			DestroyBifrostSequenceComps(Seq);
			GBifrostSequences.RemoveAtSwap(SeqIdx);
			continue;
		}

		UWorld* World = Elev->GetWorld();
		Seq.LastKnownElevLoc = Elev->GetActorLocation();

		uint8 VisualPhase = 1;
		const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
		ResolveCurrentSkyCircleStage(World, GPM ? GPM->GetCurrentGamePhase() : nullptr, VisualPhase);
		const float CrownHeightCm = FantisFactoryCore::ComputeSpireCrownHeightCm(VisualPhase);
		const FVector CrownWorldLoc = Seq.LastKnownElevLoc + FVector(0.0, 0.0, CrownHeightCm);

		if (UPointLightComponent* Light = Seq.CrownLight.Get())
		{
			Light->SetRelativeLocation(FVector(0.0, 0.0, CrownHeightCm));
		}

		if (Seq.StartDelaySec > 0.0f)
		{
			Seq.StartDelaySec = FMath::Max(0.0f, Seq.StartDelaySec - Dt);
			if (Seq.StartDelaySec > 0.0f)
			{
				if (UStaticMeshComponent* Rune = Seq.GroundRuneComp.Get())
				{
					Rune->SetVisibility(false, false);
					Rune->SetHiddenInGame(true, false);
				}
				if (UPointLightComponent* Light = Seq.CrownLight.Get())
				{
					Light->SetVisibility(false);
					Light->SetIntensity(0.0f);
				}
				continue;
			}
		}

		if (!Seq.bAudioPlayed)
		{
			Seq.bAudioPlayed = true;
			FFantisAudioPatcher::NotifyBifrostAscensionPlayed();
			FFantisAudioPatcher::PlayOneShotAtLocation(
				World,
				TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bifrost_Ascension.SW_FF_Bifrost_Ascension"),
				CrownWorldLoc,
				EFantisAudioBus::FactoryGeneric,
				EFantisAttenuationPreset::DistantBell,
				1.35f,
				1.0f);
		}

		Seq.ElapsedSec += Dt;

		const float Dur = FMath::Max(8.0f, Seq.DurationSec);
		if (Seq.ElapsedSec >= Dur)
		{
			DestroyBifrostSequenceComps(Seq);
			GBifrostSequences.RemoveAtSwap(SeqIdx);
			continue;
		}

		const FVector SkyTargetLoc = ResolveActiveSkyImpactLocation(World, CrownWorldLoc);
		const FVector AimVec = SkyTargetLoc - CrownWorldLoc;
		const float BeamDist = FMath::Max(50000.0f, static_cast<float>(AimVec.Size()));
		if (USceneComponent* Anchor = Seq.BeamAnchor.Get())
		{
			const FRotator AimWorldRot = FRotationMatrix::MakeFromZ(AimVec.GetSafeNormal(0.001, FVector::UpVector)).Rotator();
			Anchor->SetWorldLocationAndRotation(CrownWorldLoc, AimWorldRot);
		}

		const float T = Seq.ElapsedSec;
		constexpr float kIgnitionEnd = 1.5f;
		constexpr float kStrikeEnd = 2.1f;
		constexpr float kShockwaveStart = 2.05f;
		const float FadeStart = FMath::Max(kStrikeEnd + 1.0f, Dur - 3.5f);

		float FadeMul = 1.0f;
		if (Seq.bFinaleMode)
		{
			FadeMul = FMath::Clamp(Seq.ExternalIntensity, 0.0f, 1.5f);
		}
		else if (T > FadeStart)
		{
			FadeMul = FMath::Clamp((Dur - T) / FMath::Max(0.5f, Dur - FadeStart), 0.0f, 1.0f);
			FadeMul = FMath::SmoothStep(0.0f, 1.0f, FadeMul);
		}

		float ReachFrac = 1.0f;
		if (T < kIgnitionEnd)
		{
			const float U = FMath::SmoothStep(0.0f, 1.0f, T / kIgnitionEnd);
			ReachFrac = FMath::Lerp(0.02f, 0.06f, U);
		}
		else if (T < kStrikeEnd)
		{
			const float U = FMath::Clamp((T - kIgnitionEnd) / (kStrikeEnd - kIgnitionEnd), 0.0f, 1.0f);
			const float EaseOut = 1.0f - FMath::Pow(1.0f - U, 3.0f);
			ReachFrac = FMath::Lerp(0.06f, 1.0f, EaseOut);
		}

		if (!Seq.bImpactTriggered && T >= kShockwaveStart)
		{
			Seq.bImpactTriggered = true;
			FFantisVisualPatcher::TriggerSkyRuneImpactSurge(
				World,
				Seq.bFinaleMode ? 3.5f : FMath::Max(2.5f, Dur - kShockwaveStart));
		}

		const float IgnitionPower = FMath::Clamp(T / 0.65f, 0.0f, 1.0f);
		const float ClampedFade = FMath::Clamp(FadeMul, 0.0f, 1.0f);
		const float WidthEnv = FMath::Lerp(0.04f, 1.0f, ClampedFade)
			* FMath::Lerp(0.45f, 1.0f, IgnitionPower)
			* (Seq.bFinaleMode ? Seq.ExternalWidthMul : 1.0f);
		const float Crackle = 1.0f + 0.08f * FMath::Sin(23.0f * T) + 0.04f * FMath::Cos(37.0f * T);
		const FLinearColor PrismaticCol = EvalThorPrismaticColor(T * 1.35f);
		const FLinearColor SheathCol = EvalThorPrismaticColor(T * 1.35f + 1.5f);

		if (UStaticMeshComponent* Rune = Seq.GroundRuneComp.Get())
		{
			const float RuneSpin = (T < kIgnitionEnd) ? FMath::Lerp(15.0f, 95.0f, T / kIgnitionEnd) : (95.0f * ClampedFade);
			const float RuneYaw = FMath::Fmod(T * (30.0f + RuneSpin * 0.7f), 360.0f);
			Rune->SetVisibility(true, false);
			Rune->SetHiddenInGame(false, false);
			Rune->SetRelativeLocationAndRotation(FVector(0.0, 0.0, 15.0), FRotator(0.0f, RuneYaw, 0.0f));
			Rune->SetRelativeScale3D(FVector(FMath::Lerp(0.9f, 1.35f, FMath::Min(1.0f, T / kStrikeEnd)) * FMath::Lerp(0.75f, 1.0f, ClampedFade)));
		}

		const float FullCoreZ = BeamDist / 10000.0f;
		const float CurCoreZ = FullCoreZ * ReachFrac;
		const float CoreXY = 1.85f * WidthEnv * Crackle;
		if (UStaticMeshComponent* Core = Seq.CoreComp.Get())
		{
			Core->SetVisibility(true, false);
			Core->SetHiddenInGame(false, false);
			Core->SetRelativeScale3D(FVector(CoreXY, CoreXY, CurCoreZ));
			if (UMaterialInstanceDynamic* CoreMID = Seq.CoreMID.Get())
			{
				const FLinearColor WhiteGold(1.00f, 0.96f, 0.82f, 1.0f);
				const FLinearColor CoreCol = FLinearColor::LerpUsingHSV(WhiteGold, PrismaticCol, 0.22f);
				const float CoreEmissive = FMath::Lerp(10.0f, 24.0f, IgnitionPower) * FadeMul;
				CoreMID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), CoreCol);
				CoreMID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), CoreEmissive);
			}
		}

		const float SheathXY = 2.65f * WidthEnv;
		if (UStaticMeshComponent* Sheath = Seq.SheathComp.Get())
		{
			Sheath->SetVisibility(true, false);
			Sheath->SetHiddenInGame(false, false);
			Sheath->SetRelativeScale3D(FVector(SheathXY, SheathXY, CurCoreZ));
			if (UMaterialInstanceDynamic* SheathMID = Seq.SheathMID.Get())
			{
				SheathMID->SetVectorParameterValue(FName(TEXT("GlassColor")), SheathCol);
				SheathMID->SetScalarParameterValue(FName(TEXT("EdgeGlow")), 9.5f * FadeMul * IgnitionPower);
				SheathMID->SetScalarParameterValue(FName(TEXT("EdgeOpacity")), FMath::Clamp(0.72f * FadeMul, 0.0f, 0.92f));
				SheathMID->SetScalarParameterValue(FName(TEXT("CenterOpacity")), FMath::Clamp(0.14f * FadeMul, 0.0f, 0.26f));
			}
		}

		const float HelixAppear = FMath::Clamp((T - 0.35f) / 0.65f, 0.0f, 1.0f);
		const float HelixScaleXY = 2.40f * WidthEnv * FMath::Lerp(0.4f, 1.0f, HelixAppear);
		if (UStaticMeshComponent* HelixA = Seq.HelixAComp.Get())
		{
			const bool bShowHelixA = (HelixAppear > 0.02f);
			HelixA->SetVisibility(bShowHelixA, false);
			HelixA->SetHiddenInGame(!bShowHelixA, false);
			if (bShowHelixA)
			{
				const float HelixAZ = FMath::Min(2.5f, (BeamDist * ReachFrac) / 40000.0f);
				HelixA->SetRelativeRotation(FRotator(0.0f, FMath::Fmod(220.0f * T, 360.0f), 0.0f));
				HelixA->SetRelativeScale3D(FVector(HelixScaleXY, HelixScaleXY, FMath::Max(0.1f, HelixAZ)));
			}
		}
		if (UStaticMeshComponent* HelixB = Seq.HelixBComp.Get())
		{
			const bool bShowHelixB = (HelixAppear > 0.05f);
			HelixB->SetVisibility(bShowHelixB, false);
			HelixB->SetHiddenInGame(!bShowHelixB, false);
			if (bShowHelixB)
			{
				const float HelixBZ = FMath::Min(3.0f, (BeamDist * ReachFrac) / 40000.0f);
				HelixB->SetRelativeRotation(FRotator(0.0f, FMath::Fmod(-185.0f * T + 360.0f, 360.0f), 0.0f));
				HelixB->SetRelativeScale3D(FVector(HelixScaleXY * 0.95f, HelixScaleXY * 0.95f, FMath::Max(0.1f, HelixBZ)));
			}
		}
		if (UStaticMeshComponent* HelixUpper = Seq.HelixUpperComp.Get())
		{
			const float UpperReachCm = BeamDist * ReachFrac - 90000.0f;
			const bool bShowUpper = (UpperReachCm > 5000.0f);
			HelixUpper->SetVisibility(bShowUpper, false);
			HelixUpper->SetHiddenInGame(!bShowUpper, false);
			if (bShowUpper)
			{
				const float UpperScaleZ = FMath::Max(1.0f, UpperReachCm / 40000.0f);
				const float UpperXY = 4.0f * WidthEnv;
				HelixUpper->SetRelativeLocationAndRotation(
					FVector(0.0, 0.0, 90000.0),
					FRotator(0.0f, FMath::Fmod(90.0f * T, 360.0f), 0.0f));
				HelixUpper->SetRelativeScale3D(FVector(UpperXY, UpperXY, UpperScaleZ));
			}
		}

		for (const FFantisGlowMidEntry& Entry : Seq.HelixGlowMIDs)
		{
			ApplyGlowEntryScale(Entry, 1.35f * FadeMul * HelixAppear, PrismaticCol, 0.0f);
		}
		for (const FFantisGlowMidEntry& Entry : Seq.AccentGlowMIDs)
		{
			ApplyGlowEntryScale(Entry, 1.45f * FadeMul * IgnitionPower, PrismaticCol, 0.15f);
		}

		const bool bShowRings = (T >= kIgnitionEnd);
		for (int32 RingIdx = 0; RingIdx < 3; ++RingIdx)
		{
			UStaticMeshComponent* Ring = Seq.PulseRingComps[RingIdx].Get();
			if (!IsValid(Ring))
			{
				continue;
			}
			Ring->SetVisibility(bShowRings, false);
			Ring->SetHiddenInGame(!bShowRings, false);
			if (bShowRings)
			{
				const float RingCycle = FMath::Fmod((T - kIgnitionEnd) / 1.1f + RingIdx * 0.3333f, 1.0f);
				const float RingZ = FMath::Lerp(0.0f, FMath::Min(90000.0f, BeamDist * 0.9f), RingCycle);
				const float RingScaleXY = FMath::Lerp(1.8f, 4.2f, RingCycle) * WidthEnv;
				const float RingYaw = FMath::Fmod(120.0f * T + RingIdx * 90.0f, 360.0f);
				Ring->SetRelativeLocationAndRotation(FVector(0.0, 0.0, RingZ), FRotator(0.0f, RingYaw, 0.0f));
				Ring->SetRelativeScale3D(FVector(RingScaleXY, RingScaleXY, 1.2f * FadeMul));
			}
		}

		const bool bShowSparks = (T >= 0.8f);
		for (int32 SparkIdx = 0; SparkIdx < 2; ++SparkIdx)
		{
			UStaticMeshComponent* Spark = Seq.SparkStreamComps[SparkIdx].Get();
			if (!IsValid(Spark))
			{
				continue;
			}
			Spark->SetVisibility(bShowSparks, false);
			Spark->SetHiddenInGame(!bShowSparks, false);
			if (bShowSparks)
			{
				const float ClimbZ = FMath::Fmod((T - 0.8f) * 24000.0f + SparkIdx * 26000.0f, 52000.0f);
				const float SparkYaw = FMath::Fmod(((SparkIdx == 0) ? 140.0f : -160.0f) * T, 360.0f);
				Spark->SetRelativeLocationAndRotation(FVector(0.0, 0.0, ClimbZ), FRotator(0.0f, SparkYaw, 0.0f));
				Spark->SetRelativeScale3D(FVector(1.65f * WidthEnv, 1.65f * WidthEnv, 2.0f));
			}
		}

		auto UpdateShockwaveComp = [T, kShockwaveStart, &PrismaticCol](
			UStaticMeshComponent* Comp,
			UMaterialInstanceDynamic* GasMID,
			UMaterialInstanceDynamic* StarMID,
			float LocalZ,
			float MinXY,
			float MaxXY)
		{
			if (!IsValid(Comp))
			{
				return;
			}
			const float SwTime = T - kShockwaveStart;
			const bool bShow = (SwTime >= 0.0f && SwTime <= 2.4f);
			Comp->SetVisibility(bShow, false);
			Comp->SetHiddenInGame(!bShow, false);
			if (bShow)
			{
				const float U = FMath::Clamp(SwTime / 2.4f, 0.0f, 1.0f);
				const float Ease = 1.0f - FMath::Pow(1.0f - U, 3.0f);
				const float Fade = 1.0f - U;
				const float ScaleXY = FMath::Lerp(MinXY, MaxXY, Ease);
				Comp->SetRelativeLocationAndRotation(FVector(0.0, 0.0, LocalZ), FRotator(0.0f, FMath::Fmod(45.0f * T, 360.0f), 0.0f));
				Comp->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, 1.5f));
				if (IsValid(GasMID))
				{
					GasMID->SetVectorParameterValue(FName(TEXT("GasColor")), PrismaticCol);
					GasMID->SetScalarParameterValue(FName(TEXT("GasDensity")), 0.72f * Fade);
					GasMID->SetScalarParameterValue(FName(TEXT("GasSpeed")), 1.6f);
					GasMID->SetScalarParameterValue(FName(TEXT("GasEmissive")), 16.0f * Fade);
				}
				if (IsValid(StarMID))
				{
					StarMID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), PrismaticCol);
					StarMID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 20.0f * Fade);
				}
			}
		};
		UpdateShockwaveComp(
			Seq.ShockwaveBaseComp.Get(),
			Seq.ShockwaveBaseGasMID.Get(),
			Seq.ShockwaveBaseStarMID.Get(),
			50.0f,
			0.8f,
			14.0f);
		UpdateShockwaveComp(
			Seq.ShockwaveCrownComp.Get(),
			Seq.ShockwaveCrownGasMID.Get(),
			Seq.ShockwaveCrownStarMID.Get(),
			BeamDist,
			25.0f,
			200.0f);

		if (UPointLightComponent* Light = Seq.CrownLight.Get())
		{
			const float LightLevel = (T < kIgnitionEnd)
				? FMath::Lerp(12.0f, 55.0f, T / kIgnitionEnd)
				: (68.0f * FadeMul * (0.85f + 0.15f * FMath::Sin(14.0f * T)));
			Light->SetVisibility(LightLevel > 0.25f);
			Light->SetIntensity(LightLevel);
			Light->SetLightColor(PrismaticCol);
		}
	}
}

bool ShouldShowEquipmentReplacement(const AFGEquipment* Equipment, bool bRequestedVisible, bool bHideInFirstPerson = false)
{
	if (!IsValid(Equipment) || !bRequestedVisible || !Equipment->IsEquipped() || Equipment->IsHidden())
	{
		return false;
	}
	if (bHideInFirstPerson)
	{
		const AFGCharacterPlayer* OwnerChar = Equipment->GetInstigatorCharacter();
		if (IsValid(OwnerChar) && OwnerChar->IsFirstPerson())
		{
			return false;
		}
	}
	return true;
}

void SyncSingleObjectScanner(AFGObjectScanner* Scanner, bool bAllowVisible)
{
	if (!IsValid(Scanner) || IsRunningDedicatedServer())
	{
		return;
	}

	auto TurnOffScannerPointLights = [Scanner]()
	{
		TArray<UPointLightComponent*> Lights;
		Scanner->GetComponents<UPointLightComponent>(Lights);
		for (UPointLightComponent* Light : Lights)
		{
			if (IsValid(Light) && (Light->IsVisible() || !Light->bHiddenInGame))
			{
				Light->SetVisibility(false, false);
				Light->SetHiddenInGame(true, false);
			}
		}
	};

	USkeletalMeshComponent* SkelComp = Scanner->mScannerSkeletalMesh;

	if (!Scanner->IsEquipped())
	{
		if (IsValid(SkelComp) && (SkelComp->IsVisible() || !SkelComp->bHiddenInGame))
		{
			SkelComp->SetVisibility(false, false);
			SkelComp->SetHiddenInGame(true, false);
		}
		TurnOffScannerPointLights();
		if (!Scanner->IsHidden())
		{
			Scanner->SetActorHiddenInGame(true);
		}
		USceneComponent* RootComp = Scanner->GetRootComponent();
		if (IsValid(RootComp) && IsValid(RootComp->GetAttachParent()))
		{
			Scanner->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		}
		return;
	}

	bool bShow = bAllowVisible && !Scanner->IsHidden();
	AFGCharacterPlayer* OwnerChar = Scanner->GetInstigatorCharacter();
	if (bShow && IsValid(OwnerChar))
	{
		USkeletalMeshComponent* ExpectedMesh = OwnerChar->GetMainMesh();
		if (IsValid(ExpectedMesh))
		{
			USceneComponent* RootComp = Scanner->GetRootComponent();
			const FName HandSocketName(TEXT("hand_rSocket"));
			if (Scanner->GetAttachParentActor() != OwnerChar
				|| (IsValid(RootComp) && RootComp->GetAttachParent() != ExpectedMesh)
				|| Scanner->GetAttachParentSocketName() != HandSocketName)
			{
				Scanner->AttachToComponent(
					ExpectedMesh,
					FAttachmentTransformRules::SnapToTargetNotIncludingScale,
					HandSocketName);
				if (IsValid(RootComp))
				{
					RootComp->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
				}
			}

			// Suppress rendering while hand_rSocket sits in collapsed ref pose at the player's feet (0,0,0)
			// while hand_r remains raised at torso/hand height.
			const FName HandBoneName(TEXT("hand_r"));
			if (ExpectedMesh->DoesSocketExist(HandSocketName) && ExpectedMesh->DoesSocketExist(HandBoneName))
			{
				const FVector SocketLoc = ExpectedMesh->GetSocketTransform(HandSocketName, RTS_Component).GetLocation();
				const FVector HandRLoc = ExpectedMesh->GetSocketTransform(HandBoneName, RTS_Component).GetLocation();
				if (SocketLoc.SizeSquared() < 100.0 && HandRLoc.Z > 40.0)
				{
					bShow = false;
				}
			}
		}
	}

	if (!IsValid(SkelComp))
	{
		return;
	}

	if (SkelComp->IsVisible() != bShow)
	{
		SkelComp->SetVisibility(bShow, false);
	}
	if (SkelComp->bHiddenInGame == bShow)
	{
		SkelComp->SetHiddenInGame(!bShow, false);
	}
	if (!bShow)
	{
		TurnOffScannerPointLights();
	}

	UMaterialInstanceDynamic* MID_1P = GCachedObjectScannerReskinMID_1P.Get();
	UMaterialInstanceDynamic* MID_3P = GCachedObjectScannerReskinMID_3P.Get();
	if (IsValid(MID_1P) && IsValid(MID_3P))
	{
		int32 BodySlot = SkelComp->GetMaterialIndex(FName(TEXT("ObjectScanner")));
		if (BodySlot == INDEX_NONE && SkelComp->GetNumMaterials() > 0)
		{
			UMaterialInterface* Slot0Mat = SkelComp->GetMaterial(0);
			const FString Slot0Name = IsValid(Slot0Mat) ? Slot0Mat->GetName() : FString();
			if (!Slot0Name.Contains(TEXT("Screen"), ESearchCase::IgnoreCase)
				&& !Slot0Name.Contains(TEXT("Glass"), ESearchCase::IgnoreCase))
			{
				BodySlot = 0;
			}
		}
		if (BodySlot != INDEX_NONE)
		{
			UMaterialInterface* CurMat = SkelComp->GetMaterial(BodySlot);
			const bool bIs1P = (OwnerChar != nullptr)
				? OwnerChar->IsFirstPerson()
				: (CurMat == MID_1P || (IsValid(CurMat) && CurMat->GetName().Contains(TEXT("_1p"), ESearchCase::IgnoreCase)));
			UMaterialInterface* TargetMID = bIs1P ? MID_1P : MID_3P;
			if (CurMat != TargetMID)
			{
				SkelComp->SetMaterial(BodySlot, TargetMID);
			}
		}
	}
}

void SyncSingleResourceScanner(AFGResourceScanner* ResourceScanner)
{
	if (!IsValid(ResourceScanner) || IsRunningDedicatedServer())
	{
		return;
	}

	const FName StaffTag(TEXT("FF_ResourceScannerStaffMesh"));
	TArray<USkeletalMeshComponent*> SkelComponents;
	ResourceScanner->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		if (!SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			&& !CompName.Equals(TEXT("BuildGun"), ESearchCase::IgnoreCase))
		{
			continue;
		}

		for (USceneComponent* Child : SkelComp->GetAttachChildren())
		{
			UStaticMeshComponent* PartSMC = Cast<UStaticMeshComponent>(Child);
			if (!IsValid(PartSMC) || !PartSMC->ComponentTags.Contains(StaffTag))
			{
				continue;
			}

			// Strictly mirror vanilla BuildGun component visibility so the staff never shows when idle at buildgun_Socket (feet).
			const bool bShowStaff = ResourceScanner->IsEquipped()
				&& !ResourceScanner->IsHidden()
				&& SkelComp->IsVisible()
				&& !SkelComp->bHiddenInGame;
			if (PartSMC->bOnlyOwnerSee != SkelComp->bOnlyOwnerSee)
			{
				PartSMC->SetOnlyOwnerSee(SkelComp->bOnlyOwnerSee);
			}
			if (PartSMC->bOwnerNoSee != SkelComp->bOwnerNoSee)
			{
				PartSMC->SetOwnerNoSee(SkelComp->bOwnerNoSee);
			}
			if (PartSMC->IsVisible() != bShowStaff)
			{
				PartSMC->SetVisibility(bShowStaff, false);
			}
			if (PartSMC->bHiddenInGame == bShowStaff)
			{
				PartSMC->SetHiddenInGame(!bShowStaff, false);
			}
		}
	}
}

void SyncSinglePlayerHands(AFGCharacterPlayer* Player)
{
	if (!IsValid(Player) || IsRunningDedicatedServer())
	{
		return;
	}

	auto ApplyGloveMat = [](USkeletalMeshComponent* SkelComp, UMaterialInstanceDynamic* TargetMID)
	{
		if (!IsValid(SkelComp) || !IsValid(TargetMID))
		{
			return;
		}
		int32 GloveSlot = SkelComp->GetMaterialIndex(FName(TEXT("PioneerGlove_01")));
		if (GloveSlot == INDEX_NONE && SkelComp->GetNumMaterials() > 1)
		{
			if (const UMaterialInterface* Slot1Mat = SkelComp->GetMaterial(1))
			{
				if (Slot1Mat->GetName().Contains(TEXT("Glove"), ESearchCase::IgnoreCase))
				{
					GloveSlot = 1;
				}
			}
		}
		if (GloveSlot != INDEX_NONE && SkelComp->GetMaterial(GloveSlot) != TargetMID)
		{
			SkelComp->SetMaterial(GloveSlot, TargetMID);
		}
	};

	ApplyGloveMat(Player->GetMesh1P(), GCachedPioneerGloveReskinMID_1P.Get());
	ApplyGloveMat(Player->Get3PMesh(), GCachedPioneerGloveReskinMID_3P.Get());
}

void ConfigureHoverGrip1PComponent(UStaticMeshComponent* GripSMC)
{
	if (!IsValid(GripSMC))
	{
		return;
	}
	if (UMaterialInstanceDynamic* GripMID = GCachedHoverGrip1PMID.Get())
	{
		const int32 NumMats = GripSMC->GetNumMaterials();
		for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
		{
			if (GripSMC->GetMaterial(SlotIdx) != GripMID)
			{
				GripSMC->SetMaterial(SlotIdx, GripMID);
			}
		}
	}
	if (!GripSMC->bOnlyOwnerSee)
	{
		GripSMC->SetOnlyOwnerSee(true);
	}
	if (GripSMC->bOwnerNoSee)
	{
		GripSMC->SetOwnerNoSee(false);
	}
	if (!GripSMC->bSelfShadowOnly)
	{
		GripSMC->bSelfShadowOnly = true;
		GripSMC->MarkRenderStateDirty();
	}
	if (!FMath::IsNearlyEqual(GripSMC->BoundsScale, 2.5f))
	{
		GripSMC->SetBoundsScale(2.5f);
	}
}

void ConfigureArcaneArquebusComponent(const AFGEquipment* Equipment, UStaticMeshComponent* GunSMC)
{
	if (!IsValid(Equipment) || !IsValid(GunSMC))
	{
		return;
	}

	const AFGCharacterPlayer* OwnerChar = Equipment->GetInstigatorCharacter();
	const bool bIsFirstPerson = IsValid(OwnerChar)
		? OwnerChar->IsFirstPerson()
		: (Equipment->GetInstigatorCameraMode() == ECameraMode::ECM_FirstPerson);
	UMaterialInstanceDynamic* TargetMID = bIsFirstPerson
		? (GCachedArcaneArquebusMID_1P.IsValid() ? GCachedArcaneArquebusMID_1P.Get() : GCachedArcaneArquebusMID_3P.Get())
		: (GCachedArcaneArquebusMID_3P.IsValid() ? GCachedArcaneArquebusMID_3P.Get() : GCachedArcaneArquebusMID_1P.Get());
	if (IsValid(TargetMID))
	{
		const int32 NumMats = GunSMC->GetNumMaterials();
		for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
		{
			if (GunSMC->GetMaterial(SlotIdx) != TargetMID)
			{
				GunSMC->SetMaterial(SlotIdx, TargetMID);
			}
		}
	}

	if (GunSMC->bSelfShadowOnly != bIsFirstPerson)
	{
		GunSMC->bSelfShadowOnly = bIsFirstPerson;
		GunSMC->MarkRenderStateDirty();
	}
	const float DesiredBoundsScale = bIsFirstPerson ? 2.5f : 1.0f;
	if (!FMath::IsNearlyEqual(GunSMC->BoundsScale, DesiredBoundsScale))
	{
		GunSMC->SetBoundsScale(DesiredBoundsScale);
	}
}

void SyncSingleArcaneArquebus(AFGWeapon* Weapon)
{
	if (!IsValid(Weapon) || IsRunningDedicatedServer())
	{
		return;
	}

	const FName GunTag(TEXT("FF_ArcaneArquebusMesh"));
	TArray<UStaticMeshComponent*> StaticComps;
	Weapon->GetComponents<UStaticMeshComponent>(StaticComps);
	for (UStaticMeshComponent* SMC : StaticComps)
	{
		if (IsValid(SMC) && SMC->ComponentTags.Contains(GunTag))
		{
			ConfigureArcaneArquebusComponent(Weapon, SMC);
		}
	}
}

void SyncSingleHoverPack1P(AFGHoverPack* HoverPack)
{
	if (!IsValid(HoverPack) || IsRunningDedicatedServer())
	{
		return;
	}

	const AFGCharacterPlayer* OwnerChar = HoverPack->GetInstigatorCharacter();
	const bool bOwnerFirstPerson = IsValid(OwnerChar) && OwnerChar->IsFirstPerson();
	const FName LeftTag(TEXT("FF_HoverGripLeftMesh"));
	const FName RightTag(TEXT("FF_HoverGripRightMesh"));

	TArray<USkeletalMeshComponent*> SkelComponents;
	HoverPack->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		if (!SkelName.Contains(TEXT("1pHoverPack"), ESearchCase::IgnoreCase)
			&& !CompName.Contains(TEXT("Hoverpack_1P"), ESearchCase::IgnoreCase))
		{
			continue;
		}

		if (SkelComp->bRenderInMainPass)
		{
			HideMeshRenderPassKeepVisibility(SkelComp);
		}

		const bool bShow1P = HoverPack->IsEquipped()
			&& !HoverPack->IsHidden()
			&& bOwnerFirstPerson
			&& SkelComp->IsVisible()
			&& !SkelComp->bHiddenInGame;

		for (USceneComponent* Child : SkelComp->GetAttachChildren())
		{
			UStaticMeshComponent* GripSMC = Cast<UStaticMeshComponent>(Child);
			if (!IsValid(GripSMC)
				|| (!GripSMC->ComponentTags.Contains(LeftTag) && !GripSMC->ComponentTags.Contains(RightTag)))
			{
				continue;
			}
			ConfigureHoverGrip1PComponent(GripSMC);
			if (GripSMC->IsVisible() != bShow1P)
			{
				GripSMC->SetVisibility(bShow1P, false);
			}
			if (GripSMC->bHiddenInGame == bShow1P)
			{
				GripSMC->SetHiddenInGame(!bShow1P, false);
			}
		}
	}
}

struct FFantisNobeliskProjectileSpec
{
	const TCHAR* BlueprintPath;
	const TCHAR* ClassMatch;
	const TWeakObjectPtr<UStaticMesh>* OrbCache;
	FVector RelativeScale;
	FLinearColor LightColor;
};

static const FFantisNobeliskProjectileSpec kNobeliskProjectileSpecs[] = {
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/BP_NobeliskClusterProjectile.BP_NobeliskClusterProjectile_C"),
		TEXT("NobeliskClusterProjectile"),
		&GCachedOrbFireballMesh,
		FVector(0.55f),
		FLinearColor(1.0f, 0.416f, 0.102f)
	},
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/BP_NobeliskExplosive.BP_NobeliskExplosive_C"),
		TEXT("NobeliskExplosive"),
		&GCachedOrbFireballMesh,
		FVector(1.5f),
		FLinearColor(1.0f, 0.416f, 0.102f)
	},
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/BP_NobeliskGas.BP_NobeliskGas_C"),
		TEXT("NobeliskGas"),
		&GCachedOrbVenomMesh,
		FVector(1.5f),
		FLinearColor(0.157f, 0.878f, 0.333f)
	},
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/BP_NobeliskShockwave.BP_NobeliskShockwave_C"),
		TEXT("NobeliskShockwave"),
		&GCachedOrbTempestMesh,
		FVector(1.5f),
		FLinearColor(0.133f, 0.722f, 1.0f)
	},
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/BP_NobeliskCluster.BP_NobeliskCluster_C"),
		TEXT("NobeliskCluster"),
		&GCachedOrbClusterMesh,
		FVector(1.5f),
		FLinearColor(1.0f, 0.416f, 0.102f)
	},
	{
		TEXT("/Game/FactoryGame/Equipment/NobeliskDetonator/Ammo/BP_NobeliskNuke.BP_NobeliskNuke_C"),
		TEXT("NobeliskNuke"),
		&GCachedOrbNovaMesh,
		FVector(1.5f),
		FLinearColor(1.0f, 0.816f, 0.251f)
	},
};

UStaticMesh* ResolveNobeliskOrbMesh(const FString& HintName)
{
	if (HintName.Contains(TEXT("Gas"), ESearchCase::IgnoreCase))
	{
		return GCachedOrbVenomMesh.Get();
	}
	if (HintName.Contains(TEXT("Shock"), ESearchCase::IgnoreCase))
	{
		return GCachedOrbTempestMesh.Get();
	}
	if (HintName.Contains(TEXT("Cluster"), ESearchCase::IgnoreCase))
	{
		return GCachedOrbClusterMesh.Get();
	}
	if (HintName.Contains(TEXT("Nuke"), ESearchCase::IgnoreCase))
	{
		return GCachedOrbNovaMesh.Get();
	}
	return GCachedOrbFireballMesh.Get();
}

EFantisSpellElement ResolveSpellElementFromHint(const FString& HintName)
{
	if (HintName.Contains(TEXT("Gas"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Venom;
	}
	if (HintName.Contains(TEXT("Shock"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Tempest;
	}
	if (HintName.Contains(TEXT("Cluster"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Cluster;
	}
	if (HintName.Contains(TEXT("Nuke"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Nova;
	}
	return EFantisSpellElement::Fireball;
}

template <typename TAsset>
TAsset* LoadKeepSpellAsset(const TCHAR* AssetPath, TWeakObjectPtr<TAsset>& CacheSlot)
{
	if (TAsset* Cached = CacheSlot.Get(); IsValid(Cached))
	{
		return Cached;
	}
	TAsset* Loaded = LoadObject<TAsset>(nullptr, AssetPath);
	if (IsValid(Loaded))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		CacheSlot = Loaded;
	}
	return Loaded;
}

struct FFantisSpellElementStyle
{
	UMaterialInterface* PrimaryMat = nullptr;
	UMaterialInterface* SecondaryMat = nullptr;
	FLinearColor LightColor = FLinearColor(1.0f, 0.416f, 0.102f);
};

FFantisSpellElementStyle GetSpellElementStyle(const EFantisSpellElement Element)
{
	UMaterialInterface* EmberMat = LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/M_FF_EmberGlow.M_FF_EmberGlow"),
		GCachedMatEmberGlow);

	FFantisSpellElementStyle Style;
	Style.PrimaryMat = EmberMat;
	Style.SecondaryMat = EmberMat;

	switch (Element)
	{
	case EFantisSpellElement::Venom:
	{
		UMaterialInterface* Emerald = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_EmeraldRuneGlow.MI_FF_EmeraldRuneGlow"),
			GCachedMatEmeraldGlow);
		Style.PrimaryMat = IsValid(Emerald) ? Emerald : EmberMat;
		Style.SecondaryMat = Style.PrimaryMat;
		Style.LightColor = FLinearColor(0.157f, 0.878f, 0.333f);
		break;
	}
	case EFantisSpellElement::Tempest:
	{
		UMaterialInterface* Cyan = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_ArcaneCyanGlow.MI_FF_ArcaneCyanGlow"),
			GCachedMatArcaneCyanGlow);
		UMaterialInterface* Starlight = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_CelestialStarlightGlow.MI_FF_CelestialStarlightGlow"),
			GCachedMatStarlightGlow);
		Style.PrimaryMat = IsValid(Cyan) ? Cyan : EmberMat;
		Style.SecondaryMat = IsValid(Starlight) ? Starlight : Style.PrimaryMat;
		Style.LightColor = FLinearColor(0.133f, 0.722f, 1.0f);
		break;
	}
	case EFantisSpellElement::Cluster:
	{
		UMaterialInterface* Ruby = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_RubyBerryGlow.MI_FF_RubyBerryGlow"),
			GCachedMatRubyBerryGlow);
		Style.PrimaryMat = IsValid(Ruby) ? Ruby : EmberMat;
		Style.SecondaryMat = IsValid(EmberMat) ? EmberMat : Style.PrimaryMat;
		Style.LightColor = FLinearColor(1.0f, 0.416f, 0.102f);
		break;
	}
	case EFantisSpellElement::Nova:
	{
		UMaterialInterface* SunGold = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_SunGoldGlow.MI_FF_SunGoldGlow"),
			GCachedMatSunGoldGlow);
		UMaterialInterface* AstralViolet = LoadKeepSpellAsset(
			TEXT("/FantisFactory/Materials/MI_FF_AstralVioletGlow.MI_FF_AstralVioletGlow"),
			GCachedMatAstralVioletGlow);
		Style.PrimaryMat = IsValid(SunGold) ? SunGold : EmberMat;
		Style.SecondaryMat = IsValid(AstralViolet) ? AstralViolet : Style.PrimaryMat;
		Style.LightColor = FLinearColor(1.0f, 0.816f, 0.251f);
		break;
	}
	case EFantisSpellElement::Fireball:
	default:
		Style.LightColor = FLinearColor(1.0f, 0.416f, 0.102f);
		break;
	}
	return Style;
}

void DestroySpellVfxHost(UWorld* MatchWorld)
{
	const bool bShouldDestroy = (MatchWorld == nullptr)
		|| (GSpellVfxHostWorld.Get() == MatchWorld)
		|| !GSpellVfxHostWorld.IsValid();
	if (!bShouldDestroy)
	{
		return;
	}

	for (FActiveSpellMote& Mote : GActiveSpellMotes)
	{
		if (UStaticMeshComponent* Comp = Mote.Comp.Get(); IsValid(Comp))
		{
			Comp->DestroyComponent();
		}
	}
	GActiveSpellMotes.Reset();

	for (FActiveSpellBurst& Burst : GActiveSpellBursts)
	{
		if (UStaticMeshComponent* R1 = Burst.PrimaryRing.Get(); IsValid(R1))
		{
			R1->DestroyComponent();
		}
		if (UStaticMeshComponent* R2 = Burst.SecondaryRing.Get(); IsValid(R2))
		{
			R2->DestroyComponent();
		}
		if (UPointLightComponent* L = Burst.BurstLight.Get(); IsValid(L))
		{
			L->DestroyComponent();
		}
	}
	GActiveSpellBursts.Reset();

	if (AActor* Host = GSpellVfxHostActor.Get(); IsValid(Host))
	{
		Host->Destroy();
	}
	GSpellVfxHostActor.Reset();
	GSpellVfxHostWorld.Reset();
}

AActor* EnsureSpellVfxHost(UWorld* World)
{
	if (!IsValid(World) || !World->IsGameWorld() || IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return nullptr;
	}
	if (AActor* Existing = GSpellVfxHostActor.Get(); IsValid(Existing) && GSpellVfxHostWorld.Get() == World)
	{
		return Existing;
	}

	DestroySpellVfxHost(nullptr);

	FActorSpawnParameters Params;
	Params.ObjectFlags = RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* Host = World->SpawnActor<AActor>(AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, Params);
	if (!IsValid(Host))
	{
		return nullptr;
	}
	Host->SetActorEnableCollision(false);
	Host->SetActorTickEnabled(false);
	Host->SetReplicates(false);

	USceneComponent* Root = NewObject<USceneComponent>(Host, TEXT("FF_SpellVfxHostRoot"), RF_Transient);
	if (IsValid(Root))
	{
		Root->SetMobility(EComponentMobility::Movable);
		Host->SetRootComponent(Root);
		Root->RegisterComponent();
	}
	GSpellVfxHostActor = Host;
	GSpellVfxHostWorld = World;
	return Host;
}

UStaticMeshComponent* CreateSpellVfxStaticMeshComp(
	AActor* Owner,
	USceneComponent* Parent,
	const FName BaseTag,
	UStaticMesh* Mesh,
	UMaterialInterface* GlowMat)
{
	if (!IsValid(Owner) || !IsValid(Parent) || !IsValid(Mesh))
	{
		return nullptr;
	}
	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(
		Owner,
		MakeUniqueObjectName(Owner, UStaticMeshComponent::StaticClass(), BaseTag),
		RF_Transient);
	if (!IsValid(Comp))
	{
		return nullptr;
	}
	Comp->ComponentTags.AddUnique(BaseTag);
	Comp->SetMobility(EComponentMobility::Movable);
	Comp->SetStaticMesh(Mesh);
	if (IsValid(GlowMat))
	{
		Comp->SetMaterial(0, GlowMat);
	}
	Comp->SetCastShadow(false);
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCanEverAffectNavigation(false);
	Comp->SetupAttachment(Parent);
	Comp->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	Comp->SetRelativeScale3D(FVector::OneVector);
	Comp->RegisterComponent();
	return Comp;
}

UPointLightComponent* CreateSpellVfxPointLight(
	AActor* Owner,
	USceneComponent* Parent,
	const FName BaseTag,
	const FLinearColor& Color,
	const float AttenuationRadius,
	const float Intensity)
{
	if (!IsValid(Owner) || !IsValid(Parent))
	{
		return nullptr;
	}
	UPointLightComponent* Light = NewObject<UPointLightComponent>(
		Owner,
		MakeUniqueObjectName(Owner, UPointLightComponent::StaticClass(), BaseTag),
		RF_Transient);
	if (!IsValid(Light))
	{
		return nullptr;
	}
	Light->ComponentTags.AddUnique(BaseTag);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetCastShadows(false);
	Light->SetIntensityUnits(ELightUnits::Unitless);
	Light->bUseInverseSquaredFalloff = false;
	Light->SetAttenuationRadius(AttenuationRadius);
	Light->SetIntensity(Intensity);
	Light->SetLightColor(Color, true);
	Light->SetupAttachment(Parent);
	Light->SetRelativeLocation(FVector::ZeroVector);
	Light->RegisterComponent();
	return Light;
}

void SpawnSpellMote(
	UWorld* World,
	const FVector& Location,
	const FVector& Velocity,
	UMaterialInterface* GlowMat,
	const float StartScale,
	const float LifetimeSec)
{
	AActor* Host = EnsureSpellVfxHost(World);
	UStaticMesh* MoteMesh = LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_SparkMote.SM_FF_Spell_SparkMote"),
		GCachedSpellSparkMoteMesh);
	if (!IsValid(Host) || !IsValid(Host->GetRootComponent()) || !IsValid(MoteMesh))
	{
		return;
	}
	if (GActiveSpellMotes.Num() >= kMaxActiveSpellMotes)
	{
		if (UStaticMeshComponent* Old = GActiveSpellMotes[0].Comp.Get(); IsValid(Old))
		{
			Old->DestroyComponent();
		}
		GActiveSpellMotes.RemoveAtSwap(0);
	}

	UStaticMeshComponent* Comp = CreateSpellVfxStaticMeshComp(
		Host,
		Host->GetRootComponent(),
		TEXT("FF_SpellMote"),
		MoteMesh,
		GlowMat);
	if (!IsValid(Comp))
	{
		return;
	}

	const FRotator RandRot(
		FMath::FRandRange(-180.0f, 180.0f),
		FMath::FRandRange(-180.0f, 180.0f),
		FMath::FRandRange(-180.0f, 180.0f));
	Comp->SetWorldLocationAndRotation(Location, RandRot);
	Comp->SetWorldScale3D(FVector(StartScale));

	FActiveSpellMote Entry;
	Entry.Comp = Comp;
	Entry.Location = Location;
	Entry.Velocity = Velocity;
	Entry.AgeSec = 0.0f;
	Entry.LifetimeSec = FMath::Max(LifetimeSec, 0.05f);
	Entry.StartScale = StartScale;
	Entry.SpinRate = FRotator(
		FMath::FRandRange(-280.0f, 280.0f),
		FMath::FRandRange(-360.0f, 360.0f),
		FMath::FRandRange(-280.0f, 280.0f));
	GActiveSpellMotes.Add(MoveTemp(Entry));
}

void SpawnSpellBurst(
	UWorld* World,
	const FVector& Location,
	const EFantisSpellElement Element,
	const bool bIsClusterSub)
{
	AActor* Host = EnsureSpellVfxHost(World);
	UStaticMesh* HaloMesh = LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_RuneHalo.SM_FF_Spell_RuneHalo"),
		GCachedSpellRuneHaloMesh);
	if (!IsValid(Host) || !IsValid(Host->GetRootComponent()) || !IsValid(HaloMesh))
	{
		return;
	}

	if (GActiveSpellBursts.Num() >= kMaxActiveSpellBursts)
	{
		if (UStaticMeshComponent* Old1 = GActiveSpellBursts[0].PrimaryRing.Get(); IsValid(Old1))
		{
			Old1->DestroyComponent();
		}
		if (UStaticMeshComponent* Old2 = GActiveSpellBursts[0].SecondaryRing.Get(); IsValid(Old2))
		{
			Old2->DestroyComponent();
		}
		if (UPointLightComponent* OldL = GActiveSpellBursts[0].BurstLight.Get(); IsValid(OldL))
		{
			OldL->DestroyComponent();
		}
		GActiveSpellBursts.RemoveAtSwap(0);
	}

	const FFantisSpellElementStyle Style = GetSpellElementStyle(Element);
	float DurationSec = 0.52f;
	float StartScale = 0.70f;
	float EndScale = 6.8f;
	float LightIntensity = 22.0f;
	float LightRadius = 560.0f;
	int32 SparkCount = 10;
	float SparkSpeedMin = 240.0f;
	float SparkSpeedMax = 520.0f;
	float SparkScaleMin = 0.75f;
	float SparkScaleMax = 1.35f;

	if (Element == EFantisSpellElement::Nova)
	{
		DurationSec = 0.85f;
		StartScale = 1.15f;
		EndScale = 16.0f;
		LightIntensity = 36.0f;
		LightRadius = 1100.0f;
		SparkCount = 16;
		SparkSpeedMin = 360.0f;
		SparkSpeedMax = 760.0f;
		SparkScaleMin = 1.05f;
		SparkScaleMax = 1.85f;
	}
	else if (bIsClusterSub)
	{
		DurationSec = 0.36f;
		StartScale = 0.45f;
		EndScale = 3.2f;
		LightIntensity = 12.0f;
		LightRadius = 380.0f;
		SparkCount = 5;
		SparkSpeedMin = 170.0f;
		SparkSpeedMax = 360.0f;
		SparkScaleMin = 0.55f;
		SparkScaleMax = 0.95f;
	}

	const float InitYaw = FMath::FRandRange(0.0f, 360.0f);
	UStaticMeshComponent* Ring1 = CreateSpellVfxStaticMeshComp(
		Host,
		Host->GetRootComponent(),
		TEXT("FF_SpellBurstRing1"),
		HaloMesh,
		Style.PrimaryMat);
	if (IsValid(Ring1))
	{
		Ring1->SetWorldLocationAndRotation(Location + FVector(0.0f, 0.0f, 8.0f), FRotator(0.0f, InitYaw, 0.0f));
		Ring1->SetWorldScale3D(FVector(StartScale));
	}

	UStaticMeshComponent* Ring2 = CreateSpellVfxStaticMeshComp(
		Host,
		Host->GetRootComponent(),
		TEXT("FF_SpellBurstRing2"),
		HaloMesh,
		Style.SecondaryMat);
	if (IsValid(Ring2))
	{
		Ring2->SetWorldLocationAndRotation(
			Location + FVector(0.0f, 0.0f, 10.0f),
			FRotator(62.0f, InitYaw + 30.0f, 18.0f));
		Ring2->SetWorldScale3D(FVector(StartScale * 0.82f));
	}

	UPointLightComponent* BurstLight = CreateSpellVfxPointLight(
		Host,
		Host->GetRootComponent(),
		TEXT("FF_SpellBurstLight"),
		Style.LightColor,
		LightRadius,
		LightIntensity);
	if (IsValid(BurstLight))
	{
		BurstLight->SetWorldLocation(Location + FVector(0.0f, 0.0f, 24.0f));
	}

	FActiveSpellBurst Burst;
	Burst.PrimaryRing = Ring1;
	Burst.SecondaryRing = Ring2;
	Burst.BurstLight = BurstLight;
	Burst.AgeSec = 0.0f;
	Burst.DurationSec = DurationSec;
	Burst.StartScale = StartScale;
	Burst.EndScale = EndScale;
	Burst.StartLightIntensity = LightIntensity;
	GActiveSpellBursts.Add(MoveTemp(Burst));

	for (int32 i = 0; i < SparkCount; ++i)
	{
		FVector Dir = FMath::VRand();
		Dir.Z = FMath::Abs(Dir.Z) * 0.85f + 0.20f;
		Dir = Dir.GetSafeNormal();
		const float Speed = FMath::FRandRange(SparkSpeedMin, SparkSpeedMax);
		const float Scale = FMath::FRandRange(SparkScaleMin, SparkScaleMax);
		const float Life = FMath::FRandRange(0.35f, Element == EFantisSpellElement::Nova ? 0.85f : 0.58f);
		UMaterialInterface* SparkMat = (Element == EFantisSpellElement::Nova && (i % 2 == 1))
			? Style.SecondaryMat
			: Style.PrimaryMat;
		SpawnSpellMote(Host->GetWorld(), Location + Dir * 14.0f, Dir * Speed, SparkMat, Scale, Life);
	}
}

void TickSpellVfx(const float Dt)
{
	// 1. Tracked Spell Orb Projectiles (flight trails + landing stick + explosion fallback)
	for (int32 i = GTrackedSpellProjectiles.Num() - 1; i >= 0; --i)
	{
		FTrackedSpellProjectile& Entry = GTrackedSpellProjectiles[i];
		AFGProjectile* Proj = Entry.Projectile.Get();
		if (!IsValid(Proj) || !IsValid(Proj->GetWorld()) || Proj->IsActorBeingDestroyed())
		{
			GTrackedSpellProjectiles.RemoveAtSwap(i);
			continue;
		}
		static const FBoolProperty* HasExplodedProp = FindFProperty<FBoolProperty>(
			AFGProjectile::StaticClass(),
			TEXT("mHasExploded"));
		const bool bHasExploded = HasExplodedProp ? HasExplodedProp->GetPropertyValue_InContainer(Proj) : false;
		if (bHasExploded && !Entry.bExplodedHandled)
		{
			FFantisVisualPatcher::OnNobeliskProjectileExploded(Proj);
		}
		if (Entry.bExplodedHandled)
		{
			GTrackedSpellProjectiles.RemoveAtSwap(i);
			continue;
		}

		UWorld* World = Proj->GetWorld();
		const FVector CurrLoc = Proj->GetActorLocation();
		const FVector ActorVel = Proj->GetVelocity();
		const FVector DeltaVel = (Entry.AgeSec > KINDA_SMALL_NUMBER && Dt > KINDA_SMALL_NUMBER)
			? (CurrLoc - Entry.PrevLocation) / Dt
			: ActorVel;
		const FVector Vel = (Entry.AgeSec > 0.04f && !DeltaVel.IsNearlyZero(1.0f)) ? DeltaVel : ActorVel;
		const float MoveSpeed = Vel.Size();
		const float ActorSpeed = ActorVel.Size();
		Entry.AgeSec += Dt;
		Entry.PrevLocation = CurrLoc;

		const bool bJustStuckNow = !Entry.bIsStuck
			&& (Proj->GetAttachParentActor() != nullptr
				|| (Entry.AgeSec > 0.14f && MoveSpeed <= 25.0f && ActorSpeed <= 25.0f));
		if (bJustStuckNow)
		{
			Entry.bIsStuck = true;
			Entry.MoteAccumSec = 0.0f;
			if (UStaticMeshComponent* Comet = Entry.CometTrailSMC.Get(); IsValid(Comet))
			{
				Comet->SetVisibility(false, false);
				Comet->SetHiddenInGame(true, false);
			}
			if (UStaticMeshComponent* Halo = Entry.StuckHaloSMC.Get(); IsValid(Halo))
			{
				Halo->SetVisibility(true, false);
				Halo->SetHiddenInGame(false, false);
			}
			// Keep vanilla physical StickBump thud on landing rather than ringing a bell cue on throw/stick.

			const FFantisSpellElementStyle Style = GetSpellElementStyle(Entry.Element);
			const int32 StickSparks = Entry.bIsClusterSub ? 2 : 4;
			for (int32 s = 0; s < StickSparks; ++s)
			{
				FVector Scatter = FMath::VRand();
				Scatter.Z = FMath::Abs(Scatter.Z) + 0.25f;
				Scatter = Scatter.GetSafeNormal();
				SpawnSpellMote(
					World,
					CurrLoc,
					Scatter * FMath::FRandRange(110.0f, 220.0f),
					Style.PrimaryMat,
					Entry.bIsClusterSub ? 0.45f : 0.65f,
					0.32f);
			}
		}

		const FFantisSpellElementStyle Style = GetSpellElementStyle(Entry.Element);
		if (!Entry.bIsStuck)
		{
			if (UStaticMeshComponent* Comet = Entry.CometTrailSMC.Get(); IsValid(Comet))
			{
				const FVector FlightDir = !Vel.IsNearlyZero(5.0f) ? Vel.GetSafeNormal() : Proj->GetActorForwardVector();
				FRotator TrailRot = FlightDir.Rotation();
				TrailRot.Roll = FMath::Fmod(Entry.AgeSec * 540.0f, 360.0f);
				Comet->SetWorldRotation(TrailRot);
				const float SubMult = Entry.bIsClusterSub ? 0.58f : 1.0f;
				const float StretchX = FMath::Clamp(MoveSpeed / 950.0f, 0.55f, 1.85f) * SubMult;
				const float RadYZ = 0.92f * SubMult;
				Comet->SetWorldScale3D(FVector(StretchX, RadYZ, RadYZ));
			}

			Entry.MoteAccumSec += Dt;
			const float EmitInterval = Entry.bIsClusterSub ? 0.085f : 0.042f;
			if (Entry.MoteAccumSec >= EmitInterval)
			{
				Entry.MoteAccumSec = 0.0f;
				const FVector FlightDir = !Vel.IsNearlyZero(5.0f) ? Vel.GetSafeNormal() : Proj->GetActorForwardVector();
				const FVector Jitter = FVector(
					FMath::FRandRange(-45.0f, 45.0f),
					FMath::FRandRange(-45.0f, 45.0f),
					FMath::FRandRange(-45.0f, 45.0f));
				SpawnSpellMote(
					World,
					CurrLoc - FlightDir * 14.0f,
					-FlightDir * 95.0f + Jitter,
					Style.PrimaryMat,
					Entry.bIsClusterSub ? 0.45f : 0.72f,
					0.36f);
			}
		}
		else
		{
			const float Pulse = 0.86f + 0.18f * FMath::Sin(Entry.AgeSec * 5.2f);
			if (UStaticMeshComponent* Halo = Entry.StuckHaloSMC.Get(); IsValid(Halo))
			{
				const float BaseScale = (Entry.Element == EFantisSpellElement::Nova ? 1.25f : 0.90f)
					* (Entry.bIsClusterSub ? 0.55f : 1.0f);
				Halo->SetWorldScale3D(FVector(BaseScale * Pulse));
				Halo->SetWorldRotation(FRotator(0.0f, FMath::Fmod(Entry.AgeSec * 115.0f, 360.0f), 0.0f));
			}
			if (UPointLightComponent* Light = Entry.GlowLight.Get(); IsValid(Light))
			{
				Light->SetIntensity((Entry.bIsClusterSub ? 3.2f : 5.5f) + 2.4f * FMath::Sin(Entry.AgeSec * 5.2f));
			}
			Entry.MoteAccumSec += Dt;
			if (Entry.MoteAccumSec >= (Entry.bIsClusterSub ? 0.35f : 0.22f))
			{
				Entry.MoteAccumSec = 0.0f;
				const FVector Drift(
					FMath::FRandRange(-28.0f, 28.0f),
					FMath::FRandRange(-28.0f, 28.0f),
					FMath::FRandRange(85.0f, 145.0f));
				SpawnSpellMote(
					World,
					CurrLoc + FVector(FMath::FRandRange(-8.0f, 8.0f), FMath::FRandRange(-8.0f, 8.0f), 6.0f),
					Drift,
					(Entry.Element == EFantisSpellElement::Nova) ? Style.SecondaryMat : Style.PrimaryMat,
					Entry.bIsClusterSub ? 0.35f : 0.52f,
					0.45f);
			}
		}
	}

	// 2. Pooled flying spark motes
	for (int32 i = GActiveSpellMotes.Num() - 1; i >= 0; --i)
	{
		FActiveSpellMote& Mote = GActiveSpellMotes[i];
		UStaticMeshComponent* Comp = Mote.Comp.Get();
		Mote.AgeSec += Dt;
		if (!IsValid(Comp) || Mote.AgeSec >= Mote.LifetimeSec)
		{
			if (IsValid(Comp))
			{
				Comp->DestroyComponent();
			}
			GActiveSpellMotes.RemoveAtSwap(i);
			continue;
		}
		Mote.Location += Mote.Velocity * Dt;
		Mote.Velocity.Z -= 240.0f * Dt;
		const float Alpha = 1.0f - (Mote.AgeSec / Mote.LifetimeSec);
		const float Scale = FMath::Max(Mote.StartScale * Alpha, 0.01f);
		Comp->SetWorldLocationAndRotation(
			Mote.Location,
			Comp->GetComponentRotation() + Mote.SpinRate * Dt);
		Comp->SetWorldScale3D(FVector(Scale));
	}

	// 3. Expanding elemental detonation rune rings + light burst
	for (int32 i = GActiveSpellBursts.Num() - 1; i >= 0; --i)
	{
		FActiveSpellBurst& Burst = GActiveSpellBursts[i];
		Burst.AgeSec += Dt;
		if (Burst.AgeSec >= Burst.DurationSec)
		{
			if (UStaticMeshComponent* R1 = Burst.PrimaryRing.Get(); IsValid(R1))
			{
				R1->DestroyComponent();
			}
			if (UStaticMeshComponent* R2 = Burst.SecondaryRing.Get(); IsValid(R2))
			{
				R2->DestroyComponent();
			}
			if (UPointLightComponent* L = Burst.BurstLight.Get(); IsValid(L))
			{
				L->DestroyComponent();
			}
			GActiveSpellBursts.RemoveAtSwap(i);
			continue;
		}
		const float U = FMath::Clamp(Burst.AgeSec / Burst.DurationSec, 0.0f, 1.0f);
		const float Ease = 1.0f - FMath::Pow(1.0f - U, 2.5f);
		const float RingScaleXY = FMath::Lerp(Burst.StartScale, Burst.EndScale, Ease);
		const float RingScaleZ = FMath::Lerp(1.25f, 0.25f, U);
		if (UStaticMeshComponent* R1 = Burst.PrimaryRing.Get(); IsValid(R1))
		{
			R1->SetWorldScale3D(FVector(RingScaleXY, RingScaleXY, RingScaleZ));
			R1->AddWorldRotation(FRotator(0.0f, 180.0f * Dt, 0.0f));
		}
		if (UStaticMeshComponent* R2 = Burst.SecondaryRing.Get(); IsValid(R2))
		{
			const float R2XY = RingScaleXY * 0.85f;
			R2->SetWorldScale3D(FVector(R2XY, R2XY, RingScaleZ));
			R2->AddWorldRotation(FRotator(0.0f, -240.0f * Dt, 90.0f * Dt));
		}
		if (UPointLightComponent* L = Burst.BurstLight.Get(); IsValid(L))
		{
			L->SetIntensity(Burst.StartLightIntensity * FMath::Pow(1.0f - U, 1.8f));
		}
	}
}

namespace
{
	// Exact 8 gilded induction yoke centers converted from Blender (bx, by, bz)
	// into Build_HadronCollider_C Actor space: ax = 1000 - 100*bx, ay = -200 + 100*by, az = 100*bz + 132
	// (+132 cm sits right above the glowing cyan RRM_AcceleratorCore channel at +124 cm).
	static const FVector kMonolithLoopCtrlPts[8] = {
		FVector(  680.0,  680.0,  652.0), // Yoke 0 (north entry)
		FVector(  -50.0,  830.0,  777.0), // Yoke 1 (north-east curve)
		FVector( -860.0,  770.0,  957.0), // Yoke 2 (far north-east climb)
		FVector(-1430.0,  420.0, 1077.0), // Yoke 3 (eastern apex)
		FVector(-1380.0, -190.0, 1012.0), // Yoke 4 (far south-east apex)
		FVector( -800.0, -560.0,  852.0), // Yoke 5 (south-east return)
		FVector(  -60.0, -360.0,  732.0), // Yoke 6 (south bend)
		FVector(  680.0, -320.0,  652.0), // Yoke 7 (south exit)
	};

	static const FVector kMonolithLanternLoc(1130.0, 0.0, 2010.0);
	static const FVector kMonolithHaloLoc(1130.0, 0.0, 2450.0);
	static const FVector kMonolithApexCrystalLoc(1130.0, 0.0, 3115.0);

	inline uint32 MonolithNextRng(uint32& State)
	{
		uint32 X = State ? State : 0x9E3779B9u;
		X ^= X << 13;
		X ^= X >> 17;
		X ^= X << 5;
		State = X;
		return X;
	}

	inline float MonolithRng01(uint32& State)
	{
		return static_cast<float>(MonolithNextRng(State) & 0x00FFFFFFu) / 16777216.0f;
	}

	void SampleMonolithAcceleratorLoop(const float LoopPhase01, FVector& OutPos, FVector& OutTangent)
	{
		const float Wrapped = FMath::Fmod(FMath::Fmod(LoopPhase01, 1.0f) + 1.0f, 1.0f);
		const float Scaled = Wrapped * 8.0f;
		const int32 Seg = FMath::Clamp(FMath::FloorToInt(Scaled), 0, 7);
		const float T = Scaled - static_cast<float>(Seg);
		const float T2 = T * T;
		const float T3 = T2 * T;

		const FVector& P0 = kMonolithLoopCtrlPts[(Seg + 7) & 7];
		const FVector& P1 = kMonolithLoopCtrlPts[Seg];
		const FVector& P2 = kMonolithLoopCtrlPts[(Seg + 1) & 7];
		const FVector& P3 = kMonolithLoopCtrlPts[(Seg + 2) & 7];

		OutPos = 0.5 * (
			(2.0 * P1)
			+ (-P0 + P2) * T
			+ (2.0 * P0 - 5.0 * P1 + 4.0 * P2 - P3) * T2
			+ (-P0 + 3.0 * P1 - 3.0 * P2 + P3) * T3);

		const FVector Deriv = 0.5 * (
			(-P0 + P2)
			+ 2.0 * (2.0 * P0 - 5.0 * P1 + 4.0 * P2 - P3) * T
			+ 3.0 * (-P0 + 3.0 * P1 - 3.0 * P2 + P3) * T2);
		OutTangent = Deriv.GetSafeNormal(1e-4, FVector::ForwardVector);
	}

	void SetMonolithVfxVisibility(FFantisMonolithElectricState& State, const bool bVisible)
	{
		auto ApplyVis = [bVisible](UStaticMeshComponent* Comp)
		{
			if (IsValid(Comp))
			{
				Comp->SetVisibility(bVisible, false);
			}
		};
		ApplyVis(State.CometA.Get());
		ApplyVis(State.CometB.Get());
		ApplyVis(State.CoilRingA.Get());
		ApplyVis(State.CoilRingB.Get());
		ApplyVis(State.ShockwaveComp.Get());
		for (int32 k = 0; k < 5; ++k)
		{
			ApplyVis(State.LightningArcs[k].Get());
		}
		if (UPointLightComponent* L = State.CometLight.Get(); IsValid(L))
		{
			L->SetVisibility(bVisible, false);
			if (!bVisible)
			{
				L->SetIntensity(0.0f);
			}
		}
		if (UPointLightComponent* L = State.LanternLight.Get(); IsValid(L))
		{
			L->SetVisibility(bVisible, false);
			if (!bVisible)
			{
				L->SetIntensity(0.0f);
			}
		}
	}

	void PlaceMonolithLightningBolt(
		UStaticMeshComponent* ArcComp,
		const FVector& StartLoc,
		const FVector& EndLoc,
		const float ThicknessMult,
		const float RollDeg,
		const bool bFlipY,
		const bool bFlipZ,
		UMaterialInterface* BoltMat)
	{
		if (!IsValid(ArcComp))
		{
			return;
		}
		const FVector Delta = EndLoc - StartLoc;
		const double DistCm = Delta.Size();
		if (DistCm < 50.0)
		{
			ArcComp->SetVisibility(false, false);
			return;
		}
		const FVector Dir = Delta / DistCm;
		FRotator BoltRot = FRotationMatrix::MakeFromX(Dir).Rotator();
		BoltRot.Roll = RollDeg;
		// Mesh spans X=0..1m (100 cm), so Scale.X = DistCm / 100.0 hits EndLoc accurately.
		const float ScaleX = static_cast<float>(DistCm / 100.0);
		const float BaseThick = FMath::Clamp(static_cast<float>(DistCm / 520.0), 0.70f, 2.85f) * ThicknessMult;
		const float ScaleY = bFlipY ? -BaseThick : BaseThick;
		const float ScaleZ = bFlipZ ? -BaseThick : BaseThick;

		if (IsValid(BoltMat) && ArcComp->GetMaterial(0) != BoltMat)
		{
			ArcComp->SetMaterial(0, BoltMat);
		}
		ArcComp->SetRelativeLocationAndRotation(StartLoc, BoltRot, false, nullptr, ETeleportType::None);
		ArcComp->SetRelativeScale3D(FVector(ScaleX, ScaleY, ScaleZ));
		ArcComp->SetVisibility(true, false);
	}
}

void AttachOrSyncMonolithElectricShow(AActor* Owner)
{
	if (!IsValid(Owner) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}
	USceneComponent* RootComp = Owner->GetRootComponent();
	UWorld* World = Owner->GetWorld();
	if (!IsValid(RootComp) || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	for (const FFantisMonolithElectricState& Existing : GTrackedMonolithElectricShows)
	{
		if (Existing.Owner.Get() == Owner && Existing.CometA.IsValid())
		{
			return;
		}
	}

	UStaticMesh* CometMesh = GCachedSpellCometTrailMesh.Get();
	UStaticMesh* HaloMesh = GCachedSpellRuneHaloMesh.Get();
	UStaticMesh* ArcMesh = GCachedMonolithLightningArcMesh.Get();
	UStaticMesh* ShockwaveMesh = GCachedBifrostShockwaveMesh.Get();
	UMaterialInterface* CyanMat = GCachedArcaneCyanGlowMat.IsValid() ? GCachedArcaneCyanGlowMat.Get() : GCachedMatArcaneCyanGlow.Get();
	UMaterialInterface* VioletMat = GCachedAstralVioletGlowMat.IsValid() ? GCachedAstralVioletGlowMat.Get() : GCachedMatAstralVioletGlow.Get();

	if (!IsValid(CometMesh) && !IsValid(ArcMesh))
	{
		return;
	}

	auto FindOrCreateVfxMesh = [Owner, RootComp](const FName CompName, UStaticMesh* Mesh, UMaterialInterface* Mat) -> UStaticMeshComponent*
	{
		if (!IsValid(Mesh))
		{
			return nullptr;
		}
		TArray<UStaticMeshComponent*> ExistingComps;
		Owner->GetComponents<UStaticMeshComponent>(ExistingComps);
		for (UStaticMeshComponent* Existing : ExistingComps)
		{
			if (IsValid(Existing) && Existing->GetFName() == CompName)
			{
				Existing->SetStaticMesh(Mesh);
				if (IsValid(Mat))
				{
					Existing->SetMaterial(0, Mat);
				}
				return Existing;
			}
		}
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(Comp))
		{
			return nullptr;
		}
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetStaticMesh(Mesh);
		if (IsValid(Mat))
		{
			Comp->SetMaterial(0, Mat);
		}
		Comp->SetCastShadow(false);
		Comp->bCastStaticShadow = false;
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCanEverAffectNavigation(false);
		Comp->SetComponentTickEnabled(false);
		Comp->SetupAttachment(RootComp);
		Comp->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		Comp->SetRelativeScale3D(FVector::OneVector);
		Comp->SetVisibility(false, false);
		Comp->RegisterComponent();
		return Comp;
	};

	auto FindOrCreateVfxLight = [Owner, RootComp](const FName CompName, const FLinearColor& Color, const float Radius) -> UPointLightComponent*
	{
		TArray<UPointLightComponent*> ExistingLights;
		Owner->GetComponents<UPointLightComponent>(ExistingLights);
		for (UPointLightComponent* Existing : ExistingLights)
		{
			if (IsValid(Existing) && Existing->GetFName() == CompName)
			{
				return Existing;
			}
		}
		UPointLightComponent* Light = NewObject<UPointLightComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(Light))
		{
			return nullptr;
		}
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetCastShadows(false);
		Light->SetIntensityUnits(ELightUnits::Unitless);
		Light->bUseInverseSquaredFalloff = false;
		Light->SetAttenuationRadius(Radius);
		Light->SetIntensity(0.0f);
		Light->SetLightColor(Color, true);
		Light->SetComponentTickEnabled(false);
		Light->SetupAttachment(RootComp);
		Light->SetRelativeLocation(kMonolithLanternLoc);
		Light->SetVisibility(false, false);
		Light->RegisterComponent();
		return Light;
	};

	FFantisMonolithElectricState State;
	State.Owner = Owner;
	State.RngState = GetTypeHash(Owner) ^ 0xA511E9B3u;
	if (State.RngState == 0u)
	{
		State.RngState = 0x9E3779B9u;
	}
	State.PhaseA = MonolithRng01(State.RngState);
	State.PhaseB = FMath::Fmod(State.PhaseA + 0.5f, 1.0f);

	State.CometA = FindOrCreateVfxMesh(FName(TEXT("FF_Monolith_CometA")), CometMesh, CyanMat);
	State.CometB = FindOrCreateVfxMesh(FName(TEXT("FF_Monolith_CometB")), CometMesh, VioletMat);
	State.CoilRingA = FindOrCreateVfxMesh(FName(TEXT("FF_Monolith_CoilRingA")), HaloMesh, CyanMat);
	State.CoilRingB = FindOrCreateVfxMesh(FName(TEXT("FF_Monolith_CoilRingB")), HaloMesh, VioletMat);
	State.ShockwaveComp = FindOrCreateVfxMesh(FName(TEXT("FF_Monolith_ClimaxShockwave")), ShockwaveMesh, nullptr);

	static const FName kArcNames[5] = {
		FName(TEXT("FF_Monolith_Arc0")),
		FName(TEXT("FF_Monolith_Arc1")),
		FName(TEXT("FF_Monolith_Arc2")),
		FName(TEXT("FF_Monolith_Arc3")),
		FName(TEXT("FF_Monolith_Arc4")),
	};
	for (int32 k = 0; k < 5; ++k)
	{
		State.LightningArcs[k] = FindOrCreateVfxMesh(kArcNames[k], ArcMesh, (k % 2 == 0) ? CyanMat : VioletMat);
		State.ArcCooldown[k] = 0.02f * static_cast<float>(k);
	}

	State.CometLight = FindOrCreateVfxLight(FName(TEXT("FF_Monolith_CometLight")), FLinearColor(0.20f, 0.88f, 1.0f), 2200.0f);
	State.LanternLight = FindOrCreateVfxLight(FName(TEXT("FF_Monolith_LanternLight")), FLinearColor(0.28f, 0.86f, 1.0f), 2800.0f);

	GTrackedMonolithElectricShows.Add(State);
}

void TickMonolithElectricShows(const float Dt)
{
	if (GTrackedMonolithElectricShows.Num() == 0)
	{
		return;
	}

	UMaterialInterface* CyanMat = GCachedArcaneCyanGlowMat.IsValid() ? GCachedArcaneCyanGlowMat.Get() : GCachedMatArcaneCyanGlow.Get();
	UMaterialInterface* VioletMat = GCachedAstralVioletGlowMat.IsValid() ? GCachedAstralVioletGlowMat.Get() : GCachedMatAstralVioletGlow.Get();
	UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : GCachedMatStarlightGlow.Get();

	constexpr double kMaxViewDistSq = 28000.0 * 28000.0; // 280 m culling radius

	for (int32 i = GTrackedMonolithElectricShows.Num() - 1; i >= 0; --i)
	{
		FFantisMonolithElectricState& State = GTrackedMonolithElectricShows[i];
		AActor* Owner = State.Owner.Get();
		if (!IsValid(Owner) || Owner->IsActorBeingDestroyed() || !IsValid(Owner->GetWorld()))
		{
			GTrackedMonolithElectricShows.RemoveAtSwap(i);
			continue;
		}

		// Distance culling against local camera
		bool bTooFar = false;
		if (UWorld* World = Owner->GetWorld())
		{
			if (APlayerController* PC = World->GetFirstPlayerController())
			{
				if (PC->PlayerCameraManager)
				{
					const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
					bTooFar = FVector::DistSquared(CamLoc, Owner->GetActorLocation()) > kMaxViewDistSq;
				}
			}
		}
		if (bTooFar)
		{
			if (!State.bHiddenForDistance)
			{
				SetMonolithVfxVisibility(State, false);
				State.bHiddenForDistance = true;
			}
			continue;
		}
		State.bHiddenForDistance = false;

		State.TimeSec += Dt;
		const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
		const bool bHasPower = Factory && Factory->HasPower();
		const bool bProducing = Factory && Factory->IsProducing();
		const float RawProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;

		// Detect production cycle wrap (peak -> reset) to fire climax discharge shockwave
		if (bProducing && State.PrevProgress > 0.78f && RawProgress < 0.30f)
		{
			State.ClimaxTimer = 1.20f;
		}
		State.PrevProgress = RawProgress;
		if (State.ClimaxTimer > 0.0f)
		{
			State.ClimaxTimer = FMath::Max(0.0f, State.ClimaxTimer - Dt);
		}
		const float ClimaxFrac = State.ClimaxTimer / 1.20f;

		const float TargetCharge = bProducing
			? FMath::Lerp(0.32f, 1.0f, FMath::Pow(RawProgress, 0.85f))
			: (bHasPower ? 0.14f : 0.0f);
		State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, FMath::Max(TargetCharge, ClimaxFrac), Dt, 4.5f);
		const float Charge = State.SmoothedCharge;

		// Dormant / unpowered: keep everything cleanly hidden
		if (!bHasPower && !bProducing && Charge < 0.02f && ClimaxFrac <= 0.0f)
		{
			SetMonolithVfxVisibility(State, false);
			continue;
		}

		// --- Layer 1: Counter-racing plasma comets along the 8-yoke Catmull-Rom torus loop ---
		const float RevSpeedA = bProducing
			? FMath::Lerp(0.45f, 4.20f, FMath::Pow(Charge, 1.35f)) + 1.80f * ClimaxFrac
			: 0.16f;
		const float RevSpeedB = bProducing
			? FMath::Lerp(0.38f, 3.60f, FMath::Pow(Charge, 1.35f)) + 1.50f * ClimaxFrac
			: 0.12f;

		State.PhaseA = FMath::Fmod(State.PhaseA + RevSpeedA * Dt, 1.0f);
		State.PhaseB = FMath::Fmod(State.PhaseB - RevSpeedB * Dt + 1.0f, 1.0f);

		FVector PosA, TanA;
		SampleMonolithAcceleratorLoop(State.PhaseA, PosA, TanA);
		FVector PosB, TanB;
		SampleMonolithAcceleratorLoop(State.PhaseB, PosB, TanB);

		if (UStaticMeshComponent* CometA = State.CometA.Get(); IsValid(CometA))
		{
			UMaterialInterface* DesiredMat = (ClimaxFrac > 0.25f || Charge > 0.84f) ? StarMat : CyanMat;
			if (IsValid(DesiredMat) && CometA->GetMaterial(0) != DesiredMat)
			{
				CometA->SetMaterial(0, DesiredMat);
			}
			FRotator RotA = TanA.Rotation();
			RotA.Roll = FMath::Fmod(State.TimeSec * (240.0f + 540.0f * Charge), 360.0f);
			const float LenA = FMath::Lerp(1.8f, 6.2f, Charge) + 2.2f * ClimaxFrac;
			const float RadA = FMath::Lerp(1.5f, 3.4f, Charge) + 1.1f * ClimaxFrac;
			CometA->SetRelativeLocationAndRotation(PosA, RotA, false, nullptr, ETeleportType::None);
			CometA->SetRelativeScale3D(FVector(LenA, RadA, RadA));
			CometA->SetVisibility(true, false);
		}

		if (UStaticMeshComponent* CometB = State.CometB.Get(); IsValid(CometB))
		{
			if (bProducing || ClimaxFrac > 0.05f)
			{
				UMaterialInterface* DesiredMat = (ClimaxFrac > 0.35f || Charge > 0.90f) ? StarMat : VioletMat;
				if (IsValid(DesiredMat) && CometB->GetMaterial(0) != DesiredMat)
				{
					CometB->SetMaterial(0, DesiredMat);
				}
				// Counter-clockwise heading: negate tangent so -X comet tail streams behind motion
				FRotator RotB = (-TanB).Rotation();
				RotB.Roll = FMath::Fmod(-State.TimeSec * (210.0f + 480.0f * Charge) + 360.0f, 360.0f);
				const float LenB = FMath::Lerp(2.0f, 5.6f, Charge) + 2.0f * ClimaxFrac;
				const float RadB = FMath::Lerp(1.4f, 3.1f, Charge) + 1.0f * ClimaxFrac;
				CometB->SetRelativeLocationAndRotation(PosB, RotB, false, nullptr, ETeleportType::None);
				CometB->SetRelativeScale3D(FVector(LenB, RadB, RadB));
				CometB->SetVisibility(true, false);
			}
			else
			{
				CometB->SetVisibility(false, false);
			}
		}

		if (UPointLightComponent* CometLight = State.CometLight.Get(); IsValid(CometLight))
		{
			CometLight->SetRelativeLocation(PosA + FVector(0.0, 0.0, 80.0));
			const FLinearColor CColor = FMath::Lerp(
				FLinearColor(0.18f, 0.85f, 1.0f),
				FLinearColor(0.82f, 0.95f, 1.0f),
				FMath::Clamp(Charge * 0.65f + ClimaxFrac * 0.6f, 0.0f, 1.0f));
			CometLight->SetLightColor(CColor, true);
			CometLight->SetIntensity(FMath::Lerp(6.0f, 36.0f, Charge) + 32.0f * ClimaxFrac);
			CometLight->SetVisibility(true, false);
		}

		// --- Layer 2: Sequential pulsing induction coil rune halos around the 8 gilded yokes ---
		auto UpdateCoilRing = [&](UStaticMeshComponent* RingComp, const float CometPhase, const bool bActive, const bool bAltColor)
		{
			if (!IsValid(RingComp))
			{
				return;
			}
			if (!bActive)
			{
				RingComp->SetVisibility(false, false);
				return;
			}
			const float YokeFloat = CometPhase * 8.0f;
			const int32 NearestYoke = FMath::RoundToInt(YokeFloat) & 7;
			const float DistToYoke = FMath::Abs(YokeFloat - FMath::RoundToFloat(YokeFloat)); // 0..0.5
			const float Pulse = FMath::Clamp(1.0f - DistToYoke / 0.34f, 0.0f, 1.0f);
			if (Pulse <= 0.02f && ClimaxFrac <= 0.05f)
			{
				RingComp->SetVisibility(false, false);
				return;
			}
			FVector YokePos, YokeTan;
			SampleMonolithAcceleratorLoop(static_cast<float>(NearestYoke) / 8.0f, YokePos, YokeTan);
			// Center ring around tube axis (132 cm below top energy strip)
			const FVector TubeCenter = YokePos - FVector(0.0, 0.0, 132.0);
			FRotator RingRot = FRotationMatrix::MakeFromZ(YokeTan).Rotator();
			const float SpinZ = FMath::Fmod(State.TimeSec * (bAltColor ? -280.0f : 320.0f), 360.0f);
			RingRot = (FQuat(RingRot) * FQuat(FVector::UpVector, FMath::DegreesToRadians(SpinZ))).Rotator();
			const float EffPulse = FMath::Max(Pulse, ClimaxFrac);
			const float RingXY = FMath::Lerp(7.8f, 12.6f, EffPulse) * FMath::Lerp(0.85f, 1.15f, Charge);
			const float RingZ = FMath::Lerp(2.2f, 4.2f, EffPulse);
			UMaterialInterface* DesiredMat = (ClimaxFrac > 0.30f || Charge > 0.88f) ? StarMat : (bAltColor ? VioletMat : CyanMat);
			if (IsValid(DesiredMat) && RingComp->GetMaterial(0) != DesiredMat)
			{
				RingComp->SetMaterial(0, DesiredMat);
			}
			RingComp->SetRelativeLocationAndRotation(TubeCenter, RingRot, false, nullptr, ETeleportType::None);
			RingComp->SetRelativeScale3D(FVector(RingXY, RingXY, RingZ));
			RingComp->SetVisibility(true, false);
		};
		UpdateCoilRing(State.CoilRingA.Get(), State.PhaseA, true, false);
		UpdateCoilRing(State.CoilRingB.Get(), State.PhaseB, bProducing || ClimaxFrac > 0.05f, true);

		// --- Layer 3: 5 Dynamic crackling forked lightning arcs (yoke-to-yoke, cross-loop, tower conduit, crown) ---
		const float StrobePeriod = FMath::Lerp(0.115f, 0.042f, Charge);
		for (int32 k = 0; k < 5; ++k)
		{
			UStaticMeshComponent* ArcComp = State.LightningArcs[k].Get();
			if (!IsValid(ArcComp))
			{
				continue;
			}
			State.ArcCooldown[k] -= Dt;
			if (State.ArcLife[k] > 0.0f)
			{
				State.ArcLife[k] -= Dt;
				if (State.ArcLife[k] <= 0.0f)
				{
					ArcComp->SetVisibility(false, false);
				}
			}

			if (State.ArcCooldown[k] > 0.0f)
			{
				continue;
			}

			// Gate higher-tier bolts by charge level so the storm visibly escalates from 0% -> 100%
			bool bArcEnabled = false;
			if (ClimaxFrac > 0.05f)
			{
				bArcEnabled = true;
			}
			else if (bProducing)
			{
				if (k == 0 || k == 2)
				{
					bArcEnabled = true; // Track & Conduit bolts always active while producing
				}
				else if (k == 1 || k == 3)
				{
					bArcEnabled = (Charge >= 0.42f); // Cross-loop & Crown bolts kick in at mid-cycle
				}
				else
				{
					bArcEnabled = (Charge >= 0.68f); // 5th overdrive storm whip near peak power
				}
			}
			else if (bHasPower && k == 0)
			{
				// Occasional soft idle spark between adjacent yokes when powered standby
				bArcEnabled = (MonolithRng01(State.RngState) < 0.28f);
			}

			if (!bArcEnabled)
			{
				ArcComp->SetVisibility(false, false);
				State.ArcCooldown[k] = bProducing ? 0.08f : 0.45f;
				continue;
			}

			FVector StartPt = kMonolithLoopCtrlPts[0];
			FVector EndPt = kMonolithLoopCtrlPts[1];
			float ThickMult = FMath::Lerp(0.75f, 1.45f, Charge) + 0.65f * ClimaxFrac;
			const float HaloAngleRad = MonolithRng01(State.RngState) * 2.0f * PI;
			const FVector HaloRimPt = kMonolithHaloLoc + FVector(
				540.0 * FMath::Cos(HaloAngleRad),
				540.0 * FMath::Sin(HaloAngleRad),
				120.0 * FMath::Sin(HaloAngleRad * 2.0f));

			if (k == 0)
			{
				// Yoke-to-yoke arc chasing around CometA
				const int32 BaseYoke = FMath::FloorToInt(State.PhaseA * 8.0f) & 7;
				const int32 Span = (Charge > 0.65f && MonolithRng01(State.RngState) > 0.45f) ? 2 : 1;
				StartPt = kMonolithLoopCtrlPts[BaseYoke];
				EndPt = kMonolithLoopCtrlPts[(BaseYoke + Span) & 7];
			}
			else if (k == 1)
			{
				// Dramatic cross-loop plasma bridge across the open center of the accelerator torus
				const int32 YokeA = 1 + static_cast<int32>(MonolithNextRng(State.RngState) % 3u); // 1, 2, or 3
				const int32 YokeB = (YokeA + 3 + static_cast<int32>(MonolithNextRng(State.RngState) % 2u)) & 7; // 4..7
				StartPt = kMonolithLoopCtrlPts[YokeA];
				EndPt = kMonolithLoopCtrlPts[YokeB];
				ThickMult *= 1.10f;
			}
			else if (k == 2)
			{
				// High-voltage conduit strike jumping from the elevated track up to the Observatory Lantern / Halo
				const int32 TrackYoke = 2 + static_cast<int32>(MonolithNextRng(State.RngState) % 3u); // 2, 3, or 4 (apex)
				StartPt = kMonolithLoopCtrlPts[TrackYoke];
				EndPt = (MonolithRng01(State.RngState) > 0.45f) ? kMonolithLanternLoc : HaloRimPt;
				ThickMult *= 1.15f;
			}
			else if (k == 3)
			{
				// Crown discharge crackling between the spinning Astrolabe Halo, Lantern Prism, and Apex Crystal
				if (MonolithRng01(State.RngState) > 0.45f)
				{
					StartPt = HaloRimPt;
					EndPt = kMonolithApexCrystalLoc;
				}
				else
				{
					StartPt = kMonolithLanternLoc;
					EndPt = HaloRimPt;
				}
				ThickMult *= 0.95f;
			}
			else
			{
				// Overdrive 5th bolt: Apex Crystal / Halo blasting straight down to the far apex of the ring or CometA
				StartPt = kMonolithApexCrystalLoc;
				EndPt = (MonolithRng01(State.RngState) > 0.5f) ? PosA : kMonolithLoopCtrlPts[3];
				ThickMult *= 1.25f;
			}

			// Pick bolt color: Cyan / Violet mix shifting hotter toward Starlight white-blue at peak & climax
			UMaterialInterface* BoltMat = CyanMat;
			const float ColorRoll = MonolithRng01(State.RngState);
			if (ClimaxFrac > 0.25f || (Charge > 0.78f && ColorRoll < 0.55f))
			{
				BoltMat = StarMat;
			}
			else if (ColorRoll < 0.42f)
			{
				BoltMat = VioletMat;
			}

			const float RollDeg = MonolithRng01(State.RngState) * 360.0f;
			const bool bFlipY = (MonolithNextRng(State.RngState) & 1u) != 0u;
			const bool bFlipZ = (MonolithNextRng(State.RngState) & 2u) != 0u;
			PlaceMonolithLightningBolt(ArcComp, StartPt, EndPt, ThickMult, RollDeg, bFlipY, bFlipZ, BoltMat);

			const float Jitter = 0.65f + 0.75f * MonolithRng01(State.RngState);
			const float Duty = FMath::Lerp(0.55f, 0.92f, Charge);
			const float NextCd = (bProducing ? StrobePeriod : 0.42f) * Jitter;
			State.ArcCooldown[k] = NextCd;
			State.ArcLife[k] = FMath::Max(0.035f, NextCd * Duty);
		}

		// --- Layer 4: Observatory Lantern Overload Point Light ---
		if (UPointLightComponent* LanternLight = State.LanternLight.Get(); IsValid(LanternLight))
		{
			const float Flicker = 1.0f + 0.18f * FMath::Sin(State.TimeSec * (11.0f + 22.0f * Charge));
			const float BaseIntensity = bProducing
				? FMath::Lerp(12.0f, 52.0f, Charge) * Flicker
				: 7.5f * (0.90f + 0.10f * FMath::Sin(State.TimeSec * 2.5f));
			LanternLight->SetIntensity(BaseIntensity + 68.0f * ClimaxFrac);
			const FLinearColor LColor = FMath::Lerp(
				FLinearColor(0.22f, 0.84f, 1.0f),
				FLinearColor(0.88f, 0.95f, 1.0f),
				FMath::Clamp(Charge * 0.55f + ClimaxFrac * 0.75f, 0.0f, 1.0f));
			LanternLight->SetLightColor(LColor, true);
			LanternLight->SetRelativeLocation(kMonolithLanternLoc);
			LanternLight->SetVisibility(true, false);
		}

		// --- Layer 5: Cycle-Completion Climax Discharge Shockwave ---
		if (UStaticMeshComponent* ShockComp = State.ShockwaveComp.Get(); IsValid(ShockComp))
		{
			if (ClimaxFrac > 0.01f)
			{
				const float U = 1.0f - ClimaxFrac; // 0 -> 1 over 1.2s
				const float EaseOut = 1.0f - FMath::Pow(1.0f - U, 2.4f);
				const float ScaleXY = FMath::Lerp(0.18f, 1.95f, EaseOut);
				const float ScaleZ = FMath::Lerp(1.60f, 0.18f, U);
				const FRotator SwRot(0.0f, FMath::Fmod(U * 220.0f, 360.0f), 0.0f);
				ShockComp->SetRelativeLocationAndRotation(kMonolithHaloLoc, SwRot, false, nullptr, ETeleportType::None);
				ShockComp->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, ScaleZ));
				ShockComp->SetVisibility(true, false);
			}
			else
			{
				ShockComp->SetVisibility(false, false);
			}
		}
	}
}

namespace
{
	inline FVector BuildingBlenderToActor(const FTransform& MeshToActor, const double Bx, const double By, const double Bz)
	{
		return MeshToActor.TransformPosition(FVector(Bx * 100.0, -By * 100.0, Bz * 100.0));
	}

	inline void EvalLeyWellThumperStroke(const float U, float& OutLiftCm, bool& OutCharging)
	{
		if (U < 0.78f)
		{
			const float T = U / 0.78f;
			OutLiftCm = 155.0f * (0.5f - 0.5f * FMath::Cos(PI * T));
			OutCharging = true;
		}
		else if (U < 0.85f)
		{
			OutLiftCm = 155.0f;
			OutCharging = true;
		}
		else if (U < 0.94f)
		{
			const float T = (U - 0.85f) / 0.09f;
			OutLiftCm = 155.0f * FMath::Max(0.0f, 1.0f - T * T);
			OutCharging = false;
		}
		else
		{
			OutLiftCm = 0.0f;
			OutCharging = false;
		}
	}

	void SetBuildingVfxVisibility(FFantisBuildingVfxState& State, const bool bVisible)
	{
		for (int32 k = 0; k < 4; ++k)
		{
			if (UStaticMeshComponent* Arc = State.Arcs[k].Get(); IsValid(Arc))
			{
				Arc->SetVisibility(bVisible, false);
			}
		}
		if (UStaticMeshComponent* H = State.HaloA.Get(); IsValid(H))
		{
			H->SetVisibility(bVisible, false);
		}
		if (UStaticMeshComponent* H = State.HaloB.Get(); IsValid(H))
		{
			H->SetVisibility(bVisible, false);
		}
		if (UStaticMeshComponent* S = State.Shockwave.Get(); IsValid(S))
		{
			S->SetVisibility(bVisible, false);
		}
		if (UPointLightComponent* L = State.GlowLight.Get(); IsValid(L))
		{
			L->SetVisibility(bVisible, false);
			if (!bVisible)
			{
				L->SetIntensity(0.0f);
			}
		}
		auto ToggleNiagara = [bVisible](UNiagaraComponent* NC)
		{
			if (!IsValid(NC))
			{
				return;
			}
			NC->SetVisibility(bVisible, false);
			if (bVisible)
			{
				if (!NC->IsActive())
				{
					NC->Activate(false);
				}
			}
			else if (NC->IsActive())
			{
				NC->Deactivate();
			}
		};
		ToggleNiagara(State.NiagaraA.Get());
		ToggleNiagara(State.NiagaraB.Get());
		for (int32 k = 0; k < 4; ++k)
		{
			if (UStaticMeshComponent* LP = State.LampPosts[k].Get(); IsValid(LP))
			{
				LP->SetVisibility(bVisible, false);
			}
			if (UStaticMeshComponent* LF = State.LampFlames[k].Get(); IsValid(LF))
			{
				LF->SetVisibility(bVisible, false);
			}
			if (UPointLightComponent* LL = State.LampLights[k].Get(); IsValid(LL))
			{
				LL->SetVisibility(bVisible, false);
				if (!bVisible)
				{
					LL->SetIntensity(0.0f);
				}
			}
		}
	}
}

void AttachOrSyncBuildingVfxShow(AActor* Owner, const EBuildingVfxKind Kind, const UStaticMesh* ExpectedMainMesh)
{
	if (!IsValid(Owner) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}
	USceneComponent* RootComp = Owner->GetRootComponent();
	UWorld* World = Owner->GetWorld();
	if (!IsValid(RootComp) || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	for (FFantisBuildingVfxState& Existing : GTrackedBuildingVfxShows)
	{
		if (Existing.Owner.Get() == Owner && Existing.Kind == Kind)
		{
			Existing.MeshToActor = GetMainMeshLocalToActorTransform(Owner, ExpectedMainMesh);
			EnsureVisualAnimTickerStarted();
			return;
		}
	}

	UStaticMesh* ArcMesh = GCachedMonolithLightningArcMesh.Get();
	UStaticMesh* HaloMesh = GCachedSpellRuneHaloMesh.Get();
	UStaticMesh* ShockwaveMesh = GCachedBifrostShockwaveMesh.Get();
	UMaterialInterface* CyanMat = GCachedArcaneCyanGlowMat.IsValid() ? GCachedArcaneCyanGlowMat.Get() : GCachedMatArcaneCyanGlow.Get();
	UMaterialInterface* VioletMat = GCachedAstralVioletGlowMat.IsValid() ? GCachedAstralVioletGlowMat.Get() : GCachedMatAstralVioletGlow.Get();
	UMaterialInterface* EmeraldMat = GCachedEmeraldRuneGlowMat.IsValid() ? GCachedEmeraldRuneGlowMat.Get() : GCachedMatEmeraldGlow.Get();
	UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : GCachedMatStarlightGlow.Get();

	auto FindOrCreateVfxMesh = [Owner, RootComp](const FName CompName, UStaticMesh* Mesh, UMaterialInterface* Mat) -> UStaticMeshComponent*
	{
		if (!IsValid(Mesh))
		{
			return nullptr;
		}
		TArray<UStaticMeshComponent*> ExistingComps;
		Owner->GetComponents<UStaticMeshComponent>(ExistingComps);
		for (UStaticMeshComponent* Existing : ExistingComps)
		{
			if (IsValid(Existing) && Existing->GetFName() == CompName)
			{
				Existing->SetStaticMesh(Mesh);
				if (IsValid(Mat))
				{
					Existing->SetMaterial(0, Mat);
				}
				return Existing;
			}
		}
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(Comp))
		{
			return nullptr;
		}
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetStaticMesh(Mesh);
		if (IsValid(Mat))
		{
			Comp->SetMaterial(0, Mat);
		}
		Comp->SetCastShadow(false);
		Comp->bCastStaticShadow = false;
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCanEverAffectNavigation(false);
		Comp->SetComponentTickEnabled(false);
		Comp->SetupAttachment(RootComp);
		Comp->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		Comp->SetRelativeScale3D(FVector::OneVector);
		Comp->SetVisibility(false, false);
		Comp->RegisterComponent();
		return Comp;
	};

	auto FindOrCreateVfxLight = [Owner, RootComp](const FName CompName, const FLinearColor& Color, const float Radius) -> UPointLightComponent*
	{
		TArray<UPointLightComponent*> ExistingLights;
		Owner->GetComponents<UPointLightComponent>(ExistingLights);
		for (UPointLightComponent* Existing : ExistingLights)
		{
			if (IsValid(Existing) && Existing->GetFName() == CompName)
			{
				return Existing;
			}
		}
		UPointLightComponent* Light = NewObject<UPointLightComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(Light))
		{
			return nullptr;
		}
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetCastShadows(false);
		Light->SetIntensityUnits(ELightUnits::Unitless);
		Light->bUseInverseSquaredFalloff = false;
		Light->SetAttenuationRadius(Radius);
		Light->SetIntensity(0.0f);
		Light->SetLightColor(Color, true);
		Light->SetComponentTickEnabled(false);
		Light->SetupAttachment(RootComp);
		Light->SetRelativeLocation(FVector::ZeroVector);
		Light->SetVisibility(false, false);
		Light->RegisterComponent();
		return Light;
	};

	FFantisBuildingVfxState State;
	State.Owner = Owner;
	State.Kind = Kind;
	State.MeshToActor = GetMainMeshLocalToActorTransform(Owner, ExpectedMainMesh);
	State.RngState = GetTypeHash(Owner) ^ (0x51F15E1Du + static_cast<uint32>(Kind) * 2654435761u);
	if (State.RngState == 0u)
	{
		State.RngState = 0x9E3779B9u;
	}
	State.SeedPhase = FMath::Abs(FMath::Fmod(Owner->GetActorLocation().X * 0.0017f + Owner->GetActorLocation().Y * 0.0023f, 6.283185f));

	static const FName kArcNames[4] = {
		FName(TEXT("FF_BVfx_Arc0")),
		FName(TEXT("FF_BVfx_Arc1")),
		FName(TEXT("FF_BVfx_Arc2")),
		FName(TEXT("FF_BVfx_Arc3")),
	};

	switch (Kind)
	{
	case EBuildingVfxKind::SingularityForge:
		for (int32 k = 0; k < 4; ++k)
		{
			State.Arcs[k] = FindOrCreateVfxMesh(kArcNames[k], ArcMesh, (k % 2 == 0) ? VioletMat : StarMat);
			State.ArcCooldown[k] = 0.03f * static_cast<float>(k);
		}
		State.Shockwave = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_Shockwave")), ShockwaveMesh, nullptr);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.68f, 0.34f, 1.0f), 2600.0f);
		break;

	case EBuildingVfxKind::CelestialAltar:
		for (int32 k = 0; k < 4; ++k)
		{
			State.Arcs[k] = FindOrCreateVfxMesh(kArcNames[k], ArcMesh, (k % 2 == 0) ? CyanMat : VioletMat);
			State.ArcCooldown[k] = 0.035f * static_cast<float>(k);
		}
		State.HaloA = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_HaloA")), HaloMesh, VioletMat);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.56f, 0.52f, 1.0f), 2200.0f);
		break;

	case EBuildingVfxKind::ManaCoreReactor:
		for (int32 k = 0; k < 3; ++k)
		{
			State.Arcs[k] = FindOrCreateVfxMesh(kArcNames[k], ArcMesh, EmeraldMat);
			State.ArcCooldown[k] = 0.05f * static_cast<float>(k);
		}
		State.HaloA = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_HaloA")), HaloMesh, EmeraldMat);
		State.HaloB = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_HaloB")), HaloMesh, EmeraldMat);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.18f, 0.96f, 0.52f), 2800.0f);
		break;

	case EBuildingVfxKind::LeyWellResonator:
		for (int32 k = 0; k < 2; ++k)
		{
			State.Arcs[k] = FindOrCreateVfxMesh(kArcNames[k], ArcMesh, CyanMat);
			State.ArcCooldown[k] = 0.04f * static_cast<float>(k);
		}
		State.HaloA = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_HaloA")), HaloMesh, CyanMat);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.20f, 0.88f, 1.0f), 2400.0f);
		break;

	case EBuildingVfxKind::ScryingSpire:
		State.HaloA = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_HaloA")), HaloMesh, StarMat);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.32f, 0.88f, 1.0f), 2400.0f);
		break;

	case EBuildingVfxKind::LeyLineExtractor:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.68f, 0.28f, 1.0f), 1400.0f);
		break;

	case EBuildingVfxKind::DistillationAlembic:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.20f, 0.86f, 1.0f), 1800.0f);
		break;

	case EBuildingVfxKind::AetherCombustionEngine:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(1.0f, 0.72f, 0.22f), 1800.0f);
		break;

	case EBuildingVfxKind::GeothermalVentTap:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(0.22f, 0.88f, 1.0f), 2000.0f);
		break;

	case EBuildingVfxKind::StoneBloomery:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(1.0f, 0.44f, 0.12f), 900.0f);
		break;

	case EBuildingVfxKind::BrassFoundry:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(1.0f, 0.48f, 0.14f), 1050.0f);
		break;

	case EBuildingVfxKind::HearthBurner:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(1.0f, 0.50f, 0.16f), 950.0f);
		break;

	case EBuildingVfxKind::GuildTributeKiln:
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_GlowLight")), FLinearColor(1.0f, 0.46f, 0.14f), 1100.0f);
		break;

	case EBuildingVfxKind::TheKeepBrazier:
	{
		if (!GCachedTorchFlameVfxMesh.IsValid())
		{
			if (UStaticMesh* FlameAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Shop/Meshes/SM_FF_TorchFlame.SM_FF_TorchFlame")))
			{
				FFantisFactoryModule::KeepAssetAlive(FlameAsset);
				GCachedTorchFlameVfxMesh = FlameAsset;
			}
		}
		if (!GCachedHubLanternPostMesh.IsValid())
		{
			if (UStaticMesh* LampAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubLanternPost.SM_FF_HubLanternPost")))
			{
				FFantisFactoryModule::KeepAssetAlive(LampAsset);
				for (const FStaticMaterial& Slot : LampAsset->GetStaticMaterials())
				{
					FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
				}
				GCachedHubLanternPostMesh = LampAsset;
			}
		}
		if (!GCachedVanillaBrazierFireVfx.IsValid())
		{
			if (UNiagaraSystem* FireSys = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/FactoryGame/VFX/World/DropPod/NS_FireBig.NS_FireBig")))
			{
				FFantisFactoryModule::KeepAssetAlive(FireSys);
				GCachedVanillaBrazierFireVfx = FireSys;
			}
		}
		if (!GCachedVanillaBrazierSmokeVfx.IsValid())
		{
			UNiagaraSystem* SmokeSys = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/FactoryGame/VFX/World/DropPod/NS_DropPod_SmokeSmall.NS_DropPod_SmokeSmall"));
			if (!IsValid(SmokeSys))
			{
				SmokeSys = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/FactoryGame/VFX/Factory/Smelter/NS_SmelterSmoke.NS_SmelterSmoke"));
			}
			if (IsValid(SmokeSys))
			{
				FFantisFactoryModule::KeepAssetAlive(SmokeSys);
				GCachedVanillaBrazierSmokeVfx = SmokeSys;
			}
		}

		auto FindOrCreateNiagara = [Owner, RootComp](const FName CompName, UNiagaraSystem* Sys) -> UNiagaraComponent*
		{
			if (!IsValid(Sys))
			{
				return nullptr;
			}
			TArray<UNiagaraComponent*> ExistingComps;
			Owner->GetComponents<UNiagaraComponent>(ExistingComps);
			for (UNiagaraComponent* Existing : ExistingComps)
			{
				if (IsValid(Existing) && Existing->GetFName() == CompName)
				{
					if (Existing->GetAsset() != Sys)
					{
						Existing->SetAsset(Sys);
					}
					return Existing;
				}
			}
			UNiagaraComponent* NC = NewObject<UNiagaraComponent>(Owner, CompName, RF_Transient);
			if (!IsValid(NC))
			{
				return nullptr;
			}
			NC->SetAsset(Sys);
			NC->bAutoActivate = false;
			NC->SetVisibility(false, false);
			NC->SetupAttachment(RootComp);
			NC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
			NC->SetRelativeScale3D(FVector::OneVector);
			NC->RegisterComponent();
			return NC;
		};

		State.HaloA = FindOrCreateVfxMesh(FName(TEXT("FF_BVfx_BrazierFlame")), GCachedTorchFlameVfxMesh.Get(), nullptr);
		State.GlowLight = FindOrCreateVfxLight(FName(TEXT("FF_BVfx_BrazierLight")), FLinearColor(1.0f, 0.48f, 0.14f), 1900.0f);
		State.NiagaraA = FindOrCreateNiagara(FName(TEXT("FF_BVfx_BrazierFire")), GCachedVanillaBrazierFireVfx.Get());
		State.NiagaraB = FindOrCreateNiagara(FName(TEXT("FF_BVfx_BrazierSmoke")), GCachedVanillaBrazierSmokeVfx.Get());

		// 4x High-Poly clear-glass Courtyard Lamp Posts (instanced on Stage 5+) with live flames & warm firelight
		static const FName kLampPostNames[4] = {
			FName(TEXT("FF_KeepLampPost_SW")), FName(TEXT("FF_KeepLampPost_SE")),
			FName(TEXT("FF_KeepLampPost_NW")), FName(TEXT("FF_KeepLampPost_NE")),
		};
		static const FName kLampFlameNames[4] = {
			FName(TEXT("FF_KeepLampFlame_SW")), FName(TEXT("FF_KeepLampFlame_SE")),
			FName(TEXT("FF_KeepLampFlame_NW")), FName(TEXT("FF_KeepLampFlame_NE")),
		};
		static const FName kLampLightNames[4] = {
			FName(TEXT("FF_KeepLampLight_SW")), FName(TEXT("FF_KeepLampLight_SE")),
			FName(TEXT("FF_KeepLampLight_NW")), FName(TEXT("FF_KeepLampLight_NE")),
		};
		for (int32 k = 0; k < 4; ++k)
		{
			UStaticMeshComponent* LampComp = FindOrCreateVfxMesh(kLampPostNames[k], GCachedHubLanternPostMesh.Get(), nullptr);
			if (IsValid(LampComp))
			{
				LampComp->SetCastShadow(true);
				LampComp->bCastStaticShadow = false;
			}
			State.LampPosts[k] = LampComp;

			UStaticMeshComponent* FlameComp = FindOrCreateVfxMesh(kLampFlameNames[k], GCachedTorchFlameVfxMesh.Get(), nullptr);
			if (IsValid(FlameComp) && IsValid(LampComp))
			{
				FlameComp->AttachToComponent(LampComp, FAttachmentTransformRules::KeepRelativeTransform);
			}
			State.LampFlames[k] = FlameComp;

			UPointLightComponent* LightComp = FindOrCreateVfxLight(kLampLightNames[k], FLinearColor(1.0f, 0.62f, 0.24f), 950.0f);
			if (IsValid(LightComp) && IsValid(LampComp))
			{
				LightComp->AttachToComponent(LampComp, FAttachmentTransformRules::KeepRelativeTransform);
			}
			State.LampLights[k] = LightComp;
		}
		break;
	}
	}

	GTrackedBuildingVfxShows.Add(MoveTemp(State));
	EnsureVisualAnimTickerStarted();
}

void TickBuildingVfxShows(const float Dt)
{
	if (GTrackedBuildingVfxShows.Num() == 0)
	{
		return;
	}

	UMaterialInterface* CyanMat = GCachedArcaneCyanGlowMat.IsValid() ? GCachedArcaneCyanGlowMat.Get() : GCachedMatArcaneCyanGlow.Get();
	UMaterialInterface* VioletMat = GCachedAstralVioletGlowMat.IsValid() ? GCachedAstralVioletGlowMat.Get() : GCachedMatAstralVioletGlow.Get();
	UMaterialInterface* EmeraldMat = GCachedEmeraldRuneGlowMat.IsValid() ? GCachedEmeraldRuneGlowMat.Get() : GCachedMatEmeraldGlow.Get();
	UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : GCachedMatStarlightGlow.Get();
	UMaterialInterface* GoldMat = GCachedSunGoldGlowMat.IsValid() ? GCachedSunGoldGlowMat.Get() : GCachedMatSunGoldGlow.Get();

	for (int32 i = GTrackedBuildingVfxShows.Num() - 1; i >= 0; --i)
	{
		FFantisBuildingVfxState& State = GTrackedBuildingVfxShows[i];
		AActor* Owner = State.Owner.Get();
		if (!IsValid(Owner) || Owner->IsActorBeingDestroyed() || !IsValid(Owner->GetWorld()))
		{
			GTrackedBuildingVfxShows.RemoveAtSwap(i);
			continue;
		}

		double MaxDistCm = 24000.0;
		switch (State.Kind)
		{
		case EBuildingVfxKind::SingularityForge:
		case EBuildingVfxKind::ManaCoreReactor:
		case EBuildingVfxKind::ScryingSpire:
			MaxDistCm = 26000.0;
			break;
		case EBuildingVfxKind::CelestialAltar:
		case EBuildingVfxKind::LeyWellResonator:
			MaxDistCm = 24000.0;
			break;
		case EBuildingVfxKind::GeothermalVentTap:
			MaxDistCm = 16000.0;
			break;
		case EBuildingVfxKind::AetherCombustionEngine:
		case EBuildingVfxKind::TheKeepBrazier:
			MaxDistCm = 14000.0;
			break;
		case EBuildingVfxKind::LeyLineExtractor:
		case EBuildingVfxKind::DistillationAlembic:
			MaxDistCm = 12000.0;
			break;
		case EBuildingVfxKind::StoneBloomery:
		case EBuildingVfxKind::BrassFoundry:
		case EBuildingVfxKind::HearthBurner:
		case EBuildingVfxKind::GuildTributeKiln:
			MaxDistCm = 8500.0;
			break;
		}

		bool bTooFar = false;
		if (UWorld* World = Owner->GetWorld())
		{
			if (APlayerController* PC = World->GetFirstPlayerController())
			{
				if (PC->PlayerCameraManager)
				{
					const FVector CamLoc = PC->PlayerCameraManager->GetCameraLocation();
					bTooFar = FVector::DistSquared(CamLoc, Owner->GetActorLocation()) > (MaxDistCm * MaxDistCm);
				}
			}
		}
		if (bTooFar)
		{
			if (!State.bHiddenForDistance)
			{
				SetBuildingVfxVisibility(State, false);
				State.bHiddenForDistance = true;
			}
			continue;
		}
		State.bHiddenForDistance = false;

		State.TimeSec += Dt;
		const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
		const bool bHasPower = Factory && Factory->HasPower();
		const bool bProducing = Factory && Factory->IsProducing();
		const float RawProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;
		const FTransform& M2A = State.MeshToActor;
		const FQuat BaseQ = M2A.GetRotation();

		switch (State.Kind)
		{
		case EBuildingVfxKind::SingularityForge:
		{
			if (bProducing && State.PrevProgress > 0.78f && RawProgress < 0.30f)
			{
				State.ClimaxTimer = 1.15f;
			}
			State.PrevProgress = RawProgress;
			if (State.ClimaxTimer > 0.0f)
			{
				State.ClimaxTimer = FMath::Max(0.0f, State.ClimaxTimer - Dt);
			}
			const float ClimaxFrac = State.ClimaxTimer / 1.15f;
			const float TargetCharge = bProducing
				? FMath::Lerp(0.32f, 1.0f, FMath::Pow(RawProgress, 0.85f))
				: (bHasPower ? 0.14f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, FMath::Max(TargetCharge, ClimaxFrac), Dt, 4.2f);
			const float Charge = State.SmoothedCharge;

			if (!bHasPower && !bProducing && Charge < 0.02f && ClimaxFrac <= 0.0f)
			{
				SetBuildingVfxVisibility(State, false);
				break;
			}

			const FVector CorePt = BuildingBlenderToActor(M2A, 0.0, 0.0, 10.50);
			const FVector CanopyPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 20.85);
			const FVector WellPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 4.10);
			static constexpr double kPinSigns[4][2] = { { -1.0, -1.0 }, { 1.0, -1.0 }, { 1.0, 1.0 }, { -1.0, 1.0 } };

			const float StrobePeriod = FMath::Lerp(0.135f, 0.048f, Charge);
			for (int32 k = 0; k < 4; ++k)
			{
				UStaticMeshComponent* ArcComp = State.Arcs[k].Get();
				if (!IsValid(ArcComp))
				{
					continue;
				}
				State.ArcCooldown[k] -= Dt;
				if (State.ArcLife[k] > 0.0f)
				{
					State.ArcLife[k] -= Dt;
					if (State.ArcLife[k] <= 0.0f)
					{
						ArcComp->SetVisibility(false, false);
					}
				}
				if (State.ArcCooldown[k] > 0.0f)
				{
					continue;
				}

				bool bEnabled = (ClimaxFrac > 0.05f);
				if (!bEnabled && bProducing)
				{
					bEnabled = (k < 2) || (k == 2 && Charge >= 0.42f) || (k == 3 && Charge >= 0.68f);
				}
				else if (!bEnabled && bHasPower && k == 0)
				{
					bEnabled = (MonolithRng01(State.RngState) < 0.25f);
				}

				if (!bEnabled)
				{
					ArcComp->SetVisibility(false, false);
					State.ArcCooldown[k] = bProducing ? 0.09f : 0.48f;
					continue;
				}

				const int32 PierIdx = static_cast<int32>(MonolithNextRng(State.RngState) & 3u);
				const FVector PinPt = BuildingBlenderToActor(M2A, kPinSigns[PierIdx][0] * 6.355, kPinSigns[PierIdx][1] * 5.699, 16.55);
				const FVector PierCorePt = BuildingBlenderToActor(M2A, kPinSigns[PierIdx][0] * 7.75, kPinSigns[PierIdx][1] * 6.95, 8.00);

				FVector StartPt = PinPt;
				FVector EndPt = CorePt;
				float ThickMult = FMath::Lerp(0.80f, 1.45f, Charge) + 0.55f * ClimaxFrac;
				if (k == 1)
				{
					StartPt = PierCorePt;
					EndPt = CorePt;
				}
				else if (k == 2)
				{
					StartPt = CorePt;
					EndPt = (MonolithRng01(State.RngState) > 0.45f) ? CanopyPt : WellPt;
					ThickMult *= 1.15f;
				}
				else if (k == 3)
				{
					const int32 NextPier = (PierIdx + 1 + static_cast<int32>(MonolithNextRng(State.RngState) & 1u)) & 3;
					StartPt = PinPt;
					EndPt = BuildingBlenderToActor(M2A, kPinSigns[NextPier][0] * 6.355, kPinSigns[NextPier][1] * 5.699, 16.55);
					ThickMult *= 1.10f;
				}

				UMaterialInterface* BoltMat = VioletMat;
				const float RollC = MonolithRng01(State.RngState);
				if (ClimaxFrac > 0.25f || (Charge > 0.78f && RollC < 0.55f))
				{
					BoltMat = StarMat;
				}
				else if (RollC < 0.32f)
				{
					BoltMat = CyanMat;
				}

				PlaceMonolithLightningBolt(
					ArcComp,
					StartPt,
					EndPt,
					ThickMult,
					MonolithRng01(State.RngState) * 360.0f,
					(MonolithNextRng(State.RngState) & 1u) != 0u,
					(MonolithNextRng(State.RngState) & 2u) != 0u,
					BoltMat);

				const float NextCd = (bProducing ? StrobePeriod : 0.45f) * (0.65f + 0.75f * MonolithRng01(State.RngState));
				State.ArcCooldown[k] = NextCd;
				State.ArcLife[k] = FMath::Max(0.035f, NextCd * FMath::Lerp(0.55f, 0.90f, Charge));
			}

			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				const float Flicker = 1.0f + 0.16f * FMath::Sin(State.TimeSec * (9.0f + 18.0f * Charge));
				const float BaseI = bProducing ? FMath::Lerp(12.0f, 50.0f, Charge) * Flicker : 7.0f;
				Light->SetRelativeLocation(CorePt);
				Light->SetLightColor(FMath::Lerp(FLinearColor(0.68f, 0.30f, 1.0f), FLinearColor(0.92f, 0.90f, 1.0f), FMath::Clamp(Charge * 0.55f + ClimaxFrac * 0.7f, 0.0f, 1.0f)), true);
				Light->SetIntensity(BaseI + 55.0f * ClimaxFrac);
				Light->SetVisibility(true, false);
			}

			if (UStaticMeshComponent* Shock = State.Shockwave.Get(); IsValid(Shock))
			{
				if (ClimaxFrac > 0.01f)
				{
					const float U = 1.0f - ClimaxFrac;
					const float EaseOut = 1.0f - FMath::Pow(1.0f - U, 2.4f);
					const float ScaleXY = FMath::Lerp(0.20f, 1.75f, EaseOut);
					const float ScaleZ = FMath::Lerp(1.45f, 0.18f, U);
					Shock->SetRelativeLocationAndRotation(CorePt, FRotator(0.0f, FMath::Fmod(U * 200.0f, 360.0f), 0.0f), false, nullptr, ETeleportType::None);
					Shock->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, ScaleZ));
					Shock->SetVisibility(true, false);
				}
				else
				{
					Shock->SetVisibility(false, false);
				}
			}
			break;
		}

		case EBuildingVfxKind::CelestialAltar:
		{
			const float TargetCharge = bProducing
				? FMath::Lerp(0.35f, 1.0f, FMath::Pow(RawProgress, 0.85f))
				: (bHasPower ? 0.16f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, TargetCharge, Dt, 3.8f);
			const float Charge = State.SmoothedCharge;

			if (!bHasPower && !bProducing && Charge < 0.02f)
			{
				SetBuildingVfxVisibility(State, false);
				break;
			}

			const FVector AstroPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 7.60);
			const FVector CrownPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 13.55);
			static constexpr double kQuadSigns[4][2] = { { -1.0, -1.0 }, { 1.0, -1.0 }, { 1.0, 1.0 }, { -1.0, 1.0 } };

			const float StrobePeriod = FMath::Lerp(0.15f, 0.055f, Charge);
			for (int32 k = 0; k < 4; ++k)
			{
				UStaticMeshComponent* ArcComp = State.Arcs[k].Get();
				if (!IsValid(ArcComp))
				{
					continue;
				}
				State.ArcCooldown[k] -= Dt;
				if (State.ArcLife[k] > 0.0f)
				{
					State.ArcLife[k] -= Dt;
					if (State.ArcLife[k] <= 0.0f)
					{
						ArcComp->SetVisibility(false, false);
					}
				}
				if (State.ArcCooldown[k] > 0.0f)
				{
					continue;
				}

				bool bEnabled = bProducing ? ((k < 2) || (k == 2 && Charge >= 0.45f) || (k == 3 && Charge >= 0.72f))
					: (bHasPower && k == 0 && MonolithRng01(State.RngState) < 0.22f);
				if (!bEnabled)
				{
					ArcComp->SetVisibility(false, false);
					State.ArcCooldown[k] = bProducing ? 0.09f : 0.50f;
					continue;
				}

				const int32 Corner = static_cast<int32>(MonolithNextRng(State.RngState) & 3u);
				const FVector CenserPt = BuildingBlenderToActor(M2A, kQuadSigns[Corner][0] * 2.32, kQuadSigns[Corner][1] * 2.32, 11.65);
				const FVector PylonPt = BuildingBlenderToActor(M2A, kQuadSigns[Corner][0] * 4.84, kQuadSigns[Corner][1] * 4.84, 5.75);
				const FVector StartPt = (k % 2 == 0) ? CenserPt : PylonPt;
				const FVector EndPt = (k == 3 && MonolithRng01(State.RngState) > 0.5f) ? CrownPt : AstroPt;

				UMaterialInterface* BoltMat = (k % 2 == 0) ? CyanMat : VioletMat;
				if (Charge > 0.80f && MonolithRng01(State.RngState) < 0.45f)
				{
					BoltMat = GoldMat ? GoldMat : StarMat;
				}

				PlaceMonolithLightningBolt(
					ArcComp,
					StartPt,
					EndPt,
					FMath::Lerp(0.75f, 1.30f, Charge),
					MonolithRng01(State.RngState) * 360.0f,
					(MonolithNextRng(State.RngState) & 1u) != 0u,
					(MonolithNextRng(State.RngState) & 2u) != 0u,
					BoltMat);

				const float NextCd = (bProducing ? StrobePeriod : 0.48f) * (0.70f + 0.65f * MonolithRng01(State.RngState));
				State.ArcCooldown[k] = NextCd;
				State.ArcLife[k] = FMath::Max(0.04f, NextCd * FMath::Lerp(0.55f, 0.88f, Charge));
			}

			if (UStaticMeshComponent* Halo = State.HaloA.Get(); IsValid(Halo))
			{
				const float RiseFrac = bProducing ? RawProgress : FMath::Fmod(State.TimeSec * 0.14f + State.SeedPhase, 1.0f);
				const double HaloZ = FMath::Lerp(3.85, 13.10, static_cast<double>(RiseFrac));
				const float HaloRadiusScale = FMath::Lerp(13.5f, 7.2f, RiseFrac) * FMath::Lerp(0.85f, 1.12f, Charge);
				const FRotator HaloRot = (BaseQ * FQuat(FVector::UpVector, FMath::DegreesToRadians(FMath::Fmod(State.TimeSec * (45.0f + 120.0f * Charge), 360.0f)))).Rotator();
				UMaterialInterface* HaloMat = (Charge > 0.78f && GoldMat) ? GoldMat : VioletMat;
				if (IsValid(HaloMat) && Halo->GetMaterial(0) != HaloMat)
				{
					Halo->SetMaterial(0, HaloMat);
				}
				Halo->SetRelativeLocationAndRotation(BuildingBlenderToActor(M2A, 0.0, 0.0, HaloZ), HaloRot, false, nullptr, ETeleportType::None);
				Halo->SetRelativeScale3D(FVector(HaloRadiusScale, HaloRadiusScale, 2.2f));
				Halo->SetVisibility(true, false);
			}

			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				const float Pulse = 0.88f + 0.12f * FMath::Sin(State.TimeSec * 6.5f);
				Light->SetRelativeLocation(AstroPt);
				Light->SetLightColor(FMath::Lerp(FLinearColor(0.32f, 0.76f, 1.0f), FLinearColor(0.86f, 0.56f, 1.0f), Charge), true);
				Light->SetIntensity(FMath::Lerp(8.0f, 38.0f, Charge) * Pulse);
				Light->SetVisibility(true, false);
			}
			break;
		}

		case EBuildingVfxKind::ManaCoreReactor:
		{
			const float TargetCharge = bProducing ? 1.0f : (bHasPower ? 0.25f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, TargetCharge, Dt, 2.6f);
			const float Charge = State.SmoothedCharge;

			if (!bHasPower && !bProducing && Charge < 0.02f)
			{
				SetBuildingVfxVisibility(State, false);
				break;
			}

			const FVector CorePt = BuildingBlenderToActor(M2A, 0.0, 0.0, 15.20);

			auto UpdateContainmentRing = [&](UStaticMeshComponent* RingComp, const float PhaseOff, const float SpinDir)
			{
				if (!IsValid(RingComp))
				{
					return;
				}
				const float U = FMath::Fmod(State.TimeSec * FMath::Lerp(0.12f, 0.34f, Charge) + PhaseOff, 1.0f);
				const double Z = FMath::Lerp(7.2, 23.8, static_cast<double>(U));
				const float Bell = FMath::Sin(U * PI);
				const float ScaleXY = FMath::Lerp(9.2f, 11.4f, Bell);
				const FRotator Rot = (BaseQ * FQuat(FVector::UpVector, FMath::DegreesToRadians(FMath::Fmod(SpinDir * State.TimeSec * 65.0f + 3600.0f, 360.0f)))).Rotator();
				RingComp->SetRelativeLocationAndRotation(BuildingBlenderToActor(M2A, 0.0, 0.0, Z), Rot, false, nullptr, ETeleportType::None);
				RingComp->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, FMath::Lerp(1.6f, 3.0f, Bell)));
				RingComp->SetVisibility(true, false);
			};
			UpdateContainmentRing(State.HaloA.Get(), 0.0f, 1.0f);
			UpdateContainmentRing(State.HaloB.Get(), 0.5f, -1.0f);

			for (int32 k = 0; k < 3; ++k)
			{
				UStaticMeshComponent* ArcComp = State.Arcs[k].Get();
				if (!IsValid(ArcComp))
				{
					continue;
				}
				State.ArcCooldown[k] -= Dt;
				if (State.ArcLife[k] > 0.0f)
				{
					State.ArcLife[k] -= Dt;
					if (State.ArcLife[k] <= 0.0f)
					{
						ArcComp->SetVisibility(false, false);
					}
				}
				if (State.ArcCooldown[k] > 0.0f)
				{
					continue;
				}
				if (!bProducing)
				{
					ArcComp->SetVisibility(false, false);
					State.ArcCooldown[k] = 0.35f;
					continue;
				}

				const int32 ObeliskIdx = static_cast<int32>(MonolithNextRng(State.RngState) & 7u);
				const double AngRad = FMath::DegreesToRadians(static_cast<double>(ObeliskIdx) * 45.0 + 22.5);
				const FVector TipPt = BuildingBlenderToActor(M2A, 11.40 * FMath::Cos(AngRad), 11.40 * FMath::Sin(AngRad), 16.40);
				const FVector CoreTarget = BuildingBlenderToActor(M2A, 0.0, 0.0, 12.0 + 6.5 * MonolithRng01(State.RngState));
				PlaceMonolithLightningBolt(
					ArcComp,
					TipPt,
					CoreTarget,
					1.10f,
					MonolithRng01(State.RngState) * 360.0f,
					(MonolithNextRng(State.RngState) & 1u) != 0u,
					(MonolithNextRng(State.RngState) & 2u) != 0u,
					(MonolithRng01(State.RngState) < 0.25f && StarMat) ? StarMat : EmeraldMat);

				const float NextCd = 0.14f * (0.65f + 0.80f * MonolithRng01(State.RngState));
				State.ArcCooldown[k] = NextCd;
				State.ArcLife[k] = FMath::Max(0.04f, NextCd * 0.72f);
			}

			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				const float Pulse = 0.86f + 0.14f * FMath::Sin(State.TimeSec * 4.2f);
				Light->SetRelativeLocation(CorePt);
				Light->SetIntensity(FMath::Lerp(10.0f, 44.0f, Charge) * Pulse);
				Light->SetVisibility(true, false);
			}
			break;
		}

		case EBuildingVfxKind::LeyWellResonator:
		{
			const float TargetCharge = bProducing ? 1.0f : (bHasPower ? 0.15f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, TargetCharge, Dt, 3.0f);
			const float Charge = State.SmoothedCharge;

			if (!bHasPower && !bProducing && Charge < 0.02f && State.ClimaxTimer <= 0.0f)
			{
				SetBuildingVfxVisibility(State, false);
				break;
			}

			const float WorldSec = static_cast<float>(Owner->GetWorld()->GetTimeSeconds());
			const float U = FMath::Fmod(WorldSec + FMath::Fmod(State.SeedPhase, 3.2f), 3.2f) / 3.2f;
			float LiftCm = 0.0f;
			bool bCharging = false;
			EvalLeyWellThumperStroke(U, LiftCm, bCharging);
			LiftCm *= Charge;

			if (bProducing && State.PrevProgress < 0.935f && U >= 0.935f)
			{
				State.ClimaxTimer = 0.78f;
			}
			State.PrevProgress = U;
			if (State.ClimaxTimer > 0.0f)
			{
				State.ClimaxTimer = FMath::Max(0.0f, State.ClimaxTimer - Dt);
			}
			const float ImpactFrac = State.ClimaxTimer / 0.78f;

			static constexpr double kRailSigns[4][2] = { { -1.0, -1.0 }, { 1.0, -1.0 }, { 1.0, 1.0 }, { -1.0, 1.0 } };
			const FVector HammerTipPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 1.15 + static_cast<double>(LiftCm) / 100.0);

			for (int32 k = 0; k < 2; ++k)
			{
				UStaticMeshComponent* ArcComp = State.Arcs[k].Get();
				if (!IsValid(ArcComp))
				{
					continue;
				}
				State.ArcCooldown[k] -= Dt;
				if (State.ArcLife[k] > 0.0f)
				{
					State.ArcLife[k] -= Dt;
					if (State.ArcLife[k] <= 0.0f)
					{
						ArcComp->SetVisibility(false, false);
					}
				}
				if (State.ArcCooldown[k] > 0.0f)
				{
					continue;
				}
				if (!bProducing || (!bCharging && ImpactFrac <= 0.05f))
				{
					ArcComp->SetVisibility(false, false);
					State.ArcCooldown[k] = 0.08f;
					continue;
				}

				const int32 RailIdx = static_cast<int32>(MonolithNextRng(State.RngState) & 3u);
				const FVector RailTopPt = BuildingBlenderToActor(M2A, kRailSigns[RailIdx][0] * 1.59, kRailSigns[RailIdx][1] * 1.59, 6.20);
				PlaceMonolithLightningBolt(
					ArcComp,
					RailTopPt,
					HammerTipPt,
					0.85f + 0.55f * ImpactFrac,
					MonolithRng01(State.RngState) * 360.0f,
					(MonolithNextRng(State.RngState) & 1u) != 0u,
					(MonolithNextRng(State.RngState) & 2u) != 0u,
					(ImpactFrac > 0.30f && StarMat) ? StarMat : CyanMat);

				const float NextCd = 0.09f * (0.70f + 0.65f * MonolithRng01(State.RngState));
				State.ArcCooldown[k] = NextCd;
				State.ArcLife[k] = FMath::Max(0.035f, NextCd * 0.78f);
			}

			if (UStaticMeshComponent* Ring = State.HaloA.Get(); IsValid(Ring))
			{
				if (ImpactFrac > 0.01f)
				{
					const float P = 1.0f - ImpactFrac;
					const float EaseOut = 1.0f - FMath::Pow(1.0f - P, 2.2f);
					const float ScaleXY = FMath::Lerp(10.0f, 44.0f, EaseOut);
					const float ScaleZ = FMath::Lerp(3.2f, 0.35f, P);
					const FRotator Rot = (BaseQ * FQuat(FVector::UpVector, FMath::DegreesToRadians(P * 140.0f))).Rotator();
					UMaterialInterface* RingMat = (ImpactFrac > 0.60f && StarMat) ? StarMat : CyanMat;
					if (IsValid(RingMat) && Ring->GetMaterial(0) != RingMat)
					{
						Ring->SetMaterial(0, RingMat);
					}
					Ring->SetRelativeLocationAndRotation(BuildingBlenderToActor(M2A, 0.0, 0.0, 0.55), Rot, false, nullptr, ETeleportType::None);
					Ring->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, ScaleZ));
					Ring->SetVisibility(true, false);
				}
				else
				{
					Ring->SetVisibility(false, false);
				}
			}

			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				const float ChargeGlow = bCharging ? FMath::Lerp(8.0f, 22.0f, FMath::Clamp(LiftCm / 155.0f, 0.0f, 1.0f)) : 8.0f;
				Light->SetRelativeLocation(BuildingBlenderToActor(M2A, 0.0, 0.0, 2.20));
				Light->SetIntensity(ChargeGlow * Charge + 52.0f * ImpactFrac);
				Light->SetVisibility(true, false);
			}
			break;
		}

		case EBuildingVfxKind::ScryingSpire:
		{
			const bool bActive = bHasPower || bProducing;
			if (!bActive)
			{
				SetBuildingVfxVisibility(State, false);
				break;
			}
			const FVector CrownPt = BuildingBlenderToActor(M2A, 0.0, 0.0, 104.0);
			const float ScanU = FMath::Fmod(State.TimeSec + State.SeedPhase, 6.0f) / 6.0f;
			if (UStaticMeshComponent* Halo = State.HaloA.Get(); IsValid(Halo))
			{
				if (ScanU < 0.42f)
				{
					const float P = ScanU / 0.42f;
					const float EaseOut = 1.0f - FMath::Pow(1.0f - P, 2.0f);
					const float ScaleXY = FMath::Lerp(6.0f, 42.0f, EaseOut);
					const float ScaleZ = FMath::Lerp(2.4f, 0.25f, P);
					const FRotator Rot = (BaseQ * FQuat(FVector::UpVector, FMath::DegreesToRadians(P * 180.0f))).Rotator();
					Halo->SetRelativeLocationAndRotation(CrownPt, Rot, false, nullptr, ETeleportType::None);
					Halo->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, ScaleZ));
					Halo->SetVisibility(true, false);
				}
				else
				{
					Halo->SetVisibility(false, false);
				}
			}
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				const float Beacon = 14.0f + 16.0f * (ScanU < 0.25f ? (1.0f - ScanU / 0.25f) : 0.0f);
				Light->SetRelativeLocation(CrownPt);
				Light->SetIntensity(Beacon);
				Light->SetVisibility(true, false);
			}
			break;
		}

		case EBuildingVfxKind::LeyLineExtractor:
		{
			const float Target = bProducing ? 1.0f : (bHasPower ? 0.22f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, Target, Dt, 2.5f);
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				if (State.SmoothedCharge > 0.02f)
				{
					const float Pulse = 0.72f + 0.28f * FMath::Sin(2.65f * (State.TimeSec + State.SeedPhase));
					Light->SetRelativeLocation(BuildingBlenderToActor(M2A, 0.0, 0.55, 5.20));
					Light->SetIntensity(20.0f * State.SmoothedCharge * Pulse);
					Light->SetVisibility(true, false);
				}
				else
				{
					Light->SetVisibility(false, false);
					Light->SetIntensity(0.0f);
				}
			}
			break;
		}

		case EBuildingVfxKind::DistillationAlembic:
		{
			const float Target = bProducing ? 1.0f : (bHasPower ? 0.20f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, Target, Dt, 2.5f);
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				if (State.SmoothedCharge > 0.02f)
				{
					const float Pulse = 0.80f + 0.20f * FMath::Sin(2.2f * State.TimeSec + State.SeedPhase);
					Light->SetRelativeLocation(BuildingBlenderToActor(M2A, 0.0, 7.20, 25.40));
					Light->SetIntensity(22.0f * State.SmoothedCharge * Pulse);
					Light->SetVisibility(true, false);
				}
				else
				{
					Light->SetVisibility(false, false);
					Light->SetIntensity(0.0f);
				}
			}
			break;
		}

		case EBuildingVfxKind::AetherCombustionEngine:
		{
			const float Target = bProducing ? 1.0f : 0.0f;
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, Target, Dt, 2.8f);
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				if (State.SmoothedCharge > 0.02f)
				{
					const float Cadence = 0.78f + 0.22f * FMath::Sin(9.5f * State.TimeSec + State.SeedPhase);
					Light->SetRelativeLocation(BuildingBlenderToActor(M2A, 0.0, 0.0, 7.70));
					Light->SetIntensity(24.0f * State.SmoothedCharge * Cadence);
					Light->SetVisibility(true, false);
				}
				else
				{
					Light->SetVisibility(false, false);
					Light->SetIntensity(0.0f);
				}
			}
			break;
		}

		case EBuildingVfxKind::GeothermalVentTap:
		{
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				// Matches vanilla 15s sinusoidal geothermal geyser power cycle
				const float GeyserWave = 0.5f + 0.5f * FMath::Sin(0.418879f * State.TimeSec + State.SeedPhase);
				Light->SetRelativeLocation(BuildingBlenderToActor(M2A, 1.85, 0.0, 26.30));
				Light->SetIntensity(FMath::Lerp(10.0f, 32.0f, GeyserWave));
				Light->SetVisibility(true, false);
			}
			break;
		}

		case EBuildingVfxKind::StoneBloomery:
		case EBuildingVfxKind::BrassFoundry:
		case EBuildingVfxKind::HearthBurner:
		case EBuildingVfxKind::GuildTributeKiln:
		{
			const float Target = bProducing ? 1.0f : (bHasPower ? 0.22f : 0.0f);
			State.SmoothedCharge = FMath::FInterpTo(State.SmoothedCharge, Target, Dt, 3.2f);
			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				if (State.SmoothedCharge > 0.02f)
				{
					const float T = State.TimeSec + State.SeedPhase;
					const float Flicker = 0.78f
						+ 0.14f * FMath::Sin(11.3f * T)
						+ 0.08f * FMath::Sin(23.7f * T + 1.4f);
					FVector LightLoc = FVector::ZeroVector;
					float MaxInt = 12.0f;
					if (State.Kind == EBuildingVfxKind::StoneBloomery)
					{
						LightLoc = BuildingBlenderToActor(M2A, -2.15, -0.20, 1.45);
						MaxInt = 11.5f;
					}
					else if (State.Kind == EBuildingVfxKind::BrassFoundry)
					{
						LightLoc = BuildingBlenderToActor(M2A, 0.0, -2.65, 1.95);
						MaxInt = 13.5f;
					}
					else if (State.Kind == EBuildingVfxKind::HearthBurner)
					{
						LightLoc = BuildingBlenderToActor(M2A, 0.0, 0.0, 1.85);
						MaxInt = 12.0f;
					}
					else
					{
						LightLoc = BuildingBlenderToActor(M2A, 5.10, -2.30, 2.15);
						MaxInt = 14.0f;
					}
					Light->SetRelativeLocation(LightLoc);
					Light->SetIntensity(MaxInt * State.SmoothedCharge * Flicker);
					Light->SetVisibility(true, false);
				}
				else
				{
					Light->SetVisibility(false, false);
					Light->SetIntensity(0.0f);
				}
			}
			break;
		}

		case EBuildingVfxKind::TheKeepBrazier:
		{
			const AFGBuildableTradingPost* TradingPost = Cast<AFGBuildableTradingPost>(Owner);
			const int32 HubLevel = TradingPost ? TradingPost->GetTradingPostLevel() : 0;
			const bool bHubComplete = TradingPost && TradingPost->IsTradingPostComplete();
			const bool bLampsBuilt = bHubComplete || HubLevel >= 5;
			const bool bBrazierBuilt = bHubComplete || HubLevel >= 6;
			const float T = State.TimeSec + State.SeedPhase;

			// 1. 4x High-Poly clear-glass Courtyard Lamp Posts + dancing flames + warm firelight (Stage 5+)
			struct FLampCornerSpec
			{
				double Bx, By, Bz;
				float Scale;
				float UeYawDeg;
			};
			static const FLampCornerSpec kCorners[4] = {
				{ -5.45, -12.20, 1.06, 0.86f,  -45.0f }, // SW
				{ +4.85, -12.20, 1.06, 0.86f, -135.0f }, // SE
				{ -5.45,  -3.05, 0.36, 1.00f,  +45.0f }, // NW
				{ +4.85,  -3.05, 0.36, 1.00f, +135.0f }, // NE
			};
			for (int32 k = 0; k < 4; ++k)
			{
				UStaticMeshComponent* LampComp = State.LampPosts[k].Get();
				UStaticMeshComponent* FlameComp = State.LampFlames[k].Get();
				UPointLightComponent* LightComp = State.LampLights[k].Get();
				if (bLampsBuilt)
				{
					const FLampCornerSpec& C = kCorners[k];
					const float PhaseK = T + static_cast<float>(k) * 1.57f;
					const float LampFlicker = 0.86f
						+ 0.09f * FMath::Sin(8.3f * PhaseK)
						+ 0.05f * FMath::Sin(19.1f * PhaseK + 0.7f);
					if (IsValid(LampComp))
					{
						const FVector PostLoc = BuildingBlenderToActor(M2A, C.Bx, C.By, C.Bz);
						const FQuat PostRot = BaseQ * FRotator(0.0f, C.UeYawDeg, 0.0f).Quaternion();
						LampComp->SetRelativeLocationAndRotation(PostLoc, PostRot);
						LampComp->SetRelativeScale3D(FVector(C.Scale));
						LampComp->SetVisibility(true, false);
					}
					if (IsValid(FlameComp))
					{
						// Lantern glass wick cup sits at exact local (+66.9, -0.43, +231.0) cm
						const float FXY = 0.54f + 0.05f * FMath::Sin(9.5f * PhaseK);
						const float FZ = 0.68f + 0.11f * FMath::Sin(13.8f * PhaseK + 0.4f);
						const FRotator FRot(
							3.5f * FMath::Sin(7.2f * PhaseK),
							FMath::Fmod(PhaseK * 32.0f, 360.0f),
							3.0f * FMath::Cos(6.8f * PhaseK));
						FlameComp->SetRelativeLocationAndRotation(FVector(66.9f, -0.43f, 231.0f), FRot);
						FlameComp->SetRelativeScale3D(FVector(FXY, FXY, FZ));
						FlameComp->SetVisibility(true, false);
					}
					if (IsValid(LightComp))
					{
						LightComp->SetRelativeLocation(FVector(66.9f, -0.43f, 243.0f));
						LightComp->SetIntensity(7.8f * LampFlicker);
						LightComp->SetVisibility(true, false);
					}
				}
				else
				{
					if (IsValid(LampComp)) { LampComp->SetVisibility(false, false); }
					if (IsValid(FlameComp)) { FlameComp->SetVisibility(false, false); }
					if (IsValid(LightComp)) { LightComp->SetVisibility(false, false); LightComp->SetIntensity(0.0f); }
				}
			}

			// 2. Central Courtyard Brazier roaring fire, rising smoke, & flickering firelight (Stage 6+)
			if (!bBrazierBuilt)
			{
				if (UStaticMeshComponent* H = State.HaloA.Get(); IsValid(H)) { H->SetVisibility(false, false); }
				if (UPointLightComponent* L = State.GlowLight.Get(); IsValid(L)) { L->SetVisibility(false, false); L->SetIntensity(0.0f); }
				if (UNiagaraComponent* N = State.NiagaraA.Get(); IsValid(N)) { N->SetVisibility(false, false); if (N->IsActive()) { N->Deactivate(); } }
				if (UNiagaraComponent* N = State.NiagaraB.Get(); IsValid(N)) { N->SetVisibility(false, false); if (N->IsActive()) { N->Deactivate(); } }
				break;
			}

			const float Flicker = 0.80f
				+ 0.12f * FMath::Sin(9.7f * T)
				+ 0.08f * FMath::Sin(21.3f * T + 1.1f);

			const FVector CoalPt = BuildingBlenderToActor(M2A, 0.0, -10.35, 2.02);
			const FVector FirePt = BuildingBlenderToActor(M2A, 0.0, -10.35, 2.08);
			const FVector SmokePt = BuildingBlenderToActor(M2A, 0.0, -10.35, 2.52);
			const FVector LightPt = BuildingBlenderToActor(M2A, 0.0, -10.35, 2.95);

			if (UStaticMeshComponent* FlameMesh = State.HaloA.Get(); IsValid(FlameMesh))
			{
				const float ScaleXY = 2.15f + 0.16f * FMath::Sin(8.4f * T + 0.5f);
				const float ScaleZ = 1.75f + 0.24f * FMath::Sin(12.6f * T);
				const FQuat SwirlQ = BaseQ * FRotator(0.0f, FMath::Fmod(T * 28.0f, 360.0f), 0.0f).Quaternion();
				FlameMesh->SetRelativeLocationAndRotation(CoalPt, SwirlQ);
				FlameMesh->SetRelativeScale3D(FVector(ScaleXY, ScaleXY, ScaleZ));
				FlameMesh->SetVisibility(true, false);
			}

			if (UNiagaraComponent* FireNC = State.NiagaraA.Get(); IsValid(FireNC))
			{
				FireNC->SetRelativeLocationAndRotation(FirePt, BaseQ);
				FireNC->SetRelativeScale3D(FVector(0.68f, 0.68f, 0.78f));
				FireNC->SetVisibility(true, false);
				if (!FireNC->IsActive())
				{
					FireNC->Activate(false);
				}
			}

			if (UNiagaraComponent* SmokeNC = State.NiagaraB.Get(); IsValid(SmokeNC))
			{
				SmokeNC->SetRelativeLocationAndRotation(SmokePt, BaseQ);
				SmokeNC->SetRelativeScale3D(FVector(0.85f, 0.85f, 0.95f));
				SmokeNC->SetVisibility(true, false);
				if (!SmokeNC->IsActive())
				{
					SmokeNC->Activate(false);
				}
			}

			if (UPointLightComponent* Light = State.GlowLight.Get(); IsValid(Light))
			{
				Light->SetRelativeLocation(LightPt);
				Light->SetIntensity(18.5f * Flicker);
				Light->SetVisibility(true, false);
			}
			break;
		}
		}
	}
}

bool TickVisualAnimations(float DeltaTime)
{
	if (!IsInGameThread() || IsRunningDedicatedServer())
	{
		return true;
	}

	const float Dt = FMath::Clamp(DeltaTime, 0.0f, 0.1f);
	if (Dt <= 0.0f)
	{
		return true;
	}

	for (int32 i = GAnimatedAttachments.Num() - 1; i >= 0; --i)
	{
		FFantisAnimatedAttachment& Entry = GAnimatedAttachments[i];
		AActor* Owner = Entry.Owner.Get();
		UStaticMeshComponent* Comp = Entry.Comp.Get();
		if (!IsValid(Owner) || !IsValid(Comp) || !Comp->IsRegistered() || !IsValid(Owner->GetWorld()))
		{
			GAnimatedAttachments.RemoveAtSwap(i);
			continue;
		}

		Entry.PhaseSec += Dt;
		FVector NewLoc = Entry.BaseLocation;
		FRotator NewRot = FRotator::ZeroRotator;
		bool bComposeInBaseSpace = false;

		switch (Entry.Kind)
		{
		case EAnimatedVisualKind::SpireP2Halo:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 9.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;

		case EAnimatedVisualKind::SpireP3Buttresses:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 4.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 55.0f * FMath::Sin(0.65f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3AstroOuter:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 14.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 8.0f * FMath::Sin(0.45f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3AstroInner:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 24.0f * Dt + 360.0f, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Roll = 12.0f * FMath::Cos(0.70f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP3Beacons:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 18.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 25.0f * FMath::Sin(1.10f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::GrandAssemblerCams:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 110.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::DeepCoreDrillBit:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 240.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 18.0f * Entry.SpeedBlend * FMath::Sin(3.2f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::AetherCapacitorRotor:
		{
			const AFGBuildablePowerStorage* Storage = Cast<AFGBuildablePowerStorage>(Owner);
			float TargetBlend = 0.25f;
			if (Storage)
			{
				const EBatteryStatus Status = Storage->GetBatteryStatus();
				if (Status == EBatteryStatus::BS_PowerIn
					|| Status == EBatteryStatus::BS_PowerOut
					|| Storage->GetPowerStorePercent() > 0.01f)
				{
					TargetBlend = 1.0f;
				}
			}
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 110.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::ScryingSpireCrown:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 16.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;

		case EAnimatedVisualKind::PowerAugmenterCore:
		{
			auto TryMeasurePowerAugmenterVfxLocalZ = [](const AActor* AugmenterOwner, double& OutLocalZ) -> bool
			{
				if (!IsValid(AugmenterOwner) || !AugmenterOwner->GetClass())
				{
					return false;
				}
				static const FName kVfxPropNames[] = {
					FName(TEXT("m_VFX_ProductionMiddle")),
					FName(TEXT("mVFX_SummerSloop_Power")),
					FName(TEXT("mVFX_AlienPower_Middle_Production_Fluttering")),
				};
				for (const FName PropName : kVfxPropNames)
				{
					const FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(AugmenterOwner->GetClass(), PropName);
					if (!ObjProp)
					{
						continue;
					}
					const USceneComponent* VfxComp = Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(AugmenterOwner));
					if (!IsValid(VfxComp) || !VfxComp->IsRegistered() || !VfxComp->IsActive() || !VfxComp->IsVisible())
					{
						continue;
					}
					const FVector LocalVfx = AugmenterOwner->GetActorTransform().InverseTransformPosition(VfxComp->GetComponentLocation());
					if (LocalVfx.Z >= 850.0 && LocalVfx.Z <= 1450.0
						&& FMath::Abs(LocalVfx.X) < 250.0
						&& FMath::Abs(LocalVfx.Y) < 250.0)
					{
						OutLocalZ = LocalVfx.Z;
						return true;
					}
				}
				return false;
			};

			double MeasuredVfxZ = 0.0;
			const bool bLiveTracked = TryMeasurePowerAugmenterVfxLocalZ(Owner, MeasuredVfxZ);
			double TargetZ = 1130.0;
			if (bLiveTracked)
			{
				TargetZ = MeasuredVfxZ;
			}
			else if (const AFGBuildablePowerBooster* Booster = Cast<AFGBuildablePowerBooster>(Owner))
			{
				TargetZ = Booster->HasFuel() ? 1230.0 : 1130.0;
			}
			Entry.BaseLocation.Z = FMath::FInterpTo(Entry.BaseLocation.Z, TargetZ, static_cast<double>(Dt), 4.0);
			NewLoc = Entry.BaseLocation;
			if (!bLiveTracked)
			{
				NewLoc.Z += 10.0f * FMath::Sin(1.35f * Entry.PhaseSec);
			}
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 32.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 8.0f * FMath::Sin(0.8f * Entry.PhaseSec);
			NewRot.Roll = 10.0f * FMath::Cos(0.95f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::SpireP4Islands:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 3.5f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 65.0f * FMath::Sin(0.55f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP4Halo:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 18.0f * Dt + 360.0f, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 9.0f * FMath::Sin(0.42f * Entry.PhaseSec);
			NewRot.Roll = 11.0f * FMath::Cos(0.60f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::CalcinatorAgitator:
		{
			SuppressBlenderLiquidAndVfx(Owner);
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 150.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::ManaCoreRing:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.25f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 56.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 6.0f * Entry.SpeedBlend * FMath::Sin(0.75f * Entry.PhaseSec);
			NewLoc.Z += 24.0f * Entry.SpeedBlend * FMath::Sin(1.1f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::DeepBoreMk3Bit:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 280.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 22.0f * Entry.SpeedBlend * FMath::Sin(3.6f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::MonolithRing:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const bool bProducing = Factory && Factory->IsProducing();
			const float ProdProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;
			// Ramp astrolabe spin smoothly from idle (28 deg/s) up to high-energy climax (440 deg/s)
			const float TargetBlend = bProducing
				? FMath::Lerp(0.95f, 4.60f, FMath::Pow(ProdProgress, 1.25f))
				: ((Factory && Factory->HasPower()) ? 0.30f : 0.05f);
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 95.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			const float WobbleAmp = FMath::Clamp(Entry.SpeedBlend, 0.15f, 2.2f);
			NewRot.Roll = 8.0f * WobbleAmp * FMath::Cos((0.85f + 0.55f * ProdProgress) * Entry.PhaseSec);
			NewRot.Pitch = 5.5f * WobbleAmp * FMath::Sin((0.70f + 0.45f * ProdProgress) * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::WaterWheelPumpWheel:
		{
			SuppressWaterPumpFloatingVfx(Owner);
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 48.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::CelestialAltarAstrolabe:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const bool bProducing = Factory && Factory->IsProducing();
			const float ProdProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;
			const float TargetBlend = bProducing
				? FMath::Lerp(1.0f, 2.75f, FMath::Pow(ProdProgress, 1.15f))
				: ((Factory && Factory->HasPower()) ? 0.30f : 0.12f);
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.4f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 56.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			const float Wob = FMath::Clamp(Entry.SpeedBlend, 0.2f, 2.0f);
			NewRot.Pitch = 7.5f * Wob * FMath::Sin(0.85f * Entry.PhaseSec);
			NewRot.Roll = 6.5f * Wob * FMath::Cos(0.70f * Entry.PhaseSec);
			NewLoc.Z += 18.0f * FMath::Min(Entry.SpeedBlend, 1.4f) * FMath::Sin(1.15f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::SingularityForgeNebulaCore:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const bool bProducing = Factory && Factory->IsProducing();
			const float ProdProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;
			const float TargetBlend = bProducing
				? FMath::Lerp(1.0f, 3.10f, FMath::Pow(ProdProgress, 1.2f))
				: ((Factory && Factory->HasPower()) ? 0.32f : 0.15f);
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.4f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 68.0f * Entry.SpeedBlend * Dt + 360.0f, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			const float Wob = FMath::Clamp(Entry.SpeedBlend, 0.2f, 2.1f);
			NewRot.Pitch = 10.5f * Wob * FMath::Sin(0.95f * Entry.PhaseSec);
			NewRot.Roll = 9.5f * Wob * FMath::Cos(0.80f * Entry.PhaseSec);
			NewLoc.Z += 26.0f * FMath::Min(Entry.SpeedBlend, 1.45f) * FMath::Sin(1.05f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::SingularityForgeRings:
		{
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const bool bProducing = Factory && Factory->IsProducing();
			const float ProdProgress = bProducing ? FMath::Clamp(Factory->GetProductionProgress(), 0.0f, 1.0f) : 0.0f;
			const float TargetBlend = bProducing
				? FMath::Lerp(1.0f, 3.25f, FMath::Pow(ProdProgress, 1.2f))
				: ((Factory && Factory->HasPower()) ? 0.28f : 0.12f);
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 92.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			const float Wob = FMath::Clamp(Entry.SpeedBlend, 0.2f, 2.0f);
			NewRot.Pitch = 14.0f * Wob * FMath::Sin(0.90f * Entry.PhaseSec);
			NewRot.Roll = 12.0f * Wob * FMath::Cos(1.10f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::AstralGateHalo:
		{
			const AFGBuildablePortalBase* Portal = Cast<AFGBuildablePortalBase>(Owner);
			float TargetBlend = 0.25f;
			if (Portal)
			{
				if (Portal->IsPortalTraversable())
				{
					TargetBlend = 2.6f;
				}
				else if (Portal->GetLinkedPortal() != nullptr)
				{
					TargetBlend = 1.0f;
				}
			}
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 54.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::LocomotiveAetherCore:
		{
			const float SpeedCms = Owner->GetVelocity().Size();
			const float TargetBlend = FMath::Clamp(0.45f + SpeedCms / 1200.0f, 0.45f, 3.0f);
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 72.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			NewRot.Pitch = 10.0f * FMath::Sin(1.3f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::SpireP5Sanctuaries:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 3.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 80.0f * FMath::Sin(0.48f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP5Crown:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 16.0f * Dt + 360.0f, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewRot.Pitch = 8.0f * FMath::Sin(0.40f * Entry.PhaseSec);
			NewRot.Roll = 10.0f * FMath::Cos(0.55f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::SpireP5Aurora:
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 11.0f * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z += 110.0f * FMath::Sin(0.45f * Entry.PhaseSec);
			break;

		case EAnimatedVisualKind::LeyWellResonatorPlunger:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			const float Seed = FMath::Abs(FMath::Fmod(Owner->GetActorLocation().X * 0.0017f + Owner->GetActorLocation().Y * 0.0023f, 6.283185f));
			const float U = FMath::Fmod(static_cast<float>(Owner->GetWorld()->GetTimeSeconds()) + FMath::Fmod(Seed, 3.2f), 3.2f) / 3.2f;
			float LiftCm = 0.0f;
			bool bCharging = false;
			EvalLeyWellThumperStroke(U, LiftCm, bCharging);
			NewLoc.Z = LiftCm * Entry.SpeedBlend;
			break;
		}

		case EAnimatedVisualKind::LeyLineExtractorBeam:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			NewRot.Roll = 10.5f * Entry.SpeedBlend * FMath::Sin(2.65f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::LeyLineExtractorRod:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			const float RollDeg = 10.5f * Entry.SpeedBlend * FMath::Sin(2.65f * Entry.PhaseSec);
			NewLoc.Z = FRotator(0.0f, 0.0f, RollDeg).RotateVector(FVector(0.0, 110.0, 0.0)).Z;
			break;
		}

		case EAnimatedVisualKind::LeyLineExtractorPitman:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			const float RollDeg = 10.5f * Entry.SpeedBlend * FMath::Sin(2.65f * Entry.PhaseSec);
			NewLoc.Z = FRotator(0.0f, 0.0f, RollDeg).RotateVector(FVector(0.0, -260.0, 0.0)).Z;
			break;
		}

		case EAnimatedVisualKind::LeyLineExtractorFlywheels:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.5f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 151.83f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::AlchemicalBottlerCarousel:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			// Gentle 6-station indexing pulse so phials pause briefly under the filler spouts
			const float Cadence = 0.65f + 0.35f * FMath::Sin(6.0f * FMath::DegreesToRadians(Entry.AngleDeg));
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 52.0f * Cadence * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::AetherCombustionEngineFlywheels:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.2f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 260.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::GeothermalVentTapFlywheels:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const float GeyserWave = 0.5f + 0.5f * FMath::Sin(0.418879f * Entry.PhaseSec);
			const float SpinRate = FMath::Lerp(95.0f, 255.0f, GeyserWave);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + SpinRate * Dt, 360.0f);
			NewRot.Pitch = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::BrassFoundryBellows:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			const float Pump = 0.5f - 0.5f * FMath::Cos(3.2f * Entry.PhaseSec);
			NewRot.Pitch = -11.5f * Entry.SpeedBlend * Pump;
			break;
		}

		case EAnimatedVisualKind::CobbleGearMasonTopWheel:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 140.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::CobbleGearMasonFlywheel:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 195.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::CobbleGearMasonGearBig:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg - 115.0f * Entry.SpeedBlend * Dt + 360.0f, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::CobbleGearMasonPressRam:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			// Stamping press ram: smooth lift, crisp stamp down
			const float Wave = FMath::Sin(2.8f * Entry.PhaseSec);
			NewLoc.Z = Entry.SpeedBlend * (-10.0f + 36.0f * Wave);
			break;
		}

		case EAnimatedVisualKind::TimberSawmillFlywheel:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 210.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}

		case EAnimatedVisualKind::TimberSawmillPressRam:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.2f);
			const float Wave = FMath::Sin(3.4f * Entry.PhaseSec);
			NewLoc.Z = Entry.SpeedBlend * (-4.0f + 26.0f * Wave);
			break;
		}

		case EAnimatedVisualKind::TimberAugerMk1Bit:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 3.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + 230.0f * Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Yaw = Entry.AngleDeg;
			NewLoc.Z = 18.0f * Entry.SpeedBlend * FMath::Sin(3.2f * Entry.PhaseSec);
			break;
		}

		case EAnimatedVisualKind::StoneBloomeryBellows:
		{
			bComposeInBaseSpace = true;
			NewLoc = FVector::ZeroVector;
			const AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner);
			const float TargetBlend = (Factory && Factory->IsProducing()) ? 1.0f : 0.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetBlend, Dt, 2.8f);
			const float Pump = 0.5f - 0.5f * FMath::Cos(3.4f * Entry.PhaseSec);
			NewRot.Pitch = 10.5f * Entry.SpeedBlend * Pump;
			break;
		}

		case EAnimatedVisualKind::AutomatonWindupKey:
		{
			if (AFGWheeledVehicle* Veh = Cast<AFGWheeledVehicle>(Owner))
			{
				if (AFGWheeledVehicleIdentifier* Ident = Veh->GetVehicleIdentifier())
				{
					const FString CurIdentName = Ident->GetVehicleName().ToString();
					if (CurIdentName.IsEmpty() || CurIdentName.Contains(TEXT("Factory Cart"), ESearchCase::IgnoreCase))
					{
						const FString VehCls = Veh->GetClass()->GetName();
						const bool bIsMedieval = VehCls.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);
						const bool bIsGold = !bIsMedieval && VehCls.Contains(TEXT("Gold"), ESearchCase::IgnoreCase);
						const FText FantasyName = FText::FromString(
							bIsMedieval
								? TEXT("Ironclad Knight Automaton")
								: (bIsGold ? TEXT("Gilded Clockwork Automaton") : TEXT("Clockwork Automaton")));
						Ident->SetVehicleName(FantasyName);
						Ident->UpdateRepresentation_Local();
					}
				}
			}
			const float SpeedCms = Owner->GetVelocity().Size();
			const float TargetDegPerSec = 36.0f + FMath::Clamp(SpeedCms / 650.0f, 0.0f, 1.0f) * 384.0f;
			Entry.SpeedBlend = FMath::FInterpTo(Entry.SpeedBlend, TargetDegPerSec, Dt, 5.0f);
			Entry.AngleDeg = FMath::Fmod(Entry.AngleDeg + Entry.SpeedBlend * Dt, 360.0f);
			NewRot.Roll = Entry.AngleDeg;
			break;
		}
		}

		if (bComposeInBaseSpace)
		{
			NewLoc = Entry.BaseLocation + Entry.BaseRotation.RotateVector(NewLoc);
			NewRot = (Entry.BaseRotation.Quaternion() * NewRot.Quaternion()).Rotator();
		}

		Comp->SetRelativeLocationAndRotation(NewLoc, NewRot, false, nullptr, ETeleportType::None);
	}

	for (int32 i = GActiveResourceSinks.Num() - 1; i >= 0; --i)
	{
		AActor* SinkActor = GActiveResourceSinks[i].Get();
		if (!IsValid(SinkActor) || !IsValid(SinkActor->GetWorld()) || SinkActor->IsActorBeingDestroyed())
		{
			GActiveResourceSinks.RemoveAtSwap(i);
			continue;
		}
		SuppressResourceSinkDebrisVfx(SinkActor);
	}

	for (int32 i = GTrackedRailroadStations.Num() - 1; i >= 0; --i)
	{
		AActor* StationActor = GTrackedRailroadStations[i].Get();
		if (!IsValid(StationActor) || !IsValid(StationActor->GetWorld()) || StationActor->IsActorBeingDestroyed())
		{
			GTrackedRailroadStations.RemoveAtSwap(i);
			continue;
		}
		SyncGrandTerminalSignRenderers(StationActor);
	}

	for (int32 i = GTrackedObjectScanners.Num() - 1; i >= 0; --i)
	{
		AFGObjectScanner* Scanner = GTrackedObjectScanners[i].Get();
		if (!IsValid(Scanner) || !IsValid(Scanner->GetWorld()) || Scanner->IsActorBeingDestroyed())
		{
			GTrackedObjectScanners.RemoveAtSwap(i);
			continue;
		}
		SyncSingleObjectScanner(Scanner, true);
	}

	for (int32 i = GTrackedResourceScanners.Num() - 1; i >= 0; --i)
	{
		AFGResourceScanner* ResourceScanner = GTrackedResourceScanners[i].Get();
		if (!IsValid(ResourceScanner) || !IsValid(ResourceScanner->GetWorld()) || ResourceScanner->IsActorBeingDestroyed())
		{
			GTrackedResourceScanners.RemoveAtSwap(i);
			continue;
		}
		SyncSingleResourceScanner(ResourceScanner);
	}

	for (int32 i = GTrackedPlayerCharacters.Num() - 1; i >= 0; --i)
	{
		AFGCharacterPlayer* Player = GTrackedPlayerCharacters[i].Get();
		if (!IsValid(Player) || !IsValid(Player->GetWorld()) || Player->IsActorBeingDestroyed())
		{
			GTrackedPlayerCharacters.RemoveAtSwap(i);
			continue;
		}
		SyncSinglePlayerHands(Player);
	}

	for (int32 i = GTrackedHoverPacks.Num() - 1; i >= 0; --i)
	{
		AFGHoverPack* HoverPack = GTrackedHoverPacks[i].Get();
		if (!IsValid(HoverPack) || !IsValid(HoverPack->GetWorld()) || HoverPack->IsActorBeingDestroyed())
		{
			GTrackedHoverPacks.RemoveAtSwap(i);
			continue;
		}
		SyncSingleHoverPack1P(HoverPack);
	}

	for (int32 i = GTrackedBoomBoxPlayers.Num() - 1; i >= 0; --i)
	{
		AFGBoomBoxPlayer* BoomBoxPlayer = GTrackedBoomBoxPlayers[i].Get();
		if (!IsValid(BoomBoxPlayer) || !IsValid(BoomBoxPlayer->GetWorld()) || BoomBoxPlayer->IsActorBeingDestroyed())
		{
			GTrackedBoomBoxPlayers.RemoveAtSwap(i);
			continue;
		}
		FFantisVisualPatcher::SyncSingleBoomBoxPlayer(BoomBoxPlayer);
	}

	for (int32 i = GTrackedNobeliskWeapons.Num() - 1; i >= 0; --i)
	{
		AFGWeapon* Weapon = GTrackedNobeliskWeapons[i].Get();
		if (!IsValid(Weapon) || !IsValid(Weapon->GetWorld()) || Weapon->IsActorBeingDestroyed())
		{
			GTrackedNobeliskWeapons.RemoveAtSwap(i);
			continue;
		}
		FFantisVisualPatcher::SyncSingleNobeliskWeapon(Weapon);
	}

	for (int32 i = GTrackedArcaneArquebusWeapons.Num() - 1; i >= 0; --i)
	{
		AFGWeapon* Weapon = GTrackedArcaneArquebusWeapons[i].Get();
		if (!IsValid(Weapon) || !IsValid(Weapon->GetWorld()) || Weapon->IsActorBeingDestroyed())
		{
			GTrackedArcaneArquebusWeapons.RemoveAtSwap(i);
			continue;
		}
		SyncSingleArcaneArquebus(Weapon);
	}

	TickSpellVfx(Dt);
	TickSkyRuneAnimations(Dt);
	TickBifrostSequences(Dt);
	TickMonolithElectricShows(Dt);
	TickBuildingVfxShows(Dt);
	TickSkyDragonFireShows(Dt);
	TickTemporalLeechField();
	TickWindmillRangeSpheres();
	TickFluidVisuals(DeltaTime);
	return true;
}

void EnsureVisualAnimTickerStarted()
{
	if (!IsRunningDedicatedServer() && !GAnimTickerHandle.IsValid())
	{
		GAnimTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			TEXT("FF_VisualAnim"),
			0.0f,
			[](float DeltaTime) -> bool
			{
				return TickVisualAnimations(DeltaTime);
			});
	}
}

void SuppressBlenderLiquidAndVfx(AActor* Owner)
{
	if (!IsValid(Owner) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}

	static const TCHAR* kBlenderVfxProps[] = { TEXT("mLiquidMesh"), TEXT("mFluidParticles_01"), TEXT("mSplash_VFX") };
	UClass* OwnerClass = Owner->GetClass();
	for (const TCHAR* PropName : kBlenderVfxProps)
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(OwnerClass, PropName))
		{
			if (USceneComponent* Comp = Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(Owner)))
			{
				if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Comp))
				{
					if (SMC->GetStaticMesh() != nullptr || SMC->IsVisible() || !SMC->bHiddenInGame)
					{
						if (SMC->Mobility != EComponentMobility::Movable)
						{
							SMC->SetMobility(EComponentMobility::Movable);
						}
						SMC->SetStaticMesh(nullptr);
						HideMeshRenderPassOnly(SMC);
						SMC->SetRelativeScale3D(FVector::ZeroVector);
						SMC->Deactivate();
					}
				}
				else if (Comp->IsActive() || Comp->IsVisible() || !Comp->bHiddenInGame)
				{
					Comp->Deactivate();
					Comp->SetVisibility(false, true);
					Comp->SetHiddenInGame(true, true);
					Comp->SetRelativeScale3D(FVector::ZeroVector);
				}
			}
		}
	}

	TArray<UStaticMeshComponent*> StaticComps;
	Owner->GetComponents<UStaticMeshComponent>(StaticComps);
	for (UStaticMeshComponent* SMC : StaticComps)
	{
		if (!IsValid(SMC) || SMC->GetName().StartsWith(TEXT("FF_")))
		{
			continue;
		}
		UStaticMesh* SM = SMC->GetStaticMesh();
		const FString CompName = SMC->GetName();
		const FString MeshName = IsValid(SM) ? SM->GetName() : FString();
		const bool bMatchesMesh = !MeshName.IsEmpty()
			&& !MeshName.StartsWith(TEXT("SM_FF_"))
			&& (MeshName.Contains(TEXT("Blender")) || MeshName.Contains(TEXT("Liquid")) || MeshName.Contains(TEXT("Mixer")));
		const bool bMatchesComp = CompName.Contains(TEXT("Liquid")) || CompName.Contains(TEXT("Mixer"));
		if ((bMatchesMesh || bMatchesComp) && (IsValid(SM) || SMC->IsVisible() || !SMC->bHiddenInGame))
		{
			if (SMC->Mobility != EComponentMobility::Movable)
			{
				SMC->SetMobility(EComponentMobility::Movable);
			}
			SMC->SetStaticMesh(nullptr);
			HideMeshRenderPassOnly(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			SMC->Deactivate();
		}
	}
}

void SuppressWaterPumpFloatingVfx(AActor* Owner)
{
	if (!IsValid(Owner) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}

	auto ShouldSkipFx = [](const FString& Candidate) -> bool
	{
		return Candidate.Contains(TEXT("Alien"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Somersloop"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase);
	};

	TArray<UFXSystemComponent*> FxComps;
	Owner->GetComponents<UFXSystemComponent>(FxComps);
	for (UFXSystemComponent* Comp : FxComps)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		const FString CompName = Comp->GetName();
		if (CompName.StartsWith(TEXT("FF_")))
		{
			continue;
		}
		const UFXSystemAsset* FxAsset = Comp->GetFXSystemAsset();
		const FString AssetName = IsValid(FxAsset) ? FxAsset->GetName() : FString();
		if (ShouldSkipFx(CompName) || ShouldSkipFx(AssetName))
		{
			continue;
		}
		if (Comp->IsActive() || Comp->IsVisible() || !Comp->bHiddenInGame || !Comp->GetRelativeScale3D().IsNearlyZero(0.001f))
		{
			Comp->SetAutoActivate(false);
			Comp->DeactivateImmediate();
			Comp->Deactivate();
			Comp->SetVisibility(false, true);
			Comp->SetHiddenInGame(true, true);
			Comp->SetRelativeScale3D(FVector::ZeroVector);
		}
	}
}

void SuppressResourceSinkDebrisVfx(AActor* Owner)
{
	if (!IsValid(Owner) || IsRunningDedicatedServer() || Owner->IsTemplate())
	{
		return;
	}

	auto ShouldSkipFx = [](const FString& Candidate) -> bool
	{
		return Candidate.Contains(TEXT("Alien"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Somersloop"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase);
	};

	TArray<UFXSystemComponent*> FxComps;
	Owner->GetComponents<UFXSystemComponent>(FxComps);
	for (UFXSystemComponent* Comp : FxComps)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		const FString CompName = Comp->GetName();
		if (CompName.StartsWith(TEXT("FF_")))
		{
			continue;
		}
		const UFXSystemAsset* FxAsset = Comp->GetFXSystemAsset();
		const FString AssetName = IsValid(FxAsset) ? FxAsset->GetName() : FString();
		if (ShouldSkipFx(CompName) || ShouldSkipFx(AssetName))
		{
			continue;
		}
		if (Comp->IsActive() || Comp->IsVisible() || !Comp->bHiddenInGame || !Comp->GetRelativeScale3D().IsNearlyZero(0.001f))
		{
			Comp->SetAutoActivate(false);
			Comp->DeactivateImmediate();
			Comp->Deactivate();
			Comp->SetVisibility(false, true);
			Comp->SetHiddenInGame(true, true);
			Comp->SetRelativeScale3D(FVector::ZeroVector);
		}
	}

	auto MatchesDebrisMesh = [](const FString& Candidate) -> bool
	{
		return Candidate.Contains(TEXT("ResourceSink_VFX"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("VFX"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Debris"), ESearchCase::IgnoreCase)
			|| Candidate.Contains(TEXT("Grinder"), ESearchCase::IgnoreCase);
	};

	TArray<UStaticMeshComponent*> MeshComps;
	Owner->GetComponents<UStaticMeshComponent>(MeshComps);
	for (UStaticMeshComponent* SMC : MeshComps)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const FString CompName = SMC->GetName();
		if (CompName.StartsWith(TEXT("FF_")) || CompName.Equals(TEXT("MainMeshInst"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		const UStaticMesh* StaticMesh = SMC->GetStaticMesh();
		const FString MeshName = IsValid(StaticMesh) ? StaticMesh->GetName() : FString();
		if (MeshName.StartsWith(TEXT("SM_FF_")))
		{
			continue;
		}
		if (!MatchesDebrisMesh(CompName) && !MatchesDebrisMesh(MeshName))
		{
			continue;
		}
		if (StaticMesh != nullptr || SMC->IsVisible() || !SMC->bHiddenInGame || !SMC->GetRelativeScale3D().IsNearlyZero(0.001f) || SMC->IsActive())
		{
			SMC->SetStaticMesh(nullptr);
			HideMeshRenderPassOnly(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			SMC->Deactivate();
		}
	}
}

UStaticMeshComponent* AttachOrRefreshVehicleStaticPart(
	AActor* OwnerActor,
	USceneComponent* ParentComp,
	const FName SocketName,
	const FName PartTag,
	UStaticMesh* MeshAsset)
{
	if (!IsValid(OwnerActor) || !IsValid(ParentComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}

	const FString TagPrefix = PartTag.ToString();
	UStaticMeshComponent* PartSMC = nullptr;
	for (USceneComponent* Child : ParentComp->GetAttachChildren())
	{
		if (UStaticMeshComponent* Candidate = Cast<UStaticMeshComponent>(Child))
		{
			if (Candidate->ComponentTags.Contains(PartTag) || Candidate->GetName().StartsWith(TagPrefix))
			{
				PartSMC = Candidate;
				break;
			}
		}
	}

	if (!IsValid(PartSMC))
	{
		const FName CompName = MakeUniqueObjectName(OwnerActor, UStaticMeshComponent::StaticClass(), PartTag);
		PartSMC = NewObject<UStaticMeshComponent>(OwnerActor, CompName);
		if (!IsValid(PartSMC))
		{
			return nullptr;
		}
		PartSMC->ComponentTags.AddUnique(PartTag);
		PartSMC->SetStaticMesh(MeshAsset);
		PartSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PartSMC->SetGenerateOverlapEvents(false);
		PartSMC->SetupAttachment(ParentComp, SocketName);
		PartSMC->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		PartSMC->SetRelativeScale3D(FVector::OneVector);
		PartSMC->RegisterComponent();
	}
	else
	{
		if (PartSMC->GetStaticMesh() != MeshAsset)
		{
			PartSMC->SetStaticMesh(MeshAsset);
		}
		PartSMC->SetVisibility(true, false);
		PartSMC->SetHiddenInGame(false, false);
	}
	return PartSMC;
}

FTransform ComputeBoneRefComponentTransform(const USkeletalMesh* SkelMesh, const FName BoneName)
{
	if (!IsValid(SkelMesh) || BoneName.IsNone())
	{
		return FTransform::Identity;
	}
	const FReferenceSkeleton& RefSkel = SkelMesh->GetRefSkeleton();
	int32 BoneIdx = RefSkel.FindBoneIndex(BoneName);
	if (BoneIdx == INDEX_NONE)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Ref bone '%s' not found on skeletal mesh '%s'."), *BoneName.ToString(), *SkelMesh->GetName());
		return FTransform::Identity;
	}
	const TArray<FTransform>& RefPoses = RefSkel.GetRefBonePose();
	FTransform CompTransform = FTransform::Identity;
	while (BoneIdx != INDEX_NONE && RefPoses.IsValidIndex(BoneIdx))
	{
		CompTransform = CompTransform * RefPoses[BoneIdx];
		BoneIdx = RefSkel.GetParentIndex(BoneIdx);
	}
	return CompTransform;
}

UStaticMeshComponent* AttachPartToRefBoneSpace(
	AActor* OwnerActor,
	USkeletalMeshComponent* SkelComp,
	const FName BoneName,
	const FName PartTag,
	UStaticMesh* MeshAsset)
{
	if (!IsValid(OwnerActor) || !IsValid(SkelComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}
	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	const FTransform RelTransform = ComputeBoneRefComponentTransform(SkelAsset, BoneName).Inverse();
	UStaticMeshComponent* PartSMC = AttachOrRefreshVehicleStaticPart(
		OwnerActor,
		SkelComp,
		BoneName,
		PartTag,
		MeshAsset);
	if (IsValid(PartSMC))
	{
		PartSMC->SetRelativeTransform(RelTransform);
	}
	return PartSMC;
}

UStaticMeshComponent* ReplaceWeaponSkelWithStaticMesh(
	AActor* OwnerActor,
	USkeletalMeshComponent* SkelComp,
	const FName BoneName,
	const FName PartTag,
	UStaticMesh* MeshAsset,
	const bool bEnsureReplacementVisible)
{
	if (!IsValid(OwnerActor) || !IsValid(SkelComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}

	// Keep skeletal bone transforms ticking through montages while hiding vanilla render/depth passes.
	SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(SkelComp);

	const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
	UStaticMeshComponent* PartSMC = (IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(BoneName) != INDEX_NONE)
		? AttachPartToRefBoneSpace(OwnerActor, SkelComp, BoneName, PartTag, MeshAsset)
		: AttachOrRefreshVehicleStaticPart(OwnerActor, SkelComp, NAME_None, PartTag, MeshAsset);
	if (IsValid(PartSMC))
	{
		PartSMC->SetOnlyOwnerSee(SkelComp->bOnlyOwnerSee);
		PartSMC->SetOwnerNoSee(SkelComp->bOwnerNoSee);
		PartSMC->SetVisibility(bEnsureReplacementVisible, false);
		PartSMC->SetHiddenInGame(!bEnsureReplacementVisible, false);
	}
	return PartSMC;
}
#endif
} // namespace

const TArray<FFantisVisualOverride>& FFantisVisualPatcher::GetOverrides()
{
	static const TArray<FFantisVisualOverride> Overrides = []()
	{
		TArray<FFantisVisualOverride> Items = {
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_StoneBloomery"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C");
			O.PrimaryVanillaMeshName = TEXT("SmelterMk1_static");
			O.HideVanillaMeshNames = { TEXT("SM_VAT_Smelter_01") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery.SM_FF_StoneBloomery");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512");
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-125.0, -238.0, 245.0);
			O.bRelocateChimneyVfx = true;
			O.ChimneyVfxVatLocalLocation = FVector(0.0, 20.0, 820.0);
			O.ChimneyVfxActorLocation = FVector(0.0, -50.0, 825.0);
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_WoodRollerBeltMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Build_ConveyorBeltMk1.Build_ConveyorBeltMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Desc_ConveyorBeltMk1.Desc_ConveyorBeltMk1_C"),
			TEXT("SM_ConveyorBelt_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodRollerBelt_Mk1.SM_FF_WoodRollerBelt_Mk1"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_256.T_Icon_WoodRollerBelt_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodRollerBelt_Mk1_512.T_Icon_WoodRollerBelt_Mk1_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodConveyorPole_256.T_Icon_WoodConveyorPole_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodConveyorPole_512.T_Icon_WoodConveyorPole_512"),
			false,
			false,
			{
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_01.SM_FF_WoodConveyorPole_01"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_02.SM_FF_WoodConveyorPole_02"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_03.SM_FF_WoodConveyorPole_03"),
				TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodConveyorPole_04.SM_FF_WoodConveyorPole_04"),
			},
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberSawmill"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Desc_ConstructorMk1.Desc_ConstructorMk1_C");
			O.PrimaryVanillaMeshName = TEXT("ConstructorMk1_static");
			O.HideVanillaMeshNames = { TEXT("SM_VAT_Constructor_MK1") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSawmill.SM_FF_TimberSawmill");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSawmill_256.T_Icon_TimberSawmill_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSawmill_512.T_Icon_TimberSawmill_512");
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-225.0, -365.0, 455.0);
			O.bDisableVatVfx = true;
			O.bVerifyLadderOverlap = true;
			O.bOverrideLadderTransform = true;
			O.LadderRelativeLocation = FVector(265.0, 195.0, 310.0);
			O.LadderRelativeRotation = FRotator(0.0, 180.0, 0.0);
			O.LadderBoxExtent = FVector(50.0, 45.0, 265.0);
			return O;
		}(),
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_HearthBurner"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Desc_GeneratorBiomass_Automated.Desc_GeneratorBiomass_Automated_C");
			O.PrimaryVanillaMeshName = TEXT("GeneratorBiomass_static");
			O.HideVanillaMeshNames = { TEXT("SM_VA_GeneratorBiomass") };
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HearthBurner.SM_FF_HearthBurner");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HearthBurner_256.T_Icon_HearthBurner_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HearthBurner_512.T_Icon_HearthBurner_512");
			O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
			O.bSuppressDecoratorFogPlanes = true;
			O.bOverrideProductionIndicatorTransform = true;
			O.ProductionIndicatorRelativeLocation = FVector(-195.0, 255.0, 365.0);
			O.bRelocateChimneyVfx = true;
			O.ChimneyVfxVatLocalLocation = FVector(0.0, 0.0, 635.0);
			O.ChimneyVfxActorLocation = FVector(0.0, 0.0, 635.0);
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_TimberPowerPostMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Build_PowerPoleMk1.Build_PowerPoleMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/Desc_PowerPoleMk1.Desc_PowerPoleMk1_C"),
			TEXT("SM_PowerPole_Mk1"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberPowerPost_Mk1.SM_FF_TimberPowerPost_Mk1"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_256.T_Icon_TimberPowerPost_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberPowerPost_Mk1_512.T_Icon_TimberPowerPost_Mk1_512"),
			false,
		},
		{
			FName(TEXT("Stage0_TimberAugerMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Build_MinerMk1.Build_MinerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Desc_MinerMk1.Desc_MinerMk1_C"),
			TEXT("MinerMk1_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberAuger_Mk1.SM_FF_TimberAuger_Mk1"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberAuger_Mk1_256.T_Icon_TimberAuger_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberAuger_Mk1_512.T_Icon_TimberAuger_Mk1_512"),
			false,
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
			true,
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberStorageChest"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Desc_StorageContainerMk1.Desc_StorageContainerMk1_C");
			O.PrimaryVanillaMeshName = TEXT("StorageContainerMk1_static");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberStorageChest.SM_FF_TimberStorageChest");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberStorageChest_256.T_Icon_TimberStorageChest_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberStorageChest_512.T_Icon_TimberStorageChest_512");
			O.bSuppressDecoratorFogPlanes = true;
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_TimberSplitter")),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Build_ConveyorAttachmentSplitter.Build_ConveyorAttachmentSplitter_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_Splitter/Desc_ConveyorAttachmentSplitter.Desc_ConveyorAttachmentSplitter_C"),
			TEXT("SM_Splitter_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSplitter.SM_FF_TimberSplitter"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSplitter_256.T_Icon_TimberSplitter_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberSplitter_512.T_Icon_TimberSplitter_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberMerger_256.T_Icon_TimberMerger_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberMerger_512.T_Icon_TimberMerger_512"),
			false,
			false,
			{},
			FString(),
			true,
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberLiftSplitter"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLift/Build_ConveyorAttachmentSplitterLift.Build_ConveyorAttachmentSplitterLift_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLift/Desc_ConveyorAttachmentSplitterLift.Desc_ConveyorAttachmentSplitterLift_C");
			O.PrimaryVanillaMeshName = TEXT("SM_ConveyorSplitterLift_01");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberLiftSplitter.SM_FF_TimberLiftSplitter");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLiftSplitter_256.T_Icon_TimberLiftSplitter_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLiftSplitter_512.T_Icon_TimberLiftSplitter_512");
			O.bSuppressDecoratorFogPlanes = true;
			return O;
		}(),
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberLiftMerger"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLift/Build_ConveyorAttachmentMergerLift.Build_ConveyorAttachmentMergerLift_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLift/Desc_ConveyorAttachmentMergerLift.Desc_ConveyorAttachmentMergerLift_C");
			O.PrimaryVanillaMeshName = TEXT("SM_ConveyorMergerLift_01");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberLiftMerger.SM_FF_TimberLiftMerger");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLiftMerger_256.T_Icon_TimberLiftMerger_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberLiftMerger_512.T_Icon_TimberLiftMerger_512");
			O.bSuppressDecoratorFogPlanes = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_WoodConveyorLiftMk1")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Build_ConveyorLiftMk1.Build_ConveyorLiftMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk1/Desc_ConveyorLiftMk1.Desc_ConveyorLiftMk1_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WoodLift_Bottom.SM_FF_WoodLift_Bottom"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodLift_Mk1_256.T_Icon_WoodLift_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodLift_Mk1_512.T_Icon_WoodLift_Mk1_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneWorkbench_256.T_Icon_StoneWorkbench_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_StoneWorkbench_512.T_Icon_StoneWorkbench_512"),
			false,
		},
		[]() {
			FFantisVisualOverride O;
			O.Id = FName(TEXT("Stage0_TimberWorkshop"));
			O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C");
			O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Desc_Workshop.Desc_Workshop_C");
			O.PrimaryVanillaMeshName = TEXT("SM_WorkShop");
			O.ReplacementStaticMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberWorkshop.SM_FF_TimberWorkshop");
			O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_256.T_Icon_TimberWorkshop_256");
			O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWorkshop_512.T_Icon_TimberWorkshop_512");
			O.bSuppressDecoratorFogPlanes = true;
			O.bVerifyLadderOverlap = true;
			return O;
		}(),
		{
			FName(TEXT("Stage0_ScholarsStudy")),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Build_Mam.Build_Mam_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Mam/Desc_Mam.Desc_Mam_C"),
			TEXT("SM_Mam_02"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ScholarsStudy.SM_FF_ScholarsStudy"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ScholarsStudy_256.T_Icon_ScholarsStudy_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_ScholarsStudy_512.T_Icon_ScholarsStudy_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodenLookoutTower_256.T_Icon_WoodenLookoutTower_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodenLookoutTower_512.T_Icon_WoodenLookoutTower_512"),
			false,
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
			{ TEXT("SM_TradingPostMeshBF_01") },
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB.SM_FF_TheKeep_HUB"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TheKeep_HUB_256.T_Icon_TheKeep_HUB_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TheKeep_HUB_512.T_Icon_TheKeep_HUB_512"),
			false,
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
			true,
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
			false,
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
			false,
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
			false,
		},
		{
			FName(TEXT("Stage0_PersonalStorageBox")),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StoragePlayer.Build_StoragePlayer_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Desc_StoragePlayer.Desc_StoragePlayer_C"),
			TEXT("StoragePlayer_static"),
			{},
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_256.T_Icon_HubStorageBox_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_HubStorageBox_512.T_Icon_HubStorageBox_512"),
			false,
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
			false,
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
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_256.T_Icon_SpireOfAscension_Phase1_256"),
			TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_SpireOfAscension_Phase1_512.T_Icon_SpireOfAscension_Phase1_512"),
			false,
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
			true,
		},
		{
			FName(TEXT("Stage2_IronRollerBeltMk2")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Build_ConveyorBeltMk2.Build_ConveyorBeltMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk2/Desc_ConveyorBeltMk2.Desc_ConveyorBeltMk2_C"),
			TEXT("SM_ConveyorBelt_Mk2"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronRollerBelt_Mk2.SM_FF_IronRollerBelt_Mk2"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_256.T_Icon_IronRollerBelt_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronRollerBelt_Mk2_512.T_Icon_IronRollerBelt_Mk2_512"),
			false,
			true,
		},
		{
			FName(TEXT("Stage2_IronConveyorPoleStackable")),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Build_ConveyorPoleStackable.Build_ConveyorPoleStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleStackable/Desc_ConveyorPoleStackable.Desc_ConveyorPoleStackable_C"),
			TEXT("ConveyorPoleMulti_01_static"),
			{},
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_IronConveyorPole_Stackable.SM_FF_IronConveyorPole_Stackable"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_256.T_Icon_IronConveyorPole_Stackable_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronConveyorPole_Stackable_512.T_Icon_IronConveyorPole_Stackable_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronLift_Mk2_256.T_Icon_IronLift_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_IronLift_Mk2_512.T_Icon_IronLift_Mk2_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_StonePowerPost_Mk2_256.T_Icon_StonePowerPost_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_StonePowerPost_Mk2_512.T_Icon_StonePowerPost_Mk2_512"),
			false,
		},
		{
			FName(TEXT("Stage2_CobbleGearMason")),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Desc_AssemblerMk1.Desc_AssemblerMk1_C"),
			TEXT("AssemblerMk1_static"),
			{ TEXT("SM_Assembler_VAT") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason.SM_FF_CobbleGearMason"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CobbleGearMason_256.T_Icon_CobbleGearMason_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CobbleGearMason_512.T_Icon_CobbleGearMason_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CatapultJumpPad_256.T_Icon_CatapultJumpPad_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_CatapultJumpPad_512.T_Icon_CatapultJumpPad_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_HaystackLandingPad_256.T_Icon_HaystackLandingPad_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_HaystackLandingPad_512.T_Icon_HaystackLandingPad_512"),
			false,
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
			{ TEXT("SM_ResourceSink_VFX_01") },
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_GuildTributeKiln.SM_FF_GuildTributeKiln"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildTributeKiln_256.T_Icon_GuildTributeKiln_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildTributeKiln_512.T_Icon_GuildTributeKiln_512"),
			false,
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
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildQuartermasterStall_256.T_Icon_GuildQuartermasterStall_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_GuildQuartermasterStall_512.T_Icon_GuildQuartermasterStall_512"),
			false,
		},
	};

	auto MakeTier3Override = [](
		const TCHAR* IdName,
		const TCHAR* BuildPath,
		const TCHAR* DescPath,
		const TCHAR* PrimaryMeshName,
		const TCHAR* MeshPath,
		const TCHAR* SmallIconPath,
		const TCHAR* BigIconPath) -> FFantisVisualOverride
	{
		FFantisVisualOverride O;
		O.Id = FName(IdName);
		O.TargetBuildableClassPath = BuildPath;
		O.TargetDescriptorClassPath = DescPath;
		O.PrimaryVanillaMeshName = PrimaryMeshName;
		O.ReplacementStaticMeshPath = MeshPath;
		O.ReplacementSmallIconPath = SmallIconPath;
		O.ReplacementBigIconPath = BigIconPath;
		return O;
	};

	// Tier 3 Early Steampunk & Brass Alloys visual overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_BrassFoundry"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Desc_FoundryMk1.Desc_FoundryMk1_C"),
			TEXT("FoundryMk1_static"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassFoundry.SM_FF_BrassFoundry"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassFoundry_256.T_Icon_BrassFoundry_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassFoundry_512.T_Icon_BrassFoundry_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_Foundry") };
		O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_VfxSockets.SM_FF_StoneBloomery_VfxSockets");
		O.SuppressVfxPropertyNames = { TEXT("mHeatParticle01"), TEXT("mHeatParticle02") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bRelocateChimneyVfx = true;
		O.ChimneyVfxVatLocalLocation = FVector(-174.0, -51.0, 832.5);
		O.ChimneyVfxActorLocation = FVector(174.0, 11.0, 875.0);
		O.bDisableVatVfx = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_WaterWheelPump"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Build_WaterPump.Build_WaterPump_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Desc_WaterPump.Desc_WaterPump_C"),
			TEXT("SM_WaterPump_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_WaterWheelPump.SM_FF_WaterWheelPump"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_WaterWheelPump_256.T_Icon_WaterWheelPump_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_WaterWheelPump_512.T_Icon_WaterWheelPump_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VA_WaterPump") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = true;
		O.bVerifyLadderOverlap = true;
		O.bOverrideLadderTransform = true;
		O.bSpawnLadderIfMissing = true;
		// Front boarding ladder to the right of the delivery pipe (Blender X=-2.40, Y=+4.45, Z=-1.22..+1.88m)
		O.LadderRelativeLocation = FVector(-240.0, -445.0, 32.5);
		O.LadderRelativeRotation = FRotator(0.0, 90.0, 0.0);
		O.LadderBoxExtent = FVector(45.0, 55.0, 155.0);
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeMk1"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline.Build_Pipeline_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Desc_Pipeline.Desc_Pipeline_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipe_Mk1.SM_FF_CopperPipe_Mk1"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeMk1Clean"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Build_Pipeline_NoIndicator.Build_Pipeline_NoIndicator_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/Desc_Pipeline_NoIndicator.Desc_Pipeline_NoIndicator_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipe_Mk1.SM_FF_CopperPipe_Mk1"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_256.T_Icon_CopperPipe_Mk1_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1_512.T_Icon_CopperPipe_Mk1_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CopperPipeSupport"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipelineSupport.Build_PipelineSupport_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_PipelineSupport.Desc_PipelineSupport_C"),
			TEXT("SM_HyperTubePole_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_01.SM_FF_CopperPipePole_01"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipeSupport_256.T_Icon_CopperPipeSupport_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipeSupport_512.T_Icon_CopperPipeSupport_512"));
		O.ReplacementPoleVariationMeshPaths = {
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_01.SM_FF_CopperPipePole_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_02.SM_FF_CopperPipePole_02"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_03.SM_FF_CopperPipePole_03"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipePole_04.SM_FF_CopperPipePole_04"),
		};
		O.ReplacementPipeSupportHeadMeshPath = TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CopperPipeSupport_Head.SM_FF_CopperPipeSupport_Head");
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassJunctionCross"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_Cross.Build_PipelineJunction_Cross_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Desc_PipelineJunction_Cross.Desc_PipelineJunction_Cross_C"),
		TEXT("SM_Pipe_Junction_Cross_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassJunction_Cross.SM_FF_BrassJunction_Cross"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassJunction_Cross_256.T_Icon_BrassJunction_Cross_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassJunction_Cross_512.T_Icon_BrassJunction_Cross_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassJunctionT"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_T.Build_PipelineJunction_T_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeJunction/Desc_PipelineJunction_T.Desc_PipelineJunction_T_C"),
		TEXT("SM_PipeJunction_T_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassJunction_T.SM_FF_BrassJunction_T"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassJunction_T_256.T_Icon_BrassJunction_T_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassJunction_T_512.T_Icon_BrassJunction_T_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage3_BrassValve"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeValve/Build_Valve.Build_Valve_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeValve/Desc_Valve.Desc_Valve_C"),
		TEXT("SM_PipeValve_01"),
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassValve.SM_FF_BrassValve"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassValve_256.T_Icon_BrassValve_256"),
		TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassValve_512.T_Icon_BrassValve_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_ClockworkPump"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePump/Build_PipelinePump.Build_PipelinePump_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePump/Desc_PipelinePump.Desc_PipelinePump_C"),
			TEXT("SM_PipePump"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_ClockworkPump.SM_FF_ClockworkPump"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_ClockworkPump_256.T_Icon_ClockworkPump_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_ClockworkPump_512.T_Icon_ClockworkPump_512"));
		O.HideVanillaMeshNames = { TEXT("SM_PowerPoleWall_MK1") };
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_StoneCistern"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageTank/Build_PipeStorageTank.Build_PipeStorageTank_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageTank/Desc_PipeStorageTank.Desc_PipeStorageTank_C"),
			TEXT("SM_FluidContainer_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_StoneCistern.SM_FF_StoneCistern"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_StoneCistern_256.T_Icon_StoneCistern_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_StoneCistern_512.T_Icon_StoneCistern_512"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_PipeSightRing"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Pipeline/FlowIndicator/Build_PipelineFlowIndicator.Build_PipelineFlowIndicator_C"),
			TEXT(""),
			TEXT("SM_StatusInd_01"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_PipeSightRing.SM_FF_PipeSightRing"),
			TEXT(""),
			TEXT(""));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage3_CoachDepot"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_TruckStation.Build_TruckStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Desc_TruckStation.Desc_TruckStation_C"),
			TEXT("TruckStation_static"),
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_CoachDepot.SM_FF_CoachDepot"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_256.T_Icon_CoachDepot_256"),
			TEXT("/FantisFactoryIcons/Tier03/Icons/T_Icon_CoachDepot_512.T_Icon_CoachDepot_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_TruckStation") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = false;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}

	// Tier 4 High Clockwork & Conjured Timber visual overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkGrandAssembler"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Build_ManufacturerMk1.Build_ManufacturerMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Desc_ManufacturerMk1.Desc_ManufacturerMk1_C"),
			TEXT("SM_Manufacturer"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkGrandAssembler.SM_FF_ClockworkGrandAssembler"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkGrandAssembler_256.T_Icon_ClockworkGrandAssembler_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkGrandAssembler_512.T_Icon_ClockworkGrandAssembler_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_Manufacturer") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bDisableVatVfx = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_DeepCoreDrill"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Build_MinerMk2.Build_MinerMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Desc_MinerMk2.Desc_MinerMk2_C"),
			TEXT("MinerMk2_static"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DeepCoreDrill.SM_FF_DeepCoreDrill"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DeepCoreDrill_256.T_Icon_DeepCoreDrill_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DeepCoreDrill_512.T_Icon_DeepCoreDrill_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_MinerMk2") };
		O.bOwnClassBlueprintOnly = true;
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_GrandStorageVault"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Build_StorageContainerMk2.Build_StorageContainerMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Desc_StorageContainerMk2.Desc_StorageContainerMk2_C"),
			TEXT("StorageContainerMk2_static"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_GrandStorageVault.SM_FF_GrandStorageVault"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_GrandStorageVault_256.T_Icon_GrandStorageVault_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_GrandStorageVault_512.T_Icon_GrandStorageVault_512"));
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_AetherCapacitor"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Build_PowerStorageMk1.Build_PowerStorageMk1_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Desc_PowerStorageMk1.Desc_PowerStorageMk1_C"),
			TEXT("SM_PowerStorage_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_AetherCapacitor.SM_FF_AetherCapacitor"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AetherCapacitor_256.T_Icon_AetherCapacitor_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_AetherCapacitor_512.T_Icon_AetherCapacitor_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_PowerStorage_01") };
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PowerTower"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTower.Build_PowerTower_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Desc_PowerTower.Desc_PowerTower_C"),
			TEXT("SM_PowerTower_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower.SM_FF_PowerTower"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PowerTower_256.T_Icon_PowerTower_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PowerTower_512.T_Icon_PowerTower_512"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PowerTowerPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTowerPlatform.Build_PowerTowerPlatform_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Desc_PowerTowerPlatform.Desc_PowerTowerPlatform_C"),
			TEXT("SM_PowerTower_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower.SM_FF_PowerTower"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PowerTowerPlatform_256.T_Icon_PowerTowerPlatform_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PowerTowerPlatform_512.T_Icon_PowerTowerPlatform_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_PowerTower_Platform_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PowerTower_Platform.SM_FF_PowerTower_Platform"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_BrassLightningPylonMk3"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Build_PowerPoleMk3.Build_PowerPoleMk3_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk3/Desc_PowerPoleMk3.Desc_PowerPoleMk3_C"),
		TEXT("SM_PowerPole_Mk3"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_BrassLightningPylon_Mk3.SM_FF_BrassLightningPylon_Mk3"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_256.T_Icon_BrassLightningPylon_Mk3_256"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_BrassLightningPylon_Mk3_512.T_Icon_BrassLightningPylon_Mk3_512")));
	auto AddDraftingPavilionOverride = [&](const TCHAR* IdName, const TCHAR* BuildPath, const TCHAR* DescPath, const TCHAR* SmallIconPath, const TCHAR* BigIconPath)
	{
		FFantisVisualOverride O = MakeTier3Override(
			IdName,
			BuildPath,
			DescPath,
			TEXT("SM_BluerpintDesigner_Computer"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingLectern.SM_FF_DraftingLectern"),
			SmallIconPath,
			BigIconPath);
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseCorner_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCorner.SM_FF_DraftingPavilion_BaseCorner"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseBetween_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseBetween.SM_FF_DraftingPavilion_BaseBetween"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_BaseCenter_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCenter.SM_FF_DraftingPavilion_BaseCenter"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_Foundation_Concrete_8x1"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_BaseCenter.SM_FF_DraftingPavilion_BaseCenter"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_TopCorner_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_TopCorner.SM_FF_DraftingPavilion_TopCorner"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BlueprintDesigner_Beam_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DraftingPavilion_Beam.SM_FF_DraftingPavilion_Beam"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	};
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilion"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner.Build_BlueprintDesigner_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner.Desc_BlueprintDesigner_C"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_256.T_Icon_DraftingPavilion_256"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_512.T_Icon_DraftingPavilion_512"));
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilionMk2"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_MK2.Build_BlueprintDesigner_MK2_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner_MK2.Desc_BlueprintDesigner_MK2_C"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_256.T_Icon_GrandDraftingHall_Mk2_256"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandDraftingHall_Mk2_512.T_Icon_GrandDraftingHall_Mk2_512"));
	AddDraftingPavilionOverride(
		TEXT("Stage4_DraftingPavilionMk3"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Build_BlueprintDesigner_Mk3.Build_BlueprintDesigner_Mk3_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/BlueprintDesigner/Desc_BlueprintDesigner_MK3.Desc_BlueprintDesigner_MK3_C"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_256.T_Icon_DraftingPavilion_256"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_DraftingPavilion_512.T_Icon_DraftingPavilion_512"));
	Items.Add(MakeTier3Override(
		TEXT("Stage4_DraftingSupplyChest"),
		TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageBlueprint.Build_StorageBlueprint_C"),
		TEXT(""),
		TEXT("StoragePlayer_static"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
		TEXT(""),
		TEXT("")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkTrackBeltMk3"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk3/Build_ConveyorBeltMk3.Build_ConveyorBeltMk3_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk3/Desc_ConveyorBeltMk3.Desc_ConveyorBeltMk3_C"),
			TEXT("SM_ConveyorBelt_Mk3"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkTrackBelt_Mk3.SM_FF_ClockworkTrackBelt_Mk3"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_256.T_Icon_ClockworkTrackBelt_Mk3_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkTrackBelt_Mk3_512.T_Icon_ClockworkTrackBelt_Mk3_512"));
		O.bPatchConveyorBeltSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ClockworkLiftMk3"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk3/Build_ConveyorLiftMk3.Build_ConveyorLiftMk3_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk3/Desc_ConveyorLiftMk3.Desc_ConveyorLiftMk3_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bottom.SM_FF_ClockworkLift_Bottom"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkLift_Mk3_256.T_Icon_ClockworkLift_Mk3_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_ClockworkLift_Mk3_512.T_Icon_ClockworkLift_Mk3_512"));
		O.bPatchConveyorLiftMeshes = true;
		O.LiftBottomMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bottom.SM_FF_ClockworkLift_Bottom");
		O.LiftMidMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Mid.SM_FF_ClockworkLift_Mid");
		O.LiftHalfMidMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_HalfMid.SM_FF_ClockworkLift_HalfMid");
		O.LiftTopMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Top.SM_FF_ClockworkLift_Top");
		O.LiftBellowMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Bellow.SM_FF_ClockworkLift_Bellow");
		O.LiftShelfMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkLift_Shelf.SM_FF_ClockworkLift_Shelf");
		Items.Add(MoveTemp(O));
	}

	// Tier 5 (The Alchemical Era) + Tier 5 MAM Companion Assets
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_LeyLineExtractor"),
			TEXT("/Game/FactoryGame/Buildable/Factory/OilPump/Build_OilPump.Build_OilPump_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/OilPump/Desc_OilPump.Desc_OilPump_C"),
			TEXT("OilPump_static"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_LeyLineExtractor.SM_FF_LeyLineExtractor"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_LeyLineExtractor_256.T_Icon_LeyLineExtractor_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_LeyLineExtractor_512.T_Icon_LeyLineExtractor_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_OilPump") };
		O.bDisableVatVfx = true;
		O.SuppressVfxPropertyNames = { TEXT("mBurnerFlameVfx") };
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_DistillationAlembic"),
			TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Desc_OilRefinery.Desc_OilRefinery_C"),
			TEXT("SM_OilRefinery_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_DistillationAlembic.SM_FF_DistillationAlembic"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistillationAlembic_256.T_Icon_DistillationAlembic_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_DistillationAlembic_512.T_Icon_DistillationAlembic_512"));
		O.HideVanillaMeshNames = { TEXT("SM_Refinery_VAT_01") };
		O.bDisableVatVfx = true;
		O.bRelocateChimneyVfx = true;
		O.ChimneyVfxActorLocation = FVector(0.0, -620.0, 2355.0);
		O.SuppressVfxPropertyNames = {
			TEXT("mBigVentSmoke_01"),
			TEXT("mSidePressureSmoke_01"),
			TEXT("mSidePressureSmoke_02"),
			TEXT("mBurnerParticle_01"),
			TEXT("mBurnerParticle_02")
		};
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_AlchemicalBottler"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Packager/Build_Packager.Build_Packager_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Packager/Desc_Packager.Desc_Packager_C"),
			TEXT("SM_Packager_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AlchemicalBottler.SM_FF_AlchemicalBottler"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalBottler_256.T_Icon_AlchemicalBottler_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AlchemicalBottler_512.T_Icon_AlchemicalBottler_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_Packager_01") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_AetherCombustionEngine"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorFuel/Build_GeneratorFuel.Build_GeneratorFuel_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorFuel/Desc_GeneratorFuel.Desc_GeneratorFuel_C"),
			TEXT("SM_GeneratorFuel_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AetherCombustionEngine.SM_FF_AetherCombustionEngine"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherCombustionEngine_256.T_Icon_AetherCombustionEngine_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherCombustionEngine_512.T_Icon_AetherCombustionEngine_512"));
		O.HideVanillaMeshNames = { TEXT("SM_VAT_FuelGenerator") };
		O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AetherCombustionEngine_VfxSockets.SM_FF_AetherCombustionEngine_VfxSockets");
		O.bDisableVatVfx = true;
		O.bRelocateChimneyVfx = true;
		O.ChimneyVfxActorLocation = FVector(0.0, 0.0, 2620.0);
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_GrandGlassCistern"),
			TEXT("/Game/FactoryGame/Buildable/Factory/IndustrialFluidContainer/Build_IndustrialTank.Build_IndustrialTank_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/IndustrialFluidContainer/Desc_IndustrialTank.Desc_IndustrialTank_C"),
			TEXT("SM_IndustrialFluidContainer"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_GrandGlassCistern.SM_FF_GrandGlassCistern"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GrandGlassCistern_256.T_Icon_GrandGlassCistern_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GrandGlassCistern_512.T_Icon_GrandGlassCistern_512"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_FluidCoachDepot"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_FluidTruckStation.Build_FluidTruckStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Desc_FluidTruckStation.Desc_FluidTruckStation_C"),
			TEXT("SM_TruckStation_Fluid_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_FluidCoachDepot.SM_FF_FluidCoachDepot"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_FluidCoachDepot_256.T_Icon_FluidCoachDepot_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_FluidCoachDepot_512.T_Icon_FluidCoachDepot_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_TruckStation") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_RunedBeltMk4"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk4/Build_ConveyorBeltMk4.Build_ConveyorBeltMk4_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk4/Desc_ConveyorBeltMk4.Desc_ConveyorBeltMk4_C"),
			TEXT("SM_ConveyorBelt_Mk4"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedBelt_Mk4.SM_FF_RunedBelt_Mk4"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedBelt_Mk4_256.T_Icon_RunedBelt_Mk4_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedBelt_Mk4_512.T_Icon_RunedBelt_Mk4_512"));
		O.bPatchConveyorBeltSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_RunedLiftMk4"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk4/Build_ConveyorLiftMk4.Build_ConveyorLiftMk4_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk4/Desc_ConveyorLiftMk4.Desc_ConveyorLiftMk4_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Bottom.SM_FF_RunedLift_Bottom"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedLift_Mk4_256.T_Icon_RunedLift_Mk4_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_RunedLift_Mk4_512.T_Icon_RunedLift_Mk4_512"));
		O.bPatchConveyorLiftMeshes = true;
		O.LiftBottomMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Bottom.SM_FF_RunedLift_Bottom");
		O.LiftMidMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Mid.SM_FF_RunedLift_Mid");
		O.LiftHalfMidMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_HalfMid.SM_FF_RunedLift_HalfMid");
		O.LiftTopMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Top.SM_FF_RunedLift_Top");
		O.LiftBellowMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Bellow.SM_FF_RunedLift_Bellow");
		O.LiftShelfMeshPath = TEXT("/FantisFactory/Tier05/Meshes/SM_FF_RunedLift_Shelf.SM_FF_RunedLift_Shelf");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_PriorityCutOffLever"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PriorityPowerSwitch/Build_PriorityPowerSwitch.Build_PriorityPowerSwitch_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PriorityPowerSwitch/Desc_PriorityPowerSwitch.Desc_PriorityPowerSwitch_C"),
			TEXT("SM_PowerSwitch_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ConduitCutOffPedestal.SM_FF_ConduitCutOffPedestal"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PriorityCutOffLever_256.T_Icon_PriorityCutOffLever_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_PriorityCutOffLever_512.T_Icon_PriorityCutOffLever_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_PowerSwitch_Handle_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ConduitCutOffHandle.SM_FF_ConduitCutOffHandle"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_SmartPowerSwitch_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_PriorityCutOffDial.SM_FF_PriorityCutOffDial"));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage5_GeothermalVentTap"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorGeoThermal/Build_GeneratorGeoThermal.Build_GeneratorGeoThermal_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorGeoThermal/Desc_GeneratorGeoThermal.Desc_GeneratorGeoThermal_C"),
			TEXT("SM_GeneratorGeoThermal_01"),
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_GeothermalVentTap.SM_FF_GeothermalVentTap"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_256.T_Icon_GeothermalVentTap_256"),
			TEXT("/FantisFactoryIcons/Tier05/Icons/T_Icon_GeothermalVentTap_512.T_Icon_GeothermalVentTap_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_GeneratorGeoThermal") };
		O.HideVanillaMeshNames = { TEXT("FactoryLeg") };
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeMk1"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyper/Build_PipeHyper.Build_PipeHyper_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyper/Desc_PipeHyper.Desc_PipeHyper_C"),
			TEXT("SM_HyperTube_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Mk1.SM_FF_PneumaticTube_Mk1"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTube_256.T_Icon_PneumaticTube_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTube_512.T_Icon_PneumaticTube_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_PneumaticTubeIntake"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Build_PipeHyperStart.Build_PipeHyperStart_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperStart/Desc_PipeHyperStart.Desc_PipeHyperStart_C"),
		TEXT("SM_HyperTubeStart_01"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Intake.SM_FF_PneumaticTube_Intake"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeIntake_256.T_Icon_PneumaticTubeIntake_256"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeIntake_512.T_Icon_PneumaticTubeIntake_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeSupport"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperSupport/Build_PipeHyperSupport.Build_PipeHyperSupport_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperSupport/Desc_PipeHyperSupport.Desc_PipeHyperSupport_C"),
			TEXT("SM_HyperTubePole_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_01.SM_FF_PneumaticTubePole_01"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeSupport_256.T_Icon_PneumaticTubeSupport_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeSupport_512.T_Icon_PneumaticTubeSupport_512"));
		O.ReplacementPoleVariationMeshPaths = {
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_01.SM_FF_PneumaticTubePole_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_02.SM_FF_PneumaticTubePole_02"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_03.SM_FF_PneumaticTubePole_03"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_04.SM_FF_PneumaticTubePole_04"),
		};
		O.ReplacementPipeSupportHeadMeshPath = TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_SupportHead.SM_FF_PneumaticTube_SupportHead");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeStackable"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_HyperPoleStackable.Build_HyperPoleStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_HyperPoleStackable.Desc_HyperPoleStackable_C"),
			TEXT("SM_HyperTubePoleMulti_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTubePole_Stackable.SM_FF_PneumaticTubePole_Stackable"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeStackable_256.T_Icon_PneumaticTubeStackable_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeStackable_512.T_Icon_PneumaticTubeStackable_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_CopperPipeStackable"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Build_PipeSupportStackable.Build_PipeSupportStackable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupport/Desc_PipeSupportStackable.Desc_PipeSupportStackable_C"),
			TEXT("SM_PipePoleMulti_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_CopperPipePole_Stackable.SM_FF_CopperPipePole_Stackable"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_CopperPipeStackable_256.T_Icon_CopperPipeStackable_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_CopperPipeStackable_512.T_Icon_CopperPipeStackable_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_PneumaticTubeJunction"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperJunction/Build_HyperTubeJunction.Build_HyperTubeJunction_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperJunction/Desc_HyperTubeJunction.Desc_HyperTubeJunction_C"),
		TEXT("SM_HyperTubeJunction_01"),
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Junction.SM_FF_PneumaticTube_Junction"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeJunction_256.T_Icon_PneumaticTubeJunction_256"),
		TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeJunction_512.T_Icon_PneumaticTubeJunction_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PneumaticTubeBranch"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Build_HypertubeTJunction.Build_HypertubeTJunction_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipeHyperTJunction/Desc_HypertubeTJunction.Desc_HypertubeTJunction_C"),
			TEXT("SM_HyperJunction_02"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Branch.SM_FF_PneumaticTube_Branch"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeBranch_256.T_Icon_PneumaticTubeBranch_256"),
			TEXT("/FantisFactoryIcons/Tier04/Icons/T_Icon_PneumaticTubeBranch_512.T_Icon_PneumaticTubeBranch_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_HyperTubeJunction_01"),
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_PneumaticTube_Branch.SM_FF_PneumaticTube_Branch"));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage2_Ladder"),
			TEXT("/Game/FactoryGame/Buildable/Building/Ladder/Build_Ladder.Build_Ladder_C"),
			TEXT("/Game/FactoryGame/Buildable/Building/Ladder/Desc_Ladder.Desc_Ladder_C"),
			TEXT("SM_Ladder_2m_01"),
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Ladder.SM_FF_Ladder"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Ladder_256.T_Icon_Ladder_256"),
			TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Ladder_512.T_Icon_Ladder_512"));
		O.bVerifyLadderOverlap = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayStraight"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayStraight.Build_WalkwayStraight_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayStraight.Desc_WalkwayStraight_C"),
		TEXT("SM_Catwalk_Straight_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Straight.SM_FF_Walkway_Straight"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Straight_256.T_Icon_Walkway_Straight_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Straight_512.T_Icon_Walkway_Straight_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayTurn"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayTrun.Build_WalkwayTrun_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayTurn.Desc_WalkwayTurn_C"),
		TEXT("SM_Catwalk_Turn_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Turn.SM_FF_Walkway_Turn"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Turn_256.T_Icon_Walkway_Turn_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Turn_512.T_Icon_Walkway_Turn_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayT"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayT.Build_WalkwayT_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayT.Desc_WalkwayT_C"),
		TEXT("SM_Catwalk_T_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_T.SM_FF_Walkway_T"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_T_256.T_Icon_Walkway_T_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_T_512.T_Icon_Walkway_T_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayCross"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayCross.Build_WalkwayCross_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayCross.Desc_WalkwayCross_C"),
		TEXT("SM_Catwalk_Cross_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Cross.SM_FF_Walkway_Cross"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Cross_256.T_Icon_Walkway_Cross_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Cross_512.T_Icon_Walkway_Cross_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_WalkwayRamp"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Build_WalkwayRamp.Build_WalkwayRamp_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Walkway/Desc_WalkwayRamp.Desc_WalkwayRamp_C"),
		TEXT("SM_Catwalk_Ramp_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Walkway_Ramp.SM_FF_Walkway_Ramp"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Ramp_256.T_Icon_Walkway_Ramp_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Ramp_512.T_Icon_Walkway_Ramp_512")));
	Items.Add(MakeTier3Override(
		TEXT("Stage2_DressedStoneBattlement1m"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x1.Build_Wall_Concrete_8x1_C"),
		TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x1.Desc_Wall_Concrete_8x1_C"),
		TEXT("SM_WallSetConcrete_8x1_01"),
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_DressedStoneBattlement_1m.SM_FF_DressedStoneBattlement_1m"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneBattlement_1m_256.T_Icon_DressedStoneBattlement_1m_256"),
		TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneBattlement_1m_512.T_Icon_DressedStoneBattlement_1m_512")));

	// Scholar's Study (MAM) Tier 0-4 Buildables (Wave 4)
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_RunicSortingJunction"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterSmart/Build_ConveyorAttachmentSplitterSmart.Build_ConveyorAttachmentSplitterSmart_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterSmart/Desc_ConveyorAttachmentSplitterSmart.Desc_ConveyorAttachmentSplitterSmart_C"),
			TEXT("SM_SplitterSmart_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_RunicSortingJunction.SM_FF_RunicSortingJunction"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingJunction_256.T_Icon_RunicSortingJunction_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingJunction_512.T_Icon_RunicSortingJunction_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_RunicSortingLiftJunction"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLiftSmart/Build_ConveyorAttachmentSplitterSmartLift.Build_ConveyorAttachmentSplitterSmartLift_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLiftSmart/Desc_ConveyorAttachmentSplitterSmartLift.Desc_ConveyorAttachmentSplitterSmartLift_C"),
			TEXT("SM_SplitterSmartLift_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_RunicSortingLiftJunction.SM_FF_RunicSortingLiftJunction"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingLiftJunction_256.T_Icon_RunicSortingLiftJunction_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_RunicSortingLiftJunction_512.T_Icon_RunicSortingLiftJunction_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PrioritySortingConfluence"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerPriority/Build_ConveyorAttachmentMergerPriority.Build_ConveyorAttachmentMergerPriority_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerPriority/Desc_ConveyorAttachmentMergerPriority.Desc_ConveyorAttachmentMergerPriority_C"),
			TEXT("SM_PriorityMerger_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_PrioritySortingConfluence.SM_FF_PrioritySortingConfluence"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingConfluence_256.T_Icon_PrioritySortingConfluence_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingConfluence_512.T_Icon_PrioritySortingConfluence_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_PrioritySortingLiftConfluence"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLiftPriority/Build_ConveyorAttachmentMergerPriorityLift.Build_ConveyorAttachmentMergerPriorityLift_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_MergerLiftPriority/Desc_ConveyorAttachmentMergerPriorityLift.Desc_ConveyorAttachmentMergerPriorityLift_C"),
			TEXT("SM_ConveyorPrioLift_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_PrioritySortingLiftConfluence.SM_FF_PrioritySortingLiftConfluence"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingLiftConfluence_256.T_Icon_PrioritySortingLiftConfluence_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_PrioritySortingLiftConfluence_512.T_Icon_PrioritySortingLiftConfluence_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_ConduitCutOffLever"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerSwitch/Build_PowerSwitch.Build_PowerSwitch_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PowerSwitch/Desc_PowerSwitch.Desc_PowerSwitch_C"),
			TEXT("SM_PowerSwitch_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ConduitCutOffPedestal.SM_FF_ConduitCutOffPedestal"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ConduitCutOffLever_256.T_Icon_ConduitCutOffLever_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ConduitCutOffLever_512.T_Icon_ConduitCutOffLever_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_PowerSwitch_Handle_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ConduitCutOffHandle.SM_FF_ConduitCutOffHandle"));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage4_DimensionalRiftVault"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CentralStorage/Build_CentralStorage.Build_CentralStorage_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CentralStorage/Desc_CentralStorage.Desc_CentralStorage_C"),
			TEXT("SM_CentralStorage_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_DimensionalRiftVault.SM_FF_DimensionalRiftVault"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_256.T_Icon_DimensionalRiftVault_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_DimensionalRiftVault_512.T_Icon_DimensionalRiftVault_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage4_VoidPrivy"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PortalPotty/Build_PortalPotty.Build_PortalPotty_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/PortalPotty/Desc_PortalPotty.Desc_PortalPotty_C"),
		TEXT("SM_PortalPotty_01"),
		TEXT("/FantisFactory/MAM/Meshes/SM_FF_VoidPrivy.SM_FF_VoidPrivy"),
		TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_VoidPrivy_256.T_Icon_VoidPrivy_256"),
		TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_VoidPrivy_512.T_Icon_VoidPrivy_512")));

	// ---------------------------------------------------------------------------
	// Awesome Shop Full Structural, Logistics & Architecture Sweep (Waves S1-S6)
	// ---------------------------------------------------------------------------
	struct FShopSimpleSpec
	{
		const TCHAR* Id;
		const TCHAR* BuildPath;
		const TCHAR* DescPath;
		const TCHAR* VanillaMesh;
		const TCHAR* CustomMeshStem;
		const TCHAR* IconStem;
		const TCHAR* PassthroughMidStem;
		bool bOwnBlueprintOnly;
	};

	static const FShopSimpleSpec kShopSimpleSpecs[] = {
		// Wave S1: Logistics Mounts, Floor Holes, Wall Holes & Throughput Monitor (11 BPs)
		{ TEXT("Shop_ConveyorWallMount"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Build_ConveyorPoleWall.Build_ConveyorPoleWall_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Desc_ConveyorPoleWall.Desc_ConveyorPoleWall_C"),
		  TEXT("SM_CPWall"), TEXT("SM_FF_ConveyorWallMount"), TEXT("T_Icon_ConveyorWallMount"), nullptr, false },
		{ TEXT("Shop_ConveyorCeilingMount"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Build_ConveyorCeilingAttachment.Build_ConveyorCeilingAttachment_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorPoleWall/Desc_ConveyorCeilingAttachment.Desc_ConveyorCeilingAttachment_C"),
		  TEXT("SM_CeilingConveyorAttachment_01"), TEXT("SM_FF_ConveyorCeilingMount"), TEXT("T_Icon_ConveyorCeilingMount"), nullptr, false },
		{ TEXT("Shop_ConveyorWallHole"),
		  TEXT("/Game/FactoryGame/Buildable/Building/ConveyorHole/Build_ConveyorWallHole.Build_ConveyorWallHole_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/ConveyorHole/Desc_ConveyorWallHole.Desc_ConveyorWallHole_C"),
		  TEXT("SM_ConveyorWallHole"), TEXT("SM_FF_ConveyorWallHole"), TEXT("T_Icon_ConveyorWallHole"), nullptr, false },
		{ TEXT("Shop_LiftFloorHole"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Lift.Build_FoundationPassthrough_Lift_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Desc_FoundationPassthrough_Lift.Desc_FoundationPassthrough_Lift_C"),
		  TEXT("SM_FloorHole_01"), TEXT("SM_FF_LiftFloorHole_Cap"), TEXT("T_Icon_LiftFloorHole"), TEXT("SM_FF_LiftFloorHole_Mid"), false },
		{ TEXT("Shop_ConveyorMonitor"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorMonitor/Build_ConveyorMonitor.Build_ConveyorMonitor_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorMonitor/Desc_ConveyorMonitor.Desc_ConveyorMonitor_C"),
		  TEXT("SM_ThroughputDisplay_01"), TEXT("SM_FF_ConveyorMonitor"), TEXT("T_Icon_ConveyorMonitor"), nullptr, false },
		{ TEXT("Shop_PipeWallSupport"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWall/Build_PipelineSupportWall.Build_PipelineSupportWall_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWall/Desc_PipelineSupportWall.Desc_PipelineSupportWall_C"),
		  TEXT("PipelineWallSupport_static"), TEXT("SM_FF_PipeWallSupport"), TEXT("T_Icon_PipeWallSupport"), nullptr, false },
		{ TEXT("Shop_PipeWallHole"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWallHole/Build_PipelineSupportWallHole.Build_PipelineSupportWallHole_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PipelineSupportWallHole/Desc_PipelineSupportWallHole.Desc_PipelineSupportWallHole_C"),
		  TEXT("SM_PipelineSupport_01"), TEXT("SM_FF_PipeWallHole"), TEXT("T_Icon_PipeWallHole"), nullptr, false },
		{ TEXT("Shop_PipeFloorHole"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Pipe.Build_FoundationPassthrough_Pipe_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Desc_FoundationPassthrough_Pipe.Desc_FoundationPassthrough_Pipe_C"),
		  TEXT("SM_PipelineSupport_01"), TEXT("SM_FF_PipeWallHole"), TEXT("T_Icon_PipeFloorHole"), TEXT("SM_FF_PipeFloorHole_Mid"), false },
		{ TEXT("Shop_TubeWallSupport"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Build_HyperTubeWallSupport.Build_HyperTubeWallSupport_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Desc_HyperTubeWallSupport.Desc_HyperTubeWallSupport_C"),
		  TEXT("SM_HyperPipe_WallSupport_01"), TEXT("SM_FF_TubeWallSupport"), TEXT("T_Icon_TubeWallSupport"), nullptr, false },
		{ TEXT("Shop_TubeWallHole"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Build_HyperTubeWallHole.Build_HyperTubeWallHole_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/HyperTubeWallSupport/Desc_HyperTubeWallHole.Desc_HyperTubeWallHole_C"),
		  TEXT("SM_HyperPipe_WallHole_01"), TEXT("SM_FF_TubeWallHole"), TEXT("T_Icon_TubeWallHole"), nullptr, false },
		{ TEXT("Shop_TubeFloorHole"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Build_FoundationPassthrough_Hypertube.Build_FoundationPassthrough_Hypertube_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/FoundationPassthrough/Desc_FoundationPassthrough_Hypertube.Desc_FoundationPassthrough_Hypertube_C"),
		  TEXT("SM_HyperPipe_WallHole_01"), TEXT("SM_FF_TubeWallHole"), TEXT("T_Icon_TubeFloorHole"), TEXT("SM_FF_TubeFloorHole_Mid"), false },

		// Wave S2: Wall Power Sconces, Workshop Shelf, Storage Chests & Vents (11 BPs)
		{ TEXT("Shop_WallConduitSconce_Mk1"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall.Build_PowerPoleWall_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Desc_PowerPoleWall.Desc_PowerPoleWall_C"),
		  TEXT("SM_PowerPoleWall_MK1"), TEXT("SM_FF_WallConduitSconce_Mk1"), TEXT("T_Icon_WallConduitSconce_Mk1"), nullptr, false },
		{ TEXT("Shop_WallConduitSconce_Mk2"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall_Mk2.Build_PowerPoleWall_Mk2_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Desc_PowerPoleWallMk2.Desc_PowerPoleWallMk2_C"),
		  TEXT("SM_PowerPoleWall_MK2"), TEXT("SM_FF_WallConduitSconce_Mk2"), TEXT("T_Icon_WallConduitSconce_Mk2"), nullptr, false },
		{ TEXT("Shop_WallConduitSconce_Mk3"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Build_PowerPoleWall_Mk3.Build_PowerPoleWall_Mk3_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWall/Desc_PowerPoleWallMk3.Desc_PowerPoleWallMk3_C"),
		  TEXT("SM_PowerPoleWall_MK3"), TEXT("SM_FF_WallConduitSconce_Mk3"), TEXT("T_Icon_WallConduitSconce_Mk3"), nullptr, false },
		{ TEXT("Shop_WallConduitSconceDouble_Mk1"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble.Build_PowerPoleWallDouble_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Desc_PowerPoleWallDouble.Desc_PowerPoleWallDouble_C"),
		  TEXT("SM_PowerPoleWallDouble_MK1"), TEXT("SM_FF_WallConduitSconceDouble_Mk1"), TEXT("T_Icon_WallConduitSconceDouble_Mk1"), nullptr, false },
		{ TEXT("Shop_WallConduitSconceDouble_Mk2"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble_Mk2.Build_PowerPoleWallDouble_Mk2_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Desc_PowerPoleWallDoubleMk2.Desc_PowerPoleWallDoubleMk2_C"),
		  TEXT("SM_PowerPoleWallDouble_MK2"), TEXT("SM_FF_WallConduitSconceDouble_Mk2"), TEXT("T_Icon_WallConduitSconceDouble_Mk2"), nullptr, false },
		{ TEXT("Shop_WallConduitSconceDouble_Mk3"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Build_PowerPoleWallDouble_Mk3.Build_PowerPoleWallDouble_Mk3_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleWallDouble/Desc_PowerPoleWallDoubleMk3.Desc_PowerPoleWallDoubleMk3_C"),
		  TEXT("SM_PowerPoleWallDouble_MK3"), TEXT("SM_FF_WallConduitSconceDouble_Mk3"), TEXT("T_Icon_WallConduitSconceDouble_Mk3"), nullptr, false },
		{ TEXT("Shop_WorkshopShelf"),
		  TEXT("/Game/FactoryGame/Buildable/Building/StackableShelf/Build_StackableShelf.Build_StackableShelf_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/StackableShelf/Desc_StackableShelf.Desc_StackableShelf_C"),
		  TEXT("SM_StorageShelf_01"), TEXT("SM_FF_WorkshopShelf"), TEXT("T_Icon_WorkshopShelf"), nullptr, false },
		{ TEXT("Shop_ApothecaryChest"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageMedkit.Build_StorageMedkit_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Desc_StorageMedkit.Desc_StorageMedkit_C"),
		  TEXT("StoragePlayer_static"), TEXT("SM_FF_ApothecaryChest"), TEXT("T_Icon_ApothecaryChest"), nullptr, true },
		{ TEXT("Shop_AlchemistChest"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Build_StorageHazard.Build_StorageHazard_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StoragePlayer/Desc_StorageHazard.Desc_StorageHazard_C"),
		  TEXT("StoragePlayer_static"), TEXT("SM_FF_AlchemistChest"), TEXT("T_Icon_AlchemistChest"), nullptr, true },
		{ TEXT("Shop_TimberDraftWheel"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Vent/Build_LargeFan.Build_LargeFan_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Vent/Desc_LargeFan.Desc_LargeFan_C"),
		  TEXT("SM_LargeFan_01"), TEXT("SM_FF_TimberDraftWheel"), TEXT("T_Icon_TimberDraftWheel"), nullptr, false },
		{ TEXT("Shop_IronLouvreGrate"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Vent/Build_LargeVent.Build_LargeVent_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Vent/Desc_LargeVent.Desc_LargeVent_C"),
		  TEXT("SM_LargeVent_01"), TEXT("SM_FF_IronLouvreGrate"), TEXT("T_Icon_IronLouvreGrate"), nullptr, false },

		// Wave S3: Lighting & Big Gates (single-mesh entries)
		{ TEXT("Shop_StreetLantern"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StreetLight/Build_StreetLight.Build_StreetLight_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/StreetLight/Desc_StreetLight.Desc_StreetLight_C"),
		  TEXT("StreetLight_static"), TEXT("SM_FF_StreetLantern"), TEXT("T_Icon_StreetLantern"), nullptr, false },
		{ TEXT("Shop_HallChandelier"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/CeilingLight/Build_CeilingLight.Build_CeilingLight_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/CeilingLight/Desc_CeilingLight.Desc_CeilingLight_C"),
		  TEXT("SM_CeilingLights_01"), TEXT("SM_FF_HallChandelier"), TEXT("T_Icon_HallChandelier"), nullptr, false },
		{ TEXT("Shop_LanternSwitchboard"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/LightsControlPanel/Build_LightsControlPanel.Build_LightsControlPanel_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/LightsControlPanel/Desc_LightsControlPanel.Desc_LightsControlPanel_C"),
		  TEXT("SM_LightControlPanel_01"), TEXT("SM_FF_LanternSwitchboard"), TEXT("T_Icon_LanternSwitchboard"), nullptr, false },
		{ TEXT("Shop_AutomatedGate_8x4"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_Gate_Automated_8x4.Build_Gate_Automated_8x4_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Doors/Desc_Gate_Automated_8x4.Desc_Gate_Automated_8x4_C"),
		  TEXT("SM_BigDoor_01"), TEXT("SM_FF_AutomatedGate_8x4"), TEXT("T_Icon_AutomatedGate_8x4"), nullptr, false },
		{ TEXT("Shop_CoachHouseGate_16x8"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_BigGarageDoor_16x8.Build_BigGarageDoor_16x8_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Doors/Desc_BigGarageDoor_16x8.Desc_BigGarageDoor_16x8_C"),
		  TEXT("SM_BigGarageDoor_2x2_01"), TEXT("SM_FF_CoachHouseGate_16x8"), TEXT("T_Icon_CoachHouseGate_16x8"), nullptr, false },

		// Wave S4: Iron Catwalks (6 BPs)
		{ TEXT("Shop_IronCatwalk_Straight"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkStraight.Build_CatwalkStraight_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkStraight.Desc_CatwalkStraight_C"),
		  TEXT("Walkway_Straight"), TEXT("SM_FF_IronCatwalk_Straight"), TEXT("T_Icon_IronCatwalk_Straight"), nullptr, false },
		{ TEXT("Shop_IronCatwalk_Corner"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkCorner.Build_CatwalkCorner_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkTurn.Desc_CatwalkTurn_C"),
		  TEXT("Walkway_Turn"), TEXT("SM_FF_IronCatwalk_Corner"), TEXT("T_Icon_IronCatwalk_Corner"), nullptr, false },
		{ TEXT("Shop_IronCatwalk_T"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkT.Build_CatwalkT_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkT.Desc_CatwalkT_C"),
		  TEXT("Walkway_T"), TEXT("SM_FF_IronCatwalk_T"), TEXT("T_Icon_IronCatwalk_T"), nullptr, false },
		{ TEXT("Shop_IronCatwalk_Cross"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkCross.Build_CatwalkCross_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkCross.Desc_CatwalkCross_C"),
		  TEXT("Walkway_Cross"), TEXT("SM_FF_IronCatwalk_Cross"), TEXT("T_Icon_IronCatwalk_Cross"), nullptr, false },
		{ TEXT("Shop_IronCatwalk_Ramp"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkRamp.Build_CatwalkRamp_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkRamp.Desc_CatwalkRamp_C"),
		  TEXT("Walkway_Ramp"), TEXT("SM_FF_IronCatwalk_Ramp"), TEXT("T_Icon_IronCatwalk_Ramp"), nullptr, false },
		{ TEXT("Shop_IronCatwalk_Stairs"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Build_CatwalkStairs.Build_CatwalkStairs_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Catwalk/Desc_CatwalkStairs.Desc_CatwalkStairs_C"),
		  TEXT("SM_Walkway_Stairs_02"), TEXT("SM_FF_IronCatwalk_Stairs"), TEXT("T_Icon_IronCatwalk_Stairs"), nullptr, false },

		// Wave S5a: Fences, Railings, Barriers & Framework Foundations (13 BPs)
		{ TEXT("Shop_Stairs_Left"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Stair/Build_Stairs_Left_01.Build_Stairs_Left_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Stair/Desc_Stairs_Left_01.Desc_Stairs_Left_01_C"),
		  TEXT("Stairs_Left_02"), TEXT("SM_FF_Stairs_Left"), TEXT("T_Icon_Stairs_Left"), nullptr, false },
		{ TEXT("Shop_Stairs_Right"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Stair/Build_Stairs_Right_01.Build_Stairs_Right_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Stair/Desc_Stairs_Right_01.Desc_Stairs_Right_01_C"),
		  TEXT("Stairs_Right_02"), TEXT("SM_FF_Stairs_Right"), TEXT("T_Icon_Stairs_Right"), nullptr, false },
		{ TEXT("Shop_Fence_WoodIron"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Fence_01.Build_Fence_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Desc_Fence_01.Desc_Fence_01_C"),
		  TEXT("Fence_01"), TEXT("SM_FF_Fence_WoodIron"), TEXT("T_Icon_Fence_WoodIron"), nullptr, false },
		{ TEXT("Shop_Railing_WroughtIron"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Railing_01.Build_Railing_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Desc_Railing_01.Desc_Railing_01_C"),
		  TEXT("SM_Railing_01"), TEXT("SM_FF_Railing_WroughtIron"), TEXT("T_Icon_Railing_WroughtIron"), nullptr, false },
		{ TEXT("Shop_TimberPalisade_Canvas"),
		  TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Build_TarpFence.Build_TarpFence_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Desc_TarpFence.Desc_TarpFence_C"),
		  TEXT("SM_TarpFence_01"), TEXT("SM_FF_TimberPalisade_Canvas"), TEXT("T_Icon_TimberPalisade_Canvas"), nullptr, false },
		{ TEXT("Shop_IronLatticeFence"),
		  TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Build_ChainLinkFence.Build_ChainLinkFence_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/TarpFence/Desc_ChainLinkFence.Desc_ChainLinkFence_C"),
		  TEXT("SM_TarpFence_02"), TEXT("SM_FF_IronLatticeFence"), TEXT("T_Icon_IronLatticeFence"), nullptr, false },
		{ TEXT("Shop_StoneRoadBarrier"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Concrete_Barrier_01.Build_Concrete_Barrier_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Desc_Concrete_Barrier_01.Desc_Concrete_Barrier_01_C"),
		  TEXT("SM_Barrier_01"), TEXT("SM_FF_StoneRoadBarrier"), TEXT("T_Icon_StoneRoadBarrier"), nullptr, false },
		{ TEXT("Shop_LowMasonryBarrier"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Build_Barrier_Low_01.Build_Barrier_Low_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Desc_Barrier_Low_01.Desc_Barrier_Low_01_C"),
		  TEXT("SM_Barrier_low_01"), TEXT("SM_FF_LowMasonryBarrier"), TEXT("T_Icon_LowMasonryBarrier"), nullptr, false },
		{ TEXT("Shop_TallBattlementBarrier"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Build_Barrier_Tall_01.Build_Barrier_Tall_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Barrier/Desc_Barrier_Tall_01.Desc_Barrier_Tall_01_C"),
		  TEXT("SM_Barrier_tall_01"), TEXT("SM_FF_TallBattlementBarrier"), TEXT("T_Icon_TallBattlementBarrier"), nullptr, false },
		{ TEXT("Shop_StoneCornerBollard"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_Barrier_Corner.Build_Barrier_Corner_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Desc_Barrier_Corner.Desc_Barrier_Corner_C"),
		  TEXT("SM_CornerBlock_01"), TEXT("SM_FF_StoneCornerBollard"), TEXT("T_Icon_StoneCornerBollard"), nullptr, false },
		{ TEXT("Shop_FrameFloor_Flat"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Flat_Frame_01.Build_Flat_Frame_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Flat_Frame_01.Desc_Flat_Frame_01_C"),
		  TEXT("SM_FrameFoundation_01"), TEXT("SM_FF_FrameFloor_Flat"), TEXT("T_Icon_FrameFloor_Flat"), nullptr, false },
		{ TEXT("Shop_FrameFoundation_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_Foundation_Frame_01.Build_Foundation_Frame_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_Frame_01.Desc_Foundation_Frame_01_C"),
		  TEXT("SM_FoundationFrame_01"), TEXT("SM_FF_FrameFoundation_4m"), TEXT("T_Icon_FrameFoundation_4m"), nullptr, false },
		{ TEXT("Shop_SkylightFoundation"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_FoundationGlass_01.Build_FoundationGlass_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_FoundationGlass_01.Desc_FoundationGlass_01_C"),
		  TEXT("SM_FoundationGlass_01"), TEXT("SM_FF_SkylightFoundation"), TEXT("T_Icon_SkylightFoundation"), nullptr, false },
		{ TEXT("Shop_FrameRamp_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Frame_01.Build_Ramp_Frame_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_Frame_01.Desc_Ramp_Frame_01_C"),
		  TEXT("SM_FrameRamp_01"), TEXT("SM_FF_FrameRamp_4m"), TEXT("T_Icon_FrameRamp_4m"), nullptr, false },
		{ TEXT("Shop_FrameRampInverted_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Build_Ramp_Frame_Inverted_01.Build_Ramp_Frame_Inverted_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_Frame_Inverted_01.Desc_Ramp_Frame_Inverted_01_C"),
		  TEXT("SM_FrameRamp_01"), TEXT("SM_FF_FrameRamp_4m"), TEXT("T_Icon_FrameRamp_4m"), nullptr, false },

		// Wave S5b: Structural Pillars & Beams (20 BPs)
		{ TEXT("Shop_PillarBase_Big"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarBase.Build_PillarBase_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_PillarBase.Desc_PillarBase_C"),
		  TEXT("SM_Pillar_01"), TEXT("SM_FF_PillarBase_Big"), TEXT("T_Icon_PillarBase_Big"), nullptr, false },
		{ TEXT("Shop_PillarTop_Big"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarTop.Build_PillarTop_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_PillarTop.Desc_PillarTop_C"),
		  TEXT("SM_Pillar_Top"), TEXT("SM_FF_PillarTop_Big"), TEXT("T_Icon_PillarTop_Big"), nullptr, false },
		{ TEXT("Shop_Pillar_Iron"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle.Build_PillarMiddle_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_PillarMiddle.Desc_PillarMiddle_C"),
		  TEXT("SM_Pillar_MiddleMetal_01"), TEXT("SM_FF_Pillar_Iron"), TEXT("T_Icon_Pillar_Iron"), nullptr, false },
		{ TEXT("Shop_Pillar_Stone"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle_Concrete.Build_PillarMiddle_Concrete_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_PillarMiddle_Concrete.Desc_PillarMiddle_Concrete_C"),
		  TEXT("SM_Pillar_MiddleConcrete"), TEXT("SM_FF_Pillar_Stone"), TEXT("T_Icon_Pillar_Stone"), nullptr, false },
		{ TEXT("Shop_Pillar_Frame"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle_Frame.Build_PillarMiddle_Frame_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_PillarMiddle_Frame.Desc_PillarMiddle_Frame_C"),
		  TEXT("SM_Pillar_MiddleFrame"), TEXT("SM_FF_Pillar_Frame"), TEXT("T_Icon_Pillar_Frame"), nullptr, false },
		{ TEXT("Shop_SmallPillar_Iron"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Metal.Build_Pillar_Small_Metal_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Desc_Pillar_Small_Metal.Desc_Pillar_Small_Metal_C"),
		  TEXT("SM_SmallMiddleMetal_01"), TEXT("SM_FF_SmallPillar_Iron"), TEXT("T_Icon_SmallPillar_Iron"), nullptr, false },
		{ TEXT("Shop_SmallPillar_Stone"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Concrete.Build_Pillar_Small_Concrete_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Desc_Pillar_Small_Concrete.Desc_Pillar_Small_Concrete_C"),
		  TEXT("SM_SmallMiddleConcrete_01"), TEXT("SM_FF_SmallPillar_Stone"), TEXT("T_Icon_SmallPillar_Stone"), nullptr, false },
		{ TEXT("Shop_SmallPillar_Frame"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_Pillar_Small_Frame.Build_Pillar_Small_Frame_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Desc_Pillar_Small_Frame.Desc_Pillar_Small_Frame_C"),
		  TEXT("SM_Pillar_SmallMiddleFrame"), TEXT("SM_FF_SmallPillar_Frame"), TEXT("T_Icon_SmallPillar_Frame"), nullptr, false },
		{ TEXT("Shop_PillarBase_Small"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Build_PillarBase_Small.Build_PillarBase_Small_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Pillars/Desc_PillarBase_Small.Desc_PillarBase_Small_C"),
		  TEXT("SM_SmallPillarbase_01"), TEXT("SM_FF_PillarBase_Small"), TEXT("T_Icon_PillarBase_Small"), nullptr, false },
		{ TEXT("Shop_Beam_Iron"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam.Build_Beam_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam.Desc_Beam_C"),
		  TEXT("SM_Beam_02"), TEXT("SM_FF_Beam_Iron"), TEXT("T_Icon_Beam_Iron"), nullptr, false },
		{ TEXT("Shop_Beam_Timber"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Painted.Build_Beam_Painted_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Painted.Desc_Beam_Painted_C"),
		  TEXT("SM_BeamPainted_01"), TEXT("SM_FF_Beam_Timber"), TEXT("T_Icon_Beam_Timber"), nullptr, false },
		{ TEXT("Shop_Beam_Stone"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Concrete.Build_Beam_Concrete_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Concrete.Desc_Beam_Concrete_C"),
		  TEXT("SM_Beam_07"), TEXT("SM_FF_Beam_Stone"), TEXT("T_Icon_Beam_Stone"), nullptr, false },
		{ TEXT("Shop_Beam_CrossTruss"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cross.Build_Beam_Cross_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Cross.Desc_Beam_Cross_C"),
		  TEXT("SM_Beam_01"), TEXT("SM_FF_Beam_CrossTruss"), TEXT("T_Icon_Beam_CrossTruss"), nullptr, false },
		{ TEXT("Shop_Beam_ForgedH"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_H.Build_Beam_H_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_H.Desc_Beam_H_C"),
		  TEXT("SM_Beam_04"), TEXT("SM_FF_Beam_ForgedH"), TEXT("T_Icon_Beam_ForgedH"), nullptr, false },
		{ TEXT("Shop_Beam_ShelfBracket"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Shelf.Build_Beam_Shelf_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Shelf.Desc_Beam_Shelf_C"),
		  TEXT("SM_Beam_05"), TEXT("SM_FF_Beam_ShelfBracket"), TEXT("T_Icon_Beam_ShelfBracket"), nullptr, false },
		{ TEXT("Shop_Beam_IronChain"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cable.Build_Beam_Cable_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Cable.Desc_Beam_Cable_C"),
		  TEXT("SM_BeamCable_01"), TEXT("SM_FF_Beam_IronChain"), TEXT("T_Icon_Beam_IronChain"), nullptr, false },
		{ TEXT("Shop_Beam_ChainBundle"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Cable_Cluster.Build_Beam_Cable_Cluster_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Cable_Cluster.Desc_Beam_Cable_Cluster_C"),
		  TEXT("SM_BeamCable_02"), TEXT("SM_FF_Beam_ChainBundle"), TEXT("T_Icon_Beam_ChainBundle"), nullptr, false },
		{ TEXT("Shop_BeamConnector"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Connector.Build_Beam_Connector_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Connector.Desc_Beam_Connector_C"),
		  TEXT("SM_ConnectionCube_01"), TEXT("SM_FF_BeamConnector"), TEXT("T_Icon_BeamConnector"), nullptr, false },
		{ TEXT("Shop_BeamConnector_Double"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Connector_Double.Build_Beam_Connector_Double_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Connector_Double.Desc_Beam_Connector_Double_C"),
		  TEXT("SM_ConnectionCube_Wide_01"), TEXT("SM_FF_BeamConnector_Double"), TEXT("T_Icon_BeamConnector_Double"), nullptr, false },
		{ TEXT("Shop_BeamSupport"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Build_Beam_Support.Build_Beam_Support_C"),
		  TEXT("/Game/FactoryGame/Prototype/Buildable/Beams/Desc_Beam_Support.Desc_Beam_Support_C"),
		  TEXT("SM_SmallestPillarBase_01"), TEXT("SM_FF_BeamSupport"), TEXT("T_Icon_BeamSupport"), nullptr, false },

		// Wave S6: Timber Slate Roofs (10 BPs) & Billboard Signs (2 BPs)
		{ TEXT("Shop_TimberRoof_Flat"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_01.Build_Roof_Orange_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_01.Desc_Roof_Orange_01_C"),
		  TEXT("SM_Roof_Orange_01"), TEXT("SM_FF_TimberRoof_Flat"), TEXT("T_Icon_TimberRoof_Flat"), nullptr, false },
		{ TEXT("Shop_TimberRoof_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_02.Build_Roof_Orange_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_02.Desc_Roof_Orange_02_C"),
		  TEXT("SM_Roof_Orange_02"), TEXT("SM_FF_TimberRoof_1m"), TEXT("T_Icon_TimberRoof_1m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_03.Build_Roof_Orange_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_03.Desc_Roof_Orange_03_C"),
		  TEXT("SM_Roof_Orange_03"), TEXT("SM_FF_TimberRoof_2m"), TEXT("T_Icon_TimberRoof_2m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_04.Build_Roof_Orange_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_04.Desc_Roof_Orange_04_C"),
		  TEXT("SM_Roof_Orange_04"), TEXT("SM_FF_TimberRoof_4m"), TEXT("T_Icon_TimberRoof_4m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_InCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_01.Build_Roof_Orange_InCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_InCorner_01.Desc_Roof_Orange_InCorner_01_C"),
		  TEXT("SM_Roof_Orange_02_Inwards_01"), TEXT("SM_FF_TimberRoof_InCorner_1m"), TEXT("T_Icon_TimberRoof_InCorner_1m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_InCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_02.Build_Roof_Orange_InCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_InCorner_02.Desc_Roof_Orange_InCorner_02_C"),
		  TEXT("SM_Roof_Orange_03_Inwards_01"), TEXT("SM_FF_TimberRoof_InCorner_2m"), TEXT("T_Icon_TimberRoof_InCorner_2m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_InCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_InCorner_03.Build_Roof_Orange_InCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_InCorner_03.Desc_Roof_Orange_InCorner_03_C"),
		  TEXT("SM_Roof_Orange_04_Inwards_01"), TEXT("SM_FF_TimberRoof_InCorner_4m"), TEXT("T_Icon_TimberRoof_InCorner_4m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_OutCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_01.Build_Roof_Orange_OutCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_OutCorner_01.Desc_Roof_Orange_OutCorner_01_C"),
		  TEXT("SM_Roof_Orange_02_Outwards_01"), TEXT("SM_FF_TimberRoof_OutCorner_1m"), TEXT("T_Icon_TimberRoof_OutCorner_1m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_OutCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_02.Build_Roof_Orange_OutCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_OutCorner_02.Desc_Roof_Orange_OutCorner_02_C"),
		  TEXT("SM_Roof_Orange_03_Outwards_01"), TEXT("SM_FF_TimberRoof_OutCorner_2m"), TEXT("T_Icon_TimberRoof_OutCorner_2m"), nullptr, false },
		{ TEXT("Shop_TimberRoof_OutCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_OutCorner_03.Build_Roof_Orange_OutCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Orange_OutCorner_03.Desc_Roof_Orange_OutCorner_03_C"),
		  TEXT("SM_Roof_Orange_04_Outwards_01"), TEXT("SM_FF_TimberRoof_OutCorner_4m"), TEXT("T_Icon_TimberRoof_OutCorner_4m"), nullptr, false },

		// Phase 2: Combed Reed Thatched Straw Roofs (10 Tar Roof variants)
		{ TEXT("Shop_ThatchRoof_Flat"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_01.Build_Roof_Tar_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_01.Desc_Roof_Tar_01_C"),
		  TEXT("SM_Roof_Tar_01"), TEXT("SM_FF_ThatchRoof_Flat"), TEXT("T_Icon_ThatchRoof_Flat"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_02.Build_Roof_Tar_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_02.Desc_Roof_Tar_02_C"),
		  TEXT("SM_Roof_Tar_02"), TEXT("SM_FF_ThatchRoof_1m"), TEXT("T_Icon_ThatchRoof_1m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_03.Build_Roof_Tar_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_03.Desc_Roof_Tar_03_C"),
		  TEXT("SM_Roof_Tar_03"), TEXT("SM_FF_ThatchRoof_2m"), TEXT("T_Icon_ThatchRoof_2m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_04.Build_Roof_Tar_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_04.Desc_Roof_Tar_04_C"),
		  TEXT("SM_Roof_Tar_04"), TEXT("SM_FF_ThatchRoof_4m"), TEXT("T_Icon_ThatchRoof_4m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_InCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_01.Build_Roof_Tar_InCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_InCorner_01.Desc_Roof_Tar_InCorner_01_C"),
		  TEXT("SM_Roof_Tar_02_Inwards_01"), TEXT("SM_FF_ThatchRoof_InCorner_1m"), TEXT("T_Icon_ThatchRoof_InCorner_1m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_InCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_02.Build_Roof_Tar_InCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_InCorner_02.Desc_Roof_Tar_InCorner_02_C"),
		  TEXT("SM_Roof_Tar_03_Inwards_01"), TEXT("SM_FF_ThatchRoof_InCorner_2m"), TEXT("T_Icon_ThatchRoof_InCorner_2m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_InCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_InCorner_03.Build_Roof_Tar_InCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_InCorner_03.Desc_Roof_Tar_InCorner_03_C"),
		  TEXT("SM_Roof_Tar_04_Inwards_01"), TEXT("SM_FF_ThatchRoof_InCorner_4m"), TEXT("T_Icon_ThatchRoof_InCorner_4m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_OutCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_01.Build_Roof_Tar_OutCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_OutCorner_01.Desc_Roof_Tar_OutCorner_01_C"),
		  TEXT("SM_Roof_Tar_02_Outwards_01"), TEXT("SM_FF_ThatchRoof_OutCorner_1m"), TEXT("T_Icon_ThatchRoof_OutCorner_1m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_OutCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_02.Build_Roof_Tar_OutCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_OutCorner_02.Desc_Roof_Tar_OutCorner_02_C"),
		  TEXT("SM_Roof_Tar_03_Outwards_01"), TEXT("SM_FF_ThatchRoof_OutCorner_2m"), TEXT("T_Icon_ThatchRoof_OutCorner_2m"), nullptr, false },
		{ TEXT("Shop_ThatchRoof_OutCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Tar_OutCorner_03.Build_Roof_Tar_OutCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Tar_OutCorner_03.Desc_Roof_Tar_OutCorner_03_C"),
		  TEXT("SM_Roof_Tar_04_Outwards_01"), TEXT("SM_FF_ThatchRoof_OutCorner_4m"), TEXT("T_Icon_ThatchRoof_OutCorner_4m"), nullptr, false },

		// Phase 3 Architectural Completion: Leaded Conservatory Roofs (10 Glass Roof variants)
		{ TEXT("Shop_ConservatoryRoof_Flat"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_01.Build_Roof_Window_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_01.Desc_Roof_Window_01_C"),
		  TEXT("SM_Roof_Window_01"), TEXT("SM_FF_ConservatoryRoof_Flat"), TEXT("T_Icon_ConservatoryRoof_Flat"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_02.Build_Roof_Window_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_02.Desc_Roof_Window_02_C"),
		  TEXT("SM_Roof_Window_02"), TEXT("SM_FF_ConservatoryRoof_1m"), TEXT("T_Icon_ConservatoryRoof_1m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_03.Build_Roof_Window_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_03.Desc_Roof_Window_03_C"),
		  TEXT("SM_Roof_Window_03"), TEXT("SM_FF_ConservatoryRoof_2m"), TEXT("T_Icon_ConservatoryRoof_2m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_04.Build_Roof_Window_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_04.Desc_Roof_Window_04_C"),
		  TEXT("SM_Roof_Window_04"), TEXT("SM_FF_ConservatoryRoof_4m"), TEXT("T_Icon_ConservatoryRoof_4m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_InCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_01.Build_Roof_Window_InCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_InCorner_01.Desc_Roof_Window_InCorner_01_C"),
		  TEXT("SM_Roof_Window_02_Inwards_01"), TEXT("SM_FF_ConservatoryRoof_InCorner_1m"), TEXT("T_Icon_ConservatoryRoof_InCorner_1m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_InCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_02.Build_Roof_Window_InCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_InCorner_02.Desc_Roof_Window_InCorner_02_C"),
		  TEXT("SM_Roof_Window_03_Inwards"), TEXT("SM_FF_ConservatoryRoof_InCorner_2m"), TEXT("T_Icon_ConservatoryRoof_InCorner_2m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_InCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_InCorner_03.Build_Roof_Window_InCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_InCorner_03.Desc_Roof_Window_InCorner_03_C"),
		  TEXT("SM_Roof_Window_04_Inwards"), TEXT("SM_FF_ConservatoryRoof_InCorner_4m"), TEXT("T_Icon_ConservatoryRoof_InCorner_4m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_OutCorner_1m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_01.Build_Roof_Window_OutCorner_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_OutCorner_01.Desc_Roof_Window_OutCorner_01_C"),
		  TEXT("SM_Roof_Window_02_Outwards_01"), TEXT("SM_FF_ConservatoryRoof_OutCorner_1m"), TEXT("T_Icon_ConservatoryRoof_OutCorner_1m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_OutCorner_2m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_02.Build_Roof_Window_OutCorner_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_OutCorner_02.Desc_Roof_Window_OutCorner_02_C"),
		  TEXT("SM_Roof_Window_03_Outwards"), TEXT("SM_FF_ConservatoryRoof_OutCorner_2m"), TEXT("T_Icon_ConservatoryRoof_OutCorner_2m"), nullptr, false },
		{ TEXT("Shop_ConservatoryRoof_OutCorner_4m"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Window_OutCorner_03.Build_Roof_Window_OutCorner_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Window_OutCorner_03.Desc_Roof_Window_OutCorner_03_C"),
		  TEXT("SM_Roof_Window_04_Outwards"), TEXT("SM_FF_ConservatoryRoof_OutCorner_4m"), TEXT("T_Icon_ConservatoryRoof_OutCorner_4m"), nullptr, false },
		{ TEXT("Shop_SignBillboard_Huge"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Huge.Build_StandaloneWidgetSign_Huge_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Desc_StandaloneWidgetSign_Huge.Desc_StandaloneWidgetSign_Huge_C"),
		  TEXT("SM_DigitalBillboard_01"), TEXT("SM_FF_SignBillboardFrame"), TEXT("T_Icon_SignBillboardFrame"), nullptr, false },
		{ TEXT("Shop_SignBillboard_Large"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Large.Build_StandaloneWidgetSign_Large_C"),
		  TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Desc_StandaloneWidgetSign_Large.Desc_StandaloneWidgetSign_Large_C"),
		  TEXT("SM_DigitalBillboard_01"), TEXT("SM_FF_SignBillboardFrame"), TEXT("T_Icon_SignBillboardFrame"), nullptr, false },
	};

	for (const FShopSimpleSpec& S : kShopSimpleSpecs)
	{
		const FString MeshPath = FString::Printf(TEXT("/FantisFactory/Shop/Meshes/%s.%s"), S.CustomMeshStem, S.CustomMeshStem);
		const FString SmallIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_256.%s_256"), S.IconStem, S.IconStem);
		const FString BigIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_512.%s_512"), S.IconStem, S.IconStem);
		FFantisVisualOverride O = MakeTier3Override(
			S.Id,
			S.BuildPath,
			S.DescPath,
			S.VanillaMesh,
			*MeshPath,
			*SmallIconPath,
			*BigIconPath);
		if (S.PassthroughMidStem)
		{
			O.PassthroughMidMeshPath = FString::Printf(TEXT("/FantisFactory/Shop/Meshes/%s.%s"), S.PassthroughMidStem, S.PassthroughMidStem);
		}
		O.bOwnClassBlueprintOnly = S.bOwnBlueprintOnly;
		Items.Add(MoveTemp(O));
	}

	// Ramp-snapped railing variants (mAngledVariants of Build_Fence_01 and Build_Railing_01)
	struct FShopRampRailingSpec
	{
		const TCHAR* Id;
		const TCHAR* BuildPath;
		const TCHAR* VanillaMesh;
		const TCHAR* CustomMeshStem;
	};
	static const FShopRampRailingSpec kShopRampRailingSpecs[] = {
		{ TEXT("Shop_FenceRamp_8x1_R"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x1_R.Build_FenceRamp_8x1_R_C"),
		  TEXT("SM_Industrial_Railing_Ramp_1m"),
		  TEXT("SM_FF_FenceRamp_8x1_R") },
		{ TEXT("Shop_FenceRamp_8x1_L"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x1_L.Build_FenceRamp_8x1_L_C"),
		  TEXT("SM_Industrial_Railing_Ramp_1m_Left"),
		  TEXT("SM_FF_FenceRamp_8x1_L") },
		{ TEXT("Shop_FenceRamp_8x2_R"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x2_R.Build_FenceRamp_8x2_R_C"),
		  TEXT("SM_Industrial_Railing_Ramp_2m"),
		  TEXT("SM_FF_FenceRamp_8x2_R") },
		{ TEXT("Shop_FenceRamp_8x2_L"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x2_L.Build_FenceRamp_8x2_L_C"),
		  TEXT("SM_Industrial_Railing_Ramp_2m_Left"),
		  TEXT("SM_FF_FenceRamp_8x2_L") },
		{ TEXT("Shop_FenceRamp_8x4_R"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x4_R.Build_FenceRamp_8x4_R_C"),
		  TEXT("SM_Industrial_Railing_Ramp_4m"),
		  TEXT("SM_FF_FenceRamp_8x4_R") },
		{ TEXT("Shop_FenceRamp_8x4_L"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_FenceRamp_8x4_L.Build_FenceRamp_8x4_L_C"),
		  TEXT("SM_Industrial_Railing_Ramp_4m_Left"),
		  TEXT("SM_FF_FenceRamp_8x4_L") },
		{ TEXT("Shop_RailingRamp_8x1"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x1_01.Build_SM_RailingRamp_8x1_01_C"),
		  TEXT("SM_RailingRamp_8x1_01"),
		  TEXT("SM_FF_RailingRamp_8x1") },
		{ TEXT("Shop_RailingRamp_8x2"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x2_01.Build_SM_RailingRamp_8x2_01_C"),
		  TEXT("SM_RailingRamp_8x2_01"),
		  TEXT("SM_FF_RailingRamp_8x2") },
		{ TEXT("Shop_RailingRamp_8x4"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Fence/Build_SM_RailingRamp_8x4_01.Build_SM_RailingRamp_8x4_01_C"),
		  TEXT("SM_RailingRamp_8x4_01"),
		  TEXT("SM_FF_RailingRamp_8x4") },
	};
	for (const FShopRampRailingSpec& R : kShopRampRailingSpecs)
	{
		const FString MeshPath = FString::Printf(TEXT("/FantisFactory/Shop/Meshes/%s.%s"), R.CustomMeshStem, R.CustomMeshStem);
		Items.Add(MakeTier3Override(
			R.Id,
			R.BuildPath,
			TEXT(""),
			R.VanillaMesh,
			*MeshPath,
			TEXT(""),
			TEXT("")));
	}

	// Concrete & Steel Coach House 16x8 Gate variants
	for (const TPair<const TCHAR*, const TCHAR*> Variant : TArray<TPair<const TCHAR*, const TCHAR*>>{
		{ TEXT("Concrete"), TEXT("SM_BigGarageDoor_2x2_Concrete_01") },
		{ TEXT("Steel"), TEXT("SM_BigGarageDoor_2x2_Steel_01") },
	})
	{
		const FString IdStr = FString::Printf(TEXT("Shop_CoachHouseGate_16x8_%s"), Variant.Key);
		const FString BuildPath = FString::Printf(TEXT("/Game/FactoryGame/Buildable/Building/Doors/Build_BigGarageDoor_16x8_%s.Build_BigGarageDoor_16x8_%s_C"), Variant.Key, Variant.Key);
		const FString DescPath = FString::Printf(TEXT("/Game/FactoryGame/Buildable/Building/Doors/Desc_BigGarageDoor_16x8_%s.Desc_BigGarageDoor_16x8_%s_C"), Variant.Key, Variant.Key);
		FFantisVisualOverride O = MakeTier3Override(
			*IdStr,
			*BuildPath,
			*DescPath,
			Variant.Value,
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_CoachHouseGate_16x8.SM_FF_CoachHouseGate_16x8"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CoachHouseGate_16x8_256.T_Icon_CoachHouseGate_16x8_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CoachHouseGate_16x8_512.T_Icon_CoachHouseGate_16x8_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_BigGarageDoor_2x2_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_CoachHouseGate_16x8.SM_FF_CoachHouseGate_16x8"));
		Items.Add(MoveTemp(O));
	}

	// Beacon Mast & Beacon Wall Mount (multi-mesh with SM_FloodLight_02 heads)
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Shop_BeaconMast"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Build_FloodlightPole.Build_FloodlightPole_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Desc_FloodlightPole.Desc_FloodlightPole_C"),
			TEXT("SM_FloodLightTower_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_BeaconMast_Tower.SM_FF_BeaconMast_Tower"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconMast_256.T_Icon_BeaconMast_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconMast_512.T_Icon_BeaconMast_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_FloodLight_02"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_BeaconLampHead.SM_FF_BeaconLampHead"));
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Shop_BeaconWallMount"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Build_FloodlightWall.Build_FloodlightWall_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Floodlight/Desc_FloodlightWall.Desc_FloodlightWall_C"),
			TEXT("SM_FloodLightWallMount_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_BeaconWallMount.SM_FF_BeaconWallMount"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconWallMount_256.T_Icon_BeaconWallMount_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconWallMount_512.T_Icon_BeaconWallMount_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_FloodLight_02"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_BeaconLampHead.SM_FF_BeaconLampHead"));
		Items.Add(MoveTemp(O));
	}

	// Elevator Floor Stop (multi-mesh housing, doors, call button, integrated sconce)
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Shop_ElevatorFloorStop"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Build_ElevatorFloorStop.Build_ElevatorFloorStop_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Desc_ElevatorFloorStop.Desc_ElevatorFloorStop_C"),
			TEXT("SM_ElevatorFloorStop"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_FloorStop.SM_FF_Elevator_FloorStop"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ElevatorFloorStop_256.T_Icon_ElevatorFloorStop_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ElevatorFloorStop_512.T_Icon_ElevatorFloorStop_512"));
		O.SecondaryMeshReplacements.Add(TEXT("SM_Elevator_Door_L"), TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_DoorL.SM_FF_Elevator_DoorL"));
		O.SecondaryMeshReplacements.Add(TEXT("SM_Elevator_Door_R"), TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_DoorR.SM_FF_Elevator_DoorR"));
		O.SecondaryMeshReplacements.Add(TEXT("SM_ElevatorButton_01"), TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Button.SM_FF_Elevator_Button"));
		O.SecondaryMeshReplacements.Add(TEXT("SM_PowerPoleWall_MK1"), TEXT("/FantisFactory/Shop/Meshes/SM_FF_WallConduitSconce_Mk1.SM_FF_WallConduitSconce_Mk1"));
		Items.Add(MoveTemp(O));
	}

	// Display & Label Signs (multi-mesh with SM_PoleHolder_01; leaves ProxyMesh /Engine/BasicShapes/Plane untouched)
	struct FShopSignSpec
	{
		const TCHAR* Id;
		const TCHAR* Suffix;
		const TCHAR* VanillaMesh;
		const TCHAR* CustomMeshStem;
		const TCHAR* IconStem;
	};
	static const FShopSignSpec kShopSignSpecs[] = {
		{ TEXT("Shop_SignDisplay_Medium"),        TEXT("Medium"),        TEXT("SM_MediumDigitalSign_01"), TEXT("SM_FF_SignDisplayFrame"), TEXT("T_Icon_SignDisplayFrame") },
		{ TEXT("Shop_SignDisplay_Portrait"),      TEXT("Portrait"),      TEXT("SM_MediumDigitalSign_01"), TEXT("SM_FF_SignDisplayFrame"), TEXT("T_Icon_SignDisplayFrame") },
		{ TEXT("Shop_SignDisplay_Square"),        TEXT("Square"),        TEXT("SM_MediumDigitalSign_01"), TEXT("SM_FF_SignDisplayFrame"), TEXT("T_Icon_SignDisplayFrame") },
		{ TEXT("Shop_SignDisplay_SquareSmall"),   TEXT("Square_Small"),  TEXT("SM_MediumDigitalSign_01"), TEXT("SM_FF_SignDisplayFrame"), TEXT("T_Icon_SignDisplayFrame") },
		{ TEXT("Shop_SignDisplay_SquareTiny"),    TEXT("Square_Tiny"),   TEXT("SM_MediumDigitalSign_01"), TEXT("SM_FF_SignDisplayFrame"), TEXT("T_Icon_SignDisplayFrame") },
		{ TEXT("Shop_SignLabel_Small"),           TEXT("Small"),         TEXT("SM_SmallDigitalSign_01"),  TEXT("SM_FF_SignLabelFrame"),   TEXT("T_Icon_SignLabelFrame") },
		{ TEXT("Shop_SignLabel_SmallWide"),       TEXT("SmallWide"),     TEXT("SM_SmallDigitalSign_01"),  TEXT("SM_FF_SignLabelFrame"),   TEXT("T_Icon_SignLabelFrame") },
		{ TEXT("Shop_SignLabel_SmallVeryWide"),   TEXT("SmallVeryWide"), TEXT("SM_SmallDigitalSign_01"),  TEXT("SM_FF_SignLabelFrame"),   TEXT("T_Icon_SignLabelFrame") },
	};
	for (const FShopSignSpec& S : kShopSignSpecs)
	{
		const FString BuildPath = FString::Printf(TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_%s.Build_StandaloneWidgetSign_%s_C"), S.Suffix, S.Suffix);
		const FString DescPath = FString::Printf(TEXT("/Game/FactoryGame/Buildable/Factory/SignDigital/Desc_StandaloneWidgetSign_%s.Desc_StandaloneWidgetSign_%s_C"), S.Suffix, S.Suffix);
		const FString MeshPath = FString::Printf(TEXT("/FantisFactory/Shop/Meshes/%s.%s"), S.CustomMeshStem, S.CustomMeshStem);
		const FString SmallIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_256.%s_256"), S.IconStem, S.IconStem);
		const FString BigIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_512.%s_512"), S.IconStem, S.IconStem);
		FFantisVisualOverride O = MakeTier3Override(
			S.Id,
			*BuildPath,
			*DescPath,
			S.VanillaMesh,
			*MeshPath,
			*SmallIconPath,
			*BigIconPath);
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_PoleHolder_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_SignPostHolder.SM_FF_SignPostHolder"));
		Items.Add(MoveTemp(O));
	}

	// Wave S7: Fantasy Doors, Doorways & All 9 Fantasy Windows + Per-Window Icons (25 BPs)
	struct FShopDoorSpec
	{
		const TCHAR* Id;
		const TCHAR* BuildPath;
		const TCHAR* DescPath;
		const TCHAR* IconStem;
	};
	static const FShopDoorSpec kShopDoorSpecs[] = {
		{ TEXT("Shop_DoorWall_Timber_Center"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_01.Build_Wall_Door_8x4_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Door_8x4_01.Desc_Wall_Door_8x4_01_C"),
		  TEXT("T_Icon_DoorWall_Timber_Center") },
		{ TEXT("Shop_DoorWall_Timber_Side"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_03.Build_Wall_Door_8x4_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Door_8x4_03.Desc_Wall_Door_8x4_03_C"),
		  TEXT("T_Icon_DoorWall_Timber_Side") },
		{ TEXT("Shop_DoorWall_Stone_Center"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_CDoor_8x4.Build_Wall_Concrete_CDoor_8x4_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_CDoor_8x4.Desc_Wall_Concrete_CDoor_8x4_C"),
		  TEXT("T_Icon_DoorWall_Stone_Center") },
		{ TEXT("Shop_DoorWall_Stone_Side"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_SDoor_8x4.Build_Wall_Concrete_SDoor_8x4_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_SDoor_8x4.Desc_Wall_Concrete_SDoor_8x4_C"),
		  TEXT("T_Icon_DoorWall_Stone_Side") },
		{ TEXT("Shop_DoorWall_Iron_Center"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_01_Steel.Build_Wall_Door_8x4_01_Steel_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Door_8x4_01_Steel.Desc_Wall_Door_8x4_01_Steel_C"),
		  TEXT("T_Icon_DoorWall_Iron_Center") },
		{ TEXT("Shop_DoorWall_Iron_Side"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Door_8x4_03_Steel.Build_Wall_Door_8x4_03_Steel_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Door_8x4_03_Steel.Desc_Wall_Door_8x4_03_Steel_C"),
		  TEXT("T_Icon_DoorWall_Iron_Side") },
		{ TEXT("Shop_DoorWall_SteelSet_Center"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_DoorC_01.Build_SteelWall_8x4_DoorC_01_C"),
		  nullptr,
		  nullptr },
		{ TEXT("Shop_DoorWall_SteelSet_Side"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_DoorS_01.Build_SteelWall_8x4_DoorS_01_C"),
		  nullptr,
		  nullptr },
	};
	for (const FShopDoorSpec& D : kShopDoorSpecs)
	{
		const FString SmallIconPath = D.IconStem ? FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_256.%s_256"), D.IconStem, D.IconStem) : FString();
		const FString BigIconPath = D.IconStem ? FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_512.%s_512"), D.IconStem, D.IconStem) : FString();
		FFantisVisualOverride O = MakeTier3Override(
			D.Id,
			D.BuildPath,
			D.DescPath ? D.DescPath : TEXT(""),
			TEXT("SM_Door_Basic_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_Door_Basic_01.SM_FF_Door_Basic_01"),
			*SmallIconPath,
			*BigIconPath);
		// Keep native PerInstanceCustomData[12]/[13] flowing to MM_VtxAnim_Door for sliding & lock rune state
		O.bBlockVanillaColoring = false;
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_InsetDoorway_01"),
			TEXT("/FantisFactory/Shop/Meshes/SM_FF_InsetDoorway_01.SM_FF_InsetDoorway_01"));
		Items.Add(MoveTemp(O));
	}

	struct FShopWindowSpec
	{
		const TCHAR* Id;
		const TCHAR* BuildPath;
		const TCHAR* DescPath;
		const TCHAR* VanillaMesh;
		const TCHAR* CustomMeshStem;
		const TCHAR* IconStem;
	};
	static const FShopWindowSpec kShopWindowSpecs[] = {
		// 4 Timber (Ficsit) Inset Windows
		{ TEXT("Shop_Window_Timber_01"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_01.Build_Wall_Window_8x4_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_01.Desc_Wall_Window_8x4_01_C"),
		  TEXT("SM_InsetWindow_8x4_01"), TEXT("SM_FF_InsetWindow_01"), TEXT("T_Icon_Window_Timber_01") },
		{ TEXT("Shop_Window_Timber_02"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_02.Build_Wall_Window_8x4_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_02.Desc_Wall_Window_8x4_02_C"),
		  TEXT("SM_InsetWindow_8x4_02"), TEXT("SM_FF_InsetWindow_02"), TEXT("T_Icon_Window_Timber_02") },
		{ TEXT("Shop_Window_Timber_03"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_03.Build_Wall_Window_8x4_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_03.Desc_Wall_Window_8x4_03_C"),
		  TEXT("SM_InsetWindow_8x4_03"), TEXT("SM_FF_InsetWindow_03"), TEXT("T_Icon_Window_Timber_03") },
		{ TEXT("Shop_Window_Timber_04"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_04.Build_Wall_Window_8x4_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_04.Desc_Wall_Window_8x4_04_C"),
		  TEXT("SM_InsetWindow_8x4_04"), TEXT("SM_FF_InsetWindow_04"), TEXT("T_Icon_Window_Timber_04") },

		// 4 Dressed Stone (Concrete) Inset Windows
		{ TEXT("Shop_Window_Stone_01"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_01.Build_Wall_Concrete_8x4_Window_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4_Window_01.Desc_Wall_Concrete_8x4_Window_01_C"),
		  TEXT("SM_InsetWindow_8x4_01"), TEXT("SM_FF_InsetWindow_01"), TEXT("T_Icon_Window_Stone_01") },
		{ TEXT("Shop_Window_Stone_02"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_02.Build_Wall_Concrete_8x4_Window_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4_Window_02.Desc_Wall_Concrete_8x4_Window_02_C"),
		  TEXT("SM_InsetWindow_8x4_02"), TEXT("SM_FF_InsetWindow_02"), TEXT("T_Icon_Window_Stone_02") },
		{ TEXT("Shop_Window_Stone_03"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_03.Build_Wall_Concrete_8x4_Window_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4_Window_03.Desc_Wall_Concrete_8x4_Window_03_C"),
		  TEXT("SM_InsetWindow_8x4_03"), TEXT("SM_FF_InsetWindow_03"), TEXT("T_Icon_Window_Stone_03") },
		{ TEXT("Shop_Window_Stone_04"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_04.Build_Wall_Concrete_8x4_Window_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4_Window_04.Desc_Wall_Concrete_8x4_Window_04_C"),
		  TEXT("SM_InsetWindow_8x4_04"), TEXT("SM_FF_InsetWindow_04"), TEXT("T_Icon_Window_Stone_04") },

		// 4 Steel / Iron Inset Windows (exact vanilla mesh indices: 01->01, 02->04, 03->02, 04->03)
		{ TEXT("Shop_Window_Iron_01"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_Window_01.Build_SteelWall_8x4_Window_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Desc_SteelWall_8x4_Window_01.Desc_SteelWall_8x4_Window_01_C"),
		  TEXT("SM_InsetWindow_8x4_01"), TEXT("SM_FF_InsetWindow_01"), TEXT("T_Icon_Window_Iron_01") },
		{ TEXT("Shop_Window_Iron_04"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_Window_02.Build_SteelWall_8x4_Window_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Desc_SteelWall_8x4_Window_02.Desc_SteelWall_8x4_Window_02_C"),
		  TEXT("SM_InsetWindow_8x4_04"), TEXT("SM_FF_InsetWindow_04"), TEXT("T_Icon_Window_Iron_04") },
		{ TEXT("Shop_Window_Iron_02"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_Window_03.Build_SteelWall_8x4_Window_03_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Desc_SteelWall_8x4_Window_03.Desc_SteelWall_8x4_Window_03_C"),
		  TEXT("SM_InsetWindow_8x4_02"), TEXT("SM_FF_InsetWindow_02"), TEXT("T_Icon_Window_Iron_02") },
		{ TEXT("Shop_Window_Iron_03"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Build_SteelWall_8x4_Window_04.Build_SteelWall_8x4_Window_04_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Desc_SteelWall_8x4_Window_04.Desc_SteelWall_8x4_Window_04_C"),
		  TEXT("SM_InsetWindow_8x4_03"), TEXT("SM_FF_InsetWindow_03"), TEXT("T_Icon_Window_Iron_03") },

		// 5 Standalone Full-Width Frame Windows (note Thin_01 uses vanilla SM_Wall_Window_Thin_8x4_02 & Thin_02 uses _01)
		{ TEXT("Shop_WindowFrame_Angled"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_05.Build_Wall_Window_8x4_05_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_05.Desc_Wall_Window_8x4_05_C"),
		  TEXT("SM_Wall_Window_8x4_05"), TEXT("SM_FF_WindowFrame_Angled"), TEXT("T_Icon_WindowFrame_Angled") },
		{ TEXT("Shop_WindowFrame_Honeycomb"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_06.Build_Wall_Window_8x4_06_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_06.Desc_Wall_Window_8x4_06_C"),
		  TEXT("SM_Wall_Window_8x4_06"), TEXT("SM_FF_WindowFrame_Honeycomb"), TEXT("T_Icon_WindowFrame_Honeycomb") },
		{ TEXT("Shop_WindowFrame_Triple"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_07.Build_Wall_Window_8x4_07_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_07.Desc_Wall_Window_8x4_07_C"),
		  TEXT("SM_Wall_Window_8x4_07"), TEXT("SM_FF_WindowFrame_Triple"), TEXT("T_Icon_WindowFrame_Triple") },
		{ TEXT("Shop_WindowFrame_Full"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_01.Build_Wall_Window_Thin_8x4_01_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_Thin_8x4_01.Desc_Wall_Window_Thin_8x4_01_C"),
		  TEXT("SM_Wall_Window_Thin_8x4_02"), TEXT("SM_FF_WindowFrame_Full"), TEXT("T_Icon_WindowFrame_Full") },
		{ TEXT("Shop_WindowFrame_Hex"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_02.Build_Wall_Window_Thin_8x4_02_C"),
		  TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_Thin_8x4_02.Desc_Wall_Window_Thin_8x4_02_C"),
		  TEXT("SM_Wall_Window_Thin_8x4_01"), TEXT("SM_FF_WindowFrame_Hex"), TEXT("T_Icon_WindowFrame_Hex") },
	};
	for (const FShopWindowSpec& W : kShopWindowSpecs)
	{
		const FString MeshPath = FString::Printf(TEXT("/FantisFactory/Shop/Meshes/%s.%s"), W.CustomMeshStem, W.CustomMeshStem);
		const FString SmallIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_256.%s_256"), W.IconStem, W.IconStem);
		const FString BigIconPath = FString::Printf(TEXT("/FantisFactoryIcons/Shop/Icons/%s_512.%s_512"), W.IconStem, W.IconStem);
		Items.Add(MakeTier3Override(
			W.Id,
			W.BuildPath,
			W.DescPath,
			W.VanillaMesh,
			*MeshPath,
			*SmallIconPath,
			*BigIconPath));
	}

	// ---------------------------------------------------------------------------
	// Tier 6 (Grand Railways, High-Pressure Mithril Conduits & Tier 6 MAM)
	// ---------------------------------------------------------------------------
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_MithrilPipeMk2"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Build_PipelineMK2.Build_PipelineMK2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Desc_PipelineMK2.Desc_PipelineMK2_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_MithrilPipe_Mk2.SM_FF_MithrilPipe_Mk2"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_256.T_Icon_MithrilPipe_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_512.T_Icon_MithrilPipe_Mk2_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_CleanMithrilPipeMk2"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Build_PipelineMK2_NoIndicator.Build_PipelineMK2_NoIndicator_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipelineMk2/Desc_PipelineMK2_NoIndicator.Desc_PipelineMK2_NoIndicator_C"),
			TEXT("SM_Pipe"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_MithrilPipe_Mk2.SM_FF_MithrilPipe_Mk2"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_256.T_Icon_MithrilPipe_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2_512.T_Icon_MithrilPipe_Mk2_512"));
		O.bPatchPipelineSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_ArcanePressurePumpMk2"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePumpMk2/Build_PipelinePumpMk2.Build_PipelinePumpMk2_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/PipePumpMk2/Desc_PipelinePumpMK2.Desc_PipelinePumpMK2_C"),
			TEXT("SM_PipePumpMk2_01"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_ArcanePressurePump_Mk2.SM_FF_ArcanePressurePump_Mk2"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePressurePump_Mk2_256.T_Icon_ArcanePressurePump_Mk2_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePressurePump_Mk2_512.T_Icon_ArcanePressurePump_Mk2_512"));
		O.HideVanillaMeshNames = { TEXT("SM_PowerPoleWall_MK1") };
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_RunedRailTrack"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Build_RailroadTrack.Build_RailroadTrack_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Desc_RailroadTrack.Desc_RailroadTrack_C"),
			TEXT("SM_TrainTrack_02"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RunedRailTrack.SM_FF_RunedRailTrack"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedRailTrack_256.T_Icon_RunedRailTrack_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_RunedRailTrack_512.T_Icon_RunedRailTrack_512"));
		O.bPatchRailroadTrackSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_RunedRailTrackIntegrated"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Track/Build_RailroadTrackIntegrated.Build_RailroadTrackIntegrated_C"),
			TEXT(""),
			TEXT("SM_TrainTrack_02"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RunedRailTrack.SM_FF_RunedRailTrack"),
			TEXT(""),
			TEXT(""));
		O.bPatchRailroadTrackSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_GrandRailwayTerminal"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainStation.Build_TrainStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Desc_TrainStation.Desc_TrainStation_C"),
			TEXT("SM_Trainstation_01"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_GrandRailwayTerminal.SM_FF_GrandRailwayTerminal"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandRailwayTerminal_256.T_Icon_GrandRailwayTerminal_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_GrandRailwayTerminal_512.T_Icon_GrandRailwayTerminal_512"));
		O.bVerifyLadderOverlap = true;
		O.bOverrideProductionIndicatorTransform = true;
		O.ProductionIndicatorRelativeLocation = FVector(-240.0, -1718.0, 620.0);
		O.ProductionIndicatorRelativeRotation = FRotator::ZeroRotator;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_SolidFreightPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStation.Build_TrainDockingStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Desc_TrainDockingStation.Desc_TrainDockingStation_C"),
			TEXT("SM_DockingPlatform_01"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_SolidFreightPlatform.SM_FF_SolidFreightPlatform"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_SolidFreightPlatform_256.T_Icon_SolidFreightPlatform_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_SolidFreightPlatform_512.T_Icon_SolidFreightPlatform_512"));
		O.HideVanillaMeshNames = { TEXT("SM_DockingPlatform_SKProxy_01"), TEXT("SM_DockingContainer_01") };
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_DockingPlatform_01") };
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_Freight_Cargo"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FreightCargoCrate.SM_FF_FreightCargoCrate"));
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_FluidFreightPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStationLiquid.Build_TrainDockingStationLiquid_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Desc_TrainDockingStationLiquid.Desc_TrainDockingStationLiquid_C"),
			TEXT("SM_DockingPlatform_02"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FluidFreightPlatform.SM_FF_FluidFreightPlatform"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_FluidFreightPlatform_256.T_Icon_FluidFreightPlatform_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_FluidFreightPlatform_512.T_Icon_FluidFreightPlatform_512"));
		O.HideVanillaMeshNames = { TEXT("SM_DockingPlatform_SKProxy_01"), TEXT("SM_DockingContainerLiquid_01") };
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_DockingPlatform_01") };
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_Freight_Fuel"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FreightCargoTank.SM_FF_FreightCargoTank"));
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_StoneRailPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty.Build_TrainPlatformEmpty_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Desc_TrainPlatformEmpty.Desc_TrainPlatformEmpty_C"),
			TEXT("SM_TrainPlatformEmpty"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_StoneRailPlatform.SM_FF_StoneRailPlatform"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_StoneRailPlatform_256.T_Icon_StoneRailPlatform_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_StoneRailPlatform_512.T_Icon_StoneRailPlatform_512"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_CatwalkRailPlatform"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty_02.Build_TrainPlatformEmpty_02_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Desc_TrainPlatformEmpty_02.Desc_TrainPlatformEmpty_02_C"),
			TEXT("SM_TrainPlatformEmpty"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_StoneRailPlatform.SM_FF_StoneRailPlatform"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CatwalkRailPlatform_256.T_Icon_CatwalkRailPlatform_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_CatwalkRailPlatform_512.T_Icon_CatwalkRailPlatform_512"));
		O.SecondaryMeshReplacements.Add(
			TEXT("SM_TrainCatwalk_02"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_CatwalkRailPlatform.SM_FF_CatwalkRailPlatform"));
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_ArcaneBlockSemaphore"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Build_RailroadBlockSignal.Build_RailroadBlockSignal_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Desc_RailroadBlockSignal.Desc_RailroadBlockSignal_C"),
			TEXT("SM_TrainSignalType01_01"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_ArcaneBlockSemaphore_R.SM_FF_ArcaneBlockSemaphore_R"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneBlockSemaphore_256.T_Icon_ArcaneBlockSemaphore_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcaneBlockSemaphore_512.T_Icon_ArcaneBlockSemaphore_512"));
		O.LeftHandedSignalMeshPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_ArcaneBlockSemaphore_L.SM_FF_ArcaneBlockSemaphore_L");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_ArcanePathSemaphore"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Build_RailroadPathSignal.Build_RailroadPathSignal_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Train/Signal/Desc_RailroadPathSignal.Desc_RailroadPathSignal_C"),
			TEXT("SM_TrainSignalType02_01"),
			TEXT("/FantisFactory/Tier06/Meshes/SM_FF_ArcanePathSemaphore_R.SM_FF_ArcanePathSemaphore_R"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePathSemaphore_256.T_Icon_ArcanePathSemaphore_256"),
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_ArcanePathSemaphore_512.T_Icon_ArcanePathSemaphore_512"));
		O.LeftHandedSignalMeshPath = TEXT("/FantisFactory/Tier06/Meshes/SM_FF_ArcanePathSemaphore_L.SM_FF_ArcanePathSemaphore_L");
		Items.Add(MoveTemp(O));
	}
	Items.Add(MakeTier3Override(
		TEXT("Stage6_IronBufferStop"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/EndStop/Build_RailroadEndStop.Build_RailroadEndStop_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/Train/EndStop/Desc_RailroadEndStop.Desc_RailroadEndStop_C"),
		TEXT("SM_RailwayEndStop_01"),
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_IronBufferStop.SM_FF_IronBufferStop"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_IronBufferStop_256.T_Icon_IronBufferStop_256"),
		TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_IronBufferStop_512.T_Icon_IronBufferStop_512")));
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_ArcaneProgrammableSplitter"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterProgrammable/Build_ConveyorAttachmentSplitterProgrammable.Build_ConveyorAttachmentSplitterProgrammable_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterProgrammable/Desc_ConveyorAttachmentSplitterProgrammable.Desc_ConveyorAttachmentSplitterProgrammable_C"),
			TEXT("SM_ProgSplitter_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ArcaneProgrammableSplitter.SM_FF_ArcaneProgrammableSplitter"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableSplitter_256.T_Icon_ArcaneProgrammableSplitter_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableSplitter_512.T_Icon_ArcaneProgrammableSplitter_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_ArcaneProgrammableLiftSplitter"),
			TEXT("/Game/FactoryGame/Buildable/Factory/CA_SplitterLiftProgrammable/Build_ConveyorAttachmentSplitterProgrammableLift.Build_ConveyorAttachmentSplitterProgrammableLift_C"),
			TEXT(""),
			TEXT("SM_ProgSplitterLift_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_ArcaneProgrammableLiftSplitter.SM_FF_ArcaneProgrammableLiftSplitter"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableLiftSplitter_256.T_Icon_ArcaneProgrammableLiftSplitter_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_ArcaneProgrammableLiftSplitter_512.T_Icon_ArcaneProgrammableLiftSplitter_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_AstralScryingSpire"),
			TEXT("/Game/FactoryGame/Buildable/Factory/RadarTower/Build_RadarTower.Build_RadarTower_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/RadarTower/Desc_RadarTower.Desc_RadarTower_C"),
			TEXT("RadarTower_static"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_AstralScryingSpire.SM_FF_AstralScryingSpire"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralScryingSpire_256.T_Icon_AstralScryingSpire_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralScryingSpire_512.T_Icon_AstralScryingSpire_512"));
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage6_AstralPowerAugmenter"),
			TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/Build_AlienPowerBuilding.Build_AlienPowerBuilding_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/Desc_AlienPowerBuilding.Desc_AlienPowerBuilding_C"),
			TEXT("SM_AlienPower_01"),
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_AstralPowerAugmenter.SM_FF_AstralPowerAugmenter"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralPowerAugmenter_256.T_Icon_AstralPowerAugmenter_256"),
			TEXT("/FantisFactoryIcons/MAM/Icons/T_Icon_AstralPowerAugmenter_512.T_Icon_AstralPowerAugmenter_512"));
		O.HideVanillaMeshNames = { TEXT("SM_AlienPower_proxy") };
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_AlienPower_01") };
		O.SuppressVfxPropertyNames = { TEXT("mVFX_VentSmoke") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	// Tier 7 & Tier 8 Visual Overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage7_AlchemicalCalcinator"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Build_Blender.Build_Blender_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Desc_Blender.Desc_Blender_C"),
			TEXT("SM_Blender_01"),
			TEXT("/FantisFactory/Tier07/Meshes/SM_FF_AlchemicalCalcinator.SM_FF_AlchemicalCalcinator"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AlchemicalCalcinator_256.T_Icon_AlchemicalCalcinator_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_AlchemicalCalcinator_512.T_Icon_AlchemicalCalcinator_512"));
		O.HideVanillaMeshNames = { TEXT("SM_Blender_VAT"), TEXT("SM_Blender_Mixer_01") };
		O.SuppressVfxPropertyNames = { TEXT("mFluidParticles_01"), TEXT("mSplash_VFX"), TEXT("mLiquidMesh") };
		O.bDisableVatVfx = true;
		O.bDisableVatSfx = true;
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage7_LevitationBeltMk5"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk5/Build_ConveyorBeltMk5.Build_ConveyorBeltMk5_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk5/Desc_ConveyorBeltMk5.Desc_ConveyorBeltMk5_C"),
			TEXT("SM_ConveyorBelt_Mk5"),
			TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationBelt_Mk5.SM_FF_LevitationBelt_Mk5"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationBelt_Mk5_256.T_Icon_LevitationBelt_Mk5_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationBelt_Mk5_512.T_Icon_LevitationBelt_Mk5_512"));
		O.bPatchConveyorBeltSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage7_LevitationLiftMk5"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk5/Build_ConveyorLiftMk5.Build_ConveyorLiftMk5_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk5/Desc_ConveyorLiftMk5.Desc_ConveyorLiftMk5_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Bottom.SM_FF_LevitationLift_Bottom"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationLift_Mk5_256.T_Icon_LevitationLift_Mk5_256"),
			TEXT("/FantisFactoryIcons/Tier07/Icons/T_Icon_LevitationLift_Mk5_512.T_Icon_LevitationLift_Mk5_512"));
		O.bPatchConveyorLiftMeshes = true;
		O.LiftBottomMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Bottom.SM_FF_LevitationLift_Bottom");
		O.LiftMidMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Mid.SM_FF_LevitationLift_Mid");
		O.LiftHalfMidMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_HalfMid.SM_FF_LevitationLift_HalfMid");
		O.LiftTopMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Top.SM_FF_LevitationLift_Top");
		O.LiftBellowMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Bellow.SM_FF_LevitationLift_Bellow");
		O.LiftShelfMeshPath = TEXT("/FantisFactory/Tier07/Meshes/SM_FF_LevitationLift_Shelf.SM_FF_LevitationLift_Shelf");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_ManaCoreReactor"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorNuclear/Build_GeneratorNuclear.Build_GeneratorNuclear_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorNuclear/Desc_GeneratorNuclear.Desc_GeneratorNuclear_C"),
			TEXT("SM_Generator_Nuclear"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_ManaCoreReactor.SM_FF_ManaCoreReactor"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ManaCoreReactor_256.T_Icon_ManaCoreReactor_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ManaCoreReactor_512.T_Icon_ManaCoreReactor_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_Generator_Nuclear") };
		O.bRelocateChimneyVfx = true;
		O.ChimneyVfxActorLocation = FVector(0.0, 0.0, 3550.0);
		O.SuppressVfxPropertyNames = { TEXT("mSM_SmokeLOD"), TEXT("NuclearVFX_GPU_Temp") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_ArcaneFamiliarRookery"),
			TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/Build_DroneStation.Build_DroneStation_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/Desc_DroneStation.Desc_DroneStation_C"),
			TEXT("SM_DroneStation_01"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_ArcaneFamiliarRookery.SM_FF_ArcaneFamiliarRookery"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneFamiliarRookery_256.T_Icon_ArcaneFamiliarRookery_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_ArcaneFamiliarRookery_512.T_Icon_ArcaneFamiliarRookery_512"));
		O.HideVanillaMeshNames = { TEXT("SM_Input_01"), TEXT("SM_Output_01"), TEXT("SM_RO_DroneStationPlane_01") };
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_DroneStation_01") };
		O.SuppressVfxPropertyNames = { TEXT("P_ChimneySmoke_01"), TEXT("P_CoolingTank_01"), TEXT("P_SideHeat_01"), TEXT("P_SideHeat_02") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_LeyWellResonator"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FrackingSmasher/Build_FrackingSmasher.Build_FrackingSmasher_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FrackingSmasher/Desc_FrackingSmasher.Desc_FrackingSmasher_C"),
			TEXT("SM_Fracker_01"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_LeyWellResonator.SM_FF_LeyWellResonator"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellResonator_256.T_Icon_LeyWellResonator_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellResonator_512.T_Icon_LeyWellResonator_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_Fracker_01") };
		O.bSuppressDecoratorFogPlanes = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_LeyWellTap"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FrackingExtractor/Build_FrackingExtractor.Build_FrackingExtractor_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/FrackingExtractor/Desc_FrackingExtractor.Desc_FrackingExtractor_C"),
			TEXT("SM_FrackerExtractor_01"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_LeyWellTap.SM_FF_LeyWellTap"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellTap_256.T_Icon_LeyWellTap_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_LeyWellTap_512.T_Icon_LeyWellTap_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_RunedDeepBoreMk3"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk3/Build_MinerMk3.Build_MinerMk3_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk3/Desc_MinerMk3.Desc_MinerMk3_C"),
			TEXT("Miner_Mk3_Static"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunedDeepBoreMk3.SM_FF_RunedDeepBoreMk3"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedDeepBoreMk3_256.T_Icon_RunedDeepBoreMk3_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunedDeepBoreMk3_512.T_Icon_RunedDeepBoreMk3_512"));
		O.bOwnClassBlueprintOnly = true;
		O.SecondaryMeshReplacements.Add(TEXT("MinerMk2_static"), TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunedDeepBoreMk3.SM_FF_RunedDeepBoreMk3"));
		O.SecondaryMeshReplacements.Add(TEXT("SM_FF_DeepCoreDrill"), TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunedDeepBoreMk3.SM_FF_RunedDeepBoreMk3"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_MinerMk2"), TEXT("SK_MinerMk3"), TEXT("SK_Miner_Mk3") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.bOverrideProductionIndicatorTransform = true;
		O.ProductionIndicatorRelativeLocation = FVector(0.0, 764.8, 250.0);
		O.ProductionIndicatorRelativeRotation = FRotator(0.0, 180.0, 0.0);
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage8_RunicResonanceMonolith"),
			TEXT("/Game/FactoryGame/Buildable/Factory/HadronCollider/Build_HadronCollider.Build_HadronCollider_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/HadronCollider/Desc_HadronCollider.Desc_HadronCollider_C"),
			TEXT("SM_HadronCollider_01"),
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunicResonanceMonolith.SM_FF_RunicResonanceMonolith"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicResonanceMonolith_256.T_Icon_RunicResonanceMonolith_256"),
			TEXT("/FantisFactoryIcons/Tier08/Icons/T_Icon_RunicResonanceMonolith_512.T_Icon_RunicResonanceMonolith_512"));
		O.HideVanillaMeshNames = { TEXT("SM_HC_Spool_01"), TEXT("SM_HC_Spool_02"), TEXT("SM_Input_01"), TEXT("SM_Output_01"), TEXT("SM_Pipe_InPut_01") };
		O.bHideOtherVanillaStaticMeshes = true;
		O.SuppressVfxPropertyNames = { TEXT("m_Production_VFX") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	// Tier 9 Ascendant Arcana Visual Overrides
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_CelestialAltar"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Converter/Build_Converter.Build_Converter_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Converter/Desc_Converter.Desc_Converter_C"),
			TEXT("SM_Converter_01"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_CelestialAltar.SM_FF_CelestialAltar"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CelestialAltar_256.T_Icon_CelestialAltar_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_CelestialAltar_512.T_Icon_CelestialAltar_512"));
		O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_CelestialAltar_VfxProxy.SM_FF_CelestialAltar_VfxProxy");
		O.HideVanillaMeshNames = { TEXT("SM_VAT_Converter") };
		O.bDisableVatVfx = true;
		O.bDisableVatSfx = true;
		O.bSuppressDecoratorFogPlanes = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_ArcaneSingularityForge"),
			TEXT("/Game/FactoryGame/Buildable/Factory/QuantumEncoder/Build_QuantumEncoder.Build_QuantumEncoder_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/QuantumEncoder/Desc_QuantumEncoder.Desc_QuantumEncoder_C"),
			TEXT("SM_QuantumEncoder_01"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_ArcaneSingularityForge.SM_FF_ArcaneSingularityForge"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneSingularityForge_256.T_Icon_ArcaneSingularityForge_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_ArcaneSingularityForge_512.T_Icon_ArcaneSingularityForge_512"));
		O.HideVanillaSkeletalMeshNames = { TEXT("SK_QuantumEncoder_01") };
		O.bSuppressDecoratorFogPlanes = true;
		O.bVerifyLadderOverlap = true;
		O.ReplacementLegMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg");
		O.ReplacementFootMeshPath = TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot");
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_MainAstralGate"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Build_Portal.Build_Portal_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Desc_Portal.Desc_Portal_C"),
			TEXT("SM_Portal_A_01"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_MainAstralGate.SM_FF_MainAstralGate"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_MainAstralGate_256.T_Icon_MainAstralGate_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_MainAstralGate_512.T_Icon_MainAstralGate_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_SatelliteAstralGate"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Build_PortalSatellite.Build_PortalSatellite_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/Portal/Desc_PortalSatellite.Desc_PortalSatellite_C"),
			TEXT("SM_Portal_B_01"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SatelliteAstralGate.SM_FF_SatelliteAstralGate"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SatelliteAstralGate_256.T_Icon_SatelliteAstralGate_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_SatelliteAstralGate_512.T_Icon_SatelliteAstralGate_512"));
		O.bSuppressDecoratorFogPlanes = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_AstralConduitBeltMk6"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk6/Build_ConveyorBeltMk6.Build_ConveyorBeltMk6_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk6/Desc_ConveyorBeltMk6.Desc_ConveyorBeltMk6_C"),
			TEXT("SM_ConveyorBelt_Mk6"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralConduitBelt_Mk6.SM_FF_AstralConduitBelt_Mk6"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralConduitBelt_Mk6_256.T_Icon_AstralConduitBelt_Mk6_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralConduitBelt_Mk6_512.T_Icon_AstralConduitBelt_Mk6_512"));
		O.bPatchConveyorBeltSplineMesh = true;
		Items.Add(MoveTemp(O));
	}
	{
		FFantisVisualOverride O = MakeTier3Override(
			TEXT("Stage9_AstralLightLiftMk6"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk6/Build_ConveyorLiftMk6.Build_ConveyorLiftMk6_C"),
			TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorLiftMk6/Desc_ConveyorLiftMk6.Desc_ConveyorLiftMk6_C"),
			TEXT("SM_ConveyorLift_Bottom_01"),
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Bottom.SM_FF_AstralLightLift_Bottom"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralLightLift_Mk6_256.T_Icon_AstralLightLift_Mk6_256"),
			TEXT("/FantisFactoryIcons/Tier09/Icons/T_Icon_AstralLightLift_Mk6_512.T_Icon_AstralLightLift_Mk6_512"));
		O.bPatchConveyorLiftMeshes = true;
		O.LiftBottomMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Bottom.SM_FF_AstralLightLift_Bottom");
		O.LiftMidMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Mid.SM_FF_AstralLightLift_Mid");
		O.LiftHalfMidMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_HalfMid.SM_FF_AstralLightLift_HalfMid");
		O.LiftTopMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Top.SM_FF_AstralLightLift_Top");
		O.LiftBellowMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Bellow.SM_FF_AstralLightLift_Bellow");
		O.LiftShelfMeshPath = TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralLightLift_Shelf.SM_FF_AstralLightLift_Shelf");
		Items.Add(MoveTemp(O));
	}

	static const FName kVatSfxDisabledIds[] = {
		FName(TEXT("Stage0_StoneBloomery")),
		FName(TEXT("Stage0_TimberSawmill")),
		FName(TEXT("Stage0_HearthBurner")),
		FName(TEXT("Stage0_HubHearthBurner")),
		FName(TEXT("Stage2_CobbleGearMason")),
		FName(TEXT("Stage3_BrassFoundry")),
		FName(TEXT("Stage3_WaterWheelPump")),
		FName(TEXT("Stage4_ClockworkGrandAssembler")),
	};
	for (FFantisVisualOverride& Item : Items)
	{
		for (const FName DisableId : kVatSfxDisabledIds)
		{
			if (Item.Id == DisableId)
			{
				Item.bDisableVatSfx = true;
				break;
			}
		}
	}

	return Items;
	}();
	return Overrides;
}

#if !UE_SERVER
static IConsoleObject* GSpawnTitleScreenCmd = nullptr;

static void SpawnTitleScreenDiorama(const TArray<FString>& Args, UWorld* World)
{
	if (!World)
	{
		return;
	}
	AFGBuildableSubsystem* Subsystem = AFGBuildableSubsystem::Get(World);
	if (!Subsystem)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("ff.SpawnTitleScreen: AFGBuildableSubsystem unavailable (load into a playable save first)."));
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Yellow, TEXT("Load into a playable save first, then run ff.SpawnTitleScreen"));
		}
		return;
	}

	const bool bUseWorldCoords = Args.ContainsByPredicate([](const FString& Arg)
	{
		return Arg.Equals(TEXT("world"), ESearchCase::IgnoreCase);
	});

	APlayerController* PC = World->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const FVector Origin = bUseWorldCoords
		? FVector(446.4059, -174416.67, 395.50705)
		: (Pawn ? Pawn->GetActorLocation() : FVector(0.0, 0.0, 2000.0));

	TArray<TSubclassOf<AFGBuildable>> LoadedClasses;
	LoadedClasses.SetNum(UE_ARRAY_COUNT(GTitleDioramaClasses));
	for (int32 i = 0; i < UE_ARRAY_COUNT(GTitleDioramaClasses); ++i)
	{
		LoadedClasses[i] = LoadClass<AFGBuildable>(nullptr, GTitleDioramaClasses[i]);
		if (!LoadedClasses[i])
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("ff.SpawnTitleScreen: Failed to load class %s"), GTitleDioramaClasses[i]);
		}
	}

	int32 Spawned = 0;
	for (const FTitleDioramaItem& Item : GTitleDioramaItems)
	{
		if (Item.ClassIdx >= LoadedClasses.Num() || !LoadedClasses[Item.ClassIdx])
		{
			continue;
		}
		const FTransform Xform(
			FRotator(Item.Pitch, Item.Yaw, Item.Roll).Quaternion(),
			Origin + FVector(Item.X, Item.Y, Item.Z));
		if (AFGBuildable* Buildable = Subsystem->BeginSpawnBuildable(LoadedClasses[Item.ClassIdx], Xform))
		{
			Buildable->FinishSpawning(Xform);
			++Spawned;
		}
	}

	if (!bUseWorldCoords && PC)
	{
		PC->SetControlRotation(FRotator(18.16f, 66.62f, 0.0f));
	}

	const FString Msg = FString::Printf(
		TEXT("ff.SpawnTitleScreen: Spawned %d buildables at (%.0f, %.0f, %.0f). Press P for Photo Mode or Esc -> Save."),
		Spawned, Origin.X, Origin.Y, Origin.Z);
	UE_LOG(LogFantisFactory, Log, TEXT("%s"), *Msg);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(-1, 8.0f, FColor::Green, Msg);
	}
}

static IConsoleObject* GTestBifrostCmd = nullptr;

static void HandleTestBifrostCommand(const TArray<FString>& Args, UWorld* World)
{
	if (!IsValid(World) || !World->IsGameWorld() || IsRunningDedicatedServer())
	{
		return;
	}

	if (Args.Num() > 0)
	{
		if (Args[0].Equals(TEXT("reset"), ESearchCase::IgnoreCase))
		{
			GForcedSkyRuneStageOverride = -1;
		}
		else if (Args[0].IsNumeric())
		{
			GForcedSkyRuneStageOverride = FMath::Clamp(FCString::Atoi(*Args[0]), 0, 5);
		}
	}

	const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
	const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
	FFantisVisualPatcher::RefreshSkyRunicCircles(World, CurPhase);

	int32 Fired = 0;
	for (TActorIterator<AFGBuildableSpaceElevator> It(World); It; ++It)
	{
		if (AFGBuildableSpaceElevator* Elev = *It)
		{
			FFantisVisualPatcher::TriggerSpireBifrostSequence(Elev, 15.5f, true);
			++Fired;
		}
	}

	const FString Msg = FString::Printf(
		TEXT("ff.TestBifrost: Triggered %d Spire(s), StageOverride=%d."),
		Fired,
		GForcedSkyRuneStageOverride);
	UE_LOG(LogFantisFactory, Log, TEXT("%s"), *Msg);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Cyan, Msg);
	}
}

static IConsoleObject* GTestFinaleCmd = nullptr;

static void HandleTestFinaleCommand(const TArray<FString>& Args, UWorld* World)
{
	if (!IsValid(World) || !World->IsGameWorld() || IsRunningDedicatedServer())
	{
		return;
	}

	if (Args.Num() > 0)
	{
		if (Args[0].Equals(TEXT("stop"), ESearchCase::IgnoreCase))
		{
			FFantisVisualPatcher::StopPhase5GrandFinale();
			GForcedSkyRuneStageOverride = -1;
			const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
			const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
			FFantisVisualPatcher::RefreshSkyRunicCircles(World, CurPhase);
			return;
		}
		if (Args[0].Equals(TEXT("portal"), ESearchCase::IgnoreCase))
		{
			GForcedSkyRuneStageOverride = 5;
			const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
			const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
			FFantisVisualPatcher::RefreshSkyRunicCircles(World, CurPhase);
			return;
		}
		if (Args[0].IsNumeric())
		{
			const float StartSec = FMath::Clamp(FCString::Atof(*Args[0]), 0.0f, 124.5f);
			FFantisVisualPatcher::StartPhase5GrandFinale(World, StartSec, true);
			return;
		}
	}

	FFantisVisualPatcher::StartPhase5GrandFinale(World, 0.0f, true);
}
#endif

void FFantisVisualPatcher::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || GbHooksInstalled)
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
	GBuildableAfterBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildable,
		BeginPlay,
		[](AFGBuildable* Self)
		{
			OnBuildableAfterBeginPlay(Self);
		});
	GCreateAttachmentPointsHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildable::CreateAttachmentPointsFromComponents,
		[](const AFGBuildable* Self, TArray<FFGAttachmentPoint>& OutPoints, AActor* Owner)
		{
			if (IsValid(Self))
			{
				FantisWalkwaySnap::PatchAttachmentPointsForClass(Self->GetClass(), OutPoints, Owner);
			}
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
	GGamePhaseCompletedHandle = SUBSCRIBE_METHOD_AFTER(
		AFGGamePhaseManager::SetGameIsCompleted,
		[](AFGGamePhaseManager* Self, bool /*bSuppressNarrativeMessages*/)
		{
			RefreshSpirePhaseVisuals(Self);
		});
	GDropPodBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGDropPod,
		BeginPlay,
		[](AFGDropPod* Self)
		{
			OnDropPodBeginPlay(Self);
		});
	GCrashSiteDebrisActorBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGCrashSiteDebrisActor,
		BeginPlay,
		[](AFGCrashSiteDebrisActor* Self)
		{
			OnCrashSiteDebrisActorBeginPlay(Self);
		});
	GCrashSiteDebrisBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGCrashSiteBaseActor,
		BeginPlay,
		[](AFGCrashSiteBaseActor* Self)
		{
			if (AFGCrashSiteDebris* Debris = Cast<AFGCrashSiteDebris>(Self))
			{
				OnCrashSiteDebrisBeginPlay(Debris);
			}
		});
	GLevelAddedToWorldHandle = FWorldDelegates::LevelAddedToWorld.AddLambda(
		[](ULevel* Level, UWorld* World)
		{
			SweepLevelCrashSitesAndPickups(Level, World);
		});
	GElevatorCabinBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGElevatorCabin,
		BeginPlay,
		[](AFGElevatorCabin* Self)
		{
			OnElevatorCabinBeginPlay(Self);
		});

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		GStartProductionEffectsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableFactory::TryStartProductionLoopEffects,
			[](AFGBuildableFactory* Self, bool bDidStartProducing)
			{
				OnFactoryProductionEffectsStarted(Self, bDidStartProducing);
			});
		GStartIdlingEffectsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableFactory::TryStartIdlingLoopEffects,
			[](AFGBuildableFactory* Self, bool /*bDidGainPower*/)
			{
				OnFactoryProductionEffectsStarted(Self, false);
			});
		GStopProductionEffectsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableFactory::TryStopProductionLoopEffects,
			[](AFGBuildableFactory* Self, bool /*bDidStopProducing*/)
			{
				OnFactoryProductionEffectsStarted(Self, false);
			});
		GBeltSetupAbstractInstancesHandle = SUBSCRIBE_UOBJECT_METHOD(
			AFGBuildableConveyorBelt,
			SetupAbstractInstances,
			[](auto& Scope, const AFGBuildableConveyorBelt* Self, const FFactoryCustomizationData& CustomizationData)
			{
				TArray<FInstanceData> Instances = Scope(Self, CustomizationData);
				NeutralizeUnpaintedSplineInstances(CustomizationData, Instances);
				Scope.Override(Instances);
			});
		GPipeSetupAbstractInstancesHandle = SUBSCRIBE_UOBJECT_METHOD(
			AFGBuildablePipeBase,
			SetupAbstractInstances,
			[](auto& Scope, const AFGBuildablePipeBase* Self, const FFactoryCustomizationData& CustomizationData)
			{
				TArray<FInstanceData> Instances = Scope(Self, CustomizationData);
				NeutralizeUnpaintedSplineInstances(CustomizationData, Instances);
				Scope.Override(Instances);
			});
		// Significance transitions are handled via TryStart*/TryStop* + AFGBuildable::BeginPlay (ThisAdjustment == 0);
		// never hook secondary-base IFGSignificanceInterface methods via SML on Win64.
		auto RefreshEquipmentBySubclass = [](AFGEquipment* Equipment, bool bRequestedVisible)
		{
			if (!IsValid(Equipment))
			{
				return;
			}
			if (AFGCharacterPlayer* InstigatorChar = Equipment->GetInstigatorCharacter())
			{
				PatchPioneerHandsVisuals(InstigatorChar);
			}
			const bool bShow = bRequestedVisible && Equipment->IsEquipped() && !Equipment->IsHidden();
			if (AFGBuildGun* BuildGun = Cast<AFGBuildGun>(Equipment))
			{
				PatchBuildGunVisuals(BuildGun, bShow);
			}
			else if (AFGEquipmentStunSpear* StunSpear = Cast<AFGEquipmentStunSpear>(Equipment))
			{
				PatchWardingRodVisuals(StunSpear, bShow);
			}
			else if (AFGPortableMinerDispenser* MinerDispenser = Cast<AFGPortableMinerDispenser>(Equipment))
			{
				PatchHandheldPortableMiner(MinerDispenser, bShow);
			}
			else
			{
				PatchMamEquipmentVisuals(Equipment, bShow);
			}
		};
		GBuildGunBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			BeginPlay,
			[](AFGBuildGun* Self)
			{
				if (IsValid(Self))
				{
					PatchBuildGunVisuals(Self, Self->IsEquipped() && !Self->IsHidden());
				}
			});
		GBuildGunEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			Equip,
			[](AFGBuildGun* Self, AFGCharacterPlayer* /*Character*/)
			{
				PatchBuildGunVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GBuildGunUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			UnEquip,
			[](AFGBuildGun* Self)
			{
				PatchBuildGunVisuals(Self, false);
			});
		GBuildGunGotoDismantleHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			GotoDismantleState,
			[](AFGBuildGun* Self)
			{
				PatchBuildGunVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GBuildGunGotoBuildHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			GotoBuildState,
			[](AFGBuildGun* Self, TSubclassOf<UFGRecipe> /*Recipe*/)
			{
				PatchBuildGunVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GBuildGunGotoPaintHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			GotoPaintState,
			[](AFGBuildGun* Self, TSubclassOf<UFGCustomizationRecipe> /*CustomizationRecipe*/, bool /*bClearCache*/)
			{
				PatchBuildGunVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GBuildGunGotoMenuHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildGun,
			GotoMenuState,
			[](AFGBuildGun* Self)
			{
				PatchBuildGunVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GEquipmentBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipment,
			BeginPlay,
			[RefreshEquipmentBySubclass](AFGEquipment* Self)
			{
				RefreshEquipmentBySubclass(Self, true);
			});
		GEquipmentEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipment,
			Equip,
			[RefreshEquipmentBySubclass](AFGEquipment* Self, AFGCharacterPlayer* /*Character*/)
			{
				if (Self && !Self->IsA<AFGBuildGun>() && !Self->IsA<AFGEquipmentStunSpear>())
				{
					RefreshEquipmentBySubclass(Self, true);
				}
			});
		GEquipmentUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipment,
			UnEquip,
			[RefreshEquipmentBySubclass](AFGEquipment* Self)
			{
				if (Self && !Self->IsA<AFGBuildGun>() && !Self->IsA<AFGEquipmentStunSpear>())
				{
					RefreshEquipmentBySubclass(Self, false);
				}
			});
		GWeaponEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGWeapon,
			Equip,
			[](AFGWeapon* Self, AFGCharacterPlayer* /*Character*/)
			{
				PatchMamEquipmentVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GWeaponInitMagHandle = SUBSCRIBE_METHOD_AFTER(
			AFGWeapon::InitializeMagazineObject,
			[](const bool& /*bInitialized*/, AFGWeapon* Self)
			{
				if (Self)
				{
					PatchMamEquipmentVisuals(Self, Self->IsEquipped() && !Self->IsHidden());
				}
			});
		GWeaponOnRepMagObjHandle = SUBSCRIBE_METHOD_AFTER(
			AFGWeapon::OnRep_CurrentMagazineObject,
			[](AFGWeapon* Self, UFGAmmoType* /*OldMagazineObject*/)
			{
				if (Self)
				{
					PatchMamEquipmentVisuals(Self, Self->IsEquipped() && !Self->IsHidden());
				}
			});
		GBoomBoxBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBoomBoxPlayer,
			BeginPlay,
			[](AFGBoomBoxPlayer* Self)
			{
				PatchBoomBoxPlayerVisuals(Self);
			});
		GBoomBoxSetModeHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBoomBoxPlayer::SetMode,
			[](AFGBoomBoxPlayer* Self, EBoomBoxMode /*Mode*/)
			{
				PatchBoomBoxPlayerVisuals(Self);
			});
		GBoomBoxModeChangedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBoomBoxPlayer,
			OnModeChanged_Implementation,
			[](AFGBoomBoxPlayer* Self)
			{
				PatchBoomBoxPlayerVisuals(Self);
			});
		GBoomBoxUpdateCamMatsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBoomBoxPlayer::UpdateMaterialsFromCameraMode,
			[](AFGBoomBoxPlayer* Self)
			{
				PatchBoomBoxPlayerVisuals(Self);
			});
		GProjectilePostInitHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGProjectile,
			PostInitializeComponents,
			[](AFGProjectile* Self)
			{
				PatchNobeliskProjectileActor(Self);
			});
		GProjectileExplodeHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGProjectile,
			OnExplode_Implementation,
			[](AFGProjectile* Self)
			{
				OnNobeliskProjectileExploded(Self);
			});
		GChargedWeaponSecFireHandle = SUBSCRIBE_METHOD_AFTER(
			AFGChargedWeapon::ExecuteSecondaryFire,
			[](AFGChargedWeapon* Self)
			{
				if (IsValid(Self) && Self->GetClass()->GetName().Contains(TEXT("NobeliskDetonator"), ESearchCase::IgnoreCase))
				{
					NotifyGrimoireDetonateFlash(Self);
					const APawn* InstPawn = Self->GetInstigator();
					const bool bLocal2D = IsValid(InstPawn) && InstPawn->IsLocallyControlled();
					FFantisAudioPatcher::PlayGrimoireDetonateTriggerSFX(Self->GetWorld(), Self->GetActorLocation(), bLocal2D);
				}
			});
		GStunSpearEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipmentStunSpear,
			Equip,
			[](AFGEquipmentStunSpear* Self, AFGCharacterPlayer* /*Character*/)
			{
				PatchWardingRodVisuals(Self, Self && Self->IsEquipped() && !Self->IsHidden());
			});
		GStunSpearUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipmentStunSpear,
			UnEquip,
			[](AFGEquipmentStunSpear* Self)
			{
				PatchWardingRodVisuals(Self, false);
			});
		GEquipmentSetVisHandle = SUBSCRIBE_METHOD_AFTER(
			AFGEquipment::SetEquipmentVisibility,
			[RefreshEquipmentBySubclass](AFGEquipment* Self, bool bNewEquipmentVisible)
			{
				RefreshEquipmentBySubclass(Self, bNewEquipmentVisible);
			});
		GEquipmentPostCamModeHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipment,
			OnPostCameraModeChanged_Implementation,
			[RefreshEquipmentBySubclass](AFGEquipment* Self, ECameraMode /*NewCameraMode*/)
			{
				RefreshEquipmentBySubclass(Self, true);
			});
		GEquipChildBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipmentChild,
			BeginPlay,
			[](AFGEquipmentChild* Self)
			{
				PatchMamEquipmentChildVisuals(Self, Self && !Self->IsHidden() && Self->GetInstigatorCharacter() != nullptr);
			});
		GEquipChildEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipmentChild,
			Equip,
			[](AFGEquipmentChild* Self, AFGCharacterPlayer* /*Character*/, AFGEquipment* /*ParentEquipment*/)
			{
				PatchMamEquipmentChildVisuals(Self, Self && !Self->IsHidden() && Self->GetInstigatorCharacter() != nullptr);
			});
		GEquipChildUnEquipHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGEquipmentChild,
			UnEquip,
			[](AFGEquipmentChild* Self)
			{
				PatchMamEquipmentChildVisuals(Self, false);
			});
		// Hook the non-virtual UFUNCTION wrapper AFGEquipmentChild::SetEquipmentVisibility
		// (standard Win64 prologue), NOT SetEquipmentVisibility_Implementation. In 1.2.5+,
		// SetEquipmentVisibility_Implementation starts with `mov rax, [rcx]` (`48 8b 01`)
		// followed by `xor dl, 1; jmp [rax+0x380]`, which triggers a bug in SML's
		// AssemblyAnalyzer::DiscoverFunction (advances FunctionPtr +3 bytes while probing for
		// a vcall thunk and fails to restore it), omitting `mov rax, [rcx]` from the funchook
		// trampoline and causing an indirect jump through stale RAX into unrelated hooks.
		GEquipChildSetVisHandle = SUBSCRIBE_METHOD_AFTER(
			AFGEquipmentChild::SetEquipmentVisibility,
			[](AFGEquipmentChild* Self, bool bNewEquipmentVisible)
			{
				PatchMamEquipmentChildVisuals(Self, bNewEquipmentVisible && Self && !Self->IsHidden() && Self->GetInstigatorCharacter() != nullptr);
			});
		GPortableMinerBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGPortableMiner,
			BeginPlay,
			[](AFGPortableMiner* Self)
			{
				OnPortableMinerBeginPlay(Self);
			});
		GItemPickupSpawnableBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGItemPickup_Spawnable,
			BeginPlay,
			[](AFGItemPickup_Spawnable* Self)
			{
				OnItemPickupSpawnableBeginPlay(Self);
			});
		GItemPickupBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGItemPickup,
			BeginPlay,
			[](AFGItemPickup* Self)
			{
				RegisterWildTemporalLeechIfApplicable(Self);
			});
		GPlayerBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGCharacterPlayer,
			BeginPlay,
			[](AFGCharacterPlayer* Self)
			{
				PatchPioneerHandsVisuals(Self);
			});
		GGamePhaseOnRepHandle = SUBSCRIBE_METHOD_AFTER(
			AFGGamePhaseManager::OnRep_CurrentGamePhase,
			[](AFGGamePhaseManager* Self)
			{
				RefreshSpirePhaseVisuals(Self);
			});
		GGamePhaseCompletedOnRepHandle = SUBSCRIBE_METHOD_AFTER(
			AFGGamePhaseManager::OnRep_IsGameCompleted,
			[](AFGGamePhaseManager* Self)
			{
				RefreshSpirePhaseVisuals(Self);
			});
		GWheeledVehicleBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGWheeledVehicle,
			BeginPlay,
			[](AFGWheeledVehicle* Self)
			{
				OnWheeledVehicleBeginPlay(Self);
			});
		GWheeledVehicleProxyBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGWheeledVehicleProxyActor,
			BeginPlay,
			[](AFGWheeledVehicleProxyActor* Self)
			{
				OnWheeledVehicleProxyBeginPlay(Self);
			});
		GWheeledVehicleHologramBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGWheeledVehicleHologram,
			BeginPlay,
			[](AFGWheeledVehicleHologram* Self)
			{
				OnWheeledVehicleHologramBeginPlay(Self);
			});
		GRailroadSignalApplyStateHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableRailroadSignal::ApplyVisualState,
			[](AFGBuildableRailroadSignal* Self, int16 /*State*/)
			{
				PatchRailroadSignalVisuals(Self);
			});
		GRailroadSignalBuildFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildableRailroadSignal,
			OnBuildEffectFinished,
			[](AFGBuildableRailroadSignal* Self)
			{
				PatchRailroadSignalVisuals(Self);
			});
		GRailroadSignalLegacyBuildFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildableRailroadSignal,
			OnLegacyBuildEffectFinished,
			[](AFGBuildableRailroadSignal* Self)
			{
				PatchRailroadSignalVisuals(Self);
			});
		GRailroadVehicleBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGRailroadVehicle,
			BeginPlay,
			[](AFGRailroadVehicle* Self)
			{
				OnRailroadVehicleBeginPlay(Self);
			});
		GRailroadVehicleHologramBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGRailroadVehicleHologram,
			BeginPlay,
			[](AFGRailroadVehicleHologram* Self)
			{
				OnRailroadVehicleHologramBeginPlay(Self);
			});
		GDroneVehicleBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGDroneVehicle,
			BeginPlay,
			[](AFGDroneVehicle* Self)
			{
				OnDroneVehicleBeginPlay(Self);
			});
		GDroneHologramBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildableDroneHologram,
			BeginPlay,
			[](AFGBuildableDroneHologram* Self)
			{
				OnDroneHologramBeginPlay(Self);
			});
		GTradingPostHologramBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGTradingPostHologram,
			BeginPlay,
			[](AFGFactoryHologram* Self)
			{
				if (AFGTradingPostHologram* TradingPostHolo = Cast<AFGTradingPostHologram>(Self))
				{
					OnTradingPostHologramBeginPlay(TradingPostHolo);
				}
			});
		GStartingPodBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGStartingPod,
			BeginPlay,
			[](AFGStartingPod* Self)
			{
				OnStartingPodBeginPlay(Self);
			});
		GVisualStartingPodSetupAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGStartingPod,
			Local_SetupIntroSequence_Implementation,
			[](AFGStartingPod* Self)
			{
				OnStartingPodIntroEvent(Self);
			});
		GStartingPodEndAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGStartingPod,
			Local_EndIntroSequence_Implementation,
			[](AFGStartingPod* Self)
			{
				OnStartingPodIntroEvent(Self);
			});
		GMantaBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGManta,
			BeginPlay,
			[](AFGManta* Self)
			{
				OnMantaBeginPlay(Self);
			});
		GProjectAssemblyBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGProjectAssembly,
			BeginPlay,
			[](AFGProjectAssembly* Self)
			{
				PatchProjectAssemblyVisuals(Self);
			});
		GProjectAssemblyEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGProjectAssembly,
			EndPlay,
			[](AFGProjectAssembly* Self, const EEndPlayReason::Type /*EndPlayReason*/)
			{
				bool bRemovedAny = false;
				for (int32 RuneIdx = GActiveSkyRunes.Num() - 1; RuneIdx >= 0; --RuneIdx)
				{
					if (GActiveSkyRunes[RuneIdx].ProjectAssembly.Get() == Self)
					{
						GActiveSkyRunes.RemoveAtSwap(RuneIdx);
						bRemovedAny = true;
					}
				}
				if (bRemovedAny && GActiveSkyRunes.Num() == 0)
				{
					FFantisVisualPatcher::StopPhase5GrandFinale();
				}
			});
		GProjectAssemblyPhaseChangedHandle = SUBSCRIBE_METHOD_AFTER(
			AFGProjectAssembly::OnGamePhaseChangedInternal,
			[](AFGProjectAssembly* Self, UFGGamePhase* NewGamePhase, bool /*bSuppressNarrativeMessages*/)
			{
				if (IsValid(Self))
				{
					PatchProjectAssemblyVisuals(Self);
					RefreshSkyRunicCircles(Self->GetWorld(), NewGamePhase);
				}
			});
		GProjectAssemblyRepMovingHandle = SUBSCRIBE_METHOD_AFTER(
			AFGProjectAssembly::OnRep_IsMovingToTarget,
			[](AFGProjectAssembly* Self)
			{
				PatchProjectAssemblyVisuals(Self);
			});
		GFactoryLegacyBuildFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildableFactory,
			OnLegacyBuildEffectFinished,
			[](AFGBuildableFactory* Self)
			{
				if (AFGBuildableSpaceElevator* Elevator = Cast<AFGBuildableSpaceElevator>(Self))
				{
					OnSpaceElevatorBuildFinished(Elevator);
				}
			});
		GFactoryBuildFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			AFGBuildableFactory,
			OnBuildEffectFinished,
			[](AFGBuildableFactory* Self)
			{
				if (AFGBuildableSpaceElevator* Elevator = Cast<AFGBuildableSpaceElevator>(Self))
				{
					OnSpaceElevatorBuildFinished(Elevator);
				}
			});
		GSpaceElevatorSetStateHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableSpaceElevator::SetSpaceElevatorState,
			[](AFGBuildableSpaceElevator* Self, ESpaceElevatorState SpaceElevatorState, APlayerController* /*InstigatingPlayer*/)
			{
				if (IsValid(Self) && SpaceElevatorState == ESES_Send)
				{
					TriggerSpireBifrostSequence(Self, 16.0f, true, 3.5f);
				}
			});
		GSpaceElevatorRepStateHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableSpaceElevator::OnRep_SpaceElevatorState,
			[](AFGBuildableSpaceElevator* Self, ESpaceElevatorState /*PreviousState*/)
			{
				if (IsValid(Self) && Self->GetSpaceElevatorState() == ESES_Send)
				{
					TriggerSpireBifrostSequence(Self, 16.0f, true, 3.5f);
				}
			});
		GSpaceElevatorUpgradeTimerHandle = SUBSCRIBE_METHOD_AFTER(
			AFGBuildableSpaceElevator::Internal_StartSpaceElevatorUpgradeTimer,
			[](AFGBuildableSpaceElevator* Self, float Time)
			{
				if (IsValid(Self) && Self->GetSpaceElevatorState() != ESES_Seal)
				{
					const float Duration = FMath::Clamp(Time > 1.0f ? Time : 16.0f, 13.0f, 20.0f);
					TriggerSpireBifrostSequence(Self, Duration, true, 3.5f);
				}
			});
		GAnimTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			TEXT("FF_VisualAnim"),
			0.0f,
			[](float DeltaTime) -> bool
			{
				return TickVisualAnimations(DeltaTime);
			});
		GSpawnTitleScreenCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.SpawnTitleScreen"),
			TEXT("Spawn the 1.2 main title screen factory diorama with FantisFactory assets at your location (or pass 'world' for original Map_Menu_1_02 coordinates)."),
			FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SpawnTitleScreenDiorama),
			ECVF_Default);
		GTestBifrostCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.TestBifrost"),
			TEXT("Trigger the Spire Bifrost Ascension Beam in-game. Optional arg: stage (0..5) or 'reset'."),
			FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HandleTestBifrostCommand),
			ECVF_Default);
		GTestFinaleCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.TestFinale"),
			TEXT("Trigger the Phase 5 Grand Finale (0..125s + Golden-Prismatic Astral Portal). Optional arg: seconds (0..124.5), 'portal', or 'stop'."),
			FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HandleTestFinaleCommand),
			ECVF_Default);
		GTestDragonFireCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.DragonFireBreath"),
			TEXT("Trigger the nearest Sky Dragon to roar and unleash fire breath. Pass 'aldric' to also trigger a Master Aldric reaction."),
			FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HandleDragonFireBreathCommand),
			ECVF_Default);
		GVisualWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddLambda(
			[](UWorld* CleanupWorld, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
			{
				ClearSkyDragonFireShows(CleanupWorld);
				ClearTemporalLeechField(CleanupWorld);
				ClearWindmillRangeSpheres(CleanupWorld);
				if (GActiveFinale.World.Get() == CleanupWorld || CleanupWorld == nullptr)
				{
					FFantisVisualPatcher::StopPhase5GrandFinale();
				}
				for (int32 i = GTrackedPlayerCharacters.Num() - 1; i >= 0; --i)
				{
					AFGCharacterPlayer* Player = GTrackedPlayerCharacters[i].Get();
					if (!IsValid(Player) || CleanupWorld == nullptr || Player->GetWorld() == CleanupWorld)
					{
						GTrackedPlayerCharacters.RemoveAtSwap(i);
					}
				}
				for (int32 i = GTrackedHoverPacks.Num() - 1; i >= 0; --i)
				{
					AFGHoverPack* HoverPack = GTrackedHoverPacks[i].Get();
					if (!IsValid(HoverPack) || CleanupWorld == nullptr || HoverPack->GetWorld() == CleanupWorld)
					{
						GTrackedHoverPacks.RemoveAtSwap(i);
					}
				}
				for (int32 i = GTrackedBoomBoxPlayers.Num() - 1; i >= 0; --i)
				{
					AFGBoomBoxPlayer* BoomBoxPlayer = GTrackedBoomBoxPlayers[i].Get();
					if (!IsValid(BoomBoxPlayer) || CleanupWorld == nullptr || BoomBoxPlayer->GetWorld() == CleanupWorld)
					{
						GTrackedBoomBoxPlayers.RemoveAtSwap(i);
					}
				}
				for (int32 i = GTrackedNobeliskWeapons.Num() - 1; i >= 0; --i)
				{
					AFGWeapon* Weapon = GTrackedNobeliskWeapons[i].Get();
					if (!IsValid(Weapon) || CleanupWorld == nullptr || Weapon->GetWorld() == CleanupWorld)
					{
						GTrackedNobeliskWeapons.RemoveAtSwap(i);
					}
				}
				for (int32 i = GTrackedArcaneArquebusWeapons.Num() - 1; i >= 0; --i)
				{
					AFGWeapon* Weapon = GTrackedArcaneArquebusWeapons[i].Get();
					if (!IsValid(Weapon) || CleanupWorld == nullptr || Weapon->GetWorld() == CleanupWorld)
					{
						GTrackedArcaneArquebusWeapons.RemoveAtSwap(i);
					}
				}
				DestroySpellVfxHost(CleanupWorld);
				for (int32 i = GTrackedSpellProjectiles.Num() - 1; i >= 0; --i)
				{
					AFGProjectile* Proj = GTrackedSpellProjectiles[i].Projectile.Get();
					if (!IsValid(Proj) || CleanupWorld == nullptr || Proj->GetWorld() == CleanupWorld)
					{
						GTrackedSpellProjectiles.RemoveAtSwap(i);
					}
				}
				for (auto It = GGrimoireVfxStates.CreateIterator(); It; ++It)
				{
					AFGWeapon* Weapon = It.Key().Get();
					if (!IsValid(Weapon) || CleanupWorld == nullptr || Weapon->GetWorld() == CleanupWorld)
					{
						It.RemoveCurrent();
					}
				}
				if (CleanupWorld == nullptr)
				{
					GExplodedSpellProjectiles.Reset();
				}
				else
				{
					for (auto It = GExplodedSpellProjectiles.CreateIterator(); It; ++It)
					{
						AFGProjectile* Proj = It->Get();
						if (!IsValid(Proj) || Proj->GetWorld() == CleanupWorld)
						{
							It.RemoveCurrent();
						}
					}
				}
			});
	}
#endif

	GbHooksInstalled = true;
	UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher: Runtime buildable/collision%s hooks installed."),
		IsRunningDedicatedServer() ? TEXT(" (DedicatedServer)") : TEXT(", equipment, vehicle, DropPod/CrashSite, Spire phase & animation"));
}

void FFantisVisualPatcher::UninstallRuntimeHooks()
{
	if (GbHooksInstalled)
	{
		if (GBuildableBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, BeginPlay, GBuildableBeginPlayHandle);
			GBuildableBeginPlayHandle.Reset();
		}
		if (GBuildableAfterBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, BeginPlay, GBuildableAfterBeginPlayHandle);
			GBuildableAfterBeginPlayHandle.Reset();
		}
		if (GCreateAttachmentPointsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildable::CreateAttachmentPointsFromComponents, GCreateAttachmentPointsHandle);
			GCreateAttachmentPointsHandle.Reset();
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
		if (GGamePhaseCompletedHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::SetGameIsCompleted, GGamePhaseCompletedHandle);
			GGamePhaseCompletedHandle.Reset();
		}
		if (GDropPodBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGDropPod, BeginPlay, GDropPodBeginPlayHandle);
			GDropPodBeginPlayHandle.Reset();
		}
		if (GCrashSiteDebrisActorBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGCrashSiteDebrisActor, BeginPlay, GCrashSiteDebrisActorBeginPlayHandle);
			GCrashSiteDebrisActorBeginPlayHandle.Reset();
		}
		if (GCrashSiteDebrisBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGCrashSiteBaseActor, BeginPlay, GCrashSiteDebrisBeginPlayHandle);
			GCrashSiteDebrisBeginPlayHandle.Reset();
		}
		if (GLevelAddedToWorldHandle.IsValid())
		{
			FWorldDelegates::LevelAddedToWorld.Remove(GLevelAddedToWorldHandle);
			GLevelAddedToWorldHandle.Reset();
		}
		if (GElevatorCabinBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGElevatorCabin, BeginPlay, GElevatorCabinBeginPlayHandle);
			GElevatorCabinBeginPlayHandle.Reset();
		}

#if !UE_SERVER
		if (GStartProductionEffectsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartProductionLoopEffects, GStartProductionEffectsHandle);
			GStartProductionEffectsHandle.Reset();
		}
		if (GStartIdlingEffectsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartIdlingLoopEffects, GStartIdlingEffectsHandle);
			GStartIdlingEffectsHandle.Reset();
		}
		if (GStopProductionEffectsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStopProductionLoopEffects, GStopProductionEffectsHandle);
			GStopProductionEffectsHandle.Reset();
		}
		if (GBeltSetupAbstractInstancesHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableConveyorBelt, SetupAbstractInstances, GBeltSetupAbstractInstancesHandle);
			GBeltSetupAbstractInstancesHandle.Reset();
		}
		if (GPipeSetupAbstractInstancesHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildablePipeBase, SetupAbstractInstances, GPipeSetupAbstractInstancesHandle);
			GPipeSetupAbstractInstancesHandle.Reset();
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
		if (GBuildGunUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, UnEquip, GBuildGunUnEquipHandle);
			GBuildGunUnEquipHandle.Reset();
		}
		if (GBuildGunGotoDismantleHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoDismantleState, GBuildGunGotoDismantleHandle);
			GBuildGunGotoDismantleHandle.Reset();
		}
		if (GBuildGunGotoBuildHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoBuildState, GBuildGunGotoBuildHandle);
			GBuildGunGotoBuildHandle.Reset();
		}
		if (GBuildGunGotoPaintHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoPaintState, GBuildGunGotoPaintHandle);
			GBuildGunGotoPaintHandle.Reset();
		}
		if (GBuildGunGotoMenuHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, GotoMenuState, GBuildGunGotoMenuHandle);
			GBuildGunGotoMenuHandle.Reset();
		}
		if (GEquipmentBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, BeginPlay, GEquipmentBeginPlayHandle);
			GEquipmentBeginPlayHandle.Reset();
		}
		if (GEquipmentEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, Equip, GEquipmentEquipHandle);
			GEquipmentEquipHandle.Reset();
		}
		if (GEquipmentUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, UnEquip, GEquipmentUnEquipHandle);
			GEquipmentUnEquipHandle.Reset();
		}
		if (GWeaponEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWeapon, Equip, GWeaponEquipHandle);
			GWeaponEquipHandle.Reset();
		}
		if (GWeaponInitMagHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGWeapon::InitializeMagazineObject, GWeaponInitMagHandle);
			GWeaponInitMagHandle.Reset();
		}
		if (GWeaponOnRepMagObjHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGWeapon::OnRep_CurrentMagazineObject, GWeaponOnRepMagObjHandle);
			GWeaponOnRepMagObjHandle.Reset();
		}
		if (GBoomBoxBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBoomBoxPlayer, BeginPlay, GBoomBoxBeginPlayHandle);
			GBoomBoxBeginPlayHandle.Reset();
		}
		if (GBoomBoxSetModeHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::SetMode, GBoomBoxSetModeHandle);
			GBoomBoxSetModeHandle.Reset();
		}
		if (GBoomBoxModeChangedHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBoomBoxPlayer, OnModeChanged_Implementation, GBoomBoxModeChangedHandle);
			GBoomBoxModeChangedHandle.Reset();
		}
		if (GBoomBoxUpdateCamMatsHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::UpdateMaterialsFromCameraMode, GBoomBoxUpdateCamMatsHandle);
			GBoomBoxUpdateCamMatsHandle.Reset();
		}
		if (GProjectilePostInitHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGProjectile, PostInitializeComponents, GProjectilePostInitHandle);
			GProjectilePostInitHandle.Reset();
		}
		if (GProjectileExplodeHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGProjectile, OnExplode_Implementation, GProjectileExplodeHandle);
			GProjectileExplodeHandle.Reset();
		}
		if (GChargedWeaponSecFireHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGChargedWeapon::ExecuteSecondaryFire, GChargedWeaponSecFireHandle);
			GChargedWeaponSecFireHandle.Reset();
		}
		if (GStunSpearEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentStunSpear, Equip, GStunSpearEquipHandle);
			GStunSpearEquipHandle.Reset();
		}
		if (GStunSpearUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentStunSpear, UnEquip, GStunSpearUnEquipHandle);
			GStunSpearUnEquipHandle.Reset();
		}
		if (GEquipmentSetVisHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGEquipment::SetEquipmentVisibility, GEquipmentSetVisHandle);
			GEquipmentSetVisHandle.Reset();
		}
		if (GEquipmentPostCamModeHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipment, OnPostCameraModeChanged_Implementation, GEquipmentPostCamModeHandle);
			GEquipmentPostCamModeHandle.Reset();
		}
		if (GEquipChildBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentChild, BeginPlay, GEquipChildBeginPlayHandle);
			GEquipChildBeginPlayHandle.Reset();
		}
		if (GEquipChildEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentChild, Equip, GEquipChildEquipHandle);
			GEquipChildEquipHandle.Reset();
		}
		if (GEquipChildUnEquipHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGEquipmentChild, UnEquip, GEquipChildUnEquipHandle);
			GEquipChildUnEquipHandle.Reset();
		}
		if (GEquipChildSetVisHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGEquipmentChild::SetEquipmentVisibility, GEquipChildSetVisHandle);
			GEquipChildSetVisHandle.Reset();
		}
		if (GPortableMinerBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGPortableMiner, BeginPlay, GPortableMinerBeginPlayHandle);
			GPortableMinerBeginPlayHandle.Reset();
		}
		if (GItemPickupSpawnableBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGItemPickup_Spawnable, BeginPlay, GItemPickupSpawnableBeginPlayHandle);
			GItemPickupSpawnableBeginPlayHandle.Reset();
		}
		if (GItemPickupBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGItemPickup, BeginPlay, GItemPickupBeginPlayHandle);
			GItemPickupBeginPlayHandle.Reset();
		}
		if (GPlayerBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGCharacterPlayer, BeginPlay, GPlayerBeginPlayHandle);
			GPlayerBeginPlayHandle.Reset();
		}
		if (GGamePhaseOnRepHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::OnRep_CurrentGamePhase, GGamePhaseOnRepHandle);
			GGamePhaseOnRepHandle.Reset();
		}
		if (GGamePhaseCompletedOnRepHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGGamePhaseManager::OnRep_IsGameCompleted, GGamePhaseCompletedOnRepHandle);
			GGamePhaseCompletedOnRepHandle.Reset();
		}
		if (GWheeledVehicleBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicle, BeginPlay, GWheeledVehicleBeginPlayHandle);
			GWheeledVehicleBeginPlayHandle.Reset();
		}
		if (GWheeledVehicleProxyBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicleProxyActor, BeginPlay, GWheeledVehicleProxyBeginPlayHandle);
			GWheeledVehicleProxyBeginPlayHandle.Reset();
		}
		if (GWheeledVehicleHologramBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGWheeledVehicleHologram, BeginPlay, GWheeledVehicleHologramBeginPlayHandle);
			GWheeledVehicleHologramBeginPlayHandle.Reset();
		}
		if (GRailroadSignalApplyStateHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableRailroadSignal::ApplyVisualState, GRailroadSignalApplyStateHandle);
			GRailroadSignalApplyStateHandle.Reset();
		}
		if (GRailroadSignalBuildFinishedHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableRailroadSignal, OnBuildEffectFinished, GRailroadSignalBuildFinishedHandle);
			GRailroadSignalBuildFinishedHandle.Reset();
		}
		if (GRailroadSignalLegacyBuildFinishedHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableRailroadSignal, OnLegacyBuildEffectFinished, GRailroadSignalLegacyBuildFinishedHandle);
			GRailroadSignalLegacyBuildFinishedHandle.Reset();
		}
		if (GRailroadVehicleBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGRailroadVehicle, BeginPlay, GRailroadVehicleBeginPlayHandle);
			GRailroadVehicleBeginPlayHandle.Reset();
		}
		if (GRailroadVehicleHologramBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGRailroadVehicleHologram, BeginPlay, GRailroadVehicleHologramBeginPlayHandle);
			GRailroadVehicleHologramBeginPlayHandle.Reset();
		}
		if (GDroneVehicleBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGDroneVehicle, BeginPlay, GDroneVehicleBeginPlayHandle);
			GDroneVehicleBeginPlayHandle.Reset();
		}
		if (GDroneHologramBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableDroneHologram, BeginPlay, GDroneHologramBeginPlayHandle);
			GDroneHologramBeginPlayHandle.Reset();
		}
		if (GTradingPostHologramBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGTradingPostHologram, BeginPlay, GTradingPostHologramBeginPlayHandle);
			GTradingPostHologramBeginPlayHandle.Reset();
		}
		if (GStartingPodBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, BeginPlay, GStartingPodBeginPlayHandle);
			GStartingPodBeginPlayHandle.Reset();
		}
		if (GVisualStartingPodSetupAfterHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_SetupIntroSequence_Implementation, GVisualStartingPodSetupAfterHandle);
			GVisualStartingPodSetupAfterHandle.Reset();
		}
		if (GStartingPodEndAfterHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_EndIntroSequence_Implementation, GStartingPodEndAfterHandle);
			GStartingPodEndAfterHandle.Reset();
		}
		if (GMantaBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGManta, BeginPlay, GMantaBeginPlayHandle);
			GMantaBeginPlayHandle.Reset();
		}
		if (GProjectAssemblyBeginPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGProjectAssembly, BeginPlay, GProjectAssemblyBeginPlayHandle);
			GProjectAssemblyBeginPlayHandle.Reset();
		}
		if (GProjectAssemblyEndPlayHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGProjectAssembly, EndPlay, GProjectAssemblyEndPlayHandle);
			GProjectAssemblyEndPlayHandle.Reset();
		}
		if (GProjectAssemblyPhaseChangedHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGProjectAssembly::OnGamePhaseChangedInternal, GProjectAssemblyPhaseChangedHandle);
			GProjectAssemblyPhaseChangedHandle.Reset();
		}
		if (GProjectAssemblyRepMovingHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGProjectAssembly::OnRep_IsMovingToTarget, GProjectAssemblyRepMovingHandle);
			GProjectAssemblyRepMovingHandle.Reset();
		}
		if (GFactoryLegacyBuildFinishedHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableFactory, OnLegacyBuildEffectFinished, GFactoryLegacyBuildFinishedHandle);
			GFactoryLegacyBuildFinishedHandle.Reset();
		}
		if (GFactoryBuildFinishedHandle.IsValid())
		{
			UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableFactory, OnBuildEffectFinished, GFactoryBuildFinishedHandle);
			GFactoryBuildFinishedHandle.Reset();
		}
		if (GSpaceElevatorSetStateHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableSpaceElevator::SetSpaceElevatorState, GSpaceElevatorSetStateHandle);
			GSpaceElevatorSetStateHandle.Reset();
		}
		if (GSpaceElevatorRepStateHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableSpaceElevator::OnRep_SpaceElevatorState, GSpaceElevatorRepStateHandle);
			GSpaceElevatorRepStateHandle.Reset();
		}
		if (GSpaceElevatorUpgradeTimerHandle.IsValid())
		{
			UNSUBSCRIBE_METHOD(AFGBuildableSpaceElevator::Internal_StartSpaceElevatorUpgradeTimer, GSpaceElevatorUpgradeTimerHandle);
			GSpaceElevatorUpgradeTimerHandle.Reset();
		}
#endif
	}

#if !UE_SERVER
	if (GAnimTickerHandle.IsValid())
	{
		FTSTicker::RemoveTicker(GAnimTickerHandle);
		GAnimTickerHandle.Reset();
	}
	if (GSpawnTitleScreenCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GSpawnTitleScreenCmd);
		GSpawnTitleScreenCmd = nullptr;
	}
	if (GVisualWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GVisualWorldCleanupHandle);
		GVisualWorldCleanupHandle.Reset();
	}
	if (GTestBifrostCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GTestBifrostCmd);
		GTestBifrostCmd = nullptr;
	}
	if (GTestFinaleCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GTestFinaleCmd);
		GTestFinaleCmd = nullptr;
	}
	if (GTestDragonFireCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GTestDragonFireCmd);
		GTestDragonFireCmd = nullptr;
	}
	ClearSkyDragonFireShows(nullptr);
	ClearTemporalLeechField(nullptr);
	ClearWindmillRangeSpheres(nullptr);
	FFantisVisualPatcher::StopPhase5GrandFinale();
	for (FFantisBifrostSequence& Seq : GBifrostSequences)
	{
		DestroyBifrostSequenceComps(Seq);
	}
	GBifrostSequences.Reset();
	GTrackedSpireBuildEffects.Reset();
	GActiveSkyRunes.Reset();
	GForcedSkyRuneStageOverride = -1;
	GHasLastSyncedSkyPhase = false;
	GLastSyncedSkyPhase.Reset();
	GLastSyncedSkyCompleted = false;
	GLastSyncedSkyForcedStage = -1;
	GAnimatedAttachments.Reset();
	GTrackedMonolithElectricShows.Reset();
	GTrackedBuildingVfxShows.Reset();
	GActiveResourceSinks.Reset();
	GTrackedRailroadStations.Reset();
	GTrackedObjectScanners.Reset();
	GTrackedResourceScanners.Reset();
	GTrackedPlayerCharacters.Reset();
	GTrackedHoverPacks.Reset();
	GTrackedBoomBoxPlayers.Reset();
	GTrackedNobeliskWeapons.Reset();
	GTrackedArcaneArquebusWeapons.Reset();
	DestroySpellVfxHost(nullptr);
	GTrackedSpellProjectiles.Reset();
	GGrimoireVfxStates.Reset();
	GExplodedSpellProjectiles.Reset();
	GCachedBardicBoomboxMesh.Reset();
	GCachedOrbFireballMesh.Reset();
	GCachedOrbVenomMesh.Reset();
	GCachedOrbTempestMesh.Reset();
	GCachedOrbClusterMesh.Reset();
	GCachedOrbNovaMesh.Reset();
	GCachedSpellCometTrailMesh.Reset();
	GCachedSpellRuneHaloMesh.Reset();
	GCachedSpellSparkMoteMesh.Reset();
	GCachedMatEmberGlow.Reset();
	GCachedMatEmeraldGlow.Reset();
	GCachedMatArcaneCyanGlow.Reset();
	GCachedMatRubyBerryGlow.Reset();
	GCachedMatSunGoldGlow.Reset();
	GCachedMatAstralVioletGlow.Reset();
	GCachedMatStarlightGlow.Reset();
	GCachedPioneerGloveBC.Reset();
	GCachedPioneerGloveN.Reset();
	GCachedPioneerGloveMREA.Reset();
	GCachedPioneerGloveIDMask.Reset();
	GCachedPioneerGloveReskinMID_3P.Reset();
	GCachedPioneerGloveReskinMID_1P.Reset();
	GCachedHoverGripLeftMesh.Reset();
	GCachedHoverGripRightMesh.Reset();
	GCachedHoverGripBC.Reset();
	GCachedHoverGripN.Reset();
	GCachedHoverGripAOMasks.Reset();
	GCachedHoverGripRefl.Reset();
	GCachedHoverGrip1PMID.Reset();
	GCachedArcaneArquebusBC.Reset();
	GCachedArcaneArquebusN.Reset();
	GCachedArcaneArquebusAOMasks.Reset();
	GCachedArcaneArquebusRefl.Reset();
	GCachedArcaneArquebusMID_1P.Reset();
	GCachedArcaneArquebusMID_3P.Reset();
	GCachedSteamTimberSawMesh.Reset();
	GReservoirFluidVisuals.Reset();
	GFlowIndicatorVisuals.Reset();
	GbAppliedCustomizerArchMaterials = false;
	GbAppliedEquipmentCaches = false;
	GbAppliedVehicleCaches = false;
	GbAppliedMantaDragon = false;
	GbAppliedShopTierSkins = false;
	GbAppliedThatchRoofMatIcon = false;
	GbAppliedSlateRoofMatIcon = false;
	GbAppliedRoofFallbackMaterials = false;
	GbAppliedFluidVisualCaches = false;
	GCachedGrandGlassCisternGlassMesh.Reset();
	GCachedStoneCisternGlassMesh.Reset();
	GCachedCisternLiquidBodyMesh.Reset();
	GCachedCisternWaveSurfaceMesh.Reset();
	GCachedCisternGasLayerMesh.Reset();
	GCachedPipeSightFluidMesh.Reset();
	GCachedPipeSightGlassMesh.Reset();
	GCachedPipeSightPulseRingMesh.Reset();
	GCachedClearCisternGlassMat.Reset();
	GCachedCisternLiquidMat.Reset();
	GCachedCisternGasMat.Reset();
	GCachedArchitectsStaffMesh.Reset();
	GCachedWardingRodMesh.Reset();
	GCachedThunderMaulMesh.Reset();
	GCachedHandDredgeRigMesh.Reset();
	GCachedHandDredgeRigItemMesh.Reset();
	GCachedDragonMesh.Reset();
	GCachedDragonGlideAnim.Reset();
	GCachedDragonHatchMesh.Reset();
	GCachedDragonHatchSkelMesh.Reset();
	GCachedDragonHatchAnim.Reset();
	GCachedSpireP2AstrolabeMesh.Reset();
	GCachedSpireP3ButtressesMesh.Reset();
	GCachedSpireP3AstrolabeOuterMesh.Reset();
	GCachedSpireP3AstrolabeInnerMesh.Reset();
	GCachedSpireP3BeaconsMesh.Reset();
	GCachedSpireP4FloatingIslandsMesh.Reset();
	GCachedSpireP4ConstellationHaloMesh.Reset();
	GCachedSpireP5FloatingSanctuariesMesh.Reset();
	GCachedSpireP5CelestialCrownMesh.Reset();
	GCachedSpireP5AuroraRibbonsMesh.Reset();
	GCachedWaterWheelPumpWheelMesh.Reset();
	GCachedGrandAssemblerCamsMesh.Reset();
	GCachedDeepCoreDrillBitMesh.Reset();
	GCachedAetherCapacitorRotorMesh.Reset();
	GCachedScryingSpireCrownMesh.Reset();
	GCachedPowerAugmenterCoreMesh.Reset();
	GCachedCalcinatorAgitatorMesh.Reset();
	GCachedManaCoreReactorRingMesh.Reset();
	GCachedDeepBoreMk3BitMesh.Reset();
	GCachedMonolithRingMesh.Reset();
	GCachedMonolithLightningArcMesh.Reset();
	GCachedCelestialAltarAstrolabeMesh.Reset();
	GCachedSingularityForgeNebulaCoreMesh.Reset();
	GCachedSingularityForgeRingsMesh.Reset();
	GCachedAstralGateHaloMesh.Reset();
	GCachedLeyWellResonatorPlungerMesh.Reset();
	GCachedLeyLineExtractorBeamMesh.Reset();
	GCachedLeyLineExtractorRodMesh.Reset();
	GCachedLeyLineExtractorPitmanMesh.Reset();
	GCachedLeyLineExtractorFlywheelsMesh.Reset();
	GCachedAlchemicalBottlerCarouselMesh.Reset();
	GCachedAetherCombustionEngineFlywheelsMesh.Reset();
	GCachedGeothermalVentTapFlywheelsMesh.Reset();
	GCachedBrassFoundryBellowsMesh.Reset();
	GCachedCobbleGearMasonTopWheelMesh.Reset();
	GCachedCobbleGearMasonFlywheelMesh.Reset();
	GCachedCobbleGearMasonGearBigMesh.Reset();
	GCachedCobbleGearMasonPressRamMesh.Reset();
	GCachedTimberSawmillFlywheelMesh.Reset();
	GCachedTimberSawmillPressRamMesh.Reset();
	GCachedTimberAugerMk1BitMesh.Reset();
	GCachedStoneBloomeryBellowsMesh.Reset();
	GCachedSkyRuneStage0SeedMesh.Reset();
	GCachedSkyRuneStage1HexagramMesh.Reset();
	GCachedSkyRuneStage2AstrolabeMesh.Reset();
	GCachedSkyRuneStage3StarWebMesh.Reset();
	GCachedSkyRuneStage4GyroRingsMesh.Reset();
	GCachedSkyRuneStage4VortexMesh.Reset();
	GCachedSkyRuneStage5CrownMesh.Reset();
	GCachedSkyRuneImpactFlareMesh.Reset();
	GCachedSkyPortalArchCrownMesh.Reset();
	GCachedSkyPortalEventHorizonMesh.Reset();
	GCachedSkyPortalStarburstMesh.Reset();
	GCachedBifrostGroundRuneMesh.Reset();
	GCachedBifrostShockwaveMesh.Reset();
	GCachedBifrostCoreMesh.Reset();
	GCachedBifrostHelixAMesh.Reset();
	GCachedBifrostHelixBMesh.Reset();
	GCachedBifrostSheathMesh.Reset();
	GCachedBifrostPulseRingMesh.Reset();
	GCachedBifrostSparkStreamMesh.Reset();
	GCachedStarlightGlowMat.Reset();
	GCachedSunGoldGlowMat.Reset();
	GCachedArcaneCyanGlowMat.Reset();
	GCachedAstralVioletGlowMat.Reset();
	GCachedEmeraldRuneGlowMat.Reset();
	GCachedRubyBerryGlowMat.Reset();
	GCachedSteamCoachBodyMesh.Reset();
	GCachedIndicatorLanternMesh.Reset();
	GCachedTorchFlameVfxMesh.Reset();
	GCachedHubLanternPostMesh.Reset();
	GCachedVanillaBrazierFireVfx.Reset();
	GCachedVanillaBrazierSmokeVfx.Reset();
	GCachedSteamCoachWheelMesh.Reset();
	GCachedSteamCoachProxyMesh.Reset();
	GCachedClockworkExplorerBodyMesh.Reset();
	GCachedClockworkExplorerWheelMesh.Reset();
	GCachedClockworkExplorerProxyMesh.Reset();
	GCachedHeavySteamWainBodyMesh.Reset();
	GCachedHeavySteamWainWheelMesh.Reset();
	GCachedHeavySteamWainProxyMesh.Reset();
	GCachedTankerCoachBodyMesh.Reset();
	GCachedTankerCoachProxyMesh.Reset();
	GCachedRunedLocomotiveBodyMesh.Reset();
	GCachedRunedLocomotiveCoreMesh.Reset();
	GCachedFreightCarriageBodyMesh.Reset();
	GCachedFreightCargoCrateMesh.Reset();
	GCachedFreightCargoTankMesh.Reset();
	GCachedClockworkOwlMesh.Reset();
	GCachedClockworkAutomatonBodyMesh.Reset();
	GCachedClockworkAutomatonWheelMesh.Reset();
	GCachedClockworkAutomatonKeyMesh.Reset();
	GCachedClockworkAutomatonSteerYokeMesh.Reset();
	GCachedClockworkAutomatonSirenMesh.Reset();
	GCachedClockworkAutomatonDispenserMesh.Reset();
	GCachedClockworkAutomatonProxyMesh.Reset();
	GCachedGildedAutomatonProxyMesh.Reset();
	GCachedMedievalAutomatonBodyMesh.Reset();
	GCachedMedievalAutomatonWheelMesh.Reset();
	GCachedMedievalAutomatonKeyMesh.Reset();
	GCachedMedievalAutomatonSteerYokeMesh.Reset();
	GCachedMedievalAutomatonSirenMesh.Reset();
	GCachedMedievalAutomatonDispenserMesh.Reset();
	GCachedMedievalAutomatonProxyMesh.Reset();
	GCachedGuildTimberWagonBodyMesh.Reset();
	GCachedGuildTimberWagonWheelMesh.Reset();
	GCachedGuildTimberWagonProxyMesh.Reset();
	GCachedGildedAutomatonTorsoMat.Reset();
	GCachedGildedAutomatonChassisMat.Reset();
	GCachedGildedAutomatonWheelMat.Reset();
	GCachedGildedAutomatonKeyMat.Reset();
	GCachedGildedSunGoldMat.Reset();
	GCachedAetherWingHarnessMesh.Reset();
	GCachedArcaneArquebusMesh.Reset();
	GCachedArcaneHoverCloakMesh.Reset();
	GCachedArrivalVesselBodyMesh.Reset();
	GCachedArrivalVesselDoorMesh.Reset();
	GCachedArrivalVesselScreenMesh.Reset();
	GCachedArrivalVesselSeatMesh.Reset();
	GCachedStartingPodCrateMesh.Reset();
	GbAppliedIndicatorLanternOverride = false;
#endif

	GbHooksInstalled = false;
	GbAppliedFactoryLegsSettings = false;
	GbAppliedSeamlessStoneFoundations = false;
	GbAppliedSpirePhaseCaches = false;
	GbAppliedDropPodCaches = false;
	GbAppliedElevatorVisuals = false;
	GCachedElevatorShaft1mMesh.Reset();
	GCachedElevatorShaft4mMesh.Reset();
	GCachedElevatorCapMesh.Reset();
	GCachedElevatorCabinMesh.Reset();
	GCachedElevatorConsoleMesh.Reset();
	GCachedSpirePhase1Mesh.Reset();
	GCachedSpirePhase2Mesh.Reset();
	GCachedSpirePhase3Mesh.Reset();
	GCachedSpirePhase4Mesh.Reset();
	GCachedSpirePhase5Mesh.Reset();
	GCachedSpireBlueprintTableMesh.Reset();
	GCachedCrashSiteVesselMesh.Reset();
	for (TWeakObjectPtr<UStaticMesh>& DebrisCache : GCachedWreckDebrisMeshes)
	{
		DebrisCache.Reset();
	}
	for (TWeakObjectPtr<UStaticMesh>& StageMesh : GTradingPostStageMeshes)
	{
		StageMesh.Reset();
	}
	GAppliedOverrideIds.Reset();
	GRuntimeOverridesByClass.Reset();
}

#if !UE_SERVER
namespace
{
// Dragon replacement for the vanilla wildlife Manta (BP_Manta): one skeletal adult + 8 small static "baby" components.
// BP_Manta is client-local (RemoteRole=ROLE_None) so this is a pure client-side template swap.
// Tuning knobs (mesh space of SK_FF_Dragon: nose = +Y, wing axis = X, up = Z; applied before the adult scale).
constexpr float kDragonAdultScale = 1.6f;      // ~19 m wingspan mesh -> ~30 m in the sky
constexpr float kDragonYawFixDeg = -90.0f;     // mesh nose is +Y; Manta forward is +X
constexpr float kHatchlingBaseScale = 0.20f;   // hatchling mesh is the full dragon pose; shrink it

struct FHatchSlot { FVector Loc; float Scale; float YawDeg; float RollDeg; };
// Loose V-formation trailing the adult (cm, adult mesh space).
const FHatchSlot GHatchSlots[8] = {
	{ FVector(-1500.f, -1700.f,  120.f), 1.00f,   8.f,   6.f },
	{ FVector( 1500.f, -1900.f, -140.f), 0.95f,  -6.f,  -8.f },
	{ FVector(-2400.f, -3000.f,  260.f), 0.85f,  14.f,   4.f },
	{ FVector( 2300.f, -3400.f,  -60.f), 0.90f, -12.f,  -5.f },
	{ FVector(-3300.f, -4600.f, -220.f), 0.80f,   5.f,  10.f },
	{ FVector( 3200.f, -4900.f,  180.f), 0.75f,  -9.f,  -9.f },
	{ FVector(-1000.f, -6200.f,  300.f), 0.70f,  10.f,   3.f },
	{ FVector( 1100.f, -6600.f, -280.f), 0.65f, -14.f,  -3.f },
};

bool EnsureDragonAssetsLoaded(
	USkeletalMesh*& OutDragonMesh,
	UAnimSequence*& OutGlideAnim,
	UStaticMesh*& OutHatchMesh,
	USkeletalMesh*& OutHatchSkelMesh,
	UAnimSequence*& OutHatchAnim)
{
	if (!GCachedDragonMesh.IsValid())
	{
		if (USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_Dragon.SK_FF_Dragon")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FSkeletalMaterial& Slot : Loaded->GetMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonMesh = Loaded;
		}
	}
	if (!GCachedDragonGlideAnim.IsValid())
	{
		if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_Dragon_Anim.SK_FF_Dragon_Anim")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDragonGlideAnim = Loaded;
		}
	}
	if (!GCachedDragonHatchMesh.IsValid())
	{
		if (UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SM_FF_DragonHatchling.SM_FF_DragonHatchling")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FStaticMaterial& Slot : Loaded->GetStaticMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonHatchMesh = Loaded;
		}
	}
	if (!GCachedDragonHatchSkelMesh.IsValid())
	{
		if (USkeletalMesh* Loaded = LoadObject<USkeletalMesh>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_DragonHatchling.SK_FF_DragonHatchling")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			for (const FSkeletalMaterial& Slot : Loaded->GetMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(Slot.MaterialInterface);
			}
			GCachedDragonHatchSkelMesh = Loaded;
		}
	}
	if (!GCachedDragonHatchAnim.IsValid())
	{
		if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, TEXT("/FantisFactory/Creatures/Dragon/SK_FF_DragonHatchling_Anim.SK_FF_DragonHatchling_Anim")))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GCachedDragonHatchAnim = Loaded;
		}
	}
	OutDragonMesh = GCachedDragonMesh.Get();
	OutGlideAnim = GCachedDragonGlideAnim.Get();
	OutHatchMesh = GCachedDragonHatchMesh.Get();
	OutHatchSkelMesh = GCachedDragonHatchSkelMesh.Get();
	OutHatchAnim = GCachedDragonHatchAnim.Get();
	return IsValid(OutDragonMesh) && IsValid(OutGlideAnim) && IsValid(OutHatchMesh);
}

void ConfigureDragonSkeletalComponent(USkeletalMeshComponent* Skel, USkeletalMesh* DragonMesh, UAnimSequence* GlideAnim, const bool bLiveInstance)
{
	if (!IsValid(Skel) || !IsValid(DragonMesh) || !IsValid(GlideAnim))
	{
		return;
	}
	Skel->SetSkeletalMesh(DragonMesh, true);
	Skel->EmptyOverrideMaterials();
	if (bLiveInstance)
	{
		Skel->SetAnimInstanceClass(nullptr);
		Skel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Skel->PlayAnimation(GlideAnim, true);
	}
	else
	{
		Skel->AnimClass = nullptr; // BP_MantaAnim is bound to the Manta skeleton
		Skel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Skel->AnimationData.AnimToPlay = GlideAnim;
		Skel->AnimationData.bSavedLooping = true;
		Skel->AnimationData.bSavedPlaying = true;
	}
	Skel->SetRelativeRotation(FRotator(0.f, kDragonYawFixDeg, 0.f));
	Skel->SetRelativeScale3D(FVector(kDragonAdultScale));
}

void ConfigureDragonHatchlingComponent(UStaticMeshComponent* Baby, UStaticMesh* HatchMesh, const FString& CompName)
{
	if (!IsValid(Baby) || !IsValid(HatchMesh))
	{
		return;
	}
	const FString Digits = CompName.RightChop(FString(TEXT("StaticMesh")).Len());
	const int32 SlotIdx = FMath::Clamp(Digits.IsEmpty() ? 0 : FCString::Atoi(*Digits), 0, 7);
	const FHatchSlot& Slot = GHatchSlots[SlotIdx];
	Baby->SetStaticMesh(HatchMesh);
	Baby->EmptyOverrideMaterials();
	Baby->SetRelativeLocation(Slot.Loc);
	Baby->SetRelativeRotation(FRotator(0.f, Slot.YawDeg, Slot.RollDeg));
	Baby->SetRelativeScale3D(FVector(kHatchlingBaseScale * Slot.Scale));
}

void SilenceVanillaMantaAkComponents(AFGManta* Manta)
{
	if (!IsValid(Manta))
	{
		return;
	}
	TArray<UAkComponent*> AkComponents;
	Manta->GetComponents<UAkComponent>(AkComponents);
	for (UAkComponent* Ak : AkComponents)
	{
		if (!IsValid(Ak))
		{
			continue;
		}
		Ak->Stop();
		Ak->AkAudioEvent = nullptr;
		Ak->SetOutputBusVolume(0.0f);
		if (Ak->IsActive())
		{
			Ak->Deactivate();
		}
	}
}

void OnMantaBeginPlayInternal(AFGManta* Manta)
{
	if (!IsValid(Manta) || IsRunningDedicatedServer())
	{
		return;
	}
	SilenceVanillaMantaAkComponents(Manta);
	USkeletalMesh* DragonMesh = nullptr;
	UAnimSequence* GlideAnim = nullptr;
	UStaticMesh* HatchMesh = nullptr;
	USkeletalMesh* HatchSkelMesh = nullptr;
	UAnimSequence* HatchAnim = nullptr;
	if (!EnsureDragonAssetsLoaded(DragonMesh, GlideAnim, HatchMesh, HatchSkelMesh, HatchAnim))
	{
		return;
	}

	const FName HatchTag(TEXT("FF_DragonHatchlingSkel"));
	int32 SkeletalPatched = 0;
	int32 BabiesPatched = 0;
	USkeletalMeshComponent* AdultSkel = nullptr;
	TArray<USkeletalMeshComponent*> SkelComponents;
	Manta->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* Skel : SkelComponents)
	{
		if (IsValid(Skel) && !Skel->ComponentTags.Contains(HatchTag))
		{
			ConfigureDragonSkeletalComponent(Skel, DragonMesh, GlideAnim, true);
			AdultSkel = Skel;
			++SkeletalPatched;
		}
	}

	const bool bUseSkeletalHatchlings = IsValid(HatchSkelMesh) && IsValid(HatchAnim);
	TArray<UStaticMeshComponent*> StaticComponents;
	Manta->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* Baby : StaticComponents)
	{
		if (!IsValid(Baby))
		{
			continue;
		}
		if (bUseSkeletalHatchlings)
		{
			const FString CompName = Baby->GetName();
			const FString Digits = CompName.RightChop(FString(TEXT("StaticMesh")).Len());
			const int32 SlotIdx = FMath::Clamp(Digits.IsEmpty() ? 0 : FCString::Atoi(*Digits), 0, 7);
			const FHatchSlot& Slot = GHatchSlots[SlotIdx];

			HideMeshRenderPassOnly(Baby);
			Baby->SetCollisionEnabled(ECollisionEnabled::NoCollision);

			const FName HatchCompName(*FString::Printf(TEXT("FF_DragonHatchling_%d"), SlotIdx));
			USkeletalMeshComponent* HatchSkel = nullptr;
			for (USkeletalMeshComponent* Existing : SkelComponents)
			{
				if (IsValid(Existing) && Existing->GetFName() == HatchCompName)
				{
					HatchSkel = Existing;
					break;
				}
			}
			if (!IsValid(HatchSkel))
			{
				HatchSkel = NewObject<USkeletalMeshComponent>(Manta, HatchCompName);
				if (IsValid(HatchSkel))
				{
					HatchSkel->ComponentTags.AddUnique(HatchTag);
					USceneComponent* AttachTarget = IsValid(AdultSkel) ? static_cast<USceneComponent*>(AdultSkel) : Manta->GetRootComponent();
					if (IsValid(AttachTarget))
					{
						HatchSkel->AttachToComponent(AttachTarget, FAttachmentTransformRules::KeepRelativeTransform, NAME_None);
					}
					HatchSkel->RegisterComponent();
				}
			}
			if (IsValid(HatchSkel))
			{
				HatchSkel->SetSkeletalMesh(HatchSkelMesh, true);
				HatchSkel->EmptyOverrideMaterials();
				HatchSkel->SetAnimInstanceClass(nullptr);
				HatchSkel->SetAnimationMode(EAnimationMode::AnimationSingleNode);
				HatchSkel->PlayAnimation(HatchAnim, true);
				HatchSkel->SetPosition(FMath::Fmod(SlotIdx * 0.67f, 4.5f), false);
				HatchSkel->SetPlayRate(0.88f + (SlotIdx % 4) * 0.08f);
				HatchSkel->SetRelativeLocation(Slot.Loc);
				HatchSkel->SetRelativeRotation(FRotator(0.f, Slot.YawDeg, Slot.RollDeg));
				HatchSkel->SetRelativeScale3D(FVector(kHatchlingBaseScale * Slot.Scale));
				HatchSkel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				HatchSkel->SetGenerateOverlapEvents(false);
				++BabiesPatched;
			}
		}
		else
		{
			if (Baby->GetAttachSocketName() != NAME_None && Baby->GetAttachParent())
			{
				Baby->AttachToComponent(Baby->GetAttachParent(), FAttachmentTransformRules::KeepRelativeTransform, NAME_None);
			}
			ConfigureDragonHatchlingComponent(Baby, HatchMesh, Baby->GetName());
			++BabiesPatched;
		}
	}
	UE_LOG(LogFantisFactory, Log, TEXT("MantaDragon: OnMantaBeginPlay patched '%s' (adult skeletal=%d, hatchlings=%d, skelHatch=%d)."),
		*Manta->GetName(), SkeletalPatched, BabiesPatched, bUseSkeletalHatchlings ? 1 : 0);

	// Register this Sky Dragon for occasional fire-breath VFX, distant roars, and rare Master Aldric reactions.
	if (IsValid(AdultSkel))
	{
		RegisterSkyDragonFireShowInternalImpl(Manta, AdultSkel);
	}
}

bool ApplyMantaDragonOverride()
{
	USkeletalMesh* DragonMesh = nullptr;
	UAnimSequence* GlideAnim = nullptr;
	UStaticMesh* HatchMesh = nullptr;
	USkeletalMesh* HatchSkelMesh = nullptr;
	UAnimSequence* HatchAnim = nullptr;
	UClass* MantaClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Character/Creature/Wildlife/Manta/BP_Manta.BP_Manta_C"));
	UBlueprintGeneratedClass* MantaBPGC = Cast<UBlueprintGeneratedClass>(MantaClass);
	if (!EnsureDragonAssetsLoaded(DragonMesh, GlideAnim, HatchMesh, HatchSkelMesh, HatchAnim) || !IsValid(MantaBPGC) || !MantaBPGC->SimpleConstructionScript)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("MantaDragon: assets/class not ready (mesh=%d anim=%d hatch=%d manta=%d); will retry."),
			IsValid(DragonMesh), IsValid(GlideAnim), IsValid(HatchMesh), IsValid(MantaBPGC));
		return false;
	}

	int32 SkeletalPatched = 0;
	int32 BabiesPatched = 0;
	for (USCS_Node* Node : MantaBPGC->SimpleConstructionScript->GetAllNodes())
	{
		if (!IsValid(Node))
		{
			continue;
		}
		UActorComponent* Template = Node->GetActualComponentTemplate(MantaBPGC);
		if (!Template)
		{
			Template = Node->ComponentTemplate;
		}
		if (USkeletalMeshComponent* Skel = Cast<USkeletalMeshComponent>(Template))
		{
			ConfigureDragonSkeletalComponent(Skel, DragonMesh, GlideAnim, false);
			Node->CookedComponentInstancingData.bHasValidCookedData = false;
			++SkeletalPatched;
		}
		else if (UStaticMeshComponent* Baby = Cast<UStaticMeshComponent>(Template))
		{
			ConfigureDragonHatchlingComponent(Baby, HatchMesh, Node->GetVariableName().ToString());
			// Manta babies hang on spine_01/spine_02; the dragon skeleton has no such bones -> attach to the component origin.
			Node->AttachToName = NAME_None;
			Node->CookedComponentInstancingData.bHasValidCookedData = false;
			++BabiesPatched;
		}
		else if (UAkComponent* AkTemplate = Cast<UAkComponent>(Template))
		{
			// Strip vanilla Manta whale call AkAudioEvent from BP_Manta template.
			AkTemplate->AkAudioEvent = nullptr;
			AkTemplate->SetOutputBusVolume(0.0f);
			AkTemplate->bAutoActivate = false;
			Node->CookedComponentInstancingData.bHasValidCookedData = false;
		}
	}
	for (auto& Pair : MantaBPGC->CookedComponentInstancingData)
	{
		Pair.Value.bHasValidCookedData = false;
	}
	UE_LOG(LogFantisFactory, Log, TEXT("MantaDragon: patched BP_Manta templates (adult skeletal=%d, hatchlings=%d)."), SkeletalPatched, BabiesPatched);
	return SkeletalPatched > 0;
}
} // namespace

void FFantisVisualPatcher::OnMantaBeginPlay(AFGManta* Manta)
{
	OnMantaBeginPlayInternal(Manta);
}

// ============================================================================
// Sky Dragon Fire Breath VFX, Distant Roars & Rare Comedic Master Aldric VO
// ============================================================================
namespace
{
constexpr int32 kDragonFirePuffPoolSize = 44;
constexpr int32 kDragonFireSparkPoolSize = 24;

struct FDragonFirePuff
{
	TWeakObjectPtr<UStaticMeshComponent> Comp;
	TWeakObjectPtr<UMaterialInstanceDynamic> MID;
	bool bActive = false;
	FVector WorldPos = FVector::ZeroVector;
	FVector WorldVel = FVector::ZeroVector;
	float Age = 0.0f;
	float Lifetime = 1.15f;
	float StartScale = 0.85f;
	float EndScale = 4.6f;
	float RollDeg = 0.0f;
	float RollRate = 0.0f;
	float AspectX = 1.10f;
	float AspectY = 0.92f;
};

struct FDragonFireSpark
{
	TWeakObjectPtr<UStaticMeshComponent> Comp;
	bool bActive = false;
	FVector WorldPos = FVector::ZeroVector;
	FVector WorldVel = FVector::ZeroVector;
	float Age = 0.0f;
	float Lifetime = 0.85f;
	float BaseScale = 1.8f;
};

struct FTrackedSkyDragonFireState
{
	TWeakObjectPtr<AFGManta> Manta;
	TWeakObjectPtr<USkeletalMeshComponent> AdultSkel;
	TWeakObjectPtr<UStaticMeshComponent> MouthCore;
	TWeakObjectPtr<UMaterialInstanceDynamic> MouthCoreMID;
	TWeakObjectPtr<UStaticMeshComponent> FlameLances[2];
	TWeakObjectPtr<UMaterialInstanceDynamic> FlameLanceMIDs[2];
	TWeakObjectPtr<UMaterialInstanceDynamic> SharedSparkMID;
	TWeakObjectPtr<UPointLightComponent> ThroatLight;
	TWeakObjectPtr<UPointLightComponent> PlumeLight;
	TArray<FDragonFirePuff> Puffs;
	TArray<FDragonFireSpark> Sparks;
	FVector PrevMantaPos = FVector::ZeroVector;
	FVector SmoothedMantaVel = FVector::ZeroVector;
	bool bHasPrevMantaPos = false;
	float AkSilenceCheckCountdown = 1.0f;
	float NextBreathCountdown = 45.0f;
	float NextSoloRoarCountdown = 140.0f;
	bool bBreathing = false;
	bool bIgnitedFire = false;
	float BreathElapsed = 0.0f;
	float PuffSpawnAccum = 0.0f;
	float SparkSpawnAccum = 0.0f;
	bool bPendingAldricQuip = false;
	float AldricQuipDelay = 0.0f;
	bool bForceNextAldricQuip = false;
};

TArray<FTrackedSkyDragonFireState> GTrackedSkyDragonFireShows;
double GNextAldricDragonQuipAllowedTime = -1.0;
TWeakObjectPtr<UWorld> GAldricDragonQuipPlayedWorld;
int32 GLastAldricDragonQuipIdx = -1;

TWeakObjectPtr<UStaticMesh> GCachedDragonFireGasDiscMesh;
TWeakObjectPtr<UMaterialInterface> GCachedDragonFireGasMat;
TWeakObjectPtr<UStaticMesh> GCachedDragonFireCometMesh;
TWeakObjectPtr<UStaticMesh> GCachedDragonFireSparkMesh;
TWeakObjectPtr<UMaterialInterface> GCachedDragonFireEmberMat;

struct FAldricDragonQuipSpec
{
	const TCHAR* AssetPath;
	const TCHAR* Subtitle;
};

constexpr FAldricDragonQuipSpec kAldricDragonQuips[] = {
	{
		TEXT("/FantisFactoryMedia/Audio/VO/Creatures/VO_FF_Aldric_DragonRoar_01.VO_FF_Aldric_DragonRoar_01"),
		TEXT("Ah, do ignore the winged lizard overhead, apprentice. The Guild's fire insurance explicitly excludes acts of sky-bound reptiles.")
	},
	{
		TEXT("/FantisFactoryMedia/Audio/VO/Creatures/VO_FF_Aldric_DragonRoar_02.VO_FF_Aldric_DragonRoar_02"),
		TEXT("Lovely. Simply lovely. Try not to build your timber storehouses directly beneath its flight path. I refuse to draft another singed-lumber requisition.")
	},
	{
		TEXT("/FantisFactoryMedia/Audio/VO/Creatures/VO_FF_Aldric_DragonRoar_03.VO_FF_Aldric_DragonRoar_03"),
		TEXT("Hear that? Magnificent beast, dreadful table manners. Keep your cloak tucked in and your roof tiles well mortared.")
	},
	{
		TEXT("/FantisFactoryMedia/Audio/VO/Creatures/VO_FF_Aldric_DragonRoar_04.VO_FF_Aldric_DragonRoar_04"),
		TEXT("Marvelous acoustics from up there! Though if it torches the conveyor rollers again, I am deducting the planks from your stipend.")
	},
};

constexpr const TCHAR* kDragonRoarSfxPaths[2] = {
	TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Dragon_Roar_01.SW_FF_Dragon_Roar_01"),
	TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Dragon_Roar_02.SW_FF_Dragon_Roar_02"),
};

constexpr const TCHAR* kDragonFireSfxPaths[2] = {
	TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Dragon_FireBreath_01.SW_FF_Dragon_FireBreath_01"),
	TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Dragon_FireBreath_02.SW_FF_Dragon_FireBreath_02"),
};

void EnsureSkyDragonFireVfxAssetsLoaded()
{
	if (!GCachedTorchFlameVfxMesh.IsValid())
	{
		if (UStaticMesh* FlameAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Shop/Meshes/SM_FF_TorchFlame.SM_FF_TorchFlame")))
		{
			FFantisFactoryModule::KeepAssetAlive(FlameAsset);
			GCachedTorchFlameVfxMesh = FlameAsset;
		}
	}
	if (!GCachedDragonFireGasDiscMesh.IsValid())
	{
		if (UStaticMesh* DiscAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier05/Meshes/SM_FF_CisternGasLayer.SM_FF_CisternGasLayer")))
		{
			FFantisFactoryModule::KeepAssetAlive(DiscAsset);
			GCachedDragonFireGasDiscMesh = DiscAsset;
		}
	}
	if (!GCachedDragonFireGasMat.IsValid())
	{
		if (UMaterialInterface* GasMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/FantisFactory/Materials/M_FF_CisternGas.M_FF_CisternGas")))
		{
			FFantisFactoryModule::KeepAssetAlive(GasMat);
			GCachedDragonFireGasMat = GasMat;
		}
	}
	if (!GCachedDragonFireCometMesh.IsValid())
	{
		if (UStaticMesh* CometAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_CometTrail.SM_FF_Spell_CometTrail")))
		{
			FFantisFactoryModule::KeepAssetAlive(CometAsset);
			GCachedDragonFireCometMesh = CometAsset;
		}
	}
	if (!GCachedDragonFireSparkMesh.IsValid())
	{
		if (UStaticMesh* SparkAsset = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_SparkMote.SM_FF_Spell_SparkMote")))
		{
			FFantisFactoryModule::KeepAssetAlive(SparkAsset);
			GCachedDragonFireSparkMesh = SparkAsset;
		}
	}
	if (!GCachedDragonFireEmberMat.IsValid())
	{
		if (UMaterialInterface* EmberMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/FantisFactory/Materials/M_FF_EmberGlow.M_FF_EmberGlow")))
		{
			FFantisFactoryModule::KeepAssetAlive(EmberMat);
			GCachedDragonFireEmberMat = EmberMat;
		}
	}
}

void ComputeSkyDragonMouthPose(
	const AFGManta* Manta,
	const USkeletalMeshComponent* AdultSkel,
	FVector& OutMouthPos,
	FVector& OutAimDir)
{
	const FVector Forward = Manta->GetActorForwardVector().GetSafeNormal();
	const FVector Up = Manta->GetActorUpVector().GetSafeNormal();
	static const FName kHeadBoneName(TEXT("MountainDragon_ Head"));

	if (IsValid(AdultSkel) && AdultSkel->DoesSocketExist(kHeadBoneName))
	{
		const FVector HeadLoc = AdultSkel->GetSocketLocation(kHeadBoneName);
		// Pulled slightly inside the open jaws so the torrent erupts cleanly from the throat.
		OutMouthPos = HeadLoc + Forward * 165.0f - Up * 30.0f;
	}
	else if (IsValid(AdultSkel))
	{
		OutMouthPos = AdultSkel->GetComponentLocation() + Forward * 820.0f + Up * 480.0f;
	}
	else
	{
		OutMouthPos = Manta->GetActorLocation() + Forward * 820.0f + Up * 480.0f;
	}
	OutAimDir = (Forward - Up * 0.24f).GetSafeNormal();
}

void HideAllDragonBreathVisuals(FTrackedSkyDragonFireState& State)
{
	if (UStaticMeshComponent* Core = State.MouthCore.Get(); IsValid(Core))
	{
		Core->SetVisibility(false, false);
	}
	for (int32 k = 0; k < 2; ++k)
	{
		if (UStaticMeshComponent* Lance = State.FlameLances[k].Get(); IsValid(Lance))
		{
			Lance->SetVisibility(false, false);
		}
	}
	for (FDragonFirePuff& Puff : State.Puffs)
	{
		Puff.bActive = false;
		if (UStaticMeshComponent* Comp = Puff.Comp.Get(); IsValid(Comp))
		{
			Comp->SetVisibility(false, false);
		}
	}
	for (FDragonFireSpark& Spark : State.Sparks)
	{
		Spark.bActive = false;
		if (UStaticMeshComponent* Comp = Spark.Comp.Get(); IsValid(Comp))
		{
			Comp->SetVisibility(false, false);
		}
	}
	if (UPointLightComponent* Light = State.ThroatLight.Get(); IsValid(Light))
	{
		Light->SetIntensity(0.0f);
		Light->SetVisibility(false, false);
	}
	if (UPointLightComponent* Light = State.PlumeLight.Get(); IsValid(Light))
	{
		Light->SetIntensity(0.0f);
		Light->SetVisibility(false, false);
	}
}

void EnsureSkyDragonBreathComponents(FTrackedSkyDragonFireState& State)
{
	AFGManta* Manta = State.Manta.Get();
	USkeletalMeshComponent* AdultSkel = State.AdultSkel.Get();
	if (!IsValid(Manta) || !IsValid(AdultSkel))
	{
		return;
	}

	EnsureSkyDragonFireVfxAssetsLoaded();
	USceneComponent* RootComp = Manta->GetRootComponent();
	if (!IsValid(RootComp))
	{
		RootComp = AdultSkel;
	}

	// 1A. Incandescent throat flare inside the open jaws
	if (!State.MouthCore.IsValid() && GCachedTorchFlameVfxMesh.IsValid())
	{
		if (UStaticMeshComponent* Core = NewObject<UStaticMeshComponent>(Manta, FName(TEXT("FF_DragonMouthFlameCore")), RF_Transient))
		{
			Core->SetStaticMesh(GCachedTorchFlameVfxMesh.Get());
			Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Core->SetGenerateOverlapEvents(false);
			Core->SetCastShadow(false);
			Core->bReceivesDecals = false;
			Core->SetUsingAbsoluteLocation(true);
			Core->SetUsingAbsoluteRotation(true);
			Core->SetUsingAbsoluteScale(true);
			Core->SetVisibility(false, false);
			if (GCachedDragonFireEmberMat.IsValid())
			{
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(GCachedDragonFireEmberMat.Get(), Core))
				{
					MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), FLinearColor(1.0f, 0.88f, 0.42f, 1.0f));
					MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 34.0f);
					Core->SetMaterial(0, MID);
					State.MouthCoreMID = MID;
				}
			}
			Core->SetupAttachment(RootComp);
			Core->RegisterComponent();
			State.MouthCore = Core;
		}
	}

	// 1B. Twin counter-rotating helical molten flame lances (white-gold inner + fiery-orange outer)
	static const FName kLanceNames[2] = {
		FName(TEXT("FF_DragonFireLance_Inner")),
		FName(TEXT("FF_DragonFireLance_Outer")),
	};
	for (int32 k = 0; k < 2; ++k)
	{
		if (!State.FlameLances[k].IsValid() && GCachedDragonFireCometMesh.IsValid() && GCachedDragonFireEmberMat.IsValid())
		{
			if (UStaticMeshComponent* Lance = NewObject<UStaticMeshComponent>(Manta, kLanceNames[k], RF_Transient))
			{
				Lance->SetStaticMesh(GCachedDragonFireCometMesh.Get());
				Lance->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Lance->SetGenerateOverlapEvents(false);
				Lance->SetCastShadow(false);
				Lance->bReceivesDecals = false;
				Lance->SetUsingAbsoluteLocation(true);
				Lance->SetUsingAbsoluteRotation(true);
				Lance->SetUsingAbsoluteScale(true);
				Lance->SetVisibility(false, false);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(GCachedDragonFireEmberMat.Get(), Lance))
				{
					const FLinearColor Col = (k == 0)
						? FLinearColor(1.0f, 0.84f, 0.36f, 1.0f)
						: FLinearColor(1.0f, 0.36f, 0.03f, 1.0f);
					MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), Col);
					MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), (k == 0) ? 28.0f : 18.5f);
					Lance->SetMaterial(0, MID);
					State.FlameLanceMIDs[k] = MID;
				}
				Lance->SetupAttachment(RootComp);
				Lance->RegisterComponent();
				State.FlameLances[k] = Lance;
			}
		}
	}

	// 2. Pooled volumetric camera-facing fire puffs using M_FF_CisternGas on SM_FF_CisternGasLayer
	//    (soft radial (1 - 4*r^2)^2 edge falloff + 2-octave scrolling turbulence = zero hard edges, zero black smoke!)
	if (State.Puffs.Num() < kDragonFirePuffPoolSize
		&& GCachedDragonFireGasDiscMesh.IsValid()
		&& GCachedDragonFireGasMat.IsValid())
	{
		State.Puffs.Reserve(kDragonFirePuffPoolSize);
		while (State.Puffs.Num() < kDragonFirePuffPoolSize)
		{
			const int32 Idx = State.Puffs.Num();
			FDragonFirePuff Puff;
			const FName PuffName(*FString::Printf(TEXT("FF_DragonFirePuff_%02d"), Idx));
			if (UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Manta, PuffName, RF_Transient))
			{
				Comp->SetStaticMesh(GCachedDragonFireGasDiscMesh.Get());
				Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Comp->SetGenerateOverlapEvents(false);
				Comp->SetCastShadow(false);
				Comp->bReceivesDecals = false;
				Comp->SetUsingAbsoluteLocation(true);
				Comp->SetUsingAbsoluteRotation(true);
				Comp->SetUsingAbsoluteScale(true);
				Comp->SetVisibility(false, false);
				if (UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(GCachedDragonFireGasMat.Get(), Comp))
				{
					MID->SetScalarParameterValue(FName(TEXT("LayerOffset")), FMath::FRandRange(0.0f, 14.0f));
					MID->SetScalarParameterValue(FName(TEXT("GasSpeed")), FMath::FRandRange(2.3f, 3.4f));
					MID->SetScalarParameterValue(FName(TEXT("GasDensity")), 0.0f);
					MID->SetScalarParameterValue(FName(TEXT("GasEmissive")), 0.0f);
					Comp->SetMaterial(0, MID);
					Puff.MID = MID;
				}
				Comp->SetupAttachment(RootComp);
				Comp->RegisterComponent();
				Puff.Comp = Comp;
			}
			State.Puffs.Add(MoveTemp(Puff));
		}
	}

	// 3. Pooled streaking glowing ember shards (SM_FF_Spell_SparkMote)
	if (!State.SharedSparkMID.IsValid() && GCachedDragonFireEmberMat.IsValid())
	{
		if (UMaterialInstanceDynamic* SparkMID = UMaterialInstanceDynamic::Create(GCachedDragonFireEmberMat.Get(), Manta))
		{
			SparkMID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), FLinearColor(1.0f, 0.65f, 0.14f, 1.0f));
			SparkMID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 30.0f);
			State.SharedSparkMID = SparkMID;
		}
	}
	if (State.Sparks.Num() < kDragonFireSparkPoolSize && GCachedDragonFireSparkMesh.IsValid())
	{
		State.Sparks.Reserve(kDragonFireSparkPoolSize);
		while (State.Sparks.Num() < kDragonFireSparkPoolSize)
		{
			const int32 Idx = State.Sparks.Num();
			FDragonFireSpark Spark;
			const FName SparkName(*FString::Printf(TEXT("FF_DragonFireSpark_%02d"), Idx));
			if (UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Manta, SparkName, RF_Transient))
			{
				Comp->SetStaticMesh(GCachedDragonFireSparkMesh.Get());
				Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Comp->SetGenerateOverlapEvents(false);
				Comp->SetCastShadow(false);
				Comp->bReceivesDecals = false;
				Comp->SetUsingAbsoluteLocation(true);
				Comp->SetUsingAbsoluteRotation(true);
				Comp->SetUsingAbsoluteScale(true);
				Comp->SetVisibility(false, false);
				if (State.SharedSparkMID.IsValid())
				{
					Comp->SetMaterial(0, State.SharedSparkMID.Get());
				}
				Comp->SetupAttachment(RootComp);
				Comp->RegisterComponent();
				Spark.Comp = Comp;
			}
			State.Sparks.Add(MoveTemp(Spark));
		}
	}

	// 4. Dual dynamic sky firelights (throat light + mid-plume inferno bounce light)
	if (!State.ThroatLight.IsValid())
	{
		if (UPointLightComponent* Light = NewObject<UPointLightComponent>(Manta, FName(TEXT("FF_DragonThroatFireLight")), RF_Transient))
		{
			Light->SetLightColor(FLinearColor(1.0f, 0.56f, 0.16f), true);
			Light->SetAttenuationRadius(9500.0f);
			Light->SetIntensity(0.0f);
			Light->SetCastShadows(false);
			Light->SetUsingAbsoluteLocation(true);
			Light->SetVisibility(false, false);
			Light->SetupAttachment(RootComp);
			Light->RegisterComponent();
			State.ThroatLight = Light;
		}
	}
	if (!State.PlumeLight.IsValid())
	{
		if (UPointLightComponent* Light = NewObject<UPointLightComponent>(Manta, FName(TEXT("FF_DragonPlumeFireLight")), RF_Transient))
		{
			Light->SetLightColor(FLinearColor(1.0f, 0.36f, 0.06f), true);
			Light->SetAttenuationRadius(16500.0f);
			Light->SetIntensity(0.0f);
			Light->SetCastShadows(false);
			Light->SetUsingAbsoluteLocation(true);
			Light->SetVisibility(false, false);
			Light->SetupAttachment(RootComp);
			Light->RegisterComponent();
			State.PlumeLight = Light;
		}
	}
}

void SpawnDragonFirePuff(
	FTrackedSkyDragonFireState& State,
	const FVector& MouthPos,
	const FVector& AimDir,
	const FVector& MantaVel)
{
	if (State.Puffs.Num() == 0)
	{
		return;
	}
	int32 PickIdx = INDEX_NONE;
	float OldestAge = -1.0f;
	for (int32 i = 0; i < State.Puffs.Num(); ++i)
	{
		if (!State.Puffs[i].bActive)
		{
			PickIdx = i;
			break;
		}
		if (State.Puffs[i].Age > OldestAge)
		{
			OldestAge = State.Puffs[i].Age;
			PickIdx = i;
		}
	}
	if (PickIdx == INDEX_NONE)
	{
		return;
	}

	FDragonFirePuff& Puff = State.Puffs[PickIdx];
	Puff.bActive = true;
	Puff.Age = 0.0f;
	Puff.Lifetime = FMath::FRandRange(1.05f, 1.32f);
	Puff.StartScale = FMath::FRandRange(0.75f, 1.05f);
	Puff.EndScale = FMath::FRandRange(4.0f, 5.2f);
	Puff.RollDeg = FMath::FRandRange(0.0f, 360.0f);
	Puff.RollRate = FMath::FRandRange(-95.0f, 95.0f);
	Puff.AspectX = FMath::FRandRange(1.04f, 1.20f);
	Puff.AspectY = FMath::FRandRange(0.84f, 0.98f);

	const FVector ConeDir = FMath::VRandCone(AimDir, FMath::DegreesToRadians(6.5f));
	const FVector Jitter(
		FMath::FRandRange(-26.0f, 26.0f),
		FMath::FRandRange(-26.0f, 26.0f),
		FMath::FRandRange(-20.0f, 20.0f));
	Puff.WorldPos = MouthPos + AimDir * 42.0f + Jitter;
	Puff.WorldVel = MantaVel * 0.90f + ConeDir * FMath::FRandRange(2850.0f, 3600.0f);

	if (UMaterialInstanceDynamic* MID = Puff.MID.Get(); IsValid(MID))
	{
		MID->SetScalarParameterValue(FName(TEXT("LayerOffset")), FMath::FRandRange(0.0f, 16.0f));
		MID->SetScalarParameterValue(FName(TEXT("GasSpeed")), FMath::FRandRange(2.4f, 3.6f));
	}
	if (UStaticMeshComponent* Comp = Puff.Comp.Get(); IsValid(Comp))
	{
		Comp->SetVisibility(true, false);
	}
}

void SpawnDragonFireSpark(
	FTrackedSkyDragonFireState& State,
	const FVector& MouthPos,
	const FVector& AimDir,
	const FVector& MantaVel)
{
	if (State.Sparks.Num() == 0)
	{
		return;
	}
	int32 PickIdx = INDEX_NONE;
	float OldestAge = -1.0f;
	for (int32 i = 0; i < State.Sparks.Num(); ++i)
	{
		if (!State.Sparks[i].bActive)
		{
			PickIdx = i;
			break;
		}
		if (State.Sparks[i].Age > OldestAge)
		{
			OldestAge = State.Sparks[i].Age;
			PickIdx = i;
		}
	}
	if (PickIdx == INDEX_NONE)
	{
		return;
	}

	FDragonFireSpark& Spark = State.Sparks[PickIdx];
	Spark.bActive = true;
	Spark.Age = 0.0f;
	Spark.Lifetime = FMath::FRandRange(0.65f, 1.05f);
	Spark.BaseScale = FMath::FRandRange(1.5f, 2.5f);
	const FVector ConeDir = FMath::VRandCone(AimDir, FMath::DegreesToRadians(17.0f));
	Spark.WorldPos = MouthPos + AimDir * 60.0f + FMath::VRand() * 35.0f;
	Spark.WorldVel = MantaVel * 0.90f + ConeDir * FMath::FRandRange(3700.0f, 5400.0f);
	if (UStaticMeshComponent* Comp = Spark.Comp.Get(); IsValid(Comp))
	{
		Comp->SetVisibility(true, false);
	}
}

void ScheduleRareAldricDragonQuipIfEligible(FTrackedSkyDragonFireState& State, const float DistToPlayerCm, const bool bForce)
{
	if (!bForce && DistToPlayerCm > 28000.0f)
	{
		return;
	}
	UWorld* World = State.Manta.IsValid() ? State.Manta->GetWorld() : nullptr;
	if (!bForce && (!IsValid(World) || GAldricDragonQuipPlayedWorld.Get() == World))
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if (GNextAldricDragonQuipAllowedTime < 0.0)
	{
		// Initial 90-second grace window after world load so Aldric never interrupts intro/load messages.
		GNextAldricDragonQuipAllowedTime = Now + 90.0;
	}
	if (!bForce && Now < GNextAldricDragonQuipAllowedTime)
	{
		return;
	}
	State.bPendingAldricQuip = true;
	State.AldricQuipDelay = 2.6f;
	State.bForceNextAldricQuip = bForce;
	if (!bForce && IsValid(World))
	{
		// Strictly once per loaded world/session so Aldric does not repeat on every dragon flyover.
		GAldricDragonQuipPlayedWorld = World;
	}
}

void StartSkyDragonFireBreath(FTrackedSkyDragonFireState& State, const float DistToPlayerCm, const bool bForceAldricQuip)
{
	AFGManta* Manta = State.Manta.Get();
	USkeletalMeshComponent* AdultSkel = State.AdultSkel.Get();
	if (!IsValid(Manta) || !IsValid(AdultSkel))
	{
		return;
	}

	EnsureSkyDragonBreathComponents(State);
	HideAllDragonBreathVisuals(State);
	State.bBreathing = true;
	State.bIgnitedFire = false;
	State.BreathElapsed = 0.0f;
	State.PuffSpawnAccum = 0.0f;
	State.SparkSpawnAccum = 0.0f;

	const TCHAR* RoarPath = kDragonRoarSfxPaths[FMath::RandRange(0, 1)];
	FFantisAudioPatcher::PlayOneShotAttached(
		AdultSkel,
		RoarPath,
		EFantisAudioBus::Creatures,
		EFantisAttenuationPreset::SkyDragon,
		1.15f,
		FMath::FRandRange(0.93f, 1.07f));

	ScheduleRareAldricDragonQuipIfEligible(State, DistToPlayerCm, bForceAldricQuip);
	UE_LOG(LogFantisFactory, Log, TEXT("MantaDragon: '%s' unleashed Sky Dragon Fire Breath (dist=%.0fm)."),
		*Manta->GetName(), DistToPlayerCm / 100.0f);
}

void RegisterSkyDragonFireShowInternalImpl(AFGManta* Manta, USkeletalMeshComponent* AdultSkel)
{
	if (!IsValid(Manta) || !IsValid(AdultSkel) || IsRunningDedicatedServer())
	{
		return;
	}
	SilenceVanillaMantaAkComponents(Manta);
	for (FTrackedSkyDragonFireState& Existing : GTrackedSkyDragonFireShows)
	{
		if (Existing.Manta.Get() == Manta)
		{
			Existing.AdultSkel = AdultSkel;
			EnsureVisualAnimTickerStarted();
			return;
		}
	}

	FTrackedSkyDragonFireState State;
	State.Manta = Manta;
	State.AdultSkel = AdultSkel;
	State.PrevMantaPos = Manta->GetActorLocation();
	State.bHasPrevMantaPos = true;
	State.NextBreathCountdown = FMath::FRandRange(28.0f, 65.0f);
	State.NextSoloRoarCountdown = FMath::FRandRange(95.0f, 185.0f);
	GTrackedSkyDragonFireShows.Add(MoveTemp(State));
	EnsureVisualAnimTickerStarted();
}

void TickSkyDragonFireShows(const float Dt)
{
	if (GTrackedSkyDragonFireShows.Num() == 0 || IsRunningDedicatedServer())
	{
		return;
	}

	for (int32 i = GTrackedSkyDragonFireShows.Num() - 1; i >= 0; --i)
	{
		FTrackedSkyDragonFireState& State = GTrackedSkyDragonFireShows[i];
		AFGManta* Manta = State.Manta.Get();
		USkeletalMeshComponent* AdultSkel = State.AdultSkel.Get();
		if (!IsValid(Manta) || !IsValid(AdultSkel) || Manta->IsActorBeingDestroyed())
		{
			GTrackedSkyDragonFireShows.RemoveAtSwap(i);
			continue;
		}
		UWorld* World = Manta->GetWorld();
		if (!IsValid(World))
		{
			GTrackedSkyDragonFireShows.RemoveAtSwap(i);
			continue;
		}

		// Periodically ensure any Blueprint-spawned Manta whale UAkComponent stays muted (e.g. after GainedSignificance).
		State.AkSilenceCheckCountdown -= Dt;
		if (State.AkSilenceCheckCountdown <= 0.0f)
		{
			SilenceVanillaMantaAkComponents(Manta);
			State.AkSilenceCheckCountdown = 1.5f;
		}

		// Track smooth dragon flight velocity so fire plumes inherit the dragon's forward momentum.
		const FVector CurMantaPos = Manta->GetActorLocation();
		if (State.bHasPrevMantaPos && Dt > KINDA_SMALL_NUMBER)
		{
			FVector RawVel = (CurMantaPos - State.PrevMantaPos) / Dt;
			if (RawVel.SizeSquared() > 4500.0f * 4500.0f)
			{
				RawVel = RawVel.GetClampedToMaxSize(4500.0f);
			}
			State.SmoothedMantaVel = FMath::VInterpTo(State.SmoothedMantaVel, RawVel, Dt, 8.0f);
		}
		State.PrevMantaPos = CurMantaPos;
		State.bHasPrevMantaPos = true;

		// Handle delayed comedic Master Aldric VO reaction
		if (State.bPendingAldricQuip)
		{
			State.AldricQuipDelay -= Dt;
			if (State.AldricQuipDelay <= 0.0f)
			{
				State.bPendingAldricQuip = false;
				const int32 NumQuips = static_cast<int32>(UE_ARRAY_COUNT(kAldricDragonQuips));
				int32 Idx = FMath::RandRange(0, NumQuips - 1);
				if (NumQuips > 1 && Idx == GLastAldricDragonQuipIdx)
				{
					Idx = (Idx + 1) % NumQuips;
				}
				GLastAldricDragonQuipIdx = Idx;
				FFantisNarrativePatcher::PlayAmbientAldricQuip(
					World,
					kAldricDragonQuips[Idx].AssetPath,
					kAldricDragonQuips[Idx].Subtitle);
			}
		}

		FVector PlayerLoc = FVector::ZeroVector;
		FVector CamLoc = FVector::ZeroVector;
		bool bHasPlayer = false;
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			FRotator CamRot = FRotator::ZeroRotator;
			PC->GetPlayerViewPoint(CamLoc, CamRot);
			if (APawn* Pawn = PC->GetPawn())
			{
				PlayerLoc = Pawn->GetActorLocation();
				bHasPlayer = true;
			}
			else if (!CamLoc.IsNearlyZero())
			{
				PlayerLoc = CamLoc;
				bHasPlayer = true;
			}
		}
		if (CamLoc.IsNearlyZero())
		{
			CamLoc = PlayerLoc;
		}
		const float DistCm = bHasPlayer ? FVector::Dist(CurMantaPos, PlayerLoc) : 1000000.0f;

		if (!State.bBreathing)
		{
			State.NextBreathCountdown -= Dt;
			State.NextSoloRoarCountdown -= Dt;

			if (State.NextBreathCountdown <= 0.0f)
			{
				if (bHasPlayer && DistCm <= 58000.0f)
				{
					StartSkyDragonFireBreath(State, DistCm, false);
					State.NextBreathCountdown = FMath::FRandRange(65.0f, 125.0f);
				}
				else
				{
					State.NextBreathCountdown = FMath::FRandRange(12.0f, 22.0f);
				}
			}
			else if (State.NextSoloRoarCountdown <= 0.0f)
			{
				if (bHasPlayer && DistCm <= 42000.0f)
				{
					const TCHAR* RoarPath = kDragonRoarSfxPaths[FMath::RandRange(0, 1)];
					FFantisAudioPatcher::PlayOneShotAttached(
						AdultSkel,
						RoarPath,
						EFantisAudioBus::Creatures,
						EFantisAttenuationPreset::SkyDragon,
						0.95f,
						FMath::FRandRange(0.90f, 1.08f));
					ScheduleRareAldricDragonQuipIfEligible(State, DistCm, false);
					State.NextSoloRoarCountdown = FMath::FRandRange(160.0f, 310.0f);
				}
				else
				{
					State.NextSoloRoarCountdown = FMath::FRandRange(20.0f, 35.0f);
				}
			}
			continue;
		}

		// Active volumetric dragonfire breath sequence (0.0 -> ~4.9 s until all billowing clouds dissipate)
		State.BreathElapsed += Dt;
		const float T = State.BreathElapsed;

		FVector MouthPos = FVector::ZeroVector;
		FVector AimDir = FVector::ForwardVector;
		ComputeSkyDragonMouthPose(Manta, AdultSkel, MouthPos, AimDir);
		const FRotator CoreRot = FRotationMatrix::MakeFromZ(AimDir).Rotator();

		// Stage 2: Ignite full roaring fire-breath torrent at 0.25 s
		if (!State.bIgnitedFire && T >= 0.25f)
		{
			State.bIgnitedFire = true;
			const TCHAR* FirePath = kDragonFireSfxPaths[FMath::RandRange(0, 1)];
			FFantisAudioPatcher::PlayOneShotAttached(
				AdultSkel,
				FirePath,
				EFantisAudioBus::Creatures,
				EFantisAttenuationPreset::SkyDragon,
				1.15f,
				FMath::FRandRange(0.95f, 1.05f));
			// Burst 3 immediate puffs at ignition so the flame stream erupts instantaneously with zero lag.
			for (int32 b = 0; b < 3; ++b)
			{
				SpawnDragonFirePuff(State, MouthPos, AimDir, State.SmoothedMantaVel);
			}
		}

		// Continuous emission window (0.25 s -> 3.55 s)
		if (T >= 0.25f && T <= 3.55f)
		{
			State.PuffSpawnAccum += Dt;
			constexpr float kPuffInterval = 0.036f;
			int32 SpawnBudget = 3;
			while (State.PuffSpawnAccum >= kPuffInterval && SpawnBudget-- > 0)
			{
				State.PuffSpawnAccum -= kPuffInterval;
				SpawnDragonFirePuff(State, MouthPos, AimDir, State.SmoothedMantaVel);
			}

			State.SparkSpawnAccum += Dt;
			constexpr float kSparkInterval = 0.052f;
			int32 SparkBudget = 2;
			while (State.SparkSpawnAccum >= kSparkInterval && SparkBudget-- > 0)
			{
				State.SparkSpawnAccum -= kSparkInterval;
				SpawnDragonFireSpark(State, MouthPos, AimDir, State.SmoothedMantaVel);
			}
		}

		// Envelopes for throat glow, twin helical inner flame lances, and dynamic sky firelights
		float ThroatEnv = 0.0f;
		if (T < 0.25f)
		{
			ThroatEnv = FMath::Clamp(T / 0.25f, 0.0f, 1.0f) * 0.55f;
		}
		else if (T < 3.55f)
		{
			const float Ramp = FMath::Clamp((T - 0.25f) / 0.20f, 0.0f, 1.0f);
			ThroatEnv = FMath::Lerp(0.55f, 1.0f, Ramp);
		}
		else
		{
			ThroatEnv = FMath::Clamp(1.0f - (T - 3.55f) / 0.70f, 0.0f, 1.0f);
		}

		float LanceEnv = 0.0f;
		if (T >= 0.25f && T < 3.55f)
		{
			LanceEnv = FMath::Clamp((T - 0.25f) / 0.35f, 0.0f, 1.0f);
		}
		else if (T >= 3.55f)
		{
			LanceEnv = FMath::Clamp(1.0f - (T - 3.55f) / 0.55f, 0.0f, 1.0f);
		}

		const float Flicker = 0.88f + 0.12f * FMath::Sin(T * 37.0f) * FMath::Cos(T * 23.0f);

		// Layer 1A: Blazing throat core inside the open jaws
		if (UStaticMeshComponent* Core = State.MouthCore.Get(); IsValid(Core))
		{
			const bool bShowCore = ThroatEnv > 0.03f;
			Core->SetVisibility(bShowCore, false);
			if (bShowCore)
			{
				const float XY = FMath::Lerp(0.8f, 2.0f, ThroatEnv) * Flicker;
				const float ZLen = FMath::Lerp(1.6f, 5.4f, ThroatEnv) * Flicker;
				Core->SetWorldLocationAndRotation(MouthPos + AimDir * (25.0f + 35.0f * ThroatEnv), CoreRot);
				Core->SetWorldScale3D(FVector(XY, XY, ZLen));
				if (UMaterialInstanceDynamic* MID = State.MouthCoreMID.Get(); IsValid(MID))
				{
					MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 34.0f * ThroatEnv * Flicker);
				}
			}
		}

		// Layer 1B: Twin counter-rotating helical molten flame lances shooting out along AimDir
		// SM_FF_Spell_CometTrail extends 1.61 m along local -X, so orient with (-AimDir) so -X points forward along +AimDir!
		const FQuat LanceBaseQuat = (-AimDir).ToOrientationQuat();
		static const float kLanceSpinRate[2] = { 520.0f, -360.0f };
		static const float kLanceBaseLen[2] = { 8.5f, 12.2f };
		static const float kLanceBaseRad[2] = { 5.4f, 8.8f };
		static const float kLanceBaseEmissive[2] = { 28.0f, 19.0f };
		for (int32 k = 0; k < 2; ++k)
		{
			if (UStaticMeshComponent* Lance = State.FlameLances[k].Get(); IsValid(Lance))
			{
				const bool bShowLance = LanceEnv > 0.02f;
				Lance->SetVisibility(bShowLance, false);
				if (bShowLance)
				{
					const float SpinRad = FMath::DegreesToRadians(T * kLanceSpinRate[k] + k * 90.0f);
					const FQuat SpinQuat = LanceBaseQuat * FQuat(FVector::ForwardVector, SpinRad);
					const float LenScale = kLanceBaseLen[k] * FMath::Lerp(0.18f, 1.0f, LanceEnv) * (0.94f + 0.06f * Flicker);
					const float RadScale = kLanceBaseRad[k] * FMath::Lerp(0.45f, 1.0f, LanceEnv) * Flicker;
					Lance->SetWorldLocationAndRotation(MouthPos + AimDir * 25.0f, SpinQuat);
					Lance->SetWorldScale3D(FVector(LenScale, RadScale, RadScale));
					if (UMaterialInstanceDynamic* MID = State.FlameLanceMIDs[k].Get(); IsValid(MID))
					{
						MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), kLanceBaseEmissive[k] * LanceEnv * Flicker);
					}
				}
			}
		}

		// Layer 2: Update all active volumetric billowing fire puffs (camera-facing M_FF_CisternGas discs)
		int32 ActivePuffs = 0;
		for (FDragonFirePuff& Puff : State.Puffs)
		{
			if (!Puff.bActive)
			{
				continue;
			}
			Puff.Age += Dt;
			if (Puff.Age >= Puff.Lifetime)
			{
				Puff.bActive = false;
				if (UStaticMeshComponent* Comp = Puff.Comp.Get(); IsValid(Comp))
				{
					Comp->SetVisibility(false, false);
				}
				continue;
			}

			++ActivePuffs;
			// Smooth aerodynamic drag + upward thermal buoyancy curl at the scorching tail
			const FVector TargetDrift = State.SmoothedMantaVel * 0.35f + FVector(0.0f, 0.0f, 260.0f);
			Puff.WorldVel = FMath::VInterpTo(Puff.WorldVel, TargetDrift, Dt, 0.88f);
			Puff.WorldPos += Puff.WorldVel * Dt;
			Puff.RollDeg += Puff.RollRate * Dt;

			const float u = FMath::Clamp(Puff.Age / Puff.Lifetime, 0.0f, 1.0f);
			const float CurScale = FMath::Lerp(Puff.StartScale, Puff.EndScale, FMath::Pow(u, 0.72f));

			// Thermal color & opacity curve: blinding white-gold -> solar gold -> blazing dragon orange -> deep crimson ember -> clean fade
			FLinearColor FireCol;
			float FireEmissive = 0.0f;
			float FireDensity = 0.0f;
			if (u < 0.16f)
			{
				const float a = u / 0.16f;
				FireCol = FMath::Lerp(FLinearColor(1.00f, 0.92f, 0.56f, 1.0f), FLinearColor(1.00f, 0.62f, 0.14f, 1.0f), a);
				FireEmissive = FMath::Lerp(32.0f, 26.0f, a);
				FireDensity = FMath::Lerp(1.25f, 1.75f, a);
			}
			else if (u < 0.48f)
			{
				const float a = (u - 0.16f) / 0.32f;
				FireCol = FMath::Lerp(FLinearColor(1.00f, 0.62f, 0.14f, 1.0f), FLinearColor(1.00f, 0.28f, 0.025f, 1.0f), a);
				FireEmissive = FMath::Lerp(26.0f, 19.0f, a);
				FireDensity = FMath::Lerp(1.75f, 1.55f, a);
			}
			else if (u < 0.78f)
			{
				const float a = (u - 0.48f) / 0.30f;
				FireCol = FMath::Lerp(FLinearColor(1.00f, 0.28f, 0.025f, 1.0f), FLinearColor(0.88f, 0.10f, 0.01f, 1.0f), a);
				FireEmissive = FMath::Lerp(19.0f, 10.5f, a);
				FireDensity = FMath::Lerp(1.55f, 1.12f, a);
			}
			else
			{
				const float a = (u - 0.78f) / 0.22f;
				FireCol = FMath::Lerp(FLinearColor(0.88f, 0.10f, 0.01f, 1.0f), FLinearColor(0.52f, 0.05f, 0.008f, 1.0f), a);
				FireEmissive = FMath::Lerp(10.5f, 0.0f, a);
				FireDensity = FMath::Lerp(1.12f, 0.0f, a * a);
			}

			if (UStaticMeshComponent* Comp = Puff.Comp.Get(); IsValid(Comp))
			{
				FVector ToCam = (CamLoc - Puff.WorldPos).GetSafeNormal();
				if (ToCam.IsNearlyZero())
				{
					ToCam = -AimDir;
				}
				const FQuat BillQuat = FRotationMatrix::MakeFromZ(ToCam).ToQuat()
					* FQuat(FVector::UpVector, FMath::DegreesToRadians(Puff.RollDeg));
				Comp->SetWorldLocationAndRotation(Puff.WorldPos, BillQuat);
				Comp->SetWorldScale3D(FVector(CurScale * Puff.AspectX, CurScale * Puff.AspectY, 1.0f));
			}
			if (UMaterialInstanceDynamic* MID = Puff.MID.Get(); IsValid(MID))
			{
				MID->SetVectorParameterValue(FName(TEXT("GasColor")), FireCol);
				MID->SetScalarParameterValue(FName(TEXT("GasEmissive")), FireEmissive);
				MID->SetScalarParameterValue(FName(TEXT("GasDensity")), FireDensity);
			}
		}

		// Layer 3: Update all active streaking ember shards
		int32 ActiveSparks = 0;
		for (FDragonFireSpark& Spark : State.Sparks)
		{
			if (!Spark.bActive)
			{
				continue;
			}
			Spark.Age += Dt;
			if (Spark.Age >= Spark.Lifetime)
			{
				Spark.bActive = false;
				if (UStaticMeshComponent* Comp = Spark.Comp.Get(); IsValid(Comp))
				{
					Comp->SetVisibility(false, false);
				}
				continue;
			}

			++ActiveSparks;
			Spark.WorldVel.Z -= 320.0f * Dt;
			Spark.WorldPos += Spark.WorldVel * Dt;
			const float u = FMath::Clamp(Spark.Age / Spark.Lifetime, 0.0f, 1.0f);
			const float Fade = 1.0f - u;
			if (UStaticMeshComponent* Comp = Spark.Comp.Get(); IsValid(Comp))
			{
				const FVector StreakDir = Spark.WorldVel.GetSafeNormal();
				const FRotator StreakRot = FRotationMatrix::MakeFromZ(StreakDir.IsNearlyZero() ? AimDir : StreakDir).Rotator();
				Comp->SetWorldLocationAndRotation(Spark.WorldPos, StreakRot);
				Comp->SetWorldScale3D(FVector(Spark.BaseScale * Fade, Spark.BaseScale * Fade, Spark.BaseScale * 3.8f * Fade));
			}
		}

		// Layer 4: Dual dynamic sky firelights
		if (UPointLightComponent* Light = State.ThroatLight.Get(); IsValid(Light))
		{
			const bool bShowLight = ThroatEnv > 0.02f;
			Light->SetVisibility(bShowLight, false);
			if (bShowLight)
			{
				Light->SetWorldLocation(MouthPos + AimDir * 240.0f);
				Light->SetIntensity(3200.0f * ThroatEnv * Flicker);
			}
		}
		if (UPointLightComponent* Light = State.PlumeLight.Get(); IsValid(Light))
		{
			const bool bShowLight = LanceEnv > 0.02f;
			Light->SetVisibility(bShowLight, false);
			if (bShowLight)
			{
				Light->SetWorldLocation(MouthPos + AimDir * 1250.0f);
				Light->SetIntensity(6500.0f * LanceEnv * Flicker);
			}
		}

		if (T >= 5.35f || (T >= 3.65f && ActivePuffs == 0 && ActiveSparks == 0))
		{
			State.bBreathing = false;
			HideAllDragonBreathVisuals(State);
		}
	}
}

void ClearSkyDragonFireShows(UWorld* CleanupWorld)
{
	for (int32 i = GTrackedSkyDragonFireShows.Num() - 1; i >= 0; --i)
	{
		AFGManta* Manta = GTrackedSkyDragonFireShows[i].Manta.Get();
		if (CleanupWorld == nullptr || !IsValid(Manta) || Manta->GetWorld() == CleanupWorld)
		{
			GTrackedSkyDragonFireShows.RemoveAtSwap(i);
		}
	}
	if (CleanupWorld == nullptr || GAldricDragonQuipPlayedWorld.Get() == CleanupWorld)
	{
		GAldricDragonQuipPlayedWorld.Reset();
		GNextAldricDragonQuipAllowedTime = -1.0;
	}
}

struct FTrackedTemporalLeech
{
	TWeakObjectPtr<AFGItemPickup> Pickup;
	uint8 Tier = 1; // 1 = Blue, 2 = Yellow, 3 = Purple
};

struct FTemporalLeechFieldRuntimeState
{
	bool bEnabled = true;
	TWeakObjectPtr<UWorld> ActiveWorld;
	TWeakObjectPtr<UPostProcessComponent> PostProcessComp;
	TArray<FTrackedTemporalLeech> TrackedLeeches;
	double LastWallSec = 0.0;
	double LastSweepWallSec = -100.0;
	float CurrentAlpha = 0.0f;
	float CurrentTimeDilation = 1.0f;
	float CurrentSaturation = 1.0f;
	float CurrentVignette = 0.40f;
	float CurrentFringe = 0.0f;
	FVector CurrentGainTint = FVector(1.0f, 1.0f, 1.0f);
	bool bAppliedGlobalTimeDilation = false;
};

FTemporalLeechFieldRuntimeState GTemporalLeechField;

uint8 ClassifyWildTemporalLeechTier(const AFGItemPickup* Pickup)
{
	if (!IsValid(Pickup) || Pickup->IsActorBeingDestroyed() || Pickup->IsTemplate())
	{
		return 0;
	}
	const FString ClassName = Pickup->GetClass() ? Pickup->GetClass()->GetName() : FString();
	if (!ClassName.StartsWith(TEXT("BP_Crystal"), ESearchCase::IgnoreCase))
	{
		return 0;
	}
	if (ClassName.Contains(TEXT("mk3"), ESearchCase::IgnoreCase))
	{
		return 3; // Purple Temporal Leech
	}
	if (ClassName.Contains(TEXT("mk2"), ESearchCase::IgnoreCase))
	{
		return 2; // Yellow Temporal Leech
	}
	return 1; // Blue Temporal Leech
}

void RegisterWildTemporalLeechIfApplicable(AFGItemPickup* Pickup)
{
	if (IsRunningDedicatedServer() || !IsValid(Pickup) || Pickup->IsActorBeingDestroyed())
	{
		return;
	}
	const uint8 Tier = ClassifyWildTemporalLeechTier(Pickup);
	if (Tier == 0 || Pickup->IsPickedUp())
	{
		return;
	}
	for (const FTrackedTemporalLeech& Existing : GTemporalLeechField.TrackedLeeches)
	{
		if (Existing.Pickup.Get() == Pickup)
		{
			return;
		}
	}
	FTrackedTemporalLeech Entry;
	Entry.Pickup = Pickup;
	Entry.Tier = Tier;
	GTemporalLeechField.TrackedLeeches.Add(Entry);
}

void ResetTemporalLeechEffects(UWorld* TargetWorld)
{
	if (GTemporalLeechField.bAppliedGlobalTimeDilation)
	{
		UWorld* W = IsValid(TargetWorld) ? TargetWorld : GTemporalLeechField.ActiveWorld.Get();
		if (IsValid(W))
		{
			UGameplayStatics::SetGlobalTimeDilation(W, 1.0f);
		}
		GTemporalLeechField.bAppliedGlobalTimeDilation = false;
	}
	if (UPostProcessComponent* PP = GTemporalLeechField.PostProcessComp.Get())
	{
		if (IsValid(PP))
		{
			PP->bEnabled = false;
			PP->BlendWeight = 0.0f;
		}
	}
	GTemporalLeechField.CurrentAlpha = 0.0f;
	GTemporalLeechField.CurrentTimeDilation = 1.0f;
	GTemporalLeechField.CurrentSaturation = 1.0f;
	GTemporalLeechField.CurrentVignette = 0.40f;
	GTemporalLeechField.CurrentFringe = 0.0f;
	GTemporalLeechField.CurrentGainTint = FVector(1.0f, 1.0f, 1.0f);
}

void ClearTemporalLeechField(UWorld* CleanupWorld)
{
	if (CleanupWorld == nullptr || GTemporalLeechField.ActiveWorld.Get() == CleanupWorld)
	{
		ResetTemporalLeechEffects(CleanupWorld);
		if (UPostProcessComponent* PP = GTemporalLeechField.PostProcessComp.Get())
		{
			if (IsValid(PP))
			{
				PP->DestroyComponent();
			}
		}
		GTemporalLeechField.PostProcessComp.Reset();
		GTemporalLeechField.ActiveWorld.Reset();
		GTemporalLeechField.LastSweepWallSec = -100.0;
	}
	for (int32 i = GTemporalLeechField.TrackedLeeches.Num() - 1; i >= 0; --i)
	{
		AFGItemPickup* P = GTemporalLeechField.TrackedLeeches[i].Pickup.Get();
		if (CleanupWorld == nullptr || !IsValid(P) || P->GetWorld() == CleanupWorld)
		{
			GTemporalLeechField.TrackedLeeches.RemoveAtSwap(i);
		}
	}
}

void SweepWorldTemporalLeeches(UWorld* World)
{
	if (!IsValid(World))
	{
		return;
	}
	for (TActorIterator<AFGItemPickup> It(World); It; ++It)
	{
		RegisterWildTemporalLeechIfApplicable(*It);
	}
}

UPostProcessComponent* EnsureTemporalPostProcessComp(UWorld* World)
{
	if (!IsValid(World))
	{
		return nullptr;
	}
	if (UPostProcessComponent* Existing = GTemporalLeechField.PostProcessComp.Get())
	{
		if (IsValid(Existing) && Existing->GetWorld() == World)
		{
			return Existing;
		}
		if (IsValid(Existing))
		{
			Existing->DestroyComponent();
		}
		GTemporalLeechField.PostProcessComp.Reset();
	}
	AActor* Host = World->GetWorldSettings();
	if (!IsValid(Host))
	{
		return nullptr;
	}
	UPostProcessComponent* PP = NewObject<UPostProcessComponent>(Host, NAME_None, RF_Transient);
	if (!IsValid(PP))
	{
		return nullptr;
	}
	PP->bUnbound = true;
	PP->Priority = 250.0f;
	PP->BlendRadius = 0.0f;
	PP->BlendWeight = 0.0f;
	PP->bEnabled = false;
	PP->RegisterComponent();
	GTemporalLeechField.PostProcessComp = PP;
	return PP;
}

void TickTemporalLeechField()
{
	if (IsRunningDedicatedServer() || !IsInGameThread() || IsEngineExitRequested())
	{
		return;
	}

	const double NowWall = FPlatformTime::Seconds();
	const float RealDt = (GTemporalLeechField.LastWallSec > 0.0)
		? FMath::Clamp(static_cast<float>(NowWall - GTemporalLeechField.LastWallSec), 0.001f, 0.10f)
		: 0.016f;
	GTemporalLeechField.LastWallSec = NowWall;

	UWorld* GameWorld = nullptr;
	APlayerController* LocalPC = nullptr;
	if (GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			UWorld* W = Ctx.World();
			if (IsValid(W) && W->IsGameWorld() && !W->bIsTearingDown)
			{
				if (APlayerController* PC = W->GetFirstPlayerController(); IsValid(PC) && PC->IsLocalController())
				{
					GameWorld = W;
					LocalPC = PC;
					break;
				}
			}
		}
	}

	if (!IsValid(GameWorld) || !IsValid(LocalPC))
	{
		if (GTemporalLeechField.CurrentAlpha > 0.0f || GTemporalLeechField.bAppliedGlobalTimeDilation)
		{
			ResetTemporalLeechEffects(nullptr);
		}
		return;
	}

	if (GTemporalLeechField.ActiveWorld.Get() != GameWorld)
	{
		if (GTemporalLeechField.ActiveWorld.IsValid())
		{
			ResetTemporalLeechEffects(GTemporalLeechField.ActiveWorld.Get());
		}
		GTemporalLeechField.ActiveWorld = GameWorld;
		GTemporalLeechField.LastSweepWallSec = -100.0;
	}

	if (!GTemporalLeechField.bEnabled)
	{
		if (GTemporalLeechField.CurrentAlpha > 0.0f || GTemporalLeechField.bAppliedGlobalTimeDilation)
		{
			ResetTemporalLeechEffects(GameWorld);
		}
		return;
	}

	if ((NowWall - GTemporalLeechField.LastSweepWallSec) >= 2.5)
	{
		GTemporalLeechField.LastSweepWallSec = NowWall;
		SweepWorldTemporalLeeches(GameWorld);
	}

	FVector PlayerLoc = FVector::ZeroVector;
	if (const APawn* Pawn = LocalPC->GetPawn(); IsValid(Pawn))
	{
		PlayerLoc = Pawn->GetActorLocation();
	}
	else
	{
		FRotator UnusedRot;
		LocalPC->GetPlayerViewPoint(PlayerLoc, UnusedRot);
	}

	// Evaluate strongest uncollected wild Temporal Leech field around the player
	float BestAlpha = 0.0f;
	float BestTargetDilation = 1.0f;
	float BestTargetSat = 1.0f;
	float BestTargetVignette = 0.40f;
	float BestTargetFringe = 0.0f;
	FVector BestTargetTint(1.0f, 1.0f, 1.0f);

	for (int32 i = GTemporalLeechField.TrackedLeeches.Num() - 1; i >= 0; --i)
	{
		AFGItemPickup* Pickup = GTemporalLeechField.TrackedLeeches[i].Pickup.Get();
		if (!IsValid(Pickup) || Pickup->IsActorBeingDestroyed() || Pickup->IsPickedUp() || Pickup->GetWorld() != GameWorld)
		{
			GTemporalLeechField.TrackedLeeches.RemoveAtSwap(i);
			continue;
		}
		if (Pickup->IsHidden())
		{
			continue;
		}

		const uint8 Tier = GTemporalLeechField.TrackedLeeches[i].Tier;
		const float OuterR = (Tier == 3) ? 2400.0f : ((Tier == 2) ? 1800.0f : 1300.0f);
		const float InnerR = (Tier == 3) ? 220.0f : ((Tier == 2) ? 200.0f : 180.0f);
		const float DistSq = FVector::DistSquared(PlayerLoc, Pickup->GetActorLocation());
		if (DistSq >= OuterR * OuterR)
		{
			continue;
		}

		const float Dist = FMath::Sqrt(DistSq);
		const float RawT = FMath::Clamp((OuterR - Dist) / FMath::Max(1.0f, OuterR - InnerR), 0.0f, 1.0f);
		const float SmoothAlpha = RawT * RawT * (3.0f - 2.0f * RawT);
		const float TierMinDilation = (Tier == 3) ? 0.38f : ((Tier == 2) ? 0.52f : 0.68f);
		const float TierMinSat = (Tier == 3) ? 0.04f : ((Tier == 2) ? 0.16f : 0.34f);
		const float TierMaxVig = (Tier == 3) ? 0.88f : ((Tier == 2) ? 0.76f : 0.62f);
		const float TierMaxFringe = (Tier == 3) ? 2.4f : ((Tier == 2) ? 1.6f : 1.0f);
		const FVector TierTint = (Tier == 3)
			? FVector(0.95f, 0.92f, 1.05f)
			: ((Tier == 2) ? FVector(1.03f, 0.99f, 0.92f) : FVector(0.93f, 0.97f, 1.04f));

		const float CandDilation = FMath::Lerp(1.0f, TierMinDilation, SmoothAlpha);
		const float CandSat = FMath::Lerp(1.0f, TierMinSat, SmoothAlpha);
		const float CandVig = FMath::Lerp(0.40f, TierMaxVig, SmoothAlpha);
		const float CandFringe = TierMaxFringe * SmoothAlpha;
		const FVector CandTint = FMath::Lerp(FVector(1.0f, 1.0f, 1.0f), TierTint, SmoothAlpha);

		if (SmoothAlpha > BestAlpha || (SmoothAlpha > 0.0f && CandDilation < BestTargetDilation))
		{
			BestAlpha = SmoothAlpha;
			BestTargetDilation = CandDilation;
			BestTargetSat = CandSat;
			BestTargetVignette = CandVig;
			BestTargetFringe = CandFringe;
			BestTargetTint = CandTint;
		}
	}

	// Smoothly pull into the chrono-well; snap back briskly when collected or exited
	const float InterpRate = (BestAlpha > GTemporalLeechField.CurrentAlpha) ? 2.4f : 4.2f;
	GTemporalLeechField.CurrentAlpha = FMath::FInterpTo(GTemporalLeechField.CurrentAlpha, BestAlpha, RealDt, InterpRate);
	GTemporalLeechField.CurrentTimeDilation = FMath::FInterpTo(GTemporalLeechField.CurrentTimeDilation, BestTargetDilation, RealDt, InterpRate);
	GTemporalLeechField.CurrentSaturation = FMath::FInterpTo(GTemporalLeechField.CurrentSaturation, BestTargetSat, RealDt, InterpRate);
	GTemporalLeechField.CurrentVignette = FMath::FInterpTo(GTemporalLeechField.CurrentVignette, BestTargetVignette, RealDt, InterpRate);
	GTemporalLeechField.CurrentFringe = FMath::FInterpTo(GTemporalLeechField.CurrentFringe, BestTargetFringe, RealDt, InterpRate);
	GTemporalLeechField.CurrentGainTint = FMath::VInterpTo(GTemporalLeechField.CurrentGainTint, BestTargetTint, RealDt, InterpRate);

	if (BestAlpha <= 0.0001f && GTemporalLeechField.CurrentAlpha < 0.002f)
	{
		if (GTemporalLeechField.bAppliedGlobalTimeDilation || GTemporalLeechField.CurrentAlpha > 0.0f)
		{
			ResetTemporalLeechEffects(GameWorld);
		}
		return;
	}

	// 1. Apply global time slowdown ONLY in single-player sessions (Standalone or 1-player ListenServer)
	const ENetMode NetMode = GameWorld->GetNetMode();
	const bool bSinglePlayerHost =
		(NetMode == NM_Standalone)
		|| (NetMode == NM_ListenServer && GameWorld->GetNumPlayerControllers() <= 1);

	if (bSinglePlayerHost && !GameWorld->IsPaused())
	{
		const float SafeDilation = FMath::Clamp(GTemporalLeechField.CurrentTimeDilation, 0.35f, 1.0f);
		UGameplayStatics::SetGlobalTimeDilation(GameWorld, SafeDilation);
		GTemporalLeechField.bAppliedGlobalTimeDilation = true;
	}
	else if (GTemporalLeechField.bAppliedGlobalTimeDilation)
	{
		UGameplayStatics::SetGlobalTimeDilation(GameWorld, 1.0f);
		GTemporalLeechField.bAppliedGlobalTimeDilation = false;
	}

	// 2. Apply zero-shader built-in UE5 post-process color drain, contrast, vignette & chromatic warp
	if (UPostProcessComponent* PP = EnsureTemporalPostProcessComp(GameWorld))
	{
		FPostProcessSettings& S = PP->Settings;
		S.bOverride_ColorSaturation = true;
		S.ColorSaturation = FVector4(
			GTemporalLeechField.CurrentSaturation,
			GTemporalLeechField.CurrentSaturation,
			GTemporalLeechField.CurrentSaturation,
			1.0f);
		S.bOverride_ColorContrast = true;
		const float Contrast = 1.0f + 0.14f * GTemporalLeechField.CurrentAlpha;
		S.ColorContrast = FVector4(Contrast, Contrast, Contrast, 1.0f);
		S.bOverride_ColorGain = true;
		S.ColorGain = FVector4(
			GTemporalLeechField.CurrentGainTint.X,
			GTemporalLeechField.CurrentGainTint.Y,
			GTemporalLeechField.CurrentGainTint.Z,
			1.0f);
		S.bOverride_VignetteIntensity = true;
		S.VignetteIntensity = GTemporalLeechField.CurrentVignette;
		S.bOverride_SceneFringeIntensity = true;
		S.SceneFringeIntensity = GTemporalLeechField.CurrentFringe;
		PP->BlendWeight = 1.0f;
		PP->bEnabled = true;
	}
}

struct FWindmillRangeOverlayState
{
	TWeakObjectPtr<UWorld> ActiveWorld;
	TWeakObjectPtr<UStaticMesh> SphereMesh;
	TWeakObjectPtr<UMaterialInstanceDynamic> SphereMID;
	TWeakObjectPtr<UMaterialInstanceDynamic> CrowdedSphereMID;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> SpherePool;
	float CachedSphereMeshRadiusCm = 50.0f;
	bool bAnyVisible = false;
	bool bWasBuildingWindmill = false;
	bool bToggleEnabled = true;
	bool bWasRDown = false;
	double LastToggleWallSec = -10.0;
};

FWindmillRangeOverlayState GWindmillRangeOverlay;

void HideAllWindmillRangeSpheres()
{
	if (!GWindmillRangeOverlay.bAnyVisible)
	{
		return;
	}
	for (const TWeakObjectPtr<UStaticMeshComponent>& CompPtr : GWindmillRangeOverlay.SpherePool)
	{
		if (UStaticMeshComponent* Comp = CompPtr.Get(); IsValid(Comp))
		{
			Comp->SetVisibility(false, false);
		}
	}
	GWindmillRangeOverlay.bAnyVisible = false;
}

void ClearWindmillRangeSpheres(UWorld* CleanupWorld)
{
	if (CleanupWorld != nullptr && GWindmillRangeOverlay.ActiveWorld.Get() != CleanupWorld)
	{
		return;
	}
	for (const TWeakObjectPtr<UStaticMeshComponent>& CompPtr : GWindmillRangeOverlay.SpherePool)
	{
		if (UStaticMeshComponent* Comp = CompPtr.Get(); IsValid(Comp))
		{
			Comp->DestroyComponent();
		}
	}
	GWindmillRangeOverlay.SpherePool.Reset();
	GWindmillRangeOverlay.SphereMID.Reset();
	GWindmillRangeOverlay.CrowdedSphereMID.Reset();
	GWindmillRangeOverlay.ActiveWorld.Reset();
	GWindmillRangeOverlay.bAnyVisible = false;
	GWindmillRangeOverlay.bWasBuildingWindmill = false;
	GWindmillRangeOverlay.bToggleEnabled = true;
	GWindmillRangeOverlay.bWasRDown = false;
	GWindmillRangeOverlay.LastToggleWallSec = -10.0;
}

bool EnsureWindmillRangeAssets(UWorld* World)
{
	if (!IsValid(World))
	{
		return false;
	}
	if (!GWindmillRangeOverlay.SphereMesh.IsValid())
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		if (!IsValid(Mesh))
		{
			return false;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		GWindmillRangeOverlay.SphereMesh = Mesh;
		const FVector Extent = Mesh->GetBoundingBox().GetExtent();
		GWindmillRangeOverlay.CachedSphereMeshRadiusCm = FMath::Max(1.0f, FMath::Max(Extent.X, Extent.Y));
	}
	if (!GWindmillRangeOverlay.SphereMID.IsValid() || !GWindmillRangeOverlay.CrowdedSphereMID.IsValid())
	{
		UMaterialInterface* BaseMat = GCachedCisternLiquidMat.Get();
		if (!IsValid(BaseMat))
		{
			BaseMat = LoadObject<UMaterialInterface>(
				nullptr,
				TEXT("/FantisFactory/Materials/M_FF_CisternLiquid.M_FF_CisternLiquid"));
			if (IsValid(BaseMat))
			{
				FFantisFactoryModule::KeepAssetAlive(BaseMat);
				GCachedCisternLiquidMat = BaseMat;
			}
		}
		if (!IsValid(BaseMat))
		{
			return false;
		}
		auto MakeSphereMid = [&](const FLinearColor& Color, const float Opacity, const float Emissive) -> UMaterialInstanceDynamic*
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BaseMat, World->GetWorldSettings());
			if (!IsValid(MID))
			{
				return nullptr;
			}
			MID->SetVectorParameterValue(FName(TEXT("FluidColor")), Color);
			MID->SetScalarParameterValue(FName(TEXT("FluidOpacity")), Opacity);
			MID->SetScalarParameterValue(FName(TEXT("EmissiveBoost")), Emissive);
			MID->SetScalarParameterValue(FName(TEXT("WaveSpeed")), 0.10f);
			MID->SetScalarParameterValue(FName(TEXT("RippleScale")), 0.0006f);
			MID->SetScalarParameterValue(FName(TEXT("NormalStrength")), 0.04f);
			MID->SetScalarParameterValue(FName(TEXT("WaveAmplitude")), 0.0f);
			MID->SetScalarParameterValue(FName(TEXT("Roughness")), 0.15f);
			MID->SetScalarParameterValue(FName(TEXT("Metallic")), 0.0f);
			return MID;
		};
		if (!GWindmillRangeOverlay.SphereMID.IsValid())
		{
			GWindmillRangeOverlay.SphereMID = MakeSphereMid(FLinearColor(0.06f, 0.52f, 1.0f, 1.0f), 0.11f, 0.85f);
		}
		if (!GWindmillRangeOverlay.CrowdedSphereMID.IsValid())
		{
			GWindmillRangeOverlay.CrowdedSphereMID = MakeSphereMid(FLinearColor(1.0f, 0.22f, 0.08f, 1.0f), 0.16f, 1.10f);
		}
	}
	return GWindmillRangeOverlay.SphereMesh.IsValid()
		&& GWindmillRangeOverlay.SphereMID.IsValid()
		&& GWindmillRangeOverlay.CrowdedSphereMID.IsValid();
}

void TickWindmillRangeSpheres()
{
	if (IsRunningDedicatedServer() || !IsInGameThread() || IsEngineExitRequested())
	{
		return;
	}

	UWorld* GameWorld = nullptr;
	APlayerController* LocalPC = nullptr;
	if (GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			UWorld* W = Ctx.World();
			if (IsValid(W) && W->IsGameWorld() && !W->bIsTearingDown)
			{
				if (APlayerController* PC = W->GetFirstPlayerController(); IsValid(PC) && PC->IsLocalController())
				{
					GameWorld = W;
					LocalPC = PC;
					break;
				}
			}
		}
	}

	if (!IsValid(GameWorld) || !IsValid(LocalPC))
	{
		HideAllWindmillRangeSpheres();
		return;
	}

	if (GWindmillRangeOverlay.ActiveWorld.Get() != GameWorld)
	{
		ClearWindmillRangeSpheres(GWindmillRangeOverlay.ActiveWorld.Get());
		GWindmillRangeOverlay.ActiveWorld = GameWorld;
	}

	// Only show Windmill crowding orbs while the local player is actively placing a Windmill.
	const AFGHologram* ActiveWindmillHolo = nullptr;
	float ActiveHoloRadiusCm = 2800.0f;
	for (TActorIterator<AFGHologram> It(GameWorld); It; ++It)
	{
		const AFGHologram* Holo = *It;
		if (!IsValid(Holo) || Holo->IsActorBeingDestroyed() || Holo->IsHidden())
		{
			continue;
		}
		const UClass* BuildCls = Holo->GetBuildClass();
		if (BuildCls && BuildCls->IsChildOf(AFFBuildableWindmill::StaticClass()))
		{
			ActiveWindmillHolo = Holo;
			const AFFBuildableWindmill* MillCDO = Cast<AFFBuildableWindmill>(BuildCls->GetDefaultObject());
			ActiveHoloRadiusCm = MillCDO ? MillCDO->GetWindmillSpacingRadiusCm() : 2800.0f;
			break;
		}
	}

	if (!IsValid(ActiveWindmillHolo))
	{
		GWindmillRangeOverlay.bWasBuildingWindmill = false;
		GWindmillRangeOverlay.bWasRDown = false;
		HideAllWindmillRangeSpheres();
		return;
	}

	// Automatically enable the crowding preview whenever entering Windmill build mode;
	// pressing R while placing toggles the spheres off/on at will.
	if (!GWindmillRangeOverlay.bWasBuildingWindmill)
	{
		GWindmillRangeOverlay.bWasBuildingWindmill = true;
		GWindmillRangeOverlay.bToggleEnabled = true;
	}

	const bool bCanReadKey = !LocalPC->bShowMouseCursor && !LocalPC->IsPaused();
	const bool bIsRDown = bCanReadKey && LocalPC->IsInputKeyDown(EKeys::R);
	const bool bRisingEdge = bIsRDown && !GWindmillRangeOverlay.bWasRDown;
	const bool bJustPressed = bCanReadKey && LocalPC->WasInputKeyJustPressed(EKeys::R);
	GWindmillRangeOverlay.bWasRDown = bIsRDown;

	if (bRisingEdge || bJustPressed)
	{
		const double NowSec = FPlatformTime::Seconds();
		if ((NowSec - GWindmillRangeOverlay.LastToggleWallSec) >= 0.15)
		{
			GWindmillRangeOverlay.LastToggleWallSec = NowSec;
			GWindmillRangeOverlay.bToggleEnabled = !GWindmillRangeOverlay.bToggleEnabled;
		}
	}

	if (!GWindmillRangeOverlay.bToggleEnabled)
	{
		HideAllWindmillRangeSpheres();
		return;
	}

	if (!EnsureWindmillRangeAssets(GameWorld))
	{
		return;
	}

	const FVector HoloLoc = ActiveWindmillHolo->GetActorLocation();
	FVector PlayerLoc = HoloLoc;
	if (const APawn* Pawn = LocalPC->GetPawn(); IsValid(Pawn))
	{
		PlayerLoc = Pawn->GetActorLocation();
	}
	else
	{
		FRotator UnusedRot;
		LocalPC->GetPlayerViewPoint(PlayerLoc, UnusedRot);
	}

	struct FWindmillOrbTarget
	{
		FVector Location = FVector::ZeroVector;
		float RadiusCm = 2800.0f;
		bool bCrowded = false;
	};

	constexpr float kMaxShowDistSq = 26000.0f * 26000.0f; // 260 m around local player / hologram
	TArray<FWindmillOrbTarget> Targets;
	Targets.Reserve(16);

	// Each nearby built Windmill renders an orb of radius Max(BuiltRadius, ActiveHoloRadius)
	// centered at the hologram's Z plane so the ground circle matches Dist2D < Max(R1, R2) exactly:
	// placing inside any orb = crowded (orb turns amber-red); outside all orbs = Clear Airspace (blue).
	for (TActorIterator<AFFBuildableWindmill> It(GameWorld); It; ++It)
	{
		const AFFBuildableWindmill* Mill = *It;
		if (!IsValid(Mill) || Mill->IsActorBeingDestroyed() || Mill->IsHidden())
		{
			continue;
		}
		const FVector MillLoc = Mill->GetActorLocation();
		if (FVector::DistSquared(PlayerLoc, MillLoc) <= kMaxShowDistSq
			|| FVector::DistSquared(HoloLoc, MillLoc) <= kMaxShowDistSq)
		{
			const float EffectiveRadiusCm = FMath::Max(Mill->GetWindmillSpacingRadiusCm(), ActiveHoloRadiusCm);
			const bool bCrowded = FVector::Dist2D(HoloLoc, MillLoc) < EffectiveRadiusCm;
			FWindmillOrbTarget Target;
			Target.Location = FVector(MillLoc.X, MillLoc.Y, HoloLoc.Z);
			Target.RadiusCm = EffectiveRadiusCm;
			Target.bCrowded = bCrowded;
			Targets.Add(Target);
		}
	}

	// If placing the first Windmill in an open area (no built Windmills nearby),
	// preview the hologram's own crowding footprint so the player can plan spacing.
	if (Targets.Num() == 0)
	{
		FWindmillOrbTarget HoloTarget;
		HoloTarget.Location = HoloLoc;
		HoloTarget.RadiusCm = ActiveHoloRadiusCm;
		HoloTarget.bCrowded = false;
		Targets.Add(HoloTarget);
	}

	AActor* Host = GameWorld->GetWorldSettings();
	UStaticMesh* SphereMesh = GWindmillRangeOverlay.SphereMesh.Get();
	UMaterialInstanceDynamic* ClearMID = GWindmillRangeOverlay.SphereMID.Get();
	UMaterialInstanceDynamic* CrowdedMID = GWindmillRangeOverlay.CrowdedSphereMID.Get();
	if (!IsValid(Host) || !IsValid(SphereMesh) || !IsValid(ClearMID) || !IsValid(CrowdedMID))
	{
		return;
	}

	// Prune any invalid pool entries first
	for (int32 i = GWindmillRangeOverlay.SpherePool.Num() - 1; i >= 0; --i)
	{
		UStaticMeshComponent* Comp = GWindmillRangeOverlay.SpherePool[i].Get();
		if (!IsValid(Comp) || Comp->GetWorld() != GameWorld)
		{
			GWindmillRangeOverlay.SpherePool.RemoveAtSwap(i);
		}
	}

	while (GWindmillRangeOverlay.SpherePool.Num() < Targets.Num())
	{
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Host, NAME_None, RF_Transient);
		if (!IsValid(Comp))
		{
			break;
		}
		Comp->SetStaticMesh(SphereMesh);
		Comp->SetMaterial(0, ClearMID);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCastShadow(false);
		Comp->bCastStaticShadow = false;
		Comp->bAffectDistanceFieldLighting = false;
		Comp->bAffectDynamicIndirectLighting = false;
		Comp->SetTranslucentSortPriority(5);
		Comp->SetVisibility(false, false);
		Comp->RegisterComponent();
		GWindmillRangeOverlay.SpherePool.Add(Comp);
	}

	const float MeshRadiusCm = FMath::Max(1.0f, GWindmillRangeOverlay.CachedSphereMeshRadiusCm);
	const int32 ActiveCount = FMath::Min(Targets.Num(), GWindmillRangeOverlay.SpherePool.Num());
	for (int32 i = 0; i < ActiveCount; ++i)
	{
		if (UStaticMeshComponent* Comp = GWindmillRangeOverlay.SpherePool[i].Get(); IsValid(Comp))
		{
			const float RadiusCm = FMath::Max(100.0f, Targets[i].RadiusCm);
			const float UniformScale = RadiusCm / MeshRadiusCm;
			UMaterialInstanceDynamic* TargetMID = Targets[i].bCrowded ? CrowdedMID : ClearMID;
			if (Comp->GetMaterial(0) != TargetMID)
			{
				Comp->SetMaterial(0, TargetMID);
			}
			Comp->SetWorldLocationAndRotation(Targets[i].Location, FRotator::ZeroRotator);
			Comp->SetWorldScale3D(FVector(UniformScale));
			Comp->SetVisibility(true, false);
		}
	}
	for (int32 i = ActiveCount; i < GWindmillRangeOverlay.SpherePool.Num(); ++i)
	{
		if (UStaticMeshComponent* Comp = GWindmillRangeOverlay.SpherePool[i].Get(); IsValid(Comp))
		{
			Comp->SetVisibility(false, false);
		}
	}
	GWindmillRangeOverlay.bAnyVisible = (ActiveCount > 0);
}

void HandleDragonFireBreathCommand(const TArray<FString>& Args, UWorld* World)
{
	bool bForceAldric = false;
	for (const FString& Arg : Args)
	{
		if (Arg.Contains(TEXT("aldric"), ESearchCase::IgnoreCase))
		{
			bForceAldric = true;
		}
	}
	FFantisVisualPatcher::TriggerNearestSkyDragonFireBreath(World, bForceAldric);
}
} // namespace

void FFantisVisualPatcher::SetTemporalLeechFieldEnabled(const bool bEnable)
{
	GTemporalLeechField.bEnabled = bEnable;
	if (!bEnable)
	{
		ResetTemporalLeechEffects(nullptr);
	}
}

bool FFantisVisualPatcher::IsTemporalLeechFieldEnabled()
{
	return GTemporalLeechField.bEnabled;
}

bool FFantisVisualPatcher::TriggerNearestSkyDragonFireBreath(UWorld* World, const bool bForceAldricQuip)
{
	if (!IsValid(World) || IsRunningDedicatedServer())
	{
		return false;
	}
	// Ensure all live AFGMantas in this world are registered even if hooked late
	for (TActorIterator<AFGManta> It(World); It; ++It)
	{
		AFGManta* Manta = *It;
		if (!IsValid(Manta))
		{
			continue;
		}
		bool bFound = false;
		for (const FTrackedSkyDragonFireState& S : GTrackedSkyDragonFireShows)
		{
			if (S.Manta.Get() == Manta)
			{
				bFound = true;
				break;
			}
		}
		if (!bFound)
		{
			TArray<USkeletalMeshComponent*> Skels;
			Manta->GetComponents<USkeletalMeshComponent>(Skels);
			const FName HatchTag(TEXT("FF_DragonHatchlingSkel"));
			for (USkeletalMeshComponent* Skel : Skels)
			{
				if (IsValid(Skel) && !Skel->ComponentTags.Contains(HatchTag))
				{
					RegisterSkyDragonFireShowInternalImpl(Manta, Skel);
					break;
				}
			}
		}
	}

	FVector PlayerLoc = FVector::ZeroVector;
	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		if (APawn* Pawn = PC->GetPawn())
		{
			PlayerLoc = Pawn->GetActorLocation();
		}
	}

	int32 BestIdx = INDEX_NONE;
	float BestDistSq = FLT_MAX;
	for (int32 i = 0; i < GTrackedSkyDragonFireShows.Num(); ++i)
	{
		AFGManta* Manta = GTrackedSkyDragonFireShows[i].Manta.Get();
		if (IsValid(Manta) && Manta->GetWorld() == World)
		{
			const float D2 = FVector::DistSquared(Manta->GetActorLocation(), PlayerLoc);
			if (D2 < BestDistSq)
			{
				BestDistSq = D2;
				BestIdx = i;
			}
		}
	}
	if (BestIdx == INDEX_NONE)
	{
		return false;
	}
	StartSkyDragonFireBreath(GTrackedSkyDragonFireShows[BestIdx], FMath::Sqrt(BestDistSq), bForceAldricQuip);
	return true;
}

namespace
{
// ---- AWESOME Shop tier skins (Lane A: material-only re-skin) -------------------------------------------------
// Rule table is generated by tools/generate_shop_skin_rules.py from docs/tier_buildables_registry.json.
// Unlike ApplyMaterialSetOverride (which edits shared mesh slot 0), these rules are *per buildable class*, so a mesh shared with a
// differently-tiered item is not affected. Applied after the Timber / Dressed Stone sets so they win for the listed classes.
struct FShopSkinRule
{
	const TCHAR* ClassPath;
	const TCHAR* MaterialPath;
	const TCHAR* Label;
};

const FShopSkinRule GShopSkinRules[] = {
#include "FantisShopSkinRulesGenerated.inl"
};

// Slots whose current material looks like glass/light/screen/decal keep their look (windows, lamps).
bool ShouldKeepShopSlotMaterial(const UMaterialInterface* Existing)
{
	if (!Existing)
	{
		return false;
	}
	const FString Name = Existing->GetName();
	for (const TCHAR* Needle : { TEXT("glass"), TEXT("emissive"), TEXT("lamp"), TEXT("light"), TEXT("screen"), TEXT("hologram"), TEXT("transparent"), TEXT("decal") })
	{
		if (Name.Contains(Needle, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool ApplyShopTierSkins()
{
	const double StartTime = FPlatformTime::Seconds();
	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	TMap<FString, UMaterialInterface*> MaterialCache;

	int32 ClassesTouched = 0;
	int32 ClassesMissing = 0;
	int32 LightweightEntries = 0;
	int32 TemplateComponents = 0;

	for (const FShopSkinRule& Rule : GShopSkinRules)
	{
		UMaterialInterface*& Mat = MaterialCache.FindOrAdd(Rule.MaterialPath);
		if (!Mat)
		{
			Mat = LoadObject<UMaterialInterface>(nullptr, Rule.MaterialPath);
			if (!IsValid(Mat))
			{
				UE_LOG(LogFantisFactory, Warning, TEXT("ShopTierSkins: failed to load material '%s'."), Rule.MaterialPath);
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(Mat);
		}

		UClass* BuildClass = LoadClass<UObject>(nullptr, Rule.ClassPath);
		AFGBuildable* CDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(CDO))
		{
			++ClassesMissing;
			UE_LOG(LogFantisFactory, Verbose, TEXT("ShopTierSkins: class not found for '%s' (%s)."), Rule.Label, Rule.ClassPath);
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(CDO);
		bool bTouched = false;

		// 1. Lightweight (instanced) buildables: per-entry material overrides on this class's data object only.
		UAbstractInstanceDataObject* DataObj = CDO->GetLightweightInstanceData();
		if (IsValid(DataObj) && InstancesProp)
		{
			if (TArray<FInstanceData>* Instances = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
			{
				for (FInstanceData& Entry : *Instances)
				{
					if (!Entry.StaticMesh)
					{
						continue;
					}
					FFantisFactoryModule::KeepAssetAlive(Entry.StaticMesh);
					TArray<FStaticMaterial>& MeshMats = Entry.StaticMesh->GetStaticMaterials();
					TArray<TObjectPtr<UMaterialInterface>> NewMats;
					for (int32 SlotIdx = 0; SlotIdx < MeshMats.Num(); ++SlotIdx)
					{
						UMaterialInterface* Base = (Entry.OverridenMaterials.IsValidIndex(SlotIdx) && Entry.OverridenMaterials[SlotIdx])
							? Entry.OverridenMaterials[SlotIdx].Get()
							: MeshMats[SlotIdx].MaterialInterface.Get();
						UMaterialInterface* Chosen = ShouldKeepShopSlotMaterial(Base) ? Base : Mat;
						NewMats.Add(Chosen);
						if (!ShouldKeepShopSlotMaterial(MeshMats[SlotIdx].MaterialInterface))
						{
							MeshMats[SlotIdx].MaterialInterface = Chosen;
						}
					}
					Entry.OverridenMaterials = MoveTemp(NewMats);
					Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
					++LightweightEntries;
					bTouched = true;
				}
			}
		}

		// 2. Static mesh component templates owned by this class (CDO subobjects, own SCS nodes, ICH overrides).
		auto PatchTemplate = [&](UObject* CompObj) -> bool
		{
			UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj);
			if (!SMC || !SMC->GetStaticMesh())
			{
				return false;
			}
			bool bChanged = false;
			const int32 NumSlots = SMC->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
			{
				if (!ShouldKeepShopSlotMaterial(SMC->GetMaterial(SlotIdx)))
				{
					SMC->SetMaterial(SlotIdx, Mat);
					bChanged = true;
				}
			}
			return bChanged;
		};
		TArray<UObject*> Subobjects;
		GetObjectsWithOuter(CDO, Subobjects, true);
		for (UObject* Sub : Subobjects)
		{
			if (PatchTemplate(Sub))
			{
				++TemplateComponents;
				bTouched = true;
			}
		}
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (IsValid(Node) && PatchTemplate(Node->ComponentTemplate))
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++TemplateComponents;
						bTouched = true;
					}
				}
			}
			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (PatchTemplate(It->ComponentTemplate))
					{
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						++TemplateComponents;
						bTouched = true;
					}
				}
			}
			if (bTouched)
			{
				for (auto& Pair : BPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}
		if (bTouched)
		{
			++ClassesTouched;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("ShopTierSkins: rules=%d, classes patched=%d, class not found=%d, lightweight entries=%d, template components=%d (%.2fs)."),
		UE_ARRAY_COUNT(GShopSkinRules), ClassesTouched, ClassesMissing, LightweightEntries, TemplateComponents,
		FPlatformTime::Seconds() - StartTime);
	return ClassesTouched > 0;
}
} // namespace
#endif // !UE_SERVER

void FFantisVisualPatcher::ApplyAllVisualOverrides()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || !IsInGameThread())
	{
		return;
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GbAppliedIndicatorLanternOverride && ApplyProductionIndicatorGlobalOverride())
		{
			GbAppliedIndicatorLanternOverride = true;
		}
	}
#endif
	if (!GbAppliedFactoryLegsSettings && ApplyFactoryLegsSettingsOverride())
	{
		GbAppliedFactoryLegsSettings = true;
	}
	if (!GbAppliedSeamlessStoneFoundations && ApplySeamlessStoneFoundationMeshes())
	{
		GbAppliedSeamlessStoneFoundations = true;
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GbAppliedCustomizerArchMaterials && ApplyCustomizerArchitecturalMaterialOverrides())
		{
			GbAppliedCustomizerArchMaterials = true;
		}
		if (!GbAppliedShopTierSkins && ApplyShopTierSkins())
		{
			GbAppliedShopTierSkins = true;
		}
		if (!GbAppliedThatchRoofMatIcon && ApplyDescriptorIconsByPath(
			TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Tar.MaterialDesc_Roof_Tar_C"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_256.T_Icon_ThatchRoof_2m_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_512.T_Icon_ThatchRoof_2m_512"),
			TEXT("ThatchRoofMaterial")))
		{
			GbAppliedThatchRoofMatIcon = true;
		}
		if (!GbAppliedSlateRoofMatIcon && ApplyDescriptorIconsByPath(
			TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Ficsit.MaterialDesc_Roof_Ficsit_C"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_256.T_Icon_TimberRoof_2m_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_512.T_Icon_TimberRoof_2m_512"),
			TEXT("SlateRoofMaterial")))
		{
			GbAppliedSlateRoofMatIcon = true;
		}
		if (!GbAppliedRoofFallbackMaterials && ApplyRoofVanillaMeshFallbackMaterials())
		{
			GbAppliedRoofFallbackMaterials = true;
		}
		if (!GbAppliedEquipmentCaches && ApplyEquipmentVisualCaches())
		{
			GbAppliedEquipmentCaches = true;
		}
	}
#endif
	if (!GbAppliedSpirePhaseCaches && ApplySpirePhaseVisualCaches())
	{
		GbAppliedSpirePhaseCaches = true;
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GbAppliedVehicleCaches && ApplyVehicleVisualCaches())
		{
			GbAppliedVehicleCaches = true;
		}
	}
#endif
	if (!GbAppliedDropPodCaches && ApplyDropPodVisualCaches())
	{
		GbAppliedDropPodCaches = true;
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GbAppliedMantaDragon && ApplyMantaDragonOverride())
		{
			GbAppliedMantaDragon = true;
		}
	}
#endif
	if (!GbAppliedElevatorVisuals && ApplyElevatorVisualOverrides())
	{
		GbAppliedElevatorVisuals = true;
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!GbAppliedFluidVisualCaches && ApplyFluidVisualCaches())
		{
			GbAppliedFluidVisualCaches = true;
		}
	}
#endif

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

	RefreshAllPoleVariationOverrides();
	FantisWalkwaySnap::InitRegistry();
}

int32 SuppressTradingPostSciFiProps(UObject* TargetObj);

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
	if (!IsRunningDedicatedServer())
	{
		for (const FStaticMaterial& MatSlot : NewMesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	}

	FFantisResolvedOverride Resolved;
	Resolved.Id = Override.Id;
	Resolved.PrimaryVanillaMeshName = Override.PrimaryVanillaMeshName;
	Resolved.HideVanillaMeshNames = Override.HideVanillaMeshNames;
	Resolved.ReplacementMesh = NewMesh;
	Resolved.bBlockVanillaColoring = Override.bBlockVanillaColoring;
	Resolved.bPatchConveyorBeltSplineMesh = Override.bPatchConveyorBeltSplineMesh;
	Resolved.bPatchPipelineSplineMesh = Override.bPatchPipelineSplineMesh;
	Resolved.bPatchRailroadTrackSplineMesh = Override.bPatchRailroadTrackSplineMesh;
	Resolved.bSuppressDecoratorFogPlanes = Override.bSuppressDecoratorFogPlanes;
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
	Resolved.bOverrideLadderTransform = Override.bOverrideLadderTransform;
	Resolved.bSpawnLadderIfMissing = Override.bSpawnLadderIfMissing;
	Resolved.LadderRelativeLocation = Override.LadderRelativeLocation;
	Resolved.LadderRelativeRotation = Override.LadderRelativeRotation;
	Resolved.LadderBoxExtent = Override.LadderBoxExtent;
	Resolved.bOwnClassBlueprintOnly = Override.bOwnClassBlueprintOnly;
	Resolved.bDisableVatSfx = Override.bDisableVatSfx;
	Resolved.SuppressVfxPropertyNames = Override.SuppressVfxPropertyNames;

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
		if (!IsRunningDedicatedServer())
		{
			for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
			}
		}
		return Mesh;
	};

	if (!Override.PassthroughMidMeshPath.IsEmpty())
	{
		Resolved.PassthroughMidMesh = LoadAndKeepStaticMesh(Override.PassthroughMidMeshPath, TEXT("PassthroughMidMesh"));
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !Override.HiddenVfxProxyMeshPath.IsEmpty())
	{
		Resolved.HiddenVfxProxyMesh = LoadAndKeepStaticMesh(Override.HiddenVfxProxyMeshPath, TEXT("HiddenVfxProxyMesh"));
	}
#endif

	if (!Override.ReplacementLegMeshPath.IsEmpty())
	{
		Resolved.ReplacementLegMesh = LoadAndKeepStaticMesh(Override.ReplacementLegMeshPath, TEXT("ReplacementLegMesh"));
	}

	if (!Override.ReplacementFootMeshPath.IsEmpty())
	{
		Resolved.ReplacementFootMesh = LoadAndKeepStaticMesh(Override.ReplacementFootMeshPath, TEXT("ReplacementFootMesh"));
	}

	if (!Override.ReplacementPipeSupportHeadMeshPath.IsEmpty())
	{
		Resolved.ReplacementPipeSupportHeadMesh = LoadAndKeepStaticMesh(
			Override.ReplacementPipeSupportHeadMeshPath,
			TEXT("ReplacementPipeSupportHeadMesh"));
	}

	if (!Override.LeftHandedSignalMeshPath.IsEmpty())
	{
		Resolved.LeftHandedSignalMesh = LoadAndKeepStaticMesh(
			Override.LeftHandedSignalMeshPath,
			TEXT("LeftHandedSignalMesh"));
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
		if (IsValid(BuildableCDO))
		{
			if (TSubclassOf<AFGDecorationTemplate> DecoClass = BuildableCDO->GetDecorationTemplate(); IsValid(DecoClass))
			{
				FFantisFactoryModule::KeepAssetAlive(DecoClass.Get());
				PatchedComponents += PatchBlueprintHierarchy(DecoClass.Get(), Resolved);
			}
		}
		PatchedComponents += PatchBlueprintDesignerMeshes(BuildableCDO, Resolved);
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

		if (Override.bPatchPipelineSplineMesh)
		{
			if (AFGBuildablePipeBase* PipeCDO = Cast<AFGBuildablePipeBase>(BuildableCDO))
			{
				PipeCDO->mMesh = NewMesh;
#if !UE_SERVER
				if (!IsRunningDedicatedServer())
				{
					if (UMaterialInterface* SplineMat = NewMesh->GetMaterial(0))
					{
						FFantisFactoryModule::KeepAssetAlive(SplineMat);
						PipeCDO->mSplineMeshMaterial = SplineMat;
					}
				}
#endif
				++PatchedComponents;
			}
		}

		if (Override.bPatchRailroadTrackSplineMesh)
		{
			if (AFGBuildableRailroadTrack* TrackCDO = Cast<AFGBuildableRailroadTrack>(BuildableCDO))
			{
				TrackCDO->mMesh = NewMesh;
				TrackCDO->mMeshLength = 1200.0f;
				++PatchedComponents;
			}
		}

		if (AFGBuildableRailroadSignal* SignalCDO = Cast<AFGBuildableRailroadSignal>(BuildableCDO))
		{
			if (UFGBuildableRailroadSignalSparseData* Sparse = SignalCDO->mRailroadSignalSparesDataCDO)
			{
				FFantisFactoryModule::KeepAssetAlive(Sparse);
				Sparse->mRightHandedMesh = NewMesh;
				if (Resolved.LeftHandedSignalMesh.IsValid())
				{
					Sparse->mLeftHandedMesh = Resolved.LeftHandedSignalMesh.Get();
				}
				++PatchedComponents;
			}
		}

		if (Override.ReplacementPoleVariationMeshPaths.Num() > 0)
		{
			for (const FString& PolePath : Override.ReplacementPoleVariationMeshPaths)
			{
				if (UStaticMesh* PoleMesh = LoadAndKeepStaticMesh(PolePath, TEXT("PoleVariation")))
				{
					Resolved.PoleVariationMeshes.Add(PoleMesh);
				}
			}
			if (AFGBuildablePole* PoleCDO = Cast<AFGBuildablePole>(BuildableCDO))
			{
				PatchedComponents += PatchPoleVariationsOnObject(PoleCDO, Resolved);
			}
		}
		else if (Resolved.ReplacementPipeSupportHeadMesh.IsValid())
		{
			if (AFGBuildablePolePipe* PipePoleCDO = Cast<AFGBuildablePolePipe>(BuildableCDO))
			{
				PipePoleCDO->mSupportMeshInstanceData.StaticMesh = Resolved.ReplacementPipeSupportHeadMesh.Get();
				++PatchedComponents;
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
			PatchedComponents += SuppressTradingPostSciFiProps(BuildableClass);
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				PatchedComponents += PatchTradingPostHologramClass(NewMesh);
			}
#endif
		}
		if (Override.Id == FName(TEXT("Stage2_Ladder")))
		{
			if (FObjectProperty* SegProp = FindFProperty<FObjectProperty>(BuildableCDO->GetClass(), TEXT("mLadderSegmentMesh")))
			{
				SegProp->SetObjectPropertyValue_InContainer(BuildableCDO, NewMesh);
				++PatchedComponents;
			}
		}

		if (AFGBuildablePassthroughBase* PassthroughCDO = Cast<AFGBuildablePassthroughBase>(BuildableCDO))
		{
			PassthroughCDO->mCapMesh = NewMesh;
			if (Resolved.PassthroughMidMesh.IsValid())
			{
				PassthroughCDO->mMidMesh = Resolved.PassthroughMidMesh.Get();
			}
			++PatchedComponents;
		}

		if (AFGBuildableWallPassthrough* WallPassthroughCDO = Cast<AFGBuildableWallPassthrough>(BuildableCDO))
		{
			if (IsValid(WallPassthroughCDO->mPassthroughConnectionMesh))
			{
				WallPassthroughCDO->mPassthroughConnectionMesh = NewMesh;
				++PatchedComponents;
			}
		}

		if (AFGBuildableElevatorFloorStop* FloorStopCDO = Cast<AFGBuildableElevatorFloorStop>(BuildableCDO))
		{
			if (IsValid(FloorStopCDO->mMesh) && PatchStaticMeshComponent(FloorStopCDO->mMesh, Resolved))
			{
				++PatchedComponents;
			}
			if (IsValid(FloorStopCDO->mButtonMesh) && PatchStaticMeshComponent(FloorStopCDO->mButtonMesh, Resolved))
			{
				++PatchedComponents;
			}
		}

		if (AFGBuildablePipelineFlowIndicator* FlowIndCDO = Cast<AFGBuildablePipelineFlowIndicator>(BuildableCDO))
		{
			if (IsValid(FlowIndCDO->mIndicatorComponent))
			{
				if (PatchStaticMeshComponent(FlowIndCDO->mIndicatorComponent, Resolved))
				{
					++PatchedComponents;
				}
				FlowIndCDO->mIndicatorComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				FlowIndCDO->mIndicatorComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
				FlowIndCDO->mIndicatorComponent->SetGenerateOverlapEvents(false);
			}
		}

		GRuntimeOverridesByClass.Add(BuildableClass, Resolved);
	}

	bool bPatchedIcons = false;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		bPatchedIcons = PatchDescriptorIcons(Override);
	}
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[%s]: Applied visual override (Components=%d, AbstractInstances=%d, FogPlanesRemoved=%d, Icons=%s)."),
		*Override.Id.ToString(), PatchedComponents, PatchedInstances, PatchedFogPlanes, bPatchedIcons ? TEXT("OK") : TEXT("Skipped"));

	return PatchedComponents > 0 || PatchedInstances > 0 || PatchedFogPlanes > 0 || bPatchedIcons;
}

#if !UE_SERVER
static bool PatchIndicatorMeshComponent(UStaticMeshComponent* SMC, UStaticMesh* LanternMesh, bool bAllowReinstance)
{
	if (!IsValid(SMC) || !IsValid(LanternMesh))
	{
		return false;
	}

	bool bChanged = false;
	if (SMC->GetStaticMesh() != LanternMesh)
	{
		SMC->SetStaticMesh(LanternMesh);
		SMC->EmptyOverrideMaterials();
		bChanged = true;
	}
	else if (SMC->GetNumOverrideMaterials() > 0)
	{
		SMC->EmptyOverrideMaterials();
		bChanged = true;
	}

	if (bChanged && bAllowReinstance)
	{
		if (UFGProductionIndicatorInstanceComponent* IndComp = Cast<UFGProductionIndicatorInstanceComponent>(SMC))
		{
			if (IndComp->IsRegistered() && IndComp->GetWorld() && IndComp->mInstanceHandle.IsInstanced())
			{
				IndComp->SetInstanced(false);
				IndComp->SetInstanced(true);
				IndComp->ForceUpdateVisuals();
			}
		}
	}
	return bChanged;
}
#endif

bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	UStaticMesh* NewMesh = Resolved.ReplacementMesh.Get();
	if (!IsValid(SMC) || !IsValid(NewMesh))
	{
		return false;
	}

	const UStaticMesh* CurrentMesh = SMC->GetStaticMesh();
	const bool bIsReplacementStageMesh = Resolved.bPatchTradingPostStages
		&& CurrentMesh
		&& CurrentMesh->GetName().StartsWith(TEXT("SM_FF_TheKeep_HUB"), ESearchCase::IgnoreCase);
	if (CurrentMesh == NewMesh || bIsReplacementStageMesh)
	{
		if (!IsRunningDedicatedServer())
		{
			SMC->EmptyOverrideMaterials();
		}
		ConfigureColorProxy(SMC, Resolved.bBlockVanillaColoring);
		return false;
	}

	auto DisableMeshRenderingAndCollision = [](UStaticMeshComponent* TargetSMC, bool bPropagateToChildren = true)
	{
		TargetSMC->SetVisibility(false, bPropagateToChildren);
		TargetSMC->SetHiddenInGame(true, bPropagateToChildren);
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
	const bool bIsIndicator = SMC->IsA<UFGProductionIndicatorInstanceComponent>()
		|| MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase)
		|| MeshName.Equals(TEXT("SM_FF_IndicatorLantern"), ESearchCase::IgnoreCase);
	if (bIsIndicator)
	{
		bool bChanged = false;
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			if (UStaticMesh* LanternMesh = GCachedIndicatorLanternMesh.Get())
			{
				bChanged |= PatchIndicatorMeshComponent(SMC, LanternMesh, false);
			}
			if (Resolved.bOverrideProductionIndicatorTransform)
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
					bChanged = true;
				}
			}
			if (bChanged)
			{
				if (UFGProductionIndicatorInstanceComponent* IndComp = Cast<UFGProductionIndicatorInstanceComponent>(SMC))
				{
					if (IndComp->IsRegistered() && IndComp->GetWorld() && IndComp->mInstanceHandle.IsInstanced())
					{
						IndComp->SetInstanced(false);
						IndComp->SetInstanced(true);
						IndComp->ForceUpdateVisuals();
					}
				}
			}
		}
#endif
		return bChanged;
	}

	if (Resolved.bSuppressDecoratorFogPlanes)
	{
		const FString CompName = SMC->GetName();
		const FString CompClassName = SMC->GetClass() ? SMC->GetClass()->GetName() : FString();
		const bool bIsFogPlane = SMC->IsA<UFGPoolableProxyComponentBase>()
			|| CompName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase)
			|| CompClassName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase)
			|| MeshName.Contains(TEXT("InputFog"), ESearchCase::IgnoreCase);
		if (bIsFogPlane)
		{
			const bool bNeedsSuppress = (CurrentMesh != nullptr)
				|| SMC->IsVisible()
				|| !SMC->bHiddenInGame
				|| !SMC->GetRelativeScale3D().IsNearlyZero(0.001f);
			SMC->SetStaticMesh(nullptr);
			SMC->EmptyOverrideMaterials();
			DisableMeshRenderingAndCollision(SMC);
			HideMeshRenderPassOnly(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
			return bNeedsSuppress;
		}
	}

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
				if (!IsRunningDedicatedServer())
				{
					SMC->EmptyOverrideMaterials();
				}
				ConfigureColorProxy(SMC, Resolved.bBlockVanillaColoring);
				return false;
			}
			if (!MeshName.IsEmpty() && MeshName.Equals(SecPair.Key, ESearchCase::IgnoreCase))
			{
				SMC->SetStaticMesh(SecMesh);
				if (!IsRunningDedicatedServer())
				{
					SMC->EmptyOverrideMaterials();
				}
				ConfigureColorProxy(SMC, Resolved.bBlockVanillaColoring);
				return true;
			}
		}
	}

	const bool bIsPrimaryVanilla = !MeshName.IsEmpty()
		&& (MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase)
			|| (Resolved.bPatchTradingPostStages && MeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase)));
	if (bIsPrimaryVanilla)
	{
		UStaticMesh* TargetMesh = Resolved.bPatchTradingPostStages
			? ResolveTradingPostStageMeshFromVanillaName(MeshName, NewMesh)
			: NewMesh;
		SMC->SetStaticMesh(TargetMesh);
		if (!IsRunningDedicatedServer())
		{
			SMC->EmptyOverrideMaterials();
		}
		ConfigureColorProxy(SMC, Resolved.bBlockVanillaColoring);
		return true;
	}

	const bool bIsHiddenProxyMesh = Resolved.HiddenVfxProxyMesh.IsValid() && CurrentMesh == Resolved.HiddenVfxProxyMesh.Get();
	if ((!MeshName.IsEmpty() && ShouldHideMeshName(MeshName, Resolved)) || bIsHiddenProxyMesh)
	{
		UStaticMesh* TargetProxyMesh = Resolved.HiddenVfxProxyMesh.Get();
		bool bChanged = (CurrentMesh != TargetProxyMesh);
		SMC->SetStaticMesh(TargetProxyMesh);
		SMC->EmptyOverrideMaterials();
		DisableMeshRenderingAndCollision(SMC, /*bPropagateToChildren=*/ TargetProxyMesh == nullptr);
		HideMeshRenderPassOnly(SMC);
		if (TargetProxyMesh == nullptr)
		{
			SMC->SetRelativeScale3D(FVector::ZeroVector);
		}
		if (!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx)
		{
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
		}
		if (SuppressVatWireMesh(SMC))
		{
			bChanged = true;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			RelocateVatVfxNotifies(SMC, Resolved);
		}
#endif
		return bChanged;
	}

	if (Resolved.bHideOtherVanillaStaticMeshes && CurrentMesh != nullptr)
	{
		if (!bIsIndicator)
		{
			const bool bNeedsHide = SMC->IsVisible()
				|| !SMC->bHiddenInGame
				|| SMC->CastShadow
				|| SMC->GetCollisionEnabled() != ECollisionEnabled::NoCollision
				|| SMC->GetGenerateOverlapEvents()
				|| !SMC->GetRelativeScale3D().IsNearlyZero(0.001f);
			SMC->SetStaticMesh(nullptr);
			SMC->EmptyOverrideMaterials();
			DisableMeshRenderingAndCollision(SMC);
			SMC->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
			SMC->SetGenerateOverlapEvents(false);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
			return bNeedsHide;
		}
	}

	return false;
}

bool PatchHubCollisionBoxComponent(UBoxComponent* BoxComp, const FFantisResolvedOverride& Resolved)
{
	if (!IsValid(BoxComp))
	{
		return false;
	}

	static const FName kHubWorkbenchId(TEXT("Stage0_HubWorkbench"));
	if (Resolved.Id == kHubWorkbenchId && !BoxComp->IsA<UFGLadderComponent>())
	{
		const FString CompName = BoxComp->GetName();
		if (CompName.StartsWith(TEXT("Box"), ESearchCase::IgnoreCase))
		{
			const bool bChanged = BoxComp->GetCollisionEnabled() != ECollisionEnabled::NoCollision
				|| BoxComp->GetGenerateOverlapEvents()
				|| !BoxComp->GetUnscaledBoxExtent().IsNearlyZero(0.1f);
			BoxComp->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
			BoxComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			BoxComp->SetGenerateOverlapEvents(false);
			BoxComp->SetBoxExtent(FVector::ZeroVector, false);
			return bChanged;
		}
	}

	if (Resolved.bOverrideLadderTransform)
	{
		if (UFGLadderComponent* LadderComp = Cast<UFGLadderComponent>(BoxComp))
		{
			const bool bNeedsLoc = !LadderComp->GetRelativeLocation().Equals(Resolved.LadderRelativeLocation, 0.5f);
			const bool bNeedsRot = !LadderComp->GetRelativeRotation().Equals(Resolved.LadderRelativeRotation, 0.5f);
			const bool bNeedsExtent = !Resolved.LadderBoxExtent.IsNearlyZero()
				&& !LadderComp->GetUnscaledBoxExtent().Equals(Resolved.LadderBoxExtent, 0.5f);
			if (bNeedsLoc || bNeedsRot || bNeedsExtent)
			{
				if (LadderComp->IsRegistered() && LadderComp->Mobility != EComponentMobility::Movable)
				{
					LadderComp->SetMobility(EComponentMobility::Movable);
				}
				if (bNeedsLoc || bNeedsRot)
				{
					LadderComp->SetRelativeLocationAndRotation(
						Resolved.LadderRelativeLocation,
						Resolved.LadderRelativeRotation,
						false,
						nullptr,
						ETeleportType::TeleportPhysics);
				}
				if (bNeedsExtent)
				{
					if (LadderComp->IsRegistered())
					{
						LadderComp->SetBoxExtent(Resolved.LadderBoxExtent, true);
					}
					else
					{
						LadderComp->InitBoxExtent(Resolved.LadderBoxExtent);
					}
				}
				if (LadderComp->IsRegistered())
				{
					LadderComp->UpdateComponentToWorld();
					const FTransform WorldXf = LadderComp->GetComponentTransform();
					LadderComp->mWallDirection = WorldXf.GetUnitAxis(EAxis::X);
					LadderComp->mClimbDirection = WorldXf.GetUnitAxis(EAxis::Z);
					LadderComp->UpdateOverlaps();
				}
				return true;
			}
		}
	}

	if (Resolved.bPatchTradingPostStages)
	{
		if (UFGLadderComponent* LadderComp = Cast<UFGLadderComponent>(BoxComp))
		{
			if (LadderComp->GetName().Contains(TEXT("HubLadder"), ESearchCase::IgnoreCase))
			{
				const FVector TargetLoc(-558.0, -791.0, 300.0);
				const FVector TargetScale(1.25, 1.25, 0.72);
				const bool bNeedsMove = !LadderComp->GetRelativeLocation().Equals(TargetLoc, 0.5f)
					|| !LadderComp->GetRelativeScale3D().Equals(TargetScale, 0.01f);
				if (!LadderComp->GetRelativeLocation().Equals(TargetLoc, 0.5f))
				{
					LadderComp->SetRelativeLocation(TargetLoc, false, nullptr, ETeleportType::TeleportPhysics);
				}
				if (!LadderComp->GetRelativeScale3D().Equals(TargetScale, 0.01f))
				{
					LadderComp->SetRelativeScale3D(TargetScale);
				}
				return bNeedsMove;
			}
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
		if (UBoxComponent* BoxComp = Cast<UBoxComponent>(CompObj))
		{
			return PatchHubCollisionBoxComponent(BoxComp, Resolved);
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
		if (!Resolved.bOwnClassBlueprintOnly || BPGC == MostDerivedBPGC)
		{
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
				UActorComponent* ActualTemplate = MostDerivedBPGC ? Node->GetActualComponentTemplate(MostDerivedBPGC) : nullptr;
				if (ActualTemplate
					&& (!Resolved.bOwnClassBlueprintOnly || BPGC == MostDerivedBPGC || ActualTemplate != Node->ComponentTemplate)
					&& PatchComponentTemplate(ActualTemplate))
				{
					++PatchedCount;
					bNodePatched = true;
				}
				if ((!Resolved.bOwnClassBlueprintOnly || BPGC == MostDerivedBPGC) && PatchComponentTemplate(Node->ComponentTemplate))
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
	FFantisFactoryModule::KeepAssetAlive(DataObj);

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
			Entry.StaticMesh = Resolved.bPatchTradingPostStages
				? ResolveTradingPostStageMeshFromVanillaName(MeshName, Resolved.ReplacementMesh.Get())
				: Resolved.ReplacementMesh.Get();
			Entry.OverridenMaterials.Empty();
			Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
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
					Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
					++PatchedCount;
					bMatchedSecondary = true;
					break;
				}
			}
			if (!bMatchedSecondary && MeshName.Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase))
			{
#if !UE_SERVER
				if (!IsRunningDedicatedServer())
				{
					if (UStaticMesh* LanternMesh = GCachedIndicatorLanternMesh.Get())
					{
						Entry.StaticMesh = LanternMesh;
						Entry.OverridenMaterials.Empty();
						Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
						++PatchedCount;
						bMatchedSecondary = true;
					}
				}
#endif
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

	auto StripFogPlanesFromClassHierarchy = [&](UClass* TargetClass)
	{
		if (!IsValid(TargetClass))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(TargetClass);
		UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(TargetClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
		{
			UBlueprintGeneratedClass* TargetBPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
			if (!IsValid(TargetBPGC) || !TargetBPGC->SimpleConstructionScript)
			{
				return true;
			}

			bool bModifiedSCS = false;
			const TArray<USCS_Node*> NodesCopy = TargetBPGC->SimpleConstructionScript->GetAllNodes();
			for (USCS_Node* Node : NodesCopy)
			{
				if (!IsValid(Node))
				{
					continue;
				}

				const FString VarName = Node->GetVariableName().ToString();
				const FString CompClassName = Node->ComponentClass ? Node->ComponentClass->GetName() : FString();
				const bool bIsPoolableProxy = (Node->ComponentClass && Node->ComponentClass->IsChildOf(UFGPoolableProxyComponentBase::StaticClass()))
					|| CompClassName.Contains(TEXT("FogPlane"), ESearchCase::IgnoreCase);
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
					TargetBPGC->SimpleConstructionScript->RemoveNode(Node, false);
					bModifiedSCS = true;
					++RemovedCount;
				}
			}

			if (bModifiedSCS)
			{
				for (auto& Pair : TargetBPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
			return true;
		});
	};

	StripFogPlanesFromClassHierarchy(BuildableCDO->GetClass());
	if (TSubclassOf<AFGDecorationTemplate> DecoClass = BuildableCDO->GetDecorationTemplate(); IsValid(DecoClass))
	{
		StripFogPlanesFromClassHierarchy(DecoClass);
	}

	return RemovedCount;
}

#if !UE_SERVER
void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved)
{
	if ((!Resolved.bRelocateChimneyVfx && !Resolved.bDisableVatVfx && !Resolved.bDisableVatSfx) || !IsValid(SMC))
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

	auto ShouldKeepVatSfx = [](const UAkAudioEvent* AkEvent) -> bool
	{
		return IsValid(AkEvent) && AkEvent->GetName().Contains(TEXT("AlienOverclocking"));
	};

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
					if (!Resolved.bDisableVatVfx && !Resolved.bRelocateChimneyVfx)
					{
						continue;
					}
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
					if (Resolved.bDisableVatVfx || Resolved.bRelocateChimneyVfx)
					{
						AnimVfx->bEnabled = false;
					}
				}
				else if (Resolved.bDisableVatSfx)
				{
					if (UFGStaticSFXNotify* StaticSfx = Cast<UFGStaticSFXNotify>(Notify))
					{
						if (!ShouldKeepVatSfx(StaticSfx->AKEvent.Get()))
						{
							StaticSfx->bEnabled = false;
						}
					}
					else if (UFGAnimatedSFXNotify* AnimSfx = Cast<UFGAnimatedSFXNotify>(Notify))
					{
						if (!ShouldKeepVatSfx(AnimSfx->AKEvent.Get()))
						{
							AnimSfx->bEnabled = false;
						}
					}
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
	static const FName kWaterWheelPumpId(TEXT("Stage3_WaterWheelPump"));
	static const FName kGuildTributeKilnId(TEXT("Stage2_GuildTributeKiln"));
	if (Resolved && Resolved->Id == kWaterWheelPumpId)
	{
		SuppressWaterPumpFloatingVfx(Factory);
		return;
	}
	if (Resolved && Resolved->Id == kGuildTributeKilnId)
	{
		SuppressResourceSinkDebrisVfx(Factory);
		GActiveResourceSinks.AddUnique(Factory);
		EnsureVisualAnimTickerStarted();
		return;
	}
	if (!Resolved || (!Resolved->bRelocateChimneyVfx && Resolved->SuppressVfxPropertyNames.Num() == 0))
	{
		return;
	}

	auto CollectSceneComps = [&](const TCHAR* PropName, TArray<USceneComponent*>& OutComps)
	{
		FProperty* Prop = FindFProperty<FProperty>(Factory->GetClass(), PropName);
		if (!Prop)
		{
			return;
		}
		if (FObjectProperty* ObjProp = CastField<FObjectProperty>(Prop))
		{
			if (USceneComponent* Comp = Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(Factory)))
			{
				OutComps.Add(Comp);
			}
		}
		else if (FArrayProperty* ArrProp = CastField<FArrayProperty>(Prop))
		{
			if (FObjectProperty* InnerObjProp = CastField<FObjectProperty>(ArrProp->Inner))
			{
				FScriptArrayHelper ArrayHelper(ArrProp, ArrProp->ContainerPtrToValuePtr<void>(Factory));
				for (int32 Idx = 0; Idx < ArrayHelper.Num(); ++Idx)
				{
					if (USceneComponent* Comp = Cast<USceneComponent>(InnerObjProp->GetObjectPropertyValue(ArrayHelper.GetRawPtr(Idx))))
					{
						OutComps.Add(Comp);
					}
				}
			}
		}
	};

	TSet<USceneComponent*> SuppressedComps;
	TArray<USceneComponent*> TempComps;
	static const TCHAR* LegacySuppressedPropNames[] = { TEXT("mBioGenVfx02"), TEXT("mFunnelVfx") };
	for (const TCHAR* PropName : LegacySuppressedPropNames)
	{
		TempComps.Reset();
		CollectSceneComps(PropName, TempComps);
		for (USceneComponent* Comp : TempComps)
		{
			if (IsValid(Comp))
			{
				SuppressedComps.Add(Comp);
			}
		}
	}
	for (const FString& PropName : Resolved->SuppressVfxPropertyNames)
	{
		TempComps.Reset();
		CollectSceneComps(*PropName, TempComps);
		for (USceneComponent* Comp : TempComps)
		{
			if (IsValid(Comp))
			{
				SuppressedComps.Add(Comp);
			}
		}
	}

	for (USceneComponent* Comp : SuppressedComps)
	{
		Comp->Deactivate();
		Comp->SetVisibility(false, true);
		Comp->SetHiddenInGame(true, true);
		if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Comp))
		{
			SMC->SetStaticMesh(nullptr);
			HideMeshRenderPassOnly(SMC);
			SMC->SetRelativeScale3D(FVector::ZeroVector);
		}
	}

	if (!Resolved->bRelocateChimneyVfx)
	{
		return;
	}

	const FVector ChimneyWorldLoc = Factory->GetActorTransform().TransformPosition(Resolved->ChimneyVfxActorLocation);
	const FRotator ChimneyWorldRot = Factory->GetActorRotation();

	auto RelocateComp = [&](USceneComponent* Comp)
	{
		if (!IsValid(Comp) || SuppressedComps.Contains(Comp))
		{
			return;
		}
		if (UFGVertexAnimatedMeshComponent* VatParent = Cast<UFGVertexAnimatedMeshComponent>(Comp->GetAttachParent()))
		{
			if (VatParent->GetRelativeScale3D().IsNearlyZero(0.001f) || VatParent->GetStaticMesh() == nullptr)
			{
				if (USceneComponent* RootComp = Factory->GetRootComponent())
				{
					Comp->AttachToComponent(RootComp, FAttachmentTransformRules::KeepWorldTransform);
					Comp->SetUsingAbsoluteScale(false);
				}
			}
		}
		Comp->SetWorldLocationAndRotation(ChimneyWorldLoc, ChimneyWorldRot, false, nullptr, ETeleportType::TeleportPhysics);
		Comp->SetWorldScale3D(FVector::OneVector);
	};

	static const TCHAR* ParticlePropNames[] = {
		TEXT("mBurnerParticle"),
		TEXT("mHeatParticle"),
		TEXT("mBioGenVfx01"),
		TEXT("mSmokeVfx01"),
		TEXT("CurrentLODSmoke"),
		TEXT("mSmokeLOD_VFX"),
		TEXT("mExhaustSmoke01"),
		TEXT("NuclearVFX")
	};
	for (const TCHAR* PropName : ParticlePropNames)
	{
		TempComps.Reset();
		CollectSceneComps(PropName, TempComps);
		for (USceneComponent* Comp : TempComps)
		{
			RelocateComp(Comp);
		}
	}

	TArray<UParticleSystemComponent*> ParticleComps;
	Factory->GetComponents<UParticleSystemComponent>(ParticleComps);
	for (UParticleSystemComponent* PSC : ParticleComps)
	{
		if (!IsValid(PSC) || SuppressedComps.Contains(PSC))
		{
			continue;
		}
		UFGVertexAnimatedMeshComponent* VatParent = Cast<UFGVertexAnimatedMeshComponent>(PSC->GetAttachParent());
		if (!IsValid(VatParent))
		{
			continue;
		}
		const FString CompName = PSC->GetName();
		const UFXSystemAsset* FxAsset = PSC->GetFXSystemAsset();
		const FString TemplateName = FxAsset ? FxAsset->GetName() : FString();
		auto ContainsSkipKeyword = [](const FString& Candidate) -> bool
		{
			return Candidate.Contains(TEXT("Alien"), ESearchCase::IgnoreCase)
				|| Candidate.Contains(TEXT("Somersloop"), ESearchCase::IgnoreCase)
				|| Candidate.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase)
				|| Candidate.Contains(TEXT("Production"), ESearchCase::IgnoreCase)
				|| Candidate.Contains(TEXT("Power"), ESearchCase::IgnoreCase);
		};
		if (ContainsSkipKeyword(CompName) || ContainsSkipKeyword(TemplateName))
		{
			continue;
		}

		const FName AttachSocket = PSC->GetAttachSocketName();
		const bool bMissingSocket = (AttachSocket == NAME_None) || !VatParent->DoesSocketExist(AttachSocket);
		if (bMissingSocket || VatParent->GetRelativeScale3D().IsNearlyZero(0.001f))
		{
			RelocateComp(PSC);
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

	return FFantisIconPatcher::RegisterAndApplyDescriptorIcons(DescCDO, SmallIconPath, BigIconPath, ContextLabel);
}

bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride& Override)
{
	return ApplyDescriptorIconsByPath(
		Override.TargetDescriptorClassPath,
		Override.ReplacementSmallIconPath,
		Override.ReplacementBigIconPath,
		Override.Id.ToString());
}
#endif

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
		|| SkelComp->bRenderInMainPass
		|| SkelComp->CastShadow
		|| SkelComp->GetCollisionEnabled() != ECollisionEnabled::NoCollision
		|| SkelComp->GetGenerateOverlapEvents()
		|| !SkelComp->GetRelativeScale3D().IsNearlyZero(0.001f);

	SkelComp->SetVisibility(false, true);
	SkelComp->SetHiddenInGame(true, true);
	SkelComp->SetCastShadow(false);
	SkelComp->bCastDynamicShadow = false;
	SkelComp->bCastStaticShadow = false;
	SkelComp->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	SkelComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkelComp->SetGenerateOverlapEvents(false);
	SkelComp->SetRelativeScale3D(FVector::ZeroVector);
	HideMeshRenderPassOnly(SkelComp);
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
		const TCHAR* AltVanillaName2;
		const TCHAR* AltVanillaName3;
		const TCHAR* AltVanillaName4;
	} Pairs[] = {
		{ &Lift->mBottomMesh, SparseData ? &SparseData->mBottomMesh : nullptr, Resolved.LiftBottomMesh, TEXT("SM_ConveyorLift_Bottom_01"), nullptr, nullptr, nullptr, nullptr },
		{ &Lift->mMidMesh, SparseData ? &SparseData->mMidMesh : nullptr, Resolved.LiftMidMesh, TEXT("SM_ConveyorLiftMid_MK1_01"), TEXT("ConveyorLiftMid_Mk2_static_LOD0"), TEXT("ConveyorLiftMid_Mk3_static_LOD0"), TEXT("ConveyorLiftMid_Mk4_static_LOD0"), TEXT("ConveyorLiftMid_Mk5_static_LOD0") },
		{ &Lift->mHalfMidMesh, SparseData ? &SparseData->mHalfMidMesh : nullptr, Resolved.LiftHalfMidMesh, TEXT("SM_ConveyorLiftMid_HalfSize_MK1_01"), nullptr, nullptr, nullptr, nullptr },
		{ &Lift->mTopMesh, SparseData ? &SparseData->mTopMesh : nullptr, Resolved.LiftTopMesh, TEXT("SM_ConveyorLift_Top_01"), nullptr, nullptr, nullptr, nullptr },
		{ &Lift->mBellowMesh, SparseData ? &SparseData->mBellowMesh : nullptr, Resolved.LiftBellowMesh, TEXT("ConveyorLift_Connector"), nullptr, nullptr, nullptr, nullptr },
		{ &Lift->mShelfMesh, SparseData ? &SparseData->mShelfMesh : nullptr, Resolved.LiftShelfMesh, TEXT("SM_ConveyorLift_Lift_01"), nullptr, nullptr, nullptr, nullptr },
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
					|| (Pair.AltVanillaName2 != nullptr && CurName.Equals(Pair.AltVanillaName2, ESearchCase::IgnoreCase))
					|| (Pair.AltVanillaName3 != nullptr && CurName.Equals(Pair.AltVanillaName3, ESearchCase::IgnoreCase))
					|| (Pair.AltVanillaName4 != nullptr && CurName.Equals(Pair.AltVanillaName4, ESearchCase::IgnoreCase))
					|| CurMesh == NewMesh)
				{
					const bool bChanged = (CurMesh != NewMesh);
					if (bChanged)
					{
						SMC->SetStaticMesh(NewMesh);
						++PatchedCount;
					}
					SMC->EmptyOverrideMaterials();
					ConfigureColorProxy(SMC, Resolved.bBlockVanillaColoring);
					break;
				}
			}
		}
	}

	return PatchedCount;
}

bool IsUnwantedHubSciFiProp(const UPrimitiveComponent* Prim)
{
	if (!IsValid(Prim))
	{
		return false;
	}
	const FString CompName = Prim->GetName();
	FString AssetName;
	if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Prim))
	{
		if (const UStaticMesh* Mesh = SMC->GetStaticMesh())
		{
			AssetName = Mesh->GetName();
		}
	}
	for (const TCHAR* Needle : {
		TEXT("HubCamera"), TEXT("Disco"), TEXT("HubComputer"), TEXT("HubMonitor"),
		TEXT("Newton"), TEXT("Cradle"), TEXT("Spotlight"), TEXT("SmokeMachine"),
		TEXT("Speaker"), TEXT("Joystick"), TEXT("LavaLamp"), TEXT("Meseeks"),
		TEXT("MicroWave"), TEXT("CoffeeMachine"), TEXT("Blender"), TEXT("RubiksCube"),
		TEXT("FicsitManual"), TEXT("SnusDosa"), TEXT("FicsitMug"), TEXT("FicssitCola") })
	{
		if (CompName.Contains(Needle, ESearchCase::IgnoreCase) || AssetName.Contains(Needle, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool HideHubSciFiPrimitive(UPrimitiveComponent* Prim)
{
	if (!IsValid(Prim))
	{
		return false;
	}
	const bool bWasActive = Prim->IsVisible() || !Prim->bHiddenInGame || Prim->IsActive();
	Prim->SetVisibility(false, true);
	Prim->SetHiddenInGame(true, true);
	Prim->SetCastShadow(false);
	Prim->bCastDynamicShadow = false;
	Prim->bCastStaticShadow = false;
	Prim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prim->SetGenerateOverlapEvents(false);
	Prim->SetRelativeScale3D(FVector::ZeroVector);
	Prim->Deactivate();
	Prim->SetComponentTickEnabled(false);
	return bWasActive;
}

int32 SuppressTradingPostSciFiProps(UObject* TargetObj)
{
	if (!IsValid(TargetObj))
	{
		return 0;
	}
	int32 HiddenCount = 0;

	if (AActor* Actor = Cast<AActor>(TargetObj))
	{
		TArray<UPrimitiveComponent*> PrimComps;
		Actor->GetComponents<UPrimitiveComponent>(PrimComps);
		for (UPrimitiveComponent* Prim : PrimComps)
		{
			if (IsUnwantedHubSciFiProp(Prim) && HideHubSciFiPrimitive(Prim))
			{
				++HiddenCount;
			}
		}
		if (AFGBuildableTradingPost* TradingPost = Cast<AFGBuildableTradingPost>(Actor))
		{
			if (IsValid(TradingPost->mMiniGame))
			{
				TArray<UPrimitiveComponent*> MiniPrims;
				TradingPost->mMiniGame->GetComponents<UPrimitiveComponent>(MiniPrims);
				for (UPrimitiveComponent* MiniPrim : MiniPrims)
				{
					HideHubSciFiPrimitive(MiniPrim);
				}
				TradingPost->mMiniGame->SetActorHiddenInGame(true);
				TradingPost->mMiniGame->SetActorEnableCollision(false);
				++HiddenCount;
			}
			TArray<AActor*> AttachedActors;
			TradingPost->GetAttachedActors(AttachedActors, true, true);
			for (AActor* Attached : AttachedActors)
			{
				if (!IsValid(Attached) || Cast<AFGBuildableCalendar>(Attached))
				{
					continue;
				}
				const FString AttachedClassName = Attached->GetClass()->GetName();
				if (AttachedClassName.Contains(TEXT("NewtonsCradle"), ESearchCase::IgnoreCase)
					|| AttachedClassName.Contains(TEXT("TetrominoGame"), ESearchCase::IgnoreCase)
					|| AttachedClassName.Contains(TEXT("MiniGame"), ESearchCase::IgnoreCase))
				{
					TArray<UPrimitiveComponent*> PropPrims;
					Attached->GetComponents<UPrimitiveComponent>(PropPrims);
					for (UPrimitiveComponent* PropPrim : PropPrims)
					{
						HideHubSciFiPrimitive(PropPrim);
					}
					Attached->SetActorHiddenInGame(true);
					Attached->SetActorEnableCollision(false);
					++HiddenCount;
				}
			}
		}
		return HiddenCount;
	}

	if (UClass* BuildClass = Cast<UClass>(TargetObj))
	{
		auto HideBlueprintActorClass = [&](const TCHAR* ClassPath)
		{
			if (UClass* ActorClass = LoadClass<UObject>(nullptr, ClassPath))
			{
				FFantisFactoryModule::KeepAssetAlive(ActorClass);
				if (AActor* ActorCDO = Cast<AActor>(ActorClass->GetDefaultObject()))
				{
					ActorCDO->SetActorHiddenInGame(true);
					ActorCDO->SetActorEnableCollision(false);
				}
				if (UBlueprintGeneratedClass* ActorBPGC = Cast<UBlueprintGeneratedClass>(ActorClass))
				{
					if (ActorBPGC->SimpleConstructionScript)
					{
						for (USCS_Node* Node : ActorBPGC->SimpleConstructionScript->GetAllNodes())
						{
							if (!IsValid(Node))
							{
								continue;
							}
							UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(Node->GetActualComponentTemplate(ActorBPGC));
							if (!Prim)
							{
								Prim = Cast<UPrimitiveComponent>(Node->ComponentTemplate);
							}
							if (Prim)
							{
								HideHubSciFiPrimitive(Prim);
								Node->CookedComponentInstancingData.bHasValidCookedData = false;
								++HiddenCount;
							}
						}
					}
					for (auto& Pair : ActorBPGC->CookedComponentInstancingData)
					{
						Pair.Value.bHasValidCookedData = false;
					}
				}
			}
		};
		HideBlueprintActorClass(TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/InteractableProps/BP_NewtonsCradle.BP_NewtonsCradle_C"));
		HideBlueprintActorClass(TEXT("/Game/FactoryGame/Prototype/TetrominoRecipeDesigner/Build_TetrominoGame_Computer.Build_TetrominoGame_Computer_C"));
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!IsValid(Node))
					{
						continue;
					}
					UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(Node->GetActualComponentTemplate(BPGC));
					if (!Prim)
					{
						Prim = Cast<UPrimitiveComponent>(Node->ComponentTemplate);
					}
					if (IsUnwantedHubSciFiProp(Prim))
					{
						HideHubSciFiPrimitive(Prim);
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++HiddenCount;
					}
				}
			}
		}
	}
	return HiddenCount;
}

#if !UE_SERVER
namespace
{
bool IsTradingPostFreighterStaticComp(const FString& NodeVarName, const FString& CompName, const FString& MeshName)
{
	return NodeVarName.Contains(TEXT("SkeletalMesh"), ESearchCase::IgnoreCase)
		|| CompName.Contains(TEXT("SkeletalMesh"), ESearchCase::IgnoreCase)
		|| CompName.Contains(TEXT("BuildEffect"), ESearchCase::IgnoreCase)
		|| MeshName.Equals(TEXT("SM_TradingPostMeshBF_01"), ESearchCase::IgnoreCase);
}

void ClearAndHideTradingPostHoloStaticComp(UStaticMeshComponent* SMC)
{
	if (!IsValid(SMC))
	{
		return;
	}
	SMC->SetStaticMesh(nullptr);
	SMC->EmptyOverrideMaterials();
	HideMeshRenderPassOnly(SMC);
	SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SMC->SetRelativeScale3D(FVector::ZeroVector);
}

bool ShouldSuppressTradingPostHoloSkelComp(const FString& CompOrVarName, const USkeletalMeshComponent* SkelComp)
{
	if (CompOrVarName.Contains(TEXT("SkeletalMesh"), ESearchCase::IgnoreCase))
	{
		return true;
	}
	const USkeletalMesh* SkelAsset = SkelComp ? SkelComp->GetSkeletalMeshAsset() : nullptr;
	return SkelAsset && SkelAsset->GetName().Contains(TEXT("SK_Tradingpost"), ESearchCase::IgnoreCase);
}

void ClearAndHideTradingPostHoloSkelComp(USkeletalMeshComponent* SkelComp)
{
	if (!IsValid(SkelComp))
	{
		return;
	}
	SkelComp->SetSkeletalMesh(nullptr);
	HideMeshRenderPassOnly(SkelComp);
	SkelComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkelComp->SetRelativeScale3D(FVector::ZeroVector);
}

FFantisResolvedOverride BuildTradingPostLegsOverride()
{
	FFantisResolvedOverride Resolved;
	UStaticMesh* StoneLegMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryLeg.SM_FF_StoneFactoryLeg"));
	UStaticMesh* StoneFootMesh = LoadObject<UStaticMesh>(
		nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneFactoryFoot.SM_FF_StoneFactoryFoot"));
	auto KeepWithMaterials = [](UStaticMesh* Mesh)
	{
		if (!IsValid(Mesh))
		{
			return;
		}
		FFantisFactoryModule::KeepAssetAlive(Mesh);
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	};
	KeepWithMaterials(StoneLegMesh);
	KeepWithMaterials(StoneFootMesh);
	if (IsValid(StoneLegMesh))
	{
		Resolved.ReplacementLegMesh = StoneLegMesh;
	}
	if (IsValid(StoneFootMesh))
	{
		Resolved.ReplacementFootMesh = StoneFootMesh;
	}
	return Resolved;
}
} // namespace
#endif

int32 FFantisVisualPatcher::PatchTradingPostStages(UObject* TargetObj, UStaticMesh* ReplacementMesh)
{
	if (!IsValid(TargetObj))
	{
		return 0;
	}

	FArrayProperty* StagesProp = FindFProperty<FArrayProperty>(TargetObj->GetClass(), TEXT("mStages"));
	if (!StagesProp)
	{
		StagesProp = FindFProperty<FArrayProperty>(TargetObj->GetClass(), TEXT("Stages"));
	}
	FObjectPropertyBase* InnerObjProp = StagesProp ? CastField<FObjectPropertyBase>(StagesProp->Inner) : nullptr;
	if (!StagesProp || !InnerObjProp)
	{
		return 0;
	}

	EnsureTradingPostStageMeshesLoaded(ReplacementMesh);

	FScriptArrayHelper ArrayHelper(StagesProp, StagesProp->ContainerPtrToValuePtr<void>(TargetObj));
	int32 PatchedCount = 0;
	const int32 NumStages = ArrayHelper.Num();
	for (int32 i = 0; i < NumStages; ++i)
	{
		UStaticMesh* StageMesh = nullptr;
		if (NumStages >= 7)
		{
			StageMesh = ResolveTradingPostStageMeshForLevel(i, ReplacementMesh);
		}
		else
		{
			const int32 SlotIdx = FMath::Clamp(i, 0, 5);
			StageMesh = GTradingPostStageMeshes[SlotIdx].IsValid() ? GTradingPostStageMeshes[SlotIdx].Get() : ReplacementMesh;
		}
		void* ElementPtr = ArrayHelper.GetRawPtr(i);
		if (IsValid(StageMesh) && InnerObjProp->GetObjectPropertyValue(ElementPtr) != StageMesh)
		{
			InnerObjProp->SetObjectPropertyValue(ElementPtr, StageMesh);
			++PatchedCount;
		}
	}
	return PatchedCount;
}

#include "FantisCustomizerMaterialsGenerated.inl"

bool FFantisVisualPatcher::ApplySeamlessStoneFoundationMeshes()
{
	UStaticMesh* Mesh8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Foundation_Seamless_8x1.SM_FF_Foundation_Seamless_8x1"));
	UStaticMesh* Mesh8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Foundation_Seamless_8x2.SM_FF_Foundation_Seamless_8x2"));
	UStaticMesh* Mesh8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Foundation_Seamless_8x4.SM_FF_Foundation_Seamless_8x4"));

	UStaticMesh* Half8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_HalfFoundation_Seamless_8x1.SM_FF_HalfFoundation_Seamless_8x1"));
	UStaticMesh* Half8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_HalfFoundation_Seamless_8x2.SM_FF_HalfFoundation_Seamless_8x2"));
	UStaticMesh* Half8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_HalfFoundation_Seamless_8x4.SM_FF_HalfFoundation_Seamless_8x4"));

	UStaticMesh* Out4x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeOutCorner_Seamless_4x1.SM_FF_QuarterPipeOutCorner_Seamless_4x1"));
	UStaticMesh* Out4x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeOutCorner_Seamless_4x2.SM_FF_QuarterPipeOutCorner_Seamless_4x2"));
	UStaticMesh* Out4x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeOutCorner_Seamless_4x4.SM_FF_QuarterPipeOutCorner_Seamless_4x4"));

	UStaticMesh* In8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeInCorner_Seamless_8x1.SM_FF_QuarterPipeInCorner_Seamless_8x1"));
	UStaticMesh* In8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeInCorner_Seamless_8x2.SM_FF_QuarterPipeInCorner_Seamless_8x2"));
	UStaticMesh* In8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_QuarterPipeInCorner_Seamless_8x4.SM_FF_QuarterPipeInCorner_Seamless_8x4"));

	UStaticMesh* Ramp8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Ramp_Seamless_8x1.SM_FF_Ramp_Seamless_8x1"));
	UStaticMesh* Ramp8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Ramp_Seamless_8x2.SM_FF_Ramp_Seamless_8x2"));
	UStaticMesh* Ramp8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_Ramp_Seamless_8x4.SM_FF_Ramp_Seamless_8x4"));

	UStaticMesh* RampDown8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampDownCorner_Seamless_8x1.SM_FF_RampDownCorner_Seamless_8x1"));
	UStaticMesh* RampDown8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampDownCorner_Seamless_8x2.SM_FF_RampDownCorner_Seamless_8x2"));
	UStaticMesh* RampDown8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampDownCorner_Seamless_8x4.SM_FF_RampDownCorner_Seamless_8x4"));

	UStaticMesh* RampUp8x1 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampUpCorner_Seamless_8x1.SM_FF_RampUpCorner_Seamless_8x1"));
	UStaticMesh* RampUp8x2 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampUpCorner_Seamless_8x2.SM_FF_RampUpCorner_Seamless_8x2"));
	UStaticMesh* RampUp8x4 = LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier02/Meshes/SM_FF_RampUpCorner_Seamless_8x4.SM_FF_RampUpCorner_Seamless_8x4"));

	UStaticMesh* AllSeamlessMeshes[] = {
		Mesh8x1, Mesh8x2, Mesh8x4,
		Half8x1, Half8x2, Half8x4,
		Out4x1, Out4x2, Out4x4,
		In8x1, In8x2, In8x4,
		Ramp8x1, Ramp8x2, Ramp8x4,
		RampDown8x1, RampDown8x2, RampDown8x4,
		RampUp8x1, RampUp8x2, RampUp8x4,
	};
	bool bAnyLoaded = false;
	for (UStaticMesh* M : AllSeamlessMeshes)
	{
		if (IsValid(M))
		{
			FFantisFactoryModule::KeepAssetAlive(M);
			bAnyLoaded = true;
		}
	}
	if (!bAnyLoaded)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[SeamlessFoundations]: Failed to load SM_FF_*_Seamless meshes."));
		return false;
	}

	enum class ESeamlessShape : uint8 { Full, Half, OutCorner, InCorner };
	struct FSeamlessFoundationTarget
	{
		const TCHAR* BuildClassPath;
		int32 HeightM;
		ESeamlessShape Shape;
	};
	static const FSeamlessFoundationTarget kTargets[] = {
		// Full 8x8 Foundations
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x1.Build_Foundation_Concrete_8x1_C"), 1, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x2.Build_Foundation_Concrete_8x2_C"), 2, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x4.Build_Foundation_Concrete_8x4_C"), 4, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x1.Build_Foundation_Asphalt_8x1_C"), 1, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x2.Build_Foundation_Asphalt_8x2_C"), 2, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_Foundation_Asphalt_8x4.Build_Foundation_Asphalt_8x4_C"), 4, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x1.Build_Foundation_ConcretePolished_8x1_C"), 1, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x2_2.Build_Foundation_ConcretePolished_8x2_2_C"), 2, ESeamlessShape::Full },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_Foundation_ConcretePolished_8x4.Build_Foundation_ConcretePolished_8x4_C"), 4, ESeamlessShape::Full },

		// Half Foundations (QuarterPipeMiddle) — flush planar UV0 matching 1.0 m cobble grid!
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x1.Build_QuarterPipeMiddle_Concrete_8x1_C"), 1, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x2.Build_QuarterPipeMiddle_Concrete_8x2_C"), 2, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x4.Build_QuarterPipeMiddle_Concrete_8x4_C"), 4, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddle_Asphalt_8x1.Build_QuarterPipeMiddle_Asphalt_8x1_C"), 1, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddle_Asphalt_8x2.Build_QuarterPipeMiddle_Asphalt_8x2_C"), 2, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddle_Asphalt_8x4.Build_QuarterPipeMiddle_Asphalt_8x4_C"), 4, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddle_PolishedConcrete_8x1.Build_QuarterPipeMiddle_PolishedConcrete_8x1_C"), 1, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddle_PolishedConcrete_8x2.Build_QuarterPipeMiddle_PolishedConcrete_8x2_C"), 2, ESeamlessShape::Half },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddle_PolishedConcrete_8x4.Build_QuarterPipeMiddle_PolishedConcrete_8x4_C"), 4, ESeamlessShape::Half },

		// Rounded Outer Corner Extensions — replaces vanilla polar-warped UV0 with flush 1:1 planar UV0!
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x1.Build_QuarterPipeMiddleOutCorner_Concrete_4x1_C"), 1, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x2.Build_QuarterPipeMiddleOutCorner_Concrete_4x2_C"), 2, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleOutCorner_Concrete_4x4.Build_QuarterPipeMiddleOutCorner_Concrete_4x4_C"), 4, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleOutCorner_Asphalt_4x1.Build_QuarterPipeMiddleOutCorner_Asphalt_4x1_C"), 1, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleOutCorner_Asphalt_4x2.Build_QuarterPipeMiddleOutCorner_Asphalt_4x2_C"), 2, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleOutCorner_Asphalt_4x4.Build_QuarterPipeMiddleOutCorner_Asphalt_4x4_C"), 4, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x1.Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x1_C"), 1, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x2.Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x2_C"), 2, ESeamlessShape::OutCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x4.Build_QuarterPipeMiddleOutCorner_PolishedConcrete_4x4_C"), 4, ESeamlessShape::OutCorner },

		// Concave Inner Corner Extensions — replaces vanilla polar-warped UV0 with flush 1:1 planar UV0!
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x1.Build_QuarterPipeMiddleInCorner_Concrete_8x1_C"), 1, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x2.Build_QuarterPipeMiddleInCorner_Concrete_8x2_C"), 2, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddleInCorner_Concrete_8x4.Build_QuarterPipeMiddleInCorner_Concrete_8x4_C"), 4, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleInCorner_Asphalt_8x1.Build_QuarterPipeMiddleInCorner_Asphalt_8x1_C"), 1, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleInCorner_Asphalt_8x2.Build_QuarterPipeMiddleInCorner_Asphalt_8x2_C"), 2, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Build_QuarterPipeMiddleInCorner_Asphalt_8x4.Build_QuarterPipeMiddleInCorner_Asphalt_8x4_C"), 4, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x1.Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x1_C"), 1, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x2.Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x2_C"), 2, ESeamlessShape::InCorner },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x4.Build_QuarterPipeMiddleInCorner_PolishedConcrete_8x4_C"), 4, ESeamlessShape::InCorner },
	};

	auto ResolveSeamlessMesh = [&](const FSeamlessFoundationTarget& T) -> UStaticMesh*
	{
		switch (T.Shape)
		{
		case ESeamlessShape::Full:      return (T.HeightM == 1) ? Mesh8x1 : ((T.HeightM == 2) ? Mesh8x2 : Mesh8x4);
		case ESeamlessShape::Half:      return (T.HeightM == 1) ? Half8x1 : ((T.HeightM == 2) ? Half8x2 : Half8x4);
		case ESeamlessShape::OutCorner: return (T.HeightM == 1) ? Out4x1  : ((T.HeightM == 2) ? Out4x2  : Out4x4);
		case ESeamlessShape::InCorner:  return (T.HeightM == 1) ? In8x1   : ((T.HeightM == 2) ? In8x2   : In8x4);
		}
		return nullptr;
	};

	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	int32 PatchedLW = 0;
	int32 PatchedComps = 0;

	for (const FSeamlessFoundationTarget& Target : kTargets)
	{
		UStaticMesh* SeamlessMesh = ResolveSeamlessMesh(Target);
		if (!IsValid(SeamlessMesh))
		{
			continue;
		}
		UClass* BuildClass = LoadClass<UObject>(nullptr, Target.BuildClassPath);
		AFGBuildable* BuildCDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(BuildCDO))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(BuildCDO);

		if (UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData(); IsValid(DataObj) && InstancesProp)
		{
			FFantisFactoryModule::KeepAssetAlive(DataObj);
			if (TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
			{
				for (FInstanceData& Entry : *InstancesPtr)
				{
					if (!Entry.StaticMesh)
					{
						continue;
					}
					const FString MeshName = Entry.StaticMesh->GetName();
					if (!MeshName.StartsWith(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
						&& !MeshName.Contains(TEXT("Inset"), ESearchCase::IgnoreCase)
						&& !MeshName.Contains(TEXT("ConveyorHole"), ESearchCase::IgnoreCase))
					{
						Entry.StaticMesh = SeamlessMesh;
						Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
						++PatchedLW;
					}
				}
			}
		}

		auto PatchMeshTemplate = [&](UObject* CompObj) -> bool
		{
			UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj);
			if (!IsValid(SMC) || !IsValid(SMC->GetStaticMesh()))
			{
				return false;
			}
			const FString MeshName = SMC->GetStaticMesh()->GetName();
			if (MeshName.StartsWith(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("Inset"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("ConveyorHole"), ESearchCase::IgnoreCase))
			{
				return false;
			}
			if (SMC->GetStaticMesh() != SeamlessMesh)
			{
				SMC->SetStaticMesh(SeamlessMesh);
				return true;
			}
			return false;
		};

		bool bTouchedClass = false;
		TArray<UObject*> Subobjects;
		GetObjectsWithOuter(BuildCDO, Subobjects, true);
		for (UObject* Sub : Subobjects)
		{
			if (PatchMeshTemplate(Sub))
			{
				++PatchedComps;
				bTouchedClass = true;
			}
		}
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (IsValid(Node) && PatchMeshTemplate(Node->ComponentTemplate))
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++PatchedComps;
						bTouchedClass = true;
					}
				}
			}
			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (PatchMeshTemplate(It->ComponentTemplate))
					{
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						++PatchedComps;
						bTouchedClass = true;
					}
				}
			}
			if (bTouchedClass)
			{
				for (auto& Pair : BPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}
	}

	// Seamless world-metric (1.0 UV = 8.0 m) ramp & ramp-corner swap across ALL 5 Customizer foundation sets
	// (Dressed Stone, Basalt Cobble, Burnished Marble, Timber, Riveted Iron) — matches by exact vanilla mesh name
	// so Straight, Double, Inverted, Up-Corner, Down-Corner, Inverted Corners, Diagonal, and 8x8x8 ramps all get
	// exact 1:1 texture scale & grout/plank continuity with flat foundations on both Client and Dedicated Server.
	auto ResolveSeamlessRampMesh = [&](const FString& MeshName) -> UStaticMesh*
	{
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_8x1_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Ramp_8x1_01"), ESearchCase::IgnoreCase))
		{
			return Ramp8x1;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_8x2_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Ramp_8x2_01"), ESearchCase::IgnoreCase))
		{
			return Ramp8x2;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_8x4_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Ramp_8x4_01"), ESearchCase::IgnoreCase))
		{
			return Ramp8x4;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_Corner_8x1_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_RampCorner_8x1_01"), ESearchCase::IgnoreCase))
		{
			return RampDown8x1;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_Corner_8x2_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_RampCorner_8x2_01"), ESearchCase::IgnoreCase))
		{
			return RampDown8x2;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteRamp_Corner_8x4_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_RampCorner_8x4_01"), ESearchCase::IgnoreCase))
		{
			return RampDown8x4;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteFoundation_Corner_8x1_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Corner_8x1_01"), ESearchCase::IgnoreCase))
		{
			return RampUp8x1;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteFoundation_Corner_8x2_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Corner_8x2_01"), ESearchCase::IgnoreCase))
		{
			return RampUp8x2;
		}
		if (MeshName.Equals(TEXT("SM_ConcreteFoundation_Corner_8x4_01"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Foundation_FicsitSet_Corner_8x4_01"), ESearchCase::IgnoreCase))
		{
			return RampUp8x4;
		}
		return nullptr;
	};

	int32 PatchedRampLW = 0;
	int32 PatchedRampComps = 0;
	for (const FCustomizerArchMaterialSetSpec& Spec : kCustomizerArchMaterialSets)
	{
		if (Spec.PredId != ECustomizerArchMeshPredId::TimberFoundation
			&& Spec.PredId != ECustomizerArchMeshPredId::DressedStoneFoundation
			&& Spec.PredId != ECustomizerArchMeshPredId::BasaltCobbleFoundation
			&& Spec.PredId != ECustomizerArchMeshPredId::RivetedIronFoundation
			&& Spec.PredId != ECustomizerArchMeshPredId::BurnishedMarbleFoundation)
		{
			continue;
		}
		for (int32 Idx = 0; Idx < Spec.BuildClassCount; ++Idx)
		{
			const TCHAR* BuildClassPath = Spec.BuildClassPaths[Idx];
			if (!BuildClassPath)
			{
				continue;
			}
			const FString PathStr(BuildClassPath);
			if (!PathStr.Contains(TEXT("Ramp"), ESearchCase::IgnoreCase))
			{
				continue;
			}
			UClass* BuildClass = LoadClass<UObject>(nullptr, BuildClassPath);
			AFGBuildable* BuildCDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
			if (!IsValid(BuildCDO))
			{
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(BuildClass);
			FFantisFactoryModule::KeepAssetAlive(BuildCDO);

			if (UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData(); IsValid(DataObj) && InstancesProp)
			{
				FFantisFactoryModule::KeepAssetAlive(DataObj);
				if (TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
				{
					for (FInstanceData& Entry : *InstancesPtr)
					{
						if (!Entry.StaticMesh)
						{
							continue;
						}
						if (UStaticMesh* Replacement = ResolveSeamlessRampMesh(Entry.StaticMesh->GetName()); IsValid(Replacement))
						{
							Entry.StaticMesh = Replacement;
							Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
							++PatchedRampLW;
						}
					}
				}
			}

			auto PatchRampTemplate = [&](UObject* CompObj) -> bool
			{
				UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj);
				if (!IsValid(SMC) || !IsValid(SMC->GetStaticMesh()))
				{
					return false;
				}
				if (UStaticMesh* Replacement = ResolveSeamlessRampMesh(SMC->GetStaticMesh()->GetName()); IsValid(Replacement) && SMC->GetStaticMesh() != Replacement)
				{
					SMC->SetStaticMesh(Replacement);
					return true;
				}
				return false;
			};

			bool bTouchedRamp = false;
			TArray<UObject*> Subobjects;
			GetObjectsWithOuter(BuildCDO, Subobjects, true);
			for (UObject* Sub : Subobjects)
			{
				if (PatchRampTemplate(Sub))
				{
					++PatchedRampComps;
					bTouchedRamp = true;
				}
			}
			if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
			{
				if (BPGC->SimpleConstructionScript)
				{
					for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
					{
						if (IsValid(Node) && PatchRampTemplate(Node->ComponentTemplate))
						{
							Node->CookedComponentInstancingData.bHasValidCookedData = false;
							++PatchedRampComps;
							bTouchedRamp = true;
						}
					}
				}
				if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
				{
					for (auto It = ICH->CreateRecordIterator(); It; ++It)
					{
						if (PatchRampTemplate(It->ComponentTemplate))
						{
							It->CookedComponentInstancingData.bHasValidCookedData = false;
							++PatchedRampComps;
							bTouchedRamp = true;
						}
					}
				}
				if (bTouchedRamp)
				{
					for (auto& Pair : BPGC->CookedComponentInstancingData)
					{
						Pair.Value.bHasValidCookedData = false;
					}
				}
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[SeamlessFoundations]: PatchedLightweightEntries=%d, PatchedTemplates=%d, PatchedRampLW=%d, PatchedRampTemplates=%d."),
		PatchedLW, PatchedComps, PatchedRampLW, PatchedRampComps);
	return PatchedLW > 0 || PatchedComps > 0 || PatchedRampLW > 0 || PatchedRampComps > 0;
}

#if !UE_SERVER
int32 FFantisVisualPatcher::PatchTradingPostHologramClass(UStaticMesh* FallbackReplacementMesh)
{
	EnsureTradingPostStageMeshesLoaded(FallbackReplacementMesh);

	UClass* HoloClass = LoadClass<UObject>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Holo_TradingPost.Holo_TradingPost_C"));
	if (!IsValid(HoloClass))
	{
		return 0;
	}

	FFantisFactoryModule::KeepAssetAlive(HoloClass);
	UObject* HoloCDO = HoloClass->GetDefaultObject();
	FFantisFactoryModule::KeepAssetAlive(HoloCDO);

	int32 PatchedCount = PatchTradingPostStages(HoloCDO, FallbackReplacementMesh);

	for (UClass* WalkClass = HoloClass; WalkClass; WalkClass = WalkClass->GetSuperClass())
	{
		UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(WalkClass);
		if (!BPGC)
		{
			break;
		}

		bool bTouchedScs = false;
		if (BPGC->SimpleConstructionScript)
		{
			for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
			{
				if (!IsValid(Node))
				{
					continue;
				}
				UActorComponent* CompTemplate = Node->GetActualComponentTemplate(BPGC);
				if (!CompTemplate)
				{
					CompTemplate = Node->ComponentTemplate;
				}
				if (!IsValid(CompTemplate))
				{
					continue;
				}

				const FString NodeVarName = Node->GetVariableName().ToString();
				if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompTemplate))
				{
					const FString CompName = SMC->GetName();
					const FString MeshName = SMC->GetStaticMesh() ? SMC->GetStaticMesh()->GetName() : FString();
					if (IsTradingPostFreighterStaticComp(NodeVarName, CompName, MeshName))
					{
						ClearAndHideTradingPostHoloStaticComp(SMC);
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						bTouchedScs = true;
						++PatchedCount;
					}
					else if (MeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase))
					{
						UStaticMesh* TargetStage = ResolveTradingPostStageMeshFromVanillaName(MeshName, FallbackReplacementMesh);
						if (IsValid(TargetStage) && SMC->GetStaticMesh() != TargetStage)
						{
							SMC->SetStaticMesh(TargetStage);
							SMC->EmptyOverrideMaterials();
							Node->CookedComponentInstancingData.bHasValidCookedData = false;
							bTouchedScs = true;
							++PatchedCount;
						}
					}
				}
				else if (USkeletalMeshComponent* SkelComp = Cast<USkeletalMeshComponent>(CompTemplate))
				{
					if (ShouldSuppressTradingPostHoloSkelComp(NodeVarName, SkelComp))
					{
						ClearAndHideTradingPostHoloSkelComp(SkelComp);
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						bTouchedScs = true;
						++PatchedCount;
					}
				}
				else if (UFGFactoryLegsComponent* LegsComp = Cast<UFGFactoryLegsComponent>(CompTemplate))
				{
					const FFantisResolvedOverride LegsResolved = BuildTradingPostLegsOverride();
					if (PatchFactoryLegsComponent(LegsComp, LegsResolved))
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						bTouchedScs = true;
						++PatchedCount;
					}
				}
			}
		}

		if (bTouchedScs)
		{
			for (auto& Pair : BPGC->CookedComponentInstancingData)
			{
				Pair.Value.bHasValidCookedData = false;
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[Holo_TradingPost_C]: Patched %d stage/SCS entries (progressive HUB stages + freighter suppression)."),
		PatchedCount);
	return PatchedCount;
}

void FFantisVisualPatcher::OnTradingPostHologramBeginPlay(AFGTradingPostHologram* Hologram)
{
	if (!IsValid(Hologram) || IsRunningDedicatedServer())
	{
		return;
	}

	UStaticMesh* Stage6Fallback = GTradingPostStageMeshes[5].IsValid()
		? GTradingPostStageMeshes[5].Get()
		: LoadObject<UStaticMesh>(nullptr, TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TheKeep_HUB.SM_FF_TheKeep_HUB"));
	EnsureTradingPostStageMeshesLoaded(Stage6Fallback);
	PatchTradingPostStages(Hologram, Stage6Fallback);

	TArray<UStaticMeshComponent*> StaticComps;
	Hologram->GetComponents<UStaticMeshComponent>(StaticComps);
	for (UStaticMeshComponent* SMC : StaticComps)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const FString CompName = SMC->GetName();
		const FString MeshName = SMC->GetStaticMesh() ? SMC->GetStaticMesh()->GetName() : FString();
		if (IsTradingPostFreighterStaticComp(FString(), CompName, MeshName))
		{
			ClearAndHideTradingPostHoloStaticComp(SMC);
		}
		else if (MeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase))
		{
			// Preserve the live translucent hologram build material rather than calling EmptyOverrideMaterials().
			UMaterialInterface* HoloMat = (SMC->GetNumOverrideMaterials() > 0) ? SMC->GetMaterial(0) : nullptr;
			if (UStaticMesh* TargetStage = ResolveTradingPostStageMeshFromVanillaName(MeshName, Stage6Fallback))
			{
				SMC->SetStaticMesh(TargetStage);
				if (IsValid(HoloMat))
				{
					const int32 NumMats = FMath::Max(SMC->GetNumMaterials(), TargetStage->GetStaticMaterials().Num());
					for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
					{
						SMC->SetMaterial(SlotIdx, HoloMat);
					}
				}
			}
		}
	}

	TArray<USkeletalMeshComponent*> SkelComps;
	Hologram->GetComponents<USkeletalMeshComponent>(SkelComps);
	for (USkeletalMeshComponent* SkelComp : SkelComps)
	{
		if (IsValid(SkelComp) && ShouldSuppressTradingPostHoloSkelComp(SkelComp->GetName(), SkelComp))
		{
			ClearAndHideTradingPostHoloSkelComp(SkelComp);
		}
	}

	const FFantisResolvedOverride LegsResolved = BuildTradingPostLegsOverride();
	TArray<UFGFactoryLegsComponent*> LegsComps;
	Hologram->GetComponents<UFGFactoryLegsComponent>(LegsComps);
	for (UFGFactoryLegsComponent* LegsComp : LegsComps)
	{
		PatchFactoryLegsComponent(LegsComp, LegsResolved);
	}
}

bool FFantisVisualPatcher::ApplyMaterialSetOverride(
	const TCHAR* CustomMatPath,
	TArrayView<const TCHAR* const> MeshPaths,
	TArrayView<const TCHAR* const> BuildClassPaths,
	TFunctionRef<bool(const FString&)> MeshNamePredicate,
	const TCHAR* LogLabel,
	int32& OutPatchedStaticMeshes,
	int32& OutPatchedLightweightEntries,
	bool bPatchStaticMeshSlot0)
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
		if (StaticMats.Num() > 0 && !ShouldKeepShopSlotMaterial(StaticMats[0].MaterialInterface) && StaticMats[0].MaterialInterface != CustomMat)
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
	int32 PatchedTemplateComponents = 0;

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

		if (UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData(); IsValid(DataObj) && InstancesProp)
		{
			if (TArray<FInstanceData>* InstancesPtr = InstancesProp->ContainerPtrToValuePtr<TArray<FInstanceData>>(DataObj))
			{
				for (FInstanceData& Entry : *InstancesPtr)
				{
					if (!Entry.StaticMesh || !MeshNamePredicate(Entry.StaticMesh->GetName()))
					{
						continue;
					}
					FFantisFactoryModule::KeepAssetAlive(Entry.StaticMesh);
					TArray<FStaticMaterial>& StaticMats = Entry.StaticMesh->GetStaticMaterials();
					TArray<TObjectPtr<UMaterialInterface>> NewMats;
					NewMats.Reserve(StaticMats.Num());
					for (int32 SlotIdx = 0; SlotIdx < StaticMats.Num(); ++SlotIdx)
					{
						UMaterialInterface* Base = (Entry.OverridenMaterials.IsValidIndex(SlotIdx) && Entry.OverridenMaterials[SlotIdx])
							? Entry.OverridenMaterials[SlotIdx].Get()
							: StaticMats[SlotIdx].MaterialInterface.Get();
						NewMats.Add(ShouldKeepShopSlotMaterial(Base) ? Base : CustomMat);
					}
					Entry.OverridenMaterials = MoveTemp(NewMats);
					Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
					if (bPatchStaticMeshSlot0 && PatchStaticMeshSlot0(Entry.StaticMesh))
					{
						++OutPatchedStaticMeshes;
					}
					++OutPatchedLightweightEntries;
				}
			}
		}

		// Non-LW fallback (CDO components, SCS templates, InheritableComponentHandler overrides).
		auto PatchComponentTemplate = [&](UObject* CompObj) -> bool
		{
			UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(CompObj);
			if (!IsValid(SMC) || !IsValid(SMC->GetStaticMesh()) || !MeshNamePredicate(SMC->GetStaticMesh()->GetName()))
			{
				return false;
			}
			FFantisFactoryModule::KeepAssetAlive(SMC->GetStaticMesh());
			bool bChanged = false;
			const int32 NumSlots = SMC->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
			{
				if (!ShouldKeepShopSlotMaterial(SMC->GetMaterial(SlotIdx)))
				{
					if (SMC->GetMaterial(SlotIdx) != CustomMat)
					{
						SMC->SetMaterial(SlotIdx, CustomMat);
					}
					bChanged = true;
				}
			}
			if (bChanged)
			{
				ConfigureColorProxy(SMC, false);
				if (bPatchStaticMeshSlot0 && PatchStaticMeshSlot0(SMC->GetStaticMesh()))
				{
					++OutPatchedStaticMeshes;
				}
			}
			return bChanged;
		};

		bool bTouchedClass = false;
		TArray<UObject*> Subobjects;
		GetObjectsWithOuter(BuildCDO, Subobjects, true);
		for (UObject* Sub : Subobjects)
		{
			if (PatchComponentTemplate(Sub))
			{
				++PatchedTemplateComponents;
				bTouchedClass = true;
			}
		}
		if (UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(BuildClass))
		{
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (IsValid(Node) && PatchComponentTemplate(Node->ComponentTemplate))
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						++PatchedTemplateComponents;
						bTouchedClass = true;
					}
				}
			}
			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (PatchComponentTemplate(It->ComponentTemplate))
					{
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						++PatchedTemplateComponents;
						bTouchedClass = true;
					}
				}
			}
			if (bTouchedClass)
			{
				for (auto& Pair : BPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}
	}

	return OutPatchedStaticMeshes > 0 || OutPatchedLightweightEntries > 0 || PatchedTemplateComponents > 0;
}

struct FRampWallMatBinding
{
	const TCHAR* BuildClassPath;
	const TCHAR* MaterialPath;
	bool bPatchStaticMeshSlot0;
};

static int32 ApplyRampWallMaterialOverrides(
	TArrayView<const FRampWallMatBinding> Bindings,
	const TCHAR* LogLabel)
{
	FArrayProperty* InstancesProp = FindFProperty<FArrayProperty>(UAbstractInstanceDataObject::StaticClass(), TEXT("Instances"));
	if (!InstancesProp)
	{
		return 0;
	}

	TMap<FString, UMaterialInterface*> MatCache;
	int32 PatchedEntries = 0;

	for (const FRampWallMatBinding& Binding : Bindings)
	{
		UMaterialInterface*& RampMat = MatCache.FindOrAdd(Binding.MaterialPath);
		if (!RampMat)
		{
			RampMat = LoadObject<UMaterialInterface>(nullptr, Binding.MaterialPath);
			if (!IsValid(RampMat))
			{
				UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load ramp wall MI '%s'."),
					LogLabel, Binding.MaterialPath);
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(RampMat);
		}

		UClass* BuildClass = LoadClass<UObject>(nullptr, Binding.BuildClassPath);
		AFGBuildable* BuildCDO = BuildClass ? Cast<AFGBuildable>(BuildClass->GetDefaultObject()) : nullptr;
		if (!IsValid(BuildCDO))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(BuildClass);
		FFantisFactoryModule::KeepAssetAlive(BuildCDO);

		UAbstractInstanceDataObject* DataObj = BuildCDO->GetLightweightInstanceData();
		if (!IsValid(DataObj))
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
			FFantisFactoryModule::KeepAssetAlive(Entry.StaticMesh);
			if (Binding.bPatchStaticMeshSlot0)
			{
				TArray<FStaticMaterial>& StaticMats = Entry.StaticMesh->GetStaticMaterials();
				if (StaticMats.Num() > 0 && StaticMats[0].MaterialInterface != RampMat)
				{
					StaticMats[0].MaterialInterface = RampMat;
				}
			}
			Entry.OverridenMaterials.Reset();
			Entry.OverridenMaterials.Add(RampMat);
			Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, static_cast<int32>(BuildableColorConstants::EColorDataIndices::CDI_LastPlusOne));
			++PatchedEntries;
		}
	}

	UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher[%s]: RampWallPatchedEntries=%d."), LogLabel, PatchedEntries);
	return PatchedEntries;
}

static bool MatchesCustomizerArchMeshPredicate(ECustomizerArchMeshPredId PredId, const FString& MeshName)
{
	const bool bIsCustomOrInset =
		MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
		|| MeshName.Contains(TEXT("Inset"), ESearchCase::IgnoreCase)
		|| MeshName.Contains(TEXT("ConveyorHole"), ESearchCase::IgnoreCase);
	const bool bIsSeamlessRamp =
		MeshName.StartsWith(TEXT("SM_FF_Ramp_Seamless"), ESearchCase::IgnoreCase)
		|| MeshName.StartsWith(TEXT("SM_FF_RampDownCorner_Seamless"), ESearchCase::IgnoreCase)
		|| MeshName.StartsWith(TEXT("SM_FF_RampUpCorner_Seamless"), ESearchCase::IgnoreCase);

	switch (PredId)
	{
	case ECustomizerArchMeshPredId::TimberFoundation:
		return !MeshName.Contains(TEXT("Glass"), ESearchCase::IgnoreCase)
			&& (bIsSeamlessRamp
				|| (!MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
					&& (MeshName.Contains(TEXT("SM_Foundation"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("SM_Ramp"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("SM_Corner"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("SM_QuarterPipe"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("SM_Stair"), ESearchCase::IgnoreCase))));

	case ECustomizerArchMeshPredId::DressedStoneFoundation:
		return !MeshName.Contains(TEXT("Glass"), ESearchCase::IgnoreCase)
			&& (bIsSeamlessRamp
				|| MeshName.StartsWith(TEXT("SM_FF_Foundation_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_HalfFoundation_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_QuarterPipeOutCorner_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_QuarterPipeInCorner_Seamless"), ESearchCase::IgnoreCase)
				|| (!MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
					&& (MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("QuarterPipe"), ESearchCase::IgnoreCase))));

	case ECustomizerArchMeshPredId::BasaltCobbleFoundation:
	case ECustomizerArchMeshPredId::BurnishedMarbleFoundation:
		return !MeshName.Contains(TEXT("Glass"), ESearchCase::IgnoreCase)
			&& (bIsSeamlessRamp
				|| MeshName.StartsWith(TEXT("SM_FF_Foundation_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_HalfFoundation_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_QuarterPipeOutCorner_Seamless"), ESearchCase::IgnoreCase)
				|| MeshName.StartsWith(TEXT("SM_FF_QuarterPipeInCorner_Seamless"), ESearchCase::IgnoreCase)
				|| (!MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
					&& (MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("QuarterPipe"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Foundation"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Ramp"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Stair"), ESearchCase::IgnoreCase))));

	case ECustomizerArchMeshPredId::RivetedIronFoundation:
		return !MeshName.Contains(TEXT("Glass"), ESearchCase::IgnoreCase)
			&& (bIsSeamlessRamp
				|| (!MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
					&& (MeshName.Contains(TEXT("Ficsit"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Grip"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("QuarterPipe"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Foundation"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Ramp"), ESearchCase::IgnoreCase)
						|| MeshName.Contains(TEXT("Stair"), ESearchCase::IgnoreCase))));

	case ECustomizerArchMeshPredId::TimberWall:
		return !bIsCustomOrInset
			&& MeshName.StartsWith(TEXT("SM_WallSet_Orange"), ESearchCase::IgnoreCase);

	case ECustomizerArchMeshPredId::DressedStoneWall:
		return !bIsCustomOrInset
			&& (MeshName.StartsWith(TEXT("SM_WallSet"), ESearchCase::IgnoreCase))
			&& MeshName.Contains(TEXT("Concrete"), ESearchCase::IgnoreCase)
			&& !MeshName.Equals(TEXT("SM_WallSetConcrete_8x1_01"), ESearchCase::IgnoreCase);

	case ECustomizerArchMeshPredId::IronBastionWall:
		return !bIsCustomOrInset
			&& !MeshName.Contains(TEXT("Glass"), ESearchCase::IgnoreCase)
			&& (MeshName.Contains(TEXT("WallSet_Steel"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("SteelWall"), ESearchCase::IgnoreCase)
				|| MeshName.Contains(TEXT("Wall_Steel"), ESearchCase::IgnoreCase));

	case ECustomizerArchMeshPredId::PatinaCopperRoof:
		return !MeshName.Contains(TEXT("SM_FF_"), ESearchCase::IgnoreCase)
			&& MeshName.StartsWith(TEXT("SM_Roof_Steel"), ESearchCase::IgnoreCase);
	}
	return false;
}

bool FFantisVisualPatcher::ApplyCustomizerArchitecturalMaterialOverrides()
{
	int32 TotalPatchedStaticMeshes = 0;
	int32 TotalPatchedLightweightEntries = 0;
	bool bAnyPatched = false;

	for (const FCustomizerArchMaterialSetSpec& Spec : kCustomizerArchMaterialSets)
	{
		int32 SetSM = 0;
		int32 SetLW = 0;
		const bool bSetOk = ApplyMaterialSetOverride(
			Spec.MaterialAssetPath,
			MakeArrayView(Spec.MeshPaths, Spec.MeshCount),
			MakeArrayView(Spec.BuildClassPaths, Spec.BuildClassCount),
			[PredId = Spec.PredId](const FString& MeshName) -> bool
			{
				return MatchesCustomizerArchMeshPredicate(PredId, MeshName);
			},
			Spec.LogLabel,
			SetSM,
			SetLW,
			Spec.bPatchStaticMeshSlot0);

		TotalPatchedStaticMeshes += SetSM;
		TotalPatchedLightweightEntries += SetLW;
		bAnyPatched |= bSetOk;

		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisVisualPatcher[%s]: PatchedStaticMeshes=%d, PatchedLightweightOrTemplateEntries=%d (Slot0=%s)."),
			Spec.LogLabel, SetSM, SetLW, Spec.bPatchStaticMeshSlot0 ? TEXT("true") : TEXT("false"));
	}

	// Preserve anti-stretched per-height Material Instances on triangular Timber & Dressed Stone ramp walls.
	static const FRampWallMatBinding TimberRampWallBindings[] = {
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x1.Build_Wall_Orange_Tris_8x1_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp1m.MI_FF_TimberWall_Ramp1m"), false },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x1.Build_Wall_Orange_FlipTris_8x1_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp1m.MI_FF_TimberWall_Ramp1m"), false },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x2.Build_Wall_Orange_Tris_8x2_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp2m.MI_FF_TimberWall_Ramp2m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x2.Build_Wall_Orange_FlipTris_8x2_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp2m.MI_FF_TimberWall_Ramp2m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x4.Build_Wall_Orange_Tris_8x4_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp4m.MI_FF_TimberWall_Ramp4m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x4.Build_Wall_Orange_FlipTris_8x4_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp4m.MI_FF_TimberWall_Ramp4m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Tris_8x8.Build_Wall_Orange_Tris_8x8_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp8m.MI_FF_TimberWall_Ramp8m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_FlipTris_8x8.Build_Wall_Orange_FlipTris_8x8_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_TimberWall_Ramp8m.MI_FF_TimberWall_Ramp8m"), true },
	};
	TotalPatchedLightweightEntries += ApplyRampWallMaterialOverrides(MakeArrayView(TimberRampWallBindings), TEXT("TimberRampWalls"));

	static const FRampWallMatBinding StoneRampWallBindings[] = {
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x1.Build_Wall_Concrete_Tris_8x1_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp1m.MI_FF_DressedStoneWall_Ramp1m"), false },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x1.Build_Wall_Concrete_FlipTris_8x1_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp1m.MI_FF_DressedStoneWall_Ramp1m"), false },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x2.Build_Wall_Concrete_Tris_8x2_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp2m.MI_FF_DressedStoneWall_Ramp2m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x2.Build_Wall_Concrete_FlipTris_8x2_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp2m.MI_FF_DressedStoneWall_Ramp2m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x4.Build_Wall_Concrete_Tris_8x4_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp4m.MI_FF_DressedStoneWall_Ramp4m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x4.Build_Wall_Concrete_FlipTris_8x4_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp4m.MI_FF_DressedStoneWall_Ramp4m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x8.Build_Wall_Concrete_Tris_8x8_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp8m.MI_FF_DressedStoneWall_Ramp8m"), true },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_FlipTris_8x8.Build_Wall_Concrete_FlipTris_8x8_C"),
		  TEXT("/FantisFactory/Materials/MI_FF_DressedStoneWall_Ramp8m.MI_FF_DressedStoneWall_Ramp8m"), true },
	};
	TotalPatchedLightweightEntries += ApplyRampWallMaterialOverrides(MakeArrayView(StoneRampWallBindings), TEXT("DressedStoneRampWalls"));

	struct FCustomizerDescIconRule
	{
		const TCHAR* DescPath;
		const TCHAR* SmallIconPath;
		const TCHAR* BigIconPath;
		const TCHAR* Label;
	};

	static const TCHAR* kIconTimberFound256 = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_256.T_Icon_TimberFoundation_256");
	static const TCHAR* kIconTimberFound512 = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberFoundation_512.T_Icon_TimberFoundation_512");
	static const TCHAR* kIconTimberWall256 = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_256.T_Icon_TimberWall_256");
	static const TCHAR* kIconTimberWall512 = TEXT("/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberWall_512.T_Icon_TimberWall_512");
	static const TCHAR* kIconStoneFound256 = TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_256.T_Icon_DressedStoneFoundation_256");
	static const TCHAR* kIconStoneFound512 = TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation_512.T_Icon_DressedStoneFoundation_512");
	static const TCHAR* kIconStoneWall256 = TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_256.T_Icon_DressedStoneWall_256");
	static const TCHAR* kIconStoneWall512 = TEXT("/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall_512.T_Icon_DressedStoneWall_512");
	static const TCHAR* kIconCobbleFound256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_256.T_Icon_CobbleFoundation_256");
	static const TCHAR* kIconCobbleFound512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation_512.T_Icon_CobbleFoundation_512");
	static const TCHAR* kIconIronDeck256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_256.T_Icon_IronDeckFoundation_256");
	static const TCHAR* kIconIronDeck512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation_512.T_Icon_IronDeckFoundation_512");
	static const TCHAR* kIconMarble256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_256.T_Icon_MarbleFoundation_256");
	static const TCHAR* kIconMarble512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation_512.T_Icon_MarbleFoundation_512");
	static const TCHAR* kIconSkylight256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SkylightFoundation_256.T_Icon_SkylightFoundation_256");
	static const TCHAR* kIconSkylight512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_SkylightFoundation_512.T_Icon_SkylightFoundation_512");
	static const TCHAR* kIconIronWall256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_256.T_Icon_IronBastionWall_256");
	static const TCHAR* kIconIronWall512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall_512.T_Icon_IronBastionWall_512");
	static const TCHAR* kIconCasement256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Timber_01_256.T_Icon_Window_Timber_01_256");
	static const TCHAR* kIconCasement512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Timber_01_512.T_Icon_Window_Timber_01_512");
	static const TCHAR* kIconCopperRoof256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_256.T_Icon_CopperRoof_256");
	static const TCHAR* kIconCopperRoof512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof_512.T_Icon_CopperRoof_512");
	static const TCHAR* kIconConservatoryRoof256 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_256.T_Icon_ConservatoryRoof_2m_256");
	static const TCHAR* kIconConservatoryRoof512 = TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof_2m_512.T_Icon_ConservatoryRoof_2m_512");

	static const FCustomizerDescIconRule kCustomizerDescIcons[] = {
		// MaterialDesc_* architectural palette entries
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Default.MaterialDesc_Foundation_Default_C"), kIconTimberFound256, kIconTimberFound512, TEXT("MaterialDesc_Foundation_Default") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Concrete.MaterialDesc_Foundation_Concrete_C"), kIconStoneFound256, kIconStoneFound512, TEXT("MaterialDesc_Foundation_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Asphalt.MaterialDesc_Foundation_Asphalt_C"), kIconCobbleFound256, kIconCobbleFound512, TEXT("MaterialDesc_Foundation_Asphalt") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_GripMetal.MaterialDesc_Foundation_GripMetal_C"), kIconIronDeck256, kIconIronDeck512, TEXT("MaterialDesc_Foundation_GripMetal") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_PolishedConcrete.MaterialDesc_Foundation_PolishedConcrete_C"), kIconMarble256, kIconMarble512, TEXT("MaterialDesc_Foundation_PolishedConcrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Foundation_Glass.MaterialDesc_Foundation_Glass_C"), kIconSkylight256, kIconSkylight512, TEXT("MaterialDesc_Foundation_Glass") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Orange.MaterialDesc_Wall_Orange_C"), kIconTimberWall256, kIconTimberWall512, TEXT("MaterialDesc_Wall_Orange") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Concrete.MaterialDesc_Wall_Concrete_C"), kIconStoneWall256, kIconStoneWall512, TEXT("MaterialDesc_Wall_Concrete") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Steel.MaterialDesc_Wall_Steel_C"), kIconIronWall256, kIconIronWall512, TEXT("MaterialDesc_Wall_Steel") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Wall_Glass.MaterialDesc_Wall_Glass_C"), kIconCasement256, kIconCasement512, TEXT("MaterialDesc_Wall_Glass") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Ficsit.MaterialDesc_Roof_Ficsit_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_256.T_Icon_TimberRoof_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m_512.T_Icon_TimberRoof_2m_512"),
		  TEXT("MaterialDesc_Roof_Ficsit") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Tar.MaterialDesc_Roof_Tar_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_256.T_Icon_ThatchRoof_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m_512.T_Icon_ThatchRoof_2m_512"),
		  TEXT("MaterialDesc_Roof_Tar") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Metal.MaterialDesc_Roof_Metal_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("MaterialDesc_Roof_Metal") },
		{ TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Materials/MaterialDesc_Roof_Glass.MaterialDesc_Roof_Glass_C"), kIconConservatoryRoof256, kIconConservatoryRoof512, TEXT("MaterialDesc_Roof_Glass") },

		// Foundation & ramp buildable descriptors (distinct 1m / 2m / 4m height proportions)
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x1_01.Desc_Foundation_8x1_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_1m_256.T_Icon_Timber_Foundation_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_1m_512.T_Icon_Timber_Foundation_1m_512"),
		  TEXT("TimberFoundation_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x2_01.Desc_Foundation_8x2_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_2m_256.T_Icon_Timber_Foundation_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_2m_512.T_Icon_Timber_Foundation_2m_512"),
		  TEXT("TimberFoundation_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/Desc_Foundation_8x4_01.Desc_Foundation_8x4_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_4m_256.T_Icon_Timber_Foundation_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Foundation_4m_512.T_Icon_Timber_Foundation_4m_512"),
		  TEXT("TimberFoundation_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x1_01.Desc_Ramp_8x1_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_1m_256.T_Icon_Timber_Ramp_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_1m_512.T_Icon_Timber_Ramp_1m_512"),
		  TEXT("TimberRamp_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x2_01.Desc_Ramp_8x2_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_2m_256.T_Icon_Timber_Ramp_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_2m_512.T_Icon_Timber_Ramp_2m_512"),
		  TEXT("TimberRamp_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Ramp/Desc_Ramp_8x4_01.Desc_Ramp_8x4_01_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_4m_256.T_Icon_Timber_Ramp_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Ramp_4m_512.T_Icon_Timber_Ramp_4m_512"),
		  TEXT("TimberRamp_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x1.Desc_Foundation_Concrete_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_1m_256.T_Icon_Stone_Foundation_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_1m_512.T_Icon_Stone_Foundation_1m_512"),
		  TEXT("DressedStoneFoundation_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x2.Desc_Foundation_Concrete_8x2_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_2m_256.T_Icon_Stone_Foundation_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_2m_512.T_Icon_Stone_Foundation_2m_512"),
		  TEXT("DressedStoneFoundation_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Desc_Foundation_Concrete_8x4.Desc_Foundation_Concrete_8x4_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_4m_256.T_Icon_Stone_Foundation_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Foundation_4m_512.T_Icon_Stone_Foundation_4m_512"),
		  TEXT("DressedStoneFoundation_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Desc_Foundation_Asphalt_8x1.Desc_Foundation_Asphalt_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_1m_256.T_Icon_Cobble_Foundation_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_1m_512.T_Icon_Cobble_Foundation_1m_512"),
		  TEXT("BasaltCobbleFoundation_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Desc_Foundation_Asphalt_8x2.Desc_Foundation_Asphalt_8x2_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_2m_256.T_Icon_Cobble_Foundation_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_2m_512.T_Icon_Cobble_Foundation_2m_512"),
		  TEXT("BasaltCobbleFoundation_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/AsphaltSet/Desc_Foundation_Asphalt_8x4.Desc_Foundation_Asphalt_8x4_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_4m_256.T_Icon_Cobble_Foundation_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Cobble_Foundation_4m_512.T_Icon_Cobble_Foundation_4m_512"),
		  TEXT("BasaltCobbleFoundation_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Desc_Foundation_Metal_8x1.Desc_Foundation_Metal_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_1m_256.T_Icon_Iron_Foundation_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_1m_512.T_Icon_Iron_Foundation_1m_512"),
		  TEXT("RivetedIronFoundation_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Desc_Foundation_Metal_8x2.Desc_Foundation_Metal_8x2_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_2m_256.T_Icon_Iron_Foundation_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_2m_512.T_Icon_Iron_Foundation_2m_512"),
		  TEXT("RivetedIronFoundation_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/GripMetal/Desc_Foundation_Metal_8x4.Desc_Foundation_Metal_8x4_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_4m_256.T_Icon_Iron_Foundation_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Foundation_4m_512.T_Icon_Iron_Foundation_4m_512"),
		  TEXT("RivetedIronFoundation_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Desc_Foundation_ConcretePolished_8x1.Desc_Foundation_ConcretePolished_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_1m_256.T_Icon_Marble_Foundation_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_1m_512.T_Icon_Marble_Foundation_1m_512"),
		  TEXT("MarbleFoundation_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Foundation_ConcretePolished_8x2.Foundation_ConcretePolished_8x2_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_2m_256.T_Icon_Marble_Foundation_2m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_2m_512.T_Icon_Marble_Foundation_2m_512"),
		  TEXT("MarbleFoundation_8x2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Foundation/PolishedConcreteSet/Foundation_ConcretePolished_8x4.Foundation_ConcretePolished_8x4_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_4m_256.T_Icon_Marble_Foundation_4m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Marble_Foundation_4m_512.T_Icon_Marble_Foundation_4m_512"),
		  TEXT("MarbleFoundation_8x4") },

		// Wall buildable descriptors
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_8x4_01.Desc_Wall_8x4_01_C"), kIconTimberWall256, kIconTimberWall512, TEXT("TimberWall_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Desc_Wall_Orange_8x1.Desc_Wall_Orange_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Wall_1m_256.T_Icon_Timber_Wall_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Wall_1m_512.T_Icon_Timber_Wall_1m_512"),
		  TEXT("TimberWall_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x1.Desc_Wall_Concrete_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Wall_1m_256.T_Icon_Stone_Wall_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_Wall_1m_512.T_Icon_Stone_Wall_1m_512"),
		  TEXT("DressedStoneWall_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Desc_Wall_Concrete_8x4.Desc_Wall_Concrete_8x4_C"), kIconStoneWall256, kIconStoneWall512, TEXT("DressedStoneWall_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_8x4_02.Desc_Wall_8x4_02_C"), kIconIronWall256, kIconIronWall512, TEXT("IronBastionWall_8x4") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/SteelWallSet/Desc_SteelWall_8x1.Desc_SteelWall_8x1_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Wall_1m_256.T_Icon_Iron_Wall_1m_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_Wall_1m_512.T_Icon_Iron_Wall_1m_512"),
		  TEXT("IronBastionWall_8x1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Wall/Desc_Wall_Window_8x4_03_Steel.Desc_Wall_Window_8x4_03_Steel_C"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Iron_02_256.T_Icon_Window_Iron_02_256"),
		  TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Iron_02_512.T_Icon_Window_Iron_02_512"),
		  TEXT("SteelWindow03Legacy") },

		// Patina Copper roof buildable descriptors
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_A_01.Desc_Roof_A_01_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_01") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_A_02.Desc_Roof_A_02_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_02") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_A_03.Desc_Roof_A_03_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_03") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_A_04.Desc_Roof_A_04_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_04") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_InCorner_01.Desc_Roof_Metal_InCorner_01_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_In1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_InCorner_02.Desc_Roof_Metal_InCorner_02_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_In2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_InCorner_03.Desc_Roof_Metal_InCorner_03_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_In3") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_OutCorner_01.Desc_Roof_Metal_OutCorner_01_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_Out1") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_OutCorner_02.Desc_Roof_Metal_OutCorner_02_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_Out2") },
		{ TEXT("/Game/FactoryGame/Buildable/Building/Roof/Desc_Roof_Metal_OutCorner_03.Desc_Roof_Metal_OutCorner_03_C"), kIconCopperRoof256, kIconCopperRoof512, TEXT("CopperRoof_Out3") },
	};

	int32 IconsPatched = 0;
	for (const FCustomizerDescIconRule& Rule : kCustomizerDescIcons)
	{
		if (ApplyDescriptorIconsByPath(Rule.DescPath, FString(Rule.SmallIconPath), FString(Rule.BigIconPath), Rule.Label))
		{
			++IconsPatched;
		}
	}
	int32 VariantIconsPatched = 0;
#if !UE_SERVER
	for (const FArchVariantDescIconRule& Rule : kFantisArchVariantDescIcons)
	{
		if (ApplyDescriptorIconsByPath(Rule.DescPath, FString(Rule.SmallIconPath), FString(Rule.BigIconPath), Rule.Label))
		{
			++VariantIconsPatched;
		}
	}
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[CustomizerArchMaterials]: PatchedStaticMeshes=%d, PatchedLWOrTemplates=%d, IconsPatched=%d, ArchVariantIconsPatched=%d."),
		TotalPatchedStaticMeshes, TotalPatchedLightweightEntries, IconsPatched, VariantIconsPatched);

	return bAnyPatched || IconsPatched > 0 || VariantIconsPatched > 0;
}

bool FFantisVisualPatcher::ApplyRoofVanillaMeshFallbackMaterials()
{
	auto PatchMeshArray = [](const TCHAR* CustomMatPath, TArrayView<const TCHAR* const> MeshPaths, const TCHAR* LogLabel) -> int32
	{
		UMaterialInterface* CustomMat = LoadObject<UMaterialInterface>(nullptr, CustomMatPath);
		if (!IsValid(CustomMat))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load material '%s'."), LogLabel, CustomMatPath);
			return 0;
		}
		FFantisFactoryModule::KeepAssetAlive(CustomMat);

		int32 Patched = 0;
		for (const TCHAR* MeshPath : MeshPaths)
		{
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, MeshPath);
			if (!IsValid(Mesh))
			{
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(Mesh);
			TArray<FStaticMaterial>& StaticMats = Mesh->GetStaticMaterials();
			if (StaticMats.Num() > 0 && StaticMats[0].MaterialInterface != CustomMat)
			{
				StaticMats[0].MaterialInterface = CustomMat;
				++Patched;
			}
		}
		return Patched;
	};

	static const TCHAR* TarRoofMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_01.SM_Roof_Tar_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_02.SM_Roof_Tar_02"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_03.SM_Roof_Tar_03"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_04.SM_Roof_Tar_04"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_02_Inwards_01.SM_Roof_Tar_02_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_03_Inwards_01.SM_Roof_Tar_03_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_04_Inwards_01.SM_Roof_Tar_04_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_02_Outwards_01.SM_Roof_Tar_02_Outwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_03_Outwards_01.SM_Roof_Tar_03_Outwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Tar_04_Outwards_01.SM_Roof_Tar_04_Outwards_01"),
	};
	static const TCHAR* OrangeRoofMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_01.SM_Roof_Orange_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_02.SM_Roof_Orange_02"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_03.SM_Roof_Orange_03"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_04.SM_Roof_Orange_04"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_02_Inwards_01.SM_Roof_Orange_02_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_03_Inwards_01.SM_Roof_Orange_03_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_04_Inwards_01.SM_Roof_Orange_04_Inwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_02_Outwards_01.SM_Roof_Orange_02_Outwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_03_Outwards_01.SM_Roof_Orange_03_Outwards_01"),
		TEXT("/Game/FactoryGame/Buildable/Building/Roof/Mesh/SM_Roof_Orange_04_Outwards_01.SM_Roof_Orange_04_Outwards_01"),
	};

	static const TCHAR* FluidNozzleMeshPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Mesh/SK_TruckStation_Fluid_nozzle.SK_TruckStation_Fluid_nozzle"),
	};

	const int32 TarPatched = PatchMeshArray(
		TEXT("/FantisFactory/Materials/M_FF_ThatchedStraw.M_FF_ThatchedStraw"),
		MakeArrayView(TarRoofMeshPaths),
		TEXT("TarRoofFallback"));
	const int32 OrangePatched = PatchMeshArray(
		TEXT("/FantisFactory/Materials/M_FF_SlateShingles.M_FF_SlateShingles"),
		MakeArrayView(OrangeRoofMeshPaths),
		TEXT("OrangeRoofFallback"));
	const int32 FluidNozzlePatched = PatchMeshArray(
		TEXT("/FantisFactory/Materials/M_FF_Brass.M_FF_Brass"),
		MakeArrayView(FluidNozzleMeshPaths),
		TEXT("FluidCoachNozzle"));

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[RoofVanillaFallback]: Patched TarRoofMeshes=%d, OrangeRoofMeshes=%d, FluidNozzle=%d."),
		TarPatched, OrangePatched, FluidNozzlePatched);
	return TarPatched > 0 || OrangePatched > 0 || FluidNozzlePatched > 0;
}
#endif

bool FFantisVisualPatcher::ApplySpirePhaseVisualCaches()
{
	UStaticMesh* Phase1Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireOfAscension_Phase1.SM_FF_SpireOfAscension_Phase1"),
		GCachedSpirePhase1Mesh,
		TEXT("SpirePhase1"));
	UStaticMesh* Phase2Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier02/Meshes/SM_FF_SpireOfAscension_Phase2.SM_FF_SpireOfAscension_Phase2"),
		GCachedSpirePhase2Mesh,
		TEXT("SpirePhase2"));
	UStaticMesh* Phase3Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireOfAscension_Phase3.SM_FF_SpireOfAscension_Phase3"),
		GCachedSpirePhase3Mesh,
		TEXT("SpirePhase3"));
	UStaticMesh* Phase4Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier08/Meshes/SM_FF_SpireOfAscension_Phase4.SM_FF_SpireOfAscension_Phase4"),
		GCachedSpirePhase4Mesh,
		TEXT("SpirePhase4"));
	UStaticMesh* Phase5Mesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SpireOfAscension_Phase5.SM_FF_SpireOfAscension_Phase5"),
		GCachedSpirePhase5Mesh,
		TEXT("SpirePhase5"));
	LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_SpireBlueprintTable.SM_FF_SpireBlueprintTable"),
		GCachedSpireBlueprintTableMesh,
		TEXT("SpireBlueprintTable"));

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP2_AstrolabeRing.SM_FF_SpireP2_AstrolabeRing"),
			GCachedSpireP2AstrolabeMesh,
			TEXT("SpireP2AstrolabeRing"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_FloatingButtresses.SM_FF_SpireP3_FloatingButtresses"),
			GCachedSpireP3ButtressesMesh,
			TEXT("SpireP3FloatingButtresses"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_AstrolabeOuter.SM_FF_SpireP3_AstrolabeOuter"),
			GCachedSpireP3AstrolabeOuterMesh,
			TEXT("SpireP3AstrolabeOuter"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_AstrolabeInner.SM_FF_SpireP3_AstrolabeInner"),
			GCachedSpireP3AstrolabeInnerMesh,
			TEXT("SpireP3AstrolabeInner"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_SpireP3_ArcaneBeacons.SM_FF_SpireP3_ArcaneBeacons"),
			GCachedSpireP3BeaconsMesh,
			TEXT("SpireP3ArcaneBeacons"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_SpireP4_FloatingIslands.SM_FF_SpireP4_FloatingIslands"),
			GCachedSpireP4FloatingIslandsMesh,
			TEXT("SpireP4FloatingIslands"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_SpireP4_ConstellationHalo.SM_FF_SpireP4_ConstellationHalo"),
			GCachedSpireP4ConstellationHaloMesh,
			TEXT("SpireP4ConstellationHalo"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SpireP5_FloatingSanctuaries.SM_FF_SpireP5_FloatingSanctuaries"),
			GCachedSpireP5FloatingSanctuariesMesh,
			TEXT("SpireP5FloatingSanctuaries"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SpireP5_CelestialCrown.SM_FF_SpireP5_CelestialCrown"),
			GCachedSpireP5CelestialCrownMesh,
			TEXT("SpireP5CelestialCrown"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SpireP5_AuroraRibbons.SM_FF_SpireP5_AuroraRibbons"),
			GCachedSpireP5AuroraRibbonsMesh,
			TEXT("SpireP5AuroraRibbons"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_WaterWheelPump_Wheel.SM_FF_WaterWheelPump_Wheel"),
			GCachedWaterWheelPumpWheelMesh,
			TEXT("WaterWheelPumpWheel"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_ClockworkGrandAssembler_Cams.SM_FF_ClockworkGrandAssembler_Cams"),
			GCachedGrandAssemblerCamsMesh,
			TEXT("GrandAssemblerCams"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_DeepCoreDrill_Bit.SM_FF_DeepCoreDrill_Bit"),
			GCachedDeepCoreDrillBitMesh,
			TEXT("DeepCoreDrillBit"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier04/Meshes/SM_FF_AetherCapacitor_Rotor.SM_FF_AetherCapacitor_Rotor"),
			GCachedAetherCapacitorRotorMesh,
			TEXT("AetherCapacitorRotor"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_AstralScryingSpire_Crown.SM_FF_AstralScryingSpire_Crown"),
			GCachedScryingSpireCrownMesh,
			TEXT("ScryingSpireCrown"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/MAM/Meshes/SM_FF_AstralPowerAugmenter_Core.SM_FF_AstralPowerAugmenter_Core"),
			GCachedPowerAugmenterCoreMesh,
			TEXT("PowerAugmenterCore"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier07/Meshes/SM_FF_AlchemicalCalcinator_Agitator.SM_FF_AlchemicalCalcinator_Agitator"),
			GCachedCalcinatorAgitatorMesh,
			TEXT("CalcinatorAgitator"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_ManaCoreReactor_Ring.SM_FF_ManaCoreReactor_Ring"),
			GCachedManaCoreReactorRingMesh,
			TEXT("ManaCoreReactorRing"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunedDeepBoreMk3_Bit.SM_FF_RunedDeepBoreMk3_Bit"),
			GCachedDeepBoreMk3BitMesh,
			TEXT("DeepBoreMk3Bit"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_RunicResonanceMonolith_Ring.SM_FF_RunicResonanceMonolith_Ring"),
			GCachedMonolithRingMesh,
			TEXT("MonolithRing"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_Monolith_LightningArc.SM_FF_Monolith_LightningArc"),
			GCachedMonolithLightningArcMesh,
			TEXT("MonolithLightningArc"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_CometTrail.SM_FF_Spell_CometTrail"),
			GCachedSpellCometTrailMesh,
			TEXT("SpellCometTrail"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_RuneHalo.SM_FF_Spell_RuneHalo"),
			GCachedSpellRuneHaloMesh,
			TEXT("SpellRuneHalo"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_CelestialAltar_Astrolabe.SM_FF_CelestialAltar_Astrolabe"),
			GCachedCelestialAltarAstrolabeMesh,
			TEXT("CelestialAltarAstrolabe"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SingularityForge_NebulaCore.SM_FF_SingularityForge_NebulaCore"),
			GCachedSingularityForgeNebulaCoreMesh,
			TEXT("SingularityForgeNebulaCore"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SingularityForge_Rings.SM_FF_SingularityForge_Rings"),
			GCachedSingularityForgeRingsMesh,
			TEXT("SingularityForgeRings"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_AstralGate_Halo.SM_FF_AstralGate_Halo"),
			GCachedAstralGateHaloMesh,
			TEXT("AstralGateHalo"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier08/Meshes/SM_FF_LeyWellResonator_Plunger.SM_FF_LeyWellResonator_Plunger"),
			GCachedLeyWellResonatorPlungerMesh,
			TEXT("LeyWellResonatorPlunger"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_LeyLineExtractor_Beam.SM_FF_LeyLineExtractor_Beam"),
			GCachedLeyLineExtractorBeamMesh,
			TEXT("LeyLineExtractorBeam"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_LeyLineExtractor_Rod.SM_FF_LeyLineExtractor_Rod"),
			GCachedLeyLineExtractorRodMesh,
			TEXT("LeyLineExtractorRod"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_LeyLineExtractor_Pitman.SM_FF_LeyLineExtractor_Pitman"),
			GCachedLeyLineExtractorPitmanMesh,
			TEXT("LeyLineExtractorPitman"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_LeyLineExtractor_Flywheels.SM_FF_LeyLineExtractor_Flywheels"),
			GCachedLeyLineExtractorFlywheelsMesh,
			TEXT("LeyLineExtractorFlywheels"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AlchemicalBottler_Carousel.SM_FF_AlchemicalBottler_Carousel"),
			GCachedAlchemicalBottlerCarouselMesh,
			TEXT("AlchemicalBottlerCarousel"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_AetherCombustionEngine_Flywheels.SM_FF_AetherCombustionEngine_Flywheels"),
			GCachedAetherCombustionEngineFlywheelsMesh,
			TEXT("AetherCombustionEngineFlywheels"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier05/Meshes/SM_FF_GeothermalVentTap_Flywheels.SM_FF_GeothermalVentTap_Flywheels"),
			GCachedGeothermalVentTapFlywheelsMesh,
			TEXT("GeothermalVentTapFlywheels"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier03/Meshes/SM_FF_BrassFoundry_Bellows.SM_FF_BrassFoundry_Bellows"),
			GCachedBrassFoundryBellowsMesh,
			TEXT("BrassFoundryBellows"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason_TopWheel.SM_FF_CobbleGearMason_TopWheel"),
			GCachedCobbleGearMasonTopWheelMesh,
			TEXT("CobbleGearMasonTopWheel"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason_Flywheel.SM_FF_CobbleGearMason_Flywheel"),
			GCachedCobbleGearMasonFlywheelMesh,
			TEXT("CobbleGearMasonFlywheel"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason_GearBig.SM_FF_CobbleGearMason_GearBig"),
			GCachedCobbleGearMasonGearBigMesh,
			TEXT("CobbleGearMasonGearBig"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier02/Meshes/SM_FF_CobbleGearMason_PressRam.SM_FF_CobbleGearMason_PressRam"),
			GCachedCobbleGearMasonPressRamMesh,
			TEXT("CobbleGearMasonPressRam"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSawmill_Flywheel.SM_FF_TimberSawmill_Flywheel"),
			GCachedTimberSawmillFlywheelMesh,
			TEXT("TimberSawmillFlywheel"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberSawmill_PressRam.SM_FF_TimberSawmill_PressRam"),
			GCachedTimberSawmillPressRamMesh,
			TEXT("TimberSawmillPressRam"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_TimberAuger_Mk1_Bit.SM_FF_TimberAuger_Mk1_Bit"),
			GCachedTimberAugerMk1BitMesh,
			TEXT("TimberAugerMk1Bit"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery_Bellows.SM_FF_StoneBloomery_Bellows"),
			GCachedStoneBloomeryBellowsMesh,
			TEXT("StoneBloomeryBellows"));

		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage0_Seed.SM_FF_SkyRune_Stage0_Seed"),
			GCachedSkyRuneStage0SeedMesh,
			TEXT("SkyRuneStage0Seed"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage1_Hexagram.SM_FF_SkyRune_Stage1_Hexagram"),
			GCachedSkyRuneStage1HexagramMesh,
			TEXT("SkyRuneStage1Hexagram"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage2_Astrolabe.SM_FF_SkyRune_Stage2_Astrolabe"),
			GCachedSkyRuneStage2AstrolabeMesh,
			TEXT("SkyRuneStage2Astrolabe"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage3_StarWeb.SM_FF_SkyRune_Stage3_StarWeb"),
			GCachedSkyRuneStage3StarWebMesh,
			TEXT("SkyRuneStage3StarWeb"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage4_GyroRings.SM_FF_SkyRune_Stage4_GyroRings"),
			GCachedSkyRuneStage4GyroRingsMesh,
			TEXT("SkyRuneStage4GyroRings"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage4_Vortex.SM_FF_SkyRune_Stage4_Vortex"),
			GCachedSkyRuneStage4VortexMesh,
			TEXT("SkyRuneStage4Vortex"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_Stage5_Crown.SM_FF_SkyRune_Stage5_Crown"),
			GCachedSkyRuneStage5CrownMesh,
			TEXT("SkyRuneStage5Crown"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyRune_ImpactFlare.SM_FF_SkyRune_ImpactFlare"),
			GCachedSkyRuneImpactFlareMesh,
			TEXT("SkyRuneImpactFlare"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyPortal_ArchCrown.SM_FF_SkyPortal_ArchCrown"),
			GCachedSkyPortalArchCrownMesh,
			TEXT("SkyPortalArchCrown"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyPortal_EventHorizon.SM_FF_SkyPortal_EventHorizon"),
			GCachedSkyPortalEventHorizonMesh,
			TEXT("SkyPortalEventHorizon"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_SkyPortal_Starburst.SM_FF_SkyPortal_Starburst"),
			GCachedSkyPortalStarburstMesh,
			TEXT("SkyPortalStarburst"));

		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_GroundRune.SM_FF_Bifrost_GroundRune"),
			GCachedBifrostGroundRuneMesh,
			TEXT("BifrostGroundRune"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_Shockwave.SM_FF_Bifrost_Shockwave"),
			GCachedBifrostShockwaveMesh,
			TEXT("BifrostShockwave"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_Core.SM_FF_Bifrost_Core"),
			GCachedBifrostCoreMesh,
			TEXT("BifrostCore"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_HelixA.SM_FF_Bifrost_HelixA"),
			GCachedBifrostHelixAMesh,
			TEXT("BifrostHelixA"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_HelixB.SM_FF_Bifrost_HelixB"),
			GCachedBifrostHelixBMesh,
			TEXT("BifrostHelixB"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_Sheath.SM_FF_Bifrost_Sheath"),
			GCachedBifrostSheathMesh,
			TEXT("BifrostSheath"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_PulseRing.SM_FF_Bifrost_PulseRing"),
			GCachedBifrostPulseRingMesh,
			TEXT("BifrostPulseRing"));
		LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier09/Meshes/SM_FF_Bifrost_SparkStream.SM_FF_Bifrost_SparkStream"),
			GCachedBifrostSparkStreamMesh,
			TEXT("BifrostSparkStream"));

		auto LoadKeepVfxMat = [](const TCHAR* MatPath, TWeakObjectPtr<UMaterialInterface>& OutMat)
		{
			if (!OutMat.IsValid())
			{
				if (UMaterialInterface* LoadedMat = LoadObject<UMaterialInterface>(nullptr, MatPath))
				{
					FFantisFactoryModule::KeepAssetAlive(LoadedMat);
					OutMat = LoadedMat;
				}
			}
		};
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_CelestialStarlightGlow.MI_FF_CelestialStarlightGlow"), GCachedStarlightGlowMat);
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_SunGoldGlow.MI_FF_SunGoldGlow"), GCachedSunGoldGlowMat);
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_ArcaneCyanGlow.MI_FF_ArcaneCyanGlow"), GCachedArcaneCyanGlowMat);
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_AstralVioletGlow.MI_FF_AstralVioletGlow"), GCachedAstralVioletGlowMat);
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_EmeraldRuneGlow.MI_FF_EmeraldRuneGlow"), GCachedEmeraldRuneGlowMat);
		LoadKeepVfxMat(TEXT("/FantisFactory/Materials/MI_FF_RubyBerryGlow.MI_FF_RubyBerryGlow"), GCachedRubyBerryGlowMat);
		ApplyFluidVisualCaches();
	}
#endif

	return IsValid(Phase1Mesh) && IsValid(Phase2Mesh) && IsValid(Phase3Mesh) && IsValid(Phase4Mesh) && IsValid(Phase5Mesh);
}

bool FFantisVisualPatcher::ApplySpirePhaseVisual(AFGBuildableSpaceElevator* Elevator, const UFGGamePhase* CurrentPhase)
{
	if (!IsValid(Elevator))
	{
		return false;
	}

	if (!GCachedSpirePhase1Mesh.IsValid() || !GCachedSpirePhase2Mesh.IsValid() || !GCachedSpirePhase3Mesh.IsValid() || !GCachedSpirePhase4Mesh.IsValid() || !GCachedSpirePhase5Mesh.IsValid() || !GCachedSpireBlueprintTableMesh.IsValid())
	{
		ApplySpirePhaseVisualCaches();
	}

	bool bIsGameCompleted = false;
	if (const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(Elevator->GetWorld()))
	{
		bIsGameCompleted = GPM->GetGameIsCompleted();
	}
	const uint8 VisualPhase = FantisFactoryCore::ComputeSpireVisualPhase(
		CurrentPhase ? CurrentPhase->mLastTierOfPhase : 0,
		CurrentPhase ? CurrentPhase->mPriority : 0.0f,
		bIsGameCompleted);
	UStaticMesh* TargetMesh = GCachedSpirePhase1Mesh.Get();
	if (VisualPhase >= 5 && GCachedSpirePhase5Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase5Mesh.Get();
	}
	else if (VisualPhase >= 4 && GCachedSpirePhase4Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase4Mesh.Get();
	}
	else if (VisualPhase >= 3 && GCachedSpirePhase3Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase3Mesh.Get();
	}
	else if (VisualPhase >= 2 && GCachedSpirePhase2Mesh.IsValid())
	{
		TargetMesh = GCachedSpirePhase2Mesh.Get();
	}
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
		if (SMC->GetName().StartsWith(TEXT("FF_SpireAnim_"), ESearchCase::IgnoreCase)
			|| SMC->GetName().Equals(TEXT("FF_SpireBlueprintTable"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		const UStaticMesh* CurMesh = SMC->GetStaticMesh();
		const FString CurName = CurMesh ? CurMesh->GetName() : FString();
		if (CurMesh == TargetMesh)
		{
			if (!IsRunningDedicatedServer())
			{
				SMC->EmptyOverrideMaterials();
			}
			continue;
		}
		if (CurName.Equals(TEXT("SpaceElevator"), ESearchCase::IgnoreCase)
			|| CurName.StartsWith(TEXT("SM_FF_SpireOfAscension_Phase"), ESearchCase::IgnoreCase))
		{
			SMC->SetStaticMesh(TargetMesh);
			if (!IsRunningDedicatedServer())
			{
				SMC->EmptyOverrideMaterials();
				SMC->MarkRenderStateDirty();
			}
			ConfigureColorProxy(SMC, false);
			bSwapped = true;
		}
	}

	// Attach the Spire Architect's Blueprint Table at the -X alcove on both client and dedicated server
	// so BlockAll + QueryAndPhysics collision remains active for [E] interact raycasts across all 5 phases.
	if (!Elevator->IsTemplate() && GCachedSpireBlueprintTableMesh.IsValid())
	{
		USceneComponent* RootComp = Elevator->GetRootComponent();
		UWorld* World = Elevator->GetWorld();
		if (IsValid(RootComp) && IsValid(World) && World->IsGameWorld())
		{
			UStaticMesh* TableMesh = GCachedSpireBlueprintTableMesh.Get();
			const FName TableCompName(TEXT("FF_SpireBlueprintTable"));
			const FVector TableRelLoc(-2035.0, 0.0, 0.0);
			UStaticMeshComponent* TableSMC = nullptr;
			for (UStaticMeshComponent* Existing : MeshComponents)
			{
				if (IsValid(Existing) && Existing->GetFName() == TableCompName)
				{
					TableSMC = Existing;
					break;
				}
			}

			if (!IsValid(TableSMC))
			{
				TableSMC = NewObject<UStaticMeshComponent>(Elevator, TableCompName, RF_Transient);
				if (IsValid(TableSMC))
				{
					TableSMC->SetMobility(RootComp->Mobility == EComponentMobility::Movable ? EComponentMobility::Movable : EComponentMobility::Stationary);
					TableSMC->SetCollisionProfileName(TEXT("BlockAll"));
					TableSMC->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
					TableSMC->SetGenerateOverlapEvents(false);
					TableSMC->SetCastShadow(true);
					TableSMC->SetComponentTickEnabled(false);
					TableSMC->SetStaticMesh(TableMesh);
					TableSMC->SetupAttachment(RootComp);
					TableSMC->SetRelativeLocationAndRotation(TableRelLoc, FRotator::ZeroRotator);
					TableSMC->SetRelativeScale3D(FVector::OneVector);
					TableSMC->RegisterComponent();
				}
			}
			else
			{
				if (TableSMC->GetStaticMesh() != TableMesh)
				{
					TableSMC->SetStaticMesh(TableMesh);
				}
				if (TableSMC->GetAttachParent() != RootComp)
				{
					TableSMC->AttachToComponent(RootComp, FAttachmentTransformRules::KeepRelativeTransform);
				}
				if (!TableSMC->GetRelativeLocation().Equals(TableRelLoc, 0.01f)
					|| !TableSMC->GetRelativeRotation().Equals(FRotator::ZeroRotator, 0.01f))
				{
					TableSMC->SetRelativeLocationAndRotation(TableRelLoc, FRotator::ZeroRotator);
				}
			}

#if !UE_SERVER
			if (IsValid(TableSMC) && !IsRunningDedicatedServer())
			{
				TableSMC->EmptyOverrideMaterials();
				TableSMC->SetVisibility(true, false);
				TableSMC->SetHiddenInGame(false, false);
				TableSMC->MarkRenderStateDirty();
			}
#endif
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		// Synchronize live animated orbital & levitating Spire sub-meshes
		if (VisualPhase <= 1)
		{
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_"));
		}
		else if (VisualPhase == 2)
		{
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P3"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P4"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P5"));
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P2Halo")),
				GCachedSpireP2AstrolabeMesh.Get(),
				FVector(0.0, 0.0, 3280.0),
				EAnimatedVisualKind::SpireP2Halo);
		}
		else if (VisualPhase == 3)
		{
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P2"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P4"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P5"));
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P3Buttresses")),
				GCachedSpireP3ButtressesMesh.Get(),
				FVector(0.0, 0.0, 3100.0),
				EAnimatedVisualKind::SpireP3Buttresses);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P3AstroOuter")),
				GCachedSpireP3AstrolabeOuterMesh.Get(),
				FVector(0.0, 0.0, 4600.0),
				EAnimatedVisualKind::SpireP3AstroOuter);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P3AstroInner")),
				GCachedSpireP3AstrolabeInnerMesh.Get(),
				FVector(0.0, 0.0, 4600.0),
				EAnimatedVisualKind::SpireP3AstroInner);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P3Beacons")),
				GCachedSpireP3BeaconsMesh.Get(),
				FVector(0.0, 0.0, 5850.0),
				EAnimatedVisualKind::SpireP3Beacons);
		}
		else if (VisualPhase == 4)
		{
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P2"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P3"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P5"));
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P4Islands")),
				GCachedSpireP4FloatingIslandsMesh.Get(),
				FVector(0.0, 0.0, 4200.0),
				EAnimatedVisualKind::SpireP4Islands);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P4Halo")),
				GCachedSpireP4ConstellationHaloMesh.Get(),
				FVector(0.0, 0.0, 6600.0),
				EAnimatedVisualKind::SpireP4Halo);
		}
		else
		{
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P2"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P3"));
			DestroyAnimatedComponentsByPrefix(Elevator, TEXT("FF_SpireAnim_P4"));
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P5Sanctuaries")),
				GCachedSpireP5FloatingSanctuariesMesh.Get(),
				FVector(0.0, 0.0, 10800.0),
				EAnimatedVisualKind::SpireP5Sanctuaries);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P5Crown")),
				GCachedSpireP5CelestialCrownMesh.Get(),
				FVector(0.0, 0.0, 14600.0),
				EAnimatedVisualKind::SpireP5Crown);
			AttachOrSyncAnimatedComponent(
				Elevator,
				FName(TEXT("FF_SpireAnim_P5Aurora")),
				GCachedSpireP5AuroraRibbonsMesh.Get(),
				FVector(0.0, 0.0, 16500.0),
				EAnimatedVisualKind::SpireP5Aurora);
		}
	}
#endif

	if (bSwapped)
	{
		const TCHAR* PhaseLabel = (VisualPhase >= 5)
			? TEXT("Phase 5 Ascendant Celestial Sanctuary & Aurora Crown")
			: ((VisualPhase == 4)
				? TEXT("Phase 4 Archmage Observatory Spire & Constellation Halo")
				: ((VisualPhase == 3)
					? TEXT("Phase 3 Clockwork Citadel & Arcane Beacons")
					: ((VisualPhase == 2) ? TEXT("Phase 2 Dark Stone Keep & Astrolabe") : TEXT("Phase 1 Scaffolding"))));
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisVisualPatcher: Updated Spire of Ascension visual to %s (mLastTierOfPhase=%d)."),
			PhaseLabel,
			CurrentPhase ? CurrentPhase->mLastTierOfPhase : -1);
	}
	return bSwapped;
}

void FFantisVisualPatcher::RefreshSpirePhaseVisuals(AFGGamePhaseManager* Manager)
{
	if (!IsValid(Manager) || !IsInGameThread())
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
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		RefreshSkyRunicCircles(World, CurrentPhase);
	}
#endif
}

#if !UE_SERVER
void FFantisVisualPatcher::PatchProjectAssemblyVisuals(AFGProjectAssembly* ProjectAssembly)
{
	if (!IsValid(ProjectAssembly) || ProjectAssembly->IsActorBeingDestroyed() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	UWorld* World = ProjectAssembly->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	if (!GCachedSkyRuneStage0SeedMesh.IsValid()
		|| !GCachedSkyPortalArchCrownMesh.IsValid()
		|| !GCachedCisternGasMat.IsValid())
	{
		ApplySpirePhaseVisualCaches();
	}
	EnsureVisualAnimTickerStarted();
	HideVanillaProjectAssemblyMeshes(ProjectAssembly);

	USceneComponent* RootComp = ProjectAssembly->GetRootComponent();
	if (!IsValid(RootComp))
	{
		return;
	}

	FFantisSkyRuneState* StatePtr = GActiveSkyRunes.FindByPredicate([ProjectAssembly](const FFantisSkyRuneState& Item)
	{
		return Item.ProjectAssembly.Get() == ProjectAssembly;
	});
	if (!StatePtr)
	{
		FFantisSkyRuneState& Added = GActiveSkyRunes.AddDefaulted_GetRef();
		Added.ProjectAssembly = ProjectAssembly;
		StatePtr = &Added;
	}

	UStaticMesh* StageMeshes[8] = {
		GCachedSkyRuneStage0SeedMesh.Get(),
		GCachedSkyRuneStage1HexagramMesh.Get(),
		GCachedSkyRuneStage2AstrolabeMesh.Get(),
		GCachedSkyRuneStage3StarWebMesh.Get(),
		GCachedSkyRuneStage4GyroRingsMesh.Get(),
		GCachedSkyRuneStage4VortexMesh.Get(),
		GCachedSkyRuneStage5CrownMesh.Get(),
		GCachedSkyRuneImpactFlareMesh.Get()
	};
	static constexpr const TCHAR* StageCompNames[8] = {
		TEXT("FF_SkyRune_Stage0_Seed"),
		TEXT("FF_SkyRune_Stage1_Hexagram"),
		TEXT("FF_SkyRune_Stage2_Astrolabe"),
		TEXT("FF_SkyRune_Stage3_StarWeb"),
		TEXT("FF_SkyRune_Stage4_GyroRings"),
		TEXT("FF_SkyRune_Stage4_Vortex"),
		TEXT("FF_SkyRune_Stage5_Crown"),
		TEXT("FF_SkyRune_ImpactFlare")
	};
	static constexpr float StageZOffsets[8] = {
		0.0f, -35000.0f, -70000.0f, -105000.0f, 50000.0f, 18000.0f, -140000.0f, -175000.0f
	};
	static constexpr int32 StageSortPriorities[8] = { 0, 0, 0, 0, 0, 12, 0, 20 };

	for (int32 SlotIdx = 0; SlotIdx < 8; ++SlotIdx)
	{
		UStaticMesh* MeshAsset = StageMeshes[SlotIdx];
		if (!IsValid(MeshAsset))
		{
			continue;
		}
		UStaticMeshComponent* Comp = StatePtr->StageComps[SlotIdx].Get();
		if (!IsValid(Comp))
		{
			Comp = SpawnFarVfxMeshComp(
				ProjectAssembly,
				RootComp,
				StageCompNames[SlotIdx],
				MeshAsset,
				StageSortPriorities[SlotIdx],
				true);
			StatePtr->StageComps[SlotIdx] = Comp;
		}
		if (!IsValid(Comp))
		{
			continue;
		}
		Comp->SetRelativeLocation(FVector(0.0, 0.0, StageZOffsets[SlotIdx]));
		Comp->SetRelativeScale3D(FVector(6350.0f));

		if (SlotIdx == 5)
		{
			UMaterialInterface* GasMat = GCachedCisternGasMat.IsValid() ? GCachedCisternGasMat.Get() : Comp->GetMaterial(0);
			if (IsValid(GasMat) && !StatePtr->VortexGasMID.IsValid())
			{
				StatePtr->VortexGasMID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, GasMat);
			}
		}
		else if (SlotIdx == 7)
		{
			UMaterialInterface* GasMat = GCachedCisternGasMat.IsValid() ? GCachedCisternGasMat.Get() : Comp->GetMaterial(0);
			UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : Comp->GetMaterial(1);
			if (IsValid(GasMat) && !StatePtr->ImpactGasMID.IsValid())
			{
				StatePtr->ImpactGasMID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, GasMat);
			}
			if (IsValid(StarMat) && !StatePtr->ImpactStarMID.IsValid())
			{
				StatePtr->ImpactStarMID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(1, StarMat);
			}
		}
		else
		{
			CaptureGlowSlotMIDs(Comp, StatePtr->RingGlowMIDs, true);
		}
	}

	auto EnsurePortalComp = [ProjectAssembly, RootComp](
		TWeakObjectPtr<UStaticMeshComponent>& CompSlot,
		const TCHAR* CompName,
		UStaticMesh* MeshAsset,
		int32 SortPrio,
		double ZOffset) -> UStaticMeshComponent*
	{
		if (!IsValid(MeshAsset))
		{
			return nullptr;
		}
		UStaticMeshComponent* Comp = CompSlot.Get();
		if (!IsValid(Comp))
		{
			Comp = SpawnFarVfxMeshComp(
				ProjectAssembly,
				RootComp,
				CompName,
				MeshAsset,
				SortPrio,
				true);
			CompSlot = Comp;
		}
		if (IsValid(Comp))
		{
			Comp->SetRelativeLocation(FVector(0.0, 0.0, ZOffset));
			Comp->SetRelativeScale3D(FVector(6350.0f));
		}
		return Comp;
	};

	UStaticMeshComponent* ArchComp = EnsurePortalComp(
		StatePtr->PortalArchComp,
		TEXT("FF_SkyPortal_ArchCrown"),
		GCachedSkyPortalArchCrownMesh.Get(),
		0,
		95000.0);
	UStaticMeshComponent* HorizonComp = EnsurePortalComp(
		StatePtr->PortalHorizonComp,
		TEXT("FF_SkyPortal_EventHorizon"),
		GCachedSkyPortalEventHorizonMesh.Get(),
		14,
		105000.0);
	UStaticMeshComponent* StarburstComp = EnsurePortalComp(
		StatePtr->PortalStarburstComp,
		TEXT("FF_SkyPortal_Starburst"),
		GCachedSkyPortalStarburstMesh.Get(),
		18,
		115000.0);

	auto WirePortalCompMats = [StatePtr](
		UStaticMeshComponent* Comp,
		TWeakObjectPtr<UMaterialInstanceDynamic>* OutGasMID,
		TWeakObjectPtr<UMaterialInstanceDynamic>* OutGlassMID)
	{
		if (!IsValid(Comp))
		{
			return;
		}
		const int32 NumMats = Comp->GetNumMaterials();
		for (int32 MatSlotIdx = 0; MatSlotIdx < NumMats; ++MatSlotIdx)
		{
			UMaterialInterface* Mat = Comp->GetMaterial(MatSlotIdx);
			if (!IsValid(Mat))
			{
				continue;
			}
			FString MatName = Mat->GetName();
			if (const UMaterialInstance* MI = Cast<UMaterialInstance>(Mat))
			{
				if (IsValid(MI->Parent))
				{
					MatName = MI->Parent->GetName();
				}
			}

			if (OutGasMID && MatName.Contains(TEXT("CisternGas"), ESearchCase::IgnoreCase))
			{
				if (!OutGasMID->IsValid())
				{
					UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Mat);
					if (!IsValid(MID))
					{
						UMaterialInterface* GasMat = GCachedCisternGasMat.IsValid() ? GCachedCisternGasMat.Get() : Mat;
						MID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(MatSlotIdx, GasMat);
					}
					*OutGasMID = MID;
				}
			}
			else if (OutGlassMID && MatName.Contains(TEXT("ClearCisternGlass"), ESearchCase::IgnoreCase))
			{
				if (!OutGlassMID->IsValid())
				{
					UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Mat);
					if (!IsValid(MID))
					{
						UMaterialInterface* GlassMat = GCachedClearCisternGlassMat.IsValid() ? GCachedClearCisternGlassMat.Get() : Mat;
						MID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(MatSlotIdx, GlassMat);
					}
					*OutGlassMID = MID;
				}
			}
			else if (MatName.Contains(TEXT("Glow"), ESearchCase::IgnoreCase))
			{
				UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Mat);
				if (!IsValid(MID))
				{
					MID = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(MatSlotIdx, Mat);
				}
				if (IsValid(MID))
				{
					const bool bAlreadyTracked = StatePtr->PortalGlowMIDs.ContainsByPredicate(
						[MID](const FFantisGlowMidEntry& Entry)
						{
							return Entry.MID.Get() == MID;
						});
					if (!bAlreadyTracked)
					{
						FFantisGlowMidEntry Entry;
						Entry.MID = MID;
						const float ReadEmissive = MID->K2_GetScalarParameterValue(FName(TEXT("EmissiveStrength")));
						Entry.BaseEmissive = (ReadEmissive > 0.05f) ? ReadEmissive : 4.0f;
						const FLinearColor ReadColor = MID->K2_GetVectorParameterValue(FName(TEXT("EmissiveColor")));
						Entry.BaseColor = (ReadColor.R + ReadColor.G + ReadColor.B > KINDA_SMALL_NUMBER)
							? ReadColor
							: FLinearColor(1.0f, 0.85f, 0.55f, 1.0f);
						StatePtr->PortalGlowMIDs.Add(Entry);
					}
				}
			}
		}
	};
	WirePortalCompMats(ArchComp, nullptr, nullptr);
	WirePortalCompMats(HorizonComp, &StatePtr->PortalHorizonGasMID, &StatePtr->PortalHorizonGlassMID);
	WirePortalCompMats(StarburstComp, &StatePtr->PortalStarburstGasMID, nullptr);

	const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
	const UFGGamePhase* CurrentPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
	const bool bCompleted = GPM ? GPM->GetGameIsCompleted() : false;
	uint8 UnusedVisualPhase = 1;
	const uint8 CircleStage = ResolveCurrentSkyCircleStage(World, CurrentPhase, UnusedVisualPhase);
	const bool bShowPortal = FantisFactoryCore::ShouldShowPermanentSkyPortal(bCompleted, GForcedSkyRuneStageOverride)
		|| (GActiveFinale.bActive && GActiveFinale.World.Get() == World
			&& FantisFactoryCore::EvaluatePhase5FinaleTimeline(GActiveFinale.ElapsedSec).PortalOpenAlpha > 0.001f);
	ApplySkyRuneStageVisibility(*StatePtr, CircleStage, bShowPortal);
}

void FFantisVisualPatcher::RefreshSkyRunicCircles(UWorld* World, const UFGGamePhase* CurrentPhase)
{
	if (!IsValid(World) || !World->IsGameWorld() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
	const bool bCompleted = GPM ? GPM->GetGameIsCompleted() : false;
	uint8 UnusedVisualPhase = 1;
	const uint8 CircleStage = ResolveCurrentSkyCircleStage(World, CurrentPhase, UnusedVisualPhase);
	const bool bShowPortal = FantisFactoryCore::ShouldShowPermanentSkyPortal(bCompleted, GForcedSkyRuneStageOverride)
		|| (GActiveFinale.bActive && GActiveFinale.World.Get() == World
			&& FantisFactoryCore::EvaluatePhase5FinaleTimeline(GActiveFinale.ElapsedSec).PortalOpenAlpha > 0.001f);
	for (TActorIterator<AFGProjectAssembly> It(World); It; ++It)
	{
		AFGProjectAssembly* PA = *It;
		if (!IsValid(PA))
		{
			continue;
		}
		FFantisSkyRuneState* Found = GActiveSkyRunes.FindByPredicate([PA](const FFantisSkyRuneState& Item)
		{
			return Item.ProjectAssembly.Get() == PA;
		});
		if (!Found || !Found->StageComps[0].IsValid())
		{
			PatchProjectAssemblyVisuals(PA);
		}
		else
		{
			HideVanillaProjectAssemblyMeshes(PA);
			ApplySkyRuneStageVisibility(*Found, CircleStage, bShowPortal);
		}
	}
}

void FFantisVisualPatcher::TriggerSkyRuneImpactSurge(UWorld* World, float DurationSec)
{
	if (!IsValid(World) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	const float ClampedDur = FMath::Max(1.0f, DurationSec);
	for (FFantisSkyRuneState& State : GActiveSkyRunes)
	{
		AFGProjectAssembly* PA = State.ProjectAssembly.Get();
		if (IsValid(PA) && PA->GetWorld() == World)
		{
			State.SurgeTotalSec = ClampedDur;
			State.SurgeRemainingSec = ClampedDur;
			SetSkyRuneCompVisibility(State.StageComps[7].Get(), true);
		}
	}
}

void FFantisVisualPatcher::TriggerSpireBifrostSequence(AFGBuildableSpaceElevator* Elevator, float DurationSec, bool bPhaseTurnIn, float StartDelaySec)
{
	if (!IsValid(Elevator) || Elevator->IsActorBeingDestroyed() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	UWorld* World = Elevator->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	const float ClampedDur = FMath::Clamp(DurationSec, 8.0f, 180.0f);
	const float ClampedDelay = FMath::Max(0.0f, StartDelaySec);
	const double NowWall = FPlatformTime::Seconds();

	FFantisBifrostSequence* Existing = GBifrostSequences.FindByPredicate([Elevator](const FFantisBifrostSequence& Item)
	{
		return Item.Elevator.Get() == Elevator;
	});
	if (Existing && Existing->bFinaleMode && GActiveFinale.bActive)
	{
		return;
	}
	if (Existing && Existing->bPhaseTurnIn == bPhaseTurnIn && (NowWall - Existing->LastTriggerWallSec) < 10.0)
	{
		Existing->DurationSec = FMath::Max(Existing->DurationSec, ClampedDur);
		return;
	}

	if (!GCachedBifrostCoreMesh.IsValid() || !GCachedClearCisternGlassMat.IsValid() || !GCachedCisternGasMat.IsValid())
	{
		ApplySpirePhaseVisualCaches();
	}
	EnsureVisualAnimTickerStarted();

	USceneComponent* RootComp = Elevator->GetRootComponent();
	if (!IsValid(RootComp))
	{
		return;
	}

	if (!Existing)
	{
		FFantisBifrostSequence& Added = GBifrostSequences.AddDefaulted_GetRef();
		Added.Elevator = Elevator;
		Existing = &Added;
	}
	Existing->bPhaseTurnIn = bPhaseTurnIn;
	Existing->bImpactTriggered = false;
	Existing->bAudioPlayed = false;
	Existing->bFinaleMode = false;
	Existing->StartDelaySec = ClampedDelay;
	Existing->ElapsedSec = 0.0f;
	Existing->DurationSec = ClampedDur;
	Existing->ExternalWidthMul = 1.0f;
	Existing->ExternalIntensity = 1.0f;
	Existing->LastTriggerWallSec = NowWall;
	Existing->LastKnownElevLoc = Elevator->GetActorLocation();

	if (!Existing->GroundRuneComp.IsValid() && GCachedBifrostGroundRuneMesh.IsValid())
	{
		Existing->GroundRuneComp = SpawnFarVfxMeshComp(
			Elevator,
			RootComp,
			TEXT("FF_Bifrost_GroundRune"),
			GCachedBifrostGroundRuneMesh.Get(),
			2,
			false);
		CaptureGlowSlotMIDs(Existing->GroundRuneComp.Get(), Existing->AccentGlowMIDs, false);
	}

	if (!Existing->BeamAnchor.IsValid())
	{
		USceneComponent* Anchor = NewObject<USceneComponent>(
			Elevator,
			MakeUniqueObjectName(Elevator, USceneComponent::StaticClass(), TEXT("FF_Bifrost_BeamAnchor")),
			RF_Transient);
		if (IsValid(Anchor))
		{
			Anchor->SetupAttachment(RootComp);
			Anchor->RegisterComponent();
			Existing->BeamAnchor = Anchor;
		}
	}
	USceneComponent* Anchor = Existing->BeamAnchor.Get();
	if (IsValid(Anchor))
	{
		if (!Existing->CoreComp.IsValid() && GCachedBifrostCoreMesh.IsValid())
		{
			Existing->CoreComp = SpawnFarVfxMeshComp(Elevator, Anchor, TEXT("FF_Bifrost_Core"), GCachedBifrostCoreMesh.Get(), 6, false);
			if (Existing->CoreComp.IsValid())
			{
				UMaterialInterface* BaseCoreMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : Existing->CoreComp->GetMaterial(0);
				if (IsValid(BaseCoreMat))
				{
					Existing->CoreMID = Existing->CoreComp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, BaseCoreMat);
				}
			}
		}
		if (!Existing->SheathComp.IsValid() && GCachedBifrostSheathMesh.IsValid())
		{
			Existing->SheathComp = SpawnFarVfxMeshComp(Elevator, Anchor, TEXT("FF_Bifrost_Sheath"), GCachedBifrostSheathMesh.Get(), 8, false);
			if (Existing->SheathComp.IsValid())
			{
				UMaterialInterface* GlassMat = GCachedClearCisternGlassMat.IsValid() ? GCachedClearCisternGlassMat.Get() : Existing->SheathComp->GetMaterial(0);
				if (IsValid(GlassMat))
				{
					Existing->SheathMID = Existing->SheathComp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, GlassMat);
				}
			}
		}
		if (!Existing->HelixAComp.IsValid() && GCachedBifrostHelixAMesh.IsValid())
		{
			Existing->HelixAComp = SpawnFarVfxMeshComp(Elevator, Anchor, TEXT("FF_Bifrost_HelixA"), GCachedBifrostHelixAMesh.Get(), 10, false);
			CaptureGlowSlotMIDs(Existing->HelixAComp.Get(), Existing->HelixGlowMIDs, false);
		}
		if (!Existing->HelixBComp.IsValid() && GCachedBifrostHelixBMesh.IsValid())
		{
			Existing->HelixBComp = SpawnFarVfxMeshComp(Elevator, Anchor, TEXT("FF_Bifrost_HelixB"), GCachedBifrostHelixBMesh.Get(), 11, false);
			CaptureGlowSlotMIDs(Existing->HelixBComp.Get(), Existing->HelixGlowMIDs, false);
		}
		if (!Existing->HelixUpperComp.IsValid() && GCachedBifrostHelixAMesh.IsValid())
		{
			Existing->HelixUpperComp = SpawnFarVfxMeshComp(Elevator, Anchor, TEXT("FF_Bifrost_HelixUpper"), GCachedBifrostHelixAMesh.Get(), 10, false);
			CaptureGlowSlotMIDs(Existing->HelixUpperComp.Get(), Existing->HelixGlowMIDs, false);
		}
		for (int32 RingIdx = 0; RingIdx < 3; ++RingIdx)
		{
			if (!Existing->PulseRingComps[RingIdx].IsValid() && GCachedBifrostPulseRingMesh.IsValid())
			{
				Existing->PulseRingComps[RingIdx] = SpawnFarVfxMeshComp(
					Elevator, Anchor, TEXT("FF_Bifrost_PulseRing"), GCachedBifrostPulseRingMesh.Get(), 12, false);
				CaptureGlowSlotMIDs(Existing->PulseRingComps[RingIdx].Get(), Existing->AccentGlowMIDs, false);
			}
		}
		for (int32 SparkIdx = 0; SparkIdx < 2; ++SparkIdx)
		{
			if (!Existing->SparkStreamComps[SparkIdx].IsValid() && GCachedBifrostSparkStreamMesh.IsValid())
			{
				Existing->SparkStreamComps[SparkIdx] = SpawnFarVfxMeshComp(
					Elevator, Anchor, TEXT("FF_Bifrost_SparkStream"), GCachedBifrostSparkStreamMesh.Get(), 14, false);
				CaptureGlowSlotMIDs(Existing->SparkStreamComps[SparkIdx].Get(), Existing->HelixGlowMIDs, false);
			}
		}
		if (!Existing->ShockwaveBaseComp.IsValid() && GCachedBifrostShockwaveMesh.IsValid())
		{
			Existing->ShockwaveBaseComp = SpawnFarVfxMeshComp(
				Elevator, Anchor, TEXT("FF_Bifrost_ShockwaveBase"), GCachedBifrostShockwaveMesh.Get(), 16, false);
			if (Existing->ShockwaveBaseComp.IsValid())
			{
				UMaterialInterface* GasMat = GCachedCisternGasMat.IsValid() ? GCachedCisternGasMat.Get() : Existing->ShockwaveBaseComp->GetMaterial(0);
				UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : Existing->ShockwaveBaseComp->GetMaterial(1);
				if (IsValid(GasMat))
				{
					Existing->ShockwaveBaseGasMID = Existing->ShockwaveBaseComp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, GasMat);
				}
				if (IsValid(StarMat))
				{
					Existing->ShockwaveBaseStarMID = Existing->ShockwaveBaseComp->CreateAndSetMaterialInstanceDynamicFromMaterial(1, StarMat);
				}
			}
		}
		if (!Existing->ShockwaveCrownComp.IsValid() && GCachedBifrostShockwaveMesh.IsValid())
		{
			Existing->ShockwaveCrownComp = SpawnFarVfxMeshComp(
				Elevator, Anchor, TEXT("FF_Bifrost_ShockwaveCrown"), GCachedBifrostShockwaveMesh.Get(), 18, false);
			if (Existing->ShockwaveCrownComp.IsValid())
			{
				UMaterialInterface* GasMat = GCachedCisternGasMat.IsValid() ? GCachedCisternGasMat.Get() : Existing->ShockwaveCrownComp->GetMaterial(0);
				UMaterialInterface* StarMat = GCachedStarlightGlowMat.IsValid() ? GCachedStarlightGlowMat.Get() : Existing->ShockwaveCrownComp->GetMaterial(1);
				if (IsValid(GasMat))
				{
					Existing->ShockwaveCrownGasMID = Existing->ShockwaveCrownComp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, GasMat);
				}
				if (IsValid(StarMat))
				{
					Existing->ShockwaveCrownStarMID = Existing->ShockwaveCrownComp->CreateAndSetMaterialInstanceDynamicFromMaterial(1, StarMat);
				}
			}
		}
	}

	if (!Existing->CrownLight.IsValid())
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(
			Elevator,
			MakeUniqueObjectName(Elevator, UPointLightComponent::StaticClass(), TEXT("FF_Bifrost_CrownLight")),
			RF_Transient);
		if (IsValid(Light))
		{
			Light->SetCastShadows(false);
			Light->SetIntensityUnits(ELightUnits::Unitless);
			Light->SetAttenuationRadius(18000.0f);
			Light->SetVisibility(false);
			Light->SetIntensity(0.0f);
			Light->SetupAttachment(RootComp);
			Light->RegisterComponent();
			Existing->CrownLight = Light;
		}
	}

	const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
	const UFGGamePhase* CurrentPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
	RefreshSkyRunicCircles(World, CurrentPhase);

	TickBifrostSequences(0.0f);
}

void FFantisVisualPatcher::OnSpaceElevatorBuildFinished(AFGBuildableSpaceElevator* Elevator)
{
	if (!IsValid(Elevator) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	if (bool* TrackedPlaying = GTrackedSpireBuildEffects.Find(Elevator))
	{
		*TrackedPlaying = false;
	}
	TriggerSpireBifrostSequence(Elevator, 13.5f, false, 0.0f);
}

void FFantisVisualPatcher::StopPhase5GrandFinale()
{
	UWorld* PrevWorld = GActiveFinale.World.Get();
	if (UAudioComponent* Audio = GActiveFinale.FinaleAudioComp.Get())
	{
		if (IsValid(Audio) && !Audio->IsBeingDestroyed())
		{
			Audio->Stop();
		}
	}
	FFantisNarrativePatcher::StopOutroVoice();
	GActiveFinale = FFantisPhase5FinaleState{};

	for (int32 SeqIdx = GBifrostSequences.Num() - 1; SeqIdx >= 0; --SeqIdx)
	{
		if (GBifrostSequences[SeqIdx].bFinaleMode)
		{
			DestroyBifrostSequenceComps(GBifrostSequences[SeqIdx]);
			GBifrostSequences.RemoveAtSwap(SeqIdx);
		}
	}

	if (IsValid(PrevWorld) && PrevWorld->IsGameWorld() && !PrevWorld->bIsTearingDown && IsInGameThread())
	{
		const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(PrevWorld);
		const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
		RefreshSkyRunicCircles(PrevWorld, CurPhase);
	}
}

void FFantisVisualPatcher::StartPhase5GrandFinale(UWorld* World, float StartAtSec, bool bIsTestRun)
{
	if (!IsValid(World) || !World->IsGameWorld() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	StopPhase5GrandFinale();
	ApplySpirePhaseVisualCaches();
	EnsureVisualAnimTickerStarted();

	const float ClampedStart = FMath::Clamp(StartAtSec, 0.0f, 124.5f);
	static constexpr float kBeatTimes[14] = {
		26.0f, 56.0f, 72.0f, 85.0f,
		100.0f, 101.0f, 102.0f, 103.0f, 104.0f, 105.0f, 106.0f, 107.0f, 108.0f,
		108.95f
	};
	int32 InitBeatMark = -1;
	for (int32 BIdx = 0; BIdx < 14; ++BIdx)
	{
		if (kBeatTimes[BIdx] < (ClampedStart - 0.5f))
		{
			InitBeatMark = BIdx;
		}
	}

	GActiveFinale.bActive = true;
	GActiveFinale.bIsTestRun = bIsTestRun;
	GActiveFinale.bAscensionAudioFallbackPlayed = (ClampedStart >= 108.5f);
	GActiveFinale.ElapsedSec = ClampedStart;
	GActiveFinale.VanillaSweepAccumSec = 0.0f;
	GActiveFinale.LastBeatMark = InitBeatMark;
	GActiveFinale.World = World;

	SuppressVanillaPhase5LaunchActors(World);
	const AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World);
	const UFGGamePhase* CurPhase = GPM ? GPM->GetCurrentGamePhase() : nullptr;
	RefreshSkyRunicCircles(World, CurPhase);

	const FantisFactoryCore::FFantisFinaleVisualState InitVis = FantisFactoryCore::EvaluatePhase5FinaleTimeline(GActiveFinale.ElapsedSec);

	int32 SpireCount = 0;
	for (TActorIterator<AFGBuildableSpaceElevator> It(World); It; ++It)
	{
		AFGBuildableSpaceElevator* Elev = *It;
		if (!IsValid(Elev) || Elev->IsActorBeingDestroyed())
		{
			continue;
		}
		if (FFantisBifrostSequence* ExistingSeq = GBifrostSequences.FindByPredicate([Elev](const FFantisBifrostSequence& Item)
		{
			return Item.Elevator.Get() == Elev;
		}))
		{
			ExistingSeq->bFinaleMode = false;
			ExistingSeq->LastTriggerWallSec = -100.0;
		}

		// Brief StartDelay prevents TriggerSpireBifrostSequence's immediate TickBifrostSequences(0)
		// from firing SW_FF_Bifrost_Ascension before finale flags take over.
		TriggerSpireBifrostSequence(Elev, 135.0f, true, 0.05f);
		if (FFantisBifrostSequence* FinaleSeq = GBifrostSequences.FindByPredicate([Elev](const FFantisBifrostSequence& Item)
		{
			return Item.Elevator.Get() == Elev;
		}))
		{
			FinaleSeq->bFinaleMode = true;
			FinaleSeq->bAudioPlayed = true;
			FinaleSeq->StartDelaySec = 0.0f;
			FinaleSeq->DurationSec = 135.0f;
			FinaleSeq->ElapsedSec = FMath::Max(2.2f, GActiveFinale.ElapsedSec);
			FinaleSeq->ExternalWidthMul = InitVis.BeamWidthMul;
			FinaleSeq->ExternalIntensity = InitVis.BeamIntensity;
			++SpireCount;
		}
	}

	if (GActiveFinale.ElapsedSec < 5.0f)
	{
		if (USoundWave* FinaleWave = LoadObject<USoundWave>(
			nullptr,
			TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bifrost_Finale.SW_FF_Bifrost_Finale")))
		{
			FFantisFactoryModule::KeepAssetAlive(FinaleWave);
			const float FinaleVol = FFantisAudioPatcher::ComputeEffectiveVolumeForBus(
				EFantisAudioBus::FactoryGeneric,
				0.80f);
			if (UAudioComponent* AudioComp = UGameplayStatics::SpawnSound2D(
				World,
				FinaleWave,
				FinaleVol,
				1.0f,
				GActiveFinale.ElapsedSec))
			{
				if (IsValid(AudioComp))
				{
					AudioComp->bIsUISound = true;
					GActiveFinale.FinaleAudioComp = AudioComp;
					FFantisAudioPatcher::RegisterManagedAudioComponent(
						AudioComp,
						EFantisAudioBus::FactoryGeneric,
						0.80f);
				}
			}
		}
	}

	const bool bVoiceStarted = FFantisNarrativePatcher::StartOutroVoice(World, GActiveFinale.ElapsedSec);

	const FString LogMsg = FString::Printf(
		TEXT("FFantisVisualPatcher: Started Phase 5 Grand Finale (StartAt=%.2fs, TestRun=%s, Spires=%d, Voice=%s)."),
		GActiveFinale.ElapsedSec,
		bIsTestRun ? TEXT("true") : TEXT("false"),
		SpireCount,
		bVoiceStarted ? TEXT("ok") : TEXT("skipped"));
	UE_LOG(LogFantisFactory, Log, TEXT("%s"), *LogMsg);
	if (bIsTestRun && GEngine)
	{
		GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Cyan, LogMsg);
	}
}
#endif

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
		if (!IsRunningDedicatedServer())
		{
			for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
			}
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

#if !UE_SERVER
bool FFantisVisualPatcher::ApplyProductionIndicatorGlobalOverride()
{
	if (IsRunningDedicatedServer())
	{
		return false;
	}

	UStaticMesh* LanternMesh = LoadObject<UStaticMesh>(
		nullptr,
		TEXT("/FantisFactory/Shared/Meshes/SM_FF_IndicatorLantern.SM_FF_IndicatorLantern"));
	if (!IsValid(LanternMesh))
	{
		UE_LOG(LogFantisFactory, Warning,
			TEXT("FFantisVisualPatcher[IndicatorLantern]: Failed to load SM_FF_IndicatorLantern; keeping vanilla production indicators."));
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(LanternMesh);
	for (const FStaticMaterial& MatSlot : LanternMesh->GetStaticMaterials())
	{
		if (IsValid(MatSlot.MaterialInterface))
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
	}
	GCachedIndicatorLanternMesh = LanternMesh;

	int32 PatchedCount = 0;

	if (UClass* IndicatorClass = LoadClass<UFGProductionIndicatorInstanceComponent>(
			nullptr,
			TEXT("/Game/FactoryGame/Buildable/Factory/-Shared/ProductionIndicator/BP_ProductionIndicatorInstanced.BP_ProductionIndicatorInstanced_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(IndicatorClass);
		if (UStaticMeshComponent* IndicatorCDO = Cast<UStaticMeshComponent>(IndicatorClass->GetDefaultObject(true)))
		{
			FFantisFactoryModule::KeepAssetAlive(IndicatorCDO);
			if (PatchIndicatorMeshComponent(IndicatorCDO, LanternMesh, false))
			{
				++PatchedCount;
			}
		}
	}

	auto IsIndicatorComponent = [](const UStaticMeshComponent* SMC) -> bool
	{
		if (!IsValid(SMC))
		{
			return false;
		}
		if (SMC->IsA<UFGProductionIndicatorInstanceComponent>())
		{
			return true;
		}
		if (const UStaticMesh* CurMesh = SMC->GetStaticMesh())
		{
			if (CurMesh->GetName().Equals(TEXT("SM_ProductionLight_01"), ESearchCase::IgnoreCase))
			{
				return true;
			}
		}
		return false;
	};

	auto InvalidateBPGCCookedData = [](UBlueprintGeneratedClass* BPGC)
	{
		if (!IsValid(BPGC))
		{
			return;
		}
		for (auto& Pair : BPGC->CookedComponentInstancingData)
		{
			Pair.Value.bHasValidCookedData = false;
		}
	};

	auto PatchBPGCIndicatorTemplates = [&](UClass* StartClass)
	{
		UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(StartClass);
		for (UClass* Cur = StartClass; Cur && Cur != AActor::StaticClass() && Cur != UObject::StaticClass(); Cur = Cur->GetSuperClass())
		{
			UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(Cur);
			if (!IsValid(BPGC))
			{
				continue;
			}

			bool bClearedCookedData = false;

			if (UObject* ClassCDO = BPGC->GetDefaultObject(false))
			{
				TArray<UObject*> Subobjects;
				GetObjectsWithOuter(ClassCDO, Subobjects, true);
				for (UObject* Sub : Subobjects)
				{
					if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Sub))
					{
						if (IsIndicatorComponent(SMC) && PatchIndicatorMeshComponent(SMC, LanternMesh, false))
						{
							++PatchedCount;
						}
					}
				}
			}

			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!IsValid(Node))
					{
						continue;
					}
					bool bNodePatched = false;
					if (UStaticMeshComponent* ActualSMC = MostDerivedBPGC ? Cast<UStaticMeshComponent>(Node->GetActualComponentTemplate(MostDerivedBPGC)) : nullptr)
					{
						if (IsIndicatorComponent(ActualSMC) && PatchIndicatorMeshComponent(ActualSMC, LanternMesh, false))
						{
							++PatchedCount;
							bNodePatched = true;
						}
					}
					if (UStaticMeshComponent* TemplateSMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
					{
						if (IsIndicatorComponent(TemplateSMC) && PatchIndicatorMeshComponent(TemplateSMC, LanternMesh, false))
						{
							++PatchedCount;
							bNodePatched = true;
						}
					}
					if (bNodePatched)
					{
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
						bClearedCookedData = true;
					}
				}
			}

			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (UStaticMeshComponent* ICHSMC = Cast<UStaticMeshComponent>(It->ComponentTemplate))
					{
						if (IsIndicatorComponent(ICHSMC) && PatchIndicatorMeshComponent(ICHSMC, LanternMesh, false))
						{
							++PatchedCount;
							It->CookedComponentInstancingData.bHasValidCookedData = false;
							bClearedCookedData = true;
						}
					}
				}
			}

			if (bClearedCookedData)
			{
				InvalidateBPGCCookedData(BPGC);
			}
		}
	};

	static const TCHAR* GVanillaIndicatorBuildablePaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorCoal/Build_GeneratorCoal.Build_GeneratorCoal_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/CheatFluidPump/Build_CheatFluidPump.Build_CheatFluidPump_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Build_JumpPad.Build_JumpPad_C"),
		TEXT("/Game/FactoryGame/Buildable/Factory/JumpPad/Build_JumpPadTilted.Build_JumpPadTilted_C"),
	};
	for (const TCHAR* BuildablePath : GVanillaIndicatorBuildablePaths)
	{
		if (UClass* BuildClass = LoadClass<AFGBuildable>(nullptr, BuildablePath))
		{
			FFantisFactoryModule::KeepAssetAlive(BuildClass);
			if (UObject* BuildCDO = BuildClass->GetDefaultObject(true))
			{
				FFantisFactoryModule::KeepAssetAlive(BuildCDO);
			}
			PatchBPGCIndicatorTemplates(BuildClass);
		}
	}

	for (TObjectIterator<UFGProductionIndicatorInstanceComponent> It; It; ++It)
	{
		UFGProductionIndicatorInstanceComponent* IndComp = *It;
		if (!IsValid(IndComp))
		{
			continue;
		}
		if (PatchIndicatorMeshComponent(IndComp, LanternMesh, true))
		{
			++PatchedCount;
			UObject* Outer = IndComp->GetOuter();
			for (int32 Depth = 0; Depth < 3 && IsValid(Outer); ++Depth, Outer = Outer->GetOuter())
			{
				if (UBlueprintGeneratedClass* OuterBPGC = Cast<UBlueprintGeneratedClass>(Outer))
				{
					if (OuterBPGC->SimpleConstructionScript)
					{
						for (USCS_Node* Node : OuterBPGC->SimpleConstructionScript->GetAllNodes())
						{
							if (IsValid(Node) && Node->ComponentTemplate == IndComp)
							{
								Node->CookedComponentInstancingData.bHasValidCookedData = false;
							}
						}
					}
					InvalidateBPGCCookedData(OuterBPGC);
					break;
				}
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisVisualPatcher[IndicatorLantern]: Applied SM_FF_IndicatorLantern globally (%d components/templates patched)."),
		PatchedCount);
	return true;
}
#endif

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

void FFantisVisualPatcher::OnBuildableAfterBeginPlay(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return;
	}
	FantisWalkwaySnap::PatchAttachmentPointsForClass(Buildable->GetClass(), Buildable->mAttachmentPoints, Buildable);
}

void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return;
	}

	if (!Cast<AFGBuildableCalendar>(Buildable))
	{
		const FString BuildableClassName = Buildable->GetClass()->GetName();
		bool bIsHubMiniGame = BuildableClassName.Contains(TEXT("TetrominoGame"), ESearchCase::IgnoreCase)
			|| BuildableClassName.Contains(TEXT("MiniGame"), ESearchCase::IgnoreCase);
		if (!bIsHubMiniGame)
		{
			if (AFGEventSubsystem* EventSub = AFGEventSubsystem::Get(Buildable->GetWorld()))
			{
				if (UClass* MiniGameClass = EventSub->GetHubMiniGameClassForCurrentEvent())
				{
					bIsHubMiniGame = Buildable->IsA(MiniGameClass);
				}
			}
		}
		if (bIsHubMiniGame)
		{
			TArray<UPrimitiveComponent*> MiniPrims;
			Buildable->GetComponents<UPrimitiveComponent>(MiniPrims);
			for (UPrimitiveComponent* MiniPrim : MiniPrims)
			{
				HideHubSciFiPrimitive(MiniPrim);
			}
			Buildable->SetActorHiddenInGame(true);
			Buildable->SetActorEnableCollision(false);
			return;
		}
	}

	if (AFGBuildableElevator* ElevatorBuildable = Cast<AFGBuildableElevator>(Buildable))
	{
		PatchElevatorSparseData(ElevatorBuildable);
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (UStaticMesh* LanternMesh = GCachedIndicatorLanternMesh.Get())
		{
			TArray<UFGProductionIndicatorInstanceComponent*> IndicatorComponents;
			Buildable->GetComponents<UFGProductionIndicatorInstanceComponent>(IndicatorComponents);
			for (UFGProductionIndicatorInstanceComponent* IndComp : IndicatorComponents)
			{
				PatchIndicatorMeshComponent(IndComp, LanternMesh, true);
			}
		}
	}
#endif

	const FFantisResolvedOverride* Resolved = GRuntimeOverridesByClass.Find(Buildable->GetClass());
	if (!Resolved && Buildable->IsA(AFGBuildablePole::StaticClass()))
	{
		Resolved = FindResolvedPoleOverride(Buildable->GetClass());
	}
	if (!Resolved || !Resolved->ReplacementMesh.IsValid())
	{
		return;
	}

	if (AFGBuildablePole* Pole = Cast<AFGBuildablePole>(Buildable))
	{
		if (Resolved->PoleVariationMeshes.Num() > 0)
		{
			PatchPoleVariationsOnObject(Pole, *Resolved);
			if (AFGBuildablePole* PoleCDO = Cast<AFGBuildablePole>(Pole->GetClass()->GetDefaultObject()))
			{
				PatchPoleVariationsOnObject(PoleCDO, *Resolved);
			}
			PatchPoleComponentsOnActor(Pole, *Resolved);
		}
	}

	if (AFGBuildablePassthroughBase* Passthrough = Cast<AFGBuildablePassthroughBase>(Buildable))
	{
		Passthrough->mCapMesh = Resolved->ReplacementMesh.Get();
		if (Resolved->PassthroughMidMesh.IsValid())
		{
			Passthrough->mMidMesh = Resolved->PassthroughMidMesh.Get();
		}
	}

	if (AFGBuildableWallPassthrough* WallPassthrough = Cast<AFGBuildableWallPassthrough>(Buildable))
	{
		if (IsValid(WallPassthrough->mPassthroughConnectionMesh))
		{
			WallPassthrough->mPassthroughConnectionMesh = Resolved->ReplacementMesh.Get();
		}
	}

	if (AFGBuildableElevatorFloorStop* FloorStop = Cast<AFGBuildableElevatorFloorStop>(Buildable))
	{
		if (IsValid(FloorStop->mMesh))
		{
			PatchStaticMeshComponent(FloorStop->mMesh, *Resolved);
		}
		if (IsValid(FloorStop->mButtonMesh))
		{
			PatchStaticMeshComponent(FloorStop->mButtonMesh, *Resolved);
			FloorStop->mButtonMesh->SetHiddenInGame(false);
			FloorStop->mButtonMesh->SetVisibility(true, false);
			FloorStop->mButtonMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		}
	}

	if (Resolved->bPatchConveyorBeltSplineMesh)
	{
		if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(Buildable))
		{
			Belt->mMesh = Resolved->ReplacementMesh.Get();
			Belt->mMeshLength = 200.0f;
		}
	}

	if (Resolved->bPatchPipelineSplineMesh)
	{
		if (AFGBuildablePipeBase* Pipe = Cast<AFGBuildablePipeBase>(Buildable))
		{
			Pipe->mMesh = Resolved->ReplacementMesh.Get();
#if !UE_SERVER
			if (!IsRunningDedicatedServer() && IsValid(Pipe->mMesh))
			{
				if (UMaterialInterface* SplineMat = Pipe->mMesh->GetMaterial(0))
				{
					FFantisFactoryModule::KeepAssetAlive(SplineMat);
					Pipe->mSplineMeshMaterial = SplineMat;
				}
			}
#endif
		}
	}

	if (Resolved->bPatchRailroadTrackSplineMesh)
	{
		if (AFGBuildableRailroadTrack* Track = Cast<AFGBuildableRailroadTrack>(Buildable))
		{
			Track->mMesh = Resolved->ReplacementMesh.Get();
			Track->mMeshLength = 1200.0f;
		}
	}

	if (Resolved->ReplacementPipeSupportHeadMesh.IsValid())
	{
		if (AFGBuildablePolePipe* PipePole = Cast<AFGBuildablePolePipe>(Buildable))
		{
			PipePole->mSupportMeshInstanceData.StaticMesh = Resolved->ReplacementPipeSupportHeadMesh.Get();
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
		SuppressTradingPostSciFiProps(Buildable);
		if (AFGBuildableTradingPost* TradingPost = Cast<AFGBuildableTradingPost>(Buildable))
		{
			if (UStaticMesh* ExpectedStageMesh = ResolveTradingPostStageMeshForLevel(TradingPost->GetTradingPostLevel(), Resolved->ReplacementMesh.Get()))
			{
				TArray<UStaticMeshComponent*> StageMeshComps;
				TradingPost->GetComponents<UStaticMeshComponent>(StageMeshComps);
				for (UStaticMeshComponent* SMC : StageMeshComps)
				{
					if (!IsValid(SMC))
					{
						continue;
					}
					const FString CompName = SMC->GetName();
					const UStaticMesh* CurMesh = SMC->GetStaticMesh();
					const FString CurMeshName = CurMesh ? CurMesh->GetName() : FString();
					if (CompName.Contains(TEXT("MainMesh"), ESearchCase::IgnoreCase)
						|| CurMeshName.StartsWith(TEXT("SM_Hub_Stg_"), ESearchCase::IgnoreCase)
						|| CurMeshName.StartsWith(TEXT("SM_FF_TheKeep_HUB"), ESearchCase::IgnoreCase))
					{
						if (CurMesh != ExpectedStageMesh)
						{
							SMC->SetStaticMesh(ExpectedStageMesh);
						}
						if (!IsRunningDedicatedServer())
						{
							SMC->EmptyOverrideMaterials();
						}
						ConfigureColorProxy(SMC, Resolved->bBlockVanillaColoring);
					}
				}
			}
		}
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
		if (Resolved->Id == FName(TEXT("Stage2_Ladder")) && Resolved->ReplacementMesh.IsValid())
		{
			if (FObjectProperty* SegProp = FindFProperty<FObjectProperty>(Buildable->GetClass(), TEXT("mLadderSegmentMesh")))
			{
				SegProp->SetObjectPropertyValue_InContainer(Buildable, Resolved->ReplacementMesh.Get());
			}
		}
		TArray<UFGLadderComponent*> LadderComponents;
		Buildable->GetComponents<UFGLadderComponent>(LadderComponents);
		if (Resolved->bSpawnLadderIfMissing && LadderComponents.IsEmpty())
		{
			if (USceneComponent* RootComp = Buildable->GetRootComponent())
			{
				UFGLadderComponent* SpawnedLadder = NewObject<UFGLadderComponent>(Buildable, TEXT("FF_BoardingLadder"));
				if (IsValid(SpawnedLadder))
				{
					SpawnedLadder->SetMobility(EComponentMobility::Movable);
					SpawnedLadder->AttachToComponent(RootComp, FAttachmentTransformRules::KeepRelativeTransform);
					SpawnedLadder->SetRelativeLocationAndRotation(
						Resolved->LadderRelativeLocation,
						Resolved->LadderRelativeRotation,
						false,
						nullptr,
						ETeleportType::TeleportPhysics);
					if (!Resolved->LadderBoxExtent.IsNearlyZero())
					{
						SpawnedLadder->InitBoxExtent(Resolved->LadderBoxExtent);
					}
					SpawnedLadder->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
					SpawnedLadder->SetGenerateOverlapEvents(true);
					Buildable->AddInstanceComponent(SpawnedLadder);
					SpawnedLadder->RegisterComponent();
					LadderComponents.Add(SpawnedLadder);
				}
			}
		}
		for (UFGLadderComponent* LadderComp : LadderComponents)
		{
			if (IsValid(LadderComp))
			{
				if (Resolved->bOverrideLadderTransform)
				{
					if (LadderComp->Mobility != EComponentMobility::Movable)
					{
						LadderComp->SetMobility(EComponentMobility::Movable);
					}
					LadderComp->SetRelativeLocationAndRotation(
						Resolved->LadderRelativeLocation,
						Resolved->LadderRelativeRotation,
						false,
						nullptr,
						ETeleportType::TeleportPhysics);
					if (!Resolved->LadderBoxExtent.IsNearlyZero())
					{
						LadderComp->SetBoxExtent(Resolved->LadderBoxExtent, true);
					}
					LadderComp->UpdateComponentToWorld();
					const FTransform WorldXf = LadderComp->GetComponentTransform();
					LadderComp->mWallDirection = WorldXf.GetUnitAxis(EAxis::X);
					LadderComp->mClimbDirection = WorldXf.GetUnitAxis(EAxis::Z);
				}
				LadderComp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				LadderComp->SetGenerateOverlapEvents(true);
				if (Resolved->bOverrideLadderTransform)
				{
					LadderComp->UpdateOverlaps();
				}
			}
		}
	}

	TArray<UStaticMeshComponent*> MeshComponents;
	Buildable->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		PatchStaticMeshComponent(SMC, *Resolved);
	}

	TArray<UBoxComponent*> BoxComponents;
	Buildable->GetComponents<UBoxComponent>(BoxComponents);
	for (UBoxComponent* BoxComp : BoxComponents)
	{
		PatchHubCollisionBoxComponent(BoxComp, *Resolved);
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

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Buildable))
		{
			OnFactoryProductionEffectsStarted(Factory, false);
		}

		if (!Buildable->IsTemplate())
		{
			static const FName kTheKeepHubId(TEXT("Stage0_TheKeepHUB"));
			if (Resolved->Id == kTheKeepHubId)
			{
				AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::TheKeepBrazier, Resolved->ReplacementMesh.Get());
			}
			static const FName kGuildTributeKilnId(TEXT("Stage2_GuildTributeKiln"));
			if (Resolved->Id == kGuildTributeKilnId)
			{
				SuppressResourceSinkDebrisVfx(Buildable);
				GActiveResourceSinks.AddUnique(Buildable);
				AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::GuildTributeKiln, Resolved->ReplacementMesh.Get());
				EnsureVisualAnimTickerStarted();
			}

			static const FName kGrandRailwayTerminalId(TEXT("Stage6_GrandRailwayTerminal"));
			if (Resolved->Id == kGrandRailwayTerminalId)
			{
				SyncGrandTerminalSignRenderers(Buildable);
				GTrackedRailroadStations.AddUnique(Buildable);
				EnsureVisualAnimTickerStarted();
			}

			static const FName kStoneBloomeryId(TEXT("Stage0_StoneBloomery"));
			static const FName kTimberSawmillId(TEXT("Stage0_TimberSawmill"));
			static const FName kHearthBurnerId(TEXT("Stage0_HearthBurner"));
			static const FName kTimberAugerMk1Id(TEXT("Stage0_TimberAugerMk1"));
			static const FName kCobbleGearMasonId(TEXT("Stage2_CobbleGearMason"));
			static const FName kBrassFoundryId(TEXT("Stage3_BrassFoundry"));
			static const FName kWaterWheelPumpId(TEXT("Stage3_WaterWheelPump"));
			static const FName kGrandAssemblerId(TEXT("Stage4_ClockworkGrandAssembler"));
			static const FName kDeepCoreDrillId(TEXT("Stage4_DeepCoreDrill"));
			static const FName kAetherCapacitorId(TEXT("Stage4_AetherCapacitor"));
			static const FName kLeyLineExtractorId(TEXT("Stage5_LeyLineExtractor"));
			static const FName kDistillationAlembicId(TEXT("Stage5_DistillationAlembic"));
			static const FName kAlchemicalBottlerId(TEXT("Stage5_AlchemicalBottler"));
			static const FName kAetherCombustionEngineId(TEXT("Stage5_AetherCombustionEngine"));
			static const FName kGeothermalVentTapId(TEXT("Stage5_GeothermalVentTap"));
			static const FName kScryingSpireId(TEXT("Stage6_AstralScryingSpire"));
			static const FName kPowerAugmenterId(TEXT("Stage6_AstralPowerAugmenter"));
			static const FName kCalcinatorId(TEXT("Stage7_AlchemicalCalcinator"));
			static const FName kManaCoreId(TEXT("Stage8_ManaCoreReactor"));
			static const FName kDeepBoreMk3Id(TEXT("Stage8_RunedDeepBoreMk3"));
			static const FName kMonolithId(TEXT("Stage8_RunicResonanceMonolith"));
			static const FName kLeyWellResonatorId(TEXT("Stage8_LeyWellResonator"));
			static const FName kCelestialAltarId(TEXT("Stage9_CelestialAltar"));
			static const FName kSingularityForgeId(TEXT("Stage9_ArcaneSingularityForge"));
			static const FName kMainAstralGateId(TEXT("Stage9_MainAstralGate"));
			static const FName kSatelliteAstralGateId(TEXT("Stage9_SatelliteAstralGate"));
			if (Resolved->Id == kStoneBloomeryId
				|| Resolved->Id == kTimberSawmillId
				|| Resolved->Id == kHearthBurnerId
				|| Resolved->Id == kTimberAugerMk1Id
				|| Resolved->Id == kCobbleGearMasonId
				|| Resolved->Id == kBrassFoundryId
				|| Resolved->Id == kWaterWheelPumpId
				|| Resolved->Id == kGrandAssemblerId
				|| Resolved->Id == kDeepCoreDrillId
				|| Resolved->Id == kAetherCapacitorId
				|| Resolved->Id == kLeyLineExtractorId
				|| Resolved->Id == kDistillationAlembicId
				|| Resolved->Id == kAlchemicalBottlerId
				|| Resolved->Id == kAetherCombustionEngineId
				|| Resolved->Id == kGeothermalVentTapId
				|| Resolved->Id == kScryingSpireId
				|| Resolved->Id == kPowerAugmenterId
				|| Resolved->Id == kCalcinatorId
				|| Resolved->Id == kManaCoreId
				|| Resolved->Id == kDeepBoreMk3Id
				|| Resolved->Id == kMonolithId
				|| Resolved->Id == kLeyWellResonatorId
				|| Resolved->Id == kCelestialAltarId
				|| Resolved->Id == kSingularityForgeId
				|| Resolved->Id == kMainAstralGateId
				|| Resolved->Id == kSatelliteAstralGateId)
			{
				if (!GCachedWaterWheelPumpWheelMesh.IsValid()
					|| !GCachedGrandAssemblerCamsMesh.IsValid()
					|| !GCachedDeepCoreDrillBitMesh.IsValid()
					|| !GCachedAetherCapacitorRotorMesh.IsValid()
					|| !GCachedScryingSpireCrownMesh.IsValid()
					|| !GCachedPowerAugmenterCoreMesh.IsValid()
					|| !GCachedCalcinatorAgitatorMesh.IsValid()
					|| !GCachedManaCoreReactorRingMesh.IsValid()
					|| !GCachedDeepBoreMk3BitMesh.IsValid()
					|| !GCachedMonolithRingMesh.IsValid()
					|| !GCachedMonolithLightningArcMesh.IsValid()
					|| !GCachedSpellCometTrailMesh.IsValid()
					|| !GCachedSpellRuneHaloMesh.IsValid()
					|| !GCachedCelestialAltarAstrolabeMesh.IsValid()
					|| !GCachedSingularityForgeNebulaCoreMesh.IsValid()
					|| !GCachedSingularityForgeRingsMesh.IsValid()
					|| !GCachedAstralGateHaloMesh.IsValid()
					|| !GCachedLeyWellResonatorPlungerMesh.IsValid()
					|| !GCachedLeyLineExtractorBeamMesh.IsValid()
					|| !GCachedLeyLineExtractorRodMesh.IsValid()
					|| !GCachedLeyLineExtractorPitmanMesh.IsValid()
					|| !GCachedLeyLineExtractorFlywheelsMesh.IsValid()
					|| !GCachedAlchemicalBottlerCarouselMesh.IsValid()
					|| !GCachedAetherCombustionEngineFlywheelsMesh.IsValid()
					|| !GCachedGeothermalVentTapFlywheelsMesh.IsValid()
					|| !GCachedBrassFoundryBellowsMesh.IsValid()
					|| !GCachedCobbleGearMasonTopWheelMesh.IsValid()
					|| !GCachedCobbleGearMasonFlywheelMesh.IsValid()
					|| !GCachedCobbleGearMasonGearBigMesh.IsValid()
					|| !GCachedCobbleGearMasonPressRamMesh.IsValid()
					|| !GCachedTimberSawmillFlywheelMesh.IsValid()
					|| !GCachedTimberSawmillPressRamMesh.IsValid()
					|| !GCachedTimberAugerMk1BitMesh.IsValid()
					|| !GCachedStoneBloomeryBellowsMesh.IsValid())
				{
					ApplySpirePhaseVisualCaches();
				}
				const UStaticMesh* MainMesh = Resolved->ReplacementMesh.Get();
				if (Resolved->Id == kStoneBloomeryId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_StoneBloomeryBellows")),
						GCachedStoneBloomeryBellowsMesh.Get(),
						FVector(1.42, -0.20, 1.38),
						EAnimatedVisualKind::StoneBloomeryBellows,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::StoneBloomery, MainMesh);
				}
				else if (Resolved->Id == kTimberSawmillId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_TimberSawmillFlywheel")),
						GCachedTimberSawmillFlywheelMesh.Get(),
						FVector(-2.56, 0.0, 3.25),
						EAnimatedVisualKind::TimberSawmillFlywheel,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_TimberSawmillPressRam")),
						GCachedTimberSawmillPressRamMesh.Get(),
						FVector(0.0, 0.0, 2.08),
						EAnimatedVisualKind::TimberSawmillPressRam,
						MainMesh);
				}
				else if (Resolved->Id == kHearthBurnerId)
				{
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::HearthBurner, MainMesh);
				}
				else if (Resolved->Id == kTimberAugerMk1Id)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_TimberAugerMk1Bit")),
						GCachedTimberAugerMk1BitMesh.Get(),
						FVector(0.0, 0.0, 0.0),
						EAnimatedVisualKind::TimberAugerMk1Bit,
						MainMesh);
				}
				else if (Resolved->Id == kCobbleGearMasonId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_CobbleGearMasonTopWheel")),
						GCachedCobbleGearMasonTopWheelMesh.Get(),
						FVector(0.0, 0.0, 7.82),
						EAnimatedVisualKind::CobbleGearMasonTopWheel,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_CobbleGearMasonFlywheel")),
						GCachedCobbleGearMasonFlywheelMesh.Get(),
						FVector(3.98, 0.0, 3.80),
						EAnimatedVisualKind::CobbleGearMasonFlywheel,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_CobbleGearMasonGearBig")),
						GCachedCobbleGearMasonGearBigMesh.Get(),
						FVector(-3.96, -1.85, 3.15),
						EAnimatedVisualKind::CobbleGearMasonGearBig,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_CobbleGearMasonPressRam")),
						GCachedCobbleGearMasonPressRamMesh.Get(),
						FVector(0.0, 0.0, 3.35),
						EAnimatedVisualKind::CobbleGearMasonPressRam,
						MainMesh);
				}
				else if (Resolved->Id == kBrassFoundryId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_BrassFoundryBellows")),
						GCachedBrassFoundryBellowsMesh.Get(),
						FVector(-2.72, -0.15, 3.75),
						EAnimatedVisualKind::BrassFoundryBellows,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::BrassFoundry, MainMesh);
				}
				else if (Resolved->Id == kWaterWheelPumpId)
				{
					SuppressWaterPumpFloatingVfx(Buildable);
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_WaterWheelPumpWheel")),
						GCachedWaterWheelPumpWheelMesh.Get(),
						FVector(345.0, 140.0, 250.0),
						EAnimatedVisualKind::WaterWheelPumpWheel);
				}
				else if (Resolved->Id == kGrandAssemblerId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_GrandAssemblerCams")),
						GCachedGrandAssemblerCamsMesh.Get(),
						FVector(0.0, 0.0, 740.0),
						EAnimatedVisualKind::GrandAssemblerCams);
				}
				else if (Resolved->Id == kDeepCoreDrillId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_DeepCoreDrillBit")),
						GCachedDeepCoreDrillBitMesh.Get(),
						FVector(0.0, 0.0, 260.0),
						EAnimatedVisualKind::DeepCoreDrillBit);
				}
				else if (Resolved->Id == kAetherCapacitorId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_AetherCapacitorRotor")),
						GCachedAetherCapacitorRotorMesh.Get(),
						FVector(0.0, 0.0, 560.0),
						EAnimatedVisualKind::AetherCapacitorRotor);
				}
				else if (Resolved->Id == kLeyLineExtractorId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_LeyLineExtractorBeam")),
						GCachedLeyLineExtractorBeamMesh.Get(),
						FVector(0.0, 1.65, 16.05),
						EAnimatedVisualKind::LeyLineExtractorBeam,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_LeyLineExtractorRod")),
						GCachedLeyLineExtractorRodMesh.Get(),
						FVector(0.0, 0.55, 11.65),
						EAnimatedVisualKind::LeyLineExtractorRod,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_LeyLineExtractorPitman")),
						GCachedLeyLineExtractorPitmanMesh.Get(),
						FVector(0.0, 4.25, 10.90),
						EAnimatedVisualKind::LeyLineExtractorPitman,
						MainMesh);
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_LeyLineExtractorFlywheels")),
						GCachedLeyLineExtractorFlywheelsMesh.Get(),
						FVector(0.0, 4.25, 5.75),
						EAnimatedVisualKind::LeyLineExtractorFlywheels,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::LeyLineExtractor, MainMesh);
				}
				else if (Resolved->Id == kDistillationAlembicId)
				{
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::DistillationAlembic, MainMesh);
				}
				else if (Resolved->Id == kAlchemicalBottlerId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_AlchemicalBottlerCarousel")),
						GCachedAlchemicalBottlerCarouselMesh.Get(),
						FVector(0.0, 0.0, 0.0),
						EAnimatedVisualKind::AlchemicalBottlerCarousel,
						MainMesh);
				}
				else if (Resolved->Id == kAetherCombustionEngineId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_AetherCombustionEngineFlywheels")),
						GCachedAetherCombustionEngineFlywheelsMesh.Get(),
						FVector(0.0, 0.0, 6.50),
						EAnimatedVisualKind::AetherCombustionEngineFlywheels,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::AetherCombustionEngine, MainMesh);
				}
				else if (Resolved->Id == kGeothermalVentTapId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_GeothermalVentTapFlywheels")),
						GCachedGeothermalVentTapFlywheelsMesh.Get(),
						FVector(1.85, 0.0, 11.60),
						EAnimatedVisualKind::GeothermalVentTapFlywheels,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::GeothermalVentTap, MainMesh);
				}
				else if (Resolved->Id == kScryingSpireId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_ScryingSpireCrown")),
						GCachedScryingSpireCrownMesh.Get(),
						FVector(0.0, 0.0, 10400.0),
						EAnimatedVisualKind::ScryingSpireCrown);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::ScryingSpire, MainMesh);
				}
				else if (Resolved->Id == kPowerAugmenterId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_PowerAugmenterCore")),
						GCachedPowerAugmenterCoreMesh.Get(),
						FVector(0.0, 0.0, 1130.0),
						EAnimatedVisualKind::PowerAugmenterCore);
				}
				else if (Resolved->Id == kCalcinatorId)
				{
					SuppressBlenderLiquidAndVfx(Buildable);
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_CalcinatorAgitator")),
						GCachedCalcinatorAgitatorMesh.Get(),
						FVector(0.0, 0.0, 0.0),
						EAnimatedVisualKind::CalcinatorAgitator);
				}
				else if (Resolved->Id == kManaCoreId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_ManaCoreRing")),
						GCachedManaCoreReactorRingMesh.Get(),
						FVector(0.0, 0.0, 3920.0),
						EAnimatedVisualKind::ManaCoreRing);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::ManaCoreReactor, MainMesh);
				}
				else if (Resolved->Id == kDeepBoreMk3Id)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_DeepBoreMk3Bit")),
						GCachedDeepBoreMk3BitMesh.Get(),
						FVector(0.0, 0.0, 50.0),
						EAnimatedVisualKind::DeepBoreMk3Bit);
				}
				else if (Resolved->Id == kMonolithId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_MonolithRing")),
						GCachedMonolithRingMesh.Get(),
						FVector(1130.0, 0.0, 2450.0),
						EAnimatedVisualKind::MonolithRing);
					AttachOrSyncMonolithElectricShow(Buildable);
				}
				else if (Resolved->Id == kLeyWellResonatorId)
				{
					AttachAnimatedPartInMeshSpace(
						Buildable,
						FName(TEXT("FF_Anim_LeyWellResonatorPlunger")),
						GCachedLeyWellResonatorPlungerMesh.Get(),
						FVector(0.0, 0.0, 0.0),
						EAnimatedVisualKind::LeyWellResonatorPlunger,
						MainMesh);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::LeyWellResonator, MainMesh);
				}
				else if (Resolved->Id == kCelestialAltarId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_CelestialAltarAstrolabe")),
						GCachedCelestialAltarAstrolabeMesh.Get(),
						FVector(0.0, 0.0, 760.0),
						EAnimatedVisualKind::CelestialAltarAstrolabe);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::CelestialAltar, MainMesh);
				}
				else if (Resolved->Id == kSingularityForgeId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_SingularityForgeNebulaCore")),
						GCachedSingularityForgeNebulaCoreMesh.Get(),
						FVector(0.0, 0.0, 1050.0),
						EAnimatedVisualKind::SingularityForgeNebulaCore);
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_SingularityForgeRings")),
						GCachedSingularityForgeRingsMesh.Get(),
						FVector(0.0, 0.0, 1050.0),
						EAnimatedVisualKind::SingularityForgeRings);
					AttachOrSyncBuildingVfxShow(Buildable, EBuildingVfxKind::SingularityForge, MainMesh);
				}
				else if (Resolved->Id == kMainAstralGateId || Resolved->Id == kSatelliteAstralGateId)
				{
					AttachOrSyncAnimatedComponent(
						Buildable,
						FName(TEXT("FF_Anim_AstralGateHalo")),
						GCachedAstralGateHaloMesh.Get(),
						FVector(125.0, 0.0, 395.0),
						EAnimatedVisualKind::AstralGateHalo);
				}
			}
		}
	}
#endif

	if (AFGBuildableRailroadSignal* Signal = Cast<AFGBuildableRailroadSignal>(Buildable))
	{
		PatchRailroadSignalVisuals(Signal);
	}

	if (Resolved->Id == FName(TEXT("Stage3_PipeSightRing")))
	{
		if (AFGBuildablePipelineFlowIndicator* FlowInd = Cast<AFGBuildablePipelineFlowIndicator>(Buildable))
		{
			if (IsValid(FlowInd->mIndicatorComponent))
			{
				PatchStaticMeshComponent(FlowInd->mIndicatorComponent, *Resolved);
				FlowInd->mIndicatorComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				FlowInd->mIndicatorComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
				FlowInd->mIndicatorComponent->SetGenerateOverlapEvents(false);
			}
		}
	}
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		AttachFluidVisualsIfApplicable(Buildable, Resolved->Id);
	}
#endif

	PatchBlueprintDesignerMeshes(Buildable, *Resolved);

	if (AFGBuildableSpaceElevator* Elevator = Cast<AFGBuildableSpaceElevator>(Buildable))
	{
		ApplySpirePhaseVisualCaches();
		if (AFGGamePhaseManager* PhaseMgr = AFGGamePhaseManager::Get(Elevator->GetWorld()))
		{
			const UFGGamePhase* CurrentPhase = PhaseMgr->GetCurrentGamePhase();
			ApplySpirePhaseVisual(Elevator, CurrentPhase);
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				EnsureVisualAnimTickerStarted();
				GTrackedSpireBuildEffects.Add(Elevator, Elevator->IsPlayingBuildEffect());
				RefreshSkyRunicCircles(Elevator->GetWorld(), CurrentPhase);
			}
#endif
		}
		else
		{
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				EnsureVisualAnimTickerStarted();
				GTrackedSpireBuildEffects.Add(Elevator, Elevator->IsPlayingBuildEffect());
				RefreshSkyRunicCircles(Elevator->GetWorld(), nullptr);
			}
#endif
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !Resolved->bBlockVanillaColoring)
	{
		Buildable->ApplyMeshPrimitiveData(Buildable->GetCustomizationData_Native());
	}
#endif
}

#if !UE_SERVER
bool FFantisVisualPatcher::EnsureObjectScannerReskinMaterials()
{
	if (GCachedObjectScannerReskinMID_3P.IsValid() && GCachedObjectScannerReskinMID_1P.IsValid())
	{
		return true;
	}

	auto LoadKeepTexture = [](const TCHAR* AssetPath, TWeakObjectPtr<UTexture2D>& OutCache) -> UTexture2D*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UTexture2D* Loaded = LoadObject<UTexture2D>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load ObjectScanner texture '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		OutCache = Loaded;
		return Loaded;
	};

	UTexture2D* TexBC = LoadKeepTexture(
		TEXT("/FantisFactory/MAM/Equipment/Textures/T_FF_ObjectScanner_BC.T_FF_ObjectScanner_BC"),
		GCachedObjectScannerBC);
	UTexture2D* TexN = LoadKeepTexture(
		TEXT("/FantisFactory/MAM/Equipment/Textures/T_FF_ObjectScanner_N.T_FF_ObjectScanner_N"),
		GCachedObjectScannerN);
	UTexture2D* TexAOMasks = LoadKeepTexture(
		TEXT("/FantisFactory/MAM/Equipment/Textures/T_FF_ObjectScanner_AOMasks.T_FF_ObjectScanner_AOMasks"),
		GCachedObjectScannerAOMasks);
	UTexture2D* TexRefl = LoadKeepTexture(
		TEXT("/FantisFactory/MAM/Equipment/Textures/T_FF_ObjectScanner_Refl.T_FF_ObjectScanner_Refl"),
		GCachedObjectScannerRefl);
	if (!IsValid(TexBC) || !IsValid(TexN) || !IsValid(TexAOMasks) || !IsValid(TexRefl))
	{
		return false;
	}

	auto CreateKeepReskinMID = [&](const TCHAR* BaseMatPath, TWeakObjectPtr<UMaterialInstanceDynamic>& OutMID) -> UMaterialInstanceDynamic*
	{
		if (OutMID.IsValid())
		{
			return OutMID.Get();
		}
		UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, BaseMatPath);
		if (!IsValid(BaseMat))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load vanilla ObjectScanner material '%s'."), BaseMatPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(BaseMat);
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BaseMat, GetTransientPackage());
		if (!IsValid(MID))
		{
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(MID);
		MID->SetTextureParameterValue(FName(TEXT("Albedo")), TexBC);
		MID->SetTextureParameterValue(FName(TEXT("Normal")), TexN);
		MID->SetTextureParameterValue(FName(TEXT("AOMasks")), TexAOMasks);
		MID->SetTextureParameterValue(FName(TEXT("ReflectionMap")), TexRefl);
		MID->SetVectorParameterValue(FName(TEXT("Emissive Color")), FLinearColor(1.80f, 0.95f, 0.18f, 1.0f));
		MID->SetScalarParameterValue(FName(TEXT("Emissive Strenght")), 2.4f);
		OutMID = MID;
		return MID;
	};

	UMaterialInstanceDynamic* MID_3P = CreateKeepReskinMID(
		TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Material/MI_ObjectScanner_01.MI_ObjectScanner_01"),
		GCachedObjectScannerReskinMID_3P);
	UMaterialInstanceDynamic* MID_1P = CreateKeepReskinMID(
		TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Material/MI_ObjectScanner_01_1p.MI_ObjectScanner_01_1p"),
		GCachedObjectScannerReskinMID_1P);
	if (!IsValid(MID_3P) || !IsValid(MID_1P))
	{
		return false;
	}

	// Patch Equip_ObjectScanner_C CDO first-person material slot 0 only (keep GlassMat [1] & ScreenMat [2] intact).
	if (UClass* ScannerBPClass = LoadClass<AFGEquipment>(nullptr, TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Equip_ObjectScanner.Equip_ObjectScanner_C")))
	{
		if (AFGEquipment* ScannerCDO = Cast<AFGEquipment>(ScannerBPClass->GetDefaultObject()))
		{
			if (FFirstPersonMaterialArray* FpEntry = ScannerCDO->mComponentNameToFirstPersonMaterials.Find(FName(TEXT("ScannerSkeletalMesh"))))
			{
				if (FpEntry->FirstPersonMaterials.Num() > 0)
				{
					FpEntry->FirstPersonMaterials[0] = MID_1P;
				}
			}
		}
	}

	// Patch vanilla CrystalScanner conveyor/dropped static mesh slot "ObjectScanner" only (preserve GlassMat & ScreenMat).
	if (UStaticMesh* CrystalScanner = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Mesh/CrystalScanner.CrystalScanner")))
	{
		FFantisFactoryModule::KeepAssetAlive(CrystalScanner);
		TArray<FStaticMaterial>& StaticMats = CrystalScanner->GetStaticMaterials();
		for (FStaticMaterial& Slot : StaticMats)
		{
			const bool bIsBodySlot = (Slot.MaterialSlotName == FName(TEXT("ObjectScanner")))
				|| (IsValid(Slot.MaterialInterface) && Slot.MaterialInterface->GetName().Contains(TEXT("MI_ObjectScanner"), ESearchCase::IgnoreCase));
			if (bIsBodySlot)
			{
				Slot.MaterialInterface = MID_3P;
			}
		}
	}

	return true;
}

bool FFantisVisualPatcher::EnsurePioneerGloveReskinMaterials()
{
	if (GCachedPioneerGloveReskinMID_3P.IsValid() && GCachedPioneerGloveReskinMID_1P.IsValid())
	{
		return true;
	}

	auto LoadKeepTexture = [](const TCHAR* AssetPath, TWeakObjectPtr<UTexture2D>& OutCache) -> UTexture2D*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UTexture2D* Loaded = LoadObject<UTexture2D>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load ArtificerGlove texture '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		OutCache = Loaded;
		return Loaded;
	};

	UTexture2D* TexBC = LoadKeepTexture(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_ArtificerGlove_BC.T_FF_ArtificerGlove_BC"),
		GCachedPioneerGloveBC);
	UTexture2D* TexN = LoadKeepTexture(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_ArtificerGlove_N.T_FF_ArtificerGlove_N"),
		GCachedPioneerGloveN);
	UTexture2D* TexMREA = LoadKeepTexture(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_ArtificerGlove_MREA.T_FF_ArtificerGlove_MREA"),
		GCachedPioneerGloveMREA);
	UTexture2D* TexIDMask = LoadKeepTexture(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_ArtificerGlove_IDMask.T_FF_ArtificerGlove_IDMask"),
		GCachedPioneerGloveIDMask);
	if (!IsValid(TexBC) || !IsValid(TexN) || !IsValid(TexMREA) || !IsValid(TexIDMask))
	{
		return false;
	}

	auto CreateKeepGloveMID = [&](const TCHAR* BaseMatPath, TWeakObjectPtr<UMaterialInstanceDynamic>& OutMID) -> UMaterialInstanceDynamic*
	{
		if (OutMID.IsValid())
		{
			return OutMID.Get();
		}
		UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, BaseMatPath);
		if (!IsValid(BaseMat))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load vanilla Pioneer glove material '%s'."), BaseMatPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(BaseMat);
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BaseMat, GetTransientPackage());
		if (!IsValid(MID))
		{
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(MID);
		MID->SetTextureParameterValue(FName(TEXT("Albedo")), TexBC);
		MID->SetTextureParameterValue(FName(TEXT("Normal")), TexN);
		MID->SetTextureParameterValue(FName(TEXT("ReflectionMap")), TexMREA);
		MID->SetTextureParameterValue(FName(TEXT("ID Mask")), TexIDMask);
		MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), FLinearColor(0.15f, 0.85f, 1.15f, 1.0f));
		MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), 1.6f);
		OutMID = MID;
		return MID;
	};

	UMaterialInstanceDynamic* MID_3P = CreateKeepGloveMID(
		TEXT("/Game/FactoryGame/Character/Player/Material/Pioneer_material/MI_Pioneer_Gloves.MI_Pioneer_Gloves"),
		GCachedPioneerGloveReskinMID_3P);
	UMaterialInstanceDynamic* MID_1P = CreateKeepGloveMID(
		TEXT("/Game/FactoryGame/Character/Player/Material/Pioneer_material/MI_Pioneer_Gloves_1P.MI_Pioneer_Gloves_1P"),
		GCachedPioneerGloveReskinMID_1P);
	if (!IsValid(MID_3P) || !IsValid(MID_1P))
	{
		return false;
	}

	if (UClass* PlayerBPClass = LoadClass<AFGCharacterPlayer>(nullptr, TEXT("/Game/FactoryGame/Character/Player/Char_Player.Char_Player_C")))
	{
		if (AFGCharacterPlayer* PlayerCDO = Cast<AFGCharacterPlayer>(PlayerBPClass->GetDefaultObject()))
		{
			auto PatchCDOSlot = [](USkeletalMeshComponent* SkelComp, UMaterialInstanceDynamic* TargetMID)
			{
				if (!IsValid(SkelComp))
				{
					return;
				}
				int32 GloveSlot = SkelComp->GetMaterialIndex(FName(TEXT("PioneerGlove_01")));
				if (GloveSlot == INDEX_NONE && SkelComp->GetNumMaterials() > 1)
				{
					GloveSlot = 1;
				}
				if (GloveSlot != INDEX_NONE)
				{
					SkelComp->SetMaterial(GloveSlot, TargetMID);
				}
			};
			PatchCDOSlot(PlayerCDO->GetMesh1P(), MID_1P);
			PatchCDOSlot(PlayerCDO->Get3PMesh(), MID_3P);
		}
	}

	return true;
}

namespace
{
UTexture2D* LoadKeepEquipmentTexture2D(
	const TCHAR* AssetPath,
	TWeakObjectPtr<UTexture2D>& OutCache,
	const TCHAR* ContextLabel)
{
	if (OutCache.IsValid())
	{
		return OutCache.Get();
	}
	UTexture2D* Loaded = LoadObject<UTexture2D>(nullptr, AssetPath);
	if (!IsValid(Loaded))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load %s texture '%s'."), ContextLabel, AssetPath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	OutCache = Loaded;
	return Loaded;
}

UMaterialInstanceDynamic* CreateEquipmentPaniniMID(
	const TCHAR* PrimaryBasePath,
	const TCHAR* FallbackBasePath,
	UTexture2D* TexBC,
	UTexture2D* TexN,
	UTexture2D* TexAOMasks,
	UTexture2D* TexRefl,
	const FLinearColor& EmissiveColor,
	const float EmissiveStrength)
{
	UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, PrimaryBasePath);
	if (!IsValid(BaseMat) && FallbackBasePath != nullptr)
	{
		BaseMat = LoadObject<UMaterialInterface>(nullptr, FallbackBasePath);
	}
	if (!IsValid(BaseMat))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load equipment base material '%s'."), PrimaryBasePath);
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(BaseMat);

	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BaseMat, GetTransientPackage());
	if (!IsValid(MID))
	{
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(MID);
	MID->SetTextureParameterValue(FName(TEXT("Albedo")), TexBC);
	MID->SetTextureParameterValue(FName(TEXT("Normal")), TexN);
	MID->SetTextureParameterValue(FName(TEXT("AOMasks")), TexAOMasks);
	MID->SetTextureParameterValue(FName(TEXT("ReflectionMap")), TexRefl);
	MID->SetVectorParameterValue(FName(TEXT("Emissive Color")), EmissiveColor);
	MID->SetScalarParameterValue(FName(TEXT("Emissive Strenght")), EmissiveStrength);
	MID->SetScalarParameterValue(FName(TEXT("HasPower")), 1.0f);
	return MID;
}
} // namespace

bool FFantisVisualPatcher::EnsureHoverGrip1PMaterial()
{
	if (GCachedHoverGrip1PMID.IsValid())
	{
		return true;
	}

	UTexture2D* TexBC = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_HoverGrip_BC.T_FF_HoverGrip_BC"),
		GCachedHoverGripBC,
		TEXT("HoverGrip"));
	UTexture2D* TexN = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_HoverGrip_N.T_FF_HoverGrip_N"),
		GCachedHoverGripN,
		TEXT("HoverGrip"));
	UTexture2D* TexAOMasks = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_HoverGrip_AOMasks.T_FF_HoverGrip_AOMasks"),
		GCachedHoverGripAOMasks,
		TEXT("HoverGrip"));
	UTexture2D* TexRefl = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier07/Equipment/Textures/T_FF_HoverGrip_Refl.T_FF_HoverGrip_Refl"),
		GCachedHoverGripRefl,
		TEXT("HoverGrip"));
	if (!IsValid(TexBC) || !IsValid(TexN) || !IsValid(TexAOMasks) || !IsValid(TexRefl))
	{
		return false;
	}

	UMaterialInstanceDynamic* MID = CreateEquipmentPaniniMID(
		TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Material/MI_ObjectScanner_01_1p.MI_ObjectScanner_01_1p"),
		TEXT("/Game/FactoryGame/Equipment/HoverPack/Material/MI_HoverPackController_01_1P.MI_HoverPackController_01_1P"),
		TexBC,
		TexN,
		TexAOMasks,
		TexRefl,
		FLinearColor(0.18f, 0.92f, 1.35f, 1.0f),
		4.0f);
	if (!IsValid(MID))
	{
		return false;
	}
	GCachedHoverGrip1PMID = MID;
	return true;
}

bool FFantisVisualPatcher::EnsureArcaneArquebusMaterials()
{
	if (GCachedArcaneArquebusMID_1P.IsValid() && GCachedArcaneArquebusMID_3P.IsValid())
	{
		return true;
	}

	UTexture2D* TexBC = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier05/Equipment/Textures/T_FF_ArcaneArquebus_BC.T_FF_ArcaneArquebus_BC"),
		GCachedArcaneArquebusBC,
		TEXT("ArcaneArquebus"));
	UTexture2D* TexN = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier05/Equipment/Textures/T_FF_ArcaneArquebus_N.T_FF_ArcaneArquebus_N"),
		GCachedArcaneArquebusN,
		TEXT("ArcaneArquebus"));
	UTexture2D* TexAOMasks = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier05/Equipment/Textures/T_FF_ArcaneArquebus_AOMasks.T_FF_ArcaneArquebus_AOMasks"),
		GCachedArcaneArquebusAOMasks,
		TEXT("ArcaneArquebus"));
	UTexture2D* TexRefl = LoadKeepEquipmentTexture2D(
		TEXT("/FantisFactory/Tier05/Equipment/Textures/T_FF_ArcaneArquebus_Refl.T_FF_ArcaneArquebus_Refl"),
		GCachedArcaneArquebusRefl,
		TEXT("ArcaneArquebus"));
	if (!IsValid(TexBC) || !IsValid(TexN) || !IsValid(TexAOMasks) || !IsValid(TexRefl))
	{
		return false;
	}

	const FLinearColor EmissiveColor(0.14f, 0.82f, 1.25f, 1.0f);
	if (!GCachedArcaneArquebusMID_1P.IsValid())
	{
		GCachedArcaneArquebusMID_1P = CreateEquipmentPaniniMID(
			TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Material/MI_ObjectScanner_01_1p.MI_ObjectScanner_01_1p"),
			nullptr,
			TexBC,
			TexN,
			TexAOMasks,
			TexRefl,
			EmissiveColor,
			4.0f);
	}
	if (!GCachedArcaneArquebusMID_3P.IsValid())
	{
		GCachedArcaneArquebusMID_3P = CreateEquipmentPaniniMID(
			TEXT("/Game/FactoryGame/Equipment/ObjectScanner/Material/MI_ObjectScanner_01.MI_ObjectScanner_01"),
			nullptr,
			TexBC,
			TexN,
			TexAOMasks,
			TexRefl,
			EmissiveColor,
			4.0f);
	}
	return GCachedArcaneArquebusMID_1P.IsValid() && GCachedArcaneArquebusMID_3P.IsValid();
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
	UStaticMesh* WardingRodMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_WardingRod.SM_FF_WardingRod"),
		GCachedWardingRodMesh);
	UStaticMesh* ThunderMaulMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier03/Equipment/SM_FF_ThunderMaul.SM_FF_ThunderMaul"),
		GCachedThunderMaulMesh);
	UStaticMesh* DredgeMesh = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_HandDredgeRig.SM_FF_HandDredgeRig"),
		GCachedHandDredgeRigMesh);
	// Hand-held (first/third person) Portable Miner uses the smaller item-scale rig; optional, never blocks the cache flag.
	LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier00/Items/SM_FF_HandDredgeRig_Item.SM_FF_HandDredgeRig_Item"),
		GCachedHandDredgeRigItemMesh);

	// Scholar's Study (MAM) Tier 0-4 equipment meshes (Wave 3) + ObjectScanner body reskin MIDs
	UStaticMesh* BoltLauncher = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_IronBoltLauncher.SM_FF_IronBoltLauncher"),
		GCachedIronBoltLauncherMesh);
	const bool bObjectScannerReskinOk = EnsureObjectScannerReskinMaterials();
	UStaticMesh* AlchDetonator = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_AlchemicalDetonator.SM_FF_AlchemicalDetonator"),
		GCachedAlchemicalDetonatorMesh);
	UStaticMesh* BrassZipline = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_BrassPulleyZipline.SM_FF_BrassPulleyZipline"),
		GCachedBrassPulleyZiplineMesh);
	UStaticMesh* HerbalElixir = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_HerbalElixirFlask.SM_FF_HerbalElixirFlask"),
		GCachedHerbalElixirFlaskMesh);
	UStaticMesh* PlagueMask = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_PlagueDoctorMask.SM_FF_PlagueDoctorMask"),
		GCachedPlagueDoctorMaskMesh);
	UStaticMesh* SpringGreave = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_SpringGreave.SM_FF_SpringGreave"),
		GCachedSpringGreaveMesh);
	UStaticMesh* AetherWings = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier05/Equipment/SM_FF_AetherWingHarness.SM_FF_AetherWingHarness"),
		GCachedAetherWingHarnessMesh);
	UStaticMesh* ArcaneArquebus = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier05/Equipment/SM_FF_ArcaneArquebus.SM_FF_ArcaneArquebus"),
		GCachedArcaneArquebusMesh);
	const bool bPioneerGlovesOk = EnsurePioneerGloveReskinMaterials();
	const bool bHoverGripMatOk = EnsureHoverGrip1PMaterial();
	const bool bArcaneArquebusMatOk = EnsureArcaneArquebusMaterials();
	UStaticMesh* HoverCloak = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier07/Equipment/SM_FF_ArcaneHoverCloak.SM_FF_ArcaneHoverCloak"),
		GCachedArcaneHoverCloakMesh);
	UStaticMesh* HoverGripL = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier07/Equipment/SM_FF_HoverGrip_L.SM_FF_HoverGrip_L"),
		GCachedHoverGripLeftMesh);
	UStaticMesh* HoverGripR = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier07/Equipment/SM_FF_HoverGrip_R.SM_FF_HoverGrip_R"),
		GCachedHoverGripRightMesh);
	UStaticMesh* SteamTimberSaw = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Tier03/Equipment/SM_FF_SteamTimberSaw.SM_FF_SteamTimberSaw"),
		GCachedSteamTimberSawMesh);
	UStaticMesh* BardicBoombox = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/Shop/Equipment/SM_FF_BardicBoombox.SM_FF_BardicBoombox"),
		GCachedBardicBoomboxMesh);
	UStaticMesh* OrbFireball = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_Orb_Fireball.SM_FF_Orb_Fireball"),
		GCachedOrbFireballMesh);
	UStaticMesh* OrbVenom = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_Orb_Venom.SM_FF_Orb_Venom"),
		GCachedOrbVenomMesh);
	UStaticMesh* OrbTempest = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_Orb_Tempest.SM_FF_Orb_Tempest"),
		GCachedOrbTempestMesh);
	UStaticMesh* OrbCluster = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_Orb_Cluster.SM_FF_Orb_Cluster"),
		GCachedOrbClusterMesh);
	UStaticMesh* OrbNova = LoadKeepEquipmentMesh(
		TEXT("/FantisFactory/MAM/Equipment/SM_FF_Orb_Nova.SM_FF_Orb_Nova"),
		GCachedOrbNovaMesh);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_CometTrail.SM_FF_Spell_CometTrail"),
		GCachedSpellCometTrailMesh);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_RuneHalo.SM_FF_Spell_RuneHalo"),
		GCachedSpellRuneHaloMesh);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_SparkMote.SM_FF_Spell_SparkMote"),
		GCachedSpellSparkMoteMesh);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/M_FF_EmberGlow.M_FF_EmberGlow"),
		GCachedMatEmberGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_EmeraldRuneGlow.MI_FF_EmeraldRuneGlow"),
		GCachedMatEmeraldGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_ArcaneCyanGlow.MI_FF_ArcaneCyanGlow"),
		GCachedMatArcaneCyanGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_RubyBerryGlow.MI_FF_RubyBerryGlow"),
		GCachedMatRubyBerryGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_SunGoldGlow.MI_FF_SunGoldGlow"),
		GCachedMatSunGoldGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_AstralVioletGlow.MI_FF_AstralVioletGlow"),
		GCachedMatAstralVioletGlow);
	LoadKeepSpellAsset(
		TEXT("/FantisFactory/Materials/MI_FF_CelestialStarlightGlow.MI_FF_CelestialStarlightGlow"),
		GCachedMatStarlightGlow);

	ApplyNobeliskProjectileOverrides();

	if (GEngine != nullptr)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (UWorld* World = Ctx.World(); IsValid(World) && World->IsGameWorld())
			{
				for (TActorIterator<AFGCharacterPlayer> It(World); It; ++It)
				{
					PatchPioneerHandsVisuals(*It);
				}
				for (TActorIterator<AFGHoverPack> It(World); It; ++It)
				{
					PatchHoverPack1PVisuals(*It);
				}
				for (TActorIterator<AFGBoomBoxPlayer> It(World); It; ++It)
				{
					PatchBoomBoxPlayerVisuals(*It);
				}
				for (TActorIterator<AFGWeapon> It(World); It; ++It)
				{
					AFGWeapon* Weapon = *It;
					if (IsValid(Weapon))
					{
						const FString WeaponClassName = Weapon->GetClass()->GetName();
						if (WeaponClassName.Contains(TEXT("NobeliskDetonator"), ESearchCase::IgnoreCase)
							|| WeaponClassName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase))
						{
							PatchMamEquipmentVisuals(Weapon, Weapon->IsEquipped() && !Weapon->IsHidden());
						}
					}
				}
				for (TActorIterator<AFGProjectile> It(World); It; ++It)
				{
					PatchNobeliskProjectileActor(*It);
				}
			}
		}
	}

	return IsValid(StaffMesh) && IsValid(WardingRodMesh) && IsValid(ThunderMaulMesh) && IsValid(DredgeMesh)
		&& IsValid(BoltLauncher) && bObjectScannerReskinOk && bPioneerGlovesOk && IsValid(AlchDetonator)
		&& IsValid(BrassZipline) && IsValid(HerbalElixir) && IsValid(PlagueMask) && IsValid(SpringGreave)
		&& IsValid(AetherWings) && IsValid(ArcaneArquebus) && IsValid(HoverCloak)
		&& IsValid(HoverGripL) && IsValid(HoverGripR) && bHoverGripMatOk && bArcaneArquebusMatOk && IsValid(SteamTimberSaw)
		&& IsValid(BardicBoombox) && IsValid(OrbFireball) && IsValid(OrbVenom)
		&& IsValid(OrbTempest) && IsValid(OrbCluster) && IsValid(OrbNova);
}

void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun* BuildGun, bool bEnsureReplacementVisible)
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

	const FName StaffTag(TEXT("FF_ArchitectsStaffMesh"));
	const bool bShowStaff = ShouldShowEquipmentReplacement(BuildGun, bEnsureReplacementVisible);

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
		const FString CompName = SkelComp->GetName();

		if (SkelName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase)
			|| SkelName.Contains(TEXT("TrinketChain"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("TrinketChain"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
			continue;
		}

		if (SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("BuildGun_Skl"), ESearchCase::IgnoreCase))
		{
			ReplaceWeaponSkelWithStaticMesh(
				BuildGun,
				SkelComp,
				FName(TEXT("handle")),
				StaffTag,
				StaffMesh,
				bShowStaff);
		}
	}

	// Hide vanilla BuildGun floating hologram screen meshes (HoloFP / Holo3P) and trinkets across Build & Dismantle states
	TArray<UStaticMeshComponent*> StaticComponents;
	BuildGun->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC) || SMC->ComponentTags.Contains(StaffTag))
		{
			continue;
		}
		const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
		const FString CompName = SMC->GetName();
		const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
		if (CompName.Contains(TEXT("Holo"), ESearchCase::IgnoreCase)
			|| StaticName.Contains(TEXT("BuildgunHolo"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("Trinket"), ESearchCase::IgnoreCase)
			|| StaticName.Contains(TEXT("Trinket"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SMC);
		}
	}
}

void FFantisVisualPatcher::PatchWardingRodVisuals(AFGEquipmentStunSpear* StunSpear, bool bEnsureReplacementVisible)
{
	if (!IsValid(StunSpear) || IsRunningDedicatedServer())
	{
		return;
	}

	const FString ClassName = StunSpear->GetClass()->GetName();
	// Never alter seasonal FICSMAS CandyCaneBasher (subclasses Equip_StunSpear).
	if (ClassName.Contains(TEXT("CandyCane"), ESearchCase::IgnoreCase))
	{
		return;
	}

	const bool bIsShockShankClass = ClassName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase);
	const bool bIsStunSpearClass = !bIsShockShankClass && ClassName.Contains(TEXT("StunSpear"), ESearchCase::IgnoreCase);
	if (!bIsShockShankClass && !bIsStunSpearClass)
	{
		return;
	}

	if (!GCachedWardingRodMesh.IsValid() || !GCachedThunderMaulMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* TargetMesh = bIsShockShankClass ? GCachedWardingRodMesh.Get() : GCachedThunderMaulMesh.Get();
	if (!IsValid(TargetMesh))
	{
		return;
	}

	const FName RodTag(TEXT("FF_WardingRodMesh"));
	const FName MaulTag(TEXT("FF_ThunderMaulMesh"));
	const FName TargetTag = bIsShockShankClass ? RodTag : MaulTag;
	const bool bShowWeapon = ShouldShowEquipmentReplacement(StunSpear, bEnsureReplacementVisible);

	TArray<USkeletalMeshComponent*> SkelComponents;
	StunSpear->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();

		if (bIsStunSpearClass
			&& (SkelName.Contains(TEXT("TrinketChain"), ESearchCase::IgnoreCase)
				|| CompName.Contains(TEXT("TrinketChain"), ESearchCase::IgnoreCase)))
		{
			HideMeshRenderPassOnly(SkelComp);
			continue;
		}

		if ((bIsShockShankClass
				&& (SkelName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase)
					|| CompName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase)))
			|| (bIsStunSpearClass
				&& (SkelName.Contains(TEXT("StunSpear"), ESearchCase::IgnoreCase)
					|| CompName.Contains(TEXT("StunSpear"), ESearchCase::IgnoreCase))))
		{
			ReplaceWeaponSkelWithStaticMesh(
				StunSpear,
				SkelComp,
				FName(TEXT("handle")),
				TargetTag,
				TargetMesh,
				bShowWeapon);
		}
	}

	if (bIsStunSpearClass)
	{
		TArray<UStaticMeshComponent*> StaticComponents;
		StunSpear->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC) || SMC->ComponentTags.Contains(MaulTag) || SMC->ComponentTags.Contains(RodTag))
			{
				continue;
			}
			const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
			const FString CompName = SMC->GetName();
			const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
			if (CompName.Contains(TEXT("Trinket"), ESearchCase::IgnoreCase)
				|| StaticName.Contains(TEXT("Trinket"), ESearchCase::IgnoreCase))
			{
				HideMeshRenderPassOnly(SMC);
			}
		}
	}
}

void FFantisVisualPatcher::PatchHandheldPortableMiner(AFGPortableMinerDispenser* Dispenser, bool bEnsureReplacementVisible)
{
	if (!IsValid(Dispenser) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedHandDredgeRigItemMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* ItemMesh = GCachedHandDredgeRigItemMesh.Get();
	if (!IsValid(ItemMesh))
	{
		return;
	}

	// Tuning (component space of SK_1PportableMiner_01, cm): vanilla folded miner is centred at (30.4, 11.7, -18) and is ~75 cm tall,
	// so the item rig (origin at the base centre, 72 cm tall) sits with its base at z = -54.
	const FVector HeldOffsetCm(30.4f, 11.7f, -54.0f);
	const FRotator HeldRotation(0.0f, 0.0f, 0.0f);
	const FName PartTag(TEXT("FF_HandDredgeItemMesh"));
	const bool bShowDredge = ShouldShowEquipmentReplacement(Dispenser, bEnsureReplacementVisible);

	TArray<USkeletalMeshComponent*> SkelComponents;
	Dispenser->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp) || SkelComp->GetName().Contains(TEXT("Hologram"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString AssetName = SkelAsset ? SkelAsset->GetName() : FString();
		if (!AssetName.Contains(TEXT("1PportableMiner"), ESearchCase::IgnoreCase) && !SkelComp->GetName().Equals(TEXT("PortableMiner")))
		{
			continue;
		}
		if (UStaticMeshComponent* Part = ReplaceWeaponSkelWithStaticMesh(Dispenser, SkelComp, FName(TEXT("base")), PartTag, ItemMesh, bShowDredge))
		{
			Part->SetRelativeTransform(FTransform(HeldRotation, HeldOffsetCm) * Part->GetRelativeTransform());
		}
	}
}

void FFantisVisualPatcher::PatchObjectScannerVisuals(AFGObjectScanner* Scanner, bool bEnsureReplacementVisible)
{
	if (!IsValid(Scanner) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!EnsureObjectScannerReskinMaterials())
	{
		return;
	}
	UMaterialInstanceDynamic* MID_3P = GCachedObjectScannerReskinMID_3P.Get();
	UMaterialInstanceDynamic* MID_1P = GCachedObjectScannerReskinMID_1P.Get();
	if (!IsValid(MID_3P) || !IsValid(MID_1P))
	{
		return;
	}

	// Defensive cleanup: remove any legacy static mesh replacement if ever attached, keeping mScannerSkeletalMesh visible.
	TArray<UStaticMeshComponent*> StaticComponents;
	Scanner->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (IsValid(SMC) && SMC->ComponentTags.Contains(FName(TEXT("FF_DowsingCompassMesh"))))
		{
			SMC->DestroyComponent();
		}
	}

	// Keep 1P/3P camera-mode swap maps pointed to our body-only MIDs (strictly slot 0; never touch GlassMat [1] or ScreenMat [2]).
	if (FFirstPersonMaterialArray* FpEntry = Scanner->mComponentNameToFirstPersonMaterials.Find(FName(TEXT("ScannerSkeletalMesh"))))
	{
		if (FpEntry->FirstPersonMaterials.Num() > 0)
		{
			FpEntry->FirstPersonMaterials[0] = MID_1P;
		}
	}
	if (FFirstPersonMaterialArray* TpEntry = Scanner->mSwappedOutThirdPersonMaterials.Find(FName(TEXT("ScannerSkeletalMesh"))))
	{
		if (TpEntry->FirstPersonMaterials.Num() > 0)
		{
			TpEntry->FirstPersonMaterials[0] = MID_3P;
		}
	}

	GTrackedObjectScanners.AddUnique(Scanner);
	EnsureVisualAnimTickerStarted();
	SyncSingleObjectScanner(Scanner, bEnsureReplacementVisible);
}

void FFantisVisualPatcher::PatchResourceScannerVisuals(AFGResourceScanner* ResourceScanner)
{
	if (!IsValid(ResourceScanner) || IsRunningDedicatedServer())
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

	const FName StaffTag(TEXT("FF_ResourceScannerStaffMesh"));
	TArray<USkeletalMeshComponent*> SkelComponents;
	ResourceScanner->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		if (SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| CompName.Equals(TEXT("BuildGun"), ESearchCase::IgnoreCase))
		{
			SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			// Keep Blueprint-driven bVisible/bHiddenInGame intact so SyncSingleResourceScanner mirrors BuildGun's own visibility.
			HideMeshRenderPassKeepVisibility(SkelComp);
			AttachPartToRefBoneSpace(
				ResourceScanner,
				SkelComp,
				FName(TEXT("handle")),
				StaffTag,
				StaffMesh);
		}
	}

	GTrackedResourceScanners.AddUnique(ResourceScanner);
	EnsureVisualAnimTickerStarted();
	SyncSingleResourceScanner(ResourceScanner);
}

void FFantisVisualPatcher::PatchPioneerHandsVisuals(AFGCharacterPlayer* Player)
{
	if (!IsValid(Player) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!EnsurePioneerGloveReskinMaterials())
	{
		return;
	}
	GTrackedPlayerCharacters.AddUnique(Player);
	EnsureVisualAnimTickerStarted();
	SyncSinglePlayerHands(Player);
}

void FFantisVisualPatcher::PatchHoverPack1PVisuals(AFGHoverPack* HoverPack)
{
	if (!IsValid(HoverPack) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedHoverGripLeftMesh.IsValid() || !GCachedHoverGripRightMesh.IsValid() || !GCachedHoverGrip1PMID.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	EnsureHoverGrip1PMaterial();
	UStaticMesh* GripLeftMesh = GCachedHoverGripLeftMesh.Get();
	UStaticMesh* GripRightMesh = GCachedHoverGripRightMesh.Get();
	if (!IsValid(GripLeftMesh) || !IsValid(GripRightMesh))
	{
		return;
	}

	const FName LeftTag(TEXT("FF_HoverGripLeftMesh"));
	const FName RightTag(TEXT("FF_HoverGripRightMesh"));
	TArray<USkeletalMeshComponent*> SkelComponents;
	HoverPack->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		if (!SkelName.Contains(TEXT("1pHoverPack"), ESearchCase::IgnoreCase)
			&& !CompName.Contains(TEXT("Hoverpack_1P"), ESearchCase::IgnoreCase))
		{
			continue;
		}

		// Keep Blueprint-driven IsVisible()/bHiddenInGame intact so SyncSingleHoverPack1P mirrors HoverPack active state.
		SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		HideMeshRenderPassKeepVisibility(SkelComp);

		UStaticMeshComponent* LeftGripSMC = AttachPartToRefBoneSpace(
			HoverPack, SkelComp, FName(TEXT("controller_l")), LeftTag, GripLeftMesh);
		UStaticMeshComponent* RightGripSMC = AttachPartToRefBoneSpace(
			HoverPack, SkelComp, FName(TEXT("controller_r")), RightTag, GripRightMesh);
		ConfigureHoverGrip1PComponent(LeftGripSMC);
		ConfigureHoverGrip1PComponent(RightGripSMC);
	}

	GTrackedHoverPacks.AddUnique(HoverPack);
	EnsureVisualAnimTickerStarted();
	SyncSingleHoverPack1P(HoverPack);
}

void FFantisVisualPatcher::SyncSingleBoomBoxPlayer(AFGBoomBoxPlayer* BoomBoxPlayer)
{
	if (!IsValid(BoomBoxPlayer) || IsRunningDedicatedServer())
	{
		return;
	}
	UStaticMesh* BardicMesh = GCachedBardicBoomboxMesh.Get();
	if (!IsValid(BardicMesh))
	{
		return;
	}
	USkeletalMeshComponent* BoomBoxMesh = BoomBoxPlayer->mMesh.Get();
	if (!IsValid(BoomBoxMesh))
	{
		return;
	}

	BoomBoxMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (BoomBoxMesh->bRenderInMainPass)
	{
		HideMeshRenderPassKeepVisibility(BoomBoxMesh);
	}

	const FName PartTag(TEXT("FF_BardicBoomboxMesh"));
	UStaticMeshComponent* PartSMC = nullptr;
	for (USceneComponent* Child : BoomBoxMesh->GetAttachChildren())
	{
		if (UStaticMeshComponent* Candidate = Cast<UStaticMeshComponent>(Child))
		{
			if (Candidate->ComponentTags.Contains(PartTag) || Candidate->GetName().StartsWith(TEXT("FF_BardicBoomboxMesh")))
			{
				PartSMC = Candidate;
				break;
			}
		}
	}
	if (!IsValid(PartSMC))
	{
		const USkeletalMesh* SkelAsset = BoomBoxMesh->GetSkeletalMeshAsset();
		const FName AttachBone(TEXT("Boombox_JNT"));
		const bool bHasBone = IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(AttachBone) != INDEX_NONE;
		PartSMC = bHasBone
			? AttachPartToRefBoneSpace(BoomBoxPlayer, BoomBoxMesh, AttachBone, PartTag, BardicMesh)
			: AttachOrRefreshVehicleStaticPart(BoomBoxPlayer, BoomBoxMesh, NAME_None, PartTag, BardicMesh);
		if (IsValid(PartSMC))
		{
			PartSMC->EmptyOverrideMaterials();
		}
	}
	if (!IsValid(PartSMC))
	{
		return;
	}

	const bool bShow = BoomBoxMesh->IsVisible() && !BoomBoxMesh->bHiddenInGame && !BoomBoxPlayer->IsHidden();
	if (PartSMC->bOnlyOwnerSee != BoomBoxMesh->bOnlyOwnerSee)
	{
		PartSMC->SetOnlyOwnerSee(BoomBoxMesh->bOnlyOwnerSee);
	}
	if (PartSMC->bOwnerNoSee != BoomBoxMesh->bOwnerNoSee)
	{
		PartSMC->SetOwnerNoSee(BoomBoxMesh->bOwnerNoSee);
	}
	if (PartSMC->IsVisible() != bShow)
	{
		PartSMC->SetVisibility(bShow, false);
	}
	if (PartSMC->bHiddenInGame == bShow)
	{
		PartSMC->SetHiddenInGame(!bShow, false);
	}
}

void FFantisVisualPatcher::SyncSingleNobeliskWeapon(AFGWeapon* Weapon)
{
	if (!IsValid(Weapon) || IsRunningDedicatedServer())
	{
		return;
	}
	if (IsValid(Weapon->mEjectMagazineMesh))
	{
		if (Weapon->mEjectMagazineMesh->bRenderInMainPass)
		{
			HideMeshRenderPassOnly(Weapon->mEjectMagazineMesh);
		}
		if (Weapon->mEjectMagazineMesh->IsVisible())
		{
			Weapon->mEjectMagazineMesh->SetVisibility(false, true);
		}
		if (!Weapon->mEjectMagazineMesh->bHiddenInGame)
		{
			Weapon->mEjectMagazineMesh->SetHiddenInGame(true, true);
		}
	}

	USkeletalMeshComponent* MagSkel = Weapon->mCurrentMagazineMesh.Get();
	const USkeletalMesh* SkelAsset = IsValid(MagSkel) ? MagSkel->GetSkeletalMeshAsset() : nullptr;
	FString Hint = IsValid(SkelAsset) ? SkelAsset->GetName() : FString();
	if (!Hint.Contains(TEXT("Gas"), ESearchCase::IgnoreCase)
		&& !Hint.Contains(TEXT("Shock"), ESearchCase::IgnoreCase)
		&& !Hint.Contains(TEXT("Cluster"), ESearchCase::IgnoreCase)
		&& !Hint.Contains(TEXT("Nuke"), ESearchCase::IgnoreCase)
		&& !Hint.Contains(TEXT("Standard"), ESearchCase::IgnoreCase))
	{
		if (Weapon->mCurrentAmmunitionClass)
		{
			Hint = Weapon->mCurrentAmmunitionClass->GetName();
		}
		else if (Weapon->mDesiredAmmoClass)
		{
			Hint = Weapon->mDesiredAmmoClass->GetName();
		}
	}

	const EFantisSpellElement Element = ResolveSpellElementFromHint(Hint);
	const FFantisSpellElementStyle Style = GetSpellElementStyle(Element);
	const double NowSec = FPlatformTime::Seconds();
	FGrimoireVfxState& VfxState = GGrimoireVfxStates.FindOrAdd(Weapon);
	const float Dt = (VfxState.LastTickSec > 0.0)
		? FMath::Clamp(static_cast<float>(NowSec - VfxState.LastTickSec), 0.0f, 0.05f)
		: 0.0f;
	VfxState.LastTickSec = NowSec;

	float ChargePct = 0.0f;
	if (const AFGChargedWeapon* ChargedWeapon = Cast<AFGChargedWeapon>(Weapon))
	{
		ChargePct = FMath::Clamp(ChargedWeapon->GetChargePct(), 0.0f, 1.0f);
	}
	const float FlashAlpha = FMath::Clamp(
		1.0f - static_cast<float>((NowSec - VfxState.LastDetonateFlashSec) / 0.45),
		0.0f,
		1.0f);
	const float SpinSpeedDeg = 45.0f + 280.0f * ChargePct + 420.0f * FlashAlpha;
	VfxState.SpinPhase = FMath::Fmod(VfxState.SpinPhase + SpinSpeedDeg * Dt, 360.0f);
	VfxState.PulsePhaseRad = FMath::Fmod(VfxState.PulsePhaseRad + 3.2f * Dt, UE_TWO_PI);

	auto MirrorCompVisibility = [](USceneComponent* TargetComp, const USceneComponent* RefComp, const bool bShow)
	{
		if (!IsValid(TargetComp) || !IsValid(RefComp))
		{
			return;
		}
		if (UPrimitiveComponent* Prim = Cast<UPrimitiveComponent>(TargetComp))
		{
			if (const UPrimitiveComponent* RefPrim = Cast<UPrimitiveComponent>(RefComp))
			{
				if (Prim->bOnlyOwnerSee != RefPrim->bOnlyOwnerSee)
				{
					Prim->SetOnlyOwnerSee(RefPrim->bOnlyOwnerSee);
				}
				if (Prim->bOwnerNoSee != RefPrim->bOwnerNoSee)
				{
					Prim->SetOwnerNoSee(RefPrim->bOwnerNoSee);
				}
			}
		}
		if (TargetComp->IsVisible() != bShow)
		{
			TargetComp->SetVisibility(bShow, false);
		}
		if (TargetComp->bHiddenInGame == bShow)
		{
			TargetComp->SetHiddenInGame(!bShow, false);
		}
	};

	auto FindTaggedChildSMC = [](USceneComponent* ParentComp, const FName Tag) -> UStaticMeshComponent*
	{
		if (!IsValid(ParentComp))
		{
			return nullptr;
		}
		const FString Prefix = Tag.ToString();
		for (USceneComponent* Child : ParentComp->GetAttachChildren())
		{
			if (UStaticMeshComponent* Candidate = Cast<UStaticMeshComponent>(Child))
			{
				if (Candidate->ComponentTags.Contains(Tag) || Candidate->GetName().StartsWith(Prefix))
				{
					return Candidate;
				}
			}
		}
		return nullptr;
	};

	UStaticMesh* HaloMesh = LoadKeepSpellAsset(
		TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_RuneHalo.SM_FF_Spell_RuneHalo"),
		GCachedSpellRuneHaloMesh);

	// Left-hand Arcane Grimoire floating cast sigil & elemental glow light.
	const FName GrimoireTag(TEXT("FF_AlchemicalDetonatorMesh"));
	UStaticMeshComponent* GrimoireSMC = nullptr;
	TArray<UStaticMeshComponent*> WeaponSMCs;
	Weapon->GetComponents<UStaticMeshComponent>(WeaponSMCs);
	for (UStaticMeshComponent* Candidate : WeaponSMCs)
	{
		if (IsValid(Candidate) && Candidate->ComponentTags.Contains(GrimoireTag))
		{
			GrimoireSMC = Candidate;
			break;
		}
	}
	if (IsValid(GrimoireSMC) && IsValid(HaloMesh))
	{
		const FName SigilTag(TEXT("FF_GrimoireCastSigil"));
		UStaticMeshComponent* SigilSMC = FindTaggedChildSMC(GrimoireSMC, SigilTag);
		if (!IsValid(SigilSMC))
		{
			SigilSMC = CreateSpellVfxStaticMeshComp(Weapon, GrimoireSMC, SigilTag, HaloMesh, Style.PrimaryMat);
			if (IsValid(SigilSMC))
			{
				SigilSMC->SetRelativeLocation(FVector(0.0f, 0.0f, 16.0f));
			}
		}
		if (IsValid(SigilSMC))
		{
			if (IsValid(Style.PrimaryMat) && SigilSMC->GetMaterial(0) != Style.PrimaryMat)
			{
				SigilSMC->SetMaterial(0, Style.PrimaryMat);
			}
			const float SigilScale = 0.28f
				+ 0.03f * FMath::Sin(VfxState.PulsePhaseRad)
				+ 0.40f * ChargePct
				+ 0.30f * FlashAlpha;
			SigilSMC->SetRelativeRotation(FRotator(0.0f, VfxState.SpinPhase, 0.0f));
			SigilSMC->SetRelativeScale3D(FVector(SigilScale));
		}

		const FName CastLightTag(TEXT("FF_GrimoireCastLight"));
		UPointLightComponent* CastLight = nullptr;
		for (USceneComponent* Child : GrimoireSMC->GetAttachChildren())
		{
			if (UPointLightComponent* Candidate = Cast<UPointLightComponent>(Child))
			{
				if (Candidate->ComponentTags.Contains(CastLightTag))
				{
					CastLight = Candidate;
					break;
				}
			}
		}
		if (!IsValid(CastLight))
		{
			CastLight = CreateSpellVfxPointLight(
				Weapon,
				GrimoireSMC,
				CastLightTag,
				Style.LightColor,
				200.0f,
				2.0f);
			if (IsValid(CastLight))
			{
				CastLight->SetRelativeLocation(FVector(0.0f, 0.0f, 20.0f));
			}
		}

		const bool bShowGrimoire = Weapon->IsEquipped()
			&& !Weapon->IsHidden()
			&& GrimoireSMC->IsVisible()
			&& !GrimoireSMC->bHiddenInGame;
		MirrorCompVisibility(SigilSMC, GrimoireSMC, bShowGrimoire);
		if (IsValid(CastLight))
		{
			CastLight->SetLightColor(Style.LightColor, true);
			CastLight->SetIntensity(1.6f + 5.5f * ChargePct + 9.0f * FlashAlpha);
			CastLight->SetVisibility(bShowGrimoire, false);
			CastLight->SetHiddenInGame(!bShowGrimoire, false);
		}
	}

	const FName PartTag(TEXT("FF_NobeliskHandOrbMesh"));
	const FName OrbHaloTag(TEXT("FF_HandOrbHalo"));

	// Keep at most one active hand orb attached to MagSkel; destroy any orphaned/ejected duplicates across Weapon.
	UStaticMeshComponent* PartSMC = IsValid(MagSkel) ? FindTaggedChildSMC(MagSkel, PartTag) : nullptr;
	Weapon->GetComponents<UStaticMeshComponent>(WeaponSMCs);
	for (UStaticMeshComponent* Comp : WeaponSMCs)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		const bool bIsHandOrb = Comp->ComponentTags.Contains(PartTag)
			|| Comp->GetName().StartsWith(TEXT("FF_NobeliskHandOrbMesh"));
		if (bIsHandOrb && Comp != PartSMC)
		{
			TArray<USceneComponent*> OrbChildren = Comp->GetAttachChildren();
			for (USceneComponent* Child : OrbChildren)
			{
				if (IsValid(Child))
				{
					Child->DestroyComponent();
				}
			}
			Comp->DestroyComponent();
		}
	}
	UStaticMeshComponent* ActiveOrbHaloSMC = IsValid(PartSMC) ? FindTaggedChildSMC(PartSMC, OrbHaloTag) : nullptr;
	Weapon->GetComponents<UStaticMeshComponent>(WeaponSMCs);
	for (UStaticMeshComponent* Comp : WeaponSMCs)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		const bool bIsOrbHalo = Comp->ComponentTags.Contains(OrbHaloTag)
			|| Comp->GetName().StartsWith(TEXT("FF_HandOrbHalo"));
		if (bIsOrbHalo && Comp != ActiveOrbHaloSMC)
		{
			Comp->DestroyComponent();
		}
	}

	if (!IsValid(MagSkel))
	{
		return;
	}

	MagSkel->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (MagSkel->bRenderInMainPass)
	{
		HideMeshRenderPassKeepVisibility(MagSkel);
	}

	const EWeaponState WeaponState = Weapon->GetWeaponState();
	const bool bHasAmmoForHand = (Weapon->GetCurrentAmmo() > 0)
		|| (WeaponState == EWeaponState::EWS_Reloading);
	const bool bShowOrb = Weapon->IsEquipped()
		&& !Weapon->IsHidden()
		&& IsValid(SkelAsset)
		&& bHasAmmoForHand
		&& MagSkel->IsVisible()
		&& !MagSkel->bHiddenInGame;

	UStaticMesh* OrbMesh = ResolveNobeliskOrbMesh(Hint);
	if (!IsValid(OrbMesh))
	{
		if (IsValid(PartSMC))
		{
			MirrorCompVisibility(PartSMC, MagSkel, false);
			MirrorCompVisibility(ActiveOrbHaloSMC, PartSMC, false);
		}
		return;
	}

	const FName BombBone(TEXT("Bomb"));
	const bool bHasBombBone = IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(BombBone) != INDEX_NONE;
	const FName TargetSocket = bHasBombBone ? BombBone : NAME_None;

	if (!IsValid(PartSMC))
	{
		PartSMC = bHasBombBone
			? AttachPartToRefBoneSpace(Weapon, MagSkel, BombBone, PartTag, OrbMesh)
			: AttachOrRefreshVehicleStaticPart(Weapon, MagSkel, NAME_None, PartTag, OrbMesh);
		if (IsValid(PartSMC))
		{
			PartSMC->EmptyOverrideMaterials();
		}
	}
	else
	{
		if (PartSMC->GetAttachSocketName() != TargetSocket)
		{
			PartSMC->AttachToComponent(MagSkel, FAttachmentTransformRules::SnapToTargetNotIncludingScale, TargetSocket);
			if (bHasBombBone)
			{
				PartSMC->SetRelativeTransform(ComputeBoneRefComponentTransform(SkelAsset, BombBone).Inverse());
			}
			else
			{
				PartSMC->SetRelativeTransform(FTransform::Identity);
			}
		}
		if (PartSMC->GetStaticMesh() != OrbMesh)
		{
			PartSMC->SetStaticMesh(OrbMesh);
			PartSMC->EmptyOverrideMaterials();
		}
	}

	if (!IsValid(PartSMC))
	{
		return;
	}

	MirrorCompVisibility(PartSMC, MagSkel, bShowOrb);

	if (IsValid(HaloMesh))
	{
		UStaticMeshComponent* OrbHaloSMC = IsValid(ActiveOrbHaloSMC)
			? ActiveOrbHaloSMC
			: FindTaggedChildSMC(PartSMC, OrbHaloTag);
		if (!IsValid(OrbHaloSMC))
		{
			OrbHaloSMC = CreateSpellVfxStaticMeshComp(Weapon, PartSMC, OrbHaloTag, HaloMesh, Style.PrimaryMat);
		}
		if (IsValid(OrbHaloSMC))
		{
			if (IsValid(Style.PrimaryMat) && OrbHaloSMC->GetMaterial(0) != Style.PrimaryMat)
			{
				OrbHaloSMC->SetMaterial(0, Style.PrimaryMat);
			}
			const float OrbHaloScale = 0.38f + 0.24f * ChargePct + 0.16f * FlashAlpha;
			OrbHaloSMC->SetRelativeRotation(FRotator(0.0f, -VfxState.SpinPhase * 1.3f, 18.0f));
			OrbHaloSMC->SetRelativeScale3D(FVector(OrbHaloScale));
			MirrorCompVisibility(OrbHaloSMC, PartSMC, bShowOrb);
		}
	}
	else if (IsValid(ActiveOrbHaloSMC))
	{
		MirrorCompVisibility(ActiveOrbHaloSMC, PartSMC, false);
	}
}

void FFantisVisualPatcher::PatchBoomBoxPlayerVisuals(AFGBoomBoxPlayer* BoomBoxPlayer)
{
	if (!IsValid(BoomBoxPlayer) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedBardicBoomboxMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	SyncSingleBoomBoxPlayer(BoomBoxPlayer);
	GTrackedBoomBoxPlayers.AddUnique(BoomBoxPlayer);
	EnsureVisualAnimTickerStarted();
}

void FFantisVisualPatcher::ApplyNobeliskProjectileOverrides()
{
	if (IsRunningDedicatedServer())
	{
		return;
	}

	for (const FFantisNobeliskProjectileSpec& Spec : kNobeliskProjectileSpecs)
	{
		UStaticMesh* OrbMesh = Spec.OrbCache ? Spec.OrbCache->Get() : nullptr;
		if (!IsValid(OrbMesh))
		{
			continue;
		}
		UClass* ProjClass = LoadClass<AActor>(nullptr, Spec.BlueprintPath);
		if (!IsValid(ProjClass))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(ProjClass);

		auto PatchProjectileTemplate = [&](UObject* Template) -> bool
		{
			if (!IsValid(Template))
			{
				return false;
			}
			if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Template))
			{
				SMC->SetStaticMesh(OrbMesh);
				SMC->EmptyOverrideMaterials();
				SMC->SetRelativeRotation(FRotator::ZeroRotator);
				SMC->SetRelativeScale3D(Spec.RelativeScale);
				return true;
			}
			if (UPointLightComponent* Light = Cast<UPointLightComponent>(Template))
			{
				Light->SetLightColor(Spec.LightColor, true);
				return true;
			}
			return false;
		};

		int32 PatchedCount = 0;
		UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(ProjClass);
		for (UClass* WalkClass = ProjClass; IsValid(WalkClass); WalkClass = WalkClass->GetSuperClass())
		{
			UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(WalkClass);
			if (!IsValid(BPGC))
			{
				break;
			}
			if (WalkClass == ProjClass)
			{
				if (UObject* DefaultObj = BPGC->GetDefaultObject(false))
				{
					TArray<UObject*> Subobjects;
					DefaultObj->GetDefaultSubobjects(Subobjects);
					for (UObject* Sub : Subobjects)
					{
						if (PatchProjectileTemplate(Sub))
						{
							++PatchedCount;
						}
					}
				}
			}

			bool bClearedCookedData = false;
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!IsValid(Node))
					{
						continue;
					}
					bool bNodePatched = false;
					UActorComponent* ActualTemplate = MostDerivedBPGC ? Node->GetActualComponentTemplate(MostDerivedBPGC) : nullptr;
					if (ActualTemplate && (BPGC == MostDerivedBPGC || ActualTemplate != Node->ComponentTemplate) && PatchProjectileTemplate(ActualTemplate))
					{
						++PatchedCount;
						bNodePatched = true;
					}
					if (BPGC == MostDerivedBPGC && PatchProjectileTemplate(Node->ComponentTemplate))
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

			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (PatchProjectileTemplate(It->ComponentTemplate))
					{
						++PatchedCount;
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						bClearedCookedData = true;
					}
				}
			}

			if (bClearedCookedData || PatchedCount > 0)
			{
				for (auto& Pair : BPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}

		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisVisualPatcher: Patched Nobelisk projectile BP '%s' (%d templates -> %s)."),
			Spec.ClassMatch,
			PatchedCount,
			*OrbMesh->GetName());
	}
}

void FFantisVisualPatcher::PatchNobeliskProjectileActor(AFGProjectile* Projectile)
{
	if (!IsValid(Projectile) || IsRunningDedicatedServer() || Projectile->IsTemplate())
	{
		return;
	}
	const FString ClassName = Projectile->GetClass()->GetName();
	if (!ClassName.Contains(TEXT("Nobelisk"), ESearchCase::IgnoreCase))
	{
		return;
	}
	if (!GCachedOrbFireballMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}

	const FFantisNobeliskProjectileSpec* MatchedSpec = nullptr;
	for (const FFantisNobeliskProjectileSpec& Spec : kNobeliskProjectileSpecs)
	{
		if (ClassName.Contains(Spec.ClassMatch, ESearchCase::IgnoreCase))
		{
			MatchedSpec = &Spec;
			break;
		}
	}
	if (!MatchedSpec || !MatchedSpec->OrbCache)
	{
		return;
	}
	UStaticMesh* OrbMesh = MatchedSpec->OrbCache->Get();
	if (!IsValid(OrbMesh))
	{
		return;
	}

	const FName CometTag(TEXT("FF_SpellCometTrail"));
	const FName StuckHaloTag(TEXT("FF_SpellStuckHalo"));
	auto IsSpellVfxComponent = [&](const UStaticMeshComponent* SMC) -> bool
	{
		if (!IsValid(SMC))
		{
			return false;
		}
		if (SMC->ComponentTags.Contains(CometTag) || SMC->ComponentTags.Contains(StuckHaloTag))
		{
			return true;
		}
		return SMC->GetName().StartsWith(TEXT("FF_Spell"));
	};

	TArray<UStaticMeshComponent*> StaticComponents;
	Projectile->GetComponents<UStaticMeshComponent>(StaticComponents);
	UStaticMeshComponent* ExistingCometSMC = nullptr;
	UStaticMeshComponent* ExistingHaloSMC = nullptr;
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		if (IsSpellVfxComponent(SMC))
		{
			if (SMC->ComponentTags.Contains(CometTag) || SMC->GetName().StartsWith(TEXT("FF_SpellCometTrail")))
			{
				if (!ExistingCometSMC)
				{
					ExistingCometSMC = SMC;
				}
				else
				{
					SMC->DestroyComponent();
				}
			}
			else if (SMC->ComponentTags.Contains(StuckHaloTag) || SMC->GetName().StartsWith(TEXT("FF_SpellStuckHalo")))
			{
				if (!ExistingHaloSMC)
				{
					ExistingHaloSMC = SMC;
				}
				else
				{
					SMC->DestroyComponent();
				}
			}
			continue;
		}
		if (SMC->GetStaticMesh() != OrbMesh)
		{
			SMC->SetStaticMesh(OrbMesh);
			SMC->EmptyOverrideMaterials();
		}
		SMC->SetRelativeRotation(FRotator::ZeroRotator);
		SMC->SetRelativeScale3D(MatchedSpec->RelativeScale);
	}

	TArray<UPointLightComponent*> PointLights;
	Projectile->GetComponents<UPointLightComponent>(PointLights);
	UPointLightComponent* GlowLight = nullptr;
	for (UPointLightComponent* Light : PointLights)
	{
		if (IsValid(Light))
		{
			Light->SetLightColor(MatchedSpec->LightColor, true);
			if (!GlowLight)
			{
				GlowLight = Light;
			}
		}
	}

	const EFantisSpellElement Element = ResolveSpellElementFromHint(ClassName);
	const bool bIsClusterSub = ClassName.Contains(TEXT("NobeliskClusterProjectile"), ESearchCase::IgnoreCase);
	const FFantisSpellElementStyle Style = GetSpellElementStyle(Element);

	bool bAlreadyTracked = false;
	for (const FTrackedSpellProjectile& Existing : GTrackedSpellProjectiles)
	{
		if (Existing.Projectile.Get() == Projectile)
		{
			bAlreadyTracked = true;
			break;
		}
	}
	if (!bAlreadyTracked && IsValid(Projectile->GetRootComponent()))
	{
		UStaticMesh* CometMesh = LoadKeepSpellAsset(
			TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_CometTrail.SM_FF_Spell_CometTrail"),
			GCachedSpellCometTrailMesh);
		UStaticMesh* HaloMesh = LoadKeepSpellAsset(
			TEXT("/FantisFactory/MAM/VFX/SM_FF_Spell_RuneHalo.SM_FF_Spell_RuneHalo"),
			GCachedSpellRuneHaloMesh);

		UStaticMeshComponent* CometSMC = ExistingCometSMC;
		if (!IsValid(CometSMC))
		{
			CometSMC = CreateSpellVfxStaticMeshComp(
				Projectile,
				Projectile->GetRootComponent(),
				CometTag,
				CometMesh,
				Style.PrimaryMat);
		}
		else if (IsValid(Style.PrimaryMat) && CometSMC->GetMaterial(0) != Style.PrimaryMat)
		{
			CometSMC->SetMaterial(0, Style.PrimaryMat);
		}
		UStaticMeshComponent* HaloSMC = ExistingHaloSMC;
		if (!IsValid(HaloSMC))
		{
			HaloSMC = CreateSpellVfxStaticMeshComp(
				Projectile,
				Projectile->GetRootComponent(),
				StuckHaloTag,
				HaloMesh,
				Style.PrimaryMat);
		}
		else if (IsValid(Style.PrimaryMat) && HaloSMC->GetMaterial(0) != Style.PrimaryMat)
		{
			HaloSMC->SetMaterial(0, Style.PrimaryMat);
		}
		if (IsValid(HaloSMC))
		{
			HaloSMC->SetVisibility(false, false);
			HaloSMC->SetHiddenInGame(true, false);
		}
		if (!IsValid(GlowLight))
		{
			GlowLight = CreateSpellVfxPointLight(
				Projectile,
				Projectile->GetRootComponent(),
				TEXT("FF_SpellOrbLight"),
				Style.LightColor,
				bIsClusterSub ? 180.0f : 260.0f,
				bIsClusterSub ? 3.5f : 6.0f);
		}

		FTrackedSpellProjectile Tracked;
		Tracked.Projectile = Projectile;
		Tracked.CometTrailSMC = CometSMC;
		Tracked.StuckHaloSMC = HaloSMC;
		Tracked.GlowLight = GlowLight;
		Tracked.Element = Element;
		Tracked.bIsClusterSub = bIsClusterSub;
		Tracked.PrevLocation = Projectile->GetActorLocation();
		GTrackedSpellProjectiles.Add(MoveTemp(Tracked));
		EnsureVisualAnimTickerStarted();

		if (bIsClusterSub)
		{
			FFantisAudioPatcher::PlaySpellCastSFX(
				Projectile->GetWorld(),
				Projectile->GetActorLocation(),
				Element,
				false,
				true);
		}
	}
}

void FFantisVisualPatcher::NotifyGrimoireDetonateFlash(AActor* InstigatorOrWeapon)
{
	if (!IsValid(InstigatorOrWeapon) || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	const double NowSec = FPlatformTime::Seconds();
	if (AFGWeapon* DirectWeapon = Cast<AFGWeapon>(InstigatorOrWeapon))
	{
		if (DirectWeapon->GetClass()->GetName().Contains(TEXT("NobeliskDetonator"), ESearchCase::IgnoreCase))
		{
			GGrimoireVfxStates.FindOrAdd(DirectWeapon).LastDetonateFlashSec = NowSec;
		}
		return;
	}
	for (const TWeakObjectPtr<AFGWeapon>& WeaponWeak : GTrackedNobeliskWeapons)
	{
		AFGWeapon* Weapon = WeaponWeak.Get();
		if (!IsValid(Weapon))
		{
			continue;
		}
		if (Weapon->GetOwner() == InstigatorOrWeapon
			|| Weapon->GetInstigator() == InstigatorOrWeapon
			|| Weapon == InstigatorOrWeapon->GetOwner())
		{
			GGrimoireVfxStates.FindOrAdd(Weapon).LastDetonateFlashSec = NowSec;
		}
	}
}

void FFantisVisualPatcher::OnNobeliskProjectileExploded(AFGProjectile* Projectile)
{
	if (!IsValid(Projectile) || IsRunningDedicatedServer() || Projectile->IsTemplate() || !IsInGameThread())
	{
		return;
	}
	const FString ClassName = Projectile->GetClass()->GetName();
	if (!ClassName.Contains(TEXT("Nobelisk"), ESearchCase::IgnoreCase))
	{
		return;
	}
	if (GExplodedSpellProjectiles.Contains(Projectile))
	{
		return;
	}
	if (GExplodedSpellProjectiles.Num() > 128)
	{
		for (auto It = GExplodedSpellProjectiles.CreateIterator(); It; ++It)
		{
			if (!It->IsValid())
			{
				It.RemoveCurrent();
			}
		}
	}
	GExplodedSpellProjectiles.Add(Projectile);

	for (FTrackedSpellProjectile& Entry : GTrackedSpellProjectiles)
	{
		if (Entry.Projectile.Get() == Projectile)
		{
			Entry.bExplodedHandled = true;
			if (UStaticMeshComponent* Comet = Entry.CometTrailSMC.Get(); IsValid(Comet))
			{
				Comet->SetVisibility(false, false);
				Comet->SetHiddenInGame(true, false);
			}
			if (UStaticMeshComponent* Halo = Entry.StuckHaloSMC.Get(); IsValid(Halo))
			{
				Halo->SetVisibility(false, false);
				Halo->SetHiddenInGame(true, false);
			}
			if (UPointLightComponent* Light = Entry.GlowLight.Get(); IsValid(Light))
			{
				Light->SetIntensity(0.0f);
			}
			break;
		}
	}

	TArray<UStaticMeshComponent*> ProjSMCs;
	Projectile->GetComponents<UStaticMeshComponent>(ProjSMCs);
	for (UStaticMeshComponent* SMC : ProjSMCs)
	{
		if (IsValid(SMC))
		{
			SMC->SetVisibility(false, false);
			SMC->SetHiddenInGame(true, false);
		}
	}

	const EFantisSpellElement Element = ResolveSpellElementFromHint(ClassName);
	const bool bIsClusterSub = ClassName.Contains(TEXT("NobeliskClusterProjectile"), ESearchCase::IgnoreCase);
	UWorld* World = Projectile->GetWorld();
	const FVector Loc = Projectile->GetActorLocation();

	FFantisAudioPatcher::PlaySpellDetonateSFX(World, Loc, Element, bIsClusterSub);
	SpawnSpellBurst(World, Loc, Element, bIsClusterSub);
	EnsureVisualAnimTickerStarted();
}

void FFantisVisualPatcher::PatchMamEquipmentVisuals(AFGEquipment* Equipment, bool bEnsureReplacementVisible)
{
	if (!IsValid(Equipment) || IsRunningDedicatedServer())
	{
		return;
	}
	if (Equipment->IsA<AFGBuildGun>()
		|| Equipment->IsA<AFGEquipmentStunSpear>()
		|| Equipment->IsA<AFGPortableMinerDispenser>()
		|| Equipment->IsA<AFFWoodcuttersAxe>())
	{
		return;
	}
	if (AFGObjectScanner* Scanner = Cast<AFGObjectScanner>(Equipment))
	{
		PatchObjectScannerVisuals(Scanner, bEnsureReplacementVisible);
		return;
	}
	if (AFGResourceScanner* ResourceScanner = Cast<AFGResourceScanner>(Equipment))
	{
		PatchResourceScannerVisuals(ResourceScanner);
		return;
	}

	const FString ClassName = Equipment->GetClass()->GetName();
	auto EnsureCaches = []()
	{
		if (!GCachedIronBoltLauncherMesh.IsValid()
			|| !GCachedSpringGreaveMesh.IsValid()
			|| !GCachedHoverGripLeftMesh.IsValid()
			|| !GCachedHoverGrip1PMID.IsValid()
			|| !GCachedArcaneArquebusMID_1P.IsValid()
			|| !GCachedArcaneArquebusMID_3P.IsValid()
			|| !GCachedSteamTimberSawMesh.IsValid()
			|| !GCachedOrbFireballMesh.IsValid())
		{
			ApplyEquipmentVisualCaches();
		}
	};

	struct FMamSkelSpec
	{
		const TCHAR* ClassMatch;
		const TCHAR* MeshMatch;
		const FName AttachBone;
		const FName PartTag;
		const TWeakObjectPtr<UStaticMesh>* CachePtr;
		bool bHideInFirstPerson;
	};
	static const FMamSkelSpec kSkelSpecs[] = {
		{ TEXT("Chainsaw"),          TEXT("Chainsaw"),          FName(TEXT("RightHandle")),   FName(TEXT("FF_SteamTimberSawMesh")),      &GCachedSteamTimberSawMesh,      false },
		{ TEXT("RebarGun"),          TEXT("RebarGun"),          FName(TEXT("Handle")),        FName(TEXT("FF_IronBoltLauncherMesh")),    &GCachedIronBoltLauncherMesh,    false },
		{ TEXT("NobeliskDetonator"), TEXT("NobeliskDetonator"), FName(TEXT("Body")),          FName(TEXT("FF_AlchemicalDetonatorMesh")), &GCachedAlchemicalDetonatorMesh, false },
		{ TEXT("Zipline"),           TEXT("Zipline"),           FName(TEXT("handle")),        FName(TEXT("FF_BrassPulleyZiplineMesh")), &GCachedBrassPulleyZiplineMesh, false },
		{ TEXT("JumpingStilts"),     TEXT("JumpingStilt"),      FName(TEXT("single1_Joint")), FName(TEXT("FF_SpringGreaveLeftMesh")),    &GCachedSpringGreaveMesh,        false },
		{ TEXT("JetPack"),           TEXT("Jetpack"),           FName(TEXT("Root")),          FName(TEXT("FF_AetherWingHarnessMesh")),   &GCachedAetherWingHarnessMesh,   true  },
		{ TEXT("HoverPack"),         TEXT("3pHoverPack"),       FName(TEXT("hoverpackbase")), FName(TEXT("FF_ArcaneHoverCloakMesh")),     &GCachedArcaneHoverCloakMesh,    true  },
		{ TEXT("Rifle"),             TEXT("Rifle"),             FName(TEXT("handle")),        FName(TEXT("FF_ArcaneArquebusMesh")),      &GCachedArcaneArquebusMesh,      false },
	};
	for (const FMamSkelSpec& Spec : kSkelSpecs)
	{
		if (!ClassName.Contains(Spec.ClassMatch, ESearchCase::IgnoreCase))
		{
			continue;
		}
		EnsureCaches();
		if (AFGHoverPack* HoverPack = Cast<AFGHoverPack>(Equipment))
		{
			PatchHoverPack1PVisuals(HoverPack);
		}
		UStaticMesh* MeshAsset = Spec.CachePtr->Get();
		if (!IsValid(MeshAsset))
		{
			return;
		}
		const AFGWeapon* Weapon = Cast<AFGWeapon>(Equipment);
		const bool bIsRifle = ClassName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase);
		const bool bIsNobelisk = ClassName.Contains(TEXT("NobeliskDetonator"), ESearchCase::IgnoreCase);
		const bool bHideVanillaMag = bIsRifle || ClassName.Contains(TEXT("RebarGun"), ESearchCase::IgnoreCase);
		const bool bShowReplacement = ShouldShowEquipmentReplacement(Equipment, bEnsureReplacementVisible, Spec.bHideInFirstPerson);
		TArray<USkeletalMeshComponent*> SkelComponents;
		Equipment->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp))
			{
				continue;
			}
			const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
			const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
			const FString CompName = SkelComp->GetName();

			// Never attach a replacement weapon static mesh onto AFGWeapon's magazine sub-meshes
			// (mCurrentMagazineMesh / mEjectMagazineMesh, e.g. SK_RifleMag on Equip_Rifle which
			// matches "Rifle" and sits on the 90-degree-rotated CurrentMagazine bone).
			const bool bIsWeaponMagComp = (Weapon != nullptr)
				&& (SkelComp == Weapon->mCurrentMagazineMesh || SkelComp == Weapon->mEjectMagazineMesh);
			const bool bIsMagMesh = SkelName.Contains(TEXT("Mag"), ESearchCase::IgnoreCase)
				|| CompName.Contains(TEXT("Mag"), ESearchCase::IgnoreCase);
			if (bIsWeaponMagComp || bIsMagMesh)
			{
				// Hide the vanilla sci-fi magazine clip on the Arcane Arquebus and Rebar on the Iron-Bolt Launcher
				// (which already models its loaded crossbow bolt); Nobelisk right-hand bomb uses Elemental Spell Orbs.
				if (bHideVanillaMag)
				{
					HideMeshRenderPassOnly(SkelComp);
				}
				continue;
			}

			// On AFGWeapon subclasses, if mWeaponMesh is bound, only replace the primary weapon mesh.
			if (Weapon != nullptr && IsValid(Weapon->mWeaponMesh) && SkelComp != Weapon->mWeaponMesh)
			{
				continue;
			}

			if (SkelName.Contains(Spec.MeshMatch, ESearchCase::IgnoreCase)
				|| CompName.Contains(Spec.MeshMatch, ESearchCase::IgnoreCase))
			{
				UStaticMeshComponent* PartSMC = ReplaceWeaponSkelWithStaticMesh(Equipment, SkelComp, Spec.AttachBone, Spec.PartTag, MeshAsset, bShowReplacement);
				if (bIsRifle && IsValid(PartSMC))
				{
					ConfigureArcaneArquebusComponent(Equipment, PartSMC);
				}
			}
		}
		if (bIsNobelisk && Weapon != nullptr)
		{
			AFGWeapon* MutableWeapon = const_cast<AFGWeapon*>(Weapon);
			GTrackedNobeliskWeapons.AddUnique(MutableWeapon);
			EnsureVisualAnimTickerStarted();
			SyncSingleNobeliskWeapon(MutableWeapon);
		}
		if (bIsRifle && Weapon != nullptr)
		{
			AFGWeapon* MutableWeapon = const_cast<AFGWeapon*>(Weapon);
			GTrackedArcaneArquebusWeapons.AddUnique(MutableWeapon);
			EnsureVisualAnimTickerStarted();
			SyncSingleArcaneArquebus(MutableWeapon);
		}
		return;
	}

	if (ClassName.Contains(TEXT("MedKit"), ESearchCase::IgnoreCase))
	{
		EnsureCaches();
		UStaticMesh* FlaskMesh = GCachedHerbalElixirFlaskMesh.Get();
		if (!IsValid(FlaskMesh))
		{
			return;
		}
		// Keep vanilla unused static mesh SM_Medkit_01 (bVisible=false) hidden and always replace the real animated SK_Medkit.
		TArray<UStaticMeshComponent*> StaticComponents;
		Equipment->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC) || SMC->ComponentTags.Contains(FName(TEXT("FF_HerbalElixirMesh"))))
			{
				continue;
			}
			const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
			const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
			if (StaticName.Contains(TEXT("Medkit"), ESearchCase::IgnoreCase) || SMC->GetName().Contains(TEXT("Medkit"), ESearchCase::IgnoreCase))
			{
				HideMeshRenderPassOnly(SMC);
			}
		}
		const bool bShowFlask = ShouldShowEquipmentReplacement(Equipment, bEnsureReplacementVisible);
		TArray<USkeletalMeshComponent*> SkelComponents;
		Equipment->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp))
			{
				continue;
			}
			ReplaceWeaponSkelWithStaticMesh(Equipment, SkelComp, FName(TEXT("single1_Joint")), FName(TEXT("FF_HerbalElixirMesh")), FlaskMesh, bShowFlask);
		}
		return;
	}

	if (ClassName.Contains(TEXT("GasMask"), ESearchCase::IgnoreCase))
	{
		EnsureCaches();
		UStaticMesh* MaskMesh = GCachedPlagueDoctorMaskMesh.Get();
		if (!IsValid(MaskMesh))
		{
			return;
		}
		TArray<UStaticMeshComponent*> StaticComponents;
		Equipment->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
			const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
			if (StaticName.Contains(TEXT("Gasmask"), ESearchCase::IgnoreCase) || SMC->GetName().Contains(TEXT("Gasmask"), ESearchCase::IgnoreCase))
			{
				const FName CompFName = SMC->GetFName();
				const FName BaseGasMaskName(TEXT("SM_Gasmask_01"));
				Equipment->mComponentNameToFirstPersonMaterials.Remove(CompFName);
				Equipment->mComponentNameToFirstPersonMaterials.Remove(BaseGasMaskName);
				Equipment->mSwappedOutThirdPersonMaterials.Remove(CompFName);
				Equipment->mSwappedOutThirdPersonMaterials.Remove(BaseGasMaskName);
				if (AFGEquipment* DefaultEquip = Cast<AFGEquipment>(Equipment->GetClass()->GetDefaultObject()))
				{
					DefaultEquip->mComponentNameToFirstPersonMaterials.Remove(CompFName);
					DefaultEquip->mComponentNameToFirstPersonMaterials.Remove(BaseGasMaskName);
				}

				if (SMC->GetStaticMesh() != MaskMesh)
				{
					SMC->SetStaticMesh(MaskMesh);
					SMC->EmptyOverrideMaterials();
				}
				else if (SMC->GetNumOverrideMaterials() > 0)
				{
					SMC->EmptyOverrideMaterials();
				}
			}
		}
		return;
	}

	const bool bIsMedievalDispenser = ClassName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);
	if (ClassName.Contains(TEXT("GolfCart"), ESearchCase::IgnoreCase) || bIsMedievalDispenser)
	{
		if (!GCachedClockworkAutomatonDispenserMesh.IsValid()
			|| !GCachedMedievalAutomatonDispenserMesh.IsValid()
			|| !GCachedGildedSunGoldMat.IsValid())
		{
			ApplyVehicleVisualCaches();
		}
		UStaticMesh* DispenserMesh = bIsMedievalDispenser
			? GCachedMedievalAutomatonDispenserMesh.Get()
			: GCachedClockworkAutomatonDispenserMesh.Get();
		if (!IsValid(DispenserMesh))
		{
			return;
		}
		const bool bIsGoldDispenser = !bIsMedievalDispenser && ClassName.Contains(TEXT("Gold"), ESearchCase::IgnoreCase);
		UMaterialInterface* SunGoldMat = GCachedGildedSunGoldMat.Get();
		TArray<UStaticMeshComponent*> StaticComponents;
		Equipment->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
			const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
			const FString CompName = SMC->GetName();
			if (StaticName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase)
				|| StaticName.Contains(TEXT("ClockworkAutomaton_Dispenser"), ESearchCase::IgnoreCase)
				|| StaticName.Contains(TEXT("MedievalAutomaton_Dispenser"), ESearchCase::IgnoreCase)
				|| CompName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase))
			{
				const FName CompFName = SMC->GetFName();
				const FName BaseEquipName(TEXT("SM_GolfcartEquipment_01"));
				Equipment->mComponentNameToFirstPersonMaterials.Remove(CompFName);
				Equipment->mComponentNameToFirstPersonMaterials.Remove(BaseEquipName);
				Equipment->mSwappedOutThirdPersonMaterials.Remove(CompFName);
				Equipment->mSwappedOutThirdPersonMaterials.Remove(BaseEquipName);
				if (AFGEquipment* DefaultEquip = Cast<AFGEquipment>(Equipment->GetClass()->GetDefaultObject()))
				{
					DefaultEquip->mComponentNameToFirstPersonMaterials.Remove(CompFName);
					DefaultEquip->mComponentNameToFirstPersonMaterials.Remove(BaseEquipName);
				}

				if (SMC->GetStaticMesh() != DispenserMesh)
				{
					SMC->SetStaticMesh(DispenserMesh);
				}
				SMC->EmptyOverrideMaterials();
				if (bIsGoldDispenser && IsValid(SunGoldMat))
				{
					const TArray<FStaticMaterial>& Slots = DispenserMesh->GetStaticMaterials();
					for (int32 SlotIdx = 0; SlotIdx < Slots.Num(); ++SlotIdx)
					{
						if (Slots[SlotIdx].MaterialSlotName.ToString().Contains(TEXT("Brass"), ESearchCase::IgnoreCase))
						{
							SMC->SetMaterial(SlotIdx, SunGoldMat);
						}
					}
				}
			}
		}
	}
}

void FFantisVisualPatcher::PatchMamEquipmentChildVisuals(AFGEquipmentChild* EquipChild, bool bEnsureReplacementVisible)
{
	if (!IsValid(EquipChild) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!EquipChild->GetClass()->GetName().Contains(TEXT("JumpingStilts"), ESearchCase::IgnoreCase))
	{
		return;
	}
	if (!GCachedSpringGreaveMesh.IsValid())
	{
		ApplyEquipmentVisualCaches();
	}
	UStaticMesh* GreaveMesh = GCachedSpringGreaveMesh.Get();
	if (!IsValid(GreaveMesh))
	{
		return;
	}
	const bool bShowChild = bEnsureReplacementVisible
		&& !EquipChild->IsHidden()
		&& EquipChild->GetInstigatorCharacter() != nullptr;
	TArray<USkeletalMeshComponent*> SkelComponents;
	EquipChild->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (SkelName.Contains(TEXT("JumpingStilt"), ESearchCase::IgnoreCase) || SkelComp->GetName().Contains(TEXT("JumpingStilt"), ESearchCase::IgnoreCase))
		{
			ReplaceWeaponSkelWithStaticMesh(
				EquipChild,
				SkelComp,
				FName(TEXT("single1_Joint")),
				FName(TEXT("FF_SpringGreaveRightMesh")),
				GreaveMesh,
				bShowChild);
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

bool FFantisVisualPatcher::ApplyVehicleVisualCaches()
{
	UStaticMesh* BodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Body.SM_FF_SteamCoach_Body"),
		GCachedSteamCoachBodyMesh,
		TEXT("vehicle"));
	UStaticMesh* WheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Wheel.SM_FF_SteamCoach_Wheel"),
		GCachedSteamCoachWheelMesh,
		TEXT("vehicle"));
	UStaticMesh* ProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_SteamCoach_Proxy.SM_FF_SteamCoach_Proxy"),
		GCachedSteamCoachProxyMesh,
		TEXT("vehicle"));

	UStaticMesh* ExpBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/MAM/Meshes/SM_FF_ClockworkExplorer_Body.SM_FF_ClockworkExplorer_Body"),
		GCachedClockworkExplorerBodyMesh,
		TEXT("explorer"));
	UStaticMesh* ExpWheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/MAM/Meshes/SM_FF_ClockworkExplorer_Wheel.SM_FF_ClockworkExplorer_Wheel"),
		GCachedClockworkExplorerWheelMesh,
		TEXT("explorer"));
	UStaticMesh* ExpProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/MAM/Meshes/SM_FF_ClockworkExplorer_Proxy.SM_FF_ClockworkExplorer_Proxy"),
		GCachedClockworkExplorerProxyMesh,
		TEXT("explorer"));

	UStaticMesh* WainBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_HeavySteamWain_Body.SM_FF_HeavySteamWain_Body"),
		GCachedHeavySteamWainBodyMesh,
		TEXT("steamwain"));
	UStaticMesh* WainWheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_HeavySteamWain_Wheel.SM_FF_HeavySteamWain_Wheel"),
		GCachedHeavySteamWainWheelMesh,
		TEXT("steamwain"));
	UStaticMesh* WainProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_HeavySteamWain_Proxy.SM_FF_HeavySteamWain_Proxy"),
		GCachedHeavySteamWainProxyMesh,
		TEXT("steamwain"));
	UStaticMesh* TankerBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_TankerCoach_Body.SM_FF_TankerCoach_Body"),
		GCachedTankerCoachBodyMesh,
		TEXT("tankercoach"));
	UStaticMesh* TankerProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_TankerCoach_Proxy.SM_FF_TankerCoach_Proxy"),
		GCachedTankerCoachProxyMesh,
		TEXT("tankercoach"));
	UStaticMesh* LocoBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RunedLocomotive_Body.SM_FF_RunedLocomotive_Body"),
		GCachedRunedLocomotiveBodyMesh,
		TEXT("locomotive"));
	UStaticMesh* LocoCoreMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_RunedLocomotive_Core.SM_FF_RunedLocomotive_Core"),
		GCachedRunedLocomotiveCoreMesh,
		TEXT("locomotive_core"));
	UStaticMesh* WagonBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FreightCarriage_Body.SM_FF_FreightCarriage_Body"),
		GCachedFreightCarriageBodyMesh,
		TEXT("freightwagon"));
	UStaticMesh* CargoCrateMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FreightCargoCrate.SM_FF_FreightCargoCrate"),
		GCachedFreightCargoCrateMesh,
		TEXT("freightcargo_crate"));
	UStaticMesh* CargoTankMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier06/Meshes/SM_FF_FreightCargoTank.SM_FF_FreightCargoTank"),
		GCachedFreightCargoTankMesh,
		TEXT("freightcargo_tank"));
	UStaticMesh* OwlMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier08/Meshes/SM_FF_ClockworkOwlFamiliar.SM_FF_ClockworkOwlFamiliar"),
		GCachedClockworkOwlMesh,
		TEXT("clockworkowl"));
	UStaticMesh* AutomatonBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Body.SM_FF_ClockworkAutomaton_Body"),
		GCachedClockworkAutomatonBodyMesh,
		TEXT("automaton_body"));
	UStaticMesh* AutomatonWheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Wheel.SM_FF_ClockworkAutomaton_Wheel"),
		GCachedClockworkAutomatonWheelMesh,
		TEXT("automaton_wheel"));
	UStaticMesh* AutomatonKeyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Key.SM_FF_ClockworkAutomaton_Key"),
		GCachedClockworkAutomatonKeyMesh,
		TEXT("automaton_key"));
	UStaticMesh* AutomatonSteerYokeMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_SteerYoke.SM_FF_ClockworkAutomaton_SteerYoke"),
		GCachedClockworkAutomatonSteerYokeMesh,
		TEXT("automaton_steeryoke"));
	UStaticMesh* AutomatonSirenMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Siren.SM_FF_ClockworkAutomaton_Siren"),
		GCachedClockworkAutomatonSirenMesh,
		TEXT("automaton_siren"));
	UStaticMesh* AutomatonDispenserMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Dispenser.SM_FF_ClockworkAutomaton_Dispenser"),
		GCachedClockworkAutomatonDispenserMesh,
		TEXT("automaton_dispenser"));
	UStaticMesh* AutomatonProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_ClockworkAutomaton_Proxy.SM_FF_ClockworkAutomaton_Proxy"),
		GCachedClockworkAutomatonProxyMesh,
		TEXT("automaton_proxy"));
	UStaticMesh* GildedAutomatonProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_GildedAutomaton_Proxy.SM_FF_GildedAutomaton_Proxy"),
		GCachedGildedAutomatonProxyMesh,
		TEXT("gilded_automaton_proxy"));
	UStaticMesh* MedievalAutomatonBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Body.SM_FF_MedievalAutomaton_Body"),
		GCachedMedievalAutomatonBodyMesh,
		TEXT("medieval_automaton_body"));
	UStaticMesh* MedievalAutomatonWheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Wheel.SM_FF_MedievalAutomaton_Wheel"),
		GCachedMedievalAutomatonWheelMesh,
		TEXT("medieval_automaton_wheel"));
	UStaticMesh* MedievalAutomatonKeyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Key.SM_FF_MedievalAutomaton_Key"),
		GCachedMedievalAutomatonKeyMesh,
		TEXT("medieval_automaton_key"));
	UStaticMesh* MedievalAutomatonSteerYokeMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_SteerYoke.SM_FF_MedievalAutomaton_SteerYoke"),
		GCachedMedievalAutomatonSteerYokeMesh,
		TEXT("medieval_automaton_steeryoke"));
	UStaticMesh* MedievalAutomatonSirenMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Siren.SM_FF_MedievalAutomaton_Siren"),
		GCachedMedievalAutomatonSirenMesh,
		TEXT("medieval_automaton_siren"));
	UStaticMesh* MedievalAutomatonDispenserMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Dispenser.SM_FF_MedievalAutomaton_Dispenser"),
		GCachedMedievalAutomatonDispenserMesh,
		TEXT("medieval_automaton_dispenser"));
	UStaticMesh* MedievalAutomatonProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Proxy.SM_FF_MedievalAutomaton_Proxy"),
		GCachedMedievalAutomatonProxyMesh,
		TEXT("medieval_automaton_proxy"));
	UStaticMesh* GuildWagonBodyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_GuildTimberWagon_Body.SM_FF_GuildTimberWagon_Body"),
		GCachedGuildTimberWagonBodyMesh,
		TEXT("guild_wagon_body"));
	UStaticMesh* GuildWagonWheelMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_GuildTimberWagon_Wheel.SM_FF_GuildTimberWagon_Wheel"),
		GCachedGuildTimberWagonWheelMesh,
		TEXT("guild_wagon_wheel"));
	UStaticMesh* GuildWagonProxyMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Shop/Meshes/SM_FF_GuildTimberWagon_Proxy.SM_FF_GuildTimberWagon_Proxy"),
		GCachedGuildTimberWagonProxyMesh,
		TEXT("guild_wagon_proxy"));

	auto LoadAndKeepMat = [](const TCHAR* MatPath, TWeakObjectPtr<UMaterialInterface>& OutCache)
	{
		if (OutCache.IsValid())
		{
			return;
		}
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, MatPath))
		{
			FFantisFactoryModule::KeepAssetAlive(Mat);
			OutCache = Mat;
		}
	};
	LoadAndKeepMat(TEXT("/FantisFactory/Materials/M_FF_GildedAutomatonTorsoHead.M_FF_GildedAutomatonTorsoHead"), GCachedGildedAutomatonTorsoMat);
	LoadAndKeepMat(TEXT("/FantisFactory/Materials/M_FF_GildedAutomatonChassisSaddle.M_FF_GildedAutomatonChassisSaddle"), GCachedGildedAutomatonChassisMat);
	LoadAndKeepMat(TEXT("/FantisFactory/Materials/M_FF_GildedAutomatonWheel.M_FF_GildedAutomatonWheel"), GCachedGildedAutomatonWheelMat);
	LoadAndKeepMat(TEXT("/FantisFactory/Materials/M_FF_GildedAutomatonWindupKey.M_FF_GildedAutomatonWindupKey"), GCachedGildedAutomatonKeyMat);
	LoadAndKeepMat(TEXT("/FantisFactory/Materials/M_FF_SunGold.M_FF_SunGold"), GCachedGildedSunGoldMat);

	if (UClass* DroneClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/BP_DroneTransport.BP_DroneTransport_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(DroneClass);
		if (AFGDroneVehicle* DroneCDO = Cast<AFGDroneVehicle>(DroneClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(DroneCDO);
			DroneCDO->mDisplayName = FText::FromString(TEXT("Clockwork Owl Familiar"));
		}
	}

	if (IsValid(CargoCrateMesh) && IsValid(CargoTankMesh))
	{
		if (UClass* WagonClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Buildable/Vehicle/Train/Wagon/BP_FreightWagon.BP_FreightWagon_C")))
		{
			FFantisFactoryModule::KeepAssetAlive(WagonClass);
			if (AFGFreightWagon* WagonCDO = Cast<AFGFreightWagon>(WagonClass->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(WagonCDO);
				WagonCDO->mContainerMeshStandard = CargoCrateMesh;
				WagonCDO->mContainerMeshLiquid = CargoTankMesh;
			}
		}
	}

	auto PatchProxyCDO = [](const TCHAR* ProxyBpPath, UStaticMesh* TargetProxyMesh)
	{
		if (!IsValid(TargetProxyMesh))
		{
			return;
		}
		if (UClass* ProxyClass = LoadObject<UClass>(nullptr, ProxyBpPath))
		{
			if (AFGWheeledVehicleProxyActor* ProxyCDO = Cast<AFGWheeledVehicleProxyActor>(ProxyClass->GetDefaultObject()))
			{
				if (UStaticMeshComponent* ProxySMC = ProxyCDO->GetStaticMeshComponent())
				{
					ProxySMC->SetStaticMesh(TargetProxyMesh);
					ProxySMC->EmptyOverrideMaterials();
				}
			}
		}
	};
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Tractor/BP_Tractor_Proxy.BP_Tractor_Proxy_C"), ProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Explorer/BP_Explorer_Proxy.BP_Explorer_Proxy_C"), ExpProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/BP_Truck_Proxy.BP_Truck_Proxy_C"), WainProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Truck/BP_FluidTruck_Proxy.BP_FluidTruck_Proxy_C"), TankerProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_Golfcart_Proxy.BP_Golfcart_Proxy_C"), AutomatonProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_GolfcartGold_Proxy.BP_GolfcartGold_Proxy_C"), GildedAutomatonProxyMesh);
	PatchProxyCDO(TEXT("/FantisFactory/Shop/Vehicles/BP_FF_MedievalAutomaton_Proxy.BP_FF_MedievalAutomaton_Proxy_C"), MedievalAutomatonProxyMesh);
	PatchProxyCDO(TEXT("/Game/FactoryGame/Buildable/Vehicle/Cyberwagon/BP_Cyberwagon_Proxy.BP_Cyberwagon_Proxy_C"), GuildWagonProxyMesh);

	// Wire BP_FF_MedievalAutomaton CDO so pickup [E] & dismantle [F] return UDesc_FF_MedievalAutomaton
	if (UClass* MedievalVehClass = LoadObject<UClass>(nullptr, TEXT("/FantisFactory/Shop/Vehicles/BP_FF_MedievalAutomaton.BP_FF_MedievalAutomaton_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(MedievalVehClass);
		if (AFGWheeledVehicle* MedievalCDO = Cast<AFGWheeledVehicle>(MedievalVehClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(MedievalCDO);
			MedievalCDO->mDisplayName = FText::FromString(TEXT("Ironclad Knight Automaton"));
			if (FClassProperty* ItemClsProp = CastField<FClassProperty>(MedievalVehClass->FindPropertyByName(TEXT("mGolfCardItemClass"))))
			{
				ItemClsProp->SetPropertyValue_InContainer(MedievalCDO, UDesc_FF_MedievalAutomaton::StaticClass());
			}
			if (FClassProperty* RecipeClsProp = CastField<FClassProperty>(MedievalVehClass->FindPropertyByName(TEXT("mBuiltWithRecipe"))))
			{
				RecipeClsProp->SetPropertyValue_InContainer(MedievalCDO, URecipe_FF_MedievalAutomaton::StaticClass());
			}
			if (UClass* MedievalProxyClass = LoadObject<UClass>(nullptr, TEXT("/FantisFactory/Shop/Vehicles/BP_FF_MedievalAutomaton_Proxy.BP_FF_MedievalAutomaton_Proxy_C")))
			{
				FFantisFactoryModule::KeepAssetAlive(MedievalProxyClass);
				if (FClassProperty* ProxyClsProp = CastField<FClassProperty>(MedievalVehClass->FindPropertyByName(TEXT("mProxyActorClass"))))
				{
					ProxyClsProp->SetPropertyValue_InContainer(MedievalCDO, MedievalProxyClass);
				}
			}
		}
		if (UClass* MedievalDispClass = LoadObject<UClass>(nullptr, TEXT("/FantisFactory/Shop/Vehicles/Equip_FF_MedievalAutomatonDispenser.Equip_FF_MedievalAutomatonDispenser_C")))
		{
			FFantisFactoryModule::KeepAssetAlive(MedievalDispClass);
			if (UObject* DispCDO = MedievalDispClass->GetDefaultObject())
			{
				FFantisFactoryModule::KeepAssetAlive(DispCDO);
				if (FClassProperty* CartClsProp = CastField<FClassProperty>(MedievalDispClass->FindPropertyByName(TEXT("mGolfCartClass"))))
				{
					CartClsProp->SetPropertyValue_InContainer(DispCDO, MedievalVehClass);
				}
			}
		}
	}
	(void)GuildWagonBodyMesh;
	(void)GuildWagonWheelMesh;
	(void)MedievalAutomatonBodyMesh;
	(void)MedievalAutomatonWheelMesh;
	(void)MedievalAutomatonKeyMesh;
	(void)MedievalAutomatonSteerYokeMesh;
	(void)MedievalAutomatonSirenMesh;
	(void)MedievalAutomatonDispenserMesh;

	return IsValid(BodyMesh) && IsValid(WheelMesh) && IsValid(ProxyMesh)
		&& IsValid(ExpBodyMesh) && IsValid(ExpWheelMesh) && IsValid(ExpProxyMesh)
		&& IsValid(WainBodyMesh) && IsValid(WainWheelMesh) && IsValid(WainProxyMesh)
		&& IsValid(TankerBodyMesh) && IsValid(TankerProxyMesh)
		&& IsValid(LocoBodyMesh) && IsValid(WagonBodyMesh) && IsValid(CargoCrateMesh) && IsValid(CargoTankMesh)
		&& IsValid(OwlMesh)
		&& IsValid(AutomatonBodyMesh) && IsValid(AutomatonWheelMesh) && IsValid(AutomatonKeyMesh)
		&& IsValid(AutomatonSteerYokeMesh) && IsValid(AutomatonSirenMesh)
		&& IsValid(AutomatonDispenserMesh) && IsValid(AutomatonProxyMesh) && IsValid(GildedAutomatonProxyMesh);
}

void FFantisVisualPatcher::OnWheeledVehicleBeginPlay(AFGWheeledVehicle* Vehicle)
{
	if (!IsValid(Vehicle))
	{
		return;
	}
	const FString VehClassName = Vehicle->GetClass()->GetName();
	const bool bIsCyberWagon = VehClassName.Contains(TEXT("Testa"), ESearchCase::IgnoreCase)
		|| VehClassName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase);
	const bool bIsMedievalAutomaton = VehClassName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);

	// Ironclad Knight Automaton pickup/dismantle item parity (runs on both Authority/Dedicated Server & Client)
	if (bIsMedievalAutomaton)
	{
		Vehicle->mDisplayName = FText::FromString(TEXT("Ironclad Knight Automaton"));
		if (FClassProperty* ItemClsProp = CastField<FClassProperty>(Vehicle->GetClass()->FindPropertyByName(TEXT("mGolfCardItemClass"))))
		{
			ItemClsProp->SetPropertyValue_InContainer(Vehicle, UDesc_FF_MedievalAutomaton::StaticClass());
		}
		if (FClassProperty* RecipeClsProp = CastField<FClassProperty>(Vehicle->GetClass()->FindPropertyByName(TEXT("mBuiltWithRecipe"))))
		{
			RecipeClsProp->SetPropertyValue_InContainer(Vehicle, URecipe_FF_MedievalAutomaton::StaticClass());
		}
	}

	// Guild Timber Wagon (Cyber Wagon) live-instance parity (runs on both Server & Client, including pre-existing saves)
	if (bIsCyberWagon)
	{
		// Clear BumpLocArray populated by Testa_BP_WB::ReceiveBeginPlay so zero random bump impulses can fire
		if (FArrayProperty* BumpArrProp = CastField<FArrayProperty>(Vehicle->GetClass()->FindPropertyByName(TEXT("BumpLocArray"))))
		{
			FScriptArrayHelper ArrHelper(BumpArrProp, BumpArrProp->ContainerPtrToValuePtr<void>(Vehicle));
			ArrHelper.EmptyValues();
		}

		// Sync seated driving pose onto pre-existing saved wagon instances as well as newly constructed ones
		if (AFGWheeledVehicle* WagonCDO = Cast<AFGWheeledVehicle>(Vehicle->GetClass()->GetDefaultObject()))
		{
			if (FObjectPropertyBase* SeatAnimProp = CastField<FObjectPropertyBase>(Vehicle->GetClass()->FindPropertyByName(TEXT("mDriverSeatAnimation"))))
			{
				if (UObject* CdoAnim = SeatAnimProp->GetObjectPropertyValue_InContainer(WagonCDO))
				{
					SeatAnimProp->SetObjectPropertyValue_InContainer(Vehicle, CdoAnim);
				}
			}
		}

		// Upgrade trunk to 48 slots on authority (works on Linux Dedicated Server & existing saves)
		if (Vehicle->HasAuthority())
		{
			if (UFGInventoryComponent* StorageInv = Vehicle->GetStorageInventory())
			{
				if (StorageInv->GetSizeLinear() < 48)
				{
					StorageInv->Resize(48);
					UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher: Upgraded Guild Timber Wagon trunk inventory to 48 slots."));
				}
			}
		}
	}

	if (IsRunningDedicatedServer())
	{
		return;
	}
	const bool bIsGolfcart = VehClassName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase) || bIsMedievalAutomaton;
	const bool bIsGoldGolfcart = bIsGolfcart && !bIsMedievalAutomaton && VehClassName.Contains(TEXT("Gold"), ESearchCase::IgnoreCase);
	const bool bIsTractor = VehClassName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase);
	const bool bIsExplorer = VehClassName.Contains(TEXT("Explorer"), ESearchCase::IgnoreCase);
	const bool bIsFluidTruck = VehClassName.Contains(TEXT("FluidTruck"), ESearchCase::IgnoreCase);
	const bool bIsTruck = !bIsFluidTruck && VehClassName.Contains(TEXT("Truck"), ESearchCase::IgnoreCase);
	if (!bIsCyberWagon && !bIsGolfcart && !bIsTractor && !bIsExplorer && !bIsFluidTruck && !bIsTruck)
	{
		return;
	}

	auto SyncVehicleDisplayAndIdentifier = [](AFGWheeledVehicle* TargetVeh, const TCHAR* FantasyNameStr)
	{
		const FText FantasyName = FText::FromString(FantasyNameStr);
		TargetVeh->mDisplayName = FantasyName;
		if (AFGWheeledVehicleIdentifier* Ident = TargetVeh->GetVehicleIdentifier())
		{
			const FString CurIdentName = Ident->GetVehicleName().ToString();
			if (CurIdentName.IsEmpty()
				|| CurIdentName.Contains(TEXT("Factory Cart"), ESearchCase::IgnoreCase)
				|| CurIdentName.Contains(TEXT("Cyber Wagon"), ESearchCase::IgnoreCase)
				|| CurIdentName.Contains(TEXT("Ironclad Relic Cart"), ESearchCase::IgnoreCase)
				|| CurIdentName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase)
				|| CurIdentName.Contains(TEXT("Truck"), ESearchCase::IgnoreCase)
				|| CurIdentName.Contains(TEXT("Explorer"), ESearchCase::IgnoreCase))
			{
				Ident->SetVehicleName(FantasyName);
				Ident->UpdateRepresentation_Local();
			}
		}
	};

	if (bIsCyberWagon)
	{
		SyncVehicleDisplayAndIdentifier(Vehicle, TEXT("Guild Timber Wagon"));

		if (!GCachedGuildTimberWagonBodyMesh.IsValid() || !GCachedGuildTimberWagonWheelMesh.IsValid())
		{
			ApplyVehicleVisualCaches();
		}
		UStaticMesh* WagonBodyMesh = GCachedGuildTimberWagonBodyMesh.Get();
		UStaticMesh* WagonWheelMesh = GCachedGuildTimberWagonWheelMesh.Get();
		USkeletalMeshComponent* VehicleMesh = Vehicle->GetMesh();
		if (!IsValid(WagonBodyMesh) || !IsValid(WagonWheelMesh) || !IsValid(VehicleMesh))
		{
			return;
		}

		const FString TagPrefix = TEXT("FF_GuildTimberWagon");
		VehicleMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		HideMeshRenderPassOnly(VehicleMesh);

		TArray<USkeletalMeshComponent*> SkelComponents;
		Vehicle->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp) || SkelComp == VehicleMesh)
			{
				continue;
			}
			const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
			const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
			if (SkelName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase))
			{
				HideMeshRenderPassOnly(SkelComp);
			}
		}

		const FName BodyTag(TEXT("FF_GuildTimberWagon_Body"));
		TArray<UStaticMeshComponent*> StaticComponents;
		Vehicle->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC) || SMC->GetName().StartsWith(TagPrefix) || SMC->ComponentTags.Contains(BodyTag))
			{
				continue;
			}
			if (IsValid(SMC->GetStaticMesh()))
			{
				HideMeshRenderPassOnly(SMC);
			}
		}

		// Attach oak-and-canvas Amish covered wagon body to `root` bone
		AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, FName(TEXT("root")), BodyTag, WagonBodyMesh);

		// Attach 4 stately 1.28 m spoked wooden carriage wheels to wheel_* bones (offset +/-50 cm purely along Y spin axis)
		struct FWagonWheelMount
		{
			FName BoneSocket;
			FName CompTag;
			float OffsetYCm;
			float YawDeg;
		};
		const FWagonWheelMount WagonWheels[] = {
			{ FName(TEXT("wheel_front_l")), FName(TEXT("FF_GuildTimberWagon_Wheel_FL")), -50.0f,   0.0f },
			{ FName(TEXT("wheel_front_r")), FName(TEXT("FF_GuildTimberWagon_Wheel_FR")), +50.0f, 180.0f },
			{ FName(TEXT("wheel_back_l")),  FName(TEXT("FF_GuildTimberWagon_Wheel_BL")), -50.0f,   0.0f },
			{ FName(TEXT("wheel_back_r")),  FName(TEXT("FF_GuildTimberWagon_Wheel_BR")), +50.0f, 180.0f },
		};
		for (const FWagonWheelMount& WM : WagonWheels)
		{
			if (UStaticMeshComponent* WheelSMC = AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, WM.BoneSocket, WM.CompTag, WagonWheelMesh))
			{
				WheelSMC->SetRelativeLocationAndRotation(FVector(0.0f, WM.OffsetYCm, 0.0f), FRotator(0.0f, WM.YawDeg, 0.0f));
			}
		}

		// Twin warm golden brass carriage lantern lights flanking the front driver bench (Blender -> UE cm)
		const struct { FName Tag; FVector Loc; } kLanternLights[] = {
			{ FName(TEXT("FF_GuildTimberWagon_LanternLight_L")), FVector(238.1f, -108.2f, 261.3f) },
			{ FName(TEXT("FF_GuildTimberWagon_LanternLight_R")), FVector(237.3f, +106.1f, 261.2f) },
		};
		for (const auto& LL : kLanternLights)
		{
			UPointLightComponent* LightComp = nullptr;
			TArray<UPointLightComponent*> ExistingLights;
			Vehicle->GetComponents<UPointLightComponent>(ExistingLights);
			for (UPointLightComponent* Existing : ExistingLights)
			{
				if (IsValid(Existing) && Existing->ComponentTags.Contains(LL.Tag))
				{
					LightComp = Existing;
					break;
				}
			}
			if (!IsValid(LightComp))
			{
				LightComp = NewObject<UPointLightComponent>(Vehicle, LL.Tag);
				if (IsValid(LightComp))
				{
					LightComp->ComponentTags.Add(LL.Tag);
					LightComp->SetMobility(EComponentMobility::Movable);
					LightComp->SetupAttachment(VehicleMesh, FName(TEXT("root")));
					LightComp->SetLightColor(FLinearColor(1.0f, 0.68f, 0.28f));
					LightComp->SetIntensity(5.5f);
					LightComp->SetAttenuationRadius(650.0f);
					LightComp->SetCastShadows(false);
					LightComp->bUseInverseSquaredFalloff = false;
					LightComp->LightFalloffExponent = 2.0f;
					LightComp->RegisterComponent();
				}
			}
			if (IsValid(LightComp))
			{
				LightComp->SetRelativeLocation(LL.Loc);
			}
		}
		return;
	}

	if (bIsGolfcart)
	{
		SyncVehicleDisplayAndIdentifier(
			Vehicle,
			bIsMedievalAutomaton
				? TEXT("Ironclad Knight Automaton")
				: (bIsGoldGolfcart ? TEXT("Gilded Clockwork Automaton") : TEXT("Clockwork Automaton")));

		if (!GCachedClockworkAutomatonBodyMesh.IsValid()
			|| !GCachedClockworkAutomatonWheelMesh.IsValid()
			|| !GCachedClockworkAutomatonKeyMesh.IsValid()
			|| !GCachedClockworkAutomatonSteerYokeMesh.IsValid()
			|| !GCachedClockworkAutomatonSirenMesh.IsValid()
			|| (bIsMedievalAutomaton
				&& (!GCachedMedievalAutomatonBodyMesh.IsValid()
					|| !GCachedMedievalAutomatonWheelMesh.IsValid()
					|| !GCachedMedievalAutomatonKeyMesh.IsValid()
					|| !GCachedMedievalAutomatonSteerYokeMesh.IsValid()
					|| !GCachedMedievalAutomatonSirenMesh.IsValid())))
		{
			ApplyVehicleVisualCaches();
		}

		UStaticMesh* AutoBodyMesh = bIsMedievalAutomaton ? GCachedMedievalAutomatonBodyMesh.Get() : GCachedClockworkAutomatonBodyMesh.Get();
		UStaticMesh* AutoWheelMesh = bIsMedievalAutomaton ? GCachedMedievalAutomatonWheelMesh.Get() : GCachedClockworkAutomatonWheelMesh.Get();
		UStaticMesh* AutoKeyMesh = bIsMedievalAutomaton ? GCachedMedievalAutomatonKeyMesh.Get() : GCachedClockworkAutomatonKeyMesh.Get();
		UStaticMesh* AutoYokeMesh = bIsMedievalAutomaton ? GCachedMedievalAutomatonSteerYokeMesh.Get() : GCachedClockworkAutomatonSteerYokeMesh.Get();
		UStaticMesh* AutoSirenMesh = bIsMedievalAutomaton ? GCachedMedievalAutomatonSirenMesh.Get() : GCachedClockworkAutomatonSirenMesh.Get();
		USkeletalMeshComponent* VehicleMesh = Vehicle->GetMesh();
		if (!IsValid(AutoBodyMesh) || !IsValid(AutoWheelMesh) || !IsValid(VehicleMesh))
		{
			return;
		}

		const FString TagPrefix = bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton") : TEXT("FF_ClockworkAutomaton");
		VehicleMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		HideMeshRenderPassOnly(VehicleMesh);

		TArray<USkeletalMeshComponent*> SkelComponents;
		Vehicle->GetComponents<USkeletalMeshComponent>(SkelComponents);
		for (USkeletalMeshComponent* SkelComp : SkelComponents)
		{
			if (!IsValid(SkelComp) || SkelComp == VehicleMesh)
			{
				continue;
			}
			const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
			const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
			if (SkelName.Contains(TEXT("SK_Golfcart"), ESearchCase::IgnoreCase))
			{
				HideMeshRenderPassOnly(SkelComp);
			}
		}

		const FName BodyTag(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Body") : TEXT("FF_ClockworkAutomaton_Body"));
		TArray<UStaticMeshComponent*> StaticComponents;
		Vehicle->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC)
				|| SMC->GetName().StartsWith(TagPrefix)
				|| SMC->ComponentTags.Contains(BodyTag))
			{
				continue;
			}
			if (IsValid(SMC->GetStaticMesh()))
			{
				HideMeshRenderPassOnly(SMC);
			}
		}

		auto ApplyGildedMats = [&](UStaticMeshComponent* PartSMC)
		{
			if (!bIsGoldGolfcart || !IsValid(PartSMC))
			{
				return;
			}
			const UStaticMesh* PartMesh = PartSMC->GetStaticMesh();
			if (!IsValid(PartMesh))
			{
				return;
			}
			const TArray<FStaticMaterial>& Slots = PartMesh->GetStaticMaterials();
			for (int32 SlotIdx = 0; SlotIdx < Slots.Num(); ++SlotIdx)
			{
				const FString SlotName = Slots[SlotIdx].MaterialSlotName.ToString();
				if (SlotName.Contains(TEXT("AutomatonTorsoHead"), ESearchCase::IgnoreCase) && GCachedGildedAutomatonTorsoMat.IsValid())
				{
					PartSMC->SetMaterial(SlotIdx, GCachedGildedAutomatonTorsoMat.Get());
				}
				else if (SlotName.Contains(TEXT("AutomatonChassisSaddle"), ESearchCase::IgnoreCase) && GCachedGildedAutomatonChassisMat.IsValid())
				{
					PartSMC->SetMaterial(SlotIdx, GCachedGildedAutomatonChassisMat.Get());
				}
				else if (SlotName.Contains(TEXT("AutomatonWheel"), ESearchCase::IgnoreCase) && GCachedGildedAutomatonWheelMat.IsValid())
				{
					PartSMC->SetMaterial(SlotIdx, GCachedGildedAutomatonWheelMat.Get());
				}
				else if (SlotName.Contains(TEXT("AutomatonWindupKey"), ESearchCase::IgnoreCase) && GCachedGildedAutomatonKeyMat.IsValid())
				{
					PartSMC->SetMaterial(SlotIdx, GCachedGildedAutomatonKeyMat.Get());
				}
				else if (SlotName.Contains(TEXT("Brass"), ESearchCase::IgnoreCase) && GCachedGildedSunGoldMat.IsValid())
				{
					PartSMC->SetMaterial(SlotIdx, GCachedGildedSunGoldMat.Get());
				}
			}
		};

		// Chassis + Automaton Torso + Compact Lamp Bracket mounted to `body` bone (shifted Z=-27.17 cm in Blender)
		if (UStaticMeshComponent* BodySMC = AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, FName(TEXT("body")), BodyTag, AutoBodyMesh))
		{
			ApplyGildedMats(BodySMC);
		}

		// 4 Spoked Wheels centered inside the 4 arched fenders (offset +/-6.23 cm along Y spin axis)
		struct FAutoWheelMount
		{
			FName BoneSocket;
			FName CompTag;
			float OffsetYCm;
		};
		const FAutoWheelMount WheelMounts[] = {
			{ FName(TEXT("wheel_front_l")), FName(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Wheel_FL") : TEXT("FF_ClockworkAutomaton_Wheel_FL")), -6.23f },
			{ FName(TEXT("wheel_front_r")), FName(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Wheel_FR") : TEXT("FF_ClockworkAutomaton_Wheel_FR")), +6.23f },
			{ FName(TEXT("wheel_back_l")),  FName(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Wheel_BL") : TEXT("FF_ClockworkAutomaton_Wheel_BL")), -6.23f },
			{ FName(TEXT("wheel_back_r")),  FName(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Wheel_BR") : TEXT("FF_ClockworkAutomaton_Wheel_BR")), +6.23f },
		};
		for (const FAutoWheelMount& WM : WheelMounts)
		{
			if (UStaticMeshComponent* WheelSMC = AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, WM.BoneSocket, WM.CompTag, AutoWheelMesh))
			{
				WheelSMC->SetRelativeLocationAndRotation(FVector(0.0f, WM.OffsetYCm, 0.0f), FRotator::ZeroRotator);
				ApplyGildedMats(WheelSMC);
			}
		}

		// Shoulder Steering Yoke directly on `steeringwheel` bone so Pioneer's hands grip & steer it
		if (IsValid(AutoYokeMesh))
		{
			const FName YokeTag(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_SteerYoke") : TEXT("FF_ClockworkAutomaton_SteerYoke"));
			if (UStaticMeshComponent* YokeSMC = AttachOrRefreshVehicleStaticPart(
				Vehicle, VehicleMesh, FName(TEXT("steeringwheel")), YokeTag, AutoYokeMesh))
			{
				ApplyGildedMats(YokeSMC);
			}
		}

		// Compact Glowing Carriage-Lantern resting on the rear-right fender bracket
		// Clockwork: Blender (-0.355, -0.235, 0.570) -> UE body-local (-35.5, +23.5, +29.83)
		// Medieval:  Blender (-0.565, -0.235, 0.525) -> UE body-local (-56.5, +23.5, +25.33)
		if (IsValid(AutoSirenMesh))
		{
			const FName SirenTag(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Siren") : TEXT("FF_ClockworkAutomaton_Siren"));
			const FVector SirenRelLoc = bIsMedievalAutomaton
				? FVector(-56.5f, +23.5f, +25.33f)
				: FVector(-35.5f, +23.5f, +29.83f);
			if (UStaticMeshComponent* SirenSMC = AttachOrRefreshVehicleStaticPart(
				Vehicle, VehicleMesh, FName(TEXT("body")), SirenTag, AutoSirenMesh))
			{
				SirenSMC->SetRelativeLocationAndRotation(SirenRelLoc, FRotator::ZeroRotator);
				ApplyGildedMats(SirenSMC);
			}
		}

		// Rear Spinning Wind-Up Key mounted into rear gearbox socket on `body`
		// Clockwork: Blender (-0.440, 0, 0.320) -> UE body-local (-44.0, 0, +4.83)
		// Medieval:  Blender (-0.680, 0, 0.280) -> UE body-local (-68.0, 0, +0.83)
		if (IsValid(AutoKeyMesh))
		{
			const FName KeyTag(bIsMedievalAutomaton ? TEXT("FF_MedievalAutomaton_Key") : TEXT("FF_ClockworkAutomaton_Key"));
			const FVector KeyRelLoc = bIsMedievalAutomaton
				? FVector(-68.0f, 0.0f, +0.83f)
				: FVector(-44.0f, 0.0f, +4.83f);
			if (UStaticMeshComponent* KeySMC = AttachOrRefreshVehicleStaticPart(
				Vehicle, VehicleMesh, FName(TEXT("body")), KeyTag, AutoKeyMesh))
			{
				KeySMC->SetRelativeLocationAndRotation(KeyRelLoc, FRotator::ZeroRotator);
				ApplyGildedMats(KeySMC);

				bool bAlreadyTracked = false;
				for (FFantisAnimatedAttachment& Entry : GAnimatedAttachments)
				{
					if (Entry.Comp.Get() == KeySMC)
					{
						Entry.Owner = Vehicle;
						Entry.Kind = EAnimatedVisualKind::AutomatonWindupKey;
						Entry.BaseLocation = KeyRelLoc;
						Entry.BaseRotation = FRotator::ZeroRotator;
						bAlreadyTracked = true;
						break;
					}
				}
				if (!bAlreadyTracked)
				{
					FFantisAnimatedAttachment NewEntry;
					NewEntry.Owner = Vehicle;
					NewEntry.Comp = KeySMC;
					NewEntry.Kind = EAnimatedVisualKind::AutomatonWindupKey;
					NewEntry.BaseLocation = KeyRelLoc;
					NewEntry.BaseRotation = FRotator::ZeroRotator;
					NewEntry.SpeedBlend = 36.0f;
					GAnimatedAttachments.Add(MoveTemp(NewEntry));
				}
				EnsureVisualAnimTickerStarted();
			}
		}
		return;
	}

	const TCHAR* VehDisplayName = bIsExplorer
		? TEXT("Clockwork Explorer")
		: (bIsFluidTruck ? TEXT("Tanker Coach") : (bIsTruck ? TEXT("Heavy Steam-Wain") : TEXT("Steam Coach")));
	SyncVehicleDisplayAndIdentifier(Vehicle, VehDisplayName);

	if (!GCachedSteamCoachBodyMesh.IsValid()
		|| !GCachedClockworkExplorerBodyMesh.IsValid()
		|| !GCachedHeavySteamWainBodyMesh.IsValid()
		|| !GCachedTankerCoachBodyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* BodyMesh = bIsExplorer
		? GCachedClockworkExplorerBodyMesh.Get()
		: (bIsFluidTruck ? GCachedTankerCoachBodyMesh.Get() : (bIsTruck ? GCachedHeavySteamWainBodyMesh.Get() : GCachedSteamCoachBodyMesh.Get()));
	UStaticMesh* WheelMesh = bIsExplorer
		? GCachedClockworkExplorerWheelMesh.Get()
		: ((bIsFluidTruck || bIsTruck) ? GCachedHeavySteamWainWheelMesh.Get() : GCachedSteamCoachWheelMesh.Get());
	USkeletalMeshComponent* VehicleMesh = Vehicle->GetMesh();
	if (!IsValid(BodyMesh) || !IsValid(WheelMesh) || !IsValid(VehicleMesh))
	{
		return;
	}

	const FString SkelToken = bIsExplorer
		? TEXT("SK_Explorer")
		: ((bIsFluidTruck || bIsTruck) ? TEXT("SK_Truck") : TEXT("SK_Tractor"));
	const FString TagPrefix = bIsExplorer
		? TEXT("FF_ClockworkExplorer")
		: (bIsFluidTruck ? TEXT("FF_TankerCoach") : (bIsTruck ? TEXT("FF_HeavySteamWain") : TEXT("FF_SteamCoach")));

	// Keep skeletal pose/wheel bones ticking cleanly while hiding the vanilla mesh draw pass
	VehicleMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(VehicleMesh);

	TArray<USkeletalMeshComponent*> SkelComponents;
	Vehicle->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp) || SkelComp == VehicleMesh)
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (SkelName.Contains(SkelToken, ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
		}
	}

	const FName BodyTag(*(TagPrefix + TEXT("_Body")));
	TArray<UStaticMeshComponent*> StaticComponents;
	Vehicle->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC)
			|| SMC->GetName().StartsWith(TagPrefix)
			|| SMC->ComponentTags.Contains(BodyTag))
		{
			continue;
		}
		if (IsValid(SMC->GetStaticMesh()))
		{
			HideMeshRenderPassOnly(SMC);
		}
	}

	struct FCoachPartMount
	{
		FName BoneSocket;
		FName CompTag;
		UStaticMesh* Mesh;
	};
	const FCoachPartMount FourWheelMounts[] = {
		{ FName(TEXT("BodyJoint")),     BodyTag,                                  BodyMesh },
		{ FName(TEXT("wheel_front_l")), FName(*(TagPrefix + TEXT("_Wheel_FL"))), WheelMesh },
		{ FName(TEXT("wheel_front_r")), FName(*(TagPrefix + TEXT("_Wheel_FR"))), WheelMesh },
		{ FName(TEXT("wheel_back_l")),  FName(*(TagPrefix + TEXT("_Wheel_BL"))), WheelMesh },
		{ FName(TEXT("wheel_back_r")),  FName(*(TagPrefix + TEXT("_Wheel_BR"))), WheelMesh },
	};
	const FCoachPartMount SixWheelMounts[] = {
		{ FName(TEXT("BodyJoint")),      BodyTag,                                  BodyMesh },
		{ FName(TEXT("wheel_front_l")),  FName(*(TagPrefix + TEXT("_Wheel_FL"))), WheelMesh },
		{ FName(TEXT("wheel_front_r")),  FName(*(TagPrefix + TEXT("_Wheel_FR"))), WheelMesh },
		{ FName(TEXT("wheel_middle_l")), FName(*(TagPrefix + TEXT("_Wheel_ML"))), WheelMesh },
		{ FName(TEXT("wheel_middle_r")), FName(*(TagPrefix + TEXT("_Wheel_MR"))), WheelMesh },
		{ FName(TEXT("wheel_back_l")),   FName(*(TagPrefix + TEXT("_Wheel_BL"))), WheelMesh },
		{ FName(TEXT("wheel_back_r")),   FName(*(TagPrefix + TEXT("_Wheel_BR"))), WheelMesh },
	};
	if (bIsFluidTruck || bIsTruck)
	{
		for (const FCoachPartMount& Mount : SixWheelMounts)
		{
			AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, Mount.BoneSocket, Mount.CompTag, Mount.Mesh);
		}
	}
	else
	{
		for (const FCoachPartMount& Mount : FourWheelMounts)
		{
			AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, Mount.BoneSocket, Mount.CompTag, Mount.Mesh);
		}
	}
}

void FFantisVisualPatcher::OnWheeledVehicleProxyBeginPlay(AFGWheeledVehicleProxyActor* Proxy)
{
	if (!IsValid(Proxy) || IsRunningDedicatedServer())
	{
		return;
	}
	const FString ProxyClassName = Proxy->GetClass()->GetName();
	const bool bIsCyberWagon = ProxyClassName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase)
		|| ProxyClassName.Contains(TEXT("Testa"), ESearchCase::IgnoreCase);
	const bool bIsMedievalAutomaton = ProxyClassName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);
	const bool bIsGolfcart = ProxyClassName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase) || bIsMedievalAutomaton;
	const bool bIsGoldGolfcart = bIsGolfcart && !bIsMedievalAutomaton && ProxyClassName.Contains(TEXT("Gold"), ESearchCase::IgnoreCase);
	const bool bIsTractor = ProxyClassName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase);
	const bool bIsExplorer = ProxyClassName.Contains(TEXT("Explorer"), ESearchCase::IgnoreCase);
	const bool bIsFluidTruck = ProxyClassName.Contains(TEXT("FluidTruck"), ESearchCase::IgnoreCase);
	const bool bIsTruck = !bIsFluidTruck && ProxyClassName.Contains(TEXT("Truck"), ESearchCase::IgnoreCase);
	if (!bIsCyberWagon && !bIsGolfcart && !bIsTractor && !bIsExplorer && !bIsFluidTruck && !bIsTruck)
	{
		return;
	}
	if (!GCachedSteamCoachProxyMesh.IsValid()
		|| !GCachedClockworkExplorerProxyMesh.IsValid()
		|| !GCachedHeavySteamWainProxyMesh.IsValid()
		|| !GCachedTankerCoachProxyMesh.IsValid()
		|| !GCachedClockworkAutomatonProxyMesh.IsValid()
		|| !GCachedGildedAutomatonProxyMesh.IsValid()
		|| !GCachedMedievalAutomatonProxyMesh.IsValid()
		|| !GCachedGuildTimberWagonProxyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* ProxyMesh = bIsCyberWagon
		? GCachedGuildTimberWagonProxyMesh.Get()
		: (bIsGolfcart
			? (bIsMedievalAutomaton
				? GCachedMedievalAutomatonProxyMesh.Get()
				: (bIsGoldGolfcart ? GCachedGildedAutomatonProxyMesh.Get() : GCachedClockworkAutomatonProxyMesh.Get()))
			: (bIsExplorer
				? GCachedClockworkExplorerProxyMesh.Get()
				: (bIsFluidTruck ? GCachedTankerCoachProxyMesh.Get() : (bIsTruck ? GCachedHeavySteamWainProxyMesh.Get() : GCachedSteamCoachProxyMesh.Get()))));
	UStaticMeshComponent* ProxySMC = Proxy->GetStaticMeshComponent();
	if (IsValid(ProxyMesh) && IsValid(ProxySMC))
	{
		ProxySMC->SetStaticMesh(ProxyMesh);
		ProxySMC->EmptyOverrideMaterials();
		ProxySMC->SetVisibility(true, false);
		ProxySMC->SetHiddenInGame(false, false);
	}
	const FString ProxySkelToken = bIsCyberWagon
		? TEXT("SK_Cyberwagon")
		: (bIsGolfcart
			? TEXT("SK_Golfcart")
			: (bIsExplorer
				? TEXT("SK_Explorer")
				: ((bIsFluidTruck || bIsTruck) ? TEXT("SK_Truck") : TEXT("SK_Tractor"))));
	TArray<USkeletalMeshComponent*> ProxySkels;
	Proxy->GetComponents<USkeletalMeshComponent>(ProxySkels);
	for (USkeletalMeshComponent* SkelComp : ProxySkels)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		if (SkelName.Contains(ProxySkelToken, ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
		}
	}
}

void FFantisVisualPatcher::OnWheeledVehicleHologramBeginPlay(AFGWheeledVehicleHologram* Hologram)
{
	if (!IsValid(Hologram) || IsRunningDedicatedServer())
	{
		return;
	}

	const FString HoloClassName = Hologram->GetClass()->GetName();
	const TSubclassOf<AActor> HoloBuildCls = Hologram->GetBuildClass();
	const FString HoloBuildClsName = HoloBuildCls ? HoloBuildCls->GetName() : FString();
	bool bIsCyberWagonHolo = HoloClassName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase)
		|| HoloClassName.Contains(TEXT("Testa"), ESearchCase::IgnoreCase);
	bool bIsMedievalAutomatonHolo = HoloClassName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase)
		|| HoloBuildClsName.Contains(TEXT("MedievalAutomaton"), ESearchCase::IgnoreCase);
	bool bIsGolfcartHolo = HoloClassName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase) || bIsMedievalAutomatonHolo;
	bool bIsGoldGolfcartHolo = bIsGolfcartHolo && !bIsMedievalAutomatonHolo && HoloClassName.Contains(TEXT("Gold"), ESearchCase::IgnoreCase);
	bool bIsTractorHolo = HoloClassName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase);
	bool bIsExplorerHolo = HoloClassName.Contains(TEXT("Explorer"), ESearchCase::IgnoreCase);
	bool bIsFluidTruckHolo = HoloClassName.Contains(TEXT("FluidTruck"), ESearchCase::IgnoreCase);
	bool bIsTruckHolo = !bIsFluidTruckHolo && HoloClassName.Contains(TEXT("Truck"), ESearchCase::IgnoreCase);
	TArray<UMeshComponent*> VanillaMeshes;
	USceneComponent* TargetParent = Hologram->GetRootComponent();
	UMaterialInterface* HoloMat = nullptr;

	TArray<USkeletalMeshComponent*> SkelComponents;
	Hologram->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const bool bMatchCyberWagon = bIsCyberWagonHolo || SkelName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase);
		const bool bMatchGolfcart = bIsGolfcartHolo || SkelName.Contains(TEXT("SK_Golfcart"), ESearchCase::IgnoreCase);
		const bool bMatchTractor = bIsTractorHolo || SkelName.Contains(TEXT("SK_Tractor"), ESearchCase::IgnoreCase);
		const bool bMatchExplorer = bIsExplorerHolo || SkelName.Contains(TEXT("SK_Explorer"), ESearchCase::IgnoreCase);
		const bool bMatchFluidTruck = bIsFluidTruckHolo || SkelName.Contains(TEXT("FluidTruck"), ESearchCase::IgnoreCase);
		const bool bMatchTruck = !bMatchFluidTruck && (bIsTruckHolo || SkelName.Contains(TEXT("SK_Truck"), ESearchCase::IgnoreCase));
		if (bMatchCyberWagon || bMatchGolfcart || bMatchTractor || bMatchExplorer || bMatchFluidTruck || bMatchTruck)
		{
			bIsCyberWagonHolo |= bMatchCyberWagon;
			bIsGolfcartHolo |= bMatchGolfcart;
			bIsTractorHolo |= bMatchTractor;
			bIsExplorerHolo |= bMatchExplorer;
			bIsFluidTruckHolo |= bMatchFluidTruck;
			bIsTruckHolo |= bMatchTruck;
			VanillaMeshes.Add(SkelComp);
			if (!IsValid(HoloMat))
			{
				HoloMat = SkelComp->GetMaterial(0);
			}
		}
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Hologram->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC)
			|| SMC->GetName().StartsWith(TEXT("FF_GuildTimberWagon"))
			|| SMC->GetName().StartsWith(TEXT("FF_ClockworkAutomaton"))
			|| SMC->GetName().StartsWith(TEXT("FF_MedievalAutomaton"))
			|| SMC->GetName().StartsWith(TEXT("FF_SteamCoach"))
			|| SMC->GetName().StartsWith(TEXT("FF_ClockworkExplorer"))
			|| SMC->GetName().StartsWith(TEXT("FF_HeavySteamWain"))
			|| SMC->GetName().StartsWith(TEXT("FF_TankerCoach")))
		{
			continue;
		}
		const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
		const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
		const bool bMatchCyberWagon = StaticName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase);
		const bool bMatchGolfcart = StaticName.Contains(TEXT("Golfcart"), ESearchCase::IgnoreCase);
		const bool bMatchTractor = StaticName.Contains(TEXT("Tractor"), ESearchCase::IgnoreCase);
		const bool bMatchExplorer = StaticName.Contains(TEXT("Explorer"), ESearchCase::IgnoreCase);
		const bool bMatchFluidTruck = StaticName.Contains(TEXT("TruckFluid"), ESearchCase::IgnoreCase)
			|| StaticName.Contains(TEXT("FluidTruck"), ESearchCase::IgnoreCase);
		const bool bMatchTruck = !bMatchFluidTruck && StaticName.Contains(TEXT("Truck"), ESearchCase::IgnoreCase);
		if (bMatchCyberWagon || bMatchGolfcart || bMatchTractor || bMatchExplorer || bMatchFluidTruck || bMatchTruck)
		{
			bIsCyberWagonHolo |= bMatchCyberWagon;
			bIsGolfcartHolo |= bMatchGolfcart;
			bIsTractorHolo |= bMatchTractor;
			bIsExplorerHolo |= bMatchExplorer;
			bIsFluidTruckHolo |= bMatchFluidTruck;
			bIsTruckHolo |= bMatchTruck;
			VanillaMeshes.Add(SMC);
			if (!IsValid(HoloMat))
			{
				HoloMat = SMC->GetMaterial(0);
			}
		}
	}

	if (!bIsCyberWagonHolo && !bIsGolfcartHolo && !bIsTractorHolo && !bIsExplorerHolo && !bIsFluidTruckHolo && !bIsTruckHolo)
	{
		return;
	}
	if (!GCachedSteamCoachProxyMesh.IsValid()
		|| !GCachedClockworkExplorerProxyMesh.IsValid()
		|| !GCachedHeavySteamWainProxyMesh.IsValid()
		|| !GCachedTankerCoachProxyMesh.IsValid()
		|| !GCachedClockworkAutomatonProxyMesh.IsValid()
		|| !GCachedGildedAutomatonProxyMesh.IsValid()
		|| !GCachedMedievalAutomatonProxyMesh.IsValid()
		|| !GCachedGuildTimberWagonProxyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* ProxyMesh = bIsCyberWagonHolo
		? GCachedGuildTimberWagonProxyMesh.Get()
		: (bIsGolfcartHolo
			? (bIsMedievalAutomatonHolo
				? GCachedMedievalAutomatonProxyMesh.Get()
				: (bIsGoldGolfcartHolo ? GCachedGildedAutomatonProxyMesh.Get() : GCachedClockworkAutomatonProxyMesh.Get()))
			: (bIsExplorerHolo
				? GCachedClockworkExplorerProxyMesh.Get()
				: (bIsFluidTruckHolo ? GCachedTankerCoachProxyMesh.Get() : (bIsTruckHolo ? GCachedHeavySteamWainProxyMesh.Get() : GCachedSteamCoachProxyMesh.Get()))));
	const FName HoloTag = bIsCyberWagonHolo
		? FName(TEXT("FF_GuildTimberWagon_HoloMesh"))
		: (bIsGolfcartHolo
			? FName(bIsMedievalAutomatonHolo ? TEXT("FF_MedievalAutomaton_HoloMesh") : TEXT("FF_ClockworkAutomaton_HoloMesh"))
			: (bIsExplorerHolo
				? FName(TEXT("FF_ClockworkExplorer_HoloMesh"))
				: (bIsFluidTruckHolo ? FName(TEXT("FF_TankerCoach_HoloMesh")) : (bIsTruckHolo ? FName(TEXT("FF_HeavySteamWain_HoloMesh")) : FName(TEXT("FF_SteamCoach_HoloMesh"))))));
	if (!IsValid(ProxyMesh) || !IsValid(TargetParent))
	{
		return;
	}

	for (UMeshComponent* VanillaComp : VanillaMeshes)
	{
		HideMeshRenderPassOnly(VanillaComp);
	}

	if (UStaticMeshComponent* HoloSMC = AttachOrRefreshVehicleStaticPart(
		Hologram,
		TargetParent,
		NAME_None,
		HoloTag,
		ProxyMesh))
	{
		if (IsValid(HoloMat))
		{
			const int32 NumMats = FMath::Max(HoloSMC->GetNumMaterials(), ProxyMesh->GetStaticMaterials().Num());
			for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
			{
				HoloSMC->SetMaterial(SlotIdx, HoloMat);
			}
		}
	}
}
#endif

void FFantisVisualPatcher::PatchRailroadSignalVisuals(AFGBuildableRailroadSignal* Signal)
{
	if (!IsValid(Signal) || Signal->IsTemplate())
	{
		return;
	}
	UFGColoredInstanceMeshProxy* SignalSMC = Signal->mSignalComponent;
	if (!IsValid(SignalSMC))
	{
		return;
	}

	UStaticMesh* TargetMesh = SignalSMC->GetStaticMesh();
	if (const UFGBuildableRailroadSignalSparseData* Sparse = Signal->GetRailroadSignalSparesData())
	{
		UStaticMesh* SparseMesh = Signal->IsLeftHanded() ? Sparse->mLeftHandedMesh.Get() : Sparse->mRightHandedMesh.Get();
		if (IsValid(SparseMesh))
		{
			TargetMesh = SparseMesh;
		}
	}

	if (IsValid(TargetMesh) && SignalSMC->GetStaticMesh() != TargetMesh)
	{
		if (SignalSMC->Mobility != EComponentMobility::Movable)
		{
			SignalSMC->SetMobility(EComponentMobility::Movable);
		}
		SignalSMC->SetStaticMesh(TargetMesh);
		if (!IsRunningDedicatedServer())
		{
			SignalSMC->EmptyOverrideMaterials();
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (!IsValid(TargetMesh))
		{
			return;
		}

		// Let the build-effect materialize animation finish cleanly on SignalSMC before swapping to our non-instanced visual.
		if (Signal->IsPlayingBuildEffect())
		{
			return;
		}

		// Suppress SignalSMC's own instancing & main-pass draw (keep hierarchy visibility + collision for dismantle/targeting),
		// and render through a dedicated plain UStaticMeshComponent so OnBuildEffectFinished / significance changes can NEVER
		// drop the render state and make the built signal invisible, while preserving live per-signal aspect MIDs.
		SignalSMC->mBlockInstancing = true;
		SignalSMC->mBlockBuildableCustomizationUpdates = true;
		SignalSMC->mBlockColoring = true;
		SignalSMC->SetInstanced(false);
		HideMeshRenderPassKeepVisibility(SignalSMC);

		static const FName kVisualCompName(TEXT("FF_RailroadSignalVisual"));
		UStaticMeshComponent* VisualSMC = nullptr;
		TArray<UStaticMeshComponent*> MeshComps;
		Signal->GetComponents<UStaticMeshComponent>(MeshComps);
		for (UStaticMeshComponent* Comp : MeshComps)
		{
			if (IsValid(Comp) && Comp->GetFName() == kVisualCompName)
			{
				VisualSMC = Comp;
				break;
			}
		}

		USceneComponent* RootComp = Signal->GetRootComponent();
		USceneComponent* AttachParent = IsValid(RootComp) ? RootComp : static_cast<USceneComponent*>(SignalSMC);
		const FTransform DesiredRelXf = (AttachParent == RootComp)
			? ((SignalSMC->GetAttachParent() == RootComp)
				? SignalSMC->GetRelativeTransform()
				: SignalSMC->GetComponentTransform().GetRelativeTransform(Signal->GetActorTransform()))
			: FTransform::Identity;

		if (!IsValid(VisualSMC))
		{
			VisualSMC = NewObject<UStaticMeshComponent>(Signal, kVisualCompName, RF_Transient);
			if (!IsValid(VisualSMC))
			{
				return;
			}
			VisualSMC->SetMobility(EComponentMobility::Movable);
			VisualSMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			VisualSMC->SetGenerateOverlapEvents(false);
			VisualSMC->SetCanEverAffectNavigation(false);
			VisualSMC->SetCastShadow(true);
			VisualSMC->bCastStaticShadow = false;
			VisualSMC->SetComponentTickEnabled(false);
			VisualSMC->SetupAttachment(AttachParent);
			VisualSMC->SetRelativeTransform(DesiredRelXf);
			VisualSMC->RegisterComponent();
		}
		else
		{
			if (VisualSMC->GetAttachParent() != AttachParent)
			{
				VisualSMC->AttachToComponent(AttachParent, FAttachmentTransformRules::KeepRelativeTransform);
			}
			VisualSMC->SetRelativeTransform(DesiredRelXf);
		}

		if (VisualSMC->GetStaticMesh() != TargetMesh)
		{
			VisualSMC->SetStaticMesh(TargetMesh);
			VisualSMC->EmptyOverrideMaterials();
		}
		VisualSMC->bRenderInMainPass = true;
		VisualSMC->SetVisibility(true, false);
		VisualSMC->SetHiddenInGame(false, false);

		const ERailroadBlockValidation Validation = Signal->GetBlockValidation();
		const ERailroadSignalAspect Aspect = Signal->GetAspect();
		FLinearColor AspectColor(1.0f, 0.65f, 0.04f, 1.0f);
		float AspectStrength = 6.5f;
		if (Validation == ERailroadBlockValidation::RBV_Valid && Aspect != ERailroadSignalAspect::RSA_None)
		{
			switch (Aspect)
			{
			case ERailroadSignalAspect::RSA_Clear:
				AspectColor = FLinearColor(0.08f, 0.95f, 0.25f, 1.0f);
				AspectStrength = 7.5f;
				break;
			case ERailroadSignalAspect::RSA_Stop:
				AspectColor = FLinearColor(1.0f, 0.08f, 0.05f, 1.0f);
				AspectStrength = 8.0f;
				break;
			case ERailroadSignalAspect::RSA_Dock:
				AspectColor = FLinearColor(0.15f, 0.75f, 1.0f, 1.0f);
				AspectStrength = 7.5f;
				break;
			default:
				break;
			}
		}

		const TArray<FStaticMaterial>& StaticMats = TargetMesh->GetStaticMaterials();
		for (int32 SlotIdx = 0; SlotIdx < StaticMats.Num(); ++SlotIdx)
		{
			UMaterialInterface* BaseMat = StaticMats[SlotIdx].MaterialInterface;
			if (!IsValid(BaseMat) || !BaseMat->GetName().Contains(TEXT("EmberGlow"), ESearchCase::IgnoreCase))
			{
				continue;
			}
			UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(VisualSMC->GetMaterial(SlotIdx));
			if (!IsValid(MID))
			{
				MID = VisualSMC->CreateDynamicMaterialInstance(SlotIdx, BaseMat);
			}
			if (IsValid(MID))
			{
				MID->SetVectorParameterValue(FName(TEXT("EmissiveColor")), AspectColor);
				MID->SetScalarParameterValue(FName(TEXT("EmissiveStrength")), AspectStrength);
			}
		}
		VisualSMC->MarkRenderStateDirty();
	}
#endif
}

#if !UE_SERVER
void FFantisVisualPatcher::OnRailroadVehicleBeginPlay(AFGRailroadVehicle* Vehicle)
{
	if (!IsValid(Vehicle) || IsRunningDedicatedServer())
	{
		return;
	}
	const bool bIsLoco = Vehicle->IsA<AFGLocomotive>()
		|| Vehicle->GetClass()->GetName().Contains(TEXT("Locomotive"), ESearchCase::IgnoreCase);
	const bool bIsWagon = !bIsLoco && (Vehicle->IsA<AFGFreightWagon>()
		|| Vehicle->GetClass()->GetName().Contains(TEXT("FreightWagon"), ESearchCase::IgnoreCase));
	if (!bIsLoco && !bIsWagon)
	{
		return;
	}

	if (!GCachedRunedLocomotiveBodyMesh.IsValid()
		|| !GCachedRunedLocomotiveCoreMesh.IsValid()
		|| !GCachedFreightCarriageBodyMesh.IsValid()
		|| !GCachedFreightCargoCrateMesh.IsValid()
		|| !GCachedFreightCargoTankMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}

	Vehicle->mDisplayName = FText::FromString(bIsLoco ? TEXT("Runed Steam Locomotive") : TEXT("Guild Freight Carriage"));
	UStaticMesh* BodyMesh = bIsLoco ? GCachedRunedLocomotiveBodyMesh.Get() : GCachedFreightCarriageBodyMesh.Get();
	USkeletalMeshComponent* VehicleMesh = Vehicle->GetMesh();
	if (!IsValid(BodyMesh) || !IsValid(VehicleMesh))
	{
		return;
	}

	VehicleMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(VehicleMesh);

	const FName BodyTag(bIsLoco ? TEXT("FF_RunedLocomotive_Body") : TEXT("FF_FreightCarriage_Body"));
	TArray<UStaticMeshComponent*> StaticComponents;
	Vehicle->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC)
			|| SMC->ComponentTags.Contains(BodyTag)
			|| SMC->GetName().StartsWith(TEXT("FF_Anim_")))
		{
			continue;
		}
		const UStaticMesh* CurMesh = SMC->GetStaticMesh();
		const FString MeshName = CurMesh ? CurMesh->GetName() : FString();
		if (MeshName.StartsWith(TEXT("SM_FF_"), ESearchCase::IgnoreCase))
		{
			continue;
		}
		if (bIsWagon && (MeshName.Equals(TEXT("SM_Freight_Cargo"), ESearchCase::IgnoreCase)
			|| MeshName.Equals(TEXT("SM_Freight_Fuel"), ESearchCase::IgnoreCase)))
		{
			UStaticMesh* CargoReplacement = MeshName.Equals(TEXT("SM_Freight_Fuel"), ESearchCase::IgnoreCase)
				? GCachedFreightCargoTankMesh.Get()
				: GCachedFreightCargoCrateMesh.Get();
			if (IsValid(CargoReplacement))
			{
				SMC->SetStaticMesh(CargoReplacement);
				SMC->EmptyOverrideMaterials();
			}
			continue;
		}
		if (MeshName.Contains(bIsLoco ? TEXT("Locomotive") : TEXT("Freight_Wagon"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SMC);
		}
	}

	UStaticMeshComponent* BodySMC = AttachOrRefreshVehicleStaticPart(Vehicle, VehicleMesh, NAME_None, BodyTag, BodyMesh);
	if (bIsLoco && IsValid(BodySMC) && GCachedRunedLocomotiveCoreMesh.IsValid())
	{
		AttachOrSyncAnimatedComponent(
			Vehicle,
			FName(TEXT("FF_Anim_RunedLocomotiveCore")),
			GCachedRunedLocomotiveCoreMesh.Get(),
			FVector(80.0, 0.0, 435.0),
			EAnimatedVisualKind::LocomotiveAetherCore,
			BodySMC);
		EnsureVisualAnimTickerStarted();
	}
}

void FFantisVisualPatcher::OnRailroadVehicleHologramBeginPlay(AFGRailroadVehicleHologram* Hologram)
{
	if (!IsValid(Hologram) || IsRunningDedicatedServer())
	{
		return;
	}
	const FString HoloClassName = Hologram->GetClass()->GetName();
	bool bIsLocoHolo = HoloClassName.Contains(TEXT("Locomotive"), ESearchCase::IgnoreCase);
	bool bIsWagonHolo = !bIsLocoHolo && HoloClassName.Contains(TEXT("FreightWagon"), ESearchCase::IgnoreCase);

	TArray<UMeshComponent*> VanillaMeshes;
	USceneComponent* TargetParent = Hologram->GetRootComponent();
	UMaterialInterface* HoloMat = nullptr;

	TArray<USkeletalMeshComponent*> SkelComponents;
	Hologram->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const bool bMatchLoco = bIsLocoHolo || SkelName.Contains(TEXT("Locomotive"), ESearchCase::IgnoreCase);
		const bool bMatchWagon = !bMatchLoco && (bIsWagonHolo || SkelName.Contains(TEXT("Freight_Wagon"), ESearchCase::IgnoreCase));
		if (bMatchLoco || bMatchWagon)
		{
			bIsLocoHolo |= bMatchLoco;
			bIsWagonHolo |= bMatchWagon;
			VanillaMeshes.Add(SkelComp);
			if (!IsValid(HoloMat))
			{
				HoloMat = SkelComp->GetMaterial(0);
			}
		}
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Hologram->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC)
			|| SMC->GetName().StartsWith(TEXT("FF_RunedLocomotive"))
			|| SMC->GetName().StartsWith(TEXT("FF_FreightCarriage")))
		{
			continue;
		}
		const UStaticMesh* StaticAsset = SMC->GetStaticMesh();
		const FString StaticName = StaticAsset ? StaticAsset->GetName() : FString();
		const bool bMatchLoco = StaticName.Contains(TEXT("Locomotive"), ESearchCase::IgnoreCase);
		const bool bMatchWagon = !bMatchLoco && StaticName.Contains(TEXT("Freight"), ESearchCase::IgnoreCase);
		if (bMatchLoco || bMatchWagon)
		{
			bIsLocoHolo |= bMatchLoco;
			bIsWagonHolo |= bMatchWagon;
			VanillaMeshes.Add(SMC);
			if (!IsValid(HoloMat))
			{
				HoloMat = SMC->GetMaterial(0);
			}
		}
	}

	if (!bIsLocoHolo && !bIsWagonHolo)
	{
		return;
	}
	if (!GCachedRunedLocomotiveBodyMesh.IsValid()
		|| !GCachedRunedLocomotiveCoreMesh.IsValid()
		|| !GCachedFreightCarriageBodyMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* HoloMesh = bIsLocoHolo ? GCachedRunedLocomotiveBodyMesh.Get() : GCachedFreightCarriageBodyMesh.Get();
	const FName HoloTag(bIsLocoHolo ? TEXT("FF_RunedLocomotive_HoloMesh") : TEXT("FF_FreightCarriage_HoloMesh"));
	if (!IsValid(HoloMesh) || !IsValid(TargetParent))
	{
		return;
	}
	for (UMeshComponent* VanillaComp : VanillaMeshes)
	{
		HideMeshRenderPassOnly(VanillaComp);
	}
	if (UStaticMeshComponent* HoloSMC = AttachOrRefreshVehicleStaticPart(Hologram, TargetParent, NAME_None, HoloTag, HoloMesh))
	{
		if (IsValid(HoloMat))
		{
			const int32 NumMats = FMath::Max(HoloSMC->GetNumMaterials(), HoloMesh->GetStaticMaterials().Num());
			for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
			{
				HoloSMC->SetMaterial(SlotIdx, HoloMat);
			}
		}
		if (bIsLocoHolo && GCachedRunedLocomotiveCoreMesh.IsValid())
		{
			UStaticMesh* CoreHoloMesh = GCachedRunedLocomotiveCoreMesh.Get();
			if (UStaticMeshComponent* CoreHoloSMC = AttachOrRefreshVehicleStaticPart(
				Hologram,
				HoloSMC,
				NAME_None,
				FName(TEXT("FF_RunedLocomotive_CoreHolo")),
				CoreHoloMesh))
			{
				CoreHoloSMC->SetRelativeLocation(FVector(80.0, 0.0, 435.0));
				if (IsValid(HoloMat))
				{
					const int32 NumCoreMats = FMath::Max(CoreHoloSMC->GetNumMaterials(), CoreHoloMesh->GetStaticMaterials().Num());
					for (int32 SlotIdx = 0; SlotIdx < NumCoreMats; ++SlotIdx)
					{
						CoreHoloSMC->SetMaterial(SlotIdx, HoloMat);
					}
				}
			}
		}
	}
}

void FFantisVisualPatcher::OnDroneVehicleBeginPlay(AFGDroneVehicle* Drone)
{
	if (!IsValid(Drone) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedClockworkOwlMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* OwlMesh = GCachedClockworkOwlMesh.Get();
	USkeletalMeshComponent* DroneMesh = Drone->GetMesh();
	if (!IsValid(OwlMesh) || !IsValid(DroneMesh))
	{
		return;
	}

	Drone->mDisplayName = FText::FromString(TEXT("Clockwork Owl Familiar"));
	DroneMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(DroneMesh);

	const FName OwlTag(TEXT("FF_ClockworkOwlFamiliar_Body"));
	TArray<UStaticMeshComponent*> StaticComponents;
	Drone->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC) || SMC->ComponentTags.Contains(OwlTag))
		{
			continue;
		}
		HideMeshRenderPassOnly(SMC);
	}

	// Attach to the animated 'drone' bone (child of 'root') so the Clockwork Owl follows
	// Land_01 (root -> +800,0,-294.6), TakeOff_01 (drone -> +800,0,-294.6..0), and FlyingIdle_01 bobbing
	// right into the center of the Arcane Familiar Rookery landing pad.
	const USkeletalMesh* DroneSkelAsset = DroneMesh->GetSkeletalMeshAsset();
	const FName DroneBodyBone(TEXT("drone"));
	if (IsValid(DroneSkelAsset) && DroneSkelAsset->GetRefSkeleton().FindBoneIndex(DroneBodyBone) != INDEX_NONE)
	{
		AttachPartToRefBoneSpace(Drone, DroneMesh, DroneBodyBone, OwlTag, OwlMesh);
	}
	else
	{
		AttachOrRefreshVehicleStaticPart(Drone, DroneMesh, NAME_None, OwlTag, OwlMesh);
	}
}

void FFantisVisualPatcher::OnDroneHologramBeginPlay(AFGBuildableDroneHologram* Hologram)
{
	if (!IsValid(Hologram) || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GCachedClockworkOwlMesh.IsValid())
	{
		ApplyVehicleVisualCaches();
	}
	UStaticMesh* OwlMesh = GCachedClockworkOwlMesh.Get();
	USceneComponent* TargetParent = Hologram->GetRootComponent();
	if (!IsValid(OwlMesh) || !IsValid(TargetParent))
	{
		return;
	}

	TArray<UMeshComponent*> VanillaMeshes;
	UMaterialInterface* HoloMat = nullptr;
	const FName OwlHoloTag(TEXT("FF_ClockworkOwlFamiliar_HoloMesh"));

	TArray<USkeletalMeshComponent*> SkelComponents;
	Hologram->GetComponents<USkeletalMeshComponent>(SkelComponents);
	for (USkeletalMeshComponent* SkelComp : SkelComponents)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		VanillaMeshes.Add(SkelComp);
		if (!IsValid(HoloMat))
		{
			HoloMat = SkelComp->GetMaterial(0);
		}
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	Hologram->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC) || SMC->ComponentTags.Contains(OwlHoloTag) || SMC->GetName().StartsWith(TEXT("FF_ClockworkOwlFamiliar")))
		{
			continue;
		}
		VanillaMeshes.Add(SMC);
		if (!IsValid(HoloMat))
		{
			HoloMat = SMC->GetMaterial(0);
		}
	}

	for (UMeshComponent* VanillaComp : VanillaMeshes)
	{
		HideMeshRenderPassOnly(VanillaComp);
	}
	if (UStaticMeshComponent* HoloSMC = AttachOrRefreshVehicleStaticPart(Hologram, TargetParent, NAME_None, OwlHoloTag, OwlMesh))
	{
		if (IsValid(HoloMat))
		{
			const int32 NumMats = FMath::Max(HoloSMC->GetNumMaterials(), OwlMesh->GetStaticMaterials().Num());
			for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
			{
				HoloSMC->SetMaterial(SlotIdx, HoloMat);
			}
		}
	}
}

void FFantisVisualPatcher::PatchStartingPodVisuals(AFGStartingPod* Pod, int32 RetryAttempt)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
	{
		return;
	}

	Pod->mDisplayName = FText::FromString(TEXT("Arrival Vessel"));

	// Warm amber lantern-gold tint for cabin & exterior pod lights
	TArray<ULightComponent*> Lights;
	Pod->GetComponents<ULightComponent>(Lights);
	for (ULightComponent* LightComp : Lights)
	{
		if (IsValid(LightComp))
		{
			LightComp->SetLightColor(FLinearColor(1.0f, 0.72f, 0.36f), true);
		}
	}

	if (!GCachedArrivalVesselBodyMesh.IsValid()
		|| !GCachedArrivalVesselDoorMesh.IsValid()
		|| !GCachedArrivalVesselScreenMesh.IsValid()
		|| !GCachedArrivalVesselSeatMesh.IsValid())
	{
		FFantisVisualPatcher::ApplyDropPodVisualCaches();
	}

	USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent;
	if (!IsValid(PodSkel))
	{
		return;
	}

	if (!IsValid(PodSkel->GetSkeletalMeshAsset()) && !Pod->mDropModSkeletalMesh.IsNull())
	{
		if (USkeletalMesh* LoadedSkel = Pod->mDropModSkeletalMesh.LoadSynchronous())
		{
			PodSkel->SetSkeletalMeshAsset(LoadedSkel);
		}
	}

	if (!IsValid(PodSkel->GetSkeletalMeshAsset()))
	{
		if (RetryAttempt < 30 && IsValid(Pod->GetWorld()))
		{
			const TWeakObjectPtr<AFGStartingPod> WeakPod(Pod);
			FTimerHandle RetryHandle;
			Pod->GetWorld()->GetTimerManager().SetTimer(
				RetryHandle,
				[WeakPod, NextAttempt = RetryAttempt + 1]()
				{
					if (AFGStartingPod* ResolvedPod = WeakPod.Get())
					{
						FFantisVisualPatcher::PatchStartingPodVisuals(ResolvedPod, NextAttempt);
					}
				},
				0.1f,
				false);
		}
		return;
	}

	// Capture live Cutscene_Video_Mat before hiding vanilla skeletal render passes
	UMaterialInterface* VideoMat = nullptr;
	const TArray<FName> SlotNames = PodSkel->GetMaterialSlotNames();
	const int32 NumPodMats = PodSkel->GetNumMaterials();
	for (int32 SlotIdx = 0; SlotIdx < NumPodMats; ++SlotIdx)
	{
		const FName SlotName = SlotNames.IsValidIndex(SlotIdx)
			? SlotNames[SlotIdx]
			: NAME_None;
		UMaterialInterface* CandidateMat = PodSkel->GetMaterial(SlotIdx);
		const FString SlotStr = SlotName.ToString();
		const FString MatStr = IsValid(CandidateMat) ? CandidateMat->GetName() : FString();
		if (SlotStr.Contains(TEXT("Cutscene_Video"), ESearchCase::IgnoreCase)
			|| SlotStr.Contains(TEXT("Video"), ESearchCase::IgnoreCase)
			|| MatStr.Contains(TEXT("Cutscene_Video"), ESearchCase::IgnoreCase)
			|| MatStr.Contains(TEXT("Video"), ESearchCase::IgnoreCase))
		{
			if (IsValid(CandidateMat))
			{
				FFantisFactoryModule::KeepAssetAlive(CandidateMat);
				VideoMat = CandidateMat;
				break;
			}
		}
	}

	// Keep bone animations & collision ticking cleanly while hiding vanilla render/depth passes
	PodSkel->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	HideMeshRenderPassOnly(PodSkel);

	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("droppodmoveable")),
		FName(TEXT("FF_ArrivalVessel_Body")),
		GCachedArrivalVesselBodyMesh.Get());
	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("door_04")),
		FName(TEXT("FF_ArrivalVessel_Door")),
		GCachedArrivalVesselDoorMesh.Get());
	UStaticMeshComponent* ScreenSMC = AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("screen_rotation")),
		FName(TEXT("FF_ArrivalVessel_Screen")),
		GCachedArrivalVesselScreenMesh.Get());
	AttachPartToRefBoneSpace(
		Pod,
		PodSkel,
		FName(TEXT("droppod")),
		FName(TEXT("FF_ArrivalVessel_Seat")),
		GCachedArrivalVesselSeatMesh.Get());

	if (IsValid(ScreenSMC) && IsValid(VideoMat))
	{
		UStaticMesh* ScreenSM = ScreenSMC->GetStaticMesh();
		int32 VideoSlotIdx = INDEX_NONE;
		if (IsValid(ScreenSM))
		{
			const TArray<FStaticMaterial>& StaticMats = ScreenSM->GetStaticMaterials();
			for (int32 SlotIdx = 0; SlotIdx < StaticMats.Num(); ++SlotIdx)
			{
				const FString SlotName = StaticMats[SlotIdx].MaterialSlotName.ToString();
				const FString MatName = IsValid(StaticMats[SlotIdx].MaterialInterface)
					? StaticMats[SlotIdx].MaterialInterface->GetName()
					: FString();
				if (SlotName.Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase)
					|| MatName.Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase))
				{
					VideoSlotIdx = SlotIdx;
					break;
				}
			}
		}
		if (VideoSlotIdx == INDEX_NONE)
		{
			const int32 NumScreenMats = ScreenSMC->GetNumMaterials();
			for (int32 SlotIdx = 0; SlotIdx < NumScreenMats; ++SlotIdx)
			{
				UMaterialInterface* Mat = ScreenSMC->GetMaterial(SlotIdx);
				if (IsValid(Mat) && Mat->GetName().Contains(TEXT("M_FF_DarkBasalt"), ESearchCase::IgnoreCase))
				{
					VideoSlotIdx = SlotIdx;
					break;
				}
			}
		}
		if (VideoSlotIdx != INDEX_NONE)
		{
			ScreenSMC->SetMaterial(VideoSlotIdx, VideoMat);
		}
	}

	PatchStartingPodCrates(Pod);
	PatchStartingPodBuildGun(Pod);

	// Blueprint Local_SetupIntroSequence / ReceiveBeginPlay spawns the 6 interior crates & wall BuildGun after C++ Super returns
	if (IsValid(Pod->GetWorld()))
	{
		const TWeakObjectPtr<AFGStartingPod> WeakPod(Pod);
		FTimerManager& TimerMgr = Pod->GetWorld()->GetTimerManager();
		TimerMgr.SetTimerForNextTick([WeakPod]()
		{
			if (AFGStartingPod* ResolvedPod = WeakPod.Get())
			{
				FFantisVisualPatcher::PatchStartingPodCrates(ResolvedPod);
				FFantisVisualPatcher::PatchStartingPodBuildGun(ResolvedPod);
			}
		});
		for (const float DelaySec : { 0.25f, 1.0f, 2.5f })
		{
			FTimerHandle SweepHandle;
			TimerMgr.SetTimer(
				SweepHandle,
				[WeakPod]()
				{
					if (AFGStartingPod* ResolvedPod = WeakPod.Get())
					{
						FFantisVisualPatcher::PatchStartingPodCrates(ResolvedPod);
						FFantisVisualPatcher::PatchStartingPodBuildGun(ResolvedPod);
					}
				},
				DelaySec,
				false);
		}
	}
}

void FFantisVisualPatcher::PatchStartingPodCrates(AFGStartingPod* Pod)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCachedStartingPodCrateMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMesh* CrateMesh = GCachedStartingPodCrateMesh.Get();
	if (!IsValid(CrateMesh))
	{
		return;
	}

	TSet<UStaticMeshComponent*> CandidateSMCs;
	TArray<UStaticMeshComponent*> OwnedSMCs;
	Pod->GetComponents<UStaticMeshComponent>(OwnedSMCs);
	for (UStaticMeshComponent* SMC : OwnedSMCs)
	{
		CandidateSMCs.Add(SMC);
	}
	if (USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent)
	{
		TArray<USceneComponent*> ChildComps;
		PodSkel->GetChildrenComponents(true, ChildComps);
		for (USceneComponent* Child : ChildComps)
		{
			if (UStaticMeshComponent* ChildSMC = Cast<UStaticMeshComponent>(Child))
			{
				CandidateSMCs.Add(ChildSMC);
			}
		}
	}

	for (UStaticMeshComponent* SMC : CandidateSMCs)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		bool bIsArrivalVesselPart = false;
		for (const FName& Tag : SMC->ComponentTags)
		{
			if (Tag.ToString().StartsWith(TEXT("FF_ArrivalVessel_")))
			{
				bIsArrivalVesselPart = true;
				break;
			}
		}
		if (bIsArrivalVesselPart)
		{
			continue;
		}

		const UStaticMesh* CurrentSM = SMC->GetStaticMesh();
		const FString MeshName = CurrentSM ? CurrentSM->GetName() : FString();
		const FString SocketName = SMC->GetAttachSocketName().ToString();
		if (CurrentSM != CrateMesh
			&& (MeshName.Contains(TEXT("StoragePlayer"), ESearchCase::IgnoreCase)
				|| SocketName.Contains(TEXT("Box0"), ESearchCase::IgnoreCase)))
		{
			SMC->SetStaticMesh(CrateMesh);
			SMC->EmptyOverrideMaterials();
		}
	}
}

void FFantisVisualPatcher::PatchStartingPodBuildGun(AFGStartingPod* Pod)
{
	if (!IsValid(Pod) || IsRunningDedicatedServer())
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

	TSet<USkeletalMeshComponent*> CandidateSkels;
	TArray<USkeletalMeshComponent*> OwnedSkels;
	Pod->GetComponents<USkeletalMeshComponent>(OwnedSkels);
	for (USkeletalMeshComponent* SkelComp : OwnedSkels)
	{
		CandidateSkels.Add(SkelComp);
	}
	if (USkeletalMeshComponent* PodSkel = Pod->mDropPodMeshComponent)
	{
		TArray<USceneComponent*> ChildComps;
		PodSkel->GetChildrenComponents(true, ChildComps);
		for (USceneComponent* Child : ChildComps)
		{
			if (USkeletalMeshComponent* ChildSkel = Cast<USkeletalMeshComponent>(Child))
			{
				CandidateSkels.Add(ChildSkel);
			}
		}
	}

	for (USkeletalMeshComponent* SkelComp : CandidateSkels)
	{
		if (!IsValid(SkelComp) || SkelComp == Pod->mDropPodMeshComponent)
		{
			continue;
		}

		const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset();
		const FString SkelName = SkelAsset ? SkelAsset->GetName() : FString();
		const FString CompName = SkelComp->GetName();
		const FString SocketName = SkelComp->GetAttachSocketName().ToString();

		if (SkelName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase)
			|| CompName.Contains(TEXT("ChainLoop"), ESearchCase::IgnoreCase))
		{
			HideMeshRenderPassOnly(SkelComp);
			continue;
		}

		if (SkelName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase)
			|| SocketName.Contains(TEXT("BuildGun"), ESearchCase::IgnoreCase))
		{
			// Keep handle bone animating through intro spin/landing while hiding vanilla pistol render passes
			SkelComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			HideMeshRenderPassOnly(SkelComp);

			const FName StaffTag(TEXT("FF_ArrivalVessel_ArchitectsStaff"));
			if (IsValid(SkelAsset) && SkelAsset->GetRefSkeleton().FindBoneIndex(FName(TEXT("handle"))) != INDEX_NONE)
			{
				AttachPartToRefBoneSpace(
					Pod,
					SkelComp,
					FName(TEXT("handle")),
					StaffTag,
					StaffMesh);
			}
			else
			{
				AttachOrRefreshVehicleStaticPart(
					Pod,
					SkelComp,
					NAME_None,
					StaffTag,
					StaffMesh);
			}
		}
	}
}
#endif

bool FFantisVisualPatcher::ApplyDropPodVisualCaches()
{
	static bool GbApplyingDropPodCaches = false;
	if (GbApplyingDropPodCaches)
	{
		return false;
	}
	TGuardValue<bool> ReentrancyGuard(GbApplyingDropPodCaches, true);

	bool bArrivalVesselOk = true;
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		UStaticMesh* BodyMesh = LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Body.SM_FF_ArrivalVessel_Body"),
			GCachedArrivalVesselBodyMesh,
			TEXT("arrival_vessel"));
		UStaticMesh* DoorMesh = LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Door.SM_FF_ArrivalVessel_Door"),
			GCachedArrivalVesselDoorMesh,
			TEXT("arrival_vessel"));
		UStaticMesh* ScreenMesh = LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Screen.SM_FF_ArrivalVessel_Screen"),
			GCachedArrivalVesselScreenMesh,
			TEXT("arrival_vessel"));
		UStaticMesh* SeatMesh = LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_ArrivalVessel_Seat.SM_FF_ArrivalVessel_Seat"),
			GCachedArrivalVesselSeatMesh,
			TEXT("arrival_vessel"));
		UStaticMesh* CrateMesh = LoadAndKeepStaticMeshAsset(
			TEXT("/FantisFactory/Tier00/Meshes/SM_FF_HubStorageBox.SM_FF_HubStorageBox"),
			GCachedStartingPodCrateMesh,
			TEXT("arrival_vessel_crate"));
		bArrivalVesselOk = IsValid(BodyMesh)
			&& IsValid(DoorMesh)
			&& IsValid(ScreenMesh)
			&& IsValid(SeatMesh)
			&& IsValid(CrateMesh);
	}
#endif
	UStaticMesh* CrashVesselMesh = LoadAndKeepStaticMeshAsset(
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_CrashSite_Vessel.SM_FF_CrashSite_Vessel"),
		GCachedCrashSiteVesselMesh,
		TEXT("crash_site"));

	const TCHAR* DebrisPaths[4] = {
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_01.SM_FF_WreckDebris_01"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_02.SM_FF_WreckDebris_02"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_03.SM_FF_WreckDebris_03"),
		TEXT("/FantisFactory/Tier00/Meshes/SM_FF_WreckDebris_04.SM_FF_WreckDebris_04"),
	};
	bool bDebrisOk = true;
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMesh* Loaded = LoadAndKeepStaticMeshAsset(DebrisPaths[i], GCachedWreckDebrisMeshes[i], TEXT("crash_debris"));
		bDebrisOk = bDebrisOk && IsValid(Loaded);
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (UClass* StartPodClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/BP_StartingPod.BP_StartingPod_C")))
		{
			if (AFGStartingPod* StartPodCDO = Cast<AFGStartingPod>(StartPodClass->GetDefaultObject()))
			{
				StartPodCDO->mDisplayName = FText::FromString(TEXT("Arrival Vessel"));
			}
		}
	}
#endif
	int32 TemplatesPatched = 0;
	if (UClass* DropPodClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DropPod.BP_DropPod_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(DropPodClass);
		if (AFGCrashSiteBaseActor* CrashCDO = Cast<AFGCrashSiteBaseActor>(DropPodClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(CrashCDO);
			CrashCDO->mDisplayName = FText::FromString(TEXT("Fallen Guild Vessel"));
		}
		if (UBlueprintGeneratedClass* DropPodBPGC = Cast<UBlueprintGeneratedClass>(DropPodClass))
		{
			bool bModifiedDropPodTemplate = false;
			if (DropPodBPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : DropPodBPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!Node)
					{
						continue;
					}
					if (UStaticMeshComponent* TemplateSMC = Cast<UStaticMeshComponent>(Node->GetActualComponentTemplate(DropPodBPGC)))
					{
						const UStaticMesh* VanillaSM = TemplateSMC->GetStaticMesh();
						const FString MeshPath = VanillaSM ? VanillaSM->GetPathName() : FString();
						const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
						if (IsValid(CrashVesselMesh)
							&& !MeshPath.StartsWith(TEXT("/FantisFactory/"))
							&& (MeshName.Equals(TEXT("DropPod"), ESearchCase::IgnoreCase)
								|| (MeshPath.Contains(TEXT("/DropPod/"), ESearchCase::IgnoreCase) && MeshName.Contains(TEXT("DropPod"), ESearchCase::IgnoreCase)))
							&& ForceReplaceStaticMesh(TemplateSMC, CrashVesselMesh, true, false))
						{
							bModifiedDropPodTemplate = true;
							++TemplatesPatched;
						}
					}
					else if (UDecalComponent* TemplateDecal = Cast<UDecalComponent>(Node->GetActualComponentTemplate(DropPodBPGC)))
					{
						TemplateDecal->SetVisibility(false);
						TemplateDecal->SetHiddenInGame(true);
						bModifiedDropPodTemplate = true;
						++TemplatesPatched;
					}
				}
			}
			if (bModifiedDropPodTemplate)
			{
				for (auto& Pair : DropPodBPGC->CookedComponentInstancingData)
				{
					Pair.Value.bHasValidCookedData = false;
				}
			}
		}
	}

	struct FDebrisBlueprintSpec
	{
		const TCHAR* ClassPath;
		const TCHAR* DisplayName;
	};
	const FDebrisBlueprintSpec kDebrisBlueprints[] = {
		{ TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_Ship.BP_Ship_C"), TEXT("Fallen Guild Hull") },
		{ TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_01.BP_DebrisActor_01_C"), TEXT("Guild Vessel Wreckage") },
		{ TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_02.BP_DebrisActor_02_C"), TEXT("Guild Vessel Wreckage") },
		{ TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_DebrisActor_03.BP_DebrisActor_03_C"), TEXT("Guild Vessel Wreckage") },
	};
	for (const FDebrisBlueprintSpec& Spec : kDebrisBlueprints)
	{
		if (UClass* DebrisClass = LoadObject<UClass>(nullptr, Spec.ClassPath))
		{
			FFantisFactoryModule::KeepAssetAlive(DebrisClass);
			if (AFGCrashSiteDebrisActor* DebrisCDO = Cast<AFGCrashSiteDebrisActor>(DebrisClass->GetDefaultObject()))
			{
				FFantisFactoryModule::KeepAssetAlive(DebrisCDO);
				DebrisCDO->mDisplayName = FText::FromString(Spec.DisplayName);
				if (UStaticMeshComponent* MeshComp = DebrisCDO->GetMeshComponent())
				{
					const UStaticMesh* VanillaSM = MeshComp->GetStaticMesh();
					const FString MeshPath = VanillaSM ? VanillaSM->GetPathName() : FString();
					const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
					if (!MeshPath.StartsWith(TEXT("/FantisFactory/"))
						&& MeshName.StartsWith(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase))
					{
						if (UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName))
						{
							if (ForceReplaceStaticMesh(MeshComp, Replacement, true, false))
							{
								++TemplatesPatched;
							}
						}
					}
				}
			}
			if (UBlueprintGeneratedClass* DebrisBPGC = Cast<UBlueprintGeneratedClass>(DebrisClass))
			{
				bool bModifiedDebrisTemplate = false;
				if (DebrisBPGC->SimpleConstructionScript)
				{
					for (USCS_Node* Node : DebrisBPGC->SimpleConstructionScript->GetAllNodes())
					{
						if (!Node)
						{
							continue;
						}
						if (UStaticMeshComponent* TemplateSMC = Cast<UStaticMeshComponent>(Node->GetActualComponentTemplate(DebrisBPGC)))
						{
							const UStaticMesh* VanillaSM = TemplateSMC->GetStaticMesh();
							const FString MeshPath = VanillaSM ? VanillaSM->GetPathName() : FString();
							const FString MeshName = VanillaSM ? VanillaSM->GetName() : FString();
							if (!MeshPath.StartsWith(TEXT("/FantisFactory/"))
								&& MeshName.StartsWith(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase))
							{
								if (UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName))
								{
									if (ForceReplaceStaticMesh(TemplateSMC, Replacement, true, false))
									{
										bModifiedDebrisTemplate = true;
										++TemplatesPatched;
									}
								}
							}
						}
						else if (UDecalComponent* TemplateDecal = Cast<UDecalComponent>(Node->GetActualComponentTemplate(DebrisBPGC)))
						{
							TemplateDecal->SetVisibility(false);
							TemplateDecal->SetHiddenInGame(true);
							bModifiedDebrisTemplate = true;
							++TemplatesPatched;
						}
					}
				}
				if (bModifiedDebrisTemplate)
				{
					for (auto& Pair : DebrisBPGC->CookedComponentInstancingData)
					{
						Pair.Value.bHasValidCookedData = false;
					}
				}
			}
		}
	}

	if (UClass* CrashDebrisClass = LoadObject<UClass>(nullptr, TEXT("/Game/FactoryGame/World/Benefit/DropPod/BP_CrashSiteDebris.BP_CrashSiteDebris_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(CrashDebrisClass);
		if (AFGCrashSiteBaseActor* CrashDebrisCDO = Cast<AFGCrashSiteBaseActor>(CrashDebrisClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(CrashDebrisCDO);
			CrashDebrisCDO->mDisplayName = FText::FromString(TEXT("Guild Vessel Wreckage"));
		}
	}

	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("FFantisVisualPatcher[DropPod]: CrashVessel=%s DebrisMeshesOk=%s TemplatesPatched=%d."),
		IsValid(CrashVesselMesh) ? TEXT("OK") : TEXT("Missing"),
		bDebrisOk ? TEXT("OK") : TEXT("Partial"),
		TemplatesPatched);

	if (IsValid(CrashVesselMesh) || GCachedWreckDebrisMeshes[0].IsValid())
	{
		for (TObjectIterator<UWorld> It; It; ++It)
		{
			UWorld* World = *It;
			if (IsValid(World) && World->IsGameWorld())
			{
				SweepWorldCrashSitesAndPickups(World);
			}
		}
	}

	return (IsRunningDedicatedServer() ? true : bArrivalVesselOk)
		&& IsValid(CrashVesselMesh)
		&& bDebrisOk;
}

#if !UE_SERVER
void FFantisVisualPatcher::OnStartingPodBeginPlay(AFGStartingPod* StartingPod)
{
	PatchStartingPodVisuals(StartingPod, 0);
}

void FFantisVisualPatcher::OnStartingPodIntroEvent(AFGStartingPod* StartingPod)
{
	PatchStartingPodVisuals(StartingPod, 0);
}
#endif

void FFantisVisualPatcher::OnDropPodBeginPlay(AFGDropPod* DropPod)
{
	if (!IsValid(DropPod))
	{
		return;
	}
	DropPod->mDisplayName = FText::FromString(TEXT("Fallen Guild Vessel"));

	if (!GCachedCrashSiteVesselMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMesh* CrashVesselMesh = GCachedCrashSiteVesselMesh.Get();
	if (IsValid(CrashVesselMesh))
	{
		TArray<UStaticMeshComponent*> StaticComponents;
		DropPod->GetComponents<UStaticMeshComponent>(StaticComponents);
		for (UStaticMeshComponent* SMC : StaticComponents)
		{
			if (!IsValid(SMC))
			{
				continue;
			}
			const UStaticMesh* VanillaSM = SMC->GetStaticMesh();
			if (!IsValid(VanillaSM))
			{
				continue;
			}
			const FString MeshPath = VanillaSM->GetPathName();
			if (MeshPath.StartsWith(TEXT("/FantisFactory/")))
			{
				continue;
			}
			const FString MeshName = VanillaSM->GetName();
			if (MeshName.Equals(TEXT("DropPod"), ESearchCase::IgnoreCase)
				|| (MeshPath.Contains(TEXT("/DropPod/"), ESearchCase::IgnoreCase) && MeshName.Contains(TEXT("DropPod"), ESearchCase::IgnoreCase)))
			{
				ForceReplaceStaticMesh(SMC, CrashVesselMesh, true, false);
			}
		}
	}
	HideDropPodDecals(DropPod);

	if (AFGCrashSiteDebris* LinkedDebris = DropPod->GetCrashSiteDebrisActor())
	{
		OnCrashSiteDebrisBeginPlay(LinkedDebris);
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		for (AFGItemPickup_Spawnable* Pickup : DropPod->mSpawnedPickups)
		{
			if (IsValid(Pickup))
			{
				OnItemPickupSpawnableBeginPlay(Pickup);
			}
		}
	}
#endif
}

void FFantisVisualPatcher::OnCrashSiteDebrisActorBeginPlay(AFGCrashSiteDebrisActor* DebrisActor)
{
	if (!IsValid(DebrisActor))
	{
		return;
	}
	const bool bIsShip = DebrisActor->GetClass()
		&& DebrisActor->GetClass()->GetName().Contains(TEXT("BP_Ship"), ESearchCase::IgnoreCase);
	DebrisActor->mDisplayName = FText::FromString(bIsShip ? TEXT("Fallen Guild Hull") : TEXT("Guild Vessel Wreckage"));
	HideDropPodDecals(DebrisActor);

	if (!GCachedWreckDebrisMeshes[0].IsValid() || !GCachedCrashSiteVesselMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}

	TArray<UStaticMeshComponent*> StaticComponents;
	DebrisActor->GetComponents<UStaticMeshComponent>(StaticComponents);
	if (UStaticMeshComponent* MeshComp = DebrisActor->GetMeshComponent())
	{
		StaticComponents.AddUnique(MeshComp);
	}
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (!IsValid(SMC))
		{
			continue;
		}
		const UStaticMesh* VanillaSM = SMC->GetStaticMesh();
		if (!IsValid(VanillaSM))
		{
			continue;
		}
		const FString MeshPath = VanillaSM->GetPathName();
		if (MeshPath.StartsWith(TEXT("/FantisFactory/")))
		{
			continue;
		}
		const FString MeshName = VanillaSM->GetName();
		if (MeshName.StartsWith(TEXT("Spaceship_Debris"), ESearchCase::IgnoreCase))
		{
			if (UStaticMesh* Replacement = SelectWreckDebrisMesh(MeshName))
			{
				ForceReplaceStaticMesh(SMC, Replacement, true, false);
			}
		}
		else if (MeshName.Equals(TEXT("DropPod"), ESearchCase::IgnoreCase)
			&& MeshPath.Contains(TEXT("/DropPod/"), ESearchCase::IgnoreCase))
		{
			if (UStaticMesh* CrashVesselMesh = GCachedCrashSiteVesselMesh.Get())
			{
				ForceReplaceStaticMesh(SMC, CrashVesselMesh, true, false);
			}
		}
	}
}

void FFantisVisualPatcher::OnCrashSiteDebrisBeginPlay(AFGCrashSiteDebris* CrashDebris)
{
	if (!IsValid(CrashDebris))
	{
		return;
	}
	if (!GCachedWreckDebrisMeshes[0].IsValid() || !GCachedCrashSiteVesselMesh.IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	CrashDebris->mDisplayName = FText::FromString(TEXT("Guild Vessel Wreckage"));
	UStaticMesh* CrashVesselMesh = GCachedCrashSiteVesselMesh.Get();

	for (const TSoftObjectPtr<AActor>& SoftActor : CrashDebris->mSavedSimulatedDebrisActors)
	{
		// Only inspect already-loaded actors; never stall World Partition streaming with LoadSynchronous()
		AActor* LoadedActor = SoftActor.Get();
		if (!IsValid(LoadedActor))
		{
			continue;
		}
		if (AFGCrashSiteDebrisActor* DebrisActor = Cast<AFGCrashSiteDebrisActor>(LoadedActor))
		{
			OnCrashSiteDebrisActorBeginPlay(DebrisActor);
		}
		else
		{
			PatchCrashSiteStaticMeshesOnActor(LoadedActor, CrashVesselMesh);
		}
	}
}

void FFantisVisualPatcher::OnItemPickupSpawnableBeginPlay(AFGItemPickup_Spawnable* Pickup)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Pickup))
	{
		return;
	}
	const TSubclassOf<UFGItemDescriptor> ItemClass = Pickup->GetPickupItemClass();
	if (!ItemClass)
	{
		return;
	}
	const UFGItemDescriptor* ItemCDO = Cast<UFGItemDescriptor>(ItemClass->GetDefaultObject());
	UStaticMesh* DesiredMesh = (ItemCDO && IsValid(ItemCDO->mConveyorMesh))
		? ItemCDO->mConveyorMesh.Get()
		: UFGItemDescriptor::GetItemMesh(ItemClass);
	if (!IsValid(DesiredMesh) || !DesiredMesh->GetPathName().StartsWith(TEXT("/FantisFactory/")))
	{
		return;
	}
	TArray<UStaticMeshComponent*> StaticComponents;
	Pickup->GetComponents<UStaticMeshComponent>(StaticComponents);
	for (UStaticMeshComponent* SMC : StaticComponents)
	{
		if (IsValid(SMC) && SMC->GetStaticMesh() != DesiredMesh)
		{
			ForceReplaceStaticMesh(SMC, DesiredMesh, true, false);
		}
	}
#else
	(void)Pickup;
#endif
}

void FFantisVisualPatcher::SweepLevelCrashSitesAndPickups(ULevel* Level, UWorld* World)
{
	if (!IsValid(Level) || !IsValid(World) || !World->IsGameWorld() || !IsInGameThread())
	{
		return;
	}
	if (!GCachedCrashSiteVesselMesh.IsValid() || !GCachedWreckDebrisMeshes[0].IsValid())
	{
		ApplyDropPodVisualCaches();
	}
	UStaticMesh* CrashVesselMesh = GCachedCrashSiteVesselMesh.Get();

	int32 PatchedPods = 0;
	int32 PatchedDebrisActors = 0;
	int32 PatchedCrashDebris = 0;
	int32 PatchedPickups = 0;
	int32 PatchedStaticMeshes = 0;

	for (AActor* Actor : Level->Actors)
	{
		if (!IsValid(Actor))
		{
			continue;
		}
		if (AFGDropPod* Pod = Cast<AFGDropPod>(Actor))
		{
			OnDropPodBeginPlay(Pod);
			++PatchedPods;
		}
		else if (AFGCrashSiteDebrisActor* DebrisActor = Cast<AFGCrashSiteDebrisActor>(Actor))
		{
			OnCrashSiteDebrisActorBeginPlay(DebrisActor);
			++PatchedDebrisActors;
		}
		else if (AFGCrashSiteDebris* CrashDebris = Cast<AFGCrashSiteDebris>(Actor))
		{
			OnCrashSiteDebrisBeginPlay(CrashDebris);
			++PatchedCrashDebris;
		}
		else
		{
#if !UE_SERVER
			if (!IsRunningDedicatedServer())
			{
				if (AFGItemPickup_Spawnable* Pickup = Cast<AFGItemPickup_Spawnable>(Actor))
				{
					OnItemPickupSpawnableBeginPlay(Pickup);
					++PatchedPickups;
					continue;
				}
			}
#endif
			PatchedStaticMeshes += PatchCrashSiteStaticMeshesOnActor(Actor, CrashVesselMesh);
		}
	}

	if (PatchedPods + PatchedDebrisActors + PatchedCrashDebris + PatchedStaticMeshes > 0)
	{
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("FFantisVisualPatcher[CrashSiteSweep]: Level='%s' Pods=%d DebrisActors=%d CrashDebris=%d StaticMeshes=%d PickupsChecked=%d."),
			*Level->GetName(),
			PatchedPods,
			PatchedDebrisActors,
			PatchedCrashDebris,
			PatchedStaticMeshes,
			PatchedPickups);
	}
}

void FFantisVisualPatcher::SweepWorldCrashSitesAndPickups(UWorld* World)
{
	if (!IsValid(World) || !World->IsGameWorld() || !IsInGameThread())
	{
		return;
	}
	for (ULevel* Level : World->GetLevels())
	{
		SweepLevelCrashSitesAndPickups(Level, World);
	}
}
void FFantisVisualPatcher::PatchElevatorSparseData(AFGBuildableElevator* Elevator)
{
	if (!IsValid(Elevator))
	{
		return;
	}
	if (!GCachedElevatorShaft1mMesh.IsValid() || !GCachedElevatorShaft4mMesh.IsValid() || !GCachedElevatorCapMesh.IsValid())
	{
		ApplyElevatorVisualOverrides();
	}

	UFGBuildableElevatorSparseData* SparseData = Elevator->GetElevatorSparseData();
	if (!IsValid(SparseData))
	{
		return;
	}

	FFantisFactoryModule::KeepAssetAlive(SparseData);
	if (GCachedElevatorShaft1mMesh.IsValid())
	{
		SparseData->mHeightSegment1m = GCachedElevatorShaft1mMesh.Get();
	}
	if (GCachedElevatorShaft4mMesh.IsValid())
	{
		SparseData->mHeightSegment4m = GCachedElevatorShaft4mMesh.Get();
	}
	if (GCachedElevatorCapMesh.IsValid())
	{
		SparseData->mTopMesh = GCachedElevatorCapMesh.Get();
		SparseData->mBottomMesh = GCachedElevatorCapMesh.Get();
	}
	if (SparseData->mElevatorCabinClass)
	{
		FFantisFactoryModule::KeepAssetAlive(SparseData->mElevatorCabinClass);
		if (AFGElevatorCabin* CabinCDO = Cast<AFGElevatorCabin>(SparseData->mElevatorCabinClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(CabinCDO);
			PatchElevatorCabinVisuals(CabinCDO);
		}
	}
}

void FFantisVisualPatcher::PatchElevatorCabinVisuals(AFGElevatorCabin* Cabin)
{
	if (!IsValid(Cabin))
	{
		return;
	}
	if (!GCachedElevatorCabinMesh.IsValid() || !GCachedElevatorConsoleMesh.IsValid())
	{
		ApplyElevatorVisualOverrides();
	}

	auto SwapCabinSMC = [Cabin](UStaticMeshComponent* SMC)
	{
		if (!IsValid(SMC))
		{
			return;
		}
		const UStaticMesh* Cur = SMC->GetStaticMesh();
		const FString MeshName = Cur ? Cur->GetName() : FString();
		UStaticMesh* NewMesh = nullptr;
		if (SMC == Cabin->mConsoleMeshComponent
			|| MeshName.Equals(TEXT("SM_ElevatorConsole_01"), ESearchCase::IgnoreCase)
			|| SMC->GetName().Contains(TEXT("Console"), ESearchCase::IgnoreCase))
		{
			NewMesh = GCachedElevatorConsoleMesh.Get();
		}
		else if (SMC == Cabin->mMeshComponent
			|| MeshName.Equals(TEXT("SM_ElevatorCabin_01"), ESearchCase::IgnoreCase)
			|| SMC->GetName().Equals(TEXT("MeshComp"), ESearchCase::IgnoreCase))
		{
			NewMesh = GCachedElevatorCabinMesh.Get();
		}
		if (IsValid(NewMesh) && Cur != NewMesh)
		{
			SMC->SetStaticMesh(NewMesh);
			if (!IsRunningDedicatedServer())
			{
				SMC->EmptyOverrideMaterials();
			}
			ConfigureColorProxy(SMC, false);
		}
	};

	if (IsValid(Cabin->mMeshComponent) && GCachedElevatorCabinMesh.IsValid())
	{
		Cabin->mMeshComponent->SetStaticMesh(GCachedElevatorCabinMesh.Get());
		if (!IsRunningDedicatedServer())
		{
			Cabin->mMeshComponent->EmptyOverrideMaterials();
		}
	}
	if (IsValid(Cabin->mConsoleMeshComponent) && GCachedElevatorConsoleMesh.IsValid())
	{
		Cabin->mConsoleMeshComponent->SetStaticMesh(GCachedElevatorConsoleMesh.Get());
		if (!IsRunningDedicatedServer())
		{
			Cabin->mConsoleMeshComponent->EmptyOverrideMaterials();
		}
	}

	TArray<UStaticMeshComponent*> SMCs;
	Cabin->GetComponents<UStaticMeshComponent>(SMCs);
	for (UStaticMeshComponent* SMC : SMCs)
	{
		SwapCabinSMC(SMC);
	}

	if (Cabin->IsTemplate())
	{
		UClass* CabinClass = Cabin->GetClass();
		UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(CabinClass, [&](const UBlueprintGeneratedClass* ConstBPGC) -> bool
		{
			UBlueprintGeneratedClass* BPGC = const_cast<UBlueprintGeneratedClass*>(ConstBPGC);
			if (!IsValid(BPGC))
			{
				return true;
			}
			if (BPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (IsValid(Node))
					{
						if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
						{
							SwapCabinSMC(SMC);
						}
						Node->CookedComponentInstancingData.bHasValidCookedData = false;
					}
				}
			}
			if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(It->ComponentTemplate))
					{
						SwapCabinSMC(SMC);
					}
					It->CookedComponentInstancingData.bHasValidCookedData = false;
				}
			}
			for (auto& Pair : BPGC->CookedComponentInstancingData)
			{
				Pair.Value.bHasValidCookedData = false;
			}
			return true;
		});
	}
}

void FFantisVisualPatcher::OnElevatorCabinBeginPlay(AFGElevatorCabin* Cabin)
{
	PatchElevatorCabinVisuals(Cabin);
}

bool FFantisVisualPatcher::ApplyElevatorVisualOverrides()
{
	auto LoadKeepMesh = [](const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache) -> UStaticMesh*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load elevator mesh '%s'."), AssetPath);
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
		OutCache = Loaded;
		return Loaded;
	};

	UStaticMesh* Shaft1m = LoadKeepMesh(TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Shaft1m.SM_FF_Elevator_Shaft1m"), GCachedElevatorShaft1mMesh);
	UStaticMesh* Shaft4m = LoadKeepMesh(TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Shaft4m.SM_FF_Elevator_Shaft4m"), GCachedElevatorShaft4mMesh);
	UStaticMesh* Cap = LoadKeepMesh(TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Cap.SM_FF_Elevator_Cap"), GCachedElevatorCapMesh);
	UStaticMesh* CabinMesh = LoadKeepMesh(TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Cabin.SM_FF_Elevator_Cabin"), GCachedElevatorCabinMesh);
	UStaticMesh* ConsoleMesh = LoadKeepMesh(TEXT("/FantisFactory/Shop/Meshes/SM_FF_Elevator_Console.SM_FF_Elevator_Console"), GCachedElevatorConsoleMesh);

	if (!Shaft1m || !Shaft4m || !Cap || !CabinMesh || !ConsoleMesh)
	{
		return false;
	}

	bool bAnyPatched = false;
	if (UClass* ElevatorClass = LoadClass<UObject>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Build_Elevator.Build_Elevator_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(ElevatorClass);
		if (AFGBuildableElevator* ElevatorCDO = Cast<AFGBuildableElevator>(ElevatorClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(ElevatorCDO);
			PatchElevatorSparseData(ElevatorCDO);
			bAnyPatched = true;
		}
	}

	if (UClass* CabinClass = LoadClass<UObject>(nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/BP_ElevatorCabin.BP_ElevatorCabin_C")))
	{
		FFantisFactoryModule::KeepAssetAlive(CabinClass);
		if (AFGElevatorCabin* CabinCDO = Cast<AFGElevatorCabin>(CabinClass->GetDefaultObject()))
		{
			FFantisFactoryModule::KeepAssetAlive(CabinCDO);
			PatchElevatorCabinVisuals(CabinCDO);
			bAnyPatched = true;
		}
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ApplyDescriptorIconsByPath(
			TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/Desc_Elevator.Desc_Elevator_C"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkElevator_256.T_Icon_ClockworkElevator_256"),
			TEXT("/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkElevator_512.T_Icon_ClockworkElevator_512"),
			TEXT("Shop_ClockworkElevator"));
	}
#endif

	return bAnyPatched;
}

#if !UE_SERVER
bool FFantisVisualPatcher::ApplyFluidVisualCaches()
{
	auto LoadKeepMesh = [](const TCHAR* AssetPath, TWeakObjectPtr<UStaticMesh>& OutCache) -> UStaticMesh*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UStaticMesh* Loaded = LoadObject<UStaticMesh>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load fluid mesh '%s'."), AssetPath);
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

	auto LoadKeepMat = [](const TCHAR* AssetPath, TWeakObjectPtr<UMaterialInterface>& OutCache) -> UMaterialInterface*
	{
		if (OutCache.IsValid())
		{
			return OutCache.Get();
		}
		UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, AssetPath);
		if (!IsValid(Loaded))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher: Failed to load fluid material '%s'."), AssetPath);
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		OutCache = Loaded;
		return Loaded;
	};

	UStaticMesh* GrandGlass = LoadKeepMesh(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_GrandGlassCistern_Glass.SM_FF_GrandGlassCistern_Glass"),
		GCachedGrandGlassCisternGlassMesh);
	UStaticMesh* StoneGlass = LoadKeepMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_StoneCistern_Glass.SM_FF_StoneCistern_Glass"),
		GCachedStoneCisternGlassMesh);
	UStaticMesh* LiquidBody = LoadKeepMesh(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_CisternLiquidBody.SM_FF_CisternLiquidBody"),
		GCachedCisternLiquidBodyMesh);
	UStaticMesh* WaveSurface = LoadKeepMesh(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_CisternWaveSurface.SM_FF_CisternWaveSurface"),
		GCachedCisternWaveSurfaceMesh);
	UStaticMesh* GasLayer = LoadKeepMesh(
		TEXT("/FantisFactory/Tier05/Meshes/SM_FF_CisternGasLayer.SM_FF_CisternGasLayer"),
		GCachedCisternGasLayerMesh);
	UStaticMesh* PipeFluid = LoadKeepMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_PipeSightFluid.SM_FF_PipeSightFluid"),
		GCachedPipeSightFluidMesh);
	UStaticMesh* PipeGlass = LoadKeepMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_PipeSightGlass.SM_FF_PipeSightGlass"),
		GCachedPipeSightGlassMesh);
	UStaticMesh* PipePulseRing = LoadKeepMesh(
		TEXT("/FantisFactory/Tier03/Meshes/SM_FF_PipeSightPulseRing.SM_FF_PipeSightPulseRing"),
		GCachedPipeSightPulseRingMesh);

	UMaterialInterface* GlassMat = LoadKeepMat(
		TEXT("/FantisFactory/Materials/M_FF_ClearCisternGlass.M_FF_ClearCisternGlass"),
		GCachedClearCisternGlassMat);
	UMaterialInterface* LiquidMat = LoadKeepMat(
		TEXT("/FantisFactory/Materials/M_FF_CisternLiquid.M_FF_CisternLiquid"),
		GCachedCisternLiquidMat);
	UMaterialInterface* GasMat = LoadKeepMat(
		TEXT("/FantisFactory/Materials/M_FF_CisternGas.M_FF_CisternGas"),
		GCachedCisternGasMat);

	return GrandGlass && StoneGlass && LiquidBody && WaveSurface && GasLayer && PipeFluid && PipeGlass && PipePulseRing
		&& GlassMat && LiquidMat && GasMat;
}

static UStaticMeshComponent* SpawnFluidLayerComp(
	AActor* Owner,
	USceneComponent* RootComp,
	const FName CompTag,
	UStaticMesh* MeshAsset,
	UMaterialInterface* BaseMat,
	int32 TranslucentSortPriority,
	bool bCreateDynamicMID,
	UMaterialInstanceDynamic*& OutMID)
{
	OutMID = nullptr;
	if (!IsValid(Owner) || !IsValid(RootComp) || !IsValid(MeshAsset))
	{
		return nullptr;
	}

	UStaticMeshComponent* Comp = nullptr;
	TArray<UStaticMeshComponent*> Existing;
	Owner->GetComponents<UStaticMeshComponent>(Existing);
	for (UStaticMeshComponent* Candidate : Existing)
	{
		if (IsValid(Candidate) && Candidate->ComponentTags.Contains(CompTag))
		{
			Comp = Candidate;
			break;
		}
	}

	if (!IsValid(Comp))
	{
		const FName CompName = MakeUniqueObjectName(Owner, UStaticMeshComponent::StaticClass(), CompTag);
		Comp = NewObject<UStaticMeshComponent>(Owner, CompName, RF_Transient);
		if (!IsValid(Comp))
		{
			return nullptr;
		}
		Comp->ComponentTags.AddUnique(CompTag);
		Comp->SetupAttachment(RootComp);
		Comp->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
		Comp->SetRelativeScale3D(FVector::OneVector);
		Comp->RegisterComponent();
	}

	if (Comp->GetStaticMesh() != MeshAsset)
	{
		Comp->SetStaticMesh(MeshAsset);
	}
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCastShadow(false);
	Comp->bCastStaticShadow = false;
	Comp->bRenderInMainPass = true;
	Comp->SetTranslucentSortPriority(TranslucentSortPriority);

	if (IsValid(BaseMat))
	{
		if (bCreateDynamicMID)
		{
			UMaterialInstanceDynamic* DynMat = Cast<UMaterialInstanceDynamic>(Comp->GetMaterial(0));
			if (!IsValid(DynMat) || DynMat->Parent != BaseMat)
			{
				DynMat = Comp->CreateAndSetMaterialInstanceDynamicFromMaterial(0, BaseMat);
			}
			OutMID = DynMat;
		}
		else
		{
			Comp->SetMaterial(0, BaseMat);
		}
	}
	return Comp;
}

bool FFantisVisualPatcher::ReadReservoirIndicatorData(const AFGBuildablePipeReservoir* Reservoir, float& OutContentPct, float& OutFlowPct)
{
	if (!IsValid(Reservoir))
	{
		OutContentPct = 0.0f;
		OutFlowPct = 0.0f;
		return false;
	}
	OutContentPct = Reservoir->mIndicatorData.GetContentPct();
	OutFlowPct = Reservoir->mIndicatorData.GetFlowFillPct() + Reservoir->mIndicatorData.GetFlowDrainPct();
	return Reservoir->mPipeConnections.Num() > 0 && IsValid(Reservoir->mPipeConnections[0]);
}

void FFantisVisualPatcher::AttachFluidVisualsIfApplicable(AFGBuildable* Buildable, const FName OverrideId)
{
	if (!IsValid(Buildable) || Buildable->IsTemplate() || IsRunningDedicatedServer())
	{
		return;
	}

	static const FName kGrandCisternId(TEXT("Stage5_GrandGlassCistern"));
	static const FName kStoneCisternId(TEXT("Stage3_StoneCistern"));
	static const FName kPipeSightId(TEXT("Stage3_PipeSightRing"));

	const bool bIsReservoir = (OverrideId == kGrandCisternId || OverrideId == kStoneCisternId);
	const bool bIsPipeSight = (OverrideId == kPipeSightId);
	if (!bIsReservoir && !bIsPipeSight)
	{
		return;
	}

	if (!GbAppliedFluidVisualCaches)
	{
		GbAppliedFluidVisualCaches = ApplyFluidVisualCaches();
	}

	USceneComponent* RootComp = Buildable->GetRootComponent();
	if (!IsValid(RootComp))
	{
		return;
	}

	if (bIsReservoir)
	{
		AFGBuildablePipeReservoir* Reservoir = Cast<AFGBuildablePipeReservoir>(Buildable);
		if (!IsValid(Reservoir))
		{
			return;
		}
		const bool bIsGrand = (OverrideId == kGrandCisternId);
		UStaticMesh* GlassMesh = bIsGrand ? GCachedGrandGlassCisternGlassMesh.Get() : GCachedStoneCisternGlassMesh.Get();
		if (!IsValid(GlassMesh) || !GCachedCisternLiquidBodyMesh.IsValid() || !GCachedCisternWaveSurfaceMesh.IsValid() || !GCachedCisternGasLayerMesh.IsValid())
		{
			return;
		}

		FFantisReservoirFluidVisual* EntryPtr = nullptr;
		for (FFantisReservoirFluidVisual& ExistingEntry : GReservoirFluidVisuals)
		{
			if (ExistingEntry.Reservoir.Get() == Reservoir)
			{
				EntryPtr = &ExistingEntry;
				break;
			}
		}
		if (!EntryPtr)
		{
			EntryPtr = &GReservoirFluidVisuals.AddDefaulted_GetRef();
		}

		EntryPtr->Reservoir = Reservoir;
		EntryPtr->BaseZCm = bIsGrand ? 286.0f : 318.0f;
		EntryPtr->MaxHeightCm = bIsGrand ? 674.0f : 308.0f;
		EntryPtr->RadiusScale = bIsGrand ? 4.78f : 2.32f;
		EntryPtr->MaxWaveAmpCm = bIsGrand ? 7.5f : 4.5f;
		EntryPtr->bNeedsInitialSync = true;

		UMaterialInstanceDynamic* UnusedMID = nullptr;
		SpawnFluidLayerComp(
			Reservoir,
			RootComp,
			FName(TEXT("FF_Cistern_Glass")),
			GlassMesh,
			GCachedClearCisternGlassMat.Get(),
			2,
			false,
			UnusedMID);

		UMaterialInstanceDynamic* BodyMID = nullptr;
		UStaticMeshComponent* BodyComp = SpawnFluidLayerComp(
			Reservoir,
			RootComp,
			FName(TEXT("FF_Cistern_LiquidBody")),
			GCachedCisternLiquidBodyMesh.Get(),
			GCachedCisternLiquidMat.Get(),
			0,
			true,
			BodyMID);
		EntryPtr->LiquidBodyComp = BodyComp;
		EntryPtr->LiquidBodyMID = BodyMID;
		if (IsValid(BodyComp))
		{
			BodyComp->SetVisibility(false, false);
		}

		UMaterialInstanceDynamic* WaveMID = nullptr;
		UStaticMeshComponent* WaveComp = SpawnFluidLayerComp(
			Reservoir,
			RootComp,
			FName(TEXT("FF_Cistern_WaveSurface")),
			GCachedCisternWaveSurfaceMesh.Get(),
			GCachedCisternLiquidMat.Get(),
			1,
			true,
			WaveMID);
		EntryPtr->WaveSurfaceComp = WaveComp;
		EntryPtr->WaveSurfaceMID = WaveMID;
		if (IsValid(WaveComp))
		{
			WaveComp->SetVisibility(false, false);
		}

		EntryPtr->GasLayerComps.SetNum(4);
		EntryPtr->GasLayerMIDs.SetNum(4);
		for (int32 i = 0; i < 4; ++i)
		{
			const FName GasTag(*FString::Printf(TEXT("FF_Cistern_GasLayer_%d"), i));
			UMaterialInstanceDynamic* GasMID = nullptr;
			UStaticMeshComponent* GasComp = SpawnFluidLayerComp(
				Reservoir,
				RootComp,
				GasTag,
				GCachedCisternGasLayerMesh.Get(),
				GCachedCisternGasMat.Get(),
				1,
				true,
				GasMID);
			EntryPtr->GasLayerComps[i] = GasComp;
			EntryPtr->GasLayerMIDs[i] = GasMID;
			if (IsValid(GasComp))
			{
				GasComp->SetVisibility(false, false);
			}
		}
		EnsureVisualAnimTickerStarted();
	}
	else if (bIsPipeSight)
	{
		AFGBuildablePipelineFlowIndicator* FlowInd = Cast<AFGBuildablePipelineFlowIndicator>(Buildable);
		if (!IsValid(FlowInd) || !GCachedPipeSightFluidMesh.IsValid() || !GCachedPipeSightGlassMesh.IsValid() || !GCachedPipeSightPulseRingMesh.IsValid())
		{
			return;
		}

		FFantisFlowIndicatorVisual* EntryPtr = nullptr;
		for (FFantisFlowIndicatorVisual& ExistingEntry : GFlowIndicatorVisuals)
		{
			if (ExistingEntry.FlowInd.Get() == FlowInd)
			{
				EntryPtr = &ExistingEntry;
				break;
			}
		}
		if (!EntryPtr)
		{
			EntryPtr = &GFlowIndicatorVisuals.AddDefaulted_GetRef();
		}

		EntryPtr->FlowInd = FlowInd;
		EntryPtr->bNeedsInitialSync = true;

		UMaterialInstanceDynamic* FluidMID = nullptr;
		UStaticMeshComponent* FluidComp = SpawnFluidLayerComp(
			FlowInd,
			RootComp,
			FName(TEXT("FF_PipeSight_Fluid")),
			GCachedPipeSightFluidMesh.Get(),
			GCachedCisternLiquidMat.Get(),
			0,
			true,
			FluidMID);
		EntryPtr->FluidComp = FluidComp;
		EntryPtr->FluidMID = FluidMID;
		if (IsValid(FluidComp))
		{
			FluidComp->SetVisibility(false, false);
		}

		UMaterialInstanceDynamic* UnusedMID = nullptr;
		SpawnFluidLayerComp(
			FlowInd,
			RootComp,
			FName(TEXT("FF_PipeSight_Glass")),
			GCachedPipeSightGlassMesh.Get(),
			GCachedClearCisternGlassMat.Get(),
			2,
			false,
			UnusedMID);

		static constexpr float kRingInitX[3] = { -75.0f, 0.0f, 75.0f };
		for (int32 i = 0; i < 3; ++i)
		{
			const FName RingTag(*FString::Printf(TEXT("FF_PipeSight_Ring_%d"), i));
			UMaterialInstanceDynamic* UnusedRingMID = nullptr;
			UStaticMeshComponent* RingComp = SpawnFluidLayerComp(
				FlowInd,
				RootComp,
				RingTag,
				GCachedPipeSightPulseRingMesh.Get(),
				nullptr,
				0,
				false,
				UnusedRingMID);
			EntryPtr->PulseRingComps[i] = RingComp;
			if (IsValid(RingComp))
			{
				RingComp->SetRelativeLocation(FVector(kRingInitX[i], 0.0f, 0.0f));
				RingComp->SetRelativeScale3D(FVector(1.0f, 1.0f, 1.0f));
			}
		}
		EnsureVisualAnimTickerStarted();
	}
}
#else
bool FFantisVisualPatcher::ApplyMaterialSetOverride(const TCHAR*, TArrayView<const TCHAR* const>, TArrayView<const TCHAR* const>, TFunctionRef<bool(const FString&)>, const TCHAR*, int32&, int32&, bool) { return false; }
bool FFantisVisualPatcher::ApplyCustomizerArchitecturalMaterialOverrides() { return false; }
bool FFantisVisualPatcher::ApplyRoofVanillaMeshFallbackMaterials() { return false; }
bool FFantisVisualPatcher::ApplyProductionIndicatorGlobalOverride() { return false; }
int32 FFantisVisualPatcher::PatchTradingPostHologramClass(UStaticMesh*) { return 0; }
void FFantisVisualPatcher::OnTradingPostHologramBeginPlay(AFGTradingPostHologram*) {}
void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent*, const FFantisResolvedOverride&) {}
bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::ApplyDescriptorIconsByPath(const FString&, const FString&, const FString&, const FString&) { return false; }
void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory*, bool) {}
bool FFantisVisualPatcher::ApplyEquipmentVisualCaches() { return false; }
bool FFantisVisualPatcher::EnsureObjectScannerReskinMaterials() { return false; }
bool FFantisVisualPatcher::EnsurePioneerGloveReskinMaterials() { return false; }
bool FFantisVisualPatcher::EnsureHoverGrip1PMaterial() { return false; }
bool FFantisVisualPatcher::EnsureArcaneArquebusMaterials() { return false; }
void FFantisVisualPatcher::PatchPioneerHandsVisuals(AFGCharacterPlayer*) {}
void FFantisVisualPatcher::PatchHoverPack1PVisuals(AFGHoverPack*) {}
void FFantisVisualPatcher::PatchBoomBoxPlayerVisuals(AFGBoomBoxPlayer*) {}
void FFantisVisualPatcher::SyncSingleBoomBoxPlayer(AFGBoomBoxPlayer*) {}
void FFantisVisualPatcher::SyncSingleNobeliskWeapon(AFGWeapon*) {}
void FFantisVisualPatcher::NotifyGrimoireDetonateFlash(AActor*) {}
void FFantisVisualPatcher::ApplyNobeliskProjectileOverrides() {}
void FFantisVisualPatcher::PatchNobeliskProjectileActor(AFGProjectile*) {}
void FFantisVisualPatcher::OnNobeliskProjectileExploded(AFGProjectile*) {}
bool FFantisVisualPatcher::ApplyVehicleVisualCaches() { return false; }
bool FFantisVisualPatcher::ApplyFluidVisualCaches() { return false; }
void FFantisVisualPatcher::AttachFluidVisualsIfApplicable(AFGBuildable*, FName) {}
bool FFantisVisualPatcher::ReadReservoirIndicatorData(const AFGBuildablePipeReservoir*, float& OutContentPct, float& OutFlowPct)
{
	OutContentPct = 0.0f;
	OutFlowPct = 0.0f;
	return false;
}
void FFantisVisualPatcher::PatchProjectAssemblyVisuals(AFGProjectAssembly*) {}
void FFantisVisualPatcher::RefreshSkyRunicCircles(UWorld*, const UFGGamePhase*) {}
void FFantisVisualPatcher::TriggerSkyRuneImpactSurge(UWorld*, float) {}
void FFantisVisualPatcher::TriggerSpireBifrostSequence(AFGBuildableSpaceElevator*, float, bool, float) {}
void FFantisVisualPatcher::OnSpaceElevatorBuildFinished(AFGBuildableSpaceElevator*) {}
void FFantisVisualPatcher::StartPhase5GrandFinale(UWorld*, float, bool) {}
void FFantisVisualPatcher::StopPhase5GrandFinale() {}
void FFantisVisualPatcher::PatchBuildGunVisuals(AFGBuildGun*, bool) {}
void FFantisVisualPatcher::PatchWardingRodVisuals(AFGEquipmentStunSpear*, bool) {}
void FFantisVisualPatcher::PatchObjectScannerVisuals(AFGObjectScanner*, bool) {}
void FFantisVisualPatcher::PatchResourceScannerVisuals(AFGResourceScanner*) {}
void FFantisVisualPatcher::PatchMamEquipmentVisuals(AFGEquipment*, bool) {}
void FFantisVisualPatcher::PatchMamEquipmentChildVisuals(AFGEquipmentChild*, bool) {}
void FFantisVisualPatcher::OnPortableMinerBeginPlay(AFGPortableMiner*) {}
void FFantisVisualPatcher::PatchHandheldPortableMiner(AFGPortableMinerDispenser*, bool) {}
void FFantisVisualPatcher::OnWheeledVehicleBeginPlay(AFGWheeledVehicle*) {}
void FFantisVisualPatcher::OnWheeledVehicleProxyBeginPlay(AFGWheeledVehicleProxyActor*) {}
void FFantisVisualPatcher::OnWheeledVehicleHologramBeginPlay(AFGWheeledVehicleHologram*) {}
void FFantisVisualPatcher::OnRailroadVehicleBeginPlay(AFGRailroadVehicle*) {}
void FFantisVisualPatcher::OnRailroadVehicleHologramBeginPlay(AFGRailroadVehicleHologram*) {}
void FFantisVisualPatcher::OnDroneVehicleBeginPlay(AFGDroneVehicle*) {}
void FFantisVisualPatcher::OnDroneHologramBeginPlay(AFGBuildableDroneHologram*) {}
void FFantisVisualPatcher::OnStartingPodBeginPlay(AFGStartingPod*) {}
void FFantisVisualPatcher::OnStartingPodIntroEvent(AFGStartingPod*) {}
void FFantisVisualPatcher::PatchStartingPodVisuals(AFGStartingPod*, int32) {}
void FFantisVisualPatcher::PatchStartingPodCrates(AFGStartingPod*) {}
void FFantisVisualPatcher::PatchStartingPodBuildGun(AFGStartingPod*) {}
void FFantisVisualPatcher::OnMantaBeginPlay(AFGManta*) {}
bool FFantisVisualPatcher::TriggerNearestSkyDragonFireBreath(UWorld*, bool) { return false; }
void FFantisVisualPatcher::SetTemporalLeechFieldEnabled(bool) {}
bool FFantisVisualPatcher::IsTemporalLeechFieldEnabled() { return false; }
#endif
