#include "Equipment/FFWoodcuttersAxe.h"

#include "FantisAudioCore.h"
#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#include "FantisVisualPatcher.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FGChainsawableInterface.h"
#include "FGCharacterPlayer.h"
#include "FGFoliageIdentifier.h"
#include "FGFoliagePickup.h"
#include "FGFoliageRemovalSubsystem.h"
#include "FGNoise.h"
#include "FGUseableInterface.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "UObject/UObjectGlobals.h"

#if !UE_SERVER
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Components/Widget.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "FGHUD.h"
#include "FGInputLibrary.h"
#include "FGPlayerControllerBase.h"
#include "GameFramework/PlayerController.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "UI/FGGameUI.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Notifications/SProgressBar.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SNullWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#endif

namespace
{
TWeakObjectPtr<UClass> GCachedAxeNoiseClass;
bool GbAxeHooksInstalled = false;
FDelegateHandle GRemoveCollateralFoliageHandle;

constexpr float kChopSwingIntervalSeconds = 0.55f;
constexpr float kChopImpactDelaySeconds = 0.16f;
constexpr float kChopMemoryDecaySeconds = 6.0f;
constexpr float kAxeChopReachCm = 520.0f;
constexpr float kAxeSweepReachCm = 400.0f;
constexpr float kAxeSweepRadiusCm = 35.0f;
constexpr int32 kChopsToFellTree = 3;
constexpr int32 kChopsToClearBush = 1;
constexpr float kImpactFlashDurationSeconds = 0.18f;
constexpr float kFelledFlashDurationSeconds = 0.42f;

bool IsChoppingState(const EFGChainsawState State)
{
	return State == EFGChainsawState::Sawing || State == EFGChainsawState::Engaged;
}

#if !UE_SERVER
TWeakObjectPtr<UStaticMesh> GCachedAxeMesh;
TWeakObjectPtr<UAnimMontage> GCachedEquipMontage1P;
TWeakObjectPtr<UAnimMontage> GCachedEquipMontage3P;
TWeakObjectPtr<UAnimMontage> GCachedChopMontage1P;
TWeakObjectPtr<UAnimMontage> GCachedChopMontage3PA;
TWeakObjectPtr<UAnimMontage> GCachedChopMontage3PB;
TWeakObjectPtr<UFont> GCachedAxeHUDFont;

constexpr float kChopBlendOutSeconds = 0.15f;
constexpr float kHoverProbeIntervalSeconds = 0.05f;
constexpr float kKeyBindRefreshIntervalSeconds = 1.0f;

template <typename AssetType>
AssetType* LoadAndKeepAsset(TWeakObjectPtr<AssetType>& Cache, const TCHAR* AssetPath)
{
	if (Cache.IsValid())
	{
		return Cache.Get();
	}
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return nullptr;
	}
	AssetType* Loaded = LoadObject<AssetType>(nullptr, AssetPath);
	if (IsValid(Loaded))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		Cache = Loaded;
	}
	return Loaded;
}

FSlateFontInfo MakeAxeHUDFont(const float Size, const FName TypefaceName, const bool bDarkText = false)
{
	UFont* FontObj = GCachedAxeHUDFont.Get();
	if (!IsValid(FontObj) && !IsRunningDedicatedServer() && !IsRunningCommandlet())
	{
		const FString DefaultFontPath = UWidget::GetDefaultFontName();
		if (!DefaultFontPath.IsEmpty())
		{
			FontObj = LoadObject<UFont>(nullptr, *DefaultFontPath);
		}
		if (!IsValid(FontObj))
		{
			FontObj = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		}
		if (!IsValid(FontObj) && GEngine != nullptr)
		{
			FontObj = GEngine->GetMediumFont();
		}
		if (IsValid(FontObj))
		{
			FFantisFactoryModule::KeepAssetAlive(FontObj);
			GCachedAxeHUDFont = FontObj;
		}
	}

	const FFontOutlineSettings OutlineSettings = bDarkText
		? FFontOutlineSettings::NoOutline
		: FFontOutlineSettings(1, FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));

	if (IsValid(FontObj))
	{
		return FSlateFontInfo(FontObj, Size, TypefaceName, OutlineSettings);
	}
	return FCoreStyle::GetDefaultFontStyle(TypefaceName, Size, OutlineSettings);
}
#endif
} // namespace

#if !UE_SERVER
struct FAxeHUDViewState
{
	bool bRootVisible = false;
	bool bShowCenterCard = false;
	bool bShowIdleHint = false;
	bool bShowProgressBar = false;
	bool bShowThreeSegments = false;
	bool bShowCounter = false;
	bool bHoldingPrimary = false;
	bool bFelledFlash = false;
	bool bMutedActionText = false;
	float ImpactFlashAlpha = 0.0f;
	float IdlePulseAlpha = 0.0f;
	float Progress = 0.0f;
	FText KeyPromptText;
	FText ActionLabelText;
	FText CounterText;
};

