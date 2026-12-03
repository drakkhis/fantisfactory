#pragma once

#include "CoreMinimal.h"
#include "UI/FGPresentationSlideWidget.h"
#include "FantisSpireSlideWidgets.generated.h"

class SWidget;
class UTexture2D;
struct FGeometry;

#if !UE_SERVER
struct FFantisSpireSlideSlateState;
#endif

/**
 * Base native C++ widget for Master Aldric's animated medieval illuminated-parchment
 * Space Elevator ("Spire of Ascension") Phase 1-5 proclamations.
 * Renders via SScaleBox (ScaleToFit) -> 1280x720 SBox -> SConstraintCanvas using
 * pure TEXTUREGROUP_UI textures (zero custom materials) synced to Master Aldric's VO.
 */
UCLASS(Abstract)
class FANTISFACTORY_API UFFPresentationSlideWidget : public UFGPresentationSlideWidget
{
	GENERATED_BODY()

public:
	UFFPresentationSlideWidget(const FObjectInitializer& ObjectInitializer);
	virtual ~UFFPresentationSlideWidget() override;

	/** Slide index into FantisSpireSlidesManifest::GSlides (-1 for abstract base). */
	virtual int32 GetSpireSlideId() const { return -1; }

	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual void ReleaseSlateResources(bool bReleaseChildren) override;
	virtual TSharedRef<SWidget> RebuildWidget() override;

	/** Returns true for MSG_PA_Phase1_Loading .. MSG_PA_Phase5_Loading. */
	static bool IsSpirePresentationMessage(const TCHAR* AssetName);

	/**
	 * Resolves the custom slide class (on slide-start subtitles, nullptr on continuation lines),
	 * owning SlideId, and slide start offset in the VO waveform.
	 */
	static TSubclassOf<UFGPresentationSlideWidget> ResolveSlideClassForMessage(
		const FString& AssetName,
		int32 SubtitleIndex,
		int32& OutSlideId,
		float& OutSlideStartOffsetSec,
		bool& OutIsSlideStart);

	/** Synchronizes the live slide widget (or queues pending sync until NativeConstruct) to VO time. */
	static void SyncActiveSlideToTime(int32 ExpectedSlideId, float TargetElapsedSec, bool bForceSnap);

#if WITH_EDITOR
	/** Runs Linux/Editor smoke validation + optional offscreen Vulkan Slate pixel render for all 21 Spire slides. */
	UFUNCTION(BlueprintCallable, Category = "FantisFactory|Testing")
	static FString RunSpireSlidesEditorSelfTest(const FString& OutOutputDir, bool bRenderImages = true);
#endif

protected:
	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> LoadedTextures;

private:
#if !UE_SERVER
	void ApplyVisualStateForElapsed();

	TSharedPtr<FFantisSpireSlideSlateState> SlateState;
	float ElapsedSec = 0.0f;
	bool bHasConstructedOnce = false;
#endif
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase1_0_Splash final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 0; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase1_1_ShipmentReady final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 1; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase1_2_Upcoming final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 2; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase1_3_NextObjective final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 3; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase2_0_Splash final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 4; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase2_1_ShipmentReady final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 5; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase2_2_Upcoming final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 6; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase2_3_NextObjective final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 7; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase3_0_Splash final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 8; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase3_1_ShipmentReady final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 9; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase3_2_Upcoming final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 10; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase3_3_NextObjective final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 11; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase3_4_Chronicles final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 12; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase4_0_Splash final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 13; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase4_1_ShipmentReady final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 14; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase4_2_Upcoming final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 15; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase4_3_NextObjective final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 16; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase4_4_Counsel final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 17; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase5_0_Splash final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 18; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase5_1_Marvel final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 19; }
};

UCLASS()
class FANTISFACTORY_API UFFSlide_Phase5_2_Finale final : public UFFPresentationSlideWidget
{
	GENERATED_BODY()
public:
	virtual int32 GetSpireSlideId() const override { return 20; }
};
