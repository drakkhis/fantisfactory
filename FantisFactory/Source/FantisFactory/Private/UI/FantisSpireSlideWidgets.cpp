#include "UI/FantisSpireSlideWidgets.h"

#if !UE_SERVER
#include "Components/OverlaySlot.h"
#include "Components/SizeBoxSlot.h"
#include "Engine/Texture2D.h"
#include "FantisFactoryModule.h"
#include "FantisNarrativeCore.h"
#include "FantisVisualPatcher.h"
#include "FantisSpireSlidesManifestGenerated.inl"
#include "Math/TransformCalculus2D.h"
#include "Styling/SlateBrush.h"
#include "UObject/UObjectGlobals.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SNullWidget.h"
#if WITH_EDITOR
#include "Engine/TextureRenderTarget2D.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/App.h"
#include "RenderDeferredCleanup.h"
#include "RenderingThread.h"
#include "Slate/WidgetRenderer.h"
#include "Styling/CoreStyle.h"
#include "TextureCompiler.h"
#include "TextureResource.h"
#include "UnrealClient.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/Layout/SBorder.h"
#endif
#else
#include "Widgets/SNullWidget.h"
#endif

#if !UE_SERVER
namespace
{
constexpr float kSlideVirtualWidth = 1280.0f;
constexpr float kSlideVirtualHeight = 720.0f;
constexpr int32 kNumEmberMotes = 20;

struct FFantisMoteParticle
{
	TSharedPtr<SImage> Widget;
	float BaseX = 0.0f;
	float BaseY = 0.0f;
	float SpeedY = 20.0f;
	float Phase = 0.0f;
};

struct FFantisAnimatedBeatWidget
{
	TSharedPtr<SImage> Widget;
	FFantisSlideBeatSpec Spec{};
};

TWeakObjectPtr<UFFPresentationSlideWidget> GActiveSpireSlideWidget;
int32 GPendingSyncSlideId = -1;
float GPendingSyncElapsedSec = 0.0f;
bool GPendingSyncForceSnap = false;

float FracDeterministic(float Value)
{
	return Value - FMath::FloorToFloat(Value);
}

const FFantisSpireSlideSpec* FindSlideSpecById(int32 SlideId)
{
	for (const FFantisSpireSlideSpec& Spec : FantisSpireSlidesManifest::GSlides)
	{
		if (Spec.SlideId == SlideId)
		{
			return &Spec;
		}
	}
	return nullptr;
}

UClass* GetConcreteSlideClassById(int32 SlideId)
{
	switch (SlideId)
	{
	case 0: return UFFSlide_Phase1_0_Splash::StaticClass();
	case 1: return UFFSlide_Phase1_1_ShipmentReady::StaticClass();
	case 2: return UFFSlide_Phase1_2_Upcoming::StaticClass();
	case 3: return UFFSlide_Phase1_3_NextObjective::StaticClass();
	case 4: return UFFSlide_Phase2_0_Splash::StaticClass();
	case 5: return UFFSlide_Phase2_1_ShipmentReady::StaticClass();
	case 6: return UFFSlide_Phase2_2_Upcoming::StaticClass();
	case 7: return UFFSlide_Phase2_3_NextObjective::StaticClass();
	case 8: return UFFSlide_Phase3_0_Splash::StaticClass();
	case 9: return UFFSlide_Phase3_1_ShipmentReady::StaticClass();
	case 10: return UFFSlide_Phase3_2_Upcoming::StaticClass();
	case 11: return UFFSlide_Phase3_3_NextObjective::StaticClass();
	case 12: return UFFSlide_Phase3_4_Chronicles::StaticClass();
	case 13: return UFFSlide_Phase4_0_Splash::StaticClass();
	case 14: return UFFSlide_Phase4_1_ShipmentReady::StaticClass();
	case 15: return UFFSlide_Phase4_2_Upcoming::StaticClass();
	case 16: return UFFSlide_Phase4_3_NextObjective::StaticClass();
	case 17: return UFFSlide_Phase4_4_Counsel::StaticClass();
	case 18: return UFFSlide_Phase5_0_Splash::StaticClass();
	case 19: return UFFSlide_Phase5_1_Marvel::StaticClass();
	case 20: return UFFSlide_Phase5_2_Finale::StaticClass();
	default: return nullptr;
	}
}
} // namespace

struct FFantisSpireSlideSlateState
{
	const FFantisSpireSlideSpec* SlideSpec = nullptr;
	TArray<TSharedPtr<FSlateBrush>> OwnedBrushes;
	TSharedPtr<SImage> ParchmentImage;
	TSharedPtr<SImage> AstrolabeOuterImage;
	TSharedPtr<SImage> AstrolabeInnerImage;
	TSharedPtr<SImage> HeroImage;
	TSharedPtr<SImage> GuildSealImage;
	TArray<FFantisMoteParticle> EmberMotes;
	TArray<FFantisAnimatedBeatWidget> BeatWidgets;
};

namespace
{
class SFFSpireSlideRootWidget final : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFFSpireSlideRootWidget)
		: _RetainedState(nullptr)
	{}
		SLATE_ARGUMENT(TSharedPtr<FFantisSpireSlideSlateState>, RetainedState)
		SLATE_DEFAULT_SLOT(FArguments, Content)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		RetainedState = InArgs._RetainedState;
		ChildSlot
		[
			InArgs._Content.Widget
		];
	}

private:
	TSharedPtr<FFantisSpireSlideSlateState> RetainedState;
};
} // namespace
#endif // !UE_SERVER

UFFPresentationSlideWidget::UFFPresentationSlideWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

UFFPresentationSlideWidget::~UFFPresentationSlideWidget() = default;

bool UFFPresentationSlideWidget::IsSpirePresentationMessage(const TCHAR* AssetName)
{
	if (!AssetName || AssetName[0] == TEXT('\0'))
	{
		return false;
	}
	return FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase1_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase2_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase3_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase4_Loading")) == 0
		|| FCString::Stricmp(AssetName, TEXT("MSG_PA_Phase5_Loading")) == 0;
}

