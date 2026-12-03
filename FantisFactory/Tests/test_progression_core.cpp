#include "FantisFactoryProgressionCore.h"
#include "FantisNarrativeCore.h"

#include <array>
#include <cassert>
#include <cmath>
#include <iostream>

using namespace FantisFactoryCore;

int main()
{
	constexpr auto Tiers = GetAllTiers();
	static_assert(Tiers.size() == 10, "Expected 10 progression tiers (0-9)");
	static_assert(kTotalPipelineSteps == 50, "Expected 50 pipeline steps total");

	for (std::size_t i = 0; i < Tiers.size(); ++i)
	{
		assert(Tiers[i].TierIndex == i);
		assert(static_cast<std::size_t>(Tiers[i].Era) == i);
		assert(!Tiers[i].Title.empty());
		assert(!Tiers[i].BeltName.empty());
		assert(!Tiers[i].WorkflowDoc.empty());
	}

	// Vertical slice & Wood progression checks
	assert(IsVerticalSliceTier(0) && IsVerticalSliceTier(1));
	assert(!IsVerticalSliceTier(2));

	assert(RequiresManualWoodGathering(0));
	assert(RequiresManualWoodGathering(1));
	assert(!RequiresManualWoodGathering(2));
	assert(!RequiresManualWoodGathering(3));
	assert(!RequiresManualWoodGathering(4));

	assert(!HasAutomatedWoodRecipe(0));
	assert(!HasAutomatedWoodRecipe(3));
	assert(HasAutomatedWoodRecipe(4)); // Conjured Timber unlocked in Tier 4
	assert(HasAutomatedWoodRecipe(9));

	// Equipment milestone unlock tier invariants
	static_assert(kWoodcuttersAxeUnlockTier == 0, "Woodcutter's Axe must unlock in Tier 0 (Phase 0)");
	static_assert(kChainsawRelocatedUnlockTier == 3, "Chainsaw must relocate to Tier 3");
	static_assert(kTimberPlanksUnlockTier == 0, "Timber Planks must unlock in Tier 0");
	static_assert(kTimberPlanksLogInput == 1, "Timber Planks recipe consumes 1 log");
	static_assert(kTimberPlanksOutput == 4, "Timber Planks recipe outputs 4 planks");
	static_assert(kTimberPlanksOutput > kTimberPlanksLogInput, "Sawing a log yields multiple planks");
	static_assert(kBeltMk1PlankCost == 2, "Mk.1 Wooden Roller Belt build cost uses 2 Timber Planks");
	static_assert(kTier2BeltMk2Speed == 120, "Mk.2 Riveted Iron Belt speed is 120 items/min");
	static_assert(kKilnCharcoalLogInput == 4 && kKilnCharcoalOutput == 8, "Kiln Charcoal yields 8 coal per 4 logs");
	static_assert(kTier2Phase1ClockworkFramingGoal == 50, "Phase 1 Spire goal requires 50 Clockwork Framing");
	static_assert(kAssemblerMaxBeltInputs == 2, "Cobble & Gear Mason has strictly 2 belt inputs");
	static_assert(!IsSpirePhase2UnlockedForLastTier(0), "Tier 0 does not unlock Spire Phase 2");
	static_assert(!IsSpirePhase2UnlockedForLastTier(2), "Tier 2 does not unlock Spire Phase 2");
	static_assert(IsSpirePhase2UnlockedForLastTier(4), "Entering Tier 3-4 (lastTier >= 4) awakens Spire Phase 2");
	static_assert(!IsSpirePhase3UnlockedForLastTier(4), "Phase 2 (lastTier == 4) does not unlock Spire Phase 3");
	static_assert(IsSpirePhase3UnlockedForLastTier(6), "Completing Phase 2 (lastTier >= 6) awakens Spire Phase 3");
	static_assert(ComputeSpireVisualPhase(0) == 1 && ComputeSpireVisualPhase(2) == 1);
	static_assert(ComputeSpireVisualPhase(4) == 2);
	static_assert(ComputeSpireVisualPhase(6) == 3 && ComputeSpireVisualPhase(8) == 3);
	static_assert(kTier4BeltMk3Speed == 270, "Mk.3 Clockwork Track Belt speed is 270 items/min");
	assert(!IsSpirePhase2UnlockedForLastTier(3));
	assert(IsSpirePhase2UnlockedForLastTier(4));
	assert(IsSpirePhase2UnlockedForLastTier(6));
	assert(!IsSpirePhase3UnlockedForLastTier(4));
	assert(IsSpirePhase3UnlockedForLastTier(6));
	assert(ComputeSpireVisualPhase(2) == 1);
	assert(ComputeSpireVisualPhase(4) == 2);
	assert(ComputeSpireVisualPhase(6) == 3);
	assert(ComputeSpireVisualPhase(8) == 3);
	assert(IsWoodcuttersAxeAvailableAtTier(0));
	assert(IsWoodcuttersAxeAvailableAtTier(3));
	assert(!IsWoodcuttersAxeAvailableAtTier(10));
	assert(!IsVanillaChainsawAvailableAtTier(0));
	assert(!IsVanillaChainsawAvailableAtTier(2));
	assert(IsVanillaChainsawAvailableAtTier(3));
	assert(IsVanillaChainsawAvailableAtTier(4));
	assert(!IsVanillaChainsawAvailableAtTier(10));

	// 50-step dependency ordering checks
	std::array<uint8_t, kTierCount> Masks{};
	assert(IsStepDependencySatisfied(0, EFantisStepKind::Resources, Masks));
	assert(!IsStepDependencySatisfied(0, EFantisStepKind::Items, Masks));
	assert(!IsStepDependencySatisfied(1, EFantisStepKind::Resources, Masks));

	Masks[0] |= StepBit(EFantisStepKind::Resources);
	assert(IsStepDependencySatisfied(0, EFantisStepKind::Items, Masks));
	assert(!IsStepDependencySatisfied(0, EFantisStepKind::Machines, Masks));

	Masks[0] = kAllStepsMask;
	assert(IsStepDependencySatisfied(1, EFantisStepKind::Resources, Masks));
	assert(!IsStepDependencySatisfied(2, EFantisStepKind::Resources, Masks));

	// Out-of-bounds rejection
	assert(!IsStepDependencySatisfied(10, EFantisStepKind::Resources, Masks));

	// Tier 1 Windmill site & output math checks
	constexpr auto NearEq = [](float a, float b) constexpr noexcept
	{
		return (a >= b ? (a - b) : (b - a)) < 1e-4f;
	};
	static_assert(NearEq(ComputeWindmillAltitudeMultiplier(0.0f), 1.0f), "Sea level altitude multiplier is 1.0");
	static_assert(NearEq(ComputeWindmillAltitudeMultiplier(-5000.0f), 1.0f), "Below sea level clamps to 1.0");
	static_assert(NearEq(ComputeWindmillAltitudeMultiplier(12000.0f), 1.40f), "Mid-hill altitude multiplier is 1.40");
	static_assert(NearEq(ComputeWindmillAltitudeMultiplier(24000.0f), 1.80f), "Peak altitude multiplier is 1.80");
	static_assert(NearEq(ComputeWindmillAltitudeMultiplier(50000.0f), 1.80f), "Above cap altitude clamps to 1.80");

	static_assert(NearEq(ComputeWindmillSpacingMultiplier(0.0f), 1.0f), "Clear airspace multiplier is 1.0");
	static_assert(NearEq(ComputeWindmillSpacingMultiplier(-1.0f), 1.0f), "Negative weight clamps to 1.0");
	static_assert(NearEq(ComputeWindmillSpacingMultiplier(1.0f), 0.78f), "1 full overlap weight -> 0.78");
	static_assert(NearEq(ComputeWindmillSpacingMultiplier(5.0f), kWindmillMinSpacingMultiplier), "Heavy crowding floors at 0.35");

	for (int s = 0; s < 300; ++s)
	{
		const float t = static_cast<float>(s) * 2.5f;
		const float b0 = ComputeWindmillBreezeMultiplier(t, 0.0f);
		const float b1 = ComputeWindmillBreezeMultiplier(t, 2.35f);
		assert(b0 >= 1.0f - kWindmillBreezeAmplitude - 1e-4f && b0 <= 1.0f + kWindmillBreezeAmplitude + 1e-4f);
		assert(b1 >= 1.0f - kWindmillBreezeAmplitude - 1e-4f && b1 <= 1.0f + kWindmillBreezeAmplitude + 1e-4f);
	}
	const float SeaOutput = ComputeWindmillOutputMW(
		kTier1WindmillBaseMW,
		ComputeWindmillAltitudeMultiplier(0.0f),
		ComputeWindmillSpacingMultiplier(0.0f),
		1.0f);
	assert(NearEq(SeaOutput, 14.0f));
	const float PeakOutput = ComputeWindmillOutputMW(
		kTier1WindmillBaseMW,
		ComputeWindmillAltitudeMultiplier(kWindmillAltitudeCapCm),
		ComputeWindmillSpacingMultiplier(0.0f),
		1.0f + kWindmillBreezeAmplitude);
	assert(PeakOutput > 28.0f && PeakOutput < 28.3f);

	// Tier 3 Masonry Windmill (44 MW sea-level base, 60 MW nominal, up to ~88.7 MW peak)
	const float MasonrySeaOutput = ComputeWindmillOutputMW(
		kTier3MasonryWindmillBaseMW,
		ComputeWindmillAltitudeMultiplier(0.0f),
		ComputeWindmillSpacingMultiplier(0.0f),
		1.0f);
	assert(NearEq(MasonrySeaOutput, 44.0f));
	const float MasonryPeakOutput = ComputeWindmillOutputMW(
		kTier3MasonryWindmillBaseMW,
		ComputeWindmillAltitudeMultiplier(kWindmillAltitudeCapCm),
		ComputeWindmillSpacingMultiplier(0.0f),
		1.0f + kWindmillBreezeAmplitude);
	assert(MasonryPeakOutput > 88.5f && MasonryPeakOutput < 89.0f);

	// Tier 6 Aether Wind Spire (140 MW sea level, 252 MW altitude cap before breeze, 45 m spacing)
	static_assert(NearEq(ComputeAetherWindSpireOutputMW(0.0f), kTier6AetherWindSpireBaseMW));
	static_assert(NearEq(ComputeAetherWindSpireOutputMW(kWindmillAltitudeCapCm / 100.0f), kTier6AetherWindSpireMaxMW));
	static_assert(kTier6MithrilPipeMk2FlowM3PerMin == 600.0f);
	static_assert(kTier6ArcanePumpMk2HeadLiftMeters == 50.0f);
	static_assert(kPhase3SpirePart3Goal == 2500 && kPhase3SpirePart4Goal == 500 && kPhase3SpirePart5Goal == 100);

	// Tier 3 Firetube Boiler -> Brass Steam Turbine 1:1 closed mass/energy balance (vanilla Coal energy parity)
	const float TurbineSteamM3PerMin = ComputeFluidConsumptionM3PerMin(
		kTier3SteamTurbineOutputMW,
		kTier3SteamEnergyMJPerLiter);
	const float BoilerWaterM3PerMin = ComputeFluidRateM3PerMin(
		kTier3BoilerWaterInputLiters,
		kTier3BoilerCycleSeconds);
	const float BoilerSteamM3PerMin = ComputeFluidRateM3PerMin(
		kTier3BoilerSteamOutputLiters,
		kTier3BoilerCycleSeconds);
	const float KindlingWaterM3PerMin = ComputeFluidRateM3PerMin(
		kTier3BoilerKindlingWaterInputLiters,
		kTier3BoilerKindlingCycleSeconds);
	const float KindlingSteamM3PerMin = ComputeFluidRateM3PerMin(
		kTier3BoilerKindlingSteamOutputLiters,
		kTier3BoilerKindlingCycleSeconds);
	assert(NearEq(TurbineSteamM3PerMin, 90.0f));
	assert(NearEq(BoilerWaterM3PerMin, 90.0f));
	assert(NearEq(BoilerSteamM3PerMin, TurbineSteamM3PerMin));
	assert(NearEq(KindlingWaterM3PerMin, 90.0f));
	assert(NearEq(KindlingSteamM3PerMin, TurbineSteamM3PerMin));
	assert(NearEq(static_cast<float>(kTier3BoilerCoalInput) * (60.0f / kTier3BoilerCycleSeconds), 30.0f));
	assert(NearEq(static_cast<float>(kTier3BoilerKindlingInput) * (60.0f / kTier3BoilerKindlingCycleSeconds), 20.0f));
	assert(NearEq(static_cast<float>(kTier3BoilerLogsInput) * (60.0f / kTier3BoilerCycleSeconds), 90.0f));
	assert(NearEq(ComputeFluidConsumptionM3PerMin(0.0f, 0.10f), 0.0f));
	assert(NearEq(ComputeFluidConsumptionM3PerMin(150.0f, 0.0f), 0.0f));

	// Tier 4 Conjured Timber (Cobble & Gear Mason) & Clockwork Cogitator production rates
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberLogOutput, kConjuredTimberCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberStoneInput, kConjuredTimberCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberWireInput, kConjuredTimberCycleSeconds), 15.0f));
	static_assert(NearEq(ComputeItemsPerMin(kClockworkCogitatorOutput, kClockworkCogitatorCycleSeconds), 7.5f));
	static_assert(NearEq(ComputeItemsPerMin(kClockworkCogitatorWireInput, kClockworkCogitatorCycleSeconds), 45.0f));
	static_assert(NearEq(ComputeItemsPerMin(kClockworkCogitatorBoilerPlateInput, kClockworkCogitatorCycleSeconds), 15.0f));
	static_assert(NearEq(ComputeItemsPerMin(0, 4.0f), 0.0f) && NearEq(ComputeItemsPerMin(1, 0.0f), 0.0f));

	// Tier 5 Alchemical Era & Firetube Steam Boiler thermal parity checks
	static_assert(kTier5BeltMk4Speed == 480, "Mk.4 Runed Mithril Belt speed is 480 items/min");
	static_assert(NearEq(kTier5FuelGeneratorOutputMW, 250.0f), "Aether Combustion Engine generates 250 MW");
	static_assert(NearEq(ComputeItemsPerMin(kTier5BoilerCinderInput, kTier5BoilerCinderCycleSeconds) * 180.0f, 9000.0f), "Cinder boiler heat = 9,000 MJ/min (150 MW)");
	static_assert(NearEq(ComputeFluidRateM3PerMin(kTier5BoilerCinderWaterLiters, kTier5BoilerCinderCycleSeconds), 90.0f), "Cinder boiler water rate is 90 m^3/min");
	static_assert(NearEq(ComputeFluidRateM3PerMin(kTier5BoilerCinderSteamLiters, kTier5BoilerCinderCycleSeconds), 90.0f), "Cinder boiler steam output is 90 m^3/min");
	static_assert(NearEq(ComputeItemsPerMin(kTier5BoilerCompactedCoalInput, kTier5BoilerCompactedCoalCycleSeconds) * 630.0f, 9000.0f) || std::abs(ComputeItemsPerMin(kTier5BoilerCompactedCoalInput, kTier5BoilerCompactedCoalCycleSeconds) * 630.0f - 9000.0f) < 1e-2f, "Compacted Coal boiler heat = 9,000 MJ/min (150 MW)");
	static_assert(std::abs(ComputeFluidRateM3PerMin(kTier5BoilerCompactedCoalWaterLiters, kTier5BoilerCompactedCoalCycleSeconds) - 90.0f) < 1e-2f, "Compacted Coal boiler water rate is 90 m^3/min");
	static_assert(std::abs(ComputeFluidRateM3PerMin(kTier5BoilerCompactedCoalSteamLiters, kTier5BoilerCompactedCoalCycleSeconds) - 90.0f) < 1e-2f, "Compacted Coal boiler steam output is 90 m^3/min");

	// Master Aldric narrative volume & subtitle timing core checks
	static_assert(NearEq(FantisNarrativeCore::NormalizeAudioOptionVolume(-0.5f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::NormalizeAudioOptionVolume(0.75f), 0.75f));
	static_assert(NearEq(FantisNarrativeCore::NormalizeAudioOptionVolume(80.0f), 0.80f));
	static_assert(NearEq(FantisNarrativeCore::NormalizeAudioOptionVolume(150.0f), 1.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeEffectiveVoiceVolume(0.5f, 80.0f), 0.40f));

	constexpr std::array<float, 3> SegTimes{ 0.0f, 3.25f, 7.50f };
	static_assert(NearEq(FantisNarrativeCore::ComputeSegmentDisplayDuration(0, 3, SegTimes.data(), 11.0f), 3.25f));
	static_assert(NearEq(FantisNarrativeCore::ComputeSegmentDisplayDuration(1, 3, SegTimes.data(), 11.0f), 4.25f));
	static_assert(NearEq(FantisNarrativeCore::ComputeSegmentDisplayDuration(2, 3, SegTimes.data(), 11.0f), 3.70f));
	static_assert(FantisNarrativeCore::IsValidWaveAudioMetrics(48000, 1, 3.5f));
	static_assert(!FantisNarrativeCore::IsValidWaveAudioMetrics(44100, 1, 3.5f));
	static_assert(!FantisNarrativeCore::IsValidWaveAudioMetrics(48000, 2, 3.5f));
	static_assert(!FantisNarrativeCore::IsValidWaveAudioMetrics(48000, 1, 0.05f));

	static_assert(FantisNarrativeCore::ComputeIntroVoiceStartOffset(0.0f, 5.85f) < 0.0f);
	static_assert(FantisNarrativeCore::ComputeIntroVoiceStartOffset(5.80f, 5.85f) < 0.0f);
	static_assert(NearEq(FantisNarrativeCore::ComputeIntroVoiceStartOffset(5.85f, 5.85f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeIntroVoiceStartOffset(20.85f, 5.85f), 15.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeIntroVoiceStartOffset(0.0f, -2.0f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeIntroVoiceStartOffset(1.25f, 0.0f), 1.25f));

	static_assert(NearEq(FantisNarrativeCore::ComputeMixedAlienSegmentDuration(4.22f, 7.70f, true, 18.0f), 3.48f));
	static_assert(NearEq(FantisNarrativeCore::ComputeMixedAlienSegmentDuration(4.22f, 4.25f, true, 18.0f), 0.20f));
	static_assert(NearEq(FantisNarrativeCore::ComputeMixedAlienSegmentDuration(12.00f, 0.0f, false, 16.50f), 4.75f));
	static_assert(NearEq(FantisNarrativeCore::ComputeMixedAlienSegmentDuration(12.00f, 0.0f, false, 0.0f), 4.75f));

	// Spire Proclamation slide animation & presentation music core checks
	static_assert(NearEq(FantisNarrativeCore::ComputeEaseOutCubic(-0.25f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeEaseOutCubic(0.0f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeEaseOutCubic(0.5f), 0.875f));
	static_assert(NearEq(FantisNarrativeCore::ComputeEaseOutCubic(1.5f), 1.0f));

	static_assert(NearEq(FantisNarrativeCore::ComputeStampOvershootScale(-0.1f), 1.65f));
	static_assert(NearEq(FantisNarrativeCore::ComputeStampOvershootScale(0.0f), 1.65f));
	static_assert(NearEq(FantisNarrativeCore::ComputeStampOvershootScale(0.65f), 0.94f));
	static_assert(FantisNarrativeCore::ComputeStampOvershootScale(0.80f) > 0.94f);
	static_assert(FantisNarrativeCore::ComputeStampOvershootScale(0.80f) < 1.00f);
	static_assert(NearEq(FantisNarrativeCore::ComputeStampOvershootScale(1.0f), 1.00f));
	static_assert(NearEq(FantisNarrativeCore::ComputeStampOvershootScale(2.0f), 1.00f));

	static_assert(FantisNarrativeCore::ComputeBeatNormalizedProgress(3.0f, 4.5f, 0.5f) < 0.0f);
	static_assert(NearEq(FantisNarrativeCore::ComputeBeatNormalizedProgress(4.5f, 4.5f, 0.5f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeBeatNormalizedProgress(4.75f, 4.5f, 0.5f), 0.5f));
	static_assert(NearEq(FantisNarrativeCore::ComputeBeatNormalizedProgress(6.0f, 4.5f, 0.5f), 1.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeBeatNormalizedProgress(1.0f, 1.0f, 0.0f), 1.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputeBeatNormalizedProgress(0.2f, -1.0f, 0.4f), 0.5f));

	static_assert(NearEq(FantisNarrativeCore::ComputePresentationMusicVolume(100.0f, 50.0f, 0.18f), 0.09f));
	static_assert(NearEq(FantisNarrativeCore::ComputePresentationMusicVolume(0.8f, 0.5f), 0.072f));
	static_assert(NearEq(FantisNarrativeCore::ComputePresentationMusicVolume(1.0f, 1.0f, -0.5f), 0.0f));
	static_assert(NearEq(FantisNarrativeCore::ComputePresentationMusicVolume(1.0f, 1.0f, 2.0f), 1.0f));

	std::cout << "FantisFactory progression & narrative core tests passed (10 tiers, 50 pipeline steps).\n";
	return 0;
}
