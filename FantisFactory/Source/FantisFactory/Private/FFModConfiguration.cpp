#include "FFModConfiguration.h"

#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertyInteger.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "Configuration/Properties/WidgetExtension/CP_Bool.h"
#include "Configuration/Properties/WidgetExtension/CP_Integer.h"
#include "Configuration/Properties/WidgetExtension/CP_Section.h"
#include "FantisFactoryModule.h"
#include "Misc/App.h"

namespace
{
constexpr int32 FFExpectedConfigPropertyCount = 9;

UClass* ResolveConfigPropertyClass(const TCHAR* BlueprintClassPath, UClass* NativeFallback)
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && BlueprintClassPath)
	{
		if (UClass* LoadedClass = LoadClass<UConfigProperty>(nullptr, BlueprintClassPath))
		{
			if (!NativeFallback || LoadedClass->IsChildOf(NativeFallback))
			{
				return LoadedClass;
			}
			UE_LOG(LogFantisFactory, Warning,
				TEXT("Loaded SML config property class '%s' is not a child of '%s'; falling back."),
				*GetNameSafe(LoadedClass), *GetNameSafe(NativeFallback));
		}
		else
		{
			UE_LOG(LogFantisFactory, Warning,
				TEXT("Failed to load SML config property widget class '%s'; falling back to '%s'."),
				BlueprintClassPath, *GetNameSafe(NativeFallback));
		}
	}
#endif
	return NativeFallback;
}

UConfigPropertyBool* MakeBoolProperty(
	UConfigPropertySection* RootSection,
	UClass* BoolClass,
	const FString& Key,
	bool bDefaultVal,
	const FText& DisplayName,
	const FText& Tooltip)
{
	const FName ObjectName(*FString::Printf(TEXT("Prop_%s"), *Key));
	UConfigPropertyBool* Prop = NewObject<UConfigPropertyBool>(RootSection, BoolClass, ObjectName, RF_Public | RF_ArchetypeObject);
	if (!IsValid(Prop))
	{
		return nullptr;
	}
	Prop->DisplayName = DisplayName;
	Prop->Tooltip = Tooltip;
	Prop->bRequiresWorldReload = false;
	Prop->DefaultValue = bDefaultVal;
	Prop->Value = bDefaultVal;
	FFantisFactoryModule::KeepAssetAlive(Prop);

	RootSection->SectionProperties.Add(Key, Prop);
	return Prop;
}

FText GetPioneerOutfitStyleDisplayName(int32 Index)
{
	switch (static_cast<EFFPioneerOutfitStyle>(Index))
	{
	case EFFPioneerOutfitStyle::GuildApprentice:
		return NSLOCTEXT("FantisFactory", "Outfit_GuildApprentice", "Guild Apprentice");
	case EFFPioneerOutfitStyle::SteampunkArtificer:
		return NSLOCTEXT("FantisFactory", "Outfit_SteampunkArtificer", "Steampunk Artificer");
	case EFFPioneerOutfitStyle::IroncladKnight:
		return NSLOCTEXT("FantisFactory", "Outfit_IroncladKnight", "Ironclad Guild Knight");
	case EFFPioneerOutfitStyle::ArcaneArchmage:
		return NSLOCTEXT("FantisFactory", "Outfit_ArcaneArchmage", "High Arcane Archmage (Default)");
	case EFFPioneerOutfitStyle::SleekTunicOnly:
		return NSLOCTEXT("FantisFactory", "Outfit_SleekTunicOnly", "Classic Pioneer Suit (No 3D Armor)");
	default:
		return FText::AsNumber(Index);
	}
}
} // namespace

UFFModConfiguration::UFFModConfiguration()
{
	ConfigId.ModReference = TEXT("FantisFactory");
	ConfigId.ConfigCategory = TEXT("");
	DisplayName = NSLOCTEXT("FantisFactory", "ConfigDisplayName", "FantisFactory");
	Description = NSLOCTEXT(
		"FantisFactory",
		"ConfigDescription",
		"Configure FantisFactory tooltip and quality-of-life display options.");
}

