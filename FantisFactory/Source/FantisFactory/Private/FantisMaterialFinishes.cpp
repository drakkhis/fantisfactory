#include "FantisMaterialFinishes.h"

#include "AbstractInstanceManager.h"
#include "Buildables/FGBuildable.h"
#include "Buildables/FGBuildablePipeBase.h"
#include "Buildables/FGBuildablePipeline.h"
#include "Buildables/FGBuildablePole.h"
#include "FGBuildablePipelineFlowIndicator.h"
#include "FGBuildablePolePipe.h"
#include "Components/MeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FGBuildGun.h"
#include "Equipment/FGBuildGunBuild.h"
#include "Equipment/FGBuildGunPaint.h"
#include "FGBuildableSubsystem.h"
#include "FGCharacterPlayer.h"
#include "FGColorInterface.h"
#include "FGLightweightBuildableSubsystem.h"
#include "FGRecipeManager.h"
#include "FGSchematicManager.h"
#include "FGUnlockSubsystem.h"
#include "FGColoredInstanceMeshProxy.h"
#include "FantisFactoryModule.h"
#include "FantisFactoryProgressionCore.h"
#include "Buildables/FFBuildableSteamBoiler.h"
#include "Buildables/FFBuildableSteamExpansion.h"
#include "Buildables/FFBuildableSteamTurbine.h"
#if !UE_SERVER
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "FGChatManager.h"
#include "GameFramework/GameStateBase.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"
#endif
#include "Hologram/FGBlueprintHologram.h"
#include "Hologram/FGBuildableHologram.h"
#include "InstanceData.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "Patching/NativeHookManager.h"
#include "Subsystem/SubsystemActorManager.h"
#include "TimerManager.h"
#include "Unlocks/FGUnlockRecipe.h"
#include "UObject/UObjectIterator.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/InheritableComponentHandler.h"

using namespace FantisMaterialFinishCore;

namespace
{
// ============================================================================
// Constants & Caches
// ============================================================================

static const TCHAR* kCustomizerMasterMatPath = TEXT("/FantisFactory/Materials/MM_FF_CustomizerPBR.MM_FF_CustomizerPBR");
static const TCHAR* kCCSkinCategoryPath = TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/CC_Skin.CC_Skin_C");
static const TCHAR* kBuildGunClassPath = TEXT("/Game/FactoryGame/Equipment/BuildGun/BP_BuildGun.BP_BuildGun_C");
static const TCHAR* kCouponDescPath = TEXT("/Game/FactoryGame/Resource/Parts/ResourceSinkCoupon/Desc_ResourceSinkCoupon.Desc_ResourceSinkCoupon_C");
static const TCHAR* kShopCustomizerCatPath = TEXT("/Game/FactoryGame/Schematics/ResourceSinkShopCategories/SC_RSS_Customizer.SC_RSS_Customizer_C");
static const TCHAR* kUnlockRecipeBPPath = TEXT("/Game/FactoryGame/Unlocks/BP_UnlockRecipe.BP_UnlockRecipe_C");
static const TCHAR* kStockDefaultSwatchPath = TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/Swatches/SwatchDesc_Slot0.SwatchDesc_Slot0_C");
static const TCHAR* kDefaultPaintFinishPath = TEXT("/Game/FactoryGame/Buildable/-Shared/Customization/PaintFinishes/PaintFinishDesc_Default.PaintFinishDesc_Default_C");

bool GHooksInstalled = false;
FDelegateHandle GServerExecutePaintHandle;
FDelegateHandle GServerExecutePaintAfterHandle;
FDelegateHandle GBuildableBeginPlayHandle;
FDelegateHandle GBuildableEndPlayHandle;
FDelegateHandle GLWAddFromDataHandle;
FDelegateHandle GLWAddFromBuildableHandle;
FDelegateHandle GLWAddFromRepHandle;
FDelegateHandle GLWRemoveByIdxHandle;
FDelegateHandle GLWInvalidateIdxHandle;
FDelegateHandle GLWCopyTempCustHandle;
FDelegateHandle GLWFindOrSpawnTempHandle;
FDelegateHandle GLWGetRuntimeIdxHandle;
FDelegateHandle GTickStateBeforeHandle;
FDelegateHandle GTickStateAfterHandle;
FDelegateHandle GEndStateAfterHandle;
FDelegateHandle GBuildGunBeginPlayHandle;
FDelegateHandle GOnActorSampledHandle;
FDelegateHandle GOnLWSampledHandle;
FDelegateHandle GBuildSetActiveRecipeHandle;
FDelegateHandle GBuildEndStateHandle;
FDelegateHandle GHologramConstructInstanceHandle;
#if !UE_SERVER
FDelegateHandle GBuildableBuildEffectFinishedHandle;
FDelegateHandle GBuildableLegacyBuildEffectFinishedHandle;
FDelegateHandle GBuildableOnRepCustDataHandle;
FDelegateHandle GSpawnPreviewActorHandle;
#endif

struct FPendingSampledConstruct
{
	TSubclassOf<AFGBuildable> ExpectedClass;
	uint32 PackedFinishes = 0;
};
TArray<FPendingSampledConstruct> GPendingSampledConstructStack;

TWeakObjectPtr<UClass> GCachedStockSlot0SwatchClass;
TWeakObjectPtr<UClass> GCachedDefaultPaintFinishClass;

#if !UE_SERVER
TWeakObjectPtr<UMaterialInterface> GCachedMasterPBRMat;
// Key: (Channel<<56) | (FinishId<<48) | (bFoundation<<40) | (bUsePrimaryPaint<<36) | (RampMode<<32)
TMap<uint64, TWeakObjectPtr<UMaterialInterface>> GCachedFinishMaterials;
// Key: (bIsMk2<<60) | (LookupChannel<<56) | (FinishId<<48)
TMap<uint64, TWeakObjectPtr<UMaterialInterface>> GCachedPipeFinishMaterials;
TSet<FString> GLoggedMissingPackTextures;
TSet<FString> GLoggedMissingPipePackTextures;
TWeakObjectPtr<AFGBuildable> GActiveHoverPreviewActor;
TWeakObjectPtr<UClass> GActiveHoverPreviewSkin;
FFantisMaterialFinishQuad GActiveHoverPreviewQuad{};
bool GActiveHoverPreviewHasQuad = false;
bool GActiveHoverPreviewNeutralizedPaint = false;
TWeakObjectPtr<UClass> GActiveHoverPreviewLWClass;
int32 GActiveHoverPreviewLWIndex = INDEX_NONE;
TWeakObjectPtr<UWorld> GActiveHoverPreviewWorld;
TSet<uint64> GLoggedHoverRejects;
TSet<TWeakObjectPtr<UClass>> GLoggedLWMismatchClasses;
TSet<TWeakObjectPtr<UClass>> GLoggedPipeMismatchClasses;

static TArray<float> MakeNeutralCustomDataArray(const TArray<float>& InData)
{
	TArray<float> Out = InData;
	if (Out.Num() < BUILDABLE_CUSTOM_DATA_NUM)
	{
		Out.SetNumZeroed(BUILDABLE_CUSTOM_DATA_NUM);
	}
	// Stock pair #6 ((0,0,0), (0,0,0), Metal=0, Rough=1) -> M_FF_MasterPBR evaluates paint_active = 0.0
	// while preserving HasPower [6], PatternID [7], MaterialID/PatternRot [8], and ExtraData [11..19].
	Out[0] = 0.0f;
	Out[1] = 0.0f;
	Out[2] = 0.0f;
	Out[3] = 0.0f;
	Out[4] = 0.0f;
	Out[5] = 0.0f;
	Out[9] = 0.0f;
	Out[10] = 1.0f;
	return Out;
}
#endif

// Maps runtime-created finish skin classes for fast lookup
TArray<TSubclassOf<UFFMaterialFinishSkinDesc>> GAllFinishSkinClasses;
TMap<TSubclassOf<UFFMaterialFinishSkinDesc>, TSubclassOf<UFGRecipe>> GSkinToRecipeClass;
TMap<TSubclassOf<AFGBuildable>, uint8> GBuildableChannelMasks;
TSet<TSubclassOf<AFGBuildable>> GMonolithicArchClasses;
TSet<TSubclassOf<AFGBuildable>> GSplinePipeClasses;

static UClass* LoadClassAndKeep(const TCHAR* Path)
{
	if (!Path || !*Path)
	{
		return nullptr;
	}
	UClass* Cls = LoadClass<UObject>(nullptr, Path);
	if (IsValid(Cls))
	{
		FFantisFactoryModule::KeepAssetAlive(Cls);
	}
	return Cls;
}

#if !UE_SERVER
static UTexture2D* LoadIconAndKeep(const FString& AssetPath)
{
	if (IsRunningDedicatedServer() || AssetPath.IsEmpty())
	{
		return nullptr;
	}
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, *AssetPath);
	if (IsValid(Tex))
	{
		FFantisFactoryModule::KeepAssetAlive(Tex);
	}
	return Tex;
}
#endif

static TSubclassOf<UFFSkinActorDataBase> GetBitmaskSkinDataClass(const uint8 Mask)
{
	switch (Mask & 0x0Fu)
	{
	case 1: return UFFSkinActorData_Mask01::StaticClass();
	case 2: return UFFSkinActorData_Mask02::StaticClass();
	case 3: return UFFSkinActorData_Mask03::StaticClass();
	case 4: return UFFSkinActorData_Mask04::StaticClass();
	case 5: return UFFSkinActorData_Mask05::StaticClass();
	case 6: return UFFSkinActorData_Mask06::StaticClass();
	case 7: return UFFSkinActorData_Mask07::StaticClass();
	case 8: return UFFSkinActorData_Mask08::StaticClass();
	case 9: return UFFSkinActorData_Mask09::StaticClass();
	case 10: return UFFSkinActorData_Mask10::StaticClass();
	case 11: return UFFSkinActorData_Mask11::StaticClass();
	case 12: return UFFSkinActorData_Mask12::StaticClass();
	case 13: return UFFSkinActorData_Mask13::StaticClass();
	case 14: return UFFSkinActorData_Mask14::StaticClass();
	case 15: return UFFSkinActorData_Mask15::StaticClass();
	default: return nullptr;
	}
}

static bool IsGeneratedFinishMID(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat))
	{
		return false;
	}
	return Mat->GetName().StartsWith(TEXT("MID_FF_Cust_"), ESearchCase::IgnoreCase);
}

static bool IsGeneratedPipeFinishMID(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat))
	{
		return false;
	}
	return Mat->GetName().StartsWith(TEXT("MID_FF_PipeFin_"), ESearchCase::IgnoreCase);
}

static bool IsSplinePipeMaterialInterface(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat) || IsGeneratedPipeFinishMID(Mat) || IsGeneratedFinishMID(Mat))
	{
		return false;
	}
	const FString NameStr = Mat->GetName();
	FTCHARToUTF8 Utf8(*NameStr);
	return IsSplinePipeMaterialName(std::string_view(Utf8.Get(), static_cast<size_t>(Utf8.Length())));
}

static UMaterialInterface* GetPipeBaseSplineMaterial(const AFGBuildablePipeBase* Pipe)
{
	if (!IsValid(Pipe))
	{
		return nullptr;
	}

	UMaterialInterface* Candidates[4] = { nullptr, nullptr, nullptr, nullptr };
	if (IsValid(Pipe->mSplineMeshMaterial) && !IsGeneratedPipeFinishMID(Pipe->mSplineMeshMaterial))
	{
		Candidates[0] = Pipe->mSplineMeshMaterial.Get();
	}
	if (UStaticMesh* PipeMesh = Pipe->GetSplineMesh(); IsValid(PipeMesh))
	{
		if (UMaterialInterface* MeshMat = PipeMesh->GetMaterial(0); IsValid(MeshMat) && !IsGeneratedPipeFinishMID(MeshMat))
		{
			Candidates[1] = MeshMat;
		}
	}
	if (const AFGBuildablePipeBase* PipeCDO = Cast<AFGBuildablePipeBase>(Pipe->GetClass()->GetDefaultObject(false)))
	{
		if (PipeCDO != Pipe)
		{
			if (IsValid(PipeCDO->mSplineMeshMaterial) && !IsGeneratedPipeFinishMID(PipeCDO->mSplineMeshMaterial))
			{
				Candidates[2] = PipeCDO->mSplineMeshMaterial.Get();
			}
			if (UStaticMesh* CdoMesh = PipeCDO->GetSplineMesh(); IsValid(CdoMesh))
			{
				if (UMaterialInterface* MeshMat = CdoMesh->GetMaterial(0); IsValid(MeshMat) && !IsGeneratedPipeFinishMID(MeshMat))
				{
					Candidates[3] = MeshMat;
				}
			}
		}
	}

	UMaterialInterface* FirstValid = nullptr;
	for (UMaterialInterface* Cand : Candidates)
	{
		if (!IsValid(Cand))
		{
			continue;
		}
		if (!FirstValid)
		{
			FirstValid = Cand;
		}
		if (IsSplinePipeMaterialInterface(Cand))
		{
			return Cand;
		}
	}
	return FirstValid;
}

static EFantisMaterialChannel ClassifyMaterialInterface(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat) || IsGeneratedFinishMID(Mat))
	{
		return EFantisMaterialChannel::None;
	}
	const FString NameStr = Mat->GetName();
	FTCHARToUTF8 Utf8(*NameStr);
	return ClassifyBaseMaterialName(std::string_view(Utf8.Get(), static_cast<size_t>(Utf8.Length())));
}

static bool IsFoundationMat(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat))
	{
		return false;
	}
	const FString NameStr = Mat->GetName();
	FTCHARToUTF8 Utf8(*NameStr);
	return IsFoundationMaterialName(std::string_view(Utf8.Get(), static_cast<size_t>(Utf8.Length())));
}

static bool IsMonolithicArchMat(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat))
	{
		return false;
	}
	const FString NameStr = Mat->GetName();
	FTCHARToUTF8 Utf8(*NameStr);
	return IsMonolithicArchMaterialName(std::string_view(Utf8.Get(), static_cast<size_t>(Utf8.Length())));
}

static uint8 DetectRampMode(const UMaterialInterface* Mat)
{
	if (!IsValid(Mat))
	{
		return 0;
	}
	const FString NameStr = Mat->GetName();
	FTCHARToUTF8 Utf8(*NameStr);
	if (!IsRampWallMaterialName(std::string_view(Utf8.Get(), static_cast<size_t>(Utf8.Length()))))
	{
		return 0;
	}
	if (NameStr.Contains(TEXT("Ramp1m"))) return 1;
	if (NameStr.Contains(TEXT("Ramp2m"))) return 2;
	if (NameStr.Contains(TEXT("Ramp4m"))) return 4;
	if (NameStr.Contains(TEXT("Ramp8m"))) return 8;
	return 0;
}

static UMaterialInterface* ResolveOriginalSlotMaterial(
	const AFGBuildable* Buildable,
	const UMeshComponent* MeshComp,
	const int32 SlotIdx)
{
	if (!IsValid(MeshComp) || SlotIdx < 0)
	{
		return nullptr;
	}

	const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(MeshComp);
	const UStaticMesh* SM = SMC ? SMC->GetStaticMesh() : nullptr;

	// 1. Check CDO lightweight instance data override for this StaticMesh (covers Foundations, Walls, ShopTierSkins)
	if (IsValid(Buildable) && IsValid(SM))
	{
		if (const AFGBuildable* CDO = Cast<AFGBuildable>(Buildable->GetClass()->GetDefaultObject(false)))
		{
			if (const UAbstractInstanceDataObject* DataObj = CDO->GetLightweightInstanceData())
			{
				const TArray<FInstanceData> Instances = DataObj->GetInstanceData();
				for (const FInstanceData& Entry : Instances)
				{
					if (Entry.StaticMesh == SM && Entry.OverridenMaterials.IsValidIndex(SlotIdx) && IsValid(Entry.OverridenMaterials[SlotIdx]))
					{
						return Entry.OverridenMaterials[SlotIdx].Get();
					}
				}
			}

			// 2. Check CDO SCS / subobject component template with same FName
			const FName CompName = MeshComp->GetFName();
			if (const UBlueprintGeneratedClass* BPGC = Cast<UBlueprintGeneratedClass>(Buildable->GetClass()))
			{
				if (BPGC->SimpleConstructionScript)
				{
					for (USCS_Node* Node : BPGC->SimpleConstructionScript->GetAllNodes())
					{
						if (IsValid(Node) && Node->GetVariableName() == CompName)
						{
							if (const UStaticMeshComponent* TmplSMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
							{
								if (UMaterialInterface* TmplMat = TmplSMC->GetMaterial(SlotIdx); IsValid(TmplMat) && !IsGeneratedFinishMID(TmplMat))
								{
									return TmplMat;
								}
							}
						}
					}
				}
			}
		}
	}

	// 3. Fall back to StaticMesh's default slot material (authoritative for all SM_FF_* meshes)
	if (IsValid(SM))
	{
		const TArray<FStaticMaterial>& StaticMats = SM->GetStaticMaterials();
		if (StaticMats.IsValidIndex(SlotIdx) && IsValid(StaticMats[SlotIdx].MaterialInterface))
		{
			return StaticMats[SlotIdx].MaterialInterface.Get();
		}
	}

	return nullptr;
}

#if !UE_SERVER
static UMaterialInterface* ResolveFinishMaterialOnClient(
	const EFantisMaterialChannel Channel,
	const uint8 FinishId,
	const UMaterialInterface* OriginalSlotMat)
{
	if (IsRunningDedicatedServer() || FinishId == 0)
	{
		return nullptr;
	}

	const FFantisFinishMetadata* Meta = FindFinishMetadata(Channel, FinishId);
	if (!Meta)
	{
		return nullptr;
	}

	const bool bFoundation = IsFoundationMat(OriginalSlotMat);
	const bool bMonolithicSlot = IsMonolithicArchMat(OriginalSlotMat);
	const bool bUsePrimaryPaintChannel =
		(Channel == EFantisMaterialChannel::Wood
			|| Channel == EFantisMaterialChannel::Stone
			|| bMonolithicSlot);
	const uint8 RampMode = DetectRampMode(OriginalSlotMat);
	const bool bNeedsVariantMID =
		!Meta->bIsExistingMaterial
		|| bFoundation
		|| (RampMode != 0)
		|| (bMonolithicSlot && (Channel == EFantisMaterialChannel::PrimaryMetal || Channel == EFantisMaterialChannel::AccentMetal));

	// Fast path: 16 existing cooked M_FF_* materials on standard non-foundation/non-ramp meshes -> 0 extra MIDs!
	if (!bNeedsVariantMID && Meta->bIsExistingMaterial && Meta->ExistingMaterialPath && *Meta->ExistingMaterialPath)
	{
		const uint64 CacheKey = (static_cast<uint64>(Channel) << 56) | (static_cast<uint64>(FinishId) << 48);
		if (const TWeakObjectPtr<UMaterialInterface>* Found = GCachedFinishMaterials.Find(CacheKey); Found && Found->IsValid())
		{
			return Found->Get();
		}
		UMaterialInterface* ExistingMat = LoadObject<UMaterialInterface>(nullptr, UTF8_TO_TCHAR(Meta->ExistingMaterialPath));
		if (IsValid(ExistingMat))
		{
			FFantisFactoryModule::KeepAssetAlive(ExistingMat);
			GCachedFinishMaterials.Add(CacheKey, ExistingMat);
		}
		return ExistingMat;
	}

	const uint64 CacheKey =
		(static_cast<uint64>(Channel) << 56)
		| (static_cast<uint64>(FinishId) << 48)
		| (static_cast<uint64>(bFoundation ? 1u : 0u) << 40)
		| (static_cast<uint64>(bUsePrimaryPaintChannel ? 1u : 0u) << 36)
		| (static_cast<uint64>(RampMode) << 32);

	if (const TWeakObjectPtr<UMaterialInterface>* Found = GCachedFinishMaterials.Find(CacheKey); Found && Found->IsValid())
	{
		return Found->Get();
	}

	// Ensure master parameterized PBR material is loaded (shared 5-ShaderMapHash opaque graph)
	UMaterialInterface* MasterMat = GCachedMasterPBRMat.Get();
	if (!IsValid(MasterMat))
	{
		MasterMat = LoadObject<UMaterialInterface>(nullptr, kCustomizerMasterMatPath);
		if (IsValid(MasterMat))
		{
			FFantisFactoryModule::KeepAssetAlive(MasterMat);
			GCachedMasterPBRMat = MasterMat;
		}
	}
	if (!IsValid(MasterMat))
	{
		UE_LOG(LogFantisFactory, Warning, TEXT("FantisMaterialFinishes: Master material '%s' not found."), kCustomizerMasterMatPath);
		return nullptr;
	}

	// Resolve source textures: either from existing M_FF_* (when making a foundation/ramp variant) or from FantisFactoryIcons pack
	UTexture2D* BaseColorTex = nullptr;
	UTexture2D* NormalTex = nullptr;
	UTexture2D* ORMTex = nullptr;

	if (Meta->bIsExistingMaterial)
	{
		UMaterialInterface* SrcMat = LoadObject<UMaterialInterface>(nullptr, UTF8_TO_TCHAR(Meta->ExistingMaterialPath));
		if (IsValid(SrcMat))
		{
			// If existing material is parameterized (or has textures under /FantisFactory/Materials/Textures/<Name>/)
			UTexture* OutTex = nullptr;
			if (SrcMat->GetTextureParameterValue(FName("BaseColorTex"), OutTex)) BaseColorTex = Cast<UTexture2D>(OutTex);
			if (SrcMat->GetTextureParameterValue(FName("NormalTex"), OutTex)) NormalTex = Cast<UTexture2D>(OutTex);
			if (SrcMat->GetTextureParameterValue(FName("ORMTex"), OutTex)) ORMTex = Cast<UTexture2D>(OutTex);

			if (!BaseColorTex || !NormalTex || !ORMTex)
			{
				const FString BareName = SrcMat->GetName(); // e.g. M_FF_WarmOak
				FString SubDir = BareName;
				SubDir.RemoveFromStart(TEXT("M_FF_"));
				const FString BasePath = FString::Printf(TEXT("/FantisFactory/Materials/Textures/%s/T_%s"), *SubDir, *BareName);
				if (!BaseColorTex) BaseColorTex = LoadObject<UTexture2D>(nullptr, *(BasePath + TEXT("_BaseColor.T_") + BareName + TEXT("_BaseColor")));
				if (!NormalTex) NormalTex = LoadObject<UTexture2D>(nullptr, *(BasePath + TEXT("_NormalDX.T_") + BareName + TEXT("_NormalDX")));
				if (!ORMTex) ORMTex = LoadObject<UTexture2D>(nullptr, *(BasePath + TEXT("_ORM.T_") + BareName + TEXT("_ORM")));
			}
			// If still missing texture lookup, safely fall back to the existing material directly
			if (!BaseColorTex || !NormalTex || !ORMTex)
			{
				FFantisFactoryModule::KeepAssetAlive(SrcMat);
				GCachedFinishMaterials.Add(CacheKey, SrcMat);
				return SrcMat;
			}
		}
	}
	else
	{
		const FString Slug(UTF8_TO_TCHAR(Meta->Slug));
		const FString Folder = FString::Printf(TEXT("/FantisFactoryIcons/Materials/Textures/%s"), *Slug);
		const FString Stem = FString::Printf(TEXT("T_FF_Cust_%s"), *Slug);
		BaseColorTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_BaseColor.%s_BaseColor"), *Folder, *Stem, *Stem));
		NormalTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_NormalDX.%s_NormalDX"), *Folder, *Stem, *Stem));
		ORMTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_ORM.%s_ORM"), *Folder, *Stem, *Stem));
		if (!IsValid(BaseColorTex) || !IsValid(NormalTex) || !IsValid(ORMTex))
		{
			if (!GLoggedMissingPackTextures.Contains(Slug))
			{
				GLoggedMissingPackTextures.Add(Slug);
				UE_LOG(LogFantisFactory, Warning,
					TEXT("FantisMaterialFinishes: Missing companion textures for '%s' in FantisFactoryIcons (%s). Ensure FantisFactoryIcons is up to date."),
					*Slug, *Folder);
			}
			return nullptr;
		}
		FFantisFactoryModule::KeepAssetAlive(BaseColorTex);
		FFantisFactoryModule::KeepAssetAlive(NormalTex);
		FFantisFactoryModule::KeepAssetAlive(ORMTex);
	}

	const FName MidName(*FString::Printf(TEXT("MID_FF_Cust_%s_C%u_F%u_P%u_R%u"),
		UTF8_TO_TCHAR(Meta->Slug),
		static_cast<uint32>(Channel),
		bFoundation ? 1u : 0u,
		bUsePrimaryPaintChannel ? 1u : 0u,
		static_cast<uint32>(RampMode)));

	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(MasterMat, GetTransientPackage(), MidName);
	if (!IsValid(MID))
	{
		return nullptr;
	}

	MID->SetTextureParameterValue(FName("BaseColorTex"), BaseColorTex);
	MID->SetTextureParameterValue(FName("NormalTex"), NormalTex);
	MID->SetTextureParameterValue(FName("ORMTex"), ORMTex);

	const float PaintCh = bUsePrimaryPaintChannel ? 1.0f : 2.0f;
	MID->SetScalarParameterValue(FName("PaintChannel"), PaintCh);
	MID->SetScalarParameterValue(FName("PaintTintStrength"), Meta->PaintTintStrength);
	MID->SetScalarParameterValue(FName("PaintNeutralLuma"), Meta->PaintNeutralLuma);
	MID->SetScalarParameterValue(FName("PaintFinishInfluence"), Meta->PaintFinishInfluence);
	MID->SetScalarParameterValue(FName("RoughnessMin"), Meta->RoughnessMin);
	MID->SetScalarParameterValue(FName("RoughnessMax"), Meta->RoughnessMax);
	MID->SetScalarParameterValue(FName("MacroColorStrength"), Meta->MacroColorStrength);
	MID->SetScalarParameterValue(FName("EnablePatterns"), bFoundation ? 1.0f : 0.0f);

	// Copy UV transform parameters from source material (preserves ramp wall UV shear & any custom arch UV scale)
	if (IsValid(OriginalSlotMat))
	{
		for (const FName ParamName : { FName("UV_UU"), FName("UV_UV"), FName("UV_VU"), FName("UV_VV") })
		{
			float Val = 0.0f;
			if (OriginalSlotMat->GetScalarParameterValue(ParamName, Val))
			{
				MID->SetScalarParameterValue(ParamName, Val);
			}
		}
	}

	FFantisFactoryModule::KeepAssetAlive(MID);
	GCachedFinishMaterials.Add(CacheKey, MID);
	return MID;
}

static UMaterialInterface* ResolvePipeFinishMaterialOnClient(
	const EFantisMaterialChannel Channel,
	const uint8 FinishId,
	UMaterialInterface* BasePipeMat)
{
	if (IsRunningDedicatedServer() || FinishId == 0 || !IsValid(BasePipeMat))
	{
		return nullptr;
	}

	const FFantisFinishMetadata* Meta = FindFinishMetadata(Channel, FinishId);
	if (!Meta)
	{
		return nullptr;
	}

	const EFantisMaterialChannel LookupCh =
		(Channel == EFantisMaterialChannel::AccentMetal)
			? EFantisMaterialChannel::PrimaryMetal
			: Channel;
	const bool bIsMk2 = BasePipeMat->GetName().Contains(TEXT("MithrilPipe"), ESearchCase::IgnoreCase);
	const uint64 CacheKey =
		(static_cast<uint64>(bIsMk2 ? 1u : 0u) << 60)
		| (static_cast<uint64>(LookupCh) << 56)
		| (static_cast<uint64>(FinishId) << 48);

	if (const TWeakObjectPtr<UMaterialInterface>* Found = GCachedPipeFinishMaterials.Find(CacheKey); Found && Found->IsValid())
	{
		return Found->Get();
	}

	const FString Slug(UTF8_TO_TCHAR(Meta->Slug));
	const FString Folder = FString::Printf(TEXT("/FantisFactoryIcons/Materials/PipeFinishes/%s"), *Slug);
	const FString Stem = FString::Printf(TEXT("T_FF_PipeFin_%s"), *Slug);
	UTexture2D* BCTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_BC.%s_BC"), *Folder, *Stem, *Stem));
	UTexture2D* NTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_N.%s_N"), *Folder, *Stem, *Stem));
	UTexture2D* MREOTex = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s/%s_MREO.%s_MREO"), *Folder, *Stem, *Stem));

	if (!IsValid(BCTex) || !IsValid(NTex) || !IsValid(MREOTex))
	{
		if (!GLoggedMissingPipePackTextures.Contains(Slug))
		{
			GLoggedMissingPipePackTextures.Add(Slug);
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FantisMaterialFinishes: Missing pipe finish textures for '%s' in FantisFactoryIcons (%s). Ensure FantisFactoryIcons is up to date."),
				*Slug, *Folder);
		}
		return nullptr;
	}

	FFantisFactoryModule::KeepAssetAlive(BCTex);
	FFantisFactoryModule::KeepAssetAlive(NTex);
	FFantisFactoryModule::KeepAssetAlive(MREOTex);

	const FName MidName(*FString::Printf(TEXT("MID_FF_PipeFin_%s_Mk%d"), *Slug, bIsMk2 ? 2 : 1));
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BasePipeMat, GetTransientPackage(), MidName);
	if (!IsValid(MID))
	{
		return nullptr;
	}

	MID->SetTextureParameterValue(FName("Albedo"), BCTex);
	MID->SetTextureParameterValue(FName("Normal"), NTex);
	// Vanilla MMU_Pipeline intentionally spells the MREO parameter "Roghness" (without 'u').
	MID->SetTextureParameterValue(FName("Roghness"), MREOTex);
	MID->SetScalarParameterValue(FName("MeshLength"), 10000.0f);
	MID->SetScalarParameterValue(FName("TextureTiling"), 10000.0f);
	MID->SetScalarParameterValue(FName("MaskOffset"), 0.0f);
	// Bypass MMU_Pipeline's SecondaryBias (0.5) paint-mask gate so Albedo.A >= 0 always uses raw Albedo.RGB,
	// raw MREO.R Metallic, and unclamped MREO.G Roughness across both Barrel (Slot 0) and Banding (Slot 1).
	MID->SetScalarParameterValue(FName("SecondaryBias"), kSplinePipeRawPbrSecondaryBias);

	FFantisFactoryModule::KeepAssetAlive(MID);
	GCachedPipeFinishMaterials.Add(CacheKey, MID);
	return MID;
}

static UMaterialInterface* ResolveStockRawPipeMaterialOnClient(UMaterialInterface* BasePipeMat)
{
	if (IsRunningDedicatedServer() || !IsValid(BasePipeMat))
	{
		return BasePipeMat;
	}

	const bool bIsMk2 = BasePipeMat->GetName().Contains(TEXT("MithrilPipe"), ESearchCase::IgnoreCase);
	// Disjoint from finish entries (which always have FinishId != 0).
	const uint64 CacheKey = (static_cast<uint64>(bIsMk2 ? 1u : 0u) << 60);
	if (const TWeakObjectPtr<UMaterialInterface>* Found = GCachedPipeFinishMaterials.Find(CacheKey); Found && Found->IsValid())
	{
		return Found->Get();
	}

	const FName MidName(bIsMk2 ? TEXT("MID_FF_PipeFin_StockRaw_Mk2") : TEXT("MID_FF_PipeFin_StockRaw_Mk1"));
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BasePipeMat, GetTransientPackage(), MidName);
	if (!IsValid(MID))
	{
		return BasePipeMat;
	}

	MID->SetScalarParameterValue(FName("SecondaryBias"), kSplinePipeRawPbrSecondaryBias);
	FFantisFactoryModule::KeepAssetAlive(MID);
	GCachedPipeFinishMaterials.Add(CacheKey, MID);
	return MID;
}

