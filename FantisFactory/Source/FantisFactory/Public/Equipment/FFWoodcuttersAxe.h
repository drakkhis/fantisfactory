#pragma once

#include "CoreMinimal.h"
#include "Equipment/FGChainsaw.h"
#include "FFWoodcuttersAxe.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UStaticMeshComponent;

#if !UE_SERVER
class SFFWoodcuttersAxeHUD;
class ULocalPlayer;
#endif

/**
 * Tier 0 frontier woodcutter's axe built on AFGChainsaw tree/foliage harvesting
 * without fuel requirements or spin-up delay.
 */
UCLASS()
class FANTISFACTORY_API AFFWoodcuttersAxe : public AFGChainsaw
{
	GENERATED_BODY()

public:
	AFFWoodcuttersAxe();

	// Begin AActor interface
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float dt) override;
	// End AActor interface

	// Begin AFGEquipment / AFGChainsaw interface
	virtual void Equip(class AFGCharacterPlayer* character) override;
	virtual void UnEquip() override;
	virtual void DisableEquipment() override;
	virtual void AddEquipmentActionBindings() override;
	virtual void LoadFromItemState_Implementation(const FFGDynamicStruct& itemState) override;
	virtual void WasEquipped_Implementation() override;
	virtual void SetEquipmentVisibility_Implementation(bool bNewEquipmentVisible) override;
	virtual bool IsSpinningUpTransitionFinished_Implementation() const override;
	virtual void OnChainsawStateTransition_Implementation(const EFGChainsawState oldState) override;
	// End AFGEquipment / AFGChainsaw interface

	/** Loads and assigns SM_FF_WoodcuttersAxe onto AxeMeshComponent on non-server targets. */
	void EnsureAxeMeshLoaded();

	/** Installs / uninstalls runtime hooks enforcing strictly single-target axe harvesting. */
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

protected:
	virtual void HandleDefaultEquipmentActionEvent(EDefaultEquipmentAction action, EDefaultEquipmentActionEvent actionEvent) override;

	UPROPERTY(VisibleDefaultsOnly, Category = "FantisFactory|Axe")
	TObjectPtr<UStaticMeshComponent> AxeMeshComponent;

private:
	struct FChopTarget
	{
		TWeakObjectPtr<UHierarchicalInstancedStaticMeshComponent> FoliageHISM;
		int32 InstanceId = INDEX_NONE;
		TWeakObjectPtr<AActor> ChainsawableActor;
		FVector ImpactLocation = FVector::ZeroVector;
		bool bIsSmallPickupable = false;

		bool IsValid() const;
		bool MatchesTarget(const FChopTarget& Other) const;
		void Reset();
	};

	void EnforceFuelFreeState();
	void EnsureNoiseClassLoaded();
	void TryStartChopSwing();
	void ApplyChopImpact();
	bool FindChopTarget(FChopTarget& OutTarget) const;
	void ResetTrackedChopTarget();
	void ResetTransientChopState();
	void PlayChopMontage();
	void StopChopMontage();
	void PlayAxeOneShot(const TCHAR* AssetPath, float Gain = 1.0f, float Pitch = 1.0f);

#if !UE_SERVER
	void EnsureAxeHUDCreated();
	void RemoveAxeHUD();
	void UpdateAxeHUD(float dt);
	bool ShouldShowAxeHUD() const;
	FText ResolvePrimaryFireKeyText() const;
#endif

	bool bAlternateSwing = false;
	bool bPrimaryFireHeld = false;
	bool bPendingChopImpact = false;
	bool bEquipmentVisible = true;
	bool bPlayUnequipSfxOnce = false;
	float PendingChopImpactTimer = 0.0f;
	float ChopCooldownRemaining = 0.0f;
	float RemoteChopSwingTimer = 0.0f;
	FChopTarget SwingStartTarget;
	FChopTarget TrackedChopTarget;
	FChopTarget HoveredChopTarget;
	int32 TrackedChopHits = 0;
	float TrackedChopMemoryTimer = 0.0f;
	float HoverProbeTimer = 0.0f;
	float DisplayedChopProgress = 0.0f;
	float ImpactFlashTimer = 0.0f;
	float FelledFlashTimer = 0.0f;
	float HUDAnimTime = 0.0f;
	float KeyBindRefreshTimer = 0.0f;
	int32 LastFelledRequiredChops = 3;
	bool bLastFelledWasBrush = false;

#if !UE_SERVER
	FText CachedPrimaryFireKeyText;
	TSharedPtr<SFFWoodcuttersAxeHUD> AxeHUDWidget;
	TWeakObjectPtr<ULocalPlayer> AxeHUDLocalPlayer;
#endif
};
