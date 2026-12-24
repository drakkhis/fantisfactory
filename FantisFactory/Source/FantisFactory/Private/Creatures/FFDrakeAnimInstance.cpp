#include "Creatures/FFDrakeAnimInstance.h"

#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Creature/FGCreature.h"
#include "Engine/SkeletalMesh.h"
#include "FGHealthComponent.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "FGAnimNotify_Attack.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"
#endif

namespace
{
constexpr int32 kDrakeClipCount = static_cast<int32>(EFFDrakeAnimState::Count);

constexpr const TCHAR* kDrakeSfxSpit        = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Drake_Spit_01.SW_FF_Drake_Spit_01");
constexpr const TCHAR* kDrakeSfxRoar        = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Drake_Roar_01.SW_FF_Drake_Roar_01");
constexpr const TCHAR* kHydraSfxRoar        = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Hydra_Roar_01.SW_FF_Hydra_Roar_01");
constexpr const TCHAR* kHydraSfxFireBreath  = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_Hydra_FireBreath_01.SW_FF_Hydra_FireBreath_01");

void PlayDrakeHydraSfx(
	AActor* Owner,
	const TCHAR* AssetPath,
	const float ZOffsetCm,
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
		FFantisAudioPatcher::PlayOneShotAtLocation(
			World,
			AssetPath,
			Loc,
			EFantisAudioBus::Creatures,
			EFantisAttenuationPreset::CreatureCombat,
			Gain,
			Pitch);
	}
#else
	(void)Owner; (void)AssetPath; (void)ZOffsetCm; (void)Gain; (void)PitchMin; (void)PitchMax;
#endif
}

const TCHAR* const kWinglessDrakePaths[kDrakeClipCount] = {
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Idle.A_FF_Drake_Idle"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Walk.A_FF_Drake_Walk"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_WalkBack.A_FF_Drake_WalkBack"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Run.A_FF_Drake_Run"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_StrafeLeft.A_FF_Drake_StrafeLeft"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_StrafeRight.A_FF_Drake_StrafeRight"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_TurnLeft.A_FF_Drake_TurnLeft"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_TurnRight.A_FF_Drake_TurnRight"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_GetHit.A_FF_Drake_GetHit"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Death.A_FF_Drake_Death"),
};

const TCHAR* const kHydraPaths[kDrakeClipCount] = {
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Idle.A_FF_Hydra_Idle"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Walk.A_FF_Hydra_Walk"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Walk.A_FF_Hydra_Walk"), // reversed playrate for backpedal
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Run.A_FF_Hydra_Run"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Walk.A_FF_Hydra_Walk"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Walk.A_FF_Hydra_Walk"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_TurnLeft.A_FF_Hydra_TurnLeft"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_TurnRight.A_FF_Hydra_TurnRight"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_GetHit.A_FF_Hydra_GetHit"),
	TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Death.A_FF_Hydra_Death"),
};

TWeakObjectPtr<UAnimSequence> GGlobalDrakeClips[2][kDrakeClipCount];
TWeakObjectPtr<UAnimSequence> GGlobalDrakeAttackClips[2][3]; // 0=Spit, 1=Breath/Spread, 2=Melee

const TCHAR* const kAttackClipPaths[2][3] = {
	{
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Spit.A_FF_Drake_Spit"),
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_SpreadFire.A_FF_Drake_SpreadFire"),
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Melee.A_FF_Drake_Melee"),
	},
	{
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_SpitCombo.A_FF_Hydra_SpitCombo"),
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_SpreadBreath.A_FF_Hydra_SpreadBreath"),
		TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Melee.A_FF_Hydra_Melee"),
	},
};

UAnimSequence* GetCachedAttackClip(const EFFDrakeRigKind Kind, const int32 AttackIdx)
{
	const int32 RigIdx = (Kind == EFFDrakeRigKind::Hydra) ? 1 : 0;
	if (AttackIdx < 0 || AttackIdx >= 3)
	{
		return nullptr;
	}
	if (!GGlobalDrakeAttackClips[RigIdx][AttackIdx].IsValid())
	{
		if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, kAttackClipPaths[RigIdx][AttackIdx]))
		{
			FFantisFactoryModule::KeepAssetAlive(Loaded);
			GGlobalDrakeAttackClips[RigIdx][AttackIdx] = Loaded;
		}
	}
	return GGlobalDrakeAttackClips[RigIdx][AttackIdx].Get();
}
} // namespace