static bool BuildPipeSlotMaterials(
	const AFGBuildablePipeBase* Pipe,
	const FFantisMaterialFinishQuad& Quad,
	TArray<TObjectPtr<UMaterialInterface>>& OutMats)
{
	OutMats.Reset();
	if (!IsValid(Pipe))
	{
		return false;
	}
	UMaterialInterface* BasePipeMat = GetPipeBaseSplineMaterial(Pipe);
	if (!IsValid(BasePipeMat))
	{
		return false;
	}

	UMaterialInterface* StockSlotMat = Quad.IsDefault()
		? BasePipeMat
		: ResolveStockRawPipeMaterialOnClient(BasePipeMat);

	UMaterialInterface* BarrelMat = StockSlotMat;
	EFantisMaterialChannel BarrelCh = EFantisMaterialChannel::None;
	const uint8 BarrelId = ResolveActiveSplinePipeBarrelFinish(Quad, BarrelCh);
	if (BarrelId != 0)
	{
		if (UMaterialInterface* PipeMID = ResolvePipeFinishMaterialOnClient(BarrelCh, BarrelId, BasePipeMat))
		{
			BarrelMat = PipeMID;
		}
	}

	UMaterialInterface* BandingMat = StockSlotMat;
	const uint8 BandingId = ResolveActiveSplinePipeBandingFinish(Quad);
	if (BandingId != 0)
	{
		if (UMaterialInterface* BandMID = ResolvePipeFinishMaterialOnClient(EFantisMaterialChannel::AccentMetal, BandingId, BasePipeMat))
		{
			BandingMat = BandMID;
		}
	}

	UStaticMesh* PipeMesh = Pipe->GetSplineMesh();
	if (!IsValid(PipeMesh))
	{
		if (const AFGBuildablePipeBase* PipeCDO = Cast<AFGBuildablePipeBase>(Pipe->GetClass()->GetDefaultObject(false)))
		{
			PipeMesh = PipeCDO->GetSplineMesh();
		}
	}

	if (IsValid(PipeMesh) && PipeMesh->GetStaticMaterials().Num() >= 2)
	{
		OutMats.Add(BarrelMat);
		OutMats.Add(BandingMat);
	}
	else
	{
		OutMats.Add((BarrelMat != StockSlotMat) ? BarrelMat : BandingMat);
	}
	return true;
}
#endif // !UE_SERVER

static void ScheduleFlowIndicatorFinishSync(AFGBuildablePipeline* Pipeline)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Pipeline))
	{
		return;
	}
	UWorld* World = Pipeline->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	TWeakObjectPtr<AFGBuildablePipeline> WeakPipe(Pipeline);
	FTimerHandle TmpHandle;
	World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateLambda([WeakPipe]()
	{
		AFGBuildablePipeline* LivePipe = WeakPipe.Get();
		if (!IsValid(LivePipe))
		{
			return;
		}
		if (AFGBuildablePipelineFlowIndicator* FlowInd = LivePipe->GetFlowIndicator(); IsValid(FlowInd))
		{
			const FFantisMaterialFinishQuad LiveQuad = FFantisMaterialFinishRuntime::GetCurrentQuadForActor(LivePipe);
			FFantisMaterialFinishRuntime::ApplyActorFinishes(FlowInd, LiveQuad);
		}
	}));
#else
	(void)Pipeline;
#endif
}

static bool IsVfxSocketMesh(const UStaticMesh* SM)
{
	return IsValid(SM) && SM->GetName().EndsWith(TEXT("_VfxSockets"), ESearchCase::IgnoreCase);
}

static uint8 DetectChannelsForBuildableClass(UClass* BuildClass)
{
	if (!IsValid(BuildClass))
	{
		return ChannelMask_None;
	}
	if (const uint8* Cached = GBuildableChannelMasks.Find(BuildClass); Cached && *Cached != ChannelMask_None)
	{
		return *Cached;
	}
	const AFGBuildable* CDO = Cast<AFGBuildable>(BuildClass->GetDefaultObject(false));
	if (!IsValid(CDO))
	{
		return ChannelMask_None;
	}

	// Spline pipelines (Mk.1 Copper Pipe / Mk.2 Mithril Pipe) use MI_PipelineBase spline deformation
	if (const AFGBuildablePipeBase* PipeCDO = Cast<AFGBuildablePipeBase>(CDO))
	{
		if (IsSplinePipeMaterialInterface(GetPipeBaseSplineMaterial(PipeCDO)))
		{
			GSplinePipeClasses.Add(BuildClass);
			GBuildableChannelMasks.Add(BuildClass, ChannelMask_SplinePipe);
			return ChannelMask_SplinePipe;
		}
	}

	uint8 Mask = ChannelMask_None;
	bool bSawMonolithic = false;
	bool bSawNonMonolithic = false;
	auto ScanMaterial = [&Mask, &bSawMonolithic, &bSawNonMonolithic](const UMaterialInterface* Mat)
	{
		const EFantisMaterialChannel Ch = ClassifyMaterialInterface(Mat);
		if (Ch != EFantisMaterialChannel::None)
		{
			Mask |= ChannelToBit(Ch);
			if (IsMonolithicArchMat(Mat))
			{
				bSawMonolithic = true;
			}
			else
			{
				bSawNonMonolithic = true;
			}
		}
	};
	auto ScanMesh = [&ScanMaterial](const UStaticMesh* SM)
	{
		if (!IsValid(SM) || IsVfxSocketMesh(SM)) return;
		for (const FStaticMaterial& Slot : SM->GetStaticMaterials())
		{
			ScanMaterial(Slot.MaterialInterface.Get());
		}
	};
	auto ScanSMC = [&ScanMesh, &ScanMaterial](const UStaticMeshComponent* SMC)
	{
		if (!IsValid(SMC)) return;
		if (SMC->bHiddenInGame && !SMC->IsA<UFGColoredInstanceMeshProxy>()) return;
		const UStaticMesh* SM = SMC->GetStaticMesh();
		if (IsVfxSocketMesh(SM)) return;
		ScanMesh(SM);
		const int32 NumMats = SMC->GetNumMaterials();
		for (int32 i = 0; i < NumMats; ++i)
		{
			ScanMaterial(SMC->GetMaterial(i));
		}
	};

	auto ScanInstanceEntry = [&ScanMaterial](const FInstanceData& Entry)
	{
		if (!IsValid(Entry.StaticMesh) || IsVfxSocketMesh(Entry.StaticMesh))
		{
			return;
		}
		const TArray<FStaticMaterial>& StaticMats = Entry.StaticMesh->GetStaticMaterials();
		const int32 NumSlots = FMath::Max(StaticMats.Num(), Entry.OverridenMaterials.Num());
		for (int32 i = 0; i < NumSlots; ++i)
		{
			const UMaterialInterface* Effective =
				(Entry.OverridenMaterials.IsValidIndex(i) && IsValid(Entry.OverridenMaterials[i]))
					? Entry.OverridenMaterials[i].Get()
					: (StaticMats.IsValidIndex(i) ? StaticMats[i].MaterialInterface.Get() : nullptr);
			ScanMaterial(Effective);
		}
	};

	// 1. Lightweight instance data
	if (const UAbstractInstanceDataObject* DataObj = CDO->GetLightweightInstanceData())
	{
		for (const FInstanceData& Entry : DataObj->GetInstanceData())
		{
			ScanInstanceEntry(Entry);
		}
	}

	// 1b. Variable-height poles (Conveyor Poles, Pipeline Supports) store meshes in mPoleVariations + mSupportMeshInstanceData
	if (const AFGBuildablePole* PoleCDO = Cast<AFGBuildablePole>(CDO))
	{
		for (const FPoleVariation& Var : PoleCDO->GetPoleVariations())
		{
			ScanMesh(Var.StaticMesh.Get());
		}
		if (const AFGBuildablePolePipe* PipePoleCDO = Cast<AFGBuildablePolePipe>(PoleCDO))
		{
			ScanInstanceEntry(PipePoleCDO->mSupportMeshInstanceData);
		}
	}

	// 2. CDO subobjects
	TArray<UObject*> Subobjects;
	GetObjectsWithOuter(CDO, Subobjects, true);
	for (UObject* Sub : Subobjects)
	{
		if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Sub))
		{
			ScanSMC(SMC);
		}
	}

	// 3. Full Blueprint hierarchy SCS (both actual overridden templates and base templates) & ICH templates
	UBlueprintGeneratedClass* MostDerivedBPGC = Cast<UBlueprintGeneratedClass>(BuildClass);
	UBlueprintGeneratedClass::ForEachGeneratedClassInHierarchy(
		BuildClass,
		[MostDerivedBPGC, &ScanSMC](const UBlueprintGeneratedClass* HierarchyBPGC) -> bool
		{
			if (!IsValid(HierarchyBPGC))
			{
				return true;
			}
			if (HierarchyBPGC->SimpleConstructionScript)
			{
				for (USCS_Node* Node : HierarchyBPGC->SimpleConstructionScript->GetAllNodes())
				{
					if (!IsValid(Node))
					{
						continue;
					}
					if (IsValid(MostDerivedBPGC))
					{
						if (const UStaticMeshComponent* ActualSMC = Cast<UStaticMeshComponent>(Node->GetActualComponentTemplate(MostDerivedBPGC)))
						{
							ScanSMC(ActualSMC);
						}
					}
					if (const UStaticMeshComponent* BaseSMC = Cast<UStaticMeshComponent>(Node->ComponentTemplate))
					{
						ScanSMC(BaseSMC);
					}
				}
			}
			if (UInheritableComponentHandler* ICH = const_cast<UBlueprintGeneratedClass*>(HierarchyBPGC)->GetInheritableComponentHandler(false))
			{
				for (auto It = ICH->CreateRecordIterator(); It; ++It)
				{
					if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(It->ComponentTemplate))
					{
						ScanSMC(SMC);
					}
				}
			}
			return true;
		});

	if (bSawMonolithic && !bSawNonMonolithic && Mask != ChannelMask_None)
	{
		GMonolithicArchClasses.Add(BuildClass);
		Mask |= ChannelMask_MonolithicArch;
	}

	if (Mask != ChannelMask_None)
	{
		GBuildableChannelMasks.Add(BuildClass, Mask);
	}
	return Mask;
}

static uint8 DetectChannelsFromLiveActor(const AFGBuildable* Actor)
{
	if (!IsValid(Actor))
	{
		return ChannelMask_None;
	}

	if (const AFGBuildablePipeBase* Pipe = Cast<AFGBuildablePipeBase>(Actor))
	{
		if (IsSplinePipeMaterialInterface(GetPipeBaseSplineMaterial(Pipe)))
		{
			if (UClass* PipeCls = Pipe->GetClass(); IsValid(PipeCls))
			{
				GSplinePipeClasses.Add(PipeCls);
				GBuildableChannelMasks.Add(PipeCls, ChannelMask_SplinePipe);
			}
			return ChannelMask_SplinePipe;
		}
	}

	uint8 Mask = ChannelMask_None;
	bool bSawMonolithic = false;
	bool bSawNonMonolithic = false;
	auto ScanMaterial = [&Mask, &bSawMonolithic, &bSawNonMonolithic](const UMaterialInterface* Mat)
	{
		const EFantisMaterialChannel Ch = ClassifyMaterialInterface(Mat);
		if (Ch != EFantisMaterialChannel::None)
		{
			Mask |= ChannelToBit(Ch);
			if (IsMonolithicArchMat(Mat))
			{
				bSawMonolithic = true;
			}
			else
			{
				bSawNonMonolithic = true;
			}
		}
	};

	auto ScanMesh = [&ScanMaterial](const UStaticMesh* SM)
	{
		if (!IsValid(SM) || IsVfxSocketMesh(SM)) return;
		for (const FStaticMaterial& Slot : SM->GetStaticMaterials())
		{
			ScanMaterial(Slot.MaterialInterface.Get());
		}
	};
	auto ScanInstanceEntry = [&ScanMaterial](const FInstanceData& Entry)
	{
		if (!IsValid(Entry.StaticMesh) || IsVfxSocketMesh(Entry.StaticMesh))
		{
			return;
		}
		const TArray<FStaticMaterial>& StaticMats = Entry.StaticMesh->GetStaticMaterials();
		const int32 NumSlots = FMath::Max(StaticMats.Num(), Entry.OverridenMaterials.Num());
		for (int32 i = 0; i < NumSlots; ++i)
		{
			const UMaterialInterface* Effective =
				(Entry.OverridenMaterials.IsValidIndex(i) && IsValid(Entry.OverridenMaterials[i]))
					? Entry.OverridenMaterials[i].Get()
					: (StaticMats.IsValidIndex(i) ? StaticMats[i].MaterialInterface.Get() : nullptr);
			ScanMaterial(Effective);
		}
	};

	if (const UAbstractInstanceDataObject* DataObj = Actor->GetLightweightInstanceData())
	{
		for (const FInstanceData& Entry : DataObj->GetInstanceData())
		{
			ScanInstanceEntry(Entry);
		}
	}

	if (const AFGBuildablePole* Pole = Cast<AFGBuildablePole>(Actor))
	{
		for (const FPoleVariation& Var : Pole->GetPoleVariations())
		{
			ScanMesh(Var.StaticMesh.Get());
		}
		if (const AFGBuildablePolePipe* PipePole = Cast<AFGBuildablePolePipe>(Pole))
		{
			ScanInstanceEntry(PipePole->mSupportMeshInstanceData);
		}
	}

	if (Actor->DoesContainLightweightInstances_Native())
	{
		const TArray<FInstanceData> ActorInstances = Actor->GetActorLightweightInstanceData_Implementation();
		for (const FInstanceData& Entry : ActorInstances)
		{
			ScanInstanceEntry(Entry);
		}
	}

	TInlineComponentArray<UMeshComponent*> MeshComps(const_cast<AFGBuildable*>(Actor));
	Actor->GetComponents<UMeshComponent>(MeshComps);
	for (const UMeshComponent* Comp : MeshComps)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		if (!Comp->IsA<UFGColoredInstanceMeshProxy>() && (Comp->bHiddenInGame || !Comp->IsVisible()))
		{
			continue;
		}
		if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Comp))
		{
			const UStaticMesh* SM = SMC->GetStaticMesh();
			if (IsVfxSocketMesh(SM))
			{
				continue;
			}
			if (IsValid(SM))
			{
				for (const FStaticMaterial& Slot : SM->GetStaticMaterials())
				{
					ScanMaterial(Slot.MaterialInterface.Get());
				}
			}
		}
		const int32 NumMats = Comp->GetNumMaterials();
		for (int32 SlotIdx = 0; SlotIdx < NumMats; ++SlotIdx)
		{
			if (const UMaterialInterface* OrigMat = ResolveOriginalSlotMaterial(Actor, Comp, SlotIdx))
			{
				ScanMaterial(OrigMat);
			}
			ScanMaterial(Comp->GetMaterial(SlotIdx));
		}
	}

	if (bSawMonolithic && !bSawNonMonolithic && Mask != ChannelMask_None)
	{
		if (UClass* ActorCls = Actor->GetClass(); IsValid(ActorCls))
		{
			GMonolithicArchClasses.Add(ActorCls);
		}
		Mask |= ChannelMask_MonolithicArch;
	}

	return Mask;
}

static UFFMaterialFinishComponent* FindFinishComponent(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return nullptr;
	}
	if (UFFMaterialFinishComponent* Comp = Buildable->FindComponentByClass<UFFMaterialFinishComponent>())
	{
		return Comp;
	}
	return FindObjectFast<UFFMaterialFinishComponent>(Buildable, TEXT("FF_MaterialFinishComp"));
}

static void EnsureFinishComponentAttached(AFGBuildable* OwnerBuildable, UFFMaterialFinishComponent* Comp)
{
	if (!IsValid(OwnerBuildable) || !IsValid(Comp))
	{
		return;
	}
	// Restore Owner->OwnedComponents membership first: loaded EComponentCreationMethod::Instance
	// components skip OwnerPrivate->AddOwnedComponent(this) in UActorComponent::PostInitProperties().
	if (Comp->GetOwner() == OwnerBuildable && !OwnerBuildable->OwnsComponent(Comp))
	{
		OwnerBuildable->AddOwnedComponent(Comp);
	}
	if (!OwnerBuildable->GetInstanceComponents().Contains(Comp))
	{
		OwnerBuildable->AddInstanceComponent(Comp);
	}
	// SetIsReplicated(true) is a no-op if bReplicates is already true from CDO/load;
	// always call UpdateReplicatedComponent so Owner->ReplicatedComponents / ReplicatedComponentsInfo
	// and ReadyForReplication() are guaranteed populated on both server and client.
	Comp->SetIsReplicated(true);
	OwnerBuildable->UpdateReplicatedComponent(Comp);

	UWorld* World = OwnerBuildable->GetWorld();
	if (!Comp->IsRegistered() && IsValid(World) && World->bIsWorldInitialized
		&& (OwnerBuildable->HasActorBegunPlay()
			|| (IsValid(OwnerBuildable->GetRootComponent()) && OwnerBuildable->GetRootComponent()->IsRegistered())))
	{
		Comp->RegisterComponent();
	}
	if (OwnerBuildable->HasAuthority() && OwnerBuildable->IsActorInitialized())
	{
		// Pipeline Junctions & Pipe Supports default to NetUpdateFrequency=0.0 and DORM_Initial;
		// only touch dormancy/update frequency after initialization so ReplicationGraph never drops them.
		if (ShouldLiftNetUpdateFrequency(OwnerBuildable->GetNetUpdateFrequency()))
		{
			OwnerBuildable->SetNetUpdateFrequency(kLiftedReplicatedActorNetUpdateFreq);
		}
		OwnerBuildable->FlushNetDormancy();
		OwnerBuildable->ForceNetUpdate();
	}
}

static UFFMaterialFinishComponent* FindOrCreateFinishComponent(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return nullptr;
	}
	if (UFFMaterialFinishComponent* Existing = FindFinishComponent(Buildable))
	{
		EnsureFinishComponentAttached(Buildable, Existing);
		return Existing;
	}
	if (Buildable->HasAuthority() && Buildable->IsActorInitialized())
	{
		Buildable->FlushNetDormancy();
	}
	UFFMaterialFinishComponent* Comp = NewObject<UFFMaterialFinishComponent>(Buildable, TEXT("FF_MaterialFinishComp"));
	if (!IsValid(Comp))
	{
		return nullptr;
	}
	EnsureFinishComponentAttached(Buildable, Comp);
	return Comp;
}

static UFFMaterialFinishPlayerComponent* FindPlayerFinishComponent(AFGBuildGun* BuildGun)
{
	if (!IsValid(BuildGun))
	{
		return nullptr;
	}
	if (UFFMaterialFinishPlayerComponent* Comp = BuildGun->FindComponentByClass<UFFMaterialFinishPlayerComponent>())
	{
		return Comp;
	}
	return FindObjectFast<UFFMaterialFinishPlayerComponent>(BuildGun, TEXT("FF_MaterialFinishPlayerComp"));
}

static void EnsurePlayerFinishComponentAttached(AFGBuildGun* BuildGun, UFFMaterialFinishPlayerComponent* Comp)
{
	if (!IsValid(BuildGun) || !IsValid(Comp))
	{
		return;
	}
	if (Comp->GetOwner() == BuildGun && !BuildGun->OwnsComponent(Comp))
	{
		BuildGun->AddOwnedComponent(Comp);
	}
	if (!BuildGun->GetInstanceComponents().Contains(Comp))
	{
		BuildGun->AddInstanceComponent(Comp);
	}
	Comp->SetIsReplicated(true);
	BuildGun->UpdateReplicatedComponent(Comp);

	UWorld* World = BuildGun->GetWorld();
	if (!Comp->IsRegistered() && IsValid(World) && World->bIsWorldInitialized)
	{
		Comp->RegisterComponent();
	}
	if (BuildGun->HasAuthority())
	{
		if (BuildGun->IsUsingRegisteredSubObjectList() && !BuildGun->IsReplicatedSubObjectRegistered(Comp))
		{
			BuildGun->AddReplicatedSubObject(Comp);
		}
		if (BuildGun->IsActorInitialized())
		{
			BuildGun->FlushNetDormancy();
			BuildGun->ForceNetUpdate();
		}
	}
}

static UFFMaterialFinishPlayerComponent* FindOrCreatePlayerFinishComponent(AFGBuildGun* BuildGun)
{
	if (!IsValid(BuildGun) || !BuildGun->HasAuthority())
	{
		return nullptr;
	}
	if (UFFMaterialFinishPlayerComponent* Existing = FindPlayerFinishComponent(BuildGun))
	{
		EnsurePlayerFinishComponentAttached(BuildGun, Existing);
		return Existing;
	}
	if (BuildGun->IsActorInitialized())
	{
		BuildGun->FlushNetDormancy();
	}
	UFFMaterialFinishPlayerComponent* Comp = NewObject<UFFMaterialFinishPlayerComponent>(BuildGun, TEXT("FF_MaterialFinishPlayerComp"));
	if (!IsValid(Comp))
	{
		return nullptr;
	}
	EnsurePlayerFinishComponentAttached(BuildGun, Comp);
	return Comp;
}

static AFGBuildGun* ResolveBuildGunForHologram(const AFGBuildableHologram* Hologram)
{
	if (!IsValid(Hologram))
	{
		return nullptr;
	}
	if (AFGCharacterPlayer* Builder = Cast<AFGCharacterPlayer>(Hologram->GetConstructionInstigator()))
	{
		if (AFGBuildGun* Gun = Builder->GetBuildGun(); IsValid(Gun))
		{
			return Gun;
		}
	}
	if (AFGBuildGun* OwnerGun = Cast<AFGBuildGun>(Hologram->GetOwner()); IsValid(OwnerGun))
	{
		return OwnerGun;
	}
	if (AFGCharacterPlayer* OwnerChar = Cast<AFGCharacterPlayer>(Hologram->GetOwner()))
	{
		if (AFGBuildGun* Gun = OwnerChar->GetBuildGun(); IsValid(Gun))
		{
			return Gun;
		}
	}
	return nullptr;
}

} // namespace

// ============================================================================
// 1. SubCategory Constructors
// ============================================================================

UCSC_FF_Finishes_Wood::UCSC_FF_Finishes_Wood()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "CSC_Finishes_Wood", "Timber Finishes");
	mMenuPriority = 10.0f;
}

UCSC_FF_Finishes_Stone::UCSC_FF_Finishes_Stone()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "CSC_Finishes_Stone", "Stonework Finishes");
	mMenuPriority = 20.0f;
}

UCSC_FF_Finishes_PrimaryMetal::UCSC_FF_Finishes_PrimaryMetal()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "CSC_Finishes_PrimaryMetal", "Primary Metal Finishes");
	mMenuPriority = 30.0f;
}

UCSC_FF_Finishes_AccentMetal::UCSC_FF_Finishes_AccentMetal()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "CSC_Finishes_AccentMetal", "Accent Trim Finishes");
	mMenuPriority = 40.0f;
}

USC_RSS_FF_MaterialFinishes::USC_RSS_FF_MaterialFinishes()
{
	mDisplayName = NSLOCTEXT("FantisFactory", "SC_RSS_MaterialFinishes", "Building Finishes");
	mMenuPriority = 15.0f;
}

UFFMaterialFinishSkinDesc::UFFMaterialFinishSkinDesc()
{
}

// ============================================================================
// 2. Concrete Skin Descriptors & Recipes (48 pairs)
// ============================================================================

#define DEFINE_FF_FINISH_PAIR(SkinClass, RecipeClass, UniqueId, ChannelEnum, FinId, ResetAllFlag, SubCatClass, MenuPrio, IconSlugLit, NameKey, NameLit, DescKey, DescLit) \
	SkinClass::SkinClass() \
	{ \
		ID = UniqueId; \
		FinishChannel = static_cast<uint8>(ChannelEnum); \
		FinishId = FinId; \
		bIsResetAll = ResetAllFlag; \
		IconSlug = TEXT(IconSlugLit); \
		mUseDisplayNameAndDescription = true; \
		mDisplayName = NSLOCTEXT("FantisFactory", NameKey, NameLit); \
		mDescription = NSLOCTEXT("FantisFactory", DescKey, DescLit); \
		mMenuPriority = MenuPrio; \
		mSubCategories.AddUnique(SubCatClass::StaticClass()); \
	} \
	RecipeClass::RecipeClass() \
	{ \
		mCustomizationDesc = SkinClass::StaticClass(); \
		mDisplayName = NSLOCTEXT("FantisFactory", NameKey, NameLit); \
		mDisplayNameOverride = true; \
		mManufactoringDuration = 0.0f; \
		mManualManufacturingMultiplier = 1.0f; \
		mManufacturingMenuPriority = MenuPrio; \
		mProducedIn.Add(TSoftClassPtr<UObject>(FSoftObjectPath(kBuildGunClassPath))); \
	}

// Global Reset (appears at top of Timber Finishes so it's immediately visible on tab open)
DEFINE_FF_FINISH_PAIR(USkin_FF_Finish_ResetAll, URecipe_FF_Finish_ResetAll, 41000, EFantisMaterialChannel::None, 0, true, UCSC_FF_Finishes_Wood, 0.0f,
	"ResetAll", "Finish_ResetAll_Name", "Reset All Finishes", "Finish_ResetAll_Desc",
	"Restores all Wood, Stone, Primary Metal, and Accent Trim surfaces on a building back to its original tier materials.")

// Wood Finishes (Reset + 9)
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_Reset, URecipe_FF_Wood_Reset, 41001, EFantisMaterialChannel::Wood, 0, false, UCSC_FF_Finishes_Wood, 1.0f,
	"ResetWood", "Finish_Wood_Reset_Name", "Reset Wood", "Finish_Wood_Reset_Desc",
	"Restores only the Wood surfaces of a building back to its default timber, keeping Stone and Metal finishes intact.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_WarmOak, URecipe_FF_Wood_WarmOak, 41002, EFantisMaterialChannel::Wood, 1, false, UCSC_FF_Finishes_Wood, 2.0f,
	"Wood_WarmOak", "Finish_Wood_WarmOak_Name", "Warm Oak", "Finish_Wood_WarmOak_Desc",
	"Replaces only the Wood surfaces on a building with seasoned medieval Warm Oak.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_TimberPlanks, URecipe_FF_Wood_TimberPlanks, 41003, EFantisMaterialChannel::Wood, 2, false, UCSC_FF_Finishes_Wood, 3.0f,
	"Wood_TimberPlanks", "Finish_Wood_TimberPlanks_Name", "Timber Planks", "Finish_Wood_TimberPlanks_Desc",
	"Replaces only the Wood surfaces on a building with rustic sawn Timber Planks.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_GoldenPine, URecipe_FF_Wood_GoldenPine, 41004, EFantisMaterialChannel::Wood, 4, false, UCSC_FF_Finishes_Wood, 4.0f,
	"Wood_GoldenPine", "Finish_Wood_GoldenPine_Name", "Golden Pine", "Finish_Wood_GoldenPine_Desc",
	"Replaces only the Wood surfaces on a building with bright honey-blonde knotty Golden Pine.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_SilverMaple, URecipe_FF_Wood_SilverMaple, 41005, EFantisMaterialChannel::Wood, 5, false, UCSC_FF_Finishes_Wood, 5.0f,
	"Wood_SilverMaple", "Finish_Wood_SilverMaple_Name", "Silver Maple", "Finish_Wood_SilverMaple_Desc",
	"Replaces only the Wood surfaces on a building with smooth cream-amber Silver Maple.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_Redwood, URecipe_FF_Wood_Redwood, 41006, EFantisMaterialChannel::Wood, 6, false, UCSC_FF_Finishes_Wood, 6.0f,
	"Wood_Redwood", "Finish_Wood_Redwood_Name", "Rich Redwood", "Finish_Wood_Redwood_Desc",
	"Replaces only the Wood surfaces on a building with deep russet-red Western Redwood heartwood.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_Mahogany, URecipe_FF_Wood_Mahogany, 41007, EFantisMaterialChannel::Wood, 3, false, UCSC_FF_Finishes_Wood, 7.0f,
	"Wood_Mahogany", "Finish_Wood_Mahogany_Name", "Deep Mahogany", "Finish_Wood_Mahogany_Desc",
	"Replaces only the Wood surfaces on a building with rich dark polished Guildmaster Mahogany.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_PaleBirch, URecipe_FF_Wood_PaleBirch, 41008, EFantisMaterialChannel::Wood, 7, false, UCSC_FF_Finishes_Wood, 8.0f,
	"Wood_PaleBirch", "Finish_Wood_PaleBirch_Name", "Pale Birch", "Finish_Wood_PaleBirch_Desc",
	"Replaces only the Wood surfaces on a building with bright Nordic ivory-cream Pale Birch.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_SmokedEbony, URecipe_FF_Wood_SmokedEbony, 41009, EFantisMaterialChannel::Wood, 8, false, UCSC_FF_Finishes_Wood, 9.0f,
	"Wood_SmokedEbony", "Finish_Wood_SmokedEbony_Name", "Smoked Ebony", "Finish_Wood_SmokedEbony_Desc",
	"Replaces only the Wood surfaces on a building with charred dark-espresso Smoked Ebony timber.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Wood_Driftwood, URecipe_FF_Wood_Driftwood, 41010, EFantisMaterialChannel::Wood, 9, false, UCSC_FF_Finishes_Wood, 10.0f,
	"Wood_Driftwood", "Finish_Wood_Driftwood_Name", "Weathered Driftwood", "Finish_Wood_Driftwood_Desc",
	"Replaces only the Wood surfaces on a building with sun-bleached silver-grey Weathered Driftwood.")

// Stone Finishes (Reset + 12)
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_Reset, URecipe_FF_Stone_Reset, 41011, EFantisMaterialChannel::Stone, 0, false, UCSC_FF_Finishes_Stone, 1.0f,
	"ResetStone", "Finish_Stone_Reset_Name", "Reset Stone", "Finish_Stone_Reset_Desc",
	"Restores only the Stone surfaces of a building back to its default masonry, keeping Wood and Metal finishes intact.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_DressedLimestone, URecipe_FF_Stone_DressedLimestone, 41012, EFantisMaterialChannel::Stone, 1, false, UCSC_FF_Finishes_Stone, 2.0f,
	"Stone_DressedLimestone", "Finish_Stone_DressedLimestone_Name", "Dressed Limestone", "Finish_Stone_DressedLimestone_Desc",
	"Replaces only the Stone surfaces on a building with chiseled guild Dressed Limestone.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_DarkBasalt, URecipe_FF_Stone_DarkBasalt, 41013, EFantisMaterialChannel::Stone, 2, false, UCSC_FF_Finishes_Stone, 3.0f,
	"Stone_DarkBasalt", "Finish_Stone_DarkBasalt_Name", "Dark Basalt", "Finish_Stone_DarkBasalt_Desc",
	"Replaces only the Stone surfaces on a building with heavy volcanic Dark Basalt.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_RoughFieldstone, URecipe_FF_Stone_RoughFieldstone, 41014, EFantisMaterialChannel::Stone, 3, false, UCSC_FF_Finishes_Stone, 4.0f,
	"Stone_RoughFieldstone", "Finish_Stone_RoughFieldstone_Name", "Rough Fieldstone", "Finish_Stone_RoughFieldstone_Desc",
	"Replaces only the Stone surfaces on a building with rustic mortared Rough Fieldstone.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_CastleBrick, URecipe_FF_Stone_CastleBrick, 41015, EFantisMaterialChannel::Stone, 4, false, UCSC_FF_Finishes_Stone, 5.0f,
	"Stone_CastleBrick", "Finish_Stone_CastleBrick_Name", "Castle Brick", "Finish_Stone_CastleBrick_Desc",
	"Replaces only the Stone surfaces on a building with weathered fortress Castle Brick.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_Cobblestone, URecipe_FF_Stone_Cobblestone, 41016, EFantisMaterialChannel::Stone, 5, false, UCSC_FF_Finishes_Stone, 6.0f,
	"Stone_Cobblestone", "Finish_Stone_Cobblestone_Name", "River Cobblestone", "Finish_Stone_Cobblestone_Desc",
	"Replaces only the Stone surfaces on a building with fitted courtyard River Cobblestone.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_SlateShingles, URecipe_FF_Stone_SlateShingles, 41017, EFantisMaterialChannel::Stone, 6, false, UCSC_FF_Finishes_Stone, 7.0f,
	"Stone_SlateShingles", "Finish_Stone_SlateShingles_Name", "Slate Shingles", "Finish_Stone_SlateShingles_Desc",
	"Replaces only the Stone surfaces on a building with overlapping dark Slate Shingles.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_BurnishedMarble, URecipe_FF_Stone_BurnishedMarble, 41018, EFantisMaterialChannel::Stone, 7, false, UCSC_FF_Finishes_Stone, 8.0f,
	"Stone_BurnishedMarble", "Finish_Stone_BurnishedMarble_Name", "Burnished Marble", "Finish_Stone_BurnishedMarble_Desc",
	"Replaces only the Stone surfaces on a building with pale veined Burnished Marble.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_Sandstone, URecipe_FF_Stone_Sandstone, 41019, EFantisMaterialChannel::Stone, 8, false, UCSC_FF_Finishes_Stone, 9.0f,
	"Stone_Sandstone", "Finish_Stone_Sandstone_Name", "Warm Sandstone", "Finish_Stone_Sandstone_Desc",
	"Replaces only the Stone surfaces on a building with golden desert-ochre Warm Sandstone ashlar.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_RedGranite, URecipe_FF_Stone_RedGranite, 41020, EFantisMaterialChannel::Stone, 9, false, UCSC_FF_Finishes_Stone, 10.0f,
	"Stone_RedGranite", "Finish_Stone_RedGranite_Name", "Red Granite", "Finish_Stone_RedGranite_Desc",
	"Replaces only the Stone surfaces on a building with speckled rose-terracotta dwarven Red Granite.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_BlueSlate, URecipe_FF_Stone_BlueSlate, 41021, EFantisMaterialChannel::Stone, 10, false, UCSC_FF_Finishes_Stone, 11.0f,
	"Stone_BlueSlate", "Finish_Stone_BlueSlate_Name", "Blue-Grey Slate", "Finish_Stone_BlueSlate_Desc",
	"Replaces only the Stone surfaces on a building with crisp cleft Blue-Grey Slate masonry.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_MossyStone, URecipe_FF_Stone_MossyStone, 41022, EFantisMaterialChannel::Stone, 11, false, UCSC_FF_Finishes_Stone, 12.0f,
	"Stone_MossyStone", "Finish_Stone_MossyStone_Name", "Mossy Ancient Stone", "Finish_Stone_MossyStone_Desc",
	"Replaces only the Stone surfaces on a building with aged castle stonework lined with earthy moss.")
