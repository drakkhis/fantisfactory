#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FFHatcherAnimInstance.generated.h"

class AFGCrabHatcher;
class UAnimSequence;

UENUM()
enum class EFFHatcherAnimState : uint8
{
	Idle = 0,
	Open = 1,
	OpenIdle = 2,
	Spawn = 3,
	Close = 4,
	Hit = 5,
	Death = 6,
	Count UMETA(Hidden)
};

/**
 * Lightweight native C++ animation proxy that drives the Wyvern Brood-Nest
 * replacement for Char_CrabHatcher and Char_BigCrabHatcher.
 * Mirrors BP_CrabHatcher_Anim's gameplay contract (StartSpawningBabies,
 * SetHatcherVisibility, SetTickEnabled, OnHatcherClosed) across Editor,
 * Win64 Shipping, Win64Server, and LinuxServer.
 */
struct FFFHatcherAnimInstanceProxy : public FAnimInstanceProxy
{
public:
	FFFHatcherAnimInstanceProxy() = default;
	explicit FFFHatcherAnimInstanceProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void Uninitialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	virtual void AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector) override;

	/** Delegate callbacks forwarded from UFFHatcherAnimInstance on the Game Thread. */
	void NotifySpawnRequested(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel);
	void NotifyDeath(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel);
	void NotifyHit(AFGCrabHatcher* Hatcher);
	void NotifyRespawned(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel);
	void FinishDeathHide(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel);

private:
	static constexpr int32 kNumStates = static_cast<int32>(EFFHatcherAnimState::Count);

	TObjectPtr<UAnimSequence> Clips[kNumStates] = {};

	EFFHatcherAnimState CurrentState = EFFHatcherAnimState::Idle;
	EFFHatcherAnimState PrevState = EFFHatcherAnimState::Idle;

	float CurrentTime = 0.0f;
	float PrevTime = 0.0f;
	float BlendElapsed = 1.0f;
	float BlendDuration = 0.18f;

	float OneShotRemaining = 0.0f;
	float SpawnSfxCooldown = 0.0f;
	float WakeSfxCooldown = 0.0f;

	/** Gameplay notify timers mirroring BP_CrabHatcher_Anim's AnimNotifies. */
	bool bPendingSpawnAnim = false;
	bool bSpawnNotifyPending = false;
	float SpawnNotifyCountdown = 0.0f;

	bool bPendingDeathHide = false;
	bool bHasHiddenAfterDeath = false;
	float DeathHideCountdown = 0.0f;

	float PrevHealth = -1.0f;
	bool bInitializedTracking = false;
	bool bPlayedDeathSfx = false;
	bool bIsEliteNest = false;

	static bool IsLoopingState(EFFHatcherAnimState State);
	static float AdvanceClipTime(UAnimSequence* Seq, float Time, float DeltaSeconds, float PlayRate, bool bLoop);
	void TransitionTo(EFFHatcherAnimState NewState, float InBlendDuration, bool bResetTime);
	void BeginSpawnSequence(AFGCrabHatcher* Hatcher);
	void BeginDeathSequence(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel, bool bPlayEffects);
};

/**
 * Native C++ AnimInstance driving SK_FF_WyvernNest on Char_CrabHatcher & Char_BigCrabHatcher.
 */
UCLASS()
class FANTISFACTORY_API UFFHatcherAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UFFHatcherAnimInstance();

	/** Ensure all 7 Wyvern Brood-Nest AnimSequences are loaded and rooted via KeepAssetAlive. */
	static bool LoadAllHatcherAnims(TArray<UAnimSequence*>& OutClips);

	UAnimSequence* GetClip(EFFHatcherAnimState State) const;

	virtual void NativeInitializeAnimation() override;
	virtual void NativeBeginPlay() override;
	virtual void NativeUninitializeAnimation() override;
	virtual void BeginDestroy() override;

	UFUNCTION()
	void HandleHatcherSpawnBaby();

	UFUNCTION()
	void HandleHatcherDeath();

	UFUNCTION()
	void HandleHatcherHit();

	UFUNCTION()
	void HandleHatcherRespawned();

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	friend struct FFFHatcherAnimInstanceProxy;

	void EnsureBoundToHatcher(AFGCrabHatcher* Hatcher);
	void UnbindFromHatcher();
	void PostBeginPlaySync();

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> CachedClips;

	TWeakObjectPtr<AFGCrabHatcher> BoundHatcher;

	FFFHatcherAnimInstanceProxy Proxy;
};