UFFDrakeAnimInstance::UFFDrakeAnimInstance()
	: Proxy(this)
{
}

bool UFFDrakeAnimInstance::LoadLocomotionClips(const EFFDrakeRigKind Kind, TArray<UAnimSequence*>& OutClips)
{
	const int32 RigIdx = (Kind == EFFDrakeRigKind::Hydra) ? 1 : 0;
	const TCHAR* const* Paths = (RigIdx == 1) ? kHydraPaths : kWinglessDrakePaths;
	OutClips.SetNumZeroed(kDrakeClipCount);
	bool bHasIdle = false;
	for (int32 i = 0; i < kDrakeClipCount; ++i)
	{
		if (!GGlobalDrakeClips[RigIdx][i].IsValid())
		{
			if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, Paths[i]))
			{
				FFantisFactoryModule::KeepAssetAlive(Loaded);
				GGlobalDrakeClips[RigIdx][i] = Loaded;
			}
		}
		OutClips[i] = GGlobalDrakeClips[RigIdx][i].Get();
		if (i == static_cast<int32>(EFFDrakeAnimState::Idle) && IsValid(OutClips[i]))
		{
			bHasIdle = true;
		}
	}
	return bHasIdle;
}

void UFFDrakeAnimInstance::NativeUpdateAnimation(const float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	// Runs after UE5's UpdateMontage() & UpdateMontageEvaluationData(), before worker-thread Evaluate().
	Proxy.CaptureActiveMontage(this, true);
}

FAnimInstanceProxy* UFFDrakeAnimInstance::CreateAnimInstanceProxy()
{
	return &Proxy;
}

void UFFDrakeAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* /*InProxy*/)
{
	// Proxy is owned as a value member on UFFDrakeAnimInstance.
}

bool FFFDrakeAnimInstanceProxy::IsLoopingState(const EFFDrakeAnimState State)
{
	switch (State)
	{
	case EFFDrakeAnimState::GetHit:
	case EFFDrakeAnimState::Death:
		return false;
	default:
		return true;
	}
}

float FFFDrakeAnimInstanceProxy::AdvanceClipTime(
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

void FFFDrakeAnimInstanceProxy::RefreshClipTable(UAnimInstance* InAnimInstance)
{
	EFFDrakeRigKind DetectedKind = EFFDrakeRigKind::WinglessDrake;
	if (InAnimInstance)
	{
		if (const USkeletalMeshComponent* SkelComp = InAnimInstance->GetSkelMeshComponent())
		{
			if (const USkeletalMesh* Mesh = SkelComp->GetSkeletalMeshAsset())
			{
				if (Mesh->GetName().Contains(TEXT("Hydra")))
				{
					DetectedKind = EFFDrakeRigKind::Hydra;
				}
			}
		}
	}
	if (DetectedKind != RigKind || !IsValid(Clips[static_cast<int32>(EFFDrakeAnimState::Idle)]))
	{
		RigKind = DetectedKind;
		TArray<UAnimSequence*> Loaded;
		UFFDrakeAnimInstance::LoadLocomotionClips(RigKind, Loaded);
		for (int32 i = 0; i < kNumStates; ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i] : nullptr;
		}
		AttackSpitClip = GetCachedAttackClip(RigKind, 0);
		AttackBreathClip = GetCachedAttackClip(RigKind, 1);
		AttackMeleeClip = GetCachedAttackClip(RigKind, 2);
	}
}

void FFFDrakeAnimInstanceProxy::TransitionTo(
	const EFFDrakeAnimState NewState,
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

void FFFDrakeAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);

	RefreshClipTable(InAnimInstance);

	CurrentState = EFFDrakeAnimState::Idle;
	PrevState = EFFDrakeAnimState::Idle;
	BlendElapsed = BlendDuration;
	OneShotRemaining = 0.0f;
	ActiveMontageSeq = nullptr;
	PrevMontageSeq = nullptr;
	ActiveMontageTime = 0.0f;
	ActiveMontageWeight = 0.0f;
	bInitializedTracking = false;
	bPlayedDeathSfx = false;
	HurtSfxCooldown = 0.0f;
	IdleRoarCooldown = FMath::FRandRange(10.0f, 24.0f);
	PrevHealth = -1.0f;
	SmoothedFwdSpeed = 0.0f;
	SmoothedRightSpeed = 0.0f;

	if (InAnimInstance && IsValid(Clips[static_cast<int32>(EFFDrakeAnimState::Idle)]))
	{
		const AActor* Owner = InAnimInstance->GetOwningActor();
		const uint32 Seed = GetTypeHash(Owner ? Owner->GetFName() : InAnimInstance->GetFName());
		const float IdleLen = Clips[static_cast<int32>(EFFDrakeAnimState::Idle)]->GetPlayLength();
		CurrentTime = (IdleLen > 0.1f) ? FMath::Fmod(static_cast<float>(Seed % 997) * 0.017f, IdleLen) : 0.0f;
	}
}

