#include "UI/FantisIconPatcher.h"

#include "Configuration/ConfigManager.h"
#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "CoreGlobals.h"
#include "Engine/AssetManager.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "FFModConfiguration.h"
#include "FGCategory.h"
#include "FGFactoryColoringTypes.h"
#include "FGIconDatabaseSubsystem.h"
#include "FGIconLibrary.h"
#include "FGSchematic.h"
#include "FantisFactoryModule.h"
#include "Misc/App.h"
#include "Misc/CoreMiscDefines.h"
#include "Misc/PackageName.h"
#include "Patching/NativeHookManager.h"
#include "Resources/FGItemDescriptor.h"
#include "Resources/FGResourceDescriptor.h"
#include "Resources/FGTapeData.h"
#include "Unlocks/FGUnlockInfoOnly.h"
#include "UI/FantisIconCore.h"
#include "UObject/UObjectIterator.h"

#if !UE_SERVER
#include "Components/Image.h"
#include "Engine/Texture2D.h"
#include "Styling/SlateBrush.h"
#endif

namespace
{
bool GHighContrastIconsEnabled = false;
bool GPrimaryIconLibraryRegistered = false;

FDelegateHandle GScanIconLibsAfterHook;
FDelegateHandle GRebuildIconDataAfterHook;

#if !UE_SERVER
struct FDescriptorIconEntry
{
	FString StandardSmallPath;
	FString StandardBigPath;
	FString Label;
};

struct FSchematicIconEntry
{
	FString StandardBigPath;
	FString StandardSmallPath;
	FVector2f BrushSize = FVector2f(256.0f, 256.0f);
	FString Label;
};

struct FCategoryIconEntry
{
	FString StandardIconPath;
	FVector2f BrushSize = FVector2f(256.0f, 256.0f);
	FString Label;
};

struct FTapeIconEntry
{
	FString StandardSmallPath;
	FString StandardBigPath;
	FString Label;
};

struct FWidgetImageIconEntry
{
	FString StandardIconPath;
	FString Label;
};

struct FUnlockInfoIconEntry
{
	FString StandardBigPath;
	FString StandardSmallPath;
	FString Label;
};

TMap<TWeakObjectPtr<UFGItemDescriptor>, FDescriptorIconEntry> GDescriptorEntries;
TMap<TWeakObjectPtr<UFGSchematic>, FSchematicIconEntry> GSchematicEntries;
TMap<TWeakObjectPtr<UFGCategory>, FCategoryIconEntry> GCategoryEntries;
TMap<TWeakObjectPtr<UFGTapeData>, FTapeIconEntry> GTapeEntries;
TMap<TWeakObjectPtr<UImage>, FWidgetImageIconEntry> GWidgetImageEntries;
TMap<TWeakObjectPtr<UFGUnlockInfoOnly>, FUnlockInfoIconEntry> GUnlockInfoEntries;

TMap<FString, FString> GHighContrastToStandardPath;
TMap<FString, TWeakObjectPtr<UTexture2D>> GLoadedTextures;
TSet<FString> GMissingTextures;

bool IsFantisIconTexturePath(const FString& Path)
{
	return Path.StartsWith(TEXT("/FantisFactoryIcons/"))
		|| Path.StartsWith(TEXT("/FantisFactoryMedia/"))
		|| Path.StartsWith(TEXT("/FantisFactory/"));
}

FString ToStdFString(const std::string& S)
{
	return FString(UTF8_TO_TCHAR(S.c_str()));
}

FString CanonicalizePackageObjectPath(const FString& InPath)
{
	if (InPath.IsEmpty())
	{
		return FString();
	}
	if (InPath.Contains(TEXT(".")))
	{
		return InPath;
	}
	int32 SlashIdx = INDEX_NONE;
	if (InPath.FindLastChar(TEXT('/'), SlashIdx) && SlashIdx + 1 < InPath.Len())
	{
		const FString AssetName = InPath.Mid(SlashIdx + 1);
		return FString::Printf(TEXT("%s.%s"), *InPath, *AssetName);
	}
	return InPath;
}

FString ResolveStandardPath(const FString& InputPath)
{
	if (InputPath.IsEmpty())
	{
		return FString();
	}
	const FString Canonical = CanonicalizePackageObjectPath(InputPath);
	if (const FString* Found = GHighContrastToStandardPath.Find(Canonical))
	{
		return *Found;
	}
	if (const FString* FoundRaw = GHighContrastToStandardPath.Find(InputPath))
	{
		return *FoundRaw;
	}
	return Canonical;
}

void RecordReverseMapping(const FString& StandardPath, const bool bSmallHint)
{
	if (StandardPath.IsEmpty())
	{
		return;
	}
	const FTCHARToUTF8 Utf8(*StandardPath);
	const std::string HcUtf8 = FantisFactoryIcons::ToHighContrastIconPath(
		std::string_view(Utf8.Get(), Utf8.Length()),
		bSmallHint);
	if (!HcUtf8.empty())
	{
		const FString HcPath = ToStdFString(HcUtf8);
		GHighContrastToStandardPath.Add(HcPath, StandardPath);
	}
}

FString ResolveTargetIconPath(const FString& StandardPath, const bool bSmallHint)
{
	if (StandardPath.IsEmpty())
	{
		return FString();
	}
	if (!GHighContrastIconsEnabled)
	{
		return StandardPath;
	}
	const FTCHARToUTF8 Utf8(*StandardPath);
	const std::string HcUtf8 = FantisFactoryIcons::ToHighContrastIconPath(
		std::string_view(Utf8.Get(), Utf8.Length()),
		bSmallHint);
	if (!HcUtf8.empty())
	{
		return ToStdFString(HcUtf8);
	}
	return StandardPath;
}

bool DoesPackageExistSafely(const FString& PkgName)
{
	if (PkgName.IsEmpty() || PkgName[0] != TEXT('/'))
	{
		return false;
	}
	const int32 SecondSlash = PkgName.Find(TEXT("/"), ESearchCase::CaseSensitive, ESearchDir::FromStart, 1);
	if (SecondSlash <= 1)
	{
		return false;
	}
	const FString MountPoint = PkgName.Left(SecondSlash + 1);
	if (!FPackageName::MountPointExists(MountPoint))
	{
		return false;
	}
	return FPackageName::DoesPackageExist(PkgName);
}

FString ResolveExistingTargetIconPath(const FString& StandardPath, const bool bSmallHint)
{
	if (StandardPath.IsEmpty())
	{
		return FString();
	}
	const FString TargetPath = ResolveTargetIconPath(StandardPath, bSmallHint);
	if (TargetPath == StandardPath || TargetPath.IsEmpty())
	{
		return StandardPath;
	}
	if (const TWeakObjectPtr<UTexture2D>* Cached = GLoadedTextures.Find(TargetPath))
	{
		if (Cached->IsValid())
		{
			return TargetPath;
		}
	}
	if (GMissingTextures.Contains(TargetPath))
	{
		return StandardPath;
	}
	const FString PkgName = FPackageName::ObjectPathToPackageName(TargetPath);
	if (!DoesPackageExistSafely(PkgName))
	{
		GMissingTextures.Add(TargetPath);
		return StandardPath;
	}
	return TargetPath;
}

UTexture2D* LoadAndCacheIconTexture(const FString& AssetPath, const FString& ContextLabel, const bool bSilentOnMissing = false)
{
	if (AssetPath.IsEmpty() || IsRunningDedicatedServer())
	{
		return nullptr;
	}
	if (const TWeakObjectPtr<UTexture2D>* Cached = GLoadedTextures.Find(AssetPath))
	{
		if (Cached->IsValid())
		{
			return Cached->Get();
		}
	}
	if (GMissingTextures.Contains(AssetPath))
	{
		return nullptr;
	}
	const FString PkgName = FPackageName::ObjectPathToPackageName(AssetPath);
	if (!DoesPackageExistSafely(PkgName))
	{
		GMissingTextures.Add(AssetPath);
		if (!bSilentOnMissing)
		{
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFantisIconPatcher[%s]: Icon package missing '%s'."),
				*ContextLabel, *AssetPath);
		}
		return nullptr;
	}
	UTexture2D* Loaded = LoadObject<UTexture2D>(nullptr, *AssetPath);
	if (!IsValid(Loaded))
	{
		GMissingTextures.Add(AssetPath);
		if (!bSilentOnMissing)
		{
			UE_LOG(LogFantisFactory, Warning,
				TEXT("FFantisIconPatcher[%s]: Failed to load icon texture '%s'."),
				*ContextLabel, *AssetPath);
		}
		return nullptr;
	}
	FFantisFactoryModule::KeepAssetAlive(Loaded);
	GLoadedTextures.Add(AssetPath, Loaded);
	return Loaded;
}

