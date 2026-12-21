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
#include "Components/PanelWidget.h"
#include "Components/ProgressBar.h"
#include "Components/RetainerBox.h"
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
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
#include "RenderDeferredCleanup.h"
#include "RenderingThread.h"
#include "Slate/WidgetRenderer.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateColor.h"
#include "Styling/SlateTypes.h"
#include "UObject/GCObject.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"
#include "UObject/UnrealType.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#endif

namespace
{
bool GSteampunkUIEnabled = false;

#if !UE_SERVER
FDelegateHandle GGameUIConstructHook;
FDelegateHandle GInteractWidgetInitHook;
FDelegateHandle GTextBlockSetTextHook;
FDelegateHandle GRichTextBlockSetTextHook;
FDelegateHandle GWorldCleanupHandle;
FDelegateHandle GPostGCHandle;
FTSTicker::FDelegateHandle GUIAnimTickerHandle;
FTSTicker::FDelegateHandle GDeferredToggleTickerHandle;
float GUIAnimElapsed = 0.0f;

FLinearColor ToLinear(const uint32 HexRGB, const float Alpha = 1.0f)
{
	const FantisFactoryUI::FLinearRGBA C = FantisFactoryUI::HexToLinearRGBA(HexRGB, Alpha);
	return FLinearColor(C.R, C.G, C.B, C.A);
}

bool IsArchetypeOrTemplateWidget(const UObject* Obj)
{
	return Obj != nullptr
		&& (Obj->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject)
			|| Obj->IsTemplate()
			|| Obj->GetTypedOuter<UWidgetBlueprintGeneratedClass>() != nullptr);
}

struct FFFOriginalWidgetSnapshot
{
	enum class EKind : uint8
	{
		Image = 0,
		Border,
		Button,
		EditableTextBox,
		EditableText,
		CheckBox,
		ScrollBox,
		ProgressBar,
		Slider,
		TextBlock,
		RichTextBlock
	};

	EKind Kind = EKind::Image;
	bool bIsArchetype = false;
	FSlateBrush Brush;
	FLinearColor ColorAndOpacity = FLinearColor::White;
	FMargin Padding = FMargin(0.0f);
	float RenderOpacity = 1.0f;
	FWidgetTransform RenderTransform;
	FVector2D RenderTransformPivot = FVector2D(0.5f, 0.5f);
	FButtonStyle ButtonStyle;
	FEditableTextBoxStyle EditBoxStyle;
	FEditableTextStyle EditTextStyle;
	FCheckBoxStyle CheckBoxStyle;
	FScrollBarStyle ScrollBarStyle;
	FProgressBarStyle ProgressBarStyle;
	FSliderStyle SliderStyle;
	FTextBlockStyle RichTextStyle;
	FText Text;
	FSlateColor SlateColor = FSlateColor(FLinearColor::White);
	ETextOverflowPolicy OverflowPolicy = ETextOverflowPolicy::Clip;
	bool bHadRichStyleOverride = false;
	bool bModifiedText = false;
	bool bModifiedPadding = false;
	bool bModifiedRenderOpacity = false;
	bool bModifiedRenderTransform = false;
};

struct FFFUIThemeBrushes
{
	bool bLoaded = false;

	TWeakObjectPtr<UTexture2D> PanelMahogany = nullptr;
	TWeakObjectPtr<UTexture2D> PanelSidebarWalnut = nullptr;
	TWeakObjectPtr<UTexture2D> PanelAgedOak = nullptr;
	TWeakObjectPtr<UTexture2D> InputWalnutField = nullptr;
	TWeakObjectPtr<UTexture2D> SubHeaderBrassBar = nullptr;
	TWeakObjectPtr<UTexture2D> TabInactive = nullptr;
	TWeakObjectPtr<UTexture2D> TabActive = nullptr;
	TWeakObjectPtr<UTexture2D> SelectionBrassGlow = nullptr;
	TWeakObjectPtr<UTexture2D> BannerWarningParchment = nullptr;
	TWeakObjectPtr<UTexture2D> KeepCourierCrest = nullptr;
	TWeakObjectPtr<UTexture2D> GridAetherNotice = nullptr;
	TWeakObjectPtr<UTexture2D> CoverBrassHatch = nullptr;
	TWeakObjectPtr<UTexture2D> PanelParchment = nullptr;
	TWeakObjectPtr<UTexture2D> HeaderBrassPlaque = nullptr;
	TWeakObjectPtr<UTexture2D> BtnNormal = nullptr;
	TWeakObjectPtr<UTexture2D> BtnHover = nullptr;
	TWeakObjectPtr<UTexture2D> BtnPressed = nullptr;
	TWeakObjectPtr<UTexture2D> SlotCopperFelt = nullptr;
	TWeakObjectPtr<UTexture2D> SlotActiveRune = nullptr;
	TWeakObjectPtr<UTexture2D> TubeFrame = nullptr;
	TWeakObjectPtr<UTexture2D> TubeFillAether = nullptr;
	TWeakObjectPtr<UTexture2D> TubeFillEmber = nullptr;
	TWeakObjectPtr<UTexture2D> TubeFillCrimson = nullptr;
	TWeakObjectPtr<UTexture2D> SliderWoodTrack = nullptr;
	TWeakObjectPtr<UTexture2D> SliderBrassLever = nullptr;
	TWeakObjectPtr<UTexture2D> GearSmall = nullptr;
	TWeakObjectPtr<UTexture2D> GearLarge = nullptr;
	TWeakObjectPtr<UTexture2D> GaugeBrassDial = nullptr;
	TWeakObjectPtr<UTexture2D> GaugeNeedle = nullptr;
	TWeakObjectPtr<UTexture2D> GaugeGlass = nullptr;
	TWeakObjectPtr<UTexture2D> CompassAstrolabeRing = nullptr;
	TWeakObjectPtr<UTexture2D> RadialWoodWheel = nullptr;
	TWeakObjectPtr<UTexture2D> HotbarBeam = nullptr;
	TWeakObjectPtr<UTexture2D> GrimoireBackdrop = nullptr;
	TWeakObjectPtr<UTexture2D> SocketInputArrow = nullptr;
	TWeakObjectPtr<UTexture2D> SocketOutputArrow = nullptr;
	TWeakObjectPtr<UTexture2D> SpireBackdrop = nullptr;
	TWeakObjectPtr<UTexture2D> SpireSlotCard = nullptr;
	TWeakObjectPtr<UTexture2D> GuildCrest = nullptr;
	TWeakObjectPtr<UTexture2D> SpirePhase[5] = { nullptr, nullptr, nullptr, nullptr, nullptr };
	TWeakObjectPtr<UTexture2D> LaunchConsoleBG = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchAstrolabeKnob = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchAscensionLever = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchSliderHandle = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchDustGrimoires = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchFeedFamiliar = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchWarmTea = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchRitualBtnNormal = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchRitualBtnGlow = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchRuneSwitchOff = nullptr;
	TWeakObjectPtr<UTexture2D> LaunchRuneSwitchOn = nullptr;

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
	FSlateBrush BrushCoverBrassHatch;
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
	FSlateBrush BrushLaunchConsoleBG;
	FSlateBrush BrushLaunchAstrolabeKnob;
	FSlateBrush BrushLaunchAscensionLever;
	FSlateBrush BrushLaunchSliderHandle;
	FSlateBrush BrushLaunchRitualBtnNormal;
	FSlateBrush BrushLaunchRitualBtnGlow;
	FSlateBrush BrushLaunchRuneSwitchOff;
	FSlateBrush BrushLaunchRuneSwitchOn;
};

enum EFFUIClassFlags : uint8
{
	kUIClass_None                  = 0,
	kUIClass_ProjectAssembly       = 1 << 0,
	kUIClass_AlwaysNormalizeTitles = 1 << 1,
	kUIClass_AlwaysPerFrameHud     = 1 << 2,
	kUIClass_PresentationSlideSkip = 1 << 3,
	kUIClass_DynamicThemeRefresh   = 1 << 4,
};

FFFUIThemeBrushes GThemeBrushes;
TSet<TWeakObjectPtr<UUserWidget>> GThemedWidgetInstances;
TArray<TWeakObjectPtr<UWidget>> GAnimatedGearWidgets;
TArray<TWeakObjectPtr<UWidget>> GAnimatedCompassWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveSpireWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveLaunchWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveAlwaysOnHudWidgets;
TMap<TWeakObjectPtr<UWidget>, uint8> GLaunchBigButtonIconRole;
TMap<TWeakObjectPtr<UClass>, uint8> GCachedWidgetClassFlags;

uint8 GetCachedWidgetClassFlags(UClass* Cls)
{
	if (!IsValid(Cls))
	{
		return kUIClass_None;
	}
	if (const uint8* Found = GCachedWidgetClassFlags.Find(Cls))
	{
		return *Found;
	}
	const FString ClsName = Cls->GetName();
	const FTCHARToUTF8 ClsUtf8(*ClsName);
	const std::string_view ClsView(ClsUtf8.Get(), ClsUtf8.Length());

	uint8 Flags = kUIClass_None;
	if (ClsName.Contains(TEXT("FFPresentationSlideWidget")))
	{
		Flags |= kUIClass_PresentationSlideSkip;
	}
	if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(ClsView))
	{
		Flags |= kUIClass_ProjectAssembly;
	}
	if (FantisFactoryUI::ShouldAlwaysNormalizeFantasyTitlesClass(ClsView))
	{
		Flags |= kUIClass_AlwaysNormalizeTitles;
	}
	if (FantisFactoryUI::ShouldAlwaysNormalizePerFrameHudClass(ClsView))
	{
		Flags |= kUIClass_AlwaysPerFrameHud;
	}
	if (ClsName.Contains(TEXT("TradingPost"))
		|| ClsName.Contains(TEXT("BPW_Hub_"))
		|| ClsName.Contains(TEXT("ProductionDisplay"))
		|| ClsName.Contains(TEXT("Manufacturing"))
		|| ClsName.Contains(TEXT("ResourceSinkShop"))
		|| ClsName.Contains(TEXT("Overclock"))
		|| ClsName.Contains(TEXT("PlayerEquipmentInventory"))
		|| ClsName.Contains(TEXT("Widget_Window_DarkMode")))
	{
		Flags |= kUIClass_DynamicThemeRefresh;
	}
	GCachedWidgetClassFlags.Add(Cls, Flags);
	return Flags;
}

void ApplyAlwaysOnFantasyUIOverrides();

bool IsLiveMountedWidget(const UUserWidget* Inst)
{
	return IsValid(Inst)
		&& !IsArchetypeOrTemplateWidget(Inst)
		&& (Inst->IsInViewport() || Inst->GetParent() != nullptr || Inst->GetCachedWidget().IsValid());
}

class FFFUIThemeSnapshotStore final : public FGCObject
{
public:
	FFFUIThemeSnapshotStore()
		: SlateBrushStruct(FSlateBrush::StaticStruct())
		, ButtonStyleStruct(FButtonStyle::StaticStruct())
		, EditableTextBoxStyleStruct(FEditableTextBoxStyle::StaticStruct())
		, EditableTextStyleStruct(FEditableTextStyle::StaticStruct())
		, CheckBoxStyleStruct(FCheckBoxStyle::StaticStruct())
		, ScrollBarStyleStruct(FScrollBarStyle::StaticStruct())
		, ProgressBarStyleStruct(FProgressBarStyle::StaticStruct())
		, SliderStyleStruct(FSliderStyle::StaticStruct())
		, TextBlockStyleStruct(FTextBlockStyle::StaticStruct())
	{
	}

