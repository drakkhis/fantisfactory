#include "FantisNudgeClearanceCore.h"

#include <cmath>
#include <iostream>
#include <vector>

namespace
{
	using namespace FantisNudgeClearance;

	int GFailures = 0;

	void Expect(bool bCondition, const char* Label)
	{
		if (!bCondition)
		{
			std::cerr << "FAIL: " << Label << "\n";
			++GFailures;
		}
	}

	FOrientedBox3D MakeYawBox(FVec3 WorldPos, double YawDeg, FVec3 LocalCenter, FVec3 HalfExtent)
	{
		const double Rad = YawDeg * (3.14159265358979323846 / 180.0);
		const double C = std::cos(Rad);
		const double S = std::sin(Rad);

		const FVec3 AxisX{ C, S, 0.0 };
		const FVec3 AxisY{ -S, C, 0.0 };
		const FVec3 AxisZ{ 0.0, 0.0, 1.0 };

		const FVec3 Center{
			WorldPos.X + AxisX.X * LocalCenter.X + AxisY.X * LocalCenter.Y,
			WorldPos.Y + AxisX.Y * LocalCenter.X + AxisY.Y * LocalCenter.Y,
			WorldPos.Z + LocalCenter.Z
		};

		return FOrientedBox3D{ Center, { AxisX, AxisY, AxisZ }, HalfExtent };
	}

	// Exact SM_FF_TimberSawmill (Guild Shaping Mill) 3 UCX boxes in UE cm
	std::vector<FOrientedBox3D> MakeGuildShapingMillBoxes(FVec3 WorldPos, double YawDeg = 0.0)
	{
		return {
			// UCX_01: main timber frame
			MakeYawBox(WorldPos, YawDeg, FVec3{ 0.0, 0.0, 285.0 }, FVec3{ 242.5, 260.0, 285.0 }),
			// UCX_02: input/output conveyor hoods
			MakeYawBox(WorldPos, YawDeg, FVec3{ 0.0, 0.0, 120.0 }, FVec3{ 140.0, 312.0, 120.0 }),
			// UCX_03: corner power mast
			MakeYawBox(WorldPos, YawDeg, FVec3{ 210.0, -470.0, 343.6 }, FVec3{ 30.0, 30.0, 356.1 })
		};
	}

	FNudgeClearanceDecisionInput MakeDefaultLockedInput()
	{
		FNudgeClearanceDecisionInput In;
		In.bIsHologramLockedOrNudged = true;
		In.bIsBlockedByHardClearance = true;
		In.bInvolvesBlockEverything = false;
		In.bOtherIsBlueprintDesigner = false;
		In.bHasAnyTightMeshHulls = true;
		In.InsetToleranceCm = 2.0;
		return In;
	}
}