TSubclassOf<UFGPresentationSlideWidget> UFFPresentationSlideWidget::ResolveSlideClassForMessage(
	const FString& AssetName,
	int32 SubtitleIndex,
	int32& OutSlideId,
	float& OutSlideStartOffsetSec,
	bool& OutIsSlideStart)
{
	OutSlideId = -1;
	OutSlideStartOffsetSec = 0.0f;
	OutIsSlideStart = false;

#if !UE_SERVER
	for (const FFantisSlideSubtitleRoute& Route : FantisSpireSlidesManifest::GSubtitleRoutes)
	{
		if (AssetName.Equals(Route.AssetName, ESearchCase::IgnoreCase) && Route.SubtitleIndex == SubtitleIndex)
		{
			OutSlideId = Route.SlideId;
			OutSlideStartOffsetSec = Route.SlideStartOffsetSec;
			OutIsSlideStart = Route.bIsSlideStart;
			if (Route.bIsSlideStart)
			{
				UClass* SlideClass = GetConcreteSlideClassById(Route.SlideId);
				if (IsValid(SlideClass))
				{
					FFantisFactoryModule::KeepAssetAlive(SlideClass);
					return SlideClass;
				}
			}
			return nullptr;
		}
	}
#else
	(void)AssetName;
	(void)SubtitleIndex;
#endif
	return nullptr;
}

void UFFPresentationSlideWidget::SyncActiveSlideToTime(int32 ExpectedSlideId, float TargetElapsedSec, bool bForceSnap)
{
#if !UE_SERVER
	const float ClampedTarget = FMath::Max(0.0f, TargetElapsedSec);
	UFFPresentationSlideWidget* Active = GActiveSpireSlideWidget.Get();
	if (IsValid(Active) && Active->GetSpireSlideId() == ExpectedSlideId)
	{
		GPendingSyncSlideId = -1;
		if (bForceSnap || FMath::Abs(ClampedTarget - Active->ElapsedSec) > 0.35f)
		{
			Active->ElapsedSec = ClampedTarget;
			Active->ApplyVisualStateForElapsed();
		}
		return;
	}

	GPendingSyncSlideId = ExpectedSlideId;
	GPendingSyncElapsedSec = ClampedTarget;
	GPendingSyncForceSnap = bForceSnap;
#else
	(void)ExpectedSlideId;
	(void)TargetElapsedSec;
	(void)bForceSnap;
#endif
}

