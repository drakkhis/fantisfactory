#include "UI/FantisCondensingTurbineUIPatcher.h"

#include "CoreGlobals.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "Misc/CoreMiscDefines.h"

#if !UE_SERVER
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Buildables/FFBuildableSteamExpansion.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/PanelWidget.h"
#include "Components/ProgressBar.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Containers/Ticker.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "FantisProgressionContent.h"
#include "Patching/NativeHookManager.h"
#include "Resources/FGItemDescriptor.h"
#include "Styling/SlateTypes.h"
#include "UI/FGGameUI.h"
#include "UI/FGInteractWidget.h"
#include "UI/FGUserWidget.h"
#include "UI/FantisUIThemePatcher.h"

namespace FantisCondensingUIPatcherInternal
{
const FName kCondensateCardName(TEXT("FF_CondensateGaugeCard"));
const FName kCoolingBannerName(TEXT("FF_CoolingTowerPowerAlert"));
constexpr int32 kCondensateMaxDetachedTicksBeforePrune = 4;

// Verified CanvasPanel_0 (822x854) bottom-left fluid bay in Widget_Generator_C:
// HighlightBorderFuel occupies Y=0..465 (X=0..260); Widget_Overclock starts at X=272, Y=496;
// BPW_FluidModule occupies Left=2, Top=476 (collapsed when mRequiresSupplementalResource == false).
constexpr float kCardPosX = 10.0f;
constexpr float kCardDefaultPosY = 490.0f;
constexpr float kCardWidth = 244.0f;
constexpr float kCardHeight = 192.0f;
constexpr float kCardInnerWidth = kCardWidth - 24.0f; // 12px left + 12px right border padding = 220px bar width

// Verified CanvasPanel_0 (849x866, inside mManufacturingTab) center status gap in Widget_Manufacturing_C:
// InputOverlay X=8..336 Y=80..480, OutputOverlay X=513..841 Y=80..480, mRecipeName Y=35..66,
// Widget_Manufacturing_Warning Left=355 Top=125 W=140 H=90 ZOrder=1, Idle bar below Y=235.
constexpr float kCoolingBannerPosX = 344.0f;
constexpr float kCoolingBannerPosY = 116.0f;
constexpr float kCoolingBannerWidth = 162.0f;
constexpr float kCoolingBannerHeight = 102.0f;
constexpr int32 kCoolingBannerZOrder = 12;

inline FLinearColor SrgbColor(const uint8 R, const uint8 G, const uint8 B, const uint8 A = 255)
{
	FLinearColor Linear = FLinearColor::FromSRGBColor(FColor(R, G, B, 255));
	Linear.A = static_cast<float>(A) / 255.0f;
	return Linear;
}

enum class ECondensateUIState : uint8
{
	Unknown = 0,
	Flowing,
	HighFill,
	Backpressured,
	Standby,
	Idle,
};

enum class ECondensateNoteMode : uint8
{
	None = 0,
	Backpressured,
	Mk2Cap,
	ThresholdHint,
};

struct FTrackedCondensingGeneratorUI
{
	TWeakObjectPtr<AFFBuildableCondensingSteamTurbine> LastTurbine;
	TWeakObjectPtr<USizeBox> CardRoot;
	TWeakObjectPtr<UBorder> CardBorder;
	TWeakObjectPtr<UBorder> StatusBadgeBorder;
	TWeakObjectPtr<UProgressBar> FillBar;
	TWeakObjectPtr<USizeBox> StallMarkerBox;
	TWeakObjectPtr<UTextBlock> VolumeText;
	TWeakObjectPtr<UTextBlock> FlowText;
	TWeakObjectPtr<UTextBlock> StatusText;
	TWeakObjectPtr<UTextBlock> NoteText;

