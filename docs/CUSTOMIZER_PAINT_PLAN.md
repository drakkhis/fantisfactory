# FantisFactory — Customizer, Swatches, Materials & Skins Overhaul Plan

> **Status:** **Completed (`v0.6.5`–`v0.6.7`)** — Implemented across Phases 1–4 with pure in-shader `paint_active` detection, all 14 architectural material sets, native 4-orientation foundation stencils, heraldic palette, and 4-way seamless stone/cobble/marble foundations within strictly 5 cooked `ShaderMapHash`es.  
> **Related Docs:** [`PROJECT_MASTER_ROADMAP.md`](PROJECT_MASTER_ROADMAP.md) · [`TIER_BUILDABLES_REGISTRY.md`](TIER_BUILDABLES_REGISTRY.md) · [`AWESOME_SHOP_COVERAGE.md`](AWESOME_SHOP_COVERAGE.md)

---

## Core Design Invariants

1. **Unpainted = Current Handcrafted Look:** Untouched default swatches (`SwatchDesc_Slot0`, `SwatchDesc_Concrete`, `SwatchDesc_Slot16`, and `SwatchDesc_FoundationOverride`) **must** render pixel-identical to FantisFactory's current handcrafted timber, dressed stone, wrought iron, brass, and copper art — on **both new saves and existing saves** (even when `AFGGameState::mBuildingColorSlots_Data[0]` already has vanilla FICSIT Orange `#FA9549` serialized). Buildables only tint once painted with Swatches 1–15, Custom Swatch, a Paint Finish, a reassigned `UFGSwatchGroup` default, or after the player edits Slot 0's colors.
2. **Strict 2-ShaderMap Invariant:** All opaque PBR materials (`M_FF_*`) continue to share **1 single `ShaderMapHash`** per platform (`PCD3D_SM5`, `PCD3D_SM6`, `VULKAN_SM5`, `VULKAN_SM6`), alongside `M_FF_EmberGlow` (**2 `ShaderMapHash`es total**). Never introduce `StaticSwitch` shader permutations per material, and never duplicate `/Game/FactoryGame/MasterMaterials/MM_ConveyorBelt` into a custom `BLEND_Masked` master material (D3D12 PSO mismatch rule).
3. **Inset Port Voids & Emissives Protected:** Matte-black recessed conveyor/pipe port voids (`M_FF_PortVoid`) and emissive hearth/rune/lantern materials (`M_FF_EmberGlow`, `MI_FF_*Glow`) must remain unpaintable (`PaintChannel = 0.0`) so swatches never wash out dark interiors or spell lights.
4. **Multiplayer, Save-Game & Blueprint Designer Parity:** All customization choices must use Satisfactory's native `FFactoryCustomizationData` pipeline so Swatches, Paint Finishes, Architectural Materials, Foundation Patterns, and Machine Skins replicate over the network, persist in saves, copy with the eyedropper, and work inside the Blueprint Designer.

---

## 1. Current Baseline & Blocking Root Causes

