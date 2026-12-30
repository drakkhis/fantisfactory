#include "FantisNarrativePatcher.h"

#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#include "FantisNarrativeCore.h"

#if !UE_SERVER
#include "AkAudioDevice.h"
#include "AkAudioEvent.h"
#include "AkComponent.h"
#include "AkGameplayStatics.h"
#include "BaseMediaSource.h"
#include "Components/AudioComponent.h"
#include "CoreGlobals.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "FGCharacterPlayer.h"
#include "FGChatManager.h"
#include "FGGameUserSettings.h"
#include "FGHUD.h"
#include "FGPlayerController.h"
#include "FGStartingPod.h"
#include "FGStorySubsystem.h"
#include "FileMediaSource.h"
#include "GameFramework/GameStateBase.h"
#include "HAL/IConsoleManager.h"
#include "Interfaces/IPluginManager.h"
#include "Kismet/GameplayStatics.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Materials/MaterialInterface.h"
#include "MediaPlayer.h"
#include "Misc/CoreMiscDefines.h"
#include "Misc/Paths.h"
#include "MovieScene.h"
#include "MovieSceneAkAudioEventSection.h"
#include "Narrative/FGMessage.h"
#include "Patching/NativeHookManager.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"
#include "UI/FGGameUI.h"
#include "UI/Message/FGAudioMessage.h"
#include "UI/Message/FGMessageSender.h"
#include "UI/FantisSpireSlideWidgets.h"
#include "FantisVisualPatcher.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"

#include "FantisNarrativeManifestGenerated.inl"

namespace
{
struct FFantisActiveVoicePlayback
{
	const FFantisNarrativeOverrideSpec* Spec = nullptr;
	TWeakObjectPtr<UAudioComponent> AudioComponent;
	TWeakObjectPtr<UAudioComponent> PresentationMusicComponent;
	TWeakObjectPtr<UAkAudioEvent> OriginalAkEvent;
	int32 ActiveAlienPlayingID = 0;
	bool bAudioStarted = false;
	bool bLastTurnWasAlien = false;
};

struct FFantisIntroVoiceState
{
	TWeakObjectPtr<AFGStartingPod> StartingPod;
	TWeakObjectPtr<UAudioComponent> AudioComponent;
	TWeakObjectPtr<UMediaPlayer> IntroMediaPlayer;
	FTimerHandle SyncPollTimer;
	float ElapsedWaitSec = 0.0f;
	bool bAudioStarted = false;
	bool bVideoOpened = false;
	bool bVideoSynced = false;
};

struct FFantisOutroVoiceState
{
	TWeakObjectPtr<UAudioComponent> AudioComponent;
	float LeadInSec = 13.5f;
	bool bLeadInMeasured = false;
};

TMap<FString, const FFantisNarrativeOverrideSpec*> GSpecsByAssetName;
TMap<FString, const FFantisNarrativeOverrideSpec*> GSpecsByObjectPath;
TMap<TWeakObjectPtr<UFGAudioMessage>, FFantisActiveVoicePlayback> GActivePlaybacks;
TMap<FString, TWeakObjectPtr<USoundWave>> GCachedSoundWaves;
FFantisIntroVoiceState GActiveIntroVoice;
FFantisOutroVoiceState GActiveOutroVoice;
TWeakObjectPtr<UAudioComponent> GReviewPreviewAudioComp;
FString GReviewPreviewAssetName;
TWeakObjectPtr<UAudioComponent> GAmbientAldricAudioComp;

float GIntroVoiceLeadInSec = 0.0f;

FDelegateHandle GStoryBeginPlayHandle;
FDelegateHandle GAudioMsgInitBeforeHandle;
FDelegateHandle GAudioMsgInitAfterHandle;
FDelegateHandle GAudioMsgPlayNextAfterHandle;
FDelegateHandle GAudioMsgCancelBeforeHandle;
FDelegateHandle GAudioMsgFinishBeforeHandle;
FDelegateHandle GAudioMsgDestructBeforeHandle;
FDelegateHandle GStartingPodSetupBeforeHandle;
FDelegateHandle GStartingPodSetupAfterHandle;
FDelegateHandle GStartingPodSkipBeforeHandle;
FDelegateHandle GStartingPodStopBeforeHandle;
FDelegateHandle GStartingPodEndBeforeHandle;
FDelegateHandle GStartingPodEndPlayBeforeHandle;
FDelegateHandle GPostAkEventBeforeHandle;
FDelegateHandle GNarrativeWorldCleanupHandle;
IConsoleObject* GPlaySpireSlideCmd = nullptr;

bool GbNarrativeHooksInstalled = false;
bool GbSpecsIndexed = false;
bool GbSendersPatched = false;

bool IsRuntimeGameContext()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	return !bIsEditorBuild && !GIsEditor && !IsRunningCommandlet() && !IsRunningDedicatedServer();
}

void EnsureSpecsIndexed()
{
	if (GbSpecsIndexed)
	{
		return;
	}
	GbSpecsIndexed = true;

	for (const FFantisNarrativeOverrideSpec& Spec : GFantisNarrativeOverrides)
	{
		if (Spec.AssetName && Spec.AssetName[0] != TEXT('\0'))
		{
			GSpecsByAssetName.Add(FString(Spec.AssetName), &Spec);
		}
		if (Spec.MessageObjectPath && Spec.MessageObjectPath[0] != TEXT('\0'))
		{
			GSpecsByObjectPath.Add(FString(Spec.MessageObjectPath), &Spec);
		}
	}
}

const FFantisNarrativeOverrideSpec* FindSpecByAssetName(const TCHAR* AssetName)
{
	if (!AssetName || AssetName[0] == TEXT('\0'))
	{
		return nullptr;
	}
	EnsureSpecsIndexed();
	if (const FFantisNarrativeOverrideSpec** Found = GSpecsByAssetName.Find(FString(AssetName)))
	{
		return *Found;
	}
	return nullptr;
}

const FFantisNarrativeOverrideSpec* FindSpecForMessage(const UFGMessage* Message)
{
	if (!IsValid(Message))
	{
		return nullptr;
	}
	EnsureSpecsIndexed();

	const FString PathName = Message->GetPathName();
	if (const FFantisNarrativeOverrideSpec** FoundByPath = GSpecsByObjectPath.Find(PathName))
	{
		return *FoundByPath;
	}
	if (const FFantisNarrativeOverrideSpec** FoundByName = GSpecsByAssetName.Find(Message->GetName()))
	{
		return *FoundByName;
	}
	return nullptr;
}

void StopActiveAlienAudio(FFantisActiveVoicePlayback& Playback)
{
	if (Playback.ActiveAlienPlayingID != 0)
	{
		if (FAkAudioDevice* AkDevice = FAkAudioDevice::Get())
		{
			AkDevice->StopPlayingID(static_cast<AkPlayingID>(Playback.ActiveAlienPlayingID));
		}
		Playback.ActiveAlienPlayingID = 0;
	}
}

void StopAllActivePlaybacksForWorld(const UWorld* CleanupWorld = nullptr)
{
	TArray<TWeakObjectPtr<UFGAudioMessage>> KeysToRemove;
	for (auto& Pair : GActivePlaybacks)
	{
		UFGAudioMessage* Msg = Pair.Key.Get();
		const bool bMatchesWorld = !IsValid(Msg) || CleanupWorld == nullptr || Msg->GetWorld() == CleanupWorld;
		if (!bMatchesWorld)
		{
			continue;
		}
		if (Pair.Value.AudioComponent.IsValid())
		{
			Pair.Value.AudioComponent->Stop();
		}
		if (Pair.Value.PresentationMusicComponent.IsValid())
		{
			Pair.Value.PresentationMusicComponent->Stop();
		}
		StopActiveAlienAudio(Pair.Value);
		if (IsValid(Msg))
		{
			if (UWorld* MsgWorld = Msg->GetWorld())
			{
				MsgWorld->GetTimerManager().ClearTimer(Msg->mSubtitleTimerHandle);
			}
		}
		KeysToRemove.Add(Pair.Key);
	}
	for (const TWeakObjectPtr<UFGAudioMessage>& Key : KeysToRemove)
	{
		GActivePlaybacks.Remove(Key);
	}
}

void StopActiveIntroVoice(UWorld* WorldHint = nullptr, bool bStopAudio = true);

void OnNarrativeWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (!IsInGameThread() || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	StopAllActivePlaybacksForWorld(World);
	if (GActiveIntroVoice.StartingPod.IsValid() && GActiveIntroVoice.StartingPod->GetWorld() == World)
	{
		StopActiveIntroVoice(World, true);
	}
	else if (GActiveIntroVoice.AudioComponent.IsValid() && GActiveIntroVoice.AudioComponent->GetWorld() == World)
	{
		StopActiveIntroVoice(World, true);
	}
	if (GActiveOutroVoice.AudioComponent.IsValid() && GActiveOutroVoice.AudioComponent->GetWorld() == World)
	{
		FFantisNarrativePatcher::StopOutroVoice();
	}
	if (GReviewPreviewAudioComp.IsValid() && GReviewPreviewAudioComp->GetWorld() == World)
	{
		GReviewPreviewAudioComp->Stop();
		GReviewPreviewAudioComp.Reset();
		GReviewPreviewAssetName.Reset();
	}
	if (GAmbientAldricAudioComp.IsValid() && GAmbientAldricAudioComp->GetWorld() == World)
	{
		GAmbientAldricAudioComp->Stop();
		GAmbientAldricAudioComp.Reset();
	}
}

void PruneAndStopActivePlayback(UFGAudioMessage* AudioMsg)
{
	TArray<TWeakObjectPtr<UFGAudioMessage>> StaleKeys;
	for (auto& Pair : GActivePlaybacks)
	{
		if (!Pair.Key.IsValid() || Pair.Key.Get() == AudioMsg)
		{
			if (Pair.Value.AudioComponent.IsValid())
			{
				Pair.Value.AudioComponent->Stop();
			}
			if (Pair.Value.PresentationMusicComponent.IsValid())
			{
				if (IsValid(AudioMsg))
				{
					Pair.Value.PresentationMusicComponent->FadeOut(0.50f, 0.0f);
				}
				else
				{
					Pair.Value.PresentationMusicComponent->Stop();
				}
			}
			StopActiveAlienAudio(Pair.Value);
			StaleKeys.Add(Pair.Key);
		}
	}
	for (const TWeakObjectPtr<UFGAudioMessage>& Key : StaleKeys)
	{
		GActivePlaybacks.Remove(Key);
	}
}

