#pragma once

#include "CoreMinimal.h"
#include "Buildables/FFBuildableDecor.h"
#include "FGRemoteCallObject.h"
#include "FFBuildableShopPacks.generated.h"

class AFGCharacterPlayer;
struct FDamageEvent;
class AController;

/**
 * Dedicated reliable Remote Call Object for Shop Pack client->server interactions
 * (e.g., petting a nearby Sky Dragon without piggybacking on AFGCharacterPlayer::Server_OnUse).
 */
UCLASS(NotBlueprintable)
class FANTISFACTORY_API UFFShopPacksRCO : public UFGRemoteCallObject
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(Server, Reliable)
	void Server_PetNearbySkyDragon();

private:
	/** Required by UE/SML so the RCO is registered as a replicated subobject on AFGPlayerController. */
	UPROPERTY(Replicated)
	int32 DummyReplicatedField = 0;
};

/**
 * Runtime hooks & helpers for the 5 Guild Shop Packs (25 High-Poly props)
 * and the "Pet the Sky Dragon" bonus trophy unlock on AFGManta.
 */
class FANTISFACTORY_API FFantisShopPacksRuntime
{
public:
	static void ConfigureAllCDOVisuals();
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
};

// ===========================================================================
// Interactive Base Classes
// ===========================================================================

/**
 * Interactive combat target base (Training Dummy & Crossbow Archery Target):
 * accepts melee & ranged weapon damage without breaking, plays spring-damped
 * recoil wobble + impact SFX across all clients, and reports strike damage.
 */
UCLASS(Abstract)
class FANTISFACTORY_API AFFBuildablePropTargetBase : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropTargetBase();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual float TakeDamage(
		float DamageAmount,
		const FDamageEvent& DamageEvent,
		AController* EventInstigator,
		AActor* DamageCauser) override;
	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

	UFUNCTION(NetMulticast, Unreliable)
	void NetMulticast_OnTargetHit(
		FVector_NetQuantizeNormal LocalImpactDir,
		float DamageAmount,
		int32 StrikeCount,
		bool bIsHeavy,
		AFGCharacterPlayer* InstigatorPlayer);

protected:
	const TCHAR* mTargetLabel = TEXT("Training Dummy");
	float mMaxWobbleDeg = 18.0f;
	float mWobbleFreqHz = 2.6f;
	float mWobbleDampRate = 2.4f;
	bool mSpinOnHit = true;

private:
	int32 mTotalStrikes = 0;
	double mLastHitTime = -10.0;
	float mWobbleElapsed = 0.0f;
	float mWobbleAmp = 0.0f;
	float mSpinAmp = 0.0f;
	FVector2D mWobbleAxis = FVector2D(1.0f, 0.0f);
};

// ===========================================================================
// Pack 1 — Guild Square & Town Commons Pack
// ===========================================================================

