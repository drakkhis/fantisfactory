#include "UI/FantisIconCore.h"

#include <cassert>
#include <iostream>
#include <string>

using namespace FantisFactoryIcons;

namespace
{
void TestExtractAssetName()
{
	assert(ExtractIconAssetName("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256")
		== "T_Icon_StoneBloomery_256");
	assert(ExtractIconAssetName("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256")
		== "T_Icon_StoneBloomery_256");
	assert(ExtractIconAssetName("/Script/Engine.Texture2D'/FantisFactory/Tier03/Icons/T_Icon_SteamBoiler_512.T_Icon_SteamBoiler_512'")
		== "T_Icon_SteamBoiler_512");
	assert(ExtractIconAssetName("T_Icon_TimberPlanks_512") == "T_Icon_TimberPlanks_512");
	assert(ExtractIconAssetName("") == "");
}

void TestHighContrastMapping()
{
	assert(ToHighContrastIconPath("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_256.T_Icon_StoneBloomery_256")
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_StoneBloomery_256.T_Icon_HC_StoneBloomery_256");
	assert(ToHighContrastIconPath("/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512")
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_StoneBloomery_512.T_Icon_HC_StoneBloomery_512");

	// Idempotency on already-HC paths
	assert(ToHighContrastIconPath("/FantisFactory/UI/IconsHC/T_Icon_HC_WoodcuttersAxe_256.T_Icon_HC_WoodcuttersAxe_256")
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_WoodcuttersAxe_256.T_Icon_HC_WoodcuttersAxe_256");
	assert(IsHighContrastIconPath("/FantisFactory/UI/IconsHC/T_Icon_HC_WoodcuttersAxe_256.T_Icon_HC_WoodcuttersAxe_256"));
	assert(IsHighContrastIconPath("T_Icon_HC_WoodcuttersAxe_512"));
	assert(!IsHighContrastIconPath("/FantisFactory/Tier00/Icons/T_Icon_WoodcuttersAxe_256.T_Icon_WoodcuttersAxe_256"));

	// Tape icon small/big resolution handling
	assert(ToHighContrastIconPath("/FantisFactory/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon", true)
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_Tape_Medieval_256.T_Icon_HC_Tape_Medieval_256");
	assert(ToHighContrastIconPath("/FantisFactory/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon", false)
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_Tape_Medieval_512.T_Icon_HC_Tape_Medieval_512");

	// Wide Shop crest banner
	assert(ToHighContrastIconPath("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_GuildCrestBanner.T_Icon_Shop_GuildCrestBanner")
		== "/FantisFactory/UI/IconsHC/T_Icon_HC_Shop_GuildCrestBanner.T_Icon_HC_Shop_GuildCrestBanner");

	// Vanilla / non-FantisFactory paths and monochrome paths must NOT map
	assert(ToHighContrastIconPath("/Game/FactoryGame/Resource/Parts/IronPlate/UI/IconDesc_IronPlate_256.IconDesc_IronPlate_256").empty());
	assert(ToHighContrastIconPath("/Game/FactoryGame/Interface/UI/Assets/Shared/T_Icon_Fake.T_Icon_Fake").empty());
	assert(ToHighContrastIconPath("/FantisFactory/UI/IconsMono/T_Icon_Mono_SteamBoiler_256.T_Icon_Mono_SteamBoiler_256").empty());
	assert(ToHighContrastIconPath("/FantisFactory/Tier00/Meshes/SM_FF_StoneBloomery.SM_FF_StoneBloomery").empty());
}

void TestMonochromeMapping()
{
	assert(ToMonochromeIconPath("/FantisFactory/Tier03/Icons/T_Icon_SteamBoiler_512.T_Icon_SteamBoiler_512")
		== "/FantisFactory/UI/IconsMono/T_Icon_Mono_SteamBoiler_256.T_Icon_Mono_SteamBoiler_256");
	assert(ToMonochromeIconPath("/FantisFactory/UI/IconsHC/T_Icon_HC_SteamBoiler_256.T_Icon_HC_SteamBoiler_256")
		== "/FantisFactory/UI/IconsMono/T_Icon_Mono_SteamBoiler_256.T_Icon_Mono_SteamBoiler_256");
	assert(ToMonochromeIconPath("/FantisFactory/Audio/Boombox/T_FF_Tape_Medieval_Icon.T_FF_Tape_Medieval_Icon")
		== "/FantisFactory/UI/IconsMono/T_Icon_Mono_Tape_Medieval_256.T_Icon_Mono_Tape_Medieval_256");
	assert(ToMonochromeIconPath("/FantisFactory/UI/IconsMono/T_Icon_Mono_BrassFoundry_256")
		== "/FantisFactory/UI/IconsMono/T_Icon_Mono_BrassFoundry_256.T_Icon_Mono_BrassFoundry_256");
	assert(IsMonochromeIconPath("/FantisFactory/UI/IconsMono/T_Icon_Mono_BrassFoundry_256.T_Icon_Mono_BrassFoundry_256"));
	assert(!IsMonochromeIconPath("/FantisFactory/UI/IconsHC/T_Icon_HC_BrassFoundry_256.T_Icon_HC_BrassFoundry_256"));

	// Wide banner excluded from square monochrome set
	assert(ToMonochromeIconPath("/FantisFactory/Tier02/Icons/Shop/T_Icon_Shop_GuildCrestBanner.T_Icon_Shop_GuildCrestBanner").empty());
	assert(ToMonochromeIconPath("/Game/FactoryGame/Interface/UI/Assets/MonochromeIcons/TXUI_MIcon_Power").empty());
}

void TestIconDatabaseSyncGuard()
{
	assert(ShouldSyncIconDatabaseDescriptor(
		"/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C",
		"/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512"));
	assert(ShouldSyncIconDatabaseDescriptor(
		"/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C",
		"/FantisFactory/UI/IconsHC/T_Icon_HC_StoneBloomery_512.T_Icon_HC_StoneBloomery_512"));
	assert(!ShouldSyncIconDatabaseDescriptor(
		"/Game/FactoryGame/Buildable/Factory/SmelterMk1/Desc_SmelterMk1.Desc_SmelterMk1_C",
		"/Game/FactoryGame/Buildable/Factory/SmelterMk1/UI/Smelter_512.Smelter_512"));
	assert(!ShouldSyncIconDatabaseDescriptor(
		"",
		"/FantisFactory/Tier00/Icons/T_Icon_StoneBloomery_512.T_Icon_StoneBloomery_512"));
}
} // namespace

int main()
{
	TestExtractAssetName();
	TestHighContrastMapping();
	TestMonochromeMapping();
	TestIconDatabaseSyncGuard();
	std::cout << "test_icon_core: ALL PASSED\n";
	return 0;
}
