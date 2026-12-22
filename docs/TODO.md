# FantisFactory Backlog & TODO

Active backlog and community suggestions for upcoming **FantisFactory** releases (`v0.9.6+`).

---

## 1. Active Community Suggestions & Feature Backlog

- [ ] **Optional Visual Polish:**
  - Low-priority / deferred machine silhouette polish (`#suggestion-box` → `Polished buildings`, Thread `1577361767053660260`).

---

## 2. Recently Completed (Shipped in `v0.6.7`–`v0.9.6`)

- [x] **Wingless Drakes & 3-Headed Hydras, Keep Milestone Dirigible Airship, Local SFX Studio v2 Creature Audio & Machine Foley (`v0.9.6` + `FantisFactoryMedia v1.2.4`):**
  - Replaced all 8 vanilla Spitter variants with rigged **Wingless Drakes** (`SK_FF_Drake`, Small variants) and **Alpha 3-Headed Hydras** (`SK_FF_Hydra`, Alpha variants) with 4 biome material sets each (Forest, Desert, Aquatic, Red Forest), baked snout `fireSocket`/`muzzleSocket` bones, native C++ `UFFDrakeAnimInstance` (with skeleton-mismatch guard, pose sanitization, and fixed bounds), renamed `Drake Remains` / `Drake & Hydra Bestiary` / `Beast Protein (Drake)`, and re-voiced Master Aldric's 3 Spitter Bestiary lines.
  - Added the **Keep Milestone Dirigible Airship** (`SM_FF_KeepDirigible_*`) replacing the HUB milestone freighter with a fantasy dirigible, gondola, cargo sling, rope, and spinning propellers.
  - Overhauled creature SFX with Local SFX Studio v2 multi-layer game-audio masters (`-12.5` / `-13.5 LUFS`, `-1.2 dBFS` clip-free peak) across **Cyclops** (animation-synced roar timing + balanced walk/run stomp loudness), **Drakes** (deep gravelly growl replacing high-pitched screech + crisp fireball spit), **Hydras** (roar + fire breath), **Sky Dragons**, and **Woodcutter's Axe**.
  - Reset machine audio to the clean vanilla Wwise baseline and added animation-synced foley for the **Guild Shaping Mill** (flywheel bed, cam lift, hammer impacts) and **Grand Assembler** (gear bed, brass press, escapement, start/stop).

- [x] **Valley Cyclops Overhaul, Refinery Ladders, 48-Mesh LOD Fix & Zero-Flicker HUD (`v0.9.5` + `FantisFactoryMedia v1.2.3`):**
  - Replaced the valley Space Giraffe (Bean) with a rigged high-poly **Cyclops** (`SK_FF_Cyclops`) driven by a native C++ cross-fading `UFFCyclopsAnimInstance`, custom 3D-attenuated Cyclops Roar/Stomp/Hurt/Death SFX, vanilla Bean audio suppression (preserving shoulder bounce), updated Sky Dragon meshes/audio, and regenerated Master Aldric Cyclops/shop/narrative VO lines.
  - Added solid upper ladder backing collision + East lower ladder + boarding gate on `SM_FF_DistillationAlembic` and fixed mesh-local `BP_LadderComponent` alignment (`FGColoredInstanceMeshProxy` parent, `Yaw = 180°`) so both Refinery ladders climb cleanly.
  - Clean-reimported 48 static meshes with stale UE5 `OriginalSectionInfoMap` entries (fixing distant LOD roof texture swaps on `SM_FF_TimberSawmill` and 47 other meshes) and hardened `tools/ue_import_pipeline.py`.
  - Added synchronous `UTextBlock::SetText` / `URichTextBlock::SetText` pre-hooks in `FantisUIThemePatcher.cpp`, eliminating the 5 Hz `"Objective: Build the Space Elevator"` / `"Build the Spire of Ascension"` HUD flicker on dedicated servers and new saves.
