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
	assert(ShouldPreserveOriginalImage("ItemIcon", "T_Icon_HC_StoneBloomery_256", "Widget_InventorySlot_C"));
	assert(ShouldPreserveOriginalImage("SignIcon", "T_Icon_Mono_SteamBoiler_256", "BPW_SignPrefab_C"));
	assert(ShouldPreserveOriginalImage("TapeThumb", "T_FF_Tape_Medieval_Icon", "Widget_Boombox_C"));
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
	assert(ClassifyWidgetRole("ProgressBarHealth", "Widget_PlayerHealthBar_C", "T_White") == EFFUIWidgetRole::ProgressHealthElixir);
	assert(ClassifyImageRole("BG", "Widget_PlayerHealthBar_C", "") == EFFUIWidgetRole::Preserve);
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Smelter_C", "T_Progress") == EFFUIWidgetRole::ProgressEmber);
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Constructor_C", "T_Progress") == EFFUIWidgetRole::ProgressAether);
	assert(ClassifyWidgetRole("HotbarBg", "Widget_HotbarContainer_C", "T_BG") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("Image_40", "Widget_HotbarContainer_C", "Circle_Background") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mNumberTextBG", "Widget_HotbarEntry_C", "") == EFFUIWidgetRole::Preserve);
	assert(ClassifyWidgetRole("CompassRing", "Widget_Compass_new_C", "T_Compass") == EFFUIWidgetRole::CompassAstrolabe);
	assert(ClassifyWidgetRole("mCompassLine", "Widget_Compass_new_C", "MM_UI_CompassLine") == EFFUIWidgetRole::Preserve);
	assert(ClassifyWidgetRole("mVisorBackground", "Widget_Compass_new_C", "visor_top_background") == EFFUIWidgetRole::Preserve);
	assert(ClassifyWidgetRole("RadialBG", "Widget_RadialMenu_C", "T_Wheel") == EFFUIWidgetRole::RadialWheel);
	assert(ClassifyWidgetRole("Background", "Widget_RadialMenuButton_C", "T_BG") == EFFUIWidgetRole::Preserve);
	assert(ClassifyWidgetRole("Selection", "Widget_RadialMenu_C", "Radial_Circle_Material") == EFFUIWidgetRole::Preserve);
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

	// Active text on wood: white, dark grey, and FICSIT orange convert to Ivory Gold; chromatic semantic colors stay preserved
	const FLinearRGBA Ivory = HexToLinearRGBA(Palette::kIvoryGoldHex, 1.0f);
	const FLinearRGBA FromWhite = EnforceLegibleTextColorOnWood(1.0f, 1.0f, 1.0f, 1.0f, false);
	const FLinearRGBA FromOrange = EnforceLegibleTextColorOnWood(0.95f, 0.30f, 0.06f, 1.0f, false);
	const FLinearRGBA FromDarkBlue = EnforceLegibleTextColorOnWood(0.05f, 0.10f, 0.30f, 1.0f, false);
	assert(std::fabs(FromWhite.R - Ivory.R) < 1e-4f && std::fabs(FromWhite.G - Ivory.G) < 1e-4f);
	assert(std::fabs(FromOrange.R - Ivory.R) < 1e-4f && std::fabs(FromOrange.B - Ivory.B) < 1e-4f);
	assert(std::fabs(FromDarkBlue.R - Ivory.R) < 1e-4f);
	const FLinearRGBA FromEmerald = EnforceLegibleTextColorOnWood(0.15f, 0.85f, 0.25f, 0.80f, false);
	assert(std::fabs(FromEmerald.R - 0.15f) < 1e-4f && std::fabs(FromEmerald.G - 0.85f) < 1e-4f && FromEmerald.A >= 0.90f);
	const FLinearRGBA Aether = HexToLinearRGBA(Palette::kAetherCyanHex);
	const FLinearRGBA FromAether = EnforceLegibleTextColorOnWood(Aether.R, Aether.G, Aether.B, 1.0f, false);
	assert(std::fabs(FromAether.B - Aether.B) < 1e-4f && FromAether.R < 0.1f);

	// Header normalization prevents truncation and removes FICSIT labels
	assert(NormalizeFantasyHeaderText("PROJECT ASSEMBLY") == "THE GREAT WORK");
	assert(NormalizeFantasyHeaderText("Project Assembly") == "The Great Work");
	assert(NormalizeFantasyHeaderText("AWESOME Shop") == "Guild Shop");
	assert(NormalizeFantasyHeaderText("FICSIT AWESOME Sh") == "Guild Shop");
	assert(NormalizeFantasyHeaderText("AWESOME SINK") == "TRIBUTE KILN");
	assert(NormalizeFantasyHeaderText("AWESOME Sink") == "Guild Tribute Kiln");
	assert(NormalizeFantasyHeaderText("MAM") == "SCHOLAR'S STUDY");
	assert(NormalizeFantasyHeaderText("M.A.M.") == "SCHOLAR'S STUDY");
	assert(NormalizeFantasyHeaderText("M.A.M") == "SCHOLAR'S STUDY");
	assert(NormalizeFantasyHeaderText("Molecular Analysis Machine") == "Scholar's Study");
	assert(NormalizeFantasyHeaderText("MOLECULAR ANALYSIS MACHINE") == "SCHOLAR'S STUDY");
	assert(NormalizeFantasyHeaderText("Hard Drive Library") == "Cipher-Slate Archive");
	assert(NormalizeFantasyHeaderText("Hard Drive Scanner") == "Decipher Cipher-Slate");
	assert(NormalizeFantasyHeaderText("Scan Hard Drive") == "Decipher Cipher-Slate");
	assert(NormalizeFantasyHeaderText("Space Elevator") == "Spire of Ascension");
	assert(NormalizeFantasyHeaderText("SPACE ELEVATOR") == "SPIRE OF ASCENSION");
	assert(NormalizeFantasyHeaderText("HUB Terminal") == "The Keep");
	assert(NormalizeFantasyHeaderText("HUB") == "THE KEEP");
	assert(NormalizeFantasyHeaderText("The HUB") == "The Keep");
	assert(NormalizeFantasyHeaderText("FICSIT Toilet") == "Void Privy");
	assert(NormalizeFantasyHeaderText("Printable Coupons") == "Printable Writs");
	assert(NormalizeFantasyHeaderText("Print Coupon") == "Issue Writ");
	assert(NormalizeFantasyHeaderText("FICSIT Coupon") == "Guild Writ");
	assert(NormalizeFantasyHeaderText("Throughput Monitor") == "Brass Tally Chronometer");
	assert(NormalizeFantasyHeaderText("Dimensional Depot") == "Dimensional Rift Vault");
	assert(NormalizeFantasyHeaderText("Drop Pod") == "Fallen Guild Vessel");
	assert(NormalizeFantasyHeaderText("Portable Miner") == "Hand Dredge Rig");
	assert(NormalizeFantasyHeaderText("Factory Cart") == "Clockwork Automaton");
	assert(NormalizeFantasyHeaderText("Factory Cart\xE2\x84\xA2") == "Clockwork Automaton");
	assert(NormalizeFantasyHeaderText("FACTORY CART\xE2\x84\xA2") == "CLOCKWORK AUTOMATON");
	assert(NormalizeFantasyHeaderText("Golden Factory Cart\xE2\x84\xA2") == "Gilded Clockwork Automaton");
	assert(NormalizeFantasyHeaderText("GOLDEN FACTORY CART\xE2\x84\xA2") == "GILDED CLOCKWORK AUTOMATON");
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Drive <Bold>Factory Cart\xE2\x84\xA2</>") == "Press [E] to Drive <Bold>Clockwork Automaton</>");
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Open Factory Cart\xE2\x84\xA2") == "Press [E] to Open Clockwork Automaton");
	assert(RewriteAlwaysOnFantasyUIText("Pick Up Factory Cart\xE2\x84\xA2") == "Pick Up Clockwork Automaton");
	assert(RewriteAlwaysOnFantasyUIText("Factory Cart\xE2\x84\xA2 Inventory") == "Clockwork Automaton Inventory");
	assert(RewriteAlwaysOnFantasyUIText("Place Golden FICSIT Factory Cart\xE2\x84\xA2") == "Place Gilded Clockwork Automaton");
	assert(RewriteAlwaysOnFantasyUIText("DISMANTLE FACTORY CART\xE2\x84\xA2") == "DISMANTLE CLOCKWORK AUTOMATON");
	assert(NormalizeFantasyHeaderText("Cyber Wagon") == "Guild Timber Wagon");
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Drive <Bold>Cyber Wagon</>") == "Press [E] to Drive <Bold>Guild Timber Wagon</>");
	assert(RewriteAlwaysOnFantasyUIText("CYBER WAGON STORAGE") == "GUILD TIMBER WAGON STORAGE");
	assert(RewriteAlwaysOnFantasyUIText("Deliver to <Bold>Space Elevator</>") == "Deliver to <Bold>Spire of Ascension</>");
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Configure Space Elevator") == "Press [E] to Configure Spire of Ascension");
	assert(RewriteAlwaysOnFantasyUIText("Space Elevator Phase 1") == "Spire of Ascension Phase 1");
	assert(RewriteAlwaysOnFantasyUIText("AWESOME Sink Points: 12,400") == "Guild Tribute Kiln Points: 12,400");
	assert(RewriteAlwaysOnFantasyUIText("Hard Drive Library (3)") == "Cipher-Slate Archive (3)");
	assert(RewriteAlwaysOnFantasyUIText("Project Assembly Parts") == "The Great Work Parts");
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Open <Bold>AWESOME Shop</>") == "Press [E] to Open <Bold>Guild Shop</>");
	assert(NormalizeFantasyHeaderText("Press [E] to Configure Space Elevator").empty());
	assert(NormalizeFantasyHeaderText("AWESOME Sink Points: 12,400").empty());
	assert(RewriteAlwaysOnFantasyUIText("Press [E] to Drive <Bold>Clockwork Automaton</>").empty());
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_PlayerInteraction_C"));
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_Vehicle_C"));
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_ActorDetails_WheeledVehicle_C"));
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_HUDBox_Equipment_C"));
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_Hint_C"));
	assert(ShouldAlwaysNormalizePerFrameHudClass("Widget_DismantleMode_C"));
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("Widget_PlayerInteraction_C"));
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("Widget_Vehicle_C"));
	assert(NormalizeFantasyHeaderText("Personnel Elevator") == "Clockwork Personnel Lift");
	assert(NormalizeFantasyHeaderText("Select Portal") == "Select Astral Gate");
	assert(NormalizeFantasyHeaderText("Main Portal") == "Main Astral Gate");
	assert(NormalizeFantasyHeaderText("Portal") == "Astral Gate");
	assert(NormalizeFantasyHeaderText("Geothermal Generator") == "Geothermal Vent Tap");
	assert(NormalizeFantasyHeaderText("Train Station") == "Grand Railway Terminal");
	assert(NormalizeFantasyHeaderText("Drone Port") == "Arcane Familiar Rookery");
	assert(NormalizeFantasyHeaderText("Radar Tower") == "Astral Scrying Spire");
	assert(NormalizeFantasyHeaderText("Alien Power Augmenter") == "Astral Ley-Line Augmenter");
	assert(NormalizeFantasyHeaderText("Blueprint Designer") == "Guild Drafting Pavilion");
	assert(NormalizeFantasyHeaderText("Blueprint Designer Mk.1") == "Guild Drafting Pavilion");
	assert(NormalizeFantasyHeaderText("Blueprint Designer Mk.2") == "Grand Drafting Hall Mk.2");
	assert(NormalizeFantasyHeaderText("Blueprint Designer Mk.3") == "Grand Drafting Basilica Mk.3");
	assert(NormalizeFantasyHeaderText("Craft Bench") == "Stone Workbench");
	assert(NormalizeFantasyHeaderText("Equipment Workshop") == "Timber Workshop");
	assert(NormalizeFantasyHeaderText("Truck Station") == "Coach Depot");
	assert(NormalizeFantasyHeaderText("Lights Control Panel") == "Lantern Dimming Switchboard");
	assert(NormalizeFantasyHeaderText("Power Pole") == "Lantern Conduit Post");
	assert(NormalizeFantasyHeaderText("Power Storage") == "Aether Capacitor");
	assert(NormalizeFantasyHeaderText("Power Switch") == "Conduit Cut-Off Lever");
	assert(NormalizeFantasyHeaderText("Priority Power Switch") == "Priority Cut-Off Lever");
	assert(NormalizeFantasyHeaderText("FICSMAS Advent Calendar") == "Solstice Advent Calendar");

	// Idempotency & false-positive guards
	static constexpr std::array<std::string_view, 12> kExpectedOutputs = {
		"Scholar's Study", "SCHOLAR'S STUDY", "Cipher-Slate Archive", "Spire of Ascension",
		"The Keep", "Void Privy", "Guild Tribute Kiln", "Guild Shop",
		"Dimensional Rift Vault", "Guild Drafting Pavilion", "Astral Gate", "Solstice Advent Calendar"
	};
	for (const std::string_view Out : kExpectedOutputs)
	{
		assert(NormalizeFantasyHeaderText(Out).empty());
	}
	assert(NormalizeFantasyHeaderText("Iron Stackable Belt Portal").empty());
	assert(NormalizeFantasyHeaderText("Stone Bloomery").empty());
	assert(NormalizeFantasyHeaderText("This is a long descriptive sentence about Molecular Analysis Machine research trees that exceeds sixty four characters.").empty());

	assert(ShouldAlwaysNormalizeFantasyTitlesClass("Widget_Window_DarkMode_C"));
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("BPW_MAM_C"));
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("BPW_ResourceSinkShop_C"));
	assert(!ShouldAlwaysNormalizeFantasyTitlesClass("Widget_InventorySlot_C"));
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

