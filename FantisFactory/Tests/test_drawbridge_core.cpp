#include "Buildables/FFDrawbridgeCore.h"

#include <cassert>
#include <cmath>
#include <iostream>

using namespace FantisDrawbridgeCore;

int main()
{
	constexpr auto NearEq = [](float a, float b, float eps = 1e-3f) constexpr noexcept
	{
		return (a >= b ? (a - b) : (b - a)) <= eps;
	};

	// Mode cycling: Auto -> AlwaysOpen -> AlwaysClosed -> Auto
	static_assert(CycleDrawbridgeMode(EDrawbridgeMode::Auto) == EDrawbridgeMode::AlwaysOpen);
	static_assert(CycleDrawbridgeMode(EDrawbridgeMode::AlwaysOpen) == EDrawbridgeMode::AlwaysClosed);
	static_assert(CycleDrawbridgeMode(EDrawbridgeMode::AlwaysClosed) == EDrawbridgeMode::Auto);

	// AlwaysOpen / AlwaysClosed ignore vehicle/pawn presence
	{
		const FDrawbridgeAutoState Init{false, 0.0f};
		const auto OpenRes = EvaluateDrawbridgeTarget(EDrawbridgeMode::AlwaysOpen, false, 0.1f, Init);
		assert(OpenRes.bDesiredOpen && NearEq(OpenRes.CloseDelayRemainingSec, 0.0f));

		const auto ClosedRes = EvaluateDrawbridgeTarget(EDrawbridgeMode::AlwaysClosed, true, 0.1f, OpenRes);
		assert(!ClosedRes.bDesiredOpen && NearEq(ClosedRes.CloseDelayRemainingSec, 0.0f));
	}

	// Auto mode with 1.5s grace delay hysteresis
	{
		FDrawbridgeAutoState State{false, 0.0f};
		// Vehicle approaches -> opens immediately and arms grace timer
		State = EvaluateDrawbridgeTarget(EDrawbridgeMode::Auto, true, 0.05f, State, 1.5f);
		assert(State.bDesiredOpen && NearEq(State.CloseDelayRemainingSec, 1.5f));

		// Vehicle leaves -> stays open for 1.0s
		State = EvaluateDrawbridgeTarget(EDrawbridgeMode::Auto, false, 1.0f, State, 1.5f);
		assert(State.bDesiredOpen && NearEq(State.CloseDelayRemainingSec, 0.5f));

		// Second vehicle enters before grace expires -> resets grace timer to 1.5s
		State = EvaluateDrawbridgeTarget(EDrawbridgeMode::Auto, true, 0.1f, State, 1.5f);
		assert(State.bDesiredOpen && NearEq(State.CloseDelayRemainingSec, 1.5f));

		// Clear for 1.6s -> closes cleanly
		State = EvaluateDrawbridgeTarget(EDrawbridgeMode::Auto, false, 1.6f, State, 1.5f);
		assert(!State.bDesiredOpen && NearEq(State.CloseDelayRemainingSec, 0.0f));
	}

	// Linear progress & smoothstep pitch bounds
	{
		float Progress = 0.0f;
		Progress = StepOpenProgress(Progress, true, kLowerDurationSec * 0.5f);
		assert(NearEq(Progress, 0.5f));
		assert(NearEq(SmoothStep01(Progress), 0.5f));
		assert(NearEq(ComputeLeafPitchDeg(SmoothStep01(Progress)), kClosedLeafPitchDeg * 0.5f));

		Progress = StepOpenProgress(Progress, true, kLowerDurationSec);
		assert(NearEq(Progress, 1.0f));
		assert(NearEq(ComputeLeafPitchDeg(SmoothStep01(Progress)), 0.0f));
		assert(NearEq(ComputeWinchAngleDeg(SmoothStep01(Progress)), 0.0f));

		Progress = StepOpenProgress(Progress, false, kRaiseDurationSec * 2.0f);
		assert(NearEq(Progress, 0.0f));
		assert(NearEq(ComputeLeafPitchDeg(SmoothStep01(Progress)), kClosedLeafPitchDeg));
		assert(NearEq(ComputeWinchAngleDeg(SmoothStep01(Progress)), kWinchTotalTurnsDeg));
	}

	// Chain kinematics: lowering increases chain length, raising reels chain shorter & angles up
	{
		const auto OpenChain = ComputeChainPoseXZ(-710.0f, 15.0f, 1050.0f, 45.0f, -730.0f, 590.0f, 0.0f, 1200.0f);
		const auto ClosedChain = ComputeChainPoseXZ(-710.0f, 15.0f, 1050.0f, 45.0f, -730.0f, 590.0f, kClosedLeafPitchDeg, 1200.0f);

		assert(OpenChain.AnchorX > 300.0f && NearEq(OpenChain.AnchorZ, 60.0f));
		assert(ClosedChain.AnchorZ > 950.0f);
		assert(OpenChain.Length > ClosedChain.Length);
		assert(OpenChain.PitchDeg < 0.0f);   // Slopes downward from gatehouse winch to lowered deck
		assert(ClosedChain.PitchDeg > 0.0f); // Slopes upward to raised leaf ring
		assert(OpenChain.ScaleX > 0.8f && ClosedChain.ScaleX > 0.2f);
	}

	// Collision policy invariants:
	// - Invisible roadway floor ALWAYS supports Vehicle Paths and NEVER supports Pawns
	// - Moving leaf NEVER causes VehiclePath StaticObstacle
	// - AlwaysClosed locks vehicles out via the raised leaf
	{
		const auto AutoPol = ComputeCollisionPolicy(EDrawbridgeMode::Auto);
		assert(AutoPol.bInvisibleFloorBlocksVehiclePaths);
		assert(!AutoPol.bInvisibleFloorBlocksPawn);
		assert(AutoPol.bInvisibleFloorBlocksVehicle);
		assert(AutoPol.bLeafBlocksPawn);
		assert(!AutoPol.bLeafBlocksVehiclePaths);
		assert(!AutoPol.bLeafBlocksVehicle);

		const auto OpenPol = ComputeCollisionPolicy(EDrawbridgeMode::AlwaysOpen);
		assert(OpenPol.bInvisibleFloorBlocksVehiclePaths);
		assert(!OpenPol.bInvisibleFloorBlocksPawn);
		assert(OpenPol.bInvisibleFloorBlocksVehicle);
		assert(!OpenPol.bLeafBlocksVehicle);

		const auto ClosedPol = ComputeCollisionPolicy(EDrawbridgeMode::AlwaysClosed);
		assert(ClosedPol.bInvisibleFloorBlocksVehiclePaths);
		assert(!ClosedPol.bInvisibleFloorBlocksPawn);
		assert(!ClosedPol.bInvisibleFloorBlocksVehicle);
		assert(ClosedPol.bLeafBlocksPawn);
		assert(!ClosedPol.bLeafBlocksVehiclePaths);
		assert(ClosedPol.bLeafBlocksVehicle);
	}

	// Nose-to-nose 32m double-drawbridge partner detection & path direction pairing
	{
		// Bridge A at (0,0,0) facing +X (tip at +800); Bridge B at (1600,0,0) facing -X (tip at +800)
		assert(AreDrawbridgesFacingNoseToNose(0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 1600.0f, 0.0f, 0.0f, -1.0f, 0.0f));
		// Small nudge tolerance (<= 75cm) still pairs cleanly
		assert(AreDrawbridgesFacingNoseToNose(0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 1640.0f, 10.0f, 5.0f, -1.0f, 0.0f));
		// Same direction (tandem, not facing) must NOT pair
		assert(!AreDrawbridgesFacingNoseToNose(0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 1600.0f, 0.0f, 0.0f, 1.0f, 0.0f));
		// Side-by-side dual lane (offset Y=800) must NOT pair
		assert(!AreDrawbridgesFacingNoseToNose(0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 800.0f, 0.0f, -1.0f, 0.0f));
		// Back-to-back gatehouses (-X meeting -X: A at 1600 facing +X, B at 0 facing -X -> tips at 2400 and -800) must NOT pair
		assert(!AreDrawbridgesFacingNoseToNose(1600.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, -1.0f, 0.0f));

		// Paired path direction resolution prevents head-on center-node deadlock
		static_assert(ResolvePairedPathReversed(false, false) == true);
		static_assert(ResolvePairedPathReversed(false, true) == true);
		static_assert(ResolvePairedPathReversed(true, true) == false);
		static_assert(ResolvePairedPathReversed(true, false) == false);
	}

	std::cout << "FantisDrawbridgeCore tests passed!" << std::endl;
	return 0;
}