DEFINE_FF_FINISH_PAIR(USkin_FF_Stone_ObsidianAshlar, URecipe_FF_Stone_ObsidianAshlar, 41023, EFantisMaterialChannel::Stone, 12, false, UCSC_FF_Finishes_Stone, 13.0f,
	"Stone_ObsidianAshlar", "Finish_Stone_ObsidianAshlar_Name", "Obsidian Ashlar", "Finish_Stone_ObsidianAshlar_Desc",
	"Replaces only the Stone surfaces on a building with precision-cut volcanic satin-black Obsidian Ashlar.")

// Primary Metal Finishes (Reset + 11)
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_Reset, URecipe_FF_PrimaryMetal_Reset, 41024, EFantisMaterialChannel::PrimaryMetal, 0, false, UCSC_FF_Finishes_PrimaryMetal, 1.0f,
	"ResetPrimaryMetal", "Finish_PMetal_Reset_Name", "Reset Primary Metal", "Finish_PMetal_Reset_Desc",
	"Restores only the structural Primary Metal (iron/steel) surfaces back to default, keeping Accent Trim, Wood, and Stone intact.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_WroughtIron, URecipe_FF_PrimaryMetal_WroughtIron, 41025, EFantisMaterialChannel::PrimaryMetal, 1, false, UCSC_FF_Finishes_PrimaryMetal, 2.0f,
	"Metal_WroughtIron", "Finish_PMetal_WroughtIron_Name", "Wrought Iron (Frame)", "Finish_PMetal_WroughtIron_Desc",
	"Replaces structural Primary Metal surfaces on a building with forged dark charcoal Wrought Iron.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_AntiqueBrass, URecipe_FF_PrimaryMetal_AntiqueBrass, 41026, EFantisMaterialChannel::PrimaryMetal, 2, false, UCSC_FF_Finishes_PrimaryMetal, 3.0f,
	"Metal_AntiqueBrass", "Finish_PMetal_AntiqueBrass_Name", "Antique Brass (Frame)", "Finish_PMetal_AntiqueBrass_Desc",
	"Replaces structural Primary Metal surfaces on a building with warm brushed Antique Brass.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_HammeredCopper, URecipe_FF_PrimaryMetal_HammeredCopper, 41027, EFantisMaterialChannel::PrimaryMetal, 3, false, UCSC_FF_Finishes_PrimaryMetal, 4.0f,
	"Metal_HammeredCopper", "Finish_PMetal_HammeredCopper_Name", "Hammered Copper (Frame)", "Finish_PMetal_HammeredCopper_Desc",
	"Replaces structural Primary Metal surfaces on a building with warm burnished Hammered Copper.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_ForgedBronze, URecipe_FF_PrimaryMetal_ForgedBronze, 41028, EFantisMaterialChannel::PrimaryMetal, 7, false, UCSC_FF_Finishes_PrimaryMetal, 5.0f,
	"Metal_ForgedBronze", "Finish_PMetal_ForgedBronze_Name", "Forged Bronze (Frame)", "Finish_PMetal_ForgedBronze_Desc",
	"Replaces structural Primary Metal surfaces on a building with antique chestnut Forged Bronze.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_AgedPewter, URecipe_FF_PrimaryMetal_AgedPewter, 41029, EFantisMaterialChannel::PrimaryMetal, 8, false, UCSC_FF_Finishes_PrimaryMetal, 6.0f,
	"Metal_AgedPewter", "Finish_PMetal_AgedPewter_Name", "Aged Pewter (Frame)", "Finish_PMetal_AgedPewter_Desc",
	"Replaces structural Primary Metal surfaces on a building with soft satin silver-grey Aged Pewter.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_VerdigrisPatina, URecipe_FF_PrimaryMetal_VerdigrisPatina, 41030, EFantisMaterialChannel::PrimaryMetal, 4, false, UCSC_FF_Finishes_PrimaryMetal, 7.0f,
	"Metal_VerdigrisPatina", "Finish_PMetal_VerdigrisPatina_Name", "Verdigris Patina (Frame)", "Finish_PMetal_VerdigrisPatina_Desc",
	"Replaces structural Primary Metal surfaces on a building with oxidized sea-green Verdigris Patina Copper.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_MithrilSteel, URecipe_FF_PrimaryMetal_MithrilSteel, 41031, EFantisMaterialChannel::PrimaryMetal, 5, false, UCSC_FF_Finishes_PrimaryMetal, 8.0f,
	"Metal_MithrilSteel", "Finish_PMetal_MithrilSteel_Name", "Mithril Steel (Frame)", "Finish_PMetal_MithrilSteel_Desc",
	"Replaces structural Primary Metal surfaces on a building with gleaming silvery-blue Mithril Steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_BluedSteel, URecipe_FF_PrimaryMetal_BluedSteel, 41032, EFantisMaterialChannel::PrimaryMetal, 9, false, UCSC_FF_Finishes_PrimaryMetal, 9.0f,
	"Metal_BluedSteel", "Finish_PMetal_BluedSteel_Name", "Blued Tempered Steel (Frame)", "Finish_PMetal_BluedSteel_Desc",
	"Replaces structural Primary Metal surfaces on a building with heat-blued indigo armor steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_Damascus, URecipe_FF_PrimaryMetal_Damascus, 41033, EFantisMaterialChannel::PrimaryMetal, 10, false, UCSC_FF_Finishes_PrimaryMetal, 10.0f,
	"Metal_Damascus", "Finish_PMetal_Damascus_Name", "Blackened Damascus (Frame)", "Finish_PMetal_Damascus_Desc",
	"Replaces structural Primary Metal surfaces on a building with wavy folded Blackened Damascus steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_Orichalcum, URecipe_FF_PrimaryMetal_Orichalcum, 41034, EFantisMaterialChannel::PrimaryMetal, 11, false, UCSC_FF_Finishes_PrimaryMetal, 11.0f,
	"Metal_Orichalcum", "Finish_PMetal_Orichalcum_Name", "Orichalcum Rose Gold (Frame)", "Finish_PMetal_Orichalcum_Desc",
	"Replaces structural Primary Metal surfaces on a building with luminous rose-gold Orichalcum alloy.")
DEFINE_FF_FINISH_PAIR(USkin_FF_PrimaryMetal_SunGold, URecipe_FF_PrimaryMetal_SunGold, 41035, EFantisMaterialChannel::PrimaryMetal, 6, false, UCSC_FF_Finishes_PrimaryMetal, 12.0f,
	"Metal_SunGold", "Finish_PMetal_SunGold_Name", "Burnished Sun-Gold (Frame)", "Finish_PMetal_SunGold_Desc",
	"Replaces structural Primary Metal surfaces on a building with radiant Burnished Sun-Gold.")

// Accent Trim Metal Finishes (Reset + 11)
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_Reset, URecipe_FF_AccentMetal_Reset, 41036, EFantisMaterialChannel::AccentMetal, 0, false, UCSC_FF_Finishes_AccentMetal, 1.0f,
	"ResetAccentMetal", "Finish_AMetal_Reset_Name", "Reset Accent Trim", "Finish_AMetal_Reset_Desc",
	"Restores only the Accent Trim (brass/copper/gold) surfaces back to default, keeping Primary Metal, Wood, and Stone intact.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_AntiqueBrass, URecipe_FF_AccentMetal_AntiqueBrass, 41037, EFantisMaterialChannel::AccentMetal, 2, false, UCSC_FF_Finishes_AccentMetal, 2.0f,
	"Metal_AntiqueBrass", "Finish_AMetal_AntiqueBrass_Name", "Antique Brass (Trim)", "Finish_AMetal_AntiqueBrass_Desc",
	"Replaces Accent Trim metal surfaces on a building with warm brushed Antique Brass.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_WroughtIron, URecipe_FF_AccentMetal_WroughtIron, 41038, EFantisMaterialChannel::AccentMetal, 1, false, UCSC_FF_Finishes_AccentMetal, 3.0f,
	"Metal_WroughtIron", "Finish_AMetal_WroughtIron_Name", "Wrought Iron (Trim)", "Finish_AMetal_WroughtIron_Desc",
	"Replaces Accent Trim metal surfaces on a building with dark forged Wrought Iron.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_HammeredCopper, URecipe_FF_AccentMetal_HammeredCopper, 41039, EFantisMaterialChannel::AccentMetal, 3, false, UCSC_FF_Finishes_AccentMetal, 4.0f,
	"Metal_HammeredCopper", "Finish_AMetal_HammeredCopper_Name", "Hammered Copper (Trim)", "Finish_AMetal_HammeredCopper_Desc",
	"Replaces Accent Trim metal surfaces on a building with warm burnished Hammered Copper.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_ForgedBronze, URecipe_FF_AccentMetal_ForgedBronze, 41040, EFantisMaterialChannel::AccentMetal, 7, false, UCSC_FF_Finishes_AccentMetal, 5.0f,
	"Metal_ForgedBronze", "Finish_AMetal_ForgedBronze_Name", "Forged Bronze (Trim)", "Finish_AMetal_ForgedBronze_Desc",
	"Replaces Accent Trim metal surfaces on a building with antique chestnut Forged Bronze.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_AgedPewter, URecipe_FF_AccentMetal_AgedPewter, 41041, EFantisMaterialChannel::AccentMetal, 8, false, UCSC_FF_Finishes_AccentMetal, 6.0f,
	"Metal_AgedPewter", "Finish_AMetal_AgedPewter_Name", "Aged Pewter (Trim)", "Finish_AMetal_AgedPewter_Desc",
	"Replaces Accent Trim metal surfaces on a building with soft satin silver-grey Aged Pewter.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_VerdigrisPatina, URecipe_FF_AccentMetal_VerdigrisPatina, 41042, EFantisMaterialChannel::AccentMetal, 4, false, UCSC_FF_Finishes_AccentMetal, 7.0f,
	"Metal_VerdigrisPatina", "Finish_AMetal_VerdigrisPatina_Name", "Verdigris Patina (Trim)", "Finish_AMetal_VerdigrisPatina_Desc",
	"Replaces Accent Trim metal surfaces on a building with oxidized sea-green Verdigris Patina Copper.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_MithrilSteel, URecipe_FF_AccentMetal_MithrilSteel, 41043, EFantisMaterialChannel::AccentMetal, 5, false, UCSC_FF_Finishes_AccentMetal, 8.0f,
	"Metal_MithrilSteel", "Finish_AMetal_MithrilSteel_Name", "Mithril Steel (Trim)", "Finish_AMetal_MithrilSteel_Desc",
	"Replaces Accent Trim metal surfaces on a building with gleaming silvery-blue Mithril Steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_BluedSteel, URecipe_FF_AccentMetal_BluedSteel, 41044, EFantisMaterialChannel::AccentMetal, 9, false, UCSC_FF_Finishes_AccentMetal, 9.0f,
	"Metal_BluedSteel", "Finish_AMetal_BluedSteel_Name", "Blued Tempered Steel (Trim)", "Finish_AMetal_BluedSteel_Desc",
	"Replaces Accent Trim metal surfaces on a building with heat-blued indigo armor steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_Damascus, URecipe_FF_AccentMetal_Damascus, 41045, EFantisMaterialChannel::AccentMetal, 10, false, UCSC_FF_Finishes_AccentMetal, 10.0f,
	"Metal_Damascus", "Finish_AMetal_Damascus_Name", "Blackened Damascus (Trim)", "Finish_AMetal_Damascus_Desc",
	"Replaces Accent Trim metal surfaces on a building with wavy folded Blackened Damascus steel.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_Orichalcum, URecipe_FF_AccentMetal_Orichalcum, 41046, EFantisMaterialChannel::AccentMetal, 11, false, UCSC_FF_Finishes_AccentMetal, 11.0f,
	"Metal_Orichalcum", "Finish_AMetal_Orichalcum_Name", "Orichalcum Rose Gold (Trim)", "Finish_AMetal_Orichalcum_Desc",
	"Replaces Accent Trim metal surfaces on a building with luminous rose-gold Orichalcum alloy.")
DEFINE_FF_FINISH_PAIR(USkin_FF_AccentMetal_SunGold, URecipe_FF_AccentMetal_SunGold, 41047, EFantisMaterialChannel::AccentMetal, 6, false, UCSC_FF_Finishes_AccentMetal, 12.0f,
	"Metal_SunGold", "Finish_AMetal_SunGold_Name", "Burnished Sun-Gold (Trim)", "Finish_AMetal_SunGold_Desc",
	"Replaces Accent Trim metal surfaces on a building with radiant Burnished Sun-Gold.")

#undef DEFINE_FF_FINISH_PAIR

// ============================================================================
// 3. Schematics Constructors (1 Free Starter + 6 Guild Shop Packs)
// ============================================================================

USchematic_FF_CustomizerFinishes_Starter::USchematic_FF_CustomizerFinishes_Starter()
{
	mType = ESchematicType::EST_Custom;
	mDisplayName = NSLOCTEXT("FantisFactory", "Schem_Finishes_Starter_Name", "Artisan Surface Finishes — Guild Starter");
	mDescription = NSLOCTEXT("FantisFactory", "Schem_Finishes_Starter_Desc",
		"Unlocks independent Wood, Stone, Primary Metal, and Accent Trim finish resets plus core guild starter finishes in the Customizer.");
	mTechTier = 0;
	mMenuPriority = 90.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Timber1::USchematic_FF_Shop_Finishes_Timber1()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Timber1_Name", "Joiner's Timber Finishes I");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Timber1_Desc",
		"Unlocks Timber Planks, Golden Pine, and Silver Maple Customizer finishes to restyle only the wood surfaces on any building.");
	mTechTier = 0;
	mMenuPriority = 31.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Timber2::USchematic_FF_Shop_Finishes_Timber2()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Timber2_Name", "Exotic Heartwood Finishes II");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Timber2_Desc",
		"Unlocks Rich Redwood, Deep Mahogany, Pale Birch, Smoked Ebony, and Weathered Driftwood wood finishes in the Customizer.");
	mTechTier = 0;
	mMenuPriority = 32.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Stone1::USchematic_FF_Shop_Finishes_Stone1()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Stone1_Name", "Quarry Masonry Finishes I");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Stone1_Desc",
		"Unlocks Dark Basalt, Rough Fieldstone, Castle Brick, River Cobblestone, and Slate Shingles stonework finishes in the Customizer.");
	mTechTier = 0;
	mMenuPriority = 33.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Stone2::USchematic_FF_Shop_Finishes_Stone2()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Stone2_Name", "Master Mason's Stonework II");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Stone2_Desc",
		"Unlocks Burnished Marble, Warm Sandstone, Red Granite, Blue-Grey Slate, Mossy Ancient Stone, and Obsidian Ashlar stone finishes.");
	mTechTier = 0;
	mMenuPriority = 34.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Metal1::USchematic_FF_Shop_Finishes_Metal1()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Metal1_Name", "Guild Smithy Metals I");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Metal1_Desc",
		"Unlocks Wrought Iron, Antique Brass, Hammered Copper, Forged Bronze, and Aged Pewter for both Primary Metal frames and Accent Trim.");
	mTechTier = 0;
	mMenuPriority = 35.0f;
	mTimeToComplete = 0.0f;
}

USchematic_FF_Shop_Finishes_Metal2::USchematic_FF_Shop_Finishes_Metal2()
{
	mType = ESchematicType::EST_ResourceSink;
	mDisplayName = NSLOCTEXT("FantisFactory", "Shop_Finishes_Metal2_Name", "Arcane Foundry Metals II");
	mDescription = NSLOCTEXT("FantisFactory", "Shop_Finishes_Metal2_Desc",
		"Unlocks Verdigris Patina, Mithril Steel, Blued Tempered Steel, Blackened Damascus, Orichalcum Rose Gold, and Burnished Sun-Gold for both Primary Metal and Accent Trim.");
	mTechTier = 0;
	mMenuPriority = 36.0f;
	mTimeToComplete = 0.0f;
}

// ============================================================================
// 4. UFFMaterialFinishComponent (Full Actors + Blueprints)
// ============================================================================

UFFMaterialFinishComponent::UFFMaterialFinishComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UFFMaterialFinishComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UFFMaterialFinishComponent, PackedFinishes);
}

void UFFMaterialFinishComponent::BeginPlay()
{
	Super::BeginPlay();
	AFGBuildable* OwnerBuildable = Cast<AFGBuildable>(GetOwner());
	if (!IsValid(OwnerBuildable))
	{
		OwnerBuildable = Cast<AFGBuildable>(GetOuter());
	}
	if (IsValid(OwnerBuildable))
	{
		EnsureFinishComponentAttached(OwnerBuildable, this);
		if (OwnerBuildable->HasAuthority() && PackedFinishes != 0u)
		{
			if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(OwnerBuildable->GetWorld()))
			{
				Sub->SetActorFinishPacked(OwnerBuildable, PackedFinishes);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
				{
					if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
					{
						Sub->SetActorFinishPacked(FlowInd, PackedFinishes);
					}
				}
			}
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			UWorld* World = OwnerBuildable->GetWorld();
			if (IsValid(World) && World->IsGameWorld())
			{
				const FFantisMaterialFinishQuad ActiveQuad = FFantisMaterialFinishRuntime::GetCurrentQuadForActor(OwnerBuildable);
				if (!ActiveQuad.IsDefault())
				{
					FFantisMaterialFinishRuntime::ApplyActorFinishes(OwnerBuildable, ActiveQuad);
					if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
					{
						ScheduleFlowIndicatorFinishSync(Pipeline);
					}
				}
			}
		}
#endif
	}
}

void UFFMaterialFinishComponent::PostLoadGame_Implementation(int32 /*SaveVersion*/, int32 /*GameVersion*/)
{
	AFGBuildable* OwnerBuildable = Cast<AFGBuildable>(GetOuter());
	if (!IsValid(OwnerBuildable))
	{
		return;
	}
	UWorld* World = OwnerBuildable->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}
	EnsureFinishComponentAttached(OwnerBuildable, this);
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && PackedFinishes != 0u && OwnerBuildable->HasActorBegunPlay())
	{
		const FFantisMaterialFinishQuad ActiveQuad = FFantisMaterialFinishRuntime::GetCurrentQuadForActor(OwnerBuildable);
		if (!ActiveQuad.IsDefault())
		{
			FFantisMaterialFinishRuntime::ApplyActorFinishes(OwnerBuildable, ActiveQuad);
			if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
			{
				ScheduleFlowIndicatorFinishSync(Pipeline);
			}
		}
	}
#endif
}

void UFFMaterialFinishComponent::OnRep_PackedFinishes()
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (AFGBuildable* OwnerBuildable = Cast<AFGBuildable>(GetOwner()))
		{
			FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(OwnerBuildable);
			const FFantisMaterialFinishQuad ActiveQuad = FFantisMaterialFinishRuntime::GetCurrentQuadForActor(OwnerBuildable);
			FFantisMaterialFinishRuntime::ApplyActorFinishes(OwnerBuildable, ActiveQuad);
			if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
			{
				ScheduleFlowIndicatorFinishSync(Pipeline);
			}
		}
	}
#endif
}

void UFFMaterialFinishComponent::SetPackedFinishes(const uint32 NewPacked)
{
	AFGBuildable* OwnerBuildable = Cast<AFGBuildable>(GetOwner());
	if (!IsValid(OwnerBuildable))
	{
		OwnerBuildable = Cast<AFGBuildable>(GetOuter());
	}
	const bool bChanged = (PackedFinishes != NewPacked);
	PackedFinishes = NewPacked;
	if (IsValid(OwnerBuildable))
	{
		EnsureFinishComponentAttached(OwnerBuildable, this);
		if (OwnerBuildable->HasAuthority())
		{
			if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(OwnerBuildable->GetWorld()))
			{
				Sub->SetActorFinishPacked(OwnerBuildable, NewPacked);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
				{
					if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
					{
						Sub->SetActorFinishPacked(FlowInd, NewPacked);
					}
				}
			}
		}
		if (!bChanged)
		{
			return;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer())
		{
			FFantisMaterialFinishRuntime::ApplyActorFinishes(
				OwnerBuildable, FFantisMaterialFinishQuad::Unpack(PackedFinishes));
			if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(OwnerBuildable))
			{
				ScheduleFlowIndicatorFinishSync(Pipeline);
			}
		}
#endif
	}
	else if (bChanged)
	{
		if (AActor* Owner = GetOwner(); IsValid(Owner) && Owner->HasAuthority() && Owner->IsActorInitialized())
		{
			Owner->FlushNetDormancy();
			Owner->ForceNetUpdate();
		}
	}
}

// ============================================================================
// 4b. UFFMaterialFinishPlayerComponent (Build Gun Middle-Click Sampled Finishes)
// ============================================================================

UFFMaterialFinishPlayerComponent::UFFMaterialFinishPlayerComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UFFMaterialFinishPlayerComponent::SetSampledFinishFromLocalClient(
	const uint32 NewPackedFinishes,
	const TSubclassOf<AFGBuildable> NewSampledClass)
{
	const TSubclassOf<AFGBuildable> NormalizedClass = (NewPackedFinishes != 0u) ? NewSampledClass : nullptr;
	if (SampledPackedFinishes == NewPackedFinishes && SampledBuildableClass == NormalizedClass)
	{
		return;
	}
	SampledPackedFinishes = NewPackedFinishes;
	SampledBuildableClass = NormalizedClass;

	if (AActor* OwnerActor = GetOwner(); IsValid(OwnerActor) && !OwnerActor->HasAuthority())
	{
		Server_SetSampledFinish(static_cast<int32>(NewPackedFinishes), NormalizedClass);
	}
}

void UFFMaterialFinishPlayerComponent::Server_SetSampledFinish_Implementation(
	const int32 NewPackedFinishes,
	const TSubclassOf<AFGBuildable> NewSampledClass)
{
	const uint32 Unpacked = static_cast<uint32>(NewPackedFinishes);
	SampledPackedFinishes = Unpacked;
	SampledBuildableClass = (Unpacked != 0u) ? NewSampledClass : nullptr;
}

// ============================================================================
// 5. AFFMaterialFinishSubsystem (Lightweight Buildables SaveGame + Replication)
// ============================================================================

void FFFLightweightFinishEntry::PostReplicatedAdd(const FFFLightweightFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedLightweightChange(*this, false);
	}
}

void FFFLightweightFinishEntry::PostReplicatedChange(const FFFLightweightFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedLightweightChange(*this, false);
	}
}

void FFFLightweightFinishEntry::PreReplicatedRemove(const FFFLightweightFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedLightweightChange(*this, true);
	}
}

void FFFActorFinishEntry::PostReplicatedAdd(const FFFActorFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedActorChange(*this, false);
	}
}

void FFFActorFinishEntry::PostReplicatedChange(const FFFActorFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedActorChange(*this, false);
	}
}

void FFFActorFinishEntry::PreReplicatedRemove(const FFFActorFinishArray& InArraySerializer)
{
	if (AFFMaterialFinishSubsystem* Sub = InArraySerializer.OwnerSubsystem.Get())
	{
		Sub->HandleReplicatedActorChange(*this, true);
	}
}

AFFMaterialFinishSubsystem::AFFMaterialFinishSubsystem()
{
	ReplicationPolicy = ESubsystemReplicationPolicy::SpawnOnServer_Replicate;
	bReplicates = true;
	bAlwaysRelevant = true;
	LightweightEntries.OwnerSubsystem = this;
	ActorEntries.OwnerSubsystem = this;
}

AFFMaterialFinishSubsystem* AFFMaterialFinishSubsystem::Get(UWorld* World)
{
	if (!IsValid(World))
	{
		return nullptr;
	}
	if (USubsystemActorManager* Mgr = World->GetSubsystem<USubsystemActorManager>())
	{
		return Cast<AFFMaterialFinishSubsystem>(Mgr->K2_GetSubsystemActor(AFFMaterialFinishSubsystem::StaticClass()));
	}
	return nullptr;
}

void AFFMaterialFinishSubsystem::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFFMaterialFinishSubsystem, LightweightEntries);
	DOREPLIFETIME(AFFMaterialFinishSubsystem, ActorEntries);
	DOREPLIFETIME(AFFMaterialFinishSubsystem, mSteamRebalanceWarningText);
}

void AFFMaterialFinishSubsystem::BeginPlay()
{
	Super::BeginPlay();
	LightweightEntries.OwnerSubsystem = this;
	ActorEntries.OwnerSubsystem = this;
	RebuildLookup();
	RebuildActorLookup();
	if (!IsRunningCommandlet())
	{
		if (UWorld* W = GetWorld())
		{
			FTimerHandle TmpHandle;
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				if (LightweightEntries.Items.Num() > 0)
				{
					ReconcileSavedLightweightIndices();
#if !UE_SERVER
					if (!IsRunningDedicatedServer())
					{
						ApplyAllSavedLightweightFinishes();
					}
#endif
				}
				if (HasAuthority())
				{
					SyncAllSavedActorFinishesOnServer();
				}
#if !UE_SERVER
				else if (!IsRunningDedicatedServer())
				{
					ApplyAllReplicatedActorFinishesOnClient();
				}
#endif
			}));

			constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
			if (!bIsEditorBuild && !GIsEditor)
			{
				FTimerHandle SteamCheckHandle;
				W->GetTimerManager().SetTimer(
					SteamCheckHandle,
					FTimerDelegate::CreateWeakLambda(this, [this]()
					{
						if (HasAuthority())
						{
							EvaluateSteamRebalanceMigrationOnServer();
						}
#if !UE_SERVER
						else if (!IsRunningDedicatedServer() && !mSteamRebalanceWarningText.IsEmpty())
						{
							ShowLocalSteamRebalanceWarning();
						}
#endif
					}),
					2.0f,
					false);
			}
		}
	}
}

void AFFMaterialFinishSubsystem::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* W = GetWorld())
	{
		W->GetTimerManager().ClearTimer(mSteamWarningAutoHideTimer);
		W->GetTimerManager().ClearTimer(mSteamWarningRetryTimer);
	}
	DismissLocalSteamRebalanceWarning();
	KeyToArrayIndex.Reset();
	ActorPtrToArrayIndex.Reset();
	ActorClassToEntryIndices.Reset();
	Super::EndPlay(EndPlayReason);
}

void AFFMaterialFinishSubsystem::OnRep_SteamRebalanceWarning()
{
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && !mSteamRebalanceWarningText.IsEmpty())
	{
		ShowLocalSteamRebalanceWarning();
	}
#endif
}