	virtual void AddReferencedObjects(FReferenceCollector& Collector) override
	{
		for (TPair<TWeakObjectPtr<UWidget>, TSharedRef<FFFOriginalWidgetSnapshot>>& Pair : Snapshots)
		{
			const UWidget* Widget = Pair.Key.GetEvenIfUnreachable();
			if (!Widget || Widget->HasAnyFlags(RF_BeginDestroyed | RF_FinishDestroyed))
			{
				continue;
			}

			FFFOriginalWidgetSnapshot& Snap = Pair.Value.Get();
			switch (Snap.Kind)
			{
			case FFFOriginalWidgetSnapshot::EKind::Image:
			case FFFOriginalWidgetSnapshot::EKind::Border:
				Collector.AddPropertyReferencesWithStructARO(SlateBrushStruct, &Snap.Brush);
				break;
			case FFFOriginalWidgetSnapshot::EKind::Button:
				Collector.AddPropertyReferencesWithStructARO(ButtonStyleStruct, &Snap.ButtonStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::EditableTextBox:
				Collector.AddPropertyReferencesWithStructARO(EditableTextBoxStyleStruct, &Snap.EditBoxStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::EditableText:
				Collector.AddPropertyReferencesWithStructARO(EditableTextStyleStruct, &Snap.EditTextStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::CheckBox:
				Collector.AddPropertyReferencesWithStructARO(CheckBoxStyleStruct, &Snap.CheckBoxStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::ScrollBox:
				Collector.AddPropertyReferencesWithStructARO(ScrollBarStyleStruct, &Snap.ScrollBarStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::ProgressBar:
				Collector.AddPropertyReferencesWithStructARO(ProgressBarStyleStruct, &Snap.ProgressBarStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::Slider:
				Collector.AddPropertyReferencesWithStructARO(SliderStyleStruct, &Snap.SliderStyle);
				break;
			case FFFOriginalWidgetSnapshot::EKind::RichTextBlock:
				if (Snap.bHadRichStyleOverride)
				{
					Collector.AddPropertyReferencesWithStructARO(TextBlockStyleStruct, &Snap.RichTextStyle);
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::TextBlock:
				break;
			}
		}
	}

	virtual FString GetReferencerName() const override
	{
		return TEXT("FFFUIThemeSnapshotStore");
	}

	TMap<TWeakObjectPtr<UWidget>, TSharedRef<FFFOriginalWidgetSnapshot>> Snapshots;

private:
	const UScriptStruct* SlateBrushStruct = nullptr;
	const UScriptStruct* ButtonStyleStruct = nullptr;
	const UScriptStruct* EditableTextBoxStyleStruct = nullptr;
	const UScriptStruct* EditableTextStyleStruct = nullptr;
	const UScriptStruct* CheckBoxStyleStruct = nullptr;
	const UScriptStruct* ScrollBarStyleStruct = nullptr;
	const UScriptStruct* ProgressBarStyleStruct = nullptr;
	const UScriptStruct* SliderStyleStruct = nullptr;
	const UScriptStruct* TextBlockStyleStruct = nullptr;
};

TUniquePtr<FFFUIThemeSnapshotStore> GSnapshotStore;

FFFUIThemeSnapshotStore* EnsureSnapshotStore()
{
	if (!IsInGameThread() || IsRunningCommandlet() || IsEngineExitRequested())
	{
		return nullptr;
	}
	if (!GSnapshotStore)
	{
		GSnapshotStore = MakeUnique<FFFUIThemeSnapshotStore>();
	}
	return GSnapshotStore.Get();
}

template <typename WidgetType>
void PruneWeakArray(TArray<TWeakObjectPtr<WidgetType>>& Widgets, const UWorld* CleanupWorld = nullptr)
{
	for (int32 i = Widgets.Num() - 1; i >= 0; --i)
	{
		WidgetType* Widget = Widgets[i].Get();
		if (!IsValid(Widget) || (CleanupWorld != nullptr && Widget->GetWorld() == CleanupWorld))
		{
			Widgets.RemoveAtSwap(i);
		}
	}
}

void PruneThemedWidgetInstances(const UWorld* CleanupWorld = nullptr)
{
	for (auto It = GThemedWidgetInstances.CreateIterator(); It; ++It)
	{
		UUserWidget* Inst = It->Get();
		if (!IsValid(Inst) || (CleanupWorld != nullptr && Inst->GetWorld() == CleanupWorld))
		{
			It.RemoveCurrent();
		}
	}
}

void OnWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (!IsInGameThread())
	{
		return;
	}
	if (GSnapshotStore)
	{
		for (auto It = GSnapshotStore->Snapshots.CreateIterator(); It; ++It)
		{
			if (It.Value()->bIsArchetype)
			{
				continue;
			}
			UWidget* Widget = It.Key().Get();
			if (!IsValid(Widget) || (World != nullptr && Widget->GetWorld() == World))
			{
				It.RemoveCurrent();
			}
		}
	}
	PruneThemedWidgetInstances(World);
	PruneWeakArray(GAnimatedGearWidgets, World);
	PruneWeakArray(GAnimatedCompassWidgets, World);
	PruneWeakArray(GActiveSpireWidgets, World);
	PruneWeakArray(GActiveLaunchWidgets, World);
	PruneWeakArray(GActiveAlwaysOnHudWidgets, World);
	for (auto It = GLaunchBigButtonIconRole.CreateIterator(); It; ++It)
	{
		UWidget* Widget = It.Key().Get();
		if (!IsValid(Widget) || (World != nullptr && Widget->GetWorld() == World))
		{
			It.RemoveCurrent();
		}
	}
}

void OnPostGarbageCollect()
{
	if (!IsInGameThread())
	{
		return;
	}
	if (GSnapshotStore)
	{
		for (auto It = GSnapshotStore->Snapshots.CreateIterator(); It; ++It)
		{
			if (!It.Key().IsValid())
			{
				It.RemoveCurrent();
			}
		}
	}
	PruneThemedWidgetInstances();
	PruneWeakArray(GAnimatedGearWidgets);
	PruneWeakArray(GAnimatedCompassWidgets);
	PruneWeakArray(GActiveSpireWidgets);
	PruneWeakArray(GActiveLaunchWidgets);
	PruneWeakArray(GActiveAlwaysOnHudWidgets);
	for (auto It = GLaunchBigButtonIconRole.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GCachedWidgetClassFlags.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

FFFOriginalWidgetSnapshot* SnapshotOriginalIfNeeded(UWidget* Widget, const bool bIsArchetype)
{
	if (!IsValid(Widget) || !IsInGameThread())
	{
		return nullptr;
	}
	FFFUIThemeSnapshotStore* Store = EnsureSnapshotStore();
	if (!Store)
	{
		return nullptr;
	}
	if (TSharedRef<FFFOriginalWidgetSnapshot>* Existing = Store->Snapshots.Find(Widget))
	{
		return &(*Existing).Get();
	}

	TSharedRef<FFFOriginalWidgetSnapshot> Snap = MakeShared<FFFOriginalWidgetSnapshot>();
	Snap->bIsArchetype = bIsArchetype || IsArchetypeOrTemplateWidget(Widget);
	Snap->RenderOpacity = Widget->GetRenderOpacity();
	Snap->RenderTransform = Widget->GetRenderTransform();
	Snap->RenderTransformPivot = Widget->GetRenderTransformPivot();

	if (UImage* Img = Cast<UImage>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::Image;
		Snap->Brush = Img->GetBrush();
		Snap->ColorAndOpacity = Img->GetColorAndOpacity();
	}
	else if (UBorder* Border = Cast<UBorder>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::Border;
		Snap->Brush = Border->Background;
		Snap->ColorAndOpacity = Border->GetBrushColor();
		Snap->Padding = Border->GetPadding();
	}
	else if (UButton* Btn = Cast<UButton>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::Button;
		Snap->ButtonStyle = Btn->GetStyle();
	}
	else if (UEditableTextBox* EditBox = Cast<UEditableTextBox>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::EditableTextBox;
		Snap->EditBoxStyle = EditBox->WidgetStyle;
	}
	else if (UEditableText* EditTxt = Cast<UEditableText>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::EditableText;
		Snap->EditTextStyle = EditTxt->WidgetStyle;
	}
	else if (UCheckBox* Check = Cast<UCheckBox>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::CheckBox;
		Snap->CheckBoxStyle = Check->GetWidgetStyle();
	}
	else if (UScrollBox* Scroll = Cast<UScrollBox>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::ScrollBox;
		Snap->ScrollBarStyle = Scroll->GetWidgetBarStyle();
	}
	else if (UProgressBar* Bar = Cast<UProgressBar>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::ProgressBar;
		Snap->ProgressBarStyle = Bar->GetWidgetStyle();
		Snap->ColorAndOpacity = Bar->GetFillColorAndOpacity();
	}
	else if (USlider* Slider = Cast<USlider>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::Slider;
		Snap->SliderStyle = Slider->GetWidgetStyle();
	}
	else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::TextBlock;
		Snap->Text = Txt->GetText();
		Snap->SlateColor = Txt->GetColorAndOpacity();
		Snap->OverflowPolicy = Txt->GetTextOverflowPolicy();
	}
	else if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::RichTextBlock;
		Snap->Text = RichTxt->GetText();
		static const FBoolProperty* OverrideProp = FindFProperty<FBoolProperty>(
			URichTextBlock::StaticClass(), TEXT("bOverrideDefaultStyle"));
		static const FStructProperty* StyleProp = FindFProperty<FStructProperty>(
			URichTextBlock::StaticClass(), TEXT("DefaultTextStyleOverride"));
		if (OverrideProp && OverrideProp->GetPropertyValue_InContainer(RichTxt))
		{
			Snap->bHadRichStyleOverride = true;
			if (StyleProp && StyleProp->Struct == FTextBlockStyle::StaticStruct())
			{
				StyleProp->CopyCompleteValue(&Snap->RichTextStyle, StyleProp->ContainerPtrToValuePtr<void>(RichTxt));
			}
		}
	}
	else
	{
		return nullptr;
	}

	Store->Snapshots.Add(Widget, Snap);
	return &Snap.Get();
}

void CancelDeferredThemeSync()
{
	if (GDeferredToggleTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GDeferredToggleTickerHandle);
		GDeferredToggleTickerHandle.Reset();
	}
}

void RestoreAllOriginalUI()
{
	if (!IsInGameThread())
	{
		return;
	}
	CancelDeferredThemeSync();

	int32 RestoredCount = 0;
	if (GSnapshotStore)
	{
		for (auto It = GSnapshotStore->Snapshots.CreateIterator(); It; ++It)
		{
			UWidget* Widget = It.Key().Get();
			if (!IsValid(Widget))
			{
				continue;
			}
			const FFFOriginalWidgetSnapshot& Snap = It.Value().Get();
			if (Snap.bModifiedRenderOpacity)
			{
				Widget->SetRenderOpacity(Snap.RenderOpacity);
			}
			if (Snap.bModifiedRenderTransform)
			{
				Widget->SetRenderTransform(Snap.RenderTransform);
				Widget->SetRenderTransformPivot(Snap.RenderTransformPivot);
			}

			switch (Snap.Kind)
			{
			case FFFOriginalWidgetSnapshot::EKind::Image:
				if (UImage* Img = Cast<UImage>(Widget))
				{
					Img->SetBrush(Snap.Brush);
					Img->SetColorAndOpacity(Snap.ColorAndOpacity);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::Border:
				if (UBorder* Border = Cast<UBorder>(Widget))
				{
					Border->SetBrush(Snap.Brush);
					Border->SetBrushColor(Snap.ColorAndOpacity);
					if (Snap.bModifiedPadding)
					{
						Border->SetPadding(Snap.Padding);
					}
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::Button:
				if (UButton* Btn = Cast<UButton>(Widget))
				{
					Btn->SetStyle(Snap.ButtonStyle);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::EditableTextBox:
				if (UEditableTextBox* EditBox = Cast<UEditableTextBox>(Widget))
				{
					EditBox->WidgetStyle = Snap.EditBoxStyle;
					EditBox->SynchronizeProperties();
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::EditableText:
				if (UEditableText* EditTxt = Cast<UEditableText>(Widget))
				{
					EditTxt->SetWidgetStyle(Snap.EditTextStyle);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::CheckBox:
				if (UCheckBox* Check = Cast<UCheckBox>(Widget))
				{
					Check->SetWidgetStyle(Snap.CheckBoxStyle);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::ScrollBox:
				if (UScrollBox* Scroll = Cast<UScrollBox>(Widget))
				{
					Scroll->SetWidgetBarStyle(Snap.ScrollBarStyle);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::ProgressBar:
				if (UProgressBar* Bar = Cast<UProgressBar>(Widget))
				{
					Bar->SetWidgetStyle(Snap.ProgressBarStyle);
					Bar->SetFillColorAndOpacity(Snap.ColorAndOpacity);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::Slider:
				if (USlider* Slider = Cast<USlider>(Widget))
				{
					Slider->SetWidgetStyle(Snap.SliderStyle);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::TextBlock:
				if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
				{
					if (Snap.bModifiedText)
					{
						Txt->SetText(Snap.Text);
					}
					Txt->SetColorAndOpacity(Snap.SlateColor);
					Txt->SetTextOverflowPolicy(Snap.OverflowPolicy);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::RichTextBlock:
				if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
				{
					if (Snap.bModifiedText)
					{
						RichTxt->SetText(Snap.Text);
					}
					if (Snap.bHadRichStyleOverride)
					{
						RichTxt->SetDefaultTextStyle(Snap.RichTextStyle);
					}
					else
					{
						RichTxt->ClearAllDefaultStyleOverrides();
					}
					++RestoredCount;
				}
				break;
			}
		}

		GSnapshotStore->Snapshots.Empty();
	}

	GThemedWidgetInstances.Empty();
	GAnimatedGearWidgets.Empty();
	GAnimatedCompassWidgets.Empty();
	GActiveSpireWidgets.Empty();
	ApplyAlwaysOnFantasyUIOverrides();

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisUIThemePatcher: Steampunk HUD & Menu Overhaul disabled; restored %d widget(s) to vanilla."),
		RestoredCount);
}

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


void MakeBoxBrush(FSlateBrush& OutBrush, const TWeakObjectPtr<UTexture2D>& Tex, const FVector2D& Size, const FMargin& Margin)
{
	UTexture2D* Resolved = Tex.IsValid() ? Tex.Get() : GThemeBrushes.PanelMahogany.Get();
	OutBrush = FSlateBrush();
	OutBrush.SetResourceObject(Resolved);
	OutBrush.ImageSize = Size;
	OutBrush.DrawAs = Resolved ? ESlateBrushDrawType::Box : ESlateBrushDrawType::NoDrawType;
	OutBrush.Margin = Margin;
	OutBrush.Tiling = ESlateBrushTileType::NoTile;
}

void MakeImageBrush(FSlateBrush& OutBrush, const TWeakObjectPtr<UTexture2D>& Tex, const FVector2D& Size)
{
	UTexture2D* Resolved = Tex.Get();
	OutBrush = FSlateBrush();
	OutBrush.SetResourceObject(Resolved);
	OutBrush.ImageSize = Size;
	OutBrush.DrawAs = Resolved ? ESlateBrushDrawType::Image : ESlateBrushDrawType::NoDrawType;
	OutBrush.Tiling = ESlateBrushTileType::NoTile;
}

bool EnsureThemeBrushesLoaded()
{
	if (GThemeBrushes.bLoaded && GThemeBrushes.PanelMahogany.IsValid())
	{
		return true;
	}
	GThemeBrushes.bLoaded = false;

	bool bAllLoaded = true;
	auto LoadTex = [&bAllLoaded](const TCHAR* Path) -> UTexture2D*
	{
		UTexture2D* Tex = LoadKeepUITex(Path);
		if (!IsValid(Tex))
		{
			bAllLoaded = false;
		}
		return Tex;
	};

	GThemeBrushes.PanelMahogany = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Panel_Mahogany.T_UI_FF_Panel_Mahogany"));
	GThemeBrushes.PanelSidebarWalnut = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Panel_SidebarWalnut.T_UI_FF_Panel_SidebarWalnut"));
	GThemeBrushes.PanelAgedOak = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Panel_AgedOak.T_UI_FF_Panel_AgedOak"));
	GThemeBrushes.InputWalnutField = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Input_WalnutField.T_UI_FF_Input_WalnutField"));
	GThemeBrushes.SubHeaderBrassBar = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_SubHeader_BrassBar.T_UI_FF_SubHeader_BrassBar"));
	GThemeBrushes.TabInactive = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tab_Inactive.T_UI_FF_Tab_Inactive"));
	GThemeBrushes.TabActive = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tab_Active.T_UI_FF_Tab_Active"));
	GThemeBrushes.SelectionBrassGlow = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Selection_BrassGlow.T_UI_FF_Selection_BrassGlow"));
	GThemeBrushes.BannerWarningParchment = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Banner_WarningParchment.T_UI_FF_Banner_WarningParchment"));
	GThemeBrushes.KeepCourierCrest = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Keep_CourierCrest.T_UI_FF_Keep_CourierCrest"));
	GThemeBrushes.GridAetherNotice = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Grid_AetherNotice.T_UI_FF_Grid_AetherNotice"));
	GThemeBrushes.CoverBrassHatch = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Cover_BrassHatch.T_UI_FF_Cover_BrassHatch"));
	GThemeBrushes.PanelParchment = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Panel_Parchment.T_UI_FF_Panel_Parchment"));
	GThemeBrushes.HeaderBrassPlaque = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Header_BrassPlaque.T_UI_FF_Header_BrassPlaque"));
	GThemeBrushes.BtnNormal = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Btn_Normal.T_UI_FF_Btn_Normal"));
	GThemeBrushes.BtnHover = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Btn_Hover.T_UI_FF_Btn_Hover"));
	GThemeBrushes.BtnPressed = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Btn_Pressed.T_UI_FF_Btn_Pressed"));
	GThemeBrushes.SlotCopperFelt = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Slot_CopperFelt.T_UI_FF_Slot_CopperFelt"));
	GThemeBrushes.SlotActiveRune = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Slot_ActiveRune.T_UI_FF_Slot_ActiveRune"));
	GThemeBrushes.TubeFrame = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tube_Frame.T_UI_FF_Tube_Frame"));
	GThemeBrushes.TubeFillAether = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tube_FillAether.T_UI_FF_Tube_FillAether"));
	GThemeBrushes.TubeFillEmber = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tube_FillEmber.T_UI_FF_Tube_FillEmber"));
	GThemeBrushes.TubeFillCrimson = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Tube_FillCrimson.T_UI_FF_Tube_FillCrimson"));
	GThemeBrushes.SliderWoodTrack = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Slider_WoodTrack.T_UI_FF_Slider_WoodTrack"));
	GThemeBrushes.SliderBrassLever = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Slider_BrassLever.T_UI_FF_Slider_BrassLever"));
	GThemeBrushes.GearSmall = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Gear_Small.T_UI_FF_Gear_Small"));
	GThemeBrushes.GearLarge = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Gear_Large.T_UI_FF_Gear_Large"));
	GThemeBrushes.GaugeBrassDial = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Gauge_BrassDial.T_UI_FF_Gauge_BrassDial"));
	GThemeBrushes.GaugeNeedle = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Gauge_Needle.T_UI_FF_Gauge_Needle"));
	GThemeBrushes.GaugeGlass = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Gauge_Glass.T_UI_FF_Gauge_Glass"));
	GThemeBrushes.CompassAstrolabeRing = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Compass_AstrolabeRing.T_UI_FF_Compass_AstrolabeRing"));
	GThemeBrushes.RadialWoodWheel = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Radial_WoodWheel.T_UI_FF_Radial_WoodWheel"));
	GThemeBrushes.HotbarBeam = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Hotbar_Beam.T_UI_FF_Hotbar_Beam"));
	GThemeBrushes.GrimoireBackdrop = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Grimoire_Backdrop.T_UI_FF_Grimoire_Backdrop"));
	GThemeBrushes.SocketInputArrow = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Socket_InputArrow.T_UI_FF_Socket_InputArrow"));
	GThemeBrushes.SocketOutputArrow = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Socket_OutputArrow.T_UI_FF_Socket_OutputArrow"));
	GThemeBrushes.SpireBackdrop = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Backdrop.T_UI_FF_Spire_Backdrop"));
	GThemeBrushes.SpireSlotCard = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_SlotCard.T_UI_FF_Spire_SlotCard"));
	GThemeBrushes.GuildCrest = LoadTex(TEXT("/FantisFactoryIcons/UI/Slides/T_FF_Slide_GuildCrest.T_FF_Slide_GuildCrest"));
	GThemeBrushes.SpirePhase[0] = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Phase0.T_UI_FF_Spire_Phase0"));
	GThemeBrushes.SpirePhase[1] = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Phase1.T_UI_FF_Spire_Phase1"));
	GThemeBrushes.SpirePhase[2] = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Phase2.T_UI_FF_Spire_Phase2"));
	GThemeBrushes.SpirePhase[3] = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Phase3.T_UI_FF_Spire_Phase3"));
	GThemeBrushes.SpirePhase[4] = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Spire_Phase4.T_UI_FF_Spire_Phase4"));
	GThemeBrushes.LaunchConsoleBG = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_ConsoleBG.T_UI_FF_Launch_ConsoleBG"));
	GThemeBrushes.LaunchAstrolabeKnob = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_AstrolabeKnob.T_UI_FF_Launch_AstrolabeKnob"));
	GThemeBrushes.LaunchAscensionLever = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_AscensionLever.T_UI_FF_Launch_AscensionLever"));
	GThemeBrushes.LaunchSliderHandle = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_SliderHandle.T_UI_FF_Launch_SliderHandle"));
	GThemeBrushes.LaunchDustGrimoires = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_DustGrimoires.T_UI_FF_Launch_DustGrimoires"));
	GThemeBrushes.LaunchFeedFamiliar = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_FeedFamiliar.T_UI_FF_Launch_FeedFamiliar"));
	GThemeBrushes.LaunchWarmTea = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_WarmTea.T_UI_FF_Launch_WarmTea"));
	GThemeBrushes.LaunchRitualBtnNormal = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_RitualBtnNormal.T_UI_FF_Launch_RitualBtnNormal"));
	GThemeBrushes.LaunchRitualBtnGlow = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_RitualBtnGlow.T_UI_FF_Launch_RitualBtnGlow"));
	GThemeBrushes.LaunchRuneSwitchOff = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_RuneSwitchOff.T_UI_FF_Launch_RuneSwitchOff"));
	GThemeBrushes.LaunchRuneSwitchOn = LoadTex(TEXT("/FantisFactoryIcons/UI/Theme/T_UI_FF_Launch_RuneSwitchOn.T_UI_FF_Launch_RuneSwitchOn"));

	if (!GThemeBrushes.PanelMahogany.IsValid())
	{
		return false;
	}
	GThemeBrushes.bLoaded = bAllLoaded;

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
	MakeBoxBrush(GThemeBrushes.BrushCoverBrassHatch, GThemeBrushes.CoverBrassHatch, FVector2D(384.0, 160.0), FMargin(0.12f, 0.28f));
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
	MakeImageBrush(GThemeBrushes.BrushLaunchConsoleBG, GThemeBrushes.LaunchConsoleBG, FVector2D(1546.0, 1024.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchAstrolabeKnob, GThemeBrushes.LaunchAstrolabeKnob, FVector2D(256.0, 256.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchAscensionLever, GThemeBrushes.LaunchAscensionLever, FVector2D(512.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchSliderHandle, GThemeBrushes.LaunchSliderHandle, FVector2D(58.0, 26.0));
	MakeBoxBrush(GThemeBrushes.BrushLaunchRitualBtnNormal, GThemeBrushes.LaunchRitualBtnNormal, FVector2D(128.0, 128.0), FMargin(0.12f));
	MakeBoxBrush(GThemeBrushes.BrushLaunchRitualBtnGlow, GThemeBrushes.LaunchRitualBtnGlow, FVector2D(128.0, 128.0), FMargin(0.12f));
	MakeImageBrush(GThemeBrushes.BrushLaunchRuneSwitchOff, GThemeBrushes.LaunchRuneSwitchOff, FVector2D(64.0, 96.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchRuneSwitchOn, GThemeBrushes.LaunchRuneSwitchOn, FVector2D(64.0, 96.0));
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
	case EFFUIWidgetRole::CoverBrassHatch: return &GThemeBrushes.BrushCoverBrassHatch;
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
			const uint8 VisualPhase = FantisFactoryCore::ComputeSpireVisualPhase(
				Phase->mLastTierOfPhase, Phase->mPriority, GPM->GetGameIsCompleted());
			return FMath::Clamp(static_cast<int32>(VisualPhase) - 1, 0, 4);
		}
	}
	return 0;
}

bool PatchSpireWidget(UWidget* Widget, const FString& OuterClassName, const int32 SpirePhaseIdx, const bool bIsArchetype)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	if (!OuterClassName.Contains(TEXT("SpaceElevator"))
		&& !OuterClassName.Contains(TEXT("SpaceEleavtor")))
	{
		return false;
	}

	const FString WidgetName = Widget->GetName();

	if (UImage* Img = Cast<UImage>(Widget))
	{
		if (WidgetName.Equals(TEXT("mFicsitLogo"), ESearchCase::IgnoreCase) && GThemeBrushes.GuildCrest.IsValid())
		{
			UTexture2D* TargetTex = GThemeBrushes.GuildCrest.Get();
			if (Img->GetBrush().GetResourceObject() != TargetTex || Img->GetColorAndOpacity() != FLinearColor::White)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetBrushFromTexture(TargetTex, false);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mPhasePreview"), ESearchCase::IgnoreCase) && GThemeBrushes.SpirePhase[SpirePhaseIdx].IsValid())
		{
			UTexture2D* TargetTex = GThemeBrushes.SpirePhase[SpirePhaseIdx].Get();
			if (Img->GetBrush().GetResourceObject() != TargetTex || Img->GetColorAndOpacity() != FLinearColor::White)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetBrushFromTexture(TargetTex, false);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			return true;
		}
		if ((WidgetName.Equals(TEXT("mBackdrop"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("Background"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BG"), ESearchCase::IgnoreCase))
			&& GThemeBrushes.SpireBackdrop.IsValid())
		{
			UTexture2D* TargetTex = GThemeBrushes.SpireBackdrop.Get();
			if (Img->GetBrush().GetResourceObject() != TargetTex || Img->GetColorAndOpacity() != FLinearColor::White)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetBrushFromTexture(TargetTex, false);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mLever"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex);
			if (Img->GetColorAndOpacity() != TargetCol)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mCapsule"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex);
			if (Img->GetColorAndOpacity() != TargetCol)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mLeverScreen"), ESearchCase::IgnoreCase))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kEmberAmberHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmark"), ESearchCase::IgnoreCase))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAetherCyanHex));
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmarkBG"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BackgroundImage"), ESearchCase::IgnoreCase))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
			if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, bIsArchetype))
			{
				Snap->bModifiedText = true;
			}
			Txt->SetText(NSLOCTEXT("FantisFactory", "SpireGreatWorkHeader", "THE GREAT WORK"));
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			return true;
		}
		if (WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase))
		{
			if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, bIsArchetype))
			{
				Snap->bModifiedText = true;
			}
			Txt->SetText(NSLOCTEXT("FantisFactory", "SpireConsoleTitle", "SPIRE OF ASCENSION"));
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			return true;
		}
		if (WidgetName.Equals(TEXT("mPhaseName"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("mPhaseText"), ESearchCase::IgnoreCase))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex)));
			return true;
		}
		SnapshotOriginalIfNeeded(Widget, bIsArchetype);
		Txt->SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
		return true;
	}
	return false;
}

bool ReadLaunchFloatProp(const UObject* Obj, const TCHAR* PropName, float& OutVal)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return false;
	}
	if (const FNumericProperty* NumProp = CastField<FNumericProperty>(Obj->GetClass()->FindPropertyByName(PropName)))
	{
		if (NumProp->IsFloatingPoint())
		{
			OutVal = static_cast<float>(NumProp->GetFloatingPointPropertyValue(NumProp->ContainerPtrToValuePtr<void>(Obj)));
			return true;
		}
		if (NumProp->IsInteger())
		{
			OutVal = static_cast<float>(NumProp->GetSignedIntPropertyValue(NumProp->ContainerPtrToValuePtr<void>(Obj)));
			return true;
		}
	}
	return false;
}

bool ReadLaunchBoolProp(const UObject* Obj, const TCHAR* PropName, bool& OutVal)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return false;
	}
	if (const FBoolProperty* BoolProp = CastField<FBoolProperty>(Obj->GetClass()->FindPropertyByName(PropName)))
	{
		OutVal = BoolProp->GetPropertyValue_InContainer(Obj);
		return true;
	}
	return false;
}