class SFFWoodcuttersAxeHUD : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFFWoodcuttersAxeHUD) {}
	SLATE_END_ARGS()

	SFFWoodcuttersAxeHUD()
		: CenterCardBrush(FLinearColor(0.169f, 0.094f, 0.063f, 0.94f), 8.0f, FLinearColor(0.710f, 0.537f, 0.220f, 0.95f), 2.0f)
		, CenterCardActiveBrush(FLinearColor(0.169f, 0.094f, 0.063f, 0.96f), 8.0f, FLinearColor(0.220f, 0.894f, 1.0f, 0.98f), 2.2f)
		, CenterCardFelledBrush(FLinearColor(0.290f, 0.180f, 0.106f, 0.96f), 8.0f, FLinearColor(0.878f, 0.706f, 0.345f, 0.98f), 2.2f)
		, KeycapIdleBrush(FLinearColor(0.169f, 0.094f, 0.063f, 0.95f), 4.0f, FLinearColor(0.710f, 0.537f, 0.220f, 0.95f), 1.6f)
		, KeycapActiveBrush(FLinearColor(0.878f, 0.706f, 0.345f, 0.98f), 4.0f, FLinearColor(0.220f, 0.894f, 1.0f, 1.0f), 1.8f)
		, IdlePillBrush(FLinearColor(0.169f, 0.094f, 0.063f, 0.84f), 6.0f, FLinearColor(0.710f, 0.537f, 0.220f, 0.75f), 1.4f)
		, IdleKeycapBrush(FLinearColor(0.290f, 0.180f, 0.106f, 0.92f), 3.0f, FLinearColor(0.710f, 0.537f, 0.220f, 0.90f), 1.4f)
		, TrackFrameBrush(FLinearColor(0.060f, 0.039f, 0.031f, 0.96f), 4.0f, FLinearColor(0.710f, 0.537f, 0.220f, 0.90f), 1.5f)
		, TrackBgBrush(FLinearColor(0.05f, 0.045f, 0.04f, 0.90f))
		, TrackFillBrush(FLinearColor::White)
		, SegmentDividerBrush(FLinearColor(0.04f, 0.035f, 0.03f, 0.92f))
	{
		ChopProgressStyle.SetBackgroundImage(TrackBgBrush);
		ChopProgressStyle.SetFillImage(TrackFillBrush);
	}

	void Construct(const FArguments& InArgs)
	{
		const FSlateFontInfo KeycapFont = MakeAxeHUDFont(11.0f, FName(TEXT("Bold")), false);
		const FSlateFontInfo ActionFont = MakeAxeHUDFont(12.0f, FName(TEXT("Bold")), false);
		const FSlateFontInfo CounterFont = MakeAxeHUDFont(11.5f, FName(TEXT("Bold")), false);
		const FSlateFontInfo IdleLabelFont = MakeAxeHUDFont(10.0f, FName(TEXT("Regular")), false);
		const FSlateFontInfo IdleBoldFont = MakeAxeHUDFont(10.0f, FName(TEXT("Bold")), false);

		ChildSlot
		[
			SNew(SOverlay)
			.Visibility(EVisibility::HitTestInvisible)

			+ SOverlay::Slot()
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			.Padding(FMargin(0.0f, 118.0f, 0.0f, 0.0f))
			[
				SAssignNew(CenterCardBorder, SBorder)
				.BorderImage(&CenterCardBrush)
				.Padding(FMargin(12.0f, 8.0f))
				.Visibility(EVisibility::Collapsed)
				[
					SNew(SVerticalBox)

					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SHorizontalBox)

						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						[
							SAssignNew(KeycapBorder, SBorder)
							.BorderImage(&KeycapIdleBrush)
							.Padding(FMargin(8.0f, 3.0f))
							[
								SAssignNew(KeycapText, STextBlock)
								.Font(KeycapFont)
								.ColorAndOpacity(FLinearColor(1.0f, 0.82f, 0.42f, 1.0f))
								.Text(FText::FromString(TEXT("HOLD LMB")))
							]
						]

						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						.Padding(FMargin(10.0f, 0.0f, 0.0f, 0.0f))
						[
							SAssignNew(ActionText, STextBlock)
							.Font(ActionFont)
							.ColorAndOpacity(FLinearColor(0.973f, 0.949f, 0.910f, 1.0f))
							.Text(FText::FromString(TEXT("TO CHOP TREE")))
						]

						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						.Padding(FMargin(12.0f, 0.0f, 0.0f, 0.0f))
						[
							SAssignNew(CounterText, STextBlock)
							.Font(CounterFont)
							.ColorAndOpacity(FLinearColor(0.961f, 0.757f, 0.361f, 1.0f))
							.Text(FText::FromString(TEXT("0 / 3")))
						]
					]

					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SAssignNew(ProgressBarContainer, SBox)
						.Padding(FMargin(0.0f, 7.0f, 0.0f, 0.0f))
						.Visibility(EVisibility::Collapsed)
						[
							SNew(SBox)
							.WidthOverride(244.0f)
							.HeightOverride(12.0f)
							[
								SNew(SBorder)
								.BorderImage(&TrackFrameBrush)
								.Padding(FMargin(1.5f))
								[
									SNew(SOverlay)

									+ SOverlay::Slot()
									[
										SAssignNew(ChopProgressBar, SProgressBar)
										.Style(&ChopProgressStyle)
										.BackgroundImage(&TrackBgBrush)
										.FillImage(&TrackFillBrush)
										.BarFillType(EProgressBarFillType::LeftToRight)
										.BarFillStyle(EProgressBarFillStyle::Scale)
										.Percent(0.0f)
									]

									+ SOverlay::Slot()
									[
										SAssignNew(SegmentDividersBox, SHorizontalBox)
										.Visibility(EVisibility::Collapsed)

										+ SHorizontalBox::Slot()
										.FillWidth(1.0f)
										[
											SNullWidget::NullWidget
										]

										+ SHorizontalBox::Slot()
										.AutoWidth()
										[
											SNew(SBox)
											.WidthOverride(2.0f)
											[
												SNew(SBorder)
												.BorderImage(&SegmentDividerBrush)
											]
										]

										+ SHorizontalBox::Slot()
										.FillWidth(1.0f)
										[
											SNullWidget::NullWidget
										]

										+ SHorizontalBox::Slot()
										.AutoWidth()
										[
											SNew(SBox)
											.WidthOverride(2.0f)
											[
												SNew(SBorder)
												.BorderImage(&SegmentDividerBrush)
											]
										]

										+ SHorizontalBox::Slot()
										.FillWidth(1.0f)
										[
											SNullWidget::NullWidget
										]
									]
								]
							]
						]
					]
				]
			]

			+ SOverlay::Slot()
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Bottom)
			.Padding(FMargin(0.0f, 0.0f, 0.0f, 132.0f))
			[
				SAssignNew(IdleHintBorder, SBorder)
				.BorderImage(&IdlePillBrush)
				.Padding(FMargin(10.0f, 5.0f))
				.Visibility(EVisibility::Collapsed)
				[
					SNew(SHorizontalBox)

					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					[
						SNew(STextBlock)
						.Font(IdleLabelFont)
						.ColorAndOpacity(FLinearColor(0.788f, 0.745f, 0.690f, 1.0f))
						.Text(FText::FromString(TEXT("WOODCUTTER'S AXE")))
					]

					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					.Padding(FMargin(8.0f, 0.0f))
					[
						SNew(SBorder)
						.BorderImage(&IdleKeycapBrush)
						.Padding(FMargin(6.0f, 1.5f))
						[
							SAssignNew(IdleKeyText, STextBlock)
							.Font(IdleBoldFont)
							.ColorAndOpacity(FLinearColor(0.961f, 0.725f, 0.318f, 1.0f))
							.Text(FText::FromString(TEXT("HOLD LMB")))
						]
					]

					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					[
						SNew(STextBlock)
						.Font(IdleBoldFont)
						.ColorAndOpacity(FLinearColor(0.929f, 0.902f, 0.863f, 1.0f))
						.Text(FText::FromString(TEXT("CHOP TREES & BRUSH")))
					]
				]
			]
		];

		SetVisibility(EVisibility::Collapsed);
	}

	void ApplyState(const FAxeHUDViewState& InState)
	{
		SetVisibility(InState.bRootVisible ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
		if (!InState.bRootVisible)
		{
			return;
		}

		if (IdleKeyText.IsValid())
		{
			IdleKeyText->SetText(InState.KeyPromptText);
		}

		if (IdleHintBorder.IsValid())
		{
			const bool bShowIdle = !InState.bShowCenterCard && InState.bShowIdleHint;
			IdleHintBorder->SetVisibility(bShowIdle ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
		}

		if (CenterCardBorder.IsValid())
		{
			CenterCardBorder->SetVisibility(InState.bShowCenterCard ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
			if (InState.bShowCenterCard)
			{
				const FSlateBrush* SelectedCardBrush = &CenterCardBrush;
				if (InState.bFelledFlash)
				{
					SelectedCardBrush = &CenterCardFelledBrush;
				}
				else if (InState.bHoldingPrimary)
				{
					SelectedCardBrush = &CenterCardActiveBrush;
				}
				CenterCardBorder->SetBorderImage(SelectedCardBrush);
			}
		}

		if (!InState.bShowCenterCard)
		{
			return;
		}

		if (KeycapBorder.IsValid())
		{
			KeycapBorder->SetBorderImage(InState.bHoldingPrimary ? &KeycapActiveBrush : &KeycapIdleBrush);
			KeycapBorder->SetBorderBackgroundColor(InState.bHoldingPrimary
				? FLinearColor::White
				: FLinearColor(1.0f, 1.0f, 1.0f, 0.80f + 0.20f * InState.IdlePulseAlpha));
		}

		if (KeycapText.IsValid())
		{
			KeycapText->SetText(InState.KeyPromptText);
			if (bLastKeycapDarkText != InState.bHoldingPrimary)
			{
				bLastKeycapDarkText = InState.bHoldingPrimary;
				KeycapText->SetFont(MakeAxeHUDFont(11.0f, FName(TEXT("Bold")), bLastKeycapDarkText));
			}
			KeycapText->SetColorAndOpacity(InState.bHoldingPrimary
				? FLinearColor(0.08f, 0.06f, 0.04f, 1.0f)
				: FLinearColor(1.0f, 0.82f, 0.42f, 1.0f));
		}

		if (ActionText.IsValid())
		{
			ActionText->SetText(InState.ActionLabelText);
			FLinearColor ActionColor(0.973f, 0.949f, 0.910f, 1.0f);
			if (InState.bFelledFlash)
			{
				ActionColor = FLinearColor(0.608f, 0.890f, 0.408f, 1.0f);
			}
			else if (InState.bMutedActionText)
			{
				ActionColor = FLinearColor(0.761f, 0.722f, 0.667f, 1.0f);
			}
			ActionText->SetColorAndOpacity(ActionColor);
		}

		if (CounterText.IsValid())
		{
			CounterText->SetVisibility(InState.bShowCounter ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
			if (InState.bShowCounter)
			{
				CounterText->SetText(InState.CounterText);
				CounterText->SetColorAndOpacity(InState.bFelledFlash
					? FLinearColor(0.608f, 0.890f, 0.408f, 1.0f)
					: FLinearColor(0.961f, 0.757f, 0.361f, 1.0f));
			}
		}

		if (ProgressBarContainer.IsValid())
		{
			ProgressBarContainer->SetVisibility(InState.bShowProgressBar ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
		}

		if (SegmentDividersBox.IsValid())
		{
			SegmentDividersBox->SetVisibility(InState.bShowThreeSegments ? EVisibility::HitTestInvisible : EVisibility::Collapsed);
		}

		if (ChopProgressBar.IsValid() && InState.bShowProgressBar)
		{
			ChopProgressBar->SetPercent(TOptional<float>(FMath::Clamp(InState.Progress, 0.0f, 1.0f)));
			const FLinearColor BarFillColor = InState.bFelledFlash
				? FLinearColor(0.549f, 0.878f, 0.353f, 1.0f)
				: FMath::Lerp(
					FLinearColor(0.949f, 0.600f, 0.180f, 1.0f),
					FLinearColor(1.000f, 0.878f, 0.478f, 1.0f),
					FMath::Clamp(InState.ImpactFlashAlpha, 0.0f, 1.0f));
			ChopProgressBar->SetFillColorAndOpacity(BarFillColor);
		}
	}

private:
	FSlateRoundedBoxBrush CenterCardBrush;
	FSlateRoundedBoxBrush CenterCardActiveBrush;
	FSlateRoundedBoxBrush CenterCardFelledBrush;
	FSlateRoundedBoxBrush KeycapIdleBrush;
	FSlateRoundedBoxBrush KeycapActiveBrush;
	FSlateRoundedBoxBrush IdlePillBrush;
	FSlateRoundedBoxBrush IdleKeycapBrush;
	FSlateRoundedBoxBrush TrackFrameBrush;
	FSlateColorBrush TrackBgBrush;
	FSlateColorBrush TrackFillBrush;
	FSlateColorBrush SegmentDividerBrush;
	FProgressBarStyle ChopProgressStyle;

	TSharedPtr<SBorder> CenterCardBorder;
	TSharedPtr<SBorder> KeycapBorder;
	TSharedPtr<STextBlock> KeycapText;
	TSharedPtr<STextBlock> ActionText;
	TSharedPtr<STextBlock> CounterText;
	TSharedPtr<SBox> ProgressBarContainer;
	TSharedPtr<SProgressBar> ChopProgressBar;
	TSharedPtr<SHorizontalBox> SegmentDividersBox;
	TSharedPtr<SBorder> IdleHintBorder;
	TSharedPtr<STextBlock> IdleKeyText;

	bool bLastKeycapDarkText = false;
};
#endif

bool AFFWoodcuttersAxe::FChopTarget::IsValid() const
{
	if (AActor* Actor = ChainsawableActor.Get())
	{
		return ::IsValid(Actor);
	}
	if (UHierarchicalInstancedStaticMeshComponent* HISM = FoliageHISM.Get())
	{
		return ::IsValid(HISM) && InstanceId >= 0 && InstanceId < HISM->GetInstanceCount();
	}
	return false;
}

bool AFFWoodcuttersAxe::FChopTarget::MatchesTarget(const FChopTarget& Other) const
{
	if (!IsValid() || !Other.IsValid())
	{
		return false;
	}
	if (ChainsawableActor.IsValid() || Other.ChainsawableActor.IsValid())
	{
		return ChainsawableActor.Get() != nullptr && ChainsawableActor.Get() == Other.ChainsawableActor.Get();
	}
	return FoliageHISM.Get() != nullptr
		&& FoliageHISM.Get() == Other.FoliageHISM.Get()
		&& InstanceId == Other.InstanceId;
}

void AFFWoodcuttersAxe::FChopTarget::Reset()
{
	FoliageHISM.Reset();
	InstanceId = INDEX_NONE;
	ChainsawableActor.Reset();
	ImpactLocation = FVector::ZeroVector;
	bIsSmallPickupable = false;
}

AFFWoodcuttersAxe::AFFWoodcuttersAxe()
{
	if (!RootComponent)
	{
		RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("RootComponent"));
	}

	AxeMeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AxeMesh"));
	AxeMeshComponent->SetupAttachment(RootComponent);
	AxeMeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AxeMeshComponent->SetGenerateOverlapEvents(false);
	AxeMeshComponent->SetRelativeLocation(FVector::ZeroVector);
	AxeMeshComponent->SetRelativeRotation(FRotator::ZeroRotator);

	mEquipmentSlot = EEquipmentSlot::ES_ARMS;
	mAttachSocket = FName(TEXT("hand_rSocket"));
	mArmAnimation = EArmEquipment::AE_StunSpear;
	mDefaultEquipmentActions = static_cast<uint8>(EDefaultEquipmentAction::PrimaryFire);
	mNeedsDefaultEquipmentMappingContext = true;

	mSawDownTreeTime = 1.65f;
	mCollateralPickupRadius = 0.0f;
	mIsAOEOn = false;

	EnforceFuelFreeState();
}

void AFFWoodcuttersAxe::EnforceFuelFreeState()
{
	mFuelClass = nullptr;
	mEnergyConsumption = 0.0f;
	mCollateralPickupRadius = 0.0f;
	if (HasAuthority() || HasAnyFlags(RF_ClassDefaultObject))
	{
		mEnergyStored = 100.0f;
		mIsAOEOn = false;
	}
}

void AFFWoodcuttersAxe::AddEquipmentActionBindings()
{
	// Skip AFGChainsaw::AddEquipmentActionBindings() so the chainsaw AoE toggle
	// input is never bound on the single-target Woodcutter's Axe.
	AFGEquipment::AddEquipmentActionBindings();
}

void AFFWoodcuttersAxe::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || GbAxeHooksInstalled)
	{
		return;
	}
	GbAxeHooksInstalled = true;

	// Cancel AFGChainsaw::RemoveCollateralFoliage for AFFWoodcuttersAxe so chopping
	// a tree or bush never clears adjacent foliage (even overlapping bounds at radius 0),
	// reserving area-of-effect clearing exclusively for the Tier 3 Steam Timber Saw.
	GRemoveCollateralFoliageHandle = SUBSCRIBE_METHOD(
		AFGChainsaw::RemoveCollateralFoliage,
		[](auto& Scope, AFGChainsaw* Self, AFGFoliageRemovalSubsystem* /*RemovalSubsystem*/, const FVector& /*Location*/)
		{
			if (IsValid(Self) && Self->IsA<AFFWoodcuttersAxe>())
			{
				Scope.Cancel();
			}
		});

	UE_LOG(LogFantisFactory, Log, TEXT("AFFWoodcuttersAxe: Installed single-target foliage harvest hook."));
}

void AFFWoodcuttersAxe::UninstallRuntimeHooks()
{
	if (!GbAxeHooksInstalled)
	{
		return;
	}
	GbAxeHooksInstalled = false;

	if (GRemoveCollateralFoliageHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGChainsaw::RemoveCollateralFoliage, GRemoveCollateralFoliageHandle);
		GRemoveCollateralFoliageHandle.Reset();
	}
}