UTexture2D* LoadActiveIconWithFallback(
	const FString& StandardPath,
	const bool bSmallHint,
	const FString& ContextLabel)
{
	const FString TargetPath = ResolveTargetIconPath(StandardPath, bSmallHint);
	const bool bHasFallback = (TargetPath != StandardPath);
	if (UTexture2D* Tex = LoadAndCacheIconTexture(TargetPath, ContextLabel, bHasFallback))
	{
		return Tex;
	}
	if (bHasFallback)
	{
		return LoadAndCacheIconTexture(StandardPath, ContextLabel, false);
	}
	return nullptr;
}

void RecordTexSwap(TMap<UTexture2D*, UTexture2D*>& OutSwaps, UTexture2D* OldTex, UTexture2D* NewTex)
{
	if (IsValid(OldTex) && IsValid(NewTex) && OldTex != NewTex)
	{
		OutSwaps.Add(OldTex, NewTex);
	}
}

void RefreshLiveWidgetImages(const TMap<UTexture2D*, UTexture2D*>& SwapMap)
{
	if (SwapMap.Num() == 0 || WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}

	int32 SwappedWidgets = 0;
	for (TObjectIterator<UImage> It; It; ++It)
	{
		UImage* Img = *It;
		if (!IsValid(Img)
			|| Img->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject | RF_BeginDestroyed | RF_FinishDestroyed)
			|| Img->IsTemplate())
		{
			continue;
		}
		UTexture2D* CurrentTex = Cast<UTexture2D>(Img->GetBrush().GetResourceObject());
		if (!CurrentTex)
		{
			continue;
		}
		if (UTexture2D* const* ReplacementPtr = SwapMap.Find(CurrentTex))
		{
			if (IsValid(*ReplacementPtr))
			{
				FSlateBrush Brush = Img->GetBrush();
				Brush.SetResourceObject(*ReplacementPtr);
				Img->SetBrush(Brush);
				++SwappedWidgets;
			}
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisIconPatcher: Refreshed %d live UImage widget brush(es) after icon toggle."),
		SwappedWidgets);
}
#endif // !UE_SERVER
} // namespace