float GetCurrentMasterDialogueVolume()
{
	return FFantisAudioPatcher::ComputeEffectiveVolumeForBus(EFantisAudioBus::Dialogue, 1.0f);
}

float GetCurrentPresentationMusicVolume()
{
	return FFantisAudioPatcher::ComputeEffectiveVolumeForBus(EFantisAudioBus::Music, 0.18f);
}

const TCHAR* ResolvePresentationMusicPath(const TCHAR* AssetName)
{
	if (!AssetName || AssetName[0] == TEXT('\0'))
	{
		return nullptr;
	}
	if (FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase1_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase2_Loading")) == 0)
	{
		return TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_05.SW_FF_Tape_Medieval_05");
	}
	if (FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase3_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase4_Loading")) == 0)
	{
		return TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_03.SW_FF_Tape_Medieval_03");
	}
	if (FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase5_Loading")) == 0)
	{
		return TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_07.SW_FF_Tape_Medieval_07");
	}
	return nullptr;
}

USoundWave* LoadAndKeepSoundWave(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (const TWeakObjectPtr<USoundWave>* Cached = GCachedSoundWaves.Find(Key))
	{
		if (Cached->IsValid())
		{
			return Cached->Get();
		}
	}
	USoundWave* Wave = LoadObject<USoundWave>(nullptr, AssetPath);
	if (IsValid(Wave))
	{
		FFantisFactoryModule::KeepAssetAlive(Wave);
		GCachedSoundWaves.Add(Key, Wave);
	}
	else
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Failed to load SoundWave '%s'"), AssetPath);
	}
	return Wave;
}

void PatchSenderAssets()
{
	if (GbSendersPatched)
	{
		return;
	}

	static const TCHAR* MasterLogoPath = TEXT("/FantisFactory/UI/MI_FF_UI_MasterAldricLogo.MI_FF_UI_MasterAldricLogo");
	static const TCHAR* EldritchLogoPath = TEXT("/FantisFactory/UI/MI_FF_UI_EldritchLogo.MI_FF_UI_EldritchLogo");

	UMaterialInterface* MasterLogoMat = LoadObject<UMaterialInterface>(nullptr, MasterLogoPath);
	if (IsValid(MasterLogoMat))
	{
		FFantisFactoryModule::KeepAssetAlive(MasterLogoMat);
	}
	else
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Failed to load Master Aldric logo material '%s'"), MasterLogoPath);
	}

	UMaterialInterface* EldritchLogoMat = LoadObject<UMaterialInterface>(nullptr, EldritchLogoPath);
	if (IsValid(EldritchLogoMat))
	{
		FFantisFactoryModule::KeepAssetAlive(EldritchLogoMat);
	}
	else
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Failed to load Eldritch logo material '%s'"), EldritchLogoPath);
	}

	static const TCHAR* MasterSenderClassPaths[] = {
		TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_ADA.Sender_ADA_C"),
		TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_ADA_Ficsmas.Sender_ADA_Ficsmas_C"),
		TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_ADA_Pelevator.Sender_ADA_Pelevator_C"),
	};

	bool bAllPatched = IsValid(MasterLogoMat) && IsValid(EldritchLogoMat);
	const FText MasterDisplayName = FText::FromString(TEXT("Master Aldric"));
	for (const TCHAR* ClassPath : MasterSenderClassPaths)
	{
		UClass* SenderClass = LoadClass<UFGMessageSender>(nullptr, ClassPath);
		if (!IsValid(SenderClass))
		{
			bAllPatched = false;
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(SenderClass);
		if (UFGMessageSender* CDO = Cast<UFGMessageSender>(SenderClass->GetDefaultObject()))
		{
			CDO->mSenderName = MasterDisplayName;
			CDO->mPresentationMusic = nullptr;
			if (IsValid(MasterLogoMat))
			{
				CDO->mLogoMaterial = MasterLogoMat;
			}
		}
		else
		{
			bAllPatched = false;
		}
	}

	static const TCHAR* AlienSenderClassPath = TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_Aliens.Sender_Aliens_C");
	if (UClass* AlienSenderClass = LoadClass<UFGMessageSender>(nullptr, AlienSenderClassPath))
	{
		FFantisFactoryModule::KeepAssetAlive(AlienSenderClass);
		if (UFGMessageSender* AlienCDO = Cast<UFGMessageSender>(AlienSenderClass->GetDefaultObject()))
		{
			AlienCDO->mPresentationMusic = nullptr;
			if (IsValid(EldritchLogoMat))
			{
				AlienCDO->mLogoMaterial = EldritchLogoMat;
			}
		}
		else
		{
			bAllPatched = false;
		}
	}
	else
	{
		bAllPatched = false;
	}

	GbSendersPatched = bAllPatched;
	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("[Narrative] Patched sender logos (MasterAldric=%s, Eldritch=%s, AllPatched=%s)."),
		IsValid(MasterLogoMat) ? TEXT("ok") : TEXT("missing"),
		IsValid(EldritchLogoMat) ? TEXT("ok") : TEXT("missing"),
		bAllPatched ? TEXT("true") : TEXT("false"));
}

void PatchSingleMessageAsset(UFGMessage* Message, const FFantisNarrativeOverrideSpec& Spec)
{
	if (!IsValid(Message))
	{
		return;
	}

	FFantisFactoryModule::KeepAssetAlive(Message);

	if (Spec.Title && Spec.Title[0] != TEXT('\0'))
	{
		Message->mTitle = FText::FromString(Spec.Title);
	}
	if (Spec.Message && Spec.Message[0] != TEXT('\0'))
	{
		Message->mMessage = FText::FromString(Spec.Message);
	}

	const bool bIsSpirePres = UFFPresentationSlideWidget::IsSpirePresentationMessage(Spec.AssetName);
	UClass* DefaultAdaSender = LoadClass<UFGMessageSender>(
		nullptr,
		TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_ADA.Sender_ADA_C"));
	UClass* AlienSender = LoadClass<UFGMessageSender>(
		nullptr,
		TEXT("/Game/FactoryGame/Interface/UI/Message/Sender/Sender_Aliens.Sender_Aliens_C"));

	auto ResolveSubtitleSender = [DefaultAdaSender, AlienSender](const FFantisSubtitleOverrideSpec& SubSpec) -> TSubclassOf<UFGMessageSender>
	{
		if (SubSpec.SenderKind && FCString::Stricmp(SubSpec.SenderKind, TEXT("alien")) == 0)
		{
			return AlienSender;
		}
		if (SubSpec.SenderKind && FCString::Stricmp(SubSpec.SenderKind, TEXT("master")) == 0)
		{
			return DefaultAdaSender;
		}
		return nullptr;
	};

	if (Message->mSubtitles.Num() == Spec.NumSubtitles)
	{
		TSubclassOf<UFGMessageSender> LastSender = DefaultAdaSender;
		for (int32 i = 0; i < Spec.NumSubtitles; ++i)
		{
			const FFantisSubtitleOverrideSpec& SubSpec = Spec.Subtitles[i];
			Message->mSubtitles[i].Subtitle = FText::FromString(SubSpec.Text ? SubSpec.Text : TEXT(""));
			Message->mSubtitles[i].TimeStamp = SubSpec.TimeStamp;
			Message->mSubtitles[i].SubtitleIndex = SubSpec.Index;
			TSubclassOf<UFGMessageSender> SenderCls = ResolveSubtitleSender(SubSpec);
			if (SenderCls)
			{
				LastSender = SenderCls;
				Message->mSubtitles[i].SenderClass = SenderCls;
			}
			else if (LastSender)
			{
				Message->mSubtitles[i].SenderClass = LastSender;
			}
			if (bIsSpirePres)
			{
				int32 SlideId = -1;
				float SlideStartSec = 0.0f;
				bool bIsSlideStart = false;
				Message->mSubtitles[i].PresentationSlideWidget = UFFPresentationSlideWidget::ResolveSlideClassForMessage(
					Spec.AssetName,
					SubSpec.Index,
					SlideId,
					SlideStartSec,
					bIsSlideStart);
			}
		}
	}
	else
	{
		UE_LOG(
			LogFantisFactory,
			Warning,
			TEXT("[Narrative] Subtitle count mismatch on %s (vanilla=%d, override=%d); rebuilding array."),
			*Message->GetName(),
			Message->mSubtitles.Num(),
			Spec.NumSubtitles);

		TArray<FMessageSubtitle> Rebuilt;
		Rebuilt.Reserve(Spec.NumSubtitles);
		TSubclassOf<UFGMessageSender> LastSender = DefaultAdaSender;
		for (int32 i = 0; i < Spec.NumSubtitles; ++i)
		{
			const FFantisSubtitleOverrideSpec& SubSpec = Spec.Subtitles[i];
			TSubclassOf<UFGMessageSender> SenderCls = ResolveSubtitleSender(SubSpec);
			if (SenderCls)
			{
				LastSender = SenderCls;
			}
			else
			{
				SenderCls = LastSender;
			}
			TSubclassOf<UFGPresentationSlideWidget> SlideCls = nullptr;
			if (bIsSpirePres)
			{
				int32 SlideId = -1;
				float SlideStartSec = 0.0f;
				bool bIsSlideStart = false;
				SlideCls = UFFPresentationSlideWidget::ResolveSlideClassForMessage(
					Spec.AssetName,
					SubSpec.Index,
					SlideId,
					SlideStartSec,
					bIsSlideStart);
			}
			FMessageSubtitle Entry(
				FText::FromString(SubSpec.Text ? SubSpec.Text : TEXT("")),
				SenderCls,
				SubSpec.TimeStamp,
				SlideCls);
			Entry.SubtitleIndex = SubSpec.Index;
			Rebuilt.Add(Entry);
		}
		Message->mSubtitles = MoveTemp(Rebuilt);
	}
}

const FFantisSubtitleOverrideSpec* FindSubtitleSpec(const FFantisNarrativeOverrideSpec* Spec, int32 SubtitleIndex)
{
	if (!Spec || !Spec->Subtitles || Spec->NumSubtitles <= 0)
	{
		return nullptr;
	}
	if (SubtitleIndex >= 0 && SubtitleIndex < Spec->NumSubtitles && Spec->Subtitles[SubtitleIndex].Index == SubtitleIndex)
	{
		return &Spec->Subtitles[SubtitleIndex];
	}
	for (int32 i = 0; i < Spec->NumSubtitles; ++i)
	{
		if (Spec->Subtitles[i].Index == SubtitleIndex)
		{
			return &Spec->Subtitles[i];
		}
	}
	return (SubtitleIndex >= 0 && SubtitleIndex < Spec->NumSubtitles) ? &Spec->Subtitles[SubtitleIndex] : nullptr;
}

void PlayOrSeekMasterVoice(
	UFGAudioMessage* Self,
	FFantisActiveVoicePlayback& Playback,
	float StartOffset,
	float Volume,
	bool bForceSeek)
{
	const float ClampedOffset = FMath::Max(0.0f, StartOffset);
	if (!Playback.AudioComponent.IsValid())
	{
		if (USoundWave* SoundWave = LoadAndKeepSoundWave(Playback.Spec->SoundWaveAssetPath))
		{
			UAudioComponent* AudioComp = UGameplayStatics::SpawnSound2D(
				Self,
				SoundWave,
				Volume,
				1.0f,
				ClampedOffset,
				nullptr,
				false,
				true);
			if (IsValid(AudioComp))
			{
				AudioComp->bIsUISound = true;
				Playback.AudioComponent = AudioComp;
				Playback.bAudioStarted = true;
				FFantisAudioPatcher::RegisterManagedAudioComponent(AudioComp, EFantisAudioBus::Dialogue, 1.0f);
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[Narrative] Playing Master Aldric VO %s (offset=%.2fs, vol=%.2f)"),
					Playback.Spec->AssetName,
					ClampedOffset,
					Volume);
			}
		}
	}
	else if (bForceSeek || !Playback.AudioComponent->IsPlaying())
	{
		Playback.AudioComponent->SetVolumeMultiplier(Volume);
		Playback.AudioComponent->Play(ClampedOffset);
		Playback.bAudioStarted = true;
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[Narrative] Seeking Master Aldric VO %s -> %.2fs"),
			Playback.Spec->AssetName,
			ClampedOffset);
	}
}

