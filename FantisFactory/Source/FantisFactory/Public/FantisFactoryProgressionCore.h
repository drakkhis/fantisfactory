#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>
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

constexpr bool IsSpirePhase4UnlockedForLastTier(int32_t LastTierOfPhase) noexcept
{
	return LastTierOfPhase >= 8;
}

constexpr bool IsSpirePhase5Unlocked(
	int32_t LastTierOfPhase,
	float PhasePriority,
	bool bIsGameCompleted) noexcept
{
	return bIsGameCompleted || (LastTierOfPhase >= 9 && PhasePriority >= 0.5f);
}

[[nodiscard]] constexpr uint8_t ComputeSpireVisualPhase(int32_t LastTierOfPhase) noexcept
{
	if (IsSpirePhase4UnlockedForLastTier(LastTierOfPhase))
	{
		return 4;
	}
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

[[nodiscard]] constexpr uint8_t ComputeSpireVisualPhase(
	int32_t LastTierOfPhase,
	float PhasePriority,
	bool bIsGameCompleted) noexcept
{
	if (IsSpirePhase5Unlocked(LastTierOfPhase, PhasePriority, bIsGameCompleted))
	{
		return 5;
	}
	return ComputeSpireVisualPhase(LastTierOfPhase);
}

/**
 * Returns the Celestial Sky Runic Circle complexity stage (0..5) corresponding
 * to the active UFGGamePhase / victory completion state.
 */
[[nodiscard]] constexpr uint8_t ComputeSkyRunicCircleStage(
	int32_t LastTierOfPhase,
	float PhasePriority,
	bool bIsGameCompleted) noexcept
{
	if (IsSpirePhase5Unlocked(LastTierOfPhase, PhasePriority, bIsGameCompleted))
	{
		return 5;
	}
	if (LastTierOfPhase >= 9)
	{
		return 4;
	}
	if (IsSpirePhase4UnlockedForLastTier(LastTierOfPhase))
	{
		return 3;
	}
	if (IsSpirePhase3UnlockedForLastTier(LastTierOfPhase))
	{
		return 2;
	}
	if (IsSpirePhase2UnlockedForLastTier(LastTierOfPhase))
	{
		return 1;
	}
	return 0;
}

/** Returns the Spire crown emitter anchor height (cm, local Z) for each visual phase (1..5). */
[[nodiscard]] constexpr float ComputeSpireCrownHeightCm(uint8_t VisualPhase) noexcept
{
	switch (VisualPhase)
	{
	case 1:
		return 3650.0f;
	case 2:
		return 4450.0f;
	case 3:
		return 6850.0f;
	case 4:
		return 9000.0f;
	default:
		return (VisualPhase >= 5) ? 15600.0f : 3650.0f;
	}
}

// Tier 3-4 Brass & Alternate Recipe Balance specs
inline constexpr int32_t kTier3BrassTubingBrassInput = 3;
inline constexpr int32_t kTier3BrassTubingOutput = 2;
inline constexpr float kTier3BrassTubingCycleSeconds = 6.0f; // 30 Brass Ingots -> 20 Brass Tubing/min
inline constexpr int32_t kRefinedBrassCopperIngotInput = 2;
inline constexpr int32_t kRefinedBrassCoalInput = 2;
inline constexpr int32_t kRefinedBrassOutput = 3;
inline constexpr float kRefinedBrassCycleSeconds = 3.0f; // 40 Copper Bar + 40 Coal -> 60 Brass Ingot/min
inline constexpr int32_t kMoldedBrassTubingBrassInput = 5;
inline constexpr int32_t kMoldedBrassTubingStoneInput = 3;
inline constexpr int32_t kMoldedBrassTubingOutput = 5;
inline constexpr float kMoldedBrassTubingCycleSeconds = 6.0f; // 50 Brass + 30 Cut Stone -> 50 Brass Tubing/min
inline constexpr int32_t kAltMasterKilnWoodInput = 2;
inline constexpr int32_t kAltMasterKilnCoalOutput = 8;
inline constexpr float kAltMasterKilnCycleSeconds = 4.0f; // 30 Timber Logs -> 120 Anthracite Coal/min (4:1)
inline constexpr int32_t kAltPeatCoalBiomassInput = 10;
inline constexpr int32_t kAltPeatCoalOutput = 6;
inline constexpr float kAltPeatCoalCycleSeconds = 8.0f; // 75 Mulched Biomass -> 45 Coal/min (3:1 per log)
inline constexpr int32_t kAltQuartzCogitatorCopperSheetInput = 10;
inline constexpr int32_t kAltQuartzCogitatorSilicaInput = 10;
inline constexpr int32_t kAltQuartzCogitatorOutput = 4;
inline constexpr float kAltQuartzCogitatorCycleSeconds = 24.0f; // 25 Copper Sheet + 25 Silica -> 10/min

// Tier 4 High Clockwork & Conjured Timber Planks specs
inline constexpr int32_t kTier4BeltMk3Speed = 270;
inline constexpr int32_t kConjuredTimberStoneInput = 2;
inline constexpr int32_t kConjuredTimberWireInput = 2;
inline constexpr int32_t kConjuredTimberPlanksOutput = 8;
inline constexpr float kConjuredTimberCycleSeconds = 4.0f; // 120 Timber Planks/min in Cobble & Gear Mason
inline constexpr int32_t kClockworkCogitatorWireInput = 3;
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
inline constexpr float kTier6SuperheatedSteamEnergyMJPerLiter = 0.25f; // 250 MJ/m^3 (hybrid T6/T7 working steam)
inline constexpr float kTier6MithrilTurbineOutputMW = 400.0f;          // 96 m^3/min Superheated Steam (240 at 250%)
inline constexpr float kTier6BoilerMk2CoalCycleSeconds = 6.0f;
inline constexpr int32_t kTier6BoilerMk2CoalInput = 7;                 // 70/min * 300 MJ = 21,000 MJ/min (+14.3% / 8/7x)
inline constexpr int32_t kTier6BoilerMk2CoalWaterLiters = 24000;       // 240 m^3/min (600 at 250%)
inline constexpr int32_t kTier6BoilerMk2CoalSteamLiters = 9600;        // 96 m^3/min (24,000 MJ/min = 400 MW; 480 at 250%+sloop)
inline constexpr float kTier6BoilerMk2CinderCycleSeconds = 7.2f;
inline constexpr int32_t kTier6BoilerMk2CinderInput = 14;              // 116.67/min * 180 MJ = 21,000 MJ/min
inline constexpr int32_t kTier6BoilerMk2CinderWaterLiters = 28800;     // 240 m^3/min
inline constexpr int32_t kTier6BoilerMk2CinderSteamLiters = 11520;     // 96 m^3/min
inline constexpr float kTier6BoilerMk2CompactedCycleSeconds = 9.0f;
inline constexpr int32_t kTier6BoilerMk2CompactedInput = 5;            // 33.33/min * 630 MJ = 21,000 MJ/min
inline constexpr int32_t kTier6BoilerMk2CompactedWaterLiters = 36000;  // 240 m^3/min
inline constexpr int32_t kTier6BoilerMk2CompactedSteamLiters = 14400;  // 96 m^3/min
inline constexpr int32_t kPhase3SpirePart3Goal = 2500; // Astral Astrolabe
inline constexpr int32_t kPhase3SpirePart4Goal = 500;  // Clockwork Drive Engine
inline constexpr int32_t kPhase3SpirePart5Goal = 100;  // Celestial Gyroscope

// Tier 7 & 8 High Arcane, Arcane Steam Power, Mana Reactor & Phase 4 Spire specs
inline constexpr int32_t kTier7BeltMk5Speed = 780;
inline constexpr float kTier7AstralDynamoOutputMW = 500.0f;            // 120 m^3/min Superheated Steam (300 at 250%)
inline constexpr float kTier7BoilerMk3CoalCycleSeconds = 3.0f;
inline constexpr int32_t kTier7BoilerMk3CoalInput = 4;                 // 80/min * 300 MJ = 24,000 MJ/min (+25.0% / 5/4x)
inline constexpr int32_t kTier7BoilerMk3CoalWaterLiters = 12000;       // 240 m^3/min (600 at 250%)
inline constexpr int32_t kTier7BoilerMk3CoalSteamLiters = 6000;        // 120 m^3/min (30,000 MJ/min = 500 MW; 600 at 250%+sloop)
inline constexpr float kTier7BoilerMk3CinderCycleSeconds = 1.8f;
inline constexpr int32_t kTier7BoilerMk3CinderInput = 4;               // 133.33/min * 180 MJ = 24,000 MJ/min
inline constexpr int32_t kTier7BoilerMk3CinderWaterLiters = 7200;      // 240 m^3/min
inline constexpr int32_t kTier7BoilerMk3CinderSteamLiters = 3600;      // 120 m^3/min
inline constexpr float kTier7BoilerMk3CompactedCycleSeconds = 3.15f;
inline constexpr int32_t kTier7BoilerMk3CompactedInput = 2;            // 38.095/min * 630 MJ = 24,000 MJ/min
inline constexpr int32_t kTier7BoilerMk3CompactedWaterLiters = 12600;  // 240 m^3/min
inline constexpr int32_t kTier7BoilerMk3CompactedSteamLiters = 6300;   // 120 m^3/min
inline constexpr float kTier7BoilerMk3LeyCellCycleSeconds = 15.0f;
inline constexpr int32_t kTier7BoilerMk3LeyCellInput = 1;              // 4/min * 6,000 MJ = 24,000 MJ/min
inline constexpr int32_t kTier7BoilerMk3LeyCellWaterLiters = 48000;    // 192 m^3/min (-20% closed-loop water)
inline constexpr int32_t kTier7BoilerMk3LeyCellSteamLiters = 30000;    // 120 m^3/min (600 at 250%+sloop)
inline constexpr float kTier8ReactorOutputMW = 2500.0f;
inline constexpr int32_t kPhase4SpirePart6Goal = 500;  // Aether-Flux Core (Part 6)
inline constexpr int32_t kPhase4SpirePart7Goal = 4000; // Astral Chronometer Core (Part 7)
inline constexpr int32_t kPhase4SpirePart8Goal = 1000; // Starfire Propulsion Engine (Part 8)
inline constexpr int32_t kPhase4SpirePart9Goal = 1000; // Condensed Star-Core (Part 9)

// Steam Expansion (Save-Safe, Additive: Tiers 4–7)
inline constexpr float   kCondensateEnergyMJPerLiter          = 0.0f;

// Tier 4 Steam Superheater (0 MW dead-start, exact 1.00x fuel conservation: 150 HP + 3,000 MJ/min -> 72 SH = 300 MW)
inline constexpr float   kSuperheaterPowerMW                  = 0.0f;
inline constexpr float   kSuperheaterCoalCycleSeconds         = 6.0f;
inline constexpr int32_t kSuperheaterCoalInput                = 1;     // 10/min * 300 MJ = 3,000 MJ/min
inline constexpr int32_t kSuperheaterCoalHPSteamLiters        = 15000; // 150 m^3/min
inline constexpr int32_t kSuperheaterCoalSHSteamLiters        = 7200;  // 72 m^3/min
inline constexpr float   kSuperheaterCinderCycleSeconds       = 3.6f;
inline constexpr int32_t kSuperheaterCinderInput              = 1;     // 16.6667/min * 180 MJ = 3,000 MJ/min
inline constexpr int32_t kSuperheaterCinderHPSteamLiters      = 9000;  // 150 m^3/min
inline constexpr int32_t kSuperheaterCinderSHSteamLiters      = 4320;  // 72 m^3/min
inline constexpr float   kSuperheaterCompactedCycleSeconds    = 12.6f;
inline constexpr int32_t kSuperheaterCompactedInput           = 1;     // 4.7619/min * 630 MJ = 3,000 MJ/min
inline constexpr int32_t kSuperheaterCompactedHPSteamLiters   = 31500; // 150 m^3/min
inline constexpr int32_t kSuperheaterCompactedSHSteamLiters   = 15120; // 72 m^3/min

// Tier 4 Desuperheater Valve (0 MW, 1:2.5 pressure step-down: 48 SH -> 120 HP; 600 HP at 250% OC + 200% Sloop)
inline constexpr float   kDesuperheaterPowerMW                = 0.0f;
inline constexpr float   kDesuperheaterCycleSeconds           = 5.0f;
inline constexpr int32_t kDesuperheaterSHSteamLiters          = 4000;  // 48 m^3/min (120 at 250%)
inline constexpr int32_t kDesuperheaterHPSteamLiters          = 10000; // 120 m^3/min (300 at 250%, 600 at 250%+sloop)

// Tier 5 Aether-Fired Boiler (0 MW dead-start, Water-only: 180 Water + 250 MW liquid fuel -> 69 SH = 287.5 MW, +15%)
inline constexpr float   kAetherBoilerPowerMW                 = 0.0f;
inline constexpr float   kAetherBoilerSpiritsCycleSeconds     = 6.0f;
inline constexpr int32_t kAetherBoilerSpiritsWaterLiters      = 18000; // 180 m^3/min
inline constexpr int32_t kAetherBoilerSpiritsFuelLiters       = 2000;  // 20 m^3/min
inline constexpr int32_t kAetherBoilerSpiritsSHSteamLiters    = 6900;  // 69 m^3/min
inline constexpr float   kAetherBoilerVerdantCycleSeconds     = 6.0f;
inline constexpr int32_t kAetherBoilerVerdantWaterLiters      = 18000; // 180 m^3/min
inline constexpr int32_t kAetherBoilerVerdantFuelLiters       = 2000;  // 20 m^3/min
inline constexpr int32_t kAetherBoilerVerdantSHSteamLiters    = 6900;  // 69 m^3/min
inline constexpr float   kAetherBoilerTurbofuelCycleSeconds   = 8.0f;
inline constexpr int32_t kAetherBoilerTurbofuelWaterLiters    = 24000; // 180 m^3/min
inline constexpr int32_t kAetherBoilerTurbofuelFuelLiters     = 1000;  // 7.5 m^3/min
inline constexpr int32_t kAetherBoilerTurbofuelSHSteamLiters  = 9200;  // 69 m^3/min

// Tier 6/7 Condensing Steam Turbines & Condensing Cooling Tower (single-port <= 600 m^3/min at 250% OC + Sloop)
inline constexpr float   kCondensingMithrilCondensateM3PerMin = 192.0f; // 80% of 240 m^3/min Mithril Boiler water (480 at 250%)
inline constexpr float   kCondensingMithrilLitersPerMWs       = 8.0f;   // 192,000 L/min / 24,000 MWs/min
inline constexpr float   kCondensingAstralCondensateM3PerMin  = 192.0f; // 80% of 240 m^3/min Arcane Boiler solid water; 100% of 192 Ley-Cell water (480 at 250%)
inline constexpr float   kCondensingAstralLitersPerMWs        = 6.4f;   // 192,000 L/min / 30,000 MWs/min
inline constexpr float   kCoolingTowerPowerMW                 = 4.0f;   // 0.4x scale (same 1/30 MW per m^3/min)
inline constexpr float   kCoolingTowerCycleSeconds            = 5.0f;
inline constexpr int32_t kCoolingTowerCondensateLiters        = 10000;  // 120 m^3/min (300 at 250%)
inline constexpr int32_t kCoolingTowerWaterLiters             = 10000;  // 120 m^3/min (300 at 250%, 600 at 250%+sloop)

inline constexpr int32_t kSteamBalanceVersionSinglePort600    = 2;

[[nodiscard]] constexpr float ComputeMaxManufacturerInputM3PerMin(float BaseM3PerMin) noexcept
{
	return BaseM3PerMin * 2.5f;
}

[[nodiscard]] constexpr float ComputeMaxManufacturerSloopedOutputM3PerMin(float BaseM3PerMin) noexcept
{
	return BaseM3PerMin * 5.0f;
}

[[nodiscard]] constexpr float ComputeMaxGeneratorFlowM3PerMin(float BaseM3PerMin) noexcept
{
	return BaseM3PerMin * 2.5f;
}

[[nodiscard]] constexpr bool ShouldEmitSteamRebalanceMigrationWarning(
	int32_t SavedSteamBalanceVersion,
	int32_t AffectedBuildingCount) noexcept
{
	return SavedSteamBalanceVersion < kSteamBalanceVersionSinglePort600 && AffectedBuildingCount > 0;
}

inline constexpr float ComputeCondensateFillRatio(int32_t StoredLiters, int32_t CapacityLiters) noexcept
{
	if (CapacityLiters <= 0 || StoredLiters <= 0)
	{
		return 0.0f;
	}
	const float Ratio = static_cast<float>(StoredLiters) / static_cast<float>(CapacityLiters);
	return Ratio > 1.0f ? 1.0f : Ratio;
}

inline constexpr bool IsCondensateBufferStalled(int32_t StoredLiters, int32_t StallThresholdLiters) noexcept
{
	return StallThresholdLiters > 0 && StoredLiters >= StallThresholdLiters;
}

inline constexpr float ComputeCondensateTargetFlowM3PerMin(float TargetMW, float LitersPerMWs) noexcept
{
	if (TargetMW <= 0.0f || LitersPerMWs <= 0.0f)
	{
		return 0.0f;
	}
	return TargetMW * LitersPerMWs * (60.0f / 1000.0f);
}

inline constexpr float ComputeCondensateThresholdRatio(int32_t StallThresholdLiters, int32_t CapacityLiters) noexcept
{
	return ComputeCondensateFillRatio(StallThresholdLiters, CapacityLiters);
}

enum class ECoolingTowerPowerStatus : uint8_t
{
	NoPowerError = 0,
	StandbyPaused = 1,
	PoweredCooling = 2,
};

[[nodiscard]] constexpr ECoolingTowerPowerStatus ClassifyCoolingTowerPowerStatus(
	bool bIsPowered,
	bool bIsProductionPaused) noexcept
{
	if (!bIsPowered)
	{
		return ECoolingTowerPowerStatus::NoPowerError;
	}
	return bIsProductionPaused
		? ECoolingTowerPowerStatus::StandbyPaused
		: ECoolingTowerPowerStatus::PoweredCooling;
}

[[nodiscard]] constexpr bool ShouldShowCoolingTowerNoPowerBanner(
	bool bIsCoolingTower,
	bool bIsPowered) noexcept
{
	return bIsCoolingTower && !bIsPowered;
}

// Steam Crafting & Hard Drive Alternate Balance specs (Tiers 5–8)
// S1: Steam-Forged Boiler Plate (T5 Alembic, 6s: 5 Brass + 3,000 L HP Steam -> 5 Boiler Plate = 50/min; 3/boiler)
inline constexpr float   kSteamBoilerPlateCycleSeconds      = 6.0f;
inline constexpr int32_t kSteamBoilerPlateBrassInput        = 5;
inline constexpr int32_t kSteamBoilerPlateSteamLiters       = 3000;
inline constexpr int32_t kSteamBoilerPlateOutput            = 5;

// S2: Superheated Extruded Brass Tubing (T6 Alembic, 4s: 4 Brass + 1,600 L SH Steam -> 4 Brass Tubing = 60/min; 6/Mk2 boiler)
inline constexpr float   kSuperSteamTubingCycleSeconds      = 4.0f;
inline constexpr int32_t kSuperSteamTubingBrassInput        = 4;
inline constexpr int32_t kSuperSteamTubingSteamLiters       = 1600;
inline constexpr int32_t kSuperSteamTubingOutput            = 4;

// S3: Superheated Vitriol Synthesis (T7 Alembic, 4s: 4 Sulfur + 2,400 L SH Steam -> 5,000 L Vitriol = 75 m^3/min; 4/Mk2 boiler)
inline constexpr float   kSuperSteamVitriolCycleSeconds     = 4.0f;
inline constexpr int32_t kSuperSteamVitriolSulfurInput      = 4;
inline constexpr int32_t kSuperSteamVitriolSteamLiters      = 2400;
inline constexpr int32_t kSuperSteamVitriolOutputLiters     = 5000;

// U1: Alternate: Steamed Copper Sheet upgrade (T5 Alembic, 6s: 3 Copper Ingot + 2,250 L HP Steam -> 3 Copper Sheet = 30/min; 4/boiler)
inline constexpr float   kAltSteamedCopperSheetCycleSeconds = 6.0f;
inline constexpr int32_t kAltSteamedCopperSheetCopperInput  = 3;
inline constexpr int32_t kAltSteamedCopperSheetSteamLiters  = 2250;
inline constexpr int32_t kAltSteamedCopperSheetOutput       = 3;

// A1: Alternate: Steam-Cured Elastic Resin (T5 Alembic, 6s: 4 PolymerResin + 3,000 L HP Steam -> 3 Rubber = 30/min; 3/boiler)
inline constexpr float   kAltSteamRubberCycleSeconds        = 6.0f;
inline constexpr int32_t kAltSteamRubberResinInput          = 4;
inline constexpr int32_t kAltSteamRubberSteamLiters         = 3000;
inline constexpr int32_t kAltSteamRubberOutput              = 3;

// A2: Alternate: Steam-Pressed Steel Girders (T5 Alembic, 6s: 9 SteelIngot + 3,000 L HP Steam -> 3 SteelPlate = 30/min; 3/boiler)
inline constexpr float   kAltSteamSteelGirdersCycleSeconds  = 6.0f;
inline constexpr int32_t kAltSteamSteelGirdersIngotInput    = 9;
inline constexpr int32_t kAltSteamSteelGirdersSteamLiters   = 3000;
inline constexpr int32_t kAltSteamSteelGirdersOutput        = 3;

// A3: Alternate: Superheated Steam-Blast Steel (T6 Alembic, 4s: 6 OreIron + 3,200 L SH Steam -> 6 SteelIngot = 90/min; 3/Mk2 boiler)
inline constexpr float   kAltSuperSteamSteelCycleSeconds    = 4.0f;
inline constexpr int32_t kAltSuperSteamSteelIronInput       = 6;
inline constexpr int32_t kAltSuperSteamSteelSteamLiters     = 3200;
inline constexpr int32_t kAltSuperSteamSteelOutput          = 6;

// A4: Alternate: Hydrothermal Quartz Crystal (T6 Alembic, 4s: 5 RawQuartz + 2,400 L SH Steam -> 4 QuartzCrystal = 60/min; 4/Mk2 boiler)
inline constexpr float   kAltHydrothermalQuartzCycleSeconds = 4.0f;
inline constexpr int32_t kAltHydrothermalQuartzOreInput     = 5;
inline constexpr int32_t kAltHydrothermalQuartzSteamLiters  = 2400;
inline constexpr int32_t kAltHydrothermalQuartzOutput       = 4;

// A5: Alternate: Autoclaved Sky-Silver Slurry (T7 Alembic, 4s: 12 Bauxite + 4,800 L SH Steam -> 16,000 L Alumina = 240 m^3/min; 2/Mk2 boiler)
inline constexpr float   kAltAutoclavedSlurryCycleSeconds   = 4.0f;
inline constexpr int32_t kAltAutoclavedSlurryBauxiteInput   = 12;
inline constexpr int32_t kAltAutoclavedSlurrySteamLiters    = 4800;
inline constexpr int32_t kAltAutoclavedSlurryOutputLiters   = 16000;

// A6: Alternate: Steam-Cracked Aether Spirits (T7 Calcinator, 6s: 5,000 L HOR + 3,600 L SH Steam -> 12,000 L LiquidFuel = 120 m^3/min; 4/Mk2 boiler)
inline constexpr float   kAltSteamSpiritsCycleSeconds       = 6.0f;
inline constexpr int32_t kAltSteamSpiritsHorLiters          = 5000;
inline constexpr int32_t kAltSteamSpiritsSteamLiters        = 3600;
inline constexpr int32_t kAltSteamSpiritsOutputLiters       = 12000;

// A7: Alternate: Steam-Catalyzed Aqua Regia (T8 Calcinator, 4s: 1 IronPlate + 8,000 L Nitrogen + 2,400 L SH Steam -> 3,000 L NitricAcid = 45 m^3/min; 4/Mk2 boiler)
inline constexpr float   kAltSteamAquaRegiaCycleSeconds     = 4.0f;
inline constexpr int32_t kAltSteamAquaRegiaIronPlateInput   = 1;
inline constexpr int32_t kAltSteamAquaRegiaNitrogenLiters   = 8000;
inline constexpr int32_t kAltSteamAquaRegiaSteamLiters      = 2400;
inline constexpr int32_t kAltSteamAquaRegiaOutputLiters     = 3000;

// Tier 9 Superheated Steam & Alternate Balance specs
// S4: Steam-Tempered Philosopher's Stone (Calcinator): 1 Assembly Dir. System + 72 Trigon + 24 m3 Steam / 80s -> 4 Philosopher's Stone (3.0/min, 18 m3/min)
inline constexpr float   kSteamPhilosophersStoneCycleSeconds   = 80.0f;
inline constexpr int32_t kSteamPhilosophersStonePart7Input     = 1;
inline constexpr int32_t kSteamPhilosophersStoneTrigonInput    = 72;
inline constexpr int32_t kSteamPhilosophersStoneSteamLiters    = 24000;
inline constexpr int32_t kSteamPhilosophersStoneOutput         = 4;

// S5: Hydrothermal Arcane Diamonds (Calcinator): 18 Coal + 6 Silica + 6 m3 Steam / 6s -> 2 Arcane Diamonds (20/min, 60 m3/min, non-fuel -> 0 loop)
inline constexpr float   kSteamArcaneDiamondsCycleSeconds      = 6.0f;
inline constexpr int32_t kSteamArcaneDiamondsCoalInput         = 18;
inline constexpr int32_t kSteamArcaneDiamondsSilicaInput       = 6;
inline constexpr int32_t kSteamArcaneDiamondsSteamLiters       = 6000;
inline constexpr int32_t kSteamArcaneDiamondsOutput            = 2;

// A8: Alternate: Steam-Sintered Astral Lattice (Alembic): 1 Astral Ingot + 2.4 m3 Steam / 4s -> 4 Astral Sigil Lattice (60/min, 36 m3/min)
inline constexpr float   kAltSteamAstralLatticeCycleSeconds    = 4.0f;
inline constexpr int32_t kAltSteamAstralLatticeIngotInput      = 1;
inline constexpr int32_t kAltSteamAstralLatticeSteamLiters     = 2400;
inline constexpr int32_t kAltSteamAstralLatticeOutput          = 4;

// A9: Alternate: Steam-Annealed Chrono-Shard (Calcinator): 3 Arcane Diamonds + 2 Quartz Crystal + 7.2 m3 Steam / 12s -> 2 Chrono-Shards (10/min, 36 m3/min)
inline constexpr float   kAltSteamChronoShardCycleSeconds      = 12.0f;
inline constexpr int32_t kAltSteamChronoShardDiamondInput      = 3;
inline constexpr int32_t kAltSteamChronoShardQuartzInput       = 2;
inline constexpr int32_t kAltSteamChronoShardSteamLiters       = 7200;
inline constexpr int32_t kAltSteamChronoShardOutput            = 2;

// A10: Alternate: Steam-Cast Singularity Vessel (Calcinator): 1 Part_9 + 18 DarkMatter + 18 m3 Steam + 15 m3 NitricAcid / 30s -> 10 Singularity Vessels (20/min, 36 m3/min)
inline constexpr float   kAltSteamSingularityVesselCycleSeconds  = 30.0f;
inline constexpr int32_t kAltSteamSingularityVesselPart9Input    = 1;
inline constexpr int32_t kAltSteamSingularityVesselDarkMatterIn  = 18;
inline constexpr int32_t kAltSteamSingularityVesselSteamLiters   = 18000;
inline constexpr int32_t kAltSteamSingularityVesselAcidLiters    = 15000;
inline constexpr int32_t kAltSteamSingularityVesselOutput        = 10;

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

[[nodiscard]] constexpr char ToAsciiLower(char Ch) noexcept
{
	return (Ch >= 'A' && Ch <= 'Z') ? static_cast<char>(Ch - 'A' + 'a') : Ch;
}

[[nodiscard]] constexpr bool EqualsIgnoreCaseAscii(std::string_view A, std::string_view B) noexcept
{
	if (A.size() != B.size())
	{
		return false;
	}
	for (size_t i = 0; i < A.size(); ++i)
	{
		if (ToAsciiLower(A[i]) != ToAsciiLower(B[i]))
		{
			return false;
		}
	}
	return true;
}

/** Returns true when opt-in vanilla names are enabled and the vanilla name differs from the fantasy name. */
[[nodiscard]] constexpr bool ShouldAppendVanillaTooltipLabel(
	std::string_view FantasyName,
	std::string_view VanillaName,
	bool bShowVanillaNames) noexcept
{
	return bShowVanillaNames && !VanillaName.empty() && !EqualsIgnoreCaseAscii(FantasyName, VanillaName);
}

/** Formats a base item or building description with an optional 'Vanilla: <Name>' suffix. */
[[nodiscard]] inline std::string FormatTooltipDescription(
	std::string_view BaseDescription,
	std::string_view FantasyName,
	std::string_view VanillaName,
	bool bShowVanillaNames)
{
	if (!ShouldAppendVanillaTooltipLabel(FantasyName, VanillaName, bShowVanillaNames))
	{
		return std::string(BaseDescription);
	}
	std::string Result;
	if (BaseDescription.empty())
	{
		Result.reserve(9 + VanillaName.size());
		Result.append("Vanilla: ");
	}
	else
	{
		Result.reserve(BaseDescription.size() + 11 + VanillaName.size());
		Result.append(BaseDescription);
		Result.append("\n\nVanilla: ");
	}
	Result.append(VanillaName);
	return Result;
}

[[nodiscard]] constexpr float Clamp01(float Value) noexcept
{
	return (Value < 0.0f) ? 0.0f : ((Value > 1.0f) ? 1.0f : Value);
}

[[nodiscard]] constexpr float LerpFloat(float A, float B, float Alpha) noexcept
{
	return A + (B - A) * Alpha;
}

[[nodiscard]] constexpr float SmoothStep01(float Value) noexcept
{
	const float U = Clamp01(Value);
	return U * U * (3.0f - 2.0f * U);
}

/**
 * Pure-C++20 state snapshot for the 125-second Phase 5 Grand Ascension sky finale,
 * synchronized to Master Aldric's 112.35s VO_MSG_OutroSequence countdown.
 */
struct FFantisFinaleVisualState
{
	uint8_t ActIndex = 1;
	uint8_t ActiveSkyStage = 4;
	float BeamIntensity = 0.0f;
	float BeamWidthMul = 1.0f;
	float RingSpinMul = 1.0f;
	float CrownDescendAlpha = 0.0f;
	float CountdownCompression = 0.0f;
	float PortalOpenAlpha = 0.0f;
	float SupernovaBurstAlpha = 0.0f;
	bool bComplete = false;
};

[[nodiscard]] constexpr FFantisFinaleVisualState EvaluatePhase5FinaleTimeline(float ElapsedSec) noexcept
{
	const float T = (ElapsedSec < 0.0f) ? 0.0f : ElapsedSec;
	FFantisFinaleVisualState State{};
	State.bComplete = (T >= 125.0f);

	if (T < 26.0f)
	{
		State.ActIndex = 1;
	}
	else if (T < 56.0f)
	{
		State.ActIndex = 2;
	}
	else if (T < 85.0f)
	{
		State.ActIndex = 3;
	}
	else if (T < 109.0f)
	{
		State.ActIndex = 4;
	}
	else
	{
		State.ActIndex = 5;
	}

	State.ActiveSkyStage = (T >= 56.0f) ? 5 : 4;

	if (T >= 72.0f)
	{
		State.CrownDescendAlpha = 1.0f;
	}
	else if (T >= 56.0f)
	{
		State.CrownDescendAlpha = SmoothStep01((T - 56.0f) / 16.0f);
	}

	if (T >= 100.0f && T < 109.0f)
	{
		State.CountdownCompression = SmoothStep01((T - 100.0f) / 9.0f);
	}

	if (T >= 113.5f)
	{
		State.PortalOpenAlpha = 1.0f;
	}
	else if (T >= 108.8f)
	{
		const float U = Clamp01((T - 108.8f) / 4.7f);
		const float Inv = 1.0f - U;
		State.PortalOpenAlpha = 1.0f - Inv * Inv * Inv;
	}

	if (T >= 108.8f && T < 110.2f)
	{
		State.SupernovaBurstAlpha = SmoothStep01((T - 108.8f) / 1.4f);
	}
	else if (T >= 110.2f && T < 120.0f)
	{
		State.SupernovaBurstAlpha = 1.0f - SmoothStep01((T - 110.2f) / 9.8f);
	}

	if (T < 2.0f)
	{
		State.BeamIntensity = SmoothStep01(T / 2.0f) * 0.78f;
	}
	else if (T < 85.0f)
	{
		State.BeamIntensity = LerpFloat(0.78f, 0.95f, (T - 2.0f) / 83.0f);
	}
	else if (T < 109.0f)
	{
		State.BeamIntensity = LerpFloat(0.95f, 1.05f, (T - 85.0f) / 24.0f);
	}
	else if (T < 111.0f)
	{
		State.BeamIntensity = LerpFloat(1.05f, 1.40f, SmoothStep01((T - 109.0f) / 2.0f));
	}
	else if (T < 118.0f)
	{
		State.BeamIntensity = LerpFloat(1.40f, 1.15f, (T - 111.0f) / 7.0f);
	}
	else if (T < 125.0f)
	{
		State.BeamIntensity = 1.15f * (1.0f - SmoothStep01((T - 118.0f) / 7.0f));
	}
	else
	{
		State.BeamIntensity = 0.0f;
	}

	if (T < 26.0f)
	{
		State.BeamWidthMul = LerpFloat(0.75f, 0.95f, SmoothStep01(T / 4.0f));
	}
	else if (T < 56.0f)
	{
		State.BeamWidthMul = LerpFloat(0.95f, 1.25f, SmoothStep01((T - 26.0f) / 8.0f));
	}
	else if (T < 85.0f)
	{
		State.BeamWidthMul = LerpFloat(1.25f, 1.55f, SmoothStep01((T - 56.0f) / 8.0f));
	}
	else if (T < 109.0f)
	{
		State.BeamWidthMul = LerpFloat(1.55f, 2.65f, SmoothStep01((T - 85.0f) / 24.0f));
	}
	else if (T < 114.0f)
	{
		State.BeamWidthMul = LerpFloat(2.65f, 3.00f, SmoothStep01((T - 109.0f) / 2.0f));
	}
	else if (T < 125.0f)
	{
		State.BeamWidthMul = LerpFloat(3.00f, 0.20f, SmoothStep01((T - 114.0f) / 11.0f));
	}
	else
	{
		State.BeamWidthMul = 0.20f;
	}

	if (T < 26.0f)
	{
		State.RingSpinMul = 1.4f;
	}
	else if (T < 56.0f)
	{
		State.RingSpinMul = LerpFloat(1.4f, 2.2f, SmoothStep01((T - 26.0f) / 6.0f));
	}
	else if (T < 85.0f)
	{
		State.RingSpinMul = LerpFloat(2.2f, 3.0f, SmoothStep01((T - 56.0f) / 6.0f));
	}
	else if (T < 109.0f)
	{
		State.RingSpinMul = LerpFloat(3.0f, 4.8f, SmoothStep01((T - 85.0f) / 24.0f));
	}
	else if (T < 120.0f)
	{
		State.RingSpinMul = LerpFloat(4.8f, 1.35f, SmoothStep01((T - 109.0f) / 11.0f));
	}
	else
	{
		State.RingSpinMul = 1.35f;
	}

	return State;
}

[[nodiscard]] constexpr bool ShouldShowPermanentSkyPortal(
	bool bIsGameCompleted,
	int32_t ForcedStageOverride) noexcept
{
	return bIsGameCompleted || ForcedStageOverride >= 5;
}

/**
 * Exact VO-synchronized cue anchors for the post-launch Eldritch Emergence epilogue
 * (derived from assets/audio/ada_vo/eldritch_outro_timings.json).
 */
struct FFantisEldritchEpilogueTimings
{
	float CorruptStartSec = 11.73f;
	float EmergeStartSec = 15.97f;
	float ProclaimStartSec = 30.96f;
	float SpireLoomStartSec = 55.00f;
	float DepartStartSec = 70.98f;
	float DepartEndSec = 91.00f;
};

enum class EFFEldritchEpiloguePhase : uint8_t
{
	Hidden = 0,
	PortalCorrupting = 1,
	Emerging = 2,
	Proclaiming = 3,
	Departing = 4,
	PatrolHandoff = 5,
};

struct FFantisEldritchEpilogueState
{
	EFFEldritchEpiloguePhase Phase = EFFEldritchEpiloguePhase::Hidden;
	float PortalCrimsonAlpha = 0.0f;
	float RiftTearAlpha = 0.0f;
	float SkyMoodAlpha = 0.0f;
	float EmergeProgress = 0.0f;
	float DescentProgress = 0.0f;
	float DepartProgress = 0.0f;
	float EmissiveBoost = 1.0f;
	bool bCreatureVisible = false;
	bool bComplete = false;
};

[[nodiscard]] constexpr FFantisEldritchEpilogueState EvaluateEldritchEpilogueTimeline(
	float ElapsedSec,
	const FFantisEldritchEpilogueTimings& Timings = {}) noexcept
{
	const float T = (ElapsedSec < 0.0f) ? 0.0f : ElapsedSec;
	FFantisEldritchEpilogueState State{};
	State.bComplete = (T >= Timings.DepartEndSec);

	if (T < Timings.CorruptStartSec)
	{
		State.Phase = EFFEldritchEpiloguePhase::Hidden;
		return State;
	}

	if (T < Timings.EmergeStartSec)
	{
		State.Phase = EFFEldritchEpiloguePhase::PortalCorrupting;
		const float Span = (Timings.EmergeStartSec > Timings.CorruptStartSec + 0.1f)
			? (Timings.EmergeStartSec - Timings.CorruptStartSec)
			: 4.0f;
		const float U = SmoothStep01((T - Timings.CorruptStartSec) / Span);
		State.PortalCrimsonAlpha = U;
		State.RiftTearAlpha = SmoothStep01(U);
		State.SkyMoodAlpha = 0.35f * U;
		State.EmissiveBoost = LerpFloat(1.0f, 1.35f, U);
		return State;
	}

	State.bCreatureVisible = true;

	if (T < Timings.ProclaimStartSec)
	{
		State.Phase = EFFEldritchEpiloguePhase::Emerging;
		const float Span = (Timings.ProclaimStartSec > Timings.EmergeStartSec + 0.1f)
			? (Timings.ProclaimStartSec - Timings.EmergeStartSec)
			: 14.0f;
		const float U = SmoothStep01((T - Timings.EmergeStartSec) / Span);
		State.EmergeProgress = U;
		State.DescentProgress = 0.0f;
		State.PortalCrimsonAlpha = 1.0f;
		State.RiftTearAlpha = 1.0f;
		State.SkyMoodAlpha = LerpFloat(0.35f, 0.85f, U);
		State.EmissiveBoost = LerpFloat(1.35f, 2.0f, U);
		return State;
	}

	State.EmergeProgress = 1.0f;

	if (T < Timings.DepartStartSec)
	{
		State.Phase = EFFEldritchEpiloguePhase::Proclaiming;
		const float Span = (Timings.DepartStartSec > Timings.ProclaimStartSec + 0.1f)
			? (Timings.DepartStartSec - Timings.ProclaimStartSec)
			: 35.0f;
		const float U = Clamp01((T - Timings.ProclaimStartSec) / Span);
		const float DescentSpan = (Timings.SpireLoomStartSec > Timings.ProclaimStartSec + 1.0f)
			? (Timings.SpireLoomStartSec - Timings.ProclaimStartSec)
			: 24.0f;
		State.DescentProgress = SmoothStep01(Clamp01((T - Timings.ProclaimStartSec) / DescentSpan));
		constexpr float kRiftSealStartSec = 46.0f;
		if (T <= kRiftSealStartSec)
		{
			State.RiftTearAlpha = 1.0f;
		}
		else
		{
			const float SealSpan = (Timings.DepartStartSec > kRiftSealStartSec + 1.0f)
				? (Timings.DepartStartSec - kRiftSealStartSec)
				: 20.0f;
			State.RiftTearAlpha = 1.0f - SmoothStep01(Clamp01((T - kRiftSealStartSec) / SealSpan));
		}
		State.PortalCrimsonAlpha = 1.0f;
		State.SkyMoodAlpha = LerpFloat(0.85f, 1.0f, SmoothStep01(U * 2.0f));
		State.EmissiveBoost = LerpFloat(2.0f, 2.35f, SmoothStep01(U));
		return State;
	}

	State.DescentProgress = 1.0f;

	if (T < Timings.DepartEndSec)
	{
		State.Phase = EFFEldritchEpiloguePhase::Departing;
		const float Span = (Timings.DepartEndSec > Timings.DepartStartSec + 0.1f)
			? (Timings.DepartEndSec - Timings.DepartStartSec)
			: 20.0f;
		const float U = SmoothStep01((T - Timings.DepartStartSec) / Span);
		State.DepartProgress = U;
		State.RiftTearAlpha = 0.0f;
		State.PortalCrimsonAlpha = LerpFloat(1.0f, 0.12f, U);
		State.SkyMoodAlpha = 1.0f - U;
		State.EmissiveBoost = LerpFloat(2.35f, 1.0f, U);
		return State;
	}

	State.Phase = EFFEldritchEpiloguePhase::PatrolHandoff;
	State.DepartProgress = 1.0f;
	State.RiftTearAlpha = 0.0f;
	State.PortalCrimsonAlpha = 0.12f;
	State.SkyMoodAlpha = 0.0f;
	State.EmissiveBoost = 1.0f;
	return State;
}

/**
 * Deterministic out-of-bounds horizon patrol pose for the Star-Eater Mantle in completed worlds.
 * Orbits strictly beyond Satisfactory's playable kill-border (~6.6-7.6 km radius from map center)
 * at 1.47-2.23 km altitude with zero network replication needed across multiplayer clients.
 */
struct FFantisEldritchPatrolPose
{
	double X = 0.0;
	double Y = 0.0;
	double Z = 185000.0;
	float YawDeg = 0.0f;
	float PitchDeg = 0.0f;
	float RollDeg = 0.0f;
};

[[nodiscard]] inline FFantisEldritchPatrolPose EvaluateEldritchHorizonPatrol(double WorldTimeSec) noexcept
{
	constexpr double kPi = 3.14159265358979323846;
	constexpr double kOrbitPeriodSec = 480.0;
	constexpr double kOmega = (2.0 * kPi) / kOrbitPeriodSec;
	constexpr double kCenterX = 50000.0;
	constexpr double kCenterY = 0.0;
	constexpr double kRx = 720000.0;
	constexpr double kRy = 660000.0;
	constexpr double kBaseZ = 185000.0;
	constexpr double kAmpZ = 38000.0;

	const double SafeTime = (WorldTimeSec >= 0.0) ? WorldTimeSec : 0.0;
	const double Theta = kOmega * SafeTime;
	const double CosT = std::cos(Theta);
	const double SinT = std::sin(Theta);
	const double Sin3T = std::sin(3.0 * Theta);
	const double Cos3T = std::cos(3.0 * Theta);

	const double RMod = 1.0 + 0.06 * Sin3T;
	const double dRMod = 0.18 * Cos3T;

	FFantisEldritchPatrolPose Pose{};
	Pose.X = kCenterX + kRx * RMod * CosT;
	Pose.Y = kCenterY + kRy * RMod * SinT;
	Pose.Z = kBaseZ + kAmpZ * std::sin(2.0 * Theta);

	const double dX = kRx * (dRMod * CosT - RMod * SinT);
	const double dY = kRy * (dRMod * SinT + RMod * CosT);
	const double dZ = kAmpZ * 2.0 * std::cos(2.0 * Theta);

	const double HorizSpeed = std::hypot(dX, dY);
	const double RadToDeg = 180.0 / kPi;
	Pose.YawDeg = static_cast<float>(std::atan2(dY, dX) * RadToDeg);
	const double RawPitchDeg = (HorizSpeed > 1.0) ? (std::atan2(dZ, HorizSpeed) * RadToDeg) : 0.0;
	Pose.PitchDeg = static_cast<float>(std::clamp(RawPitchDeg, -12.0, 12.0));
	Pose.RollDeg = static_cast<float>(12.0 + 4.0 * Cos3T);
	return Pose;
}

/// Returns true when resolved customization differs from untouched vanilla stock defaults
/// (or uses any non-default Paint Finish), preserving handcrafted visuals on unpainted buildables.
[[nodiscard]] constexpr bool IsFantisPaintActive(
	float PrimaryR,
	float PrimaryG,
	float PrimaryB,
	float SecondaryR,
	float SecondaryG,
	float SecondaryB,
	float Roughness,
	float Metallic) noexcept
{
	auto AbsDiff = [](float A, float B) constexpr noexcept -> float
	{
		return (A >= B) ? (A - B) : (B - A);
	};

	if (AbsDiff(Metallic, 0.0f) > 0.02f || AbsDiff(Roughness, 1.0f) > 0.02f)
	{
		return true;
	}

	constexpr float kEps = 0.015f;
	auto MatchesColor = [&](float R, float G, float B, float TR, float TG, float TB) constexpr noexcept -> bool
	{
		return AbsDiff(R, TR) <= kEps && AbsDiff(G, TG) <= kEps && AbsDiff(B, TB) <= kEps;
	};
	auto MatchesPair = [&](float PR, float PG, float PB, float SR, float SG, float SB) constexpr noexcept -> bool
	{
		return MatchesColor(PrimaryR, PrimaryG, PrimaryB, PR, PG, PB)
			&& MatchesColor(SecondaryR, SecondaryG, SecondaryB, SR, SG, SB);
	};

	// Untouched vanilla default swatches (BP_BuildableSubsystem.mColorSlots_Data):
	// 1. Slot 0 / Slot 27 (FICSIT Factory / Project Assembly)
	// 2. Slot 16 (FICSIT Foundation — modern)
	// 3. Slot 16 (FICSIT Foundation — legacy secondary)
	// 4. Slot 16 (FICSIT Foundation — Satisfactory 1.2 dark-grey/dark-grey)
	// 5. Slot 17 (Pipeline — Satisfactory 1.2 orange/orange)
	// 6. Slot 17 (Pipeline — legacy magenta secondary)
	// 7. Slot 18 (Concrete Structure)
	// 8. Uninitialized / FResolvedFactoryCustomizationData ctor defaults
	const bool bMatchesStockDefault =
		MatchesPair(0.952941f, 0.301961f, 0.066667f, 0.113725f, 0.133333f, 0.262745f)
		|| MatchesPair(0.109804f, 0.109804f, 0.109804f, 0.952941f, 0.301961f, 0.066667f)
		|| MatchesPair(0.109804f, 0.109804f, 0.109804f, 0.188235f, 0.188235f, 0.188235f)
		|| MatchesPair(0.109804f, 0.109804f, 0.109804f, 0.109804f, 0.109804f, 0.109804f)
		|| MatchesPair(0.952941f, 0.301961f, 0.066667f, 0.952941f, 0.301961f, 0.066667f)
		|| MatchesPair(0.952941f, 0.301961f, 0.066667f, 1.0f, 0.0f, 0.929412f)
		|| MatchesPair(1.0f, 1.0f, 1.0f, 0.952941f, 0.301961f, 0.066667f)
		|| MatchesPair(0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f)
		|| MatchesPair(1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f);

	return !bMatchesStockDefault;
}

[[nodiscard]] constexpr float ApplyPhotosensitiveFlicker(
	float AnimatedFlickerMult,
	bool bPhotosensitiveMode) noexcept
{
	return bPhotosensitiveMode ? 1.0f : AnimatedFlickerMult;
}

[[nodiscard]] constexpr float ComputePhotosensitiveLightIntensity(
	float BaseIntensity,
	float FlickerMult,
	float BurstBonus,
	float MaxSafeSteadyIntensity,
	bool bPhotosensitiveMode) noexcept
{
	if (!bPhotosensitiveMode)
	{
		return std::max(0.0f, BaseIntensity * FlickerMult + BurstBonus);
	}
	const float SafeCap = std::max(0.0f, MaxSafeSteadyIntensity);
	return std::clamp(BaseIntensity, 0.0f, SafeCap);
}

[[nodiscard]] constexpr float ComputePhotosensitiveEmissive(
	float RawEmissive,
	float MaxSafeEmissive,
	bool bPhotosensitiveMode) noexcept
{
	if (!bPhotosensitiveMode)
	{
		return std::max(0.0f, RawEmissive);
	}
	const float SafeCap = std::max(0.0f, MaxSafeEmissive);
	return std::clamp(RawEmissive, 0.0f, SafeCap);
}

[[nodiscard]] constexpr bool ShouldSpawnPhotosensitiveFlashVfx(bool bPhotosensitiveMode) noexcept
{
	return !bPhotosensitiveMode;
}

[[nodiscard]] constexpr int32_t ResolveIndicatorFlashingPattern(
	int32_t OriginalPattern,
	bool bPhotosensitiveMode) noexcept
{
	return bPhotosensitiveMode ? 0 : OriginalPattern;
}

struct IndicatorLinearRgb
{
	float R = 0.0f;
	float G = 0.0f;
	float B = 0.0f;
};

enum class ESloopCoreStatus : uint8_t
{
	NotRunningRed = 0,
	NonOptimalYellow = 1,
	RunningOptimalGreen = 2,
	OverclockedWhite = 3,
};

[[nodiscard]] constexpr bool IsFactorySomerslooped(
	float CurrentProductionBoost,
	float PendingProductionBoost,
	bool bIsAlienOverclocked) noexcept
{
	return bIsAlienOverclocked
		|| CurrentProductionBoost > 1.001f
		|| PendingProductionBoost > 1.001f;
}

[[nodiscard]] inline float ComputeFactoryAnimSpeedScale(
	float CurrentPotential,
	float CurrentProductionBoost,
	bool bPhotosensitiveMode) noexcept
{
	const float ClampedPot = std::clamp(CurrentPotential, 0.01f, 2.50f);
	const float PotScale = std::pow(ClampedPot, 0.55f);
	const float BoostExtra = std::clamp(CurrentProductionBoost - 1.0f, 0.0f, 1.5f);
	const float BoostScale = 1.0f + 0.70f * BoostExtra;
	const float Raw = std::clamp(PotScale * BoostScale, 0.35f, 2.55f);
	return bPhotosensitiveMode ? std::min(Raw, 1.25f) : Raw;
}

[[nodiscard]] constexpr ESloopCoreStatus ClassifySloopCoreStatus(
	bool bHasPower,
	bool bIsPaused,
	bool bIsProducing,
	bool bIsStandby,
	bool bIsErrorOrNone,
	bool bIsOverclocked,
	float CurrentPotential,
	bool bProductivityMonitorEnabled,
	float Productivity) noexcept
{
	if (!bHasPower || bIsPaused || bIsErrorOrNone)
	{
		return ESloopCoreStatus::NotRunningRed;
	}
	if (bIsStandby || !bIsProducing)
	{
		return ESloopCoreStatus::NonOptimalYellow;
	}
	if (bProductivityMonitorEnabled && Productivity > 0.001f && Productivity < 0.95f)
	{
		return ESloopCoreStatus::NonOptimalYellow;
	}
	if (bIsOverclocked || CurrentPotential > 1.001f)
	{
		return ESloopCoreStatus::OverclockedWhite;
	}
	return ESloopCoreStatus::RunningOptimalGreen;
}

[[nodiscard]] constexpr IndicatorLinearRgb ResolveSloopCoreStatusRgb(ESloopCoreStatus Status) noexcept
{
	switch (Status)
	{
	case ESloopCoreStatus::NotRunningRed:
		return IndicatorLinearRgb{ 1.00f, 0.05f, 0.02f };
	case ESloopCoreStatus::NonOptimalYellow:
		return IndicatorLinearRgb{ 1.00f, 0.85f, 0.04f };
	case ESloopCoreStatus::OverclockedWhite:
		return IndicatorLinearRgb{ 0.95f, 0.98f, 1.00f };
	case ESloopCoreStatus::RunningOptimalGreen:
	default:
		return IndicatorLinearRgb{ 0.05f, 1.00f, 0.16f };
	}
}

[[nodiscard]] constexpr IndicatorLinearRgb ResolveSomersloopIndicatorColor(
	IndicatorLinearRgb Original,
	bool bIsSlooped,
	bool bWithPowerShard,
	ESloopCoreStatus LiveStatus = ESloopCoreStatus::RunningOptimalGreen) noexcept
{
	if (bIsSlooped && LiveStatus == ESloopCoreStatus::NonOptimalYellow)
	{
		return ResolveSloopCoreStatusRgb(ESloopCoreStatus::NonOptimalYellow);
	}
	if (bWithPowerShard)
	{
		return ResolveSloopCoreStatusRgb(ESloopCoreStatus::OverclockedWhite);
	}
	return Original;
}

[[nodiscard]] constexpr float ComputeSloopArmillaryEmissive(
	bool bIsProducing,
	float ProductionBoost,
	bool bPhotosensitiveMode) noexcept
{
	const float Raw = bIsProducing
		? (16.0f + 5.0f * std::clamp(ProductionBoost - 1.0f, 0.0f, 1.5f))
		: 7.5f;
	return ComputePhotosensitiveEmissive(Raw, 3.5f, bPhotosensitiveMode);
}

[[nodiscard]] constexpr float ComputeSloopCoreEmissive(
	ESloopCoreStatus Status,
	bool bPhotosensitiveMode) noexcept
{
	float Raw = 18.0f;
	switch (Status)
	{
	case ESloopCoreStatus::OverclockedWhite:
		Raw = 22.0f;
		break;
	case ESloopCoreStatus::RunningOptimalGreen:
		Raw = 18.0f;
		break;
	case ESloopCoreStatus::NonOptimalYellow:
		Raw = 15.0f;
		break;
	case ESloopCoreStatus::NotRunningRed:
		Raw = 13.0f;
		break;
	}
	return ComputePhotosensitiveEmissive(Raw, 4.0f, bPhotosensitiveMode);
}

} // namespace FantisFactoryCore