	int32 DetachedTicks = 0;
	ECondensateUIState LastVisualState = ECondensateUIState::Unknown;
	ECondensateNoteMode LastNoteMode = ECondensateNoteMode::None;
	bool bLastSteampunkTheme = false;
	bool bHasThemeSynced = false;
	int32 LastFillPermille = INDEX_NONE;
	int32 LastFlowTenths = INDEX_NONE;
	int32 LastMaxFlowTenths = INDEX_NONE;
	int32 LastCapacityTenths = INDEX_NONE;
	int32 LastThresholdPermille = INDEX_NONE;
	bool bLoggedInjection = false;
};

struct FTrackedCoolingTowerUI
{
	TWeakObjectPtr<AFFBuildableCoolingTower> LastTower;
	TWeakObjectPtr<USizeBox> BannerRoot;
	TWeakObjectPtr<UBorder> CardBorder;
	TWeakObjectPtr<UTextBlock> MessageText;
	int32 DetachedTicks = 0;
	bool bLoggedInjection = false;
};

FDelegateHandle GCondensingBaseConstructAfterHook;
FDelegateHandle GCondensingInteractInitAfterHook;
FDelegateHandle GCondensingRequestWidgetAfterHook;
FDelegateHandle GCondensingWorldCleanupHandle;
FTSTicker::FDelegateHandle GCondensingSyncTickerHandle;
TMap<TWeakObjectPtr<UFGInteractWidget>, FTrackedCondensingGeneratorUI> GActiveGeneratorWidgets;
TMap<TWeakObjectPtr<UFGInteractWidget>, FTrackedCoolingTowerUI> GActiveManufacturingWidgets;

bool IsTargetGeneratorWidget(const UFGInteractWidget* Widget)
{
	if (!IsValid(Widget) || Widget->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
	{
		return false;
	}
	const UClass* Cls = Widget->GetClass();
	if (!Cls)
	{
		return false;
	}
	const FString Name = Cls->GetName();
	return Name.Contains(TEXT("Widget_Generator")) && !Name.Contains(TEXT("GeoThermal"));
}

FSlateFontInfo ResolveBaseFont(UFGInteractWidget* Widget, const float SizeOverride)
{
	FSlateFontInfo FontInfo;
	bool bFound = false;
	if (IsValid(Widget) && IsValid(Widget->WidgetTree))
	{
		Widget->WidgetTree->ForEachWidget([&](UWidget* Child)
		{
			if (!bFound)
			{
				if (const UTextBlock* Txt = Cast<UTextBlock>(Child))
				{
					FontInfo = Txt->GetFont();
					bFound = true;
				}
			}
		});
	}
	if (!bFound)
	{
		FontInfo = FCoreStyle::GetDefaultFontStyle("Regular", static_cast<int32>(SizeOverride));
	}
	FontInfo.Size = SizeOverride;
	return FontInfo;
}

UCanvasPanel* FindGeneratorCanvas(UFGInteractWidget* Widget)
{
	if (!IsValid(Widget) || !IsValid(Widget->WidgetTree))
	{
		return nullptr;
	}
	if (UCanvasPanel* MainCanvas = Cast<UCanvasPanel>(Widget->WidgetTree->FindWidget(TEXT("CanvasPanel_0"))))
	{
		return MainCanvas;
	}
	if (UWidget* StandardModule = Widget->WidgetTree->FindWidget(TEXT("mProductionModule_Standard")))
	{
		if (UCanvasPanel* ParentCanvas = Cast<UCanvasPanel>(StandardModule->GetParent()))
		{
			return ParentCanvas;
		}
	}
	if (UWidget* FluidModule = Widget->WidgetTree->FindWidget(TEXT("BPW_FluidModule")))
	{
		if (UCanvasPanel* ParentCanvas = Cast<UCanvasPanel>(FluidModule->GetParent()))
		{
			return ParentCanvas;
		}
	}
	return nullptr;
}

float ComputeLeftColumnDockY(UFGInteractWidget* Widget)
{
	if (IsValid(Widget) && IsValid(Widget->WidgetTree))
	{
		if (UWidget* FluidModule = Widget->WidgetTree->FindWidget(TEXT("BPW_FluidModule")))
		{
			if (const UCanvasPanelSlot* FluidSlot = Cast<UCanvasPanelSlot>(FluidModule->Slot))
			{
				const FVector2D FluidPos = FluidSlot->GetPosition();
				return FMath::Clamp(FluidPos.Y + 14.0f, 484.0f, 520.0f);
			}
		}
	}
	return kCardDefaultPosY;
}

void ApplyCanvasDockLayout(UCanvasPanelSlot* CanvasSlot, const float DockY)
{
	if (!IsValid(CanvasSlot))
	{
		return;
	}
	CanvasSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
	CanvasSlot->SetAlignment(FVector2D(0.0f, 0.0f));
	CanvasSlot->SetPosition(FVector2D(kCardPosX, DockY));
	CanvasSlot->SetSize(FVector2D(kCardWidth, kCardHeight));
	CanvasSlot->SetAutoSize(false);
	CanvasSlot->SetZOrder(5);
}

USizeBox* FindExistingCardInPanel(UPanelWidget* Panel)
{
	if (!IsValid(Panel))
	{
		return nullptr;
	}
	const int32 NumChildren = Panel->GetChildrenCount();
	for (int32 Idx = 0; Idx < NumChildren; ++Idx)
	{
		if (USizeBox* Box = Cast<USizeBox>(Panel->GetChildAt(Idx)))
		{
			if (Box->GetFName() == kCondensateCardName)
			{
				return Box;
			}
		}
	}
	return nullptr;
}

void RecoverCardSubwidgets(USizeBox* CardRoot, FTrackedCondensingGeneratorUI& State)
{
	State.CardRoot = CardRoot;
	if (!IsValid(CardRoot))
	{
		return;
	}
	UBorder* Border = Cast<UBorder>(CardRoot->GetContent());
	State.CardBorder = Border;
	if (!IsValid(Border))
	{
		return;
	}
	UVerticalBox* VBox = Cast<UVerticalBox>(Border->GetContent());
	if (!IsValid(VBox))
	{
		return;
	}
	const int32 Count = VBox->GetChildrenCount();
	for (int32 Idx = 0; Idx < Count; ++Idx)
	{
		UWidget* Child = VBox->GetChildAt(Idx);
		if (!IsValid(Child))
		{
			continue;
		}
		const FName ChildName = Child->GetFName();
		if (ChildName == FName(TEXT("FF_CondensateHeaderRow")))
		{
			if (UHorizontalBox* HeaderRow = Cast<UHorizontalBox>(Child))
			{
				const int32 HeaderCount = HeaderRow->GetChildrenCount();
				for (int32 HIdx = 0; HIdx < HeaderCount; ++HIdx)
				{
					if (UBorder* Badge = Cast<UBorder>(HeaderRow->GetChildAt(HIdx)))
					{
						if (Badge->GetFName() == FName(TEXT("FF_CondensateStatusBadge")))
						{
							State.StatusBadgeBorder = Badge;
							State.StatusText = Cast<UTextBlock>(Badge->GetContent());
						}
					}
				}
			}
		}
		else if (ChildName == FName(TEXT("FF_CondensateBarBox")))
		{
			if (USizeBox* BarBox = Cast<USizeBox>(Child))
			{
				if (UOverlay* BarOverlay = Cast<UOverlay>(BarBox->GetContent()))
				{
					const int32 OvCount = BarOverlay->GetChildrenCount();
					for (int32 OIdx = 0; OIdx < OvCount; ++OIdx)
					{
						UWidget* OvChild = BarOverlay->GetChildAt(OIdx);
						if (UProgressBar* Bar = Cast<UProgressBar>(OvChild))
						{
							State.FillBar = Bar;
						}
						else if (USizeBox* Marker = Cast<USizeBox>(OvChild))
						{
							if (Marker->GetFName() == FName(TEXT("FF_CondensateStallMarker")))
							{
								State.StallMarkerBox = Marker;
							}
						}
						else if (UTextBlock* VolTxt = Cast<UTextBlock>(OvChild))
						{
							State.VolumeText = VolTxt;
						}
					}
				}
			}
		}
		else if (ChildName == FName(TEXT("FF_CondensateRateRow")))
		{
			if (UHorizontalBox* RateRow = Cast<UHorizontalBox>(Child))
			{
				const int32 RateCount = RateRow->GetChildrenCount();
				for (int32 RIdx = 0; RIdx < RateCount; ++RIdx)
				{
					if (UTextBlock* Txt = Cast<UTextBlock>(RateRow->GetChildAt(RIdx)))
					{
						if (Txt->GetFName() == FName(TEXT("FF_CondensateFlowText")))
						{
							State.FlowText = Txt;
						}
					}
				}
			}
		}
		else if (ChildName == FName(TEXT("FF_CondensateNoteText")))
		{
			State.NoteText = Cast<UTextBlock>(Child);
		}
	}
}

bool EnsureCondensateCardConstructed(UFGInteractWidget* Widget, FTrackedCondensingGeneratorUI& State)
{
	if (State.CardRoot.IsValid() && State.FillBar.IsValid() && State.VolumeText.IsValid() && State.FlowText.IsValid())
	{
		return true;
	}

	UCanvasPanel* HostCanvas = FindGeneratorCanvas(Widget);
	if (!IsValid(HostCanvas))
	{
		return false;
	}

	const float DockY = ComputeLeftColumnDockY(Widget);

	if (USizeBox* Existing = FindExistingCardInPanel(HostCanvas))
	{
		RecoverCardSubwidgets(Existing, State);
		if (UCanvasPanelSlot* ExistingSlot = Cast<UCanvasPanelSlot>(Existing->Slot))
		{
			ApplyCanvasDockLayout(ExistingSlot, DockY);
		}
		if (State.CardRoot.IsValid() && State.FillBar.IsValid() && State.VolumeText.IsValid() && State.FlowText.IsValid())
		{
			return true;
		}
	}

	FSlateChildSize AutoSize(ESlateSizeRule::Automatic);
	FSlateChildSize FillSize(ESlateSizeRule::Fill);
	FillSize.Value = 1.0f;

	USizeBox* CardRoot = NewObject<USizeBox>(HostCanvas, kCondensateCardName);
	if (!IsValid(CardRoot))
	{
		return false;
	}
	CardRoot->SetWidthOverride(kCardWidth);
	CardRoot->SetHeightOverride(kCardHeight);
	CardRoot->SetClipping(EWidgetClipping::ClipToBounds);
	CardRoot->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	UBorder* CardBorder = NewObject<UBorder>(CardRoot, FName(TEXT("FF_CondensateCardBorder")));
	CardBorder->SetPadding(FMargin(12.0f, 10.0f, 12.0f, 10.0f));
	CardBorder->SetHorizontalAlignment(HAlign_Fill);
	CardBorder->SetVerticalAlignment(VAlign_Fill);
	CardBorder->SetClipping(EWidgetClipping::ClipToBounds);
	CardBorder->SetBrush(FSlateRoundedBoxBrush(
		SrgbColor(0x21, 0x14, 0x0E, 250),
		6.0f,
		SrgbColor(0xC8, 0x9B, 0x42, 255),
		1.75f));
	CardRoot->SetContent(CardBorder);

	UVerticalBox* VBox = NewObject<UVerticalBox>(CardBorder, FName(TEXT("FF_CondensateCardVBox")));
	VBox->SetClipping(EWidgetClipping::ClipToBounds);
	CardBorder->SetContent(VBox);

	// ------------------------------------------------------------------------
	// Row 1: Header (Icon [Auto] + "WARM CONDENSATE" [Fill] + Status Pill [Auto])
	// ------------------------------------------------------------------------
	UHorizontalBox* HeaderRow = NewObject<UHorizontalBox>(VBox, FName(TEXT("FF_CondensateHeaderRow")));
	HeaderRow->SetClipping(EWidgetClipping::ClipToBounds);
	if (UVerticalBoxSlot* HeaderSlot = VBox->AddChildToVerticalBox(HeaderRow))
	{
		HeaderSlot->SetSize(AutoSize);
		HeaderSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));
		HeaderSlot->SetHorizontalAlignment(HAlign_Fill);
		HeaderSlot->SetVerticalAlignment(VAlign_Center);
	}

