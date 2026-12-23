#pragma once

#include <array>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <string>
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
	if (ContainsCaseInsensitive(ResourceName, "T_Icon_HC_")
		|| ContainsCaseInsensitive(ResourceName, "T_Icon_Mono_")
		|| ContainsCaseInsensitive(ResourceName, "T_Icon_")
		|| ContainsCaseInsensitive(ResourceName, "T_FF_Tape_")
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
	// Active/standard text on dark wood: lift dark text, low-opacity text, neutral greys/whites,
	// and harsh FICSIT orange (#FA9549) to Ivory Gold; preserve chromatic high-luma semantic colors.
	if (Luma < 0.35f || (A < 0.75f && A > 0.05f) || IsNeutralGreyOrHarshOrangeOrWhite(R, G, B, A))
	{
		return HexToLinearRGBA(Palette::kIvoryGoldHex, 1.0f);
	}
	return FLinearRGBA{R, G, B, (A > 0.05f && A < 0.90f) ? 0.90f : A};
}

[[nodiscard]] inline std::string_view TrimAsciiWhitespace(std::string_view Input) noexcept
{
	size_t Start = 0;
	while (Start < Input.size() && std::isspace(static_cast<unsigned char>(Input[Start])) != 0)
	{
		++Start;
	}
	size_t End = Input.size();
	while (End > Start && std::isspace(static_cast<unsigned char>(Input[End - 1])) != 0)
	{
		--End;
	}
	return Input.substr(Start, End - Start);
}

[[nodiscard]] inline bool EqualsIgnoreCase(std::string_view A, std::string_view B) noexcept
{
	if (A.size() != B.size())
	{
		return false;
	}
	for (size_t i = 0; i < A.size(); ++i)
	{
		if (std::tolower(static_cast<unsigned char>(A[i])) != std::tolower(static_cast<unsigned char>(B[i])))
		{
			return false;
		}
	}
	return true;
}

[[nodiscard]] inline bool IsAllCapsAscii(std::string_view Input) noexcept
{
	bool bHasAlpha = false;
	for (const char Ch : Input)
	{
		const unsigned char UCh = static_cast<unsigned char>(Ch);
		if (std::isalpha(UCh) != 0)
		{
			bHasAlpha = true;
			if (std::islower(UCh) != 0)
			{
				return false;
			}
		}
	}
	return bHasAlpha;
}

