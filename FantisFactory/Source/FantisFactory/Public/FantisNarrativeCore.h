#pragma once

#include <cstdint>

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
} // namespace FantisNarrativeCore
