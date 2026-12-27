#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "FFDrakeAnimInstance.generated.h"

class UAnimSequence;

UENUM()
enum class EFFDrakeRigKind : uint8
{
	WinglessDrake = 0,
	Hydra = 1
};

UENUM()
enum class EFFDrakeAnimState : uint8
{
	Idle = 0,
	Walk = 1,
	WalkBack = 2,
	Run = 3,
	StrafeLeft = 4,
	StrafeRight = 5,
	TurnLeft = 6,
	TurnRight = 7,
	GetHit = 8,
	Death = 9,
	Count UMETA(Hidden)
};

/**
 * Native C++ animation proxy driving both the Small Wingless Ground Drake and Alpha 3-Headed Hydra.
 * Evaluates smooth cross-faded 8-way locomotion AND blends active UAnimMontage combat tracks
 * ("AttackSlot") so UE5's native Montage ticker fires UFGAnimNotify_Attack on exact open-jaw frames.
 */
struct FFFDrakeAnimInstanceProxy : public FAnimInstanceProxy
{
public:
	FFFDrakeAnimInstanceProxy() = default;
	explicit FFFDrakeAnimInstanceProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void Uninitialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void PreEvaluateAnimation(UAnimInstance* InAnimInstance) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	virtual void AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector) override;

	/** Captures active AttackSlot montage state on Game Thread after UE5 UpdateMontage(). */
	void CaptureActiveMontage(UAnimInstance* InAnimInstance, bool bAllowSfx);

private:
	static constexpr int32 kNumStates = static_cast<int32>(EFFDrakeAnimState::Count);

	EFFDrakeRigKind RigKind = EFFDrakeRigKind::WinglessDrake;
	TObjectPtr<UAnimSequence> Clips[kNumStates] = {};
	TObjectPtr<UAnimSequence> AttackSpitClip = nullptr;
	TObjectPtr<UAnimSequence> AttackBreathClip = nullptr;
	TObjectPtr<UAnimSequence> AttackMeleeClip = nullptr;

	EFFDrakeAnimState CurrentState = EFFDrakeAnimState::Idle;
	EFFDrakeAnimState PrevState = EFFDrakeAnimState::Idle;

	float CurrentTime = 0.0f;
	float CurrentPlayRate = 1.0f;
	float PrevTime = 0.0f;
	float PrevPlayRate = 1.0f;

	float BlendElapsed = 1.0f;
	float BlendDuration = 0.20f;
	float OneShotRemaining = 0.0f;

	// Active AttackSlot montage snapshot copied on Game Thread after UpdateMontage for worker-thread Evaluate
	TObjectPtr<UAnimSequence> ActiveMontageSeq = nullptr;
	TWeakObjectPtr<UAnimSequence> PrevMontageSeq;
	float ActiveMontageTime = 0.0f;
	float ActiveMontageWeight = 0.0f;

	float PrevYawDeg = 0.0f;
	float PrevHealth = -1.0f;
	float SmoothedFwdSpeed = 0.0f;
	float SmoothedRightSpeed = 0.0f;
	float IdleRoarCooldown = 14.0f;
	float HurtSfxCooldown = 0.0f;
	bool bPlayedDeathSfx = false;
	bool bInitializedTracking = false;

	static bool IsLoopingState(EFFDrakeAnimState State);
	static float AdvanceClipTime(UAnimSequence* Seq, float Time, float DeltaSeconds, float PlayRate, bool bLoop);
	void RefreshClipTable(UAnimInstance* InAnimInstance);
	void TransitionTo(EFFDrakeAnimState NewState, float InBlendDuration, bool bResetTime);
};

/**
 * Native C++ AnimInstance shared across all 8 Spitter replacements (Small Drakes + Alpha Hydras).
 */
UCLASS(BlueprintType)
class FANTISFACTORY_API UFFDrakeAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UFFDrakeAnimInstance();

	/** Load & root all locomotion clips for the requested rig kind. */
	static bool LoadLocomotionClips(EFFDrakeRigKind Kind, TArray<UAnimSequence*>& OutClips);

#if WITH_EDITOR
	/** Editor-only utility to author and save the 6 cooked Drake/Hydra attack UAnimMontage assets into FantisFactoryFauna. */
	UFUNCTION(BlueprintCallable, Category = "FantisFactory|Editor")
	static int32 BuildAndSaveCookedAttackMontages();
#endif

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	FFFDrakeAnimInstanceProxy Proxy;
};
