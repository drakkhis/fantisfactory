#include "UI/FantisAudioReviewHUD.h"

#include "FantisFactoryModule.h"
#include "FantisNarrativePatcher.h"

#if !UE_SERVER
#include "CoreGlobals.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformApplicationMisc.h"
#include "InputCoreTypes.h"
#include "Misc/CoreMiscDefines.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSeparator.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/Views/SListView.h"
#include "Widgets/Views/STableRow.h"

namespace
{
// FantisFactory dark ironwood & gilded parchment palette
const FLinearColor kColBackdrop(0.05f, 0.04f, 0.03f, 0.94f);
const FLinearColor kColPanel(0.09f, 0.07f, 0.05f, 0.98f);
const FLinearColor kColPanelAlt(0.12f, 0.09f, 0.07f, 0.96f);
const FLinearColor kColBorderGold(0.76f, 0.58f, 0.24f, 0.95f);
const FLinearColor kColRowEven(0.11f, 0.09f, 0.07f, 0.92f);
const FLinearColor kColRowOdd(0.14f, 0.11f, 0.08f, 0.92f);
const FLinearColor kColRowSelected(0.24f, 0.18f, 0.10f, 0.98f);
const FLinearColor kColRowPlaying(0.13f, 0.25f, 0.16f, 0.98f);
const FLinearColor kColRowFlagged(0.28f, 0.10f, 0.09f, 0.96f);
const FLinearColor kColTextGold(0.96f, 0.86f, 0.62f, 1.0f);
const FLinearColor kColTextCream(0.93f, 0.89f, 0.80f, 1.0f);
const FLinearColor kColTextMuted(0.68f, 0.63f, 0.54f, 1.0f);
const FLinearColor kColTextAlien(0.64f, 0.88f, 0.96f, 1.0f);
const FLinearColor kColBtnNormal(0.18f, 0.14f, 0.10f, 1.0f);
const FLinearColor kColBtnActive(0.62f, 0.44f, 0.16f, 1.0f);
const FLinearColor kColBtnPlay(0.16f, 0.42f, 0.24f, 1.0f);
const FLinearColor kColBtnStop(0.56f, 0.22f, 0.14f, 1.0f);
const FLinearColor kColBtnFlagged(0.66f, 0.14f, 0.14f, 1.0f);

enum class EFantisAudioSortMode : uint8
{
	EventType = 0,
	MixedAlienFirst,
	FlaggedFirst,
	AssetName,
	DurationDesc,
};

struct FFantisAudioFlagRecord
{
	bool bFlagged = false;
	FString Note;
};

struct FFantisAudioClipRow
{
	FFantisNarrativeClipInfo Info;
	FString SearchBlobLower;
	FString FilterBucket;
};

bool IsAudioReviewRuntimeContext()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	return !bIsEditorBuild && !GIsEditor && !IsRunningCommandlet() && !IsRunningDedicatedServer();
}

UWorld* FindAudioReviewGameWorld(UWorld* WorldHint = nullptr)
{
	if (IsValid(WorldHint) && WorldHint->IsGameWorld())
	{
		return WorldHint;
	}
	if (GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType == EWorldType::Game || Ctx.WorldType == EWorldType::PIE)
			{
				if (UWorld* W = Ctx.World())
				{
					return W;
				}
			}
		}
	}
	return nullptr;
}

FString GetFlagsJsonPath()
{
	return FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("FantisFactory_AudioReviewFlags.json")));
}

FString GetFlagsCsvPath()
{
	return FPaths::ConvertRelativePathToFull(
		FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("FantisFactory_AudioReviewFlags.csv")));
}

FString EscapeCsvField(const FString& In)
{
	FString Esc = In;
	Esc.ReplaceInline(TEXT("\""), TEXT("\"\""));
	Esc.ReplaceInline(TEXT("\r\n"), TEXT(" "));
	Esc.ReplaceInline(TEXT("\n"), TEXT(" "));
	return FString::Printf(TEXT("\"%s\""), *Esc);
}

FString ComputeFilterBucket(const FFantisNarrativeClipInfo& Info)
{
	if (Info.Category.StartsWith(TEXT("Tier"), ESearchCase::IgnoreCase))
	{
		return TEXT("Tiers");
	}
	if (Info.Category.Equals(TEXT("IntroSequence"), ESearchCase::IgnoreCase)
		|| Info.Category.Equals(TEXT("OutroSequence"), ESearchCase::IgnoreCase))
	{
		return TEXT("Cutscenes");
	}
	if (Info.Category.Equals(TEXT("Priority_Interruptions"), ESearchCase::IgnoreCase))
	{
		return TEXT("Priority");
	}
	return Info.Category;
}

