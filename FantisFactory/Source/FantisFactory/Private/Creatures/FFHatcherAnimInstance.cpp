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
#include "TimerManager.h"
#include "UObject/UnrealType.h"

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

void CallHatcherVoidFn(AActor* Hatcher, const FName FuncName)
{
	if (!IsValid(Hatcher))
	{
		return;
	}
	UFunction* Fn = Hatcher->FindFunction(FuncName);
	if (!Fn)
	{
		return;
	}
	if (Fn->ParmsSize == 0)
	{
		Hatcher->ProcessEvent(Fn, nullptr);
		return;
	}
	TArray<uint8> Parms;
	Parms.SetNumZeroed(Fn->ParmsSize);
	Fn->InitializeStruct(Parms.GetData());
	Hatcher->ProcessEvent(Fn, Parms.GetData());
	Fn->DestroyStruct(Parms.GetData());
}

void CallHatcherBoolFn(AActor* Hatcher, const FName FuncName, const TCHAR* ParamName, const bool bValue)
{
	if (!IsValid(Hatcher))
	{
		return;
	}
	UFunction* Fn = Hatcher->FindFunction(FuncName);
	if (!Fn || Fn->ParmsSize == 0)
	{
		return;
	}
	TArray<uint8> Parms;
	Parms.SetNumZeroed(Fn->ParmsSize);
	Fn->InitializeStruct(Parms.GetData());
	if (FBoolProperty* BoolProp = FindFProperty<FBoolProperty>(Fn, ParamName))
	{
		BoolProp->SetPropertyValue_InContainer(Parms.GetData(), bValue);
	}
	else
	{
		for (TFieldIterator<FBoolProperty> It(Fn); It; ++It)
		{
			if (It->HasAnyPropertyFlags(CPF_Parm) && !It->HasAnyPropertyFlags(CPF_ReturnParm))
			{
				It->SetPropertyValue_InContainer(Parms.GetData(), bValue);
				break;
			}
		}
	}
	Hatcher->ProcessEvent(Fn, Parms.GetData());
	Fn->DestroyStruct(Parms.GetData());
}

void ModifyHatcherDelegate(UObject* Target, const TCHAR* PropName, UObject* Listener, const FName FuncName, const bool bAdd)
{
	if (!IsValid(Target) || !IsValid(Listener))
	{
		return;
	}
	if (FMulticastDelegateProperty* Prop = FindFProperty<FMulticastDelegateProperty>(Target->GetClass(), PropName))
	{
		FScriptDelegate Del;
		Del.BindUFunction(Listener, FuncName);
		void* PropPtr = Prop->ContainerPtrToValuePtr<void>(Target);
		if (bAdd)
		{
			Prop->AddDelegate(Del, Target, PropPtr);
		}
		else
		{
			Prop->RemoveDelegate(Del, Target, PropPtr);
		}
	}
}

void HideVanillaStaticMeshes(AActor* Hatcher)
{
	if (!IsValid(Hatcher))
	{
		return;
	}
	TArray<UStaticMeshComponent*> StaticMeshes;
	Hatcher->GetComponents<UStaticMeshComponent>(StaticMeshes);
	for (UStaticMeshComponent* SM : StaticMeshes)
	{
		if (IsValid(SM))
		{
			if (SM->GetStaticMesh() != nullptr)
			{
				SM->SetStaticMesh(nullptr);
			}
			if (SM->IsVisible() || !SM->bHiddenInGame || SM->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
			{
				SM->SetVisibility(false, false);
				SM->SetHiddenInGame(true, false);
				SM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			}
		}
	}
}

void ShowAliveSkeletalNest(USkeletalMeshComponent* Skel)
{
	if (!IsValid(Skel))
	{
		return;
	}
	if (!Skel->IsVisible() || Skel->bHiddenInGame)
	{
		Skel->SetHiddenInGame(false, false);
		Skel->SetVisibility(true, false);
	}
	if (Skel->GetCollisionEnabled() != ECollisionEnabled::QueryAndPhysics)
	{
		Skel->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}
	Skel->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (!Skel->IsComponentTickEnabled())
	{
		Skel->SetComponentTickEnabled(true);
	}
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

void UFFHatcherAnimInstance::EnsureBoundToHatcher(AFGCrabHatcher* Hatcher)
{
	if (BoundHatcher.Get() == Hatcher && IsValid(Hatcher))
	{
		return;
	}
	UnbindFromHatcher();
	if (!IsValid(Hatcher))
	{
		return;
	}
	ModifyHatcherDelegate(Hatcher, TEXT("OnSpawnedBaby"), this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherSpawnBaby), true);
	ModifyHatcherDelegate(Hatcher, TEXT("OnDeath"),       this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherDeath),     true);
	ModifyHatcherDelegate(Hatcher, TEXT("OnHit"),         this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherHit),       true);
	ModifyHatcherDelegate(Hatcher, TEXT("OnRespawned"),   this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherRespawned), true);
	BoundHatcher = Hatcher;
}

