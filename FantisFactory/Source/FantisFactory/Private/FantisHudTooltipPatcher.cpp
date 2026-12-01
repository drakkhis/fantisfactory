#include "FantisHudTooltipPatcher.h"

#include "CoreGlobals.h"

#if !UE_SERVER

#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/ListViewBase.h"
#include "Components/PanelWidget.h"
#include "Components/SizeBox.h"
#include "Components/Widget.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "FGGamePhaseManager.h"
#include "FGHUD.h"
#include "FantisFactoryModule.h"
#include "FantisHudTooltipCore.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "ItemAmount.h"
#include "Layout/WidgetPath.h"
#include "Misc/CoreMiscDefines.h"
#include "Resources/FGItemDescriptor.h"
#include "UI/FGGameUI.h"
#include "UObject/GCObject.h"
#include "UObject/UnrealType.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SNullWidget.h"

namespace
{
using FantisFactoryCore::FHudPoint2D;
using FantisFactoryCore::FHudRect2D;
using FantisFactoryCore::FHudTooltipPlacementInput;

constexpr const TCHAR* kVanillaTooltipWidgetClassPath =
	TEXT("/Game/FactoryGame/Interface/UI/InGame/Tooltip/Widget_Tooltip.Widget_Tooltip_C");

constexpr int32 kTooltipViewportZOrder = 10000;
constexpr float kDefaultTooltipWidth = 380.0f;
constexpr float kDefaultTooltipHeight = 260.0f;
constexpr float kTooltipGap = 14.0f;
constexpr float kTooltipEdgeMargin = 12.0f;
constexpr float kHoverDelaySeconds = 0.12f;
constexpr float kTooltipFadeInSeconds = 0.08f;
constexpr float kLiveDebugIntervalSeconds = 1.0f;

/** Hit-test-invisible Slate viewport overlay that hosts the active vanilla Widget_Tooltip_C. */
class SFFHudTooltipOverlay final : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFFHudTooltipOverlay) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&)
	{
		SetVisibility(EVisibility::HitTestInvisible);

		ChildSlot
		[
			SNew(SConstraintCanvas)
			.Visibility(EVisibility::HitTestInvisible)
			+ SConstraintCanvas::Slot()
			.Expose(TooltipSlot)
			.Anchors(FAnchors(0.0f, 0.0f))
			.Alignment(FVector2D(0.0f, 0.0f))
			.AutoSize(true)
			.Offset(FMargin(0.0f, 0.0f, 0.0f, 0.0f))
			[
				SAssignNew(TooltipContentBox, SBox)
				.Visibility(EVisibility::HitTestInvisible)
			]
		];
	}

	void SetTooltipContent(const TSharedRef<SWidget>& InContent)
	{
		if (TooltipContentBox.IsValid())
		{
			TooltipContentBox->SetContent(InContent);
		}
	}

	void ClearTooltipContent()
	{
		if (TooltipContentBox.IsValid())
		{
			TooltipContentBox->SetContent(SNullWidget::NullWidget);
		}
	}

	void SetTooltipOffset(const FVector2D& LocalPos)
	{
		if (TooltipSlot != nullptr)
		{
			TooltipSlot->SetOffset(FMargin(
				static_cast<float>(LocalPos.X),
				static_cast<float>(LocalPos.Y),
				0.0f,
				0.0f));
		}
	}

	FGeometry GetOverlayGeometry() const
	{
		// TickSpaceGeometry holds desktop-space coordinates matching FSlateApplication::GetCursorPos().
		const FGeometry& TickGeo = GetTickSpaceGeometry();
		if (!TickGeo.GetAbsoluteSize().IsNearlyZero())
		{
			return TickGeo;
		}
		return GetPaintSpaceGeometry();
	}

private:
	SConstraintCanvas::FSlot* TooltipSlot = nullptr;
	TSharedPtr<SBox> TooltipContentBox;
};

struct FHudTooltipCandidate
{
	TWeakObjectPtr<UWidget> SourceWidget;
	TSubclassOf<UFGItemDescriptor> ItemClass = nullptr;
	FHudRect2D AnchorDesktopRect{};

	bool IsValid() const
	{
		return SourceWidget.IsValid() && ItemClass != nullptr && AnchorDesktopRect.IsValid();
	}
};

APlayerController* FindActiveLocalPlayerController()
{
	if (GEngine == nullptr)
	{
		return nullptr;
	}

	for (const FWorldContext& Context : GEngine->GetWorldContexts())
	{
		if (Context.WorldType != EWorldType::Game && Context.WorldType != EWorldType::PIE)
		{
			continue;
		}

		UWorld* World = Context.World();
		if (!IsValid(World))
		{
			continue;
		}

		UGameInstance* GI = World->GetGameInstance();
		if (!IsValid(GI))
		{
			continue;
		}

		ULocalPlayer* LP = GI->GetFirstGamePlayer();
		if (!IsValid(LP))
		{
			continue;
		}

		APlayerController* PC = LP->GetPlayerController(World);
		if (IsValid(PC) && PC->IsLocalController())
		{
			return PC;
		}
	}

	return nullptr;
}

template <typename WidgetT>
WidgetT* GetObjectProp(const UObject* Obj, const FName PropName)
{
	if (!IsValid(Obj))
	{
		return nullptr;
	}
	if (const FObjectPropertyBase* Prop = FindFProperty<FObjectPropertyBase>(Obj->GetClass(), PropName))
	{
		return Cast<WidgetT>(Prop->GetObjectPropertyValue_InContainer(Obj));
	}
	return nullptr;
}

bool GetBoolProp(const UObject* Obj, const FName PropName, const bool DefaultValue = false)
{
	if (!IsValid(Obj))
	{
		return DefaultValue;
	}
	if (const FBoolProperty* Prop = FindFProperty<FBoolProperty>(Obj->GetClass(), PropName))
	{
		return Prop->GetPropertyValue_InContainer(Obj);
	}
	return DefaultValue;
}

