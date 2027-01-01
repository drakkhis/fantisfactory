#pragma once

#include <array>
#include <cstdint>
#include <string_view>

namespace FantisMaterialFinishCore
{

enum class EFantisMaterialChannel : uint8_t
{
	None = 0,
	Wood = 1,
	Stone = 2,
	PrimaryMetal = 3,
	AccentMetal = 4,
};

enum EFantisChannelMask : uint8_t
{
	ChannelMask_None = 0x00,
	ChannelMask_Wood = 1u << 0,
	ChannelMask_Stone = 1u << 1,
	ChannelMask_PrimaryMetal = 1u << 2,
	ChannelMask_AccentMetal = 1u << 3,
	ChannelMask_MonolithicArch = ChannelMask_Wood | ChannelMask_Stone | ChannelMask_PrimaryMetal,
	ChannelMask_SplinePipe = ChannelMask_Wood | ChannelMask_Stone | ChannelMask_PrimaryMetal | ChannelMask_AccentMetal,
	ChannelMask_All = 0x0F,
};

constexpr uint8_t ChannelToBit(const EFantisMaterialChannel Channel) noexcept
{
	switch (Channel)
	{
	case EFantisMaterialChannel::Wood: return ChannelMask_Wood;
	case EFantisMaterialChannel::Stone: return ChannelMask_Stone;
	case EFantisMaterialChannel::PrimaryMetal: return ChannelMask_PrimaryMetal;
	case EFantisMaterialChannel::AccentMetal: return ChannelMask_AccentMetal;
	default: return ChannelMask_None;
	}
}

struct FFantisMaterialFinishQuad
{
	uint8_t WoodId = 0;
	uint8_t StoneId = 0;
	uint8_t PrimaryMetalId = 0;
	uint8_t AccentMetalId = 0;

	constexpr uint32_t Pack() const noexcept
	{
		return static_cast<uint32_t>(WoodId)
			| (static_cast<uint32_t>(StoneId) << 8)
			| (static_cast<uint32_t>(PrimaryMetalId) << 16)
			| (static_cast<uint32_t>(AccentMetalId) << 24);
	}

	static constexpr FFantisMaterialFinishQuad Unpack(const uint32_t Packed) noexcept
	{
		FFantisMaterialFinishQuad Out;
		Out.WoodId = static_cast<uint8_t>(Packed & 0xFFu);
		Out.StoneId = static_cast<uint8_t>((Packed >> 8) & 0xFFu);
		Out.PrimaryMetalId = static_cast<uint8_t>((Packed >> 16) & 0xFFu);
		Out.AccentMetalId = static_cast<uint8_t>((Packed >> 24) & 0xFFu);
		return Out;
	}

	constexpr bool IsDefault() const noexcept
	{
		return Pack() == 0u;
	}

	constexpr uint8_t GetChannel(const EFantisMaterialChannel Channel) const noexcept
	{
		switch (Channel)
		{
		case EFantisMaterialChannel::Wood: return WoodId;
		case EFantisMaterialChannel::Stone: return StoneId;
		case EFantisMaterialChannel::PrimaryMetal: return PrimaryMetalId;
		case EFantisMaterialChannel::AccentMetal: return AccentMetalId;
		default: return 0;
		}
	}

	constexpr void SetChannel(const EFantisMaterialChannel Channel, const uint8_t FinishId) noexcept
	{
		switch (Channel)
		{
		case EFantisMaterialChannel::Wood: WoodId = FinishId; break;
		case EFantisMaterialChannel::Stone: StoneId = FinishId; break;
		case EFantisMaterialChannel::PrimaryMetal: PrimaryMetalId = FinishId; break;
		case EFantisMaterialChannel::AccentMetal: AccentMetalId = FinishId; break;
		default: break;
		}
	}

	constexpr void ResetAll() noexcept
	{
		WoodId = 0;
		StoneId = 0;
		PrimaryMetalId = 0;
		AccentMetalId = 0;
	}

	constexpr bool operator==(const FFantisMaterialFinishQuad& Other) const noexcept
	{
		return Pack() == Other.Pack();
	}

