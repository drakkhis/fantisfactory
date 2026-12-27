#pragma once

#include "CoreMinimal.h"

class AActor;
class AFGBoomBoxPlayer;
class AFGBuildableConveyorBelt;
class AFGBuildableFactory;
class UAkAudioEvent;
class UAudioComponent;
class USceneComponent;
class UWorld;

/**
 * Logical Satisfactory audio bus routing used to scale FantisFactory native USoundWave playback
 * cleanly from live user settings sliders.
 */
enum class EFantisAudioBus : uint8
{
	MasterOnly = 0,
	Dialogue,
	Music,
	UI,
	Creatures,
	Ambience,
	Foley,
	Equipment,
	Spell,
	WeaponZapper,
	WeaponRifle,
	Chainsaw,
	Boombox,
	ObjectScanner,
	MedicinalInhaler,
	Zipline,
	Parachute,
	VehicleTractor,
	Smelter,
	Constructor,
	Assembler,
	Foundry,
	Manufacturer,
	Miner,
	PortableMiner,
	GeneratorBiomass,
	GeneratorCoal,
	GeneratorFuel,
	GeneratorGeoThermal,
	GeneratorNuclear,
	WaterExtractor,
	OilExtractor,
	Refinery,
	Packager,
	Blender,
	ParticleAccelerator,
	Converter,
	QuantumEncoder,
	AlienPowerBooster,
	ResourceWell,
	PipelinePump,
	PowerStorage,
	AwesomeSink,
	Mam,
	JumpPad,
	HyperTube,
	DronePort,
	FactoryGeneric
};

/**
 * Spatial attenuation profiles for acoustic machines, belts, bells, and placed Boombox.
 */
enum class EFantisAttenuationPreset : uint8
{
	None2D = 0,
	MachineSmall,
	MachineMedium,
	MachineLarge,
	Belt,
	DistantBell,
	Boombox3D,
	SkyDragon,
	CyclopsGiant,
	CreatureCombat
};

/**
 * Elemental spell affinity mapped from Nobelisk orb types onto Arcane Grimoire SFX and VFX.
 */
enum class EFantisSpellElement : uint8
{
	Fireball = 0,
	Venom,
	Tempest,
	Cluster,
	Nova
};

/**
 * Custom FantisFactory Bardic Soundbox (Boombox) mixtape identifiers.
 */
enum class EFantisMixtapeId : uint8
{
	None = 0,
	Medieval,
	HearthTavern,
	ClockworkBrass,
	ArcaneSanctum
};

/**
 * Shipping-safe native audio overhaul, Wwise sci-fi/rocket suppression, acoustic machine/tool
 * playback manager, and custom medieval Boombox mixtape bridge.
 */
class FANTISFACTORY_API FFantisAudioPatcher
{
public:
	static void ApplyAllAudioOverrides();
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
	static void NotifyBifrostAscensionPlayed();

	static float ComputeEffectiveVolumeForBus(EFantisAudioBus Bus, float ExtraGain = 1.0f);
	static void RegisterManagedAudioComponent(UAudioComponent* Comp, EFantisAudioBus Bus, float BaseGain = 1.0f);

	static void PlayOneShot2D(
		UWorld* World,
		const TCHAR* AssetPath,
		EFantisAudioBus Bus,
		float BaseGain = 1.0f,
		float Pitch = 1.0f);

	static void PlayOneShotAtLocation(
		UWorld* World,
		const TCHAR* AssetPath,
		const FVector& Location,
		EFantisAudioBus Bus,
		EFantisAttenuationPreset Preset,
		float BaseGain = 1.0f,
		float Pitch = 1.0f);

	static void PlayOneShotAttached(
		USceneComponent* AttachTo,
		const TCHAR* AssetPath,
		EFantisAudioBus Bus,
		EFantisAttenuationPreset Preset,
		float BaseGain = 1.0f,
		float Pitch = 1.0f);