	USizeBox* IconBox = NewObject<USizeBox>(HeaderRow, FName(TEXT("FF_CondensateIconBox")));
	IconBox->SetWidthOverride(22.0f);
	IconBox->SetHeightOverride(22.0f);
	if (UHorizontalBoxSlot* IconSlot = HeaderRow->AddChildToHorizontalBox(IconBox))
	{
		IconSlot->SetSize(AutoSize);
		IconSlot->SetPadding(FMargin(0.0f, 0.0f, 7.0f, 0.0f));
		IconSlot->SetHorizontalAlignment(HAlign_Left);
		IconSlot->SetVerticalAlignment(VAlign_Center);
	}

	UImage* IconImg = NewObject<UImage>(IconBox, FName(TEXT("FF_CondensateIcon")));
	UTexture2D* IconTex = UFGItemDescriptor::GetSmallIcon(UDesc_FF_Condensate::StaticClass());
	if (!IsValid(IconTex))
	{
		IconTex = LoadObject<UTexture2D>(
			nullptr,
			TEXT("/FantisFactoryIcons/Tier06/Icons/T_Icon_WarmCondensate_256.T_Icon_WarmCondensate_256"));
	}
	if (IsValid(IconTex))
	{
		IconImg->SetBrushFromTexture(IconTex, false);
	}
	IconImg->SetDesiredSizeOverride(FVector2D(22.0f, 22.0f));
	IconImg->SetColorAndOpacity(FLinearColor::White);
	IconBox->SetContent(IconImg);

	UTextBlock* TitleText = NewObject<UTextBlock>(HeaderRow, FName(TEXT("FF_CondensateTitleText")));
	TitleText->SetText(NSLOCTEXT("FantisFactory", "CondensateCard_Title", "WARM CONDENSATE"));
	TitleText->SetFont(ResolveBaseFont(Widget, 9.0f));
	TitleText->SetColorAndOpacity(FSlateColor(SrgbColor(0xF5, 0xE6, 0xC8, 255)));
	TitleText->SetClipping(EWidgetClipping::ClipToBounds);
	if (UHorizontalBoxSlot* TitleSlot = HeaderRow->AddChildToHorizontalBox(TitleText))
	{
		TitleSlot->SetSize(FillSize);
		TitleSlot->SetPadding(FMargin(0.0f, 0.0f, 6.0f, 0.0f));
		TitleSlot->SetHorizontalAlignment(HAlign_Fill);
		TitleSlot->SetVerticalAlignment(VAlign_Center);
	}

	UBorder* StatusBadge = NewObject<UBorder>(HeaderRow, FName(TEXT("FF_CondensateStatusBadge")));
	StatusBadge->SetPadding(FMargin(6.0f, 2.0f, 6.0f, 2.0f));
	StatusBadge->SetHorizontalAlignment(HAlign_Center);
	StatusBadge->SetVerticalAlignment(VAlign_Center);
	StatusBadge->SetBrush(FSlateRoundedBoxBrush(
		SrgbColor(0x12, 0x2B, 0x28, 240),
		3.0f,
		SrgbColor(0x45, 0xC8, 0xA8, 230),
		1.0f));
	if (UHorizontalBoxSlot* BadgeSlot = HeaderRow->AddChildToHorizontalBox(StatusBadge))
	{
		BadgeSlot->SetSize(AutoSize);
		BadgeSlot->SetHorizontalAlignment(HAlign_Right);
		BadgeSlot->SetVerticalAlignment(VAlign_Center);
	}

	UTextBlock* StatusText = NewObject<UTextBlock>(StatusBadge, FName(TEXT("FF_CondensateStatusText")));
	StatusText->SetFont(ResolveBaseFont(Widget, 8.0f));
	StatusText->SetText(NSLOCTEXT("FantisFactory", "CondensateStatus_FlowingShort", "FLOWING"));
	StatusText->SetColorAndOpacity(FSlateColor(SrgbColor(0x6C, 0xF0, 0xCE, 255)));
	StatusBadge->SetContent(StatusText);