TSharedRef<SWidget> UFFPresentationSlideWidget::RebuildWidget()
{
#if UE_SERVER
	return SNullWidget::NullWidget;
#else
	if (!WidgetTree)
	{
		Initialize();
	}

	const FFantisSpireSlideSpec* Spec = FindSlideSpecById(GetSpireSlideId());
	if (!Spec)
	{
		return SNullWidget::NullWidget;
	}

	LoadedTextures.Reset();
	SlateState = MakeShared<FFantisSpireSlideSlateState>();
	SlateState->SlideSpec = Spec;

	auto LoadAndKeepTexture = [this](const TCHAR* AssetPath) -> UTexture2D*
	{
		if (!AssetPath || AssetPath[0] == TEXT('\0'))
		{
			return nullptr;
		}
		UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, AssetPath);
		if (IsValid(Tex))
		{
			LoadedTextures.AddUnique(Tex);
			FFantisFactoryModule::KeepAssetAlive(Tex);
		}
		else
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[SpireSlides] Missing UI slide texture '%s'"), AssetPath);
		}
		return Tex;
	};

	auto MakeBrush = [this](UTexture2D* Tex, float Width, float Height) -> const FSlateBrush*
	{
		TSharedPtr<FSlateBrush> Brush = MakeShared<FSlateBrush>();
		Brush->DrawAs = ESlateBrushDrawType::Image;
		Brush->Tiling = ESlateBrushTileType::NoTile;
		Brush->ImageSize = FVector2D(Width, Height);
		Brush->SetResourceObject(Tex);
		SlateState->OwnedBrushes.Add(Brush);
		return Brush.Get();
	};

	TSharedPtr<SConstraintCanvas> Canvas;
	TSharedRef<SWidget> RootWidget =
		SNew(SFFSpireSlideRootWidget)
		.RetainedState(SlateState)
		[
			SNew(SScaleBox)
			.Stretch(EStretch::ScaleToFit)
			.HAlign(HAlign_Fill)
			.VAlign(VAlign_Fill)
			[
				SNew(SBox)
				.WidthOverride(kSlideVirtualWidth)
				.HeightOverride(kSlideVirtualHeight)
				.Clipping(EWidgetClipping::ClipToBounds)
				[
					SAssignNew(Canvas, SConstraintCanvas)
				]
			]
		];

	// Z = 0: Warm aged-vellum parchment canvas
	if (UTexture2D* ParchmentTex = LoadAndKeepTexture(FantisSpireSlidesManifest::ParchmentTexturePath))
	{
		const FSlateBrush* ParchmentBrush = MakeBrush(ParchmentTex, kSlideVirtualWidth, kSlideVirtualHeight);
		Canvas->AddSlot()
			.Anchors(FAnchors(0.0f, 0.0f))
			.Alignment(FVector2D(0.0f, 0.0f))
			.AutoSize(false)
			.Offset(FMargin(0.0f, 0.0f, kSlideVirtualWidth, kSlideVirtualHeight))
			.ZOrder(0.0f)
			[
				SAssignNew(SlateState->ParchmentImage, SImage)
				.Image(ParchmentBrush)
			];
	}

	// Z = 1: Counter-rotating gilded Astrolabe rings
	if (UTexture2D* OuterTex = LoadAndKeepTexture(FantisSpireSlidesManifest::AstrolabeOuterTexturePath))
	{
		const FSlateBrush* OuterBrush = MakeBrush(OuterTex, 640.0f, 640.0f);
		Canvas->AddSlot()
			.Anchors(FAnchors(0.0f, 0.0f))
			.Alignment(FVector2D(0.5f, 0.5f))
			.AutoSize(false)
			.Offset(FMargin(Spec->AstrolabeCX, Spec->AstrolabeCY, 640.0f, 640.0f))
			.ZOrder(1.0f)
			[
				SAssignNew(SlateState->AstrolabeOuterImage, SImage)
				.Image(OuterBrush)
			];
		SlateState->AstrolabeOuterImage->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
	}

	if (UTexture2D* InnerTex = LoadAndKeepTexture(FantisSpireSlidesManifest::AstrolabeInnerTexturePath))
	{
		const FSlateBrush* InnerBrush = MakeBrush(InnerTex, 440.0f, 440.0f);
		Canvas->AddSlot()
			.Anchors(FAnchors(0.0f, 0.0f))
			.Alignment(FVector2D(0.5f, 0.5f))
			.AutoSize(false)
			.Offset(FMargin(Spec->AstrolabeCX, Spec->AstrolabeCY, 440.0f, 440.0f))
			.ZOrder(1.5f)
			[
				SAssignNew(SlateState->AstrolabeInnerImage, SImage)
				.Image(InnerBrush)
			];
		SlateState->AstrolabeInnerImage->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
	}

	// Z = 2: 20 twinkling drifting golden Ember Motes (animated purely via RenderTransform)
	if (UTexture2D* MoteTex = LoadAndKeepTexture(FantisSpireSlidesManifest::EmberMoteTexturePath))
	{
		for (int32 i = 0; i < kNumEmberMotes; ++i)
		{
			const float Seed = static_cast<float>((i + 1) + Spec->SlideId * 31);
			const float BaseX = 64.0f + 1152.0f * FracDeterministic(Seed * 0.6180339f);
			const float BaseY = 56.0f + 608.0f * FracDeterministic(Seed * 0.3819660f);
			const float MoteSize = 10.0f + 12.0f * FracDeterministic(Seed * 0.7548777f);
			const FSlateBrush* MoteBrush = MakeBrush(MoteTex, MoteSize, MoteSize);

			FFantisMoteParticle Mote;
			Mote.BaseX = BaseX;
			Mote.BaseY = BaseY;
			Mote.SpeedY = 14.0f + (i % 5) * 6.0f;
			Mote.Phase = static_cast<float>(i) * 1.17f + static_cast<float>(Spec->SlideId) * 0.43f;

			Canvas->AddSlot()
				.Anchors(FAnchors(0.0f, 0.0f))
				.Alignment(FVector2D(0.5f, 0.5f))
				.AutoSize(false)
				.Offset(FMargin(BaseX, BaseY, MoteSize, MoteSize))
				.ZOrder(2.0f)
				[
					SAssignNew(Mote.Widget, SImage)
					.Image(MoteBrush)
				];
			Mote.Widget->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
			SlateState->EmberMotes.Add(MoveTemp(Mote));
		}
	}

	// Z = 0.5 (full-bleed Mode A backdrop) or Z = 3 (small Guild Crest splash hero)
	if (Spec->HeroTexturePath && Spec->HeroTexturePath[0] != TEXT('\0'))
	{
		if (UTexture2D* HeroTex = LoadAndKeepTexture(Spec->HeroTexturePath))
		{
			const bool bFullBleedHero = (Spec->HeroW >= 1200.0f && Spec->HeroH >= 680.0f);
			const FSlateBrush* HeroBrush = MakeBrush(HeroTex, Spec->HeroW, Spec->HeroH);
			Canvas->AddSlot()
				.Anchors(FAnchors(0.0f, 0.0f))
				.Alignment(FVector2D(0.0f, 0.0f))
				.AutoSize(false)
				.Offset(FMargin(Spec->HeroX, Spec->HeroY, Spec->HeroW, Spec->HeroH))
				.ZOrder(bFullBleedHero ? 0.5f : 3.0f)
				[
					SAssignNew(SlateState->HeroImage, SImage)
					.Image(HeroBrush)
				];
			SlateState->HeroImage->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
		}
	}

	// Z = 10+: Sequenced VO-synced Beat Sprites
	for (int32 BeatIdx = 0; BeatIdx < Spec->NumBeats; ++BeatIdx)
	{
		const FFantisSlideBeatSpec& Beat = Spec->Beats[BeatIdx];
		if (UTexture2D* BeatTex = LoadAndKeepTexture(Beat.TexturePath))
		{
			const FSlateBrush* BeatBrush = MakeBrush(BeatTex, Beat.W, Beat.H);
			FFantisAnimatedBeatWidget Entry;
			Entry.Spec = Beat;

			Canvas->AddSlot()
				.Anchors(FAnchors(0.0f, 0.0f))
				.Alignment(FVector2D(0.0f, 0.0f))
				.AutoSize(false)
				.Offset(FMargin(Beat.X, Beat.Y, Beat.W, Beat.H))
				.ZOrder(10.0f + static_cast<float>(BeatIdx))
				[
					SAssignNew(Entry.Widget, SImage)
					.Image(BeatBrush)
				];
			const FVector2D Pivot = (Beat.AnimStyle == EFantisSlideAnimStyle::WipeRight)
				? FVector2D(0.0f, 0.5f)
				: FVector2D(0.5f, 0.5f);
			Entry.Widget->SetRenderTransformPivot(Pivot);
			Entry.Widget->SetRenderOpacity(0.0f);
			SlateState->BeatWidgets.Add(MoveTemp(Entry));
		}
	}

	// Z = 50: Bottom-left Arcane Guild Wax Seal
	if (Spec->bShowGuildSeal)
	{
		if (UTexture2D* SealTex = LoadAndKeepTexture(FantisSpireSlidesManifest::GuildSealTexturePath))
		{
			const FSlateBrush* SealBrush = MakeBrush(SealTex, 114.0f, 114.0f);
			Canvas->AddSlot()
				.Anchors(FAnchors(0.0f, 0.0f))
				.Alignment(FVector2D(0.0f, 0.0f))
				.AutoSize(false)
				.Offset(FMargin(34.0f, 576.0f, 114.0f, 114.0f))
				.ZOrder(50.0f)
				[
					SAssignNew(SlateState->GuildSealImage, SImage)
					.Image(SealBrush)
				];
		}
	}

	ApplyVisualStateForElapsed();
	return RootWidget;
#endif
}