void AFFWoodcuttersAxe::EnsureNoiseClassLoaded()
{
	if (IsRunningCommandlet() || IsValid(mChainsawNoise))
	{
		return;
	}

	if (GCachedAxeNoiseClass.IsValid())
	{
		mChainsawNoise = GCachedAxeNoiseClass.Get();
		return;
	}

	static const TCHAR* NoiseClassPath =
		TEXT("/Game/FactoryGame/-Shared/Blueprint/NoiseTypes/Equipment/Noise_StunSpear.Noise_StunSpear_C");
	if (UClass* LoadedNoiseClass = LoadClass<UFGNoise>(nullptr, NoiseClassPath))
	{
		FFantisFactoryModule::KeepAssetAlive(LoadedNoiseClass);
		GCachedAxeNoiseClass = LoadedNoiseClass;
		mChainsawNoise = LoadedNoiseClass;
	}
}

void AFFWoodcuttersAxe::EnsureAxeMeshLoaded()
{
	EnsureNoiseClassLoaded();
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	if (!IsValid(AxeMeshComponent) || IsValid(AxeMeshComponent->GetStaticMesh()))
	{
		return;
	}

	static const TCHAR* AxeMeshPath =
		TEXT("/FantisFactory/Tier00/Equipment/SM_FF_WoodcuttersAxe.SM_FF_WoodcuttersAxe");
	if (UStaticMesh* Mesh = LoadAndKeepAsset(GCachedAxeMesh, AxeMeshPath))
	{
		for (const FStaticMaterial& MatSlot : Mesh->GetStaticMaterials())
		{
			FFantisFactoryModule::KeepAssetAlive(MatSlot.MaterialInterface);
		}
		AxeMeshComponent->SetStaticMesh(Mesh);
	}
#endif
}