	constexpr bool operator!=(const FFantisMaterialFinishQuad& Other) const noexcept
	{
		return Pack() != Other.Pack();
	}
};

constexpr bool StartsWith(const std::string_view Haystack, const std::string_view Prefix) noexcept
{
	return Haystack.size() >= Prefix.size() && Haystack.substr(0, Prefix.size()) == Prefix;
}

constexpr bool Contains(const std::string_view Haystack, const std::string_view Needle) noexcept
{
	return Haystack.find(Needle) != std::string_view::npos;
}

// Strip package path or object suffix, returning bare asset name (e.g. "M_FF_WarmOak").
constexpr std::string_view ExtractBareMaterialName(std::string_view Name) noexcept
{
	const size_t LastSlash = Name.rfind('/');
	if (LastSlash != std::string_view::npos)
	{
		Name = Name.substr(LastSlash + 1);
	}
	const size_t Dot = Name.find('.');
	if (Dot != std::string_view::npos)
	{
		Name = Name.substr(0, Dot);
	}
	return Name;
}

constexpr bool IsProtectedMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	if (Name.empty())
	{
		return true;
	}
	if (Name == "M_FF_PortVoid"
		|| Name == "M_FF_EmberGlow"
		|| Name == "M_FF_ClearCisternGlass"
		|| Name == "M_FF_CisternLiquid"
		|| Name == "M_FF_CisternGas"
		|| Name == "M_FF_Leather"
		|| Name == "M_FF_SailCanvas"
		|| Name == "M_FF_ThatchedStraw"
		|| Name == "M_FF_GoldenStraw"
		|| Name == "M_FF_Brimstone"
		|| Name == "M_FF_QuartzCrystal"
		|| Name == "M_FF_SpireBlueprintTable"
		|| Name == "MI_FF_IndicatorFlame"
		|| Name == "MI_FF_LanternBrass_Unpainted"
		|| Name == "MI_FF_LanternIron_Unpainted"
		|| Name == "MI_FF_PneumaticTube_Glass"
		|| Name == "MI_FF_PneumaticTube_Ribs"
		|| Name == "MI_FF_RunedRailTrack"
		|| Name == "MI_FF_FantasyDoor_01")
	{
		return true;
	}
	if (StartsWith(Name, "M_FF_Cloth_")
		|| StartsWith(Name, "M_FF_Hub")
		|| StartsWith(Name, "M_FF_Automaton")
		|| StartsWith(Name, "M_FF_GildedAutomaton")
		|| StartsWith(Name, "M_FF_MedievalAutomaton")
		|| StartsWith(Name, "M_FF_GuildWagon")
		|| StartsWith(Name, "MI_GlassBuilding")
		|| StartsWith(Name, "MI_FF_Outfit_")
		|| StartsWith(Name, "MI_FF_Glove_")
		|| StartsWith(Name, "MI_FF_Helmet_")
		|| StartsWith(Name, "MI_FF_UI_"))
	{
		return true;
	}
	if (Contains(Name, "Glow")
		|| Contains(Name, "Belt")
		|| Contains(Name, "Pipe")
		|| Contains(Name, "Glass")
		|| Contains(Name, "Lantern")
		|| Contains(Name, "Unpainted")
		|| Contains(Name, "Stencil")
		|| Contains(Name, "VFX"))
	{
		return true;
	}
	return false;
}

constexpr EFantisMaterialChannel ClassifyBaseMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	if (IsProtectedMaterialName(Name))
	{
		return EFantisMaterialChannel::None;
	}

	// Channel 0: Wood
	if (Name == "M_FF_WarmOak"
		|| Name == "M_FF_TimberPlanks"
		|| Name == "M_FF_Mahogany"
		|| Name == "M_FF_TimberFoundation"
		|| Name == "M_FF_TimberWall"
		|| StartsWith(Name, "MI_FF_TimberWall_Ramp"))
	{
		return EFantisMaterialChannel::Wood;
	}

	// Channel 1: Stone
	if (Name == "M_FF_DressedStone"
		|| Name == "M_FF_DarkBasalt"
		|| Name == "M_FF_RoughStone"
		|| Name == "M_FF_CastleBrick"
		|| Name == "M_FF_StoneCobble"
		|| Name == "M_FF_PolishedMarble"
		|| Name == "M_FF_SlateShingles"
		|| Name == "M_FF_LimePlaster"
		|| Name == "M_FF_DressedStoneFoundation"
		|| Name == "M_FF_CobbleFoundation"
		|| Name == "M_FF_DressedStoneWall"
		|| StartsWith(Name, "MI_FF_DressedStoneWall_Ramp"))
	{
		return EFantisMaterialChannel::Stone;
	}

	// Channel 2: Primary Metal (structural iron / steel / iron deck / bastion wall / metal roofs)
	if (Name == "M_FF_WroughtIron"
		|| Name == "M_FF_MithrilSteel"
		|| Name == "M_FF_RivetedIronDeck"
		|| Name == "M_FF_IronBastionWall"
		|| Name == "M_FF_PatinaCopperRoof")
	{
		return EFantisMaterialChannel::PrimaryMetal;
	}

	// Channel 3: Accent Trim (brass / copper / patina / gold fittings)
	if (Name == "M_FF_Brass"
		|| Name == "M_FF_Copper"
		|| Name == "M_FF_PatinaCopper"
		|| Name == "M_FF_SunGold")
	{
		return EFantisMaterialChannel::AccentMetal;
	}

	return EFantisMaterialChannel::None;
}

