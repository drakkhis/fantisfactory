#include "Creatures/FFHatcherAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Creature/Enemy/FGCrabHatcher.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"

namespace
{
constexpr int32 kHatcherClipCount = static_cast<int32>(EFFHatcherAnimState::Count);

const TCHAR* const kHatcherAnimPaths[kHatcherClipCount] = {
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Idle.A_FF_WyvernNest_Idle"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Open.A_FF_WyvernNest_Open"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_OpenIdle.A_FF_WyvernNest_OpenIdle"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Spawn.A_FF_WyvernNest_Spawn"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Close.A_FF_WyvernNest_Close"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Hit.A_FF_WyvernNest_Hit"),
	TEXT("/FantisFactoryFauna/Creatures/Wyverns/Animations/A_FF_WyvernNest_Death.A_FF_WyvernNest_Death"),
};

TWeakObjectPtr<UAnimSequence> GGlobalHatcherClips[kHatcherClipCount];

constexpr const TCHAR* kWyvernNestSfxWake  = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_WyvernNest_Wake_01.SW_FF_WyvernNest_Wake_01");
constexpr const TCHAR* kWyvernNestSfxSpawn = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_WyvernNest_Spawn_01.SW_FF_WyvernNest_Spawn_01");
constexpr const TCHAR* kWyvernNestSfxDeath = TEXT("/FantisFactoryMedia/Audio/SFX/Creatures/SW_FF_WyvernNest_Death_01.SW_FF_WyvernNest_Death_01");

void PlayWyvernNestSfx(
	AActor* Owner,
	const TCHAR* AssetPath,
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
		const FVector Loc = Owner->GetActorLocation() + FVector(0.0f, 0.0f, 85.0f);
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
	(void)Owner; (void)AssetPath; (void)Gain; (void)PitchMin; (void)PitchMax;
#endif
}

bool ReadBoolProp(const UObject* Obj, const TCHAR* PropName, const bool DefaultVal)
{
	if (!IsValid(Obj))
	{
		return DefaultVal;
	}
	if (const FBoolProperty* Prop = FindFProperty<FBoolProperty>(Obj->GetClass(), PropName))
	{
		return Prop->GetPropertyValue_InContainer(Obj);
	}
	return DefaultVal;
}

int32 ReadIntProp(const UObject* Obj, const TCHAR* PropName, const int32 DefaultVal)
{
	if (!IsValid(Obj))
	{
		return DefaultVal;
	}
	if (const FIntProperty* Prop = FindFProperty<FIntProperty>(Obj->GetClass(), PropName))
	{
		return Prop->GetPropertyValue_InContainer(Obj);
	}
	return DefaultVal;
}

void SanitizePose(FPoseContext& Output)
{
	const FBoneContainer& RequiredBones = Output.Pose.GetBoneContainer();
	const TArray<FTransform>& RefPose = RequiredBones.GetRefPoseArray();
	for (FCompactPoseBoneIndex BoneIdx : Output.Pose.ForEachBoneIndex())
	{
		FTransform& T = Output.Pose[BoneIdx];
		const FVector Scale = T.GetScale3D();
		if (!T.IsValid() || Scale.GetMin() < 0.05f || Scale.GetMax() > 50.0f)
		{
			const FMeshPoseBoneIndex MeshIdx = RequiredBones.MakeMeshPoseIndex(BoneIdx);
			if (RefPose.IsValidIndex(MeshIdx.GetInt()))
			{
				T = RefPose[MeshIdx.GetInt()];
			}
			else
			{
				T = FTransform::Identity;
			}
		}
	}
	Output.Pose.NormalizeRotations();
}
} // namespace

UFFHatcherAnimInstance::UFFHatcherAnimInstance()
	: Proxy(this)
{
}

bool UFFHatcherAnimInstance::LoadAllHatcherAnims(TArray<UAnimSequence*>& OutClips)
{
	OutClips.SetNumZeroed(kHatcherClipCount);
	bool bHasIdle = false;
	for (int32 i = 0; i < kHatcherClipCount; ++i)
	{
		if (!GGlobalHatcherClips[i].IsValid())
		{
			if (UAnimSequence* Loaded = LoadObject<UAnimSequence>(nullptr, kHatcherAnimPaths[i]))
			{
				FFantisFactoryModule::KeepAssetAlive(Loaded);
				GGlobalHatcherClips[i] = Loaded;
			}
		}
		OutClips[i] = GGlobalHatcherClips[i].Get();
		if (i == static_cast<int32>(EFFHatcherAnimState::Idle) && IsValid(OutClips[i]))
		{
			bHasIdle = true;
		}
	}
	return bHasIdle;
}