	// Hairline divider
	USizeBox* DividerBox = NewObject<USizeBox>(VBox, FName(TEXT("FF_CondensateDivider")));
	DividerBox->SetHeightOverride(1.0f);
	if (UVerticalBoxSlot* DivSlot = VBox->AddChildToVerticalBox(DividerBox))
	{
		DivSlot->SetSize(AutoSize);
		DivSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 10.0f));
		DivSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	UBorder* DividerLine = NewObject<UBorder>(DividerBox, FName(TEXT("FF_CondensateDividerLine")));
	DividerLine->SetBrush(FSlateRoundedBoxBrush(SrgbColor(0xB5, 0x89, 0x38, 120), 0.0f));
	DividerBox->SetContent(DividerLine);

	// ------------------------------------------------------------------------
	// Row 2: Full-Width Progress Bar + Centered "24.2 / 50.0 m3 (48%)" Overlay
	// ------------------------------------------------------------------------
	USizeBox* BarBox = NewObject<USizeBox>(VBox, FName(TEXT("FF_CondensateBarBox")));
	BarBox->SetHeightOverride(24.0f);
	BarBox->SetClipping(EWidgetClipping::ClipToBounds);
	if (UVerticalBoxSlot* BarBoxSlot = VBox->AddChildToVerticalBox(BarBox))
	{
		BarBoxSlot->SetSize(AutoSize);
		BarBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 10.0f));
		BarBoxSlot->SetHorizontalAlignment(HAlign_Fill);
	}

	UOverlay* BarOverlay = NewObject<UOverlay>(BarBox, FName(TEXT("FF_CondensateBarOverlay")));
	BarOverlay->SetClipping(EWidgetClipping::ClipToBounds);
	BarBox->SetContent(BarOverlay);

	UProgressBar* FillBar = NewObject<UProgressBar>(BarOverlay, FName(TEXT("FF_CondensateFillBar")));
	{
		FProgressBarStyle BarStyle = FillBar->GetWidgetStyle();
		BarStyle.BackgroundImage = FSlateRoundedBoxBrush(
			SrgbColor(0x10, 0x14, 0x19, 255),
			3.0f,
			SrgbColor(0x6E, 0x54, 0x2B, 210),
			1.0f);
		BarStyle.FillImage = FSlateRoundedBoxBrush(FLinearColor::White, 2.5f);
		FillBar->SetWidgetStyle(BarStyle);
	}
	FillBar->SetPercent(0.0f);
	FillBar->SetFillColorAndOpacity(SrgbColor(0x3C, 0xC4, 0xDF, 255));
	if (UOverlaySlot* BarSlot = BarOverlay->AddChildToOverlay(FillBar))
	{
		BarSlot->SetHorizontalAlignment(HAlign_Fill);
		BarSlot->SetVerticalAlignment(VAlign_Fill);
	}

	// Vertical stall-threshold tick marker (48 m3 / 50 m3 or 96 m3 / 100 m3 = 96%)
	USizeBox* StallMarkerBox = NewObject<USizeBox>(BarOverlay, FName(TEXT("FF_CondensateStallMarker")));
	StallMarkerBox->SetWidthOverride(2.0f);
	UBorder* StallMarkerLine = NewObject<UBorder>(StallMarkerBox, FName(TEXT("FF_CondensateStallMarkerLine")));
	StallMarkerLine->SetBrush(FSlateRoundedBoxBrush(SrgbColor(0xFF, 0xD1, 0x66, 240), 0.0f));
	StallMarkerBox->SetContent(StallMarkerLine);
	if (UOverlaySlot* MarkerSlot = BarOverlay->AddChildToOverlay(StallMarkerBox))
	{
		MarkerSlot->SetHorizontalAlignment(HAlign_Left);
		MarkerSlot->SetVerticalAlignment(VAlign_Fill);
		MarkerSlot->SetPadding(FMargin(0.96f * kCardInnerWidth - 1.0f, 1.0f, 0.0f, 1.0f));
	}

	UTextBlock* VolumeText = NewObject<UTextBlock>(BarOverlay, FName(TEXT("FF_CondensateVolumeText")));
	VolumeText->SetFont(ResolveBaseFont(Widget, 9.5f));
	VolumeText->SetColorAndOpacity(FSlateColor(FLinearColor::White));
	VolumeText->SetShadowOffset(FVector2D(1.0f, 1.0f));
	VolumeText->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.90f));
	VolumeText->SetClipping(EWidgetClipping::ClipToBounds);
	if (UOverlaySlot* VolSlot = BarOverlay->AddChildToOverlay(VolumeText))
	{
		VolSlot->SetHorizontalAlignment(HAlign_Center);
		VolSlot->SetVerticalAlignment(VAlign_Center);
	}

	// ------------------------------------------------------------------------
	// Row 3: Single Output Rate Line ("OUTPUT" [Auto] ... "192.0 / 192.0 m3/min" [Fill])
	// ------------------------------------------------------------------------
	UHorizontalBox* RateRow = NewObject<UHorizontalBox>(VBox, FName(TEXT("FF_CondensateRateRow")));
	RateRow->SetClipping(EWidgetClipping::ClipToBounds);
	if (UVerticalBoxSlot* RateSlot = VBox->AddChildToVerticalBox(RateRow))
	{
		RateSlot->SetSize(AutoSize);
		RateSlot->SetPadding(FMargin(0.0f, 2.0f, 0.0f, 4.0f));
		RateSlot->SetHorizontalAlignment(HAlign_Fill);
	}

	UTextBlock* RateLabel = NewObject<UTextBlock>(RateRow, FName(TEXT("FF_CondensateRateLabel")));
	RateLabel->SetText(NSLOCTEXT("FantisFactory", "CondensateCard_OutputLabel", "OUTPUT"));
	RateLabel->SetFont(ResolveBaseFont(Widget, 8.5f));
	RateLabel->SetColorAndOpacity(FSlateColor(SrgbColor(0xC2, 0xAE, 0x8E, 255)));
	if (UHorizontalBoxSlot* LabelSlot = RateRow->AddChildToHorizontalBox(RateLabel))
	{
		LabelSlot->SetSize(AutoSize);
		LabelSlot->SetPadding(FMargin(0.0f, 0.0f, 6.0f, 0.0f));
		LabelSlot->SetHorizontalAlignment(HAlign_Left);
		LabelSlot->SetVerticalAlignment(VAlign_Center);
	}

	UTextBlock* FlowText = NewObject<UTextBlock>(RateRow, FName(TEXT("FF_CondensateFlowText")));
	FlowText->SetFont(ResolveBaseFont(Widget, 9.5f));
	FlowText->SetColorAndOpacity(FSlateColor(SrgbColor(0xDC, 0xF4, 0xFA, 255)));
	FlowText->SetClipping(EWidgetClipping::ClipToBounds);
	if (UHorizontalBoxSlot* FlowSlot = RateRow->AddChildToHorizontalBox(FlowText))
	{
		FlowSlot->SetSize(FillSize);
		FlowSlot->SetHorizontalAlignment(HAlign_Right);
		FlowSlot->SetVerticalAlignment(VAlign_Center);
	}

	// ------------------------------------------------------------------------
	// Row 4: Conditional Warning / Mk.2 Cap Note (Collapsed unless relevant)
	// ------------------------------------------------------------------------
	UTextBlock* NoteText = NewObject<UTextBlock>(VBox, FName(TEXT("FF_CondensateNoteText")));
	NoteText->SetFont(ResolveBaseFont(Widget, 8.5f));
	NoteText->SetAutoWrapText(true);
	NoteText->SetClipping(EWidgetClipping::ClipToBounds);
	NoteText->SetVisibility(ESlateVisibility::Collapsed);
	if (UVerticalBoxSlot* NoteSlot = VBox->AddChildToVerticalBox(NoteText))
	{
		NoteSlot->SetSize(FillSize);
		NoteSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));
		NoteSlot->SetHorizontalAlignment(HAlign_Fill);
		NoteSlot->SetVerticalAlignment(VAlign_Bottom);
	}

	if (UCanvasPanelSlot* CanvasSlot = HostCanvas->AddChildToCanvas(CardRoot))
	{
		ApplyCanvasDockLayout(CanvasSlot, DockY);
	}

	State.CardRoot = CardRoot;
	State.CardBorder = CardBorder;
	State.StatusBadgeBorder = StatusBadge;
	State.FillBar = FillBar;
	State.StallMarkerBox = StallMarkerBox;
	State.VolumeText = VolumeText;
	State.FlowText = FlowText;
	State.StatusText = StatusText;
	State.NoteText = NoteText;
	State.LastVisualState = ECondensateUIState::Unknown;
	State.LastNoteMode = ECondensateNoteMode::None;
	State.bHasThemeSynced = false;
	State.LastFillPermille = INDEX_NONE;
	State.LastFlowTenths = INDEX_NONE;
	State.LastMaxFlowTenths = INDEX_NONE;
	State.LastCapacityTenths = INDEX_NONE;
	State.LastThresholdPermille = INDEX_NONE;

	if (!State.bLoggedInjection)
	{
		State.bLoggedInjection = true;
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisCondensingTurbineUIPatcher: Docked Warm Condensate card into %s -> %s at (%.0f, %.0f) %.0fx%.0f."),
			*Widget->GetName(),
			*HostCanvas->GetName(),
			kCardPosX,
			DockY,
			kCardWidth,
			kCardHeight);
	}
	return true;
}

