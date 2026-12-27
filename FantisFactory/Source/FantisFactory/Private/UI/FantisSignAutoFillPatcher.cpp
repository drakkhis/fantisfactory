#include "UI/FantisSignAutoFillPatcher.h"

#include "CoreGlobals.h"
#include "FantisFactoryModule.h"
#include "Misc/CoreMiscDefines.h"
#include "UI/FantisSignAutoFillCore.h"

#if !UE_SERVER
#include "Blueprint/UserWidget.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/CheckBox.h"
#include "Components/NamedSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "FGIconDatabaseSubsystem.h"
#include "FGIconLibrary.h"
#include "FGSignTypes.h"
#include "GameFramework/PlayerController.h"
#include "Misc/ConfigCacheIni.h"
#include "Patching/NativeHookManager.h"
#include "Resources/FGItemDescriptor.h"
#include "Styling/SlateTypes.h"
#include "UI/FGFilteredMultiLineEditableText.h"
#include "UI/FGGameUI.h"
#include "UI/FGInteractWidget.h"
#include "UI/FGUserWidget.h"
#include "UI/FantisUIThemePatcher.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UnrealType.h"

#include <string>
#include <vector>

namespace
{
constexpr const TCHAR* kSignConfigSection = TEXT("/Script/FantisFactory.SignSettings");
constexpr const TCHAR* kAutoFillOnIconChangeKey = TEXT("bAutoFillTextOnIconChange");

constexpr float kDefaultIconCardHeight = 174.0f;
constexpr float kExpandedIconCardHeight = 248.0f;
constexpr float kIconPreviewSize = 110.0f;
constexpr float kIconPreviewPosX = 10.0f;
constexpr float kDefaultIconPreviewPosY = 44.0f;
constexpr float kIconPreviewPosY = 64.0f;
constexpr int32 kMaxDetachedTicksBeforePrune = 5;

struct FTrackedSignState
{
	TWeakObjectPtr<UUserWidget> IconCard;
	TWeakObjectPtr<UUserWidget> AutoFillButton;
	TWeakObjectPtr<UCheckBox> AutoFillCheckBox;
	TStrongObjectPtr<UFFSignAutoFillButtonHandler> ClickHandler;
	bool bBaselineInitialized = false;
	bool bLoggedInjection = false;
	bool bLoggedMissingContainer = false;
	int32 LastObservedIconID = INDEX_NONE;
	int32 DetachedTicks = 0;

	bool bHasResolvedIconName = false;
	int32 CachedResolvedIconID = INDEX_NONE;
	FString CachedCardIconNameStr;
	FText CachedResolvedName;

	bool bHasSyncedUIState = false;
	bool LastSyncedHasText = false;
	bool LastSyncedEditingAllowed = false;
	bool LastSyncedAutoFillPref = false;
	FString LastSyncedResolvedNameStr;

