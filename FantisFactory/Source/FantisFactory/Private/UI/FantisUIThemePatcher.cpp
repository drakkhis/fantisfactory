#include "UI/FantisUIThemePatcher.h"

#include "Configuration/ConfigManager.h"
#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "CoreGlobals.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "FFModConfiguration.h"
#include "FantisFactoryModule.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "UI/FantisUIThemeCore.h"

#if !UE_SERVER
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetTree.h"
#include "UI/FGGameUI.h"
#include "UI/FGInteractWidget.h"
#include "FGGamePhase.h"
#include "FGGamePhaseManager.h"
#include "FantisFactoryProgressionCore.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CheckBox.h"
#include "Components/EditableText.h"
#include "Components/EditableTextBox.h"
#include "Components/Image.h"
#include "Components/ProgressBar.h"
#include "Components/RichTextBlock.h"
#include "Components/ScrollBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Framework/Application/SlateApplication.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
#include "Slate/WidgetRenderer.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateColor.h"
#include "Styling/SlateTypes.h"
#include "UObject/UObjectIterator.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#endif

namespace
{
bool GSteampunkUIEnabled = true;

#if !UE_SERVER
FDelegateHandle GGameUIConstructHook;
FDelegateHandle GInteractWidgetInitHook;
FTSTicker::FDelegateHandle GUIAnimTickerHandle;
float GUIAnimElapsed = 0.0f;

FLinearColor ToLinear(const uint32 HexRGB, const float Alpha = 1.0f)
{
	const FantisFactoryUI::FLinearRGBA C = FantisFactoryUI::HexToLinearRGBA(HexRGB, Alpha);
	return FLinearColor(C.R, C.G, C.B, C.A);
}

struct FFFUIThemeBrushes
{
	bool bLoaded = false;

	TObjectPtr<UTexture2D> PanelMahogany = nullptr;
	TObjectPtr<UTexture2D> PanelSidebarWalnut = nullptr;
	TObjectPtr<UTexture2D> PanelAgedOak = nullptr;
	TObjectPtr<UTexture2D> InputWalnutField = nullptr;
	TObjectPtr<UTexture2D> SubHeaderBrassBar = nullptr;
	TObjectPtr<UTexture2D> TabInactive = nullptr;
	TObjectPtr<UTexture2D> TabActive = nullptr;
	TObjectPtr<UTexture2D> SelectionBrassGlow = nullptr;
	TObjectPtr<UTexture2D> BannerWarningParchment = nullptr;
	TObjectPtr<UTexture2D> KeepCourierCrest = nullptr;
	TObjectPtr<UTexture2D> GridAetherNotice = nullptr;
	TObjectPtr<UTexture2D> PanelParchment = nullptr;
	TObjectPtr<UTexture2D> HeaderBrassPlaque = nullptr;
	TObjectPtr<UTexture2D> BtnNormal = nullptr;
	TObjectPtr<UTexture2D> BtnHover = nullptr;
	TObjectPtr<UTexture2D> BtnPressed = nullptr;
	TObjectPtr<UTexture2D> SlotCopperFelt = nullptr;
	TObjectPtr<UTexture2D> SlotActiveRune = nullptr;
	TObjectPtr<UTexture2D> TubeFrame = nullptr;
	TObjectPtr<UTexture2D> TubeFillAether = nullptr;
	TObjectPtr<UTexture2D> TubeFillEmber = nullptr;
	TObjectPtr<UTexture2D> TubeFillCrimson = nullptr;
	TObjectPtr<UTexture2D> SliderWoodTrack = nullptr;
	TObjectPtr<UTexture2D> SliderBrassLever = nullptr;
	TObjectPtr<UTexture2D> GearSmall = nullptr;
	TObjectPtr<UTexture2D> GearLarge = nullptr;
	TObjectPtr<UTexture2D> GaugeBrassDial = nullptr;
	TObjectPtr<UTexture2D> GaugeNeedle = nullptr;
	TObjectPtr<UTexture2D> GaugeGlass = nullptr;
	TObjectPtr<UTexture2D> CompassAstrolabeRing = nullptr;
	TObjectPtr<UTexture2D> RadialWoodWheel = nullptr;
	TObjectPtr<UTexture2D> HotbarBeam = nullptr;
	TObjectPtr<UTexture2D> GrimoireBackdrop = nullptr;
	TObjectPtr<UTexture2D> SocketInputArrow = nullptr;
	TObjectPtr<UTexture2D> SocketOutputArrow = nullptr;
	TObjectPtr<UTexture2D> SpireBackdrop = nullptr;
	TObjectPtr<UTexture2D> SpireSlotCard = nullptr;
	TObjectPtr<UTexture2D> GuildCrest = nullptr;
	TObjectPtr<UTexture2D> SpirePhase[5] = { nullptr, nullptr, nullptr, nullptr, nullptr };

	FSlateBrush BrushMahogany;
	FSlateBrush BrushSidebarWalnut;
	FSlateBrush BrushAgedOak;
	FSlateBrush BrushInputField;
	FSlateBrush BrushSubHeaderBar;
	FSlateBrush BrushTabInactive;
	FSlateBrush BrushTabActive;
	FSlateBrush BrushSelectionBrassGlow;
	FSlateBrush BrushWarningBanner;
	FSlateBrush BrushKeepCourierCrest;
	FSlateBrush BrushGridAetherNotice;
	FSlateBrush BrushParchment;
	FSlateBrush BrushBrassPlaque;
	FSlateBrush BrushBtnNormal;
	FSlateBrush BrushBtnHover;
	FSlateBrush BrushBtnPressed;
	FSlateBrush BrushSlotCopperFelt;
	FSlateBrush BrushSlotActiveRune;
	FSlateBrush BrushTubeFrame;
	FSlateBrush BrushTubeFillAether;
	FSlateBrush BrushTubeFillEmber;
	FSlateBrush BrushTubeFillCrimson;
	FSlateBrush BrushSliderTrack;
	FSlateBrush BrushSliderLever;
	FSlateBrush BrushHotbarBeam;
	FSlateBrush BrushGrimoire;
	FSlateBrush BrushCompassRing;
	FSlateBrush BrushRadialWheel;
	FSlateBrush BrushGearSmall;
	FSlateBrush BrushGaugeDial;
	FSlateBrush BrushGaugeNeedle;
	FSlateBrush BrushGaugeGlass;
	FSlateBrush BrushSpireBackdrop;
	FSlateBrush BrushSpireSlotCard;
};

FFFUIThemeBrushes GThemeBrushes;
TSet<TWeakObjectPtr<UUserWidget>> GThemedWidgetInstances;
TArray<TWeakObjectPtr<UWidget>> GAnimatedGearWidgets;
TArray<TWeakObjectPtr<UWidget>> GAnimatedCompassWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveSpireWidgets;

UTexture2D* LoadKeepUITex(const TCHAR* Path)
{
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, Path);
	if (IsValid(Tex))
	{
		Tex->bForceMiplevelsToBeResident = true;
		Tex->bIgnoreStreamingMipBias = true;
		FFantisFactoryModule::KeepAssetAlive(Tex);
	}
	return Tex;
}


void MakeBoxBrush(FSlateBrush& OutBrush, UTexture2D* Tex, const FVector2D& Size, const FMargin& Margin)
{
	OutBrush = FSlateBrush();
	OutBrush.SetResourceObject(Tex);
	OutBrush.ImageSize = Size;
	OutBrush.DrawAs = ESlateBrushDrawType::Box;
	OutBrush.Margin = Margin;
	OutBrush.Tiling = ESlateBrushTileType::NoTile;
}

void MakeImageBrush(FSlateBrush& OutBrush, UTexture2D* Tex, const FVector2D& Size)
{
	OutBrush = FSlateBrush();
	OutBrush.SetResourceObject(Tex);
	OutBrush.ImageSize = Size;
	OutBrush.DrawAs = ESlateBrushDrawType::Image;
	OutBrush.Tiling = ESlateBrushTileType::NoTile;
}