void ScheduleSubtitleAdvanceTimer(UFGAudioMessage* Self, float DelaySec)
{
	if (UWorld* World = Self->GetWorld())
	{
		World->GetTimerManager().ClearTimer(Self->mSubtitleTimerHandle);
		World->GetTimerManager().SetTimer(
			Self->mSubtitleTimerHandle,
			Self,
			&UFGAudioMessage::ContinuePlayback,
			DelaySec,
			false);
	}
}

void HandleAudioMessagePlayNextAfter(UFGAudioMessage* Self, bool bSkipToNextTimeStamp)
{
	if (!IsValid(Self))
	{
		return;
	}

	FFantisActiveVoicePlayback* Playback = GActivePlaybacks.Find(TWeakObjectPtr<UFGAudioMessage>(Self));
	if (!Playback || !Playback->Spec)
	{
		return;
	}

	const EFantisNarrativeAudioMode Mode = Playback->Spec->AudioMode;
	if (Mode != EFantisNarrativeAudioMode::CustomFull && Mode != EFantisNarrativeAudioMode::MixedAlienPreserve)
	{
		return;
	}

	const float Volume = GetCurrentMasterDialogueVolume();
	const int32 CurIdx = Self->mCurrentSubtitle.SubtitleIndex;
	const FFantisSubtitleOverrideSpec* SubSpec = FindSubtitleSpec(Playback->Spec, CurIdx);

	if (Mode == EFantisNarrativeAudioMode::CustomFull)
	{
		if (SubSpec && SubSpec->SenderKind && FCString::Stricmp(SubSpec->SenderKind, TEXT("pause")) == 0)
		{
			if (bSkipToNextTimeStamp && Playback->AudioComponent.IsValid())
			{
				// Stop active audio when skipping directly onto a pause beat so the next subtitle seeks cleanly.
				Playback->AudioComponent->Stop();
				Playback->bAudioStarted = false;
			}
			const float PauseDur = FMath::Max(0.20f, SubSpec->DurationSec);
			ScheduleSubtitleAdvanceTimer(Self, PauseDur);
			return;
		}

		const float StartOffset = SubSpec ? SubSpec->AudioOffsetSec : FMath::Max(0.0f, Self->mCurrentSubtitle.TimeStamp);
		PlayOrSeekMasterVoice(Self, *Playback, StartOffset, Volume, bSkipToNextTimeStamp);

		if (UFFPresentationSlideWidget::IsSpirePresentationMessage(Playback->Spec->AssetName))
		{
			if (!Playback->PresentationMusicComponent.IsValid())
			{
				if (const TCHAR* MusicPath = ResolvePresentationMusicPath(Playback->Spec->AssetName))
				{
					if (USoundWave* MusicWave = LoadAndKeepSoundWave(MusicPath))
					{
						const float MusicVol = GetCurrentPresentationMusicVolume();
						if (UAudioComponent* MusicComp = UGameplayStatics::SpawnSound2D(
								Self,
								MusicWave,
								MusicVol,
								1.0f,
								0.0f,
								nullptr,
								false,
								true))
						{
							MusicComp->bIsUISound = true;
							Playback->PresentationMusicComponent = MusicComp;
							FFantisAudioPatcher::RegisterManagedAudioComponent(MusicComp, EFantisAudioBus::Music, 0.18f);
							UE_LOG(
								LogFantisFactory,
								Log,
								TEXT("[SpireSlides] Started medieval presentation music '%s' (vol=%.2f) for %s."),
								MusicPath,
								MusicVol,
								Playback->Spec->AssetName);
						}
					}
				}
			}

			int32 SlideId = -1;
			float SlideStartOffsetSec = 0.0f;
			bool bIsSlideStart = false;
			UFFPresentationSlideWidget::ResolveSlideClassForMessage(
				Playback->Spec->AssetName,
				CurIdx,
				SlideId,
				SlideStartOffsetSec,
				bIsSlideStart);
			if (SlideId >= 0)
			{
				const float TargetSlideElapsed = FMath::Max(0.0f, StartOffset - SlideStartOffsetSec);
				UFFPresentationSlideWidget::SyncActiveSlideToTime(SlideId, TargetSlideElapsed, bSkipToNextTimeStamp);
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[SpireSlides] Sync slide=%d sub=%d target=%.2fs snap=%d."),
					SlideId,
					CurIdx,
					TargetSlideElapsed,
					bSkipToNextTimeStamp ? 1 : 0);
			}
		}

		float SegDur = 0.30f;
		if (Self->mCurrentDialogue.MessageSubtitles.Num() > 0)
		{
			const float NextTs = Self->mCurrentDialogue.MessageSubtitles[0].TimeStamp;
			SegDur = FMath::Max(0.15f, NextTs - FMath::Max(0.0f, Self->mCurrentSubtitle.TimeStamp));
		}
		else if (SubSpec && SubSpec->DurationSec > 0.1f)
		{
			SegDur = FMath::Max(0.35f, SubSpec->DurationSec + 0.45f);
		}
		else
		{
			SegDur = FMath::Max(0.35f, (Playback->Spec->TotalDurationSec - StartOffset) + 0.45f);
		}
		ScheduleSubtitleAdvanceTimer(Self, SegDur);
		return;
	}

	// MixedAlienPreserve: interleave synthesized Master Aldric turns with vanilla Alien Wwise segments.
	if (!SubSpec)
	{
		return;
	}

	if (SubSpec->SenderKind && FCString::Stricmp(SubSpec->SenderKind, TEXT("master")) == 0)
	{
		StopActiveAlienAudio(*Playback);
		const bool bForceSeek = Playback->bLastTurnWasAlien || bSkipToNextTimeStamp || !Playback->bAudioStarted;
		Playback->bLastTurnWasAlien = false;
		PlayOrSeekMasterVoice(Self, *Playback, SubSpec->AudioOffsetSec, Volume, bForceSeek);

		// Follow exact baked silence spacing between consecutive Master turns (0.00s drift),
		// and keep tail slack strictly inside the 0.40s pause gap before an Alien turn so the
		// next Master Aldric segment never bleeds through.
		float TurnDur = FMath::Max(0.35f, SubSpec->DurationSec + 0.30f);
		if (const FFantisSubtitleOverrideSpec* NextSub = FindSubtitleSpec(Playback->Spec, CurIdx + 1))
		{
			if (NextSub->SenderKind && FCString::Stricmp(NextSub->SenderKind, TEXT("master")) == 0)
			{
				const float AudioDelta = NextSub->AudioOffsetSec - SubSpec->AudioOffsetSec;
				if (AudioDelta > SubSpec->DurationSec + 0.05f)
				{
					TurnDur = AudioDelta;
				}
			}
			else if (Playback->Spec && Playback->Spec->Subtitles)
			{
				for (int32 ScanIdx = CurIdx + 2; ScanIdx < Playback->Spec->NumSubtitles; ++ScanIdx)
				{
					if (const FFantisSubtitleOverrideSpec* LaterSub = FindSubtitleSpec(Playback->Spec, ScanIdx))
					{
						if (LaterSub->SenderKind && FCString::Stricmp(LaterSub->SenderKind, TEXT("master")) == 0)
						{
							const float SafeCap = FMath::Max(0.35f, (LaterSub->AudioOffsetSec - SubSpec->AudioOffsetSec) - 0.05f);
							TurnDur = FMath::Min(TurnDur, SafeCap);
							break;
						}
					}
				}
			}
		}
		else
		{
			TurnDur = FMath::Max(0.35f, SubSpec->DurationSec + 0.45f);
		}
		ScheduleSubtitleAdvanceTimer(Self, TurnDur);
		return;
	}

	if (SubSpec->SenderKind && FCString::Stricmp(SubSpec->SenderKind, TEXT("alien")) == 0)
	{
		if (Playback->AudioComponent.IsValid())
		{
			Playback->AudioComponent->Stop();
		}

		if (!Playback->bLastTurnWasAlien || Playback->ActiveAlienPlayingID == 0 || bSkipToNextTimeStamp)
		{
			StopActiveAlienAudio(*Playback);
			if (UAkAudioEvent* OrigEvent = Playback->OriginalAkEvent.Get())
			{
				UAkComponent* AkComp = Self->mAkAudioComponent;
				if (!IsValid(AkComp))
				{
					AActor* AttachActor = Self->GetOwningPlayerPawn();
					if (!IsValid(AttachActor))
					{
						AttachActor = Self->GetOwningPlayer();
					}
					if (IsValid(AttachActor) && IsValid(AttachActor->GetRootComponent()))
					{
						bool bCreated = false;
						AkComp = UAkGameplayStatics::GetOrCreateAkComponent(AttachActor->GetRootComponent(), bCreated);
					}
				}

				if (IsValid(AkComp))
				{
					Playback->ActiveAlienPlayingID = AkComp->PostAkEvent(OrigEvent, 0, FOnAkPostEventCallback());
					if (SubSpec->AudioOffsetSec > 0.05f && Playback->ActiveAlienPlayingID != 0)
					{
						AkComp->SeekOnEventBySeconds(OrigEvent, SubSpec->AudioOffsetSec, false, Playback->ActiveAlienPlayingID);
					}
				}
				else
				{
					Playback->ActiveAlienPlayingID = OrigEvent->PostOnActor(nullptr, FOnAkPostEventCallback(), 0, false);
					if (SubSpec->AudioOffsetSec > 0.05f && Playback->ActiveAlienPlayingID != 0)
					{
						if (FAkAudioDevice* AkDev = FAkAudioDevice::Get())
						{
							const float TotalDur = (OrigEvent->MaximumDuration > 0.1f)
								? OrigEvent->MaximumDuration
								: FMath::Max(Playback->Spec->TotalDurationSec, SubSpec->AudioOffsetSec + SubSpec->DurationSec);
							if (TotalDur > 0.1f)
							{
								const float Pct = FMath::Clamp(SubSpec->AudioOffsetSec / TotalDur, 0.0f, 0.99f);
								// Passing nullptr Actor routes to DUMMY_GAMEOBJ inside FAkAudioDevice::SeekOnEvent.
								AkDev->SeekOnEvent(
									OrigEvent->GetShortID(),
									static_cast<AActor*>(nullptr),
									Pct,
									false,
									static_cast<AkPlayingID>(Playback->ActiveAlienPlayingID));
							}
						}
					}
				}

				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[Narrative] Playing vanilla Alien turn on %s [%d] (seek=%.2fs, pid=%d)"),
					Playback->Spec->AssetName,
					SubSpec->Index,
					SubSpec->AudioOffsetSec,
					Playback->ActiveAlienPlayingID);
			}
		}

		Playback->bLastTurnWasAlien = true;
		const FFantisSubtitleOverrideSpec* NextSub = (CurIdx >= 0) ? FindSubtitleSpec(Playback->Spec, CurIdx + 1) : nullptr;
		const bool bHasNext = (NextSub != nullptr);
		const float NextTs = bHasNext ? NextSub->TimeStamp : 0.0f;
		const float MaxDur = Playback->OriginalAkEvent.IsValid() ? Playback->OriginalAkEvent->MaximumDuration : 0.0f;
		const float SegDur = FantisNarrativeCore::ComputeMixedAlienSegmentDuration(
			SubSpec->TimeStamp,
			NextTs,
			bHasNext,
			MaxDur);
		ScheduleSubtitleAdvanceTimer(Self, SegDur);
		return;
	}

	// Pause turn in MixedAlienPreserve
	if (Playback->AudioComponent.IsValid())
	{
		Playback->AudioComponent->Stop();
	}
	StopActiveAlienAudio(*Playback);
	Playback->bLastTurnWasAlien = false;
	ScheduleSubtitleAdvanceTimer(Self, FMath::Max(0.20f, SubSpec->DurationSec));
}