void SyncCondensingGeneratorWidget(UFGInteractWidget* Widget, FTrackedCondensingGeneratorUI& State)
{
	if (!IsTargetGeneratorWidget(Widget))
	{
		return;
	}

	AFFBuildableCondensingSteamTurbine* Turbine = Cast<AFFBuildableCondensingSteamTurbine>(Widget->mInteractObject.Get());
	if (!IsValid(Turbine))
	{
		// Widget_Generator is cached and reused across open-loop generators: collapse our card cleanly.
		if (!State.CardRoot.IsValid())
		{
			if (UCanvasPanel* HostCanvas = FindGeneratorCanvas(Widget))
			{
				if (USizeBox* Existing = FindExistingCardInPanel(HostCanvas))
				{
					RecoverCardSubwidgets(Existing, State);
				}
			}
		}
		if (USizeBox* CardRoot = State.CardRoot.Get())
		{
			if (CardRoot->GetVisibility() != ESlateVisibility::Collapsed)
			{
				CardRoot->SetVisibility(ESlateVisibility::Collapsed);
			}
		}
		State.LastTurbine.Reset();
		return;
	}

	if (!EnsureCondensateCardConstructed(Widget, State))
	{
		return;
	}

	if (USizeBox* CardRoot = State.CardRoot.Get())
	{
		if (CardRoot->GetVisibility() != ESlateVisibility::SelfHitTestInvisible)
		{
			CardRoot->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		}
	}

	const bool bTurbineChanged = (State.LastTurbine.Get() != Turbine);
	State.LastTurbine = Turbine;

	const bool bSteampunkTheme = FFantisUIThemePatcher::IsSteampunkUIEnabled();
	const bool bThemeChanged = (!State.bHasThemeSynced || bSteampunkTheme != State.bLastSteampunkTheme);
	State.bLastSteampunkTheme = bSteampunkTheme;
	State.bHasThemeSynced = true;

	const float StoredM3 = Turbine->GetCondensateStoredM3();
	const float CapacityM3 = FMath::Max(Turbine->GetCondensateCapacityM3(), 1.0f);
	const float StallThresholdM3 = Turbine->GetCondensateStallThresholdM3();
	const float RawFlowM3 = Turbine->GetCondensateFlowM3PerMin();
	const float MaxFlowM3 = Turbine->GetCondensateMaxFlowM3PerMin();
	const bool bPaused = Turbine->IsProductionPaused();
	const bool bBackpressured = Turbine->IsCondensateBackpressured();
	const bool bProducing = Turbine->IsProducing();

	// Drive displayed rate strictly from live burn state so stall/idle drops cleanly to 0.0 m3/min.
	const float FlowM3 = (!bPaused && !bBackpressured && bProducing) ? RawFlowM3 : 0.0f;

	const float FillRatio = FMath::Clamp(StoredM3 / CapacityM3, 0.0f, 1.0f);
	const float ThresholdRatio = FMath::Clamp(StallThresholdM3 / CapacityM3, 0.05f, 0.98f);
	const int32 FillPermille = FMath::RoundToInt(FillRatio * 1000.0f);
	const int32 ThresholdPermille = FMath::RoundToInt(ThresholdRatio * 1000.0f);
	const int32 FlowTenths = FMath::RoundToInt(FlowM3 * 10.0f);
	const int32 MaxFlowTenths = FMath::RoundToInt(MaxFlowM3 * 10.0f);
	const int32 CapacityTenths = FMath::RoundToInt(CapacityM3 * 10.0f);

	ECondensateUIState VisualState = ECondensateUIState::Idle;
	if (bPaused)
	{
		VisualState = ECondensateUIState::Standby;
	}
	else if (bBackpressured)
	{
		VisualState = ECondensateUIState::Backpressured;
	}
	else if (!bProducing && FlowM3 <= 0.1f)
	{
		VisualState = ECondensateUIState::Idle;
	}
	else if (FillRatio >= 0.80f)
	{
		VisualState = ECondensateUIState::HighFill;
	}
	else
	{
		VisualState = ECondensateUIState::Flowing;
	}

	ECondensateNoteMode NoteMode = ECondensateNoteMode::None;
	if (bBackpressured)
	{
		NoteMode = ECondensateNoteMode::Backpressured;
	}
	else if (MaxFlowM3 > 600.05f)
	{
		NoteMode = ECondensateNoteMode::Mk2Cap;
	}
	else if (FillRatio >= 0.80f)
	{
		NoteMode = ECondensateNoteMode::ThresholdHint;
	}

	if (bTurbineChanged || ThresholdPermille != State.LastThresholdPermille)
	{
		State.LastThresholdPermille = ThresholdPermille;
		if (USizeBox* MarkerBox = State.StallMarkerBox.Get())
		{
			if (UOverlaySlot* MarkerSlot = Cast<UOverlaySlot>(MarkerBox->Slot))
			{
				const float MarkerLeft = FMath::Clamp(ThresholdRatio * kCardInnerWidth - 1.0f, 4.0f, kCardInnerWidth - 4.0f);
				MarkerSlot->SetPadding(FMargin(MarkerLeft, 1.0f, 0.0f, 1.0f));
			}
		}
	}

	if (bTurbineChanged || FillPermille != State.LastFillPermille || CapacityTenths != State.LastCapacityTenths)
	{
		State.LastFillPermille = FillPermille;
		State.LastCapacityTenths = CapacityTenths;
		if (UProgressBar* Bar = State.FillBar.Get())
		{
			Bar->SetPercent(FillRatio);
		}
		if (UTextBlock* VolTxt = State.VolumeText.Get())
		{
			const int32 Pct = FMath::RoundToInt(FillRatio * 100.0f);
			VolTxt->SetText(FText::FromString(
				FString::Printf(TEXT("%.1f / %.1f m\u00B3  (%d%%)"), StoredM3, CapacityM3, Pct)));
		}
	}

	const bool bRateChanged = bTurbineChanged || FlowTenths != State.LastFlowTenths || MaxFlowTenths != State.LastMaxFlowTenths;
	if (bRateChanged)
	{
		State.LastFlowTenths = FlowTenths;
		State.LastMaxFlowTenths = MaxFlowTenths;
		if (UTextBlock* FlowTxt = State.FlowText.Get())
		{
			FlowTxt->SetText(FText::FromString(
				FString::Printf(TEXT("%.1f / %.1f m\u00B3/min"), FlowM3, MaxFlowM3)));
		}
	}

	if (bTurbineChanged || bThemeChanged || VisualState != State.LastVisualState || NoteMode != State.LastNoteMode)
	{
		State.LastVisualState = VisualState;
		State.LastNoteMode = NoteMode;

		const FLinearColor CardBg = bSteampunkTheme
			? SrgbColor(0x21, 0x14, 0x0E, 250)  // Deep mahogany-walnut matching Fantasy UI
			: SrgbColor(0x18, 0x1C, 0x22, 250); // Opaque dark slate matching Vanilla UI

		FLinearColor CardOutline = bSteampunkTheme
			? SrgbColor(0xC8, 0x9B, 0x42, 255)
			: SrgbColor(0xB5, 0x89, 0x38, 255);
		FLinearColor BarColor = SrgbColor(0x3C, 0xC4, 0xDF, 255);
		FLinearColor BadgeBg = SrgbColor(0x12, 0x2B, 0x28, 240);
		FLinearColor BadgeOutline = SrgbColor(0x45, 0xC8, 0xA8, 235);
		FLinearColor StatusColor = SrgbColor(0x6C, 0xF0, 0xCE, 255);
		FText StatusLabel = NSLOCTEXT("FantisFactory", "CondensateStatus_FlowingShort", "FLOWING");

		switch (VisualState)
		{
		case ECondensateUIState::Backpressured:
			CardOutline = SrgbColor(0xDF, 0x3A, 0x2B, 255);
			BarColor = SrgbColor(0xE8, 0x42, 0x32, 255);
			BadgeBg = SrgbColor(0x3B, 0x14, 0x12, 245);
			BadgeOutline = SrgbColor(0xE8, 0x4A, 0x3C, 255);
			StatusColor = SrgbColor(0xFF, 0x7A, 0x6C, 255);
			StatusLabel = NSLOCTEXT("FantisFactory", "CondensateStatus_StalledShort", "STALLED");
			break;
		case ECondensateUIState::HighFill:
			CardOutline = SrgbColor(0xE6, 0xA2, 0x2A, 255);
			BarColor = SrgbColor(0xF2, 0xAD, 0x2E, 255);
			BadgeBg = SrgbColor(0x38, 0x28, 0x0E, 240);
			BadgeOutline = SrgbColor(0xEA, 0xA8, 0x32, 245);
			StatusColor = SrgbColor(0xFF, 0xCE, 0x68, 255);
			StatusLabel = NSLOCTEXT("FantisFactory", "CondensateStatus_HighShort", "HIGH");
			break;
		case ECondensateUIState::Standby:
			BarColor = SrgbColor(0x68, 0x74, 0x80, 255);
			BadgeBg = SrgbColor(0x24, 0x26, 0x2A, 235);
			BadgeOutline = SrgbColor(0x6E, 0x76, 0x80, 220);
			StatusColor = SrgbColor(0xB8, 0xC0, 0xC8, 255);
			StatusLabel = NSLOCTEXT("FantisFactory", "CondensateStatus_StandbyShort", "STANDBY");
			break;
		case ECondensateUIState::Idle:
			BarColor = SrgbColor(0x52, 0x88, 0x9C, 255);
			BadgeBg = SrgbColor(0x2C, 0x24, 0x14, 235);
			BadgeOutline = SrgbColor(0xB5, 0x92, 0x46, 220);
			StatusColor = SrgbColor(0xE6, 0xCE, 0x8A, 255);
			StatusLabel = NSLOCTEXT("FantisFactory", "CondensateStatus_IdleShort", "IDLE");
			break;
		case ECondensateUIState::Flowing:
		default:
			break;
		}

		if (UBorder* Border = State.CardBorder.Get())
		{
			Border->SetBrush(FSlateRoundedBoxBrush(CardBg, 6.0f, CardOutline, 1.75f));
		}
		if (UBorder* Badge = State.StatusBadgeBorder.Get())
		{
			Badge->SetBrush(FSlateRoundedBoxBrush(BadgeBg, 3.0f, BadgeOutline, 1.0f));
		}
		if (UProgressBar* Bar = State.FillBar.Get())
		{
			Bar->SetFillColorAndOpacity(BarColor);
		}
		if (UTextBlock* StatTxt = State.StatusText.Get())
		{
			StatTxt->SetText(StatusLabel);
			StatTxt->SetColorAndOpacity(FSlateColor(StatusColor));
		}
		if (UTextBlock* NoteTxt = State.NoteText.Get())
		{
			if (NoteMode == ECondensateNoteMode::Backpressured)
			{
				NoteTxt->SetText(FText::FromString(
					FString::Printf(TEXT("Backpressure stall (>= %.0f m\u00B3): drain condensate pipe."), StallThresholdM3)));
				NoteTxt->SetColorAndOpacity(FSlateColor(SrgbColor(0xFF, 0x76, 0x66, 255)));
				NoteTxt->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
			}
			else if (NoteMode == ECondensateNoteMode::Mk2Cap)
			{
				NoteTxt->SetText(NSLOCTEXT(
					"FantisFactory",
					"CondensateNote_Mk2Cap",
					"Mk.2 pipe cap: 600 m\u00B3/min."));
				NoteTxt->SetColorAndOpacity(FSlateColor(SrgbColor(0xF5, 0xBD, 0x47, 255)));
				NoteTxt->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
			}
			else if (NoteMode == ECondensateNoteMode::ThresholdHint)
			{
				NoteTxt->SetText(FText::FromString(
					FString::Printf(TEXT("Stall threshold: %.0f m\u00B3"), StallThresholdM3)));
				NoteTxt->SetColorAndOpacity(FSlateColor(SrgbColor(0xF2, 0xC6, 0x6D, 255)));
				NoteTxt->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
			}
			else
			{
				NoteTxt->SetVisibility(ESlateVisibility::Collapsed);
			}
		}
	}
}