class SFantisAudioReviewHUDWidget final : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFantisAudioReviewHUDWidget) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& /*InArgs*/)
	{
		LoadAllClips();
		LoadFlagsFromDisk();
		RebuildFilteredRows();

		const FSlateBrush* WhiteBrush = FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
		const FSlateFontInfo FontTitle = FCoreStyle::GetDefaultFontStyle("Bold", 15);
		const FSlateFontInfo FontBold = FCoreStyle::GetDefaultFontStyle("Bold", 11);
		const FSlateFontInfo FontSmall = FCoreStyle::GetDefaultFontStyle("Regular", 10);
		const FSlateFontInfo FontMono = FCoreStyle::GetDefaultFontStyle("Bold", 10);

		TSharedRef<SWrapBox> FilterWrap = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(4.0f, 4.0f));
		const TArray<TPair<FString, FString>> FilterSpecs = {
			{ TEXT("All"), TEXT("All") },
			{ TEXT("MixedAlien"), TEXT("2-Way Alien") },
			{ TEXT("Flagged"), TEXT("Flagged Only") },
			{ TEXT("Alien"), TEXT("Alien") },
			{ TEXT("PlayerActions"), TEXT("PlayerActions") },
			{ TEXT("MAM"), TEXT("MAM") },
			{ TEXT("PElevator"), TEXT("Spire / Elevator") },
			{ TEXT("ProjectAssembly"), TEXT("Spire Slides") },
			{ TEXT("Tiers"), TEXT("Tiers 1-9") },
			{ TEXT("Onboarding"), TEXT("Onboarding") },
			{ TEXT("Shop"), TEXT("Shop") },
			{ TEXT("Ficsmas"), TEXT("Ficsmas") },
			{ TEXT("Priority"), TEXT("Priority") },
			{ TEXT("Weather"), TEXT("Weather") },
			{ TEXT("Cutscenes"), TEXT("Cutscenes") },
		};
		for (const TPair<FString, FString>& Pair : FilterSpecs)
		{
			const FString FilterKey = Pair.Key;
			FilterWrap->AddSlot()
			[
				SNew(SButton)
				.ButtonColorAndOpacity_Lambda([this, FilterKey]()
				{
					return ActiveFilter.Equals(FilterKey, ESearchCase::IgnoreCase) ? kColBtnActive : kColBtnNormal;
				})
				.ContentPadding(FMargin(8.0f, 3.0f))
				.OnClicked_Lambda([this, FilterKey]()
				{
					ActiveFilter = FilterKey;
					RebuildFilteredRows();
					return FReply::Handled();
				})
				[
					SNew(STextBlock)
					.Text(FText::FromString(Pair.Value))
					.Font(FontSmall)
					.ColorAndOpacity(kColTextCream)
				]
			];
		}

		TSharedRef<SHorizontalBox> SortRow = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 8.0f, 0.0f)
			[
				SNew(STextBlock)
				.Text(FText::FromString(TEXT("Sort by:")))
				.Font(FontBold)
				.ColorAndOpacity(kColTextGold)
			];

		const TArray<TPair<EFantisAudioSortMode, FString>> SortSpecs = {
			{ EFantisAudioSortMode::EventType, TEXT("Event Type") },
			{ EFantisAudioSortMode::MixedAlienFirst, TEXT("2-Way Alien First") },
			{ EFantisAudioSortMode::FlaggedFirst, TEXT("Flagged First") },
			{ EFantisAudioSortMode::AssetName, TEXT("Asset Name") },
			{ EFantisAudioSortMode::DurationDesc, TEXT("Duration") },
		};
		for (const TPair<EFantisAudioSortMode, FString>& Pair : SortSpecs)
		{
			const EFantisAudioSortMode Mode = Pair.Key;
			SortRow->AddSlot().AutoWidth().Padding(0.0f, 0.0f, 4.0f, 0.0f)
			[
				SNew(SButton)
				.ButtonColorAndOpacity_Lambda([this, Mode]()
				{
					return SortMode == Mode ? kColBtnActive : kColBtnNormal;
				})
				.ContentPadding(FMargin(8.0f, 3.0f))
				.OnClicked_Lambda([this, Mode]()
				{
					SortMode = Mode;
					RebuildFilteredRows();
					return FReply::Handled();
				})
				[
					SNew(STextBlock)
					.Text(FText::FromString(Pair.Value))
					.Font(FontSmall)
					.ColorAndOpacity(kColTextCream)
				]
			];
		}

		SortRow->AddSlot().FillWidth(1.0f).Padding(12.0f, 0.0f, 4.0f, 0.0f)
		[
			SAssignNew(SearchBox, SEditableTextBox)
			.HintText(FText::FromString(TEXT("Search asset name, category, dialogue text, or note...")))
			.OnTextChanged_Lambda([this](const FText& NewText)
			{
				SearchQueryLower = NewText.ToString().ToLower().TrimStartAndEnd();
				RebuildFilteredRows();
			})
		];

		SortRow->AddSlot().AutoWidth()
		[
			SNew(SButton)
			.ButtonColorAndOpacity(kColBtnNormal)
			.ContentPadding(FMargin(8.0f, 3.0f))
			.OnClicked_Lambda([this]()
			{
				SearchQueryLower.Reset();
				if (SearchBox.IsValid())
				{
					SearchBox->SetText(FText::GetEmpty());
				}
				RebuildFilteredRows();
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Text(FText::FromString(TEXT("Clear")))
				.Font(FontSmall)
				.ColorAndOpacity(kColTextCream)
			]
		];

		ChildSlot
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			.Padding(FMargin(24.0f, 48.0f, 24.0f, 24.0f))
			[
				SNew(SBox)
				.WidthOverride(1180.0f)
				.HeightOverride(700.0f)
				[
					SNew(SBorder)
					.BorderImage(WhiteBrush)
					.BorderBackgroundColor(kColBorderGold)
					.Padding(2.0f)
					[
						SNew(SBorder)
						.BorderImage(WhiteBrush)
						.BorderBackgroundColor(kColBackdrop)
						.Padding(12.0f)
						[
							SNew(SVerticalBox)

							// 1. Header Bar
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 8.0f)
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot().FillWidth(1.0f).VAlign(VAlign_Center)
								[
									SNew(SVerticalBox)
									+ SVerticalBox::Slot().AutoHeight()
									[
										SNew(STextBlock)
										.Text(FText::FromString(TEXT("FantisFactory — Master Aldric Audio Review HUD")))
										.Font(FontTitle)
										.ColorAndOpacity(kColTextGold)
									]
									+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 2.0f, 0.0f, 0.0f)
									[
										SNew(STextBlock)
										.Text_Lambda([this]() { return BuildHeaderStatusText(); })
										.Font(FontSmall)
										.ColorAndOpacity(kColTextMuted)
									]
								]
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(4.0f, 0.0f)
								[
									SNew(SButton)
									.ButtonColorAndOpacity(kColBtnStop)
									.ContentPadding(FMargin(10.0f, 5.0f))
									.OnClicked_Lambda([this]()
									{
										FFantisNarrativePatcher::StopActiveNarrativeClip(FindAudioReviewGameWorld());
										ActivePlayingAssetName.Reset();
										return FReply::Handled();
									})
									[
										SNew(STextBlock)
										.Text(FText::FromString(TEXT("Stop Audio")))
										.Font(FontBold)
										.ColorAndOpacity(kColTextCream)
									]
								]
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(4.0f, 0.0f)
								[
									SNew(SButton)
									.ButtonColorAndOpacity(kColBtnNormal)
									.ContentPadding(FMargin(10.0f, 5.0f))
									.OnClicked_Lambda([this]()
									{
										SaveFlagsToDisk();
										FPlatformApplicationMisc::ClipboardCopy(*GetFlagsCsvPath());
										StatusFlashText = FString::Printf(TEXT("Saved & copied CSV path: %s"), *GetFlagsCsvPath());
										return FReply::Handled();
									})
									[
										SNew(STextBlock)
										.Text(FText::FromString(TEXT("Save & Copy CSV Path")))
										.Font(FontBold)
										.ColorAndOpacity(kColTextGold)
									]
								]
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(4.0f, 0.0f, 0.0f, 0.0f)
								[
									SNew(SButton)
									.ButtonColorAndOpacity(kColBtnNormal)
									.ContentPadding(FMargin(10.0f, 5.0f))
									.OnClicked_Lambda([]()
									{
										FFantisAudioReviewHUD::CloseHUD();
										return FReply::Handled();
									})
									[
										SNew(STextBlock)
										.Text(FText::FromString(TEXT("Close [F9 / Esc]")))
										.Font(FontBold)
										.ColorAndOpacity(kColTextCream)
									]
								]
							]

							// 2. Filter Chips
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 6.0f)
							[
								SNew(SBorder)
								.BorderImage(WhiteBrush)
								.BorderBackgroundColor(kColPanel)
								.Padding(6.0f)
								[
									FilterWrap
								]
							]

							// 3. Sort + Search Bar
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 8.0f)
							[
								SortRow
							]

							// 4. Column Header
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 2.0f)
							[
								SNew(SBorder)
								.BorderImage(WhiteBrush)
								.BorderBackgroundColor(kColPanelAlt)
								.Padding(FMargin(6.0f, 4.0f))
								[
									SNew(SHorizontalBox)
									+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 6.0f, 0.0f)
									[
										SNew(SBox).WidthOverride(58.0f)
										[
											SNew(STextBlock).Text(FText::FromString(TEXT("FIX"))).Font(FontMono).ColorAndOpacity(kColTextGold)
										]
									]
									+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f)
									[
										SNew(SBox).WidthOverride(60.0f)
										[
											SNew(STextBlock).Text(FText::FromString(TEXT("AUDIO"))).Font(FontMono).ColorAndOpacity(kColTextGold)
										]
									]
									+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f)
									[
										SNew(SBox).WidthOverride(150.0f)
										[
											SNew(STextBlock).Text(FText::FromString(TEXT("EVENT TYPE"))).Font(FontMono).ColorAndOpacity(kColTextGold)
										]
									]
									+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f)
									[
										SNew(SBox).WidthOverride(260.0f)
										[
											SNew(STextBlock).Text(FText::FromString(TEXT("ASSET NAME"))).Font(FontMono).ColorAndOpacity(kColTextGold)
										]
									]
									+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 8.0f, 0.0f)
									[
										SNew(SBox).WidthOverride(56.0f)
										[
											SNew(STextBlock).Text(FText::FromString(TEXT("DUR"))).Font(FontMono).ColorAndOpacity(kColTextGold)
										]
									]
									+ SHorizontalBox::Slot().FillWidth(1.0f)
									[
										SNew(STextBlock).Text(FText::FromString(TEXT("PREVIEW / NOTE"))).Font(FontMono).ColorAndOpacity(kColTextGold)
									]
								]
							]

							// 5. Scrollable Clip List
							+ SVerticalBox::Slot().FillHeight(0.62f).Padding(0.0f, 0.0f, 0.0f, 8.0f)
							[
								SNew(SBorder)
								.BorderImage(WhiteBrush)
								.BorderBackgroundColor(kColPanel)
								.Padding(2.0f)
								[
									SAssignNew(ClipListView, SListView<TSharedPtr<FFantisAudioClipRow>>)
									.ListItemsSource(&FilteredRows)
									.SelectionMode(ESelectionMode::Single)
									.OnGenerateRow(this, &SFantisAudioReviewHUDWidget::HandleGenerateRow)
									.OnSelectionChanged(this, &SFantisAudioReviewHUDWidget::HandleSelectionChanged)
								]
							]

							// 6. Selected Clip Inspector + Notes + Quick-Flag Buttons
							+ SVerticalBox::Slot().FillHeight(0.38f)
							[
								SNew(SBorder)
								.BorderImage(WhiteBrush)
								.BorderBackgroundColor(kColPanelAlt)
								.Padding(8.0f)
								[
									SNew(SVerticalBox)
									+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 4.0f)
									[
										SNew(SHorizontalBox)
										+ SHorizontalBox::Slot().FillWidth(1.0f).VAlign(VAlign_Center)
										[
											SNew(STextBlock)
											.Text_Lambda([this]() { return BuildSelectedHeaderText(); })
											.Font(FontBold)
											.ColorAndOpacity(kColTextGold)
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f, 0.0f)
										[
											SNew(SButton)
											.ButtonColorAndOpacity(kColBtnNormal)
											.ContentPadding(FMargin(8.0f, 2.0f))
											.OnClicked_Lambda([this]() { StepSelection(-1, false); return FReply::Handled(); })
											[
												SNew(STextBlock).Text(FText::FromString(TEXT("< Prev"))).Font(FontSmall).ColorAndOpacity(kColTextCream)
											]
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f, 0.0f)
										[
											SNew(SButton)
											.ButtonColorAndOpacity(kColBtnPlay)
											.ContentPadding(FMargin(8.0f, 2.0f))
											.OnClicked_Lambda([this]()
											{
												if (SelectedRow.IsValid())
												{
													PlayRow(SelectedRow);
												}
												return FReply::Handled();
											})
											[
												SNew(STextBlock).Text(FText::FromString(TEXT("Play Selected"))).Font(FontSmall).ColorAndOpacity(kColTextCream)
											]
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f, 0.0f)
										[
											SNew(SButton)
											.ButtonColorAndOpacity(kColBtnNormal)
											.ContentPadding(FMargin(8.0f, 2.0f))
											.OnClicked_Lambda([this]() { StepSelection(1, false); return FReply::Handled(); })
											[
												SNew(STextBlock).Text(FText::FromString(TEXT("Next >"))).Font(FontSmall).ColorAndOpacity(kColTextCream)
											]
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f, 0.0f, 0.0f, 0.0f)
										[
											SNew(SButton)
											.ButtonColorAndOpacity(kColBtnActive)
											.ContentPadding(FMargin(8.0f, 2.0f))
											.OnClicked_Lambda([this]() { StepSelection(1, true); return FReply::Handled(); })
											[
												SNew(STextBlock).Text(FText::FromString(TEXT("Next & Play >>"))).Font(FontSmall).ColorAndOpacity(kColTextCream)
											]
										]
									]

									// Quick-tag & note input row
									+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 6.0f)
									[
										SNew(SHorizontalBox)
										+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 4.0f, 0.0f)
										[
											MakeQuickTagButton(TEXT("+ Clips Last Word"), TEXT("Clips last word"))
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 4.0f, 0.0f)
										[
											MakeQuickTagButton(TEXT("+ Alien Overlap"), TEXT("Alien overlap/cut"))
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 4.0f, 0.0f)
										[
											MakeQuickTagButton(TEXT("+ Timing"), TEXT("Subtitle/audio timing off"))
										]
										+ SHorizontalBox::Slot().AutoWidth().Padding(0.0f, 0.0f, 6.0f, 0.0f)
										[
											MakeQuickTagButton(TEXT("+ Voice/Tone"), TEXT("Voice/pronunciation fix"))
										]
										+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(0.0f, 0.0f, 4.0f, 0.0f)
										[
											SAssignNew(NoteBox, SEditableTextBox)
											.HintText(FText::FromString(TEXT("Optional note for selected clip (auto-saves on Enter)...")))
											.OnTextCommitted_Lambda([this](const FText& NewText, ETextCommit::Type /*CommitType*/)
											{
												if (SelectedRow.IsValid())
												{
													SetNoteForAsset(SelectedRow->Info.AssetName, NewText.ToString().TrimStartAndEnd());
												}
											})
										]
										+ SHorizontalBox::Slot().AutoWidth()
										[
											SNew(SButton)
											.ButtonColorAndOpacity(kColBtnNormal)
											.ContentPadding(FMargin(8.0f, 2.0f))
											.OnClicked_Lambda([this]()
											{
												if (SelectedRow.IsValid())
												{
													SetNoteForAsset(SelectedRow->Info.AssetName, FString());
													if (NoteBox.IsValid())
													{
														NoteBox->SetText(FText::GetEmpty());
													}
												}
												return FReply::Handled();
											})
											[
												SNew(STextBlock).Text(FText::FromString(TEXT("Clear Note"))).Font(FontSmall).ColorAndOpacity(kColTextCream)
											]
										]
									]

									// Scrollable full subtitle script for selected clip
									+ SVerticalBox::Slot().FillHeight(1.0f)
									[
										SNew(SBorder)
										.BorderImage(WhiteBrush)
										.BorderBackgroundColor(kColPanel)
										.Padding(6.0f)
										[
											SNew(SScrollBox)
											+ SScrollBox::Slot()
											[
												SNew(STextBlock)
												.Text_Lambda([this]() { return BuildSelectedScriptText(); })
												.Font(FontSmall)
												.ColorAndOpacity(kColTextCream)
												.AutoWrapText(true)
											]
										]
									]
								]
							]

							// 7. Footer Status
							+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 6.0f, 0.0f, 0.0f)
							[
								SNew(STextBlock)
								.Text_Lambda([this]()
								{
									if (!StatusFlashText.IsEmpty())
									{
										return FText::FromString(StatusFlashText);
									}
									return FText::FromString(FString::Printf(
										TEXT("Auto-saves flags to: %s  (and .csv)"),
										*GetFlagsJsonPath()));
								})
								.Font(FontSmall)
								.ColorAndOpacity(kColTextMuted)
							]
						]
					]
				]
			]
		];

		if (FilteredRows.Num() > 0 && ClipListView.IsValid())
		{
			ClipListView->SetSelection(FilteredRows[0]);
		}
	}

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override
	{
		SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
		PollAccumulatorSec += InDeltaTime;
		if (PollAccumulatorSec >= 0.25f)
		{
			PollAccumulatorSec = 0.0f;
			ActivePlayingAssetName = FFantisNarrativePatcher::GetActiveNarrativeClipAssetName(FindAudioReviewGameWorld());
		}
	}

