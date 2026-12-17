#pragma once

#include "CoreMinimal.h"

class AFGIconDatabaseSubsystem;
class UConfigManager;
class UFGCategory;
class UFGItemDescriptor;
class UFGSchematic;
class UFGTapeData;
class UFGUnlockInfoOnly;
class UGameInstance;
class UImage;
class UTexture2D;
class UWorld;

/**
 * Manages FantisFactory's opt-in High-Contrast UI Icon Set (live Mod Options toggle)
 * and registers /FantisFactory/UI/IconLibrary/FF_IconLibrary with AssetManager
 * and AFGIconDatabaseSubsystem for Signs, Blueprints, and Elevators.
 */
class FANTISFACTORY_API FFantisIconPatcher
{
public:
	static void InstallRuntimeHooks();
	static void UninstallRuntimeHooks();

	/** Registers /FantisFactory/UI/IconLibrary with UAssetManager on both Server and Client. */
	static void RegisterPrimaryIconLibraryAsset();

	static bool IsHighContrastIconsEnabled();
	static void SetHighContrastIconsEnabled(bool bEnable);

	static void SyncConfigFromManager(const UConfigManager* ConfigManager);
	static void SyncConfigFromGameInstance(UGameInstance* GameInstance);
	static void SyncConfigFromWorld(UWorld* World);

	/**
	 * Registers and applies descriptor small/big icons (stores standard paths and swaps
	 * automatically to High-Contrast icons when enabled).
	 */
	static bool RegisterAndApplyDescriptorIcons(
		UFGItemDescriptor* DescCDO,
		const FString& StandardSmallIconPath,
		const FString& StandardBigIconPath,
		const FString& ContextLabel);

	/** Registers and applies schematic big/small icons. */
	static bool RegisterAndApplySchematicIcons(
		UFGSchematic* SchematicCDO,
		const FString& StandardBigIconPath,
		const FString& StandardSmallIconPath,
		const FVector2f& BrushSize,
		const FString& ContextLabel);

	/**
	 * Syncs a schematic's icons from a FantisFactory-patched item descriptor,
	 * preserving true standard paths even when High-Contrast mode is currently active.
	 */
	static bool RegisterAndApplySchematicFromDescriptor(
		UFGSchematic* SchematicCDO,
		TSubclassOf<UFGItemDescriptor> TargetItemClass,
		const FVector2f& BrushSize,
		const FString& ContextLabel);

	/** Registers and applies a build/shop category icon brush. */
	static bool RegisterAndApplyCategoryIcon(
		UFGCategory* CategoryCDO,
		const FString& StandardIconPath,
		const FVector2f& BrushSize,
		const FString& ContextLabel);

	/** Registers and applies boombox tape small/big soft icon paths. */
	static bool RegisterAndApplyTapeIcons(
		UFGTapeData* TapeCDO,
		const FString& StandardSmallIconPath,
		const FString& StandardBigIconPath,
		const FString& ContextLabel);

	/** Registers and applies milestone UFGUnlockInfoOnly big/small icon textures. */
	static bool RegisterAndApplyUnlockInfoIcons(
		UFGUnlockInfoOnly* UnlockInfo,
		const FString& StandardBigIconPath,
		const FString& StandardSmallIconPath,
		const FString& ContextLabel);

	/** Registers and applies an icon texture on a UImage widget (e.g. Shop widget archetypes). */
	static bool RegisterAndApplyWidgetImageIcon(
		UImage* ImageWidget,
		const FString& StandardIconPath,
		const FString& ContextLabel);

	/** Resolves the active texture (Standard or HC) for a standard FantisFactory icon path. */
	static UTexture2D* LoadActiveIconTexture(
		const FString& StandardIconPath,
		bool bSmallHint,
		const FString& ContextLabel);

private:
	static void EnsureFantisIconLibraryDiscovered(AFGIconDatabaseSubsystem* Subsystem);
#if !UE_SERVER
	static void RefreshIconDatabaseSubsystemInstance(AFGIconDatabaseSubsystem* Subsystem);
	static bool ApplyDescriptorTextures(
		UFGItemDescriptor* DescCDO,
		UTexture2D* SmallTex,
		UTexture2D* BigTex,
		TMap<UTexture2D*, UTexture2D*>* OutSwaps);
	static bool ApplySchematicTextures(
		UFGSchematic* SchemCDO,
		UTexture2D* BigTex,
		UTexture2D* SmallTex,
		const FVector2f& BrushSize,
		TMap<UTexture2D*, UTexture2D*>* OutSwaps);
	static bool ApplyCategoryTexture(
		UFGCategory* CatCDO,
		UTexture2D* IconTex,
		const FVector2f& BrushSize,
		TMap<UTexture2D*, UTexture2D*>* OutSwaps);
	static bool ApplyTapeTextures(
		UFGTapeData* TapeCDO,
		const FString& TargetSmallPath,
		const FString& TargetBigPath,
		UTexture2D* SwapSmallTex,
		UTexture2D* SwapBigTex,
		TMap<UTexture2D*, UTexture2D*>* OutSwaps);
	static bool ApplyUnlockInfoTextures(
		UFGUnlockInfoOnly* UnlockInfo,
		UTexture2D* BigTex,
		UTexture2D* SmallTex,
		TMap<UTexture2D*, UTexture2D*>* OutSwaps);
#endif
};