bool IsTargetManufacturingWidget(const UFGInteractWidget* Widget)
{
	if (!IsValid(Widget) || Widget->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
	{
		return false;
	}
	const UClass* Cls = Widget->GetClass();
	if (!Cls)
	{
		return false;
	}
	const FString Name = Cls->GetName();
	return Name.Contains(TEXT("Widget_Manufacturing"))
		&& !Name.Contains(TEXT("Widget_ManufacturingButton"))
		&& !Name.Contains(TEXT("Widget_Manufacturing_Warning"));
}

UCanvasPanel* FindManufacturingCanvas(UFGInteractWidget* Widget)
{
	if (!IsValid(Widget) || !IsValid(Widget->WidgetTree))
	{
		return nullptr;
	}
	if (UCanvasPanel* MainCanvas = Cast<UCanvasPanel>(Widget->WidgetTree->FindWidget(TEXT("CanvasPanel_0"))))
	{
		return MainCanvas;
	}
	if (UWidget* ProdDisplay = Widget->WidgetTree->FindWidget(TEXT("BPW_ProductionDisplay")))
	{
		if (UCanvasPanel* ParentCanvas = Cast<UCanvasPanel>(ProdDisplay->GetParent()))
		{
			return ParentCanvas;
		}
	}
	if (UWidget* InputOv = Widget->WidgetTree->FindWidget(TEXT("InputOverlay")))
	{
		if (UCanvasPanel* ParentCanvas = Cast<UCanvasPanel>(InputOv->GetParent()))
		{
			return ParentCanvas;
		}
	}
	return nullptr;
}

USizeBox* FindExistingCoolingBannerInPanel(UPanelWidget* Panel)
{
	if (!IsValid(Panel))
	{
		return nullptr;
	}
	const int32 NumChildren = Panel->GetChildrenCount();
	for (int32 Idx = 0; Idx < NumChildren; ++Idx)
	{
		if (USizeBox* Box = Cast<USizeBox>(Panel->GetChildAt(Idx)))
		{
			if (Box->GetFName() == kCoolingBannerName)
			{
				return Box;
			}
		}
	}
	return nullptr;
}

void ApplyCoolingBannerCanvasLayout(UCanvasPanelSlot* CanvasSlot)
{
	if (!IsValid(CanvasSlot))
	{
		return;
	}
	CanvasSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
	CanvasSlot->SetAlignment(FVector2D(0.0f, 0.0f));
	CanvasSlot->SetPosition(FVector2D(kCoolingBannerPosX, kCoolingBannerPosY));
	CanvasSlot->SetSize(FVector2D(kCoolingBannerWidth, kCoolingBannerHeight));
	CanvasSlot->SetAutoSize(false);
	CanvasSlot->SetZOrder(kCoolingBannerZOrder);
}

void RecoverCoolingBannerSubwidgets(USizeBox* BannerRoot, FTrackedCoolingTowerUI& State)
{
	State.BannerRoot = BannerRoot;
	if (!IsValid(BannerRoot))
	{
		return;
	}
	UBorder* Card = Cast<UBorder>(BannerRoot->GetContent());
	State.CardBorder = Card;
	if (!IsValid(Card))
	{
		return;
	}
	UVerticalBox* VBox = Cast<UVerticalBox>(Card->GetContent());
	if (!IsValid(VBox))
	{
		return;
	}
	const int32 Count = VBox->GetChildrenCount();
	for (int32 Idx = 0; Idx < Count; ++Idx)
	{
		if (UTextBlock* Txt = Cast<UTextBlock>(VBox->GetChildAt(Idx)))
		{
			if (Txt->GetFName() == FName(TEXT("FF_CoolingTowerPowerText")))
			{
				State.MessageText = Txt;
				break;
			}
		}
	}
}

bool EnsureCoolingTowerNoPowerBanner(UFGInteractWidget* Widget, FTrackedCoolingTowerUI& State)
{
	UCanvasPanel* Canvas = FindManufacturingCanvas(Widget);
	if (!IsValid(Canvas))
	{
		return false;
	}

	if (State.BannerRoot.IsValid())
	{
		if (UCanvasPanelSlot* ExistingSlot = Cast<UCanvasPanelSlot>(State.BannerRoot->Slot))
		{
			ApplyCoolingBannerCanvasLayout(ExistingSlot);
		}
		return true;
	}

	if (USizeBox* Existing = FindExistingCoolingBannerInPanel(Canvas))
	{
		if (UCanvasPanelSlot* ExistingSlot = Cast<UCanvasPanelSlot>(Existing->Slot))
		{
			ApplyCoolingBannerCanvasLayout(ExistingSlot);
		}
		RecoverCoolingBannerSubwidgets(Existing, State);
		return State.BannerRoot.IsValid();
	}

	USizeBox* BannerRoot = NewObject<USizeBox>(Canvas, kCoolingBannerName);
	BannerRoot->SetWidthOverride(kCoolingBannerWidth);
	BannerRoot->SetHeightOverride(kCoolingBannerHeight);
	BannerRoot->SetClipping(EWidgetClipping::ClipToBounds);
	BannerRoot->SetVisibility(ESlateVisibility::HitTestInvisible);

	UCanvasPanelSlot* CanvasSlot = Canvas->AddChildToCanvas(BannerRoot);
	if (!IsValid(CanvasSlot))
	{
		return false;
	}
	ApplyCoolingBannerCanvasLayout(CanvasSlot);

	UBorder* CardBorder = NewObject<UBorder>(BannerRoot, FName(TEXT("FF_CoolingTowerPowerCard")));
	CardBorder->SetPadding(FMargin(8.0f, 6.0f, 8.0f, 6.0f));
	CardBorder->SetHorizontalAlignment(HAlign_Fill);
	CardBorder->SetVerticalAlignment(VAlign_Fill);
	CardBorder->SetClipping(EWidgetClipping::ClipToBounds);
	CardBorder->SetBrush(FSlateRoundedBoxBrush(
		SrgbColor(0x3B, 0x0E, 0x0E, 250),
		6.0f,
		SrgbColor(0xFF, 0x52, 0x33, 255),
		2.25f));
	BannerRoot->SetContent(CardBorder);

	UVerticalBox* VBox = NewObject<UVerticalBox>(CardBorder, FName(TEXT("FF_CoolingTowerPowerVBox")));
	CardBorder->SetContent(VBox);

	const FSlateChildSize AutoSize(ESlateSizeRule::Automatic);
	const FSlateChildSize FillSize(ESlateSizeRule::Fill);

	USizeBox* TopStripeBox = NewObject<USizeBox>(VBox, FName(TEXT("FF_CoolingTowerPowerStripeTop")));
	TopStripeBox->SetHeightOverride(3.0f);
	if (UVerticalBoxSlot* TopStripeSlot = VBox->AddChildToVerticalBox(TopStripeBox))
	{
		TopStripeSlot->SetSize(AutoSize);
		TopStripeSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 5.0f));
		TopStripeSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	UBorder* TopStripeFill = NewObject<UBorder>(TopStripeBox, FName(TEXT("FF_CoolingTowerPowerStripeTopFill")));
	TopStripeFill->SetBrush(FSlateRoundedBoxBrush(SrgbColor(0xFF, 0xB8, 0x2E, 255), 1.5f));
	TopStripeBox->SetContent(TopStripeFill);

	UTextBlock* MsgText = NewObject<UTextBlock>(VBox, FName(TEXT("FF_CoolingTowerPowerText")));
	MsgText->SetText(FText::FromString(FString::Printf(
		TEXT("NO POWER \u2014 CONNECT TO GRID (%d MW)"),
		FMath::RoundToInt(FantisFactoryCore::kCoolingTowerPowerMW))));
	MsgText->SetFont(ResolveBaseFont(Widget, 10.0f));
	MsgText->SetColorAndOpacity(FSlateColor(SrgbColor(0xFF, 0xDF, 0x85, 255)));
	MsgText->SetAutoWrapText(true);
	MsgText->SetJustification(ETextJustify::Center);
	MsgText->SetShadowOffset(FVector2D(1.0f, 1.0f));
	MsgText->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.90f));
	MsgText->SetClipping(EWidgetClipping::ClipToBounds);
	if (UVerticalBoxSlot* MsgSlot = VBox->AddChildToVerticalBox(MsgText))
	{
		MsgSlot->SetSize(FillSize);
		MsgSlot->SetHorizontalAlignment(HAlign_Fill);
		MsgSlot->SetVerticalAlignment(VAlign_Center);
	}

	USizeBox* BotStripeBox = NewObject<USizeBox>(VBox, FName(TEXT("FF_CoolingTowerPowerStripeBot")));
	BotStripeBox->SetHeightOverride(3.0f);
	if (UVerticalBoxSlot* BotStripeSlot = VBox->AddChildToVerticalBox(BotStripeBox))
	{
		BotStripeSlot->SetSize(AutoSize);
		BotStripeSlot->SetPadding(FMargin(0.0f, 5.0f, 0.0f, 0.0f));
		BotStripeSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	UBorder* BotStripeFill = NewObject<UBorder>(BotStripeBox, FName(TEXT("FF_CoolingTowerPowerStripeBotFill")));
	BotStripeFill->SetBrush(FSlateRoundedBoxBrush(SrgbColor(0xFF, 0x52, 0x33, 255), 1.5f));
	BotStripeBox->SetContent(BotStripeFill);

	State.BannerRoot = BannerRoot;
	State.CardBorder = CardBorder;
	State.MessageText = MsgText;

	if (!State.bLoggedInjection)
	{
		State.bLoggedInjection = true;
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisCondensingTurbineUIPatcher: Injected FF_CoolingTowerPowerAlert into %s (%s) at (%.0f, %.0f) %.0fx%.0f."),
			*Widget->GetName(),
			*Canvas->GetName(),
			kCoolingBannerPosX,
			kCoolingBannerPosY,
			kCoolingBannerWidth,
			kCoolingBannerHeight);
	}
	return true;
}