	static UAudioComponent* CreateTrackedLoop(
		AActor* Owner,
		USceneComponent* AttachTo,
		const TCHAR* AssetPath,
		EFantisAudioBus Bus,
		EFantisAttenuationPreset Preset,
		float BaseGain = 1.0f,
		bool bUseBeltConcurrency = false);

	static void UpdateTrackedLoop(
		UAudioComponent* Comp,
		float DynamicGainScale,
		float DynamicPitch);

	static void StopTrackedLoop(
		UAudioComponent* Comp,
		float FadeOutSec = 0.25f);

	/** Plays or stops a native vanilla Wwise looping UAkAudioEvent on a custom C++ actor (active-only). */
	static void UpdateNativeWwiseLoop(
		AActor* Owner,
		USceneComponent* AttachTo,
		const TCHAR* PlayEventPath,
		const TCHAR* StopEventPath,
		bool bShouldPlay);

	/** Stops and cleans up any active native Wwise loop tracked for Owner. */
	static void StopNativeWwiseLoop(
		AActor* Owner,
		const TCHAR* StopEventPath = nullptr);

	static EFantisMixtapeId ResolveCustomMixtapeId(const UClass* TapeClass);
	static int32 GetCustomTapeTrackCount(EFantisMixtapeId TapeId);
	static const TCHAR* GetCustomTapeTrackPath(EFantisMixtapeId TapeId, int32 SongIndex);
	static float GetCustomTapeTrackDuration(EFantisMixtapeId TapeId, int32 SongIndex);

	static int32 GetMedievalTapeTrackCount();
	static const TCHAR* GetMedievalTapeTrackPath(int32 SongIndex);
	static float GetMedievalTapeTrackDuration(int32 SongIndex);

	static void PlaySpellCastSFX(UWorld* World, const FVector& Location, EFantisSpellElement Element, bool bIs2D = false, bool bIsClusterSub = false);
	static void PlaySpellStickSFX(UWorld* World, const FVector& Location, EFantisSpellElement Element);
	static void PlaySpellDetonateSFX(UWorld* World, const FVector& Location, EFantisSpellElement Element, bool bIsClusterSub = false);
	static void PlayGrimoireDetonateTriggerSFX(UWorld* World, const FVector& Location, bool bIs2D = false);

	/** Animation-synced acoustic foley for Guild Shaping Mill (Build_ConstructorMk1). */
	static void PlayShapingMillStroke(AFGBuildableFactory* Factory, bool bIsImpact);

	/** Animation-synced horological foley for Clockwork Grand Assembler (Build_ManufacturerMk1).
	 *  CueKind: 0 = Brass escapement tick (0/180 deg), 1 = Heavy brass cam-press lock (90 deg). */
	static void PlayGrandAssemblerCamCue(AFGBuildableFactory* Factory, int32 CueKind);

private:
#if !UE_SERVER
	static void ScrubTradingPostRocketNotifies();
	static bool InterceptAndHandleAkEvent(
		UAkAudioEvent* AkEvent,
		AActor* OwnerActor,
		const FVector& Location,
		UWorld* World);
	static bool OnAudioRefreshTick(float DeltaTime);
	static void HandleFactoryStateRefresh(AFGBuildableFactory* Factory, bool bShouldBeActive, bool bPlayLifecycleOneShot = true);
	static void HandleFactoryStop(AFGBuildableFactory* Factory);
	static void HandleBoomboxStart(AFGBoomBoxPlayer* Player, int32 SongIndex, int32 OffsetMs);
	static void HandleBoomboxStop(AFGBoomBoxPlayer* Player);
	static void HandleBoomboxModeChanged(AFGBoomBoxPlayer* Player);
	static void HandleBoomboxVolumeChanged(AFGBoomBoxPlayer* Player);
	static bool HandleBoomboxGetPosition(AFGBoomBoxPlayer* Player, float& OutCurrentPos, float& OutMaxDur);
	static bool HandleBoomboxFetchOffsetMs(AFGBoomBoxPlayer* Player);
#endif
};