constexpr bool IsFoundationMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	return Name == "M_FF_TimberFoundation"
		|| Name == "M_FF_DressedStoneFoundation"
		|| Name == "M_FF_CobbleFoundation"
		|| Name == "M_FF_RivetedIronDeck"
		|| Name == "M_FF_PolishedMarble";
}

constexpr bool IsRampWallMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	return StartsWith(Name, "MI_FF_TimberWall_Ramp")
		|| StartsWith(Name, "MI_FF_DressedStoneWall_Ramp");
}

constexpr bool IsMonolithicArchMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	return Name == "M_FF_TimberFoundation"
		|| Name == "M_FF_DressedStoneFoundation"
		|| Name == "M_FF_CobbleFoundation"
		|| Name == "M_FF_RivetedIronDeck"
		|| Name == "M_FF_PolishedMarble"
		|| Name == "M_FF_TimberWall"
		|| StartsWith(Name, "MI_FF_TimberWall_Ramp")
		|| Name == "M_FF_DressedStoneWall"
		|| StartsWith(Name, "MI_FF_DressedStoneWall_Ramp")
		|| Name == "M_FF_IronBastionWall"
		|| Name == "M_FF_PatinaCopperRoof";
}

constexpr bool IsSplinePipeMaterialName(const std::string_view RawName) noexcept
{
	const std::string_view Name = ExtractBareMaterialName(RawName);
	return Name == "MI_FF_CopperPipe_Mk1"
		|| Name == "MI_FF_MithrilPipe_Mk2";
}

constexpr FFantisMaterialFinishQuad ApplySplinePipeFinishToQuad(
	FFantisMaterialFinishQuad Current,
	const EFantisMaterialChannel Channel,
	const uint8_t FinishId,
	const bool bResetAll) noexcept
{
	if (bResetAll)
	{
		Current.ResetAll();
		return Current;
	}
	if (Channel == EFantisMaterialChannel::AccentMetal)
	{
		Current.AccentMetalId = FinishId;
		return Current;
	}
	if (Channel == EFantisMaterialChannel::Wood
		|| Channel == EFantisMaterialChannel::Stone
		|| Channel == EFantisMaterialChannel::PrimaryMetal)
	{
		// Barrel is monolithic across Wood/Stone/PrimaryMetal; preserve AccentMetal banding!
		Current.WoodId = 0;
		Current.StoneId = 0;
		Current.PrimaryMetalId = 0;
		if (FinishId != 0)
		{
			Current.SetChannel(Channel, FinishId);
		}
	}
	return Current;
}

constexpr uint8_t ResolveActiveSplinePipeBarrelFinish(
	const FFantisMaterialFinishQuad& Quad,
	EFantisMaterialChannel& OutEffectiveChannel) noexcept
{
	if (Quad.WoodId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::Wood;
		return Quad.WoodId;
	}
	if (Quad.StoneId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::Stone;
		return Quad.StoneId;
	}
	if (Quad.PrimaryMetalId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::PrimaryMetal;
		return Quad.PrimaryMetalId;
	}
	OutEffectiveChannel = EFantisMaterialChannel::None;
	return 0;
}

constexpr uint8_t ResolveActiveSplinePipeBandingFinish(
	const FFantisMaterialFinishQuad& Quad) noexcept
{
	return Quad.AccentMetalId;
}

constexpr FFantisMaterialFinishQuad ApplyFinishToQuad(
	FFantisMaterialFinishQuad Current,
	const EFantisMaterialChannel Channel,
	const uint8_t FinishId,
	const bool bResetAll,
	const bool bMonolithicArch) noexcept
{
	if (bResetAll)
	{
		Current.ResetAll();
		return Current;
	}
	if (bMonolithicArch
		&& (Channel == EFantisMaterialChannel::Wood
			|| Channel == EFantisMaterialChannel::Stone
			|| Channel == EFantisMaterialChannel::PrimaryMetal))
	{
		Current.ResetAll();
		if (FinishId != 0)
		{
			Current.SetChannel(Channel, FinishId);
		}
		return Current;
	}
	Current.SetChannel(Channel, FinishId);
	return Current;
}

