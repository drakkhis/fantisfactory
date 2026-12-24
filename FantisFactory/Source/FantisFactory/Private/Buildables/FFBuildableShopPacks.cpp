#include "Buildables/FFBuildableShopPacks.h"

#include "FantisAudioPatcher.h"
#include "FantisFactoryModule.h"
#if !UE_SERVER
#include "FantisNarrativePatcher.h"
#endif
#include "FantisProgressionContent.h"
#include "FantisVisualPatcher.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "CoreGlobals.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FGCharacterPlayer.h"
#include "FGChatManager.h"
#include "FGManta.h"
#include "FGPlayerController.h"
#include "FGSchematicManager.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Net/UnrealNetwork.h"
#include "Patching/NativeHookManager.h"

namespace
{
constexpr float kDragonPetRadiusCm = 1850.0f;
constexpr double kDragonPetCooldownSec = 1.25;
constexpr double kDragonPromptCooldownSec = 60.0;

FDelegateHandle GPlayerOnUseHandle;
#if !UE_SERVER
FDelegateHandle GGiveSchematicHandle;
FDelegateHandle GGiveSchematicsHandle;
FDelegateHandle GReceivePurchasedSchematicsHandle;
double GLastShopPackVoSec = -10.0;
#endif
FTSTicker::FDelegateHandle GDragonProximityTickerHandle;
TMap<TWeakObjectPtr<AFGCharacterPlayer>, double> GLastDragonPetByPlayer;
double GLastDragonPromptTime = -100.0;

#if !UE_SERVER
bool TryPlayAldricShopPackUnlockVO(UWorld* World, const TSubclassOf<UFGSchematic>& SchematicClass)
{
	if (!IsValid(World) || !IsValid(SchematicClass) || IsRunningDedicatedServer())
	{
		return false;
	}
	const double Now = FPlatformTime::Seconds();
	if ((Now - GLastShopPackVoSec) < 0.35)
	{
		return false;
	}

	const TCHAR* AssetPath = nullptr;
	const TCHAR* Subtitle = nullptr;
	if (SchematicClass == USchematic_FF_Shop_DragonHeadReward::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_DragonPetReward.VO_FF_Aldric_DragonPetReward");
		Subtitle = TEXT("Wait — did you actually climb up and pat a fire-breathing sky dragon?! You mad, magnificent apprentice! The Guild has awarded you the Dragon Head Trophy in sheer disbelief.");
	}
	else if (SchematicClass == USchematic_FF_Shop_GuildDecorPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_GuildDecor.VO_FF_Aldric_Shop_GuildDecor");
		Subtitle = TEXT("Splendid choice, apprentice! A proper Guild hall demands oak kegs, stout crates, and a banner hung straight — do try not to stack the hay bales next to the bloomery.");
	}
	else if (SchematicClass == USchematic_FF_Shop_TownCommonsPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_TownCommons.VO_FF_Aldric_Shop_TownCommons");
		Subtitle = TEXT("Ah, civic pride at last! A stone well, a market stall, and a bench for your weary feet — though the Guild Council does remind you that sitting is strictly unpaid.");
	}
	else if (SchematicClass == USchematic_FF_Shop_QuarrySmithyPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_QuarrySmithy.VO_FF_Aldric_Shop_QuarrySmithy");
		Subtitle = TEXT("Now that is the smell of honest industry! Anvils, ore carts, and a proper coal bunker — finally a workshop worthy of a master artificer.");
	}
	else if (SchematicClass == USchematic_FF_Shop_GarrisonTrainingPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_Garrison.VO_FF_Aldric_Shop_Garrison");
		Subtitle = TEXT("Fortifying the perimeter, are we? Hang the sentry bell high, sharpen the halberds, and do let me know if that straw dummy starts outproducing your smelters.");
	}
	else if (SchematicClass == USchematic_FF_Shop_DragonTrophyPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_DragonTrophy.VO_FF_Aldric_Shop_DragonTrophy");
		Subtitle = TEXT("Good heavens, dragon heraldry and a sky spyglass! Bold decor indeed — just pray the great beast overhead appreciates the flattery rather than taking offense.");
	}
	else if (SchematicClass == USchematic_FF_Shop_AlchemistSanctumPack::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_Alchemist.VO_FF_Aldric_Shop_Alchemist");
		Subtitle = TEXT("Ah, a proper alchemist's sanctum! Grimoires, bubbling cauldrons, and a celestial orrery — do keep the volatile tinctures well away from your lunch.");
	}
	else if (SchematicClass == USchematic_FF_Shop_HearthTavernTape::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_Tape_HearthTavern.VO_FF_Aldric_Shop_Tape_HearthTavern");
		Subtitle = TEXT("Ah, Hearth and Tavern Ballads! Nothing lifts a weary artificer's spirits quite like fiddle and lute — just keep the ale mugs off the conveyor rollers.");
	}
	else if (SchematicClass == USchematic_FF_Shop_ClockworkBrassTape::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_Tape_ClockworkBrass.VO_FF_Aldric_Shop_Tape_ClockworkBrass");
		Subtitle = TEXT("Clockwork and Brassworks — now that is music with proper gears behind it! Marching brass and thunderous pistons to keep your foundry humming on beat.");
	}
	else if (SchematicClass == USchematic_FF_Shop_ArcaneSanctumTape::StaticClass())
	{
		AssetPath = TEXT("/FantisFactoryMedia/Audio/VO/Shop/VO_FF_Aldric_Shop_Tape_ArcaneSanctum.VO_FF_Aldric_Shop_Tape_ArcaneSanctum");
		Subtitle = TEXT("Collegium Arcana: Sanctum and Starfire. Refined, scholarly, and positively brimming with celestial poise — finally something civilized to listen to while charting the ley-lines.");
	}

	if (!AssetPath || !Subtitle)
	{
		return false;
	}
	if (FFantisNarrativePatcher::PlayAmbientAldricQuip(World, AssetPath, Subtitle))
	{
		GLastShopPackVoSec = Now;
		return true;
	}
	return false;
}
#endif

void AddShopClearanceBox(TArray<FFGClearanceData>& ClearanceList, const FVector& MinCm, const FVector& MaxCm)
{
	FFGClearanceData Clearance;
	Clearance.Type = EClearanceType::CT_Default;
	Clearance.ClearanceBox = FBox(MinCm, MaxCm);
	Clearance.RelativeTransform = FTransform::Identity;
	ClearanceList.Add(MoveTemp(Clearance));
}

void ConfigureFloorPropBounds(
	UBoxComponent* CollisionBox,
	TArray<FFGClearanceData>& ClearanceList,
	FVector& OutCenterCm,
	FVector& OutExtentCm,
	float HalfXCm,
	float HalfYCm,
	float HeightCm)
{
	OutCenterCm = FVector(0.0f, 0.0f, HeightCm * 0.5f);
	OutExtentCm = FVector(HalfXCm, HalfYCm, HeightCm * 0.5f);
	if (IsValid(CollisionBox))
	{
		CollisionBox->SetRelativeLocation(OutCenterCm);
		CollisionBox->InitBoxExtent(OutExtentCm);
	}
	ClearanceList.Empty();
	AddShopClearanceBox(
		ClearanceList,
		FVector(-(HalfXCm + 6.0f), -(HalfYCm + 6.0f), 0.0f),
		FVector(HalfXCm + 6.0f, HalfYCm + 6.0f, HeightCm + 8.0f));
}

void ConfigureWallPropBounds(
	UBoxComponent* CollisionBox,
	TArray<FFGClearanceData>& ClearanceList,
	FVector& OutCenterCm,
	FVector& OutExtentCm,
	float DepthXCm,
	float HalfYCm,
	float HalfZCm)
{
	OutCenterCm = FVector(DepthXCm * 0.5f, 0.0f, 0.0f);
	OutExtentCm = FVector(DepthXCm * 0.5f, HalfYCm, HalfZCm);
	if (IsValid(CollisionBox))
	{
		CollisionBox->SetRelativeLocation(OutCenterCm);
		CollisionBox->InitBoxExtent(OutExtentCm);
	}
	ClearanceList.Empty();
	AddShopClearanceBox(
		ClearanceList,
		FVector(0.0f, -(HalfYCm + 6.0f), -(HalfZCm + 6.0f)),
		FVector(DepthXCm + 8.0f, HalfYCm + 6.0f, HalfZCm + 6.0f));
}

void SendLocalChatToast(UWorld* World, const FString& Sender, const FString& Message, const FLinearColor& Color)
{
#if !UE_SERVER
	if (!IsValid(World) || IsRunningDedicatedServer())
	{
		return;
	}
	if (AFGChatManager* Chat = AFGChatManager::Get(World))
	{
		FChatMessageStruct Msg;
		Msg.MessageType = EFGChatMessageType::CMT_CustomMessage;
		Msg.MessageSender = FText::FromString(Sender);
		Msg.MessageSenderColor = Color;
		Msg.MessageText = FText::FromString(Message);
		const AGameStateBase* GS = World->GetGameState();
		Msg.ServerTimeStamp = GS ? GS->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
		Msg.bIsLocalPlayerMessage = true;
		Chat->AddChatMessageToReceived(Msg);
	}
#else
	(void)World;
	(void)Sender;
	(void)Message;
	(void)Color;
#endif
}

void BroadcastGuildChatToast(UWorld* World, const FString& Message, APlayerController* InstigatorPC)
{
	if (!IsValid(World))
	{
		return;
	}
	if (AFGChatManager* Chat = AFGChatManager::Get(World))
	{
		FChatMessageStruct Msg;
		Msg.MessageType = EFGChatMessageType::CMT_SystemMessage;
		Msg.MessageSender = FText::FromString(TEXT("Artificer's Guild"));
		Msg.MessageSenderColor = FLinearColor(0.95f, 0.76f, 0.30f, 1.0f);
		Msg.MessageText = FText::FromString(Message);
		const AGameStateBase* GS = World->GetGameState();
		Msg.ServerTimeStamp = GS ? GS->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
		Chat->BroadcastChatMessage(Msg, InstigatorPC);
	}
}

AFGManta* FindNearbySkyDragon(AFGCharacterPlayer* Player)
{
	if (!IsValid(Player))
	{
		return nullptr;
	}
	UWorld* World = Player->GetWorld();
	if (!IsValid(World))
	{
		return nullptr;
	}

	// 1. Direct standing/riding check on any component owned by AFGManta
	if (const UCharacterMovementComponent* MoveComp = Player->GetCharacterMovement())
	{
		if (const UPrimitiveComponent* BasePrim = MoveComp->GetMovementBase())
		{
			if (AFGManta* RiddenManta = Cast<AFGManta>(BasePrim->GetOwner()))
			{
				return RiddenManta;
			}
		}
	}

	// 2. Generous proximity check (Sky Dragon wingspan is ~25 m).
	// Cache the world's 2-3 AFGManta actors instead of running a full-world TActorIterator every 2s.
	static TWeakObjectPtr<UWorld> GCachedMantaWorld;
	static TArray<TWeakObjectPtr<AFGManta>> GCachedMantas;
	static double GLastMantaRefreshSec = -100.0;
	const double NowSec = FPlatformTime::Seconds();
	if (GCachedMantaWorld.Get() != World)
	{
		GCachedMantaWorld = World;
		GCachedMantas.Reset();
		GLastMantaRefreshSec = -100.0;
	}
	GCachedMantas.RemoveAllSwap([](const TWeakObjectPtr<AFGManta>& Ptr) { return !Ptr.IsValid(); });
	if (GCachedMantas.Num() == 0 && (NowSec - GLastMantaRefreshSec) >= 15.0)
	{
		GLastMantaRefreshSec = NowSec;
		for (TActorIterator<AFGManta> It(World); It; ++It)
		{
			if (IsValid(*It))
			{
				GCachedMantas.Add(*It);
			}
		}
	}

	const FVector PlayerLoc = Player->GetActorLocation();
	const float MaxDistSq = kDragonPetRadiusCm * kDragonPetRadiusCm;
	AFGManta* BestManta = nullptr;
	float BestDistSq = MaxDistSq;
	for (const TWeakObjectPtr<AFGManta>& WeakManta : GCachedMantas)
	{
		AFGManta* Manta = WeakManta.Get();
		if (!IsValid(Manta))
		{
			continue;
		}
		const float DistSq = static_cast<float>(FVector::DistSquared(PlayerLoc, Manta->GetActorLocation()));
		if (DistSq <= BestDistSq)
		{
			BestDistSq = DistSq;
			BestManta = Manta;
		}
	}
	return BestManta;
}

bool TryClaimDragonPetCooldown(AFGCharacterPlayer* Player)
{
	if (!IsValid(Player))
	{
		return false;
	}
	const double Now = FPlatformTime::Seconds();
	for (auto It = GLastDragonPetByPlayer.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid() || (Now - It.Value()) >= (kDragonPetCooldownSec * 4.0))
		{
			It.RemoveCurrent();
		}
	}
	if (const double* LastPet = GLastDragonPetByPlayer.Find(Player))
	{
		if ((Now - *LastPet) < kDragonPetCooldownSec)
		{
			return false;
		}
	}
	GLastDragonPetByPlayer.Add(Player, Now);
	return true;
}