void FFFDrakeAnimInstanceProxy::Uninitialize(UAnimInstance* InAnimInstance)
{
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Clips[i] = nullptr;
	}
	AttackSpitClip = nullptr;
	AttackBreathClip = nullptr;
	AttackMeleeClip = nullptr;
	ActiveMontageSeq = nullptr;
	PrevMontageSeq.Reset();
	ActiveMontageTime = 0.0f;
	ActiveMontageWeight = 0.0f;
	FAnimInstanceProxy::Uninitialize(InAnimInstance);
}

void FFFDrakeAnimInstanceProxy::AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector)
{
	FAnimInstanceProxy::AddReferencedObjects(InAnimInstance, Collector);
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Collector.AddReferencedObject(Clips[i]);
	}
	Collector.AddReferencedObject(AttackSpitClip);
	Collector.AddReferencedObject(AttackBreathClip);
	Collector.AddReferencedObject(AttackMeleeClip);
	Collector.AddReferencedObject(ActiveMontageSeq);
}

void FFFDrakeAnimInstanceProxy::CaptureActiveMontage(UAnimInstance* InAnimInstance, const bool bAllowSfx)
{
	ActiveMontageSeq = nullptr;
	ActiveMontageTime = 0.0f;
	ActiveMontageWeight = 0.0f;

	if (!IsValid(InAnimInstance) || CurrentState == EFFDrakeAnimState::Death)
	{
		PrevMontageSeq.Reset();
		return;
	}

	// Capture active AttackSlot UAnimMontage snapshot AFTER UE5's UpdateMontage() has advanced position/weight/notifies.
	// Verify skeleton compatibility before evaluating so mismatched montages never collapse SK_FF_Drake/Hydra bones.
	USkeleton* ExpectedSkeleton = IsValid(Clips[static_cast<int32>(EFFDrakeAnimState::Idle)])
		? Clips[static_cast<int32>(EFFDrakeAnimState::Idle)]->GetSkeleton()
		: nullptr;
	if (const FAnimMontageInstance* ActiveMI = InAnimInstance->GetActiveMontageInstance())
	{
		if (ActiveMI->IsActive() && IsValid(ActiveMI->Montage) && ActiveMI->Montage->SlotAnimTracks.Num() > 0)
		{
			const float MontagePos = FMath::Max(0.0f, ActiveMI->GetPosition());
			const float MontageWeight = FMath::IsFinite(ActiveMI->GetWeight())
				? FMath::Clamp(ActiveMI->GetWeight(), 0.0f, 1.0f)
				: 0.0f;
			const TArray<FAnimSegment>& Segments = ActiveMI->Montage->SlotAnimTracks[0].AnimTrack.AnimSegments;
			for (const FAnimSegment& Seg : Segments)
			{
				const float SegDuration = Seg.GetLength();
				if (MontagePos >= Seg.StartPos && MontagePos <= Seg.StartPos + SegDuration + KINDA_SMALL_NUMBER)
				{
					if (UAnimSequence* Seq = Cast<UAnimSequence>(Seg.GetAnimReference()))
					{
						if (ExpectedSkeleton != nullptr && Seq->GetSkeleton() != ExpectedSkeleton)
						{
							const FString MontageName = ActiveMI->Montage->GetName();
							UAnimSequence* Mapped = AttackSpitClip;
							if (MontageName.Contains(TEXT("Melee"), ESearchCase::IgnoreCase) && IsValid(AttackMeleeClip))
							{
								Mapped = AttackMeleeClip;
							}
							else if ((MontageName.Contains(TEXT("Bomb"), ESearchCase::IgnoreCase) || MontageName.Contains(TEXT("Spread"), ESearchCase::IgnoreCase))
								&& IsValid(AttackBreathClip))
							{
								Mapped = AttackBreathClip;
							}
							if (IsValid(Mapped) && Mapped->GetSkeleton() == ExpectedSkeleton)
							{
								const float MapLen = FMath::Max(Mapped->GetPlayLength(), 0.05f);
								ActiveMontageSeq = Mapped;
								ActiveMontageTime = FMath::Fmod(MontagePos, MapLen);
								ActiveMontageWeight = MontageWeight;
							}
							break;
						}

						const float RawPlayLen = FMath::Max(Seg.AnimEndTime - Seg.AnimStartTime, 0.033f);
						const float ElapsedInSeg = FMath::Max(0.0f, MontagePos - Seg.StartPos) * FMath::Abs(Seg.AnimPlayRate);
						float SampleTime = Seg.AnimStartTime + FMath::Fmod(ElapsedInSeg, RawPlayLen);
						if (Seg.LoopingCount <= 1 && ElapsedInSeg >= RawPlayLen)
						{
							SampleTime = Seg.AnimEndTime;
						}
						ActiveMontageSeq = Seq;
						ActiveMontageTime = FMath::Clamp(SampleTime, 0.0f, Seq->GetPlayLength());
						ActiveMontageWeight = MontageWeight;
						break;
					}
				}
			}
		}
	}

	if (bAllowSfx)
	{
		AActor* Owner = InAnimInstance->GetOwningActor();
		if (IsValid(Owner) && IsValid(ActiveMontageSeq) && ActiveMontageSeq.Get() != PrevMontageSeq.Get())
		{
			const bool bIsHydra = (RigKind == EFFDrakeRigKind::Hydra);
			const float MouthZ = bIsHydra ? 185.0f : 95.0f;
			const FString SeqName = ActiveMontageSeq->GetName();
			if (bIsHydra)
			{
				if (SeqName.Contains(TEXT("Breath")))
				{
					PlayDrakeHydraSfx(Owner, kHydraSfxFireBreath, MouthZ, 1.18f, 0.94f, 1.06f);
				}
				else if (SeqName.Contains(TEXT("Spit")))
				{
					PlayDrakeHydraSfx(Owner, kDrakeSfxSpit, MouthZ, 1.12f, 0.72f, 0.84f);
				}
				else
				{
					PlayDrakeHydraSfx(Owner, kHydraSfxRoar, MouthZ, 1.15f, 0.92f, 1.06f);
				}
			}
			else
			{
				if (SeqName.Contains(TEXT("Spit")) || SeqName.Contains(TEXT("Fire")))
				{
					PlayDrakeHydraSfx(Owner, kDrakeSfxSpit, MouthZ, 1.08f, 0.94f, 1.08f);
				}
				else
				{
					PlayDrakeHydraSfx(Owner, kDrakeSfxRoar, MouthZ, 1.00f, 0.90f, 1.03f);
				}
			}
		}
		PrevMontageSeq = ActiveMontageSeq.Get();
	}
}