void StopActiveIntroVoice(UWorld* WorldHint, bool bStopAudio)
{
	UWorld* TimerWorld = WorldHint;
	if (!TimerWorld && GActiveIntroVoice.StartingPod.IsValid())
	{
		TimerWorld = GActiveIntroVoice.StartingPod->GetWorld();
	}
	if (!TimerWorld && GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType == EWorldType::Game || Ctx.WorldType == EWorldType::PIE)
			{
				TimerWorld = Ctx.World();
				break;
			}
		}
	}
	if (TimerWorld && GActiveIntroVoice.SyncPollTimer.IsValid())
	{
		TimerWorld->GetTimerManager().ClearTimer(GActiveIntroVoice.SyncPollTimer);
	}
	GActiveIntroVoice.SyncPollTimer.Invalidate();

	if (GActiveIntroVoice.IntroMediaPlayer.IsValid())
	{
		GActiveIntroVoice.IntroMediaPlayer->Close();
	}
	GActiveIntroVoice.IntroMediaPlayer.Reset();
	GActiveIntroVoice.bVideoOpened = false;
	GActiveIntroVoice.bVideoSynced = false;

	if (bStopAudio)
	{
		if (GActiveIntroVoice.AudioComponent.IsValid())
		{
			GActiveIntroVoice.AudioComponent->Stop();
			UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] Stopped active Master Aldric intro VO."));
		}
		GActiveIntroVoice.AudioComponent.Reset();
		GActiveIntroVoice.bAudioStarted = false;
	}

	GActiveIntroVoice.StartingPod.Reset();
	GActiveIntroVoice.ElapsedWaitSec = 0.0f;
}

void StopActiveIntroVoiceIfMatching(AFGStartingPod* Pod, bool bStopAudio = true)
{
	if (!GActiveIntroVoice.StartingPod.IsValid() || GActiveIntroVoice.StartingPod.Get() == Pod)
	{
		StopActiveIntroVoice(IsValid(Pod) ? Pod->GetWorld() : nullptr, bStopAudio);
	}
}

FString ResolveIntroFramesDir()
{
	for (const TCHAR* PluginName : { TEXT("FantisFactoryMedia"), TEXT("FantisFactory") })
	{
		if (const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName))
		{
			const FString Candidate = FPaths::ConvertRelativePathToFull(
				FPaths::Combine(Plugin->GetBaseDir(), TEXT("Movies/IntroFrames")));
			if (FPaths::DirectoryExists(Candidate))
			{
				return Candidate;
			}
		}
	}
	return FString();
}

void PatchIntroVideoAndSequence()
{
	// 1. Prevent BP_StartingPod's early LoadMap-frame OpenSource(Satisfactory_Intro_01) from launching WmfMedia/WebMMedia.
	const FString IntroFramesDir = ResolveIntroFramesDir();
	if (!IntroFramesDir.IsEmpty() && FPaths::DirectoryExists(IntroFramesDir))
	{
		if (UFileMediaSource* IntroSource = LoadObject<UFileMediaSource>(
				nullptr, TEXT("/Game/Movies/Satisfactory_Intro_01.Satisfactory_Intro_01")))
		{
			FFantisFactoryModule::KeepAssetAlive(IntroSource);
			if (FNameProperty* PlayerNameProp = FindFProperty<FNameProperty>(
					UBaseMediaSource::StaticClass(), TEXT("PlayerName")))
			{
				PlayerNameProp->SetPropertyValue_InContainer(IntroSource, FName(TEXT("ImgMedia")));
			}
		}

		if (UMediaPlayer* CutScenePlayer = LoadObject<UMediaPlayer>(
				nullptr, TEXT("/Game/Cinematics/Cutscenes/Intro_01/CutScenePlayer.CutScenePlayer")))
		{
			FFantisFactoryModule::KeepAssetAlive(CutScenePlayer);
			CutScenePlayer->SetDesiredPlayerName(FName(TEXT("ImgMedia")));
			UE_LOG(
				LogFantisFactory,
				Log,
				TEXT("[Narrative] Configured CutScenePlayer DesiredPlayerName = ImgMedia (frames dir='%s')."),
				*IntroFramesDir);
		}
	}
	else
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Custom intro frames directory missing on disk: '%s'"), *IntroFramesDir);
	}

	// 2. Mute the 13 legacy Play_VO_ADA_DROPPOD_* tracks in DropPod_Intro_01 (1.0 uses Play_Cinematic_DropPod).
	ULevelSequence* IntroSeq = LoadObject<ULevelSequence>(
		nullptr, TEXT("/Game/FactoryGame/Cinematics/DropPod/Sequence/DropPod_Intro_01.DropPod_Intro_01"));
	if (!IsValid(IntroSeq))
	{
		return;
	}
	FFantisFactoryModule::KeepAssetAlive(IntroSeq);

	UMovieScene* MovieScene = IntroSeq->GetMovieScene();
	if (!IsValid(MovieScene))
	{
		return;
	}

	FObjectProperty* AkEventProp = FindFProperty<FObjectProperty>(
		UMovieSceneAkAudioEventSection::StaticClass(), TEXT("Event"));
	int32 MutedCount = 0;

	const TArray<UMovieSceneSection*> AllSections = MovieScene->GetAllSections();
	for (UMovieSceneSection* Section : AllSections)
	{
		UMovieSceneAkAudioEventSection* AkSection = Cast<UMovieSceneAkAudioEventSection>(Section);
		if (!IsValid(AkSection) || !AkSection->IsActive())
		{
			continue;
		}
		const FString EventName = AkSection->GetEventName();
		if (!EventName.StartsWith(TEXT("Play_VO_ADA_DROPPOD_")))
		{
			continue;
		}

		float StartSec = 0.0f;
		float EndSec = 0.0f;
		if (AkSection->GetTypedOuter<UMovieScene>() != nullptr)
		{
			if (AkSection->HasStartFrame())
			{
				StartSec = AkSection->GetStartTime();
			}
			if (AkSection->HasEndFrame())
			{
				EndSec = AkSection->GetEndTime();
			}
		}

		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[Narrative] Muting legacy DropPod VO section '%s' [%.2fs .. %.2fs]"),
			*EventName,
			StartSec,
			EndSec);

		if (AkEventProp)
		{
			AkEventProp->SetObjectPropertyValue_InContainer(AkSection, nullptr);
		}
		AkSection->SetIsActive(false);
		++MutedCount;
	}

	if (MutedCount > 0)
	{
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[Narrative] Muted %d legacy ADA Wwise VO tracks on DropPod_Intro_01."),
			MutedCount);
	}
}