void UFFHatcherAnimInstance::UnbindFromHatcher()
{
	if (AFGCrabHatcher* Prev = BoundHatcher.Get(); IsValid(Prev))
	{
		ModifyHatcherDelegate(Prev, TEXT("OnSpawnedBaby"), this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherSpawnBaby), false);
		ModifyHatcherDelegate(Prev, TEXT("OnDeath"),       this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherDeath),     false);
		ModifyHatcherDelegate(Prev, TEXT("OnHit"),         this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherHit),       false);
		ModifyHatcherDelegate(Prev, TEXT("OnRespawned"),   this, GET_FUNCTION_NAME_CHECKED(UFFHatcherAnimInstance, HandleHatcherRespawned), false);
	}
	BoundHatcher.Reset();
}

void UFFHatcherAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		EnsureBoundToHatcher(Hatcher);
	}
}

void UFFHatcherAnimInstance::NativeBeginPlay()
{
	Super::NativeBeginPlay();
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		EnsureBoundToHatcher(Hatcher);
		if (UWorld* World = Hatcher->GetWorld())
		{
			// Run one frame after Char_CrabHatcher::ReceiveBeginPlay finishes SelectVisibleMesh(mTriggered)
			// so alive dormant nests keep our rigged SK_FF_WyvernNest visible/solid/ticking (server + client)
			// while already-dead nests from a save stay completely hidden.
			TWeakObjectPtr<UFFHatcherAnimInstance> WeakThis(this);
			World->GetTimerManager().SetTimerForNextTick([WeakThis]()
			{
				if (UFFHatcherAnimInstance* Self = WeakThis.Get(); IsValid(Self))
				{
					Self->PostBeginPlaySync();
				}
			});
		}
	}
}

void UFFHatcherAnimInstance::PostBeginPlaySync()
{
	AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor());
	USkeletalMeshComponent* Skel = GetSkelMeshComponent();
	if (!IsValid(Hatcher) || !IsValid(Skel))
	{
		return;
	}
	EnsureBoundToHatcher(Hatcher);
	HideVanillaStaticMeshes(Hatcher);

	if (Hatcher->mCurrentHealth <= 0.0f)
	{
		Proxy.FinishDeathHide(Hatcher, Skel);
	}
	else if (!Hatcher->IsHidden())
	{
		ShowAliveSkeletalNest(Skel);
	}
}

void UFFHatcherAnimInstance::NativeUninitializeAnimation()
{
	UnbindFromHatcher();
	Super::NativeUninitializeAnimation();
}

void UFFHatcherAnimInstance::BeginDestroy()
{
	UnbindFromHatcher();
	Super::BeginDestroy();
}

void UFFHatcherAnimInstance::HandleHatcherSpawnBaby()
{
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		Proxy.NotifySpawnRequested(Hatcher, GetSkelMeshComponent());
	}
}

void UFFHatcherAnimInstance::HandleHatcherDeath()
{
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		Proxy.NotifyDeath(Hatcher, GetSkelMeshComponent());
	}
}

void UFFHatcherAnimInstance::HandleHatcherHit()
{
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		Proxy.NotifyHit(Hatcher);
	}
}