[[nodiscard]] inline std::string_view NormalizeFantasyHeaderText(std::string_view InText) noexcept
{
	const std::string_view T = TrimAsciiWhitespace(InText);
	if (T.empty() || T.size() > 64)
	{
		return {};
	}
	const bool bAllCaps = IsAllCapsAscii(T);

	if (EqualsIgnoreCase(T, "MAM")
		|| EqualsIgnoreCase(T, "M.A.M.")
		|| EqualsIgnoreCase(T, "M.A.M")
		|| EqualsIgnoreCase(T, "MOLECULAR ANALYSIS MACHINE"))
	{
		return bAllCaps ? std::string_view("SCHOLAR'S STUDY") : std::string_view("Scholar's Study");
	}
	if (EqualsIgnoreCase(T, "HARD DRIVE LIBRARY"))
	{
		return bAllCaps ? std::string_view("CIPHER-SLATE ARCHIVE") : std::string_view("Cipher-Slate Archive");
	}
	if (EqualsIgnoreCase(T, "HARD DRIVE SCANNER") || EqualsIgnoreCase(T, "SCAN HARD DRIVE"))
	{
		return bAllCaps ? std::string_view("DECIPHER CIPHER-SLATE") : std::string_view("Decipher Cipher-Slate");
	}
	if (EqualsIgnoreCase(T, "PROJECT ASSEMBLY"))
	{
		return bAllCaps ? std::string_view("THE GREAT WORK") : std::string_view("The Great Work");
	}
	if (EqualsIgnoreCase(T, "THE GREAT WORK - SPIRE OF ASCENSION")
		|| EqualsIgnoreCase(T, "THE GREAT WORK \xE2\x80\x94 SPIRE OF ASCENSION"))
	{
		return "THE GREAT WORK";
	}
	if (EqualsIgnoreCase(T, "OBJECTIVE: BUILD SPACE ELEVATOR")
		|| EqualsIgnoreCase(T, "OBJECTIVE: BUILD THE SPACE ELEVATOR"))
	{
		return bAllCaps
			? std::string_view("OBJECTIVE: BUILD THE SPIRE OF ASCENSION")
			: std::string_view("Objective: Build the Spire of Ascension");
	}
	if (EqualsIgnoreCase(T, "BUILD SPACE ELEVATOR")
		|| EqualsIgnoreCase(T, "BUILD THE SPACE ELEVATOR"))
	{
		return bAllCaps
			? std::string_view("BUILD THE SPIRE OF ASCENSION")
			: std::string_view("Build the Spire of Ascension");
	}
	if (EqualsIgnoreCase(T, "SPACE ELEVATOR"))
	{
		return bAllCaps ? std::string_view("SPIRE OF ASCENSION") : std::string_view("Spire of Ascension");
	}
	if (EqualsIgnoreCase(T, "FICSIT TOILET")
		|| EqualsIgnoreCase(T, "HUB TOILET")
		|| EqualsIgnoreCase(T, "TOILET"))
	{
		return bAllCaps ? std::string_view("VOID PRIVY") : std::string_view("Void Privy");
	}
	if (EqualsIgnoreCase(T, "HUB TERMINAL")
		|| EqualsIgnoreCase(T, "HUB")
		|| EqualsIgnoreCase(T, "THE HUB"))
	{
		return bAllCaps ? std::string_view("THE KEEP") : std::string_view("The Keep");
	}
	if (EqualsIgnoreCase(T, "AWESOME SINK") || EqualsIgnoreCase(T, "FICSIT AWESOME SINK"))
	{
		return bAllCaps ? std::string_view("TRIBUTE KILN") : std::string_view("Guild Tribute Kiln");
	}
	if (EqualsIgnoreCase(T, "AWESOME SHOP")
		|| EqualsIgnoreCase(T, "FICSIT AWESOME SHOP")
		|| EqualsIgnoreCase(T, "FICSIT AWESOME SH"))
	{
		return "Guild Shop";
	}
	if (EqualsIgnoreCase(T, "PRINTABLE COUPONS"))
	{
		return bAllCaps ? std::string_view("PRINTABLE WRITS") : std::string_view("Printable Writs");
	}
	if (EqualsIgnoreCase(T, "PRINT COUPON"))
	{
		return bAllCaps ? std::string_view("ISSUE WRIT") : std::string_view("Issue Writ");
	}
	if (EqualsIgnoreCase(T, "FICSIT COUPON"))
	{
		return bAllCaps ? std::string_view("GUILD WRIT") : std::string_view("Guild Writ");
	}
	if (EqualsIgnoreCase(T, "THROUGHPUT MONITOR"))
	{
		return bAllCaps ? std::string_view("BRASS TALLY CHRONOMETER") : std::string_view("Brass Tally Chronometer");
	}
	if (EqualsIgnoreCase(T, "DIMENSIONAL DEPOT") || EqualsIgnoreCase(T, "DIMENSIONAL DEPOT UPLOADER"))
	{
		return bAllCaps ? std::string_view("DIMENSIONAL RIFT VAULT") : std::string_view("Dimensional Rift Vault");
	}
	if (EqualsIgnoreCase(T, "DROP POD") || EqualsIgnoreCase(T, "CRASH SITE"))
	{
		return bAllCaps ? std::string_view("FALLEN GUILD VESSEL") : std::string_view("Fallen Guild Vessel");
	}
	if (EqualsIgnoreCase(T, "PORTABLE MINER"))
	{
		return bAllCaps ? std::string_view("HAND DREDGE RIG") : std::string_view("Hand Dredge Rig");
	}
	if (EqualsIgnoreCase(T, "GOLDEN FACTORY CART")
		|| EqualsIgnoreCase(T, "GOLDEN FACTORY CART\xE2\x84\xA2")
		|| EqualsIgnoreCase(T, "GOLDEN FICSIT FACTORY CART")
		|| EqualsIgnoreCase(T, "GOLDEN FICSIT FACTORY CART\xE2\x84\xA2"))
	{
		return bAllCaps ? std::string_view("GILDED CLOCKWORK AUTOMATON") : std::string_view("Gilded Clockwork Automaton");
	}
	if (EqualsIgnoreCase(T, "FACTORY CART")
		|| EqualsIgnoreCase(T, "FACTORY CART\xE2\x84\xA2")
		|| EqualsIgnoreCase(T, "FICSIT FACTORY CART")
		|| EqualsIgnoreCase(T, "FICSIT FACTORY CART\xE2\x84\xA2"))
	{
		return bAllCaps ? std::string_view("CLOCKWORK AUTOMATON") : std::string_view("Clockwork Automaton");
	}
	if (EqualsIgnoreCase(T, "CYBER WAGON") || EqualsIgnoreCase(T, "CYBERWAGON"))
	{
		return bAllCaps ? std::string_view("GUILD TIMBER WAGON") : std::string_view("Guild Timber Wagon");
	}
	if (EqualsIgnoreCase(T, "PERSONNEL ELEVATOR"))
	{
		return bAllCaps ? std::string_view("CLOCKWORK PERSONNEL LIFT") : std::string_view("Clockwork Personnel Lift");
	}
	if (EqualsIgnoreCase(T, "SELECT PORTAL"))
	{
		return bAllCaps ? std::string_view("SELECT ASTRAL GATE") : std::string_view("Select Astral Gate");
	}
	if (EqualsIgnoreCase(T, "MAIN PORTAL"))
	{
		return bAllCaps ? std::string_view("MAIN ASTRAL GATE") : std::string_view("Main Astral Gate");
	}
	if (EqualsIgnoreCase(T, "PORTAL"))
	{
		return bAllCaps ? std::string_view("ASTRAL GATE") : std::string_view("Astral Gate");
	}
	if (EqualsIgnoreCase(T, "GEOTHERMAL GENERATOR"))
	{
		return bAllCaps ? std::string_view("GEOTHERMAL VENT TAP") : std::string_view("Geothermal Vent Tap");
	}
	if (EqualsIgnoreCase(T, "TRAIN STATION"))
	{
		return bAllCaps ? std::string_view("GRAND RAILWAY TERMINAL") : std::string_view("Grand Railway Terminal");
	}
	if (EqualsIgnoreCase(T, "DRONE PORT"))
	{
		return bAllCaps ? std::string_view("ARCANE FAMILIAR ROOKERY") : std::string_view("Arcane Familiar Rookery");
	}
	if (EqualsIgnoreCase(T, "RADAR TOWER"))
	{
		return bAllCaps ? std::string_view("ASTRAL SCRYING SPIRE") : std::string_view("Astral Scrying Spire");
	}
	if (EqualsIgnoreCase(T, "ALIEN POWER AUGMENTER"))
	{
		return bAllCaps ? std::string_view("ASTRAL LEY-LINE AUGMENTER") : std::string_view("Astral Ley-Line Augmenter");
	}
	if (EqualsIgnoreCase(T, "BLUEPRINT DESIGNER") || EqualsIgnoreCase(T, "BLUEPRINT DESIGNER MK.1"))
	{
		return bAllCaps ? std::string_view("GUILD DRAFTING PAVILION") : std::string_view("Guild Drafting Pavilion");
	}
	if (EqualsIgnoreCase(T, "BLUEPRINT DESIGNER MK.2"))
	{
		return bAllCaps ? std::string_view("GRAND DRAFTING HALL MK.2") : std::string_view("Grand Drafting Hall Mk.2");
	}
	if (EqualsIgnoreCase(T, "BLUEPRINT DESIGNER MK.3"))
	{
		return bAllCaps ? std::string_view("GRAND DRAFTING BASILICA MK.3") : std::string_view("Grand Drafting Basilica Mk.3");
	}
	if (EqualsIgnoreCase(T, "CRAFT BENCH"))
	{
		return bAllCaps ? std::string_view("STONE WORKBENCH") : std::string_view("Stone Workbench");
	}
	if (EqualsIgnoreCase(T, "EQUIPMENT WORKSHOP"))
	{
		return bAllCaps ? std::string_view("TIMBER WORKSHOP") : std::string_view("Timber Workshop");
	}
	if (EqualsIgnoreCase(T, "TRUCK STATION"))
	{
		return bAllCaps ? std::string_view("COACH DEPOT") : std::string_view("Coach Depot");
	}
	if (EqualsIgnoreCase(T, "LIGHTS CONTROL PANEL"))
	{
		return bAllCaps ? std::string_view("LANTERN DIMMING SWITCHBOARD") : std::string_view("Lantern Dimming Switchboard");
	}
	if (EqualsIgnoreCase(T, "POWER POLE"))
	{
		return bAllCaps ? std::string_view("LANTERN CONDUIT POST") : std::string_view("Lantern Conduit Post");
	}
	if (EqualsIgnoreCase(T, "POWER STORAGE"))
	{
		return bAllCaps ? std::string_view("AETHER CAPACITOR") : std::string_view("Aether Capacitor");
	}
	if (EqualsIgnoreCase(T, "PRIORITY POWER SWITCH"))
	{
		return bAllCaps ? std::string_view("PRIORITY CUT-OFF LEVER") : std::string_view("Priority Cut-Off Lever");
	}
	if (EqualsIgnoreCase(T, "POWER SWITCH"))
	{
		return bAllCaps ? std::string_view("CONDUIT CUT-OFF LEVER") : std::string_view("Conduit Cut-Off Lever");
	}
	if (EqualsIgnoreCase(T, "FICSMAS ADVENT CALENDAR")
		|| EqualsIgnoreCase(T, "FICSMAS CALENDAR")
		|| EqualsIgnoreCase(T, "FICSMAS"))
	{
		return bAllCaps ? std::string_view("SOLSTICE ADVENT CALENDAR") : std::string_view("Solstice Advent Calendar");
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
		if (ContainsCaseInsensitive(WidgetName, "CompassLine")
			|| ContainsCaseInsensitive(WidgetName, "Visor")
			|| ContainsCaseInsensitive(ResourceName, "CompassLine")
			|| ContainsCaseInsensitive(ResourceName, "Visor"))
		{
			return EFFUIWidgetRole::Preserve;
		}
		return EFFUIWidgetRole::CompassAstrolabe;
	}

	if (ContainsCaseInsensitive(OuterClassName, "RadialMenu"))
	{
		if (ContainsCaseInsensitive(OuterClassName, "RadialMenuButton")
			|| ContainsCaseInsensitive(WidgetName, "Selection")
			|| ContainsCaseInsensitive(WidgetName, "Button")
			|| ContainsCaseInsensitive(ResourceName, "Radial_Circle")
			|| ContainsCaseInsensitive(ResourceName, "Material"))
		{
			return EFFUIWidgetRole::Preserve;
		}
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
		if (ContainsCaseInsensitive(WidgetName, "CompassLine")
			|| ContainsCaseInsensitive(WidgetName, "Visor")
			|| ContainsCaseInsensitive(ResourceName, "CompassLine")
			|| ContainsCaseInsensitive(ResourceName, "Visor"))
		{
			return EFFUIWidgetRole::Preserve;
		}
		return EFFUIWidgetRole::CompassAstrolabe;
	}

	if (ContainsCaseInsensitive(OuterClassName, "RadialMenu"))
	{
		if (ContainsCaseInsensitive(OuterClassName, "RadialMenuButton")
			|| ContainsCaseInsensitive(WidgetName, "Selection")
			|| ContainsCaseInsensitive(WidgetName, "Button")
			|| ContainsCaseInsensitive(ResourceName, "Radial_Circle")
			|| ContainsCaseInsensitive(ResourceName, "Material"))
		{
			return EFFUIWidgetRole::Preserve;
		}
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

[[nodiscard]] inline bool IsWordCharAscii(const char Ch) noexcept
{
	return std::isalnum(static_cast<unsigned char>(Ch)) != 0 || Ch == '_';
}

inline bool ReplacePhraseCaseInsensitive(
	std::string& InOutText,
	std::string_view Needle,
	std::string_view Replacement,
	std::string_view SkipIfPrecededBy = {},
	bool bRequireWordBoundary = false)
{
	if (Needle.empty() || InOutText.size() < Needle.size())
	{
		return false;
	}
	bool bChanged = false;
	size_t SearchPos = 0;
	while (SearchPos + Needle.size() <= InOutText.size())
	{
		bool bMatch = true;
		for (size_t j = 0; j < Needle.size(); ++j)
		{
			const char A = static_cast<char>(std::tolower(static_cast<unsigned char>(InOutText[SearchPos + j])));
			const char B = static_cast<char>(std::tolower(static_cast<unsigned char>(Needle[j])));
			if (A != B)
			{
				bMatch = false;
				break;
			}
		}
		if (!bMatch)
		{
			++SearchPos;
			continue;
		}
		if (bRequireWordBoundary)
		{
			const bool bLeftOk = (SearchPos == 0) || !IsWordCharAscii(InOutText[SearchPos - 1]);
			const size_t AfterIdx = SearchPos + Needle.size();
			const bool bRightOk = (AfterIdx >= InOutText.size()) || !IsWordCharAscii(InOutText[AfterIdx]);
			if (!bLeftOk || !bRightOk)
			{
				SearchPos += 1;
				continue;
			}
		}
		if (!SkipIfPrecededBy.empty() && SearchPos >= SkipIfPrecededBy.size())
		{
			const std::string_view PrevSlice(InOutText.data() + SearchPos - SkipIfPrecededBy.size(), SkipIfPrecededBy.size());
			if (EqualsIgnoreCase(PrevSlice, SkipIfPrecededBy))
			{
				SearchPos += Needle.size();
				continue;
			}
		}
		InOutText.replace(SearchPos, Needle.size(), Replacement);
		SearchPos += Replacement.size();
		bChanged = true;
	}
	return bChanged;
}

/**
 * Rewrites sci-fi FICSIT Project Assembly Launcher labels and dynamic step instructions
 * into Arcane Spire Ascension Console fantasy prose while preserving numerals and codes.
 * Strictly idempotent so per-frame UI ticks never double-prefix replacements.
 */
[[nodiscard]] inline std::string RewriteProjectAssemblyLaunchText(std::string_view Input)
{
	const std::string_view Trimmed = TrimAsciiWhitespace(Input);
	if (Trimmed.empty())
	{
		return std::string(Input);
	}

	struct FExactRule
	{
		std::string_view Match;
		std::string_view Output;
	};
	static constexpr std::array<FExactRule, 24> kExactRules = {{
		{ "FICSIT Project Assembly Launcher", "Arcane Spire Ascension Console" },
		{ "Project Assembly Launcher", "Arcane Spire Ascension Console" },
		{ "CURRENT INSTRUCTION:", "CURRENT RITE:" },
		{ "CURRENT INSTRUCTION", "CURRENT RITE" },
		{ "Wipe Windows", "Dust the Grimoires" },
		{ "Check Oil", "Feed the Familiar" },
		{ "Heat Seats", "Warm the Wizard's Tea" },
		{ "Windows Wiped", "Grimoires Dusted" },
		{ "Oil Checked", "Familiar Fed" },
		{ "Seats Heated", "Wizard's Tea Warmed" },
		{ "Stabilizers", "Ley-Line Stabilizers" },
		{ "Fuel Injection Level", "Aether Flow Attunement" },
		{ "Gyroscopic Balancers", "Harmonic Conduits" },
		{ "Balancers", "Harmonic Conduits" },
		{ "Bus Selector", "Ward Seals" },
		{ "LAUNCH", "ASCEND" },
		{ "Launch Project Assembly", "Ascend the Spire" },
		{ "Finalizing Preparations...", "Harmonizing Celestial Wards..." },
		{ "Finalizing Preparations", "Harmonizing Celestial Wards..." },
		{ "Preparations complete.", "All Wards Harmonized — Pull the Lever." },
		{ "Preparations Complete!", "All Wards Harmonized — Pull the Lever" },
		{ "Preparations Complete", "All Wards Harmonized — Pull the Lever" },
		{ "Pull Lever", "Pull the Ascension Lever" },
		{ "Pull Launch Lever", "Pull the Ascension Lever" },
	}};
	if (EqualsIgnoreCase(Trimmed, "Pull the Launch Lever"))
	{
		return "Pull the Ascension Lever";
	}
	for (const FExactRule& Rule : kExactRules)
	{
		if (EqualsIgnoreCase(Trimmed, Rule.Match))
		{
			return std::string(Rule.Output);
		}
	}

	std::string Out(Input);
	bool bModified = false;
	bModified |= ReplacePhraseCaseInsensitive(Out, "FICSIT Project Assembly Launcher", "Arcane Spire Ascension Console");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Project Assembly Launcher", "Arcane Spire Ascension Console");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Launch Project Assembly", "Ascend the Spire");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Project Assembly Launched", "The Great Work Ascends");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Pioneer purpose concluded", "Apprentice's Great Rite Concluded");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Project Assembly", "The Great Work");
	bModified |= ReplacePhraseCaseInsensitive(Out, "FICSIT", "Arcane Guild", {}, true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Wipe Windows", "Dust the Grimoires");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Check Oil", "Feed the Familiar");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Heat Seats", "Warm the Wizard's Tea");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Windows Wiped", "Grimoires Dusted");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Wiping Windows", "Dusting Grimoires");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Oil Checked", "Familiar Fed");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Checking Oil", "Feeding Familiar");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Seats Heated", "Wizard's Tea Warmed");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Heating Seats", "Warming Wizard's Tea");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Fuel Injection Level", "Aether Flow Attunement");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Fuel Injection", "Aether Flow");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Stabilizers", "Ley-Line Stabilizers", "Ley-Line ");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Stabilizer", "Ley-Line Stabilizer", "Ley-Line ", true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Thrusters", "Ley-Line Conduits", "Ley-Line ");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Thruster", "Ley-Line Conduit", "Ley-Line ", true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Gyroscopic Balancers", "Harmonic Conduits");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Gyroscopic Balancer", "Harmonic Conduit");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Balancers", "Harmonic Conduits", "Harmonic ");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Balancer", "Harmonic Conduit", "Harmonic ", true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Bus Selector", "Ward Seals");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Bus", "Ward Seal", {}, true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Gyro", "Ward Seal", {}, true);
	bModified |= ReplacePhraseCaseInsensitive(Out, "Finalizing Preparations", "Harmonizing Celestial Wards");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Preparations Complete", "All Wards Harmonized");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Current Instruction", "Current Rite");
	bModified |= ReplacePhraseCaseInsensitive(Out, "Launch Lever", "Ascension Lever");
	// Replace standalone Launch/LAUNCH (preserving case for all-caps LAUNCH) without corrupting Ascension
	{
		size_t Pos = 0;
		static constexpr std::string_view kLaunch = "Launch";
		while (Pos + kLaunch.size() <= Out.size())
		{
			bool bMatch = true;
			bool bAllUpper = true;
			for (size_t j = 0; j < kLaunch.size(); ++j)
			{
				const char C = Out[Pos + j];
				if (std::tolower(static_cast<unsigned char>(C)) != std::tolower(static_cast<unsigned char>(kLaunch[j])))
				{
					bMatch = false;
					break;
				}
				if (C != static_cast<char>(std::toupper(static_cast<unsigned char>(C))))
				{
					bAllUpper = false;
				}
			}
			const bool bLeftOk = (Pos == 0) || !IsWordCharAscii(Out[Pos - 1]);
			const size_t AfterIdx = Pos + kLaunch.size();
			const bool bRightOk = (AfterIdx >= Out.size()) || !IsWordCharAscii(Out[AfterIdx]);
			if (bMatch && bLeftOk && bRightOk)
			{
				const std::string_view Repl = bAllUpper ? std::string_view("ASCEND") : std::string_view("Ascend");
				Out.replace(Pos, kLaunch.size(), Repl);
				Pos += Repl.size();
				bModified = true;
			}
			else
			{
				++Pos;
			}
		}
	}

	return bModified ? Out : std::string(Input);
}