void StartSyncedIntroVoiceForPod(AFGStartingPod* Pod)
{
	if (!IsValid(Pod))
	{
		return;
	}
	AFGCharacterPlayer* OwnerPlayer = Pod->GetOwnerPlayer();
	if (!IsValid(OwnerPlayer) || !OwnerPlayer->IsLocallyControlled())
	{
		return;
	}
	UWorld* World = Pod->GetWorld();
	if (!IsValid(World))
	{
		return;
	}

	const FFantisNarrativeOverrideSpec* IntroSpec = FindSpecByAssetName(TEXT("MSG_IntroSequence"));
	if (!IntroSpec
		|| IntroSpec->AudioMode != EFantisNarrativeAudioMode::FixedTimeline
		|| !IntroSpec->SoundWaveAssetPath
		|| IntroSpec->SoundWaveAssetPath[0] == TEXT('\0'))
	{
		return;
	}

	USoundWave* IntroWave = LoadAndKeepSoundWave(IntroSpec->SoundWaveAssetPath);
	if (!IsValid(IntroWave))
	{
		return;
	}

	StopActiveIntroVoice(World);
	GActiveIntroVoice.StartingPod = Pod;
	GActiveIntroVoice.ElapsedWaitSec = 0.0f;
	GActiveIntroVoice.bAudioStarted = false;
	GActiveIntroVoice.bVideoOpened = false;
	GActiveIntroVoice.bVideoSynced = false;

	const FString IntroFramesDir = ResolveIntroFramesDir();
	UMediaPlayer* CutScenePlayer = LoadObject<UMediaPlayer>(
		nullptr, TEXT("/Game/Cinematics/Cutscenes/Intro_01/CutScenePlayer.CutScenePlayer"));
	if (IsValid(CutScenePlayer))
	{
		FFantisFactoryModule::KeepAssetAlive(CutScenePlayer);
	}

	constexpr float PollIntervalSec = 0.05f;
	const TWeakObjectPtr<USoundWave> WeakWave(IntroWave);
	const TWeakObjectPtr<UMediaPlayer> WeakPlayer(CutScenePlayer);
	World->GetTimerManager().SetTimer(
		GActiveIntroVoice.SyncPollTimer,
		FTimerDelegate::CreateLambda([WeakWave, WeakPlayer, IntroFramesDir, PollIntervalSec]()
		{
			AFGStartingPod* ActivePod = GActiveIntroVoice.StartingPod.Get();
			if (!IsValid(ActivePod))
			{
				StopActiveIntroVoice();
				return;
			}
			UWorld* PodWorld = ActivePod->GetWorld();
			if (!IsValid(PodWorld))
			{
				StopActiveIntroVoice();
				return;
			}

			USoundWave* Wave = WeakWave.Get();
			if (!IsValid(Wave))
			{
				StopActiveIntroVoice(PodWorld);
				return;
			}

			GActiveIntroVoice.ElapsedWaitSec += PollIntervalSec;
			if (!GActiveIntroVoice.bAudioStarted && GActiveIntroVoice.ElapsedWaitSec > 20.0f)
			{
				UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Timed out waiting for DropPod_Intro_01 sequence player."));
				StopActiveIntroVoice(PodWorld);
				return;
			}

			ALevelSequenceActor* SeqActor = ActivePod->Internal_GetLevelSequenceActor();
			ULevelSequencePlayer* SeqPlayer = IsValid(SeqActor) ? SeqActor->GetSequencePlayer() : nullptr;
			if (!IsValid(SeqPlayer) || !SeqPlayer->IsPlaying())
			{
				return;
			}

			const float SeqSec = static_cast<float>(SeqPlayer->GetCurrentTime().AsSeconds());

			// 1. Start Master Aldric audio once at DropPod_Intro_01 post-LoadMap playback start.
			if (!GActiveIntroVoice.bAudioStarted)
			{
				const float StartOffset = FantisNarrativeCore::ComputeIntroVoiceStartOffset(SeqSec, GIntroVoiceLeadInSec);
				if (StartOffset >= 0.0f)
				{
					const float Volume = GetCurrentMasterDialogueVolume();
					UAudioComponent* AudioComp = UGameplayStatics::SpawnSound2D(
						ActivePod,
						Wave,
						Volume,
						1.0f,
						StartOffset,
						nullptr,
						false,
						true);
					if (IsValid(AudioComp))
					{
						AudioComp->bIsUISound = true;
						GActiveIntroVoice.AudioComponent = AudioComp;
						GActiveIntroVoice.bAudioStarted = true;
						FFantisAudioPatcher::RegisterManagedAudioComponent(AudioComp, EFantisAudioBus::Dialogue, 1.0f);
						UE_LOG(
							LogFantisFactory,
							Log,
							TEXT("[Narrative] Playing Master Aldric intro VO (seq=%.2fs, leadIn=%.2fs, start=%.2fs, vol=%.2f)"),
							SeqSec,
							GIntroVoiceLeadInSec,
							StartOffset,
							Volume);
					}
				}
			}

			// 2. Open ImgMedia JPEG sequence on the same post-LoadMap tick so video isn't lost during level streaming.
			UMediaPlayer* MediaPlayer = WeakPlayer.Get();
			if (!GActiveIntroVoice.bVideoOpened && IsValid(MediaPlayer) && !IntroFramesDir.IsEmpty() && FPaths::DirectoryExists(IntroFramesDir))
			{
				MediaPlayer->Close();
				MediaPlayer->SetDesiredPlayerName(FName(TEXT("ImgMedia")));
				MediaPlayer->SetLooping(false);
				MediaPlayer->PlayOnOpen = true;
				const FString ImgUrl = FString(TEXT("img://")) + IntroFramesDir;
				const bool bOpened = MediaPlayer->OpenUrl(ImgUrl);
				GActiveIntroVoice.IntroMediaPlayer = MediaPlayer;
				GActiveIntroVoice.bVideoOpened = bOpened;
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[Narrative] Opened ImgMedia intro sequence -> '%s' (seq=%.2fs, ok=%d)"),
					*ImgUrl,
					SeqSec,
					bOpened ? 1 : 0);
			}

			// 3. Once ImgMedia finishes async folder scan and becomes Ready, seek-lock directly to live SeqSec.
			if (GActiveIntroVoice.bVideoOpened && !GActiveIntroVoice.bVideoSynced && IsValid(MediaPlayer) && MediaPlayer->IsReady())
			{
				const double DurSec = MediaPlayer->GetDuration().GetTotalSeconds();
				if (SeqSec >= 0.0f && SeqSec < static_cast<float>(DurSec - 0.1))
				{
					MediaPlayer->Seek(FTimespan::FromSeconds(SeqSec));
				}
				if (!MediaPlayer->IsPlaying())
				{
					MediaPlayer->Play();
				}
				GActiveIntroVoice.bVideoSynced = true;
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[Narrative] Synced ImgMedia cockpit video to seq=%.2fs (duration=%.2fs, playing=%d)"),
					SeqSec,
					DurSec,
					MediaPlayer->IsPlaying() ? 1 : 0);
			}

			const bool bVideoDoneOrUnavailable = !GActiveIntroVoice.bVideoOpened || GActiveIntroVoice.bVideoSynced;
			if ((GActiveIntroVoice.bAudioStarted && bVideoDoneOrUnavailable) || GActiveIntroVoice.ElapsedWaitSec > 20.0f)
			{
				PodWorld->GetTimerManager().ClearTimer(GActiveIntroVoice.SyncPollTimer);
				GActiveIntroVoice.SyncPollTimer.Invalidate();
			}
		}),
		PollIntervalSec,
		true);
}

void PlaySpireSlideCommand(const TArray<FString>& Args, UWorld* World)
{
	const bool bStopOnly = Args.Num() > 0 && Args[0].Equals(TEXT("stop"), ESearchCase::IgnoreCase);
	int32 PhaseNum = 1;
	if (!bStopOnly && Args.Num() > 0)
	{
		if (!LexTryParseString(PhaseNum, *Args[0]) || PhaseNum < 1 || PhaseNum > 5)
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Usage: ff.PlaySpireSlide <1-5|stop>"));
			if (GEngine)
			{
				GEngine->AddOnScreenDebugMessage(-1, 5.0f, FColor::Yellow, TEXT("Usage: ff.PlaySpireSlide <1-5|stop>"));
			}
			return;
		}
	}

	AFGPlayerController* PC = World ? Cast<AFGPlayerController>(World->GetFirstPlayerController()) : nullptr;
	UFGGameUI* GameUI = PC ? PC->GetGameUI() : nullptr;
	if (!IsValid(GameUI) && PC)
	{
		if (AFGHUD* HUD = PC->GetHUD<AFGHUD>())
		{
			GameUI = HUD->GetGameUI();
		}
	}
	if (!IsValid(GameUI))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] ff.PlaySpireSlide: UFGGameUI unavailable (load into a playable save first)."));
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Yellow, TEXT("Load into a playable save first, then run ff.PlaySpireSlide <1-5|stop>"));
		}
		return;
	}

	if (UFGAudioMessage* ActiveMsg = GameUI->GetActiveAudioMessage())
	{
		ActiveMsg->CancelPlayback();
	}

	if (bStopOnly)
	{
		UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] ff.PlaySpireSlide: Stopped active proclamation playback."));
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 3.0f, FColor::Cyan, TEXT("Stopped Spire proclamation playback."));
		}
		return;
	}

	EnsureSpecsIndexed();
	PatchSenderAssets();

	const FString MsgPath = FString::Printf(
		TEXT("/Game/FactoryGame/Narrative/ProjectAssembly/MSG_PA_Phase%d_Loading.MSG_PA_Phase%d_Loading"),
		PhaseNum,
		PhaseNum);
	UFGMessage* Msg = LoadObject<UFGMessage>(nullptr, *MsgPath);
	if (!IsValid(Msg))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] ff.PlaySpireSlide: Failed to load '%s'."), *MsgPath);
		return;
	}

	if (const FFantisNarrativeOverrideSpec* Spec = FindSpecForMessage(Msg))
	{
		PatchSingleMessageAsset(Msg, *Spec);
	}

	GameUI->PlayAudioMessage(Msg);
	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("[Narrative] ff.PlaySpireSlide: Triggered Phase %d (%s) via UFGGameUI::PlayAudioMessage."),
		PhaseNum,
		*Msg->GetName());
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(
			-1,
			4.0f,
			FColor::Cyan,
			FString::Printf(TEXT("Triggered Master Aldric Phase %d Spire Proclamation"), PhaseNum));
	}
}
} // namespace
#endif // !UE_SERVER

void FFantisNarrativePatcher::ApplyAllNarrativeOverrides()
{
#if !UE_SERVER
	if (!IsRuntimeGameContext())
	{
		return;
	}

	EnsureSpecsIndexed();
	PatchSenderAssets();
	PatchIntroVideoAndSequence();
	PatchOutroSequence();

	int32 PatchedCount = 0;
	for (const FFantisNarrativeOverrideSpec& Spec : GFantisNarrativeOverrides)
	{
		UFGMessage* Msg = LoadObject<UFGMessage>(nullptr, Spec.MessageObjectPath);
		if (IsValid(Msg))
		{
			PatchSingleMessageAsset(Msg, Spec);
			++PatchedCount;
		}
	}

	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("[Narrative] Patched %d/%d UFGMessage assets for Master Aldric."),
		PatchedCount,
		static_cast<int32>(UE_ARRAY_COUNT(GFantisNarrativeOverrides)));