void TestProjectAssemblyLaunchRewrite()
{
	assert(RewriteProjectAssemblyLaunchText("FICSIT Project Assembly Launcher") == "Arcane Spire Ascension Console");
	assert(RewriteProjectAssemblyLaunchText("Project Assembly Launcher") == "Arcane Spire Ascension Console");
	assert(RewriteProjectAssemblyLaunchText("CURRENT INSTRUCTION:") == "CURRENT RITE:");
	assert(RewriteProjectAssemblyLaunchText("CURRENT INSTRUCTION") == "CURRENT RITE");
	assert(RewriteProjectAssemblyLaunchText("Wipe Windows") == "Dust the Grimoires");
	assert(RewriteProjectAssemblyLaunchText("Check Oil") == "Feed the Familiar");
	assert(RewriteProjectAssemblyLaunchText("Heat Seats") == "Warm the Wizard's Tea");
	assert(RewriteProjectAssemblyLaunchText("Stabilizers") == "Ley-Line Stabilizers");
	assert(RewriteProjectAssemblyLaunchText("Fuel Injection Level") == "Aether Flow Attunement");
	assert(RewriteProjectAssemblyLaunchText("Gyroscopic Balancers") == "Harmonic Conduits");
	assert(RewriteProjectAssemblyLaunchText("Harmonic Conduits") == "Harmonic Conduits");
	assert(RewriteProjectAssemblyLaunchText("Balancers") == "Harmonic Conduits");
	assert(RewriteProjectAssemblyLaunchText("Bus Selector") == "Ward Seals");
	assert(RewriteProjectAssemblyLaunchText("LAUNCH") == "ASCEND");
	assert(RewriteProjectAssemblyLaunchText("Finalizing Preparations...") == "Harmonizing Celestial Wards...");
	assert(RewriteProjectAssemblyLaunchText("Preparations Complete!") == "All Wards Harmonized — Pull the Lever");
	assert(RewriteProjectAssemblyLaunchText("Pull the Launch Lever") == "Pull the Ascension Lever");

	// Dynamic step instructions preserving numerals and codes
	const std::string DynamicFuel = RewriteProjectAssemblyLaunchText("Set Fuel Injection Level to 5");
	assert(DynamicFuel == "Set Aether Flow Attunement to 5");
	assert(RewriteProjectAssemblyLaunchText(DynamicFuel) == DynamicFuel);

	const std::string DynamicStab = RewriteProjectAssemblyLaunchText("Set Left Stabilizer to 8");
	assert(DynamicStab == "Set Left Ley-Line Stabilizer to 8");
	assert(RewriteProjectAssemblyLaunchText(DynamicStab) == DynamicStab);

	const std::string DynamicSwitch = RewriteProjectAssemblyLaunchText("Toggle Balancer X");
	assert(DynamicSwitch == "Toggle Harmonic Conduit X");
	assert(RewriteProjectAssemblyLaunchText(DynamicSwitch) == DynamicSwitch);

	// Completion & status log strings from Buildables_UI (mValueTextObject / mPreviousValueTextObject)
	const std::string LogOil = RewriteProjectAssemblyLaunchText("> Oil Checked.....Completed!");
	assert(LogOil == "> Familiar Fed.....Completed!");
	assert(RewriteProjectAssemblyLaunchText(LogOil) == LogOil);

	const std::string LogWin = RewriteProjectAssemblyLaunchText("> Windows Wiped.....Completed!");
	assert(LogWin == "> Grimoires Dusted.....Completed!");
	assert(RewriteProjectAssemblyLaunchText(LogWin) == LogWin);

	const std::string LogTea = RewriteProjectAssemblyLaunchText("> Seats Heated.....Completed!");
	assert(LogTea == "> Wizard's Tea Warmed.....Completed!");
	assert(RewriteProjectAssemblyLaunchText(LogTea) == LogTea);

	const std::string ActBus = RewriteProjectAssemblyLaunchText("Activate Bus A0");
	assert(ActBus == "Activate Ward Seal A0");
	assert(RewriteProjectAssemblyLaunchText(ActBus) == ActBus);

	const std::string LogBus = RewriteProjectAssemblyLaunchText("> Bus C1 selected.....Completed!");
	assert(LogBus == "> Ward Seal C1 selected.....Completed!");
	assert(RewriteProjectAssemblyLaunchText(LogBus) == LogBus);

	const std::string TurnGyro = RewriteProjectAssemblyLaunchText("Turn Gyroscopic Balancer X On");
	assert(TurnGyro == "Turn Harmonic Conduit X On");
	assert(RewriteProjectAssemblyLaunchText(TurnGyro) == TurnGyro);

	const std::string LogGyro = RewriteProjectAssemblyLaunchText("> Gyroscopic Balancer Y turned Off.....Completed!");
	assert(LogGyro == "> Harmonic Conduit Y turned Off.....Completed!");
	assert(RewriteProjectAssemblyLaunchText(LogGyro) == LogGyro);

	const std::string LogStabL = RewriteProjectAssemblyLaunchText("L Stabilizer set to 9");
	assert(LogStabL == "L Ley-Line Stabilizer set to 9");
	assert(RewriteProjectAssemblyLaunchText(LogStabL) == LogStabL);

	const std::string LogStabR = RewriteProjectAssemblyLaunchText("R Stabilizer set to 4");
	assert(LogStabR == "R Ley-Line Stabilizer set to 4");
	assert(RewriteProjectAssemblyLaunchText(LogStabR) == LogStabR);

	const std::string LogKnob = RewriteProjectAssemblyLaunchText("Fuel Injection Level set to: 5");
	assert(LogKnob == "Aether Flow Attunement set to: 5");
	assert(RewriteProjectAssemblyLaunchText(LogKnob) == LogKnob);

	const std::string PrepDone = RewriteProjectAssemblyLaunchText("Preparations complete.");
	assert(PrepDone == "All Wards Harmonized — Pull the Lever.");
	assert(RewriteProjectAssemblyLaunchText(PrepDone) == PrepDone);

	const std::string LaunchBtn = RewriteProjectAssemblyLaunchText("Launch Project Assembly");
	assert(LaunchBtn == "Ascend the Spire");
	assert(RewriteProjectAssemblyLaunchText(LaunchBtn) == LaunchBtn);

	const std::string LaunchedMsg = RewriteProjectAssemblyLaunchText("Project Assembly Launched.\nPioneer purpose concluded.");
	assert(LaunchedMsg == "The Great Work Ascends.\nApprentice's Great Rite Concluded.");
	assert(RewriteProjectAssemblyLaunchText(LaunchedMsg) == LaunchedMsg);

	// Idempotent across already-rewritten labels
	assert(RewriteProjectAssemblyLaunchText("Arcane Spire Ascension Console") == "Arcane Spire Ascension Console");
	assert(RewriteProjectAssemblyLaunchText("Dust the Grimoires") == "Dust the Grimoires");
	assert(RewriteProjectAssemblyLaunchText("A0") == "A0");

	assert(ShouldThemeProjectAssemblyClass("BPW_ProjectAssemblyLaunch_C"));
	assert(ShouldThemeProjectAssemblyClass("BPW_PA_Launch_Knob_C"));
	assert(ShouldThemeProjectAssemblyClass("BPW_GameEndCredits_C"));
	assert(ShouldThemeProjectAssemblyClass("Widget_Credits_C"));
	assert(!ShouldThemeProjectAssemblyClass("Widget_InventorySlot_C"));

	// Top-right HUD GamePhase / Onboarding objective normalization (always-on, even with Steampunk UI off)
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("BPW_GamePhaseInfo_C"));
	assert(ShouldAlwaysNormalizeFantasyTitlesClass("BPW_OnboardingObjective_C"));
	assert(NormalizeFantasyHeaderText("Build the Space Elevator") == "Build the Spire of Ascension");
	assert(NormalizeFantasyHeaderText("BUILD THE SPACE ELEVATOR") == "BUILD THE SPIRE OF ASCENSION");
	assert(NormalizeFantasyHeaderText("Objective: Build the Space Elevator") == "Objective: Build the Spire of Ascension");
	assert(NormalizeFantasyHeaderText("OBJECTIVE: BUILD THE SPACE ELEVATOR") == "OBJECTIVE: BUILD THE SPIRE OF ASCENSION");
	assert(NormalizeFantasyHeaderText("Space Elevator") == "Spire of Ascension");
}

