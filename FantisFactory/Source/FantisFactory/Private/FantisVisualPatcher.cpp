#include "FantisVisualPatcher.h"

#include "FantisFactoryModule.h"

#if !UE_SERVER
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildableConveyorBelt.h"
#include "Buildables/FGBuildableFactory.h"
#include "Buildables/FGBuildablePole.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/InheritableComponentHandler.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "FGBackgroundThread.h"
#include "FGColoredInstanceMeshProxy.h"
#include "FGDecorationTemplate.h"
#include "FGProductionIndicatorInstanceComponent.h"
#include "FGVertexAnimatedMeshComponent.h"
#include "InstanceData.h"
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
};

namespace
{
bool ShouldHideMeshName(const FString& MeshName, const FFantisResolvedOverride& Resolved)
{
	for (const FString& HideName : Resolved.HideVanillaMeshNames)
	{
		if (MeshName.Equals(HideName, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

#if !UE_SERVER
TSet<FName> GAppliedOverrideIds;
TMap<TWeakObjectPtr<UClass>, FFantisResolvedOverride> GRuntimeOverridesByClass;
FDelegateHandle GBuildableBeginPlayHandle;
FDelegateHandle GStartProductionEffectsHandle;
bool GbHooksInstalled = false;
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
	GbHooksInstalled = true;
	UE_LOG(LogFantisFactory, Log, TEXT("FFantisVisualPatcher: Runtime buildable & VFX visual hooks installed."));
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
	}
	GbHooksInstalled = false;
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

	if (!Override.HiddenVfxProxyMeshPath.IsEmpty())
	{
		if (UStaticMesh* ProxyMesh = LoadObject<UStaticMesh>(nullptr, *Override.HiddenVfxProxyMeshPath))
		{
			FFantisFactoryModule::KeepAssetAlive(ProxyMesh);
			for (const FStaticMaterial& MatSlot : ProxyMesh->GetStaticMaterials())
			{
				FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
			}
			Resolved.HiddenVfxProxyMesh = ProxyMesh;
		}
		else
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load HiddenVfxProxyMesh '%s'."),
				*Override.Id.ToString(), *Override.HiddenVfxProxyMeshPath);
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
					if (UStaticMesh* PoleMesh = LoadObject<UStaticMesh>(nullptr, *Override.ReplacementPoleVariationMeshPaths[Idx]))
					{
						FFantisFactoryModule::KeepAssetAlive(PoleMesh);
						for (const FStaticMaterial& MatSlot : PoleMesh->GetStaticMaterials())
						{
							FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
						}
						PoleCDO->mPoleVariations[Idx].StaticMesh = PoleMesh;
						++PatchedComponents;
					}
				}
			}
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

	const FString MeshName = CurrentMesh ? CurrentMesh->GetName() : FString();
	if (!MeshName.IsEmpty() && MeshName.Equals(Resolved.PrimaryVanillaMeshName, ESearchCase::IgnoreCase))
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
		const bool bChanged = (CurrentMesh != TargetProxyMesh);
		SMC->SetStaticMesh(TargetProxyMesh);
		SMC->EmptyOverrideMaterials();
		SMC->SetVisibility(false, true);
		SMC->SetHiddenInGame(true, true);
		SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (!Resolved.bRelocateChimneyVfx)
		{
			SMC->bAutoActivate = false;
			SMC->SetActive(false);
		}
		if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(SMC))
		{
			Proxy->mBlockInstancing = true;
			Proxy->mBlockBuildableCustomizationUpdates = true;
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

	return false;
}

int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass* BuildableClass, const FFantisResolvedOverride& Resolved)
{
	int32 PatchedCount = 0;
	UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(BuildableClass);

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
				if (UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Sub))
				{
					if (PatchStaticMeshComponent(SMC, Resolved))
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
				if (MostDerivedBPGC)
				{
					if (UStaticMeshComponent* ActualSMC = Cast<UStaticMeshComponent>(Node->GetActualComponentTemplate(MostDerivedBPGC)))
					{
						if (PatchStaticMeshComponent(ActualSMC, Resolved))
						{
							++PatchedCount;
							bNodePatched = true;
						}
					}
				}
				if (UStaticMeshComponent* DirectSMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
				{
					if (PatchStaticMeshComponent(DirectSMC, Resolved))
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

		// 3. InheritableComponentHandler overrides & cooked instancing cache
		if (UInheritableComponentHandler* ICH = BPGC->GetInheritableComponentHandler(false))
		{
			for (auto It = ICH->CreateRecordIterator(); It; ++It)
			{
				if (UStaticMeshComponent* RecSMC = Cast<UStaticMeshComponent>(It->ComponentTemplate))
				{
					if (PatchStaticMeshComponent(RecSMC, Resolved))
					{
						++PatchedCount;
						It->CookedComponentInstancingData.bHasValidCookedData = false;
						bClearedCookedData = true;
					}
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
		else if (ShouldHideMeshName(MeshName, Resolved))
		{
			InstancesPtr->RemoveAt(i);
			++PatchedCount;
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
	if (!Resolved.bRelocateChimneyVfx || !IsValid(SMC))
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
					StaticVfx->LocalTransform.SetLocation(Resolved.ChimneyVfxVatLocalLocation);
					StaticVfx->LocalTransform.SetRotation(FQuat::Identity);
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

	static const TCHAR* ParticlePropNames[] = { TEXT("mBurnerParticle"), TEXT("mHeatParticle") };
	for (const TCHAR* PropName : ParticlePropNames)
	{
		if (FObjectProperty* ObjProp = FindFProperty<FObjectProperty>(Factory->GetClass(), PropName))
		{
			if (USceneComponent* Comp = Cast<USceneComponent>(ObjProp->GetObjectPropertyValue_InContainer(Factory)))
			{
				Comp->SetWorldLocationAndRotation(ChimneyWorldLoc, ChimneyWorldRot, false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
	}
}

bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride& Override)
{
	if (Override.TargetDescriptorClassPath.IsEmpty())
	{
		return false;
	}

	UClass* DescClass = LoadClass<UObject>(nullptr, *Override.TargetDescriptorClassPath);
	UFGItemDescriptor* DescCDO = DescClass ? Cast<UFGItemDescriptor>(DescClass->GetDefaultObject()) : nullptr;
	if (!IsValid(DescCDO))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FFantisVisualPatcher[%s]: Failed to load Descriptor CDO '%s'."),
			*Override.Id.ToString(), *Override.TargetDescriptorClassPath);
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(DescClass);
	FFantisFactoryModule::KeepAssetAlive(DescCDO);

	bool bModified = false;
	if (!Override.ReplacementSmallIconPath.IsEmpty())
	{
		if (UTexture2D* SmallIcon = LoadObject<UTexture2D>(nullptr, *Override.ReplacementSmallIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(SmallIcon);
			DescCDO->mSmallIcon = SmallIcon;
			bModified = true;
		}
	}

	if (!Override.ReplacementBigIconPath.IsEmpty())
	{
		if (UTexture2D* BigIcon = LoadObject<UTexture2D>(nullptr, *Override.ReplacementBigIconPath))
		{
			FFantisFactoryModule::KeepAssetAlive(BigIcon);
			DescCDO->mPersistentBigIcon = BigIcon;
			bModified = true;
		}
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

	TArray<UStaticMeshComponent*> MeshComponents;
	Buildable->GetComponents<UStaticMeshComponent>(MeshComponents);
	for (UStaticMeshComponent* SMC : MeshComponents)
	{
		PatchStaticMeshComponent(SMC, *Resolved);
	}

	if (AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Buildable))
	{
		OnFactoryProductionEffectsStarted(Factory, false);
	}
}
#else
bool FFantisVisualPatcher::ApplySingleOverride(const FFantisVisualOverride&) { return false; }
bool FFantisVisualPatcher::PatchStaticMeshComponent(UStaticMeshComponent*, const FFantisResolvedOverride&) { return false; }
int32 FFantisVisualPatcher::PatchBlueprintHierarchy(UClass*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchLightweightInstances(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
int32 FFantisVisualPatcher::PatchDecoratorFogPlanes(AFGBuildable*, const FFantisResolvedOverride&) { return 0; }
void FFantisVisualPatcher::RelocateVatVfxNotifies(UStaticMeshComponent*, const FFantisResolvedOverride&) {}
bool FFantisVisualPatcher::PatchDescriptorIcons(const FFantisVisualOverride&) { return false; }
void FFantisVisualPatcher::OnBuildableBeginPlay(AFGBuildable*) {}
void FFantisVisualPatcher::OnFactoryProductionEffectsStarted(AFGBuildableFactory*, bool) {}
#endif
