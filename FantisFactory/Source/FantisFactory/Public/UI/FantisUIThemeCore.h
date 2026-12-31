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
	inline constexpr uint32_t kConsoleBrightHex  = 0xFFF7E6u; // Launch Console Active Instruction
	inline constexpr uint32_t kConsoleReadoutHex = 0xF2DC9Eu; // Launch Console Log / Value Readout
	inline constexpr uint32_t kSwitchBronzeHex   = 0x947047u; // Launch Console Brass Switch Plate
	inline constexpr uint32_t kLaunchGlowHex     = 0xFFC740u; // Launch Console Warm Amber Glow
	inline constexpr uint32_t kSpireCapsuleUmberHex = 0x8C6B4Au; // Aged Umber/Bronze Tint for Spire Capsule Chassis
} // namespace Palette

// Shared Theme Tokens (Borders, Surfaces, 9-Slice Margins, Accents, Typography Hierarchy)
namespace Tokens
{
	struct FMargin4
	{
		float Left = 0.0f;
		float Top = 0.0f;
		float Right = 0.0f;
		float Bottom = 0.0f;
	};

	struct FShadowSpec
	{
		float OffsetX = 0.0f;
		float OffsetY = 0.0f;
		FLinearRGBA Color{0.0f, 0.0f, 0.0f, 0.0f};
	};

	// Standardized 9-slice border margins across core screens
	inline constexpr FMargin4 kMarginPanel{0.08f, 0.08f, 0.08f, 0.08f};
	inline constexpr FMargin4 kMarginInset{0.10f, 0.10f, 0.10f, 0.10f};
	inline constexpr FMargin4 kMarginBar{0.08f, 0.22f, 0.08f, 0.22f};
	inline constexpr FMargin4 kMarginHeader{0.12f, 0.25f, 0.12f, 0.25f};
	inline constexpr FMargin4 kMarginControl{0.10f, 0.22f, 0.10f, 0.22f};
	inline constexpr FMargin4 kMarginSlot{0.18f, 0.18f, 0.18f, 0.18f};
	inline constexpr FMargin4 kMarginTube{0.10f, 0.22f, 0.10f, 0.22f};
	inline constexpr FMargin4 kMarginTubeFill{0.08f, 0.20f, 0.08f, 0.20f};
	inline constexpr FMargin4 kMarginSlider{0.10f, 0.25f, 0.10f, 0.25f};
	inline constexpr FMargin4 kMarginHotbar{0.10f, 0.20f, 0.10f, 0.20f};
	inline constexpr FMargin4 kMarginCatalog{0.12f, 0.12f, 0.12f, 0.12f};
	inline constexpr FMargin4 kMarginBanner{0.14f, 0.22f, 0.14f, 0.22f};
	inline constexpr FMargin4 kMarginHatch{0.12f, 0.28f, 0.12f, 0.28f};
	inline constexpr FMargin4 kMarginNotice{0.10f, 0.16f, 0.10f, 0.16f};
	inline constexpr FMargin4 kMarginSpireCard{0.08f, 0.14f, 0.08f, 0.14f};
	inline constexpr FMargin4 kEquipmentFramePadding{16.0f, 14.0f, 16.0f, 14.0f};

	// Standardized opacity thresholds & state alphas
	inline constexpr float kZeroOpacityThreshold = 0.05f;
	inline constexpr float kDimmedTextLiftOpacity = 0.92f;
	inline constexpr float kOverlayHoverAlpha = 0.24f;
	inline constexpr float kDividerAlpha = 0.85f;
	inline constexpr float kBezelTintAlpha = 0.90f;
	inline constexpr float kLedTintAlpha = 0.45f;
	inline constexpr float kLightBarTintAlpha = 0.16f;
	inline constexpr float kGlowingButtonGlowAlpha = 0.16f;
	inline constexpr float kShadeTintAlpha = 0.16f;
	inline constexpr float kSilhouetteTintAlpha = 0.55f;
	inline constexpr float kContentBackingAlpha = 1.0f;
	inline constexpr float kAltContentBackingAlpha = 1.0f;
	inline constexpr float kLightBackingLuminanceThreshold = 0.35f;
	inline constexpr float kSubordinateRichGreyAlpha = 0.60f;
	inline constexpr float kSpireLeverTrackAlpha = 0.88f;
	inline constexpr float kSpireLeverRailAlpha = 0.55f;
	inline constexpr float kSpireLeverStopAlpha = 0.85f;

