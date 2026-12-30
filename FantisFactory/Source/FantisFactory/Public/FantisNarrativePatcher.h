#pragma once

#include "CoreMinimal.h"

struct FFantisNarrativeSubtitleLineInfo
{
	int32 Index = 0;
	FString SenderKind;
	FString Text;
	float TimeStamp = 0.0f;
	float AudioOffsetSec = 0.0f;
	float DurationSec = 0.0f;
};

struct FFantisNarrativeClipInfo
{
	FString AssetName;
	FString Category;
	FString Title;
	FString AudioModeLabel;
	bool bIsMixedAlien = false;
	bool bIsFixedTimeline = false;
	float TotalDurationSec = 0.0f;
	FString FirstLinePreview;
	TArray<FFantisNarrativeSubtitleLineInfo> Subtitles;
};

/**
 * Patches vanilla Satisfactory ADA senders, UFGMessage assets, and UFGAudioMessage
 * playback at runtime with Master Aldric fantasy texts and synthesized voiceovers.
 */
class FANTISFACTORY_API FFantisNarrativePatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void ApplyAllNarrativeOverrides();

	static void PatchOutroSequence();
	static float GetOutroVoiceLeadInSec();
	static bool StartOutroVoice(class UWorld* World, float StartOffsetSec = 0.0f);
	static void StopOutroVoice();
	static bool IsOutroVoiceActive();
	static bool PlayEldritchOutroMessage(class UWorld* World);
	static void StopEldritchOutroMessage(class UWorld* World);

	static void GetAllNarrativeClips(TArray<FFantisNarrativeClipInfo>& OutClips);
	static bool PlayNarrativeClipByAssetName(class UWorld* World, const FString& AssetName);
	static void StopActiveNarrativeClip(class UWorld* World);
	static FString GetActiveNarrativeClipAssetName(class UWorld* World);

	static bool IsAnyNarrativeVoicePlaying();
	static bool PlayAmbientAldricQuip(class UWorld* World, const TCHAR* SoundWaveAssetPath, const TCHAR* SubtitleText);
};