UObject* ReadLaunchObjectProp(const UObject* Obj, const TCHAR* PropName)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return nullptr;
	}
	if (const FObjectPropertyBase* ObjProp = CastField<FObjectPropertyBase>(Obj->GetClass()->FindPropertyByName(PropName)))
	{
		return ObjProp->GetObjectPropertyValue_InContainer(Obj);
	}
	return nullptr;
}

bool TryNormalizeHeaderFText(const FText& CurText, FText& OutRenamedText)
{
	const FString CurStr = CurText.ToString();
	if (CurStr.IsEmpty())
	{
		return false;
	}
	const FTCHARToUTF8 CurUtf8(*CurStr);
	const std::string Renamed = FantisFactoryUI::RewriteAlwaysOnFantasyUIText(
		std::string_view(CurUtf8.Get(), CurUtf8.Length()));
	if (Renamed.empty())
	{
		return false;
	}
	const FUTF8ToTCHAR Conv(Renamed.data(), static_cast<int32>(Renamed.size()));
	const FString RenamedFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
	if (RenamedFStr == CurStr)
	{
		return false;
	}
	OutRenamedText = FText::FromString(RenamedFStr);
	return true;
}

uint8 ResolveAncestorWidgetFlags(const UWidget* Widget)
{
	uint8 Combined = kUIClass_None;
	if (!IsValid(Widget))
	{
		return Combined;
	}
	const UUserWidget* UserW = Cast<UUserWidget>(Widget);
	if (!UserW)
	{
		UserW = Widget->GetTypedOuter<UUserWidget>();
	}
	for (int32 Depth = 0; Depth < 8 && IsValid(UserW); ++Depth)
	{
		Combined |= GetCachedWidgetClassFlags(UserW->GetClass());
		if ((Combined & kUIClass_PresentationSlideSkip) != 0)
		{
			return Combined;
		}
		const UUserWidget* NextUserW = nullptr;
		if (const UPanelWidget* ParentPanel = UserW->GetParent())
		{
			NextUserW = ParentPanel->GetTypedOuter<UUserWidget>();
		}
		if (!NextUserW)
		{
			NextUserW = UserW->GetTypedOuter<UUserWidget>();
		}
		if (NextUserW == UserW)
		{
			break;
		}
		UserW = NextUserW;
	}
	return Combined;
}

