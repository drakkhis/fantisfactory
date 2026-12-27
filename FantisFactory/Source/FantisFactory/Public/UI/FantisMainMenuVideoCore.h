#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>

namespace FantisMainMenuVideoCore
{
struct FMainMenuVideoMeta
{
	double Fps = 24.0;
	uint32_t Width = 1920;
	uint32_t Height = 1080;
	uint32_t FrameCount = 0;
};

inline std::string ToLowerAscii(std::string_view In)
{
	std::string Out;
	Out.reserve(In.size());
	for (unsigned char C : In)
	{
		if (C >= 'A' && C <= 'Z')
		{
			Out.push_back(static_cast<char>(C - 'A' + 'a'));
		}
		else
		{
			Out.push_back(static_cast<char>(C));
		}
	}
	return Out;
}

/** Returns true only for Satisfactory Main Menu maps (e.g. Map_Menu_1_02, UEDPIE_0_Map_Menu_1_02). */
inline bool IsMainMenuMapName(std::string_view MapName)
{
	if (MapName.empty())
	{
		return false;
	}
	const std::string Lower = ToLowerAscii(MapName);
	return Lower.find("map_menu") != std::string::npos
		|| Lower.find("menuscenes") != std::string::npos;
}

/** Computes the exact looped frame index in [0, FrameCount) with NaN/negative guards. */
inline uint32_t ComputeLoopedFrameIndex(double ElapsedSeconds, double Fps, uint32_t FrameCount)
{
	if (FrameCount == 0 || !std::isfinite(ElapsedSeconds) || !std::isfinite(Fps) || Fps <= 0.0)
	{
		return 0;
	}
	const double RawFrame = ElapsedSeconds * Fps;
	if (!std::isfinite(RawFrame))
	{
		return 0;
	}
	const double Mod = std::fmod(RawFrame, static_cast<double>(FrameCount));
	const double NonNeg = (Mod < 0.0) ? (Mod + static_cast<double>(FrameCount)) : Mod;
	const uint32_t Idx = static_cast<uint32_t>(std::floor(NonNeg));
	return (Idx >= FrameCount) ? 0u : Idx;
}

/** Formats canonical zero-padded JPEG frame filename (frame_0000.jpg). */
inline std::string FormatFrameFilename(uint32_t FrameIndex)
{
	char Buf[32];
	std::snprintf(Buf, sizeof(Buf), "frame_%04u.jpg", FrameIndex);
	return std::string(Buf);
}

inline bool ExtractJsonNumber(std::string_view Json, std::string_view Key, double& OutVal)
{
	std::string Needle;
	Needle.reserve(Key.size() + 2);
	Needle.push_back('"');
	Needle.append(Key);
	Needle.push_back('"');

	const size_t Pos = Json.find(Needle);
	if (Pos == std::string_view::npos)
	{
		return false;
	}
	size_t Colon = Json.find(':', Pos + Needle.size());
	if (Colon == std::string_view::npos)
	{
		return false;
	}
	++Colon;
	while (Colon < Json.size() && (Json[Colon] == ' ' || Json[Colon] == '\t' || Json[Colon] == '\r' || Json[Colon] == '\n'))
	{
		++Colon;
	}
	if (Colon >= Json.size())
	{
		return false;
	}
	const std::string Tail(Json.substr(Colon, 48));
	char* EndPtr = nullptr;
	const double Val = std::strtod(Tail.c_str(), &EndPtr);
	if (EndPtr == Tail.c_str() || !std::isfinite(Val))
	{
		return false;
	}
	OutVal = Val;
	return true;
}

/** Parses MainMenuFrames/meta.json into validated playback metadata. */
inline bool ParseMainMenuVideoMeta(std::string_view JsonText, FMainMenuVideoMeta& OutMeta)
{
	double Fps = 24.0;
	double Width = 0.0;
	double Height = 0.0;
	double FrameCount = 0.0;

	if (!ExtractJsonNumber(JsonText, "width", Width)
		|| !ExtractJsonNumber(JsonText, "height", Height)
		|| !ExtractJsonNumber(JsonText, "frameCount", FrameCount))
	{
		return false;
	}
	ExtractJsonNumber(JsonText, "fps", Fps);

	if (Width < 64.0 || Width > 7680.0 || Height < 64.0 || Height > 4320.0)
	{
		return false;
	}
	if (FrameCount < 2.0 || FrameCount > 36000.0)
	{
		return false;
	}

	OutMeta.Fps = std::clamp(Fps, 1.0, 120.0);
	OutMeta.Width = static_cast<uint32_t>(std::lround(Width));
	OutMeta.Height = static_cast<uint32_t>(std::lround(Height));
	OutMeta.FrameCount = static_cast<uint32_t>(std::lround(FrameCount));
	return true;
}
} // namespace FantisMainMenuVideoCore