inline bool ReplacePhrasePreservingAllCaps(
	std::string& InOutText,
	std::string_view Needle,
	std::string_view MixedReplacement,
	std::string_view UpperReplacement)
{
	if (Needle.empty() || InOutText.size() < Needle.size())
	{
		return false;
	}
	bool bChanged = false;
	size_t SearchPos = 0;
	while (SearchPos + Needle.size() <= InOutText.size())
	{
		bool bMatch = true;
		bool bSawAlpha = false;
		bool bAllUpper = true;
		for (size_t j = 0; j < Needle.size(); ++j)
		{
			const unsigned char RawA = static_cast<unsigned char>(InOutText[SearchPos + j]);
			const unsigned char RawB = static_cast<unsigned char>(Needle[j]);
			if (RawB >= 0x80 || RawA >= 0x80)
			{
				if (RawA != RawB)
				{
					bMatch = false;
					break;
				}
				continue;
			}
			const char A = static_cast<char>(std::tolower(RawA));
			const char B = static_cast<char>(std::tolower(RawB));
			if (A != B)
			{
				bMatch = false;
				break;
			}
			if (std::isalpha(RawA) != 0)
			{
				bSawAlpha = true;
				if (std::islower(RawA) != 0)
				{
					bAllUpper = false;
				}
			}
		}
		if (!bMatch)
		{
			++SearchPos;
			continue;
		}
		const std::string_view Repl = (bSawAlpha && bAllUpper) ? UpperReplacement : MixedReplacement;
		InOutText.replace(SearchPos, Needle.size(), Repl);
		SearchPos += Repl.size();
		bChanged = true;
	}
	return bChanged;
}

