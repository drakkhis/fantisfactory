#include "FantisFactoryProgressionCore.h"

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
	assert(!IsSpirePhase2UnlockedForLastTier(3));
	assert(IsSpirePhase2UnlockedForLastTier(4));
	assert(IsSpirePhase2UnlockedForLastTier(6));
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

	std::cout << "FantisFactory progression core tests passed (10 tiers, 50 pipeline steps).\n";
	return 0;
}
