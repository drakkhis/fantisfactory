#include "UI/FantisIconLibraryEditorHelper.h"

#include "FantisFactoryModule.h"

#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "FGIconLibrary.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Resources/FGItemDescriptor.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"

namespace
{
EIconType ParseIconTypeString(const FString& TypeStr)
{
	if (TypeStr == TEXT("ESIT_Building"))
	{
		return EIconType::ESIT_Building;
	}
	if (TypeStr == TEXT("ESIT_Part"))
	{
		return EIconType::ESIT_Part;
	}
	if (TypeStr == TEXT("ESIT_Equipment"))
	{
		return EIconType::ESIT_Equipment;
	}
	if (TypeStr == TEXT("ESIT_Monochrome"))
	{
		return EIconType::ESIT_Monochrome;
	}
	if (TypeStr == TEXT("ESIT_Material"))
	{
		return EIconType::ESIT_Material;
	}
	if (TypeStr == TEXT("ESIT_Custom"))
	{
		return EIconType::ESIT_Custom;
	}
	if (TypeStr == TEXT("ESIT_MapStamp"))
	{
		return EIconType::ESIT_MapStamp;
	}
	return EIconType::ESIT_None;
}
} // namespace
#endif // WITH_EDITOR

bool UFantisIconLibraryEditorHelper::BuildOrUpdateIconLibraryFromJson(
	const FString& ManifestJsonPath,
	const FString& TargetAssetPath)
{
#if WITH_EDITOR
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *ManifestJsonPath))
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: Failed to read '%s'."), *ManifestJsonPath);
		return false;
	}

	TSharedPtr<FJsonObject> RootObj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObj) || !RootObj.IsValid())
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: Invalid JSON in '%s'."), *ManifestJsonPath);
		return false;
	}

	const TArray<TSharedPtr<FJsonValue>>* Entries = nullptr;
	if (!RootObj->TryGetArrayField(TEXT("entries"), Entries) || Entries == nullptr || Entries->Num() == 0)
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: Missing or empty 'entries' array in '%s'."), *ManifestJsonPath);
		return false;
	}

	const FString PackageName = FPackageName::ObjectPathToPackageName(TargetAssetPath);
	const FString AssetName = FPackageName::GetLongPackageAssetName(PackageName);
	if (PackageName.IsEmpty() || AssetName.IsEmpty())
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: Invalid TargetAssetPath '%s'."), *TargetAssetPath);
		return false;
	}

	UPackage* Pkg = CreatePackage(*PackageName);
	if (!Pkg)
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: CreatePackage failed for '%s'."), *PackageName);
		return false;
	}
	Pkg->FullyLoad();

	UFGIconLibrary* Library = FindObject<UFGIconLibrary>(Pkg, *AssetName);
	const bool bCreatedNew = (Library == nullptr);
	if (!Library)
	{
		Library = NewObject<UFGIconLibrary>(Pkg, *AssetName, RF_Public | RF_Standalone);
	}
	if (!IsValid(Library))
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: Failed to create UFGIconLibrary '%s'."), *TargetAssetPath);
		return false;
	}

	Library->mIconData.Reset(Entries->Num());
	TSet<int32> SeenIds;

	for (const TSharedPtr<FJsonValue>& Val : *Entries)
	{
		const TSharedPtr<FJsonObject>* EntryObjPtr = nullptr;
		if (!Val.IsValid() || !Val->TryGetObject(EntryObjPtr) || EntryObjPtr == nullptr || !EntryObjPtr->IsValid())
		{
			continue;
		}
		const TSharedPtr<FJsonObject>& Obj = *EntryObjPtr;

		int32 EntryId = INDEX_NONE;
		if (!Obj->TryGetNumberField(TEXT("id"), EntryId) || EntryId < 0 || EntryId > MAX_uint16 || SeenIds.Contains(EntryId))
		{
			UE_LOG(LogFantisFactory, Error,
				TEXT("BuildOrUpdateIconLibraryFromJson: Invalid, out-of-uint16-range, or duplicate entry ID %d."), EntryId);
			return false;
		}
		SeenIds.Add(EntryId);

		FString IconTypeStr;
		FString IconNameStr;
		FString TexturePathStr;
		FString DescriptorPathStr;
		bool bDisplayNameOverride = false;
		bool bHidden = false;
		bool bSearchOnly = false;
		bool bAnimated = false;

		Obj->TryGetStringField(TEXT("icon_type"), IconTypeStr);
		Obj->TryGetStringField(TEXT("icon_name"), IconNameStr);
		Obj->TryGetStringField(TEXT("texture"), TexturePathStr);
		Obj->TryGetStringField(TEXT("item_descriptor"), DescriptorPathStr);
		Obj->TryGetBoolField(TEXT("display_name_override"), bDisplayNameOverride);
		Obj->TryGetBoolField(TEXT("hidden"), bHidden);
		Obj->TryGetBoolField(TEXT("search_only"), bSearchOnly);
		Obj->TryGetBoolField(TEXT("animated"), bAnimated);

		FIconData Data;
		Data.ID = EntryId;
		Data.IconType = ParseIconTypeString(IconTypeStr);
		Data.DisplayNameOverride = bDisplayNameOverride;
		Data.IconName = FText::FromString(IconNameStr);
		Data.Hidden = bHidden;
		Data.SearchOnly = bSearchOnly;
		Data.Animated = bAnimated;

		if (!TexturePathStr.IsEmpty())
		{
			Data.Texture = TSoftObjectPtr<UObject>(FSoftObjectPath(TexturePathStr));
		}
		if (!DescriptorPathStr.IsEmpty())
		{
			Data.ItemDescriptor = TSoftClassPtr<UFGItemDescriptor>(FSoftObjectPath(DescriptorPathStr));
		}

		Library->mIconData.Add(MoveTemp(Data));
	}

	if (bCreatedNew)
	{
		FAssetRegistryModule::AssetCreated(Library);
	}
	Library->MarkPackageDirty();

	const FString PackageFilename = FPackageName::LongPackageNameToFilename(
		PackageName, FPackageName::GetAssetPackageExtension());
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(PackageFilename), true);

	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.bSlowTask = false;
	SaveArgs.bWarnOfLongFilename = false;
	const bool bSaved = UPackage::SavePackage(Pkg, Library, *PackageFilename, SaveArgs);
	if (!bSaved)
	{
		UE_LOG(LogFantisFactory, Error,
			TEXT("BuildOrUpdateIconLibraryFromJson: SavePackage failed for '%s'."), *PackageFilename);
		return false;
	}

	UE_LOG(LogFantisFactory, Log,
		TEXT("BuildOrUpdateIconLibraryFromJson: Saved %d entries into '%s' (%s)."),
		Library->mIconData.Num(), *PackageName, *PackageFilename);
	return true;
#else
	(void)ManifestJsonPath;
	(void)TargetAssetPath;
	return false;
#endif
}
