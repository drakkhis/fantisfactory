#include "UI/FFDrawbridgeInteractWidget.h"

#include "Buildables/FFBuildableDrawbridge.h"
#include "Buildables/FFDrawbridgeRCO.h"
#include "CoreGlobals.h"
#include "Engine/World.h"
#include "FantisFactoryModule.h"
#include "FGPlayerController.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"
#include "UI/FantisUIThemeCore.h"
#include "WheeledVehicles/FGVehiclePathPreset.h"
#include "WheeledVehicles/FGVehiclePathSegment.h"
#include "WheeledVehicles/FGVehicleSubsystem.h"

#if !UE_SERVER
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#endif

#if !UE_SERVER
namespace
{
FLinearColor FromThemeHex(uint32 HexRGB, float Alpha = 1.0f)
{
	const FantisFactoryUI::FLinearRGBA C = FantisFactoryUI::HexToLinearRGBA(HexRGB, Alpha);
	return FLinearColor(C.R, C.G, C.B, C.A);
}

// FantisFactory Medieval Steampunk Mahogany / Walnut / Antique Brass / Burnished Gold palette
const FLinearColor CardBgColor = FromThemeHex(FantisFactoryUI::Palette::kDeepMahoganyHex, 0.96f);
const FLinearColor CardBorderColor = FromThemeHex(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.85f);
const FLinearColor PanelBgColor = FromThemeHex(FantisFactoryUI::Palette::kSmokedWalnutHex, 0.94f);
const FLinearColor PanelBorderColor = FromThemeHex(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.45f);
const FLinearColor DividerColor = FromThemeHex(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.55f);
const FLinearColor TitleGoldColor = FromThemeHex(FantisFactoryUI::Palette::kBurnishedGoldHex, 1.0f);
const FLinearColor ReverseBtnBg = FromThemeHex(FantisFactoryUI::Palette::kWarmBronzeSelHex, 0.98f);
const FLinearColor AutoAmberBg(0.82f, 0.46f, 0.08f, 0.96f);
const FLinearColor OpenEmeraldBg(0.12f, 0.56f, 0.28f, 0.96f);
const FLinearColor ClosedCrimsonBg(0.72f, 0.14f, 0.14f, 0.96f);
const FLinearColor InactiveBtnBg = FromThemeHex(FantisFactoryUI::Palette::kAgedOakHex, 0.92f);
const FLinearColor CloseBtnBg = FromThemeHex(FantisFactoryUI::Palette::kRightWalnutHex, 0.95f);
const FLinearColor PairedPillBg(0.10f, 0.24f, 0.30f, 0.95f);
const FLinearColor PairedPillText = FromThemeHex(FantisFactoryUI::Palette::kAetherCyanHex, 1.0f);
const FLinearColor PrimaryTextColor = FromThemeHex(FantisFactoryUI::Palette::kIvoryGoldHex, 1.0f);
const FLinearColor MutedTextColor = FromThemeHex(FantisFactoryUI::Palette::kMutedParchmentHex, 1.0f);

constexpr const TCHAR* kUniversalPathClassForVis =
	TEXT("/Game/FactoryGame/Buildable/Vehicle/VehiclePath/Build_VehiclePath_Universal.Build_VehiclePath_Universal_C");
} // namespace

struct UFFDrawbridgeInteractWidget::FSlateBrushes
{
	TSharedPtr<FSlateBrush> CardBrush;
	TSharedPtr<FSlateBrush> PanelBrush;
	TSharedPtr<FSlateBrush> PillBrush;
	TSharedPtr<FSlateBrush> DividerBrush;
	FButtonStyle TransparentButtonStyle;

