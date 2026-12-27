#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "FantisSignAutoFillPatcher.generated.h"

class UFGInteractWidget;
class UUserWidget;

/**
 * Lightweight UObject callback proxy owned by the injected Sign Auto-Fill button.
 * Keeps UFUNCTION() bindings GC-safe and automatically destroyed with its parent button.
 */
UCLASS()
class FANTISFACTORY_API UFFSignAutoFillButtonHandler : public UObject
{
	GENERATED_BODY()

public:
	TWeakObjectPtr<UFGInteractWidget> SignInteractWidget;
	TWeakObjectPtr<UUserWidget> IconCardWidget;

	UFUNCTION()
	void HandleAutoFillClicked();

	UFUNCTION()
	void HandleAutoFillCheckChanged(bool bIsChecked);
};

/**
 * Runtime UI patcher for Satisfactory's Sign Configure HUD (BPW_SignInteractWidget_C).
 * Injects a native "AUTO FILL TEXT" button and persistent "Auto-fill on icon change"
 * checkbox inside the primary ICON card directly beneath "SELECT IMAGE".
 */
class FANTISFACTORY_API FFantisSignAutoFillPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();
};
