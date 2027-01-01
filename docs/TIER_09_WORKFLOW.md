# Tier 9 Workflow: Ascendant Arcana & Final Spire Completion

**Theme:** Mastery over reality, time, and creation—The Philosopher's Stone, Void Essence singularities, Astral Gateways, Mk.6 Astral Conduits, and the Phase 5 Final Ascension of the Spire of Ascension.  
**Goal:** Deliver the endgame production challenge with balanced Superheated Steam integration, animated celestial machinery, two AAA geometry/look-dev passes with zero Z-fighting, and the completed Spire of Ascension.

---

### Step 9.1 — Resources
- [x] **Void Essence (`Desc_DarkEnergy_C`):** Dark crimson-violet abyssal vapor harvested from Singularity Forges and Celestial Transmutation Altars.
- [x] **Starlight Condensate (`Desc_QuantumEnergy_C`):** Radiant aqua-gold celestial light gas distilled on the Celestial Transmutation Altar (`Build_Converter_C`) and channeled inside the Arcane Singularity Forge (`Build_QuantumEncoder_C`).

### Step 9.2 — Items (16 Tier 9 Parts & Fluids, Zero Fuel Loops)
- [x] **Arcane Diamonds (`Desc_Diamond_C`):** Prismatic faceted gems condensed under intense thermal pressure (`SM_FF_ArcaneDiamond`).
- [x] **Chrono-Shard (`Desc_TimeCrystal_C`):** Time-locked crystal prism hovering inside a rotating Sun-Gold gimbal (`SM_FF_ChronoShard`).
- [x] **Astral Ingot (`Desc_FicsiteIngot_C`) & Astral Sigil Lattice (`Desc_FicsiteMesh_C`):** Tri-alloyed radiant bullion and interlocking rune filigree plates.
- [x] **Crystallized Void Sphere (`Desc_DarkMatter_C`):** Condensed cosmic singularity suspended in a runic cage (`SM_FF_CrystallizedVoidSphere`).
- [x] **Reality Anchor (`Desc_QuantumOscillator_C`) & Chrono-Arcane Matrix (`Desc_TemporalProcessor_C`):** Precision spacetime stabilization & calculation cores.
- [x] **Singularity Vessel (`Desc_SingularityCell_C`):** Sealed miniature warp containment core (`mEnergyValue = 0` — zero fuel loop).
- [x] **Ascendant Aetherium (`Desc_Ficsonium_C`) & Aetherium Mana Rod (`Desc_FicsoniumFuelRod_C`):** Purified Void-Ash transmutation ingots and endgame reactor rods.
- [x] **Astral Power Matrix (`Desc_AlienPowerFuel_C`):** Research-unlocked amplification core boosting Astral Ley-Line Augmenters to 30% realm power multiplication.
- [x] **Spire Phase 5 Final Payloads:** **The Philosopher's Stone (`Desc_SpaceElevatorPart_10_C`)**, **Astral Warp Vessel (`Desc_SpaceElevatorPart_11_C`)**, and **Grand Grimoire Nexus (`Desc_SpaceElevatorPart_12_C`)**.

### Step 9.3 — Machines & Final Spire Completion
- [x] **Celestial Transmutation Altar (`Build_Converter_C`):** White marble cathedral sanctuary with hovering animated astrolabe crown (`SM_FF_CelestialAltar` + `SM_FF_CelestialAltar_Astrolabe` + VAT VFX suppression via `SM_FF_CelestialAltar_VfxProxy`).
- [x] **Arcane Singularity Forge (`Build_QuantumEncoder_C`):** Monumental 8-ribbed cathedral observatory housing a swirling captured nebula sphere and 3-axis armillary gyroscope (`SM_FF_ArcaneSingularityForge` + `SM_FF_SingularityForge_NebulaCore` + `SM_FF_SingularityForge_Rings`, skeletal `SK_QuantumEncoder_01` hidden).
- [x] **Main & Satellite Astral Gates (`Build_Portal_C`, `Build_PortalSatellite_C`):** Runestone-and-Sun-Gold teleportation arches with state-reactive spinning `SM_FF_AstralGate_Halo` rings (`Idle 0.25x`, `Linked 1.0x`, `Traversable 2.6x`).
- [x] **The Spire of Ascension — Phase 5 Final Form (`SM_FF_SpireOfAscension_Phase5`):** Triggered cleanly via `ComputeSpireVisualPhase(LastTierOfPhase, PhasePriority, bIsGameCompleted)` with orbiting `SM_FF_SpireP5_FloatingSanctuaries`, counter-tilted `SM_FF_SpireP5_CelestialCrown`, and ascending `SM_FF_SpireP5_AuroraRibbons`.

### Step 9.4 — Belts & Logistics
- [x] **Astral Conduit Belt Mk.6 (`Build_ConveyorBeltMk6_C`):** 1,200 items/min white-marble & glowing starlight-gold spline belt (`SM_FF_AstralConduitBelt_Mk6`, custom `T_FF_AstralConduitMk6_{BC,N,MREO}` on `MI_ConveyorBelt_Mk6_01` with zero new base `ShaderMapHash`es).
- [x] **Astral Light Lift Mk.6 (`Build_ConveyorLiftMk6_C`):** Full 6-part vertical arcane conduit lift kit (`Bottom`, `Mid`, `HalfMid`, `Top`, `Bellow`, `Shelf`).
- [x] **Grand Drafting Basilica Mk.3 (`Build_BlueprintDesigner_Mk3_C`):** 6x6x6 masterwork guild drafting hall.

### Step 9.5 — Recipes, Superheated Steam & Milestones
- [x] **HUB Milestones `9-1..9-5` (+ `9-1-1`), MAM Nodes (`Research_PowerSlugs_6`, `Research_Alien_BoosterFuel`), 17 Converter Ore/Gas Equivalencies, 3 Astral Ingot Recipes, 8 Vanilla `Alt_Tier9` Alternates & 5 Tier 9 ResourceSink Packs.**
- [x] **Balanced Tier 9 Superheated Steam Integration (`S4, S5, A8, A9, A10`, 0 fuel/energy loops):**
  - `URecipe_FF_Steam_PhilosophersStone` (`S4`): `1 Chrono Core + 72 Sigil Lattices + 24 m3 Steam / 80s -> 4 Philosopher's Stones` (`3.0/min`, `18 m3/min`).
  - `URecipe_FF_Steam_ArcaneDiamonds` (`S5`): `18 Coal + 6 Silica + 6 m3 Steam / 6s -> 2 Arcane Diamonds` (`20/min`, `60 m3/min`).
  - `URecipe_FF_Alt_SteamAstralLattice` (`A8`): `1 Astral Ingot + 2.4 m3 Steam / 4s -> 4 Astral Sigil Lattices` (`60/min`, `36 m3/min`).
  - `URecipe_FF_Alt_SteamChronoShard` (`A9`): `3 Arcane Diamonds + 2 Quartz Crystals + 7.2 m3 Steam / 12s -> 2 Chrono-Shards` (`10/min`, `36 m3/min`).
  - `URecipe_FF_Alt_SteamSingularityVessel` (`A10`): `1 Star-Matter + 18 Void Spheres + 18 m3 Steam + 15 m3 Aqua Regia / 30s -> 10 Singularity Vessels` (`20/min`, `36 m3/min`).