bool EnsureThemeBrushesLoaded()
{
	if (GThemeBrushes.bLoaded)
	{
		return GThemeBrushes.PanelMahogany != nullptr;
	}
	GThemeBrushes.bLoaded = true;

	GThemeBrushes.PanelMahogany = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Panel_Mahogany.T_UI_FF_Panel_Mahogany"));
	GThemeBrushes.PanelSidebarWalnut = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Panel_SidebarWalnut.T_UI_FF_Panel_SidebarWalnut"));
	GThemeBrushes.PanelAgedOak = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Panel_AgedOak.T_UI_FF_Panel_AgedOak"));
	GThemeBrushes.InputWalnutField = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Input_WalnutField.T_UI_FF_Input_WalnutField"));
	GThemeBrushes.SubHeaderBrassBar = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_SubHeader_BrassBar.T_UI_FF_SubHeader_BrassBar"));
	GThemeBrushes.TabInactive = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tab_Inactive.T_UI_FF_Tab_Inactive"));
	GThemeBrushes.TabActive = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tab_Active.T_UI_FF_Tab_Active"));
	GThemeBrushes.SelectionBrassGlow = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Selection_BrassGlow.T_UI_FF_Selection_BrassGlow"));
	GThemeBrushes.BannerWarningParchment = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Banner_WarningParchment.T_UI_FF_Banner_WarningParchment"));
	GThemeBrushes.KeepCourierCrest = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Keep_CourierCrest.T_UI_FF_Keep_CourierCrest"));
	GThemeBrushes.GridAetherNotice = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Grid_AetherNotice.T_UI_FF_Grid_AetherNotice"));
	GThemeBrushes.PanelParchment = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Panel_Parchment.T_UI_FF_Panel_Parchment"));
	GThemeBrushes.HeaderBrassPlaque = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Header_BrassPlaque.T_UI_FF_Header_BrassPlaque"));
	GThemeBrushes.BtnNormal = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Btn_Normal.T_UI_FF_Btn_Normal"));
	GThemeBrushes.BtnHover = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Btn_Hover.T_UI_FF_Btn_Hover"));
	GThemeBrushes.BtnPressed = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Btn_Pressed.T_UI_FF_Btn_Pressed"));
	GThemeBrushes.SlotCopperFelt = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Slot_CopperFelt.T_UI_FF_Slot_CopperFelt"));
	GThemeBrushes.SlotActiveRune = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Slot_ActiveRune.T_UI_FF_Slot_ActiveRune"));
	GThemeBrushes.TubeFrame = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tube_Frame.T_UI_FF_Tube_Frame"));
	GThemeBrushes.TubeFillAether = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tube_FillAether.T_UI_FF_Tube_FillAether"));
	GThemeBrushes.TubeFillEmber = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tube_FillEmber.T_UI_FF_Tube_FillEmber"));
	GThemeBrushes.TubeFillCrimson = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Tube_FillCrimson.T_UI_FF_Tube_FillCrimson"));
	GThemeBrushes.SliderWoodTrack = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Slider_WoodTrack.T_UI_FF_Slider_WoodTrack"));
	GThemeBrushes.SliderBrassLever = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Slider_BrassLever.T_UI_FF_Slider_BrassLever"));
	GThemeBrushes.GearSmall = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Gear_Small.T_UI_FF_Gear_Small"));
	GThemeBrushes.GearLarge = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Gear_Large.T_UI_FF_Gear_Large"));
	GThemeBrushes.GaugeBrassDial = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Gauge_BrassDial.T_UI_FF_Gauge_BrassDial"));
	GThemeBrushes.GaugeNeedle = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Gauge_Needle.T_UI_FF_Gauge_Needle"));
	GThemeBrushes.GaugeGlass = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Gauge_Glass.T_UI_FF_Gauge_Glass"));
	GThemeBrushes.CompassAstrolabeRing = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Compass_AstrolabeRing.T_UI_FF_Compass_AstrolabeRing"));
	GThemeBrushes.RadialWoodWheel = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Radial_WoodWheel.T_UI_FF_Radial_WoodWheel"));
	GThemeBrushes.HotbarBeam = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Hotbar_Beam.T_UI_FF_Hotbar_Beam"));
	GThemeBrushes.GrimoireBackdrop = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Grimoire_Backdrop.T_UI_FF_Grimoire_Backdrop"));
	GThemeBrushes.SocketInputArrow = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Socket_InputArrow.T_UI_FF_Socket_InputArrow"));
	GThemeBrushes.SocketOutputArrow = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Socket_OutputArrow.T_UI_FF_Socket_OutputArrow"));
	GThemeBrushes.SpireBackdrop = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Backdrop.T_UI_FF_Spire_Backdrop"));
	GThemeBrushes.SpireSlotCard = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_SlotCard.T_UI_FF_Spire_SlotCard"));
	GThemeBrushes.GuildCrest = LoadKeepUITex(TEXT("/FantisFactory/UI/Slides/T_FF_Slide_GuildCrest.T_FF_Slide_GuildCrest"));
	GThemeBrushes.SpirePhase[0] = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Phase0.T_UI_FF_Spire_Phase0"));
	GThemeBrushes.SpirePhase[1] = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Phase1.T_UI_FF_Spire_Phase1"));
	GThemeBrushes.SpirePhase[2] = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Phase2.T_UI_FF_Spire_Phase2"));
	GThemeBrushes.SpirePhase[3] = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Phase3.T_UI_FF_Spire_Phase3"));
	GThemeBrushes.SpirePhase[4] = LoadKeepUITex(TEXT("/FantisFactory/UI/Theme/T_UI_FF_Spire_Phase4.T_UI_FF_Spire_Phase4"));

	if (!GThemeBrushes.PanelMahogany)
	{
		return false;
	}

	MakeBoxBrush(GThemeBrushes.BrushMahogany, GThemeBrushes.PanelMahogany, FVector2D(256.0, 256.0), FMargin(0.08f));
	MakeBoxBrush(GThemeBrushes.BrushSidebarWalnut, GThemeBrushes.PanelSidebarWalnut, FVector2D(256.0, 256.0), FMargin(0.08f));
	MakeBoxBrush(GThemeBrushes.BrushAgedOak, GThemeBrushes.PanelAgedOak, FVector2D(256.0, 256.0), FMargin(0.08f));
	MakeBoxBrush(GThemeBrushes.BrushInputField, GThemeBrushes.InputWalnutField, FVector2D(256.0, 48.0), FMargin(0.08f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushSubHeaderBar, GThemeBrushes.SubHeaderBrassBar, FVector2D(256.0, 44.0), FMargin(0.08f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushTabInactive, GThemeBrushes.TabInactive, FVector2D(192.0, 48.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushTabActive, GThemeBrushes.TabActive, FVector2D(192.0, 48.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushSelectionBrassGlow, GThemeBrushes.SelectionBrassGlow, FVector2D(192.0, 64.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushWarningBanner, GThemeBrushes.BannerWarningParchment, FVector2D(384.0, 72.0), FMargin(0.14f, 0.22f));
	MakeImageBrush(GThemeBrushes.BrushKeepCourierCrest, GThemeBrushes.KeepCourierCrest, FVector2D(256.0, 256.0));
	MakeBoxBrush(GThemeBrushes.BrushGridAetherNotice, GThemeBrushes.GridAetherNotice, FVector2D(256.0, 128.0), FMargin(0.10f, 0.16f));
	MakeBoxBrush(GThemeBrushes.BrushParchment, GThemeBrushes.PanelParchment, FVector2D(256.0, 256.0), FMargin(0.10f));
	MakeBoxBrush(GThemeBrushes.BrushBrassPlaque, GThemeBrushes.HeaderBrassPlaque, FVector2D(256.0, 64.0), FMargin(0.12f, 0.25f));
	MakeBoxBrush(GThemeBrushes.BrushBtnNormal, GThemeBrushes.BtnNormal, FVector2D(192.0, 64.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushBtnHover, GThemeBrushes.BtnHover, FVector2D(192.0, 64.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushBtnPressed, GThemeBrushes.BtnPressed, FVector2D(192.0, 64.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushSlotCopperFelt, GThemeBrushes.SlotCopperFelt, FVector2D(128.0, 128.0), FMargin(0.18f));
	MakeBoxBrush(GThemeBrushes.BrushSlotActiveRune, GThemeBrushes.SlotActiveRune, FVector2D(128.0, 128.0), FMargin(0.18f));
	MakeBoxBrush(GThemeBrushes.BrushTubeFrame, GThemeBrushes.TubeFrame, FVector2D(256.0, 48.0), FMargin(0.10f, 0.22f));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillAether, GThemeBrushes.TubeFillAether, FVector2D(256.0, 40.0), FMargin(0.08f, 0.20f));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillEmber, GThemeBrushes.TubeFillEmber, FVector2D(256.0, 40.0), FMargin(0.08f, 0.20f));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillCrimson, GThemeBrushes.TubeFillCrimson, FVector2D(256.0, 40.0), FMargin(0.08f, 0.20f));
	MakeBoxBrush(GThemeBrushes.BrushSliderTrack, GThemeBrushes.SliderWoodTrack, FVector2D(256.0, 32.0), FMargin(0.10f, 0.25f));
	MakeImageBrush(GThemeBrushes.BrushSliderLever, GThemeBrushes.SliderBrassLever, FVector2D(28.0, 40.0));
	MakeBoxBrush(GThemeBrushes.BrushHotbarBeam, GThemeBrushes.HotbarBeam, FVector2D(512.0, 80.0), FMargin(0.10f, 0.20f));
	MakeBoxBrush(GThemeBrushes.BrushGrimoire, GThemeBrushes.GrimoireBackdrop, FVector2D(512.0, 384.0), FMargin(0.12f));
	MakeImageBrush(GThemeBrushes.BrushCompassRing, GThemeBrushes.CompassAstrolabeRing, FVector2D(256.0, 256.0));
	MakeImageBrush(GThemeBrushes.BrushRadialWheel, GThemeBrushes.RadialWoodWheel, FVector2D(512.0, 512.0));
	MakeImageBrush(GThemeBrushes.BrushGearSmall, GThemeBrushes.GearSmall, FVector2D(64.0, 64.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeDial, GThemeBrushes.GaugeBrassDial, FVector2D(128.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeNeedle, GThemeBrushes.GaugeNeedle, FVector2D(64.0, 64.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeGlass, GThemeBrushes.GaugeGlass, FVector2D(128.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushSpireBackdrop, GThemeBrushes.SpireBackdrop, FVector2D(1024.0, 576.0));
	MakeBoxBrush(GThemeBrushes.BrushSpireSlotCard, GThemeBrushes.SpireSlotCard, FVector2D(256.0, 128.0), FMargin(0.08f, 0.14f));
	return true;
}

const FSlateBrush* SelectBrushForRole(const FantisFactoryUI::EFFUIWidgetRole Role)
{
	using namespace FantisFactoryUI;
	switch (Role)
	{
	case EFFUIWidgetRole::PanelMahogany: return &GThemeBrushes.BrushMahogany;
	case EFFUIWidgetRole::PanelSidebarWalnut: return &GThemeBrushes.BrushSidebarWalnut;
	case EFFUIWidgetRole::PanelAgedOak: return &GThemeBrushes.BrushAgedOak;
	case EFFUIWidgetRole::ParchmentInset: return &GThemeBrushes.BrushParchment;
	case EFFUIWidgetRole::HeaderBrassPlaque: return &GThemeBrushes.BrushBrassPlaque;
	case EFFUIWidgetRole::SubHeaderBrassBar: return &GThemeBrushes.BrushSubHeaderBar;
	case EFFUIWidgetRole::InputWalnutField: return &GThemeBrushes.BrushInputField;
	case EFFUIWidgetRole::TabInactive: return &GThemeBrushes.BrushTabInactive;
	case EFFUIWidgetRole::TabActive: return &GThemeBrushes.BrushTabActive;
	case EFFUIWidgetRole::SelectionBrassGlow: return &GThemeBrushes.BrushSelectionBrassGlow;
	case EFFUIWidgetRole::BannerWarningParchment: return &GThemeBrushes.BrushWarningBanner;
	case EFFUIWidgetRole::KeepCourierCrest: return &GThemeBrushes.BrushKeepCourierCrest;
	case EFFUIWidgetRole::GridAetherNotice: return &GThemeBrushes.BrushGridAetherNotice;
	case EFFUIWidgetRole::InventorySlot:
	case EFFUIWidgetRole::HotbarSlot: return &GThemeBrushes.BrushSlotCopperFelt;
	case EFFUIWidgetRole::HotbarContainer: return &GThemeBrushes.BrushHotbarBeam;
	case EFFUIWidgetRole::GrimoireCatalog: return &GThemeBrushes.BrushGrimoire;
	case EFFUIWidgetRole::RadialWheel: return &GThemeBrushes.BrushRadialWheel;
	case EFFUIWidgetRole::CompassAstrolabe: return &GThemeBrushes.BrushCompassRing;
	default: return nullptr;
	}
}

int32 ResolveActiveSpirePhaseIndex(const UWidgetTree* Tree)
{
	UWorld* World = IsValid(Tree) ? Tree->GetWorld() : nullptr;
	if (!IsValid(World))
	{
		return 0;
	}
	if (AFGGamePhaseManager* GPM = AFGGamePhaseManager::Get(World))
	{
		if (const UFGGamePhase* Phase = GPM->GetCurrentGamePhase())
		{
			const uint8 VisualPhase = FantisFactoryCore::ComputeSpireVisualPhase(Phase->mLastTierOfPhase);
			return FMath::Clamp(static_cast<int32>(VisualPhase) - 1, 0, 4);
		}
	}
	return 0;
}

bool PatchSpireWidget(UWidget* Widget, const FString& OuterClassName, const int32 SpirePhaseIdx)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	if (!OuterClassName.Contains(TEXT("SpaceElevator"))
		&& !OuterClassName.Contains(TEXT("SpaceEleavtor"))
		&& !OuterClassName.Contains(TEXT("ProjectAssemblyLaunch")))
	{
		return false;
	}

	const FString WidgetName = Widget->GetName();

	if (UImage* Img = Cast<UImage>(Widget))
	{
		if (WidgetName.Equals(TEXT("mFicsitLogo"), ESearchCase::IgnoreCase) && GThemeBrushes.GuildCrest)
		{
			Img->SetBrushFromTexture(GThemeBrushes.GuildCrest, false);
			Img->SetColorAndOpacity(FLinearColor::White);
			return true;
		}
		if (WidgetName.Equals(TEXT("mPhasePreview"), ESearchCase::IgnoreCase) && GThemeBrushes.SpirePhase[SpirePhaseIdx])
		{
			Img->SetBrushFromTexture(GThemeBrushes.SpirePhase[SpirePhaseIdx], false);
			Img->SetColorAndOpacity(FLinearColor::White);
			return true;
		}
		if ((WidgetName.Equals(TEXT("mBackdrop"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("Background"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BG"), ESearchCase::IgnoreCase))
			&& GThemeBrushes.SpireBackdrop)
		{
			Img->SetBrushFromTexture(GThemeBrushes.SpireBackdrop, false);
			Img->SetColorAndOpacity(FLinearColor::White);
			return true;
		}
		if (WidgetName.Equals(TEXT("mLever"), ESearchCase::IgnoreCase))
		{
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mCapsule"), ESearchCase::IgnoreCase))
		{
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mLeverScreen"), ESearchCase::IgnoreCase))
		{
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kEmberAmberHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmark"), ESearchCase::IgnoreCase))
		{
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAetherCyanHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmarkBG"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BackgroundImage"), ESearchCase::IgnoreCase))
		{
			FSlateBrush B = GThemeBrushes.BrushSpireSlotCard;
			B.ImageSize = Img->GetBrush().ImageSize;
			Img->SetBrush(B);
			Img->SetColorAndOpacity(FLinearColor::White);
			return true;
		}
	}
	else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
	{
		if (WidgetName.Equals(TEXT("mProjectAssText"), ESearchCase::IgnoreCase))
		{
			Txt->SetText(NSLOCTEXT("FantisFactory", "SpireGreatWorkHeader", "THE GREAT WORK"));
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			return true;
		}
		if (WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase))
		{
			Txt->SetText(NSLOCTEXT("FantisFactory", "SpireConsoleTitle", "SPIRE OF ASCENSION"));
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			return true;
		}
		if (WidgetName.Equals(TEXT("mPhaseName"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("mPhaseText"), ESearchCase::IgnoreCase))
		{
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			return true;
		}
		Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
		return true;
	}
	return false;
}

void ThemeWidgetTreeInternal(UWidgetTree* Tree, const FString& OuterClassName, TSet<UWidgetTree*>& VisitedTrees)
{
	if (!IsValid(Tree) || VisitedTrees.Contains(Tree) || !GSteampunkUIEnabled || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	VisitedTrees.Add(Tree);

	const int32 SpirePhaseIdx = ResolveActiveSpirePhaseIndex(Tree);
	const FTCHARToUTF8 OuterUtf8(*OuterClassName);
	const std::string_view OuterView(OuterUtf8.Get(), OuterUtf8.Length());

	Tree->ForEachWidget([&](UWidget* Widget)
	{
		if (!IsValid(Widget))
		{
			return;
		}
		if (UUserWidget* NestedUserWidget = Cast<UUserWidget>(Widget))
		{
			const FString NestedClass = NestedUserWidget->GetClass() ? NestedUserWidget->GetClass()->GetName() : FString();
			if (!NestedClass.Contains(TEXT("FFPresentationSlideWidget")))
			{
				if (NestedClass.Contains(TEXT("SpaceElevator")) || NestedClass.Contains(TEXT("SpaceEleavtor")))
				{
					GActiveSpireWidgets.AddUnique(NestedUserWidget);
				}
				ThemeWidgetTreeInternal(NestedUserWidget->WidgetTree, NestedClass, VisitedTrees);
			}
			return;
		}
		if (PatchSpireWidget(Widget, OuterClassName, SpirePhaseIdx))
		{
			return;
		}
		const FString WidgetName = Widget->GetName();
		const FTCHARToUTF8 NameUtf8(*WidgetName);
		const std::string_view NameView(NameUtf8.Get(), NameUtf8.Length());

		if (UImage* Img = Cast<UImage>(Widget))
		{
			const UObject* ResObj = Img->GetBrush().GetResourceObject();
			const FString ResName = ResObj ? ResObj->GetName() : FString();
			const FTCHARToUTF8 ResUtf8(*ResName);

			// Tone down blinding white Workshop LED strip / light bars and tint foreground bezel softly without replacing transparent brush
			if (OuterClassName.Contains(TEXT("ManualManufacturing"), ESearchCase::IgnoreCase)
				|| OuterClassName.Contains(TEXT("SmallManufacturing"), ESearchCase::IgnoreCase))
			{
				if (WidgetName.Contains(TEXT("LED"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mLights"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mScreenOverlay"), ESearchCase::IgnoreCase))
				{
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kEmberAmberHex, 0.45f));
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenFrame"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mMetalModule"), ESearchCase::IgnoreCase))
				{
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.90f));
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenShade"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mShine"), ESearchCase::IgnoreCase))
				{
					Img->SetColorAndOpacity(FLinearColor(0.25f, 0.16f, 0.10f, 0.22f));
					return;
				}
			}

			// Pioneer equipment silhouette: preserve crisp art and tint subtly warm bronze/parchment
			if (OuterClassName.Contains(TEXT("PlayerEquipmentInventory"), ESearchCase::IgnoreCase)
				&& (WidgetName.Contains(TEXT("Silhouette"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Pioneer"), ESearchCase::IgnoreCase)
					|| ResName.Contains(TEXT("Silhouette"), ESearchCase::IgnoreCase)))
			{
				Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kMutedParchmentHex, 0.55f));
				return;
			}

			// Fix AWESOME Shop banner clipping: preserve aspect & draw type
			if (OuterClassName.Contains(TEXT("ResourceSinkShop_Banner"), ESearchCase::IgnoreCase))
			{
				FSlateBrush B = Img->GetBrush();
				if (B.DrawAs == ESlateBrushDrawType::Box)
				{
					B.DrawAs = ESlateBrushDrawType::Image;
					Img->SetBrush(B);
				}
				return;
			}

			const auto Role = FantisFactoryUI::ClassifyImageRole(
				NameView, OuterView, std::string_view(ResUtf8.Get(), ResUtf8.Length()));
			if (Role == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				// Only replace explicit back-layer background plates (never foreground overlays or unnamed Image_* widgets)
				if ((OuterClassName.Contains(TEXT("ProductionDisplay"), ESearchCase::IgnoreCase)
					|| OuterClassName.Contains(TEXT("Manufacturing"), ESearchCase::IgnoreCase))
					&& (WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mBackground"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mStandardBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mManufacturingBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mCraftButtonBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mFrameBG"), ESearchCase::IgnoreCase)))
				{
					FSlateBrush B = GThemeBrushes.BrushAgedOak;
					B.ImageSize = Img->GetBrush().ImageSize;
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				return;
			}
			if (Role == FantisFactoryUI::EFFUIWidgetRole::DividerBrass)
			{
				Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.85f));
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				FSlateBrush NewBrush = *Brush;
				NewBrush.ImageSize = Img->GetBrush().ImageSize;
				Img->SetBrush(NewBrush);
				Img->SetColorAndOpacity(FLinearColor::White);
				if (Role == FantisFactoryUI::EFFUIWidgetRole::CompassAstrolabe)
				{
					Img->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
					GAnimatedCompassWidgets.AddUnique(Img);
				}
			}
		}
		else if (UBorder* Border = Cast<UBorder>(Widget))
		{
			const FLinearColor CurCol = Border->GetBrushColor();
			// Never replace transparent layout wrapper borders with opaque wood boxes!
			if (Border->Background.DrawAs == ESlateBrushDrawType::NoDrawType || CurCol.A < 0.05f)
			{
				return;
			}

			// Pioneer equipment outer frame needs generous padding so all 5 slots sit inside brass trim
			if (OuterClassName.Contains(TEXT("PlayerEquipmentInventory"), ESearchCase::IgnoreCase))
			{
				if (WidgetName.Contains(TEXT("Content"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase))
				{
					Border->SetBrush(GThemeBrushes.BrushAgedOak);
					Border->SetBrushColor(FLinearColor::White);
					Border->SetPadding(FMargin(16.0f, 14.0f));
				}
				return;
			}

			const UObject* ResObj = Border->Background.GetResourceObject();
			const FString ResName = ResObj ? ResObj->GetName() : FString();
			const FTCHARToUTF8 ResUtf8(*ResName);
			// Never replace textured foreground borders (e.g. craft bezels/frames) unless explicitly a background/panel
			if (ResObj != nullptr && !FantisFactoryUI::IsExplicitChromeImage(NameView, std::string_view(ResUtf8.Get(), ResUtf8.Length())))
			{
				return;
			}
			auto Role = FantisFactoryUI::ClassifyWidgetRole(
				NameView, OuterView, std::string_view(ResUtf8.Get(), ResUtf8.Length()));
			if (Role == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				return;
			}

			const bool bIsVanillaChromeTint = FantisFactoryUI::IsNeutralGreyOrHarshOrangeOrWhite(
				CurCol.R, CurCol.G, CurCol.B, CurCol.A);
			// Remap bright orange / selection highlights to warm antique brass glow
			if (CurCol.R > 0.55f && CurCol.G > 0.14f && CurCol.G < 0.52f && CurCol.B < 0.16f)
			{
				Role = FantisFactoryUI::EFFUIWidgetRole::SelectionBrassGlow;
			}
			// Pure-black or pure-white solid backing in Shop/Production/Workshop -> warm walnut/oak
			if ((OuterClassName.Contains(TEXT("ResourceSinkShop"), ESearchCase::IgnoreCase)
				|| OuterClassName.Contains(TEXT("ProductionDisplay"), ESearchCase::IgnoreCase)
				|| OuterClassName.Contains(TEXT("Manufacturing"), ESearchCase::IgnoreCase))
				&& (ResObj == nullptr || WidgetName.Contains(TEXT("BG"), ESearchCase::IgnoreCase) || WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase))
				&& (CurCol.R < 0.05f || (CurCol.R > 0.85f && CurCol.G > 0.85f && CurCol.B > 0.85f)))
			{
				Border->SetBrush(GThemeBrushes.BrushAgedOak);
				Border->SetBrushColor(FLinearColor::White);
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				Border->SetBrush(*Brush);
				Border->SetBrushColor(FLinearColor::White);
			}
			else if (bIsVanillaChromeTint)
			{
				Border->SetBrush(GThemeBrushes.BrushMahogany);
				Border->SetBrushColor(FLinearColor::White);
			}
		}
		else if (UButton* Btn = Cast<UButton>(Widget))
		{
			FButtonStyle Style = Btn->GetStyle();
			// CRITICAL: Preserve transparent overlay hitbox buttons (Shop cards, Shop tabs, HUB tier/milestone hitboxes)
			// so child icons, item names, prices, and category labels are NEVER occluded!
			const bool bIsTransparentNormal = (Style.Normal.DrawAs == ESlateBrushDrawType::NoDrawType)
				|| (Style.Normal.TintColor.GetSpecifiedColor().A < 0.05f);
			if (bIsTransparentNormal || FantisFactoryUI::IsOverlayHitboxButtonName(NameView, OuterView))
			{
				FSlateBrush TransparentBrush;
				TransparentBrush.DrawAs = ESlateBrushDrawType::NoDrawType;
				FSlateBrush HoverHighlight = GThemeBrushes.BrushSelectionBrassGlow;
				HoverHighlight.TintColor = FSlateColor(FLinearColor(1.0f, 1.0f, 1.0f, 0.24f));
				Style.SetNormal(TransparentBrush);
				Style.SetHovered(HoverHighlight);
				Style.SetPressed(HoverHighlight);
				Style.SetDisabled(TransparentBrush);
				Btn->SetStyle(Style);
				return;
			}
			const bool bIsTab = WidgetName.Contains(TEXT("Tab"), ESearchCase::IgnoreCase)
				|| OuterClassName.Contains(TEXT("SlidingTabs"), ESearchCase::IgnoreCase);
			Style.SetNormal(bIsTab ? GThemeBrushes.BrushTabInactive : GThemeBrushes.BrushBtnNormal);
			Style.SetHovered(bIsTab ? GThemeBrushes.BrushTabActive : GThemeBrushes.BrushBtnHover);
			Style.SetPressed(bIsTab ? GThemeBrushes.BrushTabActive : GThemeBrushes.BrushBtnPressed);
			Style.SetDisabled(GThemeBrushes.BrushSidebarWalnut);
			Btn->SetStyle(Style);
		}
		else if (UEditableTextBox* EditBox = Cast<UEditableTextBox>(Widget))
		{
			FEditableTextBoxStyle Style = EditBox->WidgetStyle;
			Style.SetBackgroundImageNormal(GThemeBrushes.BrushInputField);
			Style.SetBackgroundImageHovered(GThemeBrushes.BrushBtnHover);
			Style.SetBackgroundImageFocused(GThemeBrushes.BrushTabActive);
			Style.SetBackgroundImageReadOnly(GThemeBrushes.BrushSidebarWalnut);
			Style.SetForegroundColor(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
			EditBox->WidgetStyle = Style;
		}
		else if (UEditableText* EditTxt = Cast<UEditableText>(Widget))
		{
			FEditableTextStyle Style = EditTxt->WidgetStyle;
			Style.SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
			EditTxt->SetWidgetStyle(Style);
		}
		else if (UCheckBox* Check = Cast<UCheckBox>(Widget))
		{
			FCheckBoxStyle Style = Check->GetWidgetStyle();
			Style.SetUncheckedImage(GThemeBrushes.BrushSlotCopperFelt);
			Style.SetUncheckedHoveredImage(GThemeBrushes.BrushBtnHover);
			Style.SetUncheckedPressedImage(GThemeBrushes.BrushBtnPressed);
			Style.SetCheckedImage(GThemeBrushes.BrushSelectionBrassGlow);
			Style.SetCheckedHoveredImage(GThemeBrushes.BrushTabActive);
			Style.SetCheckedPressedImage(GThemeBrushes.BrushBtnPressed);
			Check->SetWidgetStyle(Style);
		}
		else if (UScrollBox* Scroll = Cast<UScrollBox>(Widget))
		{
			FScrollBarStyle BarStyle = Scroll->GetWidgetBarStyle();
			BarStyle.SetNormalThumbImage(GThemeBrushes.BrushTabActive);
			BarStyle.SetHoveredThumbImage(GThemeBrushes.BrushBtnHover);
			BarStyle.SetDraggedThumbImage(GThemeBrushes.BrushSelectionBrassGlow);
			BarStyle.SetVerticalBackgroundImage(GThemeBrushes.BrushInputField);
			BarStyle.SetHorizontalBackgroundImage(GThemeBrushes.BrushInputField);
			Scroll->SetWidgetBarStyle(BarStyle);
		}
		else if (UProgressBar* Bar = Cast<UProgressBar>(Widget))
		{
			const auto Role = FantisFactoryUI::ClassifyWidgetRole(NameView, OuterView, "");
			FProgressBarStyle Style = Bar->GetWidgetStyle();
			Style.SetBackgroundImage(GThemeBrushes.BrushTubeFrame);
			if (Role == FantisFactoryUI::EFFUIWidgetRole::ProgressHealthElixir)
			{
				Style.SetFillImage(GThemeBrushes.BrushTubeFillCrimson);
			}
			else if (Role == FantisFactoryUI::EFFUIWidgetRole::ProgressEmber)
			{
				Style.SetFillImage(GThemeBrushes.BrushTubeFillEmber);
			}
			else
			{
				Style.SetFillImage(GThemeBrushes.BrushTubeFillAether);
			}
			Bar->SetWidgetStyle(Style);
			Bar->SetFillColorAndOpacity(FLinearColor::White);
		}
		else if (USlider* Slider = Cast<USlider>(Widget))
		{
			FSliderStyle Style = Slider->GetWidgetStyle();
			Style.SetNormalBarImage(GThemeBrushes.BrushSliderTrack);
			Style.SetHoveredBarImage(GThemeBrushes.BrushSliderTrack);
			Style.SetNormalThumbImage(GThemeBrushes.BrushSliderLever);
			Style.SetHoveredThumbImage(GThemeBrushes.BrushSliderLever);
			Slider->SetWidgetStyle(Style);
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
		{
			const FString CurStr = Txt->GetText().ToString();
			const FTCHARToUTF8 CurUtf8(*CurStr);
			const std::string_view Renamed = FantisFactoryUI::NormalizeFantasyHeaderText(
				std::string_view(CurUtf8.Get(), CurUtf8.Length()));
			if (!Renamed.empty())
			{
				const FUTF8ToTCHAR Conv(Renamed.data(), static_cast<int32>(Renamed.size()));
				Txt->SetText(FText::FromString(FString::ConstructFromPtrSize(Conv.Get(), Conv.Length())));
			}

			const auto Role = FantisFactoryUI::ClassifyWidgetRole(NameView, OuterView, "");
			if (Role == FantisFactoryUI::EFFUIWidgetRole::ParchmentInset
				|| Role == FantisFactoryUI::EFFUIWidgetRole::BannerWarningParchment)
			{
				Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kSepiaInkHex)));
			}
			else if (Role == FantisFactoryUI::EFFUIWidgetRole::HeaderBrassPlaque
				|| Role == FantisFactoryUI::EFFUIWidgetRole::SubHeaderBrassBar)
			{
				Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
				Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			}
			else
			{
				const FLinearColor CurColor = Txt->GetColorAndOpacity().GetSpecifiedColor();
				const bool bIsLockedHint = WidgetName.Contains(TEXT("Locked"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Disabled"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Hint"), ESearchCase::IgnoreCase)
					|| Txt->GetRenderOpacity() < 0.85f
					|| !Txt->GetIsEnabled();
				const FantisFactoryUI::FLinearRGBA SafeCol = FantisFactoryUI::EnforceLegibleTextColorOnWood(
					CurColor.R, CurColor.G, CurColor.B, CurColor.A * Txt->GetRenderOpacity(), bIsLockedHint);
				Txt->SetColorAndOpacity(FSlateColor(FLinearColor(SafeCol.R, SafeCol.G, SafeCol.B, SafeCol.A)));
				if (Txt->GetRenderOpacity() < 0.85f)
				{
					Txt->SetRenderOpacity(0.92f);
				}
			}
		}
	});
}

void ThemeWidgetTree(UWidgetTree* Tree, const FString& OuterClassName)
{
	TSet<UWidgetTree*> VisitedTrees;
	ThemeWidgetTreeInternal(Tree, OuterClassName, VisitedTrees);
}

static const TCHAR* kThemeTargetWidgetPaths[] = {
	TEXT("/Game/FactoryGame/Interface/UI/Widget_Window_DarkMode.Widget_Window_DarkMode_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_Window_ContentBackground_DarkMode.Widget_Window_ContentBackground_DarkMode_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_Window_AlternateContentBackground_DarkMode.Widget_Window_AlternateContentBackground_DarkMode_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Tooltip/Widget_Tooltip.Widget_Tooltip_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_Popup.Widget_Popup_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_PopupDefaultText.Widget_PopupDefaultText_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_PopupSplitStack.Widget_PopupSplitStack_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_Button.Widget_Button_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_StandardButton.Widget_StandardButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_StandardButton_Togglable.Widget_StandardButton_Togglable_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/BPW_DarkButton.BPW_DarkButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/BPW_BlackButton.BPW_BlackButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/TogglableButton/BPW_TogglableButton.BPW_TogglableButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_ListButton.Widget_ListButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_ManufacturingButton.Widget_ManufacturingButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_RecipeButton.Widget_RecipeButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_ProgressBar.Widget_ProgressBar_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/BPW_LerpingProgressBar.BPW_LerpingProgressBar_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_Overclock.Widget_Overclock_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_Overclock_AdjustTargetRate.Widget_Overclock_AdjustTargetRate_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/InventorySlots/Widget_InventorySlot.Widget_InventorySlot_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_Inventory.Widget_Inventory_C"),
	TEXT("/Game/FactoryGame/Character/Player/Widget_PlayerInventory.Widget_PlayerInventory_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/BPW_OutputInventorySlot.BPW_OutputInventorySlot_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_ManufacturingIOSlot.Widget_ManufacturingIOSlot_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Output_Slot.Widget_Output_Slot_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_CostSlotWrapper.Widget_CostSlotWrapper_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_CostSlotWrapperHUD.Widget_CostSlotWrapperHUD_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BP_GameUI.BP_GameUI_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Hotbar/Widget_HotbarContainer.Widget_HotbarContainer_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Hotbar/Widget_HotbarEntry.Widget_HotbarEntry_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Hotbar/Widget_HotbarIndicator.Widget_HotbarIndicator_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Player/Widget_PlayerHealthBar.Widget_PlayerHealthBar_C"),
	TEXT("/Game/FactoryGame/Interface/UI/Compass/Widget_Compass_new.Widget_Compass_new_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Customiser/BPW_CustomiserHUD.BPW_CustomiserHUD_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Widget_BuildMode.Widget_BuildMode_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/RadialMenu/Widget_RadialMenu.Widget_RadialMenu_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/RadialMenu/Widget_RadialMenuButton.Widget_RadialMenuButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenu.Widget_BuildMenu_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenu_InfoBox.Widget_BuildMenu_InfoBox_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Codex/Widget_Codex_Container.Widget_Codex_Container_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM.BPW_MAM_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop.BPW_ResourceSinkShop_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Manufacturing.Widget_Manufacturing_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Generator.Widget_Generator_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_GeoThermal_Generator.Widget_GeoThermal_Generator_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/Widget_ManualManufacturing.Widget_ManualManufacturing_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceElevator.BPW_SpaceElevator_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceEleavtorPhaseScreen.BPW_SpaceEleavtorPhaseScreen_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceElevatorSlot.BPW_SpaceElevatorSlot_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_ProjectAssemblyLaunch.BPW_ProjectAssemblyLaunch_C"),
	// HUB / Keep Milestone Terminal & Payoff
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost.Widget_TradingPost_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_TierButton.Widget_TradingPost_TierButton_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_RecipeInfoBox.Widget_TradingPost_RecipeInfoBox_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_RecipePreview.Widget_TradingPost_RecipePreview_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPostSchematicCostInfo.Widget_TradingPostSchematicCostInfo_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPostPayOffSlot.Widget_TradingPostPayOffSlot_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_PayOffGrid.Widget_TradingPost_PayOffGrid_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_ActivateSchematicButton.Widget_TradingPost_ActivateSchematicButton_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost_ShipAwayFeedback.Widget_TradingPost_ShipAwayFeedback_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_SchematicButton.Widget_SchematicButton_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Hub_TierButton.BPW_Hub_TierButton_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Hub_SchematicButton.BPW_Hub_SchematicButton_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Hub_SelectMilestoneButton.BPW_Hub_SelectMilestoneButton_C"),
	// Build Menu Tabs, Categories, Subcategories, Recipes & Search
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_SlidingTabs.Widget_SlidingTabs_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/Widget_SlidingTabs_Button.Widget_SlidingTabs_Button_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_CategoryButton.Widget_CategoryButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenu_CategoryButton.Widget_BuildMenu_CategoryButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenu_SubCategoryButton.Widget_BuildMenu_SubCategoryButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenu_SubCategoryButtons_Container.Widget_BuildMenu_SubCategoryButtons_Container_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/BuildMenu/Prototype/Widget_BuildMenuRecipeButton.Widget_BuildMenuRecipeButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/QuickSearch/BPW_QuickSearch.BPW_QuickSearch_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/ComboBox/BPW_ComboboxSearch.BPW_ComboboxSearch_C"),
	TEXT("/Game/FactoryGame/-Shared/Blueprint/Widget_ButtonHintSearch.Widget_ButtonHintSearch_C"),
	// Codex, MAM, Sink/Shop & Inventory
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Codex/Widget_Codex_Mail.Widget_Codex_Mail_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Codex/Widget_Codex_Message.Widget_Codex_Message_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Codex/Widget_Codex_MessageButton.Widget_Codex_MessageButton_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/MAMTree/BPW_MAMTree_ListButtonInfo.BPW_MAMTree_ListButtonInfo_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM_HardDriveScanner.BPW_MAM_HardDriveScanner_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/UI/BPW_ResourceSink.BPW_ResourceSink_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop_Item.BPW_ResourceSinkShop_Item_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop_CategoryButtons.BPW_ResourceSinkShop_CategoryButtons_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop_Banner.BPW_ResourceSinkShop_Banner_C"),
	TEXT("/Game/FactoryGame/BPW_ResourceSinkShop_Subcategory_Header.BPW_ResourceSinkShop_Subcategory_Header_C"),
	TEXT("/Game/FactoryGame/BPW_ResourceSinkShop_ProductPage.BPW_ResourceSinkShop_ProductPage_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/ProductionDisplay/BPW_ProductionDisplayModule_Input.BPW_ProductionDisplayModule_Input_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/ProductionDisplay/BPW_ProductionDisplayModule_InputOutput.BPW_ProductionDisplayModule_InputOutput_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/ProductionDisplay/BPW_ProductionDisplayModule_Input_Generator.BPW_ProductionDisplayModule_Input_Generator_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/Widget_ManualManufacturing_Container.Widget_ManualManufacturing_Container_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/Widget_SmallManufacturingScreen.Widget_SmallManufacturingScreen_C"),
	TEXT("/Game/FactoryGame/Character/Player/Widget_PlayerInventoryAddon.Widget_PlayerInventoryAddon_C"),
	TEXT("/Game/FactoryGame/Character/Player/Widget_PlayerEquipmentInventory.Widget_PlayerEquipmentInventory_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/KeybindingHints/Widget_Hint.Widget_Hint_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/KeybindingHints/Widget_HintContainer.Widget_HintContainer_C"),
	// Power Grid, Storage, Switches & Warning Banners
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/UI/Widget_PowerPole.Widget_PowerPole_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_PowerCircuitGraph.Widget_PowerCircuitGraph_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/UI/BPW_PowerStorage.BPW_PowerStorage_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/UI/BPW_PowerStorageInfo.BPW_PowerStorageInfo_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerSwitch/UI/BPW_PowerSwitch.BPW_PowerSwitch_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/UI/BPW_AlienPower.BPW_AlienPower_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_StandbyButton.Widget_StandbyButton_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_Manufacturing_Warning.Widget_Manufacturing_Warning_C"),
	TEXT("/Game/FactoryGame/Character/Player/CentralStorageInventory/BPW_CentralStorage_InventoryWarning.BPW_CentralStorage_InventoryWarning_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/InputTextWarning/BPW_InputTextWarning.BPW_InputTextWarning_C"),
};

bool OnUIAnimTick(float DeltaTime)
{
	if (!IsInGameThread() || !GSteampunkUIEnabled)
	{
		return true;
	}
	GUIAnimElapsed += DeltaTime;

	for (int32 i = GAnimatedCompassWidgets.Num() - 1; i >= 0; --i)
	{
		if (UWidget* W = GAnimatedCompassWidgets[i].Get())
		{
			W->SetRenderTransformAngle(FMath::Sin(GUIAnimElapsed * 0.45f) * 2.5f);
		}
		else
		{
			GAnimatedCompassWidgets.RemoveAtSwap(i);
		}
	}

	for (int32 i = GActiveSpireWidgets.Num() - 1; i >= 0; --i)
	{
		if (UUserWidget* SpireW = GActiveSpireWidgets[i].Get())
		{
			if (SpireW->IsInViewport() && IsValid(SpireW->WidgetTree))
			{
				const int32 PhaseIdx = ResolveActiveSpirePhaseIndex(SpireW->WidgetTree);
				const FString ClsName = SpireW->GetClass() ? SpireW->GetClass()->GetName() : FString();
				SpireW->WidgetTree->ForEachWidget([&](UWidget* Child)
				{
					PatchSpireWidget(Child, ClsName, PhaseIdx);
				});
			}
		}
		else
		{
			GActiveSpireWidgets.RemoveAtSwap(i);
		}
	}

	static float LiveSweepAccum = 0.0f;
	LiveSweepAccum += DeltaTime;
	if (LiveSweepAccum >= 0.20f)
	{
		LiveSweepAccum = 0.0f;
		for (TObjectIterator<UUserWidget> It; It; ++It)
		{
			UUserWidget* Inst = *It;
			if (!IsValid(Inst)
				|| Inst->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject)
				|| !Inst->IsInViewport())
			{
				continue;
			}
			const FString ClsName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
			if (ClsName.Contains(TEXT("FFPresentationSlideWidget")))
			{
				continue;
			}
			// Re-enforce dynamic state widgets (HUB tiers/milestones, Production IO white plates, Shop, Equipment, Window chrome)
			const bool bDynamicRefresh = ClsName.Contains(TEXT("TradingPost"))
				|| ClsName.Contains(TEXT("BPW_Hub_"))
				|| ClsName.Contains(TEXT("ProductionDisplay"))
				|| ClsName.Contains(TEXT("Manufacturing"))
				|| ClsName.Contains(TEXT("ResourceSinkShop"))
				|| ClsName.Contains(TEXT("PlayerEquipmentInventory"))
				|| ClsName.Contains(TEXT("Widget_Window_DarkMode"));
			if (!bDynamicRefresh && GThemedWidgetInstances.Contains(Inst))
			{
				continue;
			}
			GThemedWidgetInstances.Add(Inst);
			ThemeWidgetTree(Inst->WidgetTree, ClsName);
		}
	}
	return true;
}
#endif
} // namespace

void FFantisUIThemePatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GGameUIConstructHook.IsValid())
	{
		GGameUIConstructHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGGameUI,
			NativeConstruct,
			[](UFGGameUI* Self)
			{
				if (IsValid(Self) && GSteampunkUIEnabled && !GThemedWidgetInstances.Contains(Self))
				{
					GThemedWidgetInstances.Add(Self);
					const FString ClassName = Self->GetClass() ? Self->GetClass()->GetName() : FString();
					ThemeWidgetTree(Self->WidgetTree, ClassName);
				}
			});
	}

	if (!GInteractWidgetInitHook.IsValid())
	{
		GInteractWidgetInitHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGInteractWidget,
			Native_Init,
			[](UFGInteractWidget* Self)
			{
				if (IsValid(Self) && GSteampunkUIEnabled)
				{
					const FString ClassName = Self->GetClass() ? Self->GetClass()->GetName() : FString();
					const bool bIsSpire = ClassName.Contains(TEXT("SpaceElevator")) || ClassName.Contains(TEXT("SpaceEleavtor"));
					if (bIsSpire)
					{
						GActiveSpireWidgets.AddUnique(Self);
						ThemeWidgetTree(Self->WidgetTree, ClassName);
					}
					else if (!GThemedWidgetInstances.Contains(Self))
					{
						GThemedWidgetInstances.Add(Self);
						ThemeWidgetTree(Self->WidgetTree, ClassName);
					}
				}
			});
	}

	if (!GUIAnimTickerHandle.IsValid())
	{
		GUIAnimTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateStatic(&OnUIAnimTick),
			0.033f);
	}