#endif
}

void FFantisNarrativePatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	if (!IsRuntimeGameContext() || GbNarrativeHooksInstalled)
	{
		return;
	}
	GbNarrativeHooksInstalled = true;
	EnsureSpecsIndexed();

	GStoryBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGStorySubsystem,
		BeginPlay,
		[](AFGStorySubsystem* /*Self*/)
		{
			ApplyAllNarrativeOverrides();
		});

	GAudioMsgInitBeforeHandle = SUBSCRIBE_METHOD(
		UFGAudioMessage::InitMessage,
		[](auto& /*Scope*/, UFGAudioMessage* /*Self*/, UFGMessage* Message)
		{
			PatchSenderAssets();
			if (const FFantisNarrativeOverrideSpec* Spec = FindSpecForMessage(Message))
			{
				PatchSingleMessageAsset(Message, *Spec);
			}
		});

	GAudioMsgInitAfterHandle = SUBSCRIBE_METHOD_AFTER(
		UFGAudioMessage::InitMessage,
		[](UFGAudioMessage* Self, UFGMessage* Message)
		{
			if (!IsValid(Self))
			{
				return;
			}
			PruneAndStopActivePlayback(Self);

			const FFantisNarrativeOverrideSpec* Spec = FindSpecForMessage(Message);
			if (!Spec
				|| (Spec->AudioMode != EFantisNarrativeAudioMode::CustomFull
					&& Spec->AudioMode != EFantisNarrativeAudioMode::MixedAlienPreserve))
			{
				return;
			}

			FFantisActiveVoicePlayback Entry;
			Entry.Spec = Spec;
			Entry.bAudioStarted = false;
			Entry.bLastTurnWasAlien = false;

			for (FMessageDialogue& Dialogue : Self->mDialogueData)
			{
				if (!Entry.OriginalAkEvent.IsValid() && IsValid(Dialogue.AudioEvent))
				{
					FFantisFactoryModule::KeepAssetAlive(Dialogue.AudioEvent);
					Entry.OriginalAkEvent = Dialogue.AudioEvent;
				}
				Dialogue.AudioEvent = nullptr;
			}

			GActivePlaybacks.Add(TWeakObjectPtr<UFGAudioMessage>(Self), Entry);

			// Automatically launch the post-launch Eldritch Horror portal emergence synchronized to live MSG_PA_Outro
			if (Spec->AssetName && FCString::Stricmp(Spec->AssetName, TEXT("MSG_PA_Outro")) == 0)
			{
				if (UWorld* MsgWorld = Self->GetWorld())
				{
					FFantisVisualPatcher::StartEldritchEpilogue(MsgWorld, 0.0f, /*bIsTestRun=*/false);
				}
			}
		});

	GAudioMsgPlayNextAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGAudioMessage,
		PlayNextDialogue_Implementation,
		[](UFGAudioMessage* Self, bool bSkipToNextTimeStamp)
		{
			HandleAudioMessagePlayNextAfter(Self, bSkipToNextTimeStamp);
		});

	GAudioMsgCancelBeforeHandle = SUBSCRIBE_METHOD(
		UFGAudioMessage::CancelPlayback,
		[](auto& /*Scope*/, UFGAudioMessage* Self)
		{
			PruneAndStopActivePlayback(Self);
		});

	GAudioMsgFinishBeforeHandle = SUBSCRIBE_METHOD(
		UFGAudioMessage::FinishPlayback,
		[](auto& /*Scope*/, UFGAudioMessage* Self)
		{
			PruneAndStopActivePlayback(Self);
		});

	GAudioMsgDestructBeforeHandle = SUBSCRIBE_UOBJECT_METHOD(
		UFGAudioMessage,
		NativeDestruct,
		[](auto& /*Scope*/, UFGAudioMessage* Self)
		{
			PruneAndStopActivePlayback(Self);
		});

	GStartingPodSetupBeforeHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGStartingPod,
		Local_SetupIntroSequence_Implementation,
		[](auto& /*Scope*/, AFGStartingPod* /*Self*/)
		{
			PatchIntroVideoAndSequence();
		});

	GStartingPodSetupAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGStartingPod,
		Local_SetupIntroSequence_Implementation,
		[](AFGStartingPod* Self)
		{
			StartSyncedIntroVoiceForPod(Self);
		});

	GStartingPodSkipBeforeHandle = SUBSCRIBE_METHOD(
		AFGStartingPod::Local_SkipIntroSequence,
		[](auto& /*Scope*/, AFGStartingPod* Self)
		{
			StopActiveIntroVoiceIfMatching(Self);
		});

	GStartingPodStopBeforeHandle = SUBSCRIBE_METHOD(
		AFGStartingPod::StopIntroSequence,
		[](auto& /*Scope*/, AFGStartingPod* Self, bool /*bStopSequencer*/)
		{
			StopActiveIntroVoiceIfMatching(Self);
		});

	GStartingPodEndBeforeHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGStartingPod,
		Local_EndIntroSequence_Implementation,
		[](auto& /*Scope*/, AFGStartingPod* Self)
		{
			StopActiveIntroVoiceIfMatching(Self, /*bStopAudio=*/false);
		});

	GStartingPodEndPlayBeforeHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGStartingPod,
		EndPlay,
		[](auto& /*Scope*/, AFGStartingPod* Self, const EEndPlayReason::Type /*EndPlayReason*/)
		{
			StopActiveIntroVoiceIfMatching(Self);
		});

	GPostAkEventBeforeHandle = SUBSCRIBE_METHOD(
		UAkGameplayStatics::PostAkEvent,
		[](auto& Scope, UAkAudioEvent* AkEvent, AActor* /*Actor*/, int32 /*CallbackMask*/,
		   const FOnAkPostEventCallback& /*PostEventCallback*/,
		   const TArray<FAkExternalSourceInfo>& /*ExternalSources*/,
		   int32& PlayingID, bool /*bStopWhenAttachedToDestroyed*/)
		{
			if (!IsValid(AkEvent))
			{
				return;
			}
			const FString EventName = AkEvent->GetName();
			const FTCHARToUTF8 EvUtf8(*EventName);
			const bool bIsCinematicSuppress =
				EventName.Equals(TEXT("Play_Cinematic_DropPod"), ESearchCase::IgnoreCase)
				|| EventName.Equals(TEXT("Play_ADA_Presentation_Music_Test"), ESearchCase::IgnoreCase)
				|| FantisNarrativeCore::IsVanillaOutroAdaVoEventName(std::string_view(EvUtf8.Get(), EvUtf8.Length()));
			if (bIsCinematicSuppress)
			{
				PlayingID = 0;
				UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] Suppressed vanilla cinematic Wwise event '%s'."), *EventName);
				Scope.Override(nullptr);
			}
		});

	if (!GNarrativeWorldCleanupHandle.IsValid())
	{
		GNarrativeWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&OnNarrativeWorldCleanup);
	}

	GPlaySpireSlideCmd = IConsoleManager::Get().RegisterConsoleCommand(
		TEXT("ff.PlaySpireSlide"),
		TEXT("Trigger Master Aldric's Spire of Ascension Phase 1-5 slideshow proclamation on demand: ff.PlaySpireSlide <1-5|stop>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&PlaySpireSlideCommand),
		ECVF_Default);

	UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] Installed Master Aldric narrative runtime hooks."));
#endif
}

void FFantisNarrativePatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (!GbNarrativeHooksInstalled)
	{
		return;
	}
	GbNarrativeHooksInstalled = false;
	GbSendersPatched = false;

	if (GNarrativeWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GNarrativeWorldCleanupHandle);
		GNarrativeWorldCleanupHandle.Reset();
	}

	StopActiveIntroVoice();
	StopOutroVoice();
	GActiveOutroVoice = FFantisOutroVoiceState{};
	if (GReviewPreviewAudioComp.IsValid())
	{
		GReviewPreviewAudioComp->Stop();
	}
	GReviewPreviewAudioComp.Reset();
	GReviewPreviewAssetName.Reset();
	if (GAmbientAldricAudioComp.IsValid())
	{
		GAmbientAldricAudioComp->Stop();
	}
	GAmbientAldricAudioComp.Reset();
	StopAllActivePlaybacksForWorld(nullptr);
	GActivePlaybacks.Reset();
	GCachedSoundWaves.Empty();

	if (GStoryBeginPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGStorySubsystem, BeginPlay, GStoryBeginPlayHandle);
		GStoryBeginPlayHandle.Reset();
	}
	if (GAudioMsgInitBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(UFGAudioMessage::InitMessage, GAudioMsgInitBeforeHandle);
		GAudioMsgInitBeforeHandle.Reset();
	}
	if (GAudioMsgInitAfterHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(UFGAudioMessage::InitMessage, GAudioMsgInitAfterHandle);
		GAudioMsgInitAfterHandle.Reset();
	}
	if (GAudioMsgPlayNextAfterHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGAudioMessage, PlayNextDialogue_Implementation, GAudioMsgPlayNextAfterHandle);
		GAudioMsgPlayNextAfterHandle.Reset();
	}
	if (GAudioMsgCancelBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(UFGAudioMessage::CancelPlayback, GAudioMsgCancelBeforeHandle);
		GAudioMsgCancelBeforeHandle.Reset();
	}
	if (GAudioMsgFinishBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(UFGAudioMessage::FinishPlayback, GAudioMsgFinishBeforeHandle);
		GAudioMsgFinishBeforeHandle.Reset();
	}
	if (GAudioMsgDestructBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGAudioMessage, NativeDestruct, GAudioMsgDestructBeforeHandle);
		GAudioMsgDestructBeforeHandle.Reset();
	}
	if (GStartingPodSetupBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_SetupIntroSequence_Implementation, GStartingPodSetupBeforeHandle);
		GStartingPodSetupBeforeHandle.Reset();
	}
	if (GStartingPodSetupAfterHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_SetupIntroSequence_Implementation, GStartingPodSetupAfterHandle);
		GStartingPodSetupAfterHandle.Reset();
	}
	if (GStartingPodSkipBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGStartingPod::Local_SkipIntroSequence, GStartingPodSkipBeforeHandle);
		GStartingPodSkipBeforeHandle.Reset();
	}
	if (GStartingPodStopBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGStartingPod::StopIntroSequence, GStartingPodStopBeforeHandle);
		GStartingPodStopBeforeHandle.Reset();
	}
	if (GStartingPodEndBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, Local_EndIntroSequence_Implementation, GStartingPodEndBeforeHandle);
		GStartingPodEndBeforeHandle.Reset();
	}
	if (GStartingPodEndPlayBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGStartingPod, EndPlay, GStartingPodEndPlayBeforeHandle);
		GStartingPodEndPlayBeforeHandle.Reset();
	}
	if (GPostAkEventBeforeHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(UAkGameplayStatics::PostAkEvent, GPostAkEventBeforeHandle);
		GPostAkEventBeforeHandle.Reset();
	}
	if (GPlaySpireSlideCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GPlaySpireSlideCmd);
		GPlaySpireSlideCmd = nullptr;
	}