- [x] **1st-Person Fantasy Outfits, Matte Pioneer Cloth, Tatami PBR Overhaul & Trackside Semaphores (`v0.9.4`):**
  - Built 4 dedicated 72-bone 1st-person fantasy outfit meshes (`SK_FF_Outfit_*_1P`) with outfit-matched matte 1P gloves, eliminated sunlight metallic glare on Pioneer outfits/helmets, regenerated core Tatami PBR materials & seamless 4-way stone/cobble/iron foundations, upgraded Mk.2 Mithril pipes, cleared Personnel Elevator glass glare, and fixed Block/Path Semaphore train clearance.

- [x] **In-House Pioneer Avatar Appearance & Accessories Overhaul (`v0.9.3` + `FantisFactoryIcons v1.2.1`):**
  - 4 full-body 3D fantasy outfits rigged to the vanilla Pioneer skeleton with live Keep Wardrobe cloth tinting (`MM_Cloth_Master`, `0` extra shaders): **High Arcane Archmage** (new default), **Guild Apprentice**, **Steampunk Artificer**, and **Ironclad Guild Knight**, plus clean **Classic Pioneer Suit** fallback — live-switchable in Mod Config without returning to the Main Menu.
  - 14 custom hero helmets with live Keep Wardrobe tinting, pure pitch jet-black shadow faces with glowing eyes, and flush armor collar alignment, plus 7 Build Staff skins, 8 fantasy Trinkets, and Winged Cloak Parachute — 100% in-house (`0` external mod dependencies) with 64 new Keep Wardrobe icons.

- [x] **Custom Machine Daisy-Chaining (`v0.9.2`):** Enabled `mAllowDaisyChaining` on all 6 native C++ powered machines (Timber Windmill, Masonry Windmill, Aether Wind Spire, Brass Steam Turbine, Mithril Steam Turbine, and Astral Steam Dynamo) so newly built and existing save instances support 2 power connections once Daisy-Chain Conduit is unlocked.
- [x] **Caterium Scholar's Study (MAM) Swap Hotfix (`v0.9.1`):** Fixed swapped names, descriptions, and icons on `Research_Caterium_5_2` (**Daisy-Chain Conduit**) and `Research_Caterium_7_1` (**Arcane Programmable Splitter**).
- [x] **Ironclad Knight Automaton, Seamless World-Metric Ramps & Medieval Guild Mason's Stencils Overhaul (`v0.9.0` + `FantisFactoryIcons v1.2.0`):**
  - Separate drivable medieval **Ironclad Knight Automaton** vehicle variant in the Guild Shop with custom Blueprints, dispenser, high-poly watertight mesh, and Standard/HC/Mono icons.
  - 9 seamless world-metric ramp & corner-ramp meshes wired across all 105 ramp buildables (5 foundation sets) eliminating UV stretching.
  - Full **Medieval Guild Mason's Stencils** overhaul: 4K `TX_FF_Stencils_4096x4096` atlas across all 81 opaque materials, 8 distinct isometric 3D foundation-slab Guild Shop pack icons, and 65 Customizer pattern preview icons + mason's scrub brush eraser.
- [x] **Collision, Windmill Crowding Orbs & Mark Two–Six VO Polish (`v0.8.6` + `FantisFactoryMedia v1.2.2`):** Fixed Scholar's Study roof collision & Distillation Alembic top walkway collision; tuned Windmill crowding range orbs to match crowding radius and display only while building Windmills (`R` toggle); regenerated 9 VOs so `Mk.2`–`Mk.6` read naturally as "Mark Two"–"Mark Six".
- [x] **Audio Controls, Temporal Leech Aura & Gameplay Fixes (`v0.8.3`–`v0.8.5` + `FantisFactoryMedia v1.2.0–1.2.1` + `FantisFactoryIcons v1.1.1`):**
  - Bound all custom SFX/VO/UI/ambient audio to live Satisfactory 1.2 Master/SFX/VO/UI/Constructor volume sliders & tuned gain/EQ.
  - Added proximity time-dilation + world desaturation aura around **Temporal Leeches**, fixed Workshop side wall collision, suppressed spurious single-player "Player joined" toast, fixed one-shot Dragon flyover Aldric VO, restored old Mace/Chainsaw SFX, regenerated 7 VOs without uppercase pauses, restored Crude Oil icons, and redesigned Iron Plate vs. Riveted Plate icons.