void UFFHatcherAnimInstance::HandleHatcherRespawned()
{
	if (AFGCrabHatcher* Hatcher = Cast<AFGCrabHatcher>(GetOwningActor()))
	{
		Proxy.NotifyRespawned(Hatcher, GetSkelMeshComponent());
	}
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

void FFFHatcherAnimInstanceProxy::BeginSpawnSequence(AFGCrabHatcher* Hatcher)
{
	bPendingSpawnAnim = false;
	TransitionTo(EFFHatcherAnimState::Spawn, 0.10f, true);
	UAnimSequence* SpawnSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Spawn)];
	const float SpawnLen = IsValid(SpawnSeq) ? SpawnSeq->GetPlayLength() : 1.0f;
	OneShotRemaining = SpawnLen;
	// Fire Char_CrabHatcher::StartSpawningBabies() right at the egg-heave burst crest (~65% through clip),
	// mirroring CrabHatcher_Spawn's OnSpawnBabies AnimNotify.
	bSpawnNotifyPending = true;
	SpawnNotifyCountdown = FMath::Clamp(SpawnLen * 0.65f, 0.25f, 0.90f);

	if (SpawnSfxCooldown <= 0.0f && IsValid(Hatcher))
	{
		SpawnSfxCooldown = 0.55f;
		const float PitchLow = bIsEliteNest ? 0.80f : 0.94f;
		const float PitchHigh = bIsEliteNest ? 0.92f : 1.06f;
		PlayWyvernNestSfx(Hatcher, kWyvernNestSfxSpawn, bIsEliteNest ? 1.25f : 1.05f, PitchLow, PitchHigh);
	}
}

void FFFHatcherAnimInstanceProxy::BeginDeathSequence(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel, const bool bPlayEffects)
{
	bPendingSpawnAnim = false;
	bSpawnNotifyPending = false;
	SpawnNotifyCountdown = 0.0f;
	OneShotRemaining = 0.0f;

	// Immediately disable collision on death so dropped Hatcher Remains are lootable and shots don't hit a dead nest.
	if (IsValid(Hatcher))
	{
		Hatcher->SetActorEnableCollision(false);
	}
	if (IsValid(Skel))
	{
		Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	if (!bPlayEffects)
	{
		FinishDeathHide(Hatcher, Skel);
		return;
	}

	if (CurrentState != EFFHatcherAnimState::Death)
	{
		TransitionTo(EFFHatcherAnimState::Death, 0.12f, true);
	}
	if (IsValid(Skel))
	{
		Skel->SetHiddenInGame(false, false);
		Skel->SetVisibility(true, false);
		Skel->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Skel->SetComponentTickEnabled(true);
	}

	if (!bPlayedDeathSfx)
	{
		bPlayedDeathSfx = true;
		const float PitchLow = bIsEliteNest ? 0.80f : 0.94f;
		const float PitchHigh = bIsEliteNest ? 0.92f : 1.06f;
		PlayWyvernNestSfx(Hatcher, kWyvernNestSfxDeath, bIsEliteNest ? 1.18f : 1.00f, PitchLow, PitchHigh);
	}

	if (!bHasHiddenAfterDeath && !bPendingDeathHide)
	{
		UAnimSequence* DeathSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Death)];
		const float DeathLen = IsValid(DeathSeq) ? DeathSeq->GetPlayLength() : 1.40f;
		bPendingDeathHide = true;
		DeathHideCountdown = DeathLen + 0.15f;
	}
}

void FFFHatcherAnimInstanceProxy::FinishDeathHide(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel)
{
	bPendingSpawnAnim = false;
	bSpawnNotifyPending = false;
	SpawnNotifyCountdown = 0.0f;
	bPendingDeathHide = false;
	DeathHideCountdown = 0.0f;
	bHasHiddenAfterDeath = true;
	bPlayedDeathSfx = true;
	CurrentState = EFFHatcherAnimState::Death;
	PrevState = EFFHatcherAnimState::Death;
	if (UAnimSequence* DeathSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Death)])
	{
		CurrentTime = DeathSeq->GetPlayLength();
		PrevTime = CurrentTime;
	}

	if (IsValid(Skel))
	{
		Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Skel->SetHiddenInGame(true, false);
		Skel->SetVisibility(false, false);
	}
	HideVanillaStaticMeshes(Hatcher);

	// Mirror BP_CrabHatcher_Anim::AnimNotify_OnDeathAnimationFinished:
	// SetHatcherVisibility(false) disables actor collision & hides the actor; SetTickEnabled(false) stops ticking until respawn.
	CallHatcherBoolFn(Hatcher, TEXT("SetHatcherVisibility"), TEXT("NewVisibility"), false);
	CallHatcherBoolFn(Hatcher, TEXT("SetTickEnabled"), TEXT("Enable"), false);
}