	void ResetCardState()
	{
		IconCard.Reset();
		AutoFillButton.Reset();
		AutoFillCheckBox.Reset();
		ClickHandler.Reset();
		bBaselineInitialized = false;
		bLoggedInjection = false;
		bLoggedMissingContainer = false;
		LastObservedIconID = INDEX_NONE;
		bHasResolvedIconName = false;
		CachedResolvedIconID = INDEX_NONE;
		CachedCardIconNameStr.Reset();
		CachedResolvedName = FText::GetEmpty();
		bHasSyncedUIState = false;
		LastSyncedHasText = false;
		LastSyncedEditingAllowed = false;
		LastSyncedAutoFillPref = false;
		LastSyncedResolvedNameStr.Reset();
	}
};

FDelegateHandle GSignBaseWidgetConstructAfterHook;
FDelegateHandle GSignInteractInitAfterHook;
FDelegateHandle GSignRequestWidgetAfterHook;
FDelegateHandle GSignWorldCleanupHandle;
FTSTicker::FDelegateHandle GSignSyncTickerHandle;
TMap<TWeakObjectPtr<UFGInteractWidget>, FTrackedSignState> GActiveSignWidgets;

bool GAutoFillPrefLoaded = false;
bool GAutoFillOnIconChange = false;

bool LoadAutoFillOnIconChangePref()
{
	if (!GAutoFillPrefLoaded)
	{
		GAutoFillPrefLoaded = true;
		GAutoFillOnIconChange = false;
		if (GConfig)
		{
			bool bStored = false;
			if (GConfig->GetBool(kSignConfigSection, kAutoFillOnIconChangeKey, bStored, GGameUserSettingsIni))
			{
				GAutoFillOnIconChange = bStored;
			}
		}
	}
	return GAutoFillOnIconChange;
}

void SaveAutoFillOnIconChangePref(const bool bEnabled)
{
	GAutoFillPrefLoaded = true;
	GAutoFillOnIconChange = bEnabled;
	if (GConfig)
	{
		GConfig->SetBool(kSignConfigSection, kAutoFillOnIconChangeKey, bEnabled, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
}

std::string FStringToUtf8Std(const FString& InStr)
{
	const FTCHARToUTF8 Utf8(*InStr);
	return std::string(Utf8.Get(), static_cast<size_t>(Utf8.Length()));
}

FString Utf8StdToFString(const std::string& InStr)
{
	return FString(UTF8_TO_TCHAR(InStr.c_str()));
}

UObject* GetObjectPropertyValue(UObject* Target, const FName PropName)
{
	if (!IsValid(Target))
	{
		return nullptr;
	}
	const FObjectPropertyBase* ObjProp = FindFProperty<FObjectPropertyBase>(Target->GetClass(), PropName);
	if (!ObjProp)
	{
		return nullptr;
	}
	return ObjProp->GetObjectPropertyValue_InContainer(Target);
}

bool GetStringPropertyValue(UObject* Target, const FName PropName, FString& OutValue)
{
	if (!IsValid(Target))
	{
		return false;
	}
	const FStrProperty* StrProp = FindFProperty<FStrProperty>(Target->GetClass(), PropName);
	if (!StrProp)
	{
		return false;
	}
	OutValue = StrProp->GetPropertyValue_InContainer(Target);
	return true;
}

bool GetIntPropertyValue(UObject* Target, const FName PropName, int32& OutValue)
{
	if (!IsValid(Target))
	{
		return false;
	}
	const FIntProperty* IntProp = FindFProperty<FIntProperty>(Target->GetClass(), PropName);
	if (!IntProp)
	{
		return false;
	}
	OutValue = IntProp->GetPropertyValue_InContainer(Target);
	return true;
}

bool GetTextPropertyValue(UObject* Target, const FName PropName, FText& OutValue)
{
	if (!IsValid(Target))
	{
		return false;
	}
	const FTextProperty* TextProp = FindFProperty<FTextProperty>(Target->GetClass(), PropName);
	if (!TextProp)
	{
		return false;
	}
	OutValue = TextProp->GetPropertyValue_InContainer(Target);
	return true;
}

bool SetTextPropertyValue(UObject* Target, const FName PropName, const FText& InValue)
{
	if (!IsValid(Target))
	{
		return false;
	}
	const FTextProperty* TextProp = FindFProperty<FTextProperty>(Target->GetClass(), PropName);
	if (!TextProp)
	{
		return false;
	}
	TextProp->SetPropertyValue_InContainer(Target, InValue);
	return true;
}

bool SetBoolPropertyValue(UObject* Target, const FName PropName, const bool bInValue)
{
	if (!IsValid(Target))
	{
		return false;
	}
	const FBoolProperty* BoolProp = FindFProperty<FBoolProperty>(Target->GetClass(), PropName);
	if (!BoolProp)
	{
		return false;
	}
	BoolProp->SetPropertyValue_InContainer(Target, bInValue);
	return true;
}

bool IsSignWidgetMounted(const UUserWidget* Widget)
{
	if (!IsValid(Widget))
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

bool CallSingleFTextFunction(UObject* Target, const FName FuncName, const FText& Arg)
{
	if (!IsValid(Target))
	{
		return false;
	}
	UFunction* Func = Target->FindFunction(FuncName);
	if (!Func)
	{
		return false;
	}

	TArray<uint8> ParmsBuf;
	ParmsBuf.SetNumZeroed(FMath::Max<int32>(Func->ParmsSize, 1));
	uint8* ParmsPtr = ParmsBuf.GetData();

	bool bCopiedArg = false;
	for (TFieldIterator<FProperty> It(Func); It; ++It)
	{
		FProperty* Prop = *It;
		if (!Prop->HasAnyPropertyFlags(CPF_Parm))
		{
			continue;
		}
		Prop->InitializeValue_InContainer(ParmsPtr);
		if (!bCopiedArg && !Prop->HasAnyPropertyFlags(CPF_ReturnParm))
		{
			if (const FTextProperty* TextProp = CastField<FTextProperty>(Prop))
			{
				TextProp->SetPropertyValue_InContainer(ParmsPtr, Arg);
				bCopiedArg = true;
			}
		}
	}

	if (bCopiedArg)
	{
		Target->ProcessEvent(Func, ParmsPtr);
	}

	for (TFieldIterator<FProperty> It(Func); It; ++It)
	{
		FProperty* Prop = *It;
		if (Prop->HasAnyPropertyFlags(CPF_Parm))
		{
			Prop->DestroyValue_InContainer(ParmsPtr);
		}
	}
	return bCopiedArg;
}

bool CallSingleBoolFunction(UObject* Target, const FName FuncName, const bool Arg)
{
	if (!IsValid(Target))
	{
		return false;
	}
	UFunction* Func = Target->FindFunction(FuncName);
	if (!Func)
	{
		return false;
	}

	TArray<uint8> ParmsBuf;
	ParmsBuf.SetNumZeroed(FMath::Max<int32>(Func->ParmsSize, 1));
	uint8* ParmsPtr = ParmsBuf.GetData();

	bool bCopiedArg = false;
	for (TFieldIterator<FProperty> It(Func); It; ++It)
	{
		FProperty* Prop = *It;
		if (!Prop->HasAnyPropertyFlags(CPF_Parm))
		{
			continue;
		}
		Prop->InitializeValue_InContainer(ParmsPtr);
		if (!bCopiedArg && !Prop->HasAnyPropertyFlags(CPF_ReturnParm))
		{
			if (const FBoolProperty* BoolProp = CastField<FBoolProperty>(Prop))
			{
				BoolProp->SetPropertyValue_InContainer(ParmsPtr, Arg);
				bCopiedArg = true;
			}
		}
	}

	if (bCopiedArg)
	{
		Target->ProcessEvent(Func, ParmsPtr);
	}

	for (TFieldIterator<FProperty> It(Func); It; ++It)
	{
		FProperty* Prop = *It;
		if (Prop->HasAnyPropertyFlags(CPF_Parm))
		{
			Prop->DestroyValue_InContainer(ParmsPtr);
		}
	}
	return bCopiedArg;
}

void ReadSignWidgetMap(
	UObject* SignWidget,
	const FName PropName,
	TArray<TPair<FString, UUserWidget*>>& OutEntries)
{
	OutEntries.Reset();
	if (!IsValid(SignWidget))
	{
		return;
	}

	const FMapProperty* MapProp = FindFProperty<FMapProperty>(SignWidget->GetClass(), PropName);
	if (!MapProp)
	{
		return;
	}

	const FStrProperty* KeyStrProp = CastField<FStrProperty>(MapProp->KeyProp);
	const FObjectPropertyBase* ValObjProp = CastField<FObjectPropertyBase>(MapProp->ValueProp);
	if (!KeyStrProp || !ValObjProp)
	{
		return;
	}

	const void* MapPtr = MapProp->ContainerPtrToValuePtr<void>(SignWidget);
	FScriptMapHelper MapHelper(MapProp, MapPtr);
	for (int32 SparseIdx = 0; SparseIdx < MapHelper.GetMaxIndex(); ++SparseIdx)
	{
		if (!MapHelper.IsValidIndex(SparseIdx))
		{
			continue;
		}
		const FString Key = KeyStrProp->GetPropertyValue(MapHelper.GetKeyPtr(SparseIdx));
		UUserWidget* WidgetVal = Cast<UUserWidget>(ValObjProp->GetObjectPropertyValue(MapHelper.GetValuePtr(SparseIdx)));
		if (IsValid(WidgetVal))
		{
			OutEntries.Emplace(Key, WidgetVal);
		}
	}
}

void ReadIconCardInfo(
	UUserWidget* IconCard,
	FString& OutIconKey,
	int32& OutIconID,
	FText& OutIconName)
{
	OutIconKey.Reset();
	OutIconID = INDEX_NONE;
	OutIconName = FText::GetEmpty();

	if (!IsValid(IconCard))
	{
		return;
	}

	GetStringPropertyValue(IconCard, TEXT("mIconKey"), OutIconKey);
	GetIntPropertyValue(IconCard, TEXT("mIconID"), OutIconID);
	GetTextPropertyValue(IconCard, TEXT("mIconName"), OutIconName);
}

void ReadCurrentIconIDAndCardName(
	UFGInteractWidget* SignWidget,
	UUserWidget* IconCard,
	int32& OutIconID,
	FText& OutCardIconName)
{
	FString IconKey;
	OutIconID = INDEX_NONE;
	OutCardIconName = FText::GetEmpty();
	ReadIconCardInfo(IconCard, IconKey, OutIconID, OutCardIconName);

	// Fallback to mSignData.IconElementData if the card's mIconID wasn't populated yet.
	if (OutIconID == INDEX_NONE && IsValid(SignWidget) && !IconKey.IsEmpty())
	{
		if (const FStructProperty* SignDataProp = FindFProperty<FStructProperty>(SignWidget->GetClass(), TEXT("mSignData")))
		{
			if (SignDataProp->Struct == FPrefabSignData::StaticStruct())
			{
				const FPrefabSignData* SignData = SignDataProp->ContainerPtrToValuePtr<FPrefabSignData>(SignWidget);
				if (SignData)
				{
					if (const int32* FoundID = SignData->IconElementData.Find(IconKey))
					{
						OutIconID = *FoundID;
					}
				}
			}
		}
	}
}

FText ResolveLiveIconDisplayName(
	UWorld* World,
	UFGInteractWidget* SignWidget,
	UUserWidget* IconCard,
	int32& OutIconID)
{
	int32 IconID = INDEX_NONE;
	FText CardIconName;
	ReadCurrentIconIDAndCardName(SignWidget, IconCard, IconID, CardIconName);
	OutIconID = IconID;

	FText DescriptorDisplayName;
	FText IconDataName;
	bool bDisplayNameOverride = false;

	if (IconID != INDEX_NONE && IsValid(World))
	{
		if (AFGIconDatabaseSubsystem* IconDb = AFGIconDatabaseSubsystem::Get(World))
		{
			FIconData IconData;
			if (IconDb->GetIconDataForIconID(IconID, IconData))
			{
				bDisplayNameOverride = IconData.DisplayNameOverride;
				IconDataName = UFGIconLibrary::GetIconNameFromIconData(IconData);

				if (!IconData.DisplayNameOverride && !IconData.ItemDescriptor.IsNull())
				{
					UClass* DescClass = IconData.ItemDescriptor.Get();
					if (!DescClass)
					{
						DescClass = IconData.ItemDescriptor.LoadSynchronous();
					}
					if (IsValid(DescClass) && DescClass->IsChildOf(UFGItemDescriptor::StaticClass()))
					{
						DescriptorDisplayName = UFGItemDescriptor::GetItemName(TSubclassOf<UFGItemDescriptor>(DescClass));
					}
				}
			}
		}
	}

	const std::string ResolvedUtf8 = FantisFactorySignUI::ResolveAutoFillText(
		FStringToUtf8Std(DescriptorDisplayName.ToString()),
		FStringToUtf8Std(IconDataName.ToString()),
		FStringToUtf8Std(CardIconName.ToString()),
		bDisplayNameOverride);

	if (ResolvedUtf8.empty())
	{
		return FText::GetEmpty();
	}

	// Return FText preserving localization if an input matched cleanly, otherwise trimmed text.
	const FString ResolvedStr = Utf8StdToFString(ResolvedUtf8);
	if (!bDisplayNameOverride && DescriptorDisplayName.ToString().TrimStartAndEnd() == ResolvedStr)
	{
		return DescriptorDisplayName;
	}
	if (IconDataName.ToString().TrimStartAndEnd() == ResolvedStr)
	{
		return IconDataName;
	}
	if (CardIconName.ToString().TrimStartAndEnd() == ResolvedStr)
	{
		return CardIconName;
	}
	return FText::FromString(ResolvedStr);
}

UUserWidget* FindPrimaryIconCardWidget(UFGInteractWidget* SignWidget, FString* OutIconKey = nullptr)
{
	TArray<TPair<FString, UUserWidget*>> Entries;
	ReadSignWidgetMap(SignWidget, TEXT("mImageSettings"), Entries);
	if (Entries.IsEmpty())
	{
		return nullptr;
	}

	std::vector<std::string> Keys;
	Keys.reserve(static_cast<size_t>(Entries.Num()));
	for (const TPair<FString, UUserWidget*>& Pair : Entries)
	{
		Keys.push_back(FStringToUtf8Std(Pair.Key));
	}

	const std::string ChosenKeyUtf8 = FantisFactorySignUI::SelectPrimaryIconKey(Keys);
	if (ChosenKeyUtf8.empty())
	{
		return nullptr;
	}

	const FString ChosenKey = Utf8StdToFString(ChosenKeyUtf8);
	for (const TPair<FString, UUserWidget*>& Pair : Entries)
	{
		if (Pair.Key.Equals(ChosenKey, ESearchCase::IgnoreCase))
		{
			if (OutIconKey)
			{
				*OutIconKey = Pair.Key;
			}
			return Pair.Value;
		}
	}
	return nullptr;
}

UUserWidget* FindTargetTextFieldWidget(UFGInteractWidget* SignWidget, FString* OutTextKey = nullptr)
{
	TArray<TPair<FString, UUserWidget*>> Entries;
	ReadSignWidgetMap(SignWidget, TEXT("mTextSettings"), Entries);
	if (Entries.IsEmpty())
	{
		return nullptr;
	}

	std::vector<std::string> Keys;
	Keys.reserve(static_cast<size_t>(Entries.Num()));
	for (const TPair<FString, UUserWidget*>& Pair : Entries)
	{
		Keys.push_back(FStringToUtf8Std(Pair.Key));
	}

	const std::string ChosenKeyUtf8 = FantisFactorySignUI::SelectTargetTextKey(Keys);
	if (ChosenKeyUtf8.empty())
	{
		return nullptr;
	}

	const FString ChosenKey = Utf8StdToFString(ChosenKeyUtf8);
	for (const TPair<FString, UUserWidget*>& Pair : Entries)
	{
		if (Pair.Key.Equals(ChosenKey, ESearchCase::IgnoreCase))
		{
			if (OutTextKey)
			{
				*OutTextKey = Pair.Key;
			}
			return Pair.Value;
		}
	}
	return nullptr;
}

bool IsSignTextEditingAllowed(UUserWidget* TextFieldCard)
{
	if (!IsValid(TextFieldCard) || !TextFieldCard->GetIsEnabled())
	{
		return false;
	}
	if (UFGFilteredMultiLineEditableText* TextField = Cast<UFGFilteredMultiLineEditableText>(GetObjectPropertyValue(TextFieldCard, TEXT("mTextField"))))
	{
		return TextField->GetIsEnabled();
	}
	return true;
}

void ApplyAutoFillToSign(UFGInteractWidget* SignWidget, UUserWidget* IconCard)
{
	if (!IsValid(SignWidget) || !IsValid(IconCard))
	{
		return;
	}

	int32 IconID = INDEX_NONE;
	const FText FillText = ResolveLiveIconDisplayName(SignWidget->GetWorld(), SignWidget, IconCard, IconID);
	if (FillText.IsEmpty())
	{
		return;
	}

	UUserWidget* TargetTextCard = FindTargetTextFieldWidget(SignWidget);
	if (!IsValid(TargetTextCard) || !IsSignTextEditingAllowed(TargetTextCard))
	{
		return;
	}

	UFGFilteredMultiLineEditableText* TextField = Cast<UFGFilteredMultiLineEditableText>(
		GetObjectPropertyValue(TargetTextCard, TEXT("mTextField")));

	if (IsValid(TextField))
	{
		TextField->InitializeFilteredText(FillText);
	}

	CallSingleFTextFunction(TargetTextCard, TEXT("SetText"), FillText);

	if (IsValid(TextField) && !TextField->GetUnvalidatedText().EqualTo(FillText))
	{
		TextField->SetText(FillText);
	}

	CallSingleFTextFunction(SignWidget, TEXT("OnTextSettingChanged"), FillText);
}

FCheckBoxStyle BuildVanillaSignCheckBoxStyle()
{
	FCheckBoxStyle Style;
	Style.CheckBoxType = ESlateCheckBoxType::CheckBox;
	Style.Padding = FMargin(6.0f, 0.0f, 0.0f, 0.0f);

	auto MakeBoxBrush = [](const FLinearColor& FillColor, const FLinearColor& OutlineColor) -> FSlateBrush
	{
		FSlateRoundedBoxBrush Rounded(FillColor, 3.0f, OutlineColor, 1.5f);
		FSlateBrush Brush = Rounded;
		Brush.ImageSize = FVector2D(18.0f, 18.0f);
		return Brush;
	};

	const FLinearColor DarkBg(0.06f, 0.07f, 0.09f, 0.95f);
	const FLinearColor DarkHoverBg(0.12f, 0.14f, 0.18f, 0.98f);
	const FLinearColor SubtleBorder(0.42f, 0.45f, 0.50f, 0.90f);
	const FLinearColor OrangeFill(0.90f, 0.47f, 0.08f, 1.0f);
	const FLinearColor OrangeHover(0.98f, 0.58f, 0.14f, 1.0f);
	const FLinearColor OrangePressed(0.75f, 0.36f, 0.05f, 1.0f);
	const FLinearColor BrightBorder(1.0f, 0.78f, 0.45f, 1.0f);

	Style.SetUncheckedImage(MakeBoxBrush(DarkBg, SubtleBorder));
	Style.SetUncheckedHoveredImage(MakeBoxBrush(DarkHoverBg, OrangeFill));
	Style.SetUncheckedPressedImage(MakeBoxBrush(DarkBg, OrangePressed));
	Style.SetCheckedImage(MakeBoxBrush(OrangeFill, BrightBorder));
	Style.SetCheckedHoveredImage(MakeBoxBrush(OrangeHover, BrightBorder));
	Style.SetCheckedPressedImage(MakeBoxBrush(OrangePressed, SubtleBorder));
	Style.SetUndeterminedImage(MakeBoxBrush(DarkHoverBg, SubtleBorder));
	Style.SetUndeterminedHoveredImage(MakeBoxBrush(DarkHoverBg, OrangeFill));
	Style.SetUndeterminedPressedImage(MakeBoxBrush(DarkBg, OrangePressed));
	return Style;
}

void SyncSignWidget(UFGInteractWidget* SignWidget, FTrackedSignState& State)
{
	if (!IsValid(SignWidget))
	{
		return;
	}

	FString PrimaryIconKey;
	UUserWidget* PrimaryIconCard = FindPrimaryIconCardWidget(SignWidget, &PrimaryIconKey);
	if (!IsValid(PrimaryIconCard))
	{
		State.ResetCardState();
		return;
	}

	// If GenerateSettings() rebuilt the settings cards (open, layout switch, paste, revert),
	// reset our cached handles and re-initialize the baseline without clobbering text.
	if (State.IconCard.Get() != PrimaryIconCard)
	{
		State.ResetCardState();
		State.IconCard = PrimaryIconCard;
	}

	UUserWidget* Container = Cast<UUserWidget>(GetObjectPropertyValue(PrimaryIconCard, TEXT("BPW_SignSettingContainer")));
	if (!IsValid(Container))
	{
		if (!State.bLoggedMissingContainer)
		{
			State.bLoggedMissingContainer = true;
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFantisSignAutoFillPatcher: Missing BPW_SignSettingContainer on %s."),
				*PrimaryIconCard->GetName());
		}
		return;
	}

	USizeBox* SizeBox = Cast<USizeBox>(GetObjectPropertyValue(Container, TEXT("mSizeBox")));
	UNamedSlot* PreviewSlotWidget = Cast<UNamedSlot>(GetObjectPropertyValue(Container, TEXT("mPreview")));
	UVerticalBox* DescContainer = Cast<UVerticalBox>(GetObjectPropertyValue(Container, TEXT("mDescriptionContainer")));
	UTextBlock* DescLabel = Cast<UTextBlock>(GetObjectPropertyValue(Container, TEXT("mDescriptionObject")));
	UUserWidget* SelectImageBtn = Cast<UUserWidget>(GetObjectPropertyValue(Container, TEXT("mButton")));

	if (!IsValid(DescContainer) || !IsValid(SelectImageBtn))
	{
		if (!State.bLoggedMissingContainer)
		{
			State.bLoggedMissingContainer = true;
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFantisSignAutoFillPatcher: Missing mDescriptionContainer (%s) or mButton (%s) on %s."),
				IsValid(DescContainer) ? TEXT("ok") : TEXT("null"),
				IsValid(SelectImageBtn) ? TEXT("ok") : TEXT("null"),
				*Container->GetName());
		}
		return;
	}

	const bool bAutoFillPref = LoadAutoFillOnIconChangePref();

	if (!State.AutoFillButton.IsValid())
	{
		UUserWidget* AutoBtn = nullptr;
		if (APlayerController* OwningPC = SignWidget->GetOwningPlayer())
		{
			AutoBtn = CreateWidget<UUserWidget>(OwningPC, SelectImageBtn->GetClass());
		}
		else if (UWorld* World = SignWidget->GetWorld())
		{
			AutoBtn = CreateWidget<UUserWidget>(World, SelectImageBtn->GetClass());
		}

		if (IsValid(AutoBtn))
		{
			const FText ButtonLabel = NSLOCTEXT("FantisFactory", "SignAutoFillTextBtn", "Auto Fill Text");

			// Set properties BEFORE adding to the VerticalBox so Widget_StandardButton_C::PreConstruct/Construct
			// initializes with our exact label and hidden icon rather than resetting to "Button".
			SetBoolPropertyValue(AutoBtn, TEXT("mHideIcon"), true);
			SetTextPropertyValue(AutoBtn, TEXT("mText"), ButtonLabel);

			UFFSignAutoFillButtonHandler* Handler = NewObject<UFFSignAutoFillButtonHandler>(AutoBtn);
			Handler->SignInteractWidget = SignWidget;
			Handler->IconCardWidget = PrimaryIconCard;

			if (const FMulticastInlineDelegateProperty* OnClickedProp =
				FindFProperty<FMulticastInlineDelegateProperty>(AutoBtn->GetClass(), TEXT("OnClicked")))
			{
				FScriptDelegate ClickDel;
				ClickDel.BindUFunction(Handler, GET_FUNCTION_NAME_CHECKED(UFFSignAutoFillButtonHandler, HandleAutoFillClicked));
				OnClickedProp->AddDelegate(
					ClickDel,
					AutoBtn,
					OnClickedProp->ContainerPtrToValuePtr<void>(AutoBtn));
			}

			if (UVerticalBoxSlot* BtnSlot = DescContainer->AddChildToVerticalBox(AutoBtn))
			{
				BtnSlot->SetPadding(FMargin(0.0f, 4.0f, 0.0f, 0.0f));
				BtnSlot->SetHorizontalAlignment(HAlign_Fill);
			}

			// Re-apply after Construct has run so the rendered text/icon state is guaranteed synced.
			CallSingleBoolFunction(AutoBtn, TEXT("Set Hide Icon"), true);
			CallSingleFTextFunction(AutoBtn, TEXT("SetText"), ButtonLabel);

			UCheckBox* CheckBox = NewObject<UCheckBox>(Container);
			if (IsValid(CheckBox))
			{
				CheckBox->SetWidgetStyle(BuildVanillaSignCheckBoxStyle());
				CheckBox->SetIsChecked(bAutoFillPref);
				CheckBox->OnCheckStateChanged.AddDynamic(
					Handler,
					&UFFSignAutoFillButtonHandler::HandleAutoFillCheckChanged);
				CheckBox->SetToolTipText(NSLOCTEXT(
					"FantisFactory",
					"SignAutoFillCheckTooltip",
					"Automatically fill the sign's text with the item name whenever you pick a new icon."));

				UTextBlock* CheckLabel = NewObject<UTextBlock>(CheckBox);
				if (IsValid(CheckLabel))
				{
					CheckLabel->SetText(NSLOCTEXT(
						"FantisFactory",
						"SignAutoFillCheckLabel",
						"Auto-fill on icon change"));
					if (IsValid(DescLabel))
					{
						FSlateFontInfo FontInfo = DescLabel->GetFont();
						FontInfo.Size = FMath::Clamp<float>(FontInfo.Size - 2.0f, 10.0f, 12.0f);
						CheckLabel->SetFont(FontInfo);
						CheckLabel->SetColorAndOpacity(DescLabel->GetColorAndOpacity());
					}
					CheckBox->SetContent(CheckLabel);
				}

				if (UVerticalBoxSlot* CheckSlot = DescContainer->AddChildToVerticalBox(CheckBox))
				{
					CheckSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));
					CheckSlot->SetHorizontalAlignment(HAlign_Left);
				}
			}

			State.AutoFillButton = AutoBtn;
			State.AutoFillCheckBox = CheckBox;
			State.ClickHandler.Reset(Handler);
			State.bHasSyncedUIState = false;

			// Ensure active Magical Steampunk Wood UI immediately themes the newly injected widgets.
			FFantisUIThemePatcher::RefreshWidgetTheme(Container);
			FFantisUIThemePatcher::RefreshWidgetTheme(AutoBtn);

			if (!State.bLoggedInjection)
			{
				State.bLoggedInjection = true;
				const bool bHasTextNow = IsValid(FindTargetTextFieldWidget(SignWidget));
				UE_LOG(LogFantisFactory, Log,
					TEXT("FFantisSignAutoFillPatcher: Injected Auto Fill Text button & checkbox into %s (IconKey=%s, HasTextField=%s)."),
					*SignWidget->GetName(),
					*PrimaryIconKey,
					bHasTextNow ? TEXT("true") : TEXT("false"));
			}
		}
	}