TSubclassOf<UFGItemDescriptor> GetItemClassProp(const UObject* Obj, const FName PropName)
{
	if (!IsValid(Obj))
	{
		return nullptr;
	}
	if (const FClassProperty* Prop = FindFProperty<FClassProperty>(Obj->GetClass(), PropName))
	{
		UClass* Cls = Cast<UClass>(Prop->GetObjectPropertyValue_InContainer(Obj));
		if (Cls != nullptr && Cls->IsChildOf(UFGItemDescriptor::StaticClass()))
		{
			return Cls;
		}
	}
	return nullptr;
}

template <typename StructT>
TSubclassOf<UFGItemDescriptor> GetStructItemClassProp(const UObject* Obj, const FName PropName)
{
	if (!IsValid(Obj))
	{
		return nullptr;
	}
	if (const FStructProperty* Prop = FindFProperty<FStructProperty>(Obj->GetClass(), PropName))
	{
		if (Prop->Struct != nullptr && Prop->Struct->IsChildOf(StructT::StaticStruct()))
		{
			const StructT* Value = Prop->ContainerPtrToValuePtr<StructT>(Obj);
			if (Value != nullptr && Value->ItemClass != nullptr
				&& Value->ItemClass->IsChildOf(UFGItemDescriptor::StaticClass()))
			{
				return Value->ItemClass;
			}
		}
	}
	return nullptr;
}

bool SetTooltipItemDescriptor(UUserWidget* Tooltip, const TSubclassOf<UFGItemDescriptor> ItemClass)
{
	if (!IsValid(Tooltip) || ItemClass == nullptr)
	{
		return false;
	}
	if (const FStructProperty* Prop = FindFProperty<FStructProperty>(Tooltip->GetClass(), TEXT("mItemDescriptor")))
	{
		if (Prop->Struct != nullptr && Prop->Struct->IsChildOf(FItemAmount::StaticStruct()))
		{
			if (FItemAmount* DescriptorPtr = Prop->ContainerPtrToValuePtr<FItemAmount>(Tooltip))
			{
				*DescriptorPtr = FItemAmount(ItemClass, 0);
				return true;
			}
		}
	}
	return false;
}

bool GetWidgetDesktopRect(const UWidget* Widget, FHudRect2D& OutRect)
{
	if (!IsValid(Widget))
	{
		return false;
	}

	// GetCachedGeometry() returns TickSpaceGeometry (desktop space); PaintSpaceGeometry is window-local.
	FGeometry Geo = Widget->GetCachedGeometry();
	if (Geo.GetAbsoluteSize().IsNearlyZero())
	{
		Geo = Widget->GetPaintSpaceGeometry();
	}

	const FVector2D LocalSize = Geo.GetLocalSize();
	if (LocalSize.X <= 1.0 || LocalSize.Y <= 1.0)
	{
		return false;
	}

	const FVector2D TopLeft = Geo.GetAbsolutePosition();
	const FVector2D BottomRight = Geo.LocalToAbsolute(LocalSize);
	OutRect = FHudRect2D{
		static_cast<float>(TopLeft.X),
		static_cast<float>(TopLeft.Y),
		static_cast<float>(BottomRight.X),
		static_cast<float>(BottomRight.Y),
	};
	return OutRect.IsValid();
}

bool IsWidgetVisibilityRenderable(const UWidget* Widget)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	const ESlateVisibility Vis = Widget->GetVisibility();
	return Vis != ESlateVisibility::Collapsed
		&& Vis != ESlateVisibility::Hidden
		&& Widget->GetRenderOpacity() > 0.01f;
}

bool IsWidgetChainVisible(const UWidget* Widget, const UWidget* StopAtWidget)
{
	const UWidget* Cur = Widget;
	while (IsValid(Cur))
	{
		if (!IsWidgetVisibilityRenderable(Cur))
		{
			return false;
		}
		if (Cur == StopAtWidget)
		{
			return true;
		}
		if (UPanelWidget* Parent = Cur->GetParent())
		{
			Cur = Parent;
			continue;
		}
		if (const UWidgetTree* Tree = Cast<UWidgetTree>(Cur->GetOuter()))
		{
			Cur = Cast<UUserWidget>(Tree->GetOuter());
			continue;
		}
		break;
	}
	return true;
}

bool IsWidgetInHitPath(const FWidgetPath& HitPath, const UWidget* Widget)
{
	if (!IsValid(Widget))
	{
		return false;
	}
	const TSharedPtr<SWidget> CachedWidget = Widget->GetCachedWidget();
	return CachedWidget.IsValid() && HitPath.ContainsWidget(CachedWidget.Get());
}

bool IsBlockedByModalOverlayHit(const FWidgetPath& HitPath, const UFGGameUI* GameUI)
{
	static const FName ModalWidgetProps[] = {
		TEXT("mPopupOverlay"),
		TEXT("mMenuSlot"),
		TEXT("mQuickSearchWidget"),
		TEXT("mChatWindow"),
	};
	for (const FName PropName : ModalWidgetProps)
	{
		if (IsWidgetInHitPath(HitPath, GetObjectProp<UWidget>(GameUI, PropName)))
		{
			return true;
		}
	}
	return false;
}

TSubclassOf<UFGItemDescriptor> ResolveCostSlotItemClass(UUserWidget* CostSlot, UUserWidget* Wrapper)
{
	if (TSubclassOf<UFGItemDescriptor> Cls = GetItemClassProp(Wrapper, TEXT("ItemDescriptor")))
	{
		return Cls;
	}
	if (TSubclassOf<UFGItemDescriptor> Cls = GetItemClassProp(CostSlot, TEXT("CurrentDesc")))
	{
		return Cls;
	}
	return GetStructItemClassProp<FRemainingPhaseCost>(CostSlot, TEXT("mCost"));
}

