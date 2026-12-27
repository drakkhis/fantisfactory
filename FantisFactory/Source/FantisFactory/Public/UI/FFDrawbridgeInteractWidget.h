#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "UI/FGInteractWidget.h"
#include "FFDrawbridgeInteractWidget.generated.h"

class AFFBuildableDrawbridgeBase;
struct FVehiclePathVisualizationHandle;

#if !UE_SERVER
class SBorder;
class STextBlock;
#endif

/**
 * Compact pure-C++ FantisFactory Slate control panel opened when pressing [E] on a
 * Fortress Vehicle Drawbridge (Timber Moat or Fortress Stone). Lights up the built-in
 * Universal Vehicle Path arrows live in the viewport behind the card so players can
 * set Operating Mode or Reverse Road Direction (including synchronized 32m paired
 * crossings) while standing, crouching, or flying.
 */
UCLASS()
class FANTISFACTORY_API UFFDrawbridgeInteractWidget : public UFGInteractWidget
{
	GENERATED_BODY()

public:
	UFFDrawbridgeInteractWidget(const FObjectInitializer& ObjectInitializer);

	virtual void ReleaseSlateResources(bool bReleaseChildren) override;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
#if !UE_SERVER
	struct FSlateBrushes;

	AFFBuildableDrawbridgeBase* GetTargetDrawbridge() const;
	void RefreshDisplay();

	FReply HandleSetModeClicked(uint8 ModeRaw);
	FReply HandleReverseRoadClicked();
	FReply HandleCloseClicked();

	TSharedPtr<FSlateBrushes> Brushes;
	TSharedPtr<STextBlock> TitleText;
	TSharedPtr<SBorder> PairedBadgeBorder;
	TSharedPtr<SBorder> ModeBtnBorders[3];
	TSharedPtr<STextBlock> ModeBtnTexts[3];
	TSharedPtr<STextBlock> RoadFlowText;
	TSharedPtr<STextBlock> RoadSubText;
	TSharedPtr<FVehiclePathVisualizationHandle> ActivePathVisualizationHandle;
#endif

	FTimerHandle RefreshTimerHandle;
};
