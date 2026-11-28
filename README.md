# FantisFactory — Satisfactory Medieval Fantasy & Magic Overhaul

**FantisFactory** is a 10-tier total progression and visual overhaul mod for **Satisfactory `1.2+`** built with **C++20**, **SML `^3.12.1`**, **Unreal Engine `5.6.1-CSS`**, and **Blender `5.3.0`**.

[![FantisFactory: Realmfall — Watch First Look on YouTube](https://img.youtube.com/vi/5yreaq3duyQ/maxresdefault.jpg)](https://youtu.be/5yreaq3duyQ)

Progression spans **Tiers 0–9 (50 sequential steps)**:
1. **Tiers 0–1 (Vertical Slice):** Frontier Timber & Wrought Iron — fuel-free **Woodcutter's Axe**, **Timber Planks**, **Hearth Burner**, **Mk.1 Wooden Rollers**, **Stone Bloomery**, **Timber Sawmill**, and **The Spire of Ascension (Phase 1)**.
2. **Tiers 2–3:** Stone Masonry, Iron Gears, Charcoal Kilns, Brass Alloys, Steam Boilers & Turbines, and Tarnished Copper Fluid Pipes.
3. **Tiers 4–6:** High Clockwork (**Conjured Timber** automated wood recipe), Alchemical Distillation Alembics, and Mithril Sky-Forging.
4. **Tiers 7–9:** Void-Shard Mana Reactors, Clockwork Owl Familiars, Astral Transmutation, Philosopher's Stone, and Final Spire Ascension.

---

## Quickstart

```bash
# Verify full environment, tools, Drive docs, asset packs, Blender setup & unit tests
./tools/check_env.sh

# Run standalone C++20 progression tests & Python tooling checks
./tools/run_tests.sh

# Build FactoryEditor Linux Development with FantisFactory plugin
./tools/build_editor.sh

# Audit vanilla Satisfactory Tier 0-1 classes
.venv/bin/python tools/inspect_vanilla.py tier0-audit
```

---

## Repository Layout

```text
fantisfactory/
├── AGENTS.md                        # Architecture, UE5/SML rules & 50-step order
├── README.md                        # Project overview & quickstart
├── requirements.txt                 # Python asset pipeline dependencies (.venv)
├── .env.example                     # Local toolchain environment template
├── docs/
│   ├── PROJECT_MASTER_ROADMAP.md    # Synced master roadmap (from Google Drive)
│   ├── TIER_00_WORKFLOW.md .. 09    # Synced per-tier 5-step workflows
│   ├── ASSET_PACKS_INVENTORY.md     # Curated CC0 textures, 3D models & HDRI
│   ├── ENVIRONMENT_SETUP.md         # Full modding, Blender & UE5 pipeline guide
│   └── gdrive_manifest.json         # Drive folder & document ID mapping
├── FantisFactory/                   # SML ^3.12.0 C++20 Unreal Engine 5.6.1-CSS plugin
│   ├── FantisFactory.uplugin
│   ├── Config/                      # AccessTransformers.ini, Alpakit.ini, PluginSettings.ini
│   ├── Content/                     # Cooked .uasset/.umap assets only (kept clean)
│   ├── Resources/                   # Icon128.png
│   ├── Source/FantisFactory/        # C++20 module, progression core & SML root modules
│   └── Tests/                       # Pure C++20 unit tests
├── assets/
│   ├── blender/templates/           # FantisFactory_UE5_Starter.blend
│   ├── blender/tier00..tier09/      # Tier-organized .blend & FBX assets
│   ├── packs/                       # Poly Haven CC0 3D kitbash models & manifests
│   └── textures/                    # Downloaded CC0 PBR packs, HDRI & UE-ready ORM sets
├── tools/
│   ├── bin/                         # ficsit, retoc, wwise-cli
│   ├── reference/                   # Symlinks to SML & Satisfactory game resources
│   ├── env.sh                       # Shared path configuration
│   ├── sync_gdrive_docs.sh          # Sync roadmap & workflows from Drive
│   ├── inspect_vanilla.py           # Query CommunityResources/Docs/en-US.json
│   ├── download_asset_packs.py      # Download CC0 Poly Haven & AmbientCG packs
│   ├── pack_pbr_for_ue.py           # Normalize PBR textures into UE5 ORM sets
│   ├── blender_ue_toolkit.py        # Starter template, Asset Library, FBX & icon tools
│   ├── ue_import_pipeline.py        # Headless UnrealEditor-Cmd batch importer
│   ├── run_tests.sh                 # C++20 tests & Python checks
│   ├── build_editor.sh              # Build FactoryEditor Linux Development
│   ├── package_release.sh           # Multi-target RunUAT Shipping package -> dist/
│   ├── deploy_local.sh              # Install packaged mod locally
│   └── check_env.sh                 # Full environment verification
├── build/                           # Local compiled test binaries & logs
└── dist/                            # Staged Shipping release archives
```

---

## Next Milestones (Vertical Slice — Tiers 0 & 1)
1. Implement **Step 0.1–0.2:** `Equip_WoodAxe` (fuel-free `AFGChainsaw` derivative + custom axe mesh), `Desc_TimberLog`, `Desc_TimberPlanks`, `Desc_CutStone`, `Desc_WroughtIronIngot`, `Desc_IronFittings`, and `Equip_BuildStaff`.
2. Implement **Step 0.3–0.5:** The Keep (HUB reskin), Stone Workbench, Hearth Burner, Pit Miner, Mk.1 Wooden Roller Belt, Timber Power Post, and HUB Upgrades 1–6.
3. Implement **Step 1.1–1.5:** Native Copper, Clay/Silt, Stone Bloomery, Timber Sawmill, Mk.1 Wooden Bucket Lift, Timber Splitter/Merger, Scholar's Study (MAM), and Spire of Ascension Phase 1.