void HandleDragonPetOnAuthority(AFGCharacterPlayer* Player)
{
	if (!IsValid(Player) || !Player->HasAuthority())
	{
		return;
	}
	UWorld* World = Player->GetWorld();
	if (!IsValid(World) || !TryClaimDragonPetCooldown(Player))
	{
		return;
	}

	AFGSchematicManager* SchematicManager = AFGSchematicManager::Get(World);
	if (!IsValid(SchematicManager))
	{
		return;
	}

	TSubclassOf<UFGSchematic> RewardClass = USchematic_FF_Shop_DragonHeadReward::StaticClass();
	const bool bAlreadyUnlocked = SchematicManager->IsSchematicPurchased(RewardClass);

	APlayerController* PC = Cast<APlayerController>(Player->GetController());
	const FString PlayerName = (Player->GetPlayerState() && !Player->GetPlayerState()->GetPlayerName().IsEmpty())
		? Player->GetPlayerState()->GetPlayerName()
		: TEXT("Artificer");

	if (!bAlreadyUnlocked)
	{
		SchematicManager->GiveAccessToSchematic(RewardClass, Player);
		BroadcastGuildChatToast(
			World,
			FString::Printf(
				TEXT("By the Forge! %s petted the Sky Dragon! Guild Reward unlocked: Mounted Dragon Head Wall Trophy (Organization -> Utility)!"),
				*PlayerName),
			PC);
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			FFantisAudioPatcher::PlayOneShot2D(
				World,
				TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Study_Complete.SW_FF_Study_Complete"),
				EFantisAudioBus::UI,
				0.95f,
				1.0f);
			FFantisVisualPatcher::TriggerNearestSkyDragonFireBreath(World, false);
		}
#endif
		UE_LOG(LogFantisFactory, Log, TEXT("FantisShopPacks: Player '%s' petted the Sky Dragon -> granted USchematic_FF_Shop_DragonHeadReward."), *PlayerName);
	}
	else
	{
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && Player->IsLocallyControlled())
		{
			SendLocalChatToast(
				World,
				TEXT("Sky Dragon"),
				TEXT("The great Sky Dragon rumbles contentedly beneath your hand."),
				FLinearColor(0.35f, 0.88f, 1.0f, 1.0f));
			FFantisAudioPatcher::PlayOneShot2D(
				World,
				TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Chime.SW_FF_LaunchUI_Chime"),
				EFantisAudioBus::UI,
				0.72f,
				0.92f);
		}