void FFFHatcherAnimInstanceProxy::NotifySpawnRequested(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel)
{
	if (!IsValid(Hatcher) || Hatcher->mCurrentHealth <= 0.0f)
	{
		return;
	}
	bPendingSpawnAnim = true;
	HideVanillaStaticMeshes(Hatcher);
	ShowAliveSkeletalNest(Skel);
}

void FFFHatcherAnimInstanceProxy::NotifyDeath(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel)
{
	if (!IsValid(Hatcher))
	{
		return;
	}
	bInitializedTracking = true;
	PrevHealth = 0.0f;
	BeginDeathSequence(Hatcher, Skel, /*bPlayEffects=*/!bHasHiddenAfterDeath);
}

void FFFHatcherAnimInstanceProxy::NotifyHit(AFGCrabHatcher* Hatcher)
{
	if (!IsValid(Hatcher) || Hatcher->mCurrentHealth <= 0.0f)
	{
		return;
	}
	// Play recoil shudder while preserving any active bPendingSpawnAnim / bSpawnNotifyPending
	// so taking damage mid-spawn never cancels StartSpawningBabies()!
	TransitionTo(EFFHatcherAnimState::Hit, 0.08f, true);
	UAnimSequence* HitSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Hit)];
	OneShotRemaining = IsValid(HitSeq) ? HitSeq->GetPlayLength() : 0.55f;
}

void FFFHatcherAnimInstanceProxy::NotifyRespawned(AFGCrabHatcher* Hatcher, USkeletalMeshComponent* Skel)
{
	if (!IsValid(Hatcher))
	{
		return;
	}
	bPlayedDeathSfx = false;
	bPendingDeathHide = false;
	DeathHideCountdown = 0.0f;
	bHasHiddenAfterDeath = false;
	bPendingSpawnAnim = false;
	bSpawnNotifyPending = false;
	SpawnNotifyCountdown = 0.0f;
	OneShotRemaining = 0.0f;
	PrevHealth = Hatcher->mCurrentHealth;
	bInitializedTracking = true;

	HideVanillaStaticMeshes(Hatcher);
	ShowAliveSkeletalNest(Skel);
	TransitionTo(EFFHatcherAnimState::Idle, 0.25f, true);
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
	bPendingSpawnAnim = false;
	bSpawnNotifyPending = false;
	SpawnNotifyCountdown = 0.0f;
	bPendingDeathHide = false;
	bHasHiddenAfterDeath = false;
	DeathHideCountdown = 0.0f;
	bInitializedTracking = false;
	bPlayedDeathSfx = false;

	if (AActor* Owner = InAnimInstance ? InAnimInstance->GetOwningActor() : nullptr)
	{
		bIsEliteNest = Owner->GetClass()->GetName().Contains(TEXT("BigCrabHatcher"), ESearchCase::IgnoreCase);
	}
}

void FFFHatcherAnimInstanceProxy::Uninitialize(UAnimInstance* InAnimInstance)
{
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Clips[i] = nullptr;
	}
	FAnimInstanceProxy::Uninitialize(InAnimInstance);
}

void FFFHatcherAnimInstanceProxy::AddReferencedObjects(UAnimInstance* InAnimInstance, FReferenceCollector& Collector)
{
	FAnimInstanceProxy::AddReferencedObjects(InAnimInstance, Collector);
	for (int32 i = 0; i < kNumStates; ++i)
	{
		Collector.AddReferencedObject(Clips[i]);
	}
}

void FFFHatcherAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, const float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	// Reload clips if FantisFactoryFauna finished mounting after initial Initialize()
	if (!IsValid(Clips[static_cast<int32>(EFFHatcherAnimState::Idle)]))
	{
		TArray<UAnimSequence*> Loaded;
		UFFHatcherAnimInstance::LoadAllHatcherAnims(Loaded);
		UFFHatcherAnimInstance* HatcherAnim = Cast<UFFHatcherAnimInstance>(InAnimInstance);
		if (HatcherAnim)
		{
			HatcherAnim->CachedClips.SetNumZeroed(kNumStates);
		}
		for (int32 i = 0; i < kNumStates; ++i)
		{
			Clips[i] = Loaded.IsValidIndex(i) ? Loaded[i] : nullptr;
			if (HatcherAnim)
			{
				HatcherAnim->CachedClips[i] = Clips[i];
			}
		}
	}

	const float Dt = FMath::Clamp(DeltaSeconds, 0.0f, 0.25f);
	SpawnSfxCooldown = FMath::Max(0.0f, SpawnSfxCooldown - Dt);
	WakeSfxCooldown = FMath::Max(0.0f, WakeSfxCooldown - Dt);

	UFFHatcherAnimInstance* HatcherAnim = Cast<UFFHatcherAnimInstance>(InAnimInstance);
	AFGCrabHatcher* Hatcher = InAnimInstance ? Cast<AFGCrabHatcher>(InAnimInstance->GetOwningActor()) : nullptr;
	USkeletalMeshComponent* Skel = InAnimInstance ? InAnimInstance->GetSkelMeshComponent() : nullptr;
	if (!IsValid(Hatcher))
	{
		CurrentTime = AdvanceClipTime(Clips[static_cast<int32>(CurrentState)], CurrentTime, Dt, 1.0f, true);
		return;
	}

	if (HatcherAnim)
	{
		HatcherAnim->EnsureBoundToHatcher(Hatcher);
	}

	HideVanillaStaticMeshes(Hatcher);

	const float Health = Hatcher->mCurrentHealth;
	const bool bTriggered = ReadBoolProp(Hatcher, TEXT("mTriggered"), false);
	const bool bNewWavePending = ReadBoolProp(Hatcher, TEXT("mNewWavePending"), false);

	if (!bInitializedTracking)
	{
		PrevHealth = Health;
		bInitializedTracking = true;
		if (Health <= 0.0f)
		{
			// Already dead when loaded from save or streamed in: keep hidden with zero collision/SFX.
			FinishDeathHide(Hatcher, Skel);
			return;
		}
		if (bTriggered)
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

	// 1. Death / Hide-after-collapse / Respawn handling
	if (Health <= 0.0f)
	{
		if (bHasHiddenAfterDeath)
		{
			// Ensure dead nest remains hidden if anything toggled it back
			if (IsValid(Skel) && (Skel->IsVisible() || !Skel->bHiddenInGame))
			{
				Skel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Skel->SetHiddenInGame(true, false);
				Skel->SetVisibility(false, false);
			}
			return;
		}

		if (CurrentState != EFFHatcherAnimState::Death && !bPendingDeathHide)
		{
			BeginDeathSequence(Hatcher, Skel, /*bPlayEffects=*/true);
		}

		if (bPendingDeathHide)
		{
			DeathHideCountdown = FMath::Max(0.0f, DeathHideCountdown - Dt);
			if (DeathHideCountdown <= 0.0f)
			{
				FinishDeathHide(Hatcher, Skel);
				return;
			}
		}
	}
	else
	{
		// Alive: keep our rigged Wyvern Nest visible & solid (never resurrect while dead!).
		if (bHasHiddenAfterDeath || bPendingDeathHide || CurrentState == EFFHatcherAnimState::Death)
		{
			NotifyRespawned(Hatcher, Skel);
		}
		else if (!Hatcher->IsHidden())
		{
			ShowAliveSkeletalNest(Skel);
		}

		// Authority recovery net: if Char_CrabHatcher set mNewWavePending=true before our delegate bound,
		// arm the spawn sequence automatically so waves can never deadlock.
		if (bTriggered && bNewWavePending && !bPendingSpawnAnim && !bSpawnNotifyPending && Hatcher->HasAuthority())
		{
			bPendingSpawnAnim = true;
		}

		// Advance pending StartSpawningBabies() notify timer even if a Hit shudder interrupts Spawn visually!
		if (bSpawnNotifyPending)
		{
			SpawnNotifyCountdown = FMath::Max(0.0f, SpawnNotifyCountdown - Dt);
			if (SpawnNotifyCountdown <= 0.0f)
			{
				bSpawnNotifyPending = false;
				CallHatcherVoidFn(Hatcher, TEXT("StartSpawningBabies"));
			}
		}

		// Fallback hit detection if health dropped without OnHit RPC
		const bool bTookHit = (PrevHealth > 0.0f) && (Health < PrevHealth - 0.1f) && (CurrentState != EFFHatcherAnimState::Hit);
		if (bTookHit)
		{
			NotifyHit(Hatcher);
		}
		else if (OneShotRemaining > 0.0f)
		{
			OneShotRemaining = FMath::Max(0.0f, OneShotRemaining - Dt);
			if (OneShotRemaining <= 0.0f)
			{
				if (CurrentState == EFFHatcherAnimState::Close)
				{
					TransitionTo(EFFHatcherAnimState::Idle, 0.20f, false);
					// Mirror BP_CrabHatcher_Anim::AnimNotify_OnCrabClosed, then keep our dormant rigged nest visible.
					CallHatcherVoidFn(Hatcher, TEXT("OnHatcherClosed"));
					HideVanillaStaticMeshes(Hatcher);
					if (!Hatcher->IsHidden())
					{
						ShowAliveSkeletalNest(Skel);
					}
				}
				else if (CurrentState == EFFHatcherAnimState::Open)
				{
					// Mirror BP_CrabHatcher_Anim::AnimNotify_OnIdlingStarted (enables authority tick for wave updates).
					if (Hatcher->HasAuthority())
					{
						CallHatcherBoolFn(Hatcher, TEXT("SetTickEnabled"), TEXT("Enable"), true);
					}
					if (bTriggered && bPendingSpawnAnim)
					{
						BeginSpawnSequence(Hatcher);
					}
					else if (bTriggered)
					{
						TransitionTo(EFFHatcherAnimState::OpenIdle, 0.18f, true);
					}
					else
					{
						TransitionTo(EFFHatcherAnimState::Close, 0.18f, true);
						UAnimSequence* CloseSeq = Clips[static_cast<int32>(EFFHatcherAnimState::Close)];
						OneShotRemaining = IsValid(CloseSeq) ? CloseSeq->GetPlayLength() : 1.15f;
					}
				}
				else
				{
					if (bTriggered && bPendingSpawnAnim)
					{
						BeginSpawnSequence(Hatcher);
					}
					else if (bTriggered)
					{
						TransitionTo(EFFHatcherAnimState::OpenIdle, 0.18f, true);
					}
					else
					{
						TransitionTo(EFFHatcherAnimState::Close, 0.18f, true);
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
			else if (bTriggered && bPendingSpawnAnim && CurrentState == EFFHatcherAnimState::OpenIdle)
			{
				BeginSpawnSequence(Hatcher);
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
	const USkeleton* TargetSkeleton = Output.Pose.GetBoneContainer().GetSkeletonAsset();
	UAnimSequence* CurClip = Clips[static_cast<int32>(CurrentState)];
	if (!IsValid(CurClip) || (TargetSkeleton != nullptr && CurClip->GetSkeleton() != TargetSkeleton))
	{
		CurClip = Clips[static_cast<int32>(EFFHatcherAnimState::Idle)];
	}
	if (!IsValid(CurClip) || (TargetSkeleton != nullptr && CurClip->GetSkeleton() != TargetSkeleton))
	{
		Output.ResetToRefPose();
		return true;
	}

	const bool bBlending = (PrevState != CurrentState) && (BlendElapsed < BlendDuration);
	UAnimSequence* OldClip = bBlending ? Clips[static_cast<int32>(PrevState)] : nullptr;
	const bool bOldCompatible = IsValid(OldClip) && (TargetSkeleton == nullptr || OldClip->GetSkeleton() == TargetSkeleton);

	if (bBlending && bOldCompatible)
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