void AFFWoodcuttersAxe::BeginPlay()
{
	Super::BeginPlay();
	EnforceFuelFreeState();
	EnsureNoiseClassLoaded();
	EnsureAxeMeshLoaded();
}

void AFFWoodcuttersAxe::Equip(AFGCharacterPlayer* character)
{
	bEquipmentVisible = true;
	HoveredChopTarget.Reset();
	HoverProbeTimer = 0.0f;
	DisplayedChopProgress = 0.0f;
	ImpactFlashTimer = 0.0f;
	FelledFlashTimer = 0.0f;
	EnforceFuelFreeState();
	EnsureNoiseClassLoaded();
	EnsureAxeMeshLoaded();
	Super::Equip(character);
#if !UE_SERVER
	EnsureAxeHUDCreated();
#endif
}

void AFFWoodcuttersAxe::UnEquip()
{
#if !UE_SERVER
	if (bPlayUnequipSfxOnce)
	{
		bPlayUnequipSfxOnce = false;
		PlayAxeOneShot(TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_Unequip_01.SW_FF_Axe_Unequip_01"), 0.85f, FMath::FRandRange(0.96f, 1.04f));
	}
#endif
	ResetTransientChopState();
	Super::UnEquip();
}

void AFFWoodcuttersAxe::DisableEquipment()
{
	bPlayUnequipSfxOnce = false;
	ResetTransientChopState();
	Super::DisableEquipment();
}

void AFFWoodcuttersAxe::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	bPlayUnequipSfxOnce = false;
	ResetTransientChopState();
	Super::EndPlay(EndPlayReason);
}

void AFFWoodcuttersAxe::LoadFromItemState_Implementation(const FFGDynamicStruct& itemState)
{
	Super::LoadFromItemState_Implementation(itemState);
	EnforceFuelFreeState();
}

void AFFWoodcuttersAxe::WasEquipped_Implementation()
{
	Super::WasEquipped_Implementation();

#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}

	EnsureAxeHUDCreated();
	bPlayUnequipSfxOnce = true;

	static const TCHAR* kEquipSounds[] = {
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_Equip_01.SW_FF_Axe_Equip_01"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_Equip_02.SW_FF_Axe_Equip_02"),
	};
	PlayAxeOneShot(kEquipSounds[FMath::RandRange(0, 1)], 0.90f, FMath::FRandRange(0.96f, 1.04f));

	UAnimMontage* Equip1P = LoadAndKeepAsset(
		GCachedEquipMontage1P,
		TEXT("/Game/FactoryGame/Character/Player/Animation/FirstPerson/StunSpearEquip_01_Montage.StunSpearEquip_01_Montage"));
	UAnimMontage* Equip3P = LoadAndKeepAsset(
		GCachedEquipMontage3P,
		TEXT("/Game/FactoryGame/Character/Player/Animation/ThirdPerson/StunSpearEquip_02_Montage.StunSpearEquip_02_Montage"));

	if (IsValid(Equip1P) || IsValid(Equip3P))
	{
		FFGEquipmentMontage EquipMontage;
		EquipMontage.Montage_1P = Equip1P;
		EquipMontage.Montage_3P = Equip3P;
		PlayEquipmentMontage(EquipMontage);
	}
#endif
}

void AFFWoodcuttersAxe::SetEquipmentVisibility_Implementation(bool bNewEquipmentVisible)
{
	Super::SetEquipmentVisibility_Implementation(bNewEquipmentVisible);
	bEquipmentVisible = bNewEquipmentVisible;
	if (IsValid(AxeMeshComponent))
	{
		AxeMeshComponent->SetVisibility(bNewEquipmentVisible, true);
	}
#if !UE_SERVER
	if (!bEquipmentVisible && AxeHUDWidget.IsValid() && !IsRunningDedicatedServer() && !IsRunningCommandlet())
	{
		UpdateAxeHUD(0.0f);
	}
#endif
}

bool AFFWoodcuttersAxe::IsSpinningUpTransitionFinished_Implementation() const
{
	return true;
}

void AFFWoodcuttersAxe::HandleDefaultEquipmentActionEvent(
	const EDefaultEquipmentAction action,
	const EDefaultEquipmentActionEvent actionEvent)
{
	Super::HandleDefaultEquipmentActionEvent(action, actionEvent);

	if (action == EDefaultEquipmentAction::PrimaryFire && IsLocalInstigator())
	{
		if (actionEvent == EDefaultEquipmentActionEvent::Pressed)
		{
			bPrimaryFireHeld = true;
			TryStartChopSwing();
		}
		else if (actionEvent == EDefaultEquipmentActionEvent::Released)
		{
			bPrimaryFireHeld = false;
		}
	}
}

void AFFWoodcuttersAxe::OnChainsawStateTransition_Implementation(const EFGChainsawState oldState)
{
	Super::OnChainsawStateTransition_Implementation(oldState);

#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || IsLocalInstigator())
	{
		return;
	}

	const bool bWasChopping = IsChoppingState(oldState);
	const bool bIsChopping = IsChoppingState(GetChainsawState());
	if (!bWasChopping && bIsChopping)
	{
		RemoteChopSwingTimer = kChopSwingIntervalSeconds;
		PlayChopMontage();
	}
	else if (bWasChopping && !bIsChopping)
	{
		RemoteChopSwingTimer = 0.0f;
		StopChopMontage();
	}
#endif
}

void AFFWoodcuttersAxe::ResetTrackedChopTarget()
{
	TrackedChopTarget.Reset();
	TrackedChopHits = 0;
	TrackedChopMemoryTimer = 0.0f;
}

void AFFWoodcuttersAxe::ResetTransientChopState()
{
	bPrimaryFireHeld = false;
	bPendingChopImpact = false;
	PendingChopImpactTimer = 0.0f;
	ChopCooldownRemaining = 0.0f;
	RemoteChopSwingTimer = 0.0f;
	SwingStartTarget.Reset();
	ResetTrackedChopTarget();
	HoveredChopTarget.Reset();
	HoverProbeTimer = 0.0f;
	DisplayedChopProgress = 0.0f;
	ImpactFlashTimer = 0.0f;
	FelledFlashTimer = 0.0f;
	StopChopMontage();
#if !UE_SERVER
	RemoveAxeHUD();
#endif
}

void AFFWoodcuttersAxe::TryStartChopSwing()
{
	if (!IsEquipped() || !IsLocalInstigator() || ChopCooldownRemaining > 0.0f)
	{
		return;
	}

	ChopCooldownRemaining = kChopSwingIntervalSeconds;
	bPendingChopImpact = true;
	PendingChopImpactTimer = kChopImpactDelaySeconds;
	SwingStartTarget.Reset();
	FindChopTarget(SwingStartTarget);
	PlayChopMontage();
}