	// Typography hierarchy (Linear RGBA)
	[[nodiscard]] inline FLinearRGBA TextTitleGold(const float Alpha = 1.0f) noexcept       { return HexToLinearRGBA(Palette::kBurnishedGoldHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextSubHeaderGold(const float Alpha = 0.96f) noexcept  { return HexToLinearRGBA(Palette::kBurnishedGoldHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextBodyOnWood(const float Alpha = 1.0f) noexcept      { return HexToLinearRGBA(Palette::kIvoryGoldHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextMutedOnWood(const float Alpha = kDimmedTextLiftOpacity) noexcept { return HexToLinearRGBA(Palette::kMutedParchmentHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextBodyOnParchment(const float Alpha = 1.0f) noexcept { return HexToLinearRGBA(Palette::kSepiaInkHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextConsoleBright(const float Alpha = 1.0f) noexcept   { return HexToLinearRGBA(Palette::kConsoleBrightHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA TextConsoleReadout(const float Alpha = 1.0f) noexcept  { return HexToLinearRGBA(Palette::kConsoleReadoutHex, Alpha); }

	// Accent & chrome tints (Linear RGBA)
	[[nodiscard]] inline FLinearRGBA AccentBrass(const float Alpha = 1.0f) noexcept         { return HexToLinearRGBA(Palette::kAntiqueBrassHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA AccentGold(const float Alpha = 1.0f) noexcept          { return HexToLinearRGBA(Palette::kBurnishedGoldHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA AccentBronzeBadge(const float Alpha = 1.0f) noexcept   { return HexToLinearRGBA(Palette::kWarmBronzeSelHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA AccentAether(const float Alpha = 1.0f) noexcept        { return HexToLinearRGBA(Palette::kAetherCyanHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA AccentEmber(const float Alpha = 1.0f) noexcept         { return HexToLinearRGBA(Palette::kEmberAmberHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA ChromeShadeTint() noexcept                             { return HexToLinearRGBA(Palette::kAgedOakHex, kShadeTintAlpha); }
	[[nodiscard]] inline FLinearRGBA SwitchPanelBronze() noexcept                           { return HexToLinearRGBA(Palette::kSwitchBronzeHex, 1.0f); }
	[[nodiscard]] inline FLinearRGBA LaunchLeverLit() noexcept                              { return FLinearRGBA{1.08f, 0.98f, 0.82f, 1.0f}; }
	[[nodiscard]] inline FLinearRGBA LaunchLeverDim() noexcept                              { return FLinearRGBA{0.75f, 0.65f, 0.52f, 1.0f}; }
	[[nodiscard]] inline FLinearRGBA LaunchAmberGlow(const float Alpha) noexcept            { return HexToLinearRGBA(Palette::kLaunchGlowHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA SlimPromptBacking(const float Alpha = 0.84f) noexcept  { return HexToLinearRGBA(Palette::kSmokedWalnutHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA SlimKeycapBrass(const float Alpha = 0.96f) noexcept    { return HexToLinearRGBA(Palette::kWarmBronzeSelHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA SpireCapsuleUmber(const float Alpha = 1.0f) noexcept   { return HexToLinearRGBA(Palette::kSpireCapsuleUmberHex, Alpha); }
	[[nodiscard]] inline FLinearRGBA SpireLeverTrackCavity(const float Alpha = kSpireLeverTrackAlpha) noexcept { return HexToLinearRGBA(Palette::kDarkShadowHex, Alpha); }

	// Text shadow hierarchy
	inline constexpr FShadowSpec kShadowSubtle{1.0f, 1.0f, {0.0f, 0.0f, 0.0f, 0.88f}};
	inline constexpr FShadowSpec kShadowHeading{1.5f, 1.5f, {0.0f, 0.0f, 0.0f, 0.92f}};
	inline constexpr FShadowSpec kShadowHero{2.0f, 2.0f, {0.0f, 0.0f, 0.0f, 0.95f}};
} // namespace Tokens

namespace SpireLeverPlaque
{
	struct FRect
	{
		float Left = 0.0f;
		float Top = 0.0f;
		float Width = 0.0f;
		float Height = 0.0f;
	};

	// Verified CanvasPanel_30 geometry inside BPW_SpaceElevator_C:
	//   mBG: [606..1170] x [0..717.75]
	//   BPW_SpaceEleavtorPhaseScreen: [632.19..1144.19] x [19..271]
	//   mLever: [634..875] x [288.8..715.0] (center X=754.5, Y=501.9)
	//   mLeverSlider: [678..833] x [361..652] (center X=755.5, Y=506.5)
	//   mLeverScreen: [875..926.76] x [387..618.96]
	inline constexpr FRect kPlaque     { 634.0f, 296.0f, 238.0f, 408.0f }; // [634..872] x [296..704]
	inline constexpr FRect kTrack      { 738.0f, 352.0f,  32.0f, 304.0f }; // [738..770] x [352..656]
	inline constexpr FRect kRailLeft   { 736.0f, 352.0f,   2.0f, 304.0f }; // [736..738] x [352..656]
	inline constexpr FRect kRailRight  { 770.0f, 352.0f,   2.0f, 304.0f }; // [770..772] x [352..656]
	inline constexpr FRect kStopTop    { 718.0f, 346.0f,  72.0f,   6.0f }; // [718..790] x [346..352]
	inline constexpr FRect kStopBottom { 718.0f, 656.0f,  72.0f,   6.0f }; // [718..790] x [656..662]

	inline constexpr int32_t kBackdropZOrder = -4;
	inline constexpr int32_t kConsoleBgZOrder = -3;
	inline constexpr int32_t kPlaqueZOrder = -2;
	inline constexpr int32_t kTrackDetailZOrder = -1;
} // namespace SpireLeverPlaque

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

[[nodiscard]] inline bool StartsWithCaseSensitive(std::string_view Haystack, std::string_view Prefix) noexcept
{
	return Haystack.size() >= Prefix.size() && Haystack.substr(0, Prefix.size()) == Prefix;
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

/**
 * Returns true ONLY for vanilla Satisfactory FactoryGame asset packages.
 * Explicitly rejects /SML/, /HudItemTooltips/, /FantisFactory*, /Engine/, /Script/,
 * and every third-party mod mount point.
 */
[[nodiscard]] inline bool IsVanillaFactoryGamePackage(std::string_view PackagePath) noexcept
{
	return StartsWithCaseSensitive(PackagePath, "/Game/FactoryGame/");
}

/**
 * Returns true for compact HUD keybind/shortcut tiles, bottom inventory/build
 * interaction-hint cards, HUD ammo/equipment/box blocks, hotbar indicators,
 * pickup/build-mode bars, and compact notifications that MUST stay compact
 * vanilla (never receiving ornate brass-framed multi-slot card/panel brushes).
 */
[[nodiscard]] inline bool IsCompactHudOrHintWidgetClass(std::string_view ClassName) noexcept
{
	return ContainsCaseInsensitive(ClassName, "Widget_KeyShortcuts")
		|| ContainsCaseInsensitive(ClassName, "Widget_KeyhintTooltip")
		|| ContainsCaseInsensitive(ClassName, "Widget_HintContainer")
		|| ContainsCaseInsensitive(ClassName, "Widget_Hint")
		|| ContainsCaseInsensitive(ClassName, "Widget_ButtonHint")
		|| ContainsCaseInsensitive(ClassName, "Widget_BottomBarButtonHint")
		|| ContainsCaseInsensitive(ClassName, "Widget_AutoButtonHint")
		|| ContainsCaseInsensitive(ClassName, "Widget_ComboButtonHintBar")
		|| ContainsCaseInsensitive(ClassName, "Widget_WideButtonHint")
		|| ContainsCaseInsensitive(ClassName, "BPW_OnboardingHint")
		|| ContainsCaseInsensitive(ClassName, "BPW_PlayerList_ButtonHint")
		|| ContainsCaseInsensitive(ClassName, "BPW_HUD_ESlot_")
		|| ContainsCaseInsensitive(ClassName, "Widget_HUDBox")
		|| ContainsCaseInsensitive(ClassName, "BPW_HUDBox_")
		|| ContainsCaseInsensitive(ClassName, "BPW_HandEquipmentSwap")
		|| ContainsCaseInsensitive(ClassName, "BPW_EquipmentSwap_Icon")
		|| ContainsCaseInsensitive(ClassName, "Widget_PickupIndicator")
		|| ContainsCaseInsensitive(ClassName, "BPW_PickupBar")
		|| ContainsCaseInsensitive(ClassName, "Widget_HotbarIndicator")
		|| ContainsCaseInsensitive(ClassName, "Widget_HotbarNotification")
		|| ContainsCaseInsensitive(ClassName, "Widget_BuildMode")
		|| ContainsCaseInsensitive(ClassName, "BPW_BuildMode_")
		|| ContainsCaseInsensitive(ClassName, "Widget_DismantleMode")
		|| ContainsCaseInsensitive(ClassName, "BPW_CustomiserHUD")
		|| ContainsCaseInsensitive(ClassName, "BPW_WeaponAimCircle")
		|| ContainsCaseInsensitive(ClassName, "BPW_Crosshair")
		|| ContainsCaseInsensitive(ClassName, "BPW_HUDNotifiaction")
		|| ContainsCaseInsensitive(ClassName, "BPW_HUDNotification_")
		|| ContainsCaseInsensitive(ClassName, "BPW_AutosaveNotification")
		|| ContainsCaseInsensitive(ClassName, "BPW_CopyNotification")
		|| ContainsCaseInsensitive(ClassName, "Widget_InventoryAddNotification")
		|| ContainsCaseInsensitive(ClassName, "Widget_ItemNotification")
		|| ContainsCaseInsensitive(ClassName, "Widget_CostSlotWrapperHUD")
		|| ContainsCaseInsensitive(ClassName, "BPW_WorldObjectHUDIndicator")
		|| ContainsCaseInsensitive(ClassName, "Widget_MessageNotifier")
		|| ContainsCaseInsensitive(ClassName, "Widget_WaterNotifier")
		|| ContainsCaseInsensitive(ClassName, "BPW_Build_QuickSwitch")
		|| ContainsCaseInsensitive(ClassName, "BPW_BuildFilter")
		|| ContainsCaseInsensitive(ClassName, "BPW_CostSlotOverflowIndicator")
		|| ContainsCaseInsensitive(ClassName, "Widget_ActorDetails_")
		|| ContainsCaseInsensitive(ClassName, "BPW_ActorDetails_")
		|| ContainsCaseInsensitive(ClassName, "Widget_ShortcutRadialMenu")
		|| ContainsCaseInsensitive(ClassName, "Widget_HotbarRadialMenu")
		|| ContainsCaseInsensitive(ClassName, "BPW_ExperimentalLabel")
		|| ContainsCaseInsensitive(ClassName, "BPW_Monochrome_Switch")
		|| ContainsCaseInsensitive(ClassName, "Widget_HyperTubePathSelector");
}

/**
 * Returns true if a widget class belongs to Main/Pause/Options Menus, SML, Mod Options,
 * HudItemTooltips, FantisFactory custom widgets, compact HUD/keybind/hint tiles, or any
 * third-party mod and MUST NEVER receive opt-in Steampunk card/panel visual restyling.
 */
[[nodiscard]] inline bool IsExcludedFromSteampunkTheme(
	std::string_view PackagePath,
	std::string_view ClassName) noexcept
{
	if (!IsVanillaFactoryGamePackage(PackagePath))
	{
		return true;
	}
	if (StartsWithCaseSensitive(PackagePath, "/Game/FactoryGame/Interface/UI/Menu/"))
	{
		return true;
	}
	if (IsCompactHudOrHintWidgetClass(ClassName))
	{
		return true;
	}
	if (ContainsCaseInsensitive(ClassName, "FFPresentationSlideWidget")
		|| ContainsCaseInsensitive(ClassName, "Widget_Mod")
		|| ContainsCaseInsensitive(ClassName, "Widget_CP_")
		|| ContainsCaseInsensitive(ClassName, "BP_ConfigProperty")
		|| ContainsCaseInsensitive(ClassName, "BP_PauseWidget")
		|| ContainsCaseInsensitive(ClassName, "BP_MainMenuWidget")
		|| ContainsCaseInsensitive(ClassName, "BP_MenuBase")
		|| ContainsCaseInsensitive(ClassName, "Widget_FrontEnd_")
		|| ContainsCaseInsensitive(ClassName, "Widget_SubMenuBackground")
		|| ContainsCaseInsensitive(ClassName, "Widget_SessionSettings")
		|| ContainsCaseInsensitive(ClassName, "BPW_Options")
		|| ContainsCaseInsensitive(ClassName, "Widget_Options")
		|| ContainsCaseInsensitive(ClassName, "HudItemTooltip")
		|| ContainsCaseInsensitive(ClassName, "ProjectAssemblyLaunch")
		|| ContainsCaseInsensitive(ClassName, "PA_Launch_")
		|| ContainsCaseInsensitive(ClassName, "GameEndCredits")
		|| ContainsCaseInsensitive(ClassName, "Widget_Credits"))
	{
		return true;
	}
	return false;
}

/**
 * Returns true ONLY for BPW_OptionsCheckbox_C reused inside in-game FactoryGame screens
 * (e.g. "Only Show Affordable Recipes" in Crafting Bench or Dimensional Depot filters).
 * Callers MUST still verify that every enclosing ancestor widget (Depth >= 1) is an eligible
 * in-game FactoryGame widget so Options/Pause/Main/SML menus remain 100% untouched.
 */
[[nodiscard]] inline bool IsInGameEmbeddedOptionsCheckbox(
	std::string_view PackagePath,
	std::string_view ClassName) noexcept
{
	return IsVanillaFactoryGamePackage(PackagePath)
		&& ContainsCaseInsensitive(ClassName, "BPW_OptionsCheckbox");
}

/**
 * Returns true ONLY for Widget_InputBox_C (located under /Interface/UI/Menu/) when reused
 * inside an eligible in-game FactoryGame screen (e.g. BPW_VehiclePathManager::mSearch).
 * Callers MUST still verify every enclosing ancestor (Depth >= 1) is an eligible in-game
 * FactoryGame widget so Main/Pause/Options/SessionSettings menus remain 100% untouched.
 */
[[nodiscard]] inline bool IsInGameEmbeddedInputBox(
	std::string_view PackagePath,
	std::string_view ClassName) noexcept
{
	return IsVanillaFactoryGamePackage(PackagePath)
		&& ContainsCaseInsensitive(ClassName, "Widget_InputBox");
}

/**
 * Returns true ONLY for verified static panel/chassis UI materials that carry no animation
 * or gameplay readout and can be safely replaced with 9-slice Steampunk wood brushes
 * (while snapshotting the original UMaterialInterface* for lossless OFF restore).
 * Includes MM_UI_Manufacturer_BG_{Smelter,Hadron,QuantumEncoder}: verified MD_UI /
 * BLEND_Translucent static chassis textures carrying only an IsProducing scalar (no time,
 * panner, or readout nodes; UImage::GetDynamicMaterial() returns nullptr cleanly on a
 * UTexture2D brush, matching Constructor/Assembler/Refinery/Blender).
 * All dynamic/functional shaders (MM_UI_InventorySlot, MM_UI_CostSlotProgressBar,
 * MM_UI_AOClock_SlotBG, MM_UI_AOClock_Cable, MM_UI_OverclockingSlider, MI_UI_FluxPowerBar,
 * Radial_Circle_Material, MM_UI_CompassLine, Material_UI_MapFog, MM_UI_FilledGraph,
 * MM_UI_FluidOrb, MM_UI_MAMResearching, etc.) return false.
 */
[[nodiscard]] inline bool IsReplaceableStaticChassisMaterial(std::string_view ResourceName) noexcept
{
	if (ResourceName.empty())
	{
		return false;
	}
	static constexpr std::array<std::string_view, 20> kStaticChassisMaterials = {
		"MM_UI_CraftBench_CraftPanel",
		"MM_UI_PlayerStorageBG",
		"MI_UI_ManufacturerBG",
		"MM_UI_Manufacturer_BG_Smelter",
		"MM_UI_Manufacturer_BG_Hadron",
		"MM_UI_Manufacturer_BG_QuantumEncoder",
		"MI_UI_GeneratorBG",
		"MI_UI_HUBBG",
		"MI_UI_SinkBG",
		"MI_UI_BGDronePort",
		"MI_UI_TruckStBG",
		"MI_UI_TruckStFluidBG",
		"MI_UI_BGFreightCarFluid",
		"MI_UI_BGPipeInspector",
		"MI_UI_PowerGraphBG",
		"MI_UI_PwrSwitchBG",
		"MI_UI_SpaceElevatorBG",
		"MI_UI_ExtractorBG",
		"MM_UI_BGGrayscale",
		"MM_UI_BGGrayscale_0",
	};
	for (const std::string_view Allowed : kStaticChassisMaterials)
	{
		if (EqualsIgnoreCase(ResourceName, Allowed))
		{
			return true;
		}
	}
	return false;
}

/**
 * Returns true for interact-screen chassis UImages whose Blueprint dynamically swaps
 * Tiling=Both TXUI_* textures during Init or tab/recipe changes (e.g. VehicleTrunk::bg,
 * ManualManufacturing::bg, Manufacturing::mManufacturingBG).
 */
[[nodiscard]] inline bool IsDynamicChassisSwapImage(
	std::string_view WidgetName,
	std::string_view OuterClassName,
	std::string_view ResourceName) noexcept
{
	if (ContainsCaseInsensitive(OuterClassName, "Widget_VehicleTrunk")
		&& ContainsCaseInsensitive(WidgetName, "bg"))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_ManualManufacturing")
		&& (ContainsCaseInsensitive(WidgetName, "bg")
			|| ContainsCaseInsensitive(WidgetName, "mCraftButtonBG")))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_Manufacturing")
		&& (ContainsCaseInsensitive(WidgetName, "mManufacturingBG")
			|| ContainsCaseInsensitive(WidgetName, "mStandardBG")))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_DockingStation")
		&& ContainsCaseInsensitive(WidgetName, "mStationBG"))
	{
		return true;
	}
	if (ContainsCaseInsensitive(ResourceName, "TXUI_VehicleStorageBG")
		|| ContainsCaseInsensitive(ResourceName, "TXUI_VehicleFluidStorageBG")
		|| ContainsCaseInsensitive(ResourceName, "TXUI_ManualManufacturing_WorkshopBG")
		|| ContainsCaseInsensitive(ResourceName, "TXUI_ManualManufacturing_CraftbenchBG")
		|| ContainsCaseInsensitive(ResourceName, "TXUI_Manufacturer_BG_")
		|| ContainsCaseInsensitive(ResourceName, "MI_UI_TruckStBG")
		|| ContainsCaseInsensitive(ResourceName, "MI_UI_TruckStFluidBG"))
	{
		return true;
	}
	return false;
}

/**
 * Returns true when a widget class represents an in-world customizable Sign/Billboard
 * display surface whose player-configured background must NEVER be replaced with wood.
 */
[[nodiscard]] inline bool IsWorldSignSurfaceWidgetClass(std::string_view ClassName) noexcept
{
	return ContainsCaseInsensitive(ClassName, "BPW_Sign1x1")
		|| ContainsCaseInsensitive(ClassName, "BPW_Sign2x1")
		|| ContainsCaseInsensitive(ClassName, "BPW_Sign2x3")
		|| ContainsCaseInsensitive(ClassName, "BPW_Sign4x1")
		|| ContainsCaseInsensitive(ClassName, "BPW_Sign4x2")
		|| ContainsCaseInsensitive(ClassName, "BPW_SignSquare")
		|| ContainsCaseInsensitive(ClassName, "BPW_Billboard")
		|| ContainsCaseInsensitive(ClassName, "BPW_SignDisplay");
}

/**
 * Returns true when a Slate widget type name identifies a HudItemTooltips viewport overlay
 * (or SML Mod Options host) whose hosted vanilla widgets must be strictly excluded.
 */
[[nodiscard]] inline bool IsExcludedSlateHostTypeName(std::string_view SlateTypeName) noexcept
{
	return ContainsCaseInsensitive(SlateTypeName, "SHudItemTooltipOverlay")
		|| ContainsCaseInsensitive(SlateTypeName, "SHudItemContextMenuOverlay")
		|| ContainsCaseInsensitive(SlateTypeName, "HudItemTooltip");
}

/**
 * Returns true for widgets whose text content is player-authored or tooltip/chat prose
 * that must NEVER be rewritten by Always-On title normalization.
 */
[[nodiscard]] inline bool IsProtectedUserTextWidgetClass(std::string_view ClassName) noexcept
{
	return ContainsCaseInsensitive(ClassName, "ChatWindow")
		|| ContainsCaseInsensitive(ClassName, "ChatMessage")
		|| ContainsCaseInsensitive(ClassName, "Widget_Sign")
		|| ContainsCaseInsensitive(ClassName, "BPW_Sign")
		|| ContainsCaseInsensitive(ClassName, "ShoppingList")
		|| ContainsCaseInsensitive(ClassName, "ToDoList")
		|| ContainsCaseInsensitive(ClassName, "Widget_Tooltip")
		|| ContainsCaseInsensitive(ClassName, "Blueprint_Save")
		|| ContainsCaseInsensitive(ClassName, "BPW_Blueprint")
		|| ContainsCaseInsensitive(ClassName, "QuickSearch")
		|| ContainsCaseInsensitive(ClassName, "ComboboxSearch");
}

/**
 * Returns true for shared window-frame wrappers whose OWN header/tab chrome should be
 * title-normalized, but whose slotted body child UUserWidgets must NOT inherit title
 * rewriting via ancestor lookup.
 */
[[nodiscard]] inline bool IsWindowChromeOnlyTitleClass(std::string_view ClassName) noexcept
{
	return ContainsCaseInsensitive(ClassName, "Widget_Window_DarkMode");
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

	// Preserve map, compass markers, vehicle HUD instruments, sign surfaces, foreground overlays/bezels, and video/media textures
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
		|| ContainsCaseInsensitive(WidgetName, "TilingStripes")
		|| ContainsCaseInsensitive(WidgetName, "TopVisor")
		|| ContainsCaseInsensitive(WidgetName, "VisorBackground")
		|| ContainsCaseInsensitive(WidgetName, "mCollectBarContainer")
		|| ContainsCaseInsensitive(WidgetName, "mNumberTextBG")
		|| ContainsCaseInsensitive(WidgetName, "mKeyBackground")
		|| ContainsCaseInsensitive(ResourceName, "Circle_Background")
		|| ContainsCaseInsensitive(ResourceName, "Vehicle_Speedometer")
		|| ContainsCaseInsensitive(ResourceName, "Vehicle_Visor")
		|| ContainsCaseInsensitive(ResourceName, "visor_top_corner")
		|| ContainsCaseInsensitive(ResourceName, "visor_bottom")
		|| ContainsCaseInsensitive(ResourceName, "TilingStripes")
		|| ContainsCaseInsensitive(ResourceName, "TXUI_MIcon_BG_")
		|| IsWorldSignSurfaceWidgetClass(OuterClassName)
		|| IsCompactHudOrHintWidgetClass(OuterClassName)
		|| ContainsCaseInsensitive(OuterClassName, "Widget_PlayerInteraction")
		|| (ContainsCaseInsensitive(OuterClassName, "Widget_PlayerHealthBar")
			&& !ContainsCaseInsensitive(WidgetName, "Progress")
			&& !ContainsCaseInsensitive(WidgetName, "HealthBar"))
		|| ContainsCaseInsensitive(OuterClassName, "FFPresentationSlideWidget"))
	{
		return true;
	}

	return false;
}

/**
 * Returns true for multi-slot / ornate framed card or panel roles that MUST NOT be
 * applied to small HUD tiles, inline badges, prompt pills, or compact keycaps.
 */
[[nodiscard]] inline bool IsLargeCardPanelRole(EFFUIWidgetRole Role) noexcept
{
	switch (Role)
	{
	case EFFUIWidgetRole::PanelMahogany:
	case EFFUIWidgetRole::PanelSidebarWalnut:
	case EFFUIWidgetRole::PanelAgedOak:
	case EFFUIWidgetRole::ParchmentInset:
	case EFFUIWidgetRole::GrimoireCatalog:
	case EFFUIWidgetRole::CoverBrassHatch:
	case EFFUIWidgetRole::GridAetherNotice:
	case EFFUIWidgetRole::HotbarContainer:
	case EFFUIWidgetRole::KeepCourierCrest:
		return true;
	default:
		return false;
	}
}

/**
 * Returns true for explicit full-container backing widgets whose vanilla brush
 * ImageSize is intentionally (0,0) or default (32,32) because they stretch to
 * fill a parent Overlay or CanvasPanel rather than dictating a minimum size.
 */
[[nodiscard]] inline bool IsFullContainerBackingWidget(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	if (EqualsIgnoreCase(WidgetName, "Image_0")
		&& (ContainsCaseInsensitive(OuterClassName, "ContentBackground")
			|| ContainsCaseInsensitive(OuterClassName, "AlternateContentBackground")))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_Window_DarkMode")
		&& (ContainsCaseInsensitive(WidgetName, "Background")
			|| ContainsCaseInsensitive(WidgetName, "BG")))
	{
		return true;
	}
	if ((ContainsCaseInsensitive(OuterClassName, "Widget_Manufacturing")
			&& !ContainsCaseInsensitive(OuterClassName, "Widget_ManufacturingButton")
			&& (EqualsIgnoreCase(WidgetName, "mFrameBG")
				|| EqualsIgnoreCase(WidgetName, "Image_0")
				|| EqualsIgnoreCase(WidgetName, "Image_1")))
		|| (ContainsCaseInsensitive(OuterClassName, "Widget_Map")
			&& EqualsIgnoreCase(WidgetName, "Background"))
		|| ((ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplayModule_Input_Generator")
				|| ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplay_Generator"))
			&& EqualsIgnoreCase(WidgetName, "mBackground")))
	{
		return true;
	}
	return false;
}

/**
 * Returns true for full-container / floating-card backings whose Brush.ImageSize defaults
 * to (32, 32) at NativeConstruct inside Overlay/SizeBox slots (so CachedGeometry is (0, 0)
 * until Slate arranges the widget or its tab becomes active) and should defer to the
 * one-shot post-layout retry instead of being permanently rejected by the small-card guard.
 */
[[nodiscard]] inline bool IsPostLayoutRetryContainerWidget(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	if (ContainsCaseInsensitive(OuterClassName, "Widget_Map")
		&& EqualsIgnoreCase(WidgetName, "Background"))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "BPW_VehiclePathInfo")
		&& EqualsIgnoreCase(WidgetName, "Border_0"))
	{
		return true;
	}
	if ((ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplayModule_Input_Generator")
			|| ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplay_Generator"))
		&& EqualsIgnoreCase(WidgetName, "mBackground"))
	{
		return true;
	}
	return false;
}

/**
 * Returns true ONLY for explicit compact window-chrome bars and slot/switch housings
 * whose intentional vanilla dimensions (<112x56) should bypass the generic large-card
 * size guard without opening the guard to HUD prompts or badges.
 */
[[nodiscard]] inline bool IsExplicitSmallChromeOrSlotBackingWidget(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	if (ContainsCaseInsensitive(OuterClassName, "Widget_Window_DarkMode")
		&& EqualsIgnoreCase(WidgetName, "mBottomBar"))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_PlayerInventoryAddon")
		&& EqualsIgnoreCase(WidgetName, "mTrashBG"))
	{
		return true;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_StandbyButton")
		&& EqualsIgnoreCase(WidgetName, "StandbyButtonBorder"))
	{
		return true;
	}
	return false;
}

/**
 * Universal size/role guard: blocks large brass-framed card/panel brushes on small
 * prompt/hint/keybind/badge/HUD widgets while allowing full menu window frames,
 * verified static chassis materials, explicit compact chrome/slot housings, and
 * full-container backings.
 */
[[nodiscard]] inline bool ShouldBlockLargeCardBrushForLayout(
	EFFUIWidgetRole Role,
	double EffectiveW,
	double EffectiveH,
	bool bFillsFixedParentContainer,
	bool bIsReplaceableStaticChassis,
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	if (!IsLargeCardPanelRole(Role))
	{
		return false;
	}
	if (IsCompactHudOrHintWidgetClass(OuterClassName)
		|| ContainsCaseInsensitive(OuterClassName, "Widget_PlayerInteraction")
		|| ContainsCaseInsensitive(OuterClassName, "Widget_PlayerHealthBar")
		|| ContainsCaseInsensitive(OuterClassName, "Widget_Hotbar"))
	{
		return true;
	}
	if (IsExplicitSmallChromeOrSlotBackingWidget(WidgetName, OuterClassName))
	{
		return false;
	}
	if (bIsReplaceableStaticChassis || bFillsFixedParentContainer)
	{
		return false;
	}
	if (IsFullContainerBackingWidget(WidgetName, OuterClassName))
	{
		if (EffectiveW > 1.0 && EffectiveH > 1.0 && EffectiveW < 110.0 && EffectiveH < 56.0)
		{
			return true;
		}
		return false;
	}
	if (EffectiveW <= 1.0 || EffectiveH <= 1.0)
	{
		return true;
	}
	if (EffectiveW <= 112.0 || EffectiveH <= 56.0)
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

/**
 * Evaluates text color legibility against the ACTUAL linear backing luminance
 * (light parchment/un-themed white screen vs. dark wood) rather than blindly assuming
 * dark wood. When bPreserveWarmAccents is true (URichTextBlock style rows & semantic
 * counters), warm amber/orange tags stay warm, arcane purple tags lift along their hue,
 * and dark neutral grey rows map to MutedParchment on dark wood.
 */
[[nodiscard]] inline FLinearRGBA EnforceLegibleTextColorForBacking(
	const float R, const float G, const float B, const float A,
	const float BackingLuminance,
	const bool bIsLockedHint,
	const bool bPreserveWarmAccents = false,
	const float SubordinateGreyAlpha = 1.0f) noexcept
{
	// Strict zero-opacity guard: NEVER reveal intentionally hidden/faded-out text.
	if (A <= Tokens::kZeroOpacityThreshold)
	{
		return FLinearRGBA{R, G, B, A};
	}

	const float Luma = 0.2126f * R + 0.7152f * G + 0.0722f * B;
	const float MaxC = (R > G) ? ((R > B) ? R : B) : ((G > B) ? G : B);
	const float MinC = (R < G) ? ((R < B) ? R : B) : ((G < B) ? G : B);
	const float Chroma = MaxC - MinC;

	// Light backing (parchment inset or un-themed white TXUI_Screen / ProductionDisplay_White)
	if (BackingLuminance >= Tokens::kLightBackingLuminanceThreshold)
	{
		if (bIsLockedHint)
		{
			if (Luma > 0.38f)
			{
				return HexToLinearRGBA(0x4A3828u, (A < 0.85f) ? 0.88f : A);
			}
			return FLinearRGBA{R, G, B, A};
		}
		if (Chroma >= 0.09f && Luma <= 0.42f)
		{
			return FLinearRGBA{R, G, B, A};
		}
		if (Luma > 0.32f || Chroma < 0.09f)
		{
			return Tokens::TextBodyOnParchment(A);
		}
		return FLinearRGBA{R, G, B, A};
	}

	// Dark backing (Mahogany / SidebarWalnut / AgedOak)
	if (bIsLockedHint)
	{
		if (Luma < 0.42f || A < 0.80f)
		{
			return Tokens::TextMutedOnWood();
		}
		return FLinearRGBA{R, G, B, (A < 0.85f) ? 0.90f : A};
	}

	if (bPreserveWarmAccents)
	{
		// Preserve warm amber/orange rate numbers (e.g. FontStyle_PerMinuteText::OrangeSmall #E59344)
		if (R > 0.55f && G > 0.14f && G < 0.55f && B < 0.18f && (R - B) > 0.40f)
		{
			return FLinearRGBA{R, G, B, (A < 0.92f) ? 0.92f : A};
		}
		// Lift dark arcane violet/purple (e.g. Somersloop #9F6D9F) proportionally along its hue
		if (R > 0.25f && B > 0.25f && G < R * 0.70f && G < B * 0.70f && Luma < 0.40f)
		{
			const float SafeLuma = (Luma > 0.05f) ? Luma : 0.05f;
			const float Scale = 0.42f / SafeLuma;
			const float OutR = (R * Scale > 1.0f) ? 1.0f : (R * Scale);
			const float OutG = (G * Scale > 1.0f) ? 1.0f : (G * Scale);
			const float OutB = (B * Scale > 1.0f) ? 1.0f : (B * Scale);
			return FLinearRGBA{OutR, OutG, OutB, (A < 0.95f) ? 0.95f : A};
		}
		// Keep dark neutral secondary/inactive labels (e.g. GreySmall "per minute" or
		// inactive Spire stepper Grey* rows) subordinate yet legible.
		if (Chroma < 0.09f && Luma < 0.35f)
		{
			return Tokens::TextMutedOnWood(SubordinateGreyAlpha);
		}
	}

	// Active/standard text on dark wood: lift dark text, low-opacity text, neutral greys/whites,
	// and harsh FICSIT orange (#FA9549) to Ivory Gold; preserve chromatic high-luma semantic colors.
	if (Luma < 0.35f || (A < 0.75f && A > Tokens::kZeroOpacityThreshold) || IsNeutralGreyOrHarshOrangeOrWhite(R, G, B, A))
	{
		return Tokens::TextBodyOnWood();
	}
	return FLinearRGBA{R, G, B, (A > Tokens::kZeroOpacityThreshold && A < 0.90f) ? 0.90f : A};
}

[[nodiscard]] inline FLinearRGBA EnforceLegibleTextColorOnWood(
	const float R, const float G, const float B, const float A, const bool bIsLockedHint) noexcept
{
	return EnforceLegibleTextColorForBacking(R, G, B, A, 0.04f, bIsLockedHint, false);
}

[[nodiscard]] inline bool IsSpireStepperRichTextWidget(
	std::string_view WidgetName,
	std::string_view OuterClassName) noexcept
{
	return ContainsCaseInsensitive(OuterClassName, "SpaceElevator")
		&& (EqualsIgnoreCase(WidgetName, "mLoadText")
			|| EqualsIgnoreCase(WidgetName, "mSealText")
			|| EqualsIgnoreCase(WidgetName, "mSendText"));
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
		|| ContainsCaseInsensitive(WidgetName, "HorizontalLine")
		|| EqualsIgnoreCase(WidgetName, "div")
		|| EqualsIgnoreCase(WidgetName, "mDiv")
		|| (WidgetName.size() > 4 && EqualsIgnoreCase(WidgetName.substr(0, 4), "div_"))
		|| ContainsCaseInsensitive(WidgetName, "mNameDiv");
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

	// Widget_AutoScrollingContainer wraps tab titles (Widget_SlidingTabs_Button) and
	// shop card titles (BPW_ResourceSinkShop_Item) inside an invisible UButton
	// (BackgroundColor.A == 0). Preserve it untouched so it never gets turned into an
	// opaque BrushBtnNormal box that crowds icons or clips wrapped text.
	if (ContainsCaseInsensitive(OuterClassName, "Widget_AutoScrollingContainer"))
	{
		return EFFUIWidgetRole::Preserve;
	}

	if (IsDividerWidgetName(WidgetName))
	{
		return EFFUIWidgetRole::DividerBrass;
	}

	// Shared dark-mode content backing containers (40+ menus) wrap an unnamed Image_0
	// whose near-black fill creates black voids if left un-themed.
	if (EqualsIgnoreCase(WidgetName, "Image_0"))
	{
		if (ContainsCaseInsensitive(OuterClassName, "AlternateContentBackground"))
		{
			return EFFUIWidgetRole::PanelAgedOak;
		}
		if (ContainsCaseInsensitive(OuterClassName, "ContentBackground"))
		{
			return EFFUIWidgetRole::PanelSidebarWalnut;
		}
	}

	// Manufacturer INPUT/OUTPUT recipe panels (TXUI_Screen): theme as recessed walnut/brass
	// inset panels so they match the mahogany chassis and contrast cleanly behind light text.
	if ((EqualsIgnoreCase(WidgetName, "Image_0") || EqualsIgnoreCase(WidgetName, "Image_1"))
		&& ContainsCaseInsensitive(OuterClassName, "Widget_Manufacturing")
		&& !ContainsCaseInsensitive(OuterClassName, "Widget_ManufacturingButton"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	// Window chrome bars: bottom bar matches mahogany frame; header bar uses rivet-free
	// dark walnut (TabInactive) so no brass rivet sits behind Tab 0 ("Select Recipe").
	if (ContainsCaseInsensitive(OuterClassName, "Widget_Window_DarkMode"))
	{
		if (EqualsIgnoreCase(WidgetName, "mBottomBar"))
		{
			return EFFUIWidgetRole::PanelMahogany;
		}
		if (EqualsIgnoreCase(WidgetName, "mHeaderBG"))
		{
			return EFFUIWidgetRole::TabInactive;
		}
	}

	// Guild Shop 100px header backdrop: use dark walnut/brass PanelSidebarWalnut instead of
	// HeaderBrassPlaque so no mid-height side rivet or thick 25% border collides with the
	// FANTIS GUILD crest (Left=20, Top=20) and sub-label (Left=20, Top=52).
	if (ContainsCaseInsensitive(OuterClassName, "BPW_ResourceSinkShop")
		&& !ContainsCaseInsensitive(OuterClassName, "ResourceSinkShop_Item")
		&& EqualsIgnoreCase(WidgetName, "mHeaderBG"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	// Explicit dark walnut/brass slot and switch housings (keeps TrashIcon & switch art intact).
	if (ContainsCaseInsensitive(OuterClassName, "Widget_PlayerInventoryAddon")
		&& EqualsIgnoreCase(WidgetName, "mTrashBG"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}
	if (ContainsCaseInsensitive(OuterClassName, "Widget_StandbyButton")
		&& EqualsIgnoreCase(WidgetName, "StandbyButtonBorder"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (!IsExplicitChromeImage(WidgetName, ResourceName))
	{
		return EFFUIWidgetRole::Preserve;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Hotbar")
		|| ContainsCaseInsensitive(WidgetName, "Hotbar"))
	{
		// Hotbar container hosts the 40x40 circular page badge (Image_40) + dynamic indicator
		// materials, and HotbarEntry uses dynamic MM_UI_HotbarEntryBackground + 16x16 mNumberTextBG.
		// Never replace these compact HUD elements with 512x80 beams or 128x128 slot cards.
		return EFFUIWidgetRole::Preserve;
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
			|| ContainsCaseInsensitive(OuterClassName, "QuickButton")
			|| ContainsCaseInsensitive(OuterClassName, "ShortcutRadial")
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
		|| ContainsCaseInsensitive(WidgetName, "Warning")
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

	if (ContainsCaseInsensitive(OuterClassName, "PowerCircuitGraph")
		&& (EqualsIgnoreCase(WidgetName, "mGraphFrame")
			|| EqualsIgnoreCase(WidgetName, "mWhiteBG")))
	{
		return EFFUIWidgetRole::Preserve;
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
		|| ContainsCaseInsensitive(OuterClassName, "BPW_TrainMenuLabel")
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

	if (ContainsCaseInsensitive(OuterClassName, "Widget_ManualManufacturing")
		&& ContainsCaseInsensitive(WidgetName, "mCraftButtonBG"))
	{
		return EFFUIWidgetRole::PanelAgedOak;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Map")
		&& EqualsIgnoreCase(WidgetName, "Background"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "BPW_VehiclePathInfo")
		&& EqualsIgnoreCase(WidgetName, "Border_0"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Manufacturing")
		&& EqualsIgnoreCase(WidgetName, "mFrameBG"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Fusebox")
		&& EqualsIgnoreCase(WidgetName, "SwitchBackground"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if ((ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplayModule_Input_Generator")
			|| ContainsCaseInsensitive(OuterClassName, "BPW_ProductionDisplay_Generator"))
		&& EqualsIgnoreCase(WidgetName, "mBackground"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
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

	// Widget_AutoScrollingContainer wraps tab titles (Widget_SlidingTabs_Button) and
	// shop card titles (BPW_ResourceSinkShop_Item) inside an invisible UButton
	// (BackgroundColor.A == 0). Preserve it untouched so it never gets turned into an
	// opaque BrushBtnNormal box that crowds icons or clips wrapped text.
	if (ContainsCaseInsensitive(OuterClassName, "Widget_AutoScrollingContainer"))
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
		return EFFUIWidgetRole::Preserve;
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
			|| ContainsCaseInsensitive(OuterClassName, "QuickButton")
			|| ContainsCaseInsensitive(OuterClassName, "ShortcutRadial")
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
		|| ContainsCaseInsensitive(OuterClassName, "ProgressBar")
		|| EqualsIgnoreCase(WidgetName, "mProgress"))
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
		|| ContainsCaseInsensitive(OuterClassName, "BPW_TrainMenuLabel")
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

	if (ContainsCaseInsensitive(OuterClassName, "Widget_ManualManufacturing")
		&& ContainsCaseInsensitive(WidgetName, "mCraftButtonBG"))
	{
		return EFFUIWidgetRole::PanelAgedOak;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Map")
		&& EqualsIgnoreCase(WidgetName, "Background"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "BPW_VehiclePathInfo")
		&& EqualsIgnoreCase(WidgetName, "Border_0"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
	}

	if (ContainsCaseInsensitive(OuterClassName, "Widget_Manufacturing")
		&& EqualsIgnoreCase(WidgetName, "mFrameBG"))
	{
		return EFFUIWidgetRole::PanelSidebarWalnut;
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

inline bool IsInsideVanillaTooltipAnnotation(std::string_view Text, const size_t Pos) noexcept
{
	// Protect both "(Vanilla: ...)" and line-leading/standalone "Vanilla: ..." reference
	// annotations emitted by FormatTooltipDescription() / ShowVanillaNamesInTooltips.
	static constexpr std::string_view kVanillaMarker = "vanilla:";
	size_t Search = 0;
	while (Search + kVanillaMarker.size() <= Text.size())
	{
		bool bMatch = true;
		for (size_t j = 0; j < kVanillaMarker.size(); ++j)
		{
			if (std::tolower(static_cast<unsigned char>(Text[Search + j])) != kVanillaMarker[j])
			{
				bMatch = false;
				break;
			}
		}
		if (!bMatch)
		{
			++Search;
			continue;
		}
		if (Search > 0 && IsWordCharAscii(Text[Search - 1]))
		{
			++Search;
			continue;
		}
		size_t SpanStart = Search;
		size_t SpanEnd = Text.size();
		if (Search > 0 && Text[Search - 1] == '(')
		{
			SpanStart = Search - 1;
			const size_t CloseParen = Text.find(')', Search + kVanillaMarker.size());
			SpanEnd = (CloseParen == std::string_view::npos) ? Text.size() : (CloseParen + 1);
		}
		else
		{
			const size_t NextNewline = Text.find('\n', Search + kVanillaMarker.size());
			SpanEnd = (NextNewline == std::string_view::npos) ? Text.size() : NextNewline;
		}
		if (Pos >= SpanStart && Pos < SpanEnd)
		{
			return true;
		}
		Search = SpanEnd;
	}
	return false;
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
	const bool bCheckLeftBoundary = IsWordCharAscii(Needle.front());
	const bool bCheckRightBoundary = IsWordCharAscii(Needle.back());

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
		if (bCheckLeftBoundary && SearchPos > 0 && IsWordCharAscii(InOutText[SearchPos - 1]))
		{
			++SearchPos;
			continue;
		}
		const size_t AfterIdx = SearchPos + Needle.size();
		if (bCheckRightBoundary && AfterIdx < InOutText.size() && IsWordCharAscii(InOutText[AfterIdx]))
		{
			++SearchPos;
			continue;
		}
		if (IsInsideVanillaTooltipAnnotation(InOutText, SearchPos))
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
 * (preserving surrounding verbs, key hints, `(Vanilla: ...)` reference annotations,
 * and `<Bold>...</>` rich-text markup).
 * Returns an empty string when no replacement applies. Strictly idempotent.
 */
[[nodiscard]] inline std::string RewriteAlwaysOnFantasyUIText(std::string_view Input)
{
	if (Input.empty())
	{
		return {};
	}
	if (Input.find('<') == std::string_view::npos && !ContainsCaseInsensitive(Input, "vanilla:"))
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
