#include "UI/FantisUIThemePatcher.h"

#include "Configuration/ConfigManager.h"
#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "CoreGlobals.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "FFModConfiguration.h"
#include "FantisFactoryModule.h"
#include "FantisVisualPatcher.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "UI/FantisUIThemeCore.h"

#if !UE_SERVER
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetTree.h"
#include "UI/FGGameUI.h"
#include "UI/FGInteractWidget.h"
#include "UI/FGUserWidget.h"
#include "FGGamePhase.h"
#include "FGGamePhaseManager.h"
#include "FantisFactoryProgressionCore.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/CheckBox.h"
#include "Components/EditableText.h"
#include "Components/EditableTextBox.h"
#include "Components/Image.h"
#include "Components/PanelWidget.h"
#include "Components/ProgressBar.h"
#include "Components/RetainerBox.h"
#include "Components/RichTextBlock.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "ImageUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Modules/ModuleManager.h"
#include "RenderDeferredCleanup.h"
#include "RenderingThread.h"
#include "Slate/WidgetRenderer.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateColor.h"
#include "Styling/SlateTypes.h"
#include "UI/FantisIconPatcher.h"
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
FDelegateHandle GFGBaseWidgetConstructHook;
FDelegateHandle GUserWidgetSyncPropsHook;
FDelegateHandle GGameUIConstructHook;
FDelegateHandle GRequestWidgetHook;
FDelegateHandle GInteractWidgetInitHook;
FDelegateHandle GTextBlockSetTextHook;
FDelegateHandle GRichTextBlockSetTextHook;
FDelegateHandle GWorldCleanupHandle;
FDelegateHandle GPostGCHandle;
FTSTicker::FDelegateHandle GUIAnimTickerHandle;
FTSTicker::FDelegateHandle GDeferredToggleTickerHandle;
IConsoleObject* GUIThemeAuditCmd = nullptr;

FLinearColor ToLinear(const FantisFactoryUI::FLinearRGBA& C)
{
	return FLinearColor(C.R, C.G, C.B, C.A);
}

FLinearColor ToLinear(const uint32 HexRGB, const float Alpha = 1.0f)
{
	return ToLinear(FantisFactoryUI::HexToLinearRGBA(HexRGB, Alpha));
}

FMargin ToMargin(const FantisFactoryUI::Tokens::FMargin4& M)
{
	return FMargin(M.Left, M.Top, M.Right, M.Bottom);
}

bool ColorsNearlyEqual(const FLinearColor& A, const FLinearColor& B, const float Tolerance = 1e-3f)
{
	return A.Equals(B, Tolerance);
}

bool SlateColorMatchesLinear(const FSlateColor& SlateCol, const FLinearColor& Target, const float Tolerance = 1e-3f)
{
	return SlateCol.IsColorSpecified() && ColorsNearlyEqual(SlateCol.GetSpecifiedColor(), Target, Tolerance);
}

bool IsMaterialBrush(const FSlateBrush& Brush)
{
	const UObject* ResObj = Brush.GetResourceObject();
	return IsValid(ResObj) && ResObj->IsA<UMaterialInterface>();
}

bool IsPreservedMaterialBrush(const FSlateBrush& Brush)
{
	const UObject* ResObj = Brush.GetResourceObject();
	if (!IsValid(ResObj) || !ResObj->IsA<UMaterialInterface>())
	{
		return false;
	}
	const FString ResName = ResObj->GetName();
	const FTCHARToUTF8 ResUtf8(*ResName);
	return !FantisFactoryUI::IsReplaceableStaticChassisMaterial(
		std::string_view(ResUtf8.Get(), ResUtf8.Length()));
}

bool IsTransparentOrInvisibleBrush(const FSlateBrush& Brush)
{
	if (Brush.DrawAs == ESlateBrushDrawType::NoDrawType)
	{
		return true;
	}
	return Brush.TintColor.IsColorSpecified()
		&& Brush.TintColor.GetSpecifiedColor().A < FantisFactoryUI::Tokens::kZeroOpacityThreshold;
}

bool IsImageEffectivelyHidden(const UImage* Img)
{
	if (!IsValid(Img))
	{
		return true;
	}
	if (Img->GetRenderOpacity() <= FantisFactoryUI::Tokens::kZeroOpacityThreshold)
	{
		return true;
	}
	if (Img->GetColorAndOpacity().A <= FantisFactoryUI::Tokens::kZeroOpacityThreshold)
	{
		return true;
	}
	const FSlateBrush& Brush = Img->GetBrush();
	if (Brush.DrawAs == ESlateBrushDrawType::NoDrawType)
	{
		return true;
	}
	if (Brush.TintColor.IsColorSpecified()
		&& Brush.TintColor.GetSpecifiedColor().A <= FantisFactoryUI::Tokens::kZeroOpacityThreshold)
	{
		return true;
	}
	return false;
}

FSlateBrush MakeSizePreservingBrush(const FSlateBrush& TemplateBrush, const FSlateBrush& ExistingBrush)
{
	FSlateBrush Out = TemplateBrush;
	Out.ImageSize = ExistingBrush.ImageSize;
	return Out;
}

bool IsPreservedResourceBrush(
	const FSlateBrush& Brush,
	std::string_view WidgetName,
	std::string_view OuterClassName)
{
	if (IsMaterialBrush(Brush))
	{
		return true;
	}
	const UObject* ResObj = Brush.GetResourceObject();
	if (!IsValid(ResObj))
	{
		return false;
	}
	const FString ResName = ResObj->GetName();
	const FTCHARToUTF8 ResUtf8(*ResName);
	const std::string_view ResView(ResUtf8.Get(), ResUtf8.Length());
	// Allow re-recognizing our own theme textures during idempotent pooled refreshes,
	// while strictly preserving gameplay icons, portraits, silhouettes, slides, and HUB crystals.
	if (FantisFactoryUI::ContainsCaseInsensitive(ResView, "T_UI_FF_"))
	{
		return false;
	}
	return FantisFactoryUI::ShouldPreserveOriginalImage(WidgetName, ResView, OuterClassName);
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
	FLinearColor ButtonBackgroundColor = FLinearColor::White;
	bool bModifiedButtonBgColor = false;
	FEditableTextBoxStyle EditBoxStyle;
	FEditableTextStyle EditTextStyle;
	FCheckBoxStyle CheckBoxStyle;
	FScrollBarStyle ScrollBarStyle;
	FProgressBarStyle ProgressBarStyle;
	FSliderStyle SliderStyle;
	FTextBlockStyle RichTextStyle;
	FSlateColor SlateColor = FSlateColor(FLinearColor::White);
	ETextOverflowPolicy OverflowPolicy = ETextOverflowPolicy::Clip;
	bool bHadRichStyleOverride = false;
	bool bModifiedPadding = false;
	bool bModifiedRenderOpacity = false;
	bool bModifiedRenderTransform = false;
};

struct FFFUIThemeBrushes
{
	bool bLoaded = false;
	bool bAttemptedLoad = false;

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
	kUIClass_None                     = 0,
	kUIClass_VanillaFactoryGame       = 1 << 0,
	kUIClass_ProjectAssembly          = 1 << 1,
	kUIClass_AlwaysNormalizeTitles    = 1 << 2,
	kUIClass_WindowChromeOnlyTitles   = 1 << 3,
	kUIClass_AlwaysPerFrameHud        = 1 << 4,
	kUIClass_ProtectedUserText        = 1 << 5,
	kUIClass_VanillaSteampunkEligible = 1 << 6,
	kUIClass_SpireScreen              = 1 << 7,
};

FFFUIThemeBrushes GThemeBrushes;
TSet<TWeakObjectPtr<UUserWidget>> GThemedWidgetInstances;
TArray<TWeakObjectPtr<UUserWidget>> GActiveSpireWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveSlidingTabButtons;
TMap<TWeakObjectPtr<UImage>, const FSlateBrush*> GActiveChassisBgImages;
TArray<TWeakObjectPtr<UUserWidget>> GActiveLaunchWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GActiveAlwaysOnHudWidgets;
TMap<TWeakObjectPtr<UWidget>, uint8> GLaunchBigButtonIconRole;
TMap<TWeakObjectPtr<UClass>, uint8> GCachedWidgetClassFlags;
TMap<TWeakObjectPtr<const UUserWidget>, uint8> GResolvedWidgetFlagsCache;
TSet<TWeakObjectPtr<UUserWidget>> GTitleNormalizedWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GPendingPooledWidgets;
TArray<TWeakObjectPtr<UUserWidget>> GPendingPostLayoutWidgets;
TSet<TWeakObjectPtr<UUserWidget>> GPostLayoutRetriedWidgets;

void InvalidateWidgetTreeCachesInternal(UUserWidget* Root, TSet<UWidgetTree*>& Visited)
{
	if (!IsValid(Root))
	{
		return;
	}
	GResolvedWidgetFlagsCache.Remove(Root);
	GTitleNormalizedWidgets.Remove(Root);
	GPostLayoutRetriedWidgets.Remove(Root);
	if (!IsValid(Root->WidgetTree) || Visited.Contains(Root->WidgetTree))
	{
		return;
	}
	Visited.Add(Root->WidgetTree);
	Root->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (UUserWidget* Nested = Cast<UUserWidget>(Child))
		{
			InvalidateWidgetTreeCachesInternal(Nested, Visited);
		}
	});
}

void InvalidateWidgetTreeCaches(UUserWidget* Root)
{
	TSet<UWidgetTree*> Visited;
	InvalidateWidgetTreeCachesInternal(Root, Visited);
}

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
	const UPackage* OuterPkg = Cls->GetOutermost();
	const FString PkgName = IsValid(OuterPkg) ? OuterPkg->GetName() : FString();
	const FTCHARToUTF8 PkgUtf8(*PkgName);
	const std::string_view PkgView(PkgUtf8.Get(), PkgUtf8.Length());

	const bool bIsVanillaFactoryGameUI = FantisFactoryUI::IsVanillaFactoryGamePackage(PkgView);
	const bool bProtectedUserText = FantisFactoryUI::IsProtectedUserTextWidgetClass(ClsView);
	const bool bWindowChromeOnly = FantisFactoryUI::IsWindowChromeOnlyTitleClass(ClsView);

	uint8 Flags = kUIClass_None;
	if (bIsVanillaFactoryGameUI)
	{
		Flags |= kUIClass_VanillaFactoryGame;
	}
	if (bProtectedUserText)
	{
		Flags |= kUIClass_ProtectedUserText;
	}
	if (bIsVanillaFactoryGameUI && FantisFactoryUI::ShouldThemeProjectAssemblyClass(ClsView))
	{
		Flags |= kUIClass_ProjectAssembly;
	}
	if (bIsVanillaFactoryGameUI && !bProtectedUserText)
	{
		if (bWindowChromeOnly)
		{
			Flags |= kUIClass_WindowChromeOnlyTitles;
		}
		else if (FantisFactoryUI::ShouldAlwaysNormalizeFantasyTitlesClass(ClsView))
		{
			Flags |= kUIClass_AlwaysNormalizeTitles;
		}
	}
	if (bIsVanillaFactoryGameUI && !bProtectedUserText && FantisFactoryUI::ShouldAlwaysNormalizePerFrameHudClass(ClsView))
	{
		Flags |= kUIClass_AlwaysPerFrameHud;
	}
	if (!FantisFactoryUI::IsExcludedFromSteampunkTheme(PkgView, ClsView))
	{
		Flags |= kUIClass_VanillaSteampunkEligible;
	}
	if (bIsVanillaFactoryGameUI
		&& (ClsName.Contains(TEXT("SpaceElevator"), ESearchCase::IgnoreCase)
			|| ClsName.Contains(TEXT("SpaceEleavtor"), ESearchCase::IgnoreCase)))
	{
		Flags |= kUIClass_SpireScreen;
	}
	GCachedWidgetClassFlags.Add(Cls, Flags);
	return Flags;
}

void ApplyAlwaysOnFantasyUIOverrides();

bool IsLiveMountedWidget(const UUserWidget* Inst)
{
	if (!IsValid(Inst) || IsArchetypeOrTemplateWidget(Inst))
	{
		return false;
	}
	if (Inst->IsInViewport() || Inst->GetParent() != nullptr)
	{
		return true;
	}
	const TSharedPtr<SWidget> Cached = Inst->GetCachedWidget();
	return Cached.IsValid() && Cached->GetParentWidget().IsValid();
}

const UUserWidget* GetEnclosingUserWidget(const UUserWidget* UserW)
{
	if (!IsValid(UserW))
	{
		return nullptr;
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
	return (NextUserW != UserW) ? NextUserW : nullptr;
}

bool IsHostedByExcludedSlateOverlay(const UWidget* Widget)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	TSharedPtr<SWidget> Cur = Widget->GetCachedWidget();
	for (int32 Depth = 0; Depth < 24 && Cur.IsValid(); ++Depth)
	{
		const FString TypeStr = Cur->GetTypeAsString();
		const FTCHARToUTF8 TypeUtf8(*TypeStr);
		if (FantisFactoryUI::IsExcludedSlateHostTypeName(std::string_view(TypeUtf8.Get(), TypeUtf8.Length())))
		{
			return true;
		}
		Cur = Cur->GetParentWidget();
	}
	return false;
}

/**
 * Strictly verifies that Inst AND every enclosing UUserWidget / Slate host belong
 * exclusively to eligible in-game vanilla FactoryGame UI (rejecting SML, Mod Options,
 * Main/Pause Menus, HudItemTooltips, FantisFactory widgets, and third-party mods).
 */
bool IsEligibleForSteampunkTheme(const UUserWidget* Inst)
{
	if (!IsValid(Inst) || IsArchetypeOrTemplateWidget(Inst) || IsHostedByExcludedSlateOverlay(Inst))
	{
		return false;
	}
	const UUserWidget* Cur = Inst;
	for (int32 Depth = 0; Depth < 12 && IsValid(Cur); ++Depth)
	{
		UClass* Cls = Cur->GetClass();
		const uint8 Flags = GetCachedWidgetClassFlags(Cls);
		if ((Flags & kUIClass_VanillaSteampunkEligible) == 0)
		{
			// Allow BPW_OptionsCheckbox_C ONLY at Depth == 0 when strictly enclosed by an
			// eligible in-game FactoryGame screen (e.g. Crafting Bench / Dimensional Depot).
			// Inside Options/Pause/Main/SML menus, the Depth >= 1 ancestor check rejects it.
			if (Depth == 0 && IsValid(Cls))
			{
				const FString ClsName = Cls->GetName();
				const FTCHARToUTF8 ClsUtf8(*ClsName);
				const UPackage* OuterPkg = Cls->GetOutermost();
				const FString PkgName = IsValid(OuterPkg) ? OuterPkg->GetName() : FString();
				const FTCHARToUTF8 PkgUtf8(*PkgName);
				const UUserWidget* ParentUserW = GetEnclosingUserWidget(Cur);
				if (IsValid(ParentUserW)
					&& FantisFactoryUI::IsInGameEmbeddedOptionsCheckbox(
						std::string_view(PkgUtf8.Get(), PkgUtf8.Length()),
						std::string_view(ClsUtf8.Get(), ClsUtf8.Length())))
				{
					Cur = ParentUserW;
					continue;
				}
			}
			return false;
		}
		Cur = GetEnclosingUserWidget(Cur);
	}
	return true;
}