- [x] **3 New Royalty-Free Bardic Soundbox (Boombox) Mixtapes (19 Full-Length Tracks, Custom Cassette Art & 3 Master Aldric Unlock VOs):** *Bard's Guild: Hearth & Tavern Ballads*, *Artificer's Guild: Clockwork & Brassworks*, and *Collegium Arcana: Sanctum & Starfire* (`2` Guild Coupons each in the Quartermaster Stall) *(Thread `1577350611408658464`, Shipped `v0.8.3` + `FantisFactoryMedia v1.2.0`)*
- [x] **Manta Dragon Volumetric Fire Breath, Dragon Roar SFX, Vanilla Manta Whale Sound Suppression, Inventory Icon Readability Overhaul (48 Hero Re-Renders + 788 Global Contrast/Rim Pass + Vanilla Somersloop/Mercer Sphere Icons Restored) & Master Aldric Guild Shop Pack Unlock VO** *(Thread `1579681211083915424`, Shipped `v0.8.1` + `FantisFactoryMedia v1.1.0` + `FantisFactoryIcons v1.1.0`)*
- [x] **5 New Guild Shop Architecture & Decor Packs (25 High-Poly Props) + "Pet the Sky Dragon" Free Trophy Unlock + 3-Plugin Asset Split (`FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`)** *(Thread `1580819243535171624`, Shipped `v0.8.0`)*

- [x] **Single-Target Woodcutter's Axe, 177 Height-Specific Arch Icons, Seamless Cobble Quarter Extensions & BC3/DXT5 Icon Compression** *(Shipped `v0.7.5`)*
- [x] **Clockwork Automaton Waystation (Inline Docking, Belt Snapping, Dual-Side Flippable Path, Animated Loading Arm, Map/Compass Icon) + All-4-Side Building Catwalk Snapping + Server Collision Audit + Water Extractor Ladder** *(Shipped `v0.7.3`–`v0.7.4`)*
- [x] **High-Poly Clockwork Automaton (Factory Cart) & Drivable Guild Timber Wagon (Cyber Wagon) with Kimodo Mount Animations, Custom Sounds & Large Cargo Storage** *(Thread `1580813235337044090`, Shipped `v0.7.2`)*
- [x] **High-Poly Keep Re-Generation (Workbench, Burners, Kiosk, Braziers & Flame Lamp Posts)** *(Shipped `v0.7.2`)*

- [x] **All-Building Animations, VFX & Stable Audio SFX Overhaul + Train Signal Fix** *(Shipped `v0.7.0`)*
- [x] **Monolith Electric Show, Astral Gates & Astral Ley-Line Augmenter Collector Cupola** *(Thread `1580666305231458364`, Shipped `v0.6.8`)*
- [x] **Fluid Coach Depot AAA Overhaul & Hose Alignment** *(Thread `1578252842408616068`, Shipped `v0.6.8`)*
- [x] **Top-Right HUD `"Build the Spire of Ascension"` Objective Fix** *(Thread `1578252842408616068`, Shipped `v0.6.8`)*
- [x] **Sculpted Ladders on Constructors & Miners** *(Timber Sawmill, Timber Auger, Deep Core Drill, Runed Deep Bore Mk.3 — Shipped `v0.6.8`)*
- [x] **Machine Power-Line Alignment Audit & Fixes** *(5 floating machines + both Power Towers — Shipped `v0.6.8`)*
- [x] **Rebrands + Master Aldric VO:** `"Blade Runners"` → **Wind Riders**, `"Power Shard"` → **Temporal Fragment**, `"Power Slug"` → **Temporal Leech** *(Shipped `v0.6.8`)*
- [x] **4-Way Seamless Stone, Cobble & Marble Foundations + Leaded Conservatory Roofs** *(Shipped `v0.6.7`)*
