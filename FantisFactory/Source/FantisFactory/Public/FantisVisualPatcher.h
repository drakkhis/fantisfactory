#pragma once

#include "CoreMinimal.h"

class AFGBuildable;
class AFGBuildableFactory;
class UClass;
class UStaticMeshComponent;
struct FFantisResolvedOverride;

/**
 * Data-driven visual override descriptor mapping a vanilla Satisfactory buildable
 * and/or item descriptor to custom FantisFactory meshes and icons.
 */
struct FFantisVisualOverride
{
	FName Id;
	FString TargetBuildableClassPath;
	FString TargetDescriptorClassPath;
	FString PrimaryVanillaMeshName;
	TArray<FString> HideVanillaMeshNames;
	FString ReplacementStaticMeshPath;
	FString ReplacementSmallIconPath;
	FString ReplacementBigIconPath;
	bool bBlockVanillaColoring = true;
	bool bPatchConveyorBeltSplineMesh = false;
	TArray<FString> ReplacementPoleVariationMeshPaths;
	FString HiddenVfxProxyMeshPath;
	bool bSuppressDecoratorFogPlanes = false;
	bool bOverrideProductionIndicatorTransform = false;
	FVector ProductionIndicatorRelativeLocation = FVector::ZeroVector;
	FRotator ProductionIndicatorRelativeRotation = FRotator::ZeroRotator;
	bool bRelocateChimneyVfx = false;
	FVector ChimneyVfxVatLocalLocation = FVector::ZeroVector;
	FVector ChimneyVfxActorLocation = FVector::ZeroVector;
	bool bDisableVatVfx = false;
};

/**
 * Applies non-destructive visual, material, and icon overrides to vanilla
 * Satisfactory CDOs, Blueprint SCS/ICH templates, AbstractInstances, and live
 * spawned buildables without altering recipes, sockets, or clearances.
 */
class FANTISFACTORY_API FFantisVisualPatcher
{
public:
	static const TArray<FFantisVisualOverride>& GetOverrides();

	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllVisualOverrides();

private:
	static bool ApplySingleOverride(const FFantisVisualOverride& Override);
	static bool ApplyFoundationMaterialOverrides();
	static bool PatchStaticMeshComponent(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved);
	static int32 PatchBlueprintHierarchy(UClass* BuildableClass, const FFantisResolvedOverride& Resolved);
	static int32 PatchLightweightInstances(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved);
	static int32 PatchDecoratorFogPlanes(AFGBuildable* BuildableCDO, const FFantisResolvedOverride& Resolved);
	static void RelocateVatVfxNotifies(UStaticMeshComponent* SMC, const FFantisResolvedOverride& Resolved);
	static bool PatchDescriptorIcons(const FFantisVisualOverride& Override);
	static bool ApplyDescriptorIconsByPath(const FString& DescPath, const FString& SmallIconPath, const FString& BigIconPath, const FString& ContextLabel);
	static void OnBuildableBeginPlay(AFGBuildable* Buildable);
	static void OnFactoryProductionEffectsStarted(AFGBuildableFactory* Factory, bool bDidStartProducing);
};