constexpr uint8_t ResolveActiveFinishForSlot(
	const FFantisMaterialFinishQuad& Quad,
	const EFantisMaterialChannel SlotChannel,
	const bool bMonolithicArch,
	EFantisMaterialChannel& OutEffectiveChannel) noexcept
{
	if (!bMonolithicArch)
	{
		OutEffectiveChannel = SlotChannel;
		return Quad.GetChannel(SlotChannel);
	}
	if (Quad.WoodId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::Wood;
		return Quad.WoodId;
	}
	if (Quad.StoneId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::Stone;
		return Quad.StoneId;
	}
	if (Quad.PrimaryMetalId != 0)
	{
		OutEffectiveChannel = EFantisMaterialChannel::PrimaryMetal;
		return Quad.PrimaryMetalId;
	}
	OutEffectiveChannel = SlotChannel;
	return 0;
}

enum class EFinishShopPack : uint8_t
{
	Starter = 0,
	Timber1 = 1,
	Timber2 = 2,
	Stone1 = 3,
	Stone2 = 4,
	Metal1 = 5,
	Metal2 = 6,
};

struct FFantisFinishMetadata
{
	EFantisMaterialChannel Channel;
	uint8_t FinishId;
	const char* Slug;
	const char* DisplayName;
	EFinishShopPack ShopPack;
	bool bIsExistingMaterial;
	const char* ExistingMaterialPath;
	const char* IconSlug;
	float RoughnessMin;
	float RoughnessMax;
	float PaintTintStrength;
	float PaintNeutralLuma;
	float PaintFinishInfluence;
	float MacroColorStrength;
};