	UUserWidget* AutoBtn = State.AutoFillButton.Get();
	UCheckBox* CheckBox = State.AutoFillCheckBox.Get();

	UUserWidget* TargetTextCard = FindTargetTextFieldWidget(SignWidget);
	const bool bHasTextField = IsValid(TargetTextCard);
	const bool bEditingAllowed = bHasTextField && IsSignTextEditingAllowed(TargetTextCard);

	int32 CurrentIconID = INDEX_NONE;
	FText CardIconName;
	ReadCurrentIconIDAndCardName(SignWidget, PrimaryIconCard, CurrentIconID, CardIconName);
	const FString CardIconNameStr = CardIconName.ToString();

	if (!State.bHasResolvedIconName
		|| CurrentIconID != State.CachedResolvedIconID
		|| CardIconNameStr != State.CachedCardIconNameStr)
	{
		int32 ResolvedID = INDEX_NONE;
		State.CachedResolvedName = ResolveLiveIconDisplayName(
			SignWidget->GetWorld(),
			SignWidget,
			PrimaryIconCard,
			ResolvedID);
		State.CachedResolvedIconID = CurrentIconID;
		State.CachedCardIconNameStr = CardIconNameStr;
		State.bHasResolvedIconName = true;
	}

	const FText& ResolvedName = State.CachedResolvedName;
	const FString ResolvedNameStr = ResolvedName.ToString();

