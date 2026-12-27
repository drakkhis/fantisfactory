#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FFCyclopsAnimInstance.generated.h"

class UAnimSequence;

UENUM()
enum class EFFCyclopsAnimState : uint8
{
	Idle = 0,
	Walk = 1,
	Run = 2,
	TurnLeft = 3,
	TurnRight = 4,
	Roar = 5,
	GetHit = 6,
	Death = 7,
	Count UMETA(Hidden)
};

/**
 * Lightweight native C++ animation proxy that extracts and smoothly cross-fades
 * Cyclops AnimSequences without requiring an editor-authored AnimBlueprint.
 * Runs identically in Editor, Win64 Shipping, Win64Server, and LinuxServer.
 */
struct FFFCyclopsAnimInstanceProxy : public FAnimInstanceProxy
{
public:
	FFFCyclopsAnimInstanceProxy() = default;
	explicit FFFCyclopsAnimInstanceProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void Uninitialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	virtual void AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector) override;

private:
	static constexpr int32 kNumStates = static_cast<int32>(EFFCyclopsAnimState::Count);

	TObjectPtr<UAnimSequence> Clips[kNumStates] = {};

	EFFCyclopsAnimState CurrentState = EFFCyclopsAnimState::Idle;
	EFFCyclopsAnimState PrevState = EFFCyclopsAnimState::Idle;

	float CurrentTime = 0.0f;
	float CurrentPlayRate = 1.0f;
	float PrevTime = 0.0f;
	float PrevPlayRate = 1.0f;

	float BlendElapsed = 1.0f;
	float BlendDuration = 0.22f;

	float OneShotRemaining = 0.0f;
	float RoarCooldown = 14.0f;

	float PrevYawDeg = 0.0f;
	float PrevHealth = -1.0f;
	float SmoothedSpeed2D = 0.0f;
	float PrevLocoNormPhase = 0.0f;
	bool bInitializedTracking = false;
	bool bPlayedDeathSfx = false;
	bool bPlayedRoarSfx = false;

	static bool IsLoopingState(EFFCyclopsAnimState State);
	static float AdvanceClipTime(UAnimSequence* Seq, float Time, float DeltaSeconds, float PlayRate, bool bLoop);
	void TransitionTo(EFFCyclopsAnimState NewState, float InBlendDuration, bool bResetTime);
};

/**
 * Native C++ AnimInstance driving the Cyclops replacement for Char_SpaceGiraffe.
 * Automatically tracks velocity, yaw turn rate, damage/hit flinches, idle roars, and death.
 */
UCLASS()
class FANTISFACTORY_API UFFCyclopsAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UFFCyclopsAnimInstance();

	/** Ensure all 8 Cyclops AnimSequences are loaded and rooted via KeepAssetAlive. */
	static bool LoadAllCyclopsAnims(TArray<UAnimSequence*>& OutClips);

	/** Accessor used by FFFCyclopsAnimInstanceProxy during Game-Thread Initialize/PreUpdate. */
	UAnimSequence* GetClip(EFFCyclopsAnimState State) const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	friend struct FFFCyclopsAnimInstanceProxy;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> CachedClips;

	FFFCyclopsAnimInstanceProxy Proxy;
};
