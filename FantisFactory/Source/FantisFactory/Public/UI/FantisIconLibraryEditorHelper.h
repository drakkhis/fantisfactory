#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FantisIconLibraryEditorHelper.generated.h"

/**
 * Editor-only Blueprint/Python helper for compiling /FantisFactory/UI/IconLibrary/FF_IconLibrary
 * directly from assets/packs/manifests/icon_library_manifest.json inside headless UnrealEditor-Cmd.
 */
UCLASS()
class FANTISFACTORY_API UFantisIconLibraryEditorHelper : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "FantisFactory|Editor")
	static bool BuildOrUpdateIconLibraryFromJson(const FString& ManifestJsonPath, const FString& TargetAssetPath);
};