bool TryRewriteLiveSetText(const UWidget* Widget, const FText& InText, FText& OutRewritten)
{
	if (!IsInGameThread() || !IsValid(Widget) || InText.IsEmpty() || IsArchetypeOrTemplateWidget(Widget))
	{
		return false;
	}
	const uint8 Flags = ResolveAncestorWidgetFlags(Widget);
	if ((Flags & kUIClass_PresentationSlideSkip) != 0)
	{
		return false;
	}
	if ((Flags & kUIClass_ProjectAssembly) != 0)
	{
		const FString CurStr = InText.ToString();
		const FTCHARToUTF8 CurUtf8(*CurStr);
		const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
			std::string_view(CurUtf8.Get(), CurUtf8.Length()));
		const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
		const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
		if (RewrittenFStr != CurStr)
		{
			OutRewritten = FText::FromString(RewrittenFStr);
			return true;
		}
		return false;
	}
	if ((Flags & kUIClass_AlwaysNormalizeTitles) != 0)
	{
		return TryNormalizeHeaderFText(InText, OutRewritten);
	}
	return false;
}

void NormalizeHeaderFTextProperty(UObject* Obj, const TCHAR* PropName)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return;
	}
	if (const FTextProperty* TextProp = CastField<FTextProperty>(Obj->GetClass()->FindPropertyByName(PropName)))
	{
		FText RenamedText;
		if (TryNormalizeHeaderFText(TextProp->GetPropertyValue_InContainer(Obj), RenamedText))
		{
			TextProp->SetPropertyValue_InContainer(Obj, RenamedText);
		}
	}
}

void NormalizeWindowTabsArray(UObject* WindowObj)
{
	if (!IsValid(WindowObj) || !WindowObj->GetClass())
	{
		return;
	}
	const FArrayProperty* TabsProp = CastField<FArrayProperty>(WindowObj->GetClass()->FindPropertyByName(TEXT("mTabs")));
	if (!TabsProp)
	{
		return;
	}
	const FStructProperty* InnerStructProp = CastField<FStructProperty>(TabsProp->Inner);
	if (!InnerStructProp || !InnerStructProp->Struct)
	{
		return;
	}
	void* ArrayPtr = TabsProp->ContainerPtrToValuePtr<void>(WindowObj);
	FScriptArrayHelper Helper(TabsProp, ArrayPtr);
	for (int32 i = 0; i < Helper.Num(); ++i)
	{
		void* ElemPtr = Helper.GetRawPtr(i);
		for (TFieldIterator<FTextProperty> It(InnerStructProp->Struct); It; ++It)
		{
			const FTextProperty* FieldTextProp = *It;
			FText RenamedText;
			if (TryNormalizeHeaderFText(FieldTextProp->GetPropertyValue_InContainer(ElemPtr), RenamedText))
			{
				FieldTextProp->SetPropertyValue_InContainer(ElemPtr, RenamedText);
			}
		}
	}
}

void NormalizeWindowAndLabelProperties(UObject* Obj)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return;
	}
	NormalizeHeaderFTextProperty(Obj, TEXT("mTitleText"));
	NormalizeHeaderFTextProperty(Obj, TEXT("mTitle"));
	NormalizeHeaderFTextProperty(Obj, TEXT("mLabelText"));
	const FString ClsName = Obj->GetClass()->GetName();
	if (ClsName.Contains(TEXT("Widget_Window_DarkMode"), ESearchCase::IgnoreCase))
	{
		NormalizeWindowTabsArray(Obj);
	}
}

void NormalizeFantasyTitlesInWidgetTree(UWidgetTree* Tree, TSet<UWidgetTree*>& VisitedTrees)
{
	if (!IsValid(Tree) || VisitedTrees.Contains(Tree))
	{
		return;
	}
	VisitedTrees.Add(Tree);

	Tree->ForEachWidget([&](UWidget* Widget)
	{
		if (!IsValid(Widget))
		{
			return;
		}
		if (UUserWidget* Nested = Cast<UUserWidget>(Widget))
		{
			const FString NestedCls = Nested->GetClass() ? Nested->GetClass()->GetName() : FString();
			if (NestedCls.Contains(TEXT("FFPresentationSlideWidget")))
			{
				return;
			}
			const FTCHARToUTF8 NestedUtf8(*NestedCls);
			if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(NestedUtf8.Get(), NestedUtf8.Length())))
			{
				return;
			}
			NormalizeWindowAndLabelProperties(Nested);
			NormalizeFantasyTitlesInWidgetTree(Nested->WidgetTree, VisitedTrees);
			return;
		}
		if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
		{
			FText RenamedText;
			if (TryNormalizeHeaderFText(Txt->GetText(), RenamedText))
			{
				Txt->SetText(RenamedText);
			}
		}
		else if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
		{
			FText RenamedText;
			if (TryNormalizeHeaderFText(RichTxt->GetText(), RenamedText))
			{
				RichTxt->SetText(RenamedText);
			}
		}
	});
}

void RewriteFTextProperty(UObject* Obj, const TCHAR* PropName)
{
	if (!IsValid(Obj) || !Obj->GetClass())
	{
		return;
	}
	if (const FTextProperty* TextProp = CastField<FTextProperty>(Obj->GetClass()->FindPropertyByName(PropName)))
	{
		const FString CurStr = TextProp->GetPropertyValue_InContainer(Obj).ToString();
		const FTCHARToUTF8 CurUtf8(*CurStr);
		const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
			std::string_view(CurUtf8.Get(), CurUtf8.Length()));
		const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
		const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
		if (RewrittenFStr != CurStr)
		{
			TextProp->SetPropertyValue_InContainer(Obj, FText::FromString(RewrittenFStr));
		}
	}
}

void RewriteLaunchRichTextBlock(URichTextBlock* RichTxt, const FString& OuterClassName, const bool bIsArchetype)
{
	if (!IsValid(RichTxt))
	{
		return;
	}
	FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(RichTxt, bIsArchetype);
	const FString CurStr = RichTxt->GetText().ToString();
	const FTCHARToUTF8 CurUtf8(*CurStr);
	const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
		std::string_view(CurUtf8.Get(), CurUtf8.Length()));

	const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
	const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
	if (RewrittenFStr != CurStr)
	{
		if (Snap)
		{
			Snap->bModifiedText = true;
		}
		RichTxt->SetText(FText::FromString(RewrittenFStr));
	}

	const bool bIsLabelSub = OuterClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase);
	const FLinearColor RichCol = ToLinear(
		bIsLabelSub
			? FantisFactoryUI::Palette::kSepiaInkHex
			: FantisFactoryUI::Palette::kIvoryGoldHex);
	RichTxt->SetDefaultColorAndOpacity(FSlateColor(RichCol));
}

void RewriteLaunchTextBlock(UTextBlock* Txt, const FString& OuterClassName, const bool bIsArchetype)
{
	if (!IsValid(Txt))
	{
		return;
	}
	const FString WidgetName = Txt->GetName();
	const FString CurStr = Txt->GetText().ToString();
	const FTCHARToUTF8 CurUtf8(*CurStr);
	const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
		std::string_view(CurUtf8.Get(), CurUtf8.Length()));

	const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
	const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
	FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Txt, bIsArchetype);
	if (RewrittenFStr != CurStr)
	{
		if (Snap)
		{
			Snap->bModifiedText = true;
		}
		Txt->SetText(FText::FromString(RewrittenFStr));
	}

	FLinearColor TextCol = ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex);
	if (WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mLaunchLabel"), ESearchCase::IgnoreCase)
		|| OuterClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex);
	}
	else if (WidgetName.Equals(TEXT("mPaLaunchText"), ESearchCase::IgnoreCase))
	{
		TextCol = FLinearColor(1.0f, 0.85f, 0.44f, 1.0f);
		Txt->SetShadowOffset(FVector2D(1.5f, 1.5f));
		Txt->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.92f));
	}
	else if (WidgetName.Equals(TEXT("mInstructionLabel"), ESearchCase::IgnoreCase))
	{
		TextCol = FLinearColor(1.0f, 0.84f, 0.42f, 1.0f);
		Txt->SetRenderOpacity(1.0f);
		Txt->SetShadowOffset(FVector2D(1.5f, 1.5f));
		Txt->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.92f));
	}
	else if (WidgetName.Equals(TEXT("mInstructionTextObject"), ESearchCase::IgnoreCase))
	{
		TextCol = FLinearColor(1.0f, 0.97f, 0.90f, 1.0f);
		Txt->SetRenderOpacity(1.0f);
		Txt->SetShadowOffset(FVector2D(2.0f, 2.0f));
		Txt->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.95f));
		FSlateFontInfo Font = Txt->GetFont();
		if (Font.Size < 20.0f)
		{
			Font.Size = 20.0f;
			Txt->SetFont(Font);
		}
	}
	else if (WidgetName.Equals(TEXT("mFinalizingText"), ESearchCase::IgnoreCase))
	{
		TextCol = RewrittenFStr.Contains(TEXT("Harmonized"))
			? ToLinear(FantisFactoryUI::Palette::kAetherCyanHex)
			: ToLinear(FantisFactoryUI::Palette::kEmberAmberHex);
		Txt->SetRenderOpacity(1.0f);
		Txt->SetShadowOffset(FVector2D(1.5f, 1.5f));
		Txt->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.92f));
	}
	else if (WidgetName.Contains(TEXT("Instruction"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mValueText"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mValueTextObject"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mPreviousValueTextObject"), ESearchCase::IgnoreCase))
	{
		TextCol = FLinearColor(0.95f, 0.86f, 0.62f, 1.0f);
		Txt->SetRenderOpacity(1.0f);
		Txt->SetShadowOffset(FVector2D(1.0f, 1.0f));
		Txt->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.88f));
	}
	Txt->SetColorAndOpacity(FSlateColor(TextCol));
}

