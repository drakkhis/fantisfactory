#include "FantisAudioCore.h"
#include "FantisNarrativeCore.h"

#include <cassert>
#include <cmath>
#include <iostream>

using namespace FantisAudioCore;

int main()
{
	constexpr auto NearEq = [](float a, float b) constexpr noexcept
	{
		return (a >= b ? (a - b) : (b - a)) < 1e-4f;
	};

	// Slider normalization ([0..1] and [0..100])
	static_assert(NearEq(NormalizeSliderVolume(-5.0f), 0.0f));
	static_assert(NearEq(NormalizeSliderVolume(0.0f), 0.0f));
	static_assert(NearEq(NormalizeSliderVolume(0.75f), 0.75f));
	static_assert(NearEq(NormalizeSliderVolume(1.0f), 1.0f));
	static_assert(NearEq(NormalizeSliderVolume(50.0f), 0.50f));
	static_assert(NearEq(NormalizeSliderVolume(100.0f), 1.0f));
	static_assert(NearEq(NormalizeSliderVolume(200.0f), 1.0f));

	// Effective hierarchical volume
	static_assert(NearEq(ComputeEffectiveVolume(100.0f, 80.0f, 50.0f, 1.0f, 1.0f), 0.40f));
	static_assert(NearEq(ComputeEffectiveVolume(1.0f, 0.0f, 1.0f, 1.0f, 1.0f), 0.0f));
	static_assert(NearEq(ComputeEffectiveVolume(1.0f, 1.0f, 1.0f, 1.0f, 0.65f), 0.65f));
	static_assert(NearEq(ComputeEffectiveVolume(1.0f, 1.0f, 1.0f, 1.0f, 5.0f), 2.0f));

	// Overclock pitch mapping (pleasing acoustic bounds)
	static_assert(NearEq(ComputeOverclockPitch(1.0f), 1.0f));
	static_assert(NearEq(ComputeOverclockPitch(2.5f), 1.25f));
	static_assert(NearEq(ComputeOverclockPitch(0.01f), 0.82f));
	static_assert(ComputeOverclockPitch(0.5f) > 0.82f && ComputeOverclockPitch(0.5f) < 1.0f);
	static_assert(ComputeOverclockPitch(5.0f) <= 1.25f);

	// Windmill dynamic RPM audio mapping
	float WindVol = 0.0f;
	float WindPitch = 0.0f;
	ComputeWindmillAudioParams(0.0f, 85.0f, WindVol, WindPitch);
	assert(NearEq(WindVol, 0.0f));
	ComputeWindmillAudioParams(85.0f, 85.0f, WindVol, WindPitch);
	assert(NearEq(WindVol, 1.0f) && NearEq(WindPitch, 1.20f));
	ComputeWindmillAudioParams(42.5f, 85.0f, WindVol, WindPitch);
	assert(WindVol > 0.5f && WindVol < 0.7f);
	assert(WindPitch > 0.95f && WindPitch < 1.05f);

	// Steam Turbine dynamic flywheel audio mapping
	float TurbVol = 0.0f;
	float TurbPitch = 0.0f;
	ComputeTurbineAudioParams(0.5f, 240.0f, TurbVol, TurbPitch);
	assert(NearEq(TurbVol, 0.0f));
	ComputeTurbineAudioParams(240.0f, 240.0f, TurbVol, TurbPitch);
	assert(NearEq(TurbVol, 1.0f) && NearEq(TurbPitch, 1.18f));
	ComputeTurbineAudioParams(120.0f, 240.0f, TurbVol, TurbPitch);
	assert(NearEq(TurbVol, 0.60f) && NearEq(TurbPitch, 0.915f));

	// Axe chop progressive pitch
	const float Chop1 = ComputeAxeChopPitch(1, 3, 0.0f);
	const float Chop2 = ComputeAxeChopPitch(2, 3, 0.0f);
	const float Chop3 = ComputeAxeChopPitch(3, 3, 0.0f);
	assert(NearEq(Chop1, 0.94f));
	assert(NearEq(Chop2, 1.00f));
	assert(NearEq(Chop3, 1.06f));
	assert(ComputeAxeChopPitch(1, 1, 0.03f) > 1.02f);

	// PCM WAV validation
	static_assert(IsValidPcmWavSpec(48000, 1, 4.2f, true));
	static_assert(!IsValidPcmWavSpec(48000, 2, 4.2f, true));
	static_assert(IsValidPcmWavSpec(48000, 2, 120.0f, false));
	static_assert(!IsValidPcmWavSpec(44100, 1, 4.2f, true));
	static_assert(!IsValidPcmWavSpec(48000, 1, 0.01f, true));

	// Vanilla Phase 5 Outro ADA VO event matching & offset calculations
	static_assert(FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_VO_ProjectAssemblyTest_VO_Outro_01"));
	static_assert(FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_VO_ProjectAssemblyTest_VO_Outro_11"));
	static_assert(FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_VO_ProjectAssembly_Test_VO_Outro_12"));
	static_assert(FantisNarrativeCore::IsVanillaOutroAdaVoEventName("play_vo_projectassemblytest_vo_outro_13"));
	static_assert(!FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_VO_PA_Outro"));
	static_assert(!FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_VO_ADA_DROPPOD_0"));
	static_assert(!FantisNarrativeCore::IsVanillaOutroAdaVoEventName("Play_F_PA_Sequence_1_AttachCargo"));
	static_assert(!FantisNarrativeCore::IsVanillaOutroAdaVoEventName(""));

	static_assert(FantisNarrativeCore::ComputeOutroVoiceStartOffset(0.0f, 13.5f) < 0.0f);
	static_assert(FantisNarrativeCore::ComputeOutroVoiceStartOffset(13.49f, 13.5f) < 0.0f);
	static_assert(NearEq(FantisNarrativeCore::ComputeOutroVoiceStartOffset(13.5f, 13.5f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeOutroVoiceStartOffset(39.5f, 13.5f), 26.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeOutroVoiceStartOffset(2.0f, -1.0f), 2.0f));

	std::cout << "FantisAudioCore tests passed!" << std::endl;
	return 0;
}