#endif
	}
}

bool TickDragonProximityHint(float /*DeltaTime*/)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet() || GIsEditor)
	{
		return false;
	}
	const double Now = FPlatformTime::Seconds();
	if ((Now - GLastDragonPromptTime) < kDragonPromptCooldownSec)
	{
		return true;
	}
	if (!GEngine)
	{
		return true;
	}
	for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
	{
		UWorld* World = Ctx.World();
		if (!IsValid(World) || !World->IsGameWorld())
		{
			continue;
		}
		APlayerController* PC = World->GetFirstPlayerController();
		AFGCharacterPlayer* Player = PC ? Cast<AFGCharacterPlayer>(PC->GetPawn()) : nullptr;
		if (!IsValid(Player))
		{
			continue;
		}
		AFGSchematicManager* SM = AFGSchematicManager::Get(World);
		if (IsValid(SM) && SM->IsSchematicPurchased(USchematic_FF_Shop_DragonHeadReward::StaticClass()))
		{
			continue;
		}
		if (IsValid(FindNearbySkyDragon(Player)))
		{
			GLastDragonPromptTime = Now;
			AFGPlayerController* FGPC = Cast<AFGPlayerController>(PC);
			const FText KeyText = FGPC ? FGPC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
			SendLocalChatToast(
				World,
				TEXT("Sky Dragon"),
				FString::Printf(TEXT("The Sky Dragon glides within reach — press [%s] to pet it!"), *KeyText.ToString()),
				FLinearColor(0.35f, 0.88f, 1.0f, 1.0f));
			break;
		}
	}
#endif
	return true;
}

static const TCHAR* kGuildBulletins[] = {
	TEXT("GUILD NOTICE #1: All Artificers are reminded that Hearth Burners accept Anthracite Coal & Kiln Charcoal once unlocked."),
	TEXT("GUILD BOUNTY #2: Rumor speaks of an ancient Sky Dragon patrolling the cliffs. A bold Artificer who pets it earns a royal trophy for the Keep!"),
	TEXT("GUILD NOTICE #3: Clockwork Automatons now dock smoothly at inline Automaton Waystations without requiring fuel."),
	TEXT("GUILD NOTICE #4: Quartermaster Stall stock refreshed! Five new Guild Decor Packs are available for Artificer's Guild Coupons."),
	TEXT("GUILD NOTICE #5: Master Aldric advises testing your Warding Rod, Thunder-Maul, and Arcane Arquebus on the Garrison Training Dummy before venturing into the swamp."),
	TEXT("GUILD NOTICE #6: Press [E] on any Wall Torch, Standing Brazier, Dragon-Claw Urn, or Alchemical Cauldron to toggle its hearth light."),
	TEXT("GUILD NOTICE #7: The Guild Timber Wagon carries a full cargo hold across rough frontier roads — mind the bell when approaching town squares!"),
	TEXT("GUILD NOTICE #8: Sky-Hunters report fair tailwinds near the upper ridge. Keep your Spyglass clean and your Grimoire dry."),
	TEXT("GUILD NOTICE #9: Ringing the Guardhouse Sentry Bell at midnight without an approaching Stinger incurs a fine of two Timber Planks."),
	TEXT("GUILD NOTICE #10: Fresh Timber Planks build the realm; Conjured Timber sustains it forever once Tier 4 Arcane Mastery is achieved."),
};
} // namespace

// ===========================================================================
// FFantisShopPacksRuntime
// ===========================================================================

void FFantisShopPacksRuntime::ConfigureAllCDOVisuals()
{
	// Pack 1 — Guild Square & Town Commons
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropStoneWell>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropGuildNoticeBoard>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropMarketStall>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropCourtyardBench>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropGuildSignpost>());

	// Pack 2 — Quarry, Mine & Smithy Yard
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropOreStoneCart>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropAnvilQuench>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropFirewoodRack>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropQuarryWinch>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropCoalBunker>());

	// Pack 3 — Guild Garrison & Training Yard
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropTrainingDummy>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropArcheryTarget>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropWeaponRack>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropSentryBell>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropWallShield>());

	// Pack 4 — Dragon Trophies & Sky-Hunter Relics
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropDragonHeadTrophy>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropDragonSkullPedestal>());
	AFFBuildableTorchBase::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropDragonClawUrn>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropSkySpyglass>());
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropDragonTapestry>());

	// Pack 5 — Alchemist's Sanctum & Arcane Study
	AFFBuildableDecorProp::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropPotionCabinet>());
	AFFBuildableTorchBase::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropGrimoireLectern>());
	AFFBuildableTorchBase::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropCelestialOrrery>());
	AFFBuildableTorchBase::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropArcaneCrystalPlinth>());
	AFFBuildableTorchBase::ConfigureCDOVisualsFor(GetMutableDefault<AFFBuildablePropAlchemicalCauldron>());
}

void UFFShopPacksRCO::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UFFShopPacksRCO, DummyReplicatedField);
}

void UFFShopPacksRCO::Server_PetNearbySkyDragon_Implementation()
{
	AFGCharacterPlayer* Player = GetOwnerPlayerCharacter();
	if (IsValid(Player) && Player->HasAuthority() && IsValid(FindNearbySkyDragon(Player)))
	{
		HandleDragonPetOnAuthority(Player);
	}
}