#if !UE_SERVER
bool FFantisIconPatcher::ApplyDescriptorTextures(
	UFGItemDescriptor* DescCDO,
	UTexture2D* SmallTex,
	UTexture2D* BigTex,
	TMap<UTexture2D*, UTexture2D*>* OutSwaps)
{
	if (!IsValid(DescCDO) || IsRunningDedicatedServer())
	{
		return false;
	}
	bool bModified = false;
	if (IsValid(SmallTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, DescCDO->mSmallIcon.Get(), SmallTex);
		}
		DescCDO->mSmallIcon = SmallTex;
		bModified = true;
	}
	if (IsValid(BigTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, DescCDO->mPersistentBigIcon.Get(), BigTex);
		}
		DescCDO->mPersistentBigIcon = BigTex;
		bModified = true;
	}
	if (UFGFactoryCustomizationDescriptor* CustomDesc = Cast<UFGFactoryCustomizationDescriptor>(DescCDO))
	{
		UTexture2D* CustomIconTex = IsValid(SmallTex) ? SmallTex : BigTex;
		if (IsValid(CustomIconTex))
		{
			if (OutSwaps)
			{
				RecordTexSwap(*OutSwaps, CustomDesc->mIcon.Get(), CustomIconTex);
			}
			CustomDesc->mIcon = CustomIconTex;
			bModified = true;
		}
	}
	if (UFGResourceDescriptor* ResDesc = Cast<UFGResourceDescriptor>(DescCDO))
	{
		UTexture2D* CompassTex = IsValid(SmallTex) ? SmallTex : BigTex;
		if (IsValid(CompassTex))
		{
			if (OutSwaps)
			{
				RecordTexSwap(*OutSwaps, ResDesc->mCompassTexture.Get(), CompassTex);
			}
			ResDesc->mCompassTexture = CompassTex;
			bModified = true;
		}
	}
	return bModified;
}

bool FFantisIconPatcher::ApplySchematicTextures(
	UFGSchematic* SchemCDO,
	UTexture2D* BigTex,
	UTexture2D* SmallTex,
	const FVector2f& BrushSize,
	TMap<UTexture2D*, UTexture2D*>* OutSwaps)
{
	if (!IsValid(SchemCDO) || IsRunningDedicatedServer())
	{
		return false;
	}
	bool bModified = false;
	if (IsValid(BigTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, Cast<UTexture2D>(SchemCDO->mSchematicIcon.GetResourceObject()), BigTex);
		}
		SchemCDO->mSchematicIcon.SetResourceObject(BigTex);
		SchemCDO->mSchematicIcon.DrawAs = ESlateBrushDrawType::Image;
		SchemCDO->mSchematicIcon.SetImageSize(BrushSize);
		bModified = true;
	}
	if (IsValid(SmallTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, SchemCDO->mSmallSchematicIcon.Get(), SmallTex);
		}
		SchemCDO->mSmallSchematicIcon = SmallTex;
		bModified = true;
	}
	return bModified;
}

bool FFantisIconPatcher::ApplyCategoryTexture(
	UFGCategory* CatCDO,
	UTexture2D* IconTex,
	const FVector2f& BrushSize,
	TMap<UTexture2D*, UTexture2D*>* OutSwaps)
{
	if (!IsValid(CatCDO) || !IsValid(IconTex) || IsRunningDedicatedServer())
	{
		return false;
	}
	if (OutSwaps)
	{
		RecordTexSwap(*OutSwaps, Cast<UTexture2D>(CatCDO->mCategoryIcon.GetResourceObject()), IconTex);
	}
	CatCDO->mCategoryIcon.SetResourceObject(IconTex);
	CatCDO->mCategoryIcon.DrawAs = ESlateBrushDrawType::Image;
	CatCDO->mCategoryIcon.SetImageSize(BrushSize);
	return true;
}

bool FFantisIconPatcher::ApplyTapeTextures(
	UFGTapeData* TapeCDO,
	const FString& TargetSmallPath,
	const FString& TargetBigPath,
	UTexture2D* SwapSmallTex,
	UTexture2D* SwapBigTex,
	TMap<UTexture2D*, UTexture2D*>* OutSwaps)
{
	if (!IsValid(TapeCDO) || IsRunningDedicatedServer())
	{
		return false;
	}
	bool bModified = false;
	if (!TargetSmallPath.IsEmpty())
	{
		if (OutSwaps && IsValid(SwapSmallTex))
		{
			RecordTexSwap(*OutSwaps, TapeCDO->mSmallIcon.Get(), SwapSmallTex);
		}
		TapeCDO->mSmallIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(TargetSmallPath));
		bModified = true;
	}
	if (!TargetBigPath.IsEmpty())
	{
		if (OutSwaps && IsValid(SwapBigTex))
		{
			RecordTexSwap(*OutSwaps, TapeCDO->mBigIcon.Get(), SwapBigTex);
		}
		TapeCDO->mBigIcon = TSoftObjectPtr<UTexture2D>(FSoftObjectPath(TargetBigPath));
		bModified = true;
	}
	return bModified;
}

