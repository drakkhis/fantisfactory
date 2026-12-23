#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FFHatcherAnimInstance.generated.h"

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
 * Runs identically across Editor, Win64 Shipping, Win64Server, and LinuxServer.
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
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	static constexpr int32 kNumStates = static_cast<int32>(EFFHatcherAnimState::Count);

	UAnimSequence* Clips[kNumStates] = {};

	EFFHatcherAnimState CurrentState = EFFHatcherAnimState::Idle;
	EFFHatcherAnimState PrevState = EFFHatcherAnimState::Idle;

	float CurrentTime = 0.0f;
	float PrevTime = 0.0f;
	float BlendElapsed = 1.0f;
	float BlendDuration = 0.18f;

	float OneShotRemaining = 0.0f;
	float SpawnSfxCooldown = 0.0f;
	float WakeSfxCooldown = 0.0f;

	float PrevHealth = -1.0f;
	int32 PrevSpawnCount = -1;
	bool bInitializedTracking = false;
	bool bPlayedDeathSfx = false;
	bool bIsEliteNest = false;

	static bool IsLoopingState(EFFHatcherAnimState State);
	static float AdvanceClipTime(UAnimSequence* Seq, float Time, float DeltaSeconds, float PlayRate, bool bLoop);
	void TransitionTo(EFFHatcherAnimState NewState, float InBlendDuration, bool bResetTime);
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

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	friend struct FFFHatcherAnimInstanceProxy;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> CachedClips;

	FFFHatcherAnimInstanceProxy Proxy;
};