void FFantisShopPacksRuntime::InstallRuntimeHooks()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	if (!GPlayerOnUseHandle.IsValid())
	{
		auto OnPlayerUseAfter = [](AFGCharacterPlayer* Self)
		{
			if (!IsValid(Self) || IsValid(Self->GetBestUsableActor()))
			{
				return;
			}
			if (!IsValid(FindNearbySkyDragon(Self)))
			{
				return;
			}
			if (Self->HasAuthority())
			{
				HandleDragonPetOnAuthority(Self);
			}
			else
			{
				if (!TryClaimDragonPetCooldown(Self))
				{
					return;
				}

				UWorld* World = Self->GetWorld();
				AFGSchematicManager* SM = IsValid(World) ? AFGSchematicManager::Get(World) : nullptr;
				const bool bAlreadyUnlocked = IsValid(SM) && SM->IsSchematicPurchased(USchematic_FF_Shop_DragonHeadReward::StaticClass());
				if (bAlreadyUnlocked)
				{
#if !UE_SERVER
					if (!IsRunningDedicatedServer() && Self->IsLocallyControlled())
					{
						SendLocalChatToast(
							World,
							TEXT("Sky Dragon"),
							TEXT("The great Sky Dragon rumbles contentedly beneath your hand."),
							FLinearColor(0.35f, 0.88f, 1.0f, 1.0f));
						FFantisAudioPatcher::PlayOneShot2D(
							World,
							TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Chime.SW_FF_LaunchUI_Chime"),
							EFantisAudioBus::UI,
							0.72f,
							0.92f);
					}
#endif
				}
				else
				{
					// Send dedicated reliable RCO RPC so Dedicated Server never misfires on non-replicated mBestUsableActor
					if (AFGPlayerController* PC = Cast<AFGPlayerController>(Self->GetController()))
					{
						if (UFFShopPacksRCO* RCO = PC->GetRemoteCallObjectOfClass<UFFShopPacksRCO>())
						{
							RCO->Server_PetNearbySkyDragon();
						}
					}
#if !UE_SERVER
					if (!IsRunningDedicatedServer() && Self->IsLocallyControlled())
					{
						FFantisAudioPatcher::PlayOneShot2D(
							World,
							TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Chime.SW_FF_LaunchUI_Chime"),
							EFantisAudioBus::UI,
							0.75f,
							0.96f);
					}
#endif
				}
			}
		};
		GPlayerOnUseHandle = SUBSCRIBE_METHOD_AFTER(AFGCharacterPlayer::OnUse, OnPlayerUseAfter);
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !GGiveSchematicHandle.IsValid())
	{
		GGiveSchematicHandle = SUBSCRIBE_METHOD_AFTER(
			AFGSchematicManager::GiveAccessToSchematic,
			[](AFGSchematicManager* Self, TSubclassOf<UFGSchematic> SchematicClass, AFGCharacterPlayer* /*AccessInstigator*/, ESchematicUnlockFlags UnlockFlags)
			{
				if (IsValid(Self) && !EnumHasAnyFlags(UnlockFlags, ESchematicUnlockFlags::SuppressNarrativeMessages))
				{
					TryPlayAldricShopPackUnlockVO(Self->GetWorld(), SchematicClass);
				}
			});
	}
	if (!IsRunningDedicatedServer() && !GGiveSchematicsHandle.IsValid())
	{
		GGiveSchematicsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGSchematicManager::GiveAccessToSchematics,
			[](AFGSchematicManager* Self, const TArray<TSubclassOf<UFGSchematic>>& SchematicClasses, AFGCharacterPlayer* /*AccessInstigator*/, ESchematicUnlockFlags UnlockFlags)
			{
				if (!IsValid(Self) || EnumHasAnyFlags(UnlockFlags, ESchematicUnlockFlags::SuppressNarrativeMessages))
				{
					return;
				}
				UWorld* World = Self->GetWorld();
				for (const TSubclassOf<UFGSchematic>& Schem : SchematicClasses)
				{
					if (TryPlayAldricShopPackUnlockVO(World, Schem))
					{
						break;
					}
				}
			});
	}
	if (!IsRunningDedicatedServer() && !GReceivePurchasedSchematicsHandle.IsValid())
	{
		GReceivePurchasedSchematicsHandle = SUBSCRIBE_METHOD_AFTER(
			AFGSchematicManager::ReceivePurchasedSchematics,
			[](AFGSchematicManager* Self, const TArray<TSubclassOf<UFGSchematic>>& PurchasedSchematics, AFGCharacterPlayer* /*AccessInstigator*/, ESchematicUnlockFlags UnlockFlags)
			{
				if (!IsValid(Self) || Self->HasAuthority() || EnumHasAnyFlags(UnlockFlags, ESchematicUnlockFlags::SuppressNarrativeMessages))
				{
					return;
				}
				UWorld* World = Self->GetWorld();
				if (!IsValid(World))
				{
					return;
				}
				if (PurchasedSchematics.Contains(TSubclassOf<UFGSchematic>(USchematic_FF_Shop_DragonHeadReward::StaticClass())))
				{
					FFantisAudioPatcher::PlayOneShot2D(
						World,
						TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Study_Complete.SW_FF_Study_Complete"),
						EFantisAudioBus::UI,
						0.95f,
						1.0f);
					FFantisVisualPatcher::TriggerNearestSkyDragonFireBreath(World, false);
				}
				for (const TSubclassOf<UFGSchematic>& Schem : PurchasedSchematics)
				{
					if (TryPlayAldricShopPackUnlockVO(World, Schem))
					{
						break;
					}
				}
			});
	}
	if (!IsRunningDedicatedServer() && !GDragonProximityTickerHandle.IsValid())
	{
		GDragonProximityTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateStatic(&TickDragonProximityHint),
			2.0f);
	}
#endif
}

void FFantisShopPacksRuntime::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GReceivePurchasedSchematicsHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGSchematicManager::ReceivePurchasedSchematics, GReceivePurchasedSchematicsHandle);
		GReceivePurchasedSchematicsHandle.Reset();
	}
	if (GGiveSchematicHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGSchematicManager::GiveAccessToSchematic, GGiveSchematicHandle);
		GGiveSchematicHandle.Reset();
	}
	if (GGiveSchematicsHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGSchematicManager::GiveAccessToSchematics, GGiveSchematicsHandle);
		GGiveSchematicsHandle.Reset();
	}
#endif
	if (GPlayerOnUseHandle.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGCharacterPlayer::OnUse, GPlayerOnUseHandle);
		GPlayerOnUseHandle.Reset();
	}
	if (GDragonProximityTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(GDragonProximityTickerHandle);
		GDragonProximityTickerHandle.Reset();
	}
	GLastDragonPetByPlayer.Empty();
}

// ===========================================================================
// AFFBuildablePropTargetBase (Training Dummy & Crossbow Archery Target)
// ===========================================================================

AFFBuildablePropTargetBase::AFFBuildablePropTargetBase()
{
	SetCanBeDamaged(true);
	SetDecorUseable(true);

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	if (IsValid(mPropMesh))
	{
		mPropMesh->SetMobility(EComponentMobility::Movable);
	}
}

void AFFBuildablePropTargetBase::BeginPlay()
{
	Super::BeginPlay();
	SetCanBeDamaged(true);
	SetActorTickEnabled(false);
}

void AFFBuildablePropTargetBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(mPropMesh))
	{
		SetActorTickEnabled(false);
		return;
	}

	mWobbleElapsed += DeltaSeconds;
	const float Decay = FMath::Exp(-mWobbleDampRate * mWobbleElapsed);
	const float Amp = mWobbleAmp * Decay;
	if (Amp < 0.08f)
	{
		mPropMesh->SetRelativeRotation(FRotator::ZeroRotator);
		mWobbleAmp = 0.0f;
		mSpinAmp = 0.0f;
		SetActorTickEnabled(false);
		return;
	}

	const float Osc = FMath::Sin(mWobbleElapsed * UE_TWO_PI * mWobbleFreqHz);
	const float PitchDeg = Amp * Osc * mWobbleAxis.X;
	const float RollDeg = Amp * Osc * mWobbleAxis.Y;
	const float YawDeg = mSpinOnHit ? (mSpinAmp * Decay * FMath::Sin(mWobbleElapsed * UE_TWO_PI * (mWobbleFreqHz * 0.65f))) : 0.0f;
	mPropMesh->SetRelativeRotation(FRotator(PitchDeg, YawDeg, RollDeg));