void PatchLaunchKnobSubWidget(UUserWidget* KnobWidget, const bool bIsArchetype)
{
	if (bIsArchetype || !IsValid(KnobWidget) || !IsValid(KnobWidget->WidgetTree))
	{
		return;
	}
	float KnobNorm = 0.5f;
	ReadLaunchFloatProp(KnobWidget, TEXT("mKnobAngle"), KnobNorm);
	if (UMaterialInstanceDynamic* KnobMID = Cast<UMaterialInstanceDynamic>(ReadLaunchObjectProp(KnobWidget, TEXT("mKnobMaterial"))))
	{
		const float MatAng = KnobMID->K2_GetScalarParameterValue(FName(TEXT("Angle")));
		if (MatAng > 0.001f)
		{
			KnobNorm = MatAng;
		}
	}
	const float KnobAngleDeg = (0.5f - KnobNorm) * 360.0f;

	KnobWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (UImage* Img = Cast<UImage>(Child))
		{
			const FString ChildName = Child->GetName();
			if (ChildName.Equals(TEXT("mKnobImg"), ESearchCase::IgnoreCase) && GThemeBrushes.LaunchAstrolabeKnob.IsValid())
			{
				if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Img, bIsArchetype))
				{
					Snap->bModifiedRenderTransform = true;
				}
				FSlateBrush B = GThemeBrushes.BrushLaunchAstrolabeKnob;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetColorAndOpacity(FLinearColor::White);
				Img->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
				Img->SetRenderTransformAngle(KnobAngleDeg);
			}
			else if (ChildName.StartsWith(TEXT("Image_")) || ChildName.StartsWith(TEXT("mStep")))
			{
				const FLinearColor CurC = Img->GetColorAndOpacity();
				if (CurC.R > 0.65f && CurC.G < 0.40f && CurC.B < 0.15f)
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
				}
			}
		}
	});
}

void PatchLaunchLeverSubWidget(UUserWidget* LeverWidget, const bool bIsArchetype)
{
	if (bIsArchetype || !IsValid(LeverWidget) || !IsValid(LeverWidget->WidgetTree))
	{
		return;
	}
	float LeverAlpha = 1.0f;
	float IsLit = 0.0f;
	if (UMaterialInstanceDynamic* LeverMID = Cast<UMaterialInstanceDynamic>(ReadLaunchObjectProp(LeverWidget, TEXT("mLeverMaterial"))))
	{
		LeverAlpha = LeverMID->K2_GetScalarParameterValue(FName(TEXT("LeverAlpha")));
		IsLit = LeverMID->K2_GetScalarParameterValue(FName(TEXT("IsLit")));
	}
	else
	{
		if (!ReadLaunchFloatProp(LeverWidget, TEXT("mCurrentLeverValue"), LeverAlpha))
		{
			if (const USlider* LeverSlider = Cast<USlider>(ReadLaunchObjectProp(LeverWidget, TEXT("mLaunchLeverSlider"))))
			{
				LeverAlpha = LeverSlider->GetValue();
			}
		}
		bool bLit = false;
		if (ReadLaunchBoolProp(LeverWidget, TEXT("mIsLit"), bLit))
		{
			IsLit = bLit ? 1.0f : 0.0f;
		}
	}
	LeverAlpha = FMath::Clamp(LeverAlpha, 0.0f, 1.0f);

	LeverWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (Child->GetName().Equals(TEXT("mLaunchLever"), ESearchCase::IgnoreCase) && GThemeBrushes.LaunchAscensionLever.IsValid())
			{
				if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Img, bIsArchetype))
				{
					Snap->bModifiedRenderTransform = true;
				}
				FSlateBrush B = GThemeBrushes.BrushLaunchAscensionLever;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
				FWidgetTransform Xform;
				Xform.Scale = FVector2D(0.86f, 0.22f);
				Xform.Translation = FVector2D(0.0f, FMath::Lerp(195.0f, -200.0f, LeverAlpha));
				Img->SetRenderTransform(Xform);
				Img->SetColorAndOpacity((IsLit > 0.5f)
					? FLinearColor(1.08f, 0.98f, 0.82f, 1.0f)
					: FLinearColor(0.75f, 0.65f, 0.52f, 1.0f));
			}
		}
	});
}

void PatchLaunchSwitchSubWidget(UUserWidget* SwitchWidget, const bool bIsArchetype)
{
	if (!IsValid(SwitchWidget) || !IsValid(SwitchWidget->WidgetTree))
	{
		return;
	}
	bool bIsOn = false;
	ReadLaunchBoolProp(SwitchWidget, TEXT("mIsOn"), bIsOn);
	UTexture2D* TargetTex = bIsOn ? GThemeBrushes.LaunchRuneSwitchOn.Get() : GThemeBrushes.LaunchRuneSwitchOff.Get();

	SwitchWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (UImage* Img = Cast<UImage>(Child))
		{
			const FString ChildName = Child->GetName();
			if (ChildName.Equals(TEXT("mButtonImage"), ESearchCase::IgnoreCase) && TargetTex)
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				FSlateBrush B = bIsOn ? GThemeBrushes.BrushLaunchRuneSwitchOn : GThemeBrushes.BrushLaunchRuneSwitchOff;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("ButtonPanel"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetColorAndOpacity(FLinearColor(0.58f, 0.44f, 0.28f, 1.0f));
			}
			else if (ChildName.Equals(TEXT("glow3"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetColorAndOpacity(FLinearColor(1.0f, 0.78f, 0.25f, 0.65f));
			}
		}
	});
}