bool FFantisIconPatcher::ApplyUnlockInfoTextures(
	UFGUnlockInfoOnly* UnlockInfo,
	UTexture2D* BigTex,
	UTexture2D* SmallTex,
	TMap<UTexture2D*, UTexture2D*>* OutSwaps)
{
	if (!IsValid(UnlockInfo) || IsRunningDedicatedServer())
	{
		return false;
	}
	bool bModified = false;
	if (IsValid(BigTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, UnlockInfo->mUnlockIconBig.Get(), BigTex);
		}
		UnlockInfo->mUnlockIconBig = BigTex;
		bModified = true;
	}
	if (IsValid(SmallTex))
	{
		if (OutSwaps)
		{
			RecordTexSwap(*OutSwaps, UnlockInfo->mUnlockIconSmall.Get(), SmallTex);
		}
		UnlockInfo->mUnlockIconSmall = SmallTex;
		bModified = true;
	}
	return bModified;
}

void FFantisIconPatcher::RefreshIconDatabaseSubsystemInstance(AFGIconDatabaseSubsystem* Subsystem)
{
	if (!IsValid(Subsystem) || WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}

	int32 UpdatedEntries = 0;
	for (FIconData& Entry : Subsystem->mAllIconData)
	{
		if (Entry.ItemDescriptor.IsNull())
		{
			continue;
		}

		UClass* DescClass = Entry.ItemDescriptor.Get();
		if (!DescClass)
		{
			const FString DescPathStr = Entry.ItemDescriptor.ToSoftObjectPath().ToString();
			if (DescPathStr.StartsWith(TEXT("/Script/FantisFactory.")))
			{
				DescClass = Entry.ItemDescriptor.LoadSynchronous();
			}
		}
		if (!IsValid(DescClass) || !DescClass->IsChildOf(UFGItemDescriptor::StaticClass()))
		{
			continue;
		}

		const TSubclassOf<UFGItemDescriptor> DescSub(DescClass);
		bool bEntryModified = false;
		if (!Entry.DisplayNameOverride)
		{
			const FText FantasyName = UFGItemDescriptor::GetItemName(DescSub);
			if (!FantasyName.IsEmpty() && !Entry.IconName.EqualTo(FantasyName))
			{
				Entry.IconName = FantasyName;
				bEntryModified = true;
			}
		}

		UTexture2D* ActiveBig = UFGItemDescriptor::GetBigIcon(DescSub);
		UTexture2D* ActiveSmall = UFGItemDescriptor::GetSmallIcon(DescSub);
		UTexture2D* TargetTex = nullptr;
		if (IsValid(ActiveBig) && IsFantisIconTexturePath(ActiveBig->GetPathName()))
		{
			TargetTex = ActiveBig;
		}
		else if (IsValid(ActiveSmall) && IsFantisIconTexturePath(ActiveSmall->GetPathName()))
		{
			TargetTex = ActiveSmall;
		}

		if (TargetTex)
		{
			const FString DescClassPath = DescClass->GetPathName();
			const FString TargetTexPath = TargetTex->GetPathName();
			const FTCHARToUTF8 DescUtf8(*DescClassPath);
			const FTCHARToUTF8 TexUtf8(*TargetTexPath);
			if (FantisFactoryIcons::ShouldSyncIconDatabaseDescriptor(
				std::string_view(DescUtf8.Get(), DescUtf8.Length()),
				std::string_view(TexUtf8.Get(), TexUtf8.Length())))
			{
				if (const int32* OldMappedId = Subsystem->mIconTextureToGlobalId.Find(Entry.Texture))
				{
					if (*OldMappedId == Entry.ID)
					{
						Subsystem->mIconTextureToGlobalId.Remove(Entry.Texture);
					}
				}

				Entry.Texture = TSoftObjectPtr<UObject>(FSoftObjectPath(TargetTex));
				Subsystem->mIconTextureToGlobalId.Add(Entry.Texture, Entry.ID);
				bEntryModified = true;
			}
		}

		if (bEntryModified)
		{
			Subsystem->mIconIdToIconDataMap.Add(Entry.ID, Entry);
			++UpdatedEntries;
		}
	}

	if (UpdatedEntries > 0)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisIconPatcher: Synchronized %d FantisFactory icon database entries (HighContrast=%s)."),
			UpdatedEntries,
			GHighContrastIconsEnabled ? TEXT("true") : TEXT("false"));
	}
}
#endif // !UE_SERVER

void FFantisIconPatcher::EnsureFantisIconLibraryDiscovered(AFGIconDatabaseSubsystem* Subsystem)
{
	if (!IsValid(Subsystem) || WITH_EDITOR || GIsEditor || IsRunningCommandlet())
	{
		return;
	}

	const FString LibPath = FString(UTF8_TO_TCHAR(std::string(FantisFactoryIcons::kIconLibraryAssetPath).c_str()));
	UFGIconLibrary* Lib = LoadObject<UFGIconLibrary>(nullptr, *LibPath);
	if (!IsValid(Lib))
	{
		UE_LOG(LogFantisFactory, Warning,
			TEXT("FFantisIconPatcher: Could not load custom UFGIconLibrary at '%s'."),
			*LibPath);
		return;
	}

	FFantisFactoryModule::KeepAssetAlive(Lib);
	const int32 PrevCount = Subsystem->mDiscoveredIconLibraries.Num();
	Subsystem->mDiscoveredIconLibraries.AddUnique(Lib);
	if (Subsystem->mDiscoveredIconLibraries.Num() != PrevCount)
	{
		UE_LOG(LogFantisFactory, Log,
			TEXT("FFantisIconPatcher: Registered '%s' (%d entries) with AFGIconDatabaseSubsystem::mDiscoveredIconLibraries."),
			*Lib->GetName(), Lib->mIconData.Num());
	}
}