#endif
}

void FFantisUIThemePatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GGameUIConstructHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGGameUI, NativeConstruct, GGameUIConstructHook);
		GGameUIConstructHook.Reset();
	}
	if (GInteractWidgetInitHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGInteractWidget, Native_Init, GInteractWidgetInitHook);
		GInteractWidgetInitHook.Reset();
	}
	if (GUIAnimTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GUIAnimTickerHandle);
		GUIAnimTickerHandle.Reset();
	}
	GThemedWidgetInstances.Empty();
	GAnimatedGearWidgets.Empty();
	GAnimatedCompassWidgets.Empty();
	GActiveSpireWidgets.Empty();
#endif
}

void FFantisUIThemePatcher::ApplyAllUIThemeOverrides()
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GSteampunkUIEnabled || !EnsureThemeBrushesLoaded())
	{
		return;
	}

	int32 PatchedArchetypes = 0;
	for (const TCHAR* WidgetPath : kThemeTargetWidgetPaths)
	{
		if (UClass* WidgetCls = LoadClass<UUserWidget>(nullptr, WidgetPath))
		{
			FFantisFactoryModule::KeepAssetAlive(WidgetCls);
			if (UWidgetBlueprintGeneratedClass* WBPGC = Cast<UWidgetBlueprintGeneratedClass>(WidgetCls))
			{
				if (UWidgetTree* Tree = WBPGC->GetWidgetTreeArchetype())
				{
					ThemeWidgetTree(Tree, WidgetCls->GetName());
					++PatchedArchetypes;
				}
			}
		}
	}

	int32 PatchedLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (!IsValid(Inst) || Inst->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
		{
			continue;
		}
		const FString ClassName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
		if (ClassName.Contains(TEXT("FFPresentationSlideWidget")))
		{
			continue;
		}
		if (!GThemedWidgetInstances.Contains(Inst))
		{
			GThemedWidgetInstances.Add(Inst);
			ThemeWidgetTree(Inst->WidgetTree, ClassName);
			++PatchedLive;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisUIThemePatcher: Applied Magical Steampunk Wood UI theme (Archetypes=%d, LiveInstances=%d)."),
		PatchedArchetypes, PatchedLive);
#endif
}

