#include "Buildables/FFDrawbridgeRCO.h"

#include "Buildables/FFBuildableDrawbridge.h"
#include "Net/UnrealNetwork.h"

void UFFDrawbridgeRCO::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UFFDrawbridgeRCO, mForceNetField_UFFDrawbridgeRCO);
}

void UFFDrawbridgeRCO::Server_SetDrawbridgeMode_Implementation(
	AFFBuildableDrawbridgeBase* Bridge,
	uint8 NewModeRaw)
{
	if (IsValid(Bridge) && !Bridge->IsActorBeingDestroyed())
	{
		Bridge->SetDrawbridgeModeAuthoritative(NewModeRaw, true);
	}
}

void UFFDrawbridgeRCO::Server_ReverseRoadDirection_Implementation(AFFBuildableDrawbridgeBase* Bridge)
{
	if (IsValid(Bridge) && !Bridge->IsActorBeingDestroyed())
	{
		Bridge->ReverseRoadDirectionAuthoritative(true);
	}
}
