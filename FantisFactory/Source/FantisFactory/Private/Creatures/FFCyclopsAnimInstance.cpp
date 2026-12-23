#include "Creatures/FFCyclopsAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Creature/FGCreature.h"
#include "FGHealthComponent.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"

namespace
{
constexpr int32 kCyclopsClipCount = static_cast<int32>(EFFCyclopsAnimState::Count);

const TCHAR* const kCyclopsAnimPaths[kCyclopsClipCount] = {
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_Idle.A_FF_Cyclops_Idle"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_Walk.A_FF_Cyclops_Walk"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_Run.A_FF_Cyclops_Run"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_TurnLeft.A_FF_Cyclops_TurnLeft"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_TurnRight.A_FF_Cyclops_TurnRight"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_Roar.A_FF_Cyclops_Roar"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_GetHit.A_FF_Cyclops_GetHit"),
	TEXT("/FantisFactoryFauna/Creatures/Cyclops/Animations/A_FF_Cyclops_Death.A_FF_Cyclops_Death"),
};

TWeakObjectPtr<UAnimSequence> GGlobalCyclopsClips[kCyclopsClipCount];

constexpr const TCHAR* kCyclopsSfxRoar  = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Cyclops_Roar_01.SW_FF_Cyclops_Roar_01");
constexpr const TCHAR* kCyclopsSfxHurt  = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Cyclops_Hurt_01.SW_FF_Cyclops_Hurt_01");
constexpr const TCHAR* kCyclopsSfxDeath = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Cyclops_Death_01.SW_FF_Cyclops_Death_01");
constexpr const TCHAR* kCyclopsSfxStomp = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Cyclops_Stomp_01.SW_FF_Cyclops_Stomp_01");

void PlayCyclopsSfx(
	AActor* Owner,
	const TCHAR* AssetPath,
	const float ZOffsetCm,
	const EFantisAttenuationPreset Preset,
	const float Gain,
	const float PitchMin,
	const float PitchMax)
{
#if !UE_SERVER
	if (!IsValid(Owner) || IsRunningDedicatedServer())
	{
		return;
	}
	if (UWorld* World = Owner->GetWorld())
	{
		const FVector Loc = Owner->GetActorLocation() + FVector(0.0f, 0.0f, ZOffsetCm);
		const float Pitch = FMath::FRandRange(PitchMin, PitchMax);
		FFantisAudioPatcher::PlayOneShotAtLocation(World, AssetPath, Loc, EFantisAudioBus::Creatures, Preset, Gain, Pitch);
	}
#else
	(void)Owner; (void)AssetPath; (void)ZOffsetCm; (void)Preset; (void)Gain; (void)PitchMin; (void)PitchMax;
#endif
}
} // namespace

UFFCyclopsAnimInstance::UFFCyclopsAnimInstance()
	: Proxy(this)
{
}

bool UFFCyclopsAnimInstance::LoadAllCyclopsAnims(TArray<UAnimSequence*>& OutClips)
{
	OutClips.SetNumZeroed(kCyclopsClipCount);
	bool bHasIdle = false;
	for (int32 i = 0; i < kCyclopsClipCount; ++i)
	{
		if (!GGlobalCyclopsClips[i].IsValid())
		{
			if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, kCyclopsAnimPaths[i]))
			{
				FFantisFactoryModule::KeepAssetAlive(Loaded);
				GGlobalCyclopsClips[i] = Loaded;
			}
		}
		OutClips[i] = GGlobalCyclopsClips[i].Get();
		if (i == static_cast<int32>(EFFCyclopsAnimState::Idle) && IsValid(OutClips[i]))
		{
			bHasIdle = true;
		}
	}
	return bHasIdle;
}

UAnimSequence* UFFCyclopsAnimInstance::GetClip(const EFFCyclopsAnimState State) const
{
	const int32 Idx = static_cast<int32>(State);
	if (CachedClips.IsValidIndex(Idx))
	{
		return CachedClips[Idx].Get();
	}
	return nullptr;
}

FAnimInstanceProxy* UFFCyclopsAnimInstance::CreateAnimInstanceProxy()
{
	return &Proxy;
}

void UFFCyclopsAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* /*InProxy*/)
{
	// Proxy is owned directly as a value member on UFFCyclopsAnimInstance.
}

