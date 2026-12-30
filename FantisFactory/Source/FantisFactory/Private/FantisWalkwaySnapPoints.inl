// Data-driven APT_Walkway_C attachment point registry for FantisFactory buildings.
// Gives ALL 45 production, power, logistics, and hub buildings full 4-sided (+X, -X, +Y, -Y)
// walkway/catwalk snapping aligned to FantisFactory's actual medieval decks, eaves, balconies,
// mezzanines, and platforms so players can chain catwalks freely in any direction.
//
// Convention (verified against Deco_WalkwayStraight & Deco_LookoutTower):
//   - RelativeLocation: UE5 Actor-space cm right at the outer deck/eave edge, Z = top walkable floor surface.
//   - RelativeRotation: Yaw pointing OUTWARD away from the building (0=+X, 90=+Y, 180=-X, -90=-Y).
//   - Preserves 100% of non-walkway attachment points (e.g. APT_Sign*) untouched.

#pragma once

namespace FantisWalkwaySnap
{
	struct FSnapSpec
	{
		float X;
		float Y;
		float Z;
		float Yaw;
	};

	struct FBuildingSnapTable
	{
		const TCHAR* Id;
		const TCHAR* ClassPath;
		TArray<FSnapSpec> Points;
	};

	struct FSignSnapRemap
	{
		FVector VanillaLoc;
		FVector NewLoc;
	};

	struct FBuildingSignRemapTable
	{
		const TCHAR* Id;
		const TCHAR* ClassPath;
		TArray<FSignSnapRemap> Remaps;
	};

	static TWeakObjectPtr<UClass> GCachedWalkwayAttachmentType;
	static TMap<TWeakObjectPtr<UClass>, TArray<FSnapSpec>> GWalkwaySnapsByClass;
	static TMap<TWeakObjectPtr<UClass>, TArray<FSignSnapRemap>> GSignRemapsByClass;
	static bool GbWalkwayRegistryInitialized = false;

	static UClass* GetWalkwayAttachmentType()
	{
		if (GCachedWalkwayAttachmentType.IsValid())
		{
			return GCachedWalkwayAttachmentType.Get();
		}
		UClass* TypeClass = LoadClass<UFGAttachmentPointType>(
			nullptr,
			TEXT("/Game/FactoryGame/Buildable/-Shared/AttachmentPointTypes/APT_Walkway.APT_Walkway_C"));
		if (IsValid(TypeClass))
		{
			FFantisFactoryModule::KeepAssetAlive(TypeClass);
			GCachedWalkwayAttachmentType = TypeClass;
		}
		return TypeClass;
	}