#endif
}

float AFFBuildablePropTargetBase::TakeDamage(
	float DamageAmount,
	const FDamageEvent& DamageEvent,
	AController* EventInstigator,
	AActor* DamageCauser)
{
	const float EffectiveDmg = FMath::Max(1.0f, DamageAmount);
	if (HasAuthority())
	{
		const double Now = FPlatformTime::Seconds();
		if ((Now - mLastHitTime) > 4.0)
		{
			mTotalStrikes = 0;
		}
		mLastHitTime = Now;
		++mTotalStrikes;

		FVector WorldDir = GetActorForwardVector();
		if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
		{
			const FPointDamageEvent& PtEv = static_cast<const FPointDamageEvent&>(DamageEvent);
			if (!PtEv.ShotDirection.IsNearlyZero())
			{
				WorldDir = PtEv.ShotDirection.GetSafeNormal();
			}
		}
		else if (IsValid(DamageCauser))
		{
			WorldDir = (GetActorLocation() - DamageCauser->GetActorLocation()).GetSafeNormal();
		}
		else if (IsValid(EventInstigator) && IsValid(EventInstigator->GetPawn()))
		{
			WorldDir = (GetActorLocation() - EventInstigator->GetPawn()->GetActorLocation()).GetSafeNormal();
		}

		const FVector LocalDir = GetActorTransform().InverseTransformVectorNoScale(WorldDir).GetSafeNormal();
		const bool bIsHeavy = (EffectiveDmg >= 15.0f);
		AFGCharacterPlayer* InstigatorPlayer = Cast<AFGCharacterPlayer>(EventInstigator ? EventInstigator->GetPawn() : nullptr);
		if (!IsValid(InstigatorPlayer) && IsValid(DamageCauser))
		{
			InstigatorPlayer = Cast<AFGCharacterPlayer>(DamageCauser->GetInstigator());
		}
		NetMulticast_OnTargetHit(LocalDir, EffectiveDmg, mTotalStrikes, bIsHeavy, InstigatorPlayer);
	}
	return EffectiveDmg;
}

void AFFBuildablePropTargetBase::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	(void)state;
	if (!HasAuthority())
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if ((Now - mLastHitTime) < 0.25)
	{
		return;
	}
	if ((Now - mLastHitTime) > 4.0)
	{
		mTotalStrikes = 0;
	}
	mLastHitTime = Now;
	++mTotalStrikes;

	FVector WorldDir = GetActorForwardVector();
	if (IsValid(byCharacter))
	{
		WorldDir = (GetActorLocation() - byCharacter->GetActorLocation()).GetSafeNormal();
	}
	const FVector LocalDir = GetActorTransform().InverseTransformVectorNoScale(WorldDir).GetSafeNormal();
	NetMulticast_OnTargetHit(LocalDir, 10.0f, mTotalStrikes, false, byCharacter);
}

FText AFFBuildablePropTargetBase::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
	return FText::FromString(FString::Printf(
		TEXT("Strike with any weapon or press [%s] to Test %s"),
		*KeyText.ToString(),
		mTargetLabel));
}

void AFFBuildablePropTargetBase::NetMulticast_OnTargetHit_Implementation(
	FVector_NetQuantizeNormal LocalImpactDir,
	float DamageAmount,
	int32 StrikeCount,
	bool bIsHeavy,
	AFGCharacterPlayer* InstigatorPlayer)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}

	const float Scale = FMath::Clamp(0.45f + (DamageAmount / 35.0f), 0.45f, 1.35f);
	mWobbleElapsed = 0.0f;
	mWobbleAmp = mMaxWobbleDeg * Scale;
	mSpinAmp = mSpinOnHit ? (16.0f * Scale) : 0.0f;
	FVector2D Planar(LocalImpactDir.X, LocalImpactDir.Y);
	if (Planar.SizeSquared() < 0.01f)
	{
		Planar = FVector2D(1.0f, 0.25f);
	}
	mWobbleAxis = Planar.GetSafeNormal();
	SetActorTickEnabled(true);

	const TCHAR* SfxPath = bIsHeavy
		? TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_WardingRod_Strike.SW_FF_WardingRod_Strike")
		: ((StrikeCount & 1)
			? TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_01.SW_FF_Axe_ChopWood_01")
			: TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Axe_ChopWood_03.SW_FF_Axe_ChopWood_03"));
	FFantisAudioPatcher::PlayOneShotAtLocation(
		GetWorld(),
		SfxPath,
		GetActorLocation() + FVector(0.0f, 0.0f, 110.0f),
		EFantisAudioBus::Equipment,
		EFantisAttenuationPreset::MachineSmall,
		bIsHeavy ? 0.92f : 0.80f,
		FMath::FRandRange(0.92f, 1.08f));

	if (IsValid(InstigatorPlayer) && InstigatorPlayer->IsLocallyControlled())
	{
		SendLocalChatToast(
			GetWorld(),
			mTargetLabel,
			FString::Printf(TEXT("Strike #%d — %.0f damage!"), StrikeCount, DamageAmount),
			FLinearColor(0.96f, 0.78f, 0.34f, 1.0f));
	}
#else
	(void)LocalImpactDir;
	(void)DamageAmount;
	(void)StrikeCount;
	(void)bIsHeavy;
	(void)InstigatorPlayer;
#endif
}

// ===========================================================================
// Pack 1 — Guild Square & Town Commons Pack
// ===========================================================================

AFFBuildablePropStoneWell::AFFBuildablePropStoneWell()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropStoneWell_Name", "FantisFactory Stone Well");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropStoneWell_Desc",
		"Roofed cobblestone-and-timber wishing well with a hand-cranked oak windlass, iron-banded bucket, and cool spring basin. Press [E] to draw fresh water.");

	SetDecorUseable(true);
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_StoneWell.SM_FF_Prop_StoneWell");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 100.0f, 100.0f, 285.0f);
}

void AFFBuildablePropStoneWell::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	(void)state;
	if (!HasAuthority())
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if ((Now - mLastUseTime) < 1.0)
	{
		return;
	}
	mLastUseTime = Now;
	NetMulticast_OnWellUsed(byCharacter);
}

FText AFFBuildablePropStoneWell::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
	return FText::FromString(FString::Printf(TEXT("Press [%s] to Draw Spring Water"), *KeyText.ToString()));
}

