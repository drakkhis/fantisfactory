#pragma once

#include <algorithm>
#include <array>
#include <cmath>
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
inline constexpr int32_t kTier2BeltMk2Speed = 120;
inline constexpr int32_t kKilnCharcoalLogInput = 4;
inline constexpr int32_t kKilnCharcoalOutput = 8;
inline constexpr int32_t kTier2Phase1ClockworkFramingGoal = 50;
inline constexpr int32_t kAssemblerMaxBeltInputs = 2;

inline constexpr float kTier1WindmillNominalMW = 20.0f;
inline constexpr float kTier1WindmillBaseMW = 14.0f;
inline constexpr float kWindmillAltitudeCapCm = 24000.0f;
inline constexpr float kWindmillMaxAltitudeBonus = 0.80f;
inline constexpr float kWindmillSpacingRadiusCm = 2800.0f;
inline constexpr float kWindmillMinSpacingMultiplier = 0.35f;
inline constexpr float kWindmillBreezeAmplitude = 0.12f;

[[nodiscard]] constexpr float ComputeWindmillAltitudeMultiplier(float WorldZCm) noexcept
{
	const float NormAlt = std::clamp(WorldZCm / kWindmillAltitudeCapCm, 0.0f, 1.0f);
	return 1.0f + kWindmillMaxAltitudeBonus * NormAlt;
}

[[nodiscard]] constexpr float ComputeWindmillSpacingMultiplier(float CombinedOverlapWeight) noexcept
{
	const float SafeWeight = std::max(0.0f, CombinedOverlapWeight);
	return std::clamp(1.0f - 0.22f * SafeWeight, kWindmillMinSpacingMultiplier, 1.0f);
}

[[nodiscard]] inline float ComputeWindmillBreezeMultiplier(float TimeSeconds, float PhaseRad) noexcept
{
	constexpr float kTwoPi = 6.28318530717958647692f;
	const float Primary = std::sin(TimeSeconds * (kTwoPi / 55.0f) + PhaseRad);
	const float Secondary = std::sin(TimeSeconds * (kTwoPi / 130.0f) + 1.7f * PhaseRad);
	return 1.0f + 0.08f * Primary + 0.04f * Secondary;
}

[[nodiscard]] constexpr float ComputeWindmillOutputMW(
	float BaseMW,
	float AltitudeMult,
	float SpacingMult,
	float BreezeMult) noexcept
{
	return std::max(0.0f, BaseMW * AltitudeMult * SpacingMult * BreezeMult);
}

// Tier 3 Early Steampunk Power & Brass Metallurgy specs
inline constexpr float kTier3MasonryWindmillNominalMW = 60.0f;
inline constexpr float kTier3MasonryWindmillBaseMW = 44.0f;
inline constexpr float kTier3MasonryWindmillSpacingRadiusCm = 3600.0f;

inline constexpr float kTier3SteamEnergyMJPerLiter = 0.10f; // 100 MJ/m^3
inline constexpr float kTier3SteamTurbineOutputMW = 150.0f;

inline constexpr float kTier3BoilerCycleSeconds = 4.0f;
inline constexpr int32_t kTier3BoilerWaterInputLiters = 6000;   // 90 m^3/min
inline constexpr int32_t kTier3BoilerSteamOutputLiters = 6000;  // 90 m^3/min (1:1 per 150 MW Steam Turbine)
inline constexpr int32_t kTier3BoilerCoalInput = 2;             // 30/min (9,000 MJ/min = 150 MW, exact vanilla Coal parity)
inline constexpr float kTier3BoilerKindlingCycleSeconds = 6.0f;
inline constexpr int32_t kTier3BoilerKindlingInput = 2;         // 20/min (9,000 MJ/min = 150 MW)
inline constexpr int32_t kTier3BoilerKindlingWaterInputLiters = 9000;   // 90 m^3/min
inline constexpr int32_t kTier3BoilerKindlingSteamOutputLiters = 9000;  // 90 m^3/min
inline constexpr int32_t kTier3BoilerLogsInput = 6;             // 90/min (9,000 MJ/min = 150 MW)

[[nodiscard]] constexpr float ComputeFluidConsumptionM3PerMin(
	float OutputMW,
	float EnergyMJPerLiter) noexcept
{
	if (OutputMW <= 0.0f || EnergyMJPerLiter <= 0.0f)
	{
		return 0.0f;
	}
	return (OutputMW / (EnergyMJPerLiter * 1000.0f)) * 60.0f;
}

