#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

namespace FantisNudgeClearance
{
	struct FVec3
	{
		double X = 0.0;
		double Y = 0.0;
		double Z = 0.0;
	};

	inline FVec3 Add(const FVec3& A, const FVec3& B)
	{
		return FVec3{ A.X + B.X, A.Y + B.Y, A.Z + B.Z };
	}

	inline FVec3 Sub(const FVec3& A, const FVec3& B)
	{
		return FVec3{ A.X - B.X, A.Y - B.Y, A.Z - B.Z };
	}

	inline double Dot(const FVec3& A, const FVec3& B)
	{
		return A.X * B.X + A.Y * B.Y + A.Z * B.Z;
	}

	inline FVec3 Cross(const FVec3& A, const FVec3& B)
	{
		return FVec3{
			A.Y * B.Z - A.Z * B.Y,
			A.Z * B.X - A.X * B.Z,
			A.X * B.Y - A.Y * B.X
		};
	}

	inline double LengthSq(const FVec3& V)
	{
		return Dot(V, V);
	}

	struct FOrientedBox3D
	{
		FVec3 Center{};
		FVec3 Axis[3]{
			FVec3{ 1.0, 0.0, 0.0 },
			FVec3{ 0.0, 1.0, 0.0 },
			FVec3{ 0.0, 0.0, 1.0 }
		};
		FVec3 HalfExtent{};
	};

	inline bool AreOrientedBoxesOverlapping(
		const FOrientedBox3D& A,
		const FOrientedBox3D& B,
		double InsetToleranceCm = 2.0)
	{
		if (A.HalfExtent.X <= 0.0 || A.HalfExtent.Y <= 0.0 || A.HalfExtent.Z <= 0.0
			|| B.HalfExtent.X <= 0.0 || B.HalfExtent.Y <= 0.0 || B.HalfExtent.Z <= 0.0)
		{
			return false;
		}

		const double SafeInset = std::max(0.0, InsetToleranceCm);
		const double ExtA[3] = {
			std::max(1.0, A.HalfExtent.X - SafeInset),
			std::max(1.0, A.HalfExtent.Y - SafeInset),
			std::max(1.0, A.HalfExtent.Z - SafeInset)
		};
		const double ExtB[3] = {
			std::max(1.0, B.HalfExtent.X - SafeInset),
			std::max(1.0, B.HalfExtent.Y - SafeInset),
			std::max(1.0, B.HalfExtent.Z - SafeInset)
		};

		const FVec3 T = Sub(B.Center, A.Center);

		auto IsSeparatedOnAxis = [&](const FVec3& RawAxis) -> bool
		{
			const double LenSq = LengthSq(RawAxis);
			if (LenSq < 1e-8)
			{
				return false;
			}
			const double InvLen = 1.0 / std::sqrt(LenSq);
			const FVec3 L{ RawAxis.X * InvLen, RawAxis.Y * InvLen, RawAxis.Z * InvLen };

			const double Dist = std::abs(Dot(T, L));
			const double ProjA =
				ExtA[0] * std::abs(Dot(A.Axis[0], L))
				+ ExtA[1] * std::abs(Dot(A.Axis[1], L))
				+ ExtA[2] * std::abs(Dot(A.Axis[2], L));
			const double ProjB =
				ExtB[0] * std::abs(Dot(B.Axis[0], L))
				+ ExtB[1] * std::abs(Dot(B.Axis[1], L))
				+ ExtB[2] * std::abs(Dot(B.Axis[2], L));

			return Dist >= (ProjA + ProjB);
		};

		for (int i = 0; i < 3; ++i)
		{
			if (IsSeparatedOnAxis(A.Axis[i]))
			{
				return false;
			}
		}

		for (int j = 0; j < 3; ++j)
		{
			if (IsSeparatedOnAxis(B.Axis[j]))
			{
				return false;
			}
		}

		for (int i = 0; i < 3; ++i)
		{
			for (int j = 0; j < 3; ++j)
			{
				if (IsSeparatedOnAxis(Cross(A.Axis[i], B.Axis[j])))
				{
					return false;
				}
			}
		}

		return true;
	}

	struct FNudgeClearanceDecisionInput
	{
		bool bIsHologramLockedOrNudged = false;
		bool bIsBlockedByHardClearance = false;
		bool bInvolvesBlockEverything = false;
		bool bOtherIsBlueprintDesigner = false;
		bool bHasAnyTightMeshHulls = false;
		double InsetToleranceCm = 2.0;
	};

	inline bool ShouldDowngradeClearanceToSoft(
		const FNudgeClearanceDecisionInput& Input,
		const std::vector<FOrientedBox3D>& SelfWorldBoxes,
		const std::vector<FOrientedBox3D>& OtherWorldBoxes)
	{
		if (!Input.bIsHologramLockedOrNudged
			|| !Input.bIsBlockedByHardClearance
			|| Input.bInvolvesBlockEverything
			|| Input.bOtherIsBlueprintDesigner
			|| !Input.bHasAnyTightMeshHulls
			|| SelfWorldBoxes.empty()
			|| OtherWorldBoxes.empty())
		{
			return false;
		}

		for (const FOrientedBox3D& BoxA : SelfWorldBoxes)
		{
			for (const FOrientedBox3D& BoxB : OtherWorldBoxes)
			{
				if (AreOrientedBoxesOverlapping(BoxA, BoxB, Input.InsetToleranceCm))
				{
					return false;
				}
			}
		}

		return true;
	}
}