private:
	TSharedRef<SWidget> MakeQuickTagButton(const FString& Label, const FString& TagText)
	{
		const FSlateFontInfo FontSmall = FCoreStyle::GetDefaultFontStyle("Regular", 10);
		return SNew(SButton)
			.ButtonColorAndOpacity(kColBtnFlagged)
			.ContentPadding(FMargin(6.0f, 2.0f))
			.OnClicked_Lambda([this, TagText]()
			{
				if (SelectedRow.IsValid())
				{
					AppendQuickTag(SelectedRow->Info.AssetName, TagText);
				}
				return FReply::Handled();
			})
			[
				SNew(STextBlock)
				.Text(FText::FromString(Label))
				.Font(FontSmall)
				.ColorAndOpacity(kColTextCream)
			];
	}

	void LoadAllClips()
	{
		AllRows.Reset();
		TArray<FFantisNarrativeClipInfo> RawClips;
		FFantisNarrativePatcher::GetAllNarrativeClips(RawClips);
		AllRows.Reserve(RawClips.Num());
		TotalMixedAlienCount = 0;

		for (FFantisNarrativeClipInfo& Info : RawClips)
		{
			if (Info.bIsMixedAlien)
			{
				++TotalMixedAlienCount;
			}
			TSharedPtr<FFantisAudioClipRow> Row = MakeShared<FFantisAudioClipRow>();
			Row->FilterBucket = ComputeFilterBucket(Info);

			FString Blob = Info.AssetName + TEXT(" ") + Info.Category + TEXT(" ") + Info.Title + TEXT(" ") + Info.AudioModeLabel;
			for (const FFantisNarrativeSubtitleLineInfo& Line : Info.Subtitles)
			{
				Blob += TEXT(" ");
				Blob += Line.Text;
			}
			Row->SearchBlobLower = Blob.ToLower();
			Row->Info = MoveTemp(Info);
			AllRows.Add(Row);
		}
	}

	bool IsAssetFlagged(const FString& AssetName) const
	{
		if (const FFantisAudioFlagRecord* Rec = FlagMap.Find(AssetName))
		{
			return Rec->bFlagged;
		}
		return false;
	}

	FString GetAssetNote(const FString& AssetName) const
	{
		if (const FFantisAudioFlagRecord* Rec = FlagMap.Find(AssetName))
		{
			return Rec->Note;
		}
		return FString();
	}

	int32 CountFlagged() const
	{
		int32 Count = 0;
		for (const TPair<FString, FFantisAudioFlagRecord>& Pair : FlagMap)
		{
			if (Pair.Value.bFlagged)
			{
				++Count;
			}
		}
		return Count;
	}

	void ToggleFlagForAsset(const FString& AssetName)
	{
		FFantisAudioFlagRecord& Rec = FlagMap.FindOrAdd(AssetName);
		Rec.bFlagged = !Rec.bFlagged;
		SaveFlagsToDisk();
		if (ActiveFilter.Equals(TEXT("Flagged"), ESearchCase::IgnoreCase) || SortMode == EFantisAudioSortMode::FlaggedFirst)
		{
			RebuildFilteredRows();
		}
	}

	void SetNoteForAsset(const FString& AssetName, const FString& NewNote)
	{
		FFantisAudioFlagRecord& Rec = FlagMap.FindOrAdd(AssetName);
		Rec.Note = NewNote;
		if (!NewNote.IsEmpty())
		{
			Rec.bFlagged = true;
		}
		SaveFlagsToDisk();
	}

	void AppendQuickTag(const FString& AssetName, const FString& TagText)
	{
		FFantisAudioFlagRecord& Rec = FlagMap.FindOrAdd(AssetName);
		Rec.bFlagged = true;
		if (Rec.Note.IsEmpty())
		{
			Rec.Note = TagText;
		}
		else if (!Rec.Note.Contains(TagText, ESearchCase::IgnoreCase))
		{
			Rec.Note += TEXT("; ") + TagText;
		}
		if (NoteBox.IsValid() && SelectedRow.IsValid() && SelectedRow->Info.AssetName == AssetName)
		{
			NoteBox->SetText(FText::FromString(Rec.Note));
		}
		SaveFlagsToDisk();
	}

	void LoadFlagsFromDisk()
	{
		FlagMap.Reset();
		const FString JsonPath = GetFlagsJsonPath();
		FString RawJson;
		if (!FFileHelper::LoadFileToString(RawJson, *JsonPath))
		{
			return;
		}

		TSharedPtr<FJsonObject> Root;
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(RawJson);
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			return;
		}

		const TArray<TSharedPtr<FJsonValue>>* Items = nullptr;
		if (!Root->TryGetArrayField(TEXT("items"), Items) || !Items)
		{
			return;
		}

		for (const TSharedPtr<FJsonValue>& Val : *Items)
		{
			const TSharedPtr<FJsonObject>* Obj = nullptr;
			if (Val.IsValid() && Val->TryGetObject(Obj) && Obj && Obj->IsValid())
			{
				FString AssetName;
				if ((*Obj)->TryGetStringField(TEXT("assetName"), AssetName) && !AssetName.IsEmpty())
				{
					FFantisAudioFlagRecord Rec;
					(*Obj)->TryGetBoolField(TEXT("flagged"), Rec.bFlagged);
					(*Obj)->TryGetStringField(TEXT("note"), Rec.Note);
					if (Rec.bFlagged || !Rec.Note.IsEmpty())
					{
						FlagMap.Add(AssetName, MoveTemp(Rec));
					}
				}
			}
		}
	}

	void SaveFlagsToDisk()
	{
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		Root->SetStringField(TEXT("updatedUtc"), FDateTime::UtcNow().ToIso8601());
		Root->SetNumberField(TEXT("flaggedCount"), CountFlagged());

		TArray<TSharedPtr<FJsonValue>> JsonItems;
		TArray<FString> CsvLines;
		CsvLines.Add(TEXT("AssetName,Category,AudioMode,DurationSec,Subtitles,Flagged,Note,FirstLine"));

		for (const TSharedPtr<FFantisAudioClipRow>& Row : AllRows)
		{
			const FFantisAudioFlagRecord* Rec = FlagMap.Find(Row->Info.AssetName);
			if (!Rec || (!Rec->bFlagged && Rec->Note.IsEmpty()))
			{
				continue;
			}

			TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
			Obj->SetStringField(TEXT("assetName"), Row->Info.AssetName);
			Obj->SetStringField(TEXT("category"), Row->Info.Category);
			Obj->SetStringField(TEXT("audioMode"), Row->Info.AudioModeLabel);
			Obj->SetNumberField(TEXT("durationSec"), Row->Info.TotalDurationSec);
			Obj->SetBoolField(TEXT("flagged"), Rec->bFlagged);
			Obj->SetStringField(TEXT("note"), Rec->Note);
			Obj->SetStringField(TEXT("firstLine"), Row->Info.FirstLinePreview);
			JsonItems.Add(MakeShared<FJsonValueObject>(Obj));

			CsvLines.Add(FString::Printf(
				TEXT("%s,%s,%s,%.2f,%d,%s,%s,%s"),
				*EscapeCsvField(Row->Info.AssetName),
				*EscapeCsvField(Row->Info.Category),
				*EscapeCsvField(Row->Info.AudioModeLabel),
				Row->Info.TotalDurationSec,
				Row->Info.Subtitles.Num(),
				Rec->bFlagged ? TEXT("TRUE") : TEXT("FALSE"),
				*EscapeCsvField(Rec->Note),
				*EscapeCsvField(Row->Info.FirstLinePreview)));
		}

		Root->SetArrayField(TEXT("items"), JsonItems);

		FString JsonOut;
		TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&JsonOut);
		FJsonSerializer::Serialize(Root, Writer);

		const FString JsonPath = GetFlagsJsonPath();
		const FString CsvPath = GetFlagsCsvPath();
		const bool bOkJson = FFileHelper::SaveStringToFile(JsonOut, *JsonPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		const bool bOkCsv = FFileHelper::SaveStringToFile(FString::Join(CsvLines, TEXT("\n")) + TEXT("\n"), *CsvPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		if (bOkJson && bOkCsv)
		{
			StatusFlashText = FString::Printf(TEXT("Saved %d flagged clip(s) -> %s"), CountFlagged(), *CsvPath);
		}
		else
		{
			StatusFlashText = TEXT("Warning: failed to write AudioReviewFlags file!");
		}
	}

	void RebuildFilteredRows()
	{
		const FString PrevSelectedName = SelectedRow.IsValid() ? SelectedRow->Info.AssetName : FString();
		FilteredRows.Reset();

		for (const TSharedPtr<FFantisAudioClipRow>& Row : AllRows)
		{
			if (!Row.IsValid())
			{
				continue;
			}

			if (ActiveFilter.Equals(TEXT("MixedAlien"), ESearchCase::IgnoreCase))
			{
				if (!Row->Info.bIsMixedAlien)
				{
					continue;
				}
			}
			else if (ActiveFilter.Equals(TEXT("Flagged"), ESearchCase::IgnoreCase))
			{
				if (!IsAssetFlagged(Row->Info.AssetName))
				{
					continue;
				}
			}
			else if (!ActiveFilter.Equals(TEXT("All"), ESearchCase::IgnoreCase))
			{
				if (!Row->FilterBucket.Equals(ActiveFilter, ESearchCase::IgnoreCase)
					&& !Row->Info.Category.Equals(ActiveFilter, ESearchCase::IgnoreCase))
				{
					continue;
				}
			}

			if (!SearchQueryLower.IsEmpty())
			{
				const FString NoteLower = GetAssetNote(Row->Info.AssetName).ToLower();
				if (!Row->SearchBlobLower.Contains(SearchQueryLower) && !NoteLower.Contains(SearchQueryLower))
				{
					continue;
				}
			}

			FilteredRows.Add(Row);
		}

		FilteredRows.Sort([this](const TSharedPtr<FFantisAudioClipRow>& A, const TSharedPtr<FFantisAudioClipRow>& B)
		{
			const bool bFlagA = IsAssetFlagged(A->Info.AssetName);
			const bool bFlagB = IsAssetFlagged(B->Info.AssetName);
			switch (SortMode)
			{
			case EFantisAudioSortMode::MixedAlienFirst:
				if (A->Info.bIsMixedAlien != B->Info.bIsMixedAlien)
				{
					return A->Info.bIsMixedAlien;
				}
				break;
			case EFantisAudioSortMode::FlaggedFirst:
				if (bFlagA != bFlagB)
				{
					return bFlagA;
				}
				break;
			case EFantisAudioSortMode::AssetName:
				return A->Info.AssetName < B->Info.AssetName;
			case EFantisAudioSortMode::DurationDesc:
				if (!FMath::IsNearlyEqual(A->Info.TotalDurationSec, B->Info.TotalDurationSec, 0.05f))
				{
					return A->Info.TotalDurationSec > B->Info.TotalDurationSec;
				}
				break;
			case EFantisAudioSortMode::EventType:
			default:
				break;
			}

			const int32 CatCmp = A->Info.Category.Compare(B->Info.Category, ESearchCase::IgnoreCase);
			if (CatCmp != 0)
			{
				return CatCmp < 0;
			}
			return A->Info.AssetName < B->Info.AssetName;
		});

		if (ClipListView.IsValid())
		{
			ClipListView->RequestListRefresh();
			if (!PrevSelectedName.IsEmpty())
			{
				for (const TSharedPtr<FFantisAudioClipRow>& Row : FilteredRows)
				{
					if (Row->Info.AssetName == PrevSelectedName)
					{
						ClipListView->SetSelection(Row);
						return;
					}
				}
			}
			if (FilteredRows.Num() > 0)
			{
				ClipListView->SetSelection(FilteredRows[0]);
			}
			else
			{
				SelectedRow.Reset();
			}
		}
	}

	void PlayRow(const TSharedPtr<FFantisAudioClipRow>& Row)
	{
		if (!Row.IsValid())
		{
			return;
		}
		if (ClipListView.IsValid())
		{
			ClipListView->SetSelection(Row);
		}
		if (FFantisNarrativePatcher::PlayNarrativeClipByAssetName(FindAudioReviewGameWorld(), Row->Info.AssetName))
		{
			ActivePlayingAssetName = Row->Info.AssetName;
		}
	}

	void StepSelection(int32 Delta, bool bAutoPlay)
	{
		if (FilteredRows.Num() == 0)
		{
			return;
		}
		int32 CurIdx = 0;
		if (SelectedRow.IsValid())
		{
			const int32 Found = FilteredRows.IndexOfByKey(SelectedRow);
			if (Found != INDEX_NONE)
			{
				CurIdx = Found;
			}
		}
		const int32 NextIdx = (CurIdx + Delta + FilteredRows.Num()) % FilteredRows.Num();
		const TSharedPtr<FFantisAudioClipRow>& NextRow = FilteredRows[NextIdx];
		if (ClipListView.IsValid())
		{
			ClipListView->SetSelection(NextRow);
			ClipListView->RequestScrollIntoView(NextRow);
		}
		if (bAutoPlay)
		{
			PlayRow(NextRow);
		}
	}

	void HandleSelectionChanged(TSharedPtr<FFantisAudioClipRow> NewSelection, ESelectInfo::Type /*SelectInfo*/)
	{
		SelectedRow = NewSelection;
		if (NoteBox.IsValid())
		{
			NoteBox->SetText(SelectedRow.IsValid() ? FText::FromString(GetAssetNote(SelectedRow->Info.AssetName)) : FText::GetEmpty());
		}
	}

	TSharedRef<ITableRow> HandleGenerateRow(TSharedPtr<FFantisAudioClipRow> Item, const TSharedRef<STableViewBase>& OwnerTable)
	{
		const FSlateBrush* WhiteBrush = FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
		const FSlateFontInfo FontSmall = FCoreStyle::GetDefaultFontStyle("Regular", 10);
		const FSlateFontInfo FontBold = FCoreStyle::GetDefaultFontStyle("Bold", 10);
		const int32 RowIndex = FilteredRows.IndexOfByKey(Item);

		const FString EventBadge = Item->Info.bIsMixedAlien
			? FString::Printf(TEXT("%s [2-Way]"), *Item->Info.Category)
			: Item->Info.Category;
		const FLinearColor BadgeColor = Item->Info.bIsMixedAlien ? kColTextAlien : kColTextGold;

		return SNew(STableRow<TSharedPtr<FFantisAudioClipRow>>, OwnerTable)
			.Padding(FMargin(0.0f, 1.0f))
			[
				SNew(SBorder)
				.BorderImage(WhiteBrush)
				.BorderBackgroundColor_Lambda([this, Item, RowIndex]()
				{
					if (!ActivePlayingAssetName.IsEmpty() && ActivePlayingAssetName == Item->Info.AssetName)
					{
						return kColRowPlaying;
					}
					if (SelectedRow.IsValid() && SelectedRow == Item)
					{
						return kColRowSelected;
					}
					if (IsAssetFlagged(Item->Info.AssetName))
					{
						return kColRowFlagged;
					}
					return (RowIndex % 2 == 0) ? kColRowEven : kColRowOdd;
				})
				.Padding(FMargin(6.0f, 4.0f))
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 6.0f, 0.0f)
					[
						SNew(SBox).WidthOverride(58.0f)
						[
							SNew(SButton)
							.ButtonColorAndOpacity_Lambda([this, Item]()
							{
								return IsAssetFlagged(Item->Info.AssetName) ? kColBtnFlagged : kColBtnNormal;
							})
							.ContentPadding(FMargin(4.0f, 2.0f))
							.OnClicked_Lambda([this, Item]()
							{
								ToggleFlagForAsset(Item->Info.AssetName);
								return FReply::Handled();
							})
							[
								SNew(STextBlock)
								.Text_Lambda([this, Item]()
								{
									return FText::FromString(IsAssetFlagged(Item->Info.AssetName) ? TEXT("[FIX]") : TEXT("[   ]"));
								})
								.Font(FontBold)
								.ColorAndOpacity(kColTextCream)
								.Justification(ETextJustify::Center)
							]
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 8.0f, 0.0f)
					[
						SNew(SBox).WidthOverride(60.0f)
						[
							SNew(SButton)
							.ButtonColorAndOpacity_Lambda([this, Item]()
							{
								const bool bPlaying = !ActivePlayingAssetName.IsEmpty() && ActivePlayingAssetName == Item->Info.AssetName;
								return bPlaying ? kColBtnStop : kColBtnPlay;
							})
							.ContentPadding(FMargin(4.0f, 2.0f))
							.OnClicked_Lambda([this, Item]()
							{
								const bool bPlaying = !ActivePlayingAssetName.IsEmpty() && ActivePlayingAssetName == Item->Info.AssetName;
								if (bPlaying)
								{
									FFantisNarrativePatcher::StopActiveNarrativeClip(FindAudioReviewGameWorld());
									ActivePlayingAssetName.Reset();
								}
								else
								{
									PlayRow(Item);
								}
								return FReply::Handled();
							})
							[
								SNew(STextBlock)
								.Text_Lambda([this, Item]()
								{
									const bool bPlaying = !ActivePlayingAssetName.IsEmpty() && ActivePlayingAssetName == Item->Info.AssetName;
									return FText::FromString(bPlaying ? TEXT("Stop") : TEXT("Play"));
								})
								.Font(FontBold)
								.ColorAndOpacity(kColTextCream)
								.Justification(ETextJustify::Center)
							]
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 8.0f, 0.0f)
					[
						SNew(SBox).WidthOverride(150.0f)
						[
							SNew(STextBlock)
							.Text(FText::FromString(EventBadge))
							.Font(FontBold)
							.ColorAndOpacity(BadgeColor)
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 8.0f, 0.0f)
					[
						SNew(SBox).WidthOverride(260.0f)
						[
							SNew(STextBlock)
							.Text(FText::FromString(Item->Info.AssetName))
							.Font(FontSmall)
							.ColorAndOpacity(kColTextCream)
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.0f, 0.0f, 8.0f, 0.0f)
					[
						SNew(SBox).WidthOverride(56.0f)
						[
							SNew(STextBlock)
							.Text(FText::FromString(FString::Printf(TEXT("%.1fs"), Item->Info.TotalDurationSec)))
							.Font(FontSmall)
							.ColorAndOpacity(kColTextMuted)
						]
					]
					+ SHorizontalBox::Slot().FillWidth(1.0f).VAlign(VAlign_Center)
					[
						SNew(STextBlock)
						.Text_Lambda([this, Item]()
						{
							const FString Note = GetAssetNote(Item->Info.AssetName);
							if (!Note.IsEmpty())
							{
								return FText::FromString(FString::Printf(TEXT("[NOTE: %s]  %s"), *Note, *Item->Info.FirstLinePreview));
							}
							return FText::FromString(Item->Info.FirstLinePreview);
						})
						.Font(FontSmall)
						.ColorAndOpacity_Lambda([this, Item]()
						{
							return IsAssetFlagged(Item->Info.AssetName) ? kColTextGold : kColTextMuted;
						})
					]
				]
			];
	}

	FText BuildHeaderStatusText() const
	{
		const FString PlayingStr = ActivePlayingAssetName.IsEmpty()
			? TEXT("Idle")
			: FString::Printf(TEXT("Playing: %s"), *ActivePlayingAssetName);
		return FText::FromString(FString::Printf(
			TEXT("Showing %d / %d clips   |   2-Way Alien: %d   |   Flagged for Fix: %d   |   %s"),
			FilteredRows.Num(),
			AllRows.Num(),
			TotalMixedAlienCount,
			CountFlagged(),
			*PlayingStr));
	}

	FText BuildSelectedHeaderText() const
	{
		if (!SelectedRow.IsValid())
		{
			return FText::FromString(TEXT("Select a clip to inspect its script & add fix notes"));
		}
		const FFantisNarrativeClipInfo& I = SelectedRow->Info;
		return FText::FromString(FString::Printf(
			TEXT("%s   |   Event: %s   |   Mode: %s   |   %.2fs (%d lines)%s"),
			*I.AssetName,
			*I.Category,
			*I.AudioModeLabel,
			I.TotalDurationSec,
			I.Subtitles.Num(),
			IsAssetFlagged(I.AssetName) ? TEXT("   [FLAGGED]") : TEXT("")));
	}

	FText BuildSelectedScriptText() const
	{
		if (!SelectedRow.IsValid())
		{
			return FText::GetEmpty();
		}
		FString Out;
		for (const FFantisNarrativeSubtitleLineInfo& Line : SelectedRow->Info.Subtitles)
		{
			if (!Out.IsEmpty())
			{
				Out += TEXT("\n");
			}
			const FString SpeakerTag = Line.SenderKind.Equals(TEXT("alien"), ESearchCase::IgnoreCase)
				? TEXT("ALIEN ")
				: (Line.SenderKind.Equals(TEXT("pause"), ESearchCase::IgnoreCase) ? TEXT("PAUSE ") : TEXT("ALDRIC"));
			Out += FString::Printf(
				TEXT("[%02d | %s | t=%.2fs | dur=%.2fs]  %s"),
				Line.Index,
				*SpeakerTag,
				Line.TimeStamp,
				Line.DurationSec,
				*Line.Text);
		}
		return FText::FromString(Out);
	}

	TArray<TSharedPtr<FFantisAudioClipRow>> AllRows;
	TArray<TSharedPtr<FFantisAudioClipRow>> FilteredRows;
	TSharedPtr<FFantisAudioClipRow> SelectedRow;
	TMap<FString, FFantisAudioFlagRecord> FlagMap;

	TSharedPtr<SListView<TSharedPtr<FFantisAudioClipRow>>> ClipListView;
	TSharedPtr<SEditableTextBox> SearchBox;
	TSharedPtr<SEditableTextBox> NoteBox;

	FString ActiveFilter = TEXT("All");
	FString SearchQueryLower;
	FString ActivePlayingAssetName;
	FString StatusFlashText;
	EFantisAudioSortMode SortMode = EFantisAudioSortMode::EventType;
	int32 TotalMixedAlienCount = 0;
	float PollAccumulatorSec = 0.0f;
};

class FFantisAudioReviewInputProcessor final : public IInputProcessor
{
public:
	virtual void Tick(const float /*DeltaTime*/, FSlateApplication& /*SlateApp*/, TSharedRef<ICursor> /*Cursor*/) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication& /*SlateApp*/, const FKeyEvent& InKeyEvent) override
	{
		if (InKeyEvent.IsRepeat())
		{
			return false;
		}
		if (InKeyEvent.GetKey() == EKeys::F9)
		{
			FFantisAudioReviewHUD::ToggleHUD(FindAudioReviewGameWorld());
			return true;
		}
		if (InKeyEvent.GetKey() == EKeys::Escape && FFantisAudioReviewHUD::IsHUDOpen())
		{
			FFantisAudioReviewHUD::CloseHUD();
			return true;
		}
		return false;
	}
};

TSharedPtr<SFantisAudioReviewHUDWidget> GActiveHUDWidget;
TWeakObjectPtr<UGameViewportClient> GActiveHUDViewport;
TWeakObjectPtr<APlayerController> GActiveHUDPlayerController;
TSharedPtr<FFantisAudioReviewInputProcessor> GInputProcessor;
IConsoleObject* GAudioReviewCmd = nullptr;
bool GbAudioReviewHooksInstalled = false;

void HandleAudioReviewConsoleCommand(const TArray<FString>& /*Args*/, UWorld* World)
{
	FFantisAudioReviewHUD::ToggleHUD(World);
}
} // namespace
#endif // !UE_SERVER

