#pragma once

#include <array>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <string_view>

namespace FantisFactoryUI
{

struct FLinearRGBA
{
	float R = 1.0f;
	float G = 1.0f;
	float B = 1.0f;
	float A = 1.0f;
};

[[nodiscard]] inline float SrgbToLinearExact(const uint8_t Channel) noexcept
{
	const float C = static_cast<float>(Channel) / 255.0f;
	return (C <= 0.04045f) ? (C / 12.92f) : std::pow((C + 0.055f) / 1.055f, 2.4f);
}

[[nodiscard]] inline FLinearRGBA HexToLinearRGBA(const uint32_t HexRGB, const float Alpha = 1.0f) noexcept
{
	const uint8_t R = static_cast<uint8_t>((HexRGB >> 16) & 0xFFu);
	const uint8_t G = static_cast<uint8_t>((HexRGB >> 8) & 0xFFu);
	const uint8_t B = static_cast<uint8_t>(HexRGB & 0xFFu);
	return FLinearRGBA{SrgbToLinearExact(R), SrgbToLinearExact(G), SrgbToLinearExact(B), Alpha};
}

// Authoritative Magical Steampunk Wood Palette (Section 1 of UI/UX Spec)
namespace Palette
{
	inline constexpr uint32_t kDeepMahoganyHex   = 0x2B1810u; // Primary Background
	inline constexpr uint32_t kSmokedWalnutHex   = 0x20120Bu; // Left Navigation Sidebars / Inputs
	inline constexpr uint32_t kWarmWalnutHex     = 0x2F1B12u; // Center Workspace Canvas
	inline constexpr uint32_t kRightWalnutHex    = 0x3E2618u; // Right Info / Cost / Inventory Panel
	inline constexpr uint32_t kAgedOakHex        = 0x4A2E1Bu; // Secondary Panel
	inline constexpr uint32_t kVellumCreamHex    = 0xE6D5B8u; // Parchment Inset
	inline constexpr uint32_t kAntiqueBrassHex   = 0xB58938u; // Primary Metallic
	inline constexpr uint32_t kBurnishedGoldHex  = 0xE0B458u; // Highlight Metallic
	inline constexpr uint32_t kWarmBronzeSelHex  = 0x8F6224u; // Warm Brass Selection (Replaces Neon Orange)
	inline constexpr uint32_t kAetherCyanHex     = 0x38E4FFu; // Arcane Glow (Primary)
	inline constexpr uint32_t kEmberAmberHex     = 0xFF8C24u; // Arcane Glow (Secondary / Steam)
	inline constexpr uint32_t kIvoryGoldHex      = 0xF5E6C8u; // Active Text (On Wood)
	inline constexpr uint32_t kMutedParchmentHex = 0xC2AE8Eu; // Legible Locked/Disabled Text (On Wood)
	inline constexpr uint32_t kSepiaInkHex       = 0x23170Eu; // Text (On Parchment)
	inline constexpr uint32_t kCrimsonElixirHex  = 0xD92B3Au; // Health Elixir Tube
	inline constexpr uint32_t kDarkShadowHex     = 0x0F0A08u; // Recessed Cavity / Tube Interior
} // namespace Palette

enum class EFFUIWidgetRole : uint8_t
{
	Preserve = 0,
	PanelMahogany,
	PanelSidebarWalnut,
	PanelAgedOak,
	ParchmentInset,
	HeaderBrassPlaque,
	SubHeaderBrassBar,
	InputWalnutField,
	TabInactive,
	TabActive,
	SelectionBrassGlow,
	BannerWarningParchment,
	KeepCourierCrest,
	GridAetherNotice,
	CoverBrassHatch,
	ButtonWoodBrass,
	InventorySlot,
	ProgressAether,
	ProgressEmber,
	ProgressHealthElixir,
	OverclockSlider,
	HotbarContainer,
	HotbarSlot,
	CompassAstrolabe,
	RadialWheel,
	GrimoireCatalog,
	DividerBrass,
	HeaderTextOnWood,
	BodyTextOnWood,
	BodyTextOnParchment,
	NumericCounterText
};

[[nodiscard]] inline bool ContainsCaseInsensitive(std::string_view Haystack, std::string_view Needle) noexcept
{
	if (Needle.empty())
	{
		return true;
	}
	if (Haystack.size() < Needle.size())
	{
		return false;
	}
	for (size_t i = 0; i <= Haystack.size() - Needle.size(); ++i)
	{
		bool bMatch = true;
		for (size_t j = 0; j < Needle.size(); ++j)
		{
			const char A = static_cast<char>(std::tolower(static_cast<unsigned char>(Haystack[i + j])));
			const char B = static_cast<char>(std::tolower(static_cast<unsigned char>(Needle[j])));
			if (A != B)
			{
				bMatch = false;
				break;
			}
		}
		if (bMatch)
		{
			return true;
		}
	}
	return false;
}

/**
 * Returns true when an image asset or widget name represents gameplay iconography,
 * minimap/world render targets, or existing custom FantisFactory UI art that must
 * NOT be replaced by generic wood/brass 9-slice backgrounds.
 */
[[nodiscard]] inline bool ShouldPreserveOriginalImage(
	std::string_view WidgetName,
	std::string_view ResourceName,
	std::string_view OuterClassName) noexcept
{
	// Preserve FantisFactory's own custom UI assets (Proclamation slides, Hub crystals, Aldric portraits)
	if (ContainsCaseInsensitive(ResourceName, "T_FF_Slide_")
		|| ContainsCaseInsensitive(ResourceName, "T_UI_Hub")
		|| ContainsCaseInsensitive(ResourceName, "T_UI_FF_")
		|| ContainsCaseInsensitive(ResourceName, "MI_FF_UI_")
		|| ContainsCaseInsensitive(ResourceName, "T_MI_FF_UI_"))
	{
		return true;
	}

	// Preserve all item, buildable, schematic, preview, glyph, banner, silhouette, and equipment icons
	if (ContainsCaseInsensitive(ResourceName, "T_Icon_")
		|| ContainsCaseInsensitive(ResourceName, "IconDesc_")
		|| ContainsCaseInsensitive(ResourceName, "Icon_")
		|| ContainsCaseInsensitive(ResourceName, "Silhouette")
		|| ContainsCaseInsensitive(WidgetName, "Icon")
		|| ContainsCaseInsensitive(WidgetName, "Preview")
		|| ContainsCaseInsensitive(WidgetName, "Thumbnail")
		|| ContainsCaseInsensitive(WidgetName, "Portrait")
		|| ContainsCaseInsensitive(WidgetName, "Silhouette")
		|| ContainsCaseInsensitive(WidgetName, "Pioneer")
		|| ContainsCaseInsensitive(WidgetName, "BannerImage")
		|| ContainsCaseInsensitive(WidgetName, "BuildingImage")
		|| ContainsCaseInsensitive(WidgetName, "ItemImage")
		|| ContainsCaseInsensitive(WidgetName, "RecipeImage")
		|| ContainsCaseInsensitive(WidgetName, "Glyph"))
	{
		return true;
	}

	// Preserve map, compass markers, foreground overlays/bezels, and video/media textures
	if (ContainsCaseInsensitive(WidgetName, "Minimap")
		|| ContainsCaseInsensitive(WidgetName, "MapImage")
		|| ContainsCaseInsensitive(WidgetName, "PlayerIcon")
		|| ContainsCaseInsensitive(WidgetName, "ScreenFrame")
		|| ContainsCaseInsensitive(WidgetName, "ScreenOverlay")
		|| ContainsCaseInsensitive(WidgetName, "ScreenShade")
		|| ContainsCaseInsensitive(WidgetName, "MetalModule")
		|| ContainsCaseInsensitive(WidgetName, "LightsOff")
		|| ContainsCaseInsensitive(WidgetName, "HoverOverlay")
		|| ContainsCaseInsensitive(WidgetName, "Shine")
		|| ContainsCaseInsensitive(WidgetName, "Arrow")
		|| ContainsCaseInsensitive(WidgetName, "Glow")
		|| ContainsCaseInsensitive(WidgetName, "Scanline")
		|| ContainsCaseInsensitive(WidgetName, "Glass")
		|| ContainsCaseInsensitive(WidgetName, "Vignette")
		|| ContainsCaseInsensitive(WidgetName, "Mask")
		|| ContainsCaseInsensitive(WidgetName, "BigSlot")
		|| ContainsCaseInsensitive(OuterClassName, "FFPresentationSlideWidget"))
	{
		return true;
	}

	return false;
}

[[nodiscard]] inline bool IsExplicitChromeImage(
	std::string_view WidgetName,
	std::string_view ResourceName) noexcept
{
	return ContainsCaseInsensitive(WidgetName, "Background")
		|| ContainsCaseInsensitive(WidgetName, "BG")
		|| ContainsCaseInsensitive(WidgetName, "Backdrop")
		|| ContainsCaseInsensitive(WidgetName, "Frame")
		|| ContainsCaseInsensitive(WidgetName, "Panel")
		|| ContainsCaseInsensitive(WidgetName, "Plate")
		|| ContainsCaseInsensitive(WidgetName, "Window")
		|| ContainsCaseInsensitive(WidgetName, "Slot")
		|| ContainsCaseInsensitive(WidgetName, "Hotbar")
		|| ContainsCaseInsensitive(WidgetName, "Wheel")
		|| ContainsCaseInsensitive(WidgetName, "Compass")
		|| ContainsCaseInsensitive(WidgetName, "Hazard")
		|| ContainsCaseInsensitive(WidgetName, "Stripe")
		|| ContainsCaseInsensitive(WidgetName, "Warning")
		|| ContainsCaseInsensitive(WidgetName, "Ship")
		|| ContainsCaseInsensitive(WidgetName, "Pod")
		|| ContainsCaseInsensitive(WidgetName, "Tab")
		|| ContainsCaseInsensitive(WidgetName, "Selection")
		|| ContainsCaseInsensitive(WidgetName, "Highlight")
		|| ContainsCaseInsensitive(WidgetName, "LockedPanel")
		|| ContainsCaseInsensitive(WidgetName, "OverclockPanelLocked")
		|| ContainsCaseInsensitive(ResourceName, "Background")
		|| ContainsCaseInsensitive(ResourceName, "Panel")
		|| ContainsCaseInsensitive(ResourceName, "OverclockPanelLocked")
		|| ContainsCaseInsensitive(ResourceName, "Hazard")
		|| ContainsCaseInsensitive(ResourceName, "Stripe")
		|| ContainsCaseInsensitive(ResourceName, "Pod")
		|| ContainsCaseInsensitive(ResourceName, "DropShip");
}

[[nodiscard]] inline bool IsNeutralGreyOrHarshOrangeOrWhite(
	const float R, const float G, const float B, const float A) noexcept
{
	if (A < 0.04f)
	{
		return false;
	}
	const float MaxC = (R > G) ? ((R > B) ? R : B) : ((G > B) ? G : B);
	const float MinC = (R < G) ? ((R < B) ? R : B) : ((G < B) ? G : B);
	const float Chroma = MaxC - MinC;
	// Neutral grey/charcoal/white (low chroma)
	if (Chroma < 0.09f)
	{
		return true;
	}
	// Vanilla Satisfactory FICSIT orange (#FA9549 -> linear ~0.95, 0.30, 0.06)
	if (R > 0.55f && G > 0.14f && G < 0.52f && B < 0.16f && (R - B) > 0.45f)
	{
		return true;
	}
	return false;
}

[[nodiscard]] inline FLinearRGBA EnforceLegibleTextColorOnWood(
	const float R, const float G, const float B, const float A, const bool bIsLockedHint) noexcept
{
	const float Luma = 0.2126f * R + 0.7152f * G + 0.0722f * B;
	if (bIsLockedHint)
	{
		if (Luma < 0.42f || A < 0.80f)
		{
			return HexToLinearRGBA(Palette::kMutedParchmentHex, 0.92f);
		}
		return FLinearRGBA{R, G, B, (A < 0.85f) ? 0.90f : A};
	}
	// Active/standard text on dark wood: lift dark greys/charcoal to Ivory Gold
	if (Luma < 0.35f || (A < 0.75f && A > 0.05f))
	{
		return HexToLinearRGBA(Palette::kIvoryGoldHex, 1.0f);
	}
	return HexToLinearRGBA(Palette::kIvoryGoldHex, 1.0f);
}

[[nodiscard]] inline std::string_view NormalizeFantasyHeaderText(std::string_view InText) noexcept
{
	if (ContainsCaseInsensitive(InText, "PROJECT ASSEMBLY"))
	{
		return "THE GREAT WORK";
	}
	if (ContainsCaseInsensitive(InText, "THE GREAT WORK") && ContainsCaseInsensitive(InText, "SPIRE"))
	{
		return "THE GREAT WORK";
	}
	if (ContainsCaseInsensitive(InText, "SPACE ELEVATOR"))
	{
		return "SPIRE OF ASCENSION";
	}
	if (ContainsCaseInsensitive(InText, "HUB TERMINAL") || InText == "HUB")
	{
		return "THE KEEP";
	}
	if (InText == "MAM" || ContainsCaseInsensitive(InText, "MOLECULAR ANALYSIS MACHINE"))
	{
		return "SCHOLAR'S STUDY";
	}
	if (ContainsCaseInsensitive(InText, "FICSIT AWESOME") || ContainsCaseInsensitive(InText, "AWESOME SHOP"))
	{
		return "Guild Shop";
	}
	if (ContainsCaseInsensitive(InText, "AWESOME SINK"))
	{
		return "TRIBUTE KILN";
	}
	return {};
}

[[nodiscard]] inline bool IsOverlayHitboxButtonName(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	if (ContainsCaseInsensitive(WidgetName, "ShopItemButton")
		|| ContainsCaseInsensitive(WidgetName, "AddToCart")
		|| ContainsCaseInsensitive(WidgetName, "AddToFav")
		|| ContainsCaseInsensitive(WidgetName, "CartGamepad")
		|| ContainsCaseInsensitive(WidgetName, "FavGamepad"))
	{
		return true;
	}
	if ((ContainsCaseInsensitive(OuterClassName, "ResourceSinkShop_CategoryButtons")
		|| ContainsCaseInsensitive(OuterClassName, "BPW_Hub_TierButton")
		|| ContainsCaseInsensitive(OuterClassName, "BPW_Hub_SchematicButton"))
		&& ContainsCaseInsensitive(WidgetName, "mButton"))
	{
		return true;
	}
	return false;
}

[[nodiscard]] inline bool IsDividerWidgetName(std::string_view WidgetName) noexcept
{
	return ContainsCaseInsensitive(WidgetName, "Divider")
		|| ContainsCaseInsensitive(WidgetName, "Separator")
		|| ContainsCaseInsensitive(WidgetName, "SplitLine")
		|| ContainsCaseInsensitive(WidgetName, "HorizontalLine");
}

/**
 * Returns true if the widget or its owning class represents a thermal, steam,
 * smelting, or fuel-burning process that should use Ember Amber (#FF8C24) instead
 * of Aether Cyan (#38E4FF).
 */
[[nodiscard]] inline bool IsSteamOrThermalContext(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	static constexpr std::array<std::string_view, 12> kThermalKeywords = {
		"Smelter", "Foundry", "Boiler", "Turbine", "Generator", "Burner",
		"Kiln", "Bloomery", "Heat", "Steam", "Fuel", "Temperature"
	};
	for (const std::string_view Kw : kThermalKeywords)
	{
		if (ContainsCaseInsensitive(WidgetName, Kw) || ContainsCaseInsensitive(OuterClassName, Kw))
		{
			return true;
		}
	}
	return false;
}

/**
 * Classifies a UImage widget's visual role. Strictly preserves any UImage that
 * is not explicitly chrome/background/divider/slot/wheel so dynamic icon and
 * building preview brushes are never 9-sliced or distorted.
 */
[[nodiscard]] inline EFFUIWidgetRole ClassifyImageRole(
	std::string_view WidgetName,
	std::string_view OuterClassName,
	std::string_view ResourceName) noexcept
{
	if (ShouldPreserveOriginalImage(WidgetName, ResourceName, OuterClassName))
	{
		return EFFUIWidgetRole::Preserve;
	}

	if (IsDividerWidgetName(WidgetName))
	{
		return EFFUIWidgetRole::DividerBrass;
	}

	if (!IsExplicitChromeImage(WidgetName, ResourceName))
	{
		return EFFUIWidgetRole::Preserve;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Hotbar")
		|| ContainsCaseInsensitive(WidgetName, "Hotbar"))
	{
		if (ContainsCaseInsensitive(WidgetName, "Slot") || ContainsCaseInsensitive(OuterClassName, "HotbarEntry"))
		{
			return EFFUIWidgetRole::HotbarSlot;
		}
		return EFFUIWidgetRole::HotbarContainer;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Compass"))
	{
		return EFFUIWidgetRole::CompassAstrolabe;
	}

	if (ContainsCaseInsensitive(OuterClassName, "RadialMenu"))
	{
		return EFFUIWidgetRole::RadialWheel;
	}

	if (ContainsCaseInsensitive(OuterClassName, "InventorySlot")
		|| ContainsCaseInsensitive(WidgetName, "SlotBackground")
		|| ContainsCaseInsensitive(WidgetName, "InventorySlot"))
	{
		return EFFUIWidgetRole::InventorySlot;
	}

	if (ContainsCaseInsensitive(WidgetName, "LockedPanel")
		|| ContainsCaseInsensitive(WidgetName, "OverclockPanelLocked")
		|| ContainsCaseInsensitive(ResourceName, "OverclockPanelLocked"))
	{
		return EFFUIWidgetRole::CoverBrassHatch;
	}

	if (ContainsCaseInsensitive(WidgetName, "Hazard")
		|| ContainsCaseInsensitive(WidgetName, "Stripe")
		|| ContainsCaseInsensitive(ResourceName, "Hazard")
		|| ContainsCaseInsensitive(ResourceName, "Stripe")
		|| ContainsCaseInsensitive(OuterClassName, "Warning"))
	{
		return EFFUIWidgetRole::BannerWarningParchment;
	}

	if (ContainsCaseInsensitive(OuterClassName, "ShipAway")
		|| ContainsCaseInsensitive(ResourceName, "DropShip")
		|| ContainsCaseInsensitive(ResourceName, "Pod")
		|| ContainsCaseInsensitive(WidgetName, "ShipImage"))
	{
		return EFFUIWidgetRole::KeepCourierCrest;
	}

	if (ContainsCaseInsensitive(OuterClassName, "PowerCircuit")
		|| ContainsCaseInsensitive(OuterClassName, "PowerStorage")
		|| ContainsCaseInsensitive(OuterClassName, "PowerPole")
		|| ContainsCaseInsensitive(OuterClassName, "AlienPower"))
	{
		return EFFUIWidgetRole::GridAetherNotice;
	}

	if (ContainsCaseInsensitive(WidgetName, "Selection")
		|| ContainsCaseInsensitive(WidgetName, "Highlight"))
	{
		return EFFUIWidgetRole::SelectionBrassGlow;
	}

	if (ContainsCaseInsensitive(OuterClassName, "SlidingTabs")
		|| ContainsCaseInsensitive(WidgetName, "TabBackground"))
	{
		return EFFUIWidgetRole::TabInactive;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Subcategory")
		|| ContainsCaseInsensitive(OuterClassName, "SubCategory")
		|| ContainsCaseInsensitive(WidgetName, "SubHeader"))
	{
		return EFFUIWidgetRole::SubHeaderBrassBar;
	}

	if (ContainsCaseInsensitive(WidgetName, "Title")
		|| ContainsCaseInsensitive(WidgetName, "Header")
		|| ContainsCaseInsensitive(WidgetName, "WindowTitle"))
	{
		return EFFUIWidgetRole::HeaderBrassPlaque;
	}

	if (ContainsCaseInsensitive(WidgetName, "Parchment")
		|| ContainsCaseInsensitive(WidgetName, "DescriptionBackground"))
	{
		return EFFUIWidgetRole::ParchmentInset;
	}

	if (ContainsCaseInsensitive(WidgetName, "Sidebar")
		|| ContainsCaseInsensitive(WidgetName, "LeftPanel")
		|| ContainsCaseInsensitive(WidgetName, "CategoryList")
		|| ContainsCaseInsensitive(WidgetName, "MessageList"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Tooltip")
		|| ContainsCaseInsensitive(OuterClassName, "InfoBox")
		|| ContainsCaseInsensitive(OuterClassName, "CostInfo")
		|| ContainsCaseInsensitive(OuterClassName, "PayOff")
		|| ContainsCaseInsensitive(OuterClassName, "PlayerInventory")
		|| ContainsCaseInsensitive(WidgetName, "SubPanel")
		|| ContainsCaseInsensitive(WidgetName, "AlternateContentBackground"))
	{
		return EFFUIWidgetRole::PanelAgedOak;
	}

	return EFFUIWidgetRole::PanelMahogany;
}

/**
 * Classifies a structural container/border/progress/text widget's visual role.
 */
[[nodiscard]] inline EFFUIWidgetRole ClassifyWidgetRole(
	std::string_view WidgetName,
	std::string_view OuterClassName,
	std::string_view ResourceName) noexcept
{
	if (ShouldPreserveOriginalImage(WidgetName, ResourceName, OuterClassName))
	{
		return EFFUIWidgetRole::Preserve;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_PlayerHealthBar")
		|| ContainsCaseInsensitive(WidgetName, "HealthProgress")
		|| ContainsCaseInsensitive(WidgetName, "HealthBar"))
	{
		return EFFUIWidgetRole::ProgressHealthElixir;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Hotbar")
		|| ContainsCaseInsensitive(WidgetName, "Hotbar"))
	{
		if (ContainsCaseInsensitive(WidgetName, "Slot") || ContainsCaseInsensitive(OuterClassName, "HotbarEntry"))
		{
			return EFFUIWidgetRole::HotbarSlot;
		}
		return EFFUIWidgetRole::HotbarContainer;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Compass"))
	{
		return EFFUIWidgetRole::CompassAstrolabe;
	}

	if (ContainsCaseInsensitive(OuterClassName, "RadialMenu"))
	{
		return EFFUIWidgetRole::RadialWheel;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Tooltip")
		|| ContainsCaseInsensitive(OuterClassName, "InfoBox")
		|| ContainsCaseInsensitive(OuterClassName, "CostInfo")
		|| ContainsCaseInsensitive(OuterClassName, "PayOff")
		|| ContainsCaseInsensitive(OuterClassName, "PlayerInventory")
		|| ContainsCaseInsensitive(WidgetName, "SubPanel")
		|| ContainsCaseInsensitive(WidgetName, "AlternateContentBackground"))
	{
		return EFFUIWidgetRole::PanelAgedOak;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_BuildMenu"))
	{
		return EFFUIWidgetRole::GrimoireCatalog;
	}

	if (ContainsCaseInsensitive(WidgetName, "LockedPanel")
		|| ContainsCaseInsensitive(WidgetName, "OverclockPanelLocked")
		|| ContainsCaseInsensitive(ResourceName, "OverclockPanelLocked"))
	{
		return EFFUIWidgetRole::CoverBrassHatch;
	}

	if (ContainsCaseInsensitive(WidgetName, "OverclockSlider")
		|| (ContainsCaseInsensitive(OuterClassName, "Widget_Overclock")
			&& ContainsCaseInsensitive(WidgetName, "Slider")))
	{
		return EFFUIWidgetRole::OverclockSlider;
	}

	if (ContainsCaseInsensitive(OuterClassName, "InventorySlot")
		|| ContainsCaseInsensitive(WidgetName, "SlotBackground")
		|| ContainsCaseInsensitive(WidgetName, "InventorySlot"))
	{
		return EFFUIWidgetRole::InventorySlot;
	}

	if (ContainsCaseInsensitive(WidgetName, "ProgressBar")
		|| ContainsCaseInsensitive(OuterClassName, "ProgressBar"))
	{
		return IsSteamOrThermalContext(WidgetName, OuterClassName)
			? EFFUIWidgetRole::ProgressEmber
			: EFFUIWidgetRole::ProgressAether;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Warning")
		|| ContainsCaseInsensitive(WidgetName, "Warning")
		|| ContainsCaseInsensitive(WidgetName, "Hazard"))
	{
		return EFFUIWidgetRole::BannerWarningParchment;
	}

	if (ContainsCaseInsensitive(WidgetName, "Search")
		|| ContainsCaseInsensitive(OuterClassName, "QuickSearch")
		|| ContainsCaseInsensitive(OuterClassName, "ComboboxSearch"))
	{
		return EFFUIWidgetRole::InputWalnutField;
	}

	if (ContainsCaseInsensitive(OuterClassName, "SlidingTabs")
		|| ContainsCaseInsensitive(WidgetName, "TabBackground"))
	{
		return EFFUIWidgetRole::TabInactive;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Subcategory")
		|| ContainsCaseInsensitive(OuterClassName, "SubCategory")
		|| ContainsCaseInsensitive(WidgetName, "SubHeader"))
	{
		return EFFUIWidgetRole::SubHeaderBrassBar;
	}

	if (ContainsCaseInsensitive(WidgetName, "Title")
		|| ContainsCaseInsensitive(WidgetName, "Header")
		|| ContainsCaseInsensitive(WidgetName, "WindowTitle"))
	{
		return EFFUIWidgetRole::HeaderBrassPlaque;
	}

	if (ContainsCaseInsensitive(WidgetName, "Parchment")
		|| ContainsCaseInsensitive(WidgetName, "DescriptionBackground"))
	{
		return EFFUIWidgetRole::ParchmentInset;
	}

	if (ContainsCaseInsensitive(WidgetName, "Sidebar")
		|| ContainsCaseInsensitive(WidgetName, "LeftPanel")
		|| ContainsCaseInsensitive(WidgetName, "CategoryList")
		|| ContainsCaseInsensitive(WidgetName, "TierList")
		|| ContainsCaseInsensitive(WidgetName, "MessageList"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Tooltip")
		|| ContainsCaseInsensitive(OuterClassName, "InfoBox")
		|| ContainsCaseInsensitive(OuterClassName, "CostInfo")
		|| ContainsCaseInsensitive(OuterClassName, "PayOff")
		|| ContainsCaseInsensitive(OuterClassName, "PlayerInventory")
		|| ContainsCaseInsensitive(WidgetName, "SubPanel")
		|| ContainsCaseInsensitive(WidgetName, "AlternateContentBackground"))
	{
		return EFFUIWidgetRole::PanelAgedOak;
	}

	if (ContainsCaseInsensitive(WidgetName, "Background")
		|| ContainsCaseInsensitive(WidgetName, "Window")
		|| ContainsCaseInsensitive(OuterClassName, "Widget_Window"))
	{
		return EFFUIWidgetRole::PanelMahogany;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Button")
		|| ContainsCaseInsensitive(WidgetName, "Button"))
	{
		return EFFUIWidgetRole::ButtonWoodBrass;
	}

	return EFFUIWidgetRole::PanelMahogany;
}

} // namespace FantisFactoryUI