	const bool bNeedUIRefresh = !State.bHasSyncedUIState
		|| State.LastSyncedHasText != bHasTextField
		|| State.LastSyncedEditingAllowed != bEditingAllowed
		|| State.LastSyncedAutoFillPref != bAutoFillPref
		|| State.LastSyncedResolvedNameStr != ResolvedNameStr;

	if (bNeedUIRefresh)
	{
		if (!bHasTextField)
		{
			if (IsValid(AutoBtn))
			{
				AutoBtn->SetVisibility(ESlateVisibility::Collapsed);
			}
			if (IsValid(CheckBox))
			{
				CheckBox->SetVisibility(ESlateVisibility::Collapsed);
			}
			if (IsValid(SizeBox))
			{
				SizeBox->SetHeightOverride(kDefaultIconCardHeight);
			}
			if (IsValid(PreviewSlotWidget))
			{
				if (UCanvasPanelSlot* PreviewCanvasSlot = Cast<UCanvasPanelSlot>(PreviewSlotWidget->Slot))
				{
					PreviewCanvasSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
					PreviewCanvasSlot->SetPosition(FVector2D(kIconPreviewPosX, kDefaultIconPreviewPosY));
					PreviewCanvasSlot->SetSize(FVector2D(kIconPreviewSize, kIconPreviewSize));
				}
			}
		}
		else
		{
			if (IsValid(AutoBtn))
			{
				AutoBtn->SetVisibility(ESlateVisibility::Visible);
				const bool bCanFill = bEditingAllowed && !ResolvedName.IsEmpty();
				CallSingleBoolFunction(AutoBtn, TEXT("SetIsDisabled"), !bCanFill);

				if (bCanFill)
				{
					AutoBtn->SetToolTipText(FText::Format(
						NSLOCTEXT("FantisFactory", "SignAutoFillBtnTooltipReady", "Fill sign text with: {0}"),
						ResolvedName));
				}
				else if (!bEditingAllowed)
				{
					AutoBtn->SetToolTipText(NSLOCTEXT(
						"FantisFactory",
						"SignAutoFillBtnTooltipRestricted",
						"Sign text editing is disabled."));
				}
				else
				{
					AutoBtn->SetToolTipText(NSLOCTEXT(
						"FantisFactory",
						"SignAutoFillBtnTooltipEmpty",
						"Select an item or icon first."));
				}
			}

			if (IsValid(CheckBox))
			{
				CheckBox->SetVisibility(ESlateVisibility::Visible);
				if (CheckBox->IsChecked() != bAutoFillPref)
				{
					CheckBox->SetIsChecked(bAutoFillPref);
				}
				CheckBox->SetIsEnabled(bEditingAllowed);
			}

			if (IsValid(SizeBox))
			{
				SizeBox->SetHeightOverride(kExpandedIconCardHeight);
			}

			// Pin mPreview to a fixed 110x110 square so expanding mSizeBox does not stretch mIconObject.
			if (IsValid(PreviewSlotWidget))
			{
				if (UCanvasPanelSlot* PreviewCanvasSlot = Cast<UCanvasPanelSlot>(PreviewSlotWidget->Slot))
				{
					PreviewCanvasSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
					PreviewCanvasSlot->SetPosition(FVector2D(kIconPreviewPosX, kIconPreviewPosY));
					PreviewCanvasSlot->SetSize(FVector2D(kIconPreviewSize, kIconPreviewSize));
				}
			}
		}

		State.bHasSyncedUIState = true;
		State.LastSyncedHasText = bHasTextField;
		State.LastSyncedEditingAllowed = bEditingAllowed;
		State.LastSyncedAutoFillPref = bAutoFillPref;
		State.LastSyncedResolvedNameStr = ResolvedNameStr;
	}