int main()
{
	const auto MillOrigin = MakeGuildShapingMillBoxes(FVec3{ 0.0, 0.0, 0.0 }, 0.0);

	// 1. Guild Shaping Mill side-by-side along X
	{
		const auto Input = MakeDefaultLockedInput();

		// 600 cm apart (inside 800 cm vanilla box, well clear of 485 cm UCX_01) -> downgrade
		const auto MillAt600 = MakeGuildShapingMillBoxes(FVec3{ 600.0, 0.0, 0.0 }, 0.0);
		Expect(ShouldDowngradeClearanceToSoft(Input, MillAt600, MillOrigin),
			"Side-by-side Guild Shaping Mills at 600cm while locked should downgrade to soft");

		// 500 cm apart (snug shoulder-to-shoulder, clear of 485 cm UCX_01) -> downgrade
		const auto MillAt500 = MakeGuildShapingMillBoxes(FVec3{ 500.0, 0.0, 0.0 }, 0.0);
		Expect(ShouldDowngradeClearanceToSoft(Input, MillAt500, MillOrigin),
			"Side-by-side Guild Shaping Mills at 500cm while locked should downgrade to soft");

		// 450 cm apart (overlaps UCX_01 485 cm) -> stays blocked
		const auto MillAt450 = MakeGuildShapingMillBoxes(FVec3{ 450.0, 0.0, 0.0 }, 0.0);
		Expect(!ShouldDowngradeClearanceToSoft(Input, MillAt450, MillOrigin),
			"Side-by-side Guild Shaping Mills at 450cm while locked must remain blocked");

		// 600 cm apart while NOT locked -> never downgrade (keeps vanilla spacing!)
		auto UnlockedInput = Input;
		UnlockedInput.bIsHologramLockedOrNudged = false;
		Expect(!ShouldDowngradeClearanceToSoft(UnlockedInput, MillAt600, MillOrigin),
			"Side-by-side Guild Shaping Mills at 600cm when unlocked must remain blocked");
	}

	// 2. Guild Shaping Mill end-to-end along Y (hoods UCX_02 span +-312 cm = 624 cm)
	{
		const auto Input = MakeDefaultLockedInput();

		// 650 cm along +Y: hoods clear (624 < 650), and Mill2's mast is at (210, 650-470=180) which misses Mill1?
		// Wait: Mill2 mast at (210, +180) DOES overlap Mill1 UCX_01 (X: +-242.5, Y: +-260)!
		// Let's verify BOTH: same orientation collides with mast, while shifted/180-deg output-to-output clears!
		const auto MillEndSameDir = MakeGuildShapingMillBoxes(FVec3{ 0.0, 650.0, 0.0 }, 0.0);
		Expect(!ShouldDowngradeClearanceToSoft(Input, MillEndSameDir, MillOrigin),
			"End-to-end same orientation at +650cm collides power mast UCX_03 into UCX_01 -> blocked");

		// Output-to-output (180 deg rotated at Y = +650): Mill2 mast is at (-210, 650+470=1120), hoods at +-312 -> clears at 650cm!
		const auto MillOutToOut650 = MakeGuildShapingMillBoxes(FVec3{ 0.0, 650.0, 0.0 }, 180.0);
		Expect(ShouldDowngradeClearanceToSoft(Input, MillOutToOut650, MillOrigin),
			"Output-to-output Guild Shaping Mills at 650cm while locked should downgrade to soft");

		// Output-to-output at 600cm: hoods UCX_02 (+312 vs 600-312=288) collide -> blocked!
		const auto MillOutToOut600 = MakeGuildShapingMillBoxes(FVec3{ 0.0, 600.0, 0.0 }, 180.0);
		Expect(!ShouldDowngradeClearanceToSoft(Input, MillOutToOut600, MillOrigin),
			"Output-to-output Guild Shaping Mills at 600cm must remain blocked on conveyor hoods");

		// Power mast vs power mast corner collision:
		// Mill1 mast is at (+210, -470). Mill2 rotated 180 deg has local (+210, -470) -> (-210, +470).
		// Place Mill2 at (+420, -940) with 180 deg yaw -> mast lands right on (+210, -470) -> collides!
		const auto MillMastHit = MakeGuildShapingMillBoxes(FVec3{ 420.0, -940.0, 0.0 }, 180.0);
		Expect(!ShouldDowngradeClearanceToSoft(Input, MillMastHit, MillOrigin),
			"Direct power mast UCX_03 collision must remain blocked");

		// Shift Mill2 by +80cm in X -> masts now at +210 vs +290 (80cm apart > 60cm combined half-extents) -> clears!
		const auto MillMastClear = MakeGuildShapingMillBoxes(FVec3{ 500.0, -940.0, 0.0 }, 180.0);
		Expect(ShouldDowngradeClearanceToSoft(Input, MillMastClear, MillOrigin),
			"Shifting past power mast UCX_03 should downgrade to soft");
	}

	// 3. 45-degree rotated OBB SAT overlap & corner-clear non-overlap
	{
		// Two 200x200x200 cubes (half 100) rotated 45 deg: corner-to-center diagonal is 100*sqrt(2) ~= 141.42 cm.
		// Placed along X at 290 cm -> diagonals don't touch (290 > 282.84 - 4) -> non-overlapping!
		// Wait: for two 45-deg boxes along X, their AABBs overlap if < 282.84, and OBBs also separate at > 282.84.
		// Better SAT test: Box A at origin (0 deg, half 100x100), Box B at (180, 180) rotated 45 deg (half 100x100).
		// AABB of Box B spans [180-141.4, 180+141.4] = [38.6, 321.4], which OVERLAPS Box A's AABB [-100, 100] in X and Y!
		// Yet along B's diagonal axis (1,1)/sqrt(2):
		//   T = (180,180), Dot(T, (1,1)/sqrt2) = 360/sqrt2 = 254.56
		//   ProjA = 100/sqrt2 + 100/sqrt2 = 141.42 (with 2cm inset: 98*sqrt2 = 138.59)
		//   ProjB = 100 (with 2cm inset: 98.0) -> ProjA + ProjB = 236.59 < 254.56 -> SEPARATED!
		const FOrientedBox3D BoxA = MakeYawBox(FVec3{ 0.0, 0.0, 100.0 }, 0.0, FVec3{ 0.0, 0.0, 0.0 }, FVec3{ 100.0, 100.0, 100.0 });
		const FOrientedBox3D BoxBClear = MakeYawBox(FVec3{ 180.0, 180.0, 100.0 }, 45.0, FVec3{ 0.0, 0.0, 0.0 }, FVec3{ 100.0, 100.0, 100.0 });
		Expect(!AreOrientedBoxesOverlapping(BoxA, BoxBClear, 2.0),
			"45-deg OBB whose AABB overlaps corner must separate cleanly via SAT");

		// Move Box B inward to (150, 150): Dot(T, L) = 212.13 < 236.59 -> OVERLAPS!
		const FOrientedBox3D BoxBHit = MakeYawBox(FVec3{ 150.0, 150.0, 100.0 }, 45.0, FVec3{ 0.0, 0.0, 0.0 }, FVec3{ 100.0, 100.0, 100.0 });
		Expect(AreOrientedBoxesOverlapping(BoxA, BoxBHit, 2.0),
			"45-deg OBB penetrating corner must detect overlap via SAT");
	}

	// 4. Safety guards
	{
		const auto MillAt600 = MakeGuildShapingMillBoxes(FVec3{ 600.0, 0.0, 0.0 }, 0.0);

		auto InBlockAll = MakeDefaultLockedInput();
		InBlockAll.bInvolvesBlockEverything = true;
		Expect(!ShouldDowngradeClearanceToSoft(InBlockAll, MillAt600, MillOrigin),
			"CT_BlockEverything must never downgrade");

		auto InDesigner = MakeDefaultLockedInput();
		InDesigner.bOtherIsBlueprintDesigner = true;
		Expect(!ShouldDowngradeClearanceToSoft(InDesigner, MillAt600, MillOrigin),
			"BlueprintDesigner must never downgrade");

		auto InNoHulls = MakeDefaultLockedInput();
		InNoHulls.bHasAnyTightMeshHulls = false;
		Expect(!ShouldDowngradeClearanceToSoft(InNoHulls, MillAt600, MillOrigin),
			"bHasAnyTightMeshHulls=false must never downgrade");

		auto InNotBlocked = MakeDefaultLockedInput();
		InNotBlocked.bIsBlockedByHardClearance = false;
		Expect(!ShouldDowngradeClearanceToSoft(InNotBlocked, MillAt600, MillOrigin),
			"Non-COR_Block must never downgrade");

		const auto ValidIn = MakeDefaultLockedInput();
		const std::vector<FOrientedBox3D> EmptyBoxes;
		Expect(!ShouldDowngradeClearanceToSoft(ValidIn, EmptyBoxes, MillOrigin),
			"Empty SelfWorldBoxes must never downgrade");
		Expect(!ShouldDowngradeClearanceToSoft(ValidIn, MillAt600, EmptyBoxes),
			"Empty OtherWorldBoxes must never downgrade");
	}

	if (GFailures > 0)
	{
		std::cerr << "test_nudge_clearance_core: " << GFailures << " failure(s).\n";
		return 1;
	}

	std::cout << "test_nudge_clearance_core: ALL TESTS PASSED.\n";
	return 0;
}
