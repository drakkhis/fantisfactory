#include "UI/FantisMainMenuVideoCore.h"

#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>

int main()
{
	using namespace FantisMainMenuVideoCore;

	// 1. Main Menu map detection
	assert(IsMainMenuMapName("Map_Menu_1_02"));
	assert(IsMainMenuMapName("UEDPIE_0_Map_Menu_1_02"));
	assert(IsMainMenuMapName("/Game/FactoryGame/Map/MenuScenes/Map_Menu_1_02"));
	assert(IsMainMenuMapName("Map_Menu_1_0"));
	assert(!IsMainMenuMapName("Persistent_Level"));
	assert(!IsMainMenuMapName(""));

	// 2. Looped frame index math (24fps, 288 frames = 12.0s exact loop)
	assert(ComputeLoopedFrameIndex(0.0, 24.0, 288) == 0);
	assert(ComputeLoopedFrameIndex(0.5, 24.0, 288) == 12);
	assert(ComputeLoopedFrameIndex(11.999, 24.0, 288) == 287);
	assert(ComputeLoopedFrameIndex(12.0, 24.0, 288) == 0);
	assert(ComputeLoopedFrameIndex(24.5, 24.0, 288) == 12);
	assert(ComputeLoopedFrameIndex(-0.02, 24.0, 288) == 287);
	assert(ComputeLoopedFrameIndex(std::numeric_limits<double>::quiet_NaN(), 24.0, 288) == 0);
	assert(ComputeLoopedFrameIndex(5.0, 0.0, 288) == 0);
	assert(ComputeLoopedFrameIndex(5.0, 24.0, 0) == 0);

	// 3. Frame filename formatting
	assert(FormatFrameFilename(0) == "frame_0000.jpg");
	assert(FormatFrameFilename(42) == "frame_0042.jpg");
	assert(FormatFrameFilename(287) == "frame_0287.jpg");
	assert(FormatFrameFilename(10000) == "frame_10000.jpg");

	// 4. Metadata parsing
	FMainMenuVideoMeta Meta;
	const bool Ok = ParseMainMenuVideoMeta(
		R"({"version": 1, "fps": 24.0, "width": 1920, "height": 1080, "frameCount": 288})",
		Meta);
	assert(Ok);
	assert(std::abs(Meta.Fps - 24.0) < 1e-6);
	assert(Meta.Width == 1920);
	assert(Meta.Height == 1080);
	assert(Meta.FrameCount == 288);

	// Reject malformed / out-of-range metadata
	FMainMenuVideoMeta Bad;
	assert(!ParseMainMenuVideoMeta("{}", Bad));
	assert(!ParseMainMenuVideoMeta(R"({"fps": 24, "width": 0, "height": 1080, "frameCount": 288})", Bad));
	assert(!ParseMainMenuVideoMeta(R"({"fps": 24, "width": 1920, "height": 1080, "frameCount": 1})", Bad));

	std::cout << "All FantisMainMenuVideoCore tests passed." << std::endl;
	return 0;
}
