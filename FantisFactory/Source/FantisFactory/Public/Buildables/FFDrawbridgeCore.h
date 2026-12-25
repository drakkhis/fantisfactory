#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace FantisDrawbridgeCore
{
/**
 * Operating mode for Wooden & Stone Automated Drawbridges (mirrors AFGBuildableDoor's
 * Auto / Always Open / Always Closed configuration while remaining UE-header-free).
 */
enum class EDrawbridgeMode : std::uint8_t
{
	Auto = 0,
	AlwaysOpen = 1,
	AlwaysClosed = 2
};

inline constexpr float kClosedLeafPitchDeg = 76.0f;
inline constexpr float kLowerDurationSec = 1.25f;
inline constexpr float kRaiseDurationSec = 1.65f;
inline constexpr float kAutoCloseGraceSec = 1.50f;
inline constexpr float kWinchTotalTurnsDeg = 720.0f;

// Monumental 16m x 24m Iron-Truss Railway Bascule Drawbridge timing & dynamic speed-scaled approach parameters
inline constexpr float kRailClosedLeafPitchDeg = 72.0f;
inline constexpr float kRailLowerDurationSec = 1.60f;
inline constexpr float kRailRaiseDurationSec = 2.10f;
inline constexpr float kRailAutoCloseGraceSec = 2.20f;
inline constexpr float kRailSafetyMarginSec = 1.60f; // 1.60s lower + 1.60s locked margin = 3.20s total lead
inline constexpr float kRailWinchTotalTurnsDeg = 900.0f;
inline constexpr float kRailHalfSpanCm = 1200.0f;
inline constexpr float kRailMinTriggerLeadCm = 8800.0f;  // 88m minimum lead for slow/medium trains
inline constexpr float kRailMaxTriggerLeadCm = 18000.0f; // 180m cap (covers up to ~200 km/h downhill/modded trains)
inline constexpr float kRailTriggerLeadCm = kRailMinTriggerLeadCm;
inline constexpr float kRailNearHoldMarginCm = 2800.0f;
inline constexpr float kRailMaxLateralCm = 1800.0f;
inline constexpr float kRailMaxDeltaZCm = 1400.0f;
inline constexpr float kRailMinApproachSpeedCmPerSec = 150.0f;

inline constexpr float kDegToRad = 3.14159265358979323846f / 180.0f;
inline constexpr float kRadToDeg = 180.0f / 3.14159265358979323846f;

constexpr EDrawbridgeMode CycleDrawbridgeMode(EDrawbridgeMode Current) noexcept
{
	switch (Current)
	{
	case EDrawbridgeMode::Auto:
		return EDrawbridgeMode::AlwaysOpen;
	case EDrawbridgeMode::AlwaysOpen:
		return EDrawbridgeMode::AlwaysClosed;
	case EDrawbridgeMode::AlwaysClosed:
	default:
		return EDrawbridgeMode::Auto;
	}
}

constexpr const char* ModeDisplayName(EDrawbridgeMode Mode) noexcept
{
	switch (Mode)
	{
	case EDrawbridgeMode::Auto:
		return "Auto";
	case EDrawbridgeMode::AlwaysOpen:
		return "Always Open";
	case EDrawbridgeMode::AlwaysClosed:
		return "Always Closed";
	default:
		return "Auto";
	}
}

struct FDrawbridgeAutoState
{
	bool bDesiredOpen = false;
	float CloseDelayRemainingSec = 0.0f;
};

/**
 * Evaluates whether the drawbridge should be open (lowered flat) or closed (raised upright),
 * applying a hysteresis grace timer in Auto mode so convoys or pausing vehicles do not cause
 * rapid open-close chatter.
 */
constexpr FDrawbridgeAutoState EvaluateDrawbridgeTarget(
	EDrawbridgeMode Mode,
	bool bAnyVehicleOrPawnPresent,
	float DeltaSeconds,
	const FDrawbridgeAutoState& Previous,
	float GraceDelaySec = kAutoCloseGraceSec) noexcept
{
	const float Dt = (DeltaSeconds > 0.0f) ? DeltaSeconds : 0.0f;
	const float Grace = (GraceDelaySec > 0.0f) ? GraceDelaySec : 0.0f;

	if (Mode == EDrawbridgeMode::AlwaysOpen)
	{
		return FDrawbridgeAutoState{true, 0.0f};
	}
	if (Mode == EDrawbridgeMode::AlwaysClosed)
	{
		return FDrawbridgeAutoState{false, 0.0f};
	}

	// Auto mode
	if (bAnyVehicleOrPawnPresent)
	{
		return FDrawbridgeAutoState{true, Grace};
	}
	if (Previous.bDesiredOpen && Previous.CloseDelayRemainingSec > 0.0f)
	{
		const float Remaining = Previous.CloseDelayRemainingSec - Dt;
		if (Remaining > 0.0f)
		{
			return FDrawbridgeAutoState{true, Remaining};
		}
	}
	return FDrawbridgeAutoState{false, 0.0f};
}

/**
 * Advances normalized linear open progress (0.0 = fully raised/closed, 1.0 = fully lowered/open).
 */
constexpr float StepOpenProgress(
	float CurrentProgress,
	bool bTargetOpen,
	float DeltaSeconds,
	float LowerDurationSec = kLowerDurationSec,
	float RaiseDurationSec = kRaiseDurationSec) noexcept
{
	const float Clamped = std::clamp(CurrentProgress, 0.0f, 1.0f);
	if (DeltaSeconds <= 0.0f)
	{
		return Clamped;
	}
	if (bTargetOpen)
	{
		const float Rate = (LowerDurationSec > 1e-4f) ? (1.0f / LowerDurationSec) : 100.0f;
		return std::clamp(Clamped + DeltaSeconds * Rate, 0.0f, 1.0f);
	}
	const float Rate = (RaiseDurationSec > 1e-4f) ? (1.0f / RaiseDurationSec) : 100.0f;
	return std::clamp(Clamped - DeltaSeconds * Rate, 0.0f, 1.0f);
}

/**
 * Cubic smoothstep ease-in/out for weighty mechanical bridge motion.
 */
constexpr float SmoothStep01(float Progress) noexcept
{
	const float T = std::clamp(Progress, 0.0f, 1.0f);
	return T * T * (3.0f - 2.0f * T);
}

/**
 * UE5 Pitch in degrees (+Pitch rotates +X upward toward +Z):
 *   Open (SmoothedAlpha = 1.0) -> 0.0 deg (flat bridge deck)
 *   Closed (SmoothedAlpha = 0.0) -> +ClosedLeafPitchDeg (raised vertical barrier)
 */
constexpr float ComputeLeafPitchDeg(float SmoothedAlpha, float ClosedPitchDeg = kClosedLeafPitchDeg) noexcept
{
	const float T = std::clamp(SmoothedAlpha, 0.0f, 1.0f);
	return (1.0f - T) * ClosedPitchDeg;
}

/**
 * Winch drum rotation angle in degrees proportional to how much chain is reeled in.
 */
constexpr float ComputeWinchAngleDeg(float SmoothedAlpha, float TotalTurnsDeg = kWinchTotalTurnsDeg) noexcept
{
	const float T = std::clamp(SmoothedAlpha, 0.0f, 1.0f);
	return (1.0f - T) * TotalTurnsDeg;
}

struct FChainPose2D
{
	float AnchorX = 0.0f;
	float AnchorZ = 0.0f;
	float Length = 0.0f;
	/** UE5 pitch in degrees pointing from Winch -> LeafAnchor along +X. */
	float PitchDeg = 0.0f;
	float ScaleX = 1.0f;
};

/**
 * Computes the leaf chain-ring position in actor-local XZ and the taut chain segment
 * transform from the fixed gatehouse winch pulley to the moving bridge leaf anchor.
 */
inline FChainPose2D ComputeChainPoseXZ(
	float PivotX,
	float PivotZ,
	float LeafLocalAnchorX,
	float LeafLocalAnchorZ,
	float WinchX,
	float WinchZ,
	float LeafPitchDeg,
	float BaseChainLength) noexcept
{
	const float Rad = LeafPitchDeg * kDegToRad;
	const float C = std::cos(Rad);
	const float S = std::sin(Rad);

	// UE5 +Pitch transforms local (+X, +Z) -> (X*cos - Z*sin, X*sin + Z*cos).
	const float AnchorX = PivotX + LeafLocalAnchorX * C - LeafLocalAnchorZ * S;
	const float AnchorZ = PivotZ + LeafLocalAnchorX * S + LeafLocalAnchorZ * C;

	const float Dx = AnchorX - WinchX;
	const float Dz = AnchorZ - WinchZ;
	const float Len = std::sqrt(Dx * Dx + Dz * Dz);
	const float Pitch = (Len > 1e-3f) ? (std::atan2(Dz, Dx) * kRadToDeg) : 0.0f;
	const float Scale = (BaseChainLength > 1e-3f) ? std::max(Len / BaseChainLength, 0.05f) : 1.0f;

	return FChainPose2D{AnchorX, AnchorZ, Len, Pitch, Scale};
}

struct FDrawbridgeCollisionPolicy
{
	/** Invisible roadway deck ALWAYS blocks VehicleWheelQuery & BuildGun so Vehicle Paths validate even when raised. */
	bool bInvisibleFloorBlocksVehiclePaths = true;
	/** Invisible roadway deck NEVER blocks Pawns so Pioneers cannot walk on invisible air when raised. */
	bool bInvisibleFloorBlocksPawn = false;
	/** Invisible roadway deck catches vehicles in Auto / AlwaysOpen so fast or proxied vehicles never fall in the moat. */
	bool bInvisibleFloorBlocksVehicle = true;
	/** Moving leaf blocks Pawns (walking surface when lowered, solid barrier when raised). */
	bool bLeafBlocksPawn = true;
	/** Moving leaf NEVER blocks VehicleWheelQuery (so raised leaf never causes StaticObstacle path validation failure). */
	bool bLeafBlocksVehiclePaths = false;
	/** Moving leaf blocks manually driven vehicles ONLY when explicitly locked Always Closed. */
	bool bLeafBlocksVehicle = false;
};

constexpr FDrawbridgeCollisionPolicy ComputeCollisionPolicy(EDrawbridgeMode Mode) noexcept
{
	FDrawbridgeCollisionPolicy Policy{};
	Policy.bInvisibleFloorBlocksVehiclePaths = true;
	Policy.bInvisibleFloorBlocksPawn = false;
	Policy.bInvisibleFloorBlocksVehicle = (Mode != EDrawbridgeMode::AlwaysClosed);
	Policy.bLeafBlocksPawn = true;
	Policy.bLeafBlocksVehiclePaths = false;
	Policy.bLeafBlocksVehicle = (Mode == EDrawbridgeMode::AlwaysClosed);
	return Policy;
}

/**
 * Returns true when two 8m x 16m drawbridges are placed nose-to-nose (far +X landing sills
 * meeting in the center to form a synchronized 32m double-leaf bascule crossing).
 * Forward vectors must be unit-length 2D XY directions of each drawbridge's local +X axis.
 */
inline bool AreDrawbridgesFacingNoseToNose(
	float Ax, float Ay, float Az, float AFwdX, float AFwdY,
	float Bx, float By, float Bz, float BFwdX, float BFwdY,
	float HalfLengthCm = 800.0f,
	float MaxTipDistanceCm = 75.0f,
	float MaxDeltaZCm = 25.0f) noexcept
{
	const float Dot = AFwdX * BFwdX + AFwdY * BFwdY;
	if (Dot > -0.95f)
	{
		return false;
	}
	const float Dz = (Az >= Bz) ? (Az - Bz) : (Bz - Az);
	if (Dz > MaxDeltaZCm)
	{
		return false;
	}
	const float TipAx = Ax + AFwdX * HalfLengthCm;
	const float TipAy = Ay + AFwdY * HalfLengthCm;
	const float TipBx = Bx + BFwdX * HalfLengthCm;
	const float TipBy = By + BFwdY * HalfLengthCm;
	const float Dx = TipAx - TipBx;
	const float Dy = TipAy - TipBy;
	return (Dx * Dx + Dy * Dy + Dz * Dz) <= (MaxTipDistanceCm * MaxTipDistanceCm);
}

/**
 * When two drawbridges link nose-to-nose on a shared center Vehicle Path node,
 * their built-in paths must flow in opposite local directions (one outward into the center,
 * one inward out of the center) so traffic travels continuously across the full 32m span.
 */
constexpr bool ResolvePairedPathReversed(bool bPartnerReversed, bool bRequestedReversed) noexcept
{
	return (bRequestedReversed == bPartnerReversed) ? !bPartnerReversed : bRequestedReversed;
}

/**
 * Resolves the effective directional preview for a Vehicle Drawbridge hologram:
 * standalone placement reflects the player's [R] Default/Reversed choice directly,
 * while nose-to-nose 32m pairing automatically continues the partner's flow direction.
 */
constexpr bool ResolveHologramPreviewReversed(
	bool bHasFacingPartner,
	bool bPartnerReversed,
	bool bRequestedReversed) noexcept
{
	return bHasFacingPartner
		? ResolvePairedPathReversed(bPartnerReversed, bRequestedReversed)
		: bRequestedReversed;
}

/**
 * Computes the dynamic speed-scaled approach lead distance for a Railway Bascule Drawbridge:
 *   Lead = clamp(ApproachSpeed * (LowerDurationSec + SafetyMarginSec), MinTriggerLeadCm, MaxTriggerLeadCm)
 * Guarantees the 1.60s leaf lower finishes and locks >= SafetyMarginSec (1.60s) before arrival
 * even for 120 km/h - 200 km/h downhill/modded locomotives.
 */
constexpr float ComputeDynamicRailLeadCm(
	float ApproachSpeedCmPerSec,
	float LowerDurationSec = kRailLowerDurationSec,
	float SafetyMarginSec = kRailSafetyMarginSec,
	float MinTriggerLeadCm = kRailMinTriggerLeadCm,
	float MaxTriggerLeadCm = kRailMaxTriggerLeadCm) noexcept
{
	const float Speed = (ApproachSpeedCmPerSec > 0.0f) ? ApproachSpeedCmPerSec : 0.0f;
	const float Required = Speed * (LowerDurationSec + SafetyMarginSec);
	return std::clamp(Required, MinTriggerLeadCm, MaxTriggerLeadCm);
}

/**
 * Evaluates whether a railroad vehicle (locomotive or freight wagon) on the same track graph
 * should hold open a 24m Railway Bascule Drawbridge.
 * - Within HalfSpan + NearHoldMargin: always opens (even stopped or crawling near the gatehouse).
 * - Within HalfSpan + DynamicLead(ApproachSpeed): opens when moving toward the bridge
 *   (>= MinApproachSpeed), guaranteeing full touchdown & lock well before arrival without holding
 *   the bridge open for trains speeding away.
 */
constexpr bool ShouldTrainTriggerRailDrawbridge(
	float BridgeX, float BridgeY, float BridgeZ,
	float FwdX, float FwdY,
	float VehX, float VehY, float VehZ,
	float VelX, float VelY,
	float HalfSpanCm = kRailHalfSpanCm,
	float MinTriggerLeadCm = kRailMinTriggerLeadCm,
	float MaxTriggerLeadCm = kRailMaxTriggerLeadCm,
	float NearHoldMarginCm = kRailNearHoldMarginCm,
	float MaxLateralCm = kRailMaxLateralCm,
	float MaxDeltaZCm = kRailMaxDeltaZCm,
	float MinApproachSpeedCmPerSec = kRailMinApproachSpeedCmPerSec,
	float LowerDurationSec = kRailLowerDurationSec,
	float SafetyMarginSec = kRailSafetyMarginSec) noexcept
{
	const float Dz = (VehZ >= BridgeZ) ? (VehZ - BridgeZ) : (BridgeZ - VehZ);
	if (Dz > MaxDeltaZCm)
	{
		return false;
	}
	const float Rx = VehX - BridgeX;
	const float Ry = VehY - BridgeY;
	const float Along = Rx * FwdX + Ry * FwdY;
	const float AbsAlong = (Along >= 0.0f) ? Along : -Along;
	const float Lateral = -Rx * FwdY + Ry * FwdX;
	const float AbsLat = (Lateral >= 0.0f) ? Lateral : -Lateral;
	if (AbsLat > MaxLateralCm)
	{
		return false;
	}
	if (AbsAlong <= (HalfSpanCm + NearHoldMarginCm))
	{
		return true;
	}
	// Signed speed along bridge axis toward the center (positive = approaching)
	const float VelAlong = VelX * FwdX + VelY * FwdY;
	const float ApproachSpeed = (Along > 0.0f) ? -VelAlong : VelAlong;
	if (ApproachSpeed < MinApproachSpeedCmPerSec)
	{
		return false;
	}
	const float DynamicLeadCm = ComputeDynamicRailLeadCm(
		ApproachSpeed, LowerDurationSec, SafetyMarginSec, MinTriggerLeadCm, MaxTriggerLeadCm);
	return AbsAlong <= (HalfSpanCm + DynamicLeadCm);
}
} // namespace FantisDrawbridgeCore