void PatchLaunchBigButtonSubWidget(UUserWidget* BtnWidget, const bool bIsArchetype)
{
	if (!IsValid(BtnWidget) || !IsValid(BtnWidget->WidgetTree))
	{
		return;
	}

	uint8 ResolvedRole = 0;
	if (const uint8* Cached = GLaunchBigButtonIconRole.Find(BtnWidget))
	{
		ResolvedRole = *Cached;
	}
	else
	{
		const FString BtnWidgetName = BtnWidget->GetName();
		bool bFoundFromTex = false;
		if (const UObject* PropIcon = ReadLaunchObjectProp(BtnWidget, TEXT("mIcon")))
		{
			const FString ResName = PropIcon->GetName();
			if (ResName.Contains(TEXT("WipeWindows"), ESearchCase::IgnoreCase))
			{
				ResolvedRole = 0;
				bFoundFromTex = true;
			}
			else if (ResName.Contains(TEXT("CheckOil"), ESearchCase::IgnoreCase))
			{
				ResolvedRole = 1;
				bFoundFromTex = true;
			}
			else if (ResName.Contains(TEXT("HeatSeats"), ESearchCase::IgnoreCase))
			{
				ResolvedRole = 2;
				bFoundFromTex = true;
			}
		}
		if (!bFoundFromTex)
		{
			BtnWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
			{
				if (UImage* Img = Cast<UImage>(Child))
				{
					const FString ChildName = Child->GetName();
					if (ChildName.Equals(TEXT("ButtonIcon"), ESearchCase::IgnoreCase)
						|| ChildName.Equals(TEXT("mIcon"), ESearchCase::IgnoreCase))
					{
						if (const UObject* Res = Img->GetBrush().GetResourceObject())
						{
							const FString ResName = Res->GetName();
							if (ResName.Contains(TEXT("WipeWindows"), ESearchCase::IgnoreCase))
							{
								ResolvedRole = 0;
								bFoundFromTex = true;
							}
							else if (ResName.Contains(TEXT("CheckOil"), ESearchCase::IgnoreCase))
							{
								ResolvedRole = 1;
								bFoundFromTex = true;
							}
							else if (ResName.Contains(TEXT("HeatSeats"), ESearchCase::IgnoreCase))
							{
								ResolvedRole = 2;
								bFoundFromTex = true;
							}
						}
					}
				}
			});
		}
		if (!bFoundFromTex)
		{
			if (BtnWidgetName.EndsWith(TEXT("_1")))
			{
				ResolvedRole = 1;
			}
			else if (BtnWidgetName.EndsWith(TEXT("_2")))
			{
				ResolvedRole = 2;
			}
			else
			{
				ResolvedRole = 0;
			}
		}
		if (!bIsArchetype)
		{
			GLaunchBigButtonIconRole.Add(BtnWidget, ResolvedRole);
		}
	}

	UTexture2D* IconTex = (ResolvedRole == 1)
		? GThemeBrushes.LaunchFeedFamiliar.Get()
		: ((ResolvedRole == 2) ? GThemeBrushes.LaunchWarmTea.Get() : GThemeBrushes.LaunchDustGrimoires.Get());

	if (!bIsArchetype && IsValid(IconTex) && BtnWidget->GetClass())
	{
		if (const FObjectPropertyBase* IconProp = CastField<FObjectPropertyBase>(BtnWidget->GetClass()->FindPropertyByName(TEXT("mIcon"))))
		{
			if (IconProp->GetObjectPropertyValue_InContainer(BtnWidget) != IconTex)
			{
				IconProp->SetObjectPropertyValue_InContainer(BtnWidget, IconTex);
			}
		}
	}

	BtnWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (UImage* Img = Cast<UImage>(Child))
		{
			const FString ChildName = Child->GetName();
			if ((ChildName.Equals(TEXT("ButtonIcon"), ESearchCase::IgnoreCase)
					|| ChildName.Equals(TEXT("mIcon"), ESearchCase::IgnoreCase))
				&& IsValid(IconTex))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				FSlateBrush B = Img->GetBrush();
				B.SetResourceObject(IconTex);
				B.DrawAs = ESlateBrushDrawType::Image;
				B.ImageSize = FVector2D(68.0, 68.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			else if ((ChildName.Equals(TEXT("Idle"), ESearchCase::IgnoreCase)
					|| ChildName.Equals(TEXT("Disabled"), ESearchCase::IgnoreCase))
				&& GThemeBrushes.LaunchRitualBtnNormal.IsValid())
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				FSlateBrush B = GThemeBrushes.BrushLaunchRitualBtnNormal;
				B.ImageSize = FVector2D(131.0, 90.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			else if ((ChildName.Equals(TEXT("Hovered"), ESearchCase::IgnoreCase)
					|| ChildName.Equals(TEXT("Clicked"), ESearchCase::IgnoreCase))
				&& GThemeBrushes.LaunchRitualBtnGlow.IsValid())
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				FSlateBrush B = GThemeBrushes.BrushLaunchRitualBtnGlow;
				B.ImageSize = FVector2D(131.0, 90.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				Img->SetBrush(B);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("IdleGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("HoveredGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("ClickedGlow"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetColorAndOpacity(FLinearColor(1.0f, 0.78f, 0.25f, 0.28f));
			}
			else if (ChildName.Contains(TEXT("FocusBorder"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex, 0.90f));
			}
		}
	});
}

void PatchProjectAssemblyLaunchOrCreditsTree(
	UWidgetTree* Tree,
	const FString& OuterClassName,
	TSet<UWidgetTree*>& VisitedTrees,
	const bool bIsArchetype)
{
	if (!IsValid(Tree) || VisitedTrees.Contains(Tree))
	{
		return;
	}
	VisitedTrees.Add(Tree);

	const bool bIsCredits = OuterClassName.Contains(TEXT("Credits"), ESearchCase::IgnoreCase);
	const bool bIsLaunchMain = OuterClassName.Contains(TEXT("ProjectAssemblyLaunch"), ESearchCase::IgnoreCase);
	const bool bIsLabelSub = OuterClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase);
	const bool bIsWindowDarkMode = OuterClassName.Contains(TEXT("Widget_Window_DarkMode"), ESearchCase::IgnoreCase);
	const bool bIsTogglable = OuterClassName.Contains(TEXT("TogglableButton"), ESearchCase::IgnoreCase);

	Tree->ForEachWidget([&](UWidget* Widget)
	{
		if (!IsValid(Widget))
		{
			return;
		}
		if (UUserWidget* Nested = Cast<UUserWidget>(Widget))
		{
			const FString NestedCls = Nested->GetClass() ? Nested->GetClass()->GetName() : FString();
			const bool bNestedArch = bIsArchetype || IsArchetypeOrTemplateWidget(Nested);
			if (NestedCls.Contains(TEXT("PA_Launch_Knob"), ESearchCase::IgnoreCase))
			{
				PatchLaunchKnobSubWidget(Nested, bNestedArch);
			}
			else if (NestedCls.Contains(TEXT("PA_Launch_Lever"), ESearchCase::IgnoreCase))
			{
				PatchLaunchLeverSubWidget(Nested, bNestedArch);
			}
			else if (NestedCls.Contains(TEXT("PA_Launch_Switch"), ESearchCase::IgnoreCase))
			{
				PatchLaunchSwitchSubWidget(Nested, bNestedArch);
			}
			else if (NestedCls.Contains(TEXT("GlowingFactoryButton"), ESearchCase::IgnoreCase))
			{
				PatchLaunchBigButtonSubWidget(Nested, bNestedArch);
			}
			else if (NestedCls.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase))
			{
				RewriteFTextProperty(Nested, TEXT("mLabelText"));
			}
			else if (NestedCls.Contains(TEXT("Widget_Window_DarkMode"), ESearchCase::IgnoreCase))
			{
				RewriteFTextProperty(Nested, TEXT("mTitleText"));
			}
			PatchProjectAssemblyLaunchOrCreditsTree(Nested->WidgetTree, NestedCls, VisitedTrees, bNestedArch);
			return;
		}

		const FString WidgetName = Widget->GetName();

		if (UImage* Img = Cast<UImage>(Widget))
		{
			if (bIsLaunchMain)
			{
				if (WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase) && GThemeBrushes.LaunchConsoleBG.IsValid())
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					FSlateBrush B = GThemeBrushes.BrushLaunchConsoleBG;
					const UE::Slate::FDeprecateVector2DResult CurSz = Img->GetBrush().ImageSize;
					B.ImageSize = (CurSz.X > 64.0 && CurSz.Y > 64.0) ? CurSz : FVector2D(1546.0, 1024.0);
					B.TintColor = FSlateColor(FLinearColor::White);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				else if (WidgetName.Equals(TEXT("mFicsitLogo"), ESearchCase::IgnoreCase) && GThemeBrushes.GuildCrest.IsValid())
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					FSlateBrush B;
					B.SetResourceObject(GThemeBrushes.GuildCrest.Get());
					B.DrawAs = ESlateBrushDrawType::Image;
					B.ImageSize = FVector2D(28.0, 28.0);
					B.TintColor = FSlateColor(FLinearColor::White);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				else if (WidgetName.Equals(TEXT("mCurrentInstructionBorder"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mCurrentInsturctionCheckmark"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					FSlateBrush B = Img->GetBrush();
					B.TintColor = FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
					Img->SetBrush(B);
				}
			}
			else if (bIsWindowDarkMode)
			{
				if (WidgetName.Equals(TEXT("mHeaderBG"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mBottomBar"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					FSlateBrush B = GThemeBrushes.BrushMahogany;
					B.TintColor = FSlateColor(FLinearColor::White);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				else if (WidgetName.Equals(TEXT("mTabsDivider"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
				}
			}
			else if (bIsLabelSub)
			{
				if (WidgetName.Equals(TEXT("mLabelImage"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					FSlateBrush B = GThemeBrushes.BrushParchment;
					if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
					{
						B.ImageSize = Img->GetBrush().ImageSize;
					}
					B.TintColor = FSlateColor(FLinearColor::White);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				else if (WidgetName.Equals(TEXT("mLabelConnector"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Img, bIsArchetype);
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
				}
			}
			else if (bIsTogglable && WidgetName.Equals(TEXT("mButton"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetColorAndOpacity(FLinearColor(0.96f, 0.80f, 0.48f, 1.0f));
			}
			else if (bIsCredits && (WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase) || WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)))
			{
				SnapshotOriginalIfNeeded(Img, bIsArchetype);
				Img->SetBrush(GThemeBrushes.BrushMahogany);
				Img->SetColorAndOpacity(FLinearColor::White);
			}
		}
		else if (URetainerBox* Retainer = Cast<URetainerBox>(Widget))
		{
			if (bIsLaunchMain && WidgetName.Equals(TEXT("mScreen"), ESearchCase::IgnoreCase))
			{
				Retainer->SetEffectMaterial(nullptr);
				Retainer->SetRenderOpacity(1.0f);
				Retainer->RequestRender();
			}
		}
		else if (UProgressBar* PB = Cast<UProgressBar>(Widget))
		{
			if (WidgetName.Equals(TEXT("mCurrentInstructionProgress"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(PB, bIsArchetype);
				FProgressBarStyle Style = PB->GetWidgetStyle();
				Style.BackgroundImage.TintColor = FSlateColor(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
				PB->SetWidgetStyle(Style);
				PB->SetFillColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kBurnishedGoldHex));
			}
		}
		else if (UBorder* Border = Cast<UBorder>(Widget))
		{
			if (WidgetName.StartsWith(TEXT("Highlight_"), ESearchCase::IgnoreCase)
				|| (bIsCredits
					&& (WidgetName.Contains(TEXT("Fade"), ESearchCase::IgnoreCase)
						|| WidgetName.Contains(TEXT("Overlay"), ESearchCase::IgnoreCase))))
			{
				return;
			}
			const FLinearColor CurCol = Border->GetBrushColor();
			if (Border->Background.DrawAs != ESlateBrushDrawType::NoDrawType && CurCol.A >= 0.05f)
			{
				if (WidgetName.Contains(TEXT("Instruction"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Screen"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Border, bIsArchetype);
					Border->SetBrush(GThemeBrushes.BrushSidebarWalnut);
					Border->SetBrushColor(FLinearColor::White);
				}
				else if (bIsCredits || FantisFactoryUI::IsNeutralGreyOrHarshOrangeOrWhite(CurCol.R, CurCol.G, CurCol.B, CurCol.A))
				{
					SnapshotOriginalIfNeeded(Border, bIsArchetype);
					Border->SetBrush(GThemeBrushes.BrushMahogany);
					Border->SetBrushColor(FLinearColor::White);
				}
			}
		}
		else if (USlider* Slider = Cast<USlider>(Widget))
		{
			if (!OuterClassName.Contains(TEXT("PA_Launch_Lever"), ESearchCase::IgnoreCase)
				&& !WidgetName.Contains(TEXT("LaunchLever"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Slider, bIsArchetype);
				FSliderStyle Style = Slider->GetWidgetStyle();
				FSlateBrush Thumb = GThemeBrushes.LaunchSliderHandle.IsValid()
					? GThemeBrushes.BrushLaunchSliderHandle
					: GThemeBrushes.BrushSliderLever;
				Thumb.ImageSize = FVector2D(58.0, 26.0);
				Thumb.TintColor = FSlateColor(FLinearColor::White);
				Style.SetNormalThumbImage(Thumb);
				Style.SetHoveredThumbImage(Thumb);
				Slider->SetWidgetStyle(Style);
			}
		}
		else if (UButton* Btn = Cast<UButton>(Widget))
		{
			if (!OuterClassName.Contains(TEXT("PA_Launch_Switch"), ESearchCase::IgnoreCase)
				&& !OuterClassName.Contains(TEXT("GlowingFactoryButton"), ESearchCase::IgnoreCase))
			{
				SnapshotOriginalIfNeeded(Btn, bIsArchetype);
				FButtonStyle Style = Btn->GetStyle();
				const bool bIsTransparent = (Style.Normal.DrawAs == ESlateBrushDrawType::NoDrawType)
					|| (Style.Normal.TintColor.GetSpecifiedColor().A < 0.05f);
				if (!bIsTransparent)
				{
					Style.SetNormal(GThemeBrushes.BrushBtnNormal);
					Style.SetHovered(GThemeBrushes.BrushBtnHover);
					Style.SetPressed(GThemeBrushes.BrushBtnPressed);
					Style.SetDisabled(GThemeBrushes.BrushSidebarWalnut);
					Btn->SetStyle(Style);
				}
			}
		}
		else if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
		{
			if (bIsCredits)
			{
				SnapshotOriginalIfNeeded(RichTxt, bIsArchetype);
				RichTxt->SetDefaultColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
			}
			else
			{
				RewriteLaunchRichTextBlock(RichTxt, OuterClassName, bIsArchetype);
			}
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
		{
			if (bIsCredits)
			{
				SnapshotOriginalIfNeeded(Txt, bIsArchetype);
				const bool bHeaderText = WidgetName.Contains(TEXT("Title"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Header"), ESearchCase::IgnoreCase);
				const FLinearColor CreditsCol = ToLinear(
					bHeaderText
						? FantisFactoryUI::Palette::kBurnishedGoldHex
						: FantisFactoryUI::Palette::kIvoryGoldHex);
				Txt->SetColorAndOpacity(FSlateColor(CreditsCol));
			}
			else
			{
				RewriteLaunchTextBlock(Txt, OuterClassName, bIsArchetype);
			}
		}
	});
}

void ThemeWidgetTreeInternal(
	UWidgetTree* Tree,
	const FString& OuterClassName,
	TSet<UWidgetTree*>& VisitedTrees,
	const bool bIsArchetype)
{
	const FTCHARToUTF8 OuterClassUtf8(*OuterClassName);
	if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(OuterClassUtf8.Get(), OuterClassUtf8.Length())))
	{
		if (IsValid(Tree) && EnsureThemeBrushesLoaded())
		{
			PatchProjectAssemblyLaunchOrCreditsTree(Tree, OuterClassName, VisitedTrees, bIsArchetype);
		}
		return;
	}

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
				NormalizeWindowAndLabelProperties(NestedUserWidget);
				const bool bNestedArchetype = bIsArchetype || IsArchetypeOrTemplateWidget(NestedUserWidget);
				if (!bNestedArchetype
					&& (NestedClass.Contains(TEXT("SpaceElevator")) || NestedClass.Contains(TEXT("SpaceEleavtor"))))
				{
					GActiveSpireWidgets.AddUnique(NestedUserWidget);
				}
				ThemeWidgetTreeInternal(NestedUserWidget->WidgetTree, NestedClass, VisitedTrees, bNestedArchetype);
			}
			return;
		}
		if (PatchSpireWidget(Widget, OuterClassName, SpirePhaseIdx, bIsArchetype))
		{
			return;
		}
		const FString WidgetName = Widget->GetName();
		const FTCHARToUTF8 NameUtf8(*WidgetName);
		const std::string_view NameView(NameUtf8.Get(), NameUtf8.Length());

		if (UImage* Img = Cast<UImage>(Widget))
		{
			const UObject* ResObj = Img->GetBrush().GetResourceObject();
			const FString ResName = IsValid(ResObj) ? ResObj->GetName() : FString();
			const FTCHARToUTF8 ResUtf8(*ResName);

			// Tone down blinding white Workshop LED strip / light bars and tint foreground bezel softly without replacing transparent brush
			if (OuterClassName.Contains(TEXT("ManualManufacturing"), ESearchCase::IgnoreCase)
				|| OuterClassName.Contains(TEXT("SmallManufacturing"), ESearchCase::IgnoreCase))
			{
				if (WidgetName.Contains(TEXT("LED"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mLights"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mScreenOverlay"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kEmberAmberHex, 0.45f));
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenFrame"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mMetalModule"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.90f));
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenShade"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mShine"), ESearchCase::IgnoreCase))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kMutedParchmentHex, 0.55f));
				return;
			}

			// Fix AWESOME Shop banner clipping: preserve aspect & draw type
			if (OuterClassName.Contains(TEXT("ResourceSinkShop_Banner"), ESearchCase::IgnoreCase))
			{
				FSlateBrush B = Img->GetBrush();
				if (B.DrawAs == ESlateBrushDrawType::Box)
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					B.DrawAs = ESlateBrushDrawType::Image;
					Img->SetBrush(B);
				}
				return;
			}

			const auto Role = FantisFactoryUI::ClassifyImageRole(
				NameView, OuterView, std::string_view(ResUtf8.Get(), ResUtf8.Length()));
			if (Role == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				// Replace grey steel locked hatches / metal plates inside Overclock & AlienOverclocking
				if (OuterClassName.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Icon"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Crystal"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Shard"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Somersloop"), ESearchCase::IgnoreCase))
				{
					if (WidgetName.Contains(TEXT("Locked"), ESearchCase::IgnoreCase)
						|| ResName.Contains(TEXT("OverclockPanelLocked"), ESearchCase::IgnoreCase))
					{
						SnapshotOriginalIfNeeded(Widget, bIsArchetype);
						FSlateBrush B = GThemeBrushes.BrushCoverBrassHatch;
						B.ImageSize = Img->GetBrush().ImageSize;
						Img->SetBrush(B);
						Img->SetColorAndOpacity(FLinearColor::White);
					}
					else if (WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mBorder"), ESearchCase::IgnoreCase)
						|| ResName.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase))
					{
						SnapshotOriginalIfNeeded(Widget, bIsArchetype);
						FSlateBrush B = GThemeBrushes.BrushAgedOak;
						B.ImageSize = Img->GetBrush().ImageSize;
						Img->SetBrush(B);
						Img->SetColorAndOpacity(FLinearColor::White);
					}
				}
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
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					FSlateBrush B = GThemeBrushes.BrushAgedOak;
					B.ImageSize = Img->GetBrush().ImageSize;
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				return;
			}
			if (Role == FantisFactoryUI::EFFUIWidgetRole::DividerBrass)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(ToLinear(FantisFactoryUI::Palette::kAntiqueBrassHex, 0.85f));
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				FSlateBrush NewBrush = *Brush;
				NewBrush.ImageSize = Img->GetBrush().ImageSize;
				Img->SetBrush(NewBrush);
				Img->SetColorAndOpacity(FLinearColor::White);
				if (Role == FantisFactoryUI::EFFUIWidgetRole::CompassAstrolabe)
				{
					if (Snap)
					{
						Snap->bModifiedRenderTransform = true;
					}
					Img->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
					if (!bIsArchetype && !IsArchetypeOrTemplateWidget(Img))
					{
						GAnimatedCompassWidgets.AddUnique(Img);
					}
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
					if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, bIsArchetype))
					{
						Snap->bModifiedPadding = true;
					}
					Border->SetBrush(GThemeBrushes.BrushAgedOak);
					Border->SetBrushColor(FLinearColor::White);
					Border->SetPadding(FMargin(16.0f, 14.0f));
				}
				return;
			}

			const UObject* ResObj = Border->Background.GetResourceObject();
			const FString ResName = IsValid(ResObj) ? ResObj->GetName() : FString();
			const FTCHARToUTF8 ResUtf8(*ResName);
			// Never replace textured foreground borders (e.g. craft bezels/frames) unless explicitly a background/panel
			if (IsValid(ResObj) && !FantisFactoryUI::IsExplicitChromeImage(NameView, std::string_view(ResUtf8.Get(), ResUtf8.Length())))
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
				&& (!IsValid(ResObj) || WidgetName.Contains(TEXT("BG"), ESearchCase::IgnoreCase) || WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase))
				&& (CurCol.R < 0.05f || (CurCol.R > 0.85f && CurCol.G > 0.85f && CurCol.B > 0.85f)))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Border->SetBrush(GThemeBrushes.BrushAgedOak);
				Border->SetBrushColor(FLinearColor::White);
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Border->SetBrush(*Brush);
				Border->SetBrushColor(FLinearColor::White);
			}
			else if (bIsVanillaChromeTint)
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Border->SetBrush(GThemeBrushes.BrushMahogany);
				Border->SetBrushColor(FLinearColor::White);
			}
		}
		else if (UButton* Btn = Cast<UButton>(Widget))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			FEditableTextBoxStyle Style = EditBox->WidgetStyle;
			Style.SetBackgroundImageNormal(GThemeBrushes.BrushInputField);
			Style.SetBackgroundImageHovered(GThemeBrushes.BrushBtnHover);
			Style.SetBackgroundImageFocused(GThemeBrushes.BrushTabActive);
			Style.SetBackgroundImageReadOnly(GThemeBrushes.BrushSidebarWalnut);
			Style.SetForegroundColor(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
			EditBox->WidgetStyle = Style;
			EditBox->SynchronizeProperties();
		}
		else if (UEditableText* EditTxt = Cast<UEditableText>(Widget))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			FEditableTextStyle Style = EditTxt->WidgetStyle;
			Style.SetColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Palette::kIvoryGoldHex)));
			EditTxt->SetWidgetStyle(Style);
		}
		else if (UCheckBox* Check = Cast<UCheckBox>(Widget))
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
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
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			FSliderStyle Style = Slider->GetWidgetStyle();
			Style.SetNormalBarImage(GThemeBrushes.BrushSliderTrack);
			Style.SetHoveredBarImage(GThemeBrushes.BrushSliderTrack);
			Style.SetNormalThumbImage(GThemeBrushes.BrushSliderLever);
			Style.SetHoveredThumbImage(GThemeBrushes.BrushSliderLever);
			Slider->SetWidgetStyle(Style);
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
		{
			FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			const FString CurStr = Txt->GetText().ToString();
			const FTCHARToUTF8 CurUtf8(*CurStr);
			const std::string_view Renamed = FantisFactoryUI::NormalizeFantasyHeaderText(
				std::string_view(CurUtf8.Get(), CurUtf8.Length()));
			if (!Renamed.empty())
			{
				if (Snap)
				{
					Snap->bModifiedText = true;
				}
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
					CurColor.R, CurColor.G, CurColor.B, CurColor.A, bIsLockedHint);
				Txt->SetColorAndOpacity(FSlateColor(FLinearColor(SafeCol.R, SafeCol.G, SafeCol.B, SafeCol.A)));
				if (Txt->GetRenderOpacity() < 0.85f)
				{
					if (Snap)
					{
						Snap->bModifiedRenderOpacity = true;
					}
					Txt->SetRenderOpacity(0.92f);
				}
			}
		}
	});
}