// Shared material palette across the 3 physical texture families (9 Woods + 12 Stones + 11 Metals = 32 unique materials).
// Metal finishes (IDs 1..11) are shared by both PrimaryMetal and AccentMetal channels with zero texture duplication.
constexpr std::array<FFantisFinishMetadata, 32> kFinishCatalog = {{
	// --- WOODS (IDs 1..9) ---
	{ EFantisMaterialChannel::Wood, 1, "Wood_WarmOak", "Warm Oak", EFinishShopPack::Starter, true,
	  "/FantisFactory/Materials/M_FF_WarmOak.M_FF_WarmOak", "Wood_WarmOak", 0.50f, 0.86f, 0.74f, 0.36f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 2, "Wood_TimberPlanks", "Timber Planks", EFinishShopPack::Timber1, true,
	  "/FantisFactory/Materials/M_FF_TimberPlanks.M_FF_TimberPlanks", "Wood_TimberPlanks", 0.52f, 0.88f, 0.74f, 0.34f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 3, "Wood_Mahogany", "Deep Mahogany", EFinishShopPack::Timber2, true,
	  "/FantisFactory/Materials/M_FF_Mahogany.M_FF_Mahogany", "Wood_Mahogany", 0.46f, 0.82f, 0.72f, 0.24f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 4, "Wood_GoldenPine", "Golden Pine", EFinishShopPack::Timber1, false,
	  "", "Wood_GoldenPine", 0.50f, 0.84f, 0.74f, 0.56f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 5, "Wood_SilverMaple", "Silver Maple", EFinishShopPack::Timber1, false,
	  "", "Wood_SilverMaple", 0.48f, 0.80f, 0.74f, 0.64f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 6, "Wood_Redwood", "Rich Redwood", EFinishShopPack::Timber2, false,
	  "", "Wood_Redwood", 0.50f, 0.84f, 0.72f, 0.32f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 7, "Wood_PaleBirch", "Pale Birch", EFinishShopPack::Timber2, false,
	  "", "Wood_PaleBirch", 0.48f, 0.80f, 0.74f, 0.72f, 0.60f, 0.09f },
	{ EFantisMaterialChannel::Wood, 8, "Wood_SmokedEbony", "Smoked Ebony", EFinishShopPack::Timber2, false,
	  "", "Wood_SmokedEbony", 0.52f, 0.86f, 0.70f, 0.16f, 0.60f, 0.10f },
	{ EFantisMaterialChannel::Wood, 9, "Wood_Driftwood", "Weathered Driftwood", EFinishShopPack::Timber2, false,
	  "", "Wood_Driftwood", 0.62f, 0.92f, 0.74f, 0.48f, 0.55f, 0.11f },

	// --- STONES (IDs 1..12) ---
	{ EFantisMaterialChannel::Stone, 1, "Stone_DressedLimestone", "Dressed Limestone", EFinishShopPack::Starter, true,
	  "/FantisFactory/Materials/M_FF_DressedStone.M_FF_DressedStone", "Stone_DressedLimestone", 0.64f, 0.94f, 0.78f, 0.46f, 0.55f, 0.11f },
	{ EFantisMaterialChannel::Stone, 2, "Stone_DarkBasalt", "Dark Basalt", EFinishShopPack::Stone1, true,
	  "/FantisFactory/Materials/M_FF_DarkBasalt.M_FF_DarkBasalt", "Stone_DarkBasalt", 0.62f, 0.92f, 0.74f, 0.22f, 0.55f, 0.11f },
	{ EFantisMaterialChannel::Stone, 3, "Stone_RoughFieldstone", "Rough Fieldstone", EFinishShopPack::Stone1, true,
	  "/FantisFactory/Materials/M_FF_RoughStone.M_FF_RoughStone", "Stone_RoughFieldstone", 0.68f, 0.95f, 0.76f, 0.40f, 0.50f, 0.12f },
	{ EFantisMaterialChannel::Stone, 4, "Stone_CastleBrick", "Castle Brick", EFinishShopPack::Stone1, true,
	  "/FantisFactory/Materials/M_FF_CastleBrick.M_FF_CastleBrick", "Stone_CastleBrick", 0.66f, 0.94f, 0.76f, 0.42f, 0.52f, 0.11f },
	{ EFantisMaterialChannel::Stone, 5, "Stone_Cobblestone", "River Cobblestone", EFinishShopPack::Stone1, true,
	  "/FantisFactory/Materials/M_FF_StoneCobble.M_FF_StoneCobble", "Stone_Cobblestone", 0.64f, 0.94f, 0.76f, 0.36f, 0.52f, 0.12f },
	{ EFantisMaterialChannel::Stone, 6, "Stone_SlateShingles", "Slate Shingles", EFinishShopPack::Stone1, true,
	  "/FantisFactory/Materials/M_FF_SlateShingles.M_FF_SlateShingles", "Stone_SlateShingles", 0.58f, 0.90f, 0.74f, 0.30f, 0.55f, 0.10f },
	{ EFantisMaterialChannel::Stone, 7, "Stone_BurnishedMarble", "Burnished Marble", EFinishShopPack::Stone2, true,
	  "/FantisFactory/Materials/M_FF_PolishedMarble.M_FF_PolishedMarble", "Stone_BurnishedMarble", 0.30f, 0.62f, 0.72f, 0.76f, 0.65f, 0.08f },
	{ EFantisMaterialChannel::Stone, 8, "Stone_Sandstone", "Warm Sandstone", EFinishShopPack::Stone2, false,
	  "", "Stone_Sandstone", 0.66f, 0.94f, 0.76f, 0.56f, 0.52f, 0.11f },
	{ EFantisMaterialChannel::Stone, 9, "Stone_RedGranite", "Red Granite", EFinishShopPack::Stone2, false,
	  "", "Stone_RedGranite", 0.60f, 0.90f, 0.74f, 0.38f, 0.55f, 0.11f },
	{ EFantisMaterialChannel::Stone, 10, "Stone_BlueSlate", "Blue-Grey Slate", EFinishShopPack::Stone2, false,
	  "", "Stone_BlueSlate", 0.56f, 0.88f, 0.74f, 0.34f, 0.55f, 0.11f },
	{ EFantisMaterialChannel::Stone, 11, "Stone_MossyStone", "Mossy Ancient Stone", EFinishShopPack::Stone2, false,
	  "", "Stone_MossyStone", 0.66f, 0.95f, 0.70f, 0.36f, 0.48f, 0.12f },
	{ EFantisMaterialChannel::Stone, 12, "Stone_ObsidianAshlar", "Obsidian Ashlar", EFinishShopPack::Stone2, false,
	  "", "Stone_ObsidianAshlar", 0.36f, 0.68f, 0.68f, 0.14f, 0.65f, 0.09f },

	// --- METALS (IDs 1..11, shared by PrimaryMetal & AccentMetal) ---
	{ EFantisMaterialChannel::PrimaryMetal, 1, "Metal_WroughtIron", "Wrought Iron", EFinishShopPack::Metal1, true,
	  "/FantisFactory/Materials/M_FF_WroughtIron.M_FF_WroughtIron", "Metal_WroughtIron", 0.34f, 0.66f, 0.62f, 0.22f, 0.72f, 0.09f },
	{ EFantisMaterialChannel::PrimaryMetal, 2, "Metal_AntiqueBrass", "Antique Brass", EFinishShopPack::Metal1, true,
	  "/FantisFactory/Materials/M_FF_Brass.M_FF_Brass", "Metal_AntiqueBrass", 0.24f, 0.54f, 0.60f, 0.54f, 0.75f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 3, "Metal_HammeredCopper", "Hammered Copper", EFinishShopPack::Metal1, true,
	  "/FantisFactory/Materials/M_FF_Copper.M_FF_Copper", "Metal_HammeredCopper", 0.24f, 0.54f, 0.60f, 0.48f, 0.75f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 4, "Metal_VerdigrisPatina", "Verdigris Patina", EFinishShopPack::Metal2, true,
	  "/FantisFactory/Materials/M_FF_PatinaCopper.M_FF_PatinaCopper", "Metal_VerdigrisPatina", 0.34f, 0.84f, 0.58f, 0.44f, 0.65f, 0.10f },
	{ EFantisMaterialChannel::PrimaryMetal, 5, "Metal_MithrilSteel", "Mithril Steel", EFinishShopPack::Metal2, true,
	  "/FantisFactory/Materials/M_FF_MithrilSteel.M_FF_MithrilSteel", "Metal_MithrilSteel", 0.20f, 0.44f, 0.60f, 0.66f, 0.78f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 6, "Metal_SunGold", "Burnished Sun-Gold", EFinishShopPack::Metal2, true,
	  "/FantisFactory/Materials/M_FF_SunGold.M_FF_SunGold", "Metal_SunGold", 0.18f, 0.42f, 0.58f, 0.68f, 0.78f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 7, "Metal_ForgedBronze", "Forged Bronze", EFinishShopPack::Metal1, false,
	  "", "Metal_ForgedBronze", 0.28f, 0.56f, 0.60f, 0.42f, 0.74f, 0.09f },
	{ EFantisMaterialChannel::PrimaryMetal, 8, "Metal_AgedPewter", "Aged Pewter", EFinishShopPack::Metal1, false,
	  "", "Metal_AgedPewter", 0.34f, 0.62f, 0.62f, 0.58f, 0.72f, 0.09f },
	{ EFantisMaterialChannel::PrimaryMetal, 9, "Metal_BluedSteel", "Blued Tempered Steel", EFinishShopPack::Metal2, false,
	  "", "Metal_BluedSteel", 0.24f, 0.50f, 0.60f, 0.26f, 0.75f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 10, "Metal_Damascus", "Blackened Damascus", EFinishShopPack::Metal2, false,
	  "", "Metal_Damascus", 0.22f, 0.48f, 0.60f, 0.28f, 0.75f, 0.08f },
	{ EFantisMaterialChannel::PrimaryMetal, 11, "Metal_Orichalcum", "Orichalcum Rose Gold", EFinishShopPack::Metal2, false,
	  "", "Metal_Orichalcum", 0.20f, 0.44f, 0.58f, 0.64f, 0.78f, 0.08f },
}};