[[nodiscard]] constexpr float ComputeFluidRateM3PerMin(
	int32_t LitersPerCycle,
	float CycleSeconds) noexcept
{
	if (LitersPerCycle <= 0 || CycleSeconds <= 0.0f)
	{
		return 0.0f;
	}
	return (static_cast<float>(LitersPerCycle) / 1000.0f) * (60.0f / CycleSeconds);
}

constexpr bool IsSpirePhase2UnlockedForLastTier(int32_t LastTierOfPhase) noexcept
{
	return LastTierOfPhase >= 4;
}

constexpr bool IsSpirePhase3UnlockedForLastTier(int32_t LastTierOfPhase) noexcept
{
	return LastTierOfPhase >= 6;
}

[[nodiscard]] constexpr uint8_t ComputeSpireVisualPhase(int32_t LastTierOfPhase) noexcept
{
	if (IsSpirePhase3UnlockedForLastTier(LastTierOfPhase))
	{
		return 3;
	}
	if (IsSpirePhase2UnlockedForLastTier(LastTierOfPhase))
	{
		return 2;
	}
	return 1;
}

// Tier 4 High Clockwork & Conjured Timber specs
inline constexpr int32_t kTier4BeltMk3Speed = 270;
inline constexpr int32_t kConjuredTimberStoneInput = 2;
inline constexpr int32_t kConjuredTimberWireInput = 1;
inline constexpr int32_t kConjuredTimberLogOutput = 4;
inline constexpr float kConjuredTimberCycleSeconds = 4.0f; // 60 Timber Logs/min in Cobble & Gear Mason
inline constexpr int32_t kClockworkCogitatorWireInput = 6;
inline constexpr int32_t kClockworkCogitatorBoilerPlateInput = 2;
inline constexpr int32_t kClockworkCogitatorOutput = 1;
inline constexpr float kClockworkCogitatorCycleSeconds = 8.0f; // 7.5 Clockwork Cogitators/min

// Tier 5 The Alchemical Era specs
inline constexpr int32_t kTier5BeltMk4Speed = 480;
inline constexpr float kTier5FuelGeneratorOutputMW = 250.0f;
inline constexpr int32_t kTier5BoilerCinderInput = 5;
inline constexpr int32_t kTier5BoilerCinderWaterLiters = 9000;
inline constexpr int32_t kTier5BoilerCinderSteamLiters = 9000;
inline constexpr float kTier5BoilerCinderCycleSeconds = 6.0f; // 50/min * 180 MJ = 9,000 MJ/min (150 MW parity)
inline constexpr int32_t kTier5BoilerCompactedCoalInput = 2;
inline constexpr int32_t kTier5BoilerCompactedCoalWaterLiters = 12600;
inline constexpr int32_t kTier5BoilerCompactedCoalSteamLiters = 12600;
inline constexpr float kTier5BoilerCompactedCoalCycleSeconds = 8.4f; // 14.2857/min * 630 MJ = 9,000 MJ/min (150 MW parity)

// Tier 6 Grand Railways, High Pressure & Phase 3 Spire specs
inline constexpr float kTier6AetherWindSpireNominalMW = 160.0f;
inline constexpr float kTier6AetherWindSpireBaseMW = 140.0f;
inline constexpr float kTier6AetherWindSpireMaxMW = 252.0f; // 1.8x at altitude cap (before breeze gust)
inline constexpr float kTier6AetherWindSpireSpacingRadiusCm = 4500.0f; // 45 m clear radius
inline constexpr float kTier6AetherWindSpireMinSpacingMeters = 45.0f;
inline constexpr float kTier6MithrilPipeMk2FlowM3PerMin = 600.0f;
inline constexpr float kTier6ArcanePumpMk2HeadLiftMeters = 50.0f;
inline constexpr float kTier6ArcanePumpMk2PowerMW = 8.0f;
inline constexpr int32_t kPhase3SpirePart3Goal = 2500; // Astral Astrolabe
inline constexpr int32_t kPhase3SpirePart4Goal = 500;  // Clockwork Drive Engine
inline constexpr int32_t kPhase3SpirePart5Goal = 100;  // Celestial Gyroscope

[[nodiscard]] constexpr float ComputeAetherWindSpireOutputMW(float AltitudeMeters) noexcept
{
	return ComputeWindmillOutputMW(
		kTier6AetherWindSpireBaseMW,
		ComputeWindmillAltitudeMultiplier(AltitudeMeters * 100.0f),
		1.0f,
		1.0f);
}

[[nodiscard]] constexpr float ComputeItemsPerMin(int32_t CountPerCycle, float CycleSeconds) noexcept
{
	if (CountPerCycle <= 0 || CycleSeconds <= 0.0f)
	{
		return 0.0f;
	}
	return static_cast<float>(CountPerCycle) * (60.0f / CycleSeconds);
}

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