/**
 * Normalizes both standalone header/title strings and inline HUD/hover prompts
 * (preserving surrounding verbs, key hints, and `<Bold>...</>` rich-text markup).
 * Returns an empty string when no replacement applies. Strictly idempotent.
 */
[[nodiscard]] inline std::string RewriteAlwaysOnFantasyUIText(std::string_view Input)
{
	if (Input.empty())
	{
		return {};
	}
	if (Input.find('<') == std::string_view::npos)
	{
		const std::string_view ExactTitle = NormalizeFantasyHeaderText(Input);
		if (!ExactTitle.empty())
		{
			return std::string(ExactTitle);
		}
	}

	std::string Out(Input);
	bool bModified = false;
	// Longest matches first, with and without UTF-8 trademark symbol (™ = \xE2\x84\xA2)
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Golden FICSIT Factory Cart\xE2\x84\xA2", "Gilded Clockwork Automaton", "GILDED CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Golden FICSIT Factory Cart", "Gilded Clockwork Automaton", "GILDED CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Golden Factory Cart\xE2\x84\xA2", "Gilded Clockwork Automaton", "GILDED CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Golden Factory Cart", "Gilded Clockwork Automaton", "GILDED CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Factory Carts\xE2\x84\xA2", "Clockwork Automatons", "CLOCKWORK AUTOMATONS");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Factory Carts", "Clockwork Automatons", "CLOCKWORK AUTOMATONS");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Factory Carts\xE2\x84\xA2", "Clockwork Automatons", "CLOCKWORK AUTOMATONS");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Factory Carts", "Clockwork Automatons", "CLOCKWORK AUTOMATONS");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Factory Cart\xE2\x84\xA2", "Clockwork Automaton", "CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Factory Cart", "Clockwork Automaton", "CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Factory Cart\xE2\x84\xA2", "Clockwork Automaton", "CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Factory Cart", "Clockwork Automaton", "CLOCKWORK AUTOMATON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Cyber Wagon", "Guild Timber Wagon", "GUILD TIMBER WAGON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Cyberwagon", "Guild Timber Wagon", "GUILD TIMBER WAGON");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Molecular Analysis Machine", "Scholar's Study", "SCHOLAR'S STUDY");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Hard Drive Library", "Cipher-Slate Archive", "CIPHER-SLATE ARCHIVE");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Hard Drive Scanner", "Decipher Cipher-Slate", "DECIPHER CIPHER-SLATE");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Scan Hard Drive", "Decipher Cipher-Slate", "DECIPHER CIPHER-SLATE");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Project Assembly", "The Great Work", "THE GREAT WORK");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Space Elevator", "Spire of Ascension", "SPIRE OF ASCENSION");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT AWESOME Sink", "Guild Tribute Kiln", "TRIBUTE KILN");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "AWESOME Sink", "Guild Tribute Kiln", "TRIBUTE KILN");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT AWESOME Shop", "Guild Shop", "GUILD SHOP");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "AWESOME Shop", "Guild Shop", "GUILD SHOP");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "HUB Terminal", "The Keep", "THE KEEP");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Toilet", "Void Privy", "VOID PRIVY");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "HUB Toilet", "Void Privy", "VOID PRIVY");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSMAS Advent Calendar", "Solstice Advent Calendar", "SOLSTICE ADVENT CALENDAR");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSMAS Calendar", "Solstice Advent Calendar", "SOLSTICE ADVENT CALENDAR");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Dimensional Depot Uploader", "Dimensional Rift Vault", "DIMENSIONAL RIFT VAULT");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Dimensional Depot", "Dimensional Rift Vault", "DIMENSIONAL RIFT VAULT");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Blueprint Designer Mk.3", "Grand Drafting Basilica Mk.3", "GRAND DRAFTING BASILICA MK.3");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Blueprint Designer Mk.2", "Grand Drafting Hall Mk.2", "GRAND DRAFTING HALL MK.2");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Blueprint Designer Mk.1", "Guild Drafting Pavilion", "GUILD DRAFTING PAVILION");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Blueprint Designer", "Guild Drafting Pavilion", "GUILD DRAFTING PAVILION");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Equipment Workshop", "Timber Workshop", "TIMBER WORKSHOP");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Craft Bench", "Stone Workbench", "STONE WORKBENCH");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Personnel Elevator", "Clockwork Personnel Lift", "CLOCKWORK PERSONNEL LIFT");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Portable Miner", "Hand Dredge Rig", "HAND DREDGE RIG");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Drop Pod", "Fallen Guild Vessel", "FALLEN GUILD VESSEL");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Throughput Monitor", "Brass Tally Chronometer", "BRASS TALLY CHRONOMETER");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Printable Coupons", "Printable Writs", "PRINTABLE WRITS");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "Print Coupon", "Issue Writ", "ISSUE WRIT");
	bModified |= ReplacePhrasePreservingAllCaps(Out, "FICSIT Coupon", "Guild Writ", "GUILD WRIT");
	return bModified ? Out : std::string();
}