void AFFMaterialFinishSubsystem::EvaluateSteamRebalanceMigrationOnServer()
{
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (!HasAuthority() || bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	const int32 PriorVersion = mSteamBalanceVersion;
	if (PriorVersion >= FantisFactoryCore::kSteamBalanceVersionSinglePort600)
	{
		return;
	}

	UWorld* W = GetWorld();
	if (!IsValid(W))
	{
		return;
	}

	int32 MithrilBoilers = 0;
	int32 ArcaneBoilers = 0;
	int32 MithrilTurbines = 0;
	int32 AstralDynamos = 0;
	int32 CoolingTowers = 0;
	int32 Desuperheaters = 0;
	int32 DualPortRemovedCount = 0;

	for (TActorIterator<AFGBuildable> It(W); It; ++It)
	{
		AFGBuildable* B = *It;
		if (!IsValid(B))
		{
			continue;
		}
		if (B->IsA<AFFBuildableArcaneBoiler>())
		{
			++ArcaneBoilers;
			++DualPortRemovedCount;
		}
		else if (B->IsA<AFFBuildableMithrilBoiler>())
		{
			++MithrilBoilers;
		}
		else if (B->IsA<AFFBuildableCondensingAstralDynamo>())
		{
			++AstralDynamos;
			++DualPortRemovedCount;
		}
		else if (B->IsA<AFFBuildableAstralSteamDynamo>())
		{
			++AstralDynamos;
		}
		else if (B->IsA<AFFBuildableCondensingMithrilTurbine>() || B->IsA<AFFBuildableMithrilSteamTurbine>())
		{
			++MithrilTurbines;
		}
		else if (B->IsA<AFFBuildableCoolingTower>())
		{
			++CoolingTowers;
		}
		else if (B->IsA<AFFBuildableDesuperheater>())
		{
			++Desuperheaters;
		}
	}

	const int32 TotalAffected =
		MithrilBoilers + ArcaneBoilers + MithrilTurbines + AstralDynamos + CoolingTowers + Desuperheaters;

	// Mark migrated in memory so once the player saves the world, future loads won't repeat the warning.
	// Reloading an unsaved legacy save still deserializes mSteamBalanceVersion == 0 and warns again.
	mSteamBalanceVersion = FantisFactoryCore::kSteamBalanceVersionSinglePort600;

	if (!FantisFactoryCore::ShouldEmitSteamRebalanceMigrationWarning(PriorVersion, TotalAffected))
	{
		return;
	}

	TArray<FString> Parts;
	if (MithrilBoilers > 0) Parts.Add(FString::Printf(TEXT("%d Mithril Boiler(s)"), MithrilBoilers));
	if (ArcaneBoilers > 0) Parts.Add(FString::Printf(TEXT("%d Arcane Boiler(s)"), ArcaneBoilers));
	if (MithrilTurbines > 0) Parts.Add(FString::Printf(TEXT("%d Mithril Turbine(s)"), MithrilTurbines));
	if (AstralDynamos > 0) Parts.Add(FString::Printf(TEXT("%d Astral Dynamo(s)"), AstralDynamos));
	if (CoolingTowers > 0) Parts.Add(FString::Printf(TEXT("%d Cooling Tower(s)"), CoolingTowers));
	if (Desuperheaters > 0) Parts.Add(FString::Printf(TEXT("%d Desuperheater(s)"), Desuperheaters));

	FString Summary = FString::Printf(
		TEXT("Detected %d pre-rebalance steam building(s) in this save: %s.\n\n")
		TEXT("Apologies for the disruption! All Tier 4-7 steam buildings were rebalanced to strictly 1 pipe port per resource so every pipe stays <= 600 m3/min even at 250%% overclock + 200%% Somersloop:\n")
		TEXT("  - Mithril Boiler Mk.2 & Mithril Turbines (Open/Condensing): 400 MW (240 Water -> 96 SH Steam, 192 Condensate)\n")
		TEXT("  - Arcane Boiler Mk.3 & Astral Dynamos (Open/Condensing): 500 MW (240 Water -> 120 SH Steam, 192 Condensate)\n")
		TEXT("  - Condensing Cooling Tower: 120 -> 120 m3/min (4 MW)  |  Desuperheater Valve: 48 -> 120 m3/min\n"),
		TotalAffected,
		*FString::Join(Parts, TEXT(", ")));

	if (DualPortRemovedCount > 0)
	{
		Summary += TEXT("\nNote: Secondary WaterInput1 (Arcane Boiler) and SteamInput1 (Condensing Astral Dynamo) were removed; dismantle any disconnected secondary pipe stubs and reconnect Condensing Astral Dynamo's centered SteamInput0.\n");
	}
	Summary += TEXT("\nAction: Add boilers/turbines to restore previous MW capacity, then save your world to clear this notice permanently.");

	mSteamRebalanceWarningText = Summary;
	UE_LOG(LogFantisFactory, Warning, TEXT("FantisFactory Steam Rebalance Migration Notice:\n%s"), *mSteamRebalanceWarningText);

	if (GetNetMode() != NM_Standalone)
	{
		FlushNetDormancy();
		ForceNetUpdate();
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		ShowLocalSteamRebalanceWarning();
	}
#endif
}

void AFFMaterialFinishSubsystem::ShowLocalSteamRebalanceWarning()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	if (bLocalSteamWarningShown || mSteamRebalanceWarningText.IsEmpty())
	{
		return;
	}
	UWorld* W = GetWorld();
	if (!IsValid(W))
	{
		return;
	}

	AFGChatManager* Chat = AFGChatManager::Get(W);
	const bool bViewportReady = (GEngine != nullptr && GEngine->GameViewport != nullptr);
	constexpr int32 kMaxRetries = 20; // 20 x 1.0s grace window during initial client join

	if ((!IsValid(Chat) || !bViewportReady) && mSteamWarningRetryCount < kMaxRetries)
	{
		if (!W->GetTimerManager().IsTimerActive(mSteamWarningRetryTimer))
		{
			++mSteamWarningRetryCount;
			W->GetTimerManager().SetTimer(
				mSteamWarningRetryTimer,
				FTimerDelegate::CreateWeakLambda(this, [this]()
				{
					ShowLocalSteamRebalanceWarning();
				}),
				1.0f,
				false);
		}
		return;
	}

	if (!IsValid(Chat) && !bViewportReady)
	{
		return;
	}

	W->GetTimerManager().ClearTimer(mSteamWarningRetryTimer);
	bLocalSteamWarningShown = true;

	// 1. Post concise persistent notice in the in-game chat log
	if (IsValid(Chat))
	{
		FChatMessageStruct Msg;
		Msg.MessageType = EFGChatMessageType::CMT_SystemMessage;
		Msg.MessageSender = FText::FromString(TEXT("FantisFactory Steam Rebalance"));
		Msg.MessageSenderColor = FLinearColor(0.96f, 0.74f, 0.24f, 1.0f);
		Msg.MessageText = FText::FromString(mSteamRebalanceWarningText);
		const AGameStateBase* GS = W->GetGameState();
		Msg.ServerTimeStamp = GS ? GS->GetServerWorldTimeSeconds() : W->GetTimeSeconds();
		Msg.bIsLocalPlayerMessage = true;
		Chat->AddChatMessageToReceived(Msg);
	}

	// 2. Mount a non-blocking, dismissible top-center Slate warning card
	if (bViewportReady)
	{
		DismissLocalSteamRebalanceWarning();

		TWeakObjectPtr<AFFMaterialFinishSubsystem> WeakThis(this);
		const FSlateBrush* WhiteBrush = FCoreStyle::Get().GetBrush(TEXT("GenericWhiteBox"));

		TSharedRef<SWidget> Overlay =
			SNew(SOverlay)
			.Visibility(EVisibility::SelfHitTestInvisible)
			+ SOverlay::Slot()
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Top)
			.Padding(FMargin(24.0f, 72.0f, 24.0f, 0.0f))
			[
				SNew(SBox)
				.MaxDesiredWidth(760.0f)
				[
					SNew(SBorder)
					.BorderImage(WhiteBrush)
					.BorderBackgroundColor(FLinearColor(0.86f, 0.62f, 0.16f, 0.96f))
					.Padding(FMargin(2.0f))
					[
						SNew(SBorder)
						.BorderImage(WhiteBrush)
						.BorderBackgroundColor(FLinearColor(0.10f, 0.06f, 0.04f, 0.94f))
						.Padding(FMargin(18.0f, 14.0f))
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(FMargin(0.0f, 0.0f, 0.0f, 8.0f))
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot()
								.FillWidth(1.0f)
								.VAlign(VAlign_Center)
								[
									SNew(STextBlock)
									.Text(NSLOCTEXT(
										"FantisFactory",
										"SteamRebalanceNoticeTitle",
										"FANTISFACTORY STEAM REBALANCE \u2014 OLD STEAM PLANT DETECTED"))
									.Font(FCoreStyle::GetDefaultFontStyle("Bold", 12))
									.ColorAndOpacity(FSlateColor(FLinearColor(1.0f, 0.80f, 0.30f, 1.0f)))
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.VAlign(VAlign_Center)
								.Padding(FMargin(12.0f, 0.0f, 0.0f, 0.0f))
								[
									SNew(SButton)
									.ButtonColorAndOpacity(FLinearColor(0.55f, 0.36f, 0.12f, 1.0f))
									.ContentPadding(FMargin(10.0f, 3.0f))
									.OnClicked_Lambda([WeakThis]() -> FReply
									{
										if (AFFMaterialFinishSubsystem* Sub = WeakThis.Get())
										{
											Sub->DismissLocalSteamRebalanceWarning();
										}
										return FReply::Handled();
									})
									[
										SNew(STextBlock)
										.Text(NSLOCTEXT("FantisFactory", "SteamRebalanceNoticeDismiss", "Dismiss"))
										.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
										.ColorAndOpacity(FSlateColor(FLinearColor(0.98f, 0.94f, 0.84f, 1.0f)))
									]
								]
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SNew(STextBlock)
								.Text(FText::FromString(mSteamRebalanceWarningText))
								.Font(FCoreStyle::GetDefaultFontStyle("Regular", 10))
								.ColorAndOpacity(FSlateColor(FLinearColor(0.95f, 0.91f, 0.82f, 1.0f)))
								.AutoWrapText(true)
								.WrapTextAt(716.0f)
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(FMargin(0.0f, 8.0f, 0.0f, 0.0f))
							[
								SNew(STextBlock)
								.Text(NSLOCTEXT(
									"FantisFactory",
									"SteamRebalanceNoticeFooter",
									"(Also posted to in-game Chat [Enter] \u2014 auto-hides in 45s.)"))
								.Font(FCoreStyle::GetDefaultFontStyle("Italic", 9))
								.ColorAndOpacity(FSlateColor(FLinearColor(0.76f, 0.68f, 0.54f, 1.0f)))
							]
						]
					]
				]
			];

		mSteamWarningOverlayWidget = Overlay;
		GEngine->GameViewport->AddViewportWidgetContent(Overlay, 50);

		W->GetTimerManager().SetTimer(
			mSteamWarningAutoHideTimer,
			FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				DismissLocalSteamRebalanceWarning();
			}),
			45.0f,
			false);
	}
#endif
}

void AFFMaterialFinishSubsystem::DismissLocalSteamRebalanceWarning()
{
#if !UE_SERVER
	if (mSteamWarningOverlayWidget.IsValid())
	{
		if (GEngine && GEngine->GameViewport)
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(mSteamWarningOverlayWidget.ToSharedRef());
		}
		mSteamWarningOverlayWidget.Reset();
	}
#endif
}

void AFFMaterialFinishSubsystem::PostLoadGame_Implementation(int32 /*SaveVersion*/, int32 /*GameVersion*/)
{
	LightweightEntries.OwnerSubsystem = this;
	ActorEntries.OwnerSubsystem = this;
	RebuildLookup();
	RebuildActorLookup();
	ReconcileSavedLightweightIndices();
	if (HasAuthority())
	{
		LightweightEntries.MarkArrayDirty();
	}
	if (!IsRunningCommandlet())
	{
		if (UWorld* W = GetWorld())
		{
			FTimerHandle TmpHandle;
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				if (LightweightEntries.Items.Num() > 0)
				{
					ReconcileSavedLightweightIndices();
#if !UE_SERVER
					if (!IsRunningDedicatedServer())
					{
						ApplyAllSavedLightweightFinishes();
					}
#endif
				}
				if (HasAuthority())
				{
					SyncAllSavedActorFinishesOnServer();
				}
			}));
		}
	}
}

uint64 AFFMaterialFinishSubsystem::MakeKey(const TSubclassOf<AFGBuildable> BuildableClass, const int32 RuntimeIndex)
{
	const uint32 ClassHash = GetTypeHash(BuildableClass.Get());
	return (static_cast<uint64>(ClassHash) << 32) | static_cast<uint32>(RuntimeIndex);
}

void AFFMaterialFinishSubsystem::RebuildLookup()
{
	RebuildLookupExcluding(nullptr);
}

void AFFMaterialFinishSubsystem::RebuildLookupExcluding(const FFFLightweightFinishEntry* ExcludedEntry)
{
	KeyToArrayIndex.Reset();
	for (int32 i = 0; i < LightweightEntries.Items.Num(); ++i)
	{
		const FFFLightweightFinishEntry& E = LightweightEntries.Items[i];
		if (&E == ExcludedEntry)
		{
			continue;
		}
		if (IsValid(E.BuildableClass) && E.RuntimeIndex != INDEX_NONE)
		{
			KeyToArrayIndex.Add(MakeKey(E.BuildableClass, E.RuntimeIndex), i);
		}
	}
}

uint32 AFFMaterialFinishSubsystem::SetLightweightFinishChannel(
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex,
	const FVector& Location,
	const EFantisMaterialChannel Channel,
	const uint8 FinishId,
	const bool bResetAll)
{
	if (!IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return 0u;
	}

	const uint64 Key = MakeKey(BuildableClass, RuntimeIndex);
	int32* ExistingIdx = KeyToArrayIndex.Find(Key);
	FFantisMaterialFinishQuad Quad;
	if (ExistingIdx && LightweightEntries.Items.IsValidIndex(*ExistingIdx))
	{
		Quad = FFantisMaterialFinishQuad::Unpack(LightweightEntries.Items[*ExistingIdx].PackedFinishes);
	}

	const bool bMonolithicArch = FFantisMaterialFinishRuntime::IsMonolithicArchBuildableClass(BuildableClass.Get());
	Quad = ApplyFinishToQuad(Quad, Channel, FinishId, bResetAll, bMonolithicArch);

	return SetLightweightFinishPacked(BuildableClass, RuntimeIndex, Location, Quad.Pack());
}

uint32 AFFMaterialFinishSubsystem::SetLightweightFinishPacked(
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex,
	const FVector& Location,
	const uint32 NewPacked)
{
	if (!IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return 0u;
	}

	const uint64 Key = MakeKey(BuildableClass, RuntimeIndex);
	int32* ExistingIdx = KeyToArrayIndex.Find(Key);

	if (NewPacked == 0u)
	{
		RemoveLightweightEntry(BuildableClass, RuntimeIndex);
	}
	else if (ExistingIdx && LightweightEntries.Items.IsValidIndex(*ExistingIdx))
	{
		FFFLightweightFinishEntry& Item = LightweightEntries.Items[*ExistingIdx];
		Item.PackedFinishes = NewPacked;
		Item.Location = Location;
		LightweightEntries.MarkItemDirty(Item);
	}
	else
	{
		FFFLightweightFinishEntry& Added = LightweightEntries.Items.AddDefaulted_GetRef();
		Added.BuildableClass = BuildableClass;
		Added.RuntimeIndex = RuntimeIndex;
		Added.Location = Location;
		Added.PackedFinishes = NewPacked;
		KeyToArrayIndex.Add(Key, LightweightEntries.Items.Num() - 1);
		LightweightEntries.MarkItemDirty(Added);
	}

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(GetWorld()))
		{
			FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
				LWSub, BuildableClass, RuntimeIndex, FFantisMaterialFinishQuad::Unpack(NewPacked));
		}
	}
#endif
	if (HasAuthority())
	{
		ForceNetUpdate();
	}
	return NewPacked;
}

void AFFMaterialFinishSubsystem::RemoveLightweightEntry(
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex)
{
	if (!IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return;
	}
	const uint64 Key = MakeKey(BuildableClass, RuntimeIndex);
	int32* FoundIdx = KeyToArrayIndex.Find(Key);
	if (!FoundIdx || !LightweightEntries.Items.IsValidIndex(*FoundIdx))
	{
		return;
	}
	const int32 Idx = *FoundIdx;
	LightweightEntries.Items.RemoveAtSwap(Idx);
	LightweightEntries.MarkArrayDirty();
	RebuildLookup();

#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		if (AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(GetWorld()))
		{
			if (FRuntimeBuildableInstanceData* RD = FFantisMaterialFinishRuntime::SafeGetRuntimeData(LWSub, BuildableClass, RuntimeIndex);
				RD && RD->IsValid())
			{
				FFantisMaterialFinishRuntime::ApplyLightweightFinishes(LWSub, BuildableClass, RuntimeIndex, FFantisMaterialFinishQuad{});
			}
		}
	}
#endif
	if (HasAuthority())
	{
		FlushNetDormancy();
		ForceNetUpdate();
	}
}

void AFFMaterialFinishSubsystem::EvictLocalLookupForRemovedIndex(
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex)
{
	if (!IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return;
	}
	KeyToArrayIndex.Remove(MakeKey(BuildableClass, RuntimeIndex));
}

uint32 AFFMaterialFinishSubsystem::GetLightweightPackedFinishes(
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex) const
{
	if (!IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return 0u;
	}
	const uint64 Key = MakeKey(BuildableClass, RuntimeIndex);
	if (const int32* Idx = KeyToArrayIndex.Find(Key); Idx && LightweightEntries.Items.IsValidIndex(*Idx))
	{
		const FFFLightweightFinishEntry& E = LightweightEntries.Items[*Idx];
		if (E.BuildableClass == BuildableClass && E.RuntimeIndex == RuntimeIndex)
		{
			return E.PackedFinishes;
		}
	}
	return 0u;
}

void AFFMaterialFinishSubsystem::HandleReplicatedLightweightChange(
	const FFFLightweightFinishEntry& Entry,
	const bool bRemoved)
{
	if (bRemoved)
	{
		// PreReplicatedRemove runs BEFORE FastArrayDeltaSerialize removes Entry from LightweightEntries.Items.
		// Exclude &Entry immediately so stale lookups never read it, then rebuild exact post-RemoveAtSwap indices
		// and only revert visuals next tick if the lightweight buildable still exists (i.e. Reset, not Dismantle!).
		RebuildLookupExcluding(&Entry);
		if (UWorld* W = GetWorld())
		{
			const TSubclassOf<AFGBuildable> Cls = Entry.BuildableClass;
			const int32 Idx = Entry.RuntimeIndex;
			const FVector Loc(Entry.Location);
			FTimerHandle TmpHandle;
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, Cls, Idx, Loc]()
			{
				RebuildLookup();
#if !UE_SERVER
				if (!IsRunningDedicatedServer() && IsValid(Cls) && Idx != INDEX_NONE)
				{
					FFantisMaterialFinishRuntime::ClearHoverPreviewForLightweight(Cls.Get(), Idx);
					if (GetLightweightPackedFinishes(Cls, Idx) != 0u)
					{
						return;
					}
					if (AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(GetWorld()))
					{
						if (FRuntimeBuildableInstanceData* RD = FFantisMaterialFinishRuntime::SafeGetRuntimeData(LWSub, Cls, Idx);
							RD && RD->IsValid() && RD->Handles.Num() > 0)
						{
							const FVector InstLoc = RD->Transform.GetLocation();
							if (IsLightweightLocationWithinTolerance(
								Loc.X, Loc.Y, Loc.Z,
								InstLoc.X, InstLoc.Y, InstLoc.Z,
								kLightweightMatchTolCm))
							{
								FFantisMaterialFinishRuntime::ApplyLightweightFinishes(LWSub, Cls, Idx, FFantisMaterialFinishQuad{});
							}
						}
					}
				}
#else
				(void)Cls;
				(void)Idx;
				(void)Loc;
#endif
			}));
		}
		return;
	}

	RebuildLookup();
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && IsValid(Entry.BuildableClass) && Entry.RuntimeIndex != INDEX_NONE)
	{
		FFantisMaterialFinishRuntime::ClearHoverPreviewForLightweight(Entry.BuildableClass.Get(), Entry.RuntimeIndex);
		UWorld* W = GetWorld();
		AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(W);
		FRuntimeBuildableInstanceData* RD = IsValid(LWSub)
			? FFantisMaterialFinishRuntime::SafeGetRuntimeData(LWSub, Entry.BuildableClass, Entry.RuntimeIndex)
			: nullptr;
		if (RD && RD->IsValid() && RD->Handles.Num() > 0)
		{
			FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
				LWSub, Entry.BuildableClass, Entry.RuntimeIndex, FFantisMaterialFinishQuad::Unpack(Entry.PackedFinishes));
		}
		else if (IsValid(W))
		{
			// Dedicated Server client join: LightweightEntries can replicate before LWSub finishes spawning
			// HISM handles for streamed chunks. Schedule bounded retries at 0.25s and 1.25s.
			const TSubclassOf<AFGBuildable> Cls = Entry.BuildableClass;
			const int32 Idx = Entry.RuntimeIndex;
			auto TryApplyLater = [this, Cls, Idx](const float FollowupDelay)
			{
				UWorld* CurWorld = GetWorld();
				if (!IsValid(CurWorld) || !IsValid(Cls) || Idx == INDEX_NONE)
				{
					return;
				}
				const uint32 CurrentPacked = GetLightweightPackedFinishes(Cls, Idx);
				if (CurrentPacked == 0u)
				{
					return;
				}
				AFGLightweightBuildableSubsystem* CurLWSub = AFGLightweightBuildableSubsystem::Get(CurWorld);
				FRuntimeBuildableInstanceData* CurRD = IsValid(CurLWSub)
					? FFantisMaterialFinishRuntime::SafeGetRuntimeData(CurLWSub, Cls, Idx)
					: nullptr;
				if (CurRD && CurRD->IsValid() && CurRD->Handles.Num() > 0)
				{
					FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
						CurLWSub, Cls, Idx, FFantisMaterialFinishQuad::Unpack(CurrentPacked));
				}
				else if (FollowupDelay > 0.0f)
				{
					FTimerHandle SecondHandle;
					CurWorld->GetTimerManager().SetTimer(
						SecondHandle,
						FTimerDelegate::CreateWeakLambda(this, [this, Cls, Idx]()
						{
							UWorld* W2 = GetWorld();
							if (!IsValid(W2) || !IsValid(Cls) || Idx == INDEX_NONE)
							{
								return;
							}
							const uint32 Packed2 = GetLightweightPackedFinishes(Cls, Idx);
							if (Packed2 == 0u)
							{
								return;
							}
							if (AFGLightweightBuildableSubsystem* LW2 = AFGLightweightBuildableSubsystem::Get(W2))
							{
								if (FRuntimeBuildableInstanceData* RD2 = FFantisMaterialFinishRuntime::SafeGetRuntimeData(LW2, Cls, Idx);
									RD2 && RD2->IsValid() && RD2->Handles.Num() > 0)
								{
									FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
										LW2, Cls, Idx, FFantisMaterialFinishQuad::Unpack(Packed2));
								}
							}
						}),
						FollowupDelay,
						false);
				}
			};
			FTimerHandle FirstHandle;
			W->GetTimerManager().SetTimer(
				FirstHandle,
				FTimerDelegate::CreateWeakLambda(this, [TryApplyLater]()
				{
					TryApplyLater(1.0f);
				}),
				0.25f,
				false);
		}
	}
#endif
}

int32 AFFMaterialFinishSubsystem::ReconcileSavedLightweightIndices()
{
	if (LightweightEntries.Items.Num() == 0)
	{
		return 0;
	}
	AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(GetWorld());
	if (!IsValid(LWSub))
	{
		return 0;
	}

	const auto& AllInstances = LWSub->GetAllLightweightBuildableInstances();
	TMap<UClass*, TSet<int32>> ClaimedByClass;
	TArray<bool> bExactMatched;
	bExactMatched.Init(false, LightweightEntries.Items.Num());

	// Pass 1: claim all entries whose saved RuntimeIndex already matches Location within exact tolerance.
	for (int32 i = 0; i < LightweightEntries.Items.Num(); ++i)
	{
		const FFFLightweightFinishEntry& Entry = LightweightEntries.Items[i];
		if (!IsValid(Entry.BuildableClass) || Entry.PackedFinishes == 0u)
		{
			continue;
		}
		const TArray<FRuntimeBuildableInstanceData>* Arr = AllInstances.Find(Entry.BuildableClass);
		if (!Arr || !Arr->IsValidIndex(Entry.RuntimeIndex) || !(*Arr)[Entry.RuntimeIndex].IsValid())
		{
			continue;
		}
		const FVector InstLoc = (*Arr)[Entry.RuntimeIndex].Transform.GetLocation();
		const FVector SavedLoc(Entry.Location);
		if (IsLightweightLocationWithinTolerance(
			SavedLoc.X, SavedLoc.Y, SavedLoc.Z,
			InstLoc.X, InstLoc.Y, InstLoc.Z,
			kLightweightMatchTolCm))
		{
			TSet<int32>& Claimed = ClaimedByClass.FindOrAdd(Entry.BuildableClass.Get());
			if (!Claimed.Contains(Entry.RuntimeIndex))
			{
				Claimed.Add(Entry.RuntimeIndex);
				bExactMatched[i] = true;
			}
		}
	}

	// Pass 2: re-index mismatched entries by transform proximity among unclaimed valid instances.
	int32 ReindexedCount = 0;
	for (int32 i = 0; i < LightweightEntries.Items.Num(); ++i)
	{
		if (bExactMatched[i])
		{
			continue;
		}
		FFFLightweightFinishEntry& Entry = LightweightEntries.Items[i];
		if (!IsValid(Entry.BuildableClass) || Entry.PackedFinishes == 0u)
		{
			continue;
		}
		const TArray<FRuntimeBuildableInstanceData>* Arr = AllInstances.Find(Entry.BuildableClass);
		if (!Arr || Arr->Num() == 0)
		{
			continue;
		}
		const FVector SavedLoc(Entry.Location);
		TSet<int32>& Claimed = ClaimedByClass.FindOrAdd(Entry.BuildableClass.Get());
		auto GetCandidate = [Arr](const int32 Idx, double& OutX, double& OutY, double& OutZ) -> bool
		{
			if (!Arr->IsValidIndex(Idx) || !(*Arr)[Idx].IsValid())
			{
				return false;
			}
			const FVector Loc = (*Arr)[Idx].Transform.GetLocation();
			OutX = Loc.X;
			OutY = Loc.Y;
			OutZ = Loc.Z;
			return true;
		};
		auto IsClaimed = [&Claimed](const int32 Idx) -> bool
		{
			return Claimed.Contains(Idx);
		};

		const int32 ResolvedIdx = ResolveLightweightIndexByProximity(
			Entry.RuntimeIndex,
			SavedLoc.X, SavedLoc.Y, SavedLoc.Z,
			Arr->Num(),
			GetCandidate,
			IsClaimed,
			kLightweightMatchTolCm,
			kLightweightReindexTolCm);

		if (ResolvedIdx != INDEX_NONE)
		{
			Claimed.Add(ResolvedIdx);
			if (ResolvedIdx != Entry.RuntimeIndex)
			{
				Entry.RuntimeIndex = ResolvedIdx;
				++ReindexedCount;
				if (HasAuthority())
				{
					LightweightEntries.MarkItemDirty(Entry);
				}
			}
		}
	}

	if (ReindexedCount > 0)
	{
		RebuildLookup();
		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFMaterialFinishSubsystem: Re-indexed %d shifted saved lightweight finish entr(ies) by transform proximity."),
			ReindexedCount);
		if (HasAuthority())
		{
			ForceNetUpdate();
		}
	}

	return ReindexedCount;
}

void AFFMaterialFinishSubsystem::ApplyAllSavedLightweightFinishes()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}
	AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(GetWorld());
	if (!IsValid(LWSub))
	{
		return;
	}
	ReconcileSavedLightweightIndices();
	int32 AppliedCount = 0;
	for (const FFFLightweightFinishEntry& Entry : LightweightEntries.Items)
	{
		if (!IsValid(Entry.BuildableClass) || Entry.RuntimeIndex == INDEX_NONE || Entry.PackedFinishes == 0u)
		{
			continue;
		}
		if (FRuntimeBuildableInstanceData* Data = FFantisMaterialFinishRuntime::SafeGetRuntimeData(LWSub, Entry.BuildableClass, Entry.RuntimeIndex))
		{
			if (Data->IsValid())
			{
				const FVector InstLoc = Data->Transform.GetLocation();
				const FVector SavedLoc(Entry.Location);
				if (!IsLightweightLocationWithinTolerance(
					SavedLoc.X, SavedLoc.Y, SavedLoc.Z,
					InstLoc.X, InstLoc.Y, InstLoc.Z,
					kLightweightReindexTolCm))
				{
					continue;
				}
				FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
					LWSub,
					Entry.BuildableClass,
					Entry.RuntimeIndex,
					FFantisMaterialFinishQuad::Unpack(Entry.PackedFinishes));
				++AppliedCount;
			}
		}
	}
	if (AppliedCount > 0)
	{
		UE_LOG(LogFantisFactory, Log, TEXT("AFFMaterialFinishSubsystem: Re-applied %d saved lightweight material finishes."), AppliedCount);
	}
#endif
}

void AFFMaterialFinishSubsystem::RebuildActorLookup()
{
	RebuildActorLookupExcluding(nullptr);
}

void AFFMaterialFinishSubsystem::RebuildActorLookupExcluding(const FFFActorFinishEntry* ExcludedEntry)
{
	ActorPtrToArrayIndex.Reset();
	ActorClassToEntryIndices.Reset();
	for (int32 i = 0; i < ActorEntries.Items.Num(); ++i)
	{
		const FFFActorFinishEntry& E = ActorEntries.Items[i];
		if (&E == ExcludedEntry)
		{
			continue;
		}
		if (IsValid(E.Actor))
		{
			ActorPtrToArrayIndex.Add(TWeakObjectPtr<const AFGBuildable>(E.Actor.Get()), i);
		}
		if (IsValid(E.BuildableClass))
		{
			ActorClassToEntryIndices.FindOrAdd(E.BuildableClass.Get()).Add(i);
		}
	}
}

AFGBuildable* AFFMaterialFinishSubsystem::FindLiveActorForEntry(const FFFActorFinishEntry& Entry) const
{
	if (IsValid(Entry.Actor) && !Entry.Actor->GetIsLightweightTemporary())
	{
		return Entry.Actor.Get();
	}
	UWorld* World = GetWorld();
	if (!IsValid(World) || !IsValid(Entry.BuildableClass))
	{
		return nullptr;
	}
	const FVector TargetLoc(Entry.Location);
	const double MaxDistSq = kActorFinishMatchTolCm * kActorFinishMatchTolCm;
	double BestDistSq = MaxDistSq;
	AFGBuildable* BestActor = nullptr;
	for (TActorIterator<AFGBuildable> It(World, Entry.BuildableClass); It; ++It)
	{
		AFGBuildable* Cand = *It;
		if (!IsValid(Cand) || Cand->GetIsLightweightTemporary() || Cand->GetClass() != Entry.BuildableClass)
		{
			continue;
		}
		const FVector CandLoc = Cand->GetActorLocation();
		const double DistSq = LightweightDistSquared(
			TargetLoc.X, TargetLoc.Y, TargetLoc.Z,
			CandLoc.X, CandLoc.Y, CandLoc.Z);
		if (DistSq <= BestDistSq)
		{
			BestDistSq = DistSq;
			BestActor = Cand;
		}
	}
	return BestActor;
}

void AFFMaterialFinishSubsystem::SetActorFinishPacked(AFGBuildable* Buildable, const uint32 NewPacked)
{
	if (!IsValid(Buildable) || Buildable->GetIsLightweightTemporary())
	{
		return;
	}
	if (NewPacked == 0u)
	{
		RemoveActorFinish(Buildable);
		return;
	}

	const TWeakObjectPtr<const AFGBuildable> WeakKey(Buildable);
	int32 FoundIdx = INDEX_NONE;
	if (const int32* PtrIdx = ActorPtrToArrayIndex.Find(WeakKey); PtrIdx && ActorEntries.Items.IsValidIndex(*PtrIdx))
	{
		FoundIdx = *PtrIdx;
	}
	else if (const TArray<int32>* Bucket = ActorClassToEntryIndices.Find(Buildable->GetClass()))
	{
		const FVector Loc = Buildable->GetActorLocation();
		for (const int32 Idx : *Bucket)
		{
			if (!ActorEntries.Items.IsValidIndex(Idx))
			{
				continue;
			}
			const FFFActorFinishEntry& E = ActorEntries.Items[Idx];
			const FVector EntryLoc(E.Location);
			if (IsLightweightLocationWithinTolerance(
				Loc.X, Loc.Y, Loc.Z,
				EntryLoc.X, EntryLoc.Y, EntryLoc.Z,
				kActorFinishMatchTolCm))
			{
				FoundIdx = Idx;
				break;
			}
		}
	}

	const uint8 bStockVanilla =
		!FFantisMaterialFinishRuntime::HasActiveVanillaPaintOrFinish(Buildable, Buildable->GetCustomizationData_Native())
			? 1
			: 0;

	if (FoundIdx != INDEX_NONE)
	{
		FFFActorFinishEntry& Item = ActorEntries.Items[FoundIdx];
		const FVector Loc = Buildable->GetActorLocation();
		const bool bDirty = (Item.Actor.Get() != Buildable)
			|| (Item.BuildableClass != Buildable->GetClass())
			|| (Item.PackedFinishes != NewPacked)
			|| (Item.bStockVanillaPaint != bStockVanilla)
			|| !IsLightweightLocationWithinTolerance(Loc.X, Loc.Y, Loc.Z, Item.Location.X, Item.Location.Y, Item.Location.Z, 0.5);
		Item.Actor = Buildable;
		Item.BuildableClass = Buildable->GetClass();
		Item.Location = Loc;
		Item.PackedFinishes = NewPacked;
		Item.bStockVanillaPaint = bStockVanilla;
		ActorPtrToArrayIndex.Add(WeakKey, FoundIdx);
		if (bDirty)
		{
			ActorEntries.MarkItemDirty(Item);
			if (HasAuthority())
			{
				FlushNetDormancy();
				ForceNetUpdate();
			}
		}
	}
	else
	{
		FFFActorFinishEntry& Added = ActorEntries.Items.AddDefaulted_GetRef();
		Added.Actor = Buildable;
		Added.BuildableClass = Buildable->GetClass();
		Added.Location = Buildable->GetActorLocation();
		Added.PackedFinishes = NewPacked;
		Added.bStockVanillaPaint = bStockVanilla;
		const int32 NewIdx = ActorEntries.Items.Num() - 1;
		ActorPtrToArrayIndex.Add(WeakKey, NewIdx);
		ActorClassToEntryIndices.FindOrAdd(Buildable->GetClass()).Add(NewIdx);
		ActorEntries.MarkItemDirty(Added);
		if (HasAuthority())
		{
			FlushNetDormancy();
			ForceNetUpdate();
		}
	}
}