	if (!State.bBaselineInitialized)
	{
		State.LastObservedIconID = CurrentIconID;
		State.bBaselineInitialized = true;
	}
	else if (FantisFactorySignUI::ShouldTriggerAutoFillOnIconChange(
		bAutoFillPref,
		State.bBaselineInitialized,
		State.LastObservedIconID,
		CurrentIconID,
		bHasTextField,
		!ResolvedName.IsEmpty(),
		bEditingAllowed))
	{
		State.LastObservedIconID = CurrentIconID;
		ApplyAutoFillToSign(SignWidget, PrimaryIconCard);
	}
	else if (State.LastObservedIconID != CurrentIconID)
	{
		State.LastObservedIconID = CurrentIconID;
	}
}

bool OnSignSyncTick(float /*DeltaTime*/)
{
	if (GActiveSignWidgets.IsEmpty())
	{
		GSignSyncTickerHandle.Reset();
		return false;
	}

	for (auto It = GActiveSignWidgets.CreateIterator(); It; ++It)
	{
		UFGInteractWidget* SignWidget = It.Key().Get();
		if (!IsValid(SignWidget))
		{
			It.RemoveCurrent();
			continue;
		}
		FTrackedSignState& State = It.Value();
		if (!IsSignWidgetMounted(SignWidget))
		{
			++State.DetachedTicks;
			if (State.DetachedTicks >= kMaxDetachedTicksBeforePrune)
			{
				It.RemoveCurrent();
			}
			continue;
		}
		State.DetachedTicks = 0;
		SyncSignWidget(SignWidget, State);
	}

	if (GActiveSignWidgets.IsEmpty())
	{
		GSignSyncTickerHandle.Reset();
		return false;
	}
	return true;
}

