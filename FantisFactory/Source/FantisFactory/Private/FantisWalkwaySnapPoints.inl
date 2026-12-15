// Data-driven APT_Walkway_C attachment point registry for FantisFactory buildings.
// Aligns all 20 vanilla walkway-snappable buildings to FantisFactory's actual medieval decks,
// balconies, mezzanines, and rail platforms, and adds walkway/catwalk snapping to 14 additional
// high-value FantisFactory buildings (Waterwheel Pump, Assembler, Manufacturer, Coach Depot,
// Smelter, Packager, Converter, Quantum Encoder, Empty Rail Platform, and custom Boilers/Turbines).
//
// Convention (verified against Deco_WalkwayStraight & Deco_LookoutTower):
//   - RelativeLocation: UE5 Actor-space cm right at the outer deck edge, Z = top walkable floor surface.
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

	static TWeakObjectPtr<UClass> GCachedWalkwayAttachmentType;
	static TMap<TWeakObjectPtr<UClass>, TArray<FSnapSpec>> GWalkwaySnapsByClass;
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
			// 1. The Keep (HUB) — Courtyard deck (Z=38) & Porch edges (Z=68) replacing floating Z=840 vanilla snaps
			{
				TEXT("TradingPost"),
				TEXT("/Game/FactoryGame/Buildable/Factory/TradingPost/Build_TradingPost.Build_TradingPost_C"),
				{
					{ +535.0f,  +540.0f,   38.0f,    0.0f }, // East Courtyard steps
					{ -595.0f,  +540.0f,   38.0f,  180.0f }, // West Courtyard steps
					{  -30.0f, +1270.0f,   38.0f,   90.0f }, // Front Courtyard entry
					{ +525.0f,  +125.0f,   68.0f,    0.0f }, // East Porch edge
					{ -755.0f,  +135.0f,   68.0f,  180.0f }, // West Porch edge
				}
			},
			// 2. Timber Workshop — Open front porch floor (Z=45) replacing gable-peak Z=520
			{
				TEXT("Workshop"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Workshop/Build_Workshop.Build_Workshop_C"),
				{
					{ +265.0f,     0.0f,   45.0f,    0.0f }, // Front open workshop deck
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
			// 4. Timber Sawmill (Constructor Mk.1) — Top frame eave (Z=560) replacing floating Y=-460
			{
				TEXT("ConstructorMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/ConstructorMk1/Build_ConstructorMk1.Build_ConstructorMk1_C"),
				{
					{    0.0f,  -260.0f,  560.0f,  -90.0f }, // Back eave
					{ -242.0f,     0.0f,  560.0f,  180.0f }, // Left eave (clear of +X power pole)
				}
			},
			// 5. Stone Bloomery (Smelter Mk.1) — NEW: Side hearth terraces (Z=290)
			{
				TEXT("SmelterMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.Build_SmelterMk1_C"),
				{
					{ +215.0f,     0.0f,  290.0f,    0.0f },
					{ -215.0f,     0.0f,  290.0f,  180.0f },
				}
			},

			// --- Tier 2–3 Production & Logistics ---
			// 6. Cobble & Gear Mason (Assembler Mk.1) — NEW: Open overhead timber gantry (Z=663, right at ladder top!)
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
			// 7. Brass Foundry (Foundry Mk.1) — Proxy=(0,-40,0) Yaw=-180; Upper terrace Z=312 with open East gate at Actor X=-382
			{
				TEXT("FoundryMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/FoundryMk1/Build_FoundryMk1.Build_FoundryMk1_C"),
				{
					{ -382.0f,   -40.0f,  312.0f,  180.0f }, // Open gated terrace (-X Actor = +X Blender)
					{ -160.0f,  -278.0f,  312.0f,  -90.0f }, // Front-right terrace edge
				}
			},
			// 8. Waterwheel Pump (Water Extractor) — NEW: Flush oak pontoon deck (Z=156) so catwalks bridge water between pumps!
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
			// 9. Coach Depot (Truck Station) — NEW: Side flank decks (Z=110) & flank roofs (Z=568/584), clear of coach bay
			{
				TEXT("TruckStation"),
				TEXT("/Game/FactoryGame/Buildable/Factory/TruckStation/Build_TruckStation.Build_TruckStation_C"),
				{
					{ -543.0f,  -760.0f,  110.0f,  180.0f }, // West ground flank
					{ +1045.0f, -760.0f,  110.0f,    0.0f }, // East ground flank
					{ -489.0f,  -755.0f,  568.0f,  180.0f }, // West flank roof terrace
					{ +969.0f,  -760.0f,  584.0f,    0.0f }, // East flank roof terrace
				}
			},

			// --- Tier 4 Infrastructure & Manufacturing ---
			// 10. Clockwork Grand Assembler (Manufacturer Mk.1) — NEW: Open flat rooftop deck (Z=690)
			{
				TEXT("ManufacturerMk1"),
				TEXT("/Game/FactoryGame/Buildable/Factory/ManufacturerMk1/Build_ManufacturerMk1.Build_ManufacturerMk1_C"),
				{
					{ +717.0f,     0.0f,  690.0f,    0.0f },
					{ -717.0f,     0.0f,  690.0f,  180.0f },
					{    0.0f,  +642.0f,  690.0f,   90.0f },
					{    0.0f,  -572.0f,  690.0f,  -90.0f },
				}
			},
			// 11. Power Tower with Platform — Flush balcony (Z=1975, ±414) aligned with 3 new gilded boarding gates!
			{
				TEXT("PowerTowerPlatform"),
				TEXT("/Game/FactoryGame/Buildable/Factory/PowerTower/Build_PowerTowerPlatform.Build_PowerTowerPlatform_C"),
				{
					{ +414.0f,     0.0f, 1975.0f,    0.0f }, // East center gate
					{ +414.0f,  +200.0f, 1975.0f,    0.0f },
					{ +414.0f,  -200.0f, 1975.0f,    0.0f },
					{    0.0f,  -414.0f, 1975.0f,  -90.0f }, // South center gate
					{ +200.0f,  -414.0f, 1975.0f,  -90.0f },
					{ -200.0f,  -414.0f, 1975.0f,  -90.0f },
					{    0.0f,  +414.0f, 1975.0f,   90.0f }, // North center gate
					{ +200.0f,  +414.0f, 1975.0f,   90.0f },
					{ -200.0f,  +414.0f, 1975.0f,   90.0f },
				}
			},

			// --- Tier 5 Oil, Alchemy & Geothermal ---
			// 12. Ley-Line Extractor (Oil Extractor) — Proxy=(0,+110,0); Mid derrick deck Z=854 with gated rail!
			{
				TEXT("OilPump"),
				TEXT("/Game/FactoryGame/Buildable/Factory/OilPump/Build_OilPump.Build_OilPump_C"),
				{
					{    0.0f,  +338.0f,  854.0f,   90.0f }, // Front derrick deck
					{    0.0f,  -118.0f,  854.0f,  -90.0f }, // Rear derrick deck
					{ +223.0f,  +110.0f,  854.0f,    0.0f }, // East derrick deck
					{ -223.0f,  +110.0f,  854.0f,  180.0f }, // West derrick deck
				}
			},
			// 13. Distillation Alembic (Oil Refinery) — Lower stone terrace (Z=395) + Upper mahogany gallery (Z=1159), both gated!
			{
				TEXT("OilRefinery"),
				TEXT("/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C"),
				{
					{ +466.0f,     0.0f,  395.0f,    0.0f }, // Lower East gate
					{ -466.0f,     0.0f,  395.0f,  180.0f }, // Lower West gate
					{    0.0f,  +880.0f,  395.0f,   90.0f }, // Lower Front end
					{    0.0f,  -880.0f,  395.0f,  -90.0f }, // Lower Rear end
					{ +280.0f,   -40.0f, 1159.0f,    0.0f }, // Upper gallery East gate
					{ -280.0f,   -40.0f, 1159.0f,  180.0f }, // Upper gallery West gate
				}
			},
			// 14. Aether Combustion Engine (Fuel Generator) — Crimson octagonal deck (Z=425) replacing smokestack Z=1640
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
			// 15. Alchemical Bottler (Packager) — NEW: Upper stone terrace (Z=494)
			{
				TEXT("Packager"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Packager/Build_Packager.Build_Packager_C"),
				{
					{ +373.0f,     0.0f,  494.0f,    0.0f },
					{ -373.0f,     0.0f,  494.0f,  180.0f },
				}
			},
			// 16. Geothermal Vent Tap — Red-timber derrick terrace (Z=848) with gated rails!
			{
				TEXT("GeneratorGeoThermal"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorGeoThermal/Build_GeneratorGeoThermal.Build_GeneratorGeoThermal_C"),
				{
					{ +185.0f,  -523.0f,  848.0f,  -90.0f },
					{ +185.0f,  +523.0f,  848.0f,   90.0f },
					{ +708.0f,     0.0f,  848.0f,    0.0f },
				}
			},

			// --- Tier 6 Railways ---
			// 17. Grand Railway Terminal — Upper catwalk (Z=778) + Ground stone platform (Z=100)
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
			// 18. Solid Freight Platform — Upper catwalk (Z=778) + Ground stone platform (Z=100)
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
			// 19. Fluid Freight Platform — Upper catwalk (Z=778) + Ground stone platform (Z=100)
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
			// 20. Stone Rail Platform (Empty Platform) — NEW: Ground stone platform (Z=100)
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
			// 21. Catwalk Rail Platform (Empty Platform w/ Catwalk) — Upper catwalk (Z=778) + Ground platform (Z=100)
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
			// 22. Alchemical Calcinator (Blender) — Lower iron deck (Z=178) + Upper mahogany gantry (Z=791)
			{
				TEXT("Blender"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Blender/Build_Blender.Build_Blender_C"),
				{
					{ +846.0f,     0.0f,  178.0f,    0.0f }, // Lower East deck
					{ -846.0f,     0.0f,  178.0f,  180.0f }, // Lower West deck
					{ +679.0f,     0.0f,  791.0f,    0.0f }, // Upper gantry East gate
					{ -679.0f,     0.0f,  791.0f,  180.0f }, // Upper gantry West gate
				}
			},
			// 23. Arcane Familiar Rookery (Drone Port) — Stone landing pad deck (Z=370) replacing floating Z=790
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
			// 24. Mana Core Reactor (Nuclear Power Plant) — Octagonal promenade (Z=370) + Port-house deck (Z=570)
			{
				TEXT("GeneratorNuclear"),
				TEXT("/Game/FactoryGame/Buildable/Factory/GeneratorNuclear/Build_GeneratorNuclear.Build_GeneratorNuclear_C"),
				{
					{ +1385.0f,    0.0f,  370.0f,    0.0f },
					{ -1385.0f,    0.0f,  370.0f,  180.0f },
					{     0.0f, -1385.0f, 370.0f,  -90.0f },
					{  +417.0f, +1520.0f, 570.0f,    0.0f },
					{  -417.0f, +1520.0f, 570.0f,  180.0f },
				}
			},
			// 25. Runic Resonance Monolith (Particle Accelerator) — Upper hall cornice (Z=822) + Lower plinth (Z=205)
			{
				TEXT("HadronCollider"),
				TEXT("/Game/FactoryGame/Buildable/Factory/HadronCollider/Build_HadronCollider.Build_HadronCollider_C"),
				{
					{ +1798.0f,    0.0f,  822.0f,    0.0f },
					{ +1150.0f, -1008.0f, 822.0f,  -90.0f },
					{ +1150.0f, +1008.0f, 822.0f,   90.0f },
					{ +1802.0f,    0.0f,  205.0f,    0.0f },
				}
			},
			// 26. Astral Power Augmenter (Alien Power Augmenter) — Exact East & West ladder landing pads (Z=253)
			{
				TEXT("AlienPowerBuilding"),
				TEXT("/Game/FactoryGame/Buildable/Factory/AlienPower/Build_AlienPowerBuilding.Build_AlienPowerBuilding_C"),
				{
					{ +1054.0f,    0.0f,  253.0f,    0.0f }, // East ladder landing pad
					{ -1054.0f,    0.0f,  253.0f,  180.0f }, // West ladder landing pad
				}
			},
			// 27. Celestial Altar (Converter) — NEW: Stone terrace (Z=220)
			{
				TEXT("Converter"),
				TEXT("/Game/FactoryGame/Buildable/Factory/Converter/Build_Converter.Build_Converter_C"),
				{
					{ +700.0f,     0.0f,  220.0f,    0.0f },
					{ -700.0f,     0.0f,  220.0f,  180.0f },
				}
			},
			// 28. Arcane Singularity Forge (Quantum Encoder) — NEW: Main forge deck (Z=382)
			{
				TEXT("QuantumEncoder"),
				TEXT("/Game/FactoryGame/Buildable/Factory/QuantumEncoder/Build_QuantumEncoder.Build_QuantumEncoder_C"),
				{
					{ +958.0f,     0.0f,  382.0f,    0.0f },
					{ -958.0f,     0.0f,  382.0f,  180.0f },
				}
			},

			// --- Custom Native FantisFactory Steam Power Buildings (NEW!) ---
			// 29. Firetube Steam Boiler — Gated East/West catwalk decks (Z=323)
			{
				TEXT("FF_SteamBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableSteamBoiler"),
				{
					{ +358.0f,     0.0f,  323.0f,    0.0f },
					{ -358.0f,     0.0f,  323.0f,  180.0f },
				}
			},
			// 30. Mithril Boiler — Gated East/West catwalk decks (Z=330)
			{
				TEXT("FF_MithrilBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableMithrilBoiler"),
				{
					{ +392.0f,     0.0f,  330.0f,    0.0f },
					{ -392.0f,     0.0f,  330.0f,  180.0f },
				}
			},
			// 31. Arcane Boiler — Gated East/West catwalk decks (Z=446)
			{
				TEXT("FF_ArcaneBoiler"),
				TEXT("/Script/FantisFactory.FFBuildableArcaneBoiler"),
				{
					{ +690.0f,     0.0f,  446.0f,    0.0f },
					{ -690.0f,     0.0f,  446.0f,  180.0f },
				}
			},
			// 32. Steam Turbine — Side stone/iron decks (Z=109)
			{
				TEXT("FF_SteamTurbine"),
				TEXT("/Script/FantisFactory.FFBuildableSteamTurbine"),
				{
					{ +345.0f,     0.0f,  109.0f,    0.0f },
					{ -345.0f,     0.0f,  109.0f,  180.0f },
				}
			},
			// 33. Mithril Steam Turbine — Side stone decks (Z=118)
			{
				TEXT("FF_MithrilSteamTurbine"),
				TEXT("/Script/FantisFactory.FFBuildableMithrilSteamTurbine"),
				{
					{ +368.0f,     0.0f,  118.0f,    0.0f },
					{ -368.0f,     0.0f,  118.0f,  180.0f },
				}
			},
			// 34. Astral Steam Dynamo — Side iron decks (Z=400)
			{
				TEXT("FF_AstralSteamDynamo"),
				TEXT("/Script/FantisFactory.FFBuildableAstralSteamDynamo"),
				{
					{ +740.0f,     0.0f,  400.0f,    0.0f },
					{ -740.0f,     0.0f,  400.0f,  180.0f },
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
			return;
		}

		int32 LoadedClasses = 0;
		int32 TotalPoints = 0;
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

		GbWalkwayRegistryInitialized = true;
		UE_LOG(LogFantisFactory, Log, TEXT("FantisWalkwaySnap: Registered %d custom APT_Walkway_C snap points across %d buildings."), TotalPoints, LoadedClasses);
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
		const TArray<FSnapSpec>* CustomSnaps = GWalkwaySnapsByClass.Find(BuildableClass);
		if (!CustomSnaps)
		{
			return;
		}
		UClass* WalkwayType = GetWalkwayAttachmentType();
		if (!IsValid(WalkwayType))
		{
			return;
		}

		// Strip only existing APT_Walkway_C entries so all APT_Sign* and other snap types remain untouched.
		Points.RemoveAll([WalkwayType](const FFGAttachmentPoint& Pt)
		{
			return Pt.Type == WalkwayType;
		});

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