bool AFFWoodcuttersAxe::FindChopTarget(FChopTarget& OutTarget) const
{
	OutTarget.Reset();

	AFGCharacterPlayer* Player = GetInstigatorCharacter();
	UWorld* World = GetWorld();
	if (!IsValid(Player) || !IsValid(World))
	{
		return false;
	}

	// Priority 1: Player's current orange-outlined chainsaw/use target
	if (FUseState* UseState = Player->GetCachedUseState())
	{
		if (UPrimitiveComponent* UseComp = UseState->UseComponent.Get())
		{
			if (AActor* UseOwner = UseComp->GetOwner())
			{
				if (IsValid(UseOwner)
					&& UseOwner->Implements<UFGChainsawableInterface>()
					&& IFGChainsawableInterface::Execute_IsChainsawable(UseOwner))
				{
					OutTarget.ChainsawableActor = UseOwner;
					OutTarget.ImpactLocation = UseState->UseLocation;
					return true;
				}
			}

			if (UHierarchicalInstancedStaticMeshComponent* UseHISM = Cast<UHierarchicalInstancedStaticMeshComponent>(UseComp))
			{
				if (AFGFoliageRemovalSubsystem::HasIdentifier(UseHISM, UFGFoliageIdentifier_Chainsawable::StaticClass()))
				{
					if (AFGFoliagePickup* PickupProxy = Player->GetFoliagePickupProxy())
					{
						UHierarchicalInstancedStaticMeshComponent* ProxyHISM = PickupProxy->GetPickupComponent().Get();
						const int32 ProxyIdx = PickupProxy->GetPickupInstance();
						if (IsValid(ProxyHISM)
							&& ProxyIdx >= 0
							&& ProxyIdx < ProxyHISM->GetInstanceCount()
							&& AFGFoliageRemovalSubsystem::HasIdentifier(ProxyHISM, UFGFoliageIdentifier_Chainsawable::StaticClass()))
						{
							OutTarget.FoliageHISM = ProxyHISM;
							OutTarget.InstanceId = ProxyIdx;
							OutTarget.ImpactLocation = UseState->UseLocation;
							OutTarget.bIsSmallPickupable = false;
							return true;
						}
					}
				}
			}
		}
	}

	FVector EyeLoc = FVector::ZeroVector;
	FRotator EyeRot = FRotator::ZeroRotator;
	Player->GetActorEyesViewPoint(EyeLoc, EyeRot);
	const FVector EyeDir = EyeRot.Vector();

	auto TryExtractFromHits = [](const TArray<FHitResult>& Hits, FChopTarget& Out) -> bool
	{
		for (const FHitResult& Hit : Hits)
		{
			if (AActor* HitActor = Hit.GetActor())
			{
				if (IsValid(HitActor)
					&& HitActor->Implements<UFGChainsawableInterface>()
					&& IFGChainsawableInterface::Execute_IsChainsawable(HitActor))
				{
					Out.ChainsawableActor = HitActor;
					Out.ImpactLocation = Hit.ImpactPoint;
					return true;
				}
			}

			if (UHierarchicalInstancedStaticMeshComponent* HitHISM = Cast<UHierarchicalInstancedStaticMeshComponent>(Hit.GetComponent()))
			{
				if (Hit.Item >= 0 && Hit.Item < HitHISM->GetInstanceCount())
				{
					if (AFGFoliageRemovalSubsystem::HasIdentifier(HitHISM, UFGFoliageIdentifier_Chainsawable::StaticClass()))
					{
						Out.FoliageHISM = HitHISM;
						Out.InstanceId = Hit.Item;
						Out.ImpactLocation = Hit.ImpactPoint;
						Out.bIsSmallPickupable = false;
						return true;
					}
					if (AFGFoliageRemovalSubsystem::HasIdentifier(HitHISM, UFGFoliageIdentifier_Pickupable::StaticClass()))
					{
						Out.FoliageHISM = HitHISM;
						Out.InstanceId = Hit.Item;
						Out.ImpactLocation = Hit.ImpactPoint;
						Out.bIsSmallPickupable = true;
						return true;
					}
				}
			}
		}
		return false;
	};

	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(WoodcuttersAxeChop), false, Player);
	QueryParams.AddIgnoredActor(this);

	// Priority 2: Direct forward line trace on ECC_Visibility (check OutHits directly because overlap-only foliage returns false)
	TArray<FHitResult> LineHits;
	World->LineTraceMultiByChannel(LineHits, EyeLoc, EyeLoc + EyeDir * kAxeChopReachCm, ECC_Visibility, QueryParams);
	if (LineHits.Num() > 0 && TryExtractFromHits(LineHits, OutTarget))
	{
		return true;
	}

	// Priority 3: Octree foliage look-at via AFGFoliageRemovalSubsystem
	if (AFGFoliageRemovalSubsystem* FoliageSub = AFGFoliageRemovalSubsystem::Get(World))
	{
		UHierarchicalInstancedStaticMeshComponent* LookHISM = nullptr;
		int32 LookIdx = INDEX_NONE;
		FVector LookLoc = FVector::ZeroVector;
		if (FoliageSub->GetLookAtFoliage(
			EyeLoc,
			EyeLoc + EyeDir * kAxeChopReachCm,
			UFGFoliageIdentifier_Chainsawable::StaticClass(),
			LookHISM,
			LookIdx,
			LookLoc)
			&& IsValid(LookHISM)
			&& LookIdx >= 0
			&& LookIdx < LookHISM->GetInstanceCount())
		{
			OutTarget.FoliageHISM = LookHISM;
			OutTarget.InstanceId = LookIdx;
			OutTarget.ImpactLocation = LookLoc;
			OutTarget.bIsSmallPickupable = false;
			return true;
		}

		LookHISM = nullptr;
		LookIdx = INDEX_NONE;
		LookLoc = FVector::ZeroVector;
		if (FoliageSub->GetLookAtFoliage(
			EyeLoc,
			EyeLoc + EyeDir * kAxeChopReachCm,
			UFGFoliageIdentifier_Pickupable::StaticClass(),
			LookHISM,
			LookIdx,
			LookLoc)
			&& IsValid(LookHISM)
			&& LookIdx >= 0
			&& LookIdx < LookHISM->GetInstanceCount())
		{
			OutTarget.FoliageHISM = LookHISM;
			OutTarget.InstanceId = LookIdx;
			OutTarget.ImpactLocation = LookLoc;
			OutTarget.bIsSmallPickupable = true;
			return true;
		}
	}

	// Priority 4: Compact melee blade sweep on ECC_Visibility (check OutHits directly for overlap-only foliage)
	TArray<FHitResult> SweepHits;
	World->SweepMultiByChannel(
		SweepHits,
		EyeLoc,
		EyeLoc + EyeDir * kAxeSweepReachCm,
		FQuat::Identity,
		ECC_Visibility,
		FCollisionShape::MakeSphere(kAxeSweepRadiusCm),
		QueryParams);
	if (SweepHits.Num() > 0 && TryExtractFromHits(SweepHits, OutTarget))
	{
		return true;
	}

	return false;
}

void AFFWoodcuttersAxe::ApplyChopImpact()
{
	FChopTarget Target;
	if (!FindChopTarget(Target) && SwingStartTarget.IsValid())
	{
		if (AFGCharacterPlayer* Player = GetInstigatorCharacter())
		{
			FVector EyeLoc = FVector::ZeroVector;
			FRotator EyeRot = FRotator::ZeroRotator;
			Player->GetActorEyesViewPoint(EyeLoc, EyeRot);
			const float MaxDistSq = FMath::Square(kAxeChopReachCm + 120.0f);

			if (AActor* StartActor = SwingStartTarget.ChainsawableActor.Get())
			{
				if (IsValid(StartActor) && FVector::DistSquared(EyeLoc, StartActor->GetActorLocation()) <= MaxDistSq)
				{
					Target = SwingStartTarget;
				}
			}
			else if (UHierarchicalInstancedStaticMeshComponent* StartHISM = SwingStartTarget.FoliageHISM.Get())
			{
				FTransform StartInstXform = FTransform::Identity;
				if (IsValid(StartHISM)
					&& SwingStartTarget.InstanceId >= 0
					&& SwingStartTarget.InstanceId < StartHISM->GetInstanceCount()
					&& StartHISM->GetInstanceTransform(SwingStartTarget.InstanceId, StartInstXform, true)
					&& FVector::DistSquared(EyeLoc, StartInstXform.GetLocation()) <= MaxDistSq)
				{
					Target = SwingStartTarget;
				}
			}
		}
	}
	SwingStartTarget.Reset();

	if (!Target.IsValid())
	{
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && !IsRunningCommandlet())
		{
			if (AFGCharacterPlayer* Player = GetInstigatorCharacter())
			{
				if (UWorld* World = GetWorld())
				{
					FVector EyeLoc = FVector::ZeroVector;
					FRotator EyeRot = FRotator::ZeroRotator;
					Player->GetActorEyesViewPoint(EyeLoc, EyeRot);
					const FVector EndLoc = EyeLoc + EyeRot.Vector() * kAxeChopReachCm;
					FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(WoodcuttersAxeStoneMiss), false, Player);
					FHitResult MissHit;
					if (World->LineTraceSingleByChannel(MissHit, EyeLoc, EndLoc, ECC_Visibility, QueryParams) && MissHit.bBlockingHit)
					{
						FFantisAudioPatcher::PlayOneShotAtLocation(
							World,
							TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_HitStone_01.SW_FF_Axe_HitStone_01"),
							MissHit.ImpactPoint,
							EFantisAudioBus::Chainsaw,
							EFantisAttenuationPreset::MachineSmall,
							0.85f,
							FMath::FRandRange(0.94f, 1.06f));
					}
				}
			}
		}
