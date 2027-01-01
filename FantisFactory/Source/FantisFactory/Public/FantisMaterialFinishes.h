#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/NetSerialization.h"
#include "FGCustomizationRecipe.h"
#include "FGCustomizerSubCategory.h"
#include "FGFactoryColoringTypes.h"
#include "FGSaveInterface.h"
#include "FGSchematic.h"
#include "FGSchematicCategory.h"
#include "FantisMaterialFinishCore.h"
#include "Net/Serialization/FastArraySerializer.h"
#include "Subsystem/ModSubsystem.h"
#include "FantisMaterialFinishes.generated.h"

class AFGBuildable;
class AFGBuildablePipeBase;
class AFGBuildablePipeline;
class AFGBuildablePipelineFlowIndicator;
class AFGLightweightBuildableSubsystem;
class AFFMaterialFinishSubsystem;
class UFGBuildGunStatePaint;
class UMaterialInterface;
class UMeshComponent;
struct FInstanceData;
struct FLightweightBuildableInstanceRef;
struct FRuntimeBuildableInstanceData;

// ============================================================================
// 1. Customizer SubCategories (under CC_Skin "Finishes & Glamours") & Shop SubCategory
// ============================================================================

UCLASS()
class FANTISFACTORY_API UCSC_FF_Finishes_Wood : public UFGCustomizerSubCategory
{
	GENERATED_BODY()
public:
	UCSC_FF_Finishes_Wood();
};

UCLASS()
class FANTISFACTORY_API UCSC_FF_Finishes_Stone : public UFGCustomizerSubCategory
{
	GENERATED_BODY()
public:
	UCSC_FF_Finishes_Stone();
};

UCLASS()
class FANTISFACTORY_API UCSC_FF_Finishes_PrimaryMetal : public UFGCustomizerSubCategory
{
	GENERATED_BODY()
public:
	UCSC_FF_Finishes_PrimaryMetal();
};

UCLASS()
class FANTISFACTORY_API UCSC_FF_Finishes_AccentMetal : public UFGCustomizerSubCategory
{
	GENERATED_BODY()
public:
	UCSC_FF_Finishes_AccentMetal();
};

UCLASS()
class FANTISFACTORY_API USC_RSS_FF_MaterialFinishes : public UFGSchematicCategory
{
	GENERATED_BODY()
public:
	USC_RSS_FF_MaterialFinishes();
};

// ============================================================================
// 2. Base Skin Descriptor & 15 Bitmask SkinActorData Classes
// ============================================================================

UCLASS(Abstract)
class FANTISFACTORY_API UFFMaterialFinishSkinDesc : public UFGFactoryCustomizationDescriptor_Skin
{
	GENERATED_BODY()

public:
	UFFMaterialFinishSkinDesc();

	UPROPERTY(EditDefaultsOnly, Category = "FantisFactory|Finishes")
	uint8 FinishChannel = 0; // FantisMaterialFinishCore::EFantisMaterialChannel

	UPROPERTY(EditDefaultsOnly, Category = "FantisFactory|Finishes")
	uint8 FinishId = 0; // 0 = Reset channel

	UPROPERTY(EditDefaultsOnly, Category = "FantisFactory|Finishes")
	bool bIsResetAll = false;

	UPROPERTY(EditDefaultsOnly, Category = "FantisFactory|Finishes")
	FString IconSlug;

	FantisMaterialFinishCore::EFantisMaterialChannel GetChannelEnum() const
	{
		return static_cast<FantisMaterialFinishCore::EFantisMaterialChannel>(FinishChannel);
	}
};

UCLASS(Abstract)
class FANTISFACTORY_API UFFSkinActorDataBase : public UFGFactorySkinActorData
{
	GENERATED_BODY()
};

UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask01 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask02 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask03 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask04 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask05 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask06 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask07 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask08 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask09 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask10 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask11 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask12 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask13 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask14 : public UFFSkinActorDataBase { GENERATED_BODY() };
UCLASS() class FANTISFACTORY_API UFFSkinActorData_Mask15 : public UFFSkinActorDataBase { GENERATED_BODY() };