[[nodiscard]] inline bool ShouldThemeProjectAssemblyClass(std::string_view ClassName) noexcept
{
	return ContainsCaseInsensitive(ClassName, "ProjectAssemblyLaunch")
		|| ContainsCaseInsensitive(ClassName, "PA_Launch_")
		|| ContainsCaseInsensitive(ClassName, "GameEndCredits")
		|| ContainsCaseInsensitive(ClassName, "Widget_Credits");
}

[[nodiscard]] inline bool ShouldAlwaysNormalizePerFrameHudClass(std::string_view ClassName) noexcept
{
	static constexpr std::array<std::string_view, 12> kHudPatterns = {
		"Widget_PlayerInteraction",
		"Widget_Vehicle",
		"Widget_GolfCart",
		"Widget_DismantleMode",
		"Widget_Hint",
		"Widget_HUDBox_Equipment",
		"BPW_HUD_ESlot_",
		"Widget_ActorDetails_",
		"BPW_ActorDetails_",
		"BPW_WorldObjectHUDIndicator",
		"Widget_PickupIndicator",
		"BPW_GamePhaseInfo",
	};
	for (const std::string_view Pattern : kHudPatterns)
	{
		if (ContainsCaseInsensitive(ClassName, Pattern))
		{
			return true;
		}
	}
	return false;
}

