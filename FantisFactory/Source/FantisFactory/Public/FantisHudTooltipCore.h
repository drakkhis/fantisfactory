#pragma once

#include <algorithm>

namespace FantisFactoryCore
{

/** Axis-aligned 2D rectangle in Slate desktop or overlay-local coordinates. */
struct FHudRect2D
{
	float Left = 0.0f;
	float Top = 0.0f;
	float Right = 0.0f;
	float Bottom = 0.0f;

	[[nodiscard]] constexpr bool IsValid() const noexcept
	{
		return Right > Left && Bottom > Top;
	}

	[[nodiscard]] constexpr bool ContainsPoint(float X, float Y) const noexcept
	{
		return IsValid() && X >= Left && X <= Right && Y >= Top && Y <= Bottom;
	}

	[[nodiscard]] constexpr FHudRect2D Intersect(const FHudRect2D& Other) const noexcept
	{
		if (!IsValid() || !Other.IsValid())
		{
			return FHudRect2D{};
		}
		return FHudRect2D{
			std::max(Left, Other.Left),
			std::max(Top, Other.Top),
			std::min(Right, Other.Right),
			std::min(Bottom, Other.Bottom),
		};
	}
};

/** 2D position for placing a HUD tooltip inside an overlay canvas. */
struct FHudPoint2D
{
	float X = 0.0f;
	float Y = 0.0f;
};

/** Input geometry and constraints for HUD tooltip placement. */
struct FHudTooltipPlacementInput
{
	FHudRect2D AnchorRect{};
	float TooltipWidth = 0.0f;
	float TooltipHeight = 0.0f;
	float ViewportWidth = 0.0f;
	float ViewportHeight = 0.0f;
	float Gap = 14.0f;
	float EdgeMargin = 12.0f;
};

/**
 * Places a tooltip to the left of AnchorRect (natural for upper-right HUD widgets),
 * flipping to the right if clipped on the left and clamping safely within viewport edges.
 */
[[nodiscard]] constexpr FHudPoint2D ComputeHudTooltipPosition(const FHudTooltipPlacementInput& In) noexcept
{
	const float SafeTooltipW = std::max(0.0f, In.TooltipWidth);
	const float SafeTooltipH = std::max(0.0f, In.TooltipHeight);
	const float SafeViewportW = std::max(0.0f, In.ViewportWidth);
	const float SafeViewportH = std::max(0.0f, In.ViewportHeight);
	const float SafeGap = std::max(0.0f, In.Gap);
	const float SafeMargin = std::max(0.0f, In.EdgeMargin);

	const float MaxX = std::max(SafeMargin, SafeViewportW - SafeTooltipW - SafeMargin);
	const float MaxY = std::max(SafeMargin, SafeViewportH - SafeTooltipH - SafeMargin);

	float X = In.AnchorRect.Left - SafeGap - SafeTooltipW;
	if (X < SafeMargin)
	{
		const float RightCandidate = In.AnchorRect.Right + SafeGap;
		if (RightCandidate + SafeTooltipW <= SafeViewportW - SafeMargin)
		{
			X = RightCandidate;
		}
	}

	X = std::clamp(X, SafeMargin, MaxX);
	const float Y = std::clamp(In.AnchorRect.Top, SafeMargin, MaxY);
	return FHudPoint2D{ X, Y };
}

} // namespace FantisFactoryCore