void AFFBuildablePropStoneWell::NetMulticast_OnWellUsed_Implementation(AFGCharacterPlayer* InstigatorPlayer)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	const FVector SfxLoc = GetActorLocation() + FVector(0.0f, 0.0f, 115.0f);
	FFantisAudioPatcher::PlayOneShotAtLocation(
		GetWorld(),
		TEXT("/FantisFactoryMedia/Audio/SFX/Machines/SW_FF_Windmill_Brake.SW_FF_Windmill_Brake"),
		SfxLoc,
		EFantisAudioBus::FactoryGeneric,
		EFantisAttenuationPreset::MachineSmall,
		0.55f,
		1.18f);
	FFantisAudioPatcher::PlayOneShotAtLocation(
		GetWorld(),
		TEXT("/FantisFactoryMedia/Audio/SFX/Equipment/SW_FF_Elixir_Drink.SW_FF_Elixir_Drink"),
		SfxLoc,
		EFantisAudioBus::Equipment,
		EFantisAttenuationPreset::MachineSmall,
		0.80f,
		0.92f);
	if (IsValid(InstigatorPlayer) && InstigatorPlayer->IsLocallyControlled())
	{
		SendLocalChatToast(
			GetWorld(),
			TEXT("Stone Well"),
			TEXT("You crank the oak windlass and draw a cool bucket of mountain spring water."),
			FLinearColor(0.42f, 0.82f, 0.96f, 1.0f));
	}
#else
	(void)InstigatorPlayer;
#endif
}

AFFBuildablePropGuildNoticeBoard::AFFBuildablePropGuildNoticeBoard()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropGuildNoticeBoard_Name", "Guild Notice Board");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropGuildNoticeBoard_Desc",
		"Shingle-roofed town square bulletin board pinned with wax-sealed Guild charters, bounties, and rumors. Press [E] to read posted notices.");

	SetDecorUseable(true);
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_GuildNoticeBoard.SM_FF_Prop_GuildNoticeBoard");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 95.0f, 45.0f, 245.0f);
}

void AFFBuildablePropGuildNoticeBoard::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	(void)state;
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && IsValid(byCharacter) && byCharacter->IsLocallyControlled())
	{
		const int32 Count = static_cast<int32>(UE_ARRAY_COUNT(kGuildBulletins));
		const TCHAR* Text = kGuildBulletins[mBulletinIndex % Count];
		mBulletinIndex = (mBulletinIndex + 1) % Count;
		FFantisAudioPatcher::PlayOneShotAtLocation(
			GetWorld(),
			TEXT("/FantisFactoryMedia/Audio/SFX/UI/SW_FF_LaunchUI_Click.SW_FF_LaunchUI_Click"),
			GetActorLocation() + FVector(0.0f, 0.0f, 145.0f),
			EFantisAudioBus::UI,
			EFantisAttenuationPreset::MachineSmall,
			0.70f,
			1.0f);
		SendLocalChatToast(
			GetWorld(),
			TEXT("Guild Notice Board"),
			Text,
			FLinearColor(0.95f, 0.85f, 0.56f, 1.0f));
	}
#endif
}

FText AFFBuildablePropGuildNoticeBoard::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
	return FText::FromString(FString::Printf(TEXT("Press [%s] to Read Guild Notice"), *KeyText.ToString()));
}

AFFBuildablePropMarketStall::AFFBuildablePropMarketStall()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropMarketStall_Name", "Market Provision Stall");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropMarketStall_Desc",
		"Striped canvas-awning timber booth stocked with grain sacks, stoneware amphorae, and hanging brass merchant scales for town squares and trade hubs.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_MarketStall.SM_FF_Prop_MarketStall");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 160.0f, 98.0f, 285.0f);
}

AFFBuildablePropCourtyardBench::AFFBuildablePropCourtyardBench()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropCourtyardBench_Name", "Courtyard Oak Bench");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropCourtyardBench_Desc",
		"Carved oak-and-wrought-iron plaza bench sized cleanly for Keep courtyards, promenades, and Grand Railway platforms.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_CourtyardBench.SM_FF_Prop_CourtyardBench");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 105.0f, 43.0f, 105.0f);
}

AFFBuildablePropGuildSignpost::AFFBuildablePropGuildSignpost()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropGuildSignpost_Name", "Guild Directional Signpost");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropGuildSignpost_Desc",
		"Hewn timber crossroads fingerpost crowned with a forged wrought-iron finial and four angled trail boards.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_GuildSignpost.SM_FF_Prop_GuildSignpost");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 68.0f, 58.0f, 285.0f);
}

// ===========================================================================
// Pack 2 — Quarry, Mine & Smithy Yard Pack
// ===========================================================================

AFFBuildablePropOreStoneCart::AFFBuildablePropOreStoneCart()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropOreStoneCart_Name", "Ore & Stone Handcart");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropOreStoneCart_Desc",
		"Two-wheeled iron-rimmed wooden quarry handcart brimming with freshly dug Bog Iron ore and rough Fieldstone boulders.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_OreStoneCart.SM_FF_Prop_OreStoneCart");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 118.0f, 68.0f, 125.0f);
}

AFFBuildablePropAnvilQuench::AFFBuildablePropAnvilQuench()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropAnvilQuench_Name", "Blacksmith's Anvil & Quench Trough");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropAnvilQuench_Desc",
		"Forged horn anvil seated on an iron-banded oak stump beside a water-filled timber quench barrel, hammer, and smithy tongs.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_AnvilQuench.SM_FF_Prop_AnvilQuench");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 88.0f, 58.0f, 115.0f);
}

AFFBuildablePropFirewoodRack::AFFBuildablePropFirewoodRack()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropFirewoodRack_Name", "Covered Firewood & Timber Rack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropFirewoodRack_Desc",
		"Sloped-shingle log shed stacked high with split seasoned oak firewood for Hearth Burners and frontier smelteries.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_FirewoodRack.SM_FF_Prop_FirewoodRack");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 113.0f, 53.0f, 185.0f);
}

AFFBuildablePropQuarryWinch::AFFBuildablePropQuarryWinch()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropQuarryWinch_Name", "Quarry Winch & Stone Pallet");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropQuarryWinch_Desc",
		"Hand-cranked wooden derrick crane rigged with heavy iron lifting chains beside stacked ashlar Cut Stone blocks.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_QuarryWinch.SM_FF_Prop_QuarryWinch");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 120.0f, 95.0f, 285.0f);
}

AFFBuildablePropCoalBunker::AFFBuildablePropCoalBunker()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropCoalBunker_Name", "Forge Coal Bunker & Shovel Stand");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropCoalBunker_Desc",
		"Iron-strapped timber fuel bunker piled with black anthracite coal, complete with stoking shovel and side lantern hook.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_CoalBunker.SM_FF_Prop_CoalBunker");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 105.0f, 78.0f, 155.0f);
}

// ===========================================================================
// Pack 3 — Guild Garrison & Training Yard Pack
// ===========================================================================

AFFBuildablePropTrainingDummy::AFFBuildablePropTrainingDummy()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropTrainingDummy_Name", "Workable Training Dummy");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropTrainingDummy_Desc",
		"Armored burlap-and-timber knight training dummy on a heavy cross-brace stand. Strike with any melee or ranged weapon (or press [E]) to test damage and recoil.");
	mTargetLabel = TEXT("Training Dummy");
	mMaxWobbleDeg = 18.0f;
	mWobbleFreqHz = 2.6f;
	mWobbleDampRate = 2.2f;
	mSpinOnHit = true;
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_TrainingDummy.SM_FF_Prop_TrainingDummy");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 78.0f, 55.0f, 205.0f);
}