/** Interactive roofed cobblestone wishing well ([E] draws cool spring water with splash SFX). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropStoneWell : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropStoneWell();

	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

	UFUNCTION(NetMulticast, Unreliable)
	void NetMulticast_OnWellUsed(AFGCharacterPlayer* InstigatorPlayer);

private:
	double mLastUseTime = -10.0;
};

/** Interactive timber-roofed town bulletin board ([E] cycles Master Aldric & Guild notices). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropGuildNoticeBoard : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropGuildNoticeBoard();

	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

private:
	int32 mBulletinIndex = 0;
};

/** Striped canvas-awning oak market provision stall. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropMarketStall : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropMarketStall();
};

/** Carved oak-and-wrought-iron courtyard plaza bench. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropCourtyardBench : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropCourtyardBench();
};

/** Hewn timber four-way Guild directional fingerpost. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropGuildSignpost : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropGuildSignpost();
};

// ===========================================================================
// Pack 2 — Quarry, Mine & Smithy Yard Pack
// ===========================================================================

/** Two-wheeled iron-rimmed wooden handcart brimming with Bog Iron & Fieldstone. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropOreStoneCart : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropOreStoneCart();
};

/** Forged horn anvil on oak stump beside timber water quench barrel & tools. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropAnvilQuench : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropAnvilQuench();
};

/** Shingle-roofed timber firewood & split-log storage rack. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropFirewoodRack : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropFirewoodRack();
};

/** Hand-cranked wooden quarry derrick winch beside chained ashlar stone blocks. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropQuarryWinch : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropQuarryWinch();
};

/** Iron-strapped timber forge coal bunker with shovel stand. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropCoalBunker : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropCoalBunker();
};

// ===========================================================================
// Pack 3 — Guild Garrison & Training Yard Pack
// ===========================================================================

/** Interactive knight-helm & burlap combat training dummy (reacts to melee & ranged strikes). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropTrainingDummy : public AFFBuildablePropTargetBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropTrainingDummy();
};

/** Interactive woven-straw crossbow archery bullseye target & quiver stand. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropArcheryTarget : public AFFBuildablePropTargetBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropArcheryTarget();
};

/** Heavy garrison oak rack displaying halberds, crossbows, warding rods & shields. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropWeaponRack : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropWeaponRack();
};

/** Interactive timber-and-bronze guardhouse sentry bell post ([E] tolls across the yard). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropSentryBell : public AFFBuildableDecorProp
{
	GENERATED_BODY()

public:
	AFFBuildablePropSentryBell();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) override;
	virtual FText GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const override;

	UFUNCTION(NetMulticast, Unreliable)
	void NetMulticast_OnBellRung();

private:
	double mLastRingTime = -10.0;
	float mRingElapsed = 0.0f;
	float mRingAmp = 0.0f;
};

/** Wall-snapping riveted iron & brass Guild heater shield over crossed halberds. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropWallShield : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropWallShield();
};

// ===========================================================================
// Pack 4 — Dragon Trophies & Sky-Hunter Relics Pack
// ===========================================================================

/** Wall-snapping sculpted Sky Dragon head mounted on an oak-and-iron heraldic plaque. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropDragonHeadTrophy : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropDragonHeadTrophy();
};

/** Carved runic stone & brass museum pedestal showcasing an ancient dragon skull. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropDragonSkullPedestal : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropDragonSkullPedestal();
};

/** Ornate dragon-talon cast-iron brazier urn ([E] snuff/relight with warm flame). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropDragonClawUrn : public AFFBuildableTorchBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropDragonClawUrn();
};

/** Tall brass Sky-Hunter's observation spyglass on a timber-and-brass tripod. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropSkySpyglass : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropSkySpyglass();
};

/** Wall-snapping crimson-and-gold embroidered heraldic dragon banner tapestry. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropDragonTapestry : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropDragonTapestry();
};

// ===========================================================================
// Pack 5 — Alchemist's Sanctum & Arcane Study Pack
// ===========================================================================

/** Tall dark-oak apothecary cabinet stocked with potion flasks, alembic & scrolls. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropPotionCabinet : public AFFBuildableDecorProp
{
	GENERATED_BODY()
public:
	AFFBuildablePropPotionCabinet();
};

/** Carved grimoire scholar's lectern with flickering beeswax candlelight ([E] snuff/relight). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropGrimoireLectern : public AFFBuildableTorchBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropGrimoireLectern();
};

/** Ornate marble-and-brass Clockwork Celestial Orrery with toggleable golden solar glow. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropCelestialOrrery : public AFFBuildableTorchBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropCelestialOrrery();
};

/** Carved runic stone pedestal cradling a luminous cyan-violet Arcane Crystal cluster. */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropArcaneCrystalPlinth : public AFFBuildableTorchBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropArcaneCrystalPlinth();
};

/** Riveted cast-iron bubbling alchemical cauldron over a stone hearth ring ([E] toggle firelight). */
UCLASS()
class FANTISFACTORY_API AFFBuildablePropAlchemicalCauldron : public AFFBuildableTorchBase
{
	GENERATED_BODY()
public:
	AFFBuildablePropAlchemicalCauldron();
};