#endif
}

void FFantisNarrativePatcher::PatchOutroSequence()
{
#if !UE_SERVER
	if (!IsRuntimeGameContext())
	{
		return;
	}

	ULevelSequence* OutroSeq = LoadObject<ULevelSequence>(
		nullptr, TEXT("/Game/FactoryGame/Buildable/Factory/ProjectAssembly/Sequences/Sequence_PA_Launch.Sequence_PA_Launch"));
	if (!IsValid(OutroSeq))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] Failed to load Sequence_PA_Launch for ADA VO muting."));
		return;
	}
	FFantisFactoryModule::KeepAssetAlive(OutroSeq);

	UMovieScene* MovieScene = OutroSeq->GetMovieScene();
	if (!IsValid(MovieScene))
	{
		return;
	}

	FObjectProperty* AkEventProp = FindFProperty<FObjectProperty>(
		UMovieSceneAkAudioEventSection::StaticClass(), TEXT("Event"));
	int32 MutedVoCount = 0;
	int32 MutedSfxCount = 0;
	float MinVoStartSec = 1e9f;

	const TArray<UMovieSceneSection*> AllSections = MovieScene->GetAllSections();
	for (UMovieSceneSection* Section : AllSections)
	{
		UMovieSceneAkAudioEventSection* AkSection = Cast<UMovieSceneAkAudioEventSection>(Section);
		if (!IsValid(AkSection) || !AkSection->IsActive())
		{
			continue;
		}
		FString EventName = AkSection->GetEventName();
		if (EventName.IsEmpty() && AkEventProp)
		{
			if (UObject* EvObj = AkEventProp->GetObjectPropertyValue_InContainer(AkSection))
			{
				EventName = EvObj->GetName();
			}
		}
		if (EventName.IsEmpty())
		{
			continue;
		}

		const FTCHARToUTF8 EvUtf8(*EventName);
		const bool bIsOutroVo = EventName.StartsWith(TEXT("Play_VO_"), ESearchCase::IgnoreCase)
			|| FantisNarrativeCore::IsVanillaOutroAdaVoEventName(std::string_view(EvUtf8.Get(), EvUtf8.Length()));
		const bool bIsSciFiPaAudio = EventName.Contains(TEXT("PA_Sequence"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("F_PA_Music"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("ProjectAssembly"), ESearchCase::IgnoreCase);
		if (!bIsOutroVo && !bIsSciFiPaAudio)
		{
			continue;
		}

		float StartSec = 0.0f;
		float EndSec = 0.0f;
		if (AkSection->GetTypedOuter<UMovieScene>() != nullptr)
		{
			if (AkSection->HasStartFrame())
			{
				StartSec = AkSection->GetStartTime();
			}
			if (AkSection->HasEndFrame())
			{
				EndSec = AkSection->GetEndTime();
			}
		}

		if (bIsOutroVo)
		{
			MinVoStartSec = FMath::Min(MinVoStartSec, StartSec);
			++MutedVoCount;
		}
		else
		{
			++MutedSfxCount;
		}

		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[Narrative] Muting Sequence_PA_Launch audio section '%s' (VO=%d) [%.2fs .. %.2fs]"),
			*EventName,
			bIsOutroVo ? 1 : 0,
			StartSec,
			EndSec);

		if (AkEventProp)
		{
			AkEventProp->SetObjectPropertyValue_InContainer(AkSection, nullptr);
		}
		if (AkSection->EventTracker.IsValid())
		{
			AkSection->EventTracker->Event = nullptr;
			AkSection->EventTracker->EventName.Empty();
		}
		AkSection->SetIsActive(false);
	}

	if (MutedVoCount > 0 && MinVoStartSec < 1e8f && MinVoStartSec >= 0.0f)
	{
		GActiveOutroVoice.LeadInSec = MinVoStartSec;
		GActiveOutroVoice.bLeadInMeasured = true;
	}

	if (MutedVoCount > 0 || MutedSfxCount > 0)
	{
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[Narrative] Patched Sequence_PA_Launch (MutedVO=%d, MutedSciFiSFX=%d, MeasuredLeadIn=%.2fs)."),
			MutedVoCount,
			MutedSfxCount,
			GActiveOutroVoice.LeadInSec);
	}
#endif
}

float FFantisNarrativePatcher::GetOutroVoiceLeadInSec()
{
#if !UE_SERVER
	return GActiveOutroVoice.LeadInSec;
#else
	return 13.5f;
#endif
}

bool FFantisNarrativePatcher::StartOutroVoice(UWorld* World, float StartOffsetSec)
{
#if !UE_SERVER
	if (!IsRuntimeGameContext() || !IsValid(World) || !World->IsGameWorld() || !IsInGameThread())
	{
		return false;
	}

	PatchOutroSequence();
	StopOutroVoice();

	const FFantisNarrativeOverrideSpec* OutroSpec = FindSpecByAssetName(TEXT("MSG_OutroSequence"));
	if (!OutroSpec || !OutroSpec->SoundWaveAssetPath || OutroSpec->SoundWaveAssetPath[0] == TEXT('\0'))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] MSG_OutroSequence override spec missing."));
		return false;
	}

	if (StartOffsetSec >= (OutroSpec->TotalDurationSec - 0.25f))
	{
		return false;
	}

	USoundWave* OutroWave = LoadAndKeepSoundWave(OutroSpec->SoundWaveAssetPath);
	if (!IsValid(OutroWave))
	{
		return false;
	}

	const float ClampedOffset = FMath::Max(0.0f, StartOffsetSec);
	const float Volume = GetCurrentMasterDialogueVolume();
	UAudioComponent* AudioComp = UGameplayStatics::SpawnSound2D(
		World,
		OutroWave,
		Volume,
		1.0f,
		ClampedOffset,
		nullptr,
		false,
		true);
	if (!IsValid(AudioComp))
	{
		return false;
	}

	AudioComp->bIsUISound = true;
	GActiveOutroVoice.AudioComponent = AudioComp;
	FFantisAudioPatcher::RegisterManagedAudioComponent(AudioComp, EFantisAudioBus::Dialogue, 1.0f);
	UE_LOG(
		LogFantisFactory,
		Log,
		TEXT("[Narrative] Playing Master Aldric Phase 5 outro VO (offset=%.2fs, vol=%.2f, leadIn=%.2fs)."),
		ClampedOffset,
		Volume,
		GActiveOutroVoice.LeadInSec);
	return true;
#else
	return false;
#endif
}

void FFantisNarrativePatcher::StopOutroVoice()
{
#if !UE_SERVER
	if (GActiveOutroVoice.AudioComponent.IsValid())
	{
		GActiveOutroVoice.AudioComponent->Stop();
		UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] Stopped active Master Aldric Phase 5 outro VO."));
	}
	GActiveOutroVoice.AudioComponent.Reset();
#endif
}

bool FFantisNarrativePatcher::IsOutroVoiceActive()
{
#if !UE_SERVER
	return GActiveOutroVoice.AudioComponent.IsValid() && GActiveOutroVoice.AudioComponent->IsPlaying();
#else
	return false;
#endif
}

bool FFantisNarrativePatcher::PlayEldritchOutroMessage(UWorld* World)
{
#if !UE_SERVER
	if (!IsRuntimeGameContext() || !IsValid(World) || !World->IsGameWorld() || !IsInGameThread())
	{
		return false;
	}

	AFGPlayerController* PC = Cast<AFGPlayerController>(World->GetFirstPlayerController());
	UFGGameUI* GameUI = PC ? PC->GetGameUI() : nullptr;
	if (!IsValid(GameUI) && PC)
	{
		if (AFGHUD* HUD = PC->GetHUD<AFGHUD>())
		{
			GameUI = HUD->GetGameUI();
		}
	}
	if (!IsValid(GameUI))
	{
		return false;
	}

	if (UFGAudioMessage* ActiveMsg = GameUI->GetActiveAudioMessage())
	{
		ActiveMsg->CancelPlayback();
	}

	EnsureSpecsIndexed();
	PatchSenderAssets();

	UFGMessage* Msg = LoadObject<UFGMessage>(
		nullptr, TEXT("/Game/FactoryGame/Narrative/ProjectAssembly/MSG_PA_Outro.MSG_PA_Outro"));
	if (!IsValid(Msg))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[Narrative] PlayEldritchOutroMessage: Failed to load MSG_PA_Outro."));
		return false;
	}
	if (const FFantisNarrativeOverrideSpec* Spec = FindSpecForMessage(Msg))
	{
		PatchSingleMessageAsset(Msg, *Spec);
	}
	GameUI->PlayAudioMessage(Msg);
	UE_LOG(LogFantisFactory, Log, TEXT("[Narrative] Triggered MSG_PA_Outro via UFGGameUI::PlayAudioMessage."));
	return true;
#else
	(void)World;
	return false;
#endif
}

void FFantisNarrativePatcher::StopEldritchOutroMessage(UWorld* World)
{
#if !UE_SERVER
	if (!IsValid(World) || !IsInGameThread())
	{
		return;
	}
	AFGPlayerController* PC = Cast<AFGPlayerController>(World->GetFirstPlayerController());
	UFGGameUI* GameUI = PC ? PC->GetGameUI() : nullptr;
	if (!IsValid(GameUI) && PC)
	{
		if (AFGHUD* HUD = PC->GetHUD<AFGHUD>())
		{
			GameUI = HUD->GetGameUI();
		}
	}
	if (IsValid(GameUI))
	{
		if (UFGAudioMessage* ActiveMsg = GameUI->GetActiveAudioMessage())
		{
			ActiveMsg->CancelPlayback();
		}
	}
#else
	(void)World;
#endif
}