AFFBuildablePropArcheryTarget::AFFBuildablePropArcheryTarget()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropArcheryTarget_Name", "Crossbow Archery Target");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropArcheryTarget_Desc",
		"Woven-straw painted bullseye butt mounted on an oak tripod with side bolt quiver. Shudders and logs damage when struck by Arcane Arquebus, Grimoire, or melee hits.");
	mTargetLabel = TEXT("Archery Target");
	mMaxWobbleDeg = 11.0f;
	mWobbleFreqHz = 3.8f;
	mWobbleDampRate = 3.2f;
	mSpinOnHit = false;
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_ArcheryTarget.SM_FF_Prop_ArcheryTarget");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 68.0f, 63.0f, 195.0f);
}

AFFBuildablePropWeaponRack::AFFBuildablePropWeaponRack()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropWeaponRack_Name", "Garrison Weapon & Shield Rack");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropWeaponRack_Desc",
		"Heavy oak garrison armory rack displaying steel halberds, crossbows, warding rods, and iron-bound Guild kite shields.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_WeaponRack.SM_FF_Prop_WeaponRack");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 108.0f, 48.0f, 205.0f);
}

AFFBuildablePropSentryBell::AFFBuildablePropSentryBell()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropSentryBell_Name", "Guardhouse Sentry Bell");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropSentryBell_Desc",
		"Timber watchpost on carved masonry plinth suspending a cast-bronze alarm bell. Press [E] to toll the Guild bell across the courtyard.");
	SetDecorUseable(true);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	if (IsValid(mPropMesh))
	{
		mPropMesh->SetMobility(EComponentMobility::Movable);
	}
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_SentryBell.SM_FF_Prop_SentryBell");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 65.0f, 58.0f, 280.0f);
}

void AFFBuildablePropSentryBell::BeginPlay()
{
	Super::BeginPlay();
	SetActorTickEnabled(false);
}

void AFFBuildablePropSentryBell::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(mPropMesh))
	{
		SetActorTickEnabled(false);
		return;
	}
	mRingElapsed += DeltaSeconds;
	const float Decay = FMath::Exp(-1.8f * mRingElapsed);
	const float Amp = mRingAmp * Decay;
	if (Amp < 0.05f)
	{
		mPropMesh->SetRelativeRotation(FRotator::ZeroRotator);
		mRingAmp = 0.0f;
		SetActorTickEnabled(false);
		return;
	}
	const float Sway = Amp * FMath::Sin(mRingElapsed * UE_TWO_PI * 2.1f);
	mPropMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, Sway));
#endif
}

void AFFBuildablePropSentryBell::OnUse_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state)
{
	(void)byCharacter;
	(void)state;
	if (!HasAuthority())
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if ((Now - mLastRingTime) < 1.2)
	{
		return;
	}
	mLastRingTime = Now;
	NetMulticast_OnBellRung();
}

FText AFFBuildablePropSentryBell::GetLookAtDecription_Implementation(AFGCharacterPlayer* byCharacter, const FUseState& state) const
{
	(void)state;
	AFGPlayerController* PC = Cast<AFGPlayerController>(byCharacter ? byCharacter->GetController() : nullptr);
	const FText KeyText = PC ? PC->GetKeyNameForUseAction() : FText::FromString(TEXT("E"));
	return FText::FromString(FString::Printf(TEXT("Press [%s] to Ring Guardhouse Bell"), *KeyText.ToString()));
}

void AFFBuildablePropSentryBell::NetMulticast_OnBellRung_Implementation()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || IsRunningCommandlet())
	{
		return;
	}
	mRingElapsed = 0.0f;
	mRingAmp = 2.6f;
	SetActorTickEnabled(true);
	FFantisAudioPatcher::PlayOneShotAtLocation(
		GetWorld(),
		TEXT("/FantisFactoryMedia/Audio/SFX/Keep/SW_FF_Keep_GuildBell.SW_FF_Keep_GuildBell"),
		GetActorLocation() + FVector(0.0f, 0.0f, 210.0f),
		EFantisAudioBus::FactoryGeneric,
		EFantisAttenuationPreset::DistantBell,
		0.95f,
		FMath::FRandRange(0.97f, 1.03f));
#endif
}

AFFBuildablePropWallShield::AFFBuildablePropWallShield()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropWallShield_Name", "Heraldic Wall Shield & Halberds");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropWallShield_Desc",
		"Wall-mounted riveted iron and brass Artificer's Guild heater shield crossed over twin steel halberds.");
	mHologramClass = AFFWallTorchHologram::StaticClass();
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_WallShield.SM_FF_Prop_WallShield");
	if (IsValid(mPropMesh))
	{
		mPropMesh->SetRelativeLocation(FVector(22.0f, 0.0f, 0.0f));
	}
	ConfigureWallPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 60.0f, 68.0f, 83.0f);
}

// ===========================================================================
// Pack 4 — Dragon Trophies & Sky-Hunter Relics Pack
// ===========================================================================

AFFBuildablePropDragonHeadTrophy::AFFBuildablePropDragonHeadTrophy()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropDragonHeadTrophy_Name", "Mounted Dragon Head Wall Trophy");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropDragonHeadTrophy_Desc",
		"Sculpted bronze-and-obsidian Sky Dragon head mounted upon a riveted dark-oak heraldic plaque. Earned by petting the Sky Dragon or via the Dragon Trophies Guild Pack.");
	mHologramClass = AFFWallTorchHologram::StaticClass();
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_DragonHeadTrophy.SM_FF_Prop_DragonHeadTrophy");
	if (IsValid(mPropMesh))
	{
		mPropMesh->SetRelativeLocation(FVector(16.0f, 0.0f, 0.0f));
	}
	ConfigureWallPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 152.0f, 78.0f, 98.0f);
}

AFFBuildablePropDragonSkullPedestal::AFFBuildablePropDragonSkullPedestal()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropDragonSkullPedestal_Name", "Dragon Skull Pedestal Monument");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropDragonSkullPedestal_Desc",
		"Grand carved stone-and-brass museum pedestal displaying an ancient Sky Dragon skull crowned with subtle runic trim.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_DragonSkullPedestal.SM_FF_Prop_DragonSkullPedestal");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 93.0f, 113.0f, 240.0f);
}

AFFBuildablePropDragonClawUrn::AFFBuildablePropDragonClawUrn()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropDragonClawUrn_Name", "Dragon-Claw Ember Urn");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropDragonClawUrn_Desc",
		"Ornate forged-iron dragon talons cradling a glowing brazier urn with warm flickering firelight. Press [E] to snuff or relight.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_DragonClawUrn.SM_FF_Prop_DragonClawUrn");
	mTorchLabel = TEXT("Dragon-Claw Urn");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 146.0f);
	mLightOffsetCm = mFlameOffsetCm + FVector(0.0f, 0.0f, 24.0f);
	mHasExplicitLightOffset = true;
	mFlameScale = 1.65f;
	mBaseLightIntensity = 90.0f;
	mLightAttenuationRadius = 2100.0f;
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 63.0f, 63.0f, 175.0f);

	mFlameMesh->SetRelativeLocation(mFlameOffsetCm);
	mFlameMesh->SetRelativeScale3D(FVector(mFlameScale));
	mTorchLight->SetRelativeLocation(mLightOffsetCm);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetLightColor(FLinearColor(1.0f, 0.48f, 0.16f), true);
}