void UFFModConfiguration::EnsureInitialized()
{
	// Register runtime display names so Shipping builds (where UMETA DisplayName metadata is stripped)
	// show the authored dropdown labels in SML Mod Options instead of raw C++ enumerator names.
	if (UEnum* OutfitEnum = StaticEnum<EFFPioneerOutfitStyle>())
	{
		OutfitEnum->SetEnumDisplayNameFn(&GetPioneerOutfitStyleDisplayName);
	}

	UFFModConfiguration* CDO = GetMutableDefault<UFFModConfiguration>();
	if (!CDO)
	{
		return;
	}

	if (CDO->RootSection && CDO->RootSection->SectionProperties.Num() == FFExpectedConfigPropertyCount)
	{
		return;
	}

	UClass* SectionClass = ResolveConfigPropertyClass(
		TEXT("/SML/Interface/UI/Menu/Mods/ConfigProperties/BP_ConfigPropertySection.BP_ConfigPropertySection_C"),
		UConfigPropertySection::StaticClass());
	UClass* BoolClass = ResolveConfigPropertyClass(
		TEXT("/SML/Interface/UI/Menu/Mods/ConfigProperties/BP_ConfigPropertyBool.BP_ConfigPropertyBool_C"),
		UConfigPropertyBool::StaticClass());
	UClass* IntClass = ResolveConfigPropertyClass(
		TEXT("/SML/Interface/UI/Menu/Mods/ConfigProperties/BP_ConfigPropertyInteger.BP_ConfigPropertyInteger_C"),
		UConfigPropertyInteger::StaticClass());

	CDO->RootSection = NewObject<UConfigPropertySection>(CDO, SectionClass, TEXT("RootSection"), RF_Public | RF_ArchetypeObject);
	CDO->RootSection->DisplayName = NSLOCTEXT("FantisFactory", "RootSectionName", "FantisFactory Settings");
	CDO->RootSection->Tooltip = CDO->Description;
	FFantisFactoryModule::KeepAssetAlive(CDO->RootSection);

	if (UCP_Section* CPSection = Cast<UCP_Section>(CDO->RootSection))
	{
		CPSection->WidgetType = ECP_SectionWidgetType::CPS_Vertical;
		CPSection->HasHeader = false;
	}

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kShowVanillaNamesKey,
		false,
		NSLOCTEXT("FantisFactory", "Prop_ShowVanillaNamesInTooltips", "Show Vanilla Names in Tooltips"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_ShowVanillaNamesInTooltips",
			"Opt-in reference aid: when enabled, appends the original Satisfactory item or building name (e.g., 'Vanilla: Circuit Board') to overridden FantisFactory tooltips across inventories, Craft Bench, machines, Build Menu, Codex, and HUD trackers."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnableSteampunkUIKey,
		false,
		NSLOCTEXT("FantisFactory", "Prop_EnableMagicalSteampunkUI", "Steampunk HUD & Menu Overhaul"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnableMagicalSteampunkUI",
			"Opt-in UI theme: Replaces standard sci-fi menus, windows, buttons, slots, progress bars, radial wheels, Spire/Keep consoles, and machine interfaces with FantisFactory's handcrafted mahogany, brass, parchment, and aether-tube UI theme while keeping compact HUD keybinds, hints, SML/Mod Options, and third-party overlays untouched. Off by default; can be toggled on or off live."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnableHighContrastIconsKey,
		false,
		NSLOCTEXT("FantisFactory", "Prop_EnableHighContrastIcons", "High-Contrast Item & Build Icons"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnableHighContrastIcons",
			"Opt-in accessibility & readability option: swaps FantisFactory item, equipment, machine, build-menu, schematic, and Guild Shop icons to high-contrast shadow-lifted variants with crisp dual-tone contours so dark iron, coal, and stone icons remain clear against dark inventory slots and Steampunk Wood panels. Off by default; can be toggled on or off live."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnablePhotosensitiveModeKey,
		false,
		NSLOCTEXT("FantisFactory", "Prop_EnablePhotosensitiveMode", "Photosensitive Mode (Disable Flashing Lights & Effects)"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnablePhotosensitiveMode",
			"Accessibility option: disables strobing lightning arcs, shockwave bursts, rapid firelight and lantern flicker, Arcane Grimoire and spell explosion flashes, Sky Dragon fire-breath sky lights, Spire Bifrost and Phase 5 prismatic surges, blinking factory indicator lanterns, weapon muzzle flashes, Temporal Leech chromatic distortion, HUD chop flashes, and harsh HDR bloom/lens flares, replacing animated lights with calm steady lighting. Off by default; can be toggled on or off live."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnableTemporalLeechFieldKey,
		true,
		NSLOCTEXT("FantisFactory", "Prop_EnableTemporalLeechField", "Temporal Leech Time & Color Drain Aura"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnableTemporalLeechField",
			"When enabled (default), approaching wild Blue, Yellow, or Purple Temporal Leeches progressively saps color from the world and bends time into slow motion (single-player only for global time dilation; color drain works in multiplayer too) until the leech is collected. Can be toggled on or off live."));

	{
		const FName ObjName(*FString::Printf(TEXT("Prop_%s"), kPioneerOutfitStyleKey));
		if (UConfigPropertyInteger* OutfitProp = NewObject<UConfigPropertyInteger>(CDO->RootSection, IntClass, ObjName, RF_Public | RF_ArchetypeObject))
		{
			OutfitProp->DisplayName = NSLOCTEXT("FantisFactory", "Prop_PioneerOutfitStyle", "Pioneer 3D Fantasy Outfit");
			OutfitProp->Tooltip = NSLOCTEXT(
				"FantisFactory",
				"Tip_PioneerOutfitStyle",
				"Choose your Pioneer's full-body 3D fantasy armor & attire (High Arcane Archmage default, Guild Apprentice, Steampunk Artificer, Ironclad Guild Knight, or Classic Pioneer Suit). Cloth regions dynamically tint live from your Keep Wardrobe Primary & Secondary colors while preserving metallic gold, steel, and leather; updates live from the Pause Menu and automatically yields when Hazmat Suit is equipped.");
			OutfitProp->bRequiresWorldReload = false;
			OutfitProp->DefaultValue = static_cast<int32>(EFFPioneerOutfitStyle::ArcaneArchmage);
			OutfitProp->Value = OutfitProp->DefaultValue;
			if (UCP_Integer* CPInt = Cast<UCP_Integer>(OutfitProp))
			{
				CPInt->WidgetType = ECP_IntegerWidgetType::CPI_Enum;
				CPInt->MinValue = 0;
				CPInt->MaxValue = static_cast<int32>(EFFPioneerOutfitStyle::SleekTunicOnly);
				CPInt->EnumClass = StaticEnum<EFFPioneerOutfitStyle>();
			}
			FFantisFactoryModule::KeepAssetAlive(OutfitProp);
			CDO->RootSection->SectionProperties.Add(kPioneerOutfitStyleKey, OutfitProp);
		}
	}

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kShowOutfitCloakKey,
		true,
		NSLOCTEXT("FantisFactory", "Prop_ShowOutfitCloak", "Show Fantasy Outfit Cloak / Cape"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_ShowOutfitCloak",
			"When enabled (default), displays your selected 3D outfit's flowing cape or cloak whenever no back-slot equipment (Parachute, Aether-Wing Harness, or Arcane Hover Cloak) is equipped. Can be toggled live."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnableCustomMainMenuVideoKey,
		true,
		NSLOCTEXT("FantisFactory", "Prop_EnableCustomMainMenuVideo", "Custom FantisFactory Main Menu Video"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnableCustomMainMenuVideo",
			"When enabled (default), replaces the vanilla Main Menu 3D backdrop with FantisFactory's looped fantasy citadel video backdrop (from FantisFactoryMedia/Movies/MainMenuFrames). Automatically unloads when entering a save; can be toggled live."));

	MakeBoolProperty(
		CDO->RootSection,
		BoolClass,
		kEnablePostGameEldritchPatrolKey,
		true,
		NSLOCTEXT("FantisFactory", "Prop_EnablePostGameEldritchPatrol", "Post-Game Eldritch Horizon Patrol"),
		NSLOCTEXT(
			"FantisFactory",
			"Tip_EnablePostGameEldritchPatrol",
			"When enabled (default), after completing Phase 5 and witnessing the Eldritch Emergence, the Star-Eater Mantle continues patrolling slowly across the distant horizon outside the playable border. Purely client-side with zero collision or shadow cost; can be toggled live."));
}