UAnimSequence* UFFHatcherAnimInstance::GetClip(const EFFHatcherAnimState State) const
{
	const int32 Idx = static_cast<int32>(State);
	if (CachedClips.IsValidIndex(Idx))
	{
		return CachedClips[Idx].Get();
	}
	return nullptr;
}

FAnimInstanceProxy* UFFHatcherAnimInstance::CreateAnimInstanceProxy()
{
	return &Proxy;
}

void UFFHatcherAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* /*InProxy*/)
{
}

bool FFFHatcherAnimInstanceProxy::IsLoopingState(const EFFHatcherAnimState State)
{
	return State == EFFHatcherAnimState::Idle || State == EFFHatcherAnimState::OpenIdle;
}

float FFFHatcherAnimInstanceProxy::AdvanceClipTime(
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
	const float Len = Seq->GetPlayLength();
	if (Len <= KINDA_SMALL_NUMBER)
	{
		return 0.0f;
	}
	float Next = Time + DeltaSeconds * PlayRate;
	if (bLoop)
	{
		Next = FMath::Fmod(Next, Len);
		if (Next < 0.0f)
		{
			Next += Len;
		}
		return Next;
	}
	return FMath::Clamp(Next, 0.0f, Len);
}

void FFFHatcherAnimInstanceProxy::TransitionTo(
	const EFFHatcherAnimState NewState,
	const float InBlendDuration,
	const bool bResetTime)
{
	if (NewState == CurrentState && !bResetTime)
	{
		return;
	}
	PrevState = CurrentState;
	PrevTime = CurrentTime;
	CurrentState = NewState;
	CurrentTime = 0.0f;
	BlendDuration = FMath::Max(0.01f, InBlendDuration);
	BlendElapsed = 0.0f;
}

void FFFHatcherAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);

	TArray<UAnimSequence*> Loaded;
	UFFHatcherAnimInstance::LoadAllHatcherAnims(Loaded);
	if (UFFHatcherAnimInstance* HatcherAnim = Cast<UFFHatcherAnimInstance>(InAnimInstance))
	{
		HatcherAnim->CachedClips.SetNumZeroed(kNumStates);
		for (int32 i = 0; i < kNumStates; ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i] : nullptr;
			HatcherAnim->CachedClips[i] = Clips[i];
		}
	}

	CurrentState = EFFHatcherAnimState::Idle;
	PrevState = EFFHatcherAnimState::Idle;
	CurrentTime = FMath::FRandRange(0.0f, 1.8f);
	PrevTime = CurrentTime;
	BlendElapsed = 1.0f;
	OneShotRemaining = 0.0f;
	SpawnSfxCooldown = 0.0f;
	WakeSfxCooldown = 0.0f;
	bInitializedTracking = false;
	bPlayedDeathSfx = false;

	if (AActor* Owner = InAnimInstance ? InAnimInstance->GetOwningActor() : nullptr)
	{
		bIsEliteNest = Owner->GetClass()->GetName().Contains(TEXT("BigCrabHatcher"), ESearchCase::IgnoreCase);
	}
}

void FFFHatcherAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, const float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	const float Dt = FMath::Clamp(DeltaSeconds, 0.0f, 0.25f);
	SpawnSfxCooldown = FMath::Max(0.0f, SpawnSfxCooldown - Dt);
	WakeSfxCooldown = FMath::Max(0.0f, WakeSfxCooldown - Dt);

	AFGCrabHatcher* Hatcher = InAnimInstance ? Cast<AFGCrabHatcher>(InAnimInstance->GetOwningActor()) : nullptr;
	if (!IsValid(Hatcher))
	{
		CurrentTime = AdvanceClipTime(Clips[static_cast<int32>(CurrentState)], CurrentTime, Dt, 1.0f, true);
		return;
	}

	// Keep the rigged Wyvern Nest visible and the vanilla dormant SM_CrabHatcher_closed_01 permanently hidden,
	// even if Char_CrabHatcher Blueprint toggles visibility on OnHatcherClosed / RespawnHatcher.
	if (USkeletalMeshComponent* Skel = InAnimInstance->GetSkelMeshComponent())
	{
		if (!Skel->IsVisible() || Skel->bHiddenInGame)
		{
			Skel->SetHiddenInGame(false, true);
			Skel->SetVisibility(true, true);
		}
	}
	TArray<UStaticMeshComponent*> StaticMeshes;
	Hatcher->GetComponents<UStaticMeshComponent>(StaticMeshes);
	for (UStaticMeshComponent* SM : StaticMeshes)
	{
		if (IsValid(SM) && (SM->IsVisible() || !SM->bHiddenInGame))
		{
			SM->SetVisibility(false, true);
			SM->SetHiddenInGame(true, true);
			SM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}

	const float Health = Hatcher->mCurrentHealth;
	const bool bTriggered = ReadBoolProp(Hatcher, TEXT("mTriggered"), false);
	const int32 WaveSpawned = ReadIntProp(Hatcher, TEXT("mCurrentWaveSpawnedCount"), 0);
	const int32 LiveBabies = ReadIntProp(Hatcher, TEXT("mCurrentlySpawnedBabies"), 0);
	const int32 SpawnCounter = WaveSpawned + LiveBabies * 100;

	if (!bInitializedTracking)
	{
		PrevHealth = Health;
		PrevSpawnCount = SpawnCounter;
		bInitializedTracking = true;
		if (Health <= 0.0f)
		{
			CurrentState = EFFHatcherAnimState::Death;
			CurrentTime = Clips[static_cast<int32>(EFFHatcherAnimState::Death)]
				? Clips[static_cast<int32>(EFFHatcherAnimState::Death)]->GetPlayLength()
				: 0.0f;
			bPlayedDeathSfx = true;
		}
		else if (bTriggered)
		{
			CurrentState = EFFHatcherAnimState::OpenIdle;
		}
		else
		{
			CurrentState = EFFHatcherAnimState::Idle;
		}
		PrevState = CurrentState;
		BlendElapsed = BlendDuration;
	}

	const float PitchLow = bIsEliteNest ? 0.80f : 0.94f;
	const float PitchHigh = bIsEliteNest ? 0.92f : 1.06f;

	// 1. Death / Respawn handling
	if (Health <= 0.0f)
	{
		if (CurrentState != EFFHatcherAnimState::Death)
		{
			TransitionTo(EFFHatcherAnimState::Death, 0.14f, true);
			OneShotRemaining = 0.0f;
		}
		if (!bPlayedDeathSfx)
		{
			bPlayedDeathSfx = true;
			PlayWyvernNestSfx(Hatcher, kWyvernNestSfxDeath, bIsEliteNest ? 1.18f : 1.00f, PitchLow, PitchHigh);
		}
	}
	else if (CurrentState == EFFHatcherAnimState::Death)
	{
		// Respawned
		bPlayedDeathSfx = false;
		TransitionTo(bTriggered ? EFFHatcherAnimState::OpenIdle : EFFHatcherAnimState::Idle, 0.25f, true);
	}
	else
	{
		const bool bTookHit = (PrevHealth > 0.0f) && (Health < PrevHealth - 0.1f);
		const bool bJustSpawned = (SpawnCounter != PrevSpawnCount)
			&& ((WaveSpawned > (PrevSpawnCount % 100)) || (LiveBabies > (PrevSpawnCount / 100)));

		if (bTookHit)
		{
			TransitionTo(EFFHatcherAnimState::Hit, 0.08f, true);
			UAnimSequence* HitSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Hit)];
			OneShotRemaining = IsValid(HitSeq) ? HitSeq->GetPlayLength() : 0.55f;
		}
		else if (bJustSpawned)
		{
			TransitionTo(EFFHatcherAnimState::Spawn, 0.10f, true);
			UAnimSequence* SpawnSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Spawn)];
			OneShotRemaining = IsValid(SpawnSeq) ? SpawnSeq->GetPlayLength() : 0.95f;
			if (SpawnSfxCooldown <= 0.0f)
			{
				SpawnSfxCooldown = 0.55f;
				PlayWyvernNestSfx(Hatcher, kWyvernNestSfxSpawn, bIsEliteNest ? 1.25f : 1.05f, PitchLow, PitchHigh);
			}
		}
		else if (OneShotRemaining > 0.0f)
		{
			OneShotRemaining = FMath::Max(0.0f, OneShotRemaining - Dt);
			if (OneShotRemaining <= 0.0f)
			{
				if (CurrentState == EFFHatcherAnimState::Close)
				{
					TransitionTo(EFFHatcherAnimState::Idle, 0.20f, false);
				}
				else
				{
					TransitionTo(bTriggered ? EFFHatcherAnimState::OpenIdle : EFFHatcherAnimState::Close, 0.18f, true);
					if (!bTriggered)
					{
						UAnimSequence* CloseSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Close)];
						OneShotRemaining = IsValid(CloseSeq) ? CloseSeq->GetPlayLength() : 1.15f;
					}
				}
			}
		}
		else
		{
			if (bTriggered && (CurrentState == EFFHatcherAnimState::Idle || CurrentState == EFFHatcherAnimState::Close))
			{
				TransitionTo(EFFHatcherAnimState::Open, 0.15f, true);
				UAnimSequence* OpenSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Open)];
				OneShotRemaining = IsValid(OpenSeq) ? OpenSeq->GetPlayLength() : 1.15f;
				if (WakeSfxCooldown <= 0.0f)
				{
					WakeSfxCooldown = 1.5f;
					PlayWyvernNestSfx(Hatcher, kWyvernNestSfxWake, bIsEliteNest ? 1.15f : 0.98f, PitchLow, PitchHigh);
				}
			}
			else if (!bTriggered && (CurrentState == EFFHatcherAnimState::Open || CurrentState == EFFHatcherAnimState::OpenIdle))
			{
				TransitionTo(EFFHatcherAnimState::Close, 0.18f, true);
				UAnimSequence* CloseSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Close)];
				OneShotRemaining = IsValid(CloseSeq) ? CloseSeq->GetPlayLength() : 1.15f;
			}
		}
	}

	PrevHealth = Health;
	PrevSpawnCount = SpawnCounter;

	CurrentTime = AdvanceClipTime(
		Clips[static_cast<int32>(CurrentState)],
		CurrentTime,
		Dt,
		1.0f,
		IsLoopingState(CurrentState));

	if (BlendElapsed < BlendDuration)
	{
		BlendElapsed = FMath::Min(BlendDuration, BlendElapsed + Dt);
		PrevTime = AdvanceClipTime(
			Clips[static_cast<int32>(PrevState)],
			PrevTime,
			Dt,
			1.0f,
			IsLoopingState(PrevState));
	}
}

