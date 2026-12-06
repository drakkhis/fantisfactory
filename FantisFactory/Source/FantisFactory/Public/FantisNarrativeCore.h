#pragma once

#include <cstdint>
#include <string_view>

namespace FantisNarrativeCore
{
/**
 * Normalizes a raw Satisfactory audio option value (either [0..1] or [0..100])
 * into a clamped linear multiplier in [0.0, 1.0].
 */
constexpr float NormalizeAudioOptionVolume(float RawValue) noexcept
{
	if (RawValue <= 0.0f)
	{
		return 0.0f;
	}
	const float Scaled = (RawValue > 1.01f) ? (RawValue * 0.01f) : RawValue;
	return (Scaled > 1.0f) ? 1.0f : Scaled;
}

/**
 * Computes effective Master Aldric voice playback volume from Master and Dialogue sliders.
 */
constexpr float ComputeEffectiveVoiceVolume(float RawMasterVol, float RawDialogueVol) noexcept
{
	return NormalizeAudioOptionVolume(RawMasterVol) * NormalizeAudioOptionVolume(RawDialogueVol);
}

/**
 * Computes how long the current subtitle segment should remain active before advancing
 * or finishing playback, guarded against inverted timestamps or negative lengths.
 */
constexpr float ComputeSegmentDisplayDuration(
	int32_t CurrentIndex,
	int32_t TotalSegments,
	const float* Timestamps,
	float TotalAudioDurationSec,
	float FinalTailPaddingSec = 0.20f) noexcept
{
	if (TotalSegments <= 0 || Timestamps == nullptr || CurrentIndex < 0 || CurrentIndex >= TotalSegments)
	{
		return 0.30f;
	}

	const float CurrentTs = (Timestamps[CurrentIndex] > 0.0f) ? Timestamps[CurrentIndex] : 0.0f;
	if (CurrentIndex + 1 < TotalSegments)
	{
		const float Delta = Timestamps[CurrentIndex + 1] - CurrentTs;
		return (Delta > 0.15f) ? Delta : 0.15f;
	}

	const float Tail = (TotalAudioDurationSec - CurrentTs) + FinalTailPaddingSec;
	return (Tail > 0.30f) ? Tail : 0.30f;
}

/**
 * Validates that a Wwise-ready WAV satisfies 48 kHz mono positive duration invariants.
 */
constexpr bool IsValidWaveAudioMetrics(int32_t SampleRate, int32_t Channels, float DurationSec) noexcept
{
	return SampleRate == 48000 && Channels == 1 && DurationSec > 0.1f;
}

/**
 * Computes the playback seek offset into Master Aldric's fixed-timeline intro WAV
 * given the current DropPod LevelSequence time and lead-in offset (returns < 0 before lead-in).
 */
constexpr float ComputeIntroVoiceStartOffset(float SequenceTimeSec, float LeadInSec) noexcept
{
	const float EffectiveLeadIn = (LeadInSec > 0.0f) ? LeadInSec : 0.0f;
	if (SequenceTimeSec < EffectiveLeadIn)
	{
		return -1.0f;
	}
	return SequenceTimeSec - EffectiveLeadIn;
}

/**
 * Computes display duration for an Alien or pause turn inside a mixed conversation
 * using vanilla inter-subtitle delta or remaining Wwise event tail duration.
 */
constexpr float ComputeMixedAlienSegmentDuration(
	float CurrentVanillaTs,
	float NextVanillaTs,
	bool bHasNext,
	float EventMaxDurationSec,
	float TailPaddingSec = 0.25f) noexcept
{
	if (bHasNext)
	{
		const float Delta = NextVanillaTs - CurrentVanillaTs;
		return (Delta > 0.20f) ? Delta : 0.20f;
	}

	const float EffectiveEnd = (EventMaxDurationSec > CurrentVanillaTs + 0.30f)
		? EventMaxDurationSec
		: (CurrentVanillaTs + 4.50f);
	const float Tail = (EffectiveEnd - CurrentVanillaTs) + TailPaddingSec;
	return (Tail > 0.50f) ? Tail : 0.50f;
}

/**
 * Evaluates a clamped cubic ease-out curve on T in [0.0, 1.0].
 */
constexpr float ComputeEaseOutCubic(float T) noexcept
{
	const float Clamped = (T <= 0.0f) ? 0.0f : ((T >= 1.0f) ? 1.0f : T);
	const float Inv = 1.0f - Clamped;
	return 1.0f - (Inv * Inv * Inv);
}

/**
 * Evaluates a two-stage wax-seal slam overshoot curve (1.65 -> 0.94 -> 1.00).
 */
constexpr float ComputeStampOvershootScale(float T) noexcept
{
	if (T <= 0.0f)
	{
		return 1.65f;
	}
	if (T >= 1.0f)
	{
		return 1.00f;
	}
	constexpr float Pivot = 0.65f;
	if (T < Pivot)
	{
		const float U = T / Pivot;
		const float Inv = 1.0f - U;
		const float Ease = 1.0f - (Inv * Inv);
		return 1.65f + (0.94f - 1.65f) * Ease;
	}
	const float U = (T - Pivot) / (1.0f - Pivot);
	const float Inv = 1.0f - U;
	const float Ease = 1.0f - (Inv * Inv);
	return 0.94f + (1.00f - 0.94f) * Ease;
}

/**
 * Computes normalized reveal progress for a slide beat sprite given elapsed slide time.
 * Returns -1.0 before StartTimeSec, [0.0, 1.0] during reveal, and 1.0 thereafter.
 */
constexpr float ComputeBeatNormalizedProgress(
	float SlideElapsedSec,
	float StartTimeSec,
	float AnimDurationSec) noexcept
{
	const float EffectiveStart = (StartTimeSec > 0.0f) ? StartTimeSec : 0.0f;
	if (SlideElapsedSec < EffectiveStart)
	{
		return -1.0f;
	}
	if (AnimDurationSec <= 0.001f)
	{
		return 1.0f;
	}
	const float Progress = (SlideElapsedSec - EffectiveStart) / AnimDurationSec;
	return (Progress >= 1.0f) ? 1.0f : Progress;
}

/**
 * Computes the gentle background bardic accompaniment volume from Master and Music sliders.
 */
constexpr float ComputePresentationMusicVolume(
	float RawMasterVol,
	float RawMusicVol,
	float BedGain = 0.18f) noexcept
{
	const float ClampedGain = (BedGain <= 0.0f) ? 0.0f : ((BedGain >= 1.0f) ? 1.0f : BedGain);
	return NormalizeAudioOptionVolume(RawMasterVol) * NormalizeAudioOptionVolume(RawMusicVol) * ClampedGain;
}

[[nodiscard]] constexpr char ToLowerAscii(const char Ch) noexcept
{
	return (Ch >= 'A' && Ch <= 'Z') ? static_cast<char>(Ch + ('a' - 'A')) : Ch;
}

[[nodiscard]] constexpr bool ContainsAsciiIgnoreCase(
	std::string_view Haystack,
	std::string_view Needle) noexcept
{
	if (Needle.empty() || Haystack.size() < Needle.size())
	{
		return false;
	}
	for (size_t i = 0; i + Needle.size() <= Haystack.size(); ++i)
	{
		bool bMatch = true;
		for (size_t j = 0; j < Needle.size(); ++j)
		{
			if (ToLowerAscii(Haystack[i + j]) != ToLowerAscii(Needle[j]))
			{
				bMatch = false;
				break;
			}
		}
		if (bMatch)
		{
			return true;
		}
	}
	return false;
}

/**
 * Returns true if the Wwise event name is one of the 13 vanilla ADA Phase 5 Outro
 * LevelSequence VO tracks (Play_VO_ProjectAssemblyTest_VO_Outro_01..11,13 or
 * Play_VO_ProjectAssembly_Test_VO_Outro_12).
 */
[[nodiscard]] constexpr bool IsVanillaOutroAdaVoEventName(std::string_view EventName) noexcept
{
	return ContainsAsciiIgnoreCase(EventName, "ProjectAssemblyTest_VO_Outro")
		|| ContainsAsciiIgnoreCase(EventName, "ProjectAssembly_Test_VO_Outro");
}

/**
 * Computes playback seek offset into Master Aldric's fixed-timeline Phase 5 outro WAV
 * given current Sequence_PA_Launch playback time and lead-in offset (< 0 before lead-in).
 */
[[nodiscard]] constexpr float ComputeOutroVoiceStartOffset(float SequenceTimeSec, float LeadInSec) noexcept
{
	const float EffectiveLeadIn = (LeadInSec > 0.0f) ? LeadInSec : 0.0f;
	if (SequenceTimeSec < EffectiveLeadIn)
	{
		return -1.0f;
	}
	return SequenceTimeSec - EffectiveLeadIn;
}
} // namespace FantisNarrativeCore