void SyncCoolingTowerManufacturingWidget(UFGInteractWidget* Widget, FTrackedCoolingTowerUI& State)
{
	if (!IsValid(Widget))
	{
		return;
	}

	AFFBuildableCoolingTower* Tower = Cast<AFFBuildableCoolingTower>(Widget->mInteractObject.Get());
	const bool bIsTower = IsValid(Tower);
	const bool bIsPowered = bIsTower && Tower->IsCoolingTowerPowered();
	const bool bShowBanner = FantisFactoryCore::ShouldShowCoolingTowerNoPowerBanner(bIsTower, bIsPowered);

	if (!bIsTower)
	{
		State.LastTower.Reset();
		USizeBox* Existing = State.BannerRoot.IsValid()
			? State.BannerRoot.Get()
			: FindExistingCoolingBannerInPanel(FindManufacturingCanvas(Widget));
		if (IsValid(Existing))
		{
			Existing->SetVisibility(ESlateVisibility::Collapsed);
		}
		return;
	}

	State.LastTower = Tower;
	if (!bShowBanner)
	{
		USizeBox* Existing = State.BannerRoot.IsValid()
			? State.BannerRoot.Get()
			: FindExistingCoolingBannerInPanel(FindManufacturingCanvas(Widget));
		if (IsValid(Existing))
		{
			Existing->SetVisibility(ESlateVisibility::Collapsed);
		}
		return;
	}

	if (!EnsureCoolingTowerNoPowerBanner(Widget, State) || !State.BannerRoot.IsValid())
	{
		return;
	}
	State.BannerRoot->SetVisibility(ESlateVisibility::HitTestInvisible);
}