[[nodiscard]] inline bool ShouldAlwaysNormalizeFantasyTitlesClass(std::string_view ClassName) noexcept
{
	if (ShouldAlwaysNormalizePerFrameHudClass(ClassName))
	{
		return true;
	}
	static constexpr std::array<std::string_view, 32> kTitleWidgetPatterns = {
		"Widget_Window_DarkMode",
		"Widget_TabsContainer",
		"Widget_SlidingTabs_Button",
		"BPW_GamePhaseInfo",
		"BPW_Onboarding",
		"BPW_MAM",
		"BPW_Hub",
		"Widget_TradingPost",
		"BPW_Toilet",
		"BPW_SpaceElevator",
		"BPW_SpaceEleavtor",
		"BPW_ResourceSink",
		"BPW_ConveyorMonitor",
		"BPW_CentralStorage",
		"Widget_DropPod_Repair",
		"Widget_PortableMiner",
		"Widget_GolfCart",
		"BPW_Elevator",
		"BPW_Portal",
		"Widget_GeoThermal_Generator",
		"Widget_TrainStation",
		"BPW_Drone_Port",
		"BPW_RadarTower",
		"BPW_AlienPower",
		"Widget_BlueprintDesigner",
		"Widget_ManualManufacturing",
		"Widget_DockingStation",
		"BPW_LightsControlPanel",
		"Widget_PowerPole",
		"Widget_PowerStorage",
		"BPW_PowerSwitch",
		"BPW_ChristmasCalendar",
	};
	for (const std::string_view Pattern : kTitleWidgetPatterns)
	{
		if (ContainsCaseInsensitive(ClassName, Pattern))
		{
			return true;
		}
	}
	return false;
}

} // namespace FantisFactoryUI
