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
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Smelter_C", "T_Progress") == EFFUIWidgetRole::ProgressEmber);
	assert(ClassifyWidgetRole("mProgressBar", "Widget_Constructor_C", "T_Progress") == EFFUIWidgetRole::ProgressAether);
	assert(ClassifyWidgetRole("HotbarBg", "Widget_HotbarContainer_C", "T_BG") == EFFUIWidgetRole::HotbarContainer);
	assert(ClassifyWidgetRole("HotbarSlot", "Widget_HotbarEntry_C", "T_Slot") == EFFUIWidgetRole::HotbarSlot);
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
} // namespace

int main()
{
	TestPaletteConversions();
	TestImagePreservation();
	TestRoleClassification();
	TestContrastAndHeaders();
	TestProjectAssemblyLaunchRewrite();
	std::cout << "test_ui_theme_core: ALL PASSED\n";
	return 0;
}
