#include "FantisAudioPatcher.h"

#include "FantisAudioCore.h"
#include "FantisFactoryModule.h"
#include "FantisNarrativeCore.h"
#include "FantisProgressionContent.h"

#include "CoreGlobals.h"
#include "HAL/PlatformTime.h"

namespace
{
struct FMixtapeTrackEntry
{
	const TCHAR* AssetPath;
	float DurationSeconds;
};

constexpr FMixtapeTrackEntry kMedievalTapeTracks[] = {
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_01.SW_FF_Tape_Medieval_01"), 98.487f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_02.SW_FF_Tape_Medieval_02"), 136.774f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_03.SW_FF_Tape_Medieval_03"), 152.246f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_04.SW_FF_Tape_Medieval_04"), 137.628f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_05.SW_FF_Tape_Medieval_05"), 184.715f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_06.SW_FF_Tape_Medieval_06"), 305.994f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_Medieval_07.SW_FF_Tape_Medieval_07"), 155.455f },
};

constexpr FMixtapeTrackEntry kHearthTavernTapeTracks[] = {
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_01.SW_FF_Tape_HearthTavern_01"), 224.561f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_02.SW_FF_Tape_HearthTavern_02"), 214.737f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_03.SW_FF_Tape_HearthTavern_03"), 182.897f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_04.SW_FF_Tape_HearthTavern_04"), 129.089f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_05.SW_FF_Tape_HearthTavern_05"), 212.673f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_06.SW_FF_Tape_HearthTavern_06"), 192.400f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_HearthTavern_07.SW_FF_Tape_HearthTavern_07"), 156.525f },
};

constexpr FMixtapeTrackEntry kClockworkBrassTapeTracks[] = {
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_01.SW_FF_Tape_ClockworkBrass_01"), 143.830f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_02.SW_FF_Tape_ClockworkBrass_02"), 148.454f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_03.SW_FF_Tape_ClockworkBrass_03"), 209.029f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_04.SW_FF_Tape_ClockworkBrass_04"), 198.227f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_05.SW_FF_Tape_ClockworkBrass_05"), 220.677f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ClockworkBrass_06.SW_FF_Tape_ClockworkBrass_06"), 199.477f },
};

constexpr FMixtapeTrackEntry kArcaneSanctumTapeTracks[] = {
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_01.SW_FF_Tape_ArcaneSanctum_01"), 278.190f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_02.SW_FF_Tape_ArcaneSanctum_02"), 185.430f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_03.SW_FF_Tape_ArcaneSanctum_03"), 260.000f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_04.SW_FF_Tape_ArcaneSanctum_04"), 188.375f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_05.SW_FF_Tape_ArcaneSanctum_05"), 207.469f },
	{ TEXT("/FantisFactoryMedia/Audio/Boombox/SW_FF_Tape_ArcaneSanctum_06.SW_FF_Tape_ArcaneSanctum_06"), 222.072f },
};

TArrayView<const FMixtapeTrackEntry> GetMixtapeTrackView(const EFantisMixtapeId TapeId)
{
	switch (TapeId)
	{
	case EFantisMixtapeId::Medieval:
		return MakeArrayView(kMedievalTapeTracks, UE_ARRAY_COUNT(kMedievalTapeTracks));
	case EFantisMixtapeId::HearthTavern:
		return MakeArrayView(kHearthTavernTapeTracks, UE_ARRAY_COUNT(kHearthTavernTapeTracks));
	case EFantisMixtapeId::ClockworkBrass:
		return MakeArrayView(kClockworkBrassTapeTracks, UE_ARRAY_COUNT(kClockworkBrassTapeTracks));
	case EFantisMixtapeId::ArcaneSanctum:
		return MakeArrayView(kArcaneSanctumTapeTracks, UE_ARRAY_COUNT(kArcaneSanctumTapeTracks));
	default:
		return {};
	}
}
} // namespace

EFantisMixtapeId FFantisAudioPatcher::ResolveCustomMixtapeId(const UClass* TapeClass)
{
	if (!TapeClass)
	{
		return EFantisMixtapeId::None;
	}
	if (TapeClass == UTape_FF_MedievalMixtape::StaticClass())
	{
		return EFantisMixtapeId::Medieval;
	}
	if (TapeClass == UTape_FF_HearthTavern::StaticClass())
	{
		return EFantisMixtapeId::HearthTavern;
	}
	if (TapeClass == UTape_FF_ClockworkBrass::StaticClass())
	{
		return EFantisMixtapeId::ClockworkBrass;
	}
	if (TapeClass == UTape_FF_ArcaneSanctum::StaticClass())
	{
		return EFantisMixtapeId::ArcaneSanctum;
	}
	return EFantisMixtapeId::None;
}

int32 FFantisAudioPatcher::GetCustomTapeTrackCount(const EFantisMixtapeId TapeId)
{
	return GetMixtapeTrackView(TapeId).Num();
}

const TCHAR* FFantisAudioPatcher::GetCustomTapeTrackPath(const EFantisMixtapeId TapeId, const int32 SongIndex)
{
	const TArrayView<const FMixtapeTrackEntry> Tracks = GetMixtapeTrackView(TapeId);
	if (SongIndex < 0 || SongIndex >= Tracks.Num())
	{
		return nullptr;
	}
	return Tracks[SongIndex].AssetPath;
}

float FFantisAudioPatcher::GetCustomTapeTrackDuration(const EFantisMixtapeId TapeId, const int32 SongIndex)
{
	const TArrayView<const FMixtapeTrackEntry> Tracks = GetMixtapeTrackView(TapeId);
	if (SongIndex < 0 || SongIndex >= Tracks.Num())
	{
		return 0.0f;
	}
	return Tracks[SongIndex].DurationSeconds;
}

int32 FFantisAudioPatcher::GetMedievalTapeTrackCount()
{
	return GetCustomTapeTrackCount(EFantisMixtapeId::Medieval);
}

const TCHAR* FFantisAudioPatcher::GetMedievalTapeTrackPath(const int32 SongIndex)
{
	return GetCustomTapeTrackPath(EFantisMixtapeId::Medieval, SongIndex);
}

float FFantisAudioPatcher::GetMedievalTapeTrackDuration(const int32 SongIndex)
{
	return GetCustomTapeTrackDuration(EFantisMixtapeId::Medieval, SongIndex);
}

#if !UE_SERVER
#include "AkAudioEvent.h"
#include "AkComponent.h"
#include "AkGameplayTypes.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSequenceBase.h"
#include "Buildables/FGBuildableConveyorBelt.h"
#include "Buildables/FGBuildableFactory.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FFWoodcuttersAxe.h"
#include "Equipment/FGAmmoType.h"
#include "Equipment/FGWeapon.h"
#include "FantisVisualPatcher.h"
#include "FGBoomBoxPlayer.h"
#include "FGCharacterPlayer.h"
#include "FGGameUserSettings.h"
#include "FGPortableMiner.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CoreMiscDefines.h"
#include "Patching/NativeHookManager.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"