void FFantisNarrativePatcher::GetAllNarrativeClips(TArray<FFantisNarrativeClipInfo>& OutClips)
{
	OutClips.Reset();
#if !UE_SERVER
	OutClips.Reserve(static_cast<int32>(UE_ARRAY_COUNT(GFantisNarrativeOverrides)));
	for (const FFantisNarrativeOverrideSpec& Spec : GFantisNarrativeOverrides)
	{
		FFantisNarrativeClipInfo Info;
		Info.AssetName = Spec.AssetName ? FString(Spec.AssetName) : FString();
		Info.Category = (Spec.Category && Spec.Category[0] != TEXT('\0')) ? FString(Spec.Category) : TEXT("Other");
		Info.Title = Spec.Title ? FString(Spec.Title) : FString();
		Info.TotalDurationSec = Spec.TotalDurationSec;

		switch (Spec.AudioMode)
		{
		case EFantisNarrativeAudioMode::CustomFull:
			Info.AudioModeLabel = TEXT("Aldric");
			break;
		case EFantisNarrativeAudioMode::MixedAlienPreserve:
			Info.AudioModeLabel = TEXT("2-Way Alien");
			Info.bIsMixedAlien = true;
			break;
		case EFantisNarrativeAudioMode::FixedTimeline:
			Info.AudioModeLabel = TEXT("Cutscene");
			Info.bIsFixedTimeline = true;
			break;
		default:
			Info.AudioModeLabel = TEXT("SubOnly");
			break;
		}

		Info.Subtitles.Reserve(Spec.NumSubtitles);
		for (int32 i = 0; i < Spec.NumSubtitles; ++i)
		{
			const FFantisSubtitleOverrideSpec& Sub = Spec.Subtitles[i];
			FFantisNarrativeSubtitleLineInfo Line;
			Line.Index = Sub.Index;
			Line.SenderKind = Sub.SenderKind ? FString(Sub.SenderKind) : FString();
			Line.Text = Sub.Text ? FString(Sub.Text) : FString();
			Line.TimeStamp = Sub.TimeStamp;
			Line.AudioOffsetSec = Sub.AudioOffsetSec;
			Line.DurationSec = Sub.DurationSec;

			if (Info.FirstLinePreview.IsEmpty() && !Line.Text.IsEmpty() && !Line.SenderKind.Equals(TEXT("pause"), ESearchCase::IgnoreCase))
			{
				Info.FirstLinePreview = Line.Text;
			}
			Info.Subtitles.Add(MoveTemp(Line));
		}

		if (Info.FirstLinePreview.IsEmpty() && !Info.Title.IsEmpty())
		{
			Info.FirstLinePreview = Info.Title;
		}

		OutClips.Add(MoveTemp(Info));
	}
#endif
}

void FFantisNarrativePatcher::StopActiveNarrativeClip(UWorld* World)
{
#if !UE_SERVER
	if (!IsInGameThread() || !IsRuntimeGameContext())
	{
		return;
	}
	if (GReviewPreviewAudioComp.IsValid())
	{
		GReviewPreviewAudioComp->Stop();
	}
	GReviewPreviewAudioComp.Reset();
	GReviewPreviewAssetName.Reset();
	if (GAmbientAldricAudioComp.IsValid())
	{
		GAmbientAldricAudioComp->Stop();
	}
	GAmbientAldricAudioComp.Reset();

	if (IsValid(World))
	{
		if (AFGPlayerController* PC = Cast<AFGPlayerController>(World->GetFirstPlayerController()))
		{
			UFGGameUI* GameUI = PC->GetGameUI();
			if (!IsValid(GameUI))
			{
				if (AFGHUD* HUD = PC->GetHUD<AFGHUD>())
				{
					GameUI = HUD->GetGameUI();
				}
			}
			if (IsValid(GameUI))
			{
				if (UFGAudioMessage* ActiveMsg = GameUI->GetActiveAudioMessage())
				{
					ActiveMsg->CancelPlayback();
				}
			}
		}
	}
#endif
}

bool FFantisNarrativePatcher::PlayNarrativeClipByAssetName(UWorld* World, const FString& AssetName)
{
#if !UE_SERVER
	if (!IsInGameThread() || !IsRuntimeGameContext() || !IsValid(World) || AssetName.IsEmpty())
	{
		return false;
	}

	EnsureSpecsIndexed();
	PatchSenderAssets();

	const FFantisNarrativeOverrideSpec* Spec = FindSpecByAssetName(*AssetName);
	if (!Spec)
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[AudioReview] Unknown narrative asset '%s'."), *AssetName);
		return false;
	}

	StopActiveNarrativeClip(World);

	// Cutscene fixed-timeline clips (Intro/Outro) play their master SoundWave directly.
	if (Spec->AudioMode == EFantisNarrativeAudioMode::FixedTimeline)
	{
		if (!Spec->SoundWaveAssetPath || Spec->SoundWaveAssetPath[0] == TEXT('\0'))
		{
			return false;
		}
		USoundWave* Wave = LoadAndKeepSoundWave(Spec->SoundWaveAssetPath);
		if (!IsValid(Wave))
		{
			return false;
		}
		UAudioComponent* Comp = UGameplayStatics::SpawnSound2D(
			World,
			Wave,
			GetCurrentMasterDialogueVolume(),
			1.0f,
			0.0f,
			nullptr,
			false,
			true);
		if (!IsValid(Comp))
		{
			return false;
		}
		Comp->bIsUISound = true;
		GReviewPreviewAudioComp = Comp;
		GReviewPreviewAssetName = AssetName;
		FFantisAudioPatcher::RegisterManagedAudioComponent(Comp, EFantisAudioBus::Dialogue, 1.0f);
		UE_LOG(LogFantisFactory, Log, TEXT("[AudioReview] Playing FixedTimeline preview '%s'."), *AssetName);
		return true;
	}

	AFGPlayerController* PC = Cast<AFGPlayerController>(World->GetFirstPlayerController());
	UFGGameUI* GameUI = PC ? PC->GetGameUI() : nullptr;
	if (!IsValid(GameUI) && PC)
	{
		if (AFGHUD* HUD = PC->GetHUD<AFGHUD>())
		{
			GameUI = HUD->GetGameUI();
		}
	}
	if (!IsValid(GameUI))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[AudioReview] UFGGameUI unavailable; cannot play '%s'."), *AssetName);
		return false;
	}

	UFGMessage* Msg = LoadObject<UFGMessage>(nullptr, Spec->MessageObjectPath);
	if (!IsValid(Msg))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[AudioReview] Failed to load UFGMessage '%s'."), Spec->MessageObjectPath);
		return false;
	}

	PatchSingleMessageAsset(Msg, *Spec);
	GameUI->PlayAudioMessage(Msg);
	UE_LOG(LogFantisFactory, Log, TEXT("[AudioReview] Playing '%s' (%s) via UFGGameUI::PlayAudioMessage."), *AssetName, Spec->Category ? Spec->Category : TEXT("?"));
	return true;
#else
	return false;
#endif
}

FString FFantisNarrativePatcher::GetActiveNarrativeClipAssetName(UWorld* World)
{
#if !UE_SERVER
	if (GReviewPreviewAudioComp.IsValid() && GReviewPreviewAudioComp->IsPlaying() && !GReviewPreviewAssetName.IsEmpty())
	{
		return GReviewPreviewAssetName;
	}
	for (const TPair<TWeakObjectPtr<UFGAudioMessage>, FFantisActiveVoicePlayback>& Pair : GActivePlaybacks)
	{
		if (Pair.Key.IsValid() && Pair.Value.Spec && Pair.Value.Spec->AssetName)
		{
			return FString(Pair.Value.Spec->AssetName);
		}
	}
#endif
	return FString();
}

bool FFantisNarrativePatcher::IsAnyNarrativeVoicePlaying()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return false;
	}
	if (GActiveIntroVoice.bAudioStarted && GActiveIntroVoice.AudioComponent.IsValid() && GActiveIntroVoice.AudioComponent->IsPlaying())
	{
		return true;
	}
	if (GActiveOutroVoice.AudioComponent.IsValid() && GActiveOutroVoice.AudioComponent->IsPlaying())
	{
		return true;
	}
	if (GReviewPreviewAudioComp.IsValid() && GReviewPreviewAudioComp->IsPlaying())
	{
		return true;
	}
	if (GAmbientAldricAudioComp.IsValid() && GAmbientAldricAudioComp->IsPlaying())
	{
		return true;
	}
	for (const TPair<TWeakObjectPtr<UFGAudioMessage>, FFantisActiveVoicePlayback>& Pair : GActivePlaybacks)
	{
		if (Pair.Key.IsValid())
		{
			return true;
		}
	}
#endif
	return false;
}

bool FFantisNarrativePatcher::PlayAmbientAldricQuip(UWorld* World, const TCHAR* SoundWaveAssetPath, const TCHAR* SubtitleText)
{
#if !UE_SERVER
	if (!IsInGameThread() || !IsRuntimeGameContext() || !IsValid(World) || !SoundWaveAssetPath || SoundWaveAssetPath[0] == TEXT('\0'))
	{
		return false;
	}
	if (IsAnyNarrativeVoicePlaying())
	{
		return false;
	}

	USoundWave* Wave = LoadAndKeepSoundWave(SoundWaveAssetPath);
	if (!IsValid(Wave))
	{
		return false;
	}

	const float Volume = GetCurrentMasterDialogueVolume();
	if (Volume <= 0.001f)
	{
		return false;
	}

	UAudioComponent* Comp = UGameplayStatics::SpawnSound2D(
		World,
		Wave,
		Volume,
		1.0f,
		0.0f,
		nullptr,
		false,
		true);
	if (!IsValid(Comp))
	{
		return false;
	}
	Comp->bIsUISound = true;
	GAmbientAldricAudioComp = Comp;
	FFantisAudioPatcher::RegisterManagedAudioComponent(Comp, EFantisAudioBus::Dialogue, 1.0f);

	if (SubtitleText && SubtitleText[0] != TEXT('\0'))
	{
		if (AFGChatManager* Chat = AFGChatManager::Get(World))
		{
			FChatMessageStruct Msg;
			Msg.MessageType = EFGChatMessageType::CMT_CustomMessage;
			Msg.MessageSender = FText::FromString(TEXT("Master Aldric"));
			Msg.MessageSenderColor = FLinearColor(0.96f, 0.78f, 0.34f, 1.0f);
			Msg.MessageText = FText::FromString(SubtitleText);
			const AGameStateBase* GS = World->GetGameState();
			Msg.ServerTimeStamp = GS ? GS->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
			Msg.bIsLocalPlayerMessage = true;
			Chat->AddChatMessageToReceived(Msg);
		}
	}
	return true;
#else
	(void)World;
	(void)SoundWaveAssetPath;
	(void)SubtitleText;
	return false;
#endif
}
