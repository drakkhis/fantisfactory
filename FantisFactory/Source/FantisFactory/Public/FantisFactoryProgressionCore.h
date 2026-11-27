#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>

namespace FantisFactoryCore
{

enum class EFantisEra : uint8_t
{
	Tier0_FrontierTimber = 0,
	Tier1_WroughtIron = 1,
	Tier2_MasonryAndGears = 2,
	Tier3_EarlySteampunk = 3,
	Tier4_HighClockwork = 4,
	Tier5_AlchemicalEra = 5,
	Tier6_AetherTech = 6,
	Tier7_HighArcane = 7,
	Tier8_CelestialMagic = 8,
	Tier9_AscendantArcana = 9,
};

enum class EFantisStepKind : uint8_t
{
	Resources = 0,
	Items = 1,
	Machines = 2,
	Logistics = 3,
	RecipesAndMilestones = 4,
};

inline constexpr std::size_t kTierCount = 10;
inline constexpr std::size_t kStepsPerTier = 5;
inline constexpr std::size_t kTotalPipelineSteps = kTierCount * kStepsPerTier;
inline constexpr uint8_t kAllStepsMask = 0x1F;
inline constexpr uint8_t kWoodcuttersAxeUnlockTier = 0;
inline constexpr uint8_t kChainsawRelocatedUnlockTier = 3;
inline constexpr int32_t kTimberPlanksLogInput = 1;
inline constexpr int32_t kTimberPlanksOutput = 4;
inline constexpr int32_t kBeltMk1PlankCost = 2;
inline constexpr uint8_t kTimberPlanksUnlockTier = 0;

struct FFantisTierSpec
{
	uint8_t TierIndex;
	EFantisEra Era;
	std::string_view Title;
	std::string_view BeltName;
	std::string_view WorkflowDoc;
	bool bRequiresManualWood;
	bool bAutomatesWood;
};

[[nodiscard]] constexpr std::array<FFantisTierSpec, kTierCount> GetAllTiers() noexcept
{
	return {{
		{0, EFantisEra::Tier0_FrontierTimber, "Frontier Timber", "Mk.1 Wooden Roller Belt", "docs/TIER_00_WORKFLOW.md", true, false},
		{1, EFantisEra::Tier1_WroughtIron, "Wrought Iron", "Mk.1 Wooden Bucket Lift", "docs/TIER_01_WORKFLOW.md", true, false},
		{2, EFantisEra::Tier2_MasonryAndGears, "Masonry & Gears", "Mk.2 Riveted Iron Belt", "docs/TIER_02_WORKFLOW.md", false, false},
		{3, EFantisEra::Tier3_EarlySteampunk, "Early Steampunk", "Tarnished Copper Pipe", "docs/TIER_03_WORKFLOW.md", false, false},
		{4, EFantisEra::Tier4_HighClockwork, "High Clockwork", "Mk.3 Clockwork Track Belt", "docs/TIER_04_WORKFLOW.md", false, true},
		{5, EFantisEra::Tier5_AlchemicalEra, "The Alchemical Era", "Glass-Lined Alchemical Pipe", "docs/TIER_05_WORKFLOW.md", false, true},
		{6, EFantisEra::Tier6_AetherTech, "Aether-Tech & Sky-Forging", "Mk.4 Runed Brass & Mithril Belt", "docs/TIER_06_WORKFLOW.md", false, true},
		{7, EFantisEra::Tier7_HighArcane, "High Arcane & Mana Reactors", "Mk.5 Levitation Stream Belt", "docs/TIER_07_WORKFLOW.md", false, true},
		{8, EFantisEra::Tier8_CelestialMagic, "Celestial Magic & Astral Conversion", "Mk.6 Astral Light Conduit", "docs/TIER_08_WORKFLOW.md", false, true},
		{9, EFantisEra::Tier9_AscendantArcana, "Ascendant Arcana", "Dimensional Rift Chest", "docs/TIER_09_WORKFLOW.md", false, true},
	}};
}

[[nodiscard]] constexpr uint8_t StepBit(EFantisStepKind Step) noexcept
{
	return static_cast<uint8_t>(1u << static_cast<uint8_t>(Step));
}

[[nodiscard]] constexpr bool RequiresManualWoodGathering(uint8_t Tier) noexcept
{
	return Tier <= 1;
}

[[nodiscard]] constexpr bool HasAutomatedWoodRecipe(uint8_t Tier) noexcept
{
	return Tier >= 4 && Tier < kTierCount;
}

[[nodiscard]] constexpr bool IsWoodcuttersAxeAvailableAtTier(uint8_t Tier) noexcept
{
	return Tier >= kWoodcuttersAxeUnlockTier && Tier < kTierCount;
}

[[nodiscard]] constexpr bool IsVanillaChainsawAvailableAtTier(uint8_t Tier) noexcept
{
	return Tier >= kChainsawRelocatedUnlockTier && Tier < kTierCount;
}

[[nodiscard]] constexpr bool IsVerticalSliceTier(uint8_t Tier) noexcept
{
	return Tier <= 1;
}

[[nodiscard]] constexpr bool IsStepDependencySatisfied(
	uint8_t TargetTier,
	EFantisStepKind TargetStep,
	const std::array<uint8_t, kTierCount>& CompletedMasks) noexcept
{
	if (TargetTier >= kTierCount)
	{
		return false;
	}

	if (TargetTier > 0 && (CompletedMasks[TargetTier - 1] & kAllStepsMask) != kAllStepsMask)
	{
		return false;
	}

	const uint8_t StepIndex = static_cast<uint8_t>(TargetStep);
	if (StepIndex >= kStepsPerTier)
	{
		return false;
	}

	const uint8_t PriorStepsMask = static_cast<uint8_t>((1u << StepIndex) - 1u);
	return (CompletedMasks[TargetTier] & PriorStepsMask) == PriorStepsMask;
}

} // namespace FantisFactoryCore