// ============================================================================
// 3. Concrete Skin Descriptors (48) & Customization Recipes (48)
// ============================================================================

// --- Global Reset ---
UCLASS() class FANTISFACTORY_API USkin_FF_Finish_ResetAll : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Finish_ResetAll(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Finish_ResetAll : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Finish_ResetAll(); };

// --- Wood Channel (Reset + 9 Finishes) ---
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_Reset : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_Reset(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_Reset : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_Reset(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_WarmOak : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_WarmOak(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_WarmOak : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_WarmOak(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_TimberPlanks : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_TimberPlanks(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_TimberPlanks : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_TimberPlanks(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_Mahogany : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_Mahogany(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_Mahogany : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_Mahogany(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_GoldenPine : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_GoldenPine(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_GoldenPine : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_GoldenPine(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_SilverMaple : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_SilverMaple(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_SilverMaple : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_SilverMaple(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_Redwood : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_Redwood(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_Redwood : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_Redwood(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_PaleBirch : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_PaleBirch(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_PaleBirch : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_PaleBirch(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_SmokedEbony : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_SmokedEbony(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_SmokedEbony : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_SmokedEbony(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Wood_Driftwood : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Wood_Driftwood(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Wood_Driftwood : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Wood_Driftwood(); };

// --- Stone Channel (Reset + 12 Finishes) ---
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_Reset : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_Reset(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_Reset : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_Reset(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_DressedLimestone : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_DressedLimestone(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_DressedLimestone : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_DressedLimestone(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_DarkBasalt : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_DarkBasalt(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_DarkBasalt : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_DarkBasalt(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_RoughFieldstone : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_RoughFieldstone(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_RoughFieldstone : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_RoughFieldstone(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_CastleBrick : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_CastleBrick(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_CastleBrick : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_CastleBrick(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_Cobblestone : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_Cobblestone(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_Cobblestone : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_Cobblestone(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_SlateShingles : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_SlateShingles(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_SlateShingles : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_SlateShingles(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_BurnishedMarble : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_BurnishedMarble(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_BurnishedMarble : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_BurnishedMarble(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_Sandstone : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_Sandstone(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_Sandstone : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_Sandstone(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_RedGranite : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_RedGranite(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_RedGranite : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_RedGranite(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_BlueSlate : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_BlueSlate(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_BlueSlate : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_BlueSlate(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_MossyStone : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_MossyStone(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_MossyStone : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_MossyStone(); };
UCLASS() class FANTISFACTORY_API USkin_FF_Stone_ObsidianAshlar : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_Stone_ObsidianAshlar(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_Stone_ObsidianAshlar : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_Stone_ObsidianAshlar(); };

// --- Primary Metal Channel (Reset + 11 Finishes) ---
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_Reset : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_Reset(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_Reset : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_Reset(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_WroughtIron : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_WroughtIron(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_WroughtIron : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_WroughtIron(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_AntiqueBrass : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_AntiqueBrass(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_AntiqueBrass : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_AntiqueBrass(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_HammeredCopper : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_HammeredCopper(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_HammeredCopper : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_HammeredCopper(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_VerdigrisPatina : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_VerdigrisPatina(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_VerdigrisPatina : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_VerdigrisPatina(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_MithrilSteel : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_MithrilSteel(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_MithrilSteel : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_MithrilSteel(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_SunGold : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_SunGold(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_SunGold : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_SunGold(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_ForgedBronze : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_ForgedBronze(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_ForgedBronze : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_ForgedBronze(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_AgedPewter : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_AgedPewter(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_AgedPewter : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_AgedPewter(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_BluedSteel : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_BluedSteel(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_BluedSteel : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_BluedSteel(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_Damascus : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_Damascus(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_Damascus : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_Damascus(); };
UCLASS() class FANTISFACTORY_API USkin_FF_PrimaryMetal_Orichalcum : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_PrimaryMetal_Orichalcum(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_PrimaryMetal_Orichalcum : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_PrimaryMetal_Orichalcum(); };

// --- Accent Trim Metal Channel (Reset + 11 Finishes) ---
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_Reset : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_Reset(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_Reset : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_Reset(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_WroughtIron : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_WroughtIron(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_WroughtIron : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_WroughtIron(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_AntiqueBrass : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_AntiqueBrass(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_AntiqueBrass : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_AntiqueBrass(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_HammeredCopper : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_HammeredCopper(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_HammeredCopper : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_HammeredCopper(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_VerdigrisPatina : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_VerdigrisPatina(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_VerdigrisPatina : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_VerdigrisPatina(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_MithrilSteel : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_MithrilSteel(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_MithrilSteel : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_MithrilSteel(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_SunGold : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_SunGold(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_SunGold : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_SunGold(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_ForgedBronze : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_ForgedBronze(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_ForgedBronze : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_ForgedBronze(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_AgedPewter : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_AgedPewter(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_AgedPewter : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_AgedPewter(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_BluedSteel : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_BluedSteel(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_BluedSteel : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_BluedSteel(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_Damascus : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_Damascus(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_Damascus : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_Damascus(); };
UCLASS() class FANTISFACTORY_API USkin_FF_AccentMetal_Orichalcum : public UFFMaterialFinishSkinDesc { GENERATED_BODY() public: USkin_FF_AccentMetal_Orichalcum(); };
UCLASS() class FANTISFACTORY_API URecipe_FF_AccentMetal_Orichalcum : public UFGCustomizationRecipe { GENERATED_BODY() public: URecipe_FF_AccentMetal_Orichalcum(); };

// ============================================================================
// 4. Schematics: 1 Free Starter + 6 AWESOME Shop Packs
// ============================================================================

UCLASS()
class FANTISFACTORY_API USchematic_FF_CustomizerFinishes_Starter : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_CustomizerFinishes_Starter();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Timber1 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Timber1();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Timber2 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Timber2();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Stone1 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Stone1();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Stone2 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Stone2();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Metal1 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Metal1();
};

UCLASS()
class FANTISFACTORY_API USchematic_FF_Shop_Finishes_Metal2 : public UFGSchematic
{
	GENERATED_BODY()
public:
	USchematic_FF_Shop_Finishes_Metal2();
};

// ============================================================================
// 5. Blueprint- & SaveGame-Safe Component for Full AFGBuildable Actors
// ============================================================================

UCLASS(ClassGroup = (FantisFactory))
class FANTISFACTORY_API UFFMaterialFinishComponent : public UActorComponent, public IFGSaveInterface
{
	GENERATED_BODY()

public:
	UFFMaterialFinishComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;

	// IFGSaveInterface (persists full-actor finishes in both world .sav and Blueprint .sbp archives)
	virtual void PreSaveGame_Implementation(int32 SaveVersion, int32 GameVersion) override {}
	virtual void PostSaveGame_Implementation(int32 SaveVersion, int32 GameVersion) override {}
	virtual void PreLoadGame_Implementation(int32 SaveVersion, int32 GameVersion) override {}
	virtual void PostLoadGame_Implementation(int32 SaveVersion, int32 GameVersion) override;
	virtual void GatherDependencies_Implementation(TArray<UObject*>& OutDependentObjects) override {}
	virtual bool NeedTransform_Implementation() override { return false; }
	virtual bool ShouldSave_Implementation() const override { return PackedFinishes != 0u; }

	UPROPERTY(SaveGame, ReplicatedUsing = OnRep_PackedFinishes)
	uint32 PackedFinishes = 0;

	UFUNCTION()
	void OnRep_PackedFinishes();

	void SetPackedFinishes(uint32 NewPacked);
};

// Ephemeral Build Gun component for replicating middle-click sampled finishes strictly FIFO
// on the AFGBuildGun actor channel (alongside Server_GotoBuildState / Server_ConstructHologram).
UCLASS(ClassGroup = (FantisFactory))
class FANTISFACTORY_API UFFMaterialFinishPlayerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UFFMaterialFinishPlayerComponent();

	// Use int32 in UFUNCTION signature for universal UHT safety; bit-preserving cast to/from uint32.
	UFUNCTION(Server, Reliable)
	void Server_SetSampledFinish(int32 NewPackedFinishes, TSubclassOf<AFGBuildable> NewSampledClass);

	void SetSampledFinishFromLocalClient(uint32 NewPackedFinishes, TSubclassOf<AFGBuildable> NewSampledClass);

	uint32 SampledPackedFinishes = 0;

	UPROPERTY()
	TSubclassOf<AFGBuildable> SampledBuildableClass;
};

// ============================================================================
// 6. Replicated + SaveGame ModSubsystem for Lightweight Buildables
// ============================================================================

USTRUCT()
struct FFFLightweightFinishEntry : public FFastArraySerializerItem
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	TSubclassOf<AFGBuildable> BuildableClass;

	UPROPERTY(SaveGame)
	int32 RuntimeIndex = INDEX_NONE;

	UPROPERTY(SaveGame)
	FVector_NetQuantize100 Location = FVector::ZeroVector;

	UPROPERTY(SaveGame)
	uint32 PackedFinishes = 0;

	void PostReplicatedAdd(const struct FFFLightweightFinishArray& InArraySerializer);
	void PostReplicatedChange(const struct FFFLightweightFinishArray& InArraySerializer);
	void PreReplicatedRemove(const struct FFFLightweightFinishArray& InArraySerializer);
};

USTRUCT()
struct FFFLightweightFinishArray : public FFastArraySerializer
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	TArray<FFFLightweightFinishEntry> Items;

	UPROPERTY(NotReplicated)
	TWeakObjectPtr<AFFMaterialFinishSubsystem> OwnerSubsystem;

	bool NetDeltaSerialize(FNetDeltaSerializeInfo& DeltaParams)
	{
		return FastArrayDeltaSerialize<FFFLightweightFinishEntry, FFFLightweightFinishArray>(Items, DeltaParams, *this);
	}
};

template<>
struct TStructOpsTypeTraits<FFFLightweightFinishArray> : public TStructOpsTypeTraitsBase2<FFFLightweightFinishArray>
{
	enum
	{
		WithNetDeltaSerializer = true,
	};
};

// Replicated-only (NON-SaveGame) FastArray for full AFGBuildable actors (including DORM_Initial
// / NetUpdateFrequency=0 buildables like Pipeline Junctions and Flow Indicators). Persistence
// stays on UFFMaterialFinishComponent for full .sav and .sbp compatibility.
USTRUCT()
struct FFFActorFinishEntry : public FFastArraySerializerItem
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<AFGBuildable> Actor = nullptr;

	UPROPERTY()
	TSubclassOf<AFGBuildable> BuildableClass;

	UPROPERTY()
	FVector_NetQuantize100 Location = FVector::ZeroVector;

	UPROPERTY()
	uint32 PackedFinishes = 0;

	UPROPERTY()
	uint8 bStockVanillaPaint = 0;

	void PostReplicatedAdd(const struct FFFActorFinishArray& InArraySerializer);
	void PostReplicatedChange(const struct FFFActorFinishArray& InArraySerializer);
	void PreReplicatedRemove(const struct FFFActorFinishArray& InArraySerializer);
};

USTRUCT()
struct FFFActorFinishArray : public FFastArraySerializer
{
	GENERATED_BODY()

	UPROPERTY()
	TArray<FFFActorFinishEntry> Items;

	UPROPERTY(NotReplicated)
	TWeakObjectPtr<AFFMaterialFinishSubsystem> OwnerSubsystem;

	bool NetDeltaSerialize(FNetDeltaSerializeInfo& DeltaParams)
	{
		return FastArrayDeltaSerialize<FFFActorFinishEntry, FFFActorFinishArray>(Items, DeltaParams, *this);
	}
};

template<>
struct TStructOpsTypeTraits<FFFActorFinishArray> : public TStructOpsTypeTraitsBase2<FFFActorFinishArray>
{
	enum
	{
		WithNetDeltaSerializer = true,
	};
};

UCLASS()
class FANTISFACTORY_API AFFMaterialFinishSubsystem : public AModSubsystem, public IFGSaveInterface
{
	GENERATED_BODY()

public:
	AFFMaterialFinishSubsystem();

	static AFFMaterialFinishSubsystem* Get(UWorld* World);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	// IFGSaveInterface
	virtual bool ShouldSave_Implementation() const override { return true; }
	virtual bool NeedTransform_Implementation() override { return false; }
	virtual void PostLoadGame_Implementation(int32 SaveVersion, int32 GameVersion) override;

	// Authority mutations for lightweight buildables
	uint32 SetLightweightFinishChannel(
		TSubclassOf<AFGBuildable> BuildableClass,
		int32 RuntimeIndex,
		const FVector& Location,
		FantisMaterialFinishCore::EFantisMaterialChannel Channel,
		uint8 FinishId,
		bool bResetAll);

	uint32 SetLightweightFinishPacked(
		TSubclassOf<AFGBuildable> BuildableClass,
		int32 RuntimeIndex,
		const FVector& Location,
		uint32 NewPacked);

	void RemoveLightweightEntry(TSubclassOf<AFGBuildable> BuildableClass, int32 RuntimeIndex);
	void EvictLocalLookupForRemovedIndex(TSubclassOf<AFGBuildable> BuildableClass, int32 RuntimeIndex);

	uint32 GetLightweightPackedFinishes(TSubclassOf<AFGBuildable> BuildableClass, int32 RuntimeIndex) const;

	void HandleReplicatedLightweightChange(const FFFLightweightFinishEntry& Entry, bool bRemoved);
	int32 ReconcileSavedLightweightIndices();
	void ApplyAllSavedLightweightFinishes();

	// Authority mutations & replication for full AFGBuildable actors
	void SetActorFinishPacked(AFGBuildable* Buildable, uint32 NewPacked);
	void RemoveActorFinish(AFGBuildable* Buildable);
	void RefreshActorVanillaPaintFlag(AFGBuildable* Buildable);
	uint32 GetActorPackedFinishes(const AFGBuildable* Buildable) const;
	bool ShouldNeutralizeActorVanillaPaint(const AFGBuildable* Buildable) const;
	void HandleReplicatedActorChange(const FFFActorFinishEntry& Entry, bool bRemoved);
	void SyncAllSavedActorFinishesOnServer();
	void ApplyAllReplicatedActorFinishesOnClient();

	// Steam Rebalance (v0.9.25 single-port <= 600 m3/min) migration warning
	void EvaluateSteamRebalanceMigrationOnServer();
	void ShowLocalSteamRebalanceWarning();
	void DismissLocalSteamRebalanceWarning();

private:
	UFUNCTION()
	void OnRep_SteamRebalanceWarning();

	static uint64 MakeKey(TSubclassOf<AFGBuildable> BuildableClass, int32 RuntimeIndex);
	void RebuildLookup();
	void RebuildLookupExcluding(const FFFLightweightFinishEntry* ExcludedEntry);

	void RebuildActorLookup();
	void RebuildActorLookupExcluding(const FFFActorFinishEntry* ExcludedEntry);
	AFGBuildable* FindLiveActorForEntry(const FFFActorFinishEntry& Entry) const;

	UPROPERTY(SaveGame, Replicated)
	FFFLightweightFinishArray LightweightEntries;

	// Replicated-only (NON-SaveGame) full-actor finishes mirrored from UFFMaterialFinishComponent
	UPROPERTY(Replicated)
	FFFActorFinishArray ActorEntries;

	// Save-persisted steam rebalance version (0 on pre-rebalance saves -> triggers one-time in-game notice if old steam buildings exist)
	UPROPERTY(SaveGame)
	int32 mSteamBalanceVersion = 0;

	// Replicated migration notice shown on clients when loading an older save with rebalanced steam buildings
	UPROPERTY(ReplicatedUsing = OnRep_SteamRebalanceWarning)
	FString mSteamRebalanceWarningText;

	bool bLocalSteamWarningShown = false;
	int32 mSteamWarningRetryCount = 0;
	FTimerHandle mSteamWarningRetryTimer;
	FTimerHandle mSteamWarningAutoHideTimer;
#if !UE_SERVER
	TSharedPtr<class SWidget> mSteamWarningOverlayWidget;
#endif

	// Transient fast lookup: MakeKey(Class, RuntimeIndex) -> index in LightweightEntries.Items
	TMap<uint64, int32> KeyToArrayIndex;

	// Transient fast lookups for full-actor finishes
	TMap<TWeakObjectPtr<const AFGBuildable>, int32> ActorPtrToArrayIndex;
	TMap<UClass*, TArray<int32>> ActorClassToEntryIndices;
};

// ============================================================================
// 7. Runtime Hooks, CDO Setup, Material Cache & Visual Applier
// ============================================================================

class FANTISFACTORY_API FFantisMaterialFinishRuntime
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	/** Configure all 48 SkinDesc / CustomizationRecipe CDOs, 4 subcategories, and 7 schematics. */
	static void ConfigureDescriptorsAndSchematics();

	/** Scan all AFGBuildable CDOs AFTER FantisVisualPatcher overrides and assign 15 bitmask SkinActorData classes. */
	static void AssignSkinActorDataBitmasksToAllBuildables();

	/** Lazily assign 4-channel bitmask SkinActorData to a single AFGBuildable class if not yet classified. */
	static bool EnsureSkinActorDataAssignedForClass(UClass* Cls);

	/** Returns true when all classifiable surfaces on this buildable class are monolithic arch surfaces (foundations/walls/metal roofs). */
	static bool IsMonolithicArchBuildableClass(UClass* Cls);

	/** Returns true when this buildable class is a spline pipeline supported by spline-safe MI_PipelineBase finishes. */
	static bool IsSplinePipeBuildableClass(UClass* Cls);

	/** Inject active spline-safe pipe finish MID into SetupAbstractInstances output (client-only, 0 extra shaders). */
	static void ApplyPipeFinishOverrideToInstances(const AFGBuildablePipeBase* Pipe, TArray<FInstanceData>& Instances);

	/** Classify a live AFGBuildable instance (union of CDO + live meshes), update its CDO if needed, and sync Actor->mFactorySkinClass. */
	static uint8 SyncSkinClassForLiveActor(AFGBuildable* Actor);

	/** Re-run CDO bitmask assignment and sync mFactorySkinClass onto all already-spawned AFGBuildable actors in the world. */
	static void SyncSkinClassesForWorld(UWorld* World);

	/** Grant starter Reset + core finish recipes once Customizer is unlocked, and reconcile purchased shop packs. */
	static void EnsureStarterFinishesGranted(UWorld* World);

	/** Reset transient client caches on world teardown. */
	static void ClearTransientCaches();

	/** Apply a 4-channel finish quad onto a full AFGBuildable (or temporary lightweight actor). */
	static void ApplyActorFinishes(
		AFGBuildable* Buildable,
		const FantisMaterialFinishCore::FFantisMaterialFinishQuad& Quad,
		bool bNeutralizePreviewPaint = false,
		bool bForceRefreshCustomData = false);

	/** Apply a 4-channel finish quad onto a lightweight buildable's AAbstractInstanceManager handles. */
	static void ApplyLightweightFinishes(
		AFGLightweightBuildableSubsystem* LWSub,
		TSubclassOf<AFGBuildable> BuildableClass,
		int32 RuntimeIndex,
		const FantisMaterialFinishCore::FFantisMaterialFinishQuad& Quad,
		bool bNeutralizePreviewPaint = false);

	/** Clear active hover preview state when an actor or lightweight instance receives authoritative updates or removal. */
	static void ClearHoverPreviewForActor(AFGBuildable* Target);
	static void ClearHoverPreviewForLightweight(UClass* BuildableClass, int32 RuntimeIndex);

	/** Read current active quad for an actor (component or lightweight subsystem). */
	static FantisMaterialFinishCore::FFantisMaterialFinishQuad GetCurrentQuadForActor(AFGBuildable* Buildable);

	/** Safe O(1) lightweight runtime index lookup that never calls TMap::FindChecked on non-lightweight buildables. */
	static int32 SafeGetLightweightRuntimeIndex(AFGLightweightBuildableSubsystem* LWSub, AFGBuildable* Buildable);

	/** Cross-HISM-safe exact replacement for AFGLightweightBuildableSubsystem::GetRuntimeDataIndexForBuildable. */
	static int32 ResolveLightweightRuntimeDataIndex(AFGLightweightBuildableSubsystem* LWSub, AFGBuildable* Buildable);

	/** Safe lightweight runtime data lookup using mBuildableClassToInstanceArray.Find() + IsValidIndex() (never asserts). */
	static FRuntimeBuildableInstanceData* SafeGetRuntimeData(
		AFGLightweightBuildableSubsystem* LWSub,
		TSubclassOf<AFGBuildable> BuildableClass,
		int32 RuntimeIndex);

	/** Returns true when customization data carries a non-stock vanilla swatch, custom color, or non-default paint finish. */
	static bool HasActiveVanillaPaintOrFinish(const AFGBuildable* Buildable, const FFactoryCustomizationData& CustData);

	/** Resolve exact lightweight runtime index in O(1) from a sampled FLightweightBuildableInstanceRef. */
	static int32 ResolveRuntimeIndexFromLightweightRef(const FLightweightBuildableInstanceRef& Ref);

	/** Resolve the owning AFGBuildablePipeline for a flow indicator (mOwningPipeline with GetOwner fallback). */
	static AFGBuildablePipeline* GetOwningPipelineForFlowIndicator(const AFGBuildablePipelineFlowIndicator* FlowInd);

private:
	static bool AssignSkinDataForMask(UClass* Cls, AFGBuildable* CDO, uint8 Mask);
	static TSubclassOf<UFGFactoryCustomizationDescriptor_Swatch> ResolveStockDefaultSwatchForBuildable(const AFGBuildable* Buildable);
	static void ResetVanillaColorAndFinishToStock(AFGBuildable* Target, AFGLightweightBuildableSubsystem* LWSub, int32 RuntimeIdx);
	static void DestroyLeftoverPreviewActor(UFGBuildGunStatePaint* PaintState);
	static void UpdateHoverPreviewFromTick(UFGBuildGunStatePaint* PaintState, AFGBuildable* Aimed);
	static void RestoreActiveHoverPreview();
	static void LogHoverRejectionOnce(UFGBuildGunStatePaint* PaintState, AFGBuildable* Aimed, uint8 Mask);
	static void OnLightweightAddedFromData(AFGLightweightBuildableSubsystem* LWSub, TSubclassOf<AFGBuildable> BuildableClass, int32 OutIndex);
	static void OnLightweightAddedFromRep(AFGLightweightBuildableSubsystem* LWSub, TSubclassOf<AFGBuildable> BuildableClass, int32 RuntimeIndex);
	static void OnLightweightFindOrSpawnTemp(AFGLightweightBuildableSubsystem* LWSub, TSubclassOf<AFGBuildable> BuildableClass, AFGBuildable* TempBuildable, int32 RuntimeIndex);
};