	void Initialize()
	{
		CardBrush = MakeShared<FSlateRoundedBoxBrush>(
			FLinearColor::White, 6.0f, CardBorderColor, 1.5f);
		PanelBrush = MakeShared<FSlateRoundedBoxBrush>(
			FLinearColor::White, 4.0f, PanelBorderColor, 1.0f);
		PillBrush = MakeShared<FSlateRoundedBoxBrush>(FLinearColor::White, 4.0f);
		DividerBrush = MakeShared<FSlateColorBrush>(DividerColor);

		TransparentButtonStyle = FCoreStyle::Get().GetWidgetStyle<FButtonStyle>("NoBorder");
		TransparentButtonStyle.NormalPadding = FMargin(0.0f);
		TransparentButtonStyle.PressedPadding = FMargin(0.0f);
	}

	void Reset()
	{
		CardBrush.Reset();
		PanelBrush.Reset();
		PillBrush.Reset();
		DividerBrush.Reset();
	}
};
#endif // !UE_SERVER

UFFDrawbridgeInteractWidget::UFFDrawbridgeInteractWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	mUseKeyboard = true;
	mUseMouse = true;
	mCaptureInput = true;
	mMouseLockMode = EMouseLockMode::DoNotLock;
	mDisablePlayerActions = true;
	mDisableBuildGunActions = true;
	mDisablePlayerEquipmentManagement = true;
	mDisableVisualizationModeActions = true;
	mRestoreFocusWhenLost = false;
	mSupportsStacking = false;
	mSupportsCaching = false;
	mDesiredHorizontalAlignment = HAlign_Fill;
	mDesiredVerticalAlignment = VAlign_Fill;
	mDesiredAlignmentSize = FSlateChildSize(ESlateSizeRule::Fill);
}

void UFFDrawbridgeInteractWidget::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
#if !UE_SERVER
	TitleText.Reset();
	PairedBadgeBorder.Reset();
	for (int32 Idx = 0; Idx < 3; ++Idx)
	{
		ModeBtnBorders[Idx].Reset();
		ModeBtnTexts[Idx].Reset();
	}
	RoadFlowText.Reset();
	RoadSubText.Reset();
	if (Brushes.IsValid())
	{
		Brushes->Reset();
		Brushes.Reset();
	}
#endif
}