void ThemeWidgetTree(UWidgetTree* Tree, const FString& OuterClassName, const bool bIsArchetype = false)
{
	TSet<UWidgetTree*> VisitedTrees;
	ThemeWidgetTreeInternal(Tree, OuterClassName, VisitedTrees, bIsArchetype);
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
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/BPW_AlienOverclocking.BPW_AlienOverclocking_C"),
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
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_PA_Launch_Switch.BPW_PA_Launch_Switch_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_PA_Launch_IndicatorLight.BPW_PA_Launch_IndicatorLight_C"),
	TEXT("/Game/FactoryGame/Interface/UI/Menu/PauseMenu/BPW_GameEndCredits.BPW_GameEndCredits_C"),
	TEXT("/Game/FactoryGame/Interface/UI/Menu/PauseMenu/Widget_Credits.Widget_Credits_C"),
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

static const TCHAR* kAlwaysOnTitleWidgetPaths[] = {
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM.BPW_MAM_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM_HardDriveScanner.BPW_MAM_HardDriveScanner_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Hub.BPW_Hub_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost.Widget_TradingPost_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Toilet.BPW_Toilet_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceElevator.BPW_SpaceElevator_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/UI/BPW_ResourceSink.BPW_ResourceSink_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSinkShop/UI/BPW_ResourceSinkShop.BPW_ResourceSinkShop_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/ConveyorMonitor/UI/BPW_ConveyorMonitor.BPW_ConveyorMonitor_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/CentralStorage/BPW_CentralStorage.BPW_CentralStorage_C"),
	TEXT("/Game/FactoryGame/Character/Player/CentralStorageInventory/BPW_CentralStorage_Inventory.BPW_CentralStorage_Inventory_C"),
	TEXT("/Game/FactoryGame/World/Benefit/DropPod/Widget_DropPod_Repair.Widget_DropPod_Repair_C"),
	TEXT("/Game/FactoryGame/Resource/Equipment/PortableMiner/UI/Widget_PortableMiner.Widget_PortableMiner_C"),
	TEXT("/Game/FactoryGame/Buildable/Vehicle/Golfcart/Widget_GolfCart.Widget_GolfCart_C"),
	TEXT("/Game/FactoryGame/Buildable/Vehicle/-Shared/UI/Widget_Vehicle.Widget_Vehicle_C"),
	TEXT("/Game/FactoryGame/Buildable/Vehicle/Widget_VehicleTrunk.Widget_VehicleTrunk_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_PlayerInteraction.Widget_PlayerInteraction_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Widget_DismantleMode.Widget_DismantleMode_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/ActorDetails/Widget_ActorDetails_WheeledVehicle.Widget_ActorDetails_WheeledVehicle_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/HudBox/Widget_HUDBox_Equipment.Widget_HUDBox_Equipment_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/HudBox/Widget_HUDBox_Equipment_Parent.Widget_HUDBox_Equipment_Parent_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/KeybindingHints/Widget_Hint.Widget_Hint_C"),
	TEXT("/Game/FactoryGame/Interface/UI/InGame/-Shared/KeybindingHints/Widget_HintContainer.Widget_HintContainer_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/UI/BPW_ElevatorStop.BPW_ElevatorStop_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/Elevator/UI/BPW_ElevatorFloorStop_Editor.BPW_ElevatorFloorStop_Editor_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/Portal/UI/BPW_Portal.BPW_Portal_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/Portal/UI/BPW_PortalSelector.BPW_PortalSelector_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_GeoThermal_Generator.Widget_GeoThermal_Generator_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Widget_TrainStationNew.Widget_TrainStationNew_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/UI/BPW_Drone_Port.BPW_Drone_Port_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/RadarTower/UI/BPW_RadarTower.BPW_RadarTower_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/UI/BPW_AlienPower.BPW_AlienPower_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_BlueprintDesigner.Widget_BlueprintDesigner_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/Widget_ManualManufacturing_Container.Widget_ManualManufacturing_Container_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/Widgets/Widget_DockingStation.Widget_DockingStation_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/LightsControlPanel/UI/BPW_LightsControlPanel.BPW_LightsControlPanel_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerPoleMk1/UI/Widget_PowerPole.Widget_PowerPole_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/UI/BPW_PowerStorage.BPW_PowerStorage_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/PowerSwitch/UI/BPW_PowerSwitch.BPW_PowerSwitch_C"),
	TEXT("/Game/FactoryGame/Events/Christmas/UI/Calendar/BPW_ChristmasCalendar2025.BPW_ChristmasCalendar2025_C"),
	TEXT("/Game/FactoryGame/Events/Christmas/UI/Calendar/BPW_ChristmasCalendar2026.BPW_ChristmasCalendar2026_C"),
};

static const TCHAR* kAlwaysOnLaunchWidgetPaths[] = {
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_ProjectAssemblyLaunch.BPW_ProjectAssemblyLaunch_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_PA_Launch_Switch.BPW_PA_Launch_Switch_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/PA_Launch/BPW_PA_Launch_IndicatorLight.BPW_PA_Launch_IndicatorLight_C"),
	TEXT("/Game/FactoryGame/Interface/UI/Menu/PauseMenu/BPW_GameEndCredits.BPW_GameEndCredits_C"),
	TEXT("/Game/FactoryGame/Interface/UI/Menu/PauseMenu/Widget_Credits.Widget_Credits_C"),
};

void ApplyAlwaysOnFantasyUIOverrides()
{
	if (!IsInGameThread() || WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	// Always-on pure-text normalization across building/terminal windows & tabs (independent of Steampunk UI brushes)
	int32 TitleArchetypes = 0;
	for (const TCHAR* WidgetPath : kAlwaysOnTitleWidgetPaths)
	{
		if (UClass* WidgetCls = LoadClass<UUserWidget>(nullptr, WidgetPath))
		{
			FFantisFactoryModule::KeepAssetAlive(WidgetCls);
			if (UWidgetBlueprintGeneratedClass* WBPGC = Cast<UWidgetBlueprintGeneratedClass>(WidgetCls))
			{
				if (UWidgetTree* Tree = WBPGC->GetWidgetTreeArchetype())
				{
					TSet<UWidgetTree*> VisitedTrees;
					NormalizeFantasyTitlesInWidgetTree(Tree, VisitedTrees);
					++TitleArchetypes;
				}
			}
		}
	}

	int32 TitleLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (!IsLiveMountedWidget(Inst))
		{
			continue;
		}
		const FString ClsName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
		const FTCHARToUTF8 ClsUtf8(*ClsName);
		const std::string_view ClsView(ClsUtf8.Get(), ClsUtf8.Length());
		if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(ClsView)
			|| !FantisFactoryUI::ShouldAlwaysNormalizeFantasyTitlesClass(ClsView))
		{
			continue;
		}
		NormalizeWindowAndLabelProperties(Inst);
		if (IsValid(Inst->WidgetTree))
		{
			TSet<UWidgetTree*> VisitedTrees;
			NormalizeFantasyTitlesInWidgetTree(Inst->WidgetTree, VisitedTrees);
		}
		if (FantisFactoryUI::ShouldAlwaysNormalizePerFrameHudClass(ClsView))
		{
			GActiveAlwaysOnHudWidgets.AddUnique(Inst);
		}
		++TitleLive;
	}

	if (TitleArchetypes > 0 || TitleLive > 0)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisUIThemePatcher: Normalized always-on fantasy window/tab titles (Archetypes=%d, Live=%d)."),
			TitleArchetypes, TitleLive);
	}

	if (!EnsureThemeBrushesLoaded())
	{
		return;
	}

	int32 PatchedArchetypes = 0;
	for (const TCHAR* WidgetPath : kAlwaysOnLaunchWidgetPaths)
	{
		if (UClass* WidgetCls = LoadClass<UUserWidget>(nullptr, WidgetPath))
		{
			FFantisFactoryModule::KeepAssetAlive(WidgetCls);
			if (UWidgetBlueprintGeneratedClass* WBPGC = Cast<UWidgetBlueprintGeneratedClass>(WidgetCls))
			{
				if (UWidgetTree* Tree = WBPGC->GetWidgetTreeArchetype())
				{
					TSet<UWidgetTree*> VisitedTrees;
					PatchProjectAssemblyLaunchOrCreditsTree(Tree, WidgetCls->GetName(), VisitedTrees, true);
					++PatchedArchetypes;
				}
			}
		}
	}

	int32 PatchedLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (!IsLiveMountedWidget(Inst))
		{
			continue;
		}
		const FString ClsName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
		const FTCHARToUTF8 ClsUtf8(*ClsName);
		if (!FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(ClsUtf8.Get(), ClsUtf8.Length())))
		{
			continue;
		}
		GActiveLaunchWidgets.AddUnique(Inst);
		if (IsValid(Inst->WidgetTree))
		{
			TSet<UWidgetTree*> VisitedTrees;
			PatchProjectAssemblyLaunchOrCreditsTree(Inst->WidgetTree, ClsName, VisitedTrees, false);
			++PatchedLive;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisUIThemePatcher: Applied Always-On Phase 5 Launch Console & Credits UI overhaul (Archetypes=%d, Live=%d)."),
		PatchedArchetypes, PatchedLive);
}

