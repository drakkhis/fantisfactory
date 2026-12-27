#pragma once

#include <cctype>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

namespace FantisFactorySignUI
{

[[nodiscard]] inline char ToLowerAscii(const char C) noexcept
{
	return static_cast<char>(std::tolower(static_cast<unsigned char>(C)));
}

[[nodiscard]] inline bool EqualsIgnoreCaseAscii(const std::string_view A, const std::string_view B) noexcept
{
	if (A.size() != B.size())
	{
		return false;
	}
	for (size_t i = 0; i < A.size(); ++i)
	{
		if (ToLowerAscii(A[i]) != ToLowerAscii(B[i]))
		{
			return false;
		}
	}
	return true;
}

[[nodiscard]] inline bool ContainsIgnoreCaseAscii(const std::string_view Haystack, const std::string_view Needle) noexcept
{
	if (Needle.empty())
	{
		return true;
	}
	if (Haystack.size() < Needle.size())
	{
		return false;
	}
	const size_t Limit = Haystack.size() - Needle.size();
	for (size_t i = 0; i <= Limit; ++i)
	{
		bool bMatch = true;
		for (size_t j = 0; j < Needle.size(); ++j)
		{
			if (ToLowerAscii(Haystack[i + j]) != ToLowerAscii(Needle[j]))
			{
				bMatch = false;
				break;
			}
		}
		if (bMatch)
		{
			return true;
		}
	}
	return false;
}

[[nodiscard]] inline bool StartsWithIgnoreCaseAscii(const std::string_view S, const std::string_view Prefix) noexcept
{
	if (S.size() < Prefix.size())
	{
		return false;
	}
	return EqualsIgnoreCaseAscii(S.substr(0, Prefix.size()), Prefix);
}

[[nodiscard]] inline std::string TrimWhitespace(const std::string_view S)
{
	size_t Start = 0;
	while (Start < S.size() && (S[Start] == ' ' || S[Start] == '\t' || S[Start] == '\r' || S[Start] == '\n'))
	{
		++Start;
	}
	size_t End = S.size();
	while (End > Start && (S[End - 1] == ' ' || S[End - 1] == '\t' || S[End - 1] == '\r' || S[End - 1] == '\n'))
	{
		--End;
	}
	return std::string(S.substr(Start, End - Start));
}

[[nodiscard]] inline bool IsSignInteractWidgetClassName(const std::string_view ClassName) noexcept
{
	return ContainsIgnoreCaseAscii(ClassName, "BPW_SignInteractWidget");
}

[[nodiscard]] inline bool IsBackgroundIconKey(const std::string_view Key) noexcept
{
	if (Key.empty())
	{
		return true;
	}
	return StartsWithIgnoreCaseAscii(Key, "{BG}")
		|| ContainsIgnoreCaseAscii(Key, "Background");
}

[[nodiscard]] inline bool IsPlaceholderOrNoneIconName(const std::string_view Name)
{
	const std::string Trimmed = TrimWhitespace(Name);
	if (Trimmed.empty())
	{
		return true;
	}
	return EqualsIgnoreCaseAscii(Trimmed, "None")
		|| EqualsIgnoreCaseAscii(Trimmed, "Empty")
		|| EqualsIgnoreCaseAscii(Trimmed, "TXUI_MIcon_None")
		|| EqualsIgnoreCaseAscii(Trimmed, "No Icon");
}

[[nodiscard]] inline std::string SelectPrimaryIconKey(const std::vector<std::string>& Keys)
{
	for (const std::string& K : Keys)
	{
		if (EqualsIgnoreCaseAscii(K, "Icon"))
		{
			return K;
		}
	}
	for (const std::string& K : Keys)
	{
		if (!IsBackgroundIconKey(K))
		{
			return K;
		}
	}
	return {};
}

[[nodiscard]] inline std::string SelectTargetTextKey(const std::vector<std::string>& Keys)
{
	static constexpr std::string_view kPreferredOrder[] = {
		"Name",
		"Other_0",
		"Desc",
		"Other_Text",
		"Label",
	};

	for (const std::string_view Preferred : kPreferredOrder)
	{
		for (const std::string& K : Keys)
		{
			if (EqualsIgnoreCaseAscii(K, Preferred))
			{
				return K;
			}
		}
	}

	for (const std::string& K : Keys)
	{
		if (!TrimWhitespace(K).empty())
		{
			return K;
		}
	}
	return {};
}

[[nodiscard]] inline std::string ResolveAutoFillText(
	const std::string_view DescriptorDisplayName,
	const std::string_view IconDataName,
	const std::string_view WidgetFallbackName,
	const bool bDisplayNameOverride)
{
	if (!bDisplayNameOverride && !IsPlaceholderOrNoneIconName(DescriptorDisplayName))
	{
		return TrimWhitespace(DescriptorDisplayName);
	}
	if (!IsPlaceholderOrNoneIconName(IconDataName))
	{
		return TrimWhitespace(IconDataName);
	}
	if (!IsPlaceholderOrNoneIconName(WidgetFallbackName))
	{
		return TrimWhitespace(WidgetFallbackName);
	}
	return {};
}

[[nodiscard]] inline bool ShouldTriggerAutoFillOnIconChange(
	const bool bAutoFillEnabled,
	const bool bBaselineInitialized,
	const int32_t PreviousIconID,
	const int32_t CurrentIconID,
	const bool bHasTargetTextField,
	const bool bHasValidResolvedName,
	const bool bIsEditingAllowed) noexcept
{
	return bAutoFillEnabled
		&& bBaselineInitialized
		&& bHasTargetTextField
		&& bHasValidResolvedName
		&& bIsEditingAllowed
		&& CurrentIconID != PreviousIconID;
}

} // namespace FantisFactorySignUI