constexpr const FFantisFinishMetadata* FindFinishMetadata(
	const EFantisMaterialChannel Channel,
	const uint8_t FinishId) noexcept
{
	if (FinishId == 0 || Channel == EFantisMaterialChannel::None)
	{
		return nullptr;
	}
	const EFantisMaterialChannel LookupChannel =
		(Channel == EFantisMaterialChannel::AccentMetal)
			? EFantisMaterialChannel::PrimaryMetal
			: Channel;
	for (const FFantisFinishMetadata& Meta : kFinishCatalog)
	{
		if (Meta.Channel == LookupChannel && Meta.FinishId == FinishId)
		{
			return &Meta;
		}
	}
	return nullptr;
}

constexpr uint8_t GetMaxFinishIdForChannel(const EFantisMaterialChannel Channel) noexcept
{
	switch (Channel)
	{
	case EFantisMaterialChannel::Wood: return 9;
	case EFantisMaterialChannel::Stone: return 12;
	case EFantisMaterialChannel::PrimaryMetal: return 11;
	case EFantisMaterialChannel::AccentMetal: return 11;
	default: return 0;
	}
}

constexpr bool IsFinishValidForMask(
	const uint8_t ChannelMask,
	const EFantisMaterialChannel FinishChannel,
	const bool bIsResetAll) noexcept
{
	if (ChannelMask == ChannelMask_None)
	{
		return false;
	}
	if (bIsResetAll)
	{
		return true;
	}
	return (ChannelMask & ChannelToBit(FinishChannel)) != 0;
}