void FFantisIconPatcher::InstallRuntimeHooks()
{
	if (!WITH_EDITOR && !GIsEditor && !IsRunningCommandlet())
	{
		if (!GScanIconLibsAfterHook.IsValid())
		{
			GScanIconLibsAfterHook = SUBSCRIBE_METHOD_AFTER(
				AFGIconDatabaseSubsystem::ScanForIconLibraries,
				[](AFGIconDatabaseSubsystem* Self)
				{
					FFantisIconPatcher::EnsureFantisIconLibraryDiscovered(Self);
				});
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisIconPatcher: Bound AFGIconDatabaseSubsystem::ScanForIconLibraries (Server + Client)."));
		}

#if !UE_SERVER
		if (!GRebuildIconDataAfterHook.IsValid())
		{
			GRebuildIconDataAfterHook = SUBSCRIBE_METHOD_AFTER(
				AFGIconDatabaseSubsystem::RebuildGlobalIconData,
				[](AFGIconDatabaseSubsystem* Self)
				{
					if (!IsRunningDedicatedServer())
					{
						FFantisIconPatcher::RefreshIconDatabaseSubsystemInstance(Self);
					}
				});
			UE_LOG(LogFantisFactory, Log,
				TEXT("FFantisIconPatcher: Bound AFGIconDatabaseSubsystem::RebuildGlobalIconData."));
		}
#endif
	}
}

void FFantisIconPatcher::UninstallRuntimeHooks()
{
	if (GScanIconLibsAfterHook.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGIconDatabaseSubsystem::ScanForIconLibraries, GScanIconLibsAfterHook);
		GScanIconLibsAfterHook.Reset();
	}
	if (GRebuildIconDataAfterHook.IsValid())
	{
		UNSUBSCRIBE_METHOD(AFGIconDatabaseSubsystem::RebuildGlobalIconData, GRebuildIconDataAfterHook);
		GRebuildIconDataAfterHook.Reset();
	}
	GPrimaryIconLibraryRegistered = false;
	GHighContrastIconsEnabled = false;
#if !UE_SERVER
	GDescriptorEntries.Empty();
	GSchematicEntries.Empty();
	GCategoryEntries.Empty();
	GTapeEntries.Empty();
	GWidgetImageEntries.Empty();
	GUnlockInfoEntries.Empty();
	GHighContrastToStandardPath.Empty();
	GLoadedTextures.Empty();
	GMissingTextures.Empty();
#endif
}

void FFantisIconPatcher::RegisterPrimaryIconLibraryAsset()
{
	if (GPrimaryIconLibraryRegistered || WITH_EDITOR || GIsEditor || IsRunningCommandlet())
	{
		return;
	}
	if (!UAssetManager::IsInitialized())
	{
		return;
	}

	UAssetManager& AssetMgr = UAssetManager::Get();
	const FString ScanDir = FString(UTF8_TO_TCHAR(std::string(FantisFactoryIcons::kIconLibraryDirectory).c_str()));
	const FString LibPath = FString(UTF8_TO_TCHAR(std::string(FantisFactoryIcons::kIconLibraryAssetPath).c_str()));
	const FPrimaryAssetType LibType(TEXT("FGIconLibrary"));

	TArray<FString> ScanPaths;
	ScanPaths.Add(ScanDir);
	AssetMgr.ScanPathsForPrimaryAssets(LibType, ScanPaths, UFGIconLibrary::StaticClass(), false, false, true);
	AssetMgr.AddDynamicAsset(
		FPrimaryAssetId(LibType, FName(TEXT("FF_IconLibrary"))),
		FSoftObjectPath(LibPath),
		FAssetBundleData());

	if (UFGIconLibrary* Lib = LoadObject<UFGIconLibrary>(nullptr, *LibPath))
	{
		FFantisFactoryModule::KeepAssetAlive(Lib);
	}

	GPrimaryIconLibraryRegistered = true;
	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisIconPatcher: Registered PrimaryAsset FGIconLibrary '%s' with UAssetManager."),
		*LibPath);
}

bool FFantisIconPatcher::IsHighContrastIconsEnabled()
{
	return GHighContrastIconsEnabled;
}