bool FFFCyclopsAnimInstanceProxy::IsLoopingState(const EFFCyclopsAnimState State)
{
	switch (State)
	{
	case EFFCyclopsAnimState::Idle:
	case EFFCyclopsAnimState::Walk:
	case EFFCyclopsAnimState::Run:
	case EFFCyclopsAnimState::TurnLeft:
	case EFFCyclopsAnimState::TurnRight:
		return true;
	default:
		return false;
	}
}

float FFFCyclopsAnimInstanceProxy::AdvanceClipTime(
	UAnimSequence* Seq,
	const float Time,
	const float DeltaSeconds,
	const float PlayRate,
	const bool bLoop)
{
	if (!IsValid(Seq))
	{
		return 0.0f;
	}
	const float Len = FMath::Max(Seq->GetPlayLength(), 0.033f);
	float NextTime = Time + DeltaSeconds * PlayRate;
	if (bLoop)
	{
		NextTime = FMath::Fmod(NextTime, Len);
		if (NextTime < 0.0f)
		{
			NextTime += Len;
		}
	}
	else
	{
		NextTime = FMath::Clamp(NextTime, 0.0f, Len);
	}
	return NextTime;
}

void FFFCyclopsAnimInstanceProxy::TransitionTo(
	const EFFCyclopsAnimState NewState,
	const float InBlendDuration,
	const bool bResetTime)
{
	if (NewState == CurrentState && !bResetTime)
	{
		return;
	}
	PrevState = CurrentState;
	PrevTime = CurrentTime;
	PrevPlayRate = CurrentPlayRate;

	CurrentState = NewState;
	if (bResetTime)
	{
		CurrentTime = 0.0f;
	}
	BlendDuration = FMath::Max(InBlendDuration, 0.05f);
	BlendElapsed = 0.0f;
}

void FFFCyclopsAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);

	TArray<UAnimSequence*> Loaded;
	UFFCyclopsAnimInstance::LoadAllCyclopsAnims(Loaded);

	if (UFFCyclopsAnimInstance* Typed = Cast<UFFCyclopsAnimInstance>(InAnimInstance))
	{
		Typed->CachedClips.SetNumZeroed(kNumStates);
		for (int32 i = 0; i < kNumStates; ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i] : nullptr;
			Typed->CachedClips[i] = Clips[i];
		}
	}

	CurrentState = EFFCyclopsAnimState::Idle;
	PrevState = EFFCyclopsAnimState::Idle;
	BlendElapsed = BlendDuration;
	OneShotRemaining = 0.0f;
	bInitializedTracking = false;
	bPlayedDeathSfx = false;
	bPlayedRoarSfx = false;
	PrevLocoNormPhase = 0.0f;
	PrevHealth = -1.0f;
	SmoothedSpeed2D = 0.0f;

	// Desynchronize idle phase across multiple Cyclopes using owner pointer hash
	if (InAnimInstance && IsValid(Clips[static_cast<int32>(EFFCyclopsAnimState::Idle)]))
	{
		const AActor* Owner = InAnimInstance->GetOwningActor();
		const uint32 Seed = GetTypeHash(Owner ? Owner->GetFName() : InAnimInstance->GetFName());
		const float IdleLen = Clips[static_cast<int32>(EFFCyclopsAnimState::Idle)]->GetPlayLength();
		CurrentTime = (IdleLen > 0.1f) ? FMath::Fmod(static_cast<float>(Seed % 997) * 0.013f, IdleLen) : 0.0f;
		RoarCooldown = 14.0f + static_cast<float>(Seed % 20);
	}
}

void FFFCyclopsAnimInstanceProxy::Uninitialize(UAnimInstance* InAnimInstance)
{
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Clips[i] = nullptr;
	}
	FAnimInstanceProxy::Uninitialize(InAnimInstance);
}

void FFFCyclopsAnimInstanceProxy::AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector)
{
	FAnimInstanceProxy::AddReferencedObjects(InAnimInstance, Collector);
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Collector.AddReferencedObject(Clips[i]);
	}
}

void FFFCyclopsAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, const float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	// Ensure clips are populated if assets loaded after initial construction
	if (!IsValid(Clips[static_cast<int32>(EFFCyclopsAnimState::Idle)]))
	{
		TArray<UAnimSequence*> Loaded;
		UFFCyclopsAnimInstance::LoadAllCyclopsAnims(Loaded);
		UFFCyclopsAnimInstance* Typed = Cast<UFFCyclopsAnimInstance>(InAnimInstance);
		if (Typed)
		{
			Typed->CachedClips.SetNumZeroed(kNumStates);
		}
		for (int32 i = 0; i < kNumStates; ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i] : nullptr;
			if (Typed)
			{
				Typed->CachedClips[i] = Clips[i];
			}
		}
	}

	if (!InAnimInstance || DeltaSeconds <= 0.0f)
	{
		return;
	}

	const float Dt = FMath::Clamp(DeltaSeconds, 0.0f, 0.15f);
	AActor* Owner = InAnimInstance->GetOwningActor();
	AFGCreature* Creature = Cast<AFGCreature>(Owner);

	if (!IsValid(Owner))
	{
		CurrentTime = AdvanceClipTime(Clips[static_cast<int32>(CurrentState)], CurrentTime, Dt, 1.0f, IsLoopingState(CurrentState));
		return;
	}

	const FVector Vel = Owner->GetVelocity();
	const float RawSpeed2D = Vel.Size2D();
	SmoothedSpeed2D = bInitializedTracking
		? FMath::FInterpTo(SmoothedSpeed2D, RawSpeed2D, Dt, 10.0f)
		: RawSpeed2D;

	const float CurYawDeg = Owner->GetActorRotation().Yaw;
	float YawRateDeg = 0.0f;
	if (bInitializedTracking && Dt > KINDA_SMALL_NUMBER)
	{
		YawRateDeg = FMath::FindDeltaAngleDegrees(PrevYawDeg, CurYawDeg) / Dt;
	}
	PrevYawDeg = CurYawDeg;

	bool bIsDead = false;
	bool bTookDamage = false;
	if (IsValid(Creature))
	{
		bIsDead = !Creature->IsAliveAndWell();
		if (UFGHealthComponent* HealthComp = Creature->GetHealthComponent())
		{
			const float CurHealth = HealthComp->GetCurrentHealth();
			if (CurHealth <= 0.0f)
			{
				bIsDead = true;
			}
			else if (PrevHealth > 0.0f && CurHealth < PrevHealth - 0.1f)
			{
				bTookDamage = true;
			}
			PrevHealth = CurHealth;
		}
	}
	bInitializedTracking = true;

	// 1. Death overrides everything and holds final collapsed pose
	if (bIsDead)
	{
		if (CurrentState != EFFCyclopsAnimState::Death)
		{
			CurrentPlayRate = 1.0f;
			TransitionTo(EFFCyclopsAnimState::Death, 0.18f, true);
			if (!bPlayedDeathSfx)
			{
				bPlayedDeathSfx = true;
				PlayCyclopsSfx(Owner, kCyclopsSfxDeath, 420.0f, EFantisAttenuationPreset::CyclopsGiant, 1.18f, 0.94f, 1.05f);
			}
		}
	}
	else
	{
		// 2. Hit reaction one-shot when damaged (unless already fleeing fast)
		if (bTookDamage && IsValid(Clips[static_cast<int32>(EFFCyclopsAnimState::GetHit)]))
		{
			const float HitLen = Clips[static_cast<int32>(EFFCyclopsAnimState::GetHit)]->GetPlayLength();
			OneShotRemaining = FMath::Max(HitLen * 0.85f, 0.45f);
			CurrentPlayRate = 1.15f;
			TransitionTo(EFFCyclopsAnimState::GetHit, 0.10f, true);
			PlayCyclopsSfx(Owner, kCyclopsSfxHurt, 520.0f, EFantisAttenuationPreset::CyclopsGiant, 1.12f, 0.93f, 1.07f);
		}

		// Cancel Roar immediately if creature starts moving quickly (startled flee)
		if (CurrentState == EFFCyclopsAnimState::Roar && SmoothedSpeed2D > 120.0f)
		{
			OneShotRemaining = 0.0f;
		}

		if (OneShotRemaining > 0.0f)
		{
			OneShotRemaining = FMath::Max(0.0f, OneShotRemaining - Dt);
		}
		else
		{
			// 3. Locomotion & ambient Roar selection
			EFFCyclopsAnimState Desired = EFFCyclopsAnimState::Idle;
			float DesiredRate = 1.0f;
			float BlendSec = 0.24f;

			if (SmoothedSpeed2D >= 620.0f)
			{
				Desired = EFFCyclopsAnimState::Run;
				// Scaled 2.63x giant stride: 2000 cm/s sprint maps to weighty 1.65x lope cadence
				DesiredRate = FMath::Clamp(SmoothedSpeed2D / 1150.0f, 0.90f, 1.85f);
				BlendSec = 0.18f;
			}
			else if (SmoothedSpeed2D >= 28.0f)
			{
				Desired = EFFCyclopsAnimState::Walk;
				// Bean walk speed is 250 cm/s -> 0.72x gives a heavy 12.5m giant stomp cadence
				DesiredRate = FMath::Clamp(SmoothedSpeed2D / 350.0f, 0.58f, 1.35f);
				BlendSec = 0.22f;
			}
			else if (YawRateDeg > 20.0f)
			{
				Desired = EFFCyclopsAnimState::TurnRight;
				DesiredRate = FMath::Clamp(FMath::Abs(YawRateDeg) / 75.0f, 0.70f, 1.45f);
				BlendSec = 0.20f;
			}
			else if (YawRateDeg < -20.0f)
			{
				Desired = EFFCyclopsAnimState::TurnLeft;
				DesiredRate = FMath::Clamp(FMath::Abs(YawRateDeg) / 75.0f, 0.70f, 1.45f);
				BlendSec = 0.20f;
			}
			else
			{
				// Occasional ambient idle Roar every ~22-40s
				RoarCooldown -= Dt;
				if (RoarCooldown <= 0.0f && IsValid(Clips[static_cast<int32>(EFFCyclopsAnimState::Roar)]))
				{
					constexpr float kRoarPlayRate = 0.78f;
					const float RoarLen = Clips[static_cast<int32>(EFFCyclopsAnimState::Roar)]->GetPlayLength();
					OneShotRemaining = FMath::Max((RoarLen / kRoarPlayRate) * 0.96f, 2.35f);
					RoarCooldown = FMath::FRandRange(22.0f, 40.0f);
					CurrentPlayRate = kRoarPlayRate;
					bPlayedRoarSfx = false;
					TransitionTo(EFFCyclopsAnimState::Roar, 0.22f, true);
					Desired = EFFCyclopsAnimState::Roar;
					DesiredRate = kRoarPlayRate;
				}
				else
				{
					Desired = EFFCyclopsAnimState::Idle;
					DesiredRate = 1.0f;
					BlendSec = 0.28f;
				}
			}

			if (Desired != CurrentState)
			{
				const bool bReset = !IsLoopingState(Desired);
				TransitionTo(Desired, BlendSec, bReset);
			}
			CurrentPlayRate = DesiredRate;
		}
	}

	// Advance playback timers and blend alpha
	const float PrevCurTime = CurrentTime;
	CurrentTime = AdvanceClipTime(
		Clips[static_cast<int32>(CurrentState)],
		CurrentTime,
		Dt,
		CurrentPlayRate,
		IsLoopingState(CurrentState));

	// Trigger Roar audio right when the Cyclops finishes crouching and throws his head back (norm >= 0.21)
	if (CurrentState == EFFCyclopsAnimState::Roar && !bPlayedRoarSfx)
	{
		if (UAnimSequence* RoarSeq = Clips[static_cast<int32>(EFFCyclopsAnimState::Roar)])
		{
			const float RoarNorm = CurrentTime / FMath::Max(RoarSeq->GetPlayLength(), 0.1f);
			if (RoarNorm >= 0.21f)
			{
				bPlayedRoarSfx = true;
				PlayCyclopsSfx(Owner, kCyclopsSfxRoar, 540.0f, EFantisAttenuationPreset::CyclopsGiant, 1.15f, 0.95f, 1.04f);
			}
		}
	}

	// Trigger synced heavy footstep stomps at left/right foot-plant phases of Walk & Run
	if (CurrentState == EFFCyclopsAnimState::Walk || CurrentState == EFFCyclopsAnimState::Run)
	{
		if (UAnimSequence* LocoSeq = Clips[static_cast<int32>(CurrentState)])
		{
			const float Len = FMath::Max(LocoSeq->GetPlayLength(), 0.1f);
			const float P0 = FMath::Fmod(PrevCurTime / Len, 1.0f);
			const float P1 = FMath::Fmod(CurrentTime / Len, 1.0f);
			auto Crossed = [](const float A, const float B, const float Target) -> bool
			{
				return (B >= A) ? (A < Target && B >= Target) : (A < Target || B >= Target);
			};
			if (Crossed(P0, P1, 0.22f) || Crossed(P0, P1, 0.72f))
			{
				const float Gain = (CurrentState == EFFCyclopsAnimState::Run) ? 0.52f : 0.36f;
				PlayCyclopsSfx(Owner, kCyclopsSfxStomp, 0.0f, EFantisAttenuationPreset::CreatureCombat, Gain, 0.88f, 1.08f);
			}
			PrevLocoNormPhase = P1;
		}
	}

	if (BlendElapsed < BlendDuration)
	{
		BlendElapsed = FMath::Min(BlendElapsed + Dt, BlendDuration);
		PrevTime = AdvanceClipTime(
			Clips[static_cast<int32>(PrevState)],
			PrevTime,
			Dt,
			PrevPlayRate,
			IsLoopingState(PrevState));
	}
}