TSharedRef<SWidget> UFFDrawbridgeInteractWidget::RebuildWidget()
{
	TSharedRef<SWidget> BaseWidget = Super::RebuildWidget();
#if UE_SERVER
	return BaseWidget;
#else
	if (!Brushes.IsValid())
	{
		Brushes = MakeShared<FSlateBrushes>();
		Brushes->Initialize();
	}

	auto MakeModeButton = [&](uint8 ModeRaw, const FText& Label) -> TSharedRef<SWidget>
	{
		return SNew(SButton)
			.ButtonStyle(&Brushes->TransparentButtonStyle)
			.OnClicked(FOnClicked::CreateUObject(this, &UFFDrawbridgeInteractWidget::HandleSetModeClicked, ModeRaw))
			[
				SAssignNew(ModeBtnBorders[ModeRaw], SBorder)
				.BorderImage(Brushes->PillBrush.Get())
				.BorderBackgroundColor(InactiveBtnBg)
				.Padding(FMargin(12.0f, 8.0f))
				.HAlign(HAlign_Center)
				[
					SAssignNew(ModeBtnTexts[ModeRaw], STextBlock)
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 10))
					.ColorAndOpacity(PrimaryTextColor)
					.Text(Label)
				]
			];
	};

	// Transparent outer overlay anchored near bottom-center so the drawbridge and its glowing
	// Vehicle Path directional arrows stay unobstructed in the main viewport!
	return SNew(SOverlay)
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Bottom)
		.Padding(FMargin(0.0f, 0.0f, 0.0f, 84.0f))
		[
			SNew(SBox)
			.WidthOverride(470.0f)
			[
				SNew(SBorder)
				.BorderImage(Brushes->CardBrush.Get())
				.BorderBackgroundColor(CardBgColor)
				.Padding(FMargin(16.0f, 14.0f))
				[
					SNew(SVerticalBox)

					// --- Header Row ---
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.VAlign(VAlign_Center)
						[
							SAssignNew(TitleText, STextBlock)
							.Font(FCoreStyle::GetDefaultFontStyle("Bold", 13))
							.ColorAndOpacity(TitleGoldColor)
							.Text(NSLOCTEXT("FantisFactory", "DrawbridgePanelTitleDefault", "FORTRESS DRAWBRIDGE"))
						]
						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						.Padding(FMargin(8.0f, 0.0f))
						[
							SAssignNew(PairedBadgeBorder, SBorder)
							.BorderImage(Brushes->PillBrush.Get())
							.BorderBackgroundColor(PairedPillBg)
							.Padding(FMargin(8.0f, 3.0f))
							.Visibility(EVisibility::Collapsed)
							[
								SNew(STextBlock)
								.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
								.ColorAndOpacity(PairedPillText)
								.Text(NSLOCTEXT("FantisFactory", "DrawbridgePairedBadge", "32M PAIRED"))
							]
						]
						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						[
							SNew(SButton)
							.ButtonStyle(&Brushes->TransparentButtonStyle)
							.OnClicked(FOnClicked::CreateUObject(this, &UFFDrawbridgeInteractWidget::HandleCloseClicked))
							[
								SNew(SBorder)
								.BorderImage(Brushes->PillBrush.Get())
								.BorderBackgroundColor(CloseBtnBg)
								.Padding(FMargin(10.0f, 4.0f))
								[
									SNew(STextBlock)
									.Font(FCoreStyle::GetDefaultFontStyle("Bold", 10))
									.ColorAndOpacity(PrimaryTextColor)
									.Text(FText::FromString(TEXT("X")))
								]
							]
						]
					]

					// --- Divider ---
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 10.0f))
					[
						SNew(SBox)
						.HeightOverride(1.0f)
						[
							SNew(SBorder)
							.BorderImage(Brushes->DividerBrush.Get())
						]
					]

					// --- Section 1: Operating Mode ---
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
					[
						SNew(STextBlock)
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
						.ColorAndOpacity(MutedTextColor)
						.Text(NSLOCTEXT("FantisFactory", "DrawbridgeOperatingModeLabel", "OPERATING MODE"))
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
						[
							MakeModeButton(0, NSLOCTEXT("FantisFactory", "DrawbridgeBtnAuto", "AUTO"))
						]
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.Padding(FMargin(3.0f, 0.0f))
						[
							MakeModeButton(1, NSLOCTEXT("FantisFactory", "DrawbridgeBtnOpen", "ALWAYS OPEN"))
						]
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.Padding(FMargin(6.0f, 0.0f, 0.0f, 0.0f))
						[
							MakeModeButton(2, NSLOCTEXT("FantisFactory", "DrawbridgeBtnClosed", "ALWAYS CLOSED"))
						]
					]

					// --- Section 2: Built-in Vehicle Road Direction ---
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 14.0f, 0.0f, 6.0f))
					[
						SNew(STextBlock)
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
						.ColorAndOpacity(MutedTextColor)
						.Text(NSLOCTEXT("FantisFactory", "DrawbridgeRoadDirectionLabel", "VEHICLE ROAD DIRECTION"))
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SBorder)
						.BorderImage(Brushes->PanelBrush.Get())
						.BorderBackgroundColor(PanelBgColor)
						.Padding(FMargin(12.0f, 10.0f))
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SAssignNew(RoadFlowText, STextBlock)
								.Font(FCoreStyle::GetDefaultFontStyle("Bold", 11))
								.ColorAndOpacity(PrimaryTextColor)
								.Text(NSLOCTEXT("FantisFactory", "DrawbridgeRoadFlowDefault", "Flow: Gatehouse  -->  Far Bank (Default)"))
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(FMargin(0.0f, 3.0f, 0.0f, 10.0f))
							[
								SAssignNew(RoadSubText, STextBlock)
								.Font(FCoreStyle::GetDefaultFontStyle("Regular", 9))
								.ColorAndOpacity(MutedTextColor)
								.Text(NSLOCTEXT("FantisFactory", "DrawbridgeRoadSubSingle", "Built-in Universal Vehicle Path is highlighted on the bridge."))
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SNew(SButton)
								.ButtonStyle(&Brushes->TransparentButtonStyle)
								.OnClicked(FOnClicked::CreateUObject(this, &UFFDrawbridgeInteractWidget::HandleReverseRoadClicked))
								[
									SNew(SBorder)
									.BorderImage(Brushes->PillBrush.Get())
									.BorderBackgroundColor(ReverseBtnBg)
									.Padding(FMargin(14.0f, 9.0f))
									.HAlign(HAlign_Center)
									[
										SNew(STextBlock)
										.Font(FCoreStyle::GetDefaultFontStyle("Bold", 10))
										.ColorAndOpacity(PrimaryTextColor)
										.Text(NSLOCTEXT("FantisFactory", "DrawbridgeBtnReverseRoad", "REVERSE ROAD DIRECTION"))
									]
								]
							]
						]
					]

					// --- Footer Tip ---
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 10.0f, 0.0f, 0.0f))
					.HAlign(HAlign_Center)
					[
						SNew(STextBlock)
						.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
						.ColorAndOpacity(MutedTextColor)
						.Text(NSLOCTEXT(
							"FantisFactory",
							"DrawbridgePanelFooterTip",
							"Tip: Press [R] while placing to choose direction  |  Press [Esc] or [E] to close"))
					]
				]
			]
		];
