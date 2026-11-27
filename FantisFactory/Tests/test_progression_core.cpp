#include "FantisFactoryProgressionCore.h"

#include <array>
#include <cassert>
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

	std::cout << "FantisFactory progression core tests passed (10 tiers, 50 pipeline steps).\n";
	return 0;
}
