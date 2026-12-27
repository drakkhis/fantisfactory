#pragma once

#include <string>
#include <string_view>

namespace FantisFactoryIcons
{

inline constexpr std::string_view kFantisAssetPrefix = "/FantisFactory/";
inline constexpr std::string_view kFantisIconsAssetPrefix = "/FantisFactoryIcons/";
inline constexpr std::string_view kFantisMediaAssetPrefix = "/FantisFactoryMedia/";
inline constexpr std::string_view kHighContrastFolder = "/FantisFactoryIcons/UI/IconsHC";
inline constexpr std::string_view kMonochromeFolder = "/FantisFactoryIcons/UI/IconsMono";
inline constexpr std::string_view kIconLibraryDirectory = "/FantisFactory/UI/IconLibrary";
inline constexpr std::string_view kIconLibraryAssetPath = "/FantisFactory/UI/IconLibrary/FF_IconLibrary.FF_IconLibrary";

[[nodiscard]] inline bool IsFantisFactoryAssetPath(const std::string_view AssetPath) noexcept
{
	return AssetPath.starts_with(kFantisIconsAssetPrefix)
		|| AssetPath.starts_with(kFantisMediaAssetPrefix)
		|| AssetPath.starts_with(kFantisAssetPrefix);
}

[[nodiscard]] inline std::string ExtractIconAssetName(std::string_view AssetPath)
{
	if (AssetPath.empty())
	{
		return {};
	}

	// Strip optional object wrapper quotes like /Script/Engine.Texture2D'/FantisFactory/...'
	if (const size_t FirstQuote = AssetPath.find('\''); FirstQuote != std::string_view::npos)
	{
		AssetPath = AssetPath.substr(FirstQuote + 1);
		if (!AssetPath.empty() && AssetPath.back() == '\'')
		{
			AssetPath.remove_suffix(1);
		}
	}

	if (const size_t LastSlash = AssetPath.rfind('/'); LastSlash != std::string_view::npos)
	{
		AssetPath = AssetPath.substr(LastSlash + 1);
	}

	if (const size_t DotPos = AssetPath.find('.'); DotPos != std::string_view::npos)
	{
		AssetPath = AssetPath.substr(0, DotPos);
	}

	return std::string(AssetPath);
}

[[nodiscard]] inline bool IsHighContrastIconPath(const std::string_view AssetPath) noexcept
{
	if (AssetPath.find("/T_Icon_HC_") != std::string_view::npos)
	{
		return true;
	}
	return AssetPath.starts_with("T_Icon_HC_");
}

[[nodiscard]] inline bool IsMonochromeIconPath(const std::string_view AssetPath) noexcept
{
	if (AssetPath.find("/T_Icon_Mono_") != std::string_view::npos)
	{
		return true;
	}
	return AssetPath.starts_with("T_Icon_Mono_");
}

[[nodiscard]] inline std::string BuildFullObjectPath(const std::string_view FolderPath, const std::string_view AssetName)
{
	std::string Out;
	Out.reserve(FolderPath.size() + 2 + AssetName.size() * 2);
	Out.append(FolderPath);
	Out.push_back('/');
	Out.append(AssetName);
	Out.push_back('.');
	Out.append(AssetName);
	return Out;
}

/**
 * Converts a standard FantisFactory icon object/package path to its High-Contrast
 * equivalent under /FantisFactoryIcons/UI/IconsHC/.
 * Returns an empty string for non-FantisFactory or unrecognized paths.
 */
[[nodiscard]] inline std::string ToHighContrastIconPath(
	const std::string_view StandardAssetPath,
	const bool bSmallHint = false)
{
	if (!IsFantisFactoryAssetPath(StandardAssetPath))
	{
		return {};
	}

	const std::string AssetName = ExtractIconAssetName(StandardAssetPath);
	if (AssetName.empty())
	{
		return {};
	}

	if (AssetName.starts_with("T_Icon_HC_"))
	{
		return BuildFullObjectPath(kHighContrastFolder, AssetName);
	}

	if (AssetName.starts_with("T_Icon_Mono_"))
	{
		return {};
	}

	if (AssetName == "T_FF_Tape_Medieval_Icon")
	{
		return BuildFullObjectPath(
			kHighContrastFolder,
			bSmallHint ? "T_Icon_HC_Tape_Medieval_256" : "T_Icon_HC_Tape_Medieval_512");
	}

	if (AssetName == "T_Icon_Shop_GuildCrestBanner")
	{
		return BuildFullObjectPath(kHighContrastFolder, "T_Icon_HC_Shop_GuildCrestBanner");
	}

	constexpr std::string_view kIconPrefix = "T_Icon_";
	if (!AssetName.starts_with(kIconPrefix) || AssetName.size() <= kIconPrefix.size())
	{
		return {};
	}

	const std::string_view Rest(AssetName.data() + kIconPrefix.size(), AssetName.size() - kIconPrefix.size());
	std::string HcAssetName = "T_Icon_HC_";
	HcAssetName.append(Rest);
	return BuildFullObjectPath(kHighContrastFolder, HcAssetName);
}

/**
 * Converts a FantisFactory icon path (standard or HC) to its 256px Monochrome
 * Sign/Blueprint icon under /FantisFactoryIcons/UI/IconsMono/.
 * Returns empty for wide banners or non-FantisFactory paths.
 */
[[nodiscard]] inline std::string ToMonochromeIconPath(const std::string_view IconAssetPath)
{
	if (!IsFantisFactoryAssetPath(IconAssetPath))
	{
		return {};
	}

	const std::string AssetName = ExtractIconAssetName(IconAssetPath);
	if (AssetName.empty())
	{
		return {};
	}

	if (AssetName == "T_Icon_Shop_GuildCrestBanner" || AssetName == "T_Icon_HC_Shop_GuildCrestBanner")
	{
		return {};
	}

	if (AssetName.starts_with("T_Icon_Mono_"))
	{
		return BuildFullObjectPath(kMonochromeFolder, AssetName);
	}

	if (AssetName == "T_FF_Tape_Medieval_Icon"
		|| AssetName == "T_Icon_HC_Tape_Medieval_256"
		|| AssetName == "T_Icon_HC_Tape_Medieval_512")
	{
		return BuildFullObjectPath(kMonochromeFolder, "T_Icon_Mono_Tape_Medieval_256");
	}

	std::string_view Rest;
	if (AssetName.starts_with("T_Icon_HC_"))
	{
		Rest = std::string_view(AssetName).substr(10);
	}
	else if (AssetName.starts_with("T_Icon_"))
	{
		Rest = std::string_view(AssetName).substr(7);
	}
	else
	{
		return {};
	}

	if (Rest.ends_with("_512") || Rest.ends_with("_256"))
	{
		Rest.remove_suffix(4);
	}
	if (Rest.empty())
	{
		return {};
	}

	std::string MonoName = "T_Icon_Mono_";
	MonoName.append(Rest);
	MonoName.append("_256");
	return BuildFullObjectPath(kMonochromeFolder, MonoName);
}

[[nodiscard]] inline bool ShouldSyncIconDatabaseDescriptor(
	const std::string_view DescriptorClassPath,
	const std::string_view ActiveIconPath) noexcept
{
	return !DescriptorClassPath.empty() && IsFantisFactoryAssetPath(ActiveIconPath);
}

} // namespace FantisFactoryIcons