bool IsGeneratorWidgetMountedAndVisible(const UUserWidget* Widget)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	const ESlateVisibility Vis = Widget->GetVisibility();
	if (Vis == ESlateVisibility::Collapsed || Vis == ESlateVisibility::Hidden)
	{
		return false;
	}
	if (Widget->IsInViewport() || Widget->GetParent() != nullptr)
	{
		return true;
	}
	const TSharedPtr<SWidget> Cached = Widget->GetCachedWidget();
	return Cached.IsValid() && Cached->GetParentWidget().IsValid();
}

bool OnCondensingUISyncTick(float /*DeltaTime*/)
{
	if (!IsInGameThread() || IsEngineExitRequested())
	{
		GCondensingSyncTickerHandle.Reset();
		return false;
	}

	for (auto It = GActiveGeneratorWidgets.CreateIterator(); It; ++It)
	{
		UFGInteractWidget* Widget = It.Key().Get();
		FTrackedCondensingGeneratorUI& State = It.Value();
		if (!IsGeneratorWidgetMountedAndVisible(Widget))
		{
			++State.DetachedTicks;
			if (!IsValid(Widget) || State.DetachedTicks >= kCondensateMaxDetachedTicksBeforePrune)
			{
				It.RemoveCurrent();
			}
			continue;
		}
		State.DetachedTicks = 0;
		SyncCondensingGeneratorWidget(Widget, State);
	}

	for (auto It = GActiveManufacturingWidgets.CreateIterator(); It; ++It)
	{
		UFGInteractWidget* Widget = It.Key().Get();
		FTrackedCoolingTowerUI& State = It.Value();
		if (!IsGeneratorWidgetMountedAndVisible(Widget))
		{
			++State.DetachedTicks;
			if (!IsValid(Widget) || State.DetachedTicks >= kCondensateMaxDetachedTicksBeforePrune)
			{
				It.RemoveCurrent();
			}
			continue;
		}
		State.DetachedTicks = 0;
		SyncCoolingTowerManufacturingWidget(Widget, State);
	}

	if (GActiveGeneratorWidgets.IsEmpty() && GActiveManufacturingWidgets.IsEmpty())
	{
		GCondensingSyncTickerHandle.Reset();
		return false;
	}
	return true;
}

void EnsureCondensingTickerRunning()
{
	if (!GCondensingSyncTickerHandle.IsValid()
		&& (!GActiveGeneratorWidgets.IsEmpty() || !GActiveManufacturingWidgets.IsEmpty()))
	{
		GCondensingSyncTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateStatic(&OnCondensingUISyncTick),
			0.10f);
	}
}

void TrackGeneratorInteractWidget(UFGInteractWidget* Widget)
{
	if (!IsTargetGeneratorWidget(Widget))
	{
		return;
	}
	FTrackedCondensingGeneratorUI& State = GActiveGeneratorWidgets.FindOrAdd(Widget);
	State.DetachedTicks = 0;
	SyncCondensingGeneratorWidget(Widget, State);
	if (State.LastTurbine.IsValid())
	{
		EnsureCondensingTickerRunning();
	}
}

void TrackCoolingTowerManufacturingWidget(UFGInteractWidget* Widget)
{
	if (!IsTargetManufacturingWidget(Widget))
	{
		return;
	}
	FTrackedCoolingTowerUI& State = GActiveManufacturingWidgets.FindOrAdd(Widget);
	State.DetachedTicks = 0;
	SyncCoolingTowerManufacturingWidget(Widget, State);
	if (State.LastTower.IsValid())
	{
		EnsureCondensingTickerRunning();
	}
	else
	{
		GActiveManufacturingWidgets.Remove(Widget);
	}
}

void TrackSteamExpansionInteractWidget(UFGInteractWidget* Widget)
{
	TrackGeneratorInteractWidget(Widget);
	TrackCoolingTowerManufacturingWidget(Widget);
}

void OnCondensingUIWorldCleanup(UWorld* /*World*/, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	GActiveGeneratorWidgets.Empty();
	GActiveManufacturingWidgets.Empty();
	if (GCondensingSyncTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GCondensingSyncTickerHandle);
		GCondensingSyncTickerHandle.Reset();
	}
}
} // namespace FantisCondensingUIPatcherInternal
using namespace FantisCondensingUIPatcherInternal;
#endif // !UE_SERVER

void FFantisCondensingTurbineUIPatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GCondensingBaseConstructAfterHook.IsValid())
	{
		GCondensingBaseConstructAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGBaseWidget,
			NativeConstruct,
			[](UFGBaseWidget* Self)
			{
				if (UFGInteractWidget* InteractW = Cast<UFGInteractWidget>(Self))
				{
					TrackSteamExpansionInteractWidget(InteractW);
				}
			});
	}

	if (!GCondensingInteractInitAfterHook.IsValid())
	{
		GCondensingInteractInitAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGInteractWidget,
			Native_Init,
			[](UFGInteractWidget* Self)
			{
				TrackSteamExpansionInteractWidget(Self);
			});
	}

	if (!GCondensingRequestWidgetAfterHook.IsValid())
	{
		GCondensingRequestWidgetAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGGameUI,
			RequestWidget,
			[](UUserWidget* const& Result, UFGGameUI* /*Self*/, TSubclassOf<UUserWidget> /*WidgetClass*/)
			{
				if (UFGInteractWidget* InteractW = Cast<UFGInteractWidget>(Result))
				{
					TrackSteamExpansionInteractWidget(InteractW);
				}
			});
	}

	if (!GCondensingWorldCleanupHandle.IsValid())
	{
		GCondensingWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&OnCondensingUIWorldCleanup);
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisCondensingTurbineUIPatcher: Installed Widget_Generator Condensate gauge & Widget_Manufacturing Cooling Tower NO POWER hooks."));
#endif
}

void FFantisCondensingTurbineUIPatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GCondensingRequestWidgetAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGGameUI, RequestWidget, GCondensingRequestWidgetAfterHook);
		GCondensingRequestWidgetAfterHook.Reset();
	}
	if (GCondensingInteractInitAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGInteractWidget, Native_Init, GCondensingInteractInitAfterHook);
		GCondensingInteractInitAfterHook.Reset();
	}
	if (GCondensingBaseConstructAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGBaseWidget, NativeConstruct, GCondensingBaseConstructAfterHook);
		GCondensingBaseConstructAfterHook.Reset();
	}
	if (GCondensingWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GCondensingWorldCleanupHandle);
		GCondensingWorldCleanupHandle.Reset();
	}
	if (GCondensingSyncTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GCondensingSyncTickerHandle);
		GCondensingSyncTickerHandle.Reset();
	}
	GActiveGeneratorWidgets.Empty();
	GActiveManufacturingWidgets.Empty();
#endif
}