void AFFMaterialFinishSubsystem::RefreshActorVanillaPaintFlag(AFGBuildable* Buildable)
{
	if (!HasAuthority() || !IsValid(Buildable) || Buildable->GetIsLightweightTemporary())
	{
		return;
	}
	const TWeakObjectPtr<const AFGBuildable> WeakKey(Buildable);
	int32 FoundIdx = INDEX_NONE;
	if (const int32* PtrIdx = ActorPtrToArrayIndex.Find(WeakKey); PtrIdx && ActorEntries.Items.IsValidIndex(*PtrIdx))
	{
		FoundIdx = *PtrIdx;
	}
	else if (const TArray<int32>* Bucket = ActorClassToEntryIndices.Find(Buildable->GetClass()))
	{
		const FVector Loc = Buildable->GetActorLocation();
		for (const int32 Idx : *Bucket)
		{
			if (!ActorEntries.Items.IsValidIndex(Idx))
			{
				continue;
			}
			const FFFActorFinishEntry& E = ActorEntries.Items[Idx];
			const FVector EntryLoc(E.Location);
			if (IsLightweightLocationWithinTolerance(
				Loc.X, Loc.Y, Loc.Z,
				EntryLoc.X, EntryLoc.Y, EntryLoc.Z,
				kActorFinishMatchTolCm))
			{
				FoundIdx = Idx;
				break;
			}
		}
	}
	if (FoundIdx == INDEX_NONE)
	{
		return;
	}
	FFFActorFinishEntry& Item = ActorEntries.Items[FoundIdx];
	const uint8 bStockVanilla =
		!FFantisMaterialFinishRuntime::HasActiveVanillaPaintOrFinish(Buildable, Buildable->GetCustomizationData_Native())
			? 1
			: 0;
	if (Item.bStockVanillaPaint != bStockVanilla)
	{
		Item.bStockVanillaPaint = bStockVanilla;
		ActorEntries.MarkItemDirty(Item);
		FlushNetDormancy();
		ForceNetUpdate();
	}
}

void AFFMaterialFinishSubsystem::RemoveActorFinish(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return;
	}
	const TWeakObjectPtr<const AFGBuildable> WeakKey(Buildable);
	int32 FoundIdx = INDEX_NONE;
	if (const int32* PtrIdx = ActorPtrToArrayIndex.Find(WeakKey); PtrIdx && ActorEntries.Items.IsValidIndex(*PtrIdx))
	{
		FoundIdx = *PtrIdx;
	}
	else if (const TArray<int32>* Bucket = ActorClassToEntryIndices.Find(Buildable->GetClass()))
	{
		const FVector Loc = Buildable->GetActorLocation();
		for (const int32 Idx : *Bucket)
		{
			if (!ActorEntries.Items.IsValidIndex(Idx))
			{
				continue;
			}
			const FFFActorFinishEntry& E = ActorEntries.Items[Idx];
			const FVector EntryLoc(E.Location);
			if (IsLightweightLocationWithinTolerance(
				Loc.X, Loc.Y, Loc.Z,
				EntryLoc.X, EntryLoc.Y, EntryLoc.Z,
				kActorFinishMatchTolCm))
			{
				FoundIdx = Idx;
				break;
			}
		}
	}

	if (FoundIdx == INDEX_NONE)
	{
		return;
	}
	ActorEntries.Items.RemoveAtSwap(FoundIdx);
	ActorEntries.MarkArrayDirty();
	RebuildActorLookup();
	if (HasAuthority())
	{
		FlushNetDormancy();
		ForceNetUpdate();
	}
}

uint32 AFFMaterialFinishSubsystem::GetActorPackedFinishes(const AFGBuildable* Buildable) const
{
	if (!IsValid(Buildable) || Buildable->GetIsLightweightTemporary())
	{
		return 0u;
	}
	const TWeakObjectPtr<const AFGBuildable> WeakKey(Buildable);
	if (const int32* PtrIdx = ActorPtrToArrayIndex.Find(WeakKey); PtrIdx && ActorEntries.Items.IsValidIndex(*PtrIdx))
	{
		return ActorEntries.Items[*PtrIdx].PackedFinishes;
	}
	if (const TArray<int32>* Bucket = ActorClassToEntryIndices.Find(Buildable->GetClass()))
	{
		const FVector Loc = Buildable->GetActorLocation();
		for (const int32 Idx : *Bucket)
		{
			if (!ActorEntries.Items.IsValidIndex(Idx))
			{
				continue;
			}
			const FFFActorFinishEntry& E = ActorEntries.Items[Idx];
			const FVector EntryLoc(E.Location);
			if (IsLightweightLocationWithinTolerance(
				Loc.X, Loc.Y, Loc.Z,
				EntryLoc.X, EntryLoc.Y, EntryLoc.Z,
				kActorFinishMatchTolCm))
			{
				return E.PackedFinishes;
			}
		}
	}
	return 0u;
}

bool AFFMaterialFinishSubsystem::ShouldNeutralizeActorVanillaPaint(const AFGBuildable* Buildable) const
{
	if (!IsValid(Buildable) || Buildable->GetIsLightweightTemporary())
	{
		return false;
	}
	const TWeakObjectPtr<const AFGBuildable> WeakKey(Buildable);
	if (const int32* PtrIdx = ActorPtrToArrayIndex.Find(WeakKey); PtrIdx && ActorEntries.Items.IsValidIndex(*PtrIdx))
	{
		const FFFActorFinishEntry& E = ActorEntries.Items[*PtrIdx];
		return E.PackedFinishes != 0u && E.bStockVanillaPaint != 0;
	}
	if (const TArray<int32>* Bucket = ActorClassToEntryIndices.Find(Buildable->GetClass()))
	{
		const FVector Loc = Buildable->GetActorLocation();
		for (const int32 Idx : *Bucket)
		{
			if (!ActorEntries.Items.IsValidIndex(Idx))
			{
				continue;
			}
			const FFFActorFinishEntry& E = ActorEntries.Items[Idx];
			const FVector EntryLoc(E.Location);
			if (IsLightweightLocationWithinTolerance(
				Loc.X, Loc.Y, Loc.Z,
				EntryLoc.X, EntryLoc.Y, EntryLoc.Z,
				kActorFinishMatchTolCm))
			{
				return E.PackedFinishes != 0u && E.bStockVanillaPaint != 0;
			}
		}
	}
	return false;
}

void AFFMaterialFinishSubsystem::HandleReplicatedActorChange(
	const FFFActorFinishEntry& Entry,
	const bool bRemoved)
{
	if (bRemoved)
	{
		RebuildActorLookupExcluding(&Entry);
		if (UWorld* W = GetWorld())
		{
			TWeakObjectPtr<AFGBuildable> WeakActor(Entry.Actor.Get());
			const TSubclassOf<AFGBuildable> Cls = Entry.BuildableClass;
			const FVector Loc(Entry.Location);
			FTimerHandle TmpHandle;
			W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, WeakActor, Cls, Loc]()
			{
				RebuildActorLookup();
#if !UE_SERVER
				if (IsRunningDedicatedServer())
				{
					return;
				}
				AFGBuildable* LiveActor = WeakActor.Get();
				if (!IsValid(LiveActor) && IsValid(Cls))
				{
					FFFActorFinishEntry LookupEntry;
					LookupEntry.BuildableClass = Cls;
					LookupEntry.Location = Loc;
					LiveActor = FindLiveActorForEntry(LookupEntry);
				}
				if (IsValid(LiveActor))
				{
					FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(LiveActor);
					if (GetActorPackedFinishes(LiveActor) == 0u)
					{
						FFantisMaterialFinishRuntime::ApplyActorFinishes(
							LiveActor, FFantisMaterialFinishQuad{}, /*bNeutralizePreviewPaint=*/false, /*bForceRefreshCustomData=*/true);
						if (AFGBuildablePipeline* Pipe = Cast<AFGBuildablePipeline>(LiveActor))
						{
							ScheduleFlowIndicatorFinishSync(Pipe);
						}
					}
				}
#else
				(void)WeakActor;
				(void)Cls;
				(void)Loc;
#endif
			}));
		}
		return;
	}

	RebuildActorLookup();
#if !UE_SERVER
	if (!IsRunningDedicatedServer() && Entry.PackedFinishes != 0u)
	{
		if (AFGBuildable* LiveActor = FindLiveActorForEntry(Entry); IsValid(LiveActor))
		{
			FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(LiveActor);
			FFantisMaterialFinishRuntime::ApplyActorFinishes(
				LiveActor, FFantisMaterialFinishQuad::Unpack(Entry.PackedFinishes));
			if (AFGBuildablePipeline* Pipe = Cast<AFGBuildablePipeline>(LiveActor))
			{
				ScheduleFlowIndicatorFinishSync(Pipe);
			}
			UE_LOG(LogFantisFactory, Log,
				TEXT("FantisMaterialFinishes[ClientRep]: Applied Packed=0x%08X to '%s'."),
				Entry.PackedFinishes,
				*LiveActor->GetClass()->GetName());
		}
		else if (UWorld* W = GetWorld(); IsValid(W))
		{
			// Dedicated Server client join: ActorEntries can replicate before distant/dormant buildable actors
			// finish streaming in. Schedule bounded retries at 0.25s and 1.25s.
			TWeakObjectPtr<AFGBuildable> WeakActor(Entry.Actor.Get());
			const TSubclassOf<AFGBuildable> Cls = Entry.BuildableClass;
			const FVector Loc(Entry.Location);
			auto TryApplyActorLater = [this, WeakActor, Cls, Loc](const float FollowupDelay)
			{
				UWorld* CurWorld = GetWorld();
				if (!IsValid(CurWorld))
				{
					return;
				}
				AFGBuildable* LiveActor = WeakActor.Get();
				if (!IsValid(LiveActor) && IsValid(Cls))
				{
					FFFActorFinishEntry LookupEntry;
					LookupEntry.BuildableClass = Cls;
					LookupEntry.Location = Loc;
					LiveActor = FindLiveActorForEntry(LookupEntry);
				}
				if (IsValid(LiveActor))
				{
					const uint32 CurrentPacked = GetActorPackedFinishes(LiveActor);
					if (CurrentPacked != 0u)
					{
						FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(LiveActor);
						FFantisMaterialFinishRuntime::ApplyActorFinishes(
							LiveActor, FFantisMaterialFinishQuad::Unpack(CurrentPacked));
						if (AFGBuildablePipeline* Pipe = Cast<AFGBuildablePipeline>(LiveActor))
						{
							ScheduleFlowIndicatorFinishSync(Pipe);
						}
						UE_LOG(LogFantisFactory, Log,
							TEXT("FantisMaterialFinishes[ClientRep]: Applied Packed=0x%08X to '%s'."),
							CurrentPacked,
							*LiveActor->GetClass()->GetName());
					}
				}
				else if (FollowupDelay > 0.0f)
				{
					FTimerHandle SecondHandle;
					CurWorld->GetTimerManager().SetTimer(
						SecondHandle,
						FTimerDelegate::CreateWeakLambda(this, [this, WeakActor, Cls, Loc]()
						{
							AFGBuildable* LiveActor2 = WeakActor.Get();
							if (!IsValid(LiveActor2) && IsValid(Cls))
							{
								FFFActorFinishEntry LookupEntry;
								LookupEntry.BuildableClass = Cls;
								LookupEntry.Location = Loc;
								LiveActor2 = FindLiveActorForEntry(LookupEntry);
							}
							if (IsValid(LiveActor2))
							{
								const uint32 Packed2 = GetActorPackedFinishes(LiveActor2);
								if (Packed2 != 0u)
								{
									FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(LiveActor2);
									FFantisMaterialFinishRuntime::ApplyActorFinishes(
										LiveActor2, FFantisMaterialFinishQuad::Unpack(Packed2));
									if (AFGBuildablePipeline* Pipe = Cast<AFGBuildablePipeline>(LiveActor2))
									{
										ScheduleFlowIndicatorFinishSync(Pipe);
									}
									UE_LOG(LogFantisFactory, Log,
										TEXT("FantisMaterialFinishes[ClientRep]: Applied Packed=0x%08X to '%s'."),
										Packed2,
										*LiveActor2->GetClass()->GetName());
								}
							}
						}),
						FollowupDelay,
						false);
				}
			};
			FTimerHandle FirstHandle;
			W->GetTimerManager().SetTimer(
				FirstHandle,
				FTimerDelegate::CreateWeakLambda(this, [TryApplyActorLater]()
				{
					TryApplyActorLater(1.0f);
				}),
				0.25f,
				false);
		}
	}
#endif
}

void AFFMaterialFinishSubsystem::SyncAllSavedActorFinishesOnServer()
{
	if (!HasAuthority())
	{
		return;
	}
	UWorld* W = GetWorld();
	if (!IsValid(W) || !W->IsGameWorld())
	{
		return;
	}
	for (TActorIterator<AFGBuildable> It(W); It; ++It)
	{
		AFGBuildable* Buildable = *It;
		if (!IsValid(Buildable) || Buildable->GetIsLightweightTemporary())
		{
			continue;
		}
		if (UFFMaterialFinishComponent* Comp = FindFinishComponent(Buildable); IsValid(Comp) && Comp->PackedFinishes != 0u)
		{
			SetActorFinishPacked(Buildable, Comp->PackedFinishes);
			if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Buildable))
			{
				if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
				{
					SetActorFinishPacked(FlowInd, Comp->PackedFinishes);
				}
			}
		}
	}
	UE_LOG(LogFantisFactory, Log,
		TEXT("AFFMaterialFinishSubsystem: Synced %d full-actor finishes to replicated ActorEntries."),
		ActorEntries.Items.Num());
}

void AFFMaterialFinishSubsystem::ApplyAllReplicatedActorFinishesOnClient()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}
	RebuildActorLookup();
	int32 AppliedCount = 0;
	for (const FFFActorFinishEntry& Entry : ActorEntries.Items)
	{
		if (Entry.PackedFinishes == 0u)
		{
			continue;
		}
		if (AFGBuildable* LiveActor = FindLiveActorForEntry(Entry); IsValid(LiveActor))
		{
			FFantisMaterialFinishRuntime::ApplyActorFinishes(
				LiveActor, FFantisMaterialFinishQuad::Unpack(Entry.PackedFinishes));
			if (AFGBuildablePipeline* Pipe = Cast<AFGBuildablePipeline>(LiveActor))
			{
				ScheduleFlowIndicatorFinishSync(Pipe);
			}
			++AppliedCount;
		}
	}
	if (AppliedCount > 0)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("AFFMaterialFinishSubsystem: Applied %d replicated full-actor finishes on client."),
			AppliedCount);
	}
#endif
}

// ============================================================================
// 6. FFantisMaterialFinishRuntime — Descriptors, Schematics & Bitmasks
// ============================================================================

void FFantisMaterialFinishRuntime::ConfigureDescriptorsAndSchematics()
{
	UClass* CCSkinCls = LoadClassAndKeep(kCCSkinCategoryPath);

	// Collect all 48 SkinDesc classes via static list
	GAllFinishSkinClasses = {
		USkin_FF_Finish_ResetAll::StaticClass(),
		USkin_FF_Wood_Reset::StaticClass(),
		USkin_FF_Wood_WarmOak::StaticClass(),
		USkin_FF_Wood_TimberPlanks::StaticClass(),
		USkin_FF_Wood_Mahogany::StaticClass(),
		USkin_FF_Wood_GoldenPine::StaticClass(),
		USkin_FF_Wood_SilverMaple::StaticClass(),
		USkin_FF_Wood_Redwood::StaticClass(),
		USkin_FF_Wood_PaleBirch::StaticClass(),
		USkin_FF_Wood_SmokedEbony::StaticClass(),
		USkin_FF_Wood_Driftwood::StaticClass(),
		USkin_FF_Stone_Reset::StaticClass(),
		USkin_FF_Stone_DressedLimestone::StaticClass(),
		USkin_FF_Stone_DarkBasalt::StaticClass(),
		USkin_FF_Stone_RoughFieldstone::StaticClass(),
		USkin_FF_Stone_CastleBrick::StaticClass(),
		USkin_FF_Stone_Cobblestone::StaticClass(),
		USkin_FF_Stone_SlateShingles::StaticClass(),
		USkin_FF_Stone_BurnishedMarble::StaticClass(),
		USkin_FF_Stone_Sandstone::StaticClass(),
		USkin_FF_Stone_RedGranite::StaticClass(),
		USkin_FF_Stone_BlueSlate::StaticClass(),
		USkin_FF_Stone_MossyStone::StaticClass(),
		USkin_FF_Stone_ObsidianAshlar::StaticClass(),
		USkin_FF_PrimaryMetal_Reset::StaticClass(),
		USkin_FF_PrimaryMetal_WroughtIron::StaticClass(),
		USkin_FF_PrimaryMetal_AntiqueBrass::StaticClass(),
		USkin_FF_PrimaryMetal_HammeredCopper::StaticClass(),
		USkin_FF_PrimaryMetal_VerdigrisPatina::StaticClass(),
		USkin_FF_PrimaryMetal_MithrilSteel::StaticClass(),
		USkin_FF_PrimaryMetal_SunGold::StaticClass(),
		USkin_FF_PrimaryMetal_ForgedBronze::StaticClass(),
		USkin_FF_PrimaryMetal_AgedPewter::StaticClass(),
		USkin_FF_PrimaryMetal_BluedSteel::StaticClass(),
		USkin_FF_PrimaryMetal_Damascus::StaticClass(),
		USkin_FF_PrimaryMetal_Orichalcum::StaticClass(),
		USkin_FF_AccentMetal_Reset::StaticClass(),
		USkin_FF_AccentMetal_WroughtIron::StaticClass(),
		USkin_FF_AccentMetal_AntiqueBrass::StaticClass(),
		USkin_FF_AccentMetal_HammeredCopper::StaticClass(),
		USkin_FF_AccentMetal_VerdigrisPatina::StaticClass(),
		USkin_FF_AccentMetal_MithrilSteel::StaticClass(),
		USkin_FF_AccentMetal_SunGold::StaticClass(),
		USkin_FF_AccentMetal_ForgedBronze::StaticClass(),
		USkin_FF_AccentMetal_AgedPewter::StaticClass(),
		USkin_FF_AccentMetal_BluedSteel::StaticClass(),
		USkin_FF_AccentMetal_Damascus::StaticClass(),
		USkin_FF_AccentMetal_Orichalcum::StaticClass(),
	};

	// Configure every SkinDesc CDO (category = CC_Skin, icons from FantisFactoryIcons)
	for (TSubclassOf<UFFMaterialFinishSkinDesc> SkinCls : GAllFinishSkinClasses)
	{
		UFFMaterialFinishSkinDesc* CDO = SkinCls ? Cast<UFFMaterialFinishSkinDesc>(SkinCls->GetDefaultObject()) : nullptr;
		if (!IsValid(CDO)) continue;
		if (IsValid(CCSkinCls))
		{
			CDO->mCategory = CCSkinCls;
		}
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && !CDO->IconSlug.IsEmpty())
		{
			const FString SmallPath = FString::Printf(
				TEXT("/FantisFactoryIcons/Shop/Icons/Finishes/T_Icon_CustFinish_%s_256.T_Icon_CustFinish_%s_256"),
				*CDO->IconSlug, *CDO->IconSlug);
			const FString BigPath = FString::Printf(
				TEXT("/FantisFactoryIcons/Shop/Icons/Finishes/T_Icon_CustFinish_%s_512.T_Icon_CustFinish_%s_512"),
				*CDO->IconSlug, *CDO->IconSlug);
			if (UTexture2D* SmallTex = LoadIconAndKeep(SmallPath))
			{
				CDO->mSmallIcon = SmallTex;
			}
			if (UTexture2D* BigTex = LoadIconAndKeep(BigPath))
			{
				CDO->mPersistentBigIcon = BigTex;
				CDO->mIcon = BigTex;
			}
		}
#endif
		FFantisFactoryModule::KeepAssetAlive(CDO);
	}

	// Subcategory icons
#if !UE_SERVER
	if (!IsRunningDedicatedServer())
	{
		auto SetCatIcon = [](UFGCategory* CatCDO, const TCHAR* IconSlug)
		{
			if (!IsValid(CatCDO)) return;
			const FString Path = FString::Printf(
				TEXT("/FantisFactoryIcons/Shop/Icons/Finishes/T_Icon_CSC_Finishes_%s_256.T_Icon_CSC_Finishes_%s_256"),
				IconSlug, IconSlug);
			if (UTexture2D* Tex = LoadIconAndKeep(Path))
			{
				CatCDO->mCategoryIcon.SetResourceObject(Tex);
				CatCDO->mCategoryIcon.ImageSize = FVector2D(64.0, 64.0);
			}
			FFantisFactoryModule::KeepAssetAlive(CatCDO);
		};
		SetCatIcon(GetMutableDefault<UCSC_FF_Finishes_Wood>(), TEXT("Wood"));
		SetCatIcon(GetMutableDefault<UCSC_FF_Finishes_Stone>(), TEXT("Stone"));
		SetCatIcon(GetMutableDefault<UCSC_FF_Finishes_PrimaryMetal>(), TEXT("PrimaryMetal"));
		SetCatIcon(GetMutableDefault<UCSC_FF_Finishes_AccentMetal>(), TEXT("AccentMetal"));
		SetCatIcon(GetMutableDefault<USC_RSS_FF_MaterialFinishes>(), TEXT("Wood"));
	}