/// Returns true only for untouched vanilla stock default swatch slot IDs:
///   0 (Factory), 16 (Foundation), 17 (Pipeline), 18 (Concrete), 27 (Project Assembly).
/// Returns false for player swatches (1..15), Metallic Paint Finishes (19..23), Custom (255), or unknown IDs.
[[nodiscard]] constexpr bool IsStockDefaultSwatchSlotId(const int32_t SlotId) noexcept
{
	return SlotId == 0 || SlotId == 16 || SlotId == 17 || SlotId == 18 || SlotId == 27;
}

constexpr double kLightweightMatchTolCm = 5.0;
constexpr double kLightweightReindexTolCm = 25.0;

constexpr double LightweightDistSquared(
	const double AX, const double AY, const double AZ,
	const double BX, const double BY, const double BZ) noexcept
{
	const double DX = AX - BX;
	const double DY = AY - BY;
	const double DZ = AZ - BZ;
	return DX * DX + DY * DY + DZ * DZ;
}

constexpr bool IsLightweightLocationWithinTolerance(
	const double AX, const double AY, const double AZ,
	const double BX, const double BY, const double BZ,
	const double ToleranceCm = kLightweightMatchTolCm) noexcept
{
	return LightweightDistSquared(AX, AY, AZ, BX, BY, BZ) <= (ToleranceCm * ToleranceCm);
}

template<typename GetCandidateFn, typename IsClaimedFn>
inline int32_t ResolveLightweightIndexByProximity(
	const int32_t SavedRuntimeIndex,
	const double SavedX, const double SavedY, const double SavedZ,
	const int32_t NumCandidates,
	GetCandidateFn&& GetCandidate,
	IsClaimedFn&& IsClaimed,
	const double ExactMatchTolCm = kLightweightMatchTolCm,
	const double ReindexTolCm = kLightweightReindexTolCm)
{
	if (SavedRuntimeIndex >= 0 && SavedRuntimeIndex < NumCandidates && !IsClaimed(SavedRuntimeIndex))
	{
		double CX = 0.0, CY = 0.0, CZ = 0.0;
		if (GetCandidate(SavedRuntimeIndex, CX, CY, CZ)
			&& IsLightweightLocationWithinTolerance(SavedX, SavedY, SavedZ, CX, CY, CZ, ExactMatchTolCm))
		{
			return SavedRuntimeIndex;
		}
	}

	const double MaxDistSq = ReindexTolCm * ReindexTolCm;
	double BestDistSq = MaxDistSq;
	int32_t BestIndex = -1;
	for (int32_t Idx = 0; Idx < NumCandidates; ++Idx)
	{
		if (IsClaimed(Idx))
		{
			continue;
		}
		double CX = 0.0, CY = 0.0, CZ = 0.0;
		if (!GetCandidate(Idx, CX, CY, CZ))
		{
			continue;
		}
		const double DSq = LightweightDistSquared(SavedX, SavedY, SavedZ, CX, CY, CZ);
		if (DSq <= BestDistSq)
		{
			BestDistSq = DSq;
			BestIndex = Idx;
		}
	}
	return BestIndex;
}

struct FLightweightHandleIdentity
{
	const void* HandlePtr = nullptr;
	const void* InstanceComponent = nullptr;
	const void* CollisionComponent = nullptr;
	uint32_t HandleId = 0xFFFFFFFFu;
	uint32_t CollisionHandleId = 0xFFFFFFFFu;
	bool bIsInstanced = false;
};

[[nodiscard]] constexpr bool DoLightweightHandlesMatch(
	const FLightweightHandleIdentity& A,
	const FLightweightHandleIdentity& B) noexcept
{
	if (A.HandlePtr != nullptr && A.HandlePtr == B.HandlePtr)
	{
		return true;
	}
	if (!A.bIsInstanced || !B.bIsInstanced || A.HandleId != B.HandleId)
	{
		return false;
	}
	if (A.InstanceComponent != nullptr || B.InstanceComponent != nullptr)
	{
		return A.InstanceComponent == B.InstanceComponent;
	}
	if (A.CollisionComponent != nullptr || B.CollisionComponent != nullptr)
	{
		return A.CollisionComponent == B.CollisionComponent
			&& A.CollisionHandleId == B.CollisionHandleId;
	}
	return false;
}