bool FindHoveredCostBoxCandidate(
	UUserWidget* PawnHUD,
	UFGGameUI* GameUI,
	const FName ContainerPropName,
	const FName CostBoxPropName,
	const FVector2D& CursorPos,
	FHudTooltipCandidate& OutCandidate)
{
	UUserWidget* Container = GetObjectProp<UUserWidget>(PawnHUD, ContainerPropName);
	UPanelWidget* CostBox = GetObjectProp<UPanelWidget>(Container, CostBoxPropName);
	if (!IsValid(CostBox) || !IsWidgetChainVisible(CostBox, GameUI))
	{
		return false;
	}

	const TArray<UWidget*> Children = CostBox->GetAllChildren();
	for (UWidget* Child : Children)
	{
		UUserWidget* CostSlot = Cast<UUserWidget>(Child);
		if (!IsValid(CostSlot) || !IsWidgetChainVisible(CostSlot, CostBox))
		{
			continue;
		}

		UUserWidget* Wrapper = GetObjectProp<UUserWidget>(CostSlot, TEXT("Widget_CostSlotWrapper"));

		// Prefer outer CostSlot bounds (icon + remaining badge), falling back to Wrapper if needed.
		FHudRect2D SlotRect;
		UWidget* TargetWidget = CostSlot;
		if (!GetWidgetDesktopRect(CostSlot, SlotRect))
		{
			if (!IsValid(Wrapper) || !GetWidgetDesktopRect(Wrapper, SlotRect))
			{
				continue;
			}
			TargetWidget = Wrapper;
		}

		if (!SlotRect.ContainsPoint(static_cast<float>(CursorPos.X), static_cast<float>(CursorPos.Y)))
		{
			continue;
		}

		const TSubclassOf<UFGItemDescriptor> ItemClass = ResolveCostSlotItemClass(CostSlot, Wrapper);
		if (ItemClass == nullptr)
		{
			continue;
		}

		OutCandidate.SourceWidget = TargetWidget;
		OutCandidate.ItemClass = ItemClass;
		OutCandidate.AnchorDesktopRect = SlotRect;
		return true;
	}

	return false;
}

UUserWidget* ResolvePawnHUD(AFGHUD* FGHUD, UFGGameUI* GameUI)
{
	if (IsValid(FGHUD))
	{
		if (UUserWidget* PawnHUD = FGHUD->GetPawnHUD(); IsValid(PawnHUD))
		{
			return PawnHUD;
		}
	}

	if (const UPanelWidget* PawnOverlay = GetObjectProp<UPanelWidget>(GameUI, TEXT("mPawnHUDOverlay")))
	{
		if (PawnOverlay->HasAnyChildren())
		{
			return Cast<UUserWidget>(PawnOverlay->GetChildAt(0));
		}
	}

	return nullptr;
}

void EnsureTooltipVisualsReady(UUserWidget* Tooltip)
{
	if (!IsValid(Tooltip))
	{
		return;
	}

	// Suppress Widget_Tooltip_C's Construct 0.5s delay + SpawnAnim fade-in so hover dwell controls opacity.
	if (Tooltip->IsAnyAnimationPlaying())
	{
		Tooltip->StopAllAnimations();
	}

	if (UWidget* Content = GetObjectProp<UWidget>(Tooltip, TEXT("ToolTipContent")))
	{
		const ESlateVisibility ContentVis = Content->GetVisibility();
		if (ContentVis == ESlateVisibility::Hidden || ContentVis == ESlateVisibility::Collapsed)
		{
			Content->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		}
	}

	if (UWidget* Border = GetObjectProp<UWidget>(Tooltip, TEXT("mBorder")))
	{
		Border->SetRenderOpacity(1.0f);
		Border->SetRenderTransform(FWidgetTransform());
	}
}

FString FormatRect(const FHudRect2D& Rect)
{
	if (!Rect.IsValid())
	{
		return TEXT("invalid");
	}
	return FString::Printf(TEXT("(%.1f,%.1f..%.1f,%.1f)"), Rect.Left, Rect.Top, Rect.Right, Rect.Bottom);
}

FString DescribeCostBoxForDebug(
	UUserWidget* PawnHUD,
	UFGGameUI* GameUI,
	const FName ContainerPropName,
	const FName CostBoxPropName)
{
	UUserWidget* Container = GetObjectProp<UUserWidget>(PawnHUD, ContainerPropName);
	UPanelWidget* CostBox = GetObjectProp<UPanelWidget>(Container, CostBoxPropName);
	if (!IsValid(Container) || !IsValid(CostBox))
	{
		return FString::Printf(TEXT("Container=%s CostBox=%s"),
			IsValid(Container) ? TEXT("ok") : TEXT("null"),
			IsValid(CostBox) ? TEXT("ok") : TEXT("null"));
	}

	const bool bVisible = IsWidgetChainVisible(CostBox, GameUI);
	const TArray<UWidget*> Children = CostBox->GetAllChildren();
	FString FirstDesc = TEXT("none");
	for (UWidget* Child : Children)
	{
		UUserWidget* CostSlot = Cast<UUserWidget>(Child);
		if (!IsValid(CostSlot))
		{
			continue;
		}
		UUserWidget* Wrapper = GetObjectProp<UUserWidget>(CostSlot, TEXT("Widget_CostSlotWrapper"));
		FHudRect2D SlotRect;
		if (!GetWidgetDesktopRect(CostSlot, SlotRect) && IsValid(Wrapper))
		{
			GetWidgetDesktopRect(Wrapper, SlotRect);
		}
		const TSubclassOf<UFGItemDescriptor> ItemCls = ResolveCostSlotItemClass(CostSlot, Wrapper);
		FirstDesc = FString::Printf(TEXT("vis=%d rect=%s item=%s"),
			IsWidgetChainVisible(CostSlot, CostBox) ? 1 : 0,
			*FormatRect(SlotRect),
			*GetNameSafe(ItemCls.Get()));
		break;
	}

	return FString::Printf(TEXT("vis=%d children=%d first=[%s]"),
		bVisible ? 1 : 0,
		Children.Num(),
		*FirstDesc);
}

