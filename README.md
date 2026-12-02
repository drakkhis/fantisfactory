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
├── FantisFactory/                   # SML ^3.12.1 C++20 Unreal Engine 5.6.1-CSS plugin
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

## Current Release Status & Next Milestones

- **Completed (v0.4.1 — Tiers 0–6, Satisfactory `1.2+`):**
  1. **Tiers 0–1 (Vertical Slice):** Frontier Timber & Wrought Iron — fuel-free **Woodcutter's Axe**, **Timber Planks**, **Architect's Staff**, **Warding Rod**, **Arrival Vessel**, **The Keep** (6-stage progressive courtyard & Arcane Crystal terminal), **Hearth Burner**, **Mk.1 Wooden Rollers**, **Stone Bloomery**, **Timber Sawmill**, **Timber Windmill**, and **The Spire of Ascension (Phase 1)**.
  2. **Tier 2:** Stone Masonry, Iron Gears, Charcoal Kilns, **Mk.2 Brass-Strapped Rollers & Lifts**, and Masonry upgrades.
  3. **Tier 3:** Brass Alloys, **Steam Boilers & Turbines**, **Masonry Windmills**, **Water Wheel Pump**, **Stone Cistern** (with live volumetric fluid visuals), **Copper Fluid Pipes** & **Pipe Flow Sight Rings**, and **The Spire of Ascension (Phase 2)**.
  4. **Tier 4:** High Clockwork & Conjured Timber — infinite automated **Conjured Timber**, **Clockwork Grand Assembler**, **Clockwork Cogitator**, **Mk.3 Clockwork Track Rollers & Lifts**, **Pneumatic Tubes**, **Deep-Core Drill**, **Aether Capacitor**, **Drafting Table (Blueprint Designer)**, and **Animated Spire of Ascension (Phase 2 & 3)**.
  5. **Tier 5 (The Alchemical Era):** **Ley-Line Extractor**, **Distillation Alembic**, **Alchemical Bottler**, **Aether Combustion Engine**, **Grand Glass Cistern** (volumetric clear glass), **Mk.4 Runed Mithril-Inlaid Rollers & Lifts**, **Heavy Steam-Wain**, **Tanker Coach**, **Fluid Coach Depot**, **Priority Cut-Off Lever**, **Geothermal Vent Tap**, **Aether-Wing Harness**, and **Arcane Arquebus**.
  6. **Tier 6 (High-Pressure Conduits, Grand Railways & Phase 3):** Native **Aether Wind Spire** (140–252 MW), **Mithril-Banded Pipe Mk.2**, **Arcane Pressure Pump Mk.2**, **Grand Drafting Hall Mk.2**, **Phase 3 Spire Payloads** (**Arcane Computing Matrix**, **Clockwork Drive Engine**, **Celestial Gyroscope**), and Tier 6 **Grand Railways** progression & custom visual pass (Runed Rail Track, Runed Steam Locomotive, Guild Freight Carriage, Grand Railway Terminal, Freight/Rail Platforms, Arcane Semaphores, Iron Buffer Stop).
  - Also includes full Tier 0–6 **Scholar's Study (MAM)** research trees & Runic Cipher-Slate Alternate Recipes, **Quartermaster Stall (AWESOME Shop)** architectural/logistics overhauls, **Clockwork Personnel Elevator**, real-world acoustic SFX & the *Bard's Guild* Boombox mixtape, and vanilla-parity build/inventory icons.
- **Next Milestones:** **Tier 7** through **Tier 9** (Void-Shard Mana Reactors, Astral Transmutation, Philosopher's Stone, and Final Spire Ascension).

---

## Audio & Music Credits

FantisFactory replaces sci-fi industrial sounds with real-world acoustic recordings and includes a free medieval Boombox mixtape (*Bard's Guild: Songs of the Realm*). Full per-file provenance and license links are documented in [`assets/audio/LICENSES.md`](assets/audio/LICENSES.md).

### Boombox Mixtape — *Bard's Guild: Songs of the Realm*
- **RandomMind** — *"The Old Tower Inn"*, *"Market Day"*, *"The Bard's Tale"*, and *"Minstrel Dance"* (**CC0 1.0 Universal**).
- **Kevin MacLeod** ([incompetech.com](https://incompetech.com)) — *"Minstrel Guild"*, *"The Britons"*, and *"Midnight Tale"* (**Creative Commons: By Attribution 4.0**, [creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/)).

### Acoustic Foley & Industrial Heritage Recordings
- **Work With Sounds & Partner Museums** (Technical Museum of Slovenia, Museum of Municipal Engineering, La Fonderie, Torsten Nilsson, Konrad Gutkowski) (**CC BY 4.0**).
- **Glaneur de sons**, **rockseller**, and **Marcelo Fernandez (`marcelofg55`)** (**CC BY 3.0**).
- **milo**, **Nostrifikator**, **gsb1039**, **Barina**, **NoirPhantom89**, **qubodup**, **StarNinjas**, **Stoner Games**, **kheetor**, **XilliX**, **SketchMan3**, **WolfTech**, and **rubberduck** (**CC0 1.0 Universal**).