template<typename GetCandidateFn>
inline int32_t ResolveLightweightRuntimeIndexExact(
	const int32_t DirectRuntimeIndex,
	const bool bIsLightweightTemporary,
	const FLightweightHandleIdentity& TargetHandle,
	const double ActorX, const double ActorY, const double ActorZ,
	const int32_t NumCandidates,
	GetCandidateFn&& GetCandidate,
	const double LocationFallbackTolCm = kLightweightMatchTolCm)
{
	if (DirectRuntimeIndex >= 0 && DirectRuntimeIndex < NumCandidates)
	{
		FLightweightHandleIdentity CandHandle{};
		double CX = 0.0, CY = 0.0, CZ = 0.0;
		if (GetCandidate(DirectRuntimeIndex, CandHandle, CX, CY, CZ))
		{
			if (DoLightweightHandlesMatch(CandHandle, TargetHandle))
			{
				return DirectRuntimeIndex;
			}
			if (bIsLightweightTemporary
				&& (TargetHandle.HandlePtr == nullptr || !TargetHandle.bIsInstanced)
				&& IsLightweightLocationWithinTolerance(ActorX, ActorY, ActorZ, CX, CY, CZ, LocationFallbackTolCm))
			{
				return DirectRuntimeIndex;
			}
		}
	}

	if (TargetHandle.HandlePtr == nullptr)
	{
		return -1;
	}

	for (int32_t Idx = 0; Idx < NumCandidates; ++Idx)
	{
		if (Idx == DirectRuntimeIndex)
		{
			continue;
		}
		FLightweightHandleIdentity CandHandle{};
		double CX = 0.0, CY = 0.0, CZ = 0.0;
		if (!GetCandidate(Idx, CandHandle, CX, CY, CZ))
		{
			continue;
		}
		if (DoLightweightHandlesMatch(CandHandle, TargetHandle))
		{
			return Idx;
		}
	}
	return -1;
}

inline constexpr float kSplinePipeRawPbrSecondaryBias = -1.0f;
inline constexpr float kSplinePipeStockDefaultMetallic = 0.88f;
inline constexpr float kMinReplicatedActorNetUpdateFreq = 2.0f;
inline constexpr float kLiftedReplicatedActorNetUpdateFreq = 10.0f;

template<size_t N>
[[nodiscard]] constexpr int32_t SelectPreferredSplinePipeMaterialIndex(
	const std::array<std::string_view, N>& Candidates) noexcept
{
	int32_t FirstNonEmpty = -1;
	for (size_t i = 0; i < N; ++i)
	{
		if (Candidates[i].empty())
		{
			continue;
		}
		if (FirstNonEmpty < 0)
		{
			FirstNonEmpty = static_cast<int32_t>(i);
		}
		if (IsSplinePipeMaterialName(Candidates[i]))
		{
			return static_cast<int32_t>(i);
		}
	}
	return FirstNonEmpty;
}

[[nodiscard]] constexpr bool ShouldLiftNetUpdateFrequency(const float CurrentFreq) noexcept
{
	return CurrentFreq < kMinReplicatedActorNetUpdateFreq;
}

inline constexpr double kActorFinishMatchTolCm = 5.0;

[[nodiscard]] constexpr uint32_t ResolveAuthoritativeActorFinishPacked(
	const bool bHasAuthority,
	const bool bHasSubsystem,
	const uint32_t SubsystemPacked,
	const uint32_t ComponentPacked) noexcept
{
	if (!bHasAuthority && bHasSubsystem)
	{
		// Dedicated Server client: AFFMaterialFinishSubsystem::ActorEntries is authoritative
		// (even when 0u after Reset, overriding any stale replicated UFFMaterialFinishComponent).
		return SubsystemPacked;
	}
	if (ComponentPacked != 0u)
	{
		return ComponentPacked;
	}
	return SubsystemPacked;
}

[[nodiscard]] constexpr uint32_t ResolveSampledConstructFinishPacked(
	const bool bHasParentHologram,
	const bool bIsBlueprintHologram,
	const bool bExactClassMatch,
	const uint32_t SampledPacked,
	const uint32_t ExistingBlueprintPacked) noexcept
{
	if (ExistingBlueprintPacked != 0u)
	{
		return ExistingBlueprintPacked;
	}
	if (bHasParentHologram || bIsBlueprintHologram || !bExactClassMatch)
	{
		return 0u;
	}
	return SampledPacked;
}

} // namespace FantisMaterialFinishCore