void FFFDrakeAnimInstanceProxy::PreEvaluateAnimation(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::PreEvaluateAnimation(InAnimInstance);
	// Refresh montage pointer on Game Thread even if PreUpdate/NativeUpdateAnimation was skipped (e.g. ShouldOnlyTickMontages).
	CaptureActiveMontage(InAnimInstance, false);
}

void FFFDrakeAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, const float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	RefreshClipTable(InAnimInstance);

	if (!InAnimInstance || DeltaSeconds <= 0.0f)
	{
		return;
	}

	const float Dt = FMath::Clamp(DeltaSeconds, 0.0f, 0.15f);
	HurtSfxCooldown = FMath::Max(0.0f, HurtSfxCooldown - Dt);
	AActor* Owner = InAnimInstance->GetOwningActor();
	AFGCreature* Creature = Cast<AFGCreature>(Owner);

	if (!IsValid(Owner))
	{
		CurrentTime = AdvanceClipTime(Clips[static_cast<int32>(CurrentState)], CurrentTime, Dt, 1.0f, IsLoopingState(CurrentState));
		return;
	}

	const bool bIsHydra = (RigKind == EFFDrakeRigKind::Hydra);
	const float MouthZ = bIsHydra ? 185.0f : 95.0f;
	const bool bMontagePlaying = InAnimInstance->IsAnyMontagePlaying();

	const FVector Vel = Owner->GetVelocity();
	const FVector Vel2D(Vel.X, Vel.Y, 0.0f);
	const float RawFwd = FVector::DotProduct(Vel2D, Owner->GetActorForwardVector());
	const float RawRight = FVector::DotProduct(Vel2D, Owner->GetActorRightVector());

	SmoothedFwdSpeed = bInitializedTracking ? FMath::FInterpTo(SmoothedFwdSpeed, RawFwd, Dt, 12.0f) : RawFwd;
	SmoothedRightSpeed = bInitializedTracking ? FMath::FInterpTo(SmoothedRightSpeed, RawRight, Dt, 12.0f) : RawRight;
	const float Speed2D = FMath::Sqrt(SmoothedFwdSpeed * SmoothedFwdSpeed + SmoothedRightSpeed * SmoothedRightSpeed);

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

	// 1. Death overrides everything (and suppresses any active attack montage)
	if (bIsDead)
	{
		ActiveMontageSeq = nullptr;
		ActiveMontageWeight = 0.0f;
		if (CurrentState != EFFDrakeAnimState::Death)
		{
			CurrentPlayRate = 1.0f;
			TransitionTo(EFFDrakeAnimState::Death, 0.14f, true);
			if (!bPlayedDeathSfx)
			{
				bPlayedDeathSfx = true;
				PlayDrakeHydraSfx(
					Owner,
					bIsHydra ? kHydraSfxRoar : kDrakeSfxRoar,
					MouthZ * 0.7f,
					bIsHydra ? 1.15f : 1.05f,
					0.66f,
					0.76f);
			}
		}
	}
	else
	{
		// 2. Hit reaction flinch when not mid-attack montage
		if (bTookDamage)
		{
			if (HurtSfxCooldown <= 0.0f)
			{
				HurtSfxCooldown = 1.35f;
				PlayDrakeHydraSfx(
					Owner,
					bIsHydra ? kHydraSfxRoar : kDrakeSfxRoar,
					MouthZ,
					bIsHydra ? 1.02f : 0.92f,
					bIsHydra ? 0.96f : 0.90f,
					bIsHydra ? 1.08f : 1.04f);
			}
			if (!bMontagePlaying && IsValid(Clips[static_cast<int32>(EFFDrakeAnimState::GetHit)]))
			{
				const float HitLen = Clips[static_cast<int32>(EFFDrakeAnimState::GetHit)]->GetPlayLength();
				OneShotRemaining = FMath::Max(HitLen * 0.72f, 0.35f);
				CurrentPlayRate = 1.25f;
				TransitionTo(EFFDrakeAnimState::GetHit, 0.08f, true);
			}
		}

		if (OneShotRemaining > 0.0f)
		{
			OneShotRemaining = FMath::Max(0.0f, OneShotRemaining - Dt);
		}
		else
		{
			EFFDrakeAnimState Desired = EFFDrakeAnimState::Idle;
			float DesiredRate = 1.0f;
			float BlendSec = 0.18f;

			const float RunThreshold = (RigKind == EFFDrakeRigKind::Hydra) ? 450.0f : 320.0f;
			const float WalkNormSpeed = (RigKind == EFFDrakeRigKind::Hydra) ? 280.0f : 210.0f;
			const float RunNormSpeed = (RigKind == EFFDrakeRigKind::Hydra) ? 580.0f : 430.0f;

			if (Speed2D >= RunThreshold)
			{
				Desired = EFFDrakeAnimState::Run;
				DesiredRate = FMath::Clamp(Speed2D / RunNormSpeed, 0.85f, 1.75f);
				BlendSec = 0.14f;
			}
			else if (Speed2D >= 25.0f)
			{
				const float AbsFwd = FMath::Abs(SmoothedFwdSpeed);
				const float AbsRight = FMath::Abs(SmoothedRightSpeed);
				if (AbsRight > AbsFwd * 1.15f && RigKind == EFFDrakeRigKind::WinglessDrake)
				{
					Desired = (SmoothedRightSpeed > 0.0f) ? EFFDrakeAnimState::StrafeRight : EFFDrakeAnimState::StrafeLeft;
					DesiredRate = FMath::Clamp(Speed2D / WalkNormSpeed, 0.70f, 1.55f);
				}
				else if (SmoothedFwdSpeed < -30.0f)
				{
					Desired = EFFDrakeAnimState::WalkBack;
					DesiredRate = (RigKind == EFFDrakeRigKind::Hydra)
						? -FMath::Clamp(Speed2D / WalkNormSpeed, 0.65f, 1.35f)
						: FMath::Clamp(Speed2D / WalkNormSpeed, 0.70f, 1.45f);
				}
				else
				{
					Desired = EFFDrakeAnimState::Walk;
					DesiredRate = FMath::Clamp(Speed2D / WalkNormSpeed, 0.70f, 1.55f);
				}
				BlendSec = 0.16f;
			}
			else if (YawRateDeg > 22.0f)
			{
				Desired = EFFDrakeAnimState::TurnRight;
				DesiredRate = FMath::Clamp(FMath::Abs(YawRateDeg) / 80.0f, 0.75f, 1.50f);
				BlendSec = 0.16f;
			}
			else if (YawRateDeg < -22.0f)
			{
				Desired = EFFDrakeAnimState::TurnLeft;
				DesiredRate = FMath::Clamp(FMath::Abs(YawRateDeg) / 80.0f, 0.75f, 1.50f);
				BlendSec = 0.16f;
			}
			else
			{
				Desired = EFFDrakeAnimState::Idle;
				DesiredRate = 1.0f;
				BlendSec = 0.22f;
				IdleRoarCooldown -= Dt;
				if (IdleRoarCooldown <= 0.0f && !bMontagePlaying)
				{
					IdleRoarCooldown = FMath::FRandRange(22.0f, 40.0f);
					PlayDrakeHydraSfx(
						Owner,
						bIsHydra ? kHydraSfxRoar : kDrakeSfxRoar,
						MouthZ,
						bIsHydra ? 0.92f : 0.80f,
						0.90f,
						1.06f);
				}
			}

			if (Desired != CurrentState)
			{
				TransitionTo(Desired, BlendSec, !IsLoopingState(Desired));
			}
			CurrentPlayRate = DesiredRate;
		}
	}

	CurrentTime = AdvanceClipTime(
		Clips[static_cast<int32>(CurrentState)],
		CurrentTime,
		Dt,
		CurrentPlayRate,
		IsLoopingState(CurrentState));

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