void FFantisIconPatcher::SetHighContrastIconsEnabled(const bool bEnable)
{
#if !UE_SERVER
	if (WITH_EDITOR || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer() || !IsInGameThread())
	{
		return;
	}
	if (GHighContrastIconsEnabled == bEnable)
	{
		return;
	}
	GHighContrastIconsEnabled = bEnable;

	TMap<UTexture2D*, UTexture2D*> SwapMap;

	for (auto It = GDescriptorEntries.CreateIterator(); It; ++It)
	{
		UFGItemDescriptor* DescCDO = It.Key().Get();
		if (!IsValid(DescCDO))
		{
			It.RemoveCurrent();
			continue;
		}
		const FDescriptorIconEntry& Entry = It.Value();
		UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
			: nullptr;
		UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
			: nullptr;
		ApplyDescriptorTextures(DescCDO, SmallTex, BigTex, &SwapMap);
	}

	for (auto It = GSchematicEntries.CreateIterator(); It; ++It)
	{
		UFGSchematic* SchemCDO = It.Key().Get();
		if (!IsValid(SchemCDO))
		{
			It.RemoveCurrent();
			continue;
		}
		const FSchematicIconEntry& Entry = It.Value();
		UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
			: nullptr;
		UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
			: nullptr;
		ApplySchematicTextures(SchemCDO, BigTex, SmallTex, Entry.BrushSize, &SwapMap);
	}

	for (auto It = GCategoryEntries.CreateIterator(); It; ++It)
	{
		UFGCategory* CatCDO = It.Key().Get();
		if (!IsValid(CatCDO))
		{
			It.RemoveCurrent();
			continue;
		}
		const FCategoryIconEntry& Entry = It.Value();
		UTexture2D* IconTex = LoadActiveIconWithFallback(Entry.StandardIconPath, false, Entry.Label);
		ApplyCategoryTexture(CatCDO, IconTex, Entry.BrushSize, &SwapMap);
	}

	for (auto It = GTapeEntries.CreateIterator(); It; ++It)
	{
		UFGTapeData* TapeCDO = It.Key().Get();
		if (!IsValid(TapeCDO))
		{
			It.RemoveCurrent();
			continue;
		}
		const FTapeIconEntry& Entry = It.Value();
		const FString TargetSmall = ResolveExistingTargetIconPath(Entry.StandardSmallPath, true);
		const FString TargetBig = ResolveExistingTargetIconPath(Entry.StandardBigPath, false);
		UTexture2D* SwapSmallTex = (!Entry.StandardSmallPath.IsEmpty() && TapeCDO->mSmallIcon.Get() != nullptr)
			? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
			: nullptr;
		UTexture2D* SwapBigTex = (!Entry.StandardBigPath.IsEmpty() && TapeCDO->mBigIcon.Get() != nullptr)
			? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
			: nullptr;
		ApplyTapeTextures(TapeCDO, TargetSmall, TargetBig, SwapSmallTex, SwapBigTex, &SwapMap);
	}

	for (auto It = GWidgetImageEntries.CreateIterator(); It; ++It)
	{
		UImage* ImgWidget = It.Key().Get();
		if (!IsValid(ImgWidget))
		{
			It.RemoveCurrent();
			continue;
		}
		const FWidgetImageIconEntry& Entry = It.Value();
		const bool bSmallHint = Entry.StandardIconPath.Contains(TEXT("_256"));
		if (UTexture2D* IconTex = LoadActiveIconWithFallback(Entry.StandardIconPath, bSmallHint, Entry.Label))
		{
			RecordTexSwap(SwapMap, Cast<UTexture2D>(ImgWidget->GetBrush().GetResourceObject()), IconTex);
			ImgWidget->SetBrushResourceObject(IconTex);
		}
	}

	for (auto It = GUnlockInfoEntries.CreateIterator(); It; ++It)
	{
		UFGUnlockInfoOnly* UnlockInfo = It.Key().Get();
		if (!IsValid(UnlockInfo))
		{
			It.RemoveCurrent();
			continue;
		}
		const FUnlockInfoIconEntry& Entry = It.Value();
		UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
			: nullptr;
		UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
			? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
			: nullptr;
		ApplyUnlockInfoTextures(UnlockInfo, BigTex, SmallTex, &SwapMap);
	}

	RefreshLiveWidgetImages(SwapMap);

	for (TObjectIterator<AFGIconDatabaseSubsystem> It; It; ++It)
	{
		AFGIconDatabaseSubsystem* Sub = *It;
		if (IsValid(Sub) && !Sub->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
		{
			RefreshIconDatabaseSubsystemInstance(Sub);
		}
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("FFantisIconPatcher: EnableHighContrastIcons=%s (Descs=%d, Schems=%d, Cats=%d, Tapes=%d, WidgetImgs=%d, Swaps=%d)."),
		bEnable ? TEXT("true") : TEXT("false"),
		GDescriptorEntries.Num(),
		GSchematicEntries.Num(),
		GCategoryEntries.Num(),
		GTapeEntries.Num(),
		GWidgetImageEntries.Num(),
		SwapMap.Num());
#else
	(void)bEnable;
#endif
}

void FFantisIconPatcher::SyncConfigFromManager(const UConfigManager* ConfigManager)
{
	if (!IsValid(ConfigManager))
	{
		return;
	}
	const FConfigId ConfigId{ TEXT("FantisFactory"), TEXT("") };
	UConfigPropertySection* RootSection = ConfigManager->GetConfigurationRootSection(ConfigId);
	if (!IsValid(RootSection))
	{
		return;
	}
	bool bEnabled = false;
	if (const TObjectPtr<UConfigProperty>* FoundProp = RootSection->SectionProperties.Find(UFFModConfiguration::kEnableHighContrastIconsKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundProp->Get()))
		{
			bEnabled = BoolProp->Value;
		}
	}
	SetHighContrastIconsEnabled(bEnabled);
}

void FFantisIconPatcher::SyncConfigFromGameInstance(UGameInstance* GameInstance)
{
	if (IsValid(GameInstance))
	{
		SyncConfigFromManager(GameInstance->GetSubsystem<UConfigManager>());
	}
}

void FFantisIconPatcher::SyncConfigFromWorld(UWorld* World)
{
	if (IsValid(World))
	{
		SyncConfigFromGameInstance(World->GetGameInstance());
	}
}