void TestExclusionsAndGuards()
{
	// Package allowlist: ONLY /Game/FactoryGame/ is vanilla FactoryGame UI
	assert(IsVanillaFactoryGamePackage("/Game/FactoryGame/Interface/UI/InGame/Inventory/Widget_Inventory"));
	assert(!IsVanillaFactoryGamePackage("/SML/UI/ModList/Widget_Mod"));
	assert(!IsVanillaFactoryGamePackage("/HudItemTooltips/UI/Tooltip"));
	assert(!IsVanillaFactoryGamePackage("/FantisFactory/UI/Presentation/FFPresentationSlideWidget"));
	assert(!IsVanillaFactoryGamePackage("/FantisFactoryIcons/UI/Theme/T_UI_FF_Panel_Mahogany"));
	assert(!IsVanillaFactoryGamePackage("/Script/FactoryGame"));
	assert(!IsVanillaFactoryGamePackage("/Engine/Transient"));
	assert(!IsVanillaFactoryGamePackage("/SomeThirdPartyMod/UI/Widget_Custom"));

	// Strict exclusions from opt-in Steampunk theme
	assert(!IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/InGame/Inventory/Widget_Inventory",
		"Widget_Inventory_C"));
	assert(!IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_StandardButton",
		"Widget_StandardButton_C"));
	assert(!IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/InGame/Codex/Widget_Codex_Container",
		"Widget_Codex_Container_C"));

	// SML, Mod Options, Main/Pause Menus, HudItemTooltips, FantisFactory, Launch/Credits, Third-party mods
	assert(IsExcludedFromSteampunkTheme("/SML/UI/ModList/Widget_Mod", "Widget_Mod_C"));
	assert(IsExcludedFromSteampunkTheme("/SML/UI/Configuration/Widget_CP_Bool", "Widget_CP_Bool_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/Menu/PauseMenu/BP_PauseWidget",
		"BP_PauseWidget_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/Menu/MainMenu/BP_MainMenuWidget",
		"BP_MainMenuWidget_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/Menu/Options/BPW_Options",
		"BPW_Options_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_StandardButton",
		"Widget_Mod_CustomButton_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_ProjectAssemblyLaunch",
		"BPW_ProjectAssemblyLaunch_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/Game/FactoryGame/Interface/UI/Menu/PauseMenu/BPW_GameEndCredits",
		"BPW_GameEndCredits_C"));
	assert(IsExcludedFromSteampunkTheme(
		"/FantisFactory/UI/FFPresentationSlideWidget",
		"FFPresentationSlideWidget"));
	assert(IsExcludedFromSteampunkTheme("/ThirdPartyMod/UI/Widget_Overlay", "Widget_Overlay_C"));

	// Slate host exclusion for HudItemTooltips overlays
	assert(IsExcludedSlateHostTypeName("SHudItemTooltipOverlay"));
	assert(IsExcludedSlateHostTypeName("SHudItemContextMenuOverlay"));
	assert(!IsExcludedSlateHostTypeName("SObjectWidget"));
	assert(!IsExcludedSlateHostTypeName("SConstraintCanvas"));
	assert(!IsExcludedSlateHostTypeName("SToolTip"));

	// Protected user-text classes & window-chrome-only title scope
	assert(IsProtectedUserTextWidgetClass("Widget_ChatWindow_C"));
	assert(IsProtectedUserTextWidgetClass("BPW_SignEditor_C"));
	assert(IsProtectedUserTextWidgetClass("Widget_Tooltip_C"));
	assert(IsProtectedUserTextWidgetClass("Widget_ShoppingList_C"));
	assert(IsProtectedUserTextWidgetClass("BPW_ToDoList_C"));
	assert(IsProtectedUserTextWidgetClass("BPW_QuickSearch_C"));
	assert(IsProtectedUserTextWidgetClass("BPW_BlueprintMenu_C"));
	assert(!IsProtectedUserTextWidgetClass("Widget_BlueprintDesigner_C"));
	assert(!IsProtectedUserTextWidgetClass("BPW_MAM_C"));
	assert(IsWindowChromeOnlyTitleClass("Widget_Window_DarkMode_C"));
	assert(!IsWindowChromeOnlyTitleClass("Widget_Codex_Mail_C"));

	// Strict zero-opacity text guard: NEVER reveal hidden/faded text in active or locked modes
	const FLinearRGBA HiddenActive = EnforceLegibleTextColorOnWood(0.10f, 0.10f, 0.10f, 0.0f, false);
	assert(HiddenActive.A == 0.0f && std::fabs(HiddenActive.R - 0.10f) < 1e-6f);
	const FLinearRGBA HiddenLocked = EnforceLegibleTextColorOnWood(0.10f, 0.10f, 0.10f, 0.04f, true);
	assert(std::fabs(HiddenLocked.A - 0.04f) < 1e-6f && std::fabs(HiddenLocked.R - 0.10f) < 1e-6f);
	const FLinearRGBA FadedActive = EnforceLegibleTextColorOnWood(0.95f, 0.30f, 0.06f, 0.05f, false);
	assert(std::fabs(FadedActive.A - 0.05f) < 1e-6f);

	// "(Vanilla: ...)" and unparenthesized "Vanilla: ..." tooltip reference annotations must NEVER be rewritten
	assert(RewriteAlwaysOnFantasyUIText("Spire of Ascension (Vanilla: Space Elevator)").empty());
	assert(RewriteAlwaysOnFantasyUIText("Guild Tribute Kiln (Vanilla: AWESOME Sink)").empty());
	assert(RewriteAlwaysOnFantasyUIText("Stone Workbench (Vanilla: Craft Bench)").empty());
	assert(RewriteAlwaysOnFantasyUIText("Build Space Elevator (Vanilla: Space Elevator)")
		== "Build Spire of Ascension (Vanilla: Space Elevator)");
	assert(RewriteAlwaysOnFantasyUIText("Vanilla: Space Elevator").empty());
	assert(RewriteAlwaysOnFantasyUIText("Spire of Ascension\n\nVanilla: Space Elevator").empty());
	assert(RewriteAlwaysOnFantasyUIText("Stone Workbench\n\nVanilla: Craft Bench").empty());
	assert(RewriteAlwaysOnFantasyUIText("Build Space Elevator\n\nVanilla: Space Elevator")
		== "Build Spire of Ascension\n\nVanilla: Space Elevator");
	assert(RewriteAlwaysOnFantasyUIText("Vanilla: Space Elevator\nCraft Bench")
		== "Vanilla: Space Elevator\nStone Workbench");

	// Word-boundary protection: never rewrite substrings inside larger identifiers
	assert(RewriteAlwaysOnFantasyUIText("SubCraft BenchMark").empty());
	assert(RewriteAlwaysOnFantasyUIText("Drop Podding").empty());
	assert(RewriteProjectAssemblyLaunchText("Robust BusSystem") == "Robust BusSystem");
	assert(RewriteProjectAssemblyLaunchText("Activate Bus B2") == "Activate Ward Seal B2");

	// Shared theme tokens sanity checks
	assert(Tokens::kMarginPanel.Left > 0.0f && Tokens::kMarginPanel.Left == Tokens::kMarginPanel.Right);
	assert(Tokens::kZeroOpacityThreshold > 0.0f && Tokens::kZeroOpacityThreshold <= 0.05f);
	assert(Tokens::kDimmedTextLiftOpacity >= 0.85f && Tokens::kDimmedTextLiftOpacity <= 1.0f);
	const FLinearRGBA TitleCol = Tokens::TextTitleGold();
	const FLinearRGBA BodyCol = Tokens::TextBodyOnWood();
	const FLinearRGBA ParchCol = Tokens::TextBodyOnParchment();
	assert(TitleCol.R > TitleCol.B && BodyCol.R > BodyCol.B);
	assert(ParchCol.R < 0.1f && ParchCol.G < 0.1f && ParchCol.B < 0.1f);
	assert(Tokens::kShadowHero.OffsetX >= Tokens::kShadowHeading.OffsetX);
	assert(Tokens::kShadowHeading.OffsetX >= Tokens::kShadowSubtle.OffsetX);
	assert(Tokens::kLightBarTintAlpha > 0.0f && Tokens::kLightBarTintAlpha <= 0.25f);
	assert(Tokens::kGlowingButtonGlowAlpha > 0.0f && Tokens::kGlowingButtonGlowAlpha <= 0.25f);
	assert(Tokens::kContentBackingAlpha >= 0.85f && Tokens::kAltContentBackingAlpha >= 0.85f);

	// Menu-wide static chassis material allowlist vs. animated/functional shader preservation
	assert(IsReplaceableStaticChassisMaterial("MM_UI_CraftBench_CraftPanel"));
	assert(IsReplaceableStaticChassisMaterial("MM_UI_PlayerStorageBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_ManufacturerBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_GeneratorBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_HUBBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_SinkBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_BGDronePort"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_TruckStFluidBG"));
	assert(IsReplaceableStaticChassisMaterial("MI_UI_PowerGraphBG"));
	assert(IsReplaceableStaticChassisMaterial("MM_UI_BGGrayscale"));
	assert(IsReplaceableStaticChassisMaterial("MM_UI_BGGrayscale_0"));
	assert(!IsReplaceableStaticChassisMaterial("Material_MenuBackground"));
	assert(!IsReplaceableStaticChassisMaterial("Material_MenuBackground_0"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_BGGrayscale_NineSlice"));
	assert(!IsReplaceableStaticChassisMaterial("MI_UI_ManufacturerBG_Dynamic"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_InventorySlot"));
	assert(!IsReplaceableStaticChassisMaterial("Radial_Circle_Material"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_CompassLine"));
	assert(!IsReplaceableStaticChassisMaterial("Material_UI_MapFog"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_OverclockingSlider"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_FilledGraph"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_FluidOrb"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_AOClock_Cable"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_MAMResearching"));
	assert(!IsReplaceableStaticChassisMaterial("MM_UI_BlueprintGrid"));

	// Dynamic Tiling=Both chassis swap detection
	assert(IsDynamicChassisSwapImage("bg", "Widget_VehicleTrunk_C", "TXUI_VehicleStorageBG"));
	assert(IsDynamicChassisSwapImage("bg", "Widget_ManualManufacturing_C", "TXUI_ManualManufacturing_CraftbenchBG"));
	assert(IsDynamicChassisSwapImage("mManufacturingBG", "Widget_Manufacturing_C", "TXUI_Manufacturer_BG_Blender"));
	assert(!IsDynamicChassisSwapImage("bg", "Widget_Vehicle_C", "Vehicle_Speedometer"));

	// Functional HUD / Map / World Sign surfaces must stay preserved
	assert(ShouldPreserveOriginalImage("bg", "Vehicle_Speedometer", "Widget_Vehicle_C"));
	assert(ShouldPreserveOriginalImage("Image_0", "Vehicle_Visor", "Widget_Vehicle_C"));
	assert(ShouldPreserveOriginalImage("TopVisorLeft", "visor_top_corner", "Widget_Compass_new_C"));
	assert(ShouldPreserveOriginalImage("mTilingStripes", "TilingStripes", "Widget_Map_C"));
	assert(ShouldPreserveOriginalImage("mBackground", "TXUI_MIcon_BG_Dots", "BPW_Sign1x1_0_C"));
	assert(IsWorldSignSurfaceWidgetClass("BPW_Sign2x1_0_C"));
	assert(!IsWorldSignSurfaceWidgetClass("Widget_Window_DarkMode_C"));

	// Black-void backing containers, Warning pill contrast parity, and Crafting Bench chrome roles
	assert(ClassifyImageRole("Image_0", "Widget_Window_ContentBackground_DarkMode_C", "") == EFFUIWidgetRole::PanelSidebarWalnut);
	assert(ClassifyImageRole("Image_0", "Widget_Window_AlternateContentBackground_DarkMode_C", "") == EFFUIWidgetRole::PanelAgedOak);
	assert(ClassifyImageRole("mWarningBG", "Widget_SmallManufacturingScreen_C", "Rectangle_Background_Square") == EFFUIWidgetRole::BannerWarningParchment);
	assert(ClassifyWidgetRole("mWarningText", "Widget_SmallManufacturingScreen_C", "") == EFFUIWidgetRole::BannerWarningParchment);
	assert(ClassifyImageRole("mCraftButtonBG", "Widget_ManualManufacturing_C", "MM_UI_CraftBench_CraftPanel") == EFFUIWidgetRole::PanelAgedOak);
	assert(ClassifyImageRole("mFrameBG", "Widget_Manufacturing_C", "") == EFFUIWidgetRole::PanelSidebarWalnut);
	assert(ClassifyImageRole("Background", "Widget_Map_C", "") == EFFUIWidgetRole::PanelSidebarWalnut);
	assert(ClassifyImageRole("bg", "Widget_VehicleTrunk_C", "TXUI_VehicleStorageBG") == EFFUIWidgetRole::PanelMahogany);
	assert(ClassifyImageRole("div", "Widget_ManualManufacturing_C", "") == EFFUIWidgetRole::DividerBrass);
	assert(ClassifyImageRole("div_1", "Widget_ManualManufacturing_C", "") == EFFUIWidgetRole::DividerBrass);
	assert(ClassifyImageRole("listDivider", "Widget_ManualManufacturing_C", "") == EFFUIWidgetRole::DividerBrass);
	assert(ClassifyImageRole("mNameDiv", "Widget_SmallManufacturingScreen_C", "") == EFFUIWidgetRole::DividerBrass);

	// In-game embedded options checkbox allowlist (still excluded inside /Menu/ or /SML/)
	assert(IsInGameEmbeddedOptionsCheckbox("/Game/FactoryGame/Interface/UI/Menu/Options/BPW_OptionsCheckbox", "BPW_OptionsCheckbox_C"));
	assert(!IsInGameEmbeddedOptionsCheckbox("/SML/UI/Configuration/BPW_OptionsCheckbox", "BPW_OptionsCheckbox_C"));
	assert(!IsInGameEmbeddedOptionsCheckbox("/Game/FactoryGame/Interface/UI/Menu/Options/BPW_Options", "BPW_Options_C"));

	// Compact HUD shortcut tiles, ammo/equipment HUD blocks, bottom inventory hints, and hotbar badges
	// must NEVER receive large brass-framed card/panel brushes.
	assert(IsCompactHudOrHintWidgetClass("Widget_KeyShortcuts_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_Hint_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HintContainer_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_ButtonHint_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_ButtonHintBar_PlayerInventory_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_BottomBarButtonHint_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_HUD_ESlot_Container_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_HUD_ESlot_Ammo_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HUDBox_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HUDBox_Equipment_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HUDBox_Weapon_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_HUDBox_ChargedWeapon_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HotbarIndicator_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HotbarNotification_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_PickupIndicator_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_BuildMode_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_BuildMode_Disqualifier_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_DismantleMode_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_CostSlotWrapperHUD_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_WorldObjectHUDIndicator_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_MessageNotifier_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_WaterNotifier_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_Build_QuickSwitch_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_BuildFilter_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_CostSlotOverflowIndicator_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_ActorDetails_WheeledVehicle_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_ActorDetails_Vehicle_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_ShortcutRadialMenu_C"));
	assert(IsCompactHudOrHintWidgetClass("Widget_HotbarRadialMenu_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_ExperimentalLabel_C"));
	assert(IsCompactHudOrHintWidgetClass("BPW_Monochrome_Switch_C"));
	assert(ClassifyWidgetRole("Background", "BPW_RadialMenu_QuickButton_C", "T_BG") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("Background", "Widget_ShortcutRadialMenu_C", "T_BG") == EFFUIWidgetRole::Preserve);
	assert(IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/Widget_KeyShortcuts", "Widget_KeyShortcuts_C"));
	assert(IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/InGame/-Shared/KeybindingHints/Widget_Hint", "Widget_Hint_C"));
	assert(IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/InGame/HudBox/HudEquipmentSlot/BPW_HUD_ESlot_Container", "BPW_HUD_ESlot_Container_C"));
	assert(IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/HUDHelpers/Widget_HUDBox", "Widget_HUDBox_C"));
	assert(!IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/InGame/Widget_PlayerInteraction", "Widget_PlayerInteraction_C"));
	assert(!IsExcludedFromSteampunkTheme("/Game/FactoryGame/Interface/UI/InGame/Player/Widget_PlayerHealthBar", "Widget_PlayerHealthBar_C"));

	// PlayerInteraction prompt ("Press [E] to drive ...") must stay Preserve in generic ClassifyImageRole
	// so only the slim single-strip handler styles it without splitting into two boxed halves.
	assert(ClassifyImageRole("BG", "Widget_PlayerInteraction_C", "Rectangle_Background_Square") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("bg_1", "Widget_PlayerInteraction_C", "Rectangle_Background_Square") == EFFUIWidgetRole::Preserve);
	assert(ClassifyImageRole("mKeyBackground", "Widget_PlayerInteraction_C", "Rectangle_Background_Square") == EFFUIWidgetRole::Preserve);

	// Universal size/role guard for large brass-framed cards
	assert(IsLargeCardPanelRole(EFFUIWidgetRole::PanelMahogany));
	assert(IsLargeCardPanelRole(EFFUIWidgetRole::PanelSidebarWalnut));
	assert(IsLargeCardPanelRole(EFFUIWidgetRole::PanelAgedOak));
	assert(!IsLargeCardPanelRole(EFFUIWidgetRole::SubHeaderBrassBar));
	assert(!IsLargeCardPanelRole(EFFUIWidgetRole::BannerWarningParchment));
	assert(!IsLargeCardPanelRole(EFFUIWidgetRole::DividerBrass));

	// Small/un-sized non-container widgets blocked; large menu frames & container backings allowed
	assert(ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 48.0, 48.0, false, false, "bg_10", "Widget_KeyShortcuts_C"));
	assert(ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 0.0, 0.0, false, false, "bg_action", "Widget_Hint_C"));
	assert(ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 80.0, 0.0, false, false, "mBG", "BPW_HUD_ESlot_Container_C"));
	assert(ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 96.0, 48.0, false, false, "mBadgeBG", "Widget_CustomPrompt_C"));
	assert(ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 240.0, 36.0, false, false, "mStripBG", "Widget_CustomPrompt_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 701.0, 726.0, false, false, "bg", "Widget_VehicleTrunk_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelAgedOak, 502.0, 189.0, false, true, "mCraftButtonBG", "Widget_ManualManufacturing_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelMahogany, 32.0, 32.0, false, true, "mBG", "BPW_Hub_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelSidebarWalnut, 0.0, 0.0, false, false, "Image_0", "Widget_Window_ContentBackground_DarkMode_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelAgedOak, 0.0, 0.0, false, false, "Image_0", "Widget_Window_AlternateContentBackground_DarkMode_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::PanelSidebarWalnut, 32.0, 32.0, true, false, "mFrameBG", "Widget_Manufacturing_C"));
	assert(!ShouldBlockLargeCardBrushForLayout(EFFUIWidgetRole::BannerWarningParchment, 16.0, 16.0, false, false, "mWarningBG", "Widget_SmallManufacturingScreen_C"));
}
} // namespace

int main()
{
	TestPaletteConversions();
	TestImagePreservation();
	TestRoleClassification();
	TestContrastAndHeaders();
	TestProjectAssemblyLaunchRewrite();
	TestExclusionsAndGuards();
	std::cout << "test_ui_theme_core: ALL PASSED\n";
	return 0;
}
