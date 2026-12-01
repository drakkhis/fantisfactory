#pragma once

#include <algorithm>
#include <cstdint>

namespace FantisAudioCore
{
/**
 * Normalizes a raw Satisfactory audio option value (either [0..1] or [0..100])
 * into a clamped linear multiplier in [0.0, 1.0].
 */
constexpr float NormalizeSliderVolume(float RawValue) noexcept
{
	if (RawValue <= 0.0f)
	{
		return 0.0f;
	}
	const float Scaled = (RawValue > 1.01f) ? (RawValue * 0.01f) : RawValue;
	return (Scaled > 1.0f) ? 1.0f : Scaled;
}

/**
 * Computes effective playback volume from Satisfactory's hierarchical buses:
 * Master * SoundEffects * Category * ItemBus * ExtraGain.
 */
constexpr float ComputeEffectiveVolume(
	float RawMasterVol,
	float RawSfxVol,
	float RawCategoryVol,
	float RawItemBusVol = 1.0f,
	float ExtraGain = 1.0f) noexcept
{
	const float Base = NormalizeSliderVolume(RawMasterVol)
		* NormalizeSliderVolume(RawSfxVol)
		* NormalizeSliderVolume(RawCategoryVol)
		* NormalizeSliderVolume(RawItemBusVol);
	if (ExtraGain <= 0.0f)
	{
		return 0.0f;
	}
	const float Scaled = Base * ExtraGain;
	return (Scaled > 2.0f) ? 2.0f : Scaled;
}

/**
 * Maps factory clock potential [0.01..2.50] smoothly into a warm acoustic pitch range
 * [0.82..1.25] so 250% overclocked workshops sound brisk without chipmunk distortion.
 */
constexpr float ComputeOverclockPitch(float Potential) noexcept
{
	const float Clamped = (Potential < 0.01f) ? 0.01f : ((Potential > 2.50f) ? 2.50f : Potential);
	if (Clamped <= 1.0f)
	{
		// 0.01 -> 0.82, 1.0 -> 1.00
		return 0.82f + (Clamped - 0.01f) * (0.18f / 0.99f);
	}
	// 1.0 -> 1.00, 2.50 -> 1.25
	return 1.00f + (Clamped - 1.0f) * (0.25f / 1.50f);
}

/**
 * Computes acoustic volume and pitch multipliers for Windmills based on live sail angular velocity.
 */
constexpr void ComputeWindmillAudioParams(
	float SpinDegPerSec,
	float MaxSpinDegPerSec,
	float& OutVolumeScale,
	float& OutPitchScale) noexcept
{
	if (SpinDegPerSec <= 1.0f || MaxSpinDegPerSec <= 1.0f)
	{
		OutVolumeScale = 0.0f;
		OutPitchScale = 0.78f;
		return;
	}
	const float Ratio = std::clamp(SpinDegPerSec / MaxSpinDegPerSec, 0.0f, 1.0f);
	OutVolumeScale = 0.25f + 0.75f * Ratio;
	OutPitchScale = 0.78f + 0.42f * Ratio;
}

/**
 * Computes acoustic volume and pitch multipliers for the Brass Steam Turbine from flywheel speed.
 */
constexpr void ComputeTurbineAudioParams(
	float FlywheelDegPerSec,
	float MaxFlywheelDegPerSec,
	float& OutVolumeScale,
	float& OutPitchScale) noexcept
{
	if (FlywheelDegPerSec <= 2.0f || MaxFlywheelDegPerSec <= 1.0f)
	{
		OutVolumeScale = 0.0f;
		OutPitchScale = 0.65f;
		return;
	}
	const float Ratio = std::clamp(FlywheelDegPerSec / MaxFlywheelDegPerSec, 0.0f, 1.0f);
	OutVolumeScale = 0.20f + 0.80f * Ratio;
	OutPitchScale = 0.65f + 0.53f * Ratio;
}

/**
 * Computes gentle rising pitch progression across multi-hit axe chops plus bounded organic jitter.
 */
constexpr float ComputeAxeChopPitch(int32_t HitIndex, int32_t RequiredChops, float RandomJitter) noexcept
{
	const float ClampedJitter = std::clamp(RandomJitter, -0.08f, 0.08f);
	if (RequiredChops <= 1)
	{
		return 1.0f + ClampedJitter;
	}
	const int32_t SafeHit = std::clamp(HitIndex, 1, RequiredChops);
	const float StepRatio = static_cast<float>(SafeHit - 1) / static_cast<float>(RequiredChops - 1);
	return (0.94f + 0.12f * StepRatio) + ClampedJitter;
}

/**
 * Validates that a mastered WAV meets UE5 audio ingest standards (48 kHz, mono for 3D or stereo).
 */
constexpr bool IsValidPcmWavSpec(int32_t SampleRate, int32_t Channels, float DurationSec, bool bRequireMono) noexcept
{
	if (SampleRate != 48000 || DurationSec <= 0.05f)
	{
		return false;
	}
	return bRequireMono ? (Channels == 1) : (Channels == 1 || Channels == 2);
}
} // namespace FantisAudioCore