bool FFFDrakeAnimInstanceProxy::Evaluate(FPoseContext& Output)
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
	const bool bMontageCompatible = IsValid(ActiveMontageSeq)
		&& (TargetSkeleton == nullptr || ActiveMontageSeq->GetSkeleton() == TargetSkeleton);

	// Fast path: full-weight active AttackSlot montage
	if (bMontageCompatible && ActiveMontageWeight >= 0.999f)
	{
		FAnimationPoseData OutPoseData(Output);
		ActiveMontageSeq->GetAnimationPose(OutPoseData, FAnimExtractContext(static_cast<double>(ActiveMontageTime), false));
		SanitizeOutputPose();
		return true;
	}

	UAnimSequence* CurSeq = Clips[static_cast<int32>(CurrentState)];
	if (!IsValid(CurSeq) || (TargetSkeleton != nullptr && CurSeq->GetSkeleton() != TargetSkeleton))
	{
		CurSeq = Clips[static_cast<int32>(EFFDrakeAnimState::Idle)];
	}
	if (!IsValid(CurSeq) || (TargetSkeleton != nullptr && CurSeq->GetSkeleton() != TargetSkeleton))
	{
		Output.ResetToRefPose();
		return true;
	}

	// 1. Evaluate locomotion base pose into Output
	const float RawAlpha = (BlendDuration > KINDA_SMALL_NUMBER)
		? FMath::Clamp(BlendElapsed / BlendDuration, 0.0f, 1.0f)
		: 1.0f;

	UAnimSequence* PrevSeq = Clips[static_cast<int32>(PrevState)];
	const bool bPrevCompatible = IsValid(PrevSeq) && (TargetSkeleton == nullptr || PrevSeq->GetSkeleton() == TargetSkeleton);
	if (RawAlpha >= 0.999f || !bPrevCompatible || PrevState == CurrentState)
	{
		FAnimationPoseData OutPoseData(Output);
		CurSeq->GetAnimationPose(OutPoseData, FAnimExtractContext(static_cast<double>(CurrentTime), false));
	}
	else
	{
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
	}

	// 2. Blend partial-weight AttackSlot montage cleanly over locomotion during blend-in / blend-out
	if (bMontageCompatible && ActiveMontageWeight > 0.001f)
	{
		FCompactPose LocoPose;
		LocoPose.CopyBonesFrom(Output.Pose);
		FBlendedCurve LocoCurve;
		LocoCurve.CopyFrom(Output.Curve);
		UE::Anim::FStackAttributeContainer LocoAttrs;
		FAnimationPoseData LocoPoseData(LocoPose, LocoCurve, LocoAttrs);

		FCompactPose MontagePose;
		FBlendedCurve MontageCurve;
		UE::Anim::FStackAttributeContainer MontageAttrs;
		MontagePose.SetBoneContainer(&Output.Pose.GetBoneContainer());
		MontageCurve.InitFrom(Output.Curve);
		FAnimationPoseData MontagePoseData(MontagePose, MontageCurve, MontageAttrs);
		ActiveMontageSeq->GetAnimationPose(MontagePoseData, FAnimExtractContext(static_cast<double>(ActiveMontageTime), false));

		FAnimationPoseData OutPoseData(Output);
		FAnimationRuntime::BlendTwoPosesTogether(MontagePoseData, LocoPoseData, ActiveMontageWeight, OutPoseData);
	}

	SanitizeOutputPose();
	return true;
}