#endif

	// Populate the 15 bitmask UFFSkinActorData classes so native Build Gun hover checks match channel masks
	for (uint8 Mask = 1; Mask <= 15; ++Mask)
	{
		TSubclassOf<UFFSkinActorDataBase> DataCls = GetBitmaskSkinDataClass(Mask);
		UFFSkinActorDataBase* DataCDO = DataCls ? Cast<UFFSkinActorDataBase>(DataCls->GetDefaultObject()) : nullptr;
		if (!IsValid(DataCDO)) continue;

		DataCDO->mSkinToComponentGroupData.Reset();
		for (TSubclassOf<UFFMaterialFinishSkinDesc> SkinCls : GAllFinishSkinClasses)
		{
			const UFFMaterialFinishSkinDesc* SkinCDO = SkinCls ? Cast<UFFMaterialFinishSkinDesc>(SkinCls->GetDefaultObject()) : nullptr;
			if (!IsValid(SkinCDO)) continue;
			if (IsFinishValidForMask(Mask, SkinCDO->GetChannelEnum(), SkinCDO->bIsResetAll))
			{
				DataCDO->mSkinToComponentGroupData.Add(SkinCls, FFactorySkinComponentGroup{});
			}
		}
		FFantisFactoryModule::KeepAssetAlive(DataCDO);
	}

	// Configure the 7 Schematics (1 free starter + 6 AWESOME Shop packs)
	UClass* UnlockRecipeCls = LoadClassAndKeep(kUnlockRecipeBPPath);
	if (!IsValid(UnlockRecipeCls))
	{
		UnlockRecipeCls = UFGUnlockRecipe::StaticClass();
	}
	TSubclassOf<UFGItemDescriptor> CouponCls = LoadClassAndKeep(kCouponDescPath);
	UClass* CustomizerShopCat = LoadClassAndKeep(kShopCustomizerCatPath);

	auto WireFinishSchematic = [&](
		UFGSchematic* SchemCDO,
		const bool bIsShopPack,
		const int32 CouponCost,
		const TCHAR* IconSlug,
		std::initializer_list<TSubclassOf<UFGRecipe>> Recipes)
	{
		if (!IsValid(SchemCDO)) return;
		SchemCDO->mType = bIsShopPack ? ESchematicType::EST_ResourceSink : ESchematicType::EST_Custom;
		SchemCDO->mTechTier = 0;
		SchemCDO->mCost.Empty();
		if (bIsShopPack && CouponCls)
		{
			SchemCDO->mCost.Add(FItemAmount(CouponCls, CouponCost));
		}
		if (bIsShopPack)
		{
			if (IsValid(CustomizerShopCat))
			{
				SchemCDO->mSchematicCategory = CustomizerShopCat;
			}
			SchemCDO->mSubCategories.Reset();
			SchemCDO->mSubCategories.AddUnique(USC_RSS_FF_MaterialFinishes::StaticClass());
		}

		UFGUnlockRecipe* UnlockObj = nullptr;
		if (SchemCDO->mUnlocks.Num() == 1 && IsValid(SchemCDO->mUnlocks[0]) && SchemCDO->mUnlocks[0]->IsA(UnlockRecipeCls))
		{
			UnlockObj = Cast<UFGUnlockRecipe>(SchemCDO->mUnlocks[0]);
		}
		else
		{
			UnlockObj = NewObject<UFGUnlockRecipe>(SchemCDO, UnlockRecipeCls);
		}
		if (IsValid(UnlockObj))
		{
			FFantisFactoryModule::KeepAssetAlive(UnlockObj);
			UnlockObj->mRecipes.Reset();
			for (const TSubclassOf<UFGRecipe>& R : Recipes)
			{
				if (R)
				{
					UnlockObj->mRecipes.AddUnique(R);
					if (R->IsChildOf(UFGCustomizationRecipe::StaticClass()))
					{
						TSubclassOf<UFGFactoryCustomizationDescriptor> DescCls =
							UFGCustomizationRecipe::GetCustomizationDescriptor(TSubclassOf<UFGCustomizationRecipe>(R.Get()));
						if (DescCls && DescCls->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
						{
							GSkinToRecipeClass.Add(TSubclassOf<UFFMaterialFinishSkinDesc>(DescCls.Get()), R);
						}
					}
				}
			}
			SchemCDO->mUnlocks.Reset();
			SchemCDO->mUnlocks.Add(UnlockObj);
		}

#if WITH_EDITORONLY_DATA
		SchemCDO->mIncludeInBuilds = EIncludeInBuilds::IIB_PublicBuilds;
#endif
#if !UE_SERVER
		if (!IsRunningDedicatedServer() && IconSlug && *IconSlug)
		{
			const FString BigPath = FString::Printf(
				TEXT("/FantisFactoryIcons/Shop/Icons/Finishes/T_Icon_Shop_Finishes_%s_512.T_Icon_Shop_Finishes_%s_512"),
				IconSlug, IconSlug);
			const FString SmallPath = FString::Printf(
				TEXT("/FantisFactoryIcons/Shop/Icons/Finishes/T_Icon_Shop_Finishes_%s_256.T_Icon_Shop_Finishes_%s_256"),
				IconSlug, IconSlug);
			if (UTexture2D* BigTex = LoadIconAndKeep(BigPath))
			{
				SchemCDO->mSchematicIcon.SetResourceObject(BigTex);
				SchemCDO->mSchematicIcon.ImageSize = FVector2D(256.0, 256.0);
			}
			if (UTexture2D* SmallTex = LoadIconAndKeep(SmallPath))
			{
				SchemCDO->mSmallSchematicIcon = SmallTex;
			}
		}
#endif
		FFantisFactoryModule::KeepAssetAlive(SchemCDO);
	};

	GSkinToRecipeClass.Reset();

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_CustomizerFinishes_Starter>(), false, 0, TEXT("Timber1"),
		{
			URecipe_FF_Finish_ResetAll::StaticClass(),
			URecipe_FF_Wood_Reset::StaticClass(),
			URecipe_FF_Stone_Reset::StaticClass(),
			URecipe_FF_PrimaryMetal_Reset::StaticClass(),
			URecipe_FF_AccentMetal_Reset::StaticClass(),
			URecipe_FF_Wood_WarmOak::StaticClass(),
			URecipe_FF_Stone_DressedLimestone::StaticClass(),
			URecipe_FF_PrimaryMetal_WroughtIron::StaticClass(),
			URecipe_FF_AccentMetal_AntiqueBrass::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Timber1>(), true, 2, TEXT("Timber1"),
		{
			URecipe_FF_Wood_TimberPlanks::StaticClass(),
			URecipe_FF_Wood_GoldenPine::StaticClass(),
			URecipe_FF_Wood_SilverMaple::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Timber2>(), true, 4, TEXT("Timber2"),
		{
			URecipe_FF_Wood_Redwood::StaticClass(),
			URecipe_FF_Wood_Mahogany::StaticClass(),
			URecipe_FF_Wood_PaleBirch::StaticClass(),
			URecipe_FF_Wood_SmokedEbony::StaticClass(),
			URecipe_FF_Wood_Driftwood::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Stone1>(), true, 2, TEXT("Stone1"),
		{
			URecipe_FF_Stone_DarkBasalt::StaticClass(),
			URecipe_FF_Stone_RoughFieldstone::StaticClass(),
			URecipe_FF_Stone_CastleBrick::StaticClass(),
			URecipe_FF_Stone_Cobblestone::StaticClass(),
			URecipe_FF_Stone_SlateShingles::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Stone2>(), true, 4, TEXT("Stone2"),
		{
			URecipe_FF_Stone_BurnishedMarble::StaticClass(),
			URecipe_FF_Stone_Sandstone::StaticClass(),
			URecipe_FF_Stone_RedGranite::StaticClass(),
			URecipe_FF_Stone_BlueSlate::StaticClass(),
			URecipe_FF_Stone_MossyStone::StaticClass(),
			URecipe_FF_Stone_ObsidianAshlar::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Metal1>(), true, 3, TEXT("Metal1"),
		{
			URecipe_FF_AccentMetal_WroughtIron::StaticClass(),
			URecipe_FF_PrimaryMetal_AntiqueBrass::StaticClass(),
			URecipe_FF_PrimaryMetal_HammeredCopper::StaticClass(),
			URecipe_FF_AccentMetal_HammeredCopper::StaticClass(),
			URecipe_FF_PrimaryMetal_ForgedBronze::StaticClass(),
			URecipe_FF_AccentMetal_ForgedBronze::StaticClass(),
			URecipe_FF_PrimaryMetal_AgedPewter::StaticClass(),
			URecipe_FF_AccentMetal_AgedPewter::StaticClass(),
		});

	WireFinishSchematic(
		GetMutableDefault<USchematic_FF_Shop_Finishes_Metal2>(), true, 5, TEXT("Metal2"),
		{
			URecipe_FF_PrimaryMetal_VerdigrisPatina::StaticClass(),
			URecipe_FF_AccentMetal_VerdigrisPatina::StaticClass(),
			URecipe_FF_PrimaryMetal_MithrilSteel::StaticClass(),
			URecipe_FF_AccentMetal_MithrilSteel::StaticClass(),
			URecipe_FF_PrimaryMetal_BluedSteel::StaticClass(),
			URecipe_FF_AccentMetal_BluedSteel::StaticClass(),
			URecipe_FF_PrimaryMetal_Damascus::StaticClass(),
			URecipe_FF_AccentMetal_Damascus::StaticClass(),
			URecipe_FF_PrimaryMetal_Orichalcum::StaticClass(),
			URecipe_FF_AccentMetal_Orichalcum::StaticClass(),
			URecipe_FF_PrimaryMetal_SunGold::StaticClass(),
			URecipe_FF_AccentMetal_SunGold::StaticClass(),
		});

	UE_LOG(LogFantisFactory, Log,
		TEXT("FantisMaterialFinishes: Configured %d finish descriptors/recipes, 15 bitmask SkinActorData classes, and 7 schematics."),
		GAllFinishSkinClasses.Num());
}

bool FFantisMaterialFinishRuntime::AssignSkinDataForMask(UClass* Cls, AFGBuildable* CDO, const uint8 Mask)
{
	if (!IsValid(Cls) || !IsValid(CDO) || Mask == ChannelMask_None)
	{
		return false;
	}

	if (!CDO->mFactorySkinClass)
	{
		CDO->mFactorySkinClass = GetBitmaskSkinDataClass(Mask);
		return CDO->mFactorySkinClass != nullptr;
	}

	if (CDO->mFactorySkinClass->IsChildOf(UFFSkinActorDataBase::StaticClass()))
	{
		TSubclassOf<UFFSkinActorDataBase> Desired = GetBitmaskSkinDataClass(Mask);
		if (Desired && CDO->mFactorySkinClass != Desired)
		{
			CDO->mFactorySkinClass = Desired;
			return true;
		}
		return false;
	}

	if (UFGFactorySkinActorData* ExistingSkinData = Cast<UFGFactorySkinActorData>(CDO->mFactorySkinClass->GetDefaultObject()))
	{
		bool bAddedAny = false;
		for (TSubclassOf<UFFMaterialFinishSkinDesc> SkinCls : GAllFinishSkinClasses)
		{
			const UFFMaterialFinishSkinDesc* SkinCDO = SkinCls ? Cast<UFFMaterialFinishSkinDesc>(SkinCls->GetDefaultObject()) : nullptr;
			if (IsValid(SkinCDO) && IsFinishValidForMask(Mask, SkinCDO->GetChannelEnum(), SkinCDO->bIsResetAll))
			{
				if (!ExistingSkinData->mSkinToComponentGroupData.Contains(SkinCls))
				{
					ExistingSkinData->mSkinToComponentGroupData.FindOrAdd(SkinCls);
					bAddedAny = true;
				}
			}
		}
		FFantisFactoryModule::KeepAssetAlive(ExistingSkinData);
		return bAddedAny;
	}
	return false;
}

bool FFantisMaterialFinishRuntime::EnsureSkinActorDataAssignedForClass(UClass* Cls)
{
	if (!IsValid(Cls) || !Cls->IsChildOf(AFGBuildable::StaticClass()) || Cls->HasAnyClassFlags(CLASS_Abstract))
	{
		return false;
	}
	if (Cls->GetName().StartsWith(TEXT("SKEL_")) || Cls->GetName().StartsWith(TEXT("REINST_")))
	{
		return false;
	}
	AFGBuildable* CDO = Cast<AFGBuildable>(Cls->GetDefaultObject(false));
	if (!IsValid(CDO))
	{
		return false;
	}
	if (const uint8* Cached = GBuildableChannelMasks.Find(Cls); Cached && *Cached != ChannelMask_None && CDO->mFactorySkinClass != nullptr)
	{
		return false;
	}

	const uint8 Mask = DetectChannelsForBuildableClass(Cls);
	if (Mask == ChannelMask_None)
	{
		return false;
	}

	return AssignSkinDataForMask(Cls, CDO, Mask);
}

uint8 FFantisMaterialFinishRuntime::SyncSkinClassForLiveActor(AFGBuildable* Actor)
{
	if (!IsValid(Actor))
	{
		return ChannelMask_None;
	}
	UClass* Cls = Actor->GetClass();
	if (!IsValid(Cls) || Cls->HasAnyClassFlags(CLASS_Abstract))
	{
		return ChannelMask_None;
	}
	AFGBuildable* CDO = Cast<AFGBuildable>(Cls->GetDefaultObject(false));
	if (!IsValid(CDO))
	{
		return ChannelMask_None;
	}

	const uint8 ClassMask = DetectChannelsForBuildableClass(Cls);
	const uint8 LiveMask = DetectChannelsFromLiveActor(Actor);
	const uint8 CombinedMask = ClassMask | LiveMask;

	if (CombinedMask != ChannelMask_None)
	{
		if (CombinedMask != ClassMask || !CDO->mFactorySkinClass)
		{
			GBuildableChannelMasks.Add(Cls, CombinedMask);
			AssignSkinDataForMask(Cls, CDO, CombinedMask);
		}
		else if (!CDO->mFactorySkinClass->IsChildOf(UFFSkinActorDataBase::StaticClass()))
		{
			AssignSkinDataForMask(Cls, CDO, CombinedMask);
		}

		if (CDO->mFactorySkinClass && Actor->mFactorySkinClass != CDO->mFactorySkinClass)
		{
			Actor->mFactorySkinClass = CDO->mFactorySkinClass;
		}
	}

	return CombinedMask;
}

void FFantisMaterialFinishRuntime::SyncSkinClassesForWorld(UWorld* World)
{
	if (!IsValid(World))
	{
		return;
	}

	AssignSkinActorDataBitmasksToAllBuildables();

	int32 TotalScanned = 0;
	int32 SyncedCount = 0;
	for (TActorIterator<AFGBuildable> It(World); It; ++It)
	{
		AFGBuildable* Buildable = *It;
		if (!IsValid(Buildable))
		{
			continue;
		}
		++TotalScanned;
		const TSubclassOf<UFGFactorySkinActorData> PrevSkinClass = Buildable->mFactorySkinClass;
		const uint8 Mask = SyncSkinClassForLiveActor(Buildable);
		if (Mask != ChannelMask_None && Buildable->mFactorySkinClass != nullptr && Buildable->mFactorySkinClass != PrevSkinClass)
		{
			++SyncedCount;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FantisMaterialFinishes: Synced mFactorySkinClass on %d live buildables in world (%d total scanned)."),
		SyncedCount, TotalScanned);
}

bool FFantisMaterialFinishRuntime::IsMonolithicArchBuildableClass(UClass* Cls)
{
	if (!IsValid(Cls) || !Cls->IsChildOf(AFGBuildable::StaticClass()))
	{
		return false;
	}
	if (!GBuildableChannelMasks.Contains(Cls))
	{
		DetectChannelsForBuildableClass(Cls);
	}
	return GMonolithicArchClasses.Contains(Cls);
}

bool FFantisMaterialFinishRuntime::IsSplinePipeBuildableClass(UClass* Cls)
{
	if (!IsValid(Cls) || !Cls->IsChildOf(AFGBuildablePipeBase::StaticClass()))
	{
		return false;
	}
	if (!GBuildableChannelMasks.Contains(Cls))
	{
		DetectChannelsForBuildableClass(Cls);
	}
	return GSplinePipeClasses.Contains(Cls);
}

void FFantisMaterialFinishRuntime::ApplyPipeFinishOverrideToInstances(
	const AFGBuildablePipeBase* Pipe,
	TArray<FInstanceData>& Instances)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Pipe) || Instances.Num() == 0)
	{
		return;
	}
	if (!IsSplinePipeBuildableClass(Pipe->GetClass()))
	{
		return;
	}

	FFantisMaterialFinishQuad Quad{};
	if (GActiveHoverPreviewHasQuad && GActiveHoverPreviewActor.Get() == Pipe)
	{
		Quad = GActiveHoverPreviewQuad;
	}
	else
	{
		Quad = GetCurrentQuadForActor(const_cast<AFGBuildablePipeBase*>(Pipe));
	}

	if (Quad.IsDefault())
	{
		return;
	}

	TArray<TObjectPtr<UMaterialInterface>> SlotMats;
	if (!BuildPipeSlotMaterials(Pipe, Quad, SlotMats) || SlotMats.Num() == 0)
	{
		return;
	}

	for (FInstanceData& Inst : Instances)
	{
		Inst.OverridenMaterials = SlotMats;
	}
#else
	(void)Pipe;
	(void)Instances;
#endif
}

void FFantisMaterialFinishRuntime::AssignSkinActorDataBitmasksToAllBuildables()
{
	if (GAllFinishSkinClasses.Num() == 0)
	{
		ConfigureDescriptorsAndSchematics();
	}

	GBuildableChannelMasks.Reset();
	GMonolithicArchClasses.Reset();
	GSplinePipeClasses.Reset();
	int32 ClassifiedCount = 0;

	for (TObjectIterator<UClass> It; It; ++It)
	{
		if (EnsureSkinActorDataAssignedForClass(*It))
		{
			++ClassifiedCount;
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FantisMaterialFinishes: Classified buildables (configured=%d)."),
		ClassifiedCount);
}

void FFantisMaterialFinishRuntime::EnsureStarterFinishesGranted(UWorld* World)
{
	if (!IsValid(World))
	{
		return;
	}
	AFGSchematicManager* SchemMgr = AFGSchematicManager::Get(World);
	AFGRecipeManager* RecipeMgr = AFGRecipeManager::Get(World);
	AFGUnlockSubsystem* UnlockSub = AFGUnlockSubsystem::Get(World);
	if (!IsValid(SchemMgr) || !IsValid(RecipeMgr) || !SchemMgr->HasAuthority())
	{
		return;
	}

	const bool bCustomizerUnlocked = IsValid(UnlockSub) && UnlockSub->GetIsCustomizerUnlocked();
	if (bCustomizerUnlocked)
	{
		TSubclassOf<UFGSchematic> StarterCls = USchematic_FF_CustomizerFinishes_Starter::StaticClass();
		if (!SchemMgr->IsSchematicPurchased(StarterCls))
		{
			SchemMgr->GiveAccessToSchematic(StarterCls, nullptr);
		}
	}

	// Reconcile recipes for any already-purchased finish schematics on loaded saves
	const TSubclassOf<UFGSchematic> AllSchems[] = {
		USchematic_FF_CustomizerFinishes_Starter::StaticClass(),
		USchematic_FF_Shop_Finishes_Timber1::StaticClass(),
		USchematic_FF_Shop_Finishes_Timber2::StaticClass(),
		USchematic_FF_Shop_Finishes_Stone1::StaticClass(),
		USchematic_FF_Shop_Finishes_Stone2::StaticClass(),
		USchematic_FF_Shop_Finishes_Metal1::StaticClass(),
		USchematic_FF_Shop_Finishes_Metal2::StaticClass(),
	};
	for (TSubclassOf<UFGSchematic> SCls : AllSchems)
	{
		if (!SCls || !SchemMgr->IsSchematicPurchased(SCls))
		{
			continue;
		}
		const UFGSchematic* CDO = Cast<UFGSchematic>(SCls->GetDefaultObject(false));
		if (!IsValid(CDO)) continue;
		for (UFGUnlock* Unlock : CDO->mUnlocks)
		{
			if (const UFGUnlockRecipe* UR = Cast<UFGUnlockRecipe>(Unlock))
			{
				for (const TSubclassOf<UFGRecipe>& R : UR->GetRecipesToUnlock())
				{
					if (R && !RecipeMgr->IsRecipeAvailable(R))
					{
						RecipeMgr->AddAvailableRecipe(R);
					}
				}
			}
		}
	}
}

void FFantisMaterialFinishRuntime::ClearTransientCaches()
{
	GPendingSampledConstructStack.Reset();
#if !UE_SERVER
	GCachedMasterPBRMat.Reset();
	GCachedFinishMaterials.Reset();
	GCachedPipeFinishMaterials.Reset();
	GLoggedMissingPackTextures.Reset();
	GLoggedMissingPipePackTextures.Reset();
	GActiveHoverPreviewActor.Reset();
	GActiveHoverPreviewSkin.Reset();
	GActiveHoverPreviewQuad.ResetAll();
	GActiveHoverPreviewHasQuad = false;
	GActiveHoverPreviewNeutralizedPaint = false;
	GActiveHoverPreviewLWClass.Reset();
	GActiveHoverPreviewLWIndex = INDEX_NONE;
	GActiveHoverPreviewWorld.Reset();
	GLoggedHoverRejects.Reset();
	GLoggedLWMismatchClasses.Reset();
	GLoggedPipeMismatchClasses.Reset();
#endif
}

TSubclassOf<UFGFactoryCustomizationDescriptor_Swatch> FFantisMaterialFinishRuntime::ResolveStockDefaultSwatchForBuildable(
	const AFGBuildable* Buildable)
{
	if (IsValid(Buildable))
	{
		const TSubclassOf<UFGFactoryCustomizationDescriptor_Swatch> Override = Buildable->mDefaultSwatchCustomizationOverride;
		if (Override && !Override->IsChildOf(UFGFactoryCustomizationDescriptor_PaintFinish::StaticClass()))
		{
			if (const UFGFactoryCustomizationDescriptor* CDO = Cast<UFGFactoryCustomizationDescriptor>(Override->GetDefaultObject(false));
				IsValid(CDO) && IsStockDefaultSwatchSlotId(CDO->ID))
			{
				return Override;
			}
		}
	}

	if (!GCachedStockSlot0SwatchClass.IsValid())
	{
		GCachedStockSlot0SwatchClass = LoadClassAndKeep(kStockDefaultSwatchPath);
	}
	return TSubclassOf<UFGFactoryCustomizationDescriptor_Swatch>(GCachedStockSlot0SwatchClass.Get());
}

bool FFantisMaterialFinishRuntime::HasActiveVanillaPaintOrFinish(
	const AFGBuildable* /*Buildable*/,
	const FFactoryCustomizationData& CustData)
{
	if (!GCachedDefaultPaintFinishClass.IsValid())
	{
		GCachedDefaultPaintFinishClass = LoadClassAndKeep(kDefaultPaintFinishPath);
	}
	UClass* DefaultPFCls = GCachedDefaultPaintFinishClass.Get();

	if (CustData.OverrideColorData.PaintFinish && CustData.OverrideColorData.PaintFinish.Get() != DefaultPFCls)
	{
		return true;
	}
	if (CustData.SwatchDesc)
	{
		if (CustData.SwatchDesc->IsChildOf(UFGFactoryCustomizationDescriptor_PaintFinish::StaticClass()))
		{
			if (CustData.SwatchDesc.Get() != DefaultPFCls)
			{
				return true;
			}
		}
		else if (const UFGFactoryCustomizationDescriptor* SwCDO = Cast<UFGFactoryCustomizationDescriptor>(CustData.SwatchDesc->GetDefaultObject(false));
			IsValid(SwCDO) && !IsStockDefaultSwatchSlotId(SwCDO->ID))
		{
			return true;
		}
	}
	if (CustData.Data.Num() >= 11
		&& FantisFactoryCore::IsFantisPaintActive(
			CustData.Data[0],
			CustData.Data[1],
			CustData.Data[2],
			CustData.Data[3],
			CustData.Data[4],
			CustData.Data[5],
			CustData.Data[10],
			CustData.Data[9]))
	{
		return true;
	}
	return false;
}

void FFantisMaterialFinishRuntime::ResetVanillaColorAndFinishToStock(
	AFGBuildable* Target,
	AFGLightweightBuildableSubsystem* LWSub,
	const int32 RuntimeIdx)
{
	if (!IsValid(Target) || !Target->HasAuthority())
	{
		return;
	}

	FFactoryCustomizationData CurData = Target->GetCustomizationData_Native();
	if (RuntimeIdx != INDEX_NONE && IsValid(LWSub))
	{
		if (FRuntimeBuildableInstanceData* RD = SafeGetRuntimeData(LWSub, Target->GetClass(), RuntimeIdx); RD && RD->IsValid())
		{
			CurData = RD->CustomizationData;
		}
	}

	if (HasActiveVanillaPaintOrFinish(Target, CurData))
	{
		// Preserve PatternDesc, PatternRotation, MaterialDesc, and SkinDesc while clearing SwatchDesc + Metallic PaintFinish
		FFactoryCustomizationData ResetData = CurData;
		ResetData.SwatchDesc = ResolveStockDefaultSwatchForBuildable(Target);
		ResetData.OverrideColorData = FFactoryCustomizationColorSlot{};
		ResetData.ColorSlot = INDEX_NONE;
		ResetData.Data.Reset();
		ResetData.NeedsSkinUpdate = false;

		if (Target->IsActorInitialized())
		{
			if (ShouldLiftNetUpdateFrequency(Target->GetNetUpdateFrequency()))
			{
				Target->SetNetUpdateFrequency(kLiftedReplicatedActorNetUpdateFreq);
			}
			Target->FlushNetDormancy();
		}
		Target->SetCustomizationData_Native(ResetData, /*skipCombine=*/true);
		if (Target->IsActorInitialized())
		{
			Target->ForceNetUpdate();
		}
		if (RuntimeIdx != INDEX_NONE && IsValid(LWSub) && Target->GetIsLightweightTemporary())
		{
			LWSub->CopyCustomizationDataFromTemporaryToInstance(Target);
		}
	}

	// Also clear vanilla paint/metallic finish on a spline pipeline's paired FlowIndicator cage.
	if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Target))
	{
		if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
		{
			const FFactoryCustomizationData FlowCurData = FlowInd->GetCustomizationData_Native();
			if (HasActiveVanillaPaintOrFinish(FlowInd, FlowCurData))
			{
				FFactoryCustomizationData FlowResetData = FlowCurData;
				FlowResetData.SwatchDesc = ResolveStockDefaultSwatchForBuildable(FlowInd);
				FlowResetData.OverrideColorData = FFactoryCustomizationColorSlot{};
				FlowResetData.ColorSlot = INDEX_NONE;
				FlowResetData.Data.Reset();
				FlowResetData.NeedsSkinUpdate = false;
				if (FlowInd->IsActorInitialized())
				{
					if (ShouldLiftNetUpdateFrequency(FlowInd->GetNetUpdateFrequency()))
					{
						FlowInd->SetNetUpdateFrequency(kLiftedReplicatedActorNetUpdateFreq);
					}
					FlowInd->FlushNetDormancy();
				}
				FlowInd->SetCustomizationData_Native(FlowResetData, /*skipCombine=*/true);
				if (FlowInd->IsActorInitialized())
				{
					FlowInd->ForceNetUpdate();
				}
			}
		}
	}
}

void FFantisMaterialFinishRuntime::DestroyLeftoverPreviewActor(UFGBuildGunStatePaint* PaintState)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(PaintState))
	{
		return;
	}
	if (PaintState->mActiveSkinDesc
		&& PaintState->mActiveSkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass())
		&& !PaintState->mActiveMaterialDesc
		&& IsValid(PaintState->mPreviewActor))
	{
		PaintState->mPreviewActor->Destroy();
		PaintState->mPreviewActor = nullptr;
	}
#else
	(void)PaintState;
#endif
}

void FFantisMaterialFinishRuntime::RestoreActiveHoverPreview()
{
#if !UE_SERVER
	if (IsRunningDedicatedServer())
	{
		return;
	}
	AFGBuildable* PrevActor = GActiveHoverPreviewActor.Get();
	UClass* PrevLWClass = GActiveHoverPreviewLWClass.Get();
	const int32 PrevLWIndex = GActiveHoverPreviewLWIndex;
	UWorld* PrevWorld = GActiveHoverPreviewWorld.Get();
	const bool bWasNeutralized = GActiveHoverPreviewNeutralizedPaint;

	GActiveHoverPreviewActor.Reset();
	GActiveHoverPreviewSkin.Reset();
	GActiveHoverPreviewQuad.ResetAll();
	GActiveHoverPreviewHasQuad = false;
	GActiveHoverPreviewNeutralizedPaint = false;
	GActiveHoverPreviewLWClass.Reset();
	GActiveHoverPreviewLWIndex = INDEX_NONE;
	GActiveHoverPreviewWorld.Reset();

	if (IsValid(PrevLWClass) && PrevLWIndex != INDEX_NONE && IsValid(PrevWorld))
	{
		AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(PrevWorld);
		AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(PrevWorld);
		const uint32 SavedPacked = IsValid(Sub) ? Sub->GetLightweightPackedFinishes(PrevLWClass, PrevLWIndex) : 0u;
		if (IsValid(LWSub))
		{
			ApplyLightweightFinishes(LWSub, PrevLWClass, PrevLWIndex, FFantisMaterialFinishQuad::Unpack(SavedPacked), /*bNeutralizePreviewPaint=*/false);
		}
		return;
	}

	if (!IsValid(PrevActor))
	{
		return;
	}

	const FFantisMaterialFinishQuad RestoredQuad = GetCurrentQuadForActor(PrevActor);
	ApplyActorFinishes(PrevActor, RestoredQuad, /*bNeutralizePreviewPaint=*/false, /*bForceRefreshCustomData=*/bWasNeutralized);
#endif
}

void FFantisMaterialFinishRuntime::ClearHoverPreviewForActor(AFGBuildable* Target)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Target))
	{
		return;
	}
	bool bMatches = (GActiveHoverPreviewActor.Get() == Target);
	if (!bMatches && Target->GetIsLightweightTemporary() && GActiveHoverPreviewLWIndex != INDEX_NONE)
	{
		AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(Target->GetWorld());
		const int32 TargetIdx = SafeGetLightweightRuntimeIndex(LWSub, Target);
		if (TargetIdx != INDEX_NONE && TargetIdx == GActiveHoverPreviewLWIndex && GActiveHoverPreviewLWClass.Get() == Target->GetClass())
		{
			bMatches = true;
		}
	}
	if (bMatches)
	{
		GActiveHoverPreviewActor.Reset();
		GActiveHoverPreviewSkin.Reset();
		GActiveHoverPreviewQuad.ResetAll();
		GActiveHoverPreviewHasQuad = false;
		GActiveHoverPreviewNeutralizedPaint = false;
		GActiveHoverPreviewLWClass.Reset();
		GActiveHoverPreviewLWIndex = INDEX_NONE;
		GActiveHoverPreviewWorld.Reset();
	}
#else
	(void)Target;
#endif
}

void FFantisMaterialFinishRuntime::ClearHoverPreviewForLightweight(UClass* BuildableClass, const int32 RuntimeIndex)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return;
	}
	if (GActiveHoverPreviewLWIndex == RuntimeIndex && GActiveHoverPreviewLWClass.Get() == BuildableClass)
	{
		GActiveHoverPreviewActor.Reset();
		GActiveHoverPreviewSkin.Reset();
		GActiveHoverPreviewQuad.ResetAll();
		GActiveHoverPreviewHasQuad = false;
		GActiveHoverPreviewNeutralizedPaint = false;
		GActiveHoverPreviewLWClass.Reset();
		GActiveHoverPreviewLWIndex = INDEX_NONE;
		GActiveHoverPreviewWorld.Reset();
	}
#else
	(void)BuildableClass;
	(void)RuntimeIndex;
#endif
}

void FFantisMaterialFinishRuntime::UpdateHoverPreviewFromTick(UFGBuildGunStatePaint* PaintState, AFGBuildable* Aimed)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(PaintState))
	{
		return;
	}
	if (!IsValid(Aimed)
		|| !PaintState->mHitCanApplySkin
		|| !PaintState->mActiveSkinDesc
		|| !PaintState->mActiveSkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
	{
		RestoreActiveHoverPreview();
		return;
	}

	UWorld* World = Aimed->GetWorld();
	AFGLightweightBuildableSubsystem* LWSub = Aimed->GetIsLightweightTemporary() ? AFGLightweightBuildableSubsystem::Get(World) : nullptr;
	const int32 AimedLWIdx = Aimed->GetIsLightweightTemporary() ? SafeGetLightweightRuntimeIndex(LWSub, Aimed) : INDEX_NONE;

	const bool bSameTarget = (AimedLWIdx != INDEX_NONE)
		? (GActiveHoverPreviewLWClass.Get() == Aimed->GetClass() && GActiveHoverPreviewLWIndex == AimedLWIdx)
		: (GActiveHoverPreviewActor.Get() == Aimed && GActiveHoverPreviewLWIndex == INDEX_NONE);

	if (bSameTarget && GActiveHoverPreviewSkin.Get() == PaintState->mActiveSkinDesc.Get())
	{
		return;
	}

	const UFFMaterialFinishSkinDesc* SkinCDO = Cast<UFFMaterialFinishSkinDesc>(PaintState->mActiveSkinDesc->GetDefaultObject());
	if (!IsValid(SkinCDO))
	{
		return;
	}

	const FFantisMaterialFinishQuad CurrentQuad = GetCurrentQuadForActor(Aimed);
	const bool bSplinePipe = IsSplinePipeBuildableClass(Aimed->GetClass());
	const bool bMonolithicArch = !bSplinePipe && IsMonolithicArchBuildableClass(Aimed->GetClass());
	const FFantisMaterialFinishQuad PreviewQuad = bSplinePipe
		? ApplySplinePipeFinishToQuad(CurrentQuad, SkinCDO->GetChannelEnum(), SkinCDO->FinishId, SkinCDO->bIsResetAll)
		: ApplyFinishToQuad(CurrentQuad, SkinCDO->GetChannelEnum(), SkinCDO->FinishId, SkinCDO->bIsResetAll, bMonolithicArch);

	const bool bIsResetHover = SkinCDO->bIsResetAll || (SkinCDO->FinishId == 0);
	FFactoryCustomizationData CurCustData = Aimed->GetCustomizationData_Native();
	if (AimedLWIdx != INDEX_NONE && IsValid(LWSub))
	{
		if (const FRuntimeBuildableInstanceData* RD = SafeGetRuntimeData(LWSub, Aimed->GetClass(), AimedLWIdx); RD && RD->IsValid())
		{
			CurCustData = RD->CustomizationData;
		}
	}
	bool bServerAlreadyStock = false;
	if (!Aimed->HasAuthority() && AimedLWIdx == INDEX_NONE)
	{
		if (const AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
		{
			bServerAlreadyStock = Sub->ShouldNeutralizeActorVanillaPaint(Aimed);
		}
	}
	const bool bWantNeutralize = !bIsResetHover && !bServerAlreadyStock && HasActiveVanillaPaintOrFinish(Aimed, CurCustData);

	// If this target already has the exact finish being hovered and no active vanilla paint to clear,
	// clear any OTHER active preview without re-instancing this actor!
	if (PreviewQuad == CurrentQuad && !bWantNeutralize)
	{
		if (!bSameTarget)
		{
			RestoreActiveHoverPreview();
		}
		return;
	}

	if (GActiveHoverPreviewActor.IsValid() || GActiveHoverPreviewLWIndex != INDEX_NONE)
	{
		RestoreActiveHoverPreview();
	}

	GActiveHoverPreviewActor = Aimed;
	GActiveHoverPreviewSkin = PaintState->mActiveSkinDesc.Get();
	GActiveHoverPreviewQuad = PreviewQuad;
	GActiveHoverPreviewHasQuad = true;
	GActiveHoverPreviewNeutralizedPaint = bWantNeutralize;

	if (AimedLWIdx != INDEX_NONE && IsValid(LWSub))
	{
		ApplyLightweightFinishes(LWSub, Aimed->GetClass(), AimedLWIdx, PreviewQuad, bWantNeutralize);
		GActiveHoverPreviewLWClass = Aimed->GetClass();
		GActiveHoverPreviewLWIndex = AimedLWIdx;
		GActiveHoverPreviewWorld = World;
	}
	else
	{
		ApplyActorFinishes(Aimed, PreviewQuad, bWantNeutralize, /*bForceRefreshCustomData=*/bWantNeutralize);
		GActiveHoverPreviewLWClass.Reset();
		GActiveHoverPreviewLWIndex = INDEX_NONE;
		GActiveHoverPreviewWorld.Reset();
	}
#else
	(void)PaintState;
	(void)Aimed;
#endif
}

void FFantisMaterialFinishRuntime::LogHoverRejectionOnce(UFGBuildGunStatePaint* PaintState, AFGBuildable* Aimed, const uint8 Mask)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(PaintState) || !IsValid(Aimed) || !PaintState->mActiveSkinDesc)
	{
		return;
	}
	UClass* BuildCls = Aimed->GetClass();
	UClass* SkinCls = PaintState->mActiveSkinDesc.Get();
	const uint64 Key = (static_cast<uint64>(BuildCls->GetUniqueID()) << 32) | static_cast<uint64>(SkinCls->GetUniqueID());
	if (GLoggedHoverRejects.Contains(Key))
	{
		return;
	}
	GLoggedHoverRejects.Add(Key);

	const AFGBuildable* CDO = Cast<AFGBuildable>(BuildCls->GetDefaultObject(false));
	const UFFMaterialFinishSkinDesc* SkinCDO = Cast<UFFMaterialFinishSkinDesc>(SkinCls->GetDefaultObject());
	bool bMapHasSkin = false;
	if (Aimed->mFactorySkinClass)
	{
		if (const UFGFactorySkinActorData* SkinData = Cast<UFGFactorySkinActorData>(Aimed->mFactorySkinClass->GetDefaultObject()))
		{
			bMapHasSkin = SkinData->mSkinToComponentGroupData.Contains(PaintState->mActiveSkinDesc);
		}
	}

	UE_LOG(LogFantisFactory, Warning,
		TEXT("FantisMaterialFinishes: Hover rejected on '%s' with skin '%s' (ID=%d, Mask=0x%X, ActorSkinClass=%s, CDOSkinClass=%s, MapHasSkin=%d, Filter=%s, LW=%d)."),
		*BuildCls->GetName(),
		*SkinCls->GetName(),
		SkinCDO ? SkinCDO->ID : -1,
		static_cast<uint32>(Mask),
		Aimed->mFactorySkinClass ? *Aimed->mFactorySkinClass->GetName() : TEXT("null"),
		(CDO && CDO->mFactorySkinClass) ? *CDO->mFactorySkinClass->GetName() : TEXT("null"),
		bMapHasSkin ? 1 : 0,
		PaintState->mCurrentCustomizeClassFilter ? *PaintState->mCurrentCustomizeClassFilter->GetName() : TEXT("none"),
		Aimed->GetIsLightweightTemporary() ? 1 : 0);
#else
	(void)PaintState;
	(void)Aimed;
	(void)Mask;
#endif
}

// ============================================================================
// 7. Visual Application (Full Actors + Lightweight Buildables)
// ============================================================================

int32 FFantisMaterialFinishRuntime::ResolveLightweightRuntimeDataIndex(
	AFGLightweightBuildableSubsystem* LWSub,
	AFGBuildable* Buildable)
{
	if (!IsValid(LWSub) || !IsValid(Buildable))
	{
		return INDEX_NONE;
	}
	const TArray<FRuntimeBuildableInstanceData>* Arr =
		LWSub->mBuildableClassToInstanceArray.Find(Buildable->GetClass());
	if (!Arr || Arr->Num() == 0)
	{
		return INDEX_NONE;
	}

	auto MakeHandleIdentity = [](const FInstanceOwnershipHandle* Handle) -> FLightweightHandleIdentity
	{
		FLightweightHandleIdentity Out;
		if (Handle)
		{
			Out.HandlePtr = Handle;
			Out.InstanceComponent = Handle->GetInstanceComponent();
			Out.CollisionComponent = Handle->GetCollisionInstanceComponent();
			Out.HandleId = Handle->GetHandleID();
			Out.CollisionHandleId = Handle->GetCollisionHandleId();
			Out.bIsInstanced = Handle->IsInstanced();
		}
		return Out;
	};

	const FInstanceOwnershipHandle* TargetHandlePtr =
		(Buildable->mInstanceHandles.Num() > 0 && Buildable->mInstanceHandles[0].IsValid())
			? Buildable->mInstanceHandles[0].Get()
			: nullptr;
	const FLightweightHandleIdentity TargetIdentity = MakeHandleIdentity(TargetHandlePtr);
	const FVector ActorLoc = Buildable->GetActorLocation();

	const int32_t Resolved = ResolveLightweightRuntimeIndexExact(
		Buildable->GetRuntimeDataIndex(),
		Buildable->GetIsLightweightTemporary(),
		TargetIdentity,
		ActorLoc.X, ActorLoc.Y, ActorLoc.Z,
		Arr->Num(),
		[Arr, &MakeHandleIdentity](
			const int32_t Idx,
			FLightweightHandleIdentity& OutHandle,
			double& OutX, double& OutY, double& OutZ) -> bool
		{
			const FRuntimeBuildableInstanceData& RD = (*Arr)[Idx];
			if (!RD.IsValid())
			{
				return false;
			}
			const FInstanceOwnershipHandle* CandPtr =
				(RD.Handles.Num() > 0 && RD.Handles[0].IsValid())
					? RD.Handles[0].Get()
					: nullptr;
			OutHandle = MakeHandleIdentity(CandPtr);
			const FVector Loc = RD.Transform.GetLocation();
			OutX = Loc.X;
			OutY = Loc.Y;
			OutZ = Loc.Z;
			return true;
		});

	return (Resolved >= 0) ? static_cast<int32>(Resolved) : INDEX_NONE;
}

int32 FFantisMaterialFinishRuntime::ResolveRuntimeIndexFromLightweightRef(
	const FLightweightBuildableInstanceRef& Ref)
{
	AFGLightweightBuildableSubsystem* LWSub = Ref.GetOwnerSubsystem();
	const TSubclassOf<AFGBuildable> Cls = Ref.GetBuildableClass();
	if (!IsValid(LWSub) || !IsValid(Cls))
	{
		return INDEX_NONE;
	}
	const FRuntimeBuildableInstanceData* RD = Ref.ResolveBuildableInstanceData();
	if (!RD)
	{
		return INDEX_NONE;
	}
	const TArray<FRuntimeBuildableInstanceData>* Arr = LWSub->mBuildableClassToInstanceArray.Find(Cls);
	if (!Arr || Arr->Num() == 0)
	{
		return INDEX_NONE;
	}
	const FRuntimeBuildableInstanceData* Base = Arr->GetData();
	const ptrdiff_t Delta = RD - Base;
	if (Delta >= 0 && Delta < static_cast<ptrdiff_t>(Arr->Num()))
	{
		return static_cast<int32>(Delta);
	}
	return INDEX_NONE;
}

