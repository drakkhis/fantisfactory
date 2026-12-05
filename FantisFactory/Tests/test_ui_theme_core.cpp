#include "UI/FantisUIThemeCore.h"

#include <cassert>
#include <cmath>
#include <iostream>

using namespace FantisFactoryUI;

namespace
{
void TestPaletteConversions()
{
	const FLinearRGBA Mahogany = HexToLinearRGBA(Palette::kDeepMahoganyHex);
	assert(Mahogany.R > Mahogany.G && Mahogany.G > Mahogany.B);
	assert(Mahogany.A == 1.0f);

	const FLinearRGBA Aether = HexToLinearRGBA(Palette::kAetherCyanHex);
	assert(Aether.B > 0.9f && Aether.G > 0.7f && Aether.R < 0.1f);

	const FLinearRGBA Ember = HexToLinearRGBA(Palette::kEmberAmberHex);
	assert(Ember.R > 0.9f && Ember.G > 0.2f && Ember.B < 0.1f);

	const FLinearRGBA Vellum = HexToLinearRGBA(Palette::kVellumCreamHex);
	assert(Vellum.R > 0.7f && Vellum.G > 0.6f && Vellum.B > 0.4f);
}

void TestImagePreservation()
{
	// Item icons and custom FantisFactory slides/crystals must NEVER be overwritten
	assert(ShouldPreserveOriginalImage("ItemIcon", "T_Icon_TimberPlank_256", "Widget_InventorySlot_C"));
	assert(ShouldPreserveOriginalImage("Image_0", "T_FF_Slide_P1_S0_TopBanner", "FFPresentationSlideWidget"));
	assert(ShouldPreserveOriginalImage("ButtonImage", "T_UI_HubCrystal_Active", "Widget_TradingPost_LaunchButton_C"));
	assert(ShouldPreserveOriginalImage("Minimap", "T_Map_World", "Widget_Map_C"));

	// Generic chrome backgrounds SHOULD be themed
	assert(!ShouldPreserveOriginalImage("WindowBackground", "DarkGrayPanel", "Widget_Window_DarkMode_C"));
	assert(!ShouldPreserveOriginalImage("SlotBg", "InventorySlot_BG", "Widget_InventorySlot_C"));

	// BuildMenu InfoBox preview & unnamed/divider UImages must NEVER be 9-sliced as Grimoire/Panel
	assert(ClassifyImageRole("mBuildingImage", "Widget_BuildMenu_InfoBox_C", "") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("Preview", "Widget_BuildMenu_InfoBox_C", "T_White") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("Image_42", "Widget_BuildMenu_InfoBox_C", "T_White") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mDividerLeft", "Widget_BuildMenu_InfoBox_C", "T_White") == EFFUIWidgetRole::DividerBrass);
	assert(ClassifyImageRole("WindowBackground", "Widget_BuildMenu_C", "DarkPanel") == EFFUIWidgetRole::PanelMahogany);
}

void TestRoleClassification()
{
	assert(ClassifyWidgetRole("HealthBar", "Widget_PlayerHealthBar_C", "T_White") == EFFUIWidgetRole::ProgressHealthElixir);
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Smelter_C", "T_Progress") == EFFUIWidgetRole::ProgressEmber);
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Constructor_C", "T_Progress") == EFFUIWidgetRole::ProgressAether);
	assert(ClassifyWidgetRole("HotbarBg", "Widget_HotbarContainer_C", "T_BG") == EFFUIWidgetRole::HotbarContainer);
	assert(ClassifyWidgetRole("HotbarSlot", "Widget_HotbarEntry_C", "T_Slot") == EFFUIWidgetRole::HotbarSlot);
	assert(ClassifyWidgetRole("CompassRing", "Widget_Compass_new_C", "T_Compass") == EFFUIWidgetRole::CompassAstrolabe);
	assert(ClassifyWidgetRole("RadialBG", "Widget_RadialMenu_C", "T_Wheel") == EFFUIWidgetRole::RadialWheel);
	assert(ClassifyWidgetRole("BuildCatalog", "Widget_BuildMenu_C", "T_Panel") == EFFUIWidgetRole::GrimoireCatalog);
	assert(ClassifyWidgetRole("OverclockSlider", "Widget_Overclock_C", "T_Track") == EFFUIWidgetRole::OverclockSlider);
	assert(ClassifyWidgetRole("TooltipBG", "Widget_Tooltip_C", "T_Dark") == EFFUIWidgetRole::PanelAgedOak);
	assert(ClassifyWidgetRole("InfoBoxBG", "Widget_BuildMenu_InfoBox_C", "T_Dark") == EFFUIWidgetRole::PanelAgedOak);
	assert(ClassifyWidgetRole("SidebarBG", "Widget_Codex_Container_C", "T_Dark") == EFFUIWidgetRole::PanelSidebarWalnut);
	assert(ClassifyWidgetRole("ParchmentArea", "Widget_Codex_Mail_C", "T_Dark") == EFFUIWidgetRole::ParchmentInset);
	assert(ClassifyWidgetRole("WindowTitle", "Widget_Window_DarkMode_C", "T_Bar") == EFFUIWidgetRole::HeaderBrassPlaque);
	assert(ClassifyWidgetRole("SearchBg", "BPW_QuickSearch_C", "T_Dark") == EFFUIWidgetRole::InputWalnutField);
	assert(ClassifyImageRole("HazardBG", "Widget_Manufacturing_Warning_C", "TX_Hazard") == EFFUIWidgetRole::BannerWarningParchment);
	assert(ClassifyImageRole("PodImg", "Widget_TradingPost_ShipAwayFeedback_C", "TX_DropShip") == EFFUIWidgetRole::KeepCourierCrest);
}

void TestContrastAndHeaders()
{
	// Neutral grey, white, and FICSIT orange should be neutralized
	assert(IsNeutralGreyOrHarshOrangeOrWhite(0.25f, 0.25f, 0.25f, 1.0f));
	assert(IsNeutralGreyOrHarshOrangeOrWhite(1.0f, 1.0f, 1.0f, 1.0f));
	assert(IsNeutralGreyOrHarshOrangeOrWhite(0.95f, 0.30f, 0.06f, 1.0f));
	// Warm walnut & antique brass should NOT be flagged for replacement
	const FLinearRGBA Brass = HexToLinearRGBA(Palette::kAntiqueBrassHex);
	assert(!IsNeutralGreyOrHarshOrangeOrWhite(Brass.R, Brass.G, Brass.B, 1.0f));

	// Dark/low-opacity locked text must lift to readable muted parchment
	const FLinearRGBA Lifted = EnforceLegibleTextColorOnWood(0.15f, 0.15f, 0.15f, 0.45f, true);
	assert(Lifted.A >= 0.85f && Lifted.R > 0.45f);

	// Header normalization prevents truncation and removes FICSIT labels
	assert(NormalizeFantasyHeaderText("PROJECT ASSEMBLY") == "THE GREAT WORK");
	assert(NormalizeFantasyHeaderText("AWESOME Shop") == "Guild Shop");
	assert(NormalizeFantasyHeaderText("FICSIT AWESOME Sh") == "Guild Shop");
	assert(NormalizeFantasyHeaderText("MAM") == "SCHOLAR'S STUDY");
	assert(IsOverlayHitboxButtonName("mShopItemButton", "BPW_ResourceSinkShop_Item_C"));
	assert(IsOverlayHitboxButtonName("mButton", "BPW_ResourceSinkShop_CategoryButtons_C"));
	assert(ShouldPreserveOriginalImage("PioneerSilhouette", "T_Pioneer", "Widget_PlayerEquipmentInventory_C"));
	assert(ClassifyImageRole("mScreenFrame", "Widget_ManualManufacturing_C", "TX_ScreenFrame") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mMetalModule", "Widget_ManualManufacturing_C", "TX_MetalModule") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mScreenOverlay", "Widget_ManualManufacturing_C", "TX_Overlay") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mScreenShade", "Widget_SmallManufacturingScreen_C", "TX_Shade") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mShine", "Widget_SmallManufacturingScreen_C", "TX_Shine") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("Image_173", "Widget_SmallManufacturingScreen_C", "TX_Other") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mBG", "Widget_SmallManufacturingScreen_C", "TX_White") == EFFUIWidgetRole::PanelMahogany);
	assert(ClassifyImageRole("OverclockPanelLocked", "Widget_Overclock_C", "OverclockPanelLocked") == EFFUIWidgetRole::CoverBrassHatch);
	assert(ClassifyWidgetRole("mLockedPanel", "BPW_AlienOverclocking_C", "OverclockPanelLocked") == EFFUIWidgetRole::CoverBrassHatch);
	assert(ClassifyWidgetRole("mOverClockPanel", "Widget_Overclock_C", "T_Dark") == EFFUIWidgetRole::PanelMahogany);
}
} // namespace

int main()
{
	TestPaletteConversions();
	TestImagePreservation();
	TestRoleClassification();
	TestContrastAndHeaders();
	std::cout << "test_ui_theme_core: ALL PASSED\n";
	return 0;
}
