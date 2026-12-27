#include "UI/FantisSignAutoFillCore.h"

#include <cassert>
#include <iostream>
#include <string>
#include <vector>

using namespace FantisFactorySignUI;

int main()
{
	// 1. Class matching
	assert(IsSignInteractWidgetClassName("BPW_SignInteractWidget_C"));
	assert(IsSignInteractWidgetClassName("bpw_signinteractwidget_c"));
	assert(IsSignInteractWidgetClassName("/Game/FactoryGame/Interface/UI/InGame/Signs/BPW_SignInteractWidget.BPW_SignInteractWidget_C"));
	assert(!IsSignInteractWidgetClassName("BPW_SignSetting_Icon_C"));
	assert(!IsSignInteractWidgetClassName("Widget_StandardButton_C"));
	assert(!IsSignInteractWidgetClassName(""));

	// 2. Background icon key detection
	assert(!IsBackgroundIconKey("Icon"));
	assert(!IsBackgroundIconKey("Other_Icon"));
	assert(IsBackgroundIconKey("{BG}Background"));
	assert(IsBackgroundIconKey("{bg}pattern"));
	assert(IsBackgroundIconKey("Background"));
	assert(IsBackgroundIconKey("Sign_Background_01"));
	assert(IsBackgroundIconKey(""));

	// 3. Placeholder / None icon name rejection
	assert(IsPlaceholderOrNoneIconName(""));
	assert(IsPlaceholderOrNoneIconName("   \t\r\n  "));
	assert(IsPlaceholderOrNoneIconName("None"));
	assert(IsPlaceholderOrNoneIconName("none"));
	assert(IsPlaceholderOrNoneIconName("  NONE "));
	assert(IsPlaceholderOrNoneIconName("Empty"));
	assert(IsPlaceholderOrNoneIconName("TXUI_MIcon_None"));
	assert(IsPlaceholderOrNoneIconName("No Icon"));
	assert(!IsPlaceholderOrNoneIconName("Wrought Iron Ingot"));
	assert(!IsPlaceholderOrNoneIconName("Arrow Left"));
	assert(!IsPlaceholderOrNoneIconName("Nonelectric Pump"));

	// 4. Primary icon key selection across all 7 SignTypeDesc_* layouts
	// 1x1, 2x3: Icon + {BG}Background
	assert(SelectPrimaryIconKey({"{BG}Background", "Icon"}) == "Icon");
	// 2x1: Icon + Other_Icon + {BG}Background
	assert(SelectPrimaryIconKey({"Other_Icon", "{BG}Background", "Icon"}) == "Icon");
	// 4x1, 6x1, 8x1: Icon + Other_Icon
	assert(SelectPrimaryIconKey({"Other_Icon", "Icon"}) == "Icon");
	// StandaloneVertical: Icon only
	assert(SelectPrimaryIconKey({"Icon"}) == "Icon");
	// Fallback when layout only has Other_Icon
	assert(SelectPrimaryIconKey({"{BG}Background", "Other_Icon"}) == "Other_Icon");
	// Background-only layout -> empty
	assert(SelectPrimaryIconKey({"{BG}Background"}).empty());
	// Empty layout -> empty
	assert(SelectPrimaryIconKey({}).empty());

	// 5. Target text key selection across all 7 SignTypeDesc_* layouts
	// 1x1: Name + Other_Text
	assert(SelectTargetTextKey({"Other_Text", "Name"}) == "Name");
	// 2x1: Name + Other_0 + Other_1
	assert(SelectTargetTextKey({"Other_1", "Other_0", "Name"}) == "Name");
	// 2x3, 4x1, 6x1, 8x1: Name + Label
	assert(SelectTargetTextKey({"Label", "Name"}) == "Name");
	// StandaloneVertical: Name + Desc
	assert(SelectTargetTextKey({"Desc", "Name"}) == "Name");
	// Fallback priority when Name is absent
	assert(SelectTargetTextKey({"Other_1", "Other_0"}) == "Other_0");
	assert(SelectTargetTextKey({"Label", "Desc"}) == "Desc");
	assert(SelectTargetTextKey({"Label", "Other_Text"}) == "Other_Text");
	assert(SelectTargetTextKey({"CustomNote", "Label"}) == "Label");
	assert(SelectTargetTextKey({"CustomNote"}) == "CustomNote");
	assert(SelectTargetTextKey({}).empty());

	// 6. Auto-fill display name resolution & precedence
	// Normal descriptor overrides stale IconDataName
	assert(ResolveAutoFillText("  Wrought Iron Ingot  ", "Iron Ingot", "Iron Ingot", false) == "Wrought Iron Ingot");
	// DisplayNameOverride=true prefers IconDataName over DescriptorDisplayName
	assert(ResolveAutoFillText("Iron Ingot", "Custom Guild Emblem", "Fallback", true) == "Custom Guild Emblem");
	// Monochrome / custom icon with empty descriptor falls back to IconDataName
	assert(ResolveAutoFillText("", "Arrow Left", "Arrow Left", false) == "Arrow Left");
	// Falls back to widget text if both descriptor and IconDataName are placeholders
	assert(ResolveAutoFillText("", "None", "Clockwork Rotor", false) == "Clockwork Rotor");
	// Rejects all-placeholder inputs
	assert(ResolveAutoFillText("", "None", "TXUI_MIcon_None", false).empty());
	assert(ResolveAutoFillText("Empty", "   ", "No Icon", false).empty());

	// 7. Auto-fill on icon change trigger guard
	// Never triggers before baseline is initialized (open / layout switch / paste / revert)
	assert(!ShouldTriggerAutoFillOnIconChange(true, false, -1, 42, true, true, true));
	assert(!ShouldTriggerAutoFillOnIconChange(true, false, 10, 42, true, true, true));
	// Never triggers when IconID didn't change
	assert(!ShouldTriggerAutoFillOnIconChange(true, true, 42, 42, true, true, true));
	// Never triggers when checkbox is OFF
	assert(!ShouldTriggerAutoFillOnIconChange(false, true, 10, 42, true, true, true));
	// Triggers when checkbox is ON and user selects a new valid icon
	assert(ShouldTriggerAutoFillOnIconChange(true, true, 10, 42, true, true, true));
	// Triggers when transitioning from INDEX_NONE (-1) to a real icon after baseline is initialized
	assert(ShouldTriggerAutoFillOnIconChange(true, true, -1, 42, true, true, true));
	// Does NOT trigger when transitioning to an icon without a valid resolved name (e.g. None)
	assert(!ShouldTriggerAutoFillOnIconChange(true, true, 42, 0, true, false, true));
	// Does NOT trigger on icon-only layouts (no target text field)
	assert(!ShouldTriggerAutoFillOnIconChange(true, true, 10, 42, false, true, true));
	// Does NOT trigger when editing is disallowed (UGC restriction)
	assert(!ShouldTriggerAutoFillOnIconChange(true, true, 10, 42, true, true, false));

	std::cout << "test_sign_autofill_core: all assertions passed.\n";
	return 0;
}