bool FFFHatcherAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	UAnimSequence* CurClip = Clips[static_cast<int32>(CurrentState)];
	if (!IsValid(CurClip))
	{
		CurClip = Clips[static_cast<int32>(EFFHatcherAnimState::Idle)];
	}
	if (!IsValid(CurClip))
	{
		Output.ResetToRefPose();
		return true;
	}

	const bool bBlending = (PrevState != CurrentState) && (BlendElapsed < BlendDuration);
	UAnimSequence* OldClip = bBlending ? Clips[static_cast<int32>(PrevState)] : nullptr;

	if (bBlending && IsValid(OldClip))
	{
		const float Alpha = FMath::SmoothStep(0.0f, 1.0f, FMath::Clamp(BlendElapsed / FMath::Max(BlendDuration, 0.01f), 0.0f, 1.0f));
		FPoseContext PoseA(Output.AnimInstanceProxy);
		FPoseContext PoseB(Output.AnimInstanceProxy);

		FAnimationPoseData DataA(PoseA);
		OldClip->GetAnimationPose(DataA, FAnimExtractContext(static_cast<double>(PrevTime), false));

		FAnimationPoseData DataB(PoseB);
		CurClip->GetAnimationPose(DataB, FAnimExtractContext(static_cast<double>(CurrentTime), false));

		FAnimationPoseData OutData(Output);
		FAnimationRuntime::BlendTwoPosesTogether(
			FAnimationPoseData(PoseA),
			FAnimationPoseData(PoseB),
			1.0f - Alpha,
			OutData);
	}
	else
	{
		FAnimationPoseData OutData(Output);
		CurClip->GetAnimationPose(OutData, FAnimExtractContext(static_cast<double>(CurrentTime), false));
	}

	SanitizePose(Output);
	return true;
}