bool FFFCyclopsAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	auto SanitizeOutputPose = [&Output]()
	{
		const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
		for (FCompactPoseBoneIndex Idx : Output.Pose.ForEachBoneIndex())
		{
			FTransform& Tf = Output.Pose[Idx];
			const FVector Sc = Tf.GetScale3D();
			if (!Tf.IsValid() || !FMath::IsFinite(Tf.GetTranslation().X) || !FMath::IsFinite(Sc.X) || Sc.GetAbsMin() < 0.05)
			{
				Tf = Bones.GetRefPoseTransform(Idx);
			}
		}
		Output.Pose.NormalizeRotations();
	};

	const USkeleton* TargetSkeleton = Output.Pose.GetBoneContainer().GetSkeletonAsset();
	UAnimSequence* CurSeq = Clips[static_cast<int32>(CurrentState)];
	if (!IsValid(CurSeq) || (TargetSkeleton != nullptr && CurSeq->GetSkeleton() != TargetSkeleton))
	{
		CurSeq = Clips[static_cast<int32>(EFFCyclopsAnimState::Idle)];
	}
	if (!IsValid(CurSeq) || (TargetSkeleton != nullptr && CurSeq->GetSkeleton() != TargetSkeleton))
	{
		Output.ResetToRefPose();
		return true;
	}

	const float RawAlpha = (BlendDuration > KINDA_SMALL_NUMBER)
		? FMath::Clamp(BlendElapsed / BlendDuration, 0.0f, 1.0f)
		: 1.0f;

	UAnimSequence* PrevSeq = Clips[static_cast<int32>(PrevState)];
	const bool bPrevCompatible = IsValid(PrevSeq) && (TargetSkeleton == nullptr || PrevSeq->GetSkeleton() == TargetSkeleton);
	if (RawAlpha >= 0.999f || !bPrevCompatible || PrevState == CurrentState)
	{
		FAnimationPoseData OutPoseData(Output);
		CurSeq->GetAnimationPose(OutPoseData, FAnimExtractContext(static_cast<double>(CurrentTime), false));
		SanitizeOutputPose();
		return true;
	}

	// Cubic Hermite smoothstep for natural weight transfer between clips
	const float SmoothAlpha = RawAlpha * RawAlpha * (3.0f - 2.0f * RawAlpha);

	FCompactPose CurPose;
	FBlendedCurve CurCurve;
	UE::Anim::FStackAttributeContainer CurAttrs;
	CurPose.SetBoneContainer(&Output.Pose.GetBoneContainer());
	CurCurve.InitFrom(Output.Curve);
	FAnimationPoseData CurPoseData(CurPose, CurCurve, CurAttrs);
	CurSeq->GetAnimationPose(CurPoseData, FAnimExtractContext(static_cast<double>(CurrentTime), false));

	FCompactPose PrevPose;
	FBlendedCurve PrevCurve;
	UE::Anim::FStackAttributeContainer PrevAttrs;
	PrevPose.SetBoneContainer(&Output.Pose.GetBoneContainer());
	PrevCurve.InitFrom(Output.Curve);
	FAnimationPoseData PrevPoseData(PrevPose, PrevCurve, PrevAttrs);
	PrevSeq->GetAnimationPose(PrevPoseData, FAnimExtractContext(static_cast<double>(PrevTime), false));

	FAnimationPoseData OutPoseData(Output);
	FAnimationRuntime::BlendTwoPosesTogether(CurPoseData, PrevPoseData, SmoothAlpha, OutPoseData);
	SanitizeOutputPose();
	return true;
}