#if WITH_EDITOR
int32 UFFDrakeAnimInstance::BuildAndSaveCookedAttackMontages()
{
	struct FMontageBuildSpec
	{
		const TCHAR* PackagePath;
		const TCHAR* AssetName;
		const TCHAR* SeqPath;
		float PlayRate;
		int32 LoopCount;
		TArray<float> TriggerTimes;
	};

	const TArray<FMontageBuildSpec> Specs = {
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Drake_Spit"),
			TEXT("AM_FF_Drake_Spit"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Spit.A_FF_Drake_Spit"),
			1.0f, 1, { 0.42f }
		},
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Drake_Rapid"),
			TEXT("AM_FF_Drake_Rapid"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Spit.A_FF_Drake_Spit"),
			1.55f, 3, { 0.27f, 0.91f, 1.56f }
		},
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Drake_Melee"),
			TEXT("AM_FF_Drake_Melee"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Drake_Melee.A_FF_Drake_Melee"),
			1.15f, 1, { 0.45f }
		},
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Hydra_SpitCombo"),
			TEXT("AM_FF_Hydra_SpitCombo"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_SpitCombo.A_FF_Hydra_SpitCombo"),
			1.0f, 1, { 0.32f, 0.68f, 1.04f }
		},
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Hydra_SpreadBreath"),
			TEXT("AM_FF_Hydra_SpreadBreath"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_SpreadBreath.A_FF_Hydra_SpreadBreath"),
			1.65f, 1, { 0.78f }
		},
		{
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/AM_FF_Hydra_Melee"),
			TEXT("AM_FF_Hydra_Melee"),
			TEXT("/FantisFactoryFauna/Creatures/Drakes/Animations/A_FF_Hydra_Melee.A_FF_Hydra_Melee"),
			1.15f, 1, { 0.42f }
		},
	};

	int32 SavedCount = 0;
	for (const FMontageBuildSpec& Spec : Specs)
	{
		UAnimSequence* Seq = LoadObject<UAnimSequence>(nullptr, Spec.SeqPath);
		if (!IsValid(Seq))
		{
			UE_LOG(LogFantisFactory, Error, TEXT("BuildAndSaveCookedAttackMontages: Failed to load AnimSequence '%s'."), Spec.SeqPath);
			continue;
		}
		USkeleton* Skel = Seq->GetSkeleton();
		if (!IsValid(Skel))
		{
			UE_LOG(LogFantisFactory, Error, TEXT("BuildAndSaveCookedAttackMontages: AnimSequence '%s' has no Skeleton."), Spec.SeqPath);
			continue;
		}

		UPackage* Pkg = CreatePackage(Spec.PackagePath);
		if (!IsValid(Pkg))
		{
			UE_LOG(LogFantisFactory, Error, TEXT("BuildAndSaveCookedAttackMontages: Failed to create package '%s'."), Spec.PackagePath);
			continue;
		}
		Pkg->FullyLoad();

		UAnimMontage* Montage = FindObject<UAnimMontage>(Pkg, Spec.AssetName);
		const bool bCreatedNew = !IsValid(Montage);
		if (bCreatedNew)
		{
			Montage = NewObject<UAnimMontage>(Pkg, FName(Spec.AssetName), RF_Public | RF_Standalone);
		}
		if (!IsValid(Montage))
		{
			UE_LOG(LogFantisFactory, Error, TEXT("BuildAndSaveCookedAttackMontages: Failed to construct UAnimMontage '%s'."), Spec.AssetName);
			continue;
		}

		Montage->SetSkeleton(Skel);
		if (Montage->SlotAnimTracks.Num() == 0)
		{
			Montage->SlotAnimTracks.AddDefaulted();
		}
		Montage->SlotAnimTracks.SetNum(1);
		FSlotAnimationTrack& Track = Montage->SlotAnimTracks[0];
		Track.SlotName = FName(TEXT("AttackSlot"));
		Track.AnimTrack.AnimSegments.Reset();

		FAnimSegment NewSeg;
		NewSeg.SetAnimReference(Seq, true);
		NewSeg.AnimPlayRate = Spec.PlayRate;
		NewSeg.LoopingCount = Spec.LoopCount;
		Track.AnimTrack.AnimSegments.Add(NewSeg);

		const float MontageLen = FMath::Max(NewSeg.GetLength(), 0.05f);
		Montage->SetCompositeLength(MontageLen);
		static_cast<UAnimCompositeBase*>(Montage)->UpdateCommonTargetFrameRate();

		Montage->CompositeSections.Reset();
		FCompositeSection DefaultSection;
		DefaultSection.SectionName = FName(TEXT("Default"));
		DefaultSection.Link(Montage, 0.0f);
		DefaultSection.SetTime(0.0f);
		Montage->CompositeSections.Add(DefaultSection);

		Montage->BlendIn.SetBlendTime(0.14f);
		Montage->BlendOut.SetBlendTime(0.18f);
		Montage->BlendOutTriggerTime = -1.0f;

		Montage->AnimNotifyTracks.Reset();
		Montage->AnimNotifyTracks.Add(FAnimNotifyTrack(FName(TEXT("Attack")), FLinearColor::Yellow));
		Montage->Notifies.Reset();

		for (const float T : Spec.TriggerTimes)
		{
			UFGAnimNotify_Attack* AttackNotify = NewObject<UFGAnimNotify_Attack>(Montage);
			FAnimNotifyEvent NewEvent;
			const float ClampedT = FMath::Clamp(T, 0.02f, FMath::Max(MontageLen - 0.02f, 0.05f));
			NewEvent.Link(Montage, ClampedT);
			NewEvent.TriggerTimeOffset = 0.0f;
			NewEvent.TriggerWeightThreshold = 0.0001f;
			NewEvent.NotifyName = FName(TEXT("FGAnimNotify_Attack"));
			NewEvent.Notify = AttackNotify;
			NewEvent.MontageTickType = EMontageNotifyTickType::Queued;
			NewEvent.TrackIndex = 0;
			Montage->Notifies.Add(NewEvent);
		}

		Montage->RefreshCacheData();
		Montage->PostEditChange();
		Montage->MarkPackageDirty();
		if (bCreatedNew)
		{
			FAssetRegistryModule::AssetCreated(Montage);
		}

		const FString PackageFilename = FPackageName::LongPackageNameToFilename(
			Spec.PackagePath, FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		SaveArgs.Error = GError;
		const bool bSaved = UPackage::SavePackage(Pkg, Montage, *PackageFilename, SaveArgs);
		UE_LOG(LogFantisFactory, Log,
			TEXT("BuildAndSaveCookedAttackMontages: %s '%s' (SeqLen=%.3fs, PlayRate=%.2f, Loops=%d, MontageLen=%.3fs, Notifies=%d) -> %s"),
			bSaved ? TEXT("SAVED") : TEXT("FAILED"),
			Spec.AssetName,
			Seq->GetPlayLength(),
			Spec.PlayRate,
			Spec.LoopCount,
			MontageLen,
			Montage->Notifies.Num(),
			*PackageFilename);
		if (bSaved)
		{
			++SavedCount;
		}
	}

	return SavedCount;
}
#endif
