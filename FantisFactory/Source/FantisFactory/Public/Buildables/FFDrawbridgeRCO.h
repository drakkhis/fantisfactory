#pragma once

#include "CoreMinimal.h"
#include "FGRemoteCallObject.h"
#include "FFDrawbridgeRCO.generated.h"

class AFFBuildableDrawbridgeBase;

/**
 * Per-player Remote Call Object forwarding client Fortress Drawbridge Control Panel
 * commands (mode selection & live road direction reversal) to the authoritative server.
 */
UCLASS()
class FANTISFACTORY_API UFFDrawbridgeRCO : public UFGRemoteCallObject
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(Server, Reliable)
	void Server_SetDrawbridgeMode(AFFBuildableDrawbridgeBase* Bridge, uint8 NewModeRaw);

	UFUNCTION(Server, Reliable)
	void Server_ReverseRoadDirection(AFFBuildableDrawbridgeBase* Bridge);

	UPROPERTY(Replicated, Meta = (NoAutoJson))
	bool mForceNetField_UFFDrawbridgeRCO = false;
};