FString DescribeShoppingListForDebug(UUserWidget* ShoppingList, UFGGameUI* GameUI)
{
	if (!IsValid(ShoppingList))
	{
		return TEXT("ShoppingList=null");
	}

	const bool bOpen = GetBoolProp(ShoppingList, TEXT("mIsOpen"), false);
	const bool bVisible = IsWidgetChainVisible(ShoppingList, GameUI);
	UListViewBase* IngredientList = GetObjectProp<UListViewBase>(ShoppingList, TEXT("mIngredientList"));
	if (!IsValid(IngredientList))
	{
		return FString::Printf(TEXT("open=%d vis=%d mIngredientList=null"), bOpen ? 1 : 0, bVisible ? 1 : 0);
	}

	FHudRect2D ClipRect;
	GetWidgetDesktopRect(IngredientList, ClipRect);
	if (UWidget* ScrollBox = GetObjectProp<UWidget>(ShoppingList, TEXT("Widget_Scrollbox")))
	{
		FHudRect2D ScrollRect;
		if (GetWidgetDesktopRect(ScrollBox, ScrollRect))
		{
			ClipRect = ClipRect.Intersect(ScrollRect);
		}
	}

	const TArray<UUserWidget*>& Entries = IngredientList->GetDisplayedEntryWidgets();
	FString FirstDesc = TEXT("none");
	if (Entries.Num() > 0 && IsValid(Entries[0]))
	{
		FHudRect2D EntryRect;
		GetWidgetDesktopRect(Entries[0], EntryRect);
		const TSubclassOf<UFGItemDescriptor> ItemCls = GetStructItemClassProp<FItemAmount>(Entries[0], TEXT("mAmount"));
		FirstDesc = FString::Printf(TEXT("vis=%d rect=%s item=%s"),
			IsWidgetChainVisible(Entries[0], GameUI) ? 1 : 0,
			*FormatRect(EntryRect),
			*GetNameSafe(ItemCls.Get()));
	}

	return FString::Printf(TEXT("open=%d vis=%d clip=%s entries=%d first=[%s]"),
		bOpen ? 1 : 0,
		bVisible ? 1 : 0,
		*FormatRect(ClipRect),
		Entries.Num(),
		*FirstDesc);
}

bool FindHoveredShoppingListCandidate(
	UUserWidget* ShoppingList,
	UFGGameUI* GameUI,
	const FVector2D& CursorPos,
	FHudTooltipCandidate& OutCandidate)
{
	if (!IsValid(ShoppingList) || !IsWidgetChainVisible(ShoppingList, GameUI))
	{
		return false;
	}

	UListViewBase* IngredientList = GetObjectProp<UListViewBase>(ShoppingList, TEXT("mIngredientList"));
	if (!IsValid(IngredientList) || !IsWidgetChainVisible(IngredientList, GameUI))
	{
		return false;
	}

	FHudRect2D ClipRect;
	if (!GetWidgetDesktopRect(IngredientList, ClipRect))
	{
		return false;
	}

	// Intersect against the outer scrollbox viewport so scrolled-out rows never trigger tooltips.
	if (UWidget* ScrollBox = GetObjectProp<UWidget>(ShoppingList, TEXT("Widget_Scrollbox")))
	{
		FHudRect2D ScrollRect;
		if (GetWidgetDesktopRect(ScrollBox, ScrollRect))
		{
			ClipRect = ClipRect.Intersect(ScrollRect);
		}
	}

	if (!ClipRect.ContainsPoint(static_cast<float>(CursorPos.X), static_cast<float>(CursorPos.Y)))
	{
		return false;
	}

	const TArray<UUserWidget*>& Entries = IngredientList->GetDisplayedEntryWidgets();
	for (UUserWidget* Entry : Entries)
	{
		if (!IsValid(Entry) || !IsWidgetChainVisible(Entry, GameUI))
		{
			continue;
		}

		FHudRect2D EntryRect;
		if (!GetWidgetDesktopRect(Entry, EntryRect))
		{
			continue;
		}

		const FHudRect2D VisibleRowRect = EntryRect.Intersect(ClipRect);
		if (!VisibleRowRect.ContainsPoint(static_cast<float>(CursorPos.X), static_cast<float>(CursorPos.Y)))
		{
			continue;
		}

		const TSubclassOf<UFGItemDescriptor> ItemClass =
			GetStructItemClassProp<FItemAmount>(Entry, TEXT("mAmount"));
		if (ItemClass == nullptr)
		{
			continue;
		}

		OutCandidate.SourceWidget = Entry;
		OutCandidate.ItemClass = ItemClass;
		OutCandidate.AnchorDesktopRect = VisibleRowRect;
		return true;
	}

	return false;
}

bool ShouldSuppressHudTooltips(
	const APlayerController* PC,
	const AFGHUD* FGHUD,
	UFGGameUI* GameUI,
	const TCHAR** OutReason = nullptr)
{
	auto Suppress = [OutReason](const TCHAR* Reason) -> bool
	{
		if (OutReason != nullptr)
		{
			*OutReason = Reason;
		}
		return true;
	};

	if (!FSlateApplication::IsInitialized())
	{
		return Suppress(TEXT("NoSlate"));
	}
	if (!IsValid(PC))
	{
		return Suppress(TEXT("NoPC"));
	}
	if (!PC->ShouldShowMouseCursor())
	{
		return Suppress(TEXT("NoCursor"));
	}

	const FSlateApplication& SlateApp = FSlateApplication::Get();
	if (SlateApp.IsDragDropping())
	{
		return Suppress(TEXT("DragDrop"));
	}
	if (SlateApp.AnyMenusVisible())
	{
		return Suppress(TEXT("AnyMenusVisible"));
	}

	if (!IsValid(FGHUD))
	{
		return Suppress(TEXT("NoFGHUD"));
	}
	if (FGHUD->GetHiddenHUDMode())
	{
		return Suppress(TEXT("HiddenHUD"));
	}
	if (FGHUD->GetPumpiMode())
	{
		return Suppress(TEXT("Pumpi"));
	}
	if (FGHUD->GetPartialPumpiMode())
	{
		return Suppress(TEXT("PartialPumpi"));
	}

	if (!IsValid(GameUI))
	{
		return Suppress(TEXT("NoGameUI"));
	}
	if (GameUI->IsPauseMenuOpen())
	{
		return Suppress(TEXT("PauseMenu"));
	}
	if (GameUI->GetPopup() != nullptr)
	{
		return Suppress(TEXT("Popup"));
	}

	if (const UWidget* QuickSearch = GetObjectProp<UWidget>(GameUI, TEXT("mQuickSearchWidget")))
	{
		if (IsWidgetVisibilityRenderable(QuickSearch))
		{
			return Suppress(TEXT("QuickSearch"));
		}
	}

	if (const UPanelWidget* PopupSlot = GetObjectProp<UPanelWidget>(GameUI, TEXT("PopupSlot")))
	{
		if (PopupSlot->HasAnyChildren())
		{
			return Suppress(TEXT("PopupSlot"));
		}
	}

	if (const UPanelWidget* MenuSlot = GetObjectProp<UPanelWidget>(GameUI, TEXT("mMenuSlot")))
	{
		if (MenuSlot->HasAnyChildren())
		{
			return Suppress(TEXT("MenuSlot"));
		}
	}

	if (OutReason != nullptr)
	{
		*OutReason = TEXT("None");
	}
	return false;
}