AFGBuildablePipeline* FFantisMaterialFinishRuntime::GetOwningPipelineForFlowIndicator(
	const AFGBuildablePipelineFlowIndicator* FlowInd)
{
	if (!IsValid(FlowInd))
	{
		return nullptr;
	}
	if (IsValid(FlowInd->mOwningPipeline))
	{
		return FlowInd->mOwningPipeline.Get();
	}
	return Cast<AFGBuildablePipeline>(FlowInd->GetOwner());
}

int32 FFantisMaterialFinishRuntime::SafeGetLightweightRuntimeIndex(
	AFGLightweightBuildableSubsystem* LWSub,
	AFGBuildable* Buildable)
{
	if (!IsValid(Buildable) || !Buildable->GetIsLightweightTemporary())
	{
		return INDEX_NONE;
	}
	const int32 DirectIdx = Buildable->GetRuntimeDataIndex();
	if (DirectIdx != INDEX_NONE)
	{
		return DirectIdx;
	}
	return ResolveLightweightRuntimeDataIndex(LWSub, Buildable);
}

FRuntimeBuildableInstanceData* FFantisMaterialFinishRuntime::SafeGetRuntimeData(
	AFGLightweightBuildableSubsystem* LWSub,
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex)
{
	if (!IsValid(LWSub) || !IsValid(BuildableClass) || RuntimeIndex < 0)
	{
		return nullptr;
	}
	if (TArray<FRuntimeBuildableInstanceData>* Arr = LWSub->mBuildableClassToInstanceArray.Find(BuildableClass))
	{
		if (Arr->IsValidIndex(RuntimeIndex))
		{
			return &(*Arr)[RuntimeIndex];
		}
	}
	return nullptr;
}

FFantisMaterialFinishQuad FFantisMaterialFinishRuntime::GetCurrentQuadForActor(AFGBuildable* Buildable)
{
	if (!IsValid(Buildable))
	{
		return FFantisMaterialFinishQuad{};
	}
	if (Buildable->GetIsLightweightTemporary())
	{
		if (UWorld* W = Buildable->GetWorld())
		{
			AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(W);
			const int32 RuntimeIdx = SafeGetLightweightRuntimeIndex(LWSub, Buildable);
			if (RuntimeIdx != INDEX_NONE)
			{
				if (const AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(W))
				{
					return FFantisMaterialFinishQuad::Unpack(
						Sub->GetLightweightPackedFinishes(Buildable->GetClass(), RuntimeIdx));
				}
			}
		}
		return FFantisMaterialFinishQuad{};
	}

	const UFFMaterialFinishComponent* Comp = FindFinishComponent(Buildable);
	const uint32 CompPacked = IsValid(Comp) ? Comp->PackedFinishes : 0u;
	uint32 SubPacked = 0u;
	bool bHasSub = false;
	if (UWorld* W = Buildable->GetWorld())
	{
		if (const AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(W))
		{
			bHasSub = true;
			SubPacked = Sub->GetActorPackedFinishes(Buildable);
		}
	}
	return FFantisMaterialFinishQuad::Unpack(
		ResolveAuthoritativeActorFinishPacked(
			Buildable->HasAuthority(),
			bHasSub,
			SubPacked,
			CompPacked));
}

#if !UE_SERVER
static bool IsInstanceHandleBigOffsetHidden(const FInstanceOwnerHandlePtr& Handle)
{
	if (!Handle.IsValid() || !Handle->IsInstanced())
	{
		return false;
	}
	const ULightweightHierarchicalInstancedStaticMeshComponent* Hism = Handle->GetInstanceComponent();
	if (!IsValid(Hism))
	{
		return false;
	}
	FTransform RawLocal;
	if (!Hism->GetInstanceTransform(static_cast<int32>(Handle->GetHandleID()), RawLocal, false))
	{
		return false;
	}
	const FTransform RawWorld = RawLocal * Hism->GetComponentTransform();
	const FTransform UnhiddenWorld = Handle->GetWorldTransform();
	return FVector::Dist(UnhiddenWorld.GetLocation(), RawWorld.GetLocation()) > 100000.0;
}
#endif

void FFantisMaterialFinishRuntime::ApplyActorFinishes(
	AFGBuildable* Buildable,
	const FFantisMaterialFinishQuad& Quad,
	const bool bNeutralizePreviewPaint,
	const bool bForceRefreshCustomData)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(Buildable))
	{
		return;
	}
	UWorld* World = Buildable->GetWorld();
	if (!IsValid(World) || !World->IsGameWorld())
	{
		return;
	}

	bool bNeutralizeFromServerAuth = false;
	if (!bNeutralizePreviewPaint && !Buildable->HasAuthority() && !Quad.IsDefault())
	{
		if (const AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
		{
			bNeutralizeFromServerAuth = Sub->ShouldNeutralizeActorVanillaPaint(Buildable);
		}
	}
	const bool bEffectiveNeutralizeAll = bNeutralizePreviewPaint || bNeutralizeFromServerAuth;

	// Dedicated spline pipeline path: preserves MF_SplineDeform & DefaultPerInstanceCustomData[20..31+]
	if (AFGBuildablePipeBase* Pipe = Cast<AFGBuildablePipeBase>(Buildable))
	{
		if (IsSplinePipeBuildableClass(Pipe->GetClass()))
		{
			TArray<TObjectPtr<UMaterialInterface>> SlotMats;
			if (!BuildPipeSlotMaterials(Pipe, Quad, SlotMats) || SlotMats.Num() == 0)
			{
				return;
			}

			AAbstractInstanceManager* InstMgr = AAbstractInstanceManager::GetInstanceManager(World);
			if (IsValid(InstMgr))
			{
				TArray<FInstanceData> PipeInstances = Pipe->SetupAbstractInstances(Pipe->GetCustomizationData_Native());
				if (PipeInstances.Num() > 0)
				{
					TArray<FInstanceOwnerHandlePtr>* HandlesPtr = nullptr;
					if (Pipe->mInstanceHandles.Num() == PipeInstances.Num())
					{
						HandlesPtr = &Pipe->mInstanceHandles;
					}
					else if (Pipe->mDynamicInstanceHandles.Num() == PipeInstances.Num())
					{
						HandlesPtr = &Pipe->mDynamicInstanceHandles;
					}
					else if ((Pipe->mInstanceHandles.Num() > 0 || Pipe->mDynamicInstanceHandles.Num() > 0)
						&& !GLoggedPipeMismatchClasses.Contains(Pipe->GetClass()))
					{
						GLoggedPipeMismatchClasses.Add(Pipe->GetClass());
						UE_LOG(LogFantisFactory, Warning,
							TEXT("FantisMaterialFinishes: Pipe handle count mismatch on '%s' (PipeInstances=%d, StaticHandles=%d, DynamicHandles=%d)."),
							*Pipe->GetClass()->GetName(),
							PipeInstances.Num(),
							Pipe->mInstanceHandles.Num(),
							Pipe->mDynamicInstanceHandles.Num());
					}

					if (HandlesPtr)
					{
						const FTransform ActorXf = Pipe->GetActorTransform();
						for (int32 i = 0; i < PipeInstances.Num(); ++i)
						{
							FInstanceData ModEntry = PipeInstances[i];
							ModEntry.OverridenMaterials = SlotMats;
							if (bEffectiveNeutralizeAll && ModEntry.DefaultPerInstanceCustomData.Num() >= 11)
							{
								ModEntry.DefaultPerInstanceCustomData[0] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[1] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[2] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[3] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[4] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[5] = 1.0f;
								ModEntry.DefaultPerInstanceCustomData[9] = kSplinePipeStockDefaultMetallic;
								ModEntry.DefaultPerInstanceCustomData[10] = 1.0f;
							}
							ModEntry.NumCustomDataFloats = FMath::Max(ModEntry.NumCustomDataFloats, ModEntry.DefaultPerInstanceCustomData.Num());

							FInstanceOwnerHandlePtr& OldHandle = (*HandlesPtr)[i];
							TSharedPtr<FInstanceHandleMetadata> SavedMetadata = OldHandle.IsValid() ? OldHandle->Metadata : nullptr;
							const bool bWasHidden = IsInstanceHandleBigOffsetHidden(OldHandle);

							if (OldHandle.IsValid())
							{
								InstMgr->RemoveInstance(OldHandle);
							}

							FInstanceOwnerHandlePtr NewHandle;
							InstMgr->SetInstanced(Pipe, ActorXf, ModEntry, NewHandle, bWasHidden);
							if (NewHandle.IsValid())
							{
								NewHandle->Metadata = SavedMetadata;
								if (ModEntry.DefaultPerInstanceCustomData.Num() > 0)
								{
									AAbstractInstanceManager::SetCustomPrimitiveDataOnHandle(NewHandle, ModEntry.DefaultPerInstanceCustomData, true);
								}
							}
							(*HandlesPtr)[i] = NewHandle;
						}
					}
				}
			}

			// Split Cage forwarding: PrimaryMetal -> FlowIndicator iron cage bars/outer collars; AccentMetal -> bezels/dial/pulse rings
			if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Pipe))
			{
				if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
				{
					ApplyActorFinishes(FlowInd, Quad, bNeutralizePreviewPaint, bForceRefreshCustomData);
				}
			}
			return;
		}
	}

	const bool bMonolithicArch = IsMonolithicArchBuildableClass(Buildable->GetClass());
	const bool bIsFlowIndicator = Buildable->IsA<AFGBuildablePipelineFlowIndicator>();

	TInlineComponentArray<UMeshComponent*> MeshComps(Buildable);
	Buildable->GetComponents<UMeshComponent>(MeshComps);

	for (UMeshComponent* Comp : MeshComps)
	{
		if (!IsValid(Comp))
		{
			continue;
		}
		const UFGColoredInstanceMeshProxy* ProxyCheck = Cast<UFGColoredInstanceMeshProxy>(Comp);
		const bool bIsInstancedProxy = ProxyCheck && ProxyCheck->mInstanceHandle.IsInstanced();
		if (!bIsInstancedProxy && (Comp->bHiddenInGame || !Comp->IsVisible()))
		{
			continue;
		}
		if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Comp))
		{
			if (IsVfxSocketMesh(SMC->GetStaticMesh()))
			{
				continue;
			}
		}
		const int32 NumSlots = Comp->GetNumMaterials();
		if (NumSlots <= 0)
		{
			continue;
		}

		bool bAnySlotChanged = false;
		for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
		{
			UMaterialInterface* OrigMat = ResolveOriginalSlotMaterial(Buildable, Comp, SlotIdx);
			const EFantisMaterialChannel SlotChannel = ClassifyMaterialInterface(OrigMat);
			if (SlotChannel == EFantisMaterialChannel::None)
			{
				continue;
			}

			EFantisMaterialChannel EffectiveChannel = SlotChannel;
			const uint8 DesiredId = ResolveActiveFinishForSlot(Quad, SlotChannel, bMonolithicArch, EffectiveChannel);
			UMaterialInterface* TargetMat = (DesiredId == 0)
				? OrigMat
				: ResolveFinishMaterialOnClient(EffectiveChannel, DesiredId, OrigMat);

			if (!IsValid(TargetMat))
			{
				TargetMat = OrigMat;
			}

			if (IsValid(TargetMat) && Comp->GetMaterial(SlotIdx) != TargetMat)
			{
				Comp->SetMaterial(SlotIdx, TargetMat);
				bAnySlotChanged = true;
			}
		}

		const bool bNeutralizeFlowInd = bIsFlowIndicator && !Quad.IsDefault() && !bIsInstancedProxy;
		const bool bEffectiveNeutralize = bEffectiveNeutralizeAll || bNeutralizeFlowInd;
		const bool bEffectiveRestore = bForceRefreshCustomData || (bIsFlowIndicator && Quad.IsDefault() && !bIsInstancedProxy && bAnySlotChanged);

		if (bAnySlotChanged || bEffectiveNeutralize || bEffectiveRestore)
		{
			if (UFGColoredInstanceMeshProxy* Proxy = Cast<UFGColoredInstanceMeshProxy>(Comp))
			{
				if (Proxy->IsRegistered() && Proxy->GetWorld() && Proxy->mInstanceHandle.IsInstanced())
				{
					if (bAnySlotChanged)
					{
						Proxy->SetInstanced(false);
						Proxy->SetInstanced(true);
					}
					if (bEffectiveNeutralizeAll && Proxy->mInstanceManager != nullptr)
					{
						const TArray<float> NeutralData = MakeNeutralCustomDataArray(Buildable->GetCustomizationData_Native().Data);
						Proxy->mInstanceManager->SetColorForInstanceFromDataArray(NeutralData, Proxy->mInstanceHandle, true);
					}
					else
					{
						Proxy->SetCustomizationData(Buildable->GetCustomizationData_Native());
					}
				}
				else if (bEffectiveNeutralize)
				{
					for (const int32 Idx : { 0, 1, 2, 3, 4, 5, 9 })
					{
						Comp->SetCustomPrimitiveDataFloat(Idx, 0.0f);
					}
					Comp->SetCustomPrimitiveDataFloat(10, 1.0f);
				}
				else if (bEffectiveRestore)
				{
					const TArray<float>& OrigData = Buildable->GetCustomizationData_Native().Data;
					for (const int32 Idx : { 0, 1, 2, 3, 4, 5, 9, 10 })
					{
						if (OrigData.IsValidIndex(Idx))
						{
							Comp->SetCustomPrimitiveDataFloat(Idx, OrigData[Idx]);
						}
					}
				}
			}
			else if (bEffectiveNeutralize)
			{
				for (const int32 Idx : { 0, 1, 2, 3, 4, 5, 9 })
				{
					Comp->SetCustomPrimitiveDataFloat(Idx, 0.0f);
				}
				Comp->SetCustomPrimitiveDataFloat(10, 1.0f);
			}
			else if (bEffectiveRestore)
			{
				const TArray<float>& OrigData = Buildable->GetCustomizationData_Native().Data;
				for (const int32 Idx : { 0, 1, 2, 3, 4, 5, 9, 10 })
				{
					if (OrigData.IsValidIndex(Idx))
					{
						Comp->SetCustomPrimitiveDataFloat(Idx, OrigData[Idx]);
					}
				}
			}
		}
	}

	if (!Buildable->GetIsLightweightTemporary() && Buildable->mInstanceHandles.Num() > 0)
	{
		AAbstractInstanceManager* InstMgr = AAbstractInstanceManager::GetInstanceManager(Buildable->GetWorld());
		if (IsValid(InstMgr))
		{
			TArray<FInstanceData> BaseInstances = Buildable->GetActorLightweightInstanceData_Implementation();
			if (BaseInstances.Num() == 0)
			{
				if (const UAbstractInstanceDataObject* DataObj = Buildable->GetLightweightInstanceData())
				{
					BaseInstances = DataObj->GetInstanceData();
				}
			}
			if (BaseInstances.Num() == Buildable->mInstanceHandles.Num())
			{
				const TArray<float>& CustFloats = Buildable->GetCustomizationData_Native().Data;
				const FTransform ActorXf = Buildable->GetActorTransform();
				for (int32 i = 0; i < BaseInstances.Num(); ++i)
				{
					FInstanceData ModEntry = BaseInstances[i];
					if (!IsValid(ModEntry.StaticMesh))
					{
						continue;
					}
					const TArray<FStaticMaterial>& StaticMats = ModEntry.StaticMesh->GetStaticMaterials();
					const int32 NumSlots = FMath::Max(StaticMats.Num(), ModEntry.OverridenMaterials.Num());
					if (NumSlots <= 0)
					{
						continue;
					}

					TArray<TObjectPtr<UMaterialInterface>> FinalMats;
					FinalMats.SetNum(NumSlots);
					bool bHasClassifiable = false;
					bool bAnyOverride = false;

					for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
					{
						UMaterialInterface* OrigMat =
							(ModEntry.OverridenMaterials.IsValidIndex(SlotIdx) && IsValid(ModEntry.OverridenMaterials[SlotIdx]))
								? ModEntry.OverridenMaterials[SlotIdx].Get()
								: (StaticMats.IsValidIndex(SlotIdx) ? StaticMats[SlotIdx].MaterialInterface.Get() : nullptr);

						const EFantisMaterialChannel SlotChannel = ClassifyMaterialInterface(OrigMat);
						UMaterialInterface* TargetMat = OrigMat;
						if (SlotChannel != EFantisMaterialChannel::None)
						{
							bHasClassifiable = true;
							EFantisMaterialChannel EffectiveChannel = SlotChannel;
							const uint8 DesiredId = ResolveActiveFinishForSlot(Quad, SlotChannel, bMonolithicArch, EffectiveChannel);
							if (DesiredId != 0)
							{
								if (UMaterialInterface* FinMat = ResolveFinishMaterialOnClient(EffectiveChannel, DesiredId, OrigMat))
								{
									TargetMat = FinMat;
									bAnyOverride = true;
								}
							}
						}
						FinalMats[SlotIdx] = TargetMat;
					}

					if (!bHasClassifiable)
					{
						continue;
					}

					FInstanceOwnerHandlePtr& OldHandle = Buildable->mInstanceHandles[i];
					TSharedPtr<FInstanceHandleMetadata> SavedMetadata = OldHandle.IsValid() ? OldHandle->Metadata : nullptr;
					TArray<float> SavedCustomData = (CustFloats.Num() > 0)
						? CustFloats
						: (OldHandle.IsValid() ? OldHandle->GetCustomData() : TArray<float>{});
					if (bEffectiveNeutralizeAll)
					{
						SavedCustomData = MakeNeutralCustomDataArray(SavedCustomData);
					}

					if (bAnyOverride)
					{
						ModEntry.OverridenMaterials = MoveTemp(FinalMats);
					}
					ModEntry.NumCustomDataFloats = FMath::Max(ModEntry.NumCustomDataFloats, static_cast<int32>(BUILDABLE_CUSTOM_DATA_NUM));

					const bool bWasHidden = IsInstanceHandleBigOffsetHidden(OldHandle);
					if (OldHandle.IsValid())
					{
						InstMgr->RemoveInstance(OldHandle);
					}

					FInstanceOwnerHandlePtr NewHandle;
					InstMgr->SetInstanced(Buildable, ActorXf, ModEntry, NewHandle, bWasHidden);
					if (NewHandle.IsValid())
					{
						NewHandle->Metadata = SavedMetadata;
						if (SavedCustomData.Num() > 0)
						{
							AAbstractInstanceManager::SetCustomPrimitiveDataOnHandle(NewHandle, SavedCustomData, true);
						}
					}
					Buildable->mInstanceHandles[i] = NewHandle;
				}
			}
		}
	}
#else
	(void)Buildable;
	(void)Quad;
	(void)bNeutralizePreviewPaint;
	(void)bForceRefreshCustomData;
#endif
}

void FFantisMaterialFinishRuntime::ApplyLightweightFinishes(
	AFGLightweightBuildableSubsystem* LWSub,
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex,
	const FFantisMaterialFinishQuad& Quad,
	const bool bNeutralizePreviewPaint)
{
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(LWSub) || !IsValid(BuildableClass) || RuntimeIndex == INDEX_NONE)
	{
		return;
	}

	// Lightweight temporaries are pooled interaction shells whose visuals come strictly from RuntimeData->Handles.
	// Never call ApplyActorFinishes(TempBuildable, ...) here (avoids pool pollution and orphaned HISM instances).
	AFGBuildable* TempBuildable = LWSub->FindTemporaryByBuildableClassAndIndex(BuildableClass, RuntimeIndex);

	FRuntimeBuildableInstanceData* RuntimeData = SafeGetRuntimeData(LWSub, BuildableClass, RuntimeIndex);
	if (!RuntimeData || !RuntimeData->IsValid())
	{
		return;
	}

	AAbstractInstanceManager* InstMgr = AAbstractInstanceManager::GetInstanceManager(LWSub->GetWorld());
	const AFGBuildable* CDO = Cast<AFGBuildable>(BuildableClass->GetDefaultObject(false));
	if (!IsValid(InstMgr) || !IsValid(CDO))
	{
		return;
	}

	TArray<FInstanceData> BaseInstances;
	CDO->CreateLightweightBuildableInstanceData(RuntimeData->TypeSpecificData, BaseInstances);
	if (BaseInstances.Num() == 0)
	{
		if (const UAbstractInstanceDataObject* DataObj = CDO->GetLightweightInstanceData())
		{
			BaseInstances = DataObj->GetInstanceData();
		}
	}
	if (BaseInstances.Num() != RuntimeData->Handles.Num())
	{
		if (!GLoggedLWMismatchClasses.Contains(BuildableClass.Get()))
		{
			GLoggedLWMismatchClasses.Add(BuildableClass.Get());
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FantisMaterialFinishes: Lightweight instance count mismatch on '%s' (BaseInstances=%d, Handles=%d, Idx=%d)."),
				*BuildableClass->GetName(),
				BaseInstances.Num(),
				RuntimeData->Handles.Num(),
				RuntimeIndex);
		}
		return;
	}

	const bool bMonolithicArch = IsMonolithicArchBuildableClass(BuildableClass.Get());
	const TArray<float>& CustFloats = RuntimeData->CustomizationData.Data;
	// Strictly match Satisfactory's handle-ownership invariant: TempBuildable while an active temporary exists,
	// otherwise LWSub (NEVER fall back to OldOwner, which could be a stale pooled TempBuildable!).
	AActor* TargetOwner = IsValid(TempBuildable)
		? static_cast<AActor*>(TempBuildable)
		: static_cast<AActor*>(LWSub);

	for (int32 i = 0; i < BaseInstances.Num(); ++i)
	{
		FInstanceOwnerHandlePtr& OldHandle = RuntimeData->Handles[i];
		if (!OldHandle.IsValid() || !OldHandle->IsInstanced())
		{
			continue;
		}

		FInstanceData ModEntry = BaseInstances[i];
		if (!IsValid(ModEntry.StaticMesh))
		{
			continue;
		}
		const TArray<FStaticMaterial>& StaticMats = ModEntry.StaticMesh->GetStaticMaterials();
		const int32 NumSlots = FMath::Max(StaticMats.Num(), ModEntry.OverridenMaterials.Num());
		if (NumSlots <= 0)
		{
			continue;
		}

		TArray<TObjectPtr<UMaterialInterface>> FinalMats;
		FinalMats.SetNum(NumSlots);
		bool bHasClassifiable = false;
		bool bAnyOverride = false;

		for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
		{
			UMaterialInterface* OrigMat =
				(ModEntry.OverridenMaterials.IsValidIndex(SlotIdx) && IsValid(ModEntry.OverridenMaterials[SlotIdx]))
					? ModEntry.OverridenMaterials[SlotIdx].Get()
					: (StaticMats.IsValidIndex(SlotIdx) ? StaticMats[SlotIdx].MaterialInterface.Get() : nullptr);

			const EFantisMaterialChannel SlotChannel = ClassifyMaterialInterface(OrigMat);
			UMaterialInterface* TargetMat = OrigMat;
			if (SlotChannel != EFantisMaterialChannel::None)
			{
				bHasClassifiable = true;
				EFantisMaterialChannel EffectiveChannel = SlotChannel;
				const uint8 DesiredId = ResolveActiveFinishForSlot(Quad, SlotChannel, bMonolithicArch, EffectiveChannel);
				if (DesiredId != 0)
				{
					if (UMaterialInterface* FinMat = ResolveFinishMaterialOnClient(EffectiveChannel, DesiredId, OrigMat))
					{
						TargetMat = FinMat;
						bAnyOverride = true;
					}
				}
			}
			FinalMats[SlotIdx] = TargetMat;
		}

		if (!bHasClassifiable)
		{
			continue;
		}

		TSharedPtr<FInstanceHandleMetadata> SavedMetadata = OldHandle->Metadata;
		if (!SavedMetadata.IsValid())
		{
			TSharedPtr<FLightweightBuildableInstanceHandleMetadata> FreshMeta = MakeShared<FLightweightBuildableInstanceHandleMetadata>();
			FreshMeta->BuildableClass = BuildableClass;
			FreshMeta->BuildableID = RuntimeIndex;
			SavedMetadata = FreshMeta;
		}

		TArray<float> DesiredCustomData = (CustFloats.Num() > 0)
			? CustFloats
			: OldHandle->GetCustomData();
		if (bNeutralizePreviewPaint)
		{
			DesiredCustomData = MakeNeutralCustomDataArray(DesiredCustomData);
		}

		// Fast no-op path: skip destructive RemoveInstance + SetInstanced when mesh, owner, and all slot materials already match.
		if (const ULightweightHierarchicalInstancedStaticMeshComponent* OldHism = OldHandle->GetInstanceComponent();
			IsValid(OldHism) && OldHism->GetStaticMesh() == ModEntry.StaticMesh && OldHandle->GetOwner() == TargetOwner)
		{
			bool bAllSlotsMatch = true;
			for (int32 SlotIdx = 0; SlotIdx < NumSlots; ++SlotIdx)
			{
				if (OldHism->GetMaterial(SlotIdx) != FinalMats[SlotIdx].Get())
				{
					bAllSlotsMatch = false;
					break;
				}
			}
			if (bAllSlotsMatch)
			{
				if (!OldHandle->Metadata.IsValid())
				{
					OldHandle->Metadata = SavedMetadata;
				}
				if (DesiredCustomData.Num() > 0)
				{
					AAbstractInstanceManager::SetCustomPrimitiveDataOnHandle(OldHandle, DesiredCustomData, true);
				}
				if (IsValid(TempBuildable) && TempBuildable->mInstanceHandles.IsValidIndex(i) && TempBuildable->mInstanceHandles[i] != OldHandle)
				{
					TempBuildable->mInstanceHandles[i] = OldHandle;
				}
				continue;
			}
		}

		if (bAnyOverride)
		{
			ModEntry.OverridenMaterials = MoveTemp(FinalMats);
		}
		ModEntry.NumCustomDataFloats = FMath::Max(ModEntry.NumCustomDataFloats, static_cast<int32>(BUILDABLE_CUSTOM_DATA_NUM));

		const bool bWasHidden = IsInstanceHandleBigOffsetHidden(OldHandle);
		InstMgr->RemoveInstance(OldHandle);

		FInstanceOwnerHandlePtr NewHandle;
		InstMgr->SetInstanced(TargetOwner, RuntimeData->Transform, ModEntry, NewHandle, bWasHidden);
		if (NewHandle.IsValid())
		{
			NewHandle->SetOwner(TargetOwner);
			NewHandle->Metadata = SavedMetadata;
			if (DesiredCustomData.Num() > 0)
			{
				AAbstractInstanceManager::SetCustomPrimitiveDataOnHandle(NewHandle, DesiredCustomData, true);
			}
		}
		RuntimeData->Handles[i] = NewHandle;
		if (IsValid(TempBuildable) && TempBuildable->mInstanceHandles.IsValidIndex(i))
		{
			TempBuildable->mInstanceHandles[i] = NewHandle;
		}
	}
#else
	(void)LWSub;
	(void)BuildableClass;
	(void)RuntimeIndex;
	(void)Quad;
	(void)bNeutralizePreviewPaint;
#endif
}

void FFantisMaterialFinishRuntime::OnLightweightAddedFromData(
	AFGLightweightBuildableSubsystem* LWSub,
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 OutIndex)
{
	EnsureSkinActorDataAssignedForClass(BuildableClass);
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(LWSub) || OutIndex == INDEX_NONE)
	{
		return;
	}
	if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(LWSub->GetWorld()))
	{
		const uint32 Packed = Sub->GetLightweightPackedFinishes(BuildableClass, OutIndex);
		if (Packed != 0u)
		{
			ApplyLightweightFinishes(LWSub, BuildableClass, OutIndex, FFantisMaterialFinishQuad::Unpack(Packed));
		}
	}
#else
	(void)LWSub;
	(void)OutIndex;
#endif
}

void FFantisMaterialFinishRuntime::OnLightweightAddedFromRep(
	AFGLightweightBuildableSubsystem* LWSub,
	const TSubclassOf<AFGBuildable> BuildableClass,
	const int32 RuntimeIndex)
{
	EnsureSkinActorDataAssignedForClass(BuildableClass);
#if !UE_SERVER
	if (IsRunningDedicatedServer() || !IsValid(LWSub) || RuntimeIndex == INDEX_NONE)
	{
		return;
	}
	if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(LWSub->GetWorld()))
	{
		const uint32 Packed = Sub->GetLightweightPackedFinishes(BuildableClass, RuntimeIndex);
		if (Packed != 0u)
		{
			ApplyLightweightFinishes(LWSub, BuildableClass, RuntimeIndex, FFantisMaterialFinishQuad::Unpack(Packed));
		}
	}
#else
	(void)LWSub;
	(void)RuntimeIndex;
#endif
}

void FFantisMaterialFinishRuntime::OnLightweightFindOrSpawnTemp(
	AFGLightweightBuildableSubsystem* LWSub,
	const TSubclassOf<AFGBuildable> BuildableClass,
	AFGBuildable* TempBuildable,
	const int32 RuntimeIndex)
{
	if (!IsValid(LWSub) || !IsValid(TempBuildable))
	{
		return;
	}
	SyncSkinClassForLiveActor(TempBuildable);
	(void)BuildableClass;
	(void)RuntimeIndex;
}

// ============================================================================
// 8. Runtime Hooks (Win64 ABI Safe — Primary-Base Methods Only)
// ============================================================================