bool OnUIAnimTick(float DeltaTime)
{
	if (!IsInGameThread() || IsEngineExitRequested())
	{
		return true;
	}

	// Unconditional Always-On Phase 5 Launch Console & End Credits UI pass
	for (int32 i = GActiveLaunchWidgets.Num() - 1; i >= 0; --i)
	{
		if (UUserWidget* LaunchW = GActiveLaunchWidgets[i].Get())
		{
			if (IsLiveMountedWidget(LaunchW) && IsValid(LaunchW->WidgetTree))
			{
				const FString ClsName = LaunchW->GetClass() ? LaunchW->GetClass()->GetName() : FString();
				TSet<UWidgetTree*> VisitedLaunchTrees;
				PatchProjectAssemblyLaunchOrCreditsTree(LaunchW->WidgetTree, ClsName, VisitedLaunchTrees, false);
			}
		}
		else
		{
			GActiveLaunchWidgets.RemoveAtSwap(i);
		}
	}

	// Unconditional Always-On per-frame HUD/hover/vehicle text normalizer (zero flicker — kept at 30 Hz)
	for (int32 i = GActiveAlwaysOnHudWidgets.Num() - 1; i >= 0; --i)
	{
		if (UUserWidget* HudW = GActiveAlwaysOnHudWidgets[i].Get())
		{
			if (IsLiveMountedWidget(HudW))
			{
				NormalizeWindowAndLabelProperties(HudW);
				if (IsValid(HudW->WidgetTree))
				{
					TSet<UWidgetTree*> VisitedHudTrees;
					NormalizeFantasyTitlesInWidgetTree(HudW->WidgetTree, VisitedHudTrees);
				}
			}
		}
		else
		{
			GActiveAlwaysOnHudWidgets.RemoveAtSwap(i);
		}
	}

	const bool bCanThemeSteampunk = GSteampunkUIEnabled && !GDeferredToggleTickerHandle.IsValid();

	static float LiveWidgetSweepAccum = 0.0f;
	LiveWidgetSweepAccum += DeltaTime;
	if (LiveWidgetSweepAccum >= 0.25f)
	{
		LiveWidgetSweepAccum = 0.0f;
		for (TObjectIterator<UUserWidget> It; It; ++It)
		{
			UUserWidget* Inst = *It;
			if (!IsLiveMountedWidget(Inst))
			{
				continue;
			}
			UClass* Cls = Inst->GetClass();
			const uint8 Flags = GetCachedWidgetClassFlags(Cls);
			if ((Flags & kUIClass_ProjectAssembly) != 0)
			{
				const bool bNewlyTracked = !GActiveLaunchWidgets.Contains(Inst);
				if (EnsureThemeBrushesLoaded() && IsValid(Inst->WidgetTree))
				{
					const FString ClsName = Cls ? Cls->GetName() : FString();
					GActiveLaunchWidgets.AddUnique(Inst);
					TSet<UWidgetTree*> VisitedLaunchTrees;
					PatchProjectAssemblyLaunchOrCreditsTree(Inst->WidgetTree, ClsName, VisitedLaunchTrees, false);
					if (bNewlyTracked)
					{
						UE_LOG(LogFantisFactory, Log, TEXT("FFantisUIThemePatcher: Skinned live %s instance."), *ClsName);
					}
				}
				continue;
			}

			if ((Flags & kUIClass_AlwaysNormalizeTitles) != 0)
			{
				NormalizeWindowAndLabelProperties(Inst);
				if (IsValid(Inst->WidgetTree))
				{
					TSet<UWidgetTree*> VisitedTitleTrees;
					NormalizeFantasyTitlesInWidgetTree(Inst->WidgetTree, VisitedTitleTrees);
				}
				if ((Flags & kUIClass_AlwaysPerFrameHud) != 0)
				{
					GActiveAlwaysOnHudWidgets.AddUnique(Inst);
				}
			}

			if (bCanThemeSteampunk && (Flags & kUIClass_PresentationSlideSkip) == 0)
			{
				const bool bDynamicRefresh = (Flags & kUIClass_DynamicThemeRefresh) != 0;
				if (bDynamicRefresh || !GThemedWidgetInstances.Contains(Inst))
				{
					GThemedWidgetInstances.Add(Inst);
					const FString ClsName = Cls ? Cls->GetName() : FString();
					ThemeWidgetTree(Inst->WidgetTree, ClsName);
				}
			}
		}
	}

	if (!bCanThemeSteampunk)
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
			if (IsLiveMountedWidget(SpireW) && IsValid(SpireW->WidgetTree))
			{
				const FString ClsName = SpireW->GetClass() ? SpireW->GetClass()->GetName() : FString();
				const int32 PhaseIdx = ResolveActiveSpirePhaseIndex(SpireW->WidgetTree);
				SpireW->WidgetTree->ForEachWidget([&](UWidget* Child)
				{
					PatchSpireWidget(Child, ClsName, PhaseIdx, false);
				});
			}
		}
		else
		{
			GActiveSpireWidgets.RemoveAtSwap(i);
		}
	}

	return true;
}

bool OnDeferredThemeSyncTick(float /*DeltaTime*/)
{
	GDeferredToggleTickerHandle.Reset();
	if (!IsInGameThread() || IsRunningCommandlet() || IsEngineExitRequested())
	{
		return false;
	}
	if (GSteampunkUIEnabled)
	{
		FFantisUIThemePatcher::ApplyAllUIThemeOverrides();
	}
	else
	{
		RestoreAllOriginalUI();
	}
	return false;
}

void ScheduleDeferredThemeSync()
{
	if (GDeferredToggleTickerHandle.IsValid() || !IsInGameThread() || IsRunningCommandlet() || IsEngineExitRequested())
	{
		return;
	}
	GDeferredToggleTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateStatic(&OnDeferredThemeSyncTick),
		0.0f);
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
				if (!IsValid(Self))
				{
					return;
				}
				const FString ClassName = Self->GetClass() ? Self->GetClass()->GetName() : FString();
				const FTCHARToUTF8 ClsUtf8(*ClassName);
				if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(ClsUtf8.Get(), ClsUtf8.Length())))
				{
					if (EnsureThemeBrushesLoaded() && IsValid(Self->WidgetTree))
					{
						const bool bNewlyTracked = !GActiveLaunchWidgets.Contains(Self);
						GActiveLaunchWidgets.AddUnique(Self);
						TSet<UWidgetTree*> VisitedTrees;
						PatchProjectAssemblyLaunchOrCreditsTree(Self->WidgetTree, ClassName, VisitedTrees, false);
						if (bNewlyTracked)
						{
							UE_LOG(LogFantisFactory, Log, TEXT("FFantisUIThemePatcher: Skinned live %s instance."), *ClassName);
						}
					}
					return;
				}
				NormalizeWindowAndLabelProperties(Self);
				if (IsValid(Self->WidgetTree))
				{
					TSet<UWidgetTree*> VisitedTitleTrees;
					NormalizeFantasyTitlesInWidgetTree(Self->WidgetTree, VisitedTitleTrees);
				}
				if (FantisFactoryUI::ShouldAlwaysNormalizePerFrameHudClass(std::string_view(ClsUtf8.Get(), ClsUtf8.Length())))
				{
					GActiveAlwaysOnHudWidgets.AddUnique(Self);
				}
				if (GSteampunkUIEnabled)
				{
					const bool bIsSpire = ClassName.Contains(TEXT("SpaceElevator"))
						|| ClassName.Contains(TEXT("SpaceEleavtor"));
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

	if (!GTextBlockSetTextHook.IsValid())
	{
		GTextBlockSetTextHook = SUBSCRIBE_UOBJECT_METHOD(
			UTextBlock,
			SetText,
			[](TCallScope<void(*)(UTextBlock*, FText)>& Scope, UTextBlock* Self, FText InText)
			{
				FText Rewritten;
				if (TryRewriteLiveSetText(Self, InText, Rewritten))
				{
					Scope(Self, Rewritten);
				}
			});
	}

	if (!GRichTextBlockSetTextHook.IsValid())
	{
		GRichTextBlockSetTextHook = SUBSCRIBE_UOBJECT_METHOD(
			URichTextBlock,
			SetText,
			[](TCallScope<void(*)(URichTextBlock*, const FText&)>& Scope, URichTextBlock* Self, const FText& InText)
			{
				FText Rewritten;
				if (TryRewriteLiveSetText(Self, InText, Rewritten))
				{
					Scope(Self, Rewritten);
				}
			});
	}

	if (!GWorldCleanupHandle.IsValid())
	{
		GWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&OnWorldCleanup);
	}

	if (!GPostGCHandle.IsValid())
	{
		GPostGCHandle = FCoreUObjectDelegates::GetPostGarbageCollect().AddStatic(&OnPostGarbageCollect);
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
	if (GTextBlockSetTextHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UTextBlock, SetText, GTextBlockSetTextHook);
		GTextBlockSetTextHook.Reset();
	}
	if (GRichTextBlockSetTextHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(URichTextBlock, SetText, GRichTextBlockSetTextHook);
		GRichTextBlockSetTextHook.Reset();
	}
	CancelDeferredThemeSync();
	if (GUIAnimTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GUIAnimTickerHandle);
		GUIAnimTickerHandle.Reset();
	}
	if (GWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GWorldCleanupHandle);
		GWorldCleanupHandle.Reset();
	}
	if (GPostGCHandle.IsValid())
	{
		FCoreUObjectDelegates::GetPostGarbageCollect().Remove(GPostGCHandle);
		GPostGCHandle.Reset();
	}
	GThemedWidgetInstances.Empty();
	GAnimatedGearWidgets.Empty();
	GAnimatedCompassWidgets.Empty();
	GActiveSpireWidgets.Empty();
	GActiveLaunchWidgets.Empty();
	GActiveAlwaysOnHudWidgets.Empty();
	GLaunchBigButtonIconRole.Empty();
	GCachedWidgetClassFlags.Empty();
	GSnapshotStore.Reset();
	GThemeBrushes = FFFUIThemeBrushes{};
	GSteampunkUIEnabled = false;
	GUIAnimElapsed = 0.0f;
#endif
}

void FFantisUIThemePatcher::ApplyAllUIThemeOverrides()
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	ApplyAlwaysOnFantasyUIOverrides();
	if (!GSteampunkUIEnabled || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	CancelDeferredThemeSync();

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
					ThemeWidgetTree(Tree, WidgetCls->GetName(), true);
					++PatchedArchetypes;
				}
			}
		}
	}

	int32 PatchedLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (!IsValid(Inst) || IsArchetypeOrTemplateWidget(Inst))
		{
			continue;
		}
		const FString ClassName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
		if (ClassName.Contains(TEXT("FFPresentationSlideWidget")))
		{
			continue;
		}
		const FTCHARToUTF8 ClsUtf8(*ClassName);
		if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(ClsUtf8.Get(), ClsUtf8.Length())))
		{
			continue;
		}
		if (!GThemedWidgetInstances.Contains(Inst))
		{
			if (ClassName.Contains(TEXT("SpaceElevator"))
				|| ClassName.Contains(TEXT("SpaceEleavtor")))
			{
				GActiveSpireWidgets.AddUnique(Inst);
			}
			GThemedWidgetInstances.Add(Inst);
			ThemeWidgetTree(Inst->WidgetTree, ClassName, false);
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
#if !UE_SERVER
	if (!WITH_EDITOR && !GIsEditor && !IsRunningCommandlet() && !IsRunningDedicatedServer())
	{
		ScheduleDeferredThemeSync();
	}
#endif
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
	bool bEnabled = false;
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
	if (IsRunningDedicatedServer() || !IsInGameThread() || !EnsureThemeBrushesLoaded() || !FApp::CanEverRender() || !FSlateApplication::IsInitialized())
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

	TStrongObjectPtr<UTextureRenderTarget2D> StrongRT(NewObject<UTextureRenderTarget2D>());
	UTextureRenderTarget2D* RT = StrongRT.Get();
	if (!IsValid(RT))
	{
		return false;
	}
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
	BeginCleanup(Renderer);
	FlushRenderingCommands();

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