#endif
		return;
	}

	const int32 RequiredChops = Target.bIsSmallPickupable ? kChopsToClearBush : kChopsToFellTree;
	if (TrackedChopTarget.MatchesTarget(Target))
	{
		++TrackedChopHits;
	}
	else
	{
		TrackedChopTarget = Target;
		TrackedChopHits = 1;
	}
	TrackedChopMemoryTimer = kChopMemoryDecaySeconds;

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !IsRunningCommandlet())
	{
		const FVector AudioLoc = !Target.ImpactLocation.IsNearlyZero()
			? Target.ImpactLocation
			: (IsValid(GetInstigatorCharacter()) ? GetInstigatorCharacter()->GetActorLocation() : GetActorLocation());
		if (Target.bIsSmallPickupable)
		{
			static const TCHAR* kBrushSounds[] = {
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_BrushClear_01.SW_FF_Axe_BrushClear_01"),
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_BrushClear_02.SW_FF_Axe_BrushClear_02"),
			};
			FFantisAudioPatcher::PlayOneShotAtLocation(
				GetWorld(),
				kBrushSounds[FMath::RandRange(0, 1)],
				AudioLoc,
				EFantisAudioBus::Chainsaw,
				EFantisAttenuationPreset::MachineSmall,
				0.92f,
				FMath::FRandRange(0.94f, 1.06f));
		}
		else
		{
			static const TCHAR* kChopSounds[] = {
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_01.SW_FF_Axe_ChopWood_01"),
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_02.SW_FF_Axe_ChopWood_02"),
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_03.SW_FF_Axe_ChopWood_03"),
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_04.SW_FF_Axe_ChopWood_04"),
			};
			const float ChopPitch = FantisAudioCore::ComputeAxeChopPitch(
				TrackedChopHits,
				RequiredChops,
				FMath::FRandRange(-0.04f, 0.04f));
			FFantisAudioPatcher::PlayOneShotAtLocation(
				GetWorld(),
				kChopSounds[FMath::RandRange(0, 3)],
				AudioLoc,
				EFantisAudioBus::Chainsaw,
				EFantisAttenuationPreset::MachineSmall,
				1.0f,
				ChopPitch);

			if (TrackedChopHits >= RequiredChops)
			{
				static const TCHAR* kFellSounds[] = {
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_TreeFell_01.SW_FF_Axe_TreeFell_01"),
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_TreeFell_02.SW_FF_Axe_TreeFell_02"),
				};
				FFantisAudioPatcher::PlayOneShotAtLocation(
					GetWorld(),
					kFellSounds[FMath::RandRange(0, 1)],
					AudioLoc,
					EFantisAudioBus::Chainsaw,
					EFantisAttenuationPreset::MachineMedium,
					1.05f,
					FMath::FRandRange(0.96f, 1.04f));
			}
		}
	}
#endif

	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFWoodcuttersAxe: Chop %d/%d (%s)."),
		TrackedChopHits,
		RequiredChops,
		Target.bIsSmallPickupable ? TEXT("Brush") : TEXT("Tree"));

	if (TrackedChopHits >= RequiredChops)
	{
		if (AActor* ChainsawActor = Target.ChainsawableActor.Get())
		{
			if (IsValid(ChainsawActor) && ChainsawActor->Implements<UFGChainsawableInterface>())
			{
				TScriptInterface<IFGChainsawableInterface> InterfaceTarget(ChainsawActor);
				RemoveChainsawableObject(InterfaceTarget);
			}
		}
		else if (UHierarchicalInstancedStaticMeshComponent* HISM = Target.FoliageHISM.Get())
		{
			if (IsValid(HISM) && Target.InstanceId >= 0 && Target.InstanceId < HISM->GetInstanceCount())
			{
				AFGFoliageRemovalSubsystem* FoliageSub = AFGFoliageRemovalSubsystem::Get(GetWorld());
				FTransform InstanceTransform = FTransform::Identity;
				if (IsValid(FoliageSub) && HISM->GetInstanceTransform(Target.InstanceId, InstanceTransform, true))
				{
					FFoliageInstanceStableId StableId = FoliageSub->GetStableInstanceId(HISM, InstanceTransform);
					if (!StableId)
					{
						StableId = FoliageSub->GetStableInstanceId(HISM, Target.InstanceId);
					}
					if (StableId)
					{
						const FVector EffectLoc = Target.ImpactLocation.IsNearlyZero()
							? InstanceTransform.GetLocation()
							: Target.ImpactLocation;
						mCollateralPickupRadius = 0.0f;
						mIsAOEOn = false;
						RemoveFoliageInstance(StableId, EffectLoc, InstanceTransform);
					}
				}
			}
		}

		mSawingProgress = 0.0f;
		mSawingComponent = nullptr;
		mSawingInstance = INDEX_NONE;
		ResetTrackedChopTarget();
		DisplayedChopProgress = 0.0f;
		HoveredChopTarget.Reset();
		HoverProbeTimer = 0.0f;
		ImpactFlashTimer = 0.0f;
		FelledFlashTimer = kFelledFlashDurationSeconds;
		bLastFelledWasBrush = Target.bIsSmallPickupable;
		LastFelledRequiredChops = RequiredChops;
	}
	else
	{
		ImpactFlashTimer = kImpactFlashDurationSeconds;
	}
}

void AFFWoodcuttersAxe::Tick(float dt)
{
	EnforceFuelFreeState();
	if (IsLocalInstigator())
	{
		// Keep vanilla AFGChainsaw::Tick from accumulating mSawingProgress and felling trees
		// independently of our 3-chop ApplyChopImpact() flow, while preserving mChainsawState replication.
		mSawingProgress = 0.0f;
		mSawingComponent = nullptr;
		mSawingInstance = INDEX_NONE;
	}
	Super::Tick(dt);
	if (IsLocalInstigator())
	{
		mSawingProgress = 0.0f;
		mSawingComponent = nullptr;
		mSawingInstance = INDEX_NONE;
	}

	if (!IsEquipped())
	{
#if !UE_SERVER
		if (AxeHUDWidget.IsValid())
		{
			RemoveAxeHUD();
		}
#endif
		return;
	}

	if (IsLocalInstigator())
	{
		if (ChopCooldownRemaining > 0.0f)
		{
			ChopCooldownRemaining = FMath::Max(0.0f, ChopCooldownRemaining - dt);
		}
		if (TrackedChopMemoryTimer > 0.0f)
		{
			TrackedChopMemoryTimer -= dt;
			if (TrackedChopMemoryTimer <= 0.0f)
			{
				ResetTrackedChopTarget();
			}
		}
		if (bPendingChopImpact)
		{
			PendingChopImpactTimer -= dt;
			if (PendingChopImpactTimer <= 0.0f)
			{
				bPendingChopImpact = false;
				ApplyChopImpact();
			}
		}
		if (bPrimaryFireHeld && ChopCooldownRemaining <= 0.0f)
		{
			TryStartChopSwing();
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && !IsRunningCommandlet())
		{
			EnsureAxeHUDCreated();
			UpdateAxeHUD(dt);
		}
#endif
	}
#if !UE_SERVER
	else if (!IsRunningDedicatedServer() && !IsRunningCommandlet())
	{
		if (AxeHUDWidget.IsValid())
		{
			RemoveAxeHUD();
		}
		if (IsChoppingState(GetChainsawState()))
		{
			RemoteChopSwingTimer -= dt;
			if (RemoteChopSwingTimer <= 0.0f)
			{
				PlayChopMontage();
				RemoteChopSwingTimer = kChopSwingIntervalSeconds;
			}
		}
	}
#endif
}