AFFBuildablePropSkySpyglass::AFFBuildablePropSkySpyglass()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropSkySpyglass_Name", "Sky-Hunter's Spyglass Stand");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropSkySpyglass_Desc",
		"Long burnished-brass astronomical observation telescope mounted on an oak-and-brass surveyor tripod for Keep towers and overlooks.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_SkySpyglass.SM_FF_Prop_SkySpyglass");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 78.0f, 58.0f, 195.0f);
}

AFFBuildablePropDragonTapestry::AFFBuildablePropDragonTapestry()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropDragonTapestry_Name", "Heraldic Dragon Wall Tapestry");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropDragonTapestry_Desc",
		"Tall crimson-and-gold embroidered Sky Dragon standard suspended from a wrought-iron wall crossbar.");
	mHologramClass = AFFWallTorchHologram::StaticClass();
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_DragonTapestry.SM_FF_Prop_DragonTapestry");
	if (IsValid(mPropMesh))
	{
		mPropMesh->SetRelativeLocation(FVector(22.0f, 0.0f, 0.0f));
	}
	ConfigureWallPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 48.0f, 88.0f, 155.0f);
}

// ===========================================================================
// Pack 5 — Alchemist's Sanctum & Arcane Study Pack
// ===========================================================================

AFFBuildablePropPotionCabinet::AFFBuildablePropPotionCabinet()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropPotionCabinet_Name", "Alchemist's Potion Cabinet");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropPotionCabinet_Desc",
		"Tall dark-oak apothecary shelf cabinet stocked with glowing amber, emerald, and cyan potion flasks, brass alembic, mortar, and scrolls.");
	mPropMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_PotionCabinet.SM_FF_Prop_PotionCabinet");
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 83.0f, 43.0f, 255.0f);
}

AFFBuildablePropGrimoireLectern::AFFBuildablePropGrimoireLectern()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropGrimoireLectern_Name", "Scholar's Grimoire Lectern");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropGrimoireLectern_Desc",
		"Carved dark-oak reading lectern bearing an open brass-clasped grimoire illuminated by warm beeswax candlelight. Press [E] to snuff or relight.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_GrimoireLectern.SM_FF_Prop_GrimoireLectern");
	mFlameMeshAssetPath = nullptr;
	mTorchLabel = TEXT("Lectern Candles");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 148.0f);
	mLightOffsetCm = FVector(0.0f, 0.0f, 155.0f);
	mHasExplicitLightOffset = true;
	mFlameScale = 0.0f;
	mBaseLightIntensity = 42.0f;
	mLightAttenuationRadius = 1100.0f;
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 58.0f, 50.0f, 155.0f);

	mFlameMesh->SetVisibility(false, false);
	mFlameMesh->SetHiddenInGame(true, false);
	mTorchLight->SetRelativeLocation(mLightOffsetCm);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetLightColor(FLinearColor(1.0f, 0.72f, 0.36f), true);
}

AFFBuildablePropCelestialOrrery::AFFBuildablePropCelestialOrrery()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropCelestialOrrery_Name", "Clockwork Celestial Orrery");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropCelestialOrrery_Desc",
		"Ornate brass-and-marble astronomical orrery with geared armillary rings orbiting a luminous arcane sun. Press [E] to toggle its solar radiance.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_CelestialOrrery.SM_FF_Prop_CelestialOrrery");
	mFlameMeshAssetPath = nullptr;
	mTorchLabel = TEXT("Orrery Sun");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 155.0f);
	mLightOffsetCm = FVector(0.0f, 0.0f, 158.0f);
	mHasExplicitLightOffset = true;
	mFlameScale = 0.0f;
	mBaseLightIntensity = 64.0f;
	mLightAttenuationRadius = 1450.0f;
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 78.0f, 78.0f, 225.0f);

	mFlameMesh->SetVisibility(false, false);
	mFlameMesh->SetHiddenInGame(true, false);
	mTorchLight->SetRelativeLocation(mLightOffsetCm);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetLightColor(FLinearColor(1.0f, 0.86f, 0.48f), true);
}

AFFBuildablePropArcaneCrystalPlinth::AFFBuildablePropArcaneCrystalPlinth()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropArcaneCrystalPlinth_Name", "Arcane Crystal Plinth");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropArcaneCrystalPlinth_Desc",
		"Runic obsidian-and-brass pedestal cradling a radiant cyan-violet arcane quartz cluster. Press [E] to toggle its mana radiance.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_ArcaneCrystalPlinth.SM_FF_Prop_ArcaneCrystalPlinth");
	mFlameMeshAssetPath = nullptr;
	mTorchLabel = TEXT("Arcane Crystal");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 200.0f);
	mLightOffsetCm = FVector(0.0f, 0.0f, 205.0f);
	mHasExplicitLightOffset = true;
	mFlameScale = 0.0f;
	mBaseLightIntensity = 72.0f;
	mLightAttenuationRadius = 1550.0f;
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 58.0f, 58.0f, 245.0f);

	mFlameMesh->SetVisibility(false, false);
	mFlameMesh->SetHiddenInGame(true, false);
	mTorchLight->SetRelativeLocation(mLightOffsetCm);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetLightColor(FLinearColor(0.32f, 0.85f, 1.0f), true);
}

AFFBuildablePropAlchemicalCauldron::AFFBuildablePropAlchemicalCauldron()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "Build_PropAlchemicalCauldron_Name", "Bubbling Alchemical Cauldron");
	mDescription = NSLOCTEXT(
		"FantisFactory",
		"Build_PropAlchemicalCauldron_Desc",
		"Riveted cast-iron cauldron suspended over a dressed-stone hearth ring, simmering with luminous emerald elixir beneath hanging herbs. Press [E] to toggle hearth glow.");

	mHologramClass = AFFDecorFloorHologram::StaticClass();
	mBodyMeshAssetPath = TEXT("/FantisFactory/Shop/Meshes/SM_FF_Prop_AlchemicalCauldron.SM_FF_Prop_AlchemicalCauldron");
	mFlameMeshAssetPath = nullptr;
	mTorchLabel = TEXT("Cauldron Hearth");
	mFlameOffsetCm = FVector(0.0f, 0.0f, 108.0f);
	mLightOffsetCm = FVector(0.0f, 0.0f, 118.0f);
	mHasExplicitLightOffset = true;
	mFlameScale = 0.0f;
	mBaseLightIntensity = 68.0f;
	mLightAttenuationRadius = 1500.0f;
	ConfigureFloorPropBounds(mCollisionBox, mClearanceData, mFallbackBoxCenterCm, mFallbackBoxExtentCm, 103.0f, 83.0f, 205.0f);

	mFlameMesh->SetVisibility(false, false);
	mFlameMesh->SetHiddenInGame(true, false);
	mTorchLight->SetRelativeLocation(mLightOffsetCm);
	mTorchLight->SetIntensity(mBaseLightIntensity);
	mTorchLight->SetAttenuationRadius(mLightAttenuationRadius);
	mTorchLight->SetLightColor(FLinearColor(0.28f, 0.96f, 0.48f), true);
}