void UFFPresentationSlideWidget::NativeConstruct()
{
	Super::NativeConstruct();

#if !UE_SERVER
	if (UOverlaySlot* OverlaySlot = Cast<UOverlaySlot>(Slot))
	{
		OverlaySlot->SetHorizontalAlignment(HAlign_Fill);
		OverlaySlot->SetVerticalAlignment(VAlign_Fill);
	}
	else if (USizeBoxSlot* SizeBoxSlot = Cast<USizeBoxSlot>(Slot))
	{
		SizeBoxSlot->SetHorizontalAlignment(HAlign_Fill);
		SizeBoxSlot->SetVerticalAlignment(VAlign_Fill);
	}

	UpdateCanTick();
	GActiveSpireSlideWidget = this;

	if (!bHasConstructedOnce)
	{
		bHasConstructedOnce = true;
		if (GPendingSyncSlideId == GetSpireSlideId())
		{
			ElapsedSec = GPendingSyncElapsedSec;
			GPendingSyncSlideId = -1;
		}
	}
	else if (GPendingSyncSlideId == GetSpireSlideId() && GPendingSyncForceSnap)
	{
		ElapsedSec = GPendingSyncElapsedSec;
		GPendingSyncSlideId = -1;
	}

	ApplyVisualStateForElapsed();
#endif
}

void UFFPresentationSlideWidget::NativeDestruct()
{
#if !UE_SERVER
	if (GActiveSpireSlideWidget.Get() == this)
	{
		GActiveSpireSlideWidget.Reset();
	}
#endif
	Super::NativeDestruct();
}

void UFFPresentationSlideWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

#if !UE_SERVER
	ElapsedSec += FMath::Clamp(InDeltaTime, 0.0f, 0.10f);
	ApplyVisualStateForElapsed();
#endif
}

void UFFPresentationSlideWidget::ReleaseSlateResources(bool bReleaseChildren)
{
	Super::ReleaseSlateResources(bReleaseChildren);
#if !UE_SERVER
	if (GActiveSpireSlideWidget.Get() == this)
	{
		GActiveSpireSlideWidget.Reset();
	}
	SlateState.Reset();
#endif
}

#if !UE_SERVER
void UFFPresentationSlideWidget::ApplyVisualStateForElapsed()
{
	if (!SlateState || !SlateState->SlideSpec)
	{
		return;
	}

	const FFantisSpireSlideSpec* Spec = SlateState->SlideSpec;
	const float SlideFade = FantisNarrativeCore::ComputeEaseOutCubic(FMath::Clamp(ElapsedSec / 0.30f, 0.0f, 1.0f));
	const bool bPhotosensitive = FFantisVisualPatcher::IsPhotosensitiveModeEnabled();

	if (SlateState->ParchmentImage)
	{
		SlateState->ParchmentImage->SetRenderOpacity(SlideFade);
	}

	if (SlateState->AstrolabeOuterImage)
	{
		if (bPhotosensitive)
		{
			SlateState->AstrolabeOuterImage->SetRenderTransform(FSlateRenderTransform());
		}
		else
		{
			const float AngleRad = FMath::DegreesToRadians(ElapsedSec * 7.5f);
			SlateState->AstrolabeOuterImage->SetRenderTransform(FSlateRenderTransform(FQuat2D(AngleRad)));
		}
		SlateState->AstrolabeOuterImage->SetRenderOpacity(Spec->AstrolabeAlpha * SlideFade);
	}

	if (SlateState->AstrolabeInnerImage)
	{
		if (bPhotosensitive)
		{
			SlateState->AstrolabeInnerImage->SetRenderTransform(FSlateRenderTransform());
		}
		else
		{
			const float AngleRad = FMath::DegreesToRadians(-ElapsedSec * 11.0f);
			SlateState->AstrolabeInnerImage->SetRenderTransform(FSlateRenderTransform(FQuat2D(AngleRad)));
		}
		SlateState->AstrolabeInnerImage->SetRenderOpacity(Spec->AstrolabeAlpha * 0.85f * SlideFade);
	}

	for (const FFantisMoteParticle& Mote : SlateState->EmberMotes)
	{
		if (!Mote.Widget)
		{
			continue;
		}
		if (bPhotosensitive)
		{
			Mote.Widget->SetRenderOpacity(0.0f);
			continue;
		}
		constexpr float LoopSpan = 608.0f;
		float WrappedRelY = FMath::Fmod((Mote.BaseY - 56.0f) - ElapsedSec * Mote.SpeedY, LoopSpan);
		if (WrappedRelY < 0.0f)
		{
			WrappedRelY += LoopSpan;
		}
		const float TargetY = 56.0f + WrappedRelY;
		const float OffsetX = 18.0f * FMath::Sin(ElapsedSec * 0.90f + Mote.Phase);
		const float OffsetY = TargetY - Mote.BaseY;
		const float Twinkle = 0.32f + 0.56f * (0.5f + 0.5f * FMath::Sin(ElapsedSec * 2.40f + Mote.Phase));
		Mote.Widget->SetRenderTransform(FSlateRenderTransform(FVector2D(OffsetX, OffsetY)));
		Mote.Widget->SetRenderOpacity(Twinkle * SlideFade);
	}

	if (SlateState->HeroImage)
	{
		const bool bFullBleedHero = (Spec->HeroW >= 1200.0f && Spec->HeroH >= 680.0f);
		float HeroScale = 1.0f;
		if (bFullBleedHero)
		{
			const float PanU = FMath::Clamp(ElapsedSec / 12.0f, 0.0f, 1.0f);
			HeroScale = 1.00f + 0.035f * FantisNarrativeCore::ComputeEaseOutCubic(PanU);
		}
		else
		{
			const float CrestU = FMath::Clamp(ElapsedSec / 5.50f, 0.0f, 1.0f);
			HeroScale = 0.95f + 0.08f * FantisNarrativeCore::ComputeEaseOutCubic(CrestU);
		}
		SlateState->HeroImage->SetRenderTransform(FSlateRenderTransform(FScale2D(HeroScale, HeroScale)));
		SlateState->HeroImage->SetRenderOpacity(SlideFade);
	}

	if (SlateState->GuildSealImage)
	{
		SlateState->GuildSealImage->SetRenderOpacity(SlideFade);
	}

	for (const FFantisAnimatedBeatWidget& BeatEntry : SlateState->BeatWidgets)
	{
		if (!BeatEntry.Widget)
		{
			continue;
		}
		const float RawT = FantisNarrativeCore::ComputeBeatNormalizedProgress(
			ElapsedSec,
			BeatEntry.Spec.StartTimeSec,
			BeatEntry.Spec.AnimDurationSec);
		if (RawT < 0.0f)
		{
			BeatEntry.Widget->SetRenderOpacity(0.0f);
			continue;
		}

		const float Ease = FantisNarrativeCore::ComputeEaseOutCubic(RawT);
		float Opacity = Ease;
		FSlateRenderTransform Transform;

		switch (BeatEntry.Spec.AnimStyle)
		{
		case EFantisSlideAnimStyle::FadeIn:
			break;
		case EFantisSlideAnimStyle::SlideDown:
			Transform = FSlateRenderTransform(FVector2D(0.0f, -26.0f * (1.0f - Ease)));
			break;
		case EFantisSlideAnimStyle::SlideUp:
			Transform = FSlateRenderTransform(FVector2D(0.0f, 26.0f * (1.0f - Ease)));
			break;
		case EFantisSlideAnimStyle::SlideLeft:
			Transform = FSlateRenderTransform(FVector2D(38.0f * (1.0f - Ease), 0.0f));
			break;
		case EFantisSlideAnimStyle::SlideRight:
			Transform = FSlateRenderTransform(FVector2D(-38.0f * (1.0f - Ease), 0.0f));
			break;
		case EFantisSlideAnimStyle::ScalePop:
		{
			if (!bPhotosensitive)
			{
				const float PopScale = 0.84f + 0.16f * Ease + 0.045f * FMath::Sin(RawT * PI);
				Transform = FSlateRenderTransform(FScale2D(PopScale, PopScale));
			}
			break;
		}
		case EFantisSlideAnimStyle::StampSlam:
		{
			if (!bPhotosensitive)
			{
				Opacity = FMath::Clamp(RawT * 3.5f, 0.0f, 1.0f);
				const float SlamScale = FantisNarrativeCore::ComputeStampOvershootScale(RawT);
				Transform = FSlateRenderTransform(FScale2D(SlamScale, SlamScale));
			}
			break;
		}
		case EFantisSlideAnimStyle::WipeRight:
		{
			const float ScaleX = 0.15f + 0.85f * Ease;
			Transform = FSlateRenderTransform(FScale2D(ScaleX, 1.0f), FVector2D(-16.0f * (1.0f - Ease), 0.0f));
			break;
		}
		default:
			break;
		}

		BeatEntry.Widget->SetRenderTransform(Transform);
		BeatEntry.Widget->SetRenderOpacity(Opacity);
	}
}