void EnsureSignSyncTickerRunning()
{
	if (!GSignSyncTickerHandle.IsValid() && !GActiveSignWidgets.IsEmpty())
	{
		GSignSyncTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateStatic(&OnSignSyncTick),
			0.10f);
	}
}

void TrackSignInteractWidget(UFGInteractWidget* SignWidget)
{
	if (!IsValid(SignWidget) || !SignWidget->GetClass())
	{
		return;
	}
	const FString ClassName = SignWidget->GetClass()->GetName();
	if (!FantisFactorySignUI::IsSignInteractWidgetClassName(FStringToUtf8Std(ClassName)))
	{
		return;
	}
	FTrackedSignState& State = GActiveSignWidgets.FindOrAdd(SignWidget);
	State.DetachedTicks = 0;
	SyncSignWidget(SignWidget, State);
	EnsureSignSyncTickerRunning();
}

void OnSignWorldCleanup(UWorld* /*World*/, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	GActiveSignWidgets.Empty();
	if (GSignSyncTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GSignSyncTickerHandle);
		GSignSyncTickerHandle.Reset();
	}
}
} // namespace
#endif // !UE_SERVER

void UFFSignAutoFillButtonHandler::HandleAutoFillClicked()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	UFGInteractWidget* SignWidget = SignInteractWidget.Get();
	UUserWidget* IconCard = IconCardWidget.Get();
	if (IsValid(SignWidget) && IsValid(IconCard))
	{
		ApplyAutoFillToSign(SignWidget, IconCard);
	}