bool FFantisIconPatcher::RegisterAndApplyDescriptorIcons(
	UFGItemDescriptor* DescCDO,
	const FString& StandardSmallIconPath,
	const FString& StandardBigIconPath,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(DescCDO) || IsRunningDedicatedServer())
	{
		return false;
	}

	FDescriptorIconEntry Entry = GDescriptorEntries.FindRef(DescCDO);
	Entry.Label = ContextLabel;
	if (!StandardSmallIconPath.IsEmpty())
	{
		Entry.StandardSmallPath = ResolveStandardPath(StandardSmallIconPath);
		RecordReverseMapping(Entry.StandardSmallPath, true);
	}
	if (!StandardBigIconPath.IsEmpty())
	{
		Entry.StandardBigPath = ResolveStandardPath(StandardBigIconPath);
		RecordReverseMapping(Entry.StandardBigPath, false);
	}
	if (Entry.StandardSmallPath.IsEmpty() && Entry.StandardBigPath.IsEmpty())
	{
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(DescCDO);
	GDescriptorEntries.Add(DescCDO, Entry);

	UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
		: nullptr;
	UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
		: nullptr;
	return ApplyDescriptorTextures(DescCDO, SmallTex, BigTex, nullptr);
#else
	(void)DescCDO;
	(void)StandardSmallIconPath;
	(void)StandardBigIconPath;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplySchematicIcons(
	UFGSchematic* SchematicCDO,
	const FString& StandardBigIconPath,
	const FString& StandardSmallIconPath,
	const FVector2f& BrushSize,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(SchematicCDO) || IsRunningDedicatedServer())
	{
		return false;
	}

	FSchematicIconEntry Entry = GSchematicEntries.FindRef(SchematicCDO);
	Entry.BrushSize = BrushSize;
	Entry.Label = ContextLabel;
	if (!StandardBigIconPath.IsEmpty())
	{
		Entry.StandardBigPath = ResolveStandardPath(StandardBigIconPath);
		RecordReverseMapping(Entry.StandardBigPath, false);
	}
	if (!StandardSmallIconPath.IsEmpty())
	{
		Entry.StandardSmallPath = ResolveStandardPath(StandardSmallIconPath);
		RecordReverseMapping(Entry.StandardSmallPath, true);
	}
	if (Entry.StandardBigPath.IsEmpty() && Entry.StandardSmallPath.IsEmpty())
	{
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(SchematicCDO);
	GSchematicEntries.Add(SchematicCDO, Entry);

	UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
		: nullptr;
	UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
		: nullptr;
	return ApplySchematicTextures(SchematicCDO, BigTex, SmallTex, Entry.BrushSize, nullptr);
#else
	(void)SchematicCDO;
	(void)StandardBigIconPath;
	(void)StandardSmallIconPath;
	(void)BrushSize;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplySchematicFromDescriptor(
	UFGSchematic* SchematicCDO,
	const TSubclassOf<UFGItemDescriptor> TargetItemClass,
	const FVector2f& BrushSize,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(SchematicCDO) || !TargetItemClass || IsRunningDedicatedServer())
	{
		return false;
	}

	FString StdBigPath;
	FString StdSmallPath;

	if (UFGItemDescriptor* TargetCDO = Cast<UFGItemDescriptor>(TargetItemClass->GetDefaultObject(false)))
	{
		if (const FDescriptorIconEntry* RegEntry = GDescriptorEntries.Find(TargetCDO))
		{
			StdBigPath = RegEntry->StandardBigPath;
			StdSmallPath = RegEntry->StandardSmallPath;
		}
	}

	if (StdBigPath.IsEmpty())
	{
		if (const UTexture2D* BigTex = UFGItemDescriptor::GetBigIcon(TargetItemClass);
			IsValid(BigTex) && IsFantisIconTexturePath(BigTex->GetPathName()))
		{
			StdBigPath = ResolveStandardPath(BigTex->GetPathName());
		}
	}
	if (StdSmallPath.IsEmpty())
	{
		if (const UTexture2D* SmallTex = UFGItemDescriptor::GetSmallIcon(TargetItemClass);
			IsValid(SmallTex) && IsFantisIconTexturePath(SmallTex->GetPathName()))
		{
			StdSmallPath = ResolveStandardPath(SmallTex->GetPathName());
		}
	}

	if (StdBigPath.IsEmpty() && StdSmallPath.IsEmpty())
	{
		return false;
	}
	if (StdBigPath.IsEmpty())
	{
		StdBigPath = StdSmallPath;
	}
	if (StdSmallPath.IsEmpty())
	{
		StdSmallPath = StdBigPath;
	}

	return RegisterAndApplySchematicIcons(SchematicCDO, StdBigPath, StdSmallPath, BrushSize, ContextLabel);
#else
	(void)SchematicCDO;
	(void)TargetItemClass;
	(void)BrushSize;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplyCategoryIcon(
	UFGCategory* CategoryCDO,
	const FString& StandardIconPath,
	const FVector2f& BrushSize,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(CategoryCDO) || StandardIconPath.IsEmpty() || IsRunningDedicatedServer())
	{
		return false;
	}

	FCategoryIconEntry Entry;
	Entry.StandardIconPath = ResolveStandardPath(StandardIconPath);
	Entry.BrushSize = BrushSize;
	Entry.Label = ContextLabel;
	RecordReverseMapping(Entry.StandardIconPath, false);

	FFantisFactoryModule::KeepAssetAlive(CategoryCDO);
	GCategoryEntries.Add(CategoryCDO, Entry);

	UTexture2D* IconTex = LoadActiveIconWithFallback(Entry.StandardIconPath, false, Entry.Label);
	return ApplyCategoryTexture(CategoryCDO, IconTex, Entry.BrushSize, nullptr);
#else
	(void)CategoryCDO;
	(void)StandardIconPath;
	(void)BrushSize;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplyTapeIcons(
	UFGTapeData* TapeCDO,
	const FString& StandardSmallIconPath,
	const FString& StandardBigIconPath,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(TapeCDO) || IsRunningDedicatedServer())
	{
		return false;
	}

	FTapeIconEntry Entry = GTapeEntries.FindRef(TapeCDO);
	Entry.Label = ContextLabel;
	if (!StandardSmallIconPath.IsEmpty())
	{
		Entry.StandardSmallPath = ResolveStandardPath(StandardSmallIconPath);
		RecordReverseMapping(Entry.StandardSmallPath, true);
	}
	if (!StandardBigIconPath.IsEmpty())
	{
		Entry.StandardBigPath = ResolveStandardPath(StandardBigIconPath);
		RecordReverseMapping(Entry.StandardBigPath, false);
	}
	if (Entry.StandardSmallPath.IsEmpty() && Entry.StandardBigPath.IsEmpty())
	{
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(TapeCDO);
	GTapeEntries.Add(TapeCDO, Entry);

	const FString TargetSmall = ResolveExistingTargetIconPath(Entry.StandardSmallPath, true);
	const FString TargetBig = ResolveExistingTargetIconPath(Entry.StandardBigPath, false);
	return ApplyTapeTextures(TapeCDO, TargetSmall, TargetBig, nullptr, nullptr, nullptr);
#else
	(void)TapeCDO;
	(void)StandardSmallIconPath;
	(void)StandardBigIconPath;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplyUnlockInfoIcons(
	UFGUnlockInfoOnly* UnlockInfo,
	const FString& StandardBigIconPath,
	const FString& StandardSmallIconPath,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(UnlockInfo) || IsRunningDedicatedServer())
	{
		return false;
	}

	FUnlockInfoIconEntry Entry = GUnlockInfoEntries.FindRef(UnlockInfo);
	Entry.Label = ContextLabel;
	if (!StandardBigIconPath.IsEmpty())
	{
		Entry.StandardBigPath = ResolveStandardPath(StandardBigIconPath);
		RecordReverseMapping(Entry.StandardBigPath, false);
	}
	if (!StandardSmallIconPath.IsEmpty())
	{
		Entry.StandardSmallPath = ResolveStandardPath(StandardSmallIconPath);
		RecordReverseMapping(Entry.StandardSmallPath, true);
	}
	if (Entry.StandardBigPath.IsEmpty() && Entry.StandardSmallPath.IsEmpty())
	{
		return false;
	}

	FFantisFactoryModule::KeepAssetAlive(UnlockInfo);
	GUnlockInfoEntries.Add(UnlockInfo, Entry);

	UTexture2D* BigTex = !Entry.StandardBigPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardBigPath, false, Entry.Label)
		: nullptr;
	UTexture2D* SmallTex = !Entry.StandardSmallPath.IsEmpty()
		? LoadActiveIconWithFallback(Entry.StandardSmallPath, true, Entry.Label)
		: nullptr;
	return ApplyUnlockInfoTextures(UnlockInfo, BigTex, SmallTex, nullptr);
#else
	(void)UnlockInfo;
	(void)StandardBigIconPath;
	(void)StandardSmallIconPath;
	(void)ContextLabel;
	return false;
#endif
}

bool FFantisIconPatcher::RegisterAndApplyWidgetImageIcon(
	UImage* ImageWidget,
	const FString& StandardIconPath,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (!IsValid(ImageWidget) || StandardIconPath.IsEmpty() || IsRunningDedicatedServer())
	{
		return false;
	}

	FWidgetImageIconEntry Entry;
	Entry.StandardIconPath = ResolveStandardPath(StandardIconPath);
	Entry.Label = ContextLabel;
	const bool bSmallHint = Entry.StandardIconPath.Contains(TEXT("_256"));
	RecordReverseMapping(Entry.StandardIconPath, bSmallHint);

	if (ImageWidget->IsTemplate() || ImageWidget->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject))
	{
		FFantisFactoryModule::KeepAssetAlive(ImageWidget);
	}
	GWidgetImageEntries.Add(ImageWidget, Entry);

	if (UTexture2D* IconTex = LoadActiveIconWithFallback(Entry.StandardIconPath, bSmallHint, Entry.Label))
	{
		ImageWidget->SetBrushResourceObject(IconTex);
		return true;
	}
	return false;
#else
	(void)ImageWidget;
	(void)StandardIconPath;
	(void)ContextLabel;
	return false;
#endif
}

UTexture2D* FFantisIconPatcher::LoadActiveIconTexture(
	const FString& StandardIconPath,
	const bool bSmallHint,
	const FString& ContextLabel)
{
#if !UE_SERVER
	if (StandardIconPath.IsEmpty() || IsRunningDedicatedServer())
	{
		return nullptr;
	}
	const FString Std = ResolveStandardPath(StandardIconPath);
	RecordReverseMapping(Std, bSmallHint);
	return LoadActiveIconWithFallback(Std, bSmallHint, ContextLabel);
#else
	(void)StandardIconPath;
	(void)bSmallHint;
	(void)ContextLabel;
	return nullptr;
#endif
}
