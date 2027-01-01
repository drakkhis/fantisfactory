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
	static_assert(!IsSpirePhase4UnlockedForLastTier(6), "Phase 3 (lastTier == 6) does not unlock Spire Phase 4");
	static_assert(IsSpirePhase4UnlockedForLastTier(8), "Completing Phase 3 (lastTier >= 8) awakens Spire Phase 4");
	static_assert(ComputeSpireVisualPhase(0) == 1 && ComputeSpireVisualPhase(2) == 1);
	static_assert(ComputeSpireVisualPhase(4) == 2);
	static_assert(ComputeSpireVisualPhase(6) == 3 && ComputeSpireVisualPhase(7) == 3);
	static_assert(ComputeSpireVisualPhase(8) == 4 && ComputeSpireVisualPhase(10) == 4);
	static_assert(kTier4BeltMk3Speed == 270, "Mk.3 Clockwork Track Belt speed is 270 items/min");
	static_assert(kTier7BeltMk5Speed == 780, "Mk.5 Levitation Stream Belt speed is 780 items/min");
	static_assert(kTier8ReactorOutputMW == 2500.0f, "Mana Core Reactor base output is 2,500 MW");
	static_assert(kPhase4SpirePart6Goal == 500 && kPhase4SpirePart7Goal == 4000 && kPhase4SpirePart8Goal == 1000 && kPhase4SpirePart9Goal == 1000);
	assert(!IsSpirePhase2UnlockedForLastTier(3));
	assert(IsSpirePhase2UnlockedForLastTier(4));
	assert(IsSpirePhase2UnlockedForLastTier(6));
	assert(!IsSpirePhase3UnlockedForLastTier(4));
	assert(IsSpirePhase3UnlockedForLastTier(6));
	assert(!IsSpirePhase4UnlockedForLastTier(6));
	assert(IsSpirePhase4UnlockedForLastTier(8));
	assert(ComputeSpireVisualPhase(2) == 1);
	assert(ComputeSpireVisualPhase(4) == 2);
	assert(ComputeSpireVisualPhase(6) == 3);
	assert(ComputeSpireVisualPhase(8) == 4);
	assert(ComputeSpireVisualPhase(9, 0.0f, false) == 4);
	assert(ComputeSpireVisualPhase(9, 1.0f, false) == 5);
	assert(ComputeSpireVisualPhase(2, 0.0f, true) == 5);

	// Sky Runic Circle stage & Spire crown height progression checks (0..5)
	assert(ComputeSkyRunicCircleStage(2, 0.0f, false) == 0);
	assert(ComputeSkyRunicCircleStage(4, 0.0f, false) == 1);
	assert(ComputeSkyRunicCircleStage(6, 0.0f, false) == 2);
	assert(ComputeSkyRunicCircleStage(8, 0.0f, false) == 3);
	assert(ComputeSkyRunicCircleStage(9, 0.0f, false) == 4);
	assert(ComputeSkyRunicCircleStage(9, 1.0f, false) == 5);
	assert(ComputeSkyRunicCircleStage(2, 0.0f, true) == 5);

	assert(ComputeSpireCrownHeightCm(1) == 3650.0f);
	assert(ComputeSpireCrownHeightCm(2) == 4450.0f);
	assert(ComputeSpireCrownHeightCm(3) == 6850.0f);
	assert(ComputeSpireCrownHeightCm(4) == 9000.0f);
	assert(ComputeSpireCrownHeightCm(5) == 15600.0f);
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

	// Tier 6 & Tier 7 Superheated Steam Power (0.25 MJ/L = 250 MJ/m^3; 96 m^3/min = 400 MW; 120 m^3/min = 500 MW)
	static_assert(NearEq(ComputeFluidConsumptionM3PerMin(kTier6MithrilTurbineOutputMW, kTier6SuperheatedSteamEnergyMJPerLiter), 96.0f));
	static_assert(NearEq(ComputeFluidConsumptionM3PerMin(kTier7AstralDynamoOutputMW, kTier6SuperheatedSteamEnergyMJPerLiter), 120.0f));

	// Tier 6 Mithril Boiler Mk.2 (+14.3% / 8/7x thermal efficiency: 21,000 MJ/min fuel + 240 m^3/min Water -> 96 m^3/min = 24,000 MJ/min = 400 MW)
	constexpr auto NearLarge = [](float a, float b) constexpr noexcept
	{
		return (a >= b ? (a - b) : (b - a)) < 1e-1f;
	};
	static_assert(NearLarge(ComputeItemsPerMin(kTier6BoilerMk2CoalInput, kTier6BoilerMk2CoalCycleSeconds) * 300.0f, 21000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CoalWaterLiters, kTier6BoilerMk2CoalCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CoalSteamLiters, kTier6BoilerMk2CoalCycleSeconds), 96.0f));
	static_assert(NearLarge(ComputeItemsPerMin(kTier6BoilerMk2CinderInput, kTier6BoilerMk2CinderCycleSeconds) * 180.0f, 21000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CinderWaterLiters, kTier6BoilerMk2CinderCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CinderSteamLiters, kTier6BoilerMk2CinderCycleSeconds), 96.0f));
	static_assert(NearLarge(ComputeItemsPerMin(kTier6BoilerMk2CompactedInput, kTier6BoilerMk2CompactedCycleSeconds) * 630.0f, 21000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CompactedWaterLiters, kTier6BoilerMk2CompactedCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier6BoilerMk2CompactedSteamLiters, kTier6BoilerMk2CompactedCycleSeconds), 96.0f));

	// Tier 7 Arcane Boiler Mk.3 (+25.0% / 5/4x thermal efficiency: 24,000 MJ/min fuel -> 120 m^3/min = 30,000 MJ/min = 500 MW)
	static_assert(NearLarge(ComputeItemsPerMin(kTier7BoilerMk3CoalInput, kTier7BoilerMk3CoalCycleSeconds) * 300.0f, 24000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CoalWaterLiters, kTier7BoilerMk3CoalCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CoalSteamLiters, kTier7BoilerMk3CoalCycleSeconds), 120.0f));
	static_assert(NearLarge(ComputeItemsPerMin(kTier7BoilerMk3CinderInput, kTier7BoilerMk3CinderCycleSeconds) * 180.0f, 24000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CinderWaterLiters, kTier7BoilerMk3CinderCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CinderSteamLiters, kTier7BoilerMk3CinderCycleSeconds), 120.0f));
	static_assert(NearLarge(ComputeItemsPerMin(kTier7BoilerMk3CompactedInput, kTier7BoilerMk3CompactedCycleSeconds) * 630.0f, 24000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CompactedWaterLiters, kTier7BoilerMk3CompactedCycleSeconds), 240.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3CompactedSteamLiters, kTier7BoilerMk3CompactedCycleSeconds), 120.0f));
	static_assert(NearLarge(ComputeItemsPerMin(kTier7BoilerMk3LeyCellInput, kTier7BoilerMk3LeyCellCycleSeconds) * 6000.0f, 24000.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3LeyCellWaterLiters, kTier7BoilerMk3LeyCellCycleSeconds), 192.0f));
	static_assert(NearLarge(ComputeFluidRateM3PerMin(kTier7BoilerMk3LeyCellSteamLiters, kTier7BoilerMk3LeyCellCycleSeconds), 120.0f));

	// Per-cycle fluid volume buffer safety (<= 48,000 L vs 100,000 L mFluidStackSizeMultiplier = 2 capacity)
	static_assert(kTier6BoilerMk2CompactedWaterLiters <= 48000 && kTier7BoilerMk3LeyCellWaterLiters <= 48000);
	static_assert(kPhase3SpirePart3Goal == 2500 && kPhase3SpirePart4Goal == 500 && kPhase3SpirePart5Goal == 100);

	// =========================================================================
	// Steam Expansion & Full Steam Line Single-Port <= 600 m^3/min Balance
	// =========================================================================
	// 1. 0 MW dead-start constants, 0 MJ/L Warm Condensate energy & migration trigger logic
	static_assert(kCondensateEnergyMJPerLiter == 0.0f);
	static_assert(kSuperheaterPowerMW == 0.0f && kDesuperheaterPowerMW == 0.0f && kAetherBoilerPowerMW == 0.0f);
	static_assert(kCoolingTowerPowerMW == 4.0f);
	static_assert(!ShouldEmitSteamRebalanceMigrationWarning(0, 0));
	static_assert(ShouldEmitSteamRebalanceMigrationWarning(0, 1));
	static_assert(ShouldEmitSteamRebalanceMigrationWarning(1, 5));
	static_assert(!ShouldEmitSteamRebalanceMigrationWarning(kSteamBalanceVersionSinglePort600, 12));
	static_assert(NearEq(ComputeCondensateFillRatio(0, 50000), 0.0f));
	static_assert(NearEq(ComputeCondensateFillRatio(-100, 50000), 0.0f));
	static_assert(NearEq(ComputeCondensateFillRatio(25000, 50000), 0.5f));
	static_assert(NearEq(ComputeCondensateFillRatio(60000, 50000), 1.0f));
	static_assert(NearEq(ComputeCondensateFillRatio(1000, 0), 0.0f));
	static_assert(!IsCondensateBufferStalled(47999, 48000));
	static_assert(IsCondensateBufferStalled(48000, 48000));
	static_assert(!IsCondensateBufferStalled(95999, 96000));
	static_assert(IsCondensateBufferStalled(96000, 96000));
	static_assert(!IsCondensateBufferStalled(100, 0));
	static_assert(NearEq(ComputeCondensateTargetFlowM3PerMin(kTier6MithrilTurbineOutputMW, kCondensingMithrilLitersPerMWs), 192.0f));
	static_assert(NearEq(ComputeCondensateTargetFlowM3PerMin(kTier6MithrilTurbineOutputMW * 2.5f, kCondensingMithrilLitersPerMWs), 480.0f));
	static_assert(NearEq(ComputeCondensateTargetFlowM3PerMin(kTier7AstralDynamoOutputMW, kCondensingAstralLitersPerMWs), 192.0f));
	static_assert(NearEq(ComputeCondensateTargetFlowM3PerMin(kTier7AstralDynamoOutputMW * 2.5f, kCondensingAstralLitersPerMWs), 480.0f));
	static_assert(NearEq(ComputeCondensateTargetFlowM3PerMin(0.0f, 8.0f), 0.0f));
	static_assert(NearEq(ComputeCondensateThresholdRatio(48000, 50000), 0.96f));
	static_assert(NearEq(ComputeCondensateThresholdRatio(96000, 100000), 0.96f));

	// 2. Tier 4 Steam Superheater: exact 1.00x fuel-energy conservation across Coal, Cinder & Compacted Coal
	//    150 m^3/min HP Steam (15,000 MJ/min) + 3,000 MJ/min solid fuel -> 72 m^3/min SH Steam (18,000 MJ/min = 300 MW)
	constexpr float kHPSteamMJPerM3 = kTier3SteamEnergyMJPerLiter * 1000.0f;          // 100 MJ/m^3
	constexpr float kSHSteamMJPerM3 = kTier6SuperheatedSteamEnergyMJPerLiter * 1000.0f; // 250 MJ/m^3
	constexpr float kSuperheatCoalHPM3   = ComputeFluidRateM3PerMin(kSuperheaterCoalHPSteamLiters, kSuperheaterCoalCycleSeconds);
	constexpr float kSuperheatCoalSHM3   = ComputeFluidRateM3PerMin(kSuperheaterCoalSHSteamLiters, kSuperheaterCoalCycleSeconds);
	constexpr float kSuperheatCoalFuelMJ = ComputeItemsPerMin(kSuperheaterCoalInput, kSuperheaterCoalCycleSeconds) * 300.0f;
	static_assert(NearEq(kSuperheatCoalHPM3, 150.0f));
	static_assert(NearEq(kSuperheatCoalSHM3, 72.0f));
	static_assert(NearLarge(kSuperheatCoalFuelMJ, 3000.0f));
	static_assert(NearLarge(kSuperheatCoalHPM3 * kHPSteamMJPerM3 + kSuperheatCoalFuelMJ, kSuperheatCoalSHM3 * kSHSteamMJPerM3));

	constexpr float kSuperheatCinderHPM3   = ComputeFluidRateM3PerMin(kSuperheaterCinderHPSteamLiters, kSuperheaterCinderCycleSeconds);
	constexpr float kSuperheatCinderSHM3   = ComputeFluidRateM3PerMin(kSuperheaterCinderSHSteamLiters, kSuperheaterCinderCycleSeconds);
	constexpr float kSuperheatCinderFuelMJ = ComputeItemsPerMin(kSuperheaterCinderInput, kSuperheaterCinderCycleSeconds) * 180.0f;
	static_assert(NearEq(kSuperheatCinderHPM3, 150.0f));
	static_assert(NearEq(kSuperheatCinderSHM3, 72.0f));
	static_assert(NearLarge(kSuperheatCinderFuelMJ, 3000.0f));
	static_assert(NearLarge(kSuperheatCinderHPM3 * kHPSteamMJPerM3 + kSuperheatCinderFuelMJ, kSuperheatCinderSHM3 * kSHSteamMJPerM3));

	constexpr float kSuperheatCompHPM3   = ComputeFluidRateM3PerMin(kSuperheaterCompactedHPSteamLiters, kSuperheaterCompactedCycleSeconds);
	constexpr float kSuperheatCompSHM3   = ComputeFluidRateM3PerMin(kSuperheaterCompactedSHSteamLiters, kSuperheaterCompactedCycleSeconds);
	constexpr float kSuperheatCompFuelMJ = ComputeItemsPerMin(kSuperheaterCompactedInput, kSuperheaterCompactedCycleSeconds) * 630.0f;
	static_assert(NearEq(kSuperheatCompHPM3, 150.0f));
	static_assert(NearEq(kSuperheatCompSHM3, 72.0f));
	static_assert(NearLarge(kSuperheatCompFuelMJ, 3000.0f));
	static_assert(NearLarge(kSuperheatCompHPM3 * kHPSteamMJPerM3 + kSuperheatCompFuelMJ, kSuperheatCompSHM3 * kSHSteamMJPerM3));

	// Tier 4 Desuperheater Valve (48 SH -> 120 HP, exact 1:2.5 ratio & 1.00x energy conservation; 600 HP at 250% OC + Sloop)
	constexpr float kDesuperheatSHM3 = ComputeFluidRateM3PerMin(kDesuperheaterSHSteamLiters, kDesuperheaterCycleSeconds);
	constexpr float kDesuperheatHPM3 = ComputeFluidRateM3PerMin(kDesuperheaterHPSteamLiters, kDesuperheaterCycleSeconds);
	constexpr float kDesuperheatRatio = kDesuperheatHPM3 / kDesuperheatSHM3;
	static_assert(NearEq(kDesuperheatSHM3, 48.0f));
	static_assert(NearEq(kDesuperheatHPM3, 120.0f));
	static_assert(NearEq(kDesuperheatRatio, 2.5f));
	static_assert(NearLarge(kDesuperheatSHM3 * kSHSteamMJPerM3, kDesuperheatHPM3 * kHPSteamMJPerM3));

	// Anti-infinite-energy loop check: Superheater -> Desuperheater yields exact 0 MJ surplus over burned fuel
	constexpr float kRoundTripHPOutM3 = kSuperheatCoalSHM3 * kDesuperheatRatio; // 72 * 2.5 = 180 m^3/min HP
	constexpr float kRoundTripNetHPMJ = (kRoundTripHPOutM3 - kSuperheatCoalHPM3) * kHPSteamMJPerM3;
	static_assert(NearLarge(kRoundTripNetHPMJ, kSuperheatCoalFuelMJ), "Superheater <-> Desuperheater must never create free energy");
	// Tier 4 trunk benefits: -16.7% water (150 vs 180 m^3 per 300 MW) and -60% pipe volume (72 vs 180 m^3)
	static_assert(NearEq(kSuperheatCoalHPM3 / kRoundTripHPOutM3, 5.0f / 6.0f));
	static_assert(NearEq(kSuperheatCoalSHM3 / kRoundTripHPOutM3, 0.40f));

	// 3. Tier 5 Aether-Fired Boiler (0 MW, Water-only, +20% gross thermal over 250 MW Aether Combustion Engine)
	constexpr float kAetherSpiritsWaterM3 = ComputeFluidRateM3PerMin(kAetherBoilerSpiritsWaterLiters, kAetherBoilerSpiritsCycleSeconds);
	constexpr float kAetherSpiritsFuelM3  = ComputeFluidRateM3PerMin(kAetherBoilerSpiritsFuelLiters, kAetherBoilerSpiritsCycleSeconds);
	constexpr float kAetherSpiritsSHM3    = ComputeFluidRateM3PerMin(kAetherBoilerSpiritsSHSteamLiters, kAetherBoilerSpiritsCycleSeconds);
	static_assert(NearEq(kAetherSpiritsWaterM3, 180.0f));
	static_assert(NearEq(kAetherSpiritsFuelM3, 20.0f));
	static_assert(NearEq(kAetherSpiritsSHM3, 72.0f));
	static_assert(NearLarge(kAetherSpiritsFuelM3 * 750.0f, 15000.0f)); // 250 MW input
	static_assert(NearLarge(kAetherSpiritsSHM3 * kSHSteamMJPerM3, 18000.0f)); // 300 MW thermal (+20%)
	static_assert(NearEq((kAetherSpiritsSHM3 * kSHSteamMJPerM3) / (kAetherSpiritsFuelM3 * 750.0f), 1.20f));
	static_assert(NearEq(kAetherSpiritsSHM3 / 96.0f, 3.0f / 4.0f));  // 3:4 vs Mithril Turbine (4 Boilers -> 3 Turbines)
	static_assert(NearEq(kAetherSpiritsSHM3 / 120.0f, 3.0f / 5.0f)); // 3:5 vs Astral Dynamo (5 Boilers -> 3 Dynamos)

	constexpr float kAetherVerdantWaterM3 = ComputeFluidRateM3PerMin(kAetherBoilerVerdantWaterLiters, kAetherBoilerVerdantCycleSeconds);
	constexpr float kAetherVerdantFuelM3  = ComputeFluidRateM3PerMin(kAetherBoilerVerdantFuelLiters, kAetherBoilerVerdantCycleSeconds);
	constexpr float kAetherVerdantSHM3    = ComputeFluidRateM3PerMin(kAetherBoilerVerdantSHSteamLiters, kAetherBoilerVerdantCycleSeconds);
	static_assert(NearEq(kAetherVerdantWaterM3, 180.0f) && NearEq(kAetherVerdantFuelM3, 20.0f) && NearEq(kAetherVerdantSHM3, 72.0f));

	constexpr float kAetherTurboWaterM3 = ComputeFluidRateM3PerMin(kAetherBoilerTurbofuelWaterLiters, kAetherBoilerTurbofuelCycleSeconds);
	constexpr float kAetherTurboFuelM3  = ComputeFluidRateM3PerMin(kAetherBoilerTurbofuelFuelLiters, kAetherBoilerTurbofuelCycleSeconds);
	constexpr float kAetherTurboSHM3    = ComputeFluidRateM3PerMin(kAetherBoilerTurbofuelSHSteamLiters, kAetherBoilerTurbofuelCycleSeconds);
	static_assert(NearEq(kAetherTurboWaterM3, 180.0f) && NearEq(kAetherTurboFuelM3, 7.5f) && NearEq(kAetherTurboSHM3, 72.0f));
	static_assert(NearLarge(kAetherTurboFuelM3 * 2000.0f, 15000.0f)); // 250 MW Turbofuel input

	// Anti-infinite-fuel check: Aether-Fired Boiler feeding A6 (Steam-Cracked Aether Spirits: 50 HOR + 36 SH -> 120 Spirits)
	constexpr float kSpiritsFor36SH = 36.0f * (kAetherSpiritsFuelM3 / kAetherSpiritsSHM3); // 10.0 m^3/min exact (HOR-bounded)
	static_assert(NearEq(kSpiritsFor36SH, 10.0f) && kSpiritsFor36SH < 120.0f);

	// 4. Water / Condensate Conservation Bounds (Zero Infinite-Water Loops Across All Pairings)
	static_assert(NearEq(kCondensingMithrilLitersPerMWs * kTier6MithrilTurbineOutputMW * 60.0f / 1000.0f, kCondensingMithrilCondensateM3PerMin));
	static_assert(NearEq(kCondensingAstralLitersPerMWs * kTier7AstralDynamoOutputMW * 60.0f / 1000.0f, kCondensingAstralCondensateM3PerMin));
	static_assert(kCoolingTowerWaterLiters == kCoolingTowerCondensateLiters);
	static_assert(NearEq(ComputeFluidRateM3PerMin(kCoolingTowerCondensateLiters, kCoolingTowerCycleSeconds), 120.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kCoolingTowerWaterLiters, kCoolingTowerCycleSeconds), 120.0f));

	constexpr float kMithrilCondPerSH = kCondensingMithrilCondensateM3PerMin / 96.0f;  // 2.00 m^3 C / m^3 SH
	constexpr float kAstralCondPerSH  = kCondensingAstralCondensateM3PerMin / 120.0f;  // 1.60 m^3 C / m^3 SH
	static_assert(NearEq(kMithrilCondPerSH, 2.0f) && NearEq(kAstralCondPerSH, 1.6f));
	// All 6 boiler -> condensing turbine pairings strictly <= 100% water recovery
	static_assert(NearEq((96.0f * kMithrilCondPerSH) / 240.0f, 0.80f));            // Mk.2 Mithril -> Condensing Mithril (80%)
	static_assert(NearEq((120.0f * kAstralCondPerSH) / 240.0f, 0.80f));            // Mk.3 Arcane solid -> Condensing Astral (80%)
	static_assert(NearEq((120.0f * kAstralCondPerSH) / 192.0f, 1.00f));            // Mk.3 Arcane Ley-Cell -> Condensing Astral (100% closed-loop cap)
	static_assert(NearEq((kAetherSpiritsSHM3 * kMithrilCondPerSH) / kAetherSpiritsWaterM3, 0.80f)); // Aether Boiler -> Condensing Mithril (80.0%)
	static_assert(NearEq((kAetherSpiritsSHM3 * kAstralCondPerSH) / kAetherSpiritsWaterM3, 0.64f));  // Aether Boiler -> Condensing Astral (64.0%)
	static_assert((kSuperheatCoalSHM3 * kMithrilCondPerSH) / kSuperheatCoalHPM3 <= 1.0f);    // Mk.1 + Superheater -> Condensing Mithril (96.0%)

	// 5. Internal Fluid Buffer Safety & Exhaustive Single-Port <= 600 m^3/min (250% OC + 200% Sloop) Invariant
	static_assert(kSuperheaterCompactedHPSteamLiters <= 48000 && kSuperheaterCompactedSHSteamLiters <= 48000);
	static_assert(kDesuperheaterSHSteamLiters <= 25000 && kDesuperheaterHPSteamLiters <= 25000);
	static_assert(kAetherBoilerTurbofuelWaterLiters <= 48000 && kAetherBoilerTurbofuelSHSteamLiters <= 48000);
	static_assert(kCoolingTowerCondensateLiters <= 48000 && kCoolingTowerWaterLiters <= 48000);

	constexpr float kPipeMax = kTier6MithrilPipeMk2FlowM3PerMin; // 600.0 m^3/min
	// All 12 steam buildings strictly <= 600 m^3/min per port at 250% OC (and 200% Sloop on all manufacturers):
	// T3 Boiler Mk.1 & Brass Turbine
	static_assert(ComputeMaxManufacturerInputM3PerMin(90.0f) <= kPipeMax);
	static_assert(ComputeMaxManufacturerSloopedOutputM3PerMin(90.0f) <= kPipeMax);
	static_assert(ComputeMaxGeneratorFlowM3PerMin(90.0f) <= kPipeMax);
	// T4 Superheater & Desuperheater
	static_assert(ComputeMaxManufacturerInputM3PerMin(kSuperheatCoalHPM3) <= kPipeMax);
	static_assert(ComputeMaxManufacturerSloopedOutputM3PerMin(kSuperheatCoalSHM3) <= kPipeMax);
	static_assert(ComputeMaxManufacturerInputM3PerMin(kDesuperheatSHM3) <= kPipeMax);
	static_assert(NearEq(ComputeMaxManufacturerSloopedOutputM3PerMin(kDesuperheatHPM3), kPipeMax));
	// T5 Aether-Fired Boiler
	static_assert(ComputeMaxManufacturerInputM3PerMin(kAetherSpiritsWaterM3) <= kPipeMax);
	static_assert(ComputeMaxManufacturerInputM3PerMin(kAetherSpiritsFuelM3) <= kPipeMax);
	static_assert(ComputeMaxManufacturerSloopedOutputM3PerMin(kAetherSpiritsSHM3) <= kPipeMax);
	// T6 Mithril Boiler Mk.2, Open/Condensing Mithril Turbines & Cooling Tower
	static_assert(NearEq(ComputeMaxManufacturerInputM3PerMin(240.0f), kPipeMax));
	static_assert(ComputeMaxManufacturerSloopedOutputM3PerMin(96.0f) <= kPipeMax);
	static_assert(ComputeMaxGeneratorFlowM3PerMin(96.0f) <= kPipeMax);
	static_assert(ComputeMaxGeneratorFlowM3PerMin(kCondensingMithrilCondensateM3PerMin) <= kPipeMax);
	static_assert(ComputeMaxManufacturerInputM3PerMin(120.0f) <= kPipeMax);
	static_assert(NearEq(ComputeMaxManufacturerSloopedOutputM3PerMin(120.0f), kPipeMax));
	// T7 Arcane Boiler Mk.3 & Open/Condensing Astral Dynamos (strictly 1 port per resource!)
	static_assert(NearEq(ComputeMaxManufacturerInputM3PerMin(240.0f), kPipeMax));
	static_assert(NearEq(ComputeMaxManufacturerSloopedOutputM3PerMin(120.0f), kPipeMax));
	static_assert(ComputeMaxGeneratorFlowM3PerMin(120.0f) <= kPipeMax);
	static_assert(ComputeMaxGeneratorFlowM3PerMin(kCondensingAstralCondensateM3PerMin) <= kPipeMax);

	// Runtime net-MW parasitic checks (Water Extractor = 20 MW / 120 m^3 = 1/6 MW/m^3; Cooling Tower = 4 MW / 120 m^3 = 1/30 MW/m^3)
	{
		const float kWaterPumpMWPerM3 = 20.0f / 120.0f;
		const float kCoolTowerMWPerM3 = kCoolingTowerPowerMW / ComputeFluidRateM3PerMin(kCoolingTowerCondensateLiters, kCoolingTowerCycleSeconds);

		const float MithrilOpenLoopParasitic = 240.0f * kWaterPumpMWPerM3;                           // 40.0 MW
		const float MithrilClosedLoopParasitic = 48.0f * kWaterPumpMWPerM3 + 192.0f * kCoolTowerMWPerM3; // 8.0 + 6.4 = 14.4 MW
		assert(NearEq(MithrilOpenLoopParasitic - MithrilClosedLoopParasitic, 25.6f));

		const float AstralOpenLoopParasitic = 240.0f * kWaterPumpMWPerM3;                            // 40.0 MW
		const float AstralClosedLoopParasitic = 48.0f * kWaterPumpMWPerM3 + 192.0f * kCoolTowerMWPerM3; // 8.0 + 6.4 = 14.4 MW
		assert(NearEq(AstralOpenLoopParasitic - AstralClosedLoopParasitic, 25.6f));

		// Aether-Fired Boiler (300.0 MW thermal) open-loop vs closed-loop via Condensing Mithril (144 m^3 return, 36 m^3 makeup)
		const float AetherGrossMW = (kAetherSpiritsSHM3 * kSHSteamMJPerM3) / 60.0f; // 300.0 MW
		const float AetherOpenNetMW = AetherGrossMW - 180.0f * kWaterPumpMWPerM3;   // 270.0 MW (+8.0%)
		const float AetherCondM3 = kAetherSpiritsSHM3 * kMithrilCondPerSH;          // 144.0 m^3/min
		const float AetherMakeupM3 = kAetherSpiritsWaterM3 - AetherCondM3;          // 36.0 m^3/min
		const float AetherClosedNetMW = AetherGrossMW - (AetherMakeupM3 * kWaterPumpMWPerM3 + AetherCondM3 * kCoolTowerMWPerM3); // 289.2 MW (+15.68%)
		assert(NearEq(AetherGrossMW, 300.0f));
		assert(NearEq(AetherOpenNetMW, 270.0f));
		assert(NearEq(AetherCondM3, 144.0f));
		assert(NearEq(AetherMakeupM3, 36.0f));
		assert(NearEq(AetherClosedNetMW, 289.2f));
		assert(AetherOpenNetMW > kTier5FuelGeneratorOutputMW);
		assert(AetherClosedNetMW > AetherOpenNetMW);
		// Single-port 250% OC on Condensing Astral Dynamo runs unthrottled at 1250 MW (480 m^3/min condensate <= 600)
		assert(NearLarge(kTier7AstralDynamoOutputMW * 2.5f, 1250.0f));
	}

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

	// Tier 3-4 Brass & Alternate recipe balance rates
	static_assert(NearEq(ComputeItemsPerMin(kTier3BrassTubingBrassInput, kTier3BrassTubingCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kTier3BrassTubingOutput, kTier3BrassTubingCycleSeconds), 20.0f));
	static_assert(NearEq(ComputeItemsPerMin(kRefinedBrassCopperIngotInput, kRefinedBrassCycleSeconds), 40.0f));
	static_assert(NearEq(ComputeItemsPerMin(kRefinedBrassCoalInput, kRefinedBrassCycleSeconds), 40.0f));
	static_assert(NearEq(ComputeItemsPerMin(kRefinedBrassOutput, kRefinedBrassCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeItemsPerMin(kMoldedBrassTubingBrassInput, kMoldedBrassTubingCycleSeconds), 50.0f));
	static_assert(NearEq(ComputeItemsPerMin(kMoldedBrassTubingStoneInput, kMoldedBrassTubingCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kMoldedBrassTubingOutput, kMoldedBrassTubingCycleSeconds), 50.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltMasterKilnWoodInput, kAltMasterKilnCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltMasterKilnCoalOutput, kAltMasterKilnCycleSeconds), 120.0f));
	static_assert(kAltMasterKilnCoalOutput / kAltMasterKilnWoodInput == 4, "Master-Kiln Anthracite yields 4:1 (no Conjured Timber exploit)");
	static_assert(NearEq(ComputeItemsPerMin(kAltPeatCoalBiomassInput, kAltPeatCoalCycleSeconds), 75.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltPeatCoalOutput, kAltPeatCoalCycleSeconds), 45.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltQuartzCogitatorCopperSheetInput, kAltQuartzCogitatorCycleSeconds), 25.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltQuartzCogitatorSilicaInput, kAltQuartzCogitatorCycleSeconds), 25.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltQuartzCogitatorOutput, kAltQuartzCogitatorCycleSeconds), 10.0f));

	// Tier 4 Conjured Timber Planks (Cobble & Gear Mason) & Clockwork Cogitator production rates
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberPlanksOutput, kConjuredTimberCycleSeconds), 120.0f));
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberStoneInput, kConjuredTimberCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kConjuredTimberWireInput, kConjuredTimberCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kClockworkCogitatorOutput, kClockworkCogitatorCycleSeconds), 7.5f));
	static_assert(NearEq(ComputeItemsPerMin(kClockworkCogitatorWireInput, kClockworkCogitatorCycleSeconds), 22.5f));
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

	// Steam Crafting & Hard Drive Alternates (Tiers 5-8) rates, boiler divisors & anti-exploit checks
	// S1: Steam-Forged Boiler Plate (5 Brass + 30 m^3 HP Steam -> 5 Boiler Plate/min scaled to 50/min, 3 per Mk1 Boiler)
	static_assert(NearEq(ComputeItemsPerMin(kSteamBoilerPlateBrassInput, kSteamBoilerPlateCycleSeconds), 50.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSteamBoilerPlateSteamLiters, kSteamBoilerPlateCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kSteamBoilerPlateOutput, kSteamBoilerPlateCycleSeconds), 50.0f));
	static_assert(NearEq(90.0f / ComputeFluidRateM3PerMin(kSteamBoilerPlateSteamLiters, kSteamBoilerPlateCycleSeconds), 3.0f));

	// S2: Superheated Extruded Brass Tubing (60 Brass + 24 m^3 SH Steam -> 60 Tubing/min; 3 per T4/T5, 4 per Mk2, 5 per Mk3)
	static_assert(NearEq(ComputeItemsPerMin(kSuperSteamTubingBrassInput, kSuperSteamTubingCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSuperSteamTubingSteamLiters, kSuperSteamTubingCycleSeconds), 24.0f));
	static_assert(NearEq(ComputeItemsPerMin(kSuperSteamTubingOutput, kSuperSteamTubingCycleSeconds), 60.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kSuperSteamTubingSteamLiters, kSuperSteamTubingCycleSeconds), 3.0f));
	static_assert(NearEq(96.0f / ComputeFluidRateM3PerMin(kSuperSteamTubingSteamLiters, kSuperSteamTubingCycleSeconds), 4.0f));
	static_assert(NearEq(120.0f / ComputeFluidRateM3PerMin(kSuperSteamTubingSteamLiters, kSuperSteamTubingCycleSeconds), 5.0f));

	// S3: Superheated Vitriol Synthesis (60 Sulfur + 36 m^3 SH Steam -> 75 m^3 Vitriol/min; 2 per T4/T5, 8 per 3 Mk2)
	static_assert(NearEq(ComputeItemsPerMin(kSuperSteamVitriolSulfurInput, kSuperSteamVitriolCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSuperSteamVitriolSteamLiters, kSuperSteamVitriolCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSuperSteamVitriolOutputLiters, kSuperSteamVitriolCycleSeconds), 75.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kSuperSteamVitriolSteamLiters, kSuperSteamVitriolCycleSeconds), 2.0f));
	static_assert(NearEq((96.0f * 3.0f) / ComputeFluidRateM3PerMin(kSuperSteamVitriolSteamLiters, kSuperSteamVitriolCycleSeconds), 8.0f));

	// U1: Alternate: Steamed Copper Sheet (30 Copper + 22.5 m^3 HP Steam -> 30 Sheet/min, 4 per Mk1 Boiler)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamedCopperSheetCopperInput, kAltSteamedCopperSheetCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamedCopperSheetSteamLiters, kAltSteamedCopperSheetCycleSeconds), 22.5f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamedCopperSheetOutput, kAltSteamedCopperSheetCycleSeconds), 30.0f));
	static_assert(NearEq(90.0f / ComputeFluidRateM3PerMin(kAltSteamedCopperSheetSteamLiters, kAltSteamedCopperSheetCycleSeconds), 4.0f));

	// A1: Alternate: Steam-Cured Elastic Resin (40 Amber Resin + 30 m^3 HP Steam -> 30 Rubber/min, 3 per Mk1 Boiler)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamRubberResinInput, kAltSteamRubberCycleSeconds), 40.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamRubberSteamLiters, kAltSteamRubberCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamRubberOutput, kAltSteamRubberCycleSeconds), 30.0f));
	static_assert(NearEq(90.0f / ComputeFluidRateM3PerMin(kAltSteamRubberSteamLiters, kAltSteamRubberCycleSeconds), 3.0f));

	// A2: Alternate: Steam-Pressed Steel Girders (90 Steel + 30 m^3 HP Steam -> 30 Girders/min, 3 per Mk1 Boiler)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamSteelGirdersIngotInput, kAltSteamSteelGirdersCycleSeconds), 90.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSteelGirdersSteamLiters, kAltSteamSteelGirdersCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamSteelGirdersOutput, kAltSteamSteelGirdersCycleSeconds), 30.0f));
	static_assert(NearEq(90.0f / ComputeFluidRateM3PerMin(kAltSteamSteelGirdersSteamLiters, kAltSteamSteelGirdersCycleSeconds), 3.0f));

	// A3: Alternate: Superheated Steam-Blast Steel (90 Iron Ore + 48 m^3 SH Steam -> 90 Steel/min; 2 per Mk2, 3 per 2 T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kAltSuperSteamSteelIronInput, kAltSuperSteamSteelCycleSeconds), 90.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSuperSteamSteelSteamLiters, kAltSuperSteamSteelCycleSeconds), 48.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSuperSteamSteelOutput, kAltSuperSteamSteelCycleSeconds), 90.0f));
	static_assert(NearEq(96.0f / ComputeFluidRateM3PerMin(kAltSuperSteamSteelSteamLiters, kAltSuperSteamSteelCycleSeconds), 2.0f));
	static_assert(NearEq((72.0f * 2.0f) / ComputeFluidRateM3PerMin(kAltSuperSteamSteelSteamLiters, kAltSuperSteamSteelCycleSeconds), 3.0f));

	// A4: Alternate: Hydrothermal Quartz Crystal (75 Raw Quartz + 36 m^3 SH Steam -> 60 Crystal/min; 2 per T4/T5, 8 per 3 Mk2)
	static_assert(NearEq(ComputeItemsPerMin(kAltHydrothermalQuartzOreInput, kAltHydrothermalQuartzCycleSeconds), 75.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltHydrothermalQuartzSteamLiters, kAltHydrothermalQuartzCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltHydrothermalQuartzOutput, kAltHydrothermalQuartzCycleSeconds), 60.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltHydrothermalQuartzSteamLiters, kAltHydrothermalQuartzCycleSeconds), 2.0f));

	// A5: Alternate: Autoclaved Sky-Silver Slurry (180 Bauxite + 72 m^3 SH Steam -> 240 m^3 Slurry/min; 1 per T4/T5, 4 per 3 Mk2)
	static_assert(NearEq(ComputeItemsPerMin(kAltAutoclavedSlurryBauxiteInput, kAltAutoclavedSlurryCycleSeconds), 180.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltAutoclavedSlurrySteamLiters, kAltAutoclavedSlurryCycleSeconds), 72.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltAutoclavedSlurryOutputLiters, kAltAutoclavedSlurryCycleSeconds), 240.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltAutoclavedSlurrySteamLiters, kAltAutoclavedSlurryCycleSeconds), 1.0f));
	static_assert(NearEq((96.0f * 3.0f) / ComputeFluidRateM3PerMin(kAltAutoclavedSlurrySteamLiters, kAltAutoclavedSlurryCycleSeconds), 4.0f));

	// A6: Alternate: Steam-Cracked Aether Spirits (50 m^3 HOR + 36 m^3 SH Steam -> 120 m^3 Spirits/min; 2 per T4/T5)
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSpiritsHorLiters, kAltSteamSpiritsCycleSeconds), 50.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSpiritsSteamLiters, kAltSteamSpiritsCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSpiritsOutputLiters, kAltSteamSpiritsCycleSeconds), 120.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltSteamSpiritsSteamLiters, kAltSteamSpiritsCycleSeconds), 2.0f));

	// A7: Alternate: Steam-Catalyzed Aqua Regia (15 Iron Plate + 120 m^3 Nitrogen + 36 m^3 SH Steam -> 45 m^3 Acid/min; 2 per T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamAquaRegiaIronPlateInput, kAltSteamAquaRegiaCycleSeconds), 15.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamAquaRegiaNitrogenLiters, kAltSteamAquaRegiaCycleSeconds), 120.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamAquaRegiaSteamLiters, kAltSteamAquaRegiaCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamAquaRegiaOutputLiters, kAltSteamAquaRegiaCycleSeconds), 45.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltSteamAquaRegiaSteamLiters, kAltSteamAquaRegiaCycleSeconds), 2.0f));

	// Tier 9 Spire Phase 5 & Ascendant Steam Crafting checks (0 fuel loops)
	static_assert(ComputeSpireVisualPhase(9, 0.0f, false) == 4);
	static_assert(!IsSpirePhase5Unlocked(9, 0.0f, false));
	static_assert(IsSpirePhase5Unlocked(9, 1.0f, false));
	static_assert(ComputeSpireVisualPhase(9, 1.0f, false) == 5);
	static_assert(IsSpirePhase5Unlocked(9, 0.0f, true));
	static_assert(ComputeSpireVisualPhase(9, 0.0f, true) == 5);

	// S4: Steam-Tempered Philosopher's Stone (0.75 Part7 + 54 Trigon + 18 m^3 SH Steam -> 3.0 Stone/min; 4 per T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kSteamPhilosophersStonePart7Input, kSteamPhilosophersStoneCycleSeconds), 0.75f));
	static_assert(NearEq(ComputeItemsPerMin(kSteamPhilosophersStoneTrigonInput, kSteamPhilosophersStoneCycleSeconds), 54.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSteamPhilosophersStoneSteamLiters, kSteamPhilosophersStoneCycleSeconds), 18.0f));
	static_assert(NearEq(ComputeItemsPerMin(kSteamPhilosophersStoneOutput, kSteamPhilosophersStoneCycleSeconds), 3.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kSteamPhilosophersStoneSteamLiters, kSteamPhilosophersStoneCycleSeconds), 4.0f));

	// S5: Hydrothermal Arcane Diamonds (180 Coal + 60 Silica + 60 m^3 SH Steam -> 20 Diamonds/min; 2 per Mk3 Boiler)
	static_assert(NearEq(ComputeItemsPerMin(kSteamArcaneDiamondsCoalInput, kSteamArcaneDiamondsCycleSeconds), 180.0f));
	static_assert(NearEq(ComputeItemsPerMin(kSteamArcaneDiamondsSilicaInput, kSteamArcaneDiamondsCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kSteamArcaneDiamondsSteamLiters, kSteamArcaneDiamondsCycleSeconds), 60.0f));
	static_assert(NearEq(ComputeItemsPerMin(kSteamArcaneDiamondsOutput, kSteamArcaneDiamondsCycleSeconds), 20.0f));
	static_assert(NearEq(120.0f / ComputeFluidRateM3PerMin(kSteamArcaneDiamondsSteamLiters, kSteamArcaneDiamondsCycleSeconds), 2.0f));

	// A8: Alternate: Steam-Sintered Astral Lattice (15 Ingot + 36 m^3 SH Steam -> 60 Lattice/min; 2 per T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamAstralLatticeIngotInput, kAltSteamAstralLatticeCycleSeconds), 15.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamAstralLatticeSteamLiters, kAltSteamAstralLatticeCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamAstralLatticeOutput, kAltSteamAstralLatticeCycleSeconds), 60.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltSteamAstralLatticeSteamLiters, kAltSteamAstralLatticeCycleSeconds), 2.0f));

	// A9: Alternate: Steam-Annealed Chrono-Shard (15 Diamond + 10 Quartz Crystal + 36 m^3 SH Steam -> 10 Chrono-Shards/min; 2 per T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamChronoShardDiamondInput, kAltSteamChronoShardCycleSeconds), 15.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamChronoShardQuartzInput, kAltSteamChronoShardCycleSeconds), 10.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamChronoShardSteamLiters, kAltSteamChronoShardCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamChronoShardOutput, kAltSteamChronoShardCycleSeconds), 10.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltSteamChronoShardSteamLiters, kAltSteamChronoShardCycleSeconds), 2.0f));

	// A10: Alternate: Steam-Cast Singularity Vessel (2 Part9 + 36 VoidSphere + 36 m^3 SH Steam + 30 m^3 AquaRegia -> 20 Vessels/min; 2 per T4/T5)
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamSingularityVesselPart9Input, kAltSteamSingularityVesselCycleSeconds), 2.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamSingularityVesselDarkMatterIn, kAltSteamSingularityVesselCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSingularityVesselSteamLiters, kAltSteamSingularityVesselCycleSeconds), 36.0f));
	static_assert(NearEq(ComputeFluidRateM3PerMin(kAltSteamSingularityVesselAcidLiters, kAltSteamSingularityVesselCycleSeconds), 30.0f));
	static_assert(NearEq(ComputeItemsPerMin(kAltSteamSingularityVesselOutput, kAltSteamSingularityVesselCycleSeconds), 20.0f));
	static_assert(NearEq(72.0f / ComputeFluidRateM3PerMin(kAltSteamSingularityVesselSteamLiters, kAltSteamSingularityVesselCycleSeconds), 2.0f));

	// Fluid buffer safety check: every per-cycle fluid volume <= 25,000 L (well below 50,000 L manufacturer slot limit)
	static_assert(
		kSteamBoilerPlateSteamLiters <= 25000 &&
		kSuperSteamTubingSteamLiters <= 25000 &&
		kSuperSteamVitriolSteamLiters <= 25000 &&
		kSuperSteamVitriolOutputLiters <= 25000 &&
		kAltSteamedCopperSheetSteamLiters <= 25000 &&
		kAltSteamRubberSteamLiters <= 25000 &&
		kAltSteamSteelGirdersSteamLiters <= 25000 &&
		kAltSuperSteamSteelSteamLiters <= 25000 &&
		kAltHydrothermalQuartzSteamLiters <= 25000 &&
		kAltAutoclavedSlurrySteamLiters <= 25000 &&
		kAltAutoclavedSlurryOutputLiters <= 25000 &&
		kAltSteamSpiritsHorLiters <= 25000 &&
		kAltSteamSpiritsSteamLiters <= 25000 &&
		kAltSteamSpiritsOutputLiters <= 25000 &&
		kAltSteamAquaRegiaNitrogenLiters <= 25000 &&
		kAltSteamAquaRegiaSteamLiters <= 25000 &&
		kAltSteamAquaRegiaOutputLiters <= 25000 &&
		kSteamPhilosophersStoneSteamLiters <= 25000 &&
		kSteamArcaneDiamondsSteamLiters <= 25000 &&
		kAltSteamAstralLatticeSteamLiters <= 25000 &&
		kAltSteamChronoShardSteamLiters <= 25000 &&
		kAltSteamSingularityVesselSteamLiters <= 25000 &&
		kAltSteamSingularityVesselAcidLiters <= 25000);

	// Anti-exploit check for A6 (Steam-Cracked Aether Spirits):
	// Converting 40 m^3/min HOR -> 120 Cinder/min -> Mk.3 Boiler (133.33 Cinder/min -> 120 m^3 SH Steam/min) yields
	// 108 m^3/min SH Steam (feeds 3 Calcinators, adding +20*3 = +60 m^3 Spirits/min over Diluted Fuel),
	// strictly less than directly diluting 40 m^3/min HOR with Water (80 m^3 Spirits/min).
	constexpr float kCinderFrom40HorPerMin = 120.0f;
	constexpr float kMk3CinderPerMin = ComputeItemsPerMin(kTier7BoilerMk3CinderInput, kTier7BoilerMk3CinderCycleSeconds);
	constexpr float kMk3ShSteamPerMin = ComputeFluidRateM3PerMin(kTier7BoilerMk3CinderSteamLiters, kTier7BoilerMk3CinderCycleSeconds);
	constexpr float kShSteamFrom40Hor = kCinderFrom40HorPerMin * (kMk3ShSteamPerMin / kMk3CinderPerMin);
	constexpr float kExtraSpiritsPerCalcinator =
		ComputeFluidRateM3PerMin(kAltSteamSpiritsOutputLiters, kAltSteamSpiritsCycleSeconds) -
		ComputeFluidRateM3PerMin(kAltSteamSpiritsHorLiters, kAltSteamSpiritsCycleSeconds) * 2.0f; // vs Diluted Fuel (2x HOR)
	constexpr float kExtraSpiritsViaSteamExploit =
		(kShSteamFrom40Hor / ComputeFluidRateM3PerMin(kAltSteamSpiritsSteamLiters, kAltSteamSpiritsCycleSeconds)) * kExtraSpiritsPerCalcinator;
	static_assert(kExtraSpiritsViaSteamExploit < 80.0f, "Steam-Cracked Aether Spirits must never create a Cinder->Steam->Fuel loop");

	// Pure-C++20 tooltip vanilla-name toggle & formatting checks
	static_assert(!ShouldAppendVanillaTooltipLabel("Clockwork Cogitator", "Circuit Board", false));
	static_assert(ShouldAppendVanillaTooltipLabel("Clockwork Cogitator", "Circuit Board", true));
	static_assert(!ShouldAppendVanillaTooltipLabel("Compacted Coal", "compacted coal", true));
	static_assert(!ShouldAppendVanillaTooltipLabel("Timber Planks", "", true));

	{
		const std::string BaseDesc = "Precision clockwork calculating plates used in automated machines.";
		assert(FormatTooltipDescription(BaseDesc, "Clockwork Cogitator", "Circuit Board", false) == BaseDesc);
		assert(FormatTooltipDescription(BaseDesc, "Clockwork Cogitator", "Circuit Board", true)
			== "Precision clockwork calculating plates used in automated machines.\n\nVanilla: Circuit Board");
		assert(FormatTooltipDescription(BaseDesc, "Compacted Coal", "compacted coal", true) == BaseDesc);
		assert(FormatTooltipDescription(BaseDesc, "Timber Planks", "", true) == BaseDesc);
		assert(FormatTooltipDescription("", "Thunder-Maul", "Xeno-Basher", true) == "Vanilla: Xeno-Basher");
		assert(FormatTooltipDescription("", "Thunder-Maul", "Xeno-Basher", false).empty());
		// Idempotent toggling OFF -> ON -> OFF always derives cleanly from BaseDesc
		const std::string OnText = FormatTooltipDescription(BaseDesc, "Brass Tubing", "Steel Pipe", true);
		assert(OnText == BaseDesc + "\n\nVanilla: Steel Pipe");
		assert(FormatTooltipDescription(BaseDesc, "Brass Tubing", "Steel Pipe", false) == BaseDesc);
	}

	// Phase 5 Grand Ascension finale timeline & permanent portal visibility checks
	{
		constexpr FFantisFinaleVisualState S0 = EvaluatePhase5FinaleTimeline(0.0f);
		constexpr FFantisFinaleVisualState S10 = EvaluatePhase5FinaleTimeline(10.0f);
		constexpr FFantisFinaleVisualState S35 = EvaluatePhase5FinaleTimeline(35.0f);
		constexpr FFantisFinaleVisualState S64 = EvaluatePhase5FinaleTimeline(64.0f);
		constexpr FFantisFinaleVisualState S80 = EvaluatePhase5FinaleTimeline(80.0f);
		constexpr FFantisFinaleVisualState S95 = EvaluatePhase5FinaleTimeline(95.0f);
		constexpr FFantisFinaleVisualState S105 = EvaluatePhase5FinaleTimeline(105.0f);
		constexpr FFantisFinaleVisualState S109_5 = EvaluatePhase5FinaleTimeline(109.5f);
		constexpr FFantisFinaleVisualState S114 = EvaluatePhase5FinaleTimeline(114.0f);
		constexpr FFantisFinaleVisualState S125 = EvaluatePhase5FinaleTimeline(125.0f);
		constexpr FFantisFinaleVisualState S140 = EvaluatePhase5FinaleTimeline(140.0f);

		static_assert(S0.ActIndex == 1 && S10.ActIndex == 1 && S35.ActIndex == 2);
		static_assert(S64.ActIndex == 3 && S80.ActIndex == 3 && S95.ActIndex == 4);
		static_assert(S105.ActIndex == 4 && S109_5.ActIndex == 5 && S114.ActIndex == 5);
		static_assert(S125.ActIndex == 5 && S140.ActIndex == 5);
		static_assert(!S114.bComplete && S125.bComplete && S140.bComplete);

		static_assert(S0.ActiveSkyStage == 4 && S35.ActiveSkyStage == 4);
		static_assert(S64.ActiveSkyStage == 5 && S125.ActiveSkyStage == 5);

		static_assert(S35.CrownDescendAlpha == 0.0f);
		static_assert(S64.CrownDescendAlpha > 0.0f && S64.CrownDescendAlpha < 1.0f);
		static_assert(S80.CrownDescendAlpha == 1.0f && S140.CrownDescendAlpha == 1.0f);

		static_assert(S95.CountdownCompression == 0.0f);
		static_assert(S105.CountdownCompression > 0.0f && S105.CountdownCompression < 1.0f);
		static_assert(S109_5.CountdownCompression == 0.0f);

		static_assert(S105.PortalOpenAlpha == 0.0f);
		static_assert(S109_5.PortalOpenAlpha > 0.0f && S109_5.PortalOpenAlpha < 1.0f);
		static_assert(S114.PortalOpenAlpha == 1.0f && S125.PortalOpenAlpha == 1.0f && S140.PortalOpenAlpha == 1.0f);

		static_assert(S105.SupernovaBurstAlpha == 0.0f);
		static_assert(S109_5.SupernovaBurstAlpha > 0.4f);
		static_assert(S114.SupernovaBurstAlpha > 0.0f && S114.SupernovaBurstAlpha < 1.0f);
		static_assert(S125.SupernovaBurstAlpha == 0.0f && S140.SupernovaBurstAlpha == 0.0f);

		static_assert(S0.BeamIntensity == 0.0f && S109_5.BeamIntensity > 1.0f && S125.BeamIntensity == 0.0f);
		static_assert(S105.BeamWidthMul > S95.BeamWidthMul && S114.BeamWidthMul >= 2.99f);

		static_assert(!ShouldShowPermanentSkyPortal(false, -1));
		static_assert(!ShouldShowPermanentSkyPortal(false, 4));
		static_assert(ShouldShowPermanentSkyPortal(false, 5));
		static_assert(ShouldShowPermanentSkyPortal(true, -1));

		// Post-launch Eldritch Emergence epilogue timeline checks (Rift Tear -> Slow Crawl -> Spire Descent -> Bezier Flyoff)
		constexpr FFantisEldritchEpilogueState E0 = EvaluateEldritchEpilogueTimeline(0.0f);
		constexpr FFantisEldritchEpilogueState E13 = EvaluateEldritchEpilogueTimeline(13.5f);
		constexpr FFantisEldritchEpilogueState E22 = EvaluateEldritchEpilogueTimeline(22.0f);
		constexpr FFantisEldritchEpilogueState E45 = EvaluateEldritchEpilogueTimeline(45.0f);
		constexpr FFantisEldritchEpilogueState E60 = EvaluateEldritchEpilogueTimeline(60.0f);
		constexpr FFantisEldritchEpilogueState E80 = EvaluateEldritchEpilogueTimeline(80.0f);
		constexpr FFantisEldritchEpilogueState E95 = EvaluateEldritchEpilogueTimeline(95.0f);

		static_assert(E0.Phase == EFFEldritchEpiloguePhase::Hidden && !E0.bCreatureVisible && E0.PortalCrimsonAlpha == 0.0f && E0.RiftTearAlpha == 0.0f);
		static_assert(E13.Phase == EFFEldritchEpiloguePhase::PortalCorrupting && !E13.bCreatureVisible && E13.PortalCrimsonAlpha > 0.0f && E13.RiftTearAlpha > 0.0f && E13.RiftTearAlpha < 1.0f);
		static_assert(E22.Phase == EFFEldritchEpiloguePhase::Emerging && E22.bCreatureVisible && E22.EmergeProgress > 0.0f && E22.EmergeProgress < 1.0f && E22.RiftTearAlpha == 1.0f && E22.DescentProgress == 0.0f);
		static_assert(E45.Phase == EFFEldritchEpiloguePhase::Proclaiming && E45.bCreatureVisible && E45.EmergeProgress == 1.0f && E45.DescentProgress > 0.0f && E45.DescentProgress < 1.0f && E45.RiftTearAlpha == 1.0f);
		static_assert(E60.Phase == EFFEldritchEpiloguePhase::Proclaiming && E60.bCreatureVisible && E60.DescentProgress == 1.0f && E60.RiftTearAlpha > 0.0f && E60.RiftTearAlpha < 1.0f && E60.SkyMoodAlpha > 0.85f);
		static_assert(E80.Phase == EFFEldritchEpiloguePhase::Departing && E80.bCreatureVisible && E80.DescentProgress == 1.0f && E80.DepartProgress > 0.0f && E80.DepartProgress < 1.0f && E80.RiftTearAlpha == 0.0f);
		static_assert(E95.Phase == EFFEldritchEpiloguePhase::PatrolHandoff && E95.bComplete && E95.DepartProgress == 1.0f && E95.RiftTearAlpha == 0.0f && E95.SkyMoodAlpha == 0.0f);

		// Deterministic out-of-bounds horizon patrol stays strictly outside playable border across full 480s orbit
		for (int t = 0; t <= 480; t += 10)
		{
			const FFantisEldritchPatrolPose P = EvaluateEldritchHorizonPatrol(static_cast<double>(t));
			const double DistFromCenter = std::hypot(P.X - 50000.0, P.Y);
			assert(DistFromCenter >= 610000.0 && DistFromCenter <= 780000.0);
			assert(P.Z >= 145000.0 && P.Z <= 225000.0);
			assert(std::isfinite(P.YawDeg) && std::isfinite(P.PitchDeg) && std::isfinite(P.RollDeg));
			assert(P.PitchDeg >= -12.01f && P.PitchDeg <= 12.01f);
		}
	}

	// Customizer unpainted default sentinel & paint finish detection checks
	{
		// 1. All 9 untouched default pairs with Default finish (R=1.0, M=0.0) -> PaintActive=false
		static_assert(!IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.109804f, 0.109804f, 0.109804f, 0.952941f, 0.301961f, 0.066667f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.109804f, 0.109804f, 0.109804f, 0.188235f, 0.188235f, 0.188235f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.109804f, 0.109804f, 0.109804f, 0.109804f, 0.109804f, 0.109804f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.952941f, 0.301961f, 0.066667f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 1.0f, 0.0f, 0.929412f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(1.0f, 1.0f, 1.0f, 0.952941f, 0.301961f, 0.066667f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0.0f));
		static_assert(!IsFantisPaintActive(1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0.0f));

		// 2. Painted swatches -> PaintActive=true
		static_assert(IsFantisPaintActive(0.0f, 0.144128f, 0.386430f, 0.904661f, 0.456411f, 0.015996f, 1.0f, 0.0f)); // Swatch 1
		static_assert(IsFantisPaintActive(0.114435f, 0.132868f, 0.262251f, 0.955973f, 0.300544f, 0.066626f, 1.0f, 0.0f)); // Swatch 15
		static_assert(IsFantisPaintActive(1.0f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f, 0.0f)); // Custom pure white
		static_assert(IsFantisPaintActive(0.80f, 0.10f, 0.10f, 0.113725f, 0.133333f, 0.262745f, 1.0f, 0.0f)); // Edited Slot 0

		// 3. Stock colors combined with ANY non-default Paint Finish -> PaintActive=true
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 4.0f, 0.0f)); // Matte
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.4f, 0.0f)); // Shiny
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.5f, 1.0f)); // Copper
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.33f, 1.0f)); // Caterium
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.2f, 1.0f)); // Chrome
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.35f, 1.0f)); // CarbonSteel
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f, 0.55f, 1.0f)); // Unpainted
		static_assert(IsFantisPaintActive(0.952941f, 0.301961f, 0.066667f, 0.952941f, 0.301961f, 0.066667f, 0.55f, 1.0f)); // Slot 17 + Unpainted

		// 4. All 15 curated Phase 4 heraldic swatches trigger PaintActive=true (no false-negative collisions)
		static_assert(IsFantisPaintActive(0.42f, 0.035f, 0.045f, 0.76f, 0.50f, 0.09f, 1.0f, 0.0f));   // 1: Royal Crimson & Sun-Gold
		static_assert(IsFantisPaintActive(0.045f, 0.20f, 0.08f, 0.42f, 0.25f, 0.09f, 1.0f, 0.0f));   // 2: Guild Forest & Burnished Oak
		static_assert(IsFantisPaintActive(0.04f, 0.13f, 0.42f, 0.58f, 0.64f, 0.72f, 1.0f, 0.0f));    // 3: Cobalt Keep & Mithril Silver
		static_assert(IsFantisPaintActive(0.035f, 0.035f, 0.045f, 0.66f, 0.44f, 0.12f, 1.0f, 0.0f)); // 4: Obsidian Forge & Clockwork Brass
		static_assert(IsFantisPaintActive(0.03f, 0.34f, 0.38f, 0.62f, 0.74f, 0.78f, 1.0f, 0.0f));    // 5: Aether Teal & Pale Mithril
		static_assert(IsFantisPaintActive(0.22f, 0.055f, 0.36f, 0.72f, 0.52f, 0.14f, 1.0f, 0.0f));   // 6: Amethyst Spire & Antique Gold
		static_assert(IsFantisPaintActive(0.78f, 0.72f, 0.56f, 0.24f, 0.075f, 0.045f, 1.0f, 0.0f));  // 7: Parchment Ivory & Mahogany
		static_assert(IsFantisPaintActive(0.09f, 0.32f, 0.26f, 0.64f, 0.24f, 0.09f, 1.0f, 0.0f));    // 8: Verdigris Patina & Hammered Copper
		static_assert(IsFantisPaintActive(0.74f, 0.46f, 0.05f, 0.11f, 0.13f, 0.17f, 1.0f, 0.0f));    // 9: Saffron Guild & Iron Slate
		static_assert(IsFantisPaintActive(0.52f, 0.14f, 0.065f, 0.68f, 0.62f, 0.48f, 1.0f, 0.0f));   // 10: Terracotta Kiln & Warm Limestone
		static_assert(IsFantisPaintActive(0.035f, 0.055f, 0.20f, 0.70f, 0.75f, 0.86f, 1.0f, 0.0f));  // 11: Midnight Indigo & Starlight Silver
		static_assert(IsFantisPaintActive(0.035f, 0.34f, 0.15f, 0.55f, 0.38f, 0.10f, 1.0f, 0.0f));   // 12: Emerald Alchemist & Tarnished Brass
		static_assert(IsFantisPaintActive(0.26f, 0.025f, 0.085f, 0.62f, 0.28f, 0.20f, 1.0f, 0.0f));  // 13: Burgundy Velvet & Rose Copper
		static_assert(IsFantisPaintActive(0.48f, 0.68f, 0.80f, 0.05f, 0.14f, 0.34f, 1.0f, 0.0f));    // 14: Glacier Frost & Deep Sapphire
		static_assert(IsFantisPaintActive(0.085f, 0.085f, 0.095f, 0.72f, 0.24f, 0.04f, 1.0f, 0.0f)); // 15: Charcoal Basalt & Ember Ochre
	}

	// Photosensitive Mode policy & math helpers
	{
		// Flicker suppression
		static_assert(ApplyPhotosensitiveFlicker(1.14f, false) == 1.14f);
		static_assert(ApplyPhotosensitiveFlicker(0.78f, false) == 0.78f);
		static_assert(ApplyPhotosensitiveFlicker(1.14f, true) == 1.0f);
		static_assert(ApplyPhotosensitiveFlicker(0.78f, true) == 1.0f);

		// Light intensity clamping, flicker & burst suppression
		assert(std::fabs(ComputePhotosensitiveLightIntensity(20.0f, 1.15f, 52.0f, 12.0f, false) - 75.0f) < 1e-4f);
		assert(std::fabs(ComputePhotosensitiveLightIntensity(20.0f, 1.15f, 52.0f, 12.0f, true) - 12.0f) < 1e-4f);
		assert(std::fabs(ComputePhotosensitiveLightIntensity(8.0f, 0.85f, 30.0f, 12.0f, true) - 8.0f) < 1e-4f);
		assert(std::fabs(ComputePhotosensitiveLightIntensity(-5.0f, 1.0f, 0.0f, 12.0f, true) - 0.0f) < 1e-4f);
		assert(std::fabs(ComputePhotosensitiveLightIntensity(10.0f, 1.0f, 0.0f, -2.0f, true) - 0.0f) < 1e-4f);
		assert(std::fabs(ComputePhotosensitiveLightIntensity(-5.0f, 1.0f, 0.0f, 12.0f, false) - 0.0f) < 1e-4f);

		// Emissive capping
		static_assert(ComputePhotosensitiveEmissive(24.0f, 3.2f, false) == 24.0f);
		static_assert(ComputePhotosensitiveEmissive(24.0f, 3.2f, true) == 3.2f);
		static_assert(ComputePhotosensitiveEmissive(1.8f, 3.2f, true) == 1.8f);
		static_assert(ComputePhotosensitiveEmissive(-3.0f, 3.2f, true) == 0.0f);
		static_assert(ComputePhotosensitiveEmissive(-3.0f, 3.2f, false) == 0.0f);

		// Flash VFX spawn gating
		static_assert(ShouldSpawnPhotosensitiveFlashVfx(false));
		static_assert(!ShouldSpawnPhotosensitiveFlashVfx(true));

		// Factory production indicator flashing pattern resolution
		static_assert(ResolveIndicatorFlashingPattern(0, false) == 0);
		static_assert(ResolveIndicatorFlashingPattern(2, false) == 2);
		static_assert(ResolveIndicatorFlashingPattern(1, true) == 0);
		static_assert(ResolveIndicatorFlashingPattern(2, true) == 0);
	}

	// Somersloop visual helpers (armillary status core, lantern crystal, gear speed scaling)
	{
		static_assert(!IsFactorySomerslooped(1.0f, 1.0f, false));
		static_assert(IsFactorySomerslooped(1.25f, 1.0f, false));
		static_assert(IsFactorySomerslooped(1.0f, 1.50f, false));
		static_assert(IsFactorySomerslooped(1.0f, 1.0f, true));

		// Gear/moving part speed curve
		assert(std::fabs(ComputeFactoryAnimSpeedScale(1.0f, 1.0f, false) - 1.0f) < 1e-4f);
		assert(ComputeFactoryAnimSpeedScale(2.5f, 1.0f, false) > 1.60f && ComputeFactoryAnimSpeedScale(2.5f, 1.0f, false) < 1.72f);
		assert(std::fabs(ComputeFactoryAnimSpeedScale(1.0f, 2.0f, false) - 1.70f) < 1e-4f);
		assert(std::fabs(ComputeFactoryAnimSpeedScale(2.5f, 2.0f, false) - 2.55f) < 1e-4f);
		assert(std::fabs(ComputeFactoryAnimSpeedScale(2.5f, 2.0f, true) - 1.25f) < 1e-4f);
		assert(ComputeFactoryAnimSpeedScale(0.0f, 0.5f, false) >= 0.35f);

		// Lantern flame status colors (Green optimal / Yellow non-optimal / Red not running / White overclocked — never purple!)
		constexpr IndicatorLinearRgb GreenOrig{ 0.0f, 1.0f, 0.0f };
		constexpr IndicatorLinearRgb BlueOrig{ 0.15f, 0.255f, 0.75f };
		constexpr IndicatorLinearRgb UnsloopedGreen = ResolveSomersloopIndicatorColor(GreenOrig, false, false);
		static_assert(UnsloopedGreen.G == 1.0f && UnsloopedGreen.R == 0.0f);
		constexpr IndicatorLinearRgb UnsloopedOverclockWhite = ResolveSomersloopIndicatorColor(BlueOrig, false, true);
		static_assert(UnsloopedOverclockWhite.R >= 0.95f && UnsloopedOverclockWhite.G >= 0.95f && UnsloopedOverclockWhite.B == 1.0f);
		constexpr IndicatorLinearRgb SloopedOptimalGreen = ResolveSomersloopIndicatorColor(GreenOrig, true, false, ESloopCoreStatus::RunningOptimalGreen);
		static_assert(SloopedOptimalGreen.G == 1.0f && SloopedOptimalGreen.R == 0.0f && SloopedOptimalGreen.B == 0.0f);
		constexpr IndicatorLinearRgb SloopedOverclockWhite = ResolveSomersloopIndicatorColor(BlueOrig, true, true, ESloopCoreStatus::OverclockedWhite);
		static_assert(SloopedOverclockWhite.R >= 0.95f && SloopedOverclockWhite.G >= 0.95f && SloopedOverclockWhite.B == 1.0f);
		constexpr IndicatorLinearRgb SloopedNonOptimalYellow = ResolveSomersloopIndicatorColor(GreenOrig, true, false, ESloopCoreStatus::NonOptimalYellow);
		static_assert(SloopedNonOptimalYellow.R == 1.0f && SloopedNonOptimalYellow.G >= 0.80f && SloopedNonOptimalYellow.B < 0.1f);
		constexpr IndicatorLinearRgb SloopedShardNonOptimalYellow = ResolveSomersloopIndicatorColor(BlueOrig, true, true, ESloopCoreStatus::NonOptimalYellow);
		static_assert(SloopedShardNonOptimalYellow.R == 1.0f && SloopedShardNonOptimalYellow.G >= 0.80f && SloopedShardNonOptimalYellow.B < 0.1f);

		// Armillary flame status classification (Red / Yellow / Green / White)
		static_assert(ClassifySloopCoreStatus(false, false, false, false, false, false, 1.0f, false, 0.0f) == ESloopCoreStatus::NotRunningRed);
		static_assert(ClassifySloopCoreStatus(true, true, false, true, false, false, 1.0f, false, 0.0f) == ESloopCoreStatus::NotRunningRed);
		static_assert(ClassifySloopCoreStatus(true, false, false, false, true, false, 1.0f, false, 0.0f) == ESloopCoreStatus::NotRunningRed);
		static_assert(ClassifySloopCoreStatus(true, false, false, true, false, false, 1.0f, false, 0.0f) == ESloopCoreStatus::NonOptimalYellow);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, false, 1.0f, true, 0.72f) == ESloopCoreStatus::NonOptimalYellow);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, true, 2.0f, true, 0.60f) == ESloopCoreStatus::NonOptimalYellow);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, false, 1.0f, false, 0.0f) == ESloopCoreStatus::RunningOptimalGreen);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, false, 1.0f, true, 0.98f) == ESloopCoreStatus::RunningOptimalGreen);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, true, 2.0f, true, 0.99f) == ESloopCoreStatus::OverclockedWhite);
		static_assert(ClassifySloopCoreStatus(true, false, true, false, false, false, 1.5f, false, 0.0f) == ESloopCoreStatus::OverclockedWhite);

		constexpr IndicatorLinearRgb RedRgb = ResolveSloopCoreStatusRgb(ESloopCoreStatus::NotRunningRed);
		constexpr IndicatorLinearRgb YellowRgb = ResolveSloopCoreStatusRgb(ESloopCoreStatus::NonOptimalYellow);
		constexpr IndicatorLinearRgb GreenRgb = ResolveSloopCoreStatusRgb(ESloopCoreStatus::RunningOptimalGreen);
		constexpr IndicatorLinearRgb WhiteRgb = ResolveSloopCoreStatusRgb(ESloopCoreStatus::OverclockedWhite);
		static_assert(RedRgb.R == 1.0f && RedRgb.G < 0.1f && RedRgb.B < 0.1f);
		static_assert(YellowRgb.R == 1.0f && YellowRgb.G > 0.8f && YellowRgb.B < 0.1f);
		static_assert(GreenRgb.R < 0.1f && GreenRgb.G == 1.0f && GreenRgb.B < 0.25f);
		static_assert(WhiteRgb.R >= 0.95f && WhiteRgb.G >= 0.95f && WhiteRgb.B == 1.0f);

		// Emissive caps (normal & photosensitive)
		static_assert(ComputeSloopArmillaryEmissive(false, 2.0f, false) == 7.5f);
		static_assert(ComputeSloopArmillaryEmissive(true, 2.0f, false) == 21.0f);
		static_assert(ComputeSloopArmillaryEmissive(true, 2.0f, true) == 3.5f);
		static_assert(ComputeSloopCoreEmissive(ESloopCoreStatus::OverclockedWhite, false) == 22.0f);
		static_assert(ComputeSloopCoreEmissive(ESloopCoreStatus::RunningOptimalGreen, false) == 18.0f);
		static_assert(ComputeSloopCoreEmissive(ESloopCoreStatus::NonOptimalYellow, false) == 15.0f);
		static_assert(ComputeSloopCoreEmissive(ESloopCoreStatus::NotRunningRed, false) == 13.0f);
		static_assert(ComputeSloopCoreEmissive(ESloopCoreStatus::OverclockedWhite, true) == 4.0f);
	}

	// Condensing Cooling Tower power status & NO POWER UI banner classification
	{
		static_assert(ClassifyCoolingTowerPowerStatus(false, false) == ECoolingTowerPowerStatus::NoPowerError);
		static_assert(ClassifyCoolingTowerPowerStatus(false, true) == ECoolingTowerPowerStatus::NoPowerError);
		static_assert(ClassifyCoolingTowerPowerStatus(true, true) == ECoolingTowerPowerStatus::StandbyPaused);
		static_assert(ClassifyCoolingTowerPowerStatus(true, false) == ECoolingTowerPowerStatus::PoweredCooling);

		static_assert(ShouldShowCoolingTowerNoPowerBanner(true, false));
		static_assert(!ShouldShowCoolingTowerNoPowerBanner(true, true));
		static_assert(!ShouldShowCoolingTowerNoPowerBanner(false, false));
		static_assert(!ShouldShowCoolingTowerNoPowerBanner(false, true));
	}

	std::cout << "FantisFactory progression & narrative core tests passed (10 tiers, 50 pipeline steps).\n";
	return 0;
}