void FFantisMaterialFinishRuntime::InstallRuntimeHooks()
{
	if (GHooksInstalled)
	{
		return;
	}
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	// 1. Intercept Build Gun Paint execution when applying one of our 4-channel SkinDescs
	GServerExecutePaintHandle = SUBSCRIBE_UOBJECT_METHOD(
		UFGBuildGunStatePaint,
		Server_ExecutePaint_Implementation,
		[](auto& Scope, UFGBuildGunStatePaint* Self, uint8 /*Mode*/, FFactoryCustomizationData CustomizationData, AActor* HitActor)
		{
			if (!IsValid(Self) || !IsValid(HitActor) || !CustomizationData.SkinDesc)
			{
				return;
			}
			if (!CustomizationData.SkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
			{
				return;
			}
			const UFFMaterialFinishSkinDesc* SkinCDO = Cast<UFFMaterialFinishSkinDesc>(CustomizationData.SkinDesc->GetDefaultObject());
			AFGBuildable* Target = Cast<AFGBuildable>(HitActor);
			if (!IsValid(SkinCDO) || !IsValid(Target))
			{
				Scope.Cancel();
				return;
			}

			if (!Target->HasAuthority())
			{
				UE_LOG(LogFantisFactory, Warning,
					TEXT("FantisMaterialFinishes: Rejected non-authority Server_ExecutePaint for '%s' on '%s'."),
					*CustomizationData.SkinDesc->GetName(),
					*Target->GetClass()->GetName());
				Scope.Cancel();
				return;
			}

			UWorld* World = Target->GetWorld();
			const bool bIsResetFinish = SkinCDO->bIsResetAll || (SkinCDO->FinishId == 0);
			if (!bIsResetFinish)
			{
				if (GSkinToRecipeClass.Num() == 0)
				{
					ConfigureDescriptorsAndSchematics();
				}
				const TSubclassOf<UFFMaterialFinishSkinDesc> SkinKey(CustomizationData.SkinDesc.Get());
				const TSubclassOf<UFGRecipe>* RecipeClsPtr = GSkinToRecipeClass.Find(SkinKey);
				AFGRecipeManager* RecipeMgr = AFGRecipeManager::Get(World);
				const bool bRecipeAvailable = RecipeClsPtr && (*RecipeClsPtr) && IsValid(RecipeMgr)
					&& (RecipeMgr->IsRecipeAvailable(*RecipeClsPtr)
						|| RecipeMgr->IsCustomizationRecipeAvailable(TSubclassOf<UFGCustomizationRecipe>(RecipeClsPtr->Get())));
				if (!bRecipeAvailable)
				{
					UE_LOG(LogFantisFactory, Warning,
						TEXT("FantisMaterialFinishes: Rejected locked/unavailable finish '%s' on '%s'."),
						*CustomizationData.SkinDesc->GetName(),
						*Target->GetClass()->GetName());
					Scope.Cancel();
					return;
				}
			}

			const uint8 Mask = SyncSkinClassForLiveActor(Target);
			if (!IsFinishValidForMask(Mask, SkinCDO->GetChannelEnum(), SkinCDO->bIsResetAll))
			{
				Scope.Cancel();
				return;
			}

			ClearHoverPreviewForActor(Target);

			AFGLightweightBuildableSubsystem* LWSub = AFGLightweightBuildableSubsystem::Get(World);
			const int32 RuntimeIdx = SafeGetLightweightRuntimeIndex(LWSub, Target);
			if (!bIsResetFinish)
			{
				ResetVanillaColorAndFinishToStock(Target, LWSub, RuntimeIdx);
			}
			uint32 AppliedPacked = 0u;

			if (RuntimeIdx != INDEX_NONE)
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
				{
					AppliedPacked = Sub->SetLightweightFinishChannel(
						Target->GetClass(),
						RuntimeIdx,
						Target->GetActorLocation(),
						SkinCDO->GetChannelEnum(),
						SkinCDO->FinishId,
						SkinCDO->bIsResetAll);
				}
			}
			else
			{
				const bool bSplinePipe = IsSplinePipeBuildableClass(Target->GetClass());
				const bool bMonolithicArch = !bSplinePipe && IsMonolithicArchBuildableClass(Target->GetClass());
				FFantisMaterialFinishQuad Quad = bSplinePipe
					? ApplySplinePipeFinishToQuad(
						GetCurrentQuadForActor(Target),
						SkinCDO->GetChannelEnum(),
						SkinCDO->FinishId,
						SkinCDO->bIsResetAll)
					: ApplyFinishToQuad(
						GetCurrentQuadForActor(Target),
						SkinCDO->GetChannelEnum(),
						SkinCDO->FinishId,
						SkinCDO->bIsResetAll,
						bMonolithicArch);

				const uint32 NewPacked = Quad.Pack();
				AppliedPacked = NewPacked;
				if (NewPacked == 0u)
				{
					if (UFFMaterialFinishComponent* Comp = FindFinishComponent(Target))
					{
						Comp->SetPackedFinishes(0u);
					}
					else
					{
						ApplyActorFinishes(Target, Quad);
					}
				}
				else if (UFFMaterialFinishComponent* Comp = FindOrCreateFinishComponent(Target))
				{
					Comp->SetPackedFinishes(NewPacked);
				}

				AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World);
				if (IsValid(Sub))
				{
					Sub->SetActorFinishPacked(Target, NewPacked);
				}

				// Mirror spline pipeline finishes onto its paired FlowIndicator cage (both SaveGame component & replicated ActorEntries)
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Target))
				{
					if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
					{
						ClearHoverPreviewForActor(FlowInd);
						if (NewPacked == 0u)
						{
							if (UFFMaterialFinishComponent* FlowComp = FindFinishComponent(FlowInd))
							{
								FlowComp->SetPackedFinishes(0u);
							}
							else
							{
								ApplyActorFinishes(FlowInd, Quad);
							}
						}
						else if (UFFMaterialFinishComponent* FlowComp = FindOrCreateFinishComponent(FlowInd))
						{
							FlowComp->SetPackedFinishes(NewPacked);
						}
						if (IsValid(Sub))
						{
							Sub->SetActorFinishPacked(FlowInd, NewPacked);
						}
					}
				}
			}

			UE_LOG(LogFantisFactory, Log,
				TEXT("FantisMaterialFinishes: Applied '%s' to '%s' (Mask=0x%X, Packed=0x%08X, LW=%d)."),
				*CustomizationData.SkinDesc->GetName(),
				*Target->GetClass()->GetName(),
				static_cast<uint32>(Mask),
				AppliedPacked,
				(RuntimeIdx != INDEX_NONE) ? 1 : 0);

			// Cancel vanilla Server_ExecutePaint so vanilla does not overwrite FICSMAS SkinDesc or clobber other channels!
			Scope.Cancel();
		});

	// 1b. Keep replicated ActorEntries bStockVanillaPaint in sync when a player later applies
	// a vanilla swatch or metallic paint finish on top of a building that carries a FantisFactory finish.
	GServerExecutePaintAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStatePaint,
		Server_ExecutePaint_Implementation,
		[](UFGBuildGunStatePaint* /*Self*/, uint8 /*Mode*/, FFactoryCustomizationData CustomizationData, AActor* HitActor)
		{
			if (CustomizationData.SkinDesc && CustomizationData.SkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
			{
				return;
			}
			AFGBuildable* Target = Cast<AFGBuildable>(HitActor);
			if (!IsValid(Target) || !Target->HasAuthority() || Target->GetIsLightweightTemporary())
			{
				return;
			}
			if (UWorld* World = Target->GetWorld(); IsValid(World) && World->IsGameWorld())
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
				{
					Sub->RefreshActorVanillaPaintFlag(Target);
					if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Target))
					{
						if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
						{
							Sub->RefreshActorVanillaPaintFlag(FlowInd);
						}
					}
				}
			}
		});

	// 2. Re-apply finishes & lazily sync mFactorySkinClass on AFGBuildable::BeginPlay
	GBuildableBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildable,
		BeginPlay,
		[](AFGBuildable* Self)
		{
			if (!IsValid(Self))
			{
				return;
			}
			UWorld* World = Self->GetWorld();
			if (!IsValid(World) || !World->IsGameWorld())
			{
				return;
			}
			SyncSkinClassForLiveActor(Self);
			UFFMaterialFinishComponent* Comp = FindFinishComponent(Self);
			if (Comp)
			{
				EnsureFinishComponentAttached(Self, Comp);
				if (Self->HasAuthority() && Comp->PackedFinishes != 0u)
				{
					if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
					{
						Sub->SetActorFinishPacked(Self, Comp->PackedFinishes);
						if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Self))
						{
							if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
							{
								Sub->SetActorFinishPacked(FlowInd, Comp->PackedFinishes);
							}
						}
					}
				}
			}
			if (Self->HasAuthority() && (!IsValid(Comp) || Comp->PackedFinishes == 0u))
			{
				if (AFGBuildablePipelineFlowIndicator* FlowInd = Cast<AFGBuildablePipelineFlowIndicator>(Self))
				{
					if (AFGBuildablePipeline* OwningPipe = GetOwningPipelineForFlowIndicator(FlowInd); IsValid(OwningPipe))
					{
						if (UFFMaterialFinishComponent* PipeComp = FindFinishComponent(OwningPipe);
							IsValid(PipeComp) && PipeComp->PackedFinishes != 0u)
						{
							if (UFFMaterialFinishComponent* FlowComp = FindOrCreateFinishComponent(FlowInd))
							{
								FlowComp->SetPackedFinishes(PipeComp->PackedFinishes);
							}
						}
					}
				}
			}
			if (IsRunningDedicatedServer())
			{
				return;
			}
			const FFantisMaterialFinishQuad Quad = GetCurrentQuadForActor(Self);
			if (!Quad.IsDefault())
			{
				ApplyActorFinishes(Self, Quad);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Self))
				{
					ScheduleFlowIndicatorFinishSync(Pipeline);
				}
			}
		});

	// 2-bis. Evict destroyed full actors from AFFMaterialFinishSubsystem::ActorEntries on authority
	GBuildableEndPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildable,
		EndPlay,
		[](AFGBuildable* Self, const EEndPlayReason::Type EndPlayReason)
		{
			if (!IsValid(Self) || EndPlayReason != EEndPlayReason::Destroyed || !Self->HasAuthority())
			{
				return;
			}
			if (Self->GetIsLightweightTemporary())
			{
				return;
			}
			if (UWorld* World = Self->GetWorld(); IsValid(World) && World->IsGameWorld())
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(World))
				{
					Sub->RemoveActorFinish(Self);
				}
			}
		});

#if !UE_SERVER
	// 2a. Re-apply finishes after Blueprint/normal build effects finish restoring real meshes/instances
	GBuildableBuildEffectFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildable,
		OnBuildEffectFinished,
		[](AFGBuildable* Self)
		{
			if (IsRunningDedicatedServer() || !IsValid(Self))
			{
				return;
			}
			UWorld* World = Self->GetWorld();
			if (!IsValid(World) || !World->IsGameWorld())
			{
				return;
			}
			const FFantisMaterialFinishQuad Quad = GetCurrentQuadForActor(Self);
			if (!Quad.IsDefault())
			{
				ApplyActorFinishes(Self, Quad);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Self))
				{
					ScheduleFlowIndicatorFinishSync(Pipeline);
				}
			}
		});

	GBuildableLegacyBuildEffectFinishedHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildable,
		OnLegacyBuildEffectFinished,
		[](AFGBuildable* Self)
		{
			if (IsRunningDedicatedServer() || !IsValid(Self))
			{
				return;
			}
			UWorld* World = Self->GetWorld();
			if (!IsValid(World) || !World->IsGameWorld())
			{
				return;
			}
			const FFantisMaterialFinishQuad Quad = GetCurrentQuadForActor(Self);
			if (!Quad.IsDefault())
			{
				ApplyActorFinishes(Self, Quad);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Self))
				{
					ScheduleFlowIndicatorFinishSync(Pipeline);
				}
			}
		});

	// 2a-ter. Re-apply active material finishes after vanilla OnRep_CustomizationData overwrites
	// materials/custom primitive data (e.g. Pipeline->SetCustomizationData_Native forwarding onto FlowIndicator).
	GBuildableOnRepCustDataHandle = SUBSCRIBE_METHOD_AFTER(
		AFGBuildable::OnRep_CustomizationData,
		[](AFGBuildable* Self)
		{
			if (IsRunningDedicatedServer() || !IsValid(Self) || Self->GetIsLightweightTemporary())
			{
				return;
			}
			UWorld* World = Self->GetWorld();
			if (!IsValid(World) || !World->IsGameWorld())
			{
				return;
			}
			const FFantisMaterialFinishQuad Quad = GetCurrentQuadForActor(Self);
			if (!Quad.IsDefault())
			{
				ApplyActorFinishes(Self, Quad);
				if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Self))
				{
					ScheduleFlowIndicatorFinishSync(Pipeline);
				}
			}
		});

	// 2a-bis. Suppress vanilla mPreviewActor for our 4-channel SkinDescs so vanilla doesn't spawn an
	// orange/white CDO duplicate actor directly over our live finish hover preview.
	GSpawnPreviewActorHandle = SUBSCRIBE_METHOD(
		UFGBuildGunStatePaint::SpawnPreviewActor,
		[](auto& Scope, UFGBuildGunStatePaint* Self, AFGBuildable* /*AimedAtBuildable*/, TSubclassOf<UFGRecipe> /*Recipe*/, TSubclassOf<UFGFactoryCustomizationDescriptor_Material>& /*TargetMaterialDesc*/)
		{
			if (IsRunningDedicatedServer() || !IsValid(Self))
			{
				return;
			}
			if (Self->mActiveSkinDesc
				&& Self->mActiveSkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass())
				&& !Self->mActiveMaterialDesc)
			{
				Scope.Cancel();
			}
		});
#endif

	// 2b. Sync mFactorySkinClass on aimed buildable before/after Paint TickState and drive hover preview
	GTickStateBeforeHandle = SUBSCRIBE_UOBJECT_METHOD(
		UFGBuildGunStatePaint,
		TickState_Implementation,
		[](auto& /*Scope*/, UFGBuildGunStatePaint* Self, float /*DeltaTime*/)
		{
			if (!IsValid(Self) || !Self->mActiveSkinDesc || !Self->mActiveSkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
			{
				return;
			}
			if (AFGBuildable* Aimed = Cast<AFGBuildable>(Self->mCurrentlyAimedAtActor))
			{
				SyncSkinClassForLiveActor(Aimed);
			}
			if (AFGBuildable* Target = Cast<AFGBuildable>(Self->mCurrentCustomizationTarget))
			{
				if (Target != Self->mCurrentlyAimedAtActor)
				{
					SyncSkinClassForLiveActor(Target);
				}
			}
		});

	GTickStateAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStatePaint,
		TickState_Implementation,
		[](UFGBuildGunStatePaint* Self, float /*DeltaTime*/)
		{
			if (!IsValid(Self))
			{
				return;
			}
			if (!Self->mActiveSkinDesc || !Self->mActiveSkinDesc->IsChildOf(UFFMaterialFinishSkinDesc::StaticClass()))
			{
				RestoreActiveHoverPreview();
				return;
			}
			DestroyLeftoverPreviewActor(Self);
			AFGBuildable* Aimed = Cast<AFGBuildable>(Self->mCurrentlyAimedAtActor);
			const bool bHadSkinClassBefore = (IsValid(Aimed) && Aimed->mFactorySkinClass != nullptr);
			uint8 Mask = ChannelMask_None;
			if (IsValid(Aimed))
			{
				Mask = SyncSkinClassForLiveActor(Aimed);
				if (!Self->mHitCanApplySkin && (bHadSkinClassBefore || Aimed->mFactorySkinClass == nullptr))
				{
					LogHoverRejectionOnce(Self, Aimed, Mask);
				}
			}
			UpdateHoverPreviewFromTick(Self, Aimed);
		});

	GEndStateAfterHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStatePaint,
		EndState_Implementation,
		[](UFGBuildGunStatePaint* /*Self*/)
		{
			RestoreActiveHoverPreview();
		});

	// 3. Lightweight buildables lifecycle (client & server sync; client-only visual apply inside helpers)
	GLWAddFromDataHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::AddFromBuildableInstanceData,
		[](const int32& OutIndex, AFGLightweightBuildableSubsystem* Self, TSubclassOf<AFGBuildable> BuildableClass, FRuntimeBuildableInstanceData& /*Data*/, bool /*bFromSave*/, int32 /*SaveIdx*/, uint16 /*ConstructId*/, AActor* /*Instigator*/, int32 /*BpIdx*/)
		{
			OnLightweightAddedFromData(Self, BuildableClass, OutIndex);
		});

	GLWAddFromBuildableHandle = SUBSCRIBE_METHOD(
		AFGLightweightBuildableSubsystem::AddFromBuildable,
		[](auto& Scope, AFGLightweightBuildableSubsystem* Self, AFGBuildable* Buildable, AActor* Instigator, AFGBlueprintProxy* BlueprintProxy)
		{
			UClass* BuildClass = nullptr;
			FVector Location = FVector::ZeroVector;
			uint32 RawPacked = 0u;
			uint32 PendingPacked = 0u;
			if (IsValid(Self) && Self->HasAuthority() && IsValid(Buildable))
			{
				RawPacked = GetCurrentQuadForActor(Buildable).Pack();
				uint32 ResolvedPacked = RawPacked;
				if (GPendingSampledConstructStack.Num() > 0)
				{
					const FPendingSampledConstruct& Top = GPendingSampledConstructStack.Last();
					ResolvedPacked = ResolveSampledConstructFinishPacked(
						/*bHasParentHologram=*/false,
						/*bIsBlueprintHologram=*/(BlueprintProxy != nullptr),
						/*bExactClassMatch=*/(Top.ExpectedClass == Buildable->GetClass()),
						Top.PackedFinishes,
						RawPacked);
				}
				if (ResolvedPacked != 0u)
				{
					BuildClass = Buildable->GetClass();
					Location = Buildable->GetActorLocation();
					PendingPacked = ResolvedPacked;
				}
			}

			const int32 OutIndex = Scope(Self, Buildable, Instigator, BlueprintProxy);
			if (PendingPacked != 0u && OutIndex != INDEX_NONE && IsValid(Self) && IsValid(BuildClass))
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
				{
					Sub->SetLightweightFinishPacked(BuildClass, OutIndex, Location, PendingPacked);
					if (RawPacked == 0u)
					{
						UE_LOG(LogFantisFactory, Log,
							TEXT("FantisMaterialFinishes[SampleBuild LW]: Applied sampled finish Packed=0x%08X to '%s' Idx=%d."),
							PendingPacked,
							*BuildClass->GetName(),
							OutIndex);
					}
				}
			}
		});

	GLWAddFromRepHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::AddFromReplicatedData,
		[](AFGLightweightBuildableSubsystem* Self, TSubclassOf<AFGBuildable> BuildableClass, TSubclassOf<UFGRecipe> /*Recipe*/, const FLightweightBuildableReplicationItem& RepItem, int32 /*MaxSize*/, AActor* /*Instigator*/, int32 /*BpIdx*/)
		{
			OnLightweightAddedFromRep(Self, BuildableClass, RepItem.Index);
		});

	GLWFindOrSpawnTempHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::FindOrSpawnBuildableForRuntimeData,
		[](FInstanceToTemporaryBuildable* const& OutTemp, AFGLightweightBuildableSubsystem* Self, TSubclassOf<AFGBuildable> BuildableClass, FRuntimeBuildableInstanceData* /*Data*/, int32 RuntimeIndex, bool& /*OutDidSpawn*/)
		{
			if (OutTemp && IsValid(OutTemp->Buildable))
			{
				OnLightweightFindOrSpawnTemp(Self, BuildableClass, OutTemp->Buildable, RuntimeIndex);
			}
		});

	GLWGetRuntimeIdxHandle = SUBSCRIBE_METHOD(
		AFGLightweightBuildableSubsystem::GetRuntimeDataIndexForBuildable,
		[](auto& Scope, AFGLightweightBuildableSubsystem* Self, AFGBuildable* Buildable)
		{
			Scope.Override(ResolveLightweightRuntimeDataIndex(Self, Buildable));
		});

#if !UE_SERVER
	GLWCopyTempCustHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::CopyCustomizationDataFromTemporaryToInstance,
		[](AFGLightweightBuildableSubsystem* Self, AFGBuildable* TempBuildable)
		{
			if (IsRunningDedicatedServer() || !IsValid(Self) || !IsValid(TempBuildable)) return;
			const int32 Idx = SafeGetLightweightRuntimeIndex(Self, TempBuildable);
			if (Idx == INDEX_NONE) return;
			if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
			{
				const uint32 Packed = Sub->GetLightweightPackedFinishes(TempBuildable->GetClass(), Idx);
				if (Packed != 0u)
				{
					ApplyLightweightFinishes(Self, TempBuildable->GetClass(), Idx, FFantisMaterialFinishQuad::Unpack(Packed));
				}
			}
		});
#endif // !UE_SERVER

	GLWRemoveByIdxHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::RemoveByInstanceIndex,
		[](AFGLightweightBuildableSubsystem* Self, TSubclassOf<AFGBuildable> BuildableClass, int32 InstanceIndex)
		{
			if (!IsValid(Self)) return;
			if (Self->HasAuthority())
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
				{
					Sub->RemoveLightweightEntry(BuildableClass, InstanceIndex);
				}
			}
			else
			{
				ClearHoverPreviewForLightweight(BuildableClass.Get(), InstanceIndex);
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
				{
					Sub->EvictLocalLookupForRemovedIndex(BuildableClass, InstanceIndex);
				}
			}
		});

	GLWInvalidateIdxHandle = SUBSCRIBE_METHOD_AFTER(
		AFGLightweightBuildableSubsystem::InvalidateRuntimeInstanceDataForIndex,
		[](AFGLightweightBuildableSubsystem* Self, TSubclassOf<AFGBuildable> BuildableClass, int32 Index)
		{
			if (!IsValid(Self)) return;
			if (Self->HasAuthority())
			{
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
				{
					Sub->RemoveLightweightEntry(BuildableClass, Index);
				}
			}
			else
			{
				ClearHoverPreviewForLightweight(BuildableClass.Get(), Index);
				if (AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(Self->GetWorld()))
				{
					Sub->EvictLocalLookupForRemovedIndex(BuildableClass, Index);
				}
			}
		});

	// 4. Middle-click Sample & Build: replicate sampled finishes on AFGBuildGun channel and apply on ConstructInstance
	GBuildGunBeginPlayHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		AFGBuildGun,
		BeginPlay,
		[](AFGBuildGun* Self)
		{
			if (!IsValid(Self) || !Self->HasAuthority())
			{
				return;
			}
			UWorld* World = Self->GetWorld();
			if (!IsValid(World) || !World->IsGameWorld())
			{
				return;
			}
			FindOrCreatePlayerFinishComponent(Self);
		});

	GOnActorSampledHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStateBuild,
		OnActorSampled_Implementation,
		[](UFGBuildGunStateBuild* Self, AActor* Actor)
		{
			if (!IsValid(Self))
			{
				return;
			}
			AFGBuildGun* BuildGun = Self->GetBuildGun();
			if (!IsValid(BuildGun) || !BuildGun->IsLocalInstigator())
			{
				return;
			}
			UFFMaterialFinishPlayerComponent* PlayerComp = BuildGun->HasAuthority()
				? FindOrCreatePlayerFinishComponent(BuildGun)
				: FindPlayerFinishComponent(BuildGun);
			if (!IsValid(PlayerComp))
			{
				UE_LOG(LogFantisFactory, Warning,
					TEXT("FantisMaterialFinishes[Sample]: Missing UFFMaterialFinishPlayerComponent on BuildGun during OnActorSampled."));
				return;
			}

			uint32 Packed = 0u;
			TSubclassOf<AFGBuildable> SampledClass;
			if (AFGBuildable* SampledBuildable = Cast<AFGBuildable>(Actor); IsValid(SampledBuildable))
			{
				if (AFGBuildablePipelineFlowIndicator* FlowInd = Cast<AFGBuildablePipelineFlowIndicator>(SampledBuildable))
				{
					if (AFGBuildablePipeline* OwningPipe = GetOwningPipelineForFlowIndicator(FlowInd); IsValid(OwningPipe))
					{
						SampledClass = OwningPipe->GetClass();
						Packed = GetCurrentQuadForActor(OwningPipe).Pack();
					}
				}
				if (Packed == 0u)
				{
					Packed = GetCurrentQuadForActor(SampledBuildable).Pack();
					if (!SampledClass)
					{
						SampledClass = SampledBuildable->GetClass();
					}
				}
			}

			PlayerComp->SetSampledFinishFromLocalClient(Packed, (Packed != 0u) ? SampledClass : nullptr);
			if (Packed != 0u && IsValid(SampledClass))
			{
				UE_LOG(LogFantisFactory, Log,
					TEXT("FantisMaterialFinishes[Sample]: Sampled actor '%s' Packed=0x%08X."),
					*SampledClass->GetName(),
					Packed);
			}
		});

	GOnLWSampledHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStateBuild,
		OnLightweightBuildableSampled_Implementation,
		[](UFGBuildGunStateBuild* Self, FLightweightBuildableInstanceRef& BuildableInstance)
		{
			if (!IsValid(Self))
			{
				return;
			}
			AFGBuildGun* BuildGun = Self->GetBuildGun();
			if (!IsValid(BuildGun) || !BuildGun->IsLocalInstigator())
			{
				return;
			}
			UFFMaterialFinishPlayerComponent* PlayerComp = BuildGun->HasAuthority()
				? FindOrCreatePlayerFinishComponent(BuildGun)
				: FindPlayerFinishComponent(BuildGun);
			if (!IsValid(PlayerComp))
			{
				UE_LOG(LogFantisFactory, Warning,
					TEXT("FantisMaterialFinishes[Sample]: Missing UFFMaterialFinishPlayerComponent on BuildGun during OnLightweightBuildableSampled."));
				return;
			}

			const TSubclassOf<AFGBuildable> Cls = BuildableInstance.GetBuildableClass();
			const int32 RuntimeIdx = ResolveRuntimeIndexFromLightweightRef(BuildableInstance);
			uint32 Packed = 0u;
			if (IsValid(Cls) && RuntimeIdx != INDEX_NONE)
			{
				if (const AFFMaterialFinishSubsystem* Sub = AFFMaterialFinishSubsystem::Get(BuildGun->GetWorld()))
				{
					Packed = Sub->GetLightweightPackedFinishes(Cls, RuntimeIdx);
				}
			}

			PlayerComp->SetSampledFinishFromLocalClient(Packed, (Packed != 0u) ? Cls : nullptr);
			if (Packed != 0u && IsValid(Cls))
			{
				UE_LOG(LogFantisFactory, Log,
					TEXT("FantisMaterialFinishes[Sample]: Sampled lightweight '%s' Idx=%d Packed=0x%08X."),
					*Cls->GetName(),
					RuntimeIdx,
					Packed);
			}
		});

	GBuildSetActiveRecipeHandle = SUBSCRIBE_METHOD_AFTER(
		UFGBuildGunStateBuild::SetActiveRecipe,
		[](UFGBuildGunStateBuild* Self, TSubclassOf<UFGRecipe> /*Recipe*/)
		{
			AFGBuildGun* BuildGun = IsValid(Self) ? Self->GetBuildGun() : nullptr;
			if (!IsValid(BuildGun) || !BuildGun->IsLocalInstigator())
			{
				return;
			}
			if (UFFMaterialFinishPlayerComponent* PlayerComp = FindPlayerFinishComponent(BuildGun))
			{
				PlayerComp->SetSampledFinishFromLocalClient(0u, nullptr);
			}
		});

	GBuildEndStateHandle = SUBSCRIBE_UOBJECT_METHOD_AFTER(
		UFGBuildGunStateBuild,
		EndState_Implementation,
		[](UFGBuildGunStateBuild* Self)
		{
			AFGBuildGun* BuildGun = IsValid(Self) ? Self->GetBuildGun() : nullptr;
			if (!IsValid(BuildGun) || !BuildGun->IsLocalInstigator())
			{
				return;
			}
			if (UFFMaterialFinishPlayerComponent* PlayerComp = FindPlayerFinishComponent(BuildGun))
			{
				PlayerComp->SetSampledFinishFromLocalClient(0u, nullptr);
			}
		});

	GHologramConstructInstanceHandle = SUBSCRIBE_METHOD(
		AFGBuildableHologram::ConstructInstance,
		[](auto& Scope, AFGBuildableHologram* Self, const FTransform& LocalInstanceTransform, TArray<AActor*>& OutChildren, FNetConstructionID NetConstructionID, int32 ZoopInstanceCounter)
		{
			struct FScopedSampledConstructPop
			{
				bool bActive = false;
				~FScopedSampledConstructPop()
				{
					if (bActive && GPendingSampledConstructStack.Num() > 0)
					{
						GPendingSampledConstructStack.Pop();
					}
				}
			};

			FScopedSampledConstructPop Popper;
			uint32 SampledPacked = 0u;
			TSubclassOf<AFGBuildable> ExpectedSampledClass;

			if (IsValid(Self)
				&& Self->HasAuthority()
				&& Self->GetParentHologram() == nullptr
				&& !Self->IsA<AFGBlueprintHologram>())
			{
				if (AFGBuildGun* BuildGun = ResolveBuildGunForHologram(Self))
				{
					if (UFFMaterialFinishPlayerComponent* PlayerComp = FindPlayerFinishComponent(BuildGun);
						IsValid(PlayerComp)
						&& PlayerComp->SampledPackedFinishes != 0u
						&& IsValid(PlayerComp->SampledBuildableClass))
					{
						SampledPacked = PlayerComp->SampledPackedFinishes;
						ExpectedSampledClass = PlayerComp->SampledBuildableClass;
						GPendingSampledConstructStack.Add(FPendingSampledConstruct{ ExpectedSampledClass, SampledPacked });
						Popper.bActive = true;
					}
				}
			}

			AFGBuildable* Constructed = Scope(Self, LocalInstanceTransform, OutChildren, NetConstructionID, ZoopInstanceCounter);

			if (Popper.bActive && GPendingSampledConstructStack.Num() > 0)
			{
				GPendingSampledConstructStack.Pop();
				Popper.bActive = false;
			}

			if (SampledPacked != 0u
				&& IsValid(Constructed)
				&& !Constructed->IsActorBeingDestroyed()
				&& !Constructed->GetIsLightweightTemporary())
			{
				const uint32 EffectivePacked = ResolveSampledConstructFinishPacked(
					/*bHasParentHologram=*/false,
					/*bIsBlueprintHologram=*/false,
					/*bExactClassMatch=*/(Constructed->GetClass() == ExpectedSampledClass),
					SampledPacked,
					/*ExistingBlueprintPacked=*/0u);
				if (EffectivePacked != 0u && SyncSkinClassForLiveActor(Constructed) != ChannelMask_None)
				{
					if (UFFMaterialFinishComponent* Comp = FindOrCreateFinishComponent(Constructed))
					{
						Comp->SetPackedFinishes(EffectivePacked);
					}
					if (AFGBuildablePipeline* Pipeline = Cast<AFGBuildablePipeline>(Constructed))
					{
						if (AFGBuildablePipelineFlowIndicator* FlowInd = Pipeline->GetFlowIndicator(); IsValid(FlowInd))
						{
							if (UFFMaterialFinishComponent* FlowComp = FindOrCreateFinishComponent(FlowInd))
							{
								FlowComp->SetPackedFinishes(EffectivePacked);
							}
						}
					}
					UE_LOG(LogFantisFactory, Log,
						TEXT("FantisMaterialFinishes[SampleBuild]: Applied sampled finish Packed=0x%08X to '%s'."),
						EffectivePacked,
						*Constructed->GetClass()->GetName());
				}
			}
		});

	GHooksInstalled = true;
	UE_LOG(LogFantisFactory, Log, TEXT("FantisMaterialFinishes: Installed runtime Customizer finish hooks."));
}

void FFantisMaterialFinishRuntime::UninstallRuntimeHooks()
{
	if (!GHooksInstalled)
	{
		return;
	}
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStatePaint, Server_ExecutePaint_Implementation, GServerExecutePaintHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStatePaint, Server_ExecutePaint_Implementation, GServerExecutePaintAfterHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, BeginPlay, GBuildableBeginPlayHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, EndPlay, GBuildableEndPlayHandle);
#if !UE_SERVER
	UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, OnBuildEffectFinished, GBuildableBuildEffectFinishedHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildable, OnLegacyBuildEffectFinished, GBuildableLegacyBuildEffectFinishedHandle);
	UNSUBSCRIBE_METHOD(AFGBuildable::OnRep_CustomizationData, GBuildableOnRepCustDataHandle);
	UNSUBSCRIBE_METHOD(UFGBuildGunStatePaint::SpawnPreviewActor, GSpawnPreviewActorHandle);
#endif
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStatePaint, TickState_Implementation, GTickStateBeforeHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStatePaint, TickState_Implementation, GTickStateAfterHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStatePaint, EndState_Implementation, GEndStateAfterHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::AddFromBuildableInstanceData, GLWAddFromDataHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::AddFromBuildable, GLWAddFromBuildableHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::AddFromReplicatedData, GLWAddFromRepHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::FindOrSpawnBuildableForRuntimeData, GLWFindOrSpawnTempHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::GetRuntimeDataIndexForBuildable, GLWGetRuntimeIdxHandle);
#if !UE_SERVER
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::CopyCustomizationDataFromTemporaryToInstance, GLWCopyTempCustHandle);
#endif
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::RemoveByInstanceIndex, GLWRemoveByIdxHandle);
	UNSUBSCRIBE_METHOD(AFGLightweightBuildableSubsystem::InvalidateRuntimeInstanceDataForIndex, GLWInvalidateIdxHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(AFGBuildGun, BeginPlay, GBuildGunBeginPlayHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStateBuild, OnActorSampled_Implementation, GOnActorSampledHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStateBuild, OnLightweightBuildableSampled_Implementation, GOnLWSampledHandle);
	UNSUBSCRIBE_METHOD(UFGBuildGunStateBuild::SetActiveRecipe, GBuildSetActiveRecipeHandle);
	UNSUBSCRIBE_UOBJECT_METHOD(UFGBuildGunStateBuild, EndState_Implementation, GBuildEndStateHandle);
	UNSUBSCRIBE_METHOD(AFGBuildableHologram::ConstructInstance, GHologramConstructInstanceHandle);
	ClearTransientCaches();
	GHooksInstalled = false;
}