void FFantisAudioReviewHUD::InstallRuntimeHooks()
{
#if !UE_SERVER
	if (!IsAudioReviewRuntimeContext() || GbAudioReviewHooksInstalled)
	{
		return;
	}
	GbAudioReviewHooksInstalled = true;

	if (FSlateApplication::IsInitialized())
	{
		GInputProcessor = MakeShared<FFantisAudioReviewInputProcessor>();
		FSlateApplication::Get().RegisterInputPreProcessor(GInputProcessor);
	}

	GAudioReviewCmd = IConsoleManager::Get().RegisterConsoleCommand(
		TEXT("ff.AudioReview"),
		TEXT("Toggle the FantisFactory in-game Master Aldric Audio Review HUD (also bound to F9)."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&HandleAudioReviewConsoleCommand),
		ECVF_Default);

	UE_LOG(LogFantisFactory, Log, TEXT("[AudioReview] Installed in-game Audio Review HUD (Hotkey: F9 | Command: ff.AudioReview)."));
#endif
}

void FFantisAudioReviewHUD::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (!GbAudioReviewHooksInstalled)
	{
		return;
	}
	GbAudioReviewHooksInstalled = false;

	CloseHUD();

	if (GInputProcessor.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(GInputProcessor);
	}
	GInputProcessor.Reset();

	if (GAudioReviewCmd)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GAudioReviewCmd);
		GAudioReviewCmd = nullptr;
	}