bool IsSafeForAlwaysOnTitleNormalization(const UUserWidget* Inst)
{
	if (!IsValid(Inst) || IsHostedByExcludedSlateOverlay(Inst))
	{
		return false;
	}
	const UUserWidget* Cur = Inst;
	for (int32 Depth = 0; Depth < 12 && IsValid(Cur); ++Depth)
	{
		const uint8 Flags = GetCachedWidgetClassFlags(Cur->GetClass());
		if ((Flags & kUIClass_VanillaFactoryGame) == 0
			|| (Flags & (kUIClass_ProtectedUserText | kUIClass_ProjectAssembly)) != 0)
		{
			return false;
		}
		Cur = GetEnclosingUserWidget(Cur);
	}
	return true;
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
	PruneWeakArray(GActiveSpireWidgets, World);
	PruneWeakArray(GActiveSlidingTabButtons, World);
	for (auto It = GActiveChassisBgImages.CreateIterator(); It; ++It)
	{
		UImage* Img = It.Key().Get();
		if (!IsValid(Img) || (World != nullptr && Img->GetWorld() == World))
		{
			It.RemoveCurrent();
		}
	}
	PruneWeakArray(GActiveLaunchWidgets, World);
	PruneWeakArray(GActiveAlwaysOnHudWidgets, World);
	PruneWeakArray(GPendingPooledWidgets, World);
	PruneWeakArray(GPendingPostLayoutWidgets, World);
	for (auto It = GPostLayoutRetriedWidgets.CreateIterator(); It; ++It)
	{
		UUserWidget* Inst = It->Get();
		if (!IsValid(Inst) || (World != nullptr && Inst->GetWorld() == World))
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GLaunchBigButtonIconRole.CreateIterator(); It; ++It)
	{
		UWidget* Widget = It.Key().Get();
		if (!IsValid(Widget) || (World != nullptr && Widget->GetWorld() == World))
		{
			It.RemoveCurrent();
		}
	}
	GResolvedWidgetFlagsCache.Reset();
	GTitleNormalizedWidgets.Reset();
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
	PruneWeakArray(GActiveSpireWidgets);
	PruneWeakArray(GActiveSlidingTabButtons);
	for (auto It = GActiveChassisBgImages.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
	PruneWeakArray(GActiveLaunchWidgets);
	PruneWeakArray(GActiveAlwaysOnHudWidgets);
	PruneWeakArray(GPendingPooledWidgets);
	PruneWeakArray(GPendingPostLayoutWidgets);
	for (auto It = GPostLayoutRetriedWidgets.CreateIterator(); It; ++It)
	{
		if (!It->IsValid())
		{
			It.RemoveCurrent();
		}
	}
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
	for (auto It = GResolvedWidgetFlagsCache.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GTitleNormalizedWidgets.CreateIterator(); It; ++It)
	{
		if (!It->IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

bool IsAlreadySnapshotted(const UWidget* Widget)
{
	return IsValid(Widget) && GSnapshotStore && GSnapshotStore->Snapshots.Contains(Widget);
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
		Snap->ButtonBackgroundColor = Btn->GetBackgroundColor();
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
		Snap->SlateColor = Txt->GetColorAndOpacity();
		Snap->OverflowPolicy = Txt->GetTextOverflowPolicy();
	}
	else if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
	{
		Snap->Kind = FFFOriginalWidgetSnapshot::EKind::RichTextBlock;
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
					if (Snap.bModifiedButtonBgColor)
					{
						Btn->SetBackgroundColor(Snap.ButtonBackgroundColor);
					}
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
					// Do not restore cached Snap.Text on theme toggle-off so pooled UFGGameUI widgets
					// are never overwritten with stale text from an earlier recycled instance.
					Txt->SetColorAndOpacity(Snap.SlateColor);
					Txt->SetTextOverflowPolicy(Snap.OverflowPolicy);
					++RestoredCount;
				}
				break;
			case FFFOriginalWidgetSnapshot::EKind::RichTextBlock:
				if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Widget))
				{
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
	GActiveSpireWidgets.Empty();
	GActiveSlidingTabButtons.Empty();
	GActiveChassisBgImages.Empty();
	GPendingPooledWidgets.Empty();
	GPendingPostLayoutWidgets.Empty();
	GPostLayoutRetriedWidgets.Empty();
	ApplyAlwaysOnFantasyUIOverrides();

	const int32 RemainingSnapshots = GSnapshotStore ? GSnapshotStore->Snapshots.Num() : 0;
	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisUIThemePatcher: Steampunk HUD & Menu Overhaul disabled; restored %d widget(s) to vanilla (RemainingSnapshots=%d)."),
		RestoredCount, RemainingSnapshots);
}

UTexture2D* LoadKeepUITex(const TCHAR* Path)
{
	if (!Path || Path[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString PkgName = FPackageName::ObjectPathToPackageName(FString(Path));
	const int32 SecondSlash = PkgName.Find(TEXT("/"), ESearchCase::CaseSensitive, ESearchDir::FromStart, 1);
	if (SecondSlash <= 1 || !FPackageName::MountPointExists(PkgName.Left(SecondSlash + 1)))
	{
		return nullptr;
	}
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
	if (GThemeBrushes.bAttemptedLoad)
	{
		return GThemeBrushes.bLoaded && GThemeBrushes.PanelMahogany.IsValid();
	}
	GThemeBrushes.bAttemptedLoad = true;
	GThemeBrushes.bLoaded = false;

	if (!FPackageName::MountPointExists(TEXT("/FantisFactoryIcons/")))
	{
		return false;
	}

	auto LoadTex = [](const TCHAR* Path) -> UTexture2D*
	{
		return LoadKeepUITex(Path);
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
	GThemeBrushes.bLoaded = true;

	using namespace FantisFactoryUI::Tokens;
	MakeBoxBrush(GThemeBrushes.BrushMahogany, GThemeBrushes.PanelMahogany, FVector2D(256.0, 256.0), ToMargin(kMarginPanel));
	MakeBoxBrush(GThemeBrushes.BrushSidebarWalnut, GThemeBrushes.PanelSidebarWalnut, FVector2D(256.0, 256.0), ToMargin(kMarginPanel));
	MakeBoxBrush(GThemeBrushes.BrushAgedOak, GThemeBrushes.PanelAgedOak, FVector2D(256.0, 256.0), ToMargin(kMarginPanel));
	MakeBoxBrush(GThemeBrushes.BrushInputField, GThemeBrushes.InputWalnutField, FVector2D(256.0, 48.0), ToMargin(kMarginBar));
	MakeBoxBrush(GThemeBrushes.BrushSubHeaderBar, GThemeBrushes.SubHeaderBrassBar, FVector2D(256.0, 44.0), ToMargin(kMarginBar));
	MakeBoxBrush(GThemeBrushes.BrushTabInactive, GThemeBrushes.TabInactive, FVector2D(192.0, 48.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushTabActive, GThemeBrushes.TabActive, FVector2D(192.0, 48.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushSelectionBrassGlow, GThemeBrushes.SelectionBrassGlow, FVector2D(192.0, 64.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushWarningBanner, GThemeBrushes.BannerWarningParchment, FVector2D(384.0, 72.0), ToMargin(kMarginBanner));
	MakeImageBrush(GThemeBrushes.BrushKeepCourierCrest, GThemeBrushes.KeepCourierCrest, FVector2D(256.0, 256.0));
	MakeBoxBrush(GThemeBrushes.BrushGridAetherNotice, GThemeBrushes.GridAetherNotice, FVector2D(256.0, 128.0), ToMargin(kMarginNotice));
	MakeBoxBrush(GThemeBrushes.BrushCoverBrassHatch, GThemeBrushes.CoverBrassHatch, FVector2D(384.0, 160.0), ToMargin(kMarginHatch));
	MakeBoxBrush(GThemeBrushes.BrushParchment, GThemeBrushes.PanelParchment, FVector2D(256.0, 256.0), ToMargin(kMarginInset));
	MakeBoxBrush(GThemeBrushes.BrushBrassPlaque, GThemeBrushes.HeaderBrassPlaque, FVector2D(256.0, 64.0), ToMargin(kMarginHeader));
	MakeBoxBrush(GThemeBrushes.BrushBtnNormal, GThemeBrushes.BtnNormal, FVector2D(192.0, 64.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushBtnHover, GThemeBrushes.BtnHover, FVector2D(192.0, 64.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushBtnPressed, GThemeBrushes.BtnPressed, FVector2D(192.0, 64.0), ToMargin(kMarginControl));
	MakeBoxBrush(GThemeBrushes.BrushSlotCopperFelt, GThemeBrushes.SlotCopperFelt, FVector2D(128.0, 128.0), ToMargin(kMarginSlot));
	MakeBoxBrush(GThemeBrushes.BrushSlotActiveRune, GThemeBrushes.SlotActiveRune, FVector2D(128.0, 128.0), ToMargin(kMarginSlot));
	MakeBoxBrush(GThemeBrushes.BrushTubeFrame, GThemeBrushes.TubeFrame, FVector2D(256.0, 48.0), ToMargin(kMarginTube));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillAether, GThemeBrushes.TubeFillAether, FVector2D(256.0, 40.0), ToMargin(kMarginTubeFill));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillEmber, GThemeBrushes.TubeFillEmber, FVector2D(256.0, 40.0), ToMargin(kMarginTubeFill));
	MakeBoxBrush(GThemeBrushes.BrushTubeFillCrimson, GThemeBrushes.TubeFillCrimson, FVector2D(256.0, 40.0), ToMargin(kMarginTubeFill));
	MakeBoxBrush(GThemeBrushes.BrushSliderTrack, GThemeBrushes.SliderWoodTrack, FVector2D(256.0, 32.0), ToMargin(kMarginSlider));
	MakeImageBrush(GThemeBrushes.BrushSliderLever, GThemeBrushes.SliderBrassLever, FVector2D(28.0, 40.0));
	MakeBoxBrush(GThemeBrushes.BrushHotbarBeam, GThemeBrushes.HotbarBeam, FVector2D(512.0, 80.0), ToMargin(kMarginHotbar));
	MakeBoxBrush(GThemeBrushes.BrushGrimoire, GThemeBrushes.GrimoireBackdrop, FVector2D(512.0, 384.0), ToMargin(kMarginCatalog));
	MakeImageBrush(GThemeBrushes.BrushCompassRing, GThemeBrushes.CompassAstrolabeRing, FVector2D(256.0, 256.0));
	MakeImageBrush(GThemeBrushes.BrushRadialWheel, GThemeBrushes.RadialWoodWheel, FVector2D(512.0, 512.0));
	MakeImageBrush(GThemeBrushes.BrushGearSmall, GThemeBrushes.GearSmall, FVector2D(64.0, 64.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeDial, GThemeBrushes.GaugeBrassDial, FVector2D(128.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeNeedle, GThemeBrushes.GaugeNeedle, FVector2D(64.0, 64.0));
	MakeImageBrush(GThemeBrushes.BrushGaugeGlass, GThemeBrushes.GaugeGlass, FVector2D(128.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushSpireBackdrop, GThemeBrushes.SpireBackdrop, FVector2D(1024.0, 576.0));
	MakeBoxBrush(GThemeBrushes.BrushSpireSlotCard, GThemeBrushes.SpireSlotCard, FVector2D(256.0, 128.0), ToMargin(kMarginSpireCard));
	MakeImageBrush(GThemeBrushes.BrushLaunchConsoleBG, GThemeBrushes.LaunchConsoleBG, FVector2D(1546.0, 1024.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchAstrolabeKnob, GThemeBrushes.LaunchAstrolabeKnob, FVector2D(256.0, 256.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchAscensionLever, GThemeBrushes.LaunchAscensionLever, FVector2D(512.0, 128.0));
	MakeImageBrush(GThemeBrushes.BrushLaunchSliderHandle, GThemeBrushes.LaunchSliderHandle, FVector2D(58.0, 26.0));
	MakeBoxBrush(GThemeBrushes.BrushLaunchRitualBtnNormal, GThemeBrushes.LaunchRitualBtnNormal, FVector2D(128.0, 128.0), ToMargin(kMarginCatalog));
	MakeBoxBrush(GThemeBrushes.BrushLaunchRitualBtnGlow, GThemeBrushes.LaunchRitualBtnGlow, FVector2D(128.0, 128.0), ToMargin(kMarginCatalog));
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
	case EFFUIWidgetRole::HotbarContainer:
	case EFFUIWidgetRole::CompassAstrolabe: return &GThemeBrushes.BrushHotbarBeam;
	case EFFUIWidgetRole::GrimoireCatalog: return &GThemeBrushes.BrushGrimoire;
	case EFFUIWidgetRole::RadialWheel: return &GThemeBrushes.BrushRadialWheel;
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

	using namespace FantisFactoryUI::Tokens;
	const FString WidgetName = Widget->GetName();

	if (UImage* Img = Cast<UImage>(Widget))
	{
		const FSlateBrush& CurBrush = Img->GetBrush();
		if (WidgetName.Equals(TEXT("mFicsitLogo"), ESearchCase::IgnoreCase) && GThemeBrushes.GuildCrest.IsValid())
		{
			if (!IsMaterialBrush(CurBrush))
			{
				UTexture2D* TargetTex = GThemeBrushes.GuildCrest.Get();
				if (CurBrush.GetResourceObject() != TargetTex || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetBrushFromTexture(TargetTex, false);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mPhasePreview"), ESearchCase::IgnoreCase) && GThemeBrushes.SpirePhase[SpirePhaseIdx].IsValid())
		{
			if (!IsMaterialBrush(CurBrush))
			{
				UTexture2D* TargetTex = GThemeBrushes.SpirePhase[SpirePhaseIdx].Get();
				if (CurBrush.GetResourceObject() != TargetTex || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetBrushFromTexture(TargetTex, false);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			return true;
		}
		if ((WidgetName.Equals(TEXT("mBackdrop"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("Background"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BG"), ESearchCase::IgnoreCase))
			&& GThemeBrushes.SpireBackdrop.IsValid())
		{
			if (!IsMaterialBrush(CurBrush))
			{
				UTexture2D* TargetTex = GThemeBrushes.SpireBackdrop.Get();
				if (CurBrush.GetResourceObject() != TargetTex || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetBrushFromTexture(TargetTex, false);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mLever"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(AccentGold());
			if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mCapsule"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(TextBodyOnWood());
			if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mLeverScreen"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(AccentEmber());
			if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmark"), ESearchCase::IgnoreCase))
		{
			const FLinearColor TargetCol = ToLinear(AccentAether());
			if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
			{
				SnapshotOriginalIfNeeded(Widget, bIsArchetype);
				Img->SetColorAndOpacity(TargetCol);
			}
			return true;
		}
		if (WidgetName.Equals(TEXT("mCompletedCheckmarkBG"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("BackgroundImage"), ESearchCase::IgnoreCase))
		{
			if (!IsMaterialBrush(CurBrush))
			{
				FSlateBrush TargetBrush = GThemeBrushes.BrushSpireSlotCard;
				TargetBrush.ImageSize = CurBrush.ImageSize;
				if (!(CurBrush == TargetBrush) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Widget, bIsArchetype);
					Img->SetBrush(TargetBrush);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			return true;
		}
	}
	else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
	{
		if (WidgetName.Equals(TEXT("mProjectAssText"), ESearchCase::IgnoreCase))
		{
			const FText TargetText = NSLOCTEXT("FantisFactory", "SpireGreatWorkHeader", "THE GREAT WORK");
			if (!Txt->GetText().EqualTo(TargetText))
			{
				Txt->SetText(TargetText);
			}
		}
		else if (WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase))
		{
			const FText TargetText = NSLOCTEXT("FantisFactory", "SpireConsoleTitle", "SPIRE OF ASCENSION");
			if (!Txt->GetText().EqualTo(TargetText))
			{
				Txt->SetText(TargetText);
			}
		}

		// Zero-opacity & inherited-color guard: never reveal hidden Spire text.
		const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
		if (Txt->GetRenderOpacity() <= kZeroOpacityThreshold
			|| !CurSlateCol.IsColorSpecified()
			|| CurSlateCol.GetSpecifiedColor().A <= kZeroOpacityThreshold)
		{
			return true;
		}

		const bool bIsHeader = WidgetName.Equals(TEXT("mProjectAssText"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase);
		const bool bIsPhaseTitle = bIsHeader
			|| WidgetName.Equals(TEXT("mPhaseName"), ESearchCase::IgnoreCase)
			|| WidgetName.Equals(TEXT("mPhaseText"), ESearchCase::IgnoreCase);
		const FLinearColor TargetCol = ToLinear(bIsPhaseTitle ? TextTitleGold() : TextBodyOnWood());
		const bool bNeedColor = !SlateColorMatchesLinear(CurSlateCol, TargetCol);
		const bool bNeedOverflow = bIsHeader && Txt->GetTextOverflowPolicy() != ETextOverflowPolicy::Ellipsis;
		if (bNeedColor || bNeedOverflow)
		{
			SnapshotOriginalIfNeeded(Widget, bIsArchetype);
			if (bNeedColor)
			{
				Txt->SetColorAndOpacity(FSlateColor(TargetCol));
			}
			if (bNeedOverflow)
			{
				Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
			}
		}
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
	if (!IsValid(Widget))
	{
		return kUIClass_None;
	}
	const UUserWidget* RootUserW = Cast<UUserWidget>(Widget);
	if (!RootUserW)
	{
		RootUserW = Widget->GetTypedOuter<UUserWidget>();
	}
	if (!IsValid(RootUserW))
	{
		return kUIClass_None;
	}
	if (const uint8* Cached = GResolvedWidgetFlagsCache.Find(RootUserW))
	{
		return *Cached;
	}

	uint8 Combined = kUIClass_None;
	const UUserWidget* UserW = RootUserW;
	for (int32 Depth = 0; Depth < 8 && IsValid(UserW); ++Depth)
	{
		const uint8 CurFlags = GetCachedWidgetClassFlags(UserW->GetClass());
		// Strict boundary: if the direct owner OR any ancestor is non-vanilla (SML, Mod Options,
		// HudItemTooltips, FantisFactory, third-party mod) or a protected user-text widget
		// (Chat, Sign, Tooltip, To-Do, Search, Blueprint Save), abort immediately.
		if ((CurFlags & kUIClass_VanillaFactoryGame) == 0
			|| (CurFlags & kUIClass_ProtectedUserText) != 0)
		{
			Combined = kUIClass_None;
			break;
		}

		// Window_DarkMode title normalization applies ONLY to widgets directly owned by
		// Widget_Window_DarkMode itself (Depth == 0), NEVER to slotted body child UUserWidgets.
		if (Depth == 0 && (CurFlags & kUIClass_WindowChromeOnlyTitles) != 0)
		{
			Combined |= kUIClass_AlwaysNormalizeTitles;
		}
		Combined |= (CurFlags & (kUIClass_ProjectAssembly | kUIClass_AlwaysNormalizeTitles | kUIClass_AlwaysPerFrameHud));
		UserW = GetEnclosingUserWidget(UserW);
	}

	// Only walk Slate parent chain when UClass flags actually matched (avoids 24 FString allocs per SetText!).
	if (Combined != kUIClass_None && IsHostedByExcludedSlateOverlay(RootUserW))
	{
		Combined = kUIClass_None;
	}

	// Cache once RootUserW is live/mounted (avoid locking in kUIClass_None while detached pre-Construct).
	if (RootUserW->GetParent() != nullptr || RootUserW->IsInViewport() || RootUserW->GetCachedWidget().IsValid())
	{
		GResolvedWidgetFlagsCache.Add(RootUserW, Combined);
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
	if (Flags == kUIClass_None)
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

void NormalizeFantasyTitlesInWidgetTree(
	UWidgetTree* Tree,
	const UUserWidget* TreeOwner,
	TSet<UWidgetTree*>& VisitedTrees)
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
			// Strictly refuse to recurse into SML, Mod Options, HudItemTooltips, FantisFactory,
			// third-party mod widgets, protected user-text widgets, or Project Assembly consoles.
			if (!IsSafeForAlwaysOnTitleNormalization(Nested))
			{
				return;
			}
			const uint8 NestedFlags = GetCachedWidgetClassFlags(Nested->GetClass());
			// Do not recurse through Widget_Window_DarkMode's slotted body children; only
			// normalize explicit allowlisted title/window-chrome widgets.
			if ((NestedFlags & (kUIClass_AlwaysNormalizeTitles | kUIClass_WindowChromeOnlyTitles)) != 0)
			{
				NormalizeWindowAndLabelProperties(Nested);
				NormalizeFantasyTitlesInWidgetTree(Nested->WidgetTree, Nested, VisitedTrees);
			}
			return;
		}
		// Resolve true UUserWidget owner for leaf text widgets so NamedSlot children
		// slotted inside Widget_Window_DarkMode::WindowBody are never normalized unless
		// their own class is allowlisted and safe.
		const UUserWidget* RealOwner = Widget->GetTypedOuter<UUserWidget>();
		if (IsValid(RealOwner))
		{
			if (!IsSafeForAlwaysOnTitleNormalization(RealOwner))
			{
				return;
			}
			const uint8 OwnerFlags = GetCachedWidgetClassFlags(RealOwner->GetClass());
			const bool bOwnerAllowed = ((OwnerFlags & kUIClass_AlwaysNormalizeTitles) != 0)
				|| (((OwnerFlags & kUIClass_WindowChromeOnlyTitles) != 0) && RealOwner == TreeOwner);
			if (!bOwnerAllowed)
			{
				return;
			}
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
	(void)bIsArchetype;
	if (!IsValid(RichTxt))
	{
		return;
	}
	const FString CurStr = RichTxt->GetText().ToString();
	const FTCHARToUTF8 CurUtf8(*CurStr);
	const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
		std::string_view(CurUtf8.Get(), CurUtf8.Length()));

	const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
	const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
	if (RewrittenFStr != CurStr)
	{
		RichTxt->SetText(FText::FromString(RewrittenFStr));
	}

	if (RichTxt->GetRenderOpacity() <= FantisFactoryUI::Tokens::kZeroOpacityThreshold)
	{
		return;
	}
	const bool bIsLabelSub = OuterClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase);
	const FLinearColor RichCol = ToLinear(
		bIsLabelSub
			? FantisFactoryUI::Tokens::TextBodyOnParchment()
			: FantisFactoryUI::Tokens::TextBodyOnWood());
	RichTxt->SetDefaultColorAndOpacity(FSlateColor(RichCol));
}

void ApplyTextShadowIfChanged(UTextBlock* Txt, const FantisFactoryUI::Tokens::FShadowSpec& Spec)
{
	const FVector2D TargetOffset(Spec.OffsetX, Spec.OffsetY);
	const FLinearColor TargetCol = ToLinear(Spec.Color);
	if (!Txt->GetShadowOffset().Equals(TargetOffset, 1e-2f))
	{
		Txt->SetShadowOffset(TargetOffset);
	}
	if (!ColorsNearlyEqual(Txt->GetShadowColorAndOpacity(), TargetCol))
	{
		Txt->SetShadowColorAndOpacity(TargetCol);
	}
}

void RewriteLaunchTextBlock(UTextBlock* Txt, const FString& OuterClassName, const bool bIsArchetype)
{
	(void)bIsArchetype;
	if (!IsValid(Txt))
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	const FString WidgetName = Txt->GetName();
	const FString CurStr = Txt->GetText().ToString();
	const FTCHARToUTF8 CurUtf8(*CurStr);
	const std::string Rewritten = FantisFactoryUI::RewriteProjectAssemblyLaunchText(
		std::string_view(CurUtf8.Get(), CurUtf8.Length()));

	const FUTF8ToTCHAR Conv(Rewritten.data(), static_cast<int32>(Rewritten.size()));
	const FString RewrittenFStr = FString::ConstructFromPtrSize(Conv.Get(), Conv.Length());
	if (RewrittenFStr != CurStr)
	{
		Txt->SetText(FText::FromString(RewrittenFStr));
	}

	// Zero-opacity guard: never reveal intentionally faded-out Launch Console labels.
	const float CurOpacity = Txt->GetRenderOpacity();
	if (CurOpacity <= kZeroOpacityThreshold)
	{
		return;
	}
	const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
	if (CurSlateCol.IsColorSpecified() && CurSlateCol.GetSpecifiedColor().A <= kZeroOpacityThreshold)
	{
		return;
	}

	auto LiftVisibleDimmedOpacity = [Txt, CurOpacity]()
	{
		if (CurOpacity > kZeroOpacityThreshold && CurOpacity < 0.99f)
		{
			Txt->SetRenderOpacity(1.0f);
		}
	};

	FLinearColor TextCol = ToLinear(TextBodyOnWood());
	if (WidgetName.Equals(TEXT("mTitleText"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mLaunchLabel"), ESearchCase::IgnoreCase)
		|| OuterClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(TextTitleGold());
	}
	else if (WidgetName.Equals(TEXT("mPaLaunchText"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(TextTitleGold());
		ApplyTextShadowIfChanged(Txt, kShadowHeading);
	}
	else if (WidgetName.Equals(TEXT("mInstructionLabel"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(TextTitleGold());
		LiftVisibleDimmedOpacity();
		ApplyTextShadowIfChanged(Txt, kShadowHeading);
	}
	else if (WidgetName.Equals(TEXT("mInstructionTextObject"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(TextConsoleBright());
		LiftVisibleDimmedOpacity();
		ApplyTextShadowIfChanged(Txt, kShadowHero);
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
			? ToLinear(AccentAether())
			: ToLinear(AccentEmber());
		LiftVisibleDimmedOpacity();
		ApplyTextShadowIfChanged(Txt, kShadowHeading);
	}
	else if (WidgetName.Contains(TEXT("Instruction"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mValueText"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mValueTextObject"), ESearchCase::IgnoreCase)
		|| WidgetName.Equals(TEXT("mPreviousValueTextObject"), ESearchCase::IgnoreCase))
	{
		TextCol = ToLinear(TextConsoleReadout());
		LiftVisibleDimmedOpacity();
		ApplyTextShadowIfChanged(Txt, kShadowSubtle);
	}

	if (!SlateColorMatchesLinear(CurSlateCol, TextCol))
	{
		Txt->SetColorAndOpacity(FSlateColor(TextCol));
	}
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
				FSlateBrush B = GThemeBrushes.BrushLaunchAstrolabeKnob;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				const FVector2D TargetPivot(0.5f, 0.5f);
				if (!Img->GetRenderTransformPivot().Equals(TargetPivot, 1e-3f))
				{
					Img->SetRenderTransformPivot(TargetPivot);
				}
				if (!FMath::IsNearlyEqual(Img->GetRenderTransformAngle(), KnobAngleDeg, 0.05f))
				{
					Img->SetRenderTransformAngle(KnobAngleDeg);
				}
			}
			else if (ChildName.StartsWith(TEXT("Image_")) || ChildName.StartsWith(TEXT("mStep")))
			{
				const FLinearColor CurC = Img->GetColorAndOpacity();
				if (CurC.R > 0.65f && CurC.G < 0.40f && CurC.B < 0.15f)
				{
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
				FSlateBrush B = GThemeBrushes.BrushLaunchAscensionLever;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				const FVector2D TargetPivot(0.5f, 0.5f);
				if (!Img->GetRenderTransformPivot().Equals(TargetPivot, 1e-3f))
				{
					Img->SetRenderTransformPivot(TargetPivot);
				}
				FWidgetTransform Xform;
				Xform.Scale = FVector2D(0.86f, 0.22f);
				Xform.Translation = FVector2D(0.0f, FMath::Lerp(195.0f, -200.0f, LeverAlpha));
				const FWidgetTransform CurXform = Img->GetRenderTransform();
				if (!CurXform.Scale.Equals(Xform.Scale, 1e-3f) || !CurXform.Translation.Equals(Xform.Translation, 0.1f))
				{
					Img->SetRenderTransform(Xform);
				}
				const FLinearColor TargetCol = ToLinear((IsLit > 0.5f)
					? FantisFactoryUI::Tokens::LaunchLeverLit()
					: FantisFactoryUI::Tokens::LaunchLeverDim());
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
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
				FSlateBrush B = bIsOn ? GThemeBrushes.BrushLaunchRuneSwitchOn : GThemeBrushes.BrushLaunchRuneSwitchOff;
				if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
				{
					B.ImageSize = Img->GetBrush().ImageSize;
				}
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if (ChildName.Equals(TEXT("ButtonPanel"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Tokens::SwitchPanelBronze());
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
			}
			else if (ChildName.Equals(TEXT("glow3"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Tokens::LaunchAmberGlow(0.65f));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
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
				FSlateBrush B = Img->GetBrush();
				B.SetResourceObject(IconTex);
				B.DrawAs = ESlateBrushDrawType::Image;
				B.ImageSize = FVector2D(68.0, 68.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if ((ChildName.Equals(TEXT("Idle"), ESearchCase::IgnoreCase)
					|| ChildName.Equals(TEXT("Disabled"), ESearchCase::IgnoreCase))
				&& GThemeBrushes.LaunchRitualBtnNormal.IsValid())
			{
				FSlateBrush B = GThemeBrushes.BrushLaunchRitualBtnNormal;
				B.ImageSize = FVector2D(131.0, 90.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if ((ChildName.Equals(TEXT("Hovered"), ESearchCase::IgnoreCase)
					|| ChildName.Equals(TEXT("Clicked"), ESearchCase::IgnoreCase))
				&& GThemeBrushes.LaunchRitualBtnGlow.IsValid())
			{
				FSlateBrush B = GThemeBrushes.BrushLaunchRitualBtnGlow;
				B.ImageSize = FVector2D(131.0, 90.0);
				B.TintColor = FSlateColor(FLinearColor::White);
				if (!(Img->GetBrush() == B))
				{
					Img->SetBrush(B);
				}
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if (ChildName.Equals(TEXT("IdleGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("HoveredGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("ClickedGlow"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Tokens::LaunchAmberGlow(0.28f));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
			}
			else if (ChildName.Contains(TEXT("FocusBorder"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Tokens::AccentGold(FantisFactoryUI::Tokens::kBezelTintAlpha));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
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
					FSlateBrush B = GThemeBrushes.BrushLaunchConsoleBG;
					const UE::Slate::FDeprecateVector2DResult CurSz = Img->GetBrush().ImageSize;
					B.ImageSize = (CurSz.X > 64.0 && CurSz.Y > 64.0) ? CurSz : FVector2D(1546.0, 1024.0);
					B.TintColor = FSlateColor(FLinearColor::White);
					if (!(Img->GetBrush() == B))
					{
						Img->SetBrush(B);
					}
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
					{
						Img->SetColorAndOpacity(FLinearColor::White);
					}
				}
				else if (WidgetName.Equals(TEXT("mFicsitLogo"), ESearchCase::IgnoreCase) && GThemeBrushes.GuildCrest.IsValid())
				{
					FSlateBrush B;
					B.SetResourceObject(GThemeBrushes.GuildCrest.Get());
					B.DrawAs = ESlateBrushDrawType::Image;
					B.ImageSize = FVector2D(28.0, 28.0);
					B.TintColor = FSlateColor(FLinearColor::White);
					if (!(Img->GetBrush() == B))
					{
						Img->SetBrush(B);
					}
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
					{
						Img->SetColorAndOpacity(FLinearColor::White);
					}
				}
				else if (WidgetName.Equals(TEXT("mCurrentInstructionBorder"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mCurrentInsturctionCheckmark"), ESearchCase::IgnoreCase))
				{
					const FLinearColor GoldCol = ToLinear(FantisFactoryUI::Tokens::AccentGold());
					if (!SlateColorMatchesLinear(Img->GetBrush().TintColor, GoldCol))
					{
						FSlateBrush B = Img->GetBrush();
						B.TintColor = FSlateColor(GoldCol);
						Img->SetBrush(B);
					}
				}
			}
			else if (bIsWindowDarkMode)
			{
				if (WidgetName.Equals(TEXT("mHeaderBG"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mBottomBar"), ESearchCase::IgnoreCase))
				{
					FSlateBrush B = GThemeBrushes.BrushMahogany;
					B.TintColor = FSlateColor(FLinearColor::White);
					if (!(Img->GetBrush() == B))
					{
						Img->SetBrush(B);
					}
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
					{
						Img->SetColorAndOpacity(FLinearColor::White);
					}
				}
				else if (WidgetName.Equals(TEXT("mTabsDivider"), ESearchCase::IgnoreCase))
				{
					const FLinearColor GoldCol = ToLinear(FantisFactoryUI::Tokens::AccentGold());
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), GoldCol))
					{
						Img->SetColorAndOpacity(GoldCol);
					}
				}
			}
			else if (bIsLabelSub)
			{
				if (WidgetName.Equals(TEXT("mLabelImage"), ESearchCase::IgnoreCase))
				{
					FSlateBrush B = GThemeBrushes.BrushParchment;
					if (Img->GetBrush().ImageSize.X > 1.0 && Img->GetBrush().ImageSize.Y > 1.0)
					{
						B.ImageSize = Img->GetBrush().ImageSize;
					}
					B.TintColor = FSlateColor(FLinearColor::White);
					if (!(Img->GetBrush() == B))
					{
						Img->SetBrush(B);
					}
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
					{
						Img->SetColorAndOpacity(FLinearColor::White);
					}
				}
				else if (WidgetName.Equals(TEXT("mLabelConnector"), ESearchCase::IgnoreCase))
				{
					const FLinearColor GoldCol = ToLinear(FantisFactoryUI::Tokens::AccentGold());
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), GoldCol))
					{
						Img->SetColorAndOpacity(GoldCol);
					}
				}
			}
			else if (bIsTogglable && WidgetName.Equals(TEXT("mButton"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Tokens::TextConsoleReadout());
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					Img->SetColorAndOpacity(TargetCol);
				}
			}
			else if (bIsCredits && (WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase) || WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)))
			{
				if (!IsMaterialBrush(Img->GetBrush()) && !(Img->GetBrush() == GThemeBrushes.BrushMahogany))
				{
					Img->SetBrush(GThemeBrushes.BrushMahogany);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
		}
		else if (URetainerBox* Retainer = Cast<URetainerBox>(Widget))
		{
			if (bIsLaunchMain && WidgetName.Equals(TEXT("mScreen"), ESearchCase::IgnoreCase))
			{
				if (Retainer->GetEffectMaterial() != nullptr)
				{
					Retainer->SetEffectMaterial(nullptr);
					if (Retainer->GetRenderOpacity() > FantisFactoryUI::Tokens::kZeroOpacityThreshold && Retainer->GetRenderOpacity() < 0.99f)
					{
						Retainer->SetRenderOpacity(1.0f);
					}
					Retainer->RequestRender();
				}
			}
		}
		else if (UProgressBar* PB = Cast<UProgressBar>(Widget))
		{
			if (WidgetName.Equals(TEXT("mCurrentInstructionProgress"), ESearchCase::IgnoreCase))
			{
				const FLinearColor GoldCol = ToLinear(FantisFactoryUI::Tokens::AccentGold());
				if (!ColorsNearlyEqual(PB->GetFillColorAndOpacity(), GoldCol))
				{
					FProgressBarStyle Style = PB->GetWidgetStyle();
					Style.BackgroundImage.TintColor = FSlateColor(GoldCol);
					PB->SetWidgetStyle(Style);
					PB->SetFillColorAndOpacity(GoldCol);
				}
			}
		}
		else if (UBorder* Border = Cast<UBorder>(Widget))
		{
			if (WidgetName.StartsWith(TEXT("Highlight_"), ESearchCase::IgnoreCase)
				|| IsMaterialBrush(Border->Background)
				|| (bIsCredits
					&& (WidgetName.Contains(TEXT("Fade"), ESearchCase::IgnoreCase)
						|| WidgetName.Contains(TEXT("Overlay"), ESearchCase::IgnoreCase))))
			{
				return;
			}
			const FLinearColor CurCol = Border->GetBrushColor();
			if (Border->Background.DrawAs != ESlateBrushDrawType::NoDrawType && CurCol.A >= FantisFactoryUI::Tokens::kZeroOpacityThreshold)
			{
				if (WidgetName.Contains(TEXT("Instruction"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Screen"), ESearchCase::IgnoreCase))
				{
					if (!(Border->Background == GThemeBrushes.BrushSidebarWalnut))
					{
						Border->SetBrush(GThemeBrushes.BrushSidebarWalnut);
						Border->SetBrushColor(FLinearColor::White);
					}
				}
				else if (bIsCredits || FantisFactoryUI::IsNeutralGreyOrHarshOrangeOrWhite(CurCol.R, CurCol.G, CurCol.B, CurCol.A))
				{
					if (!(Border->Background == GThemeBrushes.BrushMahogany))
					{
						Border->SetBrush(GThemeBrushes.BrushMahogany);
						Border->SetBrushColor(FLinearColor::White);
					}
				}
			}
		}
		else if (USlider* Slider = Cast<USlider>(Widget))
		{
			if (!OuterClassName.Contains(TEXT("PA_Launch_Lever"), ESearchCase::IgnoreCase)
				&& !WidgetName.Contains(TEXT("LaunchLever"), ESearchCase::IgnoreCase))
			{
				FSliderStyle Style = Slider->GetWidgetStyle();
				FSlateBrush Thumb = GThemeBrushes.LaunchSliderHandle.IsValid()
					? GThemeBrushes.BrushLaunchSliderHandle
					: GThemeBrushes.BrushSliderLever;
				Thumb.ImageSize = FVector2D(58.0, 26.0);
				Thumb.TintColor = FSlateColor(FLinearColor::White);
				if (!(Style.NormalThumbImage == Thumb))
				{
					Style.SetNormalThumbImage(Thumb);
					Style.SetHoveredThumbImage(Thumb);
					Slider->SetWidgetStyle(Style);
				}
			}
		}
		else if (UButton* Btn = Cast<UButton>(Widget))
		{
			if (!OuterClassName.Contains(TEXT("PA_Launch_Switch"), ESearchCase::IgnoreCase)
				&& !OuterClassName.Contains(TEXT("GlowingFactoryButton"), ESearchCase::IgnoreCase))
			{
				FButtonStyle Style = Btn->GetStyle();
				if (!IsTransparentOrInvisibleBrush(Style.Normal)
					&& !IsMaterialBrush(Style.Normal)
					&& !(Style.Normal == GThemeBrushes.BrushBtnNormal))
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
				if (RichTxt->GetRenderOpacity() > FantisFactoryUI::Tokens::kZeroOpacityThreshold)
				{
					RichTxt->SetDefaultColorAndOpacity(FSlateColor(ToLinear(FantisFactoryUI::Tokens::TextBodyOnWood())));
				}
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
				// Always-On Credits must NEVER snapshot into toggleable GSnapshotStore.
				const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
				if (Txt->GetRenderOpacity() > FantisFactoryUI::Tokens::kZeroOpacityThreshold
					&& CurSlateCol.IsColorSpecified()
					&& CurSlateCol.GetSpecifiedColor().A > FantisFactoryUI::Tokens::kZeroOpacityThreshold)
				{
					const bool bHeaderText = WidgetName.Contains(TEXT("Title"), ESearchCase::IgnoreCase)
						|| WidgetName.Contains(TEXT("Header"), ESearchCase::IgnoreCase);
					const FLinearColor CreditsCol = ToLinear(
						bHeaderText
							? FantisFactoryUI::Tokens::TextTitleGold()
							: FantisFactoryUI::Tokens::TextBodyOnWood());
					if (!SlateColorMatchesLinear(CurSlateCol, CreditsCol))
					{
						Txt->SetColorAndOpacity(FSlateColor(CreditsCol));
					}
				}
			}
			else
			{
				RewriteLaunchTextBlock(Txt, OuterClassName, bIsArchetype);
			}
		}
	});
}

struct FFFWidgetLayoutBoundsHint
{
	double EffectiveW = 0.0;
	double EffectiveH = 0.0;
	bool bFillsFixedParentContainer = false;
	bool bHasVerifiedLayoutBounds = false;
};

FFFWidgetLayoutBoundsHint ComputeWidgetLayoutBoundsHint(const UWidget* Widget, const FVector2D& BrushImageSize)
{
	FFFWidgetLayoutBoundsHint Hint;
	Hint.EffectiveW = BrushImageSize.X;
	Hint.EffectiveH = BrushImageSize.Y;
	if (!IsValid(Widget))
	{
		return Hint;
	}

	const FVector2D GeoSize = Widget->GetCachedGeometry().GetLocalSize();
	if (GeoSize.X > 1.0 && GeoSize.Y > 1.0)
	{
		Hint.EffectiveW = GeoSize.X;
		Hint.EffectiveH = GeoSize.Y;
		Hint.bHasVerifiedLayoutBounds = true;
		return Hint;
	}

	if (const UCanvasPanelSlot* CanvasSlot = Cast<UCanvasPanelSlot>(Widget->Slot))
	{
		if (!CanvasSlot->GetAutoSize())
		{
			const FAnchors Anchors = CanvasSlot->GetAnchors();
			if (Anchors.IsStretchedHorizontal() && Anchors.IsStretchedVertical())
			{
				Hint.bFillsFixedParentContainer = true;
				Hint.bHasVerifiedLayoutBounds = true;
				return Hint;
			}
			const FVector2D SlotSize = CanvasSlot->GetSize();
			if (SlotSize.X > 1.0 && SlotSize.Y > 1.0)
			{
				Hint.EffectiveW = SlotSize.X;
				Hint.EffectiveH = SlotSize.Y;
				Hint.bHasVerifiedLayoutBounds = true;
				return Hint;
			}
		}
	}

	if (const USizeBox* SizeBox = Cast<USizeBox>(Widget->GetParent()))
	{
		const bool bHasW = SizeBox->IsWidthOverride();
		const bool bHasH = SizeBox->IsHeightOverride();
		if (bHasW)
		{
			Hint.EffectiveW = SizeBox->GetWidthOverride();
		}
		if (bHasH)
		{
			Hint.EffectiveH = SizeBox->GetHeightOverride();
		}
		if (bHasW && bHasH && Hint.EffectiveW > 1.0 && Hint.EffectiveH > 1.0)
		{
			Hint.bHasVerifiedLayoutBounds = true;
		}
	}
	return Hint;
}

void ApplyRoleBrushToImage(
	UImage* Img,
	const FSlateBrush& SourceBrush,
	const FLinearColor& TargetColor = FLinearColor::White,
	const FVector2D* ExplicitBoxSize = nullptr)
{
	if (!IsValid(Img) || IsImageEffectivelyHidden(Img) || IsPreservedMaterialBrush(Img->GetBrush()))
	{
		return;
	}
	const FSlateBrush& CurBrush = Img->GetBrush();
	FSlateBrush NewBrush = SourceBrush;
	NewBrush.TintColor = FSlateColor(FLinearColor::White);
	NewBrush.Tiling = ESlateBrushTileType::NoTile;
	if (ExplicitBoxSize != nullptr)
	{
		NewBrush.ImageSize = *ExplicitBoxSize;
	}
	else
	{
		// CRITICAL (UE 5.6 Slate): SImage::ComputeDesiredSize returns Brush.ImageSize directly,
		// whereas 9-slice corner geometry in FSlateElementBatcher::AddBoxElements uses TextureWidth * Margin.
		// Always preserve CurBrush.ImageSize (including 0x0 on Overlay-fill ContentBackground images)
		// so replacing a brush NEVER inflates Auto-sized boxes, footers, badges, or prompts!
		NewBrush.ImageSize = CurBrush.ImageSize;
	}
	if (!(CurBrush == NewBrush) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetColor))
	{
		SnapshotOriginalIfNeeded(Img, false);
		Img->SetBrush(NewBrush);
		Img->SetColorAndOpacity(TargetColor);
	}
}

void ApplyRoleBrushToBorder(
	UBorder* Border,
	const FSlateBrush& SourceBrush,
	const FLinearColor& TargetColor = FLinearColor::White)
{
	if (!IsValid(Border))
	{
		return;
	}
	FSlateBrush NewBrush = SourceBrush;
	NewBrush.TintColor = FSlateColor(FLinearColor::White);
	NewBrush.Tiling = ESlateBrushTileType::NoTile;
	NewBrush.ImageSize = Border->Background.ImageSize;
	if (!(Border->Background == NewBrush) || !ColorsNearlyEqual(Border->GetBrushColor(), TargetColor))
	{
		SnapshotOriginalIfNeeded(Border, false);
		Border->SetBrush(NewBrush);
		Border->SetBrushColor(TargetColor);
	}
}

/**
 * Slim single-strip styling for Widget_PlayerInteraction_C ("Press [E] to drive ..."):
 * keeps the original compact Rectangle_Background_Square brushes & 16x16 keycap size
 * so the prompt NEVER inflates into giant brass cards or splits into two boxed halves.
 */
void ThemePlayerInteractionPromptSubWidget(UUserWidget* PromptWidget)
{
	if (!GSteampunkUIEnabled || !IsValid(PromptWidget) || !IsValid(PromptWidget->WidgetTree))
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	PromptWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != PromptWidget)
		{
			return;
		}
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (IsImageEffectivelyHidden(Img) || IsMaterialBrush(Img->GetBrush()))
			{
				return;
			}
			const FString ChildName = Child->GetName();
			if (ChildName.Equals(TEXT("BG"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("bg_1"), ESearchCase::IgnoreCase))
			{
				const FLinearColor StripCol = ToLinear(SlimPromptBacking());
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, StripCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(StripCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if (ChildName.Equals(TEXT("mKeyBackground"), ESearchCase::IgnoreCase))
			{
				const FLinearColor KeyCol = ToLinear(SlimKeycapBrass());
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, KeyCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(KeyCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
		}
	});
}

void SyncSlidingTabButtonStyle(UUserWidget* TabBtn)
{
	if (!GSteampunkUIEnabled || !IsValid(TabBtn) || !IsValid(TabBtn->WidgetTree) || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	bool bIsActive = false;
	ReadLaunchBoolProp(TabBtn, TEXT("IsActive"), bIsActive);

	const FSlateBrush& TargetNormal = bIsActive ? GThemeBrushes.BrushTabActive : GThemeBrushes.BrushTabInactive;
	const FSlateBrush& TargetHovered = bIsActive ? GThemeBrushes.BrushTabActive : GThemeBrushes.BrushBtnHover;
	const FSlateBrush& TargetPressed = GThemeBrushes.BrushTabActive;
	const FLinearColor TargetTextCol = ToLinear(bIsActive ? TextConsoleBright() : TextBodyOnWood());

	TabBtn->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != TabBtn)
		{
			return;
		}
		if (UButton* Btn = Cast<UButton>(Child))
		{
			if (Child->GetName().Equals(TEXT("mButton"), ESearchCase::IgnoreCase))
			{
				FButtonStyle Style = Btn->GetStyle();
				if (IsTransparentOrInvisibleBrush(Style.Normal)
					|| IsMaterialBrush(Style.Normal)
					|| IsMaterialBrush(Style.Hovered)
					|| IsMaterialBrush(Style.Pressed)
					|| IsMaterialBrush(Style.Disabled))
				{
					return;
				}
				const FSlateBrush NewNormal = MakeSizePreservingBrush(TargetNormal, Style.Normal);
				const FSlateBrush NewHovered = MakeSizePreservingBrush(TargetHovered, Style.Hovered);
				const FSlateBrush NewPressed = MakeSizePreservingBrush(TargetPressed, Style.Pressed);
				const FSlateBrush NewDisabled = MakeSizePreservingBrush(GThemeBrushes.BrushSidebarWalnut, Style.Disabled);
				const bool bNeedStyle = !(Style.Normal == NewNormal)
					|| !(Style.Hovered == NewHovered)
					|| !(Style.Pressed == NewPressed)
					|| !(Style.Disabled == NewDisabled);
				const bool bNeedBg = !ColorsNearlyEqual(Btn->GetBackgroundColor(), FLinearColor::White);
				if (bNeedStyle || bNeedBg)
				{
					FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Btn, false);
					if (bNeedStyle)
					{
						Style.SetNormal(NewNormal);
						Style.SetHovered(NewHovered);
						Style.SetPressed(NewPressed);
						Style.SetDisabled(NewDisabled);
						Btn->SetStyle(Style);
					}
					if (bNeedBg)
					{
						if (Snap)
						{
							Snap->bModifiedButtonBgColor = true;
						}
						Btn->SetBackgroundColor(FLinearColor::White);
					}
				}
			}
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Child))
		{
			if (Child->GetName().Equals(TEXT("mTitleObject"), ESearchCase::IgnoreCase))
			{
				const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
				if (Txt->GetRenderOpacity() > kZeroOpacityThreshold
					&& CurSlateCol.IsColorSpecified()
					&& CurSlateCol.GetSpecifiedColor().A > kZeroOpacityThreshold
					&& !SlateColorMatchesLinear(CurSlateCol, TargetTextCol))
				{
					SnapshotOriginalIfNeeded(Txt, false);
					Txt->SetColorAndOpacity(FSlateColor(TargetTextCol));
				}
			}
		}
	});
}

void ThemeLabelSubWidget(UUserWidget* LabelWidget)
{
	if (!GSteampunkUIEnabled || !IsValid(LabelWidget) || !IsValid(LabelWidget->WidgetTree) || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	LabelWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != LabelWidget)
		{
			return;
		}
		const FString ChildName = Child->GetName();
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (IsImageEffectivelyHidden(Img) || IsMaterialBrush(Img->GetBrush()))
			{
				return;
			}
			if (ChildName.Equals(TEXT("mLabelImage"), ESearchCase::IgnoreCase))
			{
				ApplyRoleBrushToImage(Img, GThemeBrushes.BrushSubHeaderBar, FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("mLabelConnector"), ESearchCase::IgnoreCase))
			{
				const FLinearColor BrassCol = ToLinear(AccentBrass());
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, BrassCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(BrassCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
		}
		else if (URichTextBlock* RichTxt = Cast<URichTextBlock>(Child))
		{
			if (RichTxt->GetRenderOpacity() > kZeroOpacityThreshold && !IsAlreadySnapshotted(RichTxt))
			{
				SnapshotOriginalIfNeeded(RichTxt, false);
				RichTxt->SetDefaultColorAndOpacity(FSlateColor(ToLinear(TextTitleGold())));
			}
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Child))
		{
			const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
			if (Txt->GetRenderOpacity() > kZeroOpacityThreshold
				&& CurSlateCol.IsColorSpecified()
				&& CurSlateCol.GetSpecifiedColor().A > kZeroOpacityThreshold)
			{
				const FLinearColor TargetCol = ToLinear(TextTitleGold());
				if (!SlateColorMatchesLinear(CurSlateCol, TargetCol))
				{
					SnapshotOriginalIfNeeded(Txt, false);
					Txt->SetColorAndOpacity(FSlateColor(TargetCol));
				}
			}
		}
	});
}

void ThemeGlowingFactoryButtonSubWidget(UUserWidget* BtnWidget)
{
	if (!GSteampunkUIEnabled || !IsValid(BtnWidget) || !IsValid(BtnWidget->WidgetTree) || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	const FSlateBrush& NormalBrush = GThemeBrushes.LaunchRitualBtnNormal.IsValid()
		? GThemeBrushes.BrushLaunchRitualBtnNormal
		: GThemeBrushes.BrushBtnNormal;
	const FSlateBrush& GlowBrush = GThemeBrushes.LaunchRitualBtnGlow.IsValid()
		? GThemeBrushes.BrushLaunchRitualBtnGlow
		: GThemeBrushes.BrushBtnHover;

	BtnWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != BtnWidget)
		{
			return;
		}
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (IsImageEffectivelyHidden(Img) || IsMaterialBrush(Img->GetBrush()))
			{
				return;
			}
			const FString ChildName = Child->GetName();
			if (ChildName.Equals(TEXT("Idle"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("Disabled"), ESearchCase::IgnoreCase))
			{
				ApplyRoleBrushToImage(Img, NormalBrush, FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("Hovered"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("Clicked"), ESearchCase::IgnoreCase))
			{
				ApplyRoleBrushToImage(Img, GlowBrush, FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("IdleGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("HoveredGlow"), ESearchCase::IgnoreCase)
				|| ChildName.Equals(TEXT("ClickedGlow"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(LaunchAmberGlow(kGlowingButtonGlowAlpha));
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, TargetCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(TargetCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if (ChildName.Equals(TEXT("ButtonIcon"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(TextTitleGold());
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, TargetCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(TargetCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
			else if (ChildName.Contains(TEXT("FocusBorder"), ESearchCase::IgnoreCase))
			{
				const FLinearColor TargetCol = ToLinear(AccentGold(kBezelTintAlpha));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					SnapshotOriginalIfNeeded(Img, false);
					Img->SetColorAndOpacity(TargetCol);
				}
			}
		}
	});
}

void ThemeInputBoxSubWidget(UUserWidget* InputWidget)
{
	if (!GSteampunkUIEnabled || !IsValid(InputWidget) || !IsValid(InputWidget->WidgetTree) || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	InputWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != InputWidget)
		{
			return;
		}
		const FString ChildName = Child->GetName();
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (IsImageEffectivelyHidden(Img) || IsMaterialBrush(Img->GetBrush()))
			{
				return;
			}
			if (ChildName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase))
			{
				ApplyRoleBrushToImage(Img, GThemeBrushes.BrushInputField, FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("mBorder"), ESearchCase::IgnoreCase))
			{
				const FLinearColor BrassCol = ToLinear(AccentBrass(kDividerAlpha));
				FSlateBrush B = Img->GetBrush();
				if (!SlateColorMatchesLinear(B.TintColor, BrassCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Img, false);
					B.TintColor = FSlateColor(BrassCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
			}
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Child))
		{
			if (ChildName.Contains(TEXT("Hint"), ESearchCase::IgnoreCase))
			{
				const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
				if (Txt->GetRenderOpacity() > kZeroOpacityThreshold
					&& CurSlateCol.IsColorSpecified()
					&& CurSlateCol.GetSpecifiedColor().A > kZeroOpacityThreshold)
				{
					const FLinearColor TargetCol = ToLinear(TextMutedOnWood());
					if (!SlateColorMatchesLinear(CurSlateCol, TargetCol))
					{
						SnapshotOriginalIfNeeded(Txt, false);
						Txt->SetColorAndOpacity(FSlateColor(TargetCol));
					}
				}
			}
		}
	});
}

void ThemeInGameOptionsCheckboxSubWidget(UUserWidget* CheckWidget)
{
	if (!GSteampunkUIEnabled || !IsValid(CheckWidget) || !IsValid(CheckWidget->WidgetTree) || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	using namespace FantisFactoryUI::Tokens;
	CheckWidget->WidgetTree->ForEachWidget([&](UWidget* Child)
	{
		if (!IsValid(Child) || Child->GetTypedOuter<UUserWidget>() != CheckWidget)
		{
			return;
		}
		if (UImage* Img = Cast<UImage>(Child))
		{
			if (IsImageEffectivelyHidden(Img) || IsMaterialBrush(Img->GetBrush()))
			{
				return;
			}
			const FString ChildName = Child->GetName();
			if (ChildName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase))
			{
				ApplyRoleBrushToImage(Img, GThemeBrushes.BrushSlotCopperFelt, FLinearColor::White);
			}
			else if (ChildName.Equals(TEXT("mCheck"), ESearchCase::IgnoreCase))
			{
				const FLinearColor GoldCol = ToLinear(AccentGold());
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), GoldCol))
				{
					SnapshotOriginalIfNeeded(Img, false);
					Img->SetColorAndOpacity(GoldCol);
				}
			}
		}
	});
}

void ThemeWidgetTreeInternal(
	UWidgetTree* Tree,
	const FString& OuterClassName,
	TSet<UWidgetTree*>& VisitedTrees,
	const bool bAllowRefresh)
{
	const FTCHARToUTF8 OuterClassUtf8(*OuterClassName);
	if (FantisFactoryUI::ShouldThemeProjectAssemblyClass(std::string_view(OuterClassUtf8.Get(), OuterClassUtf8.Length())))
	{
		if (IsValid(Tree) && EnsureThemeBrushesLoaded())
		{
			PatchProjectAssemblyLaunchOrCreditsTree(Tree, OuterClassName, VisitedTrees, false);
		}
		return;
	}

	if (!IsValid(Tree) || VisitedTrees.Contains(Tree) || !GSteampunkUIEnabled || !EnsureThemeBrushesLoaded())
	{
		return;
	}
	VisitedTrees.Add(Tree);

	using namespace FantisFactoryUI::Tokens;
	const int32 SpirePhaseIdx = ResolveActiveSpirePhaseIndex(Tree);

	Tree->ForEachWidget([&](UWidget* Widget)
	{
		if (!IsValid(Widget))
		{
			return;
		}
		if (UUserWidget* NestedUserWidget = Cast<UUserWidget>(Widget))
		{
			// Strict exclusion boundary: NEVER recurse into SML, Mod Options, Pause/Main Menus,
			// HudItemTooltips, FantisFactory widgets, or third-party mod widgets mounted inside
			// BP_GameUI or vanilla windows.
			if (!IsEligibleForSteampunkTheme(NestedUserWidget))
			{
				return;
			}
			const FString NestedClass = NestedUserWidget->GetClass() ? NestedUserWidget->GetClass()->GetName() : FString();
			const bool bIsSlidingTabBtn = NestedClass.Contains(TEXT("Widget_SlidingTabs_Button"), ESearchCase::IgnoreCase);
			if (bIsSlidingTabBtn)
			{
				GActiveSlidingTabButtons.AddUnique(NestedUserWidget);
				GThemedWidgetInstances.Add(NestedUserWidget);
				SyncSlidingTabButtonStyle(NestedUserWidget);
				return;
			}
			// Dense-menu idempotency (Inventory / Codex / Build Menu / Shop): O(1) skip for
			// already-themed nested widgets so parent passes never re-walk child trees.
			if (!bAllowRefresh && GThemedWidgetInstances.Contains(NestedUserWidget))
			{
				return;
			}
			const uint8 NestedFlags = GetCachedWidgetClassFlags(NestedUserWidget->GetClass());
			if ((NestedFlags & kUIClass_SpireScreen) != 0)
			{
				GActiveSpireWidgets.AddUnique(NestedUserWidget);
			}
			GThemedWidgetInstances.Add(NestedUserWidget);
			if (NestedClass.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase))
			{
				ThemeLabelSubWidget(NestedUserWidget);
				return;
			}
			if (NestedClass.Contains(TEXT("Widget_GlowingFactoryButton"), ESearchCase::IgnoreCase))
			{
				ThemeGlowingFactoryButtonSubWidget(NestedUserWidget);
				return;
			}
			if (NestedClass.Contains(TEXT("Widget_InputBox"), ESearchCase::IgnoreCase))
			{
				ThemeInputBoxSubWidget(NestedUserWidget);
				return;
			}
			if (NestedClass.Contains(TEXT("BPW_OptionsCheckbox"), ESearchCase::IgnoreCase))
			{
				ThemeInGameOptionsCheckboxSubWidget(NestedUserWidget);
				return;
			}
			if (NestedClass.Contains(TEXT("Widget_PlayerInteraction"), ESearchCase::IgnoreCase))
			{
				ThemePlayerInteractionPromptSubWidget(NestedUserWidget);
				return;
			}
			ThemeWidgetTreeInternal(NestedUserWidget->WidgetTree, NestedClass, VisitedTrees, bAllowRefresh);
			return;
		}

		// Resolve TRUE owning UUserWidget class so children slotted inside NamedSlot hosts
		// (Widget_Window_DarkMode::WindowBody, Widget_SlidingTabs::mContent, Widget_Scrollbox)
		// are never misattributed to the wrapper container class!
		UUserWidget* RealOwner = Widget->GetTypedOuter<UUserWidget>();
		if (IsValid(RealOwner) && !IsEligibleForSteampunkTheme(RealOwner))
		{
			return;
		}
		const FString EffectiveOuterClass = (IsValid(RealOwner) && RealOwner->GetClass())
			? RealOwner->GetClass()->GetName()
			: OuterClassName;

		// O(1) leaf idempotency: skip already-snapshotted leaf widgets unless doing a
		// targeted pooled-widget / Native_Init refresh or Spire update.
		if (!bAllowRefresh && IsAlreadySnapshotted(Widget))
		{
			return;
		}

		if (PatchSpireWidget(Widget, EffectiveOuterClass, SpirePhaseIdx, false))
		{
			return;
		}

		const FString WidgetName = Widget->GetName();
		const FTCHARToUTF8 NameUtf8(*WidgetName);
		const std::string_view NameView(NameUtf8.Get(), NameUtf8.Length());
		const FTCHARToUTF8 OuterUtf8(*EffectiveOuterClass);
		const std::string_view OuterView(OuterUtf8.Get(), OuterUtf8.Length());

		if (UImage* Img = Cast<UImage>(Widget))
		{
			const FSlateBrush& CurBrush = Img->GetBrush();
			// Strict zero-opacity & dynamic/shader material guard BEFORE any early-return tinting
			// so hidden overlays (mLights, LED, mScreenOverlay, Silhouette) are never revealed and
			// animated/functional UI materials/MIDs are never tinted or overwritten.
			if (IsImageEffectivelyHidden(Img) || IsPreservedMaterialBrush(CurBrush))
			{
				return;
			}
			const UObject* ResObj = CurBrush.GetResourceObject();
			const FString ResName = IsValid(ResObj) ? ResObj->GetName() : FString();
			const FTCHARToUTF8 ResUtf8(*ResName);
			const std::string_view ResView(ResUtf8.Get(), ResUtf8.Length());

			// Soften blown-out header light bars (Crafting Bench, Dimensional Depot, MAM Hard Drive Scanner)
			// to a subtle warm candlelit sheen instead of harsh white/orange glare.
			if (WidgetName.Equals(TEXT("mLights"), ESearchCase::IgnoreCase)
				&& (EffectiveOuterClass.Contains(TEXT("ManualManufacturing"), ESearchCase::IgnoreCase)
					|| EffectiveOuterClass.Contains(TEXT("CentralStorage"), ESearchCase::IgnoreCase)
					|| EffectiveOuterClass.Contains(TEXT("HardDriveScanner"), ESearchCase::IgnoreCase)))
			{
				const FLinearColor TargetCol = ToLinear(AccentBrass(kLightBarTintAlpha));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					SnapshotOriginalIfNeeded(Widget, false);
					Img->SetColorAndOpacity(TargetCol);
				}
				return;
			}

			// Tone down Workshop LEDs, glass glare, and foreground metal bezels softly without replacing transparent brushes
			if (EffectiveOuterClass.Contains(TEXT("ManualManufacturing"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("SmallManufacturing"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("PowerStorage"), ESearchCase::IgnoreCase))
			{
				if (WidgetName.Contains(TEXT("LED"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mScreenOverlay"), ESearchCase::IgnoreCase))
				{
					const FLinearColor TargetCol = ToLinear(AccentEmber(kLedTintAlpha));
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Img->SetColorAndOpacity(TargetCol);
					}
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenFrame"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mMetalModule"), ESearchCase::IgnoreCase))
				{
					const FLinearColor TargetCol = ToLinear(AccentBrass(kBezelTintAlpha));
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Img->SetColorAndOpacity(TargetCol);
					}
					return;
				}
				if (WidgetName.Equals(TEXT("mScreenShade"), ESearchCase::IgnoreCase)
					|| WidgetName.Equals(TEXT("mShine"), ESearchCase::IgnoreCase))
				{
					const FLinearColor TargetCol = ToLinear(ChromeShadeTint());
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Img->SetColorAndOpacity(TargetCol);
					}
					return;
				}
				if (WidgetName.Equals(TEXT("mCraftAmountBG"), ESearchCase::IgnoreCase))
				{
					const FLinearColor TargetCol = ToLinear(FantisFactoryUI::Palette::kAgedOakHex, kAltContentBackingAlpha);
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Img->SetColorAndOpacity(TargetCol);
					}
					return;
				}
				if (WidgetName.Equals(TEXT("mHammerIcon"), ESearchCase::IgnoreCase))
				{
					const FLinearColor TargetCol = ToLinear(TextTitleGold());
					if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Img->SetColorAndOpacity(TargetCol);
					}
					return;
				}
			}

			// Pioneer equipment silhouette: preserve crisp art and tint subtly warm bronze/parchment
			if (EffectiveOuterClass.Contains(TEXT("PlayerEquipmentInventory"), ESearchCase::IgnoreCase)
				&& (WidgetName.Contains(TEXT("Silhouette"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Pioneer"), ESearchCase::IgnoreCase)
					|| ResName.Contains(TEXT("Silhouette"), ESearchCase::IgnoreCase)))
			{
				const FLinearColor TargetCol = ToLinear(TextMutedOnWood(kSilhouetteTintAlpha));
				if (!ColorsNearlyEqual(Img->GetColorAndOpacity(), TargetCol))
				{
					SnapshotOriginalIfNeeded(Widget, false);
					Img->SetColorAndOpacity(TargetCol);
				}
				return;
			}

			// Fix AWESOME Shop banner clipping: preserve aspect & draw type
			if (EffectiveOuterClass.Contains(TEXT("ResourceSinkShop_Banner"), ESearchCase::IgnoreCase))
			{
				if (CurBrush.DrawAs == ESlateBrushDrawType::Box)
				{
					SnapshotOriginalIfNeeded(Widget, false);
					FSlateBrush B = CurBrush;
					B.DrawAs = ESlateBrushDrawType::Image;
					Img->SetBrush(B);
				}
				return;
			}

			// Material guard already enforced at the top of the UImage branch (IsPreservedMaterialBrush).
			const auto Role = FantisFactoryUI::ClassifyImageRole(NameView, OuterView, ResView);
			if (Role == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				// Replace grey steel locked hatches / metal plates inside Overclock & AlienOverclocking
				if (EffectiveOuterClass.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Icon"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Crystal"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Shard"), ESearchCase::IgnoreCase)
					&& !WidgetName.Contains(TEXT("Somersloop"), ESearchCase::IgnoreCase))
				{
					if (WidgetName.Contains(TEXT("Locked"), ESearchCase::IgnoreCase)
						|| ResName.Contains(TEXT("OverclockPanelLocked"), ESearchCase::IgnoreCase))
					{
						ApplyRoleBrushToImage(Img, GThemeBrushes.BrushCoverBrassHatch);
					}
					else if (WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mBorder"), ESearchCase::IgnoreCase)
						|| ResName.Contains(TEXT("Overclock"), ESearchCase::IgnoreCase))
					{
						ApplyRoleBrushToImage(Img, GThemeBrushes.BrushAgedOak);
					}
				}
				// Only replace explicit back-layer background plates (never foreground overlays or unnamed Image_* widgets)
				if ((EffectiveOuterClass.Contains(TEXT("ProductionDisplay"), ESearchCase::IgnoreCase)
					|| EffectiveOuterClass.Contains(TEXT("Manufacturing"), ESearchCase::IgnoreCase))
					&& (WidgetName.Equals(TEXT("mBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mBackground"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mStandardBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mManufacturingBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mCraftButtonBG"), ESearchCase::IgnoreCase)
						|| WidgetName.Equals(TEXT("mFrameBG"), ESearchCase::IgnoreCase)))
				{
					const FSlateBrush& MfgBrush = WidgetName.Equals(TEXT("mFrameBG"), ESearchCase::IgnoreCase)
						? GThemeBrushes.BrushSidebarWalnut
						: GThemeBrushes.BrushAgedOak;
					ApplyRoleBrushToImage(Img, MfgBrush);
					if (FantisFactoryUI::IsDynamicChassisSwapImage(NameView, OuterView, ResView))
					{
						GActiveChassisBgImages.Add(Img, &MfgBrush);
					}
				}
				return;
			}
			if (Role == FantisFactoryUI::EFFUIWidgetRole::DividerBrass)
			{
				const FLinearColor TargetCol = ToLinear(AccentBrass(kDividerAlpha));
				FSlateBrush B = CurBrush;
				if (!SlateColorMatchesLinear(B.TintColor, TargetCol) || !ColorsNearlyEqual(Img->GetColorAndOpacity(), FLinearColor::White))
				{
					SnapshotOriginalIfNeeded(Widget, false);
					B.TintColor = FSlateColor(TargetCol);
					Img->SetBrush(B);
					Img->SetColorAndOpacity(FLinearColor::White);
				}
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				const bool bIsStaticChassis = IsValid(ResObj)
					&& ResObj->IsA<UMaterialInterface>()
					&& FantisFactoryUI::IsReplaceableStaticChassisMaterial(ResView);
				const FFFWidgetLayoutBoundsHint BoundsHint = ComputeWidgetLayoutBoundsHint(Img, CurBrush.ImageSize);
				if (FantisFactoryUI::ShouldBlockLargeCardBrushForLayout(
					Role,
					BoundsHint.EffectiveW,
					BoundsHint.EffectiveH,
					BoundsHint.bFillsFixedParentContainer,
					bIsStaticChassis,
					NameView,
					OuterView))
				{
					return;
				}
				if (!BoundsHint.bHasVerifiedLayoutBounds
					&& !bIsStaticChassis
					&& !BoundsHint.bFillsFixedParentContainer
					&& !FantisFactoryUI::IsFullContainerBackingWidget(NameView, OuterView)
					&& FantisFactoryUI::IsLargeCardPanelRole(Role))
				{
					if (Widget->IsVisible() && IsValid(RealOwner) && !GPostLayoutRetriedWidgets.Contains(RealOwner))
					{
						GPendingPostLayoutWidgets.AddUnique(RealOwner);
					}
					return;
				}
				FLinearColor TargetTint = FLinearColor::White;
				if (EffectiveOuterClass.Contains(TEXT("AlternateContentBackground"), ESearchCase::IgnoreCase))
				{
					TargetTint.A = kAltContentBackingAlpha;
				}
				else if (EffectiveOuterClass.Contains(TEXT("ContentBackground"), ESearchCase::IgnoreCase))
				{
					TargetTint.A = kContentBackingAlpha;
				}
				ApplyRoleBrushToImage(Img, *Brush, TargetTint);
				if (FantisFactoryUI::IsDynamicChassisSwapImage(NameView, OuterView, ResView))
				{
					GActiveChassisBgImages.Add(Img, Brush);
				}
			}
		}
		else if (UBorder* Border = Cast<UBorder>(Widget))
		{
			const FLinearColor CurCol = Border->GetBrushColor();
			// Never replace transparent or hidden layout wrapper borders with opaque wood boxes!
			if (Border->GetRenderOpacity() <= kZeroOpacityThreshold
				|| Border->Background.DrawAs == ESlateBrushDrawType::NoDrawType
				|| CurCol.A < kZeroOpacityThreshold)
			{
				return;
			}

			// Preserve any UBorder driven by a UI material / MID (e.g. RadialMenu highlight or custom shader frames)
			if (IsMaterialBrush(Border->Background))
			{
				return;
			}

			// Inventory slot stack count badge: keep crisp rounded pill geometry, softly shift
			// FICSIT orange badge fill to warm burnished bronze so stacks harmonize on dark slots.
			if (EffectiveOuterClass.Contains(TEXT("InventorySlot"), ESearchCase::IgnoreCase)
				&& WidgetName.Equals(TEXT("mAmountBackground"), ESearchCase::IgnoreCase))
			{
				if (CurCol.R > 0.55f && CurCol.G > 0.14f && CurCol.G < 0.52f && CurCol.B < 0.16f)
				{
					const FLinearColor BronzeCol = ToLinear(AccentBronzeBadge(CurCol.A));
					if (!ColorsNearlyEqual(CurCol, BronzeCol))
					{
						SnapshotOriginalIfNeeded(Widget, false);
						Border->SetBrushColor(BronzeCol);
					}
				}
				return;
			}

			// Pioneer equipment outer frame needs generous padding so all 5 slots sit inside brass trim
			if (EffectiveOuterClass.Contains(TEXT("PlayerEquipmentInventory"), ESearchCase::IgnoreCase))
			{
				if (WidgetName.Contains(TEXT("Content"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase))
				{
					const FMargin TargetPad = ToMargin(kEquipmentFramePadding);
					const FSlateBrush TargetBrush = MakeSizePreservingBrush(GThemeBrushes.BrushAgedOak, Border->Background);
					if (!(Border->Background == TargetBrush)
						|| !ColorsNearlyEqual(CurCol, FLinearColor::White)
						|| Border->GetPadding() != TargetPad)
					{
						if (FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, false))
						{
							Snap->bModifiedPadding = true;
						}
						Border->SetBrush(TargetBrush);
						Border->SetBrushColor(FLinearColor::White);
						Border->SetPadding(TargetPad);
					}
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
			const FFFWidgetLayoutBoundsHint BorderBoundsHint = ComputeWidgetLayoutBoundsHint(Border, Border->Background.ImageSize);
			// Pure-black or pure-white solid backing in Shop/Production/Workshop -> warm walnut/oak
			if ((EffectiveOuterClass.Contains(TEXT("ResourceSinkShop"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("ProductionDisplay"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("Manufacturing"), ESearchCase::IgnoreCase))
				&& (!IsValid(ResObj) || WidgetName.Contains(TEXT("BG"), ESearchCase::IgnoreCase) || WidgetName.Contains(TEXT("Background"), ESearchCase::IgnoreCase))
				&& (CurCol.R < 0.05f || (CurCol.R > 0.85f && CurCol.G > 0.85f && CurCol.B > 0.85f)))
			{
				if (FantisFactoryUI::ShouldBlockLargeCardBrushForLayout(
					FantisFactoryUI::EFFUIWidgetRole::PanelAgedOak,
					BorderBoundsHint.EffectiveW,
					BorderBoundsHint.EffectiveH,
					BorderBoundsHint.bFillsFixedParentContainer,
					false,
					NameView,
					OuterView))
				{
					return;
				}
				if (!BorderBoundsHint.bHasVerifiedLayoutBounds
					&& !BorderBoundsHint.bFillsFixedParentContainer
					&& !FantisFactoryUI::IsFullContainerBackingWidget(NameView, OuterView))
				{
					if (Widget->IsVisible() && IsValid(RealOwner) && !GPostLayoutRetriedWidgets.Contains(RealOwner))
					{
						GPendingPostLayoutWidgets.AddUnique(RealOwner);
					}
					return;
				}
				ApplyRoleBrushToBorder(Border, GThemeBrushes.BrushAgedOak, FLinearColor::White);
				return;
			}
			if (const FSlateBrush* Brush = SelectBrushForRole(Role))
			{
				if (FantisFactoryUI::ShouldBlockLargeCardBrushForLayout(
					Role,
					BorderBoundsHint.EffectiveW,
					BorderBoundsHint.EffectiveH,
					BorderBoundsHint.bFillsFixedParentContainer,
					false,
					NameView,
					OuterView))
				{
					return;
				}
				if (!BorderBoundsHint.bHasVerifiedLayoutBounds
					&& !BorderBoundsHint.bFillsFixedParentContainer
					&& !FantisFactoryUI::IsFullContainerBackingWidget(NameView, OuterView)
					&& FantisFactoryUI::IsLargeCardPanelRole(Role))
				{
					if (Widget->IsVisible() && IsValid(RealOwner) && !GPostLayoutRetriedWidgets.Contains(RealOwner))
					{
						GPendingPostLayoutWidgets.AddUnique(RealOwner);
					}
					return;
				}
				ApplyRoleBrushToBorder(Border, *Brush, FLinearColor::White);
			}
			else if (bIsVanillaChromeTint)
			{
				if (FantisFactoryUI::ShouldBlockLargeCardBrushForLayout(
					FantisFactoryUI::EFFUIWidgetRole::PanelMahogany,
					BorderBoundsHint.EffectiveW,
					BorderBoundsHint.EffectiveH,
					BorderBoundsHint.bFillsFixedParentContainer,
					false,
					NameView,
					OuterView))
				{
					return;
				}
				if (!BorderBoundsHint.bHasVerifiedLayoutBounds
					&& !BorderBoundsHint.bFillsFixedParentContainer
					&& !FantisFactoryUI::IsFullContainerBackingWidget(NameView, OuterView))
				{
					if (Widget->IsVisible() && IsValid(RealOwner) && !GPostLayoutRetriedWidgets.Contains(RealOwner))
					{
						GPendingPostLayoutWidgets.AddUnique(RealOwner);
					}
					return;
				}
				ApplyRoleBrushToBorder(Border, GThemeBrushes.BrushMahogany, FLinearColor::White);
			}
		}
		else if (UButton* Btn = Cast<UButton>(Widget))
		{
			// Respect widget-level Preserve rules (e.g. Widget_RadialMenuButton_C, compass markers).
			if (FantisFactoryUI::ClassifyWidgetRole(NameView, OuterView, "") == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				return;
			}
			FButtonStyle Style = Btn->GetStyle();
			// Never overwrite buttons driven by dynamic UI materials or icon/artwork brushes.
			if (IsPreservedResourceBrush(Style.Normal, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.Hovered, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.Pressed, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.Disabled, NameView, OuterView))
			{
				return;
			}
			// CRITICAL: Preserve transparent overlay hitbox buttons (Shop cards, Shop tabs, HUB tier/milestone hitboxes)
			// so child icons, item names, prices, and category labels are NEVER occluded!
			const bool bIsTransparentNormal = IsTransparentOrInvisibleBrush(Style.Normal);
			if (bIsTransparentNormal || FantisFactoryUI::IsOverlayHitboxButtonName(NameView, OuterView))
			{
				FSlateBrush TransparentBrush;
				TransparentBrush.DrawAs = ESlateBrushDrawType::NoDrawType;
				TransparentBrush.ImageSize = Style.Normal.ImageSize;
				const FSlateBrush& HoverSizeRef = (Style.Hovered.DrawAs != ESlateBrushDrawType::NoDrawType)
					? Style.Hovered
					: Style.Normal;
				FSlateBrush HoverHighlight = MakeSizePreservingBrush(GThemeBrushes.BrushSelectionBrassGlow, HoverSizeRef);
				HoverHighlight.TintColor = FSlateColor(FLinearColor(1.0f, 1.0f, 1.0f, kOverlayHoverAlpha));
				if (!(Style.Normal == TransparentBrush) || !(Style.Hovered == HoverHighlight) || !(Style.Pressed == HoverHighlight))
				{
					SnapshotOriginalIfNeeded(Widget, false);
					Style.SetNormal(TransparentBrush);
					Style.SetHovered(HoverHighlight);
					Style.SetPressed(HoverHighlight);
					Style.SetDisabled(TransparentBrush);
					Btn->SetStyle(Style);
				}
				return;
			}
			const bool bIsCategoryHeader = EffectiveOuterClass.Contains(TEXT("CraftBench_Category"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("SubCategoryButton"), ESearchCase::IgnoreCase);
			const bool bIsTab = WidgetName.Contains(TEXT("Tab"), ESearchCase::IgnoreCase)
				|| EffectiveOuterClass.Contains(TEXT("SlidingTabs"), ESearchCase::IgnoreCase);
			const FSlateBrush& TargetNormal = bIsCategoryHeader
				? GThemeBrushes.BrushSubHeaderBar
				: (bIsTab ? GThemeBrushes.BrushTabInactive : GThemeBrushes.BrushBtnNormal);
			const FSlateBrush& TargetHovered = (bIsCategoryHeader || bIsTab)
				? GThemeBrushes.BrushTabActive
				: GThemeBrushes.BrushBtnHover;
			const FSlateBrush& TargetPressed = (bIsCategoryHeader || bIsTab)
				? GThemeBrushes.BrushTabActive
				: GThemeBrushes.BrushBtnPressed;
			const FSlateBrush NewNormal = MakeSizePreservingBrush(TargetNormal, Style.Normal);
			const FSlateBrush NewHovered = MakeSizePreservingBrush(TargetHovered, Style.Hovered);
			const FSlateBrush NewPressed = MakeSizePreservingBrush(TargetPressed, Style.Pressed);
			const FSlateBrush NewDisabled = MakeSizePreservingBrush(GThemeBrushes.BrushSidebarWalnut, Style.Disabled);
			const bool bNeedStyle = !(Style.Normal == NewNormal)
				|| !(Style.Hovered == NewHovered)
				|| !(Style.Pressed == NewPressed)
				|| !(Style.Disabled == NewDisabled);
			const bool bNeedBg = !ColorsNearlyEqual(Btn->GetBackgroundColor(), FLinearColor::White);
			if (bNeedStyle || bNeedBg)
			{
				FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, false);
				if (bNeedStyle)
				{
					Style.SetNormal(NewNormal);
					Style.SetHovered(NewHovered);
					Style.SetPressed(NewPressed);
					Style.SetDisabled(NewDisabled);
					Btn->SetStyle(Style);
				}
				if (bNeedBg)
				{
					if (Snap)
					{
						Snap->bModifiedButtonBgColor = true;
					}
					Btn->SetBackgroundColor(FLinearColor::White);
				}
			}
		}
		else if (UEditableTextBox* EditBox = Cast<UEditableTextBox>(Widget))
		{
			const FEditableTextBoxStyle& CurStyle = EditBox->WidgetStyle;
			if (IsMaterialBrush(CurStyle.BackgroundImageNormal)
				|| IsMaterialBrush(CurStyle.BackgroundImageHovered)
				|| IsMaterialBrush(CurStyle.BackgroundImageFocused)
				|| IsMaterialBrush(CurStyle.BackgroundImageReadOnly))
			{
				return;
			}
			const FSlateBrush NewNormal = MakeSizePreservingBrush(GThemeBrushes.BrushInputField, CurStyle.BackgroundImageNormal);
			const FSlateBrush NewHovered = MakeSizePreservingBrush(GThemeBrushes.BrushBtnHover, CurStyle.BackgroundImageHovered);
			const FSlateBrush NewFocused = MakeSizePreservingBrush(GThemeBrushes.BrushTabActive, CurStyle.BackgroundImageFocused);
			const FSlateBrush NewReadOnly = MakeSizePreservingBrush(GThemeBrushes.BrushSidebarWalnut, CurStyle.BackgroundImageReadOnly);
			const FLinearColor TargetFg = ToLinear(TextBodyOnWood());
			if (!(CurStyle.BackgroundImageNormal == NewNormal)
				|| !(CurStyle.BackgroundImageHovered == NewHovered)
				|| !(CurStyle.BackgroundImageFocused == NewFocused)
				|| !(CurStyle.BackgroundImageReadOnly == NewReadOnly)
				|| !SlateColorMatchesLinear(CurStyle.ForegroundColor, TargetFg))
			{
				SnapshotOriginalIfNeeded(Widget, false);
				FEditableTextBoxStyle Style = CurStyle;
				Style.SetBackgroundImageNormal(NewNormal);
				Style.SetBackgroundImageHovered(NewHovered);
				Style.SetBackgroundImageFocused(NewFocused);
				Style.SetBackgroundImageReadOnly(NewReadOnly);
				Style.SetForegroundColor(FSlateColor(TargetFg));
				EditBox->WidgetStyle = Style;
				EditBox->SynchronizeProperties();
			}
		}
		else if (UEditableText* EditTxt = Cast<UEditableText>(Widget))
		{
			const FLinearColor TargetFg = ToLinear(TextBodyOnWood());
			if (!SlateColorMatchesLinear(EditTxt->WidgetStyle.ColorAndOpacity, TargetFg))
			{
				SnapshotOriginalIfNeeded(Widget, false);
				FEditableTextStyle Style = EditTxt->WidgetStyle;
				Style.SetColorAndOpacity(FSlateColor(TargetFg));
				EditTxt->SetWidgetStyle(Style);
			}
		}
		else if (UCheckBox* Check = Cast<UCheckBox>(Widget))
		{
			FCheckBoxStyle Style = Check->GetWidgetStyle();
			if (IsPreservedResourceBrush(Style.UncheckedImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.UncheckedHoveredImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.UncheckedPressedImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.CheckedImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.CheckedHoveredImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.CheckedPressedImage, NameView, OuterView)
				|| IsPreservedResourceBrush(Style.UndeterminedImage, NameView, OuterView))
			{
				return;
			}
			const FSlateBrush NewUnchecked = MakeSizePreservingBrush(GThemeBrushes.BrushSlotCopperFelt, Style.UncheckedImage);
			const FSlateBrush NewUncheckedHovered = MakeSizePreservingBrush(GThemeBrushes.BrushBtnHover, Style.UncheckedHoveredImage);
			const FSlateBrush NewUncheckedPressed = MakeSizePreservingBrush(GThemeBrushes.BrushBtnPressed, Style.UncheckedPressedImage);
			const FSlateBrush NewChecked = MakeSizePreservingBrush(GThemeBrushes.BrushSelectionBrassGlow, Style.CheckedImage);
			const FSlateBrush NewCheckedHovered = MakeSizePreservingBrush(GThemeBrushes.BrushTabActive, Style.CheckedHoveredImage);
			const FSlateBrush NewCheckedPressed = MakeSizePreservingBrush(GThemeBrushes.BrushBtnPressed, Style.CheckedPressedImage);
			if (!(Style.UncheckedImage == NewUnchecked)
				|| !(Style.CheckedImage == NewChecked))
			{
				SnapshotOriginalIfNeeded(Widget, false);
				Style.SetUncheckedImage(NewUnchecked);
				Style.SetUncheckedHoveredImage(NewUncheckedHovered);
				Style.SetUncheckedPressedImage(NewUncheckedPressed);
				Style.SetCheckedImage(NewChecked);
				Style.SetCheckedHoveredImage(NewCheckedHovered);
				Style.SetCheckedPressedImage(NewCheckedPressed);
				Check->SetWidgetStyle(Style);
			}
		}
		else if (UScrollBox* Scroll = Cast<UScrollBox>(Widget))
		{
			FScrollBarStyle BarStyle = Scroll->GetWidgetBarStyle();
			// Preserve hidden scrollbars and material-driven scrollbars.
			if (IsTransparentOrInvisibleBrush(BarStyle.NormalThumbImage)
				|| IsMaterialBrush(BarStyle.NormalThumbImage)
				|| IsMaterialBrush(BarStyle.HoveredThumbImage)
				|| IsMaterialBrush(BarStyle.DraggedThumbImage)
				|| IsMaterialBrush(BarStyle.VerticalBackgroundImage)
				|| IsMaterialBrush(BarStyle.HorizontalBackgroundImage))
			{
				return;
			}
			const FSlateBrush NewNormalThumb = MakeSizePreservingBrush(GThemeBrushes.BrushTabActive, BarStyle.NormalThumbImage);
			if (!(BarStyle.NormalThumbImage == NewNormalThumb))
			{
				SnapshotOriginalIfNeeded(Widget, false);
				BarStyle.SetNormalThumbImage(NewNormalThumb);
				BarStyle.SetHoveredThumbImage(MakeSizePreservingBrush(GThemeBrushes.BrushBtnHover, BarStyle.HoveredThumbImage));
				BarStyle.SetDraggedThumbImage(MakeSizePreservingBrush(GThemeBrushes.BrushSelectionBrassGlow, BarStyle.DraggedThumbImage));
				if (!IsTransparentOrInvisibleBrush(BarStyle.VerticalBackgroundImage))
				{
					BarStyle.SetVerticalBackgroundImage(MakeSizePreservingBrush(GThemeBrushes.BrushInputField, BarStyle.VerticalBackgroundImage));
				}
				if (!IsTransparentOrInvisibleBrush(BarStyle.HorizontalBackgroundImage))
				{
					BarStyle.SetHorizontalBackgroundImage(MakeSizePreservingBrush(GThemeBrushes.BrushInputField, BarStyle.HorizontalBackgroundImage));
				}
				Scroll->SetWidgetBarStyle(BarStyle);
			}
		}
		else if (UProgressBar* Bar = Cast<UProgressBar>(Widget))
		{
			FProgressBarStyle Style = Bar->GetWidgetStyle();
			// Preserve material/shader-driven progress bars (animated lerping/radiation/fluid bars).
			if (IsMaterialBrush(Style.BackgroundImage) || IsMaterialBrush(Style.FillImage))
			{
				return;
			}
			const auto Role = FantisFactoryUI::ClassifyWidgetRole(NameView, OuterView, "");
			if (Role == FantisFactoryUI::EFFUIWidgetRole::Preserve)
			{
				return;
			}
			const FSlateBrush& TargetFill = (Role == FantisFactoryUI::EFFUIWidgetRole::ProgressHealthElixir)
				? GThemeBrushes.BrushTubeFillCrimson
				: ((Role == FantisFactoryUI::EFFUIWidgetRole::ProgressEmber)
					? GThemeBrushes.BrushTubeFillEmber
					: GThemeBrushes.BrushTubeFillAether);

			const bool bHasBg = !IsTransparentOrInvisibleBrush(Style.BackgroundImage);
			const bool bHasFill = !IsTransparentOrInvisibleBrush(Style.FillImage);
			if (!bHasBg && !bHasFill)
			{
				return;
			}

			const FSlateBrush& TargetBg = EffectiveOuterClass.Contains(TEXT("SmallManufacturing"), ESearchCase::IgnoreCase)
				? GThemeBrushes.BrushSidebarWalnut
				: GThemeBrushes.BrushTubeFrame;
			const FSlateBrush NewBg = MakeSizePreservingBrush(TargetBg, Style.BackgroundImage);
			const FSlateBrush NewFill = MakeSizePreservingBrush(TargetFill, Style.FillImage);
			const FLinearColor CurFillTint = Bar->GetFillColorAndOpacity();
			// Preserve chromatic semantic fill tints (e.g., fluids, radiation, overclock purple, warning red);
			// only normalize neutral grey/white/FICSIT-orange fills to White so the glass-tube fill texture reads cleanly.
			const bool bResetFillTintToWhite = FantisFactoryUI::IsNeutralGreyOrHarshOrangeOrWhite(
				CurFillTint.R, CurFillTint.G, CurFillTint.B, CurFillTint.A);
			const bool bNeedBgUpdate = bHasBg && !(Style.BackgroundImage == NewBg);
			const bool bNeedFillUpdate = bHasFill && !(Style.FillImage == NewFill);
			const bool bNeedTintUpdate = bResetFillTintToWhite && !ColorsNearlyEqual(CurFillTint, FLinearColor::White);
			if (bNeedBgUpdate || bNeedFillUpdate || bNeedTintUpdate)
			{
				SnapshotOriginalIfNeeded(Widget, false);
				if (bNeedBgUpdate)
				{
					Style.SetBackgroundImage(NewBg);
				}
				if (bNeedFillUpdate)
				{
					Style.SetFillImage(NewFill);
				}
				if (bNeedBgUpdate || bNeedFillUpdate)
				{
					Bar->SetWidgetStyle(Style);
				}
				if (bNeedTintUpdate)
				{
					Bar->SetFillColorAndOpacity(FLinearColor::White);
				}
			}
		}
		else if (USlider* Slider = Cast<USlider>(Widget))
		{
			FSliderStyle Style = Slider->GetWidgetStyle();
			if (IsMaterialBrush(Style.NormalBarImage)
				|| IsMaterialBrush(Style.HoveredBarImage)
				|| IsMaterialBrush(Style.DisabledBarImage)
				|| IsMaterialBrush(Style.NormalThumbImage)
				|| IsMaterialBrush(Style.HoveredThumbImage)
				|| IsMaterialBrush(Style.DisabledThumbImage))
			{
				return;
			}
			const bool bHasBar = !IsTransparentOrInvisibleBrush(Style.NormalBarImage);
			const bool bHasThumb = !IsTransparentOrInvisibleBrush(Style.NormalThumbImage);
			// Preserve invisible overlay hitbox sliders (both bar and thumb transparent).
			if (!bHasBar && !bHasThumb)
			{
				return;
			}
			const FSlateBrush NewNormalBar = MakeSizePreservingBrush(GThemeBrushes.BrushSliderTrack, Style.NormalBarImage);
			const FSlateBrush NewHoveredBar = MakeSizePreservingBrush(GThemeBrushes.BrushSliderTrack, Style.HoveredBarImage);
			const FSlateBrush NewNormalThumb = MakeSizePreservingBrush(GThemeBrushes.BrushSliderLever, Style.NormalThumbImage);
			const FSlateBrush NewHoveredThumb = MakeSizePreservingBrush(GThemeBrushes.BrushSliderLever, Style.HoveredThumbImage);
			const bool bNeedBar = bHasBar && (!(Style.NormalBarImage == NewNormalBar) || !(Style.HoveredBarImage == NewHoveredBar));
			const bool bNeedThumb = bHasThumb && (!(Style.NormalThumbImage == NewNormalThumb) || !(Style.HoveredThumbImage == NewHoveredThumb));
			if (bNeedBar || bNeedThumb)
			{
				SnapshotOriginalIfNeeded(Widget, false);
				if (bNeedBar)
				{
					Style.SetNormalBarImage(NewNormalBar);
					Style.SetHoveredBarImage(NewHoveredBar);
				}
				if (bNeedThumb)
				{
					Style.SetNormalThumbImage(NewNormalThumb);
					Style.SetHoveredThumbImage(NewHoveredThumb);
				}
				Slider->SetWidgetStyle(Style);
			}
		}
		else if (UTextBlock* Txt = Cast<UTextBlock>(Widget))
		{
			// NOTE: Text rewriting is NEVER performed in the opt-in Steampunk visual pass
			// (handled strictly by Always-On title allowlist + SetText hooks) so tooltips,
			// Codex body prose, `(Vanilla: ...)` annotations, chat, signs, and To-Do notes are never clobbered.

			// Strict zero-opacity & inherited-color guards: NEVER reveal hidden text or break inherited button states.
			const float CurOpacity = Txt->GetRenderOpacity();
			if (CurOpacity <= kZeroOpacityThreshold)
			{
				return;
			}
			const FSlateColor CurSlateCol = Txt->GetColorAndOpacity();
			if (!CurSlateCol.IsColorSpecified())
			{
				return;
			}
			const FLinearColor CurColor = CurSlateCol.GetSpecifiedColor();
			if (CurColor.A <= kZeroOpacityThreshold)
			{
				return;
			}

			const auto Role = FantisFactoryUI::ClassifyWidgetRole(NameView, OuterView, "");
			if (Role == FantisFactoryUI::EFFUIWidgetRole::ParchmentInset
				|| Role == FantisFactoryUI::EFFUIWidgetRole::BannerWarningParchment)
			{
				const FLinearColor TargetCol = ToLinear(TextBodyOnParchment(CurColor.A));
				if (!ColorsNearlyEqual(CurColor, TargetCol))
				{
					SnapshotOriginalIfNeeded(Widget, false);
					Txt->SetColorAndOpacity(FSlateColor(TargetCol));
				}
			}
			else if (Role == FantisFactoryUI::EFFUIWidgetRole::HeaderBrassPlaque
				|| Role == FantisFactoryUI::EFFUIWidgetRole::SubHeaderBrassBar)
			{
				const FLinearColor TargetCol = ToLinear(
					(Role == FantisFactoryUI::EFFUIWidgetRole::HeaderBrassPlaque)
						? TextTitleGold(CurColor.A)
						: TextSubHeaderGold(CurColor.A));
				const bool bNeedCol = !ColorsNearlyEqual(CurColor, TargetCol);
				const bool bNeedOverflow = Txt->GetTextOverflowPolicy() != ETextOverflowPolicy::Ellipsis;
				if (bNeedCol || bNeedOverflow)
				{
					SnapshotOriginalIfNeeded(Widget, false);
					if (bNeedCol)
					{
						Txt->SetColorAndOpacity(FSlateColor(TargetCol));
					}
					if (bNeedOverflow)
					{
						Txt->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
					}
				}
			}
			else
			{
				const bool bIsDimmedVisible = (CurOpacity > kZeroOpacityThreshold && CurOpacity < 0.85f);
				const bool bIsLockedHint = WidgetName.Contains(TEXT("Locked"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Disabled"), ESearchCase::IgnoreCase)
					|| WidgetName.Contains(TEXT("Hint"), ESearchCase::IgnoreCase)
					|| bIsDimmedVisible
					|| !Txt->GetIsEnabled();
				const FantisFactoryUI::FLinearRGBA SafeCol = FantisFactoryUI::EnforceLegibleTextColorOnWood(
					CurColor.R, CurColor.G, CurColor.B, CurColor.A, bIsLockedHint);
				const FLinearColor TargetCol = ToLinear(SafeCol);
				const bool bNeedCol = !ColorsNearlyEqual(CurColor, TargetCol);
				const bool bNeedOpacityLift = bIsDimmedVisible && !FMath::IsNearlyEqual(CurOpacity, kDimmedTextLiftOpacity, 1e-2f);
				if (bNeedCol || bNeedOpacityLift)
				{
					FFFOriginalWidgetSnapshot* Snap = SnapshotOriginalIfNeeded(Widget, false);
					if (bNeedCol)
					{
						Txt->SetColorAndOpacity(FSlateColor(TargetCol));
					}
					if (bNeedOpacityLift)
					{
						if (Snap)
						{
							Snap->bModifiedRenderOpacity = true;
						}
						Txt->SetRenderOpacity(kDimmedTextLiftOpacity);
					}
				}
			}
		}
	});
}

void ThemeWidgetTree(UWidgetTree* Tree, const FString& OuterClassName, const bool bAllowRefresh = false)
{
	TSet<UWidgetTree*> VisitedTrees;
	ThemeWidgetTreeInternal(Tree, OuterClassName, VisitedTrees, bAllowRefresh);
}

bool ThemeWidgetInstanceIfEligible(
	UUserWidget* Inst,
	const bool bAllowRefresh = false,
	const bool bRequireParentOrViewport = false,
	const bool bAllowDetachedPooled = false)
{
	if (!GSteampunkUIEnabled
		|| GDeferredToggleTickerHandle.IsValid()
		|| !IsValid(Inst)
		|| IsArchetypeOrTemplateWidget(Inst))
	{
		return false;
	}
	if (!bAllowDetachedPooled && !IsLiveMountedWidget(Inst))
	{
		return false;
	}
	if (bRequireParentOrViewport && !Inst->IsInViewport() && Inst->GetParent() == nullptr)
	{
		return false;
	}
	if (!IsEligibleForSteampunkTheme(Inst))
	{
		return false;
	}
	if (!bAllowRefresh && GThemedWidgetInstances.Contains(Inst))
	{
		return false;
	}
	if (!EnsureThemeBrushesLoaded() || !IsValid(Inst->WidgetTree))
	{
		return false;
	}
	const uint8 Flags = GetCachedWidgetClassFlags(Inst->GetClass());
	if ((Flags & kUIClass_SpireScreen) != 0)
	{
		GActiveSpireWidgets.AddUnique(Inst);
	}
	GThemedWidgetInstances.Add(Inst);
	const FString ClassName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
	if (ClassName.Contains(TEXT("Widget_SlidingTabs_Button"), ESearchCase::IgnoreCase))
	{
		GActiveSlidingTabButtons.AddUnique(Inst);
		SyncSlidingTabButtonStyle(Inst);
		return true;
	}
	if (ClassName.Contains(TEXT("Widget_Label"), ESearchCase::IgnoreCase))
	{
		ThemeLabelSubWidget(Inst);
		return true;
	}
	if (ClassName.Contains(TEXT("Widget_GlowingFactoryButton"), ESearchCase::IgnoreCase))
	{
		ThemeGlowingFactoryButtonSubWidget(Inst);
		return true;
	}
	if (ClassName.Contains(TEXT("Widget_InputBox"), ESearchCase::IgnoreCase))
	{
		ThemeInputBoxSubWidget(Inst);
		return true;
	}
	if (ClassName.Contains(TEXT("BPW_OptionsCheckbox"), ESearchCase::IgnoreCase))
	{
		ThemeInGameOptionsCheckboxSubWidget(Inst);
		return true;
	}
	if (ClassName.Contains(TEXT("Widget_PlayerInteraction"), ESearchCase::IgnoreCase))
	{
		ThemePlayerInteractionPromptSubWidget(Inst);
		return true;
	}
	ThemeWidgetTree(Inst->WidgetTree, ClassName, bAllowRefresh);
	return true;
}

static const TCHAR* kAlwaysOnTitleWidgetPaths[] = {
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM.BPW_MAM_C"),
	TEXT("/Game/FactoryGame/Buildable/-Shared/WorkBench/BPW_MAM_HardDriveScanner.BPW_MAM_HardDriveScanner_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Hub.BPW_Hub_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Widget_TradingPost.Widget_TradingPost_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/UI/BPW_Toilet.BPW_Toilet_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceElevator.BPW_SpaceElevator_C"),
	TEXT("/Game/FactoryGame/Buildable/Factory/SpaceElevator/UI/BPW_SpaceEleavtorPhaseScreen.BPW_SpaceEleavtorPhaseScreen_C"),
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
					NormalizeFantasyTitlesInWidgetTree(Tree, nullptr, VisitedTrees);
					++TitleArchetypes;
				}
			}
		}
	}

	int32 TitleLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (!IsLiveMountedWidget(Inst) || !IsSafeForAlwaysOnTitleNormalization(Inst))
		{
			continue;
		}
		const uint8 Flags = GetCachedWidgetClassFlags(Inst->GetClass());
		if ((Flags & (kUIClass_AlwaysNormalizeTitles | kUIClass_WindowChromeOnlyTitles)) == 0)
		{
			continue;
		}
		NormalizeWindowAndLabelProperties(Inst);
		if (IsValid(Inst->WidgetTree))
		{
			TSet<UWidgetTree*> VisitedTrees;
			NormalizeFantasyTitlesInWidgetTree(Inst->WidgetTree, Inst, VisitedTrees);
		}
		if ((Flags & kUIClass_AlwaysPerFrameHud) != 0)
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
		const uint8 Flags = GetCachedWidgetClassFlags(Inst->GetClass());
		if ((Flags & kUIClass_ProjectAssembly) == 0)
		{
			continue;
		}
		const FString ClsName = Inst->GetClass() ? Inst->GetClass()->GetName() : FString();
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

	// Unconditional Always-On fallback HUD/hover/vehicle text normalizer at 4 Hz
	// (live UTextBlock::SetText / URichTextBlock::SetText hooks already rewrite dynamic text on the exact frame).
	static float AlwaysOnHudAccum = 0.0f;
	AlwaysOnHudAccum += DeltaTime;
	if (AlwaysOnHudAccum >= 0.25f)
	{
		AlwaysOnHudAccum = 0.0f;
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
						NormalizeFantasyTitlesInWidgetTree(HudW->WidgetTree, HudW, VisitedHudTrees);
					}
				}
			}
			else
			{
				GActiveAlwaysOnHudWidgets.RemoveAtSwap(i);
			}
		}
	}

	const bool bCanThemeSteampunk = GSteampunkUIEnabled && !GDeferredToggleTickerHandle.IsValid();

	static float LiveWidgetSweepAccum = 0.0f;
	LiveWidgetSweepAccum += DeltaTime;
	if (LiveWidgetSweepAccum >= 1.50f)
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

			if ((Flags & (kUIClass_AlwaysNormalizeTitles | kUIClass_WindowChromeOnlyTitles)) != 0
				&& !GTitleNormalizedWidgets.Contains(Inst)
				&& IsSafeForAlwaysOnTitleNormalization(Inst))
			{
				NormalizeWindowAndLabelProperties(Inst);
				if (IsValid(Inst->WidgetTree))
				{
					TSet<UWidgetTree*> VisitedTitleTrees;
					NormalizeFantasyTitlesInWidgetTree(Inst->WidgetTree, Inst, VisitedTitleTrees);
				}
				GTitleNormalizedWidgets.Add(Inst);
				if ((Flags & kUIClass_AlwaysPerFrameHud) != 0)
				{
					GActiveAlwaysOnHudWidgets.AddUnique(Inst);
				}
			}

			if (bCanThemeSteampunk
				&& (Flags & kUIClass_VanillaSteampunkEligible) != 0
				&& !GThemedWidgetInstances.Contains(Inst))
			{
				ThemeWidgetInstanceIfEligible(Inst, /*bAllowRefresh=*/false, /*bRequireParentOrViewport=*/false);
			}
		}
	}

	if (!bCanThemeSteampunk)
	{
		return true;
	}

	// Drain pooled widgets queued from UFGGameUI::RequestWidget once attached to their real
	// UMG/Slate parent so ancestor exclusions (HudItemTooltips / compact HUD / Pause Menu) are accurate.
	TArray<TWeakObjectPtr<UUserWidget>> ReadyPooled;
	for (int32 i = GPendingPooledWidgets.Num() - 1; i >= 0; --i)
	{
		UUserWidget* PooledW = GPendingPooledWidgets[i].Get();
		if (!IsValid(PooledW))
		{
			GPendingPooledWidgets.RemoveAtSwap(i);
			continue;
		}
		if (IsLiveMountedWidget(PooledW))
		{
			ReadyPooled.Add(PooledW);
			GPendingPooledWidgets.RemoveAtSwap(i);
		}
	}
	for (const TWeakObjectPtr<UUserWidget>& WeakPooled : ReadyPooled)
	{
		if (UUserWidget* PooledW = WeakPooled.Get(); IsValid(PooledW) && IsLiveMountedWidget(PooledW))
		{
			ThemeWidgetInstanceIfEligible(PooledW, /*bAllowRefresh=*/true, /*bRequireParentOrViewport=*/false);
		}
	}

	// Re-evaluate widgets whose large-card panels lacked verified Slate layout bounds at NativeConstruct
	// (strictly one-shot per widget lifecycle via GPostLayoutRetriedWidgets to avoid 30 Hz re-queue loops).
	TArray<TWeakObjectPtr<UUserWidget>> ReadyPostLayout;
	for (int32 i = GPendingPostLayoutWidgets.Num() - 1; i >= 0; --i)
	{
		UUserWidget* LayoutW = GPendingPostLayoutWidgets[i].Get();
		if (!IsValid(LayoutW))
		{
			GPendingPostLayoutWidgets.RemoveAtSwap(i);
			continue;
		}
		if (!IsLiveMountedWidget(LayoutW))
		{
			continue;
		}
		const FVector2D GeoSize = LayoutW->GetCachedGeometry().GetLocalSize();
		if (GeoSize.X > 1.0 && GeoSize.Y > 1.0)
		{
			ReadyPostLayout.Add(LayoutW);
			GPendingPostLayoutWidgets.RemoveAtSwap(i);
		}
	}
	for (const TWeakObjectPtr<UUserWidget>& WeakLayout : ReadyPostLayout)
	{
		if (UUserWidget* LayoutW = WeakLayout.Get(); IsValid(LayoutW) && IsLiveMountedWidget(LayoutW))
		{
			GPostLayoutRetriedWidgets.Add(LayoutW);
			ThemeWidgetInstanceIfEligible(LayoutW, /*bAllowRefresh=*/true, /*bRequireParentOrViewport=*/false);
		}
	}

	// Keep live sliding tab strips (Crafting Bench / Vehicle Storage / Vehicle Path, HUB, MAM, Shop, Codex, BuildMenu)
	// synchronized with active tab transitions at ~15 Hz (O(1) equality checks over visible tab buttons).
	static float TabSyncAccum = 0.0f;
	TabSyncAccum += DeltaTime;
	if (TabSyncAccum >= 0.066f)
	{
		TabSyncAccum = 0.0f;
		for (int32 i = GActiveSlidingTabButtons.Num() - 1; i >= 0; --i)
		{
			if (UUserWidget* TabBtn = GActiveSlidingTabButtons[i].Get())
			{
				if (IsLiveMountedWidget(TabBtn))
				{
					SyncSlidingTabButtonStyle(TabBtn);
				}
			}
			else
			{
				GActiveSlidingTabButtons.RemoveAtSwap(i);
			}
		}

		// Re-enforce 9-slice Steampunk chassis panels if Blueprint swapped a Tiling=Both TXUI_*
		// texture during tab/recipe change (prevents VehicleTrunk::bg / ManualManufacturing::bg shrink).
		for (auto It = GActiveChassisBgImages.CreateIterator(); It; ++It)
		{
			UImage* Img = It.Key().Get();
			const FSlateBrush* TargetBrush = It.Value();
			if (!IsValid(Img) || TargetBrush == nullptr)
			{
				It.RemoveCurrent();
				continue;
			}
			if (!IsImageEffectivelyHidden(Img)
				&& !IsPreservedMaterialBrush(Img->GetBrush())
				&& (Img->GetBrush().GetResourceObject() != TargetBrush->GetResourceObject()
					|| Img->GetBrush().Tiling != ESlateBrushTileType::NoTile))
			{
				ApplyRoleBrushToImage(Img, *TargetBrush, FLinearColor::White);
			}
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

	if (!GFGBaseWidgetConstructHook.IsValid())
	{
		GFGBaseWidgetConstructHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGBaseWidget,
			NativeConstruct,
			[](UFGBaseWidget* Self)
			{
				if (IsValid(Self))
				{
					GResolvedWidgetFlagsCache.Remove(Self);
					GTitleNormalizedWidgets.Remove(Self);
				}
				if (GSteampunkUIEnabled && IsValid(Self))
				{
					// Require parent or viewport at NativeConstruct so detached overlays
					// are verified once attached to their Slate/UMG host.
					ThemeWidgetInstanceIfEligible(Self, /*bAllowRefresh=*/false, /*bRequireParentOrViewport=*/true);
				}
			});
	}

	if (!GUserWidgetSyncPropsHook.IsValid())
	{
		GUserWidgetSyncPropsHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UUserWidget,
			SynchronizeProperties,
			[](UUserWidget* Self)
			{
				if (IsValid(Self))
				{
					GResolvedWidgetFlagsCache.Remove(Self);
					GTitleNormalizedWidgets.Remove(Self);
				}
				// Pure UUserWidget subclasses (non-UFGBaseWidget) do not hit UFGBaseWidget::NativeConstruct;
				// UFGBaseWidget subclasses defer to NativeConstruct so Blueprint::Construct runs first.
				if (GSteampunkUIEnabled && IsValid(Self) && !Self->IsA<UFGBaseWidget>())
				{
					ThemeWidgetInstanceIfEligible(Self, /*bAllowRefresh=*/false, /*bRequireParentOrViewport=*/true);
				}
			});
	}

	if (!GGameUIConstructHook.IsValid())
	{
		GGameUIConstructHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGGameUI,
			NativeConstruct,
			[](UFGGameUI* Self)
			{
				if (GSteampunkUIEnabled && IsValid(Self))
				{
					ThemeWidgetInstanceIfEligible(Self, /*bAllowRefresh=*/false, /*bRequireParentOrViewport=*/false);
				}
			});
	}

	if (!GRequestWidgetHook.IsValid())
	{
		GRequestWidgetHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGGameUI,
			RequestWidget,
			[](UUserWidget* const& Result, UFGGameUI* /*Self*/, TSubclassOf<UUserWidget> /*WidgetClass*/)
			{
				if (IsValid(Result))
				{
					InvalidateWidgetTreeCaches(Result);
				}
				if (GSteampunkUIEnabled && IsValid(Result))
				{
					// Defer pooled widget theming until the caller attaches Result to its real
					// UMG/Slate parent so ancestor exclusion checks (HudItemTooltips, compact HUD,
					// Pause Menu) cannot be bypassed on a detached widget.
					GPendingPooledWidgets.AddUnique(Result);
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
				GResolvedWidgetFlagsCache.Remove(Self);
				GTitleNormalizedWidgets.Remove(Self);
				const FString ClassName = Self->GetClass() ? Self->GetClass()->GetName() : FString();
				const uint8 Flags = GetCachedWidgetClassFlags(Self->GetClass());
				if ((Flags & kUIClass_ProjectAssembly) != 0)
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
				if ((Flags & (kUIClass_AlwaysNormalizeTitles | kUIClass_WindowChromeOnlyTitles)) != 0
					&& IsSafeForAlwaysOnTitleNormalization(Self))
				{
					NormalizeWindowAndLabelProperties(Self);
					if (IsValid(Self->WidgetTree))
					{
						TSet<UWidgetTree*> VisitedTitleTrees;
						NormalizeFantasyTitlesInWidgetTree(Self->WidgetTree, Self, VisitedTitleTrees);
					}
				}
				if ((Flags & kUIClass_AlwaysPerFrameHud) != 0 && IsSafeForAlwaysOnTitleNormalization(Self))
				{
					GActiveAlwaysOnHudWidgets.AddUnique(Self);
				}
				if (GSteampunkUIEnabled)
				{
					// Refresh after Native_Init so Blueprint-swapped chassis textures (VehicleTrunk::bg,
					// ManualManufacturing::bg, Manufacturing::mManufacturingBG) stay cleanly 9-sliced
					// without overwriting original vanilla snapshots in GSnapshotStore.
					ThemeWidgetInstanceIfEligible(Self, /*bAllowRefresh=*/true, /*bRequireParentOrViewport=*/false);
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

	if (GUIThemeAuditCmd == nullptr)
	{
		GUIThemeAuditCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.UIThemeAudit"),
			TEXT("Logs FantisFactory UI Overhaul live state (SteampunkUI, HighContrastIcons, PhotosensitiveMode, themed widgets, snapshots, caches)."),
			FConsoleCommandDelegate::CreateLambda([]()
			{
				OnPostGarbageCollect();
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisUIThemePatcher[Audit]: SteampunkUI=%s HighContrastIcons=%s PhotosensitiveMode=%s DeferredSyncPending=%s ThemedWidgets=%d Snapshots=%d SpireWidgets=%d TabButtons=%d ChassisImages=%d LaunchWidgets=%d HudWidgets=%d ResolvedFlags=%d TitleNormalized=%d PendingPooled=%d PendingPostLayout=%d"),
					GSteampunkUIEnabled ? TEXT("true") : TEXT("false"),
					FFantisIconPatcher::IsHighContrastIconsEnabled() ? TEXT("true") : TEXT("false"),
					FFantisVisualPatcher::IsPhotosensitiveModeEnabled() ? TEXT("true") : TEXT("false"),
					GDeferredToggleTickerHandle.IsValid() ? TEXT("true") : TEXT("false"),
					GThemedWidgetInstances.Num(),
					GSnapshotStore ? GSnapshotStore->Snapshots.Num() : 0,
					GActiveSpireWidgets.Num(),
					GActiveSlidingTabButtons.Num(),
					GActiveChassisBgImages.Num(),
					GActiveLaunchWidgets.Num(),
					GActiveAlwaysOnHudWidgets.Num(),
					GResolvedWidgetFlagsCache.Num(),
					GTitleNormalizedWidgets.Num(),
					GPendingPooledWidgets.Num(),
					GPendingPostLayoutWidgets.Num());
			}),
			ECVF_Default);
	}
#endif
}

void FFantisUIThemePatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GUIThemeAuditCmd != nullptr)
	{
		IConsoleManager::Get().UnregisterConsoleObject(GUIThemeAuditCmd);
		GUIThemeAuditCmd = nullptr;
	}
	if (GFGBaseWidgetConstructHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGBaseWidget, NativeConstruct, GFGBaseWidgetConstructHook);
		GFGBaseWidgetConstructHook.Reset();
	}
	if (GUserWidgetSyncPropsHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UUserWidget, SynchronizeProperties, GUserWidgetSyncPropsHook);
		GUserWidgetSyncPropsHook.Reset();
	}
	if (GGameUIConstructHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGGameUI, NativeConstruct, GGameUIConstructHook);
		GGameUIConstructHook.Reset();
	}
	if (GRequestWidgetHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGGameUI, RequestWidget, GRequestWidgetHook);
		GRequestWidgetHook.Reset();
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
	GActiveSpireWidgets.Empty();
	GActiveSlidingTabButtons.Empty();
	GActiveChassisBgImages.Empty();
	GActiveLaunchWidgets.Empty();
	GActiveAlwaysOnHudWidgets.Empty();
	GLaunchBigButtonIconRole.Empty();
	GCachedWidgetClassFlags.Empty();
	GResolvedWidgetFlagsCache.Empty();
	GTitleNormalizedWidgets.Empty();
	GPendingPooledWidgets.Empty();
	GPendingPostLayoutWidgets.Empty();
	GPostLayoutRetriedWidgets.Empty();
	GSnapshotStore.Reset();
	GThemeBrushes = FFFUIThemeBrushes{};
	GSteampunkUIEnabled = false;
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

	// Live-instance-only theming (ZERO WidgetTreeArchetype mutation):
	// Prevents shared vanilla archetypes (Widget_StandardButton, Widget_Tooltip, Widget_Window_DarkMode)
	// from polluting SML Mod Options, Main/Pause Menus, HudItemTooltips, or third-party mods,
	// and ensures every live/pooled snapshot captures true vanilla styles for lossless OFF restoration.
	int32 PatchedLive = 0;
	for (TObjectIterator<UUserWidget> It; It; ++It)
	{
		UUserWidget* Inst = *It;
		if (ThemeWidgetInstanceIfEligible(Inst, /*bAllowRefresh=*/false, /*bRequireParentOrViewport=*/false))
		{
			++PatchedLive;
		}
	}

	const int32 TotalSnapshots = GSnapshotStore ? GSnapshotStore->Snapshots.Num() : 0;
	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisUIThemePatcher: Applied Magical Steampunk Wood UI theme (LiveInstances=%d, TotalThemed=%d, Snapshots=%d)."),
		PatchedLive, GThemedWidgetInstances.Num(), TotalSnapshots);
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

void FFantisUIThemePatcher::RefreshWidgetTheme(UUserWidget* Widget)
{
#if !UE_SERVER
	if (GSteampunkUIEnabled
		&& IsValid(Widget)
		&& !WITH_EDITOR
		&& !GIsEditor
		&& !IsRunningCommandlet()
		&& !IsRunningDedicatedServer()
		&& IsInGameThread()
		&& EnsureThemeBrushesLoaded())
	{
		ThemeWidgetInstanceIfEligible(Widget, /*bAllowRefresh=*/true, /*bRequireParentOrViewport=*/false);
	}
#else
	(void)Widget;
#endif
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