void AFFWoodcuttersAxe::PlayChopMontage()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsEquipped())
	{
		return;
	}

	UAnimMontage* Chop1P = LoadAndKeepAsset(
		GCachedChopMontage1P,
		TEXT("/Game/FactoryGame/Character/Player/Animation/FirstPerson/StunSpearAttack_Right_02_Montage.StunSpearAttack_Right_02_Montage"));
	UAnimMontage* Chop3PA = LoadAndKeepAsset(
		GCachedChopMontage3PA,
		TEXT("/Game/FactoryGame/Character/Player/Animation/ThirdPerson/StunSpearAttack_01_Montage.StunSpearAttack_01_Montage"));
	UAnimMontage* Chop3PB = LoadAndKeepAsset(
		GCachedChopMontage3PB,
		TEXT("/Game/FactoryGame/Character/Player/Animation/ThirdPerson/StunSpearAttack_02_Montage.StunSpearAttack_02_Montage"));

	bAlternateSwing = !bAlternateSwing;
	UAnimMontage* Selected3P = bAlternateSwing ? Chop3PA : Chop3PB;

	if (IsValid(Chop1P) || IsValid(Selected3P))
	{
		FFGEquipmentMontage ChopMontage;
		ChopMontage.Montage_1P = Chop1P;
		ChopMontage.Montage_3P = Selected3P;
		PlayEquipmentMontage(ChopMontage);
	}
	// Note: Swing whoosh SFX (SW_FF_Axe_Swing_*) intentionally omitted — only impact/chop/fell SFX play.
#endif
}

void AFFWoodcuttersAxe::PlayAxeOneShot(const TCHAR* AssetPath, const float Gain, const float Pitch)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	AFGCharacterPlayer* Player = GetInstigatorCharacter();
	if (IsValid(Player) && Player->IsLocallyControlled())
	{
		FFantisAudioPatcher::PlayOneShot2D(GetWorld(), AssetPath, EFantisAudioBus::Chainsaw, Gain, Pitch);
		return;
	}
	USceneComponent* AttachTarget = (IsValid(Player) && IsValid(Player->GetMesh3P()))
		? static_cast<USceneComponent*>(Player->GetMesh3P())
		: static_cast<USceneComponent*>(GetRootComponent());
	FFantisAudioPatcher::PlayOneShotAttached(
		AttachTarget,
		AssetPath,
		EFantisAudioBus::Chainsaw,
		EFantisAttenuationPreset::MachineSmall,
		Gain,
		Pitch);
#else
	(void)AssetPath;
	(void)Gain;
	(void)Pitch;
#endif
}

void AFFWoodcuttersAxe::StopChopMontage()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}

	AFGCharacterPlayer* Char = GetInstigatorCharacter();
	if (!IsValid(Char))
	{
		return;
	}

	UAnimMontage* MontagesToStop[] = {
		GCachedChopMontage1P.Get(),
		GCachedChopMontage3PA.Get(),
		GCachedChopMontage3PB.Get(),
	};
	USkeletalMeshComponent* MeshComps[] = {
		Char->GetMesh1P(),
		Char->Get3PMesh(),
	};

	for (USkeletalMeshComponent* MeshComp : MeshComps)
	{
		if (!IsValid(MeshComp))
		{
			continue;
		}
		if (UAnimInstance* AnimInst = MeshComp->GetAnimInstance())
		{
			for (UAnimMontage* Montage : MontagesToStop)
			{
				if (IsValid(Montage) && AnimInst->Montage_IsPlaying(Montage))
				{
					AnimInst->Montage_Stop(kChopBlendOutSeconds, Montage);
				}
			}
		}
	}
#endif
}

#if !UE_SERVER
FText AFFWoodcuttersAxe::ResolvePrimaryFireKeyText() const
{
	FString KeyString;
	AFGCharacterPlayer* PlayerChar = GetInstigatorCharacter();
	APlayerController* PC = IsValid(PlayerChar) ? Cast<APlayerController>(PlayerChar->GetController()) : nullptr;

	if (IsValid(PC))
	{
		const FText BoundKeyText = UFGInputLibrary::GetInputActionNameAsText(PC, FName(TEXT("PrimaryFire")), true);
		KeyString = BoundKeyText.ToString().TrimStartAndEnd();
	}

	if (KeyString.IsEmpty()
		|| KeyString.Equals(TEXT("None"), ESearchCase::IgnoreCase)
		|| KeyString.Equals(TEXT("INVALID"), ESearchCase::IgnoreCase)
		|| KeyString.Equals(TEXT("???"), ESearchCase::IgnoreCase)
		|| KeyString.Equals(TEXT("{PrimaryFire}"), ESearchCase::IgnoreCase)
		|| KeyString.Contains(TEXT("UNKNOWN"), ESearchCase::IgnoreCase))
	{
		const AFGPlayerControllerBase* FGPC = Cast<AFGPlayerControllerBase>(PC);
		KeyString = (IsValid(FGPC) && FGPC->GetIsUsingGamepad()) ? TEXT("RT") : TEXT("LMB");
	}

	return FText::Format(
		FText::FromString(TEXT("HOLD {0}")),
		FText::FromString(KeyString.ToUpper()));
}

bool AFFWoodcuttersAxe::ShouldShowAxeHUD() const
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsEquipped() || !IsLocalInstigator() || !bEquipmentVisible)
	{
		return false;
	}

	AFGCharacterPlayer* PlayerChar = GetInstigatorCharacter();
	if (!IsValid(PlayerChar) || PlayerChar->IsDrivingVehicle())
	{
		return false;
	}

	APlayerController* PC = Cast<APlayerController>(PlayerChar->GetController());
	if (!IsValid(PC) || !PC->IsLocalController() || PC->bShowMouseCursor)
	{
		return false;
	}

	if (AFGHUD* FGHUD = PC->GetHUD<AFGHUD>())
	{
		if (!FGHUD->GetHUDVisibility()
			|| FGHUD->GetHiddenHUDMode()
			|| FGHUD->GetPumpiMode()
			|| FGHUD->GetPartialPumpiMode())
		{
			return false;
		}

		if (UFGGameUI* GameUI = FGHUD->GetGameUI())
		{
			if (GameUI->IsPauseMenuOpen() || GameUI->HasActiveInteractWidget())
			{
				return false;
			}
		}
	}

	return true;
}

void AFFWoodcuttersAxe::EnsureAxeHUDCreated()
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsEquipped() || !IsLocalInstigator() || AxeHUDWidget.IsValid())
	{
		return;
	}

	AFGCharacterPlayer* PlayerChar = GetInstigatorCharacter();
	APlayerController* PC = IsValid(PlayerChar) ? Cast<APlayerController>(PlayerChar->GetController()) : nullptr;
	if (!IsValid(PC) || !PC->IsLocalController())
	{
		return;
	}

	ULocalPlayer* LP = PC->GetLocalPlayer();
	if (!IsValid(LP))
	{
		return;
	}

	UGameViewportClient* Viewport = IsValid(LP->ViewportClient)
		? LP->ViewportClient.Get()
		: (GEngine != nullptr ? GEngine->GameViewport.Get() : nullptr);
	if (!IsValid(Viewport))
	{
		return;
	}

	AxeHUDWidget = SNew(SFFWoodcuttersAxeHUD);
	AxeHUDLocalPlayer = LP;
	Viewport->AddViewportWidgetForPlayer(LP, AxeHUDWidget.ToSharedRef(), 0);

	CachedPrimaryFireKeyText = ResolvePrimaryFireKeyText();
	KeyBindRefreshTimer = kKeyBindRefreshIntervalSeconds;
	UpdateAxeHUD(0.0f);
}