#endif
}

void UFFDrawbridgeInteractWidget::NativeConstruct()
{
	Super::NativeConstruct();

#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}

	if (UWorld* World = GetWorld())
	{
		// Light up nearby Vehicle Paths (including this bridge's built-in road) while the panel is open
		if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(World))
		{
			ActivePathVisualizationHandle = MakeShared<FVehiclePathVisualizationHandle>();
			ActivePathVisualizationHandle->Priority = 20;
			if (UClass* SegClass = LoadClass<AFGVehiclePathSegment>(nullptr, kUniversalPathClassForVis))
			{
				FFantisFactoryModule::KeepAssetAlive(SegClass);
				if (const AFGVehiclePathSegment* SegCDO = Cast<AFGVehiclePathSegment>(SegClass->GetDefaultObject()))
				{
					for (UFGVehiclePathPreset* Preset : SegCDO->GetAllowedVehicleTypes())
					{
						if (IsValid(Preset))
						{
							ActivePathVisualizationHandle->VisualizationPresets.AddUnique(Preset);
						}
					}
				}
			}
			VehicleSys->RequestVehiclePathVisualization(ActivePathVisualizationHandle);
		}

		World->GetTimerManager().SetTimer(
			RefreshTimerHandle,
			this,
			&UFFDrawbridgeInteractWidget::RefreshDisplay,
			0.15f,
			true);
	}

	RefreshDisplay();
#endif
}

void UFFDrawbridgeInteractWidget::NativeDestruct()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(RefreshTimerHandle);
#if !UE_SERVER
		if (ActivePathVisualizationHandle.IsValid())
		{
			if (AFGVehicleSubsystem* VehicleSys = AFGVehicleSubsystem::Get(World))
			{
				VehicleSys->RemoveVehiclePathVisualization(ActivePathVisualizationHandle);
			}
			ActivePathVisualizationHandle.Reset();
		}
#endif
	}
	Super::NativeDestruct();
}

FReply UFFDrawbridgeInteractWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::E)
	{
		OnEscapePressed();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

#if !UE_SERVER
AFFBuildableDrawbridgeBase* UFFDrawbridgeInteractWidget::GetTargetDrawbridge() const
{
	return Cast<AFFBuildableDrawbridgeBase>(mInteractObject.Get());
}

void UFFDrawbridgeInteractWidget::RefreshDisplay()
{
	AFFBuildableDrawbridgeBase* Bridge = GetTargetDrawbridge();
	if (!IsValid(Bridge) || Bridge->IsActorBeingDestroyed())
	{
		OnEscapePressed();
		return;
	}

	if (TitleText.IsValid())
	{
		FString UpperTitle(Bridge->GetDrawbridgeLabel());
		UpperTitle.ToUpperInline();
		TitleText->SetText(FText::FromString(UpperTitle));
	}

	const bool bIsPaired = IsValid(Bridge->GetPartnerDrawbridge());
	if (PairedBadgeBorder.IsValid())
	{
		PairedBadgeBorder->SetVisibility(bIsPaired ? EVisibility::Visible : EVisibility::Collapsed);
	}

	const uint8 CurMode = Bridge->GetDrawbridgeModeRaw();
	const FLinearColor ActiveColors[3] = {AutoAmberBg, OpenEmeraldBg, ClosedCrimsonBg};
	for (int32 Idx = 0; Idx < 3; ++Idx)
	{
		if (ModeBtnBorders[Idx].IsValid())
		{
			const bool bActive = (CurMode == static_cast<uint8>(Idx));
			ModeBtnBorders[Idx]->SetBorderBackgroundColor(bActive ? ActiveColors[Idx] : InactiveBtnBg);
		}
	}

	const bool bReversed = Bridge->IsPathDirectionReversed();
	if (RoadFlowText.IsValid())
	{
		RoadFlowText->SetText(bReversed
			? NSLOCTEXT("FantisFactory", "DrawbridgeRoadFlowReversed", "Flow: Far Bank  -->  Gatehouse (Reversed)")
			: NSLOCTEXT("FantisFactory", "DrawbridgeRoadFlowDefault", "Flow: Gatehouse  -->  Far Bank (Default)"));
	}
	if (RoadSubText.IsValid())
	{
		RoadSubText->SetText(bIsPaired
			? NSLOCTEXT("FantisFactory", "DrawbridgeRoadSubPaired", "32m Paired Crossing: reversing flips both bridge halves synchronously.")
			: NSLOCTEXT("FantisFactory", "DrawbridgeRoadSubSingle", "Built-in Universal Vehicle Path is highlighted on the bridge."));
	}
}

FReply UFFDrawbridgeInteractWidget::HandleSetModeClicked(uint8 ModeRaw)
{
	AFFBuildableDrawbridgeBase* Bridge = GetTargetDrawbridge();
	if (!IsValid(Bridge))
	{
		return FReply::Handled();
	}

	if (AFGPlayerController* PC = Cast<AFGPlayerController>(GetOwningPlayer()))
	{
		if (UFFDrawbridgeRCO* RCO = Cast<UFFDrawbridgeRCO>(PC->GetRemoteCallObjectOfClass(UFFDrawbridgeRCO::StaticClass())))
		{
			RCO->Server_SetDrawbridgeMode(Bridge, ModeRaw);
			RefreshDisplay();
			return FReply::Handled();
		}
	}

	if (Bridge->HasAuthority())
	{
		Bridge->SetDrawbridgeModeAuthoritative(ModeRaw, true);
	}
	RefreshDisplay();
	return FReply::Handled();
}

FReply UFFDrawbridgeInteractWidget::HandleReverseRoadClicked()
{
	AFFBuildableDrawbridgeBase* Bridge = GetTargetDrawbridge();
	if (!IsValid(Bridge))
	{
		return FReply::Handled();
	}

	if (AFGPlayerController* PC = Cast<AFGPlayerController>(GetOwningPlayer()))
	{
		if (UFFDrawbridgeRCO* RCO = Cast<UFFDrawbridgeRCO>(PC->GetRemoteCallObjectOfClass(UFFDrawbridgeRCO::StaticClass())))
		{
			RCO->Server_ReverseRoadDirection(Bridge);
			RefreshDisplay();
			return FReply::Handled();
		}
	}

	if (Bridge->HasAuthority())
	{
		Bridge->ReverseRoadDirectionAuthoritative(true);
	}
	RefreshDisplay();
	return FReply::Handled();
}

FReply UFFDrawbridgeInteractWidget::HandleCloseClicked()
{
	OnEscapePressed();
	return FReply::Handled();
}
#endif // !UE_SERVER