Today, player painting via the Customizer (*Artisan's Palette*) is intentionally blocked across six layers:

1. **Visual Patcher Blocks Coloring Flags:**
   - [`FantisVisualPatcher.h`](../FantisFactory/Source/FantisFactory/Public/FantisVisualPatcher.h#L49) sets `FFantisVisualOverride::bBlockVanillaColoring = true` by default.
   - [`FantisVisualPatcher.cpp`](../FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp) propagates `Proxy->mBlockColoring = true` and `Proxy->mBlockBuildableCustomizationUpdates = true` onto replacement `UFGColoredInstanceMeshProxy` components (lines `3988–3989`, `4049–4050`, `4060–4061`, `4077–4078`, `4693–4694`), Blueprint Designer terminal (`307–308`), Spire of Ascension (`5548–5549`), and Elevator Cabin/Buttons (`7369–7370`).
2. **Native C++ Buildables Opt Out of Coloring:**
   - [`FFBuildableWindmill.cpp`](../FantisFactory/Source/FantisFactory/Private/Buildables/FFBuildableWindmill.cpp#L80-L82), [`FFBuildableSteamBoiler.cpp`](../FantisFactory/Source/FantisFactory/Private/Buildables/FFBuildableSteamBoiler.cpp#L70-L72), and [`FFBuildableSteamTurbine.cpp`](../FantisFactory/Source/FantisFactory/Private/Buildables/FFBuildableSteamTurbine.cpp#L76-L78) explicitly set `mAllowColoring = false;` and `mShouldApplyCustomizationData = false;` and use plain `UStaticMeshComponent` subobjects (including animated/rotating parts such as windmill sails and turbine flywheels). Any Tier 5–9 native C++ buildables authored before this overhaul will need the same Phase 2 opt-in.
3. **Opaque PBR Master Graph Ignores Customizer Data:**
   - [`tools/ue_import_pipeline.py`](../tools/ue_import_pipeline.py#L261-L445) compiles 23 opaque PBR materials (`M_FF_*` in [`assets/packs/manifests/ue_import_manifest.json`](../assets/packs/manifests/ue_import_manifest.json)) wired solely from `BaseColor`, `NormalDX`, `ORM`, and world-space `T_FF_MacroVariation_Linear` anti-tiling. None of them read `PerInstanceCustomData` or `CustomPrimitiveData`.
4. **Spline Belts & Pipes Mask Out All Paint:**
   - `MI_FF_WoodRollerBelt_Mk1`, `MI_FF_IronRollerBelt_Mk2`, `MI_FF_ClockworkTrackBelt_Mk3`, `MI_FF_CopperPipe_Mk1`, and `MI_FF_PneumaticTube_Ribs` inherit vanilla spline shaders that support tinting, but their texture generators lock `BaseColor.A = 255` everywhere (`generate_wood_belt_textures.py`, `generate_iron_belt_textures.py`, `generate_t3_pipe_textures.py`, `generate_t4_belt_and_tube_textures.py`) to block FICSIT Orange tinting.
5. **Architectural Customizer Coverage Is Partial (4 of 14 Descriptors):**
   - Only 4 Customizer architectural materials are currently reskinned in [`FantisProgressionContent.cpp`](../FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp#L1505-L1611) and `FantisVisualPatcher.cpp`:
     - `MaterialDesc_Foundation_Default` → **Timber-Framed**
     - `MaterialDesc_Wall_Orange` → **Timber & Plaster**
     - `MaterialDesc_Foundation_Concrete` → **Dressed Stone Masonry**
     - `MaterialDesc_Wall_Concrete` → **Dressed Stone Wall**
   - The remaining 10 `MaterialDesc_*` descriptors (`Asphalt`, `GripMetal`, `PolishedConcrete`, `Glass` foundations; `Steel`, `Glass` walls; `Ficsit`, `Tar`, `Metal`, `Glass` roofs — 252 buildable variants excluded in [`TIER_BUILDABLES_REGISTRY.md`](TIER_BUILDABLES_REGISTRY.md#L712-L713)) still use vanilla appearances and recipes.
6. **Foundation Patterns Not Wired:**
   - Because reskinned foundations replace vanilla `MM_BakedStencil_01` with our opaque `M_FF_*` PBR material, Customizer Patterns (arrows, lines, zones, numbers, icons, pathways) do not currently display on reskinned foundations.

---

## 2. Satisfactory 1.2 & UE 5.6.1-CSS Engine Architecture (Verified Reference)

### 2.1 `PerInstanceCustomData` / `CustomPrimitiveData` Slot Layout
Defined in `tools/reference/sml/Source/FactoryGame/Public/FGFactoryColoringTypes.h` (`BuildableColorConstants::EColorDataIndices`, `BUILDABLE_CUSTOM_DATA_NUM = 20`):

| Float Index | Constant | Purpose |
| :--- | :--- | :--- |
| `0..2` | `CDI_Primary_R/G/B` | Primary swatch linear RGB |
| `3..5` | `CDI_Secondary_R/G/B` | Secondary swatch linear RGB |
| `6` | `CDI_HasPower` | Dynamic powered indicator (`0` / `1`, runtime only) |
| `7` | `CDI_PatternID` | Stencil pattern index (`TX_Stencils_8192x8192`) |
| `8` | `CDI_MaterialID` | Material / pattern orientation slot |
| `9` | `CDI_Metallic` | Paint finish metallic override |
| `10` | `CDI_Roughness` | Paint finish roughness override |
| `11..19` | `CDI_LastPlusOne..CDI_Max` | Extra/per-buildable data slots (`ExtraData`) |

### 2.2 All 4 Rendering Paths Must Work Uniformly
1. **Instanced Machines & Logistics (`UFGColoredInstanceMeshProxy`):** Submitted to `UFGColoredInstanceManager` HISM batches; reads `PerInstanceCustomData[0..19]`.
2. **Lightweight Architectural Buildables (`AFGLightweightBuildableSubsystem`):** Foundations, walls, roofs, pillars, beams, and walkways rendered via `AAbstractInstanceManager` HISM without spawning full `AFGBuildable` actors; reads `PerInstanceCustomData[0..19]` (requires `FInstanceData::NumCustomDataFloats >= 20`).
3. **Non-Instanced Meshes & Native C++ Buildables (`UStaticMeshComponent` / `USkeletalMeshComponent` / Vehicles / Holograms):** Updated via `AFGBuildable::ApplyMeshPrimitiveData()` / `UFGBlueprintFunctionLibrary::ApplyCustomizationPrimitiveData()`; reads `CustomPrimitiveData[0..19]` (critical for rotating parts like windmill sails and turbine flywheels).
4. **Spline Belts, Pipes & Pneumatic Tubes:** Vanilla `MM_ConveyorBelt`, `MI_PipelineBase`, and `MI_HyperTube` reading `PerInstanceCustomData` gated by `BaseColor.A` paint mask (`Alpha = 255` = unpainted, `Alpha < 255` = paintable).

### 2.3 Unified ISM + Non-ISM Shader Pattern (Zero Extra `ShaderMapHash`es)
Verified in `/mnt/Workspace/UnrealEngineCSS/Engine/Shaders/Private/MaterialTemplate.ush` (lines `1464–1545`):
- `GetPerInstanceCustomData(Parameters, Index, DefaultValue)` returns `DefaultValue` whenever `USES_PER_INSTANCE_CUSTOM_DATA` is inactive or `FloatIndex >= CustomDataCount` (which is true for all non-instanced `UStaticMeshComponent`s, `USkeletalMeshComponent`s, and holograms).
- Wiring a `ScalarParameter` / `VectorParameter` with **`bUseCustomPrimitiveData = true`** (`PrimitiveDataIndex = Index`) into the **`DefaultValue`** pin of each `UMaterialExpressionPerInstanceCustomData` / `UMaterialExpressionPerInstanceCustomData3Vector` expression makes **one identical shader graph** read `PerInstanceCustomData` on HISM instances and `CustomPrimitiveData` on non-instanced meshes — with **zero `StaticSwitch` shader permutations**.

---

## 3. Phase 1 — Customizer-Aware Shared Opaque PBR Shader & Default-Unpainted Sentinel

### 3.1 Mandatory Pre-Implementation UE5 Read-Only Audit
Before writing Phase 1 shader or C++ code, run a read-only check in `UnrealEditor-Cmd` Python + `nm`/`objdump` against shipped Satisfactory binaries:
1. Inspect `MM_BakedStencil_01`, `MM_FactoryBaked`, `MF_CSS_FactoryColoring`, `MF_GetPrimaryColor`, `MF_GetSecondaryColor`, `MF_GetMetallic`, `MF_GetRoughness`, `MF_PaternID`, and `MF_MaterialID` to verify exact usage of indices `11..19` (in particular, confirm which index — target `19` / `CDI_Max` — is unused by pattern rotation or sign/light data).
2. Inspect `BP_GameState::mBuildingColorSlots_Data` default slot colors (Slot 0, Slot 16 Pipeline, Slot 17 Concrete, etc.) and `PaintFinishDesc_*` (`Default`, `Matte`, `Shiny`, `Copper`, `Caterium`, `Chrome`, `CarbonSteel`, `Unpainted`) default `RoughnessValue` / `MetallicValue`.
3. Verify exported `FACTORYGAME_API` mangled symbols for hooking `FResolvedFactoryCustomizationData::ApplyToPerInstanceCustomData`, `FResolvedFactoryCustomizationData::ApplyToMeshComponent`, and `FFactoryCustomizationData::Initialize`.

### 3.2 Upgrade the Shared Opaque PBR Graph (`tools/ue_import_pipeline.py` & `ue_import_manifest.json`)
Add Customizer support directly into the existing world-space anti-tiling opaque PBR graph so all opaque `M_FF_*` materials continue compiling to **1 shared `ShaderMapHash`**:

- **Material Expressions Added (Shared Across All Opaque PBR Materials):**
  - Primary RGB (`Index = 0..2`) & Secondary RGB (`Index = 3..5`): `MaterialExpressionPerInstanceCustomData` (`0..5`, default `0.0`) backed by `ScalarParameter` (`bUseCustomPrimitiveData = true`).
  - Metallic (`Index = 9`) & Roughness (`Index = 10`): `MaterialExpressionPerInstanceCustomData` (`9..10`) backed by `ScalarParameter` (`bUseCustomPrimitiveData = true`).
  - **Pure In-Shader `paint_active` Evaluation (Zero Extra CustomData Floats):** Computed directly in the material graph from `0..5, 9, 10` against all 7 untouched stock default pairs (`min_stock_dist < 0.002` && `abs(metal) + abs(rough - 1.0) < 0.02`), eliminating any collision with `AFGBuildableRailroadTrack::mSplineInstanceStartDataIndex = 15` (`15..26`) or belt/pipe spline data (`20..31`).
- **4 Per-Material Tuning `ScalarParameter`s (Group `"Customization"`, Zero Extra Shaders):**
  1. `PaintChannel`:
     - `0.0` — **Unpaintable** (`M_FF_PortVoid`, `M_FF_Brimstone`)
     - `1.0` — **Primary Swatch** (`M_FF_TimberPlanks`, `M_FF_WarmOak`, `M_FF_Mahogany`, `M_FF_TimberFoundation`, `M_FF_TimberWall`, `M_FF_DressedStone`, `M_FF_DressedStoneFoundation`, `M_FF_DressedStoneWall`, `M_FF_RoughStone`, `M_FF_CastleBrick`, `M_FF_StoneCobble`, `M_FF_DarkBasalt`, `M_FF_SailCanvas`, `M_FF_Leather`, `M_FF_GoldenStraw`, plus Tier 5–9 hull/stone/wood/arcane materials)
     - `2.0` — **Secondary Swatch** (`M_FF_WroughtIron`, `M_FF_Brass`, `M_FF_Copper`, `M_FF_PatinaCopper`, `M_FF_MithrilSteel`, `M_FF_SunGold`, plus Tier 5–9 metal trim materials)
  2. `PaintTintStrength` (`0.0` unpaintable; `0.65–0.82` wood/stone/plaster/fabric; `0.55–0.70` metal trim).
  3. `PaintNeutralLuma` — per-material reference luminance so dark base materials (`M_FF_WroughtIron`, `M_FF_DarkBasalt`, `M_FF_Mahogany`) still accept pale/white dyes cleanly while preserving grain, mortar, and rivet shading:
     - `DetailFactor = Clamp(Luminance(MacroBC) / max(PaintNeutralLuma, 0.08), 0.25, 1.65)`
     - `PaintedColor = SwatchRGB * DetailFactor`
     - `EffectiveAlpha = PaintTintStrength * IsChannelSelected * Saturate(PaintActive)`
     - `FinalBaseColor = Lerp(MacroBC, PaintedColor, EffectiveAlpha)`
  4. `PaintFinishInfluence` (`0.0–1.0`) — when `PaintActive > 0.5` and `PaintChannel > 0.5`, lerps roughness and metallic toward `CDI_Roughness` (`[10]`) and `CDI_Metallic` (`[9]`) scaled by `PaintFinishInfluence` (preserving `M_FF_PortVoid` roughness `1.0`).
- *(Note: `M_FF_EmberGlow` and its `MI_FF_*Glow` instances remain completely untouched and unpaintable.)*

### 3.3 Pure In-Shader Unpainted Default Detection (`ue_import_pipeline.py`)
To satisfy **Unpainted = Current Handcrafted Look** on both **new and existing saves** without resizing `FFactoryCustomizationData::Data` or colliding with `AFGBuildableRailroadTrack::mSplineInstanceStartDataIndex = 15`:
- Evaluate whether the resolved customization in slots `0..5, 9, 10` represents an **untouched stock default** directly inside the shared opaque PBR graph (`paint_active = 0.0` vs `1.0`).
- `IsFantisPaintActive` remains on C++ `AFGBuildableConveyorBelt::SetupAbstractInstances` / `AFGBuildablePipeBase::SetupAbstractInstances` (`NeutralizeUnpaintedSplineInstances`) to keep vanilla belt/pipe shaders (`Alpha < 255`) neutral on indices `0..5, 9, 10` without writing past index `10`.

---

## 4. Phase 2 — Unblocking Coloring in C++ (Machines, Logistics, Native Buildables & Splines)

### 4.1 `FantisVisualPatcher` Cleanup
- Change `FFantisVisualOverride::bBlockVanillaColoring` default in `FantisVisualPatcher.h` from `true` to `false`. Keep `bBlockVanillaColoring = true` explicitly only for non-paintable world props (`DropPod`, `CrashSiteDebris`, `StartingPod`, `Manta` dragon, and hidden VFX proxy meshes).
- Remove hardcoded `Proxy->mBlockColoring = true` and `Proxy->mBlockBuildableCustomizationUpdates = true` on active replacement meshes (`PatchStaticMeshComponent`, `PatchBlueprintDesignerMeshes`, `ApplySpirePhaseVisual`, `PatchElevatorCabinVisuals`, `PatchConveyorLiftMeshes`), while keeping `mBlockBuildableCustomizationUpdates = true` on hidden/disabled vanilla meshes so hidden meshes don't re-register instances.
- Ensure `PatchLightweightInstances`, `ApplyMaterialSetOverride`, and `ApplyShopTierSkins` preserve `Entry.NumCustomDataFloats = FMath::Max(Entry.NumCustomDataFloats, 20)` on `FInstanceData`, and patched `UFGColoredInstanceMeshProxy` templates retain `GetNumCustomDataFloats() >= 20`.

### 4.2 Native C++ Buildables
Update `FFBuildableWindmill`, `FFBuildableSteamBoiler`, `FFBuildableSteamTurbine`, and all Tier 5–9 native C++ buildables:
- Set `mAllowColoring = true;`, `mShouldApplyCustomizationData = true;`, and `mSwatchGroup = UFGSwatchGroup_Standard::StaticClass();`.
- Verify `ApplyCustomizationData_Native` pushes `CustomPrimitiveData` (`ApplyMeshPrimitiveData` + resolved `PaintActive`) to **all** visible `UStaticMeshComponent`s on the actor — including `Movable` animated sub-meshes (`mSailHubMesh`, `mFlywheelMesh`, and Tier 5–9 rotating components) — and re-applies in `BeginPlay()` / `OnConstruction()` so painted states survive save/reload and blueprint placement.

### 4.3 Conveyor Belts, Fluid Pipes & Pneumatic Tubes (`MI_FF_*`)
- Audit vanilla `MM_ConveyorBelt`, `MI_PipelineBase`, and `MI_HyperTube` paint expressions in `UnrealEditor-Cmd` Python before modifying textures.
- Update texture generators (`generate_wood_belt_textures.py`, `generate_iron_belt_textures.py`, `generate_t3_pipe_textures.py`, `generate_t4_belt_and_tube_textures.py`, plus Tier 6+ belt/pipe atlases) to **selectively open `BaseColor.A` (`Alpha < 255`)** on paintable regions (outer belt side channels/trim, copper/brass pipe barrels) while keeping `Alpha = 255` on rolling wood drums, rivet heads, glass shells, emissive chevrons, and recessed bore end-caps (`u <= 0.012` / `u >= 0.988`).
- Because untouched Slot 0 / Slot 16 would still tint `Alpha < 255` areas in vanilla `MM_ConveyorBelt` / `MI_PipelineBase`, update the resolution hook for `AFGBuildableConveyorBelt` / `AFGBuildablePipeBase` (or neutral multiplier tuning) so untouched default Slot 0 / Slot 16 feeds white `(1,1,1)` / neutral default into `CDI_Primary`/`CDI_Secondary` on spline meshes, keeping unpainted belts and pipes visually unchanged until the player explicitly paints them — **with zero custom `MM_ConveyorBelt` shader duplication**.

---

## 5. Phase 3 — Complete All Customizer Architectural Materials (`MaterialDesc_*`)

Reskin, rename, re-icon, and rebalance all **14 architectural `MaterialDesc_*` sets** (covering the 12 `Recipe_Material_*` Customizer swap recipes plus the glass foundation/wall variants — integrating the 252 Customizer variants tracked in [`TIER_BUILDABLES_REGISTRY.md`](TIER_BUILDABLES_REGISTRY.md#L713)):

| Category | Vanilla Asset | FantisFactory Theme | Target Material (`M_FF_*`) | Status |
| :--- | :--- | :--- | :--- | :--- |
| Foundation | `MaterialDesc_Foundation_Default` | **Timber-Framed** | `M_FF_TimberFoundation` | Done (Phase 3) |
| Foundation | `MaterialDesc_Foundation_Concrete` | **Dressed Stone Masonry** | `M_FF_DressedStoneFoundation` | Done (Phase 3) |
| Foundation | `MaterialDesc_Foundation_Asphalt` | **Basalt Cobblestone** | `M_FF_StoneCobble` (`bPatchStaticMeshSlot0 = false`) | Done (Phase 3) |
| Foundation | `MaterialDesc_Foundation_GripMetal` | **Riveted Iron Decking** | `M_FF_RivetedIronDeck` (`bPatchStaticMeshSlot0 = false`) | Done (Phase 3) |
| Foundation | `MaterialDesc_Foundation_PolishedConcrete` | **Burnished Marble Flagstone** | `M_FF_PolishedMarble` (`bPatchStaticMeshSlot0 = false`) | Done (Phase 3) |
| Foundation | `MaterialDesc_Foundation_Glass` | **Leaded Crystal Skylight** | `SM_FF_SkylightFoundation` (preserve glass) | Done (Phase 3) |
| Wall | `MaterialDesc_Wall_Orange` | **Timber & Plaster** | `M_FF_TimberWall` | Done (Phase 3) |
| Wall | `MaterialDesc_Wall_Concrete` | **Dressed Stone Wall** | `M_FF_DressedStoneWall` | Done (Phase 3) |
| Wall | `MaterialDesc_Wall_Steel` | **Iron-Clad Bastion Wall** | `M_FF_IronBastionWall` | Done (Phase 3) |
| Wall | `MaterialDesc_Wall_Glass` | **Leaded Casement Wall** | `SM_FF_Window_Timber_01` (preserve glass) | Done (Phase 3) |
| Roof | `MaterialDesc_Roof_Ficsit` | **Timber & Slate Roof** | `SM_FF_TimberRoof_*` + fallback `M_FF_SlateShingles` | Done (Phase 3) |
| Roof | `MaterialDesc_Roof_Tar` | **Thatched Straw Roof** | `SM_FF_ThatchRoof_*` + fallback `M_FF_ThatchedStraw` | Done (Phase 3) |
| Roof | `MaterialDesc_Roof_Metal` | **Patina Copper Roof** | `M_FF_PatinaCopperRoof` | Done (Phase 3) |
| Roof | `MaterialDesc_Roof_Glass` | **Leaded Conservatory Roof** | Single-slot `MI_GlassBuilding_SingleSided` preserved | Done (Phase 3) |

### Phase 3 Implementation Tasks
1. Refactor `ApplyFoundationMaterialOverrides()`, `ApplyWallMaterialOverrides()`, `ApplyDressedStoneFoundationOverrides()`, and `ApplyDressedStoneWallOverrides()` in `FantisVisualPatcher.cpp` into a single data-driven Customizer material table covering all 14 sets, preserving glass/window/emissive material slots (matching `ShouldKeepShopSlotMaterial()`).
2. Overhaul all remaining `ResourceSink_Customizer_*` AWESOME Shop schematics, `MaterialDesc_*` display names/descriptions/icons, and `Recipe_Material_*` swap costs in `FantisProgressionContent.cpp` to use era-appropriate FantisFactory parts (e.g., Dressed Stone, Riveted Iron Plate, Crucible Steel, Alchemical Crystal/Glass).
3. Update `tools/audit_shop_coverage.py` and `docs/TIER_BUILDABLES_REGISTRY.md` to track full Customizer architectural coverage.

---

## 6. Phase 4 — Foundation Patterns (Stencils) & Customizer UI / Fantasy Palette Scrub (**Done**)

### 6.1 Foundation Patterns (`TX_Stencils_8192x8192`, `CDI_PatternID`, `PatternRotation`)
1. Inspected vanilla `/Game/FactoryGame/MasterMaterials/MM_BakedStencil_01` and `MF_PaternID` in headless UE5 Python (`/Game/FactoryGame/Buildable/Building/Foundation/Stencils/TX_Stencils_8192x8192` `TC_ALPHA`, `UV1` 90° tile rotation, `0.90` inset, `VertexNormalWS.z > 0.01 && VertexColor.r` top-face mask).
2. **Selected & Shipped Option 4B:** Wired native 4-orientation foundation pattern stencils directly into our shared opaque PBR graph (`tools/ue_import_pipeline.py`) gated by scalar `EnablePatterns` (`1.0` on the 5 foundation materials: `M_FF_TimberFoundation`, `M_FF_DressedStoneFoundation`, `M_FF_StoneCobble`, `M_FF_RivetedIronDeck`, `M_FF_PolishedMarble`; `0.0` on the other 37 opaque PBR materials). Uses float32 safety epsilon (`-0.88` instead of `-0.90` to avoid `PatternID=9, rot=0` underflow) and anti-orange `DefaultStencilColor` lerp gated by pure-shader `paint_active` (computed from indices `0..5, 9, 10`) so unpainted foundations render patterns in Guild chalk/bronze while painted foundations use the player's Swatch Secondary color. Maintained **strictly 5 `ShaderMapHash`es** across all 42 opaque PBR materials.

### 6.2 Customizer UI & Fantasy Swatch Lore Scrub (**Done**)
- Rendered 6 new fantasy Paint Finish medallion icons (`T_Icon_Finish_{Natural,Copper,SunGold,Mithril,WroughtIron,RawForged}_{256,512}` + HC/Mono variants in `FF_IconLibrary`) and updated all 8 `PaintFinishDesc_*` descriptors + 5 `ResourceSink_*_PaintFinish` AWESOME Shop schematics (*Natural Artisan Finish*, *Burnished Copper Finish*, *Gilded Sun-Gold Finish*, *Polished Mithril Finish*, *Dark Wrought Iron Finish*, *Raw Forged Finish*, *Matte Chalk Finish*, *Lacquered Finish*).
- Renamed all 9 Pattern/Remover shop schematics + `CBG_Colour_ConcreteSwatch` and all 65 active/remover `PatternDesc_*` descriptors to Guild Mason's Stencils (removing all modern/FICSIT terminology).
- Renamed `SC_RSS_Customizer` -> *"Artisan's Palette"* (aligned with Master Aldric's `MSG_Shop_Customizer_01` VO lore), added `SC_RSS_FoundationPatterns` (*"Mason's Stencils"*) and `SC_RSS_CarbonSteelPaintFinish` (*"Metallurgy Finishes"*), and localized all 21 `CC_*` / `CSC_*` Customizer UI categories.
- Seeded **new saves'** player Swatches 1–15 on `BP_BuildableSubsystem` CDO (`mColorSlots_Data[1..15]` + matching `SwatchDesc_Slot1..15` names) with a curated medieval/steampunk/arcane heraldic palette while keeping Slots `0`, `16`, `17`, `18`, and `27` at exact stock values (`IsFantisPaintActive` preserves unpainted handcrafted visuals; existing saves keep their saved swatches undisturbed).

---

## 7. Phase 5 — 4-Channel Material Finishes (`UFGFactoryCustomizationDescriptor_Skin`, **Implemented**)

Implemented a full **4-channel independent surface material finish system** inside Satisfactory's native Customizer (`CC_Skin` → *"Finishes & Glamours"*) and Guild Shop (`SC_RSS_Customizer` → *"Artisan's Palette"* → *"Building Finishes"*):

- **4 Independent Channels (`FFantisMaterialFinishQuad`, packed into `uint32`):**
  1. **Timber Finishes (`Wood`):** 9 woods (Warm Oak, Timber Planks, Deep Mahogany + 6 new `2048×2048` Comfy Tatami PBR sets: Golden Pine, Silver Maple, Rich Redwood, Pale Birch, Smoked Ebony, Weathered Driftwood) + *Reset Wood*.
  2. **Stonework Finishes (`Stone`):** 12 stones (Dressed Limestone, Dark Basalt, Rough Fieldstone, Castle Brick, River Cobblestone, Slate Shingles, Burnished Marble + 5 new `2048×2048` sets: Warm Sandstone, Red Granite, Blue-Grey Slate, Mossy Ancient Stone, Obsidian Ashlar) + *Reset Stone*.
  3. **Primary Metal Finishes (`PrimaryMetal` — structural iron/steel frames) & Accent Trim Finishes (`AccentMetal` — brass/copper/gold fittings):** 11 shared metals (Wrought Iron, Antique Brass, Hammered Copper, Verdigris Patina, Mithril Steel, Burnished Sun-Gold + 5 new `2048×2048` sets: Forged Bronze, Aged Pewter, Blued Tempered Steel, Blackened Damascus, Orichalcum Rose Gold) + per-channel Reset + *Reset All Finishes*.
- **Zero-Bloat Companion Pack & 5-`ShaderMapHash` Architecture:** All 16 new `2048×2048` PBR texture triplets (`48` `UTexture2D`s) and `94` Cycles medallion/pack icons live in **`FantisFactoryIcons` v1.3.0** (`0` shaders, `TargetDenyList: ["Server"]`). `FantisFactory` hosts one parameterized master material (`MM_FF_CustomizerPBR`) and caches per-finish `UMaterialInstanceDynamic`s on clients (`#if !UE_SERVER`), preserving `FantisFactory.smod` size and strictly 5 cooked `ShaderMapHash`es.
- **Guild Shop Progression & Persistence:** 1 auto-granted starter/reset bundle + 6 themed AWESOME Shop packs (*Joiner's Timber Finishes I*, *Exotic Heartwood Finishes II*, *Quarry Masonry Finishes I*, *Master Mason's Stonework II*, *Guild Smithy Metals I*, *Arcane Foundry Metals II*). Persisted & replicated via `UFFMaterialFinishComponent` (actors + Blueprint Designer) and `AFFMaterialFinishSubsystem` (lightweight buildables via `FFastArraySerializer`), with 15 bitmask `UFGFactorySkinActorData` classes for native per-channel Build Gun aim validation.

---

## 8. Verification & Release Checklist (When Executed Post-Tier-9)

### 8.1 Build, ShaderMap & Packaging Gates
1. `.venv/bin/python tools/ue_import_pipeline.py --validate-only`
2. Headless UE5 import (`ue_import_pipeline.py`) — confirm `FantisFactory/Content/` remains strictly `.uasset` / `.umap` only.
3. `./tools/build_editor.sh` (0 errors/warnings).
4. `./tools/run_tests.sh` (pure-C++20 tests + Python validation pass).
5. `./tools/package_release.sh` (Shipping `Win64` + `Win64Server` + `LinuxServer`).
6. Audit all 4 `tools/reference/sml/Saved/Shaders/*/ShaderAssetInfo-FantisFactory-*.assetinfo.json` (`PCD3D_SM5`, `PCD3D_SM6`, `VULKAN_SM5`, `VULKAN_SM6`) grouped by `ShaderCodeToAssets` keys — confirm **strictly 5 `ShaderMapHash`es** per platform (1 shared opaque PBR hash across all 42 opaque PBR materials + `M_FF_EmberGlow` + 3 translucent cistern materials) and zero custom `BLEND_Masked` belt shaders.
7. `./tools/deploy_local.sh` and `./tools/check_env.sh` (`ALL CHECKS PASSED.`).

### 8.2 In-Game Playtest Matrix (New Save + Existing Save + Dedicated Server)
- [ ] **Zero Orange Bleed on Existing & New Saves:** Untouched `Slot 0` machines, chests, belts, pipes, foundations, walls, and roofs render identically to current handcrafted FantisFactory art.
- [ ] **2-Tone Swatch Painting:** Swatches 1–15, Custom Swatch, and edited Slot 0 cleanly tint Primary (wood, stone, brick, plaster, canvas) and Secondary (wrought iron, brass, copper, mithril, sun-gold) surfaces across vanilla-overridden machines, native C++ buildables (including rotating windmill sails & turbine flywheels), lightweight foundations/walls/roofs, vehicles, belts, and pipes.
- [ ] **Paint Finishes:** Burnished Copper, Gilded Sun-Gold, Polished Mithril, Dark Wrought Iron, and Natural Artisan finishes visibly modulate metallic/roughness response.
- [ ] **All 14 Architectural Materials:** Foundation, Wall, and Roof material swaps work in the Customizer and Blueprint Designer with correct fantasy names, icons, recipes, and preserved glass panes.
- [ ] **Foundation Patterns:** Arrows, lines, zones, numbers, icons, and pathways render crisply and rotate across all 4 orientations on reskinned foundations.
- [ ] **Machine & Vehicle Skins:** `CC_Skin` material swaps apply cleanly, survive save/reload and dismantle/blueprint copy, and replicate to multiplayer clients.
- [ ] **Port Voids & Emissives Protected:** `M_FF_PortVoid` conveyor/pipe voids and `M_FF_EmberGlow` / `MI_FF_*Glow` emissives remain unaffected by any swatch, finish, or skin.