void AFFWoodcuttersAxe::RemoveAxeHUD()
{
	if (!AxeHUDWidget.IsValid())
	{
		AxeHUDLocalPlayer.Reset();
		return;
	}

	ULocalPlayer* LP = AxeHUDLocalPlayer.Get();
	if (!IsValid(LP))
	{
		if (AFGCharacterPlayer* PlayerChar = GetInstigatorCharacter())
		{
			if (APlayerController* PC = Cast<APlayerController>(PlayerChar->GetController()))
			{
				LP = PC->GetLocalPlayer();
			}
		}
	}

	UGameViewportClient* Viewport = (IsValid(LP) && IsValid(LP->ViewportClient))
		? LP->ViewportClient.Get()
		: (GEngine != nullptr ? GEngine->GameViewport.Get() : nullptr);

	if (IsValid(LP) && IsValid(Viewport))
	{
		Viewport->RemoveViewportWidgetForPlayer(LP, AxeHUDWidget.ToSharedRef());
	}

	AxeHUDWidget.Reset();
	AxeHUDLocalPlayer.Reset();
}

void AFFWoodcuttersAxe::UpdateAxeHUD(const float dt)
{
	if (!AxeHUDWidget.IsValid())
	{
		return;
	}

	HUDAnimTime += dt;
	ImpactFlashTimer = FMath::Max(0.0f, ImpactFlashTimer - dt);
	FelledFlashTimer = FMath::Max(0.0f, FelledFlashTimer - dt);
	HoverProbeTimer -= dt;
	KeyBindRefreshTimer -= dt;

	if (KeyBindRefreshTimer <= 0.0f || CachedPrimaryFireKeyText.IsEmpty())
	{
		CachedPrimaryFireKeyText = ResolvePrimaryFireKeyText();
		KeyBindRefreshTimer = kKeyBindRefreshIntervalSeconds;
	}

	if (!ShouldShowAxeHUD())
	{
		DisplayedChopProgress = 0.0f;
		HoveredChopTarget.Reset();
		HoverProbeTimer = 0.0f;

		FAxeHUDViewState HiddenState;
		HiddenState.bRootVisible = false;
		AxeHUDWidget->ApplyState(HiddenState);
		return;
	}

	if (HoverProbeTimer <= 0.0f || bPrimaryFireHeld || bPendingChopImpact)
	{
		FindChopTarget(HoveredChopTarget);
		HoverProbeTimer = kHoverProbeIntervalSeconds;
	}

	const bool bHasHovered = HoveredChopTarget.IsValid();
	const bool bHasTracked = TrackedChopTarget.IsValid() && TrackedChopHits > 0;
	const FChopTarget* ActiveTarget = bHasHovered
		? &HoveredChopTarget
		: (bHasTracked ? &TrackedChopTarget : nullptr);

	const bool bPhotosensitive = FFantisVisualPatcher::IsPhotosensitiveModeEnabled();
	FAxeHUDViewState ViewState;
	ViewState.bRootVisible = true;
	ViewState.bHoldingPrimary = bPrimaryFireHeld;
	ViewState.KeyPromptText = CachedPrimaryFireKeyText;
	ViewState.IdlePulseAlpha = bPhotosensitive ? 1.0f : (0.5f + 0.5f * FMath::Sin(HUDAnimTime * 4.2f));
	ViewState.ImpactFlashAlpha = bPhotosensitive ? 0.0f : FMath::Clamp(ImpactFlashTimer / kImpactFlashDurationSeconds, 0.0f, 1.0f);

	if (FelledFlashTimer > 0.0f && !(bPrimaryFireHeld && bHasHovered))
	{
		ViewState.bShowCenterCard = true;
		ViewState.bFelledFlash = true;
		ViewState.bShowProgressBar = true;
		ViewState.bShowThreeSegments = !bLastFelledWasBrush;
		ViewState.bShowCounter = !bLastFelledWasBrush;
		ViewState.Progress = 1.0f;
		ViewState.ActionLabelText = bLastFelledWasBrush
			? FText::FromString(TEXT("BRUSH CLEARED!"))
			: FText::FromString(TEXT("TREE FELLED!"));
		ViewState.CounterText = FText::FromString(FString::Printf(TEXT("%d / %d"), LastFelledRequiredChops, LastFelledRequiredChops));
	}
	else if (ActiveTarget != nullptr)
	{
		ViewState.bShowCenterCard = true;
		ViewState.bShowProgressBar = true;

		const bool bIsBrush = ActiveTarget->bIsSmallPickupable;
		const int32 RequiredChops = bIsBrush ? kChopsToClearBush : kChopsToFellTree;
		const int32 CompletedChops = TrackedChopTarget.MatchesTarget(*ActiveTarget) ? TrackedChopHits : 0;

		float RawProgress = static_cast<float>(CompletedChops) / static_cast<float>(RequiredChops);
		if (bPendingChopImpact && bHasHovered)
		{
			const float SwingAlpha = 1.0f - FMath::Clamp(PendingChopImpactTimer / kChopImpactDelaySeconds, 0.0f, 1.0f);
			RawProgress += (SwingAlpha * 0.85f) / static_cast<float>(RequiredChops);
		}
		else if (bPrimaryFireHeld && bHasHovered && ChopCooldownRemaining > 0.0f && CompletedChops < RequiredChops)
		{
			const float RecoveryDuration = FMath::Max(0.01f, kChopSwingIntervalSeconds - kChopImpactDelaySeconds);
			const float RecoveryAlpha = 1.0f - FMath::Clamp(ChopCooldownRemaining / RecoveryDuration, 0.0f, 1.0f);
			RawProgress += (RecoveryAlpha * 0.15f) / static_cast<float>(RequiredChops);
		}
		RawProgress = FMath::Clamp(RawProgress, 0.0f, 1.0f);

		if ((CompletedChops == 0 && !bPendingChopImpact && !bPrimaryFireHeld)
			|| (CompletedChops == 0 && DisplayedChopProgress > RawProgress))
		{
			DisplayedChopProgress = RawProgress;
		}
		else
		{
			DisplayedChopProgress = FMath::FInterpTo(DisplayedChopProgress, RawProgress, dt, 18.0f);
		}

		ViewState.Progress = DisplayedChopProgress;
		ViewState.bShowThreeSegments = !bIsBrush;
		ViewState.bShowCounter = !bIsBrush;
		ViewState.CounterText = FText::FromString(FString::Printf(
			TEXT("%d / %d"),
			FMath::Clamp(CompletedChops, 0, RequiredChops),
			RequiredChops));

		if (bPrimaryFireHeld && bHasHovered)
		{
			ViewState.ActionLabelText = bIsBrush
				? FText::FromString(TEXT("CLEARING BRUSH..."))
				: FText::FromString(TEXT("CHOPPING TREE..."));
		}
		else if (bPrimaryFireHeld && !bHasHovered)
		{
			ViewState.ActionLabelText = FText::FromString(TEXT("AIM AT TREE TO CHOP"));
			ViewState.bMutedActionText = true;
		}
		else if (bIsBrush)
		{
			ViewState.ActionLabelText = FText::FromString(TEXT("TO CLEAR BRUSH"));
		}
		else if (!bHasHovered && CompletedChops > 0)
		{
			ViewState.ActionLabelText = FText::FromString(TEXT("TO FINISH CHOPPING"));
		}
		else if (CompletedChops > 0)
		{
			ViewState.ActionLabelText = FText::FromString(TEXT("TO KEEP CHOPPING"));
		}
		else
		{
			ViewState.ActionLabelText = FText::FromString(TEXT("TO CHOP TREE"));
		}
	}
	else if (bPrimaryFireHeld)
	{
		ViewState.bShowCenterCard = true;
		ViewState.bShowProgressBar = false;
		ViewState.bMutedActionText = true;
		DisplayedChopProgress = 0.0f;
		ViewState.ActionLabelText = FText::FromString(TEXT("AIM AT TREE OR BRUSH"));
	}
	else
	{
		ViewState.bShowCenterCard = false;
		ViewState.bShowIdleHint = true;
		DisplayedChopProgress = 0.0f;
	}

	AxeHUDWidget->ApplyState(ViewState);
}
#endif