#endif
}

void UFFSignAutoFillButtonHandler::HandleAutoFillCheckChanged(const bool bIsChecked)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	SaveAutoFillOnIconChangePref(bIsChecked);

	for (auto& Pair : GActiveSignWidgets)
	{
		if (UCheckBox* Check = Pair.Value.AutoFillCheckBox.Get(); IsValid(Check))
		{
			if (Check->IsChecked() != bIsChecked)
			{
				Check->SetIsChecked(bIsChecked);
			}
		}
	}
#else
	(void)bIsChecked;
#endif
}

void FFantisSignAutoFillPatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	LoadAutoFillOnIconChangePref();

	if (!GSignBaseWidgetConstructAfterHook.IsValid())
	{
		GSignBaseWidgetConstructAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGBaseWidget,
			NativeConstruct,
			[](UFGBaseWidget* Self)
			{
				if (UFGInteractWidget* InteractW = Cast<UFGInteractWidget>(Self))
				{
					TrackSignInteractWidget(InteractW);
				}
			});
	}

	if (!GSignInteractInitAfterHook.IsValid())
	{
		GSignInteractInitAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGInteractWidget,
			Native_Init,
			[](UFGInteractWidget* Self)
			{
				TrackSignInteractWidget(Self);
			});
	}

	if (!GSignRequestWidgetAfterHook.IsValid())
	{
		GSignRequestWidgetAfterHook = SUBSCRIBE_UOBJECT_METHOD_AFTER(
			UFGGameUI,
			RequestWidget,
			[](UUserWidget* const& Result, UFGGameUI* /*Self*/, TSubclassOf<UUserWidget> /*WidgetClass*/)
			{
				if (UFGInteractWidget* InteractW = Cast<UFGInteractWidget>(Result))
				{
					TrackSignInteractWidget(InteractW);
				}
			});
	}

	if (!GSignWorldCleanupHandle.IsValid())
	{
		GSignWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&OnSignWorldCleanup);
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisSignAutoFillPatcher: Installed Sign Configure HUD Auto-Fill hooks (AutoFillOnIconChange=%s)."),
		GAutoFillOnIconChange ? TEXT("true") : TEXT("false"));
#endif
}

void FFantisSignAutoFillPatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GSignRequestWidgetAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGGameUI, RequestWidget, GSignRequestWidgetAfterHook);
		GSignRequestWidgetAfterHook.Reset();
	}
	if (GSignInteractInitAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGInteractWidget, Native_Init, GSignInteractInitAfterHook);
		GSignInteractInitAfterHook.Reset();
	}
	if (GSignBaseWidgetConstructAfterHook.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UFGBaseWidget, NativeConstruct, GSignBaseWidgetConstructAfterHook);
		GSignBaseWidgetConstructAfterHook.Reset();
	}
	if (GSignWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GSignWorldCleanupHandle);
		GSignWorldCleanupHandle.Reset();
	}
	if (GSignSyncTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GSignSyncTickerHandle);
		GSignSyncTickerHandle.Reset();
	}
	GActiveSignWidgets.Empty();
	GAutoFillPrefLoaded = false;
	GAutoFillOnIconChange = false;
#endif
}
