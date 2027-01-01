#include "FantisMaterialFinishCore.h"

#include <cassert>
#include <iostream>
#include <set>
#include <string>

using namespace FantisMaterialFinishCore;

int main()
{
	// 1. Quad pack / unpack and 4-channel independence
	FFantisMaterialFinishQuad Q;
	assert(Q.IsDefault());
	assert(Q.Pack() == 0u);

	Q.SetChannel(EFantisMaterialChannel::Wood, 6);          // Rich Redwood
	Q.SetChannel(EFantisMaterialChannel::Stone, 7);         // Burnished Marble
	Q.SetChannel(EFantisMaterialChannel::PrimaryMetal, 10); // Blackened Damascus
	Q.SetChannel(EFantisMaterialChannel::AccentMetal, 6);   // Burnished Sun-Gold
	assert(!Q.IsDefault());
	const uint32_t Packed = Q.Pack();
	const FFantisMaterialFinishQuad Unpacked = FFantisMaterialFinishQuad::Unpack(Packed);
	assert(Unpacked == Q);
	assert(Unpacked.GetChannel(EFantisMaterialChannel::Wood) == 6);
	assert(Unpacked.GetChannel(EFantisMaterialChannel::Stone) == 7);
	assert(Unpacked.GetChannel(EFantisMaterialChannel::PrimaryMetal) == 10);
	assert(Unpacked.GetChannel(EFantisMaterialChannel::AccentMetal) == 6);

	// Resetting a single channel must preserve the other 3
	Q.SetChannel(EFantisMaterialChannel::Stone, 0);
	assert(Q.WoodId == 6 && Q.StoneId == 0 && Q.PrimaryMetalId == 10 && Q.AccentMetalId == 6);
	assert(!Q.IsDefault());

	// ResetAll clears all 4
	Q.ResetAll();
	assert(Q.IsDefault());
	assert(Q.Pack() == 0u);

	// 2. Material slot classification across full paths and bare names
	assert(ClassifyBaseMaterialName("M_FF_WarmOak") == EFantisMaterialChannel::Wood);
	assert(ClassifyBaseMaterialName("/FantisFactory/Materials/M_FF_Mahogany.M_FF_Mahogany") == EFantisMaterialChannel::Wood);
	assert(ClassifyBaseMaterialName("M_FF_TimberPlanks") == EFantisMaterialChannel::Wood);
	assert(ClassifyBaseMaterialName("M_FF_TimberFoundation") == EFantisMaterialChannel::Wood);
	assert(ClassifyBaseMaterialName("M_FF_TimberWall") == EFantisMaterialChannel::Wood);
	assert(ClassifyBaseMaterialName("MI_FF_TimberWall_Ramp4m") == EFantisMaterialChannel::Wood);

	assert(ClassifyBaseMaterialName("M_FF_DressedStone") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_DarkBasalt") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_RoughStone") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_CastleBrick") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_StoneCobble") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_PolishedMarble") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_SlateShingles") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_LimePlaster") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_DressedStoneFoundation") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_CobbleFoundation") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("M_FF_DressedStoneWall") == EFantisMaterialChannel::Stone);
	assert(ClassifyBaseMaterialName("MI_FF_DressedStoneWall_Ramp2m") == EFantisMaterialChannel::Stone);

	assert(ClassifyBaseMaterialName("M_FF_WroughtIron") == EFantisMaterialChannel::PrimaryMetal);
	assert(ClassifyBaseMaterialName("M_FF_MithrilSteel") == EFantisMaterialChannel::PrimaryMetal);
	assert(ClassifyBaseMaterialName("M_FF_RivetedIronDeck") == EFantisMaterialChannel::PrimaryMetal);
	assert(ClassifyBaseMaterialName("M_FF_IronBastionWall") == EFantisMaterialChannel::PrimaryMetal);
	assert(ClassifyBaseMaterialName("M_FF_PatinaCopperRoof") == EFantisMaterialChannel::PrimaryMetal);

	assert(ClassifyBaseMaterialName("M_FF_Brass") == EFantisMaterialChannel::AccentMetal);
	assert(ClassifyBaseMaterialName("M_FF_Copper") == EFantisMaterialChannel::AccentMetal);
	assert(ClassifyBaseMaterialName("M_FF_PatinaCopper") == EFantisMaterialChannel::AccentMetal);
	assert(ClassifyBaseMaterialName("M_FF_SunGold") == EFantisMaterialChannel::AccentMetal);

	// 3. Strictly protected materials must classify to None
	const char* Protected[] = {
		"M_FF_PortVoid",
		"M_FF_EmberGlow",
		"MI_FF_ArcaneCyanGlow",
		"MI_FF_AstralVioletGlow",
		"M_FF_ClearCisternGlass",
		"M_FF_CisternLiquid",
		"M_FF_CisternGas",
		"MI_GlassBuilding",
		"MI_FF_PneumaticTube_Glass",
		"MI_FF_LanternBrass_Unpainted",
		"MI_FF_LanternIron_Unpainted",
		"MI_FF_IndicatorFlame",
		"M_FF_Leather",
		"M_FF_SailCanvas",
		"M_FF_ThatchedStraw",
		"M_FF_Cloth_CrimsonVelvet",
		"M_FF_Brimstone",
		"M_FF_QuartzCrystal",
		"M_FF_HubLantern",
		"MI_FF_WoodRollerBelt_Mk1",
		"MI_FF_CopperPipe_Mk1",
		"MI_FF_RunedRailTrack",
		"M_FF_AutomatonTorsoHead",
		"",
	};
	for (const char* P : Protected)
	{
		assert(ClassifyBaseMaterialName(P) == EFantisMaterialChannel::None);
	}

	// 4. Foundation & Ramp Wall detectors
	assert(IsFoundationMaterialName("M_FF_TimberFoundation"));
	assert(IsFoundationMaterialName("M_FF_DressedStoneFoundation"));
	assert(IsFoundationMaterialName("M_FF_CobbleFoundation"));
	assert(IsFoundationMaterialName("M_FF_RivetedIronDeck"));
	assert(IsFoundationMaterialName("M_FF_PolishedMarble"));
	assert(!IsFoundationMaterialName("M_FF_WarmOak"));
	assert(IsRampWallMaterialName("MI_FF_TimberWall_Ramp8m"));
	assert(IsRampWallMaterialName("MI_FF_DressedStoneWall_Ramp1m"));
	assert(!IsRampWallMaterialName("M_FF_DressedStoneWall"));

	// 5. Catalog integrity: 32 unique entries, 16 existing + 16 new
	int ExistingCount = 0;
	int NewCount = 0;
	std::set<std::string> Slugs;
	for (const FFantisFinishMetadata& Meta : kFinishCatalog)
	{
		assert(Slugs.insert(Meta.Slug).second);
		assert(Meta.FinishId >= 1 && Meta.FinishId <= GetMaxFinishIdForChannel(Meta.Channel));
		if (Meta.bIsExistingMaterial)
		{
			++ExistingCount;
			assert(std::string_view(Meta.ExistingMaterialPath).starts_with("/FantisFactory/Materials/"));
		}
		else
		{
			++NewCount;
			assert(std::string_view(Meta.ExistingMaterialPath).empty());
		}
	}
	assert(ExistingCount == 16);
	assert(NewCount == 16);
	assert(FindFinishMetadata(EFantisMaterialChannel::Wood, 6) != nullptr);
	assert(std::string_view(FindFinishMetadata(EFantisMaterialChannel::Wood, 6)->DisplayName) == "Rich Redwood");
	// Metal lookup works for both PrimaryMetal and AccentMetal
	assert(FindFinishMetadata(EFantisMaterialChannel::PrimaryMetal, 10) == FindFinishMetadata(EFantisMaterialChannel::AccentMetal, 10));
	assert(FindFinishMetadata(EFantisMaterialChannel::Wood, 0) == nullptr);
	assert(FindFinishMetadata(EFantisMaterialChannel::Wood, 99) == nullptr);

	// 6. Bitmask validation (1..15)
	assert(!IsFinishValidForMask(ChannelMask_None, EFantisMaterialChannel::Wood, false));
	assert(!IsFinishValidForMask(ChannelMask_None, EFantisMaterialChannel::None, true));
	assert(IsFinishValidForMask(ChannelMask_Wood | ChannelMask_PrimaryMetal, EFantisMaterialChannel::Wood, false));
	assert(!IsFinishValidForMask(ChannelMask_Wood | ChannelMask_PrimaryMetal, EFantisMaterialChannel::Stone, false));
	assert(IsFinishValidForMask(ChannelMask_Stone, EFantisMaterialChannel::None, true));
	assert(ChannelMask_MonolithicArch == 0x07);
	assert(IsFinishValidForMask(ChannelMask_MonolithicArch, EFantisMaterialChannel::Wood, false));
	assert(IsFinishValidForMask(ChannelMask_MonolithicArch, EFantisMaterialChannel::Stone, false));
	assert(IsFinishValidForMask(ChannelMask_MonolithicArch, EFantisMaterialChannel::PrimaryMetal, false));
	assert(!IsFinishValidForMask(ChannelMask_MonolithicArch, EFantisMaterialChannel::AccentMetal, false));

	// 7. Monolithic architecture detector & cross-family ApplyFinishToQuad / ResolveActiveFinishForSlot
	assert(IsMonolithicArchMaterialName("M_FF_TimberFoundation"));
	assert(IsMonolithicArchMaterialName("M_FF_DressedStoneFoundation"));
	assert(IsMonolithicArchMaterialName("M_FF_CobbleFoundation"));
	assert(IsMonolithicArchMaterialName("M_FF_RivetedIronDeck"));
	assert(IsMonolithicArchMaterialName("M_FF_PolishedMarble"));
	assert(IsMonolithicArchMaterialName("M_FF_TimberWall"));
	assert(IsMonolithicArchMaterialName("MI_FF_TimberWall_Ramp4m"));
	assert(IsMonolithicArchMaterialName("M_FF_DressedStoneWall"));
	assert(IsMonolithicArchMaterialName("MI_FF_DressedStoneWall_Ramp8m"));
	assert(IsMonolithicArchMaterialName("M_FF_IronBastionWall"));
	assert(IsMonolithicArchMaterialName("M_FF_PatinaCopperRoof"));
	assert(!IsMonolithicArchMaterialName("M_FF_WarmOak"));
	assert(!IsMonolithicArchMaterialName("M_FF_WroughtIron"));
	assert(!IsMonolithicArchMaterialName("M_FF_Brass"));
	assert(!IsMonolithicArchMaterialName("M_FF_DressedStone"));
	assert(!IsMonolithicArchMaterialName("M_FF_PortVoid"));

	// Multi-material building keeps channels independent
	FFantisMaterialFinishQuad MultiQ{};
	MultiQ = ApplyFinishToQuad(MultiQ, EFantisMaterialChannel::Wood, 8, false, false);
	MultiQ = ApplyFinishToQuad(MultiQ, EFantisMaterialChannel::Stone, 12, false, false);
	MultiQ = ApplyFinishToQuad(MultiQ, EFantisMaterialChannel::PrimaryMetal, 5, false, false);
	assert(MultiQ.WoodId == 8 && MultiQ.StoneId == 12 && MultiQ.PrimaryMetalId == 5 && MultiQ.AccentMetalId == 0);
	EFantisMaterialChannel EffCh = EFantisMaterialChannel::None;
	assert(ResolveActiveFinishForSlot(MultiQ, EFantisMaterialChannel::Stone, false, EffCh) == 12 && EffCh == EFantisMaterialChannel::Stone);
	MultiQ = ApplyFinishToQuad(MultiQ, EFantisMaterialChannel::Stone, 0, false, false);
	assert(MultiQ.WoodId == 8 && MultiQ.StoneId == 0 && MultiQ.PrimaryMetalId == 5);

	// Monolithic foundation/wall/roof replaces cleanly across Wood/Stone/PrimaryMetal and resets on any Reset
	FFantisMaterialFinishQuad MonoQ{};
	MonoQ = ApplyFinishToQuad(MonoQ, EFantisMaterialChannel::Wood, 6, false, true);
	assert(MonoQ.WoodId == 6 && MonoQ.StoneId == 0 && MonoQ.PrimaryMetalId == 0);
	assert(ResolveActiveFinishForSlot(MonoQ, EFantisMaterialChannel::Stone, true, EffCh) == 6 && EffCh == EFantisMaterialChannel::Wood);

	MonoQ = ApplyFinishToQuad(MonoQ, EFantisMaterialChannel::Stone, 12, false, true);
	assert(MonoQ.WoodId == 0 && MonoQ.StoneId == 12 && MonoQ.PrimaryMetalId == 0);
	assert(ResolveActiveFinishForSlot(MonoQ, EFantisMaterialChannel::Wood, true, EffCh) == 12 && EffCh == EFantisMaterialChannel::Stone);

	MonoQ = ApplyFinishToQuad(MonoQ, EFantisMaterialChannel::PrimaryMetal, 5, false, true);
	assert(MonoQ.WoodId == 0 && MonoQ.StoneId == 0 && MonoQ.PrimaryMetalId == 5);
	assert(ResolveActiveFinishForSlot(MonoQ, EFantisMaterialChannel::Stone, true, EffCh) == 5 && EffCh == EFantisMaterialChannel::PrimaryMetal);

	// Any channel Reset clears monolithic surface back to native material
	MonoQ = ApplyFinishToQuad(MonoQ, EFantisMaterialChannel::Wood, 0, false, true);
	assert(MonoQ.IsDefault());
	assert(ResolveActiveFinishForSlot(MonoQ, EFantisMaterialChannel::Stone, true, EffCh) == 0 && EffCh == EFantisMaterialChannel::Stone);

	// 8. Lightweight saved-index proximity reconciliation
	struct TestLWInstance
	{
		double X, Y, Z;
		bool bValid;
	};
	const std::array<TestLWInstance, 4> Candidates = {{
		{ 0.0, 0.0, 0.0, true },
		{ 1600.0, 0.0, 0.0, true },
		{ 2400.0, 0.0, 0.0, false },
		{ 1605.0, 0.0, 0.0, true },
	}};
	auto GetCand = [&](const int32_t Idx, double& OutX, double& OutY, double& OutZ) -> bool
	{
		if (Idx < 0 || static_cast<size_t>(Idx) >= Candidates.size() || !Candidates[Idx].bValid)
		{
			return false;
		}
		OutX = Candidates[Idx].X;
		OutY = Candidates[Idx].Y;
		OutZ = Candidates[Idx].Z;
		return true;
	};
	std::set<int32_t> Claimed;
	auto IsClaimed = [&](const int32_t Idx) -> bool { return Claimed.count(Idx) > 0; };

	// Exact match at saved index preserved
	assert(IsLightweightLocationWithinTolerance(0.0, 0.0, 0.0, 3.0, 4.0, 0.0, kLightweightMatchTolCm));
	assert(!IsLightweightLocationWithinTolerance(0.0, 0.0, 0.0, 6.0, 0.0, 0.0, kLightweightMatchTolCm));
	assert(ResolveLightweightIndexByProximity(0, 0.0, 0.0, 0.0, 4, GetCand, IsClaimed) == 0);

	// Shifted index after tombstone compaction: saved idx 2 (now invalid) moved to idx 1
	assert(ResolveLightweightIndexByProximity(2, 1600.2, 0.0, 0.0, 4, GetCand, IsClaimed) == 1);

	// Claimed index is skipped in favor of next valid unclaimed match within tolerance
	Claimed.insert(1);
	assert(ResolveLightweightIndexByProximity(1, 1600.2, 0.0, 0.0, 4, GetCand, IsClaimed) == 3);
	Claimed.insert(3);
	assert(ResolveLightweightIndexByProximity(1, 1600.2, 0.0, 0.0, 4, GetCand, IsClaimed) == -1);

	// Unmatched / dismantled instance far from all candidates returns -1
	assert(ResolveLightweightIndexByProximity(0, 800.0, 0.0, 0.0, 4, GetCand, IsClaimed) == -1);

	// 9. Spline pipe detector & single-surface 4-channel swap/reset logic
	assert(IsSplinePipeMaterialName("MI_FF_CopperPipe_Mk1"));
	assert(IsSplinePipeMaterialName("/FantisFactory/Tier03/Materials/MI_FF_CopperPipe_Mk1.MI_FF_CopperPipe_Mk1"));
	assert(IsSplinePipeMaterialName("MI_FF_MithrilPipe_Mk2"));
	assert(IsSplinePipeMaterialName("/FantisFactory/Tier06/Materials/MI_FF_MithrilPipe_Mk2.MI_FF_MithrilPipe_Mk2"));
	assert(!IsSplinePipeMaterialName("MI_FF_PneumaticTube_Glass"));
	assert(!IsSplinePipeMaterialName("MI_FF_PneumaticTube_Ribs"));
	assert(!IsSplinePipeMaterialName("M_FF_Copper"));
	assert(!IsSplinePipeMaterialName(""));
	// Non-spline classifier must continue rejecting spline pipe materials so static-mesh MM_FF_CustomizerPBR is never applied
	assert(ClassifyBaseMaterialName("MI_FF_CopperPipe_Mk1") == EFantisMaterialChannel::None);
	assert(ClassifyBaseMaterialName("MI_FF_MithrilPipe_Mk2") == EFantisMaterialChannel::None);
	assert(ChannelMask_SplinePipe == ChannelMask_All);

	FFantisMaterialFinishQuad PipeQ{};
	EFantisMaterialChannel PipeCh = EFantisMaterialChannel::None;
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 0 && PipeCh == EFantisMaterialChannel::None);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 0);

	// PrimaryMetal sets barrel while preserving AccentMetal banding independently
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::PrimaryMetal, 10, false);
	assert(PipeQ.PrimaryMetalId == 10 && PipeQ.WoodId == 0 && PipeQ.StoneId == 0 && PipeQ.AccentMetalId == 0);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 10 && PipeCh == EFantisMaterialChannel::PrimaryMetal);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 0);

	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::AccentMetal, 6, false);
	assert(PipeQ.PrimaryMetalId == 10 && PipeQ.AccentMetalId == 6 && PipeQ.WoodId == 0 && PipeQ.StoneId == 0);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 10 && PipeCh == EFantisMaterialChannel::PrimaryMetal);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 6);

	// Switching barrel to Wood or Stone replaces barrel only and preserves AccentMetal banding
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::Wood, 6, false);
	assert(PipeQ.WoodId == 6 && PipeQ.PrimaryMetalId == 0 && PipeQ.StoneId == 0 && PipeQ.AccentMetalId == 6);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 6 && PipeCh == EFantisMaterialChannel::Wood);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 6);

	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::Stone, 12, false);
	assert(PipeQ.StoneId == 12 && PipeQ.WoodId == 0 && PipeQ.PrimaryMetalId == 0 && PipeQ.AccentMetalId == 6);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 12 && PipeCh == EFantisMaterialChannel::Stone);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 6);

	// Resetting AccentMetal clears banding ONLY while keeping barrel intact
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::AccentMetal, 0, false);
	assert(PipeQ.StoneId == 12 && PipeQ.AccentMetalId == 0);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 12 && PipeCh == EFantisMaterialChannel::Stone);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 0);

	// Re-add banding, then reset barrel (via Wood/Stone/PrimaryMetal reset) -> keeps banding intact!
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::AccentMetal, 2, false);
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::PrimaryMetal, 0, false);
	assert(PipeQ.WoodId == 0 && PipeQ.StoneId == 0 && PipeQ.PrimaryMetalId == 0 && PipeQ.AccentMetalId == 2);
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 0 && PipeCh == EFantisMaterialChannel::None);
	assert(ResolveActiveSplinePipeBandingFinish(PipeQ) == 2);

	// Reset All clears both barrel and banding
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::PrimaryMetal, 6, false);
	PipeQ = ApplySplinePipeFinishToQuad(PipeQ, EFantisMaterialChannel::None, 0, true);
	assert(PipeQ.IsDefault());
	assert(ResolveActiveSplinePipeBarrelFinish(PipeQ, PipeCh) == 0 && ResolveActiveSplinePipeBandingFinish(PipeQ) == 0);

	// 12. Stock default swatch slot ID classification (for auto-clearing vanilla swatches & metallic finishes)
	assert(IsStockDefaultSwatchSlotId(0));
	assert(IsStockDefaultSwatchSlotId(16));
	assert(IsStockDefaultSwatchSlotId(17));
	assert(IsStockDefaultSwatchSlotId(18));
	assert(IsStockDefaultSwatchSlotId(27));
	for (int32_t Slot = 1; Slot <= 15; ++Slot)
	{
		assert(!IsStockDefaultSwatchSlotId(Slot));
	}
	for (int32_t PFSlot = 19; PFSlot <= 23; ++PFSlot)
	{
		assert(!IsStockDefaultSwatchSlotId(PFSlot));
	}
	assert(!IsStockDefaultSwatchSlotId(255));
	assert(!IsStockDefaultSwatchSlotId(-1));
	assert(!IsStockDefaultSwatchSlotId(28));

	// 13. Exact lightweight runtime index disambiguation across HISM buckets
	{
		int H0 = 0, H2 = 0, H3 = 0, HCopy = 0, HUninstanced = 0, HBare = 0;
		int HismDefault = 0, HismMahogany = 0, HismOther = 0, CollComp = 0;

		struct FLWCand
		{
			bool bValid;
			FLightweightHandleIdentity Handle;
			double X, Y, Z;
		};
		const std::array<FLWCand, 4> RuntimeArr = {{
			{ true,  { &H0, &HismDefault,  &CollComp, 0u, 10u, true }, 0.0,    0.0, 0.0 },
			{ false, {},                                               800.0,  0.0, 0.0 },
			{ true,  { &H2, &HismMahogany, &CollComp, 0u, 42u, true }, 1600.0, 0.0, 0.0 },
			{ true,  { &H3, nullptr,       &CollComp, 0u, 77u, true }, 3200.0, 0.0, 0.0 },
		}};
		auto GetLWCand = [&](const int32_t Idx, FLightweightHandleIdentity& OutHandle, double& OutX, double& OutY, double& OutZ) -> bool
		{
			if (!RuntimeArr[static_cast<size_t>(Idx)].bValid)
			{
				return false;
			}
			OutHandle = RuntimeArr[static_cast<size_t>(Idx)].Handle;
			OutX = RuntimeArr[static_cast<size_t>(Idx)].X;
			OutY = RuntimeArr[static_cast<size_t>(Idx)].Y;
			OutZ = RuntimeArr[static_cast<size_t>(Idx)].Z;
			return true;
		};

		// 1. Direct O(1) match for painted foundation resolves to 2 (NOT 0)
		assert(ResolveLightweightRuntimeIndexExact(2, true, RuntimeArr[2].Handle, 1600.0, 0.0, 0.0, 4, GetLWCand) == 2);

		// 2. Linear fallback skips Idx 0 despite identical HandleId == 0 and resolves to 2
		assert(ResolveLightweightRuntimeIndexExact(-1, true, RuntimeArr[2].Handle, 1600.0, 0.0, 0.0, 4, GetLWCand) == 2);

		// 3. Same-HISM copied handle disambiguates by InstanceComponent
		const FLightweightHandleIdentity CopyMahogany{ &HCopy, &HismMahogany, &CollComp, 0u, 42u, true };
		const FLightweightHandleIdentity CopyDefault{ &HCopy, &HismDefault, &CollComp, 0u, 10u, true };
		const FLightweightHandleIdentity CopyOther{ &HCopy, &HismOther, &CollComp, 0u, 99u, true };
		assert(ResolveLightweightRuntimeIndexExact(-1, true, CopyMahogany, 1600.0, 0.0, 0.0, 4, GetLWCand) == 2);
		assert(ResolveLightweightRuntimeIndexExact(-1, true, CopyDefault, 0.0, 0.0, 0.0, 4, GetLWCand) == 0);
		assert(ResolveLightweightRuntimeIndexExact(-1, true, CopyOther, 1600.0, 0.0, 0.0, 4, GetLWCand) == -1);

		// 4. Headless server handle (InstanceComponent == nullptr) disambiguates by CollisionComponent + CollisionHandleId
		const FLightweightHandleIdentity ServerCopy{ &HCopy, nullptr, &CollComp, 0u, 77u, true };
		assert(ResolveLightweightRuntimeIndexExact(-1, true, ServerCopy, 3200.0, 0.0, 0.0, 4, GetLWCand) == 3);

		// 5. Uninstanced/stale handle with valid DirectRuntimeIndex uses location tolerance fallback
		const FLightweightHandleIdentity StaleHandle{ &HUninstanced, nullptr, nullptr, 0xFFFFFFFFu, 0xFFFFFFFFu, false };
		assert(ResolveLightweightRuntimeIndexExact(2, true, StaleHandle, 1600.5, 0.0, 0.0, 4, GetLWCand) == 2);
		assert(ResolveLightweightRuntimeIndexExact(2, true, StaleHandle, 9999.0, 0.0, 0.0, 4, GetLWCand) == -1);

		// 6. Tombstone/dismantled slot returns -1
		assert(ResolveLightweightRuntimeIndexExact(1, true, StaleHandle, 800.0, 0.0, 0.0, 4, GetLWCand) == -1);

		// 7. Bare HandleId with null components and distinct pointer never matches
		const FLightweightHandleIdentity BareZero{ &HBare, nullptr, nullptr, 0u, 0u, true };
		assert(!DoLightweightHandlesMatch(RuntimeArr[0].Handle, BareZero));
		assert(!DoLightweightHandlesMatch(RuntimeArr[2].Handle, BareZero));
		assert(!DoLightweightHandlesMatch(RuntimeArr[3].Handle, BareZero));
		assert(ResolveLightweightRuntimeIndexExact(-1, true, BareZero, 0.0, 0.0, 0.0, 4, GetLWCand) == -1);
	}

	// Spline pipe candidate selection, raw PBR SecondaryBias, and net update frequency lifting
	{
		static_assert(kSplinePipeRawPbrSecondaryBias < 0.0f);
		static_assert(kSplinePipeStockDefaultMetallic > 0.8f && kSplinePipeStockDefaultMetallic <= 1.0f);
		static_assert(ShouldLiftNetUpdateFrequency(0.0f));
		static_assert(ShouldLiftNetUpdateFrequency(1.0f));
		static_assert(!ShouldLiftNetUpdateFrequency(2.0f));
		static_assert(!ShouldLiftNetUpdateFrequency(100.0f));

		// Dedicated server fallback: vanilla MI_Pipe_01 in slot 0, MI_FF_CopperPipe_Mk1 in slot 1
		constexpr std::array<std::string_view, 4> ServerPipeCandidates{
			"MI_Pipe_01",
			"MI_FF_CopperPipe_Mk1",
			"MI_Pipe_01",
			"MI_FF_CopperPipe_Mk1"
		};
		static_assert(SelectPreferredSplinePipeMaterialIndex(ServerPipeCandidates) == 1);

		// Mk2 pipe in slot 3 over earlier vanilla candidates
		constexpr std::array<std::string_view, 4> Mk2PipeCandidates{
			"MI_Pipe_02",
			"",
			"MI_Pipe_02",
			"/FantisFactory/Tier06/Materials/MI_FF_MithrilPipe_Mk2.MI_FF_MithrilPipe_Mk2"
		};
		static_assert(SelectPreferredSplinePipeMaterialIndex(Mk2PipeCandidates) == 3);

		// No Fantis spline mats -> fallback to first non-empty
		constexpr std::array<std::string_view, 4> VanillaOnlyCandidates{
			"",
			"MI_Pipe_01",
			"MI_Pipe_02",
			""
		};
		static_assert(SelectPreferredSplinePipeMaterialIndex(VanillaOnlyCandidates) == 1);

		// All empty -> -1
		constexpr std::array<std::string_view, 4> EmptyCandidates{ "", "", "", "" };
		static_assert(SelectPreferredSplinePipeMaterialIndex(EmptyCandidates) == -1);
	}

	// Full-actor finish resolution precedence (Dedicated Server client vs authority/SP)
	{
		static_assert(kActorFinishMatchTolCm > 0.0 && kActorFinishMatchTolCm <= 10.0);
		// Dedicated Server client with valid subsystem: SubsystemPacked always wins, including Reset (0u) over stale ComponentPacked
		static_assert(ResolveAuthoritativeActorFinishPacked(false, true, 0x05090000u, 0x00000000u) == 0x05090000u);
		static_assert(ResolveAuthoritativeActorFinishPacked(false, true, 0x00000000u, 0x05090000u) == 0x00000000u);
		static_assert(ResolveAuthoritativeActorFinishPacked(false, true, 0x02030405u, 0x01010101u) == 0x02030405u);
		// Client before subsystem is available: falls back to ComponentPacked
		static_assert(ResolveAuthoritativeActorFinishPacked(false, false, 0x00000000u, 0x05090000u) == 0x05090000u);
		static_assert(ResolveAuthoritativeActorFinishPacked(false, false, 0x01020304u, 0x00000000u) == 0x01020304u);
		// Authority / Single-Player: ComponentPacked preferred when non-zero, otherwise falls back to SubsystemPacked
		static_assert(ResolveAuthoritativeActorFinishPacked(true, true, 0x01020304u, 0x05090000u) == 0x05090000u);
		static_assert(ResolveAuthoritativeActorFinishPacked(true, true, 0x01020304u, 0x00000000u) == 0x01020304u);
		static_assert(ResolveAuthoritativeActorFinishPacked(true, false, 0x00000000u, 0x05090000u) == 0x05090000u);
		static_assert(ResolveAuthoritativeActorFinishPacked(true, true, 0x00000000u, 0x00000000u) == 0x00000000u);
	}

	// Middle-click sampled construct finish resolution
	{
		// Exact-class standalone match inherits SampledPacked
		static_assert(ResolveSampledConstructFinishPacked(false, false, true, 0x060A0000u, 0u) == 0x060A0000u);
		// Child hologram (e.g. auto-spawned pipe support / conveyor pole) never inherits sampled finish
		static_assert(ResolveSampledConstructFinishPacked(true, false, true, 0x060A0000u, 0u) == 0u);
		// Blueprint hologram without existing blueprint finish returns 0u
		static_assert(ResolveSampledConstructFinishPacked(false, true, true, 0x060A0000u, 0u) == 0u);
		// Existing Blueprint finish is ALWAYS preserved over sampled finish and hologram flags
		static_assert(ResolveSampledConstructFinishPacked(false, true, false, 0x060A0000u, 0x01020304u) == 0x01020304u);
		static_assert(ResolveSampledConstructFinishPacked(true, true, false, 0x060A0000u, 0x01020304u) == 0x01020304u);
		static_assert(ResolveSampledConstructFinishPacked(false, false, true, 0x060A0000u, 0x01020304u) == 0x01020304u);
		// Class mismatch returns 0u
		static_assert(ResolveSampledConstructFinishPacked(false, false, false, 0x060A0000u, 0u) == 0u);
		// Zero sampled finish returns 0u
		static_assert(ResolveSampledConstructFinishPacked(false, false, true, 0u, 0u) == 0u);
	}

	std::cout << "[PASS] test_material_finish_core: all assertions passed (32 finishes: 16 existing + 16 new, 4 channels + spline pipes).\n";
	return 0;
}