class FFantisHudTooltipController final : public FGCObject
{
public:
	void Install()
	{
		if (bInstalled)
		{
			return;
		}

		TickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			TEXT("FF_HudTooltip"),
			0.0f,
			[this](float DeltaTime) -> bool
			{
				return Tick(DeltaTime);
			});

		WorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddRaw(
			this,
			&FFantisHudTooltipController::OnWorldCleanup);

		DebugCmd = IConsoleManager::Get().RegisterConsoleCommand(
			TEXT("ff.HudTooltipDebug"),
			TEXT("Log HUD item tooltip diagnostics once, or pass 1/0 (on/off) to toggle throttled live logging."),
			FConsoleCommandWithArgsDelegate::CreateRaw(this, &FFantisHudTooltipController::HandleDebugCommand),
			ECVF_Default);

		bInstalled = true;
		UE_LOG(LogFantisFactory, Log, TEXT("FFantisHudTooltipPatcher: Client HUD item tooltip controller installed."));
	}

	void Uninstall()
	{
		if (!bInstalled)
		{
			return;
		}

		if (DebugCmd != nullptr)
		{
			IConsoleManager::Get().UnregisterConsoleObject(DebugCmd);
			DebugCmd = nullptr;
		}

		if (TickerHandle.IsValid())
		{
			FTSTicker::RemoveTicker(TickerHandle);
			TickerHandle.Reset();
		}

		if (WorldCleanupHandle.IsValid())
		{
			FWorldDelegates::OnWorldCleanup.Remove(WorldCleanupHandle);
			WorldCleanupHandle.Reset();
		}

		DetachOverlay();
		CachedTooltipWidgetClass = nullptr;
		bTooltipClassLookupFailed = false;
		bLiveDebugEnabled = false;
		LiveDebugCooldown = 0.0f;
		bLoggedFirstCursorSnapshot = false;
		bLoggedFirstTooltipShown = false;
		bInstalled = false;
	}

	virtual void AddReferencedObjects(FReferenceCollector& Collector) override
	{
		Collector.AddReferencedObject(ActiveTooltipWidget);
		Collector.AddReferencedObject(CachedTooltipWidgetClass);
	}

	virtual FString GetReferencerName() const override
	{
		return TEXT("FFantisHudTooltipController");
	}