#endif
}

bool FFantisAudioReviewHUD::IsHUDOpen()
{
#if !UE_SERVER
	return GActiveHUDWidget.IsValid();
#else
	return false;
#endif
}

void FFantisAudioReviewHUD::ToggleHUD(UWorld* World)
{
#if !UE_SERVER
	if (IsHUDOpen())
	{
		CloseHUD();
	}
	else
	{
		OpenHUD(World);
	}
#endif
}

void FFantisAudioReviewHUD::OpenHUD(UWorld* World)
{
#if !UE_SERVER
	if (!IsAudioReviewRuntimeContext() || IsHUDOpen())
	{
		return;
	}

	UWorld* TargetWorld = FindAudioReviewGameWorld(World);
	UGameViewportClient* Viewport = (TargetWorld && TargetWorld->GetGameViewport())
		? TargetWorld->GetGameViewport()
		: (GEngine ? GEngine->GameViewport.Get() : nullptr);
	if (!IsValid(Viewport))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("[AudioReview] Cannot open HUD: GameViewport unavailable."));
		return;
	}

	GActiveHUDWidget = SNew(SFantisAudioReviewHUDWidget);
	GActiveHUDViewport = Viewport;
	Viewport->AddViewportWidgetContent(GActiveHUDWidget.ToSharedRef(), 150);

	if (APlayerController* PC = TargetWorld ? TargetWorld->GetFirstPlayerController() : nullptr)
	{
		GActiveHUDPlayerController = PC;
		FInputModeGameAndUI InputMode;
		InputMode.SetWidgetToFocus(GActiveHUDWidget);
		InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		InputMode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(InputMode);
		PC->bShowMouseCursor = true;
	}

	UE_LOG(LogFantisFactory, Log, TEXT("[AudioReview] Opened Audio Review HUD."));
#endif
}

void FFantisAudioReviewHUD::CloseHUD()
{
#if !UE_SERVER
	if (GActiveHUDWidget.IsValid())
	{
		if (UGameViewportClient* Viewport = GActiveHUDViewport.Get())
		{
			Viewport->RemoveViewportWidgetContent(GActiveHUDWidget.ToSharedRef());
		}
		else if (GEngine && GEngine->GameViewport)
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(GActiveHUDWidget.ToSharedRef());
		}
	}
	GActiveHUDWidget.Reset();
	GActiveHUDViewport.Reset();

	APlayerController* PC = GActiveHUDPlayerController.Get();
	if (!IsValid(PC))
	{
		if (UWorld* W = FindAudioReviewGameWorld())
		{
			PC = W->GetFirstPlayerController();
		}
	}
	if (IsValid(PC))
	{
		FInputModeGameOnly GameOnly;
		PC->SetInputMode(GameOnly);
		PC->bShowMouseCursor = false;
	}
	GActiveHUDPlayerController.Reset();
#endif
}