void FFantisUIThemePatcher::SetSteampunkUIEnabled(const bool bEnable)
{
	if (GSteampunkUIEnabled == bEnable)
	{
		return;
	}
	GSteampunkUIEnabled = bEnable;
	if (bEnable)
	{
		ApplyAllUIThemeOverrides();
	}
}

bool FFantisUIThemePatcher::IsSteampunkUIEnabled()
{
	return GSteampunkUIEnabled;
}

void FFantisUIThemePatcher::SyncConfigFromManager(const UConfigManager* ConfigManager)
{
	if (!IsValid(ConfigManager))
	{
		return;
	}
	const FConfigId ConfigId{ TEXT("FantisFactory"), TEXT("") };
	UConfigPropertySection* RootSection = ConfigManager->GetConfigurationRootSection(ConfigId);
	if (!IsValid(RootSection))
	{
		return;
	}
	bool bEnabled = true;
	if (const TObjectPtr<UConfigProperty>* FoundProp = RootSection->SectionProperties.Find(UFFModConfiguration::kEnableSteampunkUIKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundProp->Get()))
		{
			bEnabled = BoolProp->Value;
		}
	}
	SetSteampunkUIEnabled(bEnabled);
}

bool FFantisUIThemePatcher::RunUIThemeVisualQA(const FString& OutputPngPath)
{
#if !UE_SERVER
	if (!EnsureThemeBrushesLoaded() || !FApp::CanEverRender() || !FSlateApplication::IsInitialized())
	{
		return false;
	}

	const int32 Width = 960;
	const int32 Height = 540;

	TSharedRef<SWidget> Showcase =
		SNew(SBorder)
		.BorderImage(&GThemeBrushes.BrushMahogany)
		.Padding(FMargin(28.0f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 16.0f)
			[
				SNew(SBorder)
				.BorderImage(&GThemeBrushes.BrushBrassPlaque)
				.Padding(FMargin(24.0f, 10.0f))
				[
					SNew(STextBlock)
					.Text(FText::FromString(TEXT("STONE BLOOMERY  —  ARCANE SMELTING HEARTH")))
					.ColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)))
				]
			]
			+ SVerticalBox::Slot().FillHeight(1.0f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(0.55f).Padding(0.0f, 0.0f, 16.0f, 0.0f)
				[
					SNew(SBorder)
					.BorderImage(&GThemeBrushes.BrushAgedOak)
					.Padding(FMargin(18.0f))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 12.0f)
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f)
							[
								SNew(SBox).WidthOverride(72.0f).HeightOverride(72.0f)
								[ SNew(SImage).Image(&GThemeBrushes.BrushSlotCopperFelt) ]
							]
							+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 10.0f, 0.0f)
							[
								SNew(SBox).WidthOverride(72.0f).HeightOverride(72.0f)
								[ SNew(SImage).Image(&GThemeBrushes.BrushSlotActiveRune) ]
							]
							+ SHorizontalBox::Slot().AutoWidth()
							[
								SNew(SBox).WidthOverride(64.0f).HeightOverride(64.0f)
								[ SNew(SImage).Image(&GThemeBrushes.BrushGearSmall) ]
							]
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 8.0f)
						[
							SNew(SOverlay)
							+ SOverlay::Slot()
							[ SNew(SBox).HeightOverride(34.0f)[ SNew(SImage).Image(&GThemeBrushes.BrushTubeFrame) ] ]
							+ SOverlay::Slot().Padding(FMargin(16.0f, 6.0f, 96.0f, 6.0f))
							[ SNew(SImage).Image(&GThemeBrushes.BrushTubeFillEmber) ]
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 8.0f)
						[
							SNew(SOverlay)
							+ SOverlay::Slot()
							[ SNew(SBox).HeightOverride(34.0f)[ SNew(SImage).Image(&GThemeBrushes.BrushTubeFrame) ] ]
							+ SOverlay::Slot().Padding(FMargin(16.0f, 6.0f, 60.0f, 6.0f))
							[ SNew(SImage).Image(&GThemeBrushes.BrushTubeFillAether) ]
						]
					]
				]
				+ SHorizontalBox::Slot().FillWidth(0.45f)
				[
					SNew(SBorder)
					.BorderImage(&GThemeBrushes.BrushParchment)
					.Padding(FMargin(20.0f))
					[
						SNew(STextBlock)
						.AutoWrapText(true)
						.Text(FText::FromString(TEXT("Guild Ledger: Refined Wrought Iron & Brass Alloys.\n\nVellum parchment with Sepia Ink (#23170E) for crisp readability.")))
						.ColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kSepiaInkHex)))
					]
				]
			]
		];

	UTextureRenderTarget2D* RT = NewObject<UTextureRenderTarget2D>();
	RT->InitCustomFormat(Width, Height, PF_B8G8R8A8, false);
	RT->ClearColor = FLinearColor::Black;
	RT->UpdateResourceImmediate(true);

	FWidgetRenderer* Renderer = new FWidgetRenderer(true, false);
	Renderer->DrawWidget(RT, Showcase, FVector2D(Width, Height), 0.0f, false);
	Renderer->DrawWidget(RT, Showcase, FVector2D(Width, Height), 0.0f, false);
	FlushRenderingCommands();

	TArray<FColor> Pixels;
	FReadSurfaceDataFlags ReadFlags(RCM_UNorm);
	ReadFlags.SetLinearToGamma(false);
	FTextureRenderTargetResource* RTRes = RT->GameThread_GetRenderTargetResource();
	const bool bReadOk = RTRes && RTRes->ReadPixels(Pixels, ReadFlags) && Pixels.Num() == Width * Height;
	delete Renderer;

	if (!bReadOk)
	{
		return false;
	}
	for (FColor& P : Pixels)
	{
		P.A = 255;
	}
	const FImageView View(Pixels.GetData(), Width, Height, EGammaSpace::sRGB);
	return FImageUtils::SaveImageByExtension(*OutputPngPath, View);
#else
	return false;
#endif
}

void FFantisUIThemePatcher::SyncConfigFromGameInstance(UGameInstance* GameInstance)
{
	if (IsValid(GameInstance))
	{
		SyncConfigFromManager(GameInstance->GetSubsystem<UConfigManager>());
	}
}

void FFantisUIThemePatcher::SyncConfigFromWorld(UWorld* World)
{
	if (IsValid(World))
	{
		SyncConfigFromGameInstance(World->GetGameInstance());
	}
}