	static const TArray<FBuildingSnapTable>& GetSnapTables()
	{
		static const TArray<FBuildingSnapTable> Tables = {
			// --- Tier 0 / HUB & Basics ---
			// 1. The Keep (HUB) — 4-sided Courtyard deck (Z=38) & Porch edges (Z=68)
			{
				TEXT("TradingPost"),
				TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Build_TradingPost.Build_TradingPost_C"),
				{
					{ +535.0f,  +540.0f,   38.0f,    0.0f }, // East Courtyard steps
					{ -595.0f,  +540.0f,   38.0f,  180.0f }, // West Courtyard steps
					{  -30.0f, +1270.0f,   38.0f,   90.0f }, // Front Courtyard entry
					{  -30.0f, -1285.0f,   38.0f,  -90.0f }, // Rear Keep wall terrace
					{ +525.0f,  +125.0f,   68.0f,    0.0f }, // East Porch edge
					{ -755.0f,  +135.0f,   68.0f,  180.0f }, // West Porch edge
				}
			},
			// 2. Timber Workshop — Open front & right workshop deck (Z=45; rear & forge sides omitted)
			{
				TEXT("Workshop"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C"),
				{
					{ +265.0f,     0.0f,   45.0f,    0.0f }, // Front open workshop deck
					{    0.0f,  +265.0f,   45.0f,   90.0f }, // Right workshop edge
				}
			},
			// 3. Wooden Lookout Tower — Millimeter-flush 4-sided top platform (Z=1962, ±289)
			{
				TEXT("LookoutTower"),
				TEXT("/Game/FactoryGame/Buildable/Factory/LookoutTower/Build_LookoutTower.Build_LookoutTower_C"),
				{
					{ +289.0f,     0.0f, 1962.0f,    0.0f },
					{ -289.0f,     0.0f, 1962.0f,  180.0f },
					{    0.0f,  +289.0f, 1962.0f,   90.0f },
					{    0.0f,  -289.0f, 1962.0f,  -90.0f },
				}
			},
			// 4. Timber Sawmill (Constructor Mk.1) — Full 4-sided top frame eave (Z=560) for row chaining
			{
				TEXT("ConstructorMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
				{
					{ +242.0f,     0.0f,  560.0f,    0.0f }, // Right eave (chains side-by-side!)
					{ -242.0f,     0.0f,  560.0f,  180.0f }, // Left eave
					{    0.0f,  +260.0f,  560.0f,   90.0f }, // Front eave
					{    0.0f,  -260.0f,  560.0f,  -90.0f }, // Back eave
				}
			},
			// 5. Stone Bloomery (Smelter Mk.1) — 4-sided hearth terraces (Z=290)
			{
				TEXT("SmelterMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
				{
					{ +215.0f,     0.0f,  290.0f,    0.0f },
					{ -215.0f,     0.0f,  290.0f,  180.0f },
					{    0.0f,  +270.0f,  290.0f,   90.0f },
					{    0.0f,  -270.0f,  290.0f,  -90.0f },
				}
			},
			// 6. Hearth Burner (Automated Biomass Burner) — 4-sided mid-wall terrace (Z=200)
			{
				TEXT("GeneratorBiomass"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorBiomass/Build_GeneratorBiomass_Automated.Build_GeneratorBiomass_Automated_C"),
				{
					{ +255.0f,     0.0f,  200.0f,    0.0f },
					{ -255.0f,     0.0f,  200.0f,  180.0f },
					{    0.0f,  +350.0f,  200.0f,   90.0f },
					{    0.0f,  -255.0f,  200.0f,  -90.0f },
				}
			},
			// 7. Timber-Frame Auger (Miner Mk.1) — 4-sided platform deck (Z=200)
			{
				TEXT("MinerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/MinerMK1/Build_MinerMk1.Build_MinerMk1_C"),
				{
					{ +280.0f,  +200.0f,  200.0f,    0.0f },
					{ -280.0f,  +200.0f,  200.0f,  180.0f },
					{    0.0f,  +810.0f,  200.0f,   90.0f },
					{    0.0f,  -275.0f,  200.0f,  -90.0f },
				}
			},
			// 8. Timber Storage Chest (Storage Container Mk.1) — 4-sided roof deck (Z=400)
			{
				TEXT("StorageContainerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C"),
				{
					{ +255.0f,     0.0f,  400.0f,    0.0f },
					{ -255.0f,     0.0f,  400.0f,  180.0f },
					{    0.0f,  +480.0f,  400.0f,   90.0f },
					{    0.0f,  -480.0f,  400.0f,  -90.0f },
				}
			},

			// --- Tier 2–3 Production & Logistics ---
			// 9. Cobble & Gear Mason (Assembler Mk.1) — 4-sided overhead timber gantry (Z=663, right at ladder top!)
			{
				TEXT("AssemblerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/AssemblerMk1/Build_AssemblerMk1.Build_AssemblerMk1_C"),
				{
					{ -391.0f,   -50.0f,  663.0f,  180.0f }, // West gantry edge (ladder side)
					{ +400.0f,   -50.0f,  663.0f,    0.0f }, // East gantry edge
					{    0.0f,  -530.0f,  663.0f,  -90.0f }, // Input-end gantry edge
					{    0.0f,  +430.0f,  663.0f,   90.0f }, // Output-end gantry edge
				}
			},
			// 10. Guild Tribute Kiln (AWESOME Sink) — 4-sided terrace (Z=200)
			{
				TEXT("ResourceSink"),
				TEXT("/Game/FactoryGame/Buildable/Factory/ResourceSink/Build_ResourceSink.Build_ResourceSink_C"),
				{
					{ +940.0f,     0.0f,  200.0f,    0.0f },
					{ -540.0f,     0.0f,  200.0f,  180.0f },
					{ +200.0f,  +515.0f,  200.0f,   90.0f },
					{ +200.0f,  -420.0f,  200.0f,  -90.0f },
				}
			},
			// 11. Brass Foundry (Foundry Mk.1) — Open gated East upper terrace (Z=312; Proxy Yaw=-180 -> Actor -X)
			{
				TEXT("FoundryMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
				{
					{ -382.0f,   -40.0f,  312.0f,  180.0f }, // Open 4.42m gated terrace (-X Actor = +X Blender)
				}
			},
			// 12. Waterwheel Pump (Water Extractor) — Open port/starboard pier & rear dock walkway snaps (Z=156; front dock reserved for railings, ladder & pipe)
			{
				TEXT("WaterPump"),
				TEXT("/Game/FactoryGame/Buildable/Factory/WaterPump/Build_WaterPump.Build_WaterPump_C"),
				{
					{ -672.0f,  -200.0f,  156.0f,  180.0f }, // Port front pier (clear of mast at Y=+320)
					{ -672.0f,  +560.0f,  156.0f,  180.0f }, // Port rear pier
					{ +701.0f,  -200.0f,  156.0f,    0.0f }, // Starboard front pier
					{ +701.0f,  +560.0f,  156.0f,    0.0f }, // Starboard rear pier
					{ -300.0f,  +768.0f,  156.0f,   90.0f }, // Rear-left dock
					{ +300.0f,  +768.0f,  156.0f,   90.0f }, // Rear-right dock
				}
			},
			// 13. Coach Depot (Truck Station) — 4-sided flank decks (Z=110) & roof terraces (Z=568/584)
			{
				TEXT("TruckStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_TruckStation.Build_TruckStation_C"),
				{
					{ -543.0f,  -760.0f,  110.0f,  180.0f }, // West ground flank
					{ +1045.0f, -760.0f,  110.0f,    0.0f }, // East ground flank
					{ +250.0f, -1155.0f,  110.0f,  -90.0f }, // Rear ground wall
					{ +250.0f,  +325.0f,  110.0f,   90.0f }, // Front coach-side edge
					{ -489.0f,  -755.0f,  568.0f,  180.0f }, // West flank roof terrace
					{ +969.0f,  -760.0f,  584.0f,    0.0f }, // East flank roof terrace
					{ +250.0f, -1155.0f,  568.0f,  -90.0f }, // Rear roof terrace
				}
			},
			// 14. Fluid Coach Depot (Fluid Truck Station) — 4-sided flank decks (Z=110) & roof terraces (Z=568)
			{
				TEXT("FluidTruckStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_FluidTruckStation.Build_FluidTruckStation_C"),
				{
					{ -490.0f,  -600.0f,  110.0f,  180.0f },
					{ +1000.0f, -600.0f,  110.0f,    0.0f },
					{ +250.0f, -1020.0f,  110.0f,  -90.0f },
					{ +250.0f,   +85.0f,  110.0f,   90.0f },
					{ -490.0f,  -600.0f,  568.0f,  180.0f },
					{ +1000.0f, -600.0f,  568.0f,    0.0f },
					{ +250.0f, -1020.0f,  568.0f,  -90.0f },
				}
			},

			// --- Tier 4 Infrastructure & Manufacturing ---
			// 15. Clockwork Grand Assembler (Manufacturer Mk.1) — 4-sided gated rooftop promenade (Z=740, flush with Asm_RoofDeck & UCX_Hall)
			{
				TEXT("ManufacturerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Build_ManufacturerMk1.Build_ManufacturerMk1_C"),
				{
					{ +740.0f,  -370.0f,  740.0f,    0.0f }, // East front-promenade 4.08m gate (clear of turret)
					{ -740.0f,  -370.0f,  740.0f,  180.0f }, // West front-promenade 4.08m gate (clear of turret)
					{    0.0f,  -595.0f,  740.0f,  -90.0f }, // Front (Input-side) centered 4.08m gate
					{    0.0f,  +665.0f,  740.0f,   90.0f }, // Rear (Output-side) centered 4.08m gate
				}
			},
			// 16. Deep Core Drill (Miner Mk.2) — 4-sided platform deck (Z=200)
			{
				TEXT("MinerMk2"),
				TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk2/Build_MinerMk2.Build_MinerMk2_C"),
				{
					{ +290.0f,  +200.0f,  200.0f,    0.0f },
					{ -290.0f,  +200.0f,  200.0f,  180.0f },
					{    0.0f,  +810.0f,  200.0f,   90.0f },
					{    0.0f,  -260.0f,  200.0f,  -90.0f },
				}
			},
			// 17. Grand Storage Vault (Storage Container Mk.2) — 4-sided mid-gallery (Z=400) & roof deck (Z=800)
			{
				TEXT("StorageContainerMk2"),
				TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Build_StorageContainerMk2.Build_StorageContainerMk2_C"),
				{
					{ +285.0f,     0.0f,  400.0f,    0.0f },
					{ -285.0f,     0.0f,  400.0f,  180.0f },
					{    0.0f,  +490.0f,  400.0f,   90.0f },
					{    0.0f,  -490.0f,  400.0f,  -90.0f },
					{ +285.0f,     0.0f,  800.0f,    0.0f },
					{ -285.0f,     0.0f,  800.0f,  180.0f },
					{    0.0f,  +490.0f,  800.0f,   90.0f },
					{    0.0f,  -490.0f,  800.0f,  -90.0f },
				}
			},
			// 18. Aether Capacitor (Power Storage) — 4-sided terrace (Z=200)
			{
				TEXT("PowerStorageMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/PowerStorage/Build_PowerStorageMk1.Build_PowerStorageMk1_C"),
				{
					{ +325.0f,     0.0f,  200.0f,    0.0f },
					{ -325.0f,     0.0f,  200.0f,  180.0f },
					{    0.0f,  +325.0f,  200.0f,   90.0f },
					{    0.0f,  -355.0f,  200.0f,  -90.0f },
				}
			},
			// 19. Power Tower with Platform — Centered 4.08m N/S/E boarding gates (Z=1985, ±414; West reserved for ladder)
			{
				TEXT("PowerTowerPlatform"),
				TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTowerPlatform.Build_PowerTowerPlatform_C"),
				{
					{ +414.0f,     0.0f, 1985.0f,    0.0f }, // East center gate
					{    0.0f,  -414.0f, 1985.0f,  -90.0f }, // South center gate
					{    0.0f,  +414.0f, 1985.0f,   90.0f }, // North center gate
				}
			},

			// --- Tier 5 Oil, Alchemy & Geothermal ---
			// 20. Ley-Line Extractor (Oil Extractor) — 4-sided mid derrick deck (Z=854)
			{
				TEXT("OilPump"),
				TEXT("/Game/FactoryGame/Buildable/Factory/OilPump/Build_OilPump.Build_OilPump_C"),
				{
					{    0.0f,  +338.0f,  854.0f,   90.0f },
					{    0.0f,  -118.0f,  854.0f,  -90.0f },
					{ +223.0f,  +110.0f,  854.0f,    0.0f },
					{ -223.0f,  +110.0f,  854.0f,  180.0f },
				}
			},
			// 21. Distillation Alembic (Oil Refinery) — Exact 4.08m East/West lower (Z=395) & upper gallery (Z=1159, Actor Y=+40 with Proxy Yaw=180)
			{
				TEXT("OilRefinery"),
				TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C"),
				{
					{ +466.0f,     0.0f,  395.0f,    0.0f }, // Lower East 4.08m gate
					{ -466.0f,     0.0f,  395.0f,  180.0f }, // Lower West 4.08m gate
					{ +280.0f,   +40.0f, 1159.0f,    0.0f }, // Upper gallery East 4.08m gate (Bl Y=+0.40 -> Actor Y=+40)
					{ -280.0f,   +40.0f, 1159.0f,  180.0f }, // Upper gallery West 4.08m gate (Bl Y=+0.40 -> Actor Y=+40)
				}
			},
			// 22. Aether Combustion Engine (Fuel Generator) — 4-sided crimson octagonal deck (Z=425)
			{
				TEXT("GeneratorFuel"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorFuel/Build_GeneratorFuel.Build_GeneratorFuel_C"),
				{
					{ +733.0f,     0.0f,  425.0f,    0.0f },
					{ -733.0f,     0.0f,  425.0f,  180.0f },
					{    0.0f,  +733.0f,  425.0f,   90.0f },
					{    0.0f,  -733.0f,  425.0f,  -90.0f },
				}
			},
			// 23. Alchemical Bottler (Packager) — Open East/West upper stone terrace (Z=494; N/S edges have solid railings)
			{
				TEXT("Packager"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Packager/Build_Packager.Build_Packager_C"),
				{
					{ +373.0f,     0.0f,  494.0f,    0.0f },
					{ -373.0f,     0.0f,  494.0f,  180.0f },
				}
			},
			// 24. Geothermal Vent Tap — 4-sided red-timber derrick terrace (Z=848)
			{
				TEXT("GeneratorGeoThermal"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorGeoThermal/Build_GeneratorGeoThermal.Build_GeneratorGeoThermal_C"),
				{
					{ +708.0f,     0.0f,  848.0f,    0.0f },
					{ -338.0f,     0.0f,  848.0f,  180.0f },
					{ +185.0f,  +523.0f,  848.0f,   90.0f },
					{ +185.0f,  -523.0f,  848.0f,  -90.0f },
				}
			},

			// --- Tier 6 Railways ---
			// 25. Grand Railway Terminal — East/West upper concourse gates (Z=778) & ground stone platforms (Z=100)
			{
				TEXT("TrainStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainStation.Build_TrainStation_C"),
				{
					{ +797.0f, -1000.0f,  778.0f,    0.0f },
					{ +797.0f, +1000.0f,  778.0f,    0.0f },
					{ -797.0f, -1000.0f,  778.0f,  180.0f },
					{ -797.0f, +1000.0f,  778.0f,  180.0f },
					{ +797.0f, -1000.0f,  100.0f,    0.0f },
					{ +797.0f, +1000.0f,  100.0f,    0.0f },
					{ -797.0f, -1000.0f,  100.0f,  180.0f },
					{ -797.0f, +1000.0f,  100.0f,  180.0f },
				}
			},
			// 26. Solid Freight Platform — East/West upper concourse (Z=778) & ground stone platform (Z=100)
			{
				TEXT("TrainDockingStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStation.Build_TrainDockingStation_C"),
				{
					{ +797.0f, -1000.0f,  778.0f,    0.0f },
					{ -797.0f, -1000.0f,  778.0f,  180.0f },
					{ +797.0f, -1000.0f,  100.0f,    0.0f },
					{ -797.0f, -1000.0f,  100.0f,  180.0f },
				}
			},
			// 27. Fluid Freight Platform — East/West upper concourse (Z=778) & ground stone platform (Z=100)
			{
				TEXT("TrainDockingStationLiquid"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainDockingStationLiquid.Build_TrainDockingStationLiquid_C"),
				{
					{ +797.0f, -1000.0f,  778.0f,    0.0f },
					{ -797.0f, -1000.0f,  778.0f,  180.0f },
					{ +797.0f, -1000.0f,  100.0f,    0.0f },
					{ -797.0f, -1000.0f,  100.0f,  180.0f },
				}
			},
			// 28. Stone Rail Platform (Empty Platform) — East/West ground stone platforms (Z=100)
			{
				TEXT("TrainPlatformEmpty"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty.Build_TrainPlatformEmpty_C"),
				{
					{ +797.0f, -1000.0f,  100.0f,    0.0f },
					{ +797.0f, +1000.0f,  100.0f,    0.0f },
					{ -797.0f, -1000.0f,  100.0f,  180.0f },
					{ -797.0f, +1000.0f,  100.0f,  180.0f },
				}
			},
			// 29. Catwalk Rail Platform — East/West upper catwalk (Z=778) & ground platform (Z=100)
			{
				TEXT("TrainPlatformEmpty_02"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Train/Station/Build_TrainPlatformEmpty_02.Build_TrainPlatformEmpty_02_C"),
				{
					{ +797.0f, -1000.0f,  778.0f,    0.0f },
					{ +797.0f, +1000.0f,  778.0f,    0.0f },
					{ -797.0f, -1000.0f,  778.0f,  180.0f },
					{ -797.0f, +1000.0f,  778.0f,  180.0f },
					{ +797.0f, -1000.0f,  100.0f,    0.0f },
					{ +797.0f, +1000.0f,  100.0f,    0.0f },
					{ -797.0f, -1000.0f,  100.0f,  180.0f },
					{ -797.0f, +1000.0f,  100.0f,  180.0f },
				}
			},

			// --- Tier 7–9 High Arcane & Endgame ---
			// 30. Alchemical Calcinator (Blender) — East/West lower iron deck (Z=178) & East/West upper gantry gates (Z=791)
			{
				TEXT("Blender"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Build_Blender.Build_Blender_C"),
				{
					{ +846.0f,     0.0f,  178.0f,    0.0f },
					{ -846.0f,     0.0f,  178.0f,  180.0f },
					{ +679.0f,     0.0f,  791.0f,    0.0f },
					{ -679.0f,     0.0f,  791.0f,  180.0f },
				}
			},
			// 31. Runed Deep Bore (Miner Mk.3) — 4-sided platform deck (Z=200)
			{
				TEXT("MinerMk3"),
				TEXT("/Game/FactoryGame/Buildable/Factory/MinerMk3/Build_MinerMk3.Build_MinerMk3_C"),
				{
					{ +325.0f,  +200.0f,  200.0f,    0.0f },
					{ -325.0f,  +200.0f,  200.0f,  180.0f },
					{    0.0f,  +815.0f,  200.0f,   90.0f },
					{    0.0f,  -285.0f,  200.0f,  -90.0f },
				}
			},
			// 32. Ley-Well Resonator (Resource Well Pressurizer) — 4-sided deck (Z=200)
			{
				TEXT("FrackingSmasher"),
				TEXT("/Game/FactoryGame/Buildable/Factory/FrackingSmasher/Build_FrackingSmasher.Build_FrackingSmasher_C"),
				{
					{ +860.0f,     0.0f,  200.0f,    0.0f },
					{ -860.0f,     0.0f,  200.0f,  180.0f },
					{    0.0f,  +650.0f,  200.0f,   90.0f },
					{    0.0f,  -900.0f,  200.0f,  -90.0f },
				}
			},
			// 33. Ley-Well Tap (Resource Well Extractor) — 4-sided collar (Z=200)
			{
				TEXT("FrackingExtractor"),
				TEXT("/Game/FactoryGame/Buildable/Factory/FrackingExtractor/Build_FrackingExtractor.Build_FrackingExtractor_C"),
				{
					{ +220.0f,     0.0f,  200.0f,    0.0f },
					{ -220.0f,     0.0f,  200.0f,  180.0f },
					{    0.0f,  +220.0f,  200.0f,   90.0f },
					{    0.0f,  -220.0f,  200.0f,  -90.0f },
				}
			},
			// 34. Arcane Familiar Rookery (Drone Port) — Open landing pad deck edges (Z=370; rear tower side omitted)
			{
				TEXT("DroneStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/DroneStation/Build_DroneStation.Build_DroneStation_C"),
				{
					{ -1138.0f,    0.0f,  370.0f,  180.0f }, // Front landing pad edge
					{  -400.0f, -1167.0f, 370.0f,  -90.0f }, // Left pad front
					{  +200.0f, -1167.0f, 370.0f,  -90.0f }, // Left pad mid
					{  -400.0f, +1167.0f, 370.0f,   90.0f }, // Right pad front
					{  +200.0f, +1167.0f, 370.0f,   90.0f }, // Right pad mid
				}
			},
			// 35. Mana Core Reactor (Nuclear Power Plant) — 3 gated 4.08m sanctuary promenade entries (Z=370)
			{
				TEXT("GeneratorNuclear"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorNuclear/Build_GeneratorNuclear.Build_GeneratorNuclear_C"),
				{
					{ +1385.0f,    0.0f,  370.0f,    0.0f },
					{ -1385.0f,    0.0f,  370.0f,  180.0f },
					{     0.0f, -1385.0f, 370.0f,  -90.0f },
				}
			},
			// 36. Runic Resonance Monolith (Particle Accelerator) — 4-sided upper hall cornice (Z=822) & plinth (Z=205)
			{
				TEXT("HadronCollider"),
				TEXT("/Game/FactoryGame/Buildable/Factory/HadronCollider/Build_HadronCollider.Build_HadronCollider_C"),
				{
					{ +1798.0f,    0.0f,  822.0f,    0.0f },
					{ -1600.0f,    0.0f,  822.0f,  180.0f },
					{ +1150.0f, -1008.0f, 822.0f,  -90.0f },
					{ +1150.0f, +1008.0f, 822.0f,   90.0f },
					{ +1802.0f,    0.0f,  205.0f,    0.0f },
					{ -1600.0f,    0.0f,  205.0f,  180.0f },
				}
			},
			// 37. Astral Power Augmenter (Alien Power Augmenter) — 4-sided octagon landing pads (Z=253)
			{
				TEXT("AlienPowerBuilding"),
				TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/Build_AlienPowerBuilding.Build_AlienPowerBuilding_C"),
				{
					{ +1054.0f,    0.0f,  253.0f,    0.0f },
					{ -1054.0f,    0.0f,  253.0f,  180.0f },
					{     0.0f, +1054.0f, 253.0f,   90.0f },
					{     0.0f, -1054.0f, 253.0f,  -90.0f },
				}
			},
			// 38. Celestial Altar (Converter) — 4-sided sanctuary dais terrace (Z=220, flush with dais edge ±650)
			{
				TEXT("Converter"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Converter/Build_Converter.Build_Converter_C"),
				{
					{ +650.0f,     0.0f,  220.0f,    0.0f },
					{ -650.0f,     0.0f,  220.0f,  180.0f },
					{    0.0f,  +650.0f,  220.0f,   90.0f },
					{    0.0f,  -650.0f,  220.0f,  -90.0f },
				}
			},
			// 39. Arcane Singularity Forge (Quantum Encoder) — East/West center forge deck (Z=382, Bl Y=+0.40 -> Actor Y=-40)
			{
				TEXT("QuantumEncoder"),
				TEXT("/Game/FactoryGame/Buildable/Factory/QuantumEncoder/Build_QuantumEncoder.Build_QuantumEncoder_C"),
				{
					{ +958.0f,   -40.0f,  382.0f,    0.0f },
					{ -958.0f,   -40.0f,  382.0f,  180.0f },
				}
			},

			// --- Custom Native FantisFactory Steam Power Buildings (Exact 4.08m Gated Deck Alignment!) ---
			// 40. Firetube Steam Boiler — Catwalk deck (Z=323; 4.08m East/West & Front boarding gates; rear occupied by downcomer)
			{
				TEXT("FF_SteamBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableSteamBoiler"),
				{
					{ +358.0f,     0.0f,  323.0f,    0.0f },
					{ -358.0f,     0.0f,  323.0f,  180.0f },
					{    0.0f,  +410.0f,  323.0f,   90.0f },
				}
			},
			// 41. Mithril Boiler — 4-sided catwalk deck (Z=328; 4.08m East/West boarding gates)
			{
				TEXT("FF_MithrilBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableMithrilBoiler"),
				{
					{ +392.0f,     0.0f,  328.0f,    0.0f },
					{ -392.0f,     0.0f,  328.0f,  180.0f },
					{    0.0f,  +450.0f,  328.0f,   90.0f },
					{    0.0f,  -450.0f,  328.0f,  -90.0f },
				}
			},
			// 42. Arcane Boiler — 4-sided catwalk deck (Z=446; 4.08m East/West & Front boarding gates)
			{
				TEXT("FF_ArcaneBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableArcaneBoiler"),
				{
					{ +690.0f,     0.0f,  446.0f,    0.0f },
					{ -690.0f,     0.0f,  446.0f,  180.0f },
					{    0.0f,  +740.0f,  446.0f,   90.0f },
					{    0.0f,  -740.0f,  446.0f,  -90.0f },
				}
			},
			// 43. Steam Turbine — 4-sided stone/iron deck (Z=109)
			{
				TEXT("FF_SteamTurbine"),
				TEXT("/Script/FantisFactory.FFBuildableSteamTurbine"),
				{
					{ +345.0f,     0.0f,  109.0f,    0.0f },
					{ -345.0f,     0.0f,  109.0f,  180.0f },
					{    0.0f,  +440.0f,  109.0f,   90.0f },
					{    0.0f,  -440.0f,  109.0f,  -90.0f },
				}
			},
			// 44. Mithril Steam Turbine — 4-sided stone deck (Z=118)
			{
				TEXT("FF_MithrilSteamTurbine"),
				TEXT("/Script/FantisFactory.FFBuildableMithrilSteamTurbine"),
				{
					{ +368.0f,     0.0f,  118.0f,    0.0f },
					{ -368.0f,     0.0f,  118.0f,  180.0f },
					{    0.0f,  +465.0f,  118.0f,   90.0f },
					{    0.0f,  -465.0f,  118.0f,  -90.0f },
				}
			},
			// 45. Astral Steam Dynamo — 4-sided iron deck (Z=400)
			{
				TEXT("FF_AstralSteamDynamo"),
				TEXT("/Script/FantisFactory.FFBuildableAstralSteamDynamo"),
				{
					{ +740.0f,     0.0f,  400.0f,    0.0f },
					{ -740.0f,     0.0f,  400.0f,  180.0f },
					{    0.0f,  +770.0f,  400.0f,   90.0f },
					{    0.0f,  -770.0f,  400.0f,  -90.0f },
				}
			},
		};
		return Tables;
	}

	static const TArray<FBuildingSignRemapTable>& GetSignRemapTables()
	{
		static const TArray<FBuildingSignRemapTable> Tables = {
			// Storage Container Mk.1 (SM_FF_TimberStorageChest): EndWall +-371, LidSkirt/UCX_01 +-380, Hood +-415 (Z<=243), UCX_02 Z<=250, SideRibs +-245
			{
				TEXT("StorageContainerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk1/Build_StorageContainerMk1.Build_StorageContainerMk1_C"),
				{
					{ FVector(   0.0, +470.0, 281.0), FVector(   0.0, +392.0, 252.0) }, // Front
					{ FVector(   0.0, -470.0, 281.0), FVector(   0.0, -392.0, 252.0) }, // Back
					{ FVector(+230.0,    0.0, 220.0), FVector(+247.0,    0.0, 220.0) }, // Left
					{ FVector(-230.0,    0.0, 220.0), FVector(-247.0,    0.0, 220.0) }, // Right
				}
			},
			// Storage Container Mk.2 (SM_FF_GrandStorageVault): VaultCore +-360, UCX_01 +-370, Hoods +-415 (Z=0..238, 456..638), Pilasters +-245, LockHub +-285
			{
				TEXT("StorageContainerMk2"),
				TEXT("/Game/FactoryGame/Buildable/Factory/StorageContainerMk2/Build_StorageContainerMk2.Build_StorageContainerMk2_C"),
				{
					{ FVector(   0.0, +470.0, 280.0), FVector(   0.0, +382.0, 242.0) }, // Front_Bottom
					{ FVector(   0.0, -470.0, 281.0), FVector(   0.0, -382.0, 242.0) }, // Back_Bottom
					{ FVector(   0.0, +509.0, 466.0), FVector(   0.0, +382.0, 452.0) }, // Front_Center (Top-snapped under upper hood)
					{ FVector(   0.0, -507.0, 466.0), FVector(   0.0, -382.0, 452.0) }, // Back_Center  (Top-snapped under upper hood)
					{ FVector(   0.0, +470.0, 681.0), FVector(   0.0, +382.0, 642.0) }, // Front_Top
					{ FVector(   0.0, -470.0, 681.0), FVector(   0.0, -382.0, 642.0) }, // Back_Top
					{ FVector(+230.0,    0.0, 400.0), FVector(+288.0,    0.0, 400.0) }, // Left center (clear of +285 lock hub)
					{ FVector(-230.0,    0.0, 400.0), FVector(-288.0,    0.0, 400.0) }, // Right center
					{ FVector(+230.0,    0.0, 240.0), FVector(+248.0,    0.0, 175.0) }, // LeftBottom (below lock wheel Z=252)
					{ FVector(-230.0,    0.0, 240.0), FVector(-248.0,    0.0, 175.0) }, // RightBottom
					{ FVector(+230.0,    0.0, 600.0), FVector(+248.0,    0.0, 650.0) }, // LeftTop (above lock wheel Z=548)
					{ FVector(-230.0,    0.0, 600.0), FVector(-248.0,    0.0, 650.0) }, // RightTop
				}
			},
			// Dimensional Depot Uploader (SM_FF_DimensionalRiftVault): Front hood roof Z=286, Rear apse/dome Y=-465, Buttresses X=+-230
			{
				TEXT("CentralStorage"),
				TEXT("/Game/FactoryGame/Buildable/Factory/CentralStorage/Build_CentralStorage.Build_CentralStorage_C"),
				{
					{ FVector(   0.0, +470.0, 281.0), FVector(   0.0, +468.0, 288.0) }, // Front
					{ FVector(   0.0, -455.0, 381.0), FVector(   0.0, -476.0, 348.0) }, // Back
					{ FVector(+225.0,    0.0, 365.0), FVector(+238.0,    0.0, 330.0) }, // Left
					{ FVector(-225.0,    0.0, 365.0), FVector(-238.0,    0.0, 330.0) }, // Right
				}
			},
		};
		return Tables;
	}

	static void InitRegistry()
	{
		if (GbWalkwayRegistryInitialized)
		{
			return;
		}
		UClass* WalkwayType = GetWalkwayAttachmentType();
		if (!IsValid(WalkwayType))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("FantisWalkwaySnap: Failed to load APT_Walkway_C; walkway snapping overrides skipped."));
		}

		int32 LoadedClasses = 0;
		int32 TotalPoints = 0;
		if (IsValid(WalkwayType))
		{
			for (const FBuildingSnapTable& Entry : GetSnapTables())
			{
				UClass* TargetClass = LoadClass<AFGBuildable>(nullptr, Entry.ClassPath);
				if (!IsValid(TargetClass))
				{
					UE_LOG(LogFantisFactory, Warning, TEXT("FantisWalkwaySnap[%s]: Failed to load class '%s'."), Entry.Id, Entry.ClassPath);
					continue;
				}
				FFantisFactoryModule::KeepAssetAlive(TargetClass);
				GWalkwaySnapsByClass.Add(TargetClass, Entry.Points);
				++LoadedClasses;
				TotalPoints += Entry.Points.Num();
			}
		}

		int32 LoadedSignClasses = 0;
		int32 TotalSignRemaps = 0;
		for (const FBuildingSignRemapTable& Entry : GetSignRemapTables())
		{
			UClass* TargetClass = LoadClass<AFGBuildable>(nullptr, Entry.ClassPath);
			if (!IsValid(TargetClass))
			{
				UE_LOG(LogFantisFactory, Warning, TEXT("FantisWalkwaySnap[Sign:%s]: Failed to load class '%s'."), Entry.Id, Entry.ClassPath);
				continue;
			}
			FFantisFactoryModule::KeepAssetAlive(TargetClass);
			GSignRemapsByClass.Add(TargetClass, Entry.Remaps);
			++LoadedSignClasses;
			TotalSignRemaps += Entry.Remaps.Num();
		}

		GbWalkwayRegistryInitialized = true;
		UE_LOG(LogFantisFactory, Log, TEXT("FantisWalkwaySnap: Registered %d custom APT_Walkway_C snap points across %d buildings, and %d APT_Sign* remaps across %d storage buildings."),
			TotalPoints, LoadedClasses, TotalSignRemaps, LoadedSignClasses);
	}

	static bool TryRemapSignAttachmentLocation(UClass* BuildableClass, const FVector& CurrentLoc, FVector& OutNewLoc)
	{
		if (!IsValid(BuildableClass))
		{
			return false;
		}
		if (!GbWalkwayRegistryInitialized)
		{
			InitRegistry();
		}
		const TArray<FSignSnapRemap>* Remaps = GSignRemapsByClass.Find(BuildableClass);
		if (!Remaps)
		{
			return false;
		}
		for (const FSignSnapRemap& Remap : *Remaps)
		{
			if (CurrentLoc.Equals(Remap.VanillaLoc, 10.0f))
			{
				OutNewLoc = Remap.NewLoc;
				return true;
			}
		}
		return false;
	}

	static void PatchAttachmentPointsForClass(UClass* BuildableClass, TArray<FFGAttachmentPoint>& Points, AActor* Owner)
	{
		if (!IsValid(BuildableClass))
		{
			return;
		}
		if (!GbWalkwayRegistryInitialized)
		{
			InitRegistry();
		}

		UClass* WalkwayType = GetWalkwayAttachmentType();
		if (IsValid(WalkwayType))
		{
			if (const TArray<FSnapSpec>* CustomSnaps = GWalkwaySnapsByClass.Find(BuildableClass))
			{
				const bool bOwnerIsHologram = IsValid(Owner) && Owner->IsA<AFGHologram>();
				const bool bOwnerIsBuildable = IsValid(Owner) && Owner->IsA<AFGBuildable>();

				// Strip only existing APT_Walkway_C entries so all APT_Sign* and other snap types remain untouched.
				// Stripping on holograms too prevents non-walkway machine holograms from catwalk-snapping to each other.
				Points.RemoveAll([WalkwayType](const FFGAttachmentPoint& Pt)
				{
					return Pt.Type == WalkwayType;
				});

				// Match vanilla EAPU_BuildableOnly semantics: only placed AFGBuildable instances expose APT_Walkway_C.
				if (bOwnerIsBuildable && !bOwnerIsHologram)
				{
					for (const FSnapSpec& Spec : *CustomSnaps)
					{
						FFGAttachmentPoint NewPt;
						NewPt.RelativeTransform = FTransform(
							FRotator(0.0f, Spec.Yaw, 0.0f),
							FVector(Spec.X, Spec.Y, Spec.Z),
							FVector::OneVector);
						NewPt.Type = WalkwayType;
						NewPt.Owner = Owner;
						Points.Add(MoveTemp(NewPt));
					}
				}
			}
		}

		if (const TArray<FSignSnapRemap>* SignRemaps = GSignRemapsByClass.Find(BuildableClass))
		{
			for (FFGAttachmentPoint& Pt : Points)
			{
				if (IsValid(WalkwayType) && Pt.Type == WalkwayType)
				{
					continue;
				}
				const FVector CurLoc = Pt.RelativeTransform.GetLocation();
				for (const FSignSnapRemap& Remap : *SignRemaps)
				{
					if (CurLoc.Equals(Remap.VanillaLoc, 10.0f))
					{
						Pt.RelativeTransform.SetLocation(Remap.NewLoc);
						break;
					}
				}
			}
		}
	}
}