#if WITH_EDITOR
FString UFFPresentationSlideWidget::RunSpireSlidesEditorSelfTest(const FString& OutOutputDir, bool bRenderImages)
{
	TArray<FString> Errors;
	auto AddError = [&Errors](const FString& Msg)
	{
		UE_LOG(LogFantisFactory, Error, TEXT("[SpireSlidesTest] FAIL: %s"), *Msg);
		Errors.Add(Msg);
	};

	// 1. Route & Manifest checks
	for (int32 Phase = 1; Phase <= 5; ++Phase)
	{
		const FString AssetName = FString::Printf(TEXT("MSG_PA_Phase%d_Loading"), Phase);
		if (!IsSpirePresentationMessage(*AssetName))
		{
			AddError(FString::Printf(TEXT("IsSpirePresentationMessage returned false for %s"), *AssetName));
		}
	}
	if (IsSpirePresentationMessage(TEXT("MSG_PA_Phase1_Completed")) || IsSpirePresentationMessage(TEXT("")))
	{
		AddError(TEXT("IsSpirePresentationMessage returned true for non-presentation message."));
	}

	constexpr int32 kNumPhases = 5;
	constexpr int32 kExpectedSubCounts[kNumPhases] = { 8, 8, 12, 9, 6 };
	constexpr int32 kTotalSlides = UE_ARRAY_COUNT(FantisSpireSlidesManifest::GSlides);
	TArray<int32> SlideStartCounts;
	SlideStartCounts.SetNumZeroed(kTotalSlides);
	int32 TotalRoutesVerified = 0;

	for (int32 PhaseIdx = 0; PhaseIdx < kNumPhases; ++PhaseIdx)
	{
		const FString AssetName = FString::Printf(TEXT("MSG_PA_Phase%d_Loading"), PhaseIdx + 1);
		const int32 SubCount = kExpectedSubCounts[PhaseIdx];
		for (int32 SubIdx = 0; SubIdx < SubCount; ++SubIdx)
		{
			int32 SlideId = -1;
			float StartOffsetSec = -1.0f;
			bool bIsStart = false;
			TSubclassOf<UFGPresentationSlideWidget> ResolvedClass =
				ResolveSlideClassForMessage(AssetName, SubIdx, SlideId, StartOffsetSec, bIsStart);

			++TotalRoutesVerified;
			if (SlideId < 0 || SlideId >= kTotalSlides)
			{
				AddError(FString::Printf(TEXT("%s[%d]: invalid SlideId=%d"), *AssetName, SubIdx, SlideId));
				continue;
			}
			if (StartOffsetSec < 0.0f)
			{
				AddError(FString::Printf(TEXT("%s[%d]: negative SlideStartOffsetSec=%.2f"), *AssetName, SubIdx, StartOffsetSec));
			}

			if (bIsStart)
			{
				if (!IsValid(ResolvedClass.Get()))
				{
					AddError(FString::Printf(TEXT("%s[%d]: bIsSlideStart=true but returned null class"), *AssetName, SubIdx));
				}
				else
				{
					const UFFPresentationSlideWidget* CDO = Cast<UFFPresentationSlideWidget>(ResolvedClass->GetDefaultObject());
					if (!CDO || CDO->GetSpireSlideId() != SlideId)
					{
						AddError(FString::Printf(TEXT("%s[%d]: CDO GetSpireSlideId() mismatch (expected %d)"), *AssetName, SubIdx, SlideId));
					}
				}
				++SlideStartCounts[SlideId];
			}
			else if (ResolvedClass.Get() != nullptr)
			{
				AddError(FString::Printf(TEXT("%s[%d]: continuation line returned non-null class"), *AssetName, SubIdx));
			}
		}

		// Out-of-bounds subtitle index must fail cleanly
		int32 OobSlideId = -1;
		float OobStartSec = 0.0f;
		bool bOobStart = false;
		if (ResolveSlideClassForMessage(AssetName, SubCount, OobSlideId, OobStartSec, bOobStart) != nullptr
			|| OobSlideId != -1
			|| bOobStart)
		{
			AddError(FString::Printf(TEXT("%s[%d]: out-of-bounds subtitle index was not rejected cleanly"), *AssetName, SubCount));
		}
	}

	for (int32 SlideId = 0; SlideId < kTotalSlides; ++SlideId)
	{
		if (SlideStartCounts[SlideId] != 1)
		{
			AddError(FString::Printf(TEXT("Slide %d had %d slide-start routes (expected 1)"), SlideId, SlideStartCounts[SlideId]));
		}
	}

	// 2. Verify all unique textures referenced by the slide manifest
	TSet<FString> UniqueTexturePaths;
	auto CollectTex = [&UniqueTexturePaths](const TCHAR* Path)
	{
		if (Path && Path[0] != TEXT('\0'))
		{
			UniqueTexturePaths.Add(FString(Path));
		}
	};
	CollectTex(FantisSpireSlidesManifest::ParchmentTexturePath);
	CollectTex(FantisSpireSlidesManifest::AstrolabeOuterTexturePath);
	CollectTex(FantisSpireSlidesManifest::AstrolabeInnerTexturePath);
	CollectTex(FantisSpireSlidesManifest::EmberMoteTexturePath);
	CollectTex(FantisSpireSlidesManifest::GuildSealTexturePath);
	for (const FFantisSpireSlideSpec& Spec : FantisSpireSlidesManifest::GSlides)
	{
		CollectTex(Spec.HeroTexturePath);
		for (int32 BeatIdx = 0; BeatIdx < Spec.NumBeats; ++BeatIdx)
		{
			CollectTex(Spec.Beats[BeatIdx].TexturePath);
		}
	}

	TArray<TStrongObjectPtr<UTexture2D>> LoadedTestTextures;
	LoadedTestTextures.Reserve(UniqueTexturePaths.Num());
	for (const FString& TexPath : UniqueTexturePaths)
	{
		UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *TexPath);
		if (!IsValid(Tex) || Tex->GetSizeX() <= 0 || Tex->GetSizeY() <= 0)
		{
			AddError(FString::Printf(TEXT("Failed to load valid UTexture2D '%s'"), *TexPath));
			continue;
		}
		Tex->WaitForStreaming();
		LoadedTestTextures.Emplace(Tex);
	}
	FTextureCompilingManager::Get().FinishAllCompilation();
	FlushRenderingCommands();
	for (const TStrongObjectPtr<UTexture2D>& TexPtr : LoadedTestTextures)
	{
		if (!TexPtr.IsValid() || TexPtr->GetResource() == nullptr)
		{
			AddError(FString::Printf(
				TEXT("UTexture2D '%s' has null FTextureResource after FinishAllCompilation()"),
				TexPtr.IsValid() ? *TexPtr->GetPathName() : TEXT("<null>")));
		}
	}

	// 3. Instantiate all 21 slides, inspect Slate hierarchy, test SyncActiveSlideToTime + NativeTick
	TArray<TStrongObjectPtr<UFFPresentationSlideWidget>> SlideWidgets;
	TArray<TSharedPtr<SWidget>> SlideRoots;
	SlideWidgets.Reserve(kTotalSlides);
	SlideRoots.Reserve(kTotalSlides);

	for (int32 SlideId = 0; SlideId < kTotalSlides; ++SlideId)
	{
		const FFantisSpireSlideSpec* Spec = FindSlideSpecById(SlideId);
		UClass* SlideClass = GetConcreteSlideClassById(SlideId);
		if (!Spec || !IsValid(SlideClass))
		{
			AddError(FString::Printf(TEXT("Missing Spec or UClass for SlideId=%d"), SlideId));
			SlideWidgets.Emplace(nullptr);
			SlideRoots.Add(nullptr);
			continue;
		}

		TStrongObjectPtr<UFFPresentationSlideWidget> Widget(NewObject<UFFPresentationSlideWidget>(GetTransientPackage(), SlideClass));
		if (!Widget.IsValid())
		{
			AddError(FString::Printf(TEXT("NewObject failed for SlideId=%d"), SlideId));
			SlideWidgets.Emplace(nullptr);
			SlideRoots.Add(nullptr);
			continue;
		}
		Widget->Initialize();

		TSharedRef<SWidget> RootSlate = Widget->TakeWidget();
		if (!Widget->SlateState.IsValid() || Widget->SlateState->SlideSpec != Spec)
		{
			AddError(FString::Printf(TEXT("Slide %d: SlateState invalid after TakeWidget()"), SlideId));
		}
		else
		{
			if (!Widget->SlateState->ParchmentImage.IsValid()
				|| !Widget->SlateState->AstrolabeOuterImage.IsValid()
				|| !Widget->SlateState->AstrolabeInnerImage.IsValid())
			{
				AddError(FString::Printf(TEXT("Slide %d: missing base parchment or astrolabe SImage"), SlideId));
			}
			if (Widget->SlateState->EmberMotes.Num() != kNumEmberMotes)
			{
				AddError(FString::Printf(TEXT("Slide %d: expected %d ember motes, got %d"), SlideId, kNumEmberMotes, Widget->SlateState->EmberMotes.Num()));
			}
			if (Widget->SlateState->BeatWidgets.Num() != Spec->NumBeats)
			{
				AddError(FString::Printf(TEXT("Slide %d: expected %d beat widgets, got %d"), SlideId, Spec->NumBeats, Widget->SlateState->BeatWidgets.Num()));
			}
			const bool bExpectHero = Spec->HeroTexturePath && Spec->HeroTexturePath[0] != TEXT('\0');
			if (bExpectHero && !Widget->SlateState->HeroImage.IsValid())
			{
				AddError(FString::Printf(TEXT("Slide %d: HeroTexturePath set but HeroImage is null"), SlideId));
			}
			if (Spec->bShowGuildSeal && !Widget->SlateState->GuildSealImage.IsValid())
			{
				AddError(FString::Printf(TEXT("Slide %d: bShowGuildSeal true but GuildSealImage is null"), SlideId));
			}
		}

		// Sync & Tick test
		GActiveSpireSlideWidget = Widget.Get();
		SyncActiveSlideToTime(SlideId, 4.5f, true);
		if (!FMath::IsNearlyEqual(Widget->ElapsedSec, 4.5f, 0.01f))
		{
			AddError(FString::Printf(TEXT("Slide %d: SyncActiveSlideToTime(4.5) resulted in ElapsedSec=%.3f"), SlideId, Widget->ElapsedSec));
		}
		Widget->NativeTick(FGeometry(), 0.05f);
		if (!FMath::IsNearlyEqual(Widget->ElapsedSec, 4.55f, 0.01f))
		{
			AddError(FString::Printf(TEXT("Slide %d: NativeTick(0.05) resulted in ElapsedSec=%.3f"), SlideId, Widget->ElapsedSec));
		}
		GActiveSpireSlideWidget.Reset();

		SlideWidgets.Add(MoveTemp(Widget));
		SlideRoots.Add(RootSlate);
	}

	// 4. Optional live Vulkan Slate rendering (1200x675 Full View + 320x180 Thumbnails + Anim Strip)
	int32 RenderedFrames = 0;
	if (bRenderImages)
	{
		if (!FApp::CanEverRender() || !FSlateApplication::IsInitialized())
		{
			AddError(TEXT("bRenderImages requested, but FApp::CanEverRender() or FSlateApplication::IsInitialized() is false (remove -NullRHI)."));
		}
		else if (OutOutputDir.IsEmpty() || !IFileManager::Get().MakeDirectory(*OutOutputDir, true))
		{
			AddError(FString::Printf(TEXT("Failed to create output directory '%s'"), *OutOutputDir));
		}
		else
		{
			FWidgetRenderer* WidgetRenderer = new FWidgetRenderer(/*bUseGammaCorrection=*/false, /*bInClearTarget=*/true);
			TStrongObjectPtr<UTextureRenderTarget2D> FullRT(FWidgetRenderer::CreateTargetFor(FVector2D(1200.0f, 675.0f), TF_Bilinear, false));
			TStrongObjectPtr<UTextureRenderTarget2D> ThumbRT(FWidgetRenderer::CreateTargetFor(FVector2D(320.0f, 180.0f), TF_Bilinear, false));

			if (!FullRT.IsValid() || !ThumbRT.IsValid())
			{
				AddError(TEXT("Failed to allocate FullRT (1200x675) or ThumbRT (320x180)."));
			}
			else
			{
				// Diagnostic probe 1: plain solid SBorder without custom UTexture2D
				{
					TSharedRef<SWidget> RedControl =
						SNew(SBorder)
						.BorderImage(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
						.BorderBackgroundColor(FLinearColor(1.0f, 0.25f, 0.1f, 1.0f));
					WidgetRenderer->DrawWidget(FullRT.Get(), RedControl, FVector2D(1200.0f, 675.0f), 0.0f, false);
					FlushRenderingCommands();

					TArray<FColor> ProbePixels;
					FReadSurfaceDataFlags ProbeFlags(RCM_UNorm);
					ProbeFlags.SetLinearToGamma(false);
					FTextureRenderTargetResource* ProbeRes = FullRT->GameThread_GetRenderTargetResource();
					double ProbeMaxL = -1.0;
					FColor CenterPx(0, 0, 0, 0);
					if (ProbeRes && ProbeRes->ReadPixels(ProbePixels, ProbeFlags) && ProbePixels.Num() == 1200 * 675)
					{
						for (const FColor& Px : ProbePixels)
						{
							ProbeMaxL = FMath::Max(ProbeMaxL, 0.2126 * Px.R + 0.7152 * Px.G + 0.0722 * Px.B);
						}
						CenterPx = ProbePixels[(675 / 2) * 1200 + (1200 / 2)];
					}
					UE_LOG(
						LogFantisFactory,
						Log,
						TEXT("[SpireSlidesTest] RedControl center=(%d,%d,%d,%d) maxL=%.1f"),
						CenterPx.R,
						CenterPx.G,
						CenterPx.B,
						CenterPx.A,
						ProbeMaxL);
				}

				// Diagnostic probe 2: Slide 0 Slate layout/visibility/texture state
				if (SlideWidgets.IsValidIndex(0) && SlideWidgets[0].IsValid() && SlideRoots.IsValidIndex(0) && SlideRoots[0].IsValid())
				{
					UFFPresentationSlideWidget* S0 = SlideWidgets[0].Get();
					S0->ElapsedSec = 6.0f;
					S0->ApplyVisualStateForElapsed();
					SlideRoots[0]->SlatePrepass(1.0f);
					const FVector2D Des = SlideRoots[0]->GetDesiredSize();
					const bool bVis = SlideRoots[0]->GetVisibility().IsVisible();
					const float ParchOp = (S0->SlateState.IsValid() && S0->SlateState->ParchmentImage.IsValid())
						? S0->SlateState->ParchmentImage->GetRenderOpacity()
						: -1.0f;
					const bool bHasRes = S0->LoadedTextures.Num() > 0 && IsValid(S0->LoadedTextures[0]) && S0->LoadedTextures[0]->GetResource() != nullptr;
					UE_LOG(
						LogFantisFactory,
						Log,
						TEXT("[SpireSlidesTest] Slide0 DesiredSize=(%.1f,%.1f) Vis=%d ParchmentOpacity=%.2f TexRes=%d"),
						Des.X,
						Des.Y,
						bVis ? 1 : 0,
						ParchOp,
						bHasRes ? 1 : 0);
				}

				auto RenderFrame = [&](int32 SlideId, UTextureRenderTarget2D* RT, int32 Width, int32 Height, float TargetElapsedSec, const FString& FileName)
				{
					UFFPresentationSlideWidget* Widget = SlideWidgets.IsValidIndex(SlideId) ? SlideWidgets[SlideId].Get() : nullptr;
					TSharedPtr<SWidget> SlateRoot = SlideRoots.IsValidIndex(SlideId) ? SlideRoots[SlideId] : nullptr;
					if (!Widget || !SlateRoot.IsValid())
					{
						return;
					}

					for (UTexture2D* Tex : Widget->LoadedTextures)
					{
						if (IsValid(Tex))
						{
							Tex->WaitForStreaming();
						}
					}

					Widget->ElapsedSec = TargetElapsedSec;
					Widget->ApplyVisualStateForElapsed();

					// Two DrawWidget passes let SScaleBox cache LastAllocatedArea and settle scale cleanly
					WidgetRenderer->DrawWidget(RT, SlateRoot.ToSharedRef(), FVector2D(Width, Height), 0.0f, false);
					WidgetRenderer->DrawWidget(RT, SlateRoot.ToSharedRef(), FVector2D(Width, Height), 0.0f, false);
					FlushRenderingCommands();

					FTextureRenderTargetResource* RTResource = RT->GameThread_GetRenderTargetResource();
					if (!RTResource)
					{
						AddError(FString::Printf(TEXT("Null RenderTargetResource rendering %s"), *FileName));
						return;
					}

					TArray<FColor> Pixels;
					FReadSurfaceDataFlags ReadFlags(RCM_UNorm);
					ReadFlags.SetLinearToGamma(false);
					if (!RTResource->ReadPixels(Pixels, ReadFlags) || Pixels.Num() != Width * Height)
					{
						AddError(FString::Printf(TEXT("ReadPixels failed for %s (got %d pixels, expected %d)"), *FileName, Pixels.Num(), Width * Height));
						return;
					}

					double MinLuma = 255.0;
					double MaxLuma = 0.0;
					double SumLuma = 0.0;
					for (FColor& Pixel : Pixels)
					{
						const double Luma = 0.2126 * Pixel.R + 0.7152 * Pixel.G + 0.0722 * Pixel.B;
						MinLuma = FMath::Min(MinLuma, Luma);
						MaxLuma = FMath::Max(MaxLuma, Luma);
						SumLuma += Luma;
						Pixel.A = 255;
					}
					const double MeanLuma = SumLuma / static_cast<double>(Pixels.Num());
					if ((MaxLuma - MinLuma) <= 10.0 || MeanLuma <= 5.0)
					{
						AddError(FString::Printf(TEXT("Blank/flat render in %s (minL=%.1f, maxL=%.1f, meanL=%.1f)"), *FileName, MinLuma, MaxLuma, MeanLuma));
					}

					const FString FullPath = OutOutputDir / FileName;
					const FImageView View(Pixels.GetData(), Width, Height, EGammaSpace::sRGB);
					if (!FImageUtils::SaveImageByExtension(*FullPath, View))
					{
						AddError(FString::Printf(TEXT("SaveImageByExtension failed for '%s'"), *FullPath));
						return;
					}
					++RenderedFrames;
				};

				// 4a. All 21 settled Full View frames (1200x675)
				for (int32 SlideId = 0; SlideId < kTotalSlides; ++SlideId)
				{
					const FFantisSpireSlideSpec* Spec = FindSlideSpecById(SlideId);
					float MaxBeatEnd = 0.0f;
					if (Spec)
					{
						for (int32 b = 0; b < Spec->NumBeats; ++b)
						{
							MaxBeatEnd = FMath::Max(MaxBeatEnd, Spec->Beats[b].StartTimeSec + Spec->Beats[b].AnimDurationSec);
						}
					}
					const float TargetT = MaxBeatEnd + 1.5f;
					RenderFrame(SlideId, FullRT.Get(), 1200, 675, TargetT, FString::Printf(TEXT("slide_%02d_full.png"), SlideId));
				}

				// 4b. 5 representative HUD Thumbnails (320x180)
				const int32 ThumbSlideIds[] = { 1, 5, 12, 14, 18 };
				for (int32 SlideId : ThumbSlideIds)
				{
					const FFantisSpireSlideSpec* Spec = FindSlideSpecById(SlideId);
					float MaxBeatEnd = 0.0f;
					if (Spec)
					{
						for (int32 b = 0; b < Spec->NumBeats; ++b)
						{
							MaxBeatEnd = FMath::Max(MaxBeatEnd, Spec->Beats[b].StartTimeSec + Spec->Beats[b].AnimDurationSec);
						}
					}
					RenderFrame(SlideId, ThumbRT.Get(), 320, 180, MaxBeatEnd + 1.5f, FString::Printf(TEXT("thumb_slide_%02d.png"), SlideId));
				}

				// 4c. 6-frame animation progression strip for Slide 1 (1200x675)
				const float AnimTimes[] = { 0.05f, 0.45f, 1.20f, 2.20f, 3.80f, 6.00f };
				for (int32 FrameIdx = 0; FrameIdx < UE_ARRAY_COUNT(AnimTimes); ++FrameIdx)
				{
					RenderFrame(1, FullRT.Get(), 1200, 675, AnimTimes[FrameIdx], FString::Printf(TEXT("anim_s01_%d.png"), FrameIdx));
				}
			}

			BeginCleanup(WidgetRenderer);
			FlushRenderingCommands();
		}
	}

	// Clean up Slate widgets cleanly before returning
	for (TStrongObjectPtr<UFFPresentationSlideWidget>& WidgetPtr : SlideWidgets)
	{
		if (WidgetPtr.IsValid())
		{
			WidgetPtr->ReleaseSlateResources(true);
		}
	}
	SlideRoots.Reset();
	SlideWidgets.Reset();
	GActiveSpireSlideWidget.Reset();
	GPendingSyncSlideId = -1;
	GPendingSyncElapsedSec = 0.0f;
	GPendingSyncForceSnap = false;

	if (Errors.Num() == 0)
	{
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[SpireSlidesTest] PASS: routes=%d/%d, slides=%d/%d, uniqueTextures=%d, renderedFrames=%d"),
			TotalRoutesVerified,
			43,
			kTotalSlides,
			21,
			UniqueTexturePaths.Num(),
			RenderedFrames);
		return FString();
	}

	return FString::Join(Errors, TEXT("\n"));
}
#endif // WITH_EDITOR
#endif // !UE_SERVER