private:
	void OnWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
	{
		if (World == nullptr || World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE)
		{
			DetachOverlay();
			bLoggedFirstCursorSnapshot = false;
			bLoggedFirstTooltipShown = false;
		}
	}

	void HandleDebugCommand(const TArray<FString>& Args)
	{
		if (Args.Num() > 0)
		{
			const FString& Arg = Args[0];
			if (Arg == TEXT("1") || Arg.Equals(TEXT("on"), ESearchCase::IgnoreCase) || Arg.Equals(TEXT("true"), ESearchCase::IgnoreCase))
			{
				bLiveDebugEnabled = true;
				LiveDebugCooldown = 0.0f;
				UE_LOG(LogFantisFactory, Log, TEXT("FFantisHudTooltipPatcher: Live debug logging ENABLED."));
			}
			else if (Arg == TEXT("0") || Arg.Equals(TEXT("off"), ESearchCase::IgnoreCase) || Arg.Equals(TEXT("false"), ESearchCase::IgnoreCase))
			{
				bLiveDebugEnabled = false;
				UE_LOG(LogFantisFactory, Log, TEXT("FFantisHudTooltipPatcher: Live debug logging DISABLED."));
			}
		}

		APlayerController* PC = FindActiveLocalPlayerController();
		AFGHUD* FGHUD = IsValid(PC) ? PC->GetHUD<AFGHUD>() : nullptr;
		UFGGameUI* GameUI = IsValid(FGHUD) ? FGHUD->GetGameUI() : nullptr;
		const TCHAR* SuppressReason = TEXT("None");
		ShouldSuppressHudTooltips(PC, FGHUD, GameUI, &SuppressReason);
		LogDiagnosticSnapshot(TEXT("ConsoleCmd"), PC, FGHUD, GameUI, SuppressReason);
	}

	void LogDiagnosticSnapshot(
		const TCHAR* ReasonTag,
		APlayerController* PC,
		AFGHUD* FGHUD,
		UFGGameUI* GameUI,
		const TCHAR* SuppressReason) const
	{
		FVector2D CursorPos = FVector2D::ZeroVector;
		bool bCoveredByCenter = false;
		bool bOverlayHit = false;
		FString TopHitWidget = TEXT("<none>");
		if (FSlateApplication::IsInitialized())
		{
			CursorPos = FSlateApplication::Get().GetCursorPos();
			const TArray<TSharedRef<SWindow>> Windows = FSlateApplication::Get().GetInteractiveTopLevelWindows();
			const FWidgetPath HitPath = FSlateApplication::Get().LocateWindowUnderMouse(CursorPos, Windows, false);
			bCoveredByCenter = IsWidgetInHitPath(HitPath, GetObjectProp<UWidget>(GameUI, TEXT("mCenterWidgetBox")));
			bOverlayHit = IsBlockedByModalOverlayHit(HitPath, GameUI);
			if (HitPath.IsValid())
			{
				TopHitWidget = HitPath.GetLastWidget()->ToString();
			}
		}

		const FVector2D OverlaySize = Overlay.IsValid()
			? Overlay->GetOverlayGeometry().GetLocalSize()
			: FVector2D::ZeroVector;

		UUserWidget* PawnHUD = ResolvePawnHUD(FGHUD, GameUI);
		UUserWidget* ShoppingList = GetObjectProp<UUserWidget>(GameUI, TEXT("mShoppingListWidget"));

		float BorderOpacity = -1.0f;
		if (IsValid(ActiveTooltipWidget))
		{
			if (const UWidget* Border = GetObjectProp<UWidget>(ActiveTooltipWidget, TEXT("mBorder")))
			{
				BorderOpacity = Border->GetRenderOpacity();
			}
		}

		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("FFHudTooltip[%s]: PC=%s ShowCursor=%d Suppress=%s OverlayHit=%d CoveredCenter=%d Cursor=(%.1f,%.1f) TopHit='%s' OverlayAttached=%d OverlaySize=(%.1f,%.1f) | PawnHUD=%s(vis=%d) Phase=[%s] Milestone=[%s] ToDo=[%s] | ActiveItem=%s Placed=%d Anchor=%s LocalPos=(%.1f,%.1f) BorderOpacity=%.2f"),
			ReasonTag,
			*GetNameSafe(PC),
			(IsValid(PC) && PC->ShouldShowMouseCursor()) ? 1 : 0,
			SuppressReason != nullptr ? SuppressReason : TEXT("Unknown"),
			bOverlayHit ? 1 : 0,
			bCoveredByCenter ? 1 : 0,
			CursorPos.X,
			CursorPos.Y,
			*TopHitWidget,
			Overlay.IsValid() ? 1 : 0,
			OverlaySize.X,
			OverlaySize.Y,
			*GetNameSafe(IsValid(PawnHUD) ? PawnHUD->GetClass() : nullptr),
			(IsValid(PawnHUD) && IsWidgetChainVisible(PawnHUD, GameUI)) ? 1 : 0,
			*DescribeCostBoxForDebug(PawnHUD, GameUI, TEXT("BPW_GamePhaseInfo"), TEXT("mCurrentPhaseCostBox")),
			*DescribeCostBoxForDebug(PawnHUD, GameUI, TEXT("Widget_ActiveSchematicContainer"), TEXT("mSchematicCostBox")),
			*DescribeShoppingListForDebug(ShoppingList, GameUI),
			*GetNameSafe(HoveredItemClass.Get()),
			bPlacementReady ? 1 : 0,
			*FormatRect(LastAnchorDesktopRect),
			LastTooltipLocalPos.X,
			LastTooltipLocalPos.Y,
			BorderOpacity);
	}

	bool Tick(float DeltaTime)
	{
		if (!bInstalled || IsEngineExitRequested())
		{
			return false;
		}

		const float ClampedDelta = FMath::Clamp(DeltaTime, 0.0f, 0.1f);
		APlayerController* PC = FindActiveLocalPlayerController();
		AFGHUD* FGHUD = IsValid(PC) ? PC->GetHUD<AFGHUD>() : nullptr;
		UFGGameUI* GameUI = IsValid(FGHUD) ? FGHUD->GetGameUI() : nullptr;

		const TCHAR* SuppressReason = TEXT("None");
		const bool bSuppressed = ShouldSuppressHudTooltips(PC, FGHUD, GameUI, &SuppressReason);

		if (IsValid(PC) && PC->ShouldShowMouseCursor())
		{
			if (!bLoggedFirstCursorSnapshot)
			{
				bLoggedFirstCursorSnapshot = true;
				LogDiagnosticSnapshot(TEXT("FirstCursorVisible"), PC, FGHUD, GameUI, SuppressReason);
			}
			else if (bLiveDebugEnabled)
			{
				LiveDebugCooldown -= ClampedDelta;
				if (LiveDebugCooldown <= 0.0f)
				{
					LiveDebugCooldown = kLiveDebugIntervalSeconds;
					LogDiagnosticSnapshot(TEXT("LiveDebug"), PC, FGHUD, GameUI, SuppressReason);
				}
			}
		}

		if (bSuppressed)
		{
			ClearActiveTooltip();
			return true;
		}

		const FVector2D CursorPos = FSlateApplication::Get().GetCursorPos();
		const TArray<TSharedRef<SWindow>> Windows = FSlateApplication::Get().GetInteractiveTopLevelWindows();
		const FWidgetPath HitPath = FSlateApplication::Get().LocateWindowUnderMouse(CursorPos, Windows, false);

		if (IsBlockedByModalOverlayHit(HitPath, GameUI))
		{
			ClearActiveTooltip();
			return true;
		}

		const bool bCoveredByCenterWindow =
			IsWidgetInHitPath(HitPath, GetObjectProp<UWidget>(GameUI, TEXT("mCenterWidgetBox")));

		UUserWidget* ShoppingList = GetObjectProp<UUserWidget>(GameUI, TEXT("mShoppingListWidget"));
		const bool bToDoListOpen = ShoppingList != nullptr && GetBoolProp(ShoppingList, TEXT("mIsOpen"), false);

		FHudTooltipCandidate Candidate;
		bool bFound = false;

		if (!bToDoListOpen && !bCoveredByCenterWindow)
		{
			UUserWidget* PawnHUD = ResolvePawnHUD(FGHUD, GameUI);
			if (IsValid(PawnHUD) && IsWidgetChainVisible(PawnHUD, GameUI))
			{
				bFound = FindHoveredCostBoxCandidate(
					PawnHUD,
					GameUI,
					TEXT("BPW_GamePhaseInfo"),
					TEXT("mCurrentPhaseCostBox"),
					CursorPos,
					Candidate);

				if (!bFound)
				{
					bFound = FindHoveredCostBoxCandidate(
						PawnHUD,
						GameUI,
						TEXT("Widget_ActiveSchematicContainer"),
						TEXT("mSchematicCostBox"),
						CursorPos,
						Candidate);
				}
			}
		}

		if (!bFound && (bToDoListOpen || !bCoveredByCenterWindow))
		{
			bFound = FindHoveredShoppingListCandidate(ShoppingList, GameUI, CursorPos, Candidate);
		}

		if (!bFound || !Candidate.IsValid())
		{
			ClearActiveTooltip();
			return true;
		}

		UpdateTooltipForCandidate(PC, Candidate, ClampedDelta);
		return true;
	}

	UClass* EnsureTooltipWidgetClass()
	{
		if (IsValid(CachedTooltipWidgetClass))
		{
			return CachedTooltipWidgetClass;
		}
		if (bTooltipClassLookupFailed)
		{
			return nullptr;
		}

		UClass* LoadedClass = StaticLoadClass(
			UUserWidget::StaticClass(),
			nullptr,
			kVanillaTooltipWidgetClassPath);
		if (!IsValid(LoadedClass))
		{
			bTooltipClassLookupFailed = true;
			UE_LOG(
				LogFantisFactory,
				Warning,
				TEXT("FFantisHudTooltipPatcher: Failed to load vanilla tooltip widget class '%s'."),
				kVanillaTooltipWidgetClassPath);
			return nullptr;
		}

		CachedTooltipWidgetClass = LoadedClass;
		FFantisFactoryModule::KeepAssetAlive(LoadedClass);
		return CachedTooltipWidgetClass;
	}

	bool EnsureOverlayAttached(APlayerController* PC)
	{
		ULocalPlayer* LP = IsValid(PC) ? PC->GetLocalPlayer() : nullptr;
		UGameViewportClient* Viewport = (IsValid(LP) && IsValid(LP->ViewportClient))
			? LP->ViewportClient.Get()
			: (GEngine != nullptr ? GEngine->GameViewport.Get() : nullptr);

		if (!IsValid(Viewport))
		{
			return false;
		}

		if (Overlay.IsValid() && AttachedViewport.Get() == Viewport)
		{
			return true;
		}

		DetachOverlay();

		Overlay = SNew(SFFHudTooltipOverlay);
		Overlay->SetRenderOpacity(0.0f);
		AttachedViewport = Viewport;
		// Attach to ViewportOverlayWidget (EGameLayerOrder::Viewport) so tooltips stack above BP_GameUI.
		Viewport->AddViewportWidgetContent(Overlay.ToSharedRef(), kTooltipViewportZOrder);
		return true;
	}

	void DetachOverlay()
	{
		ClearActiveTooltip();

		if (Overlay.IsValid())
		{
			UGameViewportClient* Viewport = AttachedViewport.Get();
			if (IsValid(Viewport))
			{
				Viewport->RemoveViewportWidgetContent(Overlay.ToSharedRef());
			}
			Overlay.Reset();
		}

		AttachedViewport.Reset();
	}

	void ClearActiveTooltip()
	{
		if (Overlay.IsValid())
		{
			Overlay->ClearTooltipContent();
			Overlay->SetRenderOpacity(0.0f);
		}
		if (IsValid(ActiveTooltipWidget))
		{
			ActiveTooltipWidget->RemoveFromParent();
			ActiveTooltipWidget = nullptr;
		}
		HoveredSourceWidget.Reset();
		HoveredItemClass.Reset();
		LastAnchorDesktopRect = FHudRect2D{};
		LastTooltipLocalPos = FVector2D::ZeroVector;
		LastOverlaySize = FVector2D::ZeroVector;
		PendingSourceWidget.Reset();
		PendingItemClass.Reset();
		PendingHoverElapsed = 0.0f;
		TooltipFadeElapsed = 0.0f;
		bPlacementReady = false;
	}

	void UpdateTooltipForCandidate(APlayerController* PC, const FHudTooltipCandidate& Candidate, const float DeltaTime)
	{
		if (!EnsureOverlayAttached(PC))
		{
			ClearActiveTooltip();
			return;
		}

		const bool bHasActiveTooltip = IsValid(ActiveTooltipWidget);
		const bool bSameTarget =
			bHasActiveTooltip
			&& HoveredSourceWidget.Get() == Candidate.SourceWidget.Get()
			&& HoveredItemClass.Get() == Candidate.ItemClass.Get();

		if (!bSameTarget)
		{
			if (!bHasActiveTooltip)
			{
				if (PendingSourceWidget.Get() != Candidate.SourceWidget.Get()
					|| PendingItemClass.Get() != Candidate.ItemClass.Get())
				{
					PendingSourceWidget = Candidate.SourceWidget;
					PendingItemClass = Candidate.ItemClass.Get();
					PendingHoverElapsed = 0.0f;
				}
				else
				{
					PendingHoverElapsed += DeltaTime;
				}

				if (PendingHoverElapsed < kHoverDelaySeconds)
				{
					return;
				}
			}

			ClearActiveTooltip();

			UClass* TooltipClass = EnsureTooltipWidgetClass();
			if (!IsValid(TooltipClass))
			{
				return;
			}

			UUserWidget* NewTooltip = CreateWidget<UUserWidget>(PC, TooltipClass);
			if (!IsValid(NewTooltip))
			{
				return;
			}

			if (!SetTooltipItemDescriptor(NewTooltip, Candidate.ItemClass))
			{
				UE_LOG(
					LogFantisFactory,
					Warning,
					TEXT("FFantisHudTooltipPatcher: Could not assign mItemDescriptor on Widget_Tooltip_C."));
				return;
			}

			NewTooltip->SetVisibility(ESlateVisibility::HitTestInvisible);
			ActiveTooltipWidget = NewTooltip;
			HoveredSourceWidget = Candidate.SourceWidget;
			HoveredItemClass = Candidate.ItemClass.Get();
			Overlay->SetRenderOpacity(0.0f);
			TooltipFadeElapsed = 0.0f;
			bPlacementReady = false;

			// TakeWidget() constructs the Widget_Tooltip_C Slate tree immediately using mItemDescriptor.
			Overlay->SetTooltipContent(NewTooltip->TakeWidget());
			EnsureTooltipVisualsReady(NewTooltip);
		}

		if (!IsValid(ActiveTooltipWidget))
		{
			return;
		}

		EnsureTooltipVisualsReady(ActiveTooltipWidget);
		LastAnchorDesktopRect = Candidate.AnchorDesktopRect;
		const bool bPlaced = UpdateTooltipPlacement();
		if (bPlaced)
		{
			bPlacementReady = true;
			TooltipFadeElapsed += DeltaTime;
			const float Alpha = kTooltipFadeInSeconds > 0.0f
				? FMath::Clamp(TooltipFadeElapsed / kTooltipFadeInSeconds, 0.0f, 1.0f)
				: 1.0f;
			Overlay->SetRenderOpacity(Alpha);

			if (!bLoggedFirstTooltipShown)
			{
				bLoggedFirstTooltipShown = true;
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("FFHudTooltip[FirstTooltipShown]: Item=%s Source=%s Anchor=%s OverlaySize=(%.1f,%.1f) LocalPos=(%.1f,%.1f)"),
					*GetNameSafe(HoveredItemClass.Get()),
					*GetNameSafe(HoveredSourceWidget.Get()),
					*FormatRect(LastAnchorDesktopRect),
					LastOverlaySize.X,
					LastOverlaySize.Y,
					LastTooltipLocalPos.X,
					LastTooltipLocalPos.Y);
			}
		}
		else
		{
			bPlacementReady = false;
			Overlay->SetRenderOpacity(0.0f);
		}
	}

	bool UpdateTooltipPlacement()
	{
		if (!Overlay.IsValid() || !IsValid(ActiveTooltipWidget) || !LastAnchorDesktopRect.IsValid())
		{
			return false;
		}

		const FGeometry OverlayGeo = Overlay->GetOverlayGeometry();
		const FVector2D OverlaySize = OverlayGeo.GetLocalSize();
		if (OverlaySize.X <= 1.0 || OverlaySize.Y <= 1.0)
		{
			return false;
		}

		const FVector2D AnchorLocalTopLeft = OverlayGeo.AbsoluteToLocal(
			FVector2D(LastAnchorDesktopRect.Left, LastAnchorDesktopRect.Top));
		const FVector2D AnchorLocalBottomRight = OverlayGeo.AbsoluteToLocal(
			FVector2D(LastAnchorDesktopRect.Right, LastAnchorDesktopRect.Bottom));

		// Measure mSizeBox (not root CanvasPanel_0) to avoid the 0.5s 760px mScalingSpacer jump.
		float TooltipWidth = kDefaultTooltipWidth;
		float TooltipHeight = kDefaultTooltipHeight;
		if (const USizeBox* SizeBox = GetObjectProp<USizeBox>(ActiveTooltipWidget, TEXT("mSizeBox")))
		{
			const FVector2D RawDesired = SizeBox->GetDesiredSize();
			const FVector2D ScaleVec = SizeBox->GetRenderTransform().Scale;
			const float ScaleX = FMath::Max(0.25f, static_cast<float>(FMath::Abs(ScaleVec.X)));
			const float ScaleY = FMath::Max(0.25f, static_cast<float>(FMath::Abs(ScaleVec.Y)));
			if (RawDesired.X >= 10.0 && RawDesired.Y >= 10.0)
			{
				TooltipWidth = static_cast<float>(RawDesired.X) * ScaleX;
				TooltipHeight = static_cast<float>(RawDesired.Y) * ScaleY;
			}
		}

		const FHudTooltipPlacementInput Input{
			FHudRect2D{
				static_cast<float>(AnchorLocalTopLeft.X),
				static_cast<float>(AnchorLocalTopLeft.Y),
				static_cast<float>(AnchorLocalBottomRight.X),
				static_cast<float>(AnchorLocalBottomRight.Y),
			},
			TooltipWidth,
			TooltipHeight,
			static_cast<float>(OverlaySize.X),
			static_cast<float>(OverlaySize.Y),
			kTooltipGap,
			kTooltipEdgeMargin,
		};

		const FHudPoint2D LocalPos = FantisFactoryCore::ComputeHudTooltipPosition(Input);
		LastOverlaySize = OverlaySize;
		LastTooltipLocalPos = FVector2D(LocalPos.X, LocalPos.Y);
		Overlay->SetTooltipOffset(LastTooltipLocalPos);
		return true;
	}

	bool bInstalled = false;
	bool bTooltipClassLookupFailed = false;
	bool bLiveDebugEnabled = false;
	bool bLoggedFirstCursorSnapshot = false;
	bool bLoggedFirstTooltipShown = false;
	float LiveDebugCooldown = 0.0f;

	FTSTicker::FDelegateHandle TickerHandle;
	FDelegateHandle WorldCleanupHandle;
	IConsoleObject* DebugCmd = nullptr;

	TSharedPtr<SFFHudTooltipOverlay> Overlay;
	TWeakObjectPtr<UGameViewportClient> AttachedViewport;

	TObjectPtr<UUserWidget> ActiveTooltipWidget = nullptr;
	TObjectPtr<UClass> CachedTooltipWidgetClass = nullptr;

	TWeakObjectPtr<UWidget> HoveredSourceWidget;
	TWeakObjectPtr<UClass> HoveredItemClass;
	FHudRect2D LastAnchorDesktopRect{};
	FVector2D LastTooltipLocalPos = FVector2D::ZeroVector;
	FVector2D LastOverlaySize = FVector2D::ZeroVector;

	TWeakObjectPtr<UWidget> PendingSourceWidget;
	TWeakObjectPtr<UClass> PendingItemClass;
	float PendingHoverElapsed = 0.0f;
	float TooltipFadeElapsed = 0.0f;
	bool bPlacementReady = false;
};

TUniquePtr<FFantisHudTooltipController> GHudTooltipController;
} // namespace

void FFantisHudTooltipPatcher::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	if (!GHudTooltipController)
	{
		GHudTooltipController = MakeUnique<FFantisHudTooltipController>();
	}
	GHudTooltipController->Install();
}

void FFantisHudTooltipPatcher::UninstallRuntimeHooks()
{
	if (GHudTooltipController)
	{
		GHudTooltipController->Uninstall();
		GHudTooltipController.Reset();
	}
}

#else // UE_SERVER

void FFantisHudTooltipPatcher::InstallRuntimeHooks() {}
void FFantisHudTooltipPatcher::UninstallRuntimeHooks() {}

#endif // !UE_SERVER