namespace
{
constexpr uint32 kMedievalBoomboxPlayingIdSentinel = 0x46464242u;
constexpr double kGuildBellCooldownSec = 2.0;
constexpr double kPneumaticIntakeCooldownSec = 0.6;
constexpr double kBeltStartCheckRadiusSq = 1900.0 * 1900.0;
constexpr double kBeltKeepAliveRadiusSq = 2200.0 * 2200.0;

struct FTrackedLoopMeta
{
	TWeakObjectPtr<AActor> Owner;
	EFantisAudioBus Bus = EFantisAudioBus::FactoryGeneric;
	float BaseGain = 1.0f;
	float DynamicGainScale = 1.0f;
	float DynamicPitch = 1.0f;
	bool bIsFactory = false;
	bool bIsBelt = false;
};

struct FBoomboxRuntimePlayback
{
	TWeakObjectPtr<UAudioComponent> AudioComp;
	int32 SongIndex = INDEX_NONE;
	double StartedWorldSeconds = 0.0;
	float StartOffsetSeconds = 0.0f;
	float DurationSeconds = 0.0f;
};

struct FFactoryAudioProfile
{
	const TCHAR* ClassMatch;
	const TCHAR* ActiveWavePath;
	const TCHAR* IdleWavePath;
	EFantisAudioBus Bus;
	EFantisAttenuationPreset Attenuation;
	float ActiveGain;
	float IdleGain;
};

const FFactoryAudioProfile kFactoryAudioProfiles[] = {
	{
		TEXT("Build_GeneratorBiomass"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Hearth_Burn_Loop.SW_FF_Hearth_Burn_Loop"),
		nullptr,
		EFantisAudioBus::GeneratorBiomass,
		EFantisAttenuationPreset::MachineSmall,
		0.85f,
		0.0f,
	},
	{
		TEXT("Build_GeneratorIntegratedBiomass"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Hearth_Burn_Loop.SW_FF_Hearth_Burn_Loop"),
		nullptr,
		EFantisAudioBus::GeneratorBiomass,
		EFantisAttenuationPreset::MachineSmall,
		0.78f,
		0.0f,
	},
	{
		TEXT("Build_SmelterMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bloomery_Active_Loop.SW_FF_Bloomery_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bloomery_Idle_Loop.SW_FF_Bloomery_Idle_Loop"),
		EFantisAudioBus::Smelter,
		EFantisAttenuationPreset::MachineMedium,
		0.85f,
		0.45f,
	},
	{
		TEXT("Build_ConstructorMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Sawmill_Active_Loop.SW_FF_Sawmill_Active_Loop"),
		nullptr,
		EFantisAudioBus::Constructor,
		EFantisAttenuationPreset::MachineMedium,
		0.85f,
		0.0f,
	},
	{
		TEXT("Build_MinerMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_TimberAuger_Active_Loop.SW_FF_TimberAuger_Active_Loop"),
		nullptr,
		EFantisAudioBus::Miner,
		EFantisAttenuationPreset::MachineMedium,
		0.88f,
		0.0f,
	},
	{
		TEXT("Build_MinerMk2"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_DeepDrill_Active_Loop.SW_FF_DeepDrill_Active_Loop"),
		nullptr,
		EFantisAudioBus::Miner,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.0f,
	},
	{
		TEXT("Build_Mam"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Study_Idle_Loop.SW_FF_Study_Idle_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Study_Idle_Loop.SW_FF_Study_Idle_Loop"),
		EFantisAudioBus::Mam,
		EFantisAttenuationPreset::MachineSmall,
		0.65f,
		0.55f,
	},
	{
		TEXT("Build_AssemblerMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Mason_Active_Loop.SW_FF_Mason_Active_Loop"),
		nullptr,
		EFantisAudioBus::Assembler,
		EFantisAttenuationPreset::MachineMedium,
		0.88f,
		0.0f,
	},
	{
		TEXT("Build_ResourceSink"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_GuildKiln_Active_Loop.SW_FF_GuildKiln_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_GuildKiln_Idle_Loop.SW_FF_GuildKiln_Idle_Loop"),
		EFantisAudioBus::AwesomeSink,
		EFantisAttenuationPreset::MachineMedium,
		0.88f,
		0.45f,
	},
	{
		TEXT("Build_FoundryMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Foundry_Active_Loop.SW_FF_Foundry_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bloomery_Idle_Loop.SW_FF_Bloomery_Idle_Loop"),
		EFantisAudioBus::Foundry,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.45f,
	},
	{
		TEXT("Build_WaterPump"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_WaterWheel_Active_Loop.SW_FF_WaterWheel_Active_Loop"),
		nullptr,
		EFantisAudioBus::WaterExtractor,
		EFantisAttenuationPreset::MachineMedium,
		0.85f,
		0.0f,
	},
	{
		TEXT("Build_PipelinePumpMk2"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ClockworkPump_Active_Loop.SW_FF_ClockworkPump_Active_Loop"),
		nullptr,
		EFantisAudioBus::PipelinePump,
		EFantisAttenuationPreset::MachineSmall,
		0.86f,
		0.0f,
	},
	{
		TEXT("Build_PipelinePump"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ClockworkPump_Active_Loop.SW_FF_ClockworkPump_Active_Loop"),
		nullptr,
		EFantisAudioBus::PipelinePump,
		EFantisAttenuationPreset::MachineSmall,
		0.82f,
		0.0f,
	},
	{
		TEXT("Build_ManufacturerMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ClockworkAssembler_Active_Loop.SW_FF_ClockworkAssembler_Active_Loop"),
		nullptr,
		EFantisAudioBus::Manufacturer,
		EFantisAttenuationPreset::MachineLarge,
		0.90f,
		0.0f,
	},
	{
		TEXT("Build_PowerStorageMk1"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AetherCapacitor_Idle_Loop.SW_FF_AetherCapacitor_Idle_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AetherCapacitor_Idle_Loop.SW_FF_AetherCapacitor_Idle_Loop"),
		EFantisAudioBus::PowerStorage,
		EFantisAttenuationPreset::MachineSmall,
		0.55f,
		0.42f,
	},
	{
		TEXT("FFBuildableSteamBoiler"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Active_Loop.SW_FF_SteamBoiler_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Idle_Loop.SW_FF_SteamBoiler_Idle_Loop"),
		EFantisAudioBus::GeneratorCoal,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.48f,
	},
	{
		TEXT("FFBuildableMithrilBoiler"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Active_Loop.SW_FF_SteamBoiler_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Idle_Loop.SW_FF_SteamBoiler_Idle_Loop"),
		EFantisAudioBus::GeneratorCoal,
		EFantisAttenuationPreset::MachineLarge,
		0.94f,
		0.48f,
	},
	{
		TEXT("FFBuildableArcaneBoiler"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Active_Loop.SW_FF_SteamBoiler_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AetherCapacitor_Idle_Loop.SW_FF_AetherCapacitor_Idle_Loop"),
		EFantisAudioBus::GeneratorCoal,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.46f,
	},
	{
		TEXT("Build_OilPump"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_LeyExtractor_Active_Loop.SW_FF_LeyExtractor_Active_Loop"),
		nullptr,
		EFantisAudioBus::OilExtractor,
		EFantisAttenuationPreset::MachineLarge,
		0.88f,
		0.0f,
	},
	{
		TEXT("Build_OilRefinery"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Alembic_Active_Loop.SW_FF_Alembic_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Alembic_Idle_Loop.SW_FF_Alembic_Idle_Loop"),
		EFantisAudioBus::Refinery,
		EFantisAttenuationPreset::MachineLarge,
		0.88f,
		0.44f,
	},
	{
		TEXT("Build_Packager"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bottler_Active_Loop.SW_FF_Bottler_Active_Loop"),
		nullptr,
		EFantisAudioBus::Packager,
		EFantisAttenuationPreset::MachineMedium,
		0.85f,
		0.0f,
	},
	{
		TEXT("Build_GeneratorFuel"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AetherEngine_Active_Loop.SW_FF_AetherEngine_Active_Loop"),
		nullptr,
		EFantisAudioBus::GeneratorFuel,
		EFantisAttenuationPreset::MachineLarge,
		0.90f,
		0.0f,
	},
	{
		TEXT("Build_GeneratorGeoThermal"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_GeothermalTap_Active_Loop.SW_FF_GeothermalTap_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_GeothermalTap_Active_Loop.SW_FF_GeothermalTap_Active_Loop"),
		EFantisAudioBus::GeneratorGeoThermal,
		EFantisAttenuationPreset::MachineLarge,
		0.88f,
		0.80f,
	},
	{
		TEXT("Build_AlienPowerBuilding"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_PowerAugmenter_Active_Loop.SW_FF_PowerAugmenter_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_PowerAugmenter_Active_Loop.SW_FF_PowerAugmenter_Active_Loop"),
		EFantisAudioBus::AlienPowerBooster,
		EFantisAttenuationPreset::MachineLarge,
		0.84f,
		0.56f,
	},
	{
		TEXT("Build_RadarTower"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ScryingSpire_Active_Loop.SW_FF_ScryingSpire_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ScryingSpire_Active_Loop.SW_FF_ScryingSpire_Active_Loop"),
		EFantisAudioBus::Mam,
		EFantisAttenuationPreset::MachineLarge,
		0.72f,
		0.52f,
	},
	{
		TEXT("Build_Blender"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Calcinator_Active_Loop.SW_FF_Calcinator_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Calcinator_Idle_Loop.SW_FF_Calcinator_Idle_Loop"),
		EFantisAudioBus::Blender,
		EFantisAttenuationPreset::MachineLarge,
		0.86f,
		0.44f,
	},
	{
		TEXT("Build_GeneratorNuclear"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ManaReactor_Active_Loop.SW_FF_ManaReactor_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_ManaReactor_Idle_Loop.SW_FF_ManaReactor_Idle_Loop"),
		EFantisAudioBus::GeneratorNuclear,
		EFantisAttenuationPreset::MachineLarge,
		0.88f,
		0.48f,
	},
	{
		TEXT("Build_DroneStation"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Rookery_Active_Loop.SW_FF_Rookery_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Rookery_Idle_Loop.SW_FF_Rookery_Idle_Loop"),
		EFantisAudioBus::DronePort,
		EFantisAttenuationPreset::MachineLarge,
		0.78f,
		0.44f,
	},
	{
		TEXT("Build_FrackingSmasher"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_LeyResonator_Active_Loop.SW_FF_LeyResonator_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SteamBoiler_Idle_Loop.SW_FF_SteamBoiler_Idle_Loop"),
		EFantisAudioBus::ResourceWell,
		EFantisAttenuationPreset::MachineLarge,
		0.90f,
		0.44f,
	},
	{
		TEXT("Build_FrackingExtractor"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_LeyWellTap_Active_Loop.SW_FF_LeyWellTap_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_WaterWheel_Active_Loop.SW_FF_WaterWheel_Active_Loop"),
		EFantisAudioBus::ResourceWell,
		EFantisAttenuationPreset::MachineMedium,
		0.80f,
		0.40f,
	},
	{
		TEXT("Build_MinerMk3"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_DeepBoreMk3_Active_Loop.SW_FF_DeepBoreMk3_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Bloomery_Idle_Loop.SW_FF_Bloomery_Idle_Loop"),
		EFantisAudioBus::Miner,
		EFantisAttenuationPreset::MachineLarge,
		0.90f,
		0.45f,
	},
	{
		TEXT("Build_HadronCollider"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Monolith_Active_Loop.SW_FF_Monolith_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Monolith_Idle_Loop.SW_FF_Monolith_Idle_Loop"),
		EFantisAudioBus::ParticleAccelerator,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.50f,
	},
	{
		TEXT("Build_Converter"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_CelestialAltar_Active_Loop.SW_FF_CelestialAltar_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_CelestialAltar_Idle_Loop.SW_FF_CelestialAltar_Idle_Loop"),
		EFantisAudioBus::Converter,
		EFantisAttenuationPreset::MachineLarge,
		0.88f,
		0.48f,
	},
	{
		TEXT("Build_QuantumEncoder"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SingularityForge_Active_Loop.SW_FF_SingularityForge_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_SingularityForge_Idle_Loop.SW_FF_SingularityForge_Idle_Loop"),
		EFantisAudioBus::QuantumEncoder,
		EFantisAttenuationPreset::MachineLarge,
		0.92f,
		0.50f,
	},
	{
		TEXT("Build_PortalSatellite"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AstralGate_Active_Loop.SW_FF_AstralGate_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AstralGate_Idle_Loop.SW_FF_AstralGate_Idle_Loop"),
		EFantisAudioBus::FactoryGeneric,
		EFantisAttenuationPreset::MachineLarge,
		0.82f,
		0.48f,
	},
	{
		TEXT("Build_Portal"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AstralGate_Active_Loop.SW_FF_AstralGate_Active_Loop"),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_AstralGate_Idle_Loop.SW_FF_AstralGate_Idle_Loop"),
		EFantisAudioBus::FactoryGeneric,
		EFantisAttenuationPreset::MachineLarge,
		0.84f,
		0.48f,
	},
};

bool GbAudioHooksInstalled = false;
bool GbRocketAnimScrubbed = false;

TMap<FString, TWeakObjectPtr<USoundWave>> GSoundWaveCache;
TMap<EFantisAttenuationPreset, TWeakObjectPtr<USoundAttenuation>> GAttenuationCache;
TWeakObjectPtr<USoundConcurrency> GConcurrencyMachines;
TWeakObjectPtr<USoundConcurrency> GConcurrencyBelts;
TWeakObjectPtr<USoundConcurrency> GConcurrencyAxe;
TWeakObjectPtr<USoundConcurrency> GConcurrencySpell;

struct FManagedAudioMeta
{
	EFantisAudioBus Bus = EFantisAudioBus::FactoryGeneric;
	float BaseGain = 1.0f;
};

TMap<TWeakObjectPtr<UAudioComponent>, FTrackedLoopMeta> GTrackedLoops;
TMap<TWeakObjectPtr<UAudioComponent>, FManagedAudioMeta> GManagedAudioComps;
TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>> GFactoryLoopComps;
TMap<TWeakObjectPtr<AActor>, bool> GFactoryLoopIsActiveState;
TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>> GBeltLoopComps;
TSet<TWeakObjectPtr<AFGBuildableConveyorBelt>> GKnownAudioBelts;
TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>> GPortableMinerComps;
TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>> GHandheldLoopComps;
TMap<TWeakObjectPtr<AActor>, FString> GHandheldLoopWavePaths;
TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>> GGuildWagonRollLoops;
TMap<TWeakObjectPtr<AFGBoomBoxPlayer>, FBoomboxRuntimePlayback> GBoomboxPlaybacks;

double GLastHandheldCueWallSec[12] = { -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0, -10.0 };

double GLastGuildBellWallSec = -10.0;
double GLastPneumaticIntakeWallSec = -10.0;
double GLastGuildWagonHornSec = -10.0;
double GLastSpireSendOffWallSec = -100.0;
double GLastGrimoireEquipSec = -10.0;
double GLastGrimoireDetonateSec = -10.0;
double GLastSpellCastSec = -10.0;
double GLastSpellClusterSubCastSec = -10.0;
double GLastSpellStickSec = -10.0;

FTSTicker::FDelegateHandle GRefreshTickerHandle;
FDelegateHandle GAudioWorldCleanupHandle;
FDelegateHandle GAkPostGameObjectHandle;
FDelegateHandle GAkPostAtLocationHandle;
FDelegateHandle GAkPostGameObjectIdHandle;
FDelegateHandle GFactoryBeginPlayHandle;
FDelegateHandle GFactoryStartProdHandle;
FDelegateHandle GFactoryStopProdHandle;
FDelegateHandle GFactoryStartIdleHandle;
FDelegateHandle GFactoryStopIdleHandle;
FDelegateHandle GFactoryEndPlayHandle;
FDelegateHandle GPortableMinerStopHandle;
FDelegateHandle GBeltBeginPlayHandle;
FDelegateHandle GBeltEndPlayHandle;

bool IsAudioTrackedBeltClass(const AFGBuildableConveyorBelt* Belt)
{
	if (!IsValid(Belt))
	{
		return false;
	}
	const FString BeltClass = Belt->GetClass()->GetName();
	return BeltClass.Contains(TEXT("Mk1"))
		|| BeltClass.Contains(TEXT("Mk2"))
		|| BeltClass.Contains(TEXT("Mk3"))
		|| BeltClass.Contains(TEXT("Mk4"))
		|| BeltClass.Contains(TEXT("Mk5"))
		|| BeltClass.Contains(TEXT("Mk6"));
}
FDelegateHandle GBoomboxStartHandle;
FDelegateHandle GBoomboxStopHandle;
FDelegateHandle GBoomboxGetPosHandle;
FDelegateHandle GBoomboxFetchOffsetHandle;
FDelegateHandle GBoomboxSetVolHandle;
FDelegateHandle GBoomboxModeChangedHandle;
FDelegateHandle GBoomboxEndPlayHandle;

float ReadFloatAudioOption(const UFGGameUserSettings* Settings, const TCHAR* OptionId)
{
	if (!Settings || !Settings->HasInitialized())
	{
		return 1.0f;
	}
	const FVariant Raw = Settings->GetOptionValue(OptionId, FVariant(1.0f));
	switch (Raw.GetType())
	{
	case EVariantTypes::Float:
		return Raw.GetValue<float>();
	case EVariantTypes::Double:
		return static_cast<float>(Raw.GetValue<double>());
	case EVariantTypes::Int32:
		return static_cast<float>(Raw.GetValue<int32>());
	default:
		return 1.0f;
	}
}

bool ReadBoolAudioOption(const UFGGameUserSettings* Settings, const TCHAR* OptionId, const bool bDefaultValue)
{
	if (!Settings || !Settings->HasInitialized())
	{
		return bDefaultValue;
	}
	const FVariant Raw = Settings->GetOptionValue(OptionId, FVariant(bDefaultValue));
	switch (Raw.GetType())
	{
	case EVariantTypes::Bool:
		return Raw.GetValue<bool>();
	case EVariantTypes::Int32:
		return Raw.GetValue<int32>() != 0;
	case EVariantTypes::Float:
		return Raw.GetValue<float>() > 0.5f;
	case EVariantTypes::Double:
		return Raw.GetValue<double>() > 0.5;
	default:
		return bDefaultValue;
	}
}

bool ShouldMuteWhenUnfocused(const UFGGameUserSettings* Settings)
{
	if (!Settings || !Settings->HasInitialized())
	{
		return false;
	}
	const bool bMuteSetting = ReadBoolAudioOption(Settings, TEXT("FG.MuteWhenMinimized"), true);
	return bMuteSetting && !FApp::HasFocus();
}

void GetBusOptionKeys(
	const EFantisAudioBus Bus,
	bool& OutUsesSfxMaster,
	const TCHAR*& OutCategoryKey,
	const TCHAR*& OutItemKey)
{
	OutUsesSfxMaster = true;
	OutCategoryKey = nullptr;
	OutItemKey = nullptr;
	switch (Bus)
	{
	case EFantisAudioBus::MasterOnly:
		OutUsesSfxMaster = false;
		break;
	case EFantisAudioBus::Dialogue:
		OutUsesSfxMaster = false;
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Dialogue");
		break;
	case EFantisAudioBus::Music:
		OutUsesSfxMaster = false;
		OutCategoryKey = TEXT("RTPC.Music_Bus_Volume");
		break;
	case EFantisAudioBus::UI:
		OutUsesSfxMaster = false;
		OutCategoryKey = TEXT("RTPC.Menu_Volume_UI");
		break;
	case EFantisAudioBus::Creatures:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Creatures");
		break;
	case EFantisAudioBus::Ambience:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Ambience");
		break;
	case EFantisAudioBus::Foley:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Foley");
		break;
	case EFantisAudioBus::Equipment:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		break;
	case EFantisAudioBus::Chainsaw:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Chainsaw_Bus_Volume");
		break;
	case EFantisAudioBus::Boombox:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Boombox_Bus_Volume");
		break;
	case EFantisAudioBus::ObjectScanner:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Object_Scanner_Bus_Volume");
		break;
	case EFantisAudioBus::MedicinalInhaler:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Medicinal_Inhaler_Bus_Volume");
		break;
	case EFantisAudioBus::Zipline:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Zipline_Bus_Volume");
		break;
	case EFantisAudioBus::Parachute:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Equipment");
		OutItemKey = TEXT("RTPC.Parachute_Bus_Volume");
		break;
	case EFantisAudioBus::Spell:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Weapons");
		OutItemKey = TEXT("RTPC.Nobelisk_Bus_Volume");
		break;
	case EFantisAudioBus::WeaponZapper:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Weapons");
		OutItemKey = TEXT("RTPC.Xeno_Zapper_Bus_Volume");
		break;
	case EFantisAudioBus::WeaponRifle:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Weapons");
		OutItemKey = TEXT("RTPC.Rifle_Bus_Volume");
		break;
	case EFantisAudioBus::VehicleTractor:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Vehicules");
		OutItemKey = TEXT("RTPC.Tractor_Bus_Volume");
		break;
	case EFantisAudioBus::Smelter:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Smelter_Bus_Volume");
		break;
	case EFantisAudioBus::Constructor:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Constructor_Bus_Volume");
		break;
	case EFantisAudioBus::Assembler:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Assembler_Bus_Volume");
		break;
	case EFantisAudioBus::Foundry:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Foundry_Bus_Volume");
		break;
	case EFantisAudioBus::Manufacturer:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Manufacturer_Bus_Volume");
		break;
	case EFantisAudioBus::Miner:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Miner_Bus_Volume");
		break;
	case EFantisAudioBus::PortableMiner:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Portable_Miner_Bus_Volume");
		break;
	case EFantisAudioBus::GeneratorBiomass:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Generator_Biomass_Bus_Volume");
		break;
	case EFantisAudioBus::GeneratorCoal:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Generator_Coal_Bus_Volume");
		break;
	case EFantisAudioBus::GeneratorFuel:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Generator_Fuel_Bus_Volume");
		break;
	case EFantisAudioBus::GeneratorGeoThermal:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Generator_Geo_Thermal_Bus_Volume");
		break;
	case EFantisAudioBus::GeneratorNuclear:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Generator_Nuclear_Bus_Volume");
		break;
	case EFantisAudioBus::WaterExtractor:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Water_Extractor_Bus_Volume");
		break;
	case EFantisAudioBus::OilExtractor:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Oil_Pump_Bus_Volume");
		break;
	case EFantisAudioBus::Refinery:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Refinery_Bus_Volume");
		break;
	case EFantisAudioBus::Packager:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Packager_Bus_Volume");
		break;
	case EFantisAudioBus::Blender:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Blender_Bus_Volume");
		break;
	case EFantisAudioBus::ParticleAccelerator:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Particle_Accelerator_Bus_Volume");
		break;
	case EFantisAudioBus::Converter:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Converter_Bus_Volume");
		break;
	case EFantisAudioBus::QuantumEncoder:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.QuantumEncoder_Bus_Volume");
		break;
	case EFantisAudioBus::AlienPowerBooster:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.AlienPowerBooster_Bus_Volume");
		break;
	case EFantisAudioBus::ResourceWell:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Resource_Well_Bus_Volume");
		break;
	case EFantisAudioBus::PipelinePump:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Pipeline_Pump_Bus_Volume");
		break;
	case EFantisAudioBus::PowerStorage:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Power_Storage_Bus_Volume");
		break;
	case EFantisAudioBus::AwesomeSink:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.AWESOME_Sink_Bus_Volume");
		break;
	case EFantisAudioBus::Mam:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.MAM_Bus_Volume");
		break;
	case EFantisAudioBus::JumpPad:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Jump_Pad_Bus_Volume");
		break;
	case EFantisAudioBus::HyperTube:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Hyper_Tube_Bus_Volume");
		break;
	case EFantisAudioBus::DronePort:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		OutItemKey = TEXT("RTPC.Drone_Port_Bus_Volume");
		break;
	case EFantisAudioBus::FactoryGeneric:
	default:
		OutCategoryKey = TEXT("RTPC.Menu_Volume_Factory");
		break;
	}
}

float ComputeEffectiveVolumeForBus(const EFantisAudioBus Bus, const float ExtraGain)
{
	const UFGGameUserSettings* Settings = UFGGameUserSettings::GetFGGameUserSettings();
	if (ShouldMuteWhenUnfocused(Settings))
	{
		return 0.0f;
	}

	if (Bus == EFantisAudioBus::Music
		&& ReadBoolAudioOption(Settings, TEXT("RTPC.AudioSetting_MuteMusic"), false))
	{
		return 0.0f;
	}

	const float Master = ReadFloatAudioOption(Settings, TEXT("RTPC.Menu_Volume_Master"));

	bool bUsesSfxMaster = true;
	const TCHAR* CatKey = nullptr;
	const TCHAR* ItemKey = nullptr;
	GetBusOptionKeys(Bus, bUsesSfxMaster, CatKey, ItemKey);

	const float Sfx = bUsesSfxMaster ? ReadFloatAudioOption(Settings, TEXT("RTPC.Menu_Volume_SoundEffects")) : 1.0f;
	const float CategoryVol = CatKey ? ReadFloatAudioOption(Settings, CatKey) : 1.0f;
	const float ItemVol = ItemKey ? ReadFloatAudioOption(Settings, ItemKey) : 1.0f;
	return FantisAudioCore::ComputeEffectiveVolume(Master, Sfx, CategoryVol, ItemVol, ExtraGain);
}

USoundWave* LoadSoundWaveCached(const TCHAR* AssetPath)
{
	if (!AssetPath || AssetPath[0] == TEXT('\0'))
	{
		return nullptr;
	}
	const FString Key(AssetPath);
	if (const TWeakObjectPtr<USoundWave>* Found = GSoundWaveCache.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}
	USoundWave* Loaded = LoadObject<USoundWave>(nullptr, AssetPath);
	if (IsValid(Loaded))
	{
		FFantisFactoryModule::KeepAssetAlive(Loaded);
		GSoundWaveCache.Add(Key, Loaded);
	}
	return Loaded;
}

USoundAttenuation* GetAttenuationPreset(const EFantisAttenuationPreset Preset)
{
	if (Preset == EFantisAttenuationPreset::None2D)
	{
		return nullptr;
	}
	if (const TWeakObjectPtr<USoundAttenuation>* Found = GAttenuationCache.Find(Preset))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}

	USoundAttenuation* Att = NewObject<USoundAttenuation>(GetTransientPackage());
	if (!IsValid(Att))
	{
		return nullptr;
	}

	FSoundAttenuationSettings& S = Att->Attenuation;
	S.bAttenuate = true;
	S.bSpatialize = true;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.dBAttenuationAtMax = -56.0f;
	S.bAttenuateWithLPF = true;

	switch (Preset)
	{
	case EFantisAttenuationPreset::MachineSmall:
		S.AttenuationShapeExtents = FVector(240.0f, 0.0f, 0.0f);
		S.FalloffDistance = 2600.0f;
		S.LPFRadiusMin = 500.0f;
		S.LPFRadiusMax = 2600.0f;
		S.LPFFrequencyAtMax = 2800.0f;
		break;
	case EFantisAttenuationPreset::MachineMedium:
		S.AttenuationShapeExtents = FVector(340.0f, 0.0f, 0.0f);
		S.FalloffDistance = 3600.0f;
		S.LPFRadiusMin = 700.0f;
		S.LPFRadiusMax = 3600.0f;
		S.LPFFrequencyAtMax = 2400.0f;
		break;
	case EFantisAttenuationPreset::MachineLarge:
		S.AttenuationShapeExtents = FVector(500.0f, 0.0f, 0.0f);
		S.FalloffDistance = 4800.0f;
		S.LPFRadiusMin = 900.0f;
		S.LPFRadiusMax = 4800.0f;
		S.LPFFrequencyAtMax = 2000.0f;
		break;
	case EFantisAttenuationPreset::Belt:
		S.AttenuationShapeExtents = FVector(150.0f, 0.0f, 0.0f);
		S.FalloffDistance = 1600.0f;
		S.LPFRadiusMin = 400.0f;
		S.LPFRadiusMax = 1600.0f;
		S.LPFFrequencyAtMax = 2600.0f;
		break;
	case EFantisAttenuationPreset::DistantBell:
		S.AttenuationShapeExtents = FVector(800.0f, 0.0f, 0.0f);
		S.FalloffDistance = 14000.0f;
		S.dBAttenuationAtMax = -44.0f;
		S.LPFRadiusMin = 1500.0f;
		S.LPFRadiusMax = 14000.0f;
		S.LPFFrequencyAtMax = 1400.0f;
		break;
	case EFantisAttenuationPreset::Boombox3D:
		S.AttenuationShapeExtents = FVector(280.0f, 0.0f, 0.0f);
		S.FalloffDistance = 4200.0f;
		S.LPFRadiusMin = 800.0f;
		S.LPFRadiusMax = 4200.0f;
		S.LPFFrequencyAtMax = 2400.0f;
		break;
	case EFantisAttenuationPreset::SkyDragon:
		S.AttenuationShapeExtents = FVector(3500.0f, 0.0f, 0.0f);
		S.FalloffDistance = 45000.0f;
		S.dBAttenuationAtMax = -42.0f;
		S.LPFRadiusMin = 8000.0f;
		S.LPFRadiusMax = 45000.0f;
		S.LPFFrequencyAtMax = 950.0f;
		break;
	case EFantisAttenuationPreset::CyclopsGiant:
		S.AttenuationShapeExtents = FVector(1600.0f, 0.0f, 0.0f);
		S.FalloffDistance = 12000.0f;
		S.dBAttenuationAtMax = -36.0f;
		S.LPFRadiusMin = 3000.0f;
		S.LPFRadiusMax = 12000.0f;
		S.LPFFrequencyAtMax = 1800.0f;
		break;
	case EFantisAttenuationPreset::CreatureCombat:
		S.AttenuationShapeExtents = FVector(1000.0f, 0.0f, 0.0f);
		S.FalloffDistance = 8500.0f;
		S.dBAttenuationAtMax = -38.0f;
		S.LPFRadiusMin = 2200.0f;
		S.LPFRadiusMax = 8500.0f;
		S.LPFFrequencyAtMax = 1900.0f;
		break;
	default:
		break;
	}

	FFantisFactoryModule::KeepAssetAlive(Att);
	GAttenuationCache.Add(Preset, Att);
	return Att;
}

USoundConcurrency* GetConcurrencyPreset(TWeakObjectPtr<USoundConcurrency>& CacheSlot, const int32 MaxCount, const EMaxConcurrentResolutionRule::Type Rule)
{
	if (CacheSlot.IsValid())
	{
		return CacheSlot.Get();
	}
	USoundConcurrency* Conc = NewObject<USoundConcurrency>(GetTransientPackage());
	if (IsValid(Conc))
	{
		Conc->Concurrency.MaxCount = MaxCount;
		Conc->Concurrency.ResolutionRule = Rule;
		FFantisFactoryModule::KeepAssetAlive(Conc);
		CacheSlot = Conc;
	}
	return Conc;
}

USoundConcurrency* GetMachineLoopConcurrency()
{
	return GetConcurrencyPreset(GConcurrencyMachines, 10, EMaxConcurrentResolutionRule::StopFarthestThenPreventNew);
}

USoundConcurrency* GetBeltLoopConcurrency()
{
	return GetConcurrencyPreset(GConcurrencyBelts, 3, EMaxConcurrentResolutionRule::StopFarthestThenPreventNew);
}

USoundConcurrency* GetAxeOneShotConcurrency()
{
	return GetConcurrencyPreset(GConcurrencyAxe, 3, EMaxConcurrentResolutionRule::StopOldest);
}

USoundConcurrency* GetSpellOneShotConcurrency()
{
	return GetConcurrencyPreset(GConcurrencySpell, 8, EMaxConcurrentResolutionRule::StopOldest);
}

USoundConcurrency* ResolveOneShotConcurrency(const EFantisAudioBus Bus)
{
	if (Bus == EFantisAudioBus::Spell)
	{
		return GetSpellOneShotConcurrency();
	}
	if (Bus == EFantisAudioBus::Equipment
		|| Bus == EFantisAudioBus::Chainsaw
		|| Bus == EFantisAudioBus::WeaponZapper
		|| Bus == EFantisAudioBus::WeaponRifle
		|| Bus == EFantisAudioBus::ObjectScanner
		|| Bus == EFantisAudioBus::MedicinalInhaler
		|| Bus == EFantisAudioBus::Zipline
		|| Bus == EFantisAudioBus::Parachute)
	{
		return GetAxeOneShotConcurrency();
	}
	return nullptr;
}

bool FindLocalListenerLocation(UWorld* World, FVector& OutLocation)
{
	if (!IsValid(World))
	{
		return false;
	}
	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		FRotator UnusedRot;
		PC->GetPlayerViewPoint(OutLocation, UnusedRot);
		return true;
	}
	return false;
}

const FFactoryAudioProfile* FindFactoryAudioProfile(const AActor* Actor)
{
	if (!IsValid(Actor))
	{
		return nullptr;
	}
	const FString ClsName = Actor->GetClass()->GetName();
	for (const FFactoryAudioProfile& Profile : kFactoryAudioProfiles)
	{
		if (ClsName.Contains(Profile.ClassMatch))
		{
			return &Profile;
		}
	}
	return nullptr;
}

bool IsOverriddenWwiseActor(const AActor* Actor, FString& OutClassName)
{
	if (!IsValid(Actor))
	{
		return false;
	}
	OutClassName = Actor->GetClass()->GetName();
	if (FindFactoryAudioProfile(Actor) != nullptr)
	{
		return true;
	}
	static const TCHAR* kAdditionalClasses[] = {
		TEXT("PortableMiner"),
		TEXT("Build_ConveyorBeltMk1"),
		TEXT("Build_ConveyorBeltMk2"),
		TEXT("Build_ConveyorBeltMk3"),
		TEXT("Build_ConveyorBeltMk4"),
		TEXT("Build_ConveyorBeltMk5"),
		TEXT("Build_ConveyorBeltMk6"),
		TEXT("Build_PowerPoleMk1"),
		TEXT("Build_PowerPoleMk2"),
		TEXT("Build_JumpPad"),
		TEXT("Build_LandingPad"),
		TEXT("Build_PipeHyper"),
		TEXT("Build_SpaceElevator"),
		TEXT("BP_ProjectAssembly"),
		TEXT("FGProjectAssembly"),
	};
	for (const TCHAR* Key : kAdditionalClasses)
	{
		if (OutClassName.Contains(Key))
		{
			return true;
		}
	}
	return false;
}

bool ShouldAlwaysAllowAkEvent(const FString& EventName)
{
	if (EventName.Contains(TEXT("AlienOverclocking")))
	{
		return true;
	}
	if (EventName.StartsWith(TEXT("Stop_"))
		|| EventName.StartsWith(TEXT("Play_UI_"))
		|| EventName.StartsWith(TEXT("Play_F_UI_"))
		|| EventName.StartsWith(TEXT("Play_BuildGun_"))
		|| EventName.StartsWith(TEXT("Play_F_BuildGun_"))
		|| EventName.StartsWith(TEXT("Play_Music_"))
		|| EventName.StartsWith(TEXT("Play_Player_")))
	{
		return true;
	}
	return false;
}

bool IsSpaceShipEventName(const FString& EventName)
{
	return EventName.Contains(TEXT("Play_Vehicle_SpaceShip"));
}

bool IsVanillaMantaAudioEvent(const FString& EventName, const AActor* OwnerActor)
{
	if (EventName.Contains(TEXT("Manta"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("SkyWhale"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Whale"), ESearchCase::IgnoreCase))
	{
		return true;
	}
	if (IsValid(OwnerActor))
	{
		const FString ClassName = OwnerActor->GetClass() ? OwnerActor->GetClass()->GetName() : FString();
		if (ClassName.Contains(TEXT("Manta"), ESearchCase::IgnoreCase)
			|| OwnerActor->GetName().Contains(TEXT("Manta"), ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool IsVanillaSpaceGiraffeReplacedAudioEvent(const FString& EventName)
{
	// Silence vanilla Bean whale-mumble VO, idle sounds, and quadruped footsteps (replaced by Cyclops Roar/Hurt/Death/Stomp),
	// while preserving Play_SpaceGiraffe_Bounce when jumping on the Cyclops's shoulders.
	return EventName.Contains(TEXT("SpaceGiraffe"), ESearchCase::IgnoreCase)
		&& !EventName.Contains(TEXT("Bounce"), ESearchCase::IgnoreCase);
}

bool IsVanillaSpitterReplacedAudioEvent(const FString& EventName)
{
	// Silence vanilla Spitter vocalizations, aggro growls, and spit launches (replaced by Drake & 3-Headed Hydra SFX),
	// while keeping projectile flight/impact explosions, footsteps, and MAM narrative VO events intact.
	if (!EventName.Contains(TEXT("Spitter"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Play_VO_"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Projectile"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("BompShot"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Impact"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Footstep"), ESearchCase::IgnoreCase))
	{
		return false;
	}
	return EventName.Contains(TEXT("_VO_"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Aggro"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Attack_Intro"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("_Shoot"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("SnipeShot"), ESearchCase::IgnoreCase);
}

bool IsVanillaOutroAdaVoEventName(const FString& EventName)
{
	const FTCHARToUTF8 Utf8(*EventName);
	return FantisNarrativeCore::IsVanillaOutroAdaVoEventName(std::string_view(Utf8.Get(), Utf8.Length()));
}

bool IsProjectAssemblySciFiEventName(const FString& EventName)
{
	if (IsVanillaOutroAdaVoEventName(EventName))
	{
		return true;
	}
	if (EventName.StartsWith(TEXT("Play_VO_")) || EventName.StartsWith(TEXT("Stop_")))
	{
		return false;
	}
	return EventName.Contains(TEXT("ProjectAssembly"))
		|| EventName.Contains(TEXT("BuildEffect_PA"))
		|| EventName.Contains(TEXT("PA_Sequence"))
		|| EventName.Contains(TEXT("PA_Launcher_UI"))
		|| EventName.Contains(TEXT("PA_Launche_UI"))
		|| EventName.Contains(TEXT("F_PA_Music"))
		|| EventName.Contains(TEXT("SpaceElevator_SendOff"))
		|| EventName.Contains(TEXT("SpaceElevator_StartUp"));
}

void TryPlayFantasyLaunchConsoleSFX(UWorld* World, const FString& EventName)
{
	if (!EventName.Contains(TEXT("PA_Launcher_UI")) && !EventName.Contains(TEXT("PA_Launche_UI")))
	{
		return;
	}
	if (EventName.Contains(TEXT("AmbienceLoop_Base"), ESearchCase::IgnoreCase))
	{
		return;
	}

	UWorld* PlayWorld = IsValid(World) ? World : (GEngine ? GEngine->GetCurrentPlayWorld() : nullptr);
	if (!IsValid(PlayWorld))
	{
		return;
	}

	static double GLastLaunchUiCueSec[4] = { -100.0, -100.0, -100.0, -100.0 };
	const double NowSec = FPlatformTime::Seconds();

	const TCHAR* AssetPath = nullptr;
	float Gain = 0.75f;
	float Pitch = 1.0f;
	int32 CatIdx = 0;

	if (EventName.Contains(TEXT("FinalLever"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Lever"), ESearchCase::IgnoreCase))
	{
		CatIdx = 3;
		AssetPath = TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_LeverThrow.SW_FF_LaunchUI_LeverThrow");
		Gain = 1.0f;
	}
	else if (EventName.Contains(TEXT("InstructionsMet"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Thruster_Lock"), ESearchCase::IgnoreCase))
	{
		CatIdx = 2;
		AssetPath = TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Chime.SW_FF_LaunchUI_Chime");
		Gain = 0.85f;
	}
	else if (EventName.Contains(TEXT("FinalizingPreparations"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("PreparationsComplete"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("AmbienceLoop_Step"), ESearchCase::IgnoreCase))
	{
		CatIdx = 1;
		AssetPath = TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_HarmonicPulse.SW_FF_LaunchUI_HarmonicPulse");
		Gain = 0.65f;
		int32 StepNum = 1;
		for (int32 S = 1; S <= 7; ++S)
		{
			if (EventName.Contains(FString::Printf(TEXT("Step%d"), S)))
			{
				StepNum = S;
				break;
			}
		}
		Pitch = 0.94f + 0.04f * static_cast<float>(StepNum);
	}
	else if (EventName.Contains(TEXT("Knob"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Switch"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Settings"), ESearchCase::IgnoreCase)
		|| EventName.Contains(TEXT("Thruster_Click"), ESearchCase::IgnoreCase))
	{
		CatIdx = 0;
		AssetPath = TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Click.SW_FF_LaunchUI_Click");
		Gain = 0.75f;
	}
	else
	{
		return;
	}

	if ((NowSec - GLastLaunchUiCueSec[CatIdx]) < 0.05)
	{
		return;
	}
	GLastLaunchUiCueSec[CatIdx] = NowSec;

	FFantisAudioPatcher::PlayOneShot2D(PlayWorld, AssetPath, EFantisAudioBus::UI, Gain, Pitch);
}

void TriggerDistantGuildBell(UWorld* World, const FVector& SourceLoc)
{
	const double NowSec = FPlatformTime::Seconds();
	if ((NowSec - GLastGuildBellWallSec) < kGuildBellCooldownSec)
	{
		return;
	}
	GLastGuildBellWallSec = NowSec;

	const TCHAR* BellPath = TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Keep_GuildBell.SW_FF_Keep_GuildBell");
	if (!SourceLoc.IsNearlyZero())
	{
		FFantisAudioPatcher::PlayOneShotAtLocation(
			World,
			BellPath,
			SourceLoc,
			EFantisAudioBus::FactoryGeneric,
			EFantisAttenuationPreset::DistantBell,
			0.48f,
			1.0f);
	}
	else if (IsValid(World))
	{
		FFantisAudioPatcher::PlayOneShot2D(World, BellPath, EFantisAudioBus::FactoryGeneric, 0.36f, 1.0f);
	}
}

void StartPortableMinerLoopIfNeeded(AFGPortableMiner* Miner)
{
	if (!IsValid(Miner) || Miner->IsActorBeingDestroyed())
	{
		return;
	}
	if (const TWeakObjectPtr<UAudioComponent>* Existing = GPortableMinerComps.Find(Miner))
	{
		if (Existing->IsValid() && (*Existing)->IsPlaying())
		{
			return;
		}
	}
	UAudioComponent* Comp = FFantisAudioPatcher::CreateTrackedLoop(
		Miner,
		Miner->GetRootComponent(),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_HandDredge_Active_Loop.SW_FF_HandDredge_Active_Loop"),
		EFantisAudioBus::PortableMiner,
		EFantisAttenuationPreset::MachineSmall,
		0.80f,
		false);
	if (IsValid(Comp))
	{
		GPortableMinerComps.Add(Miner, Comp);
	}
}

void StopPortableMinerLoop(AFGPortableMiner* Miner)
{
	if (!IsInGameThread() || !IsValid(Miner))
	{
		return;
	}
	if (TWeakObjectPtr<UAudioComponent>* Found = GPortableMinerComps.Find(Miner))
	{
		FFantisAudioPatcher::StopTrackedLoop(Found->Get(), 0.2f);
		GPortableMinerComps.Remove(Miner);
	}
}

bool ShouldScrubRocketNotifyName(const FString& Name)
{
	if (Name.Contains(TEXT("ShipLeftTakeoffNotify")) || Name.Contains(TEXT("OnInitialLand")))
	{
		return false;
	}
	return Name.Contains(TEXT("ShipThrustBurst"))
		|| Name.Contains(TEXT("ShipExhaust"))
		|| Name.Contains(TEXT("Play_Vehicle_SpaceShip"));
}

FString BuildBeltWavePath(const AFGBuildableConveyorBelt* Belt)
{
	const FString Cls = IsValid(Belt) ? Belt->GetClass()->GetName() : FString();
	if (Cls.Contains(TEXT("Mk6")))
	{
		return TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Belt_Arcane_Loop.SW_FF_Belt_Arcane_Loop");
	}
	if (Cls.Contains(TEXT("Mk3")) || Cls.Contains(TEXT("Mk4")) || Cls.Contains(TEXT("Mk5")))
	{
		return TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Belt_Clockwork_Loop.SW_FF_Belt_Clockwork_Loop");
	}
	if (Cls.Contains(TEXT("Mk2")))
	{
		return TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Belt_IronRiveted_Loop.SW_FF_Belt_IronRiveted_Loop");
	}
	return TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Belt_WoodRollers_Loop.SW_FF_Belt_WoodRollers_Loop");
}

void StopHandheldLoop(AActor* OwnerActor, const float FadeOutSec = 0.18f)
{
	if (!IsValid(OwnerActor))
	{
		return;
	}
	if (const TWeakObjectPtr<UAudioComponent>* Found = GHandheldLoopComps.Find(OwnerActor))
	{
		FFantisAudioPatcher::StopTrackedLoop(Found->Get(), FadeOutSec);
		GHandheldLoopComps.Remove(OwnerActor);
	}
	GHandheldLoopWavePaths.Remove(OwnerActor);
}

void StartOrSwitchHandheldLoop(
	AActor* OwnerActor,
	const TCHAR* WavePath,
	const EFantisAudioBus Bus,
	const bool bIs2D,
	const float BaseGain)
{
	if (!IsValid(OwnerActor) || OwnerActor->IsActorBeingDestroyed() || !WavePath || WavePath[0] == TEXT('\0'))
	{
		return;
	}
	const FString DesiredPath(WavePath);
	if (const TWeakObjectPtr<UAudioComponent>* Existing = GHandheldLoopComps.Find(OwnerActor))
	{
		const FString* ExistingPath = GHandheldLoopWavePaths.Find(OwnerActor);
		if (Existing->IsValid() && (*Existing)->IsPlaying() && ExistingPath && *ExistingPath == DesiredPath)
		{
			return;
		}
		FFantisAudioPatcher::StopTrackedLoop(Existing->Get(), 0.14f);
		GHandheldLoopComps.Remove(OwnerActor);
		GHandheldLoopWavePaths.Remove(OwnerActor);
	}
	UAudioComponent* Comp = FFantisAudioPatcher::CreateTrackedLoop(
		OwnerActor,
		OwnerActor->GetRootComponent(),
		WavePath,
		Bus,
		bIs2D ? EFantisAttenuationPreset::None2D : EFantisAttenuationPreset::MachineSmall,
		BaseGain,
		false);
	if (IsValid(Comp))
	{
		GHandheldLoopComps.Add(OwnerActor, Comp);
		GHandheldLoopWavePaths.Add(OwnerActor, DesiredPath);
	}
}

bool IsGuildTimberWagonActor(const AActor* Actor)
{
	if (!IsValid(Actor))
	{
		return false;
	}
	const FString ClsName = Actor->GetClass()->GetName();
	return ClsName.Contains(TEXT("Testa"), ESearchCase::IgnoreCase)
		|| ClsName.Contains(TEXT("Cyberwagon"), ESearchCase::IgnoreCase);
}

void StopGuildWagonRollLoop(AActor* OwnerActor, const float FadeOutSec = 0.28f)
{
	if (!IsValid(OwnerActor))
	{
		return;
	}
	if (const TWeakObjectPtr<UAudioComponent>* Found = GGuildWagonRollLoops.Find(OwnerActor))
	{
		FFantisAudioPatcher::StopTrackedLoop(Found->Get(), FadeOutSec);
		GGuildWagonRollLoops.Remove(OwnerActor);
	}
}

void StartGuildWagonRollLoop(AActor* OwnerActor)
{
	if (!IsValid(OwnerActor) || OwnerActor->IsActorBeingDestroyed())
	{
		return;
	}
	if (const TWeakObjectPtr<UAudioComponent>* Existing = GGuildWagonRollLoops.Find(OwnerActor))
	{
		if (Existing->IsValid())
		{
			return;
		}
		GGuildWagonRollLoops.Remove(OwnerActor);
	}
	UAudioComponent* Comp = FFantisAudioPatcher::CreateTrackedLoop(
		OwnerActor,
		OwnerActor->GetRootComponent(),
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_GuildWagon_RollLoop.SW_FF_GuildWagon_RollLoop"),
		EFantisAudioBus::VehicleTractor,
		EFantisAttenuationPreset::MachineLarge,
		0.85f,
		false);
	if (IsValid(Comp))
	{
		GGuildWagonRollLoops.Add(OwnerActor, Comp);
		// Start silent when parked; OnAudioRefreshTick scales volume & pitch smoothly with wagon speed.
		const float SpeedCms = OwnerActor->GetVelocity().Size();
		const float SpeedAlpha = FMath::Clamp((SpeedCms - 20.0f) / 1200.0f, 0.0f, 1.0f);
		const float GainScale = (SpeedCms < 20.0f) ? 0.0f : FMath::Lerp(0.24f, 1.0f, FMath::Pow(SpeedAlpha, 0.68f));
		const float Pitch = FMath::Lerp(0.82f, 1.24f, SpeedAlpha);
		FFantisAudioPatcher::UpdateTrackedLoop(Comp, GainScale, Pitch);
	}
}

void PlayEquipmentCue2DOr3D(
	UWorld* World,
	const FVector& Location,
	const TCHAR* AssetPath,
	const EFantisAudioBus Bus,
	const bool bIs2D,
	const float Gain,
	const float Pitch,
	const int32 CooldownSlot,
	const double CooldownSec)
{
	const double NowSec = FPlatformTime::Seconds();
	if (CooldownSlot >= 0 && CooldownSlot < 12)
	{
		if ((NowSec - GLastHandheldCueWallSec[CooldownSlot]) < CooldownSec)
		{
			return;
		}
		GLastHandheldCueWallSec[CooldownSlot] = NowSec;
	}
	if (bIs2D)
	{
		FFantisAudioPatcher::PlayOneShot2D(World, AssetPath, Bus, Gain, Pitch);
	}
	else
	{
		FFantisAudioPatcher::PlayOneShotAtLocation(World, AssetPath, Location, Bus, EFantisAttenuationPreset::MachineMedium, Gain, Pitch);
	}
}

EFantisSpellElement ResolveSpellElementFromHint(const FString& Hint)
{
	if (Hint.Contains(TEXT("Gas"), ESearchCase::IgnoreCase) || Hint.Contains(TEXT("Venom"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Venom;
	}
	if (Hint.Contains(TEXT("Shock"), ESearchCase::IgnoreCase) || Hint.Contains(TEXT("Tempest"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Tempest;
	}
	if (Hint.Contains(TEXT("Cluster"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Cluster;
	}
	if (Hint.Contains(TEXT("Nuke"), ESearchCase::IgnoreCase) || Hint.Contains(TEXT("Nova"), ESearchCase::IgnoreCase))
	{
		return EFantisSpellElement::Nova;
	}
	return EFantisSpellElement::Fireball;
}

EFantisSpellElement ResolveSpellElementFromActor(AActor* OwnerActor)
{
	AFGWeapon* Weapon = Cast<AFGWeapon>(OwnerActor);
	if (!IsValid(Weapon) && IsValid(OwnerActor))
	{
		TArray<AActor*> AttachedActors;
		OwnerActor->GetAttachedActors(AttachedActors);
		for (AActor* ChildActor : AttachedActors)
		{
			if (AFGWeapon* Candidate = Cast<AFGWeapon>(ChildActor))
			{
				if (Candidate->GetClass()->GetName().Contains(TEXT("NobeliskDetonator"), ESearchCase::IgnoreCase))
				{
					Weapon = Candidate;
					break;
				}
			}
		}
	}
	if (!IsValid(Weapon))
	{
		return EFantisSpellElement::Fireball;
	}

	if (const UFGAmmoType* AmmoDesc = Weapon->GetAmmoTypeDescriptor())
	{
		return ResolveSpellElementFromHint(AmmoDesc->GetClass()->GetName());
	}

	TArray<UStaticMeshComponent*> StaticComps;
	Weapon->GetComponents<UStaticMeshComponent>(StaticComps);
	for (const UStaticMeshComponent* SMC : StaticComps)
	{
		if (IsValid(SMC) && SMC->ComponentTags.Contains(TEXT("FF_NobeliskHandOrbMesh")))
		{
			if (const UStaticMesh* OrbMesh = SMC->GetStaticMesh())
			{
				return ResolveSpellElementFromHint(OrbMesh->GetName());
			}
		}
	}

	TArray<USkeletalMeshComponent*> SkelComps;
	Weapon->GetComponents<USkeletalMeshComponent>(SkelComps);
	for (const USkeletalMeshComponent* SkelComp : SkelComps)
	{
		if (!IsValid(SkelComp))
		{
			continue;
		}
		if (const USkeletalMesh* SkelAsset = SkelComp->GetSkeletalMeshAsset())
		{
			const FString SkelName = SkelAsset->GetName();
			if (SkelName.Contains(TEXT("Gas"), ESearchCase::IgnoreCase)
				|| SkelName.Contains(TEXT("Shock"), ESearchCase::IgnoreCase)
				|| SkelName.Contains(TEXT("Cluster"), ESearchCase::IgnoreCase)
				|| SkelName.Contains(TEXT("Nuke"), ESearchCase::IgnoreCase)
				|| SkelName.Contains(TEXT("Standard"), ESearchCase::IgnoreCase))
			{
				return ResolveSpellElementFromHint(SkelName);
			}
		}
	}
	return EFantisSpellElement::Fireball;
}

bool IsLocalPlayerActor(UWorld* World, AActor* Actor)
{
	if (!IsValid(World) || !IsValid(Actor))
	{
		return false;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	APawn* LocalPawn = PC ? PC->GetPawn() : nullptr;
	if (!IsValid(LocalPawn))
	{
		return false;
	}
	const AActor* LocalActor = LocalPawn;
	return Actor == LocalActor || Actor->GetOwner() == LocalActor || Actor->GetInstigator() == LocalPawn;
}

const TCHAR* GetSpellCastWavePath(const EFantisSpellElement Element)
{
	switch (Element)
	{
	case EFantisSpellElement::Venom:
		return TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Venom_Cast.SW_FF_Spell_Venom_Cast");
	case EFantisSpellElement::Tempest:
		return TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Tempest_Cast.SW_FF_Spell_Tempest_Cast");
	case EFantisSpellElement::Cluster:
		return TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Cluster_Cast.SW_FF_Spell_Cluster_Cast");
	case EFantisSpellElement::Nova:
		return TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Nova_Cast.SW_FF_Spell_Nova_Cast");
	case EFantisSpellElement::Fireball:
	default:
		return TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Fireball_Cast.SW_FF_Spell_Fireball_Cast");
	}
}

void PlaySpellCue2DOr3D(
	UWorld* World,
	const FVector& Location,
	const TCHAR* AssetPath,
	const bool bIs2D,
	const EFantisAttenuationPreset Preset,
	const float Gain,
	const float Pitch)
{
	if (bIs2D)
	{
		FFantisAudioPatcher::PlayOneShot2D(World, AssetPath, EFantisAudioBus::Spell, Gain, Pitch);
	}
	else
	{
		FFantisAudioPatcher::PlayOneShotAtLocation(World, AssetPath, Location, EFantisAudioBus::Spell, Preset, Gain, Pitch);
	}
}
} // namespace

bool FFantisAudioPatcher::InterceptAndHandleAkEvent(
	UAkAudioEvent* AkEvent,
	AActor* OwnerActor,
	const FVector& Location,
	UWorld* World)
{
	if (!IsInGameThread() || !IsValid(AkEvent))
	{
		return false;
	}

	const FString EventName = AkEvent->GetName();

	// Stop tracked native handheld & vehicle loops cleanly before vanilla Stop_* events fall through.
	if (EventName.StartsWith(TEXT("Stop_")))
	{
		if (EventName.Contains(TEXT("Zipline"), ESearchCase::IgnoreCase))
		{
			StopHandheldLoop(OwnerActor, 0.16f);
		}
		else if (EventName.Contains(TEXT("CyberWagon_Engine"), ESearchCase::IgnoreCase)
			|| (IsGuildTimberWagonActor(OwnerActor) && EventName.Contains(TEXT("Engine"), ESearchCase::IgnoreCase)))
		{
			StopGuildWagonRollLoop(OwnerActor, 0.28f);
			return true;
		}
		return false;
	}

	if (ShouldAlwaysAllowAkEvent(EventName))
	{
		return false;
	}

	UWorld* ResolvedWorld = IsValid(World) ? World : (IsValid(OwnerActor) ? OwnerActor->GetWorld() : nullptr);
	const FVector ResolvedLoc = (!Location.IsNearlyZero())
		? Location
		: (IsValid(OwnerActor) ? OwnerActor->GetActorLocation() : FVector::ZeroVector);

	// 0. Silence all vanilla Manta whale calls and ambient flight loops (replaced by Sky Dragon roars & fire breath).
	if (IsVanillaMantaAudioEvent(EventName, OwnerActor))
	{
		return true;
	}

	// 0b. Silence vanilla Bean (SpaceGiraffe) VO/footsteps and Spitter vocal/spit-launch events (replaced by Cyclops / Drake / Hydra SFX).
	if (IsVanillaSpaceGiraffeReplacedAudioEvent(EventName)
		|| IsVanillaSpitterReplacedAudioEvent(EventName))
	{
		return true;
	}

	// 1. Silence all TradingPost / Keep milestone rocket events and trigger distant Guild Bell on Launch.
	if (IsSpaceShipEventName(EventName))
	{
		if (EventName.Equals(TEXT("Play_Vehicle_SpaceShip_Rework_LiftOff"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("LiftOff_Impact")))
		{
			TriggerDistantGuildBell(ResolvedWorld, ResolvedLoc);
		}
		return true;
	}

	// 1b. Silence vanilla Project Assembly sky station build effects, thruster/wormhole sequence SFX, and launch console synth UI.
	if (IsProjectAssemblySciFiEventName(EventName))
	{
		TryPlayFantasyLaunchConsoleSFX(ResolvedWorld, EventName);
		return true;
	}

	// 1c. Guild Timber Wagon (Cyber Wagon) audio overhaul: vintage brass bulb horn + speed-reactive wooden wheel rolling loop.
	if (EventName.Contains(TEXT("CyberWagon_Horn"), ESearchCase::IgnoreCase))
	{
		if (!EventName.StartsWith(TEXT("Stop_"), ESearchCase::IgnoreCase))
		{
			const double NowSec = FPlatformTime::Seconds();
			if ((NowSec - GLastGuildWagonHornSec) >= 0.35)
			{
				GLastGuildWagonHornSec = NowSec;
				FFantisAudioPatcher::PlayOneShotAtLocation(
					ResolvedWorld,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_GuildWagon_Horn.SW_FF_GuildWagon_Horn"),
					ResolvedLoc,
					EFantisAudioBus::VehicleTractor,
					EFantisAttenuationPreset::MachineLarge,
					1.0f,
					FMath::FRandRange(0.96f, 1.04f));
			}
		}
		return true;
	}
	if (EventName.Contains(TEXT("CyberWagon_Engine"), ESearchCase::IgnoreCase))
	{
		StartGuildWagonRollLoop(OwnerActor);
		return true;
	}
	if (IsGuildTimberWagonActor(OwnerActor))
	{
		if (EventName.Contains(TEXT("Shutdown"), ESearchCase::IgnoreCase))
		{
			StopGuildWagonRollLoop(OwnerActor, 0.25f);
			return true;
		}
		if (EventName.Contains(TEXT("Engine"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Gear"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Transmission"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Tire"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Skid"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Turbo"), ESearchCase::IgnoreCase))
		{
			return true;
		}
	}

	// 2. Player-mounted Hypertube travel cues (owner may be character or world location).
	if (EventName.Contains(TEXT("HyperTube")) || EventName.Contains(TEXT("PipeHyper")))
	{
		if (EventName.Contains(TEXT("Enter")) || EventName.Contains(TEXT("Push")) || EventName.Contains(TEXT("Boost")))
		{
			const double NowSec = FPlatformTime::Seconds();
			if ((NowSec - GLastPneumaticIntakeWallSec) >= kPneumaticIntakeCooldownSec)
			{
				GLastPneumaticIntakeWallSec = NowSec;
				FFantisAudioPatcher::PlayOneShotAtLocation(
					ResolvedWorld,
					TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_PneumaticIntake_Whoosh.SW_FF_PneumaticIntake_Whoosh"),
					ResolvedLoc,
					EFantisAudioBus::HyperTube,
					EFantisAttenuationPreset::MachineMedium,
					0.90f,
					1.0f);
			}
		}
		return true;
	}

	// 2b. Arcane Grimoire & Elemental Spell Orb events.
	if (EventName.Contains(TEXT("Nobelisk"), ESearchCase::IgnoreCase))
	{
		const bool bLocal2D = IsLocalPlayerActor(ResolvedWorld, OwnerActor);
		const double NowSec = FPlatformTime::Seconds();

		if (EventName.StartsWith(TEXT("Stop_")))
		{
			return EventName.Contains(TEXT("Throw_Rope"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("Charge"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("Beep"), ESearchCase::IgnoreCase);
		}

		if (EventName.Contains(TEXT("Equip"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Reload"), ESearchCase::IgnoreCase))
		{
			if ((NowSec - GLastGrimoireEquipSec) >= 0.20)
			{
				GLastGrimoireEquipSec = NowSec;
				PlaySpellCue2DOr3D(
					ResolvedWorld,
					ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Grimoire_Equip.SW_FF_Grimoire_Equip"),
					bLocal2D,
					EFantisAttenuationPreset::MachineSmall,
					0.85f,
					FMath::FRandRange(0.97f, 1.03f));
			}
			return true;
		}

		// Throw windup / charge (Play_E_Nobelisk_Throw, ThrowCharge_3P, Throw_Rope):
		// suppress vanilla rope/charge audio silently without playing a bell cue.
		if (EventName.Contains(TEXT("ThrowCharge"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Charge"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Throw_Rope"), ESearchCase::IgnoreCase)
			|| (EventName.Contains(TEXT("Throw"), ESearchCase::IgnoreCase)
				&& !EventName.Contains(TEXT("Release"), ESearchCase::IgnoreCase)
				&& !EventName.Contains(TEXT("Explo"), ESearchCase::IgnoreCase)))
		{
			return true;
		}

		// Actual Orb throw release (1P Play_E_Nobelisk_Release & 3P Play_E_Nobelisk_ThrowRelease_3P):
		// play a clean bell-free elemental throw whoosh/cast — never the detonation bell cue.
		// Right-click detonation trigger is handled directly via AFGChargedWeapon::ExecuteSecondaryFire.
		if (EventName.Contains(TEXT("Release"), ESearchCase::IgnoreCase)
			&& !EventName.Contains(TEXT("Explo"), ESearchCase::IgnoreCase))
		{
			FFantisAudioPatcher::PlaySpellCastSFX(
				ResolvedWorld,
				ResolvedLoc,
				ResolveSpellElementFromActor(OwnerActor),
				bLocal2D,
				false);
			return true;
		}

		if (EventName.Contains(TEXT("Beep"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Armed"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Click"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Holster"), ESearchCase::IgnoreCase)
			|| EventName.Contains(TEXT("Switch"), ESearchCase::IgnoreCase))
		{
			return true;
		}

		// Allow physical explosion / gas / shock / nuke / impact debris layers to fall through cleanly.
		return false;
	}

	// 2c. Bespoke Handheld Equipment & Weapons (Warding Rod, Arcane Arquebus, Divining Compass,
	//     Herbal Elixir, Brass Pulley Zipline, Silk Glider). Thunder-Maul (Mace / ShockBaton),
	//     Steam Timber-Saw (Chainsaw), Jetpack, Hoverpack & Iron Bolt-Launcher keep vanilla audio.
	{
		const bool bLocal2D = IsLocalPlayerActor(ResolvedWorld, OwnerActor);

		// Warding Rod (Equip_ShockShank)
		if (EventName.Contains(TEXT("ShockShank"), ESearchCase::IgnoreCase))
		{
			if (EventName.Contains(TEXT("Equip"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_WardingRod_Equip.SW_FF_WardingRod_Equip"),
					EFantisAudioBus::WeaponZapper, bLocal2D, 0.82f, FMath::FRandRange(0.97f, 1.03f), 0, 0.18);
			}
			else
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_WardingRod_Strike.SW_FF_WardingRod_Strike"),
					EFantisAudioBus::WeaponZapper, bLocal2D, 0.88f, FMath::FRandRange(0.94f, 1.06f), 1, 0.12);
			}
			return true;
		}

		// Thunder-Maul (Mace / ShockBaton) keeps vanilla Xeno-Basher SFX, but suppress ShockBaton
		// AnimNotifies emitted by StunSpear montages when the player is wielding AFFWoodcuttersAxe.
		if (EventName.Contains(TEXT("ShockBaton"), ESearchCase::IgnoreCase))
		{
			bool bIsWoodcuttersAxe = IsValid(OwnerActor) && OwnerActor->IsA<AFFWoodcuttersAxe>();
			if (!bIsWoodcuttersAxe)
			{
				const AFGCharacterPlayer* OwnerChar = Cast<AFGCharacterPlayer>(OwnerActor);
				if (!IsValid(OwnerChar) && IsValid(OwnerActor))
				{
					OwnerChar = Cast<AFGCharacterPlayer>(OwnerActor->GetOwner());
				}
				if (IsValid(OwnerChar))
				{
					if (AFGEquipment* ArmsEquip = OwnerChar->GetEquipmentInSlot(EEquipmentSlot::ES_ARMS))
					{
						bIsWoodcuttersAxe = ArmsEquip->IsA<AFFWoodcuttersAxe>();
					}
				}
			}
			return bIsWoodcuttersAxe;
		}

		// Arcane Arquebus (Equip_Rifle)
		if (EventName.Contains(TEXT("Rifle"), ESearchCase::IgnoreCase)
			&& !EventName.Contains(TEXT("WorldImpact"), ESearchCase::IgnoreCase)
			&& !EventName.Contains(TEXT("Sprint_Foley"), ESearchCase::IgnoreCase))
		{
			if (EventName.Contains(TEXT("Reload"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Arquebus_Reload.SW_FF_Arquebus_Reload"),
					EFantisAudioBus::WeaponRifle, bLocal2D, 0.85f, FMath::FRandRange(0.97f, 1.03f), 3, 0.25);
			}
			else if (EventName.Contains(TEXT("Equip"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Arquebus_Equip.SW_FF_Arquebus_Equip"),
					EFantisAudioBus::WeaponRifle, bLocal2D, 0.82f, FMath::FRandRange(0.97f, 1.03f), 0, 0.18);
			}
			else if (EventName.Contains(TEXT("Homing"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Arquebus_Homing.SW_FF_Arquebus_Homing"),
					EFantisAudioBus::WeaponRifle, bLocal2D, 0.88f, FMath::FRandRange(0.95f, 1.05f), 5, 0.045);
			}
			else if (EventName.Contains(TEXT("Chaos"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Arquebus_Turbo.SW_FF_Arquebus_Turbo"),
					EFantisAudioBus::WeaponRifle, bLocal2D, 0.86f, FMath::FRandRange(0.94f, 1.06f), 5, 0.04);
			}
			else if (EventName.Contains(TEXT("GunShot"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("Fire"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Arquebus_Fire.SW_FF_Arquebus_Fire"),
					EFantisAudioBus::WeaponRifle, bLocal2D, 0.90f, FMath::FRandRange(0.95f, 1.05f), 5, 0.045);
			}
			return true;
		}

		// Divining Compass (Equip_ObjectScanner)
		if (EventName.Contains(TEXT("ObjectScanner"), ESearchCase::IgnoreCase))
		{
			if (EventName.Contains(TEXT("Static"), ESearchCase::IgnoreCase))
			{
				return true; // Suppress electronic static hiss
			}
			if (EventName.Contains(TEXT("RotateTarget"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Compass_Switch.SW_FF_Compass_Switch"),
					EFantisAudioBus::ObjectScanner, bLocal2D, 0.80f, FMath::FRandRange(0.96f, 1.04f), 6, 0.12);
			}
			else
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Compass_Ping.SW_FF_Compass_Ping"),
					EFantisAudioBus::ObjectScanner, bLocal2D, 0.78f, FMath::FRandRange(0.98f, 1.02f), 7, 0.08);
			}
			return true;
		}

		// Herbal Elixir Flask (Equip_MedKit)
		if (EventName.Contains(TEXT("MedKit"), ESearchCase::IgnoreCase))
		{
			if (EventName.Contains(TEXT("Equip"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Elixir_Equip.SW_FF_Elixir_Equip"),
					EFantisAudioBus::MedicinalInhaler, bLocal2D, 0.82f, FMath::FRandRange(0.97f, 1.03f), 8, 0.20);
			}
			else if (EventName.Contains(TEXT("Use"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Elixir_Drink.SW_FF_Elixir_Drink"),
					EFantisAudioBus::MedicinalInhaler, bLocal2D, 0.88f, FMath::FRandRange(0.97f, 1.03f), 8, 0.35);
			}
			return true;
		}

		// Brass Pulley Zipline (Equip_Zipline)
		if (EventName.Contains(TEXT("Zipline"), ESearchCase::IgnoreCase))
		{
			if (EventName.Contains(TEXT("UnTravelling"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("DeActivate"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("UnEquip"), ESearchCase::IgnoreCase))
			{
				StopHandheldLoop(OwnerActor, 0.16f);
			}
			else if (EventName.Contains(TEXT("Travelling"), ESearchCase::IgnoreCase))
			{
				StartOrSwitchHandheldLoop(OwnerActor,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Zipline_Ride_Loop.SW_FF_Zipline_Ride_Loop"),
					EFantisAudioBus::Zipline, bLocal2D, 0.78f);
			}
			else if (EventName.Contains(TEXT("Equip"), ESearchCase::IgnoreCase)
				|| EventName.Contains(TEXT("Activate"), ESearchCase::IgnoreCase))
			{
				PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
					TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Zipline_Equip.SW_FF_Zipline_Equip"),
					EFantisAudioBus::Zipline, bLocal2D, 0.80f, FMath::FRandRange(0.96f, 1.04f), 9, 0.18);
			}
			return true;
		}

		// Silk Glider (Equip_Parachute)
		if (EventName.Contains(TEXT("Parachute_Open"), ESearchCase::IgnoreCase))
		{
			PlayEquipmentCue2DOr3D(ResolvedWorld, ResolvedLoc,
				TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Glider_Open.SW_FF_Glider_Open"),
				EFantisAudioBus::Parachute, bLocal2D, 0.86f, FMath::FRandRange(0.96f, 1.04f), 9, 0.25);
			return true;
		}
	}

	// 3. Overridden Tier 0-4 buildings & logistics actors.
	FString OwnerClass;
	if (!IsOverriddenWwiseActor(OwnerActor, OwnerClass))
	{
		return false;
	}

	if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(OwnerActor))
	{
		if (EventName.Contains(TEXT("Conveyor")) || EventName.Contains(TEXT("Belt")))
		{
			FFantisAudioPatcher::HandleBeltStart(Belt);
			return true;
		}
		return false;
	}

	if (AFGPortableMiner* PortableMiner = Cast<AFGPortableMiner>(OwnerActor))
	{
		if (EventName.Contains(TEXT("Miner")) || EventName.Contains(TEXT("Portable")) || EventName.Contains(TEXT("Loop")))
		{
			StartPortableMinerLoopIfNeeded(PortableMiner);
			return true;
		}
		return false;
	}

	if (OwnerClass.Contains(TEXT("Build_JumpPad")))
	{
		if (EventName.Contains(TEXT("Jump")) || EventName.Contains(TEXT("Launch")) || EventName.Contains(TEXT("Bounce")))
		{
			FFantisAudioPatcher::PlayOneShotAtLocation(
				ResolvedWorld,
				TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Catapult_Launch.SW_FF_Catapult_Launch"),
				ResolvedLoc,
				EFantisAudioBus::JumpPad,
				EFantisAttenuationPreset::MachineMedium,
				0.95f,
				1.0f);
			return true;
		}
		return EventName.Contains(TEXT("Hum")) || EventName.Contains(TEXT("Idle"));
	}

	if (OwnerClass.Contains(TEXT("Build_LandingPad")))
	{
		if (EventName.Contains(TEXT("Landing")) || EventName.Contains(TEXT("Gel")) || EventName.Contains(TEXT("Pad")))
		{
			FFantisAudioPatcher::PlayOneShotAtLocation(
				ResolvedWorld,
				TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_Haystack_Land.SW_FF_Haystack_Land"),
				ResolvedLoc,
				EFantisAudioBus::JumpPad,
				EFantisAttenuationPreset::MachineMedium,
				0.95f,
				1.0f);
			return true;
		}
	}

	if (OwnerClass.Contains(TEXT("Build_Mam")))
	{
		if (EventName.Contains(TEXT("Complete")) || EventName.Contains(TEXT("Finish")) || EventName.Contains(TEXT("Unlock")))
		{
			FFantisAudioPatcher::PlayOneShotAtLocation(
				ResolvedWorld,
				TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Study_Complete.SW_FF_Study_Complete"),
				ResolvedLoc,
				EFantisAudioBus::Mam,
				EFantisAttenuationPreset::MachineSmall,
				0.90f,
				1.0f);
			return true;
		}
		if (EventName.Contains(TEXT("Mam")) || EventName.Contains(TEXT("MAM")))
		{
			if (AFGBuildableFactory* MamFactory = Cast<AFGBuildableFactory>(OwnerActor))
			{
				FFantisAudioPatcher::HandleFactoryStateRefresh(MamFactory, false);
			}
			return true;
		}
	}

	if (OwnerClass.Contains(TEXT("BP_ProjectAssembly")) || OwnerClass.Contains(TEXT("FGProjectAssembly")))
	{
		return IsVanillaOutroAdaVoEventName(EventName) || !EventName.StartsWith(TEXT("Play_VO_"));
	}

	if (OwnerClass.Contains(TEXT("Build_SpaceElevator")))
	{
		// Vanilla Space Elevator launch/seal sci-fi sounds are silenced here; SW_FF_Bifrost_Ascension
		// is triggered directly by FFantisVisualPatcher on construction finish and delayed Send.
		return true;
	}

	if (OwnerClass.Contains(TEXT("Build_PipeHyper")))
	{
		if (EventName.Contains(TEXT("Start")) || EventName.Contains(TEXT("Enter")) || EventName.Contains(TEXT("Push")))
		{
			const double NowSec = FPlatformTime::Seconds();
			if ((NowSec - GLastPneumaticIntakeWallSec) >= kPneumaticIntakeCooldownSec)
			{
				GLastPneumaticIntakeWallSec = NowSec;
				FFantisAudioPatcher::PlayOneShotAtLocation(
					ResolvedWorld,
					TEXT("/FantisFactoryMedia/Audio/SFX/Logistics/SW_FF_PneumaticIntake_Whoosh.SW_FF_PneumaticIntake_Whoosh"),
					ResolvedLoc,
					EFantisAudioBus::HyperTube,
					EFantisAttenuationPreset::MachineMedium,
					0.90f,
					1.0f);
			}
		}
		return true;
	}

	if (OwnerClass.Contains(TEXT("Build_PowerPoleMk1")) || OwnerClass.Contains(TEXT("Build_PowerPoleMk2")))
	{
		return true;
	}

	// Any other overridden factory machine event (active/idle/windup Wwise cues) is replaced by native loops.
	return true;
}

void FFantisAudioPatcher::ScrubTradingPostRocketNotifies()
{
	if (GbRocketAnimScrubbed)
	{
		return;
	}

	static const TCHAR* kAnimPaths[] = {
		TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Animation/TakingOff_01.TakingOff_01"),
		TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Animation/Land_01.Land_01"),
	};

	int32 TotalRemoved = 0;
	for (const TCHAR* AnimPath : kAnimPaths)
	{
		UAnimSequenceBase* Seq = LoadObject<UAnimSequence>(nullptr, AnimPath);
		if (!IsValid(Seq))
		{
			continue;
		}
		FFantisFactoryModule::KeepAssetAlive(Seq);

		const int32 RemovedThisSeq = Seq->Notifies.RemoveAll([](const FAnimNotifyEvent& Ev)
		{
			if (ShouldScrubRocketNotifyName(Ev.NotifyName.ToString()))
			{
				return true;
			}
			if (IsValid(Ev.Notify))
			{
				if (ShouldScrubRocketNotifyName(Ev.Notify->GetName())
					|| ShouldScrubRocketNotifyName(Ev.Notify->GetClass()->GetName()))
				{
					return true;
				}
			}
			if (IsValid(Ev.NotifyStateClass))
			{
				if (ShouldScrubRocketNotifyName(Ev.NotifyStateClass->GetName())
					|| ShouldScrubRocketNotifyName(Ev.NotifyStateClass->GetClass()->GetName()))
				{
					return true;
				}
			}
			return false;
		});

		if (RemovedThisSeq > 0)
		{
			Seq->SortNotifies();
			TotalRemoved += RemovedThisSeq;
		}
	}

	if (TotalRemoved > 0)
	{
		GbRocketAnimScrubbed = true;
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisAudioPatcher: Scrubbed %d rocket thruster/audio notifies from Keep TakingOff_01/Land_01 (gameplay notifies preserved)."),
			TotalRemoved);
	}
}

void FFantisAudioPatcher::ApplyAllAudioOverrides()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	ScrubTradingPostRocketNotifies();
}

float FFantisAudioPatcher::ComputeEffectiveVolumeForBus(const EFantisAudioBus Bus, const float ExtraGain)
{
	return ::ComputeEffectiveVolumeForBus(Bus, ExtraGain);
}

void FFantisAudioPatcher::RegisterManagedAudioComponent(
	UAudioComponent* Comp,
	const EFantisAudioBus Bus,
	const float BaseGain)
{
	if (!IsInGameThread() || IsRunningDedicatedServer() || IsRunningCommandlet() || !IsValid(Comp))
	{
		return;
	}
	FManagedAudioMeta Meta;
	Meta.Bus = Bus;
	Meta.BaseGain = BaseGain;
	GManagedAudioComps.Add(Comp, Meta);
}

void FFantisAudioPatcher::PlayOneShot2D(
	UWorld* World,
	const TCHAR* AssetPath,
	const EFantisAudioBus Bus,
	const float BaseGain,
	const float Pitch)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	USoundWave* Wave = LoadSoundWaveCached(AssetPath);
	if (!IsValid(Wave))
	{
		return;
	}
	const float Volume = ::ComputeEffectiveVolumeForBus(Bus, BaseGain);
	if (Volume <= 0.001f)
	{
		return;
	}
	USoundConcurrency* Conc = ResolveOneShotConcurrency(Bus);
	if (UAudioComponent* Comp = UGameplayStatics::SpawnSound2D(World, Wave, Volume, Pitch, 0.0f, Conc, false, true))
	{
		RegisterManagedAudioComponent(Comp, Bus, BaseGain);
	}
}

void FFantisAudioPatcher::PlayOneShotAtLocation(
	UWorld* World,
	const TCHAR* AssetPath,
	const FVector& Location,
	const EFantisAudioBus Bus,
	const EFantisAttenuationPreset Preset,
	const float BaseGain,
	const float Pitch)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	USoundWave* Wave = LoadSoundWaveCached(AssetPath);
	if (!IsValid(Wave))
	{
		return;
	}
	const float Volume = ::ComputeEffectiveVolumeForBus(Bus, BaseGain);
	if (Volume <= 0.001f)
	{
		return;
	}
	USoundAttenuation* Att = GetAttenuationPreset(Preset);
	USoundConcurrency* Conc = ResolveOneShotConcurrency(Bus);
	if (UAudioComponent* Comp = UGameplayStatics::SpawnSoundAtLocation(World, Wave, Location, FRotator::ZeroRotator, Volume, Pitch, 0.0f, Att, Conc, true))
	{
		RegisterManagedAudioComponent(Comp, Bus, BaseGain);
	}
}

void FFantisAudioPatcher::PlayOneShotAttached(
	USceneComponent* AttachTo,
	const TCHAR* AssetPath,
	const EFantisAudioBus Bus,
	const EFantisAttenuationPreset Preset,
	const float BaseGain,
	const float Pitch)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(AttachTo))
	{
		return;
	}
	USoundWave* Wave = LoadSoundWaveCached(AssetPath);
	if (!IsValid(Wave))
	{
		return;
	}
	const float Volume = ::ComputeEffectiveVolumeForBus(Bus, BaseGain);
	if (Volume <= 0.001f)
	{
		return;
	}
	USoundAttenuation* Att = GetAttenuationPreset(Preset);
	USoundConcurrency* Conc = ResolveOneShotConcurrency(Bus);
	if (UAudioComponent* Comp = UGameplayStatics::SpawnSoundAttached(
		Wave,
		AttachTo,
		NAME_None,
		FVector::ZeroVector,
		FRotator::ZeroRotator,
		EAttachLocation::KeepRelativeOffset,
		true,
		Volume,
		Pitch,
		0.0f,
		Att,
		Conc,
		true))
	{
		RegisterManagedAudioComponent(Comp, Bus, BaseGain);
	}
}

void FFantisAudioPatcher::PlaySpellCastSFX(
	UWorld* World,
	const FVector& Location,
	const EFantisSpellElement Element,
	const bool bIs2D,
	const bool bIsClusterSub)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	const double NowSec = FPlatformTime::Seconds();
	if (bIsClusterSub)
	{
		if ((NowSec - GLastSpellClusterSubCastSec) < 0.06)
		{
			return;
		}
		GLastSpellClusterSubCastSec = NowSec;
		PlayOneShotAtLocation(
			World,
			GetSpellCastWavePath(Element),
			Location,
			EFantisAudioBus::Spell,
			EFantisAttenuationPreset::MachineSmall,
			0.55f,
			FMath::FRandRange(1.16f, 1.32f));
		return;
	}

	if ((NowSec - GLastSpellCastSec) < 0.12)
	{
		return;
	}
	GLastSpellCastSec = NowSec;
	PlaySpellCue2DOr3D(
		World,
		Location,
		GetSpellCastWavePath(Element),
		bIs2D,
		EFantisAttenuationPreset::MachineMedium,
		0.92f,
		FMath::FRandRange(0.95f, 1.05f));
}

void FFantisAudioPatcher::PlaySpellStickSFX(
	UWorld* World,
	const FVector& Location,
	const EFantisSpellElement Element)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	const double NowSec = FPlatformTime::Seconds();
	if ((NowSec - GLastSpellStickSec) < 0.05)
	{
		return;
	}
	GLastSpellStickSec = NowSec;

	float Pitch = 1.00f;
	switch (Element)
	{
	case EFantisSpellElement::Venom:
		Pitch = 0.90f;
		break;
	case EFantisSpellElement::Tempest:
		Pitch = 1.14f;
		break;
	case EFantisSpellElement::Cluster:
		Pitch = 1.06f;
		break;
	case EFantisSpellElement::Nova:
		Pitch = 0.82f;
		break;
	case EFantisSpellElement::Fireball:
	default:
		Pitch = 1.00f;
		break;
	}
	PlayOneShotAtLocation(
		World,
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Orb_Stick.SW_FF_Spell_Orb_Stick"),
		Location,
		EFantisAudioBus::Spell,
		EFantisAttenuationPreset::MachineSmall,
		0.80f,
		Pitch);
}

void FFantisAudioPatcher::PlaySpellDetonateSFX(
	UWorld* World,
	const FVector& Location,
	const EFantisSpellElement Element,
	const bool bIsClusterSub)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	if (Element == EFantisSpellElement::Nova)
	{
		PlayOneShotAtLocation(
			World,
			TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Detonate_Nova.SW_FF_Spell_Detonate_Nova"),
			Location,
			EFantisAudioBus::Spell,
			EFantisAttenuationPreset::DistantBell,
			1.0f,
			1.0f);
		return;
	}

	float Pitch = 1.00f;
	switch (Element)
	{
	case EFantisSpellElement::Venom:
		Pitch = 0.86f;
		break;
	case EFantisSpellElement::Tempest:
		Pitch = 1.18f;
		break;
	case EFantisSpellElement::Cluster:
		Pitch = bIsClusterSub ? FMath::FRandRange(1.12f, 1.28f) : 0.98f;
		break;
	case EFantisSpellElement::Fireball:
	default:
		Pitch = 1.00f;
		break;
	}
	PlayOneShotAtLocation(
		World,
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Spell_Detonate_Elemental.SW_FF_Spell_Detonate_Elemental"),
		Location,
		EFantisAudioBus::Spell,
		EFantisAttenuationPreset::MachineLarge,
		bIsClusterSub ? 0.62f : 0.96f,
		Pitch);
}

void FFantisAudioPatcher::PlayGrimoireDetonateTriggerSFX(
	UWorld* World,
	const FVector& Location,
	const bool bIs2D)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(World))
	{
		return;
	}
	const double NowSec = FPlatformTime::Seconds();
	if ((NowSec - GLastGrimoireDetonateSec) < 0.15)
	{
		return;
	}
	GLastGrimoireDetonateSec = NowSec;
	PlaySpellCue2DOr3D(
		World,
		Location,
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Grimoire_Detonate.SW_FF_Grimoire_Detonate"),
		bIs2D,
		EFantisAttenuationPreset::MachineSmall,
		0.90f,
		FMath::FRandRange(0.97f, 1.03f));
}

UAudioComponent* FFantisAudioPatcher::CreateTrackedLoop(
	AActor* Owner,
	USceneComponent* AttachTo,
	const TCHAR* AssetPath,
	const EFantisAudioBus Bus,
	const EFantisAttenuationPreset Preset,
	const float BaseGain,
	const bool bUseBeltConcurrency)
{
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || !IsInGameThread() || !IsValid(Owner))
	{
		return nullptr;
	}
	USoundWave* Wave = LoadSoundWaveCached(AssetPath);
	if (!IsValid(Wave))
	{
		return nullptr;
	}

	USceneComponent* TargetParent = IsValid(AttachTo) ? AttachTo : Owner->GetRootComponent();
	if (!IsValid(TargetParent))
	{
		return nullptr;
	}

	UAudioComponent* Comp = NewObject<UAudioComponent>(Owner);
	if (!IsValid(Comp))
	{
		return nullptr;
	}

	Comp->bAutoDestroy = false;
	Comp->bAutoActivate = false;
	Comp->SetupAttachment(TargetParent);
	Comp->SetSound(Wave);
	Comp->bAllowSpatialization = (Preset != EFantisAttenuationPreset::None2D);
	Comp->SetAttenuationSettings(GetAttenuationPreset(Preset));
	if (USoundConcurrency* Conc = bUseBeltConcurrency ? GetBeltLoopConcurrency() : GetMachineLoopConcurrency())
	{
		Comp->ConcurrencySet.Add(Conc);
	}
	Comp->RegisterComponent();

	FTrackedLoopMeta Meta;
	Meta.Owner = Owner;
	Meta.Bus = Bus;
	Meta.BaseGain = BaseGain;
	Meta.DynamicGainScale = 1.0f;
	Meta.DynamicPitch = 1.0f;
	Meta.bIsFactory = Owner->IsA<AFGBuildableFactory>();
	Meta.bIsBelt = bUseBeltConcurrency;
	GTrackedLoops.Add(Comp, Meta);

	Comp->SetVolumeMultiplier(ComputeEffectiveVolumeForBus(Bus, BaseGain));
	Comp->SetPitchMultiplier(1.0f);
	Comp->Play(0.0f);
	return Comp;
}

void FFantisAudioPatcher::UpdateTrackedLoop(
	UAudioComponent* Comp,
	const float DynamicGainScale,
	const float DynamicPitch)
{
	if (!IsInGameThread() || !IsValid(Comp))
	{
		return;
	}
	FTrackedLoopMeta* Meta = GTrackedLoops.Find(Comp);
	if (!Meta)
	{
		return;
	}
	Meta->DynamicGainScale = FMath::Max(0.0f, DynamicGainScale);
	Meta->DynamicPitch = FMath::Clamp(DynamicPitch, 0.5f, 1.8f);

	const float TargetVol = ComputeEffectiveVolumeForBus(Meta->Bus, Meta->BaseGain * Meta->DynamicGainScale);
	Comp->SetVolumeMultiplier(TargetVol);
	Comp->SetPitchMultiplier(Meta->DynamicPitch);
	if (TargetVol > 0.001f && !Comp->IsPlaying())
	{
		Comp->Play(0.0f);
	}
}

void FFantisAudioPatcher::StopTrackedLoop(UAudioComponent* Comp, const float FadeOutSec)
{
	if (!IsInGameThread() || !IsValid(Comp))
	{
		return;
	}
	AActor* TrackedOwner = Comp->GetOwner();
	if (!TrackedOwner)
	{
		if (const FTrackedLoopMeta* Meta = GTrackedLoops.Find(Comp))
		{
			TrackedOwner = Meta->Owner.Get();
		}
	}
	GTrackedLoops.Remove(Comp);

	const UWorld* World = Comp->GetWorld();
	const bool bOwnerTearingDown = TrackedOwner != nullptr
		&& (TrackedOwner->IsActorBeingDestroyed() || TrackedOwner->HasAnyFlags(RF_BeginDestroyed | RF_FinishDestroyed));
	const bool bImmediateTeardown = IsEngineExitRequested()
		|| (World != nullptr && World->bIsTearingDown)
		|| bOwnerTearingDown;

	if (!bImmediateTeardown && Comp->IsPlaying() && FadeOutSec > 0.01f)
	{
		Comp->bAutoDestroy = true;
		Comp->FadeOut(FadeOutSec, 0.0f);
	}
	else
	{
		Comp->Stop();
		Comp->DestroyComponent();
	}
}

void FFantisAudioPatcher::HandleFactoryStateRefresh(AFGBuildableFactory* Factory, const bool bShouldBeActive)
{
	if (!IsInGameThread() || !IsValid(Factory) || Factory->IsActorBeingDestroyed())
	{
		return;
	}
	const FFactoryAudioProfile* Profile = FindFactoryAudioProfile(Factory);
	if (!Profile)
	{
		return;
	}

	const bool bActuallyActive = bShouldBeActive || Factory->IsProducing();
	const TCHAR* DesiredPath = bActuallyActive ? Profile->ActiveWavePath : Profile->IdleWavePath;
	const float DesiredGain = bActuallyActive ? Profile->ActiveGain : Profile->IdleGain;

	if (!DesiredPath || DesiredGain <= 0.001f)
	{
		HandleFactoryStop(Factory);
		return;
	}

	UAudioComponent* ExistingComp = nullptr;
	if (const TWeakObjectPtr<UAudioComponent>* Found = GFactoryLoopComps.Find(Factory))
	{
		ExistingComp = Found->Get();
	}

	const bool* PrevActivePtr = GFactoryLoopIsActiveState.Find(Factory);
	const bool bStateChanged = (!PrevActivePtr) || (*PrevActivePtr != bActuallyActive);

	if (IsValid(ExistingComp) && !bStateChanged && ExistingComp->IsPlaying())
	{
		const float Pitch = FantisAudioCore::ComputeOverclockPitch(Factory->GetCurrentPotential());
		UpdateTrackedLoop(ExistingComp, 1.0f, Pitch);
		return;
	}

	// Replace active vs idle loop cleanly if wave asset changed
	if (IsValid(ExistingComp))
	{
		const TCHAR* PrevPath = (PrevActivePtr && *PrevActivePtr) ? Profile->ActiveWavePath : Profile->IdleWavePath;
		if (PrevPath && FCString::Strcmp(PrevPath, DesiredPath) == 0 && ExistingComp->IsPlaying())
		{
			GFactoryLoopIsActiveState.Add(Factory, bActuallyActive);
			if (FTrackedLoopMeta* Meta = GTrackedLoops.Find(ExistingComp))
			{
				Meta->BaseGain = DesiredGain;
			}
			const float Pitch = FantisAudioCore::ComputeOverclockPitch(Factory->GetCurrentPotential());
			UpdateTrackedLoop(ExistingComp, 1.0f, Pitch);
			return;
		}
		StopTrackedLoop(ExistingComp, 0.2f);
	}

	UAudioComponent* NewComp = CreateTrackedLoop(
		Factory,
		Factory->GetRootComponent(),
		DesiredPath,
		Profile->Bus,
		Profile->Attenuation,
		DesiredGain,
		false);
	if (IsValid(NewComp))
	{
		const float Pitch = FantisAudioCore::ComputeOverclockPitch(Factory->GetCurrentPotential());
		UpdateTrackedLoop(NewComp, 1.0f, Pitch);
		GFactoryLoopComps.Add(Factory, NewComp);
		GFactoryLoopIsActiveState.Add(Factory, bActuallyActive);
	}
}

void FFantisAudioPatcher::HandleFactoryStop(AFGBuildableFactory* Factory)
{
	if (!IsInGameThread())
	{
		return;
	}
	if (const TWeakObjectPtr<UAudioComponent>* Found = GFactoryLoopComps.Find(Factory))
	{
		StopTrackedLoop(Found->Get(), 0.25f);
		GFactoryLoopComps.Remove(Factory);
	}
	GFactoryLoopIsActiveState.Remove(Factory);
}

void FFantisAudioPatcher::HandleBeltStart(AFGBuildableConveyorBelt* Belt)
{
	if (!IsInGameThread() || !IsAudioTrackedBeltClass(Belt) || Belt->IsActorBeingDestroyed() || !IsValid(Belt->mSplineComponent))
	{
		return;
	}

	FVector ListenerLoc = FVector::ZeroVector;
	if (!FindLocalListenerLocation(Belt->GetWorld(), ListenerLoc))
	{
		return;
	}

	const FVector NearestLoc = Belt->mSplineComponent->FindLocationClosestToWorldLocation(
		ListenerLoc,
		ESplineCoordinateSpace::World);
	if (FVector::DistSquared(ListenerLoc, NearestLoc) > kBeltStartCheckRadiusSq)
	{
		return;
	}

	if (const TWeakObjectPtr<UAudioComponent>* Found = GBeltLoopComps.Find(Belt))
	{
		if (UAudioComponent* Comp = Found->Get())
		{
			Comp->SetWorldLocation(NearestLoc);
			if (!Comp->IsPlaying())
			{
				Comp->Play(0.0f);
			}
			return;
		}
	}

	const FString WavePath = BuildBeltWavePath(Belt);
	UAudioComponent* Comp = CreateTrackedLoop(
		Belt,
		Belt->GetRootComponent(),
		*WavePath,
		EFantisAudioBus::FactoryGeneric,
		EFantisAttenuationPreset::Belt,
		0.72f,
		true);
	if (IsValid(Comp))
	{
		Comp->SetUsingAbsoluteLocation(true);
		Comp->SetWorldLocation(NearestLoc);
		GBeltLoopComps.Add(Belt, Comp);
	}
}

void FFantisAudioPatcher::HandleBeltRefresh(AFGBuildableConveyorBelt* Belt, const FVector& ListenerLoc)
{
	const TWeakObjectPtr<UAudioComponent>* Found = GBeltLoopComps.Find(Belt);
	if (!Found)
	{
		return;
	}
	UAudioComponent* Comp = Found->Get();
	if (!IsValid(Belt) || Belt->IsActorBeingDestroyed() || !Belt->GetIsSignificant() || !IsValid(Belt->mSplineComponent) || !IsValid(Comp))
	{
		StopTrackedLoop(Comp, 0.15f);
		GBeltLoopComps.Remove(Belt);
		return;
	}

	const FVector NearestLoc = Belt->mSplineComponent->FindLocationClosestToWorldLocation(
		ListenerLoc,
		ESplineCoordinateSpace::World);
	if (FVector::DistSquared(ListenerLoc, NearestLoc) > kBeltKeepAliveRadiusSq)
	{
		StopTrackedLoop(Comp, 0.25f);
		GBeltLoopComps.Remove(Belt);
		return;
	}

	Comp->SetWorldLocation(NearestLoc);
}

void FFantisAudioPatcher::HandleBoomboxStart(AFGBoomBoxPlayer* Player, const int32 SongIndex, const int32 OffsetMs)
{
	if (!IsInGameThread() || !IsValid(Player))
	{
		return;
	}
	UWorld* World = Player->GetWorld();
	if (!IsValid(World))
	{
		return;
	}

	const EFantisMixtapeId TapeId = ResolveCustomMixtapeId(Player->mState.mCurrentTape);
	if (TapeId == EFantisMixtapeId::None)
	{
		return;
	}
	const TCHAR* TrackPath = GetCustomTapeTrackPath(TapeId, SongIndex);
	const float TrackDur = GetCustomTapeTrackDuration(TapeId, SongIndex);
	USoundWave* Wave = LoadSoundWaveCached(TrackPath);
	if (!IsValid(Wave) || TrackDur <= 0.1f)
	{
		return;
	}

	HandleBoomboxStop(Player);

	const float OffsetSec = FMath::Clamp(static_cast<float>(OffsetMs) * 0.001f, 0.0f, FMath::Max(0.0f, TrackDur - 0.15f));
	const float RemainingSec = FMath::Max(0.15f, TrackDur - OffsetSec);

	USceneComponent* AttachTarget = IsValid(Player->mSceneRoot) ? Player->mSceneRoot.Get() : Player->GetRootComponent();
	UAudioComponent* Comp = NewObject<UAudioComponent>(Player);
	if (!IsValid(Comp))
	{
		return;
	}

	const bool bEquipment = Player->IsInEquipmentMode();
	Comp->bAutoDestroy = false;
	Comp->bAutoActivate = false;
	if (IsValid(AttachTarget))
	{
		Comp->SetupAttachment(AttachTarget);
	}
	Comp->SetSound(Wave);
	Comp->bAllowSpatialization = !bEquipment;
	Comp->SetAttenuationSettings(bEquipment ? nullptr : GetAttenuationPreset(EFantisAttenuationPreset::Boombox3D));
	Comp->RegisterComponent();

	const float EffectiveVol = ComputeEffectiveVolumeForBus(EFantisAudioBus::Boombox, FMath::Clamp(Player->mState.mVolume, 0.0f, 1.0f));
	Comp->SetVolumeMultiplier(EffectiveVol);
	Comp->Play(OffsetSec);

	Player->mState.mCurrentSongIx = SongIndex;
	Player->mState.mSongOffsetMS = FMath::RoundToInt(OffsetSec * 1000.0f);
	Player->mOffsetInSecondsWhenPlaybackStarted = OffsetSec;
	Player->mPlayingId = static_cast<AkPlayingID>(kMedievalBoomboxPlayingIdSentinel);

	World->GetTimerManager().ClearTimer(Player->mPlaybackEndTimerHandle);
	World->GetTimerManager().SetTimer(
		Player->mPlaybackEndTimerHandle,
		Player,
		&AFGBoomBoxPlayer::OnSongDurationTimerElapsed,
		RemainingSec,
		false);

	FBoomboxRuntimePlayback State;
	State.AudioComp = Comp;
	State.SongIndex = SongIndex;
	State.StartedWorldSeconds = World->GetTimeSeconds();
	State.StartOffsetSeconds = OffsetSec;
	State.DurationSeconds = TrackDur;
	GBoomboxPlaybacks.Add(Player, State);
}

void FFantisAudioPatcher::HandleBoomboxStop(AFGBoomBoxPlayer* Player)
{
	if (!IsInGameThread() || !IsValid(Player))
	{
		return;
	}
	if (UWorld* World = Player->GetWorld())
	{
		World->GetTimerManager().ClearTimer(Player->mPlaybackEndTimerHandle);
	}
	if (FBoomboxRuntimePlayback* Found = GBoomboxPlaybacks.Find(Player))
	{
		if (UAudioComponent* Comp = Found->AudioComp.Get())
		{
			Comp->Stop();
			Comp->DestroyComponent();
		}
		GBoomboxPlaybacks.Remove(Player);
	}
	if (Player->mPlayingId == static_cast<AkPlayingID>(kMedievalBoomboxPlayingIdSentinel))
	{
		Player->mPlayingId = AK_INVALID_PLAYING_ID;
	}
}

void FFantisAudioPatcher::HandleBoomboxModeChanged(AFGBoomBoxPlayer* Player)
{
	if (!IsInGameThread() || !IsValid(Player))
	{
		return;
	}
	FBoomboxRuntimePlayback* Found = GBoomboxPlaybacks.Find(Player);
	if (!Found || !Found->AudioComp.IsValid())
	{
		return;
	}

	float CurPos = Found->StartOffsetSeconds;
	float UnusedDur = Found->DurationSeconds;
	HandleBoomboxGetPosition(Player, CurPos, UnusedDur);

	UAudioComponent* Comp = Found->AudioComp.Get();
	const bool bEquipment = Player->IsInEquipmentMode();
	const bool bPlaying = Comp->IsPlaying();
	Comp->bAllowSpatialization = !bEquipment;
	Comp->SetAttenuationSettings(bEquipment ? nullptr : GetAttenuationPreset(EFantisAttenuationPreset::Boombox3D));
	if (bPlaying)
	{
		// Re-seek cleanly at current timestamp so UE5 applies 2D <-> 3D spatialization switch immediately
		if (UWorld* World = Player->GetWorld())
		{
			Found->StartedWorldSeconds = World->GetTimeSeconds();
		}
		Found->StartOffsetSeconds = CurPos;
		Comp->Stop();
		Comp->Play(CurPos);
	}
}

void FFantisAudioPatcher::HandleBoomboxVolumeChanged(AFGBoomBoxPlayer* Player)
{
	if (!IsInGameThread() || !IsValid(Player))
	{
		return;
	}
	if (FBoomboxRuntimePlayback* Found = GBoomboxPlaybacks.Find(Player))
	{
		if (UAudioComponent* Comp = Found->AudioComp.Get())
		{
			const float EffectiveVol = ComputeEffectiveVolumeForBus(
				EFantisAudioBus::Boombox,
				FMath::Clamp(Player->mState.mVolume, 0.0f, 1.0f));
			Comp->SetVolumeMultiplier(EffectiveVol);
		}
	}
}

bool FFantisAudioPatcher::HandleBoomboxGetPosition(AFGBoomBoxPlayer* Player, float& OutCurrentPos, float& OutMaxDur)
{
	if (!IsInGameThread() || !IsValid(Player))
	{
		return false;
	}
	if (const FBoomboxRuntimePlayback* Found = GBoomboxPlaybacks.Find(Player))
	{
		const UWorld* World = Player->GetWorld();
		const double Elapsed = IsValid(World) ? FMath::Max(0.0, World->GetTimeSeconds() - Found->StartedWorldSeconds) : 0.0;
		OutMaxDur = FMath::Max(0.1f, Found->DurationSeconds);
		OutCurrentPos = FMath::Clamp(Found->StartOffsetSeconds + static_cast<float>(Elapsed), 0.0f, OutMaxDur);
		return true;
	}
	return false;
}

bool FFantisAudioPatcher::HandleBoomboxFetchOffsetMs(AFGBoomBoxPlayer* Player)
{
	float CurPos = 0.0f;
	float MaxDur = 0.0f;
	if (!HandleBoomboxGetPosition(Player, CurPos, MaxDur))
	{
		return false;
	}
	Player->mState.mSongOffsetMS = FMath::RoundToInt(CurPos * 1000.0f);
	return true;
}

void OnAudioWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (!IsInGameThread() || !IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	TArray<TWeakObjectPtr<UAudioComponent>> CompsToStop;
	for (auto& Pair : GTrackedLoops)
	{
		UAudioComponent* Comp = Pair.Key.Get();
		AActor* Owner = Pair.Value.Owner.Get();
		if (!IsValid(Comp)
			|| Comp->GetWorld() == World
			|| !IsValid(Owner)
			|| Owner->GetWorld() == World)
		{
			if (IsValid(Comp))
			{
				Comp->Stop();
			}
			CompsToStop.Add(Pair.Key);
		}
	}
	for (const TWeakObjectPtr<UAudioComponent>& Key : CompsToStop)
	{
		GTrackedLoops.Remove(Key);
	}
	for (auto It = GManagedAudioComps.CreateIterator(); It; ++It)
	{
		UAudioComponent* Comp = It.Key().Get();
		if (!IsValid(Comp) || Comp->GetWorld() == World)
		{
			if (IsValid(Comp))
			{
				Comp->Stop();
			}
			It.RemoveCurrent();
		}
	}

	auto PruneActorCompMap = [World](TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<UAudioComponent>>& Map)
	{
		for (auto It = Map.CreateIterator(); It; ++It)
		{
			AActor* Act = It.Key().Get();
			UAudioComponent* Comp = It.Value().Get();
			if (!IsValid(Act) || Act->GetWorld() == World)
			{
				if (IsValid(Comp))
				{
					Comp->Stop();
				}
				It.RemoveCurrent();
			}
		}
	};

	PruneActorCompMap(GFactoryLoopComps);
	PruneActorCompMap(GBeltLoopComps);
	PruneActorCompMap(GPortableMinerComps);
	PruneActorCompMap(GHandheldLoopComps);
	PruneActorCompMap(GGuildWagonRollLoops);

	for (auto It = GFactoryLoopIsActiveState.CreateIterator(); It; ++It)
	{
		AActor* Act = It.Key().Get();
		if (!IsValid(Act) || Act->GetWorld() == World)
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GHandheldLoopWavePaths.CreateIterator(); It; ++It)
	{
		AActor* Act = It.Key().Get();
		if (!IsValid(Act) || Act->GetWorld() == World)
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GKnownAudioBelts.CreateIterator(); It; ++It)
	{
		AFGBuildableConveyorBelt* Belt = It->Get();
		if (!IsValid(Belt) || Belt->GetWorld() == World)
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = GBoomboxPlaybacks.CreateIterator(); It; ++It)
	{
		AFGBoomBoxPlayer* Player = It.Key().Get();
		if (!IsValid(Player) || Player->GetWorld() == World)
		{
			if (It.Value().AudioComp.IsValid())
			{
				It.Value().AudioComp->Stop();
			}
			It.RemoveCurrent();
		}
	}
}

bool FFantisAudioPatcher::OnAudioRefreshTick(const float /*DeltaTime*/)
{
	if (!IsInGameThread() || IsEngineExitRequested() || IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return true;
	}

	// 1. Prune stale tracked loops & refresh volumes / factory pitches
	TArray<TWeakObjectPtr<UAudioComponent>> StaleComps;
	TArray<AFGBuildableFactory*> FactoriesLostSignificance;
	for (auto& Pair : GTrackedLoops)
	{
		UAudioComponent* Comp = Pair.Key.Get();
		AActor* Owner = Pair.Value.Owner.Get();
		if (!IsValid(Comp) || !IsValid(Owner) || Owner->IsActorBeingDestroyed())
		{
			if (IsValid(Comp))
			{
				Comp->Stop();
			}
			StaleComps.Add(Pair.Key);
			continue;
		}
		if (Pair.Value.bIsFactory)
		{
			if (AFGBuildableFactory* Factory = Cast<AFGBuildableFactory>(Owner))
			{
				if (!Factory->GetIsSignificant())
				{
					FactoriesLostSignificance.Add(Factory);
					continue;
				}
				Pair.Value.DynamicPitch = FantisAudioCore::ComputeOverclockPitch(Factory->GetCurrentPotential());
			}
		}
		const float Vol = ComputeEffectiveVolumeForBus(Pair.Value.Bus, Pair.Value.BaseGain * Pair.Value.DynamicGainScale);
		Comp->SetVolumeMultiplier(Vol);
		Comp->SetPitchMultiplier(Pair.Value.DynamicPitch);
	}
	for (const TWeakObjectPtr<UAudioComponent>& Stale : StaleComps)
	{
		GTrackedLoops.Remove(Stale);
	}
	// Refresh live slider volume on all managed one-shots, Aldric VO, presentation music & finale audio
	for (auto It = GManagedAudioComps.CreateIterator(); It; ++It)
	{
		UAudioComponent* Comp = It.Key().Get();
		if (!IsValid(Comp) || !Comp->IsPlaying())
		{
			It.RemoveCurrent();
			continue;
		}
		const float Vol = ::ComputeEffectiveVolumeForBus(It.Value().Bus, It.Value().BaseGain);
		Comp->SetVolumeMultiplier(Vol);
	}
	for (AFGBuildableFactory* Factory : FactoriesLostSignificance)
	{
		HandleFactoryStop(Factory);
	}
	for (auto It = GFactoryLoopComps.CreateIterator(); It; ++It)
	{
		AActor* Fac = It.Key().Get();
		if (!IsValid(Fac) || Fac->IsActorBeingDestroyed())
		{
			if (UAudioComponent* Comp = It.Value().Get(); IsValid(Comp))
			{
				StopTrackedLoop(Comp, 0.0f);
			}
			It.RemoveCurrent();
		}
	}
	for (auto It = GFactoryLoopIsActiveState.CreateIterator(); It; ++It)
	{
		AActor* Fac = It.Key().Get();
		if (!IsValid(Fac) || Fac->IsActorBeingDestroyed())
		{
			It.RemoveCurrent();
		}
	}

	// 2. Clean up stopped Portable Miners
	TArray<TWeakObjectPtr<AActor>> StaleMiners;
	for (const auto& Pair : GPortableMinerComps)
	{
		AFGPortableMiner* Miner = Cast<AFGPortableMiner>(Pair.Key.Get());
		if (!IsValid(Miner) || Miner->IsActorBeingDestroyed() || !Miner->IsProducing() || !Pair.Value.IsValid())
		{
			if (Pair.Value.IsValid())
			{
				StopTrackedLoop(Pair.Value.Get(), 0.2f);
			}
			StaleMiners.Add(Pair.Key);
		}
	}
	for (const TWeakObjectPtr<AActor>& Key : StaleMiners)
	{
		GPortableMinerComps.Remove(Key);
	}

	// 2b. Clean up stale handheld equipment loops (unequipped / destroyed actors)
	TArray<TWeakObjectPtr<AActor>> StaleHandhelds;
	for (const auto& Pair : GHandheldLoopComps)
	{
		AActor* EqOwner = Pair.Key.Get();
		if (!IsValid(EqOwner) || EqOwner->IsActorBeingDestroyed() || !Pair.Value.IsValid())
		{
			if (Pair.Value.IsValid())
			{
				StopTrackedLoop(Pair.Value.Get(), 0.16f);
			}
			StaleHandhelds.Add(Pair.Key);
		}
	}
	for (const TWeakObjectPtr<AActor>& Key : StaleHandhelds)
	{
		GHandheldLoopComps.Remove(Key);
		GHandheldLoopWavePaths.Remove(Key);
	}

	// 2c. Update speed-reactive Guild Timber Wagon wooden wheel-rolling loops
	TArray<TWeakObjectPtr<AActor>> StaleWagons;
	for (const auto& Pair : GGuildWagonRollLoops)
	{
		AActor* Wagon = Pair.Key.Get();
		UAudioComponent* Comp = Pair.Value.Get();
		if (!IsValid(Wagon) || Wagon->IsActorBeingDestroyed() || !IsValid(Comp))
		{
			if (IsValid(Comp))
			{
				StopTrackedLoop(Comp, 0.22f);
			}
			StaleWagons.Add(Pair.Key);
			continue;
		}
		const float SpeedCms = Wagon->GetVelocity().Size();
		const float SpeedAlpha = FMath::Clamp((SpeedCms - 20.0f) / 1200.0f, 0.0f, 1.0f);
		const float TargetGainScale = (SpeedCms < 20.0f) ? 0.0f : FMath::Lerp(0.24f, 1.0f, FMath::Pow(SpeedAlpha, 0.68f));
		const float TargetPitch = FMath::Lerp(0.82f, 1.24f, SpeedAlpha);
		UpdateTrackedLoop(Comp, TargetGainScale, TargetPitch);
	}
	for (const TWeakObjectPtr<AActor>& Key : StaleWagons)
	{
		GGuildWagonRollLoops.Remove(Key);
	}

	// 3. Refresh nearest spline locations on active conveyor belt loops & start nearby significant belts
	if (!GBeltLoopComps.IsEmpty() || !GKnownAudioBelts.IsEmpty())
	{
		UWorld* BeltWorld = nullptr;
		for (const auto& Pair : GBeltLoopComps)
		{
			if (AActor* Belt = Pair.Key.Get())
			{
				BeltWorld = Belt->GetWorld();
				break;
			}
		}
		if (!BeltWorld)
		{
			for (const TWeakObjectPtr<AFGBuildableConveyorBelt>& BeltPtr : GKnownAudioBelts)
			{
				if (AFGBuildableConveyorBelt* Belt = BeltPtr.Get(); IsValid(Belt))
				{
					BeltWorld = Belt->GetWorld();
					break;
				}
			}
		}
		if (!BeltWorld && GEngine)
		{
			BeltWorld = GEngine->GetCurrentPlayWorld();
		}

		FVector ListenerLoc = FVector::ZeroVector;
		const bool bHasListener = FindLocalListenerLocation(BeltWorld, ListenerLoc);
		TArray<TWeakObjectPtr<AActor>> BeltsToCheck;
		GBeltLoopComps.GetKeys(BeltsToCheck);
		for (const TWeakObjectPtr<AActor>& BeltPtr : BeltsToCheck)
		{
			if (AFGBuildableConveyorBelt* Belt = Cast<AFGBuildableConveyorBelt>(BeltPtr.Get()); IsValid(Belt) && bHasListener)
			{
				HandleBeltRefresh(Belt, ListenerLoc);
			}
			else
			{
				if (const TWeakObjectPtr<UAudioComponent>* Found = GBeltLoopComps.Find(BeltPtr))
				{
					StopTrackedLoop(Found->Get(), 0.15f);
				}
				GBeltLoopComps.Remove(BeltPtr);
			}
		}

		if (!GKnownAudioBelts.IsEmpty())
		{
			TArray<TWeakObjectPtr<AFGBuildableConveyorBelt>> StaleBelts;
			for (const TWeakObjectPtr<AFGBuildableConveyorBelt>& BeltPtr : GKnownAudioBelts)
			{
				AFGBuildableConveyorBelt* Belt = BeltPtr.Get();
				if (!IsValid(Belt) || Belt->IsActorBeingDestroyed())
				{
					StaleBelts.Add(BeltPtr);
					continue;
				}
				if (bHasListener && Belt->GetIsSignificant() && !GBeltLoopComps.Contains(Belt) && IsValid(Belt->mSplineComponent))
				{
					const double CoarseRadius = Belt->mSplineComponent->Bounds.SphereRadius + 1900.0;
					if (FVector::DistSquared(ListenerLoc, Belt->mSplineComponent->Bounds.Origin) <= CoarseRadius * CoarseRadius)
					{
						HandleBeltStart(Belt);
					}
				}
			}
			for (const TWeakObjectPtr<AFGBuildableConveyorBelt>& Stale : StaleBelts)
			{
				GKnownAudioBelts.Remove(Stale);
			}
		}
	}

	// 4. Refresh live Boombox volumes
	TArray<TWeakObjectPtr<AFGBoomBoxPlayer>> StaleBoomboxes;
	for (const auto& Pair : GBoomboxPlaybacks)
	{
		AFGBoomBoxPlayer* Player = Pair.Key.Get();
		if (!IsValid(Player) || Player->IsActorBeingDestroyed() || !Pair.Value.AudioComp.IsValid())
		{
			if (Pair.Value.AudioComp.IsValid())
			{
				Pair.Value.AudioComp->Stop();
				Pair.Value.AudioComp->DestroyComponent();
			}
			StaleBoomboxes.Add(Pair.Key);
			continue;
		}
		HandleBoomboxVolumeChanged(Player);
	}
	for (const TWeakObjectPtr<AFGBoomBoxPlayer>& Key : StaleBoomboxes)
	{
		GBoomboxPlaybacks.Remove(Key);
	}

	return true;
}

void FFantisAudioPatcher::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningDedicatedServer() || IsRunningCommandlet() || GbAudioHooksInstalled)
	{
		return;
	}
	GbAudioHooksInstalled = true;

	using FPostOnGameObjectSig = AkPlayingID(UAkAudioEvent::*)(
		UAkGameObject*,
		const FOnAkPostEventCallback*,
		AkCallbackFunc,
		void*,
		const AkCallbackType,
		FWaitEndOfEventAction*,
		const EAkAudioContext);

	using FPostAtLocationSig = AkPlayingID(UAkAudioEvent::*)(
		const FVector&,
		const FRotator&,
		const UWorld*,
		const FOnAkPostEventCallback*,
		AkCallbackFunc,
		void*,
		const AkCallbackType,
		FWaitEndOfEventAction*,
		const EAkAudioContext);

	GAkPostGameObjectHandle = SUBSCRIBE_METHOD_EXPLICIT(
		FPostOnGameObjectSig,
		UAkAudioEvent::PostOnGameObject,
		[](auto& Scope, UAkAudioEvent* Self, UAkGameObject* GameObject,
		   const FOnAkPostEventCallback* /*Delegate*/, AkCallbackFunc /*Callback*/, void* /*Cookie*/,
		   const AkCallbackType /*CallbackMask*/, FWaitEndOfEventAction* /*LatentAction*/,
		   const EAkAudioContext /*AudioContext*/)
		{
			AActor* OwnerActor = IsValid(GameObject) ? GameObject->GetOwner() : nullptr;
			const FVector Loc = IsValid(GameObject) ? GameObject->GetComponentLocation() : FVector::ZeroVector;
			UWorld* World = IsValid(GameObject) ? GameObject->GetWorld() : nullptr;
			if (InterceptAndHandleAkEvent(Self, OwnerActor, Loc, World))
			{
				Scope.Override(AK_INVALID_PLAYING_ID);
			}
		});

	GAkPostAtLocationHandle = SUBSCRIBE_METHOD_EXPLICIT(
		FPostAtLocationSig,
		UAkAudioEvent::PostAtLocation,
		[](auto& Scope, UAkAudioEvent* Self, const FVector& Location, const FRotator& /*Orientation*/,
		   const UWorld* World, const FOnAkPostEventCallback* /*Delegate*/, AkCallbackFunc /*Callback*/,
		   void* /*Cookie*/, const AkCallbackType /*CallbackMask*/, FWaitEndOfEventAction* /*LatentAction*/,
		   const EAkAudioContext /*AudioContext*/)
		{
			if (InterceptAndHandleAkEvent(Self, nullptr, Location, const_cast<UWorld*>(World)))
			{
				Scope.Override(AK_INVALID_PLAYING_ID);
			}
		});

	GAkPostGameObjectIdHandle = SUBSCRIBE_UOBJECT_METHOD(
		UAkAudioEvent,
		PostOnGameObjectID,
		[](auto& Scope, UAkAudioEvent* Self, const AkGameObjectID /*GameObjectID*/,
		   const FOnAkPostEventCallback* /*Delegate*/, AkCallbackFunc /*Callback*/, void* /*Cookie*/,
		   const AkCallbackType /*CallbackMask*/, FWaitEndOfEventAction* /*LatentAction*/,
		   const EAkAudioContext /*AudioContext*/)
		{
			if (!IsInGameThread() || !IsValid(Self))
			{
				return;
			}
			const FString EventName = Self->GetName();
			if (ShouldAlwaysAllowAkEvent(EventName))
			{
				return;
			}
			if (IsSpaceShipEventName(EventName))
			{
				if (EventName.Equals(TEXT("Play_Vehicle_SpaceShip_Rework_LiftOff"), ESearchCase::IgnoreCase))
				{
					UWorld* World = GEngine ? GEngine->GetCurrentPlayWorld() : nullptr;
					TriggerDistantGuildBell(World, FVector::ZeroVector);
				}
				Scope.Override(AK_INVALID_PLAYING_ID);
			}
			else if (IsVanillaMantaAudioEvent(EventName, nullptr)
				|| IsVanillaSpaceGiraffeReplacedAudioEvent(EventName)
				|| IsVanillaSpitterReplacedAudioEvent(EventName))
			{
				Scope.Override(AK_INVALID_PLAYING_ID);
			}
			else if (IsProjectAssemblySciFiEventName(EventName))
			{
				UWorld* World = GEngine ? GEngine->GetCurrentPlayWorld() : nullptr;
				TryPlayFantasyLaunchConsoleSFX(World, EventName);
				Scope.Override(AK_INVALID_PLAYING_ID);
			}
		});

	GFactoryStartProdHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStartProductionLoopEffects,
		[](AFGBuildableFactory* Self, const bool /*didStartProducing*/)
		{
			HandleFactoryStateRefresh(Self, true);
		});

	GFactoryStopProdHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStopProductionLoopEffects,
		[](AFGBuildableFactory* Self, const bool /*didStopProducing*/)
		{
			if (IsValid(Self))
			{
				HandleFactoryStateRefresh(Self, false);
			}
		});

	GFactoryStartIdleHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStartIdlingLoopEffects,
		[](AFGBuildableFactory* Self, const bool /*didGainPower*/)
		{
			if (IsValid(Self))
			{
				HandleFactoryStateRefresh(Self, Self->IsProducing());
			}
		});

	GFactoryStopIdleHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildableFactory::TryStopIdlingLoopEffects,
		[](AFGBuildableFactory* Self, const bool /*didLosePower*/)
		{
			if (IsValid(Self))
			{
				if (Self->IsProducing())
				{
					HandleFactoryStateRefresh(Self, true);
				}
				else
				{
					HandleFactoryStop(Self);
				}
			}
		});

	// TryStart*/TryStop* hooks have ThisAdjustment == 0 and fire on significance changes; OnAudioRefreshTick prunes !GetIsSignificant().
	GFactoryBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildableFactory,
		BeginPlay,
		[](AFGBuildableFactory* Self)
		{
			if (IsValid(Self) && Self->GetIsSignificant() && (Self->IsProducing() || Self->HasPower()))
			{
				HandleFactoryStateRefresh(Self, Self->IsProducing());
			}
		});

	GFactoryEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBuildableFactory,
		EndPlay,
		[](auto& /*Scope*/, AFGBuildableFactory* Self, const EEndPlayReason::Type /*EndPlayReason*/)
		{
			HandleFactoryStop(Self);
		});

	GPortableMinerStopHandle = SUBSCRIBE_METHOD(
		AFGPortableMiner::StopProducing,
		[](auto& /*Scope*/, AFGPortableMiner* Self)
		{
			StopPortableMinerLoop(Self);
		});

	GBeltBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildableConveyorBelt,
		BeginPlay,
		[](AFGBuildableConveyorBelt* Self)
		{
			if (IsAudioTrackedBeltClass(Self) && !Self->IsActorBeingDestroyed())
			{
				GKnownAudioBelts.Add(Self);
				if (Self->GetIsSignificant())
				{
					HandleBeltStart(Self);
				}
			}
		});

	GBeltEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBuildableConveyorBelt,
		EndPlay,
		[](auto& /*Scope*/, AFGBuildableConveyorBelt* Self, const EEndPlayReason::Type /*EndPlayReason*/)
		{
			if (const TWeakObjectPtr<UAudioComponent>* Found = GBeltLoopComps.Find(Self))
			{
				StopTrackedLoop(Found->Get(), 0.1f);
				GBeltLoopComps.Remove(Self);
			}
			GKnownAudioBelts.Remove(Self);
		});

	GBoomboxStartHandle = SUBSCRIBE_METHOD(
		AFGBoomBoxPlayer::StartPlayingNoNotify,
		[](auto& Scope, AFGBoomBoxPlayer* Self, const int32 song, const int32 offsetMs)
		{
			if (IsValid(Self) && ResolveCustomMixtapeId(Self->mState.mCurrentTape) != EFantisMixtapeId::None)
			{
				HandleBoomboxStart(Self, song, offsetMs);
				Scope.Cancel();
			}
		});

	GBoomboxStopHandle = SUBSCRIBE_METHOD(
		AFGBoomBoxPlayer::StopPlayingNoNotify,
		[](auto& Scope, AFGBoomBoxPlayer* Self)
		{
			if (IsValid(Self)
				&& (ResolveCustomMixtapeId(Self->mState.mCurrentTape) != EFantisMixtapeId::None
					|| GBoomboxPlaybacks.Contains(Self)))
			{
				HandleBoomboxStop(Self);
				Scope.Cancel();
			}
		});

	GBoomboxGetPosHandle = SUBSCRIBE_METHOD(
		AFGBoomBoxPlayer::GetCurrentPlaybackPosition,
		[](auto& Scope, AFGBoomBoxPlayer* Self, float& out_currentPosition, float& out_maxDuration)
		{
			if (HandleBoomboxGetPosition(Self, out_currentPosition, out_maxDuration))
			{
				Scope.Cancel();
			}
		});

	GBoomboxFetchOffsetHandle = SUBSCRIBE_METHOD(
		AFGBoomBoxPlayer::FetchCurrentSongOffsetMS,
		[](auto& Scope, AFGBoomBoxPlayer* Self)
		{
			if (HandleBoomboxFetchOffsetMs(Self))
			{
				Scope.Cancel();
			}
		});

	GBoomboxSetVolHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBoomBoxPlayer::SetAudioVolumeLocally,
		[](AFGBoomBoxPlayer* Self, float /*normalizedVolume*/, bool /*notifyListeners*/)
		{
			HandleBoomboxVolumeChanged(Self);
		});

	GBoomboxModeChangedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBoomBoxPlayer,
		OnModeChanged_Implementation,
		[](AFGBoomBoxPlayer* Self)
		{
			HandleBoomboxModeChanged(Self);
		});

	GBoomboxEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD(
		AFGBoomBoxPlayer,
		EndPlay,
		[](auto& /*Scope*/, AFGBoomBoxPlayer* Self, const EEndPlayReason::Type /*EndPlayReason*/)
		{
			HandleBoomboxStop(Self);
		});

	if (!GAudioWorldCleanupHandle.IsValid())
	{
		GAudioWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&OnAudioWorldCleanup);
	}

	GRefreshTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateStatic(&FFantisAudioPatcher::OnAudioRefreshTick),
		0.25f);

	UE_LOG(LogFantisFactory, Log, TEXT("FFantisAudioPatcher: Installed acoustic audio runtime hooks."));
}

void FFantisAudioPatcher::UninstallRuntimeHooks()
{
	if (!GbAudioHooksInstalled)
	{
		return;
	}
	GbAudioHooksInstalled = false;
	GbRocketAnimScrubbed = false;

	if (GAudioWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GAudioWorldCleanupHandle);
		GAudioWorldCleanupHandle.Reset();
	}

	if (GRefreshTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GRefreshTickerHandle);
		GRefreshTickerHandle.Reset();
	}

	TArray<TWeakObjectPtr<UAudioComponent>> LoopsToStop;
	GTrackedLoops.GetKeys(LoopsToStop);
	for (const TWeakObjectPtr<UAudioComponent>& CompPtr : LoopsToStop)
	{
		StopTrackedLoop(CompPtr.Get(), 0.0f);
	}
	GTrackedLoops.Reset();
	for (auto& Pair : GManagedAudioComps)
	{
		if (UAudioComponent* Comp = Pair.Key.Get(); IsValid(Comp))
		{
			Comp->Stop();
		}
	}
	GManagedAudioComps.Reset();
	GFactoryLoopComps.Reset();
	GFactoryLoopIsActiveState.Reset();
	GBeltLoopComps.Reset();
	GKnownAudioBelts.Reset();
	GPortableMinerComps.Reset();
	GHandheldLoopComps.Reset();
	GHandheldLoopWavePaths.Reset();
	GGuildWagonRollLoops.Reset();

	TArray<TWeakObjectPtr<AFGBoomBoxPlayer>> BoomboxesToStop;
	GBoomboxPlaybacks.GetKeys(BoomboxesToStop);
	for (const TWeakObjectPtr<AFGBoomBoxPlayer>& PlayerPtr : BoomboxesToStop)
	{
		HandleBoomboxStop(PlayerPtr.Get());
	}
	GBoomboxPlaybacks.Reset();

	using FPostOnGameObjectSig = AkPlayingID(UAkAudioEvent::*)(
		UAkGameObject*,
		const FOnAkPostEventCallback*,
		AkCallbackFunc,
		void*,
		const AkCallbackType,
		FWaitEndOfEventAction*,
		const EAkAudioContext);

	using FPostAtLocationSig = AkPlayingID(UAkAudioEvent::*)(
		const FVector&,
		const FRotator&,
		const UWorld*,
		const FOnAkPostEventCallback*,
		AkCallbackFunc,
		void*,
		const AkCallbackType,
		FWaitEndOfEventAction*,
		const EAkAudioContext);

	if (GAkPostGameObjectHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD_EXPLICIT(FPostOnGameObjectSig, UAkAudioEvent::PostOnGameObject, GAkPostGameObjectHandle);
		GAkPostGameObjectHandle.Reset();
	}
	if (GAkPostAtLocationHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD_EXPLICIT(FPostAtLocationSig, UAkAudioEvent::PostAtLocation, GAkPostAtLocationHandle);
		GAkPostAtLocationHandle.Reset();
	}
	if (GAkPostGameObjectIdHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(UAkAudioEvent, PostOnGameObjectID, GAkPostGameObjectIdHandle);
		GAkPostGameObjectIdHandle.Reset();
	}
	if (GFactoryStartProdHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartProductionLoopEffects, GFactoryStartProdHandle);
		GFactoryStartProdHandle.Reset();
	}
	if (GFactoryStopProdHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStopProductionLoopEffects, GFactoryStopProdHandle);
		GFactoryStopProdHandle.Reset();
	}
	if (GFactoryStartIdleHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStartIdlingLoopEffects, GFactoryStartIdleHandle);
		GFactoryStartIdleHandle.Reset();
	}
	if (GFactoryStopIdleHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBuildableFactory::TryStopIdlingLoopEffects, GFactoryStopIdleHandle);
		GFactoryStopIdleHandle.Reset();
	}
	if (GFactoryBeginPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableFactory, BeginPlay, GFactoryBeginPlayHandle);
		GFactoryBeginPlayHandle.Reset();
	}
	if (GFactoryEndPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableFactory, EndPlay, GFactoryEndPlayHandle);
		GFactoryEndPlayHandle.Reset();
	}
	if (GPortableMinerStopHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGPortableMiner::StopProducing, GPortableMinerStopHandle);
		GPortableMinerStopHandle.Reset();
	}
	if (GBeltBeginPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableConveyorBelt, BeginPlay, GBeltBeginPlayHandle);
		GBeltBeginPlayHandle.Reset();
	}
	if (GBeltEndPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildableConveyorBelt, EndPlay, GBeltEndPlayHandle);
		GBeltEndPlayHandle.Reset();
	}
	if (GBoomboxStartHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::StartPlayingNoNotify, GBoomboxStartHandle);
		GBoomboxStartHandle.Reset();
	}
	if (GBoomboxStopHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::StopPlayingNoNotify, GBoomboxStopHandle);
		GBoomboxStopHandle.Reset();
	}
	if (GBoomboxGetPosHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::GetCurrentPlaybackPosition, GBoomboxGetPosHandle);
		GBoomboxGetPosHandle.Reset();
	}
	if (GBoomboxFetchOffsetHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::FetchCurrentSongOffsetMS, GBoomboxFetchOffsetHandle);
		GBoomboxFetchOffsetHandle.Reset();
	}
	if (GBoomboxSetVolHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGBoomBoxPlayer::SetAudioVolumeLocally, GBoomboxSetVolHandle);
		GBoomboxSetVolHandle.Reset();
	}
	if (GBoomboxModeChangedHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBoomBoxPlayer, OnModeChanged_Implementation, GBoomboxModeChangedHandle);
		GBoomboxModeChangedHandle.Reset();
	}
	if (GBoomboxEndPlayHandle.IsValid())
	{
		UNSUBSCRIBE_UOBJECT_METHOD(AFGBoomBoxPlayer, EndPlay, GBoomboxEndPlayHandle);
		GBoomboxEndPlayHandle.Reset();
	}

	GSoundWaveCache.Reset();
	GAttenuationCache.Reset();
}

void FFantisAudioPatcher::NotifyBifrostAscensionPlayed()
{
	GLastSpireSendOffWallSec = FPlatformTime::Seconds() + 10.0;
}

#else

void FFantisAudioPatcher::ApplyAllAudioOverrides() {}
void FFantisAudioPatcher::InstallRuntimeHooks() {}
void FFantisAudioPatcher::UninstallRuntimeHooks() {}
void FFantisAudioPatcher::NotifyBifrostAscensionPlayed() {}
float FFantisAudioPatcher::ComputeEffectiveVolumeForBus(EFantisAudioBus, float) { return 0.0f; }
void FFantisAudioPatcher::RegisterManagedAudioComponent(UAudioComponent*, EFantisAudioBus, float) {}
void FFantisAudioPatcher::PlayOneShot2D(UWorld*, const TCHAR*, EFantisAudioBus, float, float) {}
void FFantisAudioPatcher::PlayOneShotAtLocation(UWorld*, const TCHAR*, const FVector&, EFantisAudioBus, EFantisAttenuationPreset, float, float) {}
void FFantisAudioPatcher::PlayOneShotAttached(USceneComponent*, const TCHAR*, EFantisAudioBus, EFantisAttenuationPreset, float, float) {}
UAudioComponent* FFantisAudioPatcher::CreateTrackedLoop(AActor*, USceneComponent*, const TCHAR*, EFantisAudioBus, EFantisAttenuationPreset, float, bool) { return nullptr; }
void FFantisAudioPatcher::UpdateTrackedLoop(UAudioComponent*, float, float) {}
void FFantisAudioPatcher::StopTrackedLoop(UAudioComponent*, float) {}
void FFantisAudioPatcher::PlaySpellCastSFX(UWorld*, const FVector&, EFantisSpellElement, bool, bool) {}
void FFantisAudioPatcher::PlaySpellStickSFX(UWorld*, const FVector&, EFantisSpellElement) {}
void FFantisAudioPatcher::PlaySpellDetonateSFX(UWorld*, const FVector&, EFantisSpellElement, bool) {}
void FFantisAudioPatcher::PlayGrimoireDetonateTriggerSFX(UWorld*, const FVector&, bool) {}

#endif